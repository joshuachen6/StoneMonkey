// The Deep Sea: The Trench, Dragon Palace city, The Treasury, three rulers, deserter, and legendary weapons.
#include "story.h"

static Vec2 tile(float x, float y) { return {x * 16 + 8, y * 16 + 14}; }
static void go(Game& g, float x, float y) {
    D::enemies(g).each([](Enemy& e) { if (e.awake()) e.state = Enemy::Return; });
    D::place(g, tile(x, y)); step(g, 1);
}
static Game inDeep(int taxOutcome = 2, int riverOutcome = 1, SaveStore* s = nullptr, uint64_t seed = 17) {
    Game g(content(), s, seed);
    g.newGame(); finish(g);
    auto& w = D::world(g);
    w.stages["stolen_river"] = "complete"; w.flags["river.catfish.outcome"] = riverOutcome;
    w.powers.insert("growing_staff"); w.flags["sea.entered"] = 1;
    w.flags["sea.tax.outcome"] = taxOutcome; w.flags["sea.fleet.outcome"] = 2; w.flags["sea.pillar.fleet"] = 1;
    if (riverOutcome == 3) w.reputation["dragon"] = -15;
    if (taxOutcome == 1) w.reputation["dragon"] -= 15;
    if (taxOutcome == 2) w.reputation["dragon"] += 10;
    g.enterMap("deep_sea", "from_upper_sea"); step(g, 2);
    REQUIRE(g.map().id == "deep_sea");
    return g;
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
static void turnTrenchPillars(Game& g) {
    go(g, 41, 68); use(g, "pillar_trench_north"); say(g, "Set the growing staff"); finish(g);
    go(g, 24, 76); use(g, "pillar_trench_south"); say(g, "Set the growing staff"); finish(g);
    CHECK(g.world().flag("sea.pillar.trench_n") == 1);
    CHECK(g.world().flag("sea.pillar.trench_s") == 1);
    CHECK(g.world().stage("sea_throne") == "pillars_turned");
}

TEST_CASE("violent Trench currents block until pillars turn, then reverse, and stop when sea is steadied") {
    Game g = inDeep();
    CHECK(g.world().stage("sea_throne") == "enter_deep");
    CHECK_FALSE(run(g, tile(44, 62), {1, 0}, false, 18 * 16));
    CHECK_FALSE(run(g, tile(44, 62), {1, 0}, true, 18 * 16));
    CHECK_FALSE(run(g, tile(31, 77), {0, 1}, false, 21 * 16));
    CHECK_FALSE(run(g, tile(31, 77), {0, 1}, true, 21 * 16));
    g.enterMap("deep_sea", "from_upper_sea"); step(g, 1);
    turnTrenchPillars(g);
    CHECK(run(g, tile(44, 62), {1, 0}, false, 18 * 16));
    CHECK(run(g, tile(31, 77), {0, 1}, false, 21 * 16));
    D::world(g).flags["sea.steadied"] = 1; D::refresh(g); step(g, 1);
    CHECK(g.currentAt(tile(50, 62)).len() == 0);
    CHECK(g.currentAt(tile(31, 88)).len() == 0);
}

TEST_CASE("Dragon King asks for the small pillar (refusing keeps it) and remembers the forged summons") {
    for (int way : {0, 1, 2}) {
        CAPTURE(way);
        Game g = inDeep(2, 3);
        int repBefore = g.world().rep("dragon");
        if (way == 1) D::character(g).spirit = 5;
        g.enterMap("palace_throne", "from_court"); step(g, 1);
        use(g, "dragon_king");
        say(g, "cannot calm a sea");
        say(g, "royal summons");
        if (way == 0) say(g, "Yes. I used your seal");
        else if (way == 1) say(g, "river scribe forged");
        else say(g, "Say nothing");
        finish(g);
        CHECK(g.world().powers.count("growing_staff") == 1);
        CHECK(g.world().flag("sea.seal.answered") == 1);
        CHECK(g.world().rep("dragon") == repBefore + (way == 0 ? 5 : way == 1 ? 0 : -5));
    }
}

TEST_CASE("Pearl Tax outcome carries into Dragon Palace: gate barred, Xie in court, or Xie in market") {
    {   // Fight outcome: outer gate starts barred and can be fought through
        Game g = inDeep(1);
        CHECK(g.objectActive(npc(g, "palace_gate")));
        go(g, 69, 61); use(g, "pgate_npc_1"); say(g, "clear the gate"); step(g, 2);
        killGroup(g, "gate_guards");
        CHECK_FALSE(g.objectActive(npc(g, "palace_gate")));
    }
    {   // Talk outcome: gate open, Xie stands in Royal Court and gifts cold iron
        Game g = inDeep(2);
        CHECK_FALSE(g.objectActive(npc(g, "palace_gate")));
        go(g, 84, 26); use(g, "court_xie"); finish(g);
        CHECK(g.character().count("cold_iron") == 1);
    }
    {   // Trick outcome: disgraced Xie waits in the Night Market and can be paid off or fought
        Game g = inDeep(3);
        CHECK(g.objectActive(npc(g, "disgraced_xie")));
        D::character(g).pearls = 120;
        go(g, 98, 106); use(g, "disgraced_xie"); say(g, "hundred pearls"); finish(g);
        CHECK(g.character().pearls == 20);
        CHECK_FALSE(g.objectActive(npc(g, "disgraced_xie")));
    }
}

TEST_CASE("The Weight of the Sea can be finished with each of the 3 rulers, and calms the Upper Sea and cave") {
    for (int ruler : {1, 2, 3}) {
        CAPTURE(ruler);
        auto s = store(ruler == 1 ? "ruler_king" : ruler == 2 ? "ruler_heir" : "ruler_gen");
        Game g = inDeep(1, 1, &s);   // fight tax outcome so we exercise combat against General Yin / royal guards too
        turnTrenchPillars(g);
        go(g, 98, 18); use(g, "heart_pillar");
        if (ruler == 1) {
            say(g, "Dragon King Ao Guang");
            say(g, "face General Yin"); step(g, 2);
            killGroup(g, "general_duel");
        } else if (ruler == 2) {
            say(g, "Prince Ao Mo");
            say(g, "face General Yin"); step(g, 2);
            killGroup(g, "general_duel");
        } else {
            say(g, "General Yin");
            say(g, "fight the Royal Guards"); step(g, 2);
            killGroup(g, "royal_guards");
        }
        CHECK(g.world().flag("sea.steadied") == 1);
        CHECK(g.world().flag("sea.ruler") == ruler);
        CHECK(g.world().stage("sea_throne") == "settled");
        CHECK(g.character().count("cold_iron") == 1);

        Game h = reload(g, s);
        h.enterMap("palace_throne", "from_court"); step(h, 1);
        std::string winner = ruler == 1 ? "dragon_king" : ruler == 2 ? "dragon_heir_throne" : "sea_general_throne";
        use(h, winner); finish(h);
        CHECK(h.world().stage("sea_throne") == "complete");

        // Cross-world effects: Upper Sea stream_lesson stops; Water Curtain Cave pool drops and Mo reacts
        h.enterMap("upper_sea", "tide_stairs"); step(h, 1);
        CHECK(h.currentAt(tile(25, 21)).len() == 0);
        h.enterMap("water_curtain_cave", "from_sea"); step(h, 1);
        for (auto& l : h.map().layers) if (l.name == "flood") CHECK_FALSE(h.layerShown(l));
        use(h, "grandmother_mo");
        std::string line = content().text(h.dialogueNode()->text);
        if (ruler == 1) CHECK(line.find("Ao Guang") != std::string::npos);
        if (ruler == 2) CHECK(line.find("young dragon") != std::string::npos);
        if (ruler == 3) CHECK(line.find("iron general") != std::string::npos);
        finish(h);
    }
}

TEST_CASE("The Weight of the Sea: backing King or Prince peacefully when Xie exposed Yin") {
    for (int ruler : {1, 2}) {
        CAPTURE(ruler);
        Game g = inDeep(2);
        turnTrenchPillars(g);
        go(g, 98, 18); use(g, "heart_pillar");
        say(g, ruler == 1 ? "Dragon King Ao Guang" : "Prince Ao Mo");
        say(g, "read your tax ledger");
        finish(g);
        CHECK(g.world().flag("sea.steadied") == 1);
        CHECK(g.world().flag("sea.ruler") == ruler);
        CHECK(g.world().flag("sea.general.gone") == 1);
    }
}

TEST_CASE("Out of Shell: all 3 solutions for the deserting crab soldier") {
    {   // 1: Help escape via forged pass
        Game g = inDeep();
        go(g, 80, 77); use(g, "crab_deserter"); finish(g);
        CHECK(g.world().stage("crab_deserter") == "hiding");
        go(g, 77, 52); use(g, "barracks_chest");
        CHECK(g.character().count("forged_pass") == 1);
        go(g, 80, 77); use(g, "crab_deserter"); say(g, "forged muster pass"); finish(g);
        CHECK(g.world().flag("sea.deserter.outcome") == 1);
        CHECK(g.world().stage("crab_deserter") == "complete");
        CHECK(g.character().count("crab_charm") == 1);
        CHECK(g.world().flag("sea.treasury.sluice_known") == 1);
        CHECK_FALSE(g.objectActive(npc(g, "crab_deserter")));
    }
    {   // 2: Turn Bao in to Sergeant Qiao
        Game g = inDeep(); int rep = g.world().rep("dragon");
        go(g, 80, 77); use(g, "crab_deserter"); finish(g);
        go(g, 85, 59); use(g, "barracks_sergeant"); say(g, "hiding behind"); finish(g);
        CHECK(g.world().flag("sea.deserter.outcome") == 2);
        CHECK(g.world().stage("crab_deserter") == "complete");
        CHECK(g.world().rep("dragon") == rep + 15);
    }
    {   // 3: Persuade Sergeant Qiao to pardon Bao
        Game g = inDeep(2);
        go(g, 80, 77); use(g, "crab_deserter"); finish(g);
        go(g, 85, 59); use(g, "barracks_sergeant"); say(g, "tax racket is finished"); finish(g);
        CHECK(g.world().flag("sea.deserter.outcome") == 3);
        CHECK(g.world().stage("crab_deserter") == "complete");
        CHECK(g.character().count("crab_charm") == 1);
    }
}

TEST_CASE("The Vault of Arms: legendary weapons by Trust, Trial, and Theft") {
    {   // Trust: clear Trench ruins for Lin + dragon >= 40 -> Royal Vault Writ -> claim Tide-Splitter Halberd
        Game g = inDeep(2);
        D::world(g).reputation["dragon"] = 30;
        go(g, 30, 48); killGroup(g, "trench_ruins");
        CHECK(g.world().flag("sea.trench.ruins_cleared") == 1);
        go(g, 47, 52); use(g, "trench_captain"); finish(g);
        CHECK(g.world().flag("sea.palace.favor") == 1);
        CHECK(g.world().rep("dragon") == 45);
        g.enterMap("treasury", "from_palace"); step(g, 1);
        use(g, "treasury_keeper"); say(g, "Royal Vault Writ"); finish(g);
        CHECK(g.character().count("vault_writ") == 1);
        CHECK(g.world().flag("sea.treasury.method") == 1);
        go(g, 15, 20); use(g, "rack_halberd"); say(g, "Claim the weapon"); finish(g);
        CHECK(g.character().count("tide_halberd") == 1);
        CHECK(g.world().stage("dragon_armory") == "complete");
    }
    {   // Trial: challenge and defeat Vault Warden, currents reverse in phase 2, claim Jade Dragon Staff
        Game g = inDeep(2);
        g.enterMap("treasury", "from_palace"); step(g, 1);
        go(g, 20, 14); use(g, "warden_npc"); say(g, "Trial of Arms"); step(g, 2);
        REQUIRE(g.boss());
        size_t north = (size_t)npc(g, "vault_current_north");
        CHECK(g.flow(north).len() == 0);
        D::enemies(g).each([](Enemy& e) { if (e.def->boss()) e.hp = e.def->hp * .45f; });
        int turned = 0; float first = 0;
        for (int i = 0; i < 60 * 60 && !turned; i++) {
            D::player(g).hp = g.maxHealth();
            g.update({});
            if (!first) first = g.flow(north).x;
            for (auto& ev : g.takeEvents()) turned += ev.type == "tide_turned";
        }
        CHECK(first == doctest::Approx(1.2f));
        REQUIRE(turned);
        CHECK(g.flow(north).x == doctest::Approx(-1.2f));
        killGroup(g, "vault_warden");
        CHECK(g.world().flag("sea.treasury.trial_won") == 1);
        CHECK(g.world().flag("sea.treasury.method") == 2);
        go(g, 20, 20); use(g, "rack_staff"); say(g, "Claim the weapon"); finish(g);
        CHECK(g.character().count("jade_dragon_staff") == 1);
        CHECK(g.world().stage("dragon_armory") == "complete");
    }
    {   // Theft: pry Abyssal Iron Cudgel immediately -> dragon -60 -> palace hostile, forge closes, gate bars
        Game g = inDeep(1);
        g.enterMap("treasury", "from_drain"); step(g, 1);
        int rep = g.world().rep("dragon");
        go(g, 25, 20); use(g, "rack_cudgel"); say(g, "Pry the seal"); finish(g);
        CHECK(g.character().count("abyssal_cudgel") == 1);
        CHECK(g.world().flag("sea.treasury.stolen") == 1);
        CHECK(g.world().flag("sea.treasury.method") == 3);
        CHECK(g.world().rep("dragon") == std::max(-100, rep - 60));
        CHECK(g.world().stage("dragon_armory") == "complete");
        // Returning to Dragon Palace: Palace Forge closes and Outer Gate bars!
        g.enterMap("deep_sea", "from_treasury_drain"); step(g, 2);
        CHECK(g.objectActive(npc(g, "palace_gate")));
        go(g, 106, 97); use(g, "palace_smith"); say(g, "Open the forge");
        CHECK(g.shop() == nullptr);   // refused because dragon <= -50
    }
}

TEST_CASE("Palace Forge upgrades to +5, and levels 4 and 5 require cold iron rather than pearls") {
    Game g = inDeep(2);
    D::character(g).pearls = 5000;
    go(g, 106, 97); use(g, "palace_smith"); say(g, "Open the forge");
    REQUIRE(g.shop());
    for (int i = 0; i < 3; i++) CHECK(g.upgrade("wooden_staff"));
    CHECK(g.character().find("wooden_staff")->upgrade == 3);
    CHECK(g.upgradeNeedsOre("wooden_staff"));
    CHECK_FALSE(g.upgrade("wooden_staff"));   // pearls cannot buy +4!
    D::character(g).items.push_back({"cold_iron", 2, 0});
    CHECK(g.upgrade("wooden_staff"));
    CHECK(g.upgrade("wooden_staff"));
    CHECK(g.character().find("wooden_staff")->upgrade == 5);
    CHECK(g.character().count("cold_iron") == 0);
}

TEST_CASE("Vault Warden's unique attacks: inward-safe ring, 4-way cross, retargeting drops, and 8-way jade nova") {
    auto forceAttack = [](Game& g, Enemy& e, const char* id, Vec2 facing) {
        e.state = Enemy::Attack; e.attack = &content().attacks.at(id); e.t = 0; e.hitsDone = 0;
        e.facing = facing; e.aimPoint = g.player().pos;
    };
    {   // Seismic ring: SAFE inside inner_reach (20 px), HITS in ring band (75 px), SAFE outside (140 px)
        Game g = arena();
        auto* w = g.spawn("vault_warden", {24 * 16.f, 16 * 16.f});
        for (auto [offset, expectHit] : {std::pair{20.f, false}, {75.f, true}, {140.f, false}}) {
            CAPTURE(offset);
            D::player(g).hp = 100; D::player(g).state = Player::Free; D::player(g).mercy = 0;
            D::place(g, w->pos + Vec2{offset, 0});
            forceAttack(g, *w, "warden_jade_ring", {1, 0});
            step(g, w->attack->windup + w->attack->active + 2);
            CHECK((D::player(g).hp < 100) == expectHit);
        }
    }
    {   // Cruciform tide: HITS along all 4 perpendicular axes, SAFE in 45-degree quadrant
        Game g = arena();
        auto* w = g.spawn("vault_warden", {24 * 16.f, 16 * 16.f});
        for (auto [dir, expectHit] : {std::pair{Vec2{1, 0}, true}, {Vec2{0, 1}, true}, {Vec2{-1, 0}, true}, {Vec2{0, -1}, true}, {Vec2{1, 1}.norm(), false}}) {
            D::player(g).hp = 100; D::player(g).state = Player::Free; D::player(g).mercy = 0;
            D::place(g, w->pos + dir * 90.f);
            forceAttack(g, *w, "warden_tide_cross", {1, 0});
            step(g, w->attack->windup + w->attack->active + 2);
            CHECK((D::player(g).hp < 100) == expectHit);
        }
    }
    {   // Falling armory: retargets aimPoint onto the player's new location between strikes
        Game g = arena();
        auto* w = g.spawn("vault_warden", {24 * 16.f, 16 * 16.f});
        Vec2 p1 = w->pos + Vec2{80, 0}, p2 = w->pos + Vec2{-80, 30};
        D::place(g, p1);
        forceAttack(g, *w, "warden_falling_arms", {1, 0});
        step(g, w->attack->windup + w->attack->active);   // first drop lands at p1
        D::place(g, p2);
        step(g, 2);                                       // gap starts -> retargets to p2!
        CHECK(dist(w->aimPoint, p2) < 12.f);
    }
    {   // Jade shrapnel nova: fires 8 projectiles radially
        Game g = arena();
        auto* w = g.spawn("vault_warden", {24 * 16.f, 16 * 16.f});
        D::place(g, w->pos + Vec2{160, 0});
        forceAttack(g, *w, "warden_jade_nova", {1, 0});
        step(g, w->attack->windup + 2);
        CHECK(g.projectiles().count() == 8);
    }
}

TEST_CASE("the Vault Warden can be defeated by careful play with late-sea gear, and punishes ignoring attacks") {
    auto sim = [](int mistakes, int n) {
        int won = 0, died = 0, timeout = 0;
        for (int i = 0; i < n; i++) {
            Game g = inDeep(2, 1, nullptr, 17 + i * 31);
            auto& c = D::character(g);
            c.level = 9; c.vitality = 4; c.strength = 4;
            c.items.push_back({"reef_staff", 1, 2}); c.weapon = "reef_staff";
            c.items.push_back({"admirals_coat", 1, 1}); c.armor = "admirals_coat";
            g.enterMap("treasury", "from_palace"); step(g, 1 + i * 7);
            go(g, 20, 14); use(g, "warden_npc"); say(g, "Trial of Arms"); step(g, 2 + i * 11);
            D::player(g).hp = g.maxHealth();
            Bot b{mistakes};
            bool done = false;
            for (int t = 0; t < 60 * 300; t++) {
                g.update(b.think(g));
                if (g.player().state == Player::Dead) { died++; done = true; break; }
                if (g.world().flag("sea.treasury.trial_won")) { won++; done = true; break; }
            }
            if (!done) timeout++;
        }
        MESSAGE("mistakes=" << mistakes << " won=" << won << " died=" << died << " timeout=" << timeout);
        return won;
    };
    int careful = sim(0, 10), careless = sim(1, 10);
    CHECK(careful >= 8);
    CHECK(careless <= 2);
}

TEST_CASE("legendary weapons and sea armors apply their distinct passive perks") {
    Game g = arena();
    D::character(g).items.push_back({"jade_dragon_staff", 1, 0});
    D::character(g).items.push_back({"abyssal_cudgel", 1, 0});
    D::character(g).items.push_back({"dragon_armor", 1, 0});
    CHECK(g.equip("jade_dragon_staff"));
    CHECK(g.maxSpirit() == doctest::Approx(85));
    CHECK(g.equip("abyssal_cudgel"));
    CHECK(g.defense() == doctest::Approx(12));
    CHECK(g.maxHealth() == doctest::Approx(125));
    CHECK(g.equip("dragon_armor"));
    CHECK(g.defense() == doctest::Approx(66));
    CHECK(g.maxHealth() == doctest::Approx(150));
}

TEST_CASE("new Trench, Palace, and Treasury landmarks and NPCs work") {
    Game g = inDeep(2, 3);
    // Sunken sword yields cold iron once with Strength 4
    D::character(g).strength = 4;
    go(g, 21, 63); use(g, "sunken_sword"); say(g, "Wrench the cold iron"); finish(g);
    CHECK(g.character().count("cold_iron") == 1);
    // Palace notice board mentions forged summons when river outcome was trick
    go(g, 89, 59); use(g, "palace_notice");
    CHECK(g.dialogueNode()->id == "summons");
    finish(g);
    // Treasury pillar socket commemorates Wukong's staff
    g.enterMap("treasury", "from_palace"); step(g, 1);
    go(g, 10, 20); use(g, "pillar_socket");
    CHECK(content().text(g.dialogueNode()->text).find("Pillar of the Eastern Sea") != std::string::npos);
    finish(g);
    // Grand Vault Stairs start blocked by vault_gate and can be fought through or opened with Palace Favor
    {
        Game g = inDeep(2);
        CHECK(g.objectActive(npc(g, "vault_gate")));
        go(g, 88, 79); use(g, "vstairs_npc_1"); say(g, "Fight through"); step(g, 2);
        killGroup(g, "vault_stairs_guards");
        CHECK_FALSE(g.objectActive(npc(g, "vault_gate")));
        CHECK(g.world().flag("sea.vault_front.open") == 1);
    }
    // All four new Dragon Palace interiors and their court inhabitants work
    g.enterMap("palace_throne", "from_court"); step(g, 1);
    use(g, "court_chancellor"); say(g, "where the court stands"); finish(g);
    use(g, "imperial_edict"); finish(g);
    g.enterMap("jade_inn", "from_city"); step(g, 1);
    use(g, "innkeeper_su"); say(g, "Palace Court"); finish(g);
    use(g, "coral_bard"); say(g, "Sing a verse"); finish(g);
    g.enterMap("imperial_archive", "from_court"); step(g, 1);
    use(g, "archive_keeper"); say(g, "drought on the surface"); finish(g);
    use(g, "archive_heaven"); finish(g);
    g.enterMap("garrison_hall", "from_city"); step(g, 1);
    use(g, "garrison_captain"); finish(g);
    use(g, "crab_armourer"); finish(g);
}

TEST_CASE("Deep Sea shrines allow resting and tick stays far below 4 ms") {
    for (std::string id : {"trench_shrine", "market_shrine", "palace_shrine"}) {
        CAPTURE(id);
        Game g = inDeep(2); int i = npc(g, id); REQUIRE(i >= 0);
        D::place(g, g.objectPosition(i) + Vec2{0, 14}); D::player(g).facing = {0, -1}; step(g, 180);
        CHECK(!g.inCombat()); D::player(g).hp = 10;
        Input in; in.interact = true; g.update(in);
        CHECK(g.player().hp == g.maxHealth());
    }
    {
        Game g = inDeep(2); g.enterMap("treasury", "from_sluice"); step(g, 1);
        int i = npc(g, "treasury_shrine"); REQUIRE(i >= 0);
        D::place(g, g.objectPosition(i) + Vec2{0, 14}); D::player(g).facing = {0, -1}; step(g, 180);
        CHECK(!g.inCombat()); D::player(g).hp = 10;
        Input in; in.interact = true; g.update(in);
        CHECK(g.player().hp == g.maxHealth());
    }
    Game g = inDeep(2); go(g, 30, 48);
    auto t0 = std::chrono::steady_clock::now();
    step(g, 2000);
    double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / 2000;
    MESSAGE("deep_sea mean tick " << ms << " ms"); CHECK(ms < 4);
}

TEST_CASE("walking away from General Yin's duel leaves the sea, and the choice, open") {
    for (int first : {1, 2}) {
        CAPTURE(first);
        Game g = inDeep(1); D::world(g).flags["sea.gate.opened"] = 1; turnTrenchPillars(g);
        go(g, 98, 22); use(g, "heart_pillar"); say(g, first == 1 ? "Dragon King Ao Guang" : "Prince Ao Mo"); say(g, "Step back"); CHECK(g.world().flag("sea.duel.backing") == 0);
        use(g, "heart_pillar"); say(g, first == 1 ? "Dragon King Ao Guang" : "Prince Ao Mo"); say(g, "face General Yin"); step(g, 3);
        CHECK(g.world().flag("sea.ruler") == 0);
        g.enterMap("palace_throne", "from_court"); step(g, 1); use(g, "dragon_king"); finish(g);
        CHECK(g.world().stage("sea_throne") == "pillars_turned"); CHECK(g.world().flag("sea.steadied") == 0);
        g.enterMap("deep_sea", "from_throne"); step(g, 1);          // back again, for the other claimant
        use(g, "heart_pillar"); say(g, first == 1 ? "Prince Ao Mo" : "Dragon King Ao Guang"); say(g, "face General Yin"); step(g, 3);
        killGroup(g, "general_duel");
        CHECK(g.world().flag("sea.ruler") == 3 - first); CHECK(g.world().stage("sea_throne") == "settled");
    }
}

TEST_CASE("nobody at court is in two places at once") {
    for (int ruler : {0, 1, 2, 3}) {
        CAPTURE(ruler);
        Game g = inDeep(1); auto& f = D::world(g).flags;
        f["sea.ruler"] = ruler; f["sea.steadied"] = ruler > 0; if (ruler == 1 || ruler == 2) f["sea.general.gone"] = 1;
        std::map<std::string, int> seen;
        for (std::string map : {"deep_sea", "palace_throne", "imperial_archive"}) {
            g.enterMap(map, map == "deep_sea" ? "from_throne" : "from_court"); step(g, 1);
            for (size_t i = 0; i < g.map().objects.size(); i++) if (g.map().objects[i].type == "npc" && g.objectActive(i)) {
                std::string who = g.map().objects[i].dialogue;
                if (who == "dragon_king" || who == "dragon_heir" || who == "sea_general") seen[who]++;
                for (auto& [n, node] : content().dialogue.at(who).nodes) if (node.speaker == "speaker.archivist_wen") { seen["wen"]++; break; }
            }
        }
        for (auto& [who, n] : seen) { CAPTURE(who); CHECK(n == 1); }
        CHECK(seen["dragon_king"] == (ruler != 3)); CHECK(seen["sea_general"] == (ruler == 0 || ruler == 3));
    }
}

TEST_CASE("the vault stays shut while the Warden fights") {
    Game g = inDeep(); g.enterMap("treasury", "from_palace"); step(g, 1);
    CHECK(g.map().bossSeals);
    use(g, "warden_npc"); say(g, "Trial of Arms"); step(g, 2); REQUIRE(g.boss());
    D::place(g, g.map().object("to_palace")->rect.centre()); step(g, 5); CHECK(g.map().id == "treasury");
}

TEST_CASE("the stream does not carry the guards away from the palace gate") {
    for (bool turned : {false, true}) {
        CAPTURE(turned);
        Game g = inDeep(1); if (turned) turnTrenchPillars(g);
        go(g, 66, 61); use(g, "palace_gate"); say(g, "clear the gate myself"); step(g, 2);
        int guards = 0;
        Vec2 lure = tile(48, 61);                           // the player waits far out in the stream
        for (int i = 0; i < 60 * 30; i++) { D::player(g).hp = g.maxHealth(); D::player(g).pos = i % 600 < 400 ? lure : tile(64, 61); g.update({}); }
        g.enemies().each([&](const Enemy& e) { if (e.group == "gate_guards" || e.group == "trench_patrol") { guards++; CAPTURE(e.spawnId); CHECK(e.pos.x > 60.5f * 16); } });
        CHECK(guards >= 5);
    }
}

TEST_CASE("theft brings guards, then reinforcements, and more for every further weapon") {
    auto awake = [](const Game& g) { int n = 0; g.enemies().each([&](const Enemy& e) { n += e.awake(); }); return n; };
    for (int trust : {0, 60}) {
        CAPTURE(trust);
        Game g = inDeep(2); D::world(g).reputation["dragon"] = trust;
        g.enterMap("treasury", "from_palace"); step(g, 1);
        CHECK(g.objectActive(npc(g, "tguard_npc_1")));
        use(g, "rack_cudgel"); say(g, "Pry the seal"); finish(g);
        CHECK(awake(g) == 4); CHECK(g.inCombat());
        CHECK_FALSE(g.objectActive(npc(g, "tguard_npc_1")));    // it is the same two men
        killGroup(g, "vault_alarm"); step(g, 1); CHECK(awake(g) == 3);
        killGroup(g, "vault_reinforcements"); step(g, 1); CHECK(awake(g) == 0);
        use(g, "rack_staff"); say(g, "Pry this seal"); finish(g); CHECK(awake(g) == 2);
        g.enterMap("deep_sea", "from_treasury_drain"); step(g, 1); CHECK(g.world().flag("sea.treasury.alarm") == 2);
        g.enterMap("treasury", "from_drain"); step(g, 1);
        int patrol = 0; g.enemies().each([&](const Enemy& e) { patrol += e.group == "vault_front" || e.group == "vault_side"; });
        CHECK(patrol == (trust == 0 ? 4 : 0));
    }
    {   // an honest visitor hears no gong
        Game g = inDeep(2); D::world(g).flags["sea.treasury.warden_gone"] = 1;
        g.enterMap("treasury", "from_palace"); step(g, 1);
        use(g, "rack_cudgel"); say(g, "Claim the weapon"); finish(g); CHECK(awake(g) == 0);
    }
    int won = 0, idle = 0;
    for (int careful : {1, 0}) for (int seed = 0; seed < 10; seed++) {
        Game g = inDeep(2, 1, nullptr, 100 + seed); auto& c = D::character(g);
        c.level = 9; c.vitality = 4; c.strength = 4;
        c.items.push_back({"reef_staff", 1, 2}); c.weapon = "reef_staff"; c.items.push_back({"admirals_coat", 1, 1}); c.armor = "admirals_coat";
        g.enterMap("treasury", "from_palace"); step(g, 1); D::player(g).hp = g.maxHealth();
        use(g, "rack_halberd"); say(g, "Pry the seal"); finish(g);
        Bot bot;
        for (int i = 0; i < 60 * 240 && g.player().state != Player::Dead; i++) { Input in = bot.think(g); if (!careful) in.dodge = false; g.update(in); if (awake(g) == 0) break; }
        if (g.player().state != Player::Dead && awake(g) == 0) (careful ? won : idle)++;
    }
    MESSAGE("both waves, level 9: careful play wins " << won << "/10, never dodging " << idle << "/10");
    CHECK(won >= 5);
}
