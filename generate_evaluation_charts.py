#!/usr/bin/env python3
"""
评估结果可视化脚本
生成图表来分析RCA结果的性能表现
"""

import json
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import seaborn as sns
from datetime import datetime
import os

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

def load_evaluation_report(report_file):
    """加载评估报告"""
    with open(report_file, 'r', encoding='utf-8') as f:
        return json.load(f)

def create_performance_summary_chart(report, output_dir):
    """创建性能摘要图表"""
    summary = report['summary']
    
    # 准备数据
    metrics = ['F1分数', '精确率', '召回率', '完美匹配率']
    values = [
        summary['average_f1_score'],
        summary['average_precision'], 
        summary['average_recall'],
        summary['perfect_match_rate']
    ]
    
    # 创建柱状图
    fig, ax = plt.subplots(1, 1, figsize=(10, 6))
    bars = ax.bar(metrics, values, color=['#FF6B6B', '#4ECDC4', '#45B7D1', '#FFA07A'])
    
    # 添加数值标签
    for i, (bar, value) in enumerate(zip(bars, values)):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 0.01,
                f'{value:.3f}', ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    ax.set_title('RCA系统整体性能表现', fontsize=16, fontweight='bold', pad=20)
    ax.set_ylabel('分数', fontsize=12)
    ax.set_ylim(0, max(values) * 1.2)
    ax.grid(True, alpha=0.3, axis='y')
    
    # 添加性能等级线
    ax.axhline(y=0.6, color='green', linestyle='--', alpha=0.7, label='良好水平 (0.6)')
    ax.axhline(y=0.3, color='orange', linestyle='--', alpha=0.7, label='及格水平 (0.3)')
    ax.legend()
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'performance_summary.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("✅ 生成性能摘要图表: performance_summary.png")

def create_f1_score_distribution(report, output_dir):
    """创建F1分数分布图"""
    detailed_results = report['detailed_results']
    f1_scores = [result['f1_score'] for result in detailed_results]
    problem_ids = [result['problem_id'] for result in detailed_results]
    
    # 创建横向柱状图
    fig, ax = plt.subplots(1, 1, figsize=(12, 8))
    
    # 按F1分数排序
    sorted_data = sorted(zip(f1_scores, problem_ids), reverse=True)
    sorted_f1, sorted_ids = zip(*sorted_data)
    
    # 颜色映射
    colors = ['#2E8B57' if score > 0.5 else '#FF6B6B' if score > 0.2 else '#8B0000' 
              for score in sorted_f1]
    
    bars = ax.barh(range(len(sorted_ids)), sorted_f1, color=colors, alpha=0.7)
    
    # 添加数值标签
    for i, (bar, score) in enumerate(zip(bars, sorted_f1)):
        width = bar.get_width()
        ax.text(width + 0.01, bar.get_y() + bar.get_height()/2.,
                f'{score:.3f}', ha='left', va='center', fontsize=10)
    
    ax.set_yticks(range(len(sorted_ids)))
    ax.set_yticklabels([f'Problem {id}' for id in sorted_ids])
    ax.set_xlabel('F1分数', fontsize=12)
    ax.set_title('各问题F1分数分布', fontsize=16, fontweight='bold', pad=20)
    ax.grid(True, alpha=0.3, axis='x')
    ax.set_xlim(0, max(sorted_f1) * 1.1 if sorted_f1 else 1)
    
    # 添加性能区间标识
    ax.axvline(x=0.6, color='green', linestyle='--', alpha=0.7, label='良好 (>0.6)')
    ax.axvline(x=0.3, color='orange', linestyle='--', alpha=0.7, label='及格 (>0.3)')
    ax.legend()
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'f1_score_distribution.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("✅ 生成F1分数分布图: f1_score_distribution.png")

def create_coverage_analysis(report, output_dir):
    """创建覆盖率分析图"""
    summary = report['summary']
    
    # 准备数据
    labels = ['已分析', '未分析']
    sizes = [summary['evaluated_problems'], summary['missing_problems']]
    colors = ['#4ECDC4', '#FF6B6B']
    explode = (0.1, 0)  # 突出显示已分析部分
    
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
    
    # 饼图
    wedges, texts, autotexts = ax1.pie(sizes, explode=explode, labels=labels, colors=colors,
                                       autopct='%1.1f%%', shadow=True, startangle=90,
                                       textprops={'fontsize': 12})
    ax1.set_title('问题覆盖率分析', fontsize=14, fontweight='bold', pad=20)
    
    # 柱状图
    ax2.bar(labels, sizes, color=colors, alpha=0.7)
    for i, v in enumerate(sizes):
        ax2.text(i, v + max(sizes) * 0.01, f'{v}\n({v/sum(sizes)*100:.1f}%)', 
                ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    ax2.set_title('问题数量对比', fontsize=14, fontweight='bold', pad=20)
    ax2.set_ylabel('问题数量', fontsize=12)
    ax2.grid(True, alpha=0.3, axis='y')
    
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'coverage_analysis.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("✅ 生成覆盖率分析图: coverage_analysis.png")

def create_error_analysis(report, output_dir):
    """创建错误类型分析"""
    detailed_results = report['detailed_results']
    
    # 分析错误类型
    service_errors = 0  # 服务定位错误
    type_errors = 0     # 根因类型错误
    over_prediction = 0 # 过度预测
    under_prediction = 0 # 预测不足
    
    for result in detailed_results:
        predicted = result['predicted']
        actual = result['actual']
        
        if result['f1_score'] == 0.0:
            # 完全错误
            predicted_services = set([p.split('.')[0] for p in predicted])
            actual_services = set([a.split('.')[0] for a in actual])
            
            if not predicted_services.intersection(actual_services):
                service_errors += 1
            else:
                type_errors += 1
        else:
            # 部分错误
            if len(predicted) > len(actual):
                over_prediction += 1
            elif len(predicted) < len(actual):
                under_prediction += 1
    
    # 创建错误分析图
    error_types = ['服务定位错误', '根因类型错误', '过度预测', '预测不足']
    error_counts = [service_errors, type_errors, over_prediction, under_prediction]
    colors = ['#FF6B6B', '#FFA07A', '#FFD700', '#87CEEB']
    
    fig, ax = plt.subplots(1, 1, figsize=(10, 6))
    bars = ax.bar(error_types, error_counts, color=colors, alpha=0.8)
    
    # 添加数值标签
    for bar, count in zip(bars, error_counts):
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height + 0.1,
                f'{count}', ha='center', va='bottom', fontsize=12, fontweight='bold')
    
    ax.set_title('错误类型分析', fontsize=16, fontweight='bold', pad=20)
    ax.set_ylabel('错误数量', fontsize=12)
    ax.grid(True, alpha=0.3, axis='y')
    
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.savefig(os.path.join(output_dir, 'error_analysis.png'), dpi=300, bbox_inches='tight')
    plt.close()
    print("✅ 生成错误分析图: error_analysis.png")

def create_service_accuracy_analysis(report, output_dir):
    """创建服务维度准确性分析"""
    detailed_results = report['detailed_results']
    
    # 统计各服务的预测情况
    service_stats = {}
    
    for result in detailed_results:
        predicted = result['predicted']
        actual = result['actual']
        
        # 统计实际服务
        for root_cause in actual:
            service = root_cause.split('.')[0]
            if service not in service_stats:
                service_stats[service] = {'predicted_correct': 0, 'total': 0, 'total_predicted': 0}
            service_stats[service]['total'] += 1
        
        # 统计预测服务
        for root_cause in predicted:
            service = root_cause.split('.')[0]
            if service not in service_stats:
                service_stats[service] = {'predicted_correct': 0, 'total': 0, 'total_predicted': 0}
            service_stats[service]['total_predicted'] += 1
            
            # 检查是否预测正确
            if any(actual_rc.startswith(service + '.') for actual_rc in actual):
                service_stats[service]['predicted_correct'] += 1
    
    # 计算准确率
    services = []
    accuracies = []
    totals = []
    
    for service, stats in service_stats.items():
        if stats['total_predicted'] > 0:
            accuracy = stats['predicted_correct'] / stats['total_predicted']
            services.append(service)
            accuracies.append(accuracy)
            totals.append(stats['total_predicted'])
    
    if services:
        # 创建服务准确性图
        fig, ax = plt.subplots(1, 1, figsize=(12, 8))
        
        # 按准确率排序
        sorted_data = sorted(zip(accuracies, services, totals), reverse=True)
        sorted_acc, sorted_services, sorted_totals = zip(*sorted_data)
        
        colors = ['#2E8B57' if acc > 0.5 else '#FF6B6B' if acc > 0 else '#8B0000' 
                  for acc in sorted_acc]
        
        bars = ax.barh(range(len(sorted_services)), sorted_acc, color=colors, alpha=0.7)
        
        # 添加标签
        for i, (bar, acc, total) in enumerate(zip(bars, sorted_acc, sorted_totals)):
            width = bar.get_width()
            ax.text(width + 0.01, bar.get_y() + bar.get_height()/2.,
                    f'{acc:.2f} ({total}次)', ha='left', va='center', fontsize=10)
        
        ax.set_yticks(range(len(sorted_services)))
        ax.set_yticklabels(sorted_services)
        ax.set_xlabel('服务定位准确率', fontsize=12)
        ax.set_title('各服务预测准确率分析', fontsize=16, fontweight='bold', pad=20)
        ax.grid(True, alpha=0.3, axis='x')
        ax.set_xlim(0, 1.1)
        
        plt.tight_layout()
        plt.savefig(os.path.join(output_dir, 'service_accuracy_analysis.png'), dpi=300, bbox_inches='tight')
        plt.close()
        print("✅ 生成服务准确性分析图: service_accuracy_analysis.png")

def main():
    """主函数"""
    # 查找最新的评估报告
    report_files = [f for f in os.listdir('.') if f.startswith('evaluation_report_') and f.endswith('.json')]
    if not report_files:
        print("❌ 未找到评估报告文件")
        return
    
    latest_report = max(report_files)
    print(f"📊 使用评估报告: {latest_report}")
    
    # 加载报告
    report = load_evaluation_report(latest_report)
    
    # 创建输出目录
    output_dir = 'evaluation_charts'
    os.makedirs(output_dir, exist_ok=True)
    
    print("🎨 开始生成可视化图表...")
    
    try:
        # 生成各类图表
        create_performance_summary_chart(report, output_dir)
        create_f1_score_distribution(report, output_dir)
        create_coverage_analysis(report, output_dir)
        create_error_analysis(report, output_dir)
        create_service_accuracy_analysis(report, output_dir)
        
        print(f"\n🎉 所有图表已生成完成，保存在 {output_dir}/ 目录下")
        
    except ImportError as e:
        if 'matplotlib' in str(e):
            print("❌ 缺少matplotlib库，请安装: pip install matplotlib seaborn pandas")
        else:
            print(f"❌ 缺少依赖库: {e}")
    except Exception as e:
        print(f"❌ 生成图表时出错: {e}")

if __name__ == "__main__":
    main()


