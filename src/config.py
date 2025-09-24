#!/usr/bin/env python

import os
import logging
from langchain_core.rate_limiters import InMemoryRateLimiter
from langchain_openai import ChatOpenAI
from langchain_mcp_adapters.client import MultiServerMCPClient
from opentelemetry import trace

# Suppress OpenTelemetry attribute warnings to reduce noise
logging.getLogger('opentelemetry.attributes').setLevel(logging.ERROR)

tracer = trace.get_tracer(__name__)

model = ChatOpenAI(
    model="qwen3-coder-plus",
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url=os.getenv(
        "OPENAI_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
    ),
    extra_body={"max_input_tokens": 997952},
    max_retries=10,
)

client = MultiServerMCPClient(
    {
        # "alibaba_cloud_observability": {
        #     "transport": "stdio",
        #     "command": "uvx",
        #     "args": [
        #         "--from",
        #         "mcp-server-aliyun-observability==1.0.0a2",
        #         "mcp-server-aliyun-observability",
        #         "--transport",
        #         "stdio",
        #     ],
        #     "env": {
        #         "ALIBABA_CLOUD_ACCESS_KEY_ID": os.getenv("ALIBABA_CLOUD_ACCESS_KEY_ID"),
        #         "ALIBABA_CLOUD_ACCESS_KEY_SECRET": os.getenv(
        #             "ALIBABA_CLOUD_ACCESS_KEY_SECRET"
        #         ),
        #         "ALIBABA_CLOUD_ROLE_ARN": os.getenv("ALIBABA_CLOUD_ROLE_ARN",
        #                                             "acs:ram::1672753017899339:role/tianchi-user-a"),
        #     },
        # },
        "dora": {
            "transport": "streamable_http",
            "url": "http://8.153.195.170:8080/mcp",
            "headers": {"X-User-ID": "1819385687343877"},
        }
    }
)
