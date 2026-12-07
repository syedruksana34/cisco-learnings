# NetPulse Hands-on 4 Evidence

This folder contains the seven submission items requested for Hands-on 4. API and log captures show the live Project 4 app. Test and Git images are labeled rendered transcripts, not terminal screenshots.

## Request tracing

![Existing endpoints in Swagger UI](evidence_screenshots/01-h4-docs.png)

![Response carrying the supplied X-Request-ID](evidence_screenshots/02-h4-response-id.png)

![Status, alert and completion JSON events sharing one request ID](evidence_screenshots/03-h4-correlated-logs.png)

![Preserved RTR-101 alert plus exactly one RTR-401 alert after repeating the offline PATCH](evidence_screenshots/04-h4-alert-once.png)

![Redaction test masks a fake token and retains device_id](evidence_screenshots/05-h4-redaction-test.png)

## Test and Git

![Rendered transcript of the passing full test suite](evidence_screenshots/06-h4-pytest-transcript.png)

Hands-on 4 implementation commit: `c981cad` (`Capstone Hands-on 4: structured logging and request tracing`).

![Rendered transcript showing the final Hands-on 4 commit](evidence_screenshots/07-h4-git-commit-transcript.png)