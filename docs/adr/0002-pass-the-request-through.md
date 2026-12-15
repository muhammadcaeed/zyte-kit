# 0002. Pass the API request through; type only the result

**Status:** accepted

## Context

The Zyte API request has dozens of fields and grows over time. Modelling it as
classes means every new API field needs a release here before anyone can use
it, and the models drift from the official reference.

## Decision

- A request is the API's own JSON body, camelCase, as a `dict` or object.
  The documentation users already read is the documentation for this client.
- Only the URL is checked locally, because a bad URL is the common mistake and
  checking it is cheap and safe (see [Security](../security.md)).
- The result keeps the whole response in `raw` and adds typed accessors for
  the fields most people read, decoding base64 for them.

## Consequences

- New API features work on day one, with no change here.
- Typos in field names are caught by the API (400 error), not the type
  checker. That is the trade-off for never being out of date.
- If a field becomes very common, adding an accessor is a small, additive
  change.
