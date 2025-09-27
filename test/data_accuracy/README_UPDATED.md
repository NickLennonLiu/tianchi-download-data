# 数据准确性测试 (更新版)

## 🎯 **测试目标**

基于调试好的三个agents (`log_agent.py`, `metric_agent.py`, `trace_agent.py`)，重新评估数据的完整性和准确性。

---

## 📁 **文件结构**

```
test/data_accuracy/
├── README_UPDATED.md                    # 本文档
├── run_accuracy_tests.py                # 🚀 一键运行器
├── test_agent_functionality.py          # 🧪 Agent功能验证测试 
├── test_updated_data_completeness.py    # 📊 数据完整性评估测试
├── test_data_completeness.py            # (旧版本，保留)
└── test_existing_agents.py              # (旧版本，保留)
```

---

## 🚀 **快速开始**

### **方法1: 一键运行所有测试**
```bash
cd /path/to/agent-example
python test/data_accuracy/run_accuracy_tests.py --all
```

### **方法2: 交互模式选择测试**
```bash
python test/data_accuracy/run_accuracy_tests.py
```

### **方法3: 单独运行特定测试**
```bash
# Agent功能验证测试
python test/data_accuracy/test_agent_functionality.py

# 数据完整性评估测试  
python test/data_accuracy/test_updated_data_completeness.py
```

---

## 🧪 **测试说明**

### **1️⃣ Agent功能验证测试 (`test_agent_functionality.py`)**

**测试目标**：
- ✅ 验证三个Agent的核心功能是否正常
- ✅ 检查返回数据结构的完整性和正确性
- ✅ 评估基本的数据获取能力

**测试内容**：
- **LogAgent验证**：检查`summary`、`services`、`sample_logs`字段
- **MetricAgent验证**：检查`k8s_metrics_count`、`apm_metrics_count`、`services_monitored`字段  
- **TraceAgent验证**：检查`span_count`、`services`、`high_latency_count`、`avg_duration_ms`字段

**测试用例**：
```python
test_cases = [
    {
        'problem_id': '问题004',
        'start_time': '2025-08-28 20:45:02',
        'end_time': '2025-08-28 20:50:02',
        'expected_services': ['checkout', 'inventory']
    },
    {
        'problem_id': '问题005', 
        'start_time': '2025-08-28 16:14:30',
        'end_time': '2025-08-28 16:19:30',
        'expected_services': ['checkout', 'inventory']
    }
]
```

**成功标准**：
- ✅ Agent初始化成功
- ✅ `analyze()`方法正常执行
- ✅ 返回结构包含所有必需字段
- ✅ 数据类型正确
- ✅ 数据内容合理（数量>0，服务识别等）

### **2️⃣ 数据完整性评估测试 (`test_updated_data_completeness.py`)**

**测试目标**：
- 📊 量化评估数据完整性和准确性
- 🏆 生成质量评分和综合报告
- 📈 提供改进建议

**评估维度**：

#### **LogAgent评估**
- **数据完整性评分** = `min(1.0, total_logs/20) * 0.6 + min(1.0, unique_services/2) * 0.4`
- **数据准确性评分** = `(parsing_success_rate/100.0) * 0.7 + (服务识别成功) * 0.3`

#### **MetricAgent评估**  
- **数据完整性评分** = `min(1.0, total_metrics/10) * 0.7 + min(1.0, services_monitored/5) * 0.3`
- **数据准确性评分** = `(K8s指标覆盖 + APM指标覆盖) / 2`

#### **TraceAgent评估**
- **数据完整性评分** = `min(1.0, span_count/5) * 0.6 + min(1.0, unique_services/2) * 0.4`  
- **数据准确性评分** = `服务识别成功 * 0.7 + 延迟分析成功 * 0.3`

**输出报告**：
- 📄 Markdown格式详细报告 (`updated_data_quality_report_*.md`)
- 📋 JSON格式原始数据 (`updated_data_quality_data_*.json`)

---

## 📊 **预期输出示例**

### **Agent功能验证输出**
```
🧪 Agent功能验证器初始化完成
   📊 测试案例数量: 2

==================================================
📝 测试LogAgent功能
==================================================
✅ LogAgent初始化成功

🎯 测试 问题004
   📅 时间范围: 2025-08-28 20:45:02 ~ 2025-08-28 20:50:02
   ✅ 日志总数: 30
   ✅ 服务数量: 2
   ✅ 服务列表: ['checkout', 'inventory']
   ⏱️  执行时间: 1.23秒
   ✅ 验证结果: 通过

📊 LogAgent测试总结:
   成功率: 2/2 (100.0%)
```

### **数据完整性评估输出**
```
🚀 开始综合数据质量评估...

🎯 测试问题: 问题004
   📅 时间范围: 2025-08-28 20:45:02 ~ 2025-08-28 20:50:02

📝 测试LogAgent - 问题004
   📊 日志总数: 30
   🏷️  服务数量: 2
   📋 解析成功率: 98.5%
   🎯 完整性评分: 0.85
   ✅ 准确性评分: 0.92
   🏆 总体评分: 0.89

🎉 数据质量评估完成！
📊 总体成功率: 100.0%
📈 平均数据完整性: 0.82/1.0
✅ 平均数据准确性: 0.89/1.0
```

---

## 📋 **报告文件说明**

### **生成的报告文件**
```
test/reports/
├── agent_functionality_test_20250926_143022.json      # Agent功能测试结果
├── updated_data_quality_report_20250926_143045.md     # 数据质量评估报告
├── updated_data_quality_data_20250926_143045.json     # 数据质量原始数据
└── accuracy_test_summary_20250926_143100.json         # 测试运行总结
```

### **报告内容**

#### **功能测试报告 (JSON)**
```json
{
  "timestamp": "2025-09-26T14:30:22",
  "overall_success_rate": 1.0,
  "total_execution_time": 15.67,
  "agent_results": {
    "log_agent": {
      "success": true,
      "success_rate": 1.0,
      "results": [...]
    }
  }
}
```

#### **质量评估报告 (Markdown)**
```markdown
# 数据质量评估报告 (更新版)
============================================================
**评估时间**: 2025-09-26T14:30:45
**测试时长**: 12.34秒  
**测试问题数**: 3

## 📊 总体评估
- **总体成功率**: 100.0%
- **平均数据完整性**: 0.82/1.0
- **平均数据准确性**: 0.89/1.0

## 📝 LogAgent 详细结果
### 问题004 - ✅ 成功
- 执行时间: 1.23秒
- 数据点数量: 30
- 服务数量: 2
- 完整性评分: 0.85
- 准确性评分: 0.92
- 总体评分: 0.89
```

---

## ⚡ **快速诊断指南**

### **如果测试失败**

#### **1️⃣ Agent初始化失败**
```
❌ LogAgent初始化失败: Failed to initialize MCP connection
```
**解决方案**：
- 检查MCP服务器连接
- 验证网络访问
- 确认认证信息

#### **2️⃣ 数据获取为空**  
```
⚠️ 日志总数为0
⚠️ 指标总数为0
```
**解决方案**：
- 检查时间范围是否有数据
- 验证MCP工具调用参数
- 确认数据源配置

#### **3️⃣ 数据结构不匹配**
```
❌ 缺少字段: summary
❌ services不是列表类型
```
**解决方案**：
- 检查Agent的analyze方法返回结构
- 对比预期字段和实际返回
- 更新测试验证逻辑

### **成功率基准**

| Agent类型 | 预期成功率 | 最低数据要求 | 质量评分目标 |
|-----------|------------|--------------|--------------|
| **LogAgent** | ≥95% | ≥5条日志 | ≥0.7 |
| **MetricAgent** | ≥90% | ≥3个指标 | ≥0.6 |  
| **TraceAgent** | ≥85% | ≥1个Span | ≥0.6 |
| **总体** | ≥90% | 全部Agent通过 | ≥0.65 |

---

## 🔧 **自定义测试**

### **修改测试用例**
编辑 `test_agent_functionality.py` 中的测试用例：
```python
self.test_cases = [
    {
        'problem_id': '自定义问题001',
        'start_time': '2025-08-28 10:00:00',
        'end_time': '2025-08-28 10:05:00', 
        'expected_services': ['service1', 'service2']
    }
]
```

### **调整评分标准**
在 `test_updated_data_completeness.py` 中修改评分公式：
```python
# LogAgent完整性评分
completeness_score = min(1.0, total_logs / 20) * 0.6 + min(1.0, unique_services / 2) * 0.4

# 可以调整权重和阈值
completeness_score = min(1.0, total_logs / 50) * 0.8 + min(1.0, unique_services / 3) * 0.2
```

---

## 📞 **使用建议**

### **推荐测试流程**
1. **🔧 首先运行Agent功能验证** - 确保基本功能正常
2. **📊 然后运行数据完整性评估** - 获取量化的质量评分  
3. **📄 查看生成的报告** - 了解详细的测试结果和改进建议
4. **🔄 根据报告优化Agent** - 针对性改进数据获取和处理逻辑

### **持续监控**
- 定期运行测试（建议每次Agent修改后）
- 跟踪质量评分变化趋势
- 建立基准线和告警机制

### **故障排除**
- 先检查网络和MCP连接
- 验证时间范围内是否有数据
- 对比Agent返回结构与测试预期
- 查看详细的调试日志

---

## 🎉 **总结**

更新版的数据准确性测试基于您调试好的三个agents，提供了：

- ✅ **功能验证** - 确保Agent核心功能正常
- 📊 **质量评估** - 量化数据完整性和准确性
- 🚀 **一键运行** - 便捷的测试执行和报告生成
- 📈 **持续监控** - 支持定期质量跟踪和改进

现在您可以基于真实的Agent功能和数据结构，获得准确可靠的数据质量评估！🎊
