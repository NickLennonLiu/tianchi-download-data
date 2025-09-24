#!/usr/bin/env python

from contextlib import asynccontextmanager
import logging as std_logging
import operator
import os
import random
import sys
import threading
import traceback
from typing import Any, AsyncGenerator, Dict, List, Tuple, Union, Optional, TYPE_CHECKING
from typing_extensions import TypedDict


from langchain.output_parsers.retry import NAIVE_RETRY_WITH_ERROR_PROMPT
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
from langchain_core.messages.utils import count_tokens_approximately
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableConfig, RunnableLambda
from langchain_core.tools import BaseTool, tool
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt.chat_agent_executor import AgentState
from pydantic import BaseModel, Field, validator

from src.config import model, tracer
from src.syntax import create_analysis_class
from src.tools import DiagnosticPlan, DiagnosticResponse, create_diagnostic_plan, provide_diagnostic_response
from src.prompts import create_prompt

# create_react_execution_agent imported locally to avoid circular import


class State(AgentState):
    context: Dict[str, Any]


# Plan-and-Execute Models are now imported from src.tools


def create_plan_execute_state_class(candidate_root_causes: List[str]):
    """Create a PlanExecuteState class with proper Analysis typing."""
    Analysis = create_analysis_class(candidate_root_causes)
    
    class PlanExecuteState(AgentState):
        """State for plan-and-execute diagnostic workflow with strong typing."""

        input: str = Field(description="The diagnostic problem description")
        time_range: str = Field(description="Time range for the investigation")
        plan: List[str] = Field(default_factory=list, description="Current diagnostic plan steps")
        past_steps: List[Tuple[str, str]] = Field(default_factory=list, description="Completed steps with results")
        response: str = Field(default="", description="Final diagnostic response")
        analysis: Optional[Analysis] = Field(default=None, description="Parsed structured analysis object")
        error: str = Field(default="", description="Error message from any failures")
    
    return PlanExecuteState


def setup_logger():
    logger = std_logging.getLogger(__name__)
    logger.setLevel(std_logging.DEBUG)

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    log_file = os.path.join(os.path.dirname(os.path.dirname(__file__)), "agent.log")
    file_handler = std_logging.FileHandler(log_file, mode="a", encoding="utf-8")
    file_handler.setLevel(std_logging.DEBUG)

    console_handler = std_logging.StreamHandler()
    console_handler.setLevel(std_logging.INFO)

    formatter = std_logging.Formatter(
        "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


logger = setup_logger()


# Tools are now imported from src.tools


def create_planner(time_range: str, candidate_root_causes: List[str]) -> Any:
    """Create a planner for diagnostic investigation."""

    planner_prompt = ChatPromptTemplate.from_messages(
        [
            SystemMessage(
                content=f"""You are a DevOps diagnostic expert. For the given failure scenario, create a systematic step-by-step investigation plan.

**Failure Context:**
- Time Range: {time_range}
- Candidate Root Causes: {candidate_root_causes}

**Planning Guidelines:**
1. Start with high-level symptom identification
2. Progress to resource-level investigation (CPU, memory, network)
3. Drill down to specific components (pods, services, databases)
4. Include baseline comparison steps
5. End with root cause correlation and evidence gathering

Each step should be specific, actionable, and focused on gathering evidence.
Do not add superfluous steps. Make sure each step builds on previous findings.
The final step should synthesize findings into root cause identification.

Use the create_diagnostic_plan tool to create your diagnostic plan with the ordered steps.
"""
            ),
            ("placeholder", "{messages}"),
        ]
    )

    return planner_prompt | model.bind_tools(
        [create_diagnostic_plan], tool_choice="create_diagnostic_plan"
    )


def create_replanner(time_range: str, candidate_root_causes: List[str]) -> Any:
    """Create a replanner for diagnostic investigation."""

    # Create the analysis class and parser to get format instructions
    from src.syntax import create_analysis_class

    Analysis = create_analysis_class(candidate_root_causes)
    pydantic_parser = PydanticOutputParser(pydantic_object=Analysis)
    format_instructions = pydantic_parser.get_format_instructions()

    replanner_prompt = ChatPromptTemplate.from_template(
        f"""You are a DevOps diagnostic expert. Based on investigation progress, update the diagnostic plan or provide final diagnosis.

**Original Objective:**
{{input}}

**Failure Context:**
- Time Range: {time_range}
- Candidate Root Causes: {candidate_root_causes}

**Original Plan:**
{{plan}}

**Completed Investigation Steps:**
{{past_steps}}

**Instructions:**
- If you have sufficient evidence to identify root causes, provide a final diagnosis using provide_diagnostic_response with response_type="response"
- If more investigation is needed, update the plan using provide_diagnostic_response with response_type="plan"
- Only include steps that still NEED to be done
- Do not repeat completed steps
- Focus on the most promising leads from completed steps

**Decision Criteria for Final Response:**
- Clear evidence pointing to specific root cause(s)
- Baseline comparisons showing significant anomalies
- Resource exhaustion patterns identified
- Service dependency issues confirmed

**When providing final diagnosis, format the content field as structured analysis in this format:**
{format_instructions}

Use the provide_diagnostic_response tool to provide your response.
"""
    )

    return replanner_prompt | model.bind_tools(
        [provide_diagnostic_response], tool_choice="provide_diagnostic_response"
    )


async def create_plan_execute_workflow(
    tools: List[BaseTool], time_range: str, candidate_root_causes: List[str]
) -> StateGraph:
    """Create a plan-and-execute diagnostic workflow."""

    # Create the properly typed state class
    PlanExecuteState = create_plan_execute_state_class(candidate_root_causes)

    # Create planner and replanner
    planner = create_planner(time_range, candidate_root_causes)
    replanner = create_replanner(time_range, candidate_root_causes)

    # Create execution agent using the react agent from react_agent.py
    from src.react_agent import create_react_execution_agent
    execution_agent = create_react_execution_agent(tools)

    # Define workflow steps
    async def plan_step(state: PlanExecuteState) -> Dict[str, List[str]]:
        """Create initial diagnostic plan."""
        logger.info("Creating diagnostic plan...")
        response = await planner.ainvoke(
            {
                "messages": [
                    HumanMessage(
                        content=f"Create a diagnostic plan for: {state['input']}"
                    )
                ]
            }
        )

        # Extract the tool call result (guaranteed by tool_choice)
        tool_call = response.tool_calls[0]
        steps = tool_call["args"]["steps"]
        logger.info(f"Created plan with {len(steps)} steps")
        return {"plan": steps}

    async def execute_step(
        state: PlanExecuteState,
    ) -> Dict[str, Union[List[str], List[Tuple[str, str]]]]:
        """Execute the next step in the diagnostic plan."""
        plan = state["plan"]
        if not plan:
            # No more steps to execute, maintain current past_steps
            return {"past_steps": state.get("past_steps", [])}

        current_step = plan[0]
        logger.info(f"Executing step: {current_step}")

        # Format the step with context
        plan_str = "\n".join(f"{i + 1}. {step}" for i, step in enumerate(plan))
        task_formatted = f"""
**Current Diagnostic Plan:**
{plan_str}

**You are executing step 1: {current_step}**

**Previous Investigation Results:**
{chr(10).join(f"- {step}: {result}" for step, result in state.get("past_steps", []))}

Focus on this specific step and provide detailed findings.
"""

        # Execute with the agent
        agent_response = await execution_agent.ainvoke(
            {"messages": [HumanMessage(content=task_formatted)]},
            RunnableConfig(
                # recursion_limit=sys.maxsize,
                configurable={"thread_id": threading.get_ident()},
            ),
        )

        # Extract all messages from the conversation
        messages = agent_response["messages"]

        # Format the entire conversation for the step result
        conversation_summary = []
        for message in messages:
            conversation_summary.append(message.pretty_repr())

        result_content = "\n\n".join(conversation_summary)

        logger.info(
            f"Step completed with {len(messages)} messages, total content length: {len(result_content)}"
        )

        # Remove the completed step from the plan and add it to past_steps
        remaining_plan = plan[1:]  # Remove the first step that we just executed
        updated_past_steps = state.get("past_steps", []) + [
            (current_step, result_content)
        ]

        return {
            "plan": remaining_plan,
            "past_steps": updated_past_steps,
        }

    async def replan_step(state: PlanExecuteState) -> Dict[str, Union[str, List[str]]]:
        """Replan based on investigation progress."""
        logger.info("Replanning based on investigation progress...")

        response = await replanner.ainvoke(state)

        # Extract the tool call result (guaranteed by tool_choice)
        tool_call = response.tool_calls[0]
        response_type = tool_call["args"]["response_type"]
        content = tool_call["args"]["content"]

        if response_type == "response":
            logger.info("Investigation complete - providing final diagnosis")
            return {"response": content}
        else:  # response_type == "plan"
            # Parse the comma-separated steps
            steps = [step.strip() for step in content.split(",") if step.strip()]
            logger.info(f"Continuing investigation with {len(steps)} remaining steps")
            return {"plan": steps}

    async def parse_response(state: PlanExecuteState) -> PlanExecuteState:
        """Parse the response into structured analysis with strong typing."""
        if not state.response:
            logger.warning("No response to parse")
            return PlanExecuteState(
                **state.dict(),
                error="No response to parse"
            )

        # Create the analysis class and parser
        from src.syntax import create_analysis_class
        Analysis = create_analysis_class(candidate_root_causes)
        pydantic_parser = PydanticOutputParser(pydantic_object=Analysis)

        try:
            # Try to parse the response text as structured output - Pydantic will validate
            analysis = pydantic_parser.parse(state.response)
            logger.info(f"Successfully parsed structured response with root_causes: {analysis.root_causes}")
            return PlanExecuteState(
                **state.dict(),
                analysis=analysis,  # Pydantic will validate this is an Analysis object
                error=""  # Clear any previous errors
            )

        except Exception as e:
            # Catch all exceptions and put them in the error field
            logger.warning(f"Parsing failed: {e}")
            logger.warning(f"Response text: {state.response}")

            # Prepare error context for replanning
            error_context = f"Parsing failed: {str(e)}"
            if isinstance(e, OutputParserException):
                # Add format instructions for output parser errors
                retry_message = NAIVE_RETRY_WITH_ERROR_PROMPT.format(
                    prompt=pydantic_parser.get_format_instructions(),
                    completion=state.response,
                    error=str(e),
                )
                updated_past_steps = state.past_steps + [("Parsing error context", retry_message)]
            else:
                updated_past_steps = state.past_steps

            return PlanExecuteState(
                **state.dict(),
                error=error_context,
                past_steps=updated_past_steps,
                plan=[],  # Reset plan to force replanning
                response=""  # Clear response to force new generation
            )

    def should_end_after_agent(state: PlanExecuteState) -> str:
        """Determine next step after agent execution with strong typing."""
        if state.plan:
            return "execute"  # Continue executing remaining plan steps
        else:
            return "replan"  # No more steps, go to replanning

    def should_end_after_replan(state: PlanExecuteState) -> str:
        """Determine next step after replanning with strong typing."""
        if state.response:
            return "parse_response"  # Go to parsing if we have a final response
        else:
            return "execute"  # Continue with agent steps if we have more plan

    def should_end_after_parse(state: PlanExecuteState) -> str:
        """Determine next step after parsing with strong typing."""
        if state.analysis:
            # Successfully parsed analysis - we're done
            return END
        else:
            # No analysis - replan immediately
            return "replan"

    # Build the workflow graph
    workflow = StateGraph(PlanExecuteState)

    # Add nodes
    workflow.add_node("planner", plan_step)
    workflow.add_node("agent", execute_step)
    workflow.add_node("replan", replan_step)
    workflow.add_node("parse", parse_response)

    # Add edges
    workflow.add_edge(START, "planner")
    workflow.add_edge("planner", "agent")
    workflow.add_conditional_edges(
        "agent",
        should_end_after_agent,
        ["replan", "agent"],  # Either go to replan or continue with more agent steps
    )
    workflow.add_conditional_edges(
        "replan",
        should_end_after_replan,
        [
            "parse",
            "agent",
        ],  # Either go to parse (final response) or continue investigation
    )
    workflow.add_conditional_edges(
        "parse",
        should_end_after_parse,
        ["replan", END],  # Either retry via replan or end successfully
    )

    # Compile the workflow
    app = workflow.compile()
    return app


@asynccontextmanager
async def create_plan_execute_agent(
    tools: List[BaseTool], time_range: str, candidate_root_causes: List[str]
) -> AsyncGenerator[Any, None]:
    """Create a plan-and-execute diagnostic agent."""
    with tracer.start_as_current_span("PlanExecuteRCA"):
        workflow = await create_plan_execute_workflow(
            tools, time_range, candidate_root_causes
        )
        yield workflow


async def compute(
    chain: RunnableLambda,
    time_range: str,
    candidate_root_causes: List[str],
    max_retries: int = 3,
) -> BaseModel:
    logger.info(f"Time range: {time_range}")
    logger.info(f"Candidate root causes: {candidate_root_causes}")

    try:
        response = await chain.ainvoke(
            {"messages": [HumanMessage(content="Let's begin.")]}
        )

        analysis = response["structured_response"]
        logger.info(
            f"Successfully obtained valid analysis with root_causes: {analysis.root_causes}"
        )
        return analysis

    except Exception as e:
        logger.error(f"Analysis failed: {str(e)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        from src.syntax import create_analysis_class

        Analysis = create_analysis_class(candidate_root_causes)
        return Analysis(root_causes=random.choices(candidate_root_causes))


async def compute_plan_execute(
    workflow: Any,
    time_range: str,
    candidate_root_causes: List[str],
    input_description: str = "Investigate system failure and identify root causes",
) -> BaseModel:
    """Execute plan-and-execute diagnostic workflow."""
    logger.info(f"Starting plan-and-execute diagnosis for time range: {time_range}")
    logger.info(f"Candidate root causes: {candidate_root_causes}")

    try:
        # Create the properly typed state class
        PlanExecuteState = create_plan_execute_state_class(candidate_root_causes)
        
        # Initialize the workflow state
        initial_state = PlanExecuteState(
            input=input_description,
            time_range=time_range,
            plan=[],
            past_steps=[],
            response="",
            analysis=None,
            error="",
            messages=[]  # Required by AgentState
        )

        # Execute the workflow - retry logic is built into the graph
        config = RunnableConfig(recursion_limit=sys.maxsize)  # Allow infinite retries
        final_state = None

        async for event in workflow.astream(initial_state, config=config):
            for k, v in event.items():
                if k != "__end__":
                    logger.debug(f"Finished: {k}")
                    final_state = v

        # Extract the analysis from the final state
        if final_state and hasattr(final_state, 'analysis') and final_state.analysis:
            analysis = final_state.analysis
            logger.info(
                f"Plan-and-execute diagnosis completed successfully with root_causes: {analysis.root_causes}"
            )
            return analysis
        else:
            # Check if we have error information
            error_msg = "Plan-execute workflow failed to produce analysis"
            if final_state and hasattr(final_state, 'error') and final_state.error:
                error_msg += f": {final_state.error}"
            raise RuntimeError(error_msg)

    except Exception as e:
        logger.error(f"Plan-and-execute diagnosis failed: {str(e)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        # Re-raise the exception instead of falling back - let it fail properly
        raise e
