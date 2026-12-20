// SPDX-License-Identifier: GPL-2.0-or-later
// Synchronous replay input for the unmodified native Room rules.
#include "LoadException.h"
#include "Cube.h"
#include <iostream>
#include <cstdlib>

static void run_exam(Room* room) {
    bool moved = false;
    for (;;) {
        while (room->beginFall(false))
            room->finishRound(false);
        room->finishRound(false);
        std::cout << "@exam " << room->isSolved() << ' ' << room->isSolvable() << ' ' << moved;
        for (int i=1; i<=2; ++i) {
            Cube* fish = room->getModel(i);
            std::cout << ' ' << fish->isOut() << ' ' << fish->isAlive() << ' ' << fish->isLeft();
        }
        std::cout << '\n';
        for (int y=0; y<room->getH(); ++y) {
            for (int x=0; x<room->getW(); ++x) {
                Cube* item = room->askField(V2(x, y));
                std::cout << (item ? "#sbABCDEFGHabcdefgh"[item->getIndex()] : '.');
            }
            std::cout << '\n';
        }
        std::cout << "@end" << std::endl;
        char move;
        if (room->isSolved() || !room->isSolvable() || !(std::cin >> move))
            std::exit(0);
        try {
            moved = room->makeMove(move);
        } catch (LoadException&) {
            moved = false;
        }
        room->finishRound(false);
    }
}
