import os
import time
import logging
from typing import List, Optional
import openai
from models import AnalysisResult, TranscriptionResult, AIModel, ModelConfig
from config import Config

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AIAnalyzer:
    def __init__(self, model_config: Optional[ModelConfig] = None):
        self.model_config = model_config or Config.get_model_config()
        
        # 初始化OpenAI兼容客户端（支持 ModelScope、自定义网关等）
        api_key = Config.LLM_API_KEY or Config.OPENAI_API_KEY
        base_url = Config.LLM_BASE_URL or Config.OPENAI_BASE_URL
        if not api_key or not base_url:
            raise ValueError("LLM API配置不完整：请设置 LLM_BASE_URL 与 LLM_API_KEY")
        self.openai_client = openai.OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=Config.LLM_REQUEST_TIMEOUT
        )
        
        # 初始化Anthropic客户端
        if self.model_config.ai_model.value.startswith("claude"):
            api_key = os.getenv("ANTHROPIC_API_KEY")
            if not api_key:
                raise ValueError("Anthropic API密钥未设置")
            
            self.anthropic_client = anthropic.Anthropic(api_key=api_key)
        
        # 分析提示词模板
        self.analysis_prompt_template = """
请分析以下语音课程内容，并提供详细的知识点总结：

课程内容：
{transcription_text}

请按照以下格式进行分析：

1. 课程摘要（200-300字）：
2. 核心知识点（列出5-8个要点）：
3. 主要话题：
4. 难度等级（初级/中级/高级）：

请确保分析准确、全面，突出重要概念和关键信息。
"""
    
    def analyze_content(self, transcription: TranscriptionResult) -> AnalysisResult:
        """分析单个转录内容"""
        start_time = time.time()
        
        try:
            # 构建提示词
            prompt = self.analysis_prompt_template.format(
                transcription_text=transcription.text
            )
            
            # 根据选择的模型调用相应的API
            # 使用 OpenAI 兼容接口（支持自定义 base_url，如 ModelScope）
            analysis_text = self._analyze_with_openai(prompt)
            
            # 解析分析结果
            parsed_result = self._parse_analysis_response(analysis_text)
            
            processing_time = time.time() - start_time
            
            return AnalysisResult(
                filename=transcription.filename,
                summary=parsed_result.get("summary", ""),
                key_points=parsed_result.get("key_points", []),
                topics=parsed_result.get("topics", []),
                difficulty_level=parsed_result.get("difficulty_level", "未知"),
                processing_time=processing_time,
                model_used=self.model_config.ai_model.value
            )
            
        except Exception as e:
            logger.error(f"AI分析失败: {e}")
            # 返回默认结果
            return AnalysisResult(
                filename=transcription.filename,
                summary="分析失败",
                key_points=["分析失败"],
                topics=["分析失败"],
                difficulty_level="未知",
                processing_time=time.time() - start_time,
                model_used=self.model_config.ai_model.value
            )
    
    def _analyze_with_openai(self, prompt: str) -> str:
        """使用OpenAI API进行分析"""
        try:
            # 支持流式与非流式
            if Config.LLM_STREAM:
                stream = self.openai_client.chat.completions.create(
                    model=(Config.LLM_MODEL or self.model_config.ai_model.value),
                    messages=[
                        {"role": "system", "content": "你是一个专业的课程内容分析师，擅长总结和提炼语音课程的核心知识点。请使用简体中文回答。"},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=1000,
                    temperature=0.3,
                    stream=True
                )
                chunks = []
                for chunk in stream:
                    if chunk.choices and chunk.choices[0].delta and chunk.choices[0].delta.content:
                        chunks.append(chunk.choices[0].delta.content)
                return "".join(chunks)
            else:
                response = self.openai_client.chat.completions.create(
                    model=(Config.LLM_MODEL or self.model_config.ai_model.value),
                    messages=[
                        {"role": "system", "content": "你是一个专业的课程内容分析师，擅长总结和提炼语音课程的核心知识点。请使用简体中文回答。"},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=1000,
                    temperature=0.3
                )
                return response.choices[0].message.content
            
        except Exception as e:
            logger.error(f"OpenAI API调用失败: {e}")
            raise
    
    def _analyze_with_anthropic(self, prompt: str) -> str:
        """使用Anthropic Claude API进行分析"""
        try:
            response = self.anthropic_client.messages.create(
                model=self.model_config.ai_model.value,
                max_tokens=1000,
                temperature=0.3,
                system="你是一个专业的课程内容分析师，擅长总结和提炼语音课程的核心知识点。",
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            return response.content[0].text
            
        except Exception as e:
            logger.error(f"Anthropic API调用失败: {e}")
            raise
    
    def _parse_analysis_response(self, response_text: str) -> dict:
        """解析AI分析响应文本"""
        try:
            # 简单的文本解析逻辑
            lines = response_text.split('\n')
            result = {
                "summary": "",
                "key_points": [],
                "topics": [],
                "difficulty_level": "未知"
            }
            
            current_section = None
            for line in lines:
                line = line.strip()
                if not line:
                    continue
                
                if "课程摘要" in line or "摘要" in line:
                    current_section = "summary"
                elif "核心知识点" in line or "知识点" in line:
                    current_section = "key_points"
                elif "主要话题" in line or "话题" in line:
                    current_section = "topics"
                elif "难度等级" in line or "难度" in line:
                    current_section = "difficulty_level"
                elif current_section == "summary" and line and not line.startswith(("1.", "2.", "3.", "4.")):
                    result["summary"] += line + " "
                elif current_section == "key_points" and line and not line.startswith(("1.", "2.", "3.", "4.")):
                    if line.startswith("-") or line.startswith("•") or line.startswith("*"):
                        result["key_points"].append(line[1:].strip())
                    elif line and len(line) > 5:  # 简单的长度判断
                        result["key_points"].append(line)
                elif current_section == "topics" and line and not line.startswith(("1.", "2.", "3.", "4.")):
                    if line.startswith("-") or line.startswith("•") or line.startswith("*"):
                        result["topics"].append(line[1:].strip())
                    elif line and len(line) > 3:
                        result["topics"].append(line)
                elif current_section == "difficulty_level" and line and not line.startswith(("1.", "2.", "3.", "4.")):
                    if "初级" in line or "初级" in line:
                        result["difficulty_level"] = "初级"
                    elif "中级" in line or "中级" in line:
                        result["difficulty_level"] = "中级"
                    elif "高级" in line or "高级" in line:
                        result["difficulty_level"] = "高级"
            
            # 清理结果
            result["summary"] = result["summary"].strip()
            result["key_points"] = [point.strip() for point in result["key_points"] if point.strip()]
            result["topics"] = [topic.strip() for topic in result["topics"] if topic.strip()]
            
            return result
            
        except Exception as e:
            logger.error(f"解析分析响应失败: {e}")
            return {
                "summary": response_text[:200] + "..." if len(response_text) > 200 else response_text,
                "key_points": ["解析失败"],
                "topics": ["解析失败"],
                "difficulty_level": "未知"
            }
    
    def batch_analyze(self, transcriptions: List[TranscriptionResult]) -> List[AnalysisResult]:
        """批量分析多个转录结果"""
        results = []
        for transcription in transcriptions:
            try:
                result = self.analyze_content(transcription)
                results.append(result)
            except Exception as e:
                logger.error(f"分析转录失败 {transcription.filename}: {e}")
                # 创建失败的结果
                results.append(AnalysisResult(
                    filename=transcription.filename,
                    summary="分析失败",
                    key_points=["分析失败"],
                    topics=["分析失败"],
                    difficulty_level="未知",
                    processing_time=0.0,
                    model_used=self.model_config.ai_model.value
                ))
        return results
    
    def get_analysis_summary(self, analysis_results: List[AnalysisResult]) -> dict:
        """获取分析结果的整体摘要"""
        if not analysis_results:
            return {}
        
        total_files = len(analysis_results)
        successful_analyses = [r for r in analysis_results if r.summary != "分析失败"]
        
        # 统计难度分布
        difficulty_counts = {}
        for result in analysis_results:
            level = result.difficulty_level
            difficulty_counts[level] = difficulty_counts.get(level, 0) + 1
        
        # 统计话题分布
        all_topics = []
        for result in analysis_results:
            all_topics.extend(result.topics)
        
        topic_counts = {}
        for topic in all_topics:
            if topic != "分析失败" and topic != "无内容":
                topic_counts[topic] = topic_counts.get(topic, 0) + 1
        
        return {
            "total_files": total_files,
            "successful_analyses": len(successful_analyses),
            "success_rate": len(successful_analyses) / total_files if total_files > 0 else 0,
            "difficulty_distribution": difficulty_counts,
            "top_topic": max(topic_counts.items(), key=lambda x: x[1])[0] if topic_counts else "无",
            "average_processing_time": sum(r.processing_time for r in analysis_results) / total_files if total_files > 0 else 0
        }
