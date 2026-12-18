# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Busday x scale for plotnine, as a mizani transform; needs plotnine.

``busday_trans`` maps datetimes to business time; ``scale_x_busday`` is the scale.
"""

from __future__ import annotations

import datetime as dt
import warnings
from dataclasses import KW_ONLY, dataclass, field
from typing import TYPE_CHECKING, Any

import numpy as np
import pandas as pd
from mizani.transforms import trans

from busdayaxis._core import TZ_WARNING, BusdayMap, Ticks, format_ticks

if TYPE_CHECKING:
    from collections.abc import Sequence

    from numpy.typing import ArrayLike, NDArray
    from plotnine import scale_x_continuous

__all__ = ["busday_trans", "scale_x_busday"]

_US_PER_DAY = 86_400_000_000


def _to_naive(x: ArrayLike) -> NDArray[np.datetime64]:
    """Return naive ``datetime64[us]``; time-zone-aware input is read in UTC.

    plotnine passes pandas Series (data columns), lists and tuples of
    datetimes or Timestamps (limits), and numpy arrays (breaks).
    """
    if isinstance(x, np.ndarray) and x.dtype.kind == "M":
        return np.asarray(x, dtype="datetime64[us]")
    s = pd.to_datetime(pd.Series(np.asarray(x, dtype=object).ravel()))
    if s.dt.tz is not None:
        # The rule of the core and of Matplotlib: UTC.
        warnings.warn(TZ_WARNING, UserWarning, stacklevel=3)
        s = s.dt.tz_convert("UTC").dt.tz_localize(None)
    out = s.to_numpy(dtype="datetime64[us]")
    return out.reshape(np.shape(x))


# Lower case, as mizani names its transforms (log_trans, datetime_trans).
@dataclass
class busday_trans(trans):  # noqa: N801
    """Business-time transform for plotnine scales.

    A mizani transform: `BusdayMap.to_busday` maps datetimes to positions,
    and `BusdayMap.from_busday` maps them back. Breaks and labels come from
    one `BusdayMap.ticks` call over the view, so they are the ticks that
    busdayaxis gives Matplotlib. Use it as
    ``scale_x_continuous(trans=busday_trans(...))``, or use `scale_x_busday`.

    Parameters
    ----------
    busday_map : BusdayMap, optional
        The schedule and, in data mode, the data gaps. If not given,
        ``BusdayMap()``, which leaves out weekends.
    freq, fmt : str or None, optional
        Tick frequency and label format, as for `BusdayMap.ticks`.
    minticks, maxticks : int or None, optional
        Fewest and most ticks for the automatic frequency, as for
        `BusdayMap.ticks`.

    Notes
    -----
    The concise labels leave out what all ticks share, for example the
    year. `BusdayMap.ticks` returns this as ``offset``, which a transform
    cannot show; put it in the axis title if needed.

    A timedelta (for example in ``expand``) counts as business time: one
    hour is one business hour.
    """

    busday_map: BusdayMap = field(default_factory=BusdayMap)
    freq: str | None = None
    fmt: str | None = None
    _: KW_ONLY
    minticks: int = 5
    maxticks: int | None = None
    # Not numbers: mizani then puts minor breaks halfway between the major
    # breaks in business time, not in calendar time.
    domain: tuple[Any, Any] = (dt.datetime.min, dt.datetime.max)
    _ticks: Ticks | None = field(default=None, init=False, repr=False, compare=False)

    def transform(self, x: ArrayLike) -> NDArray[np.float64]:
        """Return business-time positions of the datetimes *x*."""
        return self.busday_map.to_busday(_to_naive(x))

    def inverse(self, x: ArrayLike) -> NDArray[np.datetime64]:
        """Return the datetimes at business-time positions *x*."""
        return self.busday_map.from_busday(x)

    def breaks(self, limits: Sequence[Any]) -> NDArray[np.datetime64]:  # type: ignore[override]
        """Return the tick dates between *limits* (datetimes)."""
        lo, hi = _to_naive(list(limits))
        self._ticks = self.busday_map.ticks(
            lo,
            hi,
            freq=self.freq,
            fmt=self.fmt,
            minticks=self.minticks,
            maxticks=self.maxticks,
        )
        return self._ticks.dates

    def format(self, x: ArrayLike) -> list[str]:
        """Return labels for the break dates *x*.

        Breaks from `breaks` get the labels of the same `BusdayMap.ticks`
        call. Other breaks (set by the user) get labels made for them alone.
        """
        dates = _to_naive(x)
        if self._ticks is not None and len(dates):
            known = dict(
                zip(_key(self._ticks.positions), self._ticks.labels, strict=True)
            )
            keys = _key(self.busday_map.to_busday(dates))
            if all(k in known for k in keys):
                return [known[k] for k in keys]
        labels, _ = format_ticks(dates, self.fmt)
        return labels

    def diff_type_to_num(self, x: ArrayLike) -> NDArray[np.float64]:
        """Return timedeltas *x* in axis units (one hour is one business hour)."""
        td = np.asarray(pd.to_timedelta(np.asarray(x, dtype=object).ravel()))
        return td.astype("timedelta64[us]").astype(np.int64) / _US_PER_DAY


def _key(positions: ArrayLike) -> list[float]:
    """Return positions rounded, to match a break with its tick."""
    return np.round(np.asarray(positions, dtype=float), 9).tolist()


def scale_x_busday(
    busday_map: BusdayMap | None = None,
    *,
    freq: str | None = None,
    fmt: str | None = None,
    minticks: int = 5,
    maxticks: int | None = None,
    **kwargs: Any,
) -> scale_x_continuous:
    """Return a plotnine x scale in business time.

    ``ggplot(...) + scale_x_busday(bmap)`` is the same as
    ``ggplot(...) + scale_x_continuous(trans=busday_trans(bmap))``.

    Parameters
    ----------
    busday_map : BusdayMap or None, optional
        The schedule and, in data mode, the data gaps. If None,
        ``BusdayMap()``, which leaves out weekends.
    freq, fmt : str or None, optional
        Tick frequency and label format, as for `BusdayMap.ticks`.
    minticks, maxticks : int or None, optional
        Fewest and most ticks for the automatic frequency, as for
        `BusdayMap.ticks`.
    **kwargs
        Passed to ``plotnine.scale_x_continuous``, for example ``name``,
        ``limits`` or ``expand``. Limits are datetimes.

    Returns
    -------
    plotnine.scale_x_continuous
        Continuous x scale with a `busday_trans`.

    Raises
    ------
    TypeError
        If *kwargs* has ``date_breaks`` or ``date_labels``; use *freq* and
        *fmt*.

    Notes
    -----
    ``xlim()`` and ``lims()`` add a new x scale, which replaces this one (and
    plotnine warns that it replaces the scale). Pass ``limits=`` to this
    function, or zoom with ``coord_cartesian(xlim=...)``.

    Examples
    --------

    .. code-block:: python

        import busdayaxis
        from busdayaxis.plotnine import scale_x_busday
        from plotnine import aes, geom_line, ggplot

        bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-01"])
        ggplot(df, aes("time", "price")) + geom_line() + scale_x_busday(bmap)
    """
    from plotnine import scale_x_continuous

    renamed = {"date_breaks": "freq", "date_labels": "fmt"}
    for name in renamed.keys() & kwargs.keys():
        raise TypeError(
            f"scale_x_busday takes {renamed[name]}= instead of {name}=, for example "
            "freq='2D' (two business days) or fmt='%d %b'."
        )
    bmap = BusdayMap() if busday_map is None else busday_map
    t = busday_trans(bmap, freq=freq, fmt=fmt, minticks=minticks, maxticks=maxticks)
    return scale_x_continuous(trans=t, **kwargs)
