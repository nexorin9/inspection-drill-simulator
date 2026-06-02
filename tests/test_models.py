"""
数据模型单元测试
"""
import pytest
from datetime import datetime
from src.models import (
    QuestionType, InspectionCategory, DepartmentType, DifficultyLevel,
    AnswerPoint, ScoringStandard, Question, DrillQuestion, DrillSession, DrillReport
)


class TestQuestionType:
    """测试问题类型枚举"""

    def test_question_type_values(self):
        """测试问题类型枚举值"""
        assert QuestionType.PROFESSIONAL_KNOWLEDGE.value == "专业知识"
        assert QuestionType.SYSTEM_PROCESS.value == "制度流程"
        assert QuestionType.EMERGENCY_HANDLING.value == "应急处理"
        assert QuestionType.INFORMED_CONSENT.value == "知情告知"

    def test_question_type_count(self):
        """测试问题类型数量"""
        assert len(QuestionType) == 4


class TestInspectionCategory:
    """测试检查类别枚举"""

    def test_category_values(self):
        """测试检查类别枚举值"""
        assert InspectionCategory.MEDICAL_QUALITY.value == "医疗质量"
        assert InspectionCategory.NURSING_MANAGEMENT.value == "护理管理"
        assert InspectionCategory.PHARMACY_MANAGEMENT.value == "药事管理"
        assert InspectionCategory.INFECTION_CONTROL.value == "院感防控"
        assert InspectionCategory.CLINICAL_PATHWAY.value == "临床路径"
        assert InspectionCategory.MEDICAL_RECORD.value == "病案管理"

    def test_category_count(self):
        """测试检查类别数量"""
        assert len(InspectionCategory) == 6


class TestDepartmentType:
    """测试科室类型枚举"""

    def test_department_values(self):
        """测试科室类型枚举值"""
        assert DepartmentType.INTERNAL_MEDICINE.value == "内科"
        assert DepartmentType.SURGERY.value == "外科"
        assert DepartmentType.EMERGENCY.value == "急诊科"
        assert DepartmentType.ICU.value == "重症医学科"

    def test_department_count(self):
        """测试科室类型数量"""
        assert len(DepartmentType) == 17


class TestDifficultyLevel:
    """测试难度等级枚举"""

    def test_difficulty_values(self):
        """测试难度等级枚举值"""
        assert DifficultyLevel.EASY.value == "简单"
        assert DifficultyLevel.MEDIUM.value == "中等"
        assert DifficultyLevel.HARD.value == "困难"

    def test_difficulty_count(self):
        """测试难度等级数量"""
        assert len(DifficultyLevel) == 3


class TestAnswerPoint:
    """测试答案要点模型"""

    def test_answer_point_creation(self):
        """测试答案要点创建"""
        ap = AnswerPoint(content="测试要点", keywords=["测试", "要点"], weight=1.5, is_mandatory=True)
        assert ap.content == "测试要点"
        assert ap.keywords == ["测试", "要点"]
        assert ap.weight == 1.5
        assert ap.is_mandatory is True

    def test_answer_point_defaults(self):
        """测试答案要点默认值"""
        ap = AnswerPoint(content="默认要点")
        assert ap.keywords == []
        assert ap.weight == 1.0
        assert ap.is_mandatory is True


class TestScoringStandard:
    """测试评分标准模型"""

    def test_scoring_standard_creation(self):
        """测试评分标准创建"""
        ss = ScoringStandard(total_score=10.0, pass_score=6.0, excellent_score=8.5)
        assert ss.total_score == 10.0
        assert ss.pass_score == 6.0
        assert ss.excellent_score == 8.5

    def test_scoring_standard_defaults(self):
        """测试评分标准默认值"""
        ss = ScoringStandard()
        assert ss.total_score == 10.0
        assert ss.pass_score == 6.0
        assert ss.excellent_score == 8.5


class TestQuestion:
    """测试问题模型"""

    def test_question_creation(self):
        """测试问题创建"""
        question = Question(
            id="Q001",
            content="测试问题内容",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            difficulty=DifficultyLevel.MEDIUM
        )
        assert question.id == "Q001"
        assert question.content == "测试问题内容"
        assert question.question_type == QuestionType.PROFESSIONAL_KNOWLEDGE
        assert question.category == InspectionCategory.MEDICAL_QUALITY
        assert question.difficulty == DifficultyLevel.MEDIUM

    def test_question_with_answer_points(self):
        """测试带答案要点的问题"""
        ap = AnswerPoint(content="要点1", keywords=["关键"], weight=2.0, is_mandatory=True)
        question = Question(
            id="Q002",
            content="带要点的问题",
            question_type=QuestionType.SYSTEM_PROCESS,
            category=InspectionCategory.NURSING_MANAGEMENT,
            department_types=[DepartmentType.NURSING],
            answer_points=[ap]
        )
        assert len(question.answer_points) == 1
        assert question.answer_points[0].content == "要点1"

    def test_question_to_dict(self):
        """测试问题序列化"""
        question = Question(
            id="Q003",
            content="序列化测试",
            question_type=QuestionType.EMERGENCY_HANDLING,
            category=InspectionCategory.INFECTION_CONTROL,
            department_types=[DepartmentType.ICU],
            difficulty=DifficultyLevel.HARD
        )
        data = question.to_dict()
        assert data["id"] == "Q003"
        assert data["content"] == "序列化测试"
        assert data["question_type"] == "应急处理"
        assert data["category"] == "院感防控"
        assert data["difficulty"] == "困难"


class TestDrillQuestion:
    """测试演练问题模型"""

    def test_drill_question_creation(self):
        """测试演练问题创建"""
        question = Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        dq = DrillQuestion(question=question)
        assert dq.question.id == "Q001"
        assert dq.user_answer is None
        assert dq.score is None
        assert dq.is_answered is False
        assert dq.hints_used == 0

    def test_drill_question_mark_answered(self):
        """测试标记为已回答"""
        question = Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        dq = DrillQuestion(question=question)
        dq.mark_answered("用户回答内容")
        assert dq.user_answer == "用户回答内容"
        assert dq.is_answered is True
        assert dq.answer_time is not None


class TestDrillSession:
    """测试演练会话模型"""

    def test_drill_session_creation(self):
        """测试演练会话创建"""
        session = DrillSession(
            id="SESSION001",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )
        assert session.id == "SESSION001"
        assert session.department == DepartmentType.INTERNAL_MEDICINE
        assert session.category == InspectionCategory.MEDICAL_QUALITY
        assert session.status == "pending"

    def test_drill_session_start(self):
        """测试演练会话开始"""
        session = DrillSession(
            id="SESSION001",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )
        session.start()
        assert session.status == "running"
        assert session.started_at is not None

    def test_drill_session_finish(self):
        """测试演练会话完成"""
        session = DrillSession(
            id="SESSION001",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )
        session.start()
        session.finish(total_score=85.5)
        assert session.status == "completed"
        assert session.total_score == 85.5
        assert session.finished_at is not None

    def test_drill_session_cancel(self):
        """测试演练会话取消"""
        session = DrillSession(
            id="SESSION001",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )
        session.cancel()
        assert session.status == "cancelled"

    def test_drill_session_get_progress_empty(self):
        """测试空演练进度"""
        session = DrillSession(
            id="SESSION001",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )
        progress = session.get_progress()
        assert progress["total"] == 0
        assert progress["answered"] == 0
        assert progress["remaining"] == 0
        assert progress["percentage"] == 0

    def test_drill_session_get_progress_partial(self):
        """测试部分完成进度"""
        question = Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        dq1 = DrillQuestion(question=question)
        dq2 = DrillQuestion(question=question)
        dq2.mark_answered("回答")

        session = DrillSession(
            id="SESSION001",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            questions=[dq1, dq2]
        )
        progress = session.get_progress()
        assert progress["total"] == 2
        assert progress["answered"] == 1
        assert progress["remaining"] == 1
        assert progress["percentage"] == 50.0

    def test_drill_session_to_dict(self):
        """测试演练会话序列化"""
        session = DrillSession(
            id="SESSION001",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )
        data = session.to_dict()
        assert data["id"] == "SESSION001"
        assert data["department"] == "内科"
        assert data["category"] == "医疗质量"
        assert data["status"] == "pending"


class TestDrillReport:
    """测试演练报告模型"""

    def test_drill_report_creation(self):
        """测试演练报告创建"""
        session = DrillSession(
            id="SESSION001",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )
        report = DrillReport(
            session=session,
            category_scores={"医疗质量": 85.0},
            type_scores={"专业知识": 88.0},
            strong_points=["回答流畅"],
            weak_points=["要点不够全面"],
            suggestions=["建议加强练习"]
        )
        assert report.session.id == "SESSION001"
        assert report.category_scores["医疗质量"] == 85.0
        assert report.type_scores["专业知识"] == 88.0
        assert "回答流畅" in report.strong_points

    def test_drill_report_to_dict(self):
        """测试演练报告序列化"""
        session = DrillSession(
            id="SESSION001",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )
        report = DrillReport(
            session=session,
            category_scores={"医疗质量": 85.0}
        )
        data = report.to_dict()
        assert "session_info" in data
        assert data["category_scores"]["医疗质量"] == 85.0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])