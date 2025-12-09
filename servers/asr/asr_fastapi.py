from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from funasr import AutoModel
from funasr.utils.postprocess_utils import rich_transcription_postprocess
import torch
import torch_musa
import gc
import os
import tempfile
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ASR-FastAPI")

# 模型配置
MODEL_DIR = "iic/SenseVoiceSmall"  # 模型路径
DEVICE = "musa:0"  # 设备（若无摩尔线程显卡，可改为 "cpu"）

# 初始化 FastAPI 应用
app = FastAPI(
    title="FunASR API",
    description="基于FunASR的语音识别服务，用于与Asterisk集成",
    version="1.0"
)

class ASRModel:
    def __init__(self):
        self.model = None
        self.load_model()
    
    def load_model(self):
        """在服务启动时加载模型"""
        logger.info("加载模型...")
        try:
            self.model = AutoModel(
                model=MODEL_DIR,
                trust_remote_code=True,
                remote_code="./SenseVoice/model.py",
                device=DEVICE,
            )
            logger.info("模型加载成功")
        except Exception as e:
            logger.error(f"模型加载失败: {e}")
            raise

    def transcribe(self, audio_path: str) -> str:
        """执行语音识别"""
        try:
            res = self.model.generate(
                input=audio_path,
                language="auto",  # 自动检测语言
            )
            if res and len(res) > 0:
                return rich_transcription_postprocess(res[0]["text"])
            return "未检测到有效语音内容"
        except Exception as e:
            logger.error(f"推理失败: {e}")
            raise

# 实例化模型服务
asr_service = ASRModel()

@app.post("/transcribe", summary="上传音频文件并返回识别文本")
async def transcribe_audio(file: UploadFile = File(...)):
    """
    接收音频文件，返回识别后的文本
    
    示例请求（curl）：
    curl -X POST "http://localhost:8000/transcribe" -H "Content-Type: multipart/form-data" -F "file=@test.mp3"
    """
    # 检查文件类型
    if not file.content_type.startswith("audio/"):
        raise HTTPException(status_code=400, detail="仅支持音频文件")
    
    try:
        # 保存临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmpfile:
            tmpfile.write(await file.read())
            tmpfile_path = tmpfile.name
        
        # 执行识别
        result = asr_service.transcribe(tmpfile_path)
        
        print(f"Result: {result}")
        
        # 清理临时文件
        os.unlink(tmpfile_path)
        
        return JSONResponse(content={"transcription": result})
    
    except Exception as e:
        logger.error(f"处理失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health", summary="健康检查")
async def health_check():
    """返回服务状态"""
    return {"status": "healthy", "model": MODEL_DIR, "device": DEVICE}

if __name__ == '__main__':
    import uvicorn
    uvicorn.run("asr_fastapi:app", host="0.0.0.0", port=9999, reload=False)
# 也可以用命令行：uvicorn asr_fastapi:app --host 0.0.0.0 --port 9999
