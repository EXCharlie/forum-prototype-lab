FROM python:3.11-slim

# 设置工作目录
WORKDIR /app

# 设置环境变量，避免 python 产生 .pyc 且输出实时无缓冲
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 安装依赖
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple

# 创建数据存储目录
RUN mkdir -p /app/data

# 拷贝应用代码
COPY . /app

# 暴露端口
EXPOSE 8000

# 启动服务
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

