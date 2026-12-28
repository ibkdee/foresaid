# Programs and forms from other projects

Two small trials on programs and forms that were not used to build Foresaid. Source files are downloaded at fixed revisions, checked against their Git identifiers and not copied here.

```
python fetch.py
python quix/run.py
python cdc/run.py
```

## Eight Python programs

QuixBugs is a public set of programs with known bugs, corrected versions and published tests. Eight were chosen because their inputs and outputs are simple values. The rules and test cases were fixed before the programs were run.

Each test was run twice, once as an ordinary Python assertion and once through Foresaid. The two agreed in all 356 comparisons.

| Tests | Cases | Bugs found, of 8 | Wrong on the corrected code |
|---|---|---|---|
| Published tests | 62 | 8 | 2 |
| Published tests, at most five per program | 38 | 8 | 2 |
| AI-written tests, matched to the row above | 38 | 7 | 2 |
| AI-written tests, all | 40 | 8 | 2 |

The two published failures are timeouts at the 0.25 second limit. The AI tests were written by GPT-6.2 from the program names alone. Its two wrong answers confused a common substring with a common subsequence. The last row was added after the matched result was known. The programs are public, so the model may have met them in training. The published tests performed as well as any other set.

## Five survey forms

All five CDC malaria health facility templates passed the ODK validator. The instruction patterns used in the earlier trial matched nothing in them. A pattern for special codes, such as "Enter 98", matched six questions in one form and gave nine checks, all of which passed. Skip logic was removed to reach each question. These checks cover a small part of the forms. The method for each trial is in [quix/method.md](quix/method.md) and [cdc/method.md](cdc/method.md).
