# Safety And Limitations

## Non-Negotiable Safety Framing

RescueRoute is a simulated decision-support prototype for educational use only. It is not a real emergency response platform, dispatch tool, routing engine, logistics system, public-safety integration, or production-ready application.

## Safety Constraints Implemented

- Human review is always required.
- Recommendations start with `approval_status="PENDING_HUMAN_REVIEW"`.
- The app uses simulation fields such as `approval_status` and `simulated_decision`.
- The evidence bundle records `real_world_action_taken=false`.
- The notebook replay export validates that real-world action remains false.
- Known impassable roads are excluded from verified route recommendations.
- Hazardous and uncertain road conditions remain visible through risk flags.
- Vehicle manifests are validated against payload capacity.
- Low-confidence and uncertain reports trigger review.
- The UI keeps disclaimers, MCP tool-call evidence, safety review reasons, and reviewer notes visible.

## Explicit Non-Goals

- No real emergency dispatch.
- No claim that supplies have been sent.
- No live map, traffic, 911, emergency-management, fleet, or public-safety API integration.
- No external private keys or hidden cloud services.
- No autonomous approval.
- No production-readiness claim.

## Current Limitations

- Scenario data is local mock data.
- Route planning uses a simplified local graph and heuristic scoring.
- Report parsing is lightweight and designed for transparent educational behavior.
- Safety checks validate known constraints, not real-world conditions.
- Metrics show behavior on the included mock scenarios only.
- A trained emergency professional would still need to verify every recommendation before taking real-world action outside this prototype.

## Submission-Safe Wording

Use:

> RescueRoute demonstrates a human-gated, simulation-only multi-agent workflow for crisis logistics planning.

Avoid:

> RescueRoute dispatches supplies, routes responders, or is ready for real emergency operations.

