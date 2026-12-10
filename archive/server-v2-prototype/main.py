import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from database import engine, Base
from routers import users, posts, comments, messages, notifications, admin

# 1. 初始化数据库表结构
Base.metadata.create_all(bind=engine)

# 2. 创建主应用实例
app = FastAPI(
    title="Campus Forum NextGen API (Modular)",
    description="高阶模块化校园生活社区服务",
    version="2.0.0"
)

# 3. 注册各模块路由
app.include_router(users.router)
app.include_router(posts.router)
app.include_router(comments.router)
app.include_router(messages.router)
app.include_router(notifications.router)
app.include_router(admin.router)

# 4. 挂载前端静态页面
os.makedirs("static", exist_ok=True)
app.mount("/", StaticFiles(directory="static", html=True), name="static")
