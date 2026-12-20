import json
import sys

sys.path.insert(0, "/sdcard/Download/PyramideBridge")
import antigravity_bridge as ag

print("=== 1. Tensor MatMul (VSCodroid NEON/NumPy) ===")
print(json.dumps(ag.tensor_matmul([[1, 2], [3, 4]], [[5, 6], [7, 8]]), indent=2))

print("\n=== 2. Quantum Bell State (q-lab) ===")
print(json.dumps(ag.quantum_algo("bell", qubits=2, shots=1024), indent=2))

print("\n=== 3. Quantum Grover Search (3 qubits) ===")
print(json.dumps(ag.quantum_algo("grover", qubits=3, shots=1024), indent=2))
