// Debug panel (F1) and a scripted mode for automatic screenshots. Left out of release builds.
#pragma once
#include <filesystem>
#include <string>
#include <vector>
#include "game.h"
#include "input.h"
#include "view.h"

class DebugTools {
public:
    DebugTools(sm::Game& g, sm::Content& c, View& v, Controls& k, std::string root, const std::string& script);
    ~DebugTools();
    void beforePoll();
    void frame(double& accumulator, double tick, bool& hold);
    void draw(const RenderTexture2D& picture);
    bool finished() const { return finished_; }
private:
    void reload();
    void panel();
    void runScript();
    sm::Game& game_; sm::Content& content_; View& view_; Controls& controls_;
    std::string root_;
    bool open_ = false, paused_ = false, scripted_ = false, finished_ = false, immortal_ = false;
    int stepOnce_ = 0; float speed_ = 1;
    std::filesystem::file_time_type newest_{}; float watch_ = 0;
    std::vector<std::string> lines_; size_t line_ = 0; int wait_ = 0; std::string shot_;
    int key_ = 0, keyFrames_ = 0;
    std::string log_;
};
