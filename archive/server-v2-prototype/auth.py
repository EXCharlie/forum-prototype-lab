from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_
import bcrypt
from jose import JWTError, jwt

from database import get_db
from models import User, UserBlock, UserOnlineStatus

SECRET_KEY = "campus-forum-v2-super-secret-key-change-prod"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7  # 7天

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login", auto_error=False)

def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode('utf-8'), hashed.encode('utf-8'))
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> User:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="请先登录")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if not username:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效凭据")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="登录凭据已过期")

    user = db.query(User).filter(User.username == username).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在")
    
    # 捎带心跳更新 (Piggybacking) + 节流保护：
    # 仅当距离上次更新超过 20 秒时才执行写库操作，消除高频查询时的无谓磁盘 I/O 开销
    now = datetime.now(timezone.utc)
    last_act = user.last_active_at
    if last_act:
        if last_act.tzinfo is None:
            last_act = last_act.replace(tzinfo=timezone.utc)
        if (now - last_act).total_seconds() > 20:
            user.last_active_at = now
            if user.online_status == UserOnlineStatus.OFFLINE:
                user.online_status = UserOnlineStatus.ONLINE
            db.commit()
    else:
        user.last_active_at = now
        db.commit()

    return user

def get_optional_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)) -> Optional[User]:
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if not username:
            return None
        return db.query(User).filter(User.username == username).first()
    except Exception:
        return None

def check_block_relation(db: Session, user_a_id: int, user_b_id: int) -> bool:
    """检查双方是否存在拉黑关系（任何一方拉黑了对方）"""
    if user_a_id == user_b_id:
        return False
    return db.query(UserBlock).filter(
        or_(
            and_(UserBlock.blocker_id == user_a_id, UserBlock.blocked_id == user_b_id),
            and_(UserBlock.blocker_id == user_b_id, UserBlock.blocked_id == user_a_id)
        )
    ).first() is not None

