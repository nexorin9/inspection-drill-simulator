"""
评分引擎 - 实现演练评分引擎，根据回答生成评分
"""
from typing import List, Dict, Tuple, Optional
from .models import (
    Question, DrillQuestion, DrillSession, DrillReport,
    AnswerPoint, QuestionType, InspectionCategory
)
from .response_generator import ResponseGenerator


class Scorer:
    """评分引擎类"""

    def __init__(self):
        self.response_generator = ResponseGenerator()
        self.compliance_bonus = 2.0  # 合规表述加分上限
        self.keyword_bonus = 1.5     # 关键词匹配加分上限
        self.tips_penalty = 0.5      # 每次使用提示的扣分

    def score_answer(
        self,
        user_answer: str,
        drill_question: DrillQuestion
    ) -> Dict[str, any]:
        """对单个回答进行评分"""
        question = drill_question.question

        # 计算要点覆盖率
        coverage = self._calculate_coverage(user_answer, question)

        # 计算关键词得分
        keyword_score = self._calculate_keyword_score(user_answer, question, coverage)

        # 计算合规表述得分
        compliance_score = self._calculate_compliance_score(user_answer, question)

        # 计算提示扣分
        hints_penalty = drill_question.hints_used * self.tips_penalty

        # 计算总分
        base_score = coverage["coverage_rate"] * question.scoring_standard.total_score
        total_score = base_score + keyword_score + compliance_score - hints_penalty

        # 确保分数在有效范围内
        total_score = max(0, min(total_score, question.scoring_standard.total_score))

        # 生成评分详情
        scoring_details = {
            "base_score": round(base_score, 2),
            "keyword_score": round(keyword_score, 2),
            "compliance_score": round(compliance_score, 2),
            "hints_penalty": round(hints_penalty, 2),
            "total_score": round(total_score, 2),
            "coverage_details": coverage,
            "keyword_details": keyword_score,
            "compliance_details": compliance_score
        }

        # 生成反馈意见
        feedback = self._generate_feedback(
            user_answer, question, coverage, compliance_score
        )

        return {
            "score": round(total_score, 2),
            "details": scoring_details,
            "feedback": feedback,
            "is_passed": total_score >= question.scoring_standard.pass_score,
            "is_excellent": total_score >= question.scoring_standard.excellent_score
        }

    def _calculate_coverage(
        self,
        user_answer: str,
        question: Question
    ) -> Dict[str, any]:
        """计算要点覆盖率"""
        if not question.answer_points:
            return {
                "covered_points": [],
                "missing_points": [],
                "coverage_rate": 0.0,
                "mandatory_covered": 0,
                "mandatory_total": 0
            }

        covered_points = []
        missing_points = []
        mandatory_covered = 0
        mandatory_total = 0

        for ap in question.answer_points:
            if ap.is_mandatory:
                mandatory_total += 1

            if self._is_point_covered(user_answer, ap):
                covered_points.append({
                    "content": ap.content,
                    "keywords": ap.keywords,
                    "weight": ap.weight
                })
                if ap.is_mandatory:
                    mandatory_covered += 1
            else:
                missing_points.append({
                    "content": ap.content,
                    "is_mandatory": ap.is_mandatory
                })

        # 计算覆盖率（考虑权重）
        total_weight = sum(ap.weight for ap in question.answer_points)
        covered_weight = sum(
            ap.weight for ap in question.answer_points
            if self._is_point_covered(user_answer, ap)
        )
        coverage_rate = covered_weight / total_weight if total_weight > 0 else 0

        return {
            "covered_points": covered_points,
            "missing_points": missing_points,
            "coverage_rate": coverage_rate,
            "mandatory_covered": mandatory_covered,
            "mandatory_total": mandatory_total,
            "mandatory_coverage_rate": mandatory_covered / mandatory_total if mandatory_total > 0 else 1.0
        }

    def _is_point_covered(self, answer: str, answer_point: AnswerPoint) -> bool:
        """检查答案是否覆盖了要点"""
        answer_lower = answer.lower()

        # 检查关键词是否出现在答案中
        for keyword in answer_point.keywords:
            if keyword.lower() in answer_lower:
                return True

        # 检查要点内容是否出现在答案中
        if len(answer_point.content) >= 5:
            content_fragment = answer_point.content[:10]
            if content_fragment.lower() in answer_lower:
                return True

        return False

    def _calculate_keyword_score(
        self,
        user_answer: str,
        question: Question,
        coverage: Dict[str, any]
    ) -> float:
        """计算关键词得分"""
        if not question.answer_points:
            return 0.0

        # 基于覆盖率计算关键词得分
        coverage_score = coverage["coverage_rate"] * self.keyword_bonus

        # 检查是否包含额外的行业关键词
        extra_keywords = self.response_generator.compliance_keywords.get(
            question.question_type, []
        )
        user_answer_lower = user_answer.lower()
        extra_count = sum(
            1 for kw in extra_keywords
            if kw.lower() in user_answer_lower
        )

        # 额外关键词加分（最多0.5分）
        extra_bonus = min(0.5, extra_count * 0.1)

        return coverage_score + extra_bonus

    def _calculate_compliance_score(
        self,
        user_answer: str,
        question: Question
    ) -> float:
        """计算合规表述得分"""
        is_compliant, violations = self.response_generator.validate_compliance(user_answer)

        if is_compliant:
            return self.compliance_bonus

        # 根据违规程度扣分
        violation_penalty = min(len(violations) * 0.3, 1.0)
        return self.compliance_bonus - violation_penalty

    def _generate_feedback(
        self,
        user_answer: str,
        question: Question,
        coverage: Dict[str, any],
        compliance_score: float
    ) -> str:
        """生成反馈意见"""
        feedback_parts = []

        # 覆盖率反馈
        coverage_rate = coverage["coverage_rate"]
        if coverage_rate >= 0.8:
            feedback_parts.append("要点覆盖完整，回答较为全面")
        elif coverage_rate >= 0.5:
            feedback_parts.append("要点覆盖一般，建议补充更多细节")
        else:
            feedback_parts.append("要点覆盖不足，需要加强相关知识掌握")

        # 必答点反馈
        mandatory_total = coverage["mandatory_total"]
        mandatory_covered = coverage["mandatory_covered"]
        if mandatory_total > 0:
            if mandatory_covered < mandatory_total:
                feedback_parts.append(
                    f"有{mandatory_total - mandatory_covered}个必答要点未覆盖"
                )

        # 缺失要点反馈
        missing = coverage["missing_points"]
        if missing:
            missing_contents = [p["content"] for p in missing[:2]]
            feedback_parts.append(f"建议补充：{'、'.join(missing_contents)}")

        # 合规反馈
        if compliance_score < 1.0:
            feedback_parts.append("建议使用更规范的表述方式")

        # 长度反馈
        if len(user_answer) < 50:
            feedback_parts.append("回答内容偏短，建议适当展开")
        elif len(user_answer) > 500:
            feedback_parts.append("回答较为冗长，建议精简突出重点")

        return "；".join(feedback_parts)

    def calculate_session_score(self, session: DrillSession) -> Dict[str, any]:
        """计算整个演练会话的得分"""
        if not session.questions:
            return {
                "total_score": 0.0,
                "average_score": 0.0,
                "pass_rate": 0.0,
                "excellent_rate": 0.0
            }

        scores = []
        passed_count = 0
        excellent_count = 0

        category_scores: Dict[str, List[float]] = {}
        type_scores: Dict[str, List[float]] = {}

        for dq in session.questions:
            if dq.score is not None:
                scores.append(dq.score)

                category = dq.question.category.value
                qtype = dq.question.question_type.value

                if category not in category_scores:
                    category_scores[category] = []
                category_scores[category].append(dq.score)

                if qtype not in type_scores:
                    type_scores[qtype] = []
                type_scores[qtype].append(dq.score)

                if dq.score >= dq.question.scoring_standard.pass_score:
                    passed_count += 1
                if dq.score >= dq.question.scoring_standard.excellent_score:
                    excellent_count += 1

        if not scores:
            return {
                "total_score": 0.0,
                "average_score": 0.0,
                "pass_rate": 0.0,
                "excellent_rate": 0.0,
                "category_scores": {},
                "type_scores": {}
            }

        total = sum(scores)
        average = total / len(scores)

        return {
            "total_score": round(total, 2),
            "average_score": round(average, 2),
            "pass_rate": round(passed_count / len(scores) * 100, 1),
            "excellent_rate": round(excellent_count / len(scores) * 100, 1),
            "category_scores": {
                cat: round(sum(scorelist) / len(scorelist), 2)
                for cat, scorelist in category_scores.items()
            },
            "type_scores": {
                qtype: round(sum(scorelist) / len(scorelist), 2)
                for qtype, scorelist in type_scores.items()
            }
        }

    def generate_report(self, session: DrillSession) -> DrillReport:
        """生成演练报告"""
        # 计算会话得分
        session_scores = self.calculate_session_score(session)

        # 分类别和类型的得分
        category_scores = session_scores.get("category_scores", {})
        type_scores = session_scores.get("type_scores", {})

        # 分析强项和弱项
        strong_points = []
        weak_points = []
        suggestions = []

        # 按类别分析
        if category_scores:
            best_category = max(category_scores.items(), key=lambda x: x[1])
            worst_category = min(category_scores.items(), key=lambda x: x[1])

            if best_category[1] >= 8.0:
                strong_points.append(f"{best_category[0]}表现出色")
            if worst_category[1] < 6.0:
                weak_points.append(f"{worst_category[0]}需要加强")
                suggestions.append(f"建议加强对{best_category[0]}相关制度的学习")

        # 按问题类型分析
        if type_scores:
            best_type = max(type_scores.items(), key=lambda x: x[1])
            worst_type = min(type_scores.items(), key=lambda x: x[1])

            if best_type[1] >= 8.0:
                strong_points.append(f"{best_type[0]}问答掌握良好")
            if worst_type[1] < 6.0:
                weak_points.append(f"{worst_type[0]}回答不够完整")
                suggestions.append(f"建议多练习{worst_type[0]}场景的话术")

        # 生成总体评价
        total_score = session_scores.get("total_score", 0)
        avg_score = session_scores.get("average_score", 0)

        if avg_score >= 8.5:
            overall_comment = "本次演练表现优秀！答题要点覆盖完整，表达规范流畅，反映出科室对该项工作的高度重视和扎实准备。建议继续保持并持续改进。"
        elif avg_score >= 7.0:
            overall_comment = "本次演练表现良好，基本掌握了应知应会内容。个别题目回答有待完善，建议针对薄弱环节加强学习。"
        elif avg_score >= 6.0:
            overall_comment = "本次演练达到及格水平，部分题目回答不够完整。建议科室认真组织学习相关制度规范，确保今后类似问题能够正确回答。"
        else:
            overall_comment = "本次演练未能达到预期效果，多个题目回答存在明显不足。建议科室立即组织相关人员进行制度规范学习，质控办将跟踪后续改进情况。"

        report = DrillReport(
            session=session,
            category_scores=category_scores,
            type_scores=type_scores,
            strong_points=strong_points,
            weak_points=weak_points,
            suggestions=suggestions,
            overall_comment=overall_comment
        )

        return report

    def generate_score_suggestions(
        self,
        drill_question: DrillQuestion
    ) -> List[str]:
        """生成评分建议列表"""
        suggestions = []
        question = drill_question.question

        # 根据缺失要点提供建议
        coverage = self._calculate_coverage("", question)
        for missing in coverage.get("missing_points", []):
            if missing["is_mandatory"]:
                suggestions.append(f"必答要点「{missing['content']}」必须掌握")

        # 根据问题类型提供建议
        if question.question_type == QuestionType.PROFESSIONAL_KNOWLEDGE:
            suggestions.append("建议熟读相关诊疗指南和规范")
        elif question.question_type == QuestionType.SYSTEM_PROCESS:
            suggestions.append("建议熟悉科室制度和流程文件")
        elif question.question_type == QuestionType.EMERGENCY_HANDLING:
            suggestions.append("建议参加应急演练培训")
        elif question.question_type == QuestionType.INFORMED_CONSENT:
            suggestions.append("建议复习知情同意相关制度")

        # 根据相关法规提供建议
        if question.related_regulations:
            suggestions.append(
                f"建议学习：{'、'.join(question.related_regulations[:2])}"
            )

        return suggestions
