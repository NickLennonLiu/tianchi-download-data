# 💾 最终诊断结果保存系统 - 使用指南

## 🎯 **系统概述**

这个系统专门用于保存最终诊断结果的完整JSON响应到文件，解决日志截断问题，让你能够完整查看诊断结果。

## ⚙️ **配置选项**

### 环境变量设置

```bash
# 基本配置
export SAVE_FINAL_RESPONSE=true           # 启用最终响应保存
export RESPONSE_FILE_PATH=final_responses.json  # 输出文件路径

# 格式选项
export RESPONSE_FILE_FORMAT=pretty        # 格式: pretty, compact, timestamped
export RESPONSE_APPEND_MODE=true          # 追加模式 vs 覆盖模式
export RESPONSE_INCLUDE_META=true         # 包含元数据信息
```

### 格式详解

| 格式 | 说明 | 适用场景 |
|------|------|----------|
| **pretty** | 美化缩进的JSON | 人工阅读和分析 |
| **compact** | 单行紧凑JSON | 程序处理和传输 |
| **timestamped** | 带时间戳注释 | 历史记录追踪 |

## 🚀 **快速使用**

### 1. 基础使用 - 启用保存功能
```bash
export SAVE_FINAL_RESPONSE=true
python run.py
```
**效果**: 每次诊断完成后，完整的JSON结果会保存到 `final_responses.json`

### 2. 自定义文件路径
```bash
export SAVE_FINAL_RESPONSE=true
export RESPONSE_FILE_PATH=./results/problem_$(date +%Y%m%d).json
python run.py
```
**效果**: 结果保存到按日期命名的文件中

### 3. 美化格式输出
```bash
export SAVE_FINAL_RESPONSE=true
export RESPONSE_FILE_FORMAT=pretty
export RESPONSE_INCLUDE_META=true
python run.py
```
**效果**: 生成格式化的、包含元数据的完整结果

## 📄 **输出文件示例**

### Pretty格式示例
```json
{
  "metadata": {
    "timestamp": "2025-09-24T16:13:48.123456",
    "saved_by": "diagnostic_agent_v1.0",
    "response_length_chars": 2847,
    "problem_id": "001",
    "time_range": "2025-08-28 15:08:03 ~ 2025-08-28 15:13:03",
    "input_description": "Investigate system failure during 2025-08-28 15:08:03...",
    "total_investigation_steps": 7,
    "root_causes_count": 1
  },
  "diagnostic_result": {
    "root_causes": [
      "ad.LargeGc"
    ],
    "evidences": [
      "Ad service memory utilization increased 3.2x above baseline from 35% to 94%",
      "GC frequency increased 8x with 8x longer pause times (2.8s vs normal 45ms)",
      "Two OOM kill events occurred in ad service pods at 15:10:45 and 15:11:02",
      "GC CPU usage peaked at 45% of total CPU during failure window"
    ],
    "evidence_chain": {
      "motivation": [
        "What caused the systemic failure during 2025-08-28 15:08:03 ~ 2025-08-28 15:13:03?",
        "Is there evidence supporting ad.LargeGc as the root cause?"
      ],
      "actions": [
        {
          "tool_name": "analyze_system_logs",
          "tool_args": {
            "time_range": "2025-08-28 15:08:03 ~ 2025-08-28 15:13:03"
          },
          "result_summary": "Identified high-level system symptoms including service unavailability"
        }
      ],
      "observations": [
        "Ad service experienced severe memory pressure leading to OOM conditions",
        "Garbage collection became ineffective under memory pressure"
      ],
      "decision": [
        "ad.LargeGc is the primary root cause of the systemic failure",
        "Memory pressure in ad service led to OOM conditions"
      ]
    }
  }
}
```

### Compact格式示例
```json
{"metadata":{"timestamp":"2025-09-24T16:13:48.123456","problem_id":"001"},"diagnostic_result":{"root_causes":["ad.LargeGc"],"evidences":["Ad service memory utilization increased 3.2x"]}}
```

### Timestamped格式示例
```json
// Generated at 20250924_161348
{
  "metadata": {
    "timestamp": "2025-09-24T16:13:48.123456",
    "problem_id": "001"
  },
  "diagnostic_result": {
    "root_causes": ["ad.LargeGc"]
  }
}
```

## 🔧 **高级配置**

### 按问题ID分文件保存
```bash
export SAVE_FINAL_RESPONSE=true
export RESPONSE_FILE_PATH="./results/problem_{problem_id}.json"
export RESPONSE_APPEND_MODE=false  # 每个问题独立文件
```

### 历史记录追踪模式
```bash
export SAVE_FINAL_RESPONSE=true
export RESPONSE_FILE_FORMAT=timestamped
export RESPONSE_FILE_PATH="./logs/diagnosis_history.json"
export RESPONSE_APPEND_MODE=true
```

### 仅保存结果，不包含元数据
```bash
export SAVE_FINAL_RESPONSE=true
export RESPONSE_INCLUDE_META=false
export RESPONSE_FILE_FORMAT=compact
```

## 📊 **运行时反馈**

启用后，你会看到如下日志：
```
💾 Final response saved to: final_responses.json (3247 chars)
💾 Final diagnosis saved for Problem 001: ['ad.LargeGc']
```

## 🛠️ **故障排查**

### JSON解析失败
如果响应无法解析为JSON，系统会：
1. 记录错误日志
2. 将原始内容保存到 `.raw` 文件
3. 继续执行不中断流程

**示例**:
```bash
❌ Failed to parse response as JSON: Expecting ',' delimiter
💾 Raw response saved to: final_responses.json.raw
```

### 文件权限问题
确保输出目录有写权限：
```bash
mkdir -p ./results
chmod 755 ./results
export RESPONSE_FILE_PATH=./results/final_responses.json
```

### 大文件处理
对于大量问题的批处理，建议：
```bash
# 按日期分文件
export RESPONSE_FILE_PATH=./results/responses_$(date +%Y%m%d).json

# 或者使用紧凑格式节省空间
export RESPONSE_FILE_FORMAT=compact
```

## 🎯 **推荐配置**

### 开发调试
```bash
export SAVE_FINAL_RESPONSE=true
export RESPONSE_FILE_FORMAT=pretty
export RESPONSE_INCLUDE_META=true
export RESPONSE_FILE_PATH=./debug/responses.json
```

### 生产批处理
```bash
export SAVE_FINAL_RESPONSE=true
export RESPONSE_FILE_FORMAT=compact
export RESPONSE_APPEND_MODE=true
export RESPONSE_INCLUDE_META=false
export RESPONSE_FILE_PATH=./production/batch_results.json
```

### 历史分析
```bash
export SAVE_FINAL_RESPONSE=true
export RESPONSE_FILE_FORMAT=timestamped
export RESPONSE_FILE_PATH=./archive/diagnosis_$(date +%Y%m).json
```

## ✅ **测试验证**

测试系统是否正常工作：

```bash
# 1. 启用功能并运行单个问题
export SAVE_FINAL_RESPONSE=true
export RESPONSE_FILE_FORMAT=pretty
python run.py

# 2. 检查输出文件
cat final_responses.json | head -20

# 3. 验证JSON格式
python -m json.tool final_responses.json

# 4. 查看文件大小
ls -lh final_responses.json
```

成功运行后，你应该能看到完整的诊断结果，不再受日志截断影响！ 🎉
