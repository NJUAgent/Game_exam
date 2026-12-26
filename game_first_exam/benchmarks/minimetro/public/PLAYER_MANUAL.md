# Mini Metro · Player manual

**Goal.** Deliver as many passengers as possible before the episode ends. Each passenger wants a station of a particular **shape**. A line carries nobody until you assign a locomotive.

| I want to… | Read |
|---|---|
| Tell stations, riders and trains apart | [1. Screen](#1-screen) |
| Locate a button or dispatch a train | [2. Toolbar](#2-toolbar) |
| Click, drag, pause or change speed | [3. Input and time](#3-input-and-time) |
| Build, redraw, extend or remove a line | [4. Lines](#4-lines) |
| Assign, return or resize trains | [5. Fleet](#5-fleet) |
| Understand demand, transfers and overload | [6. Passengers](#6-passengers) |
| Check prices, unlocks or water crossings | [7. Expansion and tunnels](#7-expansion-and-tunnels) |
| Interpret the client response or a stalled game | [8. Feedback and ending](#8-feedback-and-ending) |

## 1. Screen

The game starts with three stations, one unlocked line slot, four available locomotives and two available carriages. It starts running at normal speed. You see one **192 × 108** RGB frame per observation, including the pointer.

- **Upper left.** The four HUD rows, top to bottom, are *Passengers Delivered*, *Line Credits*, *Locomotives Available* and *Carriages Available*. The last two count equipment still in reserve.
- **Stations.** Look for large, fixed black shapes a few pixels across. Squares, circles, triangles and crosses are ordinary stations. After the first ten stations, a diamond, pentagon or star may appear, each at most once. New stations blink briefly. A colored pulse can mark a station joining a draft line.
- **Waiting passengers.** Much smaller gray destination symbols appear in rows below a station. Their shapes can be hard to resolve at this scale. They blink as they approach the waiting limit. A passenger symbol is never a stop you can draw through.
- **Lines and trains.** Colors identify lines and can vary between games. A locomotive is a moving gray body with a dark outline. Attached carriages follow it. A train may stop for service or be obscured by a station. The pointer can also cover small targets.
- **Bottom bar.** The left rectangles control time. The central circles represent line slots. Each circle has its own row of four tiny fleet controls just above it.

## 2. Toolbar

The diagram shows one slot enlarged. The four small controls and the large circle are **separate click targets**.

```text
                   locomotive     carriage
                      +   −         +   −
                             ●
                         line slot
```

The following are fixed click points on the original 192 × 108 action grid, shared by all maps. Each entry is **(x, y)**. Use the original grid even if you enlarge the PNG. A fleet control is only about 1–2 pixels wide.

| Line slot, left to right | Locomotive + | Locomotive − | Carriage + | Carriage − | Line circle |
|---|---|---|---|---|---|
| 1 | (81, 101) | (82, 101) | (85, 101) | (87, 101) | (84, 105) |
| 2 | (88, 101) | (90, 101) | (93, 101) | (95, 101) | (92, 105) |
| 3 | (96, 101) | (98, 101) | (101, 101) | (103, 101) | (100, 105) |
| 4 | (104, 101) | (106, 101) | (109, 101) | (111, 101) | (107, 105) |

**Dispatch.** Find the circle with the completed line's color. Click its **Locomotive +** once to assign one available train. Check whether *Locomotives Available* drops. A carriage adds seats to an existing train. No dragging from the time buttons is involved.

**Deletion warning.** For a toolbar click, the release point determines the action. Even a press on a fleet control can delete a line if you release over its colored circle. Press and release on the same control. A gray filled circle is an unused unlocked slot. An empty ring is a locked slot. After a deletion, surviving lines can move to different slots. Check the colors again.

| Bottom-left button | Pause | Play at 1× | Play at 2× | Play at 4× |
|---|---|---|---|---|
| Click point | (7, 104) | (16, 104) | (25, 104) | (34, 104) |

The active time button has a darker fill. Clicking Pause sets pause even if already paused. Clicking any on-screen play button selects its speed **and resumes**.

## 3. Input and time

Send one string `"k x y"` per `game.step`. Use plain decimal integers with single spaces and no leading zeros. The origin is top left. **x** runs from 0 to 191 to the right and **y** from 0 to 107 downwards. Supply both coordinates even for keys and waiting, which ignore them.

| k | Event | Effect |
|---|---|---|
| 0 | Wait | Leave pointer and button state unchanged. |
| 1 | Move | Move to (x, y), keeping the current button state. |
| 2 | Press | Move to (x, y) and hold the left mouse button. |
| 3 | Release | Move to (x, y) and release the left mouse button. |
| 4 | Space | Toggle pause. |
| 5, 6, 7 | Speed keys | Set 1×, 2× or 4× respectively. These keys leave pause unchanged. |

**Click** by pressing and releasing at the same point in two decisions. **Drag** by pressing, moving while held and releasing. The button stays down across requests. A second press while held or a release while already up produces no second button transition. Moving to a new point does not sample every pixel in between.

Each accepted action applies the input first, then advances six ticks at 60 Hz, up to the end of the game. A full decision advances **0.1, 0.2 or 0.4 simulated seconds** at 1×, 2× or 4×. This includes clicks, moves and waits. While paused, you can edit the network and fleet, but trains and passenger clocks stand still. Decisions and real time still count.

Only accepted actions advance the game. Reading the manual, computing, sleeping or requesting another observation consumes wall time without moving a train. There are no weekly choice pop-ups in this mode.

## 4. Lines

| Operation | Gesture and effect |
|---|---|
| Create | With a free unlocked slot, press on a station. Move onto each intended stop in order while held. Release on the final station. A line needs at least two distinct stations. Releasing a new draft off a station cancels it. |
| Close a loop | Return to the first station after visiting another and release there. Moving on to a new station reopens the draft. |
| Redraw | Press the assigned color circle, drag through the new station order, then release on the final station. The existing service stays live during the preview. Avoid repeated stations except to close a loop. |
| Show edit handles | Drag from the assigned circle into empty map space and release there without touching a station. Use a **new drag** on a handle. |
| Edit one end | Drag a filled endpoint handle to a station outside the line to extend it, or to the adjacent stop to remove that endpoint. |
| Insert a stop | Drag a hollow handle on a segment to a new station. Loops also have insertion handles. |
| Delete | Click and release on the assigned color circle without collecting a station. This frees the slot, equipment and crossings. |

A preview can change before release. A red invalid preview or an edit that would strand a train or break a rider's next safe stop can leave the old line unchanged. An accepted edit preserves assigned trains. On deletion, riders get off at their current or nearest route station. Those at a matching destination count as delivered. Others start a fresh wait and replan. Deletion and forced exits from returning trains can put a queue above 12. Ordinary arrivals and transfers stay blocked until the queue drops below 12.

## 5. Fleet

Trains run automatically. They reverse at the ends of an open line and circulate around a loop. Each locomotive has **6 seats**. Each attached carriage adds **6 seats**. Several locomotives can serve one line. Fleet controls require a completed line and enough inventory or eligible equipment.

- **Locomotive +** assigns one locomotive from the shared reserve.
- **Locomotive −** requests a return. The game prefers the last eligible empty train, otherwise the train with the fewest riders (latest in line order on a tie). An empty train at a station can return immediately. Otherwise the train stays assigned, stops taking new riders and lets riders off at stops. An orange outline marks a pending return. A return can remain pending while paused. Once empty at a station, the train and its carriages become available together. Repeated requests select different eligible trains.
- **Carriage +** attaches to an eligible train with the fewest carriages (earliest on a tie).
- **Carriage −** removes one carriage from an eligible train with the most carriages (latest on a tie), provided all riders still fit. Trains pending return are excluded from both carriage operations.

## 6. Passengers

A passenger wants a shape different from their origin. Any reachable station of that shape can serve the passenger. Riders follow routes with the fewest station hops and can transfer at shared stations. Routing considers completed lines even when they have no trains. A crossing without a shared station provides no transfer. A redraw makes waiting riders replan immediately. Riders already aboard keep their next safe stop and replan there. Unreachable riders wait for the network to change.

Each station attempts its first arrival on its first running update. It then attempts one arrival at its own recurring interval of about **10.5–19.5 simulated seconds**. A station normally holds **12 waiting passengers**. A full station skips new arrivals and blocks ordinary transfers until space opens.

Station service takes **0.5 simulated seconds per passenger**, one at a time. Destination exits come first, then transfers with space, then boarding with space. Riding time does not add to station wait. A passenger waiting after a transfer starts a fresh wait.

**Overload is network-wide.** Warning blinks begin at about 30 seconds of station wait. At 40 seconds, a waiting passenger is overdue. The game ends as soon as **two passengers are overdue at the same time**, even at different stations. A full station alone does not end the game.

## 7. Expansion and tunnels

Every delivery adds one to the lifetime score and one spendable line credit. Buying a line only reduces credits. Hover over a locked ring for its price. Click the next locked ring when affordable. Slots 2, 3 and 4 cost **90, 210 and 350 credits** respectively. Deleting a line leaves its slot unlocked.

New stations unlock automatically at **10, 40, 90, 160, …** lifetime deliveries. The gap starts at 10 and grows by 20 each time, up to 20 stations in total.

| Map | Water | Tunnels shared by the network |
|---|---|---|
| Classic | Open land | No limit |
| River | One full river | 3 |
| Delta | Two full channels | 4 |
| Lake | A bounded lake with land around it | 3 |

Each straight connection between consecutive station centers costs one tunnel for each body of water it passes through. Crossing both Delta channels costs two. Merely touching the edge costs none. A loop's closing link counts too, except that a two-stop loop retraces its only link and pays once. Portal markers indicate crossings.

Lines bend at stations. The game rejects a creation or edit that would put the network over its limit. Removing a crossing frees its tunnel immediately. A route that adds no crossings needs no free tunnels.

## 8. Feedback and ending

The Python client returns a snapshot to your program. On the Game Over overlay, the first number below the title is **Passengers Delivered**. The second is **Line Credits Remaining**. Small digits may be hard to read. You do not need to report a number to receive the score. The service does not return a separate score, reward, pause flag, click result or station list.

| Symptom | What to check |
|---|---|
| The step number changed but nothing happened | A legal click on empty space, a disabled control or an invalid draft can consume a decision. Check the next frame, the line color and the reserve counts. |
| A line exists but there is no service | Check locomotive allocation and the active time button. A stationary train may also be boarding. Compare frames from distinct running decisions. |
| The image stays identical | Repeated reads return the cached frame. A paused game also freezes movement. Speed keys alone cannot clear pause. |
| The request was rejected or its response was lost | Read `game.observe()` to recover the current step. Malformed actions and stale step numbers do not advance play. A repeat with the same request ID and identical payload returns the original snapshot, which may now be stale. |
| `done` is true | Stop immediately. The restart button on the Game Over screen cannot start another episode. A decision cutoff can also end play without that overlay. |

One episode ends at game over, the 36,000th decision, the wall deadline or the end of the agent session. Game over takes precedence if it coincides with the decision limit. All endings retain deliveries already earned. The first delivery satisfies an auxiliary success flag. Play can continue for a higher score until the episode ends.
