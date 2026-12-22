#include "content.h"
#include <filesystem>
#include <fstream>
#include <set>
#include "map.h"

namespace fs = std::filesystem;
namespace sm {

bool QuestDef::leadsTo(const std::string& from, const std::string& to) const {
    std::set<std::string> seen;
    std::vector<std::string> open{from};
    while (!open.empty()) {
        auto* s = stage(open.back());
        open.pop_back();
        if (!s) continue;
        for (auto& n : s->next) { if (n == to) return true; if (seen.insert(n).second) open.push_back(n); }
    }
    return false;
}

const QuestStage* QuestDef::stage(const std::string& s) const {
    for (auto& q : stages) if (q.id == s) return &q;
    return nullptr;
}
const Place* ScrollMapDef::place(const std::string& id) const {
    for (auto& p : places) if (p.id == id) return &p;
    return nullptr;
}

Conditions parseConditions(const json& j) {
    Conditions out;
    for (auto& e : j) {
        Condition c;
        c.op = e.value("op", ">=");
        c.value = e.value("value", e.contains("than") ? 0 : 1);
        if (e.contains("flag")) { c.kind = Condition::Flag; c.id = e["flag"]; c.other = e.value("than", ""); }
        else if (e.contains("reputation")) { c.kind = Condition::Reputation; c.id = e["reputation"]; }
        else if (e.contains("item")) { c.kind = Condition::Item; c.id = e["item"]; }
        else if (e.contains("power")) { c.kind = Condition::Power; c.id = e["power"]; }
        else if (e.contains("stat")) { c.kind = Condition::Stat; c.id = e["stat"]; }
        else if (e.contains("pearls")) { c.kind = Condition::Pearls; c.value = e["pearls"]; }
        else if (e.contains("level")) { c.kind = Condition::Level; c.value = e["level"]; }
        else if (e.contains("wearing")) { c.kind = Condition::Wearing; c.id = e["wearing"]; }
        else if (e.contains("stage")) {
            c.kind = Condition::Stage; c.id = e["stage"].at(0); c.stage = e["stage"].at(1);
            c.op = e.value("op", "==");
        } else throw std::runtime_error("unknown condition " + e.dump());
        out.push_back(c);
    }
    return out;
}

Effects parseEffects(const json& j) {
    Effects out;
    auto pair = [](Effect& f, const json& v) { f.id = v.at(0); f.value = v.at(1); };
    for (auto& e : j) {
        Effect f;
        if (e.contains("flag")) { f.kind = Effect::Flag; pair(f, e["flag"]); }
        else if (e.contains("reputation")) { f.kind = Effect::Reputation; pair(f, e["reputation"]); }
        else if (e.contains("item")) { f.kind = Effect::Item; pair(f, e["item"]); }
        else if (e.contains("stage")) { f.kind = Effect::Stage; f.id = e["stage"].at(0); f.text = e["stage"].at(1); }
        else if (e.contains("fight")) { f.kind = Effect::Fight; f.id = e["fight"]; }
        else if (e.contains("shop")) { f.kind = Effect::Shop; f.id = e["shop"]; }
        else if (e.contains("move")) { f.kind = Effect::Move; f.id = e["move"].at(0); f.text = e["move"].at(1); }
        else if (e.contains("power")) { f.kind = Effect::Power; f.id = e["power"]; }
        else if (e.contains("essence")) { f.kind = Effect::Essence; f.value = e["essence"]; }
        else if (e.contains("pearls")) { f.kind = Effect::Pearls; f.value = e["pearls"]; }
        else if (e.contains("message")) { f.kind = Effect::Message; f.text = e["message"]; }
        else if (e.contains("travel")) { f.kind = Effect::Travel; f.id = e["travel"].at(0); f.text = e["travel"].at(1); }
        else if (e.contains("heal")) { f.kind = Effect::Heal; }
        else if (e.contains("add")) { f.kind = Effect::Add; pair(f, e["add"]); if (e["add"].size() > 2) f.lo = e["add"][2]; if (e["add"].size() > 3) f.hi = e["add"][3]; }
        else if (e.contains("crime")) { f.kind = Effect::Crime; f.id = e["crime"]; if (f.id != "minor" && f.id != "major") throw std::runtime_error("a crime is minor or major: " + e.dump()); }
        else if (e.contains("confiscate")) { f.kind = Effect::Confiscate; }
        else if (e.contains("restore")) { f.kind = Effect::Restore; }
        else if (e.contains("signal")) { f.kind = Effect::Signal; f.id = e["signal"]; }
        else if (e.contains("spawn")) { f.kind = Effect::Spawn; auto& s = e["spawn"]; f.id = s.at(0); f.text = s.at(1); f.value = s.at(2); f.group = s.at(3); }
        else throw std::runtime_error("unknown effect " + e.dump());
        out.push_back(f);
    }
    return out;
}

static const json& orEmpty(const json& j, const char* key) {
    static const json none = json::array();
    auto it = j.find(key);
    return it == j.end() ? none : *it;
}

static AttackDef parseAttack(const json& j) {
    AttackDef a;
    a.id = j.at("id");
    auto& s = j.at("shape");
    std::string t = s.at("type");
    if (t == "arc") a.shape = AttackDef::Arc;
    else if (t == "circle") a.shape = AttackDef::Circle;
    else if (t == "lane") a.shape = AttackDef::Lane;
    else if (t == "lanes") a.shape = AttackDef::Lanes;
    else if (t == "ring") a.shape = AttackDef::Ring;
    else if (t == "cross") a.shape = AttackDef::Cross;
    else if (t == "projectile") a.shape = AttackDef::Projectile;
    else throw std::runtime_error("unknown attack shape " + t);
    a.reach = s.value("reach", 24.f); a.innerReach = s.value("inner_reach", 0.f); a.degrees = s.value("degrees", 90.f); a.width = s.value("width", 16.f);
    a.projectileSpeed = s.value("speed", 0.f); a.projectileCount = s.value("count", 1);
    a.spread = s.value("spread", 0.f); a.projectileSprite = s.value("sprite", "");
    a.anim = j.value("anim", "attack");
    a.windup = j.at("windup"); a.active = j.at("active"); a.recovery = j.at("recovery"); a.damage = j.at("damage");
    a.stagger = j.value("stagger", a.damage); a.knockback = j.value("knockback", 2.f);
    a.cooldown = j.value("cooldown", 60); a.weight = j.value("weight", 1); a.phase = j.value("phase", 1);
    if (j.contains("range")) { a.minRange = j["range"].at(0); a.maxRange = j["range"].at(1); }
    a.lunge = j.value("lunge", 0.f); a.atTarget = j.value("at_target", false); a.retarget = j.value("retarget", false); a.mark = j.value("mark", false);
    a.hits = j.value("hits", 1); a.gap = j.value("gap", 0); a.lanes = s.value("lanes", 1); a.spacing = s.value("spacing", 0.f);
    a.sideways = j.value("sideways", false); a.turnsTide = j.value("turns_tide", false); a.weaponSprite = j.value("weapon_sprite", ""); a.fx = j.value("fx", ""); a.element = j.value("element", ""); a.stun = j.value("stun", 0);
    a.power = j.value("power", ""); a.style = j.value("style", "");
    a.stamina = j.value("stamina", 0); a.spirit = j.value("spirit", 0);
    return a;
}

static EnemyDef parseEnemy(const json& j) {
    EnemyDef e;
    e.id = j.at("id"); e.name = j.at("name"); e.sprite = j.at("sprite"); e.role = j.value("role", "minion");
    e.hp = j.at("hp"); e.defense = j.value("defense", 0.f); e.speed = j.value("speed", 1.f);
    e.sight = j.value("sight", 130.f); e.leash = j.value("leash", 260.f); e.radius = j.value("radius", 7.f);
    e.halfWidth = j.value("half_width", 5.f); e.keepDistance = j.value("keep_distance", 22.f);
    e.staggerMax = j.value("stagger", 20.f); e.blockDegrees = j.value("block_degrees", 0.f); e.rest = j.value("rest", 40);
    e.hides = j.value("hides", 0.f); e.shield = j.value("shield", false);
    e.essence = j.value("essence", 0); e.peachChance = j.value("peach_chance", 0.f);
    if (j.contains("pearls")) { e.pearlsMin = j["pearls"].at(0); e.pearlsMax = j["pearls"].at(1); }
    e.attacks = j.at("attacks").get<std::vector<std::string>>();
    e.phases = j.value("phases", std::vector<float>{});
    e.faction = j.value("faction", ""); e.teleport = j.value("teleport", 0); e.flies = j.value("flies", false); e.mirror = j.value("mirror", false);
    return e;
}

static ItemDef parseItem(const json& j) {
    ItemDef i;
    i.id = j.at("id"); i.name = j.at("name"); i.text = j.at("text"); i.icon = j.at("icon"); i.kind = j.at("kind");
    i.price = j.value("price", 0); i.multiplier = j.value("multiplier", 1.f); i.defense = j.value("defense", 0.f);
    i.health = j.value("health", 0.f); i.stamina = j.value("stamina", 0.f); i.spirit = j.value("spirit", 0.f);
    i.damageBonus = j.value("damage_bonus", 0.f); i.staminaRegen = j.value("stamina_regen", 0.f);
    i.essenceBonus = j.value("essence_bonus", 0.f); i.heal = j.value("heal", 0.f); i.maxCount = j.value("max", 99);
    i.currentResist = j.value("current_resist", 0.f); i.killSpirit = j.value("kill_spirit", 0.f); i.dodgeSaving = j.value("dodge_saving", 0.f);
    i.upgradeOre = j.value("upgrade_ore", false); i.regalia = j.value("regalia", false); i.faction = j.value("faction", "");
    i.lightningGuard = j.value("lightning_guard", false) ? 1.f : 0.f; i.lightningResist = j.value("lightning_resist", 0.f);
    i.wave = j.value("wave", 0.f); i.airTicks = j.value("air_ticks", 0.f); i.fallSaving = j.value("fall_saving", 0.f);
    return i;
}

static QuestDef parseQuest(const json& j) {
    QuestDef q;
    q.id = j.at("id"); q.name = j.at("name"); q.main = j.value("main", false); q.act = j.value("act", 0);
    for (auto& s : j.at("stages"))
        q.stages.push_back({s.at("id"), s.at("text"), s.value("next", std::vector<std::string>{}), s.value("end", false)});
    for (auto& h : orEmpty(j, "on"))
        q.hooks.push_back({h.at("event"), h.at("id"), parseConditions(orEmpty(h, "if")), parseEffects(h.at("effects"))});
    return q;
}

static DialogueDef parseDialogue(const json& j) {
    DialogueDef d;
    d.id = j.at("id");
    for (auto& s : j.at("starts")) d.starts.push_back({parseConditions(orEmpty(s, "if")), s.at("node")});
    for (auto& [id, n] : j.at("nodes").items()) {
        DialogueNode node{id, n.value("speaker", ""), n.at("text"), n.value("next", ""), parseEffects(orEmpty(n, "effects")), {}, parseConditions(orEmpty(n, "if"))};
        for (auto& c : orEmpty(n, "choices"))
            node.choices.push_back({c.at("text"), c.value("next", ""), c.value("locked", ""),
                                    parseConditions(orEmpty(c, "if")), parseEffects(orEmpty(c, "effects")), parseConditions(orEmpty(c, "shown"))});
        d.nodes[id] = node;
    }
    return d;
}

static Rect parseRect(const json& j) { return {j.at(0), j.at(1), j.at(2), j.at(3)}; }

static ScrollMapDef parseScroll(const json& j) {
    ScrollMapDef m;
    m.speed = j.value("speed", m.speed); m.enterRadius = j.value("enter_radius", m.enterRadius);
    for (auto& p : j.at("places"))
        m.places.push_back({p.at("id"), p.at("name"), p.at("map"), p.at("entry"), p.value("icon", ""), p.value("power", ""),
                            {p.at("pos").at(0), p.at("pos").at(1)}, p.value("reveal_radius", Place{}.revealRadius)});
    for (auto& a : j.at("areas")) {
        TravelArea t{a.at("id"), a.at("name"), parseRect(a.at("rect")), a.at("chance"), {}};
        for (auto& e : a.at("encounters")) t.encounters.push_back({e.at("map"), e.value("weight", 1)});
        m.areas.push_back(t);
    }
    for (auto& r : orEmpty(j, "blocked")) m.blocked.push_back(parseRect(r));
    for (auto& f : orEmpty(j, "forced"))
        m.forced.push_back({f.at("map"), f.at("flag"), parseConditions(orEmpty(f, "if")), f.value("after", 0)});
    return m;
}

Content Content::load(const std::string& root) {
    Content c;
    c.root = root;
    auto parse = [&](const fs::path& p, auto fn) {
        try {
            std::ifstream in(p);
            if (!in) throw std::runtime_error("cannot open file");
            fn(json::parse(in));
        } catch (const std::exception& e) { c.errors.push_back(p.string() + ": " + e.what()); }
    };
    // A file may hold one definition or a list of them.
    auto folder = [&](const char* name, auto& into, auto parseOne) {
        fs::path dir = fs::path(root) / "data" / name;
        if (!fs::is_directory(dir)) { c.errors.push_back(dir.string() + ": missing folder"); return; }
        std::set<fs::path> files;
        for (auto& f : fs::directory_iterator(dir)) if (f.path().extension() == ".json") files.insert(f.path());
        for (auto& f : files) parse(f, [&](const json& j) {
            auto one = [&](const json& e) {
                auto d = parseOne(e);
                if (!into.emplace(d.id, d).second) c.errors.push_back(f.string() + ": duplicate id '" + d.id + "'");
            };
            if (j.is_array()) for (auto& e : j) one(e); else one(j);
        });
    };
    folder("attacks", c.attacks, parseAttack);
    folder("enemies", c.enemies, parseEnemy);
    folder("items", c.items, parseItem);
    folder("quests", c.quests, parseQuest);
    folder("dialogue", c.dialogue, parseDialogue);
    fs::path data = fs::path(root) / "data";
    parse(data / "factions.json", [&](const json& j) { for (auto& f : j) c.factions[f.at("id")] = f.at("name"); });
    parse(data / "text_en.json", [&](const json& j) { c.strings = j.get<std::map<std::string, std::string>>(); });
    if (fs::exists(data / "text_zh.json"))
        parse(data / "text_zh.json", [&](const json& j) { c.locales["zh"] = j.get<std::map<std::string, std::string>>(); });
    parse(data / "scroll_map.json", [&](const json& j) { c.scroll = parseScroll(j); });
    parse(data / "powers.json", [&](const json& j) {
        for (auto& p : j) c.powers[p.at("id")] = {p.at("id"), p.at("name"), p.at("text"), p.value("attack", ""), p.at("icon"), p.value("keys", std::vector<std::string>{"power"})};
    });
    parse(data / "difficulty.json", [&](const json& j) {
        for (auto& d : j) c.difficulties.push_back({d.at("id"), d.at("name"), d.at("text"), d.at("damage_taken"), d.at("enemy_rest"), d.at("attackers")});
    });
    parse(data / "shops.json", [&](const json& j) {
        for (auto& s : j) {
            ShopDef d{s.at("id"), s.at("name"), s.value("faction", ""), s.at("max_upgrade"), {}, s.value("discount", 0.f), parseConditions(orEmpty(s, "discount_if"))};
            for (auto& e : s.at("stock")) d.stock.push_back({e.at("item"), parseConditions(orEmpty(e, "if")), e.value("price", 0)});
            c.shops[d.id] = d;
        }
    });
    return c;
}

const std::string& Content::text(const std::string& key, const std::string& lang) const {
    if (!lang.empty() && lang != "en") {
        if (auto loc = locales.find(lang); loc != locales.end()) {
            if (auto it = loc->second.find(key); it != loc->second.end() && !it->second.empty()) return it->second;
        }
    }
    auto it = strings.find(key);
    return it == strings.end() ? key : it->second;
}

std::vector<int> Content::allCodepoints() const {
    std::set<int> cps;
    for (int ch = 32; ch < 127; ch++) cps.insert(ch);
    auto scan = [&](const std::string& s) {
        for (size_t i = 0; i < s.size();) {
            unsigned char b = (unsigned char)s[i];
            int cp = b; size_t len = 1;
            if ((b & 0x80) == 0) { cp = b; len = 1; }
            else if ((b & 0xE0) == 0xC0 && i + 1 < s.size()) { cp = ((b & 0x1F) << 6) | ((unsigned char)s[i + 1] & 0x3F); len = 2; }
            else if ((b & 0xF0) == 0xE0 && i + 2 < s.size()) { cp = ((b & 0x0F) << 12) | (((unsigned char)s[i + 1] & 0x3F) << 6) | ((unsigned char)s[i + 2] & 0x3F); len = 3; }
            else if ((b & 0xF8) == 0xF0 && i + 3 < s.size()) { cp = ((b & 0x07) << 18) | (((unsigned char)s[i + 1] & 0x3F) << 12) | (((unsigned char)s[i + 2] & 0x3F) << 6) | ((unsigned char)s[i + 3] & 0x3F); len = 4; }
            if (cp >= 32) cps.insert(cp);
            i += len;
        }
    };
    for (auto& [k, v] : strings) scan(v);
    for (auto& [lang, tbl] : locales) for (auto& [k, v] : tbl) scan(v);
    return {cps.begin(), cps.end()};
}

// ------------------------------------------------------------------------------------------------ checker

namespace {
struct Checker {
    explicit Checker(const Content& content) : c(content) {}
    const Content& c;
    std::vector<std::string> out;
    std::set<std::string> flagsSet, flagsRead, stagesSet, itemsGiven;
    std::set<std::string> fights, fightsAvailable, dialogueUsed, textUsed, movable{"player"}, points;
    std::vector<std::array<std::string, 3>> moves;
    std::vector<std::array<std::string, 2>> spawnPoints;

    void fail(const std::string& where, const std::string& what) { out.push_back(where + ": " + what); }
    template <class M> void known(const M& m, const std::string& id, const std::string& where, const char* kind) {
        if (!m.count(id)) fail(where, std::string("unknown ") + kind + " '" + id + "'");
    }
    void text(const std::string& key, const std::string& where) {
        if (!key.empty()) {
            textUsed.insert(key);
            if (!c.strings.count(key)) fail(where, "no text for '" + key + "'");
        }
    }
    void stageKnown(const std::string& q, const std::string& s, const std::string& where) {
        auto it = c.quests.find(q);
        if (it == c.quests.end()) fail(where, "unknown quest '" + q + "'");
        else if (!s.empty() && !it->second.stage(s)) fail(where, "unknown stage '" + q + "." + s + "'");
    }
    void conditions(const Conditions& cs, const std::string& where) {
        static const std::set<std::string> ops{">=", "<=", "==", "!=", ">", "<"}, stats{"vitality", "endurance", "strength", "spirit"};
        for (auto& k : cs) {
            if (!ops.count(k.op)) fail(where, "unknown comparison '" + k.op + "'");
            switch (k.kind) {
                case Condition::Flag: flagsRead.insert(k.id); if (!k.other.empty()) flagsRead.insert(k.other); break;
                case Condition::Reputation: known(c.factions, k.id, where, "faction"); break;
                case Condition::Item: known(c.items, k.id, where, "item"); break;
                case Condition::Power: known(c.powers, k.id, where, "power"); break;
                case Condition::Stat: if (!stats.count(k.id)) fail(where, "unknown stat '" + k.id + "'"); break;
                case Condition::Stage: stageKnown(k.id, k.stage, where); if (k.op == ">" || k.op == "<=") fail(where, "a stage can be compared with ==, !=, >= or <"); break;
                case Condition::Wearing: known(c.items, k.id, where, "item"); break;
                case Condition::Level: case Condition::Pearls: break;
            }
        }
    }
    void effects(const Effects& es, const std::string& where) {
        for (auto& e : es) switch (e.kind) {
            case Effect::Flag: flagsSet.insert(e.id); break;
            case Effect::Reputation: known(c.factions, e.id, where, "faction"); break;
            case Effect::Item: known(c.items, e.id, where, "item"); if (e.value > 0) itemsGiven.insert(e.id); break;
            case Effect::Stage: stageKnown(e.id, e.text, where); stagesSet.insert(e.id + "." + e.text); break;
            case Effect::Fight: fights.insert(e.id); break;
            case Effect::Shop: known(c.shops, e.id, where, "shop"); break;
            case Effect::Power: known(c.powers, e.id, where, "power"); break;
            case Effect::Move: moves.push_back({where, e.id, e.text}); break;
            case Effect::Message: text(e.text, where); break;
            case Effect::Travel: if (e.id == "scroll") { if (!c.scroll.place(e.text)) fail(where, "unknown place '" + e.text + "'"); } else links.push_back({where, e.id, e.text}); break;
            case Effect::Add: flagsSet.insert(e.id); flagsRead.insert(e.id); break;
            case Effect::Crime: flagsSet.insert("sky.warrant"); break;
            case Effect::Confiscate: for (auto& [id, it] : c.items) if (it.regalia) flagsSet.insert("sky.vault." + id); break;
            case Effect::Spawn: known(c.enemies, e.id, where, "enemy"); spawnPoints.push_back({where, e.text}); fightsAvailable.insert(e.group); if (e.value < 1 || e.value > 8) fail(where, "spawns 1 to 8 at a time"); break;
            default: break;
        }
    }
    void idFormat(const std::string& id, const std::string& where) {
        for (char ch : id) if (!(std::islower((unsigned char)ch) || std::isdigit((unsigned char)ch) || ch == '_')) {
            fail(where, "id must be lowercase with underscores"); return;
        }
    }

    void attack(const AttackDef& a, bool byEnemy) {
        std::string w = "attack " + a.id;
        idFormat(a.id, w);
        if (a.active < 1 || a.recovery < 0) fail(w, "timings must be positive");
        if (a.lunge > MAX_SPEED || a.projectileSpeed > MAX_SPEED) fail(w, "moves faster than 12 pixels per tick");
        if (a.shape == AttackDef::Projectile && a.projectileSpeed <= 0) fail(w, "projectile needs a speed");
        static const std::set<std::string> projSprites{"", "arrow", "harpoon", "jade", "water", "petal", "bolt", "ember"};
        if (!projSprites.count(a.projectileSprite)) fail(w, "unknown projectile sprite '" + a.projectileSprite + "'");
        static const std::set<std::string> fxThemes{"", "water", "jade", "bone", "snow"};
        if (!fxThemes.count(a.fx)) fail(w, "unknown fx theme '" + a.fx + "'");
        if (!byEnemy) return;
        // The fairness rules from section 7 of the design document.
        if (a.windup < 24) fail(w, "windup is shorter than 24 ticks");
        if (a.hits < 1 || a.gap < 0) fail(w, "needs at least one hit and no negative gap");
        if (a.retarget && a.hits > 1 && a.gap < 24) fail(w, "retargeting strikes need a gap of at least 24 ticks");
        if (a.shape == AttackDef::Ring && (a.innerReach <= 0 || a.innerReach >= a.reach)) fail(w, "ring needs 0 < inner_reach < reach");
        if (a.shape == AttackDef::Lanes && a.spacing - a.width < 24) fail(w, "leaves no room to stand between its lanes");
        bool large = a.shape == AttackDef::Circle || a.shape == AttackDef::Lanes || a.shape == AttackDef::Ring || a.shape == AttackDef::Cross || (a.shape != AttackDef::Projectile && a.reach >= 48) || a.lunge > 3;
        if (large && !a.mark) fail(w, "large attacks must mark the ground");
        if (!a.dodgeable()) {
            float walk = a.windup * 1.5f;   // walking speed is 1.5 pixels per tick
            if (a.shape == AttackDef::Circle ? walk < a.reach : false) fail(w, "cannot be dodged through and is too wide to walk out of");
        }
    }

    void run() {
        out = c.errors;
        std::set<std::string> enemyAttacks;
        for (auto& [id, e] : c.enemies) {
            std::string w = "enemy " + id;
            idFormat(id, w); text(e.name, w);
            if (e.attacks.empty()) fail(w, "has no attacks");
            for (auto& a : e.attacks) { known(c.attacks, a, w, "attack"); enemyAttacks.insert(a); }
            if (!e.faction.empty()) known(c.factions, e.faction, w, "faction");
            if (e.role != "minion" && e.role != "elite" && e.role != "boss") fail(w, "unknown role '" + e.role + "'");
            file("assets/sprites/" + e.sprite + "/idle.png", w);
        }
        for (auto& [id, a] : c.attacks) {
            attack(a, enemyAttacks.count(id) > 0);
            if (!a.power.empty()) known(c.powers, a.power, "attack " + id, "power");
            if (!a.style.empty() && a.style != "light" && a.style != "heavy") fail("attack " + id, "style is light or heavy");
        }
        for (auto id : {"player_light", "player_heavy"}) known(c.attacks, id, "player", "attack");
        for (auto& [id, i] : c.items) {
            std::string w = "item " + id;
            idFormat(id, w); text(i.name, w); text(i.text, w); file("assets/icons/" + i.icon + ".png", w);
            static const std::set<std::string> kinds{"weapon", "armor", "charm", "consumable", "key", "ore", "blessing"};
            if (!kinds.count(i.kind)) fail(w, "unknown kind '" + i.kind + "'");
        }
        bool normal = false;
        for (auto& d : c.difficulties) {
            normal |= d.id == "normal";
            for (auto& key : {d.name, d.text}) if (!c.strings.count(key)) fail("difficulty '" + d.id + "'", "no text for '" + key + "'");
            if (d.damageTaken <= 0 || d.enemyRest <= 0 || d.attackers < 1) fail("difficulty '" + d.id + "'", "values must be above zero");
        }
        if (!normal) fail("difficulty.json", "there is no 'normal'");
        for (auto& [id, p] : c.powers) {
            if (!p.attack.empty()) known(c.attacks, p.attack, "power " + id, "attack");
            text(p.name, "power " + id); text(p.text, "power " + id);
            file("assets/icons/" + p.icon + ".png", "power " + id);
            static const std::set<std::string> actions{"up", "down", "left", "right", "sprint", "light", "heavy", "dodge", "eat", "power", "interact", "menu", "pause"};   // input.cpp's ACTION_IDS
            if (p.keys.empty()) fail("power " + id, "names no keys");
            for (auto& k : p.keys) if (!actions.count(k)) fail("power " + id, "'" + k + "' is not a control");
        }
        for (auto& [id, n] : c.factions) text(n, "faction " + id);
        for (auto& [id, s] : c.shops) {
            text(s.name, "shop " + id); conditions(s.discountIf, "shop " + id); if (!s.faction.empty()) known(c.factions, s.faction, "shop " + id, "faction");
            for (auto& e : s.stock) {
                known(c.items, e.item, "shop " + id, "item"); conditions(e.conditions, "shop " + id); itemsGiven.insert(e.item);
                if (c.items.count(e.item) && c.items.at(e.item).price <= 0 && e.price <= 0) fail("shop " + id, e.item + " has no price");
            }
        }
        for (auto& [id, d] : c.dialogue) dialogue(d);
        for (auto& [id, q] : c.quests) for (auto& h : q.hooks) {
            static const std::set<std::string> events{"enemy_killed", "group_cleared", "item_gained", "location_entered", "map_entered", "reputation_changed", "signal", "player_died", "night"};
            if (!events.count(h.event)) fail("quest " + id, "unknown event '" + h.event + "'");
            conditions(h.conditions, "quest " + id); effects(h.effects, "quest " + id);
        }
        dialogueUsed.insert("prologue");   // opened by newGame
        maps();
        scroll();
        for (auto& [id, q] : c.quests) quest(q);
        for (auto& f : fights) if (!fightsAvailable.count(f)) fail("fight " + f, "no map has this enemy group");
        for (auto& m : moves) if (!movable.count(m[1]) || !points.count(m[2])) fail(m[0], "cannot move '" + m[1] + "' to '" + m[2] + "'");
        for (auto& s : spawnPoints) if (!points.count(s[1])) fail(s[0], "spawns at an unknown point '" + s[1] + "'");
        for (auto& f : flagsRead) if (!flagsSet.count(f)) fail("flag " + f, "is tested but nothing sets it");
        for (auto& [id, d] : c.dialogue) if (!dialogueUsed.count(id)) fail("dialogue " + id, "is not used by any map");
        for (auto& [lang, tbl] : c.locales) {
            auto ph = [](const std::string& s) {
                std::set<std::string> out;
                for (size_t i = 0; (i = s.find('{', i)) != std::string::npos;) {
                    size_t j = s.find('}', i + 1);
                    if (j == std::string::npos) break;
                    out.insert(s.substr(i, j - i + 1));
                    i = j + 1;
                }
                return out;
            };
            for (auto& [k, en] : c.strings) {
                auto it = tbl.find(k);
                if (it == tbl.end() || it->second.empty()) fail("text_" + lang + ".json", "missing translation for '" + k + "'");
                else if (ph(en) != ph(it->second)) fail("text_" + lang + ".json", "placeholder mismatch in '" + k + "'");
            }
            for (auto& [k, v] : tbl) if (!c.strings.count(k)) fail("text_" + lang + ".json", "unknown key '" + k + "'");
        }
        for (auto& [k, v] : c.strings) if (k.rfind("dialogue.", 0) == 0 && !textUsed.count(k)) fail("text " + k, "is not used by any dialogue");
    }

    void file(const std::string& rel, const std::string& where) {
        if (!fs::exists(fs::path(c.root) / rel)) fail(where, "missing file " + rel);
    }

    void dialogue(const DialogueDef& d) {
        std::string w = "dialogue " + d.id;
        idFormat(d.id, w);
        std::set<std::string> reached;
        std::vector<std::string> open;
        auto go = [&](const std::string& n, const std::string& from) {
            if (n.empty()) return;
            if (!d.nodes.count(n)) { fail(w, "'" + from + "' leads nowhere: no node '" + n + "'"); return; }
            if (reached.insert(n).second) open.push_back(n);
        };
        if (d.starts.empty() || !d.starts.back().conditions.empty()) fail(w, "the last start must have no conditions");
        for (auto& s : d.starts) { conditions(s.conditions, w); go(s.node, "start"); }
        while (!open.empty()) {
            auto& n = d.nodes.at(open.back()); open.pop_back();
            text(n.text, w); text(n.speaker, w); effects(n.effects, w); conditions(n.conditions, w); go(n.next, n.id);
            if (!n.conditions.empty() && !n.choices.empty()) fail(w, "node '" + n.id + "' may be passed over, so it cannot offer choices");
            bool free = n.choices.empty();
            for (auto& ch : n.choices) {
                text(ch.text, w); text(ch.locked, w); conditions(ch.conditions, w); conditions(ch.shown, w); effects(ch.effects, w); go(ch.next, n.id);
                free |= ch.conditions.empty() && ch.shown.empty();
            }
            if (!free) fail(w, "node '" + n.id + "' can leave the player without a choice");
        }
        for (auto& [id, n] : d.nodes) if (!reached.count(id)) fail(w, "node '" + id + "' is never reached");
    }

    void quest(const QuestDef& q) {
        std::string w = "quest " + q.id;
        idFormat(q.id, w); text(q.name, w);
        std::set<std::string> reached;
        std::vector<std::string> open;
        if (q.stages.empty()) { fail(w, "has no stages"); return; }
        open.push_back(q.stages[0].id); reached.insert(open[0]);
        while (!open.empty()) {
            auto* s = q.stage(open.back()); open.pop_back();
            if (!s) continue;
            if (s->next.empty() != s->end) fail(w, "stage '" + s->id + "' must have either a next stage or \"end\": true");
            for (auto& n : s->next) {
                if (!q.stage(n)) fail(w, "unknown next stage '" + n + "'");
                if (reached.insert(n).second) open.push_back(n);
            }
        }
        for (auto& s : q.stages) {
            text(s.text, w);
            if (!reached.count(s.id)) fail(w, "stage '" + s.id + "' cannot be reached");
            if (!stagesSet.count(q.id + "." + s.id)) fail(w, "nothing sets stage '" + s.id + "'");
        }
    }

    std::map<std::string, std::set<std::string>> entries;  // map -> entry names
    std::vector<std::array<std::string, 3>> links;         // where, map, entry

    void maps() {
        std::set<std::string> ids;
        fs::path dir = fs::path(c.root) / "maps";
        if (!fs::is_directory(dir)) { fail("maps", "missing folder"); return; }
        for (auto& f : fs::directory_iterator(dir)) {
            if (f.path().extension() != ".tmj") continue;
            std::string name = f.path().stem().string(), w = "map " + name, err;
            MapData m;
            if (!loadMap(c.root, name, m, err)) { fail(w, err); continue; }
            static const std::map<std::string, std::pair<int, int>> limits{
                {"region", {192, 192}}, {"hub", {64, 64}}, {"interior", {40, 24}}, {"encounter", {48, 32}}};
            auto lim = limits.find(m.kind);
            if (lim == limits.end()) fail(w, "unknown map kind '" + m.kind + "'");
            else if (m.width > lim->second.first || m.height > lim->second.second) fail(w, "is larger than allowed for a " + m.kind);
            text(m.name, w);
            file("assets/music/" + m.music + ".ogg", w);
            int enemies = 0;
            for (auto& o : m.objects) {
                std::string ow = w + " object " + (o.id.empty() ? "?" : o.id);
                if (o.id.empty()) { fail(ow, "has no id"); continue; }
                if (o.type != "entry" && !ids.insert(name + "/" + o.id).second) fail(ow, "duplicate id");
                conditions(o.conditions, ow); effects(o.effects, ow);
                if (!o.douse.empty()) flagsSet.insert(o.douse);
                if (!o.dialogue.empty()) { known(c.dialogue, o.dialogue, ow, "dialogue"); dialogueUsed.insert(o.dialogue); }
                if (o.type == "point") points.insert(o.id);
                if (o.type == "npc" || o.type == "enemy") movable.insert(o.id);
                if (o.type == "enemy") {
                    known(c.enemies, o.enemy, ow, "enemy"); enemies++;
                    if (!o.group.empty()) fightsAvailable.insert(o.group);
                    if (m.solidAt(o.rect.centre())) fail(ow, "stands inside something solid");
                } else if (o.type == "npc") {
                    file("assets/sprites/" + o.sprite + "/idle.png", ow);
                    if (o.dialogue.empty()) fail(ow, "has nothing to say");
                    if (auto* foe = m.object(o.standsFor); !o.standsFor.empty() && (!foe || foe->type != "enemy")) fail(ow, "stands for an unknown enemy '" + o.standsFor + "'");
                } else if (o.type == "entry") {
                    entries[name].insert(o.id);
                    if (m.solidAt(o.rect.centre())) fail(ow, "stands inside something solid");
                } else if (o.type == "exit") {
                    if (o.target == "scroll") { if (!c.scroll.place(o.entry)) fail(ow, "unknown place '" + o.entry + "'"); }
                    else links.push_back({ow, o.target, o.entry});
                } else if (o.type == "location") { text(o.text, ow); flagsSet.insert("seen." + o.id); }
                else if (o.type == "gap") { if (m.solidAt(o.point)) fail(ow, "lands inside something solid"); }
                else if (o.type == "current") {
                    if (o.flow.len() <= 0 || o.flow.len() > 4) fail(ow, "a current needs a push of at most 4 pixels per tick");
                    if (!o.boss.empty()) known(c.enemies, o.boss, ow, "enemy");
                } else if (o.type == "shade") { if (o.ambient <= 0 || o.ambient > 1) fail(ow, "ambient must be between 0 and 1"); }
                else if (o.type == "cloud") {
                    if (!m.gaps) fail(ow, "drifts over a map with no cloud sea");
                    if (o.period < 30) fail(ow, "a drifting cloud needs a period of at least 30 ticks");
                }
                else if (o.type == "lava") {
                    if (o.period < 120 || o.pause <= 0 || o.pause > o.period - 90) fail(ow, "lava needs a period of at least 120 ticks, and at least 90 of them cool");
                }
                else if (o.type != "shrine" && o.type != "chest" && o.type != "sign" && o.type != "barrier" && o.type != "point" && o.type != "area")
                    fail(ow, "unknown type '" + o.type + "'");
            }
            if (enemies > 64) fail(w, "has more than 64 enemies");
            for (auto& l : m.layers) conditions(l.conditions, w + " layer " + l.name);
            for (auto& p : m.props) if (p.kind != "wall") file("assets/" + p.kind + "s/" + p.name + ".png", w);
        }
    }
    void scroll() {
        for (auto& p : c.scroll.places) {
            if (p.revealRadius < c.scroll.enterRadius) fail("scroll map place '" + p.id + "'", "cannot be discovered by walking over it: reveal_radius is below enter_radius");
            text(p.name, "place " + p.id); links.push_back({"place " + p.id, p.map, p.entry});
            if (!p.power.empty()) known(c.powers, p.power, "place " + p.id, "power");
            flagsSet.insert("place." + p.id);
        }
        for (auto& a : c.scroll.areas) {
            text(a.name, "area " + a.id);
            if (a.chance < 0 || a.chance > .2f) fail("area " + a.id, "encounter chance is out of range");
            for (auto& e : a.encounters) links.push_back({"area " + a.id, e.map, "start"});
        }
        for (auto& f : c.scroll.forced) { links.push_back({"forced encounter", f.map, "start"}); flagsSet.insert(f.flag); }
        for (auto& f : c.scroll.forced) conditions(f.conditions, "forced encounter");
        for (auto& l : links) {
            if (!entries.count(l[1])) fail(l[0], "leads to missing map '" + l[1] + "'");
            else if (!entries[l[1]].count(l[2])) fail(l[0], "leads to missing entry '" + l[1] + "/" + l[2] + "'");
        }
    }
};
}  // namespace

std::vector<std::string> checkContent(const Content& c) {
    Checker k{c};
    k.run();
    return k.out;
}

}  // namespace sm
