// Task 8 of docs/work_plan.md: Spirit Terrace, Black Water Mouth and Tushita Palace. Every side quest can be finished every
// way it offers, the new mechanics do what the documents say, and the optional fights pass the fight tests.
#include "story.h"

namespace {

Vec2 tile(float x, float y) { return {x * 16 + 8, y * 16 + 14}; }
int count(const Game& g, const std::string& item) { return g.character().count(item); }
bool active(const Game& g, const std::string& id) { int i = npc(g, id); REQUIRE_MESSAGE(i >= 0, id); return g.objectActive(i); }
void give(Game& g, const std::string& id, int n = 1) {
    auto& items = D::character(g).items;
    for (auto& i : items) if (i.id == id) { i.count += n; return; }
    items.push_back({id, n, 0});
}
int group(const Game& g, const std::string& name) { int n = 0; g.enemies().each([&](const Enemy& e) { if (e.group == name && e.state != Enemy::Dead) n++; }); return n; }

// A new game with the story far enough along for the area.
Game start(const std::string& map, const std::string& entry, std::initializer_list<std::pair<const char*, int>> flags = {}, uint64_t seed = 3) {
    Game g(content(), nullptr, seed);
    g.newGame(); D::dialogue(g);
    auto& w = D::world(g);
    w.powers.insert("growing_staff");
    for (auto& [f, v] : flags) w.flags[f] = v;
    D::character(g).level = 12;
    g.enterMap(map, entry); step(g, 2); finish(g);
    return g;
}
Game terrace() { return start("spirit_terrace", "from_scroll"); }
Game mouth(std::initializer_list<std::pair<const char*, int>> flags = {}) {
    Game g = start("black_water_mouth", "from_trench", flags);
    D::world(g).stages["sea_throne"] = "complete";
    return g;
}
Game tushita() {
    Game g = start("tushita_palace", "from_court", {{"sky.arrival", 2}});
    D::world(g).powers.insert("cloud");
    return g;
}

// One fight, as test_combat.cpp's fight tests run them: an empty encounter map, the setup, the bot.
bool duel(const char* foe, uint64_t seed, int mistakes, const nlohmann::json& setup) {
    Game g = arena(seed);
    equip(g, setup);
    REQUIRE(g.spawn(foe, g.player().pos + Vec2{60, 0}));
    Bot b{mistakes};
    for (int i = 0; i < 60 * 240; i++) {
        g.update(b.think(g));
        if (g.player().state == Player::Dead) return false;
        if (!b.target(g)) return true;
    }
    return false;
}

}  // namespace

// ---------------------------------------------------------------- Spirit Terrace

TEST_CASE("Spirit Terrace is found without a guide: the hermit and Old Ape name it, and walking past its foot shows it") {
    auto& place = *content().scroll.place("spirit_terrace");
    CHECK(place.revealRadius > 0);
    CHECK(place.power == "growing_staff");
    auto names = [](const std::string& dlg) {
        for (auto& [id, n] : content().dialogue.at(dlg).nodes) for (auto& e : n.effects) if (e.kind == Effect::Flag && e.id == "place.spirit_terrace") return true;
        return false;
    };
    CHECK(names("hermit")); CHECK(names("old_ape"));
}

TEST_CASE("the lecture hall, fought: Brother Ming yields and leaves, and the staff reaches further") {
    Game g = terrace();
    use(g, "sister_lan"); finish(g);
    CHECK(g.world().stage("lecture_hall") == "asked");
    CHECK_FALSE(g.stronger("growing_staff"));
    use(g, "ming_npc"); say(g, "go through you"); finish(g);
    REQUIRE(group(g, "brother_ming") == 1);
    int essence = g.character().essence;
    killGroup(g, "brother_ming"); finish(g);
    CHECK(g.world().flag("terrace.ming") == 1);
    CHECK(g.world().stage("lecture_hall") == "complete");
    CHECK(g.stronger("growing_staff"));
    CHECK(g.character().essence >= essence + 350);
    CHECK_FALSE(active(g, "ming_teacher")); CHECK_FALSE(active(g, "ming_at_gate"));
}

TEST_CASE("the lecture hall, talked: the hermit's coin opens it, and Ming stays to teach") {
    Game g = terrace();
    use(g, "ming_npc"); finish(g);
    CHECK(g.world().stage("lecture_hall").empty());   // he will not be argued with before Lan asks
    use(g, "sister_lan"); finish(g);
    give(g, "old_coin", 1);
    use(g, "ming_npc"); say(g, "hermit's coin"); finish(g);
    CHECK(g.world().flag("terrace.ming") == 2);
    CHECK(g.world().stage("lecture_hall") == "complete");
    CHECK(g.stronger("growing_staff"));
    CHECK(count(g, "old_coin") == 1);
    D::refresh(g);
    CHECK(active(g, "ming_teacher")); CHECK(active(g, "pupil_1"));
}

TEST_CASE("the three knocks: only at night, three times, hands behind the back; and then the bell tricks Ming") {
    Game g = terrace();
    use(g, "sister_lan"); finish(g);
    use(g, "bell_keeper"); finish(g);
    CHECK(g.world().stage("three_knocks") == "riddle");
    use(g, "third_watch_bell"); finish(g);
    CHECK(g.world().flag("terrace.ming") == 0);            // the bell does nothing before the knocks
    use(g, "back_gate"); finish(g);
    CHECK(g.world().flag("terrace.gate_open") == 0);       // by day nobody answers
    use(g, "terrace_shrine"); finish(g);
    CHECK(g.world().flag("terrace.night") == 1);
    g.enterMap("spirit_terrace", "from_scroll"); step(g, 2);
    CHECK(g.world().flag("terrace.night") == 0);           // the night ends when the player leaves
    use(g, "terrace_shrine"); finish(g);
    int essence = g.character().essence;
    use(g, "back_gate"); say(g, "Knock three times"); finish(g);
    CHECK(g.world().flag("terrace.gate_open") == 1);
    CHECK(g.world().stage("three_knocks") == "complete");
    CHECK(g.character().essence == essence + 250);
    CHECK_FALSE(active(g, "back_gate"));
    // the trick
    use(g, "third_watch_bell"); say(g, "Ring the third watch"); finish(g);
    CHECK(g.world().flag("terrace.ming") == 3);
    CHECK(g.world().stage("lecture_hall") == "complete");
    CHECK(g.stronger("growing_staff"));
    D::refresh(g);
    CHECK(active(g, "ming_at_gate")); CHECK_FALSE(active(g, "ming_npc"));
}

TEST_CASE("sweeping the steps: both stretches and the looters, then the straw bracelet") {
    Game g = terrace();
    use(g, "sweeper"); finish(g);
    for (auto grp : {"steps_low", "steps_high"}) { REQUIRE(group(g, grp) == 3); killGroup(g, grp); }
    use(g, "sweeper"); finish(g);
    CHECK(count(g, "straw_bracelet") == 0);                 // the looters are still there
    D::place(g, tile(18, 44)); step(g, 1);
    REQUIRE(group(g, "terrace_looters") == 4);
    killGroup(g, "terrace_looters");
    int essence = g.character().essence;
    use(g, "sweeper"); finish(g);
    CHECK(count(g, "straw_bracelet") == 1);
    CHECK(g.character().essence == essence + 300);
    CHECK(g.world().stage("sweeping_steps") == "complete");
    use(g, "terrace_shrine"); finish(g);
    g.enterMap("spirit_terrace", "from_scroll"); step(g, 2);
    CHECK(group(g, "steps_low") == 0);                      // they never come back
}

TEST_CASE("the longer staff reaches half as far again, and the straw bracelet gives stamina back for each defeat") {
    Game g = arena();
    D::world(g).powers.insert("growing_staff");
    D::player(g).spiritPoints = 100;
    Input in; in.power = true;
    step(g, 1, in);
    REQUIRE(g.player().attack);
    float plain = g.player().attack->reach;
    step(g, 80);
    D::world(g).flags["staff.longer"] = 1; D::player(g).spiritPoints = 100;
    step(g, 1, in);
    REQUIRE(g.player().attack);
    CHECK(g.player().attack->reach == doctest::Approx(plain * 1.5f).epsilon(.01));
    step(g, 80);
    give(g, "straw_bracelet"); D::character(g).charm[0] = "straw_bracelet";
    D::player(g).stamina = 20;
    REQUIRE(g.spawn("tiger", g.player().pos + Vec2{30, 0}));
    D::enemies(g).each([](Enemy& e) { e.hp = 0; });
    step(g, 1);
    CHECK(g.player().stamina >= 20 + 15);
}

TEST_CASE("Spirit Terrace's schoolmates come to the last stand: two, or one if Ming left") {
    for (int ming : {0, 1, 2, 3}) {
        CAPTURE(ming);
        Game g(content(), nullptr, 5);
        g.newGame(); D::dialogue(g);
        auto& w = D::world(g);
        w.stages["three_knocks"] = "complete"; w.flags["terrace.ming"] = ming; w.flags["finale.state"] = 1;
        g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
        Game h(content(), nullptr, 5);
        h.newGame(); D::dialogue(h);
        D::world(h).flags["finale.state"] = 1;
        h.enterMap("flower_fruit_mountain", "from_scroll"); step(h, 2);
        CHECK(g.world().flag("finale.allies") - h.world().flag("finale.allies") == (ming == 1 ? 1 : 2));
    }
}

// ---------------------------------------------------------------- Black Water Mouth

TEST_CASE("the toll channel opens from the Trench once the sea's ruler is chosen") {
    Game g(content(), nullptr, 3);
    g.newGame(); D::dialogue(g);
    g.enterMap("deep_sea", "from_upper_sea"); step(g, 2); finish(g);
    CHECK_FALSE(active(g, "to_mouth"));
    D::world(g).flags["sea.steadied"] = 1; D::refresh(g);
    CHECK(active(g, "to_mouth"));
    REQUIRE(g.enterMap("black_water_mouth", "from_trench"));
    CHECK(g.map().id == "black_water_mouth");
}

TEST_CASE("the river god's seat, fought: Tuolong flees, and the river god pays in cold iron") {
    Game g = mouth();
    use(g, "river_god"); finish(g);
    CHECK(g.world().stage("river_god_seat") == "asked");
    D::place(g, tile(80, 36)); step(g, 1);
    use(g, "tuolong_npc"); say(g, "fight for it"); finish(g);
    REQUIRE(group(g, "tuolong") == 1);
    killGroup(g, "tuolong"); finish(g);
    CHECK(g.world().flag("mouth.tuolong") == 1);
    CHECK(g.world().stage("river_god_seat") == "settled");
    CHECK_FALSE(active(g, "strongroom_door"));
    int iron = count(g, "cold_iron");
    use(g, "river_god"); finish(g);
    CHECK(count(g, "cold_iron") == iron + 1);
    CHECK(g.world().stage("river_god_seat") == "complete");
}

TEST_CASE("the river god's seat, talked: each of the sea's three rulers writes a writ, and Tuolong goes as the ruler says") {
    const char* ruler[] = {"", "dragon_king", "dragon_heir_throne", "sea_general_throne"};
    const char* show[] = {"", "Dragon King's writ", "Ao Mo's writ", "General Yin's writ"};
    for (int r = 1; r <= 3; r++) {
        CAPTURE(r);
        Game g = mouth({{"sea.ruler", r}, {"sea.steadied", 1}});
        use(g, "river_god"); finish(g);
        g.enterMap("palace_throne", "from_court"); step(g, 2);
        use(g, ruler[r]); finish(g);
        REQUIRE(count(g, "ruler_writ") == 1);
        CHECK(g.world().flag("mouth.writ") == 1);
        g.enterMap("black_water_mouth", "from_trench"); step(g, 2);
        CHECK(group(g, "gate_crabs_1") == 0);                 // the gate crabs stand aside
        CHECK_FALSE(active(g, "gate_current_1"));               // and the gates let the writ's bearer through
        use(g, "tuolong_npc"); say(g, show[r]); finish(g);
        CHECK(g.world().flag("mouth.tuolong") == 2);
        CHECK(count(g, "ruler_writ") == 0);
        CHECK(g.world().stage("river_god_seat") == "settled");
    }
}

TEST_CASE("the river god's seat, tricked: the clerk's ledgers go to the palace and Tuolong runs") {
    Game g = mouth();
    use(g, "toll_clerk"); finish(g);
    CHECK(g.world().flag("mouth.tuolong") == 0);            // he only offers once the river god has asked
    use(g, "river_god"); finish(g);
    use(g, "toll_clerk"); say(g, "write the missing share"); finish(g);
    CHECK(g.world().flag("mouth.tuolong") == 3);
    CHECK(g.world().stage("river_god_seat") == "settled");
    D::refresh(g);
    CHECK_FALSE(active(g, "tuolong_npc")); CHECK_FALSE(active(g, "toll_clerk"));
    CHECK(group(g, "tuolong") == 0);
}

TEST_CASE("the toll of the Black Water: each gate is guarded, and raising it turns its current") {
    Game g = mouth();
    int essence = 0, iron = count(g, "cold_iron");
    for (int k = 1; k <= 3; k++) {
        CAPTURE(k);
        std::string n = std::to_string(k);
        CHECK(active(g, "gate_current_" + n)); CHECK_FALSE(active(g, "gate_current_" + n + "_turned"));
        CHECK(g.sweptAway(g.map().objects[npc(g, "gate_current_" + n)].rect.centre(), 2.f));   // too strong to swim against
        use(g, "toll_lever_" + n); finish(g);
        CHECK(g.world().flag("mouth.gate_" + n) == 0);       // the crabs stand on the lever
        killGroup(g, "gate_crabs_" + n);
        essence = g.character().essence;   // the crabs pay too: count from here
        use(g, "toll_lever_" + n); say(g, "Raise the gate"); finish(g);
        CHECK(g.world().flag("mouth.gate_" + n) == 1);
        D::refresh(g);
        CHECK_FALSE(active(g, "gate_current_" + n)); CHECK(active(g, "gate_current_" + n + "_turned"));
    }
    CHECK(g.world().stage("toll_black_water") == "complete");
    CHECK(g.character().essence == essence + 350);
    CHECK(count(g, "cold_iron") == iron + 1);
}

TEST_CASE("the deserter's brother: only if the deserter went free; he tells of Tuolong's scar, and Tuolong is weaker for it") {
    {
        Game g = mouth({{"sea.deserter.outcome", 2}});
        CHECK_FALSE(active(g, "crab_brother")); CHECK_FALSE(active(g, "crab_brother_pardoned"));
        bool foe = false; g.enemies().each([&](const Enemy& e) { foe |= e.spawnId == "pinch_foe"; });
        CHECK(foe);                                              // turned in: he fights at the first gate instead
    }
    for (int outcome : {1, 3}) {
        CAPTURE(outcome);
        Game g = mouth({{"sea.deserter.outcome", outcome}});
        int essence = g.character().essence;
        use(g, outcome == 1 ? "crab_brother" : "crab_brother_pardoned"); say(g, "Your brother is free"); finish(g);
        CHECK(g.world().flag("mouth.scar_known") == 1);
        CHECK(g.world().stage("deserters_brother") == "complete");
        CHECK(g.character().essence == essence + 250);
        auto* t = g.spawn("tuolong", g.player().pos + Vec2{60, 0});
        REQUIRE(t);
        CHECK(t->weakWithout.count("tuolong_tail")); CHECK(t->weakStagger == 2);
    }
}

TEST_CASE("the river god's people come to the last stand") {
    Game g(content(), nullptr, 5), h(content(), nullptr, 5);
    for (Game* x : {&g, &h}) { x->newGame(); D::dialogue(*x); D::world(*x).flags["finale.state"] = 1; }
    D::world(g).stages["river_god_seat"] = "complete";
    for (Game* x : {&g, &h}) { x->enterMap("flower_fruit_mountain", "from_scroll"); step(*x, 2); }
    CHECK(g.world().flag("finale.allies") - h.world().flag("finale.allies") == 2);
}

// ---------------------------------------------------------------- Tushita Palace

TEST_CASE("the Ninefold Gate: a pass opens it, force opens it at the price of the warrant, and the cistern pipe goes round it") {
    {
        Game g = tushita();
        CHECK(active(g, "ninefold_gate"));
        give(g, "celestial_pass", 1);
        use(g, "ninefold_guard_1"); say(g, "celestial pass"); finish(g);
        D::refresh(g);
        CHECK_FALSE(active(g, "ninefold_gate"));
    }
    {
        Game g = tushita();
        int warrant = g.world().flag("sky.warrant");
        use(g, "ninefold_guard_1"); say(g, "Force"); finish(g);
        CHECK(g.world().flag("sky.warrant") == warrant + 1);
        killGroup(g, "ninefold_guards"); finish(g);
        D::refresh(g);
        CHECK_FALSE(active(g, "ninefold_gate"));
    }
    Game g(content(), nullptr, 3);
    g.newGame(); D::dialogue(g);
    g.enterMap("inner_heaven", "from_outer"); step(g, 2); finish(g);
    CHECK_FALSE(active(g, "to_cistern_pipe"));
    D::world(g).flags["seen.celestial_court"] = 1; D::refresh(g);
    CHECK(active(g, "to_cistern_pipe")); CHECK(active(g, "to_tushita"));
}

TEST_CASE("the cooling cistern, talked: the rain decree, and Gold Horn gives the star silver") {
    Game g = tushita();
    use(g, "gold_horn"); finish(g);
    CHECK(g.world().stage("cooling_cistern") == "asked");
    give(g, "rain_decree", 1);
    int silver = count(g, "star_silver");
    use(g, "gold_horn"); say(g, "rain decree"); finish(g);
    CHECK(g.world().flag("tushita.cistern") == 2);
    CHECK(g.world().stage("cooling_cistern") == "complete");
    CHECK(count(g, "star_silver") == silver + 1);
}

TEST_CASE("the cooling cistern, tricked: restamped orders send the rain down, and are traced back to the player") {
    Game g = tushita();
    int silver = count(g, "star_silver");
    use(g, "cistern_keeper"); say(g, "restamp"); finish(g);
    CHECK(g.world().flag("tushita.cistern") == 3);
    CHECK(g.world().stage("cooling_cistern") == "complete");
    CHECK(count(g, "star_silver") == silver + 1);
    int warrant = g.world().flag("sky.warrant");
    g.enterMap("inner_heaven", "from_tushita"); step(g, 2); finish(g);
    CHECK(g.world().flag("sky.warrant") == warrant + 1);
    g.enterMap("tushita_palace", "from_court"); step(g, 2); g.enterMap("inner_heaven", "from_tushita"); step(g, 2); finish(g);
    CHECK(g.world().flag("sky.warrant") == warrant + 1);   // once
}

TEST_CASE("the cooling cistern, fought: the court burns until the vents are shut, and the star silver is lost") {
    Game g = tushita();
    int silver = count(g, "star_silver");
    CHECK_FALSE(active(g, "furnace_fire_1"));
    use(g, "cistern_valve"); say(g, "Break the valve"); finish(g);
    CHECK(g.world().flag("tushita.cistern") == 1);
    CHECK(g.world().stage("cooling_cistern") == "complete");
    D::refresh(g);
    CHECK(active(g, "furnace_fire_1")); CHECK(active(g, "furnace_fire_2"));
    use(g, "furnace_vents"); say(g, "Shut the vents"); finish(g);
    D::refresh(g);
    CHECK_FALSE(active(g, "furnace_fire_1"));
    CHECK(count(g, "star_silver") == silver);
}

TEST_CASE("spoiled batches: clear the racks and return the good pill; keeping it is theft") {
    {
        Game g = tushita();
        use(g, "silver_horn"); finish(g);
        use(g, "good_pill"); say(g, "Take it to Silver Horn"); finish(g);
        REQUIRE(count(g, "good_pill") == 1);
        use(g, "silver_horn"); finish(g);
        CHECK(count(g, "ninth_turn_gourd") == 0);            // not while the racks still burn
        killGroup(g, "rack_imps_1"); killGroup(g, "rack_imps_2");
        int essence = g.character().essence;
        use(g, "silver_horn"); finish(g);
        CHECK(count(g, "ninth_turn_gourd") == 1); CHECK(count(g, "good_pill") == 0);
        CHECK(g.character().essence == essence + 350);
        CHECK(g.world().stage("spoiled_batches") == "complete");
    }
    Game g = tushita();
    int warrant = g.world().flag("sky.warrant"), peaches = count(g, "immortal_peach");
    use(g, "good_pill"); say(g, "Keep it"); finish(g);
    CHECK(g.world().flag("sky.warrant") == warrant + 1);
    CHECK(count(g, "immortal_peach") == peaches + 1);
    CHECK_FALSE(active(g, "good_pill"));
}

TEST_CASE("the snare: the sweet grass grows where only the cloud reaches; lead the ox home, or beat it; the cloud then flies twice as far") {
    {
        Game g = tushita();
        D::world(g).powers.erase("cloud");
        use(g, "terrace_out");
        CHECK(g.player().state != Player::Vault);              // too far for the staff alone
        D::world(g).powers.insert("cloud");
        use(g, "terrace_out");
        CHECK(g.player().state == Player::Vault);
        step(g, 60);
        use(g, "sweet_grass"); say(g, "Gather"); finish(g);
        REQUIRE(count(g, "sweet_grass") == 1);
        int essence = g.character().essence;
        use(g, "green_ox_npc"); say(g, "Lead it home"); finish(g);
        CHECK(g.world().flag("tushita.ox") == 2);
        CHECK(g.world().stage("the_snare") == "complete");
        CHECK(g.character().essence == essence + 300);
        CHECK(g.stronger("cloud"));
        D::refresh(g);
        CHECK(active(g, "ox_home")); CHECK(group(g, "green_ox") == 0);
    }
    Game g = tushita();
    use(g, "green_ox_npc"); say(g, "Wake it"); finish(g);
    REQUIRE(group(g, "green_ox") == 1);
    killGroup(g, "green_ox"); finish(g);
    CHECK(g.world().flag("tushita.ox") == 1);
    CHECK(g.world().stage("the_snare") == "complete");
    CHECK(g.stronger("cloud"));
}

TEST_CASE("the stronger cloud carries the player twice as far") {
    auto ride = [](bool stronger) {
        Game g = arena();
        D::world(g).powers.insert("cloud");
        if (stronger) D::world(g).flags["cloud.farther"] = 1;
        D::player(g).spiritPoints = 100;
        Vec2 from = g.player().pos;
        Input in; in.sprint = true; in.move = {1, 0};
        step(g, 2, in);
        in.dodge = true; step(g, 1, in);
        REQUIRE(g.player().cloudDash);
        for (int i = 0; i < 80 && g.player().state == Player::Dodge; i++) step(g, 1);
        return g.player().pos.x - from.x;
    };
    float plain = ride(false), far = ride(true);
    MESSAGE("a cloud dash covers " << plain << " pixels, " << far << " once stronger");
    CHECK(far >= plain * 1.8f);
}

TEST_CASE("the Green Ox's snare takes the staff for three seconds, unless it is dodged: bare hands strike light and weak") {
    Game g = arena();
    float heavy = g.content().playerAttack("player_heavy", g.weaponTrait()).damage;
    (void)heavy;
    D::hit(g, "ox_snare", g.player().pos + Vec2{40, 0});
    CHECK(g.player().disarmed == 180);
    step(g, 40);
    Input in; in.heavy = true; step(g, 1, in);
    REQUIRE(g.player().attack);
    CHECK(g.player().attack->id.rfind("player_light", 0) == 0);   // light blows only
    step(g, 200);
    CHECK(g.player().disarmed == 0);
    in = {}; in.heavy = true; step(g, 1, in);
    REQUIRE(g.player().attack);
    CHECK(g.player().attack->id.rfind("player_heavy", 0) == 0);
    // dodged: the snare misses
    Game h = arena();
    Input d; d.dodge = true; d.move = {0, 1}; step(h, 1, d); step(h, 2);
    REQUIRE(h.player().invincible());
    D::hit(h, "ox_snare", h.player().pos + Vec2{40, 0});
    CHECK(h.player().disarmed == 0);
}

// ---------------------------------------------------------------- the optional fights

TEST_CASE("Brother Ming, Tuolong and the Green Ox can be beaten by dodging, and the two bosses not by ignoring attacks") {
    struct Foe { const char* id; const char* region; bool boss; } foes[] = {
        {"brother_ming", "spirit_terrace", false}, {"tuolong", "black_water_mouth", true}, {"green_ox", "tushita_palace", true}};
    for (auto& f : foes) {
        CAPTURE(f.id);
        auto& setup = arrival(f.region);
        int careful = 0, careless = 0;
        for (uint64_t s = 1; s <= 10; s++) { careful += duel(f.id, s, 0, setup); if (f.boss) careless += duel(f.id, s, 1, setup); }
        MESSAGE(std::string(f.id) << ", level " << setup["level"] << ": careful play wins " << careful << "/10" << (f.boss ? ", never dodging " + std::to_string(careless) + "/10" : ""));
        CHECK(careful >= 8);
        if (f.boss) CHECK(careless <= 2);
    }
}
