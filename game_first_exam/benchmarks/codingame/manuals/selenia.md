# Selenia City · Transport reference

## Which orders took effect?

Orders resolve from left to right using the resources left by earlier orders. An infeasible construction may be skipped while later orders still execute. Compare the next month's routes, pods and balance with your orders. The input lists newly built buildings only. Each existing landing pad receives the same group again each month.

## What can change?

| Structure | Constraint and effect |
| --- | --- |
| Tube | Permanent, two-way. Initially admits one pod per day across both directions combined. Each trip takes one day, independent of length. |
| Upgrade | Adds one daily slot. Pay the original tube cost multiplied by the new capacity. |
| Teleporter | Permanent. A building can be the entrance or exit of only one teleporter. Travel is instantaneous and one-way. |
| Pod | Holds ten astronauts. Consecutive stops must be connected by tubes. A route ending at its starting stop repeats. Otherwise the pod waits at the last stop. To change a route, destroy the pod and create a new one. |

## How do passengers choose a route?

Distance to a destination type is the fewest tube crossings to any matching building. Directed teleporters count as zero crossings. Pod timetables do not enter this calculation.

1. An astronaut takes an outgoing teleporter if it does not increase that distance. They can still ride a pod that day.
2. When a tube is oversubscribed, lower pod IDs have priority. Other pods wait.
3. Astronauts from lower-numbered landing pads board first. They take the lowest-ID available pod with space whose next stop strictly reduces their distance.
4. Each moving pod travels one stop and unloads everyone. Passengers reaching a matching building score once. Others may continue on a later day.

## When does the month reset?

At month end, undelivered astronauts disappear. Pods return to their first stops. Buildings, routes, pods and the unspent balance persist. The next balance includes interest and the new grant. Delivery counts for the diversity bonus reset every month.
