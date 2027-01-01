# Collab-Overcooked · Coordinate the kitchen

**Task.** Work with your teammate to prepare and deliver the Chef’s order by **joint kitchen step 97** (inclusive).

## Rules
- Control your assigned role. Your teammate controls the other role.
- Use the public dialogue to coordinate. Chef receives the recipe. Assistant receives its own view and public dialogue.
- You get one episode with no reset or undo.

## Scoring
Earn **70 × SR + 30 × PC** points. SR is 1 for delivery by step 97 and 0 otherwise. PC is the mean of the two roles’ action sequence matches against reference plans. Missing required actions and extra actions can lower PC. Dialogue has no separate point value.

Count completed joint actions from 1 using `kitchen_steps`. Delivery ends the episode, even if late. The kitchen stops after at most 120 joint actions or when time runs out. If you miss the delivery deadline, only completed actions logged at timestamps 0 through 95 count toward PC. The native log starts at timestamp 0.

If the native log labels a completed oven plating action as adding an ingredient, official PC counts it as plating when that action falls within the scoring window. The original PC is retained as `native_PC` for comparison.

Read only your own role instructions, observation and public dialogue. A plan can contain multiple native actions separated by semicolons. Several dialogue turns can elapse before one joint action. Omit the message or use `[NOTHING]` to finish speaking.

## Reply

An empty, malformed, multiline or truncated reply ends your role. The kitchen uses wait(1) and [NOTHING] for a finished role while play continues.

Return one JSON object with a single-line `plan` and an optional single-line `message`. Each field is limited to 4096 characters. Example format `{"plan":"wait(1)","message":"[NOTHING]"}`. Reply on one line without explanations, code or Markdown fences.
