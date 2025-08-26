from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum


class ProcessingStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class SpeechRecognitionModel(str, Enum):
    GOOGLE = "google"
    WHISPER = "whisper"
    AZURE = "azure"
    BAIDU = "baidu"
    ALIYUN = "aliyun"


class AIModel(str, Enum):
    GPT_3_5_TURBO = "gpt-3.5-turbo"
    GPT_4 = "gpt-4"
    GPT_4_TURBO = "gpt-4-turbo-preview"
    CLAUDE_3_OPUS = "claude-3-opus-20240229"
    CLAUDE_3_SONNET = "claude-3-sonnet-20240229"
    CLAUDE_3_HAIKU = "claude-3-haiku-20240307"


class ModelConfig(BaseModel):
    speech_recognition_model: SpeechRecognitionModel = SpeechRecognitionModel.GOOGLE
    ai_model: AIModel = AIModel.GPT_3_5_TURBO
    language: str = "zh-CN"
    whisper_model_size: str = "base"  # tiny, base, small, medium, large
    confidence_threshold: float = 0.7


class AudioFile(BaseModel):
    filename: str
    file_path: str
    size: int
    duration: Optional[float] = None
    status: ProcessingStatus = ProcessingStatus.PENDING
    created_at: datetime = datetime.now()


class TranscriptionResult(BaseModel):
    filename: str
    text: str
    confidence: float
    processing_time: float
    model_used: str
    created_at: datetime = datetime.now()


class AnalysisResult(BaseModel):
    filename: str
    summary: str
    key_points: List[str]
    topics: List[str]
    difficulty_level: str
    processing_time: float
    model_used: str
    created_at: datetime = datetime.now()


class ProcessingRequest(BaseModel):
    filenames: List[str]
    include_analysis: bool = True
    # 使用别名以避免 Pydantic v2 保留名冲突；请求体仍可用 model_config
    config_override: Optional[ModelConfig] = Field(default=None, alias="model_config")


class ProcessingResponse(BaseModel):
    success: bool
    message: str
    results: Optional[List[TranscriptionResult]] = None
    analysis_results: Optional[List[AnalysisResult]] = None


class ErrorResponse(BaseModel):
    error: str
    message: str
    details: Optional[str] = None


class ModelInfo(BaseModel):
    name: str
    description: str
    supported_languages: List[str]
    accuracy: str
    speed: str
    cost: str
