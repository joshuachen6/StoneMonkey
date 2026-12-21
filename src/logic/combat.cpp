// Player states, hit detection, damage, projectiles and pickups.
#include "game.h"

namespace sm {

static constexpr float WALK = 1.5f, SPRINT = 2.3f, DODGE_SPEED = 4.2f, SPRINT_COST = 12.f / 60, SPRINT_AGAIN = 20, CORNER = 7, STAMINA_REFILL = 35.f / 60;

float Game::damage(float base, float weapon, int strength, float defense) {
    float attack = base * weapon * (1 + 0.03f * strength);
    return std::max(1.f, attack * 100 / (100 + std::max(0.f, defense)));
}

bool Player::invincible() const {
    return mercy > 0 || state == Vault || state == Dead || (state == Dodge && t <= Game::DODGE_INVINCIBLE);
}

// ---------------------------------------------------------------- commands and states

void Game::playerCommands(const Input& in) {
    auto& p = player_;
    if (p.bufferTicks > 0 && --p.bufferTicks == 0) p.buffered = Player::None;
    auto want = [&](Player::Action a) { p.buffered = a; p.bufferTicks = INPUT_BUFFER + 1; p.bufferAim = a == Player::DodgeAction ? in.move : in.aim; };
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
    if (a == Player::DodgeAction) {
        if (!spend(25 * (1 - std::min(.6f, charms(&ItemDef::dodgeSaving))))) return;
        p.to = aim.len() > .1f ? aim.norm() : p.facing;
        p.facing = p.to; p.state = Player::Dodge; p.t = 0;
        emit("dodge", "", p.pos);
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
        def = &content_->attacks.at(content_->powers.at("growing_staff").attack);
        if (p.spiritPoints < def->spirit) { emit("denied", "ui.no_spirit", p.pos); return; }
    } else def = &content_->attacks.at(a == Player::Light ? "player_light" : "player_heavy");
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
    p.sinceStamina++;
    if (p.sinceStamina > STAMINA_DELAY) p.stamina = std::min(maxStamina(), p.stamina + STAMINA_REFILL * (1 + charms(&ItemDef::staminaRegen)));
    auto finish = [&](int total) { if (p.t >= total) { p.state = Player::Free; p.t = 0; p.attack = nullptr; } };
    switch (p.state) {
        // t is 1 on the tick an action begins: windup is 1..W, active is W+1..W+A, then recovery
        case Player::Attack:
            if (p.t == p.attack->windup + 1) emit("swing", p.attack->id, p.pos);
            finish(p.attack->total());
            break;
        case Player::Dodge: finish(DODGE_INVINCIBLE + DODGE_RECOVERY); break;
        case Player::Eat:
            if (p.t == EAT_WINDUP) {
                give("peach", -1);
                float heal = std::max(content_->items.at("peach").heal, maxHealth() * .45f);
                p.hp = std::min(maxHealth(), p.hp + heal);
                emit("healed", "", p.pos);
            }
            finish(EAT_WINDUP + EAT_RECOVERY);
            break;
        case Player::Hurt: finish(HURT_TICKS); break;
        case Player::Vault:
            if (p.t > 34) { p.state = Player::Free; p.t = 0; p.pos = nearestOpen(p.to); emit("landed", "", p.pos); }
            break;
        case Player::Dead:
            if (p.t == 150) {   // back to the last shrine with everything kept
                std::string map = respawnMap_; Vec2 pos = respawnPos_;
                world_.defeated.clear();
                if (enterMap(map, "")) placePlayer(pos);
                p.hp = maxHealth(); p.stamina = maxStamina(); p.spiritPoints = maxSpirit();
                if (character_.count("peach") < 3) give("peach", 3 - character_.count("peach"));
                emit("respawned");
            }
            break;
        default: break;
    }
}

// ---------------------------------------------------------------- movement

bool Game::bodyBlocked(Vec2 p, float hw) const {
    int x0 = (int)std::floor((p.x - hw) / TILE), x1 = (int)std::floor((p.x + hw - .01f) / TILE);
    int y0 = (int)std::floor((p.y - 6) / TILE), y1 = (int)std::floor((p.y - .01f) / TILE);
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) if (cell(x, y) != Cell::Open) return true;
    return false;
}

// Moves the rectangle at the feet: horizontally, resolve, then vertically, resolve.
bool Game::move(Vec2& pos, Vec2 d, float hw) const {
    d.x = std::clamp(d.x, -MAX_SPEED, MAX_SPEED); d.y = std::clamp(d.y, -MAX_SPEED, MAX_SPEED);
    bool free = true;
    if (bodyBlocked(pos, hw)) { pos = nearestOpen(pos); return false; }
    Vec2 n{pos.x + d.x, pos.y};
    if (bodyBlocked(n, hw)) {
        free = false;
        n.x = d.x > 0 ? std::floor((n.x + hw) / TILE) * TILE - hw : std::ceil((n.x - hw) / TILE) * TILE + hw;
        if (bodyBlocked(n, hw) || std::abs(n.x - pos.x) > std::abs(d.x)) n.x = pos.x;
    }
    n.y = pos.y + d.y;
    if (bodyBlocked(n, hw)) {
        free = false;
        n.y = d.y > 0 ? std::floor(n.y / TILE) * TILE : std::ceil((n.y - 6) / TILE) * TILE + 6;
        if (bodyBlocked(n, hw) || std::abs(n.y - pos.y) > std::abs(d.y)) n.y = pos.y;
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
        if (cell(cx, cy) == Cell::Open) { v = dir * speed; p.facing = dir.norm(); p.moving = true; }
    } else if (p.state == Player::Dodge) {
        float k = p.t <= DODGE_INVINCIBLE ? 1.f : .25f;
        v = p.to * (DODGE_SPEED * k);
    } else if (p.state == Player::Attack && p.t > p.attack->windup && p.t <= p.attack->windup + p.attack->active) {
        v = p.facing * p.attack->lunge;
    } else if (p.state == Player::Eat && in.move.len() > .1f) {
        v = in.move.norm() * .5f; p.moving = true;
    }
    p.vel = v;
    Vec2 before = p.pos;
    move(p.pos, v + p.push, 5);
    // caught on a corner while walking straight: slip round it instead of stopping
    if (p.state == Player::Free && p.moving && dist(before, p.pos) < .2f && std::max(std::abs(p.facing.x), std::abs(p.facing.y)) > .9f) {
        Vec2 ahead = std::abs(p.facing.x) > .9f ? Vec2{p.facing.x > 0 ? 1.f : -1.f, 0} : Vec2{0, p.facing.y > 0 ? 1.f : -1.f}, side{ahead.y, ahead.x};
        for (float s = 1; s <= CORNER; s++) for (float way : {1.f, -1.f}) {
            Vec2 q = p.pos + side * (s * way);
            if (bodyBlocked(q, 5) || bodyBlocked(q + ahead * 3, 5)) continue;
            move(p.pos, side * (way * std::min(s, v.len())), 5);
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
        if (e.hitsDone > strike || p.invincible()) return;
        if (!inShape(*e.attack, e.pos, e.facing, e.aimPoint, p.pos, 5)) return;
        e.hitsDone = strike + 1;
        Vec2 from = e.attack->atTarget ? e.aimPoint : e.pos;
        if (e.attack->sideways) {   // aside, towards whichever side the player is on
            Vec2 side{-e.facing.y, e.facing.x};
            from = p.pos - side * ((p.pos - e.pos).dot(side) >= 0 ? 1.f : -1.f);
        }
        hitPlayer(*e.attack, from);
    });
}

void Game::hitEnemy(Enemy& e, const AttackDef& a, Vec2 from) {
    Vec2 dir = (e.pos - from).norm();
    float amount = damage(a.damage, weaponMultiplier() * (1 + charms(&ItemDef::damageBonus)), character_.strength, e.def->defense);
    float stagger = a.stagger;
    if (e.def->blockDegrees > 0 && e.state != Enemy::Staggered && !(e.state == Enemy::Attack && e.t > e.attack->windup)) {
        float angle = std::acos(std::clamp((from - e.pos).norm().dot(e.facing), -1.f, 1.f)) * 180 / PI_F;
        if (angle < e.def->blockDegrees / 2) { amount = std::max(1.f, amount * .15f); emit("blocked", e.def->id, e.pos, amount); }
    }
    e.hp -= amount;
    e.flash = 8;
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
    p.hp -= amount;
    p.push = (p.pos - from).norm() * a.knockback;
    p.attack = nullptr;
    emit("player_hit", a.id, p.pos, amount);
    if (p.hp <= 0) { p.hp = 0; p.state = Player::Dead; p.t = 0; emit("player_died", "", p.pos); }
    else { p.state = Player::Hurt; p.t = 0; p.mercy = HURT_TICKS + 14; }
}

void Game::enemyFire(Enemy& e) {
    auto& a = *e.attack;
    float base = std::atan2(e.facing.y, e.facing.x);
    for (int i = 0; i < a.projectileCount; i++) {
        auto* s = projectiles_.add();
        if (!s) return;
        float ang = base + (i - (a.projectileCount - 1) / 2.f) * a.spread * PI_F / 180;
        s->attack = &a; s->pos = e.pos + e.facing * 8; s->from = e.pos; s->vel = Vec2{std::cos(ang), std::sin(ang)} * a.projectileSpeed;
        s->life = (int)(a.reach / std::max(.1f, a.projectileSpeed));
    }
    emit("fired", a.id, e.pos);
}

void Game::projectileStep() {
    projectiles_.each([&](Projectile& s) {
        s.pos += s.vel;
        bool gone = --s.life <= 0 || cell((int)std::floor(s.pos.x / TILE), (int)std::floor((s.pos.y - 2) / TILE)) == Cell::Solid;
        if (!gone && dist(s.pos, player_.pos) < 9 && !player_.invincible()) { hitPlayer(*s.attack, s.pos - s.vel * 4); gone = true; }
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
        if (k.item.empty()) { character_.pearls += k.count; emit("pearls_gained", "", k.pos, (float)k.count); }
        else give(k.item, k.count);
        pickups_.remove(k.handle);
    });
}

// ---------------------------------------------------------------- deaths and drops

void Game::killEnemy(Enemy& e) {
    e.state = Enemy::Dead; e.t = 0; e.token = 0; e.attack = nullptr; e.hp = 0;
    if (!e.spawnId.empty()) (e.once ? world_.changed : world_.defeated).insert(map_.id + "/" + e.spawnId);
    gainEssence(e.def->essence);
    player_.spiritPoints = std::min(maxSpirit(), player_.spiritPoints + charms(&ItemDef::killSpirit));
    int pearls = rng_.range(e.def->pearlsMin, e.def->pearlsMax);
    if (pearls > 0) if (auto* k = pickups_.add()) { k->pos = e.pos + Vec2{-5, 2}; k->count = pearls; }
    if (rng_.chance(e.def->peachChance)) if (auto* k = pickups_.add()) { k->pos = e.pos + Vec2{6, 3}; k->item = "peach"; k->count = 1; }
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
