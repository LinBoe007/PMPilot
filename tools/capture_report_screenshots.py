from __future__ import annotations

import asyncio
import base64
import json
import shutil
import subprocess
import tempfile
import time
from io import BytesIO
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageOps
import websockets


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "report_assets"
PORT = 9223
APP_URL = "http://localhost:8601/"
CHROME_CANDIDATES = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]


class Cdp:
    def __init__(self, websocket_url: str) -> None:
        self.websocket_url = websocket_url
        self.websocket = None
        self.next_id = 1

    async def __aenter__(self) -> "Cdp":
        self.websocket = await websockets.connect(self.websocket_url, max_size=48 * 1024 * 1024)
        return self

    async def __aexit__(self, *_args) -> None:
        await self.websocket.close()

    async def call(self, method: str, params: dict | None = None) -> dict:
        msg_id = self.next_id
        self.next_id += 1
        await self.websocket.send(json.dumps({"id": msg_id, "method": method, "params": params or {}}))
        while True:
            raw = await self.websocket.recv()
            data = json.loads(raw)
            if data.get("id") == msg_id:
                if "error" in data:
                    raise RuntimeError(f"{method}: {data['error']}")
                return data.get("result", {})


def open_json(url: str, method: str = "GET") -> object:
    req = Request(url, method=method)
    with urlopen(req, timeout=10) as response:
        return json.loads(response.read().decode("utf-8"))


def reset_mock_data() -> None:
    try:
        open_json(f"{APP_URL.rstrip('/')}/api/mock-data/reset", method="POST")
    except Exception:
        pass


def find_chrome() -> Path:
    for path in CHROME_CANDIDATES:
        if path.exists():
            return path
    found = shutil.which("chrome") or shutil.which("msedge")
    if found:
        return Path(found)
    raise FileNotFoundError("Chrome or Edge executable was not found.")


def launch_chrome() -> subprocess.Popen:
    chrome = find_chrome()
    user_dir = Path(tempfile.mkdtemp(prefix="ra_rag_report_chrome_"))
    return subprocess.Popen(
        [
            str(chrome),
            "--headless=new",
            f"--remote-debugging-port={PORT}",
            f"--user-data-dir={user_dir}",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            "--window-size=1700,1200",
            APP_URL,
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def wait_for_cdp() -> str:
    deadline = time.time() + 20
    while time.time() < deadline:
        try:
            tabs = open_json(f"http://127.0.0.1:{PORT}/json/list")
            for tab in tabs:
                if tab.get("type") == "page":
                    return tab["webSocketDebuggerUrl"]
        except Exception:
            time.sleep(0.25)
    raise TimeoutError("Timed out waiting for Chrome DevTools Protocol.")


async def evaluate(cdp: Cdp, expression: str, timeout: int = 30_000) -> dict:
    return await cdp.call(
        "Runtime.evaluate",
        {
            "expression": expression,
            "awaitPromise": True,
            "returnByValue": True,
            "timeout": timeout,
        },
    )


async def full_page_image(cdp: Cdp) -> Image.Image:
    result = await cdp.call(
        "Page.captureScreenshot",
        {"format": "png", "fromSurface": True, "captureBeyondViewport": True},
    )
    return Image.open(BytesIO(base64.b64decode(result["data"]))).convert("RGB")


async def screenshot_selector(
    cdp: Cdp,
    selector: str,
    filename: str,
    padding: int = 14,
    max_height: int | None = None,
    border: bool = True,
) -> None:
    rect_result = await evaluate(
        cdp,
        f"""
        (() => {{
          const el = document.querySelector({json.dumps(selector)});
          if (!el) throw new Error("selector not found: {selector}");
          el.scrollIntoView({{ block: "center", inline: "nearest" }});
          const rect = el.getBoundingClientRect();
          return {{
            x: rect.left + window.scrollX,
            y: rect.top + window.scrollY,
            width: rect.width,
            height: rect.height
          }};
        }})()
        """,
    )
    await asyncio.sleep(0.25)
    rect = rect_result["result"]["value"]
    image = await full_page_image(cdp)
    left = max(0, int(rect["x"] - padding))
    top = max(0, int(rect["y"] - padding))
    right = min(image.width, int(rect["x"] + rect["width"] + padding))
    desired_bottom = int(rect["y"] + rect["height"] + padding)
    if max_height is not None:
        desired_bottom = min(desired_bottom, top + max_height)
    bottom = min(image.height, desired_bottom)
    if right <= left or bottom <= top:
        raise RuntimeError(f"Invalid crop for {selector}: {(left, top, right, bottom)} in {image.size}")
    crop = image.crop((left, top, right, bottom))
    if border:
        crop = ImageOps.expand(crop, border=2, fill=(225, 232, 240))
    crop.save(ASSETS / filename)


async def prepare_single_analysis(cdp: Cdp) -> None:
    await evaluate(
        cdp,
        """
        (async () => {
          const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
          const until = async (fn, limit = 30000) => {
            const start = Date.now();
            while (Date.now() - start < limit) {
              if (fn()) return true;
              await wait(300);
            }
            throw new Error("condition timed out");
          };
          localStorage.clear();
          await wait(300);
          location.reload();
          await until(() => (document.querySelector("#projectPickerName")?.textContent || "").includes("智考云"));
          await until(() => (document.querySelector("#mReview")?.textContent || "").trim() !== "-");
          await until(() => (document.querySelector("#pmActionCenter")?.textContent || "").includes("本周优先推动"));
          document.querySelector("#inputDrawerClose")?.click();
          await wait(350);
          window.scrollTo(0, 0);
          await wait(500);
          return {
            health: document.querySelector("#mHealth")?.textContent,
            cards: document.querySelectorAll(".kanban-card").length
          };
        })()
        """,
    )


async def switch_view(cdp: Cdp, view: str) -> None:
    await evaluate(
        cdp,
        f"""
        (async () => {{
          const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
          const btn = document.querySelector(`[data-view-tab="{view}"]`);
          if (!btn) throw new Error("view tab not found: {view}");
          btn.click();
          await wait(450);
          window.scrollTo(0, 0);
          await wait(150);
          return document.querySelector("#pageTitle")?.textContent || "";
        }})()
        """,
    )


async def refine_and_confirm(cdp: Cdp) -> None:
    await switch_view(cdp, "review")
    await evaluate(
        cdp,
        """
        (async () => {
          const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
          const until = async (fn, limit = 30000) => {
            const start = Date.now();
            while (Date.now() - start < limit) {
              if (fn()) return true;
              await wait(300);
            }
            throw new Error("condition timed out");
          };
          const answer = document.querySelector("#clarifyAnswer");
          if (answer) {
            answer.value = "业务方确认：P95 响应时间小于 2 秒，最大并发 500；失败时展示明确错误原因，记录接口失败日志，并提供异常场景回归用例。";
            answer.dispatchEvent(new Event("input", { bubbles: true }));
          }
          document.querySelector("#refineBtn")?.click();
          await until(() => !document.querySelector(".refined-result")?.classList.contains("hidden"));
          const editor = document.querySelector("#pmEditText");
          if (editor) {
            editor.value = "PM确认版：该需求在 500 并发下满足 P95 响应时间小于 2 秒；接口失败时展示明确错误原因，记录失败日志，并补充异常场景回归测试。";
            editor.dispatchEvent(new Event("input", { bubbles: true }));
          }
          document.querySelector("#confirmEditBtn")?.click();
          await wait(500);
          return document.querySelector("#kanbanSummary")?.textContent || "";
        })()
        """,
    )


async def prepare_compare(cdp: Cdp) -> None:
    await switch_view(cdp, "changes")
    await evaluate(
        cdp,
        """
        (async () => {
          const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
          const until = async (fn, limit = 30000) => {
            const start = Date.now();
            while (Date.now() - start < limit) {
              if (fn()) return true;
              await wait(300);
            }
            throw new Error("condition timed out");
          };
          document.querySelector("#loadCompareSampleBtn").click();
          await wait(300);
          document.querySelector("#compareBtn").click();
          await until(() => {
            const text = document.querySelector("#compareSummary")?.textContent || "";
            return text.includes("返工");
          });
          await wait(500);
          return document.querySelector("#compareSummary")?.textContent || "";
        })()
        """,
    )


async def prepare_quality(cdp: Cdp) -> None:
    await switch_view(cdp, "quality")
    await evaluate(
        cdp,
        """
        (async () => {
          const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
          const until = async (fn, limit = 30000) => {
            const start = Date.now();
            while (Date.now() - start < limit) {
              if (fn()) return true;
              await wait(300);
            }
            throw new Error("condition timed out");
          };
          document.querySelector("#qualityPreflightBtn")?.click();
          await until(() => (document.querySelector("#qualityEnvStatus")?.textContent || "").trim() !== "未预检");
          await wait(500);
          return document.querySelector("#qualityEnvStatus")?.textContent || "";
        })()
        """,
    )


async def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    proc = launch_chrome()
    try:
        websocket_url = wait_for_cdp()
        async with Cdp(websocket_url) as cdp:
            await cdp.call("Page.enable")
            await cdp.call("Runtime.enable")
            await cdp.call(
                "Emulation.setDeviceMetricsOverride",
                {"width": 1700, "height": 1200, "deviceScaleFactor": 1, "mobile": False},
            )
            await cdp.call("Page.navigate", {"url": APP_URL})
            await asyncio.sleep(1.5)

            await prepare_single_analysis(cdp)
            await screenshot_selector(cdp, ".side-nav", "demo_multi_project_workspace.png", padding=10, max_height=1120)
            await screenshot_selector(cdp, ".topbar", "demo_dashboard.png", padding=10)
            await screenshot_selector(cdp, ".metrics", "demo_metrics.png", padding=10)
            await screenshot_selector(cdp, ".pm-action-panel", "demo_pm_action_center.png", padding=12, max_height=760)

            await switch_view(cdp, "planning")
            await screenshot_selector(cdp, ".plan-panel", "demo_plan_center.png", padding=12, max_height=980)
            await screenshot_selector(cdp, "#wbsPanel", "demo_wbs_panel.png", padding=12, max_height=760)
            await screenshot_selector(cdp, "#ganttPanel", "demo_gantt_panel.png", padding=12, max_height=760)
            await screenshot_selector(cdp, "#controlTowerPanel", "demo_control_tower.png", padding=12, max_height=620)
            await screenshot_selector(cdp, ".decision-panel", "demo_pm_decision.png", padding=12, max_height=1050)
            await screenshot_selector(cdp, "#riskMatrix", "demo_risk_matrix.png", padding=12, max_height=620)

            await switch_view(cdp, "review")
            await screenshot_selector(cdp, "#reviewQueue", "demo_review_queue.png", padding=12, max_height=760)
            await screenshot_selector(cdp, ".collab-panel", "demo_collab_dashboard.png", padding=12, max_height=1050)
            await screenshot_selector(cdp, "#kanbanBoard", "demo_kanban_board.png", padding=12, max_height=760)
            await screenshot_selector(cdp, "#refinePanel", "demo_refine_panel.png", padding=12, max_height=680)

            await switch_view(cdp, "rag")
            await screenshot_selector(cdp, ".evidence-panel", "demo_rag_outputs.png", padding=12, max_height=900)
            await screenshot_selector(cdp, "#ragGraph", "demo_rag_graph.png", padding=12, max_height=560)
            await screenshot_selector(cdp, "#historyEvidencePanel", "demo_history_evidence.png", padding=12, max_height=760)

            await switch_view(cdp, "team")
            await screenshot_selector(cdp, ".assignment-panel", "demo_assignment_center.png", padding=12, max_height=1050)
            await screenshot_selector(cdp, "#teamProfilePanel", "demo_team_profile.png", padding=12, max_height=520)
            await screenshot_selector(cdp, "#assignmentPanel", "demo_assignment_table.png", padding=12, max_height=760)

            await prepare_quality(cdp)
            await screenshot_selector(cdp, ".quality-panel", "demo_quality_center.png", padding=12, max_height=1050)
            await screenshot_selector(cdp, "#qualityDecisionPanel", "demo_quality_decision.png", padding=12, max_height=520)

            await switch_view(cdp, "deliverables")
            await screenshot_selector(cdp, "#outputPanel", "demo_output_panel.png", padding=12, max_height=900)

            await refine_and_confirm(cdp)
            await switch_view(cdp, "review")
            await screenshot_selector(cdp, ".collab-panel", "demo_kanban_refine.png", padding=12, max_height=1050)
            await switch_view(cdp, "deliverables")
            await screenshot_selector(cdp, ".editable-panel", "demo_editable_center.png", padding=12, max_height=820)
            await screenshot_selector(cdp, "#editableCenter", "demo_editable_detail.png", padding=12, max_height=760)

            await prepare_compare(cdp)
            await screenshot_selector(cdp, ".change-management-panel", "demo_version_compare.png", padding=12, max_height=1050)
            await screenshot_selector(cdp, "#versionComparePanel", "demo_version_compare_detail.png", padding=12, max_height=880)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


if __name__ == "__main__":
    asyncio.run(main())
