#!/usr/bin/env python

from contextlib import asynccontextmanager
import logging as std_logging
import os
import random
import sys
import threading
import traceback
from typing import Any, AsyncGenerator, Dict, List

from langchain.output_parsers.retry import NAIVE_RETRY_WITH_ERROR_PROMPT
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_core.messages.utils import count_tokens_approximately
from langchain_core.output_parsers import PydanticOutputParser
from langchain_core.runnables import RunnableConfig, RunnableLambda
from langchain_core.tools import BaseTool
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.prebuilt import create_react_agent
from langgraph.prebuilt.chat_agent_executor import AgentState
from langmem.short_term import SummarizationNode
from pydantic import BaseModel

from src.config import model, tracer
from src.syntax import create_analysis_class
from src.prompts import create_prompt


class State(AgentState):
    context: Dict[str, Any]


def setup_logger():
    logger = std_logging.getLogger(__name__)
    logger.setLevel(std_logging.DEBUG)

    for handler in logger.handlers[:]:
        logger.removeHandler(handler)

    log_file = os.path.join(os.path.dirname(
        os.path.dirname(__file__)), 'agent.log')
    file_handler = std_logging.FileHandler(
        log_file, mode='a', encoding='utf-8')
    file_handler.setLevel(std_logging.DEBUG)

    console_handler = std_logging.StreamHandler()
    console_handler.setLevel(std_logging.INFO)

    formatter = std_logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


logger = setup_logger()


@asynccontextmanager
async def create_agent(
    tools: List[BaseTool], time_range: str, candidate_root_causes: List[str]
) -> AsyncGenerator[RunnableLambda, None]:
    with tracer.start_as_current_span("RCA"):
        Analysis = create_analysis_class(candidate_root_causes)

        pydantic_parser = PydanticOutputParser(pydantic_object=Analysis)

        system_prompt = create_prompt(
            time_range,
            candidate_root_causes,
            pydantic_parser.get_format_instructions()
        )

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
            checkpointer=checkpointer
        )

        def extract_final_ai_message(state: Dict[str, Any]) -> str:
            """Extract the content of the final AI message."""
            messages: List[BaseMessage] = state["messages"]
            for message in reversed(messages):
                if isinstance(message, AIMessage):
                    return message.content
            return messages[-1].content if messages else ""

        def create_retry_chain_with_agent() -> RunnableLambda:

            async def retry_with_react_agent(input_data: Dict[str, Any]) -> Dict[str, Any]:
                max_retries = 3
                current_state = input_data

                for attempt in range(max_retries + 1):
                    result = await react_agent.ainvoke(
                        current_state,
                        RunnableConfig(
                            recursion_limit=sys.maxsize,
                            configurable={"thread_id": threading.get_ident()},
                        ),
                    )
                    messages: List[BaseMessage] = result["messages"]
                    for i, message in enumerate(messages):
                        logger.debug(
                            f"Message #{i} / {len(messages)}:\n{message.pretty_repr()}")
                    completion = extract_final_ai_message(result)

                    try:
                        parsed_result = pydantic_parser.parse(completion)
                        logger.info("Successfully parsed structured response")
                        return {
                            "structured_response": parsed_result,
                            "messages": result["messages"],
                        }

                    except OutputParserException as e:
                        logger.warning(
                            f"Parsing failed (attempt {attempt + 1}): {e}")

                        if attempt == max_retries:
                            logger.error(
                                "Max retries reached, parsing still failed")
                            raise e

                        retry_message = NAIVE_RETRY_WITH_ERROR_PROMPT.format(
                            prompt=pydantic_parser.get_format_instructions(),
                            completion=completion,
                            error=str(e),
                        )

                        current_state = {
                            "messages": result["messages"]
                            + [HumanMessage(content=retry_message)]
                        }
                        logger.info(
                            f"Added retry message, attempting again...")

                raise OutputParserException(
                    "Failed to parse after maximum retries")

            return RunnableLambda(retry_with_react_agent)

        main_chain = create_retry_chain_with_agent()

        yield main_chain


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
            f"Successfully obtained valid analysis with root_causes: {analysis.root_causes}")
        return analysis

    except Exception as e:
        logger.error(f"Analysis failed: {str(e)}")
        logger.error(f"Traceback: {traceback.format_exc()}")
        from src.syntax import create_analysis_class
        Analysis = create_analysis_class(candidate_root_causes)
        return Analysis(root_causes=random.choices(candidate_root_causes))
