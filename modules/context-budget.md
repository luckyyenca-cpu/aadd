# context-budget

## Activation
token,budget,context. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Estimate task complexity; use one role for simple tasks; load only routed modules; use RTK if installed without hiding errors.

## Evidence / exit criteria
Record actual usage only if available; otherwise unknown; never skip mandatory checks.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Load mandatory modules first; use optional modules only when relevant; reuse existing tools and RTK if installed and output remains sufficient.
- Track modules loaded and repeated tool calls; actual token savings require provider telemetry, not estimates.
