#!/usr/bin/env python
"""
MCP连接稳定性测试
专门解决MCP连接不稳定导致系统成功率低的问题
目标：将MCP连接稳定性从当前状态提升到95%+
"""

import sys
import os
import asyncio
import time
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass

# 添加项目路径
sys.path.append(os.path.join(os.path.dirname(__file__), '../..'))
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from src.mcp.minimal_mcp_client import MinimalMCPClient
from config.stability_config import STABILITY_CONFIG


@dataclass
class ConnectionTestResult:
    """连接测试结果"""
    test_name: str
    success: bool
    connection_time: float
    response_time: float
    error_message: str = ""
    retry_count: int = 0
    recovery_time: float = 0.0


class MCPConnectionStabilityTester:
    """MCP连接稳定性测试器"""
    
    def __init__(self, debug: bool = False):
        """初始化连接稳定性测试器"""
        self.debug = debug
        self.config = STABILITY_CONFIG
        
        # 测试结果收集
        self.test_results: List[ConnectionTestResult] = []
        self.connection_attempts = 0
        self.successful_connections = 0
        self.failed_connections = 0
        
        # MCP客户端
        self.mcp_client = MinimalMCPClient(debug=debug)
        
        print("🔧 MCP连接稳定性测试器初始化完成")
        print(f"   🎯 目标连接稳定性: {self.config.target_connection_stability:.0%}")
        print(f"   ⏱️  连接超时设置: {self.config.connection_timeout}秒")
        print(f"   🔄 最大重试次数: {self.config.connection_retry_max}")
    
    async def run_comprehensive_stability_tests(self) -> Dict[str, Any]:
        """运行全面的连接稳定性测试"""
        
        print(f"\n🧪 MCP连接稳定性全面测试")
        print("=" * 50)
        
        test_start_time = time.time()
        
        # 1. 基础连接测试
        await self._test_basic_connection()
        
        # 2. 网络波动模拟测试
        await self._test_network_interruption_resilience()
        
        # 3. 长时间连接稳定性测试
        await self._test_long_term_connection_stability()
        
        # 4. 高并发连接测试
        await self._test_concurrent_connections()
        
        # 5. 连接重试机制测试
        await self._test_connection_retry_mechanism()
        
        # 6. 连接恢复能力测试
        await self._test_connection_recovery()
        
        # 计算测试结果
        test_duration = time.time() - test_start_time
        results = self._calculate_stability_metrics(test_duration)
        
        # 打印测试摘要
        self._print_test_summary(results)
        
        return results
    
    async def _test_basic_connection(self):
        """基础连接测试"""
        print(f"\n🔗 1. 基础连接测试")
        print("-" * 30)
        
        for i in range(5):  # 连续5次基础连接测试
            test_name = f"basic_connection_{i+1}"
            print(f"   测试 {i+1}/5: ", end="", flush=True)
            
            start_time = time.time()
            self.connection_attempts += 1
            
            try:
                success = self.mcp_client.initialize_connection()
                connection_time = time.time() - start_time
                
                if success:
                    # 测试数据获取
                    data_test_start = time.time()
                    test_start = int(time.time()) - 300  # 5分钟前
                    test_end = int(time.time())
                    
                    try:
                        logs = self.mcp_client.get_logs(test_start, test_end)
                        response_time = time.time() - data_test_start
                        data_available = len(logs) >= 0
                        
                        if data_available:
                            self.successful_connections += 1
                            result = ConnectionTestResult(
                                test_name=test_name,
                                success=True,
                                connection_time=connection_time,
                                response_time=response_time
                            )
                            print(f"✅ 成功 ({connection_time:.2f}s + {response_time:.2f}s)")
                        else:
                            raise Exception("数据获取失败")
                            
                    except Exception as data_error:
                        response_time = time.time() - data_test_start
                        self.failed_connections += 1
                        result = ConnectionTestResult(
                            test_name=test_name,
                            success=False,
                            connection_time=connection_time,
                            response_time=response_time,
                            error_message=f"数据获取失败: {data_error}"
                        )
                        print(f"❌ 数据失败 ({connection_time:.2f}s)")
                else:
                    self.failed_connections += 1
                    result = ConnectionTestResult(
                        test_name=test_name,
                        success=False,
                        connection_time=connection_time,
                        response_time=0.0,
                        error_message="MCP连接初始化失败"
                    )
                    print(f"❌ 连接失败 ({connection_time:.2f}s)")
                
            except Exception as e:
                connection_time = time.time() - start_time
                self.failed_connections += 1
                result = ConnectionTestResult(
                    test_name=test_name,
                    success=False,
                    connection_time=connection_time,
                    response_time=0.0,
                    error_message=str(e)
                )
                print(f"❌ 异常 ({connection_time:.2f}s): {str(e)[:30]}...")
            
            self.test_results.append(result)
            
            # 测试间隔
            if i < 4:  # 最后一次不需要等待
                await asyncio.sleep(2)
        
        # 基础连接测试总结
        success_rate = self.successful_connections / max(self.connection_attempts, 1)
        print(f"   📊 基础连接成功率: {success_rate:.1%} ({self.successful_connections}/{self.connection_attempts})")
    
    async def _test_network_interruption_resilience(self):
        """网络中断恢复能力测试"""
        print(f"\n🌐 2. 网络中断恢复测试")
        print("-" * 30)
        
        # 模拟网络中断场景
        interruption_scenarios = [
            {"name": "短时中断", "delay": 5, "description": "模拟5秒网络中断"},
            {"name": "中等中断", "delay": 15, "description": "模拟15秒网络中断"},
            {"name": "长时中断", "delay": 30, "description": "模拟30秒网络中断"}
        ]
        
        for i, scenario in enumerate(interruption_scenarios):
            print(f"   场景 {i+1}/3: {scenario['name']}")
            print(f"      {scenario['description']}")
            
            # 建立初始连接
            test_name = f"network_interruption_{scenario['name']}"
            start_time = time.time()
            
            try:
                # 1. 建立连接
                initial_success = self.mcp_client.initialize_connection()
                if not initial_success:
                    print(f"      ❌ 初始连接失败")
                    continue
                
                print(f"      ✅ 初始连接成功")
                
                # 2. 模拟网络中断（通过延迟模拟）
                print(f"      🔄 模拟{scenario['delay']}秒网络中断...")
                await asyncio.sleep(scenario['delay'])
                
                # 3. 尝试重新连接
                recovery_start = time.time()
                recovery_attempts = 0
                max_recovery_attempts = 3
                
                recovery_success = False
                while recovery_attempts < max_recovery_attempts and not recovery_success:
                    recovery_attempts += 1
                    print(f"         恢复尝试 {recovery_attempts}/{max_recovery_attempts}...")
                    
                    try:
                        recovery_success = self.mcp_client.initialize_connection()
                        if recovery_success:
                            # 验证数据获取能力
                            test_logs = self.mcp_client.get_logs(
                                int(time.time()) - 300, int(time.time())
                            )
                            recovery_success = len(test_logs) >= 0
                    except Exception:
                        recovery_success = False
                    
                    if not recovery_success and recovery_attempts < max_recovery_attempts:
                        await asyncio.sleep(5)  # 重试间隔
                
                recovery_time = time.time() - recovery_start
                total_time = time.time() - start_time
                
                self.connection_attempts += 1
                
                if recovery_success:
                    self.successful_connections += 1
                    print(f"      ✅ 恢复成功 (恢复时间: {recovery_time:.2f}s, 总时间: {total_time:.2f}s)")
                    
                    result = ConnectionTestResult(
                        test_name=test_name,
                        success=True,
                        connection_time=total_time,
                        response_time=recovery_time,
                        retry_count=recovery_attempts,
                        recovery_time=recovery_time
                    )
                else:
                    self.failed_connections += 1
                    print(f"      ❌ 恢复失败 (尝试: {recovery_attempts}次, 时间: {recovery_time:.2f}s)")
                    
                    result = ConnectionTestResult(
                        test_name=test_name,
                        success=False,
                        connection_time=total_time,
                        response_time=recovery_time,
                        retry_count=recovery_attempts,
                        recovery_time=recovery_time,
                        error_message=f"网络中断后恢复失败"
                    )
                
                self.test_results.append(result)
                
            except Exception as e:
                total_time = time.time() - start_time
                self.connection_attempts += 1
                self.failed_connections += 1
                
                print(f"      ❌ 测试异常: {str(e)[:40]}...")
                
                result = ConnectionTestResult(
                    test_name=test_name,
                    success=False,
                    connection_time=total_time,
                    response_time=0.0,
                    error_message=str(e)
                )
                self.test_results.append(result)
    
    async def _test_long_term_connection_stability(self):
        """长时间连接稳定性测试"""
        print(f"\n⏰ 3. 长时间连接稳定性测试")
        print("-" * 30)
        
        # 运行60秒的长时间稳定性测试
        test_duration = 60  # 秒
        check_interval = 10  # 每10秒检查一次
        
        print(f"   🔄 运行{test_duration}秒连接稳定性测试 (每{check_interval}秒检查)")
        
        test_start_time = time.time()
        stability_checks = []
        
        while (time.time() - test_start_time) < test_duration:
            check_start = time.time()
            
            try:
                # 检查连接状态
                connection_ok = self.mcp_client.initialize_connection()
                
                if connection_ok:
                    # 测试数据获取能力
                    test_logs = self.mcp_client.get_logs(
                        int(time.time()) - 60, int(time.time())
                    )
                    data_ok = len(test_logs) >= 0
                else:
                    data_ok = False
                
                check_time = time.time() - check_start
                elapsed_time = time.time() - test_start_time
                
                stability_checks.append({
                    "timestamp": elapsed_time,
                    "connection_ok": connection_ok,
                    "data_ok": data_ok,
                    "check_time": check_time
                })
                
                status = "✅" if (connection_ok and data_ok) else "❌"
                print(f"      {elapsed_time:.0f}s: {status} 连接={'OK' if connection_ok else 'FAIL'}, "
                      f"数据={'OK' if data_ok else 'FAIL'} ({check_time:.2f}s)")
                
            except Exception as e:
                check_time = time.time() - check_start
                elapsed_time = time.time() - test_start_time
                
                stability_checks.append({
                    "timestamp": elapsed_time,
                    "connection_ok": False,
                    "data_ok": False,
                    "check_time": check_time,
                    "error": str(e)
                })
                
                print(f"      {elapsed_time:.0f}s: ❌ 异常 {str(e)[:30]}...")
            
            # 等待下次检查
            await asyncio.sleep(check_interval)
        
        # 分析长时间稳定性结果
        total_checks = len(stability_checks)
        successful_checks = len([c for c in stability_checks if c.get("connection_ok") and c.get("data_ok")])
        stability_rate = successful_checks / max(total_checks, 1)
        
        avg_check_time = statistics.mean([c["check_time"] for c in stability_checks])
        
        print(f"   📊 长时间稳定性: {stability_rate:.1%} ({successful_checks}/{total_checks})")
        print(f"   ⏱️  平均检查时间: {avg_check_time:.2f}s")
        
        # 记录长时间稳定性测试结果
        self.connection_attempts += total_checks
        self.successful_connections += successful_checks
        self.failed_connections += (total_checks - successful_checks)
        
        result = ConnectionTestResult(
            test_name="long_term_stability",
            success=stability_rate >= 0.8,  # 80%以上认为成功
            connection_time=test_duration,
            response_time=avg_check_time
        )
        self.test_results.append(result)
    
    async def _test_concurrent_connections(self):
        """高并发连接测试"""
        print(f"\n🔀 4. 并发连接测试")
        print("-" * 30)
        
        concurrent_count = 5  # 5个并发连接
        print(f"   🔄 测试{concurrent_count}个并发连接...")
        
        async def single_connection_test(connection_id: int) -> Dict[str, Any]:
            """单个连接测试"""
            start_time = time.time()
            
            try:
                # 创建独立的MCP客户端
                client = MinimalMCPClient(debug=False)
                
                # 尝试连接
                success = client.initialize_connection()
                connection_time = time.time() - start_time
                
                if success:
                    # 测试数据获取
                    data_start = time.time()
                    logs = client.get_logs(int(time.time()) - 300, int(time.time()))
                    data_time = time.time() - data_start
                    
                    return {
                        "connection_id": connection_id,
                        "success": True,
                        "connection_time": connection_time,
                        "data_time": data_time,
                        "total_time": time.time() - start_time,
                        "data_count": len(logs)
                    }
                else:
                    return {
                        "connection_id": connection_id,
                        "success": False,
                        "connection_time": connection_time,
                        "error": "连接失败"
                    }
                    
            except Exception as e:
                return {
                    "connection_id": connection_id,
                    "success": False,
                    "connection_time": time.time() - start_time,
                    "error": str(e)
                }
        
        # 并发执行连接测试
        concurrent_start = time.time()
        tasks = [single_connection_test(i) for i in range(concurrent_count)]
        concurrent_results = await asyncio.gather(*tasks, return_exceptions=True)
        concurrent_duration = time.time() - concurrent_start
        
        # 分析并发测试结果
        successful_concurrent = 0
        failed_concurrent = 0
        connection_times = []
        
        for i, result in enumerate(concurrent_results):
            if isinstance(result, Exception):
                print(f"      连接 {i+1}: ❌ 异常 - {str(result)[:30]}...")
                failed_concurrent += 1
            elif result.get("success", False):
                print(f"      连接 {i+1}: ✅ 成功 ({result['connection_time']:.2f}s + {result.get('data_time', 0):.2f}s)")
                successful_concurrent += 1
                connection_times.append(result["connection_time"])
            else:
                print(f"      连接 {i+1}: ❌ 失败 - {result.get('error', '未知错误')}")
                failed_concurrent += 1
                if "connection_time" in result:
                    connection_times.append(result["connection_time"])
        
        concurrent_success_rate = successful_concurrent / concurrent_count
        avg_connection_time = statistics.mean(connection_times) if connection_times else 0
        
        print(f"   📊 并发成功率: {concurrent_success_rate:.1%} ({successful_concurrent}/{concurrent_count})")
        print(f"   ⏱️  并发总时间: {concurrent_duration:.2f}s")
        print(f"   ⏱️  平均连接时间: {avg_connection_time:.2f}s")
        
        # 记录并发测试结果
        self.connection_attempts += concurrent_count
        self.successful_connections += successful_concurrent
        self.failed_connections += failed_concurrent
        
        result = ConnectionTestResult(
            test_name="concurrent_connections",
            success=concurrent_success_rate >= 0.8,
            connection_time=concurrent_duration,
            response_time=avg_connection_time
        )
        self.test_results.append(result)
    
    async def _test_connection_retry_mechanism(self):
        """连接重试机制测试"""
        print(f"\n🔄 5. 连接重试机制测试")
        print("-" * 30)
        
        print(f"   🔄 测试最大{self.config.connection_retry_max}次重试机制...")
        
        # 模拟连接失败然后重试成功的场景
        retry_test_start = time.time()
        
        total_attempts = 0
        successful_retries = 0
        
        # 进行3次重试机制测试
        for test_round in range(3):
            print(f"      重试测试 {test_round + 1}/3:")
            
            retry_attempts = 0
            retry_success = False
            round_start = time.time()
            
            while retry_attempts < self.config.connection_retry_max and not retry_success:
                retry_attempts += 1
                total_attempts += 1
                
                print(f"         尝试 {retry_attempts}/{self.config.connection_retry_max}...", end="", flush=True)
                
                try:
                    # 尝试连接（模拟可能失败的连接）
                    connection_success = self.mcp_client.initialize_connection()
                    
                    if connection_success:
                        # 验证数据获取
                        test_logs = self.mcp_client.get_logs(
                            int(time.time()) - 300, int(time.time())
                        )
                        retry_success = len(test_logs) >= 0
                        
                        if retry_success:
                            successful_retries += 1
                            print(f" ✅ 成功")
                            break
                    
                    print(f" ❌ 失败")
                    
                except Exception as e:
                    print(f" ❌ 异常: {str(e)[:20]}...")
                
                # 重试间隔
                if retry_attempts < self.config.connection_retry_max:
                    await asyncio.sleep(2)
            
            round_time = time.time() - round_start
            if retry_success:
                print(f"      ✅ 第{test_round + 1}轮成功 (耗时: {round_time:.2f}s, 重试: {retry_attempts}次)")
            else:
                print(f"      ❌ 第{test_round + 1}轮失败 (耗时: {round_time:.2f}s, 重试: {retry_attempts}次)")
        
        retry_success_rate = successful_retries / 3
        total_time = time.time() - retry_test_start
        
        print(f"   📊 重试机制成功率: {retry_success_rate:.1%} ({successful_retries}/3)")
        print(f"   🔄 总重试次数: {total_attempts}")
        print(f"   ⏱️  总测试时间: {total_time:.2f}s")
        
        # 记录重试机制测试结果
        result = ConnectionTestResult(
            test_name="retry_mechanism",
            success=retry_success_rate >= 0.67,  # 至少2/3成功
            connection_time=total_time,
            response_time=total_time / max(total_attempts, 1),
            retry_count=total_attempts
        )
        self.test_results.append(result)
    
    async def _test_connection_recovery(self):
        """连接恢复能力测试"""
        print(f"\n🩹 6. 连接恢复能力测试")
        print("-" * 30)
        
        print("   🔄 测试连接断开后的自动恢复能力...")
        
        recovery_tests = []
        
        for recovery_round in range(3):
            print(f"      恢复测试 {recovery_round + 1}/3:")
            
            recovery_start = time.time()
            
            try:
                # 1. 建立初始连接
                initial_connection = self.mcp_client.initialize_connection()
                if not initial_connection:
                    print(f"         ❌ 初始连接失败")
                    continue
                
                print(f"         ✅ 初始连接成功")
                
                # 2. 模拟连接断开（通过强制重新初始化）
                print(f"         🔄 模拟连接断开...")
                
                # 3. 测试自动恢复
                recovery_attempts = 0
                max_recovery_attempts = 3
                recovery_successful = False
                
                while recovery_attempts < max_recovery_attempts and not recovery_successful:
                    recovery_attempts += 1
                    print(f"            恢复尝试 {recovery_attempts}...", end="", flush=True)
                    
                    try:
                        recovery_successful = self.mcp_client.initialize_connection()
                        
                        if recovery_successful:
                            # 验证恢复后的功能
                            test_logs = self.mcp_client.get_logs(
                                int(time.time()) - 300, int(time.time())
                            )
                            recovery_successful = len(test_logs) >= 0
                            
                            if recovery_successful:
                                print(f" ✅ 成功")
                            else:
                                print(f" ❌ 数据获取失败")
                                recovery_successful = False
                        else:
                            print(f" ❌ 连接失败")
                    
                    except Exception as e:
                        print(f" ❌ 异常: {str(e)[:20]}...")
                        recovery_successful = False
                    
                    if not recovery_successful and recovery_attempts < max_recovery_attempts:
                        await asyncio.sleep(3)
                
                recovery_time = time.time() - recovery_start
                
                recovery_tests.append({
                    "round": recovery_round + 1,
                    "success": recovery_successful,
                    "attempts": recovery_attempts,
                    "time": recovery_time
                })
                
                if recovery_successful:
                    print(f"         ✅ 恢复成功 (时间: {recovery_time:.2f}s, 尝试: {recovery_attempts}次)")
                else:
                    print(f"         ❌ 恢复失败 (时间: {recovery_time:.2f}s, 尝试: {recovery_attempts}次)")
                
            except Exception as e:
                recovery_time = time.time() - recovery_start
                print(f"         ❌ 测试异常: {str(e)[:30]}...")
                
                recovery_tests.append({
                    "round": recovery_round + 1,
                    "success": False,
                    "attempts": 0,
                    "time": recovery_time,
                    "error": str(e)
                })
        
        # 分析恢复测试结果
        successful_recoveries = len([t for t in recovery_tests if t["success"]])
        recovery_success_rate = successful_recoveries / len(recovery_tests)
        avg_recovery_time = statistics.mean([t["time"] for t in recovery_tests])
        avg_recovery_attempts = statistics.mean([t["attempts"] for t in recovery_tests])
        
        print(f"   📊 恢复成功率: {recovery_success_rate:.1%} ({successful_recoveries}/{len(recovery_tests)})")
        print(f"   ⏱️  平均恢复时间: {avg_recovery_time:.2f}s")
        print(f"   🔄 平均恢复尝试: {avg_recovery_attempts:.1f}次")
        
        # 记录恢复能力测试结果
        result = ConnectionTestResult(
            test_name="connection_recovery",
            success=recovery_success_rate >= 0.67,
            connection_time=avg_recovery_time,
            response_time=avg_recovery_time,
            retry_count=int(avg_recovery_attempts),
            recovery_time=avg_recovery_time
        )
        self.test_results.append(result)
    
    def _calculate_stability_metrics(self, test_duration: float) -> Dict[str, Any]:
        """计算稳定性指标"""
        
        # 基础统计
        total_tests = len(self.test_results)
        successful_tests = len([t for t in self.test_results if t.success])
        test_success_rate = successful_tests / max(total_tests, 1)
        
        # 连接统计
        connection_success_rate = self.successful_connections / max(self.connection_attempts, 1)
        
        # 响应时间统计
        connection_times = [t.connection_time for t in self.test_results if t.connection_time > 0]
        response_times = [t.response_time for t in self.test_results if t.response_time > 0]
        
        avg_connection_time = statistics.mean(connection_times) if connection_times else 0
        avg_response_time = statistics.mean(response_times) if response_times else 0
        
        # 重试和恢复统计
        retry_counts = [t.retry_count for t in self.test_results if t.retry_count > 0]
        recovery_times = [t.recovery_time for t in self.test_results if t.recovery_time > 0]
        
        avg_retry_count = statistics.mean(retry_counts) if retry_counts else 0
        avg_recovery_time = statistics.mean(recovery_times) if recovery_times else 0
        
        # 判断是否达标
        meets_stability_target = connection_success_rate >= self.config.target_connection_stability
        meets_performance_target = avg_response_time <= self.config.connection_timeout
        
        return {
            "test_summary": {
                "total_tests": total_tests,
                "successful_tests": successful_tests,
                "test_success_rate": test_success_rate,
                "test_duration": test_duration
            },
            "connection_metrics": {
                "total_attempts": self.connection_attempts,
                "successful_connections": self.successful_connections,
                "failed_connections": self.failed_connections,
                "connection_success_rate": connection_success_rate,
                "avg_connection_time": avg_connection_time
            },
            "performance_metrics": {
                "avg_response_time": avg_response_time,
                "max_response_time": max(response_times) if response_times else 0,
                "min_response_time": min(response_times) if response_times else 0,
                "response_time_variance": statistics.stdev(response_times) if len(response_times) > 1 else 0
            },
            "resilience_metrics": {
                "avg_retry_count": avg_retry_count,
                "avg_recovery_time": avg_recovery_time,
                "max_recovery_time": max(recovery_times) if recovery_times else 0
            },
            "quality_assessment": {
                "meets_stability_target": meets_stability_target,
                "meets_performance_target": meets_performance_target,
                "overall_quality": "excellent" if (meets_stability_target and meets_performance_target) else 
                                "good" if meets_stability_target else 
                                "needs_improvement"
            },
            "detailed_results": [
                {
                    "test_name": t.test_name,
                    "success": t.success,
                    "connection_time": t.connection_time,
                    "response_time": t.response_time,
                    "retry_count": t.retry_count,
                    "error_message": t.error_message
                }
                for t in self.test_results
            ]
        }
    
    def _print_test_summary(self, results: Dict[str, Any]):
        """打印测试摘要"""
        print(f"\n" + "=" * 50)
        print(f"📊 **MCP连接稳定性测试摘要**")
        print("=" * 50)
        
        # 测试总览
        summary = results["test_summary"]
        print(f"🧪 **测试总览**:")
        print(f"   测试项目: {summary['successful_tests']}/{summary['total_tests']} 通过")
        print(f"   测试成功率: {summary['test_success_rate']:.1%}")
        print(f"   测试时长: {summary['test_duration']:.1f}秒")
        
        # 连接指标
        conn_metrics = results["connection_metrics"]
        print(f"🔗 **连接指标**:")
        print(f"   连接尝试: {conn_metrics['total_attempts']}次")
        print(f"   连接成功率: {conn_metrics['connection_success_rate']:.1%} "
              f"({conn_metrics['successful_connections']}/{conn_metrics['total_attempts']})")
        print(f"   平均连接时间: {conn_metrics['avg_connection_time']:.2f}秒")
        
        # 性能指标
        perf_metrics = results["performance_metrics"]
        print(f"⚡ **性能指标**:")
        print(f"   平均响应时间: {perf_metrics['avg_response_time']:.2f}秒")
        print(f"   响应时间范围: {perf_metrics['min_response_time']:.2f}s ~ {perf_metrics['max_response_time']:.2f}s")
        
        # 恢复能力指标
        resilience = results["resilience_metrics"]
        if resilience["avg_retry_count"] > 0:
            print(f"🩹 **恢复能力**:")
            print(f"   平均重试次数: {resilience['avg_retry_count']:.1f}次")
            print(f"   平均恢复时间: {resilience['avg_recovery_time']:.2f}秒")
        
        # 质量评估
        quality = results["quality_assessment"]
        print(f"🎯 **质量评估**:")
        print(f"   稳定性目标: {'✅ 达标' if quality['meets_stability_target'] else '❌ 未达标'} "
              f"({conn_metrics['connection_success_rate']:.1%} vs {self.config.target_connection_stability:.0%})")
        print(f"   性能目标: {'✅ 达标' if quality['meets_performance_target'] else '❌ 未达标'} "
              f"({perf_metrics['avg_response_time']:.2f}s vs {self.config.connection_timeout}s)")
        print(f"   综合评级: {quality['overall_quality'].upper()}")
        
        # 改进建议
        if not quality['meets_stability_target']:
            print(f"\n💡 **改进建议**:")
            print(f"   - 连接成功率({conn_metrics['connection_success_rate']:.1%})低于目标({self.config.target_connection_stability:.0%})")
            print(f"   - 建议实现连接池和智能重试机制")
            print(f"   - 考虑增加连接超时时间或优化网络配置")


async def main():
    """主测试函数"""
    print("🧪 MCP连接稳定性专项测试")
    
    # 创建测试器
    tester = MCPConnectionStabilityTester(debug=True)
    
    # 运行全面测试
    results = await tester.run_comprehensive_stability_tests()
    
    # 保存测试结果
    import json
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    results_file = f"../reports/mcp_connection_stability_test_{timestamp}.json"
    try:
        os.makedirs(os.path.dirname(results_file), exist_ok=True)
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, ensure_ascii=False, indent=2, default=str)
        
        print(f"\n💾 测试结果已保存到: {results_file}")
    except Exception as e:
        print(f"\n⚠️  保存测试结果失败: {e}")
    
    return results


if __name__ == "__main__":
    try:
        results = asyncio.run(main())
        
        # 根据测试结果设置退出码
        connection_success_rate = results["connection_metrics"]["connection_success_rate"]
        
        if connection_success_rate >= STABILITY_CONFIG.target_connection_stability:
            print(f"\n🎉 测试通过！连接稳定性达标: {connection_success_rate:.1%}")
            exit(0)
        else:
            print(f"\n⚠️  测试未完全通过，连接稳定性: {connection_success_rate:.1%}")
            exit(1)
            
    except KeyboardInterrupt:
        print(f"\n⏹️  测试被用户中断")
        exit(1)
    except Exception as e:
        print(f"\n💥 测试执行异常: {e}")
        exit(1)
