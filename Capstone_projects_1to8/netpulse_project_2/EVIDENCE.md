# NetPulse Hands-on 2 Evidence

## Walkthrough data

Use the two request bodies in the README's Swagger walkthrough. The app does not seed devices automatically; register them in Swagger after starting or restarting Uvicorn.

## Swagger screenshots

These are real Swagger UI captures from an interactive verification run using the walkthrough payloads above. The devices were submitted through `POST /devices`; the screenshots show live API responses from the in-memory app, not seeded or mocked data.

![Swagger UI lists the original and new endpoints](evidence_screenshots/06-h2-endpoints.png)

![Both devices returned by GET devices, with RTR-101 offline](evidence_screenshots/07-h2-devices.png)

![Summary after the offline transition: two devices, one online, one offline](evidence_screenshots/08-h2-summary-offline.png)

![GET alerts returns exactly one alert after repeating the offline PATCH](evidence_screenshots/09-h2-alerts.png)

![Simulated probe response for RTR-101](evidence_screenshots/10-h2-probe.png)

## Verified command output

The following results are from verification runs of this project. Rerun the commands locally if your submission requires evidence captured from your own terminal session.

`python -m pytest -q`:

```text
15 passed, 1 warning
```

The warning is a Starlette deprecation notice about the installed `httpx` test client.

`python -m examples.async_probe_demo`:

```text
$ python -m examples.async_probe_demo
Sequential results: [{'device_id': 'RTR-101', 'reachable': True, 'simulated': True}, {'device_id': 'SW-102', 'reachable': True, 'simulated': True}, {'device_id': 'SRV-103', 'reachable': True, 'simulated': True}]
Sequential elapsed: 0.601 seconds
Concurrent results: [{'device_id': 'RTR-101', 'reachable': True, 'simulated': True}, {'device_id': 'SW-102', 'reachable': True, 'simulated': True}, {'device_id': 'SRV-103', 'reachable': True, 'simulated': True}]
Concurrent elapsed: 0.201 seconds
```

Timings vary slightly by machine.

## Git and restart behavior

- Hands-on 1 baseline commit: `c262318` (`Hands-on 1 baseline`).
- Hands-on 2 implementation commit: `3d1f2ea` (`Complete Hands-on 2 backend fundamentals`).
- Hands-on 2 evidence commit: `cab4b4e` (`Finalize Hands-on 2 walkthrough evidence`).
- The README documents that devices and alerts are in memory and reset when the application process restarts.