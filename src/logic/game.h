// The whole game state and its rules. Presentation reads this and sends Input and commands; it never writes state.
#pragma once
#include <functional>
#include <map>
#include <set>
#include <string>
#include <vector>
#include "content.h"
#include "map.h"
#include "types.h"

namespace sm {

// ---------------------------------------------------------------- persistent state

struct ItemStack { std::string id; int count = 1, upgrade = 0; };

struct Character {              // what the player keeps between maps
    int level = 1, essence = 0, points = 0, pearls = 0;
    int vitality = 0, endurance = 0, strength = 0, spirit = 0;
    std::vector<ItemStack> items;
    std::string weapon, armor, charm[2];
    int* stat(const std::string& id);
    int statValue(const std::string& id) const { return *const_cast<Character*>(this)->stat(id); }
    const ItemStack* find(const std::string& id) const;
    int count(const std::string& id) const { auto* s = find(id); return s ? s->count : 0; }
};

struct World {
    std::map<std::string, int> flags, reputation;
    std::map<std::string, std::string> stages;   // quest -> stage; missing means not started
    std::set<std::string> powers;
    std::set<std::string> changed;               // map/object ids altered for good
    std::set<std::string> defeated;              // enemies that stay down until the next rest
    std::set<std::string> paid;                  // placed enemies (map/spawn id) whose first defeat paid pearls: never cleared
    std::map<std::string, std::string> moved;    // map/npc -> point object
    int flag(const std::string& id) const { auto i = flags.find(id); return i == flags.end() ? 0 : i->second; }
    int rep(const std::string& id) const { auto i = reputation.find(id); return i == reputation.end() ? 0 : i->second; }
    std::string stage(const std::string& q) const { auto i = stages.find(q); return i == stages.end() ? "" : i->second; }
};

// ---------------------------------------------------------------- entities

struct Player {
    enum State { Free, Attack, Dodge, Eat, Hurt, Vault, Dead } state = Free;
    enum Action { None, Light, Heavy, DodgeAction, EatAction, PowerAction };
    Vec2 pos, facing{0, 1}, vel, push;
    float hp = 100, stamina = 100, spiritPoints = 50;
    int t = 0;                       // ticks spent in the current state
    int sinceStamina = 999, mercy = 0;
    const AttackDef* attack = nullptr;
    uint32_t swing = 0;
    Action buffered = None; int bufferTicks = 0; Vec2 bufferAim;
    Vec2 from, to;                   // vault path, dodge direction in `to`
    bool moving = false, sprinting = false;
    bool winded = false;             // ran out of breath: walks until some stamina is back
    bool cloudDash = false, bufferSprint = false;   // a dodge on a cloud, for those who know the cloud
    int cloudTicks = 22;             // how long this cloud dash lasts: longer once the cloud is stronger
    int disarmed = 0;                // ticks left with bare hands
    int stun = 0;                    // how long the current flinch lasts, when longer than usual
    int air = 0;                     // ticks spent over the cloud sea
    Vec2 safe;                       // last firm ground, where a fall ends
    bool invincible() const;
};

struct Enemy {
    enum State { Idle, Patrol, Chase, Circle, Attack, Staggered, Return, Dead } state = Idle;
    Handle handle;
    const EnemyDef* def = nullptr;
    std::string spawnId, group;
    bool once = false;
    Vec2 pos, home, facing{0, 1}, push, goal, aimPoint;
    float hp = 1, stagger = 0;
    int wet = 0;                                            // ticks left: no lightning, no blinking
    int t = 0, rest = 30, phase = 1, turn = 1, token = 0;   // token > 0: may attack, counts down
    const AttackDef* attack = nullptr;
    std::string last[2];
    std::map<std::string, int> ready;                       // attack -> tick when it may be used again
    uint32_t hitBySwing = 0;
    int hitsDone = 0;                                       // strikes of this swing that already reached the player
    bool followUp = false;                                  // this swing is the second of a combo, and starts none itself
    uint64_t phaseSince = 0;                                // the map tick its latest phase began
    bool moving = false;
    int flash = 0, pathTimer = 0;
    std::vector<Vec2> path;
    float weakDamage = 1, weakStagger = 1;                  // from the boss's weaknesses that held when it appeared
    std::set<std::string> weakWithout;
    std::string weakMessage;
    bool atAlly = false;                                    // this swing is aimed at the player's ally
    int allyHits = 0;
    bool hidden() const { return def->hides > 0 && (state == Idle || state == Patrol); }
    bool awake() const { return state == Chase || state == Circle || state == Attack || state == Staggered; }
};

struct Ally {   // at most one, for the length of one boss fight
    const AllyDef* def = nullptr;
    Vec2 pos, facing{0, 1};
    float hp = 0;
    int cooldown = 0, flash = 0, t = 0;
    bool moving = false;
};

struct Projectile { Handle handle; Vec2 pos, vel, from; const AttackDef* attack = nullptr; int life = 0; float scale = 1; };
struct Pickup { Handle handle; Vec2 pos; std::string item; int count = 0, t = 0; };   // item "" = pearls

struct Event { std::string type, id; Vec2 pos; float value = 0; };

// ---------------------------------------------------------------- input

struct Input {
    Vec2 move, aim;             // aim: direction for attacks, zero means "where I am facing"
    bool sprint = false, light = false, heavy = false, dodge = false, eat = false, power = false, interact = false;
    bool menu = false, pause = false;
    void clearPresses() { light = heavy = dodge = eat = power = interact = menu = pause = false; }
};

enum class Mode { Title, Exploring, Scroll, Dialogue, Menu, Shop, Pause };

class SaveStore;

class Game {
public:
    static constexpr int INPUT_BUFFER = 9, STAMINA_DELAY = 36, DODGE_INVINCIBLE = 15, DODGE_RECOVERY = 9;
    static constexpr int EAT_WINDUP = 36, EAT_RECOVERY = 9, HURT_TICKS = 16, STAGGER_TICKS = 60, MAX_FIGHTERS = 12;
    static constexpr int MAX_LEVEL = 30, MAX_UPGRADE = 5;
    static constexpr float UPGRADE_MULTIPLIER = .12f, UPGRADE_DEFENSE = 4;   // what one upgrade level adds to a staff or an armor
    static constexpr int WET_TICKS = 180, CLOUD_TICKS = 22, CLOUD_COST = 12;
    static constexpr int AIR_GRACE = 8, CLOUD_SHIMMER = 45;   // ticks anyone may stand on air; a cloud shimmers this long before it moves
    static constexpr float BARE_HANDS = .6f;   // the weapon multiplier while disarmed
    bool stronger(const std::string& power) const;   // the power is known and its stronger form learned

    explicit Game(const Content& c, SaveStore* saves = nullptr, uint64_t seed = 1);

    void update(const Input& in);                       // one tick
    std::vector<Event> takeEvents();                    // for presentation: sounds, sparks, messages

    // ---- commands from menus
    void newGame();
    void quitToTitle();
    void closeTop();                                    // leave the current menu, shop, pause or dialogue
    void choose(int index);                             // dialogue: pick a visible choice, or go on if there are none
    bool buy(const std::string& item);
    bool upgrade(const std::string& item);
    bool transfer(const std::string& from, const std::string& to);   // at a master forge: move from's upgrades onto to
    bool equip(const std::string& item, int charmSlot = 0);
    void unequip(const std::string& item);
    void pinQuest(const std::string& quest);   // the quest the screen keeps in view; an empty id unpins. Kept in the save as a flag.
    std::string pinnedQuest() const;
    bool spendPoint(const std::string& stat);
    bool saveTo(const std::string& slot);
    bool loadFrom(const std::string& slot, std::string& error);

    // ---- reading state
    Mode mode() const { return modes_.back(); }
    bool has(Mode m) const { return std::find(modes_.begin(), modes_.end(), m) != modes_.end(); }
    const Content& content() const { return *content_; }
    const MapData& map() const { return map_; }
    const Player& player() const { return player_; }
    const Character& character() const { return character_; }
    const World& world() const { return world_; }
    const Pool<Enemy, 64>& enemies() const { return enemies_; }
    const Pool<Projectile, 64>& projectiles() const { return projectiles_; }
    const Pool<Pickup, 64>& pickups() const { return pickups_; }
    const Ally* ally() const { return ally_.def ? &ally_ : nullptr; }
    uint64_t tick() const { return tick_; }
    uint64_t playTicks() const { return playTicks_; }
    float maxHealth() const;
    float maxStamina() const;
    float maxSpirit() const;
    float defense() const;
    float weaponMultiplier() const;
    float charms(float ItemDef::*field) const;
    int essenceForNext() const { return essenceForLevel(character_.level); }
    bool inCombat() const;
    bool inIncense() const;
    const Enemy* boss() const;
    bool objectActive(size_t i) const { return active_[i]; }
    Vec2 objectPosition(size_t i) const { return positions_[i]; }     // feet
    bool objectChanged(size_t i) const { return world_.changed.count(map_.id + "/" + map_.objects[i].id) > 0; }
    int interactTarget() const { return target_; }                    // object index or -1
    bool layerShown(const TileLayer& l) const { return test(l.conditions); }
    Cell cell(int x, int y) const;
    bool test(const Conditions& c) const;
    const DialogueNode* dialogueNode() const { return node_; }
    struct VisibleChoice { const Choice* choice; bool enabled; };
    std::vector<VisibleChoice> choices() const;
    const ShopDef* shop() const { return shop_; }
    int price(const ItemDef& i) const;
    const ItemStack* ore() const;                                     // the open forge's material, if the player has it
    bool upgradeNeedsOre(const std::string& item) const;              // levels 4 and 5 cannot be bought with pearls
    int upgradePrice(const std::string& item) const;                  // 0 when it cannot be upgraded
    int upgradeCost(const ItemDef& item, int level) const;             // pearls for reaching that upgrade level, before discounts
    int transferPrice(const std::string& from, const std::string& to) const;   // 0 when the move is not allowed here
    std::string weaponTrait() const;
    bool shopClosed() const;
    Vec2 marker() const { return marker_; }
    const Place* nearPlace() const;
    bool placeKnown(const Place& p) const { return world_.flag("place." + p.id) != 0; }
    Vec2 flow(size_t object) const;                                   // what a current does right now; zero when it is still
    Vec2 currentAt(Vec2 p) const;
    bool sweptAway(Vec2 p, float speed) const;
    Rect cloudRect(size_t object) const { return cloudAt(object, mapTicks_); }   // where a drifting cloud is now
    bool cloudAboutToMove(size_t object) const;                                  // in the last moments of its pause
    bool onCloud(Vec2 p) const;
    bool supported(Vec2 p) const;                                     // firm ground or a cloud under these feet
    bool wearing(const std::string& item) const;
    bool lavaFlowing(size_t object) const { return object < lavaHot_.size() && lavaHot_[object]; }
    float lavaWarning(size_t object) const;                           // 0 while it is cool and far off, rising to 1 just before it flows
    double lavaClock(size_t object) const;                            // ticks into its cycle; below 0 before its first flow, very low while its boss is not in phase 2
    float mirrorPower() const;                                        // how hard a mirror hits: the weight of the player's own weapon
    float mirrorDistance(const EnemyDef& d) const;                    // where a mirror stands: where the player likes to stand
    int warrant() const { return world_.flag("sky.warrant"); }
    bool canSave() const;
    SaveStore* saves() const { return saves_; }
    uint64_t hash() const;                                            // fingerprint of the fight, for replay tests

    static float damage(float base, float weapon, int strength, float defense);
    static int essenceForLevel(int level) { return (int)std::lround(100 * std::pow(level, 1.5)); }
    static int shopPrice(int base, int reputation) { return (int)std::lround(base * (1 - reputation / 400.0)); }

    json toSave() const;
    bool fromSave(const json& j, std::string& error);

    // ---- used by quests, debug tools and tests
    bool enterMap(const std::string& id, const std::string& entry);
    void apply(const Effects& e);
    void talk(const std::string& dialogue);
    Enemy* spawn(const std::string& def, Vec2 pos, const std::string& id = "", const std::string& group = "");
    void setContent(const Content& c) { content_ = &c; }
    void setDifficulty(const std::string& id) { difficulty_ = id; }   // may change at any time; not part of a save
    const DifficultyDef& difficulty() const;
    struct Debug;                                                     // src/debug may change state directly
    friend struct Debug;

private:
    // game.cpp
    void push(Mode m) { modes_.push_back(m); }
    void emit(const std::string& type, const std::string& id = "", Vec2 pos = {}, float value = 0);
    void updateWorld(const Input& in);
    void updateScroll(const Input& in);
    void refreshObjects();
    void spawnEnemies(bool all);
    void updateTriggers();
    void interact();
    void rest(const MapObject& o);
    void leaveToScroll();
    void autosave() { wantAutosave_ = true; }
    void placePlayer(Vec2 p);
    Vec2 nearestOpen(Vec2 p, bool gaps = true) const;
    void clearEntities();
    // combat.cpp
    void playerCommands(const Input& in);
    void startAction(Player::Action a, Vec2 aim);
    void playerTimers();
    void playerMovement(const Input& in);
    void hitDetection();
    void projectileStep();
    void pickupStep();
    void hitEnemy(Enemy& e, const AttackDef& a, Vec2 from);
    void hitPlayer(const AttackDef& a, Vec2 from);
    void currentStep();
    void killEnemy(Enemy& e, bool drops = true);
    void deathsAndDrops();
    bool move(Vec2& pos, Vec2 delta, float halfWidth, bool gaps = true) const;   // false if a wall stopped it; gaps: the cloud sea counts as a wall
    bool bodyBlocked(Vec2 p, float halfWidth, bool gaps = true) const;
    Rect cloudAt(size_t object, uint64_t t) const;
    void cloudStep();
    void footing();
    void fall();
    void wave();
    void confiscate(bool back);
    void lavaStep();
    void record(Player::Action a, Vec2 aim);                                    // the habits a mirror copies
    bool inShape(const AttackDef& a, Vec2 origin, Vec2 facing, Vec2 aim, Vec2 target, float radius) const;
    void enemyFire(Enemy& e);
    // ai.cpp
    void enemyDecisions();
    void enemyTimers();
    void enemyMovement();
    bool lineClear(Vec2 a, Vec2 b, float halfWidth, bool walking, bool flies = false) const;
    std::vector<Vec2> findPath(Vec2 a, Vec2 b, bool flies = false) const;
    Vec2 steer(Enemy& e, Vec2 goal);
    const AttackDef* pickAttack(Enemy& e);
    bool takeToken(Enemy& e);
    void wake(Enemy& e);
    void allyJoin(Enemy& boss);
    void allyStep();
    Vec2 foePos(const Enemy& e) const;   // whom this enemy is fighting: the player, or the ally it turned on
    // quests.cpp
    void processEvents();
    void setStage(const std::string& quest, const std::string& stage);
    void enterNode(const std::string& id);
    // inventory.cpp
    void give(const std::string& item, int count);
    void gainEssence(int amount);
    int tithe(int pearls);
    int discounted(int price) const;
    void clampVitals();

    const Content* content_;
    std::string difficulty_ = "normal";
    SaveStore* saves_;
    std::vector<Mode> modes_{Mode::Title};
    uint64_t tick_ = 0, playTicks_ = 0, mapTicks_ = 0;
    int signals_ = 0;                // how deep signals are nested inside one another
    Rng rng_;
    MapData map_;
    std::vector<uint8_t> active_, blockedCells_, hotCells_, lavaHot_;
    std::vector<Vec2> positions_;
    std::vector<uint8_t> spawned_;
    bool flooded_ = false, dirty_ = false, wantAutosave_ = false;
    Player player_;
    Character character_;
    World world_;
    Pool<Enemy, 64> enemies_;
    Pool<Projectile, 64> projectiles_;
    Pool<Pickup, 64> pickups_;
    Ally ally_;
    std::vector<Event> events_, outbox_;
    std::set<std::string> fights_, inside_;                           // running fights, trigger areas the player is in
    std::string respawnMap_ = "flower_fruit_mountain"; Vec2 respawnPos_;
    int target_ = -1, searches_ = 0;
    const DialogueDef* dialogue_ = nullptr;
    const DialogueNode* node_ = nullptr;
    const ShopDef* shop_ = nullptr;
    std::string pendingShop_;
    std::pair<std::string, std::string> pendingTravel_;               // map and entry, once the dialogue is over
    float tide_ = 1;                                                  // -1 while a boss has reversed his current
    Vec2 marker_{120, 180};
    int travelTicks_ = 0, sinceEncounter_ = 0;
    std::vector<int> weights_;                                        // pickAttack scratch
};

// ---------------------------------------------------------------- saves

class SaveStore {
public:
    explicit SaveStore(std::string dir) : dir_(std::move(dir)) {}
    static constexpr int VERSION = 4;
    using Migration = std::function<void(json&)>;
    static std::map<int, Migration>& migrations();                    // n -> converts version n to n + 1
    static bool upgradeSave(json& j, int target, std::string& error);
    bool write(const std::string& slot, const json& j) const;
    bool read(const std::string& slot, json& out, std::string& error) const;
    bool exists(const std::string& slot) const;
    static const std::vector<std::string>& slots();                   // autosave, slot1, slot2, slot3
    const std::string& dir() const { return dir_; }
private:
    std::string dir_;
};

}  // namespace sm
