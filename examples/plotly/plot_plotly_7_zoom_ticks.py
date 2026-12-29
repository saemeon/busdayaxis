"""Ticks that follow zoom and pan
==============================

``tickvals`` labels the axis once; when you zoom in, plotly keeps those ticks.
``zoom_ticks`` gives a script that labels the axis again after each zoom and
pan, with the ticks of ``BusdayMap.ticks`` for the new view: months, days,
hours or minutes.

Drag over a few days, then over an hour, to zoom; double-click to go back.
"""

# %%
# busdayaxis: ticks for each zoom
# -------------------------------
# plotly runs the script when it draws the page: pass it as ``post_script``
# to ``fig.show``, ``fig.write_html`` or ``fig.to_html``. The default
# renderer of JupyterLab and VS Code runs no scripts; there, show the page
# with ``IPython.display.HTML``, as here, or use ``fig.show(renderer="browser",
# post_script=script)``.

# sphinx_gallery_thumbnail_path = "assets/thumbs/plot_plotly_7_zoom_ticks.png"
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from IPython.display import HTML

import busdayaxis
from busdayaxis import plotly as bplotly

busday_map = busdayaxis.BusdayMap(
    bushours=[(9, 12), (13.5, 17)], holidays=["2025-04-18", "2025-04-21"]
)
dates = pd.date_range("2025-03-03 09:00", "2025-05-30 17:00", freq="10min")
# Business time only: a point keeps its date when mapped there and back.
dates = dates[busday_map.from_busday(busday_map.to_busday(dates)) == dates]
rng = np.random.default_rng(7)
y = 100 * np.cumprod(1 + rng.normal(0, 0.001, len(dates)))

fig = go.Figure(go.Scatter(x=dates, y=y, mode="lines"))
fig.update_xaxes(
    rangebreaks=bplotly.rangebreaks(busday_map, dates),
    **bplotly.tickvals(busday_map, dates),
)
# On a tick, plotly shows the tick label on hover: format the date here.
fig.update_traces(hovertemplate="%{x|%a %d %b %H:%M}<br>%{y:.2f}<extra></extra>")
fig.update_layout(title="busdayaxis: ticks for each zoom", height=350)

script = bplotly.zoom_ticks(busday_map, dates)
HTML(fig.to_html(include_plotlyjs="cdn", post_script=script))
