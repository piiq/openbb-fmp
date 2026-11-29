# FMP errors and recovery

Errors include the HTTP status, endpoint, FMP's explanation when supplied, and a suggested action. API keys are redacted. Any failed request fails the batch.

| FMP error | Action |
| --- | --- |
| `401`, invalid or missing key | Check the active key in the FMP Dashboard and set `FMP_API_KEY` or `fmp_api_key`. |
| `402`, restricted endpoint or premium parameter | Check that the subscription includes the endpoint, parameter, or required add-on. |
| `403`, access denied | Check the active key and the Dashboard's Market Data tab for access. |
| `429`, too many requests | Pause, reduce concurrent requests and refresh frequency, then retry. Follow `Retry-After` when supplied. |
| Daily call allowance exhausted | Check daily usage in the Dashboard and wait for calls to become available. Reduce repeated requests. |
| Bandwidth allowance exhausted | Check rolling 30-day usage. Request shorter date ranges and refresh less often, or obtain more bandwidth. |
| `400`, invalid query | Correct the parameter identified in FMP's message. |
| `404`, endpoint missing | Update `openbb-fmp`; report the failing command if it persists. |
| `5xx`, FMP service failure | Check [FMP status](https://status.financialmodelingprep.com), retry later, and contact FMP support if it persists. |

FMP error bodies can be JSON objects with an `Error Message` or `error` field, plain text, or an empty array. A response labelled `application/json` can still contain plain text. Its [Quickstart](https://site.financialmodelingprep.com/developer/docs/quickstart) documents common HTTP errors; its [limits guide](https://site.financialmodelingprep.com/insights/platform/what-happens-when-you-hit-your-fmp-api-limit) distinguishes request-rate, daily-call, and bandwidth failures. Daily reset times are not fixed for every account; bandwidth recovers over a rolling 30-day window.

For Python callers, invalid keys and missing access raise OpenBB's `UnauthorizedError`. Other failures raise `OpenBBError` with the status, endpoint, provider message, and recovery action. The handler also recognizes error objects returned with HTTP `200`.

## Response formats

| Request failure | HTTP status | Response body |
| --- | --- | --- |
| Invalid key | `401` | JSON object: `{"Error Message": "Invalid API KEY. ..."}` |
| Missing symbol | `400` | Plain text: `Query Error: Invalid or missing query parameter - symbol` |
| Missing TipRanks add-on | `402` | Plain text beginning `Restricted Endpoint:` and identifying the required add-on |
| Unknown endpoint | `404` | JSON array: `[]` |

The extension preserves FMP's explanation and redacts API keys. An empty result from a successful request is handled separately from an HTTP error.
