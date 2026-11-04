from typing import List, Optional
from pydantic import BaseModel, Field

# 批量添加学生入参 (JSON 格式)
class StudentItem(BaseModel):
    id: int = Field(..., description="学号")
    name: str = Field(..., description="学生姓名")

class BatchStudentCreate(BaseModel):
    students: List[StudentItem] = Field(..., description="学生列表")

# 纯文本多行粘贴添加学生 (模拟控制台体验)
class RawTextImport(BaseModel):
    text: str = Field(..., description="每行一条：学号 姓名")

# 批量录入成绩入参 (JSON 格式)
class ScoreItem(BaseModel):
    student_id_or_name: str = Field(..., description="学号或姓名")
    score: int = Field(..., ge=0, le=1000, description="成绩分数")

class BatchScoreCreate(BaseModel):
    subject: str = Field(..., description="考试科目")
    records: List[ScoreItem] = Field(..., description="成绩列表")

# 纯文本多行粘贴录入成绩 (模拟控制台体验)
class RawScoreImport(BaseModel):
    subject: str = Field(..., description="考试科目")
    text: str = Field(..., description="每行一条：学号或姓名 成绩")

# 响应模型
class ScoreRecordOut(BaseModel):
    id: int
    subject: str
    score: int

class StudentSummaryOut(BaseModel):
    id: int
    name: str
    scores_count: int
    total_score: int
    average_score: float
    scores: List[ScoreRecordOut]

