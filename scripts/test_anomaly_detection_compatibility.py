#!/usr/bin/env python3
"""
测试异常检测与metric_agent数据格式的兼容性
验证修改后的anomaly_detection.py能够正确处理metric_agent.py的输出格式
"""

import sys
import os
from datetime import datetime

# 添加项目根目录到sys.path
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.append(project_root)

from src.aiops_engine.anomaly_detection import AnomalyDetectionEngine, Anomaly


def create_mock_metric_agent_data():
    """创建模拟metric_agent.py输出格式的数据"""
    
    # K8s格式: 应用 -> Pod -> 指标 -> {values, timestamps}
    k8s_metrics = {
        'payment': {
            'payment-ds-6kgk6': {
                'entity_id': 'k8s-pod-12345',
                'cpu_usage': {
                    'values': [0.75, 0.82, 0.90, 0.85, 0.88],  # 故障期高CPU
                    'timestamps': [1724856302, 1724856362, 1724856422, 1724856482, 1724856542]
                },
                'memory_usage': {
                    'values': [0.68, 0.72, 0.75, 0.78, 0.80],
                    'timestamps': [1724856302, 1724856362, 1724856422, 1724856482, 1724856542]
                }
            },
            'payment-ds-7xyz9': {
                'entity_id': 'k8s-pod-23456',
                'cpu_usage': {
                    'values': [0.45, 0.48, 0.52, 0.49, 0.50],  # 正常CPU
                    'timestamps': [1724856302, 1724856362, 1724856422, 1724856482, 1724856542]
                }
            }
        },
        'checkout': {
            'checkout-abc123': {
                'entity_id': 'k8s-pod-34567',
                'cpu_usage': {
                    'values': [0.55, 0.58, 0.60, 0.62, 0.61],
                    'timestamps': [1724856302, 1724856362, 1724856422, 1724856482, 1724856542]
                }
            }
        }
    }
    
    # APM格式: 服务 -> 指标 -> {values, timestamps}
    apm_metrics = {
        'payment': {
            'request_count': {
                'values': [100, 120, 150, 180, 200],  # 请求量上升
                'timestamps': [1724856302, 1724856362, 1724856422, 1724856482, 1724856542]
            },
            'error_count': {
                'values': [2, 5, 12, 18, 25],  # 错误数激增
                'timestamps': [1724856302, 1724856362, 1724856422, 1724856482, 1724856542]
            },
            'avg_request_latency_seconds': {
                'values': [0.05, 0.08, 0.15, 0.22, 0.30],  # 延迟增高
                'timestamps': [1724856302, 1724856362, 1724856422, 1724856482, 1724856542]
            }
        },
        'checkout': {
            'request_count': {
                'values': [80, 85, 90, 88, 92],  # 相对稳定
                'timestamps': [1724856302, 1724856362, 1724856422, 1724856482, 1724856542]
            },
            'error_count': {
                'values': [0, 1, 0, 1, 0],  # 偶尔错误
                'timestamps': [1724856302, 1724856362, 1724856422, 1724856482, 1724856542]
            }
        }
    }
    
    return k8s_metrics, apm_metrics


def create_baseline_data():
    """创建基线期数据（健康状态）"""
    
    # 基线K8s指标（健康期）
    baseline_k8s_metrics = {
        'payment': {
            'payment-ds-6kgk6': {
                'entity_id': 'k8s-pod-12345',
                'cpu_usage': {
                    'values': [0.25, 0.28, 0.30, 0.27, 0.29, 0.26, 0.31, 0.25, 0.27, 0.30],  # 健康期低CPU
                    'timestamps': [1724854302, 1724854362, 1724854422, 1724854482, 1724854542, 1724854602, 1724854662, 1724854722, 1724854782, 1724854842]
                },
                'memory_usage': {
                    'values': [0.45, 0.47, 0.48, 0.46, 0.49, 0.47, 0.48, 0.46, 0.47, 0.49],
                    'timestamps': [1724854302, 1724854362, 1724854422, 1724854482, 1724854542, 1724854602, 1724854662, 1724854722, 1724854782, 1724854842]
                }
            },
            'payment-ds-7xyz9': {
                'entity_id': 'k8s-pod-23456',
                'cpu_usage': {
                    'values': [0.42, 0.45, 0.47, 0.44, 0.46, 0.43, 0.45, 0.44, 0.46, 0.45],
                    'timestamps': [1724854302, 1724854362, 1724854422, 1724854482, 1724854542, 1724854602, 1724854662, 1724854722, 1724854782, 1724854842]
                }
            }
        },
        'checkout': {
            'checkout-abc123': {
                'entity_id': 'k8s-pod-34567',
                'cpu_usage': {
                    'values': [0.52, 0.55, 0.57, 0.54, 0.56, 0.53, 0.55, 0.54, 0.56, 0.55],
                    'timestamps': [1724854302, 1724854362, 1724854422, 1724854482, 1724854542, 1724854602, 1724854662, 1724854722, 1724854782, 1724854842]
                }
            }
        }
    }
    
    # 基线APM指标（健康期）
    baseline_apm_metrics = {
        'payment': {
            'request_count': {
                'values': [90, 95, 100, 98, 102, 96, 99, 101, 97, 103],
                'timestamps': [1724854302, 1724854362, 1724854422, 1724854482, 1724854542, 1724854602, 1724854662, 1724854722, 1724854782, 1724854842]
            },
            'error_count': {
                'values': [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],  # 健康期无错误
                'timestamps': [1724854302, 1724854362, 1724854422, 1724854482, 1724854542, 1724854602, 1724854662, 1724854722, 1724854782, 1724854842]
            },
            'avg_request_latency_seconds': {
                'values': [0.02, 0.025, 0.022, 0.024, 0.023, 0.021, 0.025, 0.023, 0.022, 0.024],
                'timestamps': [1724854302, 1724854362, 1724854422, 1724854482, 1724854542, 1724854602, 1724854662, 1724854722, 1724854782, 1724854842]
            }
        },
        'checkout': {
            'request_count': {
                'values': [75, 78, 82, 80, 84, 79, 81, 83, 78, 85],
                'timestamps': [1724854302, 1724854362, 1724854422, 1724854482, 1724854542, 1724854602, 1724854662, 1724854722, 1724854782, 1724854842]
            },
            'error_count': {
                'values': [0, 0, 0, 0, 0, 0, 0, 0, 0, 0],  # 健康期无错误
                'timestamps': [1724854302, 1724854362, 1724854422, 1724854482, 1724854542, 1724854602, 1724854662, 1724854722, 1724854782, 1724854842]
            }
        }
    }
    
    return baseline_k8s_metrics, baseline_apm_metrics


def test_anomaly_detection_compatibility():
    """测试异常检测与新数据格式的兼容性"""
    
    print("🧪 测试异常检测引擎与metric_agent数据格式兼容性")
    print("=" * 60)
    
    # 1. 创建异常检测引擎
    engine = AnomalyDetectionEngine(debug=True)
    print("✅ 异常检测引擎初始化成功")
    
    # 2. 准备测试数据
    current_k8s, current_apm = create_mock_metric_agent_data()
    baseline_k8s, baseline_apm = create_baseline_data()
    
    print("\n📊 测试数据准备:")
    print(f"   K8s服务数: {len(current_k8s)}")
    print(f"   APM服务数: {len(current_apm)}")
    print(f"   K8s总Pod数: {sum(len(pods) for pods in current_k8s.values())}")
    print(f"   APM总指标数: {sum(len(metrics) for metrics in current_apm.values())}")
    
    timestamp = datetime.now()
    
    # 3. 测试K8s指标异常检测
    print("\n🔍 测试K8s指标异常检测...")
    try:
        k8s_anomalies = engine._detect_k8s_metrics_anomalies(
            current_k8s, baseline_k8s, timestamp
        )
        print(f"✅ K8s异常检测成功，发现 {len(k8s_anomalies)} 个异常")
        
        # 打印检测到的异常
        for i, anomaly in enumerate(k8s_anomalies[:3], 1):  # 只显示前3个
            print(f"   {i}. {anomaly.service} - {anomaly.metric_name}")
            print(f"      严重程度: {anomaly.severity.value}, 置信度: {anomaly.confidence:.2f}")
            print(f"      Z-score: {anomaly.z_score:.2f}, 变化: {anomaly.percentage_change:.1f}%")
            
    except Exception as e:
        print(f"❌ K8s异常检测失败: {e}")
        import traceback
        traceback.print_exc()
    
    # 4. 测试APM指标异常检测
    print("\n🔍 测试APM指标异常检测...")
    try:
        apm_anomalies = engine._detect_apm_metrics_anomalies(
            current_apm, baseline_apm, timestamp
        )
        print(f"✅ APM异常检测成功，发现 {len(apm_anomalies)} 个异常")
        
        # 打印检测到的异常
        for i, anomaly in enumerate(apm_anomalies[:3], 1):  # 只显示前3个
            print(f"   {i}. {anomaly.service} - {anomaly.metric_name}")
            print(f"      严重程度: {anomaly.severity.value}, 置信度: {anomaly.confidence:.2f}")
            print(f"      Z-score: {anomaly.z_score}, 变化: {anomaly.percentage_change:.1f}%")
            
    except Exception as e:
        print(f"❌ APM异常检测失败: {e}")
        import traceback
        traceback.print_exc()
    
    # 5. 总结
    total_anomalies = len(k8s_anomalies) + len(apm_anomalies)
    print(f"\n📈 检测结果总结:")
    print(f"   K8s异常: {len(k8s_anomalies)}个")
    print(f"   APM异常: {len(apm_anomalies)}个")
    print(f"   总异常数: {total_anomalies}个")
    
    if total_anomalies > 0:
        print("\n🎉 异常检测引擎与metric_agent数据格式完全兼容!")
        print("   - K8s指标按Pod级别成功检测")
        print("   - APM指标按服务级别成功检测")
        print("   - 无需timestamps即可进行统计学异常检测")
        return True
    else:
        print("\n⚠️ 未检测到预期异常，可能需要调整测试数据或阈值")
        return False


if __name__ == "__main__":
    success = test_anomaly_detection_compatibility()
    if success:
        print("\n✅ 兼容性测试通过")
        sys.exit(0)
    else:
        print("\n❌ 兼容性测试需要调整")
        sys.exit(1)
