#!/usr/bin/env python3
"""
简化的RCA评估运行脚本
"""

import os
import sys
import json
import glob
import numpy as np
from datetime import datetime

# 添加项目路径
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.append(project_root)

def load_jsonl(file_path):
    """加载JSONL文件"""
    data = []
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                data.append(json.loads(line))
    return data

def load_latest_results(results_dir):
    """加载最新的RCA结果"""
    results = {}
    pattern = os.path.join(results_dir, "rca_result_*.json")
    files = glob.glob(pattern)
    
    for file_path in files:
        with open(file_path, 'r', encoding='utf-8') as f:
            result = json.load(f)
        
        problem_id = result.get('problem_id')
        if problem_id:
            if problem_id not in results:
                results[problem_id] = result
            else:
                # 比较时间戳，保留最新的
                if result.get('analysis_timestamp', '') > results[problem_id].get('analysis_timestamp', ''):
                    results[problem_id] = result
    
    return results

def extract_root_causes(item):
    """提取root_causes"""
    if 'root_causes' not in item:
        return set()
    
    root_causes = item['root_causes']
    if isinstance(root_causes, list):
        return set(cause.strip() for cause in root_causes if isinstance(cause, str) and cause.strip())
    elif isinstance(root_causes, str):
        return {root_causes.strip()} if root_causes.strip() else set()
    return set()

def calculate_f1(gt_set, pred_set):
    """计算F1分数"""
    if not pred_set:
        precision = 0.0
    else:
        precision = len(gt_set & pred_set) / len(pred_set)
    
    if not gt_set:
        recall = 1.0 if not pred_set else 0.0
    else:
        recall = len(gt_set & pred_set) / len(gt_set)
    
    if precision + recall == 0:
        return 0.0, 0.0, 0.0
    
    f1 = 2 * (precision * recall) / (precision + recall)
    return precision, recall, f1

def main():
    # 文件路径
    ground_truth_file = os.path.join(project_root, "dataset", "B榜答案.jsonl")
    results_dir = os.path.join(project_root, "results")
    output_dir = os.path.join(project_root, "evaluation")
    
    print("🚀 开始RCA结果评估...")
    print(f"📂 标准答案: {ground_truth_file}")
    print(f"📂 结果目录: {results_dir}")
    
    # 加载数据
    try:
        ground_truth = load_jsonl(ground_truth_file)
        rca_results = load_latest_results(results_dir)
        
        print(f"✅ 加载标准答案: {len(ground_truth)} 个问题")
        print(f"✅ 加载RCA结果: {len(rca_results)} 个问题")
        
    except Exception as e:
        print(f"❌ 加载数据失败: {e}")
        return
    
    # 建立索引
    gt_map = {item['problem_id']: item for item in ground_truth}
    
    # 计算评分
    scores = []
    details = []
    
    for problem_id, gt_item in gt_map.items():
        gt_causes = extract_root_causes(gt_item)
        
        if problem_id in rca_results:
            pred_causes = extract_root_causes(rca_results[problem_id])
        else:
            pred_causes = set()
        
        precision, recall, f1 = calculate_f1(gt_causes, pred_causes)
        scores.append(f1)
        
        details.append({
            'problem_id': problem_id,
            'ground_truth': list(gt_causes),
            'prediction': list(pred_causes),
            'intersection': list(gt_causes & pred_causes),
            'precision': precision,
            'recall': recall,
            'f1_score': f1,
            'correct': f1 == 1.0
        })
    
    # 计算总分
    avg_f1 = np.mean(scores)
    final_score = avg_f1 * 100
    perfect_count = sum(1 for detail in details if detail['correct'])
    zero_count = sum(1 for f1 in scores if f1 == 0.0)
    
    # 显示结果
    print("\n" + "=" * 60)
    print("🏆 评估结果")
    print("=" * 60)
    print(f"📈 最终得分: {final_score:.2f}")
    print(f"📊 平均F1分数: {avg_f1:.4f}")
    print(f"🎯 完美得分: {perfect_count}/{len(gt_map)} ({perfect_count/len(gt_map):.1%})")
    print(f"❌ 零分: {zero_count}/{len(gt_map)} ({zero_count/len(gt_map):.1%})")
    print()
    
    # 详细结果
    print("📋 详细结果:")
    print("-" * 60)
    for detail in details:
        status = "✅" if detail['correct'] else "❌"
        gt_str = ', '.join(detail['ground_truth']) if detail['ground_truth'] else "无"
        pred_str = ', '.join(detail['prediction']) if detail['prediction'] else "无"
        print(f"{status} 问题{detail['problem_id']}: F1={detail['f1_score']:.3f}")
        print(f"   标准答案: {gt_str}")
        print(f"   预测结果: {pred_str}")
        if detail['intersection']:
            print(f"   正确识别: {', '.join(detail['intersection'])}")
        print()
    
    # 保存结果
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    result_file = os.path.join(output_dir, f"evaluation_result_{timestamp}.json")
    
    result_data = {
        'final_score': final_score,
        'average_f1_score': avg_f1,
        'total_questions': len(gt_map),
        'perfect_score_count': perfect_count,
        'zero_score_count': zero_count,
        'details': details
    }
    
    with open(result_file, 'w', encoding='utf-8') as f:
        json.dump(result_data, f, ensure_ascii=False, indent=2)
    
    print(f"💾 详细结果已保存: {result_file}")

if __name__ == "__main__":
    main()
