// One state machine for every enemy. They differ only in their data.
#include <queue>
#include "game.h"

namespace sm {

bool Game::inCombat() const {
    bool any = false;
    enemies_.each([&](const Enemy& e) { any |= e.awake() && dist(e.pos, player_.pos) < 340; });   // one that is still far off does not count
    return any;
}

// The smoke of an incense burner hides the player from enemies that are not already hunting, so resting is always possible.
bool Game::inIncense() const {
    for (auto& o : map_.objects) if (o.type == "shrine" && dist(o.rect.centre(), player_.pos) < 56) return true;
    return false;
}

const Enemy* Game::boss() const {
    const Enemy* b = nullptr;
    enemies_.each([&](const Enemy& e) { if (e.def->boss() && e.awake()) b = &e; });
    return b;
}

static bool farAway(const Enemy& e, Vec2 p) { return std::abs(e.pos.x - p.x) > 960 || std::abs(e.pos.y - p.y) > 540; }

// ---------------------------------------------------------------- finding the way

bool Game::lineClear(Vec2 a, Vec2 b, float hw, bool walking, bool flies) const {
    float d = dist(a, b);
    int steps = std::max(1, (int)(d / 5));
    for (int i = 0; i <= steps; i++) {
        Vec2 p = a + (b - a) * ((float)i / steps);
        if (walking) { if (bodyBlocked(p, hw, !flies)) return false; }
        else if (cell((int)std::floor(p.x / TILE), (int)std::floor((p.y - 3) / TILE)) == Cell::Solid) return false;
    }
    return true;
}

std::vector<Vec2> Game::findPath(Vec2 a, Vec2 b, bool flies) const {
    int w = map_.width, h = map_.height;
    auto cellOf = [&](Vec2 p) { return std::clamp((int)((p.y - 3) / TILE), 0, h - 1) * w + std::clamp((int)(p.x / TILE), 0, w - 1); };
    int start = cellOf(a), goal = cellOf(b);
    thread_local std::vector<float> cost;
    thread_local std::vector<int> from;
    cost.assign((size_t)w * h, 1e9f); from.assign((size_t)w * h, -1);
    auto guess = [&](int c) { int dx = std::abs(c % w - goal % w), dy = std::abs(c / w - goal / w); return std::max(dx, dy) + .414f * std::min(dx, dy); };
    using Node = std::pair<float, int>;
    std::priority_queue<Node, std::vector<Node>, std::greater<>> open;
    cost[start] = 0; open.push({guess(start), start});
    int visited = 0;
    while (!open.empty() && visited++ < 2500) {
        int c = open.top().second; open.pop();
        if (c == goal) break;
        int x = c % w, y = c / w;
        for (int dy = -1; dy <= 1; dy++) for (int dx = -1; dx <= 1; dx++) {
            if (!dx && !dy) continue;
            auto walkable = [&](int cx, int cy) { Cell k = cell(cx, cy); return k == Cell::Open || (flies && k == Cell::Gap); };
            if (!walkable(x + dx, y + dy) || !walkable(x + dx, y) || !walkable(x, y + dy)) continue;
            int n = (y + dy) * w + x + dx;
            float g = cost[c] + (dx && dy ? 1.414f : 1.f);
            if (g < cost[n] - 1e-4f) { cost[n] = g; from[n] = c; open.push({g + guess(n), n}); }
        }
    }
    std::vector<Vec2> path;
    if (from[goal] < 0) return path;
    for (int c = goal; c != start && c >= 0; c = from[c]) path.push_back({c % w * TILE + 8.f, c / w * TILE + 11.f});
    std::reverse(path.begin(), path.end());
    return path;
}

// A direction towards the goal: straight when the way is clear, otherwise along a path refreshed every 30 ticks.
Vec2 Game::steer(Enemy& e, Vec2 goal) {
    if (dist(e.pos, goal) < 3) return {};
    if (e.pathTimer > 0) e.pathTimer--;
    if (dist(e.pos, goal) < 400 && lineClear(e.pos, goal, e.def->halfWidth, true, e.def->flies)) { e.path.clear(); return (goal - e.pos).norm(); }
    if (e.pathTimer == 0 && searches_ < 4) { searches_++; e.pathTimer = 30; e.path = findPath(e.pos, goal, e.def->flies); }
    while (!e.path.empty() && dist(e.pos, e.path.front()) < 6) e.path.erase(e.path.begin());
    return e.path.empty() ? Vec2{} : (e.path.front() - e.pos).norm();
}

// ---------------------------------------------------------------- choosing what to do

Vec2 Game::foePos(const Enemy& e) const { return e.atAlly && ally_.def && ally_.hp > 0 ? ally_.pos : player_.pos; }

// An earned ally comes to the first boss fight they belong to on this map, and the boss's weakness is announced.
void Game::allyJoin(Enemy& boss) {
    if (!boss.weakMessage.empty()) { emit("message", boss.weakMessage, boss.pos); boss.weakMessage.clear(); }
    if (ally_.def) return;
    for (auto& a : content_->allies) {
        if (std::find(a.bosses.begin(), a.bosses.end(), boss.def->id) == a.bosses.end() || !test(a.conditions)) continue;
        ally_ = {}; ally_.def = &a; ally_.hp = a.hp; ally_.cooldown = a.every / 2;
        Vec2 side = (player_.pos - boss.pos).norm(); if (side.len() < .5f) side = {0, 1};
        ally_.pos = nearestOpen(player_.pos + Vec2{-side.y, side.x} * 20);
        emit("message", a.joins, ally_.pos);
        emit("ally_joined", a.id, ally_.pos);
        return;
    }
}

// Walks to the boss and strikes it now and then. Never takes the player's place: the boss still turns mostly on the player.
void Game::allyStep() {
    if (!ally_.def || ally_.hp <= 0) return;
    auto& a = *ally_.def;
    ally_.t++; ally_.moving = false;
    if (ally_.flash > 0) ally_.flash--;
    Enemy* target = nullptr;
    enemies_.each([&](Enemy& e) { if (e.def->boss() && e.state != Enemy::Dead && e.awake() && (!target || dist(e.pos, ally_.pos) < dist(target->pos, ally_.pos))) target = &e; });
    if (!target || player_.state == Player::Dead) return;
    float reach = target->def->radius + 16, gap = dist(ally_.pos, target->pos);
    ally_.facing = (target->pos - ally_.pos).norm();
    if (gap > reach) { Vec2 before = ally_.pos; move(ally_.pos, ally_.facing * a.speed, 5, true); ally_.moving = dist(before, ally_.pos) > .1f; }
    if (ally_.cooldown > 0) { ally_.cooldown--; return; }
    if (gap > reach + 4) return;
    ally_.cooldown = a.every;
    float amount = std::max(1.f, a.damage - target->def->defense * .5f);
    target->hp -= amount; target->flash = 8;
    emit("ally_hit", target->def->id, target->pos, amount);
}

void Game::wake(Enemy& e) {
    int fighters = 0;
    enemies_.each([&](Enemy& o) { fighters += o.awake(); });
    if (fighters >= MAX_FIGHTERS) return;
    if (e.hidden()) emit("emerged", e.def->id, e.pos);
    e.state = Enemy::Chase; e.t = 0; e.rest = rng_.range(10, 40);
    emit("alerted", e.def->id, e.pos);
    if (e.def->boss()) allyJoin(e);
    if (e.group.empty()) return;
    enemies_.each([&](Enemy& o) {   // friends join in
        if (o.group == e.group && !o.awake() && o.state != Enemy::Dead && ++fighters < MAX_FIGHTERS) { o.state = Enemy::Chase; o.t = 0; o.rest = rng_.range(20, 70); if (o.def->boss()) allyJoin(o); }
    });
}

bool Game::takeToken(Enemy& e) {
    if (e.token > 0) return true;
    if (!e.def->boss()) {
        int held = 0; bool bossBusy = false;
        enemies_.each([&](Enemy& o) { if (o.def->boss()) bossBusy |= o.state == Enemy::Attack; else held += o.token > 0; });
        if (held >= (bossBusy ? 1 : difficulty().attackers)) return false;
    }
    e.token = 180;
    return true;
}

const AttackDef* Game::pickAttack(Enemy& e) {
    float d = dist(e.pos, player_.pos);
    std::vector<const AttackDef*> can;
    int total = 0;
    for (auto& id : e.def->attacks) {
        auto& a = content_->attacks.at(id);
        if (a.phase > e.phase || d < a.minRange || d > a.maxRange || e.weakWithout.count(id)) continue;
        auto r = e.ready.find(id);
        if (r != e.ready.end() && r->second > (int)tick_) continue;
        if (e.wet > 0 && a.element == "lightning") continue;                          // soaked: no spark
        if (e.last[0] == id && e.last[1] == id && e.def->attacks.size() > 1) continue;   // never three times in a row
        if (!a.power.empty() && !world_.powers.count(a.power)) continue;                // a mirror cannot copy what the player cannot do
        if (a.shape == AttackDef::Projectile && !lineClear(e.pos, player_.pos, 2, false)) continue;
        int weight = a.weight;
        if (e.def->mirror && !a.style.empty()) {   // the blows the player favours, three times over at most
            float light = (float)world_.flag("rec.light"), heavy = (float)world_.flag("rec.heavy"), share = light + heavy > 0 ? (a.style == "light" ? light : heavy) / (light + heavy) : .5f;
            weight = std::max(1, (int)std::lround(a.weight * (.5f + 2.5f * share)));
        }
        can.push_back(&a); total += weight;
        weights_.push_back(weight);
    }
    std::vector<int> weights; weights.swap(weights_);
    if (can.empty()) return nullptr;
    int roll = rng_.range(1, total);
    for (size_t i = 0; i < can.size(); i++) if ((roll -= weights[i]) <= 0) return can[i];
    return can.back();
}

void Game::enemyDecisions() {
    searches_ = 0;
    bool playerDead = player_.state == Player::Dead;
    enemies_.each([&](Enemy& e) {
        e.moving = false;
        if (e.flash > 0) e.flash--;
        if (e.state == Enemy::Dead || e.state == Enemy::Staggered || e.state == Enemy::Attack || farAway(e, player_.pos)) return;
        auto& d = *e.def;
        float gap = dist(e.pos, player_.pos);
        e.goal = e.pos;
        if (e.stagger > 0) e.stagger = std::max(0.f, e.stagger - .05f);

        if (e.awake()) {
            if (playerDead || dist(e.pos, e.home) > d.leash) { e.state = Enemy::Return; e.t = 0; e.token = 0; return; }
            if (e.token > 0) e.token--;
            for (size_t i = 0; i < d.phases.size(); i++)
                if (e.phase == (int)i + 1 && e.hp < d.hp * d.phases[i]) {
                    e.phase++; e.rest = 50; e.stagger = 0; e.phaseSince = mapTicks_;
                    emit("phase_changed", d.id, e.pos);
                }
        }
        // storm spirits slip away from anyone who gets close, unless they are wet
        if (d.teleport > 0 && e.wet == 0 && (e.state == Enemy::Circle || e.state == Enemy::Chase) && gap < 40 && !playerDead && e.ready["teleport"] <= (int)tick_) {
            Vec2 away = (e.pos - player_.pos).norm(); if (away.len() < .5f) away = {0, 1};
            for (int k = 0; k < 8; k++) {
                Vec2 q = player_.pos + directionVector((direction8(away) + (k % 2 ? k / 2 + 1 : -(k / 2))) % 8 + 8) * (d.keepDistance + 30);
                if (bodyBlocked(q, d.halfWidth, !d.flies) || !lineClear(player_.pos, q, 2, false) || (!d.flies && !supported(q))) continue;
                emit("teleported", d.id, e.pos); e.pos = q; e.goal = q; e.path.clear();
                e.ready["teleport"] = (int)tick_ + d.teleport; emit("teleported", d.id, q);
                break;
            }
        }
        // a mirror steps aside from a blow it sees coming, as often as the player does, and to the side the player prefers
        if (d.mirror && e.state == Enemy::Circle && player_.state == Player::Attack && player_.t == 1 && gap < 60 && e.ready["sidestep"] <= (int)tick_) {
            float dodges = (float)world_.flag("rec.dodges"), blows = (float)(world_.flag("rec.light") + world_.flag("rec.heavy"));
            float often = std::clamp(dodges / std::max(1.f, dodges + blows) * 1.5f, .2f, .75f);
            float l = (float)world_.flag("rec.dodge_left"), r = (float)world_.flag("rec.dodge_right"), left = l + r > 0 ? l / (l + r) : .5f;
            if (rng_.chance(often)) {
                Vec2 f = (player_.pos - e.pos).norm(), side = rng_.chance(left) ? Vec2{f.y, -f.x} : Vec2{-f.y, f.x};
                e.push += side * 5.f;
                e.ready["sidestep"] = (int)tick_ + 50;
                emit("sidestep", d.id, e.pos);
            }
        }
        float keep = d.mirror ? mirrorDistance(d) : d.keepDistance;
        switch (e.state) {
            case Enemy::Idle: case Enemy::Patrol:
                if (!playerDead && gap < (d.hides > 0 ? d.hides : d.sight) && !inIncense() && lineClear(e.pos, player_.pos, 2, false)) { wake(e); return; }
                if (e.state == Enemy::Idle) {
                    if (e.t > 150 && d.hides <= 0) { e.state = Enemy::Patrol; e.t = 0; e.aimPoint = nearestOpen(e.home + directionVector(rng_.range(0, 7)) * (float)rng_.range(10, 44)); }
                } else if (e.t > 120 || dist(e.pos, e.aimPoint) < 4) { e.state = Enemy::Idle; e.t = rng_.range(0, 80); }
                else e.goal = e.aimPoint;
                break;
            case Enemy::Return:
                e.goal = e.home;
                e.hp = std::min(d.hp, e.hp + d.hp / 120);
                if (dist(e.pos, e.home) < 8 || e.t > 900) { if (e.t > 900) e.pos = e.home; e.state = Enemy::Idle; e.t = 0; e.hp = d.hp; e.stagger = 0; e.phase = 1; }
                else if (!playerDead && gap < d.sight * .5f && dist(e.pos, e.home) < d.leash * .5f) wake(e);
                break;
            case Enemy::Chase:
                e.goal = player_.pos;
                if (gap < keep + 30 && lineClear(e.pos, player_.pos, 2, false)) { e.state = Enemy::Circle; e.t = 0; }
                break;
            case Enemy::Circle: {
                if (gap > keep + 90) { e.state = Enemy::Chase; e.t = 0; break; }
                e.facing = (player_.pos - e.pos).norm();
                if (e.rest > 0) e.rest--;
                if (e.rest == 0 && takeToken(e)) {
                    if (auto* a = pickAttack(e)) {
                        e.attack = a; e.state = Enemy::Attack; e.t = 0; e.hitsDone = 0; e.allyHits = 0; e.aimPoint = player_.pos; e.followUp = false;
                        // the ally draws one blow in three, when near enough to be worth turning for
                        e.atAlly = d.boss() && ally_.def && ally_.hp > 0 && dist(e.pos, ally_.pos) < a->maxRange + 30 && rng_.chance(1 / 3.f);
                        if (e.atAlly) { e.aimPoint = ally_.pos; e.facing = (ally_.pos - e.pos).norm(); }
                        e.ready[a->id] = (int)tick_ + a->cooldown + a->windup;
                        e.last[1] = e.last[0]; e.last[0] = a->id;
                        emit("enemy_windup", a->id, e.pos, a->mark ? 1.f : 0.f);
                        break;
                    }
                    // hold the turn and close in, or back off when too near for anything
                    float nearest = 1e9f, lowest = 1e9f;
                    for (auto& id : d.attacks) { auto& a = content_->attacks.at(id); if (a.phase <= e.phase) { nearest = std::min(nearest, a.maxRange); lowest = std::min(lowest, a.minRange); } }
                    if (gap > nearest * .85f) e.goal = player_.pos;
                    else if (gap < lowest) e.goal = e.pos + (e.pos - player_.pos).norm() * 20;
                    break;
                }
                // circle at a comfortable distance
                Vec2 out = (e.pos - player_.pos).norm(), side{-out.y * e.turn, out.x * e.turn};
                float want = std::clamp((keep - gap) / 14, -1.f, 1.f);
                Vec2 step = (side * .7f + out * want).norm();
                Vec2 goal = e.pos + step * 14;
                if (bodyBlocked(goal, d.halfWidth, !d.flies) || (e.t % 160 == 0 && rng_.chance(.4f))) e.turn = -e.turn;
                else e.goal = goal;
                break;
            }
            default: break;
        }
    });
}

void Game::enemyTimers() {
    enemies_.each([&](Enemy& e) {
        if (farAway(e, player_.pos)) return;
        e.t++;
        if (e.wet > 0) e.wet--;
        if (e.state == Enemy::Attack && e.wet > 0 && e.attack->element == "lightning" && e.t <= e.attack->windup) {   // the spark drowns
            e.state = Enemy::Circle; e.t = 0; e.attack = nullptr; e.token = 0; e.rest = 30;
            emit("fizzled", e.def->id, e.pos);
            return;
        }
        if (e.state == Enemy::Staggered && e.t > STAGGER_TICKS) { e.state = Enemy::Circle; e.t = 0; e.rest = 20; }
        if (e.state != Enemy::Attack) return;
        auto& a = *e.attack;
        if (e.t <= a.windup - 6 && !a.mark) e.facing = (foePos(e) - e.pos).norm();        // stops turning 6 ticks early
        else if (a.mark && a.shape != AttackDef::Cross && e.t <= std::min(a.windup - 6, a.windup / 2)) e.facing = (foePos(e) - e.pos).norm();
        if (e.t == a.windup + 1 && a.shape != AttackDef::Projectile) emit("enemy_swing", a.id, a.atTarget ? e.aimPoint : e.pos);
        else if (e.t > a.windup && a.hitAt(e.t) > 0 && a.hitAt(e.t - 1) < 0) emit("enemy_swing", a.id, a.atTarget ? e.aimPoint : e.pos);
        if (a.retarget && e.t > a.windup && e.t < a.windup + a.strike() && a.hitAt(e.t) < 0 && a.hitAt(e.t - 1) >= 0) {
            e.aimPoint = foePos(e);
            emit("enemy_windup", a.id, e.aimPoint, a.mark ? 1.f : 0.f);
        }
        if (e.t == a.windup + 1 && a.turnsTide) { tide_ = -tide_; emit("tide_turned", a.id, e.pos); }
        // a combo: the second attack starts a few ticks into the first one's recovery, so the safe window comes after it
        if (!a.then.empty() && !e.followUp && !e.atAlly && e.t == a.windup + a.strike() + a.thenAfter && player_.state != Player::Dead) {
            std::vector<const AttackDef*> next;
            for (auto& id : a.then) if (auto& n = content_->attacks.at(id); n.phase <= e.phase && !e.weakWithout.count(id)) next.push_back(&n);
            if (!next.empty()) {
                auto* n = next[(size_t)rng_.range(0, (int)next.size() - 1)];
                e.attack = n; e.t = 0; e.hitsDone = 0; e.allyHits = 0; e.aimPoint = player_.pos; e.followUp = true;
                e.facing = (player_.pos - e.pos).norm();
                e.ready[n->id] = (int)tick_ + n->cooldown + n->windup;
                e.last[1] = e.last[0]; e.last[0] = n->id;
                emit("enemy_windup", n->id, e.pos, n->mark ? 1.f : 0.f);
                return;
            }
        }
        if (e.t > a.total()) {
            e.state = Enemy::Circle; e.t = 0; e.attack = nullptr; e.token = 0;
            int pause = e.phase > 1 ? e.def->rest * 2 / 3 : e.def->rest;
            e.rest = (int)((pause + rng_.range(0, pause / 2)) * difficulty().enemyRest);
        }
    });
}

void Game::enemyMovement() {
    enemies_.each([&](Enemy& e) {
        if (e.state == Enemy::Dead || farAway(e, player_.pos)) return;
        Vec2 v;
        if (e.state == Enemy::Attack) {
            if (e.t > e.attack->windup && e.t <= e.attack->windup + e.attack->strike()) v = e.facing * e.attack->lunge;
        } else if (e.state != Enemy::Staggered && dist(e.goal, e.pos) > 2) {
            Vec2 dir = steer(e, e.goal);
            float speed = e.def->speed * (e.state == Enemy::Patrol ? .5f : e.state == Enemy::Circle && e.token == 0 ? .6f : 1.f);
            v = dir * std::min(speed, dist(e.goal, e.pos));
            if (dir.len() > 0) { e.moving = true; if (e.state != Enemy::Circle) e.facing = dir; }
        }
        // bodies push apart gently instead of blocking each other
        Vec2 apart;
        enemies_.each([&](Enemy& o) {
            if (o.handle == e.handle || o.state == Enemy::Dead) return;
            float d = dist(e.pos, o.pos), r = e.def->radius + o.def->radius;
            if (d < r) apart += (d > .1f ? (e.pos - o.pos).norm() : directionVector(e.handle.index % 8)) * ((r - d) * .15f);
        });
        float d = dist(e.pos, player_.pos), r = e.def->radius + 4;
        if (d < r && player_.state != Player::Dodge && player_.state != Player::Vault) {
            Vec2 n = d > .1f ? (e.pos - player_.pos).norm() : Vec2{0, 1};
            apart += n * ((r - d) * .15f);
            move(player_.pos, n * (-(r - d) * .1f), 5, false);
        }
        // sea folk know better than to step into a stream they cannot walk out of; a hard hit can still send them in
        if (Vec2 step = v + apart; map_.sea && step.len() > 0 && !e.def->boss() && sweptAway(e.pos + step + step.norm() * 2, e.def->speed) && !sweptAway(e.pos, e.def->speed)) {
            v = apart = {}; e.moving = false;
            if (e.state == Enemy::Patrol) { e.state = Enemy::Idle; e.t = 0; }
        }
        if (!map_.gaps) move(e.pos, v + apart + e.push, e.def->halfWidth);
        else { move(e.pos, v + apart, e.def->halfWidth, !e.def->flies); move(e.pos, e.push, e.def->halfWidth, false); }   // a blow can send it over the edge
        e.push = e.push * .8f;
    });
}

}  // namespace sm
