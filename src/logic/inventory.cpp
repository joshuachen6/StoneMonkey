// Stats, levels, items, equipment and the shop.
#include "game.h"

namespace sm {

int* Character::stat(const std::string& id) {
    if (id == "vitality") return &vitality;
    if (id == "endurance") return &endurance;
    if (id == "strength") return &strength;
    return &spirit;
}

const ItemStack* Character::find(const std::string& id) const {
    for (auto& s : items) if (s.id == id) return &s;
    return nullptr;
}

float Game::charms(float ItemDef::*field) const {
    float sum = 0;
    auto add = [&](const std::string& id) {
        if (id.empty()) return;
        if (auto it = content_->items.find(id); it != content_->items.end()) sum += it->second.*field;
    };
    for (auto& c : character_.charm) add(c);
    add(character_.weapon);
    for (auto& s : character_.items)   // blessings work while carried, until their giver takes them back
        if (auto it = content_->items.find(s.id); it != content_->items.end() && it->second.kind == "blessing" && !world_.flag(it->second.faction + ".blessings_suspended")) sum += it->second.*field;
    if (field != &ItemDef::defense) add(character_.armor);   // armor defense is already counted with upgrades in defense()
    return sum;
}

bool Game::wearing(const std::string& id) const {
    return !id.empty() && (character_.weapon == id || character_.armor == id || character_.charm[0] == id || character_.charm[1] == id);
}

// Prisoners are searched. Regalia goes to the evidence vault (sky.vault.<id>), except from a dragon envoy wearing the cap
// given in trust; stolen pieces are taken whatever is worn. back: the vault gives everything back.
void Game::confiscate(bool back) {
    bool envoy = wearing("phoenix_cap") && world_.flag("sea.treasury.phoenix_cap") == 1;
    for (auto& [id, def] : content_->items) {
        if (!def.regalia) continue;
        std::string kept = "sky.vault." + id;
        if (back) {   // the flag holds the upgrade level plus one
            if (int level = world_.flag(kept)) { world_.flags[kept] = 0; give(id, 1); for (auto& s : character_.items) if (s.id == id) s.upgrade = level - 1; }
            continue;
        }
        auto* stack = character_.find(id);
        if (!stack || (envoy && world_.flag("sea.treasury." + id) != 3)) continue;
        world_.flags[kept] = stack->upgrade + 1;
        give(id, -stack->count);
        emit("confiscated", id, player_.pos);
    }
}

// A patron owed tribute takes its share of every pearl the player gains (patron.tithe, in percent).
int Game::tithe(int pearls) {
    int share = pearls * std::clamp(world_.flag("patron.tithe"), 0, 100) / 100;
    if (share > 0) emit("tithe", "", player_.pos, (float)share);
    return pearls - share;
}

float Game::maxHealth() const { return 100 + 15.0f * character_.vitality + charms(&ItemDef::health); }
float Game::maxStamina() const { return 100 + 5.f * character_.endurance + charms(&ItemDef::stamina); }
float Game::maxSpirit() const { return 50 + 5.f * character_.spirit + charms(&ItemDef::spirit); }

float Game::defense() const {
    float d = charms(&ItemDef::defense);
    auto it = content_->items.find(character_.armor);
    auto* s = character_.find(character_.armor);
    return it == content_->items.end() || !s ? d : d + it->second.defense + UPGRADE_DEFENSE * s->upgrade;
}

bool Game::stronger(const std::string& power) const {
    auto it = content_->powers.find(power);
    return world_.powers.count(power) && it != content_->powers.end() && !it->second.stronger.empty() && world_.flag(it->second.stronger) > 0;
}

float Game::weaponMultiplier() const {
    auto it = content_->items.find(character_.weapon);
    auto* s = character_.find(character_.weapon);
    return it == content_->items.end() || !s ? 1 : it->second.multiplier + UPGRADE_MULTIPLIER * s->upgrade;
}

void Game::clampVitals() {
    player_.hp = std::min(player_.hp, maxHealth());
    player_.stamina = std::min(player_.stamina, maxStamina());
    player_.spiritPoints = std::min(player_.spiritPoints, maxSpirit());
}

void Game::give(const std::string& id, int count) {
    auto def = content_->items.find(id);
    if (def == content_->items.end() || count == 0) return;
    auto& v = character_.items;
    auto it = std::find_if(v.begin(), v.end(), [&](auto& s) { return s.id == id; });
    if (count > 0) {
        if (it == v.end()) v.push_back({id, std::min(count, def->second.maxCount), 0});
        else it->count = std::min(def->second.maxCount, it->count + count);
        emit("item_gained", id, player_.pos, (float)count);
    } else if (it != v.end() && (it->count += count) <= 0) {
        v.erase(it);
        unequip(id);
    }
    dirty_ = true;
}

void Game::gainEssence(int amount) {
    if (amount <= 0) return;
    character_.essence += (int)std::lround(amount * (1 + charms(&ItemDef::essenceBonus)));
    emit("essence_gained", "", player_.pos, (float)amount);
    while (character_.level < MAX_LEVEL && character_.essence >= essenceForNext()) {
        character_.essence -= essenceForNext();
        character_.level++; character_.points++;
        emit("level_up", "", player_.pos, (float)character_.level);
    }
    if (character_.level >= MAX_LEVEL) character_.essence = 0;
}

bool Game::spendPoint(const std::string& stat) {
    static const std::set<std::string> ids{"vitality", "endurance", "strength", "spirit"};
    if (character_.points < 1 || !ids.count(stat)) return false;
    float hp = maxHealth(), sp = maxSpirit();
    character_.points--;
    ++*character_.stat(stat);
    player_.hp += maxHealth() - hp; player_.spiritPoints += maxSpirit() - sp;
    dirty_ = true;
    return true;
}

bool Game::equip(const std::string& id, int slot) {
    auto it = content_->items.find(id);
    if (it == content_->items.end() || !character_.count(id) || !it->second.equippable()) return false;
    if (it->second.kind == "weapon") character_.weapon = id;
    else if (it->second.kind == "armor") character_.armor = id;
    else {
        if (character_.charm[0] == id || character_.charm[1] == id) return true;
        if (slot == 0 && !character_.charm[0].empty() && character_.charm[1].empty()) slot = 1;
        character_.charm[slot == 1] = id;
    }
    clampVitals();
    emit("equipped", id);
    return true;
}

void Game::pinQuest(const std::string& quest) {
    for (auto it = world_.flags.begin(); it != world_.flags.end();) it = it->first.rfind("pin.", 0) == 0 ? world_.flags.erase(it) : std::next(it);
    if (content_->quests.count(quest)) world_.flags["pin." + quest] = 1;
}

std::string Game::pinnedQuest() const {
    for (auto& [k, v] : world_.flags) if (v && k.rfind("pin.", 0) == 0) return k.substr(4);
    return "";
}

void Game::unequip(const std::string& id) {
    if (character_.armor == id) character_.armor.clear();
    for (auto& c : character_.charm) if (c == id) c.clear();
    if (character_.weapon == id && !character_.count(id)) character_.weapon.clear();   // the staff in hand is only ever swapped
    clampVitals();
}

bool Game::shopClosed() const { return shop_ && !shop_->faction.empty() && world_.rep(shop_->faction) <= -50; }
int Game::discounted(int price) const {
    if (!shop_) return price;
    int p = shop_->faction.empty() ? price : shopPrice(price, world_.rep(shop_->faction));
    return shop_->discount > 0 && test(shop_->discountIf) ? (int)std::lround(p * (1 - shop_->discount)) : p;
}
int Game::price(const ItemDef& i) const {
    if (shop_) for (auto& e : shop_->stock) if (e.item == i.id && e.price > 0) return discounted(e.price);
    return discounted(i.price);
}
const ItemStack* Game::ore() const {   // only the open forge's own material pays: cold iron at the Palace Forge, and so on
    if (!shop_ || shop_->ore.empty()) return nullptr;
    auto* s = character_.find(shop_->ore);
    return s && s->count > 0 ? s : nullptr;
}

bool Game::upgradeNeedsOre(const std::string& id) const {
    auto* s = character_.find(id);
    return s && s->upgrade >= 3;
}

int Game::upgradePrice(const std::string& id) const {
    auto it = content_->items.find(id);
    auto* s = character_.find(id);
    if (it == content_->items.end() || !s || s->upgrade >= (shop_ ? std::min(shop_->maxUpgrade, MAX_UPGRADE) : MAX_UPGRADE) || (it->second.kind != "weapon" && it->second.kind != "armor")) return 0;
    return discounted(upgradeCost(it->second, s->upgrade + 1));
}

// max(25, base price x 0.3 x level), to the nearest 5 pearls. An item with no price (a reward, a regalia piece) counts as
// the dearest item of its kind sold anywhere. Levels 4 and 5 also take the forge's material.
int Game::upgradeCost(const ItemDef& d, int level) const {
    long p = std::lround(content_->upgradeBase(d) * .3 * level / 5) * 5;
    return (int)std::max(25L, p);
}

std::string Game::weaponTrait() const {
    auto it = content_->items.find(character_.weapon);
    return it == content_->items.end() || !character_.find(character_.weapon) ? "" : it->second.trait;
}

int Game::transferPrice(const std::string& from, const std::string& to) const {
    if (!shop_ || !shop_->master || from == to) return 0;
    auto a = content_->items.find(from), b = content_->items.find(to);
    auto *sa = character_.find(from), *sb = character_.find(to);
    if (a == content_->items.end() || b == content_->items.end() || !sa || !sb || a->second.kind != b->second.kind) return 0;
    if ((a->second.kind != "weapon" && a->second.kind != "armor") || sa->upgrade < 1 || sb->upgrade + sa->upgrade > MAX_UPGRADE) return 0;
    int total = 0;   // a quarter of what the levels would cost on the target
    for (int l = sb->upgrade + 1; l <= sb->upgrade + sa->upgrade; l++) total += upgradeCost(b->second, l);
    return discounted((int)std::max(5L, std::lround(total * .25 / 5) * 5));
}

bool Game::transfer(const std::string& from, const std::string& to) {
    int cost = transferPrice(from, to);
    if (mode() != Mode::Shop || cost == 0 || character_.pearls < cost) return false;
    character_.pearls -= cost;
    int n = 0;
    for (auto& s : character_.items) if (s.id == from) { n = s.upgrade; s.upgrade = 0; }
    for (auto& s : character_.items) if (s.id == to) s.upgrade += n;
    emit("upgraded", to);
    return true;
}

bool Game::buy(const std::string& id) {
    if (mode() != Mode::Shop || !shop_ || shopClosed()) return false;
    for (auto& e : shop_->stock) {
        if (e.item != id || !test(e.conditions)) continue;
        auto& def = content_->items.at(id);
        int cost = price(def);
        if (character_.pearls < cost || character_.count(id) >= (def.equippable() ? 1 : def.maxCount)) return false;
        character_.pearls -= cost;
        give(id, 1);
        emit("bought", id, player_.pos, (float)cost);   // the price, for the playtest log
        return true;
    }
    return false;
}

bool Game::upgrade(const std::string& id) {
    int cost = upgradePrice(id);
    bool oreOnly = upgradeNeedsOre(id);
    auto* metal = ore();
    if (mode() != Mode::Shop || cost == 0 || character_.pearls < cost) return false;
    if (oreOnly) {   // past +3: the forge's material as well as pearls
        if (!metal) return false;
        give(std::string(metal->id), -1);
    }
    character_.pearls -= cost;
    for (auto& s : character_.items) if (s.id == id) s.upgrade++;
    emit("upgraded", id, player_.pos, (float)cost);
    return true;
}

}  // namespace sm
