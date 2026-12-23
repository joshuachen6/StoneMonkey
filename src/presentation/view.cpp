#include "view.h"
#include <cmath>
#include "rlgl.h"

using namespace sm;

static float hash01(int x, int y) { unsigned h = (unsigned)(x * 374761393 + y * 668265263); h = (h ^ (h >> 13)) * 1274126177u; return ((h ^ (h >> 16)) & 0xffff) / 65535.f; }

void View::init() { light_ = LoadRenderTexture(VIEW_W * ART, VIEW_H * ART); mini_ = LoadRenderTexture(384, 384); SetTextureFilter(mini_.texture, TEXTURE_FILTER_POINT); }

// Outlines one unit wide: raylib's own are one picture pixel, too thin to read as a warning.
static void stroke(Vector2 a, Vector2 b, Color c) { DrawLineEx(a, b, 1, c); }
static void circle(Vector2 o, float r, Color c) { DrawRing(o, std::max(0.f, r - .5f), r + .5f, 0, 360, 64, c); }
static void sector(Vector2 o, float r, float from, float to, int parts, Color c) {
    DrawRing(o, r - .5f, r + .5f, from, to, parts, c);
    for (float deg : {from, to}) stroke(o, {o.x + std::cos(deg * PI_F / 180) * r, o.y + std::sin(deg * PI_F / 180) * r}, c);
}

// ---------------------------------------------------------------- per tick

void View::beforeTick(const Game& g) {
    playerBefore_ = g.player().pos;
    enemiesBefore_.clear(); shotsBefore_.clear();
    g.enemies().each([&](const Enemy& e) { enemiesBefore_.push_back({e.handle, e.pos}); });
    g.projectiles().each([&](const Projectile& p) { shotsBefore_.push_back({p.handle, p.pos}); });
}

Vec2 View::at(const Enemy& e, float alpha) const {
    for (auto& [h, p] : enemiesBefore_) if (h == e.handle) return between(p, e.pos, alpha);
    return e.pos;
}

void View::burst(Vec2 p, int n, Color c, float speed, float size) {
    for (int i = 0; i < n; i++) {
        float a = GetRandomValue(0, 628) / 100.f, v = speed * GetRandomValue(30, 100) / 100.f, life = (float)GetRandomValue(14, 30);
        sparks_.push_back({p, {std::cos(a) * v, std::sin(a) * v - .4f}, life, life, size, .06f, c});
    }
}
void View::number(Vec2 p, const std::string& t, Color c) { numbers_.push_back({p + Vec2{(float)GetRandomValue(-5, 5), -20}, t, c, 45}); }

void View::onEvent(const Game& g, const Event& e) {
    auto whole = [](float v) { return std::to_string((int)std::lround(v)); };
    auto shake = [&](float s) { if (settings_.shake) shake_ = std::max(shake_, s); };
    if (e.type == "enemy_hit") { number(e.pos, whole(e.value), pal::white); burst(e.pos + Vec2{0, -8}, e.value > 18 ? 9 : 5, pal::cream, 1.6f); if (e.value > 18) shake(2.5f); }
    else if (e.type == "blocked") burst(e.pos + Vec2{0, -8}, 6, pal::ochre, 2, 1);
    else if (e.type == "player_hit") { number(e.pos, whole(e.value), pal::coral); burst(e.pos + Vec2{0, -8}, 8, pal::red, 1.8f); shake(4); playerFlash_ = 10; }
    else if (e.type == "enemy_killed") { burst(e.pos + Vec2{0, -6}, 16, pal::water2, 1.6f); burst(e.pos + Vec2{0, -6}, 8, pal::ink2, 1.2f, 3); }
    else if (e.type == "staggered") { number(e.pos, "!!", pal::gold); burst(e.pos + Vec2{0, -14}, 10, pal::gold, 2); }
    else if (e.type == "healed") burst(e.pos + Vec2{0, -8}, 14, pal::jade, 1.2f);
    else if (e.type == "level_up") burst(e.pos + Vec2{0, -8}, 34, pal::gold, 2.4f);
    else if (e.type == "rested") burst(e.pos + Vec2{0, -8}, 20, pal::cream, 1);
    else if (e.type == "power_gained") { burst(g.player().pos, 40, pal::gold, 3); shake(5); }
    else if (e.type == "dodge") burst(e.pos, 5, pal::paper2, .8f);
    else if (e.type == "phase_changed") { burst(e.pos + Vec2{0, -16}, 40, pal::water, 3.2f); shake(6); }
    else if (e.type == "projectile_gone") {
        auto& spr = g.content().attacks.at(e.id).projectileSprite;
        Color c = spr == "jade" ? pal::jade : spr == "water" ? pal::water : spr == "petal" ? pal::coral : spr == "bolt" ? pal::ochre : spr == "ember" ? pal::red : pal::paper2;
        burst(e.pos + Vec2{0, -8}, spr == "jade" || spr == "petal" ? 6 : 4, c, .9f, spr == "jade" ? 2 : 1);
    }
    else if (e.type == "landed") { burst(e.pos, 10, pal::paper2, 1.4f); shake(2); }
    else if (e.type == "chest_opened") burst(e.pos + Vec2{0, -6}, 14, pal::gold, 1.4f);
    else if (e.type == "emerged") { burst(e.pos, 16, pal::paper2, 1.6f); burst(e.pos + Vec2{0, -6}, 6, pal::white, .8f, 1); }
    else if (e.type == "wave") {   // a crest of water runs out along the lane
        Vec2 d = g.player().facing;
        for (float k = -e.value / 2; k <= e.value / 2; k += 6) burst(e.pos + d * k + Vec2{0, -6}, 3, k > 0 ? pal::water2 : pal::water, 1.4f, 2);
    }
    else if (e.type == "fizzled") burst(e.pos + Vec2{0, -8}, 10, pal::grey, 1.2f, 2);
    else if (e.type == "doused") { burst(e.pos, 24, pal::water, 1.8f, 2); burst(e.pos, 10, pal::paper2, 1, 3); }
    else if (e.type == "teleported") { burst(e.pos + Vec2{0, -10}, 14, pal::ochre, 2.2f, 1); burst(e.pos + Vec2{0, -10}, 6, pal::white, 1, 2); }
    else if (e.type == "stunned") { burst(e.pos + Vec2{0, -14}, 16, pal::ochre, 2.4f, 1); shake(3); }
    else if (e.type == "fell") burst(e.pos, 18, pal::white, 1.6f, 3);
    else if (e.type == "cloud_dash") burst(e.pos, 12, pal::white, 1.2f, 3);
    else if (e.type == "lava_flowed" && e.id.rfind("coin_fall", 0) == 0) { burst(e.pos, 16, pal::gold, 1.4f, 2); shake(2); }
    else if (e.type == "lava_flowed") { burst(e.pos, 20, pal::coral, 1.8f, 2); shake(2); }
    else if (e.type == "burned") { burst(e.pos + Vec2{0, -8}, 18, pal::red, 2, 1); burst(e.pos + Vec2{0, -8}, 8, pal::ochre, 1.2f, 2); shake(4); }
    else if (e.type == "sidestep") burst(e.pos, 8, pal::slate, 1.1f, 3);
    else if (e.type == "tide_turned") { burst(e.pos + Vec2{0, -10}, 50, pal::water, 4); shake(6); }
    else if (e.type == "enemy_swing") {
        auto& a = g.content().attacks.at(e.id);
        if (a.anim == "attack_slam" || a.shape == AttackDef::Circle || a.shape == AttackDef::Ring || a.shape == AttackDef::Cross) { effects_.push_back({"fx/ground_slam_sheet", 48, 24, 6, 5, {24, 13}, e.pos, 0}); shake(5); }
    } else if (e.type == "map_entered") { sparks_.clear(); numbers_.clear(); effects_.clear(); ghosts_.clear(); }
}

void View::update(const Game& g) {
    clock_++;
    shake_ *= .86f;
    if (playerFlash_ > 0) playerFlash_--;
    auto& p = g.player();
    walk_ = p.moving ? walk_ + (p.sprinting ? 3 : 2) : 0;
    if (p.state == Player::Dodge && p.t % 4 == 1) ghosts_.push_back({p.pos, direction8(p.facing), 3 + p.t / 4, 0});
    for (auto& s : sparks_) { s.pos += s.vel; s.vel.y += s.gravity; s.vel = s.vel * .96f; s.life--; }
    for (auto& n : numbers_) { n.pos.y -= n.life > 25 ? .6f : .15f; n.life--; }
    for (auto& e : effects_) e.t++;
    for (auto& s : ghosts_) s.t++;
    auto drop = [](auto& v, auto dead) { v.erase(std::remove_if(v.begin(), v.end(), dead), v.end()); };
    drop(sparks_, [](auto& s) { return s.life <= 0; }); drop(numbers_, [](auto& s) { return s.life <= 0; });
    drop(effects_, [](auto& s) { return s.t >= s.frames * s.ticks; }); drop(ghosts_, [](auto& s) { return s.t > 12; });
    // light changes slowly on the way into a gloomy place
    float want = g.map().ambient;
    for (auto& o : g.map().objects) if (o.type == "shade" && o.rect.contains(p.pos)) want = o.ambient;
    ambient_ = lit_ == g.map().id ? ambient_ + (want - ambient_) * .03f : want;
    lit_ = g.map().id;
    if (g.map().sea) {   // bubbles: from the monkey, and from the sea floor
        auto bubble = [&](Vec2 at, float size) { float life = (float)GetRandomValue(50, 110); sparks_.push_back({at, {GetRandomValue(-10, 10) / 80.f, -.5f}, life, life, size, -.012f, pal::white}); };
        if (clock_ % 70 < 12 && clock_ % 5 == 0) bubble(p.pos + Vec2{(float)GetRandomValue(-3, 3), -22}, 2);
        if (clock_ % 16 == 0) bubble(cam_ + Vec2{(float)GetRandomValue(0, VIEW_W), (float)GetRandomValue(0, VIEW_H)}, (float)GetRandomValue(1, 2));
        if (p.moving && clock_ % (p.sprinting ? 8 : 14) == 0) burst(p.pos, 2, pal::paper2, .4f, 1);
    } else if (p.moving && clock_ % 9 == 0) {   // wading splashes
        int x = (int)(p.pos.x / TILE), y = (int)((p.pos.y - 2) / TILE);
        for (auto& l : g.map().layers) if ((l.name == "ground" || l.name == "flood") && g.layerShown(l) && x >= 0 && y >= 0 && x < g.map().width && y < g.map().height) {
            Color c = res_.tileColour(l.tiles[(size_t)y * g.map().width + x]);
            if (c.b > 150 && c.b > c.r + 8) burst(p.pos, 4, pal::white, .7f, 1);
        }
    }
}

// ---------------------------------------------------------------- characters

void View::drawCharacter(const std::string& who, const std::string& anim, int frame, int dir, Vector2 feet, Color tint, float scale) {
    auto& s = res_.sheet(who, anim);
    float c = (float)s.cell; scale /= ART;
    Rectangle src{(float)(std::clamp(frame, 0, s.frames - 1)) * c, dir * c, c, c};
    DrawTexturePro(s.tex, src, {snap(feet.x - s.foot.x * scale), snap(feet.y - s.foot.y * scale), c * scale, c * scale}, {0, 0}, 0, tint);
}

// Spreads an attack's animation over its windup, active and recovery, so the pose always matches the rules.
static int attackFrame(const AttackDef& a, int t, int frames) {
    float strike = a.shape == AttackDef::Projectile ? .6f : .4f, after = strike + .2f;
    int s0 = (int)std::lround(frames * strike), s1 = (int)std::lround(frames * after);
    if (t <= a.windup) return 1 + (s0 - 1) * std::max(0, t - 1) / std::max(1, a.windup);
    if (t <= a.windup + a.strike()) {   // a second cut draws back again during the gap
        int k = (t - a.windup - 1) % (a.active + a.gap);
        return k < a.active ? s0 + (s1 - s0) * k / a.active : std::max(0, s0 - 1);
    }
    return std::min(frames - 1, s1 + (frames - s1) * (t - a.windup - a.strike() - 1) / std::max(1, a.recovery));
}

static void shadow(Vector2 p, float r) { DrawEllipseV({p.x, p.y - 1}, r, r * .42f, Fade(pal::ink, .32f)); }

void View::drawSwing(Vec2 p, Vec2 f, const AttackDef& a, int t, Color c) {
    if (a.shape != AttackDef::Arc || a.hitAt(t) < 0) return;
    float k = (float)((t - a.windup - 1) % (a.active + a.gap) + 1) / a.active;
    Vector2 o = screen(p + Vec2{0, -7});
    float mid = std::atan2(f.y, f.x) * 180 / PI_F, half = a.degrees / 2;
    float from = mid - half, to = mid - half + a.degrees * std::min(1.f, k * 1.3f);
    DrawRing(o, a.reach - 6, a.reach + 1, std::max(from, to - a.degrees * .7f), to, 24, Fade(c, .75f * (1.2f - k)));
    DrawRing(o, a.reach - 12, a.reach - 6, std::max(from, to - a.degrees * .4f), to, 24, Fade(c, .3f * (1.2f - k)));
}

void View::drawPlayer(const Game& g, Vec2 pos) {
    auto& p = g.player();
    int dir = direction8(p.facing);
    std::string anim = "idle";
    int frame = clock_ / 12 % 4;
    float lift = 0;
    switch (p.state) {
        case Player::Free: if (p.moving) { anim = "walk"; frame = walk_ / 13 % 6; } break;
        case Player::Attack: anim = p.attack->anim; frame = attackFrame(*p.attack, p.t, res_.sheet("stone_monkey", anim).frames); break;
        case Player::Dodge: anim = "qinggong"; frame = 3 + p.t * 8 / 24; break;
        case Player::Eat: if (p.moving) { anim = "walk"; frame = clock_ / 12 % 6; } break;
        case Player::Hurt: anim = "hurt"; frame = std::min(p.t, Game::HURT_TICKS - 1) * 6 / Game::HURT_TICKS; break;
        case Player::Vault: anim = "qinggong"; frame = 3 + p.t * 8 / 34; lift = std::sin(std::min(1.f, p.t / 34.f) * PI_F) * 34; break;
        case Player::Dead: anim = "death"; frame = p.t / 8; break;
    }
    Vector2 s = screen(pos);
    bool riding = p.state == Player::Dodge && p.cloudDash;
    for (auto& h : ghosts_) drawCharacter("stone_monkey", "qinggong", h.frame, h.dir, screen(h.pos), Fade(riding ? pal::white : pal::gold, .35f * (1 - h.t / 12.f)));
    shadow(s, 6);
    if (riding) { lift = 6; puff({s.x, s.y - 2}, 26, 9, 7, std::min(1.f, (p.cloudTicks + 6 - p.t) / 6.f)); }   // the cloud under the monkey's feet
    if (p.state == Player::Vault) {   // the staff grows across the gap
        Vector2 a = screen(p.from + Vec2{0, -4}), b = screen(p.to + Vec2{0, -4});
        float k = std::min(1.f, p.t / 10.f);
        Vector2 tip{a.x + (b.x - a.x) * k, a.y + (b.y - a.y) * k};
        DrawLineEx(a, tip, 5, pal::ink); DrawLineEx(a, tip, 3, pal::ochre);
    }
    bool blink = p.mercy > 0 && p.state != Player::Dead && p.state != Player::Hurt && clock_ / 3 % 2;
    s.y -= lift;
    if (!blink) drawCharacter("stone_monkey", anim, frame, dir, s, playerFlash_ > 5 ? pal::coral : WHITE);
    if (p.state == Player::Hurt && p.stun > 0 && p.t < p.stun) for (int i = 0; i < 4; i++) {   // stunned: sparks circle the head
        float a = clock_ * .2f + i * PI_F / 2;
        Vector2 q{snap(s.x + std::cos(a) * 9), snap(s.y - 30 + std::sin(a) * 3)};
        DrawRectangleV({q.x - 1, q.y - 1}, {4, 4}, pal::ink); DrawRectangleV(q, {2, 2}, i % 2 ? pal::white : pal::ochre);
    }
    if (p.state == Player::Eat) drawArt(res_.tex("icons/food_immortal_peach"), s.x - 8, s.y - 38 + (p.t < Game::EAT_WINDUP ? 0 : (p.t - Game::EAT_WINDUP) * 2));
    if (p.state == Player::Attack && p.t > p.attack->windup && p.t <= p.attack->windup + p.attack->strike()) {
        if (p.attack->shape == AttackDef::Circle) {   // the growing staff
            float k = (float)(p.t - p.attack->windup) / p.attack->active, ang = std::atan2(p.facing.y, p.facing.x) + k * 2 * PI_F;
            Vector2 o = screen(pos + Vec2{0, -7});
            for (int i = 4; i >= 0; i--) {
                float a = ang - i * .22f, r = p.attack->reach * std::min(1.f, .6f + k);
                Vector2 tip{o.x + std::cos(a) * r, o.y + std::sin(a) * r}, back{o.x - std::cos(a) * r * .25f, o.y - std::sin(a) * r * .25f};
                if (!i) DrawLineEx(back, tip, 6, pal::ink);
                DrawLineEx(back, tip, 4, Fade(i ? pal::gold : pal::ochre, i ? .28f - i * .05f : 1));
                if (!i) DrawCircleV(tip, 4, pal::red);
            }
            circle(o, p.attack->reach * std::min(1.f, .4f + k), Fade(pal::cream, 1 - k * .7f));
        } else drawSwing(pos, p.facing, *p.attack, p.t, pal::white);
    }
}

void View::drawEnemy(const Game& g, const Enemy& e, Vec2 pos) {
    int dir = direction8(e.facing);
    auto& who = e.def->sprite;
    std::string anim = "idle";
    int frame = (clock_ + e.handle.index * 7) / 12 % res_.sheet(who, "idle").frames;
    if (e.state == Enemy::Attack) { anim = e.attack->anim; frame = attackFrame(*e.attack, e.t, res_.sheet(who, anim).frames); }
    else if (e.state == Enemy::Staggered) { anim = "hurt"; frame = e.t < 12 ? e.t / 4 : 2 + (e.t / 14) % 2; }
    else if (e.state == Enemy::Dead) { anim = "death"; frame = e.t / 8; }
    else if (e.hidden()) { anim = "hidden"; frame = (clock_ + e.handle.index * 7) / 16 % 4; }
    else if (e.moving) { anim = "walk"; frame = (clock_ + e.handle.index * 5) / 7 % 6; }
    Vector2 s = screen(pos);
    if (e.hidden()) { drawCharacter(who, anim, frame, dir, s); return; }
    float alpha = e.state == Enemy::Dead && e.t > 100 ? std::max(0.f, 1 - (e.t - 100) / 50.f) : 1;
    if (e.state != Enemy::Dead) shadow(s, e.def->boss() ? 12 : e.def->radius);
    bool shielded = e.def->shield && e.state != Enemy::Staggered && e.state != Enemy::Dead;
    auto drawShield = [&] {
        auto& t = res_.tex("icons/weapons_rattan_shield");
        Vector2 c{s.x + e.facing.x * 8, s.y - 8 + e.facing.y * 5};
        DrawTexturePro(t, {0, 0, (float)t.width, (float)t.height}, {snap(c.x - 6), snap(c.y - 6), 13, 13}, {0, 0}, 0, WHITE);
    };
    if (shielded && e.facing.y < -.3f) drawShield();
    Color own{(unsigned char)e.def->tint[0], (unsigned char)e.def->tint[1], (unsigned char)e.def->tint[2], 255};
    Color tint = e.flash > 4 ? pal::coral : e.def->id == "catfish_deceived" ? Color{255, 205, 205, 255} : e.wet > 0 ? Color{175, 205, 255, 255} : own;
    if (e.wet > 0 && e.state != Enemy::Dead && (clock_ + e.handle.index * 5) % 18 == 0) sparks_.push_back({pos + Vec2{(float)GetRandomValue(-5, 5), -10}, {0, .5f}, 22, 22, 2, .03f, pal::water});
    drawCharacter(who, anim, frame, dir, s, Fade(tint, alpha));
    if (shielded && e.facing.y >= -.3f) drawShield();

    if (e.state == Enemy::Attack && e.t > e.attack->windup && e.t <= e.attack->windup + e.attack->strike()) drawSwing(pos, e.facing, *e.attack, e.t, pal::coral);
    if (e.state == Enemy::Attack && !e.attack->weaponSprite.empty() && e.t <= e.attack->windup + e.attack->strike()) {   // an anchor on a chain, let out as it swings
        auto& w = res_.tex("props/" + e.attack->weaponSprite);
        bool winding = e.t <= e.attack->windup;
        float k = winding ? (float)e.t / e.attack->windup : (float)(e.t - e.attack->windup) / e.attack->strike();
        float ang = std::atan2(e.facing.y, e.facing.x) + (winding ? k * k * 9 : 9 + k * 2 * PI_F), r = winding ? 12 + 12 * k : 24 + (e.attack->reach - 28) * std::min(1.f, k * 3);
        Vector2 o{s.x, s.y - (winding ? 34.f - 0 : 14.f)}, tip{o.x + std::cos(ang) * r, o.y + std::sin(ang) * r * (winding ? .5f : 1)};
        for (int i = 1; i * 5 < r; i++) DrawCircleV({o.x + (tip.x - o.x) * i * 5 / r, o.y + (tip.y - o.y) * i * 5 / r}, 1.4f, i % 2 ? pal::ink : pal::grey);
        DrawTexturePro(w, {0, 0, (float)w.width, (float)w.height}, {tip.x, tip.y, artW(w), artH(w)}, {artW(w) / 2, artH(w) / 2}, ang * 180 / PI_F + 90, WHITE);
    }
    float top = e.def->boss() ? 44 : (who == "iron_horse" || who == "sea_general" || who == "crab_collector" || who == "raider_chief") ? 36 : who == "tiger" ? 24 : 27;
    if (e.state == Enemy::Attack && e.t <= e.attack->windup) {   // the warning is a shape as well as a colour
        float k = std::min(1.f, e.t / 8.f);
        Vector2 c{s.x, s.y - top - 5};
        Color col = e.attack->mark ? pal::red : pal::gold;
        DrawPoly(c, 4, 6 * k, 0, pal::ink); DrawPoly(c, 4, 4.5f * k, 0, col);
        if (k >= 1) { DrawRectangleV({c.x - 1, c.y - 3}, {2, 3}, pal::ink); DrawRectangleV({c.x - 1, c.y + 1}, {2, 1}, pal::ink); }
    }
    if (e.state == Enemy::Staggered) for (int i = 0; i < 3; i++) {
        float a = clock_ * .12f + i * 2.09f;
        DrawRectangleV({snap(s.x + std::cos(a) * 8), snap(s.y - top + std::sin(a) * 3)}, {2, 2}, pal::gold);
    }
    if (!e.def->boss() && e.state != Enemy::Dead && e.hp < e.def->hp) {
        int w = e.def->role == "elite" ? 30 : 18;
        float x = s.x - w / 2, y = s.y - top;
        if (e.state != Enemy::Attack || e.t > e.attack->windup) { DrawRectangleV({x - 1, y - 1}, {w + 2.f, 4}, pal::ink); DrawRectangleV({x, y}, {snap(w * std::max(0.f, e.hp / e.def->hp)), 2}, pal::red); }
    }
    (void)g;
}

// ---------------------------------------------------------------- the ground

void View::drawTiles(const Game& g) {
    auto& m = g.map();
    auto& t = res_.tex("tiles/terrain");
    int x0 = std::max(0, (int)(cam_.x / TILE)), y0 = std::max(0, (int)(cam_.y / TILE));
    int x1 = std::min(m.width - 1, (int)((cam_.x + VIEW_W) / TILE)), y1 = std::min(m.height - 1, (int)((cam_.y + VIEW_H) / TILE));
    for (auto& l : m.layers) {
        if (l.name == "overhead" || !g.layerShown(l)) continue;
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            int id = l.tiles[(size_t)y * m.width + x];
            if (id >= 0) DrawTexturePro(t, {(float)(id % 16 * 32), (float)(id / 16 * 32), 32, 32}, {snap(x * 16 - cam_.x), snap(y * 16 - cam_.y), 16, 16}, {0, 0}, 0, WHITE);
        }
    }
    if (m.sea) return;
    // wisps drift across the cloud sea, so that nobody mistakes it for a floor
    if (m.gaps) for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
        if (g.cell(x, y) != Cell::Gap) continue;
        int phase = (int)(clock_ * .6f + hash01(x, y) * 500) % 500;
        if (phase > 150) continue;
        float a = std::sin(phase / 150.f * PI_F) * .55f;
        Vector2 p{snap(x * 16 - cam_.x + phase / 10.f - 4), snap(y * 16 - cam_.y + 3 + hash01(y, x) * 10)};
        DrawRectangleV(p, {9, 1}, Fade(pal::white, a)); DrawRectangleV({p.x + 3, p.y - 1}, {4, 1}, Fade(pal::white, a * .7f));
    }
    // small glints drift over deep water
    for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
        if (g.cell(x, y) != Cell::Water) continue;
        int phase = (int)(clock_ + hash01(x, y) * 400) % 400;
        if (phase > 60) continue;
        Vector2 p{snap(x * 16 - cam_.x + 3 + phase / 14.f), snap(y * 16 - cam_.y + 4 + hash01(y, x) * 8)};
        DrawRectangleV(p, {5, .5f}, Fade(pal::water, std::sin(phase / 60.f * PI_F) * .8f));
    }
}

// Streaks that run with the water. Longer, denser and brighter means stronger.
void View::drawCurrents(const Game& g) {
    auto& m = g.map();
    auto wrap = [](float v, float n) { v = std::fmod(v, n); return v < 0 ? v + n : v; };
    for (size_t i = 0; i < m.objects.size(); i++) {
        auto& o = m.objects[i];
        if (o.type != "current") continue;
        Vec2 flow = g.flow(i);
        float power = flow.len();
        if (power < .05f) continue;
        Vec2 d = flow * (1 / power);
        float length = 7 + power * 8, lane = d.x ? o.rect.h : o.rect.w, run = d.x ? o.rect.w : o.rect.h;
        int n = (int)(o.rect.w * o.rect.h / 256 * (.35f + power * .25f));
        for (int k = 0; k < n; k++) {
            float speed = power * (1.1f + hash01(k, (int)i + 7) * .7f), along = wrap(hash01(k, (int)i) * run + speed * clock_, run), across = hash01((int)i + 3, k) * lane;
            float sway = std::sin(along * .05f + k) * 2, ends = std::min({1.f, along / 24, (run - along) / 24});
            Vec2 head{d.x ? (d.x > 0 ? along : run - along) : across + sway, d.x ? across + sway : (d.y > 0 ? along : run - along)};
            Vector2 a = screen(Vec2{o.rect.x, o.rect.y} + head), b{snap(a.x - d.x * std::min(length, along)), snap(a.y - d.y * std::min(length, along))};
            if (a.x < -40 || a.y < -40 || a.x > VIEW_W + 40 || a.y > VIEW_H + 40) continue;
            Color c = Fade(k % 3 ? pal::white : pal::water, std::max(0.f, ends) * std::min(.8f, .3f + power * .16f));
            DrawLineEx(a, b, power > 2.2f && k % 2 ? 2 : 1, c);
            if (k % 4 == 0) { stroke(a, {a.x - d.x * 3 - d.y * 3, a.y - d.y * 3 - d.x * 3}, c); stroke(a, {a.x - d.x * 3 + d.y * 3, a.y - d.y * 3 + d.x * 3}, c); }   // arrow heads
        }
    }
}

// A soft cloud: an ink rim, then white puffs with a shadowed underside. The seed keeps each cloud's lumps its own.
void View::puff(Vector2 c, float w, float h, int seed, float alpha) {
    int n = std::max(3, (int)(w / 9));
    auto lump = [&](int k, float grow, Color col, float dy) {
        float t = (float)k / (n - 1), r = h * (.55f + hash01(seed, k) * .4f) + grow;
        float bob = std::sin(clock_ * .03f + k + seed) * .8f;
        DrawEllipseV({snap(c.x - w / 2 + r * .8f + t * (w - r * 1.6f)), snap(c.y - h / 2 + dy + bob - hash01(k, seed) * h * .35f + h / 2)}, r * 1.15f, r * .75f, Fade(col, alpha));
    };
    for (int k = 0; k < n; k++) lump(k, 1.5f, pal::ink, 0);
    for (int k = 0; k < n; k++) lump(k, 0, Color{196, 206, 222, 255}, 1);
    for (int k = 0; k < n; k++) lump(k, -1.2f, pal::white, -.5f);
}

// The drifting clouds of the sky maps: drawn where the logic says they are, under everything that stands on them.
void View::drawClouds(const Game& g) {
    auto& m = g.map();
    for (size_t i = 0; i < m.objects.size(); i++) {
        if (m.objects[i].type != "cloud" || !g.objectActive(i)) continue;
        Rect r = g.cloudRect(i);
        if (!visible({r.x + r.w / 2, r.y + r.h / 2}, std::max(r.w, r.h) + 40)) continue;
        Vector2 a = screen({r.x, r.y});
        auto& o = m.objects[i];
        if (o.period > 0 && dist(g.player().pos, {r.x + r.w / 2, r.y + r.h / 2}) < 6 * 16) {   // a faint outline where it is going
            bool home = std::abs(r.x - o.rect.x) + std::abs(r.y - o.rect.y) > std::abs(r.x - o.point.x) + std::abs(r.y - o.point.y);
            Vector2 b = screen(home ? Vec2{o.rect.x, o.rect.y} : o.point);
            DrawRectangleLinesEx({snap(b.x), snap(b.y), r.w, r.h}, 1, Fade(pal::white, .35f + .1f * std::sin(clock_ * .08f)));
        }
        DrawEllipseV({snap(a.x + r.w / 2), snap(a.y + r.h + 6)}, r.w * .45f, r.h * .22f, Fade(pal::ink, .18f));   // its shadow on the sea below
        bool shimmer = g.cloudAboutToMove(i);   // it is about to move: it trembles and brightens
        float jiggle = shimmer ? std::sin(clock_ * .9f) * 1.2f : 0;
        puff({a.x + r.w / 2 + jiggle, a.y + r.h / 2}, r.w + 6, r.h * .55f + 4, (int)i, 1);
        if (shimmer) DrawEllipseV({snap(a.x + r.w / 2), snap(a.y + r.h / 2)}, r.w * .5f, r.h * .4f, Fade(pal::white, .25f + .2f * std::sin(clock_ * .5f)));
    }
}

// Lava across the Ash Road: a dark crust while it is cool, cracks that brighten as it is about to flow, then a moving river of fire.
void View::drawLava(const Game& g) {
    auto& m = g.map();
    for (size_t i = 0; i < m.objects.size(); i++) {
        auto& o = m.objects[i];
        if (o.type != "lava" || !g.objectActive(i)) continue;
        Rect r = o.rect;
        if (!visible({r.x + r.w / 2, r.y + r.h / 2}, std::max(r.w, r.h) + 20)) continue;
        Vector2 a = screen({r.x, r.y});
        bool hot = g.lavaFlowing(i);
        float warn = g.lavaWarning(i);
        if (o.look == "coins") {   // the hoard spills from above: a glinting shadow before, then a heap that blocks the floor
            if (!hot && warn <= 0) continue;
            int n = (int)(r.w * r.h / 60) + 4;
            if (!hot) {
                DrawRectangleRec({snap(a.x), snap(a.y), r.w, r.h}, Fade(pal::ink, .12f + .25f * warn));
                DrawRectangleLinesEx({snap(a.x), snap(a.y), r.w, r.h}, 1, Fade(pal::gold, .3f + .7f * warn));
            }
            for (int k = 0; k < n; k++) {
                uint32_t h = (uint32_t)(i * 2654435761u + k * 40503u);
                float x = a.x + (h % 1000) / 1000.f * (r.w - 3), y = a.y + ((h / 1000) % 1000) / 1000.f * (r.h - 2);
                if (hot) DrawRectangleRec({snap(x), snap(y), 3, 2}, k % 3 ? pal::gold : pal::cream);
                else if (warn > .3f) {   // coins on their way down
                    float fall = (1 - warn) * 60 + (h % 13);
                    DrawRectangleRec({snap(x), snap(y - fall), 2, 2}, Fade(pal::gold, warn));
                }
            }
            if (hot) DrawRectangleLinesEx({snap(a.x) - 1, snap(a.y) - 1, r.w + 2, r.h + 2}, 1, Fade(pal::ochre, .8f));
            continue;
        }
        DrawRectangleRec({snap(a.x), snap(a.y), r.w, r.h}, hot ? Color{200, 72, 58, 255} : Color{58, 48, 52, 235});
        int n = (int)(r.w * r.h / 90) + 3;
        for (int k = 0; k < n; k++) {   // the same cracks every frame, from the object's index
            uint32_t h = (uint32_t)(i * 2654435761u + k * 40503u);
            float x = a.x + (h % 1000) / 1000.f * r.w, y = a.y + ((h / 1000) % 1000) / 1000.f * r.h, len = 3 + (h % 7);
            if (hot) {
                float drift = std::fmod(clock_ * .4f + k * 5.f, r.w > r.h ? r.w : r.h);
                Vector2 c = r.w > r.h ? Vector2{a.x + std::fmod(x - a.x + drift, r.w), y} : Vector2{x, a.y + std::fmod(y - a.y + drift, r.h)};
                DrawRectangleRec({snap(c.x), snap(c.y), len, 2}, k % 3 ? pal::ochre : pal::cream);
            } else {
                Color crack = warn > 0 ? Fade(pal::coral, .25f + .75f * warn) : Color{90, 64, 60, 255};
                DrawRectangleRec({snap(x), snap(y), len, 1}, crack);
                if (warn > .5f && k % 2) DrawRectangleRec({snap(x + 1), snap(y), 1, 1}, Fade(pal::cream, warn));
            }
        }
        if (hot) DrawRectangleLinesEx({snap(a.x) - 1, snap(a.y) - 1, r.w + 2, r.h + 2}, 1, Fade(pal::ink, .6f));
    }
}

void View::drawProp(const Game& g, const Prop& p, Vec2 player) {
    if (!visible(p.pos, 110) || !g.test(p.conditions)) return;
    Vector2 s = screen(p.pos);
    if (p.kind == "wall") {
        DrawTexturePro(res_.tex("tiles/walls"), {res_.wallIndex(p.name) * 32.f, 0, 32, 84}, {s.x - 8, s.y - 42, 16, 42}, {0, 0}, 0, WHITE);
        return;
    }
    std::string name = p.name;
    if (name == "waterfall_0") name = "waterfall_" + std::to_string(clock_ / 8 % 4);
    auto& t = res_.tex(p.kind + "s/" + name);
    float tw = artW(t), th = artH(t);
    Color tint = WHITE;
    if (!p.flat && th >= 28 && player.y < p.pos.y - 2 && player.y > p.pos.y - th && std::abs(player.x - p.pos.x) < tw / 2 + 2) tint = Fade(WHITE, .45f);
    if (p.overhead && dist(player, p.pos) < 40) tint = Fade(WHITE, .5f);
    if (!p.flat && !p.overhead && p.kind != "building" && tw >= 14 && tw < 80) shadow({s.x, s.y - 1}, tw * .32f);
    drawArt(t, s.x - tw / 2, s.y - th, tint);
}

void View::drawObject(const Game& g, size_t i) {
    auto& o = g.map().objects[i];
    Vec2 pos = g.objectPosition(i);
    if (!visible(pos)) return;
    Vector2 s = screen(pos);
    if (o.type == "npc") {
        Vec2 to = g.player().pos - pos;
        int dir = to.len() < 40 ? direction8(to) : o.dir;
        bool big = o.sprite == "catfish" || o.sprite == "vault_warden" || o.sprite == "dragon_king" || o.sprite == "iron_horse" || o.sprite == "sea_general" || o.sprite == "bone_lady" || o.sprite == "ghost_admiral";
        shadow(s, big ? 12 : 6);
        drawCharacter(o.sprite, "idle", (int)(clock_ + i * 11) / 13 % 4, dir, s);
    } else if (o.type == "chest") {
        auto& t = res_.tex(g.objectChanged(i) ? "props/chest_open" : "props/chest_closed");
        shadow(s, 7);
        drawArt(t, s.x - 8, s.y - artH(t));
        if (!g.objectChanged(i) && clock_ / 6 % 12 == (int)i % 12) DrawRectangleV({s.x + 3, s.y - 9}, {2, 2}, pal::cream);
    } else if (!o.prop.empty()) {
        auto& t = res_.tex("props/" + o.prop);
        shadow({s.x, s.y - 1}, artW(t) * .32f);
        drawArt(t, s.x - artW(t) / 2, s.y - artH(t));
        if (o.type == "shrine" && clock_ % 14 == 0) sparks_.push_back({pos + Vec2{(float)GetRandomValue(-5, 5), -20}, {GetRandomValue(-10, 10) / 60.f, -.35f}, 50, 50, 2, -.002f, pal::grey});
    }
}

// Marks the ground under large attacks for their whole windup.
void View::drawWarnings(const Game& g, float alpha) {
    g.enemies().each([&](const Enemy& e) {
        if (e.state != Enemy::Attack) return;
        auto& a = *e.attack;
        bool gapWarn = a.retarget && e.t > a.windup && e.t <= a.windup + a.strike() && a.hitAt(e.t) < 0;
        bool winding = e.t <= a.windup || gapWarn, active = !winding && e.t <= a.windup + a.strike();
        Vec2 pos = at(e, alpha), aim = a.atTarget ? e.aimPoint : pos;
        Vector2 o = screen(aim + Vec2{0, -5});
        if (a.atTarget && active) {
            if (a.retarget) {   // falling spectral armory impact
                int sub = (e.t - a.windup - 1) % (a.active + a.gap);
                float k = (float)(sub + 1) / a.active;
                DrawCircleV(o, a.reach * (.4f + .6f * k), Fade(pal::gold, .45f * (1.2f - k)));
                DrawRing(o, a.reach * .65f, a.reach, 0, 360, 32, Fade(pal::jade, .85f * (1.1f - k)));
                DrawLineEx({o.x, o.y - 34}, {o.x, o.y + 4}, 4, pal::ink); DrawLineEx({o.x, o.y - 34}, {o.x, o.y + 4}, 2, pal::gold);
                return;
            }
            if (a.fx == "bone") {   // spectral bone/shadow summoning sigil
                float k = (float)(e.t - a.windup) / a.strike();
                float r = a.reach;
                DrawCircleV(o, r, Fade(pal::ink, .55f * (1.15f - k)));
                DrawRing(o, r * .72f, r, 0, 360, 36, Fade(pal::paper, .85f * (1.2f - k)));
                for (int q = 0; q < 6; q++) {
                    float ang = clock_ * .1f + q * PI_F / 3;
                    DrawLineEx({o.x + std::cos(ang) * r * .25f, o.y + std::sin(ang) * r * .25f},
                               {o.x + std::cos(ang) * r * .92f, o.y + std::sin(ang) * r * .92f}, 2, Fade(pal::cream, .75f * (1.2f - k)));
                }
                circle(o, r * (.45f + .55f * k), Fade(pal::white, .9f * (1.1f - k)));
                return;
            }
            float r = a.reach;
            DrawCircleV(o, r, Fade(pal::deepWater, .75f));
            for (int k = 0; k < 4; k++) for (int q = 0; q < 9; q++) {
                float ang = clock_ * .14f + k * PI_F / 2 + q * .28f, rr = r * (1 - q / 10.f);
                DrawCircleV({o.x + std::cos(ang) * rr, o.y + std::sin(ang) * rr}, 2.6f - q * .2f, Fade(pal::water, .9f));
            }
            circle(o, r, pal::water);
            return;
        }
        if (a.shape == AttackDef::Ring && active) {
            float k = (float)(e.t - a.windup) / a.strike();
            float r0 = a.innerReach, r1 = a.innerReach + (a.reach - a.innerReach) * std::min(1.f, k * 1.4f);
            Color body = a.fx == "snow" ? pal::white : pal::jade;
            Color rim = a.fx == "snow" ? pal::paper2 : pal::gold;
            DrawRing(o, r0, r1, 0, 360, 48, Fade(body, .55f * (1.2f - k)));
            DrawRing(o, std::max(r0, r1 - 12), r1, 0, 360, 48, Fade(rim, .85f * (1.2f - k)));
            if (a.fx == "snow") {
                for (int q = 0; q < 12; q++) {
                    float ang = clock_ * .09f + q * (2 * PI_F / 12), rr = r0 + (r1 - r0) * ((q % 3 + 1) / 3.5f);
                    DrawRectangleV({o.x + std::cos(ang) * rr - 1, o.y + std::sin(ang) * rr - 1}, {2.5f, 2.5f}, Fade(WHITE, .9f * (1.2f - k)));
                }
            }
            return;
        }
        if (a.shape == AttackDef::Cross && active) {
            float k = (float)(e.t - a.windup) / a.strike();
            float len = a.reach * std::min(1.f, .3f + k * 1.2f);
            for (int arm = 0; arm < 4; arm++) {
                float ang = std::atan2(e.facing.y, e.facing.x) + arm * PI_F / 2;
                Vector2 tip{o.x + std::cos(ang) * len, o.y + std::sin(ang) * len};
                DrawLineEx(o, tip, a.width * .8f, Fade(pal::jade, .55f * (1.2f - k)));
                DrawLineEx(o, tip, a.width * .32f, Fade(pal::white, .75f * (1.2f - k)));
            }
            return;
        }
        if (a.shape == AttackDef::Lanes && active) {   // broadside shot or spectral door-wind lanes
            Vec2 f = e.facing, n{-f.y, f.x};
            float k = (float)(e.t - a.windup) / a.strike();
            for (int i = 0; i < a.lanes; i++) {
                Vec2 from = n * ((i - (a.lanes - 1) / 2.f) * a.spacing), tip = from + f * (a.reach * k);
                if (a.fx == "bone") {
                    DrawLineEx({o.x + from.x, o.y + from.y}, {o.x + tip.x, o.y + tip.y}, a.width * .85f, Fade(pal::paper, .42f * (1.15f - k * .5f)));
                    DrawLineEx({o.x + from.x, o.y + from.y}, {o.x + tip.x, o.y + tip.y}, a.width * .34f, Fade(WHITE, .75f * (1.15f - k * .5f)));
                    Vector2 head{o.x + tip.x, o.y + tip.y};
                    DrawLineEx({head.x - n.x * (a.width * .45f), head.y - n.y * (a.width * .45f)},
                               {head.x + n.x * (a.width * .45f), head.y + n.y * (a.width * .45f)}, 3, Fade(pal::ink, .85f));
                    DrawLineEx({head.x - n.x * (a.width * .4f), head.y - n.y * (a.width * .4f)},
                               {head.x + n.x * (a.width * .4f), head.y + n.y * (a.width * .4f)}, 1.5f, pal::cream);
                } else {
                    DrawLineEx({o.x + from.x, o.y + from.y}, {o.x + tip.x, o.y + tip.y}, a.width * .7f, Fade(pal::water, .45f)); DrawLineEx({o.x + from.x, o.y + from.y}, {o.x + tip.x, o.y + tip.y}, a.width * .3f, Fade(pal::white, .5f));
                    DrawCircleV({o.x + tip.x, o.y + tip.y}, 8, pal::ink); DrawCircleV({o.x + tip.x - 2, o.y + tip.y - 2}, 3, pal::water);
                }
            }
            return;
        }
        if (!a.mark || !winding) return;
        float k = gapWarn ? (float)(((e.t - a.windup - 1) % (a.active + a.gap)) - a.active + 1) / std::max(1, a.gap) : (float)e.t / a.windup;
        Color fill = Fade(pal::red, .16f + .1f * k), full = Fade(pal::red, .34f), edge = Fade(pal::coral, clock_ / 4 % 2 && k > .7f ? 1.f : .75f);
        float mid = std::atan2(e.facing.y, e.facing.x) * 180 / PI_F;
        if (a.shape == AttackDef::Circle) {
            DrawCircleV(o, a.reach, fill); DrawCircleV(o, a.reach * k, full); circle(o, a.reach, edge);
            if (a.retarget) {   // falling spectral blade shadow descending onto target
                float drop = (1.f - k) * 72.f;
                DrawLineEx({o.x, o.y - drop - 28}, {o.x, o.y - drop}, 5, Fade(pal::ink, .6f + .4f * k));
                DrawLineEx({o.x, o.y - drop - 28}, {o.x, o.y - drop}, 3, Fade(pal::gold, .6f + .4f * k));
                DrawLineEx({o.x - 5, o.y - drop - 18}, {o.x + 5, o.y - drop - 18}, 2, Fade(pal::jade, .8f));
            }
        }
        else if (a.shape == AttackDef::Ring) {
            DrawRing(o, a.innerReach, a.reach, 0, 360, 48, fill);
            DrawRing(o, a.innerReach, a.innerReach + (a.reach - a.innerReach) * k, 0, 360, 48, full);
            circle(o, a.innerReach, edge); circle(o, a.reach, edge);
        }
        else if (a.shape == AttackDef::Cross) {
            for (int arm = 0; arm < 4; arm++) {
                float deg = mid + arm * 90.f, rad = deg * PI_F / 180;
                Vec2 f{std::cos(rad), std::sin(rad)}, n{-f.y, f.x}; float h = a.width / 2;
                DrawRectanglePro({o.x, o.y, a.reach, a.width}, {0, a.width / 2}, deg, fill);
                DrawRectanglePro({o.x, o.y, a.reach * k, a.width}, {0, a.width / 2}, deg, full);
                Vector2 c[4] = {{o.x + n.x * h, o.y + n.y * h}, {o.x + f.x * a.reach + n.x * h, o.y + f.y * a.reach + n.y * h},
                                {o.x + f.x * a.reach - n.x * h, o.y + f.y * a.reach - n.y * h}, {o.x - n.x * h, o.y - n.y * h}};
                for (int i = 0; i < 4; i++) stroke(c[i], c[(i + 1) % 4], edge);
            }
        }
        else if (a.shape == AttackDef::Arc) {
            DrawCircleSector(o, a.reach, mid - a.degrees / 2, mid + a.degrees / 2, 32, fill); DrawCircleSector(o, a.reach * k, mid - a.degrees / 2, mid + a.degrees / 2, 32, full);
            sector(o, a.reach, mid - a.degrees / 2, mid + a.degrees / 2, 32, edge);
        } else {
            float len = a.reach + a.lunge * a.active;
            Vec2 f = e.facing, n{-f.y, f.x}; float h = a.width / 2;
            Vector2 middle = o;
            int lanes = a.shape == AttackDef::Lanes ? a.lanes : 1;
            for (int q = 0; q < lanes; q++) {
            Vec2 off = n * ((q - (lanes - 1) / 2.f) * a.spacing);
            Vector2 o{middle.x + off.x, middle.y + off.y};
            DrawRectanglePro({o.x, o.y, len, a.width}, {0, a.width / 2}, mid, fill); DrawRectanglePro({o.x, o.y, len * k, a.width}, {0, a.width / 2}, mid, full);
            Vector2 c[4] = {{o.x + n.x * h, o.y + n.y * h}, {o.x + f.x * len + n.x * h, o.y + f.y * len + n.y * h}, {o.x + f.x * len - n.x * h, o.y + f.y * len - n.y * h}, {o.x - n.x * h, o.y - n.y * h}};
            for (int i = 0; i < 4; i++) stroke(c[i], c[(i + 1) % 4], edge);
            }
        }
    });
}

void View::drawLight(const Game& g, Vec2 player, RenderTexture2D& target) {
    float a = ambient_;
    if (a >= .99f) return;
    EndTextureMode();
    beginPicture(light_);
    ClearBackground({(unsigned char)(a * 200), (unsigned char)(a * 215), (unsigned char)(a * 255), 255});
    BeginBlendMode(BLEND_ADDITIVE);
    auto lamp = [&](Vec2 p, const char* size, float k) { auto& t = res_.tex(std::string("tiles/light_") + size); Vector2 s = screen(p); drawArt(t, s.x - artW(t) / 2, s.y - artH(t) / 2, Fade(WHITE, k)); };
    for (auto& p : g.map().props) {
        if (!visible(p.pos) || !g.test(p.conditions) || p.name.find("_dark") != std::string::npos) continue;
        float flicker = .85f + .1f * std::sin(clock_ * .13f + p.pos.x);
        if (p.name == "green_lantern" || p.name == "flagship_mast" || p.name == "abyssal_vent") lamp(p.pos + Vec2{0, p.name == "flagship_mast" ? -60.f : -18.f}, "spirit_l", flicker);
        else if (p.name == "pearl_lamp" || p.name == "jade_lantern" || p.name.find("lantern") != std::string::npos) lamp(p.pos + Vec2{0, -16}, "l", flicker);
        else if (p.name == "treasure_pile" || p.name == "vault_door") lamp(p.pos + Vec2{0, -14}, "s", .45f * flicker);
        else if (p.name == "dragon_throne") lamp(p.pos + Vec2{0, -28}, "l", .75f * flicker);
        if (p.name == "bronze_ding") lamp(p.pos + Vec2{0, -14}, "m", flicker);
    }
    for (size_t i = 0; i < g.map().objects.size(); i++) {
        auto& o = g.map().objects[i];
        if (!g.objectActive(i) || !visible(o.rect.centre())) continue;
        if (o.type == "shrine") lamp(g.objectPosition(i) + Vec2{0, -14}, "m", .9f);
        if (o.prop.rfind("iron_pillar", 0) == 0 || o.prop == "heart_pillar_lit" || o.prop == "sky_chart_stele" || o.prop == "empty_socket") lamp(g.objectPosition(i) + Vec2{0, -20}, "spirit_l", .7f);
    }
    lamp(player + Vec2{0, -8}, "l", .8f);
    EndBlendMode();
    EndTextureMode();
    beginPicture(target);
    BeginBlendMode(BLEND_MULTIPLIED);
    DrawTexturePro(light_.texture, {0, 0, (float)light_.texture.width, -(float)light_.texture.height}, {0, 0, VIEW_W, VIEW_H}, {0, 0}, 0, WHITE);
    EndBlendMode();
}

void View::drawBoxes(const Game& g) {
    auto& m = g.map();
    for (int y = std::max(0, (int)(cam_.y / 16)); y <= std::min(m.height - 1, (int)((cam_.y + VIEW_H) / 16)); y++)
        for (int x = std::max(0, (int)(cam_.x / 16)); x <= std::min(m.width - 1, (int)((cam_.x + VIEW_W) / 16)); x++) {
            Cell c = g.cell(x, y);
            if (c != Cell::Open) DrawRectangle((int)(x * 16 - cam_.x), (int)(y * 16 - cam_.y), 16, 16, Fade(c == Cell::Solid ? RED : BLUE, .25f));
        }
    auto body = [&](Vec2 p, float hw, float r, Color c) { Vector2 s = screen(p); DrawRectangleLines((int)(s.x - hw), (int)s.y - 6, (int)hw * 2, 6, WHITE); DrawCircleLinesV({s.x, s.y - 6}, r, c); };
    body(g.player().pos, 5, 5, g.player().invincible() ? SKYBLUE : GREEN);
    auto attack = [&](Vec2 p, Vec2 f, const AttackDef& a, Vec2 aim, bool on) {
        Vector2 o = screen((a.atTarget ? aim : p) + Vec2{0, -6});
        Color c = on ? RED : ORANGE; float mid = std::atan2(f.y, f.x) * 180 / PI_F;
        if (a.shape == AttackDef::Circle) DrawCircleLinesV(o, a.reach, c);
        if (a.shape == AttackDef::Ring) { DrawCircleLinesV(o, a.innerReach, c); DrawCircleLinesV(o, a.reach, c); }
        if (a.shape == AttackDef::Cross) for (int arm = 0; arm < 4; arm++) DrawRectanglePro({o.x, o.y, a.reach, a.width}, {0, a.width / 2}, mid + arm * 90.f, Fade(c, .4f));
        if (a.shape == AttackDef::Arc) DrawCircleSectorLines(o, a.reach, mid - a.degrees / 2, mid + a.degrees / 2, 20, c);
        if (a.shape == AttackDef::Lane) DrawRectanglePro({o.x, o.y, a.reach, a.width}, {0, a.width / 2}, mid, Fade(c, .4f));
        if (a.shape == AttackDef::Lanes) for (int i = 0; i < a.lanes; i++) { float k = (i - (a.lanes - 1) / 2.f) * a.spacing; DrawRectanglePro({o.x - f.y * k, o.y + f.x * k, a.reach, a.width}, {0, a.width / 2}, mid, Fade(c, .4f)); }
    };
    if (g.player().attack) attack(g.player().pos, g.player().facing, *g.player().attack, {}, g.player().attack->hitAt(g.player().t) >= 0);
    g.enemies().each([&](const Enemy& e) { if (e.state == Enemy::Dead) return; body(e.pos, e.def->halfWidth, e.def->radius, YELLOW); if (e.attack) attack(e.pos, e.facing, *e.attack, e.aimPoint, e.attack->hitAt(e.t) >= 0); });
    for (size_t i = 0; i < m.objects.size(); i++) if (g.objectActive(i)) { auto& r = m.objects[i].rect; Vector2 s = screen({r.x, r.y}); DrawRectangleLines((int)s.x, (int)s.y, (int)r.w, (int)r.h, Fade(PURPLE, .8f)); }
}

// ---------------------------------------------------------------- everything together

void View::draw(const Game& g, float alpha, RenderTexture2D& target) {
    auto& m = g.map();
    Vec2 player = between(playerBefore_, g.player().pos, alpha);
    Vec2 want = player + Vec2{0, -10};
    if (mapId_ != m.id || dist(want, look_) > 200) { mapId_ = m.id; look_ = want; }
    look_ += (want - look_) * std::min(1.f, GetFrameTime() * 9);
    float w = (float)m.width * TILE, h = (float)m.height * TILE;
    auto hold = [](float v, float size, float view) { return size <= view ? (size - view) / 2 : std::clamp(v - view / 2, 0.f, size - view); };
    cam_ = {snap(hold(look_.x, w, VIEW_W)), snap(hold(look_.y, h, VIEW_H))};
    if (shake_ > .4f) cam_ += Vec2{std::round((float)GetRandomValue(-100, 100) / 100 * shake_), std::round((float)GetRandomValue(-100, 100) / 100 * shake_)};

    ClearBackground(pal::ink);
    drawTiles(g);
    drawCurrents(g);
    drawClouds(g);
    drawLava(g);
    for (auto& p : m.props) if (p.flat && !p.overhead) drawProp(g, p, {-999, -999});
    drawWarnings(g, alpha);
    for (auto& e : effects_) {
        Vector2 s = screen(e.pos);
        DrawTexturePro(res_.tex(e.sheet), {(float)(e.t / e.ticks * e.cellW * ART), 0, (float)e.cellW * ART, (float)e.cellH * ART}, {s.x - e.pivot.x, s.y - e.pivot.y, (float)e.cellW, (float)e.cellH}, {0, 0}, 0, WHITE);
    }

    // characters and tall objects are drawn from back to front
    std::vector<Item> items;
    for (size_t i = 0; i < m.props.size(); i++) if (!m.props[i].flat && !m.props[i].overhead && visible(m.props[i].pos, 110)) items.push_back({m.props[i].pos.y, 0, (int)i});
    for (size_t i = 0; i < m.objects.size(); i++) if (g.objectActive(i) && m.objects[i].type != "cloud") items.push_back({g.objectPosition(i).y, 1, (int)i});
    std::vector<const Enemy*> foes;
    g.enemies().each([&](const Enemy& e) { if (visible(e.pos)) { items.push_back({e.state == Enemy::Dead ? e.pos.y - 10 : e.pos.y, 2, (int)foes.size()}); foes.push_back(&e); } });
    std::vector<const Pickup*> drops;
    g.pickups().each([&](const Pickup& k) { items.push_back({k.pos.y, 4, (int)drops.size()}); drops.push_back(&k); });
    items.push_back({player.y + .1f, 3, 0});
    if (auto* a = g.ally(); a && a->hp > 0 && visible(a->pos)) items.push_back({a->pos.y, 5, 0});
    std::stable_sort(items.begin(), items.end(), [](const Item& a, const Item& b) { return a.y < b.y; });
    for (auto& i : items) switch (i.kind) {
        case 0: drawProp(g, m.props[i.index], player); break;
        case 1: drawObject(g, (size_t)i.index); break;
        case 2: drawEnemy(g, *foes[i.index], at(*foes[i.index], alpha)); break;
        case 3: drawPlayer(g, player); break;
        case 5: {   // the player's ally, in a friendly tint
            auto* a = g.ally();
            Vector2 s = screen(a->pos);
            shadow(s, 6);
            std::string anim = a->moving ? "walk" : a->cooldown > a->def->every - 18 ? "attack" : "idle";
            int frame = anim == "walk" ? clock_ / 7 % 6 : anim == "attack" ? (a->def->every - a->cooldown) / 4 : clock_ / 12 % 4;
            drawCharacter(a->def->sprite, anim, frame, direction8(a->facing), s, a->flash > 4 ? pal::coral : Color{225, 255, 225, 255});
            break;
        }
        case 4: {
            auto& k = *drops[i.index];
            Vector2 s = screen(k.pos);
            float hop = k.t < 20 ? std::sin(k.t / 20.f * PI_F) * 12 : 1.5f * std::sin(clock_ * .1f);
            shadow(s, 4);
            if (k.item.empty()) { DrawCircleV({s.x, s.y - 4 - hop}, 3.5f, pal::ink); DrawCircleV({s.x, s.y - 4 - hop}, 2.5f, pal::white); DrawRectangle((int)s.x - 1, (int)(s.y - 6 - hop), 1, 1, WHITE); }
            else drawArt(res_.tex("icons/" + g.content().items.at(k.item).icon), s.x - 8, s.y - 15 - hop);
        }
    }
    g.projectiles().each([&](const Projectile& p) {
        Vec2 q = p.pos;
        for (auto& [hd, b] : shotsBefore_) if (hd == p.handle) q = between(b, p.pos, alpha);
        Vector2 s = screen(q);
        shadow(s, 3);
        if (p.attack->projectileSprite == "arrow") {
            DrawTexturePro(res_.tex("fx/arrow_sheet"), {0, 0, 16, 16}, {s.x, s.y - 8, 12, 12}, {6, 6}, std::atan2(p.vel.y, p.vel.x) * 180 / PI_F - 90, WHITE);
        } else if (p.attack->projectileSprite == "harpoon") {   // the chain leads back to whoever threw it
            Vector2 o = screen(p.from); Vec2 d = p.vel.norm();
            float len = dist(p.from, q);
            for (float k = 0; k < len; k += 5) DrawRectangle((int)(o.x + (s.x - o.x) * k / len), (int)(o.y - 8 + (s.y - o.y) * k / len), 2, 2, (int)(k / 5) % 2 ? pal::ink : pal::grey);
            Vector2 tail{s.x - d.x * 9, s.y - 8 - d.y * 9}, tip{s.x + d.x * 6, s.y - 8 + d.y * 6};
            DrawLineEx(tail, tip, 4, pal::ink); DrawLineEx(tail, {s.x + d.x, s.y - 8 + d.y}, 2, pal::ochre); DrawLineEx({s.x + d.x, s.y - 8 + d.y}, tip, 2, pal::white);
        } else if (p.attack->projectileSprite == "jade") {   // sharp spinning jade crystal dart
            Vec2 d = p.vel.norm(), n{-d.y, d.x};
            Vector2 tip{s.x + d.x * 7, s.y - 8 + d.y * 7}, tail{s.x - d.x * 6, s.y - 8 - d.y * 6};
            Vector2 l{s.x + n.x * 3.5f, s.y - 8 + n.y * 3.5f}, r{s.x - n.x * 3.5f, s.y - 8 - n.y * 3.5f};
            DrawLineEx(tail, tip, 6, pal::ink); DrawLineEx(l, r, 4, pal::ink);
            DrawTriangle(tip, l, tail, pal::jade); DrawTriangle(tip, tail, r, pal::deepJade);
            DrawCircleV({s.x + d.x * 2, s.y - 8 + d.y * 2}, 1.8f, pal::white);
        } else if (p.attack->projectileSprite == "petal") {   // fluttering pale blossom petals
            float ang = clock_ * .28f + p.handle.index;
            Vector2 d{std::cos(ang) * 4.5f, std::sin(ang) * 3.f};
            DrawLineEx({s.x - d.x, s.y - 8 - d.y}, {s.x + d.x, s.y - 8 + d.y}, 5, pal::ink);
            DrawLineEx({s.x - d.x * .85f, s.y - 8 - d.y * .85f}, {s.x + d.x * .85f, s.y - 8 + d.y * .85f}, 3, pal::coral);
            DrawCircleV({s.x + d.x * .35f, s.y - 8 + d.y * .35f}, 1.8f, pal::cream);
        } else if (p.attack->projectileSprite == "bolt") {   // a jagged spear of lightning, flickering as it flies
            Vec2 d = p.vel.norm(), n{-d.y, d.x};
            float j = (int)(clock_ * .5f + p.handle.index) % 2 ? 2.5f : -2.5f;
            Vector2 a{s.x - d.x * 10, s.y - 8 - d.y * 10}, b{s.x - d.x * 3 + n.x * j, s.y - 8 - d.y * 3 + n.y * j}, c{s.x + d.x * 3 - n.x * j, s.y - 8 + d.y * 3 - n.y * j}, e{s.x + d.x * 9, s.y - 8 + d.y * 9};
            for (auto [w, col] : {std::pair{5.f, pal::ink}, std::pair{3.f, pal::ochre}, std::pair{1.5f, pal::white}}) { DrawLineEx(a, b, w, col); DrawLineEx(b, c, w, col); DrawLineEx(c, e, w, col); }
        } else if (p.attack->projectileSprite == "ember") {   // a red paper lantern's coal, trailing sparks
            float f = std::sin(clock_ * .4f + p.handle.index) * .8f;
            DrawCircleV({s.x, s.y - 8}, 5.5f + f, pal::ink); DrawCircleV({s.x, s.y - 8}, 4.f + f, pal::red); DrawCircleV({s.x, s.y - 8}, 2.f, pal::ochre); DrawCircleV({s.x - 1, s.y - 9}, 1.f, pal::white);
        } else {
            DrawCircleV({s.x, s.y - 8}, 5, pal::deepWater); DrawCircleV({s.x, s.y - 8}, 3.6f, pal::water2); DrawCircleV({s.x - 1, s.y - 9}, 1.6f, pal::white);
        }
    });
    for (auto& p : m.props) if (p.overhead) drawProp(g, p, player);
    for (auto& s : sparks_) { Vector2 q = screen(s.pos); DrawRectangleV(q, {std::floor(s.size), std::floor(s.size)}, Fade(s.colour, std::min(1.f, s.life / s.max * 1.6f))); }
    drawLight(g, player, target);
    for (auto& n : numbers_) {
        Vector2 q = screen(n.pos);
        float width = MeasureTextEx(res_.small, n.text.c_str(), SMALL_SIZE, 0).x;
        for (auto [dx, dy] : {std::pair{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) DrawTextEx(res_.small, n.text.c_str(), {std::round(q.x - width / 2) + dx, std::round(q.y) + dy}, SMALL_SIZE, 0, Fade(pal::ink, std::min(1.f, n.life / 12)));
        DrawTextEx(res_.small, n.text.c_str(), {std::round(q.x - width / 2), std::round(q.y)}, SMALL_SIZE, 0, Fade(n.colour, std::min(1.f, n.life / 12)));
    }
    if (showBoxes) drawBoxes(g);
}

const Texture2D& View::minimap(const Game& g) {
    auto& m = g.map();
    std::string key = m.id;
    for (auto& l : m.layers) key += g.layerShown(l) ? "1" : "0";
    if (key == miniKey_) return mini_.texture;
    miniKey_ = key;
    BeginTextureMode(mini_);
    ClearBackground(BLANK);
    auto put = [&](int x, int y, Color c) { DrawRectangle(x * 2, 382 - y * 2, 2, 2, c); };   // drawn upside down, so it can be used as a plain texture
    for (auto& l : m.layers) if (g.layerShown(l)) for (int y = 0; y < m.height; y++) for (int x = 0; x < m.width; x++) {
        int id = l.tiles[(size_t)y * m.width + x];
        if (id >= 0) put(x, y, res_.tileColour(id));
    }
    for (auto& p : m.props) if (!p.flat && g.test(p.conditions)) {
        int x = (int)(p.pos.x / TILE), y = (int)(p.pos.y / TILE) - 1;
        if (p.kind == "building") DrawRectangle(x * 2 - 4, 382 - y * 2, 8, 5, pal::ink2);
        else if (p.kind == "wall") put(x, y, pal::paper);
        else if (p.name.rfind("coral", 0) == 0) put(x, y, p.name.find("white") != std::string::npos ? pal::white : pal::coral);
        else if (p.name.rfind("wreck", 0) == 0 || p.name == "deck_rail") DrawRectangle(x * 2 - (p.name == "deck_rail" ? 0 : 6), 382 - y * 2, p.name == "deck_rail" ? 2 : 13, p.name == "deck_rail" ? 2 : 4, pal::brown);
        else if (p.name.find("spire") != std::string::npos || p.name.find("rock") != std::string::npos || p.name.find("boulder") != std::string::npos) put(x, y, pal::grey);
        else if (p.name.find("tree") != std::string::npos || p.name.find("bamboo") != std::string::npos) put(x, y, {70, 96, 63, 255});
    }
    EndTextureMode();
    return mini_.texture;
}
