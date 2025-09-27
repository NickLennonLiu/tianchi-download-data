#!/usr/bin/env python
"""
AIOps引擎测试脚本
用于验证方案A的各个组件功能
"""

import asyncio
import logging
import time
from datetime import datetime
import sys
import os

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.enhanced_agent import enhanced_compute_plan_execute, EnhancedPerformanceMonitor
from src.aiops_engine import AIOpsRCAEngine


class AIOpsTestSuite:
    """AIOps引擎测试套件"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.test_cases = [
            {
                "problem_id": "test_001",
                "time_range": "2025-08-28 15:08:03 ~ 2025-08-28 15:13:03",
                "candidates": ["ad.Failure", "ad.LargeGc", "ad.memory"],
                "description": "Ad服务GC问题测试"
            },
            {
                "problem_id": "test_002", 
                "time_range": "2025-08-28 14:30:00 ~ 2025-08-28 14:35:00",
                "candidates": ["cart.Failure", "payment.networkLatency"],
                "description": "购物车和支付服务网络问题测试"
            },
            {
                "problem_id": "test_003",
                "time_range": "2025-08-28 16:20:15 ~ 2025-08-28 16:25:15", 
                "candidates": ["checkout.Failure", "inventory.Failure"],
                "description": "结账和库存服务故障测试"
            }
        ]
    
    async def run_all_tests(self):
        """运行所有测试"""
        
        print("🧪 AIOps引擎测试套件")
        print("=" * 60)
        
        # 1. 基础功能测试
        print("\n🔧 1. 基础功能测试")
        await self.test_basic_functionality()
        
        # 2. 性能测试
        print("\n⚡ 2. 性能对比测试") 
        await self.test_performance_comparison()
        
        # 3. 数据质量测试
        print("\n📊 3. 数据质量测试")
        await self.test_data_quality()
        
        # 4. 异常检测测试
        print("\n🚨 4. 异常检测测试")
        await self.test_anomaly_detection()
        
        # 5. 专家规则测试
        print("\n🧠 5. 专家规则测试")
        await self.test_expert_rules()
        
        print("\n✅ 所有测试完成!")
    
    async def test_basic_functionality(self):
        """测试基础功能"""
        
        test_case = self.test_cases[0]
        
        try:
            print(f"   测试用例: {test_case['description']}")
            print(f"   时间范围: {test_case['time_range']}")
            print(f"   候选根因: {test_case['candidates']}")
            
            start_time = time.time()
            
            # 使用增强版agent
            result = await enhanced_compute_plan_execute(
                time_range=test_case['time_range'],
                candidate_root_causes=test_case['candidates'],
                problem_id=test_case['problem_id'],
                use_aiops=True,
                debug=True
            )
            
            execution_time = time.time() - start_time
            
            print(f"   ✅ 执行成功 ({execution_time:.2f}s)")
            print(f"   🎯 推荐根因: {result.root_causes[:3]}")
            print(f"   📝 证据数量: {len(result.evidences)}")
            
            return True
            
        except Exception as e:
            print(f"   ❌ 基础功能测试失败: {e}")
            return False
    
    async def test_performance_comparison(self):
        """测试性能对比"""
        
        monitor = EnhancedPerformanceMonitor()
        
        try:
            # 使用第一个测试用例进行性能对比
            test_cases = [self.test_cases[0]]
            
            print("   正在进行AIOps vs 原始方法性能对比...")
            
            benchmark = await monitor.benchmark_comparison(test_cases)
            
            print(f"   📊 测试用例数: {benchmark['test_cases_count']}")
            print(f"   🚀 AIOps性能:")
            print(f"      - 成功率: {benchmark['aiops_performance']['success_rate']:.1%}")
            print(f"      - 平均时间: {benchmark['aiops_performance']['avg_execution_time']:.2f}s")
            
            print(f"   🐌 原始方法性能:")
            print(f"      - 成功率: {benchmark['original_performance']['success_rate']:.1%}")  
            print(f"      - 平均时间: {benchmark['original_performance']['avg_execution_time']:.2f}s")
            
            print(f"   📈 性能提升:")
            print(f"      - 速度提升: {benchmark['comparison']['speedup_ratio']:.1f}倍")
            print(f"      - 时间改善: {benchmark['comparison']['time_improvement_percentage']:.1f}%")
            
            return True
            
        except Exception as e:
            print(f"   ❌ 性能对比测试失败: {e}")
            return False
    
    async def test_data_quality(self):
        """测试数据质量"""
        
        try:
            from src.aiops_engine.parallel_data_coordinator import ParallelDataCoordinator
            
            coordinator = ParallelDataCoordinator(debug=True)
            test_case = self.test_cases[0]
            
            print(f"   测试数据收集质量...")
            
            # 收集数据
            data_bundle = await coordinator.collect_comprehensive_data(
                test_case['time_range'], 
                test_case['candidates']
            )
            
            # 获取数据摘要
            summary = coordinator.get_data_summary(data_bundle)
            
            print(f"   📊 数据质量评分: {summary['data_quality_score']:.2f}/1.0")
            print(f"   🏢 发现服务: {summary['services_discovered']}")
            print(f"   📈 数据计数:")
            for data_type, count in summary['data_counts'].items():
                print(f"      - {data_type}: {count}")
            
            print(f"   ⏱️  收集性能:")
            perf = summary['collection_performance']
            print(f"      - 总时间: {perf['total_time']:.2f}s")
            print(f"      - 成功任务: {perf['tasks_completed']}")
            print(f"      - 失败任务: {perf['tasks_failed']}")
            
            # 质量评估
            if summary['data_quality_score'] >= 0.7:
                print("   ✅ 数据质量优秀")
            elif summary['data_quality_score'] >= 0.5:
                print("   ⚠️ 数据质量良好")
            else:
                print("   ❌ 数据质量需要改善")
            
            return True
            
        except Exception as e:
            print(f"   ❌ 数据质量测试失败: {e}")
            return False
    
    async def test_anomaly_detection(self):
        """测试异常检测"""
        
        try:
            from src.aiops_engine.anomaly_detection import AnomalyDetectionEngine
            from src.aiops_engine.parallel_data_coordinator import ParallelDataCoordinator
            
            coordinator = ParallelDataCoordinator(debug=False)
            detector = AnomalyDetectionEngine(debug=False)
            
            test_case = self.test_cases[0]
            print(f"   测试异常检测能力...")
            
            # 收集数据
            data_bundle = await coordinator.collect_comprehensive_data(
                test_case['time_range'], 
                test_case['candidates']
            )
            
            # 异常检测
            anomalies = detector.detect_all_anomalies(data_bundle)
            
            print(f"   🚨 检测到异常: {len(anomalies)}个")
            
            if anomalies:
                print("   📊 异常分布:")
                
                # 按严重程度统计
                severity_counts = {}
                type_counts = {}
                service_counts = {}
                
                for anomaly in anomalies:
                    severity_counts[anomaly.severity] = severity_counts.get(anomaly.severity, 0) + 1
                    type_counts[anomaly.anomaly_type] = type_counts.get(anomaly.anomaly_type, 0) + 1
                    service_counts[anomaly.service] = service_counts.get(anomaly.service, 0) + 1
                
                print(f"      - 严重程度: {dict(severity_counts)}")
                print(f"      - 异常类型: {dict(type_counts)}")
                print(f"      - 受影响服务: {dict(service_counts)}")
                
                # 显示前3个最严重的异常
                print("   🔥 最严重异常:")
                for i, anomaly in enumerate(anomalies[:3], 1):
                    print(f"      {i}. {anomaly.service} - {anomaly.anomaly_type.value} ({anomaly.severity.value})")
                    print(f"         证据: {anomaly.evidence}")
            
            return True
            
        except Exception as e:
            print(f"   ❌ 异常检测测试失败: {e}")
            return False
    
    async def test_expert_rules(self):
        """测试专家规则"""
        
        try:
            aiops_engine = AIOpsRCAEngine(debug=False)
            test_case = self.test_cases[0]
            
            print(f"   测试专家规则引擎...")
            
            # 执行分析
            results = await aiops_engine.analyze_root_cause(
                test_case['time_range'],
                test_case['candidates']
            )
            
            if results:
                best_result = results[0]
                
                print(f"   🏆 最佳候选: {best_result.candidate}")
                print(f"   📊 评分详情:")
                print(f"      - 总分: {best_result.total_score:.3f}")
                print(f"      - 置信度: {best_result.confidence:.3f}")
                print(f"      - 异常匹配: {best_result.anomaly_score:.3f}")
                print(f"      - 专家规则: {best_result.expert_rule_score:.3f}")
                print(f"      - 关联分析: {best_result.correlation_score:.3f}")
                
                if best_result.matched_rules:
                    print(f"   🧠 匹配规则: {', '.join(best_result.matched_rules)}")
                
                if best_result.evidence_summary:
                    print(f"   📝 证据摘要:")
                    for evidence in best_result.evidence_summary[:3]:
                        print(f"      - {evidence}")
                
                print(f"   🔍 推理链:")
                for step in best_result.reasoning_chain[:3]:
                    print(f"      - {step}")
            
            return True
            
        except Exception as e:
            print(f"   ❌ 专家规则测试失败: {e}")
            return False
    
    async def test_batch_analysis(self):
        """测试批量分析"""
        
        try:
            aiops_engine = AIOpsRCAEngine(debug=False)
            
            print(f"   测试批量分析 ({len(self.test_cases)}个问题)...")
            
            batch_results = await aiops_engine.batch_analyze(self.test_cases)
            
            successful = [r for r in batch_results if r['status'] == 'success']
            failed = [r for r in batch_results if r['status'] == 'failed']
            
            print(f"   📊 批量分析结果:")
            print(f"      - 成功: {len(successful)}/{len(batch_results)}")
            print(f"      - 失败: {len(failed)}/{len(batch_results)}")
            
            for result in successful[:2]:  # 显示前2个成功结果
                problem_id = result['problem_id']
                top_candidate = result['results'][0] if result['results'] else {}
                print(f"   ✅ {problem_id}: {top_candidate.get('candidate', 'N/A')} (置信度: {top_candidate.get('confidence', 0):.2f})")
            
            return True
            
        except Exception as e:
            print(f"   ❌ 批量分析测试失败: {e}")
            return False


async def main():
    """主测试函数"""
    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # 创建测试套件
    test_suite = AIOpsTestSuite()
    
    # 运行测试
    await test_suite.run_all_tests()
    
    # 额外的批量分析测试
    print("\n🔄 6. 批量分析测试")
    await test_suite.test_batch_analysis()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⏹️ 测试被中断")
    except Exception as e:
        print(f"\n❌ 测试执行失败: {e}")
        import traceback
        traceback.print_exc()
