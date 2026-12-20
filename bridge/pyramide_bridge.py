#!/usr/bin/env python3
"""
Pyramide <-> Antigravity Permanent Offline Bridge (Port 8795)

Provides a 100% offline, loopback-only HTTP + file-spooler IPC bridge between
the Android Pyramide Python IDE (iiec.pyramide.python) and the VSCodroid
Antigravity workstation:
  - Tensor / ML compute (NumPy, SciPy, PyTorch, NEON/Vulkan benchmarks)
  - Quantum simulation (OpenQASM 2.0/3.0, Bell/GHZ/Grover/QFT/VQE via q-lab)
  - Authorized OffSec & RE (Kali Rolling tools, r2/binutils/strings, RF/Sensors)
  - Offline Distilled AI (ascend-qwen2.5-7b via offline_ai_engine.py)
  - Shared /sdcard/PyramideBridge/ sync & file-drop fallback
"""

from __future__ import annotations

import argparse
import hmac
import json
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

WORKSPACE = Path("/data/user/0/com.vscodroid/files/projects")
HOME = Path(os.environ.get("HOME", "/data/user/0/com.vscodroid/files/home"))
VSCODROID_DIR = HOME / ".vscodroid"
TOKEN_FILE = VSCODROID_DIR / "pyramide_bridge_token"
PID_FILE = VSCODROID_DIR / "pyramide_bridge.pid"
LOG_FILE = VSCODROID_DIR / "pyramide_bridge.log"

SHARED_DIR = Path("/sdcard/Download/PyramideBridge")
INBOX_DIR = SHARED_DIR / "inbox"
OUTBOX_DIR = SHARED_DIR / "outbox"
SHARED_TOKEN_FILE = SHARED_DIR / ".token"

PORT = int(os.environ.get("PYRAMIDE_BRIDGE_PORT", "8795"))
HOST = "127.0.0.1"
PY_BIN = str(WORKSPACE / ".venv" / "bin" / "python")
QLAB_SCRIPT = str(WORKSPACE / "tools" / "ida-workbench" / "quantum_ml_lab.py")
COMPUTE_SCRIPT = str(WORKSPACE / "tools" / "mobile_compute.py")
RF_SCRIPT = str(WORKSPACE / "tools" / "rf_analyzer.py")
OFFLINE_AI_SCRIPT = str(WORKSPACE / "tools" / "offline_ai_engine.py")


def ensure_dirs_and_token() -> str:
    VSCODROID_DIR.mkdir(parents=True, exist_ok=True)
    if TOKEN_FILE.exists():
        token = TOKEN_FILE.read_text(encoding="utf-8").strip()
    else:
        token = secrets.token_urlsafe(32)
        TOKEN_FILE.write_text(token + "\n", encoding="utf-8")
        try:
            os.chmod(TOKEN_FILE, 0o600)
        except OSError:
            pass
    try:
        SHARED_DIR.mkdir(parents=True, exist_ok=True)
        INBOX_DIR.mkdir(parents=True, exist_ok=True)
        OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
        SHARED_TOKEN_FILE.write_text(token + "\n", encoding="utf-8")
    except OSError:
        pass
    return token


def _run_cmd(cmd: list[str], timeout: int = 60, cwd: str | None = None) -> dict[str, Any]:
    t0 = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd or str(WORKSPACE),
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return {
            "ok": proc.returncode == 0,
            "returncode": proc.returncode,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
        }
    except subprocess.TimeoutExpired as exc:
        return {
            "ok": False,
            "error": f"timeout_after_{timeout}s",
            "stdout": exc.stdout or "",
            "stderr": exc.stderr or "",
            "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
        }
    except Exception as exc:
        return {
            "ok": False,
            "error": str(exc),
            "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
        }


def handle_tensor(payload: dict[str, Any]) -> dict[str, Any]:
    op = str(payload.get("op", "bench")).lower()
    if op == "bench":
        res = _run_cmd([PY_BIN, COMPUTE_SCRIPT, "--bench"], timeout=60)
        return {"op": "bench", **res}

    if op in ("matmul", "svd", "eig", "fft"):
        code = f"""
import json, time, numpy as np
data = json.loads({json.dumps(json.dumps(payload))})
op = data.get("op", "matmul").lower()
t0 = time.perf_counter()
if op == "matmul":
    a = np.array(data["a"], dtype=np.float64)
    b = np.array(data["b"], dtype=np.float64)
    out = (a @ b).tolist()
elif op == "svd":
    a = np.array(data["a"], dtype=np.float64)
    u, s, vt = np.linalg.svd(a)
    out = {{"u": u.tolist(), "s": s.tolist(), "vt": vt.tolist()}}
elif op == "eig":
    a = np.array(data["a"], dtype=np.float64)
    vals, vecs = np.linalg.eig(a)
    out = {{"values": [complex(v).real if abs(complex(v).imag) < 1e-12 else str(v) for v in vals], "vectors_shape": list(vecs.shape)}}
elif op == "fft":
    a = np.array(data["a"], dtype=np.float64)
    f = np.fft.rfft(a)
    out = {{"real": f.real.tolist(), "imag": f.imag.tolist(), "magnitude": np.abs(f).tolist()}}
dt = round((time.perf_counter() - t0) * 1000, 3)
print(json.dumps({{"ok": True, "op": op, "result": out, "elapsed_ms": dt}}))
"""
        res = _run_cmd([PY_BIN, "-c", code], timeout=60)
        if res.get("ok"):
            try:
                return json.loads(res["stdout"])
            except json.JSONDecodeError:
                pass
        return res

    if op == "python":
        user_code = str(payload.get("code", ""))
        if not user_code.strip():
            return {"ok": False, "error": "missing_code"}
        use_pc = bool(payload.get("use_torch", False))
        timeout = int(payload.get("timeout", 60))
        if use_pc and Path("/data/data/com.vscodroid/pc/usr/bin/python3").exists():
            env = os.environ.copy()
            env["PYTHONHOME"] = "/data/data/com.vscodroid/pc/usr"
            env["PYTHONPATH"] = (
                "/data/data/com.vscodroid/pc/usr/lib/python3.14/site-packages:"
                "/data/user/0/com.vscodroid/files/projects/.venv/lib/python3.14/site-packages"
            )
            env["LD_LIBRARY_PATH"] = "/data/data/com.vscodroid/pc/usr/lib"
            t0 = time.monotonic()
            proc = subprocess.run(
                ["/system/bin/linker64", "/data/data/com.vscodroid/pc/usr/bin/python3", "-c", user_code],
                cwd=str(WORKSPACE),
                env=env,
                capture_output=True,
                text=True,
                timeout=timeout,
            )
            return {
                "ok": proc.returncode == 0,
                "returncode": proc.returncode,
                "stdout": proc.stdout,
                "stderr": proc.stderr,
                "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
            }
        return _run_cmd([PY_BIN, "-c", user_code], timeout=timeout)

    return {"ok": False, "error": f"unsupported_tensor_op:{op}"}


def handle_quantum(payload: dict[str, Any]) -> dict[str, Any]:
    if not Path(QLAB_SCRIPT).exists():
        return {"ok": False, "error": "quantum_ml_lab_not_found"}

    qasm = payload.get("qasm")
    shots = int(payload.get("shots", 1024))
    noise = float(payload.get("noise", 0.0))
    if qasm:
        cmd = [PY_BIN, QLAB_SCRIPT, "qasm", str(qasm), "--shots", str(shots), "--noise", str(noise)]
        res = _run_cmd(cmd, timeout=60)
    else:
        algo = str(payload.get("algorithm", "bell"))
        qubits = int(payload.get("qubits", 2))
        cmd = [PY_BIN, QLAB_SCRIPT, "qalg", algo, "--qubits", str(qubits), "--shots", str(shots), "--noise", str(noise)]
        res = _run_cmd(cmd, timeout=60)

    if res.get("ok"):
        try:
            return {"ok": True, "quantum": json.loads(res["stdout"]), "elapsed_ms": res["elapsed_ms"]}
        except json.JSONDecodeError:
            pass
    return res


def handle_offsec(payload: dict[str, Any]) -> dict[str, Any]:
    mode = str(payload.get("mode", "kali")).lower()
    timeout = min(int(payload.get("timeout", 60)), 180)

    if mode == "kali":
        command = str(payload.get("command", "")).strip()
        if not command:
            return {"ok": False, "error": "missing_command"}
        kali_bin = shutil.which("kali-sh")
        if not kali_bin:
            return {"ok": False, "error": "kali_sh_not_on_path"}
        return _run_cmd([kali_bin, "-c", command], timeout=timeout)

    if mode == "re":
        command = str(payload.get("command", "")).strip()
        if not command:
            return {"ok": False, "error": "missing_command"}
        return _run_cmd(["bash", "-lc", command], timeout=timeout)

    if mode == "rf":
        action = str(payload.get("action", "snapshot")).lower()
        if action == "sensors":
            res = _run_cmd([PY_BIN, RF_SCRIPT, "--sensors"], timeout=30)
        elif action == "scan":
            res = _run_cmd([PY_BIN, RF_SCRIPT, "--scan", "--no-tshark"], timeout=45)
        else:
            res = _run_cmd([PY_BIN, RF_SCRIPT, "--no-tshark"], timeout=45)
        if res.get("ok"):
            try:
                return {"ok": True, "rf": json.loads(res["stdout"]), "elapsed_ms": res["elapsed_ms"]}
            except json.JSONDecodeError:
                pass
        return res

    return {"ok": False, "error": f"unsupported_offsec_mode:{mode}"}


def handle_offline_ai(payload: dict[str, Any]) -> dict[str, Any]:
    prompt = str(payload.get("prompt", "")).strip()
    if not prompt:
        return {"ok": False, "error": "missing_prompt"}
    max_tokens = int(payload.get("max_tokens", 256))
    res = _run_cmd(
        [PY_BIN, OFFLINE_AI_SCRIPT, "chat", prompt, "--max-tokens", str(max_tokens), "--json"],
        timeout=180,
    )
    if res.get("ok"):
        try:
            return {"ok": True, "ai": json.loads(res["stdout"]), "elapsed_ms": res["elapsed_ms"]}
        except json.JSONDecodeError:
            pass
    return res


def dispatch_action(action: str, payload: dict[str, Any]) -> dict[str, Any]:
    action = action.lower().strip("/")
    if action in ("health", "status"):
        return {
            "ok": True,
            "service": "pyramide-antigravity-bridge",
            "version": "1.0.0",
            "port": PORT,
            "offlineReady": True,
            "sharedDir": str(SHARED_DIR),
            "capabilities": {
                "tensor": True,
                "quantum": Path(QLAB_SCRIPT).exists(),
                "kaliOffsec": bool(shutil.which("kali-sh")),
                "idaRe": bool(shutil.which("r2") or shutil.which("objdump")),
                "rfSensors": Path(RF_SCRIPT).exists(),
                "offlineAi": Path(OFFLINE_AI_SCRIPT).exists(),
            },
        }
    if action == "tensor":
        return handle_tensor(payload)
    if action == "quantum":
        return handle_quantum(payload)
    if action == "offsec":
        return handle_offsec(payload)
    if action == "offline_ai":
        return handle_offline_ai(payload)
    if action == "files":
        files = sorted(p.name for p in SHARED_DIR.glob("*") if p.is_file() and not p.name.startswith("."))
        return {"ok": True, "sharedDir": str(SHARED_DIR), "files": files}
    return {"ok": False, "error": f"unknown_action:{action}"}


def file_spooler_loop(stop_event: threading.Event) -> None:
    """Zero-network /sdcard/PyramideBridge/inbox -> outbox fallback IPC."""
    while not stop_event.is_set():
        try:
            if INBOX_DIR.exists():
                for req_file in sorted(INBOX_DIR.glob("*.json")):
                    try:
                        req = json.loads(req_file.read_text(encoding="utf-8"))
                        req_id = str(req.get("id") or req_file.stem)
                        action = str(req.get("action", "health"))
                        payload = req.get("payload") or {}
                        resp = dispatch_action(action, payload)
                        out_file = OUTBOX_DIR / f"{req_id}.json"
                        out_file.write_text(json.dumps(resp, indent=2), encoding="utf-8")
                    except Exception as exc:
                        out_file = OUTBOX_DIR / f"{req_file.stem}.json"
                        out_file.write_text(json.dumps({"ok": False, "error": str(exc)}), encoding="utf-8")
                    finally:
                        try:
                            req_file.unlink(missing_ok=True)
                        except OSError:
                            pass
        except Exception:
            pass
        stop_event.wait(1.5)


class PyramideBridgeHandler(BaseHTTPRequestHandler):
    token: str = ""

    def log_message(self, fmt: str, *args: Any) -> None:
        return

    def _send_json(self, code: int, data: dict[str, Any]) -> None:
        raw = json.dumps(data).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _check_auth(self) -> bool:
        auth = self.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            provided = auth[7:].strip()
            if hmac.compare_digest(provided, self.token):
                return True
        x_tok = self.headers.get("X-Pyramide-Token", "").strip()
        if x_tok and hmac.compare_digest(x_tok, self.token):
            return True
        return False

    def do_GET(self) -> None:
        if self.path in ("/health", "/api/health"):
            self._send_json(200, dispatch_action("health", {}))
            return
        if not self._check_auth():
            self._send_json(401, {"ok": False, "error": "unauthorized"})
            return
        if self.path == "/api/files":
            self._send_json(200, dispatch_action("files", {}))
            return
        self._send_json(404, {"ok": False, "error": "not_found"})

    def do_POST(self) -> None:
        if not self._check_auth():
            self._send_json(401, {"ok": False, "error": "unauthorized"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            payload = json.loads(body.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json(400, {"ok": False, "error": "invalid_json"})
            return

        route = self.path.strip("/")
        if route.startswith("api/"):
            route = route[4:]
        result = dispatch_action(route, payload)
        self._send_json(200 if result.get("ok", False) else 500, result)


def serve() -> None:
    token = ensure_dirs_and_token()
    PID_FILE.write_text(str(os.getpid()), encoding="utf-8")
    PyramideBridgeHandler.token = token

    stop_event = threading.Event()
    spooler = threading.Thread(target=file_spooler_loop, args=(stop_event,), daemon=True)
    spooler.start()

    server = ThreadingHTTPServer((HOST, PORT), PyramideBridgeHandler)
    print(f"[pyramide-bridge] listening on http://{HOST}:{PORT} (spooler: {SHARED_DIR})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        stop_event.set()
        server.server_close()
        PID_FILE.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Pyramide <-> Antigravity Permanent Bridge")
    parser.add_argument("command", nargs="?", default="status", choices=["serve", "status", "health", "token"])
    args = parser.parse_args()

    if args.command == "serve":
        serve()
    elif args.command == "token":
        print(ensure_dirs_and_token())
    else:
        import urllib.request

        try:
            with urllib.request.urlopen(f"http://{HOST}:{PORT}/health", timeout=2) as resp:
                print(resp.read().decode("utf-8"))
        except Exception as exc:
            print(json.dumps({"ok": False, "online": False, "port": PORT, "error": str(exc)}))


if __name__ == "__main__":
    main()
