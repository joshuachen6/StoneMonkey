#include "input.h"
#include <cstdlib>
#include <filesystem>
#include <fstream>

const char* const ACTION_IDS[ActCount] = {"up", "down", "left", "right", "sprint", "light", "heavy", "dodge", "eat", "power", "interact", "menu", "pause"};

Settings::Settings() {
    bind = {{{KEY_W, -1, GAMEPAD_BUTTON_LEFT_FACE_UP}, {KEY_S, -1, GAMEPAD_BUTTON_LEFT_FACE_DOWN}, {KEY_A, -1, GAMEPAD_BUTTON_LEFT_FACE_LEFT}, {KEY_D, -1, GAMEPAD_BUTTON_LEFT_FACE_RIGHT},
             {KEY_LEFT_SHIFT, -1, GAMEPAD_BUTTON_RIGHT_TRIGGER_2}, {KEY_J, MOUSE_BUTTON_LEFT, GAMEPAD_BUTTON_RIGHT_FACE_LEFT}, {KEY_K, MOUSE_BUTTON_RIGHT, GAMEPAD_BUTTON_RIGHT_FACE_UP},
             {KEY_SPACE, -1, GAMEPAD_BUTTON_RIGHT_FACE_RIGHT}, {KEY_R, -1, GAMEPAD_BUTTON_LEFT_TRIGGER_1}, {KEY_F, -1, GAMEPAD_BUTTON_RIGHT_TRIGGER_1},
             {KEY_E, -1, GAMEPAD_BUTTON_RIGHT_FACE_DOWN}, {KEY_TAB, -1, GAMEPAD_BUTTON_MIDDLE_LEFT}, {KEY_ESCAPE, -1, GAMEPAD_BUTTON_MIDDLE_RIGHT}}};
}

void Settings::load(const std::string& file) {
    std::ifstream in(file);
    auto j = sm::json::parse(in, nullptr, false);
    if (!j.is_object()) return;
    try {
        music = std::clamp(j.value("music", music), 0.f, 1.f); sound = std::clamp(j.value("sound", sound), 0.f, 1.f);
        textSpeed = std::clamp(j.value("text_speed", textSpeed), 0, 3);
        difficulty = j.value("difficulty", difficulty);
        std::string lang = j.value("language", language);
        language = (lang == "zh") ? "zh" : "en";
        shake = j.value("shake", shake); fullscreen = j.value("fullscreen", fullscreen); playtestLog = j.value("playtest_log", playtestLog);
        if (j.contains("bindings"))
            for (int i = 0; i < ActCount; i++)
                if (auto b = j["bindings"].find(ACTION_IDS[i]); b != j["bindings"].end()) bind[i] = {b->at(0), b->at(1), b->at(2)};
    } catch (const std::exception&) { *this = Settings(); }   // a damaged settings file is not worth stopping for
}

void Settings::save(const std::string& file) const {
    sm::json j{{"music", music}, {"sound", sound}, {"text_speed", textSpeed}, {"difficulty", difficulty}, {"language", language}, {"shake", shake}, {"fullscreen", fullscreen}, {"playtest_log", playtestLog}};
    for (int i = 0; i < ActCount; i++) j["bindings"][ACTION_IDS[i]] = {bind[i].key, bind[i].mouse, bind[i].pad};
    std::error_code ec;
    std::filesystem::create_directories(std::filesystem::path(file).parent_path(), ec);
    std::ofstream(file) << j.dump(1);
}

static int anyPad() { for (int i = 0; i < 4; i++) if (IsGamepadAvailable(i)) return i; return -1; }

void Controls::poll(const Settings& s, float scale, Vector2 offset) {
    if (ignoreDevices) return;
    nav = {};
    int pad = anyPad();
    Vector2 raw = GetMousePosition();
    mouse = {(raw.x - offset.x) / scale, (raw.y - offset.y) / scale};
    nav.wheel = GetMouseWheelMove();
    nav.mouse = mouse;
    nav.moved = std::abs(raw.x - lastMouse_.x) + std::abs(raw.y - lastMouse_.y) > 1;
    lastMouse_ = raw;

    bool key = GetKeyPressed() != 0, mb = nav.moved || IsMouseButtonPressed(0) || IsMouseButtonPressed(1);
    Vector2 stick{};
    if (pad >= 0) {
        stick = {GetGamepadAxisMovement(pad, GAMEPAD_AXIS_LEFT_X), GetGamepadAxisMovement(pad, GAMEPAD_AXIS_LEFT_Y)};
        if (GetGamepadButtonPressed() != GAMEPAD_BUTTON_UNKNOWN || std::hypot(stick.x, stick.y) > .5f) usingPad = true;
    }
    if (key || mb) usingPad = false;

    auto down = [&](int a) { auto& b = s.bind[a]; return (b.key && IsKeyDown(b.key)) || (b.mouse >= 0 && IsMouseButtonDown(b.mouse)) || (pad >= 0 && b.pad && IsGamepadButtonDown(pad, b.pad)); };
    auto hit = [&](int a) { auto& b = s.bind[a]; return (b.key && IsKeyPressed(b.key)) || (b.mouse >= 0 && IsMouseButtonPressed(b.mouse)) || (pad >= 0 && b.pad && IsGamepadButtonPressed(pad, b.pad)); };

    sm::Vec2 m{(float)across_.update(down(ActLeft), down(ActRight)), (float)along_.update(down(ActUp), down(ActDown))};
    if (std::hypot(stick.x, stick.y) > .2f) m = {stick.x, stick.y};
    pending.move = m.len() > 1 ? m.norm() : m;
    pending.sprint = down(ActSprint);
    if (hit(ActLight) || hit(ActHeavy)) {
        auto by = [&](int a) { return s.bind[a].mouse >= 0 && IsMouseButtonPressed(s.bind[a].mouse); };
        mouseAttack = by(ActLight) || by(ActHeavy);
    }
    pending.light |= hit(ActLight); pending.heavy |= hit(ActHeavy); pending.dodge |= hit(ActDodge); pending.eat |= hit(ActEat);
    pending.power |= hit(ActPower); pending.interact |= hit(ActInteract); pending.menu |= hit(ActMenu); pending.pause |= hit(ActPause);

    // menus: arrows always work, whatever the bindings are
    auto p = [&](int b) { return pad >= 0 && IsGamepadButtonPressed(pad, b); };
    int dir = 0;
    if (IsKeyDown(KEY_UP) || IsKeyDown(s.bind[ActUp].key) || stick.y < -.6f || (pad >= 0 && IsGamepadButtonDown(pad, GAMEPAD_BUTTON_LEFT_FACE_UP))) dir = 1;
    else if (IsKeyDown(KEY_DOWN) || IsKeyDown(s.bind[ActDown].key) || stick.y > .6f || (pad >= 0 && IsGamepadButtonDown(pad, GAMEPAD_BUTTON_LEFT_FACE_DOWN))) dir = 2;
    else if (IsKeyDown(KEY_LEFT) || IsKeyDown(s.bind[ActLeft].key) || stick.x < -.6f || (pad >= 0 && IsGamepadButtonDown(pad, GAMEPAD_BUTTON_LEFT_FACE_LEFT))) dir = 3;
    else if (IsKeyDown(KEY_RIGHT) || IsKeyDown(s.bind[ActRight].key) || stick.x > .6f || (pad >= 0 && IsGamepadButtonDown(pad, GAMEPAD_BUTTON_LEFT_FACE_RIGHT))) dir = 4;
    repeat_ -= GetFrameTime();
    if (dir && (dir != held_ || repeat_ <= 0)) {
        repeat_ = dir != held_ ? .35f : .1f;
        nav.up = dir == 1; nav.down = dir == 2; nav.left = dir == 3; nav.right = dir == 4;
    }
    held_ = dir;
    nav.click = IsMouseButtonPressed(MOUSE_BUTTON_LEFT);
    nav.confirm = IsKeyPressed(KEY_ENTER) || IsKeyPressed(s.bind[ActInteract].key) || IsKeyPressed(KEY_SPACE) || p(GAMEPAD_BUTTON_RIGHT_FACE_DOWN);
    nav.cancel = IsKeyPressed(KEY_ESCAPE) || IsKeyPressed(KEY_BACKSPACE) || IsKeyPressed(s.bind[ActMenu].key) || IsMouseButtonPressed(MOUSE_BUTTON_RIGHT) || p(GAMEPAD_BUTTON_RIGHT_FACE_RIGHT) || p(GAMEPAD_BUTTON_MIDDLE_LEFT) || p(GAMEPAD_BUTTON_MIDDLE_RIGHT);
    nav.tabLeft = IsKeyPressed(KEY_Q) || p(GAMEPAD_BUTTON_LEFT_TRIGGER_1);
    nav.tabRight = IsKeyPressed(KEY_E) || p(GAMEPAD_BUTTON_RIGHT_TRIGGER_1);
}

bool Controls::capture(Settings& s, int a) {
    auto swap = [&](auto field, int v) {   // two actions never share a button: the other one takes the old value
        for (int i = 0; i < ActCount; i++) if (i != a && s.bind[i].*field == v) s.bind[i].*field = s.bind[a].*field;
        s.bind[a].*field = v;
    };
    for (int k = KEY_SPACE; k <= KEY_KB_MENU; k++) if (IsKeyPressed(k)) { if (k != KEY_ESCAPE || a == ActPause) swap(&Binding::key, k); return true; }
    if (a >= ActLight) for (int b = 0; b < 5; b++) if (IsMouseButtonPressed(b)) { swap(&Binding::mouse, b); return true; }
    int pad = anyPad();
    if (pad >= 0) for (int b = 1; b <= GAMEPAD_BUTTON_RIGHT_THUMB; b++) if (IsGamepadButtonPressed(pad, b)) { swap(&Binding::pad, b); return true; }
    return false;
}

static std::string keyName(int k) {
    if (k >= KEY_A && k <= KEY_Z) return std::string(1, (char)k);
    if (k >= KEY_ZERO && k <= KEY_NINE) return std::string(1, (char)k);
    if (k >= KEY_F1 && k <= KEY_F12) return "F" + std::to_string(k - KEY_F1 + 1);
    switch (k) {
        case KEY_SPACE: return "Space"; case KEY_ESCAPE: return "Esc"; case KEY_ENTER: return "Enter"; case KEY_TAB: return "Tab"; case KEY_BACKSPACE: return "Backspace";
        case KEY_LEFT_SHIFT: return "L Shift"; case KEY_RIGHT_SHIFT: return "R Shift"; case KEY_LEFT_CONTROL: return "L Ctrl"; case KEY_RIGHT_CONTROL: return "R Ctrl";
        case KEY_LEFT_ALT: return "L Alt"; case KEY_RIGHT_ALT: return "R Alt"; case KEY_UP: return "Up"; case KEY_DOWN: return "Down"; case KEY_LEFT: return "Left"; case KEY_RIGHT: return "Right";
        case 0: return "-"; default: break;
    }
    if (k > 32 && k < 127) return std::string(1, (char)k);
    return "Key " + std::to_string(k);
}

std::string Controls::label(const Settings& s, int a) const {
    auto& b = s.bind[a];
    if (!usingPad) return keyName(b.key);
    static const char* names[] = {"-", "D-pad up", "D-pad right", "D-pad down", "D-pad left", "Y", "B", "A", "X", "LB", "LT", "RB", "RT", "Back", "Guide", "Start", "LS", "RS"};
    return b.pad >= 0 && b.pad < 18 ? names[b.pad] : "?";
}
