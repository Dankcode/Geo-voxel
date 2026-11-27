#!/usr/bin/env bash
# Build the roof tools for the browser: wasm/roofgen.mjs + wasm/roofgen.wasm (one module with both kernels).
# Needs Emscripten (https://emscripten.org: emsdk install latest && source emsdk_env.sh), the CGAL 6 headers
# (CGAL_INCLUDE, e.g. from the CGAL-6.x-library.tar.xz release) and the Boost headers (BOOST_INCLUDE: the folder
# that holds boost/). GMP is not used: CGAL_DISABLE_GMP selects Boost.Multiprecision for the exact numbers, and
# CGAL_ALWAYS_ROUND_TO_NEAREST keeps the interval filters sound (WebAssembly cannot change the rounding mode). A few
# near-degenerate roofs come out differently from the native GMP build; both pass the roof checks.
# The output is committed, so you only need this after changing roofgen*.cpp.
set -euo pipefail
cd "$(dirname "$0")"
CGAL_INCLUDE="${CGAL_INCLUDE:-/usr/include}"; BOOST_INCLUDE="${BOOST_INCLUDE:-/usr/include}"
T=$(mktemp -d); mkdir -p "$T/inc" wasm; ln -s "$BOOST_INCLUDE/boost" "$T/inc/boost"
F="-O2 -std=c++17 -DNDEBUG -DCGAL_DISABLE_GMP=1 -DCGAL_NO_GMP=1 -DCGAL_ALWAYS_ROUND_TO_NEAREST=1 -fexceptions -I$CGAL_INCLUDE -I$T/inc"
em++ $F -Dmain=roofgen_epick_main -c roofgen.cpp -o "$T/a.o"
em++ $F -Dmain=roofgen_epeck_main -c roofgen_exact.cpp -o "$T/b.o"
em++ $F -c wasm-entry.cpp -o "$T/w.o"
em++ -O2 -fexceptions "$T/a.o" "$T/b.o" "$T/w.o" -lembind -sMODULARIZE=1 -sEXPORT_ES6=1 -sEXPORT_NAME=RoofgenModule \
  -sALLOW_MEMORY_GROWTH=1 -sENVIRONMENT=web,worker,node -o wasm/roofgen.mjs
rm -rf "$T"; echo "built: $(pwd)/wasm/roofgen.mjs + roofgen.wasm"
