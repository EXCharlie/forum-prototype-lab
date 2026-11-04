# 校园生活论坛 NextGen (V2.0) API 官方对接规范手册

本文档专为 **iOS 原生开发 (Swift / SwiftUI)** 与 **Web 前端工程** 设计，提供结构清晰、无歧义的接口与数据模型规范。

---

## 1. 核心架构与业务规则速览

### 1.1 服务地址 (Base URL)
- **本地开发 (Mac / iOS 模拟器)**: `http://localhost:8000`
- **真机调试 (iPhone 局域网)**: `http://<Mac内网IP>:8000`
- **线上生产环境**: `https://api.yourcampusdomain.com`

### 1.2 鉴权机制 (Bearer Token)
- 登录成功返回 `access_token`，存入客户端 Keychain / UserDefaults / localStorage。
- 鉴权请求头标准：
  ```http
  Authorization: Bearer <access_token>
  ```
- Token 缺失或失效返回 `401 Unauthorized`。

### 1.3 用户资料与注册字段规范
- **账号标识**：每个用户拥有全局唯一登录名 `username` 和对外展示名 `nickname`（已移除旧版的“帖子专用昵称”，架构更纯粹）。
- **极简注册**：注册时仅需提交 `username`, `password`, `nickname`，无需在注册阶段填写复杂的扩展资料。
- **弹性资料扩展 (JSON)**：星座、爱好、MBTI 等在个人资料修改接口中通过 `extra_profile` 字段自由增减，数据库零成本扩展。

### 1.4 在线状态与隐私互惠机制规范 (Online Status & Privacy Reciprocity)
- **状态定义与持久登录原则**：
  1. **登录即在线**：只要用户登录了账号，无论网页挂在后台、前台还是切换到其他网页，**绝不自动登出**，且均持续显示为 **在线 (`online`)**；
  2. **离线判定**：仅当用户**未登录**，或**主动点击退出登录** (`POST /api/logout`) 时，才显示为 **离线 (`offline`)**；
  3. **隐身对外伪装为离线**：开启隐身模式 (`hidden`) 的用户，服务端对外部所有用户**一律返回 `offline` (离线)**，对外完全保密其隐身事实；
  4. **隐身与未登录不展示他人状态**：若当前观察者自身处于隐身模式或未登录，服务端**一律不返回其他任何人的状态** (返回 `null`，前端完全不显示圆点)；
- **状态可见性矩阵一览**：
  | 观察者（请求方） | 被观察用户真实状态 | 接口返回字段 (`author_status`) | 前端 UI 表现 |
  | :--- | :--- | :--- | :--- |
  | **正常已登录用户** | `online` (在线) | `"online"` | 🟢 显示绿色在线圆点 |
  | **正常已登录用户** | `offline` (已退出) | `"offline"` | ⚪ 显示灰色离线圆点 |
  | **正常已登录用户** | `hidden` (开启隐身) | **`"offline"`** | ⚪ 伪装为灰色离线圆点 (不暴露隐身) |
  | **开启隐身用户** | 任何用户 | **`null`** | 🔕 不返回、不显示任何圆点 |
  | **未登录游客** | 任何用户 | **`null`** | 🔕 不返回、不显示任何圆点 |

### 1.5 帖子状态与“违规被删”处理流 (Banned Post Lifecycle)
- 帖子状态定义：
  - `public`: 正常公开，在首页流与搜索中展示。
  - `banned_deleted`: 因违规被管理员删除。**首页和搜索中均不再展示**；**仅作者自己在个人中心 (`/api/posts/me/my-posts`) 可以看到**，并标明“已违规下架”。
  - **用户选择权**：作者可以在个人中心对该帖执行彻底删除（Hard Delete）。

### 1.6 系统与互动通知机制 (Notifications)
用户将在以下场景接收到通知（客户端可轮询未读数，收到时在右上角弹出提醒）：
1. **点赞通知 (`like`)**：有人给我的帖子点赞。
2. **评论通知 (`comment`)**：有人评论了我的帖子，或在楼中楼回复了我。
3. **帖子违规删除通知 (`admin_post_deleted`)**：帖子被管理员下架时触发给作者。
4. **举报处理反馈通知 (`report_feedback`)**：管理员审核处理了用户的举报时触发。

### 1.7 黑名单全链路阻断机制 (Blacklist Rules)
若双方存在拉黑关系（无论是 A 拉黑了 B，还是 B 拉黑了 A）：
- **私信阻断**：发送私信返回 `403`。
- **评论阻断**：禁止在对方帖子下评论，禁止在楼中楼回复对方（返回 `403`）。
- **点赞/投票阻断**：禁止点赞对方帖子或评论，禁止参与对方投票（返回 `403`）。
- **首页屏蔽**：被当前用户拉黑的人发布的动态自动在首页列表中过滤。

---

## 2. 接口清单总览

| 模块 | 请求方式 | 接口路径 | 鉴权要求 | 说明 |
| :--- | :--- | :--- | :--- | :--- |
| **用户认证** | `POST` | `/api/register` | 公开 | 注册（仅需 username, password, nickname） |
| **用户认证** | `POST` | `/api/login` | 公开 | 用户名密码登录获取 Token |
| **用户中心** | `GET` | `/api/me` | **需登录** | 获取个人资料（含关注/粉丝数） |
| **用户中心** | `PUT` | `/api/me` | **需登录** | 修改资料（支持弹性资料扩展） |
| **用户中心** | `POST` | `/api/me/status` | **需登录** | 切换在线状态 (`online` / `hidden`) |
| **关注管理** | `POST` | `/api/users/{id}/follow` | **需登录** | 关注 / 取消关注 |
| **关注管理** | `GET` | `/api/users/{id}/following` | 可选 | 获取关注列表（受互惠规则约束） |
| **关注管理** | `GET` | `/api/users/{id}/followers` | 可选 | 获取粉丝列表（受互惠规则约束） |
| **黑名单** | `POST` | `/api/users/{id}/block` | **需登录** | 拉黑 / 解除拉黑 |
| **黑名单** | `GET` | `/api/me/blacklist` | **需登录** | 获取我的黑名单列表 |
| **私信聊天** | `GET` | `/api/messages/conversations` | **需登录** | 获取私信会话列表 |
| **私信聊天** | `GET` | `/api/messages/{id}` | **需登录** | 与某人的私信聊天记录 |
| **私信聊天** | `POST` | `/api/messages/{id}` | **需登录** | 发送私信（黑名单拦截校验） |
| **通知系统** | `GET` | `/api/notifications` | **需登录** | 获取系统与互动通知列表 |
| **通知系统** | `GET` | `/api/notifications/unread-count`| **需登录** | 获取未读消息数（用于右上角弹窗红点） |
| **通知系统** | `POST` | `/api/notifications/read-all` | **需登录** | 一键标记全部已读 |
| **帖子社区** | `GET` | `/api/posts` | 可选 | 公开动态流（过滤违规与拉黑，图片懒加载） |
| **帖子社区** | `GET` | `/api/posts/me/my-posts` | **需登录** | 个人中心：我的全部帖子（含下架帖） |
| **帖子社区** | `GET` | `/api/posts/{id}` | 可选 | 帖子详情（按需获取完整图片 Base64） |
| **帖子社区** | `POST` | `/api/posts` | **需登录** | 发布新帖子（常规帖/多图/投票/分享帖） |
| **帖子社区** | `PUT` | `/api/posts/{id}` | **需登录** | 编辑帖子（自动记录版本历史快照） |
| **帖子社区** | `DELETE`| `/api/posts/{id}` | **需登录** | 彻底删除帖子（作者本人操作） |
| **帖子交互** | `POST` | `/api/posts/{id}/vote` | **需登录** | 参与投票（黑名单拦截） |
| **帖子交互** | `POST` | `/api/posts/{id}/like` | **需登录** | 帖子点赞 / 取消（黑名单拦截 & 触发通知）|
| **帖子交互** | `POST` | `/api/posts/{id}/bookmark` | **需登录** | 帖子收藏 / 取消收藏 |
| **帖子交互** | `POST` | `/api/posts/{id}/report` | **需登录** | 举报违规帖子 |
| **多级评论** | `GET` | `/api/posts/{id}/comments` | 可选 | 获取树状评论列表 |
| **多级评论** | `POST` | `/api/posts/{id}/comments` | **需登录** | 发表评论/回复（大小校验/黑名单/通知） |
| **多级评论** | `POST` | `/api/comments/{id}/like` | **需登录** | 评论点赞（黑名单拦截） |
| **管理后台** | `POST` | `/api/admin/posts/{id}/ban` | **管理员** | 违规下架帖子并向作者下发系统通知 |
| **管理后台** | `POST` | `/api/admin/reports/{id}/process`| **管理员** | 处理举报并向举报人反馈系统通知 |

---

## 3. 核心接口详细格式规范

### 3.1 极简用户注册
- **请求**: `POST /api/register`
- **请求体 (JSON)**:
  ```json
  {
    "username": "student01", // 必填，至少2位
    "password": "password123", // 必填，至少4位
    "nickname": "晨曦同学", // 必填，昵称
    "bio": "热爱开源的计算机系学生" // 选填
  }
  ```
- **响应 (`200 OK`)**:
  ```json
  {
    "message": "注册成功！现在可以去登录了",
    "user_id": 1
  }
  ```

---

### 3.2 个人中心：我的全部帖子 (含违规下架状态与彻底删除)
- **请求**: `GET /api/posts/me/my-posts`
- **响应 (`200 OK`)**:
  ```json
  [
    {
      "id": 1,
      "title": "测试违规内容",
      "content": "这是一条被下架的内容...",
      "status": "banned_deleted",      // 核心标记：已被违规下架
      "is_banned": true,
      "created_at": "2026-11-03 20:30",
      "likes_count": 0,
      "comments_count": 0
    }
  ]
  ```
- **彻底删除请求**: `DELETE /api/posts/{id}`
  - 作者在此处点击删除，帖子将被彻底从数据库中抹除。

---

### 3.3 通知未读数与最新消息轮询 (用于右上角弹窗)
- **请求**: `GET /api/notifications/unread-count`
- **响应 (`200 OK`)**:
  ```json
  {
    "unread_notifications": 2,
    "unread_messages": 1,
    "total_unread": 3,
    "latest_notification": {
      "id": 10,
      "title": "收到新点赞",
      "content": "爱丽丝 赞了你的帖子《校园秋景》"
    }
  }
  ```
- **客户端行为**：客户端每隔 4~5 秒请求一次，如果 `total_unread` 增加，立即在屏幕右上角弹出 Toast 提醒！

---

### 3.4 管理员违规下架与举报反馈通知接口
- **管理员下架帖子**: `POST /api/admin/posts/{post_id}/ban`
  - **请求体 (JSON)**: `{"reason": "包含虚假广告或不当言论"}`
  - **后端动作**：将帖子状态变为 `banned_deleted`，自动向作者创建一条 `admin_post_deleted` 类型的系统通知。
- **管理员处理举报**: `POST /api/admin/reports/{report_id}/process`
  - **请求体 (JSON)**:
    ```json
    {
      "action": "ban_post", // 或 "ignore"
      "feedback": "核实属实，已将该违规帖子下架并警告发布者！"
    }
    ```
  - **后端动作**：将举报标记为已处理，自动向举报人发送一条 `report_feedback` 类型的反馈通知。

---

### 3.5 用户心跳保活与状态自动流转 (Heartbeat)
- **接口路径**: `POST /api/heartbeat`
- **鉴权要求**: `Bearer Token` 必填
- **功能描述**: 
  - 客户端定时上报（推荐每 25 秒），用于维持最后活跃时间 `last_active_at`；
  - 若用户先前因超过 60 秒无心跳被判定为 `offline`，心跳到达后自动将状态激活为 `online`；
  - 若用户处于 `hidden` 隐身模式，心跳维持活跃时间但不向外界暴露在线状态；
  - 服务端具备 15 秒写入防抖（Throttling），无需担心高并发请求冲垮数据库。
- **返回示例**:
  ```json
  {
    "status": "ok",
    "updated": true,
    "effective_online_status": "online"
  }
  ```

---

### 3.6 用户主动安全登出 (Logout)
- **接口路径**: `POST /api/logout`
- **鉴权要求**: `Bearer Token` 必填
- **功能描述**: 
  - 用户点击登出按钮时调用，后端立即将 `online_status` 设为 `offline`，同时将活跃时间衰减，实现毫秒级状态同步变灰；
- **返回示例**:
  ```json
  {
    "message": "已安全退出，状态已更新为离线"
  }
  ```

---

### 3.7 投票插件发布与权限安全规则 (Poll & Voting System)
- **支持选项数**：`2 ~ 6 个选项`（选项数小于 2 或大于 6 会被后端严格拦截返回 `400`）。
- **发布含投票的帖子**: `POST /api/posts`
  - 在 `extra_data` 中携带 `poll` 对象：
  ```json
  {
    "post_type": "normal",
    "title": "【周末出游】大家周末想去哪里？",
    "content": "投个票决定周末去向吧！",
    "extra_data": {
      "poll": {
        "question": "大家周末想去哪里？",
        "options": ["图书馆闭关", "西区草坪野餐", "校外看电影"]
      }
    }
  }
  ```
- **核心权限与防刷/防跟风规则**：
  1. **未投票用户与游客**：接口脱敏返回 `can_view_results: false`，`votes: null`，`total_votes: null`，客户端只展示可点击的选项列表，不暴露各选项票数和百分比；
  2. **发布者（帖主）或已投票用户**：接口返回 `can_view_results: true`，`votes: [2, 5, 1]`，`total_votes: 8`，`my_vote: 1`，客户端解锁展示票数条与百分比；
  3. **单人单票限制**：一人限投一票，重复投票返回 `400 (您已经投过票了)`；
  4. **黑名单阻断**：与帖主存在拉黑关系的用户禁止参与投票（返回 `403`）。
- **参与投票接口**: `POST /api/posts/{post_id}/vote`
  - **请求体 (JSON)**: `{"option_index": 1}`
  - **返回示例 (立即解锁当前最新票数)**:
    ```json
    {
      "message": "投票成功！",
      "poll": {
        "question": "大家周末想去哪里？",
        "options": ["图书馆闭关", "西区草坪野餐", "校外看电影"],
        "has_voted": true,
        "my_vote": 1,
        "can_view_results": true,
        "votes": [0, 1, 0],
        "total_votes": 1
      }
    }
    ```

---

## 4. iOS (Swift / SwiftUI) 适配模型代码

将以下模型保存至 Xcode 项目的 `APIModels.swift` 中：

```swift
import Foundation

// MARK: - 用户个人资料
struct UserMeProfile: Codable, Identifiable {
    let id: Int
    let username: String
    let nickname: String
    let bio: String
    let avatar_base64: String?
    let is_admin: Bool
    let extra_profile: [String: AnyCodable]
    let online_status: String
    let following_count: Int
    let followers_count: Int
    let created_at: String
}

// MARK: - 帖子流条目
struct ForumPostItem: Codable, Identifiable {
    let id: Int
    let post_type: String
    let title: String?
    let content: String?
    let author_id: Int
    let author_name: String
    let author_avatar: String?
    let author_status: String // online 或 hidden (受互惠规则自动过滤)
    let is_following_author: Bool
    let tags: [String]
    let extra_data: [String: AnyCodable]
    let image_count: Int
    let has_images: Bool
    var has_liked: Bool
    var has_bookmarked: Bool
    var likes_count: Int
    var comments_count: Int
    let has_edits: Bool
    let created_at: String
    let target_post_info: SharedPostRef?
}

struct SharedPostRef: Codable {
    let id: Int
    let title: String?
    let author: String
    let content_preview: String
}

// MARK: - 投票插件模型 (权限脱敏：仅发布者或已投票用户可解析 votes)
struct PollData: Codable {
    let question: String
    let options: [String]
    let has_voted: Bool
    let my_vote: Int?
    let can_view_results: Bool
    let votes: [Int]?          // 未投票且非帖主时为 nil (隐藏票数)
    let total_votes: Int?     // 未投票且非帖主时为 nil
}

// MARK: - 我的帖子 (含被删除状态)
struct MyPostItem: Codable, Identifiable {
    let id: Int
    let title: String?
    let content: String?
    let status: String       // "public" 或 "banned_deleted"
    let is_banned: Bool      // true 则显示违规被下架警告标签
    let created_at: String
    let likes_count: Int
    let comments_count: Int
}

// MARK: - 系统与互动通知
struct NotificationItem: Codable, Identifiable {
    let id: Int
    let type: String         // "like", "comment", "admin_post_deleted", "report_feedback"
    let title: String
    let content: String
    let post_id: Int?
    let comment_id: Int?
    let sender_name: String
    let sender_avatar: String?
    var is_read: Bool
    let created_at: String
}

// MARK: - 未读统计响应
struct UnreadCountResponse: Codable {
    let unread_notifications: Int
    let unread_messages: Int
    let total_unread: Int
    let latest_notification: LatestNotifSnippet?
}

struct LatestNotifSnippet: Codable {
    let id: Int
    let title: String
    let content: String
}

// MARK: - 心跳上报响应
struct HeartbeatResponse: Codable {
    let status: String
    let updated: Bool
    let effective_online_status: String
}

// MARK: - iOS 最佳心跳与前后台协同代码规范
/*
 @main
 struct CampusApp: App {
     @Environment(\.scenePhase) var scenePhase
     var timer = Timer.publish(every: 25, on: .main, in: .common).autoconnect()

     var body: some Scene {
         WindowGroup {
             ContentView()
                 .onReceive(timer) { _ in
                     // 仅在前台活跃时发送心跳，后台自动挂起
                     if scenePhase == .active && AuthService.shared.isLoggedIn {
                         AuthService.shared.sendHeartbeat()
                     }
                 }
                 .onChange(of: scenePhase) { newPhase in
                     if newPhase == .active && AuthService.shared.isLoggedIn {
                         // 切回前台立即补发心跳并拉取未读数
                         AuthService.shared.sendHeartbeat()
                         NotificationService.shared.checkUnreadCount()
                     }
                 }
         }
     }
 }
*/
```
