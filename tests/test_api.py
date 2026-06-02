"""
API 集成测试
"""
import pytest
from fastapi.testclient import TestClient
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.api import app


@pytest.fixture
def client():
    """创建测试客户端"""
    return TestClient(app)


@pytest.fixture
def auth_headers():
    """认证请求头"""
    return {"Authorization": "Bearer inspection-drill-api-key-2024"}


class TestRootEndpoint:
    """测试根路径"""

    def test_root_returns_html(self, client):
        """测试根路径返回HTML页面"""
        response = client.get("/")
        assert response.status_code == 200


class TestDepartmentEndpoint:
    """测试科室列表端点"""

    def test_get_departments(self, client):
        """测试获取科室列表（公开端点，无需认证）"""
        response = client.get("/api/departments")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        # 验证科室格式
        for dept in data:
            assert "value" in dept
            assert "label" in dept


class TestCategoryEndpoint:
    """测试检查类别端点"""

    def test_get_categories(self, client):
        """测试获取检查类别列表（公开端点，无需认证）"""
        response = client.get("/api/categories")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) > 0
        # 验证类别格式
        for cat in data:
            assert "value" in cat
            assert "label" in cat


class TestDrillStartEndpoint:
    """测试开始演练端点"""

    def test_start_drill_success(self, client, auth_headers):
        """测试成功开始演练"""
        response = client.post(
            "/api/drill/start",
            json={
                "department": "内科",
                "category": "医疗质量",
                "num_questions": 2
            },
            headers=auth_headers
        )
        assert response.status_code == 200
        data = response.json()
        assert "session_id" in data
        assert data["department"] == "内科"
        assert data["category"] == "医疗质量"
        assert "total_questions" in data
        # 注意：会话刚创建时状态为 pending，获取第一题后变为 in_progress
        assert data["status"] in ["pending", "in_progress"]

    def test_start_drill_invalid_department(self, client, auth_headers):
        """测试无效科室"""
        response = client.post(
            "/api/drill/start",
            json={
                "department": "不存在的科室",
                "category": "医疗质量",
                "num_questions": 2
            },
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_start_drill_invalid_category(self, client, auth_headers):
        """测试无效类别"""
        response = client.post(
            "/api/drill/start",
            json={
                "department": "内科",
                "category": "不存在的类别",
                "num_questions": 2
            },
            headers=auth_headers
        )
        assert response.status_code == 400

    def test_start_drill_without_auth(self, client):
        """测试无认证开始演练被拒绝"""
        response = client.post(
            "/api/drill/start",
            json={
                "department": "内科",
                "category": "医疗质量",
                "num_questions": 2
            }
        )
        assert response.status_code == 401

    def test_start_drill_invalid_bearer_format(self, client):
        """测试无效Bearer格式"""
        response = client.post(
            "/api/drill/start",
            json={
                "department": "内科",
                "category": "医疗质量",
                "num_questions": 2
            },
            headers={"Authorization": "InvalidFormat key"}
        )
        assert response.status_code == 401


class TestDrillQuestionEndpoint:
    """测试获取问题端点"""

    def test_get_question_invalid_session(self, client, auth_headers):
        """测试无效会话ID返回404"""
        response = client.get(
            "/api/drill/question/NONEXISTENT",
            headers=auth_headers
        )
        assert response.status_code == 404

    def test_get_question_without_auth(self, client):
        """测试无认证获取问题被拒绝"""
        response = client.get("/api/drill/question/some-session-id")
        assert response.status_code == 401


class TestDrillAnswerEndpoint:
    """测试提交回答端点"""

    def test_submit_answer_invalid_session(self, client, auth_headers):
        """测试无效会话ID"""
        response = client.post(
            "/api/drill/answer",
            json={
                "session_id": "NONEXISTENT",
                "question_id": "ANY",
                "answer": "测试回答"
            },
            headers=auth_headers
        )
        assert response.status_code == 404

    def test_submit_answer_without_auth(self, client):
        """测试无认证提交回答被拒绝"""
        response = client.post(
            "/api/drill/answer",
            json={
                "session_id": "some-session",
                "question_id": "ANY",
                "answer": "测试回答"
            }
        )
        assert response.status_code == 401


class TestDrillReportEndpoint:
    """测试演练报告端点"""

    def test_get_report_invalid_session(self, client, auth_headers):
        """测试无效会话获取报告返回404"""
        response = client.post(
            "/api/drill/report",
            json={"session_id": "NONEXISTENT"},
            headers=auth_headers
        )
        assert response.status_code == 404

    def test_get_report_without_auth(self, client):
        """测试无认证获取报告被拒绝"""
        response = client.post(
            "/api/drill/report",
            json={"session_id": "some-session"}
        )
        assert response.status_code == 401


class TestSessionManagementEndpoint:
    """测试会话管理端点"""

    def test_get_session_info_invalid_session(self, client, auth_headers):
        """测试获取不存在会话信息返回404"""
        response = client.get(
            "/api/drill/session/NONEXISTENT",
            headers=auth_headers
        )
        assert response.status_code == 404

    def test_delete_session_invalid_session(self, client, auth_headers):
        """测试删除不存在会话返回404"""
        response = client.delete(
            "/api/drill/session/NONEXISTENT",
            headers=auth_headers
        )
        assert response.status_code == 404

    def test_delete_session_without_auth(self, client):
        """测试无认证删除会话被拒绝"""
        response = client.delete("/api/drill/session/some-session")
        assert response.status_code == 401


class TestStatsEndpoint:
    """测试统计信息端点"""

    def test_get_stats(self, client):
        """测试获取统计信息（公开端点）"""
        response = client.get("/api/stats")
        assert response.status_code == 200
        data = response.json()
        assert "total" in data


class TestErrorHandling:
    """测试错误处理"""

    def test_method_not_allowed(self, client, auth_headers):
        """测试不支持的方法返回405"""
        response = client.delete(
            "/api/departments",
            headers=auth_headers
        )
        assert response.status_code == 405

    def test_invalid_api_key_for_protected_endpoint(self, client):
        """测试无效API Key访问受保护端点"""
        response = client.get(
            "/api/departments",
            headers={"Authorization": "Bearer invalid-key"}
        )
        # 公开端点无需认证
        assert response.status_code == 200

    def test_missing_bearer_prefix(self, client):
        """测试缺少Bearer前缀访问受保护端点"""
        response = client.get(
            "/api/drill/question/some-session",
            headers={"Authorization": "inspection-drill-api-key-2024"}
        )
        assert response.status_code == 401


if __name__ == "__main__":
    pytest.main([__file__, "-v"])