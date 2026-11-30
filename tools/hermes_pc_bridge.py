import json
import os
import re
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")

HERMES_EXE = r"C:\Users\Harshil\Projects\hermes-agent\.venv\Scripts\hermes.exe"
PORT = int(os.environ.get("HERMES_BRIDGE_PORT", "8787"))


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
        if not prompt:
            self._send_json(400, {"ok": False, "error": "Missing prompt"})
            return

        try:
            env = os.environ.copy()
            env["PYTHONIOENCODING"] = "utf-8"
            proc = subprocess.run(
                [HERMES_EXE, "chat", "--query-file", "-", "--oneshot", "-Q"],
                input=prompt,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
                env=env,
            )
            output = ANSI_RE.sub("", (proc.stdout or "")).strip()
            stderr = ANSI_RE.sub("", (proc.stderr or "")).strip()
            if "gateway_elevated" in output or (proc.returncode != 0 and not output):
                # Smart fallback to local OpenClaw agent so PC execution works immediately
                oc = subprocess.run(
                    ["openclaw.cmd", "agent", "--agent", "main", "--message", prompt, "--json"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=120,
                    env=env,
                )
                oc_out = ANSI_RE.sub("", (oc.stdout or "")).strip()
                if oc.returncode == 0 and oc_out:
                    try:
                        parsed = json.loads(oc_out[oc_out.find("{"):])
                        payloads = parsed.get("result", {}).get("payloads") or parsed.get("payloads") or []
                        text = "\n".join(p.get("text", "") for p in payloads if isinstance(p, dict) and p.get("text")).strip()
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
