from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, desc

from database import get_db
from models import DirectMessage, User, UserOnlineStatus
from auth import get_current_user, check_block_relation

router = APIRouter(prefix="/api/messages", tags=["私信聊天"])

class SendMessageSchema(BaseModel):
    content_text: Optional[str] = None
    media_base64: Optional[str] = None

@router.get("/conversations", summary="获取最近私信会话列表")
def get_conversations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    msgs = db.query(DirectMessage).filter(
        or_(DirectMessage.sender_id == user.id, DirectMessage.receiver_id == user.id)
    ).order_by(desc(DirectMessage.created_at)).all()

    conv_map = {}
    for m in msgs:
        partner_id = m.receiver_id if m.sender_id == user.id else m.sender_id
        if partner_id not in conv_map:
            partner = m.receiver if m.sender_id == user.id else m.sender
            if partner:
                conv_map[partner_id] = {
                    "partner_id": partner.id,
                    "partner_name": partner.nickname,
                    "partner_avatar": partner.avatar_base64,
                    "partner_status": partner.get_public_status_for(user),
                    "last_message": m.content_text or ("[多媒体/图片]" if m.media_url_or_base64 else ""),
                    "last_time": m.created_at.strftime("%m-%d %H:%M"),
                    "unread": (not m.is_read) and (m.receiver_id == user.id)
                }
    return list(conv_map.values())

@router.get("/{target_id}", summary="获取与某人的聊天记录")
def get_chat_history(target_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    msgs = db.query(DirectMessage).filter(
        or_(
            and_(DirectMessage.sender_id == user.id, DirectMessage.receiver_id == target_id),
            and_(DirectMessage.sender_id == target_id, DirectMessage.receiver_id == user.id)
        )
    ).order_by(DirectMessage.created_at.asc()).all()

    # 标记已读
    for m in msgs:
        if m.receiver_id == user.id and not m.is_read:
            m.is_read = True
    db.commit()

    return [{
        "id": m.id,
        "sender_id": m.sender_id,
        "is_self": m.sender_id == user.id,
        "content_text": m.content_text,
        "media_base64": m.media_url_or_base64,
        "created_at": m.created_at.strftime("%m-%d %H:%M")
    } for m in msgs]

@router.post("/{target_id}", summary="发送私信 (黑名单拦截)")
def send_direct_message(target_id: int, data: SendMessageSchema,
                        user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.id == target_id:
        raise HTTPException(status_code=400, detail="不能给自己发私信")

    if check_block_relation(db, user.id, target_id):
        raise HTTPException(status_code=403, detail="双方存在黑名单关系，无法发送私信")

    if not data.content_text and not data.media_base64:
        raise HTTPException(status_code=400, detail="消息内容不能为空")

    dm = DirectMessage(
        sender_id=user.id,
        receiver_id=target_id,
        content_text=data.content_text.strip() if data.content_text else None,
        media_url_or_base64=data.media_base64
    )
    db.add(dm)
    db.commit()
    db.refresh(dm)
    return {"message": "发送成功", "id": dm.id}

