# engineering-performance

## Activation
performance,slow,latency. Use only when relevant; mandatory routing overrides optional selection.

## Procedure
Measure baseline, profile bottleneck, change one variable, compare representative workload.

## Evidence / exit criteria
Before/after latency, throughput and resource measurements.

## Failure handling
If prerequisites or tools are missing, report NOT_RUN or BLOCKED. Do not infer PASS. Record scope, baseline, limitations and next action. Do not install tools, change production or transmit sensitive data without authorization.

## RC3 operational checklist
- Measure baseline with representative workload; profile before optimizing; inspect query plans, allocation and network calls.
- Compare latency percentiles, throughput and resources under same workload; check correctness regression.
