# Evidence

Six pieces of work, each repeatable. Download the published forms first:

```
python evidence/external_trial/fetch.py
```

## A real case: four releases of the WHO form

`python evidence/who_releases/trial.py`

The 2022 WHO Verbal Autopsy form asks whether a woman had sharp abdominal pain in the first three months of pregnancy, and whether she fainted with it. The form's own guidance links both to ectopic pregnancy. The script enumerates reachable valid-choice routes through the selected maternal questions for a fixed 30-year-old female profile without injury. It counts visibility of the final question once, rather than multiplying by its answers.

| Release | Validator | Skip rules changed for these questions | Pregnant without labour: pain visible / routes | Pain reported: fainting visible / routes |
|---|---|---|---|---|
| April 2022 | accepts | first release | 0/2 | 180/180 |
| August 2023 | accepts | none | 0/2 | 180/180 |
| September 2026 | accepts | one | 0/2 | 0/180 |
| November 2026 | accepts | two | 8/8 | 62/62 |

Dr Vivek Gupta of the All India Institute of Medical Sciences found the September fault by comparing that release with the one before it, and reported it to the maintainers (github.com/SwissTPH/WHO-VA/issues/94). They corrected both rules in November. A change-only comparison of the earlier releases would not flag the unchanged pain rule. The written guidance provides a basis for testing it.

This check was made after the correction, by someone who knew about the September fault. It shows what written expectations can catch. It does not show that they would have been written in time, establish clinical correctness, or identify AI as the cause. Run the separate restricted Boolean evaluator with `python evidence/who_releases/independent_logic.py` after the main trial. The earlier enumeration and results are preserved in [legacy](who_releases/legacy/README.md); correcting invalid answer branches changes the counts but not the binary conclusions.

## 1. Instructions against logic

`python evidence/instructions_trial/trial.py`

The script reads the on-screen instructions in three published forms and tries the numbers they state. It covers every question whose instruction uses one of three standard wordings.

| Form | Questions | Contradictions |
|---|---|---|
| WHO Verbal Autopsy 2022, version 2.0 | 44 | 2 |
| WHO Verbal Autopsy 2016, ODK copy | 57 | 4 |
| ODK sample socio-economic survey | 3 | 2 |

The two WHO versions share many questions. Skip logic is removed so that every question can be reached. Questions whose limits depend on another answer are left out. Which side of each contradiction is right is for the form's owners to decide.

## 2. Random edits

`python evidence/random_edits/validator_trial.py` (about ten minutes on two cores)
`python evidence/random_edits/expectation_trial.py`

A seeded program makes one edit at a time: a comparison, a number, an answer, an and/or, or a reference to the wrong question.

- One edit in each of 511 logic cells of the 2016 WHO form. The standard validator accepted all 511.
- Every possible edit in the 11 cells that already had expectations. Of 44 that changed behaviour, Foresaid flagged 42. Both misses sit at an upper age limit that the expectations did not cover.

## 3. AI-written tests

`python evidence/ai_pilot/score.py evidence/ai_pilot/outputs`

24 archived test-generation outputs attributed to Claude Sonnet and Haiku cover four constructed survey forms carrying 32 planted faults. Each fault was tried by both attributed models. Scoring is repeatable; exact model/session attribution and timing of the protocol are not independently authenticated.

| Given to the model | Faults caught, of 64 | Tests that fail on the correct form |
|---|---|---|
| The faulty form alone | 36 | 43 of 326 |
| The faulty form and a clear brief | 64 | 0 of 325 |
| The brief alone | 64 | 0 of 332 |

In this pilot, both brief-supplied conditions caught the same faults. The forms and their briefs were written together and the briefs were complete, so this is a best case. Four forms, one company's models and one run each support a description, and no wider claim.

## 4. Chosen edits

`python evidence/external_trial/replicate.py`

The first trial. The edits and the test cases were chosen together, so it checks that the tool works and says nothing about how often it would catch unknown faults.

- 26 edits changed a form's meaning. The validator accepted all 26. Foresaid flagged 21, four sit in a form that uses a lookup function the engine does not support, and one falls at an age limit the form leaves unclear.
- 13 rewrites kept the meaning. None was flagged. Eleven ran and two were unsupported.

The expectations come from each form's own wording, error messages and published tests. For two questions in the ODK survey they followed the error message, and so missed the contradictions found in trial 1. They have not been independently approved.

## 5. Other people's material

See [external_transfer](external_transfer/README.md). Foresaid and ordinary Python assertions gave the same verdict in all 356 comparisons on eight QuixBugs programs, and the published tests alone found all eight bugs. Five CDC malaria survey forms compiled. Nine checks were possible in one of them and all nine passed; four forms had no supported checks. Two published QuixBugs test executions on corrected programs timed out.
