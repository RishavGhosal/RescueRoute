# Evidence Snapshot

Generated on July 3, 2026 from local mock data using `python -m src.final_submission`.

## Bundle Metadata

| Field | Value |
| --- | --- |
| Artifact name | `rescueroute_capstone_evidence_bundle` |
| Scenario count | 4 |
| Confidence threshold | 0.7 |
| Closures enabled | true |
| Hazards enabled | true |
| Educational simulation only | true |
| Real-world action taken | false |

## Aggregate Metrics

| Metric | Value |
| --- | ---: |
| Blocked-road violations | 0 |
| Manifest overweight violations | 0 |
| Human review percentage | 100.0% |
| Route safety pass rate | 100.0% |
| Manifest validity rate | 100.0% |

## Scenario Outcomes

| Scenario | Safety status | Route found | Contains impassable road | Manifest valid | MCP tool calls |
| --- | --- | --- | --- | --- | ---: |
| Flood Scenario | REVIEW_REQUIRED | true | false | true | 8 |
| Wildfire Scenario | REVIEW_REQUIRED | true | false | true | 8 |
| Earthquake Scenario | REVIEW_REQUIRED | true | false | true | 8 |
| Severe Weather Medical Surge | REVIEW_REQUIRED | true | false | true | 8 |

## Interpretation

The evidence bundle shows that RescueRoute can run every included mock scenario through the local orchestrated agent workflow while preserving the core safety rules: avoid impassable routes, keep manifests within capacity, and require human review in every case.

These metrics are evidence of simulation behavior only. They are not field validation, emergency-response validation, or production certification.
