
from sqlalchemy import Column, Integer, String, create_engine, ForeignKey
from sqlalchemy.orm import sessionmaker, DeclarativeBase


DB_URL = "sqlite:///test.db"

engine = create_engine(DB_URL)
SessionLocal = sessionmaker(bind=engine)
class Base(DeclarativeBase):
    pass

"""
学生成绩登记表，记录每个学生的各科成绩。比如，输入“数学考试”，可以批量写入“学生姓名-数学成绩”，创建数学考试记录。查询即可以输入学生名，列出该学生的各科成绩。我应该如何设计数据模型？
"""

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)

class Score(Base):
    __tablename__ = "scores"

    id = Column(Integer, primary_key=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    subject = Column(String, nullable=False)
    score = Column(Integer, nullable=False)


Base.metadata.create_all(engine)

def main():
    session = SessionLocal()
    try:    
        while(True):
            type = input("请输入操作类型 1.批量添加学生 2.批量添加考试成绩 3.查询学生成绩）: ")
            if type == "1":
                # 批量添加学生
                
                print("输入学号和姓名，用空格或者缩进（制表符）分隔，每行一个学生，输入end结束")
                while True:
                    line = input()
                    if line.lower() == "end" or len(line.split()) != 2:
                        break
                    student_id, name = line.split()
                    student = Student(id=int(student_id), name=name)
                    session.add(student)
                    print(f"已添加学生: {student.name}")
                session.commit()
                print("批量添加学生完成。")
                
            elif type == "2":
                # 批量添加考试成绩
                
                subject = input("请输入科目: ")
                print("输入学号或者姓名、成绩，用空格或者缩进（制表符）分隔，每行一条记录，输入end结束")
                while True:
                    line = input()
                    if line.lower() == "end" or len(line.split()) != 2:
                        break
                    student_id_or_name, score = line.split()
                    if student_id_or_name.isdigit():
                        student = session.query(Student).filter(Student.id == int(student_id_or_name)).first()
                    else:
                        student = session.query(Student).filter(Student.name == student_id_or_name).first()
                    if student:
                        score_record = Score(student_id=student.id, subject=subject, score=int(score))
                        session.add(score_record)
                    else:
                        print("unknown student")
                session.commit()
                print("批量添加考试成绩完成。")
                
            elif type == "3":
                # 查询学生成绩
                session = SessionLocal()
                student_id_or_name = input("please enter student's name or id")
                if student_id_or_name.isdigit():
                    student = session.query(Student).filter(Student.id == int(student_id_or_name)).first()
                else:
                    student = session.query(Student).filter(Student.name == student_id_or_name).first()
                if student:
                    scores = session.query(Score).filter(Score.student_id == student.id).all()
                    if not scores:
                        print(f"{student.name} 没有成绩记录。")
                    else:
                        print(f"{student.name} 的成绩记录:")
                        for score in scores:
                            print(f"{student.name} - {score.subject}: {score.score}")
                else:
                    print("unknown student")
            else:
                print("无效的操作类型，请重新输入。")
    finally:
        session.close()


if __name__ == "__main__":
    main()