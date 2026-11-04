from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import desc

from database import get_db
from models import Post, PostReport, Notification, User, PostStatus, NotificationType
from auth import get_current_user

router = APIRouter(prefix="/api/admin", tags=["管理后台与风控处理"])

class BanPostSchema(BaseModel):
    reason: Optional[str] = "违反社区管理规范"

class ProcessReportSchema(BaseModel):
    action: str # "ban_post", "ignore"
    feedback: str # 反馈给举报者的话

@router.get("/reports", summary="获取待处理的举报列表")
def list_reports(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="需要管理员权限")
    reports = db.query(PostReport).order_by(desc(PostReport.created_at)).all()
    return [{
        "id": r.id,
        "reporter_id": r.user_id,
        "post_id": r.post_id,
        "reason": r.reason,
        "status": r.status,
        "admin_feedback": r.admin_feedback,
        "created_at": r.created_at.strftime("%Y-%m-%d %H:%M")
    } for r in reports]

@router.post("/posts/{post_id}/ban", summary="管理员违规删除帖子 (置BANNED_DELETED并发送通知)")
def ban_post(post_id: int, data: BanPostSchema, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="需要管理员权限")
    p = db.query(Post).filter(Post.id == post_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="帖子不存在")

    p.status = PostStatus.BANNED_DELETED
    
    # 向帖子作者下发系统通知
    notif = Notification(
        recipient_id=p.author_id,
        sender_id=None, # 系统通知
        notif_type=NotificationType.ADMIN_POST_DELETED,
        title="⚠️ 帖子违规下架通知",
        content=f"您的帖子《{p.title or '动态'}》因【{data.reason}】已被管理员下架。该帖子在首页和搜索均不再显示，仅您自己在个人中心可见，您可以选择将其彻底删除。",
        post_id=p.id
    )
    db.add(notif)
    db.commit()
    return {"message": "帖子已被下架，通知已发送至作者"}

@router.post("/reports/{report_id}/process", summary="管理员处理举报 (触发反馈通知)")
def process_report(report_id: int, data: ProcessReportSchema, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="需要管理员权限")
    rep = db.query(PostReport).filter(PostReport.id == report_id).first()
    if not rep:
        raise HTTPException(status_code=404, detail="举报记录不存在")

    rep.status = "processed"
    rep.admin_feedback = data.feedback

    p = db.query(Post).filter(Post.id == rep.post_id).first()
    post_title = p.title if p else "相关动态"

    # 如果处理动作是下架帖子
    if data.action == "ban_post" and p:
        p.status = PostStatus.BANNED_DELETED
        # 给帖主发下架通知
        db.add(Notification(
            recipient_id=p.author_id,
            sender_id=None,
            notif_type=NotificationType.ADMIN_POST_DELETED,
            title="⚠️ 帖子违规下架通知",
            content=f"经用户举报核实，您的帖子《{post_title}》已被管理员下架。仅您自己在个人中心可见。",
            post_id=p.id
        ))

    # 给举报人下发反馈结果通知
    feedback_notif = Notification(
        recipient_id=rep.user_id,
        sender_id=None,
        notif_type=NotificationType.REPORT_FEEDBACK,
        title="🛡️ 举报处理结果反馈",
        content=f"您此前关于帖子《{post_title}》的举报已处理完毕。处理结果反馈：{data.feedback}。感谢您共同守护校园文明！",
        post_id=rep.post_id
    )
    db.add(feedback_notif)
    db.commit()

    return {"message": "举报已处理并向双方送达系统通知"}

