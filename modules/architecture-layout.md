# architecture-layout

## Activation
architecture,structure,repo,frontend,backend,infra. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Inventory existing layout; choose modular monolith by default where suitable; separate frontend/backend/database/infra only when useful; never move existing files without approval.

## Evidence / exit criteria
Directory responsibility map and migration plan if needed.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Inventory existing entrypoints, build and deployment boundaries; choose modular monolith by default when appropriate; separate frontend/backend/database/infra only where justified.
- Record tree, ownership, build commands and migration plan; verify no broken imports or deployment paths.
