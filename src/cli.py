"""
CLI接口 - 命令行界面，支持选择科室和检查类别开始演练
"""
import sys
import os
import json
import yaml
from typing import Optional, List
from datetime import datetime

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.models import (
    DepartmentType, InspectionCategory, QuestionType,
    DrillSession, DrillQuestion, Question, AnswerPoint,
    DifficultyLevel
)
from src.rule_engine import QuestionBank, DrillRuleEngine
from src.response_generator import ResponseGenerator


class DrillCLI:
    """演练命令行界面"""

    def __init__(self, question_bank_path: Optional[str] = None):
        self.question_bank = QuestionBank()
        self.response_generator = ResponseGenerator()
        self.rule_engine = DrillRuleEngine(self.question_bank)

        # 加载题库
        if question_bank_path is None:
            question_bank_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "data", "question_bank.yaml"
            )

        if os.path.exists(question_bank_path):
            self.question_bank.load_from_yaml(question_bank_path)
        else:
            self._load_sample_questions()

        self.current_session: Optional[DrillSession] = None

    def _load_sample_questions(self):
        """加载示例问题（当题库文件不存在时）"""
        from src.models import Question, AnswerPoint, DifficultyLevel

        sample_questions = [
            {
                "id": "q001",
                "content": "请简述危急值报告制度的主要内容",
                "question_type": "制度流程",
                "category": "医疗质量",
                "department_types": ["内科", "外科", "急诊科"],
                "difficulty": "中等",
                "answer_points": [
                    {"content": "接到危急值报告后应立即复述确认", "keywords": ["复述确认", "记录"], "weight": 1.0, "is_mandatory": True},
                    {"content": "立即通知相关医护人员", "keywords": ["通知", "医护"], "weight": 1.0, "is_mandatory": True},
                    {"content": "及时给予患者适当处理", "keywords": ["处理", "救治"], "weight": 1.0, "is_mandatory": True},
                    {"content": "做好记录和追踪", "keywords": ["记录", "追踪"], "weight": 0.8, "is_mandatory": False}
                ],
                "related_regulations": ["《医疗质量管理办法》", "《危急值报告制度》"]
            },
            {
                "id": "q002",
                "content": "住院患者发生跌倒后的应急处理流程是什么？",
                "question_type": "应急处理",
                "category": "护理管理",
                "department_types": ["内科", "外科", "儿科", "妇产科"],
                "difficulty": "中等",
                "answer_points": [
                    {"content": "立即评估患者伤情", "keywords": ["评估", "伤情"], "weight": 1.0, "is_mandatory": True},
                    {"content": "通知医生并遵医嘱处理", "keywords": ["通知医生", "遵医嘱"], "weight": 1.0, "is_mandatory": True},
                    {"content": "记录跌倒经过", "keywords": ["记录", "经过"], "weight": 1.0, "is_mandatory": True},
                    {"content": "上报不良事件", "keywords": ["上报", "不良事件"], "weight": 0.8, "is_mandatory": False},
                    {"content": "加强巡视和防护", "keywords": ["巡视", "防护"], "weight": 0.8, "is_mandatory": False}
                ],
                "related_regulations": ["《护理不良事件报告制度》", "《患者跌倒防范措施》"]
            },
            {
                "id": "q003",
                "content": "麻醉药品管理的“五专”制度是指什么？",
                "question_type": "专业知识",
                "category": "药事管理",
                "department_types": ["药剂科", "急诊科", "外科"],
                "difficulty": "简单",
                "answer_points": [
                    {"content": "专人负责", "keywords": ["专人"], "weight": 1.0, "is_mandatory": True},
                    {"content": "专用账册", "keywords": ["专用账册"], "weight": 1.0, "is_mandatory": True},
                    {"content": "专用处方", "keywords": ["专用处方"], "weight": 1.0, "is_mandatory": True},
                    {"content": "专柜储存", "keywords": ["专柜"], "weight": 1.0, "is_mandatory": True},
                    {"content": "专册登记", "keywords": ["专册登记"], "weight": 1.0, "is_mandatory": True}
                ],
                "related_regulations": ["《麻醉药品和精神药品管理条例》"]
            },
            {
                "id": "q004",
                "content": "院感爆发事件的上报流程是什么？",
                "question_type": "应急处理",
                "category": "院感防控",
                "department_types": ["质控办", "院感科", "护理部"],
                "difficulty": "困难",
                "answer_points": [
                    {"content": "立即隔离相关患者", "keywords": ["隔离"], "weight": 1.0, "is_mandatory": True},
                    {"content": "报告院感科", "keywords": ["报告院感科"], "weight": 1.0, "is_mandatory": True},
                    {"content": "协助流行病学调查", "keywords": ["流行病学调查"], "weight": 1.0, "is_mandatory": True},
                    {"content": "采取控制措施", "keywords": ["控制措施"], "weight": 0.8, "is_mandatory": False},
                    {"content": "总结经验教训", "keywords": ["总结"], "weight": 0.5, "is_mandatory": False}
                ],
                "related_regulations": ["《医院感染管理办法》", "《院感爆发报告制度》"]
            },
            {
                "id": "q005",
                "content": "病案首页主要诊断选择的原则是什么？",
                "question_type": "专业知识",
                "category": "病案管理",
                "department_types": ["病案室", "内科", "外科"],
                "difficulty": "中等",
                "answer_points": [
                    {"content": "选择对患者健康危害最大", "keywords": ["危害最大"], "weight": 1.0, "is_mandatory": True},
                    {"content": "消耗医疗资源最多", "keywords": ["消耗资源"], "weight": 1.0, "is_mandatory": True},
                    {"content": "住院时间最长", "keywords": ["住院时间"], "weight": 1.0, "is_mandatory": True},
                    {"content": "主要手术不应作为主要诊断", "keywords": ["主要手术"], "weight": 0.8, "is_mandatory": False}
                ],
                "related_regulations": ["《病历书写规范》", "《DRG分组方案》"]
            },
            {
                "id": "q006",
                "content": "临床路径变异时应该如何处理？",
                "question_type": "制度流程",
                "category": "临床路径",
                "department_types": ["内科", "外科"],
                "difficulty": "中等",
                "answer_points": [
                    {"content": "分析变异原因", "keywords": ["分析", "变异原因"], "weight": 1.0, "is_mandatory": True},
                    {"content": "记录变异情况", "keywords": ["记录", "变异"], "weight": 1.0, "is_mandatory": True},
                    {"content": "及时调整治疗方案", "keywords": ["调整", "方案"], "weight": 1.0, "is_mandatory": True},
                    {"content": "报告变异并持续改进", "keywords": ["报告", "改进"], "weight": 0.8, "is_mandatory": False}
                ],
                "related_regulations": ["《临床路径管理规范》"]
            }
        ]

        self.question_bank.load_from_dict({"questions": sample_questions})

    def print_banner(self):
        """打印横幅"""
        banner = """
╔══════════════════════════════════════════════════════════════╗
║                  迎检演练话术生成器                           ║
║          Inspection Drill Simulator v1.0                     ║
╚══════════════════════════════════════════════════════════════╝
"""
        print(banner)

    def print_menu(self, title: str, items: List[tuple], prompt: str = "请选择") -> int:
        """打印菜单并获取选择"""
        print(f"\n{title}")
        print("=" * 50)
        for i, (key, _) in enumerate(items, 1):
            print(f"  {i}. {key}")
        print("=" * 50)

        while True:
            try:
                choice = input(f"\n{prompt} (1-{len(items)}): ").strip()
                idx = int(choice) - 1
                if 0 <= idx < len(items):
                    return idx
                print("无效选择，请重新输入")
            except ValueError:
                print("请输入数字")

    def select_department(self) -> DepartmentType:
        """选择科室"""
        departments = [
            ("内科", DepartmentType.INTERNAL_MEDICINE),
            ("外科", DepartmentType.SURGERY),
            ("急诊科", DepartmentType.EMERGENCY),
            ("重症医学科", DepartmentType.ICU),
            ("儿科", DepartmentType.PEDIATRICS),
            ("妇产科", DepartmentType.OBSTETRICS),
            ("神经内科", DepartmentType.NEUROLOGY),
            ("心血管内科", DepartmentType.CARDIOLOGY),
            ("肿瘤科", DepartmentType.ONCOLOGY),
            ("中医科", DepartmentType.TRADITIONAL_CHINESE),
            ("放射科", DepartmentType.RADIOLOGY),
            ("检验科", DepartmentType.LABORATORY),
            ("药剂科", DepartmentType.PHARMACY),
            ("护理部", DepartmentType.NURSING),
            ("病案室", DepartmentType.MEDICAL_RECORD),
            ("质控办", DepartmentType.QUALITY_CONTROL),
            ("院感科", DepartmentType.INFECTION_MANAGEMENT),
        ]

        idx = self.print_menu("选择科室", departments, "请选择科室")
        return departments[idx][1]

    def select_category(self) -> InspectionCategory:
        """选择检查类别"""
        categories = [
            ("医疗质量", InspectionCategory.MEDICAL_QUALITY),
            ("护理管理", InspectionCategory.NURSING_MANAGEMENT),
            ("药事管理", InspectionCategory.PHARMACY_MANAGEMENT),
            ("院感防控", InspectionCategory.INFECTION_CONTROL),
            ("临床路径", InspectionCategory.CLINICAL_PATHWAY),
            ("病案管理", InspectionCategory.MEDICAL_RECORD),
        ]

        idx = self.print_menu("选择检查类别", categories, "请选择检查类别")
        return categories[idx][1]

    def select_question_count(self) -> int:
        """选择题目数量"""
        counts = [(str(i), i) for i in [3, 5, 8, 10]]

        print("\n选择题目数量")
        print("=" * 50)
        for i, (key, _) in enumerate(counts, 1):
            print(f"  {i}. {key} 道题")
        print("=" * 50)

        while True:
            try:
                choice = input("\n请选择题目数量 (1-4): ").strip()
                idx = int(choice) - 1
                if 0 <= idx < len(counts):
                    return counts[idx][1]
                print("无效选择，请重新输入")
            except ValueError:
                print("请输入数字")

    def run_drill(self):
        """运行演练"""
        print("\n" + "=" * 50)
        print("开始演练配置...")
        print("=" * 50)

        # 选择科室
        department = self.select_department()
        print(f"\n已选择科室: {department.value}")

        # 选择检查类别
        category = self.select_category()
        print(f"已选择检查类别: {category.value}")

        # 选择题目数量
        num_questions = self.select_question_count()
        print(f"已选择题目数量: {num_questions} 道")

        # 创建演练会话
        print("\n正在创建演练会话...")
        self.current_session = self.rule_engine.create_session(
            department=department,
            category=category,
            num_questions=num_questions
        )
        self.current_session.start()

        print(f"\n演练会话已创建: {self.current_session.id}")
        print(f"科室: {self.current_session.department.value}")
        print(f"检查类别: {self.current_session.category.value}")
        print(f"题目数量: {len(self.current_session.questions)}")
        print("\n" + "=" * 50)
        print("开始演练！请认真思考后作答")
        print("=" * 50)

        # 开始问答
        for i, dq in enumerate(self.current_session.questions, 1):
            print(f"\n【第 {i} / {len(self.current_session.questions)} 题】")
            print(f"问题类型: {dq.question.question_type.value}")
            print(f"难度: {dq.question.difficulty.value}")
            print(f"\n{dq.question.content}")

            if dq.question.related_regulations:
                print(f"\n参考法规: {'、'.join(dq.question.related_regulations[:2])}")

            # 显示提示
            if dq.question.tips:
                print(f"\n提示: {'；'.join(dq.question.tips[:2])}")

            print("\n" + "-" * 50)
            answer = input("请输入您的回答（直接回车查看参考答案）:\n")

            if not answer.strip():
                print("\n【参考答案】")
                reference = self.response_generator.generate_response(dq.question, include_hints=False)
                print(reference)
                answer = input("\n按回车继续，或输入您的回答后回车...")
                if not answer.strip():
                    answer = "[参考回答]"

            # 标记问题已回答
            self.rule_engine.mark_question_answered(
                session_id=self.current_session.id,
                question_id=dq.question.id,
                answer=answer
            )

            # 计算得分
            key_points = self.response_generator.extract_key_points(answer, dq.question)
            coverage = key_points["coverage_rate"]

            if coverage >= 0.8:
                score = 90 + int(coverage * 10)
            elif coverage >= 0.6:
                score = 75 + int((coverage - 0.6) * 50)
            elif coverage >= 0.4:
                score = 60 + int((coverage - 0.4) * 75)
            else:
                score = int(coverage * 150)

            dq.score = min(score, 100)
            print(f"\n【得分估算】{dq.score} 分")
            print(f"要点覆盖率: {coverage*100:.1f}%")

            if key_points["missing"]:
                print("未覆盖要点:")
                for mp in key_points["missing"][:3]:
                    print(f"  - {mp['content']}")

        # 完成演练
        total_score = sum(dq.score or 0 for dq in self.current_session.questions) / len(self.current_session.questions)
        self.current_session.finish(total_score)

        self.print_report()

    def print_report(self):
        """打印演练报告"""
        if not self.current_session:
            return

        session = self.current_session
        print("\n" + "=" * 60)
        print("                     演 练 报 告")
        print("=" * 60)

        print(f"\n演练ID: {session.id}")
        print(f"科室: {session.department.value}")
        print(f"检查类别: {session.category.value}")
        print(f"总题目数: {len(session.questions)}")

        if session.started_at and session.finished_at:
            duration = (session.finished_at - session.started_at).total_seconds()
            print(f"用时: {int(duration // 60)}分{int(duration % 60)}秒")

        print("\n" + "-" * 60)
        print("                        分项得分")
        print("-" * 60)

        for i, dq in enumerate(session.questions, 1):
            status_icon = "✓" if dq.is_answered else "✗"
            print(f"\n{i}. {status_icon} {dq.question.content[:30]}...")
            print(f"   得分: {dq.score or 0} 分")

        print("\n" + "-" * 60)
        print("                        总评")
        print("-" * 60)

        avg_score = session.total_score or 0
        if avg_score >= 90:
            grade = "优秀"
        elif avg_score >= 75:
            grade = "良好"
        elif avg_score >= 60:
            grade = "及格"
        else:
            grade = "需加强"

        print(f"\n综合得分: {avg_score:.1f} 分 ({grade})")

        # 统计各类型题目得分
        type_scores = {}
        for dq in session.questions:
            qt = dq.question.question_type.value
            if qt not in type_scores:
                type_scores[qt] = []
            type_scores[qt].append(dq.score or 0)

        if type_scores:
            print("\n按问题类型统计:")
            for qt, scores in type_scores.items():
                avg = sum(scores) / len(scores)
                print(f"  {qt}: {avg:.1f} 分")

        # 改进建议
        print("\n" + "-" * 60)
        print("                        改进建议")
        print("-" * 60)

        low_score_questions = [dq for dq in session.questions if (dq.score or 0) < 75]
        if low_score_questions:
            print("\n以下题目需要加强练习:")
            for dq in low_score_questions:
                print(f"  - {dq.question.question_type.value}: {dq.question.content[:40]}...")
                if dq.question.related_regulations:
                    print(f"    相关法规: {dq.question.related_regulations[0]}")
        else:
            print("\n整体表现良好！继续保持。")

        print("\n" + "=" * 60)
        print("感谢使用迎检演练话术生成器！")
        print("=" * 60)

    def export_report(self, output_path: str = None):
        """导出演练报告"""
        if not self.current_session:
            print("没有可导出的演练报告")
            return

        if output_path is None:
            output_path = f"drill_report_{self.current_session.id}.json"

        report_data = {
            "session_info": self.current_session.to_dict(),
            "report_summary": {
                "total_questions": len(self.current_session.questions),
                "answered": sum(1 for dq in self.current_session.questions if dq.is_answered),
                "average_score": self.current_session.total_score or 0
            }
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)

        print(f"报告已导出到: {output_path}")

    def show_statistics(self):
        """显示题库统计"""
        stats = self.question_bank.get_statistics()
        print("\n题库统计信息")
        print("=" * 50)
        print(f"总题数: {stats['total']}")

        print("\n按检查类别:")
        for cat, count in stats.get('by_category', {}).items():
            print(f"  {cat}: {count} 题")

        print("\n按问题类型:")
        for qt, count in stats.get('by_type', {}).items():
            print(f"  {qt}: {count} 题")

    def list_questions(self, category_filter: str = None, type_filter: str = None):
        """列出题库中的所有题目"""
        questions = self.question_bank.questions

        if category_filter:
            questions = [q for q in questions if q.category.value == category_filter]
        if type_filter:
            questions = [q for q in questions if q.question_type.value == type_filter]

        if not questions:
            print("没有找到匹配的题目")
            return

        print(f"\n题目列表（共 {len(questions)} 题）")
        print("=" * 70)
        for i, q in enumerate(questions, 1):
            print(f"\n{i}. [{q.category.value}] [{q.question_type.value}] [{q.difficulty.value}]")
            print(f"   ID: {q.id}")
            print(f"   问题: {q.content[:60]}{'...' if len(q.content) > 60 else ''}")
            print(f"   要点数: {len(q.answer_points)} | 适用科室: {', '.join(d.value for d in q.department_types[:3])}{'...' if len(q.department_types) > 3 else ''}")

    def add_question(self):
        """添加新题目"""
        print("\n添加新题目")
        print("=" * 50)

        q_id = input("题目ID（唯一标识，如 q001）: ").strip()
        if not q_id:
            print("题目ID不能为空")
            return

        if self.question_bank.get_question_by_id(q_id):
            print(f"题目ID {q_id} 已存在，请使用其他ID")
            return

        content = input("题目内容: ").strip()
        if not content:
            print("题目内容不能为空")
            return

        print("\n问题类型:")
        qt_items = [(qt.value, qt) for qt in QuestionType]
        for i, (name, _) in enumerate(qt_items, 1):
            print(f"  {i}. {name}")
        while True:
            try:
                qt_choice = input("请选择 (1-4): ").strip()
                qt_idx = int(qt_choice) - 1
                if 0 <= qt_idx < len(qt_items):
                    question_type = qt_items[qt_idx][1]
                    break
                print("无效选择")
            except ValueError:
                print("请输入数字")

        print("\n检查类别:")
        cat_items = [(c.value, c) for c in InspectionCategory]
        for i, (name, _) in enumerate(cat_items, 1):
            print(f"  {i}. {name}")
        while True:
            try:
                cat_choice = input("请选择 (1-6): ").strip()
                cat_idx = int(cat_choice) - 1
                if 0 <= cat_idx < len(cat_items):
                    category = cat_items[cat_idx][1]
                    break
                print("无效选择")
            except ValueError:
                print("请输入数字")

        print("\n难度等级:")
        diff_items = [(d.value, d) for d in DifficultyLevel]
        for i, (name, _) in enumerate(diff_items, 1):
            print(f"  {i}. {name}")
        while True:
            try:
                diff_choice = input("请选择 (1-3): ").strip()
                diff_idx = int(diff_choice) - 1
                if 0 <= diff_idx < len(diff_items):
                    difficulty = diff_items[diff_idx][1]
                    break
                print("无效选择")
            except ValueError:
                print("请输入数字")

        print("\n适用科室（输入编号，多个用逗号分隔，如 1,2,3）:")
        dept_items = [(d.value, d) for d in DepartmentType]
        for i, (name, _) in enumerate(dept_items, 1):
            print(f"  {i}. {name}")
        dept_choices = input("请选择: ").strip()
        try:
            dept_indices = [int(x.strip()) - 1 for x in dept_choices.split(",")]
            department_types = [dept_items[i][1] for i in dept_indices if 0 <= i < len(dept_items)]
        except ValueError:
            print("无效选择，跳过科室设置")
            department_types = []

        print("\n添加答案要点（输入空行结束）:")
        answer_points = []
        while True:
            ap_content = input(f"  要点 {len(answer_points) + 1}: ").strip()
            if not ap_content:
                break
            keywords = input("    关键词（逗号分隔）: ").strip()
            is_mandatory = input("    是否为必须要点 (y/n): ").strip().lower() == 'y'
            answer_points.append(AnswerPoint(
                content=ap_content,
                keywords=[k.strip() for k in keywords.split(",") if k.strip()],
                weight=1.0,
                is_mandatory=is_mandatory
            ))

        question = Question(
            id=q_id,
            content=content,
            question_type=question_type,
            category=category,
            department_types=department_types,
            difficulty=difficulty,
            answer_points=answer_points,
            related_regulations=[]
        )

        self.question_bank.add_question(question)
        print(f"\n题目 {q_id} 已添加")

    def edit_question(self):
        """编辑现有题目"""
        q_id = input("请输入要编辑的题目ID: ").strip()
        question = self.question_bank.get_question_by_id(q_id)

        if not question:
            print(f"未找到题目 {q_id}")
            return

        print(f"\n编辑题目: {question.id}")
        print(f"当前内容: {question.content}")
        new_content = input("新内容（直接回车保留原值）: ").strip()
        if new_content:
            question.content = new_content

        print(f"\n当前难度: {question.difficulty.value}")
        print("新难度 (1-简单, 2-中等, 3-困难，直接回车保留原值):")
        diff_choice = input().strip()
        if diff_choice:
            diff_map = {"1": DifficultyLevel.EASY, "2": DifficultyLevel.MEDIUM, "3": DifficultyLevel.HARD}
            if diff_choice in diff_map:
                question.difficulty = diff_map[diff_choice]

        print("\n题目已更新")

    def delete_question(self):
        """删除题目"""
        q_id = input("请输入要删除的题目ID: ").strip()

        if not self.question_bank.get_question_by_id(q_id):
            print(f"未找到题目 {q_id}")
            return

        confirm = input(f"确认删除题目 {q_id}？(y/n): ").strip().lower()
        if confirm == 'y':
            if self.question_bank.remove_question(q_id):
                print(f"题目 {q_id} 已删除")
            else:
                print("删除失败")
        else:
            print("已取消")

    def export_question_bank(self, output_path: str = None):
        """导出道题库"""
        if output_path is None:
            output_path = f"question_bank_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.yaml"

        export_data = {
            'question_bank': []
        }

        for q in self.question_bank.questions:
            q_dict = {
                'id': q.id,
                'content': q.content,
                'question_type': q.question_type.name,
                'category': q.category.name,
                'department_types': [d.name for d in q.department_types],
                'difficulty': q.difficulty.name,
                'answer_points': [
                    {
                        'content': ap.content,
                        'keywords': ap.keywords,
                        'weight': ap.weight,
                        'is_mandatory': ap.is_mandatory
                    }
                    for ap in q.answer_points
                ],
                'reference_response': q.reference_response,
                'tips': q.tips,
                'related_regulations': q.related_regulations
            }
            export_data['question_bank'].append(q_dict)

        with open(output_path, 'w', encoding='utf-8') as f:
            yaml.dump(export_data, f, allow_unicode=True, sort_keys=False)

        print(f"题库已导出到: {output_path}")
        print(f"共导出 {len(self.question_bank.questions)} 题")

    def import_question_bank(self, import_path: str = None):
        """导入题库"""
        if import_path is None:
            import_path = input("请输入要导入的题库文件路径: ").strip()

        if not os.path.exists(import_path):
            print(f"文件不存在: {import_path}")
            return

        try:
            with open(import_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)

            questions_data = data.get('question_bank', []) or data.get('questions', [])
            imported_count = 0
            skipped_count = 0

            for q_data in questions_data:
                q_id = q_data['id']
                if self.question_bank.get_question_by_id(q_id):
                    skipped_count += 1
                    continue

                question_type = QuestionType[q_data['question_type']]
                category = InspectionCategory[q_data['category']]
                dept_types = [DepartmentType[d] for d in q_data.get('department_types', [])]

                answer_points = []
                for ap in q_data.get('answer_points', []):
                    answer_points.append(AnswerPoint(
                        content=ap['content'],
                        keywords=ap.get('keywords', []),
                        weight=ap.get('weight', 1.0),
                        is_mandatory=ap.get('is_mandatory', True)
                    ))

                question = Question(
                    id=q_id,
                    content=q_data['content'],
                    question_type=question_type,
                    category=category,
                    department_types=dept_types,
                    difficulty=DifficultyLevel[q_data.get('difficulty', 'MEDIUM')],
                    answer_points=answer_points,
                    reference_response=q_data.get('reference_response'),
                    tips=q_data.get('tips', []),
                    related_regulations=q_data.get('related_regulations', [])
                )
                self.question_bank.add_question(question)
                imported_count += 1

            print(f"导入完成: 新增 {imported_count} 题，跳过 {skipped_count} 题（已存在）")
        except Exception as e:
            print(f"导入失败: {e}")

    def run_question_bank_management(self):
        """题库管理子菜单"""
        while True:
            print("\n" + "=" * 50)
            print("        题库管理")
            print("=" * 50)
            print("  1. 查看题目列表")
            print("  2. 添加新题目")
            print("  3. 编辑题目")
            print("  4. 删除题目")
            print("  5. 导入题库")
            print("  6. 导出题库")
            print("  7. 返回主菜单")
            print("=" * 50)

            choice = input("\n请选择操作 (1-7): ").strip()

            if choice == "1":
                self.list_questions()
            elif choice == "2":
                self.add_question()
            elif choice == "3":
                self.edit_question()
            elif choice == "4":
                self.delete_question()
            elif choice == "5":
                self.import_question_bank()
            elif choice == "6":
                self.export_question_bank()
            elif choice == "7":
                break
            else:
                print("无效选择，请重新输入")

    def run_interactive(self):
        """交互式运行"""
        self.print_banner()

        while True:
            print("\n" + "=" * 50)
            print("        迎检演练话术生成器 - 主菜单")
            print("=" * 50)
            print("  1. 开始演练")
            print("  2. 查看题库统计")
            print("  3. 题库管理")
            print("  4. 导出演练报告")
            print("  5. 退出")
            print("=" * 50)

            choice = input("\n请选择操作 (1-5): ").strip()

            if choice == "1":
                self.run_drill()
            elif choice == "2":
                self.show_statistics()
            elif choice == "3":
                self.run_question_bank_management()
            elif choice == "4":
                self.export_report()
            elif choice == "5":
                print("\n感谢使用，再见！")
                break
            else:
                print("无效选择，请重新输入")


def main():
    """主入口"""
    import argparse

    parser = argparse.ArgumentParser(
        description="迎检演练话术生成器 - 模拟飞检/等级评审访谈场景"
    )
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # 演练子命令
    drill_parser = subparsers.add_parser("drill", help="开始演练")
    drill_parser.add_argument("--department", "-d", help="科室类型")
    drill_parser.add_argument("--category", "-c", help="检查类别")
    drill_parser.add_argument("--questions", "-q", type=int, default=5, help="题目数量")
    drill_parser.add_argument("--question-bank", "-b", help="题库文件路径")
    drill_parser.add_argument("--export", "-e", help="导出报告路径")

    # 题库管理子命令
    manage_parser = subparsers.add_parser("manage", help="题库管理")
    manage_parser.add_argument("--list", "-l", action="store_true", help="列出所有题目")
    manage_parser.add_argument("--add", "-a", action="store_true", help="添加题目")
    manage_parser.add_argument("--edit", "-e", metavar="ID", help="编辑题目")
    manage_parser.add_argument("--delete", "-d", metavar="ID", help="删除题目")
    manage_parser.add_argument("--import", dest="import_path", metavar="FILE", help="导入题库")
    manage_parser.add_argument("--export", metavar="FILE", help="导出题库")
    manage_parser.add_argument("--question-bank", "-b", help="题库文件路径")

    # 统计子命令
    stats_parser = subparsers.add_parser("stats", help="显示题库统计")
    stats_parser.add_argument("--question-bank", "-b", help="题库文件路径")

    args = parser.parse_args()

    # 创建CLI实例
    question_bank_path = getattr(args, 'question_bank', None)
    cli = DrillCLI(question_bank_path=question_bank_path)

    # 处理子命令
    if args.command == "drill":
        # 演练模式
        if not args.department or not args.category:
            print("错误: drill 命令需要 --department 和 --category 参数")
            return
        dept_map = {d.value: d for d in DepartmentType}
        dept = dept_map.get(args.department)
        if not dept:
            print(f"未知科室: {args.department}")
            print("可用科室:", ", ".join(d.value for d in DepartmentType))
            return

        cat_map = {c.value: c for c in InspectionCategory}
        cat = cat_map.get(args.category)
        if not cat:
            print(f"未知检查类别: {args.category}")
            print("可用类别:", ", ".join(c.value for c in InspectionCategory))
            return

        session = cli.rule_engine.create_session(
            department=dept,
            category=cat,
            num_questions=args.questions
        )
        session.start()
        cli.current_session = session

        print(f"\n演练会话已创建: {session.id}")
        print(f"科室: {session.department.value}")
        print(f"检查类别: {session.category.value}")
        print(f"题目数量: {len(session.questions)}")

        for i, dq in enumerate(session.questions, 1):
            print(f"\n【第 {i} / {len(session.questions)} 题】")
            print(f"问题类型: {dq.question.question_type.value}")
            print(f"问题: {dq.question.content}")

            answer = input("\n请输入您的回答:\n")
            if not answer.strip():
                reference = cli.response_generator.generate_response(dq.question, include_hints=False)
                print("\n【参考答案】")
                print(reference)
                answer = "[参考回答]"

            cli.rule_engine.mark_question_answered(session.id, dq.question.id, answer)

            key_points = cli.response_generator.extract_key_points(answer, dq.question)
            coverage = key_points["coverage_rate"]

            if coverage >= 0.8:
                score = 90 + int(coverage * 10)
            elif coverage >= 0.6:
                score = 75 + int((coverage - 0.6) * 50)
            elif coverage >= 0.4:
                score = 60 + int((coverage - 0.4) * 75)
            else:
                score = int(coverage * 150)

            dq.score = min(score, 100)
            print(f"\n得分估算: {dq.score} 分 (覆盖率: {coverage*100:.1f}%)")

        total_score = sum(dq.score or 0 for dq in session.questions) / len(session.questions)
        session.finish(total_score)

        cli.print_report()

        if args.export:
            cli.export_report(args.export)

    elif args.command == "manage":
        if args.list:
            cli.list_questions()
        elif args.add:
            cli.add_question()
            # 保存题库
            question_bank_file = question_bank_path or os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "data", "question_bank.yaml"
            )
            cli.question_bank.save_to_yaml(question_bank_file)
        elif args.edit:
            cli.edit_question()
            question_bank_file = question_bank_path or os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "data", "question_bank.yaml"
            )
            cli.question_bank.save_to_yaml(question_bank_file)
        elif args.delete:
            cli.delete_question()
            question_bank_file = question_bank_path or os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                "data", "question_bank.yaml"
            )
            cli.question_bank.save_to_yaml(question_bank_file)
        elif args.import_path:
            cli.import_question_bank(args.import_path)
        elif args.export:
            cli.export_question_bank(args.export)
        else:
            cli.run_question_bank_management()

    elif args.command == "stats":
        cli.show_statistics()

    else:
        # 默认进入交互模式
        cli.run_interactive()


if __name__ == "__main__":
    main()