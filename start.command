#!/bin/sh
# Run from the project directory, including when launched from macOS Finder.
set -eu
cd "$(dirname "$0")"
if [ ! -x .venv/bin/python ]; then
  python3 -m venv .venv
fi
py=.venv/bin/python
if ! "$py" -c 'from importlib.metadata import version
from pathlib import Path
for line in Path("requirements.txt").read_text().splitlines():
    package,expected=line.split("==")
    assert version(package)==expected' 2>/dev/null; then
  "$py" -m pip install -r requirements.txt
fi
"$py" -c 'from zoneinfo import ZoneInfo; ZoneInfo("America/New_York")'
port=${EL_PORT:-8715}
if [ -z "$port" ]; then port=8715; fi
printf 'ExecutiveLens · http://127.0.0.1:%s · Ctrl+C to stop\n' "$port"
if [ "$(uname -s)" = Darwin ]; then
  (sleep 2; open "http://127.0.0.1:$port") &
fi
exec "$py" app.py
