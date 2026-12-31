# Architecture

## Purpose and scope

This document describes the current implementation of lilinks: its processing flow, module responsibilities, trust boundaries, output behavior, and non-goals. It documents the code as it exists and identifies the accepted decisions recorded in the ADR directory.

## Processing flow

The command-line entry point parses input and output paths, configures warning-level logging, and calls `process_file`.

For each nonblank input line, `process_file`:

1. Strips surrounding whitespace from the line.
2. Validates and normalizes the URL with `clean_linkedin_url`.
3. Extracts the activity ID with `extract_post_id`.
4. Decodes the activity-ID timestamp with `decode_timestamp`, through `get_post_datetime`.
5. Writes a successful row, or logs a warning and writes an invalid row with an empty timestamp.
6. Updates the successful or failed count.

The output header is `timestamp_utc,url`. Blank lines are skipped. Duplicate entries are retained; no deduplication or sorting is performed.

## Module responsibilities

All production behavior currently resides in `linkedin_posts_to_csv.py`.

| Function | Responsibility |
|---|---|
| `clean_linkedin_url` | Validate accepted URL scheme, host, credentials, port, and nonempty path; remove query and fragment; lowercase scheme and netloc. |
| `extract_post_id` | Normalize the URL, locate the activity marker and 19-digit ID, and enforce the numeric ID range. |
| `decode_timestamp` | Shift the ID right 22 bits, interpret the result as Unix milliseconds, convert to UTC, and enforce the configured plausible date range. |
| `get_post_datetime` | Compose ID extraction and timestamp decoding for a URL. |
| `process_file` | Read the input incrementally, write CSV rows, log invalid entries, and publish the output file. |
| `main` | Parse command-line arguments, report counts, and map processing outcomes to exit codes. |

The implementation uses only the Python standard library at runtime. Development dependencies are declared in `pyproject.toml`.

## Input and URL trust boundary

Input lines are untrusted text. A line is not treated as a LinkedIn URL merely because it contains the word LinkedIn. The URL parser and explicit checks require HTTP or HTTPS, a hostname equal to `linkedin.com` or ending in `.linkedin.com`, no username or password, a port of none, 80, or 443, and a nonempty path.

The activity marker is matched by the compiled regular expression in the source. It accepts the `activity-` and `activity:` marker forms followed by exactly 19 digits in the supported path context. The implementation does not establish that a URL or activity ID exists on LinkedIn.

Normalization lowercases the scheme and network location, preserves the path, and removes query parameters and fragments. The path is not otherwise rewritten.

## Timestamp semantics

The implementation calculates:

```python
timestamp_ms = post_id >> 22
```

It interprets the result as Unix milliseconds and returns a timezone-aware UTC datetime. IDs must be greater than zero and no greater than `(1 << 63) - 1`. The decoded timestamp must fall between 2003-01-01 and 2100-01-01 UTC, inclusive. However, with the current positive signed 63-bit ID limit, shifting right by 22 bits can produce at most `2**41 - 1` milliseconds, which is 2039-09-07T15:47:35.551Z. The configured 2100 upper check is therefore unreachable under the current ID limit.

This is an activity-ID-derived timestamp. LinkedIn does not document the numeric ID's bit layout or the exact event represented by the decoded value. It is not authoritative LinkedIn publication metadata and does not independently establish publication time, existence, or activity type. The distinction is important when consuming the CSV: the field name `timestamp_utc` describes the value's representation and timezone, not an external verification guarantee.

## Output and failure behavior

The CSV writer emits the header `timestamp_utc,url`. Successful rows contain an ISO 8601 UTC timestamp with millisecond precision and a trailing `Z`, plus the normalized URL. Invalid nonblank rows contain an empty timestamp and the stripped original input. A warning identifies the input line and reason. Blank lines are omitted, and duplicates are preserved.

Input is opened as UTF-8 with BOM handling (`utf-8-sig`) and replacement of malformed byte sequences. The input is read incrementally with a 1 MiB buffer.

The output parent directory is created when necessary. A temporary file is created in that same directory, rows are written, the file is flushed and fsynced, and `os.replace` publishes it at the destination. The temporary file is removed on the handled failure path where possible. This reduces the risk of exposing a partially written destination, but it is not a universal guarantee of durability across all filesystems, operating systems, or hardware failures.

The resolved input and output paths must differ. A processing-level error is reported by the CLI with exit code 2. Completed processing returns 0 when no invalid entries occurred and 1 when one or more entries were invalid. The Python function returns the pair of successful and failed counts.

## Non-goals

The current utility does not:

- Connect to LinkedIn or call its APIs.
- Authenticate, scrape pages, or retrieve publication metadata.
- Confirm that a post exists or that its author published it at the decoded time.
- Guarantee support for every LinkedIn URL form or activity type.
- Deduplicate, reorder, enrich, or classify records.
- Treat invalid input as fatal to the entire batch when the output can still be completed.

## Related documents

- [Contribution and verification rules](CONTRIBUTING.md)
- [Independent verification guidance](verification/README.md)
- [Architecture Decision Records](../ADRs/_README.md)
