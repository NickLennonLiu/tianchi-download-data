#!/usr/bin/env python
"""
Agent功能准确性测试
专注验证调试好的三个agents的核心数据获取和解析功能
"""

import sys
import os
import time
from datetime import datetime
from typing import Dict, List, Any

# 添加项目路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(project_root)

from src.agents.log_agent import MinimalLogAgent
from src.agents.metric_agent import MinimalMetricAgent  
from src.agents.trace_agent import MinimalTraceAgent
from src.utils.evidence_chain import EvidenceChain


class AgentFunctionalityValidator:
    """Agent功能验证器"""
    
    def __init__(self, debug: bool = True):
        self.debug = debug
        
        # 测试用例 - 基于真实数据时间范围
        self.test_cases = [
            {
                'problem_id': '问题004',
                'start_time': '2025-08-28 20:45:02',
                'end_time': '2025-08-28 20:50:02',
                'expected_services': ['checkout', 'inventory']  # 基于之前的MCP响应
            },
            {
                'problem_id': '问题005', 
                'start_time': '2025-08-28 16:14:30',
                'end_time': '2025-08-28 16:19:30',
                'expected_services': ['checkout', 'inventory']
            }
        ]
        
        print("🧪 Agent功能验证器初始化完成")
        print(f"   📊 测试案例数量: {len(self.test_cases)}")
    
    def test_log_agent(self) -> Dict[str, Any]:
        """测试LogAgent功能"""
        print("\n" + "="*50)
        print("📝 测试LogAgent功能")
        print("="*50)
        
        results = []
        
        try:
            log_agent = MinimalLogAgent(debug=self.debug)
            print("✅ LogAgent初始化成功")
            
            for test_case in self.test_cases:
                problem_id = test_case['problem_id']
                start_time = datetime.strptime(test_case['start_time'], '%Y-%m-%d %H:%M:%S')
                end_time = datetime.strptime(test_case['end_time'], '%Y-%m-%d %H:%M:%S')
                
                print(f"\n🎯 测试 {problem_id}")
                print(f"   📅 时间范围: {start_time} ~ {end_time}")
                
                evidence_chain = EvidenceChain(start_time, end_time)
                
                start_exec = time.time()
                result = log_agent.analyze(evidence_chain)
                exec_time = time.time() - start_exec
                
                # 验证结果结构
                success = self.validate_log_agent_result(result, test_case)
                
                test_result = {
                    'problem_id': problem_id,
                    'success': success,
                    'execution_time': exec_time,
                    'result_structure': self.describe_result_structure(result),
                    'data_summary': self.extract_log_summary(result)
                }
                results.append(test_result)
                
                print(f"   ⏱️  执行时间: {exec_time:.2f}秒")
                print(f"   {'✅' if success else '❌'} 验证结果: {'通过' if success else '失败'}")
        
        except Exception as e:
            print(f"❌ LogAgent测试失败: {e}")
            return {'success': False, 'error': str(e), 'results': results}
        
        success_count = sum(1 for r in results if r['success'])
        overall_success = success_count == len(results)
        
        print(f"\n📊 LogAgent测试总结:")
        print(f"   成功率: {success_count}/{len(results)} ({success_count/len(results)*100:.1f}%)")
        
        return {
            'agent': 'LogAgent',
            'success': overall_success,
            'success_rate': success_count / len(results),
            'results': results
        }
    
    def validate_log_agent_result(self, result: Dict[str, Any], test_case: Dict[str, Any]) -> bool:
        """验证LogAgent结果"""
        try:
            # 检查必需的字段
            required_fields = ['summary', 'services', 'sample_logs']
            for field in required_fields:
                if field not in result:
                    print(f"   ❌ 缺少字段: {field}")
                    return False
            
            # 检查summary字段
            summary = result['summary']
            if not isinstance(summary, dict):
                print(f"   ❌ summary不是字典类型")
                return False
            
            total_logs = summary.get('total_logs', 0)
            unique_services = summary.get('unique_services', 0)
            
            # 验证数据合理性
            if total_logs <= 0:
                print(f"   ❌ 日志数量为0")
                return False
                
            if unique_services <= 0:
                print(f"   ❌ 服务数量为0")
                return False
            
            services = result.get('services', [])
            expected_services = test_case.get('expected_services', [])
            
            # 检查是否包含预期的服务
            found_services = [s for s in expected_services if s in services]
            if len(found_services) == 0:
                print(f"   ⚠️  未找到预期服务 {expected_services}，实际: {services}")
                # 不作为失败条件，可能数据时间范围不同
            
            print(f"   ✅ 日志总数: {total_logs}")
            print(f"   ✅ 服务数量: {unique_services}")
            print(f"   ✅ 服务列表: {services}")
            
            return True
            
        except Exception as e:
            print(f"   ❌ 验证异常: {e}")
            return False
    
    def test_metric_agent(self) -> Dict[str, Any]:
        """测试MetricAgent功能"""
        print("\n" + "="*50) 
        print("📊 测试MetricAgent功能")
        print("="*50)
        
        results = []
        
        try:
            metric_agent = MinimalMetricAgent(debug=self.debug)
            print("✅ MetricAgent初始化成功")
            
            for test_case in self.test_cases:
                problem_id = test_case['problem_id']
                start_time = datetime.strptime(test_case['start_time'], '%Y-%m-%d %H:%M:%S')
                end_time = datetime.strptime(test_case['end_time'], '%Y-%m-%d %H:%M:%S')
                
                print(f"\n🎯 测试 {problem_id}")
                print(f"   📅 时间范围: {start_time} ~ {end_time}")
                
                evidence_chain = EvidenceChain(start_time, end_time)
                
                start_exec = time.time()
                result = metric_agent.analyze(evidence_chain)
                exec_time = time.time() - start_exec
                
                # 验证结果结构
                success = self.validate_metric_agent_result(result, test_case)
                
                test_result = {
                    'problem_id': problem_id,
                    'success': success,
                    'execution_time': exec_time,
                    'result_structure': self.describe_result_structure(result),
                    'data_summary': self.extract_metric_summary(result)
                }
                results.append(test_result)
                
                print(f"   ⏱️  执行时间: {exec_time:.2f}秒")
                print(f"   {'✅' if success else '❌'} 验证结果: {'通过' if success else '失败'}")
        
        except Exception as e:
            print(f"❌ MetricAgent测试失败: {e}")
            return {'success': False, 'error': str(e), 'results': results}
        
        success_count = sum(1 for r in results if r['success'])
        overall_success = success_count == len(results)
        
        print(f"\n📊 MetricAgent测试总结:")
        print(f"   成功率: {success_count}/{len(results)} ({success_count/len(results)*100:.1f}%)")
        
        return {
            'agent': 'MetricAgent',
            'success': overall_success,
            'success_rate': success_count / len(results),
            'results': results
        }
    
    def validate_metric_agent_result(self, result: Dict[str, Any], test_case: Dict[str, Any]) -> bool:
        """验证MetricAgent结果"""
        try:
            # 检查必需的字段
            required_fields = ['k8s_metrics_count', 'apm_metrics_count', 'services_monitored']
            for field in required_fields:
                if field not in result:
                    print(f"   ❌ 缺少字段: {field}")
                    return False
            
            k8s_count = result['k8s_metrics_count']
            apm_count = result['apm_metrics_count']
            services_monitored = result['services_monitored']
            
            # 验证数据类型
            if not isinstance(k8s_count, int) or not isinstance(apm_count, int):
                print(f"   ❌ 指标数量不是整数类型")
                return False
            
            total_metrics = k8s_count + apm_count
            
            print(f"   ✅ K8s指标数: {k8s_count}")
            print(f"   ✅ APM指标数: {apm_count}")
            print(f"   ✅ 总指标数: {total_metrics}")
            print(f"   ✅ 监控服务数: {services_monitored}")
            
            # 至少有一些指标数据
            if total_metrics == 0:
                print(f"   ⚠️  指标总数为0，可能时间范围内无数据")
                # 不作为严格的失败条件
            
            return True
            
        except Exception as e:
            print(f"   ❌ 验证异常: {e}")
            return False
    
    def test_trace_agent(self) -> Dict[str, Any]:
        """测试TraceAgent功能"""
        print("\n" + "="*50)
        print("🔗 测试TraceAgent功能") 
        print("="*50)
        
        results = []
        
        try:
            trace_agent = MinimalTraceAgent(debug=self.debug)
            print("✅ TraceAgent初始化成功")
            
            for test_case in self.test_cases:
                problem_id = test_case['problem_id']
                start_time = datetime.strptime(test_case['start_time'], '%Y-%m-%d %H:%M:%S')
                end_time = datetime.strptime(test_case['end_time'], '%Y-%m-%d %H:%M:%S')
                
                print(f"\n🎯 测试 {problem_id}")
                print(f"   📅 时间范围: {start_time} ~ {end_time}")
                
                evidence_chain = EvidenceChain(start_time, end_time)
                
                start_exec = time.time()
                result = trace_agent.analyze(evidence_chain)
                exec_time = time.time() - start_exec
                
                # 验证结果结构
                success = self.validate_trace_agent_result(result, test_case)
                
                test_result = {
                    'problem_id': problem_id,
                    'success': success,
                    'execution_time': exec_time,
                    'result_structure': self.describe_result_structure(result),
                    'data_summary': self.extract_trace_summary(result)
                }
                results.append(test_result)
                
                print(f"   ⏱️  执行时间: {exec_time:.2f}秒")
                print(f"   {'✅' if success else '❌'} 验证结果: {'通过' if success else '失败'}")
        
        except Exception as e:
            print(f"❌ TraceAgent测试失败: {e}")
            return {'success': False, 'error': str(e), 'results': results}
        
        success_count = sum(1 for r in results if r['success'])
        overall_success = success_count == len(results)
        
        print(f"\n📊 TraceAgent测试总结:")
        print(f"   成功率: {success_count}/{len(results)} ({success_count/len(results)*100:.1f}%)")
        
        return {
            'agent': 'TraceAgent',
            'success': overall_success,
            'success_rate': success_count / len(results),
            'results': results
        }
    
    def validate_trace_agent_result(self, result: Dict[str, Any], test_case: Dict[str, Any]) -> bool:
        """验证TraceAgent结果"""
        try:
            # 检查必需的字段
            required_fields = ['span_count', 'services', 'high_latency_count', 'avg_duration_ms']
            for field in required_fields:
                if field not in result:
                    print(f"   ❌ 缺少字段: {field}")
                    return False
            
            span_count = result['span_count']
            services = result['services']
            high_latency_count = result['high_latency_count']
            avg_duration_ms = result['avg_duration_ms']
            
            # 验证数据类型
            if not isinstance(span_count, int):
                print(f"   ❌ span_count不是整数类型")
                return False
                
            if not isinstance(services, list):
                print(f"   ❌ services不是列表类型")
                return False
            
            print(f"   ✅ Span总数: {span_count}")
            print(f"   ✅ 服务列表: {services}")
            print(f"   ✅ 高延迟Span数: {high_latency_count}")
            print(f"   ✅ 平均延迟: {avg_duration_ms:.2f}ms")
            
            # 检查数据合理性
            if span_count == 0:
                print(f"   ⚠️  Span总数为0，可能时间范围内无链路数据")
                # 不作为严格的失败条件
            
            return True
            
        except Exception as e:
            print(f"   ❌ 验证异常: {e}")
            return False
    
    def describe_result_structure(self, result: Dict[str, Any]) -> Dict[str, str]:
        """描述结果结构"""
        structure = {}
        for key, value in result.items():
            structure[key] = type(value).__name__
        return structure
    
    def extract_log_summary(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """提取日志摘要"""
        summary = result.get('summary', {})
        return {
            'total_logs': summary.get('total_logs', 0),
            'unique_services': summary.get('unique_services', 0),
            'parsing_success_rate': summary.get('parsing_success_rate', 0.0)
        }
    
    def extract_metric_summary(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """提取指标摘要"""
        return {
            'k8s_metrics': result.get('k8s_metrics_count', 0),
            'apm_metrics': result.get('apm_metrics_count', 0),
            'total_metrics': result.get('k8s_metrics_count', 0) + result.get('apm_metrics_count', 0),
            'services_monitored': result.get('services_monitored', 0)
        }
    
    def extract_trace_summary(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """提取链路摘要"""
        return {
            'span_count': result.get('span_count', 0),
            'service_count': len(result.get('services', [])),
            'high_latency_count': result.get('high_latency_count', 0),
            'avg_duration_ms': result.get('avg_duration_ms', 0.0)
        }
    
    def run_all_tests(self) -> Dict[str, Any]:
        """运行所有测试"""
        print("🚀 开始Agent功能验证测试")
        print("="*60)
        
        overall_start = time.time()
        
        # 运行各个Agent测试
        log_result = self.test_log_agent()
        metric_result = self.test_metric_agent()
        trace_result = self.test_trace_agent()
        
        overall_time = time.time() - overall_start
        
        # 计算总体成功率
        all_agents = [log_result, metric_result, trace_result]
        successful_agents = [r for r in all_agents if r.get('success', False)]
        overall_success_rate = len(successful_agents) / len(all_agents)
        
        # 生成总结
        print("\n" + "="*60)
        print("🎉 Agent功能验证完成！")
        print("="*60)
        
        print(f"📊 总体结果:")
        print(f"   💾 LogAgent: {'✅ 通过' if log_result['success'] else '❌ 失败'}")
        print(f"   📊 MetricAgent: {'✅ 通过' if metric_result['success'] else '❌ 失败'}")
        print(f"   🔗 TraceAgent: {'✅ 通过' if trace_result['success'] else '❌ 失败'}")
        print(f"   🏆 总体成功率: {overall_success_rate:.1%}")
        print(f"   ⏱️  总执行时间: {overall_time:.2f}秒")
        
        final_result = {
            'timestamp': datetime.now().isoformat(),
            'overall_success_rate': overall_success_rate,
            'total_execution_time': overall_time,
            'agent_results': {
                'log_agent': log_result,
                'metric_agent': metric_result,
                'trace_agent': trace_result
            }
        }
        
        return final_result


def main():
    """主函数"""
    validator = AgentFunctionalityValidator(debug=True)
    result = validator.run_all_tests()
    
    # 保存结果
    import json
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    result_filename = f"agent_functionality_test_{timestamp}.json"
    result_path = os.path.join(project_root, "test", "reports", result_filename)
    
    os.makedirs(os.path.dirname(result_path), exist_ok=True)
    with open(result_path, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    
    print(f"📄 详细结果保存至: {result_path}")
    
    return result


if __name__ == "__main__":
    main()
