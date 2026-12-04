# qa-debug

## Activation
bug,fix,error,debug. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Reproduce with minimal case; inspect evidence; rank hypotheses; after two failed fixes reassess root cause; stop after three unsuccessful cycles.

## Evidence / exit criteria
Reproduction, root cause, regression test and remaining uncertainty.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Reproduce on fixed baseline; isolate variables; collect logs and form falsifiable hypotheses; after two failed fixes reassess root cause.
- Add failing regression test before fix when feasible; after three failed rounds block and report evidence.
