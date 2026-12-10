
2026/10/31
利用docker，协助我搭建完成一套简单的校园论坛系统，支持发布，点赞，注册等功能。
#### 知识点：如何创建docker容器？
编写一个docker compose配置文件“docker-compose.yml”，然后在terminal直接build，相比一行一行运行docker指令，简化过程，主要是：对于后期部署多个容器十分方便。相当于containers manager。
而对于每一个container的building，需要单独写一个“Dockerfile”来告诉这个容器里面有什么，比如系统镜像,环境变量设置，安装dependence。应该是针对于在新建的这个container中运行的命令。
当我们编写完这两个文件后，就可以运行命令：
```
docker compose up -d --build   修改了源代码，重新build一个image后启动container。
docker compose up -d           没有修改源代码，直接启动container。
docker compose down            安全停止并卸载容器（数据不会丢）；镜像、你挂载的 data 文件默认不动。
docker compose stop             仅停止容器
docker compose restart          重启，没有修改源代码，服务器卡住了
参数-d作用是detach，后台运行，也就是关闭当前terminal后不会stop
```
***
2026/11/2
写一个简单的“学生与借书记录”python案例，让我了解一下怎么使用SQLAlchemy ORM
#### 知识点：如何使用 SQLAlchemy 定义和交互数据库？
使用SQLAlchemy这个py package。（大致分为SQLAlchemy ORM、SQLAlchemy Core。ORM底层仍调用的是core。）
无需学习SQL语言，可以帮助我们通过熟悉的 面向对象语言 直接管理数据库（数据持久化），有点类似Swift data。即，ORM（Object-Relational Mapping，对象关系映射）
***
通过SQLAlchemy ORM，我们可以用直观简单的编程语言实现复杂的数据库管理。
1. 配置与连接 (Engine & Session)
创建实例：
**engine**
规定常量：
**DB_URL**, **SessionLocal**（处理每一次请求）, **Base**(为后续定义模型提供父类继承)



2. 定义模型 (Model / Table)
使用**class class_name(Base)**:定义，
“**_\_tablename__**”为必填参数，表示在底层数据库保存的名称。
“**def __repr__(self)**:”类似CustomStringConvertible，返回string，方便调试。
数据模型参数：Column，ForeignKey，relationship。

3. 增 (Insert / Create)
4. 查 (Query / Read)
5. 改 (Update)
6. 删 (Delete)
>   tips：建table顺序，防止编译器报错。
    1. 先定义 Base
    2. 再定义所有继承 Base 的模型（Student、Book……）
    3. 最后才调用 `Base.metadata.create_all(bind=engine)`


>tips：注意区分instance和class
    ```python
    # 返回class
    SessionLocal = sessionmaker(bind=engine)
    # 返回instance
    db = sessionmaker(bind=engine)()
    # 等价于
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    ```
    每一次会话都要“db = SessionLocal()”创建一个instance。使用db的方法进行以下操作。操作完成后需要db.commit()提交生效，所有程序结束后务必清理资源防止泄漏内存：db.close()

>    tips：`rollback()`的使用
    事务还没提交，数据库还没真正写入，才可以回滚；一旦 `commit()` 成功提交，事务就结束了，`rollback()` 就没法撤销这次改动了。


>   tips：def main():
    ```py
    def main():
    <codes>
    if __name__ == "__main__":
        main()
    ```
    作用：如果别的文件 import demo 导入这个脚本当模块，main 里面代码不会自动跑。

***

2026/11/4
怎么从简单的“学生与借书记录”python脚本到Web服务器搭建？
case:sever_library
***
由原本的demo1.py拆分成的承担不同角色的py文件。
1. database.py
相当于原demo1.py中的配置与链接
2. models.py
相当于原demo1.py中的模型定义，同时新增了relationship双向外键级联关系。
```py
# 增加 cascade="all, delete-orphan"，如果删除了学生，自动连带清理其名下全部成绩记录
scores = relationship("Score", back_populates="student", cascade="all, delete-orphan")
```
3. schemas.py
Web新增，主要用来转换 前端发来的JSON请求 和 后端使用的结构变量。
>   tips:
>   ```py
>   from pydantic import BaseModel, Field
>   ```    
>    `BaseModel` 负责：
    解析：前端发来的 JSON → Python 对象，同时**自动校验数据**（类型、范围、是否必填）
    导出：Python 对象 → 字典 / JSON，返回给前端
    `Field`负责：
    给字段加额外规则、描述、默认值、长度限制、注释。

4. main.py
新增，FastAPI 核心路由、业务接口与静态网页挂载
***
#### 知识点：FastAPI
FastAPI 是一个专为构建现代 Web API（后端服务）而生的 Python 高性能框架。
功能：路由分配系统（@app.get / @app.post ），数据格式校验（Pydantic），Swagger 自动文档（根据代码自动生成API文档），依赖注入（减少模版代码）

> tips:依赖注入case
> ```python
> @app.get("/api/students")
> def list_students():
>         db = SessionLocal()  # 1. 自己拿连接
>     try:
>             students = db.query(Student).all()
>     return students
>     finally:
>             db.close()       # 2. 必须记住手动关！万一写漏了，数据库就爆了！
> ```
> 有了 Depends(get_db)依赖注入
> ```python
> @app.get("/api/students")
> def list_students(db: Session = Depends(get_db)):
> # 拿到 db 直接用！打开连接、关闭连接全被 FastAPI 在背后包办了
> return db.query(Student).all()
> ```


#### 知识点：HTTP请求/响应

现代互联网规范（RESTful 架构）
GET    /api/students/101  👉 获取 101 号学生
POST   /api/students      👉 新增 一个学生
PUT    /api/students/101  👉 修改 101 号学生
DELETE /api/students/101  👉 删除 101 号学生

***
是否有必要考虑使用vue3完整前端工程？
首先，使用完整前端工程vite+vue3的主要优势在于"解决了手写html随着业务变多，编写的复杂程度随之上升的问题"，**开发大型复杂界面时极其省心**。但是，随之而来的，需要学习完整的工具链使用和vue3的语言，并且部署调试较为复杂。（因为多一套完整的工具链）
因此，目前的static部署是最佳选择。




***
2026/12/1
case:server_new
Combining all of the knowlegde above, try to build a campus forum website, uisng FAST api to mount the root of the website and AlchemySQL to manage the storage and Docker to contain the server environment.

###
1. File Classification by Technology
##### FastAPI Layer (Web Framework — the "traffic controller")

##### SQLAlchemy Layer (ORM — the "data translator")

##### Docker Layer (Deployment — the "shipping container")

##### Frontend (not FastAPI/SQL/Docker, but served by FastAPI)

2. How They Work Together — The Request Lifecycle

Startup sequence:

code
 
docker compose up
  → Dockerfile builds image (Python 3.11 + pip install)
  → uvicorn imports main.py
  → main.py calls Base.metadata.create_all(engine)   ← SQLAlchemy scans models.py, CREATEs tables in SQLite
  → main.py includes the 6 routers                    ← FastAPI now knows all URL endpoints
  → uvicorn serves on 0.0.0.0:8000


A typical request, e.g. "like a post":

Browser — api.js sends POST /api/posts/42/like with Authorization: Bearer <JWT> header.
FastAPI routing — main.py matched the path to routers/posts.py's router (prefix /api/posts).
Dependency injection — FastAPI runs two Depends() functions before your handler:
get_db() (database.py:12): opens a SQLAlchemy session, hands it to the handler, guarantees db.close() afterward.
get_current_user() (auth.py:35): decodes the JWT with python-jose, queries User by the token's sub claim, raises 401 if invalid. It also piggyback-updates last_active_at for online-status (throttled to once per 20s).
Handler logic — the router function uses ORM syntax: db.query(Post).filter(Post.id == 42).first(); SQLAlchemy translates this into SQL against SQLite.
Models constrain the data — PostLike's UniqueConstraint(user_id, post_id) in models.py:247 prevents double-liking at the schema level; relationship() definitions let the code traverse post.author, post.comments without writing joins.
Response — the dict returned is auto-serialized to JSON; a Notification row is also created, which routers/notifications.py later serves.

Why Depends() is the glue: it's the mechanism that connects all three worlds — HTTP request (FastAPI) → authenticated user (auth.py + JWT) → database session (SQLAlchemy) — injected into every handler without boilerplate.
