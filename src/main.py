"""
迎检演练话术生成器 - 主程序入口
整合 CLI 和 API 双模式启动
"""
import sys
import os
import logging
from typing import Optional

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.config import load_config, get_default_config
from src.logging_config import setup_logging

# 当前版本
__version__ = "1.0.0"
__author__ = "Inspection Drill Team"


def print_banner():
    """打印横幅"""
    banner = """
╔══════════════════════════════════════════════════════════════╗
║                  迎检演练话术生成器                           ║
║          Inspection Drill Simulator v1.0                     ║
║                                                              ║
║  模拟飞检/等级评审访谈场景，生成科室应知应会话术提示           ║
╚══════════════════════════════════════════════════════════════╝
"""
    print(banner)


def run_cli():
    """运行 CLI 模式"""
    from src.cli import DrillCLI

    cli = DrillCLI()
    cli.run_interactive()


def run_api(host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """运行 API 模式"""
    import uvicorn
    from src.api import app

    print(f"启动 API 服务器: http://{host}:{port}")
    print(f"API 文档: http://{host}:{port}/docs")

    uvicorn.run(
        app,
        host=host,
        port=port,
        reload=reload,
        log_level="info"
    )


def main():
    """主入口"""
    import argparse

    parser = argparse.ArgumentParser(
        description="迎检演练话术生成器 - 模拟飞检/等级评审访谈场景",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  # CLI 交互模式
  python -m src.main

  # API 服务模式
  python -m src.main --server

  # 指定端口
  python -m src.main --server --port 8080

  # CLI 快速模式
  python -m src.main -d 内科 -c 医疗质量 -q 5
"""
    )

    parser.add_argument(
        "--version", "-v",
        action="version",
        version=f"%(prog)s {__version__}"
    )

    # CLI 模式参数
    parser.add_argument(
        "--department", "-d",
        help="科室类型（如：内科、外科、急诊科）"
    )
    parser.add_argument(
        "--category", "-c",
        help="检查类别（如：医疗质量、护理管理）"
    )
    parser.add_argument(
        "--questions", "-q",
        type=int,
        default=5,
        help="题目数量（默认5）"
    )
    parser.add_argument(
        "--question-bank", "-b",
        help="题库文件路径"
    )
    parser.add_argument(
        "--export", "-e",
        help="导出报告路径"
    )
    parser.add_argument(
        "--stats", "-s",
        action="store_true",
        help="显示题库统计"
    )

    # API 模式参数
    parser.add_argument(
        "--server", "-S",
        action="store_true",
        help="启动 API 服务模式"
    )
    parser.add_argument(
        "--host",
        default="0.0.0.0",
        help="API 服务绑定地址（默认 0.0.0.0）"
    )
    parser.add_argument(
        "--port", "-p",
        type=int,
        default=8000,
        help="API 服务端口（默认 8000）"
    )
    parser.add_argument(
        "--reload",
        action="store_true",
        help="启用热重载（仅开发环境）"
    )

    # 日志配置
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="日志级别"
    )

    args = parser.parse_args()

    # 配置日志
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)

    # 打印横幅
    print_banner()

    # 加载配置
    try:
        config = load_config()
        logger.info("配置加载成功")
    except Exception as e:
        logger.warning(f"配置加载失败，使用默认配置: {e}")
        config = get_default_config()

    # 判断运行模式
    if args.server:
        # API 服务模式
        logger.info("启动 API 服务模式")
        run_api(host=args.host, port=args.port, reload=args.reload)
    elif args.department and args.category:
        # CLI 快速模式
        from src.cli import DrillCLI

        logger.info(f"CLI 快速模式: 科室={args.department}, 类别={args.category}")

        cli = DrillCLI(question_bank_path=args.question_bank)

        # 解析科室
        from src.models import DepartmentType, InspectionCategory

        dept_map = {d.value: d for d in DepartmentType}
        dept = dept_map.get(args.department)
        if not dept:
            print(f"未知科室: {args.department}")
            print("可用科室:", ", ".join(d.value for d in DepartmentType))
            return 1

        # 解析检查类别
        cat_map = {c.value: c for c in InspectionCategory}
        cat = cat_map.get(args.category)
        if not cat:
            print(f"未知检查类别: {args.category}")
            print("可用类别:", ", ".join(c.value for c in InspectionCategory))
            return 1

        # 创建会话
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

        # 快速问答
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

        # 完成
        total_score = sum(dq.score or 0 for dq in session.questions) / len(session.questions)
        session.finish(total_score)

        cli.print_report()

        # 导出
        if args.export:
            cli.export_report(args.export)

        return 0
    else:
        # CLI 交互模式
        logger.info("启动 CLI 交互模式")
        run_cli()
        return 0

    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        print("\n\n程序已退出")
        sys.exit(0)
    except Exception as e:
        logging.error(f"程序异常退出: {e}", exc_info=True)
        sys.exit(1)