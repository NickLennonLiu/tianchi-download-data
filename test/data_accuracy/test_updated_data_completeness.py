#!/usr/bin/env python
"""
更新版本的数据完整性和准确性测试
基于调试好的三个agents (log_agent, metric_agent, trace_agent) 重新评估
"""

import sys
import os
import asyncio
import time
import json
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass

# 添加项目路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(project_root)

from src.agents.log_agent import MinimalLogAgent
from src.agents.metric_agent import MinimalMetricAgent
from src.agents.trace_agent import MinimalTraceAgent
from src.utils.evidence_chain import EvidenceChain

@dataclass
class AgentDataQuality:
    """Agent数据质量评估结果"""
    agent_name: str
    problem_id: str
    time_range: str
    
    # 基础指标
    success: bool
    execution_time: float
    error_message: str = ""
    
    # 数据数量指标
    total_data_points: int = 0
    unique_services: int = 0
    
    # 质量评分
    data_completeness_score: float = 0.0
    data_accuracy_score: float = 0.0
    overall_quality_score: float = 0.0
    
    # 具体数据
    raw_result: Dict[str, Any] = None

@dataclass 
class ComprehensiveTestResult:
    """综合测试结果"""
    timestamp: str
    total_problems_tested: int
    total_test_duration: float
    
    # 各agent结果
    log_agent_results: List[AgentDataQuality]
    metric_agent_results: List[AgentDataQuality] 
    trace_agent_results: List[AgentDataQuality]
    
    # 总体统计
    overall_success_rate: float
    average_data_completeness: float
    average_data_accuracy: float


class UpdatedDataCompletenessValidator:
    """更新版数据完整性验证器"""
    
    def __init__(self, debug: bool = True):
        self.debug = debug
        
        # 初始化agents
        try:
            self.log_agent = MinimalLogAgent(debug=debug)
            print("✅ LogAgent初始化成功")
        except Exception as e:
            print(f"❌ LogAgent初始化失败: {e}")
            self.log_agent = None
            
        try:
            self.metric_agent = MinimalMetricAgent(debug=debug)
            print("✅ MetricAgent初始化成功")
        except Exception as e:
            print(f"❌ MetricAgent初始化失败: {e}")
            self.metric_agent = None
            
        try:
            self.trace_agent = MinimalTraceAgent(debug=debug)
            print("✅ TraceAgent初始化成功")
        except Exception as e:
            print(f"❌ TraceAgent初始化失败: {e}")
            self.trace_agent = None
        
        # 测试用例
        self.test_problems = [
            ("问题004", "2025-08-28 20:45:02", "2025-08-28 20:50:02"),
            ("问题005", "2025-08-28 16:14:30", "2025-08-28 16:19:30"),
            ("问题006", "2025-08-28 16:56:20", "2025-08-28 17:01:20"),
        ]
        
        print(f"🧪 数据完整性验证器初始化完成")
        print(f"   📊 测试问题数量: {len(self.test_problems)}")
        print(f"   🎯 评估目标: 数据完整性、准确性、服务覆盖")
    
    def test_log_agent_data_quality(self, problem_id: str, start_time: datetime, end_time: datetime) -> AgentDataQuality:
        """测试LogAgent数据质量"""
        print(f"\n📝 测试LogAgent - {problem_id}")
        
        if not self.log_agent:
            return AgentDataQuality(
                agent_name="LogAgent",
                problem_id=problem_id,
                time_range=f"{start_time} ~ {end_time}",
                success=False,
                execution_time=0.0,
                error_message="Agent未初始化"
            )
        
        try:
            evidence_chain = EvidenceChain(start_time, end_time)
            
            start_exec = time.time()
            result = self.log_agent.analyze(evidence_chain)
            execution_time = time.time() - start_exec
            
            # 提取数据质量指标
            summary = result.get('summary', {})
            total_logs = summary.get('total_logs', 0)
            unique_services = summary.get('unique_services', 0)
            parsing_success_rate = summary.get('parsing_success_rate', 0.0)
            
            services = result.get('services', [])
            sample_logs = result.get('sample_logs', [])
            
            # 数据完整性评分 (基于日志数量和服务覆盖)
            completeness_score = min(1.0, total_logs / 20) * 0.6 + min(1.0, unique_services / 2) * 0.4
            
            # 数据准确性评分 (基于解析成功率和服务识别)
            accuracy_score = (parsing_success_rate / 100.0) * 0.7 + (1.0 if unique_services > 0 else 0.0) * 0.3
            
            # 总体质量评分
            overall_score = (completeness_score + accuracy_score) / 2
            
            print(f"   📊 日志总数: {total_logs}")
            print(f"   🏷️  服务数量: {unique_services}")
            print(f"   📋 解析成功率: {parsing_success_rate:.1f}%")
            print(f"   🎯 完整性评分: {completeness_score:.2f}")
            print(f"   ✅ 准确性评分: {accuracy_score:.2f}")
            print(f"   🏆 总体评分: {overall_score:.2f}")
            
            return AgentDataQuality(
                agent_name="LogAgent",
                problem_id=problem_id,
                time_range=f"{start_time} ~ {end_time}",
                success=total_logs > 0,
                execution_time=execution_time,
                total_data_points=total_logs,
                unique_services=unique_services,
                data_completeness_score=completeness_score,
                data_accuracy_score=accuracy_score,
                overall_quality_score=overall_score,
                raw_result=result
            )
            
        except Exception as e:
            print(f"   ❌ LogAgent测试失败: {e}")
            return AgentDataQuality(
                agent_name="LogAgent", 
                problem_id=problem_id,
                time_range=f"{start_time} ~ {end_time}",
                success=False,
                execution_time=0.0,
                error_message=str(e)
            )
    
    def test_metric_agent_data_quality(self, problem_id: str, start_time: datetime, end_time: datetime) -> AgentDataQuality:
        """测试MetricAgent数据质量"""
        print(f"\n📊 测试MetricAgent - {problem_id}")
        
        if not self.metric_agent:
            return AgentDataQuality(
                agent_name="MetricAgent",
                problem_id=problem_id,
                time_range=f"{start_time} ~ {end_time}",
                success=False,
                execution_time=0.0,
                error_message="Agent未初始化"
            )
        
        try:
            evidence_chain = EvidenceChain(start_time, end_time)
            
            start_exec = time.time()
            result = self.metric_agent.analyze(evidence_chain)
            execution_time = time.time() - start_exec
            
            # 提取数据质量指标
            k8s_count = result.get('k8s_metrics_count', 0)
            apm_count = result.get('apm_metrics_count', 0) 
            services_monitored = result.get('services_monitored', 0)
            
            total_metrics = k8s_count + apm_count
            
            # 数据完整性评分 (基于指标数量和服务覆盖)
            completeness_score = min(1.0, total_metrics / 10) * 0.7 + min(1.0, services_monitored / 5) * 0.3
            
            # 数据准确性评分 (基于K8s和APM指标平衡性)
            k8s_coverage = 1.0 if k8s_count > 0 else 0.0
            apm_coverage = 1.0 if apm_count > 0 else 0.0
            accuracy_score = (k8s_coverage + apm_coverage) / 2
            
            # 总体质量评分
            overall_score = (completeness_score + accuracy_score) / 2
            
            print(f"   📈 K8s指标数: {k8s_count}")
            print(f"   📊 APM指标数: {apm_count}")
            print(f"   🏷️  监控服务数: {services_monitored}")
            print(f"   🎯 完整性评分: {completeness_score:.2f}")
            print(f"   ✅ 准确性评分: {accuracy_score:.2f}")
            print(f"   🏆 总体评分: {overall_score:.2f}")
            
            return AgentDataQuality(
                agent_name="MetricAgent",
                problem_id=problem_id,
                time_range=f"{start_time} ~ {end_time}",
                success=total_metrics > 0,
                execution_time=execution_time,
                total_data_points=total_metrics,
                unique_services=services_monitored,
                data_completeness_score=completeness_score,
                data_accuracy_score=accuracy_score,
                overall_quality_score=overall_score,
                raw_result=result
            )
            
        except Exception as e:
            print(f"   ❌ MetricAgent测试失败: {e}")
            return AgentDataQuality(
                agent_name="MetricAgent",
                problem_id=problem_id,
                time_range=f"{start_time} ~ {end_time}",
                success=False,
                execution_time=0.0,
                error_message=str(e)
            )
    
    def test_trace_agent_data_quality(self, problem_id: str, start_time: datetime, end_time: datetime) -> AgentDataQuality:
        """测试TraceAgent数据质量"""
        print(f"\n🔗 测试TraceAgent - {problem_id}")
        
        if not self.trace_agent:
            return AgentDataQuality(
                agent_name="TraceAgent",
                problem_id=problem_id,
                time_range=f"{start_time} ~ {end_time}",
                success=False,
                execution_time=0.0,
                error_message="Agent未初始化"
            )
        
        try:
            evidence_chain = EvidenceChain(start_time, end_time)
            
            start_exec = time.time()
            result = self.trace_agent.analyze(evidence_chain)
            execution_time = time.time() - start_exec
            
            # 提取数据质量指标
            span_count = result.get('span_count', 0)
            services = result.get('services', [])
            high_latency_count = result.get('high_latency_count', 0)
            avg_duration_ms = result.get('avg_duration_ms', 0.0)
            
            unique_services = len([s for s in services if s != 'unknown'])
            
            # 数据完整性评分 (基于span数量和服务覆盖)
            completeness_score = min(1.0, span_count / 5) * 0.6 + min(1.0, unique_services / 2) * 0.4
            
            # 数据准确性评分 (基于服务识别和延迟分析)
            service_coverage = 1.0 if unique_services > 0 else 0.0
            latency_analysis = 1.0 if avg_duration_ms > 0 else 0.0
            accuracy_score = service_coverage * 0.7 + latency_analysis * 0.3
            
            # 总体质量评分
            overall_score = (completeness_score + accuracy_score) / 2
            
            print(f"   🔗 Span总数: {span_count}")
            print(f"   🏷️  服务数量: {unique_services}")
            print(f"   ⚡ 高延迟Span: {high_latency_count}")
            print(f"   ⏱️  平均延迟: {avg_duration_ms:.2f}ms")
            print(f"   🎯 完整性评分: {completeness_score:.2f}")
            print(f"   ✅ 准确性评分: {accuracy_score:.2f}")
            print(f"   🏆 总体评分: {overall_score:.2f}")
            
            return AgentDataQuality(
                agent_name="TraceAgent",
                problem_id=problem_id,
                time_range=f"{start_time} ~ {end_time}",
                success=span_count > 0,
                execution_time=execution_time,
                total_data_points=span_count,
                unique_services=unique_services,
                data_completeness_score=completeness_score,
                data_accuracy_score=accuracy_score,
                overall_quality_score=overall_score,
                raw_result=result
            )
            
        except Exception as e:
            print(f"   ❌ TraceAgent测试失败: {e}")
            return AgentDataQuality(
                agent_name="TraceAgent",
                problem_id=problem_id,
                time_range=f"{start_time} ~ {end_time}",
                success=False,
                execution_time=0.0,
                error_message=str(e)
            )
    
    def run_comprehensive_test(self) -> ComprehensiveTestResult:
        """运行综合测试"""
        print("🚀 开始综合数据质量评估...")
        print("="*60)
        
        total_start_time = time.time()
        
        log_results = []
        metric_results = []
        trace_results = []
        
        for problem_id, start_time_str, end_time_str in self.test_problems:
            print(f"\n🎯 测试问题: {problem_id}")
            print(f"   📅 时间范围: {start_time_str} ~ {end_time_str}")
            
            start_time = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
            end_time = datetime.strptime(end_time_str, "%Y-%m-%d %H:%M:%S")
            
            # 测试各个agent
            log_results.append(self.test_log_agent_data_quality(problem_id, start_time, end_time))
            metric_results.append(self.test_metric_agent_data_quality(problem_id, start_time, end_time))
            trace_results.append(self.test_trace_agent_data_quality(problem_id, start_time, end_time))
        
        total_test_duration = time.time() - total_start_time
        
        # 计算总体统计
        all_results = log_results + metric_results + trace_results
        successful_tests = [r for r in all_results if r.success]
        
        overall_success_rate = len(successful_tests) / len(all_results) if all_results else 0.0
        
        completeness_scores = [r.data_completeness_score for r in successful_tests if r.data_completeness_score > 0]
        average_completeness = statistics.mean(completeness_scores) if completeness_scores else 0.0
        
        accuracy_scores = [r.data_accuracy_score for r in successful_tests if r.data_accuracy_score > 0]
        average_accuracy = statistics.mean(accuracy_scores) if accuracy_scores else 0.0
        
        result = ComprehensiveTestResult(
            timestamp=datetime.now().isoformat(),
            total_problems_tested=len(self.test_problems),
            total_test_duration=total_test_duration,
            log_agent_results=log_results,
            metric_agent_results=metric_results,
            trace_agent_results=trace_results,
            overall_success_rate=overall_success_rate,
            average_data_completeness=average_completeness,
            average_data_accuracy=average_accuracy
        )
        
        return result
    
    def generate_detailed_report(self, result: ComprehensiveTestResult) -> str:
        """生成详细报告"""
        report = []
        report.append("# 数据质量评估报告 (更新版)")
        report.append("="*60)
        report.append(f"**评估时间**: {result.timestamp}")
        report.append(f"**测试时长**: {result.total_test_duration:.2f}秒")
        report.append(f"**测试问题数**: {result.total_problems_tested}")
        report.append("")
        
        # 总体评估
        report.append("## 📊 总体评估")
        report.append(f"- **总体成功率**: {result.overall_success_rate:.1%}")
        report.append(f"- **平均数据完整性**: {result.average_data_completeness:.2f}/1.0")
        report.append(f"- **平均数据准确性**: {result.average_data_accuracy:.2f}/1.0")
        report.append("")
        
        # LogAgent详情
        report.append("## 📝 LogAgent 详细结果")
        for r in result.log_agent_results:
            status = "✅ 成功" if r.success else "❌ 失败"
            report.append(f"### {r.problem_id} - {status}")
            report.append(f"- 执行时间: {r.execution_time:.2f}秒")
            report.append(f"- 数据点数量: {r.total_data_points}")
            report.append(f"- 服务数量: {r.unique_services}")
            report.append(f"- 完整性评分: {r.data_completeness_score:.2f}")
            report.append(f"- 准确性评分: {r.data_accuracy_score:.2f}")
            report.append(f"- 总体评分: {r.overall_quality_score:.2f}")
            if r.error_message:
                report.append(f"- 错误信息: {r.error_message}")
            report.append("")
        
        # MetricAgent详情
        report.append("## 📊 MetricAgent 详细结果")
        for r in result.metric_agent_results:
            status = "✅ 成功" if r.success else "❌ 失败"
            report.append(f"### {r.problem_id} - {status}")
            report.append(f"- 执行时间: {r.execution_time:.2f}秒")
            report.append(f"- 指标数量: {r.total_data_points}")
            report.append(f"- 监控服务数: {r.unique_services}")
            report.append(f"- 完整性评分: {r.data_completeness_score:.2f}")
            report.append(f"- 准确性评分: {r.data_accuracy_score:.2f}")
            report.append(f"- 总体评分: {r.overall_quality_score:.2f}")
            if r.error_message:
                report.append(f"- 错误信息: {r.error_message}")
            report.append("")
        
        # TraceAgent详情
        report.append("## 🔗 TraceAgent 详细结果")
        for r in result.trace_agent_results:
            status = "✅ 成功" if r.success else "❌ 失败"
            report.append(f"### {r.problem_id} - {status}")
            report.append(f"- 执行时间: {r.execution_time:.2f}秒")
            report.append(f"- Span数量: {r.total_data_points}")
            report.append(f"- 服务数量: {r.unique_services}")
            report.append(f"- 完整性评分: {r.data_completeness_score:.2f}")
            report.append(f"- 准确性评分: {r.data_accuracy_score:.2f}")
            report.append(f"- 总体评分: {r.overall_quality_score:.2f}")
            if r.error_message:
                report.append(f"- 错误信息: {r.error_message}")
            report.append("")
        
        # 改进建议
        report.append("## 💡 改进建议")
        if result.overall_success_rate < 0.8:
            report.append("- ⚠️ 总体成功率偏低，需要检查MCP连接和数据获取稳定性")
        if result.average_data_completeness < 0.7:
            report.append("- ⚠️ 数据完整性偏低，建议增加数据源或扩大查询范围")
        if result.average_data_accuracy < 0.7:
            report.append("- ⚠️ 数据准确性偏低，建议优化数据解析和验证逻辑")
        
        report.append("")
        report.append("---")
        report.append("*评估完成* 🎉")
        
        return "\n".join(report)


def main():
    """主函数"""
    print("🧪 启动更新版数据完整性评估")
    print("="*60)
    
    validator = UpdatedDataCompletenessValidator(debug=True)
    
    # 运行综合测试
    result = validator.run_comprehensive_test()
    
    # 生成和保存报告
    report_content = validator.generate_detailed_report(result)
    
    # 保存报告
    report_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_filename = f"updated_data_quality_report_{report_timestamp}.md"
    report_path = os.path.join(project_root, "test", "reports", report_filename)
    
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    # 同时保存JSON格式的详细数据
    json_filename = f"updated_data_quality_data_{report_timestamp}.json"
    json_path = os.path.join(project_root, "test", "reports", json_filename)
    
    # 转换为JSON可序列化的格式
    json_data = {
        'timestamp': result.timestamp,
        'total_problems_tested': result.total_problems_tested,
        'total_test_duration': result.total_test_duration,
        'overall_success_rate': result.overall_success_rate,
        'average_data_completeness': result.average_data_completeness,
        'average_data_accuracy': result.average_data_accuracy,
        'log_agent_results': [
            {
                'agent_name': r.agent_name,
                'problem_id': r.problem_id,
                'success': r.success,
                'execution_time': r.execution_time,
                'total_data_points': r.total_data_points,
                'unique_services': r.unique_services,
                'data_completeness_score': r.data_completeness_score,
                'data_accuracy_score': r.data_accuracy_score,
                'overall_quality_score': r.overall_quality_score,
                'error_message': r.error_message
            }
            for r in result.log_agent_results
        ],
        'metric_agent_results': [
            {
                'agent_name': r.agent_name,
                'problem_id': r.problem_id,
                'success': r.success,
                'execution_time': r.execution_time,
                'total_data_points': r.total_data_points,
                'unique_services': r.unique_services,
                'data_completeness_score': r.data_completeness_score,
                'data_accuracy_score': r.data_accuracy_score,
                'overall_quality_score': r.overall_quality_score,
                'error_message': r.error_message
            }
            for r in result.metric_agent_results
        ],
        'trace_agent_results': [
            {
                'agent_name': r.agent_name,
                'problem_id': r.problem_id,
                'success': r.success,
                'execution_time': r.execution_time,
                'total_data_points': r.total_data_points,
                'unique_services': r.unique_services,
                'data_completeness_score': r.data_completeness_score,
                'data_accuracy_score': r.data_accuracy_score,
                'overall_quality_score': r.overall_quality_score,
                'error_message': r.error_message
            }
            for r in result.trace_agent_results
        ]
    }
    
    with open(json_path, 'w', encoding='utf-8') as f:
        json.dump(json_data, f, ensure_ascii=False, indent=2)
    
    # 输出摘要
    print("\n" + "="*60)
    print("🎉 数据质量评估完成！")
    print(f"📊 总体成功率: {result.overall_success_rate:.1%}")
    print(f"📈 平均数据完整性: {result.average_data_completeness:.2f}/1.0")
    print(f"✅ 平均数据准确性: {result.average_data_accuracy:.2f}/1.0")
    print(f"📄 报告保存至: {report_path}")
    print(f"📋 数据保存至: {json_path}")


if __name__ == "__main__":
    main()
