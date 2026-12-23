// The main loop: logic at a fixed 60 ticks per second, drawing as fast as the display allows.
#include <cstdlib>
#include <ctime>
#include <filesystem>
#include <fstream>
#include "audio_events.h"
#include "game.h"
#include "playtest_log.h"
#include "input.h"
#include "raylib.h"
#include "resources.h"
#include "rlgl.h"
#include "ui.h"
#include "view.h"
#ifdef SM_DEBUG_TOOLS
#include "debug/debug_tools.h"
#endif

namespace fs = std::filesystem;

static std::string findRoot() {
    std::string exe = GetApplicationDirectory();
    for (std::string r : {exe, exe + "..", std::string(SM_SOURCE_DIR)}) if (fs::is_directory(fs::path(r) / "data") && fs::is_directory(fs::path(r) / "assets")) return r;
    return ".";
}

static std::string saveFolder() {
    auto env = [](const char* n) { const char* v = std::getenv(n); return std::string(v ? v : ""); };
    if (!env("STONE_MONKEY_SAVES").empty()) return env("STONE_MONKEY_SAVES");
#if defined(_WIN32)
    return env("APPDATA") + "/StoneMonkey";
#elif defined(__APPLE__)
    return env("HOME") + "/Library/Application Support/StoneMonkey";
#else
    return (env("XDG_DATA_HOME").empty() ? env("HOME") + "/.local/share" : env("XDG_DATA_HOME")) + "/stone-monkey";
#endif
}

int main(int argc, char** argv) {
    SetTraceLogLevel(LOG_WARNING);
    std::string script;
    for (int i = 1; i + 1 < argc; i++) if (std::string(argv[i]) == "--script") script = argv[i + 1];

    SetConfigFlags(FLAG_WINDOW_RESIZABLE | FLAG_VSYNC_HINT | (script.empty() ? 0 : FLAG_WINDOW_HIDDEN));
    InitWindow(VIEW_W * 2, VIEW_H * 2, "Stone Monkey");
    SetWindowMinSize(VIEW_W, VIEW_H);
    SetExitKey(KEY_NULL);
    if (script.empty()) InitAudioDevice();

    std::string root = findRoot(), saveDir = saveFolder();
    sm::Content content = sm::Content::load(root);
    for (auto& e : content.errors) TraceLog(LOG_ERROR, "%s", e.c_str());
    sm::SaveStore saves(saveDir);
    sm::PlaytestLog playtest;
    std::ofstream playtestFile;
    sm::Game game(content, &saves, (uint64_t)std::time(nullptr));

    Settings settings;
    std::string settingsFile = saveDir + "/settings.json";
    settings.load(settingsFile);
    Resources res;
    res.load(root, content.allCodepoints());
    Controls controls;
    View view(res, settings);
    view.init();
    Ui ui(res, view, settings, controls, settingsFile);
    AudioDirector audio(res);
#ifdef SM_DEBUG_TOOLS
    DebugTools debug(game, content, view, controls, root, script);
#endif

    RenderTexture2D target = LoadRenderTexture(VIEW_W * ART, VIEW_H * ART), enlarged{};
    const double TICK = 1.0 / sm::TICKS_PER_SECOND;
    double accumulator = 0;
    bool fullscreen = false;
    std::string shownLang;

    while (!WindowShouldClose() && !ui.quitRequested) {
        if (settings.language != shownLang) {
            shownLang = settings.language;
            SetWindowTitle(shownLang == "zh" ? "石猴 — Stone Monkey" : "Stone Monkey");
        }
        if (IsKeyPressed(KEY_F11)) { settings.fullscreen = !settings.fullscreen; settings.save(settingsFile); }
        if (settings.fullscreen != fullscreen && script.empty()) { fullscreen = settings.fullscreen; ToggleBorderlessWindowed(); }

        // screen pixels to a unit, always a whole number, with borders where the picture does not fit exactly
        float scale = std::max(1.f, std::floor(std::min(GetScreenWidth() / (float)VIEW_W, GetScreenHeight() / (float)VIEW_H)));
        Vector2 offset{std::floor((GetScreenWidth() - VIEW_W * scale) / 2), std::floor((GetScreenHeight() - VIEW_H * scale) / 2)};

        game.setDifficulty(settings.difficulty);
        accumulator += std::min((double)GetFrameTime(), 5 * TICK);   // never run more than 5 ticks per frame
#ifdef SM_DEBUG_TOOLS
        debug.beforePoll();
#endif
        controls.poll(settings, scale, offset);                      // presses are kept until a tick uses them
        bool hold = false;
#ifdef SM_DEBUG_TOOLS
        debug.frame(accumulator, TICK, hold);
        if (debug.finished()) break;
#endif
        sm::Mode mode = game.mode();
        while (accumulator >= TICK && !hold) {
            if (controls.mouseAttack && (controls.pending.light || controls.pending.heavy)) controls.pending.aim = (view.toWorld(controls.mouse) - (game.player().pos + sm::Vec2{0, -7})).norm();
            else controls.pending.aim = controls.pending.move;
            view.beforeTick(game);
            game.update(controls.pending);
            controls.pending.clearPresses();
            auto events = game.takeEvents();
            for (auto& e : events) { view.onEvent(game, e); ui.onEvent(game, e); audio.onEvent(game, e); }
            if (settings.playtestLog) {   // task 15: the playtest log stays on this computer, in the saves folder
                auto lines = playtest.take(game, events);
                if (!lines.empty()) {
                    if (!playtestFile.is_open()) {
                        std::time_t now = std::time(nullptr); char day[16]; std::strftime(day, sizeof day, "%Y-%m-%d", std::localtime(&now));
                        playtestFile.open(saveDir + "/playtest_" + day + ".log", std::ios::app);
                    }
                    for (auto& l : lines) playtestFile << l << '\n';
                    playtestFile.flush();
                }
            }
            view.update(game);
            ui.tick(game);
            accumulator -= TICK;
        }
        // the press that opened or closed a screen must not also act inside the next one
        if (game.mode() != mode) controls.nav = {};

        audio.update(game);
        res.updateAudio(GetFrameTime(), settings.music, settings.sound);
        if (game.mode() == sm::Mode::Menu && game.has(sm::Mode::Exploring)) view.minimap(game);

        mode = game.mode();
        beginPicture(target);
        ClearBackground(pal::ink);
        if (game.has(sm::Mode::Exploring)) view.draw(game, (float)(accumulator / TICK), target);
        ui.draw(game);
        EndTextureMode();
        if (game.mode() != mode) controls.pending.clearPresses();

        // An odd scale leaves the picture between two whole sizes, one and a half times on a 1920 by 1080 screen.
        // It is first enlarged to the next whole size and then smoothed down, so all its pixels stay equally large.
        float size = scale / ART; int whole = (int)std::ceil(size);
        bool even = size == (float)whole;
        const RenderTexture2D* shown = &target;
        rlDrawRenderBatchActive();
        SetTextureFilter(target.texture, even || whole > 1 ? TEXTURE_FILTER_POINT : TEXTURE_FILTER_BILINEAR);
        if (!even && whole > 1) {
            if (enlarged.texture.width != target.texture.width * whole) {
                if (enlarged.id) UnloadRenderTexture(enlarged);
                enlarged = LoadRenderTexture(target.texture.width * whole, target.texture.height * whole);
                SetTextureFilter(enlarged.texture, TEXTURE_FILTER_BILINEAR);
            }
            BeginTextureMode(enlarged);
            rlSetBlendFactors(RL_ONE, RL_ZERO, RL_FUNC_ADD);
            BeginBlendMode(BLEND_CUSTOM);
            DrawTexturePro(target.texture, {0, 0, (float)target.texture.width, -(float)target.texture.height}, {0, 0, (float)enlarged.texture.width, (float)enlarged.texture.height}, {0, 0}, 0, WHITE);
            EndBlendMode();
            EndTextureMode();
            shown = &enlarged;
        }

        BeginDrawing();
        ClearBackground(BLACK);
        rlSetBlendFactors(RL_ONE, RL_ZERO, RL_FUNC_ADD);   // the picture is opaque: ignore the alpha left by blending into it
        BeginBlendMode(BLEND_CUSTOM);
        DrawTexturePro(shown->texture, {0, 0, (float)shown->texture.width, -(float)shown->texture.height}, {offset.x, offset.y, VIEW_W * scale, VIEW_H * scale}, {0, 0}, 0, WHITE);
        EndBlendMode();
#ifdef SM_DEBUG_TOOLS
        debug.draw(target);
#endif
        EndDrawing();
    }
    if (enlarged.id) UnloadRenderTexture(enlarged);
    UnloadRenderTexture(target);
    res.unload();
    if (IsAudioDeviceReady()) CloseAudioDevice();
    CloseWindow();
    return 0;
}
