# SQLAlchemy ORM 快速入门与模型参数完全手册

本目录为你准备了一个独立的、零配置的 SQLAlchemy ORM 练习案例，让你脱离复杂的 Web 服务器逻辑，**纯粹体验数据库的增删改查**。

---

## 🚀 如何运行这个案例？

进入本目录后，直接运行 Python 脚本：

```bash
cd "/Users/charlie/Desktop/HongYan Project/Test1/SQLAlchemyTest"
python3 demo.py
```

> **提示**：如果提示找不到 sqlalchemy，只要用 pip 安装一下即可：
> `pip3 install sqlalchemy`

运行后，同级目录下会自动生成一个 `test_school.db` 真实的 SQLite 数据库文件。

---

## 💡 代码核心对照表 (与 SwiftData)

| 步骤 | 代码片段 | 对应 SwiftData 概念 |
| :--- | :--- | :--- |
| **定义表** | `class Student(Base):` | `@Model class Student` |
| **关联关系** | `books = relationship("Book", ...)` | `@Relationship var books: [Book]` |
| **创建表** | `Base.metadata.create_all(bind=engine)` | 自动迁移模式 |
| **增 (Insert)** | `db.add(alice)` + `db.commit()` | `context.insert(alice)` + `try context.save()` |
| **查 (Query)** | `db.query(Student).filter(...).first()` | `FetchDescriptor` + `#Predicate` |
| **改 (Update)** | `bob.age = 23` + `db.commit()` | 修改属性 + `try context.save()` |
| **删 (Delete)** | `db.delete(bob)` + `db.commit()` | `context.delete(bob)` + `try context.save()` |

---

## 📘 数据模型参数完全指南 (Model Parameters Reference)

在定义数据模型时，主要涉及三个核心组件：`Column`（数据列）、`ForeignKey`（外键）和 `relationship`（关联关系）。以下是它们的详细参数与默认值：

### 1. `Column(...)` 字段定义函数

语法格式：
```python
Column([name], type_, *args, **kwargs)
```

#### (1) 必填参数 (Required)
- **`type_` (数据类型)**：必须指定该列存储的数据类型。
  - `Integer`：整数类型（作为主键时通常默认自增）。
  - `String(长度)`：变长字符串，如 `String(50)`。
  - `Text`：长文本（无长度上限，适合文章、博客内容）。
  - `Boolean`：布尔值（`True` / `False`）。
  - `DateTime`：日期时间类型，通常配合 `default=datetime.utcnow`。
  - `Float` / `Numeric`：浮点数或高精度小数（适合金额）。

#### (2) 常用可选参数及默认值 (Optional & Defaults)

| 参数名 | 默认值 | 类型 | 功能说明与举例 |
| :--- | :--- | :--- | :--- |
| **`primary_key`** | `False` | `bool` | **是否为主键**。如果为 `True`，数据库会将此字段作为唯一标识行。若字段是 `Integer` 且为主键，默认会自动自增（1, 2, 3...）。 |
| **`nullable`** | `True` | `bool` | **是否允许为空 (NULL)**。<br>• `nullable=False` 表示必填项，不给值直接报错。<br>• 主键字段自动等价于 `nullable=False`。 |
| **`default`** | `None` | 常量 / 函数 | **Python 端的默认值**。<br>• 静态值：如 `default=18`、`default="未命名"`。<br>• 动态函数：如 `default=datetime.utcnow`（注意**不要加括号**，传入函数本身，插入时动态调用）。 |
| **`server_default`** | `None` | `str` / `FetchedValue` | **数据库底层的默认值**。直接在生成的 SQL DDL 中写入 `DEFAULT`，通常用在需要数据库内核负责生成的场景（如 `server_default="0"`）。 |
| **`unique`** | `False` | `bool` | **是否唯一**。设为 `True` 时，底层会自动为该列创建唯一索引，不允许出现重复值（如用户名、手机号、邮箱）。 |
| **`index`** | `False` | `bool` | **是否建立查询索引**。设为 `True` 会加快该字段的 `WHERE` 条件搜索速度，适合搜索高频字段。 |
| **`autoincrement`** | `"auto"` | `bool` / `"auto"` | **是否自增**。默认 `"auto"` 会在整型主键上自动启用。一般无需手动干预。 |
| **`name`** | 属性名 | `str` | 列在数据库里的真实名字。默认就是你写的变量名，如 `name = Column(...)` 则列名叫 `name`；如果想在数据库叫 `user_name`，写成 `name = Column("user_name", String)`。 |

---

### 2. `ForeignKey(...)` 外键关联定义

用来与另一张表的主键绑定，保证数据引用完整性。

```python
student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
```

| 参数名 | 必填/默认 | 说明 |
| :--- | :--- | :--- |
| **`target` (第一个参数)** | **必填** | 目标表的字段，格式必须是：`"表名.字段名"`（注意是 `__tablename__` 不是 Python 类名）。例如 `"students.id"`。 |
| **`ondelete`** | 可选 (`None`) | 数据库底层的级联删除策略：<br>• `"CASCADE"`：父表记录被删除时，子表关联记录自动连带删除。<br>• `"SET NULL"`：父表记录删除时，子表外键自动置空（需配合 `nullable=True`）。<br>• `"RESTRICT"`：有子表引用时，禁止删除父表记录。 |

---

### 3. `relationship(...)` 对象关联映射

用于在面向对象层面将两个模型串联起来，让你能像访问属性一样直接遍历关联对象（例如 `alice.books` 或 `book.student`）。

```python
books = relationship("Book", back_populates="student", cascade="all, delete-orphan")
```

| 参数名 | 必填/默认 | 功能说明与举例 |
| :--- | :--- | :--- |
| **`argument` (首参)** | **必填** | 关联的目标类名。推荐传入字符串（如 `"Book"`），可以避免 Python 类先后定义的循环引用问题。 |
| **`back_populates`** | 可选 (`None`) | **双向绑定的反向属性名**（现代 SQLAlchemy 最推崇的标准写法）。在两端模型中互指对方的属性名，两边的变动会自动双向同步。 |
| **`cascade`** | `"save-update, merge"` | **Python ORM 层的级联操作策略**（级联保存与删除）。<br>• 常用值：`"all, delete-orphan"`。<br>• 含义：当从学生的 `books` 列表中移出一本书，或者删除了这个学生时，被孤立的书会自动从数据库中彻底删除，绝不留幽灵脏数据。 |
| **`uselist`** | `True` (多) / `False` (一) | **是否以列表形式承载**。<br>• 默认为 `True`（一对多关系，访问返回的是 `[Book, Book]` 列表）。<br>• 若是一对一关系（One-to-One），显式设置 `uselist=False`，访问时直接是单个对象而不是列表。 |
| **`lazy`** | `"select"` | **关联数据的加载时机策略**：<br>• `"select"`（默认）：懒加载（Lazy Load），只有当你真正调用 `.books` 时才临时发一条 SQL 查询。<br>• `"joined"`：贪婪预加载（Eager Load），查询学生时立刻用 `LEFT JOIN` 一次性把图书全查出来，避免 N+1 查询性能问题。 |
| **`order_by`** | 可选 (`False`) | 获取关联列表时的默认排序字段。例如 `order_by="Book.id.desc()"`。 |

---

## 🔍 想看看底层的 SQL 是怎么写的？

把 `demo.py` 第 23 行的 `echo=False` 改为 `echo=True`：
```python
engine = create_engine(DB_URL, echo=True)
```
重新运行后，控制台会把 SQLAlchemy 在幕后为你翻译的全部原生 SQL 语句（`CREATE TABLE`, `INSERT INTO`, `SELECT` 等）实时打印出来！
