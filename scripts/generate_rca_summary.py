#!/usr/bin/env python3
"""
直接生成RCA结果汇总 - 简化版本
"""

import os
import json
import glob
from datetime import datetime
from collections import defaultdict

def main():
    """直接生成汇总"""
    
    results_dir = "/Users/wenxidao/Documents/01工程代码/01Agent/cmsmcp/agent-langchain/agent-example/results"
    
    # 查找所有RCA结果文件
    pattern = os.path.join(results_dir, "rca_result_*.json")
    result_files = glob.glob(pattern)
    
    results_by_problem = defaultdict(list)
    
    for file_path in sorted(result_files):
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                result = json.load(f)
            
            problem_id = result.get('problem_id', 'unknown')
            result['file_name'] = os.path.basename(file_path)
            results_by_problem[problem_id].append(result)
            
        except Exception as e:
            continue
    
    # 生成汇总
    report_lines = []
    report_lines.append("=" * 80)
    report_lines.append("🎯 RCA分析结果汇总报告")
    report_lines.append("=" * 80)
    report_lines.append(f"📅 生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"📊 分析问题数: {len(results_by_problem)}")
    report_lines.append(f"📁 结果文件数: {len(result_files)}")
    report_lines.append("")
    
    # 详细结果
    sorted_problems = sorted(results_by_problem.keys())
    
    for problem_id in sorted_problems:
        results = results_by_problem[problem_id]
        # 取最新的结果
        latest_result = sorted(results, key=lambda x: x.get('analysis_timestamp', ''), reverse=True)[0]
        
        report_lines.append(f"🔸 问题 {problem_id}")
        report_lines.append(f"   时间范围: {latest_result.get('time_range', 'N/A')}")
        report_lines.append(f"   分析次数: {len(results)}")
        report_lines.append(f"   执行时间: {latest_result.get('execution_time', 0):.2f}秒")
        
        # 根因
        root_causes = latest_result.get('root_causes', [])
        if root_causes:
            report_lines.append(f"   🎯 根因诊断: {', '.join(root_causes)}")
        else:
            report_lines.append("   ❓ 根因诊断: 未确定")
        
        # 证据
        evidences = latest_result.get('evidences', [])
        if evidences:
            report_lines.append("   💡 关键证据:")
            for evidence in evidences[:3]:
                report_lines.append(f"      - {evidence}")
        
        report_lines.append("")
    
    report = "\n".join(report_lines)
    
    # 保存报告
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    report_path = f"/Users/wenxidao/Documents/01工程代码/01Agent/cmsmcp/agent-langchain/agent-example/reports/rca_summary_{timestamp}.txt"
    
    os.makedirs(os.path.dirname(report_path), exist_ok=True)
    with open(report_path, 'w', encoding='utf-8') as f:
        f.write(report)
    
    print(f"汇总报告已生成: {report_path}")
    return report

if __name__ == "__main__":
    report = main()
    print(report)
