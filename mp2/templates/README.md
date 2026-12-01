# Browser Templates

Implementation is tracked in Issue #40. Use escaped templates and the JSON API
defined in [the architecture](../../docs/mp2/design.md). Session IDs must not
appear in HTML; retrieve the session-bound CSRF token through `/api/session`.
