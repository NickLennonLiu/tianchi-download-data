#!/usr/bin/env python3
"""
RCA结果评分脚本
基于F1分数对results文件夹中的结果与ground_truth.jsonl进行评分比较
"""

import json
import os
import sys
import glob
from typing import Dict, List, Set, Tuple
from datetime import datetime

def load_ground_truth(ground_truth_file: str) -> Dict[str, List[str]]:
    """加载ground truth数据"""
    ground_truth = {}
    with open(ground_truth_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                data = json.loads(line.strip())
                ground_truth[data['problem_id']] = data['root_causes']
    return ground_truth

def load_results(results_dir: str) -> Dict[str, List[str]]:
    """加载results文件夹中的所有结果文件"""
    results = {}
    
    # 查找所有结果文件
    result_files = glob.glob(os.path.join(results_dir, "rca_result_*.json"))
    
    for result_file in result_files:
        try:
            with open(result_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                problem_id = data.get('problem_id')
                root_causes = data.get('root_causes', [])
                
                if problem_id and root_causes:
                    # 如果同一个problem_id有多个结果，选择最新的
                    if problem_id not in results:
                        results[problem_id] = root_causes
                    else:
                        # 比较时间戳，保留最新的
                        current_time = data.get('analysis_timestamp', '')
                        if result_file.endswith('.json'):
                            # 从文件名提取时间戳进行比较
                            current_file = os.path.basename(result_file)
                            existing_files = [f for f in result_files 
                                            if f.endswith(f'{problem_id}_*.json')]
                            if len(existing_files) > 1:
                                # 选择文件名中时间戳最新的
                                latest_file = max(existing_files, 
                                                key=lambda x: os.path.basename(x).split('_')[2:4])
                                if result_file == latest_file:
                                    results[problem_id] = root_causes
        except Exception as e:
            print(f"警告：读取结果文件 {result_file} 时出错: {e}")
            continue
    
    return results

def calculate_f1_score(predicted: List[str], actual: List[str]) -> Tuple[float, float, float]:
    """计算F1分数"""
    if not predicted and not actual:
        return 1.0, 1.0, 1.0  # 都为空时认为完全匹配
    
    if not predicted:
        return 0.0, 0.0, 0.0  # 预测为空但实际不为空
    
    if not actual:
        return 0.0, 1.0, 0.0  # 实际为空但预测不为空
    
    predicted_set = set(predicted)
    actual_set = set(actual)
    
    # 计算交集
    intersection = predicted_set.intersection(actual_set)
    
    # 计算精确率和召回率
    precision = len(intersection) / len(predicted_set) if len(predicted_set) > 0 else 0.0
    recall = len(intersection) / len(actual_set) if len(actual_set) > 0 else 0.0
    
    # 计算F1分数
    if precision + recall == 0:
        f1 = 0.0
    else:
        f1 = 2 * (precision * recall) / (precision + recall)
    
    return f1, precision, recall

def evaluate_results(ground_truth_file: str, results_dir: str) -> Dict:
    """评估结果"""
    print("🎯 开始评估RCA结果...")
    print("=" * 60)
    
    # 加载数据
    ground_truth = load_ground_truth(ground_truth_file)
    results = load_results(results_dir)
    
    print(f"📊 Ground Truth: {len(ground_truth)} 个问题")
    print(f"📊 Results: {len(results)} 个问题")
    
    # 找到共同的问题ID
    common_problems = set(ground_truth.keys()).intersection(set(results.keys()))
    missing_problems = set(ground_truth.keys()) - set(results.keys())
    extra_problems = set(results.keys()) - set(ground_truth.keys())
    
    print(f"📊 共同问题: {len(common_problems)} 个")
    if missing_problems:
        print(f"⚠️  缺失问题: {len(missing_problems)} 个 - {sorted(missing_problems)}")
    if extra_problems:
        print(f"ℹ️  额外问题: {len(extra_problems)} 个 - {sorted(extra_problems)}")
    
    # 评估每个问题
    evaluation_results = []
    total_f1 = 0.0
    total_precision = 0.0
    total_recall = 0.0
    perfect_matches = 0
    
    for problem_id in sorted(common_problems):
        predicted = results[problem_id]
        actual = ground_truth[problem_id]
        
        f1, precision, recall = calculate_f1_score(predicted, actual)
        
        is_perfect = set(predicted) == set(actual)
        if is_perfect:
            perfect_matches += 1
            
        evaluation_results.append({
            'problem_id': problem_id,
            'predicted': predicted,
            'actual': actual,
            'f1_score': f1,
            'precision': precision,
            'recall': recall,
            'perfect_match': is_perfect
        })
        
        total_f1 += f1
        total_precision += precision
        total_recall += recall
    
    # 计算整体指标
    num_problems = len(common_problems)
    if num_problems > 0:
        avg_f1 = total_f1 / num_problems
        avg_precision = total_precision / num_problems
        avg_recall = total_recall / num_problems
        perfect_match_rate = perfect_matches / num_problems
    else:
        avg_f1 = avg_precision = avg_recall = perfect_match_rate = 0.0
    
    # 准备最终报告
    report = {
        'summary': {
            'total_ground_truth_problems': len(ground_truth),
            'total_result_problems': len(results),
            'evaluated_problems': num_problems,
            'missing_problems': len(missing_problems),
            'extra_problems': len(extra_problems),
            'average_f1_score': avg_f1,
            'average_precision': avg_precision,
            'average_recall': avg_recall,
            'perfect_matches': perfect_matches,
            'perfect_match_rate': perfect_match_rate,
            'evaluation_timestamp': datetime.now().isoformat()
        },
        'detailed_results': evaluation_results,
        'missing_problems_list': sorted(missing_problems),
        'extra_problems_list': sorted(extra_problems)
    }
    
    return report

def print_evaluation_summary(report: Dict):
    """打印评估摘要"""
    summary = report['summary']
    
    print("\n" + "=" * 60)
    print("📊 评估结果摘要")
    print("=" * 60)
    
    print(f"🎯 总问题数（Ground Truth）: {summary['total_ground_truth_problems']}")
    print(f"📁 结果文件问题数: {summary['total_result_problems']}")
    print(f"✅ 成功评估问题数: {summary['evaluated_problems']}")
    
    if summary['missing_problems'] > 0:
        print(f"❌ 缺失问题数: {summary['missing_problems']}")
    
    print(f"\n📈 性能指标:")
    print(f"   平均F1分数: {summary['average_f1_score']:.4f}")
    print(f"   平均精确率: {summary['average_precision']:.4f}")
    print(f"   平均召回率: {summary['average_recall']:.4f}")
    print(f"   完美匹配数: {summary['perfect_matches']}/{summary['evaluated_problems']}")
    print(f"   完美匹配率: {summary['perfect_match_rate']:.2%}")
    
    # 显示表现最好和最差的几个案例
    detailed_results = report['detailed_results']
    if detailed_results:
        print(f"\n🏆 F1分数最高的前5个案例:")
        top_5 = sorted(detailed_results, key=lambda x: x['f1_score'], reverse=True)[:5]
        for i, result in enumerate(top_5, 1):
            print(f"   {i}. Problem {result['problem_id']}: F1={result['f1_score']:.3f} "
                  f"(预测: {result['predicted']}, 实际: {result['actual']})")
        
        print(f"\n🔻 F1分数最低的前5个案例:")
        bottom_5 = sorted(detailed_results, key=lambda x: x['f1_score'])[:5]
        for i, result in enumerate(bottom_5, 1):
            print(f"   {i}. Problem {result['problem_id']}: F1={result['f1_score']:.3f} "
                  f"(预测: {result['predicted']}, 实际: {result['actual']})")

def main():
    """主函数"""
    if len(sys.argv) < 3:
        print("使用方法: python evaluate_results.py <ground_truth_file> <results_directory>")
        print("示例: python evaluate_results.py dataset/ground_truth.jsonl results/")
        return
    
    ground_truth_file = sys.argv[1]
    results_dir = sys.argv[2]
    
    if not os.path.exists(ground_truth_file):
        print(f"❌ Ground truth文件不存在: {ground_truth_file}")
        return
    
    if not os.path.exists(results_dir):
        print(f"❌ Results目录不存在: {results_dir}")
        return
    
    # 执行评估
    report = evaluate_results(ground_truth_file, results_dir)
    
    # 打印摘要
    print_evaluation_summary(report)
    
    # 保存详细报告
    output_file = f"evaluation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 详细报告已保存至: {output_file}")

if __name__ == "__main__":
    main()

