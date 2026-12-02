"""End-to-end check through Hermes's API server, the way MMCP calls it.

Run inside the container (reads API_SERVER_KEY from Hermes's own .env; never prints it):
  docker exec -i -u hermes hermes /opt/hermes/.venv/bin/python - < scripts/api-test.py

Asks the agent to call MMCP's read-only server_status tool and the plugin's mmcp_status tool, and
prints the reply. Costs one model call.
"""

import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, "/opt/hermes")
from hermes_cli.config import get_env_value  # noqa: E402

key = os.environ.get("API_SERVER_KEY") or get_env_value("API_SERVER_KEY") or ""
port = os.environ.get("API_SERVER_PORT", "8642")
body = {
    "model": "hermes-agent",
    "messages": [{"role": "user", "content": (
        "Integration test. Call the MMCP tool server_status (read-only) and the tool mmcp_status, then "
        "answer in one line: the Minecraft version, the number of online players, and the MMCP tool count "
        "from mmcp_status. No other tools.")}],
    "stream": False,
}
req = urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions", data=json.dumps(body).encode(),
                             headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
t0 = time.time()
with urllib.request.urlopen(req, timeout=300) as r:
    out = json.load(r)
print(f"{time.time() - t0:.1f}s:", out["choices"][0]["message"]["content"].strip())
