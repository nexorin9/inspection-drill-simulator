"""
Web API 服务 - 提供 HTTP 接口支持远程调用
"""
import time
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from typing import List, Optional, Dict
from datetime import datetime
from collections import defaultdict
from threading import Lock
import uvicorn
import os
import hashlib

from .models import (
    QuestionType, InspectionCategory, DepartmentType,
    DifficultyLevel, DrillSession, DrillQuestion, AnswerPoint
)
from .rule_engine import QuestionBank, DrillRuleEngine
from .response_generator import ResponseGenerator


# API Key 认证配置
API_KEYS = {
    "inspection-drill-api-key-2024": "main",
    "inspection-drill-test-key": "test"
}
VALID_API_KEYS = set(API_KEYS.keys())

# 请求限流配置
RATE_LIMIT_WINDOW = 60  # 时间窗口（秒）
RATE_LIMIT_MAX_REQUESTS = 100  # 时间窗口内最大请求数
request_counts: Dict[str, List[float]] = defaultdict(list)
rate_limit_lock = Lock()


def verify_api_key(request: Request) -> str:
    """验证 API Key"""
    auth_header = request.headers.get("Authorization")
    if not auth_header:
        raise HTTPException(
            status_code=401,
            detail="缺少 Authorization 请求头"
        )

    if not auth_header.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail="Authorization 格式应为 Bearer <api-key>"
        )

    api_key = auth_header[7:]  # 去掉 "Bearer " 前缀
    if api_key not in VALID_API_KEYS:
        raise HTTPException(
            status_code=403,
            detail="无效的 API Key"
        )

    return API_KEYS[api_key]


def check_rate_limit(client_id: str) -> bool:
    """检查请求速率限制

    Args:
        client_id: 客户端标识符（使用 API Key 或 IP）

    Returns:
        True 表示请求允许，False 表示超出限制
    """
    current_time = time.time()
    window_start = current_time - RATE_LIMIT_WINDOW

    with rate_limit_lock:
        # 清理过期的请求记录
        request_counts[client_id] = [
            t for t in request_counts[client_id] if t > window_start
        ]

        # 检查是否超出限制
        if len(request_counts[client_id]) >= RATE_LIMIT_MAX_REQUESTS:
            return False

        # 记录当前请求
        request_counts[client_id].append(current_time)
        return True


async def rate_limit_dependency(request: Request):
    """请求限流依赖"""
    # 获取客户端标识符
    auth_header = request.headers.get("Authorization")
    if auth_header and auth_header.startswith("Bearer "):
        client_id = auth_header[7:]
    else:
        client_id = request.client.host if request.client else "unknown"

    if not check_rate_limit(client_id):
        raise HTTPException(
            status_code=429,
            detail=f"请求过于频繁，请稍后再试（限制：{RATE_LIMIT_MAX_REQUESTS}次/{RATE_LIMIT_WINDOW}秒）"
        )


class APIKeyQuery(BaseModel):
    """API Key 查询参数模型"""
    api_key: Optional[str] = Field(None, description="API Key（可选，与 Header 二选一）")


# 创建 FastAPI 应用
app = FastAPI(
    title="迎检演练话术生成器 API",
    description="模拟飞检/等级评审访谈场景，生成科室应知应会话术提示",
    version="1.0.0"
)

# CORS 配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件目录
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")
STATIC_DIR = os.path.join(BASE_DIR, "static")

if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# 全局题库和规则引擎
question_bank = QuestionBank()
rule_engine = DrillRuleEngine(question_bank)
response_generator = ResponseGenerator()


# Pydantic 请求/响应模型
class DrillStartRequest(BaseModel):
    """开始演练请求"""
    department: str = Field(..., description="科室名称")
    category: str = Field(..., description="检查类别")
    num_questions: int = Field(default=5, description="题目数量")
    difficulty: Optional[str] = Field(default="中等", description="难度等级")


class DrillStartResponse(BaseModel):
    """开始演练响应"""
    session_id: str
    department: str
    category: str
    total_questions: int
    status: str


class QuestionResponse(BaseModel):
    """问题响应"""
    question_id: str
    content: str
    question_type: str
    category: str
    difficulty: str
    tips: List[str]
    answer_points_count: int


class AnswerRequest(BaseModel):
    """提交回答请求"""
    session_id: str = Field(..., description="会话ID")
    question_id: str = Field(..., description="问题ID")
    answer: str = Field(..., description="用户回答")


class AnswerResponse(BaseModel):
    """回答响应"""
    session_id: str
    question_id: str
    is_correct: bool
    score: float
    feedback: str
    answer_points: List[Dict]


class ReportRequest(BaseModel):
    """演练报告请求"""
    session_id: str = Field(..., description="会话ID")


class ReportResponse(BaseModel):
    """演练报告响应"""
    session_id: str
    department: str
    category: str
    examinee: str
    total_score: float
    knowledge_score: float
    process_score: float
    emergency_score: float
    informed_score: float
    compliance_score: float
    coverage_rate: float
    pass_status: str
    progress: Dict
    questions: List[Dict]
    strong_points: List[str]
    weak_points: List[str]
    suggestions: List[str]
    overall_comment: str


class DepartmentResponse(BaseModel):
    """科室响应"""
    value: str
    label: str


class CategoryResponse(BaseModel):
    """检查类别响应"""
    value: str
    label: str


# 工具函数
def get_department_enum(value: str) -> DepartmentType:
    """获取科室枚举"""
    for dept in DepartmentType:
        if dept.value == value:
            return dept
    raise HTTPException(status_code=400, detail=f"未知的科室：{value}")


def get_category_enum(value: str) -> InspectionCategory:
    """获取检查类别枚举"""
    for cat in InspectionCategory:
        if cat.value == value:
            return cat
    raise HTTPException(status_code=400, detail=f"未知的检查类别：{value}")


def calculate_score(dq: DrillQuestion) -> float:
    """计算回答得分"""
    if not dq.user_answer:
        return 0.0

    # 使用 response_generator 提取关键点
    key_points = response_generator.extract_key_points(dq.user_answer, dq.question)

    # 计算覆盖率
    coverage = key_points["coverage_rate"]

    # 检查合规性
    is_compliant, _ = response_generator.validate_compliance(dq.user_answer)

    # 基础分 = 覆盖率 * 总分
    base_score = coverage * dq.question.scoring_standard.total_score

    # 合规加分
    if is_compliant:
        base_score = min(base_score * 1.1, dq.question.scoring_standard.total_score)

    # 必须要点未覆盖则扣分
    mandatory_missing = [p for p in key_points["missing"] if p["is_mandatory"]]
    if mandatory_missing:
        base_score *= 0.8

    return round(base_score, 1)


def generate_feedback(dq: DrillQuestion, score: float) -> str:
    """生成反馈意见"""
    key_points = response_generator.extract_key_points(dq.user_answer, dq.question)
    suggestions = response_generator.suggest_improvements(dq.user_answer, dq.question)

    if score >= dq.question.scoring_standard.excellent_score:
        return f"回答优秀！要点覆盖充分，表达规范。建议：{'；'.join(suggestions[:2])}"
    elif score >= dq.question.scoring_standard.pass_score:
        return f"回答合格，要点基本覆盖。需改进：{'；'.join(suggestions[:2])}"
    else:
        return f"回答需完善，关键要点缺失较多。建议：{'；'.join(suggestions[:2])}"


# API 端点
@app.get("/")
async def root():
    """根路径 - 返回 Web 界面"""
    index_path = os.path.join(TEMPLATES_DIR, "index.html")
    if os.path.exists(index_path):
        return FileResponse(index_path)
    return {"message": "迎检演练话术生成器 API", "version": "1.0.0"}


@app.get("/api/departments", response_model=List[DepartmentResponse],
    dependencies=[Depends(rate_limit_dependency)])
async def get_departments():
    """获取科室列表"""
    return [
        {"value": dept.value, "label": dept.value}
        for dept in DepartmentType
    ]


@app.get("/api/categories", response_model=List[CategoryResponse],
    dependencies=[Depends(rate_limit_dependency)])
async def get_categories():
    """获取检查类别列表"""
    return [
        {"value": cat.value, "label": cat.value}
        for cat in InspectionCategory
    ]


@app.post("/api/drill/start", response_model=DrillStartResponse,
    dependencies=[Depends(verify_api_key), Depends(rate_limit_dependency)])
async def start_drill(request: DrillStartRequest):
    """开始演练"""
    try:
        # 转换枚举
        department = get_department_enum(request.department)
        category = get_category_enum(request.category)

        # 创建演练会话
        session = rule_engine.create_session(
            department=department,
            category=category,
            num_questions=request.num_questions
        )

        return DrillStartResponse(
            session_id=session.id,
            department=session.department.value,
            category=session.category.value,
            total_questions=len(session.questions),
            status=session.status
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/drill/question/{session_id}", response_model=QuestionResponse,
    dependencies=[Depends(verify_api_key), Depends(rate_limit_dependency)])
async def get_question(session_id: str):
    """获取下一题"""
    dq = rule_engine.get_next_question(session_id)
    if not dq:
        raise HTTPException(status_code=404, detail="会话不存在或已完成所有问题")

    return QuestionResponse(
        question_id=dq.question.id,
        content=dq.question.content,
        question_type=dq.question.question_type.value,
        category=dq.question.category.value,
        difficulty=dq.question.difficulty.value,
        tips=dq.question.tips,
        answer_points_count=len(dq.question.answer_points)
    )


@app.post("/api/drill/answer", response_model=AnswerResponse,
    dependencies=[Depends(verify_api_key), Depends(rate_limit_dependency)])
async def submit_answer(request: AnswerRequest):
    """提交回答"""
    # 获取会话
    session = rule_engine.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    # 标记问题已回答
    success = rule_engine.mark_question_answered(
        session_id=request.session_id,
        question_id=request.question_id,
        answer=request.answer
    )
    if not success:
        raise HTTPException(status_code=400, detail="问题ID不正确")

    # 获取更新后的问题实例
    dq = None
    for d in session.questions:
        if d.question.id == request.question_id:
            dq = d
            break

    if not dq:
        raise HTTPException(status_code=404, detail="问题不存在")

    # 计算得分
    score = calculate_score(dq)
    dq.score = score

    # 生成反馈
    feedback = generate_feedback(dq, score)
    dq.feedback = feedback

    # 构建答案要点响应
    answer_points = [
        {
            "content": ap.content,
            "keywords": ap.keywords,
            "weight": ap.weight,
            "is_mandatory": ap.is_mandatory
        }
        for ap in dq.question.answer_points
    ]

    return AnswerResponse(
        session_id=request.session_id,
        question_id=request.question_id,
        is_correct=score >= dq.question.scoring_standard.pass_score,
        score=score,
        feedback=feedback,
        answer_points=answer_points
    )


@app.post("/api/drill/report", response_model=ReportResponse,
    dependencies=[Depends(verify_api_key), Depends(rate_limit_dependency)])
async def get_report(request: ReportRequest):
    """生成演练报告"""
    session = rule_engine.get_session(request.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    # 计算总分
    answered_questions = [dq for dq in session.questions if dq.is_answered]
    if not answered_questions:
        raise HTTPException(status_code=400, detail="尚未回答任何问题")

    total_score = sum(dq.score or 0 for dq in answered_questions)
    avg_score = total_score / len(answered_questions)

    # 计算各维度得分
    type_scores: Dict[str, List[float]] = {}
    for dq in answered_questions:
        qtype = dq.question.question_type.value
        if qtype not in type_scores:
            type_scores[qtype] = []
        type_scores[qtype].append(dq.score or 0)

    knowledge_score = sum(type_scores.get("专业知识", [])) / max(len(type_scores.get("专业知识", [])), 1)
    process_score = sum(type_scores.get("制度流程", [])) / max(len(type_scores.get("制度流程", [])), 1)
    emergency_score = sum(type_scores.get("应急处理", [])) / max(len(type_scores.get("应急处理", [])), 1)
    informed_score = sum(type_scores.get("知情告知", [])) / max(len(type_scores.get("知情告知", [])), 1)

    # 合规得分
    compliance_scores = []
    for dq in answered_questions:
        if dq.user_answer:
            is_compliant, _ = response_generator.validate_compliance(dq.user_answer)
            compliance_scores.append(10 if is_compliant else 7)
    compliance_score = sum(compliance_scores) / max(len(compliance_scores), 1)

    # 要点覆盖率
    coverage_rates = []
    for dq in answered_questions:
        if dq.user_answer:
            key_points = response_generator.extract_key_points(dq.user_answer, dq.question)
            coverage_rates.append(key_points["coverage_rate"] * 100)
    coverage_rate = sum(coverage_rates) / max(len(coverage_rates), 1)

    # 分类分析
    category_scores: Dict[str, List[float]] = {}
    for dq in answered_questions:
        cat = dq.question.category.value
        if cat not in category_scores:
            category_scores[cat] = []
        category_scores[cat].append(dq.score or 0)

    # 计算各类别平均分
    category_avg = {k: sum(v) / len(v) for k, v in category_scores.items()}

    # 找出强项和弱项
    sorted_categories = sorted(category_avg.items(), key=lambda x: x[1], reverse=True)
    strong_points = [cat for cat, score in sorted_categories[:2] if score >= 7]
    weak_points = [cat for cat, score in sorted_categories[-2:] if score < 6]

    # 生成建议
    suggestions = []
    if weak_points:
        suggestions.append(f"建议加强{weak_points[0]}相关知识学习")
    if avg_score < 7:
        suggestions.append("建议系统学习相关制度和流程")
    if len(answered_questions) < len(session.questions):
        suggestions.append("建议完成所有问题的回答")

    # 总体评价
    if avg_score >= 8.5:
        overall_comment = "优秀！科室迎检准备充分，回答规范流畅。"
    elif avg_score >= 7:
        overall_comment = "良好，科室迎检能力达标，仍有提升空间。"
    elif avg_score >= 6:
        overall_comment = "合格，需针对薄弱环节加强培训。"
    else:
        overall_comment = "需加强培训，建议系统学习相关制度流程。"

    # 构建问题详情
    questions_detail = []
    for dq in answered_questions:
        key_points = response_generator.extract_key_points(dq.user_answer, dq.question) if dq.user_answer else {"covered": [], "missing": []}
        questions_detail.append({
            "id": dq.question.id,
            "text": dq.question.content,
            "category": dq.question.category.value,
            "user_answer": dq.user_answer or "",
            "standard_points": [ap.content for ap in dq.question.answer_points],
            "user_points": [p["content"] for p in key_points.get("covered", [])],
            "score": dq.score or 0,
            "max_score": dq.question.scoring_standard.total_score
        })

    return ReportResponse(
        session_id=request.session_id,
        department=session.department.value,
        category=session.category.value,
        examinee=getattr(session, 'examinee', ''),
        total_score=round(avg_score, 1),
        knowledge_score=round(knowledge_score, 1),
        process_score=round(process_score, 1),
        emergency_score=round(emergency_score, 1),
        informed_score=round(informed_score, 1),
        compliance_score=round(compliance_score, 1),
        coverage_rate=round(coverage_rate, 1),
        pass_status="通过" if avg_score >= 6 else "未通过",
        progress=session.get_progress(),
        questions=questions_detail,
        strong_points=strong_points,
        weak_points=weak_points,
        suggestions=suggestions,
        overall_comment=overall_comment
    )


@app.get("/api/drill/session/{session_id}",
    dependencies=[Depends(verify_api_key), Depends(rate_limit_dependency)])
async def get_session_info(session_id: str):
    """获取会话信息"""
    session = rule_engine.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="会话不存在")

    return session.to_dict()


@app.delete("/api/drill/session/{session_id}",
    dependencies=[Depends(verify_api_key), Depends(rate_limit_dependency)])
async def delete_session(session_id: str):
    """删除会话"""
    success = rule_engine.remove_session(session_id)
    if not success:
        raise HTTPException(status_code=404, detail="会话不存在")

    return {"message": "会话已删除"}


@app.get("/api/stats",
    dependencies=[Depends(rate_limit_dependency)])
async def get_stats():
    """获取题库统计信息"""
    return question_bank.get_statistics()


# 启动服务器
def run_server(host: str = "0.0.0.0", port: int = 8000):
    """运行 API 服务器"""
    uvicorn.run(app, host=host, port=port)


if __name__ == "__main__":
    run_server()