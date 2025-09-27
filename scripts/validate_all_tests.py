#!/usr/bin/env python
"""
验证所有Agent测试脚本
快速验证所有测试脚本的语法和基本功能
"""

import sys
import os
import importlib.util

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.append(project_root)

def validate_test_script(script_path, test_name):
    """验证单个测试脚本"""
    print(f"\n🧪 验证 {test_name}...")
    print(f"   路径: {script_path}")
    
    try:
        # 检查文件是否存在
        if not os.path.exists(script_path):
            print(f"   ❌ 文件不存在")
            return False
        
        # 加载模块
        spec = importlib.util.spec_from_file_location(test_name, script_path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        
        print(f"   ✅ 语法验证通过")
        
        # 检查关键函数是否存在
        expected_functions = []
        if 'metric' in test_name:
            expected_functions = ['test_metric_agent', 'test_individual_methods', 'test_mcp_connection']
        elif 'log' in test_name:
            expected_functions = ['test_log_agent', 'test_individual_methods', 'test_mcp_connection']
        elif 'trace' in test_name:
            expected_functions = ['test_trace_agent', 'test_individual_methods', 'test_mcp_trace_tools']
        elif 'all' in test_name:
            expected_functions = ['test_all_agents']
        
        missing_functions = []
        for func_name in expected_functions:
            if not hasattr(module, func_name):
                missing_functions.append(func_name)
        
        if missing_functions:
            print(f"   ⚠️  缺少函数: {missing_functions}")
        else:
            print(f"   ✅ 函数结构完整")
        
        return len(missing_functions) == 0
        
    except ImportError as e:
        print(f"   ❌ 导入失败: {e}")
        return False
    except SyntaxError as e:
        print(f"   ❌ 语法错误: {e}")
        return False
    except Exception as e:
        print(f"   ❌ 其他错误: {e}")
        return False

def validate_all_tests():
    """验证所有测试脚本"""
    print("🚀 开始验证所有Agent测试脚本")
    print("=" * 60)
    
    # 测试脚本列表
    test_scripts = [
        ("test/agents/test_metric_agent.py", "test_metric_agent"),
        ("test/agents/test_log_agent.py", "test_log_agent"),
        ("test/agents/test_trace_agent.py", "test_trace_agent"),
        ("test/agents/test_all_agents.py", "test_all_agents"),
    ]
    
    results = []
    
    for script_path, test_name in test_scripts:
        full_path = os.path.join(project_root, script_path)
        result = validate_test_script(full_path, test_name)
        results.append((test_name, result))
    
    # 总结结果
    print("\n" + "=" * 60)
    print("📊 验证结果汇总")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"📋 总体统计:")
    print(f"   总测试脚本数: {total}")
    print(f"   通过验证数: {passed}")
    print(f"   验证通过率: {passed/total*100:.1f}%")
    
    print(f"\n📊 详细结果:")
    for test_name, result in results:
        status = "✅ 通过" if result else "❌ 失败"
        print(f"   {test_name}: {status}")
    
    # 检查关键文件
    print(f"\n🔍 关键文件检查:")
    key_files = [
        "src/mcp/minimal_mcp_client.py",
        "src/agents/metric_agent.py", 
        "src/agents/log_agent.py",
        "src/agents/trace_agent.py",
        "src/utils/evidence_chain.py"
    ]
    
    for file_path in key_files:
        full_path = os.path.join(project_root, file_path)
        exists = os.path.exists(full_path)
        status = "✅ 存在" if exists else "❌ 缺失"
        print(f"   {file_path}: {status}")
    
    return passed == total

def main():
    success = validate_all_tests()
    
    print(f"\n🏁 验证完成")
    if success:
        print("🎉 所有测试脚本验证通过！")
        print("💡 下一步：运行实际测试验证MCP数据获取功能")
    else:
        print("❌ 部分测试脚本存在问题，需要修复")
    
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())
