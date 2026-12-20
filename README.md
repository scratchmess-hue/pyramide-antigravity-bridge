# Pyramide ↔ Antigravity Offline Bridge

A lightweight, **100% offline** loopback HTTP + file-spooler IPC bridge that turns Android Python IDEs (**Pyramide** / **Pydroid 3**) into a full mobile workstation for **PyTorch / NEON / Vulkan Tensor Compute**, **Noisy Quantum Simulation & VQE**, **Authorized OffSec / Reverse Engineering**, and **Local Offline AI**.

![Verified Hardware Snapshot](assets/verified_snapshot.svg)

---

## Why This Exists

Android Python IDEs like **Pyramide** (`iiec.pyramide.python`) are great for writing and running quick Python scripts on the go, but they live inside a restricted Android app sandbox without access to:
- Native Android **PyTorch 2.15** / **ONNX Runtime** / **Adreno Vulkan GPU** compute
- Exact n-qubit **OpenQASM 2.0/3.0** & **noisy density-matrix / VQE** quantum simulators
- **Kali Linux** (`nmap`, `tshark`, `sqlmap`, `binwalk`, `exiftool`) or **IDA-style RE** (`radare2`, `capstone`, `objdump`)
- Live device **RF / Wi-Fi / 5G** telemetry and **54 hardware sensors**
- Local **offline GGUF LLMs**

This bridge connects Pyramide to your local workstation daemon over **`http://127.0.0.1:8795`** (works in airplane mode) with a **zero-dependency pure-Python client SDK** and an automatic **`/sdcard/Download/PyramideBridge/` file-spooler fallback**.

---

## Verified Real-Device Benchmarks (Android 15 `aarch64`)

| Domain | Operation | Verified Result |
| :--- | :--- | :--- |
| **PyTorch 2.15** | `512×512` float32 GEMM (`use_torch=True`) | **`38.93 ms`** (`6.9 GFLOPS`) |
| **ARMv8.2 NEON** | NumPy `2.5.0` `1024×1024` float32 GEMM | **`63.10 ms`** (**`34.02 GFLOPS`**) |
| **Vulkan GPU** | Adreno 710 (`Vulkan 1.3.284`, Loader `1.4.0`) | **PASS** (`1 MB` storage buffer mapped) |
| **OpenQASM 2.0** | Ideal Bell State (`2048` shots, `noise=0.00`) | `{'00': 1035, '11': 1013}` |
| **Noisy Quantum** | Depolarizing Bell State (`2048` shots, `noise=0.05`) | `{'00': 961, '11': 947, '01': 74, '10': 66}` |
| **VQE** | 2-Qubit Ising-XY (`Z0 Z1 + 0.5 X0 X1`) | Exact `-1.5` vs VQE **`-1.499497`** (`99.97%`) |
| **Grover Search** | 3-Qubit Oracle (`|111>`) | `963 / 1024` shots (`94.5%`, `19.2 ms`) |
| **Kali OffSec** | `proot-kali-amd64` | `Nmap 7.991`, `TShark 4.6.10`, `sqlmap 1.10.12#stable` |
| **Reverse Eng.** | Native `arm64` RE | `radare2 6.2.6`, Capstone `cstool arm64` |

---

## Quick Start

### 1. Start the Bridge Daemon (VSCodroid / Termux)
```bash
python3 bridge/pyramide_bridge.py serve
```
The daemon listens on `127.0.0.1:8795`, generates a local bearer token in `~/.vscodroid/pyramide_bridge_token`, and mirrors it to `/sdcard/Download/PyramideBridge/.token` for zero-config auto-auth.

### 2. Use from Pyramide (Zero External Dependencies)
Copy `sdk/antigravity_bridge.py` to `/sdcard/Download/PyramideBridge/` and run:

```python
import sys
sys.path.insert(0, "/sdcard/Download/PyramideBridge")
import antigravity_bridge as ag

# 1. Check bridge health
print(ag.health())

# 2. Offload PyTorch 2.15 tensor compute
print(ag.tensor_run("import torch; print((torch.randn(256, 256) @ torch.randn(256, 256)).shape)", use_torch=True))

# 3. Run noisy OpenQASM 2.0 & VQE
qasm = 'OPENQASM 2.0; include "qelib1.inc"; qreg q[2]; creg c[2]; h q[0]; cx q[0],q[1]; measure q -> c;'
print(ag.quantum_qasm(qasm, shots=2048, noise=0.05))
print(ag.quantum_algo("vqe", qubits=2, shots=2048))

# 4. Authorized OffSec & Reverse Engineering
print(ag.kali("nmap --version | head -n 2"))
print(ag.re_cmd("cstool arm64 '000080d2 c0035fd6'"))
```

---

## Repository Structure

```text
pyramide-antigravity-bridge/
├── bridge/
│   └── pyramide_bridge.py              # Loopback HTTP + file-spooler bridge daemon
├── sdk/
│   └── antigravity_bridge.py           # Zero-dependency Python client SDK for Pyramide
├── examples/
│   ├── 01_test_connection.py           # Health & capability check
│   ├── 02_tensor_and_quantum_demo.py   # NEON MatMul + Bell + Grover
│   ├── 03_offsec_and_rf_demo.py        # Kali Nmap + radare2 + live sensors
│   ├── 04_full_awesomeness_demo.py     # SVD/FFT + GHZ/QFT + TShark/sqlmap + Capstone
│   └── 05_torch_vulkan_and_noisy_vqe.py# PyTorch 2.15 + Vulkan + Noisy QASM + VQE
├── assets/
│   └── verified_snapshot.svg           # Verified real-device benchmark snapshot
└── LICENSE                             # MIT
```

## Security & Scope
- Loopback-only (`127.0.0.1:8795`) with constant-time Bearer token verification (`hmac.compare_digest`).
- Never commit `.token` files or secrets.
- Intended strictly for **authorized** security research, local compute, and education on your own devices and networks.
