"""
演练记录导出模块 - 支持将演练记录导出为 Excel 和 PDF
"""
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime
import os

from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

from .models import DrillSession, DrillReport, DrillQuestion, QuestionType, InspectionCategory, DepartmentType


class DrillExporter:
    """演练记录导出器"""

    def __init__(self):
        self.default_export_dir = "exports"
        # 样式定义
        self.header_fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
        self.header_font = Font(color="FFFFFF", bold=True, size=11)
        self.cell_border = Border(
            left=Side(style='thin'),
            right=Side(style='thin'),
            top=Side(style='thin'),
            bottom=Side(style='thin')
        )
        self.center_align = Alignment(horizontal='center', vertical='center', wrap_text=True)
        self.left_align = Alignment(horizontal='left', vertical='center', wrap_text=True)

    def export_session_to_excel(
        self,
        session: DrillSession,
        report: DrillReport,
        filepath: Optional[str] = None
    ) -> str:
        """
        将单个演练会话导出为 Excel

        Args:
            session: 演练会话
            report: 演练报告
            filepath: 输出文件路径，默认为 exports/session_{id}_{timestamp}.xlsx

        Returns:
            输出文件路径
        """
        if filepath is None:
            os.makedirs(self.default_export_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = os.path.join(
                self.default_export_dir,
                f"session_{session.id}_{timestamp}.xlsx"
            )

        wb = Workbook()

        # Sheet 1: 会话概览
        self._create_session_overview_sheet(wb, session, report)

        # Sheet 2: 问题详情
        self._create_questions_detail_sheet(wb, session)

        # Sheet 3: 评分汇总
        self._create_score_summary_sheet(wb, session, report)

        wb.save(filepath)
        return filepath

    def export_sessions_to_excel(
        self,
        sessions: List[DrillSession],
        reports: List[DrillReport],
        filepath: Optional[str] = None
    ) -> str:
        """
        批量导出演练会话为 Excel

        Args:
            sessions: 演练会话列表
            reports: 演练报告列表
            filepath: 输出文件路径

        Returns:
            输出文件路径
        """
        if filepath is None:
            os.makedirs(self.default_export_dir, exist_ok=True)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filepath = os.path.join(
                self.default_export_dir,
                f"drill_records_{timestamp}.xlsx"
            )

        wb = Workbook()

        # Sheet 1: 汇总表
        self._create_summary_sheet(wb, sessions, reports)

        # Sheet 2: 详情列表
        self._create_records_detail_sheet(wb, sessions, reports)

        wb.save(filepath)
        return filepath

    def export_filtered_sessions(
        self,
        sessions: List[DrillSession],
        reports: List[DrillReport],
        filters: Dict[str, Any],
        filepath: Optional[str] = None
    ) -> Tuple[str, int]:
        """
        按条件筛选并导出演练记录

        Args:
            sessions: 演练会话列表
            reports: 演练报告列表
            filters: 筛选条件（如 department, category, date_range）
            filepath: 输出文件路径

        Returns:
            (输出文件路径, 导出记录数)
        """
        # 应用筛选
        filtered_sessions = []
        filtered_reports = []

        for i, session in enumerate(sessions):
            if self._match_filters(session, filters):
                filtered_sessions.append(session)
                if i < len(reports):
                    filtered_reports.append(reports[i])

        if not filtered_sessions:
            raise ValueError("没有符合条件的演练记录")

        filepath = self.export_sessions_to_excel(filtered_sessions, filtered_reports, filepath)
        return filepath, len(filtered_sessions)

    def _match_filters(self, session: DrillSession, filters: Dict[str, Any]) -> bool:
        """检查会话是否匹配筛选条件"""
        # 科室筛选
        if "department" in filters:
            if session.department.value != filters["department"]:
                return False

        # 类别筛选
        if "category" in filters:
            if session.category.value != filters["category"]:
                return False

        # 日期范围筛选
        if "start_date" in filters:
            if session.created_at and session.created_at < filters["start_date"]:
                return False
        if "end_date" in filters:
            if session.created_at and session.created_at > filters["end_date"]:
                return False

        # 状态筛选
        if "status" in filters:
            if session.status != filters["status"]:
                return False

        # 最低分筛选
        if "min_score" in filters:
            if session.total_score is None or session.total_score < filters["min_score"]:
                return False

        return True

    def _create_session_overview_sheet(self, wb: Workbook, session: DrillSession, report: DrillReport):
        """创建会话概览 Sheet"""
        ws = wb.active
        ws.title = "会话概览"

        # 标题
        ws.merge_cells('A1:D1')
        ws['A1'] = "演练会话概览"
        ws['A1'].font = Font(bold=True, size=14)
        ws['A1'].alignment = self.center_align

        # 会话信息
        info_data = [
            ("会话ID", session.id),
            ("科室", session.department.value),
            ("检查类别", session.category.value),
            ("检查人员", session.inspector),
            ("演练状态", session.status),
            ("创建时间", session.created_at.strftime("%Y-%m-%d %H:%M:%S") if session.created_at else ""),
            ("开始时间", session.started_at.strftime("%Y-%m-%d %H:%M:%S") if session.started_at else ""),
            ("结束时间", session.finished_at.strftime("%Y-%m-%d %H:%M:%S") if session.finished_at else ""),
            ("总分", f"{session.total_score:.2f}" if session.total_score else "N/A"),
            ("问题数量", len(session.questions)),
        ]

        for row_idx, (label, value) in enumerate(info_data, start=3):
            ws.cell(row=row_idx, column=1, value=label).font = Font(bold=True)
            ws.cell(row=row_idx, column=2, value=value)
            ws.cell(row=row_idx, column=1).border = self.cell_border
            ws.cell(row=row_idx, column=2).border = self.cell_border

        # 总体评价
        ws.cell(row=14, column=1, value="总体评价").font = Font(bold=True)
        ws.merge_cells('B14:D14')
        ws.cell(row=14, column=2, value=report.overall_comment)
        ws.cell(row=14, column=2).alignment = self.left_align

        # 列宽
        ws.column_dimensions['A'].width = 12
        ws.column_dimensions['B'].width = 15
        ws.column_dimensions['C'].width = 15
        ws.column_dimensions['D'].width = 40

    def _create_questions_detail_sheet(self, wb: Workbook, session: DrillSession):
        """创建问题详情 Sheet"""
        ws = wb.create_sheet("问题详情")

        # 表头
        headers = ["序号", "问题内容", "问题类型", "用户回答", "得分", "是否通过", "回答时间", "使用提示次数"]
        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.fill = self.header_fill
            cell.font = self.header_font
            cell.border = self.cell_border
            cell.alignment = self.center_align

        # 数据行
        for row_idx, dq in enumerate(session.questions, start=2):
            ws.cell(row=row_idx, column=1, value=row_idx - 1)
            ws.cell(row=row_idx, column=2, value=dq.question.content)
            ws.cell(row=row_idx, column=3, value=dq.question.question_type.value)
            ws.cell(row=row_idx, column=4, value=dq.user_answer or "")
            ws.cell(row=row_idx, column=5, value=f"{dq.score:.2f}" if dq.score is not None else "N/A")
            ws.cell(row=row_idx, column=6, value="是" if dq.score and dq.score >= 6.0 else "否")
            ws.cell(row=row_idx, column=7, value=dq.answer_time.strftime("%Y-%m-%d %H:%M:%S") if dq.answer_time else "")
            ws.cell(row=row_idx, column=8, value=dq.hints_used)

            # 设置边框和对齐
            for col_idx in range(1, 9):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.border = self.cell_border
                cell.alignment = self.center_align if col_idx != 2 else self.left_align

        # 列宽
        ws.column_dimensions['A'].width = 6
        ws.column_dimensions['B'].width = 50
        ws.column_dimensions['C'].width = 12
        ws.column_dimensions['D'].width = 40
        ws.column_dimensions['E'].width = 8
        ws.column_dimensions['F'].width = 8
        ws.column_dimensions['G'].width = 18
        ws.column_dimensions['H'].width = 12

    def _create_score_summary_sheet(self, wb: Workbook, session: DrillSession, report: DrillReport):
        """创建评分汇总 Sheet"""
        ws = wb.create_sheet("评分汇总")

        # 分类别得分
        ws['A1'] = "分类别得分"
        ws['A1'].font = Font(bold=True, size=12)

        row = 3
        for cat, score in report.category_scores.items():
            ws.cell(row=row, column=1, value=cat)
            ws.cell(row=row, column=2, value=f"{score:.2f}")
            row += 1

        # 分问题类型得分
        row += 1
        ws.cell(row=row, column=1, value="分问题类型得分")
        ws.cell(row=row, column=1).font = Font(bold=True, size=12)

        row += 2
        for qtype, score in report.type_scores.items():
            ws.cell(row=row, column=1, value=qtype)
            ws.cell(row=row, column=2, value=f"{score:.2f}")
            row += 1

        # 强项和弱项
        row += 1
        ws.cell(row=row, column=1, value="强项")
        ws.cell(row=row, column=1).font = Font(bold=True)
        row += 1
        for point in report.strong_points:
            ws.cell(row=row, column=1, value=point)
            row += 1

        row += 1
        ws.cell(row=row, column=1, value="弱项")
        ws.cell(row=row, column=1).font = Font(bold=True)
        row += 1
        for point in report.weak_points:
            ws.cell(row=row, column=1, value=point)
            row += 1

        # 改进建议
        row += 1
        ws.cell(row=row, column=1, value="改进建议")
        ws.cell(row=row, column=1).font = Font(bold=True)
        row += 1
        for suggestion in report.suggestions:
            ws.cell(row=row, column=1, value=suggestion)
            row += 1

        ws.column_dimensions['A'].width = 50
        ws.column_dimensions['B'].width = 15

    def _create_summary_sheet(
        self,
        wb: Workbook,
        sessions: List[DrillSession],
        reports: List[DrillReport]
    ):
        """创建汇总 Sheet"""
        ws = wb.active
        ws.title = "汇总"

        # 标题
        ws.merge_cells('A1:J1')
        ws['A1'] = "演练记录汇总表"
        ws['A1'].font = Font(bold=True, size=14)
        ws['A1'].alignment = self.center_align

        # 表头
        headers = ["序号", "会话ID", "科室", "检查类别", "检查人员", "状态",
                   "总分", "问题数", "创建时间", "总体评价"]
        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=3, column=col_idx, value=header)
            cell.fill = self.header_fill
            cell.font = self.header_font
            cell.border = self.cell_border
            cell.alignment = self.center_align

        # 数据行
        for row_idx, (session, report) in enumerate(zip(sessions, reports), start=4):
            ws.cell(row=row_idx, column=1, value=row_idx - 3)
            ws.cell(row=row_idx, column=2, value=session.id)
            ws.cell(row=row_idx, column=3, value=session.department.value)
            ws.cell(row=row_idx, column=4, value=session.category.value)
            ws.cell(row=row_idx, column=5, value=session.inspector)
            ws.cell(row=row_idx, column=6, value=session.status)
            ws.cell(row=row_idx, column=7, value=f"{session.total_score:.2f}" if session.total_score else "N/A")
            ws.cell(row=row_idx, column=8, value=len(session.questions))
            ws.cell(row=row_idx, column=9, value=session.created_at.strftime("%Y-%m-%d %H:%M") if session.created_at else "")
            ws.cell(row=row_idx, column=10, value=report.overall_comment[:50] + "..." if len(report.overall_comment) > 50 else report.overall_comment)

            for col_idx in range(1, 11):
                cell = ws.cell(row=row_idx, column=col_idx)
                cell.border = self.cell_border
                cell.alignment = self.center_align if col_idx not in (10,) else self.left_align

        # 列宽
        col_widths = [6, 20, 12, 12, 12, 10, 8, 8, 18, 40]
        for col_idx, width in enumerate(col_widths, start=1):
            ws.column_dimensions[get_column_letter(col_idx)].width = width

    def _create_records_detail_sheet(
        self,
        wb: Workbook,
        sessions: List[DrillSession],
        reports: List[DrillReport]
    ):
        """创建详情列表 Sheet（所有问题的详细评分）"""
        ws = wb.create_sheet("问题详情")

        # 表头
        headers = ["会话ID", "科室", "问题内容", "问题类型", "用户回答",
                   "得分", "是否通过", "答案要点覆盖", "缺失要点"]
        for col_idx, header in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=col_idx, value=header)
            cell.fill = self.header_fill
            cell.font = self.header_font
            cell.border = self.cell_border
            cell.alignment = self.center_align

        # 数据行
        row_idx = 2
        for session in sessions:
            for dq in session.questions:
                ws.cell(row=row_idx, column=1, value=session.id)
                ws.cell(row=row_idx, column=2, value=session.department.value)
                ws.cell(row=row_idx, column=3, value=dq.question.content)
                ws.cell(row=row_idx, column=4, value=dq.question.question_type.value)
                ws.cell(row=row_idx, column=5, value=dq.user_answer or "")
                ws.cell(row=row_idx, column=6, value=f"{dq.score:.2f}" if dq.score is not None else "N/A")
                ws.cell(row=row_idx, column=7, value="是" if dq.score and dq.score >= 6.0 else "否")

                # 计算要点覆盖情况
                if dq.question.answer_points:
                    total_points = len(dq.question.answer_points)
                    # 这里简化处理，实际应该用 scorer 来计算
                    ws.cell(row=row_idx, column=8, value=f"{total_points}个要点")
                    ws.cell(row=row_idx, column=9, value="详见报告")
                else:
                    ws.cell(row=row_idx, column=8, value="N/A")
                    ws.cell(row=row_idx, column=9, value="N/A")

                for col_idx in range(1, 10):
                    cell = ws.cell(row=row_idx, column=col_idx)
                    cell.border = self.cell_border
                    cell.alignment = self.center_align if col_idx != 3 else self.left_align

                row_idx += 1

        # 列宽
        ws.column_dimensions['A'].width = 20
        ws.column_dimensions['B'].width = 12
        ws.column_dimensions['C'].width = 50
        ws.column_dimensions['D'].width = 12
        ws.column_dimensions['E'].width = 40
        ws.column_dimensions['F'].width = 8
        ws.column_dimensions['G'].width = 8
        ws.column_dimensions['H'].width = 12
        ws.column_dimensions['I'].width = 15

    def generate_excel_with_charts(
        self,
        sessions: List[DrillSession],
        reports: List[DrillReport],
        filepath: Optional[str] = None
    ) -> str:
        """
        生成带统计图表的 Excel（此功能需要 matplotlib，可选实现）

        Args:
            sessions: 演练会话列表
            reports: 演练报告列表
            filepath: 输出文件路径

        Returns:
            输出文件路径
        """
        # 先创建普通 Excel
        filepath = self.export_sessions_to_excel(sessions, reports, filepath)

        # 图表功能标记 - 实际图表生成需要 openpyxlchart 或 matplotlib
        # 这里标记待扩展
        return filepath


class ExporterManager:
    """导出管理器"""

    def __init__(self):
        self.exporter = DrillExporter()

    def export_single_session(
        self,
        session: DrillSession,
        report: DrillReport,
        format: str = "xlsx",
        filepath: Optional[str] = None
    ) -> str:
        """
        导出单个会话

        Args:
            session: 演练会话
            report: 演练报告
            format: 输出格式（仅支持 xlsx）
            filepath: 输出文件路径

        Returns:
            输出文件路径
        """
        if format != "xlsx":
            raise ValueError(f"不支持的格式: {format}，仅支持 xlsx")

        return self.exporter.export_session_to_excel(session, report, filepath)

    def export_batch(
        self,
        sessions: List[DrillSession],
        reports: List[DrillReport],
        format: str = "xlsx",
        filepath: Optional[str] = None
    ) -> str:
        """
        批量导出会话

        Args:
            sessions: 演练会话列表
            reports: 演练报告列表
            format: 输出格式
            filepath: 输出文件路径

        Returns:
            输出文件路径
        """
        if format != "xlsx":
            raise ValueError(f"不支持的格式: {format}，仅支持 xlsx")

        return self.exporter.export_sessions_to_excel(sessions, reports, filepath)

    def export_with_filter(
        self,
        sessions: List[DrillSession],
        reports: List[DrillReport],
        filters: Dict[str, Any],
        format: str = "xlsx",
        filepath: Optional[str] = None
    ) -> Tuple[str, int]:
        """
        筛选导出

        Args:
            sessions: 演练会话列表
            reports: 演练报告列表
            filters: 筛选条件
            format: 输出格式
            filepath: 输出文件路径

        Returns:
            (输出文件路径, 导出记录数)
        """
        if format != "xlsx":
            raise ValueError(f"不支持的格式: {format}，仅支持 xlsx")

        return self.exporter.export_filtered_sessions(sessions, reports, filters, filepath)