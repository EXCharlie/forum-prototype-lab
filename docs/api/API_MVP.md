# 校园论坛 MVP 最小闭环接口规范 (V1.0)

本文档基于 `archive/server-v2-prototype/API_server_new.md` 提炼，专供 **后端 (`backend/`)、Web 前端 (`web/`)、iOS (`ios/`)** 一周内并行开发与联调对齐使用。字段命名与原型保持完全一致，私信与管理后台暂不包含。

---

## 1. 基础约定

- **Base URL**：`http://localhost:8000`
- **鉴权方式**：需要登录的接口，请求头必须携带：
  ```http
  Authorization: Bearer <access_token>
  ```
- **统一错误格式**：非 `2xx` 响应（如 `400`、`401`、`403`、`404`）统一返回：
  ```json
  {
    "detail": "具体错误提示信息"
  }
  ```

---

## 2. 用户认证

### 2.1 用户注册
- **接口**：`POST /api/register`
- **鉴权**：公开
- **请求体 (`application/json`)**：
  ```json
  {
    "username": "student01",
    "password": "password123",
    "nickname": "晨曦同学",
    "bio": "这个人很懒，什么都没写~"
  }
  ```
  - `username`：必填，至少 2 个字符，全局唯一
  - `password`：必填，至少 4 位
  - `nickname`：必填，对外展示昵称
  - `bio`：选填
- **响应 (`200 OK`)**：
  ```json
  {
    "message": "注册成功！现在可以去登录了",
    "user_id": 1
  }
  ```

### 2.2 用户登录
- **接口**：`POST /api/login`
- **鉴权**：公开
- **⚠️ 请求体 (`application/x-www-form-urlencoded` 表单格式，非 JSON)**：
  - `username`: `"student01"`
  - `password`: `"password123"`
  *(FastAPI 默认使用 `OAuth2PasswordRequestForm`，前端与 iOS 请用表单提交)*
- **响应 (`200 OK`)**：
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIs...",
    "token_type": "bearer",
    "username": "student01",
    "nickname": "晨曦同学",
    "avatar": null,
    "is_admin": false
  }
  ```

---

## 3. 帖子与点赞

### 3.1 获取帖子列表
- **接口**：`GET /api/posts`
- **鉴权**：可选（登录后可额外返回当前用户是否已点赞 `has_liked`）
- **响应 (`200 OK`)**：
  ```json
  [
    {
      "id": 1,
      "post_type": "normal",
      "title": "图书馆三楼还有空位吗？",
      "content": "准备去自习，求问插座情况。",
      "author_id": 1,
      "author_name": "晨曦同学",
      "author_avatar": null,
      "author_status": "online",
      "tags": ["学习", "图书馆"],
      "image_count": 0,
      "has_images": false,
      "has_liked": false,
      "likes_count": 3,
      "comments_count": 2,
      "created_at": "2026-12-11 14:30"
    }
  ]
  ```

### 3.2 发布新帖
- **接口**：`POST /api/posts`
- **鉴权**：**需登录**
- **请求体 (`application/json`)**：
  ```json
  {
    "post_type": "normal",
    "title": "图书馆三楼还有空位吗？",
    "content": "准备去自习，求问插座情况。",
    "tags": ["学习", "图书馆"],
    "images": []
  }
  ```
  - MVP 阶段 `post_type` 默认传 `"normal"`，`tags` 与 `images` 可传空数组 `[]`。
- **响应 (`200 OK`)**：
  ```json
  {
    "message": "发布成功",
    "post_id": 1
  }
  ```

### 3.3 帖子点赞 / 取消点赞
- **接口**：`POST /api/posts/{post_id}/like`
- **鉴权**：**需登录**
- **请求体**：无
- **响应 (`200 OK`)**：
  ```json
  {
    "liked": true,
    "likes_count": 4
  }
  ```

---

## 4. 评论与评论点赞

### 4.1 获取帖子评论列表
- **接口**：`GET /api/posts/{post_id}/comments`
- **鉴权**：可选
- **响应 (`200 OK`)**（树状结构，`replies` 为楼中楼子评论）：
  ```json
  [
    {
      "id": 10,
      "user_id": 2,
      "author_name": "路人甲",
      "author_avatar": null,
      "reply_to_name": null,
      "content_text": "东区还有几个靠窗的位置！",
      "is_deleted": false,
      "likes_count": 1,
      "has_liked": false,
      "created_at": "12-11 14:35",
      "replies": []
    }
  ]
  ```

### 4.2 发表评论 / 回复
- **接口**：`POST /api/posts/{post_id}/comments`
- **鉴权**：**需登录**
- **请求体 (`application/json`)**：
  ```json
  {
    "content_text": "东区还有几个靠窗的位置！",
    "parent_id": null,
    "reply_to_user_id": null
  }
  ```
  - 直接评论帖子：`parent_id` 和 `reply_to_user_id` 传 `null`（或不传）。
  - 楼中楼回复：`parent_id` 传一级评论 `id`，`reply_to_user_id` 传被回复用户的 `user_id`。
- **响应 (`200 OK`)**：
  ```json
  {
    "message": "评论成功",
    "comment_id": 10
  }
  ```

### 4.3 评论点赞 / 取消点赞
- **接口**：`POST /api/comments/{comment_id}/like`
- **鉴权**：**需登录**
- **请求体**：无
- **响应 (`200 OK`)**：
  ```json
  {
    "liked": true,
    "likes_count": 2
  }
  ```
