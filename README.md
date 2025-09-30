# 🧠 AIOps 智能根因分析系统

<div align="center">

**基于LangChain的企业级故障诊断与根因分析平台**

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)](https://www.python.org/)
[![LangChain](https://img.shields.io/badge/LangChain-Latest-green.svg)](https://langchain.com/)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](LICENSE)

*智能化微服务故障诊断 | 双模式分析架构 | 企业级可观测性*

</div>

---

## 🎯 系统概述

### 核心能力

本系统是一个**基于人工智能的根因分析平台**，专门用于微服务环境中的故障自动诊断。通过深度整合**多源监控数据**、**智能异常检测**和**LLM推理能力**，实现从故障发现到根因定位的全自动化分析。

### 关键特性

- 🤖 **双模式智能分析**: ReactAgent智能推理 + AIOps专家规则
- ⚡ **并行数据收集**: 高效获取K8s、APM、日志、链路等多维数据  
- 🧪 **统计异常检测**: 基于统计学方法的精准异常识别
- 🔄 **本地/云端模式**: 支持MCP实时模式和本地缓存模式
- 📊 **完整评估体系**: F1分数、可视化图表、详细分析报告
- 🎨 **可视化分析**: 自动生成性能图表和趋势分析

---

## 🏗️ 系统架构

### 整体架构图

```mermaid
graph TB
    A[📊 监控数据源] --> B[🚀 并行数据收集器]
    B --> C[🔍 异常检测引擎]
    C --> D{🧠 分析模式选择}
    
    D -->|ReactAgent模式| E[🤖 LLM智能推理]
    D -->|AIOps模式| F[🔧 专家规则引擎]
    
    E --> G[📋 结构化结果]
    F --> G
    G --> H[📊 评估与可视化]
    
    subgraph "数据层"
        A
        B
    end
    
    subgraph "算法层"  
        C
        F
    end
    
    subgraph "智能层"
        E
        D
    end
    
    subgraph "应用层"
        G
        H
    end
```

### 核心组件

#### 📡 数据收集层
- **并行数据协调器** (`ParallelDataCoordinator`): 高效并行收集多源监控数据
- **数据适配器**: 支持K8s指标、APM指标、日志、链路追踪
- **本地缓存**: 支持离线分析和数据一致性保证

#### 🔬 算法分析层
- **异常检测引擎** (`AnomalyDetectionEngine`): 基于统计学的智能异常识别
- **关联分析引擎** (`CorrelationAnalysisEngine`): 服务间依赖关系分析
- **专家规则引擎** (`ExpertRulesEngine`): 运维专家经验编码

#### 🧠 智能推理层
- **ReactAgent**: 基于异常数据的LLM智能推理
- **分析工作流**: LangGraph驱动的结构化分析流程
- **因果推理**: 从症状到根因的逻辑推理链

---

## ⚡ 快速开始

### 环境要求

- **Python**: 3.11+ (推荐 3.11 或更高版本)
- **操作系统**: macOS / Linux / Windows
- **内存**: 建议 8GB+
- **GPU**: 可选，用于加速LLM推理

### 安装步骤

#### 1. 创建虚拟环境

```bash
# 创建Python 3.11+虚拟环境
python3.11 -m venv venv

# 激活虚拟环境
source venv/bin/activate  # macOS/Linux
# 或
venv\Scripts\activate     # Windows
```

#### 2. 安装依赖

```bash
# 安装基础依赖
pip install -r requirements.txt

# 可选：安装可视化依赖
pip install matplotlib pandas seaborn numpy
```

#### 3. 配置环境变量

```bash
# 设置OpenAI API密钥 (支持阿里云DashScope)
export OPENAI_API_KEY="your-api-key-here"

# 可选：设置API基础URL
export OPENAI_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
```

---

## 🚀 使用指南

### 核心功能：智能根因分析

#### 方式1: 单问题分析 (推荐入门)

```bash
# ReactAgent智能推理模式 (默认)
python run_aiops_rca.py --single --local-mode

# AIOps专家规则模式
python run_aiops_rca.py --single --aiops-engine --local-mode

# 指定问题ID分析
python run_aiops_rca.py --single --problem-id 004 --local-mode
```

#### 方式2: 批量分析

```bash
# 批量分析A榜题目 (ReactAgent模式)
python run_aiops_rca.py dataset/A榜题目.jsonl --local-mode

# 批量分析 (AIOps引擎模式)
python run_aiops_rca.py dataset/A榜题目.jsonl --aiops-engine --local-mode
```

#### 方式3: 演示模式

```bash
# 运行内置演示案例
python run_aiops_rca.py --demo --local-mode
```

### 高级功能：性能评估

#### 自动化评分分析

```bash
# 评估所有结果文件
python evaluate_results.py dataset/ground_truth.jsonl results/

# 生成可视化图表
python generate_evaluation_charts.py
```

#### 查看评估报告

- **详细报告**: `evaluation_report_*.json` - 完整的JSON格式评估数据
- **可视化图表**: `evaluation_charts/` - 5种分析图表
- **性能摘要**: 控制台直接显示核心指标

---

## 📊 输出结果解读

### 分析结果文件

每次分析会生成以下文件：

```bash
results/
├── rca_result_{problem_id}_{timestamp}.json  # 结构化分析结果
logs/  
├── aiops_rca_{timestamp}.log                 # 详细执行日志
evaluation_charts/
├── performance_summary.png                   # 性能摘要图表
├── f1_score_distribution.png                # F1分数分布
└── ...                                       # 更多分析图表
```

### 结果格式说明

```json
{
  "problem_id": "004",
  "time_range": "2025-08-28 20:45:02 ~ 2025-08-28 20:50:02",
  "execution_time": 73.149245,
  "root_causes": ["payment.Failure"],
  "evidences": [
    "基于错误突发检测，payment服务出现关键性延迟和错误爆发..."
  ],
  "analysis_timestamp": "2025-09-28T16:16:55.281959"
}
```

---

## 🔧 双模式分析详解

### ReactAgent 智能推理模式 (推荐)

```
数据收集 → 异常检测 → LLM智能推理 → 结果输出
```

**特点**:
- ✅ 基于异常数据的灵活推理
- ✅ 强大的因果关系分析能力  
- ✅ 适应性强，处理复杂故障场景
- ✅ 自然语言解释，可解释性好

**适用场景**: 复杂故障、新型故障模式、需要灵活推理

### AIOps 专家规则模式

```
数据收集 → 异常检测 → 关联分析 → 专家规则评分 → 结果优化
```

**特点**:
- ✅ 基于专家经验的确定性逻辑
- ✅ 高可解释性和一致性
- ✅ 快速响应，计算效率高
- ✅ 适合已知故障模式

**适用场景**: 常见故障、标准化环境、高可用性要求

---

## 📈 性能基准

基于37个已完成问题的最新评估结果：

| 指标 | 数值 | 状态 |
|------|------|------|
| **平均F1分数** | 10.36% | 🟡 持续改进中 |
| **完美匹配率** | 5.41% | 🟢 有2个完美案例 |
| **分析覆盖率** | 18.9% | 🔄 逐步扩大中 |
| **平均响应时间** | ~80秒 | ⚡ 性能良好 |

### 成功案例展示

- **Problem 098**: payment.Failure (F1=1.000) 🏆 
- **Problem 131**: cart.Failure (F1=1.000) 🏆
- **Problem 017**: quote.cpu (F1=0.667) ⭐

---

## 📁 项目结构

```
aiops-rca-system/
├── 🎯 核心入口
│   ├── run_aiops_rca.py              # 主分析入口
│   ├── evaluate_results.py           # 自动化评分
│   └── generate_evaluation_charts.py # 可视化生成
│
├── 📚 源代码 (src/)
│   ├── 🧠 智能层
│   │   ├── enhanced_agent.py         # 智能分发器
│   │   ├── react_agent.py           # ReactAgent推理
│   │   └── agent.py                 # 基础代理逻辑
│   │
│   ├── 🔬 算法层 (aiops_engine/)
│   │   ├── aiops_rca_engine.py      # AIOps主引擎
│   │   ├── anomaly_detection.py     # 异常检测引擎
│   │   ├── expert_rules.py          # 专家规则引擎
│   │   └── parallel_data_coordinator.py # 并行数据收集
│   │
│   ├── 📊 数据层 (agents/)
│   │   ├── log_agent.py             # 日志数据采集
│   │   ├── metric_agent.py          # 指标数据采集
│   │   └── trace_agent.py           # 链路数据采集
│   │
│   └── 🛠️ 工具层
│       ├── tools.py                 # 分析工具集
│       ├── syntax.py                # 数据模型
│       └── config.py                # 配置管理
│
├── 📊 数据集 (dataset/)
│   ├── A榜题目.jsonl               # 测试数据集
│   ├── ground_truth.jsonl          # 标准答案
│   └── B榜答案.jsonl               # 参考答案
│
├── 📈 输出目录
│   ├── results/                     # 分析结果
│   ├── logs/                        # 执行日志  
│   ├── evaluation_charts/           # 可视化图表
│   └── data/                        # 缓存数据
│
└── 📖 文档 (docs/)
    ├── DUAL_MODE_RCA_GUIDE.md      # 双模式分析指南
    ├── CODE_ARCHITECTURE_ANALYSIS.md # 架构分析
    └── LATEST_RCA_EVALUATION_REPORT.md # 最新评估报告
```

---

## 🔍 核心技术栈

### 基础框架
- **[LangChain](https://langchain.com/)** - 智能代理框架和工作流编排
- **[LangGraph](https://github.com/langchain-ai/langgraph)** - 状态机和复杂工作流
- **[Pydantic](https://pydantic.dev/)** - 数据验证和序列化

### AI/ML能力  
- **大语言模型**: 支持OpenAI、阿里云DashScope等
- **统计分析**: NumPy基础统计异常检测
- **因果推理**: 基于LLM的逻辑推理链

### 数据处理
- **并行处理**: AsyncIO高并发数据收集
- **多源集成**: K8s、APM、日志、链路追踪
- **本地缓存**: 支持离线分析和数据一致性

### 可观测性
- **OpenTelemetry** - 分布式追踪和监控
- **结构化日志** - 完整的执行过程记录
- **性能指标** - 响应时间和资源使用监控

---

## 🛠️ 高级配置

### 本地模式 vs MCP模式

**本地模式** (推荐):
```bash
python run_aiops_rca.py --single --local-mode
```
- ✅ 更快的分析速度 (无网络延迟)
- ✅ 更好的数据一致性
- ✅ 支持离线分析
- ✅ 降低外部依赖

**MCP模式**:
```bash  
python run_aiops_rca.py --single
```
- ✅ 实时数据获取
- ✅ 最新监控状态
- ⚠️ 需要MCP服务可用

### 调试和开发

```bash
# 开启详细调试日志
python run_aiops_rca.py --single --debug --local-mode

# 查看系统配置
python -c "from src.config import *; print_config()"

# 验证数据连接
python scripts/test_mcp_connection.py
```

---

## 📚 使用场景

### 🏢 企业生产环境
- **微服务故障诊断**: 快速定位服务间依赖问题
- **性能瓶颈分析**: 识别CPU、内存、网络瓶颈
- **容量规划**: 基于历史故障数据优化资源配置

### 🔬 研发测试环境  
- **自动化测试**: 集成到CI/CD流水线中
- **故障模拟**: 混沌工程中的根因验证
- **性能基准**: 新版本发布前的稳定性评估

### 📊 运维监控平台
- **智能告警**: 从异常检测到根因定位的全链路
- **知识沉淀**: 将专家经验转化为自动化规则
- **趋势分析**: 识别故障模式和预防性维护

---

## 🚨 故障排除

### 常见问题

#### 1. 导入错误
```bash
ModuleNotFoundError: No module named 'langchain'
```
**解决方案**: 检查Python版本(需要3.11+)并重新安装依赖
```bash
python --version  # 确认版本
pip install -r requirements.txt
```

#### 2. API连接问题
```bash
OpenAI API Error: Invalid API key
```
**解决方案**: 检查环境变量设置
```bash
echo $OPENAI_API_KEY  # 验证API密钥
export OPENAI_API_KEY="your-valid-key"
```

#### 3. 可视化依赖缺失
```bash
ModuleNotFoundError: No module named 'matplotlib'
```
**解决方案**: 安装可视化依赖
```bash
pip install matplotlib pandas seaborn numpy
```

#### 4. 内存不足
```bash
OutOfMemoryError: Unable to allocate memory
```
**解决方案**: 
- 减少批量分析的并发数量
- 使用本地模式减少内存占用
- 增加系统虚拟内存

### 性能优化建议

1. **优先使用本地模式** - 提升分析速度和稳定性
2. **合理设置并发参数** - 根据系统资源调整并行数量
3. **定期清理缓存** - 删除过期的本地数据文件
4. **监控资源使用** - 使用系统监控工具跟踪性能

---

## 🤝 贡献指南

### 开发环境设置

```bash
# 克隆项目
git clone <repository-url>
cd aiops-rca-system

# 设置开发环境
python -m venv dev-env
source dev-env/bin/activate
pip install -r requirements.txt

# 安装开发依赖
pip install pytest black flake8 mypy
```

### 代码风格

- 使用 **Black** 进行代码格式化
- 使用 **Flake8** 进行代码检查
- 使用 **MyPy** 进行类型检查
- 遵循 **PEP 8** Python编码规范

### 提交流程

1. 创建功能分支: `git checkout -b feature/your-feature`
2. 编写代码并添加测试
3. 运行测试: `pytest tests/`
4. 提交变更: `git commit -m "feat: your feature description"`
5. 推送分支: `git push origin feature/your-feature` 
6. 创建Pull Request

---

## 📜 开源协议

本项目采用 [Apache License 2.0](LICENSE) 开源协议。

---

## 🎉 致谢

感谢以下开源项目和技术社区的支持：

- [LangChain](https://langchain.com/) - 强大的LLM应用开发框架
- [OpenAI](https://openai.com/) - 先进的人工智能技术
- [阿里云DashScope](https://dashscope.aliyun.com/) - 企业级AI服务平台
- [Pydantic](https://pydantic.dev/) - 现代Python数据验证库

---

<div align="center">

**🚀 Ready to Transform Your Operations? Start with AIOps RCA Today!**

[开始使用](#-快速开始) • [查看文档](docs/) • [报告问题](issues/) • [功能建议](issues/)

</div>