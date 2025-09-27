#!/usr/bin/env python
"""
快速验证基线时间计算修复效果
"""

import sys
import os
from datetime import datetime, timedelta

# 模拟修复前后的逻辑
def calculate_baseline_old(failure_start, config):
    """修复前的错误逻辑"""
    baseline_start = failure_start - timedelta(hours=config['baseline_hours_before'])
    baseline_end = failure_start - timedelta(minutes=config['baseline_buffer_minutes'])
    return baseline_start, baseline_end

def calculate_baseline_new(failure_start, config):
    """修复后的正确逻辑"""
    baseline_end = failure_start - timedelta(minutes=config['baseline_buffer_minutes'])
    baseline_start = baseline_end - timedelta(hours=config['baseline_hours_before'])
    return baseline_start, baseline_end

def main():
    print("🔧 基线时间计算修复效果验证")
    print("=" * 50)
    
    # 测试配置
    config = {
        'baseline_hours_before': 0.15,      # 9分钟
        'baseline_buffer_minutes': 10,      # 10分钟
    }
    
    # 测试故障时间
    failure_time = datetime(2025, 8, 28, 20, 45, 2)
    
    print(f"故障时间: {failure_time}")
    print(f"配置参数: 基线窗口={config['baseline_hours_before']*60:.0f}分钟, 缓冲={config['baseline_buffer_minutes']}分钟")
    print()
    
    # 修复前逻辑
    old_start, old_end = calculate_baseline_old(failure_time, config)
    old_duration = (old_end - old_start).total_seconds()
    
    print("🔴 修复前逻辑:")
    print(f"   基线开始: {old_start}")
    print(f"   基线结束: {old_end}")
    print(f"   窗口大小: {old_duration}秒 ({old_duration/60:.1f}分钟)")
    print(f"   时间逻辑: {'✅ 正确' if old_end > old_start else '❌ 错误 (时间倒流!)'}")
    
    # 修复后逻辑
    new_start, new_end = calculate_baseline_new(failure_time, config)
    new_duration = (new_end - new_start).total_seconds()
    buffer_time = (failure_time - new_end).total_seconds()
    
    print("\n✅ 修复后逻辑:")
    print(f"   基线开始: {new_start}")
    print(f"   基线结束: {new_end}")
    print(f"   窗口大小: {new_duration}秒 ({new_duration/60:.1f}分钟)")
    print(f"   缓冲时间: {buffer_time}秒 ({buffer_time/60:.1f}分钟)")
    print(f"   时间逻辑: {'✅ 正确' if new_end > new_start else '❌ 错误'}")
    
    # 对比分析
    print("\n📊 修复效果:")
    print(f"   时间顺序修复: {'✅' if new_end > new_start and old_end <= old_start else '❌'}")
    print(f"   窗口大小正确: {'✅' if abs(new_duration - 9*60) < 1 else '❌'}")  # 9分钟窗口
    print(f"   缓冲时间正确: {'✅' if abs(buffer_time - 10*60) < 1 else '❌'}")  # 10分钟缓冲
    
    # 生成MCP查询时间戳对比
    print("\n📋 MCP查询时间戳对比:")
    print("修复前 (错误):")
    print(f"   from_time: {int(old_start.timestamp())} ({old_start})")
    print(f"   to_time: {int(old_end.timestamp())} ({old_end}) ❌")
    
    print("修复后 (正确):")
    print(f"   from_time: {int(new_start.timestamp())} ({new_start})")
    print(f"   to_time: {int(new_end.timestamp())} ({new_end}) ✅")
    
    print("\n🎯 结论:")
    if new_end > new_start and abs(new_duration - 9*60) < 1 and abs(buffer_time - 10*60) < 1:
        print("✅ 基线时间计算修复成功！现在可以正确获取基线数据了。")
    else:
        print("❌ 修复可能存在问题，需要进一步检查。")

if __name__ == "__main__":
    main()
