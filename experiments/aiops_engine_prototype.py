#!/usr/bin/env python
"""
AIOps数据驱动RCA引擎原型
基于MCP数据源的并行分析引擎，替代LLM重度依赖的方案
"""

import asyncio
import numpy as np
import pandas as pd
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
import logging
from scipy import stats
from scipy.signal import find_peaks
import json

logger = logging.getLogger(__name__)

# ============================================================================
# 数据模型定义
# ============================================================================

class AnomalyType(Enum):
    CPU_SPIKE = "cpu_spike"
    MEMORY_LEAK = "memory_leak"
    NETWORK_TIMEOUT = "network_timeout"
    GC_PRESSURE = "gc_pressure"
    DISK_IO = "disk_io"
    CONNECTION_POOL = "connection_pool"

@dataclass
class Anomaly:
    service: str
    metric: str
    anomaly_type: AnomalyType
    severity: float  # 0-1
    timestamp: datetime
    baseline_value: float
    current_value: float
    deviation_percentage: float
    evidence: str

@dataclass
class ServiceCorrelation:
    service_a: str
    service_b: str
    correlation_coefficient: float
    lag_seconds: int
    causal_direction: str  # "A->B", "B->A", "bidirectional", "none"

@dataclass
class RootCauseScore:
    candidate: str
    total_score: float
    anomaly_score: float
    correlation_score: float
    expert_rule_score: float
    temporal_score: float
    evidence: List[str]
    confidence: float

@dataclass
class DataBundle:
    metrics: Dict[str, pd.DataFrame]
    logs: Dict[str, List[str]]
    traces: Dict[str, Any]
    topology: Dict[str, List[str]]
    baseline_metrics: Dict[str, pd.DataFrame]
    time_range: str

# ============================================================================
# 并行数据采集器
# ============================================================================

class FastMCPDataCollector:
    """基于真实MCP的高速并行数据采集器"""
    
    def __init__(self):
        # TODO: 替换为真实的MCP客户端
        # from mcp_server_aliyun_observability import AliyunObservabilityClient
        # self.mcp_client = AliyunObservabilityClient()
        self.mcp_client = None  # Placeholder
    
    async def collect_failure_context(self, 
                                    time_range: str, 
                                    candidates: List[str],
                                    failure_time: datetime) -> DataBundle:
        """并行采集所有相关数据，5-15秒内完成"""
        
        start_time = datetime.now()
        logger.info(f"🚀 Starting parallel data collection for {len(candidates)} candidates")
        
        # 解析时间范围
        start_ts, end_ts = self._parse_time_range(time_range)
        baseline_start = start_ts - timedelta(hours=2)  # 基线期：故障前2小时
        baseline_end = start_ts - timedelta(minutes=10)  # 基线结束：故障前10分钟
        
        # 并行执行所有数据采集任务
        tasks = [
            self._collect_metrics_data(candidates, start_ts, end_ts),
            self._collect_baseline_metrics(candidates, baseline_start, baseline_end),
            self._collect_logs_data(candidates, start_ts, end_ts),
            self._collect_traces_data(candidates, start_ts, end_ts),
            self._collect_topology_data(candidates),
        ]
        
        try:
            metrics, baseline_metrics, logs, traces, topology = await asyncio.gather(*tasks)
            
            duration = (datetime.now() - start_time).total_seconds()
            logger.info(f"✅ Data collection completed in {duration:.2f}s")
            
            return DataBundle(
                metrics=metrics,
                baseline_metrics=baseline_metrics,
                logs=logs,
                traces=traces,
                topology=topology,
                time_range=time_range
            )
            
        except Exception as e:
            logger.error(f"❌ Data collection failed: {e}")
            raise
    
    async def _collect_metrics_data(self, candidates: List[str], start: datetime, end: datetime) -> Dict[str, pd.DataFrame]:
        """采集指标数据"""
        metrics_data = {}
        
        # 为每个候选服务采集关键指标
        for candidate in candidates:
            service = candidate.split('.')[0]  # 从 "ad.Failure" 提取 "ad"
            
            # 模拟数据 - TODO: 替换为真实MCP调用
            timestamps = pd.date_range(start, end, freq='1min')
            data = {
                'timestamp': timestamps,
                'cpu_usage': np.random.normal(0.3, 0.1, len(timestamps)),
                'memory_usage': np.random.normal(0.6, 0.15, len(timestamps)),
                'network_latency': np.random.exponential(0.05, len(timestamps)),
                'error_rate': np.random.poisson(2, len(timestamps)),
                'gc_time': np.random.gamma(2, 0.01, len(timestamps)),
            }
            metrics_data[service] = pd.DataFrame(data)
        
        return metrics_data
    
    async def _collect_baseline_metrics(self, candidates: List[str], start: datetime, end: datetime) -> Dict[str, pd.DataFrame]:
        """采集基线指标数据"""
        # 类似于 _collect_metrics_data，但用于基线期
        return await self._collect_metrics_data(candidates, start, end)
    
    async def _collect_logs_data(self, candidates: List[str], start: datetime, end: datetime) -> Dict[str, List[str]]:
        """采集日志数据"""
        logs_data = {}
        for candidate in candidates:
            service = candidate.split('.')[0]
            # 模拟日志 - TODO: 替换为真实MCP调用
            logs_data[service] = [
                f"[ERROR] {service}: OutOfMemoryError at 15:10:30",
                f"[WARN] {service}: GC taking too long: 2800ms",
                f"[ERROR] {service}: Connection timeout to downstream service",
            ]
        return logs_data
    
    async def _collect_traces_data(self, candidates: List[str], start: datetime, end: datetime) -> Dict[str, Any]:
        """采集链路追踪数据"""
        return {}  # TODO: 实现
    
    async def _collect_topology_data(self, candidates: List[str]) -> Dict[str, List[str]]:
        """采集服务拓扑数据"""
        # 模拟服务依赖关系
        topology = {
            "ad": ["cart", "recommendation"],
            "cart": ["inventory", "payment"],
            "payment": ["risk-control"],
            "checkout": ["cart", "inventory"],
            "inventory": ["database"],
            "recommendation": ["user-profile", "ml-engine"]
        }
        return topology
    
    def _parse_time_range(self, time_range: str) -> Tuple[datetime, datetime]:
        """解析时间范围"""
        # 例: "2025-08-28 15:08:03 ~ 2025-08-28 15:13:03"
        start_str, end_str = time_range.split(' ~ ')
        start = datetime.strptime(start_str, '%Y-%m-%d %H:%M:%S')
        end = datetime.strptime(end_str, '%Y-%m-%d %H:%M:%S')
        return start, end

# ============================================================================
# 异常检测引擎
# ============================================================================

class AnomalyDetectionEngine:
    """多维度异常检测引擎"""
    
    def __init__(self):
        # 异常检测阈值配置
        self.thresholds = {
            'cpu_usage': {'zscore': 3, 'percentage_change': 200},
            'memory_usage': {'zscore': 2.5, 'percentage_change': 100},
            'network_latency': {'zscore': 2, 'percentage_change': 300},
            'error_rate': {'zscore': 2, 'percentage_change': 500},
            'gc_time': {'zscore': 2.5, 'percentage_change': 200},
        }
    
    def detect_anomalies(self, data_bundle: DataBundle) -> List[Anomaly]:
        """检测所有异常"""
        anomalies = []
        
        for service, metrics_df in data_bundle.metrics.items():
            if service not in data_bundle.baseline_metrics:
                continue
                
            baseline_df = data_bundle.baseline_metrics[service]
            service_anomalies = self._detect_service_anomalies(service, metrics_df, baseline_df)
            anomalies.extend(service_anomalies)
        
        # 按严重程度排序
        anomalies.sort(key=lambda x: x.severity, reverse=True)
        return anomalies
    
    def _detect_service_anomalies(self, service: str, 
                                current_df: pd.DataFrame, 
                                baseline_df: pd.DataFrame) -> List[Anomaly]:
        """检测单个服务的异常"""
        anomalies = []
        
        for metric in ['cpu_usage', 'memory_usage', 'network_latency', 'error_rate', 'gc_time']:
            if metric not in current_df.columns:
                continue
            
            current_values = current_df[metric].values
            baseline_values = baseline_df[metric].values
            
            # 1. 统计异常检测 (Z-Score)
            baseline_mean = np.mean(baseline_values)
            baseline_std = np.std(baseline_values)
            
            for i, current_value in enumerate(current_values):
                if baseline_std > 0:
                    z_score = abs((current_value - baseline_mean) / baseline_std)
                    threshold = self.thresholds[metric]['zscore']
                    
                    if z_score > threshold:
                        # 计算偏差百分比
                        percentage_change = ((current_value - baseline_mean) / baseline_mean) * 100
                        
                        if abs(percentage_change) > self.thresholds[metric]['percentage_change']:
                            anomaly_type = self._classify_anomaly_type(metric, current_value, baseline_mean)
                            severity = min(z_score / 5, 1.0)  # 归一化到0-1
                            
                            anomaly = Anomaly(
                                service=service,
                                metric=metric,
                                anomaly_type=anomaly_type,
                                severity=severity,
                                timestamp=current_df.iloc[i]['timestamp'],
                                baseline_value=baseline_mean,
                                current_value=current_value,
                                deviation_percentage=percentage_change,
                                evidence=f"{metric} {percentage_change:+.1f}% vs baseline (z-score: {z_score:.2f})"
                            )
                            anomalies.append(anomaly)
        
        return anomalies
    
    def _classify_anomaly_type(self, metric: str, current_value: float, baseline_value: float) -> AnomalyType:
        """根据指标类型和变化模式分类异常类型"""
        if metric == 'cpu_usage' and current_value > baseline_value:
            return AnomalyType.CPU_SPIKE
        elif metric == 'memory_usage' and current_value > baseline_value:
            return AnomalyType.MEMORY_LEAK
        elif metric == 'network_latency' and current_value > baseline_value:
            return AnomalyType.NETWORK_TIMEOUT
        elif metric == 'gc_time' and current_value > baseline_value:
            return AnomalyType.GC_PRESSURE
        else:
            return AnomalyType.CPU_SPIKE  # 默认类型

# ============================================================================
# 关联分析引擎
# ============================================================================

class CorrelationAnalysisEngine:
    """服务关联性分析引擎"""
    
    def analyze_correlations(self, data_bundle: DataBundle) -> List[ServiceCorrelation]:
        """分析服务间的关联性"""
        correlations = []
        services = list(data_bundle.metrics.keys())
        
        # 两两分析服务相关性
        for i, service_a in enumerate(services):
            for service_b in services[i+1:]:
                correlation = self._analyze_service_pair(
                    service_a, service_b, 
                    data_bundle.metrics[service_a], 
                    data_bundle.metrics[service_b]
                )
                if correlation:
                    correlations.append(correlation)
        
        return correlations
    
    def _analyze_service_pair(self, service_a: str, service_b: str, 
                             df_a: pd.DataFrame, df_b: pd.DataFrame) -> Optional[ServiceCorrelation]:
        """分析两个服务的相关性"""
        
        # 选择关键指标进行相关性分析
        key_metrics = ['cpu_usage', 'memory_usage', 'error_rate']
        max_correlation = 0
        best_lag = 0
        causal_direction = "none"
        
        for metric in key_metrics:
            if metric in df_a.columns and metric in df_b.columns:
                values_a = df_a[metric].values
                values_b = df_b[metric].values
                
                # 计算不同时间滞后下的相关性
                for lag in range(-5, 6):  # -5到+5分钟的滞后
                    if lag < 0:
                        # service_a 滞后于 service_b
                        a_vals = values_a[-lag:]
                        b_vals = values_b[:lag]
                    elif lag > 0:
                        # service_a 领先于 service_b
                        a_vals = values_a[:-lag]
                        b_vals = values_b[lag:]
                    else:
                        # 同步
                        a_vals = values_a
                        b_vals = values_b
                    
                    if len(a_vals) > 5 and len(b_vals) > 5:  # 至少5个数据点
                        correlation, p_value = stats.pearsonr(a_vals, b_vals)
                        
                        if abs(correlation) > abs(max_correlation) and p_value < 0.05:
                            max_correlation = correlation
                            best_lag = lag
                            
                            # 判断因果方向
                            if lag < 0 and correlation > 0.7:
                                causal_direction = f"{service_b}->{service_a}"
                            elif lag > 0 and correlation > 0.7:
                                causal_direction = f"{service_a}->{service_b}"
                            elif abs(correlation) > 0.8:
                                causal_direction = "bidirectional"
        
        # 只返回强相关关系
        if abs(max_correlation) > 0.6:
            return ServiceCorrelation(
                service_a=service_a,
                service_b=service_b,
                correlation_coefficient=max_correlation,
                lag_seconds=best_lag * 60,  # 转换为秒
                causal_direction=causal_direction
            )
        return None

# ============================================================================
# 专家规则引擎
# ============================================================================

class ExpertRulesEngine:
    """专家规则引擎，编码运维专家经验"""
    
    def __init__(self):
        self.rules = self._load_expert_rules()
    
    def _load_expert_rules(self) -> Dict[str, Any]:
        """加载专家规则库"""
        return {
            # CPU相关规则
            "cpu_spike_rules": {
                "ad.cpu": {
                    "triggers": ["cpu_usage > 80%", "gc_time > 1000ms"],
                    "implications": ["ad.LargeGc", "ad.memory"],
                    "score_weight": 0.8
                }
            },
            
            # 内存相关规则  
            "memory_rules": {
                "*.memory": {
                    "triggers": ["memory_usage > 90%", "gc_frequency > 2x baseline"],
                    "implications": ["*.LargeGc", "*.Failure"],
                    "score_weight": 0.9
                }
            },
            
            # 网络相关规则
            "network_rules": {
                "*.networkLatency": {
                    "triggers": ["network_latency > 2s", "connection_errors > 10/min"],
                    "implications": ["*.Failure", "*.Unreachable"],
                    "score_weight": 0.7
                }
            },
            
            # 级联故障规则
            "cascading_failure_rules": {
                "dependency_impact": {
                    "triggers": ["upstream_service_error_rate > 50%"],
                    "implications": ["downstream_service.Failure"],
                    "score_weight": 0.6
                }
            }
        }
    
    def apply_rules(self, candidate: str, anomalies: List[Anomaly], 
                   correlations: List[ServiceCorrelation], 
                   topology: Dict[str, List[str]]) -> float:
        """应用专家规则评分候选根因"""
        
        total_score = 0.0
        service = candidate.split('.')[0]
        failure_type = candidate.split('.')[1] if '.' in candidate else 'Failure'
        
        # 1. 直接异常匹配规则
        service_anomalies = [a for a in anomalies if a.service == service]
        total_score += self._score_direct_anomalies(candidate, service_anomalies)
        
        # 2. 关联性规则
        total_score += self._score_correlations(candidate, correlations, anomalies)
        
        # 3. 拓扑影响规则
        total_score += self._score_topology_impact(candidate, topology, anomalies)
        
        # 4. 特定故障模式规则
        total_score += self._score_failure_patterns(candidate, service_anomalies)
        
        return min(total_score, 1.0)  # 归一化到0-1
    
    def _score_direct_anomalies(self, candidate: str, anomalies: List[Anomaly]) -> float:
        """基于直接异常的评分"""
        score = 0.0
        service = candidate.split('.')[0]
        failure_type = candidate.split('.')[1] if '.' in candidate else 'Failure'
        
        # 高权重异常类型匹配
        for anomaly in anomalies:
            if failure_type == "LargeGc" and anomaly.anomaly_type in [AnomalyType.GC_PRESSURE, AnomalyType.MEMORY_LEAK]:
                score += 0.4 * anomaly.severity
            elif failure_type == "cpu" and anomaly.anomaly_type == AnomalyType.CPU_SPIKE:
                score += 0.3 * anomaly.severity
            elif failure_type == "memory" and anomaly.anomaly_type == AnomalyType.MEMORY_LEAK:
                score += 0.3 * anomaly.severity
            elif failure_type == "networkLatency" and anomaly.anomaly_type == AnomalyType.NETWORK_TIMEOUT:
                score += 0.3 * anomaly.severity
            elif failure_type == "Failure" and anomaly.severity > 0.7:
                score += 0.2 * anomaly.severity
        
        return score
    
    def _score_correlations(self, candidate: str, correlations: List[ServiceCorrelation], 
                           anomalies: List[Anomaly]) -> float:
        """基于服务关联性的评分"""
        score = 0.0
        service = candidate.split('.')[0]
        
        for correlation in correlations:
            if service in [correlation.service_a, correlation.service_b]:
                # 如果关联服务有异常，增加候选者分数
                other_service = correlation.service_b if service == correlation.service_a else correlation.service_a
                other_anomalies = [a for a in anomalies if a.service == other_service]
                
                if other_anomalies and abs(correlation.correlation_coefficient) > 0.7:
                    score += 0.2 * abs(correlation.correlation_coefficient)
        
        return score
    
    def _score_topology_impact(self, candidate: str, topology: Dict[str, List[str]], 
                              anomalies: List[Anomaly]) -> float:
        """基于拓扑影响的评分"""
        score = 0.0
        service = candidate.split('.')[0]
        
        if service in topology:
            # 检查下游服务是否有异常
            downstream_services = topology[service]
            downstream_anomalies = [a for a in anomalies if a.service in downstream_services]
            
            # 如果下游服务有异常，上游服务更可能是根因
            if downstream_anomalies:
                score += 0.1 * len(downstream_anomalies) / len(downstream_services)
        
        return score
    
    def _score_failure_patterns(self, candidate: str, anomalies: List[Anomaly]) -> float:
        """基于已知故障模式的评分"""
        score = 0.0
        failure_type = candidate.split('.')[1] if '.' in candidate else 'Failure'
        
        # ad.LargeGc 特有模式：内存高 + GC时间长 + CPU高
        if failure_type == "LargeGc":
            has_memory_anomaly = any(a.anomaly_type == AnomalyType.MEMORY_LEAK for a in anomalies)
            has_gc_anomaly = any(a.anomaly_type == AnomalyType.GC_PRESSURE for a in anomalies)
            has_cpu_anomaly = any(a.anomaly_type == AnomalyType.CPU_SPIKE for a in anomalies)
            
            pattern_match_count = sum([has_memory_anomaly, has_gc_anomaly, has_cpu_anomaly])
            score += 0.2 * pattern_match_count / 3
        
        return score

# ============================================================================
# 根因分析引擎
# ============================================================================

class RootCauseAnalysisEngine:
    """综合根因分析引擎"""
    
    def __init__(self):
        self.data_collector = FastMCPDataCollector()
        self.anomaly_detector = AnomalyDetectionEngine()
        self.correlation_analyzer = CorrelationAnalysisEngine()
        self.expert_rules = ExpertRulesEngine()
    
    async def analyze_root_cause(self, time_range: str, candidates: List[str]) -> List[RootCauseScore]:
        """执行完整的根因分析"""
        
        start_time = datetime.now()
        logger.info(f"🔍 Starting RCA analysis for {len(candidates)} candidates")
        
        try:
            # 1. 并行数据采集 (5-15秒)
            failure_time = self._extract_failure_time(time_range)
            data_bundle = await self.data_collector.collect_failure_context(time_range, candidates, failure_time)
            
            # 2. 异常检测 (1-2秒)
            anomalies = self.anomaly_detector.detect_anomalies(data_bundle)
            logger.info(f"🚨 Detected {len(anomalies)} anomalies")
            
            # 3. 关联分析 (1-2秒)
            correlations = self.correlation_analyzer.analyze_correlations(data_bundle)
            logger.info(f"🔗 Found {len(correlations)} significant correlations")
            
            # 4. 综合评分 (1秒)
            scored_candidates = self._score_all_candidates(candidates, anomalies, correlations, data_bundle.topology)
            
            duration = (datetime.now() - start_time).total_seconds()
            logger.info(f"✅ RCA analysis completed in {duration:.2f}s")
            
            return sorted(scored_candidates, key=lambda x: x.total_score, reverse=True)
            
        except Exception as e:
            logger.error(f"❌ RCA analysis failed: {e}")
            raise
    
    def _score_all_candidates(self, candidates: List[str], anomalies: List[Anomaly], 
                             correlations: List[ServiceCorrelation], topology: Dict[str, List[str]]) -> List[RootCauseScore]:
        """为所有候选根因评分"""
        
        scored_candidates = []
        
        for candidate in candidates:
            # 各维度评分
            anomaly_score = self._calculate_anomaly_score(candidate, anomalies)
            correlation_score = self._calculate_correlation_score(candidate, correlations, anomalies)
            expert_rule_score = self.expert_rules.apply_rules(candidate, anomalies, correlations, topology)
            temporal_score = self._calculate_temporal_score(candidate, anomalies)
            
            # 综合评分 (加权平均)
            total_score = (
                anomaly_score * 0.35 +       # 异常检测权重35%
                correlation_score * 0.25 +   # 关联分析权重25%  
                expert_rule_score * 0.30 +   # 专家规则权重30%
                temporal_score * 0.10        # 时序分析权重10%
            )
            
            # 生成证据
            evidence = self._generate_evidence(candidate, anomalies, correlations)
            
            # 计算置信度
            confidence = self._calculate_confidence(total_score, len(evidence), anomalies)
            
            scored_candidate = RootCauseScore(
                candidate=candidate,
                total_score=total_score,
                anomaly_score=anomaly_score,
                correlation_score=correlation_score,
                expert_rule_score=expert_rule_score,
                temporal_score=temporal_score,
                evidence=evidence,
                confidence=confidence
            )
            
            scored_candidates.append(scored_candidate)
        
        return scored_candidates
    
    def _calculate_anomaly_score(self, candidate: str, anomalies: List[Anomaly]) -> float:
        """计算异常评分"""
        service = candidate.split('.')[0]
        service_anomalies = [a for a in anomalies if a.service == service]
        
        if not service_anomalies:
            return 0.0
        
        # 按严重程度加权平均
        total_weight = sum(a.severity for a in service_anomalies)
        return min(total_weight / len(service_anomalies), 1.0)
    
    def _calculate_correlation_score(self, candidate: str, correlations: List[ServiceCorrelation], 
                                   anomalies: List[Anomaly]) -> float:
        """计算关联评分"""
        service = candidate.split('.')[0]
        service_correlations = [c for c in correlations if service in [c.service_a, c.service_b]]
        
        if not service_correlations:
            return 0.0
        
        score = 0.0
        for correlation in service_correlations:
            # 强相关关系增加分数
            score += abs(correlation.correlation_coefficient) * 0.2
        
        return min(score, 1.0)
    
    def _calculate_temporal_score(self, candidate: str, anomalies: List[Anomaly]) -> float:
        """计算时序评分"""
        service = candidate.split('.')[0]
        service_anomalies = [a for a in anomalies if a.service == service]
        
        if not service_anomalies:
            return 0.0
        
        # 异常发生越早，越可能是根因
        earliest_anomaly = min(service_anomalies, key=lambda a: a.timestamp)
        latest_anomaly = max(service_anomalies, key=lambda a: a.timestamp)
        
        # 如果异常持续时间长，且发生较早，分数更高
        duration_minutes = (latest_anomaly.timestamp - earliest_anomaly.timestamp).total_seconds() / 60
        return min(duration_minutes / 10, 1.0)  # 10分钟的持续异常得满分
    
    def _generate_evidence(self, candidate: str, anomalies: List[Anomaly], 
                          correlations: List[ServiceCorrelation]) -> List[str]:
        """生成证据列表"""
        evidence = []
        service = candidate.split('.')[0]
        
        # 异常证据
        service_anomalies = [a for a in anomalies if a.service == service]
        for anomaly in service_anomalies[:3]:  # 最多3个最严重的异常
            evidence.append(anomaly.evidence)
        
        # 关联证据  
        service_correlations = [c for c in correlations if service in [c.service_a, c.service_b]]
        for correlation in service_correlations[:2]:  # 最多2个强关联
            evidence.append(f"Strong correlation ({correlation.correlation_coefficient:.2f}) with {correlation.service_a if service == correlation.service_b else correlation.service_b}")
        
        return evidence
    
    def _calculate_confidence(self, total_score: float, evidence_count: int, all_anomalies: List[Anomaly]) -> float:
        """计算置信度"""
        # 基于总分、证据数量和整体异常情况计算置信度
        score_confidence = total_score
        evidence_confidence = min(evidence_count / 5, 1.0)  # 5个证据达到满分
        data_quality_confidence = min(len(all_anomalies) / 10, 1.0)  # 10个异常说明数据质量好
        
        return (score_confidence + evidence_confidence + data_quality_confidence) / 3
    
    def _extract_failure_time(self, time_range: str) -> datetime:
        """提取故障时间"""
        start_str = time_range.split(' ~ ')[0]
        return datetime.strptime(start_str, '%Y-%m-%d %H:%M:%S')

# ============================================================================
# 使用示例
# ============================================================================

async def demo_usage():
    """演示用法"""
    
    # 初始化RCA引擎
    rca_engine = RootCauseAnalysisEngine()
    
    # 分析案例
    time_range = "2025-08-28 15:08:03 ~ 2025-08-28 15:13:03"
    candidates = [
        "ad.Failure", "ad.LargeGc", "ad.memory", "ad.cpu", 
        "cart.Failure", "payment.Failure", "inventory.Failure"
    ]
    
    # 执行分析
    results = await rca_engine.analyze_root_cause(time_range, candidates)
    
    # 输出结果
    print(f"\n🎯 Root Cause Analysis Results:")
    print("="*60)
    
    for i, result in enumerate(results[:5], 1):
        print(f"{i}. {result.candidate}")
        print(f"   Score: {result.total_score:.3f} (Confidence: {result.confidence:.3f})")
        print(f"   Breakdown: Anomaly({result.anomaly_score:.3f}) + Correlation({result.correlation_score:.3f}) + Expert({result.expert_rule_score:.3f}) + Temporal({result.temporal_score:.3f})")
        print(f"   Evidence:")
        for evidence in result.evidence[:2]:
            print(f"   - {evidence}")
        print()

if __name__ == "__main__":
    # 配置日志
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    
    # 运行演示
    asyncio.run(demo_usage())
