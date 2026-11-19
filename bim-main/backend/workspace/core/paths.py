"""Enumerate shortest paths first, keeping parallel edges and excluding cycles."""
from collections import deque


def simple_paths(adjacency, start, target, depth, budget, coverage):
    queue = deque([(start, [], (start,))])
    while queue:
        node, path, trail = queue.popleft()
        for other, edge in adjacency.get(node, ()):
            if coverage['traversedEdges'] >= budget:
                coverage['workLimitReached'] = True
                return
            coverage['traversedEdges'] += 1
            if other in trail:
                continue
            if len(path) >= depth:
                coverage['graphDepthReached'] = True
                continue
            if other == target:
                yield [*path, edge]
            else:
                queue.append((other, [*path, edge], (*trail, other)))
