#!/usr/bin/env python
"""
LogAgent最小化调试测试
位置: test/agents/test_log_agent.py
用于调试和验证LogAgent的MCP数据获取功能
"""

import sys
import os
import logging
from datetime import datetime

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(project_root)

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

def test_log_agent():
    """测试LogAgent的数据获取功能"""
    
    print("📝 LogAgent最小化测试")
    print("=" * 50)
    
    try:
        # 1. 导入必要的模块
        print("📦 导入模块...")
        from src.agents.log_agent import MinimalLogAgent
        from src.utils.evidence_chain import EvidenceChain
        print("   ✅ 模块导入成功")
        
        # 2. 创建LogAgent实例
        print("\n🔧 初始化LogAgent...")
        agent = MinimalLogAgent(debug=True)
        print("   ✅ LogAgent初始化成功")
        
        # 3. 准备测试数据
        print("\n📅 准备测试时间范围...")
        # 使用真实问题的时间范围
        test_cases = [
            ("问题004", "2025-08-28 20:45:02", "2025-08-28 20:50:02"),
            ("问题005", "2025-08-28 16:14:30", "2025-08-28 16:19:30"),
            ("问题006", "2025-08-28 16:56:20", "2025-08-28 17:01:20"),
        ]
        
        for case_name, start_str, end_str in test_cases:
            print(f"\n🎯 测试 {case_name}")
            print(f"   时间: {start_str} ~ {end_str}")
            
            # 解析时间
            start_time = datetime.strptime(start_str, "%Y-%m-%d %H:%M:%S")
            end_time = datetime.strptime(end_str, "%Y-%m-%d %H:%M:%S")
            
            # 验证时间戳
            start_ts = int(start_time.timestamp())
            end_ts = int(end_time.timestamp())
            print(f"   📅 测试时间戳: {start_ts} ~ {end_ts}")
            print(f"   📅 测试时长: {end_ts - start_ts}秒 ({(end_ts - start_ts)/60:.1f}分钟)")
            print(f"   🔧 测试调用: LogAgent.analyze(EvidenceChain({start_time}, {end_time}))")
            print(f"   📋 预期内部调用:")
            print(f"      1. _fetch_mcp_log_data() - 获取指定时间范围的日志")
            print(f"      2. mcp_client.get_logs({start_ts}, {end_ts}) - MCP日志查询")
            print(f"      3. _analyze_logs() - 分析日志内容和服务分布")
            # 4. 创建EvidenceChain
            evidence_chain = EvidenceChain(start_time, end_time)
            
            # 5. 调用analyze方法
            print(f"   🔍 调用LogAgent.analyze()...")
            
            try:
                import time
                analysis_start = time.time()
                result = agent.analyze(evidence_chain)
                analysis_duration = time.time() - analysis_start
                
                print(f"   ✅ LogAgent分析完成!")
                print(f"   ⏱️  LogAgent分析执行时间: {analysis_duration:.2f}秒")
                print(f"   📝 LogAgent日志数量: {result.get('summary', {}).get('total_logs', 0)}")
                print(f"   📊 LogAgent服务数量: {len(result.get('services', 0))}")            
                print(f"   🔑 LogAgent结果字段: {list(result.get('sample_logs',[{}])[0].keys())}")
                
                # 打印详细统计信息（如果有的话）
                if 'summary' in result:
                    summary = result['summary']
                    print(f"   📋 LogAgent详细统计:")
                    if isinstance(summary, dict):
                        for key, value in summary.items():
                            if isinstance(value, (int, float, str)):
                                print(f"      {key}: {value}")
                            elif key == 'service_distribution' and isinstance(value, dict):
                                total_services = len(value)
                                print(f"      service_distribution: {total_services}个服务")
                
                # 显示证据链
                evidence_summary = evidence_chain.get_evidence_summary()
                print(f"   🔗 证据链条目: {evidence_summary.get('total_evidence', 0)}")
                print(f"   🔗 证据类型: {list(evidence_summary.get('types', {}).keys())}")
                print(f"   🔗 平均置信度: {evidence_summary.get('confidence_avg', 0.0):.2f}")
                
                # 显示服务分布
                if 'summary' in result and 'service_distribution' in result:
                    service_dist = result['summary'].get('service_distribution', {})
                    if service_dist:
                        print(f"   📊 服务分布:")
                        for service, count in list(service_dist.items())[:5]:
                            print(f"      {service}: {count}条日志")
                
            except Exception as e:
                print(f"   ❌ analyze()方法调用失败: {e}")
                import traceback
                traceback.print_exc()
        
    except ImportError as e:
        print(f"❌ 模块导入失败: {e}")
        print("请检查项目路径和依赖")
        
    except Exception as e:
        print(f"❌ 测试执行失败: {e}")
        import traceback
        traceback.print_exc()


def test_individual_methods():
    """测试LogAgent的个别方法（用于更详细的调试）"""
    
    print("\n" + "=" * 50)
    print("🔬 详细方法测试")
    print("=" * 50)
    
    try:
        from src.agents.log_agent import MinimalLogAgent
        
        agent = MinimalLogAgent(debug=True)
        
        # 测试日志获取
        print("\n📝 测试日志数据获取...")
        try:
            start_time_str = "2025-08-28 20:45:02"
            end_time_str = "2025-08-28 20:50:02"
            start_time = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
            end_time = datetime.strptime(end_time_str, "%Y-%m-%d %H:%M:%S")
            
            start_ts = int(start_time.timestamp())
            end_ts = int(end_time.timestamp())
            
            print(f"   📅 LogAgent查询时间范围: {start_time_str} ~ {end_time_str}")
            print(f"   📅 LogAgent查询时间戳: {start_ts} ~ {end_ts}")
            print(f"   📅 LogAgent查询时长: {end_ts - start_ts}秒 ({(end_ts - start_ts)/60:.1f}分钟)")
            print(f"   🔧 调用方法: agent._fetch_mcp_log_data(start_time, end_time)")
            print(f"   📋 内部调用: mcp_client.get_logs({start_ts}, {end_ts})")
            
            import time
            query_start = time.time()
            log_data = agent._fetch_mcp_log_data(start_time, end_time)
            query_duration = time.time() - query_start
            
            print(f"   ⏱️  LogAgent查询执行时间: {query_duration:.2f}秒")
            print(f"   📊 LogAgent查询结果类型: {type(log_data)}")
            print(f"   📝 LogAgent日志数量: {len(log_data)}")
            
            if log_data:
                print(f"   ✅ LogAgent日志获取完成")
                first_log = log_data[0]
                print(f"   🔑 LogAgent首条日志字段: {list(first_log.keys()) if isinstance(first_log, dict) else '无字段'}")
                
                if isinstance(first_log, dict):
                    # 打印服务分布统计
                    services = set()
                    for log in log_data[:10]:  # 只检查前10条
                        if isinstance(log, dict) and 'service_name' in log:
                            services.add(log['service_name'])
                    if services:
                        print(f"   📊 LogAgent检测到服务: {sorted(services)}")
                    
                    # 打印样本数据（匹配实际数据结构）
                    sample_fields = ['service_name', 'log_type', 'pod_name', 'host', 'ip', 'workload_name', 'namespace']
                    print(f"   📋 LogAgent样本数据:")
                    for field in sample_fields:
                        if field in first_log:
                            value = str(first_log[field])[:50] + "..." if len(str(first_log[field])) > 50 else str(first_log[field])
                            print(f"      {field}: {value}")
                    
                    # 如果有properties字段，显示其长度（因为它是一个很长的JSON字符串）
                    if 'properties' in first_log:
                        props_len = len(str(first_log['properties']))
                        print(f"      properties: <JSON字符串, 长度: {props_len} 字符>")
            else:
                print(f"   ⚠️  LogAgent未获取到日志数据")
                
        except Exception as e:
            print(f"   ❌ LogAgent日志获取失败: {e}")
            import traceback
            traceback.print_exc()
        
    except Exception as e:
        print(f"❌ 详细测试失败: {e}")


def test_mcp_connection():
    """测试MCP连接基础功能"""
    
    print("\n" + "=" * 50)
    print("🔌 MCP连接测试")
    print("=" * 50)
    
    try:
        from src.mcp.minimal_mcp_client import MinimalMCPClient
        
        print("🔗 创建MCP客户端...")
        client = MinimalMCPClient(debug=True)
        
        print("🔗 测试连接初始化...")
        if client._initialize_connection():
            print("   ✅ MCP连接成功")
            
            # 测试日志获取
            print("📝 测试日志获取...")
            try:
                # 详细打印查询参数
                start_time_str = "2025-08-28 20:45:02"
                end_time_str = "2025-08-28 20:50:02"
                start_ts = int(datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S").timestamp())
                end_ts = int(datetime.strptime(end_time_str, "%Y-%m-%d %H:%M:%S").timestamp())
                
                print(f"   📅 查询时间范围: {start_time_str} ~ {end_time_str}")
                print(f"   📅 查询时间戳: {start_ts} ~ {end_ts}")
                print(f"   📅 查询时长: {end_ts - start_ts}秒 ({(end_ts - start_ts)/60:.1f}分钟)")
                print(f"   🔧 调用方法: client.get_logs({start_ts}, {end_ts})")
                
                import time
                query_start = time.time()
                logs = client.get_logs(start_ts, end_ts)
                query_duration = time.time() - query_start
                
                print(f"   ⏱️  查询执行时间: {query_duration:.2f}秒")
                print(f"   📊 查询结果类型: {type(logs)}")
                
                if logs:
                    print("   ✅ 日志获取成功")
                    print(f"   📝 日志数量: {len(logs)}")
                    if logs:
                        first_log = logs[0]
                        print(f"   🔑 首条日志字段: {list(first_log.keys()) if isinstance(first_log, dict) else '非字典格式'}")
                        if isinstance(first_log, dict):
                            # 打印一些关键字段的值（匹配实际数据结构）
                            sample_fields = ['service_name', 'log_type', 'pod_name', 'host', 'ip', 'cluster_id', 'workload_name', 'namespace']
                            print(f"   📋 样本数据:")
                            for field in sample_fields:
                                if field in first_log:
                                    value = str(first_log[field])[:50] + "..." if len(str(first_log[field])) > 50 else str(first_log[field])
                                    print(f"      {field}: {value}")
                            
                            # 显示服务分布统计
                            services = set()
                            for log in logs[:10]:  # 只检查前10条
                                if isinstance(log, dict) and 'service_name' in log:
                                    services.add(log['service_name'])
                            if services:
                                print(f"   📊 MCP检测到服务: {sorted(services)}")
                else:
                    print("   ⚠️  日志获取返回空结果")
                    
            except Exception as e:
                print(f"   ❌ 日志获取失败: {e}")
                import traceback
                traceback.print_exc()
                
        else:
            print("   ❌ MCP连接失败")
            
    except Exception as e:
        print(f"❌ MCP连接测试失败: {e}")


if __name__ == "__main__":
    print(f"🚀 开始LogAgent调试测试")
    print(f"📁 测试位置: test/agents/test_log_agent.py")
    print(f"📁 项目根目录: {project_root}")
    
    # 运行所有测试
    test_mcp_connection()
    test_individual_methods() 
    test_log_agent()
    
    print("\n🎉 测试完成！")
    print("💡 提示：如果看到错误，请检查：")
    print("   1. MCP服务器是否可访问")
    print("   2. 日志配置是否正确")
    print("   3. 时间范围是否有数据")
    print("   4. 查询参数是否正确")
