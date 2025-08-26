import os
from typing import Optional
from dotenv import load_dotenv
from pathlib import Path
from models import ModelConfig, SpeechRecognitionModel, AIModel

# 加载环境变量
load_dotenv()


class Config:
    """应用程序配置类"""
    
    # Whisper配置 - 使用更大的模型以获得更好的准确性
    # A100 40GB可以轻松运行large-v3模型
    WHISPER_MODEL_SIZE: str = os.getenv("WHISPER_MODEL_SIZE", "large-v3")
    WHISPER_MODELS_DIR: str = os.getenv("WHISPER_MODELS_DIR", "models")
    # Hugging Face 镜像/缓存（可选）
    HF_ENDPOINT: str = os.getenv("HF_ENDPOINT", "")
    HUGGINGFACE_HUB_BASE_URL: str = os.getenv("HUGGINGFACE_HUB_BASE_URL", "")
    HUGGINGFACE_HUB_CACHE: str = os.getenv("HUGGINGFACE_HUB_CACHE", "")
    
    # OpenAI配置
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

    # LLM（OpenAI兼容）配置
    LLM_API_TYPE: str = os.getenv("LLM_API_TYPE", "custom")
    # 例如 ModelScope: https://api-inference.modelscope.cn/v1/
    LLM_BASE_URL: str = os.getenv("LLM_BASE_URL", "https://api-inference.modelscope.cn/v1/")
    LLM_API_KEY: str = os.getenv("LLM_API_KEY", os.getenv("MODELSCOPE_ACCESS_TOKEN", ""))
    # 例如 ModelScope 模型：Qwen/Qwen2.5-Coder-32B-Instruct
    LLM_MODEL: str = os.getenv("LLM_MODEL", os.getenv("DEFAULT_AI_MODEL", "gpt-3.5-turbo"))
    # 请求超时/是否流式
    LLM_REQUEST_TIMEOUT: float = float(os.getenv("LLM_REQUEST_TIMEOUT", "60"))
    LLM_STREAM: bool = os.getenv("LLM_STREAM", "false").lower() == "true"
    
    # Azure配置
    AZURE_SPEECH_KEY: str = os.getenv("AZURE_SPEECH_KEY", "")
    AZURE_SPEECH_REGION: str = os.getenv("AZURE_SPEECH_REGION", "")
    
    # 百度配置
    BAIDU_APP_ID: str = os.getenv("BAIDU_APP_ID", "")
    BAIDU_API_KEY: str = os.getenv("BAIDU_API_KEY", "")
    BAIDU_SECRET_KEY: str = os.getenv("BAIDU_SECRET_KEY", "")
    
    # 阿里云配置
    ALIYUN_ACCESS_KEY_ID: str = os.getenv("ALIYUN_ACCESS_KEY_ID", "")
    ALIYUN_ACCESS_KEY_SECRET: str = os.getenv("ALIYUN_ACCESS_KEY_SECRET", "")
    ALIYUN_REGION: str = os.getenv("ALIYUN_REGION", "")
    
    # 模型配置
    DEFAULT_SPEECH_MODEL: SpeechRecognitionModel = SpeechRecognitionModel(
        os.getenv("DEFAULT_SPEECH_MODEL", "whisper")
    )
    DEFAULT_AI_MODEL: AIModel = AIModel(
        os.getenv("DEFAULT_AI_MODEL", "gpt-3.5-turbo")
    )
    DEFAULT_LANGUAGE: str = os.getenv("DEFAULT_LANGUAGE", "zh-CN")
    CONFIDENCE_THRESHOLD: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))
    
    # 音频处理配置
    AUDIO_CHUNK_SIZE: int = int(os.getenv("AUDIO_CHUNK_SIZE", "10000"))
    MIN_SILENCE_LEN: int = int(os.getenv("MIN_SILENCE_LEN", "1000"))
    SILENCE_THRESH: int = int(os.getenv("SILENCE_THRESH", "-40"))
    
    # 应用配置
    DEBUG: bool = os.getenv("DEBUG", "False").lower() == "true"
    MAX_FILE_SIZE: int = int(os.getenv("MAX_FILE_SIZE", "100"))  # MB
    SUPPORTED_FORMATS: list = os.getenv("SUPPORTED_FORMATS", "mp3,wav,m4a").split(",")
    DATA_UPLOAD_SUBFOLDER: str = os.getenv("DATA_UPLOAD_SUBFOLDER", "uploads")
    
    @classmethod
    def get_model_config(cls) -> ModelConfig:
        """获取默认模型配置"""
        return ModelConfig(
            speech_recognition_model=cls.DEFAULT_SPEECH_MODEL,
            ai_model=cls.DEFAULT_AI_MODEL,
            language=cls.DEFAULT_LANGUAGE,
            whisper_model_size=cls.WHISPER_MODEL_SIZE,
            confidence_threshold=cls.CONFIDENCE_THRESHOLD
        )
    
    @classmethod
    def validate_config(cls) -> bool:
        """验证配置是否完整"""
        required_configs = {
            "OpenAI": cls.OPENAI_API_KEY,
        }
        
        # 根据选择的语音模型验证配置
        if cls.DEFAULT_SPEECH_MODEL == SpeechRecognitionModel.AZURE:
            if not cls.AZURE_SPEECH_KEY or not cls.AZURE_SPEECH_REGION:
                return False
        elif cls.DEFAULT_SPEECH_MODEL == SpeechRecognitionModel.BAIDU:
            if not cls.BAIDU_APP_ID or not cls.BAIDU_API_KEY or not cls.BAIDU_SECRET_KEY:
                return False
        elif cls.DEFAULT_SPEECH_MODEL == SpeechRecognitionModel.ALIYUN:
            if not cls.ALIYUN_ACCESS_KEY_ID or not cls.ALIYUN_ACCESS_KEY_SECRET:
                return False
        
        return True
    
    @classmethod
    def get_supported_models(cls) -> dict:
        """获取支持的模型信息"""
        return {
            "speech_recognition": {
                "google": {
                    "name": "Google Speech Recognition",
                    "description": "Google提供的免费语音识别服务",
                    "supported_languages": ["zh-CN", "en-US", "ja-JP", "ko-KR"],
                    "accuracy": "高",
                    "speed": "快",
                    "cost": "免费"
                },
                "whisper": {
                    "name": "OpenAI Whisper",
                    "description": "OpenAI开源的语音识别模型",
                    "supported_languages": ["多语言支持"],
                    "accuracy": "很高",
                    "speed": "中等",
                    "cost": "免费"
                },
                "azure": {
                    "name": "Azure Speech Services",
                    "description": "微软Azure提供的企业级语音服务",
                    "supported_languages": ["100+种语言"],
                    "accuracy": "很高",
                    "speed": "快",
                    "cost": "按使用量计费"
                },
                "baidu": {
                    "name": "百度语音识别",
                    "description": "百度提供的语音识别服务",
                    "supported_languages": ["中文", "英文"],
                    "accuracy": "高",
                    "speed": "快",
                    "cost": "按使用量计费"
                },
                "aliyun": {
                    "name": "阿里云智能语音",
                    "description": "阿里云提供的语音识别服务",
                    "supported_languages": ["中文", "英文"],
                    "accuracy": "高",
                    "speed": "快",
                    "cost": "按使用量计费"
                }
            },
            "ai_analysis": {
                "gpt-3.5-turbo": {
                    "name": "GPT-3.5 Turbo",
                    "description": "OpenAI的GPT-3.5模型，平衡性能和成本",
                    "supported_languages": ["多语言"],
                    "accuracy": "高",
                    "speed": "快",
                    "cost": "中等"
                },
                "gpt-4": {
                    "name": "GPT-4",
                    "description": "OpenAI的GPT-4模型，最高性能",
                    "supported_languages": ["多语言"],
                    "accuracy": "很高",
                    "speed": "中等",
                    "cost": "高"
                },
                "claude-3-opus-20240229": {
                    "name": "Claude 3 Opus",
                    "description": "Anthropic的Claude 3 Opus模型",
                    "supported_languages": ["多语言"],
                    "accuracy": "很高",
                    "speed": "中等",
                    "cost": "高"
                }
            }
        }

    @classmethod
    def get_whisper_model_path(cls) -> str:
        """获取/创建 Whisper 模型缓存目录路径"""
        models_dir = Path(cls.WHISPER_MODELS_DIR)
        models_dir.mkdir(parents=True, exist_ok=True)
        return str(models_dir)

    @classmethod
    def get_data_upload_path(cls) -> str:
        """获取数据上传路径 data/<subfolder> 并确保存在"""
        upload_path = Path("data") / cls.DATA_UPLOAD_SUBFOLDER
        upload_path.mkdir(parents=True, exist_ok=True)
        return str(upload_path)



