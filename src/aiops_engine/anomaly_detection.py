#!/usr/bin/env python
"""
A2: 异常检测和关联分析引擎
基于统计学方法和领域知识的智能异常检测
"""

import numpy as np
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum
import statistics


class AnomalyType(Enum):
    """异常类型枚举"""
    CPU_SPIKE = "cpu_spike"
    MEMORY_LEAK = "memory_leak" 
    NETWORK_TIMEOUT = "network_timeout"
    GC_PRESSURE = "gc_pressure"
    DISK_IO = "disk_io"
    ERROR_BURST = "error_burst"
    LATENCY_SPIKE = "latency_spike"
    UNKNOWN = "unknown"


class SeverityLevel(Enum):
    """严重程度枚举"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Anomaly:
    """异常检测结果"""
    service: str
    metric_name: str
    anomaly_type: AnomalyType
    severity: SeverityLevel
    confidence: float  # 0.0-1.0
    
    # 数值信息
    current_value: float
    baseline_mean: float
    baseline_std: float
    z_score: float
    percentage_change: float
    
    # 时间信息
    timestamp: datetime
    duration_minutes: int
    
    # 证据信息
    evidence: str
    raw_data: Dict[str, Any]


@dataclass  
class ServiceCorrelation:
    """服务关联性分析结果"""
    service_a: str
    service_b: str
    correlation_coefficient: float
    lag_seconds: int
    causal_direction: str  # "A->B", "B->A", "bidirectional", "none"
    confidence: float
    supporting_evidence: List[str]


class AnomalyDetectionEngine:
    """A2层：异常检测引擎
    
    基于统计学方法检测各类监控数据中的异常
    """
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.logger = logging.getLogger(__name__)
        
        # 异常检测阈值配置
        self.thresholds = {
            # CPU相关阈值
            'cpu_usage': {
                'z_score': 2.5,
                'percentage_change': 150,  # 150%变化视为异常
                'absolute_high': 0.85      # 绝对值85%以上
            },
            
            # 内存相关阈值
            'memory_usage': {
                'z_score': 2.0,
                'percentage_change': 100,  # 100%变化视为异常
                'absolute_high': 0.90      # 绝对值90%以上
            },
            
            # 网络延迟阈值
            'latency': {
                'z_score': 2.5,
                'percentage_change': 200,  # 200%变化视为异常
                'absolute_high': 2.0       # 绝对值2秒以上
            },
            
            # 错误率阈值
            'error_rate': {
                'z_score': 2.0,
                'percentage_change': 300,  # 300%变化视为异常
                'absolute_high': 0.05      # 绝对值5%以上
            },
            
            # GC时间阈值
            'gc_time': {
                'z_score': 2.5,
                'percentage_change': 200,  # 200%变化视为异常
                'absolute_high': 1.0       # 绝对值1秒以上
            }
        }
        
        # 服务映射（从业务名映射到技术指标）
        self.service_mappings = {
            'ad': ['ad', 'advertisement'],
            'cart': ['cart', 'shopping-cart'], 
            'payment': ['payment', 'pay'],
            'checkout': ['checkout'],
            'inventory': ['inventory', 'stock'],
            'recommendation': ['recommendation', 'recommend'],
            'frontend': ['frontend', 'frontend-web', 'frontend-proxy']
        }
    
    def detect_all_anomalies(self, data_bundle) -> List[Anomaly]:
        """检测所有类型的异常
        
        Args:
            data_bundle: 来自ParallelDataCoordinator的数据包
            
        Returns:
            List[Anomaly]: 检测到的异常列表，按严重程度排序
        """
        
        self.logger.info("🔍 开始全面异常检测")
        
        anomalies = []
        
        # 1. K8s指标异常检测
        k8s_anomalies = self._detect_k8s_metrics_anomalies(
            data_bundle.k8s_metrics, 
            data_bundle.baseline_k8s_metrics,
            data_bundle.start_time
        )
        anomalies.extend(k8s_anomalies)
        
        # 2. APM指标异常检测  
        apm_anomalies = self._detect_apm_metrics_anomalies(
            data_bundle.apm_metrics,
            data_bundle.baseline_apm_metrics, 
            data_bundle.start_time
        )
        anomalies.extend(apm_anomalies)
        
        # 3. 日志异常检测
        log_anomalies = self._detect_log_anomalies(
            data_bundle.logs,
            data_bundle.baseline_logs,
            data_bundle.start_time
        )
        anomalies.extend(log_anomalies)
        
        # 4. 链路异常检测
        trace_anomalies = self._detect_trace_anomalies(
            data_bundle.traces,
            data_bundle.start_time
        )
        anomalies.extend(trace_anomalies)
        
        # 按严重程度和置信度排序
        anomalies = self._rank_anomalies(anomalies)
        
        self.logger.info(f"✅ 异常检测完成: 发现 {len(anomalies)} 个异常")
        self._log_anomaly_summary(anomalies)
        
        return anomalies
    
    def _detect_k8s_metrics_anomalies(self, current_metrics, 
                                     baseline_metrics,
                                     timestamp: datetime) -> List[Anomaly]:
        """检测K8s指标异常 - 支持新旧两种数据格式"""
        
        anomalies = []
        
        # 检测数据格式：新格式 vs 旧格式
        if self._is_new_k8s_format(current_metrics):
            # 🔧 新格式：{pod_name: {metric_name: {timestamps, values, service}}}
            anomalies.extend(self._detect_k8s_anomalies_new_format(
                current_metrics, baseline_metrics, timestamp
            ))
        else:
            # 旧格式：{metric_name: [values]}  
            anomalies.extend(self._detect_k8s_anomalies_old_format(
                current_metrics, baseline_metrics, timestamp
            ))
        
        return anomalies
    
    def _is_new_k8s_format(self, metrics_data) -> bool:
        """检测是否为新的K8s数据格式"""
        if not metrics_data:
            return False
        
        # 检查第一个值的结构
        first_value = next(iter(metrics_data.values()))
        if isinstance(first_value, dict):
            # 新格式的第二层应该是metric_name -> {timestamps, values, service}
            first_metric = next(iter(first_value.values()), {})
            return isinstance(first_metric, dict) and 'values' in first_metric and 'timestamps' in first_metric
        
        return False
    
    def _detect_k8s_anomalies_new_format(self, current_metrics, baseline_metrics, timestamp: datetime) -> List[Anomaly]:
        """检测K8s异常 - 新格式：按Pod分别分析"""
        
        anomalies = []
        
        for pod_name, pod_current_metrics in current_metrics.items():
            pod_baseline_metrics = baseline_metrics.get(pod_name, {})
            
            for metric_name, metric_data in pod_current_metrics.items():
                if not isinstance(metric_data, dict) or 'values' not in metric_data:
                    continue
                    
                current_values = metric_data['values']
                service = metric_data.get('service', 'unknown')
                
                if not current_values:
                    continue
                
                # 获取基线数据
                baseline_metric_data = pod_baseline_metrics.get(metric_name, {})
                baseline_values = baseline_metric_data.get('values', []) if isinstance(baseline_metric_data, dict) else []
                
                if len(baseline_values) < 3:  # 基线数据不足
                    continue
                
                # 执行异常检测
                anomaly = self._analyze_single_metric_anomaly(
                    pod_name, metric_name, service, current_values, baseline_values, timestamp
                )
                
                if anomaly:
                    anomalies.append(anomaly)
                    if self.debug:
                        self.logger.info(f"🔍 检测到K8s异常: {pod_name} - {metric_name} ({service})")
        
        return anomalies
    
    def _detect_k8s_anomalies_old_format(self, current_metrics: Dict[str, List[float]], 
                                       baseline_metrics: Dict[str, List[float]], 
                                       timestamp: datetime) -> List[Anomaly]:
        """检测K8s异常 - 旧格式：兼容性处理"""
        
        anomalies = []
        
        for metric_name, current_values in current_metrics.items():
            if not current_values:
                continue
                
            # 提取服务名称（从metric_name中）
            service = self._extract_service_from_k8s_metric(metric_name)
            
            # 获取基线数据
            baseline_values = baseline_metrics.get(metric_name, [])
            
            if len(baseline_values) < 3:  # 基线数据不足
                continue
            
            # 执行异常检测
            anomaly = self._analyze_single_metric_anomaly(
                'cluster', metric_name, service, current_values, baseline_values, timestamp
            )
            
            if anomaly:
                anomalies.append(anomaly)
        
        return anomalies
    
    def _analyze_single_metric_anomaly(self, pod_name: str, metric_name: str, service: str,
                                     current_values: List[float], baseline_values: List[float], 
                                     timestamp: datetime) -> Optional[Anomaly]:
        """分析单个指标的异常情况"""
        
        # 计算统计信息
        current_mean = statistics.mean(current_values)
        baseline_mean = statistics.mean(baseline_values)
        
        try:
            baseline_std = statistics.stdev(baseline_values)
        except statistics.StatisticsError:
            baseline_std = 0
        
        if baseline_std == 0:  # 避免除零
            return None
            
        # Z-Score检测
        z_score = abs((current_mean - baseline_mean) / baseline_std)
        percentage_change = ((current_mean - baseline_mean) / baseline_mean) * 100
        
        # 根据指标类型判断异常
        anomaly_type, threshold_config = self._classify_k8s_anomaly_type(metric_name)
        
        if (z_score > threshold_config['z_score'] and 
            abs(percentage_change) > threshold_config['percentage_change']):
            
            # 计算严重程度
            severity = self._calculate_severity(z_score, abs(percentage_change), current_mean)
            confidence = min(z_score / 5, 1.0)  # 归一化置信度
            
            return Anomaly(
                service=service,
                metric_name=f"{pod_name}:{metric_name}",  # 包含pod信息
                anomaly_type=anomaly_type,
                severity=severity,
                confidence=confidence,
                current_value=current_mean,
                baseline_mean=baseline_mean,
                baseline_std=baseline_std,
                z_score=z_score,
                percentage_change=percentage_change,
                timestamp=timestamp,
                duration_minutes=5,  # K8s指标通常为5分钟窗口
                evidence=f"{service} pod {pod_name} {anomaly_type.value}: {current_mean:.2f} vs baseline {baseline_mean:.2f} ({percentage_change:+.1f}%)",
                raw_data={'current_values': current_values, 'baseline_values': baseline_values, 'pod_name': pod_name}
            )
        
        return None  # 未检测到异常
    
    def _is_error_metric(self, metric_name: str) -> bool:
        """判断是否是错误类指标"""
        error_keywords = ['error', 'failure', 'exception', 'fault', '错误', '异常', '故障']
        return any(keyword in metric_name.lower() for keyword in error_keywords)
    
    def _create_error_spike_anomaly(self, service: str, metric_name: str, 
                                  current_mean: float, baseline_mean: float,
                                  z_score: float, percentage_change: float, 
                                  timestamp: datetime, raw_data: List[float]) -> Anomaly:
        """创建错误激增异常对象"""
        
        # 根据错误数量确定严重程度
        if current_mean > 50:
            severity = SeverityLevel.CRITICAL
            confidence = 0.95
        elif current_mean > 10:
            severity = SeverityLevel.HIGH
            confidence = 0.85
        else:
            severity = SeverityLevel.MEDIUM
            confidence = 0.75
        
        # 计算持续时间（基于数据点数量，假设1秒1个点）
        duration_minutes = len(raw_data) // 60
        
        # 生成证据描述
        evidence = f"{service} error spike: from {baseline_mean:.1f} to {current_mean:.1f} errors"
        if percentage_change == float('inf'):
            evidence += " (baseline was healthy with no errors)"
        else:
            evidence += f" (+{percentage_change:.1f}% change)"
        
        return Anomaly(
            service=service,
            metric_name=metric_name,
            anomaly_type=AnomalyType.ERROR_BURST,
            severity=severity,
            confidence=confidence,
            current_value=current_mean,
            baseline_mean=baseline_mean,
            baseline_std=0.0,  # 基线为空时标准差为0
            z_score=z_score,
            percentage_change=percentage_change,
            timestamp=timestamp,
            duration_minutes=duration_minutes,
            evidence=evidence,
            raw_data={
                'current_values': raw_data,
                'baseline_values': [],
                'spike_detected': True,
                'baseline_was_healthy': baseline_mean == 0
            }
        )
    
    def _detect_apm_metrics_anomalies(self, current_metrics: Dict[str, List[float]],
                                     baseline_metrics: Dict[str, List[float]], 
                                     timestamp: datetime) -> List[Anomaly]:
        """检测APM应用指标异常"""
        
        anomalies = []
        
        for metric_key, current_values in current_metrics.items():
            if not current_values or ':' not in metric_key:
                continue
            
            # 解析服务和指标名
            service, metric_name = metric_key.split(':', 1)
            
            # 获取基线数据
            baseline_values = baseline_metrics.get(metric_key, [])
            current_mean = statistics.mean(current_values)
            
            # 🔧 修复：处理基线数据缺失的情况
            if len(baseline_values) < 2:
                # 对于error类指标，基线为空可能表示健康状态（无错误）
                if self._is_error_metric(metric_name):
                    baseline_mean = 0.0
                    baseline_std = 0.0
                    
                    # 如果当前有错误而基线无错误，这是明显异常
                    if current_mean > 0:
                        z_score = float('inf')  # 无限大表示极端异常
                        percentage_change = float('inf') if baseline_mean == 0 else ((current_mean - baseline_mean) / baseline_mean) * 100
                        
                        # 直接标记为高风险异常
                        anomaly = self._create_error_spike_anomaly(
                            service, metric_name, current_mean, baseline_mean, 
                            z_score, percentage_change, timestamp, current_values
                        )
                        anomalies.append(anomaly)
                    
                continue  # 其他类型指标仍然跳过
            
            # 统计计算（有充分基线数据的情况）
            baseline_mean = statistics.mean(baseline_values) 
            baseline_std = statistics.stdev(baseline_values) if len(baseline_values) > 1 else 0
            
            if baseline_std == 0:
                # 基线标准差为0但有数据，可能是稳定期
                if baseline_mean == 0 and current_mean > 0:
                    # 从0到有值的突变，特别是error类指标
                    z_score = float('inf')
                    percentage_change = float('inf')
                else:
                    percentage_change = ((current_mean - baseline_mean) / baseline_mean) * 100 if baseline_mean != 0 else 0
                    z_score = 0  # 稳定期无法计算z_score
                    continue
            else:
                z_score = abs((current_mean - baseline_mean) / baseline_std)
                percentage_change = ((current_mean - baseline_mean) / baseline_mean) * 100
            
            # APM指标异常类型识别
            anomaly_type = self._classify_apm_anomaly_type(metric_name, percentage_change)
            threshold_config = self._get_threshold_config(anomaly_type, metric_name)
            
            if (z_score > threshold_config['z_score'] and 
                abs(percentage_change) > threshold_config['percentage_change']):
                
                severity = self._calculate_severity(z_score, abs(percentage_change), current_mean)
                confidence = min(z_score / 4, 1.0)
                
                anomaly = Anomaly(
                    service=service,
                    metric_name=metric_name,
                    anomaly_type=anomaly_type,
                    severity=severity, 
                    confidence=confidence,
                    current_value=current_mean,
                    baseline_mean=baseline_mean,
                    baseline_std=baseline_std,
                    z_score=z_score,
                    percentage_change=percentage_change,
                    timestamp=timestamp,
                    duration_minutes=5,
                    evidence=f"{service} {metric_name}: {current_mean:.3f} vs baseline {baseline_mean:.3f} ({percentage_change:+.1f}%)",
                    raw_data={
                        'current_values': current_values,
                        'baseline_values': baseline_values,
                        'metric_type': 'apm'
                    }
                )
                
                anomalies.append(anomaly)
        
        return anomalies
    
    def _detect_log_anomalies(self, current_logs: List[Dict[str, Any]], 
                             baseline_logs: List[Dict[str, Any]],
                             timestamp: datetime) -> List[Anomaly]:
        """检测日志异常模式"""
        
        anomalies = []
        
        # 统计当前日志的错误模式
        current_patterns = self._analyze_log_patterns(current_logs)
        baseline_patterns = self._analyze_log_patterns(baseline_logs) if baseline_logs else {}
        
        for service, patterns in current_patterns.items():
            baseline_service_patterns = baseline_patterns.get(service, {})
            
            # 检查错误率异常
            current_error_rate = patterns.get('error_rate', 0)
            baseline_error_rate = baseline_service_patterns.get('error_rate', 0)
            
            if current_error_rate > baseline_error_rate * 3 and current_error_rate > 0.1:
                anomaly = Anomaly(
                    service=service,
                    metric_name='log_error_rate',
                    anomaly_type=AnomalyType.ERROR_BURST,
                    severity=self._calculate_log_severity(current_error_rate),
                    confidence=0.8,
                    current_value=current_error_rate,
                    baseline_mean=baseline_error_rate,
                    baseline_std=0,
                    z_score=3.0,  # 简化处理
                    percentage_change=((current_error_rate - baseline_error_rate) / baseline_error_rate * 100) if baseline_error_rate > 0 else 300,
                    timestamp=timestamp,
                    duration_minutes=5,
                    evidence=f"{service} log error rate: {current_error_rate:.1%} vs baseline {baseline_error_rate:.1%}",
                    raw_data={
                        'current_patterns': patterns,
                        'baseline_patterns': baseline_service_patterns
                    }
                )
                anomalies.append(anomaly)
        
        return anomalies
    
    def _detect_trace_anomalies(self, traces: List[Dict[str, Any]], 
                               timestamp: datetime) -> List[Anomaly]:
        """检测链路追踪异常"""
        
        anomalies = []
        
        if not traces:
            return anomalies
        
        # 按服务分组分析延迟
        service_latencies = {}
        for trace in traces:
            service = trace.get('service_name', 'unknown')
            duration_ms = trace.get('duration_ms', 0)
            
            if service not in service_latencies:
                service_latencies[service] = []
            service_latencies[service].append(duration_ms)
        
        # 检测高延迟异常
        for service, latencies in service_latencies.items():
            if len(latencies) < 3:
                continue
            
            # 计算延迟统计
            mean_latency = statistics.mean(latencies)
            p95_latency = np.percentile(latencies, 95)
            p99_latency = np.percentile(latencies, 99)
            
            # 高延迟阈值判断（简化版）
            if mean_latency > 1000 or p95_latency > 5000:  # 1秒平均或5秒P95
                severity = SeverityLevel.HIGH if p99_latency > 10000 else SeverityLevel.MEDIUM
                
                anomaly = Anomaly(
                    service=service,
                    metric_name='trace_latency',
                    anomaly_type=AnomalyType.LATENCY_SPIKE,
                    severity=severity,
                    confidence=0.7,
                    current_value=mean_latency,
                    baseline_mean=500,  # 假设正常基线500ms
                    baseline_std=100,
                    z_score=(mean_latency - 500) / 100,
                    percentage_change=((mean_latency - 500) / 500) * 100,
                    timestamp=timestamp,
                    duration_minutes=5,
                    evidence=f"{service} high latency: avg {mean_latency:.0f}ms, p95 {p95_latency:.0f}ms",
                    raw_data={
                        'latencies': latencies,
                        'stats': {
                            'mean': mean_latency,
                            'p95': p95_latency,
                            'p99': p99_latency
                        }
                    }
                )
                anomalies.append(anomaly)
        
        return anomalies
    
    def _classify_k8s_anomaly_type(self, metric_name: str) -> Tuple[AnomalyType, Dict]:
        """分类K8s指标异常类型"""
        metric_lower = metric_name.lower()
        
        if 'cpu' in metric_lower:
            return AnomalyType.CPU_SPIKE, self.thresholds['cpu_usage']
        elif 'memory' in metric_lower:
            return AnomalyType.MEMORY_LEAK, self.thresholds['memory_usage']
        elif 'network' in metric_lower or 'latency' in metric_lower:
            return AnomalyType.NETWORK_TIMEOUT, self.thresholds['latency']
        else:
            return AnomalyType.UNKNOWN, self.thresholds['cpu_usage']  # 默认
    
    def _classify_apm_anomaly_type(self, metric_name: str, percentage_change: float) -> AnomalyType:
        """分类APM指标异常类型"""
        metric_lower = metric_name.lower()
        
        if 'error' in metric_lower:
            return AnomalyType.ERROR_BURST
        elif 'latency' in metric_lower or 'response_time' in metric_lower:
            return AnomalyType.LATENCY_SPIKE
        elif 'request' in metric_lower and percentage_change < 0:
            return AnomalyType.NETWORK_TIMEOUT  # 请求下降可能是超时
        elif 'gc' in metric_lower:
            return AnomalyType.GC_PRESSURE
        else:
            return AnomalyType.UNKNOWN
    
    def _get_threshold_config(self, anomaly_type: AnomalyType, metric_name: str) -> Dict:
        """获取阈值配置"""
        if anomaly_type == AnomalyType.CPU_SPIKE:
            return self.thresholds['cpu_usage']
        elif anomaly_type == AnomalyType.MEMORY_LEAK:
            return self.thresholds['memory_usage']
        elif anomaly_type == AnomalyType.LATENCY_SPIKE:
            return self.thresholds['latency']
        elif anomaly_type == AnomalyType.ERROR_BURST:
            return self.thresholds['error_rate']
        elif anomaly_type == AnomalyType.GC_PRESSURE:
            return self.thresholds['gc_time']
        else:
            return self.thresholds['cpu_usage']  # 默认
    
    def _calculate_severity(self, z_score: float, percentage_change: float, current_value: float) -> SeverityLevel:
        """计算异常严重程度"""
        
        # 综合评分
        severity_score = 0
        
        # Z-score贡献
        if z_score > 5:
            severity_score += 3
        elif z_score > 3:
            severity_score += 2
        elif z_score > 2:
            severity_score += 1
        
        # 百分比变化贡献
        if percentage_change > 500:
            severity_score += 3
        elif percentage_change > 200:
            severity_score += 2
        elif percentage_change > 100:
            severity_score += 1
        
        # 绝对值贡献（针对特定指标）
        if current_value > 0.9:  # 如CPU/内存使用率超过90%
            severity_score += 2
        elif current_value > 0.8:
            severity_score += 1
        
        # 映射到严重程度级别
        if severity_score >= 6:
            return SeverityLevel.CRITICAL
        elif severity_score >= 4:
            return SeverityLevel.HIGH
        elif severity_score >= 2:
            return SeverityLevel.MEDIUM
        else:
            return SeverityLevel.LOW
    
    def _calculate_log_severity(self, error_rate: float) -> SeverityLevel:
        """计算日志异常严重程度"""
        if error_rate > 0.5:
            return SeverityLevel.CRITICAL
        elif error_rate > 0.3:
            return SeverityLevel.HIGH
        elif error_rate > 0.1:
            return SeverityLevel.MEDIUM
        else:
            return SeverityLevel.LOW
    
    def _analyze_log_patterns(self, logs: List[Dict[str, Any]]) -> Dict[str, Dict]:
        """分析日志模式"""
        patterns = {}
        
        for log in logs:
            if not isinstance(log, dict):
                continue
                
            service = log.get('service_name', 'unknown')
            
            if service not in patterns:
                patterns[service] = {
                    'total_logs': 0,
                    'error_logs': 0,
                    'error_rate': 0.0
                }
            
            patterns[service]['total_logs'] += 1
            
            # 检查是否为错误日志
            log_text = str(log.get('raw_log_text', '')).lower()
            if any(keyword in log_text for keyword in ['error', 'exception', 'fail', 'timeout']):
                patterns[service]['error_logs'] += 1
        
        # 计算错误率
        for service, pattern in patterns.items():
            if pattern['total_logs'] > 0:
                pattern['error_rate'] = pattern['error_logs'] / pattern['total_logs']
        
        return patterns
    
    def _extract_service_from_k8s_metric(self, metric_name: str) -> str:
        """从K8s指标名称中提取服务名"""
        # 分析metric_name格式，提取业务应用信息
        # 例: "cpu_usage_percent[ad+cart+paymentpods×12]" -> "multi-service"
        
        if '[' in metric_name:
            service_info = metric_name.split('[')[1].split(']')[0]
            if '+' in service_info:
                return "multi-service"  # 多服务指标
            else:
                # 提取单一服务名
                for app in service_info.split('pods')[0].split('+'):
                    return app.strip()
        
        return "k8s-cluster"
    
    def _rank_anomalies(self, anomalies: List[Anomaly]) -> List[Anomaly]:
        """对异常进行排序"""
        
        # 定义严重程度权重
        severity_weights = {
            SeverityLevel.CRITICAL: 4,
            SeverityLevel.HIGH: 3, 
            SeverityLevel.MEDIUM: 2,
            SeverityLevel.LOW: 1
        }
        
        # 按严重程度和置信度排序
        def sort_key(anomaly):
            return (severity_weights[anomaly.severity], anomaly.confidence, anomaly.z_score)
        
        return sorted(anomalies, key=sort_key, reverse=True)
    
    def _log_anomaly_summary(self, anomalies: List[Anomaly]):
        """记录异常摘要"""
        
        if not anomalies:
            return
        
        # 按严重程度统计
        severity_counts = {}
        type_counts = {}
        service_counts = {}
        
        for anomaly in anomalies:
            severity_counts[anomaly.severity] = severity_counts.get(anomaly.severity, 0) + 1
            type_counts[anomaly.anomaly_type] = type_counts.get(anomaly.anomaly_type, 0) + 1
            service_counts[anomaly.service] = service_counts.get(anomaly.service, 0) + 1
        
        self.logger.info("📊 异常检测摘要:")
        self.logger.info(f"   严重程度分布: {dict(severity_counts)}")
        self.logger.info(f"   异常类型分布: {dict(type_counts)}")
        self.logger.info(f"   受影响服务: {dict(service_counts)}")
        
        # 显示前5个最严重的异常
        self.logger.info("🔥 最严重的异常:")
        for i, anomaly in enumerate(anomalies[:10], 1):
            self.logger.info(f"   {i}. {anomaly.service} - {anomaly.anomaly_type.value} ({anomaly.severity.value}) - {anomaly.evidence}")


class CorrelationAnalysisEngine:
    """关联分析引擎"""
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        self.logger = logging.getLogger(__name__)
    
    def analyze_service_correlations(self, anomalies: List[Anomaly], 
                                   data_bundle) -> List[ServiceCorrelation]:
        """分析服务间的关联性"""
        
        self.logger.info("🔗 开始服务关联分析")
        
        correlations = []
        
        # 1. 基于异常传播的关联分析
        propagation_correlations = self._analyze_anomaly_propagation(anomalies)
        correlations.extend(propagation_correlations)
        
        # 2. 基于时序数据的关联分析
        metric_correlations = self._analyze_metric_correlations(data_bundle)
        correlations.extend(metric_correlations)
        
        self.logger.info(f"✅ 关联分析完成: 发现 {len(correlations)} 个服务关联")
        
        return correlations
    
    def _analyze_anomaly_propagation(self, anomalies: List[Anomaly]) -> List[ServiceCorrelation]:
        """基于异常传播分析服务关联"""
        # 简化实现：基于异常时间序列分析服务间的影响关系
        correlations = []
        
        # 按服务分组异常
        service_anomalies = {}
        for anomaly in anomalies:
            if anomaly.service not in service_anomalies:
                service_anomalies[anomaly.service] = []
            service_anomalies[anomaly.service].append(anomaly)
        
        # 寻找时间相关的异常模式
        services = list(service_anomalies.keys())
        for i, service_a in enumerate(services):
            for service_b in services[i+1:]:
                # 简化的关联度计算
                correlation_score = 0.5  # 占位符
                
                if correlation_score > 0.6:
                    correlation = ServiceCorrelation(
                        service_a=service_a,
                        service_b=service_b,
                        correlation_coefficient=correlation_score,
                        lag_seconds=0,
                        causal_direction="unknown",
                        confidence=0.6,
                        supporting_evidence=[f"Both services show anomalies in similar timeframe"]
                    )
                    correlations.append(correlation)
        
        return correlations
    
    def _analyze_metric_correlations(self, data_bundle) -> List[ServiceCorrelation]:
        """基于指标数据分析关联性"""
        # 简化实现，返回空列表
        # 在完整版本中，这里会分析时间序列的相关性
        return []
