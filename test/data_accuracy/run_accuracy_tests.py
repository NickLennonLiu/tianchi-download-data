#!/usr/bin/env python
"""
数据准确性测试运行器
一键运行所有数据准确性评估
"""

import sys
import os
import subprocess
from datetime import datetime

# 添加项目路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
sys.path.append(project_root)


class AccuracyTestRunner:
    """准确性测试运行器"""
    
    def __init__(self):
        self.project_root = project_root
        self.test_scripts = [
            {
                'name': 'Agent功能验证测试',
                'script': 'test/data_accuracy/test_agent_functionality.py',
                'description': '验证三个Agent的核心功能和数据结构'
            },
            {
                'name': '数据完整性评估测试', 
                'script': 'test/data_accuracy/test_updated_data_completeness.py',
                'description': '评估数据完整性和质量评分'
            }
        ]
        
        print("🧪 数据准确性测试运行器")
        print("="*50)
        print(f"📁 项目根目录: {self.project_root}")
        print(f"📋 可用测试: {len(self.test_scripts)}个")
    
    def run_script(self, script_info: dict) -> dict:
        """运行单个测试脚本"""
        script_path = os.path.join(self.project_root, script_info['script'])
        
        print(f"\n🚀 运行测试: {script_info['name']}")
        print(f"📄 脚本: {script_info['script']}")
        print(f"📝 说明: {script_info['description']}")
        print("-" * 40)
        
        start_time = datetime.now()
        
        try:
            # 切换到项目根目录运行
            result = subprocess.run(
                [sys.executable, script_path],
                cwd=self.project_root,
                capture_output=True,
                text=True,
                timeout=300  # 5分钟超时
            )
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            success = result.returncode == 0
            
            print(f"\n{'✅' if success else '❌'} 测试完成: {script_info['name']}")
            print(f"⏱️  执行时间: {duration:.2f}秒")
            
            if success:
                print(f"📤 标准输出:")
                print(result.stdout[-1000:])  # 只显示最后1000字符
            else:
                print(f"❌ 错误信息:")
                print(result.stderr[-1000:])
            
            return {
                'name': script_info['name'],
                'success': success,
                'duration': duration,
                'stdout': result.stdout,
                'stderr': result.stderr,
                'returncode': result.returncode
            }
            
        except subprocess.TimeoutExpired:
            print(f"⏰ 测试超时: {script_info['name']}")
            return {
                'name': script_info['name'],
                'success': False,
                'duration': 300.0,
                'error': 'Timeout after 5 minutes',
                'returncode': -1
            }
            
        except Exception as e:
            print(f"❌ 运行异常: {e}")
            return {
                'name': script_info['name'],
                'success': False,
                'duration': 0.0,
                'error': str(e),
                'returncode': -1
            }
    
    def run_all_tests(self) -> dict:
        """运行所有测试"""
        print("\n🎯 开始运行所有数据准确性测试")
        print("="*50)
        
        overall_start = datetime.now()
        results = []
        
        for script_info in self.test_scripts:
            result = self.run_script(script_info)
            results.append(result)
        
        overall_end = datetime.now()
        total_duration = (overall_end - overall_start).total_seconds()
        
        # 统计结果
        successful_tests = [r for r in results if r['success']]
        success_rate = len(successful_tests) / len(results) if results else 0.0
        
        print("\n" + "="*50)
        print("🎉 所有测试完成！")
        print("="*50)
        
        print(f"📊 测试总结:")
        print(f"   ✅ 成功: {len(successful_tests)}/{len(results)}")
        print(f"   📈 成功率: {success_rate:.1%}")
        print(f"   ⏱️  总时间: {total_duration:.2f}秒")
        
        print(f"\n📋 详细结果:")
        for result in results:
            status = "✅ 通过" if result['success'] else "❌ 失败"
            print(f"   {result['name']}: {status} ({result['duration']:.1f}s)")
        
        final_result = {
            'timestamp': overall_end.isoformat(),
            'total_duration': total_duration,
            'success_rate': success_rate,
            'individual_results': results
        }
        
        # 保存总结果
        import json
        summary_file = os.path.join(
            self.project_root, 
            "test", 
            "reports", 
            f"accuracy_test_summary_{overall_end.strftime('%Y%m%d_%H%M%S')}.json"
        )
        
        os.makedirs(os.path.dirname(summary_file), exist_ok=True)
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump(final_result, f, ensure_ascii=False, indent=2)
        
        print(f"📄 总结报告保存至: {summary_file}")
        
        return final_result
    
    def run_interactive(self):
        """交互模式运行"""
        print("\n🎮 交互模式")
        print("选择要运行的测试：")
        
        for i, script_info in enumerate(self.test_scripts, 1):
            print(f"  {i}. {script_info['name']}")
            print(f"     {script_info['description']}")
        
        print(f"  {len(self.test_scripts) + 1}. 运行所有测试")
        print(f"  0. 退出")
        
        try:
            choice = int(input("\n请选择 (0-{}): ".format(len(self.test_scripts) + 1)))
            
            if choice == 0:
                print("👋 退出测试")
                return
            elif choice == len(self.test_scripts) + 1:
                self.run_all_tests()
            elif 1 <= choice <= len(self.test_scripts):
                script_info = self.test_scripts[choice - 1]
                result = self.run_script(script_info)
                
                if result['success']:
                    print("\n✅ 测试成功完成！")
                else:
                    print("\n❌ 测试失败，请检查错误信息")
            else:
                print("❌ 无效选择")
                
        except ValueError:
            print("❌ 请输入有效数字")
        except KeyboardInterrupt:
            print("\n👋 用户取消")


def main():
    """主函数"""
    runner = AccuracyTestRunner()
    
    # 检查命令行参数
    if len(sys.argv) > 1:
        if sys.argv[1] == '--all':
            # 运行所有测试
            runner.run_all_tests()
        elif sys.argv[1] == '--interactive' or sys.argv[1] == '-i':
            # 交互模式
            runner.run_interactive()
        elif sys.argv[1] == '--help' or sys.argv[1] == '-h':
            print("📖 使用说明:")
            print("  python test/data_accuracy/run_accuracy_tests.py          # 交互模式")
            print("  python test/data_accuracy/run_accuracy_tests.py --all   # 运行所有测试")
            print("  python test/data_accuracy/run_accuracy_tests.py -i      # 交互模式")
            print("  python test/data_accuracy/run_accuracy_tests.py -h      # 帮助信息")
        else:
            print(f"❌ 未知参数: {sys.argv[1]}")
            print("使用 --help 查看帮助信息")
    else:
        # 默认交互模式
        runner.run_interactive()


if __name__ == "__main__":
    main()
