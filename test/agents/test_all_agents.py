#!/usr/bin/env python
"""
综合Agent测试脚本
位置: test/agents/test_all_agents.py
同时测试MetricAgent、LogAgent和TraceAgent的MCP数据获取功能
"""

import sys
import os
import logging
from datetime import datetime
import time

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(project_root)

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def test_all_agents():
    """综合测试所有Agent"""
    
    print("🚀 综合Agent测试")
    print("=" * 80)
    print(f"📁 项目根目录: {project_root}")
    print(f"⏰ 测试开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 测试用例
    test_cases = [
        ("问题004", "2025-08-28 20:45:02", "2025-08-28 20:50:02"),
        ("问题005", "2025-08-28 16:14:30", "2025-08-28 16:19:30"),
    ]
    
    results = {
        'metric_agent': [],
        'log_agent': [],
        'trace_agent': []
    }
    
    try:
        # 导入所有Agent
        print("\n📦 导入Agent模块...")
        from src.agents.metric_agent import MinimalMetricAgent
        from src.agents.log_agent import MinimalLogAgent
        from src.agents.trace_agent import MinimalTraceAgent
        from src.utils.evidence_chain import EvidenceChain
        print("   ✅ 所有模块导入成功")
        
        # 初始化所有Agent
        print("\n🔧 初始化所有Agent...")
        metric_agent = MinimalMetricAgent(debug=True)
        print("   ✅ MetricAgent初始化成功")
        
        log_agent = MinimalLogAgent(debug=True)
        print("   ✅ LogAgent初始化成功")
        
        trace_agent = MinimalTraceAgent(debug=True)
        print("   ✅ TraceAgent初始化成功")
        
        # 测试所有用例
        for case_name, start_str, end_str in test_cases:
            print(f"\n🎯 测试用例: {case_name}")
            print(f"   📅 时间范围: {start_str} ~ {end_str}")
            print("=" * 80)
            
            # 解析时间
            start_time = datetime.strptime(start_str, "%Y-%m-%d %H:%M:%S")
            end_time = datetime.strptime(end_str, "%Y-%m-%d %H:%M:%S")
            
            # 测试每个Agent
            agents = [
                ('MetricAgent', metric_agent, 'metric_agent'),
                ('LogAgent', log_agent, 'log_agent'),
                ('TraceAgent', trace_agent, 'trace_agent')
            ]
            
            for agent_name, agent, result_key in agents:
                print(f"\n📊 测试 {agent_name}...")
                test_start = time.time()
                
                try:
                    # 创建独立的证据链
                    evidence_chain = EvidenceChain(start_time, end_time)
                    
                    # 调用analyze方法
                    result = agent.analyze(evidence_chain)
                    test_duration = time.time() - test_start
                    
                    # 记录结果
                    test_result = {
                        'case': case_name,
                        'success': True,
                        'duration': test_duration,
                        'data': result,
                        'evidence_count': len(evidence_chain.evidence),
                        'error': None
                    }
                    results[result_key].append(test_result)
                    
                    # 打印结果摘要
                    print(f"   ✅ {agent_name} 测试成功")
                    print(f"   ⏱️  执行时间: {test_duration:.2f}秒")
                    print(f"   🔗 证据条目: {len(evidence_chain.evidence)}")
                    
                    # Agent特定的结果展示
                    if agent_name == 'MetricAgent':
                        print(f"   📊 K8s指标: {result.get('k8s_metrics_count', 0)}")
                        print(f"   📊 APM指标: {result.get('apm_metrics_count', 0)}")
                        print(f"   📊 监控服务: {result.get('services_monitored', 0)}")
                    elif agent_name == 'LogAgent':
                        print(f"   📝 日志数量: {result.get('log_count', 0)}")
                        print(f"   📊 服务数量: {result.get('services_monitored', 0)}")
                        print(f"   📈 置信度: {result.get('confidence', 0.0):.2f}")
                    elif agent_name == 'TraceAgent':
                        print(f"   🔗 Span数量: {result.get('span_count', 0)}")
                        print(f"   📊 服务数量: {len(result.get('services', []))}")
                        print(f"   ⚡ 高延迟: {result.get('high_latency_count', 0)}")
                        print(f"   ⏱️  平均延迟: {result.get('avg_duration_ms', 0.0):.2f}ms")
                    
                except Exception as e:
                    test_duration = time.time() - test_start
                    
                    # 记录失败结果
                    test_result = {
                        'case': case_name,
                        'success': False,
                        'duration': test_duration,
                        'data': None,
                        'evidence_count': 0,
                        'error': str(e)
                    }
                    results[result_key].append(test_result)
                    
                    print(f"   ❌ {agent_name} 测试失败")
                    print(f"   ⏱️  执行时间: {test_duration:.2f}秒")
                    print(f"   🔥 错误信息: {str(e)[:100]}...")
        
        # 生成综合报告
        print("\n" + "=" * 80)
        print("📊 综合测试报告")
        print("=" * 80)
        
        total_tests = sum(len(results[key]) for key in results)
        successful_tests = sum(1 for key in results for test in results[key] if test['success'])
        
        print(f"📋 **总体统计**:")
        print(f"   总测试数: {total_tests}")
        print(f"   成功测试: {successful_tests}")
        print(f"   成功率: {successful_tests/total_tests*100:.1f}%")
        
        print(f"\n📊 **各Agent表现**:")
        
        for agent_name, result_key in [('MetricAgent', 'metric_agent'), ('LogAgent', 'log_agent'), ('TraceAgent', 'trace_agent')]:
            agent_results = results[result_key]
            if agent_results:
                successes = sum(1 for r in agent_results if r['success'])
                avg_duration = sum(r['duration'] for r in agent_results) / len(agent_results)
                avg_evidence = sum(r['evidence_count'] for r in agent_results if r['success']) / max(successes, 1)
                
                print(f"   📊 {agent_name}:")
                print(f"      成功率: {successes}/{len(agent_results)} ({successes/len(agent_results)*100:.1f}%)")
                print(f"      平均执行时间: {avg_duration:.2f}秒")
                print(f"      平均证据条目: {avg_evidence:.1f}")
                
                # 显示失败的测试
                failures = [r for r in agent_results if not r['success']]
                if failures:
                    print(f"      失败用例: {[f['case'] for f in failures]}")
                    for failure in failures:
                        print(f"         {failure['case']}: {failure['error'][:50]}...")
        
        # 保存详细报告
        report_filename = f"comprehensive_agent_test_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        report_path = os.path.join(project_root, "test", "reports", report_filename)
        
        import json
        os.makedirs(os.path.dirname(report_path), exist_ok=True)
        with open(report_path, 'w', encoding='utf-8') as f:
            json.dump({
                'test_metadata': {
                    'timestamp': datetime.now().isoformat(),
                    'project_root': project_root,
                    'test_cases': test_cases,
                    'total_tests': total_tests,
                    'successful_tests': successful_tests,
                    'success_rate': successful_tests/total_tests if total_tests > 0 else 0
                },
                'results': results
            }, f, ensure_ascii=False, indent=2)
        
        print(f"\n💾 详细报告已保存: {report_path}")
        
        # 结论
        print(f"\n🎯 **测试结论**:")
        if successful_tests/total_tests >= 0.8:
            print("✅ 综合测试通过！大部分Agent工作正常。")
        elif successful_tests/total_tests >= 0.5:
            print("⚠️ 部分Agent存在问题，需要进一步调试。")
        else:
            print("❌ 严重问题：大多数Agent无法正常工作。")
            print("💡 建议：检查MCP连接和参数配置。")
        
        return successful_tests/total_tests if total_tests > 0 else 0
        
    except ImportError as e:
        print(f"❌ 模块导入失败: {e}")
        return 0
        
    except Exception as e:
        print(f"❌ 综合测试失败: {e}")
        import traceback
        traceback.print_exc()
        return 0


if __name__ == "__main__":
    print("🚀 开始综合Agent测试")
    
    success_rate = test_all_agents()
    
    print(f"\n🏁 测试结束")
    print(f"📊 最终成功率: {success_rate*100:.1f}%")
    
    if success_rate >= 0.8:
        print("🎉 恭喜！Agent系统基本正常工作")
        sys.exit(0)
    else:
        print("💡 需要进一步调试和修复")
        sys.exit(1)
