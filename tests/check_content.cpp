// Fails the build when data files, maps or text do not fit together.
#include <fstream>
#include <iostream>
#include <regex>
#include <filesystem>
#include "content.h"
#include "map.h"

int main(int argc, char** argv) {
    std::string root = argc > 1 ? argv[1] : ".";
    auto content = sm::Content::load(root);
    auto problems = sm::checkContent(content);
    // Every key the interface asks for must have text as well (a trailing _ or . is the start of a longer key).
    std::regex key("\"(ui\\.[a-z0-9_.]+)\"");
    for (auto& f : std::filesystem::recursive_directory_iterator(root + "/src")) {
        if (f.path().extension() != ".cpp" && f.path().extension() != ".h") continue;
        std::ifstream in(f.path());
        std::string s((std::istreambuf_iterator<char>(in)), {});
        for (std::sregex_iterator i(s.begin(), s.end(), key), end; i != end; ++i)
            if ((*i)[1].str().back() != '.' && (*i)[1].str().back() != '_' && (*i)[1] != "ui.h" && !content.strings.count((*i)[1])) problems.push_back(f.path().filename().string() + ": no text for '" + (*i)[1].str() + "'");
    }
    for (auto& p : problems) std::cerr << "content error: " << p << "\n";
    // Totals that tools/economy.py prints too, so the two can be compared
    int placed = 0, chests = 0;
    for (auto& f : std::filesystem::directory_iterator(root + "/maps")) {
        if (f.path().extension() != ".tmj") continue;
        sm::MapData m; std::string err;
        if (!sm::loadMap(root, f.path().stem().string(), m, err)) continue;
        for (auto& o : m.objects) { placed += o.type == "enemy"; chests += o.type == "chest"; }
    }
    if (problems.empty()) std::cout << "content ok: " << content.dialogue.size() << " dialogues, " << content.attacks.size() << " attacks, " << content.strings.size() << " strings\n"
                                    << "totals: " << content.items.size() << " items, " << content.enemies.size() << " kinds of enemy, " << placed << " placed enemies, " << chests << " chests\n";
    return problems.empty() ? 0 : 1;
}
