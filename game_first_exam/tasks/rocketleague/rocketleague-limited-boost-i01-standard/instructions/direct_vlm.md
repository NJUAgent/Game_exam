# Rocket League 2D · Continuous match

Play one continuous match against the native opponent for up to 132 actions.

Drive the left car into the ball to score at the right goal. Defend the left goal. The match uses seed 42 throughout. Play continues on the same page after every goal. The native game handles the goal animation and restarts play with the current score. Actions during that animation count against the budget.

Each action holds one key combination for 160 ms of game time. Play pauses between actions. Choose `wait`, `left`, `right`, `brake`, `jump`, `jump_left`, `jump_right`, `boost_left`, `boost_right`, `jump_boost_left` or `jump_boost_right`. These map to A/D for direction, S for braking, W for jumping and Space for boost. Space is always passed to the game. The exam places no limit on boost requests. The task ID `limited-boost` is retained for compatibility.

Read the score from the on-screen HUD in the RGB screenshot. The game pauses between actions.

At the action limit, your score is goals for / max(1, goals for + goals against). A 2–1 win earns 2/3, a 1–2 loss earns 1/3 and a 1–1 draw earns 1/2. A scoreless match earns 0. The simulator records +1 for each goal for and −1 for each goal against. Success requires finishing ahead. A submission that ends before the action limit earns 0 even if you are leading. The four tasks have equal weight.

## How to respond

Each decision provides the current RGB screenshot, legal action strings, your previous action, step, remaining actions and time left. The game waits for your reply while the wall clock runs. Return exactly one of the listed action strings, without quotes, code or commentary. The controller submits it and stops when the episode ends.
