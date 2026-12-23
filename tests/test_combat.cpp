#include "helpers.h"

TEST_CASE("damage follows the formula in the design document") {
    CHECK(Game::damage(20, 1.2f, 10, 0) == doctest::Approx(36.f));    // 5% per point of strength (task 4 of docs/work_plan.md)
    CHECK(Game::damage(20, 1.2f, 10, 20) == doctest::Approx(30.f));
    CHECK(Game::damage(1, 1, 0, 10000) == doctest::Approx(1.f));
}

TEST_CASE("a light attack is 8 ticks of windup, 5 active and 14 of recovery") {
    Game g = arena();
    auto* e = g.spawn("shield_guard", g.player().pos + Vec2{0, 18});
    e->facing = {0, 1};   // its back is turned
    e->def = &content().enemies.at("tiger"); e->hp = 1000;
    float hp = e->hp;
    Input in; in.light = true; in.aim = {0, 1};
    g.update(in);
    CHECK(g.player().state == Player::Attack);
    CHECK(g.player().stamina == doctest::Approx(85));
    in.light = false;
    step(g, 7);
    CHECK(e->hp == hp);                     // still winding up
    step(g, 1);
    CHECK(e->hp < hp);
    float after = e->hp;
    step(g, 6);
    CHECK(e->hp == after);                  // one hit per swing
    int busy = 0;
    while (g.player().state == Player::Attack && busy < 100) { g.update({}); busy++; }
    CHECK(8 + 1 + 6 + busy == 8 + 5 + 14);
}

TEST_CASE("dodging is invincible for 15 ticks and costs 25 stamina") {
    Game g = arena();
    Input in; in.dodge = true; in.move = {1, 0};
    Vec2 from = g.player().pos;
    g.update(in);
    CHECK(g.player().stamina == doctest::Approx(75));
    int safe = 0;
    while (g.player().state == Player::Dodge) { safe += g.player().invincible(); g.update({}); }
    CHECK(safe == 15);
    CHECK(g.player().pos.x - from.x > 50);
}

TEST_CASE("a dodge passes through an attack that would hit") {
    for (bool dodge : {false, true}) {
        Game g = arena();
        auto* e = g.spawn("shield_guard", g.player().pos + Vec2{22, 0});
        auto& a = content().attacks.at("shield_shove");
        e->state = Enemy::Attack; e->attack = &a; e->t = 0; e->facing = {-1, 0};
        step(g, a.windup - 2);
        Input in; in.dodge = dodge; in.move = {-1, 0};
        step(g, 12, in);
        CHECK((g.player().hp < 100) == !dodge);
    }
}

TEST_CASE("a button pressed up to 9 ticks early still counts") {
    for (int early : {9, 10}) {
        Game g = arena();
        Input in; in.light = true;
        g.update(in);
        step(g, 26 - early);
        g.update(in);
        uint32_t first = g.player().swing;
        step(g, 14);
        CHECK((g.player().swing > first) == (early == 9));
    }
}

TEST_CASE("stamina refills 36 ticks after its last use, at 35 per second") {
    Game g = arena();
    Input in; in.light = true;
    g.update(in);
    step(g, 34);
    CHECK(g.player().stamina == doctest::Approx(85));
    step(g, 12);
    CHECK(g.player().stamina > 85);
    step(g, 60);
    CHECK(g.player().stamina == doctest::Approx(100));
}

TEST_CASE("without stamina nothing happens") {
    Game g = arena();
    D::player(g).stamina = 10;
    Input in; in.heavy = true;
    g.update(in);
    CHECK(g.player().state == Player::Free);
}

TEST_CASE("a full stagger meter stuns for 60 ticks") {
    Game g = arena();
    auto* e = g.spawn("eel_captain", g.player().pos + Vec2{16, 0});
    e->stagger = 65; e->facing = {-1, 0};
    Input in; in.light = true; in.aim = {1, 0};
    step(g, 10, in);
    REQUIRE(e->state == Enemy::Staggered);
    int n = 0;
    while (e->state == Enemy::Staggered && n < 200) { g.update({}); n++; }
    CHECK(n >= 58); CHECK(n <= 61);
}

TEST_CASE("shields stop frontal hits but not hits from behind") {
    for (bool behind : {false, true}) {
        CAPTURE(behind);
        Game g = arena();
        auto* e = g.spawn("shield_guard", g.player().pos + Vec2{20, 0});
        // Late in a windup it no longer turns, which is the moment to be behind it.
        e->state = Enemy::Attack; e->attack = &content().attacks.at("shield_shove"); e->t = behind ? 28 : 10;
        e->facing = {behind ? 1.f : -1.f, 0};
        if (!behind) e->state = Enemy::Circle, e->rest = 99;
        float hp = e->hp;
        Input in; in.light = true; in.aim = {1, 0};
        step(g, 10, in);
        CHECK(hp - e->hp > 0);
        CHECK((hp - e->hp > 8) == behind);
    }
}

TEST_CASE("eating a peach heals after 36 ticks") {
    Game g = arena();
    D::player(g).hp = 40;
    Input in; in.eat = true;
    step(g, 35, in);
    CHECK(g.player().hp == doctest::Approx(40));
    step(g, 2);
    CHECK(g.player().hp == doctest::Approx(90));
    CHECK(g.character().count("peach") == 2);
}

TEST_CASE("nothing passes through walls, even at top speed") {
    Game g(content());
    g.newGame(); D::dialogue(g);
    g.enterMap("sunken_shrine", "door");
    D::enemies(g).clear();
    Rng r{7};
    for (int i = 0; i < 20000; i++) {
        Input in; in.move = directionVector(r.range(0, 7)); in.sprint = r.chance(.5f); in.dodge = r.chance(.1f);
        in.move = in.move + Vec2{0, -.4f};
        D::player(g).stamina = 100;
        if (g.map().id != "sunken_shrine") { g.enterMap("sunken_shrine", "door"); D::enemies(g).clear(); }
        for (int k = 0; k < 10; k++) { g.update(in); in.clearPresses(); D::dialogue(g); }
        Vec2 p = g.player().pos;
        REQUIRE(g.cell((int)(p.x / 16), (int)((p.y - 1) / 16)) == Cell::Open);
    }
}

TEST_CASE("only two minions attack at once") {
    Game g = arena(3);
    for (int i = 0; i < 7; i++) g.spawn("tiger", g.player().pos + directionVector(i) * 70);
    int most = 0;
    for (int i = 0; i < 1500; i++) {
        D::player(g).hp = 100;
        g.update({});
        int n = 0;
        g.enemies().each([&](const Enemy& e) { n += e.state == Enemy::Attack; });
        most = std::max(most, n);
    }
    CHECK(most == 2);
}

TEST_CASE("no attack is used three times in a row") {
    Game g = arena(5);
    g.spawn("eel_captain", g.player().pos + Vec2{40, 0});
    std::vector<std::string> used;
    for (int i = 0; i < 20000; i++) {
        D::player(g).hp = 100;
        g.update({});
        for (auto& e : g.takeEvents()) if (e.type == "enemy_windup") used.push_back(e.id);
    }
    REQUIRE(used.size() > 30);
    for (size_t i = 2; i < used.size(); i++) CHECK_FALSE((used[i] == used[i - 1] && used[i] == used[i - 2]));
}

TEST_CASE("the same seed and inputs replay the same fight") {
    auto run = [](uint64_t seed) {
        Game g = arena(seed);
        for (int i = 0; i < 4; i++) g.spawn(i % 2 ? "tiger" : "river_archer", g.player().pos + directionVector(i * 2) * 90);
        Rng r{99};
        uint64_t h = 0;
        for (int i = 0; i < 3000; i++) {
            Input in; in.move = directionVector((i / 20) % 8); in.light = r.chance(.05f); in.dodge = r.chance(.02f); in.heavy = r.chance(.01f);
            g.update(in);
            h = h * 31 + g.hash();
        }
        return h;
    };
    CHECK(run(42) == run(42));
    CHECK(run(42) != run(43));
}

TEST_CASE("enemies take about as many hits as the design asks for") {
    auto hits = [](const char* id) { return (int)std::ceil(content().enemies.at(id).hp / Game::damage(10, 1, 0, content().enemies.at(id).defense)); };
    CHECK(hits("tiger") <= 2);
    CHECK(hits("river_archer") <= 2);
    CHECK(hits("shield_guard") <= 4);
    CHECK(hits("eel_captain") == 10);
    CHECK(hits("catfish_demon") >= 25);
}

// setup: a region's arrival setup or a boss's setup from tests/setups.json
static bool fight(const char* foe, uint64_t seed, int mistakes, const nlohmann::json& setup, float* left = nullptr, int* ticks = nullptr, const char* difficulty = "normal") {
    Game g = arena(seed);
    g.setDifficulty(difficulty);
    equip(g, setup);
    g.spawn(foe, g.player().pos + Vec2{60, 0});
    Bot b{mistakes};
    for (int i = 0; i < 60 * 240; i++) {
        g.update(b.think(g));
        if (g.player().state == Player::Dead) return false;
        if (!b.target(g)) { if (left) *left = g.player().hp; if (ticks) *ticks = i; return true; }
    }
    return false;
}

TEST_CASE("every fight can be won by dodging, and none by ignoring attacks") {
    std::pair<std::string, const nlohmann::json*> foes[] = {
        {"tiger", &arrival("river")}, {"river_archer", &arrival("river")}, {"shield_guard", &arrival("river")}, {"eel_captain", &arrival("river")},
        {"catfish_demon", &bossSetup("catfish_demon", "half")}, {"catfish_deceived", &bossSetup("catfish_deceived", "half")},
        {"crab_soldier", &arrival("upper_sea")}, {"reef_eel", &arrival("upper_sea")}, {"drowned_sailor", &arrival("upper_sea")},
        {"reef_raider", &arrival("upper_sea")}, {"raider_harpooner", &arrival("upper_sea")}};
    for (auto& [foe, setup] : foes) {
        CAPTURE(foe);
        int won = 0, ticks = 0, total = 0;
        for (uint64_t s = 1; s <= 10; s++) if (fight(foe.c_str(), s, 0, *setup, nullptr, &ticks)) { won++; total += ticks; }
        MESSAGE(foe << ", level " << (*setup)["level"] << ": careful play wins " << won << "/10, about " << (won ? total / won / 60 : 0) << " s");
        CHECK(won >= 8);
    }
    int won = 0;
    for (uint64_t s = 1; s <= 10; s++) won += fight("catfish_demon", s, 1, bossSetup("catfish_demon", "half"));
    MESSAGE("never dodging beats the boss " << won << "/10");
    CHECK(won <= 2);
    for (std::string foe : {"crab_collector", "raider_chief", "honor_guard", "ghost_admiral"}) {
        CAPTURE(foe);
        auto& setup = foe == "ghost_admiral" ? bossSetup(foe, "half") : arrival("upper_sea");
        int careful = 0, careless = 0, ticks = 0, total = 0;
        for (uint64_t s = 1; s <= 10; s++) { if (fight(foe.c_str(), s, 0, setup, nullptr, &ticks)) { careful++; total += ticks; } careless += fight(foe.c_str(), s, 1, setup); }
        MESSAGE(foe << ": careful play wins " << careful << "/10, about " << (careful ? total / careful / 60 : 0) << " s; never dodging wins " << careless << "/10");
        CHECK(careful >= 8);
        if (foe == "ghost_admiral") CHECK(careless <= 2);
    }
}

TEST_CASE("difficulty changes the damage taken and the outcome, but every level can be won") {
    auto lost = [](const char* difficulty) {
        Game g = arena();
        g.setDifficulty(difficulty);
        g.spawn("tiger", g.player().pos + Vec2{40, 0});
        for (int i = 0; i < 600 && g.player().hp == g.maxHealth(); i++) g.update({});
        return g.maxHealth() - g.player().hp;
    };
    CHECK(lost("normal") > 0);
    CHECK(lost("easy") == doctest::Approx(lost("normal") * .5f));
    CHECK(lost("hard") == doctest::Approx(lost("normal") * 1.5f));
    CHECK(lost("no such level") == lost("normal"));
    for (const char* difficulty : {"easy", "normal", "hard"}) {
        int won = 0, sloppy = 0;
        for (uint64_t s = 1; s <= 10; s++) { won += fight("catfish_demon", s, 0, bossSetup("catfish_demon", "half"), nullptr, nullptr, difficulty); sloppy += fight("catfish_demon", s, 3, bossSetup("catfish_demon", "half"), nullptr, nullptr, difficulty); }
        MESSAGE(std::string(difficulty) << ": careful play beats the boss " << won << "/10, missing every third dodge " << sloppy << "/10");
        CHECK(won >= 8);
    }
}

TEST_CASE("a level 5 player beats the elite in clearly fewer hits than at level 1") {
    auto hits = [](int strength, const char* weapon) {
        Game g = arena();
        auto& c = D::character(g);
        c.strength = strength; c.items.push_back({weapon, 1, 0}); c.weapon = weapon;
        return (int)std::ceil(content().enemies.at("eel_captain").hp / Game::damage(10, g.weaponMultiplier(), c.strength, 0));
    };
    CHECK(hits(0, "wooden_staff") == 10);
    CHECK(hits(4, "iron_staff") <= 8);
    // One boss per act, with the boss's Half setup and the same setup five levels higher: the higher player must win in at
    // least 20% less time or take at least 20% less damage, as a share of their health. The player misses every second
    // dodge, so the damage taken is large enough to compare (a careful player takes almost none from some bosses).
    for (std::string boss : {"catfish_demon", "ghost_admiral", "thunder_general", "bull_demon_king"}) {
        CAPTURE(boss);
        float time[2], taken[2];
        for (int k = 0; k < 2; k++) {
            nlohmann::json s = bossSetup(boss, "half");
            int level = (int)s["level"] + 5 * k; s["level"] = level; s["vitality"] = (level - 1) / 2; s["strength"] = level / 2;
            int won = 0; long ticks = 0; float share = 0;
            for (uint64_t seed = 1; seed <= 10; seed++) {
                Game g = arena(seed); equip(g, s); g.spawn(boss, g.player().pos + Vec2{60, 0});
                Bot b{3}; float hit = 0; int t = 0;
                for (; t < 60 * 300 && g.player().state != Player::Dead && b.target(g); t++) {
                    g.update(b.think(g));
                    for (auto& e : g.takeEvents()) if (e.type == "player_hit") hit += e.value;
                }
                if (g.player().state != Player::Dead && !b.target(g)) { won++; ticks += t; share += hit / g.maxHealth(); }
            }
            REQUIRE(won > 0);
            time[k] = ticks / (float)won; taken[k] = share / won;
            MESSAGE(boss << ", level " << level << ": wins " << won << "/10 in " << (int)(time[k] / 60) << " s, taking " << (int)(taken[k] * 100) << "% of max health");
        }
        CHECK((time[1] <= time[0] * .8f || taken[1] <= taken[0] * .8f));
    }
}

TEST_CASE("rolling from one direction key to the opposite one never stops the player") {
    KeyPair k;
    CHECK(k.update(true, false) == -1);
    CHECK(k.update(true, true) == 1);     // the new key wins while both are down
    CHECK(k.update(true, true) == 1);
    CHECK(k.update(false, true) == 1);
    CHECK(k.update(true, true) == -1);
    CHECK(k.update(false, true) == 1);    // letting go of the newer key goes back to the older
    CHECK(k.update(false, false) == 0);
}

TEST_CASE("holding sprint without stamina walks steadily instead of stuttering") {
    Game g = arena();
    int changes = 0; bool was = true;
    for (int i = 0; i < 1500; i++) {
        Input in; in.move = {(i / 60) % 2 ? -1.f : 1.f, 0}; in.sprint = true;
        g.update(in);
        CHECK(g.player().moving);
        changes += g.player().sprinting != was; was = g.player().sprinting;
    }
    CHECK(changes <= 14);
}

TEST_CASE("walking straight slips round a corner but not through a wall") {
    Game g = arena();
    int slipped = 0;
    for (int y = 2; y < g.map().height - 2; y++) for (int x = 3; x < g.map().width - 3; x++) {
        auto open = [&](int a, int b) { return g.cell(a, b) == Cell::Open; };
        if (open(x, y) || !open(x - 1, y) || !open(x - 1, y + 1) || !open(x, y + 1) || !open(x + 1, y + 1)) continue;
        Input in; in.move = {1, 0};
        D::enemies(g).clear();
        D::place(g, {x * 16 - 8.f, (y + 1) * 16 + 2.f});    // four pixels too high to pass below the obstacle
        step(g, 30, in); slipped += g.player().pos.x > x * 16 + 8;
    }
    CHECK(slipped > 5);
    g.enterMap("upper_sea", "tide_stairs"); D::enemies(g).clear();
    Input in; in.move = {1, 0};
    for (float y = 26; y < 30; y += .25f) { D::place(g, {87 * 16 - 8.f, y * 16}); D::enemies(g).clear(); step(g, 90, in); CHECK(g.player().pos.x < 88 * 16); }   // the reef beside the toll gate
}

TEST_CASE("the perfect bot loses less health than the careful one") {
    for (std::string foe : {"catfish_demon", "tiger"}) {
        CAPTURE(foe);
        float careful = 0, perfect = 0; int wonCareful = 0, wonPerfect = 0;
        for (uint64_t s = 1; s <= 10; s++) {
            float left = 0;
            if (fight(foe.c_str(), s, 0, bossSetup("catfish_demon", "none"), &left)) { wonCareful++; careful += left; }
            if (fight(foe.c_str(), s, -1, bossSetup("catfish_demon", "none"), &left)) { wonPerfect++; perfect += left; }
        }
        MESSAGE(foe << ": careful wins " << wonCareful << "/10 with " << (int)careful / 10 << " health left on average, perfect " << wonPerfect << "/10 with " << (int)perfect / 10);
        CHECK(wonPerfect >= wonCareful);
        CHECK(perfect >= careful - 1);   // within rounding
    }
}
