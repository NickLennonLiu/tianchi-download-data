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

```bash
pip install -r requirements.txt
```

### 3. 设置环境变量

```bash
# 设置OpenAI API密钥
export OPENAI_API_KEY="your-api-key-here"

# 设置API基础URL (可选，默认为阿里云DashScope)
export OPENAI_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
```

## 运行项目

### 方法1: 使用运行脚本 (推荐)

```bash
python run.py
```

### 方法2: 直接运行main.py

```bash
# 设置Python路径
export PYTHONPATH=$(pwd)

# 运行主程序
python src/main.py --help
```

## 项目结构

```
agent-example/
├── src/
│   ├── __init__.py
│   ├── main.py          # 主程序入口
│   ├── config.py        # 配置和客户端设置
│   ├── agent.py         # 智能代理实现
│   ├── react_agent.py   # ReAct代理实现
│   ├── driver.py        # 驱动逻辑
│   ├── tools.py         # 工具定义
│   ├── syntax.py        # 数据模型定义
│   └── prompts.py       # 提示词模板
├── requirements.txt     # Python依赖
├── pyproject.toml      # 项目配置
├── run.py              # 运行脚本
└── README.md           # 项目说明
```

## 功能特性

- **故障诊断**: 使用智能代理进行系统故障分析和根因定位
- **多模式支持**: 支持ReAct模式和Plan-Execute模式
- **MCP集成**: 集成Model Context Protocol (MCP) 客户端
- **结构化输出**: 生成结构化的分析结果和证据链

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
