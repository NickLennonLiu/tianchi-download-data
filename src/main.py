#!/usr/bin/env python

import asyncio
import os
import json
from src.config import client
from src.driver import solve
from src.syntax import ProblemData

async def main() -> None:
    input_problems = []
    with open('dataset/input.jsonl', 'r') as f:
        for line in f:
            problem_dict = json.loads(line.strip())
            input_problems.append(ProblemData(**problem_dict))

    submission_file = 'submission.jsonl'
    analysis_file = 'analysis.yaml'

    for file_path in [submission_file, analysis_file]:
        if os.path.exists(file_path):
            os.remove(file_path)

    tools = await client.get_tools()
    filtered_tools = [tool for tool in tools if tool.name != "doraai_insight"]

    for problem_data in input_problems:
        await solve(filtered_tools, problem_data, submission_file, analysis_file)

if __name__ == "__main__":
    asyncio.run(main())
