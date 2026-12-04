# qa-review

## Activation
review,release,code. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Inspect diff against scope, requirements, correctness, security and maintainability; separate reviewer for R2.

## Evidence / exit criteria
Findings with severity, location and resolution; independence recorded.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Review diff against scope, correctness, security, tests and maintainability; prioritize concrete defects.
- Record file/line, impact, reproducer and resolution; independent reviewer required for R2.
