# NetPulse Hands-on 3 Evidence

This folder contains only the six requested evidence items. Swagger images are live API captures. The pytest and Git images are rendered transcripts of actual command output, not terminal screenshots.

## Swagger and persistence

![Original and extended API endpoints](evidence_screenshots/11-h3-endpoints.png)

![Both devices are present after the Uvicorn restart](evidence_screenshots/18-h3-after-restart-devices.png)

![Summary after restart: two devices, one online, one offline](evidence_screenshots/19-h3-after-restart-summary.png)

![Exactly one alert after the repeated offline status update](evidence_screenshots/16-h3-one-alert.png)

## Test and Git

The test run passed 18 tests with one upstream Starlette/httpx deprecation warning. Tests use temporary SQLite files; the live `netpulse.db` is Git-ignored.

![Rendered transcript of the passing pytest output](evidence_screenshots/21-h3-pytest-transcript.png)

Hands-on 3 implementation commit: `0976657` (`Capstone Hands-on 3: SQLite persistence and runtime`).

![Rendered transcript showing the implementation commit](evidence_screenshots/22-h3-git-transcript.png)