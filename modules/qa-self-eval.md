# qa-self-eval

## Activation
judge,self-review,evaluate,review,ship. Mandatory for R1 and R2. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
A different model from the coder judges every story in rounds (see core/EVAL.md and core/MODELS.md). Commit or pin the diff, take the round's seat, write suspicions before running anything, attach proof from this look to each, write findings before fixes, triage each finding with checkable reasons.

## Evidence / exit criteria
judge-<round>.md and triage.md that pass `eval.py judge` and `eval.py triage`; the judge model differs from the builder or the file says self-review.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## Operational checklist
- Never let the coder's report, commit messages or decision notes stand as proof; re-run the product or the test.
- A clean round is suspect: add a Recheck from another seat with harder inputs. Ready to ship: yes needs the strongest 'would not ship because' attempt written down.
- Reject a finding only with your own evidence; when more than half are rejected, read them again.
