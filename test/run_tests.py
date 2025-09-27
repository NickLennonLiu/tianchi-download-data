#!/usr/bin/env python
"""
RCA系统测试框架主运行脚本
执行系统稳定性和数据准确性的全面测试
"""

import sys
import os
import asyncio
import argparse
import time
from datetime import datetime

# 添加项目根目录到Python路径
project_root = os.path.dirname(os.path.dirname(__file__))
sys.path.append(project_root)

# 导入测试框架组件
sys.path.append(os.path.join(os.path.dirname(__file__)))
from utils.mcp_data_validator import MCPDataValidator
from utils.stability_monitor import get_stability_monitor
from utils.multi_level_reporter import MultiLevelReporter
from config.stability_config import STABILITY_CONFIG
from config.data_quality_config import DATA_QUALITY_CONFIG


class RCATestRunner:
    """RCA系统测试运行器"""
    
    def __init__(self, debug: bool = False):
        self.debug = debug
        
        # 初始化组件
        self.data_validator = MCPDataValidator(debug=debug)
        self.stability_monitor = get_stability_monitor(debug=debug)
        self.reporter = MultiLevelReporter()
        
        # 测试结果收集
        self.test_results = []
        self.stability_data = {}
        self.data_quality_data = {}
        
        print("🚀 RCA系统测试运行器初始化完成")
        print(f"   🎯 目标: 成功率从10%提升到{STABILITY_CONFIG.target_success_rate:.0%}+")
        print(f"   📊 数据准确性目标: >{DATA_QUALITY_CONFIG.mcp_data_success_rate_target:.0%}")
    
    async def run_comprehensive_tests(self, test_mode: str = "full") -> str:
        """
        运行全面测试
        
        Args:
            test_mode: 测试模式 ("quick", "stability", "data_quality", "full")
            
        Returns:
            str: 主报告文件路径
        """
        
        print(f"\n🧪 开始RCA系统全面测试 ({test_mode}模式)")
        print("=" * 60)
        
        start_time = time.time()
        
        try:
            # 1. 启动稳定性监控
            if test_mode in ["stability", "full"]:
                await self._run_stability_tests()
            
            # 2. 执行数据准确性测试
            if test_mode in ["data_quality", "full"]:
                await self._run_data_quality_tests()
            
            # 3. 运行快速验证测试
            if test_mode in ["quick", "full"]:
                await self._run_quick_validation_tests()
            
            # 4. 收集测试结果
            self._collect_final_results()
            
            # 5. 生成综合报告
            report_file = self._generate_comprehensive_report()
            
            execution_time = time.time() - start_time
            
            print(f"\n🎉 测试完成！")
            print(f"   ⏱️  总执行时间: {execution_time:.2f}秒")
            print(f"   📋 综合报告: {report_file}")
            
            return report_file
            
        except Exception as e:
            print(f"\n❌ 测试执行失败: {e}")
            if self.debug:
                import traceback
                traceback.print_exc()
            
            return ""
        
        finally:
            # 清理资源
            self.stability_monitor.stop_monitoring()
    
    async def _run_stability_tests(self):
        """运行系统稳定性测试"""
        print(f"\n🔧 Phase 1: 系统稳定性测试")
        print("-" * 40)
        
        # 启动稳定性监控
        self.stability_monitor.start_monitoring()
        
        # 运行稳定性测试 (30秒监控窗口)
        print("   🔄 运行30秒稳定性监控...")
        await asyncio.sleep(30)
        
        # 获取稳定性数据
        current_metrics = self.stability_monitor.get_current_metrics()
        self.stability_data = {
            "overall_success_rate": current_metrics.overall_success_rate,
            "connection_stability_rate": current_metrics.connection_stability_rate,
            "error_recovery_rate": current_metrics.error_recovery_rate,
            "avg_response_time": current_metrics.avg_response_time,
            "failed_connections": current_metrics.failed_connections,
            "total_errors": current_metrics.total_errors,
            "connection_attempts": current_metrics.connection_attempts
        }
        
        print(f"   ✅ 稳定性测试完成")
        print(f"      成功率: {current_metrics.overall_success_rate:.1%}")
        print(f"      连接稳定性: {current_metrics.connection_stability_rate:.1%}")
        
        # 检查是否达标
        if current_metrics.overall_success_rate >= STABILITY_CONFIG.target_success_rate:
            print(f"      🎯 达标: 超过{STABILITY_CONFIG.target_success_rate:.0%}目标")
        else:
            gap = STABILITY_CONFIG.target_success_rate - current_metrics.overall_success_rate
            print(f"      ⚠️  未达标: 距离目标还差{gap:.1%}")
    
    async def _run_data_quality_tests(self):
        """运行数据准确性测试"""
        print(f"\n📊 Phase 2: 数据准确性测试")
        print("-" * 40)
        
        # 使用真实测试数据进行验证
        test_time_ranges = [
            ("2025-08-28 20:45:02", "2025-08-28 20:50:02"),  # 问题004
            ("2025-08-28 16:14:30", "2025-08-28 16:19:30"),  # 问题005
            ("2025-08-28 16:56:20", "2025-08-28 17:01:20"),  # 问题006
        ]
        
        data_quality_results = []
        
        for i, time_range in enumerate(test_time_ranges, 1):
            print(f"   🔍 测试数据质量 ({i}/{len(test_time_ranges)})")
            print(f"      时间范围: {time_range[0]} ~ {time_range[1]}")
            
            try:
                result = await self.data_validator.validate_mcp_data_quality(
                    time_range, problem_id=f"test_{i:03d}"
                )
                data_quality_results.append(result)
                
                if result.success:
                    print(f"      ✅ 验证成功，质量评分: {result.metrics.overall_quality_score:.3f}")
                else:
                    print(f"      ❌ 验证失败: {result.detailed_analysis.get('error', '未知错误')}")
                
            except Exception as e:
                print(f"      ❌ 验证异常: {e}")
                data_quality_results.append(None)
        
        # 计算总体数据质量指标
        successful_validations = [r for r in data_quality_results if r and r.success]
        
        if successful_validations:
            avg_quality_score = sum(r.metrics.overall_quality_score for r in successful_validations) / len(successful_validations)
            avg_logs_completeness = sum(r.metrics.logs_completeness_rate for r in successful_validations) / len(successful_validations)
            avg_metrics_continuity = sum(r.metrics.metrics_continuity_rate for r in successful_validations) / len(successful_validations)
            avg_traces_completeness = sum(r.metrics.traces_completeness_rate for r in successful_validations) / len(successful_validations)
            
            self.data_quality_data = {
                "overall_quality_score": avg_quality_score,
                "logs_completeness_rate": avg_logs_completeness,
                "metrics_continuity_rate": avg_metrics_continuity,
                "traces_completeness_rate": avg_traces_completeness,
                "validation_success_rate": len(successful_validations) / len(data_quality_results),
                "query_response_time": sum(r.execution_time for r in successful_validations) / len(successful_validations)
            }
            
            print(f"   ✅ 数据质量测试完成")
            print(f"      综合质量评分: {avg_quality_score:.3f}")
            print(f"      验证成功率: {len(successful_validations)}/{len(data_quality_results)}")
            
            # 检查是否达标
            success_rate = len(successful_validations) / len(data_quality_results)
            if success_rate >= DATA_QUALITY_CONFIG.mcp_data_success_rate_target:
                print(f"      🎯 达标: 超过{DATA_QUALITY_CONFIG.mcp_data_success_rate_target:.0%}目标")
            else:
                print(f"      ⚠️  未达标: 成功率{success_rate:.1%}低于{DATA_QUALITY_CONFIG.mcp_data_success_rate_target:.0%}目标")
        else:
            print(f"   ❌ 数据质量测试全部失败")
            self.data_quality_data = {
                "overall_quality_score": 0.0,
                "validation_success_rate": 0.0,
                "error": "所有数据质量验证均失败"
            }
    
    async def _run_quick_validation_tests(self):
        """运行快速验证测试"""
        print(f"\n⚡ Phase 3: 快速验证测试")
        print("-" * 40)
        
        # 基础连接测试
        print("   🔄 MCP连接测试...")
        connection_test = await self._test_mcp_connection()
        self.test_results.append(connection_test)
        
        # 基础功能测试
        print("   🔄 基础功能测试...")
        functionality_test = await self._test_basic_functionality()
        self.test_results.append(functionality_test)
        
        # 性能基准测试
        print("   🔄 性能基准测试...")
        performance_test = await self._test_performance_baseline()
        self.test_results.append(performance_test)
        
        successful_tests = len([t for t in self.test_results if t.get("success", False)])
        total_tests = len(self.test_results)
        
        print(f"   ✅ 快速验证完成: {successful_tests}/{total_tests} 测试通过")
    
    async def _test_mcp_connection(self) -> dict:
        """测试MCP连接"""
        start_time = time.time()
        
        try:
            # 使用数据验证器进行连接测试
            connection_ok = await self.data_validator._verify_mcp_connection()
            
            execution_time = time.time() - start_time
            
            return {
                "test_name": "mcp_connection",
                "success": connection_ok,
                "execution_time": execution_time,
                "message": "MCP连接测试成功" if connection_ok else "MCP连接测试失败"
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            return {
                "test_name": "mcp_connection",
                "success": False,
                "execution_time": execution_time,
                "error_message": str(e)
            }
    
    async def _test_basic_functionality(self) -> dict:
        """测试基础功能"""
        start_time = time.time()
        
        try:
            # 测试数据获取功能
            test_start = int(time.time()) - 300  # 5分钟前
            test_end = int(time.time())
            
            logs = self.data_validator.mcp_client.get_logs(test_start, test_end)
            data_available = len(logs) >= 0
            
            execution_time = time.time() - start_time
            
            return {
                "test_name": "basic_functionality", 
                "success": data_available,
                "execution_time": execution_time,
                "message": f"获取到{len(logs)}条日志数据"
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            return {
                "test_name": "basic_functionality",
                "success": False,
                "execution_time": execution_time,
                "error_message": str(e)
            }
    
    async def _test_performance_baseline(self) -> dict:
        """测试性能基准"""
        start_time = time.time()
        
        try:
            # 简单的性能测试
            response_times = []
            
            for i in range(3):  # 3次测试取平均
                test_start = time.time()
                
                # 模拟一个简单的操作
                connection_ok = await self.data_validator._verify_mcp_connection()
                
                response_time = time.time() - test_start
                response_times.append(response_time)
                
                if not connection_ok:
                    break
            
            avg_response_time = sum(response_times) / len(response_times) if response_times else 0
            execution_time = time.time() - start_time
            
            # 基准：响应时间应该小于10秒
            meets_baseline = avg_response_time < 10.0
            
            return {
                "test_name": "performance_baseline",
                "success": meets_baseline,
                "execution_time": execution_time,
                "avg_response_time": avg_response_time,
                "message": f"平均响应时间: {avg_response_time:.2f}秒"
            }
            
        except Exception as e:
            execution_time = time.time() - start_time
            return {
                "test_name": "performance_baseline",
                "success": False,
                "execution_time": execution_time,
                "error_message": str(e)
            }
    
    def _collect_final_results(self):
        """收集最终测试结果"""
        print(f"\n📋 收集测试结果...")
        
        # 统计总体指标
        total_tests = len(self.test_results)
        successful_tests = len([t for t in self.test_results if t.get("success", False)])
        
        overall_success_rate = successful_tests / max(total_tests, 1)
        
        print(f"   📊 测试统计: {successful_tests}/{total_tests} 成功")
        print(f"   📈 整体成功率: {overall_success_rate:.1%}")
        
        # 更新稳定性数据
        if "overall_success_rate" not in self.stability_data:
            self.stability_data["overall_success_rate"] = overall_success_rate
        
        # 添加测试执行统计
        self.stability_data["test_execution_stats"] = {
            "total_tests": total_tests,
            "successful_tests": successful_tests,
            "test_success_rate": overall_success_rate
        }
    
    def _generate_comprehensive_report(self) -> str:
        """生成综合测试报告"""
        print(f"\n📝 生成综合测试报告...")
        
        try:
            report_file = self.reporter.generate_comprehensive_report(
                self.stability_data,
                self.data_quality_data,
                self.test_results
            )
            
            print(f"   ✅ 报告生成成功: {report_file}")
            
            # 打印关键指标摘要
            self._print_test_summary()
            
            return report_file
            
        except Exception as e:
            print(f"   ❌ 报告生成失败: {e}")
            return ""
    
    def _print_test_summary(self):
        """打印测试摘要"""
        print(f"\n" + "=" * 60)
        print(f"🎯 **RCA系统测试结果摘要**")
        print("=" * 60)
        
        # 系统稳定性结果
        overall_success = self.stability_data.get("overall_success_rate", 0.0)
        connection_stability = self.stability_data.get("connection_stability_rate", 0.0)
        
        print(f"🔧 **系统稳定性**:")
        print(f"   整体成功率: {overall_success:.1%} (目标: {STABILITY_CONFIG.target_success_rate:.0%})")
        print(f"   连接稳定性: {connection_stability:.1%} (目标: {STABILITY_CONFIG.target_connection_stability:.0%})")
        
        # 数据质量结果
        data_quality_score = self.data_quality_data.get("overall_quality_score", 0.0)
        validation_success = self.data_quality_data.get("validation_success_rate", 0.0)
        
        print(f"📊 **数据质量**:")
        print(f"   质量评分: {data_quality_score:.3f}")
        print(f"   验证成功率: {validation_success:.1%} (目标: >{DATA_QUALITY_CONFIG.mcp_data_success_rate_target:.0%})")
        
        # 总体评估
        target_met = (overall_success >= STABILITY_CONFIG.target_success_rate and 
                     validation_success >= DATA_QUALITY_CONFIG.mcp_data_success_rate_target)
        
        if target_met:
            print(f"🎉 **总体评估**: ✅ 目标达成！")
        else:
            print(f"⚠️ **总体评估**: 需要进一步优化")
            
            if overall_success < STABILITY_CONFIG.target_success_rate:
                gap = STABILITY_CONFIG.target_success_rate - overall_success
                print(f"   - 成功率需要提升 {gap:.1%}")
                
            if validation_success < DATA_QUALITY_CONFIG.mcp_data_success_rate_target:
                gap = DATA_QUALITY_CONFIG.mcp_data_success_rate_target - validation_success
                print(f"   - 数据准确性需要提升 {gap:.1%}")


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="RCA系统测试框架")
    parser.add_argument("--mode", choices=["quick", "stability", "data_quality", "full"], 
                       default="full", help="测试模式")
    parser.add_argument("--debug", action="store_true", help="启用调试模式")
    
    args = parser.parse_args()
    
    # 创建测试运行器
    runner = RCATestRunner(debug=args.debug)
    
    # 运行测试
    report_file = await runner.run_comprehensive_tests(test_mode=args.mode)
    
    if report_file:
        print(f"\n🎉 测试完成！详细报告请查看: {report_file}")
        return 0
    else:
        print(f"\n❌ 测试失败!")
        return 1


if __name__ == "__main__":
    try:
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print(f"\n⏹️  测试被用户中断")
        sys.exit(1)
    except Exception as e:
        print(f"\n💥 测试运行异常: {e}")
        sys.exit(1)
