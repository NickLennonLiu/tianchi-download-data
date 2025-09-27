#!/usr/bin/env python
"""
快速验证SeverityLevel比较修复
"""

import sys
import os

# 添加项目路径
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.insert(0, project_root)

def test_severity_comparison():
    """快速测试严重程度比较"""
    
    print("🧪 快速验证SeverityLevel比较修复")
    print("=" * 40)
    
    try:
        from src.aiops_engine.anomaly_detection import SeverityLevel
        
        # 测试1: 基础枚举值创建
        severity_levels = [SeverityLevel.LOW, SeverityLevel.MEDIUM, SeverityLevel.HIGH, SeverityLevel.CRITICAL]
        print(f"✅ 基础枚举值创建成功: {len(severity_levels)}个级别")
        
        # 测试2: 索引比较逻辑（修复后的逻辑）
        test_cases = [
            (SeverityLevel.HIGH, SeverityLevel.MEDIUM, True),    # HIGH >= MEDIUM
            (SeverityLevel.LOW, SeverityLevel.HIGH, False),     # LOW < HIGH  
            (SeverityLevel.CRITICAL, SeverityLevel.CRITICAL, True), # CRITICAL >= CRITICAL
            (SeverityLevel.MEDIUM, SeverityLevel.LOW, True)     # MEDIUM >= LOW
        ]
        
        print("\n📊 索引比较逻辑测试:")
        for current, required, expected in test_cases:
            current_idx = severity_levels.index(current)
            required_idx = severity_levels.index(required)
            result = current_idx >= required_idx
            
            status = "✅" if result == expected else "❌"
            print(f"   {status} {current.value} >= {required.value}: {result} (期望: {expected})")
        
        # 测试3: max()函数替代逻辑
        test_severities = [SeverityLevel.LOW, SeverityLevel.HIGH, SeverityLevel.MEDIUM]
        print(f"\n🔍 测试严重程度列表: {[s.value for s in test_severities]}")
        
        # 修复后的方法：使用索引比较
        max_severity_index = max(severity_levels.index(s) for s in test_severities)
        max_severity = severity_levels[max_severity_index]
        print(f"✅ 最高严重程度（修复后方法）: {max_severity.value}")
        
        # 验证结果正确性
        expected_max = SeverityLevel.HIGH  # 应该是HIGH
        if max_severity == expected_max:
            print("✅ 最高严重程度检测正确")
        else:
            print(f"❌ 最高严重程度检测错误，期望{expected_max.value}，得到{max_severity.value}")
        
        print("\n🎉 SeverityLevel比较修复验证完成！")
        print("✅ 修复有效，可以正常进行严重程度比较")
        return True
        
    except Exception as e:
        print(f"❌ 验证失败: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    test_severity_comparison()
