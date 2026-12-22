#pragma once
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
    static MapData& map(Game& g) { return g.map_; }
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
struct Bot {
    int mistakes = 0;           // dodge late on every n-th attack; 0 = never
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
        g.enemies().each([&](const Enemy& o) {
            if (o.state != Enemy::Attack) return;
            auto& a = *o.attack;
            int left = a.windup - o.t;
            for (int h = 1; h < a.hits && left < -2; h++) left = a.windup + h * (a.active + a.gap) - o.t;   // the next cut of the same swing
            if (o.t == 1) seen++;
            if (mistakes && seen % mistakes == 0) return;
            if (!a.dodgeable() && !a.atTarget) {   // a charge: step out of its lane
                Vec2 d = p.pos - o.pos; float across = d.x * -o.facing.y + d.y * o.facing.x;
                if (o.t <= a.windup + a.strike() && std::abs(across) < a.width / 2 + 14) { in.move = Vec2{-o.facing.y, o.facing.x} * (across < 0 ? -1.f : 1.f); in.sprint = p.stamina > 30; }
                return;
            }
            if (!a.dodgeable()) { if (left < 40 && dist(p.pos, o.aimPoint) < o.attack->reach + 14) { in.move = (p.pos - o.aimPoint).norm(); if (in.move.len() < .1f) in.move = {1, 0}; } return; }
            if (a.shape == AttackDef::Ring && dist(o.pos, p.pos) < a.innerReach - 8) return;   // safe inside the hollow ring
            if (left <= 3 && left >= -2 && dist(o.pos, p.pos) < o.attack->maxRange + 30 && o.attack->shape != AttackDef::Projectile) { in.dodge = true; Vec2 v = (o.pos - p.pos).norm(); in.move = {v.y, -v.x}; }
        });
        g.projectiles().each([&](const Projectile& s) { if (dist(s.pos, p.pos) < 26 && (p.pos - s.pos).dot(s.vel) > 0) { in.dodge = true; in.move = Vec2{-s.vel.y, s.vel.x}.norm(); } });
        if (in.dodge || in.move.len() > 0) return in;
        if (p.hp < 45 && g.character().count("peach") && d > 60) { in.eat = p.state == Player::Free; return in; }
        bool danger = e->state == Enemy::Attack && e->t <= e->attack->windup + e->attack->strike();
        in.aim = to;
        if (p.hp < 45 && g.character().count("peach")) in.move = to * -1.f;
        else if (d > 24 + e->def->radius * .5f) in.move = danger ? Vec2{} : to;
        else if (p.stamina > 45 && !danger) in.light = p.state == Player::Free;
        return in;
    }
};
