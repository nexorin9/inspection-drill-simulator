"""
演练统计模块 - 实现演练数据统计分析
"""
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from collections import defaultdict
import json

from .models import DrillSession, InspectionCategory, DepartmentType, QuestionType


class DrillStatistics:
    """演练统计数据类"""

    def __init__(self):
        self.records: List[DrillSession] = []
        self.department_stats: Dict[str, Dict[str, Any]] = {}
        self.category_stats: Dict[str, Dict[str, Any]] = {}
        self.type_stats: Dict[str, Dict[str, Any]] = {}
        self.weak_points: List[Dict[str, Any]] = []
        self.trend_data: List[Dict[str, Any]] = []

    def add_record(self, session: DrillSession) -> None:
        """添加演练记录"""
        self.records.append(session)

    def add_records(self, sessions: List[DrillSession]) -> None:
        """批量添加演练记录"""
        self.records.extend(sessions)

    def calculate_department_stats(self) -> Dict[str, Dict[str, Any]]:
        """计算科室统计数据"""
        dept_data = defaultdict(lambda: {
            'total': 0,
            'scores': [],
            'pass_count': 0,
            'excellent_count': 0,
            'categories': defaultdict(lambda: {'total': 0, 'scores': []})
        })

        for session in self.records:
            dept = session.department.value
            dept_data[dept]['total'] += 1

            if session.total_score is not None:
                dept_data[dept]['scores'].append(session.total_score)
                if session.total_score >= session.questions[0].question.scoring_standard.pass_score if session.questions else False:
                    dept_data[dept]['pass_count'] += 1
                if session.total_score >= session.questions[0].question.scoring_standard.excellent_score if session.questions else False:
                    dept_data[dept]['excellent_count'] += 1

            # 分类统计
            cat = session.category.value
            dept_data[dept]['categories'][cat]['total'] += 1
            if session.total_score is not None:
                dept_data[dept]['categories'][cat]['scores'].append(session.total_score)

        # 计算汇总统计
        result = {}
        for dept, data in dept_data.items():
            scores = data['scores']
            result[dept] = {
                'total': data['total'],
                'avg_score': round(sum(scores) / len(scores), 2) if scores else 0,
                'max_score': max(scores) if scores else 0,
                'min_score': min(scores) if scores else 0,
                'pass_rate': round(data['pass_count'] / data['total'], 2) if data['total'] > 0 else 0,
                'excellent_rate': round(data['excellent_count'] / data['total'], 2) if data['total'] > 0 else 0,
                'category_details': {}
            }

            # 分类详情
            for cat, cat_data in data['categories'].items():
                cat_scores = cat_data['scores']
                result[dept]['category_details'][cat] = {
                    'total': cat_data['total'],
                    'avg_score': round(sum(cat_scores) / len(cat_scores), 2) if cat_scores else 0
                }

        self.department_stats = result
        return result

    def calculate_category_stats(self) -> Dict[str, Dict[str, Any]]:
        """计算检查类别统计数据"""
        cat_data = defaultdict(lambda: {
            'total': 0,
            'scores': [],
            'question_counts': defaultdict(lambda: {'total': 0, 'correct': 0})
        })

        for session in self.records:
            cat = session.category.value
            cat_data[cat]['total'] += 1

            if session.total_score is not None:
                cat_data[cat]['scores'].append(session.total_score)

            # 问题类型正确率
            for dq in session.questions:
                q_type = dq.question.question_type.value
                cat_data[cat]['question_counts'][q_type]['total'] += 1
                if dq.score is not None and dq.score >= 6.0:
                    cat_data[cat]['question_counts'][q_type]['correct'] += 1

        # 计算汇总统计
        result = {}
        for cat, data in cat_data.items():
            scores = data['scores']
            result[cat] = {
                'total': data['total'],
                'avg_score': round(sum(scores) / len(scores), 2) if scores else 0,
                'max_score': max(scores) if scores else 0,
                'min_score': min(scores) if scores else 0,
                'question_type_details': {}
            }

            # 问题类型详情
            for q_type, q_data in data['question_counts'].items():
                correct_rate = round(q_data['correct'] / q_data['total'], 2) if q_data['total'] > 0 else 0
                result[cat]['question_type_details'][q_type] = {
                    'total': q_data['total'],
                    'correct': q_data['correct'],
                    'correct_rate': correct_rate
                }

        self.category_stats = result
        return result

    def calculate_question_type_stats(self) -> Dict[str, Dict[str, Any]]:
        """计算问题类型统计数据"""
        type_data = defaultdict(lambda: {
            'total': 0,
            'correct': 0,
            'scores': []
        })

        for session in self.records:
            for dq in session.questions:
                q_type = dq.question.question_type.value
                type_data[q_type]['total'] += 1

                if dq.score is not None:
                    type_data[q_type]['scores'].append(dq.score)
                    if dq.score >= 6.0:
                        type_data[q_type]['correct'] += 1

        # 计算汇总统计
        result = {}
        for q_type, data in type_data.items():
            scores = data['scores']
            correct_rate = round(data['correct'] / data['total'], 2) if data['total'] > 0 else 0
            result[q_type] = {
                'total': data['total'],
                'correct': data['correct'],
                'correct_rate': correct_rate,
                'avg_score': round(sum(scores) / len(scores), 2) if scores else 0,
                'max_score': max(scores) if scores else 0,
                'min_score': min(scores) if scores else 0
            }

        self.type_stats = result
        return result

    def identify_weak_points(
        self,
        min_test_count: int = 5
    ) -> List[Dict[str, Any]]:
        """识别薄弱环节"""
        point_stats = defaultdict(lambda: {
            'total': 0,
            'correct': 0,
            'total_score': 0,
            'questions': []
        })

        for session in self.records:
            for dq in session.questions:
                for ap in dq.question.answer_points:
                    if ap.is_mandatory:
                        point_key = ap.content[:20]  # 使用前20字符作为键
                        point_stats[point_key]['total'] += 1
                        point_stats[point_key]['questions'].append(dq.question.id)

                        if dq.score is not None:
                            point_stats[point_key]['total_score'] += dq.score
                            if dq.score >= 6.0:
                                point_stats[point_key]['correct'] += 1

        # 计算薄弱点
        weak_points = []
        for point, data in point_stats.items():
            if data['total'] >= min_test_count:
                correct_rate = data['correct'] / data['total']
                avg_score = data['total_score'] / data['total'] if data['total'] > 0 else 0
                if correct_rate < 0.7 or avg_score < 7.0:
                    weak_points.append({
                        'point': point,
                        'correct_rate': round(correct_rate, 2),
                        'avg_score': round(avg_score, 2),
                        'times_tested': data['total'],
                        'correct_count': data['correct'],
                        'question_ids': list(set(data['questions']))
                    })

        # 按正确率排序
        weak_points.sort(key=lambda x: x['correct_rate'])
        self.weak_points = weak_points
        return weak_points

    def calculate_trend(
        self,
        days: int = 7
    ) -> List[Dict[str, Any]]:
        """计算趋势数据"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)

        trend_data = []
        current_date = start_date

        while current_date <= end_date:
            date_str = current_date.strftime('%Y-%m-%d')
            day_records = [
                s for s in self.records
                if s.created_at and s.created_at.date() == current_date.date()
            ]

            scores = [s.total_score for s in day_records if s.total_score is not None]

            trend_data.append({
                'date': date_str,
                'drills': len(day_records),
                'avg_score': round(sum(scores) / len(scores), 2) if scores else 0,
                'max_score': max(scores) if scores else 0,
                'pass_rate': round(
                    sum(1 for s in day_records if s.total_score and s.total_score >= 6.0) /
                    len(day_records), 2
                ) if day_records else 0
            })

            current_date += timedelta(days=1)

        self.trend_data = trend_data
        return trend_data

    def generate_summary_report(self) -> Dict[str, Any]:
        """生成汇总报告"""
        dept_stats = self.calculate_department_stats()
        cat_stats = self.calculate_category_stats()
        type_stats = self.calculate_question_type_stats()
        weak_points = self.identify_weak_points()
        trend = self.calculate_trend()

        # 计算总体统计
        all_scores = [s.total_score for s in self.records if s.total_score is not None]

        # 找出最强和最弱的科室
        dept_avg_scores = {dept: data['avg_score'] for dept, data in dept_stats.items()}
        strongest_dept = max(dept_avg_scores.items(), key=lambda x: x[1]) if dept_avg_scores else ('', 0)
        weakest_dept = min(dept_avg_scores.items(), key=lambda x: x[1]) if dept_avg_scores else ('', 0)

        # 找出最强和最弱的类别
        cat_avg_scores = {cat: data['avg_score'] for cat, data in cat_stats.items()}
        strongest_cat = max(cat_avg_scores.items(), key=lambda x: x[1]) if cat_avg_scores else ('', 0)
        weakest_cat = min(cat_avg_scores.items(), key=lambda x: x[1]) if cat_avg_scores else ('', 0)

        return {
            'overall': {
                'total_drills': len(self.records),
                'total_questions': sum(len(s.questions) for s in self.records),
                'avg_score': round(sum(all_scores) / len(all_scores), 2) if all_scores else 0,
                'pass_rate': round(
                    sum(1 for s in self.records if s.total_score and s.total_score >= 6.0) /
                    len(self.records), 2
                ) if self.records else 0,
                'generated_at': datetime.now().isoformat()
            },
            'department_stats': dept_stats,
            'category_stats': cat_stats,
            'question_type_stats': type_stats,
            'weak_points': weak_points[:10],  # 只返回前10个
            'trend': trend,
            'highlights': {
                'strongest_department': {
                    'name': strongest_dept[0],
                    'avg_score': strongest_dept[1]
                },
                'weakest_department': {
                    'name': weakest_dept[0],
                    'avg_score': weakest_dept[1]
                },
                'strongest_category': {
                    'name': strongest_cat[0],
                    'avg_score': strongest_cat[1]
                },
                'weakest_category': {
                    'name': weakest_cat[0],
                    'avg_score': weakest_cat[1]
                }
            },
            'improvement_suggestions': self._generate_suggestions(weak_points, weakest_dept, weakest_cat)
        }

    def _generate_suggestions(
        self,
        weak_points: List[Dict[str, Any]],
        weakest_dept: tuple,
        weakest_cat: tuple
    ) -> List[str]:
        """生成改进建议"""
        suggestions = []

        if weak_points:
            suggestions.append(
                f"建议加强对以下知识点的培训：{', '.join([w['point'] for w in weak_points[:3]])}"
            )

        if weakest_dept[0]:
            suggestions.append(
                f"建议关注{weakest_dept[0]}科室的演练培训，提升平均分至{weakest_dept[1] + 1:.1f}分以上"
            )

        if weakest_cat[0]:
            suggestions.append(
                f"建议针对{weakest_cat[0]}类别增加练习，重点提升该类别得分"
            )

        if len(weak_points) > 5:
            suggestions.append(
                "总体薄弱环节较多，建议系统性地开展专项培训和演练"
            )

        return suggestions


class StatisticsManager:
    """统计管理器"""

    def __init__(self):
        self.statistics = DrillStatistics()

    def load_from_sessions(self, sessions: List[DrillSession]) -> None:
        """从会话加载统计数据"""
        self.statistics.add_records(sessions)

    def get_summary_report(self) -> Dict[str, Any]:
        """获取汇总报告"""
        return self.statistics.generate_summary_report()

    def get_department_report(self, department: DepartmentType) -> Dict[str, Any]:
        """获取科室统计报告"""
        dept_stats = self.statistics.calculate_department_stats()
        return dept_stats.get(department.value, {})

    def get_category_report(self, category: InspectionCategory) -> Dict[str, Any]:
        """获取类别统计报告"""
        cat_stats = self.statistics.calculate_category_stats()
        return cat_stats.get(category.value, {})

    def export_to_json(self) -> str:
        """导出为 JSON 字符串"""
        return json.dumps(
            self.statistics.generate_summary_report(),
            ensure_ascii=False,
            indent=2
        )