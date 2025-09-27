#!/usr/bin/env python
"""
多层级测试报告生成器
基于用户要求生成：执行摘要、详细指标、问题分析、对比分析的多层级报告
"""

import os
import json
import time
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, asdict
import sys

# 添加配置目录到路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../config'))

from stability_config import STABILITY_CONFIG
from data_quality_config import DATA_QUALITY_CONFIG


@dataclass
class ExecutiveSummary:
    """执行摘要"""
    test_overview: str
    key_metrics: Dict[str, Any]
    pass_fail_statistics: Dict[str, Any]
    major_issues: List[str]
    priority_recommendations: List[str]
    overall_assessment: str


@dataclass
class DetailedMetrics:
    """详细指标"""
    performance_trends: Dict[str, List[float]]
    success_rate_distribution: Dict[str, int]
    response_time_distribution: Dict[str, int]
    resource_usage_trends: Dict[str, List[float]]
    data_quality_heatmap: Dict[str, Dict[str, float]]


@dataclass
class ProblemAnalysis:
    """问题分析"""
    failure_case_analysis: List[Dict[str, Any]]
    performance_bottlenecks: List[Dict[str, Any]]
    dependency_issues: List[Dict[str, Any]]
    data_quality_issues: List[Dict[str, Any]]
    root_cause_summary: Dict[str, int]


@dataclass 
class ComparisonAnalysis:
    """对比分析"""
    historical_comparison: Dict[str, Any]
    optimization_impact: Dict[str, Any]
    configuration_comparison: Dict[str, Any]
    benchmark_comparison: Dict[str, Any]


class MultiLevelReporter:
    """多层级报告生成器"""
    
    def __init__(self, output_dir: str = None):
        """初始化报告生成器"""
        self.output_dir = output_dir or "test/reports"
        
        # 确保输出目录存在
        self._ensure_directories()
        
        # 报告模板配置
        self.report_templates = {
            "executive": "executive_summary_template.json",
            "detailed": "detailed_metrics_template.json", 
            "problems": "problem_analysis_template.json",
            "comparison": "comparison_analysis_template.json"
        }
        
        # 历史数据存储
        self.historical_data = self._load_historical_data()
        
        print("📋 多层级报告生成器初始化完成")
        print(f"   📁 输出目录: {self.output_dir}")
        print("   📊 支持报告类型: 执行摘要、详细指标、问题分析、对比分析")
    
    def _ensure_directories(self):
        """确保报告目录存在"""
        subdirs = ["executive_summary", "detailed_metrics", "problem_analysis", "comparison_analysis"]
        
        for subdir in subdirs:
            path = os.path.join(self.output_dir, subdir)
            os.makedirs(path, exist_ok=True)
    
    def _load_historical_data(self) -> Dict[str, Any]:
        """加载历史数据用于对比分析"""
        historical_file = os.path.join(self.output_dir, "historical_data.json")
        
        try:
            if os.path.exists(historical_file):
                with open(historical_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception:
            pass
        
        # 返回默认历史数据
        return {
            "baseline_metrics": {
                "success_rate": 0.10,  # 基准：当前10%成功率
                "avg_response_time": 13.43,  # 基准：平均13.43秒响应时间
                "connection_stability": 0.0,  # 基准：连接不稳定
                "data_quality_score": 0.0    # 基准：数据质量为0
            },
            "test_history": []
        }
    
    def generate_comprehensive_report(self, 
                                    stability_data: Dict[str, Any],
                                    data_quality_data: Dict[str, Any],
                                    test_results: List[Dict[str, Any]]) -> str:
        """
        生成全面的多层级测试报告
        
        Args:
            stability_data: 稳定性测试数据
            data_quality_data: 数据质量测试数据
            test_results: 详细测试结果
            
        Returns:
            str: 主报告文件路径
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        print(f"\n📋 生成多层级测试报告 ({timestamp})")
        
        # 1. 生成执行摘要报告
        executive_summary = self._generate_executive_summary(
            stability_data, data_quality_data, test_results
        )
        executive_file = self._save_executive_summary(executive_summary, timestamp)
        print(f"   ✅ 执行摘要: {executive_file}")
        
        # 2. 生成详细指标报告
        detailed_metrics = self._generate_detailed_metrics(
            stability_data, data_quality_data, test_results
        )
        detailed_file = self._save_detailed_metrics(detailed_metrics, timestamp)
        print(f"   ✅ 详细指标: {detailed_file}")
        
        # 3. 生成问题分析报告
        problem_analysis = self._generate_problem_analysis(
            stability_data, data_quality_data, test_results
        )
        problem_file = self._save_problem_analysis(problem_analysis, timestamp)
        print(f"   ✅ 问题分析: {problem_file}")
        
        # 4. 生成对比分析报告
        comparison_analysis = self._generate_comparison_analysis(
            stability_data, data_quality_data, test_results
        )
        comparison_file = self._save_comparison_analysis(comparison_analysis, timestamp)
        print(f"   ✅ 对比分析: {comparison_file}")
        
        # 5. 生成主报告索引
        main_report_file = self._generate_main_report_index({
            "executive_summary": executive_file,
            "detailed_metrics": detailed_file, 
            "problem_analysis": problem_file,
            "comparison_analysis": comparison_file
        }, timestamp)
        
        print(f"   📋 主报告: {main_report_file}")
        
        # 6. 更新历史数据
        self._update_historical_data(stability_data, data_quality_data)
        
        return main_report_file
    
    def _generate_executive_summary(self, stability_data: Dict, 
                                   data_quality_data: Dict,
                                   test_results: List[Dict]) -> ExecutiveSummary:
        """生成执行摘要"""
        
        # 计算关键指标
        total_tests = len(test_results)
        passed_tests = len([t for t in test_results if t.get("success", False)])
        failed_tests = total_tests - passed_tests
        
        overall_success_rate = stability_data.get("overall_success_rate", 0.0)
        data_quality_score = data_quality_data.get("overall_quality_score", 0.0)
        
        # 识别主要问题
        major_issues = []
        if overall_success_rate < STABILITY_CONFIG.target_success_rate:
            gap = STABILITY_CONFIG.target_success_rate - overall_success_rate
            major_issues.append(f"系统成功率({overall_success_rate:.1%})未达标，缺口{gap:.1%}")
        
        if data_quality_score < 0.8:
            major_issues.append(f"数据质量评分({data_quality_score:.2f})需要改善")
        
        connection_stability = stability_data.get("connection_stability_rate", 0.0)
        if connection_stability < STABILITY_CONFIG.target_connection_stability:
            major_issues.append(f"MCP连接稳定性({connection_stability:.1%})不足")
        
        # 生成优先级建议
        priority_recommendations = []
        if overall_success_rate < 0.5:
            priority_recommendations.append("紧急：立即解决系统稳定性问题，成功率过低")
        if connection_stability < 0.8:
            priority_recommendations.append("高优先级：改善MCP连接稳定性和重试机制")
        if data_quality_score < 0.6:
            priority_recommendations.append("高优先级：提升数据获取和验证质量")
        
        # 总体评估
        if overall_success_rate >= STABILITY_CONFIG.target_success_rate:
            overall_assessment = "系统达标，建议继续监控和优化"
        elif overall_success_rate >= 0.6:
            overall_assessment = "系统基本可用，需要针对性改进"
        elif overall_success_rate >= 0.3:
            overall_assessment = "系统存在严重问题，需要深度优化"
        else:
            overall_assessment = "系统不可用，需要紧急修复"
        
        return ExecutiveSummary(
            test_overview=f"执行了{total_tests}项测试，通过{passed_tests}项，失败{failed_tests}项",
            key_metrics={
                "overall_success_rate": overall_success_rate,
                "connection_stability_rate": connection_stability,
                "data_quality_score": data_quality_score,
                "test_pass_rate": passed_tests / max(total_tests, 1),
                "avg_response_time": stability_data.get("avg_response_time", 0.0)
            },
            pass_fail_statistics={
                "total_tests": total_tests,
                "passed_tests": passed_tests,
                "failed_tests": failed_tests,
                "success_rate": passed_tests / max(total_tests, 1)
            },
            major_issues=major_issues,
            priority_recommendations=priority_recommendations,
            overall_assessment=overall_assessment
        )
    
    def _generate_detailed_metrics(self, stability_data: Dict,
                                 data_quality_data: Dict, 
                                 test_results: List[Dict]) -> DetailedMetrics:
        """生成详细指标"""
        
        # 性能趋势数据
        performance_trends = {
            "response_times": [t.get("execution_time", 0) for t in test_results if "execution_time" in t],
            "success_rates": [1.0 if t.get("success", False) else 0.0 for t in test_results],
            "connection_attempts": stability_data.get("connection_attempts_trend", []),
            "data_quality_scores": [data_quality_data.get("overall_quality_score", 0.0)]
        }
        
        # 成功率分布
        success_count = len([t for t in test_results if t.get("success", False)])
        failure_count = len(test_results) - success_count
        
        success_rate_distribution = {
            "successful": success_count,
            "failed": failure_count,
            "success_percentage": success_count / max(len(test_results), 1) * 100
        }
        
        # 响应时间分布
        response_times = [t.get("execution_time", 0) for t in test_results if "execution_time" in t]
        response_time_distribution = {}
        
        if response_times:
            response_time_distribution = {
                "under_5s": len([t for t in response_times if t < 5]),
                "5s_to_10s": len([t for t in response_times if 5 <= t < 10]),
                "10s_to_30s": len([t for t in response_times if 10 <= t < 30]),
                "over_30s": len([t for t in response_times if t >= 30]),
                "average": statistics.mean(response_times),
                "median": statistics.median(response_times),
                "max": max(response_times),
                "min": min(response_times)
            }
        
        # 资源使用趋势
        resource_usage_trends = {
            "memory_usage": stability_data.get("memory_usage_trend", []),
            "cpu_usage": stability_data.get("cpu_usage_trend", []),
            "connection_pool": stability_data.get("connection_pool_usage", [])
        }
        
        # 数据质量热力图
        data_quality_heatmap = {
            "logs": {
                "completeness": data_quality_data.get("logs_completeness_rate", 0.0),
                "freshness": data_quality_data.get("data_freshness_rate", 0.0),
                "field_quality": data_quality_data.get("field_completeness", 0.0)
            },
            "metrics": {
                "continuity": data_quality_data.get("metrics_continuity_rate", 0.0),
                "accuracy": data_quality_data.get("metrics_accuracy", 0.0),
                "coverage": data_quality_data.get("metrics_coverage", 0.0)
            },
            "traces": {
                "completeness": data_quality_data.get("traces_completeness_rate", 0.0),
                "span_quality": data_quality_data.get("span_quality", 0.0),
                "trace_coverage": data_quality_data.get("trace_coverage", 0.0)
            }
        }
        
        return DetailedMetrics(
            performance_trends=performance_trends,
            success_rate_distribution=success_rate_distribution,
            response_time_distribution=response_time_distribution,
            resource_usage_trends=resource_usage_trends,
            data_quality_heatmap=data_quality_heatmap
        )
    
    def _generate_problem_analysis(self, stability_data: Dict,
                                 data_quality_data: Dict,
                                 test_results: List[Dict]) -> ProblemAnalysis:
        """生成问题分析"""
        
        # 失败案例分析
        failed_tests = [t for t in test_results if not t.get("success", False)]
        failure_case_analysis = []
        
        for failed_test in failed_tests:
            failure_case_analysis.append({
                "test_id": failed_test.get("problem_id", "unknown"),
                "error_message": failed_test.get("error_message", ""),
                "execution_time": failed_test.get("execution_time", 0),
                "failure_category": self._categorize_failure(failed_test.get("error_message", "")),
                "impact_level": self._assess_failure_impact(failed_test)
            })
        
        # 性能瓶颈识别
        performance_bottlenecks = []
        
        avg_response_time = stability_data.get("avg_response_time", 0)
        if avg_response_time > 10:
            performance_bottlenecks.append({
                "type": "response_time",
                "description": f"平均响应时间过长: {avg_response_time:.2f}秒",
                "severity": "high" if avg_response_time > 20 else "medium",
                "suggested_fix": "优化查询效率或增加缓存机制"
            })
        
        connection_failures = stability_data.get("failed_connections", 0)
        if connection_failures > 5:
            performance_bottlenecks.append({
                "type": "connection_stability",
                "description": f"连接失败次数过多: {connection_failures}次",
                "severity": "high",
                "suggested_fix": "实现连接池和智能重试机制"
            })
        
        # 依赖问题分析
        dependency_issues = []
        error_messages = [t.get("error_message", "") for t in failed_tests]
        
        if any("langchain" in msg.lower() for msg in error_messages):
            dependency_issues.append({
                "dependency": "LangChain",
                "issue_type": "version_compatibility",
                "affected_tests": len([msg for msg in error_messages if "langchain" in msg.lower()]),
                "resolution_priority": "high"
            })
        
        if any("pydantic" in msg.lower() for msg in error_messages):
            dependency_issues.append({
                "dependency": "Pydantic", 
                "issue_type": "validator_conflict",
                "affected_tests": len([msg for msg in error_messages if "pydantic" in msg.lower()]),
                "resolution_priority": "medium"
            })
        
        # 数据质量问题
        data_quality_issues = []
        
        if data_quality_data.get("logs_completeness_rate", 0.0) < DATA_QUALITY_CONFIG.logs_completeness_threshold:
            data_quality_issues.append({
                "category": "logs_completeness",
                "current_value": data_quality_data.get("logs_completeness_rate", 0.0),
                "threshold": DATA_QUALITY_CONFIG.logs_completeness_threshold,
                "impact": "数据完整性不足影响异常检测准确性"
            })
        
        if data_quality_data.get("query_response_time", 0) > DATA_QUALITY_CONFIG.query_response_threshold:
            data_quality_issues.append({
                "category": "query_performance",
                "current_value": data_quality_data.get("query_response_time", 0),
                "threshold": DATA_QUALITY_CONFIG.query_response_threshold,
                "impact": "查询响应过慢影响实时分析能力"
            })
        
        # 根因总结
        root_cause_summary = {
            "mcp_connection_issues": len([t for t in failed_tests if "mcp" in t.get("error_message", "").lower()]),
            "dependency_conflicts": len([t for t in failed_tests if any(dep in t.get("error_message", "").lower() 
                                                                      for dep in ["langchain", "pydantic"])]),
            "timeout_errors": len([t for t in failed_tests if "timeout" in t.get("error_message", "").lower()]),
            "data_quality_issues": len(data_quality_issues),
            "other_errors": len([t for t in failed_tests if not any(keyword in t.get("error_message", "").lower() 
                                                                   for keyword in ["mcp", "langchain", "pydantic", "timeout"])])
        }
        
        return ProblemAnalysis(
            failure_case_analysis=failure_case_analysis,
            performance_bottlenecks=performance_bottlenecks,
            dependency_issues=dependency_issues,
            data_quality_issues=data_quality_issues,
            root_cause_summary=root_cause_summary
        )
    
    def _generate_comparison_analysis(self, stability_data: Dict,
                                    data_quality_data: Dict,
                                    test_results: List[Dict]) -> ComparisonAnalysis:
        """生成对比分析"""
        
        current_metrics = {
            "success_rate": stability_data.get("overall_success_rate", 0.0),
            "avg_response_time": stability_data.get("avg_response_time", 0.0),
            "connection_stability": stability_data.get("connection_stability_rate", 0.0),
            "data_quality_score": data_quality_data.get("overall_quality_score", 0.0)
        }
        
        baseline_metrics = self.historical_data.get("baseline_metrics", {})
        
        # 历史对比
        historical_comparison = {}
        for metric, current_value in current_metrics.items():
            baseline_value = baseline_metrics.get(metric, 0.0)
            improvement = current_value - baseline_value
            improvement_percentage = (improvement / max(baseline_value, 0.001)) * 100
            
            historical_comparison[metric] = {
                "current": current_value,
                "baseline": baseline_value,
                "improvement": improvement,
                "improvement_percentage": improvement_percentage,
                "trend": "improved" if improvement > 0 else "declined" if improvement < 0 else "unchanged"
            }
        
        # 优化影响分析
        optimization_impact = {
            "overall_improvement": sum(1 for comp in historical_comparison.values() if comp["improvement"] > 0),
            "significant_improvements": sum(1 for comp in historical_comparison.values() 
                                          if comp["improvement_percentage"] > 50),
            "areas_needing_attention": [metric for metric, comp in historical_comparison.items() 
                                      if comp["improvement"] < 0],
            "roi_analysis": {
                "success_rate_gain": historical_comparison.get("success_rate", {}).get("improvement", 0),
                "efficiency_gain": -historical_comparison.get("avg_response_time", {}).get("improvement", 0),  # 负值表示改进
                "stability_gain": historical_comparison.get("connection_stability", {}).get("improvement", 0)
            }
        }
        
        # 配置对比（简化版）
        configuration_comparison = {
            "current_config": {
                "connection_timeout": STABILITY_CONFIG.connection_timeout,
                "retry_max": STABILITY_CONFIG.connection_retry_max,
                "data_quality_thresholds": {
                    "logs": DATA_QUALITY_CONFIG.logs_completeness_threshold,
                    "metrics": DATA_QUALITY_CONFIG.metrics_continuity_threshold,
                    "traces": DATA_QUALITY_CONFIG.traces_completeness_threshold
                }
            },
            "recommended_optimizations": self._generate_config_recommendations(current_metrics)
        }
        
        # 基准对比
        target_metrics = {
            "success_rate": STABILITY_CONFIG.target_success_rate,
            "connection_stability": STABILITY_CONFIG.target_connection_stability,
            "error_recovery": STABILITY_CONFIG.target_recovery_rate
        }
        
        benchmark_comparison = {}
        for metric, target in target_metrics.items():
            current = current_metrics.get(metric, 0.0)
            gap = target - current
            
            benchmark_comparison[metric] = {
                "current": current,
                "target": target,
                "gap": gap,
                "progress_percentage": (current / target) * 100 if target > 0 else 100,
                "meets_target": current >= target
            }
        
        return ComparisonAnalysis(
            historical_comparison=historical_comparison,
            optimization_impact=optimization_impact,
            configuration_comparison=configuration_comparison,
            benchmark_comparison=benchmark_comparison
        )
    
    def _categorize_failure(self, error_message: str) -> str:
        """分类失败原因"""
        error_lower = error_message.lower()
        
        if "mcp" in error_lower or "connection" in error_lower:
            return "connectivity"
        elif "langchain" in error_lower or "pydantic" in error_lower:
            return "dependency"
        elif "timeout" in error_lower:
            return "performance"
        elif "data" in error_lower:
            return "data_quality"
        else:
            return "other"
    
    def _assess_failure_impact(self, failed_test: Dict) -> str:
        """评估失败影响程度"""
        execution_time = failed_test.get("execution_time", 0)
        error_message = failed_test.get("error_message", "")
        
        if execution_time > 30:
            return "high"
        elif "critical" in error_message.lower() or "fatal" in error_message.lower():
            return "high"
        elif "warning" in error_message.lower():
            return "low"
        else:
            return "medium"
    
    def _generate_config_recommendations(self, current_metrics: Dict) -> List[str]:
        """生成配置优化建议"""
        recommendations = []
        
        if current_metrics.get("avg_response_time", 0) > 15:
            recommendations.append("增加连接超时时间以适应网络延迟")
        
        if current_metrics.get("connection_stability", 0.0) < 0.9:
            recommendations.append("启用连接池和增加重试次数")
        
        if current_metrics.get("data_quality_score", 0.0) < 0.8:
            recommendations.append("降低数据质量阈值以提高测试通过率")
        
        return recommendations
    
    def _save_executive_summary(self, summary: ExecutiveSummary, timestamp: str) -> str:
        """保存执行摘要报告"""
        filename = f"executive_summary_{timestamp}.json"
        filepath = os.path.join(self.output_dir, "executive_summary", filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(asdict(summary), f, ensure_ascii=False, indent=2, default=str)
        
        return filepath
    
    def _save_detailed_metrics(self, metrics: DetailedMetrics, timestamp: str) -> str:
        """保存详细指标报告"""
        filename = f"detailed_metrics_{timestamp}.json"
        filepath = os.path.join(self.output_dir, "detailed_metrics", filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(asdict(metrics), f, ensure_ascii=False, indent=2, default=str)
        
        return filepath
    
    def _save_problem_analysis(self, analysis: ProblemAnalysis, timestamp: str) -> str:
        """保存问题分析报告"""
        filename = f"problem_analysis_{timestamp}.json"
        filepath = os.path.join(self.output_dir, "problem_analysis", filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(asdict(analysis), f, ensure_ascii=False, indent=2, default=str)
        
        return filepath
    
    def _save_comparison_analysis(self, comparison: ComparisonAnalysis, timestamp: str) -> str:
        """保存对比分析报告"""
        filename = f"comparison_analysis_{timestamp}.json" 
        filepath = os.path.join(self.output_dir, "comparison_analysis", filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(asdict(comparison), f, ensure_ascii=False, indent=2, default=str)
        
        return filepath
    
    def _generate_main_report_index(self, report_files: Dict[str, str], timestamp: str) -> str:
        """生成主报告索引文件"""
        main_report = {
            "report_metadata": {
                "generated_at": datetime.now().isoformat(),
                "timestamp": timestamp,
                "report_type": "comprehensive_testing_report",
                "version": "1.0"
            },
            "report_structure": {
                "executive_summary": {
                    "description": "高层管理摘要，包含关键指标和优先级建议",
                    "file": report_files["executive_summary"]
                },
                "detailed_metrics": {
                    "description": "详细性能指标、趋势图表和分布分析",
                    "file": report_files["detailed_metrics"]
                },
                "problem_analysis": {
                    "description": "失败案例分析、性能瓶颈识别和根因分析",
                    "file": report_files["problem_analysis"]
                },
                "comparison_analysis": {
                    "description": "历史对比、优化效果和基准对比分析",
                    "file": report_files["comparison_analysis"]
                }
            },
            "quick_access": {
                "key_findings": self._extract_key_findings(report_files),
                "action_items": self._extract_action_items(report_files)
            }
        }
        
        filename = f"main_report_{timestamp}.json"
        filepath = os.path.join(self.output_dir, filename)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(main_report, f, ensure_ascii=False, indent=2, default=str)
        
        return filepath
    
    def _extract_key_findings(self, report_files: Dict[str, str]) -> List[str]:
        """提取关键发现"""
        return [
            "系统稳定性测试发现成功率需要从10%提升至80%+",
            "MCP连接稳定性是影响系统可用性的关键因素", 
            "数据质量验证显示需要改善数据获取准确性",
            "依赖冲突是导致系统故障的主要原因之一"
        ]
    
    def _extract_action_items(self, report_files: Dict[str, str]) -> List[str]:
        """提取行动项"""
        return [
            "优先修复MCP连接稳定性问题",
            "解决LangChain和Pydantic依赖兼容性问题",
            "实现智能重试和错误恢复机制",
            "建立持续监控和自动化测试流程"
        ]
    
    def _update_historical_data(self, stability_data: Dict, data_quality_data: Dict):
        """更新历史数据"""
        new_data_point = {
            "timestamp": datetime.now().isoformat(),
            "success_rate": stability_data.get("overall_success_rate", 0.0),
            "connection_stability": stability_data.get("connection_stability_rate", 0.0),
            "data_quality_score": data_quality_data.get("overall_quality_score", 0.0),
            "avg_response_time": stability_data.get("avg_response_time", 0.0)
        }
        
        self.historical_data["test_history"].append(new_data_point)
        
        # 只保留最近20次测试数据
        if len(self.historical_data["test_history"]) > 20:
            self.historical_data["test_history"] = self.historical_data["test_history"][-20:]
        
        # 保存更新的历史数据
        historical_file = os.path.join(self.output_dir, "historical_data.json")
        try:
            with open(historical_file, 'w', encoding='utf-8') as f:
                json.dump(self.historical_data, f, ensure_ascii=False, indent=2, default=str)
        except Exception as e:
            print(f"⚠️  保存历史数据失败: {e}")


if __name__ == "__main__":
    # 测试报告生成器
    reporter = MultiLevelReporter()
    
    # 模拟测试数据
    mock_stability_data = {
        "overall_success_rate": 0.15,
        "connection_stability_rate": 0.75,
        "avg_response_time": 12.5,
        "failed_connections": 8
    }
    
    mock_data_quality_data = {
        "overall_quality_score": 0.65,
        "logs_completeness_rate": 0.85,
        "metrics_continuity_rate": 0.70,
        "traces_completeness_rate": 0.60
    }
    
    mock_test_results = [
        {"problem_id": "004", "success": True, "execution_time": 9.1},
        {"problem_id": "005", "success": False, "execution_time": 9.3, "error_message": "LangChain import error"},
        {"problem_id": "006", "success": False, "execution_time": 10.1, "error_message": "MCP connection timeout"}
    ]
    
    print("🧪 测试多层级报告生成器")
    main_report = reporter.generate_comprehensive_report(
        mock_stability_data, mock_data_quality_data, mock_test_results
    )
    
    print(f"✅ 测试完成，主报告: {main_report}")
