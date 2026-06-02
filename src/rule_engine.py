"""
规则引擎 - 实现检查题库规则引擎，根据科室类型和问题分类抽题
"""
import random
from typing import List, Optional, Dict, Set, Tuple
from datetime import datetime

from .models import (
    Question, QuestionType, InspectionCategory, DepartmentType,
    DifficultyLevel, DrillQuestion, DrillSession, AnswerPoint
)
from .config import Config


class QuestionBank:
    """题库管理类"""

    def __init__(self):
        self.questions: List[Question] = []
        self.used_question_ids: Set[str] = set()

    def load_from_yaml(self, yaml_path: str) -> None:
        """从 YAML 文件加载题库"""
        import yaml
        with open(yaml_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        self._parse_questions(data)

    def load_from_dict(self, data: Dict) -> None:
        """从字典加载题库"""
        self._parse_questions(data)

    def _parse_questions(self, data: Dict) -> None:
        """解析题库数据"""
        # 支持 question_bank（标准）和 questions（旧兼容）两种格式
        questions_data = data.get('question_bank', []) or data.get('questions', [])
        for q_data in questions_data:
            # YAML 使用枚举名称（如 SYSTEM_PROCESS），需要通过名称查找
            question_type = QuestionType[q_data['question_type']]
            category = InspectionCategory[q_data['category']]

            # 解析科室类型
            dept_types = [DepartmentType[d] for d in q_data.get('department_types', [])]

            # 解析答案要点
            answer_points = []
            for ap in q_data.get('answer_points', []):
                answer_points.append(AnswerPoint(
                    content=ap['content'],
                    keywords=ap.get('keywords', []),
                    weight=ap.get('weight', 1.0),
                    is_mandatory=ap.get('is_mandatory', True)
                ))

            question = Question(
                id=q_data['id'],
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
            self.questions.append(question)

    def add_question(self, question: Question) -> None:
        """添加问题到题库"""
        if question.id not in [q.id for q in self.questions]:
            self.questions.append(question)

    def remove_question(self, question_id: str) -> bool:
        """从题库移除问题"""
        for i, q in enumerate(self.questions):
            if q.id == question_id:
                self.questions.pop(i)
                return True
        return False

    def save_to_yaml(self, yaml_path: str) -> None:
        """保存题库到 YAML 文件"""
        import yaml
        export_data = {
            'question_bank': []
        }

        for q in self.questions:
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

        with open(yaml_path, 'w', encoding='utf-8') as f:
            yaml.dump(export_data, f, allow_unicode=True, sort_keys=False)

    def import_from_excel(self, excel_path: str) -> Dict[str, int]:
        """从 Excel 文件导入题库

        Excel 格式要求：
        - 第一行：表头
        - 列：题目ID, 题目内容, 问题类型, 检查类别, 科室类型, 难度, 答案要点1, 关键词1, 权重1, 必答1, 答案要点2, 关键词2, 权重2, 必答2, ...
        - 问题类型：专业知识, 制度流程, 应急处理, 知情告知
        - 检查类别：医疗质量, 护理管理, 药事管理, 院感防控, 临床路径, 病案管理
        - 科室类型：内科, 外科, 急诊科, 重症医学科, 儿科, 妇产科, 神经内科, 心血管内科, 肿瘤科, 中医科, 放射科, 检验科, 药剂科, 护理部, 病案室, 质控办, 院感科
        - 难度：简单, 中等, 困难
        - 必答：是/否

        Returns:
            导入统计 {"added": int, "skipped": int, "errors": int}
        """
        import os
        from openpyxl import load_workbook

        result = {"added": 0, "skipped": 0, "errors": 0}

        if not os.path.exists(excel_path):
            raise FileNotFoundError(f"Excel 文件不存在: {excel_path}")

        wb = load_workbook(excel_path, data_only=True)
        ws = wb.active

        # 读取表头
        headers = [cell.value for cell in ws[1]]
        required_headers = ["题目ID", "题目内容", "问题类型", "检查类别", "科室类型", "难度"]
        for req in required_headers:
            if req not in headers:
                raise ValueError(f"Excel 表头缺少必需列: {req}")

        # 建立列索引映射
        col_map = {h: i for i, h in enumerate(headers)}

        # 遍历数据行
        for row_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            try:
                # 提取必填字段
                q_id = row[col_map["题目ID"]]
                content = row[col_map["题目内容"]]
                question_type_str = row[col_map["问题类型"]]
                category_str = row[col_map["检查类别"]]
                dept_types_str = row[col_map["科室类型"]]
                difficulty_str = row[col_map.get("难度", "中等")]

                # 跳过空行
                if not q_id or not content:
                    result["skipped"] += 1
                    continue

                # 检查是否已存在
                if self.get_question_by_id(str(q_id)):
                    result["skipped"] += 1
                    continue

                # 解析枚举值
                try:
                    question_type = QuestionType(question_type_str)
                except ValueError:
                    # 尝试匹配中文
                    type_mapping = {
                        "专业知识": QuestionType.PROFESSIONAL_KNOWLEDGE,
                        "制度流程": QuestionType.SYSTEM_PROCESS,
                        "应急处理": QuestionType.EMERGENCY_HANDLING,
                        "知情告知": QuestionType.INFORMED_CONSENT,
                    }
                    question_type = type_mapping.get(question_type_str, QuestionType.PROFESSIONAL_KNOWLEDGE)

                try:
                    category = InspectionCategory(category_str)
                except ValueError:
                    cat_mapping = {
                        "医疗质量": InspectionCategory.MEDICAL_QUALITY,
                        "护理管理": InspectionCategory.NURSING_MANAGEMENT,
                        "药事管理": InspectionCategory.PHARMACY_MANAGEMENT,
                        "院感防控": InspectionCategory.INFECTION_CONTROL,
                        "临床路径": InspectionCategory.CLINICAL_PATHWAY,
                        "病案管理": InspectionCategory.MEDICAL_RECORD,
                    }
                    category = cat_mapping.get(category_str, InspectionCategory.MEDICAL_QUALITY)

                try:
                    difficulty = DifficultyLevel(difficulty_str)
                except ValueError:
                    diff_mapping = {"简单": DifficultyLevel.EASY, "中等": DifficultyLevel.MEDIUM, "困难": DifficultyLevel.HARD}
                    difficulty = diff_mapping.get(difficulty_str, DifficultyLevel.MEDIUM)

                # 解析科室类型
                dept_types = []
                if dept_types_str:
                    dept_str_list = str(dept_types_str).replace("，", ",").split(",")
                    dept_mapping = {
                        "内科": DepartmentType.INTERNAL_MEDICINE,
                        "外科": DepartmentType.SURGERY,
                        "急诊科": DepartmentType.EMERGENCY,
                        "重症医学科": DepartmentType.ICU,
                        "儿科": DepartmentType.PEDIATRICS,
                        "妇产科": DepartmentType.OBSTETRICS,
                        "神经内科": DepartmentType.NEUROLOGY,
                        "心血管内科": DepartmentType.CARDIOLOGY,
                        "肿瘤科": DepartmentType.ONCOLOGY,
                        "中医科": DepartmentType.TRADITIONAL_CHINESE,
                        "放射科": DepartmentType.RADIOLOGY,
                        "检验科": DepartmentType.LABORATORY,
                        "药剂科": DepartmentType.PHARMACY,
                        "护理部": DepartmentType.NURSING,
                        "病案室": DepartmentType.MEDICAL_RECORD,
                        "质控办": DepartmentType.QUALITY_CONTROL,
                        "院感科": DepartmentType.INFECTION_MANAGEMENT,
                    }
                    for d in dept_str_list:
                        d = d.strip()
                        if d in dept_mapping:
                            dept_types.append(dept_mapping[d])

                # 解析答案要点（动态查找从"答案要点"开始的列对）
                answer_points = []
                answer_cols = [(col_map["答案要点1"], col_map.get("关键词1", -1), col_map.get("权重1", -1), col_map.get("必答1", -1))]

                # 查找更多答案要点列
                for i in range(2, 11):  # 最多10个答案要点
                    ap_col = col_map.get(f"答案要点{i}", -1)
                    kw_col = col_map.get(f"关键词{i}", -1)
                    wt_col = col_map.get(f"权重{i}", -1)
                    mr_col = col_map.get(f"必答{i}", -1)
                    if ap_col == -1:
                        break
                    answer_cols.append((ap_col, kw_col, wt_col, mr_col))

                for i, (ap_col, kw_col, wt_col, mr_col) in enumerate(answer_cols):
                    ap_content = row[ap_col] if ap_col != -1 else None
                    if not ap_content:
                        continue

                    keywords = []
                    if kw_col != -1 and row[kw_col]:
                        keywords = [k.strip() for k in str(row[kw_col]).split(",") if k.strip()]

                    weight = 1.0
                    if wt_col != -1 and row[wt_col]:
                        try:
                            weight = float(row[wt_col])
                        except (ValueError, TypeError):
                            weight = 1.0

                    is_mandatory = True
                    if mr_col != -1 and row[mr_col]:
                        mr_val = str(row[mr_col]).strip()
                        is_mandatory = mr_val in ("是", "Yes", "yes", "Y", "y", "1", "必答")

                    answer_points.append(AnswerPoint(
                        content=str(ap_content),
                        keywords=keywords,
                        weight=weight,
                        is_mandatory=is_mandatory
                    ))

                # 创建问题对象
                question = Question(
                    id=str(q_id),
                    content=str(content),
                    question_type=question_type,
                    category=category,
                    department_types=dept_types if dept_types else [DepartmentType.INTERNAL_MEDICINE],
                    difficulty=difficulty,
                    answer_points=answer_points
                )

                self.add_question(question)
                result["added"] += 1

            except Exception as e:
                result["errors"] += 1
                continue

        wb.close()
        return result

    def get_question_by_id(self, question_id: str) -> Optional[Question]:
        """根据ID获取问题"""
        for q in self.questions:
            if q.id == question_id:
                return q
        return None

    def filter_questions(
        self,
        department_type: Optional[DepartmentType] = None,
        category: Optional[InspectionCategory] = None,
        question_type: Optional[QuestionType] = None,
        difficulty: Optional[DifficultyLevel] = None
    ) -> List[Question]:
        """根据条件筛选问题"""
        result = self.questions

        if department_type:
            result = [q for q in result if department_type in q.department_types]

        if category:
            result = [q for q in result if q.category == category]

        if question_type:
            result = [q for q in result if q.question_type == question_type]

        if difficulty:
            result = [q for q in result if q.difficulty == difficulty]

        return result

    def get_statistics(self) -> Dict[str, any]:
        """获取题库统计信息"""
        stats = {
            'total': len(self.questions),
            'by_category': {},
            'by_type': {},
            'by_difficulty': {},
            'by_department': {}
        }

        for q in self.questions:
            # 按类别统计
            cat = q.category.value
            stats['by_category'][cat] = stats['by_category'].get(cat, 0) + 1

            # 按类型统计
            qt = q.question_type.value
            stats['by_type'][qt] = stats['by_type'].get(qt, 0) + 1

            # 按难度统计
            diff = q.difficulty.value
            stats['by_difficulty'][diff] = stats['by_difficulty'].get(diff, 0) + 1

            # 按科室统计
            for dept in q.department_types:
                d = dept.value
                stats['by_department'][d] = stats['by_department'].get(d, 0) + 1

        return stats


class DrillRuleEngine:
    """演练规则引擎"""

    def __init__(self, question_bank: QuestionBank):
        self.question_bank = question_bank
        self.sessions: Dict[str, DrillSession] = {}

    def create_session(
        self,
        department: DepartmentType,
        category: InspectionCategory,
        num_questions: int = 5,
        difficulty_distribution: Optional[Dict[DifficultyLevel, float]] = None
    ) -> DrillSession:
        """创建演练会话"""
        session_id = self._generate_session_id()

        # 抽题
        questions = self.select_questions(
            department_type=department,
            category=category,
            num=num_questions,
            difficulty_distribution=difficulty_distribution
        )

        # 创建演练问题实例
        drill_questions = [DrillQuestion(question=q) for q in questions]

        # 创建会话
        session = DrillSession(
            id=session_id,
            department=department,
            category=category,
            questions=drill_questions
        )

        self.sessions[session_id] = session
        return session

    def select_questions(
        self,
        department_type: DepartmentType,
        category: InspectionCategory,
        num: int = 5,
        difficulty_distribution: Optional[Dict[DifficultyLevel, float]] = None
    ) -> List[Question]:
        """根据条件选择问题"""
        # 获取适用的问题
        candidates = self.question_bank.filter_questions(
            department_type=department_type,
            category=category
        )

        # 排除已使用的题目
        available = [q for q in candidates if q.id not in self.question_bank.used_question_ids]

        if len(available) < num:
            # 如果可用题目不足，先复用一些已使用的题目
            available = candidates

        # 默认难度分布
        if difficulty_distribution is None:
            difficulty_distribution = {
                DifficultyLevel.EASY: 0.2,
                DifficultyLevel.MEDIUM: 0.5,
                DifficultyLevel.HARD: 0.3
            }

        # 按难度分组
        by_difficulty = {
            DifficultyLevel.EASY: [],
            DifficultyLevel.MEDIUM: [],
            DifficultyLevel.HARD: []
        }
        for q in available:
            by_difficulty[q.difficulty].append(q)

        # 按难度分布抽取
        selected = []
        remaining = num

        for difficulty, ratio in difficulty_distribution.items():
            target_count = int(num * ratio)
            target_count = min(target_count, len(by_difficulty[difficulty]))

            if target_count > 0:
                selected_difficulty = random.sample(
                    by_difficulty[difficulty],
                    min(target_count, len(by_difficulty[difficulty]))
                )
                selected.extend(selected_difficulty)
                remaining -= len(selected_difficulty)

        # 如果还没选够，随机补充
        if remaining > 0:
            for q in selected:
                if q in available:
                    available.remove(q)
            if available and remaining > 0:
                selected.extend(random.sample(available, min(remaining, len(available))))

        # 去重
        selected = self._deduplicate_questions(selected)

        # 打乱顺序
        random.shuffle(selected)

        return selected[:num]

    def _deduplicate_questions(self, questions: List[Question]) -> List[Question]:
        """题目去重逻辑"""
        seen_ids = set()
        unique_questions = []

        for q in questions:
            if q.id not in seen_ids:
                seen_ids.add(q.id)
                unique_questions.append(q)

        return unique_questions

    def _generate_session_id(self) -> str:
        """生成会话ID"""
        timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
        random_suffix = random.randint(1000, 9999)
        return f"drill_{timestamp}_{random_suffix}"

    def get_session(self, session_id: str) -> Optional[DrillSession]:
        """获取会话"""
        return self.sessions.get(session_id)

    def remove_session(self, session_id: str) -> bool:
        """移除会话"""
        if session_id in self.sessions:
            del self.sessions[session_id]
            return True
        return False

    def get_progress(self, session_id: str) -> Optional[Dict[str, any]]:
        """获取演练进度"""
        session = self.sessions.get(session_id)
        if session:
            return session.get_progress()
        return None

    def mark_question_answered(
        self,
        session_id: str,
        question_id: str,
        answer: str
    ) -> bool:
        """标记问题已回答"""
        session = self.sessions.get(session_id)
        if not session:
            return False

        for dq in session.questions:
            if dq.question.id == question_id:
                dq.mark_answered(answer)
                # 标记题目为已使用
                self.question_bank.used_question_ids.add(question_id)
                return True

        return False

    def get_remaining_questions(
        self,
        session_id: str
    ) -> Optional[List[DrillQuestion]]:
        """获取剩余未回答的问题"""
        session = self.sessions.get(session_id)
        if not session:
            return None

        return [dq for dq in session.questions if not dq.is_answered]

    def get_next_question(
        self,
        session_id: str
    ) -> Optional[DrillQuestion]:
        """获取下一道题"""
        remaining = self.get_remaining_questions(session_id)
        if remaining:
            return remaining[0]
        return None

    def get_question_answer_points(
        self,
        session_id: str,
        question_id: str
    ) -> Optional[List[AnswerPoint]]:
        """获取问题的答案要点"""
        session = self.sessions.get(session_id)
        if not session:
            return None

        for dq in session.questions:
            if dq.question.id == question_id:
                return dq.question.answer_points

        return None


class QuestionDeduplicator:
    """题目去重工具类"""

    @staticmethod
    def are_similar(q1: Question, q2: Question, threshold: float = 0.8) -> bool:
        """判断两道题是否相似（基于关键词重叠）"""
        keywords1 = set()
        keywords2 = set()

        for ap in q1.answer_points:
            keywords1.update(ap.keywords)
            keywords1.add(ap.content[:5])  # 取前5字作为关键词

        for ap in q2.answer_points:
            keywords2.update(ap.keywords)
            keywords2.add(ap.content[:5])

        if not keywords1 or not keywords2:
            return False

        overlap = len(keywords1 & keywords2)
        union = len(keywords1 | keywords2)

        return (overlap / union) >= threshold if union > 0 else False

    @staticmethod
    def deduplicate_by_similarity(questions: List[Question]) -> List[Question]:
        """基于相似度去重"""
        unique = []
        for q in questions:
            is_duplicate = False
            for existing in unique:
                if QuestionDeduplicator.are_similar(q, existing):
                    is_duplicate = True
                    break
            if not is_duplicate:
                unique.append(q)

        return unique