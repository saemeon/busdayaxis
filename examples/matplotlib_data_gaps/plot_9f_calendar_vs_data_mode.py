"""Calendar or Data Mode
=====================

The busday scale can learn the time to leave out in two ways:

- Calendar: you give ``bushours``, ``weekmask`` and ``holidays``.
- Data mode: ``data="auto"`` finds the gaps in the data.

Each row below shows the same data twice: the calendar on the left, the data
mode on the right. The titles say what each side was given. Below each row,
the largest difference between the two sides: the positions of all data
points, scaled to 0 to 1 over the data, in % of the axis width.

When the calendar knows every gap, the two sides agree to within about 1 %.
Data mode keeps one typical step at each gap, so that the seam stays visible;
this is the small difference. The two sides differ more when the data has a gap
that the calendar does not know, or when the steps of the data change.

Core code:

.. code-block:: python

    ax.plot(dates, prices)
    ax.set_xscale("busday", bushours=(9, 17.5), holidays=easter)  # calendar
    ax.set_xscale("busday", data="auto")                          # data mode

"""

# %%
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import busdayaxis

rng = np.random.default_rng(3)


def sessions(days, freq, start, end):
    """Return the times from *start* to *end* o'clock on each of *days*."""
    stamps = [
        pd.date_range(
            day + pd.Timedelta(hours=start), day + pd.Timedelta(hours=end), freq=freq
        )
        for day in days
    ]
    return pd.DatetimeIndex(np.concatenate(stamps))


def compare(dates, calendar, left, right="data='auto'", data_kwargs=None, marks=True):
    """Plot *dates* with the *calendar* on the left and data mode on the right."""
    data_kwargs = data_kwargs or {}
    prices = 100 * np.cumprod(1 + rng.normal(0, 0.003, len(dates)))
    _, axes = plt.subplots(1, 2, figsize=(11, 2.6), sharey=True)
    for ax, kwargs, title in zip(
        axes, [calendar, {"data": "auto", **data_kwargs}], [left, right], strict=True
    ):
        ax.plot(dates, prices, linewidth=1)
        ax.set_xscale("busday", **kwargs)
        if marks:
            busdayaxis.mark_gaps(ax, alpha=0.6)
        ax.set_title(title, fontsize=9)
    plt.tight_layout()

    data_map = {"data": dates, **data_kwargs}
    positions = [
        busdayaxis.BusdayMap(**kwargs).to_busday(dates)
        for kwargs in (calendar, data_map)
    ]
    scaled = [(p - p[0]) / (p[-1] - p[0]) for p in positions]
    largest = np.max(np.abs(scaled[0] - scaled[1]))
    print(f"Largest difference: {100 * largest:.1f} % of the axis width")


easter = pd.to_datetime(["2024-03-29", "2024-04-01"])  # Good Friday, Easter Monday
march = pd.bdate_range("2024-03-25", "2024-04-05").difference(easter)

# %%
# Half-hourly prices, 09:00 to 17:30
# ----------------------------------
#
# The two sides agree: data mode finds the nights, the weekend and Easter.

compare(
    sessions(march, "30min", 9, 17.5),
    {"bushours": (9, 17.5), "holidays": easter},
    "bushours=(9, 17.5), holidays=Easter",
)

# %%
# Trades at random times
# ----------------------
#
# The steps between trades vary; data mode still cuts only the nights, the
# weekend and Easter.

trades = []
for day in march:
    start = day + pd.Timedelta(hours=9)
    times = start + pd.to_timedelta(np.cumsum(rng.exponential(240, 200)), unit="s")
    trades.extend(times[times <= day + pd.Timedelta(hours=17.5)])
compare(
    pd.DatetimeIndex(trades),
    {"bushours": (9, 17.5), "holidays": easter},
    "bushours=(9, 17.5), holidays=Easter",
)

# %%
# Daily closes
# ------------
#
# One point a day: the two sides are the same.

compare(
    pd.bdate_range("2024-03-04", "2024-04-26").difference(easter)
    + pd.Timedelta(hours=17.5),
    {"holidays": easter},
    "holidays=Easter",
)

# %%
# Lunch break: two sessions a day
# -------------------------------
#
# Data mode finds the lunch break as well as the nights.

morning_and_afternoon = sessions(march, "15min", 9, 17.5)
compare(
    morning_and_afternoon[
        (morning_and_afternoon.hour < 12) | (morning_and_afternoon.hour >= 13)
    ],
    {"bushours": [(9, 12), (13, 17.5)], "holidays": easter},
    "bushours=[(9, 12), (13, 17.5)], holidays=Easter",
)

# %%
# Different hours per weekday: a short Friday
# -------------------------------------------
#
# Friday closes at 13:00. Both sides give Friday the width of its 4 hours.

june = pd.bdate_range("2024-06-03", "2024-06-14")
friday_hours = {
    "bushours": {
        "Mon": (9, 17.5),
        "Tue": (9, 17.5),
        "Wed": (9, 17.5),
        "Thu": (9, 17.5),
        "Fri": (9, 13),
    }
}
short_friday = pd.DatetimeIndex(
    np.concatenate(
        [
            sessions([day], "30min", 9, 13 if day.weekday() == 4 else 17.5)
            for day in june
        ]
    )
)
compare(
    short_friday,
    friday_hours,
    "bushours={'Mon': (9, 17.5), ..., 'Fri': (9, 13)}",
)

# %%
# Exchange holidays: Christmas and New Year
# -----------------------------------------
#
# Four holidays in three weeks; data mode leaves them out without a list.

christmas = pd.to_datetime(["2024-12-24", "2024-12-25", "2024-12-26", "2025-01-01"])
december = pd.bdate_range("2024-12-16", "2025-01-10").difference(christmas)
compare(
    sessions(december, "h", 9, 17),
    {"bushours": (9, 17), "holidays": christmas},
    "bushours=(9, 17), holidays=Christmas and New Year",
)

# %%
# A market open 7 days a week
# ---------------------------
#
# A crypto exchange trades every day, with a maintenance break from 22:00 to
# 23:00. Data mode keeps the weekends, as the data has them.

crypto = pd.date_range("2024-06-01", "2024-06-07 23:45", freq="15min")
compare(
    crypto[crypto.hour != 22],
    {"bushours": [(0, 22), (23, 24)], "weekmask": "1111111"},
    "bushours=[(0, 22), (23, 24)], weekmask='1111111'",
)

# %%
# An outage the calendar does not know
# ------------------------------------
#
# No data from Wednesday 11:00 to Thursday 14:00. The calendar keeps the hole;
# data mode closes it to one typical step.

outage = sessions(march, "30min", 9, 17.5)
outage = outage[(outage < "2024-03-27 11:00") | (outage >= "2024-03-28 14:00")]
compare(
    outage,
    {"bushours": (9, 17.5), "holidays": easter},
    "bushours=(9, 17.5), holidays=Easter",
)

# %%
# Daily, then hourly
# ------------------
#
# Six weeks of daily closes, then one week of hourly prices. Most steps are one
# day long, so for data mode a night of 16 hours is not a gap. The nights stay:
# in the last week, a straight line crosses each night.

daily_then_hourly = (
    pd.bdate_range("2024-02-19", "2024-03-29") + pd.Timedelta(hours=17)
).append(sessions(pd.bdate_range("2024-04-01", "2024-04-05"), "h", 9, 17))
compare(daily_then_hourly, {"bushours": (9, 17)}, "bushours=(9, 17)")

# %%
# The fix: give data mode the business hours as well. The calendar cuts the
# nights, and data mode cuts the gaps that remain. ``maxgap`` does not help
# here: a gap keeps up to one typical step, and the typical step is one day.

compare(
    daily_then_hourly,
    {"bushours": (9, 17)},
    "bushours=(9, 17)",
    right="bushours=(9, 17), data='auto'",
    data_kwargs={"bushours": (9, 17)},
)

# %%
# Monthly values
# --------------
#
# One value at the end of each month: the two sides are the same.

compare(
    pd.date_range("2020-01-31", "2024-12-31", freq="BME"),
    {},
    "default calendar (Monday to Friday)",
    marks=False,  # a mark at every weekend would fill the chart
)
