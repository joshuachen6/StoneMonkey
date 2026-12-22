#include "resources.h"
#include <algorithm>
#include <filesystem>
#include <fstream>
#include "rlgl.h"

void beginPicture(RenderTexture2D& target) { BeginTextureMode(target); rlScalef((float)ART, (float)ART, 1); }

void Resources::load(const std::string& root, const std::vector<int>& codepoints) {
    root_ = root + "/assets/";
    std::vector<int> cp;
    for (int c = 32; c < 127; c++) cp.push_back(c);
    for (int c : {0x2014, 0x2013, 0x2026, 0x2018, 0x2019, 0x201C, 0x201D, 0xD7, 0xB7, 0x25B6, 0x25C0, 0x2022,
                  0x3000, 0x3001, 0x3002, 0x300A, 0x300B, 0x3010, 0x3011, 0xFF01, 0xFF08, 0xFF09, 0xFF0C, 0xFF1A, 0xFF1B, 0xFF1F,
                  0x77F3, 0x7334, 0x7B80, 0x4F53, 0x4E2D, 0x6587}) cp.push_back(c);
    cp.insert(cp.end(), codepoints.begin(), codepoints.end());
    std::sort(cp.begin(), cp.end());
    cp.erase(std::unique(cp.begin(), cp.end()), cp.end());
    small = LoadFontEx((root_ + "fonts/fusion10.ttf").c_str(), (int)SMALL_SIZE, cp.data(), (int)cp.size());
    body = LoadFontEx((root_ + "fonts/fusion12.ttf").c_str(), (int)BODY_SIZE, cp.data(), (int)cp.size());
    SetTextureFilter(small.texture, TEXTURE_FILTER_POINT); SetTextureFilter(body.texture, TEXTURE_FILTER_POINT);

    std::ifstream si(root_ + "sprites/index.json");
    auto index = sm::json::parse(si, nullptr, false);
    if (index.is_object())
        for (auto& [who, table] : index.items())
            for (auto& [anim, a] : table.items()) {
                Sheet s;
                s.cell = a["cell"]; s.frames = a["frames"]; s.foot = {a["foot"][0], a["foot"][1]};
                s.tex = tex("sprites/" + who + "/" + anim);
                sheets_[who + "/" + anim] = s;
            }
    std::ifstream wi(root_ + "tiles/walls.json");
    auto w = sm::json::parse(wi, nullptr, false);
    if (w.is_array()) walls_ = w.get<std::vector<std::string>>();

    Image t = LoadImage((root_ + "tiles/terrain.png").c_str());
    for (int i = 0; i < (t.width / 32) * (t.height / 32); i++) {
        int r = 0, g = 0, b = 0;
        for (int y = 0; y < 32; y += 6) for (int x = 0; x < 32; x += 6) { Color c = GetImageColor(t, i % 16 * 32 + x, i / 16 * 32 + y); r += c.r; g += c.g; b += c.b; }
        tileColours_.push_back({(unsigned char)(r / 36), (unsigned char)(g / 36), (unsigned char)(b / 36), 255});
    }
    UnloadImage(t);

    audio_ = IsAudioDeviceReady();
    if (audio_)
        for (auto& f : std::filesystem::directory_iterator(root_ + "sounds"))
            if (f.path().extension() == ".wav") sounds_[f.path().stem().string()] = LoadSound(f.path().string().c_str());
}

void Resources::unload() {
    for (auto& [n, t] : textures_) UnloadTexture(t);
    for (auto& [n, s] : sounds_) UnloadSound(s);
    if (!playing_.empty()) UnloadMusicStream(current_);
    UnloadFont(small); UnloadFont(body);
}

const Texture2D& Resources::tex(const std::string& path) {
    auto it = textures_.find(path);
    if (it != textures_.end()) return it->second;
    Texture2D t = LoadTexture((root_ + path + ".png").c_str());
    SetTextureFilter(t, TEXTURE_FILTER_POINT);
    return textures_[path] = t;
}

const Sheet& Resources::sheet(const std::string& who, const std::string& anim) {
    auto it = sheets_.find(who + "/" + anim);
    if (it != sheets_.end()) return it->second;
    static Sheet none;
    it = sheets_.find(who + "/idle");
    return it != sheets_.end() ? it->second : none;
}

int Resources::wallIndex(const std::string& name) const {
    for (size_t i = 0; i < walls_.size(); i++) if (walls_[i] == name) return (int)i;
    return 0;
}

void Resources::play(const std::string& name, float volume, float pitch) {
    auto it = sounds_.find(name);
    if (it == sounds_.end()) return;
    SetSoundVolume(it->second, volume * soundVolume_);
    SetSoundPitch(it->second, pitch);
    PlaySound(it->second);
}

void Resources::music(const std::string& name) { wanted_ = name; }

void Resources::updateAudio(float dt, float musicVolume, float soundVolume) {
    soundVolume_ = soundVolume;
    if (!audio_) return;
    if (wanted_ != playing_) {
        fade_ -= dt * 1.6f;
        if (fade_ <= 0) {
            if (!playing_.empty()) UnloadMusicStream(current_);
            playing_ = wanted_; fade_ = 0;
            if (!playing_.empty()) {
                current_ = LoadMusicStream((root_ + "music/" + playing_ + ".ogg").c_str());
                current_.looping = true;
                PlayMusicStream(current_);
            }
        }
    } else fade_ = std::min(1.f, fade_ + dt * 1.6f);
    if (!playing_.empty()) { SetMusicVolume(current_, std::max(0.f, fade_) * musicVolume); UpdateMusicStream(current_); }
}
