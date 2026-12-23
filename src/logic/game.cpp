// Main update, modes, maps, triggers and the scroll map.
#include "game.h"
#include <cstring>

namespace sm {

Game::Game(const Content& c, SaveStore* saves, uint64_t seed) : content_(&c), saves_(saves) { rng_.state = seed; }

void Game::emit(const std::string& type, const std::string& id, Vec2 pos, float value) { events_.push_back({type, id, pos, value}); }

std::vector<Event> Game::takeEvents() { std::vector<Event> e; e.swap(outbox_); return e; }

void Game::update(const Input& in) {
    tick_++;
    switch (mode()) {
        case Mode::Exploring:
            playTicks_++;
            if (in.pause) { push(Mode::Pause); break; }
            if (in.menu && player_.state != Player::Dead) { push(Mode::Menu); break; }
            updateWorld(in);
            break;
        case Mode::Scroll:
            playTicks_++;
            if (in.pause) { push(Mode::Pause); break; }
            if (in.menu) { push(Mode::Menu); break; }
            updateScroll(in);
            break;
        default: break;   // the world stands still
    }
    processEvents();
    if (dirty_) refreshObjects();
    if (!pendingTravel_.first.empty() && mode() == Mode::Exploring && player_.state != Player::Dead) {
        auto [map, entry] = pendingTravel_;
        pendingTravel_ = {};
        if (map == "scroll") {   // by cloud, down to the painted map, over the named place
            if (auto* pl = content_->scroll.place(entry)) { marker_ = pl->pos; world_.flags["place." + pl->id] = 1; }
            leaveToScroll(); emit("travelled", map, player_.pos);
        } else if (enterMap(map, entry)) emit("travelled", map, player_.pos);
    }
    if (wantAutosave_ && modes_.size() > 1 && !has(Mode::Dialogue)) { wantAutosave_ = false; if (saves_) { saves_->write("autosave", toSave()); emit("saved"); } }
    if (outbox_.size() > 512) outbox_.clear();   // nobody is listening, for example in tests
}

void Game::updateWorld(const Input& in) {
    playerCommands(in);
    enemyDecisions();
    playerTimers();
    enemyTimers();
    mapTicks_++;
    cloudStep();
    lavaStep();
    playerMovement(in);
    enemyMovement();
    allyStep();
    currentStep();
    footing();
    hitDetection();
    projectileStep();
    pickupStep();
    deathsAndDrops();
    updateTriggers();
}

// ---------------------------------------------------------------- starting and stopping

const DifficultyDef& Game::difficulty() const {
    static const DifficultyDef standard;
    for (auto& d : content_->difficulties) if (d.id == difficulty_) return d;
    return standard;
}

void Game::newGame() {
    character_ = {};
    world_ = {};
    player_ = {};
    fights_.clear();
    playTicks_ = 0;
    for (auto& [id, name] : content_->factions) world_.reputation[id] = 0;
    give("wooden_staff", 1); give("monk_robe", 1); give("peach", 3);
    character_.weapon = "wooden_staff"; character_.armor = "monk_robe";
    if (auto* home = content_->scroll.place("flower_fruit_mountain")) {
        world_.flags["place." + home->id] = 1;
        marker_ = home->pos;
    }
    modes_ = {Mode::Title, Mode::Exploring};
    enterMap("flower_fruit_mountain", "start");
    respawnMap_ = map_.id; respawnPos_ = player_.pos;
    player_.hp = maxHealth(); player_.stamina = maxStamina(); player_.spiritPoints = maxSpirit();
    events_.clear();
    emit("map_entered", map_.id);
    talk("prologue");
}

void Game::quitToTitle() { modes_ = {Mode::Title}; clearEntities(); node_ = nullptr; shop_ = nullptr; wantAutosave_ = false; pendingTravel_ = {}; }

void Game::closeTop() {
    Mode m = mode();
    if (m == Mode::Menu || m == Mode::Shop || m == Mode::Pause) modes_.pop_back();
    if (m == Mode::Shop) shop_ = nullptr;
}

// ---------------------------------------------------------------- maps

void Game::clearEntities() { enemies_.clear(); projectiles_.clear(); pickups_.clear(); ally_ = {}; }

Cell Game::cell(int x, int y) const {
    if (x < 0 || y < 0 || x >= map_.width || y >= map_.height) return Cell::Solid;
    size_t i = (size_t)y * map_.width + x;
    if (!blockedCells_.empty() && blockedCells_[i]) return Cell::Solid;
    if (!hotCells_.empty() && hotCells_[i]) return Cell::Solid;   // lava while it flows
    if (flooded_ && !map_.flood.empty() && map_.flood[i] != Cell::Open) return map_.flood[i];
    return map_.collision[i];
}

Vec2 Game::nearestOpen(Vec2 p, bool gaps) const {
    if (!bodyBlocked(p, 5, gaps)) return p;
    int cx = (int)(p.x / TILE), cy = (int)(p.y / TILE);
    for (int r = 0; r < 24; r++)
        for (int y = cy - r; y <= cy + r; y++)
            for (int x = cx - r; x <= cx + r; x++) {
                if (std::max(std::abs(x - cx), std::abs(y - cy)) != r) continue;
                Vec2 q{x * TILE + 8.f, y * TILE + 11.f};
                if (!bodyBlocked(q, 5, gaps)) return q;
            }
    return p;
}

void Game::placePlayer(Vec2 p) {
    player_.pos = nearestOpen(p);
    player_.state = Player::Free; player_.t = 0; player_.attack = nullptr;
    player_.buffered = Player::None; player_.push = player_.vel = {};
    player_.safe = player_.pos; player_.air = 0; player_.cloudDash = false; player_.disarmed = 0;
}

bool Game::enterMap(const std::string& id, const std::string& entry) {
    MapData m;
    std::string err;
    if (!loadMap(content_->root, id, m, err)) { emit("error", "map " + id + ": " + err); return false; }
    map_ = std::move(m);
    clearEntities();
    fights_.clear(); inside_.clear();
    target_ = -1; tide_ = 1; pendingTravel_ = {}; mapTicks_ = 0;
    active_.assign(map_.objects.size(), 0);
    lavaHot_.assign(map_.objects.size(), 0); hotCells_.clear();
    spawned_.assign(map_.objects.size(), 0);
    positions_.resize(map_.objects.size());
    refreshObjects();
    auto* e = map_.object(entry);
    placePlayer(e ? e->rect.centre() : Vec2{map_.width * TILE / 2.f, map_.height * TILE / 2.f});
    if (e) player_.facing = directionVector(e->dir);
    if (modes_.back() == Mode::Scroll) modes_.back() = Mode::Exploring;
    emit("entry_used", entry, player_.pos);   // which way the player came in, for the playtest log
    emit("map_entered", id);
    autosave();
    return true;
}

// Recomputes what exists on the map after any change to flags, stages or items.
void Game::refreshObjects() {
    dirty_ = false;
    flooded_ = false;
    for (auto& l : map_.layers) if (l.name == "flood") flooded_ = test(l.conditions);
    blockedCells_.assign((size_t)map_.width * map_.height, 0);
    for (size_t i = 0; i < map_.objects.size(); i++) {
        auto& o = map_.objects[i];
        std::string key = map_.id + "/" + o.id;
        bool on = test(o.conditions);
        if ((o.type == "npc" || o.type == "area") && !o.group.empty() && fights_.count(o.group)) on = false;   // he is in the fight instead
        if (!o.standsFor.empty()) if (std::string foe = map_.id + "/" + o.standsFor; world_.changed.count(foe) || world_.defeated.count(foe)) on = false;
        active_[i] = on;
        positions_[i] = {o.rect.x + o.rect.w / 2, o.rect.y + o.rect.h};
        auto mv = world_.moved.find(key);
        if (mv != world_.moved.end()) if (auto* p = map_.object(mv->second)) positions_[i] = p->rect.centre();
        if (on && o.solid)
            for (int y = (int)(o.rect.y / TILE); y < (int)std::ceil((o.rect.y + o.rect.h) / TILE); y++)
                for (int x = (int)(o.rect.x / TILE); x < (int)std::ceil((o.rect.x + o.rect.w) / TILE); x++)
                    if (x >= 0 && y >= 0 && x < map_.width && y < map_.height) blockedCells_[(size_t)y * map_.width + x] = 1;
    }
    spawnEnemies(false);
    if (!map_.objects.empty() && player_.state != Player::Vault && bodyBlocked(player_.pos, 5, false)) player_.pos = nearestOpen(player_.pos, false);
}

void Game::spawnEnemies(bool again) {
    if (again) { enemies_.clear(); projectiles_.clear(); std::fill(spawned_.begin(), spawned_.end(), 0); }
    for (size_t i = 0; i < map_.objects.size(); i++) {
        auto& o = map_.objects[i];
        if (o.type != "enemy") continue;
        std::string key = map_.id + "/" + o.id;
        bool want = active_[i] && !world_.changed.count(key) && !world_.defeated.count(key) && (!o.waits || fights_.count(o.group));
        if (want && !spawned_[i]) {
            if (auto* e = spawn(o.enemy, world_.moved.count(key) ? positions_[i] : o.rect.centre(), o.id, o.group)) { e->once = o.once; spawned_[i] = 1; if (o.waits) wake(*e); }
        } else if (!active_[i] && spawned_[i]) {   // the world changed and this one has left
            enemies_.each([&](Enemy& e) { if (e.spawnId == o.id && e.state != Enemy::Dead) enemies_.remove(e.handle); });
            spawned_[i] = 0;
        }
    }
}

Enemy* Game::spawn(const std::string& def, Vec2 pos, const std::string& id, const std::string& group) {
    auto it = content_->enemies.find(def);
    if (it == content_->enemies.end()) return nullptr;
    Enemy* e = enemies_.add();
    if (!e) return nullptr;
    e->def = &it->second; e->pos = e->home = e->goal = pos; e->hp = e->def->hp;
    e->spawnId = id; e->group = group; e->t = rng_.range(0, 90); e->turn = rng_.chance(.5f) ? 1 : -1;
    for (auto& w : e->def->weaknesses) if (test(w.conditions)) {   // what the player learned or did beforehand
        e->weakDamage *= w.damage; e->weakStagger *= w.stagger;
        e->weakWithout.insert(w.without.begin(), w.without.end());
        if (!w.message.empty()) e->weakMessage = w.message;
    }
    return e;
}

// ---------------------------------------------------------------- things to touch

void Game::updateTriggers() {
    if (player_.state == Player::Dead) { target_ = -1; return; }
    Vec2 p = player_.pos;

    if (map_.kind == "encounter" && (p.x < 14 || p.y < 14 || p.x > map_.width * TILE - 14 || p.y > map_.height * TILE - 10)) { leaveToScroll(); return; }

    std::set<std::string> now;
    for (size_t i = 0; i < map_.objects.size(); i++) {
        auto& o = map_.objects[i];
        if (!active_[i] || !o.rect.contains(p)) continue;
        if (o.type == "exit") {
            if (map_.bossSeals && boss()) continue;   // the Trial of Arms keeps the vault shut until it is settled
            if (o.target == "scroll") {
                if (auto* pl = content_->scroll.place(o.entry)) marker_ = pl->pos;
                leaveToScroll();
            } else enterMap(std::string(o.target), std::string(o.entry));
            return;
        }
        if (o.type != "location" && o.type != "area") continue;
        now.insert(o.id);
        if (inside_.count(o.id)) continue;
        inside_.insert(o.id);
        if (o.type == "location") {
            if (!world_.flag("seen." + o.id)) world_.flags["seen." + o.id] = 1;
            emit("location_entered", o.id, p);
        } else {
            if (o.once && !world_.changed.insert(map_.id + "/" + o.id).second) continue;
            Effects fx = o.effects;
            std::string d = o.dialogue;
            apply(fx);
            if (!d.empty()) talk(d);
        }
    }
    inside_ = now;

    // the closest thing in reach, preferring what the player faces
    target_ = -1;
    if (player_.state != Player::Free) return;
    float best = 1e9f;
    for (size_t i = 0; i < map_.objects.size(); i++) {
        auto& o = map_.objects[i];
        if (!active_[i]) continue;
        bool usable = o.type == "npc" || o.type == "shrine" || o.type == "sign" || o.type == "gap" ||
                      (o.type == "chest" && !objectChanged(i)) || (o.type == "barrier" && !o.dialogue.empty());
        if (!usable) continue;
        Vec2 q = positions_[i];
        if (o.type == "barrier" || o.type == "gap") q = {std::clamp(p.x, o.rect.x, o.rect.x + o.rect.w), std::clamp(p.y, o.rect.y, o.rect.y + o.rect.h)};
        float d = dist(p, q);
        if (d > 26) continue;
        d -= 8 * (q - p).norm().dot(player_.facing);
        if (d < best) { best = d; target_ = (int)i; }
    }
}

void Game::interact() {
    if (target_ < 0) return;
    size_t i = (size_t)target_;
    const MapObject& o = map_.objects[i];
    if (o.type == "shrine") rest(o);
    else if (o.type == "chest") {
        world_.changed.insert(map_.id + "/" + o.id);
        emit("chest_opened", o.id, positions_[i]);
        Effects fx = o.effects;
        apply(fx);
        if (!o.dialogue.empty()) talk(o.dialogue);
        dirty_ = true;
    } else if (o.type == "gap") {
        if (!world_.powers.count(o.power.empty() ? "growing_staff" : o.power)) { emit("message", o.power == "cloud" ? "ui.gap_needs_cloud" : "ui.gap_too_wide"); return; }
        if (inCombat()) { emit("message", "ui.not_in_combat"); return; }
        player_.state = Player::Vault; player_.t = 0;
        player_.from = player_.pos; player_.to = o.point;
        player_.facing = (player_.to - player_.from).norm();
        emit("vault", "", player_.pos);
    } else if (!o.dialogue.empty()) talk(std::string(o.dialogue));
}

void Game::rest(const MapObject& o) {
    if (inCombat()) { emit("message", "ui.not_in_combat"); return; }
    player_.hp = maxHealth(); player_.stamina = maxStamina(); player_.spiritPoints = maxSpirit();
    if (character_.count("peach") < 3) give("peach", 3 - character_.count("peach"));
    world_.defeated.clear();
    spawnEnemies(true);
    respawnMap_ = map_.id; respawnPos_ = player_.pos;
    emit("rested", o.id, player_.pos);
    emit("night");   // every rest is a night gone
    autosave();
}

// ---------------------------------------------------------------- scroll map

void Game::leaveToScroll() {
    clearEntities();
    fights_.clear();
    target_ = -1;
    modes_.back() = Mode::Scroll;
    travelTicks_ = 0;
    emit("scroll_opened");
    autosave();
}

const Place* Game::nearPlace() const {
    const Place* best = nullptr;
    float d = content_->scroll.enterRadius;
    for (auto& p : content_->scroll.places)
        if (placeKnown(p) && (p.power.empty() || world_.powers.count(p.power)) && dist(p.pos, marker_) < d) { d = dist(p.pos, marker_); best = &p; }
    return best;
}

void Game::updateScroll(const Input& in) {
    auto& def = content_->scroll;
    if (in.interact) if (auto* p = nearPlace()) { enterMap(p->map, p->entry); return; }
    Vec2 step = in.move.len() > 1 ? in.move.norm() : in.move;
    if (step.len() < .1f) return;
    bool cloud = world_.powers.count("cloud") > 0;     // on a cloud the road is quick, and nothing on it can catch you
    step = step * (def.speed * (cloud ? 2.5f : 1.f));
    auto open = [&](Vec2 p) {
        if (p.x < 24 || p.y < 24 || p.x > def.width - 24 || p.y > def.height - 24) return false;
        for (auto& b : def.blocked) if (b.contains(p)) return false;
        return true;
    };
    if (open({marker_.x + step.x, marker_.y})) marker_.x += step.x;
    if (open({marker_.x, marker_.y + step.y})) marker_.y += step.y;
    travelTicks_++; sinceEncounter_++;

    for (auto& p : def.places)
        if (!placeKnown(p) && p.revealRadius > 0 && (p.power.empty() || world_.powers.count(p.power)) && dist(p.pos, marker_) < p.revealRadius) {
            world_.flags["place." + p.id] = 1;
            emit("place_found", p.id);
        }

    auto meet = [&](const std::string& map) {
        sinceEncounter_ = 0;
        if (enterMap(map, "start")) emit("ambush");
    };
    for (auto& f : def.forced)
        if (travelTicks_ >= f.afterTicks && !world_.flag(f.flag) && test(f.conditions)) { world_.flags[f.flag] = 1; meet(f.map); return; }

    if (!cloud && travelTicks_ % TICKS_PER_SECOND == 0 && sinceEncounter_ >= 10 * TICKS_PER_SECOND)
        for (auto& a : def.areas) {
            if (!a.rect.contains(marker_)) continue;
            if (!a.encounters.empty() && rng_.chance(a.chance + (world_.flag("demons.infamy") >= 20 ? .03f : 0))) {   // watched by the clans
                int total = 0;
                for (auto& e : a.encounters) total += e.weight;
                int roll = rng_.range(1, total);
                for (auto& e : a.encounters) if ((roll -= e.weight) <= 0) { meet(e.map); return; }
            }
            return;
        }
}

uint64_t Game::hash() const {
    uint64_t h = 1469598103934665603ull;
    auto add = [&](float f) { uint32_t b; std::memcpy(&b, &f, 4); h = (h ^ b) * 1099511628211ull; };
    add(player_.pos.x); add(player_.pos.y); add(player_.hp); add(player_.stamina); add((float)player_.state);
    enemies_.each([&](const Enemy& e) { add(e.pos.x); add(e.pos.y); add(e.hp); add((float)e.state); add((float)e.t); });
    projectiles_.each([&](const Projectile& p) { add(p.pos.x); add(p.pos.y); });
    return h ^ rng_.state;
}

}  // namespace sm
