"""Gantt chart in working days
===========================

On a calendar axis, a task of five working days that crosses a weekend is drawn
seven days long. ``rangebreaks`` cut the weekends and the holiday (Monday 20
January) out of the axis of ``px.timeline``, so each bar is as long as its
working days.

.. code-block:: python

    busday_map = busdayaxis.BusdayMap(holidays=["2025-01-20"])
    fig.update_xaxes(
        rangebreaks=bplotly.rangebreaks(busday_map, start, end),
        **bplotly.tickvals(busday_map, start, end),
    )

"""

# %%
# busdayaxis: weekends and the holiday cut out
# --------------------------------------------

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_plotly_8_gantt_working_days.png"
import numpy as np
import pandas as pd
import plotly.express as px

import busdayaxis
from busdayaxis import plotly as bplotly

busday_map = busdayaxis.BusdayMap(holidays=["2025-01-20"])
# Each task starts when the one before ends and lasts a number of working
# days: np.busday_offset counts them.
tasks = ["Design", "Build", "Test", "Review", "Release"]
working_days = [4, 8, 5, 3, 2]
starts = [np.datetime64("2025-01-08")]
for days in working_days[:-1]:
    starts.append(np.busday_offset(starts[-1], days, holidays=["2025-01-20"]))
ends = [
    np.busday_offset(s, d, holidays=["2025-01-20"])
    for s, d in zip(starts, working_days, strict=True)
]
df = pd.DataFrame(
    {
        "task": tasks,
        "start": pd.to_datetime(starts),
        "end": pd.to_datetime(ends),
        "working days": working_days,
    }
)
start, end = df["start"].min(), df["end"].max()


def timeline(title: str) -> object:
    """Return the plan as a plotly timeline."""
    fig = px.timeline(
        df, x_start="start", x_end="end", y="task", hover_data=["working days"]
    )
    fig.update_yaxes(autorange="reversed", title=None)
    fig.update_layout(title=title, height=300, margin={"t": 50, "b": 30, "r": 20})
    return fig


fig = timeline("busdayaxis: weekends and the holiday cut out")
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map, start, end),
    **bplotly.tickvals(busday_map, start, end),
)
# On a tick, plotly shows the tick label on hover: format the dates here.
fig.update_traces(
    hovertemplate="%{y}: %{base|%a %d %b} to %{x|%a %d %b}<br>"
    "%{customdata[0]} working days<extra></extra>"
)
fig

# %%
# For comparison: plotly's calendar axis
# --------------------------------------

fig = timeline("plotly: px.timeline on a calendar axis")
fig
