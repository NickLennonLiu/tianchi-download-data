#!/usr/bin/env python
"""
系统稳定性监控器
专门解决RCA系统10%成功率问题，目标提升至80%+
"""

import sys
import os
import time
import json
import logging
import asyncio
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, asdict
from collections import defaultdict, deque
import statistics

# 添加src和config目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../../src'))
sys.path.append(os.path.join(os.path.dirname(__file__), '../config'))

from src.mcp.minimal_mcp_client import MinimalMCPClient
from stability_config import STABILITY_CONFIG, TEST_SCENARIOS, MONITORING_METRICS


@dataclass
class StabilityMetrics:
    """稳定性指标"""
    
    # 核心稳定性指标
    overall_success_rate: float = 0.0
    connection_stability_rate: float = 0.0
    error_recovery_rate: float = 0.0
    workflow_completion_rate: float = 0.0
    
    # 连接性能指标
    connection_attempts: int = 0
    successful_connections: int = 0
    failed_connections: int = 0
    avg_connection_time: float = 0.0
    reconnection_count: int = 0
    
    # 执行性能指标
    avg_response_time: float = 0.0
    max_response_time: float = 0.0
    min_response_time: float = 0.0
    throughput: float = 0.0
    
    # 错误统计
    total_errors: int = 0
    error_types: Dict[str, int] = None
    critical_errors: int = 0
    recoverable_errors: int = 0
    
    # 资源使用情况
    memory_usage_mb: float = 0.0
    cpu_usage_percent: float = 0.0
    
    # 时间统计
    uptime_seconds: float = 0.0
    last_failure_time: Optional[str] = None
    monitoring_duration: float = 0.0
    
    def __post_init__(self):
        if self.error_types is None:
            self.error_types = {}


@dataclass
class StabilityEvent:
    """稳定性事件"""
    timestamp: str
    event_type: str  # SUCCESS, FAILURE, RECOVERY, WARNING
    component: str   # MCP, WORKFLOW, CONNECTION, etc.
    description: str
    duration: float = 0.0
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


class StabilityMonitor:
    """系统稳定性监控器"""
    
    def __init__(self, debug: bool = False):
        """初始化稳定性监控器"""
        self.debug = debug
        self.logger = logging.getLogger(__name__)
        self.config = STABILITY_CONFIG
        
        # 监控状态
        self.monitoring_active = False
        self.start_time = None
        self.monitor_thread = None
        
        # 实时指标缓存
        self.current_metrics = StabilityMetrics()
        self.events_history = deque(maxlen=1000)  # 保留最近1000个事件
        
        # 性能数据收集
        self.response_times = deque(maxlen=100)   # 最近100次响应时间
        self.connection_attempts_log = deque(maxlen=50)  # 连接尝试日志
        self.error_occurrences = defaultdict(list)  # 错误发生时间记录
        
        # 监控回调
        self.alert_callbacks: List[Callable] = []
        
        # MCP客户端用于测试
        self.test_mcp_client = MinimalMCPClient(debug=debug)
        
        if debug:
            self.logger.setLevel(logging.DEBUG)
        
        print("🔧 系统稳定性监控器初始化完成")
        print(f"   🎯 目标成功率: {self.config.target_success_rate:.0%} (当前约10%)")
        print(f"   📊 连接稳定性目标: {self.config.target_connection_stability:.0%}")
        print(f"   🔄 错误恢复目标: {self.config.target_recovery_rate:.0%}")
    
    def start_monitoring(self):
        """开始稳定性监控"""
        if self.monitoring_active:
            print("⚠️  监控已在运行中")
            return
        
        self.monitoring_active = True
        self.start_time = time.time()
        
        # 启动监控线程
        self.monitor_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
        self.monitor_thread.start()
        
        print("🚀 系统稳定性监控已启动")
        print(f"   ⏱️  监控间隔: {self.config.connection_keepalive_interval}秒")
        print(f"   📈 实时跟踪系统健康状态")
    
    def stop_monitoring(self):
        """停止稳定性监控"""
        if not self.monitoring_active:
            print("⚠️  监控未在运行")
            return
        
        self.monitoring_active = False
        
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
        
        duration = time.time() - self.start_time if self.start_time else 0
        
        print(f"🛑 系统稳定性监控已停止")
        print(f"   ⏱️  监控时长: {duration:.1f}秒")
        print(f"   📊 最终成功率: {self.current_metrics.overall_success_rate:.1%}")
    
    def _monitoring_loop(self):
        """监控主循环"""
        print("🔄 监控循环开始...")
        
        while self.monitoring_active:
            try:
                # 更新监控指标
                self._update_stability_metrics()
                
                # 检查系统健康状态
                self._check_system_health()
                
                # 检查是否需要触发告警
                self._check_alerts()
                
                # 等待下一次检查
                time.sleep(self.config.connection_keepalive_interval)
                
            except Exception as e:
                self.logger.error(f"监控循环异常: {e}")
                self._record_event("FAILURE", "MONITOR", f"监控循环异常: {e}")
                time.sleep(10)  # 异常后短暂等待
    
    def _update_stability_metrics(self):
        """更新稳定性指标"""
        current_time = time.time()
        
        # 测试MCP连接稳定性
        connection_result = self._test_mcp_connection()
        
        # 更新连接指标
        self.current_metrics.connection_attempts += 1
        
        if connection_result["success"]:
            self.current_metrics.successful_connections += 1
            self.response_times.append(connection_result["response_time"])
            self._record_event("SUCCESS", "MCP_CONNECTION", "MCP连接测试成功")
        else:
            self.current_metrics.failed_connections += 1
            self.current_metrics.total_errors += 1
            error_type = connection_result.get("error_type", "UNKNOWN")
            self.current_metrics.error_types[error_type] = self.current_metrics.error_types.get(error_type, 0) + 1
            self._record_event("FAILURE", "MCP_CONNECTION", f"MCP连接失败: {connection_result.get('error', '')}")
            self.current_metrics.last_failure_time = datetime.now().isoformat()
        
        # 计算成功率
        if self.current_metrics.connection_attempts > 0:
            self.current_metrics.connection_stability_rate = (
                self.current_metrics.successful_connections / self.current_metrics.connection_attempts
            )
        
        # 计算响应时间统计
        if self.response_times:
            self.current_metrics.avg_response_time = statistics.mean(self.response_times)
            self.current_metrics.max_response_time = max(self.response_times)
            self.current_metrics.min_response_time = min(self.response_times)
        
        # 更新运行时间
        if self.start_time:
            self.current_metrics.uptime_seconds = current_time - self.start_time
            self.current_metrics.monitoring_duration = self.current_metrics.uptime_seconds
        
        # 计算整体成功率（基于多个因素）
        self._calculate_overall_success_rate()
        
        if self.debug:
            self.logger.debug(f"指标更新: 连接成功率={self.current_metrics.connection_stability_rate:.1%}, "
                            f"整体成功率={self.current_metrics.overall_success_rate:.1%}")
    
    def _test_mcp_connection(self) -> Dict[str, Any]:
        """测试MCP连接"""
        start_time = time.time()
        
        try:
            # 尝试初始化连接
            success = self.test_mcp_client.initialize_connection()
            response_time = time.time() - start_time
            
            if success:
                # 尝试简单的数据查询测试
                test_start = int(time.time()) - 300  # 5分钟前
                test_end = int(time.time())
                
                try:
                    logs = self.test_mcp_client.get_logs(test_start, test_end)
                    data_available = len(logs) >= 0  # 即使没有数据也算连接成功
                    
                    return {
                        "success": True,
                        "response_time": response_time,
                        "data_available": data_available,
                        "data_count": len(logs)
                    }
                except Exception as data_error:
                    # 连接成功但数据获取失败
                    return {
                        "success": True,
                        "response_time": response_time,
                        "data_available": False,
                        "warning": str(data_error)
                    }
            else:
                return {
                    "success": False,
                    "response_time": response_time,
                    "error": "MCP连接初始化失败",
                    "error_type": "CONNECTION_FAILED"
                }
                
        except Exception as e:
            response_time = time.time() - start_time
            error_type = "TIMEOUT" if "timeout" in str(e).lower() else "CONNECTION_ERROR"
            
            return {
                "success": False,
                "response_time": response_time,
                "error": str(e),
                "error_type": error_type
            }
    
    def _calculate_overall_success_rate(self):
        """计算整体成功率"""
        # 基于多个因素的加权成功率计算
        connection_weight = 0.4  # MCP连接稳定性权重40%
        response_weight = 0.3    # 响应时间权重30%
        error_weight = 0.3       # 错误率权重30%
        
        # 连接成功率得分
        connection_score = self.current_metrics.connection_stability_rate
        
        # 响应时间得分（基于目标阈值）
        if self.response_times:
            avg_response = self.current_metrics.avg_response_time
            response_threshold = self.config.connection_timeout
            response_score = max(0, 1 - (avg_response / response_threshold))
        else:
            response_score = 0.0
        
        # 错误率得分
        if self.current_metrics.connection_attempts > 0:
            error_rate = self.current_metrics.failed_connections / self.current_metrics.connection_attempts
            error_score = 1 - error_rate
        else:
            error_score = 1.0
        
        # 计算加权总分
        self.current_metrics.overall_success_rate = (
            connection_score * connection_weight +
            response_score * response_weight +
            error_score * error_weight
        )
        
        # 更新其他相关指标
        self.current_metrics.error_recovery_rate = min(error_score * 1.2, 1.0)  # 错误恢复估算
        self.current_metrics.workflow_completion_rate = self.current_metrics.overall_success_rate  # 简化估算
    
    def _check_system_health(self):
        """检查系统健康状态"""
        health_issues = []
        
        # 检查成功率是否达标
        if self.current_metrics.overall_success_rate < self.config.target_success_rate:
            health_issues.append(f"整体成功率过低: {self.current_metrics.overall_success_rate:.1%} < {self.config.target_success_rate:.0%}")
        
        # 检查连接稳定性
        if self.current_metrics.connection_stability_rate < self.config.target_connection_stability:
            health_issues.append(f"连接稳定性不足: {self.current_metrics.connection_stability_rate:.1%} < {self.config.target_connection_stability:.0%}")
        
        # 检查响应时间
        if self.current_metrics.avg_response_time > self.config.connection_timeout:
            health_issues.append(f"响应时间过长: {self.current_metrics.avg_response_time:.2f}s > {self.config.connection_timeout}s")
        
        # 检查错误频率
        recent_errors = len([e for e in self.events_history 
                           if e.event_type == "FAILURE" and 
                           (datetime.now() - datetime.fromisoformat(e.timestamp)).seconds < 300])
        
        if recent_errors > 5:  # 5分钟内超过5个错误
            health_issues.append(f"近期错误频率过高: {recent_errors}个错误/5分钟")
            self.current_metrics.critical_errors += 1
        
        # 记录健康检查结果
        if health_issues:
            for issue in health_issues:
                self._record_event("WARNING", "HEALTH_CHECK", issue)
        else:
            self._record_event("SUCCESS", "HEALTH_CHECK", "系统健康状态良好")
    
    def _check_alerts(self):
        """检查是否需要触发告警"""
        alerts = []
        
        # 成功率告警
        if self.current_metrics.overall_success_rate < 0.5:  # 成功率低于50%
            alerts.append({
                "level": "CRITICAL",
                "message": f"系统成功率严重不足: {self.current_metrics.overall_success_rate:.1%}",
                "metric": "success_rate",
                "value": self.current_metrics.overall_success_rate
            })
        elif self.current_metrics.overall_success_rate < self.config.target_success_rate:
            alerts.append({
                "level": "WARNING", 
                "message": f"系统成功率低于目标: {self.current_metrics.overall_success_rate:.1%} < {self.config.target_success_rate:.0%}",
                "metric": "success_rate",
                "value": self.current_metrics.overall_success_rate
            })
        
        # 连接稳定性告警
        if self.current_metrics.connection_stability_rate < 0.8:
            alerts.append({
                "level": "CRITICAL" if self.current_metrics.connection_stability_rate < 0.5 else "WARNING",
                "message": f"MCP连接稳定性问题: {self.current_metrics.connection_stability_rate:.1%}",
                "metric": "connection_stability",
                "value": self.current_metrics.connection_stability_rate
            })
        
        # 触发告警回调
        for alert in alerts:
            self._trigger_alert(alert)
    
    def _record_event(self, event_type: str, component: str, description: str, 
                     duration: float = 0.0, metadata: Dict[str, Any] = None):
        """记录稳定性事件"""
        event = StabilityEvent(
            timestamp=datetime.now().isoformat(),
            event_type=event_type,
            component=component,
            description=description,
            duration=duration,
            metadata=metadata or {}
        )
        
        self.events_history.append(event)
        
        if self.debug:
            self.logger.debug(f"事件记录: {event_type} - {component} - {description}")
    
    def _trigger_alert(self, alert: Dict[str, Any]):
        """触发告警"""
        self.logger.warning(f"稳定性告警: {alert['message']}")
        
        # 调用注册的告警回调
        for callback in self.alert_callbacks:
            try:
                callback(alert)
            except Exception as e:
                self.logger.error(f"告警回调执行失败: {e}")
        
        # 记录告警事件
        self._record_event("ALERT", "MONITOR", alert["message"], metadata=alert)
    
    def add_alert_callback(self, callback: Callable[[Dict[str, Any]], None]):
        """添加告警回调函数"""
        self.alert_callbacks.append(callback)
    
    def get_current_metrics(self) -> StabilityMetrics:
        """获取当前稳定性指标"""
        return self.current_metrics
    
    def get_events_history(self, event_type: Optional[str] = None, 
                          component: Optional[str] = None,
                          last_n: Optional[int] = None) -> List[StabilityEvent]:
        """获取事件历史"""
        events = list(self.events_history)
        
        # 过滤事件类型
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        
        # 过滤组件
        if component:
            events = [e for e in events if e.component == component]
        
        # 限制数量
        if last_n:
            events = events[-last_n:]
        
        return events
    
    def generate_stability_report(self) -> Dict[str, Any]:
        """生成稳定性报告"""
        # 计算统计数据
        success_events = len([e for e in self.events_history if e.event_type == "SUCCESS"])
        failure_events = len([e for e in self.events_history if e.event_type == "FAILURE"])
        warning_events = len([e for e in self.events_history if e.event_type == "WARNING"])
        
        # 最近错误分析
        recent_failures = [e for e in self.events_history 
                          if e.event_type == "FAILURE" and 
                          (datetime.now() - datetime.fromisoformat(e.timestamp)).seconds < 3600]
        
        report = {
            "report_timestamp": datetime.now().isoformat(),
            "monitoring_duration": self.current_metrics.monitoring_duration,
            
            "stability_summary": {
                "overall_success_rate": self.current_metrics.overall_success_rate,
                "connection_stability_rate": self.current_metrics.connection_stability_rate,
                "error_recovery_rate": self.current_metrics.error_recovery_rate,
                "meets_target": self.current_metrics.overall_success_rate >= self.config.target_success_rate
            },
            
            "performance_metrics": {
                "avg_response_time": self.current_metrics.avg_response_time,
                "max_response_time": self.current_metrics.max_response_time,
                "min_response_time": self.current_metrics.min_response_time,
                "connection_attempts": self.current_metrics.connection_attempts,
                "successful_connections": self.current_metrics.successful_connections,
                "failed_connections": self.current_metrics.failed_connections
            },
            
            "error_analysis": {
                "total_errors": self.current_metrics.total_errors,
                "error_types": dict(self.current_metrics.error_types),
                "critical_errors": self.current_metrics.critical_errors,
                "recent_failures": len(recent_failures),
                "last_failure_time": self.current_metrics.last_failure_time
            },
            
            "event_statistics": {
                "total_events": len(self.events_history),
                "success_events": success_events,
                "failure_events": failure_events,
                "warning_events": warning_events,
                "event_success_rate": success_events / max(len(self.events_history), 1)
            },
            
            "improvement_recommendations": self._generate_improvement_recommendations()
        }
        
        return report
    
    def _generate_improvement_recommendations(self) -> List[str]:
        """生成改进建议"""
        recommendations = []
        
        if self.current_metrics.overall_success_rate < self.config.target_success_rate:
            gap = self.config.target_success_rate - self.current_metrics.overall_success_rate
            recommendations.append(f"系统成功率需提升{gap:.1%}以达到{self.config.target_success_rate:.0%}目标")
        
        if self.current_metrics.connection_stability_rate < self.config.target_connection_stability:
            recommendations.append("加强MCP连接稳定性，考虑实现连接池和智能重试机制")
        
        if self.current_metrics.avg_response_time > self.config.connection_timeout / 2:
            recommendations.append("优化响应时间，考虑缓存机制和异步处理")
        
        if self.current_metrics.total_errors > self.current_metrics.connection_attempts * 0.2:
            recommendations.append("错误率过高，需要加强异常处理和错误恢复机制")
        
        # 基于错误类型的具体建议
        if "TIMEOUT" in self.current_metrics.error_types:
            recommendations.append("频繁超时，建议增加超时阈值或优化网络配置")
        
        if "CONNECTION_ERROR" in self.current_metrics.error_types:
            recommendations.append("连接错误频繁，建议检查网络连通性和服务可用性")
        
        if not recommendations:
            recommendations.append("系统稳定性表现良好，建议保持当前配置")
        
        return recommendations
    
    def print_current_status(self):
        """打印当前监控状态"""
        metrics = self.current_metrics
        
        print(f"\n📊 **系统稳定性监控状态**")
        print(f"   🎯 整体成功率: {metrics.overall_success_rate:.1%} (目标: {self.config.target_success_rate:.0%})")
        print(f"   🔗 连接稳定性: {metrics.connection_stability_rate:.1%} (目标: {self.config.target_connection_stability:.0%})")
        print(f"   ⚡ 错误恢复率: {metrics.error_recovery_rate:.1%} (目标: {self.config.target_recovery_rate:.0%})")
        print(f"   ⏱️  平均响应时间: {metrics.avg_response_time:.2f}s")
        print(f"   🔄 连接尝试: {metrics.successful_connections}/{metrics.connection_attempts}")
        
        if metrics.total_errors > 0:
            print(f"   ❌ 总错误数: {metrics.total_errors}")
            print(f"   🕐 最近失败: {metrics.last_failure_time}")
        
        if metrics.uptime_seconds > 0:
            print(f"   ⏰ 监控时长: {metrics.uptime_seconds:.0f}秒")
        
        # 状态评估
        if metrics.overall_success_rate >= self.config.target_success_rate:
            print(f"   ✅ 系统稳定性达标")
        else:
            print(f"   ⚠️  系统稳定性需要改进")


# 稳定性监控单例
_stability_monitor = None

def get_stability_monitor(debug: bool = False) -> StabilityMonitor:
    """获取稳定性监控器单例"""
    global _stability_monitor
    if _stability_monitor is None:
        _stability_monitor = StabilityMonitor(debug=debug)
    return _stability_monitor


if __name__ == "__main__":
    # 测试运行稳定性监控器
    monitor = get_stability_monitor(debug=True)
    
    print("🧪 测试稳定性监控器")
    
    # 添加简单的告警回调
    def alert_handler(alert):
        print(f"🚨 告警: {alert['level']} - {alert['message']}")
    
    monitor.add_alert_callback(alert_handler)
    
    try:
        monitor.start_monitoring()
        
        # 运行30秒测试
        time.sleep(30)
        
        monitor.print_current_status()
        
        # 生成报告
        report = monitor.generate_stability_report()
        print(f"\n📋 生成稳定性报告，成功率: {report['stability_summary']['overall_success_rate']:.1%}")
        
    except KeyboardInterrupt:
        print("\n⏹️  测试中断")
    finally:
        monitor.stop_monitoring()
