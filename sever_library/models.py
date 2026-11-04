from sqlalchemy import Column, Integer, Float, String, ForeignKey
from sqlalchemy.orm import relationship
from database import Base

class Student(Base):
    """学生数据模型"""
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)      # 学号 (如 20240101)
    name = Column(String(50), nullable=False, index=True)   # 姓名

    # 一对多关系：一个学生有多门科目的成绩 (级联删除)
    scores = relationship("Score", back_populates="student", cascade="all, delete-orphan")

class Score(Base):
    """考试成绩数据模型"""
    __tablename__ = "scores"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True) # 自增成绩ID
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, index=True) # 关联的学生学号
    subject = Column(String(50), nullable=False, index=True) # 考试科目 (如 "高等数学", "大学英语")
    score = Column(Float, nullable=False)                    # 成绩分数 (支持小数与整数)

    # 关联回学生模型
    student = relationship("Student", back_populates="scores")
