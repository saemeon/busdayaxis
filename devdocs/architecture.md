# Architecture

- `src/busdayaxis/_dates.py`: vectorized date number ↔ naive `datetime64[us]` conversion.
- `src/busdayaxis/_core.py`: the neutral core, numpy only (tested): `BusdayMap` (business time both ways, data knots, tick filter, gap positions, `ticks`) and `format_ticks` (concise labels), the `bushours`/`holidays` normalization and the weighted calendar. Adapters for plotting libraries sit on top.
- `src/busdayaxis/plotly.py`: the plotly adapter (public module `busdayaxis.plotly`; imports neither plotly nor Matplotlib, tested). `rangebreaks(map, start, end)` keeps plotly's date axis and cuts out the collapsed time: patterns when only weekly off-days or only daily off-hours are collapsed, else one explicit date break per collapsed interval (merged, never overlapping). `tickvals(map, start, end, numeric=False)` gives `tickvals`/`ticktext` from `BusdayMap.ticks`; with `numeric=True` for x values from `to_busday` on a linear axis (equal spacing, `scattergl`). Example: `examples_plotly/plotly_busday.py` (not in the Matplotlib gallery).
- `src/busdayaxis/_scale.py`: `BusdayScale`, the Matplotlib adapter: holds a `BusdayMap`; its transforms call it.
- `src/busdayaxis/_data.py`: data mode, Matplotlib side: the artist snapshot for `data="auto"` and the gap-mark flag.
- `src/busdayaxis/_locator.py`: `BusdayLocator` (filters a base locator's ticks), the wrapper locators, and `MidBusdayLocator`. Also the opt-in pair `BusdayMapLocator` and `BusdayMapFormatter`, thin wrappers around `BusdayMap.ticks` and `format_ticks`.
- `src/busdayaxis/_utils.py`: `mark_gaps` and `holidays_from_exchange`.
