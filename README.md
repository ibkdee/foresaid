# Foresaid

Written, approved expectations for testing AI-assisted research software.

When one AI assistant writes both the code and the tests, the tests can learn the code's mistakes and then pass. Foresaid tests against written intent instead. A person writes down what the software should do, a named reviewer signs it, and only then is the software run against it. The result is a receipt identifying the tested target, function selector, stated input files and runtime versions. A trusted runner can sign it; the verifier checks the signature and current approval.

It works today on survey forms (XLSForm, run on JavaRosa, the engine inside ODK Collect) and on Python functions. No AI service is needed to run it.

## Try it

Needs Python 3.10 or later and Java 17 or later.

```
pip install -e ".[test]"
foresaid run examples/trade_survey/expectations.yaml examples/trade_survey/faulty.xlsx
```

`faulty.xlsx` asks exporters for the value of their imports. The standard ODK validator accepts it. Foresaid reports:

```
FAILED  faulty.xlsx  (expectations: no approval)
  FAIL R1.1  given {'imports': 'yes', 'exports': 'no'}  import_value: expected visible, observed hidden
  FAIL R1.2  given {'imports': 'no', 'exports': 'yes'}  import_value: expected hidden, observed visible
  ok   R1.3  ...
  ok   R1.4  ...
```

Now run the tests a writer would produce after reading the faulty form. All four pass.

```
foresaid run examples/trade_survey/tests_read_off_the_form.yaml examples/trade_survey/faulty.xlsx
```

The same command works on a Python function with a unit error:

```
foresaid run examples/yield_conversion/expectations.yaml examples/yield_conversion/yields.py::tonnes_per_hectare
```

## Approve, run, check

```
foresaid key reviewer.pem                       # prints the public key; keep the .pem private
foresaid approve expectations.yaml --key reviewer.pem --reviewer "A. Reviewer" --seen-code no --out approval.json
foresaid key runner.pem                         # separate execution key; keep private
foresaid run expectations.yaml form.xlsx --approval approval.json --reviewers reviewers.yaml --receipt-key runner.pem --runner ci --out receipt.json
foresaid check receipt.json expectations.yaml form.xlsx --reviewers reviewers.yaml --runners runners.yaml
```

`reviewers.yaml` lists whom the project trusts:

```yaml
A. Reviewer:
  public_key: 3f1c...
```

Create `runners.yaml` separately with the trusted runner's public key under `ci` (same format as reviewers). Supply the same `--dependency path/to/file` arguments at run and check for all additional inputs within the target directory. Unsigned or legacy receipts cannot produce CURRENT. CURRENT describes authenticated receipt freshness, not a passing verdict; inspect the signed verdict separately.

The runner signature authenticates what a trusted runner attests, not the honesty of that runner or the truth of scientific intent. Dependencies are explicitly declared, not automatically discovered; runtime version and validator-jar checks do not capture every environment detail. Python targets execute locally with the process's permissions, so only run trusted code in an isolated environment. A signed declaration cannot prove reviewer blindness.

| Verdict | Meaning |
|---|---|
| PASSED | Every case matched, and a trusted reviewer who had not seen the code approved the expectations |
| FAILED | At least one case did not match |
| UNRESOLVED | No valid approval, or the engine could not run a case |

A case the engine cannot run, or a constraint test that asks about a hidden question, is never counted as a pass. A pass speaks only for the cases listed.

## Evidence so far

Run `python evidence/external_trial/fetch.py` first to download the forms.

**Real contradictions.** `evidence/instructions_trial` reads the on-screen instructions in three published forms and tries the numbers they state. Of 104 questions reached, 8 refuse an answer their own instruction allows. Two are in the 2022 WHO Verbal Autopsy form, version 2.0. The two WHO versions share many questions. Skip logic is removed for this trial, and questions whose limits depend on another answer are left out.

**Random edits.** `evidence/random_edits` lets a seeded program edit the logic.

- One random edit in each of 511 logic cells of the 2016 WHO form, one at a time. The validator accepted all 511.
- Every one-step edit to the 11 cells that already had expectations. Of 44 that changed behaviour, Foresaid flagged 42. Both misses sit at an age limit the expectations left open.

**AI pilot.** `evidence/ai_pilot` holds rules fixed before any run, 24 runs by two Claude models (Sonnet and Haiku) on four invented forms, and every test they wrote. Each of 32 planted faults was tried by both models.

| Given to the AI | Faults caught, of 64 | Tests that fail on the correct form |
|---|---|---|
| The faulty form alone | 36 | 43 of 326 |
| The faulty form and a clear brief | 64 | 0 of 325 |
| The brief alone | 64 | 0 of 332 |

The expected harm from seeing the faulty form did not appear once a clear brief existed. The briefs were short, complete and written by the author of the forms, so this is a best case. It is descriptive: four forms, one company's models, one run each.

**Chosen edits.** The first trial, where the author picked both the edits and the cases, so it shows only that the tool runs correctly.

- 26 changes altered a form's meaning. The standard validator accepted all 26.
- Foresaid flagged 21. Four more sit in a form that uses a lookup function the engine does not support. One falls on an endpoint the form's own wording leaves unclear.
- 13 rewrites kept the meaning. None was flagged; 11 ran and two were unsupported.

These expectations come from each form's own wording, messages and published test assertions. For two questions in the ODK socio-economic survey they followed the error message and so missed a contradiction with the instruction above it. No independent reviewer has approved them. The forms stay with their owners and are downloaded, never redistributed here.

`evidence/study_design` holds the sample size calculation for the planned comparison.

## Limits

Version 0.1.1 checks question visibility, answer constraints and function results. It does not simulate a whole interview or test a phone screen. Repeated sections with more than one entry are unsupported. Keys are managed by hand. Whether a reviewer had seen the code is their own signed declaration; the tool records it and cannot prove it.

## Licence

Software: Apache-2.0. Example forms and expectations: CC0. `evidence/external_trial/PMA_LICENSE.txt` covers PMA's test assertions.


**External transfer.** See [reproducible comparisons on eight QuixBugs programs and five CDC forms](evidence/external_transfer/README.md). Existing test suites provide a strong baseline; the pilot does not establish Foresaid's superiority or independent human validation.
