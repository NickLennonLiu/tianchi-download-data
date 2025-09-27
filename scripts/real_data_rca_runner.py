#!/usr/bin/env python
"""
真实数据RCA运行器 - 严格基于真实数据，绝不使用Mock数据
在完整测试集上运行AIOps优化的RCA系统
"""

import sys
import os
import asyncio
import logging
import json
import time
from datetime import datetime
from typing import Dict, List, Any, Optional

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.enhanced_agent import enhanced_compute_plan_execute


class RealDataRCARunner:
    """真实数据RCA运行器 - 严格使用真实数据"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        print("🚀 真实数据RCA运行器")
        print("=" * 50)
        print("📋 严格使用真实数据，绝不使用Mock数据")
        print("🎯 对完整测试集运行优化后的AIOps RCA")
    
    async def run_all_problems_rca(self) -> Dict[str, Any]:
        """运行所有问题的RCA分析"""
        
        # 加载真实测试数据集
        test_cases = self._load_real_test_dataset()
        
        if not test_cases:
            print("❌ 无法加载真实测试数据集")
            return {}
        
        print(f"\n📊 加载了 {len(test_cases)} 个真实测试用例")
        
        # 检查MCP连接
        connection_ok = await self._verify_mcp_connection()
        if not connection_ok:
            print("❌ MCP连接失败，无法使用真实数据")
            print("   请检查网络连接和MCP服务器状态")
            return {}
        
        print("✅ MCP连接正常，开始真实数据RCA分析")
        
        # 运行RCA分析
        results = []
        overall_stats = {
            'total_cases': len(test_cases),
            'successful_cases': 0,
            'failed_cases': 0,
            'total_execution_time': 0.0,
            'results_summary': []
        }
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n🔄 [{i}/{len(test_cases)}] 分析问题: {test_case['problem_id']}")
            print(f"   时间范围: {test_case['time_range']}")
            print(f"   候选根因: {len(test_case['candidate_root_causes'])}个")
            
            case_start_time = time.time()
            
            try:
                # 使用优化后的AIOps引擎进行真实数据分析
                result = await enhanced_compute_plan_execute(
                    time_range=test_case['time_range'],
                    candidate_root_causes=test_case['candidate_root_causes'],
                    problem_id=test_case['problem_id'],
                    use_aiops=True,  # 使用AIOps增强版
                    debug=False      # 减少日志输出
                )
                
                execution_time = time.time() - case_start_time
                
                # 分析结果
                case_result = {
                    'problem_id': test_case['problem_id'],
                    'success': True,
                    'execution_time': execution_time,
                    'root_causes': result.root_causes,
                    'evidences_count': len(result.evidences),
                    'evidences': result.evidences[:5],  # 只保留前5个证据以节省空间
                    'confidence_indicator': self._estimate_confidence_from_evidences(result.evidences)
                }
                
                results.append(case_result)
                overall_stats['successful_cases'] += 1
                overall_stats['total_execution_time'] += execution_time
                
                print(f"   ✅ 成功 ({execution_time:.1f}s)")
                print(f"   🎯 推荐根因: {result.root_causes}")
                print(f"   📝 证据数量: {len(result.evidences)}")
                
                # 简要显示证据
                if result.evidences:
                    print(f"   🔍 主要证据: {result.evidences[0][:100]}...")
                
            except Exception as e:
                execution_time = time.time() - case_start_time
                
                print(f"   ❌ 失败 ({execution_time:.1f}s): {str(e)[:100]}...")
                
                case_result = {
                    'problem_id': test_case['problem_id'],
                    'success': False,
                    'execution_time': execution_time,
                    'error_message': str(e),
                    'root_causes': [],
                    'evidences_count': 0,
                    'evidences': [],
                    'confidence_indicator': 0.0
                }
                
                results.append(case_result)
                overall_stats['failed_cases'] += 1
                overall_stats['total_execution_time'] += execution_time
        
        # 计算总体统计
        overall_stats['success_rate'] = overall_stats['successful_cases'] / overall_stats['total_cases']
        overall_stats['avg_execution_time'] = overall_stats['total_execution_time'] / overall_stats['total_cases']
        
        # 生成结果摘要
        overall_stats['results_summary'] = self._generate_results_summary(results)
        
        # 输出总体结果
        self._report_overall_results(overall_stats)
        
        # 保存详细结果
        report_data = {
            'timestamp': datetime.now().isoformat(),
            'overall_statistics': overall_stats,
            'detailed_results': results,
            'test_configuration': {
                'used_real_data': True,
                'aiops_engine_enabled': True,
                'mock_data_used': False
            }
        }
        
        await self._save_results(report_data)
        
        return report_data
    
    def _load_real_test_dataset(self) -> List[Dict[str, Any]]:
        """加载真实测试数据集"""
        
        test_cases = []
        
        try:
            dataset_path = 'dataset/A榜题目.jsonl'
            if not os.path.exists(dataset_path):
                print(f"❌ 测试数据集文件不存在: {dataset_path}")
                return []
            
            with open(dataset_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if line:
                        try:
                            case = json.loads(line)
                            # 验证数据完整性
                            required_fields = ['problem_id', 'time_range', 'candidate_root_causes']
                            if all(field in case for field in required_fields):
                                test_cases.append(case)
                            else:
                                print(f"⚠️  跳过不完整的数据 (第{line_num}行): 缺少必要字段")
                        except json.JSONDecodeError as e:
                            print(f"⚠️  跳过无效JSON (第{line_num}行): {e}")
            
            print(f"✅ 成功加载 {len(test_cases)} 个真实测试用例")
            return test_cases
            
        except Exception as e:
            print(f"❌ 加载测试数据集失败: {e}")
            return []
    
    async def _verify_mcp_connection(self) -> bool:
        """验证真实MCP连接是否可用 - 使用RealMCPClient"""
        
        max_retries = 3
        retry_delay = 2.0  # 秒
        
        for attempt in range(max_retries):
            try:
                print(f"🔄 验证真实MCP连接... (尝试 {attempt + 1}/{max_retries})")
                
                # 测试真实MCP客户端连接
                from src.config import client as mcp_client
                
                # 使用RealMCPClient的初始化方法测试连接
                connection_ok = mcp_client.initialize_connection()
                
                if connection_ok:
                    # 尝试获取一小段测试数据以验证完整功能
                    test_start = 1724857200  # 2024-08-28 20:00:00
                    test_end = 1724857260    # 2024-08-28 20:01:00
                    
                    # 使用新的MinimalMCPClient接口获取测试数据
                    test_logs = mcp_client.get_logs(test_start, test_end)
                    
                    stats = mcp_client.get_stats()
                    print(f"✅ 真实MCP连接验证成功！")
                    print(f"   📊 连接统计: {stats['successful_requests']}成功/{stats['total_requests']}总计")
                    print(f"   🔍 测试数据: {len(test_logs)}条日志")
                    print(f"   🌟 真实数据获取能力已确认")
                    
                    return True
                else:
                    print(f"❌ MCP连接初始化失败 (第 {attempt + 1} 次)")
                
            except Exception as e:
                print(f"❌ MCP连接失败 (第 {attempt + 1} 次): {str(e)[:100]}...")
                
            # 重试逻辑
            if attempt < max_retries - 1:
                print(f"   等待 {retry_delay} 秒后重试...")
                await asyncio.sleep(retry_delay)
                retry_delay *= 1.5  # 指数退避
        
        print("❌ 所有真实MCP连接尝试均失败")
        return False
    
    def _estimate_confidence_from_evidences(self, evidences: List[str]) -> float:
        """从证据中估算置信度"""
        
        if not evidences:
            return 0.0
        
        # 基于证据数量和质量估算置信度
        base_confidence = min(len(evidences) * 0.1, 0.7)
        
        # 基于证据内容质量调整
        quality_indicators = [
            'anomaly', 'detected', 'error', 'failure', 'high', 'critical',
            'spike', 'increase', 'threshold', 'abnormal'
        ]
        
        quality_score = 0.0
        for evidence in evidences[:3]:  # 只分析前3个证据
            evidence_lower = evidence.lower()
            quality_score += sum(0.05 for indicator in quality_indicators if indicator in evidence_lower)
        
        final_confidence = min(base_confidence + quality_score, 1.0)
        return final_confidence
    
    def _generate_results_summary(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """生成结果摘要"""
        
        if not results:
            return {}
        
        successful_results = [r for r in results if r['success']]
        
        # 根因统计
        all_root_causes = []
        for result in successful_results:
            all_root_causes.extend(result['root_causes'])
        
        root_cause_counts = {}
        for cause in all_root_causes:
            root_cause_counts[cause] = root_cause_counts.get(cause, 0) + 1
        
        # 置信度统计
        confidence_scores = [r['confidence_indicator'] for r in successful_results]
        
        summary = {
            'most_common_root_causes': sorted(root_cause_counts.items(), key=lambda x: x[1], reverse=True)[:10],
            'confidence_statistics': {
                'average': sum(confidence_scores) / len(confidence_scores) if confidence_scores else 0.0,
                'high_confidence_cases': sum(1 for c in confidence_scores if c > 0.7),
                'medium_confidence_cases': sum(1 for c in confidence_scores if 0.4 <= c <= 0.7),
                'low_confidence_cases': sum(1 for c in confidence_scores if c < 0.4)
            },
            'evidence_statistics': {
                'average_evidences': sum(r['evidences_count'] for r in successful_results) / len(successful_results) if successful_results else 0,
                'cases_with_sufficient_evidence': sum(1 for r in successful_results if r['evidences_count'] >= 3)
            }
        }
        
        return summary
    
    def _report_overall_results(self, stats: Dict[str, Any]):
        """报告总体结果"""
        
        print(f"\n" + "=" * 60)
        print(f"📊 **真实数据RCA分析总体结果**")
        print(f"=" * 60)
        
        print(f"\n🎯 **执行统计**:")
        print(f"   总测试用例: {stats['total_cases']}")
        print(f"   成功案例: {stats['successful_cases']}")
        print(f"   失败案例: {stats['failed_cases']}")
        print(f"   成功率: {stats['success_rate']:.1%}")
        print(f"   平均执行时间: {stats['avg_execution_time']:.2f}秒")
        print(f"   总执行时间: {stats['total_execution_time']:.2f}秒")
        
        summary = stats.get('results_summary', {})
        
        if summary.get('most_common_root_causes'):
            print(f"\n🏆 **最常见根因 (前5)**:")
            for cause, count in summary['most_common_root_causes'][:5]:
                print(f"   {cause}: {count}次")
        
        confidence_stats = summary.get('confidence_statistics', {})
        if confidence_stats:
            print(f"\n📈 **置信度分布**:")
            print(f"   平均置信度: {confidence_stats['average']:.3f}")
            print(f"   高置信度(>0.7): {confidence_stats['high_confidence_cases']}例")
            print(f"   中等置信度(0.4-0.7): {confidence_stats['medium_confidence_cases']}例")
            print(f"   低置信度(<0.4): {confidence_stats['low_confidence_cases']}例")
        
        evidence_stats = summary.get('evidence_statistics', {})
        if evidence_stats:
            print(f"\n📝 **证据质量**:")
            print(f"   平均证据数: {evidence_stats['average_evidences']:.1f}个/用例")
            print(f"   充足证据案例: {evidence_stats['cases_with_sufficient_evidence']}例 (≥3个证据)")
        
        # 性能评估
        if stats['success_rate'] >= 0.8 and stats['avg_execution_time'] <= 120:
            print(f"\n✅ **总体评估**: 优秀 - 系统在真实数据上表现出色")
        elif stats['success_rate'] >= 0.6:
            print(f"\n⚡ **总体评估**: 良好 - 系统基本达标，有改进空间")
        else:
            print(f"\n⚠️  **总体评估**: 需要改进 - 系统在真实数据上表现不佳")
    
    async def _save_results(self, report_data: Dict[str, Any]):
        """保存分析结果"""
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 保存详细JSON报告
        json_file = f"real_data_rca_analysis_{timestamp}.json"
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"\n💾 详细分析报告已保存:")
        print(f"   JSON报告: {json_file}")
        
        # 生成简化的CSV报告用于快速查看
        csv_file = f"real_data_rca_summary_{timestamp}.csv"
        try:
            import csv
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['问题ID', '成功', '执行时间', '推荐根因', '证据数量', '估算置信度'])
                
                for result in report_data['detailed_results']:
                    writer.writerow([
                        result['problem_id'],
                        '是' if result['success'] else '否',
                        f"{result['execution_time']:.2f}s",
                        '; '.join(result['root_causes'][:3]),  # 只显示前3个根因
                        result['evidences_count'],
                        f"{result['confidence_indicator']:.3f}"
                    ])
            
            print(f"   CSV摘要: {csv_file}")
            
        except ImportError:
            print("   (CSV模块不可用，跳过CSV报告生成)")


async def main():
    """主运行函数"""
    
    print("🧪 真实数据RCA批量分析")
    print("严格基于真实数据，不使用任何Mock数据")
    
    # 配置日志以减少噪音
    logging.basicConfig(
        level=logging.ERROR,  # 只显示错误
        format='%(levelname)s - %(message)s'
    )
    
    try:
        # 创建RCA运行器
        runner = RealDataRCARunner()
        
        # 运行完整分析
        results = await runner.run_all_problems_rca()
        
        if results:
            print(f"\n🎉 真实数据RCA分析完成！")
            print(f"   成功分析了 {results['overall_statistics']['successful_cases']} 个问题")
            print(f"   总体成功率: {results['overall_statistics']['success_rate']:.1%}")
        else:
            print(f"\n❌ 真实数据RCA分析失败")
            print(f"   请检查MCP连接和数据文件")
            
    except KeyboardInterrupt:
        print(f"\n⏹️  分析被用户中断")
    except Exception as e:
        print(f"\n❌ 分析过程出现错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
