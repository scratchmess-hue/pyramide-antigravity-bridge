import json
import sys

sys.path.insert(0, "/sdcard/Download/PyramideBridge")
import antigravity_bridge as ag

print("=== 1. Kali Rolling OffSec Check ===")
print(json.dumps(ag.kali("nmap --version | head -n 2"), indent=2))

print("\n=== 2. IDA / Binutils RE Check ===")
print(json.dumps(ag.re_cmd("r2 -v | head -n 1"), indent=2))

print("\n=== 3. Live Device RF / Sensors ===")
res = ag.sensors()
print("Sensors ok:", res.get("ok"))
