#!/usr/bin/env python

from contextlib import asynccontextmanager
import logging as std_logging
import os
import random
import sys
import threading
import traceback
from typing import Any, AsyncGenerator, Dict, List, Optional

from langchain_core.messages import (
    AIMessage,
    BaseMessage,
    HumanMessage,
    SystemMessage,
    ToolMessage,
)
# from langchain_core.messages.utils import count_tokens_approximately  # Not available in this version

def count_tokens_approximately(messages) -> int:
    """简单的token数量估算"""
    if not messages:
        return 0
    
    total_chars = 0
    for message in messages:
        if hasattr(message, 'content') and message.content:
            total_chars += len(str(message.content))
        elif isinstance(message, str):
            total_chars += len(message)
    
    # 粗略估算：平均每个token约4个字符
    return total_chars // 4
from langchain_core.runnables import RunnableConfig, RunnableLambda
from langchain_core.tools import BaseTool, tool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START, END
from langgraph.prebuilt import create_react_agent
from langgraph.prebuilt.chat_agent_executor import AgentState
from langmem.short_term import SummarizationNode
from pydantic import BaseModel, Field, validator

from src.tools import provide_diagnostic_response, create_analysis_tool
from src.config import model, tracer
from src.syntax import create_analysis_class
from src.prompts import create_prompt


class State(AgentState):
    context: Dict[str, Any]


def create_react_diagnostic_state_class(candidate_root_causes: List[str]):
    """Create a ReactDiagnosticState class with proper Analysis typing."""
    Analysis = create_analysis_class(candidate_root_causes)
    
    class ReactDiagnosticState(AgentState):
        """State for the React diagnostic workflow with strong typing."""

        analysis: Optional[Analysis] = Field(default=None, description="The extracted analysis object")
        error: str = Field(default="", description="Error message from any failures")
    
    return ReactDiagnosticState


def setup_logger():
    logger = std_logging.getLogger(__name__)
    logger.setLevel(std_logging.DEBUG)

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    log_file = os.path.join(
        os.path.dirname(os.path.dirname(__file__)), "react_agent.log"
    )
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


# create_analysis_tool is now imported from src.tools


def create_react_execution_agent(tools: List[BaseTool]) -> Any:
    """Create a react agent for step execution in plan-execute workflow."""
    with tracer.start_as_current_span("ReactExecutionAgent"):
        system_prompt = """You are a DevOps diagnostic expert executing a specific investigation step.

**Your Role:**
- Execute the given diagnostic step thoroughly
- Use available tools to gather evidence
- Provide detailed findings and observations
- Focus on the specific step assigned to you

**Guidelines:**
- Be thorough but focused on the current step
- Use tools systematically to gather evidence
- Document all findings clearly
- If a step cannot be completed, explain why and suggest alternatives
"""

        summarization_node = SummarizationNode(
            model=model,
            token_counter=count_tokens_approximately,
            max_tokens=262144,
            output_messages_key="messages",
        )

        checkpointer = InMemorySaver()
        react_agent = create_react_agent(
            model,
            tools,
            prompt=SystemMessage(content=system_prompt),
            pre_model_hook=summarization_node,
            state_schema=State,
            checkpointer=checkpointer,
        )

        return react_agent


async def create_react_diagnostic_workflow(
    tools: List[BaseTool], time_range: str, candidate_root_causes: List[str]
) -> StateGraph:
    """Create a ReAct-based diagnostic workflow using LangGraph nodes."""
    with tracer.start_as_current_span("ReactRCA"):
        # Create the properly typed state class
        ReactDiagnosticState = create_react_diagnostic_state_class(candidate_root_causes)
        
        # Create the analysis tool
        analysis_tool = create_analysis_tool(candidate_root_causes)

        # Add the analysis tool to the available tools
        enhanced_tools = tools + [analysis_tool]

        system_prompt = f"""You are a DevOps diagnostic expert investigating system failures.

**Time Range:** {time_range}
**Candidate Root Causes:** {candidate_root_causes}

**Your Mission:**
1. Investigate the system failure using available tools
2. Gather evidence systematically
3. Identify the most likely root causes from the candidate list
4. When you have sufficient evidence, use the `provide_final_analysis` tool to submit your structured findings

**Investigation Guidelines:**
- Start with high-level system health checks
- Drill down into specific components showing issues
- Compare with baseline/normal behavior when possible，using strictly no more than 10 minutes before the incident as the baseline period
- Look for correlations between symptoms and timing
- Gather concrete evidence for each suspected root cause

**Final Analysis Requirements:**
- Root causes must be from the provided candidate list
- Provide clear evidence supporting each root cause
- Document your investigation steps and tool usage
- Use the `provide_final_analysis` tool when ready to conclude

**IMPORTANT:** You must use the `provide_final_analysis` tool to submit your final structured analysis. Do not attempt to format the response manually.
"""

        summarization_node = SummarizationNode(
            model=model,
            token_counter=count_tokens_approximately,
            max_tokens=262144,
            output_messages_key="messages",
        )

        checkpointer = InMemorySaver()
        react_agent = create_react_agent(
            model,
            enhanced_tools,
            prompt=SystemMessage(content=system_prompt),
            pre_model_hook=summarization_node,
            state_schema=ReactDiagnosticState,
            checkpointer=checkpointer,
        )

        # Define workflow nodes
        async def run_investigation(state: ReactDiagnosticState) -> Dict[str, Any]:
            """Run the React agent investigation."""
            logger.info("Starting React agent investigation...")

            result = await react_agent.ainvoke(
                state,
                RunnableConfig(
                    recursion_limit=sys.maxsize,
                    configurable={"thread_id": threading.get_ident()},
                ),
                print_mode="tasks",
            )

            messages: List[BaseMessage] = result["messages"]
            for i, message in enumerate(messages):
                if isinstance(message, AIMessage):
                    logger.debug(
                        f"Message #{i} / {len(messages)}:\n{message.pretty_repr()}\n"
                    )

            return {"messages": result["messages"]}

        async def extract_analysis(state: ReactDiagnosticState) -> ReactDiagnosticState:
            """Extract the structured analysis from tool calls with strong typing."""
            logger.info("Extracting structured analysis from tool calls...")

            messages: List[BaseMessage] = state.get("messages", [])

            # Look for ToolMessage with provide_final_analysis result
            for message in reversed(messages):
                if (
                    isinstance(message, ToolMessage)
                    and message.name == "provide_final_analysis"
                ):
                    logger.info("Found provide_final_analysis tool result")
                    
                    # Extract the analysis content - Pydantic will validate when assigned to typed field
                    try:
                        analysis_content = message.content
                        logger.info("Successfully extracted analysis object")
                        # Create state copy without conflicting fields
                        clean_state = {k: v for k, v in state.items() if k not in ['analysis', 'last_error']}
                        return ReactDiagnosticState(
                            **clean_state,
                            analysis=analysis_content,  # Pydantic will validate this is an Analysis object
                            last_error=""
                        )
                    except ValueError as e:
                        # Catch Pydantic validation errors when assigning to typed field
                        logger.warning(f"Pydantic validation failed: {e}")
                        # Create state copy without conflicting fields
                        clean_state = {k: v for k, v in state.items() if k != 'last_error'}
                        return ReactDiagnosticState(
                            **clean_state,
                            last_error=f"Pydantic validation error: {str(e)}"
                        )

            # No tool result found - set error and let the graph continue stepping
            logger.warning("No analysis tool result found")
            # Create state copy without conflicting fields
            clean_state = {k: v for k, v in state.items() if k != 'last_error'}
            return ReactDiagnosticState(
                **clean_state,
                last_error="No provide_final_analysis tool result found"
            )

        def should_extract_analysis(state: ReactDiagnosticState) -> str:
            """Determine if analysis should be extracted or if we should retry with strong typing."""
            # Check if analysis was already successfully extracted
            if state.get("analysis"):
                return END
            
            # Check if we have a provide_final_analysis tool result
            has_analysis_tool = False
            for message in reversed(state.get("messages", [])):
                if (
                    isinstance(message, ToolMessage)
                    and message.name == "provide_final_analysis"
                ):
                    has_analysis_tool = True
                    break
            
            if has_analysis_tool:
                return "extract_analysis"
            
            # No analysis tool found - continue with error context
            logger.info("No analysis tool found, continuing investigation with error context")
            return "continue_with_error_context"

        def should_continue_investigation(state: ReactDiagnosticState) -> str:
            """Determine if we should continue the investigation with error context."""
            # Check if analysis was successfully extracted
            if state.get("analysis"):
                return END
            else:
                return "investigate"  # Continue investigating

        async def continue_with_error_context(state: ReactDiagnosticState) -> ReactDiagnosticState:
            """Continue investigation with error context for better reasoning."""
            logger.info("Continuing investigation with error context")
            
            # Add an error context message to guide the agent's reasoning
            error_context_message = f"""
Previous analysis attempt encountered an issue: {state.get('last_error', 'Unknown error')}

Please continue your investigation with this context in mind:
1. The previous attempt failed - consider what might have gone wrong
2. Try a different diagnostic approach or use different tools
3. Gather more comprehensive evidence before attempting final analysis
4. When ready, use the provide_final_analysis tool with valid root causes from: {candidate_root_causes}
5. Ensure your analysis is complete and well-supported by evidence

Continue your investigation now, taking into account the previous error.
"""
            
            updated_messages = state.get("messages", []) + [HumanMessage(content=error_context_message)]
            
            # Create state copy without conflicting fields
            clean_state = {k: v for k, v in state.items() if k not in ['messages', 'last_error']}
            return ReactDiagnosticState(
                **clean_state,
                messages=updated_messages,
                last_error=""  # Clear error since we're providing context
            )

        # Create the workflow
        workflow = StateGraph(ReactDiagnosticState)

        # Add nodes
        workflow.add_node("investigate", run_investigation)
        workflow.add_node("extract_analysis", extract_analysis)
        workflow.add_node("continue_with_error_context", continue_with_error_context)

        # Add edges
        workflow.add_edge(START, "investigate")
        workflow.add_conditional_edges(
            "investigate",
            should_extract_analysis,
            {
                "extract_analysis": "extract_analysis", 
                "continue_with_error_context": "continue_with_error_context",
                END: END
            },
        )
        workflow.add_conditional_edges(
            "continue_with_error_context",
            should_continue_investigation,
            {
                "investigate": "investigate",
                END: END
            },
        )
        workflow.add_conditional_edges(
            "extract_analysis",
            should_continue_investigation,
            {
                "continue_with_error_context": "continue_with_error_context",
                END: END
            },
        )

        # Compile the workflow
        app = workflow.compile()
        return app


@asynccontextmanager
async def create_react_diagnostic_agent(
    tools: List[BaseTool], time_range: str, candidate_root_causes: List[str]
) -> AsyncGenerator[Any, None]:
    """Create a ReAct-based diagnostic agent using LangGraph workflow."""
    workflow = await create_react_diagnostic_workflow(
        tools, time_range, candidate_root_causes
    )

    async def run_diagnostic_workflow(input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Run the diagnostic workflow and return structured results."""
        # Initialize state with input messages
        initial_state = {
            "messages": input_data.get("messages", []),
            "structured_response": None,
            "analysis_extracted": False,
        }

        # Run the workflow
        final_state = None
        async for event in workflow.astream(initial_state):
            for k, v in event.items():
                if k != "__end__":
                    logger.debug(f"Done: {k}")
                    final_state = v

        # Extract the structured response
        if final_state and final_state.get("analysis_extracted"):
            return {
                "structured_response": final_state["structured_response"],
                "messages": final_state["messages"],
            }
        else:
            raise ValueError("Workflow did not produce a structured analysis")

    yield RunnableLambda(run_diagnostic_workflow)


async def compute_react(
    chain: RunnableLambda,
    time_range: str,
    candidate_root_causes: List[str],
    max_retries: int = 3,
) -> BaseModel:
    """Execute ReAct diagnostic workflow."""
    logger.info(f"Time range: {time_range}")
    logger.info(f"Candidate root causes: {candidate_root_causes}")

    try:
        response = await chain.ainvoke(
            {"messages": [HumanMessage(content="Let's begin.")]},
            RunnableConfig(recursion_limit=sys.maxsize),
        )

        analysis = response.get("analysis")
        if analysis:
            logger.info(
                f"Successfully obtained analysis with root_causes: {analysis.root_causes}"
            )
            return analysis
        else:
            # No analysis produced
            raise RuntimeError("React diagnostic workflow failed to produce analysis")

    except Exception as e:
        logger.error(f"React diagnostic workflow failed: {str(e)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        # Never create fallback analysis - let the driver handle the exception
        raise RuntimeError(f"React diagnostic workflow failed to produce analysis: {str(e)}") from e
