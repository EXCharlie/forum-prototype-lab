import copy
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import desc
from sqlalchemy.orm.attributes import flag_modified

from database import get_db
from models import (
    Post, MediaAsset, PostLike, PostBookmark, PostShare, PostReport,
    User, UserFollow, UserBlock, Notification,
    PostType, PostStatus, UserOnlineStatus, NotificationType
)
from auth import get_current_user, get_optional_user, check_block_relation

router = APIRouter(prefix="/api/posts", tags=["帖子社区"])

class PostCreateSchema(BaseModel):
    post_type: PostType = PostType.NORMAL
    title: Optional[str] = None
    content: Optional[str] = None
    target_post_id: Optional[int] = None
    target_comment_id: Optional[int] = None
    tags: List[str] = Field(default_factory=list)
    extra_data: Dict[str, Any] = Field(default_factory=dict)
    images: List[str] = Field(default_factory=list) # 最多9张，前端Canvas自动压缩至 < 600KB

class PostUpdateSchema(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    tags: Optional[List[str]] = None

class VoteActionSchema(BaseModel):
    option_index: int

class ReportActionSchema(BaseModel):
    reason: str

def format_poll_for_user(poll_data: Optional[Dict[str, Any]], current_user: Optional[User], author_id: int) -> Optional[Dict[str, Any]]:
    """
    针对当前查看用户进行投票数据脱敏与权限计算:
    - 核心规则：只有发布者(author)或者已经登录并投票的人(has_voted)，才可以查看各选项票数和百分比；
    - 未投票用户或游客：仅能看到题目与选项，无法提前获知票数与百分比，防止跟风投票。
    """
    if not poll_data or not isinstance(poll_data, dict):
        return None

    question = poll_data.get("question", "")
    options = poll_data.get("options", [])
    votes = poll_data.get("votes", [0] * len(options))
    voters = poll_data.get("voters", {})

    has_voted = False
    my_vote = None
    if current_user:
        uid_str = str(current_user.id)
        if uid_str in voters:
            has_voted = True
            my_vote = voters[uid_str]

    is_author = (current_user is not None and current_user.id == author_id)
    can_view_results = is_author or has_voted

    res = {
        "question": question,
        "options": options,
        "has_voted": has_voted,
        "my_vote": my_vote,
        "can_view_results": can_view_results,
    }

    if can_view_results:
        res["votes"] = votes
        res["total_votes"] = sum(votes)
    else:
        res["votes"] = None
        res["total_votes"] = None

    return res

@router.get("", summary="公开动态流 (过滤违规与拉黑)")
def list_posts(db: Session = Depends(get_db), current_user: Optional[User] = Depends(get_optional_user)):
    # 首页只展示 PUBLIC 状态的帖子（BANNED_DELETED 绝不展示）
    posts = db.query(Post).filter(Post.status == PostStatus.PUBLIC).order_by(desc(Post.created_at)).all()

    liked_ids = set()
    bookmark_ids = set()
    following_ids = set()
    blocked_ids = set()

    if current_user:
        likes = db.query(PostLike.post_id).filter(PostLike.user_id == current_user.id).all()
        liked_ids = {l[0] for l in likes}
        bms = db.query(PostBookmark.post_id).filter(PostBookmark.user_id == current_user.id).all()
        bookmark_ids = {b[0] for b in bms}
        fws = db.query(UserFollow.following_id).filter(UserFollow.follower_id == current_user.id).all()
        following_ids = {f[0] for f in fws}
        bls = db.query(UserBlock.blocked_id).filter(UserBlock.blocker_id == current_user.id).all()
        blocked_ids = {b[0] for b in bls}

    results = []
    for p in posts:
        if current_user and p.author_id in blocked_ids:
            continue

        target_info = None
        if p.post_type == PostType.SHARE_LINK and p.target_post:
            target_info = {
                "id": p.target_post.id,
                "title": p.target_post.title,
                "author": p.target_post.author.nickname if p.target_post.author else "匿名",
                "content_preview": (p.target_post.content[:80] + "...") if p.target_post.content else ""
            }

        author_st = p.author.get_public_status_for(current_user) if p.author else None

        safe_extra_data = copy.deepcopy(p.extra_data) if p.extra_data else {}
        if "poll" in safe_extra_data:
            safe_extra_data["poll"] = format_poll_for_user(safe_extra_data["poll"], current_user, p.author_id)

        results.append({
            "id": p.id,
            "post_type": p.post_type.value,
            "title": p.title,
            "content": p.content,
            "author_id": p.author.id if p.author else 0,
            "author_name": p.author.nickname if p.author else "匿名",
            "author_avatar": p.author.avatar_base64 if p.author else None,
            "author_status": author_st,
            "is_following_author": p.author_id in following_ids,
            "tags": p.tags or [],
            "extra_data": safe_extra_data,
            "image_count": len(p.images) if p.images else 0,
            "has_images": bool(p.images),
            "has_liked": p.id in liked_ids,
            "has_bookmarked": p.id in bookmark_ids,
            "likes_count": len(p.likes) if p.likes else 0,
            "comments_count": len(p.comments) if p.comments else 0,
            "has_edits": len(p.edit_history or []) > 0,
            "created_at": p.created_at.strftime("%Y-%m-%d %H:%M"),
            "target_post_info": target_info
        })
    return results

@router.get("/me/my-posts", summary="个人中心：我的全部帖子 (含被违规下架状态)")
def list_my_posts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # 包含 PUBLIC 和 BANNED_DELETED
    posts = db.query(Post).filter(
        Post.author_id == user.id,
        Post.status.in_([PostStatus.PUBLIC, PostStatus.BANNED_DELETED])
    ).order_by(desc(Post.created_at)).all()

    return [{
        "id": p.id,
        "title": p.title,
        "content": p.content,
        "status": p.status.value, # "public" 或 "banned_deleted"
        "is_banned": p.status == PostStatus.BANNED_DELETED,
        "created_at": p.created_at.strftime("%Y-%m-%d %H:%M"),
        "likes_count": len(p.likes),
        "comments_count": len(p.comments)
    } for p in posts]

@router.get("/{post_id}", summary="帖子详情 (按需懒加载大图 Base64)")
def get_post_detail(post_id: int, db: Session = Depends(get_db), current_user: Optional[User] = Depends(get_optional_user)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="帖子不存在")

    # 如果帖子已被管理员封禁删除，只有作者本人能看详情
    if p.status == PostStatus.BANNED_DELETED:
        if not current_user or current_user.id != p.author_id:
            raise HTTPException(status_code=404, detail="该帖子因违规已被删除")

    images_data = [{"id": img.id, "base64": img.base64_data, "size_kb": img.file_size_kb} for img in p.images]

    has_liked = False
    has_bookmarked = False
    is_following_author = False
    if current_user:
        has_liked = db.query(PostLike).filter(PostLike.post_id == p.id, PostLike.user_id == current_user.id).first() is not None
        has_bookmarked = db.query(PostBookmark).filter(PostBookmark.post_id == p.id, PostBookmark.user_id == current_user.id).first() is not None
        is_following_author = db.query(UserFollow).filter(UserFollow.follower_id == current_user.id, UserFollow.following_id == p.author_id).first() is not None

    safe_extra_data = copy.deepcopy(p.extra_data) if p.extra_data else {}
    if "poll" in safe_extra_data:
        safe_extra_data["poll"] = format_poll_for_user(safe_extra_data["poll"], current_user, p.author_id)

    return {
        "id": p.id,
        "post_type": p.post_type.value,
        "title": p.title,
        "content": p.content,
        "status": p.status.value,
        "author_id": p.author.id,
        "author_name": p.author.nickname,
        "author_avatar": p.author.avatar_base64,
        "is_following_author": is_following_author,
        "tags": p.tags or [],
        "extra_data": safe_extra_data,
        "images": images_data,
        "edit_history": p.edit_history or [],
        "has_liked": has_liked,
        "has_bookmarked": has_bookmarked,
        "likes_count": len(p.likes),
        "comments_count": len(p.comments),
        "created_at": p.created_at.strftime("%Y-%m-%d %H:%M")
    }

@router.post("", summary="发布新帖子")
def create_post(data: PostCreateSchema, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if data.post_type == PostType.NORMAL:
        if not data.title or not data.title.strip():
            raise HTTPException(status_code=400, detail="常规帖子标题为必填项")
    elif data.post_type == PostType.SHARE_LINK:
        if not data.target_post_id and not data.target_comment_id:
            raise HTTPException(status_code=400, detail="分享链接帖子必须指定引用的帖子")

    if len(data.images) > 9:
        raise HTTPException(status_code=400, detail="最多只能上传9张图片")

    extra_data = copy.deepcopy(data.extra_data) if data.extra_data else {}
    if "poll" in extra_data and extra_data["poll"]:
        poll_in = extra_data["poll"]
        if not isinstance(poll_in, dict):
            raise HTTPException(status_code=400, detail="投票格式不正确")
        question = str(poll_in.get("question", "")).strip()
        if not question:
            raise HTTPException(status_code=400, detail="投票主题为必填项")
        raw_options = poll_in.get("options", [])
        if not isinstance(raw_options, list):
            raise HTTPException(status_code=400, detail="投票选项必须为列表格式")
        options = [str(opt).strip() for opt in raw_options if str(opt).strip()]
        if len(options) < 2 or len(options) > 6:
            raise HTTPException(status_code=400, detail="投票选项数量必须在 2 到 6 个之间！")
        extra_data["poll"] = {
            "question": question,
            "options": options,
            "votes": [0] * len(options),
            "voters": {}
        }

    post = Post(
        author_id=user.id,
        post_type=data.post_type,
        title=data.title.strip() if data.title else None,
        content=data.content.strip() if data.content else None,
        target_post_id=data.target_post_id,
        target_comment_id=data.target_comment_id,
        tags=data.tags or [],
        extra_data=extra_data,
        status=PostStatus.PUBLIC
    )
    db.add(post)
    db.commit()
    db.refresh(post)

    for img_base64 in data.images:
        size_kb = len(img_base64) * 0.75 / 1024
        if size_kb > 650:
            raise HTTPException(status_code=400, detail=f"图片体积({size_kb:.1f}KB)超出 600KB 上限！")

        media = MediaAsset(
            owner_id=user.id,
            post_id=post.id,
            media_type="image",
            base64_data=img_base64,
            file_size_kb=round(size_kb, 1)
        )
        db.add(media)

    db.commit()
    return {"message": "发布成功！", "post_id": post.id}

@router.put("/{post_id}", summary="编辑帖子 (版本留痕)")
def update_post(post_id: int, data: PostUpdateSchema, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="帖子不存在")
    if p.author_id != user.id:
        raise HTTPException(status_code=403, detail="无权修改他人的帖子")
    if p.status == PostStatus.BANNED_DELETED:
        raise HTTPException(status_code=400, detail="该帖子已被管理员违规删除，无法修改")

    p.add_edit_history(p.title or "", p.content or "")
    if data.title is not None:
        p.title = data.title.strip()
    if data.content is not None:
        p.content = data.content.strip()
    if data.tags is not None:
        p.tags = data.tags

    db.commit()
    return {"message": "帖子已修改，历史版本已留痕"}

@router.delete("/{post_id}", summary="彻底删除帖子 (作者本人操作)")
def delete_post(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="帖子不存在")
    if p.author_id != user.id and not user.is_admin:
        raise HTTPException(status_code=403, detail="无权删除该帖子")

    db.delete(p)
    db.commit()
    return {"message": "帖子已彻底删除"}

@router.post("/{post_id}/like", summary="帖子点赞 / 取消 (黑名单拦截 & 点赞通知)")
def toggle_post_like(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="帖子不存在")

    if check_block_relation(db, user.id, p.author_id):
        raise HTTPException(status_code=403, detail="双方存在黑名单关系，禁止点赞")

    exist = db.query(PostLike).filter(PostLike.post_id == post_id, PostLike.user_id == user.id).first()
    if exist:
        db.delete(exist)
        db.commit()
        liked = False
    else:
        db.add(PostLike(user_id=user.id, post_id=post_id))
        # 触发点赞通知（给帖主）
        if p.author_id != user.id:
            notif = Notification(
                recipient_id=p.author_id,
                sender_id=user.id,
                notif_type=NotificationType.LIKE,
                title="收到新点赞",
                content=f"{user.nickname} 赞了你的帖子《{p.title or '动态'}》",
                post_id=p.id
            )
            db.add(notif)
        db.commit()
        liked = True

    return {"liked": liked, "likes_count": len(p.likes)}

@router.post("/{post_id}/bookmark", summary="收藏 / 取消收藏")
def toggle_post_bookmark(post_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="帖子不存在")

    exist = db.query(PostBookmark).filter(PostBookmark.post_id == post_id, PostBookmark.user_id == user.id).first()
    if exist:
        db.delete(exist)
        db.commit()
        bookmarked = False
    else:
        db.add(PostBookmark(user_id=user.id, post_id=post_id))
        db.commit()
        bookmarked = True

    return {"bookmarked": bookmarked, "bookmarks_count": len(p.bookmarks)}

@router.post("/{post_id}/vote", summary="参与投票")
def vote_post(post_id: int, data: VoteActionSchema, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p or not p.extra_data or "poll" not in p.extra_data:
        raise HTTPException(status_code=400, detail="该帖子未发起投票")

    if check_block_relation(db, user.id, p.author_id):
        raise HTTPException(status_code=403, detail="与帖主存在黑名单关系，禁止投票")

    poll = p.extra_data.get("poll", {})
    options = poll.get("options", [])
    if data.option_index < 0 or data.option_index >= len(options):
        raise HTTPException(status_code=400, detail="投票选项无效")

    voters = poll.setdefault("voters", {})
    if str(user.id) in voters:
        raise HTTPException(status_code=400, detail="您已经投过票了！")

    voters[str(user.id)] = data.option_index
    votes_count = poll.setdefault("votes", [0] * len(options))
    votes_count[data.option_index] += 1

    p.extra_data = copy.deepcopy(p.extra_data)
    flag_modified(p, "extra_data")
    db.commit()
    db.refresh(p)

    return {
        "message": "投票成功！",
        "poll": format_poll_for_user(p.extra_data["poll"], user, p.author_id)
    }

@router.post("/{post_id}/share", summary="记录分享")
def record_share(post_id: int, platform: str = Query("wechat"), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.add(PostShare(user_id=user.id, post_id=post_id, share_platform=platform))
    db.commit()
    return {"message": "分享成功！"}

@router.post("/{post_id}/report", summary="举报帖子")
def report_post(post_id: int, data: ReportActionSchema, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.add(PostReport(user_id=user.id, post_id=post_id, reason=data.reason))
    db.commit()
    return {"message": "举报已提交，管理员将尽快处理！"}

