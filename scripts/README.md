# 脚本工具目录

本目录包含各种可执行脚本和工具程序。

## 脚本文件

### 数据相关脚本
- **data_exploration.py** - 数据探索和分析脚本
- **test_mcp_connection.py** - MCP连接测试工具

### 系统运行脚本  
- **demo_aiops_upgrade.py** - AIOps升级演示脚本
- **real_data_rca_runner.py** - 真实数据RCA运行脚本

### 测试脚本
- **test_aiops_engine.py** - AIOps引擎测试脚本

## 使用方法

大部分脚本可以直接在项目根目录运行：

```bash
# 数据探索
python scripts/data_exploration.py

# MCP连接测试
python scripts/test_mcp_connection.py  

# AIOps演示
python scripts/demo_aiops_upgrade.py

# 真实数据RCA
python scripts/real_data_rca_runner.py
```

## 脚本分类

- **工具脚本** - 用于调试、测试、数据分析的辅助工具
- **演示脚本** - 用于展示系统功能的示例程序
- **运行脚本** - 执行特定任务的自动化脚本
- **测试脚本** - 独立的功能测试程序

## 开发规范

- 所有脚本都应包含清晰的使用说明和参数描述
- 脚本应具有良好的错误处理和日志输出
- 可重复执行的脚本应支持命令行参数配置
- 复杂的脚本应拆分为多个模块便于维护
