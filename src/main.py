#!/usr/bin/env python

import asyncio
import argparse
import os
import json
from src.config import client
from src.driver import solve, solve_plan_execute
from src.syntax import ProblemData

async def main() -> None:
    parser = argparse.ArgumentParser(description='Run failure diagnosis agent')
    parser.add_argument('--mode', choices=['plan-execute', 'react'], default='plan-execute',
                       help='Choose agent mode: plan-execute (default) or react')
    parser.add_argument('--input', default='dataset/input.jsonl',
                       help='Input file path (default: dataset/input.jsonl)')
    
    args = parser.parse_args()
    
    input_problems = []
    with open(args.input, 'r') as f:
        for line in f:
            problem_dict = json.loads(line.strip())
            input_problems.append(ProblemData(**problem_dict))

    # Set output files based on mode
    if args.mode == 'plan-execute':
        submission_file = 'submission_plan_execute.jsonl'
        analysis_file = 'analysis_plan_execute.yaml'
    else:
        submission_file = 'submission.jsonl'
        analysis_file = 'analysis.yaml'

    for file_path in [submission_file, analysis_file]:
        if os.path.exists(file_path):
            os.remove(file_path)

    tools = await client.get_tools()
    filtered_tools = [tool for tool in tools if tool.name != "doraai_insight"]

    print(f"Running in {args.mode} mode...")
    print(f"Processing {len(input_problems)} problems...")

    for i, problem_data in enumerate(input_problems, 1):
        print(f"Processing problem {i}/{len(input_problems)}: {problem_data.time_range}")
        
        if args.mode == 'plan-execute':
            await solve_plan_execute(filtered_tools, problem_data, submission_file, analysis_file)
        else:
            await solve(filtered_tools, problem_data, submission_file, analysis_file)

if __name__ == "__main__":
    asyncio.run(main())
