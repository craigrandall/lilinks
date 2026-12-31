---
status: "accepted"
date: 2026-12-30
decision-makers: Craig
consulted: ChatGPT
informed: n/a — single-developer project
---

# Validate and normalize LinkedIn post URLs

*Status history: proposed 2026-12-30 for review; accepted 2026-12-30 by Craig.*

## Context and Problem Statement

The utility accepts LinkedIn post URLs, extracts an activity ID, and writes a cleaned URL to the output CSV. It must distinguish URLs that can be safely processed from malformed URLs, unrelated hosts, and inputs that could misrepresent another destination.

The current implementation accepts HTTP and HTTPS URLs on `linkedin.com` and its subdomains, removes query parameters and fragments, and extracts a 19-digit activity ID from a recognized activity marker. The project needs an explicit contract for supported URL forms, host validation, normalization, and rejected inputs.

This ADR concerns URL validation and normalization. It does not define the timestamp-decoding semantics or the CSV output contract.

## Decision Drivers

* Accept commonly encountered LinkedIn post URL formats.
* Avoid accepting URLs hosted on unrelated or deceptive domains.
* Remove tracking parameters and fragments from successfully processed URLs.
* Preserve the useful path information that identifies the post.
* Reject malformed or potentially misleading URL inputs.
* Keep processing local, deterministic, and dependency-free.

## Considered Options

* Accept LinkedIn-hosted HTTP and HTTPS URLs containing a recognized activity ID, and normalize them.
* Accept only a narrow canonical URL format.
* Accept arbitrary URLs and attempt to extract an activity ID without host validation.

## Decision Outcome

Chosen option: "Accept LinkedIn-hosted HTTP and HTTPS URLs containing a recognized activity ID, and normalize them".

The proposed URL contract is:

1. Accept only `http` and `https` schemes.
2. Accept the hostname `linkedin.com` or a hostname ending in `.linkedin.com`, without regard to hostname case.
3. Reject URL credentials.
4. Accept an unspecified port or the scheme's default port (`80` for HTTP, `443` for HTTPS); reject empty, invalid, non-default, or scheme-mismatched ports.
5. Require a nonempty path.
6. Require exactly one 19-digit activity ID in a recognized activity marker; reject URLs containing multiple recognized activity IDs.
7. Remove the query string and fragment from a successfully normalized URL.
8. Normalize the scheme and hostname to lowercase.
9. Preserve the path as supplied.
10. Reject inputs that fail validation rather than treating them as valid LinkedIn URLs.

The current activity marker expression supports both `activity-` and `activity:` representations, including forms encountered in `/posts/` paths and `/feed/update/` paths. Matching is case-insensitive. An ID must contain exactly 19 digits and be followed by a recognized boundary or the end of the URL.

The proposed decision does not claim that every LinkedIn URL containing an activity ID is supported. The accepted formats are those covered by the implementation and its tests.

### Consequences

* Good, because the host check rejects unrelated domains and deceptive suffixes such as `linkedin.com.evil.example`.
* Good, because query parameters and fragments do not create unnecessary variations in output URLs.
* Good, because the implementation can process multiple commonly encountered LinkedIn URL representations.
* Bad, because accepting all subdomains of `linkedin.com` is broader than accepting only `www.linkedin.com`.
* Bad, because preserving the original path means normalization does not guarantee one canonical URL representation.
* Neutral, because HTTP is accepted for compatibility even though HTTPS is generally preferable.
* Bad, because the current activity-marker extraction is not a complete validation of LinkedIn's URL routing conventions.

### Confirmation

The implementation and automated tests can confirm that:

* LinkedIn hostnames and subdomains are accepted.
* Unrelated and deceptive hostnames are rejected.
* HTTP and HTTPS are accepted, while unsupported schemes are rejected.
* Credentials, empty or invalid ports, non-default ports, and ports that do not match the scheme are rejected.
* Query strings and fragments are removed.
* Hostname and scheme case are normalized.
* Recognized activity-ID forms are extracted, while malformed markers and URLs containing multiple recognized IDs are rejected.
* Inputs without a valid activity ID are rejected.

Relevant implementation and tests:

* `linkedin_posts_to_csv.py`
* `tests/test_linkedin_posts_to_csv.py`

The tests establish the behavior of the implemented validation rules. They do not prove that the accepted set covers every URL format LinkedIn may generate, or that every accepted path corresponds to a currently existing post.

## Pros and Cons of the Options

### Accept LinkedIn-hosted HTTP and HTTPS URLs containing a recognized activity ID, and normalize them

This is the current implementation.

* Good, because it supports more than one commonly encountered activity URL representation.
* Good, because it removes tracking parameters and fragments without requiring network access.
* Good, because it rejects unrelated hosts and common URL deception patterns.
* Good, because it preserves the original post path.
* Bad, because accepting every subdomain is broader than a strict canonical-host policy.
* Bad, because the implementation does not validate the path against a complete official LinkedIn URL specification.

### Accept only a narrow canonical URL format

Restrict acceptance to a single scheme, hostname, and path structure.

* Good, because the accepted input space is easier to describe and test exhaustively.
* Good, because fewer URL forms reduce ambiguity.
* Bad, because legitimate LinkedIn URL variations would be rejected.
* Bad, because users would need to manually transform otherwise usable URLs.
* Neutral, because stricter acceptance does not necessarily establish that the resulting activity ID has authoritative publication semantics.

### Accept arbitrary URLs and attempt to extract an activity ID without host validation

Search any supplied URL for an activity marker and numeric ID.

* Good, because it could extract IDs from copied or transformed URLs.
* Bad, because an unrelated or deceptive host could be treated as a LinkedIn URL.
* Bad, because the resulting output URL could misrepresent the destination.
* Bad, because it weakens the tool's fundamental input-validation boundary.

## More Information

### Current implementation details

The current implementation uses `urllib.parse.urlsplit` and `urlunsplit` to parse and rebuild URLs. It validates the hostname, scheme, credentials, port, and path before returning a normalized URL.

The activity ID is extracted separately using a regular expression that recognizes an `activity-` or `activity:` marker followed by exactly 19 digits.

The implementation removes the entire query string and fragment. It does not selectively retain query parameters.

### Tested input matrix

The deterministic test suite covers the following input classes. This matrix describes the implementation's contract, not every URL LinkedIn may generate.

| Input class | Expected result | Test coverage |
|---|---|---|
| `www.linkedin.com` and `linkedin.com` | Accept | Existing valid URL and regression tests |
| A nonempty subdomain such as `uk.linkedin.com` | Accept | `test_accept_linkedin_subdomain` |
| Uppercase scheme/hostname | Accept and lowercase those components | `test_normalize_hostname_case` |
| HTTP with port 80; HTTPS with port 443 | Accept | `test_accept_scheme_specific_default_port` |
| No explicit port | Accept | Existing valid URL tests |
| Scheme-mismatched, empty, invalid, or non-default port | Reject | `test_reject_mismatched_empty_or_invalid_ports`, `test_reject_unexpected_port` |
| Trailing-dot, empty-label, unrelated, or deceptive hostname | Reject | `test_reject_malformed_or_deceptive_linkedin_hosts`, `test_reject_invalid_urls` |
| Credentials or unsupported scheme | Reject | `test_reject_invalid_urls` |
| `/posts/` with `activity-` and `/feed/update/` with `activity:` | Accept | Golden-link and colon-marker tests |
| 18-digit, 20-digit, malformed, or suffixed activity marker | Reject | `test_reject_malformed_activity_markers`, `test_invalid_post_urls` |
| More than one recognized activity ID | Reject as ambiguous | `test_reject_multiple_activity_ids_in_one_url` |
| Query string or fragment | Remove | Query/fragment normalization tests |

### Known limitations and matters for future review

* The accepted subdomain rule permits any syntactically nonempty hostname ending in `.linkedin.com`; it does not maintain a finite list of LinkedIn subdomains.
* The path is not restricted to a complete allowlist of LinkedIn routes; any path containing exactly one recognized activity marker can pass.
* The URL normalizer lowercases the scheme and network location but preserves the path.
* The current behavior should not be described as a complete or official LinkedIn URL specification.
* The golden URL fixtures do not have recorded source provenance; see [the golden fixture notes](../tests/golden/README.md).
* If additional real-world URL formats are encountered, add representative test cases before expanding the accepted set.

Related decisions:

* [Activity ID timestamp decoding](activity-id-timestamp-decoding.md)
* [CSV output contract](csv-output-contract.md)