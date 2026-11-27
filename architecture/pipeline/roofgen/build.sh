#!/usr/bin/env bash
# Build the two roof tools (CGAL >= 6.0 weighted straight skeleton) next to this script.
# Needs a C++17 compiler and the CGAL, Boost, GMP and MPFR headers and libraries:
#   macOS:          xcode-select --install && brew install cgal
#   Debian/Ubuntu:  sudo apt install g++ libcgal-dev libgmp-dev libmpfr-dev   (libcgal-dev must be 6.0 or newer)
# Elsewhere set CGAL_PREFIX to the folder that holds include/CGAL and lib/.
set -euo pipefail
cd "$(dirname "$0")"
PREFIX="${CGAL_PREFIX:-}"
if [ -z "$PREFIX" ] && command -v brew >/dev/null 2>&1; then PREFIX="$(brew --prefix)"; fi
if [ -z "$PREFIX" ] && [ -n "${CONDA_PREFIX:-}" ]; then PREFIX="$CONDA_PREFIX"; fi
PREFIX="${PREFIX:-/usr}"
if [ ! -d "$PREFIX/include/CGAL" ]; then
  echo "CGAL headers not found in $PREFIX/include (brew install cgal, or apt install libcgal-dev, or set CGAL_PREFIX)" >&2
  exit 1
fi
for t in roofgen roofgen_exact; do
  ${CXX:-c++} -O2 -std=c++17 -DNDEBUG -I"$PREFIX/include" "$t.cpp" -o "$t" -L"$PREFIX/lib" -Wl,-rpath,"$PREFIX/lib" -lgmp -lmpfr
done
echo "built: $(pwd)/roofgen $(pwd)/roofgen_exact"
