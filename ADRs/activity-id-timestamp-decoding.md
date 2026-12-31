---
status: "accepted"
date: 2026-12-30
decision-makers: Craig
consulted: ChatGPT
informed: n/a — single-developer project
---

# Decode the timestamp carried in LinkedIn activity IDs

*Status history: proposed 2026-12-30 for review; accepted 2026-12-30 by Craig.*

## Context and Problem Statement

LinkedIn post URLs commonly contain a numeric activity ID. The current implementation extracts a 19-digit activity ID and decodes a timestamp by shifting the ID right by 22 bits, interpreting the resulting value as Unix milliseconds, and converting it to UTC.

The project needs an explicit contract for what this decoded value means. In particular, it must distinguish a timestamp derived from an identifier from LinkedIn's authoritative publication metadata. The decision in this ADR is limited to the interpretation and representation of the timestamp encoded in an activity ID. URL acceptance and normalization, and CSV output behavior, are addressed separately.

## Decision Drivers

* Deterministic local decoding without requiring LinkedIn API access, authentication, scraping, or third-party runtime dependencies.
* Consistent UTC output with millisecond precision.
* An explicit and supportable statement about what the decoded value represents.
* Compatibility with the current implementation and existing output.
* Transparency about the limits of available independent evidence.

## Considered Options

* Decode the timestamp locally using the upper bits of the activity ID.
* Retrieve authoritative timestamps from LinkedIn.
* Do not produce a timestamp unless it can be independently verified.

## Decision Outcome

Chosen option: "Decode the timestamp locally using the upper bits of the activity ID".

The decoding rule is:

```python
timestamp_ms = activity_id >> 22
```

Interpret the resulting integer as Unix milliseconds since the Unix epoch and convert it to a timezone-aware UTC datetime.

The CSV field `timestamp_utc` represents the UTC timestamp decoded from the LinkedIn activity ID. It does **not** assert that the value is LinkedIn's authoritative original publication timestamp.

The implementation retains its current timestamp range checks:

* Activity IDs must be positive and no greater than `(1 << 63) - 1`.
* Decoded timestamps must fall between 2003-01-01 UTC and 2100-01-01 UTC, inclusive.

There is an important mathematical limit in the current accepted ID range: `(2**63 - 1) >> 22` is `2**41 - 1`, or 2,199,023,255,551 milliseconds. That corresponds to 2039-09-07T15:47:35.551Z. Therefore, the current 2100 upper-bound check cannot be reached while IDs remain limited to positive signed 63-bit values. This is an implementation-range observation, not evidence about LinkedIn's intended future ID format.

The decoded timestamp is represented with millisecond precision. The implementation does not apply Twitter's custom Snowflake epoch.

### Consequences

* Good, because decoding is deterministic and requires no network access or credentials.
* Good, because the existing implementation and CSV field can be retained.
* Good, because the field's meaning is explicitly narrower than an assertion of authoritative publication time.
* Bad, because the decoded value differs from LinkedIn's documented creation and publication metadata in the official examples examined.
* Bad, because the precise internal event represented by the ID timestamp is not documented by LinkedIn.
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

These tests establish deterministic implementation behavior. They do not independently establish the semantics of the timestamp or prove that it equals LinkedIn's authoritative creation or publication time.

The distinction must remain explicit in the README and in any user-facing description of the CSV field.

## Pros and Cons of the Options

### Decode the timestamp locally using the upper bits of the activity ID

This is the current implementation.

* Good, because it works offline and requires no LinkedIn credentials.
* Good, because it has no third-party runtime dependencies.
* Good, because it supports incremental processing of large input files.
* Good, because the implementation is deterministic and testable.
* Bad, because the decoded value is not identical to LinkedIn's documented `createdAt` or `publishedAt` values in the official examples examined.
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

The current tests include known activity IDs and expected timestamps, UTC and precision checks, and a test showing that the lower 22 bits do not affect the decoded value. These tests confirm implementation behavior; they do not independently establish LinkedIn's timestamp semantics.

LinkedIn's official Posts API and related Images API documentation publish numeric post URNs alongside `createdAt`, `publishedAt`, and `lastModifiedAt` fields. Applying the project's calculation, `decoded_ms = numeric_id >> 22`, to nine unique numeric IDs in those examples gives the following results. All values are Unix milliseconds.

| URN type | Numeric ID | Decoded | createdAt | publishedAt | lastModifiedAt | Decoded − createdAt |
|---|---:|---:|---:|---:|---:|---:|
| ugcPost | 6856810298419044352 | 1634790968518 | 1634790968743 | 1634790968774 | 1634790968774 | −225 |
| share | 6856921137721544704 | 1634817394667 | 1634817394721 | 1634817394721 | 1634817395768 | −54 |
| share | 6844785523593134080 | 1631924038790 | 1631924038940 | 1631924038940 | 1631924039162 | −150 |
| share | 6856904634360066048 | 1634813459959 | 1634813460041 | 1634813460041 | 1634814069101 | −82 |
| share | 6864691044148133888 | 1636669884717 | 1636669884769 | 1636669884769 | 1636669884769 | −52 |
| share | 6864768486615375872 | 1636688348440 | 1636688348505 | 1636688348505 | 1636688348559 | −65 |
| share | 6876614985750310912 | 1639512773931 | 1639512774185 | 1639512774391 | 1639512853791 | −254 |
| share | 6927408039457087488 | 1651622781624 | 1651622781932 | 1651622781932 | 1651622781932 | −308 |
| share | 6927408326569783296 | 1651622850077 | 1651622850346 | 1651622850346 | 1651622850346 | −269 |

The decoded value is earlier than `createdAt` in all nine examples, by 52–308 milliseconds. It is also earlier than `publishedAt` in all nine examples. The differences are not constant. In several examples, `lastModifiedAt` is later than both creation and publication, illustrating why these fields must not be conflated.

Sources for the exact IDs and metadata:

* [LinkedIn Posts API — Get Posts by URN sample response](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api?view=li-lms-2026-11) — ugcPost ID `6856810298419044352`.
* [LinkedIn Posts API — Batch Get and Find Posts by Authors sample responses](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api?view=li-lms-2026-11) — share IDs `6844785523593134080`, `6856921137721544704`, and `6856904634360066048`.
* [LinkedIn Posts API — later Get Posts by URN examples](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api?view=li-lms-2026-11) — share IDs `6864691044148133888` and `6864768486615375872`.
* [LinkedIn Images API — Get Image content and Batch Get Image Content sample responses](https://learn.microsoft.com/en-us/linkedin/marketing/integrations/community-management/shares/images-api?view=li-lms-2026-10) — share IDs `6876614985750310912`, `6927408039457087488`, and `6927408326569783296`.

LinkedIn's [Post Schema](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/post-api-schema?view=li-lms-2026-04) defines `createdAt` as the time the resource was created, `publishedAt` as the time the content was published, and `lastModifiedAt` as the time the resource was last modified. It describes `id` as a unique URN, but does not document the numeric ID's bit layout or state that an ID-derived timestamp equals any of these fields.

These are examples published in LinkedIn's API documentation, not observations independently collected from live posts. They establish that the numeric IDs in these documented `share` and `ugcPost` URNs do not decode to the exact documented creation or publication milliseconds in these nine examples. The decoded value precedes `createdAt` by a small, varying amount. That pattern is consistent with, but does not prove, an ID-generation event occurring shortly before the resource's recorded creation. It does not establish the internal event represented by the ID timestamp, nor prove that the same relationship applies to numeric `activity` URNs in every public URL form, post type, or historical period.

An independent technical investigation reports a 54 ms discrepancy for one of the same official API examples:

* [Signal & Shadow: LinkedIn OSINT post ID investigation](https://signalandshadow.io/p/linkedin-osint-post-id)

That report corroborates the arithmetic for an already-counted sample; it is not an additional independent data point.

A separate reverse-engineering project documents a captured LinkedIn Voyager profile-post response containing a numeric `urn:li:activity` ID and its corresponding public activity URL. Its author explicitly says that the displayed `createdAt` value is derived from the activity ID because the Voyager Update entity contains no date field. This is evidence that the same decoding convention is applied to live activity IDs, but it is not independent validation of the timestamp's meaning:

* [SharmaNityam/linkedin-profile-api](https://github.com/SharmaNityam/linkedin-profile-api), especially its [documented post response and derivation notes](https://github.com/SharmaNityam/linkedin-profile-api).

A separate investigation of LinkedIn's public post page describes the same first-41-bit extraction and warns that a timestamp observed in the activity-feed DOM can represent republication rather than original publication. It restricts its extraction to the direct post page to avoid that confounder. This is useful context, not an independent absolute-time comparison:

* [Timestamps and LinkedIn](https://maynier.eu/blog/2025/08/02/timestamps-and-linkedin/).

The evidence does not support applying a fixed offset or correction. It supports retaining the field as an **ID-derived timestamp**, not describing it as the post's publication timestamp or as an exact copy of LinkedIn's `createdAt` value. The precise internal event represented by the timestamp remains undocumented.

The decision should be revisited if reproducible, independently timestamped observations establish a different interpretation of the activity ID, or if the project changes its requirements to provide authoritative publication metadata.
