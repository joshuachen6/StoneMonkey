// Draws the world: tiles, characters, warnings, effects and light. Reads the game, never changes it.
#pragma once
#include <string>
#include <vector>
#include "input.h"
#include "resources.h"

constexpr int VIEW_W = 640, VIEW_H = 360;

class View {
public:
    View(Resources& r, const Settings& s) : res_(r), settings_(s) {}
    void init();
    void beforeTick(const sm::Game& g);                      // remembers positions, for smooth movement between ticks
    void onEvent(const sm::Game& g, const sm::Event& e);     // sparks, numbers and shaking
    void update(const sm::Game& g);                          // once per tick
    void draw(const sm::Game& g, float alpha, RenderTexture2D& target);
    sm::Vec2 toWorld(Vector2 screen) const { return {screen.x + cam_.x, screen.y + cam_.y}; }
    void drawCharacter(const std::string& who, const std::string& anim, int frame, int dir, Vector2 feet, Color tint = WHITE, float scale = 1);
    const Texture2D& minimap(const sm::Game& g);
    bool showBoxes = false;
private:
    struct Spark { sm::Vec2 pos, vel; float life, max, size, gravity; Color colour; };
    struct Number { sm::Vec2 pos; std::string text; Color colour; float life; };
    struct Effect { std::string sheet; int cellW, cellH, frames, ticks; Vector2 pivot; sm::Vec2 pos; int t; };
    struct Ghost { sm::Vec2 pos; int dir, frame, t; };
    struct Item { float y; int kind; int index; };

    sm::Vec2 between(sm::Vec2 a, sm::Vec2 b, float k) const { return sm::dist(a, b) > 40 ? b : a + (b - a) * k; }
    sm::Vec2 at(const sm::Enemy& e, float alpha) const;
    void burst(sm::Vec2 p, int n, Color c, float speed, float size = 2);
    void number(sm::Vec2 p, const std::string& t, Color c);
    void drawTiles(const sm::Game& g);
    void drawCurrents(const sm::Game& g);
    void drawClouds(const sm::Game& g);
    void drawLava(const sm::Game& g);
    void puff(Vector2 centre, float w, float h, int seed, float alpha = 1);
    void drawWarnings(const sm::Game& g, float alpha);
    void drawProp(const sm::Game& g, const sm::Prop& p, sm::Vec2 player);
    void drawObject(const sm::Game& g, size_t i);
    void drawPlayer(const sm::Game& g, sm::Vec2 p);
    void drawEnemy(const sm::Game& g, const sm::Enemy& e, sm::Vec2 p);
    void drawSwing(sm::Vec2 p, sm::Vec2 f, const sm::AttackDef& a, int t, Color c);
    void drawLight(const sm::Game& g, sm::Vec2 player, RenderTexture2D& target);
    void drawBoxes(const sm::Game& g);
    bool visible(sm::Vec2 p, float margin = 64) const { return p.x > cam_.x - margin && p.x < cam_.x + VIEW_W + margin && p.y > cam_.y - margin && p.y < cam_.y + VIEW_H + margin; }
    Vector2 screen(sm::Vec2 p) const { return {snap(p.x - cam_.x), snap(p.y - cam_.y)}; }

    Resources& res_;
    const Settings& settings_;
    RenderTexture2D light_{}, mini_{};
    std::string miniKey_, mapId_, lit_;
    sm::Vec2 cam_, look_, playerBefore_;
    std::vector<std::pair<sm::Handle, sm::Vec2>> enemiesBefore_, shotsBefore_;
    std::vector<Spark> sparks_;
    std::vector<Number> numbers_;
    std::vector<Effect> effects_;
    std::vector<Ghost> ghosts_;
    float shake_ = 0, ambient_ = 1;
    int clock_ = 0, walk_ = 0, playerFlash_ = 0;
};
