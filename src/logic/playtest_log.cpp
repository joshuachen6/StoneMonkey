#include "playtest_log.h"
#include <cstdio>

namespace sm {

std::string PlaytestLog::time(const Game& g) {
    uint64_t s = g.playTicks() / 60;
    char b[32]; std::snprintf(b, sizeof b, "%llu:%02llu:%02llu", (unsigned long long)(s / 3600), (unsigned long long)(s / 60 % 60), (unsigned long long)(s % 60));
    return b;
}

std::vector<std::string> PlaytestLog::take(const Game& g, const std::vector<Event>& events) {
    std::vector<std::string> out;
    auto num = [](float v) { char b[32]; std::snprintf(b, sizeof b, "%.0f", v); return std::string(b); };
    auto line = [&](const std::string& kind, std::initializer_list<std::pair<const char*, std::string>> f) {
        std::string s = "event=" + kind;
        for (auto& [k, v] : f) s += std::string("\t") + k + "=" + v;
        s += "\ttime=" + time(g);
        out.push_back(s);
    };
    auto bossEnd = [&](const char* result) {
        line("boss", {{"boss", boss_}, {"result", result}, {"seconds", num((g.playTicks() - bossSince_) / 60.f)},
                      {"health", num(100 * std::max(0.f, g.player().hp) / std::max(1.f, g.maxHealth())) + "%"}});
        boss_.clear();
    };
    auto isBoss = [&](const std::string& id) { auto it = g.content().enemies.find(id); return it != g.content().enemies.end() && it->second.boss(); };
    for (auto& e : events) {
        if (e.type == "player_hit") lastHit_ = e.id;
        else if (e.type == "fell") { if (e.id.empty()) lastHit_ = "fall"; }
        else if (e.type == "player_died") {
            line("death", {{"map", g.map().id}, {"x", num(e.pos.x / 16)}, {"y", num(e.pos.y / 16)}, {"by", lastHit_.empty() ? "unknown" : lastHit_},
                           {"level", std::to_string(g.character().level)}});
            if (!boss_.empty()) bossEnd("lost");
        }
        else if (e.type == "quest_stage") {
            auto dot = e.id.find('.');
            line("quest", {{"quest", e.id.substr(0, dot)}, {"stage", dot == std::string::npos ? "" : e.id.substr(dot + 1)}});
        }
        else if (e.type == "entry_used") entry_ = e.id;
        else if (e.type == "map_entered") {
            if (!boss_.empty()) bossEnd("left");
            line("map", {{"map", e.id}, {"entry", entry_.empty() ? "unknown" : entry_}});
            entry_.clear();
        }
        else if (e.type == "bought" || e.type == "upgraded") line(e.type == "bought" ? "purchase" : "upgrade", {{"item", e.id}, {"price", num(e.value)}});
        else if ((e.type == "alerted" || e.type == "enemy_windup" || e.type == "enemy_hit" || e.type == "phase_changed") && boss_.empty() && isBoss(e.id)) { boss_ = e.id; bossSince_ = g.playTicks(); }
        else if (e.type == "enemy_killed" && e.id == boss_ && !boss_.empty()) bossEnd("won");
    }
    return out;
}

}  // namespace sm
