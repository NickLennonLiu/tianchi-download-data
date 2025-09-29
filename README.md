# Agent Example

这是一个基于LangChain的智能代理示例项目，用于故障诊断和分析。

## 系统要求

- **Python版本**: >= 3.11 (推荐使用Python 3.11或更高版本)
- **操作系统**: macOS, Linux, Windows

## 安装和设置

### 1. 创建虚拟环境

```bash
# 使用Python 3.11+创建虚拟环境
python3.11 -m venv venv

# 激活虚拟环境
source venv/bin/activate  # macOS/Linux
# 或
venv\Scripts\activate     # Windows
```

### 2. 安装依赖

使用 [uv](https://github.com/astral-sh/uv) 同步项目依赖：

```bash
uv sync
```

### 3. 设置环境变量

```bash
# 设置OpenAI API密钥
export OPENAI_API_KEY="your-api-key-here"

# 设置API基础URL (可选，默认为阿里云DashScope)
export OPENAI_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
```

## 运行项目

### 🚀 方法1: 全量A榜批量对比分析 (新功能，推荐)

支持ReactAgent vs AIOps引擎的全面性能对比分析：

#### **完整版 (需要可视化依赖)**
```bash
# 先安装可视化依赖
uv add matplotlib pandas seaborn numpy

# 全量A榜批量对比分析 (推荐本地模式)
python run_comparative_rca.py dataset/A榜题目.jsonl --local-mode

# 查看详细帮助
python run_comparative_rca.py --help

# 单个问题测试
python run_comparative_rca.py --single --local-mode
```

**完整版输出:**
- 📊 F1分数准确率对比
- ⏱️ 执行时间性能分析  
- 📈 可视化图表 (`charts/` 目录)
- 📋 详细分析报告 (`reports/` 目录)

#### **简化版 (无需可视化依赖)**
如果遇到 `ModuleNotFoundError: No module named 'matplotlib'` 错误：

```bash
# 使用简化版 (不生成图表)
python run_comparative_rca_simple.py dataset/A榜题目.jsonl --local-mode

# 单个问题测试
python run_comparative_rca_simple.py --single --local-mode
```

**简化版输出:**
- 📊 F1分数准确率对比
- ⏱️ 执行时间性能分析
- 📋 JSON格式详细数据 (`reports/` 目录)

> 💡 **依赖包安装指导**: 参考 [INSTALL_DEPENDENCIES.md](INSTALL_DEPENDENCIES.md)

### 方法2: 单模式RCA分析

```bash
# ReactAgent模式 (默认)
python run_aiops_rca.py --single --local-mode

# AIOps引擎模式  
python run_aiops_rca.py --single --aiops-engine --local-mode

# 批量分析
python run_aiops_rca.py dataset/A榜题目.jsonl --local-mode
```

### 方法3: 使用运行脚本

```bash
python run.py
```

### 方法4: 直接运行main.py

```bash
# 设置Python路径
export PYTHONPATH=$(pwd)

# 运行主程序
python src/main.py --help
```

## 可观测性接入（ARMS）

参考[手动安装Python探针](https://help.aliyun.com/zh/arms/application-monitoring/user-guide/manually-install-the-python-probe#2252f3a2c1i3z)文档，设置环境变量：
```bash
export ARMS_APP_NAME=your_app_name
export ARMS_REGION_ID=your_region_id
export ARMS_LICENSE_KEY=your_license_key
```

使用 `aliyun-instrument` 启动应用：
```bash
aliyun-instrument python run_aiops_rca.py --single --local-mode
```

详细使用方法：[LLM 大语言模型应用/推理服务接入 ARMS](https://help.aliyun.com/zh/arms/application-monitoring/user-guide/use-the-arms-agent-for-python-to-monitor-llm-applications)

## 项目结构

```
agent-example/
├── src/                           # 源代码目录
│   ├── agents/                    # 专门的数据采集代理
│   │   ├── log_agent.py          # 日志数据采集
│   │   ├── metric_agent.py       # 指标数据采集  
│   │   └── trace_agent.py        # 链路数据采集
│   ├── aiops_engine/             # AIOps分析引擎
│   │   ├── aiops_rca_engine.py   # 主引擎
│   │   ├── anomaly_detection.py  # 异常检测
│   │   ├── expert_rules.py       # 专家规则
│   │   └── integration_adapter.py# 集成适配器
│   ├── mcp/                      # MCP客户端
│   │   └── minimal_mcp_client.py # 简化MCP客户端
│   ├── utils/                    # 工具函数
│   │   ├── evidence_chain.py     # 证据链
│   │   └── local_data_loader.py  # 本地数据加载
│   ├── __init__.py
│   ├── main.py                   # 主程序入口
│   ├── config.py                 # 配置和客户端设置
│   ├── agent.py                  # 智能代理实现
│   ├── react_agent.py            # ReAct代理 (支持异常分析)
│   ├── enhanced_agent.py         # 增强代理
│   ├── driver.py                 # 驱动逻辑
│   ├── tools.py                  # 工具定义
│   ├── syntax.py                 # 数据模型定义
│   └── prompts.py                # 提示词模板
├── dataset/                      # 数据集目录
│   ├── A榜题目.jsonl            # A榜测试题目
│   ├── B榜答案.jsonl            # B榜标准答案
│   └── input.jsonl              # 输入数据
├── docs/                         # 文档目录
│   ├── BATCH_COMPARATIVE_ANALYSIS_GUIDE.md  # 批量对比分析指南
│   ├── DUAL_MODE_RCA_GUIDE.md              # 双模式RCA指南
│   └── OUTPUT_FORMAT_FIX.md                # 输出格式修复说明
├── scripts/                      # 脚本目录
│   ├── test_batch_comparative.py # 批量对比测试
│   ├── test_dual_mode.py         # 双模式测试
│   └── ...                       # 其他测试脚本
├── charts/                       # 图表输出目录 (运行后生成)
├── reports/                      # 报告输出目录 (运行后生成)  
├── logs/                         # 日志目录 (运行后生成)
├── results/                      # 结果目录 (运行后生成)
├── run_aiops_rca.py              # 单模式RCA运行脚本
├── run_comparative_rca.py        # 🆕 批量对比分析脚本
├── verify_batch_comparative.py   # 功能验证脚本
├── BATCH_COMPARATIVE_USAGE.md    # 快速使用指南
├── requirements.txt              # Python依赖 (新增可视化库)
├── pyproject.toml               # 项目配置
├── run.py                       # 运行脚本
└── README.md                    # 项目说明
```

## 功能特性

- **🆕 批量对比分析**: ReactAgent vs AIOps引擎全量A榜性能对比
- **📊 可视化图表**: F1分数、执行时间、成功率等多维度图表  
- **📋 详细报告**: Markdown和JSON格式的综合分析报告
- **🎯 双模式RCA**: 支持ReactAgent智能推理和AIOps专家规则两种方法
- **🔍 故障诊断**: 使用智能代理进行系统故障分析和根因定位
- **🔧 多模式支持**: 支持ReAct模式和Plan-Execute模式
- **🌐 MCP集成**: 集成Model Context Protocol (MCP) 客户端
- **📝 结构化输出**: 生成结构化的分析结果和证据链
- **⚡ 本地模式**: 支持本地数据缓存，提升分析速度和稳定性

## 使用示例

```bash
# 运行ReAct模式
python src/main.py --mode react --input dataset/input.jsonl

# 运行Plan-Execute模式
python src/main.py --mode plan-execute --input dataset/input.jsonl
```

## 注意事项

1. **Python版本兼容性**: 此项目需要Python 3.11+，某些依赖包在较低版本中不可用
2. **依赖包**: 某些包可能需要特定的Python版本，如遇到安装问题请检查Python版本
3. **环境变量**: 确保正确设置了所需的API密钥和配置
4. **MCP服务**: 项目依赖MCP服务，确保相关服务可用

## 故障排除

### 常见问题

1. **ModuleNotFoundError**: 检查Python版本和依赖安装
2. **Import错误**: 确保使用正确的Python版本 (3.11+)
3. **API错误**: 检查环境变量设置

### 获取帮助

如果遇到问题，请检查：
- Python版本是否符合要求
- 所有依赖是否正确安装
- 环境变量是否正确设置
- 网络连接是否正常

## 开发说明

此项目使用以下主要技术栈：
- LangChain: 智能代理框架
- Pydantic: 数据验证和序列化
- OpenTelemetry: 可观测性
- MCP: 模型上下文协议
