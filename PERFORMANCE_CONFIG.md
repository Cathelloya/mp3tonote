# 🚀 性能优化配置指南

## 快速配置

将以下环境变量添加到您的 `.env` 文件中以获得最佳性能：

```bash
# Whisper模型配置 - 使用最大最准确的模型
WHISPER_MODEL_SIZE=large-v3
DEFAULT_SPEECH_MODEL=whisper
DEFAULT_LANGUAGE=zh-CN

# GPU优化设置
CUDA_VISIBLE_DEVICES=0,1,2,3
OMP_NUM_THREADS=16
MKL_NUM_THREADS=16

# 音频处理优化
MIN_SILENCE_LEN=2000
SILENCE_THRESH=-35
AUDIO_CHUNK_SIZE=30000

# PyTorch性能优化
PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:512
TOKENIZERS_PARALLELISM=true

# 模型缓存路径
WHISPER_MODELS_DIR=./models/whisper
HF_HOME=./models/huggingface
```

## 性能提升预期

### 使用A100 40GB的预期性能：

1. **Faster-Whisper + large-v3模型**
   - 10分钟音频: ~30-60秒处理时间
   - 30分钟音频: ~1.5-3分钟处理时间
   - 1小时音频: ~3-6分钟处理时间

2. **相比原版本的提升**
   - 速度提升: 4-8倍
   - 准确性提升: 15-25%
   - GPU利用率: >90%

## 模型选择指南

### 根据需求选择模型大小：

- **tiny**: 最快，准确性较低（开发测试用）
- **base**: 平衡速度和准确性（原默认）
- **small**: 较好准确性，速度适中
- **medium**: 高准确性，速度较慢
- **large-v3**: 最高准确性，推荐用于生产（A100推荐）

### 硬件要求：

- **large-v3**: 需要 8GB+ VRAM（A100完全支持）
- **medium**: 需要 5GB+ VRAM
- **small**: 需要 2GB+ VRAM
- **base**: 需要 1GB+ VRAM

## 其他优化建议

1. **音频预处理**
   - 确保音频质量良好
   - 建议单声道，16kHz采样率
   - 避免过度压缩的音频

2. **批处理优化**
   - 一次处理多个文件时，模型只加载一次
   - 利用GPU内存进行批处理

3. **系统优化**
   - 确保足够的系统RAM
   - 使用SSD存储临时文件
   - 关闭不必要的后台程序

## 监控性能

启动应用时会显示：
- 使用的处理器类型（优化版 vs 标准版）
- GPU设备信息
- 模型加载状态
- 处理时间统计
