# Agent测试输出增强说明

## 🎯 **修改目标**

根据用户要求，已经为`test_log_agent.py`和`test_trace_agent.py`添加了详细的查询信息打印功能，现在与`test_metric_agent.py`保持一致，方便用户核实查询过程和结果。

---

## 📋 **增强的输出信息**

### **1️⃣ 查询参数详细信息**

#### **LogAgent测试输出**
```
📝 测试日志数据获取...
   📅 LogAgent查询时间范围: 2025-08-28 20:45:02 ~ 2025-08-28 20:50:02
   📅 LogAgent查询时间戳: 1756385102 ~ 1756385402
   📅 LogAgent查询时长: 300秒 (5.0分钟)
   🔧 调用方法: agent._fetch_mcp_log_data(start_time, end_time)
   📋 内部调用: mcp_client.get_logs(1756385102, 1756385402)
   ⏱️  LogAgent查询执行时间: 1.23秒
   📊 LogAgent查询结果类型: <class 'list'>
   📝 LogAgent日志数量: 156
```

#### **TraceAgent测试输出**
```
🔍 测试 umodel_search_traces 工具...
   📅 Trace搜索时间范围: 2025-08-28 20:45:02 ~ 2025-08-28 20:50:02
   📅 Trace搜索时间戳: 1756385102 ~ 1756385402
   📅 Trace搜索时长: 300秒 (5.0分钟)
   🔧 工具名: umodel_search_traces
   📋 查询参数:
      domain: apm
      entity_set_name: apm.service
      trace_set_domain: apm
      trace_set_name: apm.trace.common
      workspace: tianchi-2025
      regionId: cn-qingdao
      from_time: 1756385102
      to_time: 1756385402
      limit: 5
   ⏱️  Trace搜索执行时间: 2.45秒
```

### **2️⃣ 查询结果详细分析**

#### **LogAgent结果分析**
```
   ✅ LogAgent日志获取完成
   🔑 LogAgent首条日志字段: ['timestamp', 'service_name', 'level', 'message', 'content']
   📊 LogAgent检测到服务: ['checkout', 'payment', 'inventory']
   📋 LogAgent样本数据:
      timestamp: 1756385150
      service_name: checkout
      level: INFO
      message: Processing order request for user 12345...
      content: {"order_id": "ord_123", "user_id": 12345}
```

#### **TraceAgent结果分析**
```
   ✅ TraceAgent追踪数据获取完成
   🔑 TraceAgent首个Span字段: ['trace_id', 'span_id', 'service_name', 'operation_name', 'duration_ms']
   📊 TraceAgent涉及服务 (3个): ['checkout', 'inventory', 'payment']
   🔗 TraceAgent涉及TraceID (2个): ['abc123', 'def456']
   ⏱️  TraceAgent平均Span延迟: 125.34ms
   ⏱️  TraceAgent最大Span延迟: 450.12ms
   📋 TraceAgent样本数据:
      trace_id: abc123def456
      span_id: span_789
      service_name: checkout
      operation_name: process_order
      duration_ms: 125.34
```

### **3️⃣ 执行性能信息**

每个测试都会显示详细的性能指标：

```
   ⏱️  LogAgent分析执行时间: 3.45秒
   📊 LogAgent结果类型: <class 'dict'>
   🔑 LogAgent结果字段: ['log_count', 'services_monitored', 'confidence', 'summary']
   📋 LogAgent详细统计:
      total_logs: 156
      unique_services: 3
      parsing_success_rate: 98.5
      service_distribution: 3个服务
```

---

## 🔧 **新增的功能特性**

### **1. 时间戳精确显示**
- ✅ 显示查询的开始和结束时间戳
- ✅ 计算并显示查询时长（秒和分钟）
- ✅ 显示查询执行耗时

### **2. 查询参数完整展示**
- ✅ MCP工具名称
- ✅ 所有传入参数的键值对
- ✅ 内部方法调用链路

### **3. 结果数据详细分析**
- ✅ 返回数据的类型和结构
- ✅ 首条记录的字段分析
- ✅ 关键统计信息（服务数、记录数等）
- ✅ 样本数据展示（限制长度，避免输出过长）

### **4. 性能指标监控**
- ✅ 查询执行时间测量
- ✅ 分析处理时间测量
- ✅ 结果数据量统计

### **5. 错误详情打印**
- ✅ 完整的异常堆栈跟踪
- ✅ MCP错误响应的详细信息
- ✅ 参数验证错误的具体提示

---

## 📊 **对比修改前后**

| 特性 | 修改前 | 修改后 |
|------|-------|-------|
| **时间信息** | ❌ 仅显示测试用例名 | ✅ 详细时间戳、时长、执行时间 |
| **查询参数** | ❌ 隐藏在代码中 | ✅ 完整显示所有参数 |
| **结果分析** | ❌ 仅显示总数 | ✅ 字段、服务、样本数据 |
| **性能监控** | ❌ 无性能数据 | ✅ 执行时间、数据量统计 |
| **错误诊断** | ❌ 简单错误信息 | ✅ 详细堆栈和参数验证 |

---

## 🎯 **用户核实要点**

通过增强的输出，您可以轻松核实：

### **1. 查询正确性**
- ✅ 时间戳是否正确转换
- ✅ 查询参数是否完整
- ✅ MCP工具调用是否正确

### **2. 数据有效性**  
- ✅ 返回的数据结构是否符合预期
- ✅ 字段名称是否正确
- ✅ 数据内容是否合理

### **3. 性能表现**
- ✅ 查询响应时间是否合理
- ✅ 数据处理效率如何
- ✅ 是否存在性能瓶颈

### **4. 问题诊断**
- ✅ MCP连接是否稳定
- ✅ 参数传递是否有误
- ✅ 数据解析是否正常

---

## 🚀 **使用方法**

运行修改后的测试脚本：

```bash
# 测试LogAgent（详细输出）
python test/agents/test_log_agent.py

# 测试TraceAgent（详细输出）  
python test/agents/test_trace_agent.py

# 综合测试（包含所有详细信息）
python test/agents/test_all_agents.py
```

每个测试都会按照**三层架构**逐步输出：
1. 🔌 **MCP连接测试** - 基础连接和工具调用验证
2. 🔬 **方法级测试** - 内部方法详细调试
3. 🎯 **完整流程测试** - 端到端功能验证

现在您可以通过详细的输出信息，完整地跟踪和核实每个Agent的查询过程和结果！
