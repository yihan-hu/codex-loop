#!/bin/zsh
set -euo pipefail
umask 077

here=${0:A:h}
state_dir="${GEMINI_LOOP_STATE_DIR:-$HOME/Library/Application Support/Gemini Codex Loop}"
python="$state_dir/.venv/bin/python"
public_port="${GEMINI_LOOP_HTTPS_PORT:-8443}"
local_port="${GEMINI_LOOP_LOCAL_PORT:-18765}"

if [[ ! -x "$python" ]]; then
    printf 'Create the Python environment described in the Gemini tutorial first.\n' >&2
    exit 1
fi
if ! command -v tailscale >/dev/null; then
    printf 'Install the Tailscale CLI and make it available in PATH.\n' >&2
    exit 1
fi
if [[ "$public_port" != 443 && "$public_port" != 8443 && "$public_port" != 10000 ]]; then
    printf 'Choose a Tailscale Funnel HTTPS port: 443, 8443 or 10000.\n' >&2
    exit 1
fi
if [[ "$local_port" != <1-65535> ]]; then
    printf 'Choose a valid local TCP port.\n' >&2
    exit 1
fi

host=$(tailscale status --json | "$python" -c '
import json, sys

status = json.load(sys.stdin)
host = (status.get("Self") or {}).get("DNSName", "").rstrip(".")
if status.get("BackendState") != "Running" or not host.endswith(".ts.net"):
    sys.exit("Connect Tailscale and enable MagicDNS before starting this bridge.")
print(host)
')
origin="https://$host"
[[ "$public_port" == 443 ]] || origin+=":$public_port"
target="http://127.0.0.1:$local_port"

route=$(tailscale funnel status --json | "$python" -c '
import json, sys

config = json.load(sys.stdin) or {}
key, port, target = sys.argv[1:]
listener = (config.get("TCP") or {}).get(port, {})
handlers = ((config.get("Web") or {}).get(key) or {}).get("Handlers", {})
if listener.get("TCPForward") or handlers and handlers != {"/": {"Proxy": target}}:
    sys.exit("Choose a free HTTPS port. This port already serves a different application.")
if handlers and not (config.get("AllowFunnel") or {}).get(key):
    sys.exit("This port is configured for private Serve. Choose a free HTTPS port.")
print("ready" if handlers else "add")
' "$host:$public_port" "$public_port" "$target")
if [[ "$route" == add ]]; then
    tailscale funnel --bg --https="$public_port" "$target"
fi

exec "$python" "$here/bridge.py" --origin "$origin" --port "$local_port" --state-dir "$state_dir"
