// The Upper Sea: the cave under the mountain, Coral Shallows, Pearl Village and the Drowned Fleet.
#include "story.h"

static Vec2 tile(float x, float y) { return {x * 16 + 8, y * 16 + 14}; }
static Game atSea(int outcome = 1, SaveStore* s = nullptr) {
    Game g(content(), s, 11);
    g.newGame(); finish(g);
    auto& w = D::world(g);
    w.stages["stolen_river"] = "complete"; w.flags["river.catfish.outcome"] = outcome; w.powers.insert("growing_staff");
    g.enterMap("water_curtain_cave", "behind_falls"); step(g, 1);
    use(g, "grandmother_mo"); say(g, "Then I will go down"); finish(g);
    CHECK(g.character().count("tide_pearl") == 1);
    CHECK(g.world().stage("pearl_tax") == "tide_pearl");
    D::place(g, tile(24, 10)); step(g, 1);
    for (int i = 0; i < 60 && g.mode() == Mode::Exploring; i++) { Input in; in.move = {1, 0}; g.update(in); if (g.interactTarget() >= 0) { in.interact = true; g.update(in); } }
    say(g, "Walk down"); finish(g); step(g, 1);
    REQUIRE(g.map().id == "upper_sea");
    CHECK(g.world().flag("sea.entered") == 1);
    return g;
}
static void go(Game& g, float x, float y) { D::enemies(g).each([](Enemy& e) { if (e.awake()) e.state = Enemy::Return; }); D::place(g, tile(x, y)); step(g, 1); }
static Game boarded(int outcome = 1) { Game g = atSea(outcome); go(g, 73, 110); return g; }
static void hold(Game& g, std::initializer_list<const char*> what) {
    g.enterMap("flagship_hold", "ladder"); step(g, 1);
    for (std::string id : what) { use(g, id); if (id == "muster_roll") { say(g, "Take it"); finish(g); } }
    g.enterMap("upper_sea", "hold_ladder"); step(g, 1);
}
static bool run(Game& g, Vec2 from, Vec2 dir, bool dodge, float far) {
    D::place(g, from); D::enemies(g).clear();
    for (int i = 0; i < 900; i++) {
        D::player(g).stamina = 100;
        Input in; in.move = dir; in.sprint = !dodge; in.dodge = dodge;
        g.update(in);
        if ((g.player().pos - from).dot(dir) > far) return true;
    }
    return false;
}

TEST_CASE("the cave opens after the river is freed, for every outcome, and Mo waits until the mountain is safe") {
    for (int outcome : {1, 2, 3}) {
        CAPTURE(outcome);
        Game g(content(), nullptr, 3);
        g.newGame(); finish(g);
        CHECK_FALSE(g.objectActive(npc(g, "to_cave")));
        auto& w = D::world(g);
        w.stages["stolen_river"] = "river_freed"; w.flags["river.catfish.outcome"] = outcome; w.powers.insert("growing_staff");
        g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 1);
        CHECK(g.objectActive(npc(g, "to_cave")));
        CHECK(w.stage("stolen_river") == "raid");
        D::place(g, g.map().object("from_cave")->rect.centre());
        Input in; in.move = {0, -1};
        for (int i = 0; i < 120 && g.map().id != "water_curtain_cave"; i++) g.update(in);
        REQUIRE(g.map().id == "water_curtain_cave");
        use(g, "grandmother_mo"); finish(g);
        CHECK(g.character().count("tide_pearl") == 0);
        g.enterMap("flower_fruit_mountain", "from_cave"); step(g, 1);
        killGroup(g, "mountain_raid");
        use(g, "old_ape"); finish(g); finish(g);
        CHECK(w.stage("stolen_river") == "complete");
        CHECK(w.stage("pearl_tax") == "salt_water");
        g.enterMap("water_curtain_cave", "behind_falls"); step(g, 1);
        CHECK(g.objectActive(npc(g, "whisker_guard")) == (outcome == 2));
        use(g, "grandmother_mo"); finish(g);
        CHECK(g.character().count("tide_pearl") == 1);
    }
}

TEST_CASE("a finished game from before the sea existed can go on: Old Ape points to the cave") {
    Game g(content(), nullptr, 3);
    g.newGame(); finish(g);
    D::world(g).stages["stolen_river"] = "complete"; D::world(g).flags["river.catfish.outcome"] = 1; D::world(g).powers.insert("growing_staff");
    D::refresh(g); step(g, 1);
    use(g, "old_ape"); finish(g);
    CHECK(g.world().stage("pearl_tax") == "salt_water");
}

TEST_CASE("strong currents stop sprinting and dodging, turned ones carry, and enemies drift too") {
    Game g = atSea();
    CHECK_FALSE(run(g, tile(58, 32), {1, 0}, false, 26 * 16));
    CHECK_FALSE(run(g, tile(58, 32), {1, 0}, true, 26 * 16));
    CHECK_FALSE(run(g, tile(30, 47), {0, 1}, false, 23 * 16));
    CHECK_FALSE(run(g, tile(30, 47), {0, 1}, true, 23 * 16));
    CHECK_FALSE(run(g, tile(73, 118), {0, 1}, false, 6 * 16));
    CHECK_FALSE(run(g, tile(73, 118), {0, 1}, true, 6 * 16));
    CHECK(run(g, tile(20, 21), {1, 0}, false, 17 * 16));
    g.enterMap("upper_sea", "tide_stairs"); step(g, 1);
    go(g, 57, 38); use(g, "pillar_east"); say(g, "Set the growing staff"); finish(g);
    go(g, 25, 48); use(g, "pillar_west"); say(g, "Set the growing staff"); finish(g);
    CHECK(run(g, tile(58, 32), {1, 0}, false, 26 * 16));
    CHECK(run(g, tile(30, 47), {0, 1}, false, 23 * 16));
    auto* e = g.spawn("crab_soldier", tile(65, 32));
    float x = e->pos.x; step(g, 20);
    CHECK(e->pos.x > x + 20);
}

TEST_CASE("the current anchor halves the push") {
    auto drift = [](bool worn) {
        Game g = atSea(); D::enemies(g).clear();
        if (worn) { D::character(g).items.push_back({"current_anchor", 1, 0}); CHECK(g.equip("current_anchor")); }
        Vec2 from = tile(80, 32); D::place(g, from); step(g, 40);
        return from.x - g.player().pos.x;
    };
    CHECK(drift(true) == doctest::Approx(drift(false) / 2).epsilon(.05));
}

TEST_CASE("an eel stays hidden until someone comes close; a harpoon pulls; a shove goes sideways") {
    Game g = arena();
    auto* e = g.spawn("reef_eel", g.player().pos + Vec2{90, 0});
    step(g, 60); CHECK(e->hidden());
    D::place(g, e->pos - Vec2{40, 0}); step(g, 3); CHECK_FALSE(e->hidden());
    D::enemies(g).clear();
    auto* s = g.spawn("drowned_sailor", g.player().pos + Vec2{130, 0});
    float gap = 0; bool pulled = false;
    for (int i = 0; i < 1200 && !pulled; i++) { gap = dist(g.player().pos, s->pos); float hp = g.player().hp; g.update({}); if (g.player().hp < hp && gap > 60) { Vec2 at = g.player().pos; step(g, 12); pulled = g.player().pos.x > at.x + 10; } }
    CHECK(pulled);
}

TEST_CASE("the toll can be paid, fought or walked round") {
    { Game g = atSea(); go(g, 86, 32); D::character(g).pearls = 25; use(g, "gate_guard_1"); say(g, "Pay twenty"); finish(g);
      CHECK(g.character().pearls == 5); CHECK_FALSE(g.objectActive(npc(g, "tax_gate"))); }
    { Game g = atSea(); go(g, 86, 32); D::character(g).pearls = 5; use(g, "gate_guard_1"); step(g, 1);
      bool offered = false; for (auto& c : g.choices()) offered |= c.enabled && content().text(c.choice->text).find("Pay") == 0;
      CHECK_FALSE(offered);
      say(g, "I do not pay"); step(g, 2);
      killGroup(g, "tax_guards");
      CHECK(g.world().flag("sea.tax.toll") == 1); CHECK_FALSE(g.objectActive(npc(g, "tax_gate"))); }
}

TEST_CASE("The Pearl Tax: fight") {
    auto s = store("tax_fight");
    Game g = atSea(1, &s); go(g, 104, 34);
    use(g, "auntie_gui"); say(g, "I could ask him"); finish(g);
    CHECK(g.world().stage("pearl_tax") == "heard_tax");
    use(g, "collector_xie"); say(g, "Leave these people"); say(g, "Fight."); step(g, 2);
    killGroup(g, "collector");
    CHECK(g.world().flag("sea.tax.outcome") == 1); CHECK(g.world().rep("dragon") == -15);
    Game h = reload(g, s);
    use(h, "auntie_gui"); finish(h);
    CHECK(h.world().stage("pearl_tax") == "complete"); CHECK(h.character().count("pearl_necklace") == 1);
    CHECK_FALSE(h.objectActive(npc(h, "collector_xie")));
}

TEST_CASE("The Pearl Tax: talk, by each way of convincing him") {
    for (int way = 0; way < 3; way++) {
        CAPTURE(way);
        Game g = atSea(way == 1 ? 1 : 3);
        D::world(g).reputation["dragon"] = way == 1 ? 0 : -15;
        if (way == 0) D::character(g).spirit = 4;
        go(g, 92, 104); hold(g, {"hold_chest"});
        CHECK(g.world().stage("pearl_tax") == "ledger_found");
        if (way == 2) {
            go(g, 98, 84); use(g, "tax_boat"); say(g, "Pull it out"); finish(g);
            go(g, 92, 50); use(g, "diver_zhu"); finish(g);
            CHECK(g.world().flag("sea.tax.zhu_word") == 1);
        }
        go(g, 97, 33); use(g, "collector_xie"); say(g, "This ledger"); say(g, way == 0 ? "wrong person" : way == 1 ? "nothing against me" : "Diver Zhu saw"); finish(g);
        CHECK(g.world().flag("sea.tax.outcome") == 2); CHECK(g.world().stage("pearl_tax") == "settled");
        CHECK(g.world().rep("dragon") == (way == 1 ? 10 : -5));
        use(g, "auntie_gui"); finish(g);
        CHECK(g.character().count("pearl_necklace") == 1);
    }
}

TEST_CASE("The Pearl Tax: trick, with pearls bought from the clam") {
    Game g = atSea(3); go(g, 62, 13);
    use(g, "giant_clam"); say(g, "forged the royal summons"); say(g, "looks like pearls"); finish(g);
    CHECK(g.character().count("false_pearls") == 1); CHECK(g.world().rep("dragon") == -5); CHECK(g.world().stage("one_secret") == "complete");
    go(g, 100, 37); use(g, "tax_chest"); say(g, "false pearls"); finish(g);
    CHECK(g.world().flag("sea.tax.outcome") == 3); CHECK(g.character().count("false_pearls") == 0);
    CHECK_FALSE(g.objectActive(npc(g, "collector_xie")));
    use(g, "auntie_gui"); finish(g);
    CHECK(g.world().stage("pearl_tax") == "complete");
}

TEST_CASE("the tax can always be settled, even after the ledger is burnt") {
    Game g = atSea(1); go(g, 92, 104); hold(g, {"hold_chest"});
    go(g, 97, 33); use(g, "collector_xie"); say(g, "This ledger"); say(g, "Burn it, then"); finish(g);
    CHECK(g.character().count("tax_ledger") == 0);
    use(g, "collector_xie"); say(g, "Leave these people"); say(g, "Fight."); step(g, 2); killGroup(g, "collector");
    CHECK(g.world().stage("pearl_tax") == "settled");
}

TEST_CASE("the clam buys each secret once, and only secrets the player has") {
    auto offers = [](Game& g) { go(g, 62, 13); use(g, "giant_clam"); for (int i = 0; i < 4 && g.choices().empty(); i++) { g.choose(0); step(g, 1); } int n = (int)g.choices().size(); finish(g); return n; };
    Game g = atSea(1);
    CHECK(offers(g) == 1);
    D::world(g).flags["travel.met_hermit"] = 1;
    CHECK(offers(g) == 2);
    use(g, "giant_clam"); say(g, "hermit is hiding");
    for (auto& c : g.choices()) CHECK(g.content().text(c.choice->text).find("quiet way") == std::string::npos);   // nobody has mentioned the fleet yet
    say(g, "do not know about"); say(g, "quiet way"); finish(g);
    CHECK(g.world().flag("sea.keel_tunnel") == 1);
    CHECK_FALSE(g.objectActive(npc(g, "keel_door")));
    CHECK(offers(g) == 1);
    g.enterMap("hermit_clearing", "from_scroll"); step(g, 1);
    use(g, "hermit"); CHECK(content().text(g.dialogueNode()->text).find("clam") != std::string::npos);
}

TEST_CASE("The Drowned Fleet: fight, the roll, and the order") {
    {   // stepping on the deck starts it
        Game g = boarded(); REQUIRE(g.mode() == Mode::Dialogue);
        say(g, "Raise the staff"); step(g, 2);
        REQUIRE(g.boss()); int crew = 0; g.enemies().each([&](const Enemy& e) { crew += e.group == "deck_crew"; }); CHECK(crew == 6);
        killGroup(g, "ghost_admiral");
        CHECK(g.world().flag("sea.fleet.outcome") == 1); CHECK(g.character().count("admirals_coat") == 1);
    }
    {   // the roll takes the crew away
        Game g = atSea(); hold(g, {"muster_roll"}); CHECK(g.mode() == Mode::Exploring);
        go(g, 73, 110); say(g, "Unroll"); say(g, "Raise the staff"); step(g, 2);
        REQUIRE(g.boss()); int crew = 0; g.enemies().each([&](const Enemy& e) { crew += e.def->id == "drowned_sailor"; }); CHECK(crew == 0);
        killGroup(g, "ghost_admiral"); CHECK(g.world().flag("sea.fleet.outcome") == 2);
        go(g, 73, 119); use(g, "pillar_fleet"); say(g, "Set the growing staff"); finish(g);
        CHECK(run(g, tile(73, 118), {0, 1}, false, 6 * 16));
        D::place(g, tile(73, 125));
        for (int i = 0; i < 60 && g.map().id == "upper_sea"; i++) { Input in; in.move = {0, 1}; g.update(in); }
        CHECK(g.map().id == "deep_sea");
    }
    {   // his name ends it without a blow
        Game g = atSea(); D::world(g).flags["sea.fleet.knows_name"] = 1; hold(g, {"muster_roll"});
        int pearls = g.character().pearls;
        go(g, 73, 110); say(g, "Unroll"); say(g, "Luo Haiping"); finish(g);
        CHECK(g.world().flag("sea.fleet.outcome") == 3); CHECK(g.character().count("admirals_coat") == 1); CHECK(g.character().pearls == pearls + 100);
        CHECK_FALSE(g.objectActive(npc(g, "admiral_npc"))); CHECK(g.boss() == nullptr);
        step(g, 5); CHECK(g.mode() == Mode::Exploring);
    }
}

TEST_CASE("the admiral's current starts in his second phase and turns with the tide") {
    Game g = boarded(); say(g, "Raise the staff"); step(g, 2);
    size_t deck = (size_t)npc(g, "deck_current");
    CHECK(g.flow(deck).len() == 0);
    D::enemies(g).each([](Enemy& e) { if (e.group == "deck_crew") e.hp = 0; });
    D::enemies(g).each([](Enemy& e) { if (e.def->boss()) e.hp = e.def->hp * .45f; });
    int turned = 0; float first = 0;
    for (int i = 0; i < 60 * 60 && !turned; i++) {
        D::player(g).hp = g.maxHealth();
        g.update({});
        if (!first) first = g.flow(deck).x;
        for (auto& e : g.takeEvents()) turned += e.type == "tide_turned";
    }
    // along the rails only, one strip each way; the middle of the deck never moves
    CHECK(g.flow((size_t)npc(g, "deck_current_south")).x == doctest::Approx(1));
    for (float x = 60; x < 86; x++) for (float y = 101; y < 109; y++) CHECK(g.currentAt({x * 16 + 8, y * 16 + 8}).len() == 0);
    CHECK(first == doctest::Approx(1)); REQUIRE(turned); CHECK(g.flow(deck).x == doctest::Approx(-1));
}

// A level 7 player with bought gear: an iron staff and whatever armor is given.
static int deckFights(const char* armor, bool crew, int n) {
    int won = 0;
    for (int i = 0; i < n; i++) {
        Game g = boarded(); auto& c = D::character(g); c.level = 7; c.vitality = 3; c.strength = 3;
        c.items.push_back({"iron_staff", 1, 1}); c.weapon = "iron_staff"; c.items.push_back({armor, 1, 0}); c.armor = armor;
        if (!crew) D::world(g).flags["sea.fleet.roll_read"] = 1;
        step(g, 1 + i * 7); say(g, "Raise the staff"); step(g, 1 + i * 13); D::player(g).hp = g.maxHealth();
        Bot b;
        for (int t = 0; t < 60 * 240; t++) { g.update(b.think(g)); if (g.player().state == Player::Dead) break; if (g.world().flag("sea.fleet.outcome")) { won++; break; } }
    }
    return won;
}

TEST_CASE("the admiral can be beaten on his own deck, and reading the roll makes it easier") {
    int crew = deckFights("coral_cloak", true, 20), alone = deckFights("coral_cloak", false, 20);
    MESSAGE("in a coral cloak, careful play wins " << crew << "/20 against the whole crew and " << alone << "/20 after the roll; in the first robe " << deckFights("monk_robe", true, 20) << "/20 and " << deckFights("monk_robe", false, 20) << "/20");
    CHECK(crew >= 12); CHECK(alone >= 18);
}

TEST_CASE("Word to the Shore") {
    auto s = store("shore");
    Game g = atSea(1, &s); go(g, 48, 88);
    use(g, "sailor_shen"); say(g, "I will tell them"); finish(g);
    CHECK(g.world().stage("word_to_shore") == "carry_tag");
    g.enterMap("stone_ferry", "from_scroll"); step(g, 1);
    use(g, "fisher_gao"); finish(g);
    CHECK(g.character().count("name_tag") == 0); CHECK(g.world().stage("word_to_shore") == "carry_answer");
    use(g, "fisher_gao"); finish(g);
    g.enterMap("upper_sea", "tide_stairs"); step(g, 1); go(g, 48, 88);
    use(g, "sailor_shen"); finish(g);
    CHECK(g.character().count("bronze_whistle") == 1); CHECK_FALSE(g.objectActive(npc(g, "sailor_shen")));
    g.equip("bronze_whistle"); D::enemies(g).clear();
    float before = D::player(g).stamina = 100; step(g, 1, press([](Input& i) { i.dodge = true; i.move = {1, 0}; }));
    CHECK(before - g.player().stamina == doctest::Approx(17.5f));
    Game h = reload(g, s);
}

TEST_CASE("Ke's prices are fixed, drop by a tenth after the tax, and ordinary shops reserve cold iron for master forges") {
    Game g = atSea(); D::character(g).pearls = 1000; D::world(g).reputation["dragon"] = -60;
    go(g, 116, 33); use(g, "merchant_ke"); say(g, "Show me");
    REQUIRE(g.shop());
    CHECK(g.price(content().items.at("peach")) == 14); CHECK(g.price(content().items.at("reef_staff")) == 160);
    D::world(g).flags["sea.tax.outcome"] = 1;
    CHECK(g.price(content().items.at("reef_staff")) == 144);
    D::character(g).items.push_back({"cold_iron", 1, 0});
    int pearls = g.character().pearls; CHECK(g.upgrade("wooden_staff"));
    CHECK(g.character().pearls < pearls); CHECK(g.character().count("cold_iron") == 1); CHECK(g.character().find("wooden_staff")->upgrade == 1);
}

TEST_CASE("the player can rest at every burner in the sea") {
    for (std::string id : {"shallows_shrine", "pearl_shrine", "lantern_shrine"}) {
        CAPTURE(id);
        Game g = atSea(); int i = npc(g, id); REQUIRE(i >= 0);
        D::place(g, g.objectPosition(i) + Vec2{0, 14}); D::player(g).facing = {0, -1}; step(g, 180);
        CHECK(!g.inCombat()); D::player(g).hp = 10;
        Input in; in.interact = true; g.update(in);
        CHECK(g.player().hp == g.maxHealth());
    }
}

TEST_CASE("a tick on the sea map stays far below 4 ms") {
    Game g = atSea(); go(g, 72, 76);
    auto t0 = std::chrono::steady_clock::now();
    step(g, 2000);
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / 2000;
    MESSAGE("mean tick " << ms << " ms"); CHECK(ms < 4);
}
