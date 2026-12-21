// Everything designers define in data/: attacks, enemies, items, quests, dialogue, shops and the scroll map.
#pragma once
#include <map>
#include <string>
#include <vector>
#include "json.hpp"
#include "types.h"

namespace sm {
using json = nlohmann::json;

struct Condition {
    enum Kind { Flag, Reputation, Item, Power, Stat, Stage, Level, Pearls } kind = Flag;
    std::string id, op = ">=", stage;
    int value = 1;
};
struct Effect {
    enum Kind { Flag, Reputation, Item, Stage, Fight, Shop, Move, Power, Essence, Pearls, Message, Heal, Travel } kind = Flag;
    std::string id, text;
    int value = 0;
};
using Conditions = std::vector<Condition>;
using Effects = std::vector<Effect>;
Conditions parseConditions(const json& j);
Effects parseEffects(const json& j);

struct AttackDef {
    enum Shape { Arc, Circle, Lane, Lanes, Ring, Cross, Projectile } shape = Arc;
    std::string id, anim = "attack";
    float reach = 24, innerReach = 0, degrees = 90, width = 16;   // arc: reach+degrees, circle: reach, ring: innerReach..reach, lane/cross: reach+width
    int windup = 24, active = 6, recovery = 30;
    float damage = 10, stagger = 10, knockback = 2;
    int cooldown = 60, weight = 1, phase = 1;
    float minRange = 0, maxRange = 30;
    float lunge = 0;           // forward movement per active tick
    bool atTarget = false;     // the shape is centred on where the target stood when the windup began
    bool retarget = false;     // multi-hit atTarget attacks re-lock onto the target during each gap
    bool mark = false;         // draw the shape on the ground during the windup
    int stamina = 0, spirit = 0;
    float projectileSpeed = 0; int projectileCount = 1; float spread = 0; std::string projectileSprite;
    int hits = 1, gap = 0;     // one swing may strike several times, `gap` ticks apart
    int lanes = 1; float spacing = 0;   // Lanes: several parallel lanes with safe ground between them
    bool sideways = false;     // knocks the player aside instead of back; a negative knockback pulls
    bool turnsTide = false;    // reverses the current that belongs to this boss
    std::string weaponSprite;  // a prop swung round the attacker
    bool dodgeable() const { return shape == Projectile || active <= 15; }
    int strike() const { return hits * active + (hits - 1) * gap; }        // from the first dangerous tick to the last
    int total() const { return windup + strike() + recovery; }
    int hitAt(int t) const {   // which strike lands on this tick, or -1
        int k = t - windup - 1;
        return k < 0 || k >= strike() || k % (active + gap) >= active ? -1 : k / (active + gap);
    }
};

struct EnemyDef {
    std::string id, name, sprite, role = "minion";  // minion, elite, boss
    float hp = 20, defense = 0, speed = 1, sight = 130, leash = 260, radius = 7, halfWidth = 5, keepDistance = 22;
    float staggerMax = 20, blockDegrees = 0;
    float hides = 0;           // lies hidden until the player is this close
    bool shield = false;       // carries one, for drawing
    int rest = 40;             // ticks spent circling between attacks
    int essence = 10, pearlsMin = 0, pearlsMax = 0;
    float peachChance = 0;
    std::vector<std::string> attacks;
    std::vector<float> phases;  // health fractions at which the next phase begins
    std::string faction;
    bool minion() const { return role == "minion"; }
    bool boss() const { return role == "boss"; }
};

struct ItemDef {
    std::string id, name, text, icon, kind;  // weapon, armor, charm, consumable, key
    int price = 0;
    float multiplier = 1, defense = 0, health = 0, stamina = 0, spirit = 0, damageBonus = 0, staminaRegen = 0, essenceBonus = 0;
    float heal = 0;
    float currentResist = 0, killSpirit = 0, dodgeSaving = 0;   // shares of 1, except killSpirit
    bool upgradeOre = false;   // pays for one upgrade
    int maxCount = 99;
    bool equippable() const { return kind == "weapon" || kind == "armor" || kind == "charm"; }
};

struct QuestStage { std::string id, text; std::vector<std::string> next; bool end = false; };
struct QuestHook { std::string event, id; Conditions conditions; Effects effects; };
struct QuestDef {
    std::string id, name;
    bool main = false;                // listed first in the menu
    std::vector<QuestStage> stages;   // the first stage is where the quest starts
    std::vector<QuestHook> hooks;
    const QuestStage* stage(const std::string& s) const;
    bool leadsTo(const std::string& from, const std::string& to) const;   // directly or through other stages
};

struct Choice { std::string text, next, locked; Conditions conditions; Effects effects; };
struct DialogueNode { std::string id, speaker, text, next; Effects effects; std::vector<Choice> choices; };
struct DialogueStart { Conditions conditions; std::string node; };
struct DialogueDef { std::string id; std::vector<DialogueStart> starts; std::map<std::string, DialogueNode> nodes; };

struct ShopEntry { std::string item; Conditions conditions; int price = 0; };   // price 0: the item's own
struct ShopDef { std::string id, name, faction; int maxUpgrade = 5; std::vector<ShopEntry> stock; float discount = 0; Conditions discountIf; };   // faction may be empty: fixed prices

struct Place { std::string id, name, map, entry, icon; Vec2 pos; float revealRadius = 60; };   // passing this close puts the place on the map, rumor or not
struct EncounterChoice { std::string map; int weight = 1; };
struct TravelArea { std::string id, name; Rect rect; float chance = 0.05f; std::vector<EncounterChoice> encounters; };
struct ForcedEncounter { std::string map, flag; Conditions conditions; int afterTicks = 0; };
struct ScrollMapDef {
    float width = 640, height = 360, speed = 0.9f, enterRadius = 16;
    std::vector<Place> places;
    std::vector<TravelArea> areas;
    std::vector<Rect> blocked;
    std::vector<ForcedEncounter> forced;
    const Place* place(const std::string& id) const;
};

struct PowerDef { std::string id, name, text, attack, icon; };

// What a difficulty changes. Warning times and attack shapes are the same on all of them, so what the player learns stays true.
struct DifficultyDef {
    std::string id = "normal", name, text;
    float damageTaken = 1, enemyRest = 1;   // factors
    int attackers = 2;                      // ordinary enemies that may attack at the same time
};

struct Content {
    std::string root;
    std::map<std::string, AttackDef> attacks;
    std::map<std::string, EnemyDef> enemies;
    std::map<std::string, ItemDef> items;
    std::map<std::string, QuestDef> quests;
    std::map<std::string, DialogueDef> dialogue;
    std::map<std::string, ShopDef> shops;
    std::map<std::string, PowerDef> powers;
    std::map<std::string, std::string> factions;  // id -> name key
    std::map<std::string, std::string> strings;
    std::vector<DifficultyDef> difficulties;      // from easy to hard
    ScrollMapDef scroll;
    std::vector<std::string> errors;              // problems met while loading

    static Content load(const std::string& root);  // root holds data/ and maps/
    const std::string& text(const std::string& key) const;
};

// The content checker. An empty list means everything is consistent.
std::vector<std::string> checkContent(const Content& c);

}  // namespace sm
