# CodinGame · BlockOut

**Task.** Clear layers by packing falling three-dimensional blocks. Keep the well from overflowing through 200 placement turns.

## Rules

- A block falls vertically until it reaches the floor or an occupied voxel. Each completely filled horizontal layer disappears and blocks above it settle downward. The referee supplies the permitted orientations of the incoming block.
{{condition}}

## Scoring

Each formal sequence scores 1 if the native referee reports survival through all placements and 0 otherwise. Average the scores across the scheduled sequences.

{{client}}

### Observations

Each placement starts with a line describing the current well. It begins with width, height and depth, followed by the occupancy string. Read the number of available orientations on the next line. Each orientation line gives its ID, width, height, depth and voxel string. The occupancy strings use `#` for a filled voxel and `.` for an empty one. They enumerate x fastest, then y, then z. y is vertical and zero is the bottom.

### Actions and feedback

Print `rotationId x z` for one supplied orientation and an in-bounds horizontal placement. Use `0 <= x <= well_width - block_width` and `0 <= z <= well_depth - block_depth`. The next well reflects the drop and layer clears. Invalid rotation, out-of-bounds placement, overflow or timeout loses the sequence. The first reply has 1,000 ms. Subsequent placements have 150 ms.
