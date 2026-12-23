// The sky: the arrest and the three ways up, the cloud sea, lightning and water, Heaven's warrant, the trial, the rain, and the patrons' price.
#include "story.h"

static Vec2 tile(float x, float y) { return {x * 16 + 8, y * 16 + 14}; }
static void go(Game& g, float x, float y) {
    D::enemies(g).each([](Enemy& e) { if (e.awake()) e.state = Enemy::Return; });
    D::place(g, tile(x, y)); step(g, 1);
}
// Just after the throne under the sea is settled, which is when Heaven sends for the monkey.
static Game afterSea(uint64_t seed = 17) {
    Game g(content(), nullptr, seed);
    g.newGame(); finish(g);
    auto& w = D::world(g);
    w.stages["stolen_river"] = "complete"; w.stages["sea_throne"] = "complete";
    w.flags["river.catfish.outcome"] = 1; w.flags["sea.tax.outcome"] = 2; w.flags["sea.entered"] = 1;
    w.powers.insert("growing_staff");
    D::character(g).level = 12; D::character(g).vitality = 6;
    return g;
}
static void give(Game& g, const char* id, int origin, int upgrade = 0) {
    D::character(g).items.push_back({id, 1, upgrade});
    D::world(g).flags[std::string("sea.treasury.") + id] = origin;
}
static int upgradeOf(const Game& g, const std::string& id) { for (auto& s : g.character().items) if (s.id == id) return s.upgrade; return -1; }
static bool saw(Game& g, const char* type) { bool yes = false; for (auto& e : g.takeEvents()) yes |= e.type == type; return yes; }
static void killPlayer(Game& g) {
    D::player(g).hp = 1; D::player(g).mercy = 0;
    D::hit(g, "general_palm", g.player().pos + Vec2{10, 0});
    REQUIRE(g.player().state == Player::Dead);
    for (int i = 0; i < 600 && g.player().state == Player::Dead; i++) g.update({});
    step(g, 2);
}

// ---------------------------------------------------------------- the cloud sea

TEST_CASE("the cloud sea: walking stops at the edge, boots stand on air for a moment, and a fall costs health and returns you") {
    Game g = afterSea();
    g.enterMap("hermit_cliffs", "start"); step(g, 2);
    REQUIRE(g.map().gaps);
    Input north; north.move = {0, -1};
    step(g, 240, north);
    Vec2 edge = g.player().pos;
    CHECK(g.cell((int)(edge.x / 16), (int)((edge.y - 2) / 16)) != Cell::Gap);
    CHECK_FALSE(saw(g, "fell"));
    step(g, 60, north);
    CHECK(g.player().pos.y == doctest::Approx(edge.y).epsilon(.001));   // it does not creep over

    int cx = (int)(edge.x / 16), gy = (int)(edge.y / 16);
    while (g.cell(cx, gy) != Cell::Gap) gy--;
    Vec2 over{cx * 16 + 8.f, gy * 16 + 10.f};
    float hp = D::player(g).hp = g.maxHealth();
    D::player(g).pos = over; step(g, 3);
    CHECK_FALSE(saw(g, "fell"));   // everyone has eight ticks of grace (task 13)
    step(g, 8);
    CHECK(saw(g, "fell"));
    CHECK(g.player().hp == doctest::Approx(hp - g.maxHealth() * .05f).epsilon(.02));   // no enemy awake: a gentle fall
    CHECK(g.cell((int)(g.player().pos.x / 16), (int)((g.player().pos.y - 2) / 16)) != Cell::Gap);

    // the Cloud-Stepping Boots: twenty-four ticks on air, and two thirds of a fall forgiven
    give(g, "cloud_boots", 2); REQUIRE(g.equip("cloud_boots"));
    step(g, 90);
    hp = D::player(g).hp = g.maxHealth();
    D::player(g).pos = over; step(g, 22);
    CHECK_FALSE(saw(g, "fell"));
    step(g, 6);
    CHECK(saw(g, "fell"));
    CHECK(g.player().hp == doctest::Approx(hp - g.maxHealth() * .05f * .33f).epsilon(.03));
}

TEST_CASE("a drifting cloud carries whoever stands on it") {
    Game g = afterSea();
    g.enterMap("outer_heaven", "from_scroll"); step(g, 2);
    int i = npc(g, "rogue_cloud");
    REQUIRE(i >= 0);
    Rect start = g.cloudRect(i);
    D::player(g).pos = {start.x + start.w / 2, start.y + start.h / 2 + 4}; step(g, 1);
    CHECK(g.onCloud(g.player().pos));
    bool moved = false;
    for (int t = 0; t < 400; t++) {
        g.update({});
        Rect r = g.cloudRect(i);
        moved |= std::abs(r.x - start.x) > 16;
        if (!g.onCloud(g.player().pos)) break;
    }
    CHECK(moved);
    CHECK_FALSE(saw(g, "fell"));
}

TEST_CASE("the cloud somersault rides much farther than a dodge, for spirit, and never off an edge") {
    auto dash = [](bool cloud) {
        Game g = arena();
        if (cloud) D::world(g).powers.insert("cloud");
        D::player(g).spiritPoints = g.maxSpirit(); D::player(g).stamina = g.maxStamina();
        Input run; run.move = {1, 0}; run.sprint = true;
        step(g, 12, run);
        float x = g.player().pos.x, spirit = g.player().spiritPoints;
        Input d = run; d.dodge = true;
        step(g, 1, d);
        bool rode = saw(g, "cloud_dash");
        step(g, 40);
        return std::tuple{g.player().pos.x - x, spirit - g.player().spiritPoints, rode};
    };
    auto [plain, plainCost, plainRode] = dash(false);
    auto [far, cost, rode] = dash(true);
    CHECK_FALSE(plainRode);
    CHECK(rode);
    CHECK(far > plain * 1.5f);
    CHECK(cost == doctest::Approx(Game::CLOUD_COST).epsilon(.05));

    Game g = afterSea();
    D::world(g).powers.insert("cloud");
    g.enterMap("hermit_cliffs", "start"); step(g, 2);
    D::player(g).spiritPoints = g.maxSpirit();
    Input north; north.move = {0, -1}; north.sprint = true;
    step(g, 240, north);
    Input d = north; d.dodge = true;
    step(g, 1, d); step(g, 40, north);
    CHECK_FALSE(saw(g, "fell"));
}

// ---------------------------------------------------------------- lightning and water

TEST_CASE("lightning stuns, the golden mail shrugs it off, and the storm ward drinks some of it") {
    Game g = arena();
    float hp = g.player().hp;
    D::hit(g, "lei_javelin", g.player().pos + Vec2{20, 0});
    CHECK(g.player().stun == 30);
    CHECK(g.player().state == Player::Hurt);
    step(g, 1); CHECK(saw(g, "stunned"));
    float plain = hp - g.player().hp;
    step(g, 24); CHECK(g.player().state == Player::Hurt);    // longer than an ordinary flinch
    step(g, 20); CHECK(g.player().state != Player::Hurt);

    Game h = arena();
    h.takeEvents();
    give(h, "golden_chain_mail", 2); REQUIRE(h.equip("golden_chain_mail"));
    D::player(h).hp = h.maxHealth(); hp = h.player().hp;
    D::hit(h, "lei_javelin", h.player().pos + Vec2{20, 0});
    CHECK(h.player().stun == 0);
    step(h, 1); CHECK(saw(h, "shrugged"));
    CHECK(hp - h.player().hp < plain * .7f);

    Game k = arena();
    D::character(k).items.push_back({"storm_ward", 1, 0}); REQUIRE(k.equip("storm_ward"));
    CHECK(k.charms(&ItemDef::lightningResist) == doctest::Approx(.25f));
}

TEST_CASE("the ebb wave soaks what it touches, wet spirits cannot call lightning, and it douses the spark gates") {
    Game g = arena();
    give(g, "ebb_tide_staff", 2); REQUIRE(g.equip("ebb_tide_staff"));
    Enemy* e = g.spawn("celestial_guard", g.player().pos + Vec2{26, 0});
    REQUIRE(e);
    e->hp = 900;
    D::player(g).facing = {1, 0}; D::player(g).stamina = g.maxStamina();
    Input heavy; heavy.heavy = true;
    step(g, 1, heavy);
    for (int i = 0; i < 40 && !e->wet; i++) g.update({});
    CHECK(e->wet > 0);
    CHECK(saw(g, "wave"));
    step(g, Game::WET_TICKS);
    CHECK(e->wet == 0);
    // a storm spirit soaked through cannot call lightning until it dries
    D::enemies(g).clear();
    e = g.spawn("storm_spirit", g.player().pos + Vec2{70, 0});
    REQUIRE(e);
    e->hp = 900; e->wet = Game::WET_TICKS;
    bool lightning = false;
    for (int i = 0; i < Game::WET_TICKS - 50; i++) { g.update({}); if (e->state == Enemy::Attack && e->attack->element == "lightning" && e->t > e->attack->windup) lightning = true; D::player(g).hp = g.maxHealth(); }
    CHECK_FALSE(lightning);

    Game h = afterSea();
    give(h, "ebb_tide_staff", 2); REQUIRE(h.equip("ebb_tide_staff"));
    h.enterMap("outer_heaven", "from_scroll"); step(h, 2);
    int gate = npc(h, "spark_gate_1");
    CHECK(h.objectActive(gate));
    go(h, 90.5f, 36); D::player(h).facing = {0, -1}; D::player(h).stamina = h.maxStamina();
    step(h, 1, heavy); step(h, 40);
    CHECK(h.world().flag("sky.ministry.spark_1") == 1);
    CHECK_FALSE(h.objectActive(gate));
}

// ---------------------------------------------------------------- the arrest

TEST_CASE("going quietly: the regalia is taken, the monkey wakes in the pen, and Heaven is owed a favor") {
    Game g = afterSea();
    give(g, "ebb_tide_staff", 2, 2); REQUIRE(g.equip("ebb_tide_staff"));
    give(g, "cloud_boots", 3);
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    CHECK(g.world().stage("the_arrest") == "lei_waits");
    use(g, "captain_lei"); say(g, "go quietly"); finish(g); step(g, 2);
    CHECK(g.map().id == "outer_heaven");
    CHECK(g.character().count("ebb_tide_staff") == 0);
    CHECK(g.character().count("cloud_boots") == 0);
    CHECK(g.character().weapon != "ebb_tide_staff");
    CHECK(g.world().flag("sky.vault.ebb_tide_staff") == 3);
    CHECK(g.world().flag("sky.vault.cloud_boots") == 1);
    CHECK(g.world().flag("heaven.debt") == 1);
    CHECK(g.world().flag("demons.infamy") == 5);
    CHECK(g.world().stage("regalia_four_seas") == "confiscated");
    CHECK(g.objectActive(npc(g, "pen_gate")));
    // out of the pen as a player would: walk to the sparking gate from where Lei left you, and call the jailer there
    Input east; east.move = {1, 0};
    step(g, 60, east);
    REQUIRE(g.interactTarget() == npc(g, "pen_gate"));
    Input call; call.interact = true; step(g, 1, call);
    REQUIRE(g.mode() == Mode::Dialogue);
    finish(g);
    CHECK(g.character().count("trial_summons") == 1);
    CHECK_FALSE(g.objectActive(npc(g, "pen_gate")));
    // no cloud: the edge is only a fall, and Groom Ma is the way to one
    CHECK_FALSE(g.world().powers.count("cloud"));
    use(g, "groom_ma"); say(g, "anything I can do"); finish(g);
    killGroup(g, "isle_spirits"); step(g, 1);
    use(g, "groom_ma"); finish(g);
    CHECK(g.world().powers.count("cloud"));
    CHECK(g.world().flag("sky.stable.open") == 1);
    CHECK(g.world().flag("sky.ma.testify") == 1);

    // an envoy who came in trust keeps the pieces given in trust
    Game h = afterSea();
    give(h, "phoenix_cap", 1); REQUIRE(h.equip("phoenix_cap"));
    give(h, "cloud_boots", 3);
    h.enterMap("flower_fruit_mountain", "from_scroll"); step(h, 2);
    use(h, "captain_lei"); say(h, "go quietly"); finish(h); step(h, 2);
    CHECK(h.character().count("phoenix_cap") == 1);
    CHECK(h.character().count("cloud_boots") == 0);
}

TEST_CASE("fighting the arrest wins Lei's cloud and a warrant; losing it is going quietly") {
    Game g = afterSea();
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    use(g, "captain_lei"); say(g, "take me"); finish(g);
    CHECK(g.inCombat());
    killGroup(g, "lei_arrest"); step(g, 2);
    CHECK(g.world().powers.count("cloud"));
    CHECK(g.world().flag("sky.arrival") == 2);
    CHECK(g.warrant() == 2);
    CHECK(g.world().flag("place.southern_gate") == 1);
    CHECK(g.world().stage("the_arrest") == "complete");
    CHECK_FALSE(g.objectActive(npc(g, "captain_lei")));
    // the guards at the gate know a wanted monkey
    g.enterMap("outer_heaven", "from_scroll"); step(g, 2);
    CHECK_FALSE(g.objectActive(npc(g, "gate_guard_1")));
    int foes = 0; g.enemies().each([&](const Enemy& e) { foes += e.def->id == "celestial_guard"; });
    CHECK(foes >= 3);
    // riding down lowers the warrant
    go(g, 48, 74); use(g, "cloud_edge"); say(g, "Ride the cloud down"); finish(g); step(g, 2);
    CHECK(g.mode() == Mode::Scroll);
    CHECK(g.warrant() == 1);

    Game h = afterSea();
    give(h, "ebb_tide_staff", 2);
    h.enterMap("flower_fruit_mountain", "from_scroll"); step(h, 2);
    use(h, "captain_lei"); say(h, "take me"); finish(h);
    killPlayer(h);
    CHECK(h.map().id == "outer_heaven");
    CHECK(h.world().flag("sky.arrival") == 1);
    CHECK(h.character().count("ebb_tide_staff") == 0);
}

TEST_CASE("refusing the arrest: the cliffs, the hermit, and a quiet way in through the Rogue Camp") {
    Game g = afterSea();
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    use(g, "captain_lei"); say(g, "leaving now"); finish(g);
    CHECK(g.world().stage("the_arrest") == "refused");
    g.enterMap("hermit_cliffs", "start"); step(g, 2);
    CHECK_FALSE(g.world().powers.count("cloud"));
    use(g, "cliff_hermit"); say(g, "straight up"); finish(g); step(g, 2);
    CHECK(g.world().powers.count("cloud"));
    CHECK(g.map().id == "outer_heaven");
    CHECK(g.world().flag("sky.arrival") == 3);
    CHECK(g.warrant() == 0);
    CHECK(g.world().flag("heaven.debt") == 0);
    use(g, "elder_xu"); finish(g);
    CHECK(g.world().flag("sky.rogues.allied") == 0);
}

// ---------------------------------------------------------------- the warrant

TEST_CASE("crimes raise the warrant, guards fight at two, and a dragon envoy's minor crimes stop at one") {
    auto peaches = [](bool envoy) {
        Game g = afterSea();
        if (envoy) { give(g, "phoenix_cap", 1); REQUIRE(g.equip("phoenix_cap")); }
        g.enterMap("inner_heaven", "from_outer"); step(g, 2);
        use(g, "peach_tree_1"); say(g, "Pick a peach"); finish(g);
        use(g, "peach_tree_2"); say(g, "Pick a peach"); finish(g);
        CHECK(g.character().count("immortal_peach") == 2);
        CHECK(g.world().flag("sky.peaches") == 2);
        return g;
    };
    Game g = peaches(false);
    CHECK(g.warrant() == 2);
    CHECK(saw(g, "warrant"));
    CHECK_FALSE(g.objectActive(npc(g, "court_guard_1")));
    CHECK(g.objectActive(npc(g, "court_elite_1")));       // the golden guards wait for three
    Game h = peaches(true);
    CHECK(h.warrant() == 1);
    CHECK(h.objectActive(npc(h, "court_guard_1")));

    // forcing the vault latch is a major crime, which no envoy's cap excuses
    Game k = afterSea();
    give(k, "phoenix_cap", 1); REQUIRE(k.equip("phoenix_cap"));
    D::world(k).flags["sky.warrant"] = 1;
    k.enterMap("hall_of_judgment", "from_inner"); step(k, 2);
    use(k, "vault_lock"); say(k, "Force the latch"); finish(k);
    CHECK(k.warrant() == 2);
    CHECK_FALSE(k.objectActive(npc(k, "vault_door")));
}

TEST_CASE("the Inner Gate opens for a summons, a pass, an envoy, or force") {
    auto gate = [](Game& g) { return g.objectActive(npc(g, "inner_gate_bar")); };
    Game g = afterSea();
    g.enterMap("outer_heaven", "from_scroll"); step(g, 2);
    CHECK(gate(g));
    D::character(g).pearls = 1000;
    use(g, "pass_scribe"); say(g, "A pass, please"); finish(g);
    CHECK(g.character().count("celestial_pass") == 1);
    D::refresh(g);
    CHECK_FALSE(gate(g));

    Game h = afterSea();
    give(h, "phoenix_cap", 1); REQUIRE(h.equip("phoenix_cap"));
    h.enterMap("outer_heaven", "from_scroll"); step(h, 2);
    go(h, 48, 13); step(h, 2);
    CHECK(h.world().flag("sky.envoy.recognized") == 1);
    CHECK_FALSE(gate(h));

    Game k = afterSea();
    k.enterMap("outer_heaven", "from_scroll"); step(k, 2);
    use(k, "inner_guard_1"); say(k, "open it myself"); finish(k);
    CHECK(k.inCombat());
    killGroup(k, "inner_gate"); step(k, 2);
    CHECK(k.world().flag("sky.inner_gate.forced") == 1);
    CHECK_FALSE(gate(k));
    CHECK(k.warrant() == 2);
}

// ---------------------------------------------------------------- the trial and the rain

static Game atTrial(bool confiscated = true) {
    Game g = afterSea();
    auto& w = D::world(g);
    w.flags["sky.arrival"] = 2; w.stages["withheld_rain"] = "decree_found";
    if (confiscated) { w.flags["sky.confiscated"] = 1; w.flags["sky.vault.ebb_tide_staff"] = 3; w.flags["sea.treasury.ebb_tide_staff"] = 2; }
    g.enterMap("hall_of_judgment", "from_inner"); step(g, 2);
    return g;
}

TEST_CASE("the trial: with the decree and a witness the monkey is cleared, and showing the decree exposes Taibai") {
    Game g = atTrial();
    D::character(g).items.push_back({"rain_decree", 1, 0});
    D::world(g).flags["sky.star.testify"] = 1;
    use(g, "censor_wen"); say(g, "ready to be judged"); say(g, "Present the Decree");
    CHECK(g.world().flag("sky.trial.net") <= 0);
    say(g, "Hear the verdict");
    CHECK(g.character().count("ebb_tide_staff") == 1);
    CHECK(upgradeOf(g, "ebb_tide_staff") == 2);
    CHECK(g.world().flag("sky.confiscated") == 0);
    say(g, "And the decree?"); finish(g);
    CHECK(g.world().flag("sky.rain.outcome") == 1);
    CHECK(g.world().flag("sky.taibai.disgraced") == 1);
    CHECK(g.world().flag("world.rain") == 1);
    CHECK(g.world().stage("withheld_rain") == "complete");
    CHECK(g.warrant() == 0);
    CHECK_FALSE(g.objectActive(npc(g, "taibai_hall")));
}

TEST_CASE("the trial: found against, the monkey duels the Champion, formally if the sea's trial was won fairly") {
    Game g = atTrial();
    D::world(g).flags["sea.treasury.trial_won"] = 1;
    use(g, "censor_wen"); say(g, "ready to be judged");
    CHECK(g.world().flag("sky.trial.net") == 1);
    say(g, "Hear the verdict"); say(g, "I accept the duel"); finish(g);
    REQUIRE(g.boss());
    CHECK(g.boss()->def->id == "erlang_shen");
    // the first fall earns a rematch, which the old law allows once
    killPlayer(g);
    CHECK(g.world().flag("sky.champion.rematch") == 1);
    CHECK(g.world().flag("sky.trial.held") == 0);
    g.enterMap("hall_of_judgment", "from_inner"); step(g, 2);
    use(g, "censor_wen"); say(g, "Again"); finish(g);
    REQUIRE(g.boss());
    killGroup(g, "champion"); step(g, 2);
    CHECK(g.world().flag("sky.champion.beaten") == 1);
    CHECK(g.world().flag("sky.trial.result") == 1);
    CHECK(g.character().count("ebb_tide_staff") == 1);
    CHECK(g.warrant() == 0);

    // a thief is ambushed, and a lost ambush is a lost trial
    Game h = atTrial();
    use(h, "censor_wen"); say(h, "ready to be judged"); say(h, "Hear the verdict"); finish(h);
    REQUIRE(h.boss());
    killPlayer(h);
    CHECK(h.world().flag("sky.trial.result") == 2);
    CHECK(h.warrant() == 3);
    CHECK(h.world().stage("withheld_rain") == "trial");
}

TEST_CASE("Taibai's bargain: a title and rain, for four favors") {
    Game g = afterSea();
    g.enterMap("inner_heaven", "from_outer"); step(g, 2);
    use(g, "taibai");                         // nothing to offer someone who has not heard about the rain
    for (auto& c : g.choices()) CHECK(g.content().text(c.choice->text).find("offering") == std::string::npos);
    finish(g);
    use(g, "lord_shu"); finish(g);
    use(g, "taibai"); say(g, "What are you offering"); say(g, "Accept the title"); finish(g);
    CHECK(g.character().count("celestial_title") == 1);
    CHECK(g.world().flag("heaven.debt") == 4);
    CHECK(g.world().flag("demons.infamy") == 20);
    CHECK(g.world().flag("sky.rain.outcome") == 2);
    CHECK(g.world().stage("withheld_rain") == "complete");
}

TEST_CASE("the rebel road: the herding orders win the rogues, and the Granary opens over the Thunder General") {
    Game g = afterSea();
    D::character(g).items.push_back({"herding_orders", 1, 0});
    g.enterMap("outer_heaven", "from_scroll"); step(g, 2);
    use(g, "elder_xu"); finish(g);
    CHECK(g.world().flag("sky.rogues.allied") == 1);
    int rep = g.world().rep("heaven");
    g.enterMap("thunder_hall", "from_ministry"); step(g, 2);
    use(g, "general_npc"); say(g, "Open the Granary, or"); finish(g);
    REQUIRE(g.boss());
    killGroup(g, "thunder_general"); step(g, 2);
    CHECK(g.world().flag("sky.general.beaten") == 1);
    use(g, "granary_lever"); say(g, "Let the rain go"); finish(g);
    CHECK(g.world().flag("sky.rain.outcome") == 3);
    CHECK(g.world().rep("heaven") <= rep - 50);
    CHECK(g.warrant() == 3);
    CHECK(g.world().stage("withheld_rain") == "complete");
    CHECK(g.objectActive(npc(g, "granary_lever_on")));
}

TEST_CASE("the misfiled village: the petition from the archive buys the decree from Clerk Bo") {
    Game g = afterSea();
    give(g, "golden_chain_mail", 2); REQUIRE(g.equip("golden_chain_mail"));
    g.enterMap("inner_heaven", "from_outer"); step(g, 2);
    use(g, "clerk_bo"); say(g, "secret"); finish(g);
    CHECK(g.world().stage("misfiled_village") == "heard");
    g.enterMap("outer_heaven", "from_thunder_hall"); step(g, 2);
    CHECK_FALSE(g.objectActive(npc(g, "lightning_curtain")));   // the golden mail walks through it
    go(g, 87, 11); use(g, "archive_ledger"); say(g, "Take the petition"); finish(g);
    CHECK(g.character().count("millet_petition") == 1);
    use(g, "archive_chest"); finish(g);
    CHECK(g.character().count("herding_orders") == 1);
    g.enterMap("inner_heaven", "from_outer"); step(g, 2);
    use(g, "clerk_bo"); finish(g);
    CHECK(g.character().count("rain_decree") == 1);
    CHECK(g.world().stage("misfiled_village") == "complete");
    CHECK(g.world().stage("withheld_rain") == "decree_found");
}

// ---------------------------------------------------------------- the patrons

TEST_CASE("patrons call in their debts at a chapter's end; demands can be met, answered cleverly, or refused") {
    Game g = afterSea();
    auto& w = D::world(g);
    w.flags["dragon.debt"] = 2; w.flags["heaven.debt"] = 2; w.flags["demons.infamy"] = 10;
    w.flags["sky.arrival"] = 2; w.stages["the_arrest"] = "complete";
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    CHECK(g.world().flag("dragon.demand_pending") == 1);
    CHECK(g.world().flag("heaven.demand_pending") == 1);
    CHECK(g.world().flag("patron.chapter1") == 1);
    int dragon = g.world().rep("dragon");
    use(g, "dragon_herald"); say(g, "He stays free"); finish(g);
    CHECK(g.world().rep("dragon") == dragon - 20);
    CHECK(g.world().flag("dragon.refusals") == 1);
    CHECK(g.world().flag("dragon.debt") == 2);
    CHECK(g.world().flag("demons.infamy") == 0);
    CHECK_FALSE(g.objectActive(npc(g, "dragon_herald")));
    use(g, "heaven_herald"); say(g, "Warn him first"); finish(g);
    CHECK(g.world().flag("heaven.demand.hermit") == 2);
    CHECK(g.world().flag("heaven.debt") == 0);
    CHECK(g.world().flag("demons.infamy") == 20);         // whoever pays a patron is watched by the clans
    // the chapter is counted once
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    CHECK(g.world().flag("dragon.demand_pending") == 0);

    // refusing Heaven: blessings go dull and the warrant rises; paying the treasurer brings them back
    Game h = afterSea();
    auto& v = D::world(h);
    v.flags["heaven.debt"] = 2; v.flags["sky.arrival"] = 2; v.stages["the_arrest"] = "complete";
    D::character(h).items.push_back({"blessing_vigor", 1, 0});
    float blessed = h.maxHealth();
    h.enterMap("flower_fruit_mountain", "from_scroll"); step(h, 2);
    use(h, "heaven_herald"); say(h, "No."); finish(h);
    CHECK(h.world().flag("heaven.blessings_suspended") == 1);
    CHECK(h.maxHealth() == doctest::Approx(blessed - 30));
    CHECK(h.warrant() == 1);
    D::character(h).pearls = 700;
    h.enterMap("outer_heaven", "from_scroll"); step(h, 2);
    use(h, "treasurer_qian"); say(h, "Pay one point"); finish(h);
    use(h, "treasurer_qian"); say(h, "Pay the last"); finish(h);
    CHECK(h.world().flag("heaven.debt") == 0);
    CHECK(h.maxHealth() == doctest::Approx(blessed));
    CHECK(h.character().pearls == 100);
}

TEST_CASE("the palace's tribute takes a fifth of every pearl, and a blessing bought is a favor owed") {
    Game g = afterSea();
    D::world(g).flags["patron.tithe"] = 20;
    int pearls = g.character().pearls;
    g.apply(parseEffects(json::parse(R"([{"pearls": 100}])")));
    CHECK(g.character().pearls == pearls + 80);

    Game h = afterSea();
    D::character(h).pearls = 1000;
    h.enterMap("inner_heaven", "from_outer"); step(h, 2);
    use(h, "blessing_attendant"); say(h, "Show me the blessings");
    REQUIRE(h.mode() == Mode::Shop);
    REQUIRE(h.buy("blessing_vigor"));
    step(h, 1);
    CHECK(h.world().flag("heaven.debt") == 1);
    CHECK(h.world().flag("demons.infamy") == 5);
}

TEST_CASE("the Summons: testifying against the Dragon King costs what he gave in trust") {
    Game g = afterSea();
    D::world(g).flags["dragon.debt"] = 4; D::world(g).flags["heaven.debt"] = 4;
    give(g, "phoenix_cap", 1); give(g, "ebb_tide_staff", 2);
    int dragon = g.world().rep("dragon");
    g.enterMap("inner_heaven", "from_outer"); step(g, 2);
    use(g, "envoy_min"); say(g, "testify against him"); finish(g);
    CHECK(g.world().flag("patron.summons") == 2);
    CHECK(g.world().rep("dragon") == std::max(-100, dragon - 40));
    CHECK(g.character().count("phoenix_cap") == 0);
    CHECK(g.world().flag("sea.treasury.phoenix_cap") == 5);
    CHECK(g.character().count("ebb_tide_staff") == 1);     // won by trial: his to keep
}

TEST_CASE("high infamy sends the clans' hunters to the road") {
    Game g = afterSea();
    D::world(g).flags["demons.infamy"] = 40; D::world(g).flags["heaven.debt"] = 2;
    g.enterMap("ambush_road", "start"); step(g, 1);
    D::enemies(g).clear();
    D::place(g, {8, 16 * 16.f}); Input left; left.move = {-1, 0}; step(g, 60, left);
    REQUIRE(g.mode() == Mode::Scroll);
    Input walk; walk.move = {1, 0};
    for (int i = 0; i < 400 && g.mode() == Mode::Scroll; i++) g.update(walk);
    CHECK(g.map().id == "hunt_widow");
    REQUIRE(g.boss() == nullptr);
    killGroup(g, "hunt_widow"); step(g, 2);
    CHECK(g.world().flag("hunt.widow.beaten") == 1);
    // the hollow is left the way every encounter is, off the edge: a trail runs through the trees both ways
    Input west; west.move = {-1, 0};
    for (int i = 0; i < 900 && g.mode() != Mode::Scroll; i++) g.update(west);
    CHECK(g.mode() == Mode::Scroll);
    g.enterMap("hunt_twins", "start"); step(g, 1); D::enemies(g).clear();
    Input east; east.move = {1, 0};
    for (int i = 0; i < 1500 && g.mode() != Mode::Scroll; i++) g.update(east);
    CHECK(g.mode() == Mode::Scroll);
}

// ---------------------------------------------------------------- saves

TEST_CASE("an old save's Treasury weapons become the regalia that took their stands") {
    Game g = afterSea();
    json j = g.toSave();
    j["version"] = 1;
    j["player"]["items"].push_back({{"id", "jade_dragon_staff"}, {"count", 1}, {"upgrade", 2}});
    j["player"]["items"].push_back({{"id", "abyssal_cudgel"}, {"count", 1}, {"upgrade", 0}});
    j["player"]["weapon"] = "jade_dragon_staff";
    j["flags"]["sea.treasury.method"] = 3; j["flags"]["sea.weapon.cudgel"] = 1; j["flags"]["sea.weapon.staff"] = 1;
    Game h(content(), nullptr);
    std::string err;
    REQUIRE_MESSAGE(h.fromSave(j, err), err);
    CHECK(h.character().count("ebb_tide_staff") == 1);
    CHECK(upgradeOf(h, "ebb_tide_staff") == 2);
    CHECK(h.character().weapon == "ebb_tide_staff");
    CHECK(h.character().count("cloud_boots") == 1);
    CHECK(h.world().flag("sea.treasury.cloud_boots") == 3);
    CHECK(h.world().flag("sea.weapon.cudgel") == 0);
}

TEST_CASE("the sky maps keep their promises and a tick stays far below 4 ms") {
    for (auto [map, entry] : {std::pair{"outer_heaven", "from_scroll"}, {"inner_heaven", "from_outer"}, {"hermit_cliffs", "start"}, {"thunder_hall", "from_ministry"}, {"hall_of_judgment", "from_inner"}}) {
        CAPTURE(map);
        Game g = afterSea();
        REQUIRE(g.enterMap(map, entry));
        step(g, 2);
        CHECK(g.cell((int)(g.player().pos.x / 16), (int)((g.player().pos.y - 2) / 16)) != Cell::Gap);
        auto t0 = std::chrono::steady_clock::now();
        step(g, 300);
        double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / 300;
        CHECK(ms < 4);
    }
}

// ---------------------------------------------------------------- the fights

// A careful fight against one foe (and whoever comes with it) in sky gear: the Market's staff and robe.
static int timeouts = 0, departures = 0;
// The Thunder Hall, emptied: a closed room, so that nobody wins a fight by being knocked out onto the road.
static Game hall(uint64_t seed) {
    Game g(content(), nullptr, seed);
    g.newGame(); D::dialogue(g);
    D::world(g).flags["sky.general.beaten"] = 1;
    g.enterMap("thunder_hall", "from_ministry");
    for (auto& o : D::map(g).objects) if (o.type == "exit") o.type = "sealed";
    D::enemies(g).clear();
    D::place(g, tile(20, 13)); g.update({}); g.takeEvents();
    return g;
}
static bool skyFight(const char* foe, uint64_t seed, int mistakes, const nlohmann::json& setup, int count = 1, float* left = nullptr) {
    Game g = hall(seed);
    equip(g, setup);
    for (int k = 0; k < count; k++) g.spawn(foe, g.player().pos + Vec2{60, k * 30.f - (count - 1) * 15.f});
    Bot b{mistakes};
    float low = 1;   // the lowest the monkey's health fell: a level gained at the kill would refill it
    for (int i = 0; i < 60 * 240; i++) {
        g.update(b.think(g));
        low = std::min(low, g.player().hp / g.maxHealth());
        if (g.player().state == Player::Dead) return false;
        if (g.mode() != Mode::Exploring || g.map().id != "thunder_hall") { departures++; return false; }   // leaving is not winning
        if (!b.target(g)) { if (left) *left = low; return true; }
    }
    timeouts++;
    return false;
}
// Minions and elites with Outer Heaven's arrival setup, bosses with their Half setup (tests/setups.json).
static void fights(std::initializer_list<std::pair<std::string, int>> foes, bool boss) {
    for (auto& [name, count] : foes) {
        const char* foe = name.c_str();
        CAPTURE(foe);
        auto& setup = boss ? bossSetup(name, "half") : arrival("outer_heaven");
        int level = setup["level"];
        int careful = 0, careless = 0; float left = 0, sum = 0; timeouts = departures = 0;
        for (uint64_t s = 1; s <= 10; s++) { if (skyFight(foe, s, 0, setup, count, &left)) { careful++; sum += left; } careless += skyFight(foe, s, 1, setup, count); }
        MESSAGE(name << " x" << count << ", level " << level << ": careful play wins " << careful << "/10 (" << (careful ? (int)(sum / careful * 100) : 0) << "% health at the lowest); never dodging " << careless << "/10; " << timeouts << " ran out of time, " << departures << " left the hall");
        CHECK(careful >= 8);
        if (boss) CHECK(careless <= 2);
    }
}
TEST_CASE("the sky's soldiers and spirits can be beaten") { fights({{"celestial_guard", 2}, {"storm_spirit", 2}, {"cloud_beast", 3}}, false); }
TEST_CASE("the sky's elites and the clans' hunters can be beaten") { fights({{"heaven_elite", 1}, {"captain_lei", 1}, {"iron_fan_widow", 1}, {"red_lantern_twin", 2}}, false); }
TEST_CASE("the Thunder General can be beaten") { fights({{"thunder_general", 1}}, true); }
TEST_CASE("Erlang Shen can be beaten") { fights({{"erlang_shen", 1}}, true); }
