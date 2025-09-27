#!/usr/bin/env python3
"""
RCA结果汇总脚本
汇总所有RCA分析结果，按问题分组，展示最终诊断结果
"""

import os
import json
import glob
from datetime import datetime
from typing import Dict, List, Any
from collections import defaultdict
import statistics


def load_all_rca_results(results_dir: str) -> Dict[str, List[Dict[str, Any]]]:
    """加载所有RCA结果文件，按问题ID分组"""
    
    results_by_problem = defaultdict(list)
    
    # 查找所有rca_result_*.json文件
    pattern = os.path.join(results_dir, "rca_result_*.json")
    result_files = glob.glob(pattern)
    
    print(f"🔍 发现 {len(result_files)} 个RCA结果文件")
    
    for file_path in sorted(result_files):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                result = json.load(f)
            
            problem_id = result.get('problem_id', 'unknown')
            result['file_name'] = os.path.basename(file_path)
            results_by_problem[problem_id].append(result)
            
        except Exception as e:
            print(f"❌ 读取文件失败 {file_path}: {e}")
    
    return dict(results_by_problem)


def get_latest_result_for_problem(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """获取某个问题的最新RCA结果"""
    if not results:
        return None
    
    # 按分析时间戳排序，取最新的
    sorted_results = sorted(results, key=lambda x: x.get('analysis_timestamp', ''), reverse=True)
    return sorted_results[0]


def extract_confidence_from_evidence(evidences: List[str]) -> float:
    """从证据中提取置信度"""
    for evidence in evidences:
        if "置信度" in evidence and "(" in evidence:
            try:
                # 提取类似 "payment.Failure (置信度: 0.34)" 中的数值
                parts = evidence.split("置信度:")
                if len(parts) > 1:
                    confidence_str = parts[1].strip().rstrip(")")
                    return float(confidence_str)
            except:
                continue
    return 0.0


def categorize_confidence(confidence: float) -> str:
    """将置信度分类"""
    if confidence >= 0.7:
        return "🟢 高置信度"
    elif confidence >= 0.4:
        return "🟡 中等置信度"  
    elif confidence >= 0.2:
        return "🟠 低置信度"
    else:
        return "🔴 极低置信度"


def categorize_root_cause(root_cause: str) -> str:
    """根据根因类型分类"""
    if "Failure" in root_cause:
        return "💥 服务故障"
    elif "cpu" in root_cause.lower():
        return "🖥️  CPU问题" 
    elif "memory" in root_cause.lower():
        return "🧠 内存问题"
    elif "networkLatency" in root_cause:
        return "🌐 网络延迟"
    elif "LargeGc" in root_cause:
        return "🗑️  GC问题"
    else:
        return "⚠️  其他问题"


def create_summary_report(results_by_problem: Dict[str, List[Dict[str, Any]]]) -> str:
    """创建汇总报告"""
    
    report_lines = []
    report_lines.append("=" * 80)
    report_lines.append("🎯 RCA分析结果汇总报告")
    report_lines.append("=" * 80)
    report_lines.append(f"📅 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"📊 分析问题数: {len(results_by_problem)}")
    
    # 统计信息
    total_runs = sum(len(results) for results in results_by_problem.values())
    report_lines.append(f"🔄 总分析次数: {total_runs}")
    report_lines.append("")
    
    # 按问题ID排序
    sorted_problems = sorted(results_by_problem.keys())
    
    # 详细结果
    report_lines.append("📋 详细分析结果:")
    report_lines.append("-" * 80)
    
    summary_stats = {
        'high_confidence': 0,
        'medium_confidence': 0, 
        'low_confidence': 0,
        'very_low_confidence': 0,
        'root_cause_types': defaultdict(int),
        'services_affected': set(),
        'total_execution_time': 0
    }
    
    for problem_id in sorted_problems:
        results = results_by_problem[problem_id]
        latest_result = get_latest_result_for_problem(results)
        
        if not latest_result:
            continue
            
        report_lines.append(f"\n🔸 问题 {problem_id}")
        report_lines.append(f"   时间范围: {latest_result.get('time_range', 'N/A')}")
        report_lines.append(f"   分析次数: {len(results)}")
        report_lines.append(f"   执行时间: {latest_result.get('execution_time', 0):.2f}秒")
        
        # 根因分析
        root_causes = latest_result.get('root_causes', [])
        if root_causes:
            report_lines.append(f"   🎯 根因诊断: {', '.join(root_causes)}")
            
            # 统计根因类型
            for cause in root_causes:
                cause_type = categorize_root_cause(cause)
                summary_stats['root_cause_types'][cause_type] += 1
                
                # 提取服务名
                if '.' in cause:
                    service = cause.split('.')[0]
                    summary_stats['services_affected'].add(service)
        else:
            report_lines.append("   ❓ 根因诊断: 未确定")
        
        # 置信度分析
        evidences = latest_result.get('evidences', [])
        confidence = extract_confidence_from_evidence(evidences)
        confidence_level = categorize_confidence(confidence)
        report_lines.append(f"   📊 置信度: {confidence:.2f} {confidence_level}")
        
        # 统计置信度分布
        if confidence >= 0.7:
            summary_stats['high_confidence'] += 1
        elif confidence >= 0.4:
            summary_stats['medium_confidence'] += 1
        elif confidence >= 0.2:
            summary_stats['low_confidence'] += 1
        else:
            summary_stats['very_low_confidence'] += 1
            
        summary_stats['total_execution_time'] += latest_result.get('execution_time', 0)
        
        # 关键证据
        if evidences:
            report_lines.append("   💡 关键证据:")
            for evidence in evidences[:3]:  # 只显示前3条
                report_lines.append(f"      - {evidence}")
        
        # 如果有多次分析，显示历史
        if len(results) > 1:
            report_lines.append(f"   📈 历史分析 ({len(results)}次):")
            for i, result in enumerate(sorted(results, key=lambda x: x.get('analysis_timestamp', ''), reverse=True)[:3], 1):
                timestamp = result.get('analysis_timestamp', 'N/A')[:19].replace('T', ' ')
                causes = ', '.join(result.get('root_causes', ['未确定']))
                report_lines.append(f"      {i}. {timestamp}: {causes}")
    
    # 汇总统计
    report_lines.append("\n" + "=" * 80)
    report_lines.append("📊 汇总统计")
    report_lines.append("=" * 80)
    
    report_lines.append(f"⏱️  平均分析时间: {summary_stats['total_execution_time'] / len(sorted_problems):.2f}秒")
    report_lines.append(f"🎯 涉及服务数: {len(summary_stats['services_affected'])}")
    report_lines.append(f"🔧 影响服务: {', '.join(sorted(summary_stats['services_affected']))}")
    
    report_lines.append("\n📈 置信度分布:")
    total_problems = len(sorted_problems)
    if summary_stats['high_confidence'] > 0:
        report_lines.append(f"   🟢 高置信度 (≥0.7): {summary_stats['high_confidence']}/{total_problems} ({summary_stats['high_confidence']/total_problems*100:.1f}%)")
    if summary_stats['medium_confidence'] > 0:
        report_lines.append(f"   🟡 中等置信度 (0.4-0.7): {summary_stats['medium_confidence']}/{total_problems} ({summary_stats['medium_confidence']/total_problems*100:.1f}%)")
    if summary_stats['low_confidence'] > 0:
        report_lines.append(f"   🟠 低置信度 (0.2-0.4): {summary_stats['low_confidence']}/{total_problems} ({summary_stats['low_confidence']/total_problems*100:.1f}%)")
    if summary_stats['very_low_confidence'] > 0:
        report_lines.append(f"   🔴 极低置信度 (<0.2): {summary_stats['very_low_confidence']}/{total_problems} ({summary_stats['very_low_confidence']/total_problems*100:.1f}%)")
    
    report_lines.append("\n🏷️  根因类型分布:")
    for cause_type, count in sorted(summary_stats['root_cause_types'].items(), key=lambda x: x[1], reverse=True):
        percentage = count / sum(summary_stats['root_cause_types'].values()) * 100
        report_lines.append(f"   {cause_type}: {count}次 ({percentage:.1f}%)")
    
    report_lines.append("\n" + "=" * 80)
    
    return "\n".join(report_lines)


def save_summary_report(report: str, output_path: str):
    """保存汇总报告"""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report)


def main():
    """主函数"""
    
    # 项目根目录
    script_dir = os.path.dirname(__file__)
    project_root = os.path.dirname(script_dir)
    results_dir = os.path.join(project_root, "results")
    
    # 检查结果目录
    if not os.path.exists(results_dir):
        print(f"❌ 结果目录不存在: {results_dir}")
        return
    
    print("🚀 开始汇总RCA分析结果...")
    
    # 加载所有结果
    results_by_problem = load_all_rca_results(results_dir)
    
    if not results_by_problem:
        print("⚠️ 未找到任何RCA结果文件")
        return
    
    # 生成汇总报告
    report = create_summary_report(results_by_problem)
    
    # 显示报告
    print(report)
    
    # 保存报告
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    output_path = os.path.join(project_root, "reports", f"rca_summary_{timestamp}.txt")
    save_summary_report(report, output_path)
    
    print(f"\n💾 汇总报告已保存至: {output_path}")


if __name__ == "__main__":
    main()
