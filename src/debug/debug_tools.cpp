#include "debug_tools.h"
#include <fstream>
#include <iostream>
#include <sstream>
#include "imgui.h"
#include "rlImGui.h"

using namespace sm;

// The one place outside the logic library that may change state directly.
struct sm::Game::Debug {
    static World& world(Game& g) { return g.world_; }
    static Character& character(Game& g) { return g.character_; }
    static Player& player(Game& g) { return g.player_; }
    static Pool<Enemy, 64>& enemies(Game& g) { return g.enemies_; }
    static void place(Game& g, Vec2 p) { g.placePlayer(p); }
    static void dirty(Game& g) { g.dirty_ = true; }
};
using D = Game::Debug;

DebugTools::DebugTools(Game& g, Content& c, View& v, Controls& k, std::string root, const std::string& script) : game_(g), content_(c), view_(v), controls_(k), root_(std::move(root)) {
    rlImGuiSetup(true);
    ImGui::GetIO().IniFilename = nullptr;
    if (script.empty()) return;
    scripted_ = true; controls_.ignoreDevices = true;
    std::ifstream in(script);
    for (std::string l; std::getline(in, l);) if (!l.empty() && l[0] != '#') lines_.push_back(l);
}
DebugTools::~DebugTools() { rlImGuiShutdown(); }

static std::filesystem::file_time_type newestIn(const std::string& dir) {
    std::filesystem::file_time_type t{};
    std::error_code ec;
    for (auto& f : std::filesystem::recursive_directory_iterator(dir, ec)) if (f.is_regular_file(ec)) t = std::max(t, f.last_write_time(ec));
    return t;
}

// Definitions are replaced in place where possible, because running fights point into them.
void DebugTools::reload() {
    Content fresh = Content::load(root_);
    if (!fresh.errors.empty()) { log_ = "Not reloaded: " + fresh.errors[0]; return; }
    auto merge = [](auto& into, auto& from) { for (auto& [k, v] : from) into[k] = v; };
    merge(content_.attacks, fresh.attacks); merge(content_.enemies, fresh.enemies); merge(content_.items, fresh.items); merge(content_.shops, fresh.shops); merge(content_.powers, fresh.powers);
    content_.difficulties = fresh.difficulties; content_.strings = fresh.strings; content_.locales = fresh.locales; content_.scroll = fresh.scroll;
    if (game_.mode() != Mode::Dialogue && game_.mode() != Mode::Shop) { content_.quests = fresh.quests; content_.dialogue = fresh.dialogue; }
    auto problems = checkContent(content_);
    log_ = problems.empty() ? "Reloaded. Content is fine." : "Reloaded with problems: " + problems[0];
}

// Scripted keys go through raylib, so they test the same path as a real keyboard.
void DebugTools::beforePoll() {
    if (!key_) return;
    PlayAutomationEvent({0, keyFrames_ > 0 ? 2u : 1u, {key_, 0, 0, 0}});   // 2: key down, 1: key up
    if (keyFrames_-- <= 0) key_ = 0;
}

void DebugTools::frame(double& acc, double tick, bool& hold) {
    if (scripted_) { runScript(); acc = tick; return; }
    if (IsKeyPressed(KEY_F1)) open_ = !open_;
    if (IsKeyPressed(KEY_F2)) view_.showBoxes = !view_.showBoxes;
    if (open_ && (ImGui::GetIO().WantCaptureMouse || ImGui::GetIO().WantCaptureKeyboard)) { controls_.nav = {}; controls_.pending.clearPresses(); }
    if (immortal_ && game_.has(Mode::Exploring)) D::player(game_).hp = game_.maxHealth();
    if ((watch_ += GetFrameTime()) > 1) {
        watch_ = 0;
        auto t = newestIn(root_ + "/data");
        if (newest_ != std::filesystem::file_time_type{} && t > newest_) reload();
        newest_ = t;
    }
    if (stepOnce_ > 0) { stepOnce_--; acc = tick; return; }
    if (paused_) { acc = 0; hold = true; }
    else if (speed_ < 1) acc -= std::min((double)GetFrameTime(), 5 * tick) * (1 - speed_);
}

void DebugTools::draw(const RenderTexture2D& picture) {
    if (!shot_.empty()) {
        Image i = LoadImageFromTexture(picture.texture);
        ImageFlipVertical(&i);
        ImageFormat(&i, PIXELFORMAT_UNCOMPRESSED_R8G8B8);
        ExportImage(i, shot_.c_str());
        UnloadImage(i);
        shot_.clear();
    }
    if (!open_) return;
    rlImGuiBegin();
    panel();
    rlImGuiEnd();
}

void DebugTools::panel() {
    ImGui::SetNextWindowSize({360, 520}, ImGuiCond_FirstUseEver);
    if (!ImGui::Begin("Debug (F1)")) { ImGui::End(); return; }
    ImGui::Text("%d fps, map %s, player %.0f, %.0f", GetFPS(), game_.map().id.c_str(), game_.player().pos.x, game_.player().pos.y);
    if (!log_.empty()) ImGui::TextWrapped("%s", log_.c_str());
    if (ImGui::Button("Reload data")) reload();
    if (ImGui::CollapsingHeader("Time", ImGuiTreeNodeFlags_DefaultOpen)) {
        ImGui::SliderFloat("Speed", &speed_, .05f, 1);
        ImGui::Checkbox("Stop", &paused_); ImGui::SameLine();
        if (ImGui::Button("Step one tick")) { paused_ = true; stepOnce_ = 1; }
        ImGui::Checkbox("Show hitboxes (F2)", &view_.showBoxes); ImGui::SameLine(); ImGui::Checkbox("No damage", &immortal_);
    }
    if (game_.has(Mode::Exploring)) {
        if (ImGui::CollapsingHeader("Teleport")) {
            for (auto id : {"flower_fruit_mountain", "stone_ferry", "sunken_shrine", "hermit_clearing", "water_curtain_cave", "upper_sea", "flagship_hold", "deep_sea", "treasury", "palace_throne", "jade_inn", "imperial_archive", "garrison_hall", "ambush_road", "ambush_forest"})
                if (ImGui::Button(id)) {
                    std::string s = id;
                    std::string entry = s == "sunken_shrine" ? "door" : s == "water_curtain_cave" ? "behind_falls" : s == "upper_sea" ? "tide_stairs" : s == "flagship_hold" ? "ladder" : s == "deep_sea" ? "from_upper_sea" : s == "treasury" ? "from_palace" : (s == "palace_throne" || s == "imperial_archive") ? "from_court" : (s == "jade_inn" || s == "garrison_hall") ? "from_city" : s.rfind("ambush", 0) == 0 ? "start" : "from_scroll";
                    game_.enterMap(id, entry);
                }
            ImGui::Separator();
            for (auto& o : game_.map().objects) if (o.type != "enemy" && ImGui::Selectable((o.type + "  " + o.id).c_str())) { D::place(game_, o.rect.centre() + Vec2{0, 16}); break; }
        }
        if (ImGui::CollapsingHeader("Enemies")) {
            for (auto& [id, e] : content_.enemies) { if (ImGui::Button(("Spawn " + id).c_str())) game_.spawn(id, game_.player().pos + game_.player().facing * 70); }
            if (ImGui::Button("Defeat all")) D::enemies(game_).each([](Enemy& e) { e.hp = 0; });
        }
        if (ImGui::CollapsingHeader("Character")) {
            auto& c = D::character(game_);
            ImGui::InputInt("Pearls", &c.pearls); ImGui::InputInt("Points", &c.points); ImGui::InputInt("Level", &c.level);
            if (ImGui::Button("Growing staff")) game_.apply(parseEffects(json::parse(R"([{"power":"growing_staff"}])")));
            for (auto& [id, i] : content_.items) { if (ImGui::SmallButton(id.c_str())) game_.apply(parseEffects(json::array({{{"item", {id, 1}}}}))); }
        }
    }
    if (ImGui::CollapsingHeader("World")) {
        auto& w = D::world(game_);
        for (auto& [id, v] : w.reputation) if (ImGui::SliderInt(id.c_str(), &v, -100, 100)) D::dirty(game_);
        ImGui::Separator();
        for (auto& [id, v] : w.flags) if (ImGui::InputInt(id.c_str(), &v)) D::dirty(game_);
        static char name[64] = "";
        ImGui::InputText("New flag", name, sizeof name); ImGui::SameLine();
        if (ImGui::Button("Set") && name[0]) { w.flags[name] = 1; D::dirty(game_); }
        for (auto& [id, q] : content_.quests) for (auto& s : q.stages)
            if (ImGui::RadioButton((id + ": " + s.id).c_str(), w.stage(id) == s.id)) { w.stages[id] = s.id; D::dirty(game_); }
    }
    ImGui::End();
}

// Script lines: new | load <slot> | wait <ticks> | tap <light|heavy|dodge|eat|power|interact|menu|pause> [x y] | hold <x> <y> <ticks> | nav <up|down|left|right|confirm|cancel|tab>
//               map <id> <entry> | at <x> <y> (tiles) | near <object> | do <effects json> | spawn <enemy> <dx> <dy> | hp <n> | bosshp <fraction> | skip | boxes | shot <file> | print | die
//               devices (listen to real input from here on) | key <raylib key code> <frames>
void DebugTools::runScript() {
    if (controls_.ignoreDevices) controls_.nav = {};
    if (wait_ > 0) { wait_--; return; }
    if (controls_.ignoreDevices) controls_.pending.move = {};
    controls_.pending.sprint = false; controls_.mouseAttack = false;
    while (line_ < lines_.size()) {
        std::istringstream in(lines_[line_++]);
        std::string op, a, b; in >> op;
        if (op == "new") { game_.newGame(); return; }
        if (op == "load") { std::string e; in >> a; if (!game_.loadFrom(a, e)) std::cout << "load: " << e << "\n"; return; }
        if (op == "wait") { in >> wait_; wait_--; return; }
        if (op == "hold") { in >> controls_.pending.move.x >> controls_.pending.move.y >> wait_; wait_--; return; }
        if (op == "tap") {
            auto& p = controls_.pending; in >> a >> p.move.x >> p.move.y;
            p.light = a == "light"; p.heavy = a == "heavy"; p.dodge = a == "dodge"; p.eat = a == "eat";
            p.power = a == "power"; p.interact = a == "interact"; p.menu = a == "menu"; p.pause = a == "pause";
            return;
        }
        if (op == "nav") {
            auto& n = controls_.nav; in >> a;
            n.up = a == "up"; n.down = a == "down"; n.left = a == "left"; n.right = a == "right"; n.confirm = a == "confirm"; n.cancel = a == "cancel"; n.tabRight = a == "tab";
            wait_ = 1; return;   // one quiet frame, as with real buttons
        }
        if (op == "map") { in >> a >> b; game_.enterMap(a, b); return; }
        if (op == "at") { Vec2 p; in >> p.x >> p.y; D::place(game_, p * 16); return; }
        if (op == "near") { in >> a; for (size_t i = 0; i < game_.map().objects.size(); i++) if (game_.map().objects[i].id == a) { D::place(game_, game_.objectPosition(i) + Vec2{0, 15}); D::player(game_).facing = {0, -1}; } return; }
        if (op == "do") { std::getline(in, a); game_.apply(parseEffects(json::parse(a))); return; }
        if (op == "spawn") { Vec2 d; in >> a >> d.x >> d.y; game_.spawn(a, game_.player().pos + d); return; }
        if (op == "devices") controls_.ignoreDevices = false;
        if (op == "key") { in >> key_ >> keyFrames_; keyFrames_ = std::max(keyFrames_, 1); wait_ = keyFrames_ + 2; return; }
        if (op == "die") { D::player(game_).hp = 0; D::player(game_).state = Player::Dead; D::player(game_).t = 0; }
        if (op == "hp") in >> D::player(game_).hp;
        if (op == "bosshp") { float k; in >> k; D::enemies(game_).each([&](Enemy& e) { if (e.def->boss()) e.hp = e.def->hp * k; }); }
        if (op == "skip") for (int i = 0; i < 40 && game_.mode() == Mode::Dialogue; i++) game_.choose((int)game_.choices().size() - 1);
        if (op == "boxes") view_.showBoxes = !view_.showBoxes;
        if (op == "print") std::cout << "mode " << (int)game_.mode() << " map " << game_.map().id << " at " << game_.player().pos.x / 16 << "," << game_.player().pos.y / 16 << " hp " << game_.player().hp << " state " << game_.player().state << "\n";
        if (op == "shot") { in >> shot_; return; }
    }
    finished_ = true;
}
