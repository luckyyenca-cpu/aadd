# context-models

## Activation
model,models,budget,setup,plan. Use when choosing which model runs which task. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Pick the model per delegated task with `models.py pick` from role, risk, story points and fix attempt; pass it to the Agent tool's model parameter. The judge never uses the coder's model.

## Evidence / exit criteria
SPRINT.md notes the model per role per story; retro reviews which roles needed escalation.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## Operational checklist
- Do not change the main session's model or effort.
- Escalate the coder one tier after two failed fix rounds; do not loop on the same model.
- Token costs of the plans are not measured; record actual usage only if the client reports it.
