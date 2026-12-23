#include "map.h"
#include <filesystem>
#include <fstream>
#include "tileson.hpp"

namespace sm {

template <class T> static std::string prop(T& o, const char* name) {
    auto* p = o.getProp(name);
    return p && p->getType() == tson::Type::String ? p->template getValue<std::string>() : "";
}
template <class T> static bool flag(T& o, const char* name) {
    auto* p = o.getProp(name);
    return p && p->getType() == tson::Type::Boolean && p->template getValue<bool>();
}
template <class T> static float number(T& o, const char* name, float def) {
    auto* p = o.getProp(name);
    if (!p) return def;
    if (p->getType() == tson::Type::Int) return (float)p->template getValue<int>();
    if (p->getType() == tson::Type::Float) return p->template getValue<float>();
    return def;
}
static Conditions conditionsOf(const std::string& s) { return s.empty() ? Conditions{} : parseConditions(json::parse(s)); }

bool loadMap(const std::string& root, const std::string& id, MapData& out, std::string& error) try {
    tson::Tileson reader;
    std::ifstream in(std::filesystem::path(root) / "maps" / (id + ".tmj"));
    if (!in) { error = "the map file is missing"; return false; }
    // Tilesets made of separate images have no sheet of their own. Tiled leaves those fields out, but Tileson 1.4.0
    // insists on them and divides by the column count. We draw by object name, so placeholders are enough.
    json doc = json::parse(in);
    for (auto& t : doc.at("tilesets")) {
        if (t.value("columns", 0) >= 1) continue;
        t.erase("tiles");
        t["columns"] = 1; t["image"] = ""; t["imagewidth"] = t["imageheight"] = 0;
    }
    std::string text = doc.dump();
    auto map = reader.parse(text.data(), text.size());
    if (map->getStatus() != tson::ParseStatus::OK) { error = map->getStatusMessage(); return false; }

    MapData m;
    m.id = id;
    m.width = map->getSize().x; m.height = map->getSize().y;
    float k = (float)TILE / map->getTileSize().x;      // maps are measured in picture pixels, the game in units of a sixteenth of a tile
    m.name = prop(*map, "name"); m.kind = prop(*map, "kind"); m.music = prop(*map, "music");
    m.ambient = number(*map, "ambient", 1); m.sea = flag(*map, "sea"); m.sky = flag(*map, "sky"); m.bossSeals = flag(*map, "boss_seals");

    int terrainFirst = 0, collisionFirst = 0;
    for (auto& t : map->getTilesets()) {
        if (t.getName() == "terrain") terrainFirst = t.getFirstgid();
        if (t.getName() == "collision") collisionFirst = t.getFirstgid();
    }
    auto cells = [&](tson::Layer& l) {
        std::vector<Cell> c;
        for (auto gid : l.getData()) c.push_back((int)gid < collisionFirst ? Cell::Open : (Cell)std::min(3, (int)gid - collisionFirst));
        return c;
    };
    for (auto& l : map->getLayers()) {
        if (l.getType() == tson::LayerType::TileLayer) {
            if (l.getName() == "collision") { m.collision = cells(l); continue; }
            if (l.getName() == "flood_collision") { m.flood = cells(l); continue; }
            TileLayer t{l.getName(), {}, conditionsOf(prop(l, "if"))};
            for (auto gid : l.getData()) t.tiles.push_back(gid == 0 ? -1 : (int)gid - terrainFirst);
            m.layers.push_back(t);
        } else if (l.getType() == tson::LayerType::ObjectGroup) {
            for (auto& o : l.getObjects()) {
                float x = o.getPosition().x * k, y = o.getPosition().y * k, w = o.getSize().x * k, h = o.getSize().y * k;
                std::string type = o.getType();
                if (type == "prop" || type == "building" || type == "wall") {   // image objects hang from their bottom-left corner
                    m.props.push_back({type, o.getName(), {x + w / 2, y}, flag(o, "flat"), l.getName() == "overhead", conditionsOf(prop(o, "if"))});
                    continue;
                }
                MapObject b;
                b.id = o.getName(); b.type = type; b.rect = {x, y, w, h};
                b.enemy = prop(o, "enemy"); b.sprite = prop(o, "sprite"); b.dialogue = prop(o, "dialogue");
                b.group = prop(o, "group"); b.target = prop(o, "target"); b.entry = prop(o, "entry");
                b.text = prop(o, "text"); b.prop = prop(o, "prop");
                b.dir = (int)number(o, "dir", 0); b.solid = flag(o, "solid"); b.waits = flag(o, "waits"); b.once = flag(o, "once");
                b.point = {number(o, "to_x", 0) * k, number(o, "to_y", 0) * k};
                b.flow = {number(o, "flow_x", 0), number(o, "flow_y", 0)}; b.boss = prop(o, "boss"); b.look = prop(o, "look"); b.standsFor = prop(o, "stands_for"); b.ambient = number(o, "ambient", 1);
                b.period = number(o, "period", 0); b.pause = number(o, "pause", 0); b.douse = prop(o, "douse"); b.delay = number(o, "delay", 0); b.power = prop(o, "power");
                b.conditions = conditionsOf(prop(o, "if"));
                std::string e = prop(o, "effects");
                if (!e.empty()) b.effects = parseEffects(json::parse(e));
                m.objects.push_back(b);
            }
        }
    }
    size_t n = (size_t)m.width * m.height;
    for (auto c : m.collision) m.gaps |= c == Cell::Gap;
    if (m.collision.size() != n) { error = "missing or wrong-sized collision layer"; return false; }
    if (!m.flood.empty() && m.flood.size() != n) { error = "wrong-sized flood_collision layer"; return false; }
    for (auto& l : m.layers) if (l.tiles.size() != n) { error = "wrong-sized layer " + l.name; return false; }
    out = std::move(m);
    return true;
} catch (const std::exception& e) { error = e.what(); return false; }

}  // namespace sm
