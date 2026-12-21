// Ways to play through the story: walk up to things, pick choices, win fights, save and load.
#pragma once
#include "helpers.h"

inline int npc(const Game& g, const std::string& id) {
    for (size_t i = 0; i < g.map().objects.size(); i++) if (g.map().objects[i].id == id) return (int)i;
    return -1;
}
// Walks up to something and uses it, the way a player would.
inline void use(Game& g, const std::string& id) {
    int i = npc(g, id);
    REQUIRE_MESSAGE(i >= 0, id);
    REQUIRE_MESSAGE(g.objectActive(i), id);
    D::enemies(g).each([&](Enemy& e) { if (e.awake() && !e.def->boss()) e.state = Enemy::Return; });
    D::place(g, g.objectPosition(i) + Vec2{0, 14});
    D::player(g).facing = {0, -1};
    step(g, 1);
    REQUIRE_MESSAGE(g.interactTarget() == i, id);
    Input in; in.interact = true;
    step(g, 1, in);
}
// Picks the choice whose text contains the words.
inline void say(Game& g, const std::string& words) {
    for (int guard = 0; guard < 20; guard++) {
        REQUIRE(g.mode() == Mode::Dialogue);
        auto cs = g.choices();
        for (size_t i = 0; i < cs.size(); i++)
            if (g.content().text(cs[i].choice->text).find(words) != std::string::npos) { REQUIRE(cs[i].enabled); g.choose((int)i); step(g, 1); return; }
        REQUIRE_MESSAGE(cs.empty(), "no such choice: " << words);
        g.choose(0);
    }
    FAIL("never offered: " << words);
}
inline void finish(Game& g) { for (int i = 0; i < 20 && g.mode() == Mode::Dialogue; i++) g.choose((int)g.choices().size() - 1); step(g, 1); }
inline void killGroup(Game& g, const std::string& group) {
    D::enemies(g).each([&](Enemy& e) { if (e.group == group) e.hp = 0; });
    step(g, 1);
}
// Saves, loads into a new game and compares.
inline Game reload(Game& g, SaveStore& s) {
    D::enemies(g).each([](Enemy& e) { if (e.awake()) e.state = Enemy::Return; });
    REQUIRE(g.canSave());
    REQUIRE(g.saveTo("slot1"));
    Game h(content(), &s, 5);
    std::string err;
    REQUIRE_MESSAGE(h.loadFrom("slot1", err), err);
    CHECK(h.toSave() == g.toSave());
    return h;
}
inline SaveStore store(const char* name) {
    auto dir = std::filesystem::temp_directory_path() / (std::string("stone_monkey_test_") + name);
    std::filesystem::remove_all(dir);
    return SaveStore(dir.string());
}
