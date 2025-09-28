# 🔬 双模式RCA分析指南


## 🧠 两种RCA模式详解

### **Mode 1: ReactAgent智能推理模式**
```
数据收集 → 异常检测 → LLM智能推理 → 结果输出
```
- **特点**: 基于异常数据的智能因果推理
- **优势**: 灵活的逻辑推理，适应性强

### **Mode 2: 传统AIOps专家规则模式**
```
数据收集 → 异常检测 → 关联分析 → 专家规则评分 → 结果优化
```
- **特点**: 基于专家规则的评分系统
- **优势**: 确定性逻辑，可解释性强

## 🛠️ 使用方法

### **`run_aiops_rca.py`** - 单模式分析

现在支持真正的模式选择：

```bash
# ReactAgent模式 (默认) - 智能推理
python run_aiops_rca.py --single

# 传统AIOps引擎模式 - 专家规则
python run_aiops_rca.py --single --aiops-engine

# 批量分析 - ReactAgent模式
python run_aiops_rca.py dataset/A榜题目.jsonl

# 批量分析 - AIOps引擎模式
python run_aiops_rca.py dataset/A榜题目.jsonl --aiops-engine
```

**参数说明**:
- `--aiops-engine`: 使用传统AIOps专家规则引擎 (默认是ReactAgent)



## 📄 输出文件

### **单模式分析**
- `results/rca_result_{problem_id}_{timestamp}.json`
- `logs/aiops_rca_{timestamp}.log`

## 🔧 技术实现细节

### **模式架构**
1. **ReactAgent模式** (`use_react_agent=True`)
2. **AIOps引擎模式** (`use_aiops=True, use_react_agent=False`)

### **数据流**
```
Problem Input → Data Collection → Anomaly Detection
                                       ↓
                     ┌─────────────────┼─────────────────┐
                     ↓                                  ↓
              ReactAgent                        Expert Rules
              智能推理                            专家评分
                     ↓                                  ↓
              LLM分析结果                        规则评分结果
                     ↓                                  ↓
                 Final Result ← Comparison Report → Final Result
```

