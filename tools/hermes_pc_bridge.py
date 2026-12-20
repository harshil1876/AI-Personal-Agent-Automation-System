import base64
import datetime
import json
import mimetypes
import os
import re
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from videos_ai_sync import sync_approved_update

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
HERMES_EXE = r"C:\Users\Harshil\Projects\hermes-agent\.venv\Scripts\hermes.exe"
PORT = int(os.environ.get("HERMES_BRIDGE_PORT", "8787"))

ALLOWED_PC_ROOTS = [
    os.path.realpath(r"C:\Users\Harshil\Projects"),
    os.path.realpath(r"C:\Users\Harshil\Videos AI"),
    os.path.realpath(r"C:\Users\Harshil\Downloads"),
]
AGENT_REPORTS_ROOT = os.path.realpath(r"C:\Users\Harshil\Downloads\Agent-Reports")

BLOCKED_NAME_RE = re.compile(
    r"(^\.env($|\.)|secret|token|credential|\.pem$|\.key$|\.p12$|\.pfx$|\.sqlite|id_rsa)",
    re.IGNORECASE,
)

SECRET_VALUE_PATTERNS = [
    re.compile(r"\bgsk_[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bsk-or-v1-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bsk-(?:proj-|poe-)?[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bnvapi-[A-Za-z0-9_-]{20,}\b"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{25,}\b"),
    re.compile(r"\bAQ\.Ab[0-9A-Za-z_-]{20,}\b"),
    re.compile(r"\bntn_[0-9A-Za-z_-]{20,}\b"),
    re.compile(r"\bEAA[A-Za-z0-9]{40,}\b"),
    re.compile(r"\bxox[baprs]-[0-9A-Za-z-]{15,}\b"),
    re.compile(r"\bapify_api_[0-9A-Za-z_-]{20,}\b"),
    re.compile(r"\bvidiq_[0-9A-Za-z_-]{15,}\b"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{15,}\.[A-Za-z0-9_-]{10,}\b"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
]

ALWAYS_BLOCKED_PROMPT_RE = re.compile(
    r"(\.env\b|api[_ -]?key|access[_ -]?token|refresh[_ -]?token|private[_ -]?key|password|secret[_ -]?key|print\s+env|\bdocuments\\|\bdocuments/|\\documents\b)",
    re.IGNORECASE,
)

MUTATION_PROMPT_RE = re.compile(
    r"(\bdelete\b|\bremove\b|\brm\s+-|\bdel\s+|\bremove-item\b|\boverwrite\b|\bmodify\b|\bedit\s+file|\bwrite\s+to\b|\brename\b|\bmove\s+file|\bgit\s+push|\bformat\b|\bshutdown\b|\btaskkill\b|\breg\s+add|\bchmod\b)",
    re.IGNORECASE,
)


def _redact_secrets(text: str) -> str:
    s = str(text or "")
    for pat in SECRET_VALUE_PATTERNS:
        s = pat.sub("[REDACTED_SECRET]", s)
    return s


def _contains_raw_secret(text: str) -> bool:
    s = str(text or "")
    return any(pat.search(s) for pat in SECRET_VALUE_PATTERNS)


def _check_prompt_guardrail(prompt: str, ceo_approved: bool = False):
    if ALWAYS_BLOCKED_PROMPT_RE.search(prompt or ""):
        return "Blocked by Security Guardrail: reading secrets, API keys, tokens, .env files, passwords, or the Documents folder is strictly forbidden."
    if not ceo_approved and MUTATION_PROMPT_RE.search(prompt or ""):
        return "CEO Permission Required: modifying, editing, overwriting, renaming, or deleting local files/system state is blocked until Harshil explicitly confirms in Slack."
    return None


def _resolve_safe_path(raw_path: str):
    """Allow ONLY C:\\Users\\Harshil\\Projects, Videos AI, or Downloads (never Documents or secret files)."""
    p = str(raw_path or "").strip().strip('"').strip("'")
    if not p:
        return None, "Missing path"
    lower = p.lower().replace("/", "\\")
    if lower.startswith("projects") or lower.startswith("videos ai") or lower.startswith("downloads"):
        p = os.path.join(r"C:\Users\Harshil", p)
    real = os.path.realpath(p)
    allowed = any(
        real.lower() == root.lower() or real.lower().startswith(root.lower() + os.sep)
        for root in ALLOWED_PC_ROOTS
    )
    if not allowed:
        return None, "Access denied: only Projects, Videos AI, and Downloads folders are allowed (Documents and system folders are blocked)."
    base = os.path.basename(real)
    if base and BLOCKED_NAME_RE.search(base):
        return None, f"Access denied: sensitive/secret file '{base}' is blocked."
    return real, None


def _write_report_pdf(pdf_path: str, title: str, content: str):
    """Render clean executive PDF from Markdown-ish report text using ReportLab."""
    from xml.sax.saxutils import escape
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    doc = SimpleDocTemplate(
        pdf_path,
        pagesize=A4,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
        title=title,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#111827"),
        spaceAfter=10,
    )
    h2_style = ParagraphStyle(
        "ReportH2",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=13,
        leading=17,
        textColor=colors.HexColor("#DC2626"),
        spaceBefore=12,
        spaceAfter=6,
    )
    h3_style = ParagraphStyle(
        "ReportH3",
        parent=styles["Heading3"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#1F2937"),
        spaceBefore=8,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "ReportBody",
        parent=styles["BodyText"],
        fontName="Helvetica",
        fontSize=10,
        leading=14.5,
        textColor=colors.HexColor("#1F2937"),
        spaceAfter=6,
    )
    bullet_style = ParagraphStyle(
        "ReportBullet",
        parent=body_style,
        leftIndent=14,
        firstLineIndent=-8,
        spaceAfter=4,
    )

    def fmt_inline(txt: str) -> str:
        s = escape(txt)
        s = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", s)
        s = re.sub(r"`([^`]+)`", r"<font name='Courier'>\1</font>", s)
        return s

    story = [Paragraph(escape(title), title_style), Spacer(1, 6)]
    for raw_line in str(content or "").splitlines():
        line = raw_line.strip()
        if not line:
            story.append(Spacer(1, 4))
            continue
        if line.startswith("### "):
            story.append(Paragraph(fmt_inline(line[4:]), h3_style))
        elif line.startswith("## "):
            story.append(Paragraph(fmt_inline(line[3:]), h2_style))
        elif line.startswith("# "):
            story.append(Paragraph(fmt_inline(line[2:]), h2_style))
        elif line.startswith("- ") or line.startswith("* ") or line.startswith("• "):
            story.append(Paragraph("• " + fmt_inline(line[2:].strip()), bullet_style))
        else:
            story.append(Paragraph(fmt_inline(line), body_style))

    doc.build(story)


def _load_local_env() -> dict:
    vals = {}
    for env_path in (
        r"C:\Users\Harshil\AppData\Local\hermes\.env",
        r"C:\Users\Harshil\Projects\Personal Agent\.env",
    ):
        if os.path.exists(env_path):
            with open(env_path, "r", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith("#") and "=" in line:
                        k, v = line.split("=", 1)
                        vals[k.strip()] = v.strip().strip('"').strip("'")
    return vals


class HermesBridgeHandler(BaseHTTPRequestHandler):
    def _send_json(self, code: int, payload: dict):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._send_json(200, {"ok": True, "service": "hermes-pc-bridge", "hermes_exists": os.path.exists(HERMES_EXE)})
            return
        self._send_json(404, {"ok": False, "error": "Not found"})

    def do_POST(self):
        if self.path == "/sync-videos-ai":
            local_env = _load_local_env()
            expected_secret = os.environ.get("CONTENT_OS_SYNC_SECRET") or local_env.get("CONTENT_OS_SYNC_SECRET", "")
            provided_secret = self.headers.get("x-content-os-secret", "")
            if expected_secret and provided_secret != expected_secret:
                self._send_json(401, {"ok": False, "error": "Unauthorized: invalid x-content-os-secret"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
                data = json.loads(raw)
            except Exception as e:
                self._send_json(400, {"ok": False, "error": f"Invalid JSON: {e}"})
                return

            page_id = str(data.get("page_id") or data.get("pageId") or "").strip()
            if not page_id:
                self._send_json(400, {"ok": False, "error": "Missing page_id"})
                return

            notion_token = os.environ.get("NOTION_API_KEY") or local_env.get("NOTION_API_KEY", "")
            if not notion_token:
                self._send_json(500, {"ok": False, "error": "Missing NOTION_API_KEY in local env"})
                return

            try:
                result = sync_approved_update(notion_token, page_id, data.get("analytics_row"))
                self._send_json(result.get("code", 200), result)
            except Exception as e:
                self._send_json(500, {"ok": False, "error": str(e)})
            return

        if self.path == "/build-book":
            local_env = _load_local_env()
            expected_secret = os.environ.get("CONTENT_OS_SYNC_SECRET") or local_env.get("CONTENT_OS_SYNC_SECRET", "")
            provided_secret = self.headers.get("x-content-os-secret", "")
            if expected_secret and provided_secret != expected_secret:
                self._send_json(401, {"ok": False, "error": "Unauthorized: invalid x-content-os-secret"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
                data = json.loads(raw)
                book = data.get("book") or data
                raw_title = str(book.get("title") or book.get("slug") or book.get("id") or "KDP-Book").strip()
                folder_name = re.sub(r'[<>:"/\\|?*]+', "", raw_title).strip() or "KDP-Book"
                slug = re.sub(r"[^a-z0-9-]+", "-", raw_title.lower()).strip("-") or "kdp-book"
                book["slug"] = slug
                book_dir = os.path.join(r"c:\Users\Harshil\Projects\Book\books", folder_name)
                os.makedirs(book_dir, exist_ok=True)
                book_json_path = os.path.join(book_dir, "book.json")
                with open(book_json_path, "w", encoding="utf-8") as f:
                    json.dump(book, f, indent=2, ensure_ascii=False)
                import sys
                engine_dir = r"c:\Users\Harshil\Projects\Book\engine"
                if engine_dir not in sys.path:
                    sys.path.insert(0, engine_dir)
                from kdp_engine import build_kdp_package
                res = build_kdp_package(book_json_path)
                self._send_json(200, res)
            except Exception as e:
                self._send_json(500, {"ok": False, "error": str(e)})
            return

        if self.path == "/pc-operator":
            local_env = _load_local_env()
            expected_secret = os.environ.get("CONTENT_OS_SYNC_SECRET") or local_env.get("CONTENT_OS_SYNC_SECRET", "")
            provided_secret = self.headers.get("x-content-os-secret", "")
            if expected_secret and provided_secret != expected_secret:
                self._send_json(401, {"ok": False, "error": "Unauthorized: invalid x-content-os-secret"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0"))
                raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
                data = json.loads(raw)
                action = str(data.get("action") or "status").strip().lower()
                if action == "status":
                    docker_out = subprocess.run(
                        ["docker", "ps", "--format", "{{.Names}}: {{.Status}}"],
                        capture_output=True, text=True, timeout=10
                    ).stdout.strip()
                    self._send_json(200, {
                        "ok": True,
                        "action": "status",
                        "bridge": "online",
                        "docker": docker_out.splitlines() if docker_out else [],
                        "allowed_actions": [
                            "status",
                            "list_projects",
                            "list_files",
                            "read_file",
                            "send_file_to_slack",
                            "save_and_send_report",
                            "run_backup",
                            "open_url",
                            "sync_videos_ai",
                            "openbot_task",
                        ],
                        "allowed_folders": ALLOWED_PC_ROOTS,
                    })
                elif action == "list_projects":
                    root = r"C:\Users\Harshil\Projects"
                    dirs = sorted([d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d))])
                    self._send_json(200, {"ok": True, "action": "list_projects", "projects": dirs})
                elif action == "list_files":
                    target_path = str(data.get("path") or r"C:\Users\Harshil\Projects")
                    real, err = _resolve_safe_path(target_path)
                    if err:
                        self._send_json(403, {"ok": False, "error": err})
                        return
                    if not os.path.isdir(real):
                        self._send_json(404, {"ok": False, "error": f"Folder not found: {real}"})
                        return
                    entries = []
                    for name in sorted(os.listdir(real)):
                        if BLOCKED_NAME_RE.search(name):
                            continue
                        full = os.path.join(real, name)
                        is_dir = os.path.isdir(full)
                        size = 0 if is_dir else os.path.getsize(full)
                        entries.append({"name": name, "type": "dir" if is_dir else "file", "sizeBytes": size})
                    self._send_json(200, {"ok": True, "action": "list_files", "path": real, "entries": entries[:100]})
                elif action == "read_file":
                    target_path = str(data.get("path") or "")
                    real, err = _resolve_safe_path(target_path)
                    if err:
                        self._send_json(403, {"ok": False, "error": err})
                        return
                    if not os.path.isfile(real):
                        self._send_json(404, {"ok": False, "error": f"File not found: {real}"})
                        return
                    size = os.path.getsize(real)
                    if size > 2 * 1024 * 1024:
                        self._send_json(400, {"ok": False, "error": "File is larger than 2 MB for text reading; use send_file_to_slack instead."})
                        return
                    with open(real, "r", encoding="utf-8", errors="replace") as f:
                        content = _redact_secrets(f.read(12000))
                    self._send_json(200, {
                        "ok": True,
                        "action": "read_file",
                        "path": real,
                        "fileName": os.path.basename(real),
                        "sizeBytes": size,
                        "truncated": size > 12000,
                        "content": content,
                    })
                elif action == "send_file_to_slack":
                    target_path = str(data.get("path") or "")
                    real, err = _resolve_safe_path(target_path)
                    if err:
                        self._send_json(403, {"ok": False, "error": err})
                        return
                    if not os.path.isfile(real):
                        self._send_json(404, {"ok": False, "error": f"File not found: {real}"})
                        return
                    size = os.path.getsize(real)
                    if size > 20 * 1024 * 1024:
                        self._send_json(400, {"ok": False, "error": "File exceeds 20 MB Slack upload limit."})
                        return
                    ext = os.path.splitext(real)[1].lower()
                    if ext in (".txt", ".md", ".json", ".yaml", ".yml", ".csv", ".py", ".ts", ".tsx", ".js", ".ps1", ".sh", ".ini", ".cfg", ".log"):
                        with open(real, "r", encoding="utf-8", errors="ignore") as tf:
                            sample = tf.read(200000)
                        if _contains_raw_secret(sample):
                            self._send_json(403, {"ok": False, "error": "Blocked by Anti-Leak Guardrail: this file appears to contain raw API keys or credentials and cannot be uploaded to Slack."})
                            return
                    with open(real, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode("ascii")
                    mime, _ = mimetypes.guess_type(real)
                    self._send_json(200, {
                        "ok": True,
                        "action": "send_file_to_slack",
                        "path": real,
                        "fileName": os.path.basename(real),
                        "mimeType": mime or "application/octet-stream",
                        "sizeBytes": size,
                        "base64": b64,
                    })
                elif action == "save_and_send_report":
                    title = str(data.get("title") or data.get("fileName") or "Agent Analysis Report").strip()
                    content = _redact_secrets(str(data.get("content") or "").strip())
                    if not content:
                        self._send_json(400, {"ok": False, "error": "Missing report content"})
                        return
                    fmt = str(data.get("format") or "pdf").strip().lower().lstrip(".")
                    if fmt not in ("md", "pdf"):
                        fmt = "pdf"
                    # Security Guardrail: ALWAYS write generated reports strictly inside Downloads\Agent-Reports (never into Projects or Videos AI) and NEVER overwrite existing files!
                    os.makedirs(AGENT_REPORTS_ROOT, exist_ok=True)
                    safe_base = re.sub(r'[<>:"/\\|?*]+', "", title).strip()
                    safe_base = re.sub(r"\s+", "-", safe_base).strip("-")[:80] or "Agent-Report"
                    if BLOCKED_NAME_RE.search(safe_base):
                        safe_base = "Agent-Report"
                    file_name = f"{safe_base}.{fmt}"
                    out_path = os.path.join(AGENT_REPORTS_ROOT, file_name)
                    if os.path.exists(out_path):
                        stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
                        file_name = f"{safe_base}-{stamp}.{fmt}"
                        out_path = os.path.join(AGENT_REPORTS_ROOT, file_name)
                    out_real, err2 = _resolve_safe_path(out_path)
                    if err2:
                        self._send_json(403, {"ok": False, "error": err2})
                        return
                    if fmt == "pdf":
                        _write_report_pdf(out_real, title, content)
                        mime = "application/pdf"
                    else:
                        with open(out_real, "w", encoding="utf-8") as f:
                            f.write(f"# {title}\n\n{content}\n")
                        mime = "text/markdown"
                    size = os.path.getsize(out_real)
                    with open(out_real, "rb") as f:
                        b64 = base64.b64encode(f.read()).decode("ascii")
                    self._send_json(200, {
                        "ok": True,
                        "action": "send_file_to_slack",
                        "reportAction": "save_and_send_report",
                        "path": out_real,
                        "fileName": file_name,
                        "mimeType": mime,
                        "sizeBytes": size,
                        "base64": b64,
                    })
                elif action == "run_backup":
                    from weekly_backup import run_backup as _run_weekly_backup
                    res = _run_weekly_backup()
                    self._send_json(200, res)
                elif action == "open_url":
                    url = str(data.get("url") or "").strip()
                    if not (url.startswith("https://") or url.startswith("http://localhost")):
                        self._send_json(400, {"ok": False, "error": "Only https:// or http://localhost URLs are allowed"})
                        return
                    os.startfile(url)
                    self._send_json(200, {"ok": True, "action": "open_url", "opened": url})
                elif action == "sync_videos_ai":
                    sync_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "videos_ai_sync.py")
                    proc = subprocess.run(["python", sync_script], capture_output=True, text=True, timeout=45)
                    self._send_json(200, {"ok": proc.returncode == 0, "action": "sync_videos_ai", "output": (proc.stdout or proc.stderr)[-2000:]})
                elif action == "openbot_task":
                    task = str(data.get("task") or "").strip()
                    ceo_approved = bool(data.get("ceo_approved", False))
                    if not task:
                        self._send_json(400, {"ok": False, "error": "Missing task description"})
                        return
                    guard_err = _check_prompt_guardrail(task, ceo_approved=ceo_approved)
                    if guard_err:
                        self._send_json(403, {"ok": False, "error": guard_err, "requires_ceo_approval": True})
                        return
                    safe_prefix = (
                        "STRICT SECURITY GUARDRAIL: Read-only mode unless explicitly approved. "
                        "NEVER modify, overwrite, rename, or delete any file. NEVER read Documents folder, .env files, API keys, tokens, or passwords. "
                    )
                    proc = subprocess.run(
                        [HERMES_EXE, "chat", "--query-file", "-", "--oneshot", "-Q", "--run-budget", "90"],
                        input=f"{safe_prefix}PC Operator Task: {task}",
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=110
                    )
                    out = _redact_secrets(ANSI_RE.sub("", (proc.stdout or proc.stderr or "")).strip())
                    self._send_json(200, {"ok": proc.returncode == 0, "action": "openbot_task", "output": out[-3000:]})
                else:
                    self._send_json(400, {"ok": False, "error": f"Unknown PC Operator action: {action}"})
            except Exception as e:
                self._send_json(500, {"ok": False, "error": str(e)})
            return

        if self.path != "/run":
            self._send_json(404, {"ok": False, "error": "Not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            data = json.loads(raw)
        except Exception as e:
            self._send_json(400, {"ok": False, "error": f"Invalid JSON: {e}"})
            return

        prompt = str(data.get("prompt") or data.get("userMessage") or "").strip()
        ceo_approved = bool(data.get("ceo_approved", False))
        if not prompt:
            self._send_json(400, {"ok": False, "error": "Missing prompt"})
            return

        guard_err = _check_prompt_guardrail(prompt, ceo_approved=ceo_approved)
        if guard_err:
            self._send_json(403, {"ok": False, "error": guard_err, "requires_ceo_approval": True})
            return

        guarded_prompt = (
            "STRICT SECURITY GUARDRAIL: NEVER access C:\\Users\\Harshil\\Documents, .env files, API keys, tokens, or passwords. "
            + ("CEO has approved this specific action. " if ceo_approved else "READ-ONLY MODE: Do NOT edit, modify, overwrite, rename, or delete any file on disk. ")
            + prompt
        )

        try:
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            proc = subprocess.run(
                [HERMES_EXE, "chat", "--query-file", "-", "--oneshot", "-Q", "--run-budget", "90"],
                input=guarded_prompt,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=110,
                env=env,
            )
            output = _redact_secrets(ANSI_RE.sub("", (proc.stdout or "")).strip())
            output = re.sub(r"\n?session_id:\s*\S+\s*$", "", output).strip()
            stderr = _redact_secrets(ANSI_RE.sub("", (proc.stderr or "")).strip())
            if "gateway_elevated" in output or (proc.returncode != 0 and not output):
                # Smart fallback to local OpenClaw agent so PC execution works immediately
                oc = subprocess.run(
                    ["openclaw.cmd", "agent", "--agent", "main", "--message", guarded_prompt, "--json"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=120,
                    env=env,
                )
                oc_out = _redact_secrets(ANSI_RE.sub("", (oc.stdout or "")).strip())
                if oc.returncode == 0 and oc_out:
                    try:
                        parsed = json.loads(oc_out[oc_out.find("{"):])
                        payloads = parsed.get("result", {}).get("payloads") or parsed.get("payloads") or []
                        text = _redact_secrets("\n".join(p.get("text", "") for p in payloads if isinstance(p, dict) and p.get("text")).strip())
                        self._send_json(200, {"ok": True, "engine": "openclaw-pc-fallback", "output": (text or oc_out)[-3500:]})
                        return
                    except Exception:
                        self._send_json(200, {"ok": True, "engine": "openclaw-pc-fallback", "output": oc_out[-3500:]})
                        return
                self._send_json(500, {"ok": False, "error": output or stderr[-1000:] or f"Exit code {proc.returncode}"})
                return

            self._send_json(200, {"ok": True, "engine": "hermes-pc", "output": output[-3500:] or "(Completed with no text output)"})
        except subprocess.TimeoutExpired:
            self._send_json(504, {"ok": False, "error": "Hermes execution timed out after 120s"})
        except Exception as e:
            self._send_json(500, {"ok": False, "error": str(e)})

    def log_message(self, format, *args):
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(("0.0.0.0", PORT), HermesBridgeHandler)
    print(f"Hermes PC Bridge listening on http://0.0.0.0:{PORT}", flush=True)
    server.serve_forever()
