"""
CLI 测试
"""
import pytest
import sys
import os
from io import StringIO
from unittest.mock import patch, MagicMock

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.cli import DrillCLI


class TestCLIInitialization:
    """测试CLI初始化"""

    def test_cli_initialization(self):
        """测试CLI实例创建"""
        cli = DrillCLI()
        assert cli is not None
        assert cli.question_bank is not None
        assert cli.response_generator is not None
        assert cli.rule_engine is not None


class TestCLIDepartmentSelection:
    """测试科室选择"""

    def test_department_types_available(self):
        """测试可用的科室类型"""
        cli = DrillCLI()
        # 验证题库中有问题
        assert len(cli.question_bank.questions) > 0

    def test_select_valid_department(self):
        """测试选择有效科室"""
        cli = DrillCLI()
        from src.models import DepartmentType

        # 测试 DepartmentType 枚举值是否有效
        assert DepartmentType.INTERNAL_MEDICINE.value == "内科"
        assert DepartmentType.SURGERY.value == "外科"
        assert DepartmentType.EMERGENCY.value == "急诊科"


class TestCLICategorySelection:
    """测试检查类别选择"""

    def test_category_types_available(self):
        """测试可用的检查类别"""
        cli = DrillCLI()
        from src.models import InspectionCategory

        # 验证类别枚举
        assert InspectionCategory.MEDICAL_QUALITY.value == "医疗质量"
        assert InspectionCategory.NURSING_MANAGEMENT.value == "护理管理"
        assert InspectionCategory.PHARMACY_MANAGEMENT.value == "药事管理"
        assert InspectionCategory.INFECTION_CONTROL.value == "院感防控"
        assert InspectionCategory.CLINICAL_PATHWAY.value == "临床路径"
        assert InspectionCategory.MEDICAL_RECORD.value == "病案管理"


class TestCLIExport:
    """测试导出功能"""

    def test_export_report_no_session(self):
        """测试无会话时导出"""
        cli = DrillCLI()
        # 捕获输出
        with patch('sys.stdout', new=StringIO()) as fake_out:
            cli.export_report()
            output = fake_out.getvalue()
            assert "没有可导出的演练报告" in output


class TestCLIStatistics:
    """测试统计功能"""

    def test_show_statistics(self):
        """测试显示统计信息"""
        cli = DrillCLI()

        # 捕获输出
        with patch('sys.stdout', new=StringIO()) as fake_out:
            cli.show_statistics()
            output = fake_out.getvalue()
            assert "题库统计信息" in output
            assert "总题数" in output


class TestCLIQuestionManagement:
    """测试题目管理"""

    def test_list_questions_empty(self):
        """测试列出问题（空过滤）"""
        cli = DrillCLI()

        with patch('sys.stdout', new=StringIO()) as fake_out:
            cli.list_questions()
            output = fake_out.getvalue()
            assert "题目列表" in output or "没有找到匹配的题目" in output

    def test_list_questions_with_filter(self):
        """测试按类别过滤"""
        cli = DrillCLI()

        with patch('sys.stdout', new=StringIO()) as fake_out:
            cli.list_questions(category_filter="医疗质量")
            output = fake_out.getvalue()
            # 应该显示题目列表或"没有找到"
            assert "题目列表" in output or "没有找到" in output


class TestCLIDeleteQuestion:
    """测试删除题目"""

    def test_delete_nonexistent_question(self):
        """测试删除不存在的题目"""
        cli = DrillCLI()

        inputs = iter(["NONEXISTENT_ID"])

        def mock_input(prompt):
            return next(inputs)

        with patch('builtins.input', mock_input):
            with patch('sys.stdout', new=StringIO()) as fake_out:
                cli.delete_question()
                output = fake_out.getvalue()
                assert "未找到" in output


class TestCLIMainMenu:
    """测试主菜单"""

    def test_menu_options_available(self):
        """测试菜单选项"""
        cli = DrillCLI()

        # 验证CLI实例的方法存在
        assert hasattr(cli, 'run_drill')
        assert hasattr(cli, 'show_statistics')
        assert hasattr(cli, 'run_question_bank_management')
        assert hasattr(cli, 'export_report')


class TestCLIResponseGenerator:
    """测试话术生成器集成"""

    def test_response_generator_initialization(self):
        """测试话术生成器初始化"""
        cli = DrillCLI()
        assert cli.response_generator is not None

        # 获取一个问题测试
        questions = cli.question_bank.questions
        if questions:
            question = questions[0]
            response = cli.response_generator.generate_response(question, include_hints=False)
            assert response is not None
            assert len(response) > 0


class TestCLIQuestionBank:
    """测试题库集成"""

    def test_question_bank_loaded(self):
        """测试题库加载"""
        cli = DrillCLI()
        assert cli.question_bank is not None
        assert len(cli.question_bank.questions) > 0

    def test_question_bank_statistics(self):
        """测试题库统计"""
        cli = DrillCLI()
        stats = cli.question_bank.get_statistics()
        assert stats is not None
        assert 'total' in stats


class TestCLIReports:
    """测试报告功能"""

    def test_report_generation_no_session(self):
        """测试无会话时报告"""
        cli = DrillCLI()
        cli.current_session = None

        with patch('sys.stdout', new=StringIO()) as fake_out:
            cli.print_report()
            # 无会话时不应该输出任何内容
            output = fake_out.getvalue()
            # print_report 在 current_session 为 None 时直接返回


class TestCLIImportExport:
    """测试导入导出"""

    def test_import_invalid_path(self):
        """测试导入不存在的文件"""
        cli = DrillCLI()

        with patch('builtins.input', return_value="/nonexistent/path.yaml"):
            with patch('sys.stdout', new=StringIO()) as fake_out:
                cli.import_question_bank()
                output = fake_out.getvalue()
                assert "文件不存在" in output or "导入失败" in output


class TestCLIIntegration:
    """集成测试"""

    def test_full_drill_flow_mock(self):
        """测试完整演练流程（模拟）"""
        cli = DrillCLI()

        from src.models import DepartmentType, InspectionCategory

        # 创建会话
        session = cli.rule_engine.create_session(
            department=DepartmentType.INTERNAL_MEDICINE,
            category=InspectionCategory.MEDICAL_QUALITY,
            num_questions=2
        )

        assert session is not None
        assert len(session.questions) == 2
        session.start()

        # 模拟回答
        for dq in session.questions:
            cli.rule_engine.mark_question_answered(
                session_id=session.id,
                question_id=dq.question.id,
                answer="测试回答"
            )

        # 完成演练
        scores = [dq.score or 0 for dq in session.questions]
        avg_score = sum(scores) / len(scores)
        session.finish(avg_score)

        assert session.total_score is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])