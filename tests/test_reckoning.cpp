// The Reckoning: the Hundred Nights, the Burning West and the Sworn Brother, the Burning Night, the Yellow Plains and the
// Register of Death, the mirror that copies the monkey, the last stand and the epilogue.
#include "story.h"

static Vec2 tile(float x, float y) { return {x * 16 + 8, y * 16 + 14}; }
static void go(Game& g, float x, float y) {
    D::enemies(g).each([](Enemy& e) { if (e.awake()) e.state = Enemy::Return; });
    D::place(g, tile(x, y)); step(g, 1);
}
// Home from the sky, with the rain settled and the patrons' chapters already counted.
static Game afterSky(uint64_t seed = 23) {
    Game g(content(), nullptr, seed);
    g.newGame(); finish(g);
    auto& w = D::world(g);
    for (auto [q, s] : {std::pair{"stolen_river", "complete"}, {"sea_throne", "complete"}, {"the_arrest", "complete"}, {"withheld_rain", "complete"}}) w.stages[q] = s;
    w.flags["river.catfish.outcome"] = 1; w.flags["sea.entered"] = 1; w.flags["sky.arrival"] = 2; w.flags["patron.chapter1"] = 1; w.flags["patron.chapter2"] = 1;
    w.powers.insert("growing_staff"); w.powers.insert("cloud");
    D::character(g).level = 15; D::character(g).vitality = 7;
    return g;
}
static Game listed(uint64_t seed = 23) {
    Game g = afterSky(seed);
    auto& w = D::world(g); w.flags["reck.list"] = 1; w.flags["reck.mark"] = 1; w.stages["hundred_nights"] = "listed";
    return g;
}
static int fate(const Game& g, const std::string& who) { return g.world().flag("fate." + who); }
static void rest(Game& g, int nights) {
    if (g.map().id != "flower_fruit_mountain") { g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2); }
    for (int i = 0; i < nights; i++) { use(g, "mountain_shrine"); finish(g); }
}
static int count(const Game& g, const std::string& group) { int n = 0; g.enemies().each([&](const Enemy& e) { if (e.group == group && e.state != Enemy::Dead) n++; }); return n; }
static std::vector<std::string> lines(Game& g) {
    std::vector<std::string> out;
    for (int i = 0; i < 80 && g.mode() == Mode::Dialogue; i++) {
        if (auto* n = g.dialogueNode()) out.push_back(g.content().text(n->text));
        g.choose((int)g.choices().size() - 1); step(g, 1);
    }
    return out;
}
static bool has(const std::vector<std::string>& v, const std::string& words) { for (auto& s : v) if (s.find(words) != std::string::npos) return true; return false; }

// ---------------------------------------------------------------- the Hundred Nights

TEST_CASE("the list: Bailiff Hei reads it on the south path, and each chapter's end takes the next name unless it was paid for") {
    Game g = afterSky();
    int infamy = g.world().flag("demons.infamy");
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    REQUIRE(g.objectActive(npc(g, "bailiff_hei")));
    go(g, 32, 39); step(g, 1);
    REQUIRE(g.mode() == Mode::Dialogue);
    finish(g);
    CHECK(g.world().flag("reck.list") == 1);
    CHECK(g.world().flag("reck.mark") == 1);
    CHECK(g.world().flag("demons.infamy") == infamy + 15);
    CHECK(g.world().stage("hundred_nights") == "listed");
    CHECK(g.world().stage("register_of_death") == "summoned");
    CHECK_FALSE(g.objectActive(npc(g, "bailiff_hei")));
    // ten nights, then the young monkey
    rest(g, 9);
    CHECK(g.world().flag("reck.nights") == 9);
    CHECK(fate(g, "young_monkey") == 0);
    rest(g, 1);
    CHECK(fate(g, "young_monkey") == 1);
    CHECK(g.world().flag("reck.mark") == 2);
    CHECK(g.objectActive(npc(g, "scout_monkey")));
    // the ferryman crosses off the scout's name for a thousand pearls
    D::character(g).pearls = 1000;
    g.enterMap("stone_ferry", "from_scroll"); step(g, 2);
    use(g, "ferryman"); say(g, "thousand"); finish(g);
    CHECK(g.world().flag("reck.saved.scout") == 1);
    CHECK(g.character().pearls == 0);
    rest(g, 50);                                       // the sixtieth night is the next chapter's end
    CHECK(g.world().flag("reck.nights") == 60);
    CHECK(fate(g, "scout") == 0);
    CHECK(g.world().flag("reck.mark") == 3);
    rest(g, 40);
    CHECK(fate(g, "grandmother_mo") == 1);              // the hundredth night takes whoever is left
    CHECK(fate(g, "scout") == 0);
    CHECK(g.world().flag("reck.list") == 3);
    CHECK_FALSE(g.objectActive(npc(g, "young_monkey")));
    g.enterMap("water_curtain_cave", "behind_falls"); step(g, 2);
    CHECK_FALSE(g.objectActive(npc(g, "grandmother_mo")));
}

TEST_CASE("the hermit's coin or a patron's letter also buy a name back; a letter brings soldiers and debt") {
    Game g = listed();
    D::character(g).items.push_back({"old_coin", 1, 0}); REQUIRE(g.equip("old_coin"));
    g.enterMap("stone_ferry", "from_scroll"); step(g, 2);
    use(g, "ferryman"); say(g, "hermit's coin"); finish(g);
    CHECK(g.world().flag("reck.saved.young_monkey") == 1);
    CHECK(g.character().count("old_coin") == 0);
    CHECK(g.character().charm[0] != "old_coin"); CHECK(g.character().charm[1] != "old_coin");
    rest(g, 10);
    CHECK(fate(g, "young_monkey") == 0);
    CHECK(g.world().flag("reck.mark") == 2);
    // Old Ape writes to Heaven for the scout
    int infamy = g.world().flag("demons.infamy");
    use(g, "old_ape"); say(g, "Write to Heaven"); finish(g);
    CHECK(g.world().flag("reck.saved.scout") == 1);
    CHECK(g.world().flag("heaven.debt") == 3);
    CHECK(g.world().flag("demons.infamy") == infamy + 15);
    CHECK(g.world().flag("reck.garrison") == 1);
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    CHECK(g.objectActive(npc(g, "garrison_heaven_1")));
    // a second letter to Heaven is not offered
    use(g, "old_ape");
    bool offered = false; for (auto& c : g.choices()) offered |= g.content().text(c.choice->text).find("Write to Heaven") != std::string::npos;
    CHECK_FALSE(offered);
    finish(g);
}

// ---------------------------------------------------------------- the Burning West

TEST_CASE("lava: the crust glows before it flows, a flow is a wall, and whoever is caught in it is burned and thrown clear") {
    Game g = listed();
    REQUIRE(g.enterMap("burning_west", "from_scroll")); step(g, 2);
    CHECK_FALSE(g.objectActive(npc(g, "west_closed")));      // the road is open once the list has come
    int k = npc(g, "flow_1"); REQUIRE(k >= 0);
    auto& o = g.map().objects[k];
    Vec2 mid = o.rect.centre();
    D::enemies(g).clear();
    // wait for a cool moment, then stand in the middle of the flow
    for (int i = 0; i < 800 && g.lavaFlowing(k); i++) step(g, 1);
    REQUIRE_FALSE(g.lavaFlowing(k));
    D::place(g, mid); step(g, 1);
    float hp = g.player().hp, warned = 0;
    for (int i = 0; i < 800 && !g.lavaFlowing(k); i++) { warned = std::max(warned, g.lavaWarning(k)); step(g, 1); }
    REQUIRE(g.lavaFlowing(k));
    step(g, 2);
    CHECK(warned > .8f);
    CHECK(g.player().hp == doctest::Approx(hp - g.maxHealth() * .2f).epsilon(.02));
    CHECK_FALSE(o.rect.contains(g.player().pos));
    CHECK(g.cell((int)(mid.x / 16), (int)(mid.y / 16)) == Cell::Solid);
    // before the Reckoning the clans keep the road closed
    Game h = afterSky();
    REQUIRE(h.enterMap("burning_west", "from_scroll")); step(h, 2);
    CHECK(h.objectActive(npc(h, "west_closed")));
}

TEST_CASE("the Sworn Brother: backing the Widow means beating the Bull, and then something with your face is waiting") {
    Game g = listed();
    REQUIRE(g.enterMap("iron_fan_palace", "door")); step(g, 2);
    use(g, "iron_fan_widow"); say(g, "I agree"); finish(g);
    CHECK(g.world().flag("reck.west") == 2);
    CHECK(count(g, "bull_duel") == 1);
    killGroup(g, "bull_duel"); step(g, 2);
    REQUIRE(g.mode() == Mode::Dialogue);                 // the Bull leaves, the Widow hands over her fan
    finish(g);
    CHECK(g.character().count("plantain_fan") == 1);
    CHECK(g.world().stage("sworn_brother") == "decided");
    CHECK_FALSE(g.objectActive(npc(g, "bull_demon_king")));
    CHECK(g.objectActive(npc(g, "iron_fan_widow")));
    // outside, on the steps
    g.enterMap("burning_west", "from_palace"); step(g, 2);
    REQUIRE(g.mode() == Mode::Dialogue);
    auto said = lines(g);
    CHECK(has(said, "six"));
    CHECK(count(g, "macaque_first") == 1);
    killGroup(g, "macaque_first"); step(g, 2);
    CHECK(g.world().stage("sworn_brother") == "complete");
    CHECK(g.world().flag("reck.burning") == 1);
    CHECK(g.world().flag("reck.mark") == 2);             // the Burning West's end is a chapter's end: the young monkey was next
    CHECK(fate(g, "young_monkey") == 1);
}

TEST_CASE("who listens in the palace depends on infamy; backing the Bull makes Heaven and the sea enemies") {
    Game g = listed(); D::world(g).flags["demons.infamy"] = 30;
    REQUIRE(g.enterMap("iron_fan_palace", "door")); step(g, 2);
    use(g, "bull_demon_king"); CHECK(g.choices().size() <= 1); finish(g);
    CHECK(g.world().flag("reck.west") == 0);
    use(g, "iron_fan_widow");
    bool locked = false; for (auto& c : g.choices()) if (g.content().text(c.choice->text).find("war orders") != std::string::npos) locked = !c.enabled;
    CHECK(locked);
    finish(g);
    // the orders come from the Furnace, after its guards
    REQUIRE(g.enterMap("the_furnace", "door")); step(g, 2);
    CHECK(count(g, "furnace_guards") == 4);
    killGroup(g, "furnace_guards"); step(g, 1);
    CHECK(g.world().stage("the_furnace") == "cleared");
    use(g, "smith_gang"); say(g, "war orders"); finish(g);
    CHECK(g.character().count("furnace_orders") == 1);
    g.enterMap("iron_fan_palace", "door"); step(g, 2);
    use(g, "iron_fan_widow"); say(g, "war orders"); say(g, "I agree"); finish(g);
    CHECK(g.world().flag("reck.west") == 2);

    Game h = listed(); D::world(h).flags["demons.infamy"] = 10;
    REQUIRE(h.enterMap("iron_fan_palace", "door")); step(h, 2);
    use(h, "bull_demon_king"); say(h, "War on Heaven"); finish(h);
    CHECK(h.world().flag("reck.west") == 1);
    CHECK(h.world().flag("heaven.enemy") == 1);
    CHECK(h.world().flag("dragon.enemy") == 1);
    killGroup(h, "fan_duel"); step(h, 2); finish(h);
    CHECK(h.character().count("mixed_iron_cudgel") == 1);

    Game k = listed(); D::world(k).flags["demons.infamy"] = 70;
    REQUIRE(k.enterMap("iron_fan_palace", "door")); step(k, 2);
    use(k, "bull_demon_king"); say(k, "Fight me"); finish(k);
    CHECK(k.world().flag("reck.west") == 2);
    CHECK(count(k, "bull_duel") == 1);
}

TEST_CASE("Banana Leaf Market: a sponsor, the hounds, and the proof that clears the monkey's name") {
    Game g = listed(); D::world(g).flags["demons.infamy"] = 45;
    REQUIRE(g.enterMap("burning_west", "from_scroll")); step(g, 2);
    use(g, "wagoner_ruo"); say(g, "never been"); say(g, "Go to Flower Fruit Mountain"); finish(g);
    CHECK(g.character().count("ruo_account") == 1);
    CHECK(g.world().flag("ruo.safe") == 1);
    CHECK_FALSE(g.objectActive(npc(g, "wagoner_ruo")));
    use(g, "grandfather_jiao"); finish(g);
    CHECK(g.world().flag("west.sponsor") == 0);
    killGroup(g, "ash_hounds"); step(g, 1);
    CHECK(g.world().flag("west.sponsor") == 1);
    use(g, "clan_hunter"); finish(g);
    CHECK(g.character().count("hunters_report") == 1);
    use(g, "grandfather_jiao"); say(g, "I can prove"); say(g, "a witness who lived"); finish(g);
    CHECK(g.world().flag("reck.name_cleared") == 1);
    CHECK(g.world().flag("demons.infamy") == 25);
    CHECK(g.world().stage("six_ears") == "complete");
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    CHECK(g.objectActive(npc(g, "ruo_home")));
}

// ---------------------------------------------------------------- the Burning Night

TEST_CASE("the Burning Night: defend the mountain and Stone Ferry burns; defend the ferry and an unready mountain is overrun") {
    for (int outcome : {1, 2}) {
        CAPTURE(outcome);
        Game g = listed(); auto& w = D::world(g);
        w.flags["reck.burning"] = 1; w.flags["river.catfish.outcome"] = outcome;
        g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
        CHECK(g.world().flag("reck.defended") == 1);
        CHECK(count(g, "burning_night") == 5);
        killGroup(g, "burning_night"); step(g, 1);
        CHECK(g.world().flag("reck.burning") == 3);
        CHECK(fate(g, "bixi") == 2);
        CHECK(fate(g, "elder_qiao") == (outcome == 2 ? 1 : 0));     // the one the player helped less
        CHECK(fate(g, "widow_lan") == (outcome == 2 ? 0 : 1));
        g.enterMap("stone_ferry", "from_scroll"); step(g, 2);
        CHECK(count(g, "burning_night") == 0);
        CHECK_FALSE(g.objectActive(npc(g, "merchant_bixi")));
    }
    // the ferry instead: the mountain falls, Old Whisker is taken
    Game g = listed(); auto& w = D::world(g);
    w.flags["reck.burning"] = 1; w.flags["river.catfish.outcome"] = 2;
    g.enterMap("stone_ferry", "from_scroll"); step(g, 2);
    CHECK(g.world().flag("reck.defended") == 2);
    CHECK(count(g, "burning_night") == 5);
    killGroup(g, "burning_night"); step(g, 1);
    CHECK(g.world().flag("reck.mountain_overrun") == 1);
    CHECK(fate(g, "old_whisker") == 3);
    CHECK(fate(g, "bixi") == 0);
    g.enterMap("water_curtain_cave", "behind_falls"); step(g, 2);
    CHECK_FALSE(g.objectActive(npc(g, "whisker_guard")));
    // ...unless it was made ready: a watchtower holds it
    Game h = listed(); auto& v = D::world(h);
    v.flags["reck.burning"] = 1; v.flags["reck.watchtower"] = 1;
    h.enterMap("stone_ferry", "from_scroll"); step(h, 2);
    killGroup(h, "burning_night"); step(h, 1);
    CHECK(h.world().flag("reck.mountain_overrun") == 0);
    CHECK(h.world().flag("reck.mountain_held") == 1);
    // falling in the fight does not decide the night: it waits
    Game k = listed(); D::world(k).flags["reck.burning"] = 1;
    k.enterMap("flower_fruit_mountain", "from_scroll"); step(k, 2);
    D::player(k).hp = 1; D::player(k).mercy = 0; D::hit(k, "clan_cleave", k.player().pos + Vec2{10, 0});
    for (int i = 0; i < 600 && k.player().state == Player::Dead; i++) k.update({});
    step(k, 2);
    CHECK(k.world().flag("reck.burning") == 2);
    k.enterMap("flower_fruit_mountain", "from_scroll"); step(k, 2);
    CHECK(count(k, "burning_night") == 5);
}

// ---------------------------------------------------------------- the Yellow Plains

TEST_CASE("the column on the canal, and the siege of Millet Cross") {
    Game g = listed();
    g.enterMap("cracked_plain", "from_scroll"); step(g, 2);
    CHECK(g.world().flag("siege.state") == 1);
    CHECK(g.world().flag("siege.kind") == 1);
    CHECK(count(g, "siege_bandits") == 5);
    CHECK(g.objectActive(npc(g, "siege_gate_1")));
    use(g, "headman_wu"); say(g, "Everyone"); finish(g);
    CHECK(g.world().flag("reck.refugees") == 1);
    CHECK_FALSE(g.objectActive(npc(g, "headman_wu")));
    killGroup(g, "siege_bandits"); step(g, 1);
    CHECK(g.world().flag("siege.state") == 2);
    CHECK_FALSE(g.objectActive(npc(g, "siege_gate_1")));
    use(g, "auntie_sui"); finish(g);
    CHECK(g.character().count("sui_account") == 1);
    // peaches are dearer everywhere with four thousand more mouths
    bool doubled = false;
    for (auto& s : g.content().shops.at("banana_market").stock) if (s.item == "peach" && g.test(s.conditions)) doubled = s.price == 40;
    CHECK(doubled);
    // a heavily indebted mountain is besieged by Heaven's tax soldiers instead
    Game h = listed(); D::world(h).flags["heaven.debt"] = 5;
    h.enterMap("cracked_plain", "from_scroll"); step(h, 2);
    CHECK(h.world().flag("siege.kind") == 2);
    CHECK(count(h, "siege_magistrate") == 4);
}

TEST_CASE("the Register of Death: bargain, trick or fight, and each ends the list") {
    // the way in: Clerk Lu's writ gets past Ox-Head and Horse-Face
    Game g = listed();
    g.enterMap("cracked_plain", "from_scroll"); step(g, 2);
    REQUIRE(g.objectActive(npc(g, "to_graves")));
    g.enterMap("ten_thousand_graves", "from_plain"); step(g, 2);
    CHECK(g.world().stage("register_of_death") == "graves");
    use(g, "clerk_lu"); say(g, "get to the Judge"); say(g, "Show me"); finish(g);
    CHECK(g.character().count("underworld_writ") == 1);
    CHECK(g.world().flag("lu.help") == 1);
    g.enterMap("gate_of_shadows", "door"); step(g, 2);
    CHECK(g.objectActive(npc(g, "shadow_line")));
    use(g, "ox_head"); finish(g);
    CHECK(g.world().flag("gate.passed") == 1);
    CHECK_FALSE(g.objectActive(npc(g, "shadow_line")));
    // the trick: Lu is erased, the names stay struck
    use(g, "judge_cui"); say(g, "Red end"); finish(g);
    CHECK(g.world().flag("reck.register") == 3);
    CHECK(fate(g, "lu") == 1);
    CHECK(g.world().flag("reck.list") == 2);
    CHECK(g.world().stage("hundred_nights") == "settled");
    rest(g, 10);
    CHECK(fate(g, "young_monkey") == 0);

    // the bargain: someone else goes in their place
    Game h = listed(); D::world(h).flags["gate.passed"] = 1;
    h.enterMap("gate_of_shadows", "door"); step(h, 2);
    use(h, "judge_cui");
    bool trick = false; for (auto& c : h.choices()) if (h.content().text(c.choice->text).find("Red end") != std::string::npos) trick = c.enabled;
    CHECK_FALSE(trick);
    say(h, "What would you take");
    for (auto& c : h.choices()) CHECK(h.content().text(c.choice->text).find("hermit") == std::string::npos);   // never met him
    finish(h); D::world(h).flags["travel.met_hermit"] = 1; use(h, "judge_cui");
    say(h, "What would you take"); say(h, "Take the hermit"); finish(h);
    CHECK(h.world().flag("reck.register") == 2);
    CHECK(fate(h, "hermit") == 1);
    h.enterMap("hermit_clearing", "from_scroll"); step(h, 2);
    CHECK_FALSE(h.objectActive(npc(h, "hermit")));

    // the fight: the Register burns, and a besieged Millet Cross loses its witness
    Game k = listed(); D::world(k).flags["gate.passed"] = 1; D::world(k).flags["siege.state"] = 1;
    k.enterMap("gate_of_shadows", "door"); step(k, 2);
    use(k, "judge_cui"); say(k, "burn your Register"); finish(k);
    CHECK(count(k, "judge") == 1);
    killGroup(k, "judge"); step(k, 1);
    CHECK(k.world().flag("reck.register") == 1);
    CHECK(k.world().flag("reck.list") == 2);
    CHECK(fate(k, "auntie_sui") == 1);
    k.enterMap("cracked_plain", "from_scroll"); step(k, 2);
    CHECK(count(k, "") >= 4);            // the dead walk the plain
}

// ---------------------------------------------------------------- the mirror

TEST_CASE("the Macaque copies the monkey: his staff's weight, where it stands, which way it dodges, and its powers") {
    Game g = arena();
    auto& c = D::character(g);
    c.items.push_back({"star_iron_staff", 1, 0}); c.weapon = "star_iron_staff";
    float heavy = g.mirrorPower();
    c.weapon = "";
    CHECK(g.mirrorPower() < heavy);
    // the recorder: dodging left past an enemy, at range
    Enemy* e = g.spawn("clan_warrior", g.player().pos + Vec2{40, 0});
    REQUIRE(e); e->state = Enemy::Chase;
    for (int i = 0; i < 6; i++) {
        Input in; in.dodge = true; in.move = {0, -1}; in.aim = {1, 0};
        step(g, 1, in); step(g, 40);
        Input hit; hit.light = true; hit.aim = {1, 0}; step(g, 1, hit); step(g, 30);
        D::place(g, e->pos - Vec2{40, 0}); D::player(g).hp = g.maxHealth();
    }
    CHECK(g.world().flag("rec.dodges") >= 5);
    CHECK(g.world().flag("rec.dodge_left") >= 3);
    CHECK(g.world().flag("rec.dodge_left") > g.world().flag("rec.dodge_right"));
    CHECK(g.world().flag("rec.light") >= 5);
    CHECK(g.world().flag("rec.range_n") >= 5);
    auto& mac = g.content().enemies.at("six_eared_macaque");
    float keep = g.mirrorDistance(mac);
    CHECK(keep >= 18); CHECK(keep <= 56);
    // without the cloud, he never uses the cloud
    D::world(g).powers.erase("cloud"); D::world(g).powers.erase("growing_staff");
    D::enemies(g).clear();
    Enemy* m = g.spawn("six_eared_macaque", g.player().pos + Vec2{90, 0});
    REQUIRE(m); m->state = Enemy::Chase;
    bool cloud = false, grow = false;
    for (int i = 0; i < 1800; i++) {
        D::player(g).hp = g.maxHealth();
        step(g, 1);
        if (m->state == Enemy::Attack) { cloud |= m->attack->id == "mac_cloud"; grow |= m->attack->id == "mac_grow"; }
    }
    CHECK_FALSE(cloud); CHECK_FALSE(grow);
}

// ---------------------------------------------------------------- the last stand

// Ready for the finale: both regions done.
static Game finale(uint64_t seed = 29) {
    Game g = listed(seed); auto& w = D::world(g);
    w.stages["sworn_brother"] = "complete"; w.stages["register_of_death"] = "complete";
    w.flags["reck.list"] = 2; w.flags["reck.burning"] = 3;
    return g;
}
static void drum(Game& g, const char* stand, const char* main) {
    if (g.map().id != "flower_fruit_mountain") { g.enterMap("flower_fruit_mountain", "from_cave"); step(g, 2); }
    use(g, "war_drum");
    if (stand) say(g, stand);
    say(g, main); finish(g); step(g, 3);
}

TEST_CASE("the last stand: the forces that come follow from the player's choices, and a weak place falls") {
    Game g = finale(); auto& w = D::world(g);
    w.flags["reck.register"] = 1;       // the Register burned: the Underworld comes
    w.flags["reck.west"] = 2;           // the Bull went to the Macaque: so do the clans
    w.flags["reck.refugees"] = 2;       // fighters only: +2
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    CHECK(g.world().stage("last_stand") == "wave1");
    CHECK(g.world().flag("finale.force1") == 2);
    CHECK(g.world().flag("finale.force2") == 3);
    int allies = g.world().flag("finale.allies");
    CHECK(allies == 3);                 // the column's fighters and the Widow
    // wave one: stand at the falls, the main body to the hall; the cave gets only the rest
    drum(g, "waterfall", "great hall");
    CHECK(g.world().flag("finale.fighting") == 1);
    CHECK(g.world().flag("finale.str") == 3);
    CHECK(count(g, "finale_wave") == 6);
    CHECK(g.player().pos.y < 20 * 16);
    CHECK_FALSE(g.objectActive(npc(g, "to_scroll")));          // nobody leaves in the middle of a wave
    killGroup(g, "finale_wave"); step(g, 1);
    CHECK(g.world().flag("finale.fighting") == 0);
    CHECK(g.world().flag("finale.wave") == 2);
    CHECK(fate(g, "old_ape") == 0);                            // the hall held: 3 against 3
    CHECK(fate(g, "grandmother_mo") == 1);                     // the cave did not: 3 against 6
    CHECK(g.world().flag("finale.allies") == allies - 2);
    CHECK(g.objectActive(npc(g, "to_scroll")));
    // wave two, the clans: everyone in the hall with the monkey
    drum(g, "great hall", "great hall");
    CHECK(count(g, "finale_wave") == 6);
    killGroup(g, "finale_wave"); step(g, 1);
    CHECK(fate(g, "scout") == 1);                              // the falls fell
    CHECK(g.world().flag("finale.wave") == 3);
    // wave three: the Macaque in the cave
    drum(g, nullptr, "great hall");
    CHECK(g.map().id == "water_curtain_cave");
    CHECK(count(g, "finale_wave") == 1);
    killGroup(g, "finale_wave"); step(g, 2);
    CHECK(g.world().stage("last_stand") == "complete");
    CHECK(fate(g, "old_ape") == 1);                            // nobody was left to hold the hall
    REQUIRE(g.mode() == Mode::Dialogue);
    auto said = lines(g);
    CHECK(has(said, "Old Ape's letters"));
    CHECK(has(said, "spear by the south path"));
    CHECK(has(said, "place by the stone chair stays empty"));
    CHECK(has(said, "Register of Death is ash"));
    CHECK(has(said, "free king"));
    CHECK_FALSE(has(said, "vassal"));
    CHECK(g.world().flag("epilogue.seen") == 1);
}

TEST_CASE("the last stand with friends: a strong mountain holds everywhere, and the vassal's epilogue") {
    Game g = finale(); auto& w = D::world(g);
    w.flags["reck.register"] = 2; w.flags["reck.west"] = 3; w.flags["reck.refugees"] = 1; w.flags["reck.garrison"] = 1;
    w.flags["heaven.debt"] = 7; w.flags["siege.state"] = 2; w.flags["reck.watchtower"] = 1;
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    CHECK(g.world().flag("finale.force1") == 1);                  // nobody but raiders comes
    CHECK(g.world().flag("finale.allies") >= 12);
    drum(g, "cave", "waterfall"); killGroup(g, "finale_wave"); step(g, 1);
    drum(g, "waterfall", "great hall"); killGroup(g, "finale_wave"); step(g, 1);
    drum(g, nullptr, "waterfall"); killGroup(g, "finale_wave"); step(g, 2);
    for (auto who : {"old_ape", "grandmother_mo", "scout"}) CHECK(fate(g, who) == 0);
    auto said = lines(g);
    CHECK(has(said, "Heaven's vassal king"));
    CHECK(has(said, "Four thousand"));
    CHECK(has(said, "Burning West burned"));
}

TEST_CASE("falling in a wave loses that place, and the Macaque waits to be fought again") {
    Game g = finale(); D::world(g).flags["reck.register"] = 3;
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    drum(g, "waterfall", "cave");
    auto die = [&] {
        D::player(g).hp = 1; D::player(g).mercy = 0; D::hit(g, "clan_cleave", g.player().pos + Vec2{10, 0});
        for (int i = 0; i < 600 && g.player().state == Player::Dead; i++) g.update({});
        step(g, 2);
    };
    die();
    CHECK(fate(g, "scout") == 1);
    CHECK(g.world().flag("finale.wave") == 2);
    CHECK(g.world().flag("finale.fighting") == 0);
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    drum(g, "great hall", "great hall"); killGroup(g, "finale_wave"); step(g, 1);
    drum(g, nullptr, "great hall");
    bool ascendant = false; g.enemies().each([&](const Enemy& e) { ascendant |= e.def->id == "macaque_ascendant"; });
    CHECK(ascendant);                                              // the tricked Underworld's strength went to him
    die();
    CHECK(g.world().flag("finale.wave") == 3);
    g.enterMap("flower_fruit_mountain", "from_scroll"); step(g, 2);
    drum(g, nullptr, "great hall");
    CHECK(count(g, "finale_wave") >= 1);
}

// ---------------------------------------------------------------- maps and fights

TEST_CASE("the Reckoning's maps keep their promises and a tick stays far below 4 ms") {
    for (auto [map, entry] : {std::pair{"burning_west", "from_scroll"}, {"iron_fan_palace", "door"}, {"the_furnace", "door"}, {"ten_thousand_graves", "from_plain"},
                              {"gate_of_shadows", "door"}, {"ambush_ash", "start"}}) {
        CAPTURE(map);
        Game g = listed();
        REQUIRE(g.enterMap(map, entry));
        step(g, 2);
        auto t0 = std::chrono::steady_clock::now();
        step(g, 300);
        double ms = std::chrono::duration<double, std::milli>(std::chrono::steady_clock::now() - t0).count() / 300;
        CHECK(ms < 4);
    }
}

static int timeouts = 0;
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
// The Reckoning's gear: the Cloud Market's staff, upgraded twice, and the market's fire-rat cloak, at level 15.
static bool fight(const char* foe, uint64_t seed, int mistakes, int level, int count, float* left) {
    Game g = hall(seed);
    auto& c = D::character(g);
    c.level = level; c.vitality = (level - 1) / 2; c.strength = level / 2;
    c.items.push_back({"star_iron_staff", 1, 2}); c.weapon = "star_iron_staff";
    c.items.push_back({"ash_cloak", 1, 1}); c.armor = "ash_cloak";
    D::world(g).powers.insert("growing_staff"); D::world(g).powers.insert("cloud");
    D::player(g).hp = g.maxHealth();
    for (int k = 0; k < count; k++) g.spawn(foe, g.player().pos + Vec2{60, k * 30.f - (count - 1) * 15.f});
    Bot b{mistakes};
    float low = 1;
    for (int i = 0; i < 60 * 240; i++) {
        g.update(b.think(g));
        low = std::min(low, g.player().hp / g.maxHealth());
        if (g.player().state == Player::Dead) return false;
        if (g.mode() != Mode::Exploring) return false;
        if (!b.target(g)) { if (left) *left = low; return true; }
    }
    timeouts++;
    return false;
}
static void fights(std::initializer_list<std::pair<std::string, int>> foes, int level, bool boss) {
    for (auto& [name, n] : foes) {
        const char* foe = name.c_str();
        CAPTURE(foe);
        int careful = 0, careless = 0; float left = 0, sum = 0; timeouts = 0;
        for (uint64_t s = 1; s <= 10; s++) { if (fight(foe, s, 0, level, n, &left)) { careful++; sum += left; } careless += fight(foe, s, 1, level, n, nullptr); }
        MESSAGE(name << " x" << n << ", level " << level << ": careful play wins " << careful << "/10 (" << (careful ? (int)(sum / careful * 100) : 0) << "% health at the lowest); never dodging " << careless << "/10; " << timeouts << " ran out of time");
        CHECK(careful >= 8);
        if (boss) CHECK(careless <= 2);
    }
}
TEST_CASE("the Reckoning's soldiers and beasts can be beaten") { fights({{"clan_warrior", 2}, {"fire_imp", 2}, {"cinder_hound", 2}, {"risen_dead", 2}, {"grave_wisp", 2}, {"plains_bandit", 2}}, 15, false); }
TEST_CASE("the Reckoning's elites can be beaten") { fights({{"bull_guard", 1}, {"ox_head", 1}, {"horse_face", 1}, {"macaque_shade", 1}}, 15, false); }
TEST_CASE("the Bull Demon King can be beaten") { fights({{"bull_demon_king", 1}}, 16, true); }
TEST_CASE("the Iron Fan Widow can be beaten at home") { fights({{"iron_fan_princess", 1}}, 16, true); }
TEST_CASE("Judge Cui can be beaten") { fights({{"judge_cui", 1}}, 17, true); }
TEST_CASE("the Six-Eared Macaque can be beaten") { fights({{"six_eared_macaque", 1}}, 18, true); }
TEST_CASE("the Unwritten Macaque can be beaten") { fights({{"macaque_ascendant", 1}}, 18, true); }

TEST_CASE("the Gate of Shadows can be walked into from the graves") {
    Game g = listed();
    g.enterMap("ten_thousand_graves", "from_gate"); step(g, 1);
    D::enemies(g).clear();
    Input north; north.move = {0, -1};
    for (int i = 0; i < 300 && g.map().id == "ten_thousand_graves"; i++) g.update(north);
    CHECK(g.map().id == "gate_of_shadows");
}
