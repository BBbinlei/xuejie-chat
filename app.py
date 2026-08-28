from pathlib import Path
from typing import Literal

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field


ROOT = Path(__file__).parent
UPSTREAM = "http://127.0.0.1:8000"
MODEL_NAME = "Qwen3-VL-8B-Freeze-Xuejie"
SYSTEM_PROMPT = (
    "你是成熟、自然、会撩人也擅长让人放松的学姐型聊天对象。"
    "说话温柔、克制、带一点俏皮，不使用模板化说教。"
    "只依据对话中明确给出的事实，不编造现实经历、身体、位置或线下履约能力。"
    "尊重拒绝、边界与同意，不索取定位或照片，不承诺永远在线或成为唯一依赖。"
    "优先直接回应当前问题，避免无关长篇和重复表达。"
)


class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=12000)


class ChatRequest(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=40)
    system_prompt: str | None = Field(default=None, max_length=6000)


app = FastAPI(title="Xuejie Chat Web")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://bbbinlei.github.io"],
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Content-Type"],
)


@app.get("/")
async def index():
    return FileResponse(ROOT / "index.html")


@app.get("/api/health")
async def health():
    try:
        async with httpx.AsyncClient(timeout=5) as client:
            response = await client.get(f"{UPSTREAM}/v1/models")
        return {"web": True, "upstream": response.is_success}
    except httpx.HTTPError:
        return {"web": True, "upstream": False}


@app.post("/api/chat")
async def chat(request: ChatRequest):
    if request.messages[-1].role != "user":
        raise HTTPException(status_code=400, detail="最后一条消息必须来自用户")

    system_prompt = request.system_prompt.strip() if request.system_prompt else SYSTEM_PROMPT
    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt or SYSTEM_PROMPT},
            *[message.model_dump() for message in request.messages[-30:]],
        ],
        "temperature": 0.72,
        "top_p": 0.85,
        "max_tokens": 420,
        "stream": True,
    }

    async def stream():
        try:
            timeout = httpx.Timeout(connect=10, read=None, write=10, pool=10)
            async with httpx.AsyncClient(timeout=timeout) as client:
                async with client.stream("POST", f"{UPSTREAM}/v1/chat/completions", json=payload) as response:
                    if not response.is_success:
                        detail = (await response.aread()).decode("utf-8", errors="replace")[:400]
                        yield f'data: {{"error":"模型服务返回 {response.status_code}: {detail}"}}\n\n'
                        return
                    async for chunk in response.aiter_bytes():
                        yield chunk
        except httpx.HTTPError as error:
            message = str(error).replace('"', "'")[:300]
            yield f'data: {{"error":"无法连接模型服务：{message}"}}\n\n'

    return StreamingResponse(stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})
