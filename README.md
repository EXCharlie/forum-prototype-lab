# forum-prototype-lab

论坛开发前置技术预研实验仓库，非最终成品。

本项目主要包含校园论坛系统服务端、学生成绩管理微服务及相关开发实验模块，支持 Docker 容器化一键部署与运行。

---

## 技术栈与选型

- **服务部署**：部署在 Docker 容器中，方便跨平台一键部署与团队成员之间同步进度。
- **服务器后端**：Python (FastAPI)
- **数据库**：PostgreSQL 16
- **Web 电脑端**：静态 HTML + JS + CSS（响应式轻量方案）
  - 注册与登录：采用轻量级方案，仅需输入用户名、密码与图形验证码，不考虑手机号、邮箱等真实身份验证。
- **手机端**：iOS (Xcode / Swift 原生开发)

---

## 核心模块说明

- **`server_new/`（核心主服务）**：
  - 基于 FastAPI + SQLAlchemy 构建的现代化校园论坛系统原型。
  - 支持用户认证、发帖互动、评论点赞、匿名投票、在线状态感知及管理后台。
  - 默认宿主机运行端口：`8000`（Web 界面：`http://localhost:8000`）。

- **`sever_library/`（微服务演示）**：
  - 从命令行脚本 `demo1.py` 改造而来的学生成绩与学籍管理微服务。
  - 支持多行文本批量录入学生与成绩、按学号/姓名查分、全校花名册均分汇总。
  - 默认宿主机运行端口：`8001`（Web 界面：`http://localhost:8001`）。

- **`documents/`**：系统接口文档与开发规范说明。
- **`DevelopingLog/`**：项目开发日志与工程目录架构记录。
- **`SQLAlchemyTest/` & `server/`**：早期技术预研与初代测试代码。
- **`swiftapp/`**：预留的 iOS 移动端客户端工程目录。

---

## 快速启动

各服务均支持 Docker Compose 独立运行：

```bash
# 启动校园论坛主服务 (端口 8000)
cd server_new
docker compose up -d

# 启动学生成绩管理服务 (端口 8001)
cd ../sever_library
docker compose up -d
```
