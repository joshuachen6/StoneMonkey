// Everything designers define in data/: attacks, enemies, items, quests, dialogue, shops and the scroll map.
#pragma once
#include <array>
#include <map>
#include <string>
#include <vector>
#include "json.hpp"
#include "types.h"

namespace sm {
using json = nlohmann::json;

struct Condition {
    enum Kind { Flag, Reputation, Item, Power, Stat, Stage, Level, Pearls, Wearing } kind = Flag;
    std::string id, op = ">=", stage;
    int value = 1;
    std::string other;          // flag: compare with this flag (plus value) instead of with value alone
};
struct Effect {
    enum Kind { Flag, Reputation, Item, Stage, Fight, Shop, Move, Power, Essence, Pearls, Message, Heal, Travel, Add, Crime, Confiscate, Restore, Signal, Spawn } kind = Flag;
    std::string id, text;
    int value = 0;
    int lo = 0, hi = 1 << 30;   // add: the flag stays within these
    std::string group;          // spawn: the fight the newcomers belong to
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
    int disarm = 0;            // pulls the player's staff away for this many ticks: bare hands, light blows only
    std::vector<std::string> then;   // a combo: one of these follows at once, `thenAfter` ticks into this attack's recovery
    int thenAfter = 0;
    std::string weaponSprite;  // a prop swung round the attacker
    std::string fx;            // optional visual theme: water, jade, bone, snow
    std::string element;       // water makes the target wet; lightning cannot be used while wet, and may stun
    int stun = 0;              // lightning: the player is held this many ticks instead of the usual flinch
    std::string power;         // a mirror uses this only against a player who has the power
    std::string style;         // light or heavy: a mirror favours the kind of blow the player favours
    bool dodgeable() const { return shape == Projectile || active <= 15; }
    int strike() const { return hits * active + (hits - 1) * gap; }        // from the first dangerous tick to the last
    int total() const { return windup + strike() + recovery; }
    int hitAt(int t) const {   // which strike lands on this tick, or -1
        int k = t - windup - 1;
        return k < 0 || k >= strike() || k % (active + gap) >= active ? -1 : k / (active + gap);
    }
};

// An optional way to make a boss easier, found in side content (task 7 of docs/work_plan.md). While its conditions hold
// when the boss appears, it lacks some attacks, its blows land softer, or it staggers sooner.
struct Weakness {
    Conditions conditions;
    std::vector<std::string> without;   // attacks it cannot use
    float damage = 1, stagger = 1;      // multipliers on the damage of its blows and on its stagger meter
    std::string message;                // shown when the fight starts
};

// Someone the player has earned, who fights at their side in one boss fight: draws some attacks, deals modest damage.
struct AllyDef {
    std::string id, name, sprite, joins, down;   // joins, down: messages when they arrive and when they fall back
    std::vector<std::string> bosses;
    Conditions conditions;
    float hp = 100, damage = 6, speed = 1.1f; int every = 90;   // a blow of `damage` every `every` ticks while in reach
};

struct EnemyDef {
    std::string id, name, sprite, role = "minion";  // minion, elite, boss
    std::vector<Weakness> weaknesses;
    std::array<int, 3> tint{255, 255, 255};   // drawn in this colour: one sprite can stand for another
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
    int teleport = 0;          // blinks away from a player who comes close, at most this often (ticks); not while wet
    bool flies = false;        // crosses the cloud sea and never falls
    bool mirror = false;       // fights like the player: their blows, their distance, the side they dodge to, their weapon's weight
    bool minion() const { return role == "minion"; }
    bool boss() const { return role == "boss"; }
};

struct ItemDef {
    std::string id, name, text, icon, kind;  // weapon, armor, charm, consumable, key, blessing (works while carried)
    int price = 0;
    float multiplier = 1, defense = 0, health = 0, stamina = 0, spirit = 0, damageBonus = 0, staminaRegen = 0, essenceBonus = 0;
    float heal = 0;
    float currentResist = 0, killSpirit = 0, dodgeSaving = 0;   // shares of 1, except killSpirit
    float killStamina = 0;                                       // stamina back for each enemy defeated
    bool upgradeOre = false;   // pays for one upgrade
    std::string faction;       // blessing: stops working while the flag <faction>.blessings_suspended is set
    bool regalia = false;      // one of the Regalia of the Four Seas: remembers how it was gained (sea.treasury.<id>)
    float lightningGuard = 0, lightningResist = 0;   // 1: lightning never stuns the wearer; share of lightning damage ignored
    float wave = 0;            // heavy attacks send a wave this many pixels long that makes enemies wet
    float airTicks = 0, fallSaving = 0;              // ticks the wearer may stand on air; share of the cost of a fall saved
    std::string trait;         // a staff's one trait: reach, quick, heavy, sweep or soak (Content::TRAITS)
    int maxCount = 99;
    bool equippable() const { return kind == "weapon" || kind == "armor" || kind == "charm"; }
};

struct QuestStage { std::string id, text; std::vector<std::string> next; bool end = false; };
struct QuestHook { std::string event, id; Conditions conditions; Effects effects; };
struct QuestDef {
    std::string id, name;
    bool main = false;                // listed first in the menu
    int act = 0;                      // the part of the story it belongs to: the latest act's quests come first
    std::vector<QuestStage> stages;   // the first stage is where the quest starts
    std::vector<QuestHook> hooks;
    const QuestStage* stage(const std::string& s) const;
    bool leadsTo(const std::string& from, const std::string& to) const;   // directly or through other stages
};

struct Choice { std::string text, next, locked; Conditions conditions; Effects effects; Conditions shown; };   // shown: when false the choice is hidden, even a locked one
struct DialogueNode { std::string id, speaker, text, next; Effects effects; std::vector<Choice> choices; Conditions conditions; };   // conditions: when false the node is passed over, on to next
struct DialogueStart { Conditions conditions; std::string node; };
struct DialogueDef { std::string id; std::vector<DialogueStart> starts; std::map<std::string, DialogueNode> nodes; };

struct ShopEntry { std::string item; Conditions conditions; int price = 0; };   // price 0: the item's own
struct ShopDef {   // faction may be empty: fixed prices
    std::string id, name, faction; int maxUpgrade = 5; std::vector<ShopEntry> stock; float discount = 0; Conditions discountIf;
    std::string ore;   // the material this forge takes for upgrades past +3 (a master forge's act material)
    bool master = false;   // a master forge: can also move upgrades from one item to another
};

struct Place { std::string id, name, map, entry, icon, power; Vec2 pos; float revealRadius = 60; };   // reveal_radius: passing this close puts the place on the map; power: only someone who has it can find or enter it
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

struct PowerDef {
    std::string id, name, text, attack, icon; std::vector<std::string> keys;   // keys: the actions pressed together to use it, as the menu shows them
    std::string stronger, strongerAttack;   // a flag that makes the power stronger, and the attack it then uses (task 8)
};   // keys: the actions pressed together to use it, as the menu shows them

// What a difficulty changes. Warning times and attack shapes are the same on all of them, so what the player learns stays true.
struct DifficultyDef {
    std::string id = "normal", name, text;
    float damageTaken = 1, enemyRest = 1;   // factors
    int attackers = 2;                      // ordinary enemies that may attack at the same time
};

struct Content {
    static const std::vector<std::string>& TRAITS();
    std::string root;
    std::map<std::string, AttackDef> attacks;
    std::vector<AllyDef> allies;
    std::map<std::string, std::map<std::string, AttackDef>> traitAttacks;   // trait -> the player's light and heavy attacks with it
    std::map<std::string, int> topPrice;     // kind -> the most a shop asks for one item of that kind
    const AttackDef& playerAttack(const std::string& id, const std::string& trait) const;
    int upgradeBase(const ItemDef& d) const { return d.price > 0 ? d.price : topPrice.count(d.kind) ? topPrice.at(d.kind) : 0; }
    std::map<std::string, EnemyDef> enemies;
    std::map<std::string, ItemDef> items;
    std::map<std::string, QuestDef> quests;
    std::map<std::string, DialogueDef> dialogue;
    std::map<std::string, ShopDef> shops;
    std::map<std::string, PowerDef> powers;
    std::map<std::string, std::string> factions;  // id -> name key
    std::map<std::string, std::string> strings;
    std::map<std::string, std::map<std::string, std::string>> locales;  // lang -> (key -> localized text)
    std::vector<DifficultyDef> difficulties;      // from easy to hard
    ScrollMapDef scroll;
    std::vector<std::string> errors;              // problems met while loading

    static Content load(const std::string& root);  // root holds data/ and maps/
    const std::string& text(const std::string& key, const std::string& lang = "") const;
    std::vector<int> allCodepoints() const;        // sorted unique Unicode codepoints used across all loaded text tables
};

// The content checker. An empty list means everything is consistent.
std::vector<std::string> checkContent(const Content& c);

}  // namespace sm
