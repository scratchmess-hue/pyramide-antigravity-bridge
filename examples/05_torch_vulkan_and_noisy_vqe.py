"""
Verified Demo:
  1. PyTorch 2.15 + ONNX Runtime + ARMv8.2 NEON / Adreno 710 Vulkan Compute
  2. Custom OpenQASM 2.0 (Ideal vs Noisy Density-Matrix) + VQE
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, "/sdcard/Download/PyramideBridge")
import antigravity_bridge as ag

results = {}

print("=== 1. PYTORCH 2.15 TENSOR COMPUTE (use_torch=True) ===")
torch_code = """
import json, time, torch
t0 = time.perf_counter()
a = torch.randn(512, 512, dtype=torch.float32)
b = torch.randn(512, 512, dtype=torch.float32)
c = a @ b
dt_ms = round((time.perf_counter() - t0) * 1000, 2)
gflops = round((2 * 512**3) / (dt_ms / 1000) / 1e9, 2)
print(json.dumps({
    "torch_version": torch.__version__,
    "shape": list(c.shape),
    "mean": round(float(c.mean()), 5),
    "std": round(float(c.std()), 5),
    "elapsed_ms": dt_ms,
    "gflops": gflops,
}))
"""
torch_res = ag.tensor_run(torch_code, use_torch=True, timeout=60)
results["torch"] = torch_res
print(json.dumps(torch_res, indent=2))

print("\n=== 2. ARMv8.2 NEON + ADRENO 710 VULKAN BENCHMARK ===")
bench_res = ag.tensor_bench()
results["bench"] = bench_res
print(bench_res.get("stdout", "").strip()[:1200])

print("\n=== 3. CUSTOM OPENQASM 2.0: IDEAL vs NOISY (p=0.05) BELL STATE ===")
qasm_bell = """
OPENQASM 2.0;
include "qelib1.inc";
qreg q[2];
creg c[2];
h q[0];
cx q[0],q[1];
measure q -> c;
"""
ideal = ag.quantum_qasm(qasm_bell, shots=2048, noise=0.0)
noisy = ag.quantum_qasm(qasm_bell, shots=2048, noise=0.05)
results["qasm_ideal"] = ideal
results["qasm_noisy"] = noisy
print("Ideal (noise=0.00):", ideal.get("quantum", {}).get("counts"))
print("Noisy (noise=0.05):", noisy.get("quantum", {}).get("counts"))

print("\n=== 4. VARIATIONAL QUANTUM EIGENSOLVER (VQE, 2 Qubits) ===")
vqe = ag.quantum_algo("vqe", qubits=2, shots=2048)
results["vqe"] = vqe
print(json.dumps(vqe.get("quantum", vqe), indent=2))

Path("/sdcard/Download/PyramideBridge/last_verified_results.json").write_text(
    json.dumps(results, indent=2), encoding="utf-8"
)
print("\nSaved verified results to /sdcard/Download/PyramideBridge/last_verified_results.json")
