# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.

"""Busday axes for plotly, as dicts for ``fig.update_xaxes``; imports no plotly.

``rangebreaks`` cuts time out of a date axis. ``tickvals`` labels a date axis, or a
linear axis of ``BusdayMap.to_busday(dates)`` (equal spacing, ``scattergl``).
``zoom_ticks`` gives a script that relabels the axis on zoom and pan.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

import numpy as np

from busdayaxis._core import (
    _MAXTICKS,
    DAILY,
    FORMATS,
    FREQ_UNIT,
    MINUTELY,
    NEW_UNIT_FORMATS,
    OFFSET_FORMATS,
    RANGE_ERROR,
    ZERO_FORMATS,
    BusdayMap,
    _cut_out,
    _intervals,
    _range,
    _title,
    _view,
    _weekday_from_days,
)
from busdayaxis._core import _zoom_levels as _core_zoom_levels

if TYPE_CHECKING:
    from numpy.typing import ArrayLike, NDArray

__all__ = ["rangebreaks", "tickvals", "zoom_ticks"]


# plotly hides [start, end) of a break, so a point stamped at the close would
# be hidden: each break starts 1 ms after the close.
_AFTER_CLOSE = np.timedelta64(1, "ms")
_AFTER_CLOSE_H = 1 / 3_600_000


def _date_strings(dates: NDArray[np.datetime64]) -> list[str]:
    """Return plotly date strings ("2025-01-06 09:00:00.000000")."""
    return [s.replace("T", " ") for s in np.datetime_as_string(dates, unit="us")]


def _pattern_breaks(busday_map: BusdayMap) -> list[dict] | None:
    """Return pattern rangebreaks if one kind of break covers the schedule.

    Only weekly off-days, or only daily off-hours: then no two breaks
    overlap. plotly.js before 4.3.1 hides the plot when one break overlaps
    two others (plotly.js issue 7270), as weekends and nights do.
    """
    if busday_map.data is not None:
        return None
    if len(busday_map.holidays) > 0:
        return None
    weekmask = busday_map.weekmask
    bushours = busday_map.bushours
    on = [bushours[i] for i in range(7) if weekmask[i]]
    full_day = [(0.0, 24.0)]
    if all(weekmask):
        if on and all(day == full_day for day in on):
            return []  # Nothing to cut out.
        if not on or any(day != on[0] for day in on):
            return None
        intervals = on[0]
        # Off-hours between the sessions and overnight; [e, s] wraps midnight.
        pairs = [
            (intervals[i][1], intervals[i + 1][0]) for i in range(len(intervals) - 1)
        ]
        if not (intervals[-1][1] == 24 and intervals[0][0] == 0):
            pairs.append((intervals[-1][1], intervals[0][0]))
        # plotly disables an hour break with a bound above 24: a close at
        # 24:00 starts its break 1 ms after midnight.
        return [
            {"pattern": "hour", "bounds": [e % 24 + _AFTER_CLOSE_H, s]}
            for e, s in pairs
            if e != s
        ]
    if any(day != full_day for day in on):
        return None
    # Runs of off-days; plotly counts days from Sunday = 0, ours from Monday.
    breaks = []
    for i in range(7):
        if not weekmask[i] and weekmask[i - 1]:
            j = i
            while not weekmask[j % 7]:
                j += 1
            breaks.append(
                {"pattern": "day of week", "bounds": [(i + 1) % 7, (j + 1) % 7]}
            )
    return breaks


def rangebreaks(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
) -> list[dict]:
    """Return plotly ``rangebreaks`` that cut out the time *busday_map* collapses.

    For a plotly date axis: ``fig.update_xaxes(rangebreaks=rangebreaks(...))``.
    Times stay proportional. plotly cuts collapsed time out completely; a
    data gap keeps one typical step, as with ``spacing="time"``.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to cover, in either order. If *start* is an array of dates and
        *end* is None, the first and last date. If both are None, the first
        and last data point in data mode. Only weekly off-days, or only daily
        off-hours, give plotly patterns, which cover any range. Other
        schedules (both, per-day hours, holidays, data gaps) give one break
        per collapsed interval and need a range.

    Returns
    -------
    list of dict
        The rangebreaks. No two breaks overlap: plotly.js before 4.3.1 hides
        the plot when one break overlaps two others.

    Raises
    ------
    ValueError
        If *busday_map* uses ``spacing="equal"``, which rangebreaks cannot
        give (use ``tickvals(..., numeric=True)``), or if a range is needed
        and not given.
    TypeError
        If *start* or *end* holds numbers, not dates.

    Notes
    -----
    Each break starts 1 ms after the close, so that a point stamped at the
    close stays visible: plotly hides the start of a break, not its end.
    WebGL traces (``scattergl``) ignore rangebreaks; plotly express uses
    WebGL for ``px.line`` and ``px.scatter`` with more than 1000 rows unless
    ``render_mode="svg"``.

    Examples
    --------

    .. code-block:: python

        import busdayaxis
        from busdayaxis import plotly as bplotly

        bmap = busdayaxis.BusdayMap(bushours=(9, 17), holidays=["2025-01-01"])
        fig.update_xaxes(rangebreaks=bplotly.rangebreaks(bmap, dates[0], dates[-1]))
    """
    if busday_map.spacing == "equal":
        raise ValueError(
            "rangebreaks keep time proportional and cannot give spacing='equal'; "
            "plot busday_map.to_busday(dates) on a linear axis with tickvals()."
        )
    patterns = _pattern_breaks(busday_map)
    if patterns is not None:
        return patterns
    view = _view(busday_map, start, end)
    if view is None:
        raise ValueError("This schedule needs explicit breaks. " + RANGE_ERROR)
    cuts = _cut_out(busday_map, *view)
    cuts[:, 0] += _AFTER_CLOSE
    cuts = cuts[cuts[:, 1] > cuts[:, 0]]
    return [{"bounds": _date_strings(c)} for c in cuts]


def tickvals(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
    *,
    numeric: bool = False,
    freq: str | None = None,
    fmt: str | None = None,
    minticks: int = 5,
    maxticks: int | None = None,
    title: str | None = None,
) -> dict:
    """Return plotly axis settings for the ticks of `BusdayMap.ticks`.

    For ``fig.update_xaxes(**tickvals(...))``. The labels are the concise
    labels that busdayaxis gives Matplotlib. The offset text (the year or
    date that the labels leave out) is the axis title.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range to label, in either order. If *start* is an array of dates and
        *end* is None, the first and last date. If both are None, the first
        and last data point in data mode.
    numeric : bool, optional
        If True, the tick values are axis positions, for x values from
        ``busday_map.to_busday(dates)``, and the result also sets the axis
        type and range. If False, the tick values are dates, for a date axis.
    freq, fmt : str or None, optional
        Tick frequency and label format, as for `BusdayMap.ticks`.
    minticks, maxticks : int or None, optional
        Fewest and most ticks for the automatic frequency, as for
        `BusdayMap.ticks`.
    title : str or None, optional
        Axis title. If None, the offset text: the year or date that the
        labels leave out. If given, the title, then the offset text after a
        comma.

    Returns
    -------
    dict
        Keyword arguments for ``fig.update_xaxes``.

    Raises
    ------
    ValueError
        If no range is given, or as for `BusdayMap.ticks`.
    TypeError
        If *start* or *end* holds numbers, not dates.

    Notes
    -----
    On a point that lies on a tick, plotly shows the tick label on hover, not
    the date. On a date axis, a date format in the ``hovertemplate`` of the
    trace shows the date everywhere, for example ``"%{x|%d %b %Y}"``.
    """
    lo, hi = _range(busday_map, start, end)
    ticks = busday_map.ticks(
        lo, hi, freq=freq, fmt=fmt, minticks=minticks, maxticks=maxticks
    )
    settings: dict = {"tickmode": "array", "ticktext": ticks.labels}
    if numeric:
        settings["tickvals"] = ticks.positions.tolist()
        settings["type"] = "linear"
        pos_lo, pos_hi = busday_map.to_busday(np.array([lo, hi]))
        settings["range"] = [float(pos_lo), float(pos_hi)]
    else:
        # A day start (00:00) lies in cut-out time, where plotly hides ticks;
        # draw it where its position is, at the session open.
        settings["tickvals"] = _date_strings(busday_map.from_busday(ticks.positions))
    text = _title(title, ticks.offset)
    if text:
        settings["title"] = {"text": text}
    return settings


# zoom_ticks: the most ticks one level may have over the whole range. Finer
# levels are left out; zoomed in further, the finest level stays.
_ZOOM_MAX_TICKS = 5000
_ZERO_PART = [0, 1, 1, 0, 0, 0]


def zoom_ticks(
    busday_map: BusdayMap,
    start: ArrayLike | None = None,
    end: ArrayLike | None = None,
    *,
    fmt: str | None = None,
    minticks: int = 5,
    maxticks: int | None = None,
    title: str | None = None,
    axis: str = "xaxis",
) -> str:
    """Return a script that gives the axis new busdayaxis ticks on zoom and pan.

    `tickvals` labels the axis once, for one range. This script runs in the
    browser and labels the axis again after each zoom or pan, as
    `BusdayMap.ticks` would label the new range. Pass it to plotly as
    ``post_script``. It works on a date axis with `rangebreaks` and on a
    numeric axis of ``busday_map.to_busday(dates)``.

    Parameters
    ----------
    busday_map : BusdayMap
        The schedule and, in data mode, the data gaps.
    start, end : datetime-like, array of datetimes or None, optional
        Range of the ticks, in either order. If *start* is an array of dates
        and *end* is None, the first and last date. If both are None, the
        first and last data point in data mode. A view beyond the range
        gets no ticks there.
    fmt : str or None, optional
        strftime format for every label. If None, concise labels, as
        `BusdayMap.ticks` makes them.
    minticks, maxticks : int or None, optional
        Fewest and most ticks for the automatic frequency, as for
        `BusdayMap.ticks`.
    title : str or None, optional
        Axis title. If None, the offset text: the year or date that the
        labels leave out. If given, the title, then the offset text after a
        comma.
    axis : str, optional
        The plotly axis to label, for example ``"xaxis2"`` in a subplot.

    Returns
    -------
    str
        JavaScript for the ``post_script`` argument of ``fig.show``,
        ``fig.write_html`` or ``fig.to_html``.

    Raises
    ------
    ValueError
        If no range is given, or as for `BusdayMap.ticks`.
    TypeError
        If *start* or *end* holds numbers, not dates.

    Notes
    -----
    Python computes the ticks of each frequency (years down to minutes) over
    the whole range; the script picks the frequency that fits the view and
    labels its ticks. A frequency with more than 5000 ticks over the range,
    as estimated from the business time, is left out; zoomed in further,
    the finest frequency stays. The script grows with the range: about
    0.2 MB for a month of business hours, below 1 MB for ten years.

    The default renderer of JupyterLab and VS Code (``plotly_mimetype``)
    does not run scripts: use ``fig.show(renderer="browser",
    post_script=...)``, or show ``fig.to_html(post_script=...)`` with
    ``IPython.display.HTML``. Dash runs no ``post_script``: there, call
    `tickvals` in a callback on ``relayoutData``.

    Examples
    --------

    .. code-block:: python

        from busdayaxis import plotly as bplotly

        fig.update_xaxes(
            rangebreaks=bplotly.rangebreaks(busday_map, dates),
            **bplotly.tickvals(busday_map, dates),
        )
        fig.show(post_script=bplotly.zoom_ticks(busday_map, dates))
    """
    lo, hi = _range(busday_map, start, end)
    data: dict[str, object] = {
        "axis": axis,
        "title": title,
        "minticks": minticks,
        "maxticks": maxticks,
        "most": [_MAXTICKS[unit] for unit in range(6)],
        "map": _zoom_map(busday_map, lo, hi),
        "levels": _zoom_levels(busday_map, lo, hi, fmt),
        "formats": {
            "plain": FORMATS,
            "zero": ZERO_FORMATS,
            # The first tick in a new year (month ticks) or month (day ticks).
            "newUnit": [*NEW_UNIT_FORMATS, *ZERO_FORMATS[3:]],
            "offset": OFFSET_FORMATS,
            "zeroPart": _ZERO_PART,
        },
    }
    per_week = int(np.count_nonzero(busday_map.weekmask))
    data["intervals"] = [_intervals(unit, per_week) for unit in range(6)]
    # A "</script>" in a label or title would end the page's script block;
    # "<\/" is the same string to JavaScript.
    text = json.dumps(data, separators=(",", ":")).replace("</", "<\\/")
    script = _ZOOM_JS.replace("__DATA__", text)
    return script


def _zoom_map(busday_map: BusdayMap, lo: np.datetime64, hi: np.datetime64) -> dict:
    """Return the knots of time (ms) to axis position, and the business days.

    Between two knots the map is linear: the knots are each session's open
    and close and, in data mode, the data points.
    """
    one = np.timedelta64(1, "D")
    days = np.arange(
        lo.astype("datetime64[D]") - one, hi.astype("datetime64[D]") + 2 * one
    )
    days = days[
        np.is_busday(days, weekmask=busday_map.weekmask, holidays=busday_map.holidays)
    ]
    weekday = _weekday_from_days(days)
    hour = np.timedelta64(3_600_000_000, "us")
    edges = [np.array([lo, hi], dtype="datetime64[us]")]
    for wd, intervals in busday_map.bushours.items():
        on_day = days[weekday == wd].astype("datetime64[us]")
        for s, e in intervals:
            edges.append(on_day + (s * hour).astype("timedelta64[us]"))
            edges.append(on_day + (e * hour).astype("timedelta64[us]"))
    knots = busday_map._knots
    if knots is not None:
        edges.append(knots.x.astype("datetime64[us]"))
    times = np.unique(np.concatenate(edges))
    times = times[~np.isnat(times)]
    pos = busday_map.to_busday(times)
    ms = times.astype("datetime64[ms]").astype(np.int64)
    return {
        "ms": ms.tolist(),
        "pos": np.round(pos, 12).tolist(),
        "days": days.astype(np.int64).tolist(),
    }


def _zoom_levels(
    busday_map: BusdayMap, lo: np.datetime64, hi: np.datetime64, fmt: str | None
) -> list[dict]:
    """Return the ticks of each frequency over the range, coarse to fine.

    Each tick carries the label variants that `format_ticks` chooses from,
    and the flags the choice needs, so the script only chooses.
    """
    day_starts = busday_map._filter_ticks(
        busday_map._candidates(lo, hi, DAILY, 1), day_level=True
    )
    levels = []
    for unit, interval, ticks in _core_zoom_levels(
        busday_map, lo, hi, _ZOOM_MAX_TICKS, finest=MINUTELY
    ):
        dates = ticks.dates
        partner = np.full(len(dates), -1, dtype=np.int64)
        if unit > DAILY:
            freq = f"{interval}{FREQ_UNIT[unit]}"
            dates, partner = _with_hidden(busday_map, dates, lo, day_starts, freq)
        levels.append(
            _zoom_level(busday_map, dates, partner, unit, interval, fmt, day_starts)
        )
    return levels


def _with_hidden(
    busday_map: BusdayMap,
    dates: NDArray[np.datetime64],
    lo: np.datetime64,
    day_starts: NDArray[np.datetime64],
    freq: str,
) -> tuple[NDArray[np.datetime64], NDArray[np.int64]]:
    """Add the ticks that the next day start hides, and their day start (ms).

    A day start (00:00) sits at the position of the close before it, and
    near it the ticks of the closing hour are dropped. A view that ends at
    the close, without the day start, has them: `BusdayMap.ticks` up to
    just before the day start gives them. The others get -1.
    """
    starts = np.sort(dates[np.isin(dates, day_starts)])
    one = np.timedelta64(1, "us")
    hidden, partner = [], []
    for k, start in enumerate(starts):
        before = starts[k - 1] if k > 0 else lo
        if before >= start:
            continue
        near = busday_map.ticks(before, start - one, freq=freq).dates
        extra = near[~np.isin(near, dates)]
        hidden.append(extra)
        partner.append(
            np.full(len(extra), start.astype("datetime64[ms]").astype(np.int64))
        )
    if not hidden:
        return dates, np.full(len(dates), -1, dtype=np.int64)
    all_dates = np.concatenate([dates, *hidden])
    all_partner = np.concatenate([np.full(len(dates), -1, dtype=np.int64), *partner])
    # By axis position, then by date: a hidden tick before its day start.
    pos = np.round(busday_map.to_busday(all_dates), 12)
    order = np.lexsort((all_dates, pos))
    return all_dates[order], all_partner[order]


def _zoom_level(
    busday_map: BusdayMap,
    dates: NDArray[np.datetime64],
    partner: NDArray[np.int64],
    unit: int,
    interval: int,
    fmt: str | None,
    day_starts: NDArray[np.datetime64],
) -> dict:
    """Return one frequency's ticks: positions, dates and the flags for labels.

    The script makes the concise labels from the dates; with *fmt*, the
    labels come from Python.
    """
    positions = busday_map.to_busday(dates)
    own = dates.astype("datetime64[ms]")
    # A day start (00:00) is drawn at the session open, as tickvals does.
    drawn = busday_map.from_busday(positions).astype("datetime64[ms]")
    if unit > 2:
        starts = np.isin(dates, day_starts)
    elif unit == 2:
        starts = busday_map._opens_month(dates)
    else:
        starts = np.zeros(len(dates), dtype=bool)
    level = {
        "unit": unit,
        "interval": interval,
        "x": np.round(positions, 12).tolist(),
        # The tick's own date: a day start (00:00) is later than the close
        # it is drawn at, so it does not belong to a view that ends there.
        "own": own.astype(np.int64).tolist(),
        # Where the tick is drawn, if not at its own date.
        "at": {
            i: int(d)
            for i, d in enumerate(drawn.astype(np.int64))
            if drawn[i] != own[i]
        },
        # Ticks that open a unit (a day start, the first business day of
        # a month): they get the label of the larger unit.
        "st": np.flatnonzero(starts).tolist(),
        # A hidden tick: shown only if this day start (ms) is not.
        "hid": {i: int(p) for i, p in enumerate(partner) if p >= 0},
    }
    if fmt is not None:
        py = dates.astype("datetime64[us]").astype(object)
        level["lab"] = [t.strftime(fmt) for t in py]
    return level


# The script: the level choice of BusdayMap._freq and the label choice of
# format_ticks, on data that Python prepared. plotly puts the plot's id in
# {plot_id}.
_ZOOM_JS = r"""
(function () {
  var gd = document.getElementById('{plot_id}');
  var D = __DATA__, M = D.map, busy = false;
  function interp(xs, ys, x, right) {
    // Linear between knots; at a flat step of xs, the right end if right.
    var lo = 0, hi = xs.length - 1;
    if (x <= xs[0]) return ys[0];
    if (x >= xs[hi]) return ys[hi];
    while (hi - lo > 1) {
      var mid = (lo + hi) >> 1;
      if (right ? xs[mid] <= x + 1e-9 : xs[mid] < x - 1e-9) lo = mid; else hi = mid;
    }
    var d = xs[hi] - xs[lo];
    return d <= 0 ? ys[lo] : ys[lo] + (ys[hi] - ys[lo]) * (x - xs[lo]) / d;
  }
  function toMs(v) {
    if (typeof v === 'number') return v;
    var m = /(\d+)-(\d+)-(\d+)(?:[ T](\d+):(\d+)(?::(\d+(?:\.\d+)?))?)?/.exec(v);
    var sec = m[6] ? parseFloat(m[6]) : 0;
    return Date.UTC(+m[1], +m[2] - 1, +m[3], +(m[4] || 0), +(m[5] || 0)) + sec * 1000;
  }
  function counts(pa, pb, aMs, bMs) {
    var a = new Date(aMs), b = new Date(bMs);
    var months = (b.getUTCFullYear() * 12 + b.getUTCMonth())
      - (a.getUTCFullYear() * 12 + a.getUTCMonth());
    var da = Math.floor(a.getTime() / 864e5), db = Math.floor(b.getTime() / 864e5);
    var days = M.days.filter(function (d) { return d >= da && d < db; }).length;
    var hours = (pb - pa) * 24;
    return [Math.floor(months / 12), months, days, hours, hours * 60, hours * 3600];
  }
  function choose(pa, pb, aMs, bMs) {
    var c = counts(pa, pb, aMs, bMs), unit = 5, interval = 1;
    for (var u = 0; u < 6; u++) {
      if (c[u] < D.minticks) continue;
      var most = D.maxticks === null ? D.most[u] : D.maxticks, iv = D.intervals[u];
      for (var k = 0; k < iv.length; k++) {
        interval = iv[k];
        if (c[u] <= interval * (most - 1)) break;
      }
      unit = u;
      break;
    }
    var levels = D.levels;
    for (var i = 0; i < levels.length; i++) {
      if (levels[i].unit === unit && levels[i].interval === interval) return levels[i];
    }
    // Finer than the levels kept: the finest kept.
    var finest = levels[0];
    levels.forEach(function (lv) {
      var finer = lv.unit === finest.unit && lv.interval < finest.interval;
      if (lv.unit > finest.unit || finer) finest = lv;
    });
    return finest;
  }
  var MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
                'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  function parts(ms) {
    var t = new Date(ms);
    return [t.getUTCFullYear(), t.getUTCMonth() + 1, t.getUTCDate(),
            t.getUTCHours(), t.getUTCMinutes(), t.getUTCSeconds()];
  }
  function two(n) { return (n < 10 ? '0' : '') + n; }
  function strftime(p, f) {
    // The codes of the core's formats: %Y %b %d %H %M %S.
    return f.replace(/%([YbdHMS])/g, function (_, c) {
      return {Y: String(p[0]), b: MONTHS[p[1] - 1], d: two(p[2]),
              H: two(p[3]), M: two(p[4]), S: two(p[5])}[c];
    });
  }
  function label(lv, idx) {
    if (lv.lab) return {text: idx.map(function (i) { return lv.lab[i]; }), offset: ''};
    var L = lv.unit, F = D.formats, ups = {}, text = [], showOffset = true;
    var st = {};
    lv.st.forEach(function (i) { st[i] = true; });
    var P = idx.map(function (i) { return parts(lv.own[i]); });
    P.forEach(function (p) { ups[L > 0 ? p[L - 1] : 0] = true; });
    var crosses = (L === 1 || L === 2) && Object.keys(ups).length > 1;
    idx.forEach(function (i, n) {
      var p = P[n];
      if (L < 2 && p[L] === 1) showOffset = false;
      var newUnit = false;
      var key = p.slice(0, L).join();
      if (L > 0 && n > 0) newUnit = key !== P[n - 1].slice(0, L).join();
      else if (L > 0) newUnit = crosses;
      if (L > 3 && st[i]) text.push(strftime(p, F.zero[3]));
      else if (p[L] === F.zeroPart[L] || st[i]) text.push(strftime(p, F.zero[L]));
      else if (newUnit) text.push(strftime(p, F.newUnit[L]));
      else text.push(strftime(p, F.plain[L]));
    });
    var offset = showOffset && idx.length ? strftime(P[P.length - 1], F.offset[L]) : '';
    return {text: text, offset: offset};
  }
  function update() {
    var ax = gd._fullLayout[D.axis], isDate = ax.type === 'date';
    var aMs, bMs, pa, pb;
    if (isDate) {
      var t = ax.range.map(toMs);
      aMs = Math.min(t[0], t[1]);
      bMs = Math.max(t[0], t[1]);
      pa = interp(M.ms, M.pos, aMs, true);
      pb = interp(M.ms, M.pos, bMs, true);
    } else {
      pa = Math.min(ax.range[0], ax.range[1]);
      pb = Math.max(ax.range[0], ax.range[1]);
      // A close and the next open share a position: the view starts at
      // the open and ends at the close.
      aMs = interp(M.pos, M.ms, pa, true);
      bMs = interp(M.pos, M.ms, pb, false);
    }
    var lv = choose(pa, pb, aMs, bMs), idx = [];
    lv.x.forEach(function (x, i) {
      if (x < pa - 1e-9 || x > pb + 1e-9 || lv.own[i] > bMs + 1) return;
      if (i in lv.hid && lv.hid[i] <= bMs + 1) return;  // its day start is shown
      idx.push(i);
    });
    var lab = label(lv, idx);
    var title = lab.offset;
    if (D.title !== null) title = lab.offset ? D.title + ', ' + lab.offset : D.title;
    var change = {};
    change[D.axis + '.tickmode'] = 'array';
    change[D.axis + '.tickvals'] = idx.map(function (i) {
      // Date strings, as tickvals gives them: plotly misplaces numbers
      // on a date axis with rangebreaks.
      if (!isDate) return lv.x[i];
      var at = i in lv.at ? lv.at[i] : lv.own[i];
      return new Date(at).toISOString().replace('T', ' ').replace('Z', '');
    });
    change[D.axis + '.ticktext'] = lab.text;
    change[D.axis + '.title.text'] = title;
    busy = true;
    var done = function () { busy = false; };
    Plotly.relayout(gd, change).then(done, done);
  }
  gd.on('plotly_relayout', function () { if (!busy) update(); });
  update();
})();
"""
