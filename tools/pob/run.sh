#!/bin/bash
# Runs a Lua action script inside headless Path of Building (PoE2).
# Usage: tools/pob/run.sh <action.lua> [args...]
# Paths given as arguments must be absolute: the process runs from PoB's src folder.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
POB_HOME="${POB_HOME:-$ROOT/.cache/pob}"
if [ ! -d "$POB_HOME/repo/src" ] || [ ! -f "$POB_HOME/lib/lua-utf8.so" ]; then
	echo "Path of Building is not set up. Run tools/pob/setup.sh first." >&2
	exit 2
fi
cd "$POB_HOME/repo/src"
export LUA_PATH="../runtime/lua/?.lua;../runtime/lua/?/init.lua;$ROOT/tools/pob/?.lua;;"
export LUA_CPATH="$POB_HOME/lib/?.so;;"
exec luajit "$ROOT/tools/pob/headless.lua" "$@"
