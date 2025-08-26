import os
import json
from typing import List
from fastapi import FastAPI, Request, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from pathlib import Path
from datetime import datetime
from contextlib import asynccontextmanager

from models import (
    ProcessingRequest, ProcessingResponse, ErrorResponse,
    TranscriptionResult, AnalysisResult, AudioFile, ModelConfig
)
from audio_processor import AudioProcessor
from ai_analyzer import AIAnalyzer
from config import Config

# 全局模型实例（单例模式）
_audio_processor = None
_ai_analyzer = None

def get_audio_processor(model_config: ModelConfig = None) -> AudioProcessor:
    """获取音频处理器单例"""
    global _audio_processor
    if _audio_processor is None or (model_config and model_config != _audio_processor.model_config):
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
    print("🚀 应用启动中...")
    
    # 验证配置
    if not Config.validate_config():
        print("警告: 配置验证失败，某些功能可能无法正常工作")
    
    print("✓ 应用启动完成")
    
    yield
    # 关闭时的清理
    print("应用关闭")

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

@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "config_valid": Config.validate_config(),
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/files")
async def get_audio_files():
    """获取data目录下（含子目录）的所有音频文件"""
    try:
        audio_files = []
        for format_ext in Config.SUPPORTED_FORMATS:
            for file_path in DATA_DIR.rglob(f"*.{format_ext}"):
                try:
                    audio_file = AudioFile(
                        filename=str(file_path.relative_to(DATA_DIR)),
                        file_path=str(file_path),
                        size=file_path.stat().st_size,
                        duration=None,  # 暂时跳过获取时长以避免卡住
                    )
                    audio_files.append(audio_file)
                except Exception as e:
                    print(f"处理文件 {file_path} 时出错: {e}")
        
        return {"files": audio_files}
    except Exception as e:
        print(f"获取文件列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取文件列表失败: {str(e)}")

@app.get("/api/tree")
async def get_tree():
    """返回 data 目录下的子目录与 mp3 文件树"""
    try:
        def build_node(path: Path):
            node = {
                "name": path.name,
                "path": str(path.relative_to(DATA_DIR)) if path != DATA_DIR else "",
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
        print(f"获取目录树失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取目录树失败: {str(e)}")

if __name__ == "__main__":
    print("启动测试版本...")
    uvicorn.run(
        "main_test:app",
        host="0.0.0.0",
        port=8013,
        reload=False
    )
