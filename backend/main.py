import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

app = FastAPI(
    title="Campus Forum API",
    version="0.1.0",
)

# 允许前端在独立端口或局域网调试时跨域访问
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check():
    """健康检查接口，供前端或 iOS 端验证后端连通性。"""
    return {"status": "ok", "service": "campus-forum-backend"}


# 按需挂载前端：合体运行时挂载 ../web，独立调试后端时跳过
if os.path.isfile("static/index.html"):
    app.mount("/", StaticFiles(directory="static", html=True), name="static")
else:
    @app.get("/")
    def root():
        return {
            "status": "ok",
            "message": "Backend running without web UI",
            "docs": "/docs",
        }
