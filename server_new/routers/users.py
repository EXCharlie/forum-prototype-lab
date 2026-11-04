from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_

from database import get_db
from models import User, UserFollow, UserBlock, UserOnlineStatus
from auth import (
    get_current_user, get_optional_user,
    get_password_hash, verify_password, create_access_token,
    check_block_relation
)

router = APIRouter(prefix="/api", tags=["用户与关系"])

# 注册入参：只包含用户名、密码、昵称
class UserRegisterSchema(BaseModel):
    username: str
    password: str
    nickname: str
    bio: Optional[str] = "这个人很懒，什么都没写~"

class UserProfileUpdateSchema(BaseModel):
    nickname: Optional[str] = None
    bio: Optional[str] = None
    avatar_base64: Optional[str] = None
    extra_profile: Optional[Dict[str, Any]] = None # 在个人资料中可弹性扩展星座、爱好等

@router.post("/register", summary="用户注册")
def register(data: UserRegisterSchema, db: Session = Depends(get_db)):
    uname = data.username.strip()
    if len(uname) < 2:
        raise HTTPException(status_code=400, detail="用户名至少2个字符")
    if len(data.password) < 4:
        raise HTTPException(status_code=400, detail="密码至少4位")
    if not data.nickname.strip():
        raise HTTPException(status_code=400, detail="昵称不能为空")

    exist = db.query(User).filter(User.username == uname).first()
    if exist:
        raise HTTPException(status_code=400, detail="用户名已被占用，请换一个")

    user = User(
        username=uname,
        hashed_password=get_password_hash(data.password),
        nickname=data.nickname.strip(),
        bio=data.bio or "这个人很懒，什么都没写~",
        extra_profile={},
        online_status=UserOnlineStatus.ONLINE
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "注册成功！现在可以去登录了", "user_id": user.id}

@router.post("/login", summary="用户登录")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="用户名或密码不正确")

    # 登录后自动激活为在线，并刷新活跃时间戳
    user.online_status = UserOnlineStatus.ONLINE
    user.last_active_at = datetime.now(timezone.utc)
    db.commit()

    token = create_access_token(data={"sub": user.username})
    return {
        "access_token": token,
        "token_type": "bearer",
        "username": user.username,
        "nickname": user.nickname,
        "avatar": user.avatar_base64,
        "is_admin": user.is_admin
    }

@router.post("/logout", summary="用户主动登出 (标记为离线)")
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """用户主动点击退出，切为离线"""
    user.online_status = UserOnlineStatus.OFFLINE
    user.last_active_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "已安全退出，状态已更新为离线"}

@router.post("/heartbeat", summary="用户心跳保活")
def heartbeat(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """客户端保活，刷新活跃时间戳"""
    user.last_active_at = datetime.now(timezone.utc)
    db.commit()
    return {
        "status": "ok",
        "online_status": user.online_status.value
    }

@router.get("/me", summary="获取当前登录用户完整资料")
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {
        "id": user.id,
        "username": user.username,
        "nickname": user.nickname,
        "bio": user.bio,
        "avatar_base64": user.avatar_base64,
        "is_admin": user.is_admin,
        "extra_profile": user.extra_profile or {},
        "online_status": user.online_status.value,
        "following_count": len(user.following),
        "followers_count": len(user.followers),
        "created_at": user.created_at.strftime("%Y-%m-%d %H:%M")
    }

@router.put("/me", summary="修改个人资料（包含弹性扩展字段）")
def update_profile(data: UserProfileUpdateSchema, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if data.nickname is not None and data.nickname.strip():
        user.nickname = data.nickname.strip()
    if data.bio is not None:
        user.bio = data.bio
    if data.avatar_base64 is not None:
        user.avatar_base64 = data.avatar_base64
    if data.extra_profile is not None:
        curr = user.extra_profile or {}
        curr.update(data.extra_profile)
        user.extra_profile = curr

    db.commit()
    return {"message": "个人资料更新成功！"}

@router.post("/me/status", summary="切换在线状态 (online / hidden)")
def switch_status(status_str: str = Query(..., regex="^(online|hidden)$"),
                  user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user.online_status = UserOnlineStatus(status_str)
    user.last_active_at = datetime.now(timezone.utc)
    db.commit()
    return {"message": "状态切换成功", "online_status": user.online_status.value}

# 关注与粉丝
@router.post("/users/{target_id}/follow", summary="关注 / 取消关注")
def toggle_follow(target_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.id == target_id:
        raise HTTPException(status_code=400, detail="不能关注自己")

    target = db.query(User).filter(User.id == target_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在")

    if check_block_relation(db, user.id, target_id):
        raise HTTPException(status_code=403, detail="双方存在黑名单关系，无法关注")

    rel = db.query(UserFollow).filter(
        UserFollow.follower_id == user.id,
        UserFollow.following_id == target_id
    ).first()

    if rel:
        db.delete(rel)
        db.commit()
        following = False
    else:
        db.add(UserFollow(follower_id=user.id, following_id=target_id))
        db.commit()
        following = True

    return {"following": following, "followers_count": len(target.followers)}

@router.get("/users/{target_id}/following", summary="关注列表")
def get_following_list(target_id: int, db: Session = Depends(get_db), current_user: Optional[User] = Depends(get_optional_user)):
    follows = db.query(UserFollow).filter(UserFollow.follower_id == target_id).all()
    return [{
        "id": f.following_user.id,
        "username": f.following_user.username,
        "nickname": f.following_user.nickname,
        "avatar": f.following_user.avatar_base64,
        "bio": f.following_user.bio,
        "online_status": f.following_user.get_public_status_for(current_user)
    } for f in follows if f.following_user]

@router.get("/users/{target_id}/followers", summary="粉丝列表")
def get_followers_list(target_id: int, db: Session = Depends(get_db), current_user: Optional[User] = Depends(get_optional_user)):
    follows = db.query(UserFollow).filter(UserFollow.following_id == target_id).all()
    return [{
        "id": f.follower.id,
        "username": f.follower.username,
        "nickname": f.follower.nickname,
        "avatar": f.follower.avatar_base64,
        "bio": f.follower.bio,
        "online_status": f.follower.get_public_status_for(current_user)
    } for f in follows if f.follower]

# 黑名单管理
@router.post("/users/{target_id}/block", summary="加入 / 移出黑名单")
def toggle_block(target_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.id == target_id:
        raise HTTPException(status_code=400, detail="不能拉黑自己")

    target = db.query(User).filter(User.id == target_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="用户不存在")

    exist = db.query(UserBlock).filter(
        UserBlock.blocker_id == user.id,
        UserBlock.blocked_id == target_id
    ).first()

    if exist:
        db.delete(exist)
        db.commit()
        blocked = False
        msg = "已移出黑名单"
    else:
        # 双向取关
        db.query(UserFollow).filter(
            or_(
                and_(UserFollow.follower_id == user.id, UserFollow.following_id == target_id),
                and_(UserFollow.follower_id == target_id, UserFollow.following_id == user.id)
            )
        ).delete(synchronize_session=False)

        db.add(UserBlock(blocker_id=user.id, blocked_id=target_id))
        db.commit()
        blocked = True
        msg = "已加入黑名单，禁止一切互动"

    return {"blocked": blocked, "message": msg}

@router.get("/me/blacklist", summary="查看我的黑名单")
def get_my_blacklist(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    blocks = db.query(UserBlock).filter(UserBlock.blocker_id == user.id).all()
    return [{
        "id": b.blocked_user.id,
        "username": b.blocked_user.username,
        "nickname": b.blocked_user.nickname,
        "avatar": b.blocked_user.avatar_base64,
        "created_at": b.created_at.strftime("%Y-%m-%d %H:%M")
    } for b in blocks if b.blocked_user]

