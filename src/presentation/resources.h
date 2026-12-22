// Textures, sprite sheets, fonts, sound effects and music.
#pragma once
#include <cmath>
#include <map>
#include <string>
#include <vector>
#include "game.h"
#include "raylib.h"

// raylib sizes a font by its whole line. These sizes make one font pixel exactly one screen pixel.
constexpr float SMALL_SIZE = 14, BODY_SIZE = 16;   // the 10 and 12 pixel cuts of Fusion Pixel

// The game is laid out in units: 16 to a tile, 640 by 360 to a screen. The art has 32 pixels to a tile, so two to a unit.
constexpr int ART = 2;
inline float snap(float v) { return std::round(v * ART) / ART; }          // to the nearest picture pixel
inline float artW(const Texture2D& t) { return (float)t.width / ART; }     // a picture's size in units
inline float artH(const Texture2D& t) { return (float)t.height / ART; }
inline void drawArt(const Texture2D& t, float x, float y, Color c = WHITE, float scale = 1) { DrawTextureEx(t, {snap(x), snap(y)}, 0, scale / ART, c); }
void beginPicture(RenderTexture2D& target);                                // draw into a picture, in units

struct Sheet { Texture2D tex{}; int cell = 32, frames = 1; Vector2 foot{}; };   // cell and foot in picture pixels

// Colours from the art pack's palette.
namespace pal {
constexpr Color ink{36, 32, 42, 255}, ink2{58, 52, 64, 255}, paper{232, 220, 196, 255}, paper2{210, 196, 168, 255}, grey{157, 144, 121, 255}, brown{110, 80, 57, 255},
    red{200, 72, 58, 255}, darkRed{142, 47, 42, 255}, coral{224, 123, 95, 255}, gold{240, 207, 124, 255}, ochre{216, 168, 74, 255}, jade{144, 198, 170, 255}, deepJade{63, 122, 104, 255},
    water{169, 196, 198, 255}, water2{111, 151, 160, 255}, deepWater{69, 107, 120, 255}, white{228, 230, 224, 255}, slate{91, 94, 104, 255}, cream{255, 240, 184, 255};
}

class Resources {
public:
    void load(const std::string& root, const std::vector<int>& codepoints = {});
    void unload();
    const Texture2D& tex(const std::string& path);            // relative to assets/, without .png
    const Sheet& sheet(const std::string& character, const std::string& anim);
    int wallIndex(const std::string& name) const;
    Color tileColour(int tile) const { return tile >= 0 && tile < (int)tileColours_.size() ? tileColours_[tile] : BLANK; }
    Font small{}, body{};

    void play(const std::string& sound, float volume = 1, float pitch = 1);
    void music(const std::string& name);                      // fades over from whatever is playing
    void updateAudio(float dt, float musicVolume, float soundVolume);
private:
    std::string root_;
    std::map<std::string, Texture2D> textures_;
    std::map<std::string, Sheet> sheets_;
    std::map<std::string, Sound> sounds_;
    std::vector<std::string> walls_;
    std::vector<Color> tileColours_;
    Music current_{}; std::string playing_, wanted_; float fade_ = 0, soundVolume_ = 1;
    bool audio_ = false;
};
