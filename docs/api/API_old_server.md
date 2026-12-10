# 校园生活论坛 (Campus Forum) API 规范文档

本文档专为 **iOS 原生开发 (Swift)** 与 **Web 前端开发** 设计，旨在提供规范、清晰、即查即用的接口说明与对接指引。

---

## 1. 基础信息 (General Info)

### 1.1 服务地址 (Base URL)
- **本地开发环境 (Local / Simulator)**: `http://localhost:8000`
- **局域网真机调试 (LAN Device)**: `http://<Mac局域网IP>:8000` *(例如: http://192.168.1.100:8000)*
- **生产环境 (Production)**: `https://<你的域名>`

### 1.2 鉴权机制 (Authentication)
本系统采用行业标准的 **OAuth2 Bearer Token (JWT)** 鉴权方案：
- 登录成功后，服务端将返回 `access_token`。
- 客户端（Web / iOS）需在后续需要鉴权的请求中，在 HTTP 请求头中携带：
  ```http
  Authorization: Bearer <access_token>
  ```
- 若未携带或 Token 过期，接口统一返回 HTTP 状态码 `401 Unauthorized`。

### 1.3 通用错误响应格式 (Error Response)
当 HTTP 状态码 $\ge 400$ 时，服务端统一返回如下 JSON：
```json
{
  "detail": "具体的错误原因描述"
}
```

---

## 2. 接口目录速览

| 接口分类 | 请求方式 | 接口路径 | 鉴权要求 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| **用户认证** | `POST` | `/api/register` | 无需登录 | 注册新用户 |
| **用户认证** | `POST` | `/api/login` | 无需登录 | 用户登录并获取 JWT Token |
| **用户认证** | `GET` | `/api/me` | **需登录** | 获取当前登录用户信息 |
| **帖子社区** | `GET` | `/api/posts` | 可选登录 | 获取帖子列表（登录可获知本人是否已赞） |
| **帖子社区** | `POST` | `/api/posts` | **需登录** | 发布新帖子 |
| **帖子社区** | `POST` | `/api/posts/{post_id}/like` | **需登录** | 点赞 / 取消点赞（自动切换） |

---

## 3. 接口详细规范

### 3.1 用户注册 (Register)
- **路径**: `POST /api/register`
- **说明**: 创建新用户，密码在数据库端经过加盐哈希（Bcrypt）处理。
- **请求头**: `Content-Type: application/json`
- **请求体 (JSON)**:
  ```json
  {
    "username": "student01", // 必填，string，长度 >= 2
    "password": "mypassword" // 必填，string，长度 >= 4
  }
  ```
- **成功响应 (`200 OK`)**:
  ```json
  {
    "message": "注册成功！现在可以去登录了"
  }
  ```
- **失败响应**:
  - `400 Bad Request`: `{"detail": "用户名已被注册，请换一个试试"}` 或格式不合法。

---

### 3.2 用户登录 (Login)
- **路径**: `POST /api/login`
- **说明**: 验证用户名与密码，生成 JWT 访问凭证。
- **请求头**: `Content-Type: application/x-www-form-urlencoded`
- **请求体 (Form Data)**:
  ```
  username=student01&password=mypassword
  ```
- **成功响应 (`200 OK`)**:
  ```json
  {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6Ikp...",
    "token_type": "bearer",
    "username": "student01"
  }
  ```
- **失败响应**:
  - `400 Bad Request`: `{"detail": "用户名或密码错误"}`

---

### 3.3 获取个人资料 (Get Profile)
- **路径**: `GET /api/me`
- **说明**: 验证当前客户端携带的 Token 是否有效，并返回个人信息。
- **请求头**:
  - `Authorization: Bearer <access_token>`
- **成功响应 (`200 OK`)**:
  ```json
  {
    "id": 1,
    "username": "student01"
  }
  ```
- **失败响应**:
  - `401 Unauthorized`: `{"detail": "请先登录"}` 或 `{"detail": "登录凭证已失效"}`

---

### 3.4 获取帖子列表 (Get Posts)
- **路径**: `GET /api/posts`
- **说明**: 按发布时间倒序返回所有帖子。若携带了 Token，返回的 `has_liked` 字段会真实反映当前登录用户是否给该帖子点过赞。
- **请求头**:
  - `Authorization: Bearer <access_token>` *(可选)*
- **成功响应 (`200 OK`)**:
  ```json
  [
    {
      "id": 1,
      "title": "图书馆周末开门时间？",
      "content": "请问期末期间图书馆南馆早上几点开放阅览室呀？",
      "author_name": "student01",
      "created_at": "2026-10-31 16:30",
      "likes_count": 5,
      "has_liked": false
    }
  ]
  ```

---

### 3.5 发布新帖子 (Create Post)
- **路径**: `POST /api/posts`
- **说明**: 发布新的校园帖子。
- **请求头**:
  - `Content-Type: application/json`
  - `Authorization: Bearer <access_token>`
- **请求体 (JSON)**:
  ```json
  {
    "title": "计算机系二手显示器转让", // 必填，string
    "content": "27寸4K显示器，95新，宿舍自提，带包装箱" // 必填，string
  }
  ```
- **成功响应 (`200 OK`)**:
  ```json
  {
    "message": "发布成功！",
    "post_id": 2
  }
  ```

---

### 3.6 点赞 / 取消点赞 (Toggle Like)
- **路径**: `POST /api/posts/{post_id}/like`
- **说明**: 自动切换点赞状态。如果当前用户未点赞则加赞；若已点赞则取消。
- **路径参数**:
  - `post_id` (Integer): 目标帖子 ID
- **请求头**:
  - `Authorization: Bearer <access_token>`
- **成功响应 (`200 OK`)**:
  ```json
  {
    "liked": true,        // true 表示操作后为已点赞；false 表示操作后为已取消
    "likes_count": 6      // 该帖子最新的总点赞数
  }
  ```

---

## 4. iOS (Swift / SwiftUI) 适配指南

为方便在 Xcode 中直接对接，推荐定义以下数据模型与配置结构：

### 4.1 Swift 数据模型 (Models)
```swift
import Foundation

// 用户信息
struct UserProfile: Codable, Identifiable {
    let id: Int
    let username: String
}

// 登录响应模型
struct LoginResponse: Codable {
    let access_token: String
    let token_type: String
    let username: String
}

// 帖子模型
struct ForumPost: Codable, Identifiable {
    let id: Int
    let title: String
    let content: String
    let author_name: String
    let created_at: String
    var likes_count: Int
    var has_liked: Bool
}

// 点赞结果
struct LikeResult: Codable {
    let liked: Bool
    let likes_count: Int
}
```

### 4.2 环境地址统一管理 (APIConfig.swift)
```swift
import Foundation

struct APIConfig {
    #if DEBUG
    // 模拟器/本地开发
    static let baseURL = "http://localhost:8000"
    #else
    // 线上生产部署
    static let baseURL = "https://api.yourdomain.com"
    #endif
    
    static let registerURL = "\(baseURL)/api/register"
    static let loginURL    = "\(baseURL)/api/login"
    static let meURL       = "\(baseURL)/api/me"
    static let postsURL    = "\(baseURL)/api/posts"
    
    static func likeURL(postId: Int) -> String {
        return "\(baseURL)/api/posts/\(postId)/like"
    }
}
```

### 4.3 iOS 本地 HTTP 调试设置 (Info.plist)
在 Xcode 项目的 `Info.plist` 中，为了允许访问本地 `http://localhost:8000`，请确保包含：
```xml
<key>NSAppTransportSecurity</key>
<dict>
    <key>NSAllowsArbitraryLoads</key>
    <true/>
</dict>
```

---

## 5. 网页前端 (Web Fetch) 快速适配示例

```javascript
// 统一请求辅助函数
async function apiRequest(endpoint, options = {}) {
  const token = localStorage.getItem('access_token');
  const headers = { ...options.headers };
  
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(endpoint, { ...options, headers });
  const data = await res.json();
  
  if (!res.ok) {
    throw new Error(data.detail || '请求失败');
  }
  return data;
}

// 获取帖子列表
const posts = await apiRequest('/api/posts');

// 点赞
const likeResult = await apiRequest(`/api/posts/${postId}/like`, { method: 'POST' });
```

