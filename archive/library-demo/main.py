import os
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from database import engine, Base, get_db
from models import Student, Score
from schemas import (
    BatchStudentCreate, RawTextImport,
    BatchScoreCreate, RawScoreImport
)

# 启动时自动建表
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="学生成绩登记管理系统 (API 服务端)",
    description="从 demo1.py 控制台脚本改造而来的现代化 Web 服务",
    version="1.0.0"
)

# 挂载静态文件目录 (提供 Web 界面)
STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")
os.makedirs(STATIC_DIR, exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

@app.get("/")
def read_root():
    """访问根路径直接打开管理网页"""
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

# ==========================================
# 1. 学生管理相关 API (对应 demo1 操作类型 1)
# ==========================================
@app.post("/api/students/batch-text", summary="批量添加学生 (文本多行粘贴，格式：学号 姓名)")
def batch_create_students_text(data: RawTextImport, db: Session = Depends(get_db)):
    """对应 demo1 中操作类型 1: 逐行读取输入并写入数据库"""
    lines = [l.strip() for l in data.text.strip().split("\n") if l.strip()]
    if not lines:
        raise HTTPException(status_code=400, detail="提交的文本内容为空")

    added = 0
    updated = 0
    errors = []

    for line in lines:
        parts = line.split()
        if len(parts) != 2:
            errors.append(f"格式错误行: '{line}' (需用空格分隔学号与姓名)")
            continue
        s_id_str, name = parts
        if not s_id_str.isdigit():
            errors.append(f"学号必须为纯数字: '{line}'")
            continue

        s_id = int(s_id_str)
        student = db.query(Student).filter(Student.id == s_id).first()
        if student:
            student.name = name.strip()
            updated += 1
        else:
            db.add(Student(id=s_id, name=name.strip()))
            added += 1

    db.commit()
    return {
        "message": f"录入完成：新增 {added} 人，更新 {updated} 人",
        "added_count": added,
        "updated_count": updated,
        "errors": errors
    }

@app.get("/api/students", summary="获取所有学生列表 (附带总分与平均分统计)")
def list_students(db: Session = Depends(get_db)):
    students = db.query(Student).order_by(Student.id).all()
    res = []
    for s in students:
        total = sum(sc.score for sc in s.scores)
        count = len(s.scores)
        avg = round(total / count, 1) if count > 0 else 0.0
        res.append({
            "id": s.id,
            "student_id": str(s.id),
            "name": s.name,
            "scores_count": count,
            "total_score": round(total, 1),
            "average_score": avg,
            "scores": [{"id": sc.id, "subject": sc.subject, "score": sc.score} for sc in s.scores]
        })
    return res

@app.delete("/api/students/{student_id}", summary="删除指定学生及名下所有成绩")
def delete_student(student_id: int, db: Session = Depends(get_db)):
    s = db.query(Student).filter(Student.id == student_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="学生不存在")
    db.delete(s)
    db.commit()
    return {"message": f"学生【{s.name}】及其成绩记录已删除"}

# ==========================================
# 2. 成绩录入相关 API (对应 demo1 操作类型 2)
# ==========================================
@app.post("/api/scores/batch-text", summary="批量录入指定科目成绩 (文本粘贴格式：学号/姓名 成绩)")
def batch_create_scores_text(data: RawScoreImport, db: Session = Depends(get_db)):
    """对应 demo1 中操作类型 2: 输入科目后，逐行读取 学号或姓名 成绩"""
    subject = data.subject.strip()
    if not subject:
        raise HTTPException(status_code=400, detail="考试科目不能为空")

    lines = [l.strip() for l in data.text.strip().split("\n") if l.strip()]
    if not lines:
        raise HTTPException(status_code=400, detail="成绩列表文本为空")

    success_records = []
    unmatched = []

    for line in lines:
        parts = line.split()
        if len(parts) != 2:
            unmatched.append(f"格式错误行: '{line}'")
            continue
        id_or_name, score_str = parts
        try:
            score_val = float(score_str)
            # 如果是整数，格式化为更整洁的整数显示
            if score_val.is_integer():
                score_val = int(score_val)
        except ValueError:
            unmatched.append(f"成绩不是合法的数字: '{line}'")
            continue

        # 匹配学生：支持学号或姓名检索
        if id_or_name.isdigit():
            student = db.query(Student).filter(Student.id == int(id_or_name)).first()
        else:
            student = db.query(Student).filter(Student.name == id_or_name).first()

        if student:
            # 检查是否已录入过该科目，已录入则更新成绩，未录入则新建
            existing_score = db.query(Score).filter(Score.student_id == student.id, Score.subject == subject).first()
            if existing_score:
                existing_score.score = score_val
            else:
                db.add(Score(student_id=student.id, subject=subject, score=score_val))
            success_records.append({"student_id": student.id, "name": student.name, "score": score_val})
        else:
            unmatched.append(f"未找到学生: '{id_or_name}'")

    db.commit()
    return {
        "message": f"科目【{subject}】成绩录入完成，成功录入/更新 {len(success_records)} 条",
        "subject": subject,
        "success_count": len(success_records),
        "failed_count": len(unmatched),
        "errors": unmatched
    }

# ==========================================
# 3. 成绩查询相关 API (对应 demo1 操作类型 3)
# ==========================================
@app.get("/api/students/query", summary="根据学号或姓名查询个人成绩单")
def query_scores(keyword: str = Query(..., description="输入学号或姓名"), db: Session = Depends(get_db)):
    """对应 demo1 中操作类型 3: 输入学生学号或姓名，查出该学生各科成绩"""
    kw = keyword.strip()
    if not kw:
        raise HTTPException(status_code=400, detail="请输入查询关键词")

    if kw.isdigit():
        student = db.query(Student).filter(Student.id == int(kw)).first()
    else:
        student = db.query(Student).filter(Student.name == kw).first()

    if not student:
        raise HTTPException(status_code=404, detail=f"未找到该学生：'{kw}'，请检查学号或姓名")

    total = sum(sc.score for sc in student.scores)
    count = len(student.scores)
    avg = round(total / count, 1) if count > 0 else 0.0

    return {
        "id": student.id,
        "student_id": str(student.id),
        "name": student.name,
        "total_subjects": count,
        "scores": [{"id": sc.id, "subject": sc.subject, "score": sc.score} for sc in student.scores],
        "total_score": round(total, 1),
        "average_score": avg
    }
