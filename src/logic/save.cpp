// Saves hold only what differs from the original content, as versioned JSON.
#include <filesystem>
#include <fstream>
#include "game.h"

namespace fs = std::filesystem;
namespace sm {

bool Game::canSave() const { return !has(Mode::Dialogue) && has(Mode::Exploring) + has(Mode::Scroll) > 0 && !inCombat() && player_.state != Player::Dead; }

json Game::toSave() const {
    json j;
    j["version"] = SaveStore::VERSION;
    j["play_ticks"] = playTicks_;
    j["seed"] = rng_.state;
    auto& c = character_;
    json items = json::array();
    for (auto& s : c.items) items.push_back({{"id", s.id}, {"count", s.count}, {"upgrade", s.upgrade}});
    j["player"] = {{"level", c.level}, {"essence", c.essence}, {"points", c.points}, {"pearls", c.pearls},
                   {"vitality", c.vitality}, {"endurance", c.endurance}, {"strength", c.strength}, {"spirit", c.spirit},
                   {"items", items}, {"weapon", c.weapon}, {"armor", c.armor}, {"charms", {c.charm[0], c.charm[1]}},
                   {"hp", player_.hp}, {"spirit_points", player_.spiritPoints}};
    // Encounters are new each time, so a save made inside one returns to the scroll map.
    if (has(Mode::Scroll) || map_.kind == "encounter") j["scroll"] = {marker_.x, marker_.y};
    else j["place"] = {{"map", map_.id}, {"x", player_.pos.x}, {"y", player_.pos.y}};
    j["marker"] = {marker_.x, marker_.y};
    j["respawn"] = {{"map", respawnMap_}, {"x", respawnPos_.x}, {"y", respawnPos_.y}};
    j["flags"] = world_.flags; j["reputation"] = world_.reputation; j["stages"] = world_.stages;
    j["powers"] = world_.powers; j["changed"] = world_.changed; j["defeated"] = world_.defeated; j["paid"] = world_.paid; j["moved"] = world_.moved;
    return j;
}

bool Game::fromSave(const json& source, std::string& error) try {
    json j = source;
    if (!SaveStore::upgradeSave(j, SaveStore::VERSION, error)) return false;
    Character c;
    World w;
    auto& p = j.at("player");
    c.level = std::clamp(p.value("level", 1), 1, MAX_LEVEL); c.essence = p.value("essence", 0); c.points = p.value("points", 0); c.pearls = p.value("pearls", 0);
    c.vitality = p.value("vitality", 0); c.endurance = p.value("endurance", 0); c.strength = p.value("strength", 0); c.spirit = p.value("spirit", 0);
    std::vector<Event> notes;
    for (auto& s : p.at("items")) {   // unknown content is skipped and logged, never a crash
        std::string id = s.at("id");
        if (content_->items.count(id)) c.items.push_back({id, s.value("count", 1), std::clamp(s.value("upgrade", 0), 0, MAX_UPGRADE)});
        else notes.push_back({"log", "save: skipped unknown item " + id, {}, 0});
    }
    auto owned = [&](std::string id) { return c.count(id) ? id : std::string(); };
    c.weapon = owned(p.value("weapon", "")); c.armor = owned(p.value("armor", ""));
    for (int i = 0; i < 2; i++) c.charm[i] = owned(p.at("charms").at(i));
    if (c.weapon.empty()) for (auto& s : c.items) if (content_->items.at(s.id).kind == "weapon") c.weapon = s.id;
    w.flags = j.at("flags").get<std::map<std::string, int>>();
    for (auto& [id, v] : j.at("reputation").items())
        if (content_->factions.count(id)) w.reputation[id] = std::clamp(v.get<int>(), -100, 100);
        else notes.push_back({"log", "save: skipped unknown faction " + id, {}, 0});
    for (auto& [id, v] : j.at("stages").items())
        if (content_->quests.count(id) && content_->quests.at(id).stage(v)) w.stages[id] = v;
        else notes.push_back({"log", "save: skipped unknown quest stage " + id, {}, 0});
    for (std::string id : j.at("powers")) if (content_->powers.count(id)) w.powers.insert(id);
    w.changed = j.at("changed").get<std::set<std::string>>();
    w.defeated = j.at("defeated").get<std::set<std::string>>();
    w.paid = j.at("paid").get<std::set<std::string>>();
    w.moved = j.at("moved").get<std::map<std::string, std::string>>();

    character_ = c; world_ = w; player_ = {};
    node_ = nullptr; shop_ = nullptr; pendingShop_.clear(); pendingTravel_ = {};
    modes_ = {Mode::Title, Mode::Exploring};
    playTicks_ = j.value("play_ticks", (uint64_t)0);
    marker_ = {j.at("marker").at(0), j.at("marker").at(1)};
    respawnMap_ = j.at("respawn").at("map"); respawnPos_ = {j.at("respawn").at("x"), j.at("respawn").at("y")};
    events_.clear();
    bool scroll = j.contains("scroll");
    std::string map = scroll ? respawnMap_ : j.at("place").at("map").get<std::string>();
    if (!enterMap(map, "")) { error = "the map '" + map + "' is missing"; quitToTitle(); return false; }
    placePlayer(scroll ? respawnPos_ : Vec2{j.at("place").at("x"), j.at("place").at("y")});
    if (scroll) { clearEntities(); modes_.back() = Mode::Scroll; events_.clear(); emit("scroll_opened"); }
    player_.hp = std::clamp(p.value("hp", 100.f), 1.f, maxHealth());
    player_.spiritPoints = std::clamp(p.value("spirit_points", 50.f), 0.f, maxSpirit());
    player_.stamina = maxStamina();
    for (auto& n : notes) events_.push_back(n);
    rng_.state = j.value("seed", (uint64_t)1);   // after the map, which rolls dice while it fills
    wantAutosave_ = false;
    return true;
} catch (const std::exception& e) { error = std::string("the save is damaged: ") + e.what(); return false; }

bool Game::saveTo(const std::string& slot) {
    if (!saves_ || !canSave() || !saves_->write(slot, toSave())) return false;
    emit("saved");
    return true;
}

bool Game::loadFrom(const std::string& slot, std::string& error) {
    json j;
    return saves_ && saves_->read(slot, j, error) && fromSave(j, error);
}

// ---------------------------------------------------------------- files

const std::vector<std::string>& SaveStore::slots() { static const std::vector<std::string> s{"autosave", "slot1", "slot2", "slot3"}; return s; }

// When the format changes: raise VERSION and add the function that converts the previous version here.
std::map<int, SaveStore::Migration>& SaveStore::migrations() {
    static std::map<int, Migration> m{
        // 1 -> 2: the Treasury's three weapons became the Regalia of the Four Seas. Each old weapon turns into the piece that took
        // its stand, and remembers how it was gained (sea.treasury.<piece>: 1 trust, 2 trial, 3 theft).
        {1, [](json& j) {
            static const std::vector<std::array<const char*, 3>> swaps{
                {"jade_dragon_staff", "ebb_tide_staff", "sea.weapon.staff"},
                {"tide_halberd", "golden_chain_mail", "sea.weapon.halberd"},
                {"abyssal_cudgel", "cloud_boots", "sea.weapon.cudgel"}};
            auto& p = j["player"];
            auto& flags = j["flags"];
            int method = flags.value("sea.treasury.method", 0);
            for (auto& [old, piece, taken] : swaps) {
                bool had = false;
                for (auto& s : p["items"]) if (s.value("id", "") == old) { s["id"] = piece; had = true; }
                if (p.value("weapon", "") == std::string(old)) p["weapon"] = piece == std::string("ebb_tide_staff") ? piece : "";
                if (flags.value(taken, 0) || had) flags[std::string("sea.treasury.") + piece] = method ? method : 2;
                flags.erase(taken);
            }
        }},
        // 3 -> 4: only an enemy's first defeat pays pearls; older saves start with nothing recorded.
        {3, [](json& j) { j["paid"] = json::array(); }},
        // 2 -> 3: each act got its own upgrade material, and the sky's became star silver; a thunder stone turns into one.
        {2, [](json& j) {
            for (auto& s : j["player"]["items"]) if (s.value("id", "") == "thunder_stone") s["id"] = "star_silver";
        }},
    };
    return m;
}

bool SaveStore::upgradeSave(json& j, int target, std::string& error) {
    int v = j.is_object() ? j.value("version", 0) : 0;
    if (v < 1) { error = "this is not a Stone Monkey save"; return false; }
    if (v > target) { error = "this save was made by a newer version of the game"; return false; }
    for (; v < target; v++) {
        auto m = migrations().find(v);
        if (m == migrations().end()) { error = "no way to upgrade a version " + std::to_string(v) + " save"; return false; }
        m->second(j);
        j["version"] = v + 1;
    }
    return true;
}

static fs::path file(const std::string& dir, const std::string& slot, const char* ext) { return fs::path(dir) / (slot + ext); }

bool SaveStore::exists(const std::string& slot) const { return fs::exists(file(dir_, slot, ".json")) || fs::exists(file(dir_, slot, ".bak")); }

bool SaveStore::write(const std::string& slot, const json& j) const {
    std::error_code ec;
    fs::create_directories(dir_, ec);
    fs::path tmp = file(dir_, slot, ".tmp"), real = file(dir_, slot, ".json"), bak = file(dir_, slot, ".bak");
    {
        std::ofstream out(tmp, std::ios::trunc);
        out << j.dump(1);
        out.flush();
        if (!out) return false;
    }
    if (fs::exists(real)) {
        fs::remove(bak, ec);
        fs::rename(real, bak, ec);
        if (ec) return false;
    }
    fs::rename(tmp, real, ec);
    return !ec;
}

bool SaveStore::read(const std::string& slot, json& out, std::string& error) const {
    for (const char* ext : {".json", ".bak"}) {
        std::ifstream in(file(dir_, slot, ext));
        if (!in) continue;
        out = json::parse(in, nullptr, false);
        if (!out.is_discarded()) return true;
        error = "the save file is damaged";
    }
    if (error.empty()) error = "there is no save in this slot";
    return false;
}

}  // namespace sm
