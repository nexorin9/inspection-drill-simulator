"""
测试数据生成脚本 - 用于生成随机演练数据，便于验证功能
"""
import random
import sys
import os
from datetime import datetime, timedelta
from typing import List, Dict, Any

# 添加项目根目录到路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.models import (
    DepartmentType, InspectionCategory, QuestionType,
    DrillSession, DrillQuestion, Question
)
from src.rule_engine import QuestionBank, DrillRuleEngine
from src.scorer import Scorer


class TestDataGenerator:
    """测试数据生成器"""

    def __init__(self):
        self.question_bank = QuestionBank()
        self.question_bank.load_from_yaml(
            os.path.join(os.path.dirname(__file__), '..', 'data', 'question_bank.yaml')
        )
        self.rule_engine = DrillRuleEngine(self.question_bank)
        self.scorer = Scorer()
        # 常见模拟回答模板
        self.answer_templates = {
            QuestionType.PROFESSIONAL_KNOWLEDGE: [
                "根据相关制度规定，我们科室严格执行{point}的要求，在日常工作中...",
                "关于这个问题，我们严格按照{regulation}执行，确保...",
                "我们科室在{person}的带领下，坚持{practice}，取得了良好效果...",
            ],
            QuestionType.SYSTEM_PROCESS: [
                "我们的流程是：发现问题后第一时间{p1}，然后{p2}，最后{p3}...",
                "按照医院制度要求，我们实行{p1}管理，明确{p2}责任...",
                "针对这项工作，我们建立了{p1}机制，包括{p2}和{p3}...",
            ],
            QuestionType.EMERGENCY_HANDLING: [
                "发生紧急情况时，我们立即{p1}，同时{p2}，确保{p3}...",
                "应急处理流程：第一时间{p1}，启动{p2}，联系{p3}...",
                "我们会按照应急预案，迅速{p1}，协调{p2}，保障{p3}...",
            ],
            QuestionType.INFORMED_CONSENT: [
                "在实施前，我们充分告知患者{p1}，签署{p2}，确认{p3}...",
                "知情同意流程：说明{p1}、签署{p2}、记录{p3}...",
                "我们严格落实知情告知，确保患者了解{p1}和{p2}...",
            ],
        }

    def generate_random_department(self) -> DepartmentType:
        """生成随机科室"""
        departments = list(DepartmentType)
        return random.choice(departments)

    def generate_random_category(self) -> InspectionCategory:
        """生成随机检查类别"""
        categories = list(InspectionCategory)
        return random.choice(categories)

    def generate_mock_answer(self, question: Question) -> str:
        """根据问题类型生成模拟回答"""
        template_pool = self.answer_templates.get(
            question.question_type,
            ["按照医院相关规定和科室工作流程，我们认真落实..."]
        )

        template = random.choice(template_pool)

        # 根据问题类型填充模板
        placeholders = {
            'point': '医疗质量核心制度',
            'regulation': '《医疗质量管理办法》',
            'person': '科主任',
            'practice': '日常质控工作',
            'p1': '报告',
            'p2': '协调',
            'p3': '整改',
        }

        answer = template
        for key, value in placeholders.items():
            if f'{{{key}}}' in answer:
                answer = answer.replace(f'{{{key}}}', value)

        return answer

    def generate_batch_drill_data(
        self,
        num_sessions: int = 10,
        questions_per_session: int = 5
    ) -> List[DrillSession]:
        """生成批量演练数据"""
        sessions = []

        for i in range(num_sessions):
            session = self.create_test_session(
                session_id=f"TEST-{i+1:04d}",
                num_questions=questions_per_session
            )
            sessions.append(session)

        return sessions

    def create_test_session(
        self,
        session_id: str,
        num_questions: int = 5
    ) -> DrillSession:
        """创建单个测试演练会话"""
        department = self.generate_random_department()
        category = self.generate_random_category()

        session = DrillSession(
            id=session_id,
            department=department,
            category=category,
            inspector="模拟检查员"
        )
        session.start()

        # 使用规则引擎抽取问题
        questions = self.rule_engine.select_questions(
            department_type=department,
            category=category,
            num=num_questions
        )

        for q in questions:
            drill_q = DrillQuestion(question=q)
            # 模拟回答
            mock_answer = self.generate_mock_answer(q)
            drill_q.mark_answered(mock_answer)
            # 计算得分
            drill_q_for_score = DrillQuestion(question=q)
            drill_q_for_score.mark_answered(mock_answer)
            score_result = self.scorer.score_answer(mock_answer, drill_q_for_score)
            drill_q.score = score_result['score']
            drill_q.feedback = score_result['feedback']
            session.questions.append(drill_q)

        # 计算总分
        total = sum(dq.score for dq in session.questions if dq.score is not None)
        session.finish(total / len(session.questions) if session.questions else 0)

        return session

    def generate_stats_data(self) -> Dict[str, Any]:
        """生成统计数据"""
        # 生成最近30天的演练统计数据
        stats = {
            'period': '最近30天',
            'total_drills': random.randint(50, 100),
            'department_stats': {},
            'category_stats': {},
            'trend': []
        }

        # 科室统计
        for dept in list(DepartmentType)[:8]:  # 取前8个科室
            stats['department_stats'][dept.value] = {
                'total': random.randint(5, 20),
                'avg_score': round(random.uniform(6.0, 9.5), 1),
                'pass_rate': round(random.uniform(0.7, 1.0), 2)
            }

        # 类别统计
        for cat in list(InspectionCategory):
            stats['category_stats'][cat.value] = {
                'total': random.randint(10, 30),
                'avg_score': round(random.uniform(6.0, 9.5), 1),
                'correct_rate': round(random.uniform(0.6, 0.95), 2)
            }

        # 趋势数据（最近7天）
        for i in range(7):
            date = datetime.now() - timedelta(days=6-i)
            stats['trend'].append({
                'date': date.strftime('%Y-%m-%d'),
                'drills': random.randint(5, 15),
                'avg_score': round(random.uniform(7.0, 9.0), 1)
            })

        return stats

    def generate_weak_points_report(self) -> Dict[str, Any]:
        """生成薄弱环节报告"""
        return {
            'overall_weak_points': [
                {'point': '应急流程', 'correct_rate': 0.65, 'times_tested': 45},
                {'point': '抗菌药物管理', 'correct_rate': 0.68, 'times_tested': 38},
                {'point': '院感暴发报告', 'correct_rate': 0.72, 'times_tested': 30},
            ],
            'department_weak_points': {
                '内科': ['多重耐药菌防控', '药品不良反应报告'],
                '外科': ['手术安全核查', '输血管理'],
                '急诊科': ['急危重患者转运', '急救设备管理'],
            },
            'suggestions': [
                '建议加强对急诊科应急流程的培训和演练',
                '建议药剂科定期开展抗菌药物使用点评',
                '建议院感科制作院感暴发报告流程口袋书',
            ]
        }


def main():
    """主函数"""
    import argparse
    import json

    parser = argparse.ArgumentParser(description='生成测试数据')
    parser.add_argument('--sessions', '-n', type=int, default=5,
                        help='生成演练会话数量')
    parser.add_argument('--questions', '-q', type=int, default=5,
                        help='每个会话的问题数')
    parser.add_argument('--output', '-o', type=str, default=None,
                        help='输出文件路径（JSON格式）')
    parser.add_argument('--stats', action='store_true',
                        help='生成统计数据')

    args = parser.parse_args()

    generator = TestDataGenerator()

    if args.stats:
        # 生成统计数据
        result = {
            'stats': generator.generate_stats_data(),
            'weak_points': generator.generate_weak_points_report()
        }
    else:
        # 生成演练数据
        sessions = generator.generate_batch_drill_data(
            num_sessions=args.sessions,
            questions_per_session=args.questions
        )
        result = {
            'sessions': [s.to_dict() for s in sessions],
            'summary': {
                'total_sessions': len(sessions),
                'total_questions': sum(len(s.questions) for s in sessions),
                'avg_score': round(
                    sum(s.total_score for s in sessions if s.total_score) / len(sessions)
                    if sessions else 0, 2
                )
            }
        }

    output = json.dumps(result, ensure_ascii=False, indent=2)

    if args.output:
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(output)
        print(f'测试数据已生成并保存到: {args.output}')
    else:
        print(output)


if __name__ == '__main__':
    main()