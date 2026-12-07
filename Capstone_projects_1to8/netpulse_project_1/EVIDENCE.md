# NetPulse Submission Evidence

## 1. Six Swagger Endpoints

![Six NetPulse endpoints in Swagger UI](evidence_screenshots/01-endpoints.png)

## 2. Successful Registration

`POST /devices` registered `RTR-101` and returned HTTP 201.

![Successful device registration](evidence_screenshots/02-registration.png)

## 3. Offline Transition and Alert

`PATCH /devices/RTR-101/status` was executed twice with `{"status":"offline"}`. Both requests returned HTTP 200.

![Offline status update](evidence_screenshots/03-offline-update.png)

After both updates, `GET /alerts` returned exactly one alert for `RTR-101`.

![One offline alert](evidence_screenshots/04-single-alert.png)

## 4. Automated Tests

The test run passed all 12 tests. The one warning is an upstream Starlette deprecation warning. The image below is a rendered transcript of the actual test output, not a screenshot of the terminal.

![Passing pytest output transcript](evidence_screenshots/05-pytest.png)

## 5. Architecture

- **Routes:** Accept HTTP requests, validate inputs through models, and translate service errors into HTTP responses.
- **Service:** Enforces device rules and detects online-to-offline transitions.
- **Repository:** Stores devices and alerts in memory and returns copies of stored data.
- **Event:** Creates a UTC-timestamped offline alert and saves it through the repository.

NetPulse is a modular monolith: all layers run together as one deployable application. A future database repository can implement the same repository methods and be supplied to the service without changing its business rules. In-memory data is cleared when the server restarts.