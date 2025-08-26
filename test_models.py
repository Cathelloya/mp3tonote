#!/usr/bin/env python3
"""
MP3 to Note 模型配置测试脚本
用于测试不同的语音识别和AI分析模型配置
"""

import os
import sys
import asyncio
from pathlib import Path

# 添加项目根目录到Python路径
sys.path.append(str(Path(__file__).parent))

from config import Config
from models import ModelConfig, SpeechRecognitionModel, AIModel
from audio_processor import AudioProcessor
from ai_analyzer import AIAnalyzer


def test_config_loading():
    """测试配置加载"""
    print("=== 测试配置加载 ===")
    
    # 测试默认配置
    default_config = Config.get_model_config()
    print(f"默认语音模型: {default_config.speech_recognition_model}")
    print(f"默认AI模型: {default_config.ai_model}")
    print(f"默认语言: {default_config.language}")
    print(f"Whisper模型大小: {default_config.whisper_model_size}")
    
    # 测试配置验证
    config_valid = Config.validate_config()
    print(f"配置验证结果: {config_valid}")
    
    # 显示支持的模型
    supported_models = Config.get_supported_models()
    print(f"支持的语音识别模型: {list(supported_models['speech_recognition'].keys())}")
    print(f"支持的AI模型: {list(supported_models['ai_analysis'].keys())}")
    
    print()


def test_model_config_creation():
    """测试模型配置创建"""
    print("=== 测试模型配置创建 ===")
    
    # 创建不同的模型配置
    configs = [
        ModelConfig(
            speech_recognition_model=SpeechRecognitionModel.GOOGLE,
            ai_model=AIModel.GPT_3_5_TURBO,
            language="zh-CN"
        ),
        ModelConfig(
            speech_recognition_model=SpeechRecognitionModel.WHISPER,
            ai_model=AIModel.CLAUDE_3_SONNET,
            language="en-US",
            whisper_model_size="base"
        ),
        ModelConfig(
            speech_recognition_model=SpeechRecognitionModel.AZURE,
            ai_model=AIModel.GPT_4,
            language="zh-CN"
        )
    ]
    
    for i, config in enumerate(configs, 1):
        print(f"配置 {i}:")
        print(f"  语音识别: {config.speech_recognition_model}")
        print(f"  AI模型: {config.ai_model}")
        print(f"  语言: {config.language}")
        if config.whisper_model_size:
            print(f"  Whisper大小: {config.whisper_model_size}")
        print()
    
    print()


def test_audio_processor_initialization():
    """测试音频处理器初始化"""
    print("=== 测试音频处理器初始化 ===")
    
    try:
        # 使用默认配置初始化
        processor = AudioProcessor()
        print("✓ 默认配置初始化成功")
        
        # 使用自定义配置初始化
        custom_config = ModelConfig(
            speech_recognition_model=SpeechRecognitionModel.WHISPER,
            ai_model=AIModel.GPT_3_5_TURBO,
            language="zh-CN",
            whisper_model_size="tiny"
        )
        processor = AudioProcessor(custom_config)
        print("✓ 自定义配置初始化成功")
        
    except Exception as e:
        print(f"✗ 初始化失败: {e}")
    
    print()


def test_ai_analyzer_initialization():
    """测试AI分析器初始化"""
    print("=== 测试AI分析器初始化 ===")
    
    try:
        # 使用默认配置初始化
        analyzer = AIAnalyzer()
        print("✓ 默认配置初始化成功")
        
        # 使用自定义配置初始化
        custom_config = ModelConfig(
            speech_recognition_model=SpeechRecognitionModel.GOOGLE,
            ai_model=AIModel.CLAUDE_3_HAIKU,
            language="zh-CN"
        )
        analyzer = AIAnalyzer(custom_config)
        print("✓ 自定义配置初始化成功")
        
    except Exception as e:
        print(f"✗ 初始化失败: {e}")
    
    print()


def test_environment_variables():
    """测试环境变量"""
    print("=== 测试环境变量 ===")
    
    env_vars = [
        "OPENAI_API_KEY",
        "ANTHROPIC_API_KEY",
        "AZURE_SPEECH_KEY",
        "AZURE_SPEECH_REGION",
        "BAIDU_APP_ID",
        "BAIDU_API_KEY",
        "BAIDU_SECRET_KEY",
        "ALIYUN_ACCESS_KEY_ID",
        "ALIYUN_ACCESS_KEY_SECRET",
        "ALIYUN_REGION"
    ]
    
    for var in env_vars:
        value = os.getenv(var)
        if value:
            # 隐藏敏感信息
            display_value = value[:8] + "..." if len(value) > 8 else value
            print(f"✓ {var}: {display_value}")
        else:
            print(f"✗ {var}: 未设置")
    
    print()


async def test_api_endpoints():
    """测试API端点（模拟）"""
    print("=== 测试API端点（模拟）===")
    
    # 模拟API响应
    config_response = {
        "speech_model": Config.DEFAULT_SPEECH_MODEL.value,
        "ai_model": Config.DEFAULT_AI_MODEL.value,
        "language": Config.DEFAULT_LANGUAGE,
        "whisper_model_size": Config.WHISPER_MODEL_SIZE,
        "confidence_threshold": Config.CONFIDENCE_THRESHOLD
    }
    
    models_response = Config.get_supported_models()
    
    print("✓ /api/config 端点响应:")
    for key, value in config_response.items():
        print(f"  {key}: {value}")
    
    print("\n✓ /api/models 端点响应:")
    print(f"  语音识别模型数量: {len(models_response['speech_recognition'])}")
    print(f"  AI模型数量: {len(models_response['ai_analysis'])}")
    
    print()


def main():
    """主函数"""
    print("MP3 to Note 模型配置测试")
    print("=" * 50)
    
    # 运行测试
    test_config_loading()
    test_model_config_creation()
    test_audio_processor_initialization()
    test_ai_analyzer_initialization()
    test_environment_variables()
    
    # 异步测试
    asyncio.run(test_api_endpoints())
    
    print("测试完成！")
    print("\n使用说明:")
    print("1. 复制 env.example 为 .env")
    print("2. 根据需求配置相应的API密钥和模型选择")
    print("3. 运行 main.py 启动应用")
    print("4. 访问 /api/config 和 /api/models 查看配置")


if __name__ == "__main__":
    main()



