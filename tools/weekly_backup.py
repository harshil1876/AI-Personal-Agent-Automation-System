import datetime
import glob
import os
import subprocess
import tempfile
import zipfile

PERSONAL_AGENT_DIR = r"C:\Users\Harshil\Projects\Personal Agent"
BACKUPS_DIR = os.path.join(PERSONAL_AGENT_DIR, "backups")
MAX_SNAPSHOTS = 4

INCLUDE_DIRS = [
    (os.path.join(PERSONAL_AGENT_DIR, "skills"), "personal-agent/skills"),
    (os.path.join(PERSONAL_AGENT_DIR, "tools"), "personal-agent/tools"),
    (os.path.join(PERSONAL_AGENT_DIR, "workflow-exports"), "personal-agent/workflow-exports"),
    (r"C:\Users\Harshil\Projects\Book\engine", "book-os/engine"),
]

INCLUDE_FILES = [
    (r"C:\Users\Harshil\Videos AI\channel-strategy.md", "videos-ai/channel-strategy.md"),
    (r"C:\Users\Harshil\Videos AI\content-ideas.md", "videos-ai/content-ideas.md"),
    (r"C:\Users\Harshil\Videos AI\analytics-log.md", "videos-ai/analytics-log.md"),
]

SKIP_EXTENSIONS = {".pyc", ".pyo", ".log"}


def run_backup() -> dict:
    os.makedirs(BACKUPS_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    zip_path = os.path.join(BACKUPS_DIR, f"backup-{stamp}.zip")
    n8n_exported = False
    file_count = 0

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        # 1. Export live n8n workflows + SQLite snapshot if Docker n8n is running
        try:
            with tempfile.TemporaryDirectory() as tmp:
                wf_tmp = os.path.join(tmp, "n8n_all_workflows.json")
                db_tmp = os.path.join(tmp, "n8n_database.sqlite")
                p = subprocess.run(
                    ["docker", "exec", "personal-agent-v2-n8n", "n8n", "export:workflow", "--all", "--output=/tmp/n8n_all_workflows.json"],
                    capture_output=True, text=True, timeout=45,
                )
                if p.returncode == 0:
                    subprocess.run(["docker", "cp", "personal-agent-v2-n8n:/tmp/n8n_all_workflows.json", wf_tmp], capture_output=True, timeout=20)
                    if os.path.exists(wf_tmp):
                        zf.write(wf_tmp, "n8n/all_workflows.json")
                        n8n_exported = True
                        file_count += 1
                p2 = subprocess.run(["docker", "cp", "personal-agent-v2-n8n:/home/node/.n8n/database.sqlite", db_tmp], capture_output=True, timeout=20)
                if p2.returncode == 0 and os.path.exists(db_tmp):
                    zf.write(db_tmp, "n8n/database.sqlite")
                    file_count += 1
        except Exception:
            pass

        # 2. Archive skills, tools, workflow-exports, and Book OS engine (never .env or __pycache__)
        for src_dir, arc_prefix in INCLUDE_DIRS:
            if not os.path.isdir(src_dir):
                continue
            for root, dirs, files in os.walk(src_dir):
                dirs[:] = [d for d in dirs if d not in ("__pycache__", ".git", "node_modules", ".venv")]
                for fn in files:
                    if fn.startswith(".env") or os.path.splitext(fn)[1].lower() in SKIP_EXTENSIONS:
                        continue
                    full = os.path.join(root, fn)
                    rel = os.path.relpath(full, src_dir).replace("\\", "/")
                    zf.write(full, f"{arc_prefix}/{rel}")
                    file_count += 1

        # 3. Archive Videos AI strategy & ideas docs
        for src_file, arc_name in INCLUDE_FILES:
            if os.path.isfile(src_file):
                zf.write(src_file, arc_name)
                file_count += 1

    # 4. Rotate old backups (keep latest MAX_SNAPSHOTS only)
    existing = sorted(glob.glob(os.path.join(BACKUPS_DIR, "backup-*.zip")), reverse=True)
    removed = []
    for old_zip in existing[MAX_SNAPSHOTS:]:
        try:
            os.remove(old_zip)
            removed.append(os.path.basename(old_zip))
        except Exception:
            pass

    size_kb = round(os.path.getsize(zip_path) / 1024, 1)
    return {
        "ok": True,
        "backupFile": os.path.basename(zip_path),
        "path": zip_path,
        "sizeKb": size_kb,
        "filesArchived": file_count,
        "n8nExported": n8n_exported,
        "keptSnapshots": min(len(existing), MAX_SNAPSHOTS),
        "rotatedOut": removed,
    }


if __name__ == "__main__":
    import json
    print(json.dumps(run_backup(), indent=2))
