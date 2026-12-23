#pragma once
// The playtest log (task 15 of docs/work_plan.md): turns the events the game emits into one line each for the few that a
// playtest needs. Pure: it writes nothing itself. The presentation appends the lines to playtest_<date>.log in the saves
// folder while the "Playtest log" setting is on. Each line is `key=value` fields separated by tabs, starting with the event.
#include "game.h"

namespace sm {

class PlaytestLog {
public:
    std::vector<std::string> take(const Game& g, const std::vector<Event>& events);   // the lines for these events, in order

private:
    std::string lastHit_, entry_, boss_;
    uint64_t bossSince_ = 0;
    static std::string time(const Game& g);
};

}  // namespace sm
