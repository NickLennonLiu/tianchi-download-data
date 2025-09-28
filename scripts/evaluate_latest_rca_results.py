#!/usr/bin/env python
"""
评估最新RCA结果的评分脚本
分析rca_result_00*文件与B榜答案的对比
"""

import json
import os
from typing import Dict, List, Tuple
from datetime import datetime

def load_ground_truth() -> Dict[str, List[str]]:
    """加载B榜标准答案"""
    ground_truth = {}
    try:
        with open("dataset/B榜答案.jsonl", 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    data = json.loads(line.strip())
                    ground_truth[data["problem_id"]] = data["root_causes"]
        return ground_truth
    except Exception as e:
        print(f"❌ 加载B榜答案失败: {e}")
        return {}

def load_rca_results() -> Dict[str, Dict]:
    """加载最新的RCA结果"""
    results = {}
    results_dir = "results"
    
    try:
        # 查找所有rca_result_*文件
        rca_files = [f for f in os.listdir(results_dir) if f.startswith("rca_result_") and f.endswith(".json")]
        rca_files.sort()  # 按文件名排序
        
        print(f"🔍 找到 {len(rca_files)} 个RCA结果文件")
        
        for filename in rca_files:
            filepath = os.path.join(results_dir, filename)
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    problem_id = data.get("problem_id")
                    if problem_id:
                        results[problem_id] = data
                        print(f"   📄 加载 {filename}: 问题 {problem_id}")
            except Exception as e:
                print(f"⚠️ 加载文件 {filename} 失败: {e}")
        
        return results
    except Exception as e:
        print(f"❌ 加载RCA结果失败: {e}")
        return {}

def calculate_f1_score(predicted: List[str], actual: List[str]) -> Dict[str, float]:
    """计算F1分数"""
    if not predicted and not actual:
        return {"precision": 1.0, "recall": 1.0, "f1": 1.0}
    
    if not predicted:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    
    if not actual:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0}
    
    predicted_set = set(predicted)
    actual_set = set(actual)
    intersection = predicted_set.intersection(actual_set)
    
    precision = len(intersection) / len(predicted_set) if predicted_set else 0.0
    recall = len(intersection) / len(actual_set) if actual_set else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) > 0 else 0.0
    
    return {
        "precision": precision,
        "recall": recall,
        "f1": f1
    }

def evaluate_results():
    """评估RCA结果"""
    print("🚀 开始评估最新RCA结果...")
    print("=" * 80)
    
    # 加载数据
    ground_truth = load_ground_truth()
    rca_results = load_rca_results()
    
    if not ground_truth or not rca_results:
        print("❌ 数据加载失败，无法进行评估")
        return
    
    print(f"\n📊 数据概况:")
    print(f"   标准答案: {len(ground_truth)} 个问题")
    print(f"   RCA结果:  {len(rca_results)} 个问题")
    
    # 找到共同的问题ID
    common_problems = set(ground_truth.keys()).intersection(set(rca_results.keys()))
    missing_in_rca = set(ground_truth.keys()) - set(rca_results.keys())
    extra_in_rca = set(rca_results.keys()) - set(ground_truth.keys())
    
    print(f"   共同问题: {len(common_problems)} 个")
    if missing_in_rca:
        print(f"   RCA缺失:  {sorted(missing_in_rca)}")
    if extra_in_rca:
        print(f"   RCA多余:  {sorted(extra_in_rca)}")
    
    # 逐个评估
    print(f"\n📋 详细评估结果:")
    print("-" * 80)
    
    total_f1 = 0.0
    correct_count = 0
    total_problems = len(common_problems)
    
    evaluation_results = []
    
    for problem_id in sorted(common_problems):
        ground_truth_causes = ground_truth[problem_id]
        predicted_causes = rca_results[problem_id].get("root_causes", [])
        execution_time = rca_results[problem_id].get("execution_time", 0)
        
        # 计算F1分数
        metrics = calculate_f1_score(predicted_causes, ground_truth_causes)
        f1_score = metrics["f1"]
        total_f1 += f1_score
        
        # 判断是否完全正确
        is_correct = set(predicted_causes) == set(ground_truth_causes)
        if is_correct:
            correct_count += 1
        
        # 显示结果
        status = "✅" if is_correct else "❌"
        print(f"{status} 问题 {problem_id}:")
        print(f"   标准答案: {ground_truth_causes}")
        print(f"   RCA结果:  {predicted_causes}")
        print(f"   F1分数:   {f1_score:.3f}")
        print(f"   执行时间: {execution_time:.2f}秒")
        
        # 存储评估结果
        evaluation_results.append({
            "problem_id": problem_id,
            "ground_truth": ground_truth_causes,
            "predicted": predicted_causes,
            "f1_score": f1_score,
            "is_correct": is_correct,
            "execution_time": execution_time
        })
        
        print()
    
    # 总体统计
    print("=" * 80)
    print(f"📊 总体评估结果:")
    
    avg_f1 = total_f1 / total_problems if total_problems > 0 else 0
    accuracy = correct_count / total_problems if total_problems > 0 else 0
    total_score = avg_f1 * 100  # 转换为百分制
    
    avg_execution_time = sum(r["execution_time"] for r in evaluation_results) / len(evaluation_results)
    
    print(f"   完全正确: {correct_count}/{total_problems} ({accuracy*100:.1f}%)")
    print(f"   平均F1:   {avg_f1:.3f}")
    print(f"   总体得分: {total_score:.1f}/100")
    print(f"   平均执行: {avg_execution_time:.2f}秒")
    
    # 错误分析
    print(f"\n🔍 错误分析:")
    wrong_results = [r for r in evaluation_results if not r["is_correct"]]
    
    if wrong_results:
        print(f"   错误问题: {len(wrong_results)} 个")
        
        # 按错误类型分类
        error_types = {}
        for result in wrong_results:
            predicted = result["predicted"]
            ground_truth = result["ground_truth"]
            
            if not predicted:
                error_type = "无预测结果"
            elif len(predicted) > len(ground_truth):
                error_type = "预测过多"
            elif len(predicted) < len(ground_truth):
                error_type = "预测过少"
            else:
                error_type = "根因错误"
            
            if error_type not in error_types:
                error_types[error_type] = []
            error_types[error_type].append(result["problem_id"])
        
        for error_type, problems in error_types.items():
            print(f"   {error_type}: {problems}")
        
        # 具体错误模式分析
        print(f"\n🔍 错误模式分析:")
        service_errors = {}
        fault_type_errors = {}
        
        for result in wrong_results:
            predicted = result["predicted"][0] if result["predicted"] else "无预测"
            ground_truth = result["ground_truth"][0] if result["ground_truth"] else "无答案"
            
            # 提取服务名和故障类型
            if "." in predicted:
                pred_service, pred_fault = predicted.split(".", 1)
            else:
                pred_service, pred_fault = predicted, "unknown"
                
            if "." in ground_truth:
                true_service, true_fault = ground_truth.split(".", 1)  
            else:
                true_service, true_fault = ground_truth, "unknown"
            
            # 服务定位错误
            if pred_service != true_service:
                key = f"{true_service} → {pred_service}"
                if key not in service_errors:
                    service_errors[key] = []
                service_errors[key].append(result["problem_id"])
            
            # 故障类型错误  
            if pred_fault != true_fault and pred_service == true_service:
                key = f"{true_fault} → {pred_fault}"
                if key not in fault_type_errors:
                    fault_type_errors[key] = []
                fault_type_errors[key].append(result["problem_id"])
        
        if service_errors:
            print(f"   服务定位错误:")
            for error, problems in service_errors.items():
                print(f"     {error}: {problems}")
        
        if fault_type_errors:
            print(f"   故障类型错误:")
            for error, problems in fault_type_errors.items():
                print(f"     {error}: {problems}")
    
    else:
        print(f"   🎉 所有问题都预测正确！")
    
    # 保存评估结果
    save_evaluation_results(evaluation_results, avg_f1, accuracy, total_score)
    
    return evaluation_results

def save_evaluation_results(results: List[Dict], avg_f1: float, accuracy: float, total_score: float):
    """保存评估结果到文件"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # 保存详细结果
    output_file = f"evaluation/rca_evaluation_{timestamp}.json"
    os.makedirs(os.path.dirname(output_file), exist_ok=True)
    
    evaluation_data = {
        "evaluation_timestamp": datetime.now().isoformat(),
        "summary": {
            "total_problems": len(results),
            "correct_count": sum(1 for r in results if r["is_correct"]),
            "accuracy": accuracy,
            "average_f1": avg_f1,
            "total_score": total_score
        },
        "detailed_results": results
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(evaluation_data, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 评估结果已保存至: {output_file}")

def main():
    """主函数"""
    print("🎯 最新RCA结果评估工具")
    evaluate_results()

if __name__ == "__main__":
    main()
