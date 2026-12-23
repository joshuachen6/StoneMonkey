#include "ui.h"
#include "rlgl.h"
#include <cmath>
#include <sstream>

using namespace sm;

static std::string replaceAll(std::string s, const std::string& a, const std::string& b) { for (size_t p = 0; (p = s.find(a, p)) != std::string::npos; p += b.size()) s.replace(p, a.size(), b); return s; }
static std::string num(float v) { return std::to_string((int)std::lround(v)); }

// ---- UTF-8 helpers for CJK wrapping, truncation and typewriter animation
static uint32_t nextUtf8(const std::string& s, size_t& i) {
    unsigned char b = (unsigned char)s[i];
    if ((b & 0x80) == 0) { i += 1; return b; }
    if ((b & 0xE0) == 0xC0 && i + 1 < s.size()) { uint32_t cp = ((b & 0x1F) << 6) | ((unsigned char)s[i + 1] & 0x3F); i += 2; return cp; }
    if ((b & 0xF0) == 0xE0 && i + 2 < s.size()) { uint32_t cp = ((b & 0x0F) << 12) | (((unsigned char)s[i + 1] & 0x3F) << 6) | ((unsigned char)s[i + 2] & 0x3F); i += 3; return cp; }
    if ((b & 0xF8) == 0xF0 && i + 3 < s.size()) { uint32_t cp = ((b & 0x07) << 18) | (((unsigned char)s[i + 1] & 0x3F) << 12) | (((unsigned char)s[i + 2] & 0x3F) << 6) | ((unsigned char)s[i + 3] & 0x3F); i += 4; return cp; }
    i += 1; return b;
}
static int utf8Len(const std::string& s) { int n = 0; for (size_t i = 0; i < s.size(); n++) nextUtf8(s, i); return n; }
static std::string utf8Prefix(const std::string& s, int maxCp) {
    if (maxCp <= 0) return {};
    size_t i = 0;
    for (int n = 0; n < maxCp && i < s.size(); n++) nextUtf8(s, i);
    return s.substr(0, i);
}
static void utf8PopBack(std::string& s) {
    while (!s.empty() && ((unsigned char)s.back() & 0xC0) == 0x80) s.pop_back();
    if (!s.empty()) s.pop_back();
}
static bool isCjk(uint32_t cp) {
    return (cp >= 0x2E80 && cp <= 0x9FFF) || (cp >= 0xF900 && cp <= 0xFAFF) || (cp >= 0xFF00 && cp <= 0xFFEF) || (cp >= 0x3000 && cp <= 0x303F);
}
static bool isClosingPunct(uint32_t cp) {
    switch (cp) {
        case 0x3001: case 0x3002: case 0x300B: case 0x3011: case 0xFF01: case 0xFF09: case 0xFF0C:
        case 0xFF1A: case 0xFF1B: case 0xFF1F: case 0x2019: case 0x201D: case 0x2014: case 0x2026:
        case 0x00B7: case '.': case ',': case '!': case '?': case ';': case ':': case ')': case ']': return true;
        default: return false;
    }
}
static bool isOpeningPunct(uint32_t cp) {
    switch (cp) {
        case 0x300A: case 0x3010: case 0xFF08: case 0x2018: case 0x201C: case '(': case '[': return true;
        default: return false;
    }
}

// ---------------------------------------------------------------- parts

void Ui::panel(Rectangle r, Skin skin) {
    const char* names[] = {"ui/window_parchment_9s", "ui/window_dark_9s", "ui/dialog_box", "ui/dialog_box_dark"};
    int m = (skin < Box ? 20 : 7) * ART;
    auto& t = res_.tex(names[skin]);
    NPatchInfo n{{0, 0, (float)t.width, (float)t.height}, m, m, m, m, NPATCH_NINE_PATCH};
    rlPushMatrix(); rlScalef(1.f / ART, 1.f / ART, 1);      // the corners keep the size of their pixels
    DrawTextureNPatch(t, n, {r.x * ART, r.y * ART, r.width * ART, r.height * ART}, {0, 0}, 0, WHITE);
    rlPopMatrix();
}

float Ui::width(const std::string& s, bool sm) const { return MeasureTextEx(sm ? res_.small : res_.body, s.c_str(), sm ? SMALL_SIZE : BODY_SIZE, 0).x; }

void Ui::text(const std::string& s, float x, float y, Color c, bool sm, int align) {
    if (align) x -= width(s, sm) * (align == 1 ? .5f : 1);
    DrawTextEx(sm ? res_.small : res_.body, s.c_str(), {std::round(x), std::round(y) - 2}, sm ? SMALL_SIZE : BODY_SIZE, 0, c);
}
void Ui::outlined(const std::string& s, float x, float y, Color c, bool sm, int align) {
    Color k = Fade(pal::ink, c.a / 255.f);
    for (auto [dx, dy] : {std::pair{1, 0}, {-1, 0}, {0, 1}, {0, -1}, {1, 1}}) text(s, x + dx, y + dy, k, sm, align);
    text(s, x, y, c, sm, align);
}

std::vector<std::string> Ui::wrap(const std::string& s, float w, bool sm) const {
    std::vector<std::string> out;
    struct Tok { std::string text; bool spaceBefore; };
    size_t pos = 0;
    while (pos <= s.size()) {
        size_t nl = s.find('\n', pos);
        std::string para = s.substr(pos, nl == std::string::npos ? std::string::npos : nl - pos);
        std::vector<Tok> toks;
        bool pendingSpace = false;
        std::string carryOpen;
        for (size_t i = 0; i < para.size();) {
            size_t start = i;
            uint32_t cp = nextUtf8(para, i);
            if (cp == ' ' || cp == '\t' || cp == '\r') { pendingSpace = true; continue; }
            if (isOpeningPunct(cp)) {
                if (carryOpen.empty() && !toks.empty() && pendingSpace) carryOpen = " ";
                carryOpen += para.substr(start, i - start);
                pendingSpace = false;
                continue;
            }
            std::string piece;
            bool sp = pendingSpace; pendingSpace = false;
            if (isCjk(cp)) {
                piece = para.substr(start, i - start);
            } else {
                while (i < para.size()) {
                    size_t peek = i;
                    uint32_t nc = nextUtf8(para, peek);
                    if (nc == ' ' || nc == '\t' || nc == '\r' || isCjk(nc) || isOpeningPunct(nc)) break;
                    i = peek;
                }
                piece = para.substr(start, i - start);
            }
            if (!carryOpen.empty()) {
                if (carryOpen[0] == ' ') { sp = true; carryOpen.erase(0, 1); }
                piece = carryOpen + piece;
                carryOpen.clear();
            }
            // Attach trailing closing punctuation (e.g. ，。？！”》) to the preceding token so it never starts a new line.
            if (isClosingPunct(cp) && !sp && !toks.empty()) { toks.back().text += piece; continue; }
            toks.push_back({piece, sp});
        }
        if (!carryOpen.empty()) {
            if (!toks.empty()) toks.back().text += carryOpen;
            else toks.push_back({carryOpen, false});
        }
        std::string line;
        for (auto& t : toks) {
            std::string next = line.empty() ? t.text : (t.spaceBefore ? line + " " + t.text : line + t.text);
            if (width(next, sm) > w && !line.empty()) { out.push_back(line); line = t.text; }
            else line = next;
        }
        if (!line.empty() || nl != std::string::npos) out.push_back(line);
        if (nl == std::string::npos) break;
        pos = nl + 1;
    }
    return out;
}

float Ui::paragraph(const std::string& s, float x, float y, float w, Color c, bool sm, int maxChars) {
    float step = sm ? 12 : 15;
    for (auto& l : wrap(s, w, sm)) {
        if (maxChars == 0) break;
        std::string part = maxChars < 0 ? l : utf8Prefix(l, maxChars);
        text(part, x, y, c, sm);
        if (maxChars > 0) maxChars = std::max(0, maxChars - utf8Len(l));
        y += step;
    }
    return y;
}

void Ui::bar(float x, float y, float w, float h, float v, float max, Color c, Color shade) {
    DrawRectangleRounded({x - 2, y - 2, w + 4, h + 4}, .5f, 4, pal::ink);
    DrawRectangleLinesEx({x - 1, y - 1, w + 2, h + 2}, 1, pal::brown);
    DrawRectangleRec({x, y, w, h}, pal::ink2);
    float k = max > 0 ? std::clamp(v / max, 0.f, 1.f) : 0;
    DrawRectangleRec({x, y, std::round(w * k), h}, shade);
    DrawRectangleRec({x, y, std::round(w * k), std::max(1.f, h - 2)}, c);
}

void Ui::icon(const std::string& name, float x, float y, float scale) { drawArt(res_.tex("icons/" + name), std::round(x), std::round(y), WHITE, scale); }

int Ui::list(const std::string& id, Rectangle r, const std::vector<Row>& rows, bool light, float rh) {
    int& at = cursors_[id];
    int n = (int)rows.size(), chosen = -1;
    if (!n) return -1;
    at = std::clamp(at, 0, n - 1);
    auto& nav = controls_.nav;
    int before = at;
    if (nav.down) at = (at + 1) % n;
    if (nav.up) at = (at + n - 1) % n;
    // The list scrolls only to keep the selected row in view, or when the wheel turns. Pointing at a row selects it without
    // scrolling, so the row under the mouse stays the row under the mouse.
    int fit = std::max(1, (int)(r.height / rh));
    int& first = firsts_[id];
    bool wheel = CheckCollisionPointRec(nav.mouse, r) && nav.wheel != 0;
    if (wheel) first -= (int)std::copysign(std::max(1.f, std::round(std::abs(nav.wheel))), nav.wheel);
    else if (at != before || at < first || at >= first + fit) first = std::clamp(first, at - fit + 1, at);
    first = std::clamp(first, 0, std::max(0, n - fit));
    if (wheel) at = std::clamp(at, first, std::min(n, first + fit) - 1);   // the selection comes along, or the next frame would scroll back to it
    for (int i = first; i < std::min(n, first + fit); i++) {
        Rectangle row{r.x, r.y + (i - first) * rh, r.width, rh};
        bool over = CheckCollisionPointRec(nav.mouse, row);
        if (over && (nav.moved || nav.wheel != 0)) at = i;
        if (over && nav.click) { at = i; chosen = i; }
        if (i == at) {
            DrawRectangleRec({row.x, row.y, row.width, row.height - 1}, Fade(pal::red, light ? .55f : .2f));
            drawArt(res_.tex("ui/select_arrow"), row.x + 3 + (clock_ / 20 % 2), row.y + rh / 2 - 3);
        }
        Color c = !rows[i].enabled ? (light ? pal::grey : Fade(pal::brown, .55f)) : light ? pal::paper : pal::ink;
        float x = row.x + 12, ty = row.y + (rh - 13) / 2;
        if (!rows[i].icon.empty()) { icon(rows[i].icon, x, row.y + (rh - 17) / 2); x += 20; }
        text(rows[i].text, x, ty, c);
        if (!rows[i].right.empty()) text(rows[i].right, row.x + row.width - 6, ty, rows[i].enabled ? rows[i].rightColour : c, false, 2);
    }
    if (n > fit) {
        float h = r.height * fit / n;
        DrawRectangleRec({r.x + r.width + 2, r.y, 2, r.height}, Fade(pal::brown, .3f));
        DrawRectangleRec({r.x + r.width + 2, r.y + (r.height - h) * first / std::max(1, n - fit), 2, h}, pal::red);
    }
    if (at != before) click("move");
    if (nav.confirm) chosen = at;
    if (chosen >= 0 && !rows[chosen].enabled) { click("denied"); return -1; }
    if (chosen >= 0) click("select");
    return chosen;
}

int Ui::tabs(float x, float y, const std::vector<std::string>& names, int current) {
    auto& nav = controls_.nav;
    int n = (int)names.size(), before = current;
    if (nav.tabLeft) current = (current + n - 1) % n;
    if (nav.tabRight) current = (current + 1) % n;
    for (int i = 0; i < n; i++) {
        float w = width(names[i]) + 22;
        Rectangle r{x, y, w, 19};
        if (CheckCollisionPointRec(nav.mouse, r) && nav.click) current = i;
        DrawRectangleRec({r.x, r.y, r.width, r.height}, pal::ink);
        DrawRectangleRec({r.x + 1, r.y + 1, r.width - 2, r.height - 1}, i == current ? pal::red : pal::brown);
        DrawRectangleRec({r.x + 2, r.y + 2, r.width - 4, 1}, i == current ? pal::gold : pal::grey);
        text(names[i], x + w / 2, y + 3, i == current ? pal::cream : pal::paper2, false, 1);
        x += w + 2;
    }
    if (current != before) { click("move"); nav.tabLeft = nav.tabRight = nav.confirm = nav.click = false; }   // E also means "choose" elsewhere
    return current;
}

void Ui::hints(const std::string& s) { outlined(s, VIEW_W / 2.f, VIEW_H - 13, pal::paper, true, 1); }

bool Ui::cancelled() {
    if (!controls_.nav.cancel) return false;
    controls_.nav.cancel = false;
    click("cancel");
    return true;
}

// ---------------------------------------------------------------- events

void Ui::onEvent(const Game& g, const Event& e) {
    content_ = &g.content();
    auto toast = [&](const std::string& t, Color c = pal::paper, const std::string& ic = "") {
        if (!toasts_.empty() && toasts_.back().text == t) { toasts_.back().life = 200; return; }
        toasts_.push_back({t, 220, c, ic});
        if (toasts_.size() > 5) toasts_.pop_front();
    };
    if (e.type == "message" || e.type == "denied") toast(T(e.id));
    else if (e.type == "error") toast(e.id, pal::coral);
    else if (e.type == "log") TraceLog(LOG_WARNING, "%s", e.id.c_str());
    else if (e.type == "item_gained") { auto& i = g.content().items.at(e.id); toast(T(i.name) + (e.value > 1 ? " ×" + num(e.value) : ""), pal::gold, i.icon); }
    else if (e.type == "level_up") toast(replaceAll(T("ui.level_up"), "{n}", num(e.value)), pal::gold, "status_focus");
    else if (e.type == "power_gained") toast(replaceAll(T("ui.power_gained"), "{name}", T(g.content().powers.at(e.id).name)), pal::gold, g.content().powers.at(e.id).icon);
    else if (e.type == "reputation_changed") toast(T(g.content().factions.at(e.id)) + (e.value >= 0 ? " +" : " ") + num(e.value), e.value >= 0 ? pal::jade : pal::coral);
    else if (e.type == "place_found") { if (auto* p = g.content().scroll.place(e.id)) toast(replaceAll(T("ui.place_found"), "{name}", T(p->name)), pal::jade, "manuals_map"); }
    else if (e.type == "pearls_gained" && e.value >= 10) toast(replaceAll(T("ui.pearls"), "{n}", num(e.value)), pal::white);
    else if (e.type == "location_entered") { for (auto& o : g.map().objects) if (o.id == e.id) { banner_ = T(o.text); bannerLife_ = 170; } }
    else if (e.type == "map_entered") { banner_ = T(g.map().name); bannerLife_ = 190; }
    else if (e.type == "quest_stage") { questFlash_ = 240; lastQuest_ = e.id.substr(0, e.id.find('.')); }
    else if (e.type == "rested") toast(T("ui.rested"), pal::jade);
    else if (e.type == "saved") savedLife_ = 90;
    else if (e.type == "dialogue_opened") {
        portrait_.clear(); shown_ = nullptr;   // the same line may be opened twice in a row
        for (size_t i = 0; i < g.map().objects.size(); i++) { auto& o = g.map().objects[i]; if (o.dialogue == e.id && !o.sprite.empty() && g.objectActive(i)) portrait_ = o.sprite; }
    }
}

void Ui::tick(const Game& g) {
    clock_++;
    for (auto& t : toasts_) t.life--;
    while (!toasts_.empty() && toasts_.front().life <= 0) toasts_.pop_front();
    if (bannerLife_ > 0 && g.mode() == Mode::Exploring) bannerLife_--;
    if (savedLife_ > 0) savedLife_--;
    if (questFlash_ > 0 && g.mode() == Mode::Exploring) questFlash_--;
    hpShown_ += (g.player().hp - hpShown_) * .08f;
    if (auto* b = g.boss()) bossShown_ += (b->hp - bossShown_) * .06f;
    static const float speed[] = {.5f, 1, 2, 999};
    typed_ += speed[settings_.textSpeed];
}

void Ui::draw(Game& g) {
    content_ = &g.content();
    Mode m = g.mode();
    if (m != lastMode_) { if (m == Mode::Pause) cursors_["pause"] = 0; if (m == Mode::Title) cursors_["title"] = 0; sub_ = None; error_.clear(); lastMode_ = m; }
    if (m != Mode::Title && g.has(Mode::Exploring) && m != Mode::Menu && m != Mode::Shop) hud(g);
    switch (m) {
        case Mode::Title: title(g); break;
        case Mode::Dialogue: dialogue(g); break;
        case Mode::Menu: menu(g); break;
        case Mode::Shop: shop(g); break;
        case Mode::Pause: if (g.has(Mode::Scroll)) scroll(g); pause(g); break;
        case Mode::Scroll: scroll(g); break;
        default: break;
    }
    if (m == Mode::Exploring || m == Mode::Scroll || m == Mode::Dialogue) toasts();
}

// ---------------------------------------------------------------- playing

void Ui::hud(const Game& g) {
    auto& p = g.player();
    auto& c = g.character();
    // vitals
    float hw = std::min(190.f, 60 + g.maxHealth() * .5f), sw = std::min(170.f, 40 + g.maxStamina() * .5f), qw = std::min(150.f, 20 + g.maxSpirit() * .8f);
    bar(12, 10, hw, 8, hpShown_, g.maxHealth(), pal::coral, pal::coral);
    float hk = std::clamp(p.hp / g.maxHealth(), 0.f, 1.f);
    DrawRectangleRec({12, 10, std::round(hw * hk), 8}, pal::darkRed); DrawRectangleRec({12, 10, std::round(hw * hk), 6}, pal::red);
    bar(12, 23, sw, 5, p.stamina, g.maxStamina(), pal::gold, pal::ochre);
    bar(12, 33, qw, 4, p.spiritPoints, g.maxSpirit(), pal::water, pal::water2);
    icon("food_immortal_peach", 10, 42); outlined(std::to_string(c.count("peach")), 28, 46, pal::paper);
    DrawCircle(49, 51, 5, pal::ink); DrawCircle(49, 51, 4, pal::white); DrawRectangle(47, 48, 2, 2, WHITE); outlined(std::to_string(c.pearls), 57, 46, pal::paper);
    outlined(replaceAll(T("ui.level"), "{n}", std::to_string(c.level)), 12, 61, c.points ? pal::gold : pal::paper2, true);
    float lw = width(replaceAll(T("ui.level"), "{n}", std::to_string(c.level)), true);
    DrawRectangleRec({17 + lw, 65, 42, 4}, pal::ink); DrawRectangleRec({18 + lw, 66, 40.f * c.essence / std::max(1, g.essenceForNext()), 2}, pal::jade);
    if (c.points) outlined(replaceAll(T("ui.points_waiting"), "{key}", controls_.label(settings_, ActMenu)), 12, 73, pal::gold, true);
    if (int w = g.warrant(); w > 0 && (g.map().sky || w >= 2)) {   // Heaven's warrant: one seal for each level, red when the guards will fight
        float y = c.points ? 85 : 73;
        outlined(T("ui.warrant"), 12, y, w >= 2 ? pal::coral : pal::paper2, true);
        float x = 17 + width(T("ui.warrant"), true);
        for (int i = 0; i < 3; i++) { DrawRectangleRec({x + i * 9.f, y + 1, 7, 7}, pal::ink); if (i < w) DrawRectangleRec({x + i * 9.f + 1, y + 2, 5, 5}, w >= 2 ? pal::red : pal::ochre); }
    }
    if (g.world().flag("reck.list") == 1 && g.mode() != Mode::Scroll) {   // the Underworld's list: the nights the monkeys have left
        float y = (c.points ? 85 : 73) + (g.warrant() > 0 && (g.map().sky || g.warrant() >= 2) ? 12 : 0);
        int left = std::max(0, 100 - g.world().flag("reck.nights"));
        outlined(replaceAll(T("ui.nights"), "{n}", std::to_string(left)), 12, y, left <= 20 ? pal::coral : pal::paper2, true);
    }

    // quest reminder
    std::string reminder = questFlash_ > 0 ? lastQuest_ : "";
    if (reminder.empty()) {   // the pinned quest while it is open, else the latest main quest
        auto open = openQuests(g);
        std::string pin = g.pinnedQuest();
        if (std::find(open.begin(), open.end(), pin) != open.end()) reminder = pin;
        else if (!open.empty()) reminder = open[0];
    }
    if (g.world().stages.count(reminder)) {
        auto& id = reminder;
        auto* q = g.content().quests.at(id).stage(g.world().stage(id));
        float x = VIEW_W - 192;
        float fade = questFlash_ > 0 ? 1 : g.inCombat() ? .25f : .85f;
        auto lines = wrap(T(q->text), 180, true);
        DrawRectangleRec({x - 6, 6, 192, 18.f + lines.size() * 11}, Fade(pal::ink, .55f * fade));
        DrawRectangleRec({x - 6, 6, 2, 18.f + lines.size() * 11}, Fade(questFlash_ > 0 && clock_ / 10 % 2 ? pal::gold : pal::red, fade));
        text(T(g.content().quests.at(id).name), x, 8, Fade(pal::gold, fade));
        for (size_t i = 0; i < lines.size(); i++) text(lines[i], x, 21 + i * 11.f, Fade(pal::paper, fade), true);
    }

    // boss
    if (auto* b = g.boss()) {
        if (bossShown_ < b->hp || bossShown_ > b->def->hp) bossShown_ = b->hp;
        float w = 300, x = (VIEW_W - w) / 2, y = VIEW_H - 24;
        outlined(T(b->def->name), VIEW_W / 2.f, y - 17, pal::paper, false, 1);
        bar(x, y, w, 7, bossShown_, b->def->hp, pal::coral, pal::coral);
        float k = std::max(0.f, b->hp / b->def->hp);
        DrawRectangleRec({x, y, std::round(w * k), 7}, pal::darkRed); DrawRectangleRec({x, y, std::round(w * k), 5}, pal::red);
        for (float ph : b->def->phases) DrawRectangleRec({x + w * ph, y - 1, 1, 9}, pal::gold);
    }

    // what the interact button would do
    int t = g.interactTarget();
    if (g.mode() == Mode::Exploring && t >= 0) {
        auto& o = g.map().objects[t];
        const char* verb = o.type == "npc" ? "ui.talk" : o.type == "shrine" ? "ui.rest" : o.type == "chest" ? "ui.open" : o.type == "gap" ? "ui.cross" : "ui.look";
        std::string s = "[" + controls_.label(settings_, ActInteract) + "] " + T(verb);
        float w = width(s) + 16, y = g.boss() ? VIEW_H - 66.f : VIEW_H - 34.f;
        DrawRectangleRounded({VIEW_W / 2.f - w / 2, y, w, 18}, .4f, 4, Fade(pal::ink, .8f));
        text(s, VIEW_W / 2.f, y + 3, pal::cream, false, 1);
    }
    if (g.world().powers.count("growing_staff")) {
        bool ready = p.spiritPoints >= 25;
        icon("status_rage", 12, VIEW_H - 28); if (!ready) DrawRectangle(12, VIEW_H - 28, 16, 16, Fade(pal::ink, .65f));
        outlined(controls_.label(settings_, ActPower), 32, VIEW_H - 25, ready ? pal::cream : pal::grey, true);
    }

    if (bannerLife_ > 0 && g.mode() == Mode::Exploring) {
        float a = std::min({1.f, bannerLife_ / 40.f, (190 - bannerLife_) / 25.f + .1f});
        float w = MeasureTextEx(res_.body, banner_.c_str(), BODY_SIZE * 2, 0).x;
        Vector2 pos{std::round((VIEW_W - w) / 2), 80};
        DrawRectangleGradientH((int)(VIEW_W / 2 - w / 2 - 50), 80, (int)(w / 2 + 50), 32, Fade(pal::ink, 0), Fade(pal::ink, .6f * a));
        DrawRectangleGradientH(VIEW_W / 2, 80, (int)(w / 2 + 50), 32, Fade(pal::ink, .6f * a), Fade(pal::ink, 0));
        DrawTextEx(res_.body, banner_.c_str(), {pos.x + 1, pos.y + 1}, BODY_SIZE * 2, 0, Fade(pal::ink, a)); DrawTextEx(res_.body, banner_.c_str(), pos, BODY_SIZE * 2, 0, Fade(pal::gold, a));
    }
    if (savedLife_ > 0) outlined(T("ui.saved"), VIEW_W - 10, VIEW_H - 16, Fade(pal::paper, std::min(1.f, savedLife_ / 30.f)), true, 2);
    if (p.state == Player::Dead) {
        float a = std::min(1.f, p.t / 70.f);
        DrawRectangle(0, 0, VIEW_W, VIEW_H, Fade(pal::ink, .75f * a));
        std::string s = T("ui.you_fell");
        float w = MeasureTextEx(res_.body, s.c_str(), BODY_SIZE * 2, 0).x;
        DrawTextEx(res_.body, s.c_str(), {std::round((VIEW_W - w) / 2), 150}, BODY_SIZE * 2, 0, Fade(pal::coral, a));
        text(T("ui.you_fell_note"), VIEW_W / 2.f, 184, Fade(pal::paper, a), false, 1);
    }
}

void Ui::toasts() {
    float y = 92;
    for (auto& t : toasts_) {
        float a = std::min(1.f, t.life / 40.f), w = width(t.text) + 14 + (t.icon.empty() ? 0 : 18);
        DrawRectangleRec({8, y, w, 17}, Fade(pal::ink, .72f * a)); DrawRectangleRec({8, y, 2, 17}, Fade(t.colour, a));
        float x = 15;
        if (!t.icon.empty()) { drawArt(res_.tex("icons/" + t.icon), x - 2, y, Fade(WHITE, a)); x += 18; }
        text(t.text, x, y + 3, Fade(t.colour, a));
        y += 19;
    }
}

void Ui::dialogue(Game& g) {
    auto* n = g.dialogueNode();
    if (!n) return;
    if (n != shown_) { shown_ = n; typed_ = 0; cursors_["dialogue"] = 0; }
    bool narrator = n->speaker.empty();
    const std::string& body = T(n->text);
    bool done = typed_ >= (float)utf8Len(body);
    if (!done && clock_ % 5 == 0 && settings_.textSpeed < 3) res_.play("talk", .6f, narrator ? .8f : .9f + (float)(n->speaker.size() % 5) * .08f);

    auto cs = g.choices();
    float bw = 452, bx = (VIEW_W - bw) / 2;
    std::vector<std::vector<std::string>> options;
    float ch = 0;
    for (auto& c : cs) { options.push_back(wrap(T(c.choice->text) + (c.enabled || c.choice->locked.empty() ? "" : "  (" + T(c.choice->locked) + ")"), bw - 62)); ch += 15 * options.back().size() + 3; }
    float tw = narrator || portrait_.empty() ? bw - 32 : bw - 92;
    float th = 15.f * wrap(body, tw).size();
    float h = std::max(portrait_.empty() || narrator ? 0.f : 58.f, th) + 26 + (cs.empty() || !done ? 0 : ch + 6);
    float by = VIEW_H - h - 12;
    panel({bx, by, bw, h}, Box);
    float tx = bx + 16;
    if (!narrator) {
        std::string name = T(n->speaker);
        float w = width(name) + 24;
        panel({bx + 12, by - 13, w, 20}, DarkBox);
        text(name, bx + 12 + w / 2, by - 9, pal::gold, false, 1);
        if (!portrait_.empty()) {
            DrawRectangleRec({bx + 14, by + 12, 54, 54}, pal::ink); DrawRectangleRec({bx + 15, by + 13, 52, 52}, pal::slate);
            auto& s = res_.sheet(portrait_, "idle");
            float size = 52 * ART / 3.f, x0 = std::round(s.foot.x - size / 2), y0 = std::max(0.f, s.foot.y - (s.cell > 60 ? 56 : 38));      // three times as large as in the world
            DrawTexturePro(s.tex, {(clock_ / 14 % 4) * (float)s.cell + x0, y0, size, size}, {bx + 15, by + 13, 52, 52}, {0, 0}, 0, WHITE);
            tx = bx + 78;
        }
    }
    paragraph(body, tx, by + 14, tw, pal::ink, false, std::max(1, (int)typed_));

    auto& nav = controls_.nav;
    if (!done) { if (nav.confirm || nav.click || nav.cancel) typed_ = 1e6f; return; }
    if (cs.empty()) {
        if (clock_ / 18 % 2) DrawTriangle({bx + bw - 22, by + h - 14}, {bx + bw - 18, by + h - 9}, {bx + bw - 14, by + h - 14}, pal::red);
        if (nav.confirm || nav.click || nav.cancel) { click("select"); g.choose(0); }
        return;
    }
    int& at = cursors_["dialogue"];
    int count = (int)cs.size(), before = at, chosen = -1;
    at = std::clamp(at, 0, count - 1);
    if (nav.down) at = (at + 1) % count;
    if (nav.up) at = (at + count - 1) % count;
    float y = by + h - ch - 8;
    for (int i = 0; i < count; i++) {
        float rh = 15.f * options[i].size() + 2;
        Rectangle r{bx + 12, y, bw - 24, rh};
        bool over = CheckCollisionPointRec(nav.mouse, r);
        if (over && nav.moved) at = i;
        if (over && nav.click) chosen = at = i;
        if (i == at) { DrawRectangleRec(r, Fade(pal::red, .18f)); drawArt(res_.tex("ui/select_arrow"), r.x + 4 + clock_ / 20 % 2, r.y + 6); }
        for (size_t l = 0; l < options[i].size(); l++) text(options[i][l], r.x + 16, y + 2 + l * 15.f, cs[i].enabled ? (i == at ? pal::darkRed : pal::ink) : pal::grey);
        y += rh + 1;
    }
    if (at != before) click("move");
    if (nav.confirm) chosen = at;
    if (chosen >= 0) { if (cs[chosen].enabled) { click("select"); g.choose(chosen); } else click("denied"); }
}

// ---------------------------------------------------------------- menu

std::string Ui::itemStats(const ItemDef& d, int up) const {
    auto two = [](float v) { char b[16]; std::snprintf(b, sizeof b, "%.2f", v); return std::string(b); };
    std::string s;
    auto add = [&](const std::string& t) { if (!t.empty()) s += (s.empty() ? "" : " · ") + t; };
    if (d.kind == "weapon") add(replaceAll(T("ui.stat_weapon"), "{n}", two(d.multiplier + Game::UPGRADE_MULTIPLIER * up)));
    if (d.kind == "weapon" && !d.trait.empty()) add(T("trait." + d.trait));
    if (d.kind == "armor") add(replaceAll(T("ui.stat_armor"), "{n}", num(d.defense + Game::UPGRADE_DEFENSE * up)));
    if (d.kind != "armor" && d.defense > 0) add("+" + num(d.defense) + " " + T("ui.defense"));
    if (d.health > 0) add("+" + num(d.health) + " " + T("ui.health"));
    if (d.stamina > 0) add("+" + num(d.stamina) + " " + T("ui.stamina"));
    if (d.spirit > 0) add("+" + num(d.spirit) + " " + T("ui.spirit"));
    if (d.damageBonus > 0) add("+" + num(d.damageBonus * 100) + "% " + T("ui.damage_bonus"));
    if (d.staminaRegen > 0) add("+" + num(d.staminaRegen * 100) + "% " + T("ui.stamina_regen"));
    if (d.killSpirit > 0) add("+" + num(d.killSpirit) + " " + T("ui.kill_spirit"));
    if (d.killStamina > 0) add("+" + num(d.killStamina) + " " + T("ui.kill_stamina"));
    if (d.dodgeSaving > 0) add("-" + num(d.dodgeSaving * 100) + "% " + T("ui.dodge_cost"));
    if (d.essenceBonus > 0) add("+" + num(d.essenceBonus * 100) + "% " + T("ui.essence_bonus"));
    if (d.currentResist > 0) add("-" + num(d.currentResist * 100) + "% " + T("ui.current"));
    return s;
}

// Every number an item card can compare, by the text key that names it (task 14: comparison with what is worn).
std::vector<std::pair<std::string, float>> Ui::statValues(const ItemDef& d, int up) const {
    std::vector<std::pair<std::string, float>> v;
    auto add = [&](const char* k, float x) { if (std::abs(x) > 1e-4f) v.push_back({k, x}); };
    if (d.kind == "weapon") add("ui.multiplier", d.multiplier + Game::UPGRADE_MULTIPLIER * up);
    add("ui.defense", d.defense + (d.kind == "armor" ? Game::UPGRADE_DEFENSE * up : 0));
    add("ui.health", d.health); add("ui.stamina", d.stamina); add("ui.spirit", d.spirit);
    add("ui.damage_bonus", d.damageBonus * 100); add("ui.stamina_regen", d.staminaRegen * 100);
    add("ui.kill_spirit", d.killSpirit); add("ui.kill_stamina", d.killStamina); add("ui.dodge_cost", d.dodgeSaving * -100);
    add("ui.essence_bonus", d.essenceBonus * 100); add("ui.current", d.currentResist * -100);
    return v;
}

void Ui::itemCard(const Game& g, const std::string& id, Rectangle r) {
    auto it = g.content().items.find(id);
    if (it == g.content().items.end()) return;
    auto& d = it->second;
    auto* s = g.character().find(id);
    DrawRectangleRec({r.x, r.y, 40, 40}, pal::brown); DrawRectangleRec({r.x + 2, r.y + 2, 36, 36}, pal::paper2);
    icon(d.icon, r.x + 4, r.y + 4, 2);
    text(T(d.name) + (s && s->upgrade ? " +" + std::to_string(s->upgrade) : ""), r.x + 48, r.y + 3, pal::darkRed);
    std::string stats = itemStats(d, s ? s->upgrade : 0);
    text(stats.empty() ? T("ui.kind_" + d.kind) : stats, r.x + 48, r.y + 20, pal::brown);
    float y = r.y + 48;
    if (d.equippable()) {   // what changes against what is worn in the same place: jade for better, coral for worse
        auto& c = g.character();
        std::string worn = d.kind == "weapon" ? c.weapon : d.kind == "armor" ? c.armor : c.charm[0].empty() || c.charm[1].empty() ? "" : c.charm[0];
        bool on = worn == id || c.charm[0] == id || c.charm[1] == id;
        if (!on) {
            auto wi = g.content().items.find(worn);
            const ItemDef* w = wi == g.content().items.end() ? nullptr : &wi->second;
            auto* ws = w ? c.find(worn) : nullptr;
            auto mine = statValues(d, s ? s->upgrade : 0), theirs = w ? statValues(*w, ws ? ws->upgrade : 0) : decltype(mine){};
            std::vector<std::pair<std::string, Color>> parts;
            auto two = [](float v) { char b[16]; std::snprintf(b, sizeof b, "%+.2f", v); return std::string(b); };
            auto find = [](auto& v, const std::string& k) { for (auto& [a, b] : v) if (a == k) return b; return 0.f; };
            std::vector<std::string> keys;
            for (auto& [k, v] : mine) keys.push_back(k);
            for (auto& [k, v] : theirs) if (std::find(keys.begin(), keys.end(), k) == keys.end()) keys.push_back(k);
            for (auto& k : keys) {
                float dv = find(mine, k) - find(theirs, k);
                if (std::abs(dv) < 1e-4f) continue;
                bool better = k == "ui.dodge_cost" ? dv < 0 : dv > 0;   // a dodge cost is shown as a saving
                std::string n = k == "ui.multiplier" ? two(dv) : (dv > 0 ? "+" : "") + num(dv) + (k == "ui.damage_bonus" || k == "ui.stamina_regen" || k == "ui.dodge_cost" || k == "ui.essence_bonus" || k == "ui.current" ? "%" : "");
                parts.push_back({n + " " + T(k), better ? pal::deepJade : pal::red});
            }
            std::string mt = d.kind == "weapon" ? d.trait : "", wt = w && w->kind == "weapon" ? w->trait : "";
            if (mt != wt) {
                if (!wt.empty()) parts.push_back({replaceAll(T("ui.trait_lost"), "{trait}", T("trait." + wt)), pal::red});
                if (!mt.empty()) parts.push_back({replaceAll(T("ui.trait_gained"), "{trait}", T("trait." + mt)), pal::deepJade});
            }
            if (!parts.empty()) {
                std::string head = w ? replaceAll(T("ui.compare"), "{item}", T(w->name)) : T("ui.compare_none");
                text(head, r.x, y, pal::brown, true);
                float x = r.x + width(head, true) + 6;
                for (size_t i = 0; i < parts.size(); i++) {
                    std::string t = parts[i].first + (i + 1 < parts.size() ? "," : "");
                    if (x + width(t, true) > r.x + r.width) { x = r.x; y += 11; }
                    text(t, x, y, parts[i].second, true);
                    x += width(t, true) + 5;
                }
                y += 15;
            }
        }
    }
    if (d.kind == "weapon" && !d.trait.empty()) {   // what the staff's trait does, above its description
        text(T("trait." + d.trait + ".text"), r.x, y, pal::darkRed);
        paragraph(T(d.text), r.x, y + 16, r.width);
    } else paragraph(T(d.text), r.x, y + 2, r.width);
}

void Ui::menu(Game& g) {
    DrawRectangle(0, 0, VIEW_W, VIEW_H, Fade(pal::ink, .55f));
    Rectangle w{70, 36, 500, 288};
    menuTab_ = tabs(w.x + 24, w.y - 18, {T("ui.tab_character"), T("ui.tab_items"), T("ui.tab_quest"), T("ui.tab_map")}, menuTab_);
    panel(w);
    Rectangle in{w.x + 24, w.y + 22, w.width - 48, w.height - 44};
    if (menuTab_ == 0) characterTab(g, in);
    if (menuTab_ == 1) itemsTab(g, in);
    if (menuTab_ == 2) questTab(g, in);
    if (menuTab_ == 3) mapTab(g, in);
    hints(controls_.usingPad ? T("ui.hint_menu_pad") : T("ui.hint_menu"));
    if (cancelled()) g.closeTop();
}

void Ui::characterTab(Game& g, Rectangle r) {
    auto& c = g.character();
    DrawRectangleRec({r.x, r.y, 84, 96}, pal::brown); DrawRectangleRec({r.x + 2, r.y + 2, 80, 92}, pal::paper2);
    view_.drawCharacter("stone_monkey", "idle", clock_ / 12 % 4, 0, {r.x + 42, r.y + 86}, WHITE, 4);
    text(replaceAll(T("ui.level"), "{n}", std::to_string(c.level)), r.x, r.y + 104, pal::darkRed);
    text(T("ui.essence"), r.x, r.y + 122, pal::brown, true);
    bar(r.x + 2, r.y + 136, 80, 4, (float)c.essence, (float)g.essenceForNext(), pal::jade, pal::deepJade);
    text(std::to_string(c.essence) + " / " + std::to_string(g.essenceForNext()), r.x, r.y + 145, pal::brown, true);

    float x = r.x + 104;
    text(c.points ? replaceAll(T("ui.points"), "{n}", std::to_string(c.points)) : T("ui.no_points"), x, r.y, c.points ? pal::darkRed : pal::brown);
    static const char* ids[] = {"vitality", "endurance", "strength", "spirit"};
    std::vector<Row> rows;
    for (auto id : ids) rows.push_back({T(std::string("ui.stat_") + id), std::to_string(c.statValue(id)) + (c.points ? "  +" : ""), c.points > 0, "", pal::darkRed});
    int pick = list("stats", {x - 8, r.y + 20, 180, 72}, rows, false, 18);
    if (pick >= 0 && g.spendPoint(ids[pick])) click("level_up");
    paragraph(T(std::string("ui.about_") + ids[std::clamp(cursors_["stats"], 0, 3)]), x + 184, r.y + 24, 160, pal::brown, true);

    float y = r.y + 104;
    auto line = [&](const char* key, const std::string& v) { text(T(key), x, y, pal::brown); text(v, x + 164, y, pal::ink, false, 2); y += 16; };
    line("ui.health", num(g.player().hp) + " / " + num(g.maxHealth()));
    line("ui.stamina", num(g.maxStamina()));
    line("ui.spirit", num(g.player().spiritPoints) + " / " + num(g.maxSpirit()));
    line("ui.light_damage", num(Game::damage(g.content().attacks.at("player_light").damage, g.weaponMultiplier() * (1 + g.charms(&ItemDef::damageBonus)), c.strength, 0)));
    line("ui.defense", num(g.defense()));
    y = r.y + 104; x += 184;
    text(T("ui.reputation"), x, y, pal::darkRed); y += 16;
    for (auto& [id, name] : g.content().factions) {
        int v = g.world().rep(id);
        text(T(name), x, y, pal::brown, true);
        DrawRectangleRec({x + 78, y + 4, 62, 3}, pal::paper2); DrawRectangleRec({x + 109, y + 2, 1, 7}, pal::brown);
        float w = 31.f * std::abs(v) / 100; DrawRectangleRec({v < 0 ? x + 109 - w : x + 109, y + 4, w, 3}, v < 0 ? pal::red : pal::deepJade);
        text(std::to_string(v), x + 164, y, pal::ink, true, 2);
        y += 13;
    }
}

void Ui::itemsTab(Game& g, Rectangle r) {
    auto& c = g.character();
    std::vector<std::string> ids;
    std::vector<Row> rows;
    for (const char* kind : {"weapon", "armor", "charm", "blessing", "consumable", "ore", "key"})
        for (auto& s : c.items) {
            auto& d = g.content().items.at(s.id);
            if (d.kind != kind) continue;
            bool on = c.weapon == s.id || c.armor == s.id || c.charm[0] == s.id || c.charm[1] == s.id;
            ids.push_back(s.id);
            std::string slot = c.charm[0] == s.id ? "[1] " : c.charm[1] == s.id ? "[2] " : "";
            rows.push_back({T(d.name) + (s.upgrade ? " +" + std::to_string(s.upgrade) : ""), on ? slot + T("ui.equipped") : s.count > 1 ? "×" + std::to_string(s.count) : "", true, d.icon});
        }
    if (!charmPick_.empty()) {   // both charm slots full: the player chooses which charm makes room
        Rectangle p{r.x + 248, r.y + r.height - 78, r.width - 248, 62};
        DrawRectangleRec(p, pal::paper2); DrawRectangleLinesEx(p, 1, pal::brown);
        text(T("ui.which_charm"), p.x + 6, p.y + 4, pal::darkRed, true);
        std::vector<Row> two;
        for (int k = 0; k < 2; k++) two.push_back({replaceAll(replaceAll(T("ui.replace_charm"), "{n}", std::to_string(k + 1)), "{item}", T(g.content().items.at(c.charm[k]).name)), ""});
        int k = list("charm_pick", {p.x + 2, p.y + 18, p.width - 4, 40}, two, true, 18);
        if (k >= 0) { g.equip(charmPick_, k); charmPick_.clear(); click("select"); }
        if (cancelled()) charmPick_.clear();
        return;
    }
    int pick = list("items", {r.x - 6, r.y, 230, r.height - 16}, rows, false, 19);
    if (pick >= 0) {
        auto& d = g.content().items.at(ids[pick]);
        if (c.charm[0] == d.id || c.charm[1] == d.id) g.unequip(d.id);
        else if (d.kind == "charm" && !c.charm[0].empty() && !c.charm[1].empty()) { charmPick_ = d.id; cursors_["charm_pick"] = 0; }
        else if (d.equippable()) g.equip(d.id, 0);
        else click("denied");
    }
    if (!ids.empty()) itemCard(g, ids[std::clamp(cursors_["items"], 0, (int)ids.size() - 1)], {r.x + 248, r.y, r.width - 248, r.height});
    text(T("ui.charm_note"), r.x + 248, r.y + r.height - 12, pal::brown, true);
}

// Unfinished quests: the main story first, and within it the latest act first, so that the reminder points onward
// rather than back at an old loose end.
std::vector<std::string> Ui::openQuests(const Game& g) const {
    std::vector<std::string> out;
    for (bool wanted : {true, false}) {
        size_t from = out.size();
        for (auto& [id, stage] : g.world().stages) {
            auto& q = g.content().quests.at(id);
            auto* s = q.stage(stage);
            if (q.main == wanted && s && !s->end) out.push_back(id);
        }
        std::stable_sort(out.begin() + from, out.end(), [&](auto& a, auto& b) { return g.content().quests.at(a).act > g.content().quests.at(b).act; });
    }
    return out;
}

void Ui::questTab(Game& g, Rectangle r) {
    const float listW = 200;
    auto fit = [&](std::string s, const std::string& right) {   // a long name is cut short rather than run into its status
        float room = listW - 24 - (right.empty() ? 0 : width(right) + 8);
        if (width(s) <= room) return s;
        while (!s.empty() && width(s + "..") > room) utf8PopBack(s);
        while (!s.empty() && s.back() == ' ') s.pop_back();
        return s + "..";
    };
    // the powers sit under the list; they take the room their text needs
    float powersH = 54;
    if (!g.world().powers.empty()) {
        powersH = 6;
        for (auto& id : g.world().powers) powersH += 21 + 12.f * wrap(T(g.content().powers.at(id).text), r.width - 22, true).size();
        powersH = std::max(54.f, powersH);
    }
    std::vector<std::string> ids = openQuests(g);
    std::vector<Row> rows;
    for (auto& id : ids) {
        auto& q = g.content().quests.at(id);
        std::string mark = id == g.pinnedQuest() ? T("ui.pinned") : q.main ? "*" : "";
        rows.push_back({fit(T(q.name), mark), mark, true, "", pal::darkRed});
    }
    for (auto& [id, stage] : g.world().stages) {
        auto& q = g.content().quests.at(id);
        if (!q.stage(stage)->end) continue;
        ids.push_back(id);
        rows.push_back({fit(T(q.name), T("ui.done")), T("ui.done"), true, "", pal::deepJade});
    }
    if (ids.empty()) {
        text(T("ui.no_quests"), r.x, r.y, pal::brown);
    } else {
        size_t open = openQuests(g).size();
        int chosen = list("quests", {r.x - 6, r.y, listW, r.height - powersH - 8}, rows, false, 18);
        if (chosen >= 0 && (size_t)chosen < open) { g.pinQuest(ids[chosen] == g.pinnedQuest() ? "" : ids[chosen]); click("select"); }
        const std::string& sel = ids[std::clamp(cursors_["quests"], 0, (int)ids.size() - 1)];
        auto& q = g.content().quests.at(sel);
        auto* st = q.stage(g.world().stage(sel));
        float dx = r.x + listW + 14, dw = r.width - listW - 14;
        DrawRectangleRec({r.x + listW + 5, r.y, 1, r.height - powersH - 6}, Fade(pal::brown, .35f));
        text(T(q.name), dx, r.y, pal::darkRed);
        if (st && st->end) text(T("ui.done"), dx + dw, r.y, pal::deepJade, true, 2);
        float y = paragraph(st ? T(st->text) : "", dx, r.y + 18, dw, pal::ink) + 8;

        struct Clue { const char* quest; const char* flag; const char* stop; const char* key; };
        static const Clue clues[] = {
            {"stolen_river", "river.heard_of_promise", "river.catfish.outcome", "ui.clue_promise"},
            {"stolen_river", "river.heard_of_seal", "river.catfish.outcome", "ui.clue_seal"},
            {"stolen_river", "river.fisher.favor", "river.catfish.outcome", "ui.clue_fisher"},
            {"pearl_tax", "sea.tax.doubled", "sea.tax.outcome", "ui.clue_tax_ledger"},
            {"pearl_tax", "sea.fleet.roll_read", "sea.fleet.outcome", "ui.clue_muster_roll"},
            {"sea_throne", "sea.trench.sluice_found", "sea.steadied", "ui.clue_trench_sluice"},
            {"sea_throne", "sea.palace.favor", "sea.steadied", "ui.clue_palace_favor"},
            {"empty_granary", "plain.ledger_seen", "plain.grain.outcome", "ui.clue_granary_ledger"},
            {"empty_granary", "sky.rain_receipts", "", "ui.clue_rain_receipts"},
            {"three_faces", "ridge.saw_third_door", "ridge.faces.outcome", "ui.clue_third_door"},
            {"three_faces", "sky.stele_read", "", "ui.clue_cloud_stele"},
        };
        for (auto& cl : clues) {
            if (sel != cl.quest || !g.world().flag(cl.flag)) continue;
            if (cl.stop[0] && g.world().flag(cl.stop)) continue;
            if (y > r.y + r.height - powersH - 22) break;
            DrawRectangleRec({dx + 2, y + 4, 3, 3}, pal::red);
            y = paragraph(T(cl.key), dx + 10, y, dw - 10, pal::brown, true) + 3;
        }
    }

    float py = r.y + r.height - powersH;
    if (!g.world().powers.empty()) {
        DrawRectangleRec({r.x, py - 4, r.width, 1}, Fade(pal::brown, .35f));
        for (auto& id : g.world().powers) {
            auto& p = g.content().powers.at(id);
            std::string keys;
            for (auto& k : p.keys)
                for (int a = 0; a < ActCount; a++) if (k == ACTION_IDS[a]) keys += (keys.empty() ? "" : " + ") + controls_.label(settings_, a);
            icon(p.icon, r.x, py); text(T(p.name) + "  [" + keys + "]", r.x + 22, py + 2, pal::darkRed);
            py = paragraph(T(p.text), r.x + 22, py + 17, r.width - 22, pal::brown, true) + 4;
        }
    }
}

void Ui::mapTab(Game& g, Rectangle r) {
    if (g.has(Mode::Scroll)) { text(T("ui.map_on_road"), r.x, r.y, pal::brown); return; }
    auto& m = g.map();
    auto& t = view_.minimap(g);
    float k = std::min({2.f, r.width / m.width, (r.height - 16) / m.height});   // pixels per tile
    float w = std::floor(m.width * k), h = std::floor(m.height * k);
    float x = std::round(r.x + (r.width - w) / 2), y = std::round(r.y + 14 + (r.height - 14 - h) / 2);
    text(T(m.name), r.x + r.width / 2, r.y - 6, pal::darkRed, false, 1);
    DrawRectangleRec({x - 2, y - 2, w + 4, h + 4}, pal::brown);
    DrawTexturePro(t, {0, 0, m.width * 2.f, m.height * 2.f}, {x, y, w, h}, {0, 0}, 0, WHITE);
    for (size_t i = 0; i < m.objects.size(); i++) {
        auto& o = m.objects[i];
        Vec2 p = o.rect.centre() * (k / TILE);
        if (o.type == "location" && g.world().flag("seen." + o.id)) outlined(T(o.text), x + p.x, y + p.y - 5, pal::cream, true, 1);
        if (o.type == "shrine") { DrawRectangle((int)(x + p.x) - 2, (int)(y + p.y) - 2, 4, 4, pal::ink); DrawRectangle((int)(x + p.x) - 1, (int)(y + p.y) - 1, 2, 2, pal::gold); }
    }
    Vec2 p = g.player().pos * (k / TILE);
    DrawCircleV({x + p.x, y + p.y}, 3.5f + (clock_ / 15 % 2), pal::ink); DrawCircleV({x + p.x, y + p.y}, 2.5f, pal::red);
    outlined(T("ui.map_legend"), r.x + r.width, r.y + r.height + 2, pal::cream, true, 2);
}

// ---------------------------------------------------------------- shop

void Ui::shop(Game& g) {
    auto* s = g.shop();
    if (!s) return;
    auto& c = g.character();
    DrawRectangle(0, 0, VIEW_W, VIEW_H, Fade(pal::ink, .55f));
    Rectangle w{70, 36, 500, 288};
    std::vector<std::string> names{T("ui.buy"), T("ui.upgrade")};
    if (s->master) names.push_back(T("ui.transfer"));
    int was = shopTab_;
    shopTab_ = std::min(tabs(w.x + 24, w.y - 18, names, shopTab_), (int)names.size() - 1);
    if (shopTab_ != was) transferFrom_.clear();
    panel(w);
    Rectangle r{w.x + 24, w.y + 22, w.width - 48, w.height - 44};
    text(T(s->name), r.x, r.y, pal::darkRed);
    text(replaceAll(T("ui.pearls_owned"), "{n}", std::to_string(c.pearls)), r.x + r.width, r.y, pal::ink, false, 2);
    std::vector<std::string> ids;
    std::vector<Row> rows;
    if (shopTab_ == 0) {
        for (auto& e : s->stock) {
            if (!g.test(e.conditions)) continue;
            auto& d = g.content().items.at(e.item);
            bool have = d.equippable() && c.count(d.id);
            ids.push_back(d.id);
            rows.push_back({T(d.name), have ? T("ui.owned") : std::to_string(g.price(d)), !have && c.pearls >= g.price(d) && c.count(d.id) < d.maxCount, d.icon});
        }
    } else if (shopTab_ == 1) for (auto& i : c.items) {
        auto& d = g.content().items.at(i.id);
        if (d.kind != "weapon" && d.kind != "armor") continue;
        int cost = g.upgradePrice(i.id);
        bool oreOnly = g.upgradeNeedsOre(i.id);
        ids.push_back(i.id);
        std::string oreName = !s->ore.empty() ? T(g.content().items.at(s->ore).name) : "";
        std::string label = cost && oreOnly ? std::to_string(cost) + " + " + (g.ore() ? oreName : replaceAll(T("ui.needs_ore"), "{ore}", oreName))
                          : cost ? std::to_string(cost) : T(i.upgrade < Game::MAX_UPGRADE ? "ui.shop_limit" : "ui.best");
        rows.push_back({T(d.name) + " +" + std::to_string(i.upgrade), label, cost && c.pearls >= cost && (!oreOnly || g.ore() != nullptr), d.icon});
    } else for (auto& i : c.items) {   // transfer: first the item to move from, then the one to move to
        auto& d = g.content().items.at(i.id);
        if (d.kind != "weapon" && d.kind != "armor") continue;
        if (transferFrom_.empty()) {
            if (i.upgrade < 1) continue;
            ids.push_back(i.id);
            rows.push_back({T(d.name) + " +" + std::to_string(i.upgrade), "", true, d.icon});
        } else {
            if (i.id == transferFrom_ || d.kind != g.content().items.at(transferFrom_).kind) continue;
            int cost = g.transferPrice(transferFrom_, i.id);
            ids.push_back(i.id);
            rows.push_back({T(d.name) + " +" + std::to_string(i.upgrade), cost ? std::to_string(cost) : T("ui.shop_limit"), cost && c.pearls >= cost, d.icon});
        }
    }
    const char* listId = shopTab_ == 0 ? "buy" : shopTab_ == 1 ? "upgrade" : transferFrom_.empty() ? "transfer_from" : "transfer_to";
    if (shopTab_ == 2) text(transferFrom_.empty() ? T("ui.transfer_from") : replaceAll(T("ui.transfer_to"), "{name}", T(g.content().items.at(transferFrom_).name)), r.x, r.y + 12, pal::brown);
    int pick = list(listId, {r.x - 6, r.y + 22, 230, r.height - 30}, rows, false, 19);
    if (pick >= 0) {
        bool ok;
        if (shopTab_ == 0) ok = g.buy(ids[pick]);
        else if (shopTab_ == 1) ok = g.upgrade(ids[pick]);
        else if (transferFrom_.empty()) { transferFrom_ = ids[pick]; ok = true; }
        else { ok = g.transfer(transferFrom_, ids[pick]); if (ok) transferFrom_.clear(); }
        click(ok ? (shopTab_ == 2 && !transferFrom_.empty() ? "select" : "coin") : "denied");
    }
    if (!ids.empty()) {
        auto& id = ids[std::clamp(cursors_[listId], 0, (int)ids.size() - 1)];
        itemCard(g, id, {r.x + 248, r.y + 24, r.width - 248, r.height});
        if (shopTab_ == 1) text(T(g.content().items.at(id).kind == "weapon" ? "ui.upgrade_weapon" : "ui.upgrade_armor"), r.x + 248, r.y + r.height - 12, pal::brown, true);
        if (shopTab_ == 2) text(T("ui.transfer_note"), r.x + 248, r.y + r.height - 12, pal::brown, true);
    }
    hints(controls_.usingPad ? T("ui.hint_menu_pad") : T("ui.hint_menu"));
    if (cancelled()) { if (!transferFrom_.empty()) transferFrom_.clear(); else g.closeTop(); }
}

// ---------------------------------------------------------------- scroll map

void Ui::scroll(Game& g) {
    drawArt(res_.tex("ui/scroll_map"), 0, 0);
    auto* near = g.nearPlace();
    for (auto& p : g.content().scroll.places) {
        if (!g.placeKnown(p)) continue;
        bool here = near == &p;
        float y = p.pos.y + 8;
        DrawCircleV({p.pos.x, p.pos.y}, here ? 5 + clock_ / 15 % 2 : 4, pal::ink); DrawCircleV({p.pos.x, p.pos.y}, here ? 4 : 3, here ? pal::gold : pal::red);
        float w = width(T(p.name)) + 10;
        DrawRectangleRounded({std::round(p.pos.x - w / 2), y - 1, w, 16}, .4f, 4, Fade(pal::ink, .78f));
        text(T(p.name), p.pos.x, y, here ? pal::gold : pal::paper, false, 1);
    }
    Vector2 m{std::round(g.marker().x), std::round(g.marker().y)};
    bool moving = controls_.pending.move.len() > .1f && g.mode() == Mode::Scroll;
    int dir = moving ? direction8(controls_.pending.move) : 0;
    DrawEllipse((int)m.x, (int)m.y, 6, 2.5f, Fade(pal::ink, .4f));
    const char* anim = moving ? "walk" : "idle";
    view_.drawCharacter("stone_monkey", anim, clock_ / (moving ? 7 : 12) % res_.sheet("stone_monkey", anim).frames, dir, m);
    if (g.mode() != Mode::Scroll) return;
    std::string s = near ? "[" + controls_.label(settings_, ActInteract) + "] " + replaceAll(T("ui.enter"), "{name}", T(near->name)) : T("ui.scroll_hint");
    float w = width(s) + 18;
    DrawRectangleRounded({VIEW_W / 2.f - w / 2, 330, w, 18}, .4f, 4, Fade(pal::ink, .82f));
    text(s, VIEW_W / 2.f, 333, pal::cream, false, 1);
}

// ---------------------------------------------------------------- title, pause, settings, saves

void Ui::title(Game& g) {
    drawArt(res_.tex("ui/scroll_map"), 0, 0, Color{120, 112, 130, 255});
    DrawRectangleGradientV(0, 0, VIEW_W, VIEW_H, Fade(pal::ink, .25f), Fade(pal::ink, .85f));
    if (sub_ == SettingsSub || sub_ == KeysSub) { settingsScreen(); return; }
    if (sub_ == LoadSub) { slotScreen(g, false); return; }
    const std::string& big = T("ui.title_main");
    float w = MeasureTextEx(res_.body, big.c_str(), BODY_SIZE * 4, 0).x;
    float x = std::round((VIEW_W - w) / 2);
    for (auto [dx, dy] : {std::pair{-4, 0}, {4, 0}, {0, -4}, {0, 4}, {4, 4}, {-4, -4}, {4, -4}, {-4, 4}, {4, 8}, {0, 8}}) DrawTextEx(res_.body, big.c_str(), {x + dx, 50.f + dy}, BODY_SIZE * 4, 0, pal::ink);
    DrawTextEx(res_.body, big.c_str(), {x, 50}, BODY_SIZE * 4, 0, pal::gold);
    const std::string& sub = T("ui.title_sub");
    float cw = MeasureTextEx(res_.body, sub.c_str(), BODY_SIZE * 2, 0).x;
    DrawRectangleRec({std::round((VIEW_W - cw) / 2) - 8, 118, cw + 16, 30}, pal::darkRed);
    DrawTextEx(res_.body, sub.c_str(), {std::round((VIEW_W - cw) / 2), 117}, BODY_SIZE * 2, 0, pal::cream);
    view_.drawCharacter("stone_monkey", "special", clock_ / 6 % 48 < 16 ? clock_ / 6 % 48 : 0, 0, {VIEW_W / 2.f - 160, 268}, WHITE, 4);
    view_.drawCharacter("catfish", "idle", clock_ / 13 % 4, 7, {VIEW_W / 2.f + 164, 272}, WHITE, 3);

    std::string latest;
    double newest = -1;
    if (g.saves()) for (auto& s : SaveStore::slots()) if (g.saves()->exists(s)) {
        double t = (double)GetFileModTime((g.saves()->dir() + "/" + s + ".json").c_str());
        if (t > newest) { newest = t; latest = s; }
    }
    std::vector<Row> rows;
    if (!latest.empty()) rows.push_back({T("ui.continue"), ""});
    size_t off = rows.size();
    rows.push_back({T("ui.new_game"), ""}); rows.push_back({T("ui.load"), "", !latest.empty()}); rows.push_back({T("ui.settings"), ""}); rows.push_back({T("ui.quit"), ""});
    int pick = list("title", {VIEW_W / 2.f - 66, 178, 132, 100}, rows, true, 19);
    if (!error_.empty()) text(error_, VIEW_W / 2.f, 290, pal::coral, false, 1);
    outlined(T("ui.credits"), VIEW_W / 2.f, VIEW_H - 14, pal::grey, true, 1);
    if (pick < 0) return;
    error_.clear();
    if (pick < (int)off) { g.loadFrom(latest, error_); return; }
    switch (pick - (int)off) {
        case 0: g.newGame(); shown_ = nullptr; break;
        case 1: sub_ = LoadSub; break;
        case 2: sub_ = SettingsSub; break;
        case 3: quitRequested = true; break;
    }
}

void Ui::pause(Game& g) {
    DrawRectangle(0, 0, VIEW_W, VIEW_H, Fade(pal::ink, .6f));
    if (sub_ == SettingsSub || sub_ == KeysSub) { settingsScreen(); return; }
    if (sub_ == SaveSub || sub_ == LoadSub) { slotScreen(g, sub_ == SaveSub); return; }
    Rectangle w{230, 92, 180, 172};
    panel(w);
    text(T("ui.paused"), w.x + w.width / 2, w.y + 20, pal::darkRed, false, 1);
    int pick = list("pause", {w.x + 18, w.y + 42, w.width - 36, 108}, {{T("ui.resume"), ""}, {T("ui.save"), "", g.canSave()}, {T("ui.load"), ""}, {T("ui.settings"), ""}, {T("ui.to_title"), ""}}, false, 20);
    if (!g.canSave()) hints(T("ui.cannot_save"));
    switch (pick) {
        case 0: g.closeTop(); break;
        case 1: sub_ = SaveSub; break;
        case 2: sub_ = LoadSub; break;
        case 3: sub_ = SettingsSub; break;
        case 4: g.quitToTitle(); break;
        default: if (cancelled()) g.closeTop();
    }
}

bool Ui::slotScreen(Game& g, bool saving) {
    Rectangle w{140, 70, 360, 210};
    panel(w);
    text(T(saving ? "ui.save" : "ui.load"), w.x + w.width / 2, w.y + 20, pal::darkRed, false, 1);
    std::vector<Row> rows;
    std::vector<std::string> ids;
    for (auto& s : SaveStore::slots()) {
        if (saving && s == "autosave") continue;
        ids.push_back(s);
        Row r{T("ui." + s), T("ui.empty"), saving};
        json j; std::string err;
        if (g.saves() && g.saves()->exists(s)) {
            if (g.saves()->read(s, j, err) && j.is_object() && j.contains("player")) {
                int min = (int)(j.value("play_ticks", (uint64_t)0) / 3600);
                std::string where = j.contains("place") ? j["place"].value("map", "") : "scroll";
                r.right = replaceAll(T("ui.level"), "{n}", std::to_string(j["player"].value("level", 1))) + "  " + (where == "scroll" ? T("ui.on_the_road") : T("map." + where)) + "  " + std::to_string(min / 60) + ":" + (min % 60 < 10 ? "0" : "") + std::to_string(min % 60);
                r.enabled = true;
            } else r.right = T("ui.damaged");
        }
        rows.push_back(r);
    }
    if (!overwrite_.empty()) {   // a used manual slot: ask before writing over it. The autosave never asks.
        text(replaceAll(T("ui.overwrite"), "{slot}", T("ui." + overwrite_)), w.x + w.width / 2, w.y + 56, pal::darkRed, false, 1);
        int yes = list("overwrite", {w.x + 100, w.y + 84, w.width - 200, 48}, {{T("ui.overwrite_yes"), ""}, {T("ui.overwrite_no"), ""}}, false, 22);
        if (yes == 0) { std::string s = overwrite_; overwrite_.clear(); if (g.saveTo(s)) { sub_ = None; g.closeTop(); } else error_ = T("ui.save_failed"); }
        if (yes == 1 || cancelled()) overwrite_.clear();
        return sub_ != None;
    }
    int pick = list(saving ? "save" : "load", {w.x + 20, w.y + 48, w.width - 40, 100}, rows, false, 24);
    if (!error_.empty()) paragraph(error_, w.x + 24, w.y + 160, w.width - 48, pal::red);
    if (pick >= 0 && saving && g.saves() && g.saves()->exists(ids[pick])) { overwrite_ = ids[pick]; cursors_["overwrite"] = 1; pick = -1; }
    if (pick >= 0) {
        error_.clear();
        if (saving) { if (g.saveTo(ids[pick])) { sub_ = None; g.closeTop(); } else error_ = T("ui.save_failed"); }
        else if (g.loadFrom(ids[pick], error_)) { sub_ = None; shown_ = nullptr; }
    }
    if (cancelled()) { sub_ = None; error_.clear(); }
    return sub_ != None;
}

bool Ui::settingsScreen() {
    auto percent = [](float v) { return std::to_string((int)std::lround(v * 100)) + "%"; };
    auto onOff = [&](bool b) { return T(b ? "ui.on" : "ui.off"); };
    if (sub_ == KeysSub) {
        Rectangle w{150, 24, 340, 306};
        panel(w);
        text(T("ui.controls"), w.x + w.width / 2, w.y + 18, pal::darkRed, false, 1);
        std::vector<Row> rows;
        for (int i = 0; i < ActCount; i++) {
            std::string v = capturing_ == i ? T("ui.press_key") : controls_.label(settings_, i);
            if (capturing_ != i && !controls_.usingPad && settings_.bind[i].mouse >= 0) v += " / " + T("ui.mouse") + " " + std::to_string(settings_.bind[i].mouse + 1);
            rows.push_back({T(std::string("ui.act_") + ACTION_IDS[i]), v});
        }
        rows.push_back({T("ui.reset_controls"), ""});
        if (capturing_ >= 0) {
            controls_.nav = {};
            list("keys", {w.x + 18, w.y + 38, w.width - 36, 250}, rows, false, 17);
            if (controls_.capture(settings_, capturing_)) { capturing_ = -1; settings_.save(settingsFile_); controls_.nav = {}; }
            return true;
        }
        int pick = list("keys", {w.x + 18, w.y + 38, w.width - 36, 250}, rows, false, 17);
        if (pick == ActCount) { settings_.bind = Settings().bind; settings_.save(settingsFile_); }
        else if (pick >= 0) capturing_ = pick;
        if (cancelled()) sub_ = SettingsSub;
        return true;
    }
    Rectangle w{160, 26, 320, 304};
    panel(w);
    text(T("ui.settings"), w.x + w.width / 2, w.y + 18, pal::darkRed, false, 1);
    static const char* speeds[] = {"ui.slow", "ui.normal", "ui.fast", "ui.instant"};
    auto& levels = content_->difficulties;
    int level = 0, count = (int)levels.size();
    for (int i = 0; i < count; i++) if (levels[i].id == settings_.difficulty) level = i;
    std::string langVal = T(settings_.language == "zh" ? "ui.lang_zh" : "ui.lang_en");
    std::vector<Row> rows{{T("ui.language"), langVal}, {T("ui.difficulty"), T(levels[level].name)}, {T("ui.music"), percent(settings_.music)}, {T("ui.sound"), percent(settings_.sound)}, {T("ui.text_speed"), T(speeds[settings_.textSpeed])},
                          {T("ui.shake"), onOff(settings_.shake)}, {T("ui.fullscreen"), onOff(settings_.fullscreen)}, {T("ui.playtest_log"), onOff(settings_.playtestLog)},
                          {T("ui.controls"), "..."}, {T("ui.back"), ""}};
    int pick = list("settings", {w.x + 20, w.y + 42, w.width - 40, 200}, rows, false, 20);
    int at = cursors_["settings"], step = controls_.nav.right ? 1 : controls_.nav.left ? -1 : 0;
    if (pick >= 0 && pick < 8) step = 1;
    if (step) {
        auto cycle = [&](float& v) { v = std::round((v + step * .1f) * 10) / 10; if (v > 1.01f) v = pick >= 0 ? 0 : 1; if (v < 0) v = 0; };
        if (at == 0) settings_.language = settings_.language == "zh" ? "en" : "zh";
        if (at == 1) settings_.difficulty = levels[pick >= 0 ? (level + 1) % count : std::clamp(level + step, 0, count - 1)].id;
        if (at == 2) cycle(settings_.music);
        if (at == 3) cycle(settings_.sound);
        if (at == 4) settings_.textSpeed = (settings_.textSpeed + step + 4) % 4;
        if (at == 5) settings_.shake = !settings_.shake;
        if (at == 6) settings_.fullscreen = !settings_.fullscreen;
        if (at == 7) settings_.playtestLog = !settings_.playtestLog;
        settings_.save(settingsFile_);
    }
    if (at == 1) paragraph(T(levels[level].text), w.x + 28, w.y + 248, w.width - 56, pal::brown, true);
    if (at == 7) paragraph(T("ui.playtest_log_text"), w.x + 28, w.y + 248, w.width - 56, pal::brown, true);
    if (pick == 8) sub_ = KeysSub;
    if (pick == 9 || cancelled()) sub_ = None;
    return true;
}
