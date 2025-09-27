#!/usr/bin/env python
"""
AIOps数据探索脚本
基于真实测试数据集分析系统性能和数据特征
严谨的算法验证第一步
"""

import asyncio
import json
import logging
import sys
import os
from datetime import datetime
from typing import Dict, List, Any
import statistics

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.aiops_engine import AIOpsRCAEngine
from src.aiops_engine.parallel_data_coordinator import ParallelDataCoordinator
from src.aiops_engine.anomaly_detection import AnomalyDetectionEngine


class DataExplorationAnalyzer:
    """数据探索分析器 - 基于真实数据的严谨分析"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 加载真实测试数据集
        self.test_cases = self._load_test_dataset()
        
        # 初始化各个组件用于单独测试
        self.data_coordinator = ParallelDataCoordinator(debug=False)
        self.anomaly_detector = AnomalyDetectionEngine(debug=False)
        self.aiops_engine = AIOpsRCAEngine(debug=False)
        
        print(f"✅ 加载了 {len(self.test_cases)} 个真实测试用例")
    
    def _load_test_dataset(self) -> List[Dict]:
        """加载真实测试数据集"""
        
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
            raise
        
        return test_cases
    
    async def run_comprehensive_analysis(self) -> Dict[str, Any]:
        """运行综合数据探索分析"""
        
        print("🔍 开始全面数据探索分析...")
        print("=" * 80)
        
        results = {
            'dataset_overview': await self._analyze_dataset_overview(),
            'data_quality_analysis': await self._analyze_data_quality(),
            'anomaly_detection_performance': await self._analyze_anomaly_detection(),
            'aiops_engine_performance': await self._analyze_aiops_performance(),
            'failure_patterns': await self._analyze_failure_patterns()
        }
        
        # 生成综合报告
        await self._generate_comprehensive_report(results)
        
        return results
    
    async def _analyze_dataset_overview(self) -> Dict[str, Any]:
        """分析数据集概览"""
        
        print("\n📊 1. 数据集概览分析")
        print("-" * 40)
        
        # 基础统计
        total_cases = len(self.test_cases)
        time_ranges = []
        candidate_counts = []
        alarm_types = []
        
        for case in self.test_cases:
            # 解析时间范围
            time_range = case['time_range']
            start_str, end_str = time_range.split(' ~ ')
            start_time = datetime.strptime(start_str, "%Y-%m-%d %H:%M:%S")
            end_time = datetime.strptime(end_str, "%Y-%m-%d %H:%M:%S")
            duration = (end_time - start_time).total_seconds()
            time_ranges.append(duration)
            
            # 候选根因数量
            candidate_counts.append(len(case['candidate_root_causes']))
            
            # 告警规则
            for rule in case.get('alarm_rules', []):
                alarm_types.append(rule)
        
        overview = {
            'total_test_cases': total_cases,
            'time_range_stats': {
                'avg_duration_seconds': statistics.mean(time_ranges),
                'min_duration_seconds': min(time_ranges),
                'max_duration_seconds': max(time_ranges),
            },
            'candidate_stats': {
                'avg_candidates': statistics.mean(candidate_counts),
                'min_candidates': min(candidate_counts),
                'max_candidates': max(candidate_counts),
            },
            'alarm_distribution': dict(zip(set(alarm_types), [alarm_types.count(x) for x in set(alarm_types)])),
        }
        
        print(f"   📈 测试用例总数: {overview['total_test_cases']}")
        print(f"   ⏱️  平均持续时间: {overview['time_range_stats']['avg_duration_seconds']:.0f}秒")
        print(f"   🎯 平均候选根因数: {overview['candidate_stats']['avg_candidates']:.0f}个")
        print(f"   🚨 告警类型分布: {overview['alarm_distribution']}")
        
        return overview
    
    async def _analyze_data_quality(self) -> Dict[str, Any]:
        """分析数据质量"""
        
        print("\n📊 2. 数据质量分析")
        print("-" * 40)
        
        quality_results = []
        
        # 随机选择3个测试用例进行数据质量分析
        sample_cases = self.test_cases[:3]
        
        for i, case in enumerate(sample_cases, 1):
            print(f"   分析用例 {case['problem_id']}...")
            
            try:
                # 数据获取测试
                data_bundle = await self.data_coordinator.collect_comprehensive_data(
                    case['time_range'], 
                    case['candidate_root_causes'][:5]  # 只测试前5个候选以节省时间
                )
                
                summary = self.data_coordinator.get_data_summary(data_bundle)
                quality_results.append(summary)
                
                print(f"      数据质量评分: {summary['data_quality_score']:.2f}")
                print(f"      发现服务: {summary['services_discovered']}")
                print(f"      数据完整性: {summary['data_counts']}")
                
            except Exception as e:
                print(f"      ❌ 数据获取失败: {e}")
                quality_results.append({'error': str(e), 'data_quality_score': 0.0})
        
        # 计算平均数据质量
        valid_scores = [r['data_quality_score'] for r in quality_results if 'data_quality_score' in r]
        avg_quality = statistics.mean(valid_scores) if valid_scores else 0.0
        
        quality_analysis = {
            'sample_size': len(sample_cases),
            'avg_data_quality_score': avg_quality,
            'successful_collections': len(valid_scores),
            'failed_collections': len(sample_cases) - len(valid_scores),
            'detailed_results': quality_results
        }
        
        print(f"   📊 平均数据质量评分: {avg_quality:.2f}/1.0")
        print(f"   ✅ 成功收集数据: {len(valid_scores)}/{len(sample_cases)}")
        
        return quality_analysis
    
    async def _analyze_anomaly_detection(self) -> Dict[str, Any]:
        """分析异常检测性能"""
        
        print("\n📊 3. 异常检测性能分析")
        print("-" * 40)
        
        detection_results = []
        
        # 对每个测试用例运行异常检测
        for case in self.test_cases[:5]:  # 测试前5个用例
            print(f"   检测用例 {case['problem_id']}...")
            
            try:
                # 获取数据
                data_bundle = await self.data_coordinator.collect_comprehensive_data(
                    case['time_range'], 
                    case['candidate_root_causes'][:5]
                )
                
                # 运行异常检测
                anomalies = self.anomaly_detector.detect_all_anomalies(data_bundle)
                
                result = {
                    'problem_id': case['problem_id'],
                    'anomalies_count': len(anomalies),
                    'anomaly_types': [a.anomaly_type.value for a in anomalies],
                    'severity_distribution': [a.severity.value for a in anomalies],
                    'affected_services': list(set([a.service for a in anomalies])),
                    'detection_success': len(anomalies) > 0
                }
                
                detection_results.append(result)
                
                print(f"      检测到异常: {len(anomalies)}个")
                if anomalies:
                    print(f"      异常类型: {set(result['anomaly_types'])}")
                    print(f"      受影响服务: {result['affected_services']}")
                
            except Exception as e:
                print(f"      ❌ 异常检测失败: {e}")
                detection_results.append({
                    'problem_id': case['problem_id'],
                    'error': str(e),
                    'detection_success': False
                })
        
        # 计算检测性能统计
        successful_detections = sum(1 for r in detection_results if r.get('detection_success', False))
        avg_anomalies = statistics.mean([r.get('anomalies_count', 0) for r in detection_results if 'anomalies_count' in r])
        
        detection_analysis = {
            'total_cases_tested': len(detection_results),
            'successful_detections': successful_detections,
            'detection_rate': successful_detections / len(detection_results),
            'avg_anomalies_per_case': avg_anomalies,
            'detailed_results': detection_results
        }
        
        print(f"   📊 异常检测成功率: {detection_analysis['detection_rate']:.1%}")
        print(f"   🔢 平均每用例异常数: {avg_anomalies:.1f}个")
        
        return detection_analysis
    
    async def _analyze_aiops_performance(self) -> Dict[str, Any]:
        """分析AIOps引擎整体性能"""
        
        print("\n📊 4. AIOps引擎性能分析")
        print("-" * 40)
        
        engine_results = []
        
        # 测试AIOps引擎在每个用例上的表现
        for case in self.test_cases[:3]:  # 测试前3个用例以节省时间
            print(f"   测试用例 {case['problem_id']}...")
            
            try:
                import time
                start_time = time.time()
                
                # 运行完整AIOps分析
                results = await self.aiops_engine.analyze_root_cause(
                    case['time_range'], 
                    case['candidate_root_causes'][:10]  # 限制候选数量
                )
                
                execution_time = time.time() - start_time
                
                result = {
                    'problem_id': case['problem_id'],
                    'execution_time': execution_time,
                    'results_count': len(results),
                    'best_confidence': results[0].confidence if results else 0.0,
                    'best_candidate': results[0].candidate if results else None,
                    'avg_confidence': statistics.mean([r.confidence for r in results]) if results else 0.0,
                    'high_confidence_results': sum(1 for r in results if r.confidence > 0.5),
                    'analysis_success': len(results) > 0 and results[0].confidence > 0.3
                }
                
                engine_results.append(result)
                
                print(f"      执行时间: {execution_time:.2f}秒")
                print(f"      最佳置信度: {result['best_confidence']:.3f}")
                print(f"      推荐候选: {result['best_candidate']}")
                
            except Exception as e:
                print(f"      ❌ AIOps引擎执行失败: {e}")
                engine_results.append({
                    'problem_id': case['problem_id'],
                    'error': str(e),
                    'analysis_success': False
                })
        
        # 计算引擎性能统计
        successful_analyses = sum(1 for r in engine_results if r.get('analysis_success', False))
        avg_execution_time = statistics.mean([r.get('execution_time', 0) for r in engine_results if 'execution_time' in r])
        avg_best_confidence = statistics.mean([r.get('best_confidence', 0) for r in engine_results if 'best_confidence' in r])
        
        engine_analysis = {
            'total_cases_tested': len(engine_results),
            'successful_analyses': successful_analyses,
            'success_rate': successful_analyses / len(engine_results) if engine_results else 0,
            'avg_execution_time': avg_execution_time,
            'avg_best_confidence': avg_best_confidence,
            'detailed_results': engine_results
        }
        
        print(f"   📊 分析成功率: {engine_analysis['success_rate']:.1%}")
        print(f"   ⏱️  平均执行时间: {avg_execution_time:.2f}秒")
        print(f"   🎯 平均置信度: {avg_best_confidence:.3f}")
        
        return engine_analysis
    
    async def _analyze_failure_patterns(self) -> Dict[str, Any]:
        """分析故障模式"""
        
        print("\n📊 5. 故障模式分析")
        print("-" * 40)
        
        # 统计候选根因模式
        all_candidates = []
        service_failures = {}
        failure_types = {}
        
        for case in self.test_cases:
            for candidate in case['candidate_root_causes']:
                all_candidates.append(candidate)
                
                # 解析服务和故障类型
                if '.' in candidate:
                    service, failure = candidate.split('.', 1)
                    service_failures[service] = service_failures.get(service, 0) + 1
                    failure_types[failure] = failure_types.get(failure, 0) + 1
        
        # 找出最常见的模式
        common_services = sorted(service_failures.items(), key=lambda x: x[1], reverse=True)[:10]
        common_failures = sorted(failure_types.items(), key=lambda x: x[1], reverse=True)[:10]
        
        patterns = {
            'total_candidate_occurrences': len(all_candidates),
            'unique_candidates': len(set(all_candidates)),
            'most_common_services': common_services,
            'most_common_failure_types': common_failures,
            'service_count': len(service_failures),
            'failure_type_count': len(failure_types)
        }
        
        print(f"   🏢 发现服务数: {patterns['service_count']}")
        print(f"   🚨 故障类型数: {patterns['failure_type_count']}")
        print(f"   📈 最常见服务: {common_services[:5]}")
        print(f"   🔥 最常见故障: {common_failures[:5]}")
        
        return patterns
    
    async def _generate_comprehensive_report(self, results: Dict[str, Any]) -> None:
        """生成综合分析报告"""
        
        print("\n" + "=" * 80)
        print("📋 **数据探索综合报告**")
        print("=" * 80)
        
        # 关键发现
        print("\n🎯 **关键发现**:")
        
        dataset = results['dataset_overview']
        quality = results['data_quality_analysis']
        detection = results['anomaly_detection_performance']
        engine = results['aiops_engine_performance']
        
        print(f"   1. 数据集规模: {dataset['total_test_cases']}个测试用例，平均{dataset['candidate_stats']['avg_candidates']:.0f}个候选根因")
        print(f"   2. 数据质量: 平均评分{quality['avg_data_quality_score']:.2f}/1.0")
        print(f"   3. 异常检测: 成功率{detection['detection_rate']:.1%}，平均检测{detection['avg_anomalies_per_case']:.1f}个异常")
        print(f"   4. 引擎性能: 成功率{engine['success_rate']:.1%}，平均置信度{engine['avg_best_confidence']:.3f}")
        
        # 问题识别
        print(f"\n⚠️  **识别的问题**:")
        
        issues = []
        if quality['avg_data_quality_score'] < 0.7:
            issues.append(f"数据质量偏低({quality['avg_data_quality_score']:.2f})")
        if detection['detection_rate'] < 0.5:
            issues.append(f"异常检测成功率低({detection['detection_rate']:.1%})")
        if engine['avg_best_confidence'] < 0.5:
            issues.append(f"置信度不足({engine['avg_best_confidence']:.3f})")
        if engine['success_rate'] < 0.8:
            issues.append(f"分析成功率待提升({engine['success_rate']:.1%})")
        
        for i, issue in enumerate(issues, 1):
            print(f"   {i}. {issue}")
        
        # 下一步建议
        print(f"\n📈 **改进建议**:")
        print(f"   1. 优化异常检测算法阈值和方法")
        print(f"   2. 基于真实数据调整专家规则")
        print(f"   3. 改进综合评分机制")
        print(f"   4. 增强数据预处理和清洗")
        
        # 保存详细报告到文件
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = f"data_exploration_report_{timestamp}.json"
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"\n💾 详细报告已保存到: {report_file}")


async def main():
    """主函数"""
    
    # 配置日志
    logging.basicConfig(
        level=logging.WARNING,  # 只显示警告和错误
        format='%(asctime)s - %(levelname)s - %(message)s',
        datefmt='%H:%M:%S'
    )
    
    try:
        # 创建分析器
        analyzer = DataExplorationAnalyzer()
        
        # 运行综合分析
        results = await analyzer.run_comprehensive_analysis()
        
        print(f"\n✅ 数据探索分析完成！")
        
    except Exception as e:
        print(f"\n❌ 分析失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
