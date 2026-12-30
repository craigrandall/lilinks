# LinkedIn Post Time

A lightweight Python utility that extracts UTC timestamps encoded in LinkedIn post URLs and produces a CSV containing the posting timestamp and cleaned URL.

The utility uses local timestamp decoding. It does not access LinkedIn, require authentication, use private APIs, or scrape web pages.

## Features

- Extracts the 19-digit LinkedIn activity ID from post URLs.
- Decodes the timestamp embedded in the activity ID.
- Produces UTC timestamps with millisecond precision.
- Removes URL query parameters and fragments, including tracking parameters such as `utm_source`, `utm_medium`, and `trk`.
- Processes large input files incrementally without loading the entire file into memory.
- Preserves duplicate URLs.
- Retains invalid entries in the output CSV for subsequent review.
- Writes output atomically to avoid publishing incomplete CSV files.
- Requires no third-party runtime dependencies.

## Requirements

- Python 3.11 or later.
- [uv](https://docs.astral.sh/uv/).

## Project Structure

```text
linkedin-post-time/
├── pyproject.toml
├── README.md
├── linkedin_posts_to_csv.py
└── tests/
    ├── __init__.py
    └── test_linkedin_posts_to_csv.py
```

## Usage

### Basic usage

The input is a UTF-8 text file containing one LinkedIn post URL per line.

Example: `linkedin_urls.txt`

```text
https://www.linkedin.com/posts/username_activity-7218859278495813634-nG42?utm_medium=member_desktop
https://www.linkedin.com/posts/anotheruser_activity-7357083005376458752-abc?trk=public_post
```

Run the utility:

```powershell
uv run linkedin_posts_to_csv.py linkedin_urls.txt linkedin_posts.csv
```

### Output

The resulting CSV contains two columns:

- `timestamp_utc`: Decoded posting timestamp in UTC.
- `url`: LinkedIn post URL without query parameters or fragments.

Example:

```csv
timestamp_utc,url
2024-07-16T06:09:31.913Z,https://www.linkedin.com/posts/username_activity-7218859278495813634-nG42
2025-08-01T16:21:16.474Z,https://www.linkedin.com/posts/anotheruser_activity-7357083005376458752-abc
```

Timestamps use ISO 8601 format with millisecond precision.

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

The script uses PEP 723 inline metadata, allowing uv to execute it independently of the project environment.

## How Timestamp Decoding Works

LinkedIn post URLs commonly contain an activity identifier resembling:

```text
activity-7218859278495813634
```

The 19-digit activity ID encodes a timestamp using a Snowflake-like bit structure.

The decoder extracts the upper 41 bits:

```python
timestamp_ms = post_id >> 22
```

These bits represent Unix milliseconds.

The resulting timestamp is converted to a timezone-aware UTC datetime.

**Important:** LinkedIn's timestamp calculation does not use Twitter's custom Snowflake epoch. Adding Twitter's epoch would produce an incorrect result.

## Error Handling

Invalid entries do not terminate batch processing.

Instead:

- A warning is written to stderr identifying the input line.
- The original URL is retained in the CSV.
- The corresponding `timestamp_utc` field is left empty.

Blank input lines are ignored.

### Exit Codes

| Exit code | Meaning |
|---|---|
| `0` | All nonblank entries processed successfully. |
| `1` | Processing completed, but one or more entries were invalid. |
| `2` | Processing-level error prevented successful completion. |

## Development

### Install development dependencies

```powershell
uv sync
```

This installs the development dependency group defined in `pyproject.toml` and creates or updates `uv.lock`.

### Run automated tests

```powershell
uv run pytest -v
```

### Run tests with coverage

```powershell
uv run pytest --cov --cov-report=term-missing
```

The project currently requires at least 90% code coverage.

### Lint

```powershell
uv run ruff check .
```

### Format

```powershell
uv run ruff format .
```

### Verify formatting

```powershell
uv run ruff format --check .
```

### Recommended verification sequence

```powershell
uv sync

uv run pytest -v

uv run pytest --cov --cov-report=term-missing

uv run ruff check .

uv run ruff format --check .
```

## Python API

The main processing function can also be imported and called from another Python program.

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

The function returns a tuple containing the successful and failed entry counts.

Additional functions are available for individual URL processing:

```python
from linkedin_posts_to_csv import (
    clean_linkedin_url,
    extract_post_id,
    get_post_datetime,
)

url = "https://www.linkedin.com/posts/username_activity-7218859278495813634-nG42"

cleaned_url = clean_linkedin_url(url)
post_id = extract_post_id(cleaned_url)
posted_at = get_post_datetime(cleaned_url)

print(cleaned_url)
print(post_id)
print(posted_at.isoformat())
```

## Accuracy and Limitations

The timestamp is derived from the activity ID, not retrieved from LinkedIn's authoritative publication metadata.

Consequently:

- The decoded timestamp represents the time encoded in the activity ID.
- It does not independently establish that the post exists.
- It does not independently verify the original author's publication time.
- Reposts and other activity types may require additional interpretation.
- The utility does not validate timestamps against LinkedIn itself.

The timestamp decoder should therefore be regarded as a deterministic local decoder, not an independently verified publication-date service.

## Dependencies

### Runtime

No third-party dependencies.

### Development

Development dependencies are managed by uv in `pyproject.toml`:

- pytest
- pytest-cov
- Ruff

## License

MIT License.

See [LICENSE](LICENSE) for details.
