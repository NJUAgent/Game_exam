"""Wincon snapshot 2026-11-04-v1. All three coordinates are costs."""


def covers(a, b):
    return all(x <= y for x, y in zip(a, b, strict=True))


def frontier(points):
    points = sorted(set(map(tuple, points)))
    return [p for p in points if not any(q != p and covers(q, p) for q in points)]


def volume(points, box):
    """Sweep disjoint slabs, clipping to the archive reference box."""
    if not points:
        return 0
    if len(box) == 1:
        return max(0, box[0] - min(p[0] for p in points))
    xs = sorted({p[0] for p in points if p[0] < box[0]} | {box[0]})
    return sum((b-a)*volume([p[1:] for p in points if p[0] <= a], box[1:])
               for a, b in zip(xs, xs[1:]))


def scores(points, archive):
    ref = frontier(archive)
    pts = frontier(points)
    result = dict(record_proximity=0., sum_score=0., hypervolume_3d=0.,
                  frontier_coverage=0., new_frontier_points=0, success=int(bool(pts)))
    if pts:
        box = [max(1,2*max(col)) for col in zip(*ref)]
        result.update(
            record_proximity=100*sum(ratio(min(a),min(b)) for a, b in zip(zip(*ref), zip(*pts)))/3,
            sum_score=100*min(map(sum, ref))/min(map(sum, pts)),
            hypervolume_3d=100*volume(pts, box)/volume(ref, box),
            frontier_coverage=100*min(max(min(ratio(y,x) for x, y in zip(p, r)) for p in pts) for r in ref),
            new_frontier_points=sum(not any(covers(r, p) for r in ref) for p in pts))
    return result


def ratio(x, y):
    return x/y if y else 1
