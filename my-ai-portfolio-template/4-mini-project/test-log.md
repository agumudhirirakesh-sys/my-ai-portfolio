# Test Log

The automated test suite contains 13 cases. Run `python -m unittest -v` and record the actual
PASS/FAIL result and date below before submission. Do not mark tests as passed until run.

| Test | Scenario | Expected result | Result |
|---|---|---|---|
| 1 | Valid workout CSV | Accept | Pending local run |
| 2 | Empty CSV/dataframe | Reject with clear message | Pending local run |
| 3 | Missing required column | Reject | Pending local run |
| 4 | Effort above 10 | Reject | Pending local run |
| 5 | Negative weight | Reject | Pending local run |
| 6 | Invalid date | Reject | Pending local run |
| 7 | Weekly repetition volume | Correct Pandas total | Pending local run |
| 8 | Consistency | Count unique workout days | Pending local run |
| 9 | Personal best | Maximum loaded weight per exercise | Pending local run |
| 10 | Plan within 10% limit | Accept | Pending local run |
| 11 | Plan above 10% limit | Reject | Pending local run |
| 12 | First week/no prior history | Reject positive plan against zero baseline | Pending local run |
| 13 | Invalid AI plan schema | Reject | Pending local run |

## Prompt improvement and re-test
Initial prompt: request a JSON plan within the 10% repetition-volume limit.
Improvement to test: explicitly define repetition volume as `sum(sets * reps)` and state that
Python independently validates the result. Record actual before/after outcomes after testing.
