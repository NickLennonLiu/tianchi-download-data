#!/bin/bash
# 方法2：使用重定向保存完整日志（备选方案）

# 设置项目目录
PROJECT_DIR="/Users/wenxidao/Documents/01工程代码/01Agent/cmsmcp/agent-langchain/agent-example"
cd "$PROJECT_DIR"

# 创建日志目录
mkdir -p logs

# 生成日志文件名
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
LOG_FILE="logs/aiops_rca_redirect_${TIMESTAMP}.log"

echo "🚀 方法2：使用重定向保存完整日志"
echo "📝 完整输出将重定向到: $LOG_FILE"
echo "⚠️  运行时控制台将看不到输出，请等待完成后查看日志文件"
echo ""

# 运行并重定向所有输出到文件
python run_aiops_rca.py --single > "$LOG_FILE" 2>&1

echo "✅ 分析完成！"
echo "📝 日志已保存到: $LOG_FILE"
echo ""
echo "📖 查看日志内容（最后50行）："
tail -50 "$LOG_FILE"
