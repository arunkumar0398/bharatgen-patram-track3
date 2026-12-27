# Track 3 submission checklist

- [x] Public code repository: https://github.com/arunkumar0398/bharatgen-patram-track3
- [x] Public Kaggle notebook: https://www.kaggle.com/code/rudra4shiva/bharatgen-patram-1-5-textbook-reconciliation?scriptVersionId=387406905
- [x] Two-page write-up and demo script in docs/
- [x] Version 6 metric summaries in evidence/v6/
- [x] Import raw Version 6 predictions and supporting evidence into evidence/v6/ and verify SHA-256 checksums
- [ ] Record and upload a video of at most three minutes, then add its URL to README.md
- [x] Public repository visibility verified; clean CPU checkout, frozen-project verification, original unit tests, and cached Version 6 rescore passed ([CI run](https://github.com/arunkumar0398/bharatgen-patram-track3/actions/runs/51594582490)).
- [x] Document the independent GitHub reproduction path and private Kaggle input limitation in README.
- [ ] Confirm full fresh CUDA inference independently if model access and compatible GPU are available; CPU rescoring is not fresh inference.
- [ ] Submit the repository, evaluation evidence, video and write-up on HackerEarth

Structured is the recommended operating point for the synthetic textbook holdout: 3/4 genuinely clean cases correctly accepted (75%), 3/20 overall acceptance (15%), and 16/16 unsafe cases not accepted. Zero observed silent errors is not a production safety guarantee. Verified is a stricter ablation with zero synthetic acceptance coverage and 12 correct accepted CORD totals out of 29 eligible receipts. Its selective accuracy on the synthetic holdout is undefined.
