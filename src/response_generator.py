"""
话术生成器 - 基于规则的话术生成器，生成符合国内合规表述的回答要点
"""
import re
from typing import List, Dict, Optional, Tuple
from .models import Question, QuestionType, AnswerPoint


class HintTracker:
    """提示使用跟踪器"""

    def __init__(self, max_hints: int = 3):
        self.max_hints = max_hints
        self.hint_usage: Dict[str, int] = {}  # session_id -> question_id -> hint_count

    def record_hint(self, session_id: str, question_id: str) -> Optional[str]:
        """记录提示使用并返回提示内容

        Returns:
            提示内容，如果已达上限则返回 None
        """
        key = f"{session_id}:{question_id}"
        current_count = self.hint_usage.get(key, 0)

        if current_count >= self.max_hints:
            return None

        self.hint_usage[key] = current_count + 1
        return self._generate_hint_for_level(current_count)

    def _generate_hint_for_level(self, level: int) -> str:
        """根据级别生成提示"""
        hints = [
            "请回忆相关制度或流程的关键词",
            "可以从诊疗规范或操作指南的角度思考",
            "注意参考同类问题的标准回答模式"
        ]
        return hints[min(level, len(hints) - 1)]

    def get_hint_count(self, session_id: str, question_id: str) -> int:
        """获取某道题的提示次数"""
        key = f"{session_id}:{question_id}"
        return self.hint_usage.get(key, 0)

    def can_use_hint(self, session_id: str, question_id: str) -> bool:
        """检查是否还能使用提示"""
        return self.get_hint_count(session_id, question_id) < self.max_hints

    def reset(self, session_id: str, question_id: str) -> None:
        """重置提示计数"""
        key = f"{session_id}:{question_id}"
        if key in self.hint_usage:
            del self.hint_usage[key]

    def reset_all(self, session_id: str) -> None:
        """重置会话的所有提示计数"""
        keys_to_remove = [k for k in self.hint_usage if k.startswith(f"{session_id}:")]
        for key in keys_to_remove:
            del self.hint_usage[key]


class ResponseGenerator:
    """话术生成器类"""

    def __init__(self, max_hints: int = 3):
        self.templates = self._init_templates()
        self.compliance_keywords = self._init_compliance_keywords()
        self.prohibited_words = self._init_prohibited_words()
        self.hint_tracker = HintTracker(max_hints=max_hints)
        self.max_hints = max_hints

    def _init_templates(self) -> Dict[QuestionType, Dict[str, str]]:
        """初始化回答模板"""
        return {
            QuestionType.PROFESSIONAL_KNOWLEDGE: {
                "开场": "根据《{regulation}》规定，{content}",
                "要点": "主要包括以下{num}个方面：{points}",
                "结尾": "以上是我们科室在该项工作中的具体做法。"
            },
            QuestionType.SYSTEM_PROCESS: {
                "开场": "我科室严格按照医院《{regulation}》要求执行，{content}",
                "要点": "具体流程为：{points}",
                "结尾": "流程结束后，我们会及时记录并归档备查。"
            },
            QuestionType.EMERGENCY_HANDLING: {
                "开场": "遇到此类情况，我们首先会{content}",
                "要点": "应急处理步骤：{points}",
                "结尾": "处理完毕后，会按要求上报并总结经验。"
            },
            QuestionType.INFORMED_CONSENT: {
                "开场": "在实施任何有创操作前，我们严格履行告知义务，{content}",
                "要点": "告知内容包括：{points}",
                "结尾": "患者知情同意并签字后方可执行。"
            }
        }

    def _init_compliance_keywords(self) -> Dict[QuestionType, List[str]]:
        """初始化合规关键词"""
        return {
            QuestionType.PROFESSIONAL_KNOWLEDGE: [
                "诊疗规范", "操作规程", "专家共识", "指南", "标准流程",
                "核心制度", "质量管理", "持续改进", "规范化", "标准化"
            ],
            QuestionType.SYSTEM_PROCESS: [
                "制度", "流程", "预案", "规范", "标准", "职责", "分工",
                "记录", "登记", "报告", "审批", "审核", "备案"
            ],
            QuestionType.EMERGENCY_HANDLING: [
                "立即", "马上", "第一时间", "快速", "紧急", "启动预案",
                "上报", "抢救", "评估", "记录", "总结", "改进"
            ],
            QuestionType.INFORMED_CONSENT: [
                "告知", "知情", "同意", "签字", "委托书", "说明", "解释",
                "选择权", "决定权", "告知义务", "充分告知", "理解"
            ]
        }

    def _init_prohibited_words(self) -> List[str]:
        """初始化禁用词（不符合合规表述的）"""
        return [
            "大概", "可能", "应该", "估计", "差不多", "也许",
            "无所谓", "不管", "没关系", "无所谓", "随便",
            "我不管", "你找别人", "我不知道"
        ]

    def generate_response(
        self,
        question: Question,
        include_hints: bool = True
    ) -> str:
        """生成回答话术"""
        template = self.templates.get(question.question_type, self.templates[QuestionType.PROFESSIONAL_KNOWLEDGE])

        # 构建开场白
        regulations = question.related_regulations
        regulation_text = regulations[0] if regulations else "相关规章制度"
        opening = template["开场"].format(
            regulation=regulation_text,
            content=self._get_opening_content(question)
        )

        # 构建要点
        points_text = self._format_answer_points(question.answer_points)
        body = template["要点"].format(
            num=len(question.answer_points),
            points=points_text
        )

        # 构建结尾
        closing = template["结尾"]

        # 组合完整回答
        full_response = f"{opening}\n{body}\n{closing}"

        # 添加提示（如果需要）
        if include_hints and question.tips:
            hints_text = self._format_tips(question.tips)
            full_response = f"{full_response}\n\n【温馨提示】{hints_text}"

        return full_response

    def _get_opening_content(self, question: Question) -> str:
        """获取开场白内容"""
        if question.question_type == QuestionType.PROFESSIONAL_KNOWLEDGE:
            return "严格按照诊疗规范和操作指南执行"
        elif question.question_type == QuestionType.SYSTEM_PROCESS:
            return "按照既定流程开展工作"
        elif question.question_type == QuestionType.EMERGENCY_HANDLING:
            return "启动应急响应，按照预案进行处理"
        elif question.question_type == QuestionType.INFORMED_CONSENT:
            return "充分告知患者，保障知情同意权"
        return "按照规范要求执行"

    def _format_answer_points(self, answer_points: List[AnswerPoint]) -> str:
        """格式化答案要点"""
        if not answer_points:
            return "无明确要点"

        formatted_points = []
        for i, ap in enumerate(answer_points, 1):
            mandatory_marker = "★" if ap.is_mandatory else "☆"
            point_text = f"{mandatory_marker}{i}. {ap.content}"
            if ap.keywords:
                keywords_str = "、".join(ap.keywords[:3])
                point_text += f"（关键词：{keywords_str}）"
            formatted_points.append(point_text)

        return "\n".join(formatted_points)

    def _format_tips(self, tips: List[str]) -> str:
        """格式化提示语"""
        if not tips:
            return ""
        return "；".join(tips)

    def extract_key_points(self, answer: str, question: Question) -> Dict[str, any]:
        """提取回答中的关键点"""
        key_points_found = []
        key_points_missing = []
        keywords_found = []

        for ap in question.answer_points:
            # 检查答案中是否包含要点关键词
            if self._check_point_covered(answer, ap):
                key_points_found.append({
                    "content": ap.content,
                    "keywords": ap.keywords,
                    "weight": ap.weight,
                    "is_mandatory": ap.is_mandatory
                })
                keywords_found.extend(ap.keywords)
            else:
                key_points_missing.append({
                    "content": ap.content,
                    "is_mandatory": ap.is_mandatory
                })

        return {
            "found": key_points_found,
            "missing": key_points_missing,
            "keywords_found": keywords_found,
            "coverage_rate": len(key_points_found) / len(question.answer_points) if question.answer_points else 0
        }

    def _check_point_covered(self, answer: str, answer_point: AnswerPoint) -> bool:
        """检查答案是否覆盖了要点"""
        answer_lower = answer.lower()

        # 检查关键词是否出现在答案中
        for keyword in answer_point.keywords:
            if keyword.lower() in answer_lower:
                return True

        # 检查要点内容是否出现在答案中
        # 提取要点的前10个字符作为匹配片段
        content_fragment = answer_point.content[:10]
        if content_fragment and content_fragment.lower() in answer_lower:
            return True

        return False

    def validate_compliance(self, response: str) -> Tuple[bool, List[str]]:
        """验证话术合规性"""
        violations = []
        response_lower = response.lower()

        # 检查禁用词
        for word in self.prohibited_words:
            if word.lower() in response_lower:
                violations.append(f"使用了不规范的表达：{word}")

        # 检查是否包含必要关键词
        has_meaningful_content = len(response) >= 50
        if not has_meaningful_content:
            violations.append("回答内容过短，可能不够完整")

        # 检查是否包含日期、时间等关键信息格式
        has_date_pattern = bool(re.search(r'\d{4}年|\d{1,2}月|\d{1,2}日', response))
        has_time_pattern = bool(re.search(r'\d{1,2}时|\d{1,2}分|立即|马上', response))

        # 检查开头是否有"根据"等规范用语
        has_opening = response.startswith("根据") or response.startswith("按照") or response.startswith("根据《")

        if not has_opening:
            violations.append("建议以「根据」或「按照」开头，体现规范性")

        is_compliant = len(violations) == 0
        return is_compliant, violations

    def suggest_improvements(self, response: str, question: Question) -> List[str]:
        """建议改进"""
        suggestions = []
        _, violations = self.validate_compliance(response)

        suggestions.extend(violations)

        # 检查回答长度
        if len(response) < 100:
            suggestions.append("建议补充更多细节，使回答更加完整")
        elif len(response) > 1000:
            suggestions.append("建议精简回答，突出重点")

        # 检查关键词覆盖率
        key_points = self.extract_key_points(response, question)
        if key_points["coverage_rate"] < 0.5:
            suggestions.append("关键要点覆盖不足，建议涵盖更多答案要点")

        return suggestions

    def generate_keyword_summary(
        self,
        answer_points: List[AnswerPoint]
    ) -> str:
        """生成关键词摘要"""
        all_keywords = []
        for ap in answer_points:
            all_keywords.extend(ap.keywords)

        # 去重并取前10个
        unique_keywords = list(dict.fromkeys(all_keywords))[:10]
        return "、".join(unique_keywords)

    def get_hint(self, session_id: str, question: Question) -> Dict[str, any]:
        """获取提示

        Args:
            session_id: 会话ID
            question: 问题对象

        Returns:
            包含 hint_content, remaining_hints, can_retry 的字典
        """
        hint_content = self.hint_tracker.record_hint(session_id, question.id)

        return {
            "hint_content": hint_content,
            "remaining_hints": self.max_hints - self.hint_tracker.get_hint_count(session_id, question.id),
            "can_retry": self.hint_tracker.can_use_hint(session_id, question.id)
        }

    def get_answer_preview(self, question: Question) -> str:
        """获取答案预览（分步提示逻辑）

        Returns:
            答案要点的前置关键词提示
        """
        if not question.answer_points:
            return "暂无参考答案"

        # 取第一个答案要点的关键词作为预览
        first_point = question.answer_points[0]
        if first_point.keywords:
            return f"参考答案关键词：{'、'.join(first_point.keywords[:2])}"
        return f"参考答案提示：{first_point.content[:15]}..."

    def format_as_checklist(
        self,
        question: Question,
        show_keywords: bool = True
    ) -> str:
        """格式化为检查清单样式"""
        lines = [f"【问题】{question.content}", ""]
        lines.append("【回答要点检查清单】")

        for i, ap in enumerate(question.answer_points, 1):
            checkbox = "☐"
            mandatory = "★必答" if ap.is_mandatory else "☆选答"
            line = f"{checkbox} {i}. {ap.content} [{mandatory}]"
            lines.append(line)

            if show_keywords and ap.keywords:
                lines.append(f"    关键词：{'、'.join(ap.keywords[:5])}")

        lines.append("")
        lines.append("【参考话术】")
        lines.append(self.generate_response(question, include_hints=False))

        return "\n".join(lines)
