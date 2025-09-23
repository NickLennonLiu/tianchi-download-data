#!/usr/bin/env python

import json
import yaml
from typing import List
from langchain_core.tools import BaseTool
from src.agent import create_agent, compute, logger
from src.syntax import ProblemData


async def solve(
    tools: List[BaseTool],
    problem_data: ProblemData,
    submission_file: str,
    analysis_file: str,
) -> None:
    async with create_agent(
        tools, problem_data.time_range, problem_data.candidate_root_causes
    ) as agent:
        try:
            logger.info(
                f"Problem ID: {problem_data.problem_id}")
            result = await compute(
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
                "evidence_chain": result.evidence_chain,
                "evidence_explanation": result.evidence_explanation,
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
