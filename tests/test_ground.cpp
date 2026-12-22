// The later ground regions: the Cracked Plain (Millet Cross, Horseshoe Quarry) and White Bone Ridge (Lantern Pass, White Bone Hall).
#include "story.h"

static Vec2 tile(float x, float y) { return {x * 16 + 8, y * 16 + 14}; }
static Game onPlain(SaveStore* s = nullptr) { Game g(content(), s, 11); g.newGame(); finish(g); g.enterMap("cracked_plain", "from_scroll"); step(g, 1); return g; }
static Game onRidge(SaveStore* s = nullptr) { Game g(content(), s, 11); g.newGame(); finish(g); g.enterMap("white_bone_ridge", "from_scroll"); step(g, 1); return g; }
static void calm(Game& g) { D::enemies(g).each([](Enemy& e) { if (e.awake()) e.state = Enemy::Return; }); }
static void ledger(Game& g) { g.enterMap("granary_cellar", "culvert"); step(g, 1); use(g, "granary_ledger"); say(g, "Take the ledger"); finish(g); g.enterMap("cracked_plain", "from_culvert"); step(g, 1); }
static void hall(Game& g) { g.enterMap("bone_hall", "door"); step(g, 1); }
static void ridge(Game& g) { g.enterMap("white_bone_ridge", "from_scroll"); step(g, 1); }
static void meet(Game& g, const char* who, const char* words) { use(g, who); say(g, words); finish(g); }

TEST_CASE("The Empty Granary: fight") {
    auto s = store("grain_fight");
    Game g = onPlain(&s);
    use(g, "millet_guard"); finish(g); CHECK(g.world().stage("empty_granary") == "dry_town");
    use(g, "magistrate_fang"); finish(g); CHECK(g.world().stage("empty_granary") == "heard_fang");
    use(g, "iron_npc"); say(g, "Leave the road alone"); say(g, "Fight."); step(g, 2);
    int foes = 0; g.enemies().each([&](const Enemy& e) { foes += e.group == "old_iron"; }); CHECK(foes == 4);
    CHECK_FALSE(g.objectActive(npc(g, "iron_npc")));
    D::enemies(g).each([](Enemy& e) { if (e.def->id == "iron_horse") e.hp = 0; }); step(g, 2);
    CHECK(g.world().flag("plain.grain.outcome") == 1); CHECK(g.character().count("plough_staff") == 1);
    foes = 0; g.enemies().each([&](const Enemy& e) { foes += e.group == "old_iron" && e.state != Enemy::Dead; }); CHECK(foes == 0);   // the others go home
    Game h = reload(g, s);
    use(h, "auntie_sui"); finish(h);
    CHECK(h.world().stage("empty_granary") == "complete"); CHECK(h.world().flag("place.white_bone_ridge") == 1);
}

TEST_CASE("The Empty Granary: talk, by each way of convincing Fang") {
    for (int way = 0; way < 3; way++) {
        CAPTURE(way);
        auto s = store("grain_talk");
        Game g = onPlain(&s);
        use(g, "magistrate_fang"); finish(g);
        ledger(g); CHECK(g.world().stage("empty_granary") == "ledger_found");
        if (way == 0) D::character(g).spirit = 3;
        if (way == 1) D::world(g).reputation["towns"] = 15;
        if (way == 2) { use(g, "clerk_dou"); say(g, "in front of Fang"); finish(g); }
        use(g, "magistrate_fang"); say(g, "three hundred sacks");
        say(g, way == 0 ? "nice brush" : way == 1 ? "aloud in the square" : "read it with me"); finish(g);
        CHECK(g.world().stage("empty_granary") == "granary_open");
        CHECK_FALSE(g.objectActive(npc(g, "cellar_door"))); CHECK(g.objectActive(npc(g, "to_cellar")));
        Game h = reload(g, s);
        use(h, "iron_npc"); say(h, "The granary is open"); finish(h);
        CHECK(h.world().flag("plain.grain.outcome") == 2); CHECK(h.world().rep("demons") == 10); CHECK(h.character().count("iron_shoe") == 1);
        CHECK(h.objectActive(npc(h, "iron_home"))); CHECK_FALSE(h.objectActive(npc(h, "iron_npc")));
        use(h, "auntie_sui"); finish(h); CHECK(h.world().stage("empty_granary") == "complete");
    }
}

TEST_CASE("The Empty Granary: trick, also for someone who starts at the quarry") {
    Game g = onPlain();
    ledger(g);
    use(g, "clerk_dou"); say(g, "convoy was leaving"); say(g, "Write it"); finish(g);
    CHECK(g.world().stage("empty_granary") == "convoy_ready");
    use(g, "iron_npc"); say(g, "Forty carts"); say(g, "at dark"); finish(g);
    CHECK(g.world().flag("plain.grain.outcome") == 3); CHECK(g.world().rep("demons") == -10); CHECK(g.character().count("false_manifest") == 0);
    use(g, "auntie_sui"); finish(g); CHECK(g.world().stage("empty_granary") == "complete");
}

TEST_CASE("White Bone Hall seals its exit during the boss fight and the third door convinces Abbot Jing") {
    Game g = onRidge();
    hall(g);
    use(g, "third_door_3"); finish(g);
    CHECK(g.world().flag("ridge.saw_third_door") == 1);
    use(g, "face_npc_1"); say(g, "Let them go"); say(g, "Fight."); step(g, 2);
    REQUIRE(g.boss());
    // Walking onto to_ridge while boss is active must keep the player inside bone_hall
    D::place(g, g.map().object("to_ridge")->rect.centre());
    step(g, 5);
    CHECK(g.map().id == "bone_hall");

    // Inspecting the third door + bringing the comb persuades Abbot Jing without needing Spirit/Towns/all three faces
    Game h = onRidge();
    hall(h); use(h, "third_door_3"); finish(h);
    ridge(h); use(h, "abbot_jing"); finish(h);
    use(h, "graves_chest");
    use(h, "abbot_jing"); say(h, "Bai Lian"); say(h, "third door"); finish(h);
    CHECK(h.world().stage("three_faces") == "abbot_convinced");
}

TEST_CASE("the bell: Mi hears it, and Old Iron then fights alone") {
    for (bool first : {true, false}) {   // to Mi first, or straight to the horse
        CAPTURE(first);
        Game g = onPlain();
        if (first) { use(g, "little_mi"); finish(g); CHECK(g.world().stage("barn_bell") == "asked"); }
        use(g, "barn_bell"); say(g, "Take the bell"); finish(g);
        CHECK(g.character().count("horse_bell") == 1); CHECK_FALSE(g.objectActive(npc(g, "barn_bell")));
        if (first) { use(g, "little_mi"); say(g, "take it to him"); finish(g); CHECK(g.world().stage("barn_bell") == "complete"); }
        use(g, "iron_npc"); say(g, "undid your rope"); say(g, "Leave the road alone"); say(g, "Fight."); step(g, 2);
        int foes = 0; g.enemies().each([&](const Enemy& e) { foes += e.group == "old_iron"; }); CHECK(foes == 1);
        killGroup(g, "old_iron");
        if (!first) { use(g, "little_mi"); finish(g); CHECK(g.world().stage("barn_bell") == "complete"); }
    }
}

TEST_CASE("a bowl of porridge opens the cart track") {
    Game g = onPlain();
    CHECK(g.cell(104, 21) == Cell::Solid);
    use(g, "auntie_sui"); say(g, "take a bowl"); finish(g);
    use(g, "lookout_hu"); say(g, "sent you this"); finish(g);
    CHECK(g.character().count("millet_porridge") == 0); CHECK(g.cell(104, 21) == Cell::Open);
}

TEST_CASE("the culvert and the cellar lead back to each other") {
    Game g = onPlain(); calm(g);
    D::place(g, g.map().object("from_culvert")->rect.centre());
    Input up; up.move = {0, -1};
    for (int i = 0; i < 120 && g.map().id == "cracked_plain"; i++) g.update(up);
    REQUIRE(g.map().id == "granary_cellar"); calm(g);
    Input left; left.move = {-1, 0};
    for (int i = 0; i < 160 && g.map().id == "granary_cellar"; i++) g.update(left);
    CHECK(g.map().id == "cracked_plain");
    g.enterMap("granary_cellar", "stairs"); step(g, 1);
    CHECK_FALSE(g.objectActive(npc(g, "to_town")));                // barred from the outside until Fang gives in
    D::world(g).flags["plain.cellar_open"] = 1; D::refresh(g); CHECK(g.objectActive(npc(g, "to_town")));
}

TEST_CASE("Three Faces: fight, one face after another, and broken faces stay broken") {
    auto s = store("faces_fight");
    Game g = onRidge(&s);
    use(g, "innkeeper_hong"); finish(g); CHECK(g.world().stage("three_faces") == "names_at_night");
    use(g, "abbot_jing"); finish(g); CHECK(g.world().stage("three_faces") == "heard_abbot");
    hall(g);
    use(g, "face_npc_1"); say(g, "Let them go"); say(g, "Fight."); step(g, 2);
    REQUIRE(g.boss()); CHECK(g.boss()->def->id == "bone_girl");
    killGroup(g, "face_1"); step(g, 3);
    REQUIRE(g.boss()); CHECK(g.boss()->def->id == "bone_mother"); CHECK_FALSE(g.objectActive(npc(g, "face_npc_2")));
    hall(g);                                                       // the player fell and came back
    CHECK(g.boss() == nullptr); CHECK(g.objectActive(npc(g, "face_npc_2"))); CHECK_FALSE(g.objectActive(npc(g, "face_npc_1")));
    Game h = reload(g, s);
    use(h, "face_npc_2"); say(h, "Let them go"); say(h, "Then the next one"); step(h, 2);
    killGroup(h, "face_2"); step(h, 3);
    REQUIRE(h.boss()); CHECK(h.boss()->def->id == "bone_lady");
    killGroup(h, "face_3"); step(h, 2);
    CHECK(h.world().flag("ridge.faces.outcome") == 1); CHECK(h.character().count("bone_staff") == 1);
    CHECK_FALSE(h.objectActive(npc(h, "sleeper_1"))); CHECK(h.objectActive(npc(h, "hall_chest")));
    ridge(h); CHECK(h.objectActive(npc(h, "lamplighter_wife")));
    use(h, "innkeeper_hong"); finish(h); CHECK(h.world().stage("three_faces") == "complete");
}

TEST_CASE("Three Faces: talk, by each way of convincing the abbot") {
    for (int way = 0; way < 3; way++) {
        CAPTURE(way);
        auto s = store("faces_talk");
        Game g = onRidge(&s);
        use(g, "abbot_jing"); finish(g);
        if (way == 0) D::character(g).spirit = 4;
        if (way == 2) D::world(g).reputation["towns"] = 20;
        if (way == 1) {
            CHECK_FALSE(g.objectActive(npc(g, "old_mother")));
            meet(g, "basket_girl", "What is yours"); CHECK_FALSE(g.objectActive(npc(g, "basket_girl")));
            meet(g, "old_mother", "What is yours"); meet(g, "old_father", "I asked you for yours");
        }
        use(g, "graves_chest"); CHECK(g.character().count("snow_comb") == 1);
        use(g, "abbot_jing"); say(g, "Bai Lian"); say(g, way == 0 ? "Then come and open it" : way == 1 ? "Three times she asked" : "whole town"); finish(g);
        CHECK(g.world().stage("three_faces") == "abbot_convinced"); CHECK_FALSE(g.objectActive(npc(g, "abbot_jing")));
        Game h = reload(g, s);
        hall(h); CHECK(h.objectActive(npc(h, "abbot_hall")));
        use(h, "face_npc_1"); say(h, "open the door"); finish(h);
        CHECK(h.world().flag("ridge.faces.outcome") == 2); CHECK(h.world().rep("underworld") == 15); CHECK(h.character().count("white_ribbon") == 1);
        CHECK_FALSE(h.objectActive(npc(h, "face_npc_1")));
        ridge(h); CHECK(h.objectActive(npc(h, "abbot_home")));
        use(h, "innkeeper_hong"); finish(h); CHECK(h.world().stage("three_faces") == "complete");
    }
}

TEST_CASE("Three Faces: trick, and the mirror also works between two fights") {
    for (int broken : {0, 1, 2}) {
        CAPTURE(broken);
        Game g = onRidge();
        use(g, "mirror_chest"); step(g, 1); CHECK(g.world().stage("three_faces") == "mirror_found");
        D::world(g).flags["ridge.faces_broken"] = broken;
        hall(g); use(g, "face_npc_" + std::to_string(broken + 1)); say(g, "brought you a mirror"); say(g, "Hold it steady"); finish(g);
        CHECK(g.world().flag("ridge.faces.outcome") == 3); CHECK(g.character().count("bone_mirror") == 1); CHECK(g.character().count("bronze_mirror") == 0);
        for (int i = 1; i <= 3; i++) CHECK_FALSE(g.objectActive(npc(g, "face_npc_" + std::to_string(i))));
    }
}

TEST_CASE("three lanterns, lit in any order, clear the bridge") {
    int order[3][3] = {{1, 2, 3}, {3, 1, 2}, {2, 3, 1}};
    for (auto& o : order) {
        Game g = onRidge();
        use(g, "lamplighter"); say(g, "I will light"); finish(g);
        auto guards = [&] { int n = 0; g.enemies().each([&](const Enemy& e) { n += e.group == "bridge"; }); return n; };
        CHECK(guards() == 3);
        for (int i : o) { std::string id = "lantern_" + std::to_string(i); use(g, id); say(g, "Light it"); finish(g); CHECK_FALSE(g.objectActive(npc(g, id))); }
        CHECK(g.world().stage("cold_lanterns") == "lit");
        use(g, "lamplighter"); finish(g);
        CHECK(g.world().stage("cold_lanterns") == "complete"); CHECK(g.character().count("long_wick") == 1); CHECK(guards() == 0);
    }
}

TEST_CASE("the growing staff crosses the gulf both ways, and nobody can without it") {
    Game g = onRidge();
    for (int k = 0; k < 2; k++) {
        const char* id = k ? "gulf_back" : "gulf_out"; calm(g);
        Vec2 at = g.map().object(id)->rect.centre(); D::place(g, at); D::player(g).facing = {0, k ? 1.f : -1.f}; step(g, 120);
        Input in; in.interact = true; g.update(in);
        if (!k) { CHECK(g.player().state != Player::Vault); D::world(g).powers.insert("growing_staff"); g.update(in); }
        CHECK(g.player().state == Player::Vault); step(g, 60);
        CHECK(std::abs(g.player().pos.y - at.y) > 9 * 16);
    }
}

TEST_CASE("the player can rest at every burner on the plain and the ridge") {
    for (std::string id : {"millet_shrine", "quarry_shrine", "pass_shrine", "graves_shrine", "yard_shrine"}) {
        CAPTURE(id);
        Game g = onPlain(); int i = npc(g, id);
        if (i < 0) { ridge(g); i = npc(g, id); }
        REQUIRE(i >= 0);
        D::place(g, g.objectPosition(i) + Vec2{0, 14}); D::player(g).facing = {0, -1}; step(g, 180);
        CHECK(!g.inCombat()); D::player(g).hp = 10;
        Input in; in.interact = true; g.update(in);
        CHECK(g.player().hp == g.maxHealth());
    }
}

TEST_CASE("people at Stone Ferry name both regions, and the new shops sell") {
    Game g(content(), nullptr, 4); g.newGame(); finish(g); g.enterMap("stone_ferry", "from_scroll"); step(g, 1);
    use(g, "merchant_bixi"); say(g, "beyond the town"); finish(g);
    CHECK(g.world().flag("place.cracked_plain") == 1); CHECK(g.world().flag("place.white_bone_ridge") == 1);
    g.enterMap("cracked_plain", "from_scroll"); step(g, 1); D::character(g).pearls = 500;
    use(g, "smith_ren"); say(g, "Show me"); REQUIRE(g.shop()); CHECK(g.shop()->id == "millet_smithy"); g.closeTop();
    ridge(g); use(g, "innkeeper_hong"); say(g, "What do you sell"); REQUIRE(g.shop()); CHECK(g.shop()->id == "pass_inn");
}

// How a careful player does. Level 5 with a bought staff on the plain, level 7 on the ridge.
static int wins(bool horse, bool alone, int n, int level, const char* staff, const char* armor, float* left = nullptr, int mistakes = 0) {
    int won = 0; float hp = 0;
    for (int i = 0; i < n; i++) {
        Game g = horse ? onPlain() : onRidge(); auto& c = D::character(g);
        c.level = level; c.vitality = (level - 1) / 2; c.strength = level - 1 - c.vitality;
        for (auto id : {staff, armor}) c.items.push_back({id, 1, 0});
        c.weapon = staff; c.armor = armor;
        if (alone) D::world(g).flags["plain.bell_given"] = 1;
        if (!horse) hall(g);
        step(g, 1 + i * 7);
        use(g, horse ? "iron_npc" : "face_npc_1"); say(g, horse ? "Leave the road alone" : "Let them go"); say(g, "Fight."); step(g, 1 + i * 5); D::player(g).hp = g.maxHealth();
        Bot b; b.mistakes = mistakes;
        for (int t = 0; t < 60 * 300; t++) {
            g.update(b.think(g)); if (g.player().state == Player::Dead) break;
            if (g.world().flag(horse ? "plain.grain.outcome" : "ridge.faces.outcome")) { won++; hp += g.player().hp / g.maxHealth(); break; }
        }
    }
    if (left) *left = won ? hp / won : 0;
    return won;
}
TEST_CASE("Old Iron can be beaten, and the bell makes it easier") {
    float a, b; int crew = wins(true, false, 20, 5, "iron_staff", "travel_cloak", &a), alone = wins(true, true, 20, 5, "iron_staff", "travel_cloak", &b);
    MESSAGE("Old Iron, level 5: " << crew << "/20 with his gang (" << (int)(a * 100) << "% health left), " << alone << "/20 after the bell (" << (int)(b * 100) << "%)");
    CHECK(crew >= 11); CHECK(alone >= 17);
}
TEST_CASE("the White Bone Lady can be beaten in one visit") {
    float a, b; int fine = wins(false, false, 20, 7, "temple_staff", "quilted_coat", &a), poor = wins(false, false, 20, 7, "iron_staff", "travel_cloak", &b);
    MESSAGE("three faces, level 7: " << fine << "/20 with the pass's gear (" << (int)(a * 100) << "%), " << poor << "/20 with old gear (" << (int)(b * 100) << "%)");
    CHECK(fine >= 13);
    int blunt = wins(false, false, 10, 7, "temple_staff", "quilted_coat", nullptr, 1);
    MESSAGE("never dodging wins " << blunt << "/10"); CHECK(blunt <= 1);
}
TEST_CASE("a tick on the new regions stays far below 4 ms") {
    for (bool plain : {true, false}) {
        Game g = plain ? onPlain() : onRidge(); D::place(g, plain ? tile(62, 46) : tile(60, 58));
        auto t0 = std::chrono::steady_clock::now(); step(g, 1000);
        CHECK(std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / 1000 < 4);
    }
}
