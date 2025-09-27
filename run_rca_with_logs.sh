#!/bin/bash
# AIOps RCA运行脚本 - 带完整日志保存

# 设置项目目录
PROJECT_DIR="/Users/wenxidao/Documents/01工程代码/01Agent/cmsmcp/agent-langchain/agent-example"
cd "$PROJECT_DIR"

# 创建日志目录
mkdir -p logs

# 生成日志文件名
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_FILE="logs/aiops_rca_complete_${TIMESTAMP}.log"

echo "🚀 开始AIOps RCA分析"
echo "📝 完整日志将保存到: $LOG_FILE"
echo "=" * 60

# 方法1：使用修改后的脚本（推荐）
echo "使用方法1：修改后的脚本（推荐）"
python run_aiops_rca.py --single

echo ""
echo "✅ 分析完成！"
echo "📁 查看日志目录："
ls -la logs/
echo ""
echo "📖 查看最新日志文件："
ls -t logs/*.log | head -1 | xargs tail -20
