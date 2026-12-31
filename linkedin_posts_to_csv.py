#!/usr/bin/env -S uv run
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///

"""
===============================================================================
LinkedIn Post URL Timestamp Extractor
===============================================================================

PURPOSE
-------
Extract the UTC timestamp encoded in LinkedIn post activity IDs and
produce a CSV containing the timestamp and cleaned LinkedIn post URL.

The timestamp is decoded locally from the 19-digit activity ID. No LinkedIn
API, authentication, web scraping, or third-party Python packages are used.

INPUT
-----
A UTF-8 text file containing LinkedIn post URLs, one per line.

Example:
    https://www.linkedin.com/posts/username_activity-7218859278495813634-nG42?utm_medium=member_desktop
    https://www.linkedin.com/posts/anotheruser_activity-7357083005376458752-abc

Blank lines are ignored.

OUTPUT
------
A CSV file with two columns:

    timestamp_utc,url

Example:
    timestamp_utc,url
    2024-12-14T18:22:11.123Z,https://www.linkedin.com/posts/username_activity-7218859278495813634-nG42

URL query parameters and fragments are removed, including tracking parameters
such as utm_medium, utm_source, and trk.

Invalid URLs are retained in the CSV with an empty timestamp_utc field and are
reported as warnings on stderr.

USAGE
-----
1. Run directly with uv (recommended):

    uv run linkedin_posts_to_csv.py input.txt output.csv

2. Make executable on Linux/macOS:

    chmod +x linkedin_posts_to_csv.py
    ./linkedin_posts_to_csv.py input.txt output.csv

3. Specify absolute paths:

    uv run linkedin_posts_to_csv.py `
        "C:\\Data\\linkedin_urls.txt" `
        "C:\\Data\\linkedin_posts.csv"

4. Import and call from another Python script:

    from pathlib import Path
    from linkedin_posts_to_csv import process_file

    successful, failed = process_file(
        Path("input.txt"),
        Path("output.csv"),
    )

    print(f"Successful: {successful}")
    print(f"Failed: {failed}")

REQUIREMENTS
------------
- Python 3.11 or later.
- uv (https://docs.astral.sh/uv/)
- No third-party Python dependencies.

PROCESSING CHARACTERISTICS
--------------------------
- Processes input incrementally; does not load the entire file into memory.
- Supports large input files.
- Preserves duplicate URLs.
- Removes URL query parameters and fragments.
- Writes to a temporary file before atomically replacing the destination.
- Does not leave a partially written final CSV if processing fails.
- Returns exit code 0 when all entries are valid.
- Returns exit code 1 when invalid entries are encountered.
- Returns exit code 2 for processing-level errors.

TIMESTAMP ACCURACY
------------------
The decoder extracts a timestamp from the LinkedIn activity ID and
interprets the result as Unix milliseconds since the Unix epoch. It does not
use Twitter's custom Snowflake epoch.

The exact event represented by the ID-derived value is not documented by
LinkedIn. The value is not independently verified against LinkedIn's creation
or publication metadata.

===============================================================================
"""

from __future__ import annotations

import argparse
import csv
import logging
import os
import re
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

# LinkedIn activity ID configuration.

POST_ID_PATTERN = re.compile(
    r"(?:^|[/_:-])activity[:-](\d{19})(?=[/?#&_-]|$)",
    re.IGNORECASE,
)

MAX_POST_ID = (1 << 63) - 1

EARLIEST_TIMESTAMP = datetime(2003, 1, 1, tzinfo=UTC)
LATEST_TIMESTAMP = datetime(2100, 1, 1, tzinfo=UTC)

BUFFER_SIZE = 1024 * 1024


def extract_post_id(url: str) -> int:
    """Extract the 19-digit LinkedIn activity ID."""

    normalized_url = clean_linkedin_url(url)
    matches = list(POST_ID_PATTERN.finditer(normalized_url))

    if not matches:
        raise ValueError("No valid 19-digit activity ID found.")

    if len(matches) > 1:
        raise ValueError("Multiple activity IDs found.")

    post_id = int(matches[0].group(1))

    if not 0 < post_id <= MAX_POST_ID:
        raise ValueError("Activity ID is outside the valid range.")

    return post_id


def decode_timestamp(post_id: int) -> datetime:
    """
    Decode the timestamp derived from a LinkedIn activity ID.

    The implementation shifts right by 22 bits and interprets the result as
    Unix milliseconds. LinkedIn does not document the exact semantics of this
    ID-derived timestamp.
    """

    if not 0 < post_id <= MAX_POST_ID:
        raise ValueError(f"Post ID must be between 1 and {MAX_POST_ID}.")

    timestamp_ms = post_id >> 22

    try:
        timestamp = datetime.fromtimestamp(
            timestamp_ms / 1000,
            tz=UTC,
        )
    except (OverflowError, OSError, ValueError) as exc:
        raise ValueError("Decoded timestamp is invalid.") from exc

    if not EARLIEST_TIMESTAMP <= timestamp <= LATEST_TIMESTAMP:
        raise ValueError(f"Decoded timestamp is implausible: {timestamp.isoformat()}")

    return timestamp


def get_post_datetime(url: str) -> datetime:
    """Return the UTC timestamp encoded in a LinkedIn post URL."""

    return decode_timestamp(extract_post_id(url))


def clean_linkedin_url(url: str) -> str:
    """Remove query parameters and fragments from a LinkedIn URL."""

    try:
        parts = urlsplit(url)

        hostname = (parts.hostname or "").lower()
        scheme = parts.scheme.lower()

        if (
            not hostname
            or hostname.startswith(".")
            or hostname.endswith(".")
            or ".." in hostname
            or not (hostname == "linkedin.com" or hostname.endswith(".linkedin.com"))
        ):
            raise ValueError("URL does not belong to linkedin.com.")

        if scheme not in ("http", "https"):
            raise ValueError("Unsupported URL scheme.")

        if parts.username is not None or parts.password is not None:
            raise ValueError("URL credentials are not permitted.")

        if parts.netloc.endswith(":"):
            raise ValueError("URL port must not be empty.")

        expected_port = 80 if scheme == "http" else 443
        if parts.port not in (None, expected_port):
            raise ValueError("Unexpected URL port.")

        if not parts.path:
            raise ValueError("URL has no post path.")

        return urlunsplit(
            (
                parts.scheme.lower(),
                parts.netloc.lower(),
                parts.path,
                "",
                "",
            )
        )

    except ValueError as exc:
        raise ValueError(f"Invalid LinkedIn URL: {exc}") from exc


def process_file(
    input_path: Path,
    output_path: Path,
) -> tuple[int, int]:
    """
    Process the input incrementally and write the resulting CSV.

    Returns:
        (successful_count, failed_count)
    """

    input_path = input_path.resolve()
    output_path = output_path.resolve()

    if input_path == output_path:
        raise ValueError("Input and output files must be different.")

    if not input_path.is_file():
        raise FileNotFoundError(f"Input file not found: {input_path}")

    if output_path.exists() and output_path.is_dir():
        raise ValueError("Output path is a directory.")

    output_path.parent.mkdir(parents=True, exist_ok=True)

    successful = 0
    failed = 0
    temporary_path = None

    try:
        fd, temporary_name = tempfile.mkstemp(
            prefix=f".{output_path.name}.",
            suffix=".tmp",
            dir=output_path.parent,
        )

        temporary_path = Path(temporary_name)

        with (
            input_path.open(
                "r",
                encoding="utf-8-sig",
                errors="replace",
                buffering=BUFFER_SIZE,
            ) as infile,
            os.fdopen(
                fd,
                "w",
                encoding="utf-8",
                newline="",
            ) as outfile,
        ):
            writer = csv.writer(outfile)

            writer.writerow(["timestamp_utc", "url"])

            for line_number, raw_line in enumerate(infile, start=1):
                original_url = raw_line.strip()

                if not original_url:
                    continue

                try:
                    cleaned_url = clean_linkedin_url(original_url)

                    timestamp = get_post_datetime(cleaned_url)

                    date_string = timestamp.isoformat(timespec="milliseconds").replace(
                        "+00:00", "Z"
                    )

                    writer.writerow(
                        [
                            date_string,
                            cleaned_url,
                        ]
                    )

                    successful += 1

                except ValueError as exc:
                    logging.warning(
                        "Line %d: %s | %s",
                        line_number,
                        exc,
                        original_url,
                    )

                    writer.writerow(
                        [
                            "",
                            original_url,
                        ]
                    )

                    failed += 1

            outfile.flush()
            os.fsync(outfile.fileno())

        os.replace(temporary_path, output_path)
        temporary_path = None

    finally:
        if temporary_path is not None:
            try:
                temporary_path.unlink(missing_ok=True)
            except OSError:
                logging.exception(
                    "Could not remove temporary file: %s",
                    temporary_path,
                )

    return successful, failed


def main() -> int:

    parser = argparse.ArgumentParser(
        description=("Extract LinkedIn post timestamps and produce a cleaned CSV.")
    )

    parser.add_argument(
        "input",
        type=Path,
        help="Input text file containing one LinkedIn URL per line.",
    )

    parser.add_argument(
        "output",
        type=Path,
        help="Output CSV filename.",
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=logging.WARNING,
        format="%(levelname)s: %(message)s",
    )

    try:
        successful, failed = process_file(
            args.input,
            args.output,
        )

        print()
        print("Processing complete.")
        print(f"Successfully processed: {successful:,}")
        print(f"Invalid entries:        {failed:,}")
        print(f"Total entries:          {successful + failed:,}")
        print(f"Output:                 {args.output.resolve()}")

        return 0 if failed == 0 else 1

    except (OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)

        return 2


if __name__ == "__main__":
    sys.exit(main())
