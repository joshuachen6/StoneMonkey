// Player states, hit detection, damage, projectiles and pickups.
#include "game.h"

namespace sm {

static constexpr float WALK = 1.5f, SPRINT = 2.3f, DODGE_SPEED = 4.2f, SPRINT_COST = 12.f / 60, SPRINT_AGAIN = 20, CORNER = 7, STAMINA_REFILL = 35.f / 60;

float Game::damage(float base, float weapon, int strength, float defense) {
    float attack = base * weapon * (1 + 0.05f * strength);
    return std::max(1.f, attack * 100 / (100 + std::max(0.f, defense)));
}

bool Player::invincible() const {
    return mercy > 0 || state == Vault || state == Dead || (state == Dodge && t <= (cloudDash ? cloudTicks : Game::DODGE_INVINCIBLE));
}

// ---------------------------------------------------------------- commands and states

void Game::playerCommands(const Input& in) {
    auto& p = player_;
    if (p.bufferTicks > 0 && --p.bufferTicks == 0) p.buffered = Player::None;
    auto want = [&](Player::Action a) { p.buffered = a; p.bufferTicks = INPUT_BUFFER + 1; p.bufferAim = a == Player::DodgeAction ? in.move : in.aim; p.bufferSprint = in.sprint; };
    if (in.light) want(Player::Light);
    if (in.heavy) want(Player::Heavy);
    if (in.eat) want(Player::EatAction);
    if (in.power) want(Player::PowerAction);
    if (in.dodge) want(Player::DodgeAction);
    if (p.state != Player::Free) return;
    if (p.buffered != Player::None) {
        auto a = p.buffered;
        p.buffered = Player::None; p.bufferTicks = 0;
        startAction(a, p.bufferAim);
    } else if (in.interact) interact();
}

void Game::startAction(Player::Action a, Vec2 aim) {
    auto& p = player_;
    auto spend = [&](float cost) {
        if (p.stamina < cost) { emit("no_stamina", "", p.pos); return false; }
        p.stamina -= cost; p.sinceStamina = 0;
        return true;
    };
    if (inCombat() && (a == Player::DodgeAction || a == Player::Light || a == Player::Heavy)) record(a, aim);
    if (a == Player::DodgeAction) {
        // sprinting into a dodge rides the cloud instead, for spirit rather than breath
        bool cloud = p.bufferSprint && world_.powers.count("cloud") && p.spiritPoints >= CLOUD_COST && !map_.sea;
        if (cloud) p.spiritPoints -= CLOUD_COST;
        else if (!spend(25 * (1 - std::min(.6f, charms(&ItemDef::dodgeSaving))))) return;
        p.to = aim.len() > .1f ? aim.norm() : p.facing;
        p.facing = p.to; p.state = Player::Dodge; p.t = 0; p.cloudDash = cloud; p.cloudTicks = CLOUD_TICKS * (stronger("cloud") ? 2 : 1);
        emit(cloud ? "cloud_dash" : "dodge", "", p.pos);
        return;
    }
    if (a == Player::EatAction) {
        if (character_.count("peach") < 1) { emit("denied", "ui.no_peach", p.pos); return; }
        p.state = Player::Eat; p.t = 0;
        emit("eat", "", p.pos);
        return;
    }
    const AttackDef* def = nullptr;
    if (a == Player::PowerAction) {
        if (!world_.powers.count("growing_staff")) return;
        auto& pw = content_->powers.at("growing_staff");
        def = &content_->attacks.at(stronger("growing_staff") ? pw.strongerAttack : pw.attack);
        if (p.spiritPoints < def->spirit) { emit("denied", "ui.no_spirit", p.pos); return; }
    } else def = &content_->playerAttack(a == Player::Light || p.disarmed > 0 ? "player_light" : "player_heavy", p.disarmed > 0 ? "" : weaponTrait());   // bare hands: light blows only
    if (!spend((float)def->stamina)) return;
    p.spiritPoints -= def->spirit;
    if (aim.len() > .1f) p.facing = aim.norm();
    p.attack = def; p.state = Player::Attack; p.t = 0; p.swing++;
    emit("player_windup", def->id, p.pos);
}

void Game::playerTimers() {
    auto& p = player_;
    p.t++;
    if (p.mercy > 0) p.mercy--;
    if (p.disarmed > 0 && --p.disarmed == 0) emit("rearmed", "", p.pos);
    p.sinceStamina++;
    if (p.sinceStamina > STAMINA_DELAY) p.stamina = std::min(maxStamina(), p.stamina + STAMINA_REFILL * (1 + charms(&ItemDef::staminaRegen)));
    auto finish = [&](int total) { if (p.t >= total) { p.state = Player::Free; p.t = 0; p.attack = nullptr; } };
    switch (p.state) {
        // t is 1 on the tick an action begins: windup is 1..W, active is W+1..W+A, then recovery
        case Player::Attack:
            if (p.t == p.attack->windup + 1) emit("swing", p.attack->id, p.pos);
            finish(p.attack->total());
            break;
        case Player::Dodge: finish(p.cloudDash ? p.cloudTicks + 6 : DODGE_INVINCIBLE + DODGE_RECOVERY); if (p.state == Player::Free) p.cloudDash = false; break;
        case Player::Eat:
            if (p.t == EAT_WINDUP) {
                give("peach", -1);
                float heal = std::max(content_->items.at("peach").heal, maxHealth() * .45f);
                p.hp = std::min(maxHealth(), p.hp + heal);
                emit("healed", "", p.pos);
            }
            finish(EAT_WINDUP + EAT_RECOVERY);
            break;
        case Player::Hurt: finish(std::max(HURT_TICKS, p.stun)); break;
        case Player::Vault:
            if (p.t > 34) { p.state = Player::Free; p.t = 0; p.pos = nearestOpen(p.to); emit("landed", "", p.pos); }
            break;
        case Player::Dead:
            if (p.t == 150) {   // back to the last shrine with everything kept, unless the story has somewhere else in mind
                std::string map = respawnMap_; Vec2 pos = respawnPos_;
                world_.defeated.clear();
                bool sky = map_.sky;
                if (!pendingTravel_.first.empty()) { auto [m, entry] = pendingTravel_; pendingTravel_ = {}; enterMap(m, entry); }
                else if (enterMap(map, "")) {
                    placePlayer(pos);
                    if (sky && !map_.sky) enterMap("outer_heaven", "from_scroll");   // fallen in Heaven, before resting at any shrine there: wake at the Southern Gate
                }
                p.hp = maxHealth(); p.stamina = maxStamina(); p.spiritPoints = maxSpirit();
                if (character_.count("peach") < 3) give("peach", 3 - character_.count("peach"));
                emit("respawned");
            }
            break;
        default: break;
    }
}

// ---------------------------------------------------------------- movement

bool Game::bodyBlocked(Vec2 p, float hw, bool gaps) const {
    int x0 = (int)std::floor((p.x - hw) / TILE), x1 = (int)std::floor((p.x + hw - .01f) / TILE);
    int y0 = (int)std::floor((p.y - 6) / TILE), y1 = (int)std::floor((p.y - .01f) / TILE);
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) if (Cell c = cell(x, y); c != Cell::Open && (gaps || c != Cell::Gap)) return true;
    return false;
}

// Moves the rectangle at the feet: horizontally, resolve, then vertically, resolve.
bool Game::move(Vec2& pos, Vec2 d, float hw, bool gaps) const {
    d.x = std::clamp(d.x, -MAX_SPEED, MAX_SPEED); d.y = std::clamp(d.y, -MAX_SPEED, MAX_SPEED);
    bool free = true;
    if (bodyBlocked(pos, hw, gaps)) { pos = nearestOpen(pos, gaps); return false; }
    Vec2 n{pos.x + d.x, pos.y};
    if (bodyBlocked(n, hw, gaps)) {
        free = false;
        n.x = d.x > 0 ? std::floor((n.x + hw) / TILE) * TILE - hw : std::ceil((n.x - hw) / TILE) * TILE + hw;
        if (bodyBlocked(n, hw, gaps) || std::abs(n.x - pos.x) > std::abs(d.x)) n.x = pos.x;
    }
    n.y = pos.y + d.y;
    if (bodyBlocked(n, hw, gaps)) {
        free = false;
        n.y = d.y > 0 ? std::floor(n.y / TILE) * TILE : std::ceil((n.y - 6) / TILE) * TILE + 6;
        if (bodyBlocked(n, hw, gaps) || std::abs(n.y - pos.y) > std::abs(d.y)) n.y = pos.y;
    }
    pos = n;
    return free;
}

void Game::playerMovement(const Input& in) {
    auto& p = player_;
    Vec2 v;
    p.moving = p.sprinting = false;
    if (p.state == Player::Vault) { p.pos = p.from + (p.to - p.from) * std::min(1.f, p.t / 34.f); return; }
    if (p.state == Player::Free && in.move.len() > .1f) {
        Vec2 dir = in.move.len() > 1 ? in.move.norm() : in.move;
        float speed = WALK;
        if (p.stamina <= SPRINT_COST) p.winded = true;
        if (p.stamina >= SPRINT_AGAIN || !in.sprint) p.winded = false;
        if (in.sprint && !p.winded && p.stamina > SPRINT_COST) {
            p.sprinting = true; speed = SPRINT;
            p.stamina -= SPRINT_COST; p.sinceStamina = 0;
        }
        int cx = (int)(p.pos.x / TILE), cy = (int)((p.pos.y - 2) / TILE);
        if (cell(cx, cy) == Cell::Open || (cell(cx, cy) == Cell::Gap && onCloud(p.pos))) { v = dir * speed; p.facing = dir.norm(); p.moving = true; }   // a cloud is walked on like ground (task 13)
    } else if (p.state == Player::Dodge) {
        float k = p.t <= (p.cloudDash ? p.cloudTicks : DODGE_INVINCIBLE) ? 1.f : .25f;
        v = p.to * (DODGE_SPEED * k * (p.cloudDash ? 1.4f : 1.f));   // the cloud is faster as well as longer: about twice as far
    } else if (p.state == Player::Attack && p.t > p.attack->windup && p.t <= p.attack->windup + p.attack->active) {
        v = p.facing * p.attack->lunge;
    } else if (p.state == Player::Eat && in.move.len() > .1f) {
        v = in.move.norm() * .5f; p.moving = true;
    }
    p.vel = v;
    Vec2 before = p.pos;
    if (!map_.gaps) move(p.pos, v + p.push, 5);
    else {
        // over the clouds: walking and riding the cloud stop at the edge of firm ground; a dodge, a blow or a gust do not.
        // Boots that stand on air let the wearer step off on purpose.
        bool guard = supported(before) && (p.cloudDash || ((p.state == Player::Free || p.state == Player::Eat) && charms(&ItemDef::airTicks) <= 0));
        move(p.pos, v, 5, false);
        if (guard && !supported(p.pos)) {   // slide along the edge instead
            p.pos = before;
            Vec2 a = before; move(a, {v.x, 0}, 5, false); if (supported(a)) p.pos = a;
            Vec2 b = p.pos; move(b, {0, v.y}, 5, false); if (supported(b)) p.pos = b;
        }
        move(p.pos, p.push, 5, false);
    }
    // caught on a corner while walking straight: slip round it instead of stopping
    if (p.state == Player::Free && p.moving && dist(before, p.pos) < .2f && std::max(std::abs(p.facing.x), std::abs(p.facing.y)) > .9f) {
        Vec2 ahead = std::abs(p.facing.x) > .9f ? Vec2{p.facing.x > 0 ? 1.f : -1.f, 0} : Vec2{0, p.facing.y > 0 ? 1.f : -1.f}, side{ahead.y, ahead.x};
        for (float s = 1; s <= CORNER; s++) for (float way : {1.f, -1.f}) {
            Vec2 q = p.pos + side * (s * way);
            if (bodyBlocked(q, 5, false) || bodyBlocked(q + ahead * 3, 5, false) || (map_.gaps && !supported(q + ahead * 3))) continue;
            move(p.pos, side * (way * std::min(s, v.len())), 5, false);
            s = CORNER; break;
        }
    }
    p.push = p.push * .8f;
}

// ---------------------------------------------------------------- currents

Vec2 Game::flow(size_t i) const {
    auto& o = map_.objects[i];
    if (o.type != "current" || !active_[i]) return {};
    if (o.boss.empty()) return o.flow;
    bool running = false;
    enemies_.each([&](const Enemy& e) { running |= e.def->id == o.boss && e.awake() && e.phase > 1; });
    return running ? o.flow * tide_ : Vec2{};
}

Vec2 Game::currentAt(Vec2 p) const {
    Vec2 sum;
    for (size_t i = 0; i < map_.objects.size(); i++) if (map_.objects[i].type == "current" && map_.objects[i].rect.contains(p)) sum += flow(i);
    return sum;
}

// Would a stream here carry off someone this fast? Currents that only run in a boss fight do not count: there is no going round those.
bool Game::sweptAway(Vec2 p, float speed) const {
    if (!map_.sea) return false;
    Vec2 sum;
    for (size_t i = 0; i < map_.objects.size(); i++) if (auto& o = map_.objects[i]; o.type == "current" && o.boss.empty() && o.rect.contains(p)) sum += flow(i);
    return sum.len() >= speed;
}

// Currents push everyone who stands in them, awake or not. Only bosses are too heavy.
void Game::currentStep() {
    if (!map_.sea) return;
    if (player_.state != Player::Vault && player_.state != Player::Dead) {
        Vec2 c = currentAt(player_.pos);
        if (c.len() > 0) move(player_.pos, c * (1 - std::min(.8f, charms(&ItemDef::currentResist))), 5);
    }
    enemies_.each([&](Enemy& e) {
        if (e.def->boss() || e.state == Enemy::Dead) return;
        Vec2 c = currentAt(e.pos);
        if (c.len() > 0) move(e.pos, c, e.def->halfWidth);
    });
}

// ---------------------------------------------------------------- the cloud sea

// A drifting cloud glides from its own place to its point and back, resting a while at each end.
Rect Game::cloudAt(size_t i, uint64_t t) const {
    auto& o = map_.objects[i];
    Rect r = o.rect;
    if (o.period <= 0) return r;
    double pause = std::max(0.f, o.pause), cycle = 2 * (o.period + pause), u = std::fmod((double)t, cycle);
    double s = u < pause ? 0 : u < pause + o.period ? (u - pause) / o.period : u < 2 * pause + o.period ? 1 : 1 - (u - 2 * pause - o.period) / o.period;
    s = s * s * (3 - 2 * s);
    r.x += (float)((o.point.x - o.rect.x) * s); r.y += (float)((o.point.y - o.rect.y) * s);
    return r;
}

// Standing counts the feet, not a point: they rest on a cloud while a third of their width overlaps it (task 13).
static bool feetOn(Rect c, Vec2 p) {
    const float half = 5, third = 2 * half / 3;
    float over = std::min(p.x + half, c.x + c.w) - std::max(p.x - half, c.x);
    return over >= third && p.y - 2 >= c.y && p.y - 2 < c.y + c.h;
}

bool Game::cloudAboutToMove(size_t i) const {
    auto& o = map_.objects[i];
    if (o.period <= 0 || o.pause <= 0) return false;
    double pause = o.pause, half = o.period + pause, u = std::fmod((double)mapTicks_, 2 * half), into = std::fmod(u, half);
    return into < pause && into >= pause - CLOUD_SHIMMER;
}

bool Game::onCloud(Vec2 p) const {
    for (size_t i = 0; i < map_.objects.size(); i++)
        if (map_.objects[i].type == "cloud" && active_[i] && feetOn(cloudAt(i, mapTicks_), p)) return true;
    return false;
}

bool Game::supported(Vec2 p) const {
    if (!map_.gaps) return true;
    if (cell((int)std::floor(p.x / TILE), (int)std::floor((p.y - 2) / TILE)) != Cell::Gap) return true;
    return onCloud(p);
}

// Clouds carry whoever stands on them.
void Game::cloudStep() {
    if (!map_.gaps) return;
    auto& p = player_;
    if (p.state == Player::Vault || p.state == Player::Dead) return;
    for (size_t i = 0; i < map_.objects.size(); i++) {
        if (map_.objects[i].type != "cloud" || !active_[i]) continue;
        Rect was = cloudAt(i, mapTicks_ - 1), now = cloudAt(i, mapTicks_);
        if (!feetOn(was, p.pos)) continue;
        move(p.pos, {now.x - was.x, now.y - was.y}, 5, false);
        return;
    }
}

// Whoever is over the cloud sea with nothing under them falls. The player comes back where the ground was last firm, a little hurt;
// an enemy is gone for good. Everyone has a moment's grace (task 13), and boots that stand on air give a longer one.
void Game::footing() {
    if (!map_.gaps) return;
    auto& p = player_;
    if (p.state == Player::Vault || p.state == Player::Dead) p.air = 0;
    else if (supported(p.pos)) {
        p.air = 0;
        bool firm = !onCloud(p.pos);
        for (Vec2 d : {Vec2{7, 0}, Vec2{-7, 0}, Vec2{0, 7}, Vec2{0, -5}}) firm = firm && supported(p.pos + d) && !onCloud(p.pos + d);
        if (firm) p.safe = p.pos;
    } else if (++p.air > std::max(AIR_GRACE, (int)charms(&ItemDef::airTicks))) fall();
    enemies_.each([&](Enemy& e) {
        if (e.state == Enemy::Dead || e.def->flies || e.def->boss() || supported(e.pos)) return;
        emit("fell", e.def->id, e.pos);
        killEnemy(e, false);   // what it carried falls with it
    });
}

void Game::fall() {
    auto& p = player_;
    bool fight = false;   // a fall costs less while no enemy is awake (task 13)
    enemies_.each([&](const Enemy& e) { fight |= e.state != Enemy::Dead && e.state != Enemy::Idle && e.state != Enemy::Patrol && e.state != Enemy::Return; });
    float cost = maxHealth() * (fight ? .15f : .05f) * (1 - std::min(.9f, charms(&ItemDef::fallSaving)));
    p.hp -= cost; p.air = 0; p.push = {}; p.cloudDash = false; p.attack = nullptr;
    emit("fell", "", p.pos, cost);
    if (p.hp <= 0) { p.hp = 0; p.state = Player::Dead; p.t = 0; emit("player_died", "", p.pos); return; }
    p.pos = nearestOpen(p.safe, false);
    if (!supported(p.pos)) p.pos = nearestOpen(respawnMap_ == map_.id ? respawnPos_ : p.safe);
    p.state = Player::Hurt; p.t = 0; p.stun = 30; p.mercy = 60;
    emit("landed", "", p.pos);
}

// The Ebb-Tide Staff: a heavy blow sends a wave ahead. It soaks whatever it reaches, puts out lightning that has not struck yet,
// washes javelins out of the air and drowns spark gates.
void Game::wave() {
    auto& p = player_;
    float len = charms(&ItemDef::wave);
    if (len <= 0) return;
    AttackDef lane; lane.shape = AttackDef::Lane; lane.reach = len; lane.width = 22;
    const AttackDef& hit = content_->attacks.at("ebb_wave");
    emit("wave", "", p.pos + p.facing * (len / 2), len);
    enemies_.each([&](Enemy& e) {
        if (e.state == Enemy::Dead) return;
        if (e.state == Enemy::Attack && e.attack->element == "lightning" && e.t <= e.attack->windup && e.attack->atTarget && inShape(lane, p.pos, p.facing, {}, e.aimPoint, 10)) {
            e.state = Enemy::Circle; e.t = 0; e.attack = nullptr; e.token = 0; e.rest = 30;
            emit("fizzled", e.def->id, e.aimPoint);
        }
        if (!inShape(lane, p.pos, p.facing, {}, e.pos, e.def->radius)) return;
        e.wet = WET_TICKS;
        if (!inShape(*p.attack, p.pos, p.facing, {}, e.pos, e.def->radius)) { e.hitBySwing = p.swing; hitEnemy(e, hit, p.pos); }
    });
    projectiles_.each([&](Projectile& s) {
        if (s.attack->element == "lightning" && inShape(lane, p.pos, p.facing, {}, s.pos + Vec2{0, 6}, 6)) { emit("fizzled", s.attack->id, s.pos); projectiles_.remove(s.handle); }
    });
    for (size_t i = 0; i < map_.objects.size(); i++) {
        auto& o = map_.objects[i];
        if (o.douse.empty() || !active_[i] || world_.flag(o.douse)) continue;
        Vec2 c = o.rect.centre() + Vec2{0, 6};
        if (!inShape(lane, p.pos, p.facing, {}, c, std::max(o.rect.w, o.rect.h) / 2)) continue;
        world_.flags[o.douse] = 1; dirty_ = true;
        emit("doused", o.id, o.rect.centre());
    }
}

// ---------------------------------------------------------------- lava

// Lava flows across a stretch of ground and cools again, on a cycle that can be learned. While it flows the ground is a wall;
// whoever stands there when it comes is burned and thrown clear.
void Game::lavaStep() {
    bool changed = false;
    for (size_t i = 0; i < map_.objects.size(); i++) {
        auto& o = map_.objects[i];
        if (o.type != "lava") continue;
        double t = lavaClock(i);
        bool hot = active_[i] && o.period > 0 && t >= 0 && std::fmod(t, (double)o.period) < o.pause;
        if (hot == (bool)lavaHot_[i]) continue;
        lavaHot_[i] = hot; changed = true;
        emit(hot ? "lava_flowed" : "lava_cooled", o.id, o.rect.centre());
    }
    if (!changed) return;
    hotCells_.assign((size_t)map_.width * map_.height, 0);
    for (size_t i = 0; i < map_.objects.size(); i++) {
        if (!lavaHot_[i]) continue;
        Rect r = map_.objects[i].rect;
        for (int y = (int)(r.y / TILE); y < (int)std::ceil((r.y + r.h) / TILE); y++)
            for (int x = (int)(r.x / TILE); x < (int)std::ceil((r.x + r.w) / TILE); x++)
                if (x >= 0 && y >= 0 && x < map_.width && y < map_.height) hotCells_[(size_t)y * map_.width + x] = 1;
    }
    auto& p = player_;
    if (p.state != Player::Dead && p.state != Player::Vault && bodyBlocked(p.pos, 5, false)) {
        float cost = maxHealth() * .2f;
        p.hp -= cost; p.attack = nullptr; p.cloudDash = false;
        emit("burned", "", p.pos, cost);
        if (p.hp <= 0) { p.hp = 0; p.state = Player::Dead; p.t = 0; emit("player_died", "", p.pos); }
        else { p.pos = nearestOpen(p.pos, false); p.state = Player::Hurt; p.t = 0; p.stun = 24; p.mercy = 50; }
    }
    enemies_.each([&](Enemy& e) {
        if (e.state == Enemy::Dead || !bodyBlocked(e.pos, e.def->halfWidth, false)) return;
        if (!e.def->boss()) e.hp -= e.def->hp * .3f;
        emit("burned", e.def->id, e.pos);
        e.pos = nearestOpen(e.pos, false); e.path.clear();
    });
}

double Game::lavaClock(size_t i) const {
    auto& o = map_.objects[i];
    if (o.boss.empty()) return (double)mapTicks_ + o.delay;
    double since = -1;   // a boss's hazard keeps its own clock from the start of the second phase, so its first flow is always warned
    enemies_.each([&](const Enemy& e) { if (e.def->id == o.boss && e.awake() && e.phase > 1) since = (double)e.phaseSince; });
    return since < 0 ? -1e18 : (double)mapTicks_ - since - 90 - o.delay;
}

float Game::lavaWarning(size_t i) const {
    auto& o = map_.objects[i];
    if (o.type != "lava" || !active_[i] || lavaFlowing(i) || o.period <= 0) return 0;
    double t = lavaClock(i), left = t < 0 ? -t : o.period - std::fmod(t, (double)o.period);   // ticks until it flows again
    return left > 90 ? 0.f : (float)(1 - left / 90);
}

// ---------------------------------------------------------------- habits

// What the player does in a fight, kept in the save as flags: which side they dodge to, which blows they like, how close they stand.
void Game::record(Player::Action a, Vec2 aim) {
    auto& p = player_;
    auto& f = world_.flags;
    if (a == Player::DodgeAction) {
        Vec2 to = aim.len() > .1f ? aim.norm() : p.facing;
        float cross = p.facing.x * to.y - p.facing.y * to.x;   // below zero: to the player's left
        f["rec.dodges"]++;
        if (cross < -.3f) f["rec.dodge_left"]++; else if (cross > .3f) f["rec.dodge_right"]++;
        return;
    }
    f[a == Player::Light ? "rec.light" : "rec.heavy"]++;
    float nearest = 1e9f;
    enemies_.each([&](const Enemy& e) { if (e.awake()) nearest = std::min(nearest, dist(e.pos, p.pos)); });
    if (nearest < 150) { f["rec.range_sum"] += (int)std::lround(nearest); f["rec.range_n"]++; }
}

float Game::mirrorPower() const { return std::clamp(.6f + .25f * weaponMultiplier() * (1 + charms(&ItemDef::damageBonus)), .85f, 1.5f); }

float Game::mirrorDistance(const EnemyDef& d) const {
    int n = world_.flag("rec.range_n");
    if (n < 5) return d.keepDistance;
    return std::clamp((float)world_.flag("rec.range_sum") / n, 18.f, 56.f);
}

// ---------------------------------------------------------------- hits

bool Game::inShape(const AttackDef& a, Vec2 o, Vec2 f, Vec2 aim, Vec2 target, float r) const {
    // bodies are hit at the chest, a little above the feet
    o.y -= 6; target.y -= 6;
    Vec2 d = target - o;
    switch (a.shape) {
        case AttackDef::Arc: {
            if (d.len() > a.reach + r) return false;
            if (d.len() < r + 4) return true;
            float half = a.degrees * PI_F / 360 + std::asin(std::min(1.f, r / std::max(r, d.len())));
            return std::acos(std::clamp(d.norm().dot(f), -1.f, 1.f)) <= half;
        }
        case AttackDef::Circle: {
            Vec2 c = a.atTarget ? Vec2{aim.x, aim.y - 6} : o;
            return dist(c, target) <= a.reach + r;
        }
        case AttackDef::Lane: {
            float along = d.dot(f), across = std::abs(d.x * -f.y + d.y * f.x);
            return along > -r && along < a.reach + r && across < a.width / 2 + r;
        }
        case AttackDef::Lanes: {
            float along = d.dot(f), across = d.x * -f.y + d.y * f.x;
            if (along <= -r || along >= a.reach + r) return false;
            for (int i = 0; i < a.lanes; i++) if (std::abs(across - (i - (a.lanes - 1) / 2.f) * a.spacing) < a.width / 2 + r) return true;
            return false;
        }
        case AttackDef::Ring: {
            Vec2 c = a.atTarget ? Vec2{aim.x, aim.y - 6} : o;
            float l = dist(c, target);
            return l >= a.innerReach - r && l <= a.reach + r;
        }
        case AttackDef::Cross: {
            float along = std::abs(d.dot(f)), across = std::abs(d.x * -f.y + d.y * f.x);
            return (along < a.reach + r && across < a.width / 2 + r) || (across < a.reach + r && along < a.width / 2 + r);
        }
        default: return false;
    }
}

void Game::hitDetection() {
    auto& p = player_;
    if (p.state == Player::Attack && p.t == p.attack->windup + 1 && p.attack->id == "player_heavy") wave();
    if (p.state == Player::Attack && p.t > p.attack->windup && p.t <= p.attack->windup + p.attack->active)
        enemies_.each([&](Enemy& e) {
            if (e.state == Enemy::Dead || e.hitBySwing == p.swing) return;
            if (!inShape(*p.attack, p.pos, p.facing, {}, e.pos, e.def->radius)) return;
            e.hitBySwing = p.swing;
            hitEnemy(e, *p.attack, p.pos);
        });
    enemies_.each([&](Enemy& e) {
        if (e.state != Enemy::Attack || e.attack->hitAt(e.t) < 0) return;
        if (e.attack->shape == AttackDef::Projectile) { if (e.t == e.attack->windup + 1) enemyFire(e); return; }
        int strike = e.attack->hitAt(e.t);
        if (ally_.def && ally_.hp > 0 && e.allyHits <= strike && inShape(*e.attack, e.pos, e.facing, e.aimPoint, ally_.pos, 5)) {   // the ally is in the way
            e.allyHits = strike + 1;
            float amount = e.attack->damage * e.weakDamage;
            ally_.hp -= amount; ally_.flash = 8;
            emit("ally_struck", ally_.def->id, ally_.pos, amount);
            if (ally_.hp <= 0) { emit("message", ally_.def->down, ally_.pos); emit("ally_down", ally_.def->id, ally_.pos); }
        }
        if (e.hitsDone > strike || p.invincible()) return;
        if (!inShape(*e.attack, e.pos, e.facing, e.aimPoint, p.pos, 5)) return;
        e.hitsDone = strike + 1;
        Vec2 from = e.attack->atTarget ? e.aimPoint : e.pos;
        AttackDef blow = *e.attack;
        if (e.def->mirror) blow.damage *= mirrorPower();
        blow.damage *= e.weakDamage;
        if (e.attack->sideways) {   // aside, towards whichever side the player is on
            Vec2 side{-e.facing.y, e.facing.x};
            from = p.pos - side * ((p.pos - e.pos).dot(side) >= 0 ? 1.f : -1.f);
        }
        hitPlayer(blow, from);
    });
}

void Game::hitEnemy(Enemy& e, const AttackDef& a, Vec2 from) {
    Vec2 dir = (e.pos - from).norm();
    float amount = damage(a.damage, (player_.disarmed > 0 ? BARE_HANDS : weaponMultiplier()) * (1 + charms(&ItemDef::damageBonus)), character_.strength, e.def->defense + (e.def->mirror ? defense() * .5f : 0));   // a mirror wears what the player wears
    float stagger = a.stagger * e.weakStagger;
    if (e.def->blockDegrees > 0 && e.state != Enemy::Staggered && !(e.state == Enemy::Attack && e.t > e.attack->windup)) {
        float angle = std::acos(std::clamp((from - e.pos).norm().dot(e.facing), -1.f, 1.f)) * 180 / PI_F;
        if (angle < e.def->blockDegrees / 2) { amount = std::max(1.f, amount * .15f); emit("blocked", e.def->id, e.pos, amount); }
    }
    e.hp -= amount;
    e.flash = 8;
    if (a.element == "water") e.wet = WET_TICKS;
    if (!e.def->boss()) e.push += dir * (a.knockback * (e.def->minion() ? 1.f : .4f));
    player_.spiritPoints = std::min(maxSpirit(), player_.spiritPoints + (a.spirit ? 0 : 3));
    emit("enemy_hit", e.def->id, e.pos, amount);
    if (!e.awake()) wake(e);
    if (e.hp <= 0) return;
    if (e.state != Enemy::Staggered && (e.stagger += stagger) >= e.def->staggerMax) {
        e.stagger = 0; e.state = Enemy::Staggered; e.t = 0; e.attack = nullptr; e.token = 0;
        emit("staggered", e.def->id, e.pos);
    }
}

void Game::hitPlayer(const AttackDef& a, Vec2 from) {
    auto& p = player_;
    if (p.invincible()) return;
    float amount = damage(a.damage, 1, 0, defense()) * difficulty().damageTaken;
    bool bolt = a.element == "lightning", steady = bolt && charms(&ItemDef::lightningGuard) > 0;
    if (bolt) amount *= 1 - std::min(.8f, charms(&ItemDef::lightningResist));
    p.hp -= amount;
    p.push = (p.pos - from).norm() * (a.knockback * (steady ? .3f : 1.f));
    emit("player_hit", a.id, p.pos, amount);
    if (a.disarm > 0 && p.hp > 0) { p.disarmed = a.disarm; emit("message", "ui.disarmed", p.pos); }
    if (p.hp <= 0) { p.hp = 0; p.state = Player::Dead; p.t = 0; p.attack = nullptr; emit("player_died", "", p.pos); return; }
    if (steady) { p.mercy = 20; emit("shrugged", a.id, p.pos); return; }   // the golden mail takes the shock: it hurts, but nothing stops
    p.attack = nullptr;
    p.stun = bolt ? a.stun : 0;
    if (p.stun > 0) emit("stunned", a.id, p.pos, (float)p.stun);
    p.state = Player::Hurt; p.t = 0; p.mercy = std::max(HURT_TICKS, p.stun) + 14;
}

void Game::enemyFire(Enemy& e) {
    auto& a = *e.attack;
    float base = std::atan2(e.facing.y, e.facing.x);
    for (int i = 0; i < a.projectileCount; i++) {
        auto* s = projectiles_.add();
        if (!s) return;
        float ang = base + (i - (a.projectileCount - 1) / 2.f) * a.spread * PI_F / 180;
        s->attack = &a; s->scale = e.weakDamage; s->pos = e.pos + e.facing * 8; s->from = e.pos; s->vel = Vec2{std::cos(ang), std::sin(ang)} * a.projectileSpeed;
        s->life = (int)(a.reach / std::max(.1f, a.projectileSpeed));
    }
    emit("fired", a.id, e.pos);
}

void Game::projectileStep() {
    projectiles_.each([&](Projectile& s) {
        s.pos += s.vel;
        bool gone = --s.life <= 0 || cell((int)std::floor(s.pos.x / TILE), (int)std::floor((s.pos.y - 2) / TILE)) == Cell::Solid;
        if (!gone && dist(s.pos, player_.pos) < 9 && !player_.invincible()) {
            AttackDef blow = *s.attack; blow.damage *= s.scale;
            hitPlayer(blow, s.pos - s.vel * 4); gone = true;
        }
        if (!gone && ally_.def && ally_.hp > 0 && dist(s.pos, ally_.pos) < 9) {
            ally_.hp -= s.attack->damage * s.scale; ally_.flash = 8; gone = true;
            if (ally_.hp <= 0) { emit("message", ally_.def->down, ally_.pos); emit("ally_down", ally_.def->id, ally_.pos); }
        }
        if (gone) { emit("projectile_gone", s.attack->id, s.pos); projectiles_.remove(s.handle); }
    });
}

void Game::pickupStep() {
    pickups_.each([&](Pickup& k) {
        k.t++;
        if (k.t < 20 || player_.state == Player::Dead) return;
        float d = dist(k.pos, player_.pos);
        if (d < 40) k.pos += (player_.pos - k.pos).norm() * std::min(d, 3.f);
        if (d > 8) return;
        if (k.item.empty()) { character_.pearls += tithe(k.count); emit("pearls_gained", "", k.pos, (float)k.count); }
        else give(k.item, k.count);
        pickups_.remove(k.handle);
    });
}

// ---------------------------------------------------------------- deaths and drops

void Game::killEnemy(Enemy& e, bool drops) {
    e.state = Enemy::Dead; e.t = 0; e.token = 0; e.attack = nullptr; e.hp = 0;
    if (!e.spawnId.empty()) (e.once ? world_.changed : world_.defeated).insert(map_.id + "/" + e.spawnId);
    gainEssence(e.def->essence);
    player_.spiritPoints = std::min(maxSpirit(), player_.spiritPoints + charms(&ItemDef::killSpirit));
    player_.stamina = std::min(maxStamina(), player_.stamina + charms(&ItemDef::killStamina));
    int pearls = drops ? rng_.range(e.def->pearlsMin, e.def->pearlsMax) : 0;   // rolled every time, so the dice stay in step
    if (!e.spawnId.empty() && !world_.paid.insert(map_.id + "/" + e.spawnId).second) pearls = 0;   // only a first defeat pays
    if (map_.kind == "encounter") pearls /= 4;   // encounters are new every time: a quarter
    if (pearls > 0) if (auto* k = pickups_.add()) { k->pos = e.pos + Vec2{-5, 2}; k->count = pearls; }
    if (drops && rng_.chance(e.def->peachChance)) if (auto* k = pickups_.add()) { k->pos = e.pos + Vec2{6, 3}; k->item = "peach"; k->count = 1; }
    emit("enemy_killed", e.def->id, e.pos);
    if (e.group.empty()) return;
    bool left = false;
    enemies_.each([&](Enemy& o) { left |= o.group == e.group && o.state != Enemy::Dead; });
    if (!left) emit("group_cleared", e.group, e.pos);
}

void Game::deathsAndDrops() {
    if (player_.state == Player::Dead) {
        projectiles_.clear();
        return;
    }
    enemies_.each([&](Enemy& e) {
        if (e.state != Enemy::Dead && e.hp <= 0) killEnemy(e);
        else if (e.state == Enemy::Dead && e.t > 150) enemies_.remove(e.handle);
    });
}

}  // namespace sm
