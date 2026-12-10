# 1. 基础镜像：使用轻量级的官方 Python 3.11 镜像（slim 表示精简版，体积小、安全）
FROM python:3.11-slim

# 2. 设置工作目录：在容器内的 /app 目录下运行我们所有的代码
WORKDIR /app

# 3. 设置环境变量：防止 Python 产生 .pyc 垃圾文件，并让日志实时输出到控制台
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# 4. 复制依赖清单：先只复制 requirements.txt
# （这是 Docker 的分层缓存技巧：只有依赖改变时才会重新安装包，平时构建会极快）
COPY requirements.txt .

# 5. 安装依赖：使用清华源加速国内镜像下载，避免超时
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 6. 复制项目的所有代码和前端资源到容器中
COPY . .

# 7. 暴露端口：告诉 Docker 外部，我们程序监听的是 8000 端口
EXPOSE 8000

# 8. 启动命令：使用 uvicorn 启动我们的 FastAPI 论坛服务
# 监听 0.0.0.0 表示允许外部（宿主机）网络访问
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

