from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models import (
    Comment, MediaAsset, CommentLike, Post, User, UserBlock, Notification,
    NotificationType
)
from auth import get_current_user, get_optional_user, check_block_relation

router = APIRouter(prefix="/api", tags=["多级评论"])

class CommentCreateSchema(BaseModel):
    parent_id: Optional[int] = None
    reply_to_user_id: Optional[int] = None
    content_text: Optional[str] = None
    voice_base64: Optional[str] = None
    voice_duration: Optional[float] = None
    media_base64: Optional[str] = None
    media_type: Optional[str] = "image"

@router.get("/posts/{post_id}/comments", summary="获取树状评论列表")
def get_post_comments(post_id: int, db: Session = Depends(get_db), current_user: Optional[User] = Depends(get_optional_user)):
    top_comments = db.query(Comment).filter(
        Comment.post_id == post_id,
        Comment.parent_id == None
    ).order_by(Comment.created_at.asc()).all()

    liked_comment_ids = set()
    blocked_ids = set()
    if current_user:
        clikes = db.query(CommentLike.comment_id).filter(CommentLike.user_id == current_user.id).all()
        liked_comment_ids = {c[0] for c in clikes}
        bls = db.query(UserBlock.blocked_id).filter(UserBlock.blocker_id == current_user.id).all()
        blocked_ids = {b[0] for b in bls}

    def format_comment(c: Comment) -> Optional[dict]:
        if current_user and c.user_id in blocked_ids:
            return None

        media_data = None
        if c.media:
            media_data = {
                "base64": c.media.base64_data,
                "type": c.media.media_type,
                "size_kb": c.media.file_size_kb
            }

        replies_list = [format_comment(r) for r in c.replies if not r.is_deleted]
        replies_list = [r for r in replies_list if r is not None]

        return {
            "id": c.id,
            "user_id": c.author.id if c.author else 0,
            "author_name": c.author.nickname if c.author else "匿名",
            "author_avatar": c.author.avatar_base64 if c.author else None,
            "reply_to_name": c.reply_to_user.nickname if c.reply_to_user else None,
            "content_text": c.content_text,
            "voice_base64": c.voice_url_or_base64,
            "voice_duration": c.voice_duration,
            "media": media_data,
            "is_deleted": c.is_deleted,
            "likes_count": len(c.likes),
            "has_liked": c.id in liked_comment_ids,
            "created_at": c.created_at.strftime("%m-%d %H:%M"),
            "replies": replies_list
        }

    res = [format_comment(c) for c in top_comments]
    return [c for c in res if c is not None]

@router.post("/posts/{post_id}/comments", summary="发表评论 / 回复 (黑名单拦截 & 互动通知)")
def create_comment(post_id: int, data: CommentCreateSchema, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="帖子不存在")

    # 黑名单拦截
    if check_block_relation(db, user.id, p.author_id):
        raise HTTPException(status_code=403, detail="您与帖主存在黑名单关系，禁止评论")

    if data.reply_to_user_id and check_block_relation(db, user.id, data.reply_to_user_id):
        raise HTTPException(status_code=403, detail="您与回复目标存在黑名单关系，禁止回复")

    has_text = bool(data.content_text and data.content_text.strip())
    has_voice = bool(data.voice_base64)
    has_media = bool(data.media_base64)
    if not (has_text or has_voice or has_media):
        raise HTTPException(status_code=400, detail="评论必须至少包含文本、语音或图片的一种！")

    if has_voice:
        voice_size_kb = len(data.voice_base64) * 0.75 / 1024
        if voice_size_kb > 1024:
            raise HTTPException(status_code=400, detail=f"语音音频体积({voice_size_kb:.1f}KB)超出 1MB 上限！")
        if data.voice_duration and data.voice_duration > 60.5:
            raise HTTPException(status_code=400, detail=f"语音时长({data.voice_duration:.1f}s)超出 60 秒上限！")

    if has_media:
        img_size_kb = len(data.media_base64) * 0.75 / 1024
        if img_size_kb > 650:
            raise HTTPException(status_code=400, detail=f"评论图片体积({img_size_kb:.1f}KB)超出 600KB 上限！")

    comment = Comment(
        post_id=post_id,
        user_id=user.id,
        parent_id=data.parent_id,
        reply_to_user_id=data.reply_to_user_id,
        content_text=data.content_text.strip() if data.content_text else None,
        voice_url_or_base64=data.voice_base64,
        voice_duration=data.voice_duration
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)

    if has_media:
        media = MediaAsset(
            owner_id=user.id,
            comment_id=comment.id,
            media_type=data.media_type or "image",
            base64_data=data.media_base64,
            file_size_kb=round(len(data.media_base64) * 0.75 / 1024, 1)
        )
        db.add(media)
        db.commit()

    # 触发评论通知
    preview_txt = (comment.content_text[:30] + '...') if comment.content_text else '[语音/图片]'
    if data.reply_to_user_id and data.reply_to_user_id != user.id:
        # 回复了某人
        notif = Notification(
            recipient_id=data.reply_to_user_id,
            sender_id=user.id,
            notif_type=NotificationType.COMMENT,
            title="收到新回复",
            content=f"{user.nickname} 回复了你: \"{preview_txt}\"",
            post_id=p.id,
            comment_id=comment.id
        )
        db.add(notif)
    elif p.author_id != user.id:
        # 评论了帖主
        notif = Notification(
            recipient_id=p.author_id,
            sender_id=user.id,
            notif_type=NotificationType.COMMENT,
            title="收到新评论",
            content=f"{user.nickname} 评论了你的帖子: \"{preview_txt}\"",
            post_id=p.id,
            comment_id=comment.id
        )
        db.add(notif)

    db.commit()
    return {"message": "评论发表成功！", "comment_id": comment.id}

@router.post("/comments/{comment_id}/like", summary="评论点赞")
def toggle_comment_like(comment_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Comment).filter(Comment.id == comment_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="评论不存在")

    if check_block_relation(db, user.id, c.user_id):
        raise HTTPException(status_code=403, detail="双方存在黑名单关系，禁止点赞")

    exist = db.query(CommentLike).filter(CommentLike.comment_id == comment_id, CommentLike.user_id == user.id).first()
    if exist:
        db.delete(exist)
        db.commit()
        liked = False
    else:
        db.add(CommentLike(user_id=user.id, comment_id=comment_id))
        db.commit()
        liked = True

    return {"liked": liked, "likes_count": len(c.likes)}

