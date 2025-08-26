import os
import json
from typing import List
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from pathlib import Path
from datetime import datetime

from models import (
    ProcessingRequest, ProcessingResponse, ErrorResponse,
    TranscriptionResult, AnalysisResult, AudioFile, ModelConfig
)
from audio_processor import AudioProcessor
from audio_processor_optimized import OptimizedAudioProcessor
from ai_analyzer import AIAnalyzer
from config import Config
from contextlib import asynccontextmanager

# 全局模型实例（单例模式）
_audio_processor = None
_ai_analyzer = None

def get_audio_processor(model_config: ModelConfig = None) -> AudioProcessor:
    """获取音频处理器单例（优化版本）"""
    global _audio_processor
    if _audio_processor is None or (model_config and model_config != _audio_processor.model_config):
        # 优先使用优化版本
        try:
            _audio_processor = OptimizedAudioProcessor(model_config)
            print("✓ 使用优化版音频处理器（GPU加速）")
        except Exception as e:
            print(f"⚠ 优化版处理器加载失败，回退到标准版本: {e}")
            _audio_processor = AudioProcessor(model_config)
    return _audio_processor

def get_ai_analyzer(model_config: ModelConfig = None) -> AIAnalyzer:
    """获取AI分析器单例"""
    global _ai_analyzer
    if _ai_analyzer is None or (model_config and model_config != _ai_analyzer.model_config):
        _ai_analyzer = AIAnalyzer(model_config)
    return _ai_analyzer

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时的初始化
    # 验证配置
    if not Config.validate_config():
        print("警告: 配置验证失败，某些功能可能无法正常工作")
        print("请检查 .env 文件中的配置")
    
    # 暂时跳过模型初始化以测试应用启动
    print("✓ 应用启动完成（跳过模型初始化）")
    
    yield
    # 关闭时的清理（如果需要）

# 创建FastAPI应用
app = FastAPI(
    title="MP3 to Note",
    description="MP3语音课程转文字和知识点分析工具",
    version="1.0.0",
    lifespan=lifespan
)

# 添加CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件
app.mount("/static", StaticFiles(directory="static"), name="static")

# 设置模板
templates = Jinja2Templates(directory="templates")

# 数据目录
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

# 存储处理结果
processing_results = {}


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """主页"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/config")
async def get_config():
    """获取当前配置信息"""
    try:
        return {
            "speech_model": Config.DEFAULT_SPEECH_MODEL.value,
            "ai_model": Config.DEFAULT_AI_MODEL.value,
            "language": Config.DEFAULT_LANGUAGE,
            "whisper_model_size": Config.WHISPER_MODEL_SIZE,
            "confidence_threshold": Config.CONFIDENCE_THRESHOLD,
            "supported_formats": Config.SUPPORTED_FORMATS,
            "max_file_size": Config.MAX_FILE_SIZE
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取配置失败: {str(e)}")


@app.get("/api/models")
async def get_supported_models():
    """获取支持的模型信息"""
    try:
        return Config.get_supported_models()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取模型信息失败: {str(e)}")


@app.get("/api/files")
async def get_audio_files():
    """获取data目录下（含子目录）的所有音频文件"""
    try:
        audio_files = []
        audio_processor = get_audio_processor()
        for format_ext in Config.SUPPORTED_FORMATS:
            for file_path in DATA_DIR.rglob(f"*.{format_ext}"):
                file_info = audio_processor.get_audio_info(str(file_path))
                audio_file = AudioFile(
                    filename=str(file_path.relative_to(DATA_DIR)),  # 使用相对路径作为filename
                    file_path=str(file_path),
                    size=file_path.stat().st_size,
                    duration=file_info.get("duration"),
                )
                audio_files.append(audio_file)
        
        return {"files": audio_files}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取文件列表失败: {str(e)}")


@app.get("/api/tree")
async def get_tree():
    """返回 data 目录下的子目录与 mp3 文件树，用于侧边栏展示"""
    try:
        def build_node(path: Path):
            relative_path = str(path.relative_to(DATA_DIR)) if path != DATA_DIR else ""
            node = {
                "name": path.name,
                "path": relative_path,
                "type": "dir" if path.is_dir() else "file",
                "children": []
            }
            if path.is_dir():
                for p in sorted(path.iterdir()):
                    if p.is_dir() or any(p.name.lower().endswith(f".{ext}") for ext in Config.SUPPORTED_FORMATS):
                        node["children"].append(build_node(p))
            return node
        return build_node(DATA_DIR)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取目录树失败: {str(e)}")


@app.post("/api/process")
async def process_audio_files(
    request: ProcessingRequest,
    background_tasks: BackgroundTasks
):
    """处理音频文件（转写和分析）"""
    try:
        # 验证文件是否存在
        file_paths = []
        for filename in request.filenames:
            # 支持相对路径和绝对路径
            if filename.startswith('/'):
                # 绝对路径
                file_path = Path(filename)
            else:
                # 相对路径，相对于DATA_DIR
                file_path = DATA_DIR / filename
            
            if not file_path.exists():
                raise HTTPException(
                    status_code=400,
                    detail=f"文件不存在: {filename}"
                )
            file_paths.append(str(file_path))
        
        # 使用请求中的模型配置或默认配置（兼容别名）
        model_config = request.config_override or Config.get_model_config()
        
        # 在后台任务中处理
        task_id = f"task_{len(processing_results) + 1}"
        processing_results[task_id] = {
            "status": "processing",
            "message": "开始处理...",
            "results": None,
            "analysis_results": None,
            "model_config": model_config.dict(),
            "progress": {
                "current_step": "初始化",
                "current_file": 0,
                "total_files": len(file_paths),
                "current_file_name": "",
                "percentage": 0
            }
        }
        
        background_tasks.add_task(
            process_files_background,
            task_id,
            file_paths,
            request.include_analysis,
            model_config
        )
        
        return {
            "success": True,
            "message": "开始处理文件",
            "task_id": task_id,
            "model_config": model_config.dict()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


async def process_files_background(task_id: str, file_paths: List[str], include_analysis: bool, model_config: ModelConfig):
    """后台处理文件"""
    try:
        total_files = len(file_paths)
        
        # 初始化进度
        processing_results[task_id]["status"] = "processing"
        processing_results[task_id]["message"] = "开始处理音频文件..."
        processing_results[task_id]["progress"] = {
            "current_step": "转写",
            "current_file": 0,
            "total_files": total_files,
            "current_file_name": "",
            "percentage": 0
        }
        
        # 使用单例模式获取处理器
        audio_processor = get_audio_processor(model_config)
        ai_analyzer = get_ai_analyzer(model_config) if include_analysis else None
        
        # 逐个转写音频文件（支持进度显示）
        transcription_results = []
        for i, file_path in enumerate(file_paths):
            # 更新当前文件进度
            file_name = Path(file_path).name
            processing_results[task_id]["progress"]["current_file"] = i + 1
            processing_results[task_id]["progress"]["current_file_name"] = file_name
            processing_results[task_id]["progress"]["percentage"] = int((i / total_files) * 50)  # 转写占50%
            processing_results[task_id]["message"] = f"正在转写文件 ({i+1}/{total_files}): {file_name}"
            
            # 转写单个文件
            result = audio_processor.transcribe_audio(file_path)
            transcription_results.append(result)
        
        # 更新转写结果
        processing_results[task_id]["results"] = transcription_results
        processing_results[task_id]["progress"]["percentage"] = 50
        
        # AI分析（如果请求）
        analysis_results = []
        if include_analysis and ai_analyzer:
            processing_results[task_id]["progress"]["current_step"] = "AI分析"
            processing_results[task_id]["message"] = "开始AI知识点分析..."
            
            for i, transcription in enumerate(transcription_results):
                # 更新AI分析进度
                processing_results[task_id]["progress"]["current_file"] = i + 1
                processing_results[task_id]["progress"]["current_file_name"] = transcription.filename
                processing_results[task_id]["progress"]["percentage"] = 50 + int((i / total_files) * 50)
                processing_results[task_id]["message"] = f"正在分析文件 ({i+1}/{total_files}): {transcription.filename}"
                
                # 分析单个文件
                analysis = ai_analyzer.analyze_content(transcription)
                analysis_results.append(analysis)
            
            processing_results[task_id]["analysis_results"] = analysis_results
        
        # 完成
        processing_results[task_id]["status"] = "completed"
        processing_results[task_id]["message"] = "处理完成"
        processing_results[task_id]["progress"]["percentage"] = 100
        processing_results[task_id]["progress"]["current_step"] = "完成"
        
    except Exception as e:
        import traceback
        error_msg = f"处理失败: {str(e)}"
        print(f"处理任务 {task_id} 失败:")
        print(traceback.format_exc())
        processing_results[task_id]["status"] = "failed"
        processing_results[task_id]["message"] = error_msg
        processing_results[task_id]["progress"]["percentage"] = 0


@app.get("/api/status/{task_id}")
async def get_processing_status(task_id: str):
    """获取处理状态"""
    if task_id not in processing_results:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    return processing_results[task_id]


@app.get("/api/results/{task_id}")
async def get_processing_results(task_id: str):
    """获取处理结果"""
    if task_id not in processing_results:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    task_data = processing_results[task_id]
    if task_data["status"] != "completed":
        raise HTTPException(status_code=400, detail="任务尚未完成")
    
    return {
        "transcription_results": task_data["results"],
        "analysis_results": task_data["analysis_results"],
        "model_config": task_data.get("model_config", {})
    }


@app.post("/api/export")
async def export_results(request: Request):
    """导出结果"""
    try:
        data = await request.json()
        task_id = data.get("task_id")
        export_format = data.get("format", "markdown")  # 默认导出markdown
        
        if task_id not in processing_results:
            raise HTTPException(status_code=404, detail="任务不存在")
        
        task_data = processing_results[task_id]
        if task_data["status"] != "completed":
            raise HTTPException(status_code=400, detail="任务尚未完成")
        
        if export_format == "markdown":
            return await export_markdown(task_id, task_data)
        else:
            return await export_json(task_id, task_data)
        
    except HTTPException as e:
        # 透传 4xx 等业务异常，避免被误包装为 500
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")


async def export_markdown(task_id: str, task_data: dict):
    """导出Markdown格式"""
    try:
        # 构建Markdown内容
        markdown_content = []
        
        # 标题
        timestamp = datetime.now().strftime("%Y年%m月%d日 %H:%M:%S")
        markdown_content.append(f"# MP3转文字笔记")
        markdown_content.append(f"\n> 导出时间：{timestamp}")
        markdown_content.append(f"> 任务ID：{task_id}")
        markdown_content.append("\n---\n")
        
        # 处理转写结果
        transcription_results = task_data.get("results", [])
        analysis_results = task_data.get("analysis_results", [])
        
        # 按文件组织内容
        for i, result in enumerate(transcription_results):
            # 处理Pydantic模型或字典
            if hasattr(result, 'filename'):
                filename = result.filename
                text = result.text if hasattr(result, 'text') else ""
                confidence = result.confidence if hasattr(result, 'confidence') else 0
                processing_time = result.processing_time if hasattr(result, 'processing_time') else 0
                created_at = result.created_at if hasattr(result, 'created_at') else ""
            else:
                filename = result.get("filename", f"文件{i+1}")
                text = result.get("text", "")
                confidence = result.get("confidence", 0)
                processing_time = result.get("processing_time", 0)
                created_at = result.get("created_at", "")
            
            markdown_content.append(f"## 📁 {filename}")
            markdown_content.append("")
            
            # 转写文本
            if text and text.strip():
                markdown_content.append("### 📝 转写文本")
                markdown_content.append("")
                # 按段落分割，每60个字符左右换行
                lines = []
                words = text.replace('。', '。\n').replace('！', '！\n').replace('？', '？\n').split('\n')
                for line in words:
                    line = line.strip()
                    if line:
                        lines.append(line)
                
                for line in lines:
                    markdown_content.append(line)
                markdown_content.append("")
            
            # 查找对应的分析结果
            analysis = None
            for a in analysis_results:
                a_filename = a.filename if hasattr(a, 'filename') else a.get("filename", "")
                if a_filename == filename:
                    analysis = a
                    break
            
            if analysis:
                # 处理分析结果的属性
                if hasattr(analysis, 'summary'):
                    summary = analysis.summary
                    key_points = analysis.key_points if hasattr(analysis, 'key_points') else []
                    topics = analysis.topics if hasattr(analysis, 'topics') else []
                    difficulty = analysis.difficulty_level if hasattr(analysis, 'difficulty_level') else ""
                else:
                    summary = analysis.get("summary", "")
                    key_points = analysis.get("key_points", [])
                    topics = analysis.get("topics", [])
                    difficulty = analysis.get("difficulty_level", "")
                
                # 课程摘要
                if summary and summary.strip():
                    markdown_content.append("### 📋 课程摘要")
                    markdown_content.append("")
                    markdown_content.append(summary)
                    markdown_content.append("")
                
                # 核心知识点
                if key_points:
                    markdown_content.append("### 💡 核心知识点")
                    markdown_content.append("")
                    for point in key_points:
                        markdown_content.append(f"- {point}")
                    markdown_content.append("")
                
                # 主要话题
                if topics:
                    markdown_content.append("### 🏷️ 主要话题")
                    markdown_content.append("")
                    for topic in topics:
                        markdown_content.append(f"- {topic}")
                    markdown_content.append("")
                
                # 难度等级
                if difficulty:
                    markdown_content.append(f"**📊 难度等级：** {difficulty}")
                    markdown_content.append("")
            
            # 文件信息
            markdown_content.append("### ℹ️ 文件信息")
            markdown_content.append("")
            markdown_content.append(f"- **置信度：** {confidence:.1%}")
            markdown_content.append(f"- **处理时间：** {processing_time:.2f}秒")
            if created_at:
                try:
                    if isinstance(created_at, str):
                        created_time = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                    else:
                        created_time = created_at
                    markdown_content.append(f"- **处理完成时间：** {created_time.strftime('%Y-%m-%d %H:%M:%S')}")
                except:
                    markdown_content.append(f"- **处理完成时间：** {str(created_at)}")
            markdown_content.append("")
            markdown_content.append("---")
            markdown_content.append("")
        
        # 生成统计信息
        if len(transcription_results) > 1:
            markdown_content.append("## 📊 处理统计")
            markdown_content.append("")
            markdown_content.append(f"- **总文件数：** {len(transcription_results)}")
            
            # 计算平均置信度
            confidences = []
            processing_times = []
            for r in transcription_results:
                if hasattr(r, 'confidence'):
                    confidences.append(r.confidence)
                    processing_times.append(r.processing_time if hasattr(r, 'processing_time') else 0)
                else:
                    confidences.append(r.get("confidence", 0))
                    processing_times.append(r.get("processing_time", 0))
            
            if confidences:
                avg_confidence = sum(confidences) / len(confidences)
                markdown_content.append(f"- **平均置信度：** {avg_confidence:.1%}")
            
            if processing_times:
                total_time = sum(processing_times)
                markdown_content.append(f"- **总处理时间：** {total_time:.2f}秒")
            
            if analysis_results:
                markdown_content.append(f"- **AI分析文件数：** {len(analysis_results)}")
            
            markdown_content.append("")
        
        # 保存文件
        export_file = DATA_DIR / f"笔记_{task_id}.md"
        with open(export_file, "w", encoding="utf-8") as f:
            f.write("\n".join(markdown_content))
        
        return {
            "success": True,
            "message": "Markdown笔记导出成功",
            "export_file": str(export_file),
            "format": "markdown",
            "download_url": f"/api/download/{export_file.name}"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Markdown导出失败: {str(e)}")


async def export_json(task_id: str, task_data: dict):
    """导出JSON格式"""
    try:
        # 准备导出数据（将 Pydantic 模型转为字典）
        def _jsonable(obj):
            # 基础可序列化
            if obj is None:
                return None
            if isinstance(obj, (str, int, float, bool)):
                return obj
            if isinstance(obj, datetime):
                return obj.isoformat()
            if isinstance(obj, list):
                return [_jsonable(x) for x in obj]
            if isinstance(obj, dict):
                return {k: _jsonable(v) for k, v in obj.items()}
            # pydantic BaseModel
            try:
                return obj.model_dump()
            except Exception:
                pass
            # 回退到 __dict__
            try:
                return {k: _jsonable(v) for k, v in obj.__dict__.items()}
            except Exception:
                return str(obj)

        def _to_dict_list(items):
            out = []
            if not items:
                return out
            for it in items:
                out.append(_jsonable(it))
            return out

        export_data = {
            "export_time": datetime.now().isoformat(),
            "task_id": task_id,
            "model_config": task_data.get("model_config", {}),
            "transcription_results": _to_dict_list(task_data.get("results", [])),
            "analysis_results": _to_dict_list(task_data.get("analysis_results", []))
        }
        
        # 创建导出文件
        export_file = DATA_DIR / f"export_{task_id}.json"
        with open(export_file, "w", encoding="utf-8") as f:
            json.dump(export_data, f, ensure_ascii=False, indent=2)
        
        return {
            "success": True,
            "message": "JSON数据导出成功",
            "export_file": str(export_file),
            "format": "json",
            "download_url": f"/api/download/{export_file.name}"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"JSON导出失败: {str(e)}")


@app.post("/api/upload")
async def upload_file(request: Request):
    """上传单个音频文件，保存到 data/<uploads 子目录>"""
    try:
        from fastapi import UploadFile, File
        from starlette.datastructures import UploadFile as StarletteUploadFile  # type hint 宽松
    except Exception:
        pass  # 类型仅用于开发期，不影响实际执行

    try:
        # 解析 multipart/form-data
        form = await request.form()
        upload = form.get("file")
        if upload is None:
            raise HTTPException(status_code=400, detail="未收到文件")

        filename = upload.filename
        if not filename:
            raise HTTPException(status_code=400, detail="文件名无效")

        suffix = filename.split(".")[-1].lower()
        if suffix not in [ext.lower() for ext in Config.SUPPORTED_FORMATS]:
            raise HTTPException(status_code=400, detail=f"不支持的文件格式: .{suffix}")

        # 保存目录
        upload_dir = Path(Config.get_data_upload_path())
        upload_dir.mkdir(parents=True, exist_ok=True)
        save_path = upload_dir / filename

        # 将上传内容写入磁盘
        content = await upload.read()
        with open(save_path, "wb") as f:
            f.write(content)

        return {"success": True, "path": str(save_path)}
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"上传失败: {str(e)}")


@app.get("/api/download/{filename}")
async def download_file(filename: str):
    """下载导出的文件"""
    try:
        file_path = DATA_DIR / filename
        
        if not file_path.exists():
            raise HTTPException(status_code=404, detail="文件不存在")
        
        # 确定文件类型和媒体类型
        if filename.endswith('.md'):
            media_type = 'text/markdown'
        elif filename.endswith('.json'):
            media_type = 'application/json'
        else:
            media_type = 'application/octet-stream'
        
        return FileResponse(
            path=str(file_path),
            filename=filename,
            media_type=media_type
        )
        
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"下载失败: {str(e)}")


@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "config_valid": Config.validate_config(),
        "timestamp": str(Path().cwd())
    }


if __name__ == "__main__":
    # 检查配置
    if not Config.validate_config():
        print("警告: 配置验证失败，请检查 .env 文件")
        print("支持的语音模型:", [model.value for model in Config.SpeechRecognitionModel])
        print("支持的AI模型:", [model.value for model in Config.AIModel])
    
    # 启动应用
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8011,
        reload=Config.DEBUG
    )
