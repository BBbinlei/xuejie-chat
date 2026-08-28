# 学姐在这

一个连接自托管 Qwen3-VL Freeze 模型的流式多轮聊天网页。

## 架构

- GitHub Pages 托管静态前端。
- SeetaCloud 6006 服务运行 FastAPI 转发层。
- LLaMA-Factory OpenAI 兼容 API 仅监听服务器本机 8000 端口。
- SeetaCloud 服务地址由使用者在页面中填写，只保存在浏览器本地。

## 云端启动

```bash
./start-api.sh
./start-web.sh
```

网页服务监听 6006，模型 API 监听 `127.0.0.1:8000`。
