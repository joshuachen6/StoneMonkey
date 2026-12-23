// Task 7 of docs/work_plan.md: side content makes boss fights easier, through a boss's weakness or an ally.
#include "helpers.h"

namespace {

Vec2 tile(float x, float y) { return {x * 16 + 8, y * 16 + 14}; }

// Makes a list of conditions hold, as playing the side content that they ask for would.
void earn(Game& g, const Conditions& cs) {
    for (auto& c : cs) {
        if (c.kind == Condition::Flag) D::world(g).flags[c.id] = std::max(c.value, 1);
        else if (c.kind == Condition::Stage) D::world(g).stages[c.id] = c.stage;
        else FAIL("a weakness or ally condition the test cannot meet: " << c.id);
    }
    REQUIRE(g.test(cs));
}

// The Thunder Hall, emptied and sealed: one closed room for every boss, so that a weakness is the only difference.
Game arena(uint64_t seed, const Conditions* earned) {
    Game g(content(), nullptr, seed);
    g.newGame(); D::dialogue(g);
    D::world(g).flags["sky.general.beaten"] = 1;
    if (earned) earn(g, *earned);
    g.enterMap("thunder_hall", "from_ministry");
    for (auto& o : D::map(g).objects) if (o.type == "exit") o.type = "sealed";
    auto& m = D::map(g);                       // and the doorway walled up: the bot walks straight, and must not end up outside the room
    for (int x = 19; x <= 20; x++) for (int y = 22; y < m.height; y++) m.collision[y * m.width + x] = Cell::Solid;
    D::enemies(g).clear();
    D::place(g, tile(20, 13)); g.update({}); g.takeEvents();
    return g;
}

struct Outcome { bool won = false; float low = 0; int allyHits = 0, allyStruck = 0; bool allyJoined = false; float bossLeft = 1; };

// "Careful play" in the fight tests: the bot that never dodges late.
constexpr int CAREFUL = 0, SEEDS = 20;

// The Half setup of a main boss; an optional boss (task 8) has none, and is fought with its region's arrival setup.
const nlohmann::json& setupFor(const std::string& boss) {
    static const std::map<std::string, std::string> optional{{"tuolong", "black_water_mouth"}, {"green_ox", "tushita_palace"}};
    auto it = optional.find(boss);
    return it == optional.end() ? bossSetup(boss, "half") : arrival(it->second);
}

// One fight with the boss's Half setup. stand: the player does nothing at all. unearned: conditions to take away again,
// where the setup's side quests would have met them. Without peaches the bot cannot heal, so its lowest health shows how
// hard the boss hit (it eats one below 45 health, which would hide that).
Outcome fight(const std::string& boss, uint64_t seed, const Conditions* earned, bool stand = false, const Conditions* unearned = nullptr, bool peaches = true) {
    Game g = arena(seed, earned);
    equip(g, setupFor(boss));
    if (unearned) for (auto& c : *unearned) { D::world(g).flags.erase(c.id); D::world(g).stages.erase(c.id); }
    if (unearned && !unearned->empty()) REQUIRE(!g.test(*unearned));
    if (!peaches) { auto& it = D::character(g).items; it.erase(std::remove_if(it.begin(), it.end(), [](const ItemStack& i) { return i.id == "peach"; }), it.end()); }
    REQUIRE(g.spawn(boss, g.player().pos + Vec2{60, 0}));
    Bot b{CAREFUL};
    Outcome o; o.low = 1;
    for (int i = 0; i < 60 * 240; i++) {
        g.update(stand ? Input{} : b.think(g));
        for (auto& e : g.takeEvents()) { o.allyHits += e.type == "ally_hit"; o.allyStruck += e.type == "ally_struck"; o.allyJoined |= e.type == "ally_joined"; }
        o.low = std::min(o.low, g.player().hp / g.maxHealth());
        if (g.player().state == Player::Dead) {
            g.enemies().each([&](const Enemy& e) { if (e.def->id == boss) o.bossLeft = e.hp / e.def->hp; });
            o.low = 0; return o;
        }
        if (!b.target(g)) { o.won = true; o.bossLeft = 0; return o; }
    }
    o.low = 0;
    return o;
}

// The careful bot's lowest health over SEEDS fights without peaches, as a share of the most it can have: the lowest of
// all of them (a lost fight is 0), and the average.
struct Lowest { int worst = 100, average = 0, won = 0; };
Lowest lowest(const std::string& boss, const Conditions* earned, const Conditions* unearned) {
    Lowest l; float sum = 0, least = 1;
    for (uint64_t s = 1; s <= SEEDS; s++) { auto o = fight(boss, s, earned, false, unearned, false); sum += o.low; l.won += o.won; least = std::min(least, o.low); }
    l.worst = (int)std::lround(least * 100); l.average = (int)std::lround(sum * 100 / SEEDS);
    return l;
}

// A weakness raises the careful bot's lowest health by at least 15 points. Where that health is already above 85%, there
// is no room for 15 points: the weakness must then not lower it (reported in task 7; the boss is too easy for careful play).
void weaknesses(std::initializer_list<const char*> bosses) {
    for (std::string boss : bosses) {
        CAPTURE(boss);
        auto& d = content().enemies.at(boss);
        REQUIRE(!d.weaknesses.empty());
        Conditions all;
        for (auto& w : d.weaknesses) all.insert(all.end(), w.conditions.begin(), w.conditions.end());
        auto before = lowest(boss, nullptr, &all), after = lowest(boss, &all, nullptr);
        MESSAGE(boss << ": careful play's lowest health " << before.worst << "% without the weakness, " << after.worst << "% with it (on average "
                     << before.average << "% and " << after.average << "%; won " << before.won << " and " << after.won << " of " << SEEDS << ")");
        if (before.worst > 85) CHECK(after.worst >= before.worst);
        else CHECK(after.worst - before.worst >= 15);
        CHECK(after.won >= before.won);
    }
}

}  // namespace

TEST_CASE("every main boss has a weakness found in side content") {
    auto j = nlohmann::json::parse(std::ifstream(std::string(SM_SOURCE_DIR) + "/tests/side_quests.json"));
    for (auto& b : j["bosses"]) {
        std::string boss = b["boss"];
        CAPTURE(boss);
        CHECK(!content().enemies.at(boss).weaknesses.empty());
    }
}

TEST_CASE("a weakness takes away what it says, and only while its condition holds") {
    for (auto& [id, d] : content().enemies) for (auto& w : d.weaknesses) {
        CAPTURE(id);
        Game plain = arena(1, nullptr), weak = arena(1, &w.conditions);
        auto* a = plain.spawn(id, plain.player().pos + Vec2{60, 0});
        auto* b = weak.spawn(id, weak.player().pos + Vec2{60, 0});
        REQUIRE(a); REQUIRE(b);
        CHECK(a->weakWithout.empty()); CHECK(a->weakDamage == 1);
        for (auto& x : w.without) CHECK(b->weakWithout.count(x));
        CHECK(b->weakDamage <= w.damage);
        // and it never uses a move it lacks, over a long fight
        Bot bot{0};
        for (int i = 0; i < 60 * 60 && weak.player().state != Player::Dead; i++) {
            weak.update(bot.think(weak));
            for (auto& e : weak.takeEvents()) if (e.type == "enemy_windup") CHECK(!b->weakWithout.count(e.id));
            if (!bot.target(weak)) break;
        }
    }
}

TEST_CASE("the river's and the ridge's weaknesses help") { weaknesses({"catfish_demon", "catfish_deceived", "bone_lady"}); }
TEST_CASE("the sea's weaknesses help") { weaknesses({"ghost_admiral", "vault_warden"}); }
TEST_CASE("the sky's weaknesses help") { weaknesses({"thunder_general", "erlang_shen"}); }
TEST_CASE("the Burning West's weaknesses help") { weaknesses({"bull_demon_king", "iron_fan_princess"}); }
TEST_CASE("the Reckoning's last weaknesses help") { weaknesses({"judge_cui", "six_eared_macaque", "macaque_ascendant"}); }
TEST_CASE("Black Water Mouth's weakness helps") { weaknesses({"tuolong"}); }

TEST_CASE("every boss with a weakness is measured") {
    std::set<std::string> measured{"catfish_demon", "catfish_deceived", "bone_lady", "ghost_admiral", "vault_warden", "thunder_general", "erlang_shen",
                                   "bull_demon_king", "iron_fan_princess", "judge_cui", "six_eared_macaque", "macaque_ascendant", "tuolong"};
    for (auto& [id, d] : content().enemies) if (!d.weaknesses.empty()) { CAPTURE(id); CHECK(measured.count(id)); }
}

TEST_CASE("an earned ally joins the boss fight, helps, and cannot win it alone") {
    for (auto& a : content().allies) {
        for (auto& boss : a.bosses) {
            CAPTURE(a.id); CAPTURE(boss);
            int won = 0, hits = 0, struck = 0, joined = 0;
            for (uint64_t s = 1; s <= 10; s++) { auto o = fight(boss, s, &a.conditions); won += o.won; hits += o.allyHits; struck += o.allyStruck; joined += o.allyJoined; }
            CHECK(joined == 10);
            CHECK(hits > 0);
            CHECK(struck > 0);   // the boss turns on the ally now and then
            CHECK(won >= 8);
            // the player stands still: the boss still wins, every time
            int bossWon = 0; float left = 0;
            for (uint64_t s = 1; s <= 10; s++) { auto o = fight(boss, s, &a.conditions, true); bossWon += !o.won; left += o.bossLeft; }
            MESSAGE(a.id << " against " << boss << ": careful play wins " << won << "/10, " << hits / 10 << " ally blows and " << struck / 10 << " blows drawn a fight; standing still the boss wins " << bossWon << "/10 with " << (int)(left * 10) << "% health left");
            CHECK(bossWon == 10);
            // no condition, no ally
            Game g = arena(1, nullptr);
            g.spawn(boss, g.player().pos + Vec2{60, 0});
            step(g, 120);
            CHECK(g.ally() == nullptr);
        }
    }
}
