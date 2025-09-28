#!/usr/bin/env python3
"""
测试基于异常的ReactAgent RCA分析功能
演示如何使用新的智能分析方法，避免复杂规则配置
"""

import sys
import os
import asyncio
import json
from datetime import datetime

# 添加项目路径
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.append(project_root)

from src.enhanced_agent import enhanced_compute_plan_execute


async def test_react_agent_rca(problem_id: str = "005"):
    """测试基于异常的ReactAgent RCA分析"""
    
    print(f"🧪 测试基于异常的ReactAgent RCA分析")
    print("=" * 80)
    print(f"🎯 测试问题: {problem_id}")
    print(f"🎯 方法: 直接基于异常检测结果进行智能推理")
    print()
    
    # 测试用例配置
    test_cases = {
        "004": {
            "time_range": "2025-08-28 20:45:02 ~ 2025-08-28 20:50:02",
            "description": "系统故障，预期有广泛的异常"
        },
        "005": {
            "time_range": "2025-08-28 16:14:30 ~ 2025-08-28 16:19:30", 
            "description": "ad服务问题，预期CPU相关异常"
        },
        "006": {
            "time_range": "2025-08-28 16:56:20 ~ 2025-08-28 17:01:20",
            "description": "cart服务问题"
        },
        "008": {
            "time_range": "2025-08-28 16:30:48 ~ 2025-08-28 16:35:48",
            "description": "ad服务问题，预期CPU相关异常"
        }
    }
    
    if problem_id not in test_cases:
        print(f"❌ 未知问题ID: {problem_id}")
        print(f"支持的问题ID: {list(test_cases.keys())}")
        return False
    
    test_case = test_cases[problem_id]
    
    # 候选根因
    candidate_root_causes = [
        "ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu", "ad.networkLatency",
        "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure",
        "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency",
        "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency",
        "load-generator.cpu", "load-generator.FloodHomepage",
        "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency",
        "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency",
        "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency",
        "system.NodeKiller"
    ]
    
    print(f"📋 测试配置:")
    print(f"   问题ID: {problem_id}")
    print(f"   时间范围: {test_case['time_range']}")
    print(f"   描述: {test_case['description']}")
    print(f"   候选根因数量: {len(candidate_root_causes)}")
    print()
    
    try:
        print("🚀 开始ReactAgent智能RCA分析...")
        start_time = datetime.now()
        
        # 使用新的基于异常的ReactAgent方法
        analysis = await enhanced_compute_plan_execute(
            time_range=test_case['time_range'],
            candidate_root_causes=candidate_root_causes,
            input_description=f"分析问题{problem_id}: {test_case['description']}",
            problem_id=problem_id,
            use_react_agent=True,  # 关键：启用新的ReactAgent方法
            debug=True,
            local_mode=False  # 使用真实MCP数据
        )
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        print("\n" + "=" * 80)
        print("🎉 ReactAgent智能RCA分析完成！")
        print("=" * 80)
        
        print(f"📊 执行信息:")
        print(f"   执行时间: {duration:.2f}秒")
        print(f"   问题ID: {problem_id}")
        
        print(f"\n🎯 分析结果:")
        print(f"   根因数量: {len(analysis.root_causes)}")
        print(f"   识别根因: {analysis.root_causes}")
        
        print(f"\n📄 支撑证据:")
        for i, evidence in enumerate(analysis.evidences, 1):
            print(f"   {i}. {evidence}")
        
        # 与标准答案对比（如果有的话）
        try:
            with open(os.path.join(project_root, "dataset", "B榜答案.jsonl"), 'r', encoding='utf-8') as f:
                for line in f:
                    answer_data = json.loads(line.strip())
                    if answer_data["problem_id"] == problem_id:
                        standard_answer = answer_data["root_causes"]
                        
                        print(f"\n📋 标准答案对比:")
                        print(f"   标准答案: {standard_answer}")
                        print(f"   我们的结果: {analysis.root_causes}")
                        
                        # 简单匹配检查
                        matches = set(analysis.root_causes) & set(standard_answer)
                        if matches:
                            print(f"   ✅ 部分匹配: {list(matches)}")
                        else:
                            print(f"   ❌ 无直接匹配")
                        break
        except Exception as e:
            print(f"   标准答案对比失败: {e}")
        
        # 保存结果
        result_data = {
            "problem_id": problem_id,
            "method": "ReactAgent_AnomalyBased",
            "time_range": test_case['time_range'],
            "execution_time": duration,
            "root_causes": analysis.root_causes,
            "evidences": analysis.evidences,
            "analysis_timestamp": datetime.now().isoformat()
        }
        
        result_filename = f"react_agent_rca_result_{problem_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        result_path = os.path.join(project_root, "results", result_filename)
        
        with open(result_path, 'w', encoding='utf-8') as f:
            json.dump(result_data, f, ensure_ascii=False, indent=2)
        
        print(f"\n📁 结果已保存: {result_filename}")
        print("\n🎊 测试成功完成！")
        
        return True
        
    except Exception as e:
        print(f"\n❌ ReactAgent RCA分析失败: {e}")
        import traceback
        traceback.print_exc()
        return False


async def compare_methods(problem_id: str = "005"):
    """对比传统方法和新的ReactAgent方法"""
    
    print(f"🔄 方法对比测试: 问题{problem_id}")
    print("=" * 80)
    
    test_cases = {
        "005": {
            "time_range": "2025-08-28 16:14:30 ~ 2025-08-28 16:19:30",
            "expected_root_cause": "ad.cpu"
        }
    }
    
    if problem_id not in test_cases:
        print(f"❌ 对比测试暂不支持问题{problem_id}")
        return
    
    test_case = test_cases[problem_id]
    candidate_root_causes = [
        "ad.Failure", "ad.cpu", "ad.networkLatency",
        "cart.Failure", "cart.cpu"
    ]
    
    print(f"📋 对比配置:")
    print(f"   问题: {problem_id}")
    print(f"   时间范围: {test_case['time_range']}")
    print(f"   预期根因: {test_case['expected_root_cause']}")
    print()
    
    try:
        # 方法1: 传统AIOps方法
        print("🔍 方法1: 传统AIOps引擎...")
        result1 = await enhanced_compute_plan_execute(
            time_range=test_case['time_range'],
            candidate_root_causes=candidate_root_causes,
            problem_id=f"{problem_id}_traditional",
            use_react_agent=False,  # 使用传统方法
            use_aiops=True,
            debug=False
        )
        
        print(f"   传统方法结果: {result1.root_causes}")
        
        # 方法2: 新的ReactAgent方法
        print("\n🧠 方法2: ReactAgent异常分析...")
        result2 = await enhanced_compute_plan_execute(
            time_range=test_case['time_range'],
            candidate_root_causes=candidate_root_causes,
            problem_id=f"{problem_id}_react",
            use_react_agent=True,  # 使用新方法
            debug=False
        )
        
        print(f"   ReactAgent结果: {result2.root_causes}")
        
        # 对比结果
        print(f"\n📊 方法对比结果:")
        print(f"   预期根因: {test_case['expected_root_cause']}")
        print(f"   传统方法: {result1.root_causes}")
        print(f"   ReactAgent: {result2.root_causes}")
        
        # 准确性评估
        expected = test_case['expected_root_cause']
        traditional_match = expected in result1.root_causes
        react_match = expected in result2.root_causes
        
        print(f"\n🎯 准确性评估:")
        print(f"   传统方法: {'✅ 匹配' if traditional_match else '❌ 不匹配'}")
        print(f"   ReactAgent: {'✅ 匹配' if react_match else '❌ 不匹配'}")
        
        if react_match and not traditional_match:
            print(f"   🏆 ReactAgent表现更好！")
        elif traditional_match and not react_match:
            print(f"   📋 传统方法表现更好")
        elif react_match and traditional_match:
            print(f"   🤝 两种方法都准确")
        else:
            print(f"   ⚠️  两种方法都需要改进")
            
    except Exception as e:
        print(f"❌ 方法对比失败: {e}")


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="测试基于异常的ReactAgent RCA分析")
    parser.add_argument("--problem", default="005", help="问题ID (004, 005, 006, 008)")
    parser.add_argument("--compare", action="store_true", help="对比传统方法和ReactAgent方法")
    
    args = parser.parse_args()
    
    if args.compare:
        asyncio.run(compare_methods(args.problem))
    else:
        asyncio.run(test_react_agent_rca(args.problem))
