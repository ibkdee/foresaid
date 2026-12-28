# Method: QuixBugs programs

**Source.** QuixBugs, commit 4257f44b0ff1181dedaedee6a447e133219fcebf. The programs are used without changes.

**Programs.** bitcount, find_first_in_sorted, find_in_sorted, is_valid_parenthesization, lcs_length, levenshtein, max_sublist_sum and mergesort. They were chosen because their inputs and outputs are simple values. gcd was read while the source was being selected and was left out.

**Tests compared.**

1. The published test cases, run as ordinary Python assertions.
2. The same cases, run through Foresaid.
3. A fixed set of cases written by an AI model before it saw the programs or their published tests, run both ways.

For an equal comparison, the first five cases for each program are used, or fewer where fewer were published. The full published set is reported separately.

**Scoring.** A bug counts as found if at least one test passes on the corrected program and fails on the faulty one. Tests that fail on the corrected program are reported as false alarms. Errors and unsupported cases are reported separately. No case was changed after the results were seen.
