from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any


DB_PATH = Path(__file__).resolve().parents[1] / "data" / "app.db"
DEFAULT_PROJECT_NAME = "智考云-新一代教考分离在线考试系统"
DEFAULT_PROJECT_DESC = "平台默认展示案例：在线考试系统，覆盖题库、组卷、考试、监考、阅卷、报表和质量管理。"


def now_iso() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def connect(db_path: Path | None = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with connect() as conn:
        conn.executescript(
            """
            create table if not exists projects (
                project_id integer primary key autoincrement,
                name text not null,
                description text default '',
                status text default '进行中',
                prd_text text default '',
                analysis_json text default '',
                compare_json text default '',
                kanban_json text default '{}',
                pm_edits_json text default '{}',
                created_at text not null,
                updated_at text not null,
                last_analyzed_at text default ''
            );

            create table if not exists knowledge_cases (
                case_id text primary key,
                project_name text not null,
                case_type text not null,
                module text not null,
                title text not null,
                summary text not null,
                impact_level text not null,
                affected_modules text not null,
                rework_hours integer default 0,
                risk_reason text default '',
                recommended_action text default '',
                tags text default '[]',
                created_at text not null
            );

            create table if not exists team_members (
                member_id text primary key,
                name text not null,
                role text not null,
                skills text not null,
                experience_level text not null,
                weekly_capacity_hours integer not null,
                current_load_hours integer not null,
                quality_score real default 80,
                active integer default 1
            );

            create table if not exists member_history (
                history_id text primary key,
                member_id text not null,
                project_name text not null,
                task_type text not null,
                module text not null,
                estimated_hours integer not null,
                actual_hours integer not null,
                bug_count integer default 0,
                quality_result text default '通过',
                created_at text not null
            );

            create table if not exists assignment_overrides (
                override_id integer primary key autoincrement,
                project_id integer not null,
                task_id text not null,
                owner_member_id text default '',
                owner_name text default '',
                estimated_hours integer default 0,
                priority text default '',
                note text default '',
                status text default 'edited',
                updated_at text not null,
                unique(project_id, task_id)
            );

            create table if not exists quality_test_runs (
                run_id integer primary key autoincrement,
                project_id integer not null,
                test_type text not null,
                scenario text default '',
                status text not null,
                started_at text not null,
                finished_at text default '',
                duration_seconds real default 0,
                log_text text default '',
                generated_code text default '',
                ai_report text default '',
                screenshot_path text default '',
                error_message text default ''
            );
            """
        )


def row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return dict(row)


def json_load(value: str | None, default: Any) -> Any:
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


def json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False)


def list_projects() -> list[dict[str, Any]]:
    init_db()
    with connect() as conn:
        rows = conn.execute(
            """
            select project_id, name, description, status, created_at, updated_at, last_analyzed_at
            from projects order by updated_at desc, project_id desc
            """
        ).fetchall()
    return [row_to_dict(row) for row in rows]


def get_project(project_id: int) -> dict[str, Any] | None:
    init_db()
    with connect() as conn:
        row = conn.execute("select * from projects where project_id = ?", (project_id,)).fetchone()
    if not row:
        return None
    data = row_to_dict(row)
    for key in ["analysis_json", "compare_json", "kanban_json", "pm_edits_json"]:
        data[key.replace("_json", "")] = json_load(data.get(key), {} if key != "analysis_json" else None)
    return data


def create_project(name: str, description: str = "", status: str = "进行中") -> dict[str, Any]:
    init_db()
    stamp = now_iso()
    with connect() as conn:
        cursor = conn.execute(
            """
            insert into projects (name, description, status, created_at, updated_at)
            values (?, ?, ?, ?, ?)
            """,
            (name, description, status, stamp, stamp),
        )
        project_id = int(cursor.lastrowid)
    return get_project(project_id) or {}


def upsert_project_by_name(name: str, description: str = "", prd_text: str = "", status: str = "进行中") -> dict[str, Any]:
    init_db()
    stamp = now_iso()
    with connect() as conn:
        row = conn.execute("select project_id from projects where name = ?", (name,)).fetchone()
        if row:
            project_id = int(row["project_id"])
            conn.execute(
                """
                update projects
                set description = ?,
                    status = ?,
                    prd_text = coalesce(nullif(?, ''), prd_text),
                    updated_at = ?
                where project_id = ?
                """,
                (description, status, prd_text, stamp, project_id),
            )
        else:
            cursor = conn.execute(
                """
                insert into projects (name, description, status, prd_text, created_at, updated_at)
                values (?, ?, ?, ?, ?, ?)
                """,
                (name, description, status, prd_text, stamp, stamp),
            )
            project_id = int(cursor.lastrowid)
    return get_project(project_id) or {}


def upsert_knowledge_case(case: dict[str, Any]) -> dict[str, Any]:
    init_db()
    stamp = case.get("created_at") or now_iso()
    with connect() as conn:
        conn.execute(
            """
            insert into knowledge_cases
              (case_id, project_name, case_type, module, title, summary, impact_level,
               affected_modules, rework_hours, risk_reason, recommended_action, tags, created_at)
            values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            on conflict(case_id) do update set
              project_name = excluded.project_name,
              case_type = excluded.case_type,
              module = excluded.module,
              title = excluded.title,
              summary = excluded.summary,
              impact_level = excluded.impact_level,
              affected_modules = excluded.affected_modules,
              rework_hours = excluded.rework_hours,
              risk_reason = excluded.risk_reason,
              recommended_action = excluded.recommended_action,
              tags = excluded.tags,
              created_at = excluded.created_at
            """,
            (
                str(case.get("case_id", "")),
                str(case.get("project_name", "")),
                str(case.get("case_type", "")),
                str(case.get("module", "")),
                str(case.get("title", "")),
                str(case.get("summary", "")),
                str(case.get("impact_level", "中")),
                json_dump(case.get("affected_modules", [])),
                int(case.get("rework_hours", 0) or 0),
                str(case.get("risk_reason", "")),
                str(case.get("recommended_action", "")),
                json_dump(case.get("tags", [])),
                stamp,
            ),
        )
    return {"ok": True, "case_id": case.get("case_id", "")}


def ensure_default_project() -> dict[str, Any]:
    projects = list_projects()
    if projects:
        preferred = next((item for item in projects if DEFAULT_PROJECT_NAME in str(item.get("name", ""))), None)
        current = preferred or projects[0]
        return get_project(int(current["project_id"])) or current
    return create_project(DEFAULT_PROJECT_NAME, DEFAULT_PROJECT_DESC)


def save_project_snapshot(project_id: int, snapshot: dict[str, Any]) -> dict[str, Any]:
    init_db()
    stamp = now_iso()
    with connect() as conn:
        conn.execute(
            """
            update projects
            set prd_text = coalesce(?, prd_text),
                analysis_json = coalesce(?, analysis_json),
                compare_json = coalesce(?, compare_json),
                kanban_json = coalesce(?, kanban_json),
                pm_edits_json = coalesce(?, pm_edits_json),
                updated_at = ?,
                last_analyzed_at = coalesce(?, last_analyzed_at)
            where project_id = ?
            """,
            (
                snapshot.get("prd_text"),
                json_dump(snapshot["analysis"]) if "analysis" in snapshot else None,
                json_dump(snapshot["compare"]) if "compare" in snapshot else None,
                json_dump(snapshot["kanban"]) if "kanban" in snapshot else None,
                json_dump(snapshot["pm_edits"]) if "pm_edits" in snapshot else None,
                stamp,
                stamp if snapshot.get("analysis") else None,
                project_id,
            ),
        )
    return get_project(project_id) or {}


def list_knowledge_cases(case_type: str | None = None) -> list[dict[str, Any]]:
    init_db()
    with connect() as conn:
        if case_type:
            rows = conn.execute(
                "select * from knowledge_cases where case_type = ? order by created_at desc",
                (case_type,),
            ).fetchall()
        else:
            rows = conn.execute("select * from knowledge_cases order by created_at desc").fetchall()
    cases = [row_to_dict(row) for row in rows]
    for item in cases:
        item["affected_modules"] = json_load(item.get("affected_modules"), [])
        item["tags"] = json_load(item.get("tags"), [])
    return cases


def list_team_members(active_only: bool = True) -> list[dict[str, Any]]:
    init_db()
    sql = "select * from team_members"
    if active_only:
        sql += " where active = 1"
    sql += " order by role, member_id"
    with connect() as conn:
        rows = conn.execute(sql).fetchall()
    members = [row_to_dict(row) for row in rows]
    for item in members:
        item["skills"] = json_load(item.get("skills"), [])
    return members


def list_member_history() -> list[dict[str, Any]]:
    init_db()
    with connect() as conn:
        rows = conn.execute("select * from member_history order by created_at desc").fetchall()
    return [row_to_dict(row) for row in rows]


def list_assignment_overrides(project_id: int) -> list[dict[str, Any]]:
    init_db()
    with connect() as conn:
        rows = conn.execute(
            "select * from assignment_overrides where project_id = ? order by updated_at desc",
            (project_id,),
        ).fetchall()
    return [row_to_dict(row) for row in rows]


def save_assignment_override(project_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    init_db()
    stamp = now_iso()
    with connect() as conn:
        conn.execute(
            """
            insert into assignment_overrides
              (project_id, task_id, owner_member_id, owner_name, estimated_hours, priority, note, status, updated_at)
            values (?, ?, ?, ?, ?, ?, ?, ?, ?)
            on conflict(project_id, task_id) do update set
              owner_member_id = excluded.owner_member_id,
              owner_name = excluded.owner_name,
              estimated_hours = excluded.estimated_hours,
              priority = excluded.priority,
              note = excluded.note,
              status = excluded.status,
              updated_at = excluded.updated_at
            """,
            (
                project_id,
                str(payload.get("task_id", "")),
                str(payload.get("owner_member_id", "")),
                str(payload.get("owner_name", "")),
                int(payload.get("estimated_hours", 0) or 0),
                str(payload.get("priority", "")),
                str(payload.get("note", "")),
                str(payload.get("status", "edited")),
                stamp,
            ),
        )
    return {"ok": True, "updated_at": stamp, **payload}


def create_quality_run(project_id: int, test_type: str, scenario: str = "") -> dict[str, Any]:
    init_db()
    stamp = now_iso()
    with connect() as conn:
        cursor = conn.execute(
            """
            insert into quality_test_runs (project_id, test_type, scenario, status, started_at)
            values (?, ?, ?, 'running', ?)
            """,
            (project_id, test_type, scenario, stamp),
        )
        run_id = int(cursor.lastrowid)
    return get_quality_run(run_id) or {}


def finish_quality_run(run_id: int, payload: dict[str, Any]) -> dict[str, Any]:
    init_db()
    stamp = now_iso()
    with connect() as conn:
        conn.execute(
            """
            update quality_test_runs
            set status = ?,
                finished_at = ?,
                duration_seconds = ?,
                log_text = ?,
                generated_code = ?,
                ai_report = ?,
                screenshot_path = ?,
                error_message = ?
            where run_id = ?
            """,
            (
                str(payload.get("status", "completed")),
                stamp,
                float(payload.get("duration_seconds", 0) or 0),
                str(payload.get("log_text", "")),
                str(payload.get("generated_code", "")),
                str(payload.get("ai_report", "")),
                str(payload.get("screenshot_path", "")),
                str(payload.get("error_message", "")),
                run_id,
            ),
        )
    return get_quality_run(run_id) or {}


def get_quality_run(run_id: int) -> dict[str, Any] | None:
    init_db()
    with connect() as conn:
        row = conn.execute("select * from quality_test_runs where run_id = ?", (run_id,)).fetchone()
    return row_to_dict(row) if row else None


def list_quality_runs(project_id: int | None = None, limit: int = 20) -> list[dict[str, Any]]:
    init_db()
    with connect() as conn:
        if project_id:
            rows = conn.execute(
                """
                select * from quality_test_runs
                where project_id = ?
                order by started_at desc, run_id desc
                limit ?
                """,
                (project_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                select * from quality_test_runs
                order by started_at desc, run_id desc
                limit ?
                """,
                (limit,),
            ).fetchall()
    return [row_to_dict(row) for row in rows]
