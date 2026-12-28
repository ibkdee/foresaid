# Foresaid

Written, approved expectations for testing AI-assisted research software.

When the same AI assistant writes the code and its tests, the tests can learn the code's mistakes and then pass. Foresaid tests against written intent. A person writes down what the software should do, a named reviewer signs it, and only then is the software run against it. A trusted runner can sign a receipt identifying the target and declared inputs; changes to those inputs make it stale.

It works today on survey forms (XLSForm, run on JavaRosa, the engine inside ODK Collect) and on Python functions.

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

Now run tests written by reading the faulty form. All four pass.

```
foresaid run examples/trade_survey/tests_read_off_the_form.yaml examples/trade_survey/faulty.xlsx
```

The same command works on a Python function with a unit error:

```
foresaid run examples/yield_conversion/expectations.yaml examples/yield_conversion/yields.py::tonnes_per_hectare
```

## Approve, run, check

```
foresaid key reviewer.pem        # prints the public key; keep the .pem private
foresaid key runner.pem          # a separate key for whoever runs the tests
foresaid approve expectations.yaml --key reviewer.pem --reviewer "A. Reviewer" --seen-code no --out approval.json
foresaid run expectations.yaml form.xlsx --approval approval.json --reviewers reviewers.yaml \
    --receipt-key runner.pem --runner ci --out receipt.json
foresaid check receipt.json expectations.yaml form.xlsx --reviewers reviewers.yaml --runners runners.yaml
```

`reviewers.yaml` lists the people whose approval the project trusts. `runners.yaml` lists the machines or people trusted to run the tests, in the same format:

```yaml
A. Reviewer:
  public_key: 3f1c...
```

If the target reads other files, name each one with `--dependency path/to/file` when running and when checking.

| Verdict | Meaning |
|---|---|
| PASSED | Every case matched, and a trusted reviewer approved the expectations and declared that they had not seen the code |
| FAILED | At least one case did not match |
| UNRESOLVED | No valid approval, or the engine could not run a case |

A case the engine cannot run is never counted as a pass. A pass speaks only for the cases listed. `check` answers a separate question, whether the receipt is genuine and still describes these files. It reports CURRENT, STALE or UNVERIFIED.

## Results so far

| Trial | Result |
|---|---|
| Four releases of the 2022 WHO Verbal Autopsy form, checked against its own written guidance | For a woman aged 30 with no injury, recorded as pregnant and not yet in labour, the first three releases never asked about abdominal pain. The November 2026 release always did. The validator accepted all four |
| On-screen instructions for 104 questions in three published survey forms | Eight questions refuse an answer that their own instruction allows, two of them in version 2.0 of the 2022 WHO form |
| One random edit in each of 511 logic cells of the 2016 WHO form | The standard validator accepted all 511 |
| 44 random edits to cells that already had expectations | Foresaid flagged 42 |
| AI-written tests for four forms with 32 planted faults, tried by two models | 36 of 64 caught from the form alone, 64 of 64 once a clear brief was supplied |
| The same tests run through Foresaid and through ordinary assertions, on eight public QuixBugs programs | The two agreed in all 356 comparisons |

Methods, limits and the commands to repeat each trial are in [evidence](evidence/README.md). The figures quoted in the project narrative are checked against these trials by [Foresaid itself](evidence/claims/expectations.yaml).

## Limits

- Version 0.1.1 checks question visibility, answer constraints and function results. It does not simulate a whole interview or a phone screen. Repeated sections with more than one entry are unsupported.
- Python targets run on your machine with your permissions, so run only code you trust.
- A signature shows who approved or ran something. It cannot show that a reviewer's judgement is right, or prove that they had not seen the code.
- Keys and dependencies are managed by hand.

## Licence

Software: Apache-2.0. Example forms and expectations: CC0. Published forms keep their own licences and are downloaded, not copied here. `evidence/external_trial/PMA_LICENSE.txt` covers PMA's test assertions.
