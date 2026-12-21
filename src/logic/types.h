// Basic types shared by the whole logic library. Nothing here may include raylib.
#pragma once
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <string>

namespace sm {

constexpr int TILE = 16;
constexpr int TICKS_PER_SECOND = 60;
constexpr float MAX_SPEED = 12.0f;  // pixels per tick: less than one tile, so nothing passes through a wall
constexpr float PI_F = 3.14159265f;

struct Vec2 {
    float x = 0, y = 0;
    Vec2 operator+(Vec2 o) const { return {x + o.x, y + o.y}; }
    Vec2 operator-(Vec2 o) const { return {x - o.x, y - o.y}; }
    Vec2 operator*(float s) const { return {x * s, y * s}; }
    Vec2& operator+=(Vec2 o) { x += o.x; y += o.y; return *this; }
    float len() const { return std::sqrt(x * x + y * y); }
    Vec2 norm() const { float l = len(); return l > 1e-5f ? Vec2{x / l, y / l} : Vec2{}; }
    float dot(Vec2 o) const { return x * o.x + y * o.y; }
};
inline float dist(Vec2 a, Vec2 b) { return (a - b).len(); }

struct Rect {
    float x = 0, y = 0, w = 0, h = 0;
    bool contains(Vec2 p) const { return p.x >= x && p.x < x + w && p.y >= y && p.y < y + h; }
    Vec2 centre() const { return {x + w / 2, y + h / 2}; }
};

// Sprite rows: south, south-east, east, north-east, north, north-west, west, south-west.
inline int direction8(Vec2 f) {
    int i = (int)std::lround(std::atan2(f.x, f.y) / (PI_F / 4));  // 0 = south, counter-clockwise on screen
    return (i + 8) % 8;
}
inline Vec2 directionVector(int d) { return {std::sin(d * PI_F / 4), std::cos(d * PI_F / 4)}; }

// Two opposite keys. While both are down the newer one wins, so rolling from one to the other never stops the player.
struct KeyPair {
    int dir = 0; bool less = false, more = false;
    int update(bool l, bool m) {
        if (l && m) { if (!less) dir = -1; else if (!more) dir = 1; }
        else dir = (int)m - (int)l;
        less = l; more = m;
        return dir;
    }
};

// The game's only source of randomness (splitmix64), so recorded fights replay identically.
struct Rng {
    uint64_t state = 1;
    uint64_t next() {
        uint64_t z = (state += 0x9E3779B97F4A7C15ull);
        z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ull;
        z = (z ^ (z >> 27)) * 0x94D049BB133111EBull;
        return z ^ (z >> 31);
    }
    int range(int lo, int hi) { return hi <= lo ? lo : lo + (int)(next() % (uint64_t)(hi - lo + 1)); }
    float unit() { return (float)(next() >> 40) / (float)(1 << 24); }
    bool chance(float p) { return unit() < p; }
};

struct Handle {
    uint16_t index = 0, generation = 0;  // generation 0 never refers to anything
    bool operator==(const Handle& o) const { return index == o.index && generation == o.generation; }
};

// Fixed-size list. A handle stops resolving as soon as its entity is removed.
template <class T, int N>
class Pool {
public:
    T* add(Handle* out = nullptr) {
        for (int i = 0; i < N; i++) {
            if (used_[i]) continue;
            used_[i] = true;
            items_[i] = T{};
            if (++gen_[i] == 0) gen_[i] = 1;
            items_[i].handle = {(uint16_t)i, gen_[i]};
            if (out) *out = items_[i].handle;
            return &items_[i];
        }
        return nullptr;
    }
    T* get(Handle h) { return h.generation && h.index < N && used_[h.index] && gen_[h.index] == h.generation ? &items_[h.index] : nullptr; }
    const T* get(Handle h) const { return const_cast<Pool*>(this)->get(h); }
    void remove(Handle h) { if (get(h)) used_[h.index] = false; }
    void clear() { used_.fill(false); }
    int count() const { return (int)std::count(used_.begin(), used_.end(), true); }
    template <class F> void each(F f) { for (int i = 0; i < N; i++) if (used_[i]) f(items_[i]); }
    template <class F> void each(F f) const { for (int i = 0; i < N; i++) if (used_[i]) f(items_[i]); }
private:
    std::array<T, N> items_{};
    std::array<bool, N> used_{};
    std::array<uint16_t, N> gen_{};
};

}  // namespace sm
