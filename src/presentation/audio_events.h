// Decides which sounds and which music go with what happens in the game.
#pragma once
#include "resources.h"

class AudioDirector {
public:
    explicit AudioDirector(Resources& r) : res_(r) {}
    void onEvent(const sm::Game& g, const sm::Event& e) {
        float pitch = .94f + GetRandomValue(0, 12) / 100.f;
        // far away noises are quieter, and silent off screen
        auto near = [&] { float d = sm::dist(e.pos, g.player().pos); return std::clamp(1.4f - d / 260, 0.f, 1.f); };
        const std::string& t = e.type;
        if (t == "swing") res_.play(e.id == "player_heavy" ? "swing_heavy" : e.id == "growing_staff" ? "staff" : "swing", 1, pitch);
        else if (t == "enemy_hit") res_.play(e.value > 18 ? "hit_heavy" : "hit", 1, pitch);
        else if (t == "blocked") res_.play("block", 1, pitch);
        else if (t == "staggered") res_.play("stagger");
        else if (t == "enemy_windup") res_.play(e.value > 0 ? "warning_big" : "warning", near(), e.value > 0 ? 1 : pitch);
        else if (t == "enemy_swing") {
            auto& a = g.content().attacks.at(e.id);
            res_.play(a.anim == "attack_slam" || a.shape == sm::AttackDef::Circle || a.shape == sm::AttackDef::Ring || a.shape == sm::AttackDef::Cross ? "slam" : "swing", near(), pitch * .85f);
        }
        else if (t == "emerged") res_.play("splash", near(), 1.4f);
        else if (t == "fired") {
            auto& spr = g.content().attacks.at(e.id).projectileSprite;
            res_.play(spr == "water" ? "splash" : spr == "petal" ? "dodge" : "throw", near(), pitch);
        }
        else if (t == "player_hit") res_.play("hurt", 1, pitch);
        else if (t == "phase_changed") { res_.play(g.map().sea ? "splash" : "slam", 1, .65f); res_.play("warning_big", 1, .8f); }
        else if (t == "vault") res_.play("staff");
        else if (t == "no_stamina" || t == "denied") res_.play("denied", .7f);
        else if (t == "pearls_gained") res_.play("coin", 1, pitch);
        else if (t == "travelled") res_.play(g.map().sea ? "splash" : "travel");
        else if (t == "stunned") res_.play("zap", 1, pitch);
        else if (t == "fell") res_.play("fall");
        else if (t == "teleported") res_.play("blink", near(), pitch);
        else {
            static const std::map<std::string, const char*> same{{"dodge", "dodge"}, {"eat", "eat"}, {"healed", "heal"}, {"enemy_killed", "enemy_die"}, {"item_gained", "pickup"}, {"level_up", "level_up"}, {"quest_stage", "quest"},
                {"rested", "shrine"}, {"ambush", "ambush"}, {"fight_started", "ambush"}, {"scroll_opened", "travel"}, {"power_gained", "staff"}, {"player_died", "death"}, {"landed", "slam"}, {"chest_opened", "select"},
                {"place_found", "quest"}, {"moved", "splash"}, {"tide_turned", "tide"}, {"bought", "coin"}, {"upgraded", "block"}, {"equipped", "select"},
                {"cloud_dash", "cloud"}, {"wave", "splash"}, {"fizzled", "fizzle"}, {"doused", "fizzle"}, {"warrant", "warning_big"}, {"shrugged", "block"}, {"confiscated", "denied"}, {"signalled", "quest"},
                {"lava_flowed", "lava"}, {"burned", "hurt"}, {"sidestep", "dodge"}, {"taken", "warning_big"}};
            auto it = same.find(t);
            if (it != same.end()) res_.play(it->second);
        }
    }
    void update(const sm::Game& g) {
        if (g.has(sm::Mode::Exploring) && g.inCombat()) calm_ = 5; else calm_ -= GetFrameTime();
        if (!g.has(sm::Mode::Exploring) && !g.has(sm::Mode::Scroll)) res_.music("mountain");
        else if (g.has(sm::Mode::Scroll)) { res_.music("travel"); calm_ = 0; }
        else if (g.boss()) res_.music("boss");
        else if (calm_ > 0 && calm_ < 5.1f) res_.music("battle");
        else res_.music(g.map().music == "battle" ? "travel" : g.map().music);
    }
private:
    Resources& res_;
    float calm_ = 0;
};
