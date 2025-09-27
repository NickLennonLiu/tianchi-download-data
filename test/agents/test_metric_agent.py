#!/usr/bin/env python
"""
MetricAgent最小化调试测试
位置: test/agents/test_metric_agent.py
用于调试和验证MetricAgent的MCP数据获取功能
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

def test_metric_agent():
    """测试MetricAgent的数据获取功能"""
    
    print("🧪 MetricAgent最小化测试")
    print("=" * 50)
    
    try:
        # 1. 导入必要的模块
        print("📦 导入模块...")
        from src.agents.metric_agent import MinimalMetricAgent
        from src.utils.evidence_chain import EvidenceChain
        print("   ✅ 模块导入成功")
        
        # 2. 创建MetricAgent实例
        print("\n🔧 初始化MetricAgent...")
        agent = MinimalMetricAgent(debug=True)
        print("   ✅ MetricAgent初始化成功")
        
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
            print(f"   时间戳: {start_ts} ~ {end_ts}")
            print(f"   时长: {end_ts - start_ts}秒 ({(end_ts - start_ts)/60:.1f}分钟)")
            
            # 4. 创建EvidenceChain
            evidence_chain = EvidenceChain(start_time, end_time)
            
            # 5. 调用analyze方法
            print(f"   🔍 调用MetricAgent.analyze()...")
            
            try:
                result = agent.analyze(evidence_chain)
                
                print(f"   ✅ 分析完成!")
                print(f"   📊 K8s指标数量: {result.get('k8s_metrics_count', 0)}")
                print(f"   📊 APM指标数量: {result.get('apm_metrics_count', 0)}")
                print(f"   📊 监控服务数量: {result.get('services_monitored', 0)}")
                
                # 显示证据链
                evidence_summary = evidence_chain.get_evidence_summary()
                print(f"   🔗 证据链条目: {evidence_summary.get('total_evidence', 0)}")
                print(f"   🔗 证据类型: {list(evidence_summary.get('types', {}).keys())}")
                print(f"   🔗 平均置信度: {evidence_summary.get('confidence_avg', 0.0):.2f}")
                
                for i, evidence_item in enumerate(evidence_chain.evidence):
                    print(f"      {i+1}. {evidence_item.source} - {evidence_item.evidence_type}")
                    print(f"         置信度: {evidence_item.confidence:.2f}")
                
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
    """测试MetricAgent的个别方法（用于更详细的调试）"""
    
    print("\n" + "=" * 50)
    print("🔬 详细方法测试")
    print("=" * 50)
    
    try:
        from src.agents.metric_agent import MinimalMetricAgent
        
        agent = MinimalMetricAgent(debug=True)
        
        # 测试服务实体映射
        print("\n🗺️  测试服务实体映射...")
        try:
            mapping = agent._get_service_entity_mapping()
            print(f"   ✅ 获取到 {len(mapping)} 个服务映射")
            for service, entity_id in list(mapping.items())[:5]:  # 显示前5个
                print(f"      {service} -> {entity_id}")
            if len(mapping) > 5:
                print(f"      ... 还有 {len(mapping) - 5} 个")
                
        except Exception as e:
            print(f"   ❌ 服务实体映射失败: {e}")
        
        # 测试K8s指标获取
        print("\n📊 测试K8s指标获取...")
        try:
            start_time = datetime.strptime("2025-08-28 20:45:02", "%Y-%m-%d %H:%M:%S")
            end_time = datetime.strptime("2025-08-28 20:50:02", "%Y-%m-%d %H:%M:%S")
            
            k8s_metrics = agent._try_fetch_k8s_golden_metrics(start_time, end_time)
            print(f"   ✅ K8s指标获取完成")
            print(f"   📊 指标数量: {len(k8s_metrics)}")
            
            if k8s_metrics:
                print(f"   📊 指标类型: {list(k8s_metrics.keys())}")
                
        except Exception as e:
            print(f"   ❌ K8s指标获取失败: {e}")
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
            
            # 测试简单的工具调用
            print("🔧 测试工具调用...")
            try:
                # 测试一个简单的查询
                result = client.call_tool("sls_list_projects", {
                    "regionId": client.region_id,
                    "limit": 100
                })
                
                if result:
                    print("   ✅ 工具调用成功")
                    print(f"   📊 返回数据: {type(result)}")
                    if isinstance(result, dict):
                        print(f"   🔑 返回字段: {list(result.keys())}")
                        if 'content' in result:
                            print(f"   📄 内容项数: {len(result['content']) if isinstance(result['content'], list) else 'N/A'}")
                else:
                    print("   ⚠️  工具调用返回空结果")
                    
            except Exception as e:
                print(f"   ❌ 工具调用失败: {e}")
                
        else:
            print("   ❌ MCP连接失败")
            
    except Exception as e:
        print(f"❌ MCP连接测试失败: {e}")


if __name__ == "__main__":
    print(f"🚀 开始MetricAgent调试测试")
    print(f"📁 测试位置: test/agents/test_metric_agent.py")
    print(f"📁 项目根目录: {project_root}")
    
    # 运行所有测试
    test_mcp_connection()
    test_individual_methods() 
    test_metric_agent()
    
    print("\n🎉 测试完成！")
    print("💡 提示：如果看到错误，请检查：")
    print("   1. MCP服务器是否可访问")
    print("   2. 工作空间和区域ID配置是否正确")
    print("   3. 时间范围是否有数据")
    print("   4. 查询参数是否正确")
