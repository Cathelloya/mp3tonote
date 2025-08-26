#!/usr/bin/env python3
"""
MP3 to Note 设置和运行脚本
自动配置环境变量并启动应用
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path


def check_python_version():
    """检查Python版本"""
    if sys.version_info < (3, 8):
        print("错误: 需要Python 3.8或更高版本")
        print(f"当前版本: {sys.version}")
        return False
    print(f"✓ Python版本: {sys.version.split()[0]}")
    return True


def check_dependencies():
    """检查依赖包"""
    print("\n=== 检查依赖包 ===")
    
    required_packages = [
        "fastapi", "uvicorn", "openai", "anthropic", "pydub", 
        "speechrecognition", "requests", "python-dotenv", "pydantic"
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"✓ {package}")
        except ImportError:
            missing_packages.append(package)
            print(f"✗ {package}")
    
    if missing_packages:
        print(f"\n缺少依赖包: {', '.join(missing_packages)}")
        print("请运行: pip install -r requirements.txt")
        return False
    
    return True


def setup_environment():
    """设置环境变量文件"""
    print("\n=== 设置环境变量 ===")
    
    env_file = Path(".env")
    env_example = Path("env.example")
    
    if not env_example.exists():
        print("错误: 找不到 env.example 文件")
        return False
    
    if env_file.exists():
        print("✓ .env 文件已存在")
        return True
    
    # 复制环境变量模板
    try:
        shutil.copy(env_example, env_file)
        print("✓ 已创建 .env 文件")
        print("请编辑 .env 文件，配置相应的API密钥和模型选择")
        return True
    except Exception as e:
        print(f"✗ 创建 .env 文件失败: {e}")
        return False


def get_user_preferences():
    """获取用户偏好设置"""
    print("\n=== 模型选择配置 ===")
    
    print("请选择你想要的配置:")
    print("1. 快速开始 (使用免费模型)")
    print("2. 高性能 (使用付费模型)")
    print("3. 自定义配置")
    print("4. 跳过配置")
    
    while True:
        try:
            choice = input("\n请输入选择 (1-4): ").strip()
            if choice in ["1", "2", "3", "4"]:
                break
            print("请输入有效的选择 (1-4)")
        except KeyboardInterrupt:
            print("\n\n配置已取消")
            return None
    
    if choice == "1":
        return setup_free_models()
    elif choice == "2":
        return setup_premium_models()
    elif choice == "3":
        return setup_custom_models()
    else:
        return True


def setup_free_models():
    """设置免费模型配置"""
    print("\n=== 配置免费模型 ===")
    
    # 读取当前.env文件
    env_file = Path(".env")
    if not env_file.exists():
        print("错误: .env 文件不存在")
        return False
    
    # 更新配置为免费模型
    content = env_file.read_text(encoding='utf-8')
    
    # 设置语音识别模型为whisper
    content = content.replace(
        "DEFAULT_SPEECH_MODEL=google",
        "DEFAULT_SPEECH_MODEL=whisper"
    )
    
    # 设置AI模型为gpt-3.5-turbo
    content = content.replace(
        "DEFAULT_AI_MODEL=gpt-3.5-turbo",
        "DEFAULT_AI_MODEL=gpt-3.5-turbo"
    )
    
    # 设置Whisper模型大小为tiny（更快）
    content = content.replace(
        "WHISPER_MODEL_SIZE=base",
        "WHISPER_MODEL_SIZE=tiny"
    )
    
    # 写入更新后的配置
    env_file.write_text(content, encoding='utf-8')
    
    print("✓ 已配置免费模型:")
    print("  - 语音识别: OpenAI Whisper (tiny)")
    print("  - AI分析: GPT-3.5-turbo")
    print("\n注意: 使用GPT-3.5-turbo需要OpenAI API密钥")
    
    return True


def setup_premium_models():
    """设置高性能模型配置"""
    print("\n=== 配置高性能模型 ===")
    
    # 读取当前.env文件
    env_file = Path(".env")
    if not env_file.exists():
        print("错误: .env 文件不存在")
        return False
    
    # 更新配置为高性能模型
    content = env_file.read_text(encoding='utf-8')
    
    # 设置语音识别模型为azure
    content = content.replace(
        "DEFAULT_SPEECH_MODEL=google",
        "DEFAULT_SPEECH_MODEL=azure"
    )
    
    # 设置AI模型为gpt-4
    content = content.replace(
        "DEFAULT_AI_MODEL=gpt-3.5-turbo",
        "DEFAULT_AI_MODEL=gpt-4"
    )
    
    # 写入更新后的配置
    env_file.write_text(content, encoding='utf-8')
    
    print("✓ 已配置高性能模型:")
    print("  - 语音识别: Azure Speech Services")
    print("  - AI分析: GPT-4")
    print("\n注意: 需要配置Azure和OpenAI的API密钥")
    
    return True


def setup_custom_models():
    """设置自定义模型配置"""
    print("\n=== 自定义模型配置 ===")
    
    print("可用的语音识别模型:")
    print("1. google - Google Speech Recognition (免费)")
    print("2. whisper - OpenAI Whisper (免费)")
    print("3. azure - Azure Speech Services (付费)")
    print("4. baidu - 百度语音识别 (付费)")
    print("5. aliyun - 阿里云智能语音 (付费)")
    
    speech_choice = input("\n请选择语音识别模型 (1-5): ").strip()
    
    speech_models = {
        "1": "google",
        "2": "whisper", 
        "3": "azure",
        "4": "baidu",
        "5": "aliyun"
    }
    
    if speech_choice not in speech_models:
        print("无效选择，使用默认值")
        speech_choice = "1"
    
    print("\n可用的AI分析模型:")
    print("1. gpt-3.5-turbo - OpenAI GPT-3.5 (平衡)")
    print("2. gpt-4 - OpenAI GPT-4 (高性能)")
    print("3. claude-3-sonnet - Anthropic Claude 3 (平衡)")
    print("4. claude-3-opus - Anthropic Claude 3 (高性能)")
    
    ai_choice = input("\n请选择AI分析模型 (1-4): ").strip()
    
    ai_models = {
        "1": "gpt-3.5-turbo",
        "2": "gpt-4",
        "3": "claude-3-sonnet-20240229",
        "4": "claude-3-opus-20240229"
    }
    
    if ai_choice not in ai_models:
        print("无效选择，使用默认值")
        ai_choice = "1"
    
    # 更新配置
    env_file = Path(".env")
    if env_file.exists():
        content = env_file.read_text(encoding='utf-8')
        
        # 更新语音识别模型
        content = content.replace(
            "DEFAULT_SPEECH_MODEL=google",
            f"DEFAULT_SPEECH_MODEL={speech_models[speech_choice]}"
        )
        
        # 更新AI模型
        content = content.replace(
            "DEFAULT_AI_MODEL=gpt-3.5-turbo",
            f"DEFAULT_AI_MODEL={ai_models[ai_choice]}"
        )
        
        # 如果是whisper，询问模型大小
        if speech_models[speech_choice] == "whisper":
            print("\nWhisper模型大小选项:")
            print("1. tiny - 最快，准确度较低")
            print("2. base - 平衡速度和准确度")
            print("3. small - 较高准确度")
            print("4. medium - 高准确度")
            print("5. large - 最高准确度，最慢")
            
            size_choice = input("请选择模型大小 (1-5): ").strip()
            sizes = ["tiny", "base", "small", "medium", "large"]
            
            if size_choice.isdigit() and 1 <= int(size_choice) <= 5:
                size = sizes[int(size_choice) - 1]
                content = content.replace(
                    "WHISPER_MODEL_SIZE=base",
                    f"WHISPER_MODEL_SIZE={size}"
                )
        
        env_file.write_text(content, encoding='utf-8')
        print(f"\n✓ 已配置自定义模型:")
        print(f"  - 语音识别: {speech_models[speech_choice]}")
        print(f"  - AI分析: {ai_models[ai_choice]}")
    
    return True


def check_api_keys():
    """检查API密钥配置"""
    print("\n=== 检查API密钥配置 ===")
    
    env_file = Path(".env")
    if not env_file.exists():
        print("✗ .env 文件不存在")
        return False
    
    # 读取配置
    content = env_file.read_text(encoding='utf-8')
    
    # 检查语音识别模型
    if "DEFAULT_SPEECH_MODEL=whisper" in content:
        print("✓ Whisper模型无需API密钥")
    elif "DEFAULT_SPEECH_MODEL=google" in content:
        print("✓ Google模型无需API密钥")
    elif "DEFAULT_SPEECH_MODEL=azure" in content:
        if "AZURE_SPEECH_KEY=" in content and "AZURE_SPEECH_REGION=" in content:
            print("✓ Azure配置完整")
        else:
            print("✗ Azure配置不完整，需要AZURE_SPEECH_KEY和AZURE_SPEECH_REGION")
    elif "DEFAULT_SPEECH_MODEL=baidu" in content:
        if all(key in content for key in ["BAIDU_APP_ID=", "BAIDU_API_KEY=", "BAIDU_SECRET_KEY="]):
            print("✓ 百度配置完整")
        else:
            print("✗ 百度配置不完整，需要BAIDU_APP_ID、BAIDU_API_KEY和BAIDU_SECRET_KEY")
    elif "DEFAULT_SPEECH_MODEL=aliyun" in content:
        if all(key in content for key in ["ALIYUN_ACCESS_KEY_ID=", "ALIYUN_ACCESS_KEY_SECRET="]):
            print("✓ 阿里云配置完整")
        else:
            print("✗ 阿里云配置不完整，需要ALIYUN_ACCESS_KEY_ID和ALIYUN_ACCESS_KEY_SECRET")
    
    # 检查AI模型
    if "DEFAULT_AI_MODEL=gpt-" in content:
        if "OPENAI_API_KEY=" in content:
            print("✓ OpenAI配置完整")
        else:
            print("✗ OpenAI配置不完整，需要OPENAI_API_KEY")
    elif "DEFAULT_AI_MODEL=claude-" in content:
        if "ANTHROPIC_API_KEY=" in content:
            print("✓ Anthropic配置完整")
        else:
            print("✗ Anthropic配置不完整，需要ANTHROPIC_API_KEY")
    
    return True


def create_data_directory():
    """创建数据目录"""
    print("\n=== 创建数据目录 ===")
    
    data_dir = Path("data")
    if not data_dir.exists():
        data_dir.mkdir(exist_ok=True)
        print("✓ 已创建data目录")
    else:
        print("✓ data目录已存在")
    
    # 创建示例音频文件说明
    readme_file = data_dir / "README.txt"
    if not readme_file.exists():
        readme_content = """数据目录说明

请将音频文件（MP3、WAV、M4A等格式）放在此目录中。

支持的格式：
- MP3 (.mp3)
- WAV (.wav) 
- M4A (.m4a)

注意事项：
1. 文件大小建议不超过100MB
2. 音频质量越高，识别效果越好
3. 支持中文、英文等多种语言
"""
        readme_file.write_text(readme_content, encoding='utf-8')
        print("✓ 已创建数据目录说明文件")
    
    return True


def start_application():
    """启动应用"""
    print("\n=== 启动应用 ===")
    
    print("准备启动MP3 to Note应用...")
    print("应用启动后，你可以:")
    print("1. 访问 http://localhost:8000 使用Web界面")
    print("2. 将音频文件放入data目录")
    print("3. 使用API进行语音转文字和AI分析")
    
    start = input("\n是否现在启动应用? (y/n): ").strip().lower()
    
    if start in ['y', 'yes', '是']:
        try:
            print("正在启动应用...")
            subprocess.run([sys.executable, "main.py"], check=True)
        except KeyboardInterrupt:
            print("\n应用已停止")
        except subprocess.CalledProcessError as e:
            print(f"启动失败: {e}")
        except FileNotFoundError:
            print("错误: 找不到main.py文件")
    else:
        print("你可以稍后手动运行: python main.py")


def main():
    """主函数"""
    print("MP3 to Note 设置向导")
    print("=" * 50)
    
    # 检查Python版本
    if not check_python_version():
        return
    
    # 检查依赖包
    if not check_dependencies():
        print("\n请先安装依赖包:")
        print("pip install -r requirements.txt")
        return
    
    # 设置环境变量
    if not setup_environment():
        return
    
    # 获取用户偏好
    if not get_user_preferences():
        return
    
    # 检查API密钥配置
    check_api_keys()
    
    # 创建数据目录
    create_data_directory()
    
    # 启动应用
    start_application()
    
    print("\n设置完成！")
    print("\n使用说明:")
    print("1. 编辑 .env 文件，配置相应的API密钥")
    print("2. 将音频文件放入data目录")
    print("3. 运行 python main.py 启动应用")
    print("4. 访问 http://localhost:8000 使用Web界面")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n设置已取消")
    except Exception as e:
        print(f"\n设置过程中出现错误: {e}")
        print("请检查配置或联系技术支持")



