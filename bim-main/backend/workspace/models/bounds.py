"""Workspace models bounds."""
import math


def center(bounds):
    if not isinstance(bounds, (list, tuple)) or len(bounds) != 6:
        return None
    if not all(isinstance(value, (int, float)) and math.isfinite(value) for value in bounds):
        return None
    if any(bounds[axis] > bounds[axis + 3] for axis in range(3)):
        return None
    return [bounds[axis] / 2 + bounds[axis + 3] / 2 for axis in range(3)]
