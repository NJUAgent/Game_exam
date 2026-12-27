// SPDX-License-Identifier: GPL-3.0-or-later
// Compiled into the original game in place of menu selection.
#include "pingus/server.hpp"
#include "pingus/pingu.hpp"
#include "pingus/pingu_holder.hpp"
#include "pingus/world.hpp"
#include "pingus/collision_map.hpp"
#include <iostream>
#include <algorithm>

static void run_exam(const std::string& file) {
  PingusLevel level(Pathname(file, Pathname::SYSTEM_PATH));
  Server server(level, false);
  auto world = server.get_world();
  auto flock = world->get_pingus();
  auto pool = server.get_action_holder();
  const int w = world->get_width(), h = world->get_height();
  const int limit = level.get_time() > 0 ? std::min(level.get_time(), 12000) : 12000;
  bool done = false;
  while (true) {
    std::cout << "@exam " << server.get_time() << ' ' << done << ' '
              << flock->get_number_of_exited() << ' ' << flock->get_number_of_killed()
              << ' ' << level.get_number_of_pingus() << ' ' << level.get_number_to_save()
              << ' ' << w << ' ' << h << ' ' << limit << '\n';
    for (auto action : pool->get_available_actions())
      std::cout << "skill " << ActionName::to_string(action) << ' ' << pool->get_available(action) << '\n';
    for (auto& obj : level.get_objects()) {
      auto name = obj.get_name();
      if (name == "entrance" || name == "exit" || name == "teleporter" || name == "teleporter-target" || name == "trap") {
        Vector3f pos;
        if (obj.read_vector("position", pos))
          std::cout << "object " << name << ' ' << int(pos.x) << ' ' << int(pos.y) << '\n';
      }
    }
    for (unsigned i = 0; i < flock->get_end_id(); ++i) {
      auto p = flock->get_pingu(i);
      if (p) std::cout << "bird " << i << ' ' << p->get_xi() << ' ' << p->get_yi()
                       << ' ' << int(p->direction) << ' ' << ActionName::to_string(p->get_action()) << '\n';
    }
    auto map = world->get_colmap();
    const int tile = 8;
    for (int y = 0; y < h; y += tile) {
      std::string line = "row ";
      for (int x = 0; x < w; x += tile) {
        int value = 0;
        for (int iy=y; iy<std::min(h, y+tile); ++iy)
          for (int ix=x; ix<std::min(w, x+tile); ++ix)
            value = std::max(value, map->getpixel(ix, iy));
        line += ".#.=+~!.."[value];
      }
      std::cout << line << '\n';
    }
    std::cout << "@end" << std::endl;
    int id, ticks;
    std::string skill;
    if (done || !(std::cin >> ticks >> id >> skill)) break;
    if (id >= 0)
      if (auto p = flock->get_pingu(id))
        server.send_pingu_action_event(p, ActionName::from_string(skill));
    for (int i=0; i<ticks && !done; ++i) {
      server.update();
      done = server.is_finished() || server.get_time() >= limit ||
             flock->get_number_of_exited() >= level.get_number_to_save();
    }
  }
}
