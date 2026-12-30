# Contributing

## Scope

Keep changes focused and consistent with the behavior documented in the README and [architecture overview](ARCHITECTURE.md). If a change alters an externally observable behavior or a durable design constraint, consider whether an ADR is required before implementation.

## Development environment

Requirements:

- Python 3.11 or later.
- uv.
- Windows PowerShell 7.x, macOS, and Linux are suitable development environments.

Install the declared development dependencies:

```powershell
uv sync
```

The runtime has no third-party dependencies. Development tools are declared in the `dev` dependency group in `pyproject.toml`; `uv.lock` records the resolved environment.

## Verification gate

Before proposing a change, run the complete local verification sequence from the repository root:

```powershell
uv run python tools/adr_check.py
uv run pytest -v
uv run pytest --cov --cov-report=term-missing
uv run ruff check .
uv run ruff format --check .
```

The ADR checker validates the repository's ADR structure and references. Pytest runs the automated tests. Coverage is branch-aware and has a configured minimum of 90%. Ruff checks the configured lint rules and formatting.

Do not treat one passing command as evidence that the whole gate passed. Record the exact commands and outcomes. If a command cannot be run, state that explicitly and explain why; do not imply it passed.

## Tests and fixtures

- Add or update tests for changed behavior, including relevant boundary and failure cases.
- Keep fixtures deterministic and local. Tests should not depend on live LinkedIn services, credentials, network availability, or mutable external content.
- Prefer small, readable test inputs that make the expected result clear.
- Preserve coverage of both successful and invalid input behavior.
- Do not weaken assertions or lower the coverage threshold merely to make a change pass.
- Keep test data representative of the contract being tested; do not describe a fixture as independent proof of LinkedIn's internal timestamp semantics.

## Documentation ownership

Update the README when user-facing usage, requirements, output, or limitations change. Update the architecture document when processing responsibilities, trust boundaries, or failure behavior change. Update verification guidance when the evidence process changes.

Keep examples executable or clearly illustrative. Check relative links and file paths after moving or renaming content. Avoid documenting behavior that is not present in the implementation or tests.

## Architecture Decision Records

ADRs live in the top-level `ADRs/` directory. Read [ADRs/_README.md](../ADRs/_README.md) and use [adr-template.md](../ADRs/adr-template.md) for new records.

An ADR is appropriate when a decision is consequential to reverse, constrains later work across components, and has genuine alternatives a reasonable engineer would consider. Do not create an ADR for every implementation detail.

Use the repository's required YAML front matter and complete status-history sentence. New ADRs begin as proposed. Do not change an ADR to accepted, rejected, deprecated, or superseded without the decision-maker's explicit decision. Keep the decision record separate from implementation commits when acceptance is pending.

The ADR checker is an automated structural check, not proof that the decision is sound or that its claims are independently verified. Review the evidence and links as well as the checker result.

## Pull requests and commits

- Keep each commit coherent and limited to its stated scope.
- Separate documentation-only changes from behavior changes where practical.
- Describe what changed, what was verified, and any remaining limitations.
- Do not include generated output, local environment files, secrets, or unrelated working notes.
