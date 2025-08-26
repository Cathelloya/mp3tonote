import os
import speech_recognition as sr
from pydub import AudioSegment
from pydub.silence import split_on_silence
import tempfile
import time
from typing import List, Tuple, Optional
import logging
import requests
import json
import base64
import hashlib
import hmac
from datetime import datetime
try:
    import whisper
except ImportError:
    whisper = None
from models import TranscriptionResult, SpeechRecognitionModel, ModelConfig
from config import Config

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AudioProcessor:
    def __init__(self, model_config: Optional[ModelConfig] = None):
        self.model_config = model_config or Config.get_model_config()
        self.recognizer = sr.Recognizer()
        self.recognizer.energy_threshold = 300
        self.recognizer.dynamic_energy_threshold = True
        
        # 初始化Whisper模型（如果需要）
        self.whisper_model = None
        if self.model_config.speech_recognition_model == SpeechRecognitionModel.WHISPER:
            self._load_whisper_model()

    def _load_whisper_model(self):
        """检测并加载 Whisper 模型；若未下载则按配置目录先下载后加载。"""
        try:
            if whisper is None:
                raise ImportError("whisper 未安装，请先安装 openai-whisper 依赖")

            # 设置缓存与镜像环境变量
            whisper_model_path = Config.get_whisper_model_path()
            os.environ["XDG_CACHE_HOME"] = whisper_model_path
            if getattr(Config, "HF_ENDPOINT", ""):
                os.environ["HF_ENDPOINT"] = Config.HF_ENDPOINT
            if getattr(Config, "HUGGINGFACE_HUB_BASE_URL", ""):
                os.environ["HUGGINGFACE_HUB_BASE_URL"] = Config.HUGGINGFACE_HUB_BASE_URL
            if getattr(Config, "HUGGINGFACE_HUB_CACHE", ""):
                os.environ["HUGGINGFACE_HUB_CACHE"] = Config.HUGGINGFACE_HUB_CACHE

            # 检查GPU可用性
            device = "cuda" if self._check_cuda_available() else "cpu"
            logger.info(f"使用设备: {device}")
            
            logger.info(f"检查/加载 Whisper 模型: {self.model_config.whisper_model_size} 至 {whisper_model_path}")
            # whisper.load_model 会在 download_root 缓存缺失时自动下载
            self.whisper_model = whisper.load_model(
                self.model_config.whisper_model_size,
                download_root=whisper_model_path,
                device=device
            )
            logger.info(f"Whisper 模型就绪: {self.model_config.whisper_model_size} (设备: {device})")
        except Exception as e:
            logger.error(f"加载Whisper模型失败: {e}")
            raise
    
    def _check_cuda_available(self):
        """检查CUDA是否可用"""
        try:
            import torch
            return torch.cuda.is_available()
        except ImportError:
            logger.warning("PyTorch未安装，无法使用GPU加速")
            return False
    
    def convert_mp3_to_wav(self, mp3_path: str) -> str:
        """将MP3文件转换为WAV格式"""
        try:
            audio = AudioSegment.from_mp3(mp3_path)
            # 创建临时WAV文件
            temp_wav = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
            audio.export(temp_wav.name, format="wav")
            return temp_wav.name
        except Exception as e:
            logger.error(f"转换MP3到WAV失败: {e}")
            raise
    
    def split_audio_on_silence(self, audio_path: str, min_silence_len: int = 1000, silence_thresh: int = -40) -> List[str]:
        """根据静音分割音频文件"""
        try:
            audio = AudioSegment.from_wav(audio_path)
            chunks = split_on_silence(
                audio,
                min_silence_len=min_silence_len,
                silence_thresh=silence_thresh
            )
            
            chunk_paths = []
            for i, chunk in enumerate(chunks):
                chunk_path = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
                chunk.export(chunk_path.name, format="wav")
                chunk_paths.append(chunk_path.name)
            
            return chunk_paths
        except Exception as e:
            logger.error(f"分割音频失败: {e}")
            raise
    
    def transcribe_chunk(self, chunk_path: str) -> Tuple[str, float]:
        """转写单个音频块"""
        try:
            with sr.AudioFile(chunk_path) as source:
                audio = self.recognizer.record(source)
                start_time = time.time()
                
                if self.model_config.speech_recognition_model == SpeechRecognitionModel.GOOGLE:
                    text = self.recognizer.recognize_google(
                        audio, 
                        language=self.model_config.language
                    )
                elif self.model_config.speech_recognition_model == SpeechRecognitionModel.WHISPER:
                    text = self._transcribe_with_whisper(chunk_path)
                elif self.model_config.speech_recognition_model == SpeechRecognitionModel.AZURE:
                    text = self._transcribe_with_azure(chunk_path)
                elif self.model_config.speech_recognition_model == SpeechRecognitionModel.BAIDU:
                    text = self._transcribe_with_baidu(chunk_path)
                elif self.model_config.speech_recognition_model == SpeechRecognitionModel.ALIYUN:
                    text = self._transcribe_with_aliyun(chunk_path)
                else:
                    # 默认使用Google
                    text = self.recognizer.recognize_google(
                        audio, 
                        language=self.model_config.language
                    )
                
                processing_time = time.time() - start_time
                return text, processing_time
                
        except sr.UnknownValueError:
            logger.warning(f"无法识别音频内容: {chunk_path}")
            return "", 0
        except sr.RequestError as e:
            logger.error(f"语音识别服务错误: {e}")
            raise
        except Exception as e:
            logger.error(f"转写音频块失败: {e}")
            raise
    
    def _transcribe_with_whisper(self, audio_path: str) -> str:
        """使用Whisper模型转写"""
        try:
            if not self.whisper_model:
                self._load_whisper_model()
            
            # 规范化语言代码，如 zh-CN/zh_cn -> zh
            language = self._normalize_language(self.model_config.language)
            kwargs = {}
            if language:
                kwargs["language"] = language
            
            # 强制输出为简体中文
            result = self.whisper_model.transcribe(audio_path, **kwargs)
            text = result.get("text", "").strip()
            try:
                # 尽量将繁体转为简体（如果安装了 OpenCC，可选）
                import opencc
                converter = opencc.OpenCC('t2s.json')
                text = converter.convert(text)
            except Exception:
                # 无 opencc 时保持原文
                pass
            return text
        except Exception as e:
            logger.error(f"Whisper转写失败: {e}")
            raise

    def _normalize_language(self, language: Optional[str]) -> Optional[str]:
        """将语言代码规范化为 Whisper 支持的形式。
        - 将类似 zh-CN/zh_cn 标准化为 zh
        - 保留简单两字母代码（如 en, ja）
        - 如果无法识别则返回原值的小写
        - None 则交由 Whisper 自动检测
        """
        if not language:
            return None
        normalized = language.replace('_', '-').lower().strip()
        if '-' in normalized:
            normalized = normalized.split('-')[0]
        # 特例映射
        if normalized in ("zh-cn", "zh_cn"):
            normalized = "zh"
        # 可选：校验合法性（如果可用）
        try:
            from whisper.tokenizer import TO_LANGUAGE_CODE, LANGUAGES
            # 有的列表是名称->代码，有的是集合
            supported_codes = set(TO_LANGUAGE_CODE.values()) if hasattr(TO_LANGUAGE_CODE, 'values') else set()
            if normalized in supported_codes or normalized in LANGUAGES:
                return normalized
        except Exception:
            # 如果导入失败或校验异常，直接返回规范化结果
            pass
        return normalized
    
    def _transcribe_with_azure(self, audio_path: str) -> str:
        """使用Azure Speech Services转写"""
        try:
            if not Config.AZURE_SPEECH_KEY or not Config.AZURE_SPEECH_REGION:
                raise ValueError("Azure Speech Services配置不完整")
            
            # 读取音频文件
            with open(audio_path, "rb") as audio_file:
                audio_data = audio_file.read()
            
            # 构建请求
            url = f"https://{Config.AZURE_SPEECH_REGION}.stt.speech.microsoft.com/speech/recognition/conversation/cognitiveservices/v1"
            headers = {
                "Ocp-Apim-Subscription-Key": Config.AZURE_SPEECH_KEY,
                "Content-Type": "audio/wav",
                "Accept": "application/json"
            }
            
            response = requests.post(url, headers=headers, data=audio_data)
            response.raise_for_status()
            
            result = response.json()
            return result.get("DisplayText", "")
            
        except Exception as e:
            logger.error(f"Azure转写失败: {e}")
            raise
    
    def _transcribe_with_baidu(self, audio_path: str) -> str:
        """使用百度语音识别转写"""
        try:
            if not Config.BAIDU_APP_ID or not Config.BAIDU_API_KEY or not Config.BAIDU_SECRET_KEY:
                raise ValueError("百度语音识别配置不完整")
            
            # 读取音频文件
            with open(audio_path, "rb") as audio_file:
                audio_data = audio_file.read()
            
            # 获取访问令牌
            token_url = f"https://aip.baidubce.com/oauth/2.0/token?grant_type=client_credentials&client_id={Config.BAIDU_API_KEY}&client_secret={Config.BAIDU_SECRET_KEY}"
            token_response = requests.post(token_url)
            token_response.raise_for_status()
            access_token = token_response.json()["access_token"]
            
            # 调用语音识别API
            asr_url = f"https://vop.baidu.com/server_api?cuid={Config.BAIDU_APP_ID}&token={access_token}"
            headers = {"Content-Type": "application/json"}
            
            # 将音频转换为base64
            audio_base64 = base64.b64encode(audio_data).decode()
            data = {
                "format": "wav",
                "rate": 16000,
                "channel": 1,
                "token": access_token,
                "speech": audio_base64,
                "len": len(audio_data)
            }
            
            response = requests.post(asr_url, headers=headers, json=data)
            response.raise_for_status()
            
            result = response.json()
            if result.get("err_no") == 0:
                return result["result"][0]
            else:
                raise Exception(f"百度API错误: {result.get('err_msg', '未知错误')}")
                
        except Exception as e:
            logger.error(f"百度转写失败: {e}")
            raise
    
    def _transcribe_with_aliyun(self, audio_path: str) -> str:
        """使用阿里云智能语音转写"""
        try:
            if not Config.ALIYUN_ACCESS_KEY_ID or not Config.ALIYUN_ACCESS_KEY_SECRET:
                raise ValueError("阿里云智能语音配置不完整")
            
            # 读取音频文件
            with open(audio_path, "rb") as audio_file:
                audio_data = audio_file.read()
            
            # 构建请求参数
            timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
            nonce = hashlib.md5(str(time.time()).encode()).hexdigest()
            
            # 这里需要根据阿里云的具体API文档实现
            # 由于阿里云API比较复杂，这里提供一个基础框架
            logger.warning("阿里云智能语音API实现需要根据具体文档完善")
            return ""
            
        except Exception as e:
            logger.error(f"阿里云转写失败: {e}")
            raise
    
    def transcribe_audio(self, audio_path: str) -> TranscriptionResult:
        """转写完整的音频文件"""
        start_time = time.time()
        wav_path = None
        chunk_paths = []
        
        try:
            # 转换为WAV格式
            wav_path = self.convert_mp3_to_wav(audio_path)
            
            # 分割音频
            chunk_paths = self.split_audio_on_silence(
                wav_path,
                min_silence_len=Config.MIN_SILENCE_LEN,
                silence_thresh=Config.SILENCE_THRESH
            )
            
            # 转写每个块
            transcribed_texts = []
            total_processing_time = 0
            
            for chunk_path in chunk_paths:
                text, chunk_time = self.transcribe_chunk(chunk_path)
                if text:
                    transcribed_texts.append(text)
                total_processing_time += chunk_time
            
            # 合并文本
            full_text = " ".join(transcribed_texts)
            
            # 计算总处理时间
            total_time = time.time() - start_time
            
            # 清理临时文件
            if wav_path:
                os.unlink(wav_path)
            for chunk_path in chunk_paths:
                os.unlink(chunk_path)
            
            return TranscriptionResult(
                filename=os.path.basename(audio_path),
                text=full_text,
                confidence=0.8,  # 这里可以根据不同模型返回实际的置信度
                processing_time=total_time,
                model_used=self.model_config.speech_recognition_model.value
            )
            
        except Exception as e:
            # 清理临时文件
            if wav_path and os.path.exists(wav_path):
                os.unlink(wav_path)
            for chunk_path in chunk_paths:
                if os.path.exists(chunk_path):
                    os.unlink(chunk_path)
            raise e
    
    def batch_transcribe(self, audio_paths: List[str]) -> List[TranscriptionResult]:
        """批量转写音频文件"""
        results = []
        for audio_path in audio_paths:
            try:
                result = self.transcribe_audio(audio_path)
                results.append(result)
            except Exception as e:
                logger.error(f"转写文件失败 {audio_path}: {e}")
                # 创建失败的结果
                results.append(TranscriptionResult(
                    filename=os.path.basename(audio_path),
                    text="转写失败",
                    confidence=0.0,
                    processing_time=0.0,
                    model_used=self.model_config.speech_recognition_model.value
                ))
        return results
    
    def get_audio_info(self, audio_path: str) -> dict:
        """获取音频文件信息"""
        try:
            audio = AudioSegment.from_file(audio_path)
            return {
                "duration": len(audio) / 1000.0,  # 转换为秒
                "channels": audio.channels,
                "sample_width": audio.sample_width,
                "frame_rate": audio.frame_rate
            }
        except Exception as e:
            logger.error(f"获取音频信息失败: {e}")
            return {"duration": None}
