#!/usr/bin/env python3
"""
RCA结果评估脚本
基于F1分数计算RCA系统的准确性得分

评估规则：
- 准确率 precision = |K ∩ N| / |K|
- 召回率 recall = |K ∩ N| / |N|  
- F1-score = 2 * (precision * recall) / (precision + recall)
- 最终得分 = 所有题 F1-score 平均值 × 100
"""

import json
import sys
import os
import glob
import numpy as np
import logging
from typing import List, Set, Dict, Any, Tuple
from datetime import datetime

# 添加项目路径
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.append(project_root)

# 配置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def dump_2_json(info: Dict[str, Any], path: str):
    """将结果写入JSON文件"""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as output_json_file:
        json.dump(info, output_json_file, ensure_ascii=False, indent=2)

def report_error_msg(detail: str, showMsg: str, out_p: str):
    """报告错误信息"""
    error_dict = {
        'errorDetail': detail,
        'errorMsg': showMsg,
        'score': 0,
        'scoreJson': {},
        'success': False
    }
    dump_2_json(error_dict, out_p)

def report_score(score: float, score_details: Dict[str, Any], out_p: str):
    """报告评分结果"""
    score = max(0, score)
    
    result = {
        'success': True,
        'score': score,
        'scoreJson': {
            "score": score,
            **score_details
        }
    }
    dump_2_json(result, out_p)

def load_jsonl(file_path: str) -> List[Dict[str, Any]]:
    """加载JSONL文件"""
    data = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                line = line.strip()
                if line:
                    try:
                        item = json.loads(line)
                        data.append(item)
                    except json.JSONDecodeError as e:
                        raise ValueError(f"第{line_num}行JSON格式错误: {e}")
    except FileNotFoundError:
        raise FileNotFoundError(f"文件不存在: {file_path}")
    except Exception as e:
        raise ValueError(f"读取文件失败: {e}")
    
    return data

def load_rca_results(results_dir: str) -> Dict[str, Dict[str, Any]]:
    """加载所有RCA结果文件，按问题ID分组并取最新结果"""
    results = {}
    
    # 查找所有结果文件
    pattern = os.path.join(results_dir, "rca_result_*.json")
    result_files = glob.glob(pattern)
    
    logger.info(f"发现 {len(result_files)} 个RCA结果文件")
    
    for file_path in result_files:
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                result = json.load(f)
            
            problem_id = result.get('problem_id')
            if not problem_id:
                logger.warning(f"文件 {file_path} 缺少 problem_id")
                continue
            
            # 如果已有该问题的结果，比较时间戳选择最新的
            if problem_id in results:
                existing_timestamp = results[problem_id].get('analysis_timestamp', '')
                current_timestamp = result.get('analysis_timestamp', '')
                
                if current_timestamp > existing_timestamp:
                    results[problem_id] = result
                    logger.debug(f"更新问题 {problem_id} 的结果（更新时间）")
            else:
                results[problem_id] = result
                logger.debug(f"加载问题 {problem_id} 的结果")
                
        except Exception as e:
            logger.error(f"读取文件 {file_path} 失败: {e}")
            continue
    
    logger.info(f"成功加载 {len(results)} 个问题的RCA结果")
    return results

def extract_root_causes(item: Dict[str, Any]) -> Set[str]:
    """从数据项中提取root_causes集合"""
    if 'root_causes' not in item:
        return set()
    
    root_causes = item['root_causes']
    
    # 如果是字符串，转换为列表
    if isinstance(root_causes, str):
        if root_causes.strip():
            return {root_causes.strip()}
        else:
            return set()
    
    # 如果是列表
    elif isinstance(root_causes, list):
        result = set()
        for cause in root_causes:
            if isinstance(cause, str) and cause.strip():
                result.add(cause.strip())
        return result
    
    # 其他类型返回空集合
    return set()

def calculate_f1_score(ground_truth: Set[str], prediction: Set[str]) -> Tuple[float, float, float]:
    """
    计算F1分数
    
    Args:
        ground_truth: 标准答案集合 N
        prediction: 预测结果集合 K
    
    Returns:
        tuple: (precision, recall, f1_score)
    """
    if len(prediction) == 0:
        precision = 0.0
    else:
        precision = len(ground_truth & prediction) / len(prediction)
    
    if len(ground_truth) == 0:
        recall = 1.0 if len(prediction) == 0 else 0.0
    else:
        recall = len(ground_truth & prediction) / len(ground_truth)
    
    if precision + recall == 0:
        f1_score = 0.0
    else:
        f1_score = 2 * (precision * recall) / (precision + recall)
    
    return precision, recall, f1_score

def calculate_rca_score(ground_truth_file: str, 
                       results_dir: str) -> Tuple[float, Dict[str, Any]]:
    """
    计算RCA系统评分
    
    Args:
        ground_truth_file: 标准答案文件路径（JSONL格式）
        results_dir: RCA结果文件目录
    
    Returns:
        tuple: (final_score, score_details)
    """
    
    # 加载标准答案
    try:
        ground_truth_data = load_jsonl(ground_truth_file)
        logger.info(f"加载标准答案: {len(ground_truth_data)} 个问题")
    except Exception as e:
        raise ValueError(f"加载标准答案失败: {e}")
    
    # 加载RCA结果
    try:
        rca_results = load_rca_results(results_dir)
        logger.info(f"加载RCA结果: {len(rca_results)} 个问题")
    except Exception as e:
        raise ValueError(f"加载RCA结果失败: {e}")
    
    # 创建标准答案索引
    gt_map = {}
    for item in ground_truth_data:
        problem_id = item.get('problem_id')
        if problem_id:
            gt_map[problem_id] = item
    
    if not gt_map:
        raise ValueError("标准答案数据无法建立索引（缺少problem_id）")
    
    scores = []
    score_details = {
        'total_questions': len(gt_map),
        'evaluated_questions': 0,
        'missing_predictions': 0,
        'precision_scores': [],
        'recall_scores': [],
        'f1_scores': [],
        'question_details': []
    }
    
    # 逐题计算得分
    for problem_id, gt_item in gt_map.items():
        # 获取标准答案的root_causes
        gt_root_causes = extract_root_causes(gt_item)
        
        # 获取预测结果的root_causes
        if problem_id in rca_results:
            pred_root_causes = extract_root_causes(rca_results[problem_id])
            # 限制预测结果最多5个
            if len(pred_root_causes) > 5:
                pred_root_causes = set(list(pred_root_causes)[:5])
                logger.warning(f"问题 {problem_id} 预测结果超过5个，已截取前5个")
        else:
            pred_root_causes = set()
            score_details['missing_predictions'] += 1
            logger.warning(f"问题 {problem_id} 缺少预测结果")
        
        # 计算F1分数
        precision, recall, f1_score = calculate_f1_score(gt_root_causes, pred_root_causes)
        
        scores.append(f1_score)
        score_details['precision_scores'].append(precision)
        score_details['recall_scores'].append(recall) 
        score_details['f1_scores'].append(f1_score)
        score_details['evaluated_questions'] += 1
        
        # 记录所有问题的详细信息
        score_details['question_details'].append({
            'problem_id': problem_id,
            'ground_truth': list(gt_root_causes),
            'prediction': list(pred_root_causes),
            'intersection': list(gt_root_causes & pred_root_causes),
            'precision': precision,
            'recall': recall,
            'f1_score': f1_score,
            'correct': f1_score == 1.0
        })
    
    if not scores:
        raise ValueError("没有有效的题目可以评分")
    
    # 计算平均分数
    avg_precision = np.mean(score_details['precision_scores'])
    avg_recall = np.mean(score_details['recall_scores'])
    avg_f1_score = np.mean(scores)
    final_score = max(0, avg_f1_score * 100)
    
    # 计算额外统计信息
    perfect_scores = sum(1 for f1 in scores if f1 == 1.0)
    zero_scores = sum(1 for f1 in scores if f1 == 0.0)
    
    score_details.update({
        'average_precision': avg_precision,
        'average_recall': avg_recall,
        'average_f1_score': avg_f1_score,
        'final_score': final_score,
        'perfect_score_count': perfect_scores,
        'zero_score_count': zero_scores,
        'perfect_score_rate': perfect_scores / len(scores),
        'zero_score_rate': zero_scores / len(scores),
        'median_f1_score': np.median(scores),
        'std_f1_score': np.std(scores)
    })
    
    return final_score, score_details

def generate_evaluation_report(score_details: Dict[str, Any], output_path: str):
    """生成详细的评估报告"""
    
    report_lines = []
    report_lines.append("=" * 80)
    report_lines.append("🎯 RCA系统评估报告")
    report_lines.append("=" * 80)
    report_lines.append(f"📅 评估时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    report_lines.append(f"📊 评估问题总数: {score_details['total_questions']}")
    report_lines.append(f"✅ 有效评估数: {score_details['evaluated_questions']}")
    report_lines.append(f"❌ 缺失预测数: {score_details['missing_predictions']}")
    report_lines.append("")
    
    # 总体得分
    report_lines.append("🏆 总体评估结果:")
    report_lines.append("-" * 40)
    report_lines.append(f"📈 最终得分: {score_details['final_score']:.2f}")
    report_lines.append(f"📊 平均F1分数: {score_details['average_f1_score']:.4f}")
    report_lines.append(f"📊 平均精确率: {score_details['average_precision']:.4f}")
    report_lines.append(f"📊 平均召回率: {score_details['average_recall']:.4f}")
    report_lines.append("")
    
    # 分布统计
    report_lines.append("📊 得分分布:")
    report_lines.append("-" * 40)
    report_lines.append(f"🎯 完美得分(F1=1.0): {score_details['perfect_score_count']}/{score_details['total_questions']} ({score_details['perfect_score_rate']:.1%})")
    report_lines.append(f"❌ 零分(F1=0.0): {score_details['zero_score_count']}/{score_details['total_questions']} ({score_details['zero_score_rate']:.1%})")
    report_lines.append(f"📊 中位数F1分数: {score_details['median_f1_score']:.4f}")
    report_lines.append(f"📊 标准差: {score_details['std_f1_score']:.4f}")
    report_lines.append("")
    
    # 详细问题结果
    report_lines.append("📋 详细问题结果:")
    report_lines.append("-" * 80)
    report_lines.append(f"{'问题ID':<8} {'标准答案':<20} {'预测结果':<20} {'F1分数':<8} {'状态':<6}")
    report_lines.append("-" * 80)
    
    for detail in score_details['question_details']:
        problem_id = detail['problem_id']
        gt_str = ', '.join(detail['ground_truth']) if detail['ground_truth'] else "无"
        pred_str = ', '.join(detail['prediction']) if detail['prediction'] else "无"
        f1_score = detail['f1_score']
        status = "✅" if detail['correct'] else "❌"
        
        # 截断过长的字符串
        if len(gt_str) > 18:
            gt_str = gt_str[:15] + "..."
        if len(pred_str) > 18:
            pred_str = pred_str[:15] + "..."
            
        report_lines.append(f"{problem_id:<8} {gt_str:<20} {pred_str:<20} {f1_score:<8.3f} {status:<6}")
    
    report_lines.append("")
    report_lines.append("=" * 80)
    
    # 保存报告
    report_content = "\n".join(report_lines)
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(report_content)
    
    return report_content

def main():
    """主函数"""
    
    if len(sys.argv) < 2:
        print("使用方法:")
        print("  python evaluate_rca_results.py [ground_truth_file] [results_dir] [output_dir]")
        print("")
        print("参数说明:")
        print("  ground_truth_file: 标准答案文件路径 (默认: dataset/B榜答案.jsonl)")
        print("  results_dir: RCA结果目录 (默认: results/)")
        print("  output_dir: 输出目录 (默认: evaluation/)")
        print("")
        print("示例:")
        print("  python evaluate_rca_results.py")
        print("  python evaluate_rca_results.py dataset/B榜答案.jsonl results/ evaluation/")
        sys.exit(1)
    
    # 参数设置
    if len(sys.argv) >= 2:
        ground_truth_file = sys.argv[1]
    else:
        ground_truth_file = os.path.join(project_root, "dataset", "B榜答案.jsonl")
    
    if len(sys.argv) >= 3:
        results_dir = sys.argv[2]
    else:
        results_dir = os.path.join(project_root, "results")
    
    if len(sys.argv) >= 4:
        output_dir = sys.argv[3]
    else:
        output_dir = os.path.join(project_root, "evaluation")
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 生成文件名
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    score_output = os.path.join(output_dir, f"rca_evaluation_score_{timestamp}.json")
    report_output = os.path.join(output_dir, f"rca_evaluation_report_{timestamp}.txt")
    
    try:
        print("🚀 开始RCA系统评估...")
        print(f"📂 标准答案文件: {ground_truth_file}")
        print(f"📂 结果目录: {results_dir}")
        print(f"📂 输出目录: {output_dir}")
        print()
        
        # 计算评分
        final_score, score_details = calculate_rca_score(ground_truth_file, results_dir)
        
        # 保存评分结果
        report_score(final_score, score_details, score_output)
        print(f"✅ 评分结果已保存: {score_output}")
        
        # 生成详细报告
        report_content = generate_evaluation_report(score_details, report_output)
        print(f"✅ 详细报告已保存: {report_output}")
        
        # 显示核心结果
        print("\n" + "=" * 60)
        print("🏆 评估结果摘要")
        print("=" * 60)
        print(f"📈 最终得分: {final_score:.2f}")
        print(f"📊 平均F1分数: {score_details['average_f1_score']:.4f}")
        print(f"🎯 完美得分率: {score_details['perfect_score_rate']:.1%} ({score_details['perfect_score_count']}/{score_details['total_questions']})")
        print(f"❌ 零分率: {score_details['zero_score_rate']:.1%} ({score_details['zero_score_count']}/{score_details['total_questions']})")
        print("=" * 60)
        
        # 显示评级
        if final_score >= 90:
            print("🥇 评级: 优秀 (≥90分)")
        elif final_score >= 80:
            print("🥈 评级: 良好 (80-89分)")
        elif final_score >= 70:
            print("🥉 评级: 合格 (70-79分)")
        elif final_score >= 60:
            print("⚠️  评级: 待改进 (60-69分)")
        else:
            print("❌ 评级: 不合格 (<60分)")
        
    except Exception as e:
        error_msg = f"评估过程中发生错误: {e}"
        print(f"❌ {error_msg}")
        report_error_msg(str(e), error_msg, score_output)
        sys.exit(1)

if __name__ == "__main__":
    main()
