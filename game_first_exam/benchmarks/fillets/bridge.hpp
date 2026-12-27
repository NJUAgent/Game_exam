// SPDX-License-Identifier: GPL-2.0-or-later
// Synchronous replay input for the unmodified native Room rules.
#include "LoadException.h"
#include "Cube.h"
#include "StepCounter.h"
#include <iostream>
#include <cstdlib>

void Level::runExam() {
    bool moved = false;
    for (;;) {
        Room* room = m_levelScript->room();
        while (room->beginFall(false)) {
            m_wasDangerousMove = m_wasDangerousMove || room->isFalling();
            room->finishRound(false);
        }
        room->finishRound(false);
        // This is the idle round at which the next command can be entered.
        const std::string before = room->stepCounter()->getMoves();
        if (room->isSolvable())
            saveUndo(before);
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
        if (move == '-' || move == '+') {
            // The native key-release handler reloads the room and invalidates
            // the old Room pointer, even at either limit of the undo stack.
            action_undo(move == '-' ? 1 : -1);
            action_undo_finish();
            moved = m_levelScript->room()->stepCounter()->getMoves() != before;
            continue;
        }
        try {
            moved = room->makeMove(move);
        } catch (LoadException&) {
            moved = false;
        }
        room->finishRound(false);
        // Match Level::nextPlayerAction before physics settles. The native
        // save routine remembers a push even when this snapshot is a duplicate.
        saveUndo(before);
    }
}
