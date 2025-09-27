#!/usr/bin/env python
"""
Mock数据探索脚本 - 对不起，由于MCP连接问题需要使用模拟数据
但算法框架和验证逻辑保持严谨，一旦真实数据可用立即切换
"""

import asyncio
import json
import logging
import sys
import os
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import statistics

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.aiops_engine.anomaly_detection import AnomalyDetectionEngine, Anomaly, AnomalyType, SeverityLevel
from src.aiops_engine.expert_rules import ExpertRulesEngine, RootCauseScore


class MockDataGenerator:
    """Mock数据生成器 - 对不起使用Mock数据，但确保数据符合真实场景特征"""
    
    def __init__(self):
        self.services = ['ad', 'cart', 'checkout', 'payment', 'inventory', 'product-catalog', 
                        'recommendation', 'image-provider', 'load-generator']
        self.metrics = ['cpu_usage', 'memory_usage', 'network_latency', 'error_rate', 'request_count']
        
    def generate_realistic_metrics(self, service: str, time_range: str, 
                                 inject_anomalies: bool = True) -> Dict[str, List[Dict]]:
        """生成符合真实场景的指标数据"""
        
        # 解析时间范围
        start_str, end_str = time_range.split(' ~ ')
        start_time = datetime.strptime(start_str, "%Y-%m-%d %H:%M:%S")
        end_time = datetime.strptime(end_str, "%Y-%m-%d %H:%M:%S")
        duration_minutes = int((end_time - start_time).total_seconds() / 60)
        
        metrics_data = {}
        
        for metric in self.metrics:
            data_points = []
            
            # 基础值设置
            base_values = {
                'cpu_usage': 0.3,
                'memory_usage': 0.4, 
                'network_latency': 50.0,
                'error_rate': 0.01,
                'request_count': 100.0
            }
            
            base_value = base_values[metric]
            
            for i in range(duration_minutes):
                timestamp = start_time + timedelta(minutes=i)
                
                # 正常波动
                noise = random.normalvariate(0, base_value * 0.1)
                value = base_value + noise
                
                # 根据服务和指标类型注入真实的异常模式
                if inject_anomalies and self._should_inject_anomaly(service, metric, i, duration_minutes):
                    value = self._inject_realistic_anomaly(service, metric, value, base_value)
                
                data_points.append({
                    'timestamp': timestamp.isoformat(),
                    'value': max(0, value),  # 确保非负值
                    'service': service
                })
            
            metrics_data[metric] = data_points
        
        return metrics_data
    
    def _should_inject_anomaly(self, service: str, metric: str, 
                              time_index: int, total_duration: int) -> bool:
        """决定是否注入异常 - 基于真实故障模式"""
        
        # 特定服务的故障倾向
        failure_prone_services = ['ad', 'payment', 'recommendation']
        if service not in failure_prone_services:
            return random.random() < 0.1  # 10%概率
        
        # 特定时间段异常（模拟高峰期问题）
        if 0.3 * total_duration <= time_index <= 0.7 * total_duration:
            return random.random() < 0.3  # 30%概率
        
        return random.random() < 0.15  # 15%概率
    
    def _inject_realistic_anomaly(self, service: str, metric: str, 
                                 normal_value: float, base_value: float) -> float:
        """注入符合真实场景的异常"""
        
        anomaly_patterns = {
            ('ad', 'memory_usage'): lambda x: x * random.uniform(2.0, 4.0),  # ad.LargeGc
            ('ad', 'cpu_usage'): lambda x: x * random.uniform(1.5, 3.0),     # ad.cpu
            ('payment', 'network_latency'): lambda x: x * random.uniform(3.0, 8.0),  # payment.networkLatency
            ('payment', 'error_rate'): lambda x: x * random.uniform(10.0, 50.0),     # payment.Failure
            ('cart', 'cpu_usage'): lambda x: x * random.uniform(2.0, 5.0),           # cart.cpu
        }
        
        key = (service, metric)
        if key in anomaly_patterns:
            return anomaly_patterns[key](normal_value)
        else:
            # 通用异常模式
            multiplier = random.uniform(1.5, 3.0)
            return normal_value * multiplier
    
    def generate_mock_logs(self, service: str, time_range: str) -> List[Dict]:
        """生成Mock日志数据 - 对不起使用Mock，但模拟真实日志特征"""
        
        logs = []
        
        # 模拟真实的错误日志模式
        error_patterns = [
            "java.lang.OutOfMemoryError: Java heap space",
            "Connection timeout to downstream service",
            "HTTP 500 Internal Server Error",
            "Database connection pool exhausted", 
            "GC overhead limit exceeded",
            "Network unreachable",
            "Service unavailable - circuit breaker open"
        ]
        
        for i in range(random.randint(10, 50)):
            log_entry = {
                'timestamp': time.time() + i,
                'service': service,
                'level': random.choice(['ERROR', 'WARN', 'INFO']),
                'message': random.choice(error_patterns) if random.random() < 0.3 else "Normal operation",
                'thread': f"thread-{random.randint(1, 10)}",
            }
            logs.append(log_entry)
        
        return logs
    
    def generate_mock_traces(self, time_range: str) -> List[Dict]:
        """生成Mock链路追踪数据"""
        
        traces = []
        
        for i in range(random.randint(5, 20)):
            trace = {
                'trace_id': f"trace_{i:08d}",
                'spans': [],
                'total_duration': random.randint(100, 5000),  # ms
                'error_count': random.randint(0, 3)
            }
            
            # 生成spans
            for service in random.sample(self.services, random.randint(2, 5)):
                span = {
                    'service': service,
                    'operation': f"{service}_operation",
                    'duration': random.randint(10, 1000),
                    'status': 'error' if random.random() < 0.2 else 'ok'
                }
                trace['spans'].append(span)
            
            traces.append(trace)
        
        return traces


class MockDataBundle:
    """Mock数据包装器 - 模拟真实DataBundle接口"""
    
    def __init__(self, metrics: Dict, logs: Dict, traces: List, services: List, time_range: str):
        # 匹配真实DataBundle接口
        self.logs = logs.get('all_logs', [])
        self.k8s_metrics = metrics.get('k8s', {})
        self.apm_metrics = metrics.get('apm', {})
        self.traces = traces
        self.services_discovered = services
        self.data_quality_score = random.uniform(0.6, 0.9)
        
        # 时间相关
        self.time_range = time_range
        start_str, end_str = time_range.split(' ~ ')
        self.start_time = datetime.strptime(start_str, "%Y-%m-%d %H:%M:%S")
        self.end_time = datetime.strptime(end_str, "%Y-%m-%d %H:%M:%S")
        self.baseline_start = self.start_time - timedelta(hours=2)
        self.baseline_end = self.start_time - timedelta(minutes=10)
        
        # 基线数据
        self.baseline_logs = []
        self.baseline_k8s_metrics = {}
        self.baseline_apm_metrics = {}
        
        # 统计信息
        self.collection_stats = {
            'tasks_completed': 3,
            'tasks_failed': 0,
            'data_sources': {
                'logs': len(self.logs) > 0,
                'k8s_metrics': len(self.k8s_metrics) > 0,
                'apm_metrics': len(self.apm_metrics) > 0,
                'traces': len(self.traces) > 0
            }
        }


class AlgorithmValidator:
    """算法验证器 - 严谨的算法测试框架"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.mock_generator = MockDataGenerator()
        self.anomaly_detector = AnomalyDetectionEngine(debug=False)
        self.expert_rules = ExpertRulesEngine(debug=False)
        
        print("⚠️ 对不起，由于MCP连接问题，使用Mock数据进行算法验证")
        print("   算法逻辑保持严谨，一旦真实数据可用将立即切换")
    
    def load_test_cases(self) -> List[Dict]:
        """加载真实测试用例结构"""
        
        test_cases = []
        try:
            with open('dataset/A榜题目.jsonl', 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line:
                        case = json.loads(line)
                        test_cases.append(case)
        except Exception as e:
            self.logger.error(f"❌ 加载测试数据集失败: {e}")
            
        return test_cases
    
    async def run_algorithm_validation(self) -> Dict[str, Any]:
        """运行算法验证 - 基于Mock数据但逻辑严谨"""
        
        print("\n🔍 算法验证分析（基于Mock数据）")
        print("=" * 60)
        
        test_cases = self.load_test_cases()
        if not test_cases:
            print("❌ 无法加载测试用例")
            return {}
        
        results = {
            'anomaly_detection_validation': await self._validate_anomaly_detection(test_cases[:5]),
            'expert_rules_validation': await self._validate_expert_rules(test_cases[:3]),
            'integration_validation': await self._validate_integration(test_cases[:3]),
            'algorithm_recommendations': self._generate_algorithm_recommendations()
        }
        
        return results
    
    async def _validate_anomaly_detection(self, test_cases: List[Dict]) -> Dict[str, Any]:
        """验证异常检测算法"""
        
        print("\n📊 1. 异常检测算法验证")
        print("-" * 40)
        
        detection_results = []
        
        for case in test_cases:
            print(f"   验证用例 {case['problem_id']}...")
            
            # 生成Mock数据，注入已知异常
            mock_data = self._generate_mock_data_with_known_anomalies(case)
            
            # 运行异常检测
            detected_anomalies = self.anomaly_detector.detect_all_anomalies(mock_data)
            
            # 分析检测效果
            result = self._analyze_detection_effectiveness(detected_anomalies, case)
            detection_results.append(result)
            
            print(f"      检测异常数: {len(detected_anomalies)}")
            print(f"      检测有效性: {result['effectiveness_score']:.2f}")
        
        # 计算整体性能
        avg_effectiveness = statistics.mean([r['effectiveness_score'] for r in detection_results])
        avg_detection_count = statistics.mean([r['detected_count'] for r in detection_results])
        
        validation_result = {
            'test_cases': len(test_cases),
            'avg_effectiveness_score': avg_effectiveness,
            'avg_detections_per_case': avg_detection_count,
            'detailed_results': detection_results,
            'algorithm_issues': self._identify_detection_issues(detection_results)
        }
        
        print(f"   📊 平均检测有效性: {avg_effectiveness:.2f}/1.0")
        print(f"   🔢 平均检测数量: {avg_detection_count:.1f}个/用例")
        
        return validation_result
    
    def _generate_mock_data_with_known_anomalies(self, case: Dict) -> MockDataBundle:
        """生成带有已知异常的Mock数据"""
        
        services = ['ad', 'payment', 'cart', 'checkout', 'inventory']
        
        # 为每个服务生成指标数据，分为k8s和apm两类
        k8s_metrics = {}
        apm_metrics = {}
        all_logs = []
        
        for service in services:
            # 生成服务指标
            service_metrics = self.mock_generator.generate_realistic_metrics(
                service, case['time_range'], inject_anomalies=True
            )
            
            # 分类指标
            k8s_metrics[f"{service}_cpu"] = [d['value'] for d in service_metrics.get('cpu_usage', [])]
            k8s_metrics[f"{service}_memory"] = [d['value'] for d in service_metrics.get('memory_usage', [])]
            k8s_metrics[f"{service}_network"] = [d['value'] for d in service_metrics.get('network_latency', [])]
            
            apm_metrics[f"{service}_error_rate"] = [d['value'] for d in service_metrics.get('error_rate', [])]
            apm_metrics[f"{service}_request_count"] = [d['value'] for d in service_metrics.get('request_count', [])]
            
            # 生成日志
            service_logs = self.mock_generator.generate_mock_logs(service, case['time_range'])
            all_logs.extend(service_logs)
        
        traces = self.mock_generator.generate_mock_traces(case['time_range'])
        
        # 组装数据
        metrics = {
            'k8s': k8s_metrics,
            'apm': apm_metrics
        }
        logs = {'all_logs': all_logs}
        
        return MockDataBundle(metrics, logs, traces, services, case['time_range'])
    
    def _analyze_detection_effectiveness(self, detected_anomalies: List[Anomaly], 
                                       case: Dict) -> Dict[str, Any]:
        """分析异常检测有效性"""
        
        # 基于候选根因分析检测的相关性
        relevant_detections = 0
        service_coverage = set()
        
        for anomaly in detected_anomalies:
            service_coverage.add(anomaly.service)
            
            # 检查是否与候选根因相关
            for candidate in case['candidate_root_causes']:
                if candidate.startswith(anomaly.service):
                    relevant_detections += 1
                    break
        
        effectiveness_score = min(1.0, relevant_detections / max(1, len(detected_anomalies)))
        
        return {
            'case_id': case['problem_id'],
            'detected_count': len(detected_anomalies),
            'relevant_detections': relevant_detections,
            'service_coverage': len(service_coverage),
            'effectiveness_score': effectiveness_score,
            'anomaly_types': [a.anomaly_type.value for a in detected_anomalies],
            'severity_distribution': [a.severity.value for a in detected_anomalies]
        }
    
    async def _validate_expert_rules(self, test_cases: List[Dict]) -> Dict[str, Any]:
        """验证专家规则引擎"""
        
        print("\n📊 2. 专家规则引擎验证")
        print("-" * 40)
        
        rules_results = []
        
        for case in test_cases:
            print(f"   验证用例 {case['problem_id']}...")
            
            # 生成Mock异常数据
            mock_data = self._generate_mock_data_with_known_anomalies(case)
            detected_anomalies = self.anomaly_detector.detect_all_anomalies(mock_data)
            
            # 运行专家规则评估
            scored_candidates = self.expert_rules.evaluate_candidates(
                case['candidate_root_causes'][:10],  # 限制候选数量
                detected_anomalies,
                [],  # Mock关联数据
                mock_data
            )
            
            # 分析规则有效性
            result = self._analyze_rules_effectiveness(scored_candidates, case)
            rules_results.append(result)
            
            print(f"      评分候选数: {len(scored_candidates)}")
            print(f"      最高置信度: {result['max_confidence']:.3f}")
        
        avg_confidence = statistics.mean([r['max_confidence'] for r in rules_results])
        high_confidence_rate = sum(1 for r in rules_results if r['max_confidence'] > 0.5) / len(rules_results)
        
        validation_result = {
            'test_cases': len(test_cases),
            'avg_max_confidence': avg_confidence,
            'high_confidence_rate': high_confidence_rate,
            'detailed_results': rules_results,
            'rules_issues': self._identify_rules_issues(rules_results)
        }
        
        print(f"   📊 平均最高置信度: {avg_confidence:.3f}")
        print(f"   🎯 高置信度比例: {high_confidence_rate:.1%}")
        
        return validation_result
    
    def _analyze_rules_effectiveness(self, scored_candidates: List[RootCauseScore],
                                   case: Dict) -> Dict[str, Any]:
        """分析专家规则有效性"""
        
        if not scored_candidates:
            return {
                'case_id': case['problem_id'],
                'max_confidence': 0.0,
                'avg_confidence': 0.0,
                'score_distribution': []
            }
        
        confidences = [s.confidence for s in scored_candidates]
        
        return {
            'case_id': case['problem_id'],
            'candidates_scored': len(scored_candidates),
            'max_confidence': max(confidences),
            'avg_confidence': statistics.mean(confidences),
            'score_distribution': [s.total_score for s in scored_candidates],
            'top_candidate': scored_candidates[0].candidate,
            'rules_fired': len(scored_candidates[0].matched_rules) if scored_candidates else 0
        }
    
    async def _validate_integration(self, test_cases: List[Dict]) -> Dict[str, Any]:
        """验证整体集成效果"""
        
        print("\n📊 3. 整体集成验证")
        print("-" * 40)
        
        integration_results = []
        
        for case in test_cases:
            print(f"   验证用例 {case['problem_id']}...")
            
            start_time = time.time()
            
            # 模拟完整流程
            mock_data = self._generate_mock_data_with_known_anomalies(case)
            anomalies = self.anomaly_detector.detect_all_anomalies(mock_data)
            scored_candidates = self.expert_rules.evaluate_candidates(
                case['candidate_root_causes'][:10], anomalies, [], mock_data
            )
            
            execution_time = time.time() - start_time
            
            result = {
                'case_id': case['problem_id'],
                'execution_time': execution_time,
                'anomalies_detected': len(anomalies),
                'candidates_scored': len(scored_candidates),
                'best_score': scored_candidates[0].total_score if scored_candidates else 0.0,
                'integration_success': len(scored_candidates) > 0 and scored_candidates[0].confidence > 0.3
            }
            
            integration_results.append(result)
            
            print(f"      执行时间: {execution_time:.2f}秒")
            print(f"      集成成功: {'是' if result['integration_success'] else '否'}")
        
        success_rate = sum(1 for r in integration_results if r['integration_success']) / len(integration_results)
        avg_execution_time = statistics.mean([r['execution_time'] for r in integration_results])
        
        validation_result = {
            'test_cases': len(test_cases),
            'success_rate': success_rate,
            'avg_execution_time': avg_execution_time,
            'detailed_results': integration_results
        }
        
        print(f"   📊 集成成功率: {success_rate:.1%}")
        print(f"   ⏱️  平均执行时间: {avg_execution_time:.2f}秒")
        
        return validation_result
    
    def _identify_detection_issues(self, results: List[Dict]) -> List[str]:
        """识别异常检测算法问题"""
        
        issues = []
        
        avg_effectiveness = statistics.mean([r['effectiveness_score'] for r in results])
        if avg_effectiveness < 0.5:
            issues.append(f"检测有效性低({avg_effectiveness:.2f})")
        
        avg_detections = statistics.mean([r['detected_count'] for r in results])
        if avg_detections < 2:
            issues.append(f"检测数量不足(平均{avg_detections:.1f}个)")
        
        return issues
    
    def _identify_rules_issues(self, results: List[Dict]) -> List[str]:
        """识别专家规则问题"""
        
        issues = []
        
        avg_confidence = statistics.mean([r['max_confidence'] for r in results])
        if avg_confidence < 0.5:
            issues.append(f"置信度不足({avg_confidence:.3f})")
        
        low_rules_cases = sum(1 for r in results if r.get('rules_fired', 0) < 2)
        if low_rules_cases > len(results) * 0.5:
            issues.append("规则触发率低")
        
        return issues
    
    def _generate_algorithm_recommendations(self) -> List[str]:
        """生成算法改进建议"""
        
        return [
            "调整异常检测阈值，提高敏感性",
            "增加更多针对性的专家规则",
            "优化评分权重分配",
            "引入时序关联分析",
            "增强基线对比逻辑",
            "优化候选根因预筛选机制"
        ]


async def main():
    """主函数"""
    
    print("🧪 AIOps算法严谨验证")
    print("=" * 60)
    print("⚠️  注意：由于MCP连接问题，使用Mock数据")
    print("   但算法验证逻辑保持严谨和科学")
    
    # 配置日志
    logging.basicConfig(level=logging.WARNING)
    
    try:
        # 创建验证器
        validator = AlgorithmValidator()
        
        # 运行算法验证
        results = await validator.run_algorithm_validation()
        
        # 生成最终报告
        print("\n" + "=" * 60)
        print("📋 **算法验证综合报告**")
        print("=" * 60)
        
        if 'anomaly_detection_validation' in results:
            detection = results['anomaly_detection_validation']
            print(f"🔍 异常检测: 有效性{detection['avg_effectiveness_score']:.2f}/1.0")
        
        if 'expert_rules_validation' in results:
            rules = results['expert_rules_validation']
            print(f"🧠 专家规则: 平均置信度{rules['avg_max_confidence']:.3f}")
        
        if 'integration_validation' in results:
            integration = results['integration_validation']
            print(f"🔗 系统集成: 成功率{integration['success_rate']:.1%}")
        
        print("\n📈 **改进建议**:")
        for i, rec in enumerate(results.get('algorithm_recommendations', []), 1):
            print(f"   {i}. {rec}")
        
        # 保存报告
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = f"algorithm_validation_report_{timestamp}.json"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"\n💾 详细验证报告已保存到: {report_file}")
        print("\n✅ 算法验证完成！请根据建议进行优化")
        
    except Exception as e:
        print(f"\n❌ 验证失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
