# Project Summary

## Title

RescueRoute: Human-Gated Crisis Logistics Decision Support

## One-Sentence Summary

RescueRoute demonstrates how a local multi-agent workflow can turn messy simulated disaster reports into route, supply, and safety recommendations while keeping every final decision behind a visible human approval gate.

## Problem

Disaster coordinators can receive incomplete information about road closures, shelter capacity, supply needs, vehicle payload limits, and changing hazards. In real emergencies, an autonomous system that hides uncertainty or claims to dispatch supplies would be unsafe. RescueRoute focuses on a safer educational pattern: gather structured context, recommend options, surface risks, and require a reviewer before any simulated approval.

## Solution

The prototype is a local Streamlit app that runs four specialized agents through an orchestrator:

- Signal ingest parses messy reports into structured incident records.
- Terrain routing ranks routes while avoiding impassable roads and flagging hazards.
- Manifest planning selects supplies within vehicle capacity.
- Safety review checks blocked-road, capacity, confidence, and human-review constraints.

The app uses a local MCP-style client/server layer to retrieve scenario context from local JSON and CSV files. This demonstrates tool-based agent grounding without depending on real emergency APIs, private keys, hidden runtimes, or external services.

## Why It Fits Agents for Good

RescueRoute is aimed at public-interest decision support, but it keeps the scope safe: it helps explain how agents can coordinate around logistics constraints without pretending to replace emergency professionals. The project highlights transparency, reviewability, and safe failure behavior instead of autonomous dispatch.

## Current Evidence

The generated evidence bundle reruns 4 local mock scenarios through the orchestrator:

- Blocked-road violations: 0
- Manifest overweight violations: 0
- Human review coverage: 100.0%
- Route safety pass rate: 100.0%
- Manifest validity rate: 100.0%

All scenarios remain simulation-only and end with `approval_status="PENDING_HUMAN_REVIEW"` until a user records a simulated approval or rejection.

