#!/usr/bin/env python
"""
数据准确性测试配置
基于用户明确要求的数据质量标准
"""

import os
from dataclasses import dataclass
from typing import Dict, List, Any, Tuple

@dataclass
class DataQualityConfig:
    """数据质量测试配置类"""
    
    # 用户明确要求的数据质量标准
    
    # 数据完整性标准
    logs_completeness_threshold: float = 0.95      # 日志数据覆盖率 ≥ 95%
    metrics_continuity_threshold: float = 0.90     # 指标数据时间序列连续性 ≥ 90%
    traces_completeness_threshold: float = 0.85    # 链路追踪数据完整性 ≥ 85%
    
    # 数据时效性标准  
    data_delay_threshold: int = 300                 # 数据延迟 ≤ 5分钟 (300秒)
    query_response_threshold: int = 10              # 查询响应时间 ≤ 10秒
    data_freshness_threshold: float = 0.95         # 数据新鲜度 ≥ 95%
    
    # 数据一致性标准
    timestamp_alignment_threshold: int = 60         # 跨服务数据时间戳对齐误差 ≤ 1分钟 (60秒)
    service_name_matching_threshold: float = 0.98  # 服务名称标准化匹配率 ≥ 98%
    error_code_accuracy_threshold: float = 0.99    # 错误码映射准确性 ≥ 99%
    
    # 目标数据获取成功率
    mcp_data_success_rate_target: float = 0.90     # MCP数据获取成功率 >90%
    
    # MCP数据源配置
    mcp_server_url: str = "http://8.153.195.170:8080/mcp"
    mcp_user_id: str = "1819385687343877"
    mcp_workspace: str = "tianchi-2025"
    mcp_region_id: str = "cn-qingdao"
    
    # 数据验证配置
    sample_size_for_validation: int = 100          # 用于验证的样本大小
    validation_timeout: int = 30                   # 验证超时时间(秒)
    batch_validation_size: int = 50                # 批量验证大小
    
    # 预期数据源和类型
    expected_log_sources: List[str] = None
    expected_metric_types: List[str] = None  
    expected_trace_services: List[str] = None
    expected_error_codes: List[str] = None
    
    # 数据schema验证
    required_log_fields: List[str] = None
    required_metric_fields: List[str] = None
    required_trace_fields: List[str] = None
    
    def __post_init__(self):
        """初始化后处理"""
        if self.expected_log_sources is None:
            self.expected_log_sources = [
                "apm.log.agent_info",
                "apm.log.profile", 
                "system.log",
                "application.log"
            ]
        
        if self.expected_metric_types is None:
            self.expected_metric_types = [
                "cpu_usage",
                "memory_usage", 
                "network_io",
                "disk_io",
                "error_rate",
                "response_time",
                "throughput"
            ]
        
        if self.expected_trace_services is None:
            self.expected_trace_services = [
                "ad", "payment", "cart", "checkout",
                "image-provider", "inventory", 
                "product-catalog", "recommendation"
            ]
        
        if self.expected_error_codes is None:
            self.expected_error_codes = [
                "HTTP_200", "HTTP_404", "HTTP_500", 
                "TIMEOUT", "CONNECTION_ERROR",
                "SERVICE_UNAVAILABLE", "INTERNAL_ERROR"
            ]
        
        if self.required_log_fields is None:
            self.required_log_fields = [
                "timestamp", "level", "message", 
                "service_name", "trace_id", "span_id"
            ]
        
        if self.required_metric_fields is None:
            self.required_metric_fields = [
                "timestamp", "metric_name", "value",
                "service_name", "instance_id", "unit"
            ]
        
        if self.required_trace_fields is None:
            self.required_trace_fields = [
                "trace_id", "span_id", "parent_span_id",
                "operation_name", "start_time", "duration",
                "service_name", "status"
            ]

    def get_mcp_headers(self) -> Dict[str, str]:
        """获取MCP请求头"""
        return {
            "X-User-ID": self.mcp_user_id,
            "Content-Type": "application/json", 
            "Accept": "application/json, text/event-stream"
        }
    
    def get_completeness_thresholds(self) -> Dict[str, float]:
        """获取完整性阈值配置"""
        return {
            "logs_completeness": self.logs_completeness_threshold,
            "metrics_continuity": self.metrics_continuity_threshold,
            "traces_completeness": self.traces_completeness_threshold,
            "overall_completeness": min(self.logs_completeness_threshold, 
                                      self.metrics_continuity_threshold,
                                      self.traces_completeness_threshold)
        }
    
    def get_timeliness_thresholds(self) -> Dict[str, Any]:
        """获取时效性阈值配置"""
        return {
            "data_delay_seconds": self.data_delay_threshold,
            "query_response_seconds": self.query_response_threshold, 
            "data_freshness_rate": self.data_freshness_threshold,
            "staleness_tolerance_seconds": 600  # 10分钟过期容忍度
        }
    
    def get_consistency_thresholds(self) -> Dict[str, Any]:
        """获取一致性阈值配置"""
        return {
            "timestamp_alignment_seconds": self.timestamp_alignment_threshold,
            "service_name_matching_rate": self.service_name_matching_threshold,
            "error_code_accuracy_rate": self.error_code_accuracy_threshold,
            "cross_service_correlation": 0.95  # 跨服务关联度
        }

# 全局配置实例
DATA_QUALITY_CONFIG = DataQualityConfig()

# 数据验证规则配置
DATA_VALIDATION_RULES = {
    "logs_validation": {
        "description": "日志数据验证规则",
        "rules": [
            {
                "name": "timestamp_format",
                "pattern": r"\d{4}-\d{2}-\d{2}\s\d{2}:\d{2}:\d{2}",
                "required": True
            },
            {
                "name": "log_level",
                "allowed_values": ["DEBUG", "INFO", "WARN", "ERROR", "FATAL"],
                "required": True
            },
            {
                "name": "service_name", 
                "pattern": r"[a-zA-Z0-9\-_]+",
                "required": True
            },
            {
                "name": "message_length",
                "min_length": 1,
                "max_length": 10000,
                "required": True
            }
        ]
    },
    
    "metrics_validation": {
        "description": "指标数据验证规则",
        "rules": [
            {
                "name": "metric_value",
                "type": "numeric",
                "min_value": 0,
                "required": True
            },
            {
                "name": "timestamp_sequence",
                "type": "monotonic_increasing",
                "required": True
            },
            {
                "name": "unit_consistency", 
                "allowed_units": ["bytes", "seconds", "percent", "count", "rate"],
                "required": False
            }
        ]
    },
    
    "traces_validation": {
        "description": "链路追踪数据验证规则",
        "rules": [
            {
                "name": "trace_id_format",
                "pattern": r"[a-f0-9]{32}",
                "required": True
            },
            {
                "name": "span_hierarchy",
                "type": "parent_child_consistency",
                "required": True
            },
            {
                "name": "duration_validity",
                "type": "positive_duration",
                "max_duration_seconds": 3600,  # 1小时最大持续时间
                "required": True
            }
        ]
    }
}

# 数据质量评分权重配置
DATA_QUALITY_SCORING = {
    "completeness_weight": 0.40,  # 完整性权重40%
    "timeliness_weight": 0.30,    # 时效性权重30%
    "consistency_weight": 0.20,   # 一致性权重20%
    "accuracy_weight": 0.10,      # 准确性权重10%
    
    "scoring_levels": {
        "excellent": {"min_score": 0.90, "description": "优秀"},
        "good": {"min_score": 0.75, "description": "良好"},
        "acceptable": {"min_score": 0.60, "description": "可接受"},
        "poor": {"min_score": 0.40, "description": "较差"},
        "critical": {"min_score": 0.00, "description": "严重问题"}
    }
}

# 测试数据集配置
TEST_DATASETS = {
    "real_problems": [
        {
            "problem_id": "004",
            "time_range": ("2025-08-28 20:45:02", "2025-08-28 20:50:02"),
            "expected_services": ["checkout", "payment", "cart"],
            "expected_anomalies": ["checkout.Failure"]
        },
        {
            "problem_id": "005",
            "time_range": ("2025-08-28 16:14:30", "2025-08-28 16:19:30"),
            "expected_services": ["ad", "payment", "inventory"],
            "expected_anomalies": ["frontend_avg_rt"]
        },
        {
            "problem_id": "006", 
            "time_range": ("2025-08-28 16:56:20", "2025-08-28 17:01:20"),
            "expected_services": ["product-catalog", "recommendation"],
            "expected_anomalies": ["frontend_avg_rt"]
        }
    ],
    
    "baseline_expectations": {
        "min_log_entries_per_service": 10,
        "min_metric_points_per_service": 20,  
        "min_trace_spans_per_service": 5,
        "max_data_gap_seconds": 30
    }
}
