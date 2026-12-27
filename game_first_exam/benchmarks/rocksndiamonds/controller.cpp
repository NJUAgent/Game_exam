#include "default.h"
#include "engine_helper.h"
#include <cstdlib>
#include <iostream>

using namespace enginehelper;

Default::Default() {}

Action Default::getAction() {
    int w = levelinfo::getLevelWidth(), h = levelinfo::getLevelHeight();
    auto player = gridinfo::getPlayerPosition();
    std::cout << "BOARD " << w << ' ' << h << ' ' << player.x << ' ' << player.y
              << ' ' << levelinfo::getLevelRemainingGemsNeeded();
    for (int y = 0; y < h; ++y)
        for (int x = 0; x < w; ++x)
            std::cout << ' ' << gridinfo::getGridElement({x, y});
    std::cout << std::endl;
    std::string action;
    if (!(std::cin >> action)) std::exit(0);
    return actioninfo::stringToAction(action);
}
