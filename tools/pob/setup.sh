#!/bin/bash
# Downloads Path of Building (PoE2) at a pinned release and builds the one native
# Lua library it needs, into .cache/pob (ignored by git). Needs git, gcc and LuaJIT
# with its headers (luajit-2.1).
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
POB_HOME="${POB_HOME:-$ROOT/.cache/pob}"
POB_TAG="${POB_TAG:-v0.28.0}"
LUAUTF8_TAG="0.1.6"
LUAJIT_INCLUDE="${LUAJIT_INCLUDE:-/usr/include/luajit-2.1}"

mkdir -p "$POB_HOME/lib"
if [ ! -d "$POB_HOME/repo/src" ]; then
	git clone --depth 1 --branch "$POB_TAG" https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2.git "$POB_HOME/repo"
	rm -rf "$POB_HOME/repo/.git"
fi
if [ ! -f "$POB_HOME/lib/lua-utf8.so" ]; then
	[ -d "$POB_HOME/luautf8/src" ] || git clone --depth 1 --branch "$LUAUTF8_TAG" https://github.com/starwing/luautf8.git "$POB_HOME/luautf8/src"
	gcc -O2 -shared -fPIC -I"$LUAJIT_INCLUDE" "$POB_HOME/luautf8/src/lutf8lib.c" -o "$POB_HOME/lib/lua-utf8.so"
fi
echo "Path of Building $POB_TAG ready in $POB_HOME"
