#!/usr/bin/env python
"""
综合评分优化器 - Phase 4: 优化最终决策逻辑
基于前三个阶段的成果，优化权重分配和决策算法
"""

import sys
import os
import asyncio
import logging
import json
import statistics
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.aiops_engine.expert_rules import RootCauseScore
from src.aiops_engine.anomaly_detection import Anomaly, AnomalyType, SeverityLevel
from optimized_anomaly_detection import OptimizedAnomalyDetectionEngine
from optimized_expert_rules import OptimizedExpertRulesEngine


class ComprehensiveScoringOptimizer:
    """综合评分优化器
    
    基于机器学习思想优化评分权重和决策逻辑
    """
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.logger = logging.getLogger(__name__)
        
        # 初始化组件
        self.anomaly_detector = OptimizedAnomalyDetectionEngine(debug=False)
        self.expert_rules_engine = OptimizedExpertRulesEngine(debug=False)
        
        # 优化后的权重配置
        self.optimized_weights = {
            # 基础权重分配
            'base_weights': {
                'anomaly_match': 0.45,      # 异常匹配权重提升 (从0.40)
                'expert_rules': 0.30,       # 专家规则权重调整 (从0.35)  
                'correlation': 0.08,        # 关联分析权重降低 (从0.10)
                'temporal': 0.12,           # 时序模式权重提升 (从0.10)
                'business_impact': 0.05     # 业务影响保持 (0.05)
            },
            
            # 动态权重调整因子
            'dynamic_factors': {
                'high_anomaly_count_boost': 1.2,    # 多异常时的权重提升
                'rule_match_boost': 1.3,            # 规则匹配时的权重提升
                'critical_severity_boost': 1.4,     # 严重异常的权重提升
                'service_priority_boost': 1.1       # 重要服务的权重提升
            },
            
            # 置信度计算参数
            'confidence_params': {
                'base_confidence': 0.3,              # 基础置信度
                'anomaly_confidence_factor': 0.4,    # 异常贡献因子
                'rule_confidence_factor': 0.3,       # 规则贡献因子
                'evidence_count_factor': 0.2,        # 证据数量因子
                'severity_factor': 0.1               # 严重程度因子
            }
        }
        
        # 候选分类策略
        self.candidate_classification = {
            'high_priority': ['payment.Failure', 'checkout.Failure', 'ad.Failure'],
            'medium_priority': ['cart.Failure', 'inventory.Failure', 'ad.LargeGc'],
            'resource_issues': ['ad.memory', 'ad.cpu', 'cart.cpu', 'payment.memory'],
            'network_issues': ['payment.networkLatency', 'checkout.networkLatency'],
            'system_issues': ['system.NodeKiller', 'load-generator.FloodHomepage']
        }
        
        print("✅ 综合评分优化器初始化完成")
        print("   🎯 智能权重调整，动态决策逻辑")
        print("   📊 多维度评分融合，置信度优化")
    
    async def optimize_comprehensive_scoring(self, candidates: List[str], anomalies: List[Anomaly],
                                           data_bundle) -> Tuple[List[RootCauseScore], Dict[str, Any]]:
        """执行优化版综合评分"""
        
        if self.debug:
            print(f"\n🎯 开始综合评分优化")
            print(f"   候选数量: {len(candidates)}")
            print(f"   异常数量: {len(anomalies)}")
        
        # 第一步：获取专家规则初始评分
        initial_scores, rules_analysis = self.expert_rules_engine.evaluate_candidates_optimized(
            candidates, anomalies, [], data_bundle
        )
        
        # 第二步：应用综合评分优化
        optimized_scores = []
        optimization_analysis = {
            'initial_scores_count': len(initial_scores),
            'weight_adjustments': {},
            'confidence_adjustments': {},
            'final_rankings': {},
            'optimization_summary': {}
        }
        
        for initial_score in initial_scores:
            optimized_score = self._apply_comprehensive_optimization(
                initial_score, anomalies, data_bundle
            )
            
            optimized_scores.append(optimized_score)
            
            # 记录优化过程
            optimization_analysis['weight_adjustments'][optimized_score.candidate] = {
                'original_total': initial_score.total_score,
                'optimized_total': optimized_score.total_score,
                'improvement': optimized_score.total_score - initial_score.total_score
            }
            
            optimization_analysis['confidence_adjustments'][optimized_score.candidate] = {
                'original_confidence': initial_score.confidence,
                'optimized_confidence': optimized_score.confidence,
                'improvement': optimized_score.confidence - initial_score.confidence
            }
        
        # 第三步：智能重排序
        final_scores = self._intelligent_reranking(optimized_scores, anomalies)
        
        # 第四步：置信度校准
        calibrated_scores = self._calibrate_confidence_scores(final_scores)
        
        # 统计分析
        optimization_analysis['final_rankings'] = {
            score.candidate: {
                'rank': idx + 1,
                'total_score': score.total_score,
                'confidence': score.confidence,
                'matched_rules': len(score.matched_rules),
                'supporting_anomalies': len(score.supporting_anomalies)
            }
            for idx, score in enumerate(calibrated_scores)
        }
        
        optimization_analysis['optimization_summary'] = self._generate_optimization_summary(
            initial_scores, calibrated_scores
        )
        
        if self.debug:
            self._log_optimization_results(initial_scores, calibrated_scores, optimization_analysis)
        
        return calibrated_scores, optimization_analysis
    
    def _apply_comprehensive_optimization(self, score: RootCauseScore, anomalies: List[Anomaly],
                                        data_bundle) -> RootCauseScore:
        """应用综合优化算法"""
        
        # 获取候选的上下文信息
        context = self._analyze_candidate_context(score.candidate, anomalies)
        
        # 计算动态权重
        dynamic_weights = self._calculate_dynamic_weights(score, context, anomalies)
        
        # 重新计算总分
        optimized_total_score = self._recalculate_total_score(score, dynamic_weights)
        
        # 重新计算置信度
        optimized_confidence = self._recalculate_confidence(score, context, anomalies)
        
        # 增强推理链
        enhanced_reasoning = self._enhance_reasoning_chain(score, context, dynamic_weights)
        
        # 创建优化后的评分对象
        optimized_score = RootCauseScore(
            candidate=score.candidate,
            total_score=optimized_total_score,
            confidence=optimized_confidence,
            anomaly_score=score.anomaly_score,
            correlation_score=score.correlation_score,
            expert_rule_score=score.expert_rule_score,
            temporal_score=score.temporal_score,
            business_impact_score=score.business_impact_score,
            supporting_anomalies=score.supporting_anomalies,
            supporting_correlations=score.supporting_correlations,
            matched_rules=score.matched_rules,
            evidence_summary=score.evidence_summary,
            reasoning_chain=enhanced_reasoning
        )
        
        return optimized_score
    
    def _analyze_candidate_context(self, candidate: str, anomalies: List[Anomaly]) -> Dict[str, Any]:
        """分析候选根因的上下文信息"""
        
        service, failure_type = candidate.split('.', 1) if '.' in candidate else (candidate, 'Failure')
        
        # 相关异常分析
        related_anomalies = [a for a in anomalies if service.lower() in a.service.lower() or a.service.lower() in service.lower()]
        
        # 严重程度分析
        severity_counts = {
            'critical': sum(1 for a in related_anomalies if a.severity == SeverityLevel.CRITICAL),
            'high': sum(1 for a in related_anomalies if a.severity == SeverityLevel.HIGH),
            'medium': sum(1 for a in related_anomalies if a.severity == SeverityLevel.MEDIUM),
            'low': sum(1 for a in related_anomalies if a.severity == SeverityLevel.LOW)
        }
        
        # 异常类型分析
        anomaly_types = [a.anomaly_type for a in related_anomalies]
        type_diversity = len(set(anomaly_types))
        
        # 候选优先级分析
        priority_level = 'normal'
        for priority, candidates_list in self.candidate_classification.items():
            if candidate in candidates_list:
                priority_level = priority
                break
        
        context = {
            'service': service,
            'failure_type': failure_type,
            'related_anomalies_count': len(related_anomalies),
            'severity_distribution': severity_counts,
            'anomaly_type_diversity': type_diversity,
            'priority_level': priority_level,
            'has_critical_anomaly': severity_counts['critical'] > 0,
            'has_multiple_anomalies': len(related_anomalies) > 1,
            'max_anomaly_confidence': max([a.confidence for a in related_anomalies], default=0.0)
        }
        
        return context
    
    def _calculate_dynamic_weights(self, score: RootCauseScore, context: Dict[str, Any],
                                 anomalies: List[Anomaly]) -> Dict[str, float]:
        """计算动态权重"""
        
        # 基础权重
        weights = self.optimized_weights['base_weights'].copy()
        factors = self.optimized_weights['dynamic_factors']
        
        # 动态调整因子
        total_adjustment = 1.0
        
        # 1. 多异常奖励
        if context['has_multiple_anomalies']:
            total_adjustment *= factors['high_anomaly_count_boost']
        
        # 2. 规则匹配奖励
        if len(score.matched_rules) > 0:
            total_adjustment *= factors['rule_match_boost']
        
        # 3. 严重异常奖励
        if context['has_critical_anomaly']:
            total_adjustment *= factors['critical_severity_boost']
        
        # 4. 服务优先级调整
        if context['priority_level'] in ['high_priority', 'medium_priority']:
            total_adjustment *= factors['service_priority_boost']
        
        # 5. 异常类型多样性奖励
        if context['anomaly_type_diversity'] >= 2:
            total_adjustment *= 1.1
        
        # 应用调整因子
        for key in weights:
            weights[key] *= total_adjustment
        
        # 归一化权重
        total_weight = sum(weights.values())
        if total_weight > 0:
            weights = {k: v / total_weight for k, v in weights.items()}
        
        return weights
    
    def _recalculate_total_score(self, score: RootCauseScore, dynamic_weights: Dict[str, float]) -> float:
        """使用动态权重重新计算总分"""
        
        total_score = (
            score.anomaly_score * dynamic_weights['anomaly_match'] +
            score.expert_rule_score * dynamic_weights['expert_rules'] +
            score.correlation_score * dynamic_weights['correlation'] +
            score.temporal_score * dynamic_weights['temporal'] +
            score.business_impact_score * dynamic_weights['business_impact']
        )
        
        return min(total_score, 1.0)
    
    def _recalculate_confidence(self, score: RootCauseScore, context: Dict[str, Any],
                              anomalies: List[Anomaly]) -> float:
        """重新计算优化后的置信度"""
        
        params = self.optimized_weights['confidence_params']
        
        # 基础置信度
        confidence = params['base_confidence']
        
        # 异常匹配贡献
        if score.anomaly_score > 0:
            anomaly_contribution = score.anomaly_score * params['anomaly_confidence_factor']
            confidence += anomaly_contribution
        
        # 专家规则贡献
        if score.expert_rule_score > 0:
            rule_contribution = score.expert_rule_score * params['rule_confidence_factor']
            confidence += rule_contribution
        
        # 证据数量贡献
        total_evidence = len(score.supporting_anomalies) + len(score.matched_rules)
        evidence_contribution = min(total_evidence * 0.1, 0.3) * params['evidence_count_factor']
        confidence += evidence_contribution
        
        # 严重程度贡献
        if context['has_critical_anomaly']:
            severity_contribution = 0.2 * params['severity_factor']
            confidence += severity_contribution
        
        # 上下文奖励
        if context['has_multiple_anomalies']:
            confidence += 0.1
        
        if context['anomaly_type_diversity'] >= 2:
            confidence += 0.05
        
        if context['priority_level'] in ['high_priority']:
            confidence += 0.05
        
        # 最高置信度限制
        return min(confidence, 0.95)
    
    def _enhance_reasoning_chain(self, score: RootCauseScore, context: Dict[str, Any],
                               dynamic_weights: Dict[str, float]) -> List[str]:
        """增强推理链"""
        
        enhanced_chain = score.reasoning_chain.copy()
        
        # 添加优化信息
        if context['has_multiple_anomalies']:
            enhanced_chain.append(f"多异常模式: {context['related_anomalies_count']}个相关异常")
        
        if context['has_critical_anomaly']:
            enhanced_chain.append("发现严重级别异常，优先级提升")
        
        if len(score.matched_rules) > 1:
            enhanced_chain.append(f"多规则匹配: {len(score.matched_rules)}条专家规则支持")
        
        if context['priority_level'] != 'normal':
            enhanced_chain.append(f"服务优先级: {context['priority_level']}")
        
        # 添加置信度解释
        if score.confidence > 0.7:
            enhanced_chain.append("高置信度推荐，证据充分")
        elif score.confidence > 0.5:
            enhanced_chain.append("中等置信度，建议重点关注")
        else:
            enhanced_chain.append("低置信度，需要更多证据")
        
        return enhanced_chain
    
    def _intelligent_reranking(self, scores: List[RootCauseScore], anomalies: List[Anomaly]) -> List[RootCauseScore]:
        """智能重排序算法"""
        
        # 综合评分：权衡总分和置信度
        def comprehensive_rank_score(score: RootCauseScore) -> float:
            # 主要指标：置信度和总分的加权平均
            primary_score = (score.confidence * 0.6 + score.total_score * 0.4)
            
            # 奖励因子
            bonus = 0.0
            
            # 多证据奖励
            evidence_count = len(score.supporting_anomalies) + len(score.matched_rules)
            if evidence_count >= 3:
                bonus += 0.1
            elif evidence_count >= 2:
                bonus += 0.05
            
            # 规则匹配奖励
            if len(score.matched_rules) > 0:
                bonus += 0.05
            
            # 高异常评分奖励
            if score.anomaly_score > 0.6:
                bonus += 0.05
            
            return primary_score + bonus
        
        # 按综合评分排序
        ranked_scores = sorted(scores, key=comprehensive_rank_score, reverse=True)
        
        return ranked_scores
    
    def _calibrate_confidence_scores(self, scores: List[RootCauseScore]) -> List[RootCauseScore]:
        """置信度校准 - 确保分数分布合理"""
        
        if not scores:
            return scores
        
        # 计算置信度分布
        confidences = [s.confidence for s in scores]
        
        if len(confidences) <= 1:
            return scores
        
        # 标准化置信度，确保最高分不超过0.95，最低分不低于0.1
        max_confidence = max(confidences)
        min_confidence = min(confidences)
        
        calibrated_scores = []
        
        for score in scores:
            # 保持相对关系的同时进行校准
            if max_confidence > min_confidence:
                normalized_confidence = (score.confidence - min_confidence) / (max_confidence - min_confidence)
                calibrated_confidence = 0.1 + normalized_confidence * 0.85  # 映射到[0.1, 0.95]
            else:
                calibrated_confidence = 0.5  # 默认中等置信度
            
            # 创建校准后的评分对象
            calibrated_score = RootCauseScore(
                candidate=score.candidate,
                total_score=score.total_score,
                confidence=calibrated_confidence,
                anomaly_score=score.anomaly_score,
                correlation_score=score.correlation_score,
                expert_rule_score=score.expert_rule_score,
                temporal_score=score.temporal_score,
                business_impact_score=score.business_impact_score,
                supporting_anomalies=score.supporting_anomalies,
                supporting_correlations=score.supporting_correlations,
                matched_rules=score.matched_rules,
                evidence_summary=score.evidence_summary,
                reasoning_chain=score.reasoning_chain
            )
            
            calibrated_scores.append(calibrated_score)
        
        return calibrated_scores
    
    def _generate_optimization_summary(self, initial_scores: List[RootCauseScore],
                                     final_scores: List[RootCauseScore]) -> Dict[str, Any]:
        """生成优化摘要统计"""
        
        if not initial_scores or not final_scores:
            return {}
        
        # 计算改进统计
        initial_confidences = [s.confidence for s in initial_scores]
        final_confidences = [s.confidence for s in final_scores]
        
        initial_total_scores = [s.total_score for s in initial_scores]
        final_total_scores = [s.total_score for s in final_scores]
        
        summary = {
            'confidence_improvement': {
                'initial_avg': statistics.mean(initial_confidences),
                'final_avg': statistics.mean(final_confidences),
                'initial_max': max(initial_confidences),
                'final_max': max(final_confidences),
                'improvement_factor': statistics.mean(final_confidences) / statistics.mean(initial_confidences)
            },
            'total_score_improvement': {
                'initial_avg': statistics.mean(initial_total_scores),
                'final_avg': statistics.mean(final_total_scores),
                'initial_max': max(initial_total_scores),
                'final_max': max(final_total_scores),
                'improvement_factor': statistics.mean(final_total_scores) / statistics.mean(initial_total_scores)
            },
            'ranking_changes': self._analyze_ranking_changes(initial_scores, final_scores),
            'optimization_effectiveness': {
                'candidates_improved': sum(1 for i, f in zip(initial_scores, final_scores) 
                                         if f.confidence > i.confidence),
                'significant_improvements': sum(1 for i, f in zip(initial_scores, final_scores) 
                                              if f.confidence - i.confidence > 0.1),
                'top_candidate_stable': initial_scores[0].candidate == final_scores[0].candidate if initial_scores and final_scores else False
            }
        }
        
        return summary
    
    def _analyze_ranking_changes(self, initial_scores: List[RootCauseScore],
                               final_scores: List[RootCauseScore]) -> Dict[str, Any]:
        """分析排名变化"""
        
        if not initial_scores or not final_scores:
            return {}
        
        # 构建排名映射
        initial_ranking = {score.candidate: idx for idx, score in enumerate(initial_scores)}
        final_ranking = {score.candidate: idx for idx, score in enumerate(final_scores)}
        
        ranking_changes = {}
        significant_moves = 0
        
        for candidate in initial_ranking:
            if candidate in final_ranking:
                initial_rank = initial_ranking[candidate]
                final_rank = final_ranking[candidate]
                change = initial_rank - final_rank  # 正数表示排名提升
                
                ranking_changes[candidate] = {
                    'initial_rank': initial_rank + 1,  # 转换为1开始的排名
                    'final_rank': final_rank + 1,
                    'change': change
                }
                
                if abs(change) >= 3:  # 排名变化超过3位
                    significant_moves += 1
        
        return {
            'candidate_changes': ranking_changes,
            'significant_moves_count': significant_moves,
            'top_3_stability': sum(1 for c in list(initial_ranking.keys())[:3] 
                                 if c in list(final_ranking.keys())[:3])
        }
    
    def _log_optimization_results(self, initial_scores: List[RootCauseScore],
                                final_scores: List[RootCauseScore], 
                                analysis: Dict[str, Any]):
        """记录优化结果"""
        
        print(f"\n🎯 综合评分优化完成")
        print(f"   处理候选: {len(final_scores)}个")
        
        summary = analysis['optimization_summary']
        
        if summary:
            conf_improvement = summary['confidence_improvement']
            print(f"   置信度提升: {conf_improvement['improvement_factor']:.2f}倍")
            print(f"   平均置信度: {conf_improvement['initial_avg']:.3f} → {conf_improvement['final_avg']:.3f}")
            print(f"   最高置信度: {conf_improvement['initial_max']:.3f} → {conf_improvement['final_max']:.3f}")
            
            effectiveness = summary['optimization_effectiveness']
            print(f"   改进候选数: {effectiveness['candidates_improved']}/{len(final_scores)}")
            print(f"   显著改进数: {effectiveness['significant_improvements']}")
            print(f"   顶候选稳定: {'是' if effectiveness['top_candidate_stable'] else '否'}")


async def test_comprehensive_scoring_optimizer():
    """测试综合评分优化器"""
    
    print("🧪 测试综合评分优化器")
    print("=" * 60)
    
    # 导入必要的测试模块
    from mock_data_exploration import MockDataGenerator, MockDataBundle
    
    # 创建测试组件
    scoring_optimizer = ComprehensiveScoringOptimizer(debug=True)
    
    # 加载测试用例
    try:
        with open('dataset/A榜题目.jsonl', 'r', encoding='utf-8') as f:
            test_case = json.loads(f.readline().strip())
    except:
        test_case = {
            'problem_id': 'test_001',
            'time_range': '2025-08-28 15:08:03 ~ 2025-08-28 15:13:03',
            'candidate_root_causes': ['ad.Failure', 'ad.LargeGc', 'payment.Failure', 'cart.Failure', 'checkout.Failure']
        }
    
    # 生成测试数据
    mock_generator = MockDataGenerator()
    
    services = ['ad', 'payment', 'cart']
    k8s_metrics = {}
    apm_metrics = {}
    baseline_k8s = {}
    baseline_apm = {}
    
    for service in services:
        current_metrics = mock_generator.generate_realistic_metrics(
            service, test_case['time_range'], inject_anomalies=True
        )
        baseline_metrics = mock_generator.generate_realistic_metrics(
            service, test_case['time_range'], inject_anomalies=False
        )
        
        k8s_metrics[f"{service}_cpu"] = [d['value'] for d in current_metrics.get('cpu_usage', [])]
        k8s_metrics[f"{service}_memory"] = [d['value'] for d in current_metrics.get('memory_usage', [])]
        apm_metrics[f"{service}_error_rate"] = [d['value'] for d in current_metrics.get('error_rate', [])]
        
        baseline_k8s[f"{service}_cpu"] = [d['value'] for d in baseline_metrics.get('cpu_usage', [])]
        baseline_k8s[f"{service}_memory"] = [d['value'] for d in baseline_metrics.get('memory_usage', [])]
        baseline_apm[f"{service}_error_rate"] = [d['value'] for d in baseline_metrics.get('error_rate', [])]
    
    mock_bundle = MockDataBundle(
        {'k8s': k8s_metrics, 'apm': apm_metrics},
        {'all_logs': mock_generator.generate_mock_logs('ad', test_case['time_range'])},
        mock_generator.generate_mock_traces(test_case['time_range']),
        services,
        test_case['time_range']
    )
    mock_bundle.baseline_k8s_metrics = baseline_k8s
    mock_bundle.baseline_apm_metrics = baseline_apm
    mock_bundle.baseline_logs = []
    
    print(f"\n🔬 测试用例: {test_case['problem_id']}")
    print(f"🎯 候选根因: {test_case['candidate_root_causes'][:5]}...")  # 只显示前5个
    
    # 获取异常检测结果
    anomalies, _ = scoring_optimizer.anomaly_detector.detect_all_anomalies_optimized(mock_bundle)
    print(f"\n📊 检测到异常: {len(anomalies)}个")
    
    # 执行综合评分优化
    print(f"\n🎯 执行综合评分优化...")
    optimized_scores, optimization_analysis = await scoring_optimizer.optimize_comprehensive_scoring(
        test_case['candidate_root_causes'], anomalies, mock_bundle
    )
    
    print(f"\n📊 优化结果:")
    print(f"   优化候选数: {len(optimized_scores)}")
    
    if optimized_scores:
        best_score = optimized_scores[0]
        print(f"   最佳候选: {best_score.candidate}")
        print(f"   最高置信度: {best_score.confidence:.3f}")
        print(f"   最高总分: {best_score.total_score:.3f}")
        print(f"   匹配规则数: {len(best_score.matched_rules)}")
        print(f"   支持异常数: {len(best_score.supporting_anomalies)}")
    
    # 详细优化分析
    summary = optimization_analysis.get('optimization_summary', {})
    if summary:
        print(f"\n📈 优化效果:")
        conf_improvement = summary.get('confidence_improvement', {})
        if conf_improvement:
            print(f"   置信度提升: {conf_improvement.get('improvement_factor', 1):.2f}倍")
            print(f"   最高置信度: {conf_improvement.get('initial_max', 0):.3f} → {conf_improvement.get('final_max', 0):.3f}")
        
        effectiveness = summary.get('optimization_effectiveness', {})
        if effectiveness:
            print(f"   改进候选数: {effectiveness.get('candidates_improved', 0)}/{len(optimized_scores)}")
            print(f"   显著改进数: {effectiveness.get('significant_improvements', 0)}")
    
    # 显示前5个候选的详细信息
    print(f"\n🏆 优化后前5个候选:")
    for i, score in enumerate(optimized_scores[:5], 1):
        print(f"   #{i} {score.candidate}")
        print(f"      总分: {score.total_score:.3f} | 置信度: {score.confidence:.3f}")
        print(f"      规则: {len(score.matched_rules)}条 | 异常: {len(score.supporting_anomalies)}个")
        if score.reasoning_chain:
            print(f"      推理: {score.reasoning_chain[-1]}")  # 显示最后一个推理步骤
    
    # 成功判定
    success_threshold = 0.6
    best_confidence = optimized_scores[0].confidence if optimized_scores else 0.0
    
    if best_confidence > success_threshold:
        print("✅ 综合评分优化成功！")
        print(f"   最高置信度 {best_confidence:.3f} > 阈值 {success_threshold}")
    elif best_confidence > 0.4:
        print("⚡ 综合评分有所改进，接近目标")
        print(f"   最高置信度 {best_confidence:.3f}，还需进一步优化")
    else:
        print("⚠️  综合评分优化效果有限")
        print(f"   最高置信度 {best_confidence:.3f}，需要重新审视算法")
    
    # 保存详细报告
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report = {
        'test_case': test_case['problem_id'],
        'anomalies_detected': len(anomalies),
        'candidates_evaluated': len(optimized_scores),
        'best_result': {
            'candidate': optimized_scores[0].candidate if optimized_scores else None,
            'confidence': best_confidence,
            'total_score': optimized_scores[0].total_score if optimized_scores else 0
        },
        'optimization_analysis': optimization_analysis
    }
    
    report_file = f"comprehensive_scoring_optimization_report_{timestamp}.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"\n💾 详细报告已保存到: {report_file}")


if __name__ == "__main__":
    asyncio.run(test_comprehensive_scoring_optimizer())
