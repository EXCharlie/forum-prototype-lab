"""
============================================================
SQLAlchemy ORM 极简入门案例 (仿 SwiftData 风格)
============================================================
运行方式：
    python3 demo.py
功能涵盖：
    1. 配置与连接 (Engine & Session)
    2. 定义模型 (Model / Table)
    3. 增 (Insert / Create)
    4. 查 (Query / Read)
    5. 改 (Update)
    6. 删 (Delete)
============================================================
"""

from sqlalchemy import create_engine, Column, Integer, String, ForeignKey
from sqlalchemy.orm import DeclarativeBase, sessionmaker, relationship

# ----------------------------------------------------------
# 步骤 1：初始化连接与“会话窗口”
# ----------------------------------------------------------
# 这里使用本地生成的 test_school.db 文件，也可以写 "sqlite:///:memory:"（纯内存模式）
DB_URL = "sqlite:///test_school.db"

# 创建引擎（底层通信管道）
engine = create_engine(DB_URL, echo=False) # echo=True 可以打印出底层翻译的纯 SQL 语句，初学建议看看

# 创建会话工厂（相当于 SwiftData 的 ModelContext 工厂）
SessionLocal = sessionmaker(bind=engine)

# 模型祖先基类（相当于 SwiftData 中的 @Model 标记）
class Base(DeclarativeBase):
    pass


# ----------------------------------------------------------
# 步骤 2：定义数据模型 (相当于 SwiftData 的 @Model class)
# ----------------------------------------------------------
class Student(Base):
    """学生表：相当于 SwiftData 的 @Model class Student"""
    __tablename__ = "students"

    id = Column(Integer, primary_key=True)         # 自增主键 ID
    name = Column(String(50), nullable=False)      # 姓名，必填
    age = Column(Integer, default=18)              # 年龄，默认 18

    # 一对多关系：一个学生可以借多本书 (相当于 SwiftData 的 @Relationship)
    books = relationship("Book", back_populates="student", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<学生: {self.name}, 年龄: {self.age}岁>"


class Book(Base):
    """借书记录表：相当于 SwiftData 的 @Model class Book"""
    __tablename__ = "books"

    id = Column(Integer, primary_key=True)
    title = Column(String(100), nullable=False)
    # 外键：记录这本书属于哪个学生
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)

    # 反向关联回学生对象
    student = relationship("Student", back_populates="books")

    def __repr__(self):
        return f"<图书: 《{self.title}》>"


# ----------------------------------------------------------
# 步骤 3：自动在 SQLite 数据库里生成真实的物理表
# ----------------------------------------------------------
Base.metadata.create_all()


# ----------------------------------------------------------
# 步骤 4：实战演练（增、查、改、删）
# ----------------------------------------------------------
def main():
    print("=" * 50)
    print("🚀 SQLAlchemy ORM 实战演示开始！")
    print("=" * 50)

    # 打开一个操作会话（相当于 SwiftData 的 context = ModelContext(container)）
    db = SessionLocal()

    try:
        # ------------------------------------------------------
        # 1. 增 (Create / Insert)
        # ------------------------------------------------------
        print("\n【1. 增加数据】")
        # 创建学生对象
        alice = Student(name="Alice", age=20)
        bob = Student(name="Bob", age=22)

        # 直接给 Alice 绑定两本书（ORM 会自动处理外键关联！）
        alice.books = [
            Book(title="SwiftUI从入门到精通"),
            Book(title="Python与Docker极简指南")
        ]

        # 相当于 SwiftData 的 context.insert(alice)
        db.add_all([alice, bob])
        
        # 提交保存到硬盘！
        db.commit()
        print(f"✅ 成功插入学生: {alice.name} (自动分配ID: {alice.id})")
        print(f"✅ 成功插入学生: {bob.name} (自动分配ID: {bob.id})")
        print(f"📚 Alice 借阅的书籍: {alice.books}")

        # ------------------------------------------------------
        # 2. 查 (Read / Query)
        # ------------------------------------------------------
        print("\n【2. 查询数据】")
        # 查所有人 (相当于 SwiftData 的 FetchDescriptor<Student>())
        all_students = db.query(Student).all()
        print("📋 当前所有学生列表:", all_students)

        # 条件过滤 (相当于 SwiftData 的 #Predicate<Student> { $0.name == "Alice" })
        found_alice = db.query(Student).filter(Student.name == "Alice").first()
        print("🔍 按名字精准查找:", found_alice)

        # 跨表关联查询：Alice 借的书有哪些？直接像点语法属性一样访问！
        print("🔍 Alice 借的所有书:")
        for book in found_alice.books:
            print(f"   - {book.title}")

        # ------------------------------------------------------
        # 3. 改 (Update)
        # ------------------------------------------------------
        print("\n【3. 修改数据】")
        # 直接修改 Python 对象的属性，然后 commit 即可！
        bob.age = 23
        db.commit() # SQLAlchemy 会自动发现属性变了，并生成 UPDATE 语句
        print(f"✏️ Bob 过生日了，修改后的年龄: {bob.age}")

        # ------------------------------------------------------
        # 4. 删 (Delete)
        # ------------------------------------------------------
        print("\n【4. 删除数据】")
        print("🗑️ 准备删除 Bob...")
        # 相当于 SwiftData 的 context.delete(bob)
        db.delete(bob)
        db.commit()

        # 重新验证
        remaining_students = db.query(Student).all()
        print("📋 删除后剩下的学生列表:", remaining_students)

    finally:
        # 无论发生什么，操作完毕后记得关闭会话
        db.close()

    print("\n" + "=" * 50)
    print("🎉 恭喜！你已经完整体验了 SQLAlchemy 的全部核心操作！")
    print("=" * 50)


if __name__ == "__main__":
    main()

