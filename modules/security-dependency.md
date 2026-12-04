# security-dependency

## Activation
dependency,package,lockfile,supply chain. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Inventory direct/transitive dependencies; check lockfiles, advisories, licenses and provenance; avoid automatic upgrades.

## Evidence / exit criteria
Versioned audit output and compatibility tests; document accepted residual risk.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Inventory direct/transitive dependencies and lockfiles; check advisories, provenance, install scripts and license; prefer minimal compatible upgrades.
- Record advisory ID, affected version, reachability and fixed version; rerun audit and regression after upgrade.
