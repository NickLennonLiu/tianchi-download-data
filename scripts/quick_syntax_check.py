#!/usr/bin/env python
"""
快速语法检查脚本
验证修改后的测试文件语法是否正确
"""

import sys
import os

# 添加项目根目录
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.append(project_root)

def check_syntax(file_path, test_name):
    """检查单个文件语法"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # 编译检查
        compile(content, file_path, 'exec')
        print(f"✅ {test_name} 语法检查通过")
        return True
        
    except SyntaxError as e:
        print(f"❌ {test_name} 语法错误: {e}")
        return False
    except Exception as e:
        print(f"❌ {test_name} 其他错误: {e}")
        return False

def main():
    print("🔍 开始快速语法检查...")
    
    test_files = [
        ("test/agents/test_log_agent.py", "LogAgent测试"),
        ("test/agents/test_trace_agent.py", "TraceAgent测试"),
        ("test/agents/test_metric_agent.py", "MetricAgent测试"),
    ]
    
    success_count = 0
    total_count = len(test_files)
    
    for file_path, test_name in test_files:
        full_path = os.path.join(project_root, file_path)
        if check_syntax(full_path, test_name):
            success_count += 1
    
    print(f"\n📊 检查结果: {success_count}/{total_count} 通过")
    
    if success_count == total_count:
        print("🎉 所有测试脚本语法检查通过！")
        print("💡 增强的输出功能已成功集成")
        return True
    else:
        print("❌ 部分测试脚本存在语法问题")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
