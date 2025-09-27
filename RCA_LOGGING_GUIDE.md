# 🔍 AIOps RCA完整日志保存指南

## 📖 概述

本指南提供了4种方法来将 `python run_aiops_rca.py --single` 的完整日志保存到本地文件。

---

## 🎯 **方法1：修改后的脚本（推荐）**

**特点**：✅ 同时显示控制台输出和保存到文件，✅ 自动生成时间戳文件名，✅ 详细的调试信息

```bash
cd /Users/wenxidao/Documents/01工程代码/01Agent/cmsmcp/agent-langchain/agent-example
python run_aiops_rca.py --single
```

**输出位置**：
- 控制台：实时显示分析进度
- 日志文件：`logs/aiops_rca_YYYYMMDD_HHMMSS.log`
- 结果文件：`results/rca_result_*_YYYYMMDD_HHMMSS.json`（包含日志文件路径）

**示例输出**：
```
📝 日志将同时输出到控制台和文件: logs/aiops_rca_20250926_194523.log
🎯 开始RCA分析: test_001
   📅 时间范围: 2025-08-28 20:45:02 ~ 2025-08-28 20:50:02
   ...（完整分析过程）...
💾 结果已保存至: results/rca_result_test_001_20250926_194523.json
📝 完整日志已保存至: logs/aiops_rca_20250926_194523.log
```

---

## 🚀 **方法2：使用Shell脚本**

### 2a. 便捷脚本（推荐用于演示）
```bash
cd /Users/wenxidao/Documents/01工程代码/01Agent/cmsmcp/agent-langchain/agent-example
./run_rca_with_logs.sh
```

### 2b. 使用tee命令（同时显示和保存）
```bash
./run_rca_tee.sh
```

### 2c. 使用重定向（仅保存到文件）
```bash
./run_rca_redirect.sh
```

---

## ⚡ **方法3：直接命令行重定向**

### 3a. 仅保存到文件
```bash
cd /Users/wenxidao/Documents/01工程代码/01Agent/cmsmcp/agent-langchain/agent-example
python run_aiops_rca.py --single > logs/rca_$(date +%Y%m%d_%H%M%S).log 2>&1
```

### 3b. 同时显示和保存（使用tee）
```bash
python run_aiops_rca.py --single 2>&1 | tee logs/rca_$(date +%Y%m%d_%H%M%S).log
```

---

## 🔍 **方法4：临时环境变量控制**

```bash
# 设置更详细的调试级别
export PYTHONUNBUFFERED=1
export MCP_DEBUG=true

python run_aiops_rca.py --single 2>&1 | tee logs/rca_debug_$(date +%Y%m%d_%H%M%S).log
```

---

## 📊 **日志文件说明**

### 日志内容包括：
- ✅ **并行数据收集**：三个agents的MCP调用详情
- ✅ **异常检测分析**：发现的异常和模式
- ✅ **服务关联分析**：服务间关系分析
- ✅ **专家规则评分**：规则引擎的评分过程
- ✅ **执行时间统计**：各阶段耗时
- ✅ **数据质量评估**：数据完整性和可靠性

### 日志文件格式：
```
2025-09-26 19:45:23,456 - src.aiops_engine.parallel_data_coordinator - INFO - ✅ 三个数据采集agents初始化完成
2025-09-26 19:45:23,457 - src.aiops_engine.aiops_rca_engine - INFO - 🚀 开始AIOps根因分析 [RCA_1727348723]
2025-09-26 19:45:23,458 - src.aiops_engine.aiops_rca_engine - INFO -    📅 时间范围: 2025-08-28 20:45:02 ~ 2025-08-28 20:50:02
...
```

---

## 🔧 **自定义日志级别**

如需更详细的日志，可以修改 `run_aiops_rca.py` 中的日志级别：

```python
# 将 INFO 改为 DEBUG 获取更详细信息
logger.setLevel(logging.DEBUG)
console_handler.setLevel(logging.DEBUG)
```

---

## 📁 **文件目录结构**

```
项目根目录/
├── logs/                           # 日志文件目录
│   ├── aiops_rca_20250926_194523.log
│   ├── aiops_rca_tee_20250926_195012.log
│   └── ...
├── results/                        # 结果文件目录
│   ├── rca_result_test_001_*.json
│   └── ...
├── run_aiops_rca.py               # 主运行脚本
├── run_rca_with_logs.sh           # Shell便捷脚本
├── run_rca_tee.sh                 # tee命令脚本
└── run_rca_redirect.sh            # 重定向脚本
```

---

## 🎯 **推荐使用顺序**

1. **首次测试**：使用方法1 `python run_aiops_rca.py --single`
2. **演示场景**：使用 `./run_rca_with_logs.sh`
3. **生产环境**：使用 `./run_rca_tee.sh`
4. **批量分析**：使用方法3b的tee命令

---

## ⚠️ **注意事项**

- 日志文件会占用磁盘空间，建议定期清理旧日志
- 如果MCP连接有问题，日志中会有详细的错误信息
- DEBUG级别的日志会非常详细，文件可能较大
- 日志文件使用UTF-8编码，支持中文字符

现在您可以使用任何一种方法来保存完整的日志了！推荐从**方法1**开始。
