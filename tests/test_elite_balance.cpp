// Task 10 of docs/work_plan.md: every elite and hunter outside the sea, with the expected setup on arriving in its region
// (tests/setups.json), in the closed Thunder Hall: careful play wins 8 of 10 or more, a bot that never dodges 3 of 10 or
// fewer, and careful play's lowest health is 70% or less on average.
#include "helpers.h"

namespace {

Vec2 tile(float x, float y) { return {x * 16 + 8, y * 16 + 14}; }

struct Foe { const char* id; int count; const char* region; };
const Foe FOES[] = {
    {"eel_captain", 1, "river"}, {"iron_horse", 1, "cracked_plain"}, {"brother_ming", 1, "spirit_terrace"},
    {"heaven_elite", 1, "outer_heaven"}, {"captain_lei", 1, "outer_heaven"},
    {"iron_fan_widow", 1, "outer_heaven"}, {"red_lantern_twin", 2, "outer_heaven"},
    {"bull_guard", 1, "reckoning"}, {"ox_head", 1, "reckoning"}, {"horse_face", 1, "reckoning"}, {"macaque_shade", 1, "reckoning"},
};

struct Result { bool won = false; float low = 0; };
Result fight(const Foe& f, uint64_t seed, int mistakes) {
    Game g(content(), nullptr, seed);
    g.newGame(); D::dialogue(g);
    D::world(g).flags["sky.general.beaten"] = 1;
    g.enterMap("thunder_hall", "from_ministry");
    for (auto& o : D::map(g).objects) if (o.type == "exit") o.type = "sealed";
    auto& m = D::map(g);   // the doorway walled up: the bot walks straight, and must not end up outside the room
    for (int x = 19; x <= 20; x++) for (int y = 22; y < m.height; y++) m.collision[y * m.width + x] = Cell::Solid;
    D::enemies(g).clear();
    D::place(g, tile(20, 13)); g.update({}); g.takeEvents();
    equip(g, arrival(f.region));
    for (int k = 0; k < f.count; k++) REQUIRE(g.spawn(f.id, g.player().pos + Vec2{60, k * 30.f - (f.count - 1) * 15.f}));
    Bot b{mistakes};
    Result r; r.low = 1;
    for (int i = 0; i < 60 * 300; i++) {
        g.update(b.think(g));
        r.low = std::min(r.low, g.player().hp / g.maxHealth());
        if (g.player().state == Player::Dead) { r.low = 0; return r; }
        if (!b.target(g)) { r.won = true; return r; }
    }
    r.low = 0;
    return r;
}

void check(const Foe& f) {
    CAPTURE(f.id);
    int n = getenv("SEEDS") ? atoi(getenv("SEEDS")) : 10, careful = 0, careless = 0; float sum = 0;
    for (uint64_t s = 1; s <= (uint64_t)n; s++) { auto c = fight(f, s, 0); careful += c.won; sum += c.low; careless += fight(f, s, 1).won; }
    int low = (int)std::lround(sum * 100 / n);
    MESSAGE(std::string(f.id) << " x" << f.count << ", level " << arrival(f.region)["level"] << ": careful play wins " << careful << "/" << n << ", lowest health "
                 << low << "% on average; never dodging wins " << careless << "/" << n);
    CHECK(careful * 10 >= 8 * n); CHECK(careless * 10 <= 3 * n); CHECK(low <= 70);
}

}  // namespace

TEST_CASE("elite balance: the river and the ground") { for (auto& f : FOES) if (std::string(f.region) == "river" || std::string(f.region) == "cracked_plain" || std::string(f.region) == "spirit_terrace") check(f); }
TEST_CASE("elite balance: Heaven's elites") { for (auto& f : FOES) if (f.id == std::string("heaven_elite") || f.id == std::string("captain_lei")) check(f); }
TEST_CASE("elite balance: the clans' hunters") { for (auto& f : FOES) if (f.id == std::string("iron_fan_widow") || f.id == std::string("red_lantern_twin")) check(f); }
TEST_CASE("elite balance: the Reckoning") { for (auto& f : FOES) if (std::string(f.region) == "reckoning") check(f); }
