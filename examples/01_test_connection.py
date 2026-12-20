import json
import sys

sys.path.insert(0, "/sdcard/Download/PyramideBridge")
import antigravity_bridge as ag

print("=== Antigravity <-> Pyramide Bridge Health ===")
print(json.dumps(ag.health(), indent=2))
