// Keyboard, mouse and controller turned into game Input and menu navigation. Every action can be remapped.
#pragma once
#include <array>
#include <string>
#include "game.h"
#include "raylib.h"

enum Action { ActUp, ActDown, ActLeft, ActRight, ActSprint, ActLight, ActHeavy, ActDodge, ActEat, ActPower, ActInteract, ActMenu, ActPause, ActCount };
extern const char* const ACTION_IDS[ActCount];

struct Binding { int key = 0, mouse = -1, pad = 0; };

struct Settings {
    float music = .6f, sound = .8f;
    int textSpeed = 2;              // 0 slow, 1 normal, 2 fast, 3 at once
    std::string difficulty = "normal";   // an id in data/difficulty.json
    std::string language = "en";         // "en" or "zh"
    bool shake = true, fullscreen = false;
    bool playtestLog = false;            // task 15: write playtest_<date>.log in the saves folder
    std::array<Binding, ActCount> bind;
    Settings();
    void load(const std::string& file);
    void save(const std::string& file) const;
};

struct Nav { bool up = false, down = false, left = false, right = false, confirm = false, cancel = false, tabLeft = false, tabRight = false, click = false, moved = false; float wheel = 0; Vector2 mouse{-1, -1}; };   // wheel: notches turned this frame, up is positive

class Controls {
public:
    // Called once per frame. toVirtual maps window pixels to the 640x360 picture.
    void poll(const Settings& s, float scale, Vector2 offset);
    sm::Input pending;              // presses stay here until a tick uses them
    Nav nav;
    bool usingPad = false, mouseAttack = false;
    Vector2 mouse{};                // in the 640x360 picture
    bool capture(Settings& s, int action);   // waits for a new key or button; true when done
    std::string label(const Settings& s, int action) const;
    bool ignoreDevices = false;     // the scripted test mode feeds pending and nav itself
private:
    float repeat_ = 0; int held_ = 0;
    Vector2 lastMouse_{-1, -1};
    sm::KeyPair across_, along_;
};
