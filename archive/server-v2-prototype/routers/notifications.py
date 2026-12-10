from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import desc

from database import get_db
from models import Notification, DirectMessage, User
from auth import get_current_user

router = APIRouter(prefix="/api/notifications", tags=["通知系统"])

@router.get("", summary="获取用户的所有通知列表")
def get_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    notifs = db.query(Notification).filter(
        Notification.recipient_id == user.id
    ).order_by(desc(Notification.created_at)).limit(50).all()

    return [{
        "id": n.id,
        "type": n.notif_type.value,
        "title": n.title,
        "content": n.content,
        "post_id": n.post_id,
        "comment_id": n.comment_id,
        "sender_name": n.sender.nickname if n.sender else "系统通知",
        "sender_avatar": n.sender.avatar_base64 if n.sender else None,
        "is_read": n.is_read,
        "created_at": n.created_at.strftime("%m-%d %H:%M")
    } for n in notifs]

@router.get("/unread-count", summary="获取未读通知与未读私信总数 (用于右上角弹窗提醒与红点)")
def get_unread_count(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    unread_notifs = db.query(Notification).filter(
        Notification.recipient_id == user.id,
        Notification.is_read == False
    ).count()

    unread_msgs = db.query(DirectMessage).filter(
        DirectMessage.receiver_id == user.id,
        DirectMessage.is_read == False
    ).count()

    # 取出最新一条未读通知/私信（用于前端右上角 Toast 弹窗！）
    latest_notif = db.query(Notification).filter(
        Notification.recipient_id == user.id,
        Notification.is_read == False
    ).order_by(desc(Notification.created_at)).first()

    latest_data = None
    if latest_notif:
        latest_data = {
            "id": latest_notif.id,
            "title": latest_notif.title,
            "content": latest_notif.content
        }

    return {
        "unread_notifications": unread_notifs,
        "unread_messages": unread_msgs,
        "total_unread": unread_notifs + unread_msgs,
        "latest_notification": latest_data
    }

@router.post("/{notif_id}/read", summary="标记单条通知已读")
def mark_read(notif_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(
        Notification.id == notif_id,
        Notification.recipient_id == user.id
    ).first()
    if n:
        n.is_read = True
        db.commit()
    return {"message": "已标记为已读"}

@router.post("/read-all", summary="全部标记为已读")
def mark_all_read(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(
        Notification.recipient_id == user.id,
        Notification.is_read == False
    ).update({"is_read": True})
    db.commit()
    return {"message": "已全部标记已读"}

