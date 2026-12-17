# BusdayMap

The core of busdayaxis, without Matplotlib: it maps datetimes to business time and back, and gives ticks and labels. The library pages build on it.

::: busdayaxis
    options:
      show_source: false
      members:
        - BusdayMap

## Holidays from an exchange calendar

Needs pandas and an exchange calendar package, not Matplotlib. The result goes to `holidays=` of `BusdayMap`, `BusdayScale` or an adapter.

::: busdayaxis
    options:
      show_source: false
      members:
        - holidays_from_exchange
