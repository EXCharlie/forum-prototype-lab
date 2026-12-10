"""
====================================================================
校园论坛系统高阶数据模型设计与实战 (SQLAlchemy 2.0 规范)
====================================================================
设计特性：
1. 用户系统：用户名/密码登录，独立发帖昵称，动态在线状态，
   使用 JSON 类型实现未来个性化资料（星座、爱好等）的零成本弹性扩展。
2. 帖子系统：支持常规帖与分享帖；支持多标签；内置编辑版本历史(list)；
   使用 JSON 类型支持未来扩展（如投票 poll）；多状态权限控制。
3. 媒体独立表：图片 Base64 存储于独立 MediaAsset 表中，默认懒加载 (lazy="select")，
   查帖子列表时不载入 500KB 巨量文本，进入详情时按需拉取。
4. 抖音风格评论区：支持层级嵌套回复 (自关联)，支持文本/语音/图片(限1张)，
   支持点赞与软删除。
5. 互动操作：点赞、收藏、分享、举报等。
====================================================================
"""

import enum
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any

from sqlalchemy import (
    create_engine, Column, Integer, String, Text, Float, Boolean,
    DateTime, ForeignKey, Enum as SQLEnum, JSON, UniqueConstraint
)
from sqlalchemy.orm import (
    sessionmaker, DeclarativeBase, relationship, backref, Session
)

# ------------------------------------------------------------------
# 1. 数据库连接配置
# ------------------------------------------------------------------
DB_URL = "sqlite:///test_forum_advanced.db"
engine = create_engine(DB_URL, echo=False) # echo=True 可输出底层 SQL
SessionLocal = sessionmaker(bind=engine)

def current_time():
    return datetime.now(timezone.utc)

class Base(DeclarativeBase):
    pass


# ------------------------------------------------------------------
# 2. 枚举状态定义 (Enums)
# ------------------------------------------------------------------
class UserOnlineStatus(str, enum.Enum):
    ONLINE = "online"       # 在线
    OFFLINE = "offline"     # 离线
    HIDDEN = "hidden"       # 不显示 / 隐身


class PostType(str, enum.Enum):
    NORMAL = "normal"           # 常规帖子 (标题+正文+最多9张图)
    SHARE_LINK = "share_link"   # 分享链接帖子 (指向帖子或评论)


class PostStatus(str, enum.Enum):
    PUBLIC_RECOMMENDED = "public_recommended"       # 公开可见，正常推荐
    PUBLIC_UNRECOMMENDED = "public_unrecommended"   # 公开可见，不被推荐和搜索
    PRIVATE = "private"                             # 私密（仅自己可见）
    BANNED_DELETED = "banned_deleted"               # 违规封禁删除（仅自己可见且无法修改状态）
    USER_DELETED = "user_deleted"                   # 用户自行删除


# ------------------------------------------------------------------
# 3. 数据模型定义 (Models)
# ------------------------------------------------------------------

class User(Base):
    """
    用户核心表：
    - 账号认证：唯一用户名与哈希密码
    - 显示资料：昵称、独立发帖昵称、头像、个人简介
    - 弹性扩展资料：extra_profile (JSON 字典，自由存放星座、爱好等新字段)
    - 实时在线状态：online_status，附带最后活跃时间
    """
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False, index=True) # 登录唯一用户名
    hashed_password = Column(String(128), nullable=False)                 # 登录密码（哈希存根）
    
    nickname = Column(String(50), nullable=False)                          # 主昵称
    post_nickname = Column(String(50), nullable=True)                      # 独立发帖昵称（不填则回退到主昵称）
    avatar_base64 = Column(Text, nullable=True)                           # 头像 Base64
    bio = Column(String(200), default="这个人很懒，什么都没写~")             # 个人简介

    # 🌟 关键设计：利用 JSON 类型实现未来多项用户资料的零成本灵活扩展
    # 未来新增星座、爱好、MBTI、家乡，无需执行 ALTER TABLE 修改表结构，直接往字典塞！
    # 结构示例: {"constellation": "白羊座", "hobbies": ["篮球", "摄影"], "mbti": "INTJ"}
    extra_profile = Column(JSON, default=dict)

    # 在线状态
    online_status = Column(SQLEnum(UserOnlineStatus), default=UserOnlineStatus.OFFLINE)
    last_active_at = Column(DateTime, default=current_time)             # 最近心跳时间
    created_at = Column(DateTime, default=current_time)

    # 关联关系
    posts = relationship("Post", foreign_keys="[Post.author_id]", back_populates="author", cascade="all, delete-orphan")
    comments = relationship("Comment", foreign_keys="[Comment.user_id]", back_populates="author", cascade="all, delete-orphan")

    @property
    def display_post_name(self) -> str:
        """获取发帖时展示的名字（优先使用发帖昵称，否则使用主昵称）"""
        return self.post_nickname if self.post_nickname else self.nickname

    def __repr__(self):
        return f"<User id={self.id} username='{self.username}' display_name='{self.display_post_name}'>"


class MediaAsset(Base):
    """
    独立媒体存储表 (图片 / 语音 / 表情包)：
    🌟 核心架构考量：
    Base64 字符串很大（500KB 文本在几万字以上），如果直接存放在 Post 或 Comment 实体表，
    每次 SELECT * 查列表都会把巨量 Base64 读进内存导致严重卡顿。
    拆分为独立表后，默认懒加载 (lazy="select")，列表只读文字，点击详情按需载入图片！
    """
    __tablename__ = "media_assets"

    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # 归属关系（可归属于帖子，或归属于评论）
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=True)
    comment_id = Column(Integer, ForeignKey("comments.id", ondelete="CASCADE"), nullable=True)

    media_type = Column(String(20), default="image") # "image", "voice", "sticker"
    base64_data = Column(Text, nullable=False)       # 存储压缩在 500KB 左右的 Base64 编码
    file_size_kb = Column(Float, default=0.0)        # 记录实际体积 (KB)
    created_at = Column(DateTime, default=current_time)

    def __repr__(self):
        return f"<MediaAsset id={self.id} type={self.media_type} size={self.file_size_kb}KB>"


class Post(Base):
    """
    帖子核心表：
    - 类型：常规帖子(NORMAL) / 分享链接帖子(SHARE_LINK)
    - 扩展支持：tags (JSON 列表)；extra_data (JSON 字典，用于投票 poll 等未来插件)
    - 版本管理：edit_history (JSON 列表，记录每次编辑的时间和旧版本内容)
    - 状态管理：公开推荐、公开不推荐、私密、被封禁软删除等
    """
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    post_type = Column(SQLEnum(PostType), default=PostType.NORMAL, nullable=False)
    status = Column(SQLEnum(PostStatus), default=PostStatus.PUBLIC_RECOMMENDED, nullable=False)

    # 内容字段
    title = Column(String(200), nullable=True)  # 常规帖子必填，分享帖可选
    content = Column(Text, nullable=True)       # 正文非必填，支持 Emoji、中英文纯文本

    # 分享链接帖子专属外键（可指向某条帖子或某条评论）
    target_post_id = Column(Integer, ForeignKey("posts.id"), nullable=True)
    target_comment_id = Column(Integer, ForeignKey("comments.id"), nullable=True)

    # 🌟 弹性通用扩展属性：
    # 1. 标签列表：例如 ["校园生活", "期末求助", "二手交易"]
    tags = Column(JSON, default=list)
    
    # 2. 插件式扩展包：例如未来新增投票 {"poll": {"question": "...", "options": [...]}}
    extra_data = Column(JSON, default=dict)

    # 🌟 修改版本记录：存历史版本快照
    # 结构示例: [{"edited_at": "2026-11-03 10:00", "diff_title": "...", "diff_content": "..."}]
    edit_history = Column(JSON, default=list)

    created_at = Column(DateTime, default=current_time, index=True)
    updated_at = Column(DateTime, default=current_time, onupdate=datetime.utcnow)

    # 关联对象
    author = relationship("User", back_populates="posts")
    
    # 关联图片（最多9张）：关键在于 lazy="select"，绝不连带阻塞列表查询！
    images = relationship("MediaAsset", foreign_keys=[MediaAsset.post_id],
                          cascade="all, delete-orphan", lazy="select")
    
    comments = relationship("Comment", foreign_keys="Comment.post_id",
                            back_populates="post", cascade="all, delete-orphan")
    likes = relationship("PostLike", back_populates="post", cascade="all, delete-orphan")
    bookmarks = relationship("PostBookmark", back_populates="post", cascade="all, delete-orphan")

    def add_edit_history(self, old_title: str, old_content: str):
        """记录一次编辑修改历史版本"""
        record = {
            "version": len(self.edit_history) + 1,
            "edited_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "previous_title": old_title,
            "previous_content": old_content
        }
        # 复制新列表赋给自身以触发 SQLAlchemy 的 JSON 变动追踪
        self.edit_history = self.edit_history + [record]

    def __repr__(self):
        return f"<Post id={self.id} type={self.post_type.value} title='{self.title}' status={self.status.value}>"


class Comment(Base):
    """
    抖音风格多级评论表：
    - 多级嵌套结构（自关联）：parent_id 指向父级评论，构成树状盖楼
    - 被回复人标记：reply_to_user_id 便于展示 “@某某”
    - 多样态内容支持：纯文本、语音、图片/表情包（至多1张），至少包含一种
    - 软删除标记：is_deleted（抖音中删除后依然保留占位“该评论已删除”）
    """
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # 自关联：支持无限级/二级树状回复
    parent_id = Column(Integer, ForeignKey("comments.id", ondelete="CASCADE"), nullable=True, index=True)
    reply_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True) # 回复的目标用户

    # 评论内容：文本 + 语音 + 表情包/图片
    content_text = Column(Text, nullable=True)          # 纯文本
    voice_url_or_base64 = Column(Text, nullable=True)   # 语音数据
    is_deleted = Column(Boolean, default=False)         # 软删除标记

    created_at = Column(DateTime, default=current_time)

    # 关系绑定
    author = relationship("User", foreign_keys=[user_id], back_populates="comments")
    reply_to_user = relationship("User", foreign_keys=[reply_to_user_id])
    post = relationship("Post", foreign_keys=[post_id], back_populates="comments")
    
    # 评论附带的单张图片/表情包（至多1张）
    media = relationship("MediaAsset", foreign_keys=[MediaAsset.comment_id],
                         uselist=False, cascade="all, delete-orphan", lazy="select")

    # 子评论列表（抖音盖楼）
    replies = relationship("Comment", foreign_keys=[parent_id],
                           cascade="all, delete-orphan",
                           backref=backref("parent", remote_side=[id]))

    likes = relationship("CommentLike", back_populates="comment", cascade="all, delete-orphan")

    def validate_content(self):
        """校验规则：文本、语音、图片至少必须有一种"""
        has_text = bool(self.content_text and self.content_text.strip())
        has_voice = bool(self.voice_url_or_base64)
        has_media = bool(self.media is not None)
        if not (has_text or has_voice or has_media):
            raise ValueError("评论内容不能为空！必须至少包含文本、语音或图片/表情包的一种。")

    def __repr__(self):
        return f"<Comment id={self.id} user_id={self.user_id} parent_id={self.parent_id}>"


# ------------------------------------------------------------------
# 4. 帖子与评论的交互操作表 (Likes, Bookmarks, Shares, Reports)
# ------------------------------------------------------------------

class PostLike(Base):
    """帖子点赞表：联合唯一约束防止重复点赞"""
    __tablename__ = "post_likes"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    created_at = Column(DateTime, default=current_time)

    __table_args__ = (UniqueConstraint("user_id", "post_id", name="_user_post_like_uc"),)
    post = relationship("Post", back_populates="likes")


class PostBookmark(Base):
    """帖子收藏表：联合唯一约束"""
    __tablename__ = "post_bookmarks"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    created_at = Column(DateTime, default=current_time)

    __table_args__ = (UniqueConstraint("user_id", "post_id", name="_user_post_bookmark_uc"),)
    post = relationship("Post", back_populates="bookmarks")


class PostShare(Base):
    """帖子分享记录表"""
    __tablename__ = "post_shares"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    share_platform = Column(String(50), default="wechat") # 分享到微信、朋友圈、复制链接等
    created_at = Column(DateTime, default=current_time)


class PostReport(Base):
    """帖子举报记录表"""
    __tablename__ = "post_reports"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    reason = Column(String(100), nullable=False) # 举报理由（广告、违规等）
    status = Column(String(20), default="pending") # pending(待处理), resolved(已处理)
    created_at = Column(DateTime, default=current_time)


class CommentLike(Base):
    """评论点赞表"""
    __tablename__ = "comment_likes"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    comment_id = Column(Integer, ForeignKey("comments.id"), nullable=False)
    created_at = Column(DateTime, default=current_time)

    __table_args__ = (UniqueConstraint("user_id", "comment_id", name="_user_comment_like_uc"),)
    comment = relationship("Comment", back_populates="likes")


# ------------------------------------------------------------------
# 5. 自动在数据库中建表
# ------------------------------------------------------------------
Base.metadata.create_all(engine)


# ------------------------------------------------------------------
# 6. 主程序模拟演示 (注册、登录、发帖、评论、修改、点赞)
# ------------------------------------------------------------------
def main():
    print("=" * 65)
    print("🚀 启动全新高阶论坛数据库系统模拟实战演示")
    print("=" * 65)

    session = SessionLocal()
    try:
        # ------------------------------------------------------
        # 1. 模拟用户注册 (带扩展字段与独立发帖昵称)
        # ------------------------------------------------------
        print("\n【步骤 1: 用户注册与个性化资料】")
        # Alice: 设置了独立发帖昵称，并在 extra_profile 里扩展了星座、爱好
        alice = User(
            username="alice_stu",
            hashed_password="mock_hashed_pwd_123",
            nickname="爱丽丝学姐",
            post_nickname="匿名小仙女✨", # 发帖专用昵称
            bio="计算机系大三，热爱开源与猫咪🐱",
            extra_profile={
                "constellation": "白羊座",
                "hobbies": ["编程", "羽毛球", "摄影"],
                "mbti": "INTJ"
            },
            online_status=UserOnlineStatus.ONLINE
        )

        # Bob: 普通用户，未设置独立发帖昵称
        bob = User(
            username="bob_tech",
            hashed_password="mock_hashed_pwd_456",
            nickname="极客鲍勃",
            bio="数码极客，喜欢拆解一切电子产品",
            extra_profile={"hobbies": ["机械键盘", "装机"]},
            online_status=UserOnlineStatus.ONLINE
        )

        session.add_all([alice, bob])
        session.commit()
        print(f"✅ 注册成功！")
        print(f"   - 用户 Alice: ID={alice.id}, 登录名={alice.username}, 发帖时对外显示: [{alice.display_post_name}]")
        print(f"   - 弹性资料读取: 星座={alice.extra_profile.get('constellation')}, 爱好={alice.extra_profile.get('hobbies')}")
        print(f"   - 用户 Bob: ID={bob.id}, 对外显示: [{bob.display_post_name}], 状态={bob.online_status.value}")

        # ------------------------------------------------------
        # 2. 状态切换（实时在线/离线/不显示）
        # ------------------------------------------------------
        print("\n【步骤 2: 在线状态更新】")
        alice.online_status = UserOnlineStatus.HIDDEN  # 切换为隐身
        session.commit()
        print(f"🔄 Alice 开启了隐私保护，当前状态已切换为: {alice.online_status.value}")

        # ------------------------------------------------------
        # 3. 发布常规帖子（附带2张模拟500KB图片、Tags与投票扩展）
        # ------------------------------------------------------
        print("\n【步骤 3: Alice 发布图文常规帖子】")
        post1 = Post(
            author_id=alice.id,
            post_type=PostType.NORMAL,
            title="分享周末在学校后山拍的美景！🌄",
            content="秋天的银杏叶太漂亮了，同学们有空可以去逛逛！🍁支持纯中英与Emoji🎉",
            tags=["校园风光", "摄影", "周末去哪儿"],
            # 插件扩展：附带一个投票
            extra_data={
                "poll": {
                    "question": "你觉得南山哪里的枫叶最好看？",
                    "options": ["图书馆背后", "东门小径", "湖边草坪"]
                }
            },
            status=PostStatus.PUBLIC_RECOMMENDED
        )

        # 附带两张模拟 500KB Base64 压缩图片
        # 模拟 500KB 大小的 Base64 字符串（用短文本代表示意）
        img1 = MediaAsset(owner_id=alice.id, media_type="image",
                          base64_data="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ...[模拟500KB图片1]", file_size_kb=498.2)
        img2 = MediaAsset(owner_id=alice.id, media_type="image",
                          base64_data="data:image/jpeg;base64,/9j/4AAQSkZJRgABAQ...[模拟500KB图片2]", file_size_kb=502.1)
        post1.images = [img1, img2]

        session.add(post1)
        session.commit()
        print(f"✅ 帖子发布成功！Post ID={post1.id}")
        print(f"   - 标题: {post1.title}")
        print(f"   - 发布者对外昵称: {post1.author.display_post_name}")
        print(f"   - 标签: {post1.tags}")
        print(f"   - 投票插件: {post1.extra_data['poll']['question']}")
        print(f"   - 附带图片数量: {len(post1.images)} 张 (各约500KB)")

        # ------------------------------------------------------
        # 4. 帖子修改与版本历史记录
        # ------------------------------------------------------
        print("\n【步骤 4: 帖子编辑修改并留痕】")
        old_title = post1.title
        old_content = post1.content
        
        # 用户改动了标题和内容
        post1.title = "【精修图已更新】分享学校后山秋景摄影！📸"
        post1.content = post1.content + "\n(P.S. 补充了下午四点光线最好的提示)"
        # 记录版本变更快照
        post1.add_edit_history(old_title, old_content)
        session.commit()
        print(f"✏️ 帖子修改成功！当前版本历史记录数: {len(post1.edit_history)} 条")
        for h in post1.edit_history:
            print(f"   [版本 {h['version']} | {h['edited_at']}] 原标题: {h['previous_title']}")

        # ------------------------------------------------------
        # 5. 用户对帖子进行操作：点赞、收藏、分享、举报
        # ------------------------------------------------------
        print("\n【步骤 5: Bob 对帖子进行点赞、收藏与分享】")
        like = PostLike(user_id=bob.id, post_id=post1.id)
        bookmark = PostBookmark(user_id=bob.id, post_id=post1.id)
        share = PostShare(user_id=bob.id, post_id=post1.id, share_platform="wechat_moments")
        session.add_all([like, bookmark, share])
        session.commit()
        print(f"❤️ Bob 点赞了帖子 (当前总赞数: {len(post1.likes)})")
        print(f"⭐ Bob 收藏了帖子 (当前总收藏数: {len(post1.bookmarks)})")
        print(f"🔗 Bob 将帖子分享到了朋友圈")

        # ------------------------------------------------------
        # 6. 抖音风格多级评论系统（一级评论 + 二级嵌套回复）
        # ------------------------------------------------------
        print("\n【步骤 6: 抖音风格多级评论与回复】")
        # 6.1 Bob 发布一条一级评论，带一个表情包图片
        c1 = Comment(
            post_id=post1.id,
            user_id=bob.id,
            content_text="拍得太赞了！求问是用什么相机拍摄的呀？",
            media=MediaAsset(owner_id=bob.id, media_type="sticker",
                             base64_data="data:image/png;base64,iVBORw0KGgo...[点赞表情包]", file_size_kb=85.0)
        )
        c1.validate_content()
        session.add(c1)
        session.commit()
        print(f"💬 Bob 发表一级评论: ID={c1.id}, 内容: \"{c1.content_text}\" (附带表情包图片)")

        # 6.2 Alice 在下方回复 Bob（二级评论：指定 parent_id 和 reply_to_user_id）
        c2 = Comment(
            post_id=post1.id,
            user_id=alice.id,
            parent_id=c1.id,           # 挂在 c1 下面
            reply_to_user_id=bob.id,   # 回复 Bob
            content_text="用的是索尼 A7M4 + 50mm 定焦镜头拍摄的哦！📷"
        )
        c2.validate_content()
        session.add(c2)
        session.commit()
        print(f"   ↳ Alice 楼中楼回复: ID={c2.id}, 回复目标: @{c2.reply_to_user.nickname}, 内容: \"{c2.content_text}\"")

        # 6.3 Bob 给 Alice 的回复点赞
        c_like = CommentLike(user_id=bob.id, comment_id=c2.id)
        session.add(c_like)
        session.commit()
        print(f"   👍 Bob 给 Alice 的回复点了赞 (当前回复赞数: {len(c2.likes)})")

        # ------------------------------------------------------
        # 7. 发布分享链接帖子（引用已有的帖子）
        # ------------------------------------------------------
        print("\n【步骤 7: Bob 发布分享链接帖子】")
        share_post = Post(
            author_id=bob.id,
            post_type=PostType.SHARE_LINK,
            title=None, # 分享链接帖子标题可为空
            content="大家快来看爱丽丝学姐拍的大片，简直绝美！🔥",
            target_post_id=post1.id, # 链接指向 post1
            tags=["好帖推荐"],
            status=PostStatus.PUBLIC_RECOMMENDED
        )
        session.add(share_post)
        session.commit()
        print(f"🔗 分享帖子发布成功！ID={share_post.id}, 链接引用的原帖ID={share_post.target_post_id}")

        # ------------------------------------------------------
        # 8. 演示验证：图片分离加载特性（懒加载 Lazy Load 验证）
        # ------------------------------------------------------
        print("\n【步骤 8: 验证 Base64 图片按需加载性能】")
        # 重新开启一个纯净查询，只读帖子信息
        fresh_post = session.query(Post).filter(Post.id == post1.id).first()
        print(f"⚡ 查询帖子文本数据成功: 标题=\"{fresh_post.title}\" (此时根本没有去数据库读那 500KB 的图片)")
        print(f"🖼️ 当用户点击并真正需要看图片时:")
        for idx, img in enumerate(fresh_post.images, 1):
            print(f"   - 懒加载图片 #{idx}: ID={img.id}, 体积={img.file_size_kb}KB, 数据预览={img.base64_data[:35]}...")

    finally:
        session.close()

    print("\n" + "=" * 65)
    print("🎉 恭喜！高阶校园论坛数据模型与全链路模拟验证完毕！")
    print("=" * 65)


if __name__ == "__main__":
    main()
