# Copyright (c) Simon Niederberger.
# Distributed under the terms of the MIT License.


try:
    from ._version import __version__
except ImportError:
    __version__ = "unknown"

from ._core import BusdayMap
from ._locator import (
    AutoDateLocator,
    BusdayLocator,
    BusdayMapFormatter,
    BusdayMapLocator,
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

# Register the scale automatically so users don't need to call register_scale()
# explicitly. The call is idempotent, so explicit calls in existing code still work.
register_scale()

__all__ = [
    "AutoDateLocator",
    "BusdayLocator",
    "BusdayMap",
    "BusdayMapFormatter",
    "BusdayMapLocator",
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
