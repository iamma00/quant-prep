#include "orderbook/engine.hpp"

#include <fstream>
#include <iostream>
#include <sstream>
#include <string>

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#endif

int main(int argc, char** argv) {
    if (argc != 2) {
        std::cerr << "usage: p01_replay <tape>\n";
        return 64;
    }
    std::ifstream input(argv[1], std::ios::binary);
    if (!input) {
        std::cerr << "cannot open " << argv[1] << "\n";
        return 66;
    }
    std::ostringstream buffer;
    buffer << input.rdbuf();

    std::string error;
    const std::string output = orderbook::replay_text(buffer.str(), &error);
    if (!error.empty()) {
        std::cerr << "invariant failure: " << error << "\n";
        return 70;
    }

#ifdef _WIN32
    _setmode(_fileno(stdout), _O_BINARY);
#endif
    std::cout << output;
    return 0;
}
