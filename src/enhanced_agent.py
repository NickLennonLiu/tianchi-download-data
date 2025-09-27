#!/usr/bin/env python
"""
增强版Agent - 集成AIOps引擎的新入口点
方案A渐进式优化的主要接口
"""

import asyncio
import logging
from datetime import datetime
from typing import List, Any, Dict

from .aiops_engine.integration_adapter import AIOpsIntegrationAdapter


async def enhanced_compute_plan_execute(
    time_range: str,
    candidate_root_causes: List[str],
    input_description: str = "Investigate system failure and identify root causes",
    problem_id: str = "unknown",
    use_aiops: bool = True,
    debug: bool = False,
    local_mode: bool = False
) -> Any:
    """增强版的计算分析函数
    
    这是方案A的主要入口点，可以选择使用AIOps引擎或回退到原始方法
    
    Args:
        time_range: 时间范围，如 "2025-08-28 15:08:03 ~ 2025-08-28 15:13:03"
        candidate_root_causes: 候选根因列表
        input_description: 问题描述
        problem_id: 问题ID
        use_aiops: 是否使用AIOps引擎
        debug: 调试模式
        local_mode: 是否使用本地模式数据
        
    Returns:
        Analysis对象，与原始框架兼容
    """
    
    logger = logging.getLogger(__name__)
    
    mode_desc = "本地模式" if local_mode else "MCP模式"
    logger.info(f"🚀 Enhanced计算分析开始")
    logger.info(f"   Use AIOps: {use_aiops}")
    logger.info(f"   Data Mode: {mode_desc}")
    logger.info(f"   Problem: {problem_id}")
    logger.info(f"   Time Range: {time_range}")
    logger.info(f"   Candidates: {candidate_root_causes}")
    
    if use_aiops:
        try:
            # 使用AIOps引擎进行分析
            adapter = AIOpsIntegrationAdapter(debug=debug, local_mode=local_mode, problem_id=problem_id)
            
            result = await adapter.enhanced_root_cause_analysis(
                time_range=time_range,
                candidate_root_causes=candidate_root_causes,
                input_description=input_description,
                problem_id=problem_id
            )
            
            logger.info("✅ AIOps分析完成")
            return result
            
        except Exception as e:
            logger.error(f"❌ AIOps分析失败，回退到原始方法: {e}")
            
            # 回退到原始方法
            from .agent import compute_plan_execute as original_compute
            return await original_compute(
                None,  # workflow 参数
                time_range,
                candidate_root_causes,
                input_description,
                problem_id
            )
    
    else:
        # 直接使用原始方法
        logger.info("使用原始计算方法")
        from .agent import compute_plan_execute as original_compute
        return await original_compute(
            None,  # workflow 参数
            time_range,
            candidate_root_causes,
            input_description,
            problem_id
        )


class EnhancedPerformanceMonitor:
    """增强版性能监控器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.comparison_stats = {
            'aiops_analyses': 0,
            'original_analyses': 0,
            'aiops_avg_time': 0.0,
            'original_avg_time': 0.0,
            'aiops_success_rate': 0.0,
            'original_success_rate': 0.0
        }
    
    async def benchmark_comparison(self, test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
        """基准测试对比AIOps vs 原始方法"""
        
        self.logger.info(f"🔬 开始基准测试，{len(test_cases)}个测试用例")
        
        aiops_results = []
        original_results = []
        
        for i, test_case in enumerate(test_cases):
            self.logger.info(f"测试用例 {i+1}/{len(test_cases)}: {test_case.get('problem_id', f'test_{i}')}")
            
            # 测试AIOps方法
            aiops_start = datetime.now()
            try:
                aiops_result = await enhanced_compute_plan_execute(
                    time_range=test_case['time_range'],
                    candidate_root_causes=test_case['candidates'],
                    problem_id=test_case.get('problem_id', f'test_{i}'),
                    use_aiops=True
                )
                aiops_time = (datetime.now() - aiops_start).total_seconds()
                aiops_results.append({
                    'success': True,
                    'time': aiops_time,
                    'result': aiops_result
                })
            except Exception as e:
                aiops_time = (datetime.now() - aiops_start).total_seconds()
                aiops_results.append({
                    'success': False,
                    'time': aiops_time,
                    'error': str(e)
                })
            
            # 等待一小段时间避免资源竞争
            await asyncio.sleep(1)
            
            # 测试原始方法
            original_start = datetime.now()
            try:
                original_result = await enhanced_compute_plan_execute(
                    time_range=test_case['time_range'],
                    candidate_root_causes=test_case['candidates'],
                    problem_id=test_case.get('problem_id', f'test_{i}'),
                    use_aiops=False
                )
                original_time = (datetime.now() - original_start).total_seconds()
                original_results.append({
                    'success': True,
                    'time': original_time,
                    'result': original_result
                })
            except Exception as e:
                original_time = (datetime.now() - original_start).total_seconds()
                original_results.append({
                    'success': False,
                    'time': original_time,
                    'error': str(e)
                })
        
        # 计算统计结果
        return self._calculate_benchmark_stats(aiops_results, original_results)
    
    def _calculate_benchmark_stats(self, aiops_results: List[Dict], 
                                  original_results: List[Dict]) -> Dict[str, Any]:
        """计算基准测试统计"""
        
        # AIOps统计
        aiops_successes = [r for r in aiops_results if r['success']]
        aiops_success_rate = len(aiops_successes) / len(aiops_results) if aiops_results else 0
        aiops_avg_time = sum(r['time'] for r in aiops_successes) / len(aiops_successes) if aiops_successes else 0
        
        # 原始方法统计
        original_successes = [r for r in original_results if r['success']]
        original_success_rate = len(original_successes) / len(original_results) if original_results else 0
        original_avg_time = sum(r['time'] for r in original_successes) / len(original_successes) if original_successes else 0
        
        # 性能比较
        speedup = original_avg_time / aiops_avg_time if aiops_avg_time > 0 else 0
        
        stats = {
            'test_cases_count': len(aiops_results),
            'aiops_performance': {
                'success_rate': aiops_success_rate,
                'avg_execution_time': aiops_avg_time,
                'total_successes': len(aiops_successes)
            },
            'original_performance': {
                'success_rate': original_success_rate,
                'avg_execution_time': original_avg_time,
                'total_successes': len(original_successes)
            },
            'comparison': {
                'speedup_ratio': speedup,
                'success_rate_improvement': aiops_success_rate - original_success_rate,
                'time_improvement_percentage': ((original_avg_time - aiops_avg_time) / original_avg_time * 100) if original_avg_time > 0 else 0
            }
        }
        
        return stats
