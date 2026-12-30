# Architecture Decision Records

This directory contains the architecture decisions for lilinks. ADRs are version-controlled records of consequential decisions and their context, alternatives, outcomes, and consequences.

## What qualifies as an ADR?

An architecture decision is a choice that:

1. Is expensive or disruptive to reverse;
2. Constrains later work across components or establishes a durable system contract; and
3. Had genuine alternatives that a reasonable engineer would weigh.

Do not use ADRs as a general-purpose change log or as a substitute for implementation documentation.

## File names and status

ADRs are version-controlled, so filenames should be concise and should not include dates or version numbers. Link to relevant source, tests, documentation, issues, and external evidence using stable, repository-relative paths where possible.

Each ADR begins with YAML front matter using the conventions in [adr-template.md](adr-template.md). New ADRs start with status `"proposed"`. The status history immediately below the title must be a complete sentence describing the record's status changes; do not leave a placeholder.

A proposed ADR is not an accepted decision. Change its status only when the decision-maker explicitly approves the outcome. When one ADR supersedes another, record the relationship in both records and use the superseding ADR's identifier or filename consistently.

## Writing and reviewing ADRs

Use [adr-template.md](adr-template.md) as the repository template. Complete the context, drivers, considered options, decision outcome, consequences, confirmation approach, pros and cons, and supporting information. Remove optional guidance text rather than leaving template placeholders in a completed record.

Prefer specific, testable statements. Separate facts established by source or tests from assumptions, hypotheses, and external claims. Link evidence close to the statement it supports. Describe what tests demonstrate and what they do not demonstrate.

The repository's ADR checker enforces structural and reference rules. Passing the checker does not establish that the decision is correct, that alternatives were fairly assessed, or that external claims are true.

## Current records

The following decisions were accepted by Craig on 2026-12-30:

- [Activity ID timestamp decoding](activity-id-timestamp-decoding.md)
- [LinkedIn URL validation and normalization](linkedin-url-validation-and-normalization.md)
- [CSV output contract](csv-output-contract.md)

Their accepted status is recorded in each ADR's YAML front matter and status history. Acceptance records the project's decisions; it does not elevate implementation tests into independent evidence of LinkedIn platform behavior.

## Resources

- [Architecture Decision Records](https://adr.github.io/)
- [Markdown Architecture Decision Records (MADR)](https://github.com/adr/madr)
- [MADR template](https://github.com/adr/madr/blob/develop/template/adr-template.md)
