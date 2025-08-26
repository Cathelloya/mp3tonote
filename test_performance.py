#!/usr/bin/env python3
"""
性能测试脚本
用于测试优化前后的语音转文字性能差异
"""

import time
import os
from pathlib import Path
from audio_processor import AudioProcessor  # 原版
from audio_processor_optimized import OptimizedAudioProcessor  # 优化版
from config import Config
from models import ModelConfig

def test_performance():
    """性能对比测试"""
    print("🚀 语音转文字性能测试")
    print("=" * 50)
    
    # 查找测试音频文件
    data_dir = Path("data")
    audio_files = []
    
    for ext in ["mp3", "wav", "m4a"]:
        audio_files.extend(data_dir.rglob(f"*.{ext}"))
    
    if not audio_files:
        print("❌ 未找到测试音频文件")
        print("请在 data/ 目录下放置一些音频文件进行测试")
        return
    
    # 选择第一个文件进行测试
    test_file = str(audio_files[0])
    print(f"📁 测试文件: {os.path.basename(test_file)}")
    
    # 获取文件信息
    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_file(test_file)
        duration = len(audio) / 1000.0  # 秒
        print(f"⏱️  音频时长: {duration:.1f}秒")
    except Exception as e:
        print(f"⚠️  无法获取音频信息: {e}")
        duration = None
    
    print()
    
    # 测试配置
    model_config = Config.get_model_config()
    
    # 测试优化版本
    print("🔥 测试优化版处理器（Faster-Whisper）")
    try:
        opt_processor = OptimizedAudioProcessor(model_config)
        
        start_time = time.time()
        result = opt_processor.transcribe_audio(test_file)
        end_time = time.time()
        
        opt_time = end_time - start_time
        print(f"✅ 优化版处理时间: {opt_time:.2f}秒")
        print(f"📝 识别文本: {result.text[:100]}...")
        print(f"🎯 置信度: {result.confidence:.2f}")
        
        if duration:
            speedup = duration / opt_time
            print(f"⚡ 处理速度: {speedup:.1f}x 实时速度")
        
    except Exception as e:
        print(f"❌ 优化版测试失败: {e}")
        opt_time = None
    
    print()
    
    # 测试原版本（如果需要对比）
    print("🐌 测试原版处理器（OpenAI Whisper）")
    try:
        orig_processor = AudioProcessor(model_config)
        
        start_time = time.time()
        result = orig_processor.transcribe_audio(test_file)
        end_time = time.time()
        
        orig_time = end_time - start_time
        print(f"✅ 原版处理时间: {orig_time:.2f}秒")
        print(f"📝 识别文本: {result.text[:100]}...")
        print(f"🎯 置信度: {result.confidence:.2f}")
        
        if duration:
            speedup = duration / orig_time
            print(f"⚡ 处理速度: {speedup:.1f}x 实时速度")
        
    except Exception as e:
        print(f"❌ 原版测试失败: {e}")
        orig_time = None
    
    print()
    
    # 性能对比
    if opt_time and orig_time:
        improvement = orig_time / opt_time
        print("📊 性能对比")
        print(f"🚀 优化版相比原版快 {improvement:.1f}倍")
        if improvement > 2:
            print("🎉 显著性能提升！")
        elif improvement > 1.5:
            print("👍 明显性能提升")
        else:
            print("💡 适度性能提升")
    
    print("\n" + "=" * 50)
    print("测试完成！")

if __name__ == "__main__":
    test_performance()
