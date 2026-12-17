# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""seaborn.objects adapter: a busday scale for ``so.Plot.scale``.

``Busday`` is a ``seaborn.objects`` scale, like ``so.Temporal``: seaborn sets
the busday scale on every axes it draws, facets included. Classic seaborn
(``sns.lineplot``) needs no adapter: set the scale on the axes. Needs seaborn.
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

from busdayaxis._core import HourValue, WeekdayKey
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
    """A busday scale for ``seaborn.objects``.

    Use it as ``so.Plot(...).scale(x=Busday(bushours=(9, 17)))``. seaborn
    then sets ``set_xscale("busday", ...)`` on each axes it draws, so the
    time the schedule leaves out does not take space. Ticks and labels are
    those of the busday scale; ``.tick()`` and ``.label()`` have no effect.

    Parameters
    ----------
    bushours, weekmask, holidays, busdaycal, spacing, maxgap
        As for `BusdayScale`.
    data : array-like, "auto" or None
        As for `BusdayScale`. ``"auto"`` takes the data gaps from the values
        seaborn passes to the scale (in each facet, the values it draws).

    Examples
    --------
    ```python
    import seaborn.objects as so

    from busdayaxis.seaborn import Busday

    (
        so.Plot(df, x="time", y="price")
        .add(so.Line())
        .scale(x=Busday(bushours=(9, 17)))
    )
    ```
    """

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
