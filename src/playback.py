"""
演练回放功能 - 支持历史演练回放
"""
import json
import os
from typing import List, Optional, Dict, Any
from datetime import datetime
from pathlib import Path

from .models import DrillSession, DrillReport, DepartmentType, InspectionCategory


class PlaybackStorage:
    """演练记录存储"""

    def __init__(self, storage_dir: str = "data/playback"):
        """
        初始化存储

        Args:
            storage_dir: 存储目录路径
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)

    def save_session(self, session: DrillSession) -> str:
        """
        保存演练会话到文件

        Args:
            session: 演练会话

        Returns:
            保存的文件路径
        """
        # 按日期组织存储
        date_str = datetime.now().strftime("%Y-%m-%d")
        date_dir = self.storage_dir / date_str
        date_dir.mkdir(parents=True, exist_ok=True)

        # 生成文件名
        filename = f"{session.id}.json"
        filepath = date_dir / filename

        # 转换为可序列化的字典
        session_data = self._serialize_session(session)

        # 保存到文件
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, ensure_ascii=False, indent=2)

        return str(filepath)

    def load_session(self, session_id: str, date: Optional[str] = None) -> Optional[DrillSession]:
        """
        从文件加载演练会话

        Args:
            session_id: 会话ID
            date: 日期字符串（YYYY-MM-DD格式），如果为None则搜索所有日期

        Returns:
            演练会话对象，不存在则返回None
        """
        if date:
            # 在指定日期查找
            date_dir = self.storage_dir / date
            if not date_dir.exists():
                return None
            filepath = date_dir / f"{session_id}.json"
            if filepath.exists():
                return self._load_from_file(filepath)
            return None
        else:
            # 搜索所有日期
            for date_dir in self.storage_dir.iterdir():
                if date_dir.is_dir():
                    filepath = date_dir / f"{session_id}.json"
                    if filepath.exists():
                        return self._load_from_file(filepath)
            return None

    def _load_from_file(self, filepath: Path) -> Optional[DrillSession]:
        """从文件加载会话"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                session_data = json.load(f)
            return self._deserialize_session(session_data)
        except Exception:
            return None

    def list_sessions(
        self,
        department: Optional[DepartmentType] = None,
        category: Optional[InspectionCategory] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """
        查询历史演练记录

        Args:
            department: 科室类型筛选
            category: 检查类别筛选
            start_date: 开始日期（YYYY-MM-DD）
            end_date: 结束日期（YYYY-MM-DD）
            limit: 返回数量限制

        Returns:
            演练记录列表（摘要信息）
        """
        sessions = []

        # 确定搜索的日期范围
        if start_date:
            start = datetime.strptime(start_date, "%Y-%m-%d")
        else:
            start = None

        if end_date:
            end = datetime.strptime(end_date, "%Y-%m-%d")
        else:
            end = None

        # 遍历所有日期目录
        for date_dir in sorted(self.storage_dir.iterdir(), reverse=True):
            if not date_dir.is_dir():
                continue

            date_str = date_dir.name

            # 检查日期范围
            if start and datetime.strptime(date_str, "%Y-%m-%d") < start:
                continue
            if end and datetime.strptime(date_str, "%Y-%m-%d") > end:
                continue

            # 遍历该日期下的所有会话文件
            for filepath in date_dir.glob("*.json"):
                session_data = self._load_session_summary(filepath)
                if not session_data:
                    continue

                # 应用筛选条件
                if department and session_data.get("department") != department.value:
                    continue
                if category and session_data.get("category") != category.value:
                    continue

                sessions.append(session_data)

                if len(sessions) >= limit:
                    break

            if len(sessions) >= limit:
                break

        return sessions

    def _load_session_summary(self, filepath: Path) -> Optional[Dict[str, Any]]:
        """加载会话摘要信息"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            return {
                "id": data.get("id"),
                "department": data.get("department"),
                "category": data.get("category"),
                "inspector": data.get("inspector"),
                "status": data.get("status"),
                "total_score": data.get("total_score"),
                "created_at": data.get("created_at"),
                "finished_at": data.get("finished_at"),
                "question_count": len(data.get("questions", []))
            }
        except Exception:
            return None

    def delete_session(self, session_id: str, date: Optional[str] = None) -> bool:
        """
        删除演练记录

        Args:
            session_id: 会话ID
            date: 日期字符串

        Returns:
            是否成功删除
        """
        if date:
            filepath = self.storage_dir / date / f"{session_id}.json"
            if filepath.exists():
                filepath.unlink()
                return True
            return False
        else:
            # 搜索所有日期
            for date_dir in self.storage_dir.iterdir():
                if date_dir.is_dir():
                    filepath = date_dir / f"{session_id}.json"
                    if filepath.exists():
                        filepath.unlink()
                        return True
            return False

    def _serialize_session(self, session: DrillSession) -> Dict[str, Any]:
        """将会话序列化为字典"""
        return session.to_dict()

    def _deserialize_session(self, data: Dict[str, Any]) -> DrillSession:
        """从字典反序列化为会话"""
        # 解析枚举值
        department = DepartmentType(data["department"])
        category = InspectionCategory(data["category"])

        # 重新构建会话对象
        session = DrillSession(
            id=data["id"],
            department=department,
            category=category,
            inspector=data.get("inspector", "模拟检查员"),
            status=data.get("status", "pending")
        )

        # 恢复时间
        if data.get("created_at"):
            session.created_at = datetime.fromisoformat(data["created_at"])
        if data.get("started_at"):
            session.started_at = datetime.fromisoformat(data["started_at"])
        if data.get("finished_at"):
            session.finished_at = datetime.fromisoformat(data["finished_at"])
        if data.get("total_score") is not None:
            session.total_score = data["total_score"]

        return session


class DrillPlayback:
    """演练回放引擎"""

    def __init__(self, storage: PlaybackStorage):
        """
        初始化回放引擎

        Args:
            storage: 演练记录存储
        """
        self.storage = storage

    def replay_session(
        self,
        session_id: str,
        date: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        回放演练会话

        Args:
            session_id: 会话ID
            date: 日期字符串

        Returns:
            包含完整回放信息的字典
        """
        session = self.storage.load_session(session_id, date)
        if not session:
            return None

        # 构建回放信息
        playback_info = {
            "session_id": session.id,
            "department": session.department.value,
            "category": session.category.value,
            "inspector": session.inspector,
            "status": session.status,
            "created_at": session.created_at.isoformat() if session.created_at else None,
            "started_at": session.started_at.isoformat() if session.started_at else None,
            "finished_at": session.finished_at.isoformat() if session.finished_at else None,
            "total_score": session.total_score,
            "questions": [],
            "statistics": self._calculate_statistics(session)
        }

        # 添加每个问题的详细信息
        for dq in session.questions:
            q_info = {
                "question_id": dq.question.id,
                "content": dq.question.content,
                "question_type": dq.question.question_type.value,
                "category": dq.question.category.value,
                "difficulty": dq.question.difficulty.value,
                "answer_points": [
                    {
                        "content": ap.content,
                        "keywords": ap.keywords,
                        "weight": ap.weight,
                        "is_mandatory": ap.is_mandatory
                    }
                    for ap in dq.question.answer_points
                ],
                "reference_response": dq.question.reference_response,
                "user_answer": dq.user_answer,
                "score": dq.score,
                "is_answered": dq.is_answered,
                "answer_time": dq.answer_time.isoformat() if dq.answer_time else None,
                "hints_used": dq.hints_used,
                "feedback": dq.feedback
            }
            playback_info["questions"].append(q_info)

        return playback_info

    def _calculate_statistics(self, session: DrillSession) -> Dict[str, Any]:
        """计算会话统计信息"""
        total = len(session.questions)
        answered = sum(1 for q in session.questions if q.is_answered)
        completed = sum(1 for q in session.questions if q.score is not None)

        scores = [q.score for q in session.questions if q.score is not None]
        avg_score = sum(scores) / len(scores) if scores else 0

        by_type: Dict[str, Dict[str, int]] = {}
        by_category: Dict[str, Dict[str, int]] = {}

        for q in session.questions:
            if not q.is_answered:
                continue

            qtype = q.question.question_type.value
            cat = q.question.category.value

            if qtype not in by_type:
                by_type[qtype] = {"total": 0, "scores": []}
            by_type[qtype]["total"] += 1
            if q.score is not None:
                by_type[qtype]["scores"].append(q.score)

            if cat not in by_category:
                by_category[cat] = {"total": 0, "scores": []}
            by_category[cat]["total"] += 1
            if q.score is not None:
                by_category[cat]["scores"].append(q.score)

        # 计算各类别的平均分
        type_averages = {}
        for qtype, data in by_type.items():
            if data["scores"]:
                type_averages[qtype] = round(sum(data["scores"]) / len(data["scores"]), 2)

        category_averages = {}
        for cat, data in by_category.items():
            if data["scores"]:
                category_averages[cat] = round(sum(data["scores"]) / len(data["scores"]), 2)

        return {
            "total_questions": total,
            "answered_questions": answered,
            "completed_questions": completed,
            "average_score": round(avg_score, 2),
            "by_question_type": type_averages,
            "by_category": category_averages
        }

    def generate_playback_report(
        self,
        session_id: str,
        date: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        生成回放报告

        Args:
            session_id: 会话ID
            date: 日期字符串

        Returns:
            回放报告字典
        """
        playback = self.replay_session(session_id, date)
        if not playback:
            return None

        # 分析薄弱环节
        weak_points = []
        strong_points = []

        # 按问题类型分析
        type_scores = playback["statistics"]["by_question_type"]
        if type_scores:
            worst_type = min(type_scores.items(), key=lambda x: x[1])
            best_type = max(type_scores.items(), key=lambda x: x[1])

            if worst_type[1] < 6.0:
                weak_points.append(f"{worst_type[0]}回答不够完整")
            if best_type[1] >= 8.0:
                strong_points.append(f"{best_type[0]}掌握良好")

        # 按类别分析
        category_scores = playback["statistics"]["by_category"]
        if category_scores:
            worst_cat = min(category_scores.items(), key=lambda x: x[1])
            best_cat = max(category_scores.items(), key=lambda x: x[1])

            if worst_cat[1] < 6.0:
                weak_points.append(f"{worst_cat[0]}需要加强")
            if best_cat[1] >= 8.0:
                strong_points.append(f"{best_cat[0]}表现出色")

        # 生成建议
        suggestions = []
        for q in playback["questions"]:
            if q["score"] is not None and q["score"] < 6.0:
                suggestions.append({
                    "question_id": q["question_id"],
                    "content": q["content"],
                    "score": q["score"],
                    "suggestion": f"建议加强对「{q['content'][:20]}...」相关知识的学习"
                })

        # 构建报告
        report = {
            "session_info": {
                "session_id": playback["session_id"],
                "department": playback["department"],
                "category": playback["category"],
                "inspector": playback["inspector"],
                "drill_date": playback.get("started_at", playback.get("created_at")),
                "total_score": playback["total_score"]
            },
            "statistics": playback["statistics"],
            "strong_points": strong_points,
            "weak_points": weak_points,
            "suggestions": suggestions[:5],  # 最多5条建议
            "questions_detail": [
                {
                    "question_id": q["question_id"],
                    "content": q["content"],
                    "user_answer": q["user_answer"],
                    "score": q["score"],
                    "feedback": q["feedback"]
                }
                for q in playback["questions"]
            ]
        }

        return report

    def compare_sessions(
        self,
        session_ids: List[str],
        dates: Optional[List[str]] = None
    ) -> Optional[Dict[str, Any]]:
        """
        对比多个演练会话

        Args:
            session_ids: 会话ID列表
            dates: 对应的日期列表

        Returns:
            对比报告
        """
        if not dates:
            dates = [None] * len(session_ids)

        sessions_data = []
        for session_id, date in zip(session_ids, dates):
            playback = self.replay_session(session_id, date)
            if playback:
                sessions_data.append(playback)

        if len(sessions_data) < 2:
            return None

        # 计算平均分对比
        avg_scores = [s["statistics"]["average_score"] for s in sessions_data]
        departments = [s["department"] for s in sessions_data]

        comparison = {
            "sessions": [
                {
                    "session_id": s["session_id"],
                    "department": s["department"],
                    "category": s["category"],
                    "average_score": s["statistics"]["average_score"],
                    "total_questions": s["statistics"]["total_questions"]
                }
                for s in sessions_data
            ],
            "average_score_change": round(avg_scores[-1] - avg_scores[0], 2) if len(avg_scores) >= 2 else 0,
            "best_session": max(sessions_data, key=lambda x: x["statistics"]["average_score"])["session_id"],
            "improvement_suggestions": []
        }

        # 生成改进建议
        if comparison["average_score_change"] < 0:
            comparison["improvement_suggestions"].append(
                "整体得分有所下降，建议加强培训"
            )
        elif comparison["average_score_change"] > 0:
            comparison["improvement_suggestions"].append(
                "整体得分有所提升，继续保持"
            )

        return comparison


class PlaybackManager:
    """回放管理器（便捷接口）"""

    def __init__(self, storage_dir: str = "data/playback"):
        """
        初始化回放管理器

        Args:
            storage_dir: 存储目录
        """
        self.storage = PlaybackStorage(storage_dir)
        self.playback = DrillPlayback(self.storage)

    def save(self, session: DrillSession) -> str:
        """保存演练会话"""
        return self.storage.save_session(session)

    def replay(self, session_id: str, date: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """回放演练"""
        return self.playback.replay_session(session_id, date)

    def generate_report(self, session_id: str, date: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """生成回放报告"""
        return self.playback.generate_playback_report(session_id, date)

    def list_history(
        self,
        department: Optional[str] = None,
        category: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        limit: int = 100
    ) -> List[Dict[str, Any]]:
        """查询历史记录"""
        dept_type = DepartmentType(department) if department else None
        cat_type = InspectionCategory(category) if category else None
        return self.storage.list_sessions(dept_type, cat_type, start_date, end_date, limit)

    def compare(self, session_ids: List[str], dates: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """对比会话"""
        return self.playback.compare_sessions(session_ids, dates)