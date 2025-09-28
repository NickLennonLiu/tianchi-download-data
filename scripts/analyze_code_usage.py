#!/usr/bin/env python
"""
代码使用情况分析脚本
分析哪些Python文件被使用，哪些可能是冗余的
"""

import os
import re
import json
from pathlib import Path
from typing import Dict, List, Set

class CodeUsageAnalyzer:
    def __init__(self, project_root: str = "."):
        self.project_root = Path(project_root).resolve()
        self.python_files = self._find_python_files()
        self.import_graph = {}
        self.usage_stats = {}
        
    def _find_python_files(self) -> List[Path]:
        """找到所有Python文件"""
        python_files = []
        for path in self.project_root.rglob("*.py"):
            # 排除虚拟环境和缓存目录
            if any(part in path.parts for part in ['venv', '__pycache__', '.venv', 'agent-rca']):
                continue
            python_files.append(path)
        return python_files
    
    def _extract_imports(self, file_path: Path) -> List[str]:
        """提取文件中的导入语句"""
        imports = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            # 匹配import语句
            import_patterns = [
                r'from\s+([\w\.]+)\s+import',  # from xxx import
                r'import\s+([\w\.]+)',         # import xxx
            ]
            
            for pattern in import_patterns:
                matches = re.findall(pattern, content, re.MULTILINE)
                imports.extend(matches)
                
        except Exception as e:
            print(f"⚠️ 读取文件失败 {file_path}: {e}")
            
        return imports
    
    def analyze_usage(self):
        """分析文件使用情况"""
        print("🔍 分析代码使用情况...")
        
        # 构建导入图
        for py_file in self.python_files:
            relative_path = py_file.relative_to(self.project_root)
            imports = self._extract_imports(py_file)
            self.import_graph[str(relative_path)] = imports
            
            # 初始化使用统计
            self.usage_stats[str(relative_path)] = {
                'imported_by': [],
                'imports': imports,
                'file_size': py_file.stat().st_size,
                'line_count': self._count_lines(py_file)
            }
        
        # 分析哪些文件被导入
        for file_path, imports in self.import_graph.items():
            for import_name in imports:
                # 查找对应的本地文件
                possible_paths = self._resolve_import_to_path(import_name)
                for possible_path in possible_paths:
                    if possible_path in self.usage_stats:
                        self.usage_stats[possible_path]['imported_by'].append(file_path)
    
    def _count_lines(self, file_path: Path) -> int:
        """计算文件行数"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                return sum(1 for line in f)
        except:
            return 0
    
    def _resolve_import_to_path(self, import_name: str) -> List[str]:
        """将导入名称解析为可能的文件路径"""
        possible_paths = []
        
        # src.module -> src/module.py
        if import_name.startswith('src.'):
            module_path = import_name.replace('.', '/') + '.py'
            possible_paths.append(module_path)
        
        # 直接模块名
        possible_paths.append(import_name + '.py')
        possible_paths.append('src/' + import_name + '.py')
        
        return possible_paths
    
    def generate_report(self):
        """生成分析报告"""
        print("\n" + "="*80)
        print("📊 代码使用情况分析报告")
        print("="*80)
        
        # 按使用频率排序
        files_by_usage = sorted(
            self.usage_stats.items(),
            key=lambda x: len(x[1]['imported_by']),
            reverse=True
        )
        
        print(f"\n🔍 分析了 {len(self.python_files)} 个Python文件\n")
        
        # 高使用率文件
        high_usage = [f for f in files_by_usage if len(f[1]['imported_by']) >= 2]
        print(f"✅ 高使用率文件 ({len(high_usage)}个):")
        for file_path, stats in high_usage:
            importers = ', '.join(stats['imported_by'][:3])
            if len(stats['imported_by']) > 3:
                importers += f" (+{len(stats['imported_by'])-3}个其他文件)"
            print(f"   📦 {file_path}")
            print(f"      被导入: {len(stats['imported_by'])}次")
            print(f"      导入者: {importers}")
            print(f"      大小: {stats['file_size']}字节, {stats['line_count']}行")
            print()
        
        # 中等使用率文件  
        medium_usage = [f for f in files_by_usage if len(f[1]['imported_by']) == 1]
        print(f"🟡 中等使用率文件 ({len(medium_usage)}个):")
        for file_path, stats in medium_usage:
            print(f"   📄 {file_path}")
            print(f"      被导入: {stats['imported_by'][0]}")
            print(f"      大小: {stats['file_size']}字节, {stats['line_count']}行")
            print()
        
        # 未被使用的文件
        unused = [f for f in files_by_usage if len(f[1]['imported_by']) == 0]
        print(f"❓ 可能未被使用的文件 ({len(unused)}个):")
        for file_path, stats in unused:
            print(f"   🗂️  {file_path}")
            print(f"      大小: {stats['file_size']}字节, {stats['line_count']}行")
            
            # 检查是否是主入口文件
            if self._is_entry_point(file_path):
                print(f"      类型: 🚀 主入口文件")
            elif self._is_test_file(file_path):
                print(f"      类型: 🧪 测试文件")  
            elif stats['line_count'] < 10:
                print(f"      类型: 📄 小文件/配置文件")
            else:
                print(f"      类型: ❓ 可能冗余")
            print()
    
    def _is_entry_point(self, file_path: str) -> bool:
        """判断是否是入口文件"""
        entry_patterns = ['run_', 'main.py', '__main__']
        return any(pattern in file_path for pattern in entry_patterns)
    
    def _is_test_file(self, file_path: str) -> bool:
        """判断是否是测试文件"""
        return 'test' in file_path.lower()
    
    def get_redundant_files(self) -> List[str]:
        """获取可能冗余的文件列表"""
        redundant = []
        for file_path, stats in self.usage_stats.items():
            if (len(stats['imported_by']) == 0 and 
                not self._is_entry_point(file_path) and
                not self._is_test_file(file_path) and
                stats['line_count'] > 10):
                redundant.append(file_path)
        return redundant
    
    def detect_duplicate_functions(self):
        """检测重复的函数定义"""
        print(f"\n🔍 检测重复的函数...")
        
        function_definitions = {}
        
        for py_file in self.python_files:
            try:
                with open(py_file, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # 查找函数定义
                func_pattern = r'def\s+(\w+)\s*\('
                functions = re.findall(func_pattern, content)
                
                for func_name in functions:
                    if func_name not in function_definitions:
                        function_definitions[func_name] = []
                    function_definitions[func_name].append(str(py_file.relative_to(self.project_root)))
                    
            except Exception:
                continue
        
        # 找出重复的函数
        duplicates = {name: files for name, files in function_definitions.items() if len(files) > 1}
        
        if duplicates:
            print(f"🔴 发现 {len(duplicates)} 个重复的函数:")
            for func_name, files in duplicates.items():
                print(f"   函数: {func_name}")
                for file_path in files:
                    print(f"      - {file_path}")
                print()
        else:
            print("✅ 未发现明显重复的函数")
    
    def generate_cleanup_suggestions(self):
        """生成清理建议"""
        print(f"\n💡 清理建议:")
        print("-" * 50)
        
        redundant_files = self.get_redundant_files()
        if redundant_files:
            print(f"🗑️  可考虑删除的文件 ({len(redundant_files)}个):")
            for file_path in redundant_files:
                stats = self.usage_stats[file_path]
                print(f"   - {file_path} ({stats['line_count']}行)")
            print()
        
        # 检查空文件
        empty_files = [f for f, stats in self.usage_stats.items() 
                      if stats['line_count'] <= 1 and stats['file_size'] < 50]
        if empty_files:
            print(f"📄 可删除的空文件 ({len(empty_files)}个):")
            for file_path in empty_files:
                print(f"   - {file_path}")
            print()
        
        # 检查大型未使用文件
        large_unused = [f for f, stats in self.usage_stats.items()
                       if len(stats['imported_by']) == 0 and stats['line_count'] > 100
                       and not self._is_entry_point(f)]
        if large_unused:
            print(f"⚠️  大型未使用文件需要重点关注 ({len(large_unused)}个):")
            for file_path in large_unused:
                stats = self.usage_stats[file_path]
                print(f"   - {file_path} ({stats['line_count']}行, {stats['file_size']}字节)")
            print()

def main():
    print("🚀 启动代码使用情况分析...")
    
    analyzer = CodeUsageAnalyzer()
    analyzer.analyze_usage()
    analyzer.generate_report()
    analyzer.detect_duplicate_functions()
    analyzer.generate_cleanup_suggestions()
    
    print(f"\n✅ 分析完成！")
    print(f"💡 建议查看生成的报告，确认哪些文件可以安全删除。")

if __name__ == "__main__":
    main()
