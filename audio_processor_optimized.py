import os
import tempfile
import time
from typing import List, Optional
import logging
from pydub import AudioSegment
try:
    from faster_whisper import WhisperModel
    FASTER_WHISPER_AVAILABLE = True
except ImportError:
    FASTER_WHISPER_AVAILABLE = False
    try:
        import whisper
        WHISPER_AVAILABLE = True
    except ImportError:
        WHISPER_AVAILABLE = False

from models import TranscriptionResult, SpeechRecognitionModel, ModelConfig
from config import Config

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class OptimizedAudioProcessor:
    """优化版本的音频处理器，专注于GPU加速和高性能"""
    
    def __init__(self, model_config: Optional[ModelConfig] = None):
        self.model_config = model_config or Config.get_model_config()
        self.whisper_model = None
        
        # 只支持Whisper相关的模型，因为它们最适合GPU加速
        if self.model_config.speech_recognition_model == SpeechRecognitionModel.WHISPER:
            self._load_whisper_model()

    def _load_whisper_model(self):
        """加载优化的Whisper模型"""
        try:
            # 检查GPU可用性
            device = "cuda" if self._check_cuda_available() else "cpu"
            logger.info(f"使用设备: {device}")
            
            # 设置缓存路径
            whisper_model_path = Config.get_whisper_model_path()
            os.makedirs(whisper_model_path, exist_ok=True)
            
            if FASTER_WHISPER_AVAILABLE:
                # 使用Faster-Whisper（推荐）
                logger.info(f"使用Faster-Whisper加载模型: {self.model_config.whisper_model_size}")
                
                # Faster-Whisper配置
                compute_type = "float16" if device == "cuda" else "int8"
                
                self.whisper_model = WhisperModel(
                    self.model_config.whisper_model_size,
                    device=device,
                    compute_type=compute_type,
                    download_root=whisper_model_path,
                    # A100可以使用更大的batch_size
                    cpu_threads=0,  # 使用所有CPU线程
                    num_workers=4   # 并行工作线程
                )
                self._use_faster_whisper = True
                logger.info(f"Faster-Whisper模型加载完成 (设备: {device}, 计算类型: {compute_type})")
                
            elif WHISPER_AVAILABLE:
                # 回退到原版Whisper
                logger.info(f"回退到原版Whisper: {self.model_config.whisper_model_size}")
                import whisper
                self.whisper_model = whisper.load_model(
                    self.model_config.whisper_model_size,
                    download_root=whisper_model_path,
                    device=device
                )
                self._use_faster_whisper = False
                logger.info(f"原版Whisper模型加载完成 (设备: {device})")
            else:
                raise ImportError("未找到Whisper或Faster-Whisper，请安装其中一个")
                
        except Exception as e:
            logger.error(f"加载Whisper模型失败: {e}")
            raise
    
    def _check_cuda_available(self):
        """检查CUDA是否可用"""
        try:
            import torch
            available = torch.cuda.is_available()
            if available:
                device_count = torch.cuda.device_count()
                device_name = torch.cuda.get_device_name(0)
                logger.info(f"检测到 {device_count} 个CUDA设备，主设备: {device_name}")
            return available
        except ImportError:
            logger.warning("PyTorch未安装，无法使用GPU加速")
            return False
    
    def convert_to_wav(self, audio_path: str, target_sample_rate: int = 16000) -> str:
        """将音频转换为Whisper要求的格式"""
        try:
            audio = AudioSegment.from_file(audio_path)
            
            # 转换为单声道，16kHz采样率（Whisper的标准）
            audio = audio.set_channels(1).set_frame_rate(target_sample_rate)
            
            # 创建临时WAV文件
            temp_wav = tempfile.NamedTemporaryFile(suffix='.wav', delete=False)
            audio.export(temp_wav.name, format="wav")
            return temp_wav.name
        except Exception as e:
            logger.error(f"音频格式转换失败: {e}")
            raise
    
    def transcribe_with_faster_whisper(self, audio_path: str) -> str:
        """使用Faster-Whisper进行转写"""
        try:
            # 语言配置
            language = self._normalize_language(self.model_config.language)
            
            # Faster-Whisper转写配置
            segments, info = self.whisper_model.transcribe(
                audio_path,
                language=language,
                beam_size=5,           # 提高准确性
                best_of=5,             # 选择最佳结果
                temperature=0.0,       # 确定性输出
                compression_ratio_threshold=2.4,  # 压缩比阈值
                log_prob_threshold=-1.0,           # 日志概率阈值
                no_speech_threshold=0.6,           # 静音检测阈值
                condition_on_previous_text=True,   # 基于前文条件化
                word_timestamps=False,             # 不需要词级时间戳以提高速度
                vad_filter=True,                   # 使用VAD过滤
                vad_parameters=dict(
                    min_silence_duration_ms=500,
                    max_speech_duration_s=30
                )
            )
            
            # 提取文本
            text_segments = []
            for segment in segments:
                text_segments.append(segment.text.strip())
            
            full_text = " ".join(text_segments)
            
            # 简繁转换（如果需要）
            try:
                import opencc
                converter = opencc.OpenCC('t2s.json')
                full_text = converter.convert(full_text)
            except ImportError:
                pass  # 没有安装opencc，跳过转换
            
            return full_text
            
        except Exception as e:
            logger.error(f"Faster-Whisper转写失败: {e}")
            raise
    
    def transcribe_with_original_whisper(self, audio_path: str) -> str:
        """使用原版Whisper进行转写（优化版本）"""
        try:
            language = self._normalize_language(self.model_config.language)
            
            # 原版Whisper转写，使用兼容参数
            kwargs = {
                "language": language,
                "fp16": True,           # 使用半精度浮点数加速
                "verbose": False,       # 减少输出
                "temperature": 0.0,     # 确定性输出
            }
            
            # 只在支持的版本中添加这些参数
            try:
                # 测试是否支持这些参数
                import whisper
                if hasattr(whisper.DecodingOptions, '__init__'):
                    import inspect
                    init_params = inspect.signature(whisper.DecodingOptions.__init__).parameters
                    
                    if 'compression_ratio_threshold' in init_params:
                        kwargs['compression_ratio_threshold'] = 2.4
                    if 'log_prob_threshold' in init_params:
                        kwargs['log_prob_threshold'] = -1.0
                    if 'no_speech_threshold' in init_params:
                        kwargs['no_speech_threshold'] = 0.6
                    if 'condition_on_previous_text' in init_params:
                        kwargs['condition_on_previous_text'] = True
            except Exception:
                # 如果检查失败，使用基础参数
                pass
            
            result = self.whisper_model.transcribe(audio_path, **kwargs)
            
            text = result.get("text", "").strip()
            
            # 简繁转换（如果需要）
            try:
                import opencc
                converter = opencc.OpenCC('t2s.json')
                text = converter.convert(text)
            except ImportError:
                pass
            
            return text
            
        except Exception as e:
            logger.error(f"原版Whisper转写失败: {e}")
            raise
    
    def _normalize_language(self, language: Optional[str]) -> Optional[str]:
        """规范化语言代码"""
        if not language:
            return None
        normalized = language.replace('_', '-').lower().strip()
        if '-' in normalized:
            normalized = normalized.split('-')[0]
        if normalized in ("zh-cn", "zh_cn"):
            normalized = "zh"
        return normalized
    
    def transcribe_audio(self, audio_path: str) -> TranscriptionResult:
        """优化版本的音频转写"""
        start_time = time.time()
        wav_path = None
        
        try:
            logger.info(f"开始转写音频文件: {os.path.basename(audio_path)}")
            
            # 转换音频格式
            wav_path = self.convert_to_wav(audio_path)
            
            # 根据可用的Whisper版本选择转写方法
            if self._use_faster_whisper:
                text = self.transcribe_with_faster_whisper(wav_path)
            else:
                text = self.transcribe_with_original_whisper(wav_path)
            
            # 计算处理时间
            processing_time = time.time() - start_time
            
            logger.info(f"转写完成，耗时: {processing_time:.2f}秒")
            
            # 清理临时文件
            if wav_path and os.path.exists(wav_path):
                os.unlink(wav_path)
            
            return TranscriptionResult(
                filename=os.path.basename(audio_path),
                text=text,
                confidence=0.9,  # Faster-Whisper通常有更高的准确性
                processing_time=processing_time,
                model_used=f"faster-whisper-{self.model_config.whisper_model_size}" if self._use_faster_whisper 
                          else f"whisper-{self.model_config.whisper_model_size}"
            )
            
        except Exception as e:
            # 清理临时文件
            if wav_path and os.path.exists(wav_path):
                os.unlink(wav_path)
            
            logger.error(f"转写失败: {e}")
            
            # 返回失败结果
            return TranscriptionResult(
                filename=os.path.basename(audio_path),
                text=f"转写失败: {str(e)}",
                confidence=0.0,
                processing_time=time.time() - start_time,
                model_used=f"faster-whisper-{self.model_config.whisper_model_size}" if self._use_faster_whisper 
                          else f"whisper-{self.model_config.whisper_model_size}"
            )
    
    def batch_transcribe(self, audio_paths: List[str]) -> List[TranscriptionResult]:
        """批量转写音频文件"""
        results = []
        total_start = time.time()
        
        logger.info(f"开始批量转写 {len(audio_paths)} 个文件")
        
        for i, audio_path in enumerate(audio_paths, 1):
            logger.info(f"处理文件 {i}/{len(audio_paths)}: {os.path.basename(audio_path)}")
            result = self.transcribe_audio(audio_path)
            results.append(result)
        
        total_time = time.time() - total_start
        logger.info(f"批量转写完成，总耗时: {total_time:.2f}秒，平均每文件: {total_time/len(audio_paths):.2f}秒")
        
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
