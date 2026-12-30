---
status: "proposed"
date: 2026-12-30
decision-makers: Craig
consulted: ChatGPT
informed: n/a — single-developer project
---

# Decode the timestamp carried in LinkedIn activity IDs

*Status history: proposed 2026-12-30 for review. This record documents the current implementation and a proposed decision; it does not assert when or why the original implementation decision was made.*

## Context and Problem Statement

LinkedIn post URLs commonly contain a numeric activity ID. The current implementation extracts a 19-digit activity ID and decodes a timestamp by shifting the ID right by 22 bits, interpreting the resulting value as Unix milliseconds, and converting it to UTC.

The project needs an explicit contract for what this decoded value means. In particular, it must distinguish a timestamp derived from an identifier from LinkedIn's authoritative publication metadata. The decision in this ADR is limited to the interpretation and representation of the timestamp encoded in an activity ID. URL acceptance and normalization, and CSV output behavior, are addressed separately.

## Decision Drivers

* Deterministic local decoding without requiring LinkedIn API access, authentication, scraping, or third-party runtime dependencies.
* Consistent UTC output with millisecond precision.
* An explicit and supportable statement about what the decoded timestamp represents.
* Compatibility with the current implementation and existing output.
* Transparency about the limits of available independent evidence.

## Considered Options

* Decode the timestamp locally using the upper bits of the activity ID.
* Retrieve authoritative timestamps from LinkedIn.
* Do not produce a timestamp unless it can be independently verified.

## Decision Outcome

Chosen option: "Decode the timestamp locally using the upper bits of the activity ID", as a proposed decision for review.

The proposed decoding rule is:

```python
timestamp_ms = activity_id >> 22
```

Interpret the resulting integer as Unix milliseconds since the Unix epoch and convert it to a timezone-aware UTC datetime.

The CSV field `timestamp_utc` represents the UTC timestamp decoded from the LinkedIn activity ID. It does **not** assert that the value is LinkedIn's authoritative original publication timestamp.

The implementation retains its current timestamp range checks:

* Activity IDs must be positive and no greater than `(1 << 63) - 1`.
* Decoded timestamps must fall between 2003-01-01 UTC and 2100-01-01 UTC, inclusive.

The decoded timestamp is represented with millisecond precision. The implementation does not apply Twitter's custom Snowflake epoch.

### Consequences

* Good, because decoding is deterministic and requires no network access or credentials.
* Good, because the existing implementation and CSV field can be retained.
* Good, because the field's meaning is explicitly narrower than an assertion of authoritative publication time.
* Bad, because the decoded value may differ from LinkedIn's creation or publication metadata.
* Bad, because the project cannot independently establish the meaning of every activity ID or every activity type from the available evidence.
* Neutral, because the decoder's arithmetic is straightforward, but the interpretation of the identifier format depends on external evidence.

### Confirmation

The implementation and its tests can confirm that:

* The decoder shifts the activity ID right by 22 bits.
* The result is interpreted as Unix milliseconds.
* The returned datetime is timezone-aware and uses UTC.
* Millisecond precision is retained.
* Changes to the lower 22 bits do not affect the decoded timestamp.
* Invalid and out-of-range IDs are rejected.

Relevant implementation and tests:

* `linkedin_posts_to_csv.py`
* `tests/test_linkedin_posts_to_csv.py`

These tests establish deterministic implementation behavior. They do not independently establish that the decoded value is identical to LinkedIn's authoritative creation or publication timestamp.

The distinction must remain explicit in the README and in any user-facing description of the CSV field.

## Pros and Cons of the Options

### Decode the timestamp locally using the upper bits of the activity ID

This is the current implementation.

* Good, because it works offline and requires no LinkedIn credentials.
* Good, because it has no third-party runtime dependencies.
* Good, because it supports incremental processing of large input files.
* Good, because the implementation is deterministic and testable.
* Bad, because the decoded value is not independently verified against LinkedIn's publication metadata.
* Bad, because a numeric identifier's encoding does not, by itself, prove the semantics of the resulting timestamp.

### Retrieve authoritative timestamps from LinkedIn

Use LinkedIn-provided publication metadata rather than infer a timestamp from an identifier.

* Good, because LinkedIn's API exposes explicit timestamp fields, including `createdAt` and `publishedAt`.
* Good, because those fields distinguish creation from publication.
* Bad, because API access may require authentication, permissions, and application approval.
* Bad, because it introduces network, availability, rate-limit, and API-compatibility dependencies.
* Bad, because it conflicts with the project's current local, dependency-free processing model.

### Do not produce a timestamp unless it can be independently verified

Retain URLs but leave the timestamp unavailable unless it is obtained from an authoritative source.

* Good, because it avoids presenting an inferred value as authoritative.
* Bad, because it discards useful deterministic information encoded in the activity ID.
* Bad, because it substantially reduces the utility of the current offline tool.
* Neutral, because it is the most conservative interpretation but does not meet the project's intended functionality.

## More Information

### Evidence and limitations

The current tests include known activity IDs and expected timestamps, UTC and precision checks, and a test showing that the lower 22 bits do not affect the decoded value.

These tests confirm the implementation's behavior against its expected values. They are not independent evidence that the values are LinkedIn's authoritative publication timestamps.

LinkedIn's official Posts API documentation exposes separate `createdAt`, `publishedAt`, and `lastModifiedAt` fields. This distinction reinforces the need to avoid conflating an identifier-derived timestamp with any one of those metadata fields.

* [LinkedIn Posts API documentation](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api?view=li-lms-2026-08)

An independent technical investigation applied the same right-shift calculation to a numeric identifier in an official LinkedIn API example. Its result differed from the example's documented `createdAt` and `publishedAt` values by 54 milliseconds.

* [Signal & Shadow: LinkedIn OSINT post ID investigation](https://signalandshadow.io/p/linkedin-osint-post-id)

That discrepancy is unresolved. The example uses a share URN rather than directly establishing the behavior of every activity ID used in LinkedIn post URLs. It is therefore relevant corroborating evidence, not proof that all activity IDs have the same relationship to publication metadata.

The project must not characterize the discrepancy as rounding or dismiss it without evidence.

The proposed decision should be revisited if reliable evidence establishes a different interpretation of the activity ID, or if the project changes its requirements to provide authoritative publication metadata.