#!/usr/bin/env python
"""
优化版异常检测算法 - Phase 2: 基于验证结果的严谨改进
解决基线数据缺失、阈值过严、鲁棒性不足等问题
"""

import sys
import os
import asyncio
import logging
import statistics
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.aiops_engine.anomaly_detection import AnomalyDetectionEngine, Anomaly, AnomalyType, SeverityLevel


class OptimizedAnomalyDetectionEngine(AnomalyDetectionEngine):
    """优化版异常检测引擎
    
    解决的问题：
    1. 基线数据缺失时的处理
    2. 阈值过于严格导致检测失效
    3. 算法鲁棒性不足
    """
    
    def __init__(self, debug: bool = False):
        super().__init__(debug)
        
        # 优化后的阈值配置 - 更宽松但仍有意义
        self.optimized_thresholds = {
            'cpu_usage': {
                'z_score': 1.5,          # 从2.5降至1.5
                'percentage_change': 50,  # 从150%降至50%
                'absolute_high': 0.70,    # 从0.85降至0.70
                'min_baseline_samples': 2  # 最少基线样本数
            },
            'memory_usage': {
                'z_score': 1.5,          # 从2.0降至1.5
                'percentage_change': 30,  # 从100%降至30%
                'absolute_high': 0.75,    # 从0.90降至0.75
                'min_baseline_samples': 2
            },
            'latency': {
                'z_score': 1.8,          # 从2.5降至1.8
                'percentage_change': 80,  # 从200%降至80%
                'absolute_high': 1.0,     # 从2.0降至1.0
                'min_baseline_samples': 2
            },
            'error_rate': {
                'z_score': 1.5,          # 从2.0降至1.5
                'percentage_change': 100, # 从300%降至100%
                'absolute_high': 0.02,    # 从0.05降至0.02
                'min_baseline_samples': 2
            }
        }
        
        # 原始阈值保持不变，用于对比
        self.original_thresholds = self.thresholds.copy()
        
        print("✅ 优化版异常检测引擎初始化完成")
        print("   📊 阈值已优化：更敏感，更鲁棒")
    
    def detect_all_anomalies_optimized(self, data_bundle) -> Tuple[List[Anomaly], Dict[str, Any]]:
        """优化版异常检测 - 返回异常列表和详细分析信息"""
        
        self.logger.info("🔍 开始优化版异常检测")
        
        analysis_info = {
            'k8s_analysis': {},
            'apm_analysis': {},
            'log_analysis': {},
            'optimization_applied': True,
            'detection_stats': {}
        }
        
        anomalies = []
        
        # 1. K8s指标异常检测 - 优化版
        k8s_anomalies, k8s_analysis = self._detect_k8s_metrics_anomalies_optimized(
            data_bundle.k8s_metrics, 
            data_bundle.baseline_k8s_metrics,
            data_bundle.start_time
        )
        anomalies.extend(k8s_anomalies)
        analysis_info['k8s_analysis'] = k8s_analysis
        
        # 2. APM指标异常检测 - 优化版
        apm_anomalies, apm_analysis = self._detect_apm_metrics_anomalies_optimized(
            data_bundle.apm_metrics,
            data_bundle.baseline_apm_metrics, 
            data_bundle.start_time
        )
        anomalies.extend(apm_anomalies)
        analysis_info['apm_analysis'] = apm_analysis
        
        # 3. 日志异常检测 - 优化版
        log_anomalies, log_analysis = self._detect_log_anomalies_optimized(
            data_bundle.logs,
            data_bundle.baseline_logs,
            data_bundle.start_time
        )
        anomalies.extend(log_anomalies)
        analysis_info['log_analysis'] = log_analysis
        
        # 4. 无基线数据时的应急检测
        if not anomalies:
            emergency_anomalies = self._emergency_detection_without_baseline(data_bundle)
            anomalies.extend(emergency_anomalies)
            analysis_info['emergency_detection'] = True
        
        # 按严重程度排序
        anomalies = self._rank_anomalies(anomalies)
        
        # 统计信息
        analysis_info['detection_stats'] = {
            'total_anomalies': len(anomalies),
            'k8s_anomalies': len(k8s_anomalies),
            'apm_anomalies': len(apm_anomalies),
            'log_anomalies': len(log_anomalies),
            'severity_distribution': {
                'critical': sum(1 for a in anomalies if a.severity == SeverityLevel.CRITICAL),
                'high': sum(1 for a in anomalies if a.severity == SeverityLevel.HIGH),
                'medium': sum(1 for a in anomalies if a.severity == SeverityLevel.MEDIUM),
                'low': sum(1 for a in anomalies if a.severity == SeverityLevel.LOW)
            }
        }
        
        self.logger.info(f"✅ 优化版异常检测完成: 发现 {len(anomalies)} 个异常")
        
        return anomalies, analysis_info
    
    def _detect_k8s_metrics_anomalies_optimized(self, current_metrics: Dict[str, List[float]], 
                                              baseline_metrics: Dict[str, List[float]],
                                              timestamp: datetime) -> Tuple[List[Anomaly], Dict]:
        """优化版K8s指标异常检测"""
        
        anomalies = []
        analysis = {
            'metrics_processed': 0,
            'metrics_skipped': 0,
            'baseline_issues': 0,
            'anomalies_found': 0,
            'detection_methods_used': []
        }
        
        for metric_name, current_values in current_metrics.items():
            analysis['metrics_processed'] += 1
            
            if not current_values:
                analysis['metrics_skipped'] += 1
                continue
            
            service = self._extract_service_from_k8s_metric(metric_name)
            baseline_values = baseline_metrics.get(metric_name, [])
            
            # 优化1: 降低基线数据要求
            if len(baseline_values) < 2:  # 从3降至2
                # 优化2: 无基线时使用自适应阈值
                anomaly = self._detect_without_baseline_k8s(metric_name, current_values, service, timestamp)
                if anomaly:
                    anomalies.append(anomaly)
                    analysis['anomalies_found'] += 1
                    analysis['detection_methods_used'].append('adaptive_threshold')
                
                analysis['baseline_issues'] += 1
                continue
            
            # 标准统计检测
            current_mean = statistics.mean(current_values)
            baseline_mean = statistics.mean(baseline_values)
            baseline_std = statistics.stdev(baseline_values) if len(baseline_values) > 1 else 0
            
            # 优化3: 处理零方差情况
            if baseline_std == 0:
                # 使用绝对变化检测
                if abs(current_mean - baseline_mean) > baseline_mean * 0.2:  # 20%变化
                    anomaly_type = self._classify_k8s_anomaly_type(metric_name)[0]
                    anomaly = self._create_anomaly_without_zscore(
                        service, metric_name, anomaly_type, current_mean, baseline_mean, timestamp
                    )
                    anomalies.append(anomaly)
                    analysis['anomalies_found'] += 1
                    analysis['detection_methods_used'].append('absolute_change')
                continue
            
            # 优化4: 使用优化后的阈值
            z_score = abs((current_mean - baseline_mean) / baseline_std)
            percentage_change = abs((current_mean - baseline_mean) / baseline_mean) * 100
            
            anomaly_type, _ = self._classify_k8s_anomaly_type(metric_name)
            optimized_config = self._get_optimized_threshold_config(anomaly_type)
            
            if (z_score > optimized_config['z_score'] or 
                percentage_change > optimized_config['percentage_change'] or
                current_mean > optimized_config.get('absolute_high', 1.0)):
                
                severity = self._calculate_severity_optimized(z_score, percentage_change, current_mean)
                confidence = min(z_score / 3, 1.0)  # 调整置信度计算
                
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
                    evidence=f"K8s指标异常: {metric_name} = {current_mean:.3f} (基线: {baseline_mean:.3f}, Z-score: {z_score:.2f}, 变化: {percentage_change:.1f}%)",
                    raw_data={'current': current_values, 'baseline': baseline_values}
                )
                
                anomalies.append(anomaly)
                analysis['anomalies_found'] += 1
                analysis['detection_methods_used'].append('statistical')
        
        return anomalies, analysis
    
    def _detect_apm_metrics_anomalies_optimized(self, current_metrics: Dict[str, List[float]], 
                                              baseline_metrics: Dict[str, List[float]],
                                              timestamp: datetime) -> Tuple[List[Anomaly], Dict]:
        """优化版APM指标异常检测"""
        
        anomalies = []
        analysis = {
            'metrics_processed': 0,
            'anomalies_found': 0,
            'detection_methods_used': []
        }
        
        for metric_name, current_values in current_metrics.items():
            analysis['metrics_processed'] += 1
            
            if not current_values:
                continue
            
            service = self._extract_service_from_apm_metric(metric_name)
            baseline_values = baseline_metrics.get(metric_name, [])
            
            # 使用相同的优化逻辑
            current_mean = statistics.mean(current_values)
            
            if len(baseline_values) < 2:
                # 无基线检测
                if self._is_apm_anomaly_by_absolute_value(metric_name, current_mean):
                    anomaly_type = self._classify_apm_anomaly_type(metric_name, 0)
                    anomaly = self._create_anomaly_without_baseline(
                        service, metric_name, anomaly_type, current_mean, timestamp
                    )
                    anomalies.append(anomaly)
                    analysis['anomalies_found'] += 1
                    analysis['detection_methods_used'].append('absolute_threshold')
                continue
            
            # 标准统计检测（使用优化阈值）
            baseline_mean = statistics.mean(baseline_values)
            baseline_std = statistics.stdev(baseline_values) if len(baseline_values) > 1 else 0
            
            if baseline_std > 0:
                z_score = abs((current_mean - baseline_mean) / baseline_std)
                percentage_change = abs((current_mean - baseline_mean) / baseline_mean) * 100
                
                anomaly_type = self._classify_apm_anomaly_type(metric_name, percentage_change)
                optimized_config = self._get_optimized_threshold_config(anomaly_type)
                
                if (z_score > optimized_config['z_score'] or 
                    percentage_change > optimized_config['percentage_change']):
                    
                    severity = self._calculate_severity_optimized(z_score, percentage_change, current_mean)
                    confidence = min(z_score / 3, 1.0)
                    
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
                        evidence=f"APM指标异常: {metric_name} = {current_mean:.3f} (基线: {baseline_mean:.3f}, Z-score: {z_score:.2f}, 变化: {percentage_change:.1f}%)",
                        raw_data={'current': current_values, 'baseline': baseline_values}
                    )
                    
                    anomalies.append(anomaly)
                    analysis['anomalies_found'] += 1
                    analysis['detection_methods_used'].append('statistical')
        
        return anomalies, analysis
    
    def _detect_log_anomalies_optimized(self, current_logs: List[Dict], 
                                       baseline_logs: List[Dict],
                                       timestamp: datetime) -> Tuple[List[Anomaly], Dict]:
        """优化版日志异常检测"""
        
        anomalies = []
        analysis = {
            'logs_processed': len(current_logs),
            'error_logs_found': 0,
            'anomalies_found': 0
        }
        
        if not current_logs:
            return anomalies, analysis
        
        # 统计错误日志
        error_patterns = [
            'error', 'exception', 'failed', 'timeout', 'connection refused',
            'out of memory', 'null pointer', 'stack overflow', 'gc overhead'
        ]
        
        error_count = 0
        service_error_counts = {}
        
        for log in current_logs:
            log_message = str(log.get('message', '')).lower()
            log_service = log.get('service', 'unknown')
            
            if any(pattern in log_message for pattern in error_patterns):
                error_count += 1
                service_error_counts[log_service] = service_error_counts.get(log_service, 0) + 1
        
        analysis['error_logs_found'] = error_count
        
        # 基于错误率创建异常
        total_logs = len(current_logs)
        error_rate = error_count / total_logs if total_logs > 0 else 0
        
        # 优化5: 更敏感的日志异常阈值
        if error_rate > 0.05:  # 5%错误率即视为异常（原来更严格）
            severity = SeverityLevel.HIGH if error_rate > 0.2 else SeverityLevel.MEDIUM
            
            anomaly = Anomaly(
                service='system',
                metric_name='log_error_rate',
                anomaly_type=AnomalyType.ERROR_BURST,
                severity=severity,
                confidence=min(error_rate * 5, 1.0),
                current_value=error_rate,
                baseline_mean=0.01,  # 假设基线错误率1%
                baseline_std=0.005,
                z_score=(error_rate - 0.01) / 0.005,
                percentage_change=(error_rate - 0.01) / 0.01 * 100,
                timestamp=timestamp,
                duration_minutes=5,
                evidence=f"日志错误率异常: {error_rate:.1%} ({error_count}/{total_logs})",
                raw_data={'error_count': error_count, 'total_logs': total_logs}
            )
            
            anomalies.append(anomaly)
            analysis['anomalies_found'] += 1
        
        # 为错误数量较多的服务创建单独异常
        for service, service_errors in service_error_counts.items():
            if service_errors >= 3:  # 单个服务3个以上错误
                anomaly = Anomaly(
                    service=service,
                    metric_name=f'{service}_error_logs',
                    anomaly_type=AnomalyType.ERROR_BURST,
                    severity=SeverityLevel.MEDIUM,
                    confidence=min(service_errors / 10, 1.0),
                    current_value=service_errors,
                    baseline_mean=1.0,
                    baseline_std=0.5,
                    z_score=(service_errors - 1.0) / 0.5,
                    percentage_change=(service_errors - 1.0) / 1.0 * 100,
                    timestamp=timestamp,
                    duration_minutes=5,
                    evidence=f"服务 {service} 错误日志激增: {service_errors} 条错误",
                    raw_data={'service_errors': service_errors}
                )
                
                anomalies.append(anomaly)
                analysis['anomalies_found'] += 1
        
        return anomalies, analysis
    
    def _emergency_detection_without_baseline(self, data_bundle) -> List[Anomaly]:
        """应急检测 - 当缺乏基线数据时使用绝对阈值"""
        
        anomalies = []
        
        # 对所有K8s指标使用绝对阈值检测
        for metric_name, values in data_bundle.k8s_metrics.items():
            if not values:
                continue
                
            current_mean = statistics.mean(values)
            service = self._extract_service_from_k8s_metric(metric_name)
            
            # CPU使用率超过70%
            if 'cpu' in metric_name and current_mean > 0.7:
                anomaly = Anomaly(
                    service=service,
                    metric_name=metric_name,
                    anomaly_type=AnomalyType.CPU_SPIKE,
                    severity=SeverityLevel.HIGH,
                    confidence=0.8,
                    current_value=current_mean,
                    baseline_mean=0.3,  # 假设正常30%
                    baseline_std=0.1,
                    z_score=(current_mean - 0.3) / 0.1,
                    percentage_change=(current_mean - 0.3) / 0.3 * 100,
                    timestamp=data_bundle.start_time,
                    duration_minutes=5,
                    evidence=f"应急检测: {metric_name} 高CPU使用率 {current_mean:.1%}",
                    raw_data={'values': values}
                )
                anomalies.append(anomaly)
            
            # 内存使用率超过80%
            elif 'memory' in metric_name and current_mean > 0.8:
                anomaly = Anomaly(
                    service=service,
                    metric_name=metric_name,
                    anomaly_type=AnomalyType.MEMORY_LEAK,
                    severity=SeverityLevel.HIGH,
                    confidence=0.8,
                    current_value=current_mean,
                    baseline_mean=0.4,
                    baseline_std=0.1,
                    z_score=(current_mean - 0.4) / 0.1,
                    percentage_change=(current_mean - 0.4) / 0.4 * 100,
                    timestamp=data_bundle.start_time,
                    duration_minutes=5,
                    evidence=f"应急检测: {metric_name} 高内存使用率 {current_mean:.1%}",
                    raw_data={'values': values}
                )
                anomalies.append(anomaly)
        
        # 对APM指标使用绝对阈值
        for metric_name, values in data_bundle.apm_metrics.items():
            if not values:
                continue
                
            current_mean = statistics.mean(values)
            service = self._extract_service_from_apm_metric(metric_name)
            
            # 错误率超过2%
            if 'error' in metric_name and current_mean > 0.02:
                anomaly = Anomaly(
                    service=service,
                    metric_name=metric_name,
                    anomaly_type=AnomalyType.ERROR_BURST,
                    severity=SeverityLevel.MEDIUM,
                    confidence=0.7,
                    current_value=current_mean,
                    baseline_mean=0.01,
                    baseline_std=0.005,
                    z_score=(current_mean - 0.01) / 0.005,
                    percentage_change=(current_mean - 0.01) / 0.01 * 100,
                    timestamp=data_bundle.start_time,
                    duration_minutes=5,
                    evidence=f"应急检测: {metric_name} 高错误率 {current_mean:.1%}",
                    raw_data={'values': values}
                )
                anomalies.append(anomaly)
        
        return anomalies
    
    def _get_optimized_threshold_config(self, anomaly_type: AnomalyType) -> Dict:
        """获取优化后的阈值配置"""
        
        config_map = {
            AnomalyType.CPU_SPIKE: 'cpu_usage',
            AnomalyType.MEMORY_LEAK: 'memory_usage',
            AnomalyType.LATENCY_SPIKE: 'latency',
            AnomalyType.ERROR_BURST: 'error_rate'
        }
        
        config_key = config_map.get(anomaly_type, 'cpu_usage')
        return self.optimized_thresholds.get(config_key, self.optimized_thresholds['cpu_usage'])
    
    def _calculate_severity_optimized(self, z_score: float, percentage_change: float, current_value: float) -> SeverityLevel:
        """优化的严重程度计算 - 更敏感"""
        
        severity_score = 0
        
        # Z-score贡献（优化：降低阈值）
        if z_score > 3:
            severity_score += 3
        elif z_score > 2:
            severity_score += 2
        elif z_score > 1.5:
            severity_score += 1
        
        # 百分比变化贡献（优化：降低阈值）
        if percentage_change > 200:
            severity_score += 3
        elif percentage_change > 100:
            severity_score += 2
        elif percentage_change > 50:
            severity_score += 1
        
        # 绝对值贡献
        if current_value > 0.8:
            severity_score += 2
        elif current_value > 0.6:
            severity_score += 1
        
        # 映射（优化：降低门槛）
        if severity_score >= 5:
            return SeverityLevel.CRITICAL
        elif severity_score >= 3:
            return SeverityLevel.HIGH
        elif severity_score >= 1:
            return SeverityLevel.MEDIUM
        else:
            return SeverityLevel.LOW
    
    def _create_anomaly_without_baseline(self, service: str, metric_name: str, 
                                        anomaly_type: AnomalyType, current_value: float,
                                        timestamp: datetime) -> Anomaly:
        """创建无基线异常对象"""
        
        # 根据异常类型设置假设基线
        baseline_assumptions = {
            AnomalyType.CPU_SPIKE: (0.3, 0.1),
            AnomalyType.MEMORY_LEAK: (0.4, 0.1),
            AnomalyType.ERROR_BURST: (0.01, 0.005),
            AnomalyType.LATENCY_SPIKE: (0.1, 0.05)
        }
        
        baseline_mean, baseline_std = baseline_assumptions.get(anomaly_type, (0.5, 0.1))
        z_score = (current_value - baseline_mean) / baseline_std
        percentage_change = (current_value - baseline_mean) / baseline_mean * 100
        
        return Anomaly(
            service=service,
            metric_name=metric_name,
            anomaly_type=anomaly_type,
            severity=self._calculate_severity_optimized(abs(z_score), abs(percentage_change), current_value),
            confidence=0.6,  # 无基线时置信度较低
            current_value=current_value,
            baseline_mean=baseline_mean,
            baseline_std=baseline_std,
            z_score=z_score,
            percentage_change=percentage_change,
            timestamp=timestamp,
            duration_minutes=5,
            evidence=f"无基线检测: {metric_name} = {current_value:.3f} (估算异常)",
            raw_data={'no_baseline': True}
        )
    
    def _is_apm_anomaly_by_absolute_value(self, metric_name: str, value: float) -> bool:
        """基于绝对值判断APM异常"""
        
        if 'error' in metric_name and value > 0.02:  # 错误率超过2%
            return True
        if 'latency' in metric_name and value > 1.0:  # 延迟超过1秒
            return True
        if 'cpu' in metric_name and value > 0.7:  # CPU超过70%
            return True
        if 'memory' in metric_name and value > 0.8:  # 内存超过80%
            return True
            
        return False
    
    def _extract_service_from_apm_metric(self, metric_name: str) -> str:
        """从APM指标名中提取服务名"""
        
        # 从指标名中提取服务名（格式：service_metric_name）
        parts = metric_name.split('_')
        if len(parts) > 1:
            service_name = parts[0]
            
            # 映射到已知服务
            for service, aliases in self.service_mappings.items():
                if service_name.lower() in [alias.lower() for alias in aliases] or service_name.lower() == service.lower():
                    return service
            
            return service_name
        
        return 'unknown'
    
    def _create_anomaly_without_zscore(self, service: str, metric_name: str, 
                                     anomaly_type: AnomalyType, current_value: float,
                                     baseline_mean: float, timestamp: datetime) -> Anomaly:
        """创建无Z-score的异常对象（用于零方差情况）"""
        
        percentage_change = abs((current_value - baseline_mean) / baseline_mean) * 100
        
        return Anomaly(
            service=service,
            metric_name=metric_name,
            anomaly_type=anomaly_type,
            severity=SeverityLevel.MEDIUM,
            confidence=0.6,
            current_value=current_value,
            baseline_mean=baseline_mean,
            baseline_std=0.0,
            z_score=0.0,  # 无法计算Z-score
            percentage_change=percentage_change,
            timestamp=timestamp,
            duration_minutes=5,
            evidence=f"零方差检测: {metric_name} = {current_value:.3f} (基线: {baseline_mean:.3f}, 变化: {percentage_change:.1f}%)",
            raw_data={'zero_variance': True}
        )
    
    def _detect_without_baseline_k8s(self, metric_name: str, current_values: List[float],
                                   service: str, timestamp: datetime) -> Optional[Anomaly]:
        """无基线时的K8s指标检测"""
        
        current_mean = statistics.mean(current_values)
        anomaly_type, _ = self._classify_k8s_anomaly_type(metric_name)
        
        # 使用绝对阈值判断
        if 'cpu' in metric_name.lower() and current_mean > 0.70:
            return self._create_anomaly_without_baseline(
                service, metric_name, AnomalyType.CPU_SPIKE, current_mean, timestamp
            )
        elif 'memory' in metric_name.lower() and current_mean > 0.80:
            return self._create_anomaly_without_baseline(
                service, metric_name, AnomalyType.MEMORY_LEAK, current_mean, timestamp
            )
        elif 'network' in metric_name.lower() and current_mean > 1.0:
            return self._create_anomaly_without_baseline(
                service, metric_name, AnomalyType.LATENCY_SPIKE, current_mean, timestamp
            )
        
        return None


async def test_optimized_detection():
    """测试优化版异常检测算法"""
    
    print("🧪 测试优化版异常检测算法")
    print("=" * 60)
    
    # 导入必要模块
    from mock_data_exploration import MockDataGenerator, MockDataBundle
    import json
    
    # 创建优化版检测器
    optimized_detector = OptimizedAnomalyDetectionEngine(debug=True)
    original_detector = AnomalyDetectionEngine(debug=True)
    
    # 加载测试用例
    try:
        with open('dataset/A榜题目.jsonl', 'r', encoding='utf-8') as f:
            test_case = json.loads(f.readline().strip())
    except:
        print("❌ 无法加载测试用例，使用模拟数据")
        test_case = {
            'problem_id': 'test_001',
            'time_range': '2025-08-28 15:08:03 ~ 2025-08-28 15:13:03',
            'candidate_root_causes': ['ad.Failure', 'payment.Failure']
        }
    
    # 生成Mock数据（包含更好的基线数据）
    mock_generator = MockDataGenerator()
    
    # 改进Mock数据生成，包含基线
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
        
        # K8s指标
        k8s_metrics[f"{service}_cpu"] = [d['value'] for d in current_metrics.get('cpu_usage', [])]
        k8s_metrics[f"{service}_memory"] = [d['value'] for d in current_metrics.get('memory_usage', [])]
        
        baseline_k8s[f"{service}_cpu"] = [d['value'] for d in baseline_metrics.get('cpu_usage', [])]
        baseline_k8s[f"{service}_memory"] = [d['value'] for d in baseline_metrics.get('memory_usage', [])]
        
        # APM指标
        apm_metrics[f"{service}_error_rate"] = [d['value'] for d in current_metrics.get('error_rate', [])]
        baseline_apm[f"{service}_error_rate"] = [d['value'] for d in baseline_metrics.get('error_rate', [])]
    
    # 创建带基线的MockDataBundle
    mock_bundle = MockDataBundle(
        {'k8s': k8s_metrics, 'apm': apm_metrics},
        {'all_logs': mock_generator.generate_mock_logs('ad', test_case['time_range'])},
        mock_generator.generate_mock_traces(test_case['time_range']),
        services,
        test_case['time_range']
    )
    
    # 添加基线数据
    mock_bundle.baseline_k8s_metrics = baseline_k8s
    mock_bundle.baseline_apm_metrics = baseline_apm
    mock_bundle.baseline_logs = []
    
    print(f"\n🔬 测试用例: {test_case['problem_id']}")
    print(f"📊 K8s指标: {len(k8s_metrics)}个")
    print(f"📊 APM指标: {len(apm_metrics)}个") 
    print(f"📊 基线K8s: {len(baseline_k8s)}个")
    print(f"📊 基线APM: {len(baseline_apm)}个")
    
    # 测试原始算法
    print(f"\n🔍 原始算法检测结果:")
    original_anomalies = original_detector.detect_all_anomalies(mock_bundle)
    print(f"   检测到异常: {len(original_anomalies)}个")
    
    # 测试优化算法
    print(f"\n🔍 优化算法检测结果:")
    optimized_anomalies, analysis_info = optimized_detector.detect_all_anomalies_optimized(mock_bundle)
    print(f"   检测到异常: {len(optimized_anomalies)}个")
    
    # 详细分析
    print(f"\n📊 详细分析:")
    print(f"   K8s异常: {analysis_info['detection_stats']['k8s_anomalies']}个")
    print(f"   APM异常: {analysis_info['detection_stats']['apm_anomalies']}个")
    print(f"   日志异常: {analysis_info['detection_stats']['log_anomalies']}个")
    
    severity_dist = analysis_info['detection_stats']['severity_distribution']
    print(f"   严重程度分布: CRITICAL({severity_dist['critical']}) HIGH({severity_dist['high']}) MEDIUM({severity_dist['medium']}) LOW({severity_dist['low']})")
    
    # 显示前3个异常详情
    print(f"\n🎯 发现的异常（前3个）:")
    for i, anomaly in enumerate(optimized_anomalies[:3], 1):
        print(f"   {i}. {anomaly.service} - {anomaly.anomaly_type.value}")
        print(f"      严重程度: {anomaly.severity.value}")
        print(f"      置信度: {anomaly.confidence:.3f}")
        print(f"      证据: {anomaly.evidence}")
    
    # 性能对比
    improvement_factor = len(optimized_anomalies) / max(len(original_anomalies), 1)
    print(f"\n📈 改进效果:")
    print(f"   检测率提升: {improvement_factor:.1f}倍")
    print(f"   原始算法: {len(original_anomalies)}个异常")
    print(f"   优化算法: {len(optimized_anomalies)}个异常")
    
    if len(optimized_anomalies) > 0:
        print("✅ 算法优化成功！")
    else:
        print("⚠️  仍需进一步优化")
    
    # 保存分析报告
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report = {
        'test_case': test_case['problem_id'],
        'original_results': {
            'anomalies_count': len(original_anomalies),
            'anomalies': [
                {
                    'service': a.service,
                    'type': a.anomaly_type.value,
                    'severity': a.severity.value,
                    'confidence': a.confidence
                } for a in original_anomalies
            ]
        },
        'optimized_results': {
            'anomalies_count': len(optimized_anomalies),
            'analysis_info': analysis_info,
            'anomalies': [
                {
                    'service': a.service,
                    'type': a.anomaly_type.value,
                    'severity': a.severity.value,
                    'confidence': a.confidence,
                    'evidence': a.evidence
                } for a in optimized_anomalies
            ]
        },
        'improvement_factor': improvement_factor
    }
    
    report_file = f"anomaly_detection_optimization_report_{timestamp}.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    
    print(f"\n💾 详细报告已保存到: {report_file}")


if __name__ == "__main__":
    asyncio.run(test_optimized_detection())
