#!/usr/bin/env bash
# Compile the C++ for the browser: web/gridcape.mjs and web/gridcape.wasm
set -euo pipefail
cd "$(dirname "$0")/.."
command -v em++ >/dev/null || EMSDK_QUIET=1 source .emsdk/emsdk_env.sh
em++ src/cape.cpp src/columns.cpp -std=c++17 -O3 -o web/gridcape.mjs \
  -sMODULARIZE -sEXPORT_ES6 -sALLOW_MEMORY_GROWTH -sENVIRONMENT=web,node \
  -sEXPORTED_FUNCTIONS=_cape_cin_columns,_malloc,_free -sEXPORTED_RUNTIME_METHODS=HEAPF64
ls -lh web/gridcape.mjs web/gridcape.wasm
