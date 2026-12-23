#include "story.h"

static Game atFerry(SaveStore* s = nullptr) {
    Game g(content(), s, 11);
    g.newGame(); finish(g);
    use(g, "old_ape"); say(g, "What stopped it"); finish(g);
    CHECK(g.world().stage("stolen_river") == "dry_falls");
    g.enterMap("stone_ferry", "from_scroll"); step(g, 1);
    use(g, "elder_qiao"); say(g, "get your river back"); finish(g);
    CHECK(g.world().stage("stolen_river") == "heard_elder");
    return g;
}
static void homecoming(Game& g, int outcome) {
    CHECK(g.world().flag("river.catfish.outcome") == outcome);
    CHECK(g.world().stage("stolen_river") == "river_freed");
    CHECK(g.world().powers.count("growing_staff") == 1);
    g.enterMap("flower_fruit_mountain", "from_scroll");
    step(g, 2);
    CHECK(g.world().stage("stolen_river") == "raid");
    int foes = 0;
    g.enemies().each([&](const Enemy& e) { foes += e.group == "mountain_raid"; });
    CHECK(foes == (outcome == 1 ? 7 : outcome == 2 ? 3 : 5));
    CHECK(g.objectActive(npc(g, "whisker_guard")) == (outcome == 2));
    killGroup(g, "mountain_raid");
    CHECK(g.world().stage("stolen_river") == "mountain_safe");
    CHECK(g.objectActive(npc(g, "whisker_guard")) == (outcome == 2));   // he waits until the talk with Old Ape
    use(g, "old_ape"); finish(g); finish(g);
    CHECK(g.world().stage("stolen_river") == "complete");
    CHECK_FALSE(g.objectActive(npc(g, "whisker_guard")));
    g.enterMap("water_curtain_cave", "behind_falls"); step(g, 1);
    CHECK(g.objectActive(npc(g, "whisker_guard")) == (outcome == 2));
    g.enterMap("flower_fruit_mountain", "from_cave"); step(g, 1);
}

TEST_CASE("after the peace with Old Whisker none of his people attack; they talk instead") {
    for (int outcome : {1, 2, 3}) for (std::string map : {"stone_ferry", "sunken_shrine", "flower_fruit_mountain", "ambush_road", "ambush_forest"}) {
        CAPTURE(outcome); CAPTURE(map);
        Game g(content(), nullptr, 3);
        g.newGame(); finish(g);
        D::world(g).stages["stolen_river"] = "river_freed"; D::world(g).flags["river.catfish.outcome"] = outcome;
        g.enterMap(map, g.map().object("start") && map.rfind("ambush", 0) != 0 ? "from_scroll" : "start"); step(g, 2);
        int fish = 0, all = 0, friends = 0;
        g.enemies().each([&](const Enemy& e) { all++; fish += e.def->id == "river_archer" || e.def->id == "shield_guard" || e.def->id == "eel_captain"; });
        for (size_t i = 0; i < g.map().objects.size(); i++) friends += !g.map().objects[i].standsFor.empty() && g.objectActive(i);
        CHECK((fish == 0) == (outcome == 2));
        if (map != "sunken_shrine") CHECK(all >= 3);
        CHECK(friends == (outcome != 2 ? 0 : map == "stone_ferry" ? 5 : map == "sunken_shrine" ? 3 : 0));
    }
    Game g(content(), nullptr, 3);      // a captain who was beaten before the peace does not come back for a chat
    g.newGame(); finish(g);
    g.enterMap("sunken_shrine", "door"); step(g, 1); killGroup(g, "shrine_hall"); killGroup(g, "shrine_entry");
    D::world(g).flags["river.catfish.outcome"] = 2; g.enterMap("sunken_shrine", "door"); step(g, 1);
    CHECK_FALSE(g.objectActive(npc(g, "eel_captain_friend"))); CHECK_FALSE(g.objectActive(npc(g, "shrine_guard_friend")));
}
TEST_CASE("content passes its checker") {
    for (auto& e : checkContent(content())) FAIL_CHECK(e);
}

TEST_CASE("The Stolen River: fight") {
    auto s = store("fight");
    Game g0 = atFerry(&s);
    Game g = reload(g0, s);
    use(g, "catfish_npc"); say(g, "or I open you"); say(g, "Fight.");
    step(g, 2);
    REQUIRE(g.boss() != nullptr);
    CHECK_FALSE(g.objectActive(npc(g, "catfish_npc")));
    CHECK_FALSE(g.canSave());
    killGroup(g, "catfish_boss");
    CHECK(g.character().count("jawbone_staff") == 1);
    CHECK(g.world().rep("demons") == -20);
    CHECK(g.layerShown(*std::find_if(g.map().layers.begin(), g.map().layers.end(), [](auto& l) { return l.name == "flood"; })));
    Game h = reload(g, s);
    homecoming(h, 1);
}

TEST_CASE("The Stolen River: talk, by each way of convincing the elder") {
    for (int way = 0; way < 3; way++) {
        CAPTURE(way);
        auto s = store("talk");
        Game g0 = atFerry(&s);
        use(g0, "old_stele"); say(g0, "Take the tablet"); finish(g0);
        CHECK(g0.character().count("carved_promise") == 1);
        Game g = reload(g0, s);
        if (way == 0) { D::character(g).points = 2; g.spendPoint("spirit"); g.spendPoint("spirit"); }
        if (way == 1) use(g, "barn_chest");
        if (way == 2) killGroup(g, "landing_tigers");
        use(g, "elder_qiao"); say(g, "This stone says");
        say(g, way == 0 ? "Will you?" : way == 1 ? "Start with this basket" : "would back you");
        finish(g);
        CHECK(g.world().stage("stolen_river") == "elder_convinced");
        Game h = reload(g, s);
        use(h, "catfish_npc"); say(h, "keep its promise"); finish(h);
        CHECK(h.world().rep("demons") == 15);
        homecoming(h, 2);
    }
}

TEST_CASE("The Stolen River: trick") {
    auto s = store("trick");
    Game g0 = atFerry(&s);
    g0.enterMap("sunken_shrine", "door"); step(g0, 1);
    D::enemies(g0).each([&](Enemy& e) { e.hp = 0; });
    step(g0, 1);
    use(g0, "seal_chest");
    CHECK(g0.character().count("dragon_seal") == 1);
    Game g = reload(g0, s);
    g.enterMap("stone_ferry", "from_scroll"); step(g, 1);
    use(g, "scribe_wen"); finish(g);
    use(g, "scribe_wen"); say(g, "I have the Dragon King's seal"); say(g, "Press the seal"); finish(g);
    CHECK(g.world().stage("stolen_river") == "summons_forged");
    Game h = reload(g, s);
    use(h, "catfish_npc"); say(h, "A summons"); say(h, "hurry"); finish(h);
    CHECK(h.world().rep("dragon") == -15);
    homecoming(h, 3);
}

TEST_CASE("the fisher's favor opens a third way to the dam") {
    Game g = atFerry();
    CHECK(g.world().flag("river.fisher.favor") == 0);
    killGroup(g, "landing_tigers");
    use(g, "fisher_gao"); say(g, "Row me across");
    CHECK(dist(g.player().pos, g.map().object("ferry_landing")->rect.centre()) < 20);
}

TEST_CASE("travel: the first trip meets an ambush and leaving returns to the same spot") {
    Game g(content(), nullptr, 3);
    g.newGame(); finish(g);
    use(g, "old_ape"); say(g, "I have a stick"); finish(g);
    D::place(g, g.map().object("to_scroll")->rect.centre());
    step(g, 2);
    REQUIRE(g.mode() == Mode::Scroll);
    Vec2 town = content().scroll.place("stone_ferry")->pos, where{};
    Input in;
    int fights = 0;
    for (int i = 0; i < 4000 && !(g.nearPlace() && g.nearPlace()->id == "stone_ferry"); i++) {
        where = g.marker();
        in.move = (town - g.marker()).norm();
        g.update(in);
        if (g.mode() == Mode::Exploring) {
            fights++;
            CHECK(g.map().kind == "encounter");
            CHECK(dist(where, g.marker()) < 2);
            Vec2 spot = g.marker();
            D::enemies(g).each([&](Enemy& e) { e.hp = 0; });
            D::place(g, {20, 260});
            Input left; left.move = {-1, 0};
            for (int k = 0; k < 60 && g.mode() == Mode::Exploring; k++) g.update(left);
            REQUIRE(g.mode() == Mode::Scroll);
            CHECK(dist(spot, g.marker()) < .01f);
        }
    }
    CHECK(fights >= 1);
    in = {}; in.interact = true;
    g.update(in);
    CHECK(g.map().id == "stone_ferry");
}

TEST_CASE("every place appears when the player walks over it, without any rumor") {
    for (auto& p : content().scroll.places) {
        CAPTURE(p.id);
        Game g(content(), nullptr, 5);
        g.newGame(); finish(g);                       // nobody has been spoken to
        if (!p.power.empty()) D::world(g).powers.insert(p.power);   // a place that needs a power is found by someone who has it
        g.enterMap("ambush_road", "start"); step(g, 1);
        D::place(g, {8, 16 * 16.f}); Input left; left.move = {-1, 0}; step(g, 60, left);
        REQUIRE(g.mode() == Mode::Scroll);
        D::world(g).flags.erase("place." + p.id);
        D::marker(g) = p.pos + Vec2{70, 0};
        CHECK_FALSE(g.placeKnown(p));
        Input walk; walk.move = {-1, 0};
        for (int i = 0; i < 400 && g.mode() == Mode::Scroll && g.marker().x > p.pos.x; i++) g.update(walk);
        REQUIRE(g.mode() == Mode::Scroll);
        CHECK(g.placeKnown(p));
        REQUIRE(g.nearPlace() == &p);
        Input in; in.interact = true;
        g.update(in);
        CHECK(g.map().id == p.map);
    }
}

TEST_CASE("standing anywhere on the town's picture finds Stone Ferry") {
    auto& town = *content().scroll.place("stone_ferry");
    for (Vec2 at : {Vec2{437, 138}, Vec2{485, 112}, Vec2{505, 135}, Vec2{522, 150}, Vec2{485, 152}}) {   // the corners and middle of the drawn houses
        CAPTURE(at.x); CAPTURE(at.y);
        CHECK(dist(at, town.pos) < town.revealRadius);
    }
}

TEST_CASE("the quest works for a player who never spoke to Old Ape, and never goes backwards") {
    Game g(content(), nullptr, 11);
    g.newGame(); finish(g);
    g.enterMap("stone_ferry", "from_scroll"); step(g, 1);
    use(g, "elder_qiao"); say(g, "get your river back"); finish(g);
    CHECK(g.world().stage("stolen_river") == "heard_elder");
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 1);
    use(g, "old_ape"); finish(g);
    CHECK(g.world().stage("stolen_river") == "heard_elder");
    g.apply(parseEffects(json::parse(R"([{"stage": ["stolen_river", "dry_falls"]}])")));
    CHECK(g.world().stage("stolen_river") == "heard_elder");
    g.enterMap("stone_ferry", "from_scroll"); step(g, 1);
    use(g, "catfish_npc"); say(g, "or I open you"); say(g, "Fight."); step(g, 2);
    killGroup(g, "catfish_boss");
    homecoming(g, 1);
}

TEST_CASE("a town shop follows the towns' trust and stops at level 3") {
    Game g = atFerry();
    D::character(g).pearls = 9999;
    use(g, "merchant_bixi"); say(g, "Show me");
    REQUIRE(g.mode() == Mode::Shop);
    auto& cloak = content().items.at("travel_cloak");
    D::world(g).reputation["towns"] = 100;
    CHECK(g.price(cloak) == 45);
    D::world(g).reputation["dragon"] = -100;
    CHECK(g.price(cloak) == 45);
    for (int i = 0; i < 3; i++) CHECK(g.upgrade("wooden_staff"));
    CHECK_FALSE(g.upgrade("wooden_staff"));
    CHECK(g.character().find("wooden_staff")->upgrade == 3);
}

TEST_CASE("dying returns the player to the last shrine with everything kept") {
    Game g = atFerry();
    D::enemies(g).each([](Enemy& e) { e.state = Enemy::Idle; });
    use(g, "town_shrine");
    Vec2 shrine = g.player().pos;
    D::character(g).pearls = 77;
    D::place(g, {46 * 16.f, 84 * 16.f});
    auto& p = D::player(g);
    p.hp = 0; p.state = Player::Dead; p.t = 0;
    step(g, 160);
    CHECK(g.player().hp == g.maxHealth());
    CHECK(dist(g.player().pos, shrine) < 20);
    CHECK(g.character().pearls == 77);
}

TEST_CASE("the player can rest at every incense burner, whatever stands nearby") {
    for (std::string id : {"town_shrine", "gate_shrine", "woods_shrine"}) {
        CAPTURE(id);
        Game g = atFerry();
        int i = npc(g, id);
        REQUIRE(i >= 0);
        D::place(g, g.objectPosition(i) + Vec2{0, 14});
        D::player(g).facing = {0, -1};
        step(g, 180);
        CHECK(!g.inCombat());
        D::player(g).hp = 10;
        Input in; in.interact = true;
        g.update(in);
        CHECK(g.player().hp == g.maxHealth());
    }
}

TEST_CASE("enemies stay down until the player rests") {
    Game g = atFerry();
    auto alive = [&] { int n = 0; g.enemies().each([&](const Enemy& e) { n += e.spawnId == "road_tiger_1" && e.state != Enemy::Dead; }); return n; };
    CHECK(alive() == 1);
    D::enemies(g).each([](Enemy& e) { if (e.spawnId == "road_tiger_1") e.hp = 0; });
    step(g, 1);
    g.enterMap("sunken_shrine", "door"); step(g, 1); g.enterMap("stone_ferry", "from_scroll"); step(g, 1);
    CHECK(alive() == 0);
    use(g, "town_shrine");
    CHECK(alive() == 1);
}

TEST_CASE("the growing staff crosses the gap to the islet") {
    Game g = atFerry();
    int i = npc(g, "islet_out");
    D::place(g, g.map().objects[i].rect.centre());
    step(g, 1);
    REQUIRE(g.interactTarget() == i);
    Input in; in.interact = true;
    step(g, 60, in);
    CHECK(g.player().pos.y > 14 * 16);
    D::world(g).powers.insert("growing_staff");
    step(g, 60, in);
    CHECK(dist(g.player().pos, g.map().objects[i].point) < 14);
    use(g, "islet_chest");
    CHECK(g.character().count("jade_pendant") == 1);
}

TEST_CASE("levels, stats and shop prices follow the design document") {
    CHECK(Game::essenceForLevel(1) == 100);
    CHECK(Game::essenceForLevel(5) == 1118);
    CHECK(Game::essenceForLevel(10) == 3162);
    CHECK(Game::shopPrice(100, 100) == 75);
    CHECK(Game::shopPrice(200, -50) == 225);
    Game g = atFerry();
    int level = g.character().level, points = g.character().points;
    g.apply(parseEffects(json::parse(R"([{"essence": 300}])")));
    CHECK(g.character().level > level);
    CHECK(g.character().points - points == g.character().level - level);
    float hp = g.maxHealth();
    CHECK(g.spendPoint("vitality"));
    CHECK(g.maxHealth() == hp + 15);
    D::character(g).pearls = 100;
    use(g, "merchant_bixi"); say(g, "Show me");
    REQUIRE(g.mode() == Mode::Shop);
    CHECK(g.buy("iron_staff"));
    CHECK(g.character().pearls == 10);
    CHECK_FALSE(g.buy("travel_cloak"));
    CHECK_FALSE(g.buy("scale_armor"));
    CHECK(g.equip("iron_staff"));
    CHECK(g.weaponMultiplier() == doctest::Approx(1.1f));
    g.closeTop();
    CHECK(g.mode() == Mode::Exploring);
}

TEST_CASE("saves: old versions upgrade, newer ones are refused, unknown content is skipped") {
    auto s = store("versions");
    Game g = atFerry(&s);
    json j = g.toSave();
    std::string err;

    json newer = j; newer["version"] = SaveStore::VERSION + 1;
    Game a(content(), &s);
    CHECK_FALSE(a.fromSave(newer, err));
    CHECK(err.find("newer") != std::string::npos);

    json odd = j;
    odd["player"]["items"].push_back({{"id", "laser_sword"}, {"count", 1}, {"upgrade", 0}});
    odd["flags"]["no.such.flag"] = 3;
    Game b(content(), &s);
    CHECK(b.fromSave(odd, err));
    CHECK(b.character().count("laser_sword") == 0);

    SaveStore::migrations()[SaveStore::VERSION] = [](json& x) { x["player"]["pearls"] = x["player"]["pearls"].get<int>() * 2; };
    json old = j; old["player"]["pearls"] = 21;
    CHECK(SaveStore::upgradeSave(old, SaveStore::VERSION + 1, err));
    CHECK(old["player"]["pearls"] == 42);
    CHECK(old["version"] == SaveStore::VERSION + 1);
    SaveStore::migrations().erase(SaveStore::VERSION);

    json two = j; two["version"] = 2;                                     // version 3 renamed the sky's upgrade material
    two["player"]["items"].push_back({{"id", "thunder_stone"}, {"count", 2}, {"upgrade", 0}});
    Game d(content(), &s);
    CHECK(d.fromSave(two, err));
    CHECK(d.character().count("star_silver") == 2);

    json three = j; three["version"] = 3; three.erase("paid");          // version 4 records first defeats
    Game f(content(), &s);
    CHECK(f.fromSave(three, err));
    CHECK(f.world().paid.empty());

    Game c(content(), &s);
    CHECK_FALSE(c.fromSave(json::parse("{\"version\": 1}"), err));
    CHECK_FALSE(c.fromSave(json::parse("[]"), err));
}

TEST_CASE("a damaged save falls back to the backup") {
    auto s = store("backup");
    REQUIRE(s.write("slot1", json{{"version", 1}, {"n", 1}}));
    REQUIRE(s.write("slot1", json{{"version", 1}, {"n", 2}}));
    std::ofstream(s.dir() + "/slot1.json") << "{ half a fi";
    json j; std::string err;
    CHECK(s.read("slot1", j, err));
    CHECK(j["n"] == 1);
}

TEST_CASE("one logic tick stays far below 4 ms on the largest map") {
    Game g = atFerry();
    D::place(g, {60 * 16.f, 46 * 16.f});
    D::enemies(g).each([](Enemy& e) { if (e.state != Enemy::Dead) e.state = Enemy::Chase; });
    auto t0 = std::chrono::steady_clock::now();
    double worst = 0;
    for (int i = 0; i < 1200; i++) {
        D::player(g).hp = 100;
        auto a = std::chrono::steady_clock::now();
        g.update({});
        worst = std::max(worst, std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - a).count());
    }
    double mean = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / 1200;
    MESSAGE("mean tick " << mean << " ms, worst " << worst << " ms");
    CHECK(mean < 1.0);
}

TEST_CASE("Chinese localization covers every key and exposes CJK codepoints for font loading") {
    auto& c = content();
    REQUIRE(c.locales.count("zh") == 1);
    CHECK(c.locales.at("zh").size() == c.strings.size());
    CHECK(c.text("ui.title_main", "en") == "Stone Monkey");
    CHECK(c.text("ui.title_main", "zh") == "石猴");
    CHECK(c.text("ui.lang_zh", "zh") == "简体中文");
    CHECK(c.text("nonexistent.key", "zh") == "nonexistent.key");
    auto cps = c.allCodepoints();
    CHECK(cps.size() > 1500);
    CHECK(std::binary_search(cps.begin(), cps.end(), 0x77F3));  // 石
    CHECK(std::binary_search(cps.begin(), cps.end(), 0x7334));  // 猴
    CHECK(std::binary_search(cps.begin(), cps.end(), 0x9F99));  // 龙
}

TEST_CASE("only an enemy's first defeat pays pearls, though resting brings it back") {
    Game g = atFerry();
    auto pearlsOnGround = [&] { int n = 0; g.pickups().each([&](const Pickup& k) { if (k.item.empty()) n += k.count; }); return n; };
    std::string id;
    D::enemies(g).each([&](Enemy& e) { if (id.empty() && !e.spawnId.empty() && e.def->pearlsMin > 0 && e.state != Enemy::Dead) id = e.spawnId; });
    REQUIRE_FALSE(id.empty());
    auto kill = [&] {
        bool found = false;
        D::enemies(g).each([&](Enemy& e) { if (e.spawnId == id && e.state != Enemy::Dead) { e.hp = 0; found = true; } });
        REQUIRE(found);
        int before = pearlsOnGround(); int essence = g.character().essence + g.character().level * 100000;
        step(g, 1);
        return std::pair{pearlsOnGround() - before, g.character().essence + g.character().level * 100000 - essence};
    };
    auto [first, essence1] = kill();
    CHECK(first > 0);
    CHECK(essence1 > 0);
    CHECK(D::world(g).paid.count("stone_ferry/" + id));
    use(g, "town_shrine");                                   // resting brings it back
    D::enemies(g).each([](Enemy& e) { if (e.state != Enemy::Dead) e.state = Enemy::Idle; });
    auto [second, essence2] = kill();
    CHECK(second == 0);
    CHECK(essence2 > 0);                                     // essence is still paid
    D::world(g).paid.clear();
    Game h = arena();                                        // encounters pay a quarter, rounded down
    auto* e = h.spawn("tiger", h.player().pos + Vec2{80, 0});
    REQUIRE(h.map().kind == "encounter");
    int most = e->def->pearlsMax; e->hp = 0; step(h, 1);
    int n = 0; h.pickups().each([&](const Pickup& k) { if (k.item.empty()) n += k.count; });
    CHECK(n <= most / 4);
}
