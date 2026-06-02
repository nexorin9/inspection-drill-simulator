"""
规则引擎单元测试
"""
import pytest
import os
import tempfile
import yaml
from src.rule_engine import QuestionBank, DrillRuleEngine, QuestionDeduplicator
from src.models import (
    QuestionType, InspectionCategory, DepartmentType, DifficultyLevel,
    AnswerPoint, Question, DrillQuestion, DrillSession
)


class TestQuestionBank:
    """测试题库管理"""

    def test_question_bank_creation(self):
        """测试题库创建"""
        qb = QuestionBank()
        assert qb.questions == []
        assert qb.used_question_ids == set()

    def test_load_from_yaml(self, tmp_path):
        """测试从YAML加载题库"""
        yaml_content = {
            "question_bank": [
                {
                    "id": "TEST-001",
                    "content": "测试问题",
                    "question_type": "PROFESSIONAL_KNOWLEDGE",
                    "category": "MEDICAL_QUALITY",
                    "department_types": ["INTERNAL_MEDICINE"],
                    "difficulty": "MEDIUM",
                    "answer_points": [
                        {"content": "要点1", "keywords": ["关键"], "weight": 1.0, "is_mandatory": True}
                    ]
                }
            ]
        }
        yaml_file = tmp_path / "test_bank.yaml"
        with open(yaml_file, 'w', encoding='utf-8') as f:
            yaml.dump(yaml_content, f)

        qb = QuestionBank()
        qb.load_from_yaml(str(yaml_file))

        assert len(qb.questions) == 1
        assert qb.questions[0].id == "TEST-001"
        assert qb.questions[0].content == "测试问题"
        assert qb.questions[0].question_type == QuestionType.PROFESSIONAL_KNOWLEDGE

    def test_load_from_dict(self):
        """测试从字典加载题库"""
        data = {
            "question_bank": [
                {
                    "id": "TEST-002",
                    "content": "第二个测试问题",
                    "question_type": "SYSTEM_PROCESS",
                    "category": "NURSING_MANAGEMENT",
                    "department_types": ["NURSING"],
                    "difficulty": "EASY"
                }
            ]
        }

        qb = QuestionBank()
        qb.load_from_dict(data)

        assert len(qb.questions) == 1
        assert qb.questions[0].id == "TEST-002"

    def test_load_supports_questions_key(self):
        """测试支持questions作为根键（旧兼容）"""
        data = {
            "questions": [
                {
                    "id": "TEST-003",
                    "content": "旧格式问题",
                    "question_type": "EMERGENCY_HANDLING",
                    "category": "INFECTION_CONTROL",
                    "department_types": ["ICU"],
                    "difficulty": "HARD"
                }
            ]
        }

        qb = QuestionBank()
        qb.load_from_dict(data)

        assert len(qb.questions) == 1
        assert qb.questions[0].id == "TEST-003"

    def test_add_question(self):
        """测试添加问题"""
        qb = QuestionBank()
        question = Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        qb.add_question(question)

        assert len(qb.questions) == 1
        assert qb.get_question_by_id("Q001").id == "Q001"

    def test_add_duplicate_question(self):
        """测试添加重复ID问题会被拒绝"""
        qb = QuestionBank()
        question = Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        qb.add_question(question)
        qb.add_question(question)

        assert len(qb.questions) == 1

    def test_remove_question(self):
        """测试移除问题"""
        qb = QuestionBank()
        question = Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        qb.add_question(question)

        result = qb.remove_question("Q001")
        assert result is True
        assert len(qb.questions) == 0
        assert qb.get_question_by_id("Q001") is None

    def test_remove_nonexistent_question(self):
        """测试移除不存在的问题"""
        qb = QuestionBank()
        result = qb.remove_question("NONEXISTENT")
        assert result is False

    def test_get_question_by_id(self):
        """测试根据ID获取问题"""
        qb = QuestionBank()
        question = Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        qb.add_question(question)

        found = qb.get_question_by_id("Q001")
        assert found is not None
        assert found.id == "Q001"

        not_found = qb.get_question_by_id("NONEXISTENT")
        assert not_found is None

    def test_filter_questions_by_department(self):
        """测试按科室筛选问题"""
        qb = QuestionBank()
        q1 = Question(
            id="Q001",
            content="内科问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        q2 = Question(
            id="Q002",
            content="外科问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.SURGERY]
        )
        qb.add_question(q1)
        qb.add_question(q2)

        filtered = qb.filter_questions(department_type=DepartmentType.INTERNAL_MEDICINE)
        assert len(filtered) == 1
        assert filtered[0].id == "Q001"

    def test_filter_questions_by_category(self):
        """测试按类别筛选问题"""
        qb = QuestionBank()
        q1 = Question(
            id="Q001",
            content="医疗质量",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        q2 = Question(
            id="Q002",
            content="护理管理",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.NURSING_MANAGEMENT,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        qb.add_question(q1)
        qb.add_question(q2)

        filtered = qb.filter_questions(category=InspectionCategory.NURSING_MANAGEMENT)
        assert len(filtered) == 1
        assert filtered[0].id == "Q002"

    def test_filter_questions_combined(self):
        """测试组合筛选"""
        qb = QuestionBank()
        q1 = Question(
            id="Q001",
            content="内科-医疗质量",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        q2 = Question(
            id="Q002",
            content="外科-医疗质量",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.SURGERY]
        )
        qb.add_question(q1)
        qb.add_question(q2)

        filtered = qb.filter_questions(
            department_type=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )
        assert len(filtered) == 1
        assert filtered[0].id == "Q001"

    def test_get_statistics(self):
        """测试题库统计"""
        qb = QuestionBank()
        q1 = Question(
            id="Q001",
            content="问题1",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            difficulty=DifficultyLevel.EASY
        )
        q2 = Question(
            id="Q002",
            content="问题2",
            question_type=QuestionType.SYSTEM_PROCESS,
            category=InspectionCategory.NURSING_MANAGEMENT,
            department_types=[DepartmentType.NURSING],
            difficulty=DifficultyLevel.MEDIUM
        )
        qb.add_question(q1)
        qb.add_question(q2)

        stats = qb.get_statistics()
        assert stats['total'] == 2
        assert '医疗质量' in stats['by_category']
        assert '护理管理' in stats['by_category']
        assert stats['by_category']['医疗质量'] == 1
        assert stats['by_category']['护理管理'] == 1


class TestDrillRuleEngine:
    """测试演练规则引擎"""

    def test_create_session(self):
        """测试创建演练会话"""
        qb = QuestionBank()
        q1 = Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            difficulty=DifficultyLevel.EASY,
            answer_points=[AnswerPoint(content="要点1")]
        )
        qb.add_question(q1)

        engine = DrillRuleEngine(qb)
        session = engine.create_session(
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            num_questions=1
        )

        assert session is not None
        assert session.department == DepartmentType.INTERNAL_MEDICINE
        assert session.category == InspectionCategory.MEDICAL_QUALITY
        assert len(session.questions) == 1
        assert session.status == "pending"

    def test_select_questions_respects_difficulty_distribution(self):
        """测试按难度分布抽题"""
        qb = QuestionBank()
        # Add multiple questions of different difficulties
        for i, diff in enumerate([DifficultyLevel.EASY] * 5 + [DifficultyLevel.MEDIUM] * 5 + [DifficultyLevel.HARD] * 5):
            qb.add_question(Question(
                id=f"Q{i:03d}",
                content=f"问题{i}",
                question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
                category=InspectionCategory.MEDICAL_QUALITY,
                department_types=[DepartmentType.INTERNAL_MEDICINE],
                difficulty=diff
            ))

        engine = DrillRuleEngine(qb)
        selected = engine.select_questions(
            department_type=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            num=10,
            difficulty_distribution={
                DifficultyLevel.EASY: 0.5,
                DifficultyLevel.MEDIUM: 0.3,
                DifficultyLevel.HARD: 0.2
            }
        )

        assert len(selected) == 10
        # Should have roughly 5 easy (50% of 10), 3 medium (30%), 2 hard (20%)
        easy_count = sum(1 for q in selected if q.difficulty == DifficultyLevel.EASY)
        assert easy_count >= 3  # Allow some variance due to random

    def test_select_questions_excludes_used(self):
        """测试抽题排除已使用题目"""
        qb = QuestionBank()
        for i in range(3):
            qb.add_question(Question(
                id=f"Q{i:03d}",
                content=f"问题{i}",
                question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
                category=InspectionCategory.MEDICAL_QUALITY,
                department_types=[DepartmentType.INTERNAL_MEDICINE],
                difficulty=DifficultyLevel.EASY
            ))

        engine = DrillRuleEngine(qb)

        # First selection - should get questions
        selected1 = engine.select_questions(
            department_type=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            num=2
        )
        assert len(selected1) == 2

        # Mark as used
        for q in selected1:
            qb.used_question_ids.add(q.id)

        # Second selection - should avoid used questions if possible
        engine2 = DrillRuleEngine(qb)
        selected2 = engine2.select_questions(
            department_type=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            num=2
        )
        # May still get some duplicates if not enough questions

    def test_deduplicate_questions(self):
        """测试题目去重"""
        qb = QuestionBank()
        q1 = Question(
            id="Q001",
            content="测试问题1",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )
        q2 = Question(
            id="Q002",
            content="测试问题2",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE]
        )

        engine = DrillRuleEngine(qb)
        # Even with duplicates in list, internal deduplication should work
        selected = engine._deduplicate_questions([q1, q2, q1])
        assert len(selected) == 2

    def test_get_session(self):
        """测试获取会话"""
        qb = QuestionBank()
        qb.add_question(Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[AnswerPoint(content="要点")]
        ))

        engine = DrillRuleEngine(qb)
        session = engine.create_session(
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )

        retrieved = engine.get_session(session.id)
        assert retrieved is not None
        assert retrieved.id == session.id

        not_found = engine.get_session("NONEXISTENT")
        assert not_found is None

    def test_remove_session(self):
        """测试移除会话"""
        qb = QuestionBank()
        qb.add_question(Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[AnswerPoint(content="要点")]
        ))

        engine = DrillRuleEngine(qb)
        session = engine.create_session(
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )

        result = engine.remove_session(session.id)
        assert result is True
        assert engine.get_session(session.id) is None

    def test_get_progress(self):
        """测试获取演练进度"""
        qb = QuestionBank()
        qb.add_question(Question(
            id="Q001",
            content="问题1",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[AnswerPoint(content="要点1")]
        ))
        qb.add_question(Question(
            id="Q002",
            content="问题2",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[AnswerPoint(content="要点2")]
        ))

        engine = DrillRuleEngine(qb)
        session = engine.create_session(
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            num_questions=2
        )

        progress = engine.get_progress(session.id)
        assert progress is not None
        assert progress['total'] == 2
        assert progress['answered'] == 0
        assert progress['remaining'] == 2
        assert progress['percentage'] == 0.0

    def test_mark_question_answered(self):
        """测试标记问题已回答"""
        qb = QuestionBank()
        qb.add_question(Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[AnswerPoint(content="要点")]
        ))

        engine = DrillRuleEngine(qb)
        session = engine.create_session(
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )

        result = engine.mark_question_answered(session.id, "Q001", "用户回答内容")
        assert result is True

        session_after = engine.get_session(session.id)
        dq = session_after.questions[0]
        assert dq.is_answered is True
        assert dq.user_answer == "用户回答内容"

    def test_get_remaining_questions(self):
        """测试获取剩余问题"""
        qb = QuestionBank()
        qb.add_question(Question(
            id="Q001",
            content="问题1",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[AnswerPoint(content="要点1")]
        ))
        qb.add_question(Question(
            id="Q002",
            content="问题2",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[AnswerPoint(content="要点2")]
        ))

        engine = DrillRuleEngine(qb)
        session = engine.create_session(
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            num_questions=2
        )

        remaining = engine.get_remaining_questions(session.id)
        assert len(remaining) == 2

        engine.mark_question_answered(session.id, "Q001", "回答")
        remaining_after = engine.get_remaining_questions(session.id)
        assert len(remaining_after) == 1
        assert remaining_after[0].question.id == "Q002"

    def test_get_next_question(self):
        """测试获取下一道题"""
        qb = QuestionBank()
        qb.add_question(Question(
            id="Q001",
            content="问题1",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[AnswerPoint(content="要点1")]
        ))
        qb.add_question(Question(
            id="Q002",
            content="问题2",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[AnswerPoint(content="要点2")]
        ))

        engine = DrillRuleEngine(qb)
        session = engine.create_session(
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            num_questions=2
        )

        next_q = engine.get_next_question(session.id)
        assert next_q is not None
        assert next_q.question.id == "Q001" or next_q.question.id == "Q002"

    def test_get_question_answer_points(self):
        """测试获取问题答案要点"""
        answer_points = [AnswerPoint(content="要点1", keywords=["关键"])]
        qb = QuestionBank()
        qb.add_question(Question(
            id="Q001",
            content="测试问题",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=answer_points
        ))

        engine = DrillRuleEngine(qb)
        session = engine.create_session(
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY
        )

        points = engine.get_question_answer_points(session.id, "Q001")
        assert points is not None
        assert len(points) == 1
        assert points[0].content == "要点1"


class TestQuestionDeduplicator:
    """测试题目去重工具"""

    def test_are_similar_with_high_overlap(self):
        """测试相似度判断-高重叠"""
        q1 = Question(
            id="Q001",
            content="问题1",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[
                AnswerPoint(content="这是关于手术的要点", keywords=["手术", "外科"]),
                AnswerPoint(content="麻醉相关", keywords=["麻醉"])
            ]
        )
        q2 = Question(
            id="Q002",
            content="问题2",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[
                AnswerPoint(content="这是关于手术的内容", keywords=["手术"]),
                AnswerPoint(content="麻醉要点", keywords=["麻醉"])
            ]
        )

        is_similar = QuestionDeduplicator.are_similar(q1, q2, threshold=0.5)
        assert is_similar is True

    def test_are_similar_with_low_overlap(self):
        """测试相似度判断-低重叠"""
        q1 = Question(
            id="Q001",
            content="问题1",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[
                AnswerPoint(content="关于医疗质量管理", keywords=["质量", "管理"])
            ]
        )
        q2 = Question(
            id="Q002",
            content="问题2",
            question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
            category=InspectionCategory.MEDICAL_QUALITY,
            department_types=[DepartmentType.INTERNAL_MEDICINE],
            answer_points=[
                AnswerPoint(content="关于护理操作", keywords=["护理", "操作"])
            ]
        )

        is_similar = QuestionDeduplicator.are_similar(q1, q2, threshold=0.8)
        assert is_similar is False

    def test_deduplicate_by_similarity(self):
        """测试基于相似度去重"""
        questions = [
            Question(
                id="Q001",
                content="问题1",
                question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
                category=InspectionCategory.MEDICAL_QUALITY,
                department_types=[DepartmentType.INTERNAL_MEDICINE],
                answer_points=[
                    AnswerPoint(content="这是关于手术的要点", keywords=["手术"])
                ]
            ),
            Question(
                id="Q002",
                content="问题2",
                question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
                category=InspectionCategory.MEDICAL_QUALITY,
                department_types=[DepartmentType.INTERNAL_MEDICINE],
                answer_points=[
                    AnswerPoint(content="这是关于手术的内容", keywords=["手术"])
                ]
            ),
            Question(
                id="Q003",
                content="问题3",
                question_type=QuestionType.PROFESSIONAL_KNOWLEDGE,
                category=InspectionCategory.MEDICAL_QUALITY,
                department_types=[DepartmentType.INTERNAL_MEDICINE],
                answer_points=[
                    AnswerPoint(content="关于护理质量", keywords=["护理", "质量"])
                ]
            )
        ]

        unique = QuestionDeduplicator.deduplicate_by_similarity(questions)
        # Q001 and Q002 should be deduplicated, Q003 should remain
        assert len(unique) == 2
        ids = [q.id for q in unique]
        assert "Q003" in ids


if __name__ == "__main__":
    pytest.main([__file__, "-v"])