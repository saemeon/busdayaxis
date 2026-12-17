# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Data mode, Matplotlib side: read the plotted data for ``data="auto"``.

The gap logic itself is in `busdayaxis._core` (``build_knots``, ``BusdayMap``).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import matplotlib.axis as maxis
import matplotlib.patches as mpatches
import numpy as np

if TYPE_CHECKING:
    import matplotlib.transforms as mtransforms
    from matplotlib.axes import Axes
    from matplotlib.axis import Axis
    from numpy.typing import NDArray

# Artists that mark_gaps adds carry this attribute, so that a later
# data="auto" snapshot does not read the gap marks as data.
GAP_MARK_ATTR = "_busdayaxis_gap_mark"


def collect_values(axis: Axis) -> NDArray[np.float64]:
    """Return the date numbers of all data that the artists on *axis* plot.

    Reads lines, scatter points, filled areas, line collections and bars (by
    their centre) of every Axes that shares *axis*. Skips artists whose
    coordinate along *axis* is not in data units (``axhline``, text).
    """
    i = 1 if isinstance(axis, maxis.YAxis) else 0
    axes = axis.axes
    shared = axes.get_shared_y_axes() if i else axes.get_shared_x_axes()
    siblings = shared.get_siblings(axes)

    found: list[NDArray[np.float64]] = []
    for ax in siblings:

        def in_data(transform: mtransforms.Transform, ax: Axes = ax) -> bool:
            return bool(transform.contains_branch_seperately(ax.transData)[i])

        for line in ax.lines:
            if getattr(line, GAP_MARK_ATTR, False) or not in_data(line.get_transform()):
                continue
            found.append(np.asarray(line.get_xydata(), dtype=float)[:, i])
        for coll in ax.collections:
            if in_data(coll.get_offset_transform()):
                found.append(np.asarray(coll.get_offsets(), dtype=float)[:, i])
            if in_data(coll.get_transform()):
                found.extend(
                    np.asarray(path.vertices, dtype=float)[:, i]
                    for path in coll.get_paths()
                )
        for patch in ax.patches:
            if isinstance(patch, mpatches.Rectangle) and in_data(patch.get_transform()):
                x0, y0 = patch.get_xy()
                centre = (x0 + patch.get_width() / 2, y0 + patch.get_height() / 2)
                found.append(np.array([centre[i]], dtype=float))

    if not found:
        return np.array([], dtype=float)
    values = np.concatenate(found)
    return values[np.isfinite(values)]
