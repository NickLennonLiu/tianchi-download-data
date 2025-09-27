#!/bin/bash
# 方法3：使用tee命令同时显示和保存日志

# 设置项目目录
PROJECT_DIR="/Users/wenxidao/Documents/01工程代码/01Agent/cmsmcp/agent-langchain/agent-example"
cd "$PROJECT_DIR"

# 创建日志目录
mkdir -p logs

# 生成日志文件名
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_FILE="logs/aiops_rca_tee_${TIMESTAMP}.log"

echo "🚀 方法3：使用tee命令同时显示和保存日志"
echo "📝 完整输出将保存到: $LOG_FILE"
echo "👀 同时在控制台显示输出"
echo ""
echo "开始执行..."
echo "=" * 60

# 使用tee命令同时输出到控制台和文件
python run_aiops_rca.py --single 2>&1 | tee "$LOG_FILE"

echo ""
echo "=" * 60
echo "✅ 分析完成！"
echo "📝 完整日志已保存到: $LOG_FILE"
echo "📊 日志文件大小: $(du -h "$LOG_FILE" | cut -f1)"
