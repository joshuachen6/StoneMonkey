// Nobody asks about a thing before the game has told them about it. Each line that assumes some knowledge has an alternative
// for players who have not found it yet, and learning it (or an old save that already has it) brings the original back.
#include "story.h"

static Game fresh() { Game g(content(), nullptr, 11); g.newGame(); finish(g); return g; }
static bool offered(Game& g, const std::string& words) {
    for (int i = 0; i < 10 && g.mode() == Mode::Dialogue && g.choices().empty(); i++) { g.choose(0); step(g, 1); }   // on to the choices
    for (auto& c : g.choices()) if (g.content().text(c.choice->text).find(words) != std::string::npos) return true;
    return false;
}
static void open(Game& g, const std::string& dialogue) { g.talk(dialogue); step(g, 1); }

TEST_CASE("Stone Ferry: nobody asks about the catfish before hearing of him") {
    Game g = fresh();
    open(g, "scribe_wen");
    CHECK_FALSE(offered(g, "catfish"));
    say(g, "apologies in demand");                     // Wen explains, and then the question makes sense
    CHECK(g.world().flag("know.catfish") == 1);
    say(g, "Who does the catfish answer to"); finish(g);
    CHECK(g.world().flag("river.heard_of_seal") == 1);

    Game h = fresh();
    open(h, "scribe_wen"); say(h, "Nothing today"); finish(h);
    open(h, "scribe_wen");                             // met him, but he never told you about the King
    CHECK_FALSE(offered(h, "Tell me again"));
    CHECK(offered(h, "apologies in demand"));
    finish(h);
    open(h, "widow_lan");
    CHECK_FALSE(offered(h, "stolen your river"));
    say(h, "Who is he"); finish(h);
    CHECK(h.world().flag("river.heard_of_promise") == 1);
    open(h, "scribe_wen");
    CHECK(offered(h, "Who does the catfish answer to"));
    finish(h);

    Game e = fresh();                                  // the elder's story is the usual way to hear of him
    open(e, "elder_qiao"); finish(e);
    open(e, "widow_lan"); CHECK(offered(e, "stolen your river")); finish(e);
}

TEST_CASE("the Cracked Plain: the horse, the vote, the lock and Hu's name each have to be learned") {
    Game g = fresh();
    g.enterMap("cracked_plain", "from_scroll"); step(g, 1);
    D::world(g).flags["know.horse"] = 0;              // the gate guard mentions the horse people; start from nothing
    open(g, "auntie_sui");
    CHECK_FALSE(offered(g, "And the horse"));
    say(g, "Who leads them"); finish(g);
    CHECK(g.world().flag("know.horse") == 1);
    CHECK(g.world().flag("know.vote") == 1);           // and she told the story of the vote
    open(g, "magistrate_fang");
    CHECK_FALSE(offered(g, "new lock"));
    say(g, "What did they steal"); finish(g);
    open(g, "magistrate_fang"); CHECK(offered(g, "What did you do to the horse")); finish(g);
    open(g, "cellar_door"); finish(g);
    D::world(g).flags["plain.met_fang"] = 0;
    open(g, "magistrate_fang"); CHECK(offered(g, "new lock")); finish(g);

    open(g, "lookout_hu");
    CHECK_FALSE(offered(g, "out here, Hu"));
    CHECK(offered(g, "What are you doing out here?"));
    finish(g);
}

TEST_CASE("White Bone Ridge: the mirror and the old man's lines follow what the player did") {
    Game g = fresh();
    open(g, "innkeeper_hong"); say(g, "I will keep my door shut"); finish(g);
    open(g, "innkeeper_hong");
    CHECK_FALSE(offered(g, "Tell me again"));
    say(g, "afraid of"); finish(g);
    open(g, "innkeeper_hong"); CHECK(offered(g, "Tell me again")); finish(g);

    open(g, "face_father");                            // gave no name and asked nobody's
    CHECK_FALSE(offered(g, "You know my name"));
    CHECK_FALSE(offered(g, "Twice"));
    say(g, "And what is yours"); finish(g);
    CHECK(g.world().flag("ridge.asked_father") == 1);
    D::world(g).flags["ridge.asked_girl"] = 1; D::world(g).flags["ridge.asked_mother"] = 1; D::world(g).flags["ridge.gave_name"] = 1;
    open(g, "face_father");
    CHECK(offered(g, "You know my name")); CHECK(offered(g, "Twice")); CHECK_FALSE(offered(g, "And what is yours"));
    finish(g);
}

TEST_CASE("the sea and the sky: the clam, the herald, Xie and Lord Shu") {
    Game g = fresh();
    D::world(g).flags["sea.clam.owes"] = 1;
    open(g, "giant_clam");
    CHECK_FALSE(offered(g, "real name")); CHECK_FALSE(offered(g, "quiet way"));
    say(g, "do not know about");
    CHECK(offered(g, "real name")); CHECK(offered(g, "quiet way"));
    finish(g);

    open(g, "dragon_herald");                          // never met Bao: no betrayal to offer, and no refusal either
    CHECK_FALSE(offered(g, "woods")); CHECK_FALSE(offered(g, "scrubbing"));
    say(g, "never met a crab"); finish(g);
    CHECK(g.world().flag("dragon.demand.deserter") == 2);
    CHECK(g.world().flag("dragon.refusals") == 0);

    open(g, "disgraced_xie");                          // a secret the player never read is hidden, not shown locked
    CHECK_FALSE(offered(g, "doubled"));
    finish(g);
    D::world(g).flags["sea.tax.doubled"] = 1;
    open(g, "disgraced_xie"); CHECK(offered(g, "doubled")); finish(g);

    open(g, "lord_shu");
    CHECK_FALSE(offered(g, "not in the queue"));
    say(g, "Where are my lands"); finish(g);
    open(g, "lord_shu"); CHECK(offered(g, "not in the queue")); finish(g);
    CHECK(g.world().flag("know.rain") == 1);
}

TEST_CASE("an old save learns what it already knew when it next enters the map") {
    Game g = fresh();
    D::world(g).flags["river.met_elder"] = 1;          // a save from before these flags existed
    D::world(g).flags["plain.met_fang"] = 1;
    g.enterMap("stone_ferry", "from_scroll"); step(g, 1);
    CHECK(g.world().flag("know.catfish") == 1);
    g.enterMap("cracked_plain", "from_scroll"); step(g, 1);
    CHECK(g.world().flag("know.horse") == 1);
    CHECK(g.world().flag("know.rain") == 1);
}
