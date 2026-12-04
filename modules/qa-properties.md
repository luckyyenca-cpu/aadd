# qa-properties

## Activation
state machine,workflow,invariant,parser,protocol,payment,money,permission. Use for logic that must stay correct. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
For each logic block write the six properties in plain sentences: state, transitions, preconditions, postconditions, invariants, liveness. Turn invariants and pre/postconditions into tests or property-based tests on the real functions; explore all reachable states of a small model when feasible.

## Evidence / exit criteria
Each property has a test that was seen failing on a seeded defect (in a throwaway copy), then passing; the level is stated as exhaustive, bounded or sampled.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## Operational checklist
- Money is integer minor units; state the rounding rule and check that no unit is lost or created.
- Check doing an operation twice, out of order, concurrently and after a crash.
- A property that only passed at the smallest bound is 'bounded', not proven; say what is not covered.
