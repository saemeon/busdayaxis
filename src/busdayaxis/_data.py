# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Data mode of the busday scale: leave out the time where there is no data."""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass
from typing import TYPE_CHECKING

import matplotlib.axis as maxis
import matplotlib.patches as mpatches
import matplotlib.transforms as mtransforms
import numpy as np

from busdayaxis._dates import datetime64_to_num

if TYPE_CHECKING:
    from matplotlib.axes import Axes
    from matplotlib.axis import Axis
    from numpy.typing import ArrayLike, NDArray

SPACINGS = ("time", "equal")

# Artists that mark_gaps adds carry this attribute, so that a later
# data="auto" snapshot does not read the gap marks as data.
GAP_MARK_ATTR = "_busdayaxis_gap_mark"


@dataclass(frozen=True)
class Knots:
    """Data points in business time and their positions on the axis.

    ``x`` are Matplotlib date numbers, ``u`` the same points after the
    explicit settings collapsed their off-times, ``v`` the axis positions.
    ``gap[k]`` is True if the step from point ``k`` to ``k + 1`` is a gap.
    ``bu`` and ``bv`` are the break points of the piecewise-linear map from
    ``u`` to ``v``: the data points plus two points inside each gap.
    """

    x: NDArray[np.float64]
    u: NDArray[np.float64]
    v: NDArray[np.float64]
    gap: NDArray[np.bool_]
    bu: NDArray[np.float64]
    bv: NDArray[np.float64]


def to_date_numbers(values: ArrayLike) -> NDArray[np.float64]:
    """Return Matplotlib date numbers for datetimes or date numbers."""
    arr = np.asarray(values)
    if arr.dtype.kind in "fiu":
        return arr.astype(float).ravel()
    return datetime64_to_num(np.asarray(values, dtype="datetime64[us]").ravel())


def to_days(maxgap: float | dt.timedelta | np.timedelta64) -> float:
    """Return *maxgap* in days (the unit of Matplotlib date numbers)."""
    if isinstance(maxgap, dt.timedelta | np.timedelta64):
        us = np.asarray(maxgap, dtype="timedelta64[us]").astype(np.int64)
        return float(us) / 86_400e6
    return float(maxgap)


def build_knots(
    x: NDArray[np.float64],
    u: NDArray[np.float64],
    *,
    maxgap: float | None,
    spacing: str,
) -> Knots | None:
    """Return the knots of the data mode, or None if there are fewer than two.

    Points that the explicit settings map to the same business time (for
    example two times in one night) count once.
    """
    finite = np.isfinite(x) & np.isfinite(u)
    x, u = x[finite], u[finite]
    order = np.argsort(u, kind="stable")
    u, first = np.unique(u[order], return_index=True)
    x = x[order][first]
    if len(u) < 2:
        return None

    step = np.diff(u)
    # The upper quartile, not the median: in data with 30-minute mornings and
    # hourly afternoons, the hourly steps are not gaps.
    typical = float(np.quantile(step, 0.75, method="lower"))
    limit = 1.5 * typical if maxgap is None else maxgap
    gap = step > limit
    # A gap keeps the width of one typical step, so the seam stays visible.
    # Half a step next to each data point stays to scale (a bar centred on
    # the point keeps its shape); the time between the two halves is cut out.
    edge = np.minimum(typical, step) / 2
    if spacing == "equal":
        width = np.where(gap, 2 * edge, typical)
    else:
        width = np.where(gap, 2 * edge, step)
    v = u[0] + np.concatenate(([0.0], np.cumsum(width)))

    k = np.nonzero(gap)[0]
    bu = np.concatenate((u, u[k] + edge[k], u[k + 1] - edge[k]))
    bv = np.concatenate((v, v[k] + edge[k], v[k + 1] - edge[k]))
    order = np.argsort(bu, kind="stable")
    return Knots(x=x, u=u, v=v, gap=gap, bu=bu[order], bv=bv[order])


def _interp(
    values: NDArray[np.float64], xp: NDArray[np.float64], fp: NDArray[np.float64]
) -> NDArray[np.float64]:
    """Interpolate piecewise linearly; extrapolate with slope 1 at both ends."""
    out = np.interp(values, xp, fp)
    out = np.where(values < xp[0], fp[0] + (values - xp[0]), out)
    out = np.where(values > xp[-1], fp[-1] + (values - xp[-1]), out)
    return out


class DataGapTransform(mtransforms.Transform):
    """Business time -> axis position: shrink the data gaps."""

    input_dims = 1
    output_dims = 1
    is_separable = True

    def __init__(self, knots: Knots, *, inverse: bool = False) -> None:
        super().__init__()
        self._knots = knots
        self._inverse = inverse

    def transform_non_affine(self, values: ArrayLike) -> ArrayLike:
        values = np.asarray(values, dtype=float)
        k = self._knots
        xp, fp = (k.bv, k.bu) if self._inverse else (k.bu, k.bv)
        return _interp(values.ravel(), xp, fp).reshape(values.shape)

    def inverted(self) -> DataGapTransform:
        return DataGapTransform(self._knots, inverse=not self._inverse)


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
