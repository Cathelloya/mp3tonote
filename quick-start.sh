#!/bin/bash

# MP3toNote 一键启动脚本
# 自动下载、配置和启动 MP3toNote 应用

set -e  # 遇到错误立即退出

echo "🚀 MP3toNote 一键启动脚本"
echo "=================================="

# 颜色定义
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# 打印彩色消息
print_message() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${BLUE}=== $1 ===${NC}"
}

# 检查系统要求
check_requirements() {
    print_header "检查系统要求"
    
    # 检查Python版本
    if ! command -v python3 &> /dev/null; then
        print_error "Python3 未安装，请先安装 Python 3.8+"
        exit 1
    fi
    
    python_version=$(python3 -c "import sys; print('.'.join(map(str, sys.version_info[:2])))")
    if [[ $(echo "$python_version 3.8" | awk '{print ($1 >= $2)}') -eq 0 ]]; then
        print_error "Python版本过低：$python_version，需要 3.8+"
        exit 1
    fi
    print_message "Python版本: $python_version ✓"
    
    # 检查Git
    if ! command -v git &> /dev/null; then
        print_error "Git 未安装，请先安装 Git"
        exit 1
    fi
    print_message "Git 已安装 ✓"
    
    # 检查磁盘空间（至少需要5GB）
    available_space=$(df . | awk 'NR==2 {print $4}')
    if [[ $available_space -lt 5242880 ]]; then  # 5GB in KB
        print_warning "磁盘可用空间不足5GB，模型下载可能失败"
    else
        print_message "磁盘空间充足 ✓"
    fi
}

# 安装uv包管理器
install_uv() {
    print_header "安装 uv 包管理器"
    
    if command -v uv &> /dev/null; then
        print_message "uv 已安装 ✓"
        return
    fi
    
    print_message "正在安装 uv..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
    
    # 添加uv到PATH
    export PATH="$HOME/.cargo/bin:$PATH"
    
    if command -v uv &> /dev/null; then
        print_message "uv 安装成功 ✓"
    else
        print_warning "uv 安装可能失败，将使用 pip 作为备选"
    fi
}

# 克隆或更新项目
setup_project() {
    print_header "设置项目"
    
    PROJECT_DIR="MP3toNote"
    
    if [[ -d "$PROJECT_DIR" ]]; then
        print_message "项目目录已存在，正在更新..."
        cd "$PROJECT_DIR"
        git pull origin main || print_warning "无法更新项目，将使用现有版本"
    else
        print_message "正在克隆项目..."
        # 这里需要替换为实际的仓库地址
        git clone https://github.com/your-repo/MP3toNote.git || {
            print_error "无法克隆项目，请检查网络连接或仓库地址"
            exit 1
        }
        cd "$PROJECT_DIR"
    fi
    
    print_message "项目设置完成 ✓"
}

# 安装依赖
install_dependencies() {
    print_header "安装依赖"
    
    if command -v uv &> /dev/null; then
        print_message "使用 uv 安装依赖..."
        uv sync || {
            print_warning "uv 安装失败，切换到 pip"
            install_with_pip
        }
    else
        install_with_pip
    fi
    
    print_message "依赖安装完成 ✓"
}

install_with_pip() {
    print_message "使用 pip 安装依赖..."
    python3 -m venv .venv
    source .venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt || {
        print_error "依赖安装失败"
        exit 1
    }
}

# 配置环境变量
setup_environment() {
    print_header "配置环境变量"
    
    if [[ ! -f ".env" ]]; then
        if [[ -f "env.example" ]]; then
            cp env.example .env
            print_message "已创建 .env 文件"
        else
            print_error "找不到 env.example 文件"
            exit 1
        fi
    else
        print_message ".env 文件已存在"
    fi
    
    # 询问用户是否要进行快速配置
    echo
    read -p "是否要进行快速配置？(推荐) [Y/n]: " configure_now
    configure_now=${configure_now:-Y}
    
    if [[ $configure_now =~ ^[Yy]$ ]]; then
        configure_quick_setup
    else
        print_message "请稍后手动编辑 .env 文件进行配置"
    fi
}

# 快速配置
configure_quick_setup() {
    print_message "开始快速配置..."
    
    # 配置Whisper模型
    echo "选择Whisper模型大小:"
    echo "1) tiny (39MB) - 最快，准确度较低"
    echo "2) base (74MB) - 平衡选择（默认）"
    echo "3) small (244MB) - 较高准确度"
    echo "4) medium (769MB) - 高准确度"
    echo "5) large-v3 (1550MB) - 最高准确度（推荐有GPU用户）"
    
    read -p "请选择 [1-5, 默认:2]: " model_choice
    model_choice=${model_choice:-2}
    
    case $model_choice in
        1) whisper_model="tiny" ;;
        2) whisper_model="base" ;;
        3) whisper_model="small" ;;
        4) whisper_model="medium" ;;
        5) whisper_model="large-v3" ;;
        *) whisper_model="base" ;;
    esac
    
    # 更新.env文件
    sed -i "s/WHISPER_MODEL_SIZE=.*/WHISPER_MODEL_SIZE=$whisper_model/" .env
    sed -i "s/DEFAULT_SPEECH_MODEL=.*/DEFAULT_SPEECH_MODEL=whisper/" .env
    
    # 配置镜像加速
    read -p "是否配置HuggingFace镜像加速？(中国用户推荐) [Y/n]: " use_mirror
    use_mirror=${use_mirror:-Y}
    
    if [[ $use_mirror =~ ^[Yy]$ ]]; then
        {
            echo ""
            echo "# HuggingFace 镜像加速"
            echo "HF_ENDPOINT=https://hf-mirror.com"
            echo "HUGGINGFACE_HUB_BASE_URL=https://hf-mirror.com"
            echo "HUGGINGFACE_HUB_CACHE=./models/huggingface"
        } >> .env
        print_message "已配置镜像加速"
    fi
    
    print_message "快速配置完成，使用模型: $whisper_model"
}

# 预下载模型（可选）
download_models() {
    print_header "模型下载"
    
    read -p "是否要预下载Whisper模型？(避免首次使用等待) [Y/n]: " download_now
    download_now=${download_now:-Y}
    
    if [[ $download_now =~ ^[Yy]$ ]]; then
        print_message "开始下载Whisper模型..."
        
        # 激活虚拟环境
        if [[ -f ".venv/bin/activate" ]]; then
            source .venv/bin/activate
        fi
        
        # 获取配置的模型大小
        whisper_model=$(grep "WHISPER_MODEL_SIZE=" .env | cut -d'=' -f2)
        whisper_model=${whisper_model:-base}
        
        python3 -c "
import whisper
import os
print(f'正在下载 $whisper_model 模型...')
try:
    model = whisper.load_model('$whisper_model', download_root='./models/whisper')
    print(f'$whisper_model 模型下载完成！')
except Exception as e:
    print(f'模型下载失败: {e}')
    print('可以稍后在首次使用时自动下载')
"
    else
        print_message "跳过模型预下载，将在首次使用时自动下载"
    fi
}

# 创建必要的目录
create_directories() {
    print_header "创建目录结构"
    
    mkdir -p data/uploads
    mkdir -p models/whisper
    mkdir -p models/huggingface
    
    print_message "目录结构创建完成 ✓"
}

# 启动应用
start_application() {
    print_header "启动应用"
    
    # 激活虚拟环境
    if [[ -f ".venv/bin/activate" ]]; then
        source .venv/bin/activate
    fi
    
    print_message "正在启动 MP3toNote 应用..."
    print_message "应用将在 http://localhost:8010 启动"
    print_message "按 Ctrl+C 停止应用"
    echo
    
    # 启动应用
    python3 main.py
}

# 显示帮助信息
show_help() {
    echo "使用方法:"
    echo "  $0 [选项]"
    echo ""
    echo "选项:"
    echo "  --help, -h     显示此帮助信息"
    echo "  --no-download  跳过模型预下载"
    echo "  --no-start     配置完成后不启动应用"
    echo ""
}

# 主函数
main() {
    local no_download=false
    local no_start=false
    
    # 解析命令行参数
    while [[ $# -gt 0 ]]; do
        case $1 in
            --help|-h)
                show_help
                exit 0
                ;;
            --no-download)
                no_download=true
                shift
                ;;
            --no-start)
                no_start=true
                shift
                ;;
            *)
                print_error "未知参数: $1"
                show_help
                exit 1
                ;;
        esac
    done
    
    # 执行安装步骤
    check_requirements
    install_uv
    setup_project
    install_dependencies
    setup_environment
    create_directories
    
    if [[ $no_download != true ]]; then
        download_models
    fi
    
    echo
    print_header "安装完成"
    print_message "MP3toNote 已成功配置！"
    print_message ""
    print_message "下一步操作:"
    print_message "1. 编辑 .env 文件，配置 LLM API 密钥（用于AI分析）"
    print_message "2. 将音频文件放入 data/ 目录"
    print_message "3. 运行: python main.py"
    print_message "4. 访问: http://localhost:8010"
    echo
    
    if [[ $no_start != true ]]; then
        read -p "是否现在启动应用？[Y/n]: " start_now
        start_now=${start_now:-Y}
        
        if [[ $start_now =~ ^[Yy]$ ]]; then
            start_application
        fi
    fi
}

# 错误处理
trap 'print_error "脚本执行中断"; exit 1' INT TERM

# 运行主函数
main "$@"
