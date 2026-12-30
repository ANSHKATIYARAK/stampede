#!/bin/sh
# Mac and Linux: sh start.sh
cd "$(dirname "$0")" || exit 1
[ -x .venv/bin/python ] || python3 -m venv .venv || exit 1
.venv/bin/python -c "import segno" 2>/dev/null || .venv/bin/python -m pip install -q segno || exit 1
exec .venv/bin/python -m stampede.server --lan "$@"
