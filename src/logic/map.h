// A loaded Tiled map: tile layers for drawing, a collision grid, and the objects that live on it.
#pragma once
#include <string>
#include <vector>
#include "content.h"
#include "types.h"

namespace sm {

enum class Cell : uint8_t { Open = 0, Solid = 1, Water = 2, Gap = 3 };   // gap: the cloud sea; whoever stands over it falls

struct TileLayer { std::string name; std::vector<int> tiles; Conditions conditions; };  // tile id in terrain.png, -1 = empty
struct Prop { std::string kind, name; Vec2 pos; bool flat = false, overhead = false; Conditions conditions; };  // pos = bottom centre
struct MapObject {
    std::string id, type;            // enemy, npc, entry, exit, shrine, chest, sign, gap, barrier, location, area, point, current, shade, cloud, lava
    Rect rect;
    std::string enemy, sprite, dialogue, group, target, entry, text, prop;
    int dir = 0;
    std::string standsFor;           // npc: not here if the enemy with this id was beaten
    bool solid = false, waits = false, once = false;
    Vec2 point;                      // where a gap lands
    Vec2 flow;                       // current: push in pixels per tick
    std::string boss;                // current, lava: runs only in the second phase of this boss (lava: its first flow comes 90 ticks after the phase starts, or later by its delay)
    float ambient = 1;               // shade: the light inside it
    float period = 0, pause = 0;     // cloud: ticks to drift from rect to point (its top-left), and to wait at each end; lava: the cycle, and the part of it spent flowing
    float delay = 0;                 // lava: how far into its cycle it starts
    std::string douse;               // a flag set when a wave from the Ebb-Tide Staff washes over it
    std::string power;               // gap: the power that crosses it, when it is not the growing staff (the cloud, for a gap too wide to vault)
    std::string look;                // lava: drawn as something else that falls and blocks the ground for a while (coins)
    Conditions conditions;
    Effects effects;
};

struct MapData {
    std::string id, name, kind = "region", music = "river";
    float ambient = 1;               // below 1 the map is dark and lanterns glow
    bool sea = false;                // under water
    bool sky = false;                // in Heaven: the warrant is shown
    bool gaps = false;               // has cloud sea to fall into
    bool bossSeals = false;          // no way out while a boss is fighting
    int width = 0, height = 0;
    std::vector<TileLayer> layers;
    std::vector<Cell> collision;     // the "collision" layer
    std::vector<Cell> flood;         // the "flood_collision" layer, used while the flood layer is shown
    std::vector<Prop> props;
    std::vector<MapObject> objects;
    std::vector<uint8_t> shallow;    // wading tiles, for splashes

    Cell at(int x, int y) const { return x < 0 || y < 0 || x >= width || y >= height ? Cell::Solid : collision[y * width + x]; }
    bool solidAt(Vec2 p) const { return at((int)std::floor(p.x / TILE), (int)std::floor(p.y / TILE)) != Cell::Open; }
    const MapObject* object(const std::string& id) const {
        for (auto& o : objects) if (o.id == id) return &o;
        return nullptr;
    }
};

bool loadMap(const std::string& root, const std::string& id, MapData& out, std::string& error);

}  // namespace sm
