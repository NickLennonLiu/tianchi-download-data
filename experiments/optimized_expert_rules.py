#!/usr/bin/env python
"""
优化版专家规则引擎 - Phase 3: 基于实际异常检测结果优化规则
解决规则过严、匹配率低、置信度不足等问题
"""

import sys
import os
import asyncio
import logging
import json
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.aiops_engine.expert_rules import ExpertRulesEngine, ExpertRule, RootCauseScore
from src.aiops_engine.anomaly_detection import Anomaly, AnomalyType, SeverityLevel, ServiceCorrelation


class OptimizedExpertRulesEngine(ExpertRulesEngine):
    """优化版专家规则引擎
    
    解决的问题：
    1. 规则过于严格导致匹配率低
    2. 异常类型要求不合理
    3. base_score偏低导致置信度不足
    4. 服务名映射不准确
    """
    
    def __init__(self, debug: bool = False):
        # 先调用父类构造函数获取基础配置
        super().__init__(debug)
        
        # 用优化后的规则替换原有规则
        self.optimized_rules = self._initialize_optimized_expert_rules()
        self.original_rules = self.rules.copy()  # 保留原始规则用于对比
        self.rules = self.optimized_rules
        
        # 增强服务名映射
        self.enhanced_service_mappings = {
            'ad': ['ad', 'advertisement', 'ads'],
            'cart': ['cart', 'shopping-cart', 'shopping_cart'], 
            'payment': ['payment', 'pay', 'billing'],
            'checkout': ['checkout', 'order'],
            'inventory': ['inventory', 'stock', 'warehouse'],
            'recommendation': ['recommendation', 'recommend', 'rec'],
            'system': ['system', 'k8s-cluster', 'cluster'],
            'unknown': ['unknown', 'default']
        }
        
        print("✅ 优化版专家规则引擎初始化完成")
        print(f"   📊 优化规则: {len(self.optimized_rules)}条")
        print(f"   📊 原始规则: {len(self.original_rules)}条")
        print("   🎯 规则更宽松，匹配率更高，置信度优化")
    
    def evaluate_candidates_optimized(self, candidates: List[str], anomalies: List[Anomaly], 
                                    correlations: List[ServiceCorrelation], 
                                    data_bundle) -> Tuple[List[RootCauseScore], Dict[str, Any]]:
        """优化版候选根因评估 - 返回评分结果和详细分析"""
        
        if self.debug:
            self.logger.info(f"🧠 开始优化版专家规则评估: {len(candidates)} 个候选")
            self.logger.info(f"   输入异常: {len(anomalies)} 个")
            for anomaly in anomalies:
                self.logger.info(f"     - {anomaly.service}: {anomaly.anomaly_type.value} ({anomaly.severity.value})")
        
        analysis_info = {
            'rule_matching_analysis': {},
            'candidate_analysis': {},
            'optimization_applied': True,
            'matching_stats': {}
        }
        
        scored_candidates = []
        rule_matching_stats = {
            'rules_evaluated': len(self.rules),
            'rules_matched': 0,
            'candidates_with_rules': 0,
            'avg_rule_score': 0.0
        }
        
        for candidate in candidates:
            candidate_analysis = self._evaluate_single_candidate_optimized(
                candidate, anomalies, correlations, data_bundle
            )
            scored_candidates.append(candidate_analysis['score'])
            analysis_info['candidate_analysis'][candidate] = candidate_analysis['details']
            
            if candidate_analysis['details']['matched_rules_count'] > 0:
                rule_matching_stats['candidates_with_rules'] += 1
        
        # 按置信度和总分排序
        scored_candidates.sort(key=lambda x: (x.confidence, x.total_score), reverse=True)
        
        # 统计信息
        rule_matching_stats['rules_matched'] = sum(len(analysis_info['candidate_analysis'][c]['matched_rules']) for c in candidates)
        rule_matching_stats['avg_rule_score'] = sum(s.expert_rule_score for s in scored_candidates) / len(scored_candidates) if scored_candidates else 0
        
        analysis_info['matching_stats'] = rule_matching_stats
        
        if self.debug:
            self._log_scoring_summary_optimized(scored_candidates, analysis_info)
        
        return scored_candidates, analysis_info
    
    def _evaluate_single_candidate_optimized(self, candidate: str, anomalies: List[Anomaly],
                                           correlations: List[ServiceCorrelation], 
                                           data_bundle) -> Dict[str, Any]:
        """优化版单个候选评估"""
        
        service, failure_type = self._parse_candidate(candidate)
        
        # 1. 异常匹配评分 - 优化版
        anomaly_score, supporting_anomalies = self._score_anomaly_match_optimized(
            candidate, service, failure_type, anomalies
        )
        
        # 2. 关联性评分 - 保持原有逻辑但调整权重
        correlation_score, supporting_correlations = self._score_correlations(
            service, correlations
        )
        
        # 3. 专家规则评分 - 优化版
        expert_rule_score, matched_rules = self._score_expert_rules_optimized(
            candidate, service, failure_type, anomalies
        )
        
        # 4. 时序评分 - 优化版
        temporal_score = self._score_temporal_patterns_optimized(
            service, anomalies
        )
        
        # 5. 业务影响评分 - 优化版
        business_impact_score = self._score_business_impact_optimized(
            service, failure_type
        )
        
        # 6. 优化版综合评分
        total_score, confidence = self._calculate_comprehensive_score_optimized(
            anomaly_score, correlation_score, expert_rule_score, 
            temporal_score, business_impact_score, len(supporting_anomalies)
        )
        
        # 7. 生成推理链
        reasoning_chain = self._generate_reasoning_chain_optimized(
            candidate, anomaly_score, correlation_score, expert_rule_score,
            supporting_anomalies, matched_rules
        )
        
        # 8. 生成证据摘要
        evidence_summary = self._generate_evidence_summary(
            supporting_anomalies, supporting_correlations, matched_rules
        )
        
        score_result = RootCauseScore(
            candidate=candidate,
            total_score=total_score,
            confidence=confidence,
            anomaly_score=anomaly_score,
            correlation_score=correlation_score,
            expert_rule_score=expert_rule_score,
            temporal_score=temporal_score,
            business_impact_score=business_impact_score,
            supporting_anomalies=supporting_anomalies,
            supporting_correlations=supporting_correlations,
            matched_rules=matched_rules,
            evidence_summary=evidence_summary,
            reasoning_chain=reasoning_chain
        )
        
        return {
            'score': score_result,
            'details': {
                'service': service,
                'failure_type': failure_type,
                'matched_rules_count': len(matched_rules),
                'matched_rules': matched_rules,
                'anomaly_match_score': anomaly_score,
                'expert_rules_score': expert_rule_score,
                'supporting_anomalies_count': len(supporting_anomalies)
            }
        }
    
    def _initialize_optimized_expert_rules(self) -> List[ExpertRule]:
        """初始化优化版专家规则库"""
        
        rules = [
            # 规则1: ad.LargeGc - 优化版（更宽松的条件）
            ExpertRule(
                name="ad_large_gc_pattern_optimized",
                description="Ad服务大GC模式识别 - 优化版",
                target_candidates=["ad.LargeGc"],
                required_anomaly_types=[AnomalyType.MEMORY_LEAK],  # 只需要内存异常
                required_services=["ad"],
                min_anomaly_count=1,  # 从2降至1
                min_severity=SeverityLevel.MEDIUM,
                base_score=0.6,  # 从0.4提升至0.6
                confidence_multiplier=1.3,  # 从1.2提升至1.3
                additional_conditions={},
                supporting_evidence=[
                    "Memory usage anomaly detected in ad service",
                    "Potential GC pressure indication"
                ]
            ),
            
            # 规则2: ad.Failure - 新增规则基于ERROR_BURST
            ExpertRule(
                name="ad_failure_pattern",
                description="Ad服务故障模式 - 基于错误爆发",
                target_candidates=["ad.Failure"],
                required_anomaly_types=[AnomalyType.ERROR_BURST],
                required_services=["ad"],
                min_anomaly_count=1,
                min_severity=SeverityLevel.MEDIUM,  # 从HIGH降至MEDIUM
                base_score=0.7,  # 高分
                confidence_multiplier=1.4,
                additional_conditions={},
                supporting_evidence=[
                    "Error burst detected in ad service",
                    "Service failure pattern identified"
                ]
            ),
            
            # 规则3: 内存泄漏模式 - 优化版
            ExpertRule(
                name="memory_leak_pattern_optimized",
                description="内存泄漏模式识别 - 优化版",
                target_candidates=["ad.memory", "cart.memory", "payment.memory", "ad.LargeGc"],
                required_anomaly_types=[AnomalyType.MEMORY_LEAK],
                required_services=[],  # 任意服务
                min_anomaly_count=1,
                min_severity=SeverityLevel.MEDIUM,  # 从HIGH降至MEDIUM
                base_score=0.6,  # 从0.35提升至0.6
                confidence_multiplier=1.3,  # 从1.1提升至1.3
                additional_conditions={},
                supporting_evidence=[
                    "Memory usage continuously increasing",
                    "Memory leak pattern detected"
                ]
            ),
            
            # 规则4: 错误爆发模式 - 优化版
            ExpertRule(
                name="error_burst_pattern_optimized",
                description="错误爆发导致的服务故障 - 优化版",
                target_candidates=["ad.Failure", "cart.Failure", "payment.Failure", "checkout.Failure"],
                required_anomaly_types=[AnomalyType.ERROR_BURST],
                required_services=[],
                min_anomaly_count=1,
                min_severity=SeverityLevel.MEDIUM,  # 从HIGH降至MEDIUM
                base_score=0.7,  # 从0.35提升至0.7
                confidence_multiplier=1.4,  # 从1.1提升至1.4
                additional_conditions={},
                supporting_evidence=[
                    "Error rate significantly increased",
                    "Service failure due to error burst"
                ]
            ),
            
            # 规则5: CPU异常模式 - 新增
            ExpertRule(
                name="cpu_spike_pattern",
                description="CPU使用率异常模式",
                target_candidates=["ad.cpu", "cart.cpu", "checkout.cpu", "payment.cpu"],
                required_anomaly_types=[AnomalyType.CPU_SPIKE],
                required_services=[],
                min_anomaly_count=1,
                min_severity=SeverityLevel.MEDIUM,
                base_score=0.6,
                confidence_multiplier=1.2,
                additional_conditions={},
                supporting_evidence=[
                    "CPU usage spike detected",
                    "Resource contention pattern"
                ]
            ),
            
            # 规则6: 网络延迟模式 - 优化版
            ExpertRule(
                name="network_latency_pattern_optimized", 
                description="网络延迟级联故障模式 - 优化版",
                target_candidates=["payment.networkLatency", "checkout.networkLatency", "inventory.networkLatency"],
                required_anomaly_types=[AnomalyType.LATENCY_SPIKE],  # 移除NETWORK_TIMEOUT要求
                required_services=[],
                min_anomaly_count=1,
                min_severity=SeverityLevel.MEDIUM,
                base_score=0.6,  # 从0.3提升至0.6
                confidence_multiplier=1.3,  # 从1.0提升至1.3
                additional_conditions={},
                supporting_evidence=[
                    "Network latency significantly increased",
                    "Network performance degraded"
                ]
            ),
            
            # 规则7: 复合故障模式 - 优化版（更灵活）
            ExpertRule(
                name="resource_contention_pattern",
                description="资源争用复合故障模式",
                target_candidates=["ad.LargeGc", "cart.Failure", "payment.Failure"],
                required_anomaly_types=[AnomalyType.CPU_SPIKE, AnomalyType.MEMORY_LEAK],
                required_services=[],
                min_anomaly_count=1,  # 从2降至1（至少有一种异常类型）
                min_severity=SeverityLevel.MEDIUM,
                base_score=0.8,  # 从0.4提升至0.8
                confidence_multiplier=1.5,  # 从1.3提升至1.5
                additional_conditions={},
                supporting_evidence=[
                    "Multiple resource anomalies detected",
                    "System resource contention"
                ]
            ),
            
            # 规则8: 通用故障模式 - 新增兜底规则
            ExpertRule(
                name="general_service_failure_pattern",
                description="通用服务故障模式 - 兜底规则",
                target_candidates=[
                    "ad.Failure", "cart.Failure", "payment.Failure", "checkout.Failure", 
                    "inventory.Failure", "recommendation.Failure"
                ],
                required_anomaly_types=[
                    AnomalyType.ERROR_BURST, AnomalyType.CPU_SPIKE, AnomalyType.MEMORY_LEAK,
                    AnomalyType.LATENCY_SPIKE, AnomalyType.NETWORK_TIMEOUT
                ],
                required_services=[],
                min_anomaly_count=1,
                min_severity=SeverityLevel.LOW,  # 最宽松的要求
                base_score=0.4,  # 适中的分数
                confidence_multiplier=1.1,
                additional_conditions={},
                supporting_evidence=[
                    "Service-related anomaly detected",
                    "General service failure pattern"
                ]
            )
        ]
        
        return rules
    
    def _score_anomaly_match_optimized(self, candidate: str, service: str, failure_type: str,
                                     anomalies: List[Anomaly]) -> Tuple[float, List[Anomaly]]:
        """优化版异常匹配评分 - 更灵活的服务名匹配"""
        
        # 增强服务名匹配
        candidate_services = self._get_candidate_service_variants(service)
        
        relevant_anomalies = []
        for anomaly in anomalies:
            # 更灵活的服务匹配
            if self._is_service_match(anomaly.service, candidate_services):
                relevant_anomalies.append(anomaly)
        
        if not relevant_anomalies:
            return 0.1, []  # 从0.0提升至0.1，给予基础分
        
        # 优化评分逻辑
        score = 0.0
        supporting_anomalies = []
        
        for anomaly in relevant_anomalies:
            anomaly_contribution = 0.0
            
            # 基于异常类型和故障类型的匹配度
            if self._is_anomaly_relevant_to_failure(anomaly.anomaly_type, failure_type):
                anomaly_contribution += 0.3  # 从0.2提升至0.3
            
            # 基于严重程度
            severity_weights = {
                SeverityLevel.CRITICAL: 0.4,  # 从0.3提升至0.4
                SeverityLevel.HIGH: 0.3,      # 从0.2提升至0.3
                SeverityLevel.MEDIUM: 0.2,    # 从0.1提升至0.2
                SeverityLevel.LOW: 0.1
            }
            anomaly_contribution += severity_weights.get(anomaly.severity, 0.1)
            
            # 基于置信度
            anomaly_contribution *= anomaly.confidence
            
            score += anomaly_contribution
            supporting_anomalies.append(anomaly)
        
        # 多异常奖励（优化）
        if len(supporting_anomalies) > 1:
            score *= (1.0 + 0.2 * (len(supporting_anomalies) - 1))  # 增强多异常奖励
        
        return min(score, 1.0), supporting_anomalies
    
    def _score_expert_rules_optimized(self, candidate: str, service: str, failure_type: str,
                                     anomalies: List[Anomaly]) -> Tuple[float, List[str]]:
        """优化版专家规则评分 - 更宽松的匹配条件"""
        
        score = 0.0
        matched_rules = []
        
        candidate_services = self._get_candidate_service_variants(service)
        
        for rule in self.rules:
            if candidate in rule.target_candidates:
                # 检查规则是否匹配 - 优化版
                if self._check_rule_match_optimized(rule, candidate_services, anomalies):
                    rule_score = rule.base_score
                    
                    # 根据匹配的异常数量调整分数 - 优化版
                    matching_anomalies = self._count_matching_anomalies_optimized(rule, candidate_services, anomalies)
                    if matching_anomalies >= rule.min_anomaly_count:
                        rule_score *= rule.confidence_multiplier
                    
                    # 新增：基于匹配程度的额外奖励
                    if matching_anomalies > rule.min_anomaly_count:
                        rule_score *= (1.0 + 0.1 * (matching_anomalies - rule.min_anomaly_count))
                    
                    score += rule_score
                    matched_rules.append(rule.name)
        
        return min(score, 1.0), matched_rules
    
    def _check_rule_match_optimized(self, rule: ExpertRule, candidate_services: List[str], 
                                   anomalies: List[Anomaly]) -> bool:
        """优化版规则匹配检查 - 更灵活的条件"""
        
        # 检查服务要求 - 优化版
        if rule.required_services:
            service_match = False
            for required_service in rule.required_services:
                for candidate_service in candidate_services:
                    if self._is_service_match(required_service, [candidate_service]):
                        service_match = True
                        break
                if service_match:
                    break
            if not service_match:
                return False
        
        # 检查异常类型要求 - 优化版（支持部分匹配）
        if rule.required_anomaly_types:
            anomaly_types_found = set()
            for anomaly in anomalies:
                for candidate_service in candidate_services:
                    if self._is_service_match(anomaly.service, [candidate_service]):
                        anomaly_types_found.add(anomaly.anomaly_type)
            
            # 优化：只需要匹配至少一种所需的异常类型（而非全部）
            if not any(req_type in anomaly_types_found for req_type in rule.required_anomaly_types):
                return False
        
        # 检查异常数量要求 - 更灵活
        matching_anomalies = self._count_matching_anomalies_optimized(rule, candidate_services, anomalies)
        if matching_anomalies < rule.min_anomaly_count:
            return False
        
        # 检查严重程度要求 - 优化版
        relevant_anomalies = [a for a in anomalies 
                            for cs in candidate_services 
                            if self._is_service_match(a.service, [cs])]
        
        if not relevant_anomalies:
            return False
        
        max_severity = self._get_max_severity([a.severity for a in relevant_anomalies])
        if not self._is_severity_sufficient(max_severity, rule.min_severity):
            return False
        
        return True
    
    def _count_matching_anomalies_optimized(self, rule: ExpertRule, candidate_services: List[str],
                                          anomalies: List[Anomaly]) -> int:
        """优化版异常匹配计数"""
        
        count = 0
        for anomaly in anomalies:
            # 服务匹配检查
            service_matches = False
            if not rule.required_services:  # 如果规则不限制服务
                service_matches = True
            else:
                for required_service in rule.required_services:
                    if self._is_service_match(anomaly.service, [required_service]):
                        service_matches = True
                        break
            
            # 异常类型匹配检查
            type_matches = anomaly.anomaly_type in rule.required_anomaly_types
            
            if service_matches and type_matches:
                count += 1
        
        return count
    
    def _get_candidate_service_variants(self, service: str) -> List[str]:
        """获取候选服务的所有变体名称"""
        
        variants = [service.lower()]
        
        # 从增强映射中查找
        for main_service, aliases in self.enhanced_service_mappings.items():
            if service.lower() in [alias.lower() for alias in aliases]:
                variants.extend([alias.lower() for alias in aliases])
                break
        
        return list(set(variants))
    
    def _is_service_match(self, anomaly_service: str, candidate_services: List[str]) -> bool:
        """检查异常服务与候选服务是否匹配"""
        
        anomaly_service_lower = anomaly_service.lower()
        
        for candidate_service in candidate_services:
            candidate_lower = candidate_service.lower()
            
            # 直接匹配
            if anomaly_service_lower == candidate_lower:
                return True
            
            # 包含关系匹配
            if anomaly_service_lower in candidate_lower or candidate_lower in anomaly_service_lower:
                return True
            
            # 通过映射表匹配
            for main_service, aliases in self.enhanced_service_mappings.items():
                aliases_lower = [alias.lower() for alias in aliases]
                if anomaly_service_lower in aliases_lower and candidate_lower in aliases_lower:
                    return True
        
        return False
    
    def _is_anomaly_relevant_to_failure(self, anomaly_type: AnomalyType, failure_type: str) -> bool:
        """检查异常类型与故障类型的相关性"""
        
        relevance_map = {
            'LargeGc': [AnomalyType.MEMORY_LEAK, AnomalyType.GC_PRESSURE, AnomalyType.CPU_SPIKE],
            'memory': [AnomalyType.MEMORY_LEAK],
            'cpu': [AnomalyType.CPU_SPIKE],
            'networkLatency': [AnomalyType.LATENCY_SPIKE, AnomalyType.NETWORK_TIMEOUT],
            'Failure': [AnomalyType.ERROR_BURST, AnomalyType.CPU_SPIKE, AnomalyType.MEMORY_LEAK, AnomalyType.LATENCY_SPIKE],
            'Unreachable': [AnomalyType.NETWORK_TIMEOUT, AnomalyType.LATENCY_SPIKE]
        }
        
        relevant_types = relevance_map.get(failure_type, [])
        return anomaly_type in relevant_types
    
    def _calculate_comprehensive_score_optimized(self, anomaly_score: float, correlation_score: float,
                                               expert_rule_score: float, temporal_score: float, 
                                               business_impact_score: float, anomaly_count: int) -> Tuple[float, float]:
        """优化版综合评分计算 - 调整权重分配"""
        
        # 优化权重分配：提高异常匹配和专家规则的权重
        weights = {
            'anomaly': 0.40,        # 从0.35提升至0.40
            'expert_rules': 0.35,   # 从0.30提升至0.35
            'correlation': 0.10,    # 从0.15降至0.10
            'temporal': 0.10,       # 保持0.10
            'business': 0.05        # 从0.10降至0.05
        }
        
        total_score = (
            anomaly_score * weights['anomaly'] +
            expert_rule_score * weights['expert_rules'] +
            correlation_score * weights['correlation'] +
            temporal_score * weights['temporal'] +
            business_impact_score * weights['business']
        )
        
        # 置信度计算 - 优化版
        confidence_factors = []
        
        # 基础置信度
        if anomaly_score > 0.5:
            confidence_factors.append(0.6)
        elif anomaly_score > 0.2:
            confidence_factors.append(0.4)
        else:
            confidence_factors.append(0.2)
        
        # 专家规则置信度
        if expert_rule_score > 0.5:
            confidence_factors.append(0.8)
        elif expert_rule_score > 0.2:
            confidence_factors.append(0.6)
        else:
            confidence_factors.append(0.3)
        
        # 异常数量奖励
        if anomaly_count >= 3:
            confidence_factors.append(0.9)
        elif anomaly_count >= 2:
            confidence_factors.append(0.7)
        elif anomaly_count >= 1:
            confidence_factors.append(0.5)
        else:
            confidence_factors.append(0.2)
        
        # 综合置信度
        confidence = sum(confidence_factors) / len(confidence_factors) if confidence_factors else 0.3
        confidence = min(confidence, 0.95)  # 最高95%
        
        return total_score, confidence
    
    def _score_temporal_patterns_optimized(self, service: str, anomalies: List[Anomaly]) -> float:
        """优化版时序模式评分"""
        
        candidate_services = self._get_candidate_service_variants(service)
        
        relevant_anomalies = []
        for anomaly in anomalies:
            for candidate_service in candidate_services:
                if self._is_service_match(anomaly.service, [candidate_service]):
                    relevant_anomalies.append(anomaly)
                    break
        
        if len(relevant_anomalies) <= 0:
            return 0.1  # 给予基础分
        
        # 异常持续性评分 - 更宽松
        duration_score = 0.4 if len(relevant_anomalies) >= 2 else 0.2  # 从3降至2
        
        # 异常严重程度趋势评分 - 优化
        has_critical = any(a.severity == SeverityLevel.CRITICAL for a in relevant_anomalies)
        has_high = any(a.severity == SeverityLevel.HIGH for a in relevant_anomalies)
        
        if has_critical:
            severity_trend_score = 0.4
        elif has_high:
            severity_trend_score = 0.3
        else:
            severity_trend_score = 0.2
        
        return min(duration_score + severity_trend_score, 1.0)
    
    def _score_business_impact_optimized(self, service: str, failure_type: str) -> float:
        """优化版业务影响评分"""
        
        # 增强业务重要性映射
        service_criticality = {
            'payment': 0.9,      # 支付最关键
            'checkout': 0.85,    # 结账次关键
            'ad': 0.8,          # 广告重要
            'cart': 0.75,       # 购物车重要
            'inventory': 0.6,    # 库存中等
            'recommendation': 0.5 # 推荐较低
        }
        
        failure_impact = {
            'Failure': 0.8,
            'LargeGc': 0.6,
            'memory': 0.5,
            'cpu': 0.5,
            'networkLatency': 0.7,
            'Unreachable': 0.9
        }
        
        service_score = service_criticality.get(service, 0.3)  # 默认0.3
        failure_score = failure_impact.get(failure_type, 0.4)  # 默认0.4
        
        return (service_score + failure_score) / 2
    
    def _generate_reasoning_chain_optimized(self, candidate: str, anomaly_score: float,
                                          correlation_score: float, expert_rule_score: float,
                                          supporting_anomalies: List[Anomaly], matched_rules: List[str]) -> List[str]:
        """优化版推理链生成"""
        
        chain = []
        
        # 候选分析
        chain.append(f"分析候选根因: {candidate}")
        
        # 异常证据
        if supporting_anomalies:
            chain.append(f"发现 {len(supporting_anomalies)} 个相关异常 (评分: {anomaly_score:.3f})")
            for anomaly in supporting_anomalies[:2]:  # 显示前2个
                chain.append(f"  - {anomaly.service}: {anomaly.anomaly_type.value} ({anomaly.severity.value})")
        
        # 专家规则匹配
        if matched_rules:
            chain.append(f"匹配 {len(matched_rules)} 条专家规则 (评分: {expert_rule_score:.3f})")
            for rule in matched_rules[:2]:  # 显示前2条
                chain.append(f"  - {rule}")
        
        # 综合评估
        total_evidence = len(supporting_anomalies) + len(matched_rules)
        if total_evidence >= 3:
            chain.append("证据充分，高度可疑")
        elif total_evidence >= 2:
            chain.append("有一定证据支持")
        else:
            chain.append("证据有限，需要更多信息")
        
        return chain
    
    def _get_max_severity(self, severities: List[SeverityLevel]) -> SeverityLevel:
        """获取最大严重程度（兼容Python 3.8）"""
        
        if not severities:
            return SeverityLevel.LOW
        
        severity_order = {
            SeverityLevel.LOW: 0,
            SeverityLevel.MEDIUM: 1,
            SeverityLevel.HIGH: 2,
            SeverityLevel.CRITICAL: 3
        }
        
        max_level = 0
        max_severity = SeverityLevel.LOW
        
        for severity in severities:
            level = severity_order.get(severity, 0)
            if level > max_level:
                max_level = level
                max_severity = severity
        
        return max_severity
    
    def _is_severity_sufficient(self, current_severity: SeverityLevel, 
                              required_severity: SeverityLevel) -> bool:
        """检查当前严重程度是否满足要求"""
        
        severity_order = {
            SeverityLevel.LOW: 0,
            SeverityLevel.MEDIUM: 1,
            SeverityLevel.HIGH: 2,
            SeverityLevel.CRITICAL: 3
        }
        
        current_level = severity_order.get(current_severity, 0)
        required_level = severity_order.get(required_severity, 0)
        
        return current_level >= required_level
    
    def _log_scoring_summary_optimized(self, scored_candidates: List[RootCauseScore], 
                                     analysis_info: Dict[str, Any]):
        """优化版评分摘要日志"""
        
        self.logger.info("🎯 优化版专家规则评估完成")
        self.logger.info(f"   候选评分: {len(scored_candidates)} 个")
        
        stats = analysis_info['matching_stats']
        self.logger.info(f"   规则统计: {stats['rules_matched']}/{stats['rules_evaluated']} 条规则被触发")
        self.logger.info(f"   命中候选: {stats['candidates_with_rules']}/{len(scored_candidates)} 个候选有规则匹配")
        self.logger.info(f"   平均规则得分: {stats['avg_rule_score']:.3f}")
        
        # 显示前3个结果
        for i, candidate in enumerate(scored_candidates[:3], 1):
            self.logger.info(f"   #{i} {candidate.candidate}: 总分={candidate.total_score:.3f}, 置信度={candidate.confidence:.3f}")


async def test_optimized_expert_rules():
    """测试优化版专家规则引擎"""
    
    print("🧪 测试优化版专家规则引擎")
    print("=" * 60)
    
    # 导入必要的测试模块
    from mock_data_exploration import MockDataGenerator, MockDataBundle
    from optimized_anomaly_detection import OptimizedAnomalyDetectionEngine
    
    # 创建测试组件
    optimized_rules_engine = OptimizedExpertRulesEngine(debug=True)
    original_rules_engine = ExpertRulesEngine(debug=True)
    optimized_anomaly_detector = OptimizedAnomalyDetectionEngine(debug=False)
    
    # 加载测试用例
    try:
        with open('dataset/A榜题目.jsonl', 'r', encoding='utf-8') as f:
            test_case = json.loads(f.readline().strip())
    except:
        test_case = {
            'problem_id': 'test_001',
            'time_range': '2025-08-28 15:08:03 ~ 2025-08-28 15:13:03',
            'candidate_root_causes': ['ad.Failure', 'ad.LargeGc', 'payment.Failure', 'cart.Failure']
        }
    
    # 生成带异常的Mock数据
    mock_generator = MockDataGenerator()
    
    # 改进Mock数据生成
    services = ['ad', 'payment', 'cart']
    k8s_metrics = {}
    apm_metrics = {}
    baseline_k8s = {}
    baseline_apm = {}
    
    for service in services:
        # 当前数据（有异常）
        current_metrics = mock_generator.generate_realistic_metrics(
            service, test_case['time_range'], inject_anomalies=True
        )
        
        # 基线数据（正常）
        baseline_metrics = mock_generator.generate_realistic_metrics(
            service, test_case['time_range'], inject_anomalies=False
        )
        
        # 分类指标
        k8s_metrics[f"{service}_cpu"] = [d['value'] for d in current_metrics.get('cpu_usage', [])]
        k8s_metrics[f"{service}_memory"] = [d['value'] for d in current_metrics.get('memory_usage', [])]
        apm_metrics[f"{service}_error_rate"] = [d['value'] for d in current_metrics.get('error_rate', [])]
        
        baseline_k8s[f"{service}_cpu"] = [d['value'] for d in baseline_metrics.get('cpu_usage', [])]
        baseline_k8s[f"{service}_memory"] = [d['value'] for d in baseline_metrics.get('memory_usage', [])]
        baseline_apm[f"{service}_error_rate"] = [d['value'] for d in baseline_metrics.get('error_rate', [])]
    
    # 创建MockDataBundle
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
    print(f"🎯 候选根因: {test_case['candidate_root_causes']}")
    
    # 首先获取异常检测结果
    print(f"\n📊 异常检测结果:")
    anomalies, _ = optimized_anomaly_detector.detect_all_anomalies_optimized(mock_bundle)
    print(f"   检测到异常: {len(anomalies)}个")
    for anomaly in anomalies[:5]:  # 显示前5个异常
        print(f"     - {anomaly.service}: {anomaly.anomaly_type.value} ({anomaly.severity.value}, 置信度: {anomaly.confidence:.3f})")
    
    # 测试原始专家规则引擎
    print(f"\n🧠 原始专家规则引擎结果:")
    original_scores = original_rules_engine.evaluate_candidates(
        test_case['candidate_root_causes'], anomalies, [], mock_bundle
    )
    
    print(f"   候选评分数: {len(original_scores)}")
    if original_scores:
        best_original = original_scores[0]
        print(f"   最高置信度: {best_original.confidence:.3f}")
        print(f"   最高总分: {best_original.total_score:.3f}")
        print(f"   最佳候选: {best_original.candidate}")
    else:
        print("   无有效评分")
    
    # 测试优化版专家规则引擎
    print(f"\n🧠 优化版专家规则引擎结果:")
    optimized_scores, analysis_info = optimized_rules_engine.evaluate_candidates_optimized(
        test_case['candidate_root_causes'], anomalies, [], mock_bundle
    )
    
    print(f"   候选评分数: {len(optimized_scores)}")
    if optimized_scores:
        best_optimized = optimized_scores[0]
        print(f"   最高置信度: {best_optimized.confidence:.3f}")
        print(f"   最高总分: {best_optimized.total_score:.3f}")
        print(f"   最佳候选: {best_optimized.candidate}")
        print(f"   匹配规则数: {len(best_optimized.matched_rules)}")
        print(f"   支持异常数: {len(best_optimized.supporting_anomalies)}")
    
    # 详细分析
    stats = analysis_info['matching_stats']
    print(f"\n📊 匹配统计:")
    print(f"   规则触发: {stats['rules_matched']}/{stats['rules_evaluated']}")
    print(f"   候选命中: {stats['candidates_with_rules']}/{len(test_case['candidate_root_causes'])}")
    print(f"   平均规则分: {stats['avg_rule_score']:.3f}")
    
    # 改进效果对比
    original_best_confidence = original_scores[0].confidence if original_scores else 0.0
    optimized_best_confidence = optimized_scores[0].confidence if optimized_scores else 0.0
    improvement_factor = optimized_best_confidence / max(original_best_confidence, 0.001)
    
    print(f"\n📈 改进效果:")
    print(f"   置信度提升: {improvement_factor:.1f}倍")
    print(f"   原始最高置信度: {original_best_confidence:.3f}")
    print(f"   优化最高置信度: {optimized_best_confidence:.3f}")
    
    # 显示前3个候选的详细评分
    print(f"\n🎯 优化版前3个候选详情:")
    for i, score in enumerate(optimized_scores[:3], 1):
        print(f"   #{i} {score.candidate}")
        print(f"      总分: {score.total_score:.3f} | 置信度: {score.confidence:.3f}")
        print(f"      异常匹配: {score.anomaly_score:.3f} | 专家规则: {score.expert_rule_score:.3f}")
        print(f"      匹配规则: {score.matched_rules}")
        print(f"      推理链: {score.reasoning_chain[:2]}")  # 显示前2个推理步骤
    
    success_threshold = 0.5
    if optimized_best_confidence > success_threshold:
        print("✅ 专家规则优化成功！")
    elif optimized_best_confidence > original_best_confidence:
        print("⚡ 专家规则有所改进，但仍可进一步优化")
    else:
        print("⚠️  专家规则优化效果有限，需要深度调整")
    
    # 保存分析报告
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report = {
        'test_case': test_case['problem_id'],
        'anomalies_detected': len(anomalies),
        'original_results': {
            'candidates_scored': len(original_scores),
            'best_confidence': original_best_confidence,
            'best_candidate': original_scores[0].candidate if original_scores else None
        },
        'optimized_results': {
            'candidates_scored': len(optimized_scores),
            'best_confidence': optimized_best_confidence,
            'best_candidate': optimized_scores[0].candidate if optimized_scores else None,
            'analysis_info': analysis_info
        },
        'improvement_factor': improvement_factor
    }
    
    report_file = f"expert_rules_optimization_report_{timestamp}.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"\n💾 详细报告已保存到: {report_file}")


if __name__ == "__main__":
    asyncio.run(test_optimized_expert_rules())
