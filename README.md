# lilinks

A lightweight Python utility that extracts the timestamp encoded in a LinkedIn post activity ID and writes the result, with a cleaned URL, to CSV.

Timestamp decoding is performed locally. The utility does not access LinkedIn, authenticate, call private APIs, or scrape web pages. The decoded value is an activity-ID-derived timestamp, not independently verified publication metadata.

## Features

- Extracts a 19-digit LinkedIn activity ID from a URL.
- Decodes its embedded Unix-millisecond timestamp and formats it as UTC.
- Removes query parameters and fragments from accepted LinkedIn URLs.
- Processes input incrementally rather than loading the whole file into memory.
- Preserves duplicate entries and retains invalid nonblank entries for review.
- Writes through a temporary file in the destination directory before replacing the destination.
- Has no third-party runtime dependencies.

## Requirements

- Python 3.11 or later.
- [uv](https://docs.astral.sh/uv/).

## Usage

The input is a UTF-8 text file containing one LinkedIn URL per line. Blank lines are ignored.

`linkedin_urls.txt`:

```text
https://www.linkedin.com/posts/username_activity-7218859278495813634-nG42?utm_medium=member_desktop
https://www.linkedin.com/posts/anotheruser_activity-7357083005376458752-abc?trk=public_post
```

Run:

```powershell
uv run linkedin_posts_to_csv.py linkedin_urls.txt linkedin_posts.csv
```

The CSV has two columns, `timestamp_utc` and `url`:

```csv
timestamp_utc,url
2024-07-16T06:09:31.913Z,https://www.linkedin.com/posts/username_activity-7218859278495813634-nG42
2025-08-01T16:21:16.474Z,https://www.linkedin.com/posts/anotheruser_activity-7357083005376458752-abc
```

Timestamps use ISO 8601 UTC notation with millisecond precision and a trailing `Z`. CSV quoting is handled by Python's `csv` module; the examples omit quotes because these values do not require them.

### Absolute paths

```powershell
uv run linkedin_posts_to_csv.py `
    "C:\Data\linkedin_urls.txt" `
    "C:\Data\linkedin_posts.csv"
```

### Executable script

On Linux/macOS:

```bash
chmod +x linkedin_posts_to_csv.py
./linkedin_posts_to_csv.py input.txt output.csv
```

The script declares PEP 723 inline metadata, so uv can run it without installing third-party runtime dependencies.

## Processing and errors

Each nonblank input line is processed independently. Accepted URLs are normalized by removing query parameters and fragments. If a line is invalid, the program writes a warning to stderr, preserves the stripped original line in the CSV, and leaves its timestamp field empty. Processing continues.

| Exit code | Meaning |
|---|---|
| `0` | All nonblank entries processed successfully. |
| `1` | Processing completed, but at least one entry was invalid. |
| `2` | A processing-level error prevented successful completion. |

The Python API function `process_file(input_path, output_path)` returns a tuple: `(successful_count, failed_count)`. It rejects identical resolved input and output paths. Input is read as UTF-8 with an optional BOM; malformed byte sequences are replaced during decoding.

## Timestamp decoding

The activity ID is a 19-digit integer. The implementation obtains the candidate Unix timestamp in milliseconds by shifting the ID right 22 bits:

```python
timestamp_ms = post_id >> 22
```

The lower 22 bits do not contribute to the decoded timestamp. The resulting value is converted to a timezone-aware UTC datetime. The implementation also rejects IDs outside its configured numeric range and decoded timestamps outside 2003-01-01 through 2100-01-01 UTC. With the current positive signed 63-bit ID limit and 22-bit shift, however, the largest mathematically representable decoded value is 2039-09-07T15:47:35.551Z; the 2100 upper check is therefore unreachable under the current ID limit.

This is a deterministic decoding rule implemented by this project. It is not a claim that every decoded value equals LinkedIn's authoritative publication time.

## Python API

```python
from pathlib import Path

from linkedin_posts_to_csv import process_file

successful, failed = process_file(
    Path("linkedin_urls.txt"),
    Path("linkedin_posts.csv"),
)

print(f"Successfully processed: {successful}")
print(f"Invalid entries: {failed}")
```

Individual URL helpers are also available:

```python
from linkedin_posts_to_csv import (
    clean_linkedin_url,
    extract_post_id,
    get_post_datetime,
)

url = "https://www.linkedin.com/posts/username_activity-7218859278495813634-nG42"
cleaned_url = clean_linkedin_url(url)
post_id = extract_post_id(cleaned_url)
decoded_at = get_post_datetime(cleaned_url)
```

## Development

Install the development dependency group:

```powershell
uv sync
```

Run the verification commands:

```powershell
uv run pytest -v
uv run pytest --cov --cov-report=term-missing
uv run ruff check .
uv run ruff format --check .
```

Coverage is configured to fail below 90%. Ruff uses an 88-character line length, targets Python 3.11, and enables E, F, I, UP, and B rules. See [CONTRIBUTING](docs/CONTRIBUTING.md) for the full verification gate and [verification guidance](docs/verification/README.md) for recording independent evidence.

## Project structure

```text
lilinks/
├── ADRs/                  # Architecture decisions and template
├── docs/                  # Architecture, contribution, verification guidance
├── tests/                 # Automated tests
├── tools/                 # Repository maintenance tools
├── linkedin_posts_to_csv.py
├── pyproject.toml
└── uv.lock
```

## Accuracy and limitations

The timestamp is derived from the activity ID; it is not retrieved from LinkedIn's authoritative publication metadata. Decoding does not prove that a post exists or independently verify when its author published it. Reposts and other activity types may require additional interpretation. The utility does not validate decoded timestamps against LinkedIn.

The URL checks are implementation-level acceptance rules, not a complete specification of every URL LinkedIn may issue. See the accepted [Architecture Decision Records](ADRs/_README.md) for the project's documented decisions and their evidence and limitations.

## Dependencies

- Runtime: none beyond the Python standard library.
- Development: pytest, pytest-cov, and Ruff, managed by uv in `pyproject.toml`.

## License

MIT License. See [LICENSE-MIT](LICENSE-MIT) for details.
