# Architecture

- `src/busdayaxis/_dates.py`: vectorized date number ↔ naive `datetime64[us]` conversion.
- `src/busdayaxis/_scale.py`: `BusdayScale`, its forward and inverse transforms, and the `bushours`/`holidays` normalization.
- `src/busdayaxis/_data.py`: data mode of the scale (`data=`, `spacing=`, `maxgap=`): knots from the data, the gap transform composed after `BusdayTransform`, and the artist snapshot for `data="auto"`.
- `src/busdayaxis/_locator.py`: `BusdayLocator` (filters a base locator's ticks), the wrapper locators, and `MidBusdayLocator`.
- `src/busdayaxis/_utils.py`: `mark_gaps` and `holidays_from_exchange`.
