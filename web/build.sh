#!/usr/bin/env bash
# Build the web page: compile the C++ for the browser, and pack the map data.
# To see it: python3 -m http.server -d web, then open http://localhost:8000
set -euo pipefail
cd "$(dirname "$0")/.."
command -v em++ >/dev/null || EMSDK_QUIET=1 source .emsdk/emsdk_env.sh
em++ src/cape.cpp src/columns.cpp -std=c++17 -O3 -o web/gridcape.mjs \
  -sMODULARIZE -sEXPORT_ES6 -sALLOW_MEMORY_GROWTH -sENVIRONMENT=web,node \
  -sEXPORTED_FUNCTIONS=_cape_cin_columns,_parcel_path,_malloc,_free -sEXPORTED_RUNTIME_METHODS=HEAPF64
uv run scripts/prepare_page.py
ls -lh web/gridcape.mjs web/gridcape.wasm web/storm.bin
