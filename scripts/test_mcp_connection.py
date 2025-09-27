#!/usr/bin/env python
"""
独立MCP连接测试脚本
用于诊断和验证MCP服务器连接问题
"""

import sys
import os
import time
import requests
import json

# 添加src目录到Python路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from src.mcp.minimal_mcp_client import MinimalMCPClient


def test_raw_http_connection():
    """测试原始HTTP连接"""
    print("\n🔧 测试原始HTTP连接...")
    
    server_url = "http://8.153.195.170:8080/mcp"
    headers = {
        "X-User-ID": "1819385687343877",
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream"
    }
    
    # 测试不同的超时设置
    timeouts = [5, 15, 30, 60]
    
    for timeout in timeouts:
        try:
            print(f"   🔄 尝试连接 (超时: {timeout}s)...")
            start_time = time.time()
            
            response = requests.options(
                server_url, 
                headers=headers, 
                timeout=timeout
            )
            
            elapsed = time.time() - start_time
            print(f"   ✅ 连接成功! 状态码: {response.status_code}, 耗时: {elapsed:.2f}s")
            print(f"   📋 响应头: {dict(list(response.headers.items())[:5])}")
            
            # 检查session ID
            session_id = response.headers.get('mcp-session-id')
            if session_id:
                print(f"   🎫 获得会话ID: {session_id[:16]}...")
                return True, session_id
            else:
                print(f"   ⚠️ 未找到mcp-session-id头")
                return False, None
                
        except requests.exceptions.ConnectTimeout:
            print(f"   ❌ 连接超时 ({timeout}s)")
        except requests.exceptions.ConnectionError as e:
            print(f"   ❌ 连接错误: {str(e)[:100]}...")
        except Exception as e:
            print(f"   ❌ 其他错误: {str(e)[:100]}...")
    
    return False, None


def test_mcp_client():
    """测试MinimalMCPClient"""
    print("\n🧪 测试MinimalMCPClient...")
    
    try:
        # 使用调试模式
        client = MinimalMCPClient(debug=True)
        
        print("   🔄 尝试初始化连接...")
        success = client.initialize_connection()
        
        if success:
            print("   ✅ MCP客户端初始化成功!")
            
            # 测试简单的日志查询
            print("   🔍 测试日志查询...")
            test_start = 1724857200  # 2024-08-28 20:00:00
            test_end = 1724857260    # 2024-08-28 20:01:00
            
            logs = client.get_logs(test_start, test_end)
            print(f"   📝 获取日志: {len(logs)}条")
            
            if logs:
                print(f"   📋 示例日志: {str(logs[0])[:100]}...")
            
            return True
        else:
            print("   ❌ MCP客户端初始化失败")
            return False
            
    except Exception as e:
        print(f"   ❌ MinimalMCPClient测试失败: {e}")
        return False


def test_network_diagnostics():
    """网络诊断测试"""
    print("\n🌐 网络诊断测试...")
    
    import socket
    import urllib3
    
    host = "8.153.195.170"
    port = 8080
    
    # 1. DNS解析测试
    try:
        ip_address = socket.gethostbyname(host)
        print(f"   ✅ DNS解析: {host} -> {ip_address}")
    except Exception as e:
        print(f"   ❌ DNS解析失败: {e}")
        return False
    
    # 2. TCP端口连接测试
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(10)
        result = sock.connect_ex((host, port))
        sock.close()
        
        if result == 0:
            print(f"   ✅ TCP端口{port}可达")
        else:
            print(f"   ❌ TCP端口{port}不可达 (错误代码: {result})")
            return False
    except Exception as e:
        print(f"   ❌ TCP连接测试失败: {e}")
        return False
    
    # 3. HTTP连通性测试 - 使用OPTIONS方法（MCP协议要求）
    try:
        url = f"http://{host}:{port}/mcp"
        headers = {
            'X-User-ID': '1819385687343877',
            'Content-Type': 'application/json',
            'Accept': 'application/json, text/event-stream'
        }
        
        response = requests.options(url, headers=headers, timeout=15)
        print(f"   ✅ HTTP连通性正常 - 状态码: {response.status_code}")
        
        # 检查MCP会话ID
        session_id = response.headers.get('mcp-session-id')
        if session_id:
            print(f"   🎫 MCP会话ID: {session_id[:16]}...")
        else:
            print(f"   ⚠️ 未找到MCP会话ID头")
        
        return True
            
    except Exception as e:
        print(f"   ❌ HTTP连通性测试失败: {e}")
        return False


def main():
    """主测试函数"""
    print("🔍 MCP连接诊断测试")
    print("=" * 50)
    print("目标服务器: http://8.153.195.170:8080/mcp")
    print("用户ID: 1819385687343877")
    
    # 1. 网络基础诊断
    network_ok = test_network_diagnostics()
    if not network_ok:
        print("\n❌ 网络基础连接失败，停止测试")
        return
    
    # 2. 原始HTTP测试
    http_ok, session_id = test_raw_http_connection()
    if not http_ok:
        print("\n❌ HTTP连接失败，停止测试")
        return
    
    # 3. MCP客户端测试
    mcp_ok = test_mcp_client()
    
    # 结果总结
    print(f"\n" + "=" * 50)
    print("🏆 测试结果总结")
    print("=" * 50)
    print(f"网络连通性: {'✅ 通过' if network_ok else '❌ 失败'}")
    print(f"HTTP连接: {'✅ 通过' if http_ok else '❌ 失败'}")
    print(f"MCP客户端: {'✅ 通过' if mcp_ok else '❌ 失败'}")
    
    if network_ok and http_ok and mcp_ok:
        print(f"\n🎉 所有测试通过！可以运行真实数据RCA分析")
    else:
        print(f"\n⚠️  部分测试失败，需要解决连接问题")


if __name__ == "__main__":
    main()
