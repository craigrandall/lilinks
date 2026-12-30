# Independent verification

## Purpose

This document describes how to record evidence about lilinks behavior without overstating what the evidence establishes. Verification should be reproducible, tied to a specific revision, and clear about the boundary between implementation tests and external claims.

## Evidence categories

Use the evidence type that matches the claim:

- **Source inspection** establishes what the inspected revision implements.
- **Automated tests** establish that specified test cases pass against that revision.
- **Static checks** establish that the configured checker or linter reported no violations in the inspected scope.
- **Independent reproduction** establishes that another run or environment obtained the recorded result.
- **External authoritative evidence** is required for claims about LinkedIn's actual platform behavior or metadata.

A passing unit test does not independently prove LinkedIn's internal timestamp encoding. A decoded value does not prove that a post exists or that the value equals its authoritative publication time.

## Reproducible record

For each material verification exercise, record:

1. Repository and exact commit SHA.
2. Date and environment, including operating system and Python version.
3. Exact commands or procedure used.
4. Results, including relevant output, counts, and exit codes.
5. Any deviations, skipped checks, warnings, or environmental limitations.
6. The conclusion supported by the evidence and what remains unproven.

Do not record a command as passed unless it was actually executed and its result observed. Preserve raw output where practical, or provide a stable reference to it. Avoid paraphrasing away failures or warnings.

## Recommended local checks

Run from the repository root:

```powershell
uv run python tools/adr_check.py
uv run pytest -v
uv run pytest --cov --cov-report=term-missing
uv run ruff check .
uv run ruff format --check .
```

Record each result independently. The coverage configuration requires at least 90% branch-aware coverage. The ADR checker and Ruff checks cover only the rules configured in the repository; none is a general correctness proof.

## Timestamp-specific claims

The implementation derives a candidate timestamp from the activity ID by shifting right 22 bits and interpreting the result as Unix milliseconds. Tests can establish that the implementation performs this calculation consistently and handles its configured range and formatting rules.

Those tests cannot establish that LinkedIn universally uses this encoding for all activity types, that an activity ID is genuine, or that the decoded timestamp equals authoritative publication metadata. Such claims require suitable independent evidence from LinkedIn documentation or platform data. Distinguish examples, hypotheses, observed API fields, and confirmed behavior.

## Recording results

A concise record may use this structure:

```text
Verification record
Repository:
Commit:
Date and environment:
Commands/procedure:
Observed results:
Deviations and limitations:
Supported conclusion:
Unproven claims:
```

Keep records in a clearly named location under this directory when they are intended to be version-controlled. Do not commit machine-specific paths, credentials, personal data, or transient logs without a clear need. Keep local working notes outside tracked documentation.
