#!/usr/bin/env python
"""
AIOps RCA运行脚本
基于调试好的agents运行完整的根因分析
支持断点续传功能
"""

import asyncio
import logging
import json
import sys
import os
import glob
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path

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

class ProgressManager:
    """断点续传进度管理器"""
    
    def __init__(self, progress_file: str = ".rca_progress.json"):
        self.progress_file = progress_file
        self.data = self._load_progress()
        
    def _load_progress(self) -> Dict:
        """加载进度数据"""
        try:
            if os.path.exists(self.progress_file):
                with open(self.progress_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"⚠️ 加载进度文件失败: {e}")
        
        # 返回默认进度结构
        return {
            "session_id": f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
            "problems_file": "",
            "total_problems": 0,
            "completed": 0,
            "failed": 0,
            "skipped": 0,
            "start_time": datetime.now().isoformat(),
            "last_update": datetime.now().isoformat(),
            "progress": {}
        }
    
    def _save_progress(self):
        """保存进度数据"""
        try:
            self.data["last_update"] = datetime.now().isoformat()
            with open(self.progress_file, 'w', encoding='utf-8') as f:
                json.dump(self.data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"⚠️ 保存进度文件失败: {e}")
    
    def initialize_session(self, problems_file: str, problems: List[Dict]):
        """初始化新的分析会话"""
        self.data.update({
            "problems_file": problems_file,
            "total_problems": len(problems),
            "completed": 0,
            "failed": 0,
            "skipped": 0,
            "start_time": datetime.now().isoformat(),
        })
        
        # 初始化所有问题状态
        for problem in problems:
            problem_id = problem['problem_id']
            if problem_id not in self.data["progress"]:
                self.data["progress"][problem_id] = {
                    "status": "pending",
                    "attempts": 0,
                    "result_file": None,
                    "error": None,
                    "timestamp": None
                }
        
        self._save_progress()
    
    def update_problem_status(self, problem_id: str, status: str, **kwargs):
        """更新问题状态"""
        if problem_id not in self.data["progress"]:
            self.data["progress"][problem_id] = {"attempts": 0}
        
        self.data["progress"][problem_id].update({
            "status": status,
            "timestamp": datetime.now().isoformat(),
            **kwargs
        })
        
        # 更新统计计数
        self._update_counters()
        self._save_progress()
    
    def _update_counters(self):
        """更新统计计数器"""
        completed = sum(1 for p in self.data["progress"].values() if p["status"] == "success")
        failed = sum(1 for p in self.data["progress"].values() if p["status"] == "failed")
        skipped = sum(1 for p in self.data["progress"].values() if p["status"] == "skipped")
        
        self.data.update({
            "completed": completed,
            "failed": failed, 
            "skipped": skipped
        })
    
    def get_pending_problems(self, retry_failed: bool = False) -> List[str]:
        """获取待处理的问题列表"""
        pending = []
        for problem_id, info in self.data["progress"].items():
            if info["status"] == "pending":
                pending.append(problem_id)
            elif retry_failed and info["status"] == "failed":
                pending.append(problem_id)
        return pending
    
    def get_progress_summary(self) -> Dict:
        """获取进度摘要"""
        return {
            "total": self.data["total_problems"],
            "completed": self.data["completed"],
            "failed": self.data["failed"],
            "skipped": self.data["skipped"],
            "remaining": self.data["total_problems"] - self.data["completed"] - self.data["failed"] - self.data["skipped"]
        }

def check_result_integrity(problem_id: str) -> Tuple[bool, Optional[str]]:
    """
    检查结果文件完整性
    
    Returns:
        Tuple[bool, Optional[str]]: (是否完整, 结果文件路径)
    """
    # 查找最新的结果文件
    pattern = f"results/rca_result_{problem_id}_*.json"
    result_files = glob.glob(pattern)
    
    if not result_files:
        return False, None
    
    # 按时间戳排序，获取最新文件
    result_files.sort(key=lambda x: os.path.getmtime(x), reverse=True)
    latest_file = result_files[0]
    
    try:
        with open(latest_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 检查必要字段
        required_fields = ['problem_id', 'root_causes', 'evidences', 'execution_time']
        for field in required_fields:
            if field not in data:
                return False, latest_file
        
        # 检查execution_time > 0（表示成功执行）
        if not isinstance(data.get('execution_time'), (int, float)) or data['execution_time'] <= 0:
            return False, latest_file
            
        # 检查root_causes不为空（至少有分析结果）
        if not data.get('root_causes'):
            return False, latest_file
            
        return True, latest_file
        
    except (json.JSONDecodeError, IOError) as e:
        print(f"⚠️ 检查结果文件失败 {latest_file}: {e}")
        return False, latest_file

def display_progress_info(progress_manager: ProgressManager):
    """显示进度信息"""
    summary = progress_manager.get_progress_summary()
    
    print(f"\n📊 执行进度统计:")
    print(f"   总计问题: {summary['total']}")
    print(f"   ✅ 已完成: {summary['completed']}")
    print(f"   ❌ 失败: {summary['failed']}")
    print(f"   ⏭️  跳过: {summary['skipped']}")
    print(f"   ⏳ 剩余: {summary['remaining']}")
    
    if summary['total'] > 0:
        progress_percent = (summary['completed'] + summary['skipped']) / summary['total'] * 100
        print(f"   📈 完成度: {progress_percent:.1f}%")
    
    print("-" * 50)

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

async def run_batch_rca(problems_file: str, local_mode: bool = False, use_react_agent: bool = True, 
                       resume: bool = False, retry_failed: bool = False, force_problems: List[str] = None):
    """批量运行RCA分析 - 支持断点续传
    
    Args:
        problems_file: 问题文件路径
        local_mode: 是否使用本地模式
        use_react_agent: True=ReactAgent模式, False=传统AIOps引擎模式
        resume: 是否启用断点续传
        retry_failed: 是否重试失败的任务
        force_problems: 强制重新执行的问题列表
    """
    
    mode_desc = "本地模式" if local_mode else "MCP模式"
    rca_method = "ReactAgent智能推理" if use_react_agent else "传统AIOps专家规则"
    
    print("🚀 批量RCA分析")
    print(f"📊 数据模式: {mode_desc}")
    print(f"🧠 分析方法: {rca_method}")
    if resume:
        print(f"🔄 断点续传: 启用")
    if retry_failed:
        print(f"🔁 重试失败: 启用")
    if force_problems:
        print(f"🔧 强制执行: {len(force_problems)}个问题")
    print("=" * 60)
    
    # 初始化进度管理器
    progress_manager = ProgressManager()
    
    try:
        # 加载问题文件
        with open(problems_file, 'r', encoding='utf-8') as f:
            problems = []
            for line in f:
                if line.strip():
                    problems.append(json.loads(line.strip()))
        
        print(f"📋 加载了 {len(problems)} 个问题")
        
        # 初始化或更新会话
        if not resume or not progress_manager.data.get("problems_file"):
            print("🆕 初始化新的分析会话")
            progress_manager.initialize_session(problems_file, problems)
        else:
            print(f"🔄 恢复会话: {progress_manager.data['session_id']}")
            # 检查问题文件是否匹配
            if progress_manager.data["problems_file"] != problems_file:
                print(f"⚠️ 问题文件不匹配，重新初始化会话")
                progress_manager.initialize_session(problems_file, problems)
        
        # 显示当前进度
        display_progress_info(progress_manager)
        
        # 分析已完成的问题
        problems_to_process = []
        skipped_count = 0
        
        for problem in problems:
            problem_id = problem['problem_id']
            
            # 检查是否强制重新执行
            if force_problems and problem_id in force_problems:
                print(f"🔧 强制重新执行: {problem_id}")
                progress_manager.update_problem_status(problem_id, "pending")
                problems_to_process.append(problem)
                continue
            
            # 检查结果文件完整性
            is_complete, result_file = check_result_integrity(problem_id)
            
            if is_complete and resume:
                print(f"⏭️ 跳过已完成: {problem_id} ({os.path.basename(result_file)})")
                progress_manager.update_problem_status(problem_id, "skipped", result_file=result_file)
                skipped_count += 1
                continue
            
            # 检查是否需要重试失败的任务
            problem_status = progress_manager.data["progress"].get(problem_id, {}).get("status", "pending")
            if problem_status == "failed" and not retry_failed:
                print(f"⏭️ 跳过失败任务: {problem_id} (使用 --retry-failed 重试)")
                skipped_count += 1
                continue
            
            problems_to_process.append(problem)
        
        print(f"\n📊 执行计划:")
        print(f"   待处理问题: {len(problems_to_process)}")
        print(f"   跳过问题: {skipped_count}")
        print("-" * 50)
        
        # 执行分析
        successful_count = 0
        failed_count = 0
        
        for i, problem in enumerate(problems_to_process, 1):
            problem_id = problem['problem_id']
            
            print(f"\n📍 处理问题 {i}/{len(problems_to_process)}: {problem_id}")
            
            # 更新状态为运行中
            progress_manager.update_problem_status(problem_id, "running")
            
            try:
                result = await run_single_rca(
                    problem_id=problem['problem_id'],
                    time_range=problem['time_range'], 
                    candidates=problem['candidate_root_causes'],
                    description=f"Problem {problem['problem_id']} - {problem.get('alarm_rules', [])}",
                    local_mode=local_mode,
                    use_react_agent=use_react_agent
                )
                
                if result:
                    # 查找生成的结果文件
                    _, result_file = check_result_integrity(problem_id)
                    progress_manager.update_problem_status(
                        problem_id, "success", 
                        result_file=result_file,
                        attempts=progress_manager.data["progress"][problem_id].get("attempts", 0) + 1
                    )
                    successful_count += 1
                    print(f"✅ {problem_id} 分析成功")
                else:
                    progress_manager.update_problem_status(
                        problem_id, "failed",
                        error="分析返回空结果",
                        attempts=progress_manager.data["progress"][problem_id].get("attempts", 0) + 1
                    )
                    failed_count += 1
                    print(f"❌ {problem_id} 分析失败")
                    
            except Exception as e:
                progress_manager.update_problem_status(
                    problem_id, "failed",
                    error=str(e),
                    attempts=progress_manager.data["progress"][problem_id].get("attempts", 0) + 1
                )
                failed_count += 1
                print(f"❌ {problem_id} 分析异常: {e}")
            
            # 显示实时进度
            if i % 5 == 0 or i == len(problems_to_process):
                display_progress_info(progress_manager)
        
        # 最终统计
        final_summary = progress_manager.get_progress_summary()
        
        print(f"\n🎉 批量分析完成!")
        print(f"📊 最终统计:")
        print(f"   总计问题: {final_summary['total']}")
        print(f"   ✅ 成功: {final_summary['completed']}")
        print(f"   ❌ 失败: {final_summary['failed']}")
        print(f"   ⏭️ 跳过: {final_summary['skipped']}")
        
        if final_summary['total'] > 0:
            success_rate = final_summary['completed'] / final_summary['total'] * 100
            print(f"   📈 成功率: {success_rate:.1f}%")
        
        print(f"\n📝 进度文件保存至: {progress_manager.progress_file}")
        
    except Exception as e:
        print(f"❌ 批量分析失败: {e}")
        import traceback
        traceback.print_exc()

async def main():
    """主函数"""
    
    if len(sys.argv) < 2:
        print("📖 使用方法:")
        print("  python run_aiops_rca.py <problems_file> [选项]           # 批量运行")
        print("  python run_aiops_rca.py --single [选项]                 # 单个测试用例")
        print("  python run_aiops_rca.py --demo [选项]                   # 演示模式") 
        print("  python run_aiops_rca.py --help                          # 显示帮助")
        print()
        print("🔧 基础参数:")
        print("  --local-mode       使用本地缓存数据而非实时MCP查询")
        print("  --aiops-engine     使用传统AIOps专家规则引擎 (默认: ReactAgent)")
        print("  <problems_file>    问题文件路径，如 dataset/A榜题目.jsonl")
        print()
        print("🔄 断点续传参数:")
        print("  --resume           启用断点续传，跳过已完成的问题")
        print("  --retry-failed     重新执行失败的问题")
        print("  --force-problem    强制重新执行指定问题 (如: --force-problem 004,007)")
        print("  --progress         仅显示当前进度信息，不执行分析")
        print()
        print("🧠 分析方法说明:")
        print("  ReactAgent模式     基于异常检测+LLM智能推理 (默认)")
        print("  AIOps引擎模式      基于异常检测+专家规则评分 (--aiops-engine)")
        print()
        print("💡 使用示例:")
        print("  # 新执行")
        print("  uv run python run_aiops_rca.py dataset/A榜题目.jsonl --local-mode")
        print("  # 断点续传")
        print("  uv run python run_aiops_rca.py dataset/A榜题目.jsonl --resume --local-mode")
        print("  # 重试失败")
        print("  uv run python run_aiops_rca.py dataset/A榜题目.jsonl --resume --retry-failed --local-mode")
        print("  # 强制重新执行指定问题")
        print("  uv run python run_aiops_rca.py dataset/A榜题目.jsonl --force-problem 004,007 --local-mode")
        print("  # 查看进度")
        print("  uv run python run_aiops_rca.py --progress")
        return
    
    # 解析参数
    args = sys.argv[1:]
    
    # 基础参数
    local_mode = '--local-mode' in args
    use_aiops_engine = '--aiops-engine' in args
    use_react_agent = not use_aiops_engine
    
    # 断点续传参数
    resume = '--resume' in args
    retry_failed = '--retry-failed' in args
    progress_only = '--progress' in args
    
    # 解析强制执行的问题列表
    force_problems = None
    for arg in args:
        if arg.startswith('--force-problem'):
            if '=' in arg:
                force_str = arg.split('=', 1)[1]
            else:
                # 查找下一个参数
                try:
                    idx = args.index(arg)
                    if idx + 1 < len(args) and not args[idx + 1].startswith('--'):
                        force_str = args[idx + 1]
                    else:
                        force_str = ""
                except (ValueError, IndexError):
                    force_str = ""
            
            if force_str:
                force_problems = [p.strip() for p in force_str.split(',') if p.strip()]
            break
    
    mode = args[0] if args else ""
    
    # 移除选项参数以避免干扰文件路径解析
    option_params = ['--local-mode', '--aiops-engine', '--resume', '--retry-failed', '--progress']
    # 添加 --force-problem 相关参数的移除
    args_filtered = []
    i = 0
    while i < len(args):
        arg = args[i]
        if arg in option_params:
            i += 1
        elif arg.startswith('--force-problem'):
            if '=' not in arg and i + 1 < len(args) and not args[i + 1].startswith('--'):
                i += 2  # 跳过参数值
            else:
                i += 1
        else:
            args_filtered.append(arg)
            i += 1
    args = args_filtered
    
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
        print("⚡ 断点续传特性:")
        print("  - 自动检测已完成的问题并跳过")
        print("  - 维护详细的进度状态文件")
        print("  - 支持失败任务重试")
        print("  - 可强制重新执行指定问题")
        print()
        print("⚡ 本地模式优势:")
        print("  - 分析速度更快 (无网络延迟)")
        print("  - 数据一致性更好 (避免实时查询差异)")
        print("  - 支持离线分析")
        return
    
    elif mode == '--progress':
        # 仅显示进度信息
        progress_manager = ProgressManager()
        if not progress_manager.data.get("problems_file"):
            print("📋 未找到活动的分析会话")
            return
            
        print("📊 当前分析会话信息:")
        print(f"   会话ID: {progress_manager.data.get('session_id', 'N/A')}")
        print(f"   问题文件: {progress_manager.data.get('problems_file', 'N/A')}")
        print(f"   开始时间: {progress_manager.data.get('start_time', 'N/A')}")
        print(f"   最后更新: {progress_manager.data.get('last_update', 'N/A')}")
        
        display_progress_info(progress_manager)
        
        # 显示详细状态
        print("\n📋 详细问题状态:")
        for problem_id, info in sorted(progress_manager.data.get("progress", {}).items()):
            status_icon = {"success": "✅", "failed": "❌", "running": "🔄", "pending": "⏳", "skipped": "⏭️"}.get(info.get("status", "pending"), "❓")
            print(f"   {status_icon} {problem_id}: {info.get('status', 'pending')}")
            if info.get("error"):
                print(f"      错误: {info['error']}")
            if info.get("result_file"):
                print(f"      结果: {os.path.basename(info['result_file'])}")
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
            
        await run_batch_rca(
            problems_file=problems_file, 
            local_mode=local_mode, 
            use_react_agent=use_react_agent,
            resume=resume,
            retry_failed=retry_failed,
            force_problems=force_problems
        )

if __name__ == "__main__":
    asyncio.run(main())
