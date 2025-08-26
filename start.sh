#!/bin/bash

# MP3 to Note 启动脚本

echo "🚀 启动 MP3 to Note 应用..."

# 检查是否安装了uv
if ! command -v uv &> /dev/null; then
    echo "❌ 错误: 未找到 uv 命令"
    echo "请先安装 uv: https://docs.astral.sh/uv/getting-started/installation/"
    exit 1
fi

# 检查是否存在 .env 文件
if [ ! -f .env ]; then
    echo "⚠️  警告: 未找到 .env 文件"
    echo "请复制 env.example 为 .env 并配置你的 OpenAI API 密钥"
    echo "cp env.example .env"
    echo ""
    echo "然后编辑 .env 文件，填入你的 API 密钥"
    exit 1
fi

# 检查 data 目录是否存在
if [ ! -d "data" ]; then
    echo "📁 创建 data 目录..."
    mkdir -p data
fi

# 检查是否有 MP3 文件
mp3_count=$(find data -name "*.mp3" | wc -l)
if [ $mp3_count -eq 0 ]; then
    echo "📝 提示: data 目录中没有找到 MP3 文件"
    echo "请将你的 MP3 文件放入 data 目录中"
    echo ""
fi

echo "📦 安装依赖..."
uv sync

echo "🌐 启动 Web 应用..."
echo "应用将在 http://localhost:8000 启动"
echo "按 Ctrl+C 停止应用"
echo ""

uv run python main.py
