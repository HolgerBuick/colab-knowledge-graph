"""Small, harmless test: download this file from GitHub and run it in Google Colab.

This file does not access or modify the Knowledge Graph, project files, or credentials.
"""

import json
import platform
import sys
from datetime import datetime, timezone

result = {
    "status": "SUCCESS",
    "message": "Python code was downloaded from GitHub and executed in Colab.",
    "python_version": sys.version.split()[0],
    "platform": platform.platform(),
    "test_calculation": 19 * 23,
    "expected_calculation": 437,
    "calculation_passed": (19 * 23 == 437),
    "utc_time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
}

print("=== GITHUB TO COLAB TEST ===")
print(json.dumps(result, indent=2))
print("=== END OF TEST ===")
