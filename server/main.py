import os
from datetime import datetime, timedelta
from typing import Optional, List
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import declarative_base, sessionmaker, Session, relationship
import bcrypt
from jose import JWTError, jwt

# ==========================================
# 1. 数据库配置 (Database)
# ==========================================
# 数据文件存放在 data 目录下，便于通过 Docker Volume 持久化存储
os.makedirs("data", exist_ok=True)
SQLALCHEMY_DATABASE_URL = "sqlite:///./data/campus_forum.db"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ==========================================
# 2. 数据表模型定义 (Models)
# ==========================================
class DBUser(Base):
    """用户表：存储账号信息"""
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(128), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class DBPost(Base):
    """帖子表：存储发布的论坛内容"""
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # 关联
    author = relationship("DBUser")
    likes = relationship("DBLike", back_populates="post", cascade="all, delete-orphan")

class DBLike(Base):
    """点赞表：记录谁给哪个帖子点了赞（避免重复点赞）"""
    __tablename__ = "likes"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    post_id = Column(Integer, ForeignKey("posts.id"), nullable=False)

    __table_args__ = (UniqueConstraint('user_id', 'post_id', name='_user_post_uc'),)
    post = relationship("DBPost", back_populates="likes")

# 自动在 SQLite 中创建所有表
Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# ==========================================
# 3. 密码加密与 Token 鉴权 (Security)
# ==========================================
SECRET_KEY = "campus-forum-secret-key-change-in-production"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # 令牌有效期 24 小时

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/login", auto_error=False)

def verify_password(plain_password: str, hashed_password: str) -> bool:
    """验证明文密码与哈希密码是否匹配"""
    try:
        return bcrypt.checkpw(plain_password.encode('utf-8'), hashed_password.encode('utf-8'))
    except Exception:
        return False

def get_password_hash(password: str) -> str:
    """对密码进行加盐哈希加密"""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode('utf-8'), salt).decode('utf-8')

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """从请求头提取当前登录用户，未登录抛出401"""
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="请先登录")
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效凭据")
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="登录凭证已失效")
    
    user = db.query(DBUser).filter(DBUser.username == username).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户不存在")
    return user

def get_optional_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
    """非强制登录：如果带了 Token 就解析用户，没带就返回 None（用于查看帖子时判断是否已点赞）"""
    if not token:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if not username:
            return None
        return db.query(DBUser).filter(DBUser.username == username).first()
    except JWTError:
        return None

# ==========================================
# 4. 请求与响应数据结构 (Schemas)
# ==========================================
class UserRegister(BaseModel):
    username: str
    password: str

class PostCreate(BaseModel):
    title: str
    content: str

class PostOut(BaseModel):
    id: int
    title: str
    content: str
    author_name: str
    created_at: str
    likes_count: int
    has_liked: bool

# ==========================================
# 5. API 路由与接口 (API Endpoints)
# ==========================================
app = FastAPI(title="Campus Forum API", description="简易校园论坛后端服务")

@app.post("/api/register", summary="用户注册")
def register(user_data: UserRegister, db: Session = Depends(get_db)):
    if len(user_data.username.strip()) < 2:
        raise HTTPException(status_code=400, detail="用户名至少需要2个字符")
    if len(user_data.password) < 4:
        raise HTTPException(status_code=400, detail="密码长度至少需要4位")
    
    existing = db.query(DBUser).filter(DBUser.username == user_data.username.strip()).first()
    if existing:
        raise HTTPException(status_code=400, detail="用户名已被注册，请换一个试试")
    
    new_user = DBUser(
        username=user_data.username.strip(),
        hashed_password=get_password_hash(user_data.password)
    )
    db.add(new_user)
    db.commit()
    return {"message": "注册成功！现在可以去登录了"}

@app.post("/api/login", summary="用户登录")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(DBUser).filter(DBUser.username == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="用户名或密码错误")
    
    access_token = create_access_token(data={"sub": user.username})
    return {"access_token": access_token, "token_type": "bearer", "username": user.username}

@app.get("/api/me", summary="获取当前登录用户信息")
def get_me(current_user: DBUser = Depends(get_current_user)):
    return {"id": current_user.id, "username": current_user.username}

@app.get("/api/posts", summary="获取所有帖子列表", response_model=List[PostOut])
def get_posts(db: Session = Depends(get_db), current_user: Optional[DBUser] = Depends(get_optional_current_user)):
    posts = db.query(DBPost).order_by(DBPost.created_at.desc()).all()
    result = []
    
    current_user_liked_post_ids = set()
    if current_user:
        likes = db.query(DBLike.post_id).filter(DBLike.user_id == current_user.id).all()
        current_user_liked_post_ids = {like[0] for like in likes}
        
    for p in posts:
        likes_count = db.query(DBLike).filter(DBLike.post_id == p.id).count()
        result.append(PostOut(
            id=p.id,
            title=p.title,
            content=p.content,
            author_name=p.author.username if p.author else "匿名",
            created_at=p.created_at.strftime("%Y-%m-%d %H:%M"),
            likes_count=likes_count,
            has_liked=p.id in current_user_liked_post_ids
        ))
    return result

@app.post("/api/posts", summary="发布新帖子")
def create_post(post_data: PostCreate, db: Session = Depends(get_db), current_user: DBUser = Depends(get_current_user)):
    if not post_data.title.strip() or not post_data.content.strip():
        raise HTTPException(status_code=400, detail="标题和内容不能为空")
    
    post = DBPost(
        title=post_data.title.strip(),
        content=post_data.content.strip(),
        author_id=current_user.id
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return {"message": "发布成功！", "post_id": post.id}

@app.post("/api/posts/{post_id}/like", summary="点赞或取消点赞")
def toggle_like(post_id: int, db: Session = Depends(get_db), current_user: DBUser = Depends(get_current_user)):
    post = db.query(DBPost).filter(DBPost.id == post_id).first()
    if not post:
        raise HTTPException(status_code=404, detail="帖子不存在")
    
    existing_like = db.query(DBLike).filter(DBLike.user_id == current_user.id, DBLike.post_id == post_id).first()
    if existing_like:
        # 已点过赞，则取消点赞
        db.delete(existing_like)
        db.commit()
        liked = False
    else:
        # 没点过赞，则增加点赞记录
        new_like = DBLike(user_id=current_user.id, post_id=post_id)
        db.add(new_like)
        db.commit()
        liked = True

    likes_count = db.query(DBLike).filter(DBLike.post_id == post_id).count()
    return {"liked": liked, "likes_count": likes_count}

# ==========================================
# 6. 挂载前端网页 (静态资源)
# ==========================================
os.makedirs("static", exist_ok=True)
app.mount("/", StaticFiles(directory="static", html=True), name="static")

