---
status: "proposed"
date: 2026-12-30
decision-makers: Craig
consulted: ChatGPT
informed: n/a — single-developer project
---

# Define the CSV output contract

*Status history: proposed 2026-12-30 for review. This record documents the current CSV output behavior and a proposed decision; it does not assert when or why the original implementation decision was made.*

## Context and Problem Statement

The utility converts a text file containing LinkedIn post URLs into a CSV file containing a decoded timestamp and a cleaned URL. The output is intended to be useful to both people and downstream tools, so its column names, ordering, timestamp representation, invalid-record behavior, duplicate handling, and file-replacement behavior must be predictable.

The current implementation writes two columns, `timestamp_utc` and `url`, in that order. It preserves duplicate entries, ignores blank input lines, retains invalid nonblank entries with an empty timestamp, and writes to a temporary file before replacing the destination. This ADR establishes the proposed output contract independently of the URL-validation and timestamp-decoding decisions.

## Decision Drivers

* Provide a stable and simple CSV format for downstream consumers.
* Preserve the relationship between each input record and its output record.
* Avoid silently dropping invalid nonblank input.
* Preserve duplicate input entries.
* Represent timestamps consistently and unambiguously.
* Avoid exposing a partially written final output file if processing fails.
* Support large input files without loading them entirely into memory.

## Considered Options

* Use a two-column CSV with explicit invalid-record retention and atomic replacement.
* Emit only valid records and omit invalid input.
* Use a richer CSV schema with additional status and diagnostic columns.

## Decision Outcome

Chosen option: "Use a two-column CSV with explicit invalid-record retention and atomic replacement", as a proposed decision for review.

The proposed CSV contract is:

### Columns and ordering

The CSV contains exactly two columns, in this order:

1. `timestamp_utc`
2. `url`

The first row is the header.

### Timestamp representation

For a valid record, `timestamp_utc` contains the timestamp decoded from the activity ID.

The representation is ISO 8601 UTC with millisecond precision and a trailing `Z`, for example:

```text
2024-07-16T06:09:31.913Z
```

The field represents the activity-ID-derived timestamp, not an assertion of LinkedIn's authoritative publication timestamp.

### URL representation

For a valid record, `url` contains the normalized LinkedIn URL, with its query string and fragment removed.

### Invalid records

A nonblank input line that fails URL validation or timestamp decoding is retained as an output row:

* `timestamp_utc` is empty.
* `url` contains the original input value after the input line's surrounding whitespace has been stripped.
* A warning is written to stderr identifying the input line and the validation or decoding error.

Invalid records do not terminate processing of subsequent input records.

### Blank lines and duplicates

* Blank or whitespace-only input lines are ignored.
* Duplicate nonblank input lines are preserved as separate output rows.
* The tool does not deduplicate records.

### Processing and file replacement

* Input is processed incrementally rather than loaded entirely into memory.
* Output is written to a temporary file in the destination directory.
* The completed temporary file is flushed and synchronized before it replaces the destination.
* The destination is replaced using the operating system's `os.replace` operation.
* If processing fails before replacement, the temporary file is removed where possible and the existing destination is not replaced by a partially written output.

### Processing results and exit codes

The Python `process_file` function returns a tuple:

```python
(successful_count, failed_count)
```

The command-line interface uses these exit codes:

| Exit code | Meaning |
|---|---|
| `0` | Processing completed with no invalid records. |
| `1` | Processing completed, but one or more records were invalid. |
| `2` | A processing-level error prevented successful completion. |

### Consequences

* Good, because downstream consumers can rely on stable column names and ordering.
* Good, because invalid records remain available for correction or later review.
* Good, because duplicates are not silently discarded.
* Good, because a completed output replaces the destination rather than exposing an intermediate file.
* Good, because incremental processing supports large input files.
* Bad, because consumers must handle empty timestamps for invalid records.
* Bad, because the two-column format does not provide a dedicated error-status or diagnostic column.
* Neutral, because warnings provide diagnostics separately from the CSV data.

### Confirmation

The implementation and automated tests can confirm that:

* The header names and ordering are stable.
* Valid timestamps use ISO 8601 UTC with millisecond precision and a trailing `Z`.
* Valid URLs are normalized before output.
* Invalid records are retained with an empty timestamp and original URL.
* Invalid records produce warnings and do not prevent subsequent records from being processed.
* Blank lines are ignored.
* Duplicate URLs are preserved.
* Empty input produces a header-only CSV.
* Output is written through a temporary file and replaced after successful processing.
* The function returns the successful and failed record counts.
* The command-line interface returns the documented exit codes.

Relevant implementation and tests:

* `linkedin_posts_to_csv.py`
* `tests/test_linkedin_posts_to_csv.py`

The tests establish the implemented behavior for the cases they exercise. They do not establish compatibility with every possible CSV consumer or guarantee identical filesystem replacement semantics across all operating systems and failure conditions.

## Pros and Cons of the Options

### Use a two-column CSV with explicit invalid-record retention and atomic replacement

This is the current implementation.

* Good, because the schema is small and straightforward.
* Good, because invalid input remains available for review.
* Good, because duplicate records are preserved.
* Good, because the output can be processed incrementally.
* Good, because writing to a temporary file reduces the risk of leaving a partial final output.
* Bad, because an empty timestamp must be interpreted as an invalid or unavailable record.
* Bad, because the CSV does not contain the validation error or a separate status field.

### Emit only valid records and omit invalid input

Write a CSV containing only successfully processed URLs.

* Good, because every output row has a valid timestamp.
* Good, because downstream consumers do not need to handle blank timestamps.
* Bad, because invalid input is silently lost unless a separate error-reporting mechanism is introduced.
* Bad, because output rows no longer provide a complete record of the nonblank input.
* Bad, because users may not know which input entries need correction.

### Use a richer CSV schema with additional status and diagnostic columns

Add fields such as a record status and an error description.

* Good, because validity and error details are explicit in the output.
* Good, because downstream processing can distinguish successful and unsuccessful records without relying on an empty timestamp.
* Bad, because it expands the output schema and creates additional compatibility obligations.
* Bad, because it duplicates diagnostic information already available through stderr.
* Neutral, because a richer schema may be appropriate if the tool later becomes a broader data-ingestion pipeline.

## More Information

### Current implementation details

The implementation uses Python's `csv.writer`, writes UTF-8 output, and processes the input incrementally. The input reader accepts UTF-8 with an optional byte-order mark and replaces decoding errors rather than terminating on them.

The temporary output file is created in the destination directory. The implementation flushes and synchronizes the file before calling `os.replace`.

The `process_file` function rejects identical resolved input and output paths and returns successful and failed record counts.

### Known limitations and matters for future review

* Invalid rows retain the original URL text after surrounding whitespace is stripped; they are not normalized.
* Error descriptions are written to stderr, not included in the CSV.
* The current two-column schema does not include a separate status field.
* Atomic replacement behavior depends on the underlying filesystem and operating system. The implementation does not claim a universal guarantee against every possible hardware, filesystem, or power failure.
* The project should preserve the two-column contract unless a demonstrated downstream requirement justifies a deliberate schema change.

Related decisions:

* [Activity ID timestamp decoding](activity-id-timestamp-decoding.md)
* [Supported LinkedIn URL formats](linkedin-url-validation-and-normalization.md)