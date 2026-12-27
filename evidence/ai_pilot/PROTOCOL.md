# AI pilot: rules fixed before any model ran

**Question.** Does seeing a faulty form make an AI model write tests that miss its faults?

**Material.** Four invented survey modules. The author wrote each form and a plain brief stating its intent. A seeded program then picks eight logic cells per form and gives each one random edit. An edit is kept only if it changes behaviour. That gives 32 faults.

**Three conditions, same limits.** At most 45 tests per form and at most 4 per rule.
- FORM: the model sees the faulty form.
- BOTH: the model sees the brief and the faulty form.
- BRIEF: the model sees the brief, and the question list without logic.

The model is told to test whether the form does what the survey intends. It is not told that faults were planted.

**Models.** Two Claude models of different size, one run each, a new agent with no shared context for every form and condition. 24 runs.

**Scoring.** Each fault is put alone into the correct form. It is caught if at least one test about that cell passes on the correct form and fails on the faulty one. Tests that fail on the correct form are counted as false alarms and earn nothing. Tests that cannot run are counted as unusable.

**Main comparison.** BOTH against BRIEF, faults caught out of 64 (32 faults, two models). FORM is reported beside them.

**Limits accepted in advance.** Invented forms, one author, one company's models, one run each, four forms. The result is descriptive. No significance test will be claimed. All results are reported whichever way they fall.
