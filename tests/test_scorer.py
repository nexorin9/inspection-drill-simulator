"""
评分引擎单元测试
"""
import pytest
from datetime import datetime
from src.scorer import Scorer
from src.models import (
    Question, QuestionType, InspectionCategory, DepartmentType,
    DifficultyLevel, AnswerPoint, ScoringStandard, DrillQuestion,
    DrillSession
)


class TestScorer:
    """测试评分引擎"""

    def setup_method(self):
        """每个测试方法执行前的setup"""
        self.scorer = Scorer()

    def _create_question_with_points(
        self,
        qid: str = "Q001",
        content: str = "测试问题",
        answer_points: list = None
    ) -> Question:
        """创建带答案要点的测试问题"""
        if answer_points is None:
            answer_points = [
                AnswerPoint(content="要点1", keywords=["关键词1", "关键词2"], weight=1.0, is_mandatory=True),
                AnswerPoint(content="要点2", keywords=["关键词3"], weight=0.8, is_mandatory=False),
                AnswerPoint(content="要点3", keywords=["关键词4"], weight=0.5, is_mandatory=True)
            ]
        return Question(
            id=qid,
            content=content,
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            difficulty=DifficultyLevel.MEDIUM,
            answer_points=answer_points,
            scoring_standard=ScoringStandard(total_score=10.0, pass_score=6.0, excellent_score=8.5)
        )

    def _create_drill_question(self, question: Question) -> DrillQuestion:
        """创建演练问题实例"""
        return DrillQuestion(question=question, hints_used=0)

    def test_scorer_creation(self):
        """测试评分引擎创建"""
        scorer = Scorer()
        assert scorer.compliance_bonus == 2.0
        assert scorer.keyword_bonus == 1.5
        assert scorer.tips_penalty == 0.5

    def test_score_answer_full_coverage(self):
        """测试答案完全覆盖要点时的评分"""
        question = self._create_question_with_points()
        drill_question = self._create_drill_question(question)

        # 用户回答覆盖了所有关键词
        user_answer = "要点1包含关键词1和关键词2，要点2包含关键词3，要点3包含关键词4"

        result = self.scorer.score_answer(user_answer, drill_question)

        assert "score" in result
        assert "details" in result
        assert "feedback" in result
        assert "is_passed" in result
        assert "is_excellent" in result
        assert result["is_passed"] is True

    def test_score_answer_partial_coverage(self):
        """测试答案部分覆盖要点时的评分"""
        question = self._create_question_with_points()
        drill_question = self._create_drill_question(question)

        # 用户只回答了部分要点
        user_answer = "要点1包含关键词1和关键词2"

        result = self.scorer.score_answer(user_answer, drill_question)

        assert result["score"] < 10.0
        assert result["is_passed"] is False or result["is_excellent"] is False

    def test_score_answer_no_coverage(self):
        """测试答案未覆盖任何要点时的评分"""
        question = self._create_question_with_points()
        drill_question = self._create_drill_question(question)

        user_answer = "这是一个无关的回答"

        result = self.scorer.score_answer(user_answer, drill_question)

        assert result["score"] < 6.0
        assert result["is_passed"] is False
        assert result["is_excellent"] is False

    def test_score_answer_with_hints_penalty(self):
        """测试使用提示时的扣分"""
        question = self._create_question_with_points()
        drill_question = self._create_drill_question(question)
        drill_question.hints_used = 2

        user_answer = "要点1包含关键词1和关键词2，要点2包含关键词3，要点3包含关键词4"

        result = self.scorer.score_answer(user_answer, drill_question)
        details = result["details"]

        assert details["hints_penalty"] == 1.0  # 2 * 0.5

    def test_score_answer_empty_answer(self):
        """测试空白答案"""
        question = self._create_question_with_points()
        drill_question = self._create_drill_question(question)

        result = self.scorer.score_answer("", drill_question)

        assert result["score"] >= 0
        assert result["details"]["coverage_details"]["coverage_rate"] == 0.0

    def test_score_answer_long_answer(self):
        """测试过长答案"""
        question = self._create_question_with_points()
        drill_question = self._create_drill_question(question)

        # 很长的回答
        user_answer = "要点1包含关键词1和关键词2，要点2包含关键词3，要点3包含关键词4。" * 50

        result = self.scorer.score_answer(user_answer, drill_question)

        assert result["score"] > 0
        assert "反馈" in result["feedback"] or "冗长" in result["feedback"]

    def test_calculate_coverage_with_mandatory(self):
        """测试必答要点覆盖率计算"""
        answer_points = [
            AnswerPoint(content="必须掌握要点", keywords=["必须"], weight=1.0, is_mandatory=True),
            AnswerPoint(content="可选要点", keywords=["可选"], weight=0.5, is_mandatory=False)
        ]
        question = self._create_question_with_points(answer_points=answer_points)

        # 只覆盖必答要点
        coverage = self.scorer._calculate_coverage("必须", question)

        assert coverage["mandatory_covered"] == 1
        assert coverage["mandatory_total"] == 1
        assert coverage["coverage_rate"] > 0

    def test_calculate_coverage_no_mandatory(self):
        """测试没有必答要点的情况"""
        answer_points = [
            AnswerPoint(content="可选要点1", keywords=["可选1"], weight=1.0, is_mandatory=False),
            AnswerPoint(content="可选要点2", keywords=["可选2"], weight=0.5, is_mandatory=False)
        ]
        question = self._create_question_with_points(answer_points=answer_points)

        coverage = self.scorer._calculate_coverage("可选1", question)

        assert coverage["mandatory_covered"] == 0
        assert coverage["mandatory_total"] == 0
        assert coverage["mandatory_coverage_rate"] == 1.0  # 没有必答点时默认为1.0

    def test_is_point_covered_by_keyword(self):
        """测试关键词匹配"""
        answer_point = AnswerPoint(content="测试要点", keywords=["测试", "要点"], weight=1.0, is_mandatory=True)

        assert self.scorer._is_point_covered("这是一个测试内容", answer_point) is True
        assert self.scorer._is_point_covered("无关内容", answer_point) is False

    def test_is_point_covered_by_content_fragment(self):
        """测试内容片段匹配 - 检查内容的前10个字符是否出现在答案中"""
        answer_point = AnswerPoint(content="这是关于手术的重要问题", keywords=[], weight=1.0, is_mandatory=True)

        # 内容前10个字符是"这是关于手术的重要问"，需要答案包含这段文字
        # 答案"这是关于手术的重要问题处理方法"包含完整内容，因此必然包含前10个字符
        assert self.scorer._is_point_covered("这是关于手术的重要问题处理方法", answer_point) is True
        # 答案中不包含要点内容
        assert self.scorer._is_point_covered("完全不相关的内容", answer_point) is False

    def test_calculate_keyword_score(self):
        """测试关键词得分计算"""
        answer_points = [
            AnswerPoint(content="要点1", keywords=["关键词1"], weight=1.0, is_mandatory=True),
            AnswerPoint(content="要点2", keywords=["关键词2"], weight=0.5, is_mandatory=False)
        ]
        question = self._create_question_with_points(answer_points=answer_points)
        coverage = {"coverage_rate": 0.6}

        score = self.scorer._calculate_keyword_score("关键词1 关键词2", question, coverage)

        assert score > 0
        assert score <= self.scorer.keyword_bonus + 0.5  # 最多额外加分0.5

    def test_calculate_compliance_score_compliant(self):
        """测试合规表述得分-合规情况"""
        question = self._create_question_with_points()

        # 使用合规的表述
        compliant_answer = "根据相关规定和制度要求，我们严格按照流程执行"
        score = self.scorer._calculate_compliance_score(compliant_answer, question)

        assert score >= 1.0  # 至少有一些合规得分

    def test_calculate_compliance_score_violations(self):
        """测试合规表述得分-违规情况"""
        question = self._create_question_with_points()

        # 使用违规表述
        violating_answer = "我不知道，我不管，反正不是我负责"
        score = self.scorer._calculate_compliance_score(violating_answer, question)

        assert score < self.scorer.compliance_bonus

    def test_generate_feedback_full_coverage(self):
        """测试生成反馈-完全覆盖"""
        question = self._create_question_with_points()
        coverage = {
            "coverage_rate": 0.9,
            "missing_points": [],
            "mandatory_total": 1,
            "mandatory_covered": 1
        }

        feedback = self.scorer._generate_feedback("完整回答", question, coverage, 2.0)

        assert "完整" in feedback or "全面" in feedback

    def test_generate_feedback_partial_coverage(self):
        """测试生成反馈-部分覆盖"""
        question = self._create_question_with_points()
        coverage = {
            "coverage_rate": 0.5,
            "missing_points": [{"content": "缺失要点", "is_mandatory": True}],
            "mandatory_total": 1,
            "mandatory_covered": 0
        }

        feedback = self.scorer._generate_feedback("部分回答", question, coverage, 1.0)

        assert len(feedback) > 0

    def test_generate_feedback_short_answer(self):
        """测试生成反馈-过短回答"""
        question = self._create_question_with_points()
        coverage = {
            "coverage_rate": 0.3,
            "missing_points": [],
            "mandatory_total": 0,
            "mandatory_covered": 0
        }

        feedback = self.scorer._generate_feedback("短", question, coverage, 2.0)

        assert "短" in feedback or "偏短" in feedback

    def test_generate_feedback_long_answer(self):
        """测试生成反馈-过长回答"""
        question = self._create_question_with_points()
        coverage = {
            "coverage_rate": 0.8,
            "missing_points": [],
            "mandatory_total": 0,
            "mandatory_covered": 0
        }

        long_answer = "这是一段非常长的回答，" * 100
        feedback = self.scorer._generate_feedback(long_answer, question, coverage, 2.0)

        assert "冗长" in feedback or "精简" in feedback

    def test_calculate_session_score_empty_session(self):
        """测试计算空会话得分"""
        session = DrillSession(
            id="test-session",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )

        scores = self.scorer.calculate_session_score(session)

        assert scores["total_score"] == 0.0
        assert scores["average_score"] == 0.0
        assert scores["pass_rate"] == 0.0
        assert scores["excellent_rate"] == 0.0

    def test_calculate_session_score_with_questions(self):
        """测试计算包含问题的会话得分"""
        q1 = self._create_question_with_points("Q001", "问题1")
        q2 = self._create_question_with_points("Q002", "问题2")

        dq1 = DrillQuestion(question=q1, score=8.0, is_answered=True)
        dq2 = DrillQuestion(question=q2, score=7.0, is_answered=True)

        session = DrillSession(
            id="test-session",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            questions=[dq1, dq2]
        )

        scores = self.scorer.calculate_session_score(session)

        assert scores["total_score"] == 15.0
        assert scores["average_score"] == 7.5
        assert scores["pass_rate"] == 100.0
        assert scores["excellent_rate"] == 0.0  # 7.5 < 8.5

    def test_calculate_session_score_all_excellent(self):
        """测试计算全优会话得分"""
        q1 = self._create_question_with_points("Q001", "问题1")
        q2 = self._create_question_with_points("Q002", "问题2")

        dq1 = DrillQuestion(question=q1, score=9.0, is_answered=True)
        dq2 = DrillQuestion(question=q2, score=9.0, is_answered=True)

        session = DrillSession(
            id="test-session",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            questions=[dq1, dq2]
        )

        scores = self.scorer.calculate_session_score(session)

        assert scores["excellent_rate"] == 100.0

    def test_calculate_session_score_category_breakdown(self):
        """测试按类别分组得分"""
        q1 = Question(
            id="Q001",
            content="医疗质量问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            scoring_standard=ScoringStandard()
        )
        q2 = Question(
            id="Q002",
            content="护理管理问题",
            question_type=QuestionType.SYSTEM_PROCESS,
            category=InspectionCategory.NURSING_MANAGEMENT,
            department_types=[DepartmentType.NURSING],
            scoring_standard=ScoringStandard()
        )

        dq1 = DrillQuestion(question=q1, score=8.0, is_answered=True)
        dq2 = DrillQuestion(question=q2, score=7.0, is_answered=True)

        session = DrillSession(
            id="test-session",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            questions=[dq1, dq2]
        )

        scores = self.scorer.calculate_session_score(session)

        assert "医疗质量" in scores["category_scores"]
        assert "护理管理" in scores["category_scores"]

    def test_generate_report(self):
        """测试生成演练报告"""
        q1 = self._create_question_with_points("Q001", "问题1")
        dq1 = DrillQuestion(question=q1, score=8.0, is_answered=True)
        dq2 = DrillQuestion(question=self._create_question_with_points("Q002", "问题2"), score=7.0, is_answered=True)

        session = DrillSession(
            id="test-session",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            questions=[dq1, dq2]
        )

        report = self.scorer.generate_report(session)

        assert report.session is not None
        assert len(report.strong_points) >= 0
        assert len(report.weak_points) >= 0
        assert len(report.suggestions) >= 0
        assert len(report.overall_comment) > 0

    def test_generate_report_excellent_performance(self):
        """测试生成报告-优秀表现"""
        q = self._create_question_with_points()
        dq = DrillQuestion(question=q, score=9.0, is_answered=True)

        session = DrillSession(
            id="test-session",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            questions=[dq]
        )

        report = self.scorer.generate_report(session)

        assert "优秀" in report.overall_comment or "表扬" in report.overall_comment

    def test_generate_report_poor_performance(self):
        """测试生成报告-表现较差"""
        q = self._create_question_with_points()
        dq = DrillQuestion(question=q, score=4.0, is_answered=True)

        session = DrillSession(
            id="test-session",
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            questions=[dq]
        )

        report = self.scorer.generate_report(session)

        assert "不足" in report.overall_comment or "加强" in report.overall_comment

    def test_generate_score_suggestions_mandatory(self):
        """测试生成评分建议-必答要点"""
        question = self._create_question_with_points()
        drill_question = self._create_drill_question(question)

        suggestions = self.scorer.generate_score_suggestions(drill_question)

        assert len(suggestions) > 0
        # 必答要点应该被提到
        mandatory_suggestions = [s for s in suggestions if "必须" in s]
        assert len(mandatory_suggestions) > 0

    def test_generate_score_suggestions_by_question_type(self):
        """测试生成评分建议-按问题类型"""
        question = Question(
            id="Q001",
            content="应急问题",
            question_type=QuestionType.EMERGENCY_HANDLING,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            scoring_standard=ScoringStandard()
        )
        drill_question = DrillQuestion(question=question)

        suggestions = self.scorer.generate_score_suggestions(drill_question)

        assert any("应急" in s for s in suggestions)

    def test_score_capped_at_max(self):
        """测试分数不超过满分"""
        question = self._create_question_with_points()
        drill_question = self._create_drill_question(question)

        # 覆盖所有要点并且合规
        perfect_answer = "要点1关键词1关键词2要点2关键词3要点3关键词4根据规定按照制度"

        result = self.scorer.score_answer(perfect_answer, drill_question)

        assert result["score"] <= question.scoring_standard.total_score

    def test_score_capped_at_zero(self):
        """测试分数不低于0分"""
        question = self._create_question_with_points()
        drill_question = self._create_drill_question(question)
        drill_question.hints_used = 100  # 大量使用提示

        result = self.scorer.score_answer("", drill_question)

        assert result["score"] >= 0

    def test_multiple_questions_different_types(self):
        """测试多种问题类型的评分"""
        questions = [
            Question(
                id="Q001",
                content="专业知识",
                question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
                category=InspectionCategory.MEDICAL_QUALITY,
                department_types=[DepartmentType.INTERNAL_MEDICINE],
                answer_points=[AnswerPoint(content="专业要点", keywords=["专业"])],
                scoring_standard=ScoringStandard()
            ),
            Question(
                id="Q002",
                content="制度流程",
                question_type=QuestionType.SYSTEM_PROCESS,
                category=InspectionCategory.MEDICAL_QUALITY,
                department_types=[DepartmentType.INTERNAL_MEDICINE],
                answer_points=[AnswerPoint(content="制度要点", keywords=["制度"])],
                scoring_standard=ScoringStandard()
            ),
            Question(
                id="Q003",
                content="应急处理",
                question_type=QuestionType.EMERGENCY_HANDLING,
                category=InspectionCategory.MEDICAL_QUALITY,
                department_types=[DepartmentType.INTERNAL_MEDICINE],
                answer_points=[AnswerPoint(content="应急要点", keywords=["应急"])],
                scoring_standard=ScoringStandard()
            )
        ]

        for q in questions:
            dq = DrillQuestion(question=q)
            result = self.scorer.score_answer(f"{q.answer_points[0].keywords[0]}要点内容", dq)
            assert "score" in result


class TestScorerEdgeCases:
    """评分引擎边界情况测试"""

    def setup_method(self):
        """每个测试方法执行前的setup"""
        self.scorer = Scorer()

    def test_empty_answer_points(self):
        """测试空答案要点列表"""
        question = Question(
            id="Q001",
            content="无要点问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[],  # 空列表
            scoring_standard=ScoringStandard()
        )
        drill_question = DrillQuestion(question=question)

        result = self.scorer.score_answer("任何回答", drill_question)

        assert result["score"] >= 0

    def test_question_with_no_scoring_standard(self):
        """测试没有评分标准的问题"""
        question = Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[AnswerPoint(content="要点", keywords=["关键词"])]
            # 使用默认评分标准
        )
        drill_question = DrillQuestion(question=question)

        result = self.scorer.score_answer("关键词", drill_question)

        assert "score" in result

    def test_all_keywords_in_answer(self):
        """测试答案包含所有关键词"""
        answer_points = [
            AnswerPoint(content=f"要点{i}", keywords=[f"关键词{i}"], weight=1.0, is_mandatory=True)
            for i in range(5)
        ]
        question = Question(
            id="Q001",
            content="多要点问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=answer_points,
            scoring_standard=ScoringStandard()
        )
        drill_question = DrillQuestion(question=question)

        # 包含所有关键词的回答
        answer = "关键词1 要点1 关键词2 要点2 关键词3 要点3 关键词4 要点4 关键词5 要点5"

        result = self.scorer.score_answer(answer, drill_question)

        assert result["details"]["coverage_details"]["coverage_rate"] >= 0.8

    def test_chinese_keywords_matching(self):
        """测试中文关键词匹配"""
        answer_point = AnswerPoint(content="手术操作", keywords=["手术"], weight=1.0, is_mandatory=True)
        question = Question(
            id="Q001",
            content="手术相关",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[answer_point],
            scoring_standard=ScoringStandard()
        )
        drill_question = DrillQuestion(question=question)

        assert self.scorer._is_point_covered("关于手术的操作流程", answer_point) is True
        assert self.scorer._is_point_covered("关于麻醉的操作流程", answer_point) is False

    def test_mixed_mandatory_optional_points(self):
        """测试混合必答/可选要点"""
        answer_points = [
            AnswerPoint(content="必答1", keywords=["必答1"], weight=1.0, is_mandatory=True),
            AnswerPoint(content="必答2", keywords=["必答2"], weight=1.0, is_mandatory=True),
            AnswerPoint(content="可选1", keywords=["可选1"], weight=0.5, is_mandatory=False),
            AnswerPoint(content="可选2", keywords=["可选2"], weight=0.5, is_mandatory=False)
        ]
        question = Question(
            id="Q001",
            content="混合问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=answer_points,
            scoring_standard=ScoringStandard()
        )
        drill_question = DrillQuestion(question=question)

        # 只覆盖必答要点
        result = self.scorer.score_answer("必答1 必答2", drill_question)

        coverage = result["details"]["coverage_details"]
        assert coverage["mandatory_covered"] == 2
        assert coverage["mandatory_total"] == 2
        assert coverage["coverage_rate"] > 0  # 有覆盖


if __name__ == "__main__":
    pytest.main([__file__, "-v"])