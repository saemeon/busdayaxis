# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.


try:
    from ._version import __version__
except ImportError:
    __version__ = "unknown"

from ._core import BusdayMap
from ._holidays import holidays_from_exchange

# Without Matplotlib, `from busdayaxis import *` takes only the names that loaded.
__all__ = ["BusdayMap", "__version__", "holidays_from_exchange"]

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
    "mark_gaps",
    "register_scale",
)


try:
    import matplotlib  # noqa: F401
except ImportError:

    def __getattr__(name: str) -> object:
        if name in _MATPLOTLIB_NAMES:
            # An ImportError, not an AttributeError: Python keeps this message for
            # `from busdayaxis import mark_gaps`, the common form.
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
    from ._utils import mark_gaps

    # Register the scale automatically so users don't need to call
    # register_scale() explicitly. The call is idempotent, so explicit calls
    # in existing code still work.
    register_scale()

    # Listed by name (not from _MATPLOTLIB_NAMES), so type checkers see them.
    __all__ += [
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
        "mark_gaps",
        "register_scale",
    ]
