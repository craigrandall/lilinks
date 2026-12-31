"""
Automated tests for linkedin_posts_to_csv.py.

Coverage:
    - LinkedIn activity ID extraction
    - Timestamp decoding
    - Timestamp precision and UTC timezone
    - Invalid activity IDs
    - LinkedIn URL normalization
    - Tracking parameter removal
    - URL security validation
    - File processing and CSV generation
    - Invalid records and warning messages
    - Atomic output and temporary-file cleanup
    - Command-line arguments and exit codes
"""

import csv
import sys
from datetime import UTC, datetime

import pytest

import linkedin_posts_to_csv as app
from linkedin_posts_to_csv import (
    clean_linkedin_url,
    decode_timestamp,
    extract_post_id,
    get_post_datetime,
    main,
    process_file,
)

# ---------------------------------------------------------------------------
# Shared test data
# ---------------------------------------------------------------------------

VALID_URL = "https://www.linkedin.com/posts/username_activity-7218859278495813634-nG42"

VALID_TIMESTAMP = "2024-07-16T06:09:31.913Z"


# ---------------------------------------------------------------------------
# Timestamp decoder tests
# ---------------------------------------------------------------------------


class TestTimestampDecoder:
    def test_extract_post_id(self):
        assert extract_post_id(VALID_URL) == 7218859278495813634

    def test_extract_post_id_with_tracking_parameters(self):
        url = VALID_URL + "?utm_medium=member_desktop"

        assert extract_post_id(url) == 7218859278495813634

    def test_decode_known_timestamp(self):
        post_id = 7218859278495813634

        expected = datetime(2024, 7, 16, 6, 9, 31, 913000, tzinfo=UTC)

        assert decode_timestamp(post_id) == expected

    def test_decode_second_known_timestamp(self):
        post_id = 7357083005376458752

        expected = datetime(2025, 8, 1, 16, 21, 16, 474000, tzinfo=UTC)

        assert decode_timestamp(post_id) == expected

    def test_timestamp_is_utc(self):
        assert decode_timestamp(7218859278495813634).tzinfo == UTC

    def test_timestamp_precision(self):
        result = decode_timestamp(7218859278495813634)

        assert result.microsecond == 913000

    def test_lower_22_bits_do_not_affect_timestamp(self):
        post_id = 7218859278495813634

        original = decode_timestamp(post_id)
        modified = decode_timestamp((post_id & ~((1 << 22) - 1)) | 12345)

        assert original == modified

    def test_get_post_datetime(self):
        assert get_post_datetime(VALID_URL) == datetime(
            2024, 7, 16, 6, 9, 31, 913000, tzinfo=UTC
        )

    @pytest.mark.parametrize(
        "url",
        [
            "",
            "https://www.linkedin.com/",
            "https://www.linkedin.com/posts/username",
            "https://www.linkedin.com/posts/activity-12345",
            "https://www.linkedin.com/posts/activity-123456789012345678901",
            "https://example.com/activity-7218859278495813634",
        ],
    )
    def test_invalid_post_urls(self, url):
        with pytest.raises(ValueError):
            extract_post_id(url)

    @pytest.mark.parametrize("post_id", [0, -1, 1 << 63])
    def test_invalid_post_ids(self, post_id):
        with pytest.raises(ValueError):
            decode_timestamp(post_id)


# ---------------------------------------------------------------------------
# URL normalization tests
# ---------------------------------------------------------------------------


class TestURLNormalization:
    def test_remove_tracking_parameters(self):
        url = VALID_URL + (
            "?utm_medium=member_desktop&utm_source=share&trk=public_post"
        )

        assert clean_linkedin_url(url) == VALID_URL

    def test_remove_url_fragment(self):
        assert clean_linkedin_url(VALID_URL + "#comments") == VALID_URL

    def test_preserve_url_without_parameters(self):
        assert clean_linkedin_url(VALID_URL) == VALID_URL

    def test_preserve_path(self):
        result = clean_linkedin_url(VALID_URL + "?tracking=123")

        assert "/posts/" in result
        assert "activity-7218859278495813634" in result

    def test_normalize_hostname_case(self):
        url = VALID_URL.replace(
            "https://www.linkedin.com",
            "HTTPS://WWW.LINKEDIN.COM",
        )

        assert clean_linkedin_url(url).startswith("https://www.linkedin.com/")

    @pytest.mark.parametrize(
        "url",
        [
            "https://example.com/posts/activity-7218859278495813634",
            "https://linkedin.com.evil.example/posts/activity-7218859278495813634",
            "ftp://www.linkedin.com/posts/activity-7218859278495813634",
            "javascript://linkedin.com/posts/activity-7218859278495813634",
            "https://user:password@www.linkedin.com/posts/activity-7218859278495813634",
            "https://@www.linkedin.com/posts/activity-7218859278495813634",
            "https://www.linkedin.com:8080/posts/activity-7218859278495813634",
            "https://www.linkedin.com",
            "www.linkedin.com/posts/activity-7218859278495813634",
        ],
    )
    def test_reject_invalid_urls(self, url):
        with pytest.raises(ValueError):
            clean_linkedin_url(url)

    def test_accept_linkedin_subdomain(self):
        url = "https://uk.linkedin.com/posts/username_activity-7218859278495813634-nG42"

        assert clean_linkedin_url(url) == url

    def test_accept_http(self):
        url = VALID_URL.replace("https://", "http://")

        assert clean_linkedin_url(url) == url

    def test_reject_unexpected_port(self):
        url = (
            "https://www.linkedin.com:8443/posts/"
            "username_activity-7218859278495813634-nG42"
        )

        with pytest.raises(ValueError):
            clean_linkedin_url(url)


# ---------------------------------------------------------------------------
# File processing tests
# ---------------------------------------------------------------------------


class TestFileProcessing:
    def test_process_one_valid_url(self, tmp_path):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        input_file.write_text(VALID_URL + "\n", encoding="utf-8")

        successful, failed = process_file(input_file, output_file)

        assert (successful, failed) == (1, 0)

        with output_file.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))

        assert rows == [
            ["timestamp_utc", "url"],
            [VALID_TIMESTAMP, VALID_URL],
        ]

    def test_process_multiple_valid_urls(self, tmp_path):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        second_url = (
            "https://www.linkedin.com/posts/"
            "anotheruser_activity-7357083005376458752-abc"
        )

        input_file.write_text(
            f"{VALID_URL}\n{second_url}\n",
            encoding="utf-8",
        )

        successful, failed = process_file(input_file, output_file)

        assert (successful, failed) == (2, 0)

        with output_file.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))

        assert len(rows) == 3
        assert rows[1] == [VALID_TIMESTAMP, VALID_URL]
        assert rows[2][0] == "2025-08-01T16:21:16.474Z"
        assert rows[2][1] == second_url

    def test_remove_tracking_parameters_in_output(self, tmp_path):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        input_file.write_text(
            VALID_URL + "?utm_source=share#comments\n",
            encoding="utf-8",
        )

        successful, failed = process_file(input_file, output_file)

        assert (successful, failed) == (1, 0)

        with output_file.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))

        assert rows[1] == [VALID_TIMESTAMP, VALID_URL]

    def test_preserve_duplicate_urls(self, tmp_path):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        input_file.write_text(
            f"{VALID_URL}\n{VALID_URL}\n",
            encoding="utf-8",
        )

        successful, failed = process_file(input_file, output_file)

        assert (successful, failed) == (2, 0)

        with output_file.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))

        assert len(rows) == 3
        assert rows[1] == rows[2]

    def test_ignore_blank_lines(self, tmp_path):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        input_file.write_text(
            f"\n  \n{VALID_URL}\n\n",
            encoding="utf-8",
        )

        successful, failed = process_file(input_file, output_file)

        assert (successful, failed) == (1, 0)

        with output_file.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))

        assert len(rows) == 2

    def test_empty_input_produces_header_only(self, tmp_path):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        input_file.write_text("", encoding="utf-8")

        successful, failed = process_file(input_file, output_file)

        assert (successful, failed) == (0, 0)

        with output_file.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))

        assert rows == [["timestamp_utc", "url"]]

    def test_invalid_url_is_retained_with_blank_timestamp(self, tmp_path, caplog):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        invalid_url = "https://example.com/not-a-linkedin-post"

        input_file.write_text(
            f"{VALID_URL}\n{invalid_url}\n",
            encoding="utf-8",
        )

        with caplog.at_level("WARNING"):
            successful, failed = process_file(input_file, output_file)

        assert (successful, failed) == (1, 1)
        assert "Line 2:" in caplog.text
        assert invalid_url in caplog.text

        with output_file.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))

        assert rows[2] == ["", invalid_url]

    def test_invalid_activity_id_is_retained(self, tmp_path):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        invalid_url = (
            "https://www.linkedin.com/posts/username_activity-1234567890123456789-abc"
        )

        input_file.write_text(invalid_url + "\n", encoding="utf-8")

        successful, failed = process_file(input_file, output_file)

        assert (successful, failed) == (0, 1)

        with output_file.open(encoding="utf-8", newline="") as file:
            rows = list(csv.reader(file))

        assert rows[1] == ["", invalid_url]

    def test_utf8_bom_is_supported(self, tmp_path):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        input_file.write_text(
            VALID_URL + "\n",
            encoding="utf-8-sig",
        )

        successful, failed = process_file(input_file, output_file)

        assert (successful, failed) == (1, 0)

    def test_create_missing_output_parent_directories(self, tmp_path):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "nested" / "folder" / "output.csv"

        input_file.write_text(VALID_URL + "\n", encoding="utf-8")

        successful, failed = process_file(input_file, output_file)

        assert (successful, failed) == (1, 0)
        assert output_file.is_file()

    def test_reject_same_input_and_output_path(self, tmp_path):
        input_file = tmp_path / "input.txt"
        input_file.write_text(VALID_URL + "\n", encoding="utf-8")

        with pytest.raises(ValueError, match="different"):
            process_file(input_file, input_file)

    def test_reject_missing_input_file(self, tmp_path):
        input_file = tmp_path / "missing.txt"
        output_file = tmp_path / "output.csv"

        with pytest.raises(FileNotFoundError):
            process_file(input_file, output_file)

        assert not output_file.exists()

    def test_reject_output_path_that_is_directory(self, tmp_path):
        input_file = tmp_path / "input.txt"
        output_directory = tmp_path / "output"

        input_file.write_text(VALID_URL + "\n", encoding="utf-8")
        output_directory.mkdir()

        with pytest.raises(ValueError, match="directory"):
            process_file(input_file, output_directory)

    def test_reject_output_parent_that_is_file(self, tmp_path):
        input_file = tmp_path / "input.txt"
        parent_file = tmp_path / "parent"

        input_file.write_text(VALID_URL + "\n", encoding="utf-8")
        parent_file.write_text("not a directory", encoding="utf-8")

        with pytest.raises(OSError):
            process_file(input_file, parent_file / "output.csv")

    def test_existing_output_is_replaced_on_success(self, tmp_path):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        input_file.write_text(VALID_URL + "\n", encoding="utf-8")
        output_file.write_text("old content", encoding="utf-8")

        successful, failed = process_file(input_file, output_file)

        assert (successful, failed) == (1, 0)
        assert output_file.read_text(encoding="utf-8").startswith("timestamp_utc,url")
        assert "old content" not in output_file.read_text(encoding="utf-8")

    def test_failed_replace_preserves_existing_output_and_cleans_temp(
        self, tmp_path, monkeypatch
    ):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        input_file.write_text(VALID_URL + "\n", encoding="utf-8")
        output_file.write_text("original output", encoding="utf-8")

        def fail_replace(source, destination):
            raise OSError("simulated replacement failure")

        monkeypatch.setattr(app.os, "replace", fail_replace)

        with pytest.raises(OSError, match="simulated"):
            process_file(input_file, output_file)

        assert output_file.read_text(encoding="utf-8") == "original output"

        temporary_files = list(tmp_path.glob(".output.csv.*.tmp"))
        assert temporary_files == []

    def test_failed_temp_file_creation_does_not_replace_output(
        self, tmp_path, monkeypatch
    ):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        input_file.write_text(VALID_URL + "\n", encoding="utf-8")
        output_file.write_text("original output", encoding="utf-8")

        def fail_mkstemp(**kwargs):
            raise OSError("simulated temporary-file failure")

        monkeypatch.setattr(app.tempfile, "mkstemp", fail_mkstemp)

        with pytest.raises(OSError, match="temporary-file failure"):
            process_file(input_file, output_file)

        assert output_file.read_text(encoding="utf-8") == "original output"


# ---------------------------------------------------------------------------
# Command-line interface tests
# ---------------------------------------------------------------------------


class TestCommandLine:
    def test_main_success(self, tmp_path, monkeypatch, capsys):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        input_file.write_text(VALID_URL + "\n", encoding="utf-8")

        monkeypatch.setattr(
            sys,
            "argv",
            ["linkedin_posts_to_csv.py", str(input_file), str(output_file)],
        )

        result = main()

        captured = capsys.readouterr()

        assert result == 0
        assert "Processing complete." in captured.out
        assert "Successfully processed: 1" in captured.out
        assert "Invalid entries:        0" in captured.out
        assert str(output_file.resolve()) in captured.out
        assert captured.err == ""

    def test_main_returns_one_for_invalid_entries(self, tmp_path, monkeypatch, capsys):
        input_file = tmp_path / "input.txt"
        output_file = tmp_path / "output.csv"

        input_file.write_text(
            f"{VALID_URL}\nhttps://example.com/invalid\n",
            encoding="utf-8",
        )

        monkeypatch.setattr(
            sys,
            "argv",
            ["linkedin_posts_to_csv.py", str(input_file), str(output_file)],
        )

        result = main()

        captured = capsys.readouterr()

        assert result == 1
        assert "Successfully processed: 1" in captured.out
        assert "Invalid entries:        1" in captured.out

    def test_main_returns_two_for_processing_error(self, tmp_path, monkeypatch, capsys):
        input_file = tmp_path / "missing.txt"
        output_file = tmp_path / "output.csv"

        monkeypatch.setattr(
            sys,
            "argv",
            ["linkedin_posts_to_csv.py", str(input_file), str(output_file)],
        )

        result = main()

        captured = capsys.readouterr()

        assert result == 2
        assert "ERROR:" in captured.err
        assert "Input file not found" in captured.err

    def test_main_rejects_missing_arguments(self, monkeypatch):
        monkeypatch.setattr(
            sys,
            "argv",
            ["linkedin_posts_to_csv.py"],
        )

        with pytest.raises(SystemExit) as exc_info:
            main()

        assert exc_info.value.code == 2

    def test_main_rejects_extra_arguments(self, monkeypatch):
        monkeypatch.setattr(
            sys,
            "argv",
            [
                "linkedin_posts_to_csv.py",
                "input.txt",
                "output.csv",
                "unexpected",
            ],
        )

        with pytest.raises(SystemExit) as exc_info:
            main()

        assert exc_info.value.code == 2


# ---------------------------------------------------------------------------
# Regression tests
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (
            "https://www.linkedin.com/posts/activity-6603817662688702465"
            "?utm_source=chatgpt.com",
            6603817662688702465,
        ),
        (
            "https://www.linkedin.com/feed/update/"
            "urn:li:activity:7056205139929366529/"
            "?utm_source=chatgpt.com",
            7056205139929366529,
        ),
        (
            "https://www.linkedin.com/posts/activity-7193517581419380736"
            "?utm_source=chatgpt.com",
            7193517581419380736,
        ),
        (
            "https://www.linkedin.com/posts/activity-7390255662376824832"
            "?utm_source=chatgpt.com",
            7390255662376824832,
        ),
        (
            "https://www.linkedin.com/posts/"
            "lukedwaite_four-years-ago-i-read-making-better-coffee-"
            "activity-7536857093148938241-QR70?utm_source=chatgpt.com",
            7536857093148938241,
        ),
    ],
)
def test_extract_post_id_from_golden_links(url, expected):
    assert extract_post_id(url) == expected


# ---------------------------------------------------------------------------
# URL and activity-marker boundary coverage
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "url",
    [
        "https://www.linkedin.com/posts/activity-123456789012345678",
        "https://www.linkedin.com/posts/activity-12345678901234567890",
        "https://www.linkedin.com/posts/activity_7218859278495813634",
        "https://www.linkedin.com/posts/activity-7218859278495813634x",
        "https://www.linkedin.com/posts/xactivity-7218859278495813634",
    ],
)
def test_reject_malformed_activity_markers(url):
    with pytest.raises(ValueError):
        extract_post_id(url)


def test_reject_multiple_activity_ids_in_one_url():
    url = (
        "https://www.linkedin.com/posts/"
        "activity-7218859278495813634/activity-7357083005376458752"
    )

    with pytest.raises(ValueError, match="Multiple activity IDs"):
        extract_post_id(url)


def test_accept_colon_activity_marker():
    url = "https://www.linkedin.com/feed/update/urn:li:activity:7056205139929366529/"

    assert extract_post_id(url) == 7056205139929366529


def test_accept_activity_marker_case_insensitively():
    url = "https://www.linkedin.com/posts/ACTIVITY-7218859278495813634"

    assert extract_post_id(url) == 7218859278495813634


@pytest.mark.parametrize(
    "url",
    [
        "https://.linkedin.com/posts/activity-7218859278495813634",
        "https://www.linkedin.com./posts/activity-7218859278495813634",
        "https://foo..linkedin.com/posts/activity-7218859278495813634",
        "https://linkedin.com.evil.example/posts/activity-7218859278495813634",
        "https://notlinkedin.com/posts/activity-7218859278495813634",
    ],
)
def test_reject_malformed_or_deceptive_linkedin_hosts(url):
    with pytest.raises(ValueError):
        clean_linkedin_url(url)


@pytest.mark.parametrize(
    ("scheme", "port"),
    [
        ("http", 80),
        ("https", 443),
    ],
)
def test_accept_scheme_specific_default_port(scheme, port):
    url = (
        f"{scheme}://www.linkedin.com:{port}/posts/"
        "username_activity-7218859278495813634"
    )

    assert clean_linkedin_url(url) == url


@pytest.mark.parametrize(
    "url",
    [
        "https://www.linkedin.com:80/posts/activity-7218859278495813634",
        "http://www.linkedin.com:443/posts/activity-7218859278495813634",
        "https://www.linkedin.com:/posts/activity-7218859278495813634",
        "https://www.linkedin.com:abc/posts/activity-7218859278495813634",
    ],
)
def test_reject_mismatched_empty_or_invalid_ports(url):
    with pytest.raises(ValueError):
        clean_linkedin_url(url)
