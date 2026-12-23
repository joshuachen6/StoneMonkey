// The interface: a few reusable parts, and every screen built from them. All parts work with mouse, keyboard and controller.
#pragma once
#include <deque>
#include <string>
#include <vector>
#include "input.h"
#include "resources.h"
#include "view.h"

class Ui {
public:
    Ui(Resources& r, View& v, Settings& s, Controls& c, std::string settingsFile) : res_(r), view_(v), settings_(s), controls_(c), settingsFile_(std::move(settingsFile)) {}
    void onEvent(const sm::Game& g, const sm::Event& e);
    void tick(const sm::Game& g);
    // Draws the interface for the current mode and sends the player's choices to the game.
    void draw(sm::Game& g);
    bool quitRequested = false;

private:
    // ---- parts
    enum Skin { Parchment, Dark, Box, DarkBox };
    void panel(Rectangle r, Skin skin = Parchment);
    void text(const std::string& s, float x, float y, Color c = pal::ink, bool small = false, int align = 0);   // align: 0 left, 1 centre, 2 right
    void outlined(const std::string& s, float x, float y, Color c, bool small = false, int align = 0);
    float width(const std::string& s, bool small = false) const;
    std::vector<std::string> wrap(const std::string& s, float w, bool small = false) const;
    float paragraph(const std::string& s, float x, float y, float w, Color c = pal::ink, bool small = false, int maxChars = -1);
    void bar(float x, float y, float w, float h, float value, float max, Color c, Color shade);
    void icon(const std::string& name, float x, float y, float scale = 1);
    struct Row { std::string text, right; bool enabled = true; std::string icon; Color rightColour = pal::brown; };
    int list(const std::string& id, Rectangle r, const std::vector<Row>& rows, bool light = false, float rowHeight = 17);   // index when chosen, else -1
    int& cursor(const std::string& id) { return cursors_[id]; }
    int tabs(float x, float y, const std::vector<std::string>& names, int current);
    void hints(const std::string& s);
    bool cancelled();
    const std::string& T(const std::string& key) const { return content_->text(key, settings_.language); }

    // ---- screens
    void hud(const sm::Game& g);
    void toasts();
    void title(sm::Game& g);
    void dialogue(sm::Game& g);
    void menu(sm::Game& g);
    void characterTab(sm::Game& g, Rectangle r);
    void itemsTab(sm::Game& g, Rectangle r);
    void questTab(sm::Game& g, Rectangle r);
    std::vector<std::string> openQuests(const sm::Game& g) const;
    void mapTab(sm::Game& g, Rectangle r);
    void shop(sm::Game& g);
    void pause(sm::Game& g);
    void scroll(sm::Game& g);
    bool settingsScreen();                // true while open
    bool slotScreen(sm::Game& g, bool saving);
    std::string itemStats(const sm::ItemDef& d, int upgrade) const;
    void itemCard(const sm::Game& g, const std::string& id, Rectangle r);

    void click(const char* sound) { res_.play(sound); }
    Resources& res_;
    View& view_;
    Settings& settings_;
    Controls& controls_;
    std::string settingsFile_;
    const sm::Content* content_ = nullptr;
    std::map<std::string, int> cursors_, firsts_;   // firsts_: each list's top row, kept between frames
    struct Toast { std::string text; int life; Color colour; std::string icon; };
    std::deque<Toast> toasts_;
    std::string banner_; int bannerLife_ = 0;
    int clock_ = 0, menuTab_ = 0, shopTab_ = 0, savedLife_ = 0, questFlash_ = 0;
    std::string transferFrom_;   // the transfer tab: the item whose upgrades are being moved, once chosen
    std::string lastQuest_;
    std::string charmPick_, overwrite_;   // a charm waiting for the slot it replaces; a save slot waiting for the overwrite to be confirmed
    std::vector<std::pair<std::string, float>> statValues(const sm::ItemDef& d, int upgrade) const;
    enum Sub { None, SettingsSub, KeysSub, SaveSub, LoadSub } sub_ = None;
    int capturing_ = -1;
    sm::Mode lastMode_ = sm::Mode::Title;
    const sm::DialogueNode* shown_ = nullptr; float typed_ = 0; std::string portrait_;
    std::string error_;
    float hpShown_ = 100, bossShown_ = 0;
};
