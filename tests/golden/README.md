# Golden URL fixtures

The files in this directory provide deterministic regression inputs and expected CSV output for the URL forms currently covered by the test suite.

The original source provenance for these five URLs was not recorded when the fixtures were added. The repository therefore cannot establish when or where each URL was observed, whether each post remains publicly accessible, or whether the examples represent the full range of LinkedIn URL formats.

The expected timestamps in `golden-links.csv` are decoder outputs used for regression testing. They are not independent confirmation of LinkedIn's timestamp semantics or authoritative publication metadata.

Do not use these fixtures as evidence that every LinkedIn URL form is supported. When adding a real-world example, record its source and observation date where appropriate, remove unnecessary personal data, and keep the test itself offline and deterministic.
