# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.


try:
    from ._version import __version__
except ImportError:
    __version__ = "unknown"

from ._core import BusdayMap

# The core and the adapters for other libraries need numpy only. The
# Matplotlib part loads, and registers the scale, when Matplotlib is there.
_MATPLOTLIB_NAMES = (
    "AutoDateLocator",
    "BusdayAutoLocator",
    "BusdayConciseFormatter",
    "BusdayLocator",
    "BusdayScale",
    "DayLocator",
    "HourLocator",
    "MicrosecondLocator",
    "MidBusdayLocator",
    "MinuteLocator",
    "SecondLocator",
    "WeekdayLocator",
    "holidays_from_exchange",
    "mark_gaps",
    "register_scale",
)

try:
    import matplotlib  # noqa: F401
except ImportError:

    def __getattr__(name: str) -> object:
        if name in _MATPLOTLIB_NAMES:
            raise ImportError(
                f"busdayaxis.{name} needs Matplotlib: "
                "pip install 'busdayaxis[matplotlib]'"
            )
        raise AttributeError(f"module 'busdayaxis' has no attribute {name!r}")

else:
    from ._locator import (
        AutoDateLocator,
        BusdayAutoLocator,
        BusdayConciseFormatter,
        BusdayLocator,
        DayLocator,
        HourLocator,
        MicrosecondLocator,
        MidBusdayLocator,
        MinuteLocator,
        SecondLocator,
        WeekdayLocator,
    )
    from ._scale import BusdayScale, register_scale
    from ._utils import holidays_from_exchange, mark_gaps

    # Register the scale automatically so users don't need to call
    # register_scale() explicitly. The call is idempotent, so explicit calls
    # in existing code still work.
    register_scale()

__all__ = [
    "AutoDateLocator",
    "BusdayAutoLocator",
    "BusdayConciseFormatter",
    "BusdayLocator",
    "BusdayMap",
    "BusdayScale",
    "DayLocator",
    "HourLocator",
    "MicrosecondLocator",
    "MidBusdayLocator",
    "MinuteLocator",
    "SecondLocator",
    "WeekdayLocator",
    "__version__",
    "holidays_from_exchange",
    "mark_gaps",
    "register_scale",
]
