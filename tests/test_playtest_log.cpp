// Task 15 of docs/work_plan.md: a scripted run through the playtest log. Every kind of line appears, with its fields.
#include "playtest_log.h"
#include "story.h"

namespace {
std::map<std::string, std::string> fields(const std::string& line) {
    std::map<std::string, std::string> f;
    size_t at = 0;
    while (at < line.size()) {
        size_t tab = line.find('\t', at), eq = line.find('=', at);
        if (tab == std::string::npos) tab = line.size();
        if (eq < tab) f[line.substr(at, eq - at)] = line.substr(eq + 1, tab - eq - 1);
        at = tab + 1;
    }
    return f;
}
}  // namespace

TEST_CASE("the playtest log records deaths, quest stages, maps, purchases, upgrades and boss fights with their fields") {
    Game g(content(), nullptr, 9);
    PlaytestLog log;
    std::vector<std::string> lines;
    auto run = [&](int ticks, Input in = {}) { for (int i = 0; i < ticks; i++) { g.update(in); auto l = log.take(g, g.takeEvents()); lines.insert(lines.end(), l.begin(), l.end()); } };
    auto drain = [&] { run(1); };   // events reach the outbox at the end of a tick
    g.newGame(); finish(g); drain();                                   // the first chapter's quest stages
    g.enterMap("stone_ferry", "from_scroll"); drain();                 // a map, and the way in
    D::openShop(g, "pearl_merchant"); D::character(g).pearls = 1000;
    REQUIRE(g.buy("peach")); REQUIRE(g.upgrade(g.character().weapon)); drain();
    g.closeTop();
    D::enemies(g).clear();
    REQUIRE(g.spawn("catfish_demon", g.player().pos + Vec2{40, 0}));   // a boss wakes, and is beaten
    run(30);
    D::enemies(g).each([&](Enemy& e) { e.hp = 1; });
    D::enemies(g).each([&](Enemy& e) { D::strike(g, e, "player_heavy"); });
    run(5);
    D::dialogue(g); drain();
    D::player(g).hp = 1; D::player(g).mercy = 0; D::player(g).state = Player::Free;   // then the player dies to a blow
    D::hit(g, "general_palm", g.player().pos + Vec2{10, 0});
    run(1);   // events reach the outbox at the end of a tick

    std::map<std::string, std::vector<std::map<std::string, std::string>>> by;
    for (auto& l : lines) { auto f = fields(l); by[f["event"]].push_back(f); }
    auto has = [&](const char* kind, std::initializer_list<const char*> keys) {
        CAPTURE(std::string(kind));
        REQUIRE(!by[kind].empty());
        for (auto k : keys) { CAPTURE(k); CHECK(by[kind].back().count(k)); CHECK(!by[kind].back()[k].empty()); }
    };
    has("quest", {"quest", "stage", "time"});
    has("map", {"map", "entry", "time"});
    CHECK(by["map"].back()["map"] == "stone_ferry"); CHECK(by["map"].back()["entry"] == "from_scroll");
    has("purchase", {"item", "price"}); CHECK(by["purchase"].back()["item"] == "peach"); CHECK(std::stoi(by["purchase"].back()["price"]) > 0);
    has("upgrade", {"item", "price"});
    has("boss", {"boss", "result", "seconds", "health"}); CHECK(by["boss"].back()["boss"] == "catfish_demon"); CHECK(by["boss"].back()["result"] == "won");
    has("death", {"map", "x", "y", "by", "level", "time"}); CHECK(by["death"].back()["by"] == "general_palm");
}
