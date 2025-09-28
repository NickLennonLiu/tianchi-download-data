#!/usr/bin/env python
"""
AIOps RCA运行脚本
基于调试好的agents运行完整的根因分析
"""

import asyncio
import logging
import json
import sys
import os
from datetime import datetime
from typing import List

# 添加项目路径
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)

from src.enhanced_agent import enhanced_compute_plan_execute
from src.simple_tracing import rca_problem_agent

# 配置日志 - 同时输出到控制台和文件
def setup_logging():
    """设置日志配置，同时输出到控制台和文件"""
    
    # 创建logs目录
    log_dir = os.path.join(project_root, "logs")
    os.makedirs(log_dir, exist_ok=True)
    
    # 生成日志文件名（包含时间戳）
    log_filename = f"aiops_rca_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
    log_filepath = os.path.join(log_dir, log_filename)
    
    # 创建根日志记录器
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # 清除已有的处理器
    for handler in logger.handlers[:]:
        logger.removeHandler(handler)
    
    # 创建格式化器
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # 1. 控制台处理器
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # 2. 文件处理器
    file_handler = logging.FileHandler(log_filepath, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)  # 文件中保存更详细的日志
    file_handler.setFormatter(formatter)
    logger.addHandler(file_handler)
    
    print(f"📝 日志将同时输出到控制台和文件: {log_filepath}")
    return log_filepath

# 设置日志
log_file_path = setup_logging()

def _extract_result_data(result):
    """
    格式适配函数：统一处理ReactAgent和AIOps引擎的不同输出格式
    
    Args:
        result: ReactAgent的字典格式或AIOps引擎的Analysis对象格式
        
    Returns:
        tuple: (root_causes, evidences)
    """
    
    if result is None:
        return [], []
    
    # 检测结果类型并使用相应的访问方式
    if isinstance(result, dict):
        # ReactAgent格式：字典访问
        root_causes = result.get('root_causes', [])
        evidences = result.get('evidences', [])
        
        if log_file_path:  # 避免在测试时的日志问题
            print(f"🔧 检测到ReactAgent字典格式")
            
    elif hasattr(result, 'root_causes') and hasattr(result, 'evidences'):
        # AIOps引擎格式：Analysis对象访问
        root_causes = result.root_causes if result.root_causes else []
        evidences = result.evidences if result.evidences else []
        
        if log_file_path:  # 避免在测试时的日志问题
            print(f"🔧 检测到AIOps引擎Analysis对象格式")
            
    else:
        # 未知格式，尝试通用处理
        print(f"⚠️ 未知结果格式: {type(result)}")
        
        # 尝试字典访问
        try:
            root_causes = result.get('root_causes', []) if hasattr(result, 'get') else []
            evidences = result.get('evidences', []) if hasattr(result, 'get') else []
        except:
            # 尝试对象属性访问
            try:
                root_causes = getattr(result, 'root_causes', [])
                evidences = getattr(result, 'evidences', [])
            except:
                # 最后兜底
                root_causes = []
                evidences = [f"无法解析结果格式: {type(result)}"]
    
    # 确保返回的是列表类型
    if not isinstance(root_causes, list):
        root_causes = [root_causes] if root_causes else []
    if not isinstance(evidences, list):
        evidences = [evidences] if evidences else []
    
    return root_causes, evidences

async def run_single_rca(problem_id: str, time_range: str, candidates: List[str], description: str = "", 
                        local_mode: bool = False, use_react_agent: bool = True):
    """运行单个RCA分析
    
    Args:
        problem_id: 问题ID
        time_range: 时间范围
        candidates: 候选根因列表
        description: 问题描述
        local_mode: 是否使用本地模式
        use_react_agent: True=ReactAgent模式, False=传统AIOps引擎模式
    """
    
    mode_desc = "本地模式" if local_mode else "MCP模式"
    rca_method = "ReactAgent智能推理" if use_react_agent else "传统AIOps专家规则"
    
    print(f"\n🎯 开始RCA分析: {problem_id} ({mode_desc})")
    print(f"   📅 时间范围: {time_range}")
    print(f"   🔍 候选根因: {len(candidates)}个")
    print(f"   📝 问题描述: {description}")
    print(f"   🧠 分析方法: {rca_method}")
    if local_mode:
        print(f"   💾 数据源: 本地缓存文件 (data/problem_{problem_id}/)")
    print("-" * 50)
    
    try:
        start_time = datetime.now()
        
        # Create RCA agent following ARMS documentation pattern
        async with rca_problem_agent(
            problem_id=problem_id,
            time_range=time_range,
            candidates=candidates,
            input_description=description or f"RCA analysis for problem {problem_id}",
            use_aiops=True,  # 启用数据收集和异常检测
            use_react_agent=use_react_agent,  # 🔑 关键参数：选择分析方法
            debug=True,
            local_mode=local_mode  # 传递本地模式参数
        ) as agent:
            # Execute the analysis using the agent (like agent.ainvoke() in docs)
            result = await agent.analyze()
            end_time = datetime.now()
            execution_time = (end_time - start_time).total_seconds()
            
            print(f"\n✅ RCA分析完成 ({execution_time:.2f}秒)")
            
            # 🔧 格式适配：检测结果类型并使用正确的访问方式
            root_causes, evidences = _extract_result_data(result)
            
            print(f"🎯 推荐根因: {root_causes}")
            print(f"📊 证据数量: {len(evidences)}")
            
            # 显示详细结果
            print("\n📋 详细分析结果:")
            for i, root_cause in enumerate(root_causes[:5], 1):
                print(f"   {i}. {root_cause}")
            
            if evidences:
                print(f"\n🔍 关键证据:")
                for i, evidence in enumerate(evidences[:3], 1):
                    print(f"   {i}. {evidence[:100]}..." if len(evidence) > 100 else f"   {i}. {evidence}")
            
            # 保存结果
            result_file = f"results/rca_result_{problem_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            os.makedirs(os.path.dirname(result_file), exist_ok=True)
            
            # Get log file path for the current session
            log_file_path = os.path.join(project_root, f"logs/aiops_rca_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
            
            result_data = {
                'problem_id': problem_id,
                'time_range': time_range,
                'execution_time': execution_time,
                'root_causes': root_causes,
                'evidences': evidences,
                'analysis_timestamp': end_time.isoformat(),
                'log_file_path': log_file_path
            }
            
            with open(result_file, 'w', encoding='utf-8') as f:
                json.dump(result_data, f, ensure_ascii=False, indent=2)
            
            print(f"💾 结果已保存至: {result_file}")
            print(f"📝 完整日志已保存至: {log_file_path}")
            
            return result
        
    except Exception as e:
        print(f"❌ RCA分析失败: {e}")
        import traceback
        traceback.print_exc()
        return None

async def run_batch_rca(problems_file: str, local_mode: bool = False, use_react_agent: bool = True):
    """批量运行RCA分析
    
    Args:
        problems_file: 问题文件路径
        local_mode: 是否使用本地模式
        use_react_agent: True=ReactAgent模式, False=传统AIOps引擎模式
    """
    
    mode_desc = "本地模式" if local_mode else "MCP模式"
    rca_method = "ReactAgent智能推理" if use_react_agent else "传统AIOps专家规则"
    
    print("🚀 批量RCA分析")
    print(f"📊 数据模式: {mode_desc}")
    print(f"🧠 分析方法: {rca_method}")
    print("=" * 60)
    
    try:
        with open(problems_file, 'r', encoding='utf-8') as f:
            problems = []
            for line in f:
                if line.strip():
                    problems.append(json.loads(line.strip()))
        
        print(f"📋 加载了 {len(problems)} 个问题")
        
        successful_count = 0
        
        for i, problem in enumerate(problems, 1):
            print(f"\n📍 处理问题 {i}/{len(problems)}")
            
            result = await run_single_rca(
                problem_id=problem['problem_id'],
                time_range=problem['time_range'], 
                candidates=problem['candidate_root_causes'],
                description=f"Problem {problem['problem_id']} - {problem.get('alarm_rules', [])}",
                local_mode=local_mode,
                use_react_agent=use_react_agent  # 传递分析方法参数
            )
            
            if result:
                successful_count += 1
        
        print(f"\n🎉 批量分析完成!")
        print(f"✅ 成功: {successful_count}/{len(problems)} ({successful_count/len(problems)*100:.1f}%)")
        
    except Exception as e:
        print(f"❌ 批量分析失败: {e}")

async def main():
    """主函数"""
    
    if len(sys.argv) < 2:
        print("📖 使用方法:")
        print("  python run_aiops_rca.py <problems_file> [选项]           # 批量运行")
        print("  python run_aiops_rca.py --single [选项]                 # 单个测试用例")
        print("  python run_aiops_rca.py --demo [选项]                   # 演示模式") 
        print("  python run_aiops_rca.py --help                          # 显示帮助")
        print()
        print("参数说明:")
        print("  --local-mode       使用本地缓存数据而非实时MCP查询")
        print("  --aiops-engine     使用传统AIOps专家规则引擎 (默认: ReactAgent)")
        print("  <problems_file>    问题文件路径，如 dataset/A榜题目.jsonl")
        print()
        print("🧠 分析方法说明:")
        print("  ReactAgent模式     基于异常检测+LLM智能推理 (默认)")
        print("  AIOps引擎模式      基于异常检测+专家规则评分 (--aiops-engine)")
        return
    
    # 解析参数
    args = sys.argv[1:]
    local_mode = '--local-mode' in args
    use_aiops_engine = '--aiops-engine' in args  # 新参数：是否使用传统AIOps引擎
    use_react_agent = not use_aiops_engine       # 默认使用ReactAgent，除非指定使用AIOps引擎
    mode = args[0]
    
    # 移除选项参数以避免干扰文件路径解析
    args = [arg for arg in args if arg not in ['--local-mode', '--aiops-engine']]
    
    if mode == '--help':
        print("📖 AIOps RCA 分析工具使用指南:")
        print()
        print("🔧 模式说明:")
        print("  MCP模式  : 实时从MCP服务器获取监控数据 (默认)")
        print("  本地模式 : 从预下载的本地文件加载数据")
        print()
        print("💡 推荐工作流程:")
        print("  1. 首先运行数据下载脚本：")
        print("     python download_mcp_data.py")
        print("  2. 然后使用本地模式分析：")
        print("     python run_aiops_rca.py --single --local-mode")
        print()
        print("⚡ 本地模式优势:")
        print("  - 分析速度更快 (无网络延迟)")
        print("  - 数据一致性更好 (避免实时查询差异)")
        print("  - 支持离线分析")
        return
    
    elif mode == '--single':
        # 单个测试用例
        await run_single_rca(
            problem_id="004",
            time_range="2025-08-28 20:45:02 ~ 2025-08-28 20:50:02",
            candidates=["ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu","ad.networkLatency", "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure", "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency", "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency", "load-generator.cpu", "load-generator.FloodHomepage", "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency", "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency", "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency", "system.NodeKiller"],
            description="服务报错",
            local_mode=local_mode,
            use_react_agent=use_react_agent
        )
        
    elif mode == '--demo':
        # 演示模式 - 使用A榜题目
        demo_problems = [
            {"problem_id": "004", "time_range": "2025-08-28 20:45:02 ~ 2025-08-28 20:50:02", "candidate_root_causes": ["ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu","ad.networkLatency", "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure", "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency", "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency", "load-generator.cpu", "load-generator.FloodHomepage", "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency", "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency", "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency", "system.NodeKiller"], "alarm_rules": ["overall_error_count"]},
            {"problem_id": "005", "time_range": "2025-08-28 16:14:30 ~ 2025-08-28 16:19:30", "candidate_root_causes": ["ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu","ad.networkLatency", "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure", "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency", "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency", "load-generator.cpu", "load-generator.FloodHomepage", "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency", "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency", "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency", "system.NodeKiller"], "alarm_rules": ["frontend_avg_rt"]},
            {"problem_id": "006", "time_range": "2025-08-28 16:56:20 ~ 2025-08-28 17:01:20", "candidate_root_causes": ["ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu","ad.networkLatency", "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure", "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency", "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency", "load-generator.cpu", "load-generator.FloodHomepage", "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency", "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency", "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency", "system.NodeKiller"], "alarm_rules": ["frontend_avg_rt"]},
            {"problem_id": "007", "time_range": "2025-08-31 12:07:14 ~ 2025-08-31 12:12:14", "candidate_root_causes": ["ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu","ad.networkLatency", "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure", "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency", "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency", "load-generator.cpu", "load-generator.FloodHomepage", "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency", "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency", "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency", "system.NodeKiller"], "alarm_rules": ["overall_error_count"]},
            {"problem_id": "008", "time_range": "2025-08-28 21:13:48 ~ 2025-08-28 21:18:48", "candidate_root_causes": ["ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu","ad.networkLatency", "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure", "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency", "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency", "load-generator.cpu", "load-generator.FloodHomepage", "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency", "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency", "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency", "system.NodeKiller"], "alarm_rules": ["frontend_avg_rt"]},
            {"problem_id": "009", "time_range": "2025-08-29 18:20:22 ~ 2025-08-29 18:35:22", "candidate_root_causes": ["ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu","ad.networkLatency", "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure", "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency", "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency", "load-generator.cpu", "load-generator.FloodHomepage", "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency", "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency", "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency", "system.NodeKiller"], "alarm_rules": ["frontend_avg_rt"]},
            {"problem_id": "010", "time_range": "2025-08-29 17:52:29 ~ 2025-08-29 17:57:29", "candidate_root_causes": ["ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu","ad.networkLatency", "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure", "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency", "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency", "load-generator.cpu", "load-generator.FloodHomepage", "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency", "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency", "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency", "system.NodeKiller"], "alarm_rules": ["overall_error_count"]},
            {"problem_id": "011", "time_range": "2025-08-28 23:18:32 ~ 2025-08-28 23:22:32", "candidate_root_causes": ["ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu","ad.networkLatency", "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure", "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency", "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency", "load-generator.cpu", "load-generator.FloodHomepage", "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency", "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency", "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency", "system.NodeKiller"], "alarm_rules": ["frontend_avg_rt"]},
            {"problem_id": "012", "time_range": "2025-08-29 15:11:12 ~ 2025-08-29 15:26:12", "candidate_root_causes": ["ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu","ad.networkLatency", "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure", "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency", "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency", "load-generator.cpu", "load-generator.FloodHomepage", "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency", "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency", "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency", "system.NodeKiller"], "alarm_rules": ["overall_error_count"]},
            {"problem_id": "013", "time_range": "2025-08-29 15:38:29 ~ 2025-08-29 15:53:29", "candidate_root_causes": ["ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu","ad.networkLatency", "cart.Failure", "cart.cpu", "checkout.cpu", "checkout.Failure", "image-provider.cpu", "image-provider.memory", "image-provider.networkLatency", "inventory.Failure", "inventory.cpu", "inventory.memory", "inventory.networkLatency", "load-generator.cpu", "load-generator.FloodHomepage", "payment.Failure", "payment.Unreachable", "payment.cpu", "payment.memory", "payment.networkLatency", "product-catalog.Failure", "product-catalog.cpu", "product-catalog.memory", "product-catalog.networkLatency", "recommendation.CacheFailure", "recommendation.Failure", "recommendation.cpu", "recommendation.memory", "recommendation.networkLatency", "system.NodeKiller"], "alarm_rules": ["overall_error_count"]}
        ]        
        for problem in demo_problems:
            await run_single_rca(
                problem_id=problem["problem_id"],
                time_range=problem["time_range"],
                candidates=problem["candidate_root_causes"],
                description=str(problem["alarm_rules"]),
                local_mode=local_mode,
                use_react_agent=use_react_agent
            )
            
    else:
        # 批量模式
        problems_file = args[0]  # 使用过滤后的args
        if not os.path.exists(problems_file):
            print(f"❌ 文件不存在: {problems_file}")
            return
            
        await run_batch_rca(problems_file, local_mode, use_react_agent)

if __name__ == "__main__":
    asyncio.run(main())
