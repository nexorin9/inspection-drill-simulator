"""
数据模型 - 定义检查项目、问题类型、科室等核心数据结构
"""
from enum import Enum
from dataclasses import dataclass, field
from typing import List, Optional, Dict, Any
from datetime import datetime


class QuestionType(Enum):
    """问题类型枚举"""
    PROFESSIONAL_KNOWLEDGE = "专业知识"      # 专业知识类
    SYSTEM_PROCESS = "制度流程"            # 制度流程类
    EMERGENCY_HANDLING = "应急处理"        # 应急处理类
    INFORMED_CONSENT = "知情告知"          # 知情告知类


class InspectionCategory(Enum):
    """检查类别枚举"""
    MEDICAL_QUALITY = "医疗质量"           # 医疗质量
    NURSING_MANAGEMENT = "护理管理"         # 护理管理
    PHARMACY_MANAGEMENT = "药事管理"         # 药事管理
    INFECTION_CONTROL = "院感防控"           # 院感防控
    CLINICAL_PATHWAY = "临床路径"           # 临床路径
    MEDICAL_RECORD = "病案管理"             # 病案管理


class DepartmentType(Enum):
    """科室类型枚举"""
    INTERNAL_MEDICINE = "内科"              # 内科
    SURGERY = "外科"                        # 外科
    EMERGENCY = "急诊科"                    # 急诊科
    ICU = "重症医学科"                      # 重症医学科
    PEDIATRICS = "儿科"                     # 儿科
    OBSTETRICS = "妇产科"                   # 妇产科
    NEUROLOGY = "神经内科"                  # 神经内科
    CARDIOLOGY = "心血管内科"               # 心血管内科
    ONCOLOGY = "肿瘤科"                     # 肿瘤科
    TRADITIONAL_CHINESE = "中医科"          # 中医科
    RADIOLOGY = "放射科"                    # 放射科
    LABORATORY = "检验科"                    # 检验科
    PHARMACY = "药剂科"                      # 药剂科
    NURSING = "护理部"                       # 护理部
    MEDICAL_RECORD = "病案室"               # 病案室
    QUALITY_CONTROL = "质控办"              # 质控办
    INFECTION_MANAGEMENT = "院感科"          # 院感科


class DifficultyLevel(Enum):
    """难度等级枚举"""
    EASY = "简单"
    MEDIUM = "中等"
    HARD = "困难"


@dataclass
class AnswerPoint:
    """答案要点"""
    content: str                          # 要点内容
    keywords: List[str] = field(default_factory=list)  # 关键词列表
    weight: float = 1.0                    # 权重
    is_mandatory: bool = True             # 是否为必须要点


@dataclass
class ScoringStandard:
    """评分标准"""
    total_score: float = 10.0             # 总分
    pass_score: float = 6.0                # 及格分
    excellent_score: float = 8.5            # 优秀分
    criteria: Dict[str, float] = field(default_factory=dict)  # 分项评分标准


@dataclass
class Question:
    """检查问题模型"""
    id: str                               # 问题ID
    content: str                          # 问题内容
    question_type: QuestionType            # 问题类型
    category: InspectionCategory           # 检查类别
    department_types: List[DepartmentType] # 适用科室类型
    difficulty: DifficultyLevel = DifficultyLevel.MEDIUM  # 难度等级
    answer_points: List[AnswerPoint] = field(default_factory=list)  # 答案要点
    scoring_standard: ScoringStandard = field(default_factory=ScoringStandard)  # 评分标准
    reference_response: Optional[str] = None  # 参考回答
    tips: List[str] = field(default_factory=list)  # 提示语
    related_regulations: List[str] = field(default_factory=list)  # 相关法规/制度
    metadata: Dict[str, Any] = field(default_factory=dict)  # 扩展元数据

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "content": self.content,
            "question_type": self.question_type.value,
            "category": self.category.value,
            "department_types": [d.value for d in self.department_types],
            "difficulty": self.difficulty.value,
            "answer_points": [
                {"content": ap.content, "keywords": ap.keywords, "weight": ap.weight, "is_mandatory": ap.is_mandatory}
                for ap in self.answer_points
            ],
            "scoring_standard": {
                "total_score": self.scoring_standard.total_score,
                "pass_score": self.scoring_standard.pass_score,
                "excellent_score": self.scoring_standard.excellent_score,
                "criteria": self.scoring_standard.criteria
            },
            "reference_response": self.reference_response,
            "tips": self.tips,
            "related_regulations": self.related_regulations,
            "metadata": self.metadata
        }


@dataclass
class DrillQuestion:
    """演练中的问题实例"""
    question: Question                    # 对应的问题
    user_answer: Optional[str] = None      # 用户回答
    score: Optional[float] = None         # 得分
    is_answered: bool = False              # 是否已回答
    answer_time: Optional[datetime] = None  # 回答时间
    hints_used: int = 0                    # 使用的提示次数
    feedback: Optional[str] = None         # 反馈意见

    def mark_answered(self, answer: str):
        """标记为已回答"""
        self.user_answer = answer
        self.is_answered = True
        self.answer_time = datetime.now()


@dataclass
class DrillSession:
    """演练会话模型"""
    id: str                               # 会话ID
    department: DepartmentType             # 科室
    category: InspectionCategory           # 检查类别
    inspector: str = "模拟检查员"          # 检查人员
    questions: List[DrillQuestion] = field(default_factory=list)  # 问题列表
    created_at: datetime = field(default_factory=datetime.now)  # 创建时间
    started_at: Optional[datetime] = None  # 开始时间
    finished_at: Optional[datetime] = None  # 结束时间
    total_score: Optional[float] = None   # 总分
    status: str = "pending"               # 状态：pending/running/completed/cancelled

    def start(self):
        """开始演练"""
        self.status = "running"
        self.started_at = datetime.now()

    def finish(self, total_score: float):
        """完成演练"""
        self.status = "completed"
        self.finished_at = datetime.now()
        self.total_score = total_score

    def cancel(self):
        """取消演练"""
        self.status = "cancelled"
        self.finished_at = datetime.now()

    def get_progress(self) -> Dict[str, Any]:
        """获取进度"""
        total = len(self.questions)
        answered = sum(1 for q in self.questions if q.is_answered)
        return {
            "total": total,
            "answered": answered,
            "remaining": total - answered,
            "percentage": (answered / total * 100) if total > 0 else 0
        }

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "id": self.id,
            "department": self.department.value,
            "inspector": self.inspector,
            "category": self.category.value,
            "questions": [
                {
                    "question_id": dq.question.id,
                    "content": dq.question.content,
                    "user_answer": dq.user_answer,
                    "score": dq.score,
                    "is_answered": dq.is_answered,
                    "answer_time": dq.answer_time.isoformat() if dq.answer_time else None,
                    "hints_used": dq.hints_used,
                    "feedback": dq.feedback
                }
                for dq in self.questions
            ],
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "total_score": self.total_score,
            "status": self.status
        }


@dataclass
class DrillReport:
    """演练报告模型"""
    session: DrillSession                 # 演练会话
    category_scores: Dict[str, float] = field(default_factory=dict)  # 各类别得分
    type_scores: Dict[str, float] = field(default_factory=dict)    # 各类问题得分
    strong_points: List[str] = field(default_factory=list)          # 强项
    weak_points: List[str] = field(default_factory=list)             # 弱项
    suggestions: List[str] = field(default_factory=list)             # 改进建议
    overall_comment: str = ""               # 总体评价

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "session_info": self.session.to_dict(),
            "category_scores": self.category_scores,
            "type_scores": self.type_scores,
            "strong_points": self.strong_points,
            "weak_points": self.weak_points,
            "suggestions": self.suggestions,
            "overall_comment": self.overall_comment
        }