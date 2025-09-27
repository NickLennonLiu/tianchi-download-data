#!/usr/bin/env python

import json
import yaml
from typing import List
from langchain_core.tools import BaseTool
from src import react_agent
from src import agent
from src.react_agent import (
    create_react_diagnostic_agent,
    compute_react,
)
from src.agent import create_plan_execute_agent, compute_plan_execute
from src.syntax import ProblemData


def pydantic_to_dict(obj):
    """Convert Pydantic objects to clean dictionaries for YAML output."""
    if hasattr(obj, "model_dump"):
        return obj.model_dump()
    elif hasattr(obj, "dict"):
        return obj.dict()
    elif isinstance(obj, list):
        return [pydantic_to_dict(item) for item in obj]
    elif isinstance(obj, dict):
        return {k: pydantic_to_dict(v) for k, v in obj.items()}
    else:
        return obj


async def solve(
    tools: List[BaseTool],
    problem_data: ProblemData,
    submission_file: str,
    analysis_file: str,
) -> None:
    async with create_react_diagnostic_agent(
        tools, problem_data.time_range, problem_data.candidate_root_causes
    ) as agent:
        try:
            react_agent.logger.info(f"Problem ID: {problem_data.problem_id}")
            result = await compute_react(
                agent,
                problem_data.time_range,
                problem_data.candidate_root_causes,
                max_retries=3,
            )

            submission_data = {
                "problem_id": problem_data.problem_id,
                "root_causes": result.root_causes,
                "evidences": result.evidences,
            }

            analysis_data = {
                "problem_id": problem_data.problem_id,
                "root_causes": result.root_causes,
                "evidences": result.evidences,
                "evidence_chain": pydantic_to_dict(result.evidence_chain),
            }

            with open(submission_file, "a") as f_sub:
                f_sub.write(json.dumps(submission_data) + "\n")

            with open(analysis_file, "a") as f_ana:
                yaml.dump(
                    analysis_data, f_ana, default_flow_style=False, allow_unicode=True
                )
                f_ana.write("\n---\n")

        except Exception as e:
            error_data = {
                "problem_id": problem_data.problem_id,
                "root_causes": [str(e)],
            }

            with open(submission_file, "a") as f_sub:
                f_sub.write(json.dumps(error_data) + "\n")
            with open(analysis_file, "a") as f_ana:
                yaml.dump(
                    error_data, f_ana, default_flow_style=False, allow_unicode=True
                )
                f_ana.write("\n---\n")


async def solve_plan_execute(
    tools: List[BaseTool],
    problem_data: ProblemData,
    submission_file: str,
    analysis_file: str,
) -> None:
    """Solve using plan-and-execute diagnostic workflow."""
    async with create_plan_execute_agent(
        tools, problem_data.time_range, problem_data.candidate_root_causes
    ) as workflow:
        try:
            agent.logger.info(f"Plan-Execute Problem ID: {problem_data.problem_id}")

            # Execute the plan-and-execute workflow
            result = await compute_plan_execute(
                workflow,
                problem_data.time_range,
                problem_data.candidate_root_causes,
                input_description=f"Investigate system failure during {problem_data.time_range}. "
                f"Analyze candidate root causes: {problem_data.candidate_root_causes}",
                problem_id=problem_data.problem_id,
            )

            # Now we get a structured analysis object just like the regular compute function
            submission_data = {
                "problem_id": problem_data.problem_id,
                "root_causes": result.root_causes,
                "evidences": result.evidences,
            }

            analysis_data = {
                "problem_id": problem_data.problem_id,
                # "mode": "plan-execute",
                "root_causes": result.root_causes,
                "evidence_chain": pydantic_to_dict(result.evidence_chain),
                "time_range": problem_data.time_range,
            }

            with open(submission_file, "a") as f_sub:
                f_sub.write(json.dumps(submission_data) + "\n")

            with open(analysis_file, "a") as f_ana:
                yaml.dump(
                    analysis_data, f_ana, default_flow_style=False, allow_unicode=True
                )
                f_ana.write("\n---\n")

        except Exception as e:
            agent.logger.error(f"Plan-execute workflow failed: {str(e)}")
            error_data = {
                "problem_id": problem_data.problem_id,
                "root_causes": [f"Plan-execute error: {str(e)}"],
                # "mode": "plan-execute",
            }

            with open(submission_file, "a") as f_sub:
                f_sub.write(json.dumps(error_data) + "\n")
            with open(analysis_file, "a") as f_ana:
                yaml.dump(
                    error_data, f_ana, default_flow_style=False, allow_unicode=True
                )
                f_ana.write("\n---\n")
