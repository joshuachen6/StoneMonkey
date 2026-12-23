// Task 11 of docs/work_plan.md: every main boss with the three setups of task 3 (Half, Quarter and None of the side quests
// before it), in the closed Thunder Hall. A setup's flags bring the weaknesses and allies its side quests earn.
#include "helpers.h"

namespace {

Vec2 tile(float x, float y) { return {x * 16 + 8, y * 16 + 14}; }

struct Result { bool won = false; float low = 0; };
Result fight(const std::string& boss, const nlohmann::json& setup, uint64_t seed, int mistakes, const char* difficulty = "normal") {
    Game g(content(), nullptr, seed);
    g.newGame(); D::dialogue(g);
    g.setDifficulty(difficulty);
    D::world(g).flags["sky.general.beaten"] = 1;
    g.enterMap("thunder_hall", "from_ministry");
    for (auto& o : D::map(g).objects) if (o.type == "exit") o.type = "sealed";
    auto& m = D::map(g);   // the doorway walled up: the bot walks straight, and must not end up outside the room
    for (int x = 19; x <= 20; x++) for (int y = 22; y < m.height; y++) m.collision[y * m.width + x] = Cell::Solid;
    D::enemies(g).clear();
    D::place(g, tile(20, 13)); g.update({}); g.takeEvents();
    equip(g, setup);
    REQUIRE(g.spawn(boss, g.player().pos + Vec2{60, 0}));
    Bot b{mistakes};
    Result r; r.low = 1;
    for (int i = 0; i < 60 * 300; i++) {
        g.update(b.think(g));
        r.low = std::min(r.low, g.player().hp / g.maxHealth());
        if (g.player().state == Player::Dead) { r.low = 0; return r; }
        bool left = false; g.enemies().each([&](const Enemy& e) { left |= e.def->id == boss && e.hp > 0; });
        if (!left) { r.won = true; return r; }
    }
    r.low = 0;
    return r;
}

struct Row { int careful = 0, careless = 0, perfect = 0, n = 10; int low = 0, lowWon = 0; };
Row measure(const std::string& boss, const std::string& which, const char* difficulty = "normal", bool all = true) {
    Row r; r.n = getenv("SEEDS") ? atoi(getenv("SEEDS")) : 10;
    auto& s = bossSetup(boss, which);
    float sum = 0, sumWon = 0;
    for (uint64_t seed = 1; seed <= (uint64_t)r.n; seed++) {
        auto c = fight(boss, s, seed, 0, difficulty); r.careful += c.won; sum += c.low; if (c.won) sumWon += c.low;
        if (!all) continue;
        r.careless += fight(boss, s, seed, 1, difficulty).won;
        r.perfect += fight(boss, s, seed, -1, difficulty).won;
    }
    r.low = (int)std::lround(sum * 100 / r.n); r.lowWon = r.careful ? (int)std::lround(sumWon * 100 / r.careful) : 0;
    return r;
}
float tenths(int won, const Row& r) { return won * 10.f / r.n; }

void check(const std::string& boss) {
    CAPTURE(boss);
    for (std::string which : {"half", "quarter", "none"}) {
        CAPTURE(which);
        auto r = measure(boss, which);
        MESSAGE(boss << ", " << which << " (level " << bossSetup(boss, which)["level"] << "): careful play wins " << r.careful << "/" << r.n << ", lowest health "
                     << r.low << "% on average (" << r.lowWon << "% in the fights it won); never dodging " << r.careless << "/" << r.n << "; perfect play " << r.perfect << "/" << r.n);
        if (which == "half") { CHECK(tenths(r.careful, r) >= 8); CHECK(r.low >= 25); CHECK(r.low <= 50); CHECK(tenths(r.careless, r) <= 1); CHECK(r.perfect == r.n); }
        if (which == "quarter") { CHECK(tenths(r.careful, r) <= 2); CHECK((r.careful == 0 || r.lowWon < 15)); CHECK(r.careless == 0); CHECK(tenths(r.perfect, r) >= 5); }
        if (which == "none") { CHECK(tenths(r.careful, r) <= 1); CHECK((r.careful == 0 || r.lowWon < 10)); CHECK(r.careless == 0); CHECK(tenths(r.perfect, r) >= 3); }
    }
    auto easy = measure(boss, "none", "easy", false), hard = measure(boss, "half", "hard", false);
    MESSAGE(boss << ": at Easy with None, careful play wins " << easy.careful << "/" << easy.n << "; at Hard with Half, " << hard.careful << "/" << hard.n);
    CHECK(tenths(easy.careful, easy) >= 5); CHECK(tenths(hard.careful, hard) >= 5);
}

}  // namespace

TEST_CASE("boss balance: catfish_demon") { check("catfish_demon"); }
TEST_CASE("boss balance: catfish_deceived") { check("catfish_deceived"); }
TEST_CASE("boss balance: bone_lady") { check("bone_lady"); }
TEST_CASE("boss balance: ghost_admiral") { check("ghost_admiral"); }
TEST_CASE("boss balance: vault_warden") { check("vault_warden"); }
TEST_CASE("boss balance: thunder_general") { check("thunder_general"); }
TEST_CASE("boss balance: erlang_shen") { check("erlang_shen"); }
TEST_CASE("boss balance: bull_demon_king") { check("bull_demon_king"); }
TEST_CASE("boss balance: iron_fan_princess") { check("iron_fan_princess"); }
TEST_CASE("boss balance: judge_cui") { check("judge_cui"); }
TEST_CASE("boss balance: six_eared_macaque") { check("six_eared_macaque"); }
TEST_CASE("boss balance: macaque_ascendant") { check("macaque_ascendant"); }
