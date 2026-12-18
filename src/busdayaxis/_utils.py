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
    """Mark the places where a ``"busday"`` x axis collapses time.

    A mark goes at the end of each session (overnight, weekend, holiday) in
    the view. In data mode (``data=``), a data gap is marked in the middle of
    its shrunk step. When the view changes (zoom, pan, new limits), the marks
    are drawn again for the new view. A second call replaces the marks of the
    first. If the x axis no longer uses the ``"busday"`` scale, the marks are
    removed at the next view change.

    Parameters
    ----------
    ax : matplotlib.axes.Axes
        Axes whose x axis uses the ``"busday"`` scale.
    style : {"vline", "broken", "both"}, optional
        Kind of mark:

        - ``"vline"``: a thin vertical line at each gap.
        - ``"broken"``: two diagonal slash marks, at the top and bottom of
          the axes, at each gap (as on a broken axis).
        - ``"both"``: the line and the slash marks.
    **kwargs
        Passed to the artists, for example ``color``, ``linewidth``,
        ``linestyle`` (line only), ``alpha`` or ``zorder``. ``size`` is the
        size of the slash marks, in points. If not given, the line is gray,
        0.8 wide and dashed; the slash marks are black, 1.5 wide and size 10.

    Returns
    -------
    list of matplotlib.artist.Artist
        Artists of the marks. The list is updated in place when the marks are
        drawn again.

    Raises
    ------
    ValueError
        If *style* is not one of the values above, or if the x axis of *ax*
        does not use the ``"busday"`` scale.

    Examples
    --------

    .. code-block:: python

        ax.set_xscale("busday", bushours=(9, 17))
        busdayaxis.mark_gaps(ax)                          # thin dashed vlines
        busdayaxis.mark_gaps(ax, style="broken")          # slash marks only
        busdayaxis.mark_gaps(ax, style="both", color="steelblue", alpha=0.4)
    """
    from ._scale import BusdayScale

    if style not in ("vline", "broken", "both"):
        raise ValueError(f"style must be 'vline', 'broken', or 'both', got {style!r}")

    scale = ax.xaxis._scale  # type: ignore[attr-defined]
    if not isinstance(scale, BusdayScale):
        raise ValueError(
            "ax must use the 'busday' scale; call ax.set_xscale('busday', ...) first."
        )

    # Long names (lw -> linewidth), so a default does not clash with an alias.
    from matplotlib import cbook
    from matplotlib.lines import Line2D

    size = kwargs.pop("size", 10)
    kwargs = cbook.normalize_kwargs(kwargs, Line2D)

    old = getattr(ax, _MARKS_ATTR, None)
    if old is not None:
        old.clear()
    marks = _GapMarks(ax, style, size, kwargs)
    setattr(ax, _MARKS_ATTR, marks)
    marks.draw()
    return marks.artists


# The marks of an axes, kept on the axes so a second call can replace them.
_MARKS_ATTR = "_busdayaxis_gap_marks"


class _GapMarks:
    """The gap marks of one axes, drawn again when the view changes."""

    def __init__(self, ax: Axes, style: str, size: float, kwargs: dict) -> None:
        self.ax = ax
        self.style = style
        self.size = size
        self.kwargs = kwargs
        self.artists: list[Artist] = []
        self.busy = False
        self.cid = ax.callbacks.connect("xlim_changed", self._on_view_change)

    def _on_view_change(self, ax: Axes) -> None:
        from ._scale import BusdayScale

        if self.busy:
            return
        if not isinstance(ax.xaxis._scale, BusdayScale):  # type: ignore[attr-defined]
            self.clear()
            return
        self.draw()

    def clear(self) -> None:
        """Remove the marks and stop following the view."""
        self._remove()
        self.ax.callbacks.disconnect(self.cid)
        if getattr(self.ax, _MARKS_ATTR, None) is self:
            delattr(self.ax, _MARKS_ATTR)

    def _remove(self) -> None:
        for artist in self.artists:
            if artist.axes is not None:
                artist.remove()
        self.artists.clear()

    def draw(self) -> None:
        """Draw the marks for the current view, in place of the old ones."""
        self.busy = True
        try:
            self._remove()
            scale = self.ax.xaxis._scale  # type: ignore[attr-defined]
            new = _draw_marks(self.ax, scale, self.style, self.size, self.kwargs)
            self.artists.extend(new)
        finally:
            self.busy = False


def _draw_marks(
    ax: Axes, scale: BusdayScale, style: str, size: float, kwargs: dict
) -> list[Artist]:
    """Draw the marks of *style* at the gaps in the current view."""
    gap_positions = _find_gap_positions(ax, scale)
    artists: list[Artist] = []

    if style in ("vline", "both"):
        kw: dict = {"color": "gray", "linewidth": 0.8, "linestyle": "--"}
        kw.update(kwargs)
        artists.extend(_draw_vline(ax, x, **kw) for x in gap_positions)

    if style in ("broken", "both"):
        kw = {k: v for k, v in kwargs.items() if k != "linestyle"}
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


def _draw_vline(ax: Axes, x: float, **kwargs: Any) -> Artist:
    """Draw a vertical line at busday data coordinate *x*, over the full height.

    As ``ax.axvline``, but through ``add_line``, which asks for no autoscaling:
    the marks are drawn again while Matplotlib autoscales the view.
    """
    from matplotlib.lines import Line2D

    line = Line2D([x, x], [0, 1], transform=ax.get_xaxis_transform(), **kwargs)
    ax.add_line(line)
    return line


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

    from matplotlib.lines import Line2D
    from matplotlib.markers import MarkerStyle

    # add_line, not ax.plot: plot asks for autoscaling (see _draw_vline).
    added: list[Artist] = []
    for y in (0.0, 1.0):
        line = Line2D(
            [x],
            [y],
            transform=trans,
            marker=MarkerStyle(marker),
            markersize=size,
            linestyle="none",
            **kwargs,
        )
        ax.add_line(line)
        added.append(line)
    return added
