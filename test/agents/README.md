# Agent测试目录

本目录包含针对各个Agent组件的专门测试代码。

## 目录结构

```
test/agents/
├── __init__.py              # 包初始化文件
├── README.md               # 本文档
├── test_metric_agent.py    # MetricAgent调试测试
├── test_log_agent.py       # LogAgent调试测试
├── test_trace_agent.py     # TraceAgent调试测试
└── test_all_agents.py      # 综合Agent测试
```

## 测试文件详细说明

### test_metric_agent.py
**MetricAgent最小化调试测试脚本**

功能：
- 🔌 验证MCP连接基础功能
- 🔬 测试服务实体映射和K8s指标获取
- 🎯 完整流程测试（使用真实问题数据）

特别关注：
- 修复后的MCP客户端握手
- `sls_execute_spl`工具调用
- K8s和APM指标获取

### test_log_agent.py  
**LogAgent最小化调试测试脚本**

功能：
- 📝 验证日志数据获取
- 🔬 测试日志解析和服务提取
- 🎯 完整流程测试

特别关注：
- `get_logs()`方法调用
- 日志配置`apm.log.agent_info`
- 服务分布统计

### test_trace_agent.py
**TraceAgent最小化调试测试脚本**

功能：
- 🔗 验证链路追踪数据获取
- 🔬 测试高延迟分析
- 🎯 完整流程测试

特别关注：
- `umodel_search_traces`和`umodel_get_traces`工具
- TraceID解析逻辑
- Span数据格式

**⚠️ 注意**: TraceAgent使用了可能有问题的MCP工具，需要特别关注参数错误。

### test_all_agents.py
**综合Agent测试脚本**

功能：
- 🚀 同时测试所有三个Agent
- 📊 生成综合性能报告
- 💾 保存详细测试结果到JSON文件

输出：
- 各Agent成功率统计
- 平均执行时间分析
- 证据链生成情况
- 失败用例详细信息

## 运行方法

### 单独测试
```bash
# 在项目根目录运行
cd /Users/wenxidao/Documents/01工程代码/01Agent/cmsmcp/agent-langchain/agent-example

# 测试MetricAgent
python test/agents/test_metric_agent.py

# 测试LogAgent  
python test/agents/test_log_agent.py

# 测试TraceAgent
python test/agents/test_trace_agent.py

# 综合测试
python test/agents/test_all_agents.py
```

### 模块方式运行
```bash
python -m test.agents.test_metric_agent
python -m test.agents.test_log_agent
python -m test.agents.test_trace_agent  
python -m test.agents.test_all_agents
```

## 测试层次

所有测试脚本都遵循统一的三层测试架构：

### 1️⃣ **MCP连接测试**
- 验证基础连接建立
- 测试工具调用能力
- 检查返回数据格式

### 2️⃣ **方法级测试** 
- 测试Agent内部关键方法
- 验证数据处理逻辑
- 检查异常处理能力

### 3️⃣ **完整流程测试**
- 使用真实问题时间范围
- 调用`analyze()`主方法
- 验证证据链生成结果

## 测试用例

所有测试使用统一的真实问题数据：

```python
test_cases = [
    ("问题004", "2025-08-28 20:45:02", "2025-08-28 20:50:02"),
    ("问题005", "2025-08-28 16:14:30", "2025-08-28 16:19:30"), 
    ("问题006", "2025-08-28 16:56:20", "2025-08-28 17:01:20"),
]
```

## 报告生成

综合测试会自动生成详细报告：
- 📁 位置：`test/reports/comprehensive_agent_test_report_YYYYMMDD_HHMMSS.json`
- 📊 内容：测试元数据、各Agent结果、成功率统计、失败分析

## 故障排除

### 常见问题

1. **MCP连接失败**
   - 检查服务器可访问性
   - 验证握手完整性
   - 确认会话ID获取

2. **参数错误(-32602)**
   - 使用经过验证的工具名
   - 检查参数格式和类型
   - 参考工作版本的参数

3. **数据解析错误**
   - 确认响应格式解析
   - 检查字段提取逻辑
   - 验证JSON结构

### 调试建议

- 启用`debug=True`获取详细日志
- 使用单独的方法级测试定位问题
- 对比工作版本的实现差异
- 检查MCP客户端修复是否完整

## 添加新测试

创建新Agent测试时，请遵循以下约定：

- 文件命名：`test_{agent_name}.py`
- 包含完整的导入路径设置
- 提供详细的调试输出
- 实现三层测试架构
- 使用统一的测试用例
- 添加到综合测试脚本中
