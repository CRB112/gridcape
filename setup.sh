#!/usr/bin/env bash
# One-time setup. Needs uv, git and a C++ compiler. Safe to run again.
#   ./setup.sh           Python side
#   ./setup.sh browser   also installs the browser compiler (about 1.5 GB, in .emsdk)
set -euo pipefail
cd "$(dirname "$0")"

uv sync --only-group build  # the build tools have to be there before gridcape is built
uv sync

if [[ "${1:-}" == browser ]]; then
  [[ -d .emsdk ]] || git clone -q --depth 1 -b 7.0.5 https://github.com/emscripten-core/emsdk .emsdk
  .emsdk/emsdk install 7.0.5
  .emsdk/emsdk activate 7.0.5
fi
