// WebAssembly entry for the roof tools (build-wasm.sh): roofgen(text, exact) runs the same main() with stdin/stdout as strings.
#include <sstream>
#include <string>
#include <iostream>
#include <emscripten/bind.h>
int roofgen_epick_main();
int roofgen_epeck_main();
std::string roofgen(const std::string& in, bool exact) {
  std::istringstream is(in); std::ostringstream os, es;
  auto *ci = std::cin.rdbuf(is.rdbuf()); auto *co = std::cout.rdbuf(os.rdbuf()); auto *ce = std::cerr.rdbuf(es.rdbuf());
  int rc = 3;
  try { rc = exact ? roofgen_epeck_main() : roofgen_epick_main(); } catch (const std::exception& e) { es << e.what(); rc = 4; } catch (...) { rc = 4; }
  std::cin.rdbuf(ci); std::cout.rdbuf(co); std::cerr.rdbuf(ce);
  return rc == 0 ? os.str() : "ERROR " + std::to_string(rc) + " " + es.str();
}
EMSCRIPTEN_BINDINGS(roofgen) { emscripten::function("roofgen", &roofgen); }
