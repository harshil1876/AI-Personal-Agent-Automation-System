import datetime
import json
import os
import re
import shutil
import urllib.request

VIDEOS_AI_ROOT = r"c:\Users\Harshil\Videos AI"
BACKUP_DIR = os.path.join(VIDEOS_AI_ROOT, ".content-os-backups")

ALLOWED_TARGETS = {
    "channel-strategy.md": os.path.join(VIDEOS_AI_ROOT, "channel-os", "channel-strategy.md"),
    "viral-script-pod/SKILL.md": os.path.join(VIDEOS_AI_ROOT, ".agents", "skills", "viral-script-pod", "SKILL.md"),
    "channel-video-edit/SKILL.md": os.path.join(VIDEOS_AI_ROOT, ".agents", "skills", "channel-video-edit", "SKILL.md"),
}
ANALYTICS_LOG_PATH = os.path.join(VIDEOS_AI_ROOT, "channel-os", "analytics-log.md")


def _notion_req(token: str, method: str, path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        f"https://api.notion.com/v1{path}",
        data=data,
        headers={
            "Authorization": f"Bearer {token}",
            "Notion-Version": "2022-06-28",
            "Content-Type": "application/json",
        },
        method=method,
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _get_text(prop: dict | None) -> str:
    if not prop:
        return ""
    ptype = prop.get("type")
    if ptype == "title":
        return "".join(x.get("plain_text", "") for x in prop.get("title", [])).strip()
    if ptype == "rich_text":
        return "".join(x.get("plain_text", "") for x in prop.get("rich_text", [])).strip()
    if ptype == "select":
        return (prop.get("select") or {}).get("name", "").strip()
    if ptype == "date":
        return (prop.get("date") or {}).get("start", "").strip()
    return ""


def _backup_file(path: str):
    os.makedirs(BACKUP_DIR, exist_ok=True)
    ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    base = os.path.basename(path)
    parent = os.path.basename(os.path.dirname(path))
    shutil.copy2(path, os.path.join(BACKUP_DIR, f"{ts}_{parent}_{base}"))


def _append_under_heading(content: str, heading: str, bullet_line: str, tag: str) -> tuple[str, bool]:
    if tag in content:
        return content, False

    pattern = re.compile(rf"(^##\s+{re.escape(heading)}\s*$)", re.MULTILINE)
    match = pattern.search(content)
    if not match:
        # Heading doesn't exist yet (e.g. viral-script-pod/SKILL.md ## House rules) -> add cleanly at end
        sep = "" if content.endswith("\n\n") else ("\n" if content.endswith("\n") else "\n\n")
        return f"{content}{sep}## {heading}\n{bullet_line}\n", True

    # Find the next `## ` heading after this section, or EOF
    after_heading_pos = match.end()
    next_heading = re.search(r"^##\s+", content[after_heading_pos:], re.MULTILINE)
    if next_heading:
        insert_pos = after_heading_pos + next_heading.start()
        before = content[:insert_pos].rstrip("\r\n")
        after = content[insert_pos:]
        return f"{before}\n{bullet_line}\n\n{after}", True
    else:
        return f"{content.rstrip()}\n{bullet_line}\n", True


def _insert_analytics_row(row_md: str, tag: str) -> bool:
    if not os.path.exists(ANALYTICS_LOG_PATH):
        return False
    with open(ANALYTICS_LOG_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    if tag in content:
        return False

    _backup_file(ANALYTICS_LOG_PATH)

    # Remove the placeholder row on the first real write
    content = re.sub(r"^\|[^\n]*First video pending[^\n]*\|\r?\n?", "", content, flags=re.MULTILINE)

    # Insert right above `## Diagnostic Playbook`
    marker = re.search(r"^##\s+Diagnostic Playbook", content, re.MULTILINE)
    if marker:
        before = content[:marker.start()].rstrip("\r\n")
        after = content[marker.start():]
        new_content = f"{before}\n{row_md} {tag}\n\n{after}"
    else:
        new_content = f"{content.rstrip()}\n{row_md} {tag}\n"

    with open(ANALYTICS_LOG_PATH, "w", encoding="utf-8") as f:
        f.write(new_content)
    return True


def sync_approved_update(notion_token: str, page_id: str, analytics_row: dict | None = None) -> dict:
    # 1. Re-verify directly with Notion that Status == "Approved"
    page = _notion_req(notion_token, "GET", f"/pages/{page_id}")
    props = page.get("properties") or {}
    status = _get_text(props.get("Status"))
    if status != "Approved":
        return {
            "ok": False,
            "code": 403,
            "error": f"Refused sync: Notion Status is '{status}', must be 'Approved'.",
        }

    target_file = _get_text(props.get("Target File"))
    proposed_rule = _get_text(props.get("Proposed Rule"))
    reason = _get_text(props.get("Reason (Data Evidence)"))
    date_str = (_get_text(props.get("Date")) or datetime.datetime.now().strftime("%Y-%m-%d"))[:10]

    if target_file not in ALLOWED_TARGETS:
        return {
            "ok": False,
            "code": 400,
            "error": f"Target File '{target_file}' is not in the allowed Videos AI allowlist.",
        }
    if not proposed_rule:
        return {"ok": False, "code": 400, "error": "Proposed Rule is empty."}

    short_id = page_id.replace("-", "")[:12]
    tag = f"<!-- content-os:update-{short_id} -->"
    written_files = []

    # 2. Always append to channel-strategy.md under `## CEO-Approved Engine Updates Log`
    strategy_path = ALLOWED_TARGETS["channel-strategy.md"]
    with open(strategy_path, "r", encoding="utf-8") as f:
        strat_content = f.read()
    reason_suffix = f" *(Evidence: {reason})*" if reason else ""
    strat_bullet = f"- `{date_str}` · [{target_file}] {proposed_rule}{reason_suffix} {tag}"
    new_strat, changed = _append_under_heading(strat_content, "CEO-Approved Engine Updates Log", strat_bullet, tag)
    if changed:
        _backup_file(strategy_path)
        with open(strategy_path, "w", encoding="utf-8") as f:
            f.write(new_strat)
        written_files.append("channel-os/channel-strategy.md")

    # 3. If target is a SKILL.md file, also append under `## House rules`
    if target_file != "channel-strategy.md":
        skill_path = ALLOWED_TARGETS[target_file]
        with open(skill_path, "r", encoding="utf-8") as f:
            skill_content = f.read()
        skill_bullet = f"- `{date_str}` · {proposed_rule}{reason_suffix} {tag}"
        new_skill, s_changed = _append_under_heading(skill_content, "House rules", skill_bullet, tag)
        if s_changed:
            _backup_file(skill_path)
            with open(skill_path, "w", encoding="utf-8") as f:
                f.write(new_skill)
            written_files.append(f".agents/skills/{target_file}")

    # 4. Optional analytics summary row in channel-os/analytics-log.md
    if analytics_row:
        def esc(v):
            return str(v if v is not None else "—").replace("|", "/").replace("\n", " ").strip() or "—"
        row_md = (
            f"| {esc(analytics_row.get('date') or date_str)} "
            f"| {esc(analytics_row.get('video_id'))} "
            f"| {esc(analytics_row.get('format'))} "
            f"| {esc(analytics_row.get('title'))} "
            f"| {esc(analytics_row.get('views'))} "
            f"| {esc(analytics_row.get('ctr'))} "
            f"| {esc(analytics_row.get('avd'))} "
            f"| {esc(analytics_row.get('diagnosis'))} "
            f"| {esc(proposed_rule)} |"
        )
        if _insert_analytics_row(row_md, tag):
            written_files.append("channel-os/analytics-log.md")

    # 5. Mark Notion Status = "Synced to Videos AI" and Synced At = now
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    _notion_req(
        notion_token,
        "PATCH",
        f"/pages/{page_id}",
        {
            "properties": {
                "Status": {"select": {"name": "Synced to Videos AI"}},
                "Synced At": {"date": {"start": now_iso}},
            }
        },
    )

    return {
        "ok": True,
        "code": 200,
        "page_id": page_id,
        "target_file": target_file,
        "written_files": written_files,
        "synced_at": now_iso,
        "idempotent_skip": len(written_files) == 0,
    }
