# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from busdayaxis._data import GAP_MARK_ATTR
from busdayaxis._dates import datetime64_to_num, num_to_datetime64

if TYPE_CHECKING:
    from matplotlib.artist import Artist
    from matplotlib.axes import Axes

    from busdayaxis._scale import BusdayScale


# ── mark_gaps ─────────────────────────────────────────────────────────────────


def mark_gaps(
    ax: Axes,
    style: str = "vline",
    **kwargs: Any,
) -> list[Artist]:
    """Mark session-boundary gaps on a ``"busday"``-scale axis.

    Draws a visual indicator at every point where the axis collapses a gap
    (end of a session, overnight, weekend, holiday). Useful for signalling
    to the reader that time has been removed. In data mode (``data=``), a
    data gap is marked in the middle of its shrunk step.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axis that must already use the ``"busday"`` scale.
    style : {"vline", "broken", "both"}, default ``"vline"``
        Visual style:

        - ``"vline"`` — a thin vertical line at each seam.
        - ``"broken"`` — two diagonal slash marks at the top and bottom of
          the axes at each seam (traditional broken-axis convention).
        - ``"both"`` — vline and broken marks combined.
    **kwargs
        Forwarded to the underlying artists. Useful keys:

        - ``color`` (default ``"gray"`` for vline, ``"k"`` for broken)
        - ``linewidth`` (default ``0.8`` for vline, ``1.5`` for broken)
        - ``linestyle`` — vline only (default ``"--"``)
        - ``alpha``
        - ``zorder``
        - ``size`` — broken only, size of the slash marks in points
          (default ``10``)

    Returns
    -------
    list of matplotlib artists
        All artists added to the axes, so the caller can adjust them later.

    Examples
    --------
    ```python
    ax.set_xscale("busday", bushours=(9, 17))
    busdayaxis.mark_gaps(ax)                          # thin dashed vlines
    busdayaxis.mark_gaps(ax, style="broken")          # slash marks only
    busdayaxis.mark_gaps(ax, style="both", color="steelblue", alpha=0.4)
    ```
    """
    from ._scale import BusdayScale

    if style not in ("vline", "broken", "both"):
        raise ValueError(f"style must be 'vline', 'broken', or 'both', got {style!r}")

    scale = ax.xaxis._scale  # type: ignore[attr-defined]
    if not isinstance(scale, BusdayScale):
        raise ValueError(
            "ax must use the 'busday' scale; call ax.set_xscale('busday', ...) first."
        )

    gap_positions = _find_gap_positions(ax, scale)
    if not gap_positions:
        return []

    artists: list[Artist] = []

    if style in ("vline", "both"):
        kw: dict = {"color": "gray", "linewidth": 0.8, "linestyle": "--"}
        kw.update({k: v for k, v in kwargs.items() if k != "size"})
        artists.extend(ax.axvline(x=x, **kw) for x in gap_positions)

    if style in ("broken", "both"):
        size = kwargs.get("size", 10)
        kw = {k: v for k, v in kwargs.items() if k not in ("size", "linestyle", "ls")}
        kw.setdefault("color", "k")
        kw.setdefault("linewidth", 1.5)
        for x in gap_positions:
            artists.extend(_draw_broken_marks(ax, x, size=size, **kw))

    for artist in artists:
        setattr(artist, GAP_MARK_ATTR, True)
    return artists


def _find_gap_positions(ax: Axes, scale: BusdayScale) -> list[float]:
    """Return the sorted date-number positions of all gaps in the current view."""
    vmin, vmax = ax.get_xlim()  # matplotlib date numbers (data coords)
    lo, hi = num_to_datetime64([vmin, vmax])
    gaps = scale.busday_map.gaps(lo, hi)
    return sorted(round(float(x), 10) for x in datetime64_to_num(gaps))


def _draw_broken_marks(
    ax: Axes,
    x: float,
    size: float = 10,
    **kwargs: Any,
) -> list[Artist]:
    """Draw diagonal slash marks at busday data coordinate *x*."""
    from matplotlib.transforms import blended_transform_factory

    kwargs.setdefault("clip_on", False)

    # Blended transform: x in data (busday) coords, y in axes fraction.
    trans = blended_transform_factory(ax.transData, ax.transAxes)

    # Marker: a diagonal slash. d controls the lean — 0.4 gives a clear
    # visual break without being too wide.
    d = 0.4
    marker = [(-1, -d), (1, d)]

    added: list[Artist] = []
    for y in (0.0, 1.0):
        (line,) = ax.plot(
            [x],
            [y],
            transform=trans,
            marker=marker,
            markersize=size,
            linestyle="none",
            **kwargs,
        )
        added.append(line)
    return added
