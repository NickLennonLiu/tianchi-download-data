#!/usr/bin/env python

import json
import re
from pydantic import BaseModel, Field, AfterValidator
from typing import List, Dict, Any, Tuple, Annotated


class ProblemData(BaseModel):
    problem_id: str = Field(description="Unique identifier for the problem")
    time_range: str = Field(description="Time range when the problem occurred")
    candidate_root_causes: List[str] = Field(
        description="List of potential root causes to investigate")


def create_analysis_class(candidate_root_causes: List[str]) -> type[BaseModel]:

    def validate_root_causes(v: List[str]) -> List[str]:
        if not v or len(v) == 0:
            raise ValueError("root_causes must not be empty")

        invalid_causes = [
            cause for cause in v if cause not in candidate_root_causes]
        if invalid_causes:
            raise ValueError(
                f"root_causes contains invalid entries not in candidate_root_causes: {invalid_causes}. "
                f"Valid candidates are: {candidate_root_causes}"
            )

        return v

    class Analysis(BaseModel):
        root_causes: Annotated[List[str], AfterValidator(validate_root_causes)] = Field(
            description=f"The root causes of the issue. Must be a non-empty subset of the candidate root causes: {candidate_root_causes}."
        )
        evidences: List[str] = Field(
            default_factory=list,
            description="""Natural language descriptions of evidence collected during analysis. Each evidence should be:
            - A clear, factual statement about observed anomalies, metrics, or system behavior
            - Include specific values, timestamps, and percentage changes when available
            - Focus on concrete observations rather than interpretations
            - Provide factual data that supports or refutes the candidate root causes
            """
        )
        evidence_chain: List[Dict[str, Any]] = Field(
            default_factory=list,
            description="""The evidence chain from the analysis. Each step should include:
            - step_name: Analysis step name
            - tool_calls: [{"tool_name": "tool", "key_findings": "findings"}]
            - observations: {
                "metrics_found": "baseline_avg vs incident_avg, percentage_change, significance",
                "relative_analysis": "MANDATORY: Calculate percentage changes for all metrics"
              }
            - hypotheses: {"supported": "evidence", "refuted": "evidence"}"""
        )
        evidence_explanation: Dict[str, Any] = Field(
            default_factory=dict,
            description="""The evidence explanation from the analysis with detailed evaluation:
            - causal_analysis: {"symptom_vs_root_cause": "Distinguish symptoms from root causes based on evidence"}
            - hypothesis_evaluation: {
                "candidates_considered": "All candidates investigated",
                "evidence_for": "Supporting evidence with specific metric values and percentage changes", 
                "evidence_against": "Ruling out evidence - resource candidates need actual metrics",
                "resource_investigation_status": "Confirm ALL .cpu/.memory/.networkLatency investigated with metrics",
                "baseline_comparison": "MANDATORY: baseline_avg, incident_avg, percentage_change, significance_level"
              }"""
        )

    return Analysis
