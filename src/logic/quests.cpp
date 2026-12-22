// Conditions, effects, dialogue and quest events. There is no quest-specific code here: all of it comes from data.
#include "game.h"

namespace sm {

static bool compare(int a, const std::string& op, int b) {
    if (op == ">=") return a >= b;
    if (op == "<=") return a <= b;
    if (op == "==") return a == b;
    if (op == "!=") return a != b;
    if (op == ">") return a > b;
    return a < b;
}

bool Game::test(const Conditions& cs) const {
    for (auto& c : cs) {
        bool ok = false;
        switch (c.kind) {
            case Condition::Flag: ok = compare(world_.flag(c.id), c.op, (c.other.empty() ? 0 : world_.flag(c.other)) + c.value); break;
            case Condition::Reputation: ok = compare(world_.rep(c.id), c.op, c.value); break;
            case Condition::Item: ok = compare(character_.count(c.id), c.op, c.value); break;
            case Condition::Power: ok = compare((int)world_.powers.count(c.id), c.op, c.value); break;
            case Condition::Stat: ok = compare(character_.statValue(c.id), c.op, c.value); break;
            case Condition::Level: ok = compare(character_.level, c.op, c.value); break;
            case Condition::Pearls: ok = compare(character_.pearls, c.op, c.value); break;
            case Condition::Wearing: ok = compare((int)wearing(c.id), c.op, c.value); break;
            case Condition::Stage: {   // >= means "got this far", < the opposite
                std::string now = world_.stage(c.id);
                if (c.op == "==" || c.op == "!=") { ok = (now == c.stage) == (c.op == "=="); break; }
                auto q = content_->quests.find(c.id);
                bool reached = now == c.stage || (!now.empty() && q != content_->quests.end() && q->second.leadsTo(c.stage, now));
                ok = reached == (c.op == ">=");
                break;
            }
        }
        if (!ok) return false;
    }
    return true;
}

void Game::apply(const Effects& es) {
    for (auto& e : es) switch (e.kind) {
        case Effect::Flag: world_.flags[e.id] = e.value; if (e.id.rfind("place.", 0) == 0) emit("place_found", e.id.substr(6)); break;
        case Effect::Reputation: {
            int& r = world_.reputation[e.id];
            r = std::clamp(r + e.value, -100, 100);
            emit("reputation_changed", e.id, {}, (float)e.value);
            break;
        }
        case Effect::Item: give(e.id, e.value); break;
        case Effect::Stage: setStage(e.id, e.text); break;
        case Effect::Fight: fights_.insert(e.id); emit("fight_started", e.id); break;
        case Effect::Shop: pendingShop_ = e.id; break;
        case Effect::Move:
            if (e.id == "player") { if (auto* o = map_.object(e.text)) { placePlayer(o->rect.centre()); emit("moved", "", player_.pos); } break; }
            world_.moved[map_.id + "/" + e.id] = e.text;
            if (auto* o = map_.object(e.text)) enemies_.each([&](Enemy& foe) {   // one that is already here walks to its new post
                if (foe.spawnId != e.id || foe.state == Enemy::Dead) return;
                foe.home = o->rect.centre();
                if (!foe.awake()) { foe.state = Enemy::Return; foe.t = 0; }
            });
            break;
        case Effect::Power: world_.powers.insert(e.id); player_.spiritPoints = maxSpirit(); emit("power_gained", e.id); break;
        case Effect::Essence: gainEssence(e.value); break;
        case Effect::Pearls: character_.pearls = std::max(0, character_.pearls + (e.value > 0 ? tithe(e.value) : e.value)); emit("pearls_gained", "", player_.pos, (float)e.value); break;
        case Effect::Message: emit("message", e.text); break;
        case Effect::Travel: pendingTravel_ = {e.id, e.text}; break;
        case Effect::Heal: player_.hp = maxHealth(); player_.spiritPoints = maxSpirit(); emit("healed", "", player_.pos); break;
        case Effect::Add: world_.flags[e.id] = std::clamp(world_.flag(e.id) + e.value, e.lo, std::max(e.lo, e.hi)); break;
        case Effect::Signal:   // a signal's hooks run at once, so the next line of a dialogue already sees what they changed
            if (signals_ < 8) {
                signals_++;
                for (auto& [id, q] : content_->quests)
                    for (auto& h : q.hooks)
                        if (h.event == "signal" && h.id == e.id && test(h.conditions)) apply(h.effects);
                signals_--;
            }
            emit("signalled", e.id);
            break;
        case Effect::Confiscate: confiscate(false); break;
        case Effect::Spawn:   // newcomers arrive around a point on this map, already fighting
            if (auto* o = map_.object(e.text)) for (int k = 0; k < e.value; k++) {
                Vec2 at = o->rect.centre() + (k ? directionVector(k * 3 % 8) * (14.f + 6 * (k / 8)) : Vec2{});
                if (Enemy* foe = spawn(e.id, nearestOpen(at, true), "", e.group)) { foe->home = foe->pos; foe->state = Enemy::Chase; foe->t = 0; foe->rest = rng_.range(20, 70); }
            }
            break;
        case Effect::Restore: confiscate(true); break;
        case Effect::Crime: {
            // Heaven's law: each crime raises the warrant by one, to at most 3. A dragon envoy (the Phoenix-Feather Cap, given in trust)
            // is never wanted for a minor one beyond the first level.
            int w = warrant();
            bool envoy = wearing("phoenix_cap") && world_.flag("sea.treasury.phoenix_cap") == 1;
            int top = e.id == "minor" && envoy ? 1 : 3;
            if (w < top) { world_.flags["sky.warrant"] = w + 1; emit("warrant", e.id, player_.pos, (float)(w + 1)); }
            break;
        }
    }
    if (!es.empty()) dirty_ = true;
}

void Game::setStage(const std::string& quest, const std::string& stage) {
    std::string now = world_.stage(quest);
    if (now == stage) return;
    // People can be met in any order. Hearing an earlier part of the story late never sets a quest back.
    if (!now.empty()) if (auto q = content_->quests.find(quest); q != content_->quests.end() && !q->second.leadsTo(now, stage)) return;
    world_.stages[quest] = stage;
    emit("quest_stage", quest + "." + stage);
    dirty_ = true;
    autosave();
}

// Presentation sees every event; quests react to the ones they listen for.
void Game::processEvents() {
    for (size_t i = 0; i < events_.size() && i < 1000; i++) {
        Event ev = events_[i];
        for (auto& [id, q] : content_->quests)
            for (auto& h : q.hooks)
                if (h.event == ev.type && h.id == ev.id && test(h.conditions)) apply(h.effects);
        outbox_.push_back(ev);
    }
    events_.clear();
}

// ---------------------------------------------------------------- dialogue

void Game::talk(const std::string& id) {
    auto it = content_->dialogue.find(id);
    if (it == content_->dialogue.end()) { emit("error", "dialogue " + id + " is missing"); return; }
    dialogue_ = &it->second;
    for (auto& s : dialogue_->starts)
        if (test(s.conditions)) { push(Mode::Dialogue); emit("dialogue_opened", id); enterNode(s.node); return; }
}

void Game::enterNode(const std::string& id) {
    auto it = id.empty() ? dialogue_->nodes.end() : dialogue_->nodes.find(id);
    for (int hops = 0; it != dialogue_->nodes.end() && !it->second.conditions.empty() && !test(it->second.conditions) && hops < 256; hops++)   // a line that does not apply is passed over
        it = it->second.next.empty() ? dialogue_->nodes.end() : dialogue_->nodes.find(it->second.next);
    if (it == dialogue_->nodes.end()) {
        node_ = nullptr; dialogue_ = nullptr;
        if (mode() == Mode::Dialogue) modes_.pop_back();
        return;
    }
    node_ = &it->second;
    apply(node_->effects);
}

std::vector<Game::VisibleChoice> Game::choices() const {
    std::vector<VisibleChoice> out;
    if (!node_) return out;
    for (auto& c : node_->choices) {
        if (!test(c.shown)) continue;
        bool ok = test(c.conditions);
        if (ok || !c.locked.empty()) out.push_back({&c, ok});
    }
    return out;
}

void Game::choose(int index) {
    if (mode() != Mode::Dialogue || !node_) return;
    auto cs = choices();
    if (cs.empty()) enterNode(std::string(node_->next));
    else {
        if (index < 0 || index >= (int)cs.size() || !cs[index].enabled) return;
        const Choice& c = *cs[index].choice;
        std::string next = c.next;
        apply(c.effects);
        enterNode(next);
    }
    if (!pendingShop_.empty()) {
        shop_ = &content_->shops.at(pendingShop_);
        pendingShop_.clear();
        if (shopClosed()) { emit("message", "ui.shop_closed"); shop_ = nullptr; } else push(Mode::Shop);
    }
}

}  // namespace sm
