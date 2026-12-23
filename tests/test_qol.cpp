// Task 14 of docs/work_plan.md: the logic behind the quality-of-life fixes. The screens themselves are drawn by the presentation.
#include "story.h"

TEST_CASE("a pinned quest survives saving and loading, and pinning another moves the pin") {
    auto s = store("qol_pin");
    Game g(content(), &s, 3);
    g.newGame(); finish(g);
    REQUIRE(g.content().quests.count("cold_lanterns")); REQUIRE(g.content().quests.count("stolen_river"));
    CHECK(g.pinnedQuest().empty());
    g.pinQuest("cold_lanterns");
    CHECK(g.pinnedQuest() == "cold_lanterns");
    Game h = reload(g, s);
    CHECK(h.pinnedQuest() == "cold_lanterns");
    h.pinQuest("stolen_river");
    CHECK(h.pinnedQuest() == "stolen_river");
    int pins = 0; for (auto& [k, v] : h.world().flags) pins += k.rfind("pin.", 0) == 0;
    CHECK(pins == 1);
    h.pinQuest("");
    CHECK(h.pinnedQuest().empty());
    h.pinQuest("no_such_quest");
    CHECK(h.pinnedQuest().empty());
}

TEST_CASE("with both charm slots full, a charm replaces the slot asked for") {
    Game g(content(), nullptr, 3);
    g.newGame(); finish(g);
    std::vector<std::string> charms;
    for (auto& [id, d] : g.content().items) if (d.kind == "charm" && charms.size() < 3) charms.push_back(id);
    REQUIRE(charms.size() == 3);
    for (auto& id : charms) D::character(g).items.push_back({id, 1, 0});
    REQUIRE(g.equip(charms[0])); REQUIRE(g.equip(charms[1]));
    CHECK(g.character().charm[0] == charms[0]); CHECK(g.character().charm[1] == charms[1]);
    REQUIRE(g.equip(charms[2], 1));
    CHECK(g.character().charm[0] == charms[0]); CHECK(g.character().charm[1] == charms[2]);
    REQUIRE(g.equip(charms[1], 0));
    CHECK(g.character().charm[0] == charms[1]); CHECK(g.character().charm[1] == charms[2]);
}
