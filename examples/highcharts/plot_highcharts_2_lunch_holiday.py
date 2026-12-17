"""A lunch break and a holiday

The problem: Highcharts' ``repeat`` breaks cut out nights, lunch breaks and
weekends, but not the holidays of the exchange calendar.

Trading from 09:00 to 12:00 and 13:30 to 17:00; Monday 20 January is a
holiday. The usual recipe (one repeating break for the lunch, one for the
night, one for the weekend) leaves the holiday as a plateau.
`busdayaxis.highcharts.breaks` adds one break per holiday session, and
`tick_positions` puts the day labels at the session open (Highcharts drops
a tick at 00:00, as it lies in a break).
"""

# mkdocs_gallery_thumbnail_path = "assets/thumbs/plot_highcharts_2_lunch_holiday.png"

import pandas as pd
from _compare_highcharts import off_time_bands, page, prices, series

import busdayaxis
from busdayaxis import highcharts as bhighcharts

busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-01-20"]
)
dates = pd.date_range("2025-01-16 09:00", "2025-01-22 17:00", freq="10min")
y = prices(dates, busday_map, seed=3)
start, end = dates[0], dates[-1]

plain = {
    "xAxis": {"type": "datetime", "plotBands": off_time_bands(dates, busday_map)},
    "series": [series(dates, y)],
}

# The usual recipe, in milliseconds: lunch and night every day, and the
# weekend (Friday 17:00 to Monday 09:00) every week.
hour, day = 3_600_000, 86_400_000
friday = bhighcharts.to_ms("2025-01-17")[0]
recipe = {
    "xAxis": {
        "type": "datetime",
        "breaks": [
            {"from": friday + 12 * hour, "to": friday + 13.5 * hour, "repeat": day},
            {"from": friday + 17 * hour, "to": friday + day + 9 * hour, "repeat": day},
            {
                "from": friday + 17 * hour,
                "to": friday + 3 * day + 9 * hour,
                "repeat": 7 * day,
            },
        ],
    },
    "series": [series(dates, y)],
}

chart = {
    "xAxis": {
        "type": "datetime",
        "breaks": bhighcharts.breaks(busday_map, start, end),
        **bhighcharts.tick_positions(busday_map, start, end),
    },
    "series": [series(dates, y)],
}
page(
    [
        ("Highcharts datetime axis", plain),
        ("usual recipe: repeating breaks for lunch, night and weekend", recipe),
        ("busdayaxis: breaks and tick_positions, holiday cut out", chart),
    ]
)
