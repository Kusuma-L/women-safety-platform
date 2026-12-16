# Recent Incident Assessment

## Overview

SafeHer combines historical ML-based risk assessment
with a separate three-month recorded incident assessment.

Historical risk scores remain unchanged.

An additional recent incident-free route is recommended
only when sufficient recent data coverage is available
and all assessed route cells contain zero recorded incidents.

## Operating Modes

### Demo Mode

Uses seven synthetic incident records for academic demonstration.

Assessment period: 16 September 2026 to 16 December 2026.

Run from the project root:

    $env:SAFEHER_RECENT_MODE = "demo"
    .\Start-SafeHer.ps1

### Actual Mode

Uses locally supplied recent incident data with
appropriate coverage metadata.

Run from the project root:

    $env:SAFEHER_RECENT_MODE = "actual"
    .\Start-SafeHer.ps1

Actual mode is the default.

Verified recent incident data is currently unavailable.
The application displays data unavailable instead of
assuming zero incidents.

## Data Validation

The system checks:

- Dataset provenance and operating mode.
- Three-month temporal coverage.
- Geographical coverage.
- Required CSV columns.
- Incident coordinates and dates.
- Coverage metadata validity.

Missing, expired, incomplete or malformed data is
treated as unknown.

Actual incident datasets are excluded from Git staging
by repository ignore rules.

## Testing Results

Local functional testing: 8 planned stages completed.

Automated regression testing:

- Historical risk assessment: 9 passed.
- Route recommendation: 11 passed.
- Trip lifecycle: 1 passed.
- Recent incident assessment: 14 passed.

Total: 35 passed, 0 failed.

## Limitations

- Demo incidents are synthetic, not actual crime records.
- Historical risk scores are not real-time predictions.
- Zero recorded incidents does not guarantee safety.
- Recent assessment depends on reliable coverage metadata.
- Incident-free alternatives may involve longer journeys.
- GPS movement was tested using simulated coordinates.
- Real-device journey testing remains pending.
- SafeHer does not dispatch emergency services.
