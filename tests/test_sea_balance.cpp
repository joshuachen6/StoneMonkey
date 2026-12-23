// Task 9 of docs/work_plan.md: every enemy of the Upper Sea and the Deep Sea, fought in its own map, in its usual group,
// with the expected setup on arriving in its region (tests/setups.json), by careful play and by a bot that never dodges.
#include "story.h"

namespace {

// One fight: the groups of a map, as the map places them, all at once.
struct Fight {
    const char* name; const char* map; const char* entry; std::vector<std::string> groups; const char* region;
    const char* kind;      // minions, elite, admiral, warden: which row of the targets it answers to; boss: an optional boss, held to the admiral's row
};

const std::vector<Fight>& fights() {
    static const std::vector<Fight> f{
        {"the arch raiders", "upper_sea", "tide_stairs", {"arch"}, "upper_sea", "minions"},
        {"the road raiders", "upper_sea", "tide_stairs", {"road_raiders"}, "upper_sea", "minions"},
        {"the hull gate", "upper_sea", "tide_stairs", {"hull_gate"}, "upper_sea", "minions"},
        {"the wreck row", "upper_sea", "tide_stairs", {"wreck_row"}, "upper_sea", "minions"},
        {"the collector", "upper_sea", "tide_stairs", {"collector"}, "upper_sea", "elite"},
        {"the Ghost Admiral", "upper_sea", "tide_stairs", {"ghost_admiral"}, "upper_sea", "admiral"},
        {"the trench entry", "deep_sea", "from_upper_sea", {"trench_entry"}, "deep_sea", "minions"},
        {"the north-west ruins", "deep_sea", "from_upper_sea", {"nw_ruins"}, "deep_sea", "minions"},
        {"the court sentries", "deep_sea", "from_upper_sea", {"court_sentries"}, "deep_sea", "minions"},
        {"the avenue guards", "deep_sea", "from_upper_sea", {"avenue_guards"}, "deep_sea", "elite"},
        {"the trench ruins and their chief", "deep_sea", "from_upper_sea", {"trench_ruins"}, "deep_sea", "elite"},
        {"the sluice raiders and their chief", "deep_sea", "from_upper_sea", {"sluice_raiders"}, "deep_sea", "elite"},
        {"General Yin", "deep_sea", "from_upper_sea", {"general_duel"}, "deep_sea", "elite"},
        {"the Vault Warden", "treasury", "from_palace", {"vault_warden"}, "deep_sea", "warden"},
        {"Tuolong", "black_water_mouth", "from_trench", {"tuolong"}, "black_water_mouth", "boss"},
    };
    return f;
}

struct Result { bool won = false, died = false; float low = 0; };

// The Ghost Admiral is fought on his deck, once the player raises the staff to him. The test measures him alone, as after
// the muster roll is read: his crew are minions, and tests/test_sea.cpp fights them with him.
Result deck(Game& g, int mistakes) {
    D::place(g, {73 * 16 + 8, 110 * 16 + 14}); step(g, 1);
    REQUIRE(g.mode() == Mode::Dialogue);
    say(g, "Raise the staff"); step(g, 1);
    D::player(g).hp = g.maxHealth(); D::player(g).stamina = g.maxStamina();
    Bot b{mistakes};
    Result r; r.low = 1;
    for (int t = 0; t < 60 * 360; t++) {
        g.update(b.think(g));
        r.low = std::min(r.low, g.player().hp / g.maxHealth());
        if (g.player().state == Player::Dead) { r.low = 0; r.died = true; return r; }
        if (g.world().flag("sea.fleet.outcome")) { r.won = true; return r; }
    }
    r.low = 0;
    return r;
}

Result fight(const Fight& f, uint64_t seed, int mistakes, const nlohmann::json& setup, const char* difficulty = "normal") {
    Game g(content(), nullptr, seed);
    g.newGame(); D::dialogue(g);
    g.setDifficulty(difficulty);
    auto& w = D::world(g);
    w.stages["stolen_river"] = "complete"; w.flags["river.catfish.outcome"] = 1; w.flags["sea.entered"] = 1;
    equip(g, setup);
    REQUIRE(g.enterMap(f.map, f.entry));
    step(g, 1);
    if (std::string(f.kind) == "admiral") { D::world(g).flags["sea.fleet.roll_read"] = 1; g.enterMap(f.map, f.entry); step(g, 1); return deck(g, mistakes); }
    D::enemies(g).clear();
    for (auto& o : D::map(g).objects) if (o.type == "npc") o.type = "gone";   // bystanders: the bot walks straight, and would stand stuck behind one
    Vec2 centre{}; int n = 0;
    for (auto& o : D::map(g).objects)
        if (o.type == "enemy" && std::find(f.groups.begin(), f.groups.end(), o.group) != f.groups.end()) {
            REQUIRE(g.spawn(o.enemy, o.rect.centre(), o.id, o.group)); centre = centre + o.rect.centre(); n++;
        }
    REQUIRE(n > 0);
    centre = centre * (1.f / n);
    // the player starts on open ground about six tiles from the group's middle
    auto& m = D::map(g);
    Vec2 start = centre; float best = 1e9f;
    for (int a = 0; a < 32; a++) for (float r : {96.f, 112.f, 80.f, 128.f}) {
        Vec2 p = centre + Vec2{std::cos(a * 0.19635f), std::sin(a * 0.19635f)} * r;
        bool open = true;
        for (int dx = -1; dx <= 1; dx++) for (int dy = -1; dy <= 1; dy++) open &= m.at((int)(p.x / 16) + dx, (int)(p.y / 16) + dy) == Cell::Open;
        for (float k = 0; k <= 1 && open; k += .05f) { Vec2 q = p + (centre - p) * k; open &= m.at((int)(q.x / 16), (int)(q.y / 16)) == Cell::Open; }   // and a straight walk to it
        float score = r + a * .01f;
        if (open && score < best) { best = score; start = p; }
    }
    REQUIRE(best < 1e8f);
    D::place(g, start);
    D::player(g).hp = g.maxHealth(); D::player(g).stamina = g.maxStamina();
    Bot b{mistakes};
    Result r; r.low = 1;
    for (int i = 0; i < 60 * 360; i++) {   // six minutes: a long fight at Easy, where enemies rest longer, is not a lost one
        g.update(b.think(g));
        r.low = std::min(r.low, g.player().hp / g.maxHealth());
        if (g.player().state == Player::Dead) { r.low = 0; r.died = true; return r; }
        int alive = 0; g.enemies().each([&](const Enemy& e) { alive += e.hp > 0; });
        if (!alive) { r.won = true; return r; }
    }
    r.low = 0;   // ran out of time
    return r;
}

// Careful play and a bot that never dodges, over n seeds; the careful bot's lowest health is averaged over every fight, a lost
// one counting 0. A fight that runs out of time counts as lost. SEEDS in the environment measures with more seeds, to tune by.
struct Tally { int careful = 0, careless = 0, low = 0, timeouts = 0, n = 10; };
Tally measure(const Fight& f, const nlohmann::json& setup, const char* difficulty = "normal", bool careless = true) {
    Tally t; t.n = getenv("SEEDS") ? atoi(getenv("SEEDS")) : 10; float sum = 0;
    for (uint64_t s = 1; s <= (uint64_t)t.n; s++) {
        auto c = fight(f, s, 0, setup, difficulty); t.careful += c.won; sum += c.low; t.timeouts += !c.won && !c.died;
        if (!careless) continue;
        auto d = fight(f, s, 1, setup, difficulty); t.careless += d.won; t.timeouts += !d.won && !d.died;
    }
    t.low = (int)std::lround(sum * 100 / t.n);
    return t;
}
float tenths(int won, const Tally& t) { return won * 10.f / t.n; }   // out of 10, whatever the number of seeds

// The end-of-game player: the Reckoning's arrival setup, with its staff and armor at +3 at least.
nlohmann::json lateGear() {
    nlohmann::json s = arrival("reckoning");
    s["weapon_upgrade"] = std::max(3, s["weapon_upgrade"].get<int>()); s["armor_upgrade"] = std::max(3, s["armor_upgrade"].get<int>());
    return s;
}
const Fight& named(const std::string& name) {
    for (auto& f : fights()) if (f.name == name) return f;
    FAIL("no such fight: " << name);
    return fights()[0];
}

// The targets of task 9, at Normal with the expected setup on arrival; and at Easy, careful play wins 9 of 10 at least.
int check(const char* name) {
    auto& f = named(name);
    CAPTURE(f.name);
    auto& setup = arrival(f.region);
    auto t = measure(f, setup);
    MESSAGE(std::string(f.name) << ", level " << setup["level"] << ": careful play wins " << t.careful << "/" << t.n << ", lowest health " << t.low
                   << "% on average; never dodging wins " << t.careless << "/" << t.n << "; " << t.timeouts << " of " << 2 * t.n << " ran out of time");
    std::string k = f.kind;
    float careful = tenths(t.careful, t), careless = tenths(t.careless, t);
    if (k == "minions") { CHECK(careful >= 9); CHECK(careless <= 5); CHECK(t.low <= 60); }
    if (k == "elite") { CHECK(careful >= 8); CHECK(careless <= 3); CHECK(t.low <= 70); }
    if (k == "admiral" || k == "boss") { CHECK(careful >= 8); CHECK(careless <= 1); CHECK(t.low >= 25); CHECK(t.low <= 55); }
    if (k == "warden") { CHECK(careful >= 8); CHECK(careless == 0); CHECK(t.low >= 20); CHECK(t.low <= 45); }
    auto easy = measure(f, setup, "easy", false);
    MESSAGE("  at Easy, careful play wins " << easy.careful << "/" << easy.n << " (" << easy.timeouts << " ran out of time)");
    CHECK(tenths(easy.careful, easy) >= 9);
    if (k == "admiral" || k == "warden") {   // a player who comes back with late gear still has to fight properly
        auto late = measure(f, lateGear());
        MESSAGE("  at level " << lateGear()["level"] << " with late gear: careful play wins " << late.careful << "/" << late.n << ", lowest health " << late.low
                              << "%; never dodging wins " << late.careless << "/" << late.n);
        CHECK(tenths(late.careful, late) >= 9); CHECK(tenths(late.careless, late) <= 3); CHECK(late.low <= 70);
    }
    return t.low;
}

}  // namespace

TEST_CASE("sea balance: the arch raiders") { check("the arch raiders"); }
TEST_CASE("sea balance: the road raiders") { check("the road raiders"); }
TEST_CASE("sea balance: the hull gate") { check("the hull gate"); }
TEST_CASE("sea balance: the wreck row") { check("the wreck row"); }
TEST_CASE("sea balance: the collector") { check("the collector"); }
TEST_CASE("sea balance: the Ghost Admiral") { check("the Ghost Admiral"); }
TEST_CASE("sea balance: the trench entry") { check("the trench entry"); }
TEST_CASE("sea balance: the north-west ruins") { check("the north-west ruins"); }
TEST_CASE("sea balance: the court sentries") { check("the court sentries"); }
TEST_CASE("sea balance: the avenue guards") { check("the avenue guards"); }
TEST_CASE("sea balance: the trench ruins and their chief") { check("the trench ruins and their chief"); }
TEST_CASE("sea balance: the sluice raiders and their chief") { check("the sluice raiders and their chief"); }
TEST_CASE("sea balance: General Yin") { check("General Yin"); }
TEST_CASE("sea balance: the Vault Warden is harder than the Ghost Admiral") {
    int warden = check("the Vault Warden"), admiral = measure(named("the Ghost Admiral"), arrival("upper_sea")).low;
    CHECK(warden < admiral);
}
TEST_CASE("sea balance: Tuolong") { check("Tuolong"); }
