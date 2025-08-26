# MP3 to Note - 智能语音课程转文字和知识点分析工具

> 🚀 **一键启动**: `curl -sSL https://raw.githubusercontent.com/Cathelloya/mp3tonote/main/quick-start.sh | bash`

这是一个专为处理系列语音课程而设计的智能工具，能够将MP3音频文件转换为文字，并使用AI大模型进行智能分析，提取核心知识点和课程摘要。

## 📸 应用界面

![MP3toNote Web界面](pic/web.png)

*现代化的Web界面，支持拖拽上传、实时进度显示和AI智能分析*

## ✨ 功能特性

### 🎵 音频转写功能
- **多格式支持**: MP3, WAV, M4A, FLAC, AAC等主流音频格式
- **高质量转写**: 使用先进的语音识别技术
- **批量处理**: 支持同时处理多个音频文件
- **智能分割**: 基于静音检测自动分割长音频

### 🤖 AI智能分析
- **智能摘要**: 生成200-300字的课程摘要
- **核心要点**: 提取5-8个关键知识点
- **话题识别**: 自动识别主要讨论话题
- **难度评估**: 分析课程难度等级（初级/中级/高级）

### 🌐 现代化Web界面
- **美观设计**: 现代化渐变背景和毛玻璃效果
- **拖拽上传**: 支持文件拖拽上传
- **实时进度**: 处理进度实时反馈
- **响应式设计**: 适配各种屏幕尺寸

### 📁 文件管理功能
- **目录浏览**: 可视化文件目录结构
- **批量操作**: 一键全选/清空文件选择
- **上传管理**: 本地文件上传到服务器
- **结果导出**: 处理结果保存为JSON格式

## 🚀 快速开始

### 前置要求
- Python 3.8 或更高版本
- uv 包管理器（推荐）或 pip

### 安装 uv（推荐）
```bash
# Linux/macOS
curl -LsSf https://astral.sh/uv/install.sh | sh

# Windows
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 方式一：脚本一键启动（推荐）
```bash
# 克隆项目
git clone https://github.com/Cathelloya/mp3tonote.git
cd mp3tonote

# 一键设置和启动
python setup_and_run.py
# 或者使用启动脚本
chmod +x start.sh
./start.sh
```

### 方式二：Docker 一键部署
```bash
# 拉取并运行Docker镜像（包含所有模型）
docker run -d \
  --name mp3tonote \
  --gpus all \
  -p 8010:8010 \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/.env:/app/.env \
  mp3tonote:latest

# 或者使用一键下载脚本（推荐新用户）
curl -sSL https://raw.githubusercontent.com/Cathelloya/mp3tonote/main/quick-start.sh | bash

# 如果已有项目，可以直接运行
chmod +x quick-start.sh
./quick-start.sh
```

### 方式三：手动安装
```bash
# 安装依赖
uv sync

# 配置环境变量
cp env.example .env
# 编辑 .env 文件，配置必要的API密钥

# 激活虚拟环境
source .venv/bin/activate

# 启动应用
python main.py
```

### 手动安装（使用pip）
```bash
# 创建虚拟环境
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# 或
.venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 启动应用
python main.py
```

应用启动后，在浏览器中访问 `http://localhost:8010`

## 🚀 性能优化指南

### GPU 加速配置（推荐）
如果你有NVIDIA GPU，可以大幅提升处理速度：

```bash
# 检查GPU可用性
nvidia-smi

# 在.env文件中配置GPU优化
cat >> .env << EOF
# GPU优化配置
WHISPER_MODEL_SIZE=large-v3
CUDA_VISIBLE_DEVICES=0
OMP_NUM_THREADS=16
MKL_NUM_THREADS=16
PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:512
TOKENIZERS_PARALLELISM=true
EOF
```

### 性能对比
| 配置 | 10分钟音频 | 30分钟音频 | 1小时音频 |
|------|------------|------------|-----------|
| CPU + tiny模型 | ~30秒 | ~90秒 | ~3分钟 |
| CPU + base模型 | ~1分钟 | ~3分钟 | ~6分钟 |
| GPU + large-v3 | ~15秒 | ~45秒 | ~1.5分钟 |

### 批量处理优化
```bash
# 批量处理多个文件时的建议配置
AUDIO_CHUNK_SIZE=30000        # 增大音频块大小
MIN_SILENCE_LEN=2000         # 增加静音检测长度
SILENCE_THRESH=-35           # 调整静音阈值
```

### 模型选择建议
- **开发测试**：使用 `tiny` 或 `base` 模型，快速验证功能
- **生产环境**：使用 `large-v3` 模型，获得最佳准确度
- **平衡选择**：使用 `small` 或 `medium` 模型，兼顾速度和准确度

详细性能配置请参考 [`PERFORMANCE_CONFIG.md`](PERFORMANCE_CONFIG.md) 文件。

## 📁 项目结构

```
MP3toNote/
├── data/                   # 音频文件存放目录
│   ├── uploads/           # 上传文件子目录
│   └── *.mp3             # 直接放置的音频文件
├── static/                # 静态资源文件
│   ├── style.css         # 样式文件
│   └── script.js         # 前端JavaScript
├── templates/             # HTML模板
│   └── index.html        # 主页面模板
├── models/                # AI模型缓存目录
├── main.py               # FastAPI主应用
├── audio_processor.py    # 音频处理核心模块
├── ai_analyzer.py        # AI分析核心模块
├── models.py            # 数据模型定义
├── config.py            # 配置管理
├── pyproject.toml       # uv项目配置
├── requirements.txt     # pip依赖列表
├── uv.lock             # uv锁定文件
├── env.example         # 环境变量模板
└── README.md           # 项目说明文档
```

## 📖 使用指南

### 第一步：准备音频文件
- 将MP3文件直接放入 `data/` 文件夹
- 或者使用Web界面的上传功能
- 支持的格式：MP3, WAV, M4A, FLAC, AAC

### 第二步：启动应用
```bash
# 激活虚拟环境
source .venv/bin/activate

# 启动服务
python main.py
```

### 第三步：处理文件
1. 在浏览器中打开 `http://localhost:8010`
2. 在文件管理区域查看已有文件或上传新文件
3. 选择要处理的音频文件（可多选）
4. 选择是否包含AI知识点分析
5. 点击"开始处理"按钮
6. 等待处理完成，查看结果

### 第四步：查看和导出结果
- 转写文本将显示在结果区域
- AI分析包含课程摘要、核心知识点、主要话题等
- 可以导出处理结果为JSON格式文件

## ⚙️ 配置说明

### 模型下载和缓存
Whisper模型会在首次使用时自动下载到 `models/` 目录：

```bash
# 模型缓存目录结构
models/
├── whisper/                 # Whisper模型缓存
│   ├── tiny.pt             # 39MB, 快速但准确度较低
│   ├── base.pt             # 74MB, 平衡速度和准确度
│   ├── small.pt            # 244MB, 较高准确度
│   ├── medium.pt           # 769MB, 高准确度
│   └── large-v3.pt         # 1550MB, 最高准确度（推荐）
└── huggingface/            # HuggingFace模型缓存
```

### 一键下载所有模型（可选）
```bash
# 预下载所有Whisper模型（避免首次使用等待）
python -c "
import whisper
models = ['tiny', 'base', 'small', 'medium', 'large-v3']
for model in models:
    print(f'下载 {model} 模型...')
    whisper.load_model(model, download_root='./models/whisper')
    print(f'{model} 模型下载完成')
"
```

### 镜像加速配置（中国用户推荐）
如果下载模型时速度较慢，可以在 `.env` 文件中配置镜像：

```bash
# Hugging Face 镜像配置
HF_ENDPOINT=https://hf-mirror.com
HUGGINGFACE_HUB_BASE_URL=https://hf-mirror.com
HUGGINGFACE_HUB_CACHE=./models/huggingface
```

### 环境变量配置
复制 `env.example` 为 `.env` 并配置以下参数：

```bash
# ===== Whisper 语音识别配置 =====
WHISPER_MODEL_SIZE=large-v3              # 模型大小选择
WHISPER_MODELS_DIR=models/whisper        # 模型缓存目录
DEFAULT_SPEECH_MODEL=whisper             # 默认语音识别引擎

# ===== 镜像加速（可选） =====
HF_ENDPOINT=https://hf-mirror.com
HUGGINGFACE_HUB_BASE_URL=https://hf-mirror.com

# ===== LLM 模型配置 =====
LLM_API_TYPE=openai                      # API类型
LLM_BASE_URL=https://api.openai.com/v1   # API地址
LLM_API_KEY=your_api_key_here            # API密钥
LLM_MODEL=gpt-3.5-turbo                  # 模型名称

# ===== 性能优化配置 =====
DEFAULT_LANGUAGE=zh-CN
CONFIDENCE_THRESHOLD=0.7
MIN_SILENCE_LEN=1000
SILENCE_THRESH=-40
DEBUG=false
```

### 语音转文字模型
- **OpenAI Whisper**（推荐）：本地运行，无需API密钥，支持多语言
  - 模型大小：tiny(39MB) → base(74MB) → small(244MB) → medium(769MB) → large-v3(1550MB)
  - 首次使用会自动下载到 `models/` 目录
- **Google Speech**：免费在线服务，需要网络连接
- **Azure Speech**：付费服务，高准确度
- **百度语音识别**：中文优化，付费服务
- **阿里云智能语音**：企业级服务

### AI分析模型
- **OpenAI GPT系列**：GPT-3.5-turbo、GPT-4等
- **Anthropic Claude**：Claude-3-sonnet、Claude-3-opus等
- **ModelScope**：Qwen系列等开源模型
- 可在Web界面动态切换模型

## 🔧 技术栈

- **后端框架**: FastAPI
- **前端技术**: HTML5 + CSS3 + JavaScript ES6
- **音频处理**: pydub, speechrecognition
- **AI集成**: OpenAI API, 百度AI
- **包管理**: uv / pip
- **部署**: Uvicorn ASGI服务器

## 🚨 常见问题

### 1. 模型下载问题

#### Whisper模型下载失败
```bash
# 问题：网络连接超时或下载速度慢
# 解决：配置镜像加速
echo "HF_ENDPOINT=https://hf-mirror.com" >> .env
echo "HUGGINGFACE_HUB_BASE_URL=https://hf-mirror.com" >> .env

# 问题：磁盘空间不足
# 解决：检查可用空间（large-v3模型需要约2GB空间）
df -h .

# 问题：权限不足
# 解决：确保models目录可写
sudo chmod -R 755 models/
```

#### 手动下载模型
```bash
# 如果自动下载失败，可以手动下载
mkdir -p models/whisper
cd models/whisper

# 下载特定模型（以large-v3为例）
wget https://openaipublic.azureedge.net/main/whisper/models/e5b1a55b89c1367dacf97e3e19bfd829a01529dbfdeefa8caeb59b3f1b81dadb/large-v3.pt
```

### 2. GPU/性能优化

#### 启用GPU加速
```bash
# 检查GPU可用性
python -c "import torch; print(f'CUDA可用: {torch.cuda.is_available()}')"

# 安装GPU版本的PyTorch（如果需要）
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

#### 性能配置
```bash
# 在.env文件中添加性能优化配置
echo "WHISPER_MODEL_SIZE=large-v3" >> .env
echo "CUDA_VISIBLE_DEVICES=0" >> .env
echo "OMP_NUM_THREADS=8" >> .env
```

### 3. 上传文件失败
- 检查文件格式是否支持（MP3, WAV, M4A, FLAC, AAC）
- 确保文件大小不超过限制（默认100MB）
- 检查data目录权限：`chmod 755 data/`

### 4. 语音识别失败
- **Whisper模型**：检查模型是否已下载完成
- **在线服务**：检查网络连接和API密钥配置
- **音频质量**：确保音频清晰，无过多噪音

### 5. AI分析失败
- 检查API密钥配置：`LLM_API_KEY` 是否正确
- 确认API额度充足
- 检查API地址：`LLM_BASE_URL` 是否可访问
- 尝试切换模型：从 `gpt-4` 改为 `gpt-3.5-turbo`

### 6. 环境配置

#### 虚拟环境激活
```bash
# Linux/macOS
source .venv/bin/activate

# Windows
.venv\Scripts\activate
```

#### 依赖安装问题
```bash
# 如果uv安装失败，使用pip
pip install -r requirements.txt

# 如果缺少系统依赖
sudo apt-get install ffmpeg  # Ubuntu/Debian
brew install ffmpeg          # macOS
```

### 7. 端口占用问题
```bash
# 检查端口占用
lsof -i :8010

# 使用不同端口启动
python main.py --port 8011
```

## 📝 许可证

MIT License

## 🤝 贡献

欢迎提交Issues和Pull Requests来改进这个项目！
