# AuraBlue · 智识流光
## 校园生活论坛 NextGen (V2.0) 全平台统一 UI/UX 设计语言规范

> **荣誉设计目标**：Red Dot Award: Design Concept / Brands & Communication Design  
> **核心主题基色**：`#003399` (Ultramarine Deep / 智识靛蓝)  
> **设计介质**：Apple Native Liquid Glass（流光液态玻璃）与 Web Glassmorphism 2.0 双相统一  
> **设计版本**：v2.0-Production  
> **对应接口规约**：[API_server_new.md](file:///Users/charlie/Desktop/HongYan Project/Test1/documents/API_server_new.md)

---

## 1. 设计宣言与哲学 (Design Manifesto)

传统校园社区常陷入“单调的白底列表”或“廉价的色块堆砌”。**AuraBlue** 旨在重新定义新一代年轻学者的数字化栖息地：

> **“以光为信，以液为态，以深蓝为智识之海。”**  
> *Content as Light, Container as Glass, Intelligence as Ocean.*

界面的每一个元素不再是扁平死板的盒子，而是沉浸在深海蓝色冷光之中的**光学液态玻璃介质（Liquid Glass）**。通过物理折射率、流体黏滞性阻尼与边缘光栅高光，信息在空间中产生分明的悬浮景深。在保持极高阅读信噪比的同时，让每一次轻点都拥有水滴触碰冰晶般的优雅与通透。

```
          ┌─────────────────────────────────────────────────────────┐
          │                   Layer 3: Active Droplet               │  <- 交互触点 (点赞水滴/发帖胶囊)
          │             (Specular Highlight / High Blur)            │
          ├─────────────────────────────────────────────────────────┤
          │                   Layer 2: Floating Glass               │  <- 导航层 (NavigationBar / TabBar / Modal)
          │             (Dynamic Refraction / 40pt Blur)            │
          ├─────────────────────────────────────────────────────────┤
          │                   Layer 1: Ambient Glass                │  <- 内容层 (Post Cards / Feed Streams)
          │             (Subtle Caustics / 24pt Blur / 1px Rim)     │
          ├─────────────────────────────────────────────────────────┤
          │                   Layer 0: Deep Oceanic Void            │  <- 基底层 (#003399 弥散渐变 / 空间声场)
          └─────────────────────────────────────────────────────────┘
```

---

## 2. 视觉光谱与材质系统 (Optical & Material Specifications)

### 2.1 色彩光谱系统 (The Spectrum)

本系统以学术与理性并存的深海靛蓝 `#003399` 为原点，向外推衍出一套具备自发光特性的液态光谱：

| 色彩名称 | 十六进制 / RGBA | 光学职能 | 界面映射 |
| :--- | :--- | :--- | :--- |
| **Abyssal Blue** (主色) | `#003399` | 智识基石、深海光晕核心 | 品牌主视觉、核心操作强调、深层渐变锚点 |
| **Electric Cerulean** (高光) | `#0066FF` | 次级辉光、激发态反馈 | 悬浮高亮、进度光流、激活态按钮 |
| **Specular Cyan** (棱镜天青) | `#38BDF8` | 玻璃迎光面边缘高光 | 1px 倒角切边、水滴微光轮廓、选中指示光标 |
| **Deep Oceanic Void** (暗场底色)| `#020B1E` | 无垠视界、沉浸黑夜 | Dark 模式全景背板、深色卡片衬底 |
| **Pure Frosted White** (明场纯白)| `#FFFFFF` | 漫反射、纯粹明亮 | Light 模式基底、卡片高对比文字 |
| **Bioluminescent Green** (在线绿)| `#10B981` | 生物发光荧光绿 | 真实在线状态呼吸圆点（带微米级外发光） |
| **Frosted Slate** (离线灰) | `#94A3B8` | 磨砂消光灰 | 离线伪装、非激活图标、次要辅助元信息 |
| **Neon Crimson** (警示红) | `#F43F5E` | 裂纹警示红 | 违规下架标识、拉黑阻断盾、危险操作 |

---

### 2.2 四级液态玻璃堆叠规范 (Liquid Glass Architecture)

针对 iOS 与 Web 前端，建立完全对称的材质参数：

#### [iOS] Apple Native Liquid Glass (SwiftUI / UIKit)
- **UltraThin Material (顶层浮动)**：
  - `.background(.ultraThinMaterial)`
  - 边缘镜面高光：`.overlay(RoundedRectangle(cornerRadius: 24).stroke(LinearGradient(colors: [Color.white.opacity(0.6), Color(#colorLiteral(red: 0, green: 0.2, blue: 0.6, alpha: 0.2)), Color.clear], startPoint: .topLeading, endPoint: .bottomTrailing), lineWidth: 1))`
  - 动态阴影：双重软阴影 `shadow(color: Color(#colorLiteral(red: 0, green: 0.1, blue: 0.3, alpha: 0.12)), radius: 20, y: 10)`
- **Caustic Light (焦散流动)**：使用 Metal Shader 在主色背景中嵌入微妙的慢速流体色散效果。

#### [Web] Glassmorphism 2.0 (Tailwind & Modern CSS)
- **CSS 材质标准模型**：
  ```css
  .liquid-card {
    background: rgba(255, 255, 255, 0.72);
    backdrop-filter: blur(28px) saturate(180%);
    -webkit-backdrop-filter: blur(28px) saturate(180%);
    border: 1px solid rgba(255, 255, 255, 0.5);
    border-image: linear-gradient(135deg, rgba(255,255,255,0.7) 0%, rgba(0,51,153,0.15) 50%, rgba(255,255,255,0.05) 100%) 1;
    box-shadow: 0 16px 36px -12px rgba(0, 51, 153, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.8);
  }
  .dark .liquid-card {
    background: rgba(2, 11, 30, 0.65);
    backdrop-filter: blur(32px) saturate(200%);
    border: 1px solid rgba(255, 255, 255, 0.12);
    box-shadow: 0 20px 40px -15px rgba(0, 0, 0, 0.5), inset 0 1px 0 rgba(56, 189, 248, 0.2);
  }
  ```

---

## 3. 全量界面结构清单与设计详解 (Screen Directory)

严格对应 [API_server_new.md](file:///Users/charlie/Desktop/HongYan Project/Test1/documents/API_server_new.md) 中的所有接口，构建 8 大核心视觉界面：

```
                                 [ AuraBlue 界面拓扑全景图 ]

   ┌──────────────────┐
   │  01. 身份验证舱  │ ──────> (Login / Register / Captcha Capsule)
   └─────────┬────────┘
             │
             ▼
   ┌────────────────────────────────────────────────────────────────────────┐
   │                       全景悬浮液态导航 (Aura Bar)                     │
   ├──────────────┬──────────────┬──────────────┬───────────┬───────────────┤
   │ 02. 广场动态流│ 03. 灵感发射台│ 04. 关系拓扑 │ 05. 私信透镜│ 06. 感知通知中心│
   │   (Square)   │  (Composer)  │ (Follow/Block│  (Direct) │  (Aura Ring)  │
   └──────┬───────┴──────────────┴──────────────┴─────┬─────┴───────────────┘
          │                                           │
          ▼                                           ▼
   ┌──────────────────┐                       ┌──────────────────┐
   │ 07. 帖子详情与回响│                       │ 08. 个人圣殿与隐身│
   │ (Post & Dialogue)│                       │ (Profile Matrix) │
   └──────────────────┘                       └──────────────────┘
```

---

### Screen 01: 极光身份验证舱 (Aurora Auth Capsule)
> **支撑接口**：`POST /api/register`, `POST /api/login`, `GET /api/captcha`, `POST /api/logout`

* **视觉理念**：打破表单长页面的繁琐，将登录/注册收敛为一个极简的**“深海悬浮玻璃药丸”**。
* **界面结构**：
  - **背景**：深海蓝黑基底上有慢速漂浮的 `#003399` 液态冷光粒子（仿生物冷光）。
  - **交互舱**：高透毛玻璃舱体，顶部为双态平滑滑块（登录 / 极简注册）。
  - **图形验证码**：验证码图片被包裹在一个带折射折痕的玻璃微型晶格内，点击伴随水珠轻弹微动效（Haptic Light）刷新。
  - **轻量注册体验**：遵循 API 规范，注册界面仅保留 `username`, `password`, `nickname` 三个输入框，剔除一切冗杂问询，秒级进驻。

---

### Screen 02: 广场动态主流 (The Oceanic Feed)
> **支撑接口**：`GET /api/posts`（公开动态流、图片懒加载、拉黑/违规过滤）

* **视觉理念**：让信息在玻璃层间浮动，视觉层级由近及远。
* **界面结构**：
  - **顶栏 (Floating Aura Bar)**：极细液态玻璃条。左侧为激光刻蚀质感的校徽 Logo，右侧集成了搜索晶体与动态通知小红圈（呼吸微光）。
  - **在线状态透镜**：头像周围自带 **1.5px 呼吸发光环**（依据状态互惠矩阵，正常用户为微翠绿环，隐身与未登录则自然消退，见第 4 节）。
  - **动态帖子卡片 (Liquid Tile)**：
    - **文字型**：高对比精细排版，行距舒缓。
    - **多图型**：采用自适应圆角网格（Glass Grid），图片间距仅 4pt，第一张图片上方附有微弱的环境反光遮罩。
    - **投票卡片型**：内置液态进度条（见 Screen 07 详述）。
  - **底部悬浮交互岛 (Action Pebble)**：点赞、评论、收藏三个图标悬浮于卡片右下角的胶囊玻璃内，轻点展开点赞水纹动画。

---

### Screen 03: 帖子沉浸详情与分形回响 (Immersive Detail & Dialogue)
> **支撑接口**：`GET /api/posts/{id}`, `GET /api/posts/{id}/comments`, `POST /api/posts/{id}/comments`, `POST /api/comments/{id}/like`

* **视觉理念**：深度阅读时的“深潜模式”，背景环境光随帖子配图的色调微弱自适应变幻。
* **界面结构**：
  - **主内容区**：全尺寸通透展示，支持历史编辑快照角标（`v1.0 / 已编辑`），点击弹出毛玻璃版本对比卡片。
  - **多级树状评论系统 (Fractal Threading)**：
    - 一级评论采用轻度磨砂背板；
    - 楼中楼回复由一条 **0.75px 冰晶导光丝（Fiber-optic Line）** 引领缩进，形成严谨的分形几何美感；
    - 评论长按唤出“水滴触觉菜单”，支持快捷引用与点赞。
  - **常驻底栏 (Glass Chat Dock)**：键盘弹起时底栏向上无缝拉伸，输入框如水银汇入容器。

---

### Screen 04: 灵感发生器与动态投票舱 (Composer & Poll Engine)
> **支撑接口**：`POST /api/posts`, `PUT /api/posts/{id}`

* **视觉理念**：摒弃死板表单，提供模块化拼装的“磁吸玻璃积木”。
* **界面结构**：
  - **动态类型切换**：顶部微型分段器（日常札记 / 组图展览 / 互动投票）。
  - **2-6 项液态投票构造器 (Fluid Poll Builder)**：
    - 点击“+”号时，新的选项框如细胞分裂般平滑生长出新的输入玻璃条；
    - 支持一键切换“投票后结果可见”与“允许匿名参与”的晶体开关；
    - 限制在 2-6 个选项，达到 6 个时添加按钮自动液态熔融消隐。
  - **发布按钮**：右下角 `#003399` 高能量密度渐变气泡，按下有凹陷流体阻尼感。

---

### Screen 05: 私信即时透镜与黑名单阻断盾 (Direct Chat & Blacklist Shield)
> **支撑接口**：`GET /api/messages/conversations`, `GET /api/messages/{id}`, `POST /api/messages/{id}`

* **视觉理念**：最私密的对话空间，如同两块纯净蓝白水晶的对话。
* **界面结构**：
  - **对话流**：
    - 发送方：`#003399` 深蓝高折射玻璃气泡，文字为高纯度白；
    - 接收方：透明度更高的雾面白玻璃气泡，文字为深曜石色。
  - **全链路黑名单阻断盾 (Blacklist Shield)**：
    - 若当前双方处于拉黑状态，输入底栏自动冻结为**“冰霜结晶纹理”**，浮现微型盾牌图标并标注文案：*“对话通道已处于单向极光屏障保护中”*，阻断一切键盘输入，优雅而克制。

---

### Screen 06: 感知通知透镜 (Aura Notification Ring)
> **支撑接口**：`GET /api/notifications`, `GET /api/notifications/unread-count`, `POST /api/notifications/read-all`

* **视觉理念**：把提醒做成光斑，而不是干扰视觉的噪音。
* **界面结构**：
  - **四向分类光标**：点赞（桃粉辉光）、评论（天青辉光）、举报反馈（金珀辉光）、违规下架（霓虹绯红）。
  - **滑动清空动效 (Liquid Sweep)**：点击“全部已读”，所有未读蓝点化作一道横向扫过的折射光丝，逐渐蒸发隐去。

---

### Screen 07: 个人圣殿与弹性资料矩阵 (Identity Sanctuary)
> **支撑接口**：`GET /api/me`, `PUT /api/me`, `POST /api/me/status`, `GET /api/posts/me/my-posts`

* **视觉理念**：每个人的数字名片，是高光与通透度最集中的核心。
* **界面结构**：
  - **动态身份晶体 (Avatar Aura)**：大尺寸玻璃圆框，外缘流转着根据用户活跃度呼吸的环形光带。
  - **状态切换滑块 (Status Toggle)**：
    - 优雅的双态液态摇杆：`在线 (Online)` ↔ `隐身 (Ghost)`；
    - 切换为隐身时，界面底色伴随微不可察的深蓝渐暗过渡，给予用户坚实的安全感。
  - **弹性资料晶体胶囊 (Elastic Capsule)**：
    - 对应 `extra_profile` JSON 字段，星座、爱好、MBTI 呈现为一枚枚带折射光的独立玻璃标签，支持拖拽重排与点击编辑。
  - **违规下架沉底帖专区 (Phantom Archives)**：
    - 作者在此可以看到自己被下架的帖子（状态 `banned_deleted`），卡片覆盖一层**极度磨砂磨砂灰雾**，并带有“仅本人可见 · 已下架”的光敏印章，提供二次彻底删除按钮。

---

### Screen 08: 治理与仲裁审议台 (Governance Lens / Admin)
> **支撑接口**：`POST /api/admin/posts/{id}/ban`, `POST /api/admin/reports/{id}/process`

* **视觉理念**：秩序与公正的象征，严谨的网格布局与警示霓虹光。
* **界面结构**：
  - **违规熔断滑块 (Ban Slider)**：管理员下架违规内容需执行二次物理滑块确认，滑块滑动过程中伴随红色光柱充盈，避免误触。
  - **举报审批双轨对比**：左侧展示被举报帖子快照，右侧浮现举报原因与证据链条。

---

## 4. 核心亮点机制的专属 UI 表达 (Signature Mechanisms)

为使整体系统不仅“好看”，更具备红点奖所强调的“概念突破性与逻辑自洽性”，将接口规范中的三大核心业务规则升华为三项极具创意的交互符号：

### 4.1 隐身与在线互惠光圈 (The Reciprocity Halo)
严格实现接口规约 1.4 中的“隐私互惠原则”：

```
       [ 正常观察者视角 ]                             [ 隐身观察者视角 ]
   ┌───────────────────────┐                     ┌───────────────────────┐
   │ 👤 张三   🟢 (在线光环) │                     │ 👤 张三   (无光环，无点)│
   │ 👤 李四   ⚪ (离线消光) │                     │ 👤 李四   (无光环，无点)│
   │ 👤 王五*  ⚪ (隐身伪装) │                     │ 👤 王五   (无光环，无点)│
   └───────────────────────┘                     └───────────────────────┘
    *王五真实为隐身，对外完全无缝伪装成离线          互惠克制：自己隐身则不可窥探他人状态
```
- **视觉巧思**：
  - 在线状态的光点不是简单的实心圆，而是具有 **3 层光晕的微型发光体**（核芯 `#10B981`，外环 0.3 透明度高斯扩散）。
  - 伪装离线状态时，完全与未登录相同，绝不留任何“此人正在隐身”的 UI 破绽。
  - 隐身用户进入系统，所有人的头像光圈全部收起，形成“我入深海，万籁俱寂”的心理隐喻。

---

### 4.2 2-6 项液态流体投票舱 (Liquid Poll Dynamics)
对应 `/api/posts/{id}/vote` 与 2-6 项动态投票限制：

```
 [ 未投票态 (玻璃触控槽) ]               [ 投票后 / 作者视角 (流体能量注满) ]
 ┌────────────────────────┐             ┌────────────────────────┐
 │ ◯ 选项 A: 支持期末开卷   │  ──点击──>  │ ███████████░░░░  68%   │ 92 票
 ├────────────────────────┤             ├────────────────────────┤
 │ ◯ 选项 B: 保持闭卷统考   │             │ ████░░░░░░░░░░░  32%   │ 43 票
 └────────────────────────┘             └────────────────────────┘
  未投票者不可见票数，保持公正悬念              流体自左向右动态涌入，伴随气泡微动效
```
- **投票前**：选项框为纯净微凹玻璃槽，不展示任何百分比与票数，保证投票动机不受从众心理干扰。
- **点击一瞬**：选中项由点触位置向两端迸发一条 `#003399` -> `#38BDF8` 的光纤波纹。
- **投票后**：数据解锁，原本中空的玻璃管瞬间被**蓝绿渐变流体**平滑注满至对应百分比高度，数字以计数器滚轮（Slot Machine）动效自 0 翻滚到位。

---

### 4.3 幽灵沉底帖态 (The Phantom Post)
对应接口规约 1.5 中帖子被管理员删除后 (`banned_deleted`) 的生命周期处理：

- **公共广场端**：该帖子如雾气般淡出，零残留。
- **作者个人中心端**：
  - 卡片边框转变为半透明的淡品红色蚀刻线；
  - 内容上方覆盖一层极轻的波纹毛玻璃遮罩；
  - 右上角浮现精致的 **“违规下架 · 仅自己可见”** 胶囊印章；
  - 赋予作者自主权：点击右下角“彻底销毁”按钮，整张卡片触发粒子消散碎裂动效（Particle Dissolve），彻底从数据库清除。

---

## 5. 跨平台技术映射矩阵 (Cross-Platform Parity)

为了让 iOS 客户端和 Web 电脑端保持绝对一致的感官体验，制定代码级实现对齐表：

| 视觉元素 | iOS 原生 (Swift / SwiftUI) | Web 响应式 (Tailwind / Modern CSS) |
| :--- | :--- | :--- |
| **三级背景模糊** | `.background(.ultraThinMaterial)` | `backdrop-filter: blur(28px) saturate(180%)` |
| **边缘 1px 倒角切光** | `LinearGradient(colors: [.white.opacity(0.5), .clear])` | `border-image: linear-gradient(135deg, ...) 1` |
| **微震触觉反馈** | `UIImpactFeedbackGenerator(style: .rigid).impactOccurred()` | Navigator Vibration API / Web Audio 细微拟物音效 |
| **在线光晕呼吸** | `withAnimation(.easeInOut(duration: 2).repeatForever())` | `@keyframes auraPulse { 0%,100%{opacity:1} 50%{opacity:0.4} }` |
| **投票进度充盈** | `.animation(.interpolatingSpring(stiffness: 80, damping: 12))` | `transition: width 0.8s cubic-bezier(0.16, 1, 0.3, 1)` |
| **弹窗与手势拖拽** | `.presentationDetents([.medium, .large])` | 悬浮抽屉组件 (Vaul / CSS Smooth Bottom Sheet) |

---

## 6. 微交互与物理动力学 (Motion & Haptics)

获得红点奖的核心在于**“直觉性”**。AuraBlue 拒绝任何机械生硬的平移切换，所有运动遵循流体黏滞动力学：

1. **水滴触感 (Haptic Waterdrop)**：
   - 快速双击点赞：触发一次软质震动反馈（Soft Impact），点赞心形图标从中心放大 1.3 倍伴随三颗微型微光粒子飞溅后收拢，耗时 320ms。
2. **过界阻尼回弹 (Liquid Rubber-banding)**：
   - 在列表拉到顶端/底端刷新时，顶部不仅展现加载菊花，整个背景的主色光晕会随下拉距离发生物理拉伸畸变（Lens Distortion），宛如隔着盛水的玻璃杯看世界。
3. **空间深潜层级转场 (Depth Diving Navigation)**：
   - 从 Feed 流点击卡片进入详情页时，被点击的卡片**自身等比例放大成为详情页的外框**，其余背景卡片平滑后退并增加 12pt 虚化模糊，让用户时刻清楚自己在空间中的纵深位置。

---

## 7. 红点设计奖评审核心亮点提炼 (Red Dot Alignment)

| 评审维度 | AuraBlue 的创新答卷 |
| :--- | :--- |
| **创新度 (Degree of Innovation)** | 突破性地将 Apple VisionOS 级别的 Liquid Glass 材质全量引入移动与 Web 校园社交，将严谨的数据库互惠逻辑转化为视觉光学隐喻。 |
| **美学品质 (Aesthetic Quality)** | 摆脱粗糙的传统教务/论坛质感，以高贵克制的深海靛蓝 `#003399` 与纯净玻璃为核心，呈现如精密光学仪器般的现代学术美感。 |
| **功能自明性 (Functionality)** | 投票进度流体充盈、黑名单冰霜阻断盾、隐身光圈自动互惠消退，用户无需阅读说明书即可凭本能领会业务状态。 |
| **情感共鸣 (Emotional Content)** | 给予年轻大学生一个既具备私密安全感（深海静谧、自如隐身），又充满交流渴望（发光微粒、即时回响）的精神庇护所。 |
