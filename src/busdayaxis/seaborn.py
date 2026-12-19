# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Busday scale for ``seaborn.objects`` (``so.Plot.scale``); needs seaborn.

Classic seaborn (``sns.lineplot``) needs no adapter: set the scale on the axes.
"""

from __future__ import annotations

import datetime as dt
from collections.abc import Callable, Mapping, Sequence
from copy import copy
from dataclasses import KW_ONLY, dataclass, field
from typing import TYPE_CHECKING, Any, cast

import matplotlib.axis as maxis
import numpy as np
from seaborn.objects import Temporal

from busdayaxis._core import HourValue, WeekdayKey, split_busdaycal
from busdayaxis._scale import BusdayScale

if TYPE_CHECKING:
    from numpy.typing import ArrayLike
    from pandas import Series

__all__ = ["Busday"]


class _SeabornBusdayScale(BusdayScale):
    """`BusdayScale` that also accepts seaborn's ``PseudoAxis``."""

    def set_default_locators_and_formatters(self, axis: Any) -> None:
        # seaborn first sets up the scale on a PseudoAxis (no locator
        # getters); the busday locators belong on the real axes only.
        if isinstance(axis, maxis.Axis):
            super().set_default_locators_and_formatters(axis)


@dataclass
class Busday(Temporal):
    """Busday scale for ``seaborn.objects``.

    A scale like ``so.Temporal``: ``so.Plot(...).scale(x=Busday(...))``.
    seaborn sets the busday scale on each axes it draws, facets included.
    Ticks and labels are those of the busday scale; ``.tick()`` and
    ``.label()`` have no effect.

    Parameters
    ----------
    values, norm : None
        Fields of ``so.Temporal`` for semantic scales (colour, size), which a
        coordinate scale does not use. Any other value raises a TypeError,
        so that an argument given by position is not lost.
    bushours, weekmask, holidays, busdaycal, spacing, maxgap : optional
        As for `BusdayScale`.
    data : array_like, "auto" or None, optional
        As for `BusdayScale`. If ``"auto"``, the data gaps come from the
        values that seaborn passes to the scale (in each facet, the values
        it draws).

    Raises
    ------
    TypeError
        If an argument is given by position, or *values* or *norm* is not
        None; the other arguments are keywords.

    Examples
    --------

    .. code-block:: python

        import seaborn.objects as so

        from busdayaxis.seaborn import Busday

        (
            so.Plot(df, x="time", y="price")
            .add(so.Line())
            .scale(x=Busday(bushours=(9, 17)))
        )
    """

    # Fields of so.Temporal, for semantic scales: not used by a coordinate
    # scale, and refused in __post_init__ (a positional argument lands here).
    values: Any = field(default=None, repr=False)
    norm: Any = field(default=None, repr=False)
    _: KW_ONLY
    bushours: (
        tuple[HourValue, HourValue]
        | Sequence[tuple[HourValue, HourValue]]
        | Mapping[
            WeekdayKey,
            tuple[HourValue, HourValue] | Sequence[tuple[HourValue, HourValue]],
        ]
    ) = (0, 24)
    weekmask: ArrayLike | None = None
    holidays: ArrayLike | Sequence[str | dt.date | np.datetime64] | None = None
    busdaycal: np.busdaycalendar | None = None
    data: ArrayLike | str | None = None
    spacing: str = "time"
    maxgap: float | dt.timedelta | np.timedelta64 | None = None
    _busday_scale: BusdayScale = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        """Keep the weekmask and holidays of *busdaycal*, not the object."""
        if self.values is not None or self.norm is not None:
            raise TypeError(
                "Busday takes keyword arguments only, for example "
                f"Busday(bushours=(9, 17)); got {self.values!r} as a positional "
                "argument."
            )
        super().__post_init__()
        # seaborn may copy the scale; numpy.busdaycalendar cannot be copied.
        if self.busdaycal is not None:
            cal = split_busdaycal(self.busdaycal)
            self.weekmask = cal["weekmask"]
            self.holidays = cal.get("holidays")
            self.busdaycal = None

    def _setup(self, data: Series, prop: Any, axis: Any = None) -> Busday:
        new = copy(self)
        auto = isinstance(self.data, str) and self.data == "auto"
        new._busday_scale = _SeabornBusdayScale(
            self.bushours,
            self.weekmask,
            self.holidays,
            self.busdaycal,
            data=data.dropna().to_numpy() if auto else self.data,
            spacing=self.spacing,
            maxgap=self.maxgap,
        )
        return cast("Busday", super(Busday, new)._setup(data, prop, axis))

    def _get_transform(self) -> tuple[Callable, Callable]:
        # seaborn moves the data into the scale's space with *forward* and
        # back with the axis transform: both must be the busday transform.
        transform = self._busday_scale.get_transform()
        return transform.transform, transform.inverted().transform

    def _get_scale(
        self, name: str, forward: Callable, inverse: Callable
    ) -> BusdayScale:
        return self._busday_scale
