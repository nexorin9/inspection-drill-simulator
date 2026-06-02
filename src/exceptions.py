"""
自定义异常模块 - 定义项目专用的异常类
"""
from typing import Optional, Any, Dict


class InspectionDrillError(Exception):
    """基础异常类"""
    def __init__(self, message: str, code: Optional[str] = None, details: Optional[Dict[str, Any]] = None):
        super().__init__(message)
        self.message = message
        self.code = code or "INSPECTION_DRILL_ERROR"
        self.details = details or {}

    def to_dict(self) -> Dict[str, Any]:
        return {
            "error": self.__class__.__name__,
            "message": self.message,
            "code": self.code,
            "details": self.details
        }


class SessionError(InspectionDrillError):
    """会话相关错误"""
    def __init__(self, message: str, session_id: Optional[str] = None, **kwargs):
        kwargs.pop('code', None)  # Remove code from kwargs if present
        super().__init__(message, code="SESSION_ERROR", **kwargs)
        self.session_id = session_id


class SessionNotFoundError(SessionError):
    """会话不存在"""
    def __init__(self, session_id: str):
        super().__init__(
            message=f"会话 {session_id} 不存在或已过期",
            session_id=session_id,
            code="SESSION_NOT_FOUND"
        )


class SessionExpiredError(SessionError):
    """会话已过期"""
    def __init__(self, session_id: str):
        super().__init__(
            message=f"会话 {session_id} 已过期，请重新开始演练",
            session_id=session_id,
            code="SESSION_EXPIRED"
        )


class SessionStateError(SessionError):
    """会话状态错误"""
    def __init__(self, session_id: str, expected_state: str, actual_state: str):
        super().__init__(
            message=f"会话状态错误：期望 {expected_state}，实际 {actual_state}",
            session_id=session_id,
            code="SESSION_STATE_ERROR",
            details={"expected": expected_state, "actual": actual_state}
        )


class QuestionError(InspectionDrillError):
    """问题相关错误"""
    def __init__(self, message: str, question_id: Optional[str] = None, **kwargs):
        kwargs.pop('code', None)
        super().__init__(message, code="QUESTION_ERROR", **kwargs)
        self.question_id = question_id


class QuestionNotFoundError(QuestionError):
    """问题不存在"""
    def __init__(self, question_id: str):
        super().__init__(
            message=f"问题 {question_id} 不存在",
            question_id=question_id,
            code="QUESTION_NOT_FOUND"
        )


class QuestionBankError(InspectionDrillError):
    """题库相关错误"""
    def __init__(self, message: str, **kwargs):
        kwargs.pop('code', None)
        super().__init__(message, code="QUESTION_BANK_ERROR", **kwargs)


class QuestionBankEmptyError(QuestionBankError):
    """题库为空"""
    def __init__(self):
        super().__init__(
            message="题库为空，请先导入题目",
            code="QUESTION_BANK_EMPTY"
        )


class QuestionBankLoadError(QuestionBankError):
    """题库加载失败"""
    def __init__(self, filepath: str, reason: str = ""):
        super().__init__(
            message=f"题库加载失败: {filepath}{' - ' + reason if reason else ''}",
            code="QUESTION_BANK_LOAD_ERROR",
            details={"filepath": filepath, "reason": reason}
        )


class QuestionBankSaveError(QuestionBankError):
    """题库保存失败"""
    def __init__(self, filepath: str, reason: str = ""):
        super().__init__(
            message=f"题库保存失败: {filepath}{' - ' + reason if reason else ''}",
            code="QUESTION_BANK_SAVE_ERROR",
            details={"filepath": filepath, "reason": reason}
        )


class ConfigError(InspectionDrillError):
    """配置相关错误"""
    def __init__(self, message: str, **kwargs):
        kwargs.pop('code', None)
        super().__init__(message, code="CONFIG_ERROR", **kwargs)


class ConfigLoadError(ConfigError):
    """配置加载失败"""
    def __init__(self, filepath: str, reason: str = ""):
        super().__init__(
            message=f"配置加载失败: {filepath}{' - ' + reason if reason else ''}",
            code="CONFIG_LOAD_ERROR",
            details={"filepath": filepath, "reason": reason}
        )


class ConfigValidationError(ConfigError):
    """配置验证失败"""
    def __init__(self, message: str, field: Optional[str] = None):
        super().__init__(
            message=f"配置验证失败: {message}",
            code="CONFIG_VALIDATION_ERROR",
            details={"field": field} if field else {}
        )


class ScoringError(InspectionDrillError):
    """评分相关错误"""
    def __init__(self, message: str, **kwargs):
        kwargs.pop('code', None)
        super().__init__(message, code="SCORING_ERROR", **kwargs)


class ExportError(InspectionDrillError):
    """导出相关错误"""
    def __init__(self, message: str, **kwargs):
        kwargs.pop('code', None)
        super().__init__(message, code="EXPORT_ERROR", **kwargs)


class ExportFileError(ExportError):
    """导出文件操作失败"""
    def __init__(self, filepath: str, reason: str = ""):
        super().__init__(
            message=f"导出文件操作失败: {filepath}{' - ' + reason if reason else ''}",
            code="EXPORT_FILE_ERROR",
            details={"filepath": filepath, "reason": reason}
        )


class ExportFormatError(ExportError):
    """导出格式不支持"""
    def __init__(self, format: str):
        super().__init__(
            message=f"不支持的导出格式: {format}",
            code="EXPORT_FORMAT_ERROR",
            details={"format": format}
        )


class APIError(InspectionDrillError):
    """API相关错误"""
    def __init__(self, message: str, status_code: int = 500, **kwargs):
        kwargs.pop('code', None)
        super().__init__(message, code="API_ERROR", **kwargs)
        self.status_code = status_code


class AuthenticationError(APIError):
    """认证失败"""
    def __init__(self, message: str = "认证失败，请检查 API Key"):
        super().__init__(message, status_code=401, code="AUTH_ERROR")


class RateLimitError(APIError):
    """请求过于频繁"""
    def __init__(self, retry_after: int = 60):
        super().__init__(
            message=f"请求过于频繁，请 {retry_after} 秒后重试",
            status_code=429,
            code="RATE_LIMIT_ERROR",
            details={"retry_after": retry_after}
        )


class ValidationError(InspectionDrillError):
    """数据验证错误"""
    def __init__(self, message: str, field: Optional[str] = None, value: Optional[Any] = None):
        super().__init__(
            message=message,
            code="VALIDATION_ERROR",
            details={"field": field, "value": value} if field else {}
        )


class PlaybackError(InspectionDrillError):
    """回放相关错误"""
    def __init__(self, message: str, **kwargs):
        kwargs.pop('code', None)
        super().__init__(message, code="PLAYBACK_ERROR", **kwargs)


class PlaybackNotFoundError(PlaybackError):
    """回放记录不存在"""
    def __init__(self, session_id: str):
        super().__init__(
            message=f"回放记录 {session_id} 不存在",
            code="PLAYBACK_NOT_FOUND",
            details={"session_id": session_id}
        )