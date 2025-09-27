#!/usr/bin/env python
"""
TraceAgent最小化调试测试
位置: test/agents/test_trace_agent.py
用于调试和验证TraceAgent的MCP数据获取功能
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

def test_trace_agent():
    """测试TraceAgent的数据获取功能"""
    
    print("🔗 TraceAgent最小化测试")
    print("=" * 50)
    
    try:
        # 1. 导入必要的模块
        print("📦 导入模块...")
        from src.agents.trace_agent import MinimalTraceAgent
        from src.utils.evidence_chain import EvidenceChain
        print("   ✅ 模块导入成功")
        
        # 2. 创建TraceAgent实例
        print("\n🔧 初始化TraceAgent...")
        agent = MinimalTraceAgent(debug=True)
        print("   ✅ TraceAgent初始化成功")
        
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
            print(f"   🔧 测试调用: TraceAgent.analyze(EvidenceChain({start_time}, {end_time}))")
            print(f"   📋 预期内部调用:")
            print(f"      1. umodel_search_traces() - 搜索符合时间范围的TraceID")
            print(f"      2. umodel_get_traces() - 获取每个TraceID的详细Span")
            print(f"      3. analyze_high_latency_spans() - 分析高延迟Span")
            
            # 4. 创建EvidenceChain
            evidence_chain = EvidenceChain(start_time, end_time)
            
            # 5. 调用analyze方法
            print(f"   🔍 调用TraceAgent.analyze()...")
            
            try:
                import time
                analysis_start = time.time()
                result = agent.analyze(evidence_chain)
                analysis_duration = time.time() - analysis_start
                
                print(f"   ✅ TraceAgent分析完成!")
                print(f"   ⏱️  TraceAgent分析执行时间: {analysis_duration:.2f}秒")
                print(f"   🔗 TraceAgent Span数量: {result.get('span_count', 0)}")
                print(f"   📊 TraceAgent服务数量: {len(result.get('services', []))}")
                print(f"   ⚡ TraceAgent高延迟数量: {result.get('high_latency_count', 0)}")
                print(f"   ⏱️  TraceAgent平均延迟: {result.get('avg_duration_ms', 0.0):.2f}ms")
                print(f"   📊 TraceAgent结果类型: {type(result)}")
                print(f"   🔑 TraceAgent结果字段: {list(result.keys())}")
                
                # 显示证据链
                evidence_summary = evidence_chain.get_evidence_summary()
                print(f"   🔗 证据链条目: {evidence_summary.get('total_evidence', 0)}")
                print(f"   🔗 证据类型: {list(evidence_summary.get('types', {}).keys())}")
                print(f"   🔗 平均置信度: {evidence_summary.get('confidence_avg', 0.0):.2f}")
                
                # 显示服务列表
                services = result.get('services', [])
                if services:
                    print(f"   📊 检测到的服务:")
                    for service in services[:5]:  # 显示前5个
                        print(f"      - {service}")
                    if len(services) > 5:
                        print(f"      ... 还有 {len(services) - 5} 个服务")
                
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
    """测试TraceAgent的个别方法（用于更详细的调试）"""
    
    print("\n" + "=" * 50)
    print("🔬 详细方法测试")
    print("=" * 50)
    
    try:
        from src.agents.trace_agent import MinimalTraceAgent
        
        agent = MinimalTraceAgent(debug=True)
        
        # 测试追踪数据获取
        print("\n🔗 测试追踪数据获取...")
        try:
            start_time_str = "2025-08-28 20:45:02"
            end_time_str = "2025-08-28 20:50:02"
            start_time = datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S")
            end_time = datetime.strptime(end_time_str, "%Y-%m-%d %H:%M:%S")
            
            start_ts = int(start_time.timestamp())
            end_ts = int(end_time.timestamp())
            
            print(f"   📅 TraceAgent查询时间范围: {start_time_str} ~ {end_time_str}")
            print(f"   📅 TraceAgent查询时间戳: {start_ts} ~ {end_ts}")
            print(f"   📅 TraceAgent查询时长: {end_ts - start_ts}秒 ({(end_ts - start_ts)/60:.1f}分钟)")
            print(f"   🔧 调用方法: agent._fetch_mcp_trace_data(start_time, end_time)")
            print(f"   📋 内部调用:")
            print(f"      1. umodel_search_traces() - 搜索TraceID")
            print(f"      2. umodel_get_traces() - 获取Span详情")
            
            import time
            query_start = time.time()
            trace_data = agent._fetch_mcp_trace_data(start_time, end_time)
            query_duration = time.time() - query_start
            
            print(f"   ⏱️  TraceAgent查询执行时间: {query_duration:.2f}秒")
            print(f"   📊 TraceAgent查询结果类型: {type(trace_data)}")
            print(f"   🔗 TraceAgent Span数量: {len(trace_data)}")
            if trace_data:
                print(f"   ✅ TraceAgent追踪数据获取完成")
                first_span = trace_data[0]
                print(f"   🔑 TraceAgent首个Span字段: {list(first_span.keys()) if isinstance(first_span, dict) else '无字段'}")
                
                # 分析服务分布
                services = set()
                trace_ids = set()
                durations = []
                for span in trace_data:
                    if isinstance(span, dict):
                        if 'service_name' in span:
                            services.add(span['service_name'])
                        if 'trace_id' in span:
                            trace_ids.add(span['trace_id'])
                        if 'duration_ms' in span:
                            durations.append(span['duration_ms'])
                
                print(f"   📊 TraceAgent涉及服务 ({len(services)}个): {sorted(services) if services else '无'}")
                print(f"   🔗 TraceAgent涉及TraceID ({len(trace_ids)}个): {list(trace_ids)[:3]}..." if len(trace_ids) > 3 else f"   🔗 TraceAgent涉及TraceID: {list(trace_ids)}")
                
                if durations:
                    avg_duration = sum(durations) / len(durations)
                    print(f"   ⏱️  TraceAgent平均Span延迟: {avg_duration:.2f}ms")
                    print(f"   ⏱️  TraceAgent最大Span延迟: {max(durations):.2f}ms")
                
                # 打印样本数据
                if isinstance(first_span, dict):
                    sample_fields = ['trace_id', 'span_id', 'service_name', 'operation_name', 'duration_ms']
                    print(f"   📋 TraceAgent样本数据:")
                    for field in sample_fields:
                        if field in first_span:
                            value = str(first_span[field])[:50] + "..." if len(str(first_span[field])) > 50 else str(first_span[field])
                            print(f"      {field}: {value}")
            else:
                print(f"   ⚠️  TraceAgent未获取到追踪数据")
                
        except Exception as e:
            print(f"   ❌ TraceAgent追踪数据获取失败: {e}")
            import traceback
            traceback.print_exc()
        
        # 测试高延迟分析
        print("\n⚡ 测试高延迟分析...")
        try:
            # 使用模拟数据测试高延迟分析逻辑
            mock_traces = [
                {'duration_ms': 100, 'service_name': 'service1'},
                {'duration_ms': 200, 'service_name': 'service2'},
                {'duration_ms': 500, 'service_name': 'service3'},
                {'duration_ms': 1000, 'service_name': 'service4'},
                {'duration_ms': 50, 'service_name': 'service5'},
            ]
            
            high_latency = agent.analyze_high_latency_spans(mock_traces, percentile_threshold=80)
            print(f"   ✅ 高延迟分析完成")
            print(f"   ⚡ 高延迟Span数量: {len(high_latency)}")
            
            for span in high_latency:
                print(f"      {span['service_name']}: {span['duration_ms']}ms")
                
        except Exception as e:
            print(f"   ❌ 高延迟分析失败: {e}")
        
    except Exception as e:
        print(f"❌ 详细测试失败: {e}")


def test_mcp_trace_tools():
    """测试MCP追踪工具（可能有问题的部分）"""
    
    print("\n" + "=" * 50)
    print("🔌 MCP追踪工具测试")
    print("=" * 50)
    
    try:
        from src.mcp.minimal_mcp_client import MinimalMCPClient
        
        print("🔗 创建MCP客户端...")
        client = MinimalMCPClient(debug=True)
        
        print("🔗 测试连接初始化...")
        if client._initialize_connection():
            print("   ✅ MCP连接成功")
            
            # 测试追踪搜索工具
            print("🔍 测试 umodel_search_traces 工具...")
            try:
                start_time_str = "2025-08-28 20:45:02"
                end_time_str = "2025-08-28 20:50:02"
                start_ts = int(datetime.strptime(start_time_str, "%Y-%m-%d %H:%M:%S").timestamp())
                end_ts = int(datetime.strptime(end_time_str, "%Y-%m-%d %H:%M:%S").timestamp())
                
                # 详细打印查询参数
                search_params = {
                    "domain": "apm",
                    "entity_set_name": "apm.service",
                    "trace_set_domain": "apm", 
                    "trace_set_name": "apm.trace.common",
                    "workspace": client.workspace,
                    "regionId": client.region_id,
                    "from_time": start_ts,
                    "to_time": end_ts,
                    "limit": 5
                }
                
                print(f"   📅 Trace搜索时间范围: {start_time_str} ~ {end_time_str}")
                print(f"   📅 Trace搜索时间戳: {start_ts} ~ {end_ts}")
                print(f"   📅 Trace搜索时长: {end_ts - start_ts}秒 ({(end_ts - start_ts)/60:.1f}分钟)")
                print(f"   🔧 工具名: umodel_search_traces")
                print(f"   📋 查询参数:")
                for key, value in search_params.items():
                    print(f"      {key}: {value}")
                
                import time
                query_start = time.time()
                search_result = client.call_tool("umodel_search_traces", search_params)
                query_duration = time.time() - query_start
                
                print(f"   ⏱️  Trace搜索执行时间: {query_duration:.2f}秒")
                
                print(f"   📊 搜索结果类型: {type(search_result)}")
                
                if isinstance(search_result, dict):
                    if 'error' in search_result:
                        print(f"   ❌ 搜索错误: {search_result['error']}")
                    elif search_result.get("isError", False):
                        print(f"   ❌ MCP报告错误: {search_result.get('message', '未知错误')}")
                    elif "content" in search_result:
                        print(f"   ✅ 搜索成功")
                        print(f"   🔑 Content项数: {len(search_result['content']) if isinstance(search_result['content'], list) else 'N/A'}")
                        
                        # 尝试解析trace IDs
                        content = search_result["content"]
                        trace_ids = []
                        for item in content:
                            if item.get("type") == "text":
                                try:
                                    import json
                                    data = json.loads(item.get("text", ""))
                                    if isinstance(data, dict) and 'data' in data:
                                        traces_list = data['data']
                                        if isinstance(traces_list, list):
                                            for trace_info in traces_list:
                                                if isinstance(trace_info, dict):
                                                    trace_id = trace_info.get('traceId')
                                                    if trace_id:
                                                        trace_ids.append(trace_id)
                                except json.JSONDecodeError:
                                    continue
                        
                        print(f"   🔗 解析到的TraceID数量: {len(trace_ids)}")
                        if trace_ids:
                            print(f"   📝 示例TraceID: {trace_ids[0][:16]}..." if trace_ids[0] else "无")
                    else:
                        print(f"   ⚠️  搜索返回未知格式")
                else:
                    print(f"   ✅ 搜索成功，返回数据: {search_result}")
                    
            except Exception as e:
                print(f"   ❌ 追踪搜索失败: {e}")
                
            # 测试追踪获取工具
            print("\n🔗 测试 umodel_get_traces 工具...")
            try:
                # 使用一个示例trace ID
                test_trace_id = "example_trace_id"  # 实际使用中会从搜索结果获取
                
                get_params = {
                    "domain": "apm",
                    "entity_set_name": "apm.service",
                    "trace_ids": test_trace_id,
                    "trace_set_domain": "apm",
                    "trace_set_name": "apm.trace.common", 
                    "workspace": client.workspace,
                    "regionId": client.region_id,
                    "from_time": start_ts,
                    "to_time": end_ts
                }
                
                print(f"   📅 Trace获取时间范围: {start_time_str} ~ {end_time_str}")
                print(f"   📅 Trace获取时间戳: {start_ts} ~ {end_ts}")
                print(f"   🔧 工具名: umodel_get_traces")
                print(f"   📋 查询参数:")
                for key, value in get_params.items():
                    print(f"      {key}: {value}")
                
                query_start = time.time()
                trace_result = client.call_tool("umodel_get_traces", get_params)
                query_duration = time.time() - query_start
                
                print(f"   ⏱️  Trace获取执行时间: {query_duration:.2f}秒")
                
                print(f"   📊 获取结果类型: {type(trace_result)}")
                
                if isinstance(trace_result, dict):
                    if 'error' in trace_result:
                        print(f"   ❌ 获取错误: {trace_result['error']}")
                    elif trace_result.get("isError", False):
                        print(f"   ❌ MCP报告错误: {trace_result.get('message', '未知错误')}")
                    elif "content" in trace_result:
                        print(f"   ✅ 获取成功")
                        print(f"   🔑 Content项数: {len(trace_result['content']) if isinstance(trace_result['content'], list) else 'N/A'}")
                    else:
                        print(f"   ⚠️  获取返回未知格式")
                else:
                    print(f"   ✅ 获取成功，返回数据: {trace_result}")
                    
            except Exception as e:
                print(f"   ❌ 追踪获取失败: {e}")
                
        else:
            print("   ❌ MCP连接失败")
            
    except Exception as e:
        print(f"❌ MCP追踪工具测试失败: {e}")


if __name__ == "__main__":
    print(f"🚀 开始TraceAgent调试测试")
    print(f"📁 测试位置: test/agents/test_trace_agent.py")
    print(f"📁 项目根目录: {project_root}")
    
    # 运行所有测试
    test_mcp_trace_tools()
    test_individual_methods() 
    test_trace_agent()
    
    print("\n🎉 测试完成！")
    print("💡 提示：如果看到错误，请检查：")
    print("   1. MCP服务器是否可访问")
    print("   2. 追踪工具参数是否正确")
    print("   3. 时间范围是否有数据")
    print("   4. TraceID格式是否正确")
    print("   5. 可能需要像MetricAgent一样修复参数问题")
