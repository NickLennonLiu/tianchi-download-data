#!/usr/bin/env python
"""
系统稳定性测试配置
针对RCA系统稳定性问题的专项配置
"""

import os
from dataclasses import dataclass
from typing import Dict, List, Any

@dataclass
class StabilityConfig:
    """稳定性测试配置类"""
    
    # 目标指标 - 基于用户要求
    target_success_rate: float = 0.80  # 目标：从10%提升到80%+
    target_connection_stability: float = 0.95  # MCP连接稳定性目标
    target_recovery_rate: float = 0.85  # 异常恢复成功率目标
    target_workflow_completion: float = 0.90  # 工作流完整执行率目标
    
    # MCP连接测试配置
    mcp_server_url: str = "http://8.153.195.170:8080/mcp"
    mcp_user_id: str = "1819385687343877"
    mcp_workspace: str = "tianchi-2025"
    mcp_region_id: str = "cn-qingdao"
    
    # 连接稳定性测试参数
    connection_test_duration: int = 3600  # 连接测试持续时间(秒) - 1小时
    connection_retry_max: int = 5  # 最大重试次数
    connection_timeout: int = 30  # 连接超时时间(秒)
    connection_keepalive_interval: int = 300  # 保活检查间隔(秒) - 5分钟
    
    # 并发测试配置
    concurrent_connections: int = 10  # 并发连接数
    load_test_requests: int = 100  # 负载测试请求数
    stress_test_duration: int = 1800  # 压力测试持续时间(秒) - 30分钟
    
    # 异常恢复测试配置
    error_injection_scenarios: List[str] = None
    recovery_timeout: int = 30  # 恢复超时时间(秒)
    
    # 依赖故障测试配置  
    dependency_failure_scenarios: List[str] = None
    dependency_check_interval: int = 10  # 依赖检查间隔(秒)
    
    # 测试环境配置
    test_data_time_ranges: List[tuple] = None  # 测试数据时间范围
    test_problems: List[str] = None  # 测试问题ID列表
    
    def __post_init__(self):
        """初始化后处理"""
        if self.error_injection_scenarios is None:
            self.error_injection_scenarios = [
                "network_interruption",
                "server_restart", 
                "high_concurrency",
                "memory_pressure",
                "timeout_error"
            ]
        
        if self.dependency_failure_scenarios is None:
            self.dependency_failure_scenarios = [
                "langchain_missing",
                "pydantic_version_conflict",
                "mcp_service_down",
                "database_connection_lost",
                "memory_overflow"
            ]
        
        if self.test_data_time_ranges is None:
            # 使用真实测试数据的时间范围
            self.test_data_time_ranges = [
                ("2025-08-28 20:45:02", "2025-08-28 20:50:02"),  # 问题004
                ("2025-08-28 16:14:30", "2025-08-28 16:19:30"),  # 问题005
                ("2025-08-28 16:56:20", "2025-08-28 17:01:20"),  # 问题006
                ("2025-08-31 12:07:14", "2025-08-31 12:12:14"),  # 问题007
                ("2025-08-28 21:13:48", "2025-08-28 21:18:48")   # 问题008
            ]
        
        if self.test_problems is None:
            # 真实测试问题ID
            self.test_problems = ["004", "005", "006", "007", "008", 
                                 "009", "010", "011", "012", "013"]

    def get_mcp_headers(self) -> Dict[str, str]:
        """获取MCP请求头"""
        return {
            "X-User-ID": self.mcp_user_id,
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream"
        }
    
    def get_stability_thresholds(self) -> Dict[str, float]:
        """获取稳定性阈值配置"""
        return {
            "success_rate_threshold": self.target_success_rate,
            "connection_stability_threshold": self.target_connection_stability,
            "recovery_rate_threshold": self.target_recovery_rate,
            "workflow_completion_threshold": self.target_workflow_completion,
            "response_time_threshold": 60.0,  # 响应时间阈值(秒)
            "error_rate_threshold": 0.10,  # 错误率阈值
            "availability_threshold": 0.95  # 可用性阈值
        }

# 全局配置实例
STABILITY_CONFIG = StabilityConfig()

# 测试场景配置
TEST_SCENARIOS = {
    "network_stability": {
        "description": "网络稳定性测试",
        "test_cases": [
            "continuous_connection",
            "intermittent_network",
            "network_recovery",
            "high_latency_network"
        ],
        "success_criteria": {
            "connection_success_rate": 0.95,
            "reconnection_time": 30,
            "data_integrity": 0.99
        }
    },
    
    "service_resilience": {
        "description": "服务韧性测试", 
        "test_cases": [
            "mcp_server_restart",
            "dependency_failure",
            "resource_exhaustion",
            "cascading_failures"
        ],
        "success_criteria": {
            "recovery_success_rate": 0.85,
            "recovery_time": 60,
            "service_degradation": True
        }
    },
    
    "load_performance": {
        "description": "负载性能测试",
        "test_cases": [
            "concurrent_requests",
            "sustained_load",
            "burst_traffic",
            "long_running_connections"
        ],
        "success_criteria": {
            "throughput_maintained": 0.90,
            "response_time_stable": True,
            "no_memory_leaks": True
        }
    }
}

# 监控指标配置
MONITORING_METRICS = {
    "connection_metrics": [
        "connection_attempts",
        "successful_connections", 
        "failed_connections",
        "connection_duration",
        "reconnection_count"
    ],
    
    "performance_metrics": [
        "response_time",
        "throughput",
        "error_rate",
        "resource_utilization",
        "queue_length"
    ],
    
    "stability_metrics": [
        "availability",
        "mtbf",  # Mean Time Between Failures
        "mttr",  # Mean Time To Recovery
        "success_rate",
        "failure_count"
    ]
}
