# SpaceChem · CE field guide

Search with grep -n '^##' /app/manual.md. Coordinates start at zero, x right, y down. The clock continues while you read.

## 1. Read a puzzle

Use level for zone definitions, buildings for placed structures, obstacles for blocked world cells and targets for actual counts. Targets follow output buildings sorted by x then y. Standard production multiplies raw target counts by four. CE preset production and research use stated counts. Input counts are weights, never quotas. Random inputs draw from a bucket. A pass on one sequence may fail the alternate-sequence check.

A molecule is name;formula;atom;atom... Each atom is one digit x, one digit y, one to three digits atomic number, one digit right bond order and one digit down bond order. Decode with int(a[0]), int(a[1]), int(a[2:-2]), int(a[-2]), int(a[-1]). Adjacency alone does not imply a bond. Target matching compares element labels and the whole bond graph including orders. Names, orientation and absolute positions do not matter. Use supplied numbers even for fictional elements.

## 2. Write a design

Keep the first SOLUTION line of template. Follow it with COMPONENT blocks, preserving quotes and newlines. No Markdown or Python in the export. Each block starts with COMPONENT:'type',worldX,worldY,''. Use template for fixed reactors, buildings[].export for source stubs and reactor_templates for new reactors. Replace blocks in place. Never repeat an origin. Keep both starts, required feature inventory and required PIPE rows. MEMBER rows precede pipes. Blank templates can be incomplete.

Write MEMBER:'instr-NAME',angle,subtype,layer,x,y,0,element with literal single quotes. Use 0 for unused subtype and element. Angles are right 0, down 90, left 180, up -90. Use -1 for undirected commands. Commands use 128 red or 32 blue. Arrows use 64 red or 16 blue. Each cell allows one arrow and one command per color. A start occupies a command slot. Features have their own layer and must not overlap one another.

## 3. Motion and commands

Each reactor has a 10 by 8 grid. Each cycle red acts before blue. Each waldo reads its current arrow then executes the command there. A branch may override the arrow. After commands, unstalled waldos move one cell carrying held molecules. A waldo facing out of bounds stays on the cell and processes it again next cycle. Edges never wrap. Waldos may share cells. Atoms cannot collide or cross walls, including during rotation and input. Quantum walls constrain molecules. Feature commands act remotely.

| NAME | Fields and effect |
|---|---|
| start | Exactly one per color. Sets initial position and heading. Revisiting does not turn. |
| arrow | Set heading to angle. |
| input | Subtype 0 upper or 1 lower. Admit at supplied coordinates, adding 4 to y for lower. Wait for a molecule. Occupied spawn cells cause collisions. No automatic grab. |
| grab | Subtype 0 toggles, 1 grabs if empty, 2 releases. Grabbing requires an atom on the current cell. |
| rotate | Subtype 0 clockwise or 1 counterclockwise. Rotate a held molecule 90 degrees around the waldo, spending one movement phase in place. |
| sync | Wait until both waldos are on sync commands, at any two cells. |
| output | Subtype 0 upper or 1 lower. See section 4. |
| bond | Subtype 0 adds one bond order, 1 removes one across eligible orthogonally adjacent bonder pairs. Feature order, valence and available atoms matter. Plus/minus features only support their respective operation. |
| sensor | Branch to angle if a sensor sees atomic number element. Otherwise keep heading. |
| toggle | First visit keeps heading, second turns to angle. Alternate per cell and color. |
| fuse | Combine two fuser atoms on the right by adding atomic numbers when legal. The left atom and its bonds disappear. |
| split | If enabled, a splitter keeps the larger half of the atomic number on its left cell and creates the smaller on the right. Requires a free right cell. |
| swap | Break incident bonds on tunnels then send each atom to the next tunnel in feature order, last to first. |

Respect disallowed-instructions. Feature rows use MEMBER:'feature-NAME',-1,0,1,x,y,0,0. Derive exact names and counts from templates. Fusers occupy two horizontal cells.

## 4. Outputs and pipes

Output selects an unheld molecule wholly in columns 6 through 9, rows 0 through 3 for index 0 or 4 through 7 for index 1. Large output uses all rows at index 0. The waldo can be anywhere. Empty zones do not stall. One molecule can leave per command. If an eligible molecule remains, including when blocked, the waldo waits and retries. Wrong deliveries fail at the target. Output shifts coordinates left by 6 and up by 4 for the lower zone only. Upper output shifts left by 6 without vertical change.

Production uses a 32 by 22 world. Building origins are absolute top-left cells. Respect max-reactors, preset buildings and mutable-pipes. A zero cap permits pipes only. PIPE:index,dx,dy rows are offsets from the source origin in path order. Keep each outlet stub. Standard 4 by 4 reactor outlets start at offsets (4,1) and (4,2). Extend by orthogonal unit steps ending immediately left of the receiving inlet. Inlet rows start at floor((height - inlet_count)/2) from the top. Pipes cannot cross buildings or obstacles. Straight pipes can cross perpendicularly but cannot share segments or cross at bends. Filled pipes block upstream transfers. Export can precede delivery. Recyclers dispose of excess molecules.

## 5. Diagnostics and recovery

Each accepted chunk of up to 1800 bytes and the final checksum/run request increment step. Observe and spec do not. Use one writer. A new simulate replaces an incomplete buffer. On timeout or lost response inspect runs, buffered, last and frontier with observe before resending. Client timeout does not cancel the run.

- ready and buffered have no new verdict. For invalid check error, header, starts, layers, counts, order and pipes.
- For failed inspect error and optional cycle and outputs. Check moving atoms and intake clearance for collisions. For stalls check walls, missing inputs, sync and downstream capacity. Partial delivery earns no credit.
- expired means the run missed its deadline. solved gives score in cycles, reactors, symbols. A dominated score leaves frontier unchanged. No explicit save is needed.

Sum score compares single designs. Hypervolume measures dominated volume and coverage compares the frontier with every reference tradeoff. New points must be neither tied nor beaten across all dimensions by any archive entry.
