"""
Full Offline Awesomeness Demo for Pyramide <-> Antigravity Bridge
Run directly in Pyramide or VSCodroid!
"""

import json
import sys

sys.path.insert(0, "/sdcard/Download/PyramideBridge")
import antigravity_bridge as ag

print("=== 1. TENSOR SVD + FFT (VSCodroid ARMv8.2 NEON) ===")
svd = ag.tensor_svd([[3.0, 1.0], [1.0, 3.0]])
print("SVD singular values:", svd.get("result", {}).get("s"), f"({svd.get('elapsed_ms')} ms)")

fft = ag.tensor_fft([0.0, 1.0, 0.0, -1.0, 0.0, 1.0, 0.0, -1.0])
print("FFT magnitudes:", [round(x, 2) for x in fft.get("result", {}).get("magnitude", [])], f"({fft.get('elapsed_ms')} ms)")

print("\n=== 2. CUSTOM OPENQASM 2.0 CIRCUIT (3-Qubit GHZ State) ===")
qasm_ghz = """
OPENQASM 2.0;
include "qelib1.inc";
qreg q[3];
creg c[3];
h q[0];
cx q[0],q[1];
cx q[1],q[2];
measure q -> c;
"""
ghz = ag.quantum_qasm(qasm_ghz, shots=1024)
q_data = ghz.get("quantum", {})
print("GHZ counts:", q_data.get("counts"), "| entanglement (bits):", q_data.get("entanglementEntropyBits"), f"({q_data.get('elapsedMs')} ms)")

print("\n=== 3. QUANTUM QFT (3 Qubits) ===")
qft = ag.quantum_algo("qft", qubits=3, shots=1024)
qft_data = qft.get("quantum", {})
print("QFT top probabilities:", qft_data.get("topProbabilities"), f"({qft_data.get('elapsedMs')} ms)")

print("\n=== 4. KALI OFFSEC TOOLCHAIN (PRoot amd64) ===")
kali_check = ag.kali("echo -n 'tshark: '; tshark --version | head -n 1; echo -n 'sqlmap: '; sqlmap --version")
if kali_check.get("ok"):
    try:
        inner = json.loads(kali_check["stdout"])
        print(inner.get("stdout", "").strip())
    except Exception:
        print(kali_check.get("stdout", "").strip())

print("\n=== 5. REVERSE ENGINEERING (Capstone / Binutils) ===")
re_check = ag.re_cmd("cstool arm64 '000080d2 c0035fd6'")
print("ARM64 disasm (mov x0, #0; ret):")
print(re_check.get("stdout", "").strip())

print("\n=== 6. LIVE HARDWARE SENSORS & RF TELEMETRY ===")
rf = ag.rf_snapshot(scan=False)
print("RF snapshot ok:", rf.get("ok"), "| elapsed_ms:", rf.get("elapsed_ms"))
