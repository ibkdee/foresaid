# Evidence

This folder holds the trials reported in the project narrative, with the commands to repeat each one. Download the published forms first:

```
python evidence/external_trial/fetch.py
```

## The project narrative, checked by Foresaid

`python evidence/claims/check.py`

Every result from these trials that the project narrative quotes is written as an expectation in [claims/expectations.yaml](claims/expectations.yaml). The check compares each one with the recorded results, and `--rerun` repeats the trials first (about 15 minutes). It runs on GitHub after every change, and the table is on the summary page of each run.

The check confirms that the narrative reports the trial results accurately. The expectations were prepared within the project. The scope of each trial is described in its section below.

## Four releases of the WHO Verbal Autopsy form

`python evidence/who_releases/trial.py`

The 2022 WHO Verbal Autopsy form asks whether a woman had sharp abdominal pain in the first three months of pregnancy, and whether she fainted with it. The form's own guidance links both to ectopic pregnancy. The script follows every route through the maternal questions, using the answers each release offers, for a woman aged 30 with no injury. The table shows how many routes reach each question.

| Release | Validator | Skip rules changed for these questions | Pregnant, not yet in labour: routes asked about pain | Pain reported: routes asked about fainting |
|---|---|---|---|---|
| April 2022 | accepts | first release | 0/2 | 180/180 |
| August 2023 | accepts | none | 0/2 | 180/180 |
| September 2026 | accepts | one | 0/2 | 0/180 |
| November 2026 | accepts | two | 8/8 | 62/62 |

Dr Vivek Gupta of the All India Institute of Medical Sciences found the September fault by comparing that release with the one before it, and reported it to the maintainers (github.com/SwissTPH/WHO-VA/issues/94). They corrected both rules in November. Comparing the earlier releases with one another does not show the gap in the pain question, because its rule had not changed. The written guidance does.

**Scope.** The check is retrospective: it was made after the correction was published. It covers the maternal questions only and does not assess clinical accuracy or the cause of the fault. A second script, `python evidence/who_releases/independent_logic.py`, evaluates the same rules without Foresaid or JavaRosa and gives the same counts. An [earlier version](who_releases/legacy/README.md) of the trial is kept for reference.

## Instructions against logic

`python evidence/instructions_trial/trial.py`

The script reads the on-screen instructions in three published forms and tries the numbers they state. It covers every question whose instruction uses one of three standard wordings.

| Form | Questions | Contradictions |
|---|---|---|
| WHO Verbal Autopsy 2022, version 2.0 | 44 | 2 |
| WHO Verbal Autopsy 2016, ODK copy | 57 | 4 |
| ODK sample socio-economic survey | 3 | 2 |

The two WHO versions share many questions. Skip logic is removed so that every question can be reached. Questions whose limits depend on another answer are left out. Which side of each contradiction is right is for the form's owners to decide.

## Random edits

`python evidence/random_edits/validator_trial.py` (about ten minutes on two cores)
`python evidence/random_edits/expectation_trial.py`

A seeded program makes one edit at a time: a comparison, a number, an answer, an and/or, or a reference to the wrong question.

- One edit in each of 511 logic cells of the 2016 WHO form. The standard validator accepted all 511.
- Every possible edit in the 11 cells that already had expectations. Of 44 that changed behaviour, Foresaid flagged 42. Both misses sit at an upper age limit that the expectations did not cover.

## AI-written tests

`python evidence/ai_pilot/score.py evidence/ai_pilot/outputs`

Two AI models, Claude Sonnet and Claude Haiku, wrote tests for four constructed survey forms carrying 32 planted faults, in 24 runs. Each fault was tried by both models. The outputs and the scoring script are included, so the scores can be repeated.

| Given to the model | Faults caught, of 64 | Tests that fail on the correct form |
|---|---|---|
| The faulty form alone | 36 | 43 of 326 |
| The faulty form and a clear brief | 64 | 0 of 325 |
| The brief alone | 64 | 0 of 332 |

Both models caught every fault once they had the brief. **Scope.** The pilot covers four forms, two models from one company and one run each. The forms and their complete briefs were prepared together within the project. The planned study uses projects and documentation written by others.

## Chosen edits

`python evidence/external_trial/replicate.py`

This trial confirms that the tool works on published forms. The edits and the test cases were chosen together, so it does not estimate how often unknown faults would be caught.

- 26 edits changed a form's meaning. The validator accepted all 26. Foresaid flagged 21, four sit in a form that uses a lookup function the engine does not support, and one falls at an age limit the form leaves unclear.
- 13 rewrites kept the meaning. None was flagged. Eleven ran and two were unsupported.

The expectations come from each form's own wording, error messages and published tests. For two questions in the ODK survey they followed the error message, and so missed the contradictions found in the instructions trial. They were prepared within the project.

## Programs and forms from other projects

See [external_transfer](external_transfer/README.md). Foresaid and ordinary Python assertions gave the same verdict in all 356 comparisons on eight QuixBugs programs, and the published tests alone found all eight bugs. Five CDC malaria survey forms compiled. Nine checks were possible in one of them and all nine passed; four forms had no supported checks. Two published QuixBugs test executions on corrected programs timed out.
