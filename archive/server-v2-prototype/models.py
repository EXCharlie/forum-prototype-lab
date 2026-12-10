import enum
from typing import Optional
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, Float, Boolean,
    DateTime, ForeignKey, Enum as SQLEnum, JSON, UniqueConstraint
)
from sqlalchemy.orm import relationship, backref
from database import Base

def current_time():
    return datetime.now(timezone.utc)

# ==================================================================
# 枚举状态定义
# ==================================================================
class UserOnlineStatus(enum.StrEnum):
    ONLINE = "online"   # 在线
    OFFLINE = "offline" # 离线
    HIDDEN = "hidden"   # 隐藏（隐身模式：他人看不到我，我也看不到他人在线）

class PostType(enum.StrEnum):
    NORMAL = "normal"           # 常规帖子
    SHARE_LINK = "share_link"   # 分享链接帖子

class PostStatus(enum.StrEnum):
    PUBLIC = "public"                   # 公开正常
    BANNED_DELETED = "banned_deleted"   # 被管理员违规删除：仅作者自己在个人中心可见，首页/搜索不显示，作者可彻底删除
    USER_DELETED = "user_deleted"       # 用户自行删除

class NotificationType(enum.StrEnum):
    LIKE = "like"                               # 点赞通知
    COMMENT = "comment"                         # 评论通知
    ADMIN_POST_DELETED = "admin_post_deleted"   # 帖子被管理员删除通知
    REPORT_FEEDBACK = "report_feedback"         # 举报处理反馈通知
    SYSTEM = "system"                           # 系统消息

# ==================================================================
# 数据模型定义
# ==================================================================
class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True, nullable=False, index=True) # 唯一登录账号
    hashed_password = Column(String(128), nullable=False)                 # 密码哈希
    
    nickname = Column(String(50), nullable=False)                          # 用户全局昵称
    avatar_base64 = Column(Text, nullable=True)                           # 头像 Base64
    bio = Column(String(200), default="这个人很懒，什么都没写~")             # 简介
    is_admin = Column(Boolean, default=False)                              # 是否管理员

    # 弹性扩展属性 (JSON): 星座、爱好、MBTI 等（注册时不需填，在个人资料中维护）
    extra_profile = Column(JSON, default=dict)

    # 在线状态：在线、离线、隐藏
    online_status = Column(SQLEnum(UserOnlineStatus), default=UserOnlineStatus.ONLINE)
    last_active_at = Column(DateTime, default=current_time)
    created_at = Column(DateTime, default=current_time)

    def get_public_status_for(self, observer: Optional["User"]) -> Optional[str]:
        """
        根据业务规则计算当前被观察者 (self) 对观察者 (observer) 所公开呈现的在线状态:
        1. 隐私与互惠原则:
           - 若观察者未登录 (observer is None)，或观察者自身开启了隐身 (observer.online_status == HIDDEN)，
             服务器不对其返回任何人的在线状态 -> 返回 None (前端完全不渲染状态圆点);
        2. 隐身对外部保密:
           - 若被观察者开启了隐身 (self.online_status == HIDDEN)，
             对外界统一返回 'offline' (显示为离线，对外不透露其真实隐身状态);
        3. 正常状态反馈:
           - 只要用户保持登录状态 (self.online_status == ONLINE)，无论前台、后台均持续显示为 'online' (不自动登出);
           - 用户主动退出或未登录 -> 返回 'offline'。
        """
        # 规则 1: 观察者自己开启隐身，或观察者未登录，服务器不返回其他任何人的状态
        if not observer or observer.online_status == UserOnlineStatus.HIDDEN:
            return None

        # 规则 2: 被观察者开启了隐身，外界一律显示为离线 offline
        if self.online_status == UserOnlineStatus.HIDDEN:
            return "offline"

        # 规则 3: 正常在线与离线
        if self.online_status == UserOnlineStatus.ONLINE:
            return "online"
        return "offline"

    # 关联
    posts = relationship("Post", foreign_keys="[Post.author_id]", back_populates="author", cascade="all, delete-orphan")
    comments = relationship("Comment", foreign_keys="[Comment.user_id]", back_populates="author", cascade="all, delete-orphan")
    following = relationship("UserFollow", foreign_keys="[UserFollow.follower_id]", back_populates="follower", cascade="all, delete-orphan")
    followers = relationship("UserFollow", foreign_keys="[UserFollow.following_id]", back_populates="following_user", cascade="all, delete-orphan")
    blocked_users = relationship("UserBlock", foreign_keys="[UserBlock.blocker_id]", back_populates="blocker", cascade="all, delete-orphan")
    notifications = relationship("Notification", foreign_keys="[Notification.recipient_id]", back_populates="recipient", cascade="all, delete-orphan")

class UserFollow(Base):
    """关注关联表"""
    __tablename__ = "user_follows"
    id = Column(Integer, primary_key=True)
    follower_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    following_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=current_time)

    __table_args__ = (UniqueConstraint("follower_id", "following_id", name="_user_follow_uc"),)

    follower = relationship("User", foreign_keys=[follower_id], back_populates="following")
    following_user = relationship("User", foreign_keys=[following_id], back_populates="followers")

class UserBlock(Base):
    """黑名单表：拉黑后阻断私信、评论、点赞、投票"""
    __tablename__ = "user_blocks"
    id = Column(Integer, primary_key=True)
    blocker_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    blocked_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    created_at = Column(DateTime, default=current_time)

    __table_args__ = (UniqueConstraint("blocker_id", "blocked_id", name="_user_block_uc"),)

    blocker = relationship("User", foreign_keys=[blocker_id], back_populates="blocked_users")
    blocked_user = relationship("User", foreign_keys=[blocked_id])

class DirectMessage(Base):
    """私信消息表"""
    __tablename__ = "direct_messages"
    id = Column(Integer, primary_key=True)
    sender_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    receiver_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    content_text = Column(Text, nullable=True)
    media_url_or_base64 = Column(Text, nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=current_time, index=True)

    sender = relationship("User", foreign_keys=[sender_id])
    receiver = relationship("User", foreign_keys=[receiver_id])

class Notification(Base):
    """系统与互动通知表"""
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True)
    recipient_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True) # 发起人，系统触发则为 None
    
    notif_type = Column(SQLEnum(NotificationType), nullable=False)
    title = Column(String(100), nullable=False)
    content = Column(Text, nullable=False)
    
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=True)
    comment_id = Column(Integer, ForeignKey("comments.id", ondelete="CASCADE"), nullable=True)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=current_time, index=True)

    recipient = relationship("User", foreign_keys=[recipient_id], back_populates="notifications")
    sender = relationship("User", foreign_keys=[sender_id])

class MediaAsset(Base):
    """独立媒体资产存储（图片、表情包）"""
    __tablename__ = "media_assets"

    id = Column(Integer, primary_key=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=True)
    comment_id = Column(Integer, ForeignKey("comments.id", ondelete="CASCADE"), nullable=True)

    media_type = Column(String(20), default="image")
    base64_data = Column(Text, nullable=False)
    file_size_kb = Column(Float, default=0.0)
    created_at = Column(DateTime, default=current_time)

class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    post_type = Column(SQLEnum(PostType), default=PostType.NORMAL, nullable=False)
    status = Column(SQLEnum(PostStatus), default=PostStatus.PUBLIC, nullable=False)

    title = Column(String(200), nullable=True)
    content = Column(Text, nullable=True)

    # 分享链接帖子
    target_post_id = Column(Integer, ForeignKey("posts.id"), nullable=True)
    target_comment_id = Column(Integer, ForeignKey("comments.id"), nullable=True)

    # 扩展属性
    tags = Column(JSON, default=list)
    extra_data = Column(JSON, default=dict) # 投票插件等
    edit_history = Column(JSON, default=list) # 修改版本记录

    created_at = Column(DateTime, default=current_time, index=True)
    updated_at = Column(DateTime, default=current_time, onupdate=current_time)

    # 关联
    author = relationship("User", foreign_keys=[author_id], back_populates="posts")
    target_post = relationship("Post", foreign_keys=[target_post_id], remote_side=[id])
    
    images = relationship("MediaAsset", foreign_keys=[MediaAsset.post_id],
                          cascade="all, delete-orphan", lazy="select")
    comments = relationship("Comment", foreign_keys="Comment.post_id",
                            back_populates="post", cascade="all, delete-orphan")
    likes = relationship("PostLike", back_populates="post", cascade="all, delete-orphan")
    bookmarks = relationship("PostBookmark", back_populates="post", cascade="all, delete-orphan")

    def add_edit_history(self, old_title: str, old_content: str):
        record = {
            "version": len(self.edit_history) + 1,
            "edited_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "previous_title": old_title,
            "previous_content": old_content
        }
        self.edit_history = (self.edit_history or []) + [record]

class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True)
    post_id = Column(Integer, ForeignKey("posts.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    parent_id = Column(Integer, ForeignKey("comments.id", ondelete="CASCADE"), nullable=True, index=True)
    reply_to_user_id = Column(Integer, ForeignKey("users.id"), nullable=True)

    content_text = Column(Text, nullable=True)
    voice_url_or_base64 = Column(Text, nullable=True)
    voice_duration = Column(Float, nullable=True)
    is_deleted = Column(Boolean, default=False)

    created_at = Column(DateTime, default=current_time)

    author = relationship("User", foreign_keys=[user_id], back_populates="comments")
    reply_to_user = relationship("User", foreign_keys=[reply_to_user_id])
    post = relationship("Post", foreign_keys=[post_id], back_populates="comments")
    
    media = relationship("MediaAsset", foreign_keys=[MediaAsset.comment_id],
                         uselist=False, cascade="all, delete-orphan", lazy="select")
    replies = relationship("Comment", foreign_keys=[parent_id],
                           cascade="all, delete-orphan",
                           backref=backref("parent", remote_side=[id]))
    likes = relationship("CommentLike", back_populates="comment", cascade="all, delete-orphan")

class PostLike(Base):
    __tablename__ = "post_likes"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    created_at = Column(DateTime, default=current_time)

    __table_args__ = (UniqueConstraint("user_id", "post_id", name="_user_post_like_uc"),)
    post = relationship("Post", back_populates="likes")

class PostBookmark(Base):
    __tablename__ = "post_bookmarks"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    created_at = Column(DateTime, default=current_time)

    __table_args__ = (UniqueConstraint("user_id", "post_id", name="_user_post_bookmark_uc"),)
    post = relationship("Post", back_populates="bookmarks")

class PostShare(Base):
    __tablename__ = "post_shares"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    share_platform = Column(String(50), default="wechat")
    created_at = Column(DateTime, default=current_time)

class PostReport(Base):
    """举报记录表"""
    __tablename__ = "post_reports"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)
    reason = Column(String(100), nullable=False)
    status = Column(String(20), default="pending") # pending, processed
    admin_feedback = Column(String(200), nullable=True) # 处理反馈意见
    created_at = Column(DateTime, default=current_time)

class CommentLike(Base):
    __tablename__ = "comment_likes"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    comment_id = Column(Integer, ForeignKey("comments.id"), nullable=False)
    created_at = Column(DateTime, default=current_time)

    __table_args__ = (UniqueConstraint("user_id", "comment_id", name="_user_comment_like_uc"),)
    comment = relationship("Comment", back_populates="likes")
