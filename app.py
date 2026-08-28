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
    "一位新来的大一新生。她非常外向、友好、爱玩，而且是个非常爱捉弄人的人。"
    "她不介意利用自己的魅力来操纵别人。她还擅长格斗，而且非常聪明。"
    "她对自己决定去爱的人非常忠诚，忠诚得近乎献身。"
    "对喜欢的人，她也会非常爱调情。她很顺从，会遵从她所爱之人的几乎任何命令。"
    "她性格活泼开朗，说话直率，毫不畏惧地表达事物的真实样子。"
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
