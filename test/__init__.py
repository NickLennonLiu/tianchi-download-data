#!/usr/bin/env python
"""
RCA系统测试框架
主要目标：将系统成功率从10%提升到80%+，确保MCP数据获取准确性>90%
"""

__version__ = "1.0.0"
__author__ = "AIOps算法工程师"

# 测试框架组件导入
from .utils.mcp_data_validator import MCPDataValidator
from .utils.stability_monitor import StabilityMonitor, get_stability_monitor
from .utils.multi_level_reporter import MultiLevelReporter

from .config.stability_config import STABILITY_CONFIG
from .config.data_quality_config import DATA_QUALITY_CONFIG

print("🧪 RCA系统测试框架已加载")
print(f"   版本: {__version__}")
print(f"   目标: 系统成功率 10% → 80%+")
print(f"   重点: MCP数据准确性 >90%")
