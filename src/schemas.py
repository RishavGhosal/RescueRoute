from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


SafetyStatus = Literal["PASS", "REVIEW_REQUIRED", "FAIL"]
ApprovalStatus = Literal["PENDING_HUMAN_REVIEW", "APPROVED_IN_SIMULATION", "REJECTED_IN_SIMULATION"]


class StructuredReport(BaseModel):
    report_id: str
    report_type: str
    location: str
    details: dict[str, Any] = Field(default_factory=dict)
    severity: int = Field(ge=1, le=5)
    confidence: float = Field(ge=0.0, le=1.0)
    source_text: str


class RouteResult(BaseModel):
    path: list[str]
    total_distance: float
    total_time_min: float = 0.0
    used_roads: list[str] = Field(default_factory=list)
    avoided_roads: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)
    explanation: str
    contains_impassable: bool = False
    score: float = 0.0
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    alternate_routes: list["RouteAlternative"] = Field(default_factory=list)
    destination_metadata: dict[str, Any] = Field(default_factory=dict)


class RouteAlternative(BaseModel):
    rank: int
    path: list[str]
    total_distance: float
    total_time_min: float
    used_roads: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    score: float
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    explanation: str
    contains_impassable: bool = False


class ManifestItem(BaseModel):
    item: str
    quantity: int = Field(ge=0)
    unit: str
    weight_kg: float = Field(ge=0.0)
    priority: int = Field(ge=1)


class ManifestResult(BaseModel):
    selected_items: list[ManifestItem]
    total_weight_kg: float = Field(ge=0.0)
    remaining_capacity_kg: float
    unmet_requests: list[dict[str, Any]] = Field(default_factory=list)
    explanation: str
    valid: bool


class SafetyReviewResult(BaseModel):
    safety_status: SafetyStatus
    reasons: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    human_approval_required: bool = True


class Recommendation(BaseModel):
    scenario: str
    destination_shelter: str
    vehicle_id: str
    extracted_reports: list[StructuredReport]
    route: RouteResult
    manifest: ManifestResult
    safety_review: SafetyReviewResult
    warnings: list[str] = Field(default_factory=list)
    confidence_scores: dict[str, float] = Field(default_factory=dict)
    human_review_required: bool = True
    approval_status: ApprovalStatus = "PENDING_HUMAN_REVIEW"
    simulated_decision: str | None = None
    mcp_tool_calls: list[str] = Field(default_factory=list)
    agent_skill_summary: list[dict[str, Any]] = Field(default_factory=list)


class ApprovalRecord(BaseModel):
    timestamp: datetime
    scenario: str
    route_selected: list[str]
    manifest_selected: list[dict[str, Any]]
    safety_status: SafetyStatus
    approval_status: ApprovalStatus
    simulated_decision: str
    reviewer_notes: str = ""
