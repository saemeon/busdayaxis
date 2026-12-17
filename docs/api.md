# API Reference

## Scale
::: busdayaxis
    options:
      show_source: false
      members:
        - register_scale
        - BusdayScale

## Locator

::: busdayaxis
    options:
      show_source: false
      members:
        - AutoDateLocator
        - BusdayLocator
        - DayLocator
        - HourLocator
        - MicrosecondLocator
        - MidBusdayLocator
        - MinuteLocator
        - SecondLocator
        - WeekdayLocator

## Ticks from the core

::: busdayaxis
    options:
      show_source: false
      members:
        - BusdayMapLocator
        - BusdayMapFormatter

## Business-time map (any library)

::: busdayaxis
    options:
      show_source: false
      members:
        - BusdayMap

## plotly

::: busdayaxis.plotly
    options:
      show_source: false
      members:
        - rangebreaks
        - tickvals

## plotnine

::: busdayaxis.plotnine
    options:
      show_source: false
      members:
        - scale_x_busday
        - busday_trans

## Altair

::: busdayaxis.altair
    options:
      show_source: false
      members:
        - x
        - axis
        - scale

## Bokeh

::: busdayaxis.bokeh
    options:
      show_source: false
      members:
        - fixed_ticker
        - zoom_ticker
        - xticks

## dygraphs

::: busdayaxis.dygraphs
    options:
      show_source: false
      members:
        - axis

## Utilities

::: busdayaxis
    options:
      show_source: false
      members:
        - mark_gaps
        - holidays_from_exchange
