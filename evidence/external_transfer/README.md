# Transfer to independently authored materials

Two descriptive experiments extend the Foresaid 0.1.1 prototype evaluation to externally authored artifacts. Neither is an independent investigator replication. Code and tests were not used to develop Foresaid. The public Python benchmark may be present in AI training data.

## Reproduce

Install Foresaid 0.1.1, its dependencies, Python 3.12 and Java 17 or later. On Unix:

    python fetch.py
    python quix/run.py
    python cdc/run.py

Upstream source is fetched at pinned revisions and checked against Git blob IDs. The case lists, protocol hashes, raw outcomes and reported summaries are included. The pre-run hash files record local hashes, not third-party timestamp attestations. Third-party source files are not redistributed.

## Python

Eight QuixBugs algorithms with published JSON test pairs; the original faulty and corrected implementations are unchanged. The ordinary runner uses Python assertions; Foresaid translates the identical test cases into named arguments and expected values. A GPT-6.2 assistant supplied five cases per algorithm before retrieving their implementation or published tests. The model saw algorithm names, not full documentation; it was not a separate paid model session. Matched-budget tests take the first min(5, number of published cases). Full suites are reported for sensitivity. Each call has a 0.25-second timeout. A timeout is recorded separately and counts as failure, not necessarily a semantic contradiction. The two failures on the corrected published suite were timeouts; the AI's two wrong expectations confused common substring with subsequence. Ordinary and Foresaid results are not independent observations. The test-writing comparison is descriptive and deliberately does not establish AI or human superiority.

## Surveys

All five CDC malaria health facility templates in the pinned repository compiled using the standard ODK validator. The existing range/selection patterns did not match any of the five. The sentinel-number pattern identified six questions in one exit interview workbook; all nine isolated constraint checks passed. Other four forms had no eligible cases. The trial did not verify whole interviews or establish absence of defects. Written instructions predate and are independent of Foresaid, but extraction and execution were conducted by the project.

Sensitivity: run the original five pre-fixed AI cases per program without truncation. This was added after the matched-budget result, not a new prospective primary analysis.
