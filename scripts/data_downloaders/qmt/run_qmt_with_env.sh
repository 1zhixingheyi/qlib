#!/bin/bash
# QMT数据下载系统 - 环境设置脚本
# 自动设置正确的Python环境

echo "🚀 QMT数据下载系统 - 环境设置"
echo "=================================="

# 设置项目根目录
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
echo "项目根目录: $PROJECT_ROOT"

# 设置Python环境路径
export PATH="$PROJECT_ROOT/qlib_env/Scripts:$PATH"

# 显示Python信息
echo "✅ Python环境设置完成:"
echo "   Python路径: $(which python)"
echo "   Python版本: $(python --version)"

# 检查关键依赖
echo ""
echo "🔍 检查关键依赖:"
if python -c "import xtquant; print('✅ xtquant: 可用')" 2>/dev/null; then
    python -c "import xtquant; print('✅ xtquant: 可用')"
else
    echo "❌ xtquant: 不可用"
fi

if python -c "import pandas; print('✅ pandas: 可用')" 2>/dev/null; then
    python -c "import pandas; print('✅ pandas: 可用')"
else
    echo "❌ pandas: 不可用"
fi

echo ""
echo "🎯 现在可以使用以下命令："
echo "   python scripts/data_downloaders/qmt/run_qmt_universal.py status"
echo "   python scripts/data_downloaders/qmt/run_qmt_universal.py test"
echo "   python scripts/data_downloaders/qmt/run_qmt_universal.py low-freq"

# 如果提供了参数，直接执行
if [ $# -gt 0 ]; then
    echo ""
    echo "🚀 执行命令: python $@"
    python "$@"
fi