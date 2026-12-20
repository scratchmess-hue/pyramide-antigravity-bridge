"""
Antigravity Permanent Offline Bridge Client for Pyramide (Android Python IDE)

Zero external dependencies (pure Python stdlib).
Works 100% offline via loopback HTTP (127.0.0.1:8795) with automatic
/sdcard/Download/PyramideBridge/ file-spooler fallback.

Quick start in Pyramide:
    import sys
    sys.path.insert(0, "/sdcard/Download/PyramideBridge")
    import antigravity_bridge as ag

    print(ag.health())
    print(ag.quantum_algo("bell", qubits=2))
    print(ag.tensor_matmul([[1, 2], [3, 4]], [[5, 6], [7, 8]]))
    print(ag.kali("nmap --version"))
"""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any

BASE_URL = "http://127.0.0.1:8795"
SHARED_DIR = Path("/sdcard/Download/PyramideBridge")
TOKEN_FILE = SHARED_DIR / ".token"
INBOX_DIR = SHARED_DIR / "inbox"
OUTBOX_DIR = SHARED_DIR / "outbox"


def _load_token() -> str:
    if TOKEN_FILE.exists():
        return TOKEN_FILE.read_text(encoding="utf-8").strip()
    return ""


def _call_spooler(action: str, payload: dict[str, Any], timeout: float = 60.0) -> dict[str, Any]:
    req_id = uuid.uuid4().hex[:12]
    INBOX_DIR.mkdir(parents=True, exist_ok=True)
    OUTBOX_DIR.mkdir(parents=True, exist_ok=True)
    req_path = INBOX_DIR / f"{req_id}.json"
    out_path = OUTBOX_DIR / f"{req_id}.json"
    req_path.write_text(json.dumps({"id": req_id, "action": action, "payload": payload}), encoding="utf-8")
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if out_path.exists():
            data = json.loads(out_path.read_text(encoding="utf-8"))
            try:
                out_path.unlink()
            except OSError:
                pass
            return data
        time.sleep(0.3)
    return {"ok": False, "error": "spooler_timeout"}


def call(action: str, payload: dict[str, Any] | None = None, timeout: float = 60.0) -> dict[str, Any]:
    payload = payload or {}
    token = _load_token()
    url = f"{BASE_URL}/health" if action == "health" else f"{BASE_URL}/api/{action}"
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    data = None if action == "health" else json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="GET" if data is None else "POST")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, ConnectionRefusedError, TimeoutError):
        return _call_spooler(action, payload, timeout=timeout)


def health() -> dict[str, Any]:
    return call("health", timeout=5.0)


# --- Tensor & Compute ---
def tensor_bench() -> dict[str, Any]:
    return call("tensor", {"op": "bench"}, timeout=60.0)


def tensor_matmul(a: list[list[float]], b: list[list[float]]) -> dict[str, Any]:
    return call("tensor", {"op": "matmul", "a": a, "b": b})


def tensor_svd(a: list[list[float]]) -> dict[str, Any]:
    return call("tensor", {"op": "svd", "a": a})


def tensor_fft(a: list[float]) -> dict[str, Any]:
    return call("tensor", {"op": "fft", "a": a})


def tensor_run(code: str, use_torch: bool = False, timeout: int = 60) -> dict[str, Any]:
    return call("tensor", {"op": "python", "code": code, "use_torch": use_torch, "timeout": timeout}, timeout=timeout + 5)


# --- Quantum ---
def quantum_algo(algorithm: str = "bell", qubits: int = 2, shots: int = 1024, noise: float = 0.0) -> dict[str, Any]:
    return call("quantum", {"algorithm": algorithm, "qubits": qubits, "shots": shots, "noise": noise})


def quantum_qasm(qasm_code: str, shots: int = 1024, noise: float = 0.0) -> dict[str, Any]:
    return call("quantum", {"qasm": qasm_code, "shots": shots, "noise": noise})


# --- Authorized OffSec, RE & RF/Sensors ---
def kali(command: str, timeout: int = 60) -> dict[str, Any]:
    return call("offsec", {"mode": "kali", "command": command, "timeout": timeout}, timeout=timeout + 5)


def re_cmd(command: str, timeout: int = 60) -> dict[str, Any]:
    return call("offsec", {"mode": "re", "command": command, "timeout": timeout}, timeout=timeout + 5)


def rf_snapshot(scan: bool = False) -> dict[str, Any]:
    return call("offsec", {"mode": "rf", "action": "scan" if scan else "snapshot"})


def sensors() -> dict[str, Any]:
    return call("offsec", {"mode": "rf", "action": "sensors"})


# --- Offline Distilled AI ---
def ai_chat(prompt: str, max_tokens: int = 256) -> dict[str, Any]:
    return call("offline_ai", {"prompt": prompt, "max_tokens": max_tokens}, timeout=180.0)
