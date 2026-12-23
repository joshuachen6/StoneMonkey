#pragma once
#include <algorithm>
#include <filesystem>
#include <chrono>
#include <fstream>
#include <iostream>
#include "doctest.h"
#include "game.h"

using namespace sm;

inline const Content& content() { static Content c = Content::load(SM_SOURCE_DIR); return c; }

// Reaches into private state so tests can set up a situation directly.
struct sm::Game::Debug {
    static Player& player(Game& g) { return g.player_; }
    static Character& character(Game& g) { return g.character_; }
    static World& world(Game& g) { return g.world_; }
    static Pool<Enemy, 64>& enemies(Game& g) { return g.enemies_; }
    static Vec2& marker(Game& g) { return g.marker_; }
    static void refresh(Game& g) { g.refreshObjects(); }
    static void place(Game& g, Vec2 p) { g.placePlayer(p); }
    static void hit(Game& g, const std::string& attack, Vec2 from) { g.hitPlayer(g.content().attacks.at(attack), from); }
    static void strike(Game& g, Enemy& e, const std::string& attack) { g.hitEnemy(e, g.content().attacks.at(attack), g.player_.pos); }
    static MapData& map(Game& g) { return g.map_; }
    static void openShop(Game& g, const std::string& id) { g.shop_ = &g.content().shops.at(id); g.modes_.push_back(Mode::Shop); }
    static void dialogue(Game& g) { while (g.mode() == Mode::Dialogue) { g.node_ = nullptr; g.modes_.pop_back(); } }
};
using D = Game::Debug;

inline void step(Game& g, int n, Input in = {}) { for (int i = 0; i < n; i++) { g.update(in); in.clearPresses(); } }

// A quiet flat place: an encounter map with its enemies removed.
inline Game arena(uint64_t seed = 1) {
    Game g(content(), nullptr, seed);
    g.newGame();
    D::dialogue(g);
    g.enterMap("ambush_road", "start");
    D::enemies(g).clear();
    D::place(g, {23 * 16.f, 16 * 16.f});
    g.update({});
    g.takeEvents();
    return g;
}

inline Input press(void (*f)(Input&)) { Input i; f(i); return i; }

// Plays like a careful person: dodges when a windup is about to land, otherwise closes in and swings.
// mistakes below zero makes it perfect: it never misses a dodge the timing allows, never starts a swing that would still
// be going when a blow lands, keeps the breath for a dodge, and always punishes an enemy that is recovering or staggered.
struct Bot {
    int mistakes = 0;           // dodge late on every n-th attack; 0 = never; below 0 = perfect play
    static constexpr int SWING = 8 + 5 + 14;   // player_light: windup, active and recovery, in ticks
    int seen = 0;
    const Enemy* target(const Game& g) const {
        const Enemy* best = nullptr; float d = 1e9f;
        g.enemies().each([&](const Enemy& e) { if (e.state != Enemy::Dead && dist(e.pos, g.player().pos) < d) { d = dist(e.pos, g.player().pos); best = &e; } });
        return best;
    }
    Input think(const Game& g) {
        Input in;
        auto& p = g.player();
        auto* e = target(g);
        if (!e) return in;
        Vec2 to = (e->pos - p.pos).norm();
        float d = dist(e->pos, p.pos);
        bool perfect = mistakes < 0;
        int soonest = 1 << 20;   // ticks until the bot must react to the next blow of any enemy close enough to land it
        g.enemies().each([&](const Enemy& o) {
            if (o.state != Enemy::Attack) return;
            auto& a = *o.attack;
            int left = a.windup - o.t;
            for (int h = 1; h < a.hits && left < -2; h++) left = a.windup + h * (a.active + a.gap) - o.t;   // the next cut of the same swing
            if (perfect && left < -2 && !a.then.empty() && !o.followUp) {   // perfect play knows every combo: the next attack is on its way
                int w = 1 << 20; for (auto& id : a.then) w = std::min(w, g.content().attacks.at(id).windup);
                left = a.windup + a.strike() + a.thenAfter + w - o.t;
            }
            if (o.t == 1) seen++;
            int react = a.dodgeable() ? left - 3 : a.atTarget ? left - 40 : a.windup + a.strike() - o.t - 40;   // walking out starts sooner than a dodge
            if (left >= -2 && dist(o.pos, p.pos) < a.maxRange + 30) soonest = std::min(soonest, react);
            if (mistakes > 0 && seen % mistakes == 0) return;
            if (!a.dodgeable() && !a.atTarget) {   // a charge: step out of its lane
                Vec2 d = p.pos - o.pos; float across = d.x * -o.facing.y + d.y * o.facing.x;
                if (o.t <= a.windup + a.strike() && std::abs(across) < a.width / 2 + 14) { in.move = Vec2{-o.facing.y, o.facing.x} * (across < 0 ? -1.f : 1.f); in.sprint = p.stamina > 30; }
                return;
            }
            // a blow aimed at the ground: walk off its mark (perfect play leaves at once, and further)
            if (!a.dodgeable()) { if (left < (perfect ? a.windup + 1 : 40) && dist(p.pos, o.aimPoint) < o.attack->reach + (perfect ? 24 : 14)) { in.move = (p.pos - o.aimPoint).norm(); if (in.move.len() < .1f) in.move = {1, 0}; } return; }
            if (a.shape == AttackDef::Ring && dist(o.pos, p.pos) < a.innerReach - 8) return;   // safe inside the hollow ring
            if (left <= 3 && left >= -2 && dist(o.pos, p.pos) < o.attack->maxRange + 30 && o.attack->shape != AttackDef::Projectile) { in.dodge = true; Vec2 v = (o.pos - p.pos).norm(); in.move = {v.y, -v.x}; }
        });
        if (mistakes <= 0 && !in.dodge)   // lava or falling coins about to come down where the bot stands: walk off the short way
            for (size_t i = 0; i < g.map().objects.size(); i++) {
                auto& o = g.map().objects[i];
                if (o.type != "lava" || g.lavaWarning(i) <= 0) continue;
                Rect r{o.rect.x - 8, o.rect.y - 8, o.rect.w + 16, o.rect.h + 16};
                if (!r.contains(p.pos)) continue;
                Vec2 c = o.rect.centre();
                in.move = r.w < r.h ? Vec2{p.pos.x < c.x ? -1.f : 1.f, 0} : Vec2{0, p.pos.y < c.y ? -1.f : 1.f};
                return in;
            }
        g.projectiles().each([&](const Projectile& s) { if (dist(s.pos, p.pos) < 26 && (p.pos - s.pos).dot(s.vel) > 0) { in.dodge = true; in.move = Vec2{-s.vel.y, s.vel.x}.norm(); } });
        if (in.dodge || in.move.len() > 0) return in;
        if (p.hp < 45 && g.character().count("peach") && d > 60) { in.eat = p.state == Player::Free; return in; }
        bool danger = e->state == Enemy::Attack && e->t <= e->attack->windup + e->attack->strike();
        in.aim = to;
        if (perfect) {
            bool combo = e->state == Enemy::Attack && !e->attack->then.empty() && !e->followUp;           // a combo's recovery is no opening
            bool open = e->state == Enemy::Staggered || (e->state == Enemy::Attack && !danger && !combo);   // recovering: punish
            bool safe = soonest > SWING;                                                           // the swing ends before the bot must react
            float reserve = 25 * (1 - std::min(.6f, g.charms(&ItemDef::dodgeSaving)));
            if (p.hp < 45 && g.character().count("peach") && !open) in.move = to * -1.f;
            else if (d > 24 + e->def->radius * .5f) in.move = danger ? Vec2{} : to;
            else if (safe && p.stamina >= 15 + (open ? 0 : reserve)) in.light = p.state == Player::Free;
            return in;
        }
        if (p.hp < 45 && g.character().count("peach")) in.move = to * -1.f;
        else if (d > 24 + e->def->radius * .5f) in.move = danger ? Vec2{} : to;
        else if (p.stamina > 45 && !danger) in.light = p.state == Player::Free;
        return in;
    }
};

// The setups of task 3 in docs/work_plan.md, written by tools/economy.py --write-setups: what a player has when they reach
// each main boss (half, quarter or none of the side quests before it done), and the expected level on arriving in each region.
inline const nlohmann::json& setups() {
    static nlohmann::json j = [] { std::ifstream f(std::string(SM_SOURCE_DIR) + "/tests/setups.json"); return nlohmann::json::parse(f); }();
    return j;
}
inline const nlohmann::json& bossSetup(const std::string& boss, const std::string& which) {
    static nlohmann::json sides = [] { std::ifstream f(std::string(SM_SOURCE_DIR) + "/tests/side_quests.json"); return nlohmann::json::parse(f); }();
    for (auto& b : sides["bosses"]) if (b.contains("same_fight")) for (auto& o : b["same_fight"]) if (o == boss) return setups().at("bosses").at(b["boss"].get<std::string>()).at(which);
    return setups().at("bosses").at(boss).at(which);
}
inline const nlohmann::json& arrival(const std::string& region) { return setups().at("arrival").at(region); }

// Gives the player a setup: level, points, gear with its upgrades, charms, peaches, and what its side quests left set.
inline void equip(Game& g, const nlohmann::json& s) {
    auto& c = D::character(g);
    c.level = s["level"]; c.vitality = s["vitality"]; c.strength = s["strength"];
    c.items.erase(std::remove_if(c.items.begin(), c.items.end(), [](const ItemStack& i) { return i.id == "peach"; }), c.items.end());
    auto give = [&](const std::string& id, int upgrade) {
        for (auto& i : c.items) if (i.id == id) { i.upgrade = upgrade; return; }
        c.items.push_back({id, 1, upgrade});
    };
    give(s["weapon"], s["weapon_upgrade"]); c.weapon = s["weapon"];
    give(s["armor"], s["armor_upgrade"]); c.armor = s["armor"];
    for (int k = 0; k < 2; k++) {
        c.charm[k] = k < (int)s["charms"].size() ? s["charms"][k].get<std::string>() : "";
        if (!c.charm[k].empty()) give(c.charm[k], 0);
    }
    if (int n = s["peaches"]) c.items.push_back({"peach", n, 0});
    for (auto& [f, v] : s["flags"].items()) D::world(g).flags[f] = v;
    for (auto& p : s["powers"]) D::world(g).powers.insert(p.get<std::string>());
    D::player(g).hp = g.maxHealth(); D::player(g).stamina = g.maxStamina();
}
