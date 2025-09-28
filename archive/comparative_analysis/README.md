# 对比分析历史结果归档

本目录包含已删除的`run_comparative_rca.py`产生的历史分析结果。

## 文件说明
- `batch_comparative_*.md` - 批量对比分析报告
- `batch_comparative_*.json` - 批量对比分析结果数据

## 归档时间
2025-09-28

## 背景说明
这些文件来自于已删除的双模式对比分析功能，该功能用于对比ReactAgent与传统AIOps引擎的性能差异。

## 备注  
- 这些文件仅作历史参考保存
- 新的RCA分析请使用`run_aiops_rca.py`
- 如需对比分析，可通过`run_aiops_rca.py`的`--aiops-engine`参数切换引擎模式

## 相关清理工作
- 已删除: `run_comparative_rca.py` (双模式对比分析脚本)
- 已删除: `BATCH_COMPARATIVE_USAGE.md` (使用说明文档)
- 已删除: `scripts/run_evaluation.py` (评估脚本，功能已整合)
- 已归档: 本目录中的历史结果文件
