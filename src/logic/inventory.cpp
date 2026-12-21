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
    if (field != &ItemDef::defense) add(character_.armor);   // armor defense is already counted with upgrades in defense()
    return sum;
}

float Game::maxHealth() const { return 100 + 10.f * character_.vitality + charms(&ItemDef::health); }
float Game::maxStamina() const { return 100 + 5.f * character_.endurance + charms(&ItemDef::stamina); }
float Game::maxSpirit() const { return 50 + 5.f * character_.spirit + charms(&ItemDef::spirit); }

float Game::defense() const {
    float d = charms(&ItemDef::defense);
    auto it = content_->items.find(character_.armor);
    auto* s = character_.find(character_.armor);
    return it == content_->items.end() || !s ? d : d + it->second.defense + 3.f * s->upgrade;
}

float Game::weaponMultiplier() const {
    auto it = content_->items.find(character_.weapon);
    auto* s = character_.find(character_.weapon);
    return it == content_->items.end() || !s ? 1 : it->second.multiplier + .08f * s->upgrade;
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
const ItemStack* Game::ore() const {
    for (auto& s : character_.items) if (content_->items.at(s.id).upgradeOre) return &s;
    return nullptr;
}

bool Game::upgradeNeedsOre(const std::string& id) const {
    auto* s = character_.find(id);
    return s && s->upgrade >= 3;
}

int Game::upgradePrice(const std::string& id) const {
    auto it = content_->items.find(id);
    auto* s = character_.find(id);
    if (it == content_->items.end() || !s || s->upgrade >= (shop_ ? std::min(shop_->maxUpgrade, MAX_UPGRADE) : MAX_UPGRADE) || (it->second.kind != "weapon" && it->second.kind != "armor")) return 0;
    return discounted(25 * (s->upgrade + 1));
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
        emit("bought", id);
        return true;
    }
    return false;
}

bool Game::upgrade(const std::string& id) {
    int cost = upgradePrice(id);
    auto* metal = ore();
    if (mode() != Mode::Shop || cost == 0 || (upgradeNeedsOre(id) && !metal) || (!metal && character_.pearls < cost)) return false;
    if (metal) give(std::string(metal->id), -1); else character_.pearls -= cost;
    for (auto& s : character_.items) if (s.id == id) s.upgrade++;
    emit("upgraded", id);
    return true;
}

}  // namespace sm
