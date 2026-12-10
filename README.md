# 面向多端协同的现代化校园交流论坛

本项目致力于构建一套轻量、现代化的校园论坛系统，包含后端 API、Web 端与 iOS 端，支持 Docker 容器化一键启动与前后端隔离开发。

## 技术栈

- **后端服务**：Python (FastAPI) + SQLAlchemy
- **数据库**：SQLite（原型期）/ PostgreSQL 16（目标生产库）
- **Web 前端**：HTML + CSS + JS（独立目录，支持本地独立调试与容器挂载合体）
- **iOS 客户端**：Swift / Xcode（本地 `ios/` 目录独立仓库管理）
- **容器编排**：Docker Compose

## 目录结构

- `backend/`：后端成员负责，FastAPI + SQLAlchemy 工程模板
- `web/`：Web 前端成员负责，独立静态页面模板
- `ios/`：iOS 成员本地预留目录（已在 `.gitignore` 中忽略，不上传公共仓库）
- `docs/`：团队文档中心（结构说明、会议纪要、API 文档、设计文档、`logs/` 个人开发日志）
- `archive/`：历史原型与实验归档（含 `server-v2-prototype`、`server-v1`、`library-demo`、`sqlalchemy-lab`）
- `COLLABORATION.md`：团队隔离开发与协作简明指南
- `docker-compose.yml`：根目录一键联调编排文件

## 快速启动

```bash
# 在仓库根目录启动（自动组装 backend + web）
docker compose up -d --build
```

启动后访问：
- Web 首页：`http://localhost:8000`
- 后端 Swagger 接口文档：`http://localhost:8000/docs`
- 健康检查：`http://localhost:8000/api/health`
