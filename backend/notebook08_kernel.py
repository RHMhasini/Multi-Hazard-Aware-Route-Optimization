"""Generated from Notebook 08. Use extract_notebook08_kernel.py to update."""

import math

import numpy as np


absolute_tol_m = 1e-6


relative_tol = 1e-10


def require(condition, message):
    if not condition:
        raise ValueError(message)


def grid_intervals(coords, x_edges, south_edges):
    # Negated northing increases southward, like raster row indices.
    for (x0, y0), (x1, y1) in zip(coords[:-1], coords[1:]):
        y0, y1 = -y0, -y1
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy)
        if length == 0:
            continue

        cuts = [0.0, 1.0]
        for start, end, delta, edges in ((x0, x1, dx, x_edges), (y0, y1, dy, south_edges)):
            if delta == 0:
                continue
            lo, hi = sorted((start, end))
            first = np.searchsorted(edges, lo, side="right")
            last = np.searchsorted(edges, hi, side="left")
            cuts.extend((edges[first:last] - start) / delta)

        previous = 0.0
        corner_tol = 8 * np.finfo(np.float64).eps
        for end in sorted(t for t in cuts if t > 0):
            if end < 1 and end - previous <= corner_tol and previous > 0:
                continue
            if end > previous:
                mid = (previous + end) / 2
                # Preserve exact ownership for segments lying on grid lines.
                col = np.searchsorted(x_edges, x0 + mid * dx, side="right") - 1
                row = np.searchsorted(south_edges, y0 + mid * dy, side="right") - 1
                yield int(row), int(col), length * (end - previous)
                previous = end


def line_parts(geometry):
    if geometry.geom_type == "LineString":
        if not geometry.is_empty:
            yield geometry
    elif geometry.geom_type in ("MultiLineString", "GeometryCollection"):
        for part in geometry.geoms:
            yield from line_parts(part)


def assess_edge(clipped, total, x_edges, south_edges, mask, rasters):
    valid_length = unknown_length = 0.0
    maxima = [-math.inf, -math.inf, -math.inf]
    for part in line_parts(clipped):
        for row, col, length in grid_intervals(np.asarray(part.coords), x_edges, south_edges):
            if 0 <= row < mask.shape[0] and 0 <= col < mask.shape[1] and mask[row, col]:
                valid_length += length
                for i, band in enumerate(rasters):
                    maxima[i] = max(maxima[i], float(band[row, col]))
            else:
                unknown_length += length
    inside_length = clipped.length
    residual = total - inside_length
    tolerance = absolute_tol_m + relative_tol * total
    require(residual >= -tolerance, "Study clipping increased the road length.")
    outside_length = max(0.0, residual)
    require(abs(valid_length + unknown_length - inside_length) <= tolerance
            and abs(valid_length + unknown_length + outside_length - total) <= tolerance,
            "Road length does not reconcile with grid traversal and study clipping.")
    fraction = min(1.0, valid_length / total)
    if valid_length == 0:
        flood = landslide = combined = np.nan
        status = "unknown"
    else:
        flood, landslide, fused = maxima
        combined = max(flood, landslide)
        require(combined == fused, "Road maximum differs from independent fused-raster maximum.")
        status = "full" if unknown_length + outside_length <= tolerance else "partial"
    return (valid_length, unknown_length, outside_length, fraction, status,
            flood, landslide, combined)
