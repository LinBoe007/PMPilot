from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from .llm_client import QwenLLM
from .storage import create_quality_run, finish_quality_run, get_quality_run, list_quality_runs


ROOT_DIR = Path(__file__).resolve().parents[1]
SOFTWARE_TEST_ROOT = Path(r"C:\Users\1\Desktop\SoftwareTestProject")
PLAYWRIGHT_DIR = SOFTWARE_TEST_ROOT / "Playwright"
JAVAEE_PROJECT_DIR = SOFTWARE_TEST_ROOT / "Project"
SPRINGBOOT_DIR = JAVAEE_PROJECT_DIR / "springboot"
VUE_DIR = JAVAEE_PROJECT_DIR / "vue"
JAR_PATH = SPRINGBOOT_DIR / "target" / "springboot-0.0.1-SNAPSHOT.jar"
DOCKER_COMPOSE_PATH = JAVAEE_PROJECT_DIR / "docker-compose.infra.yml"
PLAYWRIGHT_PYTHON = PLAYWRIGHT_DIR / ".venv" / "Scripts" / "python.exe"
SCREENSHOT_DIR = ROOT_DIR / "data" / "quality_screenshots"
GENERATED_DIR = ROOT_DIR / "data" / "quality_generated"

BACKEND_PORT = 9090
FRONTEND_PORT = 5173
INFRA_PORTS = [3306, 6379, 7880]
QUALITY_TEST_LABELS = {
    "e2e-login": "E2E登录流程",
    "ai-generated": "AI生成场景",
    "junit-unit": "JUnit单元测试",
    "api-test": "API测试",
    "workflow": "多角色工作流",
}

SERVICE_PROCESSES: dict[str, subprocess.Popen] = {}


def preflight_quality_environment() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []

    checks.append(path_check("javaee_project", "JavaEE 项目目录", JAVAEE_PROJECT_DIR))
    checks.append(path_check("playwright_project", "Playwright 测试工程", PLAYWRIGHT_DIR))
    checks.append(path_check("springboot_jar", "Spring Boot 可执行 Jar", JAR_PATH))
    checks.append(path_check("vue_node_modules", "Vue node_modules", VUE_DIR / "node_modules"))
    checks.append(path_check("docker_compose", "Docker Compose 基础设施文件", DOCKER_COMPOSE_PATH))

    java_cmd = shutil.which("java")
    node_cmd = shutil.which("node")
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm")
    docker_cmd = shutil.which("docker")
    mvn_cmd = shutil.which("mvn.cmd") or shutil.which("mvn")

    checks.append(command_check("java", "JDK / Java", [java_cmd or "java", "-version"], java_cmd))
    checks.append(command_check("node", "Node.js", [node_cmd or "node", "--version"], node_cmd))
    checks.append(command_check("npm", "npm", [npm_cmd or "npm", "--version"], npm_cmd))
    checks.append(command_check("docker", "Docker Desktop", [docker_cmd or "docker", "info"], docker_cmd, timeout=8))
    checks.append(command_check("maven", "Maven", [mvn_cmd or "mvn", "--version"], mvn_cmd, required=False))
    checks.append(playwright_check())

    docker_state = inspect_docker_containers(docker_cmd)
    for item in docker_state["checks"]:
        checks.append(item)

    ports = [port_status(port) for port in [BACKEND_PORT, FRONTEND_PORT, *INFRA_PORTS]]
    service_status = inspect_services(ports, docker_state)
    checks.extend(service_status["checks"])
    checks.append(infra_runtime_check(checks, service_status))

    capabilities = build_capabilities(checks, service_status)
    blocking = [item for item in checks if item["status"] == "error"]
    return {
        "ok": not blocking,
        "checks": checks,
        "ports": ports,
        "services": service_status["services"],
        "capabilities": capabilities,
        "paths": {
            "javaee_project": str(JAVAEE_PROJECT_DIR),
            "playwright_project": str(PLAYWRIGHT_DIR),
            "springboot_jar": str(JAR_PATH),
            "vue_dir": str(VUE_DIR),
            "screenshots": str(SCREENSHOT_DIR),
        },
        "summary": {
            "errors": len(blocking),
            "warnings": sum(1 for item in checks if item["status"] == "warning"),
            "ready_tests": sum(1 for item in capabilities if item["ready"]),
        },
    }


def run_quality_test(
    project_id: int,
    test_type: str,
    scenario: str = "",
    instruction: str = "",
) -> dict[str, Any]:
    label = QUALITY_TEST_LABELS.get(test_type, test_type)
    run = create_quality_run(project_id, label, scenario or instruction)
    run_id = int(run["run_id"])
    started = time.time()
    log_lines: list[str] = [f"[质量中心] 创建测试任务 #{run_id}：{label}"]
    generated_code = ""
    screenshot_path = ""
    status = "completed"
    error_message = ""

    try:
        preflight = preflight_quality_environment()
        blockers = blockers_for_test(test_type, preflight)
        if blockers:
            status = "blocked"
            error_message = "；".join(item["label"] for item in blockers)
            log_lines.append("[预检失败] 以下检查项未通过：")
            for item in blockers:
                detail = str(item.get("detail", "")).rstrip("。.")
                action = str(item.get("action", "请先修复环境")).rstrip("。.")
                log_lines.append(f"- {item['label']}：{detail}。建议：{action}。")
            return finish_quality_run(
                run_id,
                {
                    "status": status,
                    "duration_seconds": round(time.time() - started, 2),
                    "log_text": "\n".join(log_lines),
                    "generated_code": "",
                    "ai_report": build_ai_report(label, "\n".join(log_lines), False, "环境预检未通过"),
                    "screenshot_path": "",
                    "error_message": error_message,
                },
            )

        if test_type in {"e2e-login", "ai-generated", "workflow", "api-test"}:
            log_lines.extend(start_infra_services())
            log_lines.extend(ensure_backend_service())
        if test_type in {"e2e-login", "ai-generated", "workflow"}:
            log_lines.extend(ensure_frontend_service())

        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        GENERATED_DIR.mkdir(parents=True, exist_ok=True)

        if test_type == "api-test":
            generated_code = api_test_code()
            success, extra_logs = run_api_contract_test()
            log_lines.extend(extra_logs)
        elif test_type == "junit-unit":
            generated_code = junit_command_note()
            success, extra_logs = run_maven_unit_tests()
            log_lines.extend(extra_logs)
        else:
            screenshot_file = SCREENSHOT_DIR / f"quality_run_{run_id}_{test_type}.png"
            script_file = GENERATED_DIR / f"quality_run_{run_id}_{test_type}.py"
            generated_code = build_playwright_script(test_type, scenario or instruction, screenshot_file)
            script_file.write_text(generated_code, encoding="utf-8")
            log_lines.append(f"[Playwright] 已生成脚本：{script_file}")
            success, extra_logs = run_python_script(script_file, timeout=150)
            log_lines.extend(extra_logs)
            if screenshot_file.exists():
                screenshot_path = screenshot_file.name

        if not success:
            status = "failed"
            error_message = "测试执行失败，请查看日志和截图。"
        ai_report = build_ai_report(label, "\n".join(log_lines), success, scenario or instruction)
    except Exception as exc:  # noqa: BLE001 - keep the quality run persisted for UI diagnosis.
        status = "failed"
        error_message = str(exc)
        log_lines.append(f"[系统异常] {exc}")
        ai_report = build_ai_report(label, "\n".join(log_lines), False, scenario or instruction)

    return finish_quality_run(
        run_id,
        {
            "status": status,
            "duration_seconds": round(time.time() - started, 2),
            "log_text": "\n".join(log_lines),
            "generated_code": generated_code,
            "ai_report": ai_report,
            "screenshot_path": screenshot_path,
            "error_message": error_message,
        },
    )


def list_quality_run_records(project_id: int | None = None, limit: int = 20) -> list[dict[str, Any]]:
    return list_quality_runs(project_id=project_id, limit=limit)


def get_quality_run_record(run_id: int) -> dict[str, Any] | None:
    return get_quality_run(run_id)


def quality_screenshot_path(filename: str) -> Path | None:
    safe = Path(filename).name
    path = SCREENSHOT_DIR / safe
    if not path.exists() or not path.is_file():
        return None
    return path


def path_check(key: str, label: str, path: Path, required: bool = True) -> dict[str, Any]:
    exists = path.exists()
    return {
        "key": key,
        "label": label,
        "status": "ok" if exists else ("error" if required else "warning"),
        "detail": str(path) if exists else f"未找到：{path}",
        "action": "路径存在，可复用。" if exists else "请确认外部 JavaEE/Playwright 项目路径是否正确。",
    }


def command_check(
    key: str,
    label: str,
    cmd: list[str],
    executable: str | None,
    required: bool = True,
    timeout: int = 6,
) -> dict[str, Any]:
    if not executable:
        return {
            "key": key,
            "label": label,
            "status": "error" if required else "warning",
            "detail": "命令未加入 PATH。",
            "action": f"安装或配置 {label} 后重新预检。",
        }
    try:
        completed = subprocess.run(
            cmd,
            cwd=str(ROOT_DIR),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            creationflags=get_creation_flags(),
        )
        output = (completed.stdout or "").strip().splitlines()
        first = output[0] if output else "命令可执行"
        ok = completed.returncode == 0
        return {
            "key": key,
            "label": label,
            "status": "ok" if ok else ("error" if required else "warning"),
            "detail": first[:220],
            "action": "检查通过。" if ok else f"{label} 可执行但返回异常，请查看本机安装状态。",
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "key": key,
            "label": label,
            "status": "error" if required else "warning",
            "detail": str(exc),
            "action": f"安装或启动 {label} 后重新预检。",
        }


def playwright_check() -> dict[str, Any]:
    if not PLAYWRIGHT_PYTHON.exists():
        return {
            "key": "playwright_python",
            "label": "Playwright 虚拟环境",
            "status": "error",
            "detail": f"未找到：{PLAYWRIGHT_PYTHON}",
            "action": "请先安装外部 Playwright 项目的虚拟环境。",
        }
    try:
        completed = subprocess.run(
            [str(PLAYWRIGHT_PYTHON), "-X", "utf8", "-c", "import playwright; print('playwright import ok')"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=8,
            creationflags=get_creation_flags(),
        )
        ok = completed.returncode == 0
        return {
            "key": "playwright_python",
            "label": "Playwright Python",
            "status": "ok" if ok else "error",
            "detail": (completed.stdout or "").strip()[:220] or str(PLAYWRIGHT_PYTHON),
            "action": "检查通过。" if ok else "进入 Playwright 项目执行 playwright install 或重新安装依赖。",
        }
    except Exception as exc:  # noqa: BLE001
        return {
            "key": "playwright_python",
            "label": "Playwright Python",
            "status": "error",
            "detail": str(exc),
            "action": "请确认 Playwright 虚拟环境可正常运行。",
        }


def inspect_docker_containers(docker_cmd: str | None) -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    containers: dict[str, bool] = {}
    if not docker_cmd:
        return {"checks": checks, "containers": containers}
    for name, label in [
        ("xm-exam-mysql", "MySQL 容器"),
        ("xm-exam-redis", "Redis 容器"),
        ("livekit-server", "LiveKit 容器"),
    ]:
        try:
            completed = subprocess.run(
                [docker_cmd, "inspect", "-f", "{{.State.Running}}", name],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=8,
                creationflags=get_creation_flags(),
            )
            running = completed.returncode == 0 and "true" in completed.stdout.lower()
            containers[name] = running
            checks.append(
                {
                    "key": f"container_{name}",
                    "label": label,
                    "status": "ok" if running else "warning",
                    "detail": "运行中" if running else (completed.stdout or "容器未启动").strip()[:160],
                    "action": "可复用。" if running else "运行测试时会尝试 docker compose up -d；若端口冲突请先处理。",
                }
            )
        except Exception as exc:  # noqa: BLE001
            checks.append(
                {
                    "key": f"container_{name}",
                    "label": label,
                    "status": "warning",
                    "detail": str(exc),
                    "action": "请确认 Docker Desktop 已启动。",
                }
            )
    return {"checks": checks, "containers": containers}


def port_status(port: int) -> dict[str, Any]:
    active = is_port_open(port)
    pids = pids_on_port(port) if active else []
    return {
        "port": port,
        "active": active,
        "pids": pids,
        "processes": [process_name(pid) for pid in pids],
    }


def inspect_services(ports: list[dict[str, Any]], docker_state: dict[str, Any]) -> dict[str, Any]:
    port_map = {item["port"]: item for item in ports}
    services = {
        "backend": {
            "port": BACKEND_PORT,
            "active": bool(port_map.get(BACKEND_PORT, {}).get("active")),
            "expected": backend_looks_expected(),
        },
        "frontend": {
            "port": FRONTEND_PORT,
            "active": bool(port_map.get(FRONTEND_PORT, {}).get("active")),
            "expected": frontend_looks_expected(),
        },
        "mysql": {
            "port": 3306,
            "active": bool(port_map.get(3306, {}).get("active")),
            "expected": bool(docker_state.get("containers", {}).get("xm-exam-mysql")),
        },
        "redis": {
            "port": 6379,
            "active": bool(port_map.get(6379, {}).get("active")),
            "expected": bool(docker_state.get("containers", {}).get("xm-exam-redis")),
        },
        "livekit": {
            "port": 7880,
            "active": bool(port_map.get(7880, {}).get("active")),
            "expected": bool(docker_state.get("containers", {}).get("livekit-server")),
        },
    }
    checks = []
    for key, service in services.items():
        if not service["active"]:
            checks.append(
                {
                    "key": f"service_{key}",
                    "label": f"{key} 服务端口",
                    "status": "warning",
                    "detail": f"端口 {service['port']} 未监听。",
                    "action": "运行质量测试时会尝试启动对应服务。" if key in {"backend", "frontend"} else "运行测试时会尝试启动 Docker 基础设施。",
                }
            )
        elif service["expected"] or key in {"backend", "frontend"}:
            checks.append(
                {
                    "key": f"service_{key}",
                    "label": f"{key} 服务端口",
                    "status": "ok" if service["expected"] or key in {"backend", "frontend"} else "warning",
                    "detail": f"端口 {service['port']} 已监听。",
                    "action": "将复用已启动服务。",
                }
            )
        else:
            checks.append(
                {
                    "key": f"service_{key}",
                    "label": f"{key} 服务端口",
                    "status": "warning",
                    "detail": f"端口 {service['port']} 已占用，但未确认来自预期容器。",
                    "action": "请确认端口占用来源，避免连接到错误服务。",
                }
            )
    return {"services": services, "checks": checks}


def infra_runtime_check(checks: list[dict[str, Any]], service_status: dict[str, Any]) -> dict[str, Any]:
    status_by_key = {item["key"]: item["status"] for item in checks}
    services = service_status.get("services", {})
    mysql_ready = bool(services.get("mysql", {}).get("active"))
    redis_ready = bool(services.get("redis", {}).get("active"))
    docker_ready = status_by_key.get("docker") == "ok"
    compose_ready = status_by_key.get("docker_compose") == "ok"
    if mysql_ready and redis_ready:
        return {
            "key": "infra_runtime",
            "label": "JavaEE 基础设施运行时",
            "status": "ok",
            "detail": "MySQL 与 Redis 端口已监听，可支撑后端真实运行。",
            "action": "将复用当前基础设施。",
        }
    if docker_ready and compose_ready:
        return {
            "key": "infra_runtime",
            "label": "JavaEE 基础设施运行时",
            "status": "ok",
            "detail": "Docker 与 compose 文件可用，运行测试时可启动 MySQL/Redis/LiveKit。",
            "action": "运行测试前会执行 docker compose up -d。",
        }
    return {
        "key": "infra_runtime",
        "label": "JavaEE 基础设施运行时",
        "status": "error",
        "detail": "MySQL/Redis 未完整就绪，且 Docker 当前不可用，无法保证 Spring Boot 真实运行。",
        "action": "请启动 Docker Desktop，或手动确认 MySQL、Redis 服务已在 3306/6379 端口可用。",
    }


def build_capabilities(checks: list[dict[str, Any]], service_status: dict[str, Any]) -> list[dict[str, Any]]:
    status_by_key = {item["key"]: item["status"] for item in checks}

    def ready(keys: list[str]) -> bool:
        return all(status_by_key.get(key) == "ok" for key in keys)

    return [
        capability("e2e-login", ready(["springboot_jar", "vue_node_modules", "playwright_python", "java", "node", "npm", "infra_runtime"])),
        capability("ai-generated", ready(["springboot_jar", "vue_node_modules", "playwright_python", "java", "node", "npm", "infra_runtime"])),
        capability("junit-unit", ready(["java", "maven"])),
        capability("api-test", ready(["springboot_jar", "java", "infra_runtime"])),
        capability("workflow", ready(["springboot_jar", "vue_node_modules", "playwright_python", "java", "node", "npm", "infra_runtime"])),
    ]


def capability(test_type: str, ready: bool) -> dict[str, Any]:
    return {
        "test_type": test_type,
        "label": QUALITY_TEST_LABELS[test_type],
        "ready": ready,
        "detail": "可执行真实测试。" if ready else "存在阻断项，请先处理预检错误。",
    }


def blockers_for_test(test_type: str, preflight: dict[str, Any]) -> list[dict[str, Any]]:
    required_keys = {
        "e2e-login": ["javaee_project", "springboot_jar", "vue_node_modules", "playwright_python", "java", "node", "npm", "infra_runtime"],
        "ai-generated": ["javaee_project", "springboot_jar", "vue_node_modules", "playwright_python", "java", "node", "npm", "infra_runtime"],
        "workflow": ["javaee_project", "springboot_jar", "vue_node_modules", "playwright_python", "java", "node", "npm", "infra_runtime"],
        "api-test": ["javaee_project", "springboot_jar", "java", "infra_runtime"],
        "junit-unit": ["javaee_project", "java", "maven"],
    }.get(test_type, [])
    checks = {item["key"]: item for item in preflight.get("checks", [])}
    return [checks[key] for key in required_keys if checks.get(key, {}).get("status") != "ok"]


def start_infra_services() -> list[str]:
    if not DOCKER_COMPOSE_PATH.exists() or not shutil.which("docker"):
        return ["[Docker] 未找到 Docker Compose 文件或 docker 命令，跳过基础设施启动。"]
    cmd = ["docker", "compose", "-f", str(DOCKER_COMPOSE_PATH), "up", "-d"]
    completed = subprocess.run(
        cmd,
        cwd=str(JAVAEE_PROJECT_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
        creationflags=get_creation_flags(),
    )
    output = (completed.stdout or "").strip()
    if completed.returncode == 0:
        return ["[Docker] 基础设施容器已启动或复用。", *trim_lines(output)]
    return ["[Docker] 基础设施启动失败。", *trim_lines(output)]


def ensure_backend_service() -> list[str]:
    if is_port_open(BACKEND_PORT):
        return [f"[Spring Boot] 端口 {BACKEND_PORT} 已监听，复用当前后端服务。"]
    java_cmd = shutil.which("java") or "java"
    if not JAR_PATH.exists():
        return [f"[Spring Boot] 缺少 Jar：{JAR_PATH}"]
    log_file = GENERATED_DIR / "springboot_quality.log"
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    out = log_file.open("a", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [java_cmd, "-jar", str(JAR_PATH)],
        cwd=str(SPRINGBOOT_DIR),
        stdout=out,
        stderr=subprocess.STDOUT,
        text=True,
        creationflags=get_creation_flags(),
    )
    SERVICE_PROCESSES["springboot"] = proc
    logs = [f"[Spring Boot] 已启动进程 PID={proc.pid}，等待端口 {BACKEND_PORT}。"]
    logs.extend(wait_for_port(BACKEND_PORT, 55, "Spring Boot"))
    return logs


def ensure_frontend_service() -> list[str]:
    if is_port_open(FRONTEND_PORT):
        return [f"[Vue] 端口 {FRONTEND_PORT} 已监听，复用当前前端服务。"]
    npm_cmd = shutil.which("npm.cmd") or shutil.which("npm") or "npm"
    log_file = GENERATED_DIR / "vue_quality.log"
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)
    out = log_file.open("a", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [npm_cmd, "run", "dev", "--", "--host", "127.0.0.1", "--port", str(FRONTEND_PORT)],
        cwd=str(VUE_DIR),
        stdout=out,
        stderr=subprocess.STDOUT,
        text=True,
        creationflags=get_creation_flags(),
    )
    SERVICE_PROCESSES["vue"] = proc
    logs = [f"[Vue] 已启动进程 PID={proc.pid}，等待端口 {FRONTEND_PORT}。"]
    logs.extend(wait_for_port(FRONTEND_PORT, 45, "Vue"))
    return logs


def run_python_script(script_path: Path, timeout: int = 120) -> tuple[bool, list[str]]:
    completed = subprocess.run(
        [str(PLAYWRIGHT_PYTHON), "-X", "utf8", str(script_path)],
        cwd=str(ROOT_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        creationflags=get_creation_flags(),
    )
    lines = [f"[命令] {PLAYWRIGHT_PYTHON} {script_path}", *trim_lines(completed.stdout or "", limit=180)]
    lines.append(f"[退出码] {completed.returncode}")
    return completed.returncode == 0, lines


def run_api_contract_test() -> tuple[bool, list[str]]:
    url = f"http://127.0.0.1:{BACKEND_PORT}/student/selectPage?pageNum=1&pageSize=10"
    logs = [f"[API] GET {url}", "[API] 不携带 JWT，验证接口是否阻断越权访问。"]
    try:
        request = urllib.request.Request(url, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(request, timeout=8) as response:
            body = response.read(800).decode("utf-8", errors="replace")
            logs.append(f"[API] HTTP {response.status}")
            logs.append(body)
            return response.status in {401, 403}, logs
    except urllib.error.HTTPError as exc:
        body = exc.read(800).decode("utf-8", errors="replace")
        logs.append(f"[API] HTTP {exc.code}")
        logs.append(body)
        return exc.code in {401, 403}, logs
    except Exception as exc:  # noqa: BLE001
        logs.append(f"[API] 请求失败：{exc}")
        return False, logs


def run_maven_unit_tests() -> tuple[bool, list[str]]:
    mvn_cmd = shutil.which("mvn.cmd") or shutil.which("mvn")
    if not mvn_cmd:
        return False, ["[JUnit] 未找到 Maven，无法真实运行单元测试。"]
    completed = subprocess.run(
        [mvn_cmd, "-q", "test"],
        cwd=str(SPRINGBOOT_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=180,
        creationflags=get_creation_flags(),
    )
    lines = ["[JUnit] 执行 mvn -q test", *trim_lines(completed.stdout or "", limit=180)]
    lines.append(f"[退出码] {completed.returncode}")
    return completed.returncode == 0, lines


def build_playwright_script(test_type: str, scenario: str, screenshot_file: Path) -> str:
    if test_type == "ai-generated":
        ai_code = generate_playwright_code_with_qwen(scenario, screenshot_file)
        if ai_code:
            return ai_code
    if test_type == "workflow":
        return workflow_script(screenshot_file)
    return login_script(screenshot_file)


def generate_playwright_code_with_qwen(scenario: str, screenshot_file: Path) -> str:
    api_key = os.getenv("DASHSCOPE_API_KEY", "")
    if not api_key or api_key == "your_qwen_api_key_here":
        return ai_template_script(scenario, screenshot_file)
    try:
        llm = QwenLLM.from_env()
        prompt = f"""
请生成一个可直接运行的 Python Playwright 脚本，用于测试 Vue 在线考试系统。
要求：
1. 使用 sync_playwright。
2. 访问 http://127.0.0.1:5173/#/login。
3. 尽量覆盖用户场景：{scenario or "管理员登录并进入控制台"}。
4. 成功或失败都必须截图到：{screenshot_file}
5. 输出清晰中文日志，失败时 raise。
6. 只输出 Python 代码，不要解释。
"""
        content = llm.chat("你是资深测试自动化工程师，只输出可运行 Python 代码。", prompt)
        return extract_code(content) or ai_template_script(scenario, screenshot_file)
    except Exception:
        return ai_template_script(scenario, screenshot_file)


def login_script(screenshot_file: Path) -> str:
    return f'''from pathlib import Path
import re
import time
from playwright.sync_api import sync_playwright

SCREENSHOT = Path(r"{screenshot_file}")

def solve_slider(page):
    try:
        page.wait_for_selector(".puzzle-verify-container", timeout=6000)
        style = page.locator(".check-before").get_attribute("style") or ""
        match = re.search(r"left:\\s*(\\d+)px", style)
        handle = page.locator(".drag-child")
        box = handle.bounding_box()
        if not match or not box:
            print("[E2E] 未识别到滑块坐标，跳过自动拖动。")
            return
        distance = int(match.group(1))
        start_x = box["x"] + box["width"] / 2
        start_y = box["y"] + box["height"] / 2
        page.mouse.move(start_x, start_y)
        page.mouse.down()
        for i in range(1, 16):
            page.mouse.move(start_x + distance * i / 15, start_y)
            time.sleep(0.02)
        page.mouse.up()
        print("[E2E] 滑块验证动作已执行。")
    except Exception as exc:
        print(f"[E2E] 滑块验证未出现或处理失败：{{exc}}")

def run():
    SCREENSHOT.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={{"width": 1366, "height": 820}})
        try:
            print("[E2E] 打开在线考试系统登录页")
            page.goto("http://127.0.0.1:5173/#/login", wait_until="networkidle", timeout=30000)
            print("[E2E] 选择管理员角色并填写账号")
            try:
                page.click("label:has(input[value='ADMIN'])", timeout=5000)
            except Exception:
                print("[E2E] 未找到角色单选控件，继续尝试表单登录。")
            page.fill(".login-form input[type='text']", "admin")
            page.fill(".login-form input[type='password']", "admin")
            page.click("button.login-btn")
            solve_slider(page)
            print("[E2E] 等待进入管理员控制台")
            page.wait_for_url("**/manager/home", timeout=18000)
            page.wait_for_load_state("networkidle", timeout=15000)
            page.screenshot(path=str(SCREENSHOT), full_page=True)
            print(f"[E2E] 登录流程通过，截图已保存：{{SCREENSHOT}}")
        except Exception:
            page.screenshot(path=str(SCREENSHOT), full_page=True)
            raise
        finally:
            browser.close()

if __name__ == "__main__":
    run()
'''


def workflow_script(screenshot_file: Path) -> str:
    return f'''from pathlib import Path
from playwright.sync_api import sync_playwright

SCREENSHOT = Path(r"{screenshot_file}")

def run():
    SCREENSHOT.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={{"width": 1440, "height": 900}})
        try:
            print("[工作流] 进入登录页，验证多角色考试系统可访问")
            page.goto("http://127.0.0.1:5173/#/login", wait_until="networkidle", timeout=30000)
            print("[工作流] 检查登录表单、角色入口和考试系统静态资源")
            assert page.locator("input").count() >= 2, "登录页输入框数量不足"
            page.screenshot(path=str(SCREENSHOT), full_page=True)
            print("[工作流] 多角色流程入口检查通过。后续可扩展教师发卷、学生答题、成绩回写链路。")
        except Exception:
            page.screenshot(path=str(SCREENSHOT), full_page=True)
            raise
        finally:
            browser.close()

if __name__ == "__main__":
    run()
'''


def ai_template_script(scenario: str, screenshot_file: Path) -> str:
    scenario_text = (scenario or "管理员登录并查看控制台").replace('"', "'")
    return f'''from pathlib import Path
from playwright.sync_api import sync_playwright

SCENARIO = "{scenario_text}"
SCREENSHOT = Path(r"{screenshot_file}")

def run():
    SCREENSHOT.parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={{"width": 1366, "height": 820}})
        try:
            print(f"[AI生成场景] 开始执行：{{SCENARIO}}")
            page.goto("http://127.0.0.1:5173/#/login", wait_until="networkidle", timeout=30000)
            assert page.locator("input").count() >= 2, "登录页输入框数量不足"
            page.screenshot(path=str(SCREENSHOT), full_page=True)
            print("[AI生成场景] 场景入口验证完成，截图已保存。")
        except Exception:
            page.screenshot(path=str(SCREENSHOT), full_page=True)
            raise
        finally:
            browser.close()

if __name__ == "__main__":
    run()
'''


def api_test_code() -> str:
    return """import urllib.request
import urllib.error

url = "http://127.0.0.1:9090/student/selectPage?pageNum=1&pageSize=10"
request = urllib.request.Request(url, headers={"Content-Type": "application/json"})
try:
    urllib.request.urlopen(request, timeout=8)
    raise AssertionError("未授权请求不应成功")
except urllib.error.HTTPError as exc:
    assert exc.code in (401, 403)
    print("API 越权拦截通过")
"""


def junit_command_note() -> str:
    return """# 质量中心真实执行命令
cd C:\\Users\\1\\Desktop\\SoftwareTestProject\\Project\\springboot
mvn -q test

# 目的
运行 Spring Boot 项目的 JUnit / Mockito 单元测试集合。
若本地未安装 Maven，预检会直接阻断并给出修复建议。
"""


def build_ai_report(test_label: str, logs: str, success: bool, scenario: str) -> str:
    api_key = os.getenv("DASHSCOPE_API_KEY", "")
    if api_key and api_key != "your_qwen_api_key_here":
        try:
            llm = QwenLLM.from_env()
            prompt = f"""
测试类型：{test_label}
业务场景：{scenario or "默认质量中心测试"}
执行结果：{"成功" if success else "失败"}
日志：
{logs[-5000:]}

请输出一份面向项目经理的中文测试分析报告，包含：测试结论、暴露风险、对需求/计划/质量保证的影响、下一步建议。
"""
            return llm.chat("你是软件项目质量经理，输出简洁、结构化中文报告。", prompt).strip()
        except Exception:
            pass
    conclusion = "通过" if success else "未通过"
    risk = "核心链路可继续纳入回归集。" if success else "需要先处理环境或业务流程阻断，再安排回归验证。"
    return (
        f"### 测试结论\n"
        f"- {test_label}：{conclusion}\n\n"
        f"### 项目管理影响\n"
        f"- {risk}\n"
        f"- 建议 PM 将本次执行日志、截图和生成脚本归档为质量保证过程资产。\n\n"
        f"### 下一步\n"
        f"- 若失败，优先检查预检阻断项、端口占用、数据库容器和前后端服务启动日志。\n"
    )


def is_port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.6)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def wait_for_port(port: int, timeout: int, label: str) -> list[str]:
    start = time.time()
    while time.time() - start < timeout:
        if is_port_open(port):
            return [f"[{label}] 端口 {port} 已就绪。"]
        time.sleep(1.2)
    return [f"[{label}] 等待端口 {port} 超时，请查看服务日志。"]


def pids_on_port(port: int) -> list[str]:
    try:
        completed = subprocess.run(
            ["netstat", "-ano"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=6,
            creationflags=get_creation_flags(),
        )
    except Exception:
        return []
    pids: set[str] = set()
    for line in (completed.stdout or "").splitlines():
        if f":{port}" not in line or "LISTENING" not in line.upper():
            continue
        parts = line.split()
        if parts:
            pids.add(parts[-1])
    return sorted(pids)


def process_name(pid: str) -> str:
    if not pid:
        return ""
    try:
        completed = subprocess.run(
            ["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            creationflags=get_creation_flags(),
        )
        line = (completed.stdout or "").strip().splitlines()[0]
        return line.split('","')[0].strip('"')
    except Exception:
        return pid


def backend_looks_expected() -> bool:
    for url in [
        f"http://127.0.0.1:{BACKEND_PORT}/actuator/health",
        f"http://127.0.0.1:{BACKEND_PORT}/",
    ]:
        try:
            with urllib.request.urlopen(url, timeout=1.2) as response:
                return response.status < 500
        except urllib.error.HTTPError as exc:
            return exc.code < 500
        except Exception:
            continue
    return False


def frontend_looks_expected() -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{FRONTEND_PORT}/", timeout=1.2) as response:
            body = response.read(600).decode("utf-8", errors="replace").lower()
            return response.status < 500 and ("vite" in body or "<div id=\"app\"" in body or "vue" in body)
    except Exception:
        return False


def extract_code(content: str) -> str:
    match = re.search(r"```(?:python)?\s*(.*?)```", content, re.S | re.I)
    code = match.group(1) if match else content
    code = code.strip()
    if "sync_playwright" not in code or "screenshot" not in code:
        return ""
    return code


def trim_lines(text: str, limit: int = 80) -> list[str]:
    lines = [line.rstrip() for line in text.splitlines() if line.strip()]
    if len(lines) > limit:
        return [*lines[: limit // 2], "... 日志过长，已截断 ...", *lines[-limit // 2 :]]
    return lines


def get_creation_flags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0)
