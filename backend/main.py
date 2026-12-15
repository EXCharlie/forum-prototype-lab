import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
import sqlite3

#创建服务器，加入版本名和名字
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
#创建数据库
conn=sqlite3.connect("forum.db",check_same_thread=False)
cursor=conn.cursor()

#建立用户表+注册表单模型
cursor.execute("""
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    nickname TEXT NOT NULL,
    biograghy TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)
""")
conn.commit()

class UserRegister(BaseModel):
    username:str
    password:str
    nickname:str
    biograghy:str=None

@app.post("/api/register")
def register(user:UserRegister):
    if len(user.username)<2:
        return{"message":"用户名至少两个字符"}
    if len(user.password)<4:
        return{"message":"密码至少两位"}
    if not user.nickname:
        return{"message":"昵称不能为空"}
    cursor.execute("SELECT id FROM users WHERE username=?",(user.username,)) 
    if cursor.fetchone():
        return{"message":"用户名已存在"}
    cursor.execute("INSERT INTO users(username,password,nickname,biograghy) VALUES (?,?,?,?)",
                   (user.username,user.password,user.nickname,user.biograghy))
    conn.commit()
    return{"message":"注册成功","user_id":cursor.lastrowid}

#检查健康端口
@app.get("/api/health")
def health_check():
    """健康检查接口，供前端或 iOS 端验证后端连通性。"""
    return {"status": "ok", "service": "campus-forum-backend"}


# 按需挂载前端：合体运行时挂载 ../web（根路径），独立调试后端时跳过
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
