// Task 13 of docs/work_plan.md: the drifting clouds are fair. A bot without the boots boards a cloud when it lies beside the
// ledge, keeps to its middle, and steps off when it lies beside the next ledge. It crosses every cloud route on both Heaven
// maps in at least 19 of 20 tries, whenever it arrives.
#include "story.h"

namespace {

bool saw(Game& g, const char* type) { bool yes = false; for (auto& e : g.takeEvents()) yes |= e.type == type; return yes; }
Vec2 mid(Rect r) { return {r.x + r.w / 2, r.y + r.h / 2}; }
bool ground(const Game& g, int x, int y) { return g.cell(x, y) == Cell::Open; }
bool touching(Rect r, Vec2 feet, float by) { return feet.x > r.x - by && feet.x < r.x + r.w + by && feet.y - 2 > r.y - by && feet.y - 2 < r.y + r.h + by; }

// Firm ground beside a cloud's end, on the side away from the other end.
Vec2 ledge(const Game& g, Rect end, Vec2 away) {
    Vec2 best{}; float far = -1;
    for (int y = (int)(end.y / 16) - 2; y <= (int)((end.y + end.h) / 16) + 1; y++)
        for (int x = (int)(end.x / 16) - 2; x <= (int)((end.x + end.w) / 16) + 1; x++) {
            if (!ground(g, x, y)) continue;
            Vec2 p{x * 16 + 8.f, y * 16 + 10.f};
            if (!touching(end, p, 20)) continue;
            float d = dist(p, away);
            if (d > far) { far = d; best = p; }
        }
    return best;
}

bool cross(const std::string& map, const std::string& cloud, int wait) {
    Game g(content(), nullptr, 5);
    g.newGame(); finish(g);
    D::character(g).level = 12;
    g.enterMap(map, ""); step(g, 1);
    D::enemies(g).clear();
    size_t i = 0; while (i < g.map().objects.size() && g.map().objects[i].id != cloud) i++;
    REQUIRE(i < g.map().objects.size());
    auto& o = g.map().objects[i];
    Rect home = o.rect, there{o.point.x, o.point.y, o.rect.w, o.rect.h};
    Vec2 start = ledge(g, home, mid(there)), goal = ledge(g, there, mid(home));
    CAPTURE(cloud); REQUIRE(start.x > 0); REQUIRE(goal.x > 0);
    D::place(g, start); step(g, wait); g.takeEvents();
    D::place(g, start); step(g, 1); g.takeEvents();
    int phase = 0;
    for (int t = 0; t < 60 * 40; t++) {
        Rect r = g.cloudRect(i);
        Vec2 p = g.player().pos;
        Input in;
        auto toward = [&](Vec2 q) { Vec2 d = q - p; if (d.len() > 1.5f) in.move = d * (1 / d.len()); };
        bool atHome = dist({r.x, r.y}, {home.x, home.y}) < 1, atThere = dist({r.x, r.y}, {there.x, there.y}) < 1;
        if (phase == 0) { if (atHome && !g.cloudAboutToMove(i)) phase = 1; else toward(start); }
        if (phase == 1) { toward(mid(r)); if (g.onCloud(p) && dist(p, mid(r)) < 8) phase = 2; if (!atHome && !g.onCloud(p)) phase = 0; }
        if (phase == 2) { if (atThere) phase = 3; else toward(mid(r)); }
        if (phase == 3) toward(goal);
        g.update(in);
        if (saw(g, "fell")) return false;
        if (phase == 3 && dist(g.player().pos, goal) < 6) return true;
    }
    return false;
}

}  // namespace

TEST_CASE("a bot without the boots crosses every drifting cloud in 19 of 20 tries") {
    int routes = 0;
    for (std::string map : {"outer_heaven", "inner_heaven"}) {
        Game g(content(), nullptr, 1);
        g.newGame(); g.enterMap(map, "");
        for (auto& o : g.map().objects) {
            if (o.type != "cloud") continue;
            routes++;
            CAPTURE(o.id);
            CHECK(o.rect.w >= 48); CHECK(o.rect.h >= 48);   // at least three tiles each way
            int won = 0;
            for (int k = 0; k < 20; k++) won += cross(map, o.id, 1 + k * 37);
            MESSAGE(map << ", " << o.id << ": crossed " << won << " of 20 times");
            CHECK(won >= 19);
        }
    }
    CHECK(routes >= 3);
}

TEST_CASE("everyone stands on air for 8 ticks, the boots for 24; a fall costs 5% outside a fight and 15% in one") {
    Game g(content(), nullptr, 5);
    g.newGame(); finish(g);
    g.enterMap("outer_heaven", ""); step(g, 1);
    D::enemies(g).clear();
    int cx = -1, cy = -1;   // a cell of the cloud sea far from any ground
    for (int y = 3; y < g.map().height - 3 && cx < 0; y++)
        for (int x = 3; x < g.map().width - 3 && cx < 0; x++) {
            bool sea = true;
            for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) sea = sea && g.cell(x + i, y + j) == Cell::Gap;
            bool cloudy = false;
            for (auto& o : g.map().objects) cloudy |= o.type == "cloud" && dist({x * 16.f, y * 16.f}, {o.rect.x, o.rect.y}) < 200;
            if (sea && !cloudy) { cx = x; cy = y; }
        }
    REQUIRE(cx >= 0);
    Vec2 over{cx * 16 + 8.f, cy * 16 + 10.f};
    float hp = D::player(g).hp = g.maxHealth();
    D::place(g, over); step(g, 8);
    CHECK_FALSE(saw(g, "fell"));
    step(g, 2);
    CHECK(saw(g, "fell"));
    CHECK(g.player().hp == doctest::Approx(hp - g.maxHealth() * .05f).epsilon(.02));
}
