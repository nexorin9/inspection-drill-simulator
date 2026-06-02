"""
CLI 美化模块 - 实现 CLI 界面的中文美化
"""
import sys
import os

# 跨平台 colorama 检测
try:
    from colorama import init, Fore, Back, Style
    init(autoreset=True)
    COLORAMA_AVAILABLE = True
except ImportError:
    COLORAMA_AVAILABLE = False
    # 提供 stub 类
    class Fore:
        BLACK = RED = GREEN = YELLOW = BLUE = MAGENTA = CYAN = WHITE = RESET = ''
    class Back:
        BLACK = RED = GREEN = YELLOW = BLUE = MAGENTA = CYAN = WHITE = RESET = ''
    class Style:
        RESET_ALL = BRIGHT = DIM = NORMAL = ''

from typing import Optional, List, Dict, Any


# 中文环境检测
def is_windows() -> bool:
    return sys.platform == 'win32' or os.name == 'nt'


def is_utf8_environment() -> bool:
    """检测是否为 UTF-8 环境"""
    return sys.getdefaultencoding().lower() in ('utf-8', 'utf8')


class ConsoleColors:
    """控制台颜色类"""

    # 基础色
    RED = '\033[91m' if not COLORAMA_AVAILABLE else Fore.RED
    GREEN = '\033[92m' if not COLORAMA_AVAILABLE else Fore.GREEN
    YELLOW = '\033[93m' if not COLORAMA_AVAILABLE else Fore.YELLOW
    BLUE = '\033[94m' if not COLORAMA_AVAILABLE else Fore.BLUE
    MAGENTA = '\033[95m' if not COLORAMA_AVAILABLE else Fore.MAGENTA
    CYAN = '\033[96m' if not COLORAMA_AVAILABLE else Fore.CYAN
    WHITE = '\033[97m' if not COLORAMA_AVAILABLE else Fore.WHITE
    RESET = '\033[0m' if not COLORAMA_AVAILABLE else Fore.RESET

    # 背景色
    BACK_RED = '\033[41m' if not COLORAMA_AVAILABLE else Back.RED
    BACK_GREEN = '\033[42m' if not COLORAMA_AVAILABLE else Back.GREEN
    BACK_YELLOW = '\033[43m' if not COLORAMA_AVAILABLE else Back.YELLOW
    BACK_BLUE = '\033[44m' if not COLORAMA_AVAILABLE else Back.BLUE

    # 样式
    BRIGHT = '\033[1m' if not COLORAMA_AVAILABLE else Style.BRIGHT
    DIM = '\033[2m' if not COLORAMA_AVAILABLE else Style.DIM
    NORMAL = '\033[22m' if not COLORAMA_AVAILABLE else Style.NORMAL
    RESET_ALL = '\033[0m' if not COLORAMA_AVAILABLE else Style.RESET_ALL


class ConsoleOutput:
    """控制台输出类"""

    def __init__(self, use_colors: bool = True):
        self.use_colors = use_colors and COLORAMA_AVAILABLE

    def _colorize(self, text: str, color: str) -> str:
        """添加颜色的Helper"""
        if not self.use_colors:
            return text
        return f"{color}{text}{ConsoleColors.RESET}"

    def print_header(self, text: str, width: int = 60) -> None:
        """打印标题头"""
        border = "=" * width
        print(self._colorize(border, ConsoleColors.CYAN))
        print(self._colorize(f"  {text}", ConsoleColors.BRIGHT))
        print(self._colorize(border, ConsoleColors.CYAN))

    def print_section(self, text: str) -> None:
        """打印分节标题"""
        print()
        print(self._colorize(f"▶ {text}", ConsoleColors.GREEN))
        print(self._colorize("-" * 40, ConsoleColors.DIM))

    def print_info(self, text: str) -> None:
        """打印信息"""
        print(self._colorize(f"  ℹ {text}", ConsoleColors.BLUE))

    def print_success(self, text: str) -> None:
        """打印成功信息"""
        print(self._colorize(f"  ✓ {text}", ConsoleColors.GREEN))

    def print_warning(self, text: str) -> None:
        """打印警告信息"""
        print(self._colorize(f"  ⚠ {text}", ConsoleColors.YELLOW))

    def print_error(self, text: str) -> None:
        """打印错误信息"""
        print(self._colorize(f"  ✗ {text}", ConsoleColors.RED))

    def print_question(self, text: str) -> None:
        """打印问题"""
        print(self._colorize(f"  ❓ {text}", ConsoleColors.MAGENTA))

    def print_text(self, text: str) -> None:
        """打印普通文本"""
        print(text)

    def print_bold(self, text: str) -> None:
        """打印粗体文本"""
        print(self._colorize(text, ConsoleColors.BRIGHT))


class ProgressBar:
    """进度条类"""

    def __init__(
        self,
        total: int,
        prefix: str = "进度",
        width: int = 40,
        use_colors: bool = True
    ):
        self.total = total
        self.prefix = prefix
        self.width = width
        self.use_colors = use_colors and COLORAMA_AVAILABLE
        self.current = 0

    def _get_color(self) -> str:
        """根据进度获取颜色"""
        if self.current / self.total < 0.3:
            return ConsoleColors.RED
        elif self.current / self.total < 0.7:
            return ConsoleColors.YELLOW
        else:
            return ConsoleColors.GREEN

    def _build_bar(self) -> str:
        """构建进度条"""
        filled = int(self.width * self.current / self.total)
        bar = "█" * filled + "░" * (self.width - filled)
        percent = 100 * self.current / self.total
        return f"[{bar}] {percent:.1f}%"

    def show(self, current: Optional[int] = None, text: str = "") -> None:
        """显示进度"""
        if current is not None:
            self.current = current

        bar = self._build_bar()
        color = self._get_color() if self.use_colors else ""

        output = f"\r{self.prefix}: {bar}"
        if text:
            output += f" {text}"

        if self.use_colors:
            output = f"{color}{output}{ConsoleColors.RESET}"

        print(output, end='', flush=True)

        if self.current >= self.total:
            print()  # 换行

    def increment(self, delta: int = 1, text: str = "") -> None:
        """增加进度"""
        self.current = min(self.current + delta, self.total)
        self.show(text=text)


class TablePrinter:
    """表格输出类"""

    def __init__(self, headers: List[str], use_colors: bool = True):
        self.headers = headers
        self.use_colors = use_colors and COLORAMA_AVAILABLE
        self.rows: List[List[str]] = []
        self.column_widths: List[int] = [len(h) for h in headers]

    def add_row(self, row: List[str]) -> None:
        """添加行"""
        self.rows.append(row)
        # 更新列宽
        for i, cell in enumerate(row):
            self.column_widths[i] = max(self.column_widths[i], len(str(cell)))

    def _format_cell(self, cell: str, width: int, color: str = "") -> str:
        """格式化单元格"""
        text = str(cell).ljust(width)
        if self.use_colors and color:
            return f"{color}{text}{ConsoleColors.RESET}"
        return text

    def print_table(self) -> None:
        """打印表格"""
        # 打印表头
        header_line = "|".join(
            self._format_cell(h, w, ConsoleColors.CYAN)
            for h, w in zip(self.headers, self.column_widths)
        )
        print(self._colorize(header_line, ConsoleColors.BRIGHT))
        print(self._colorize("-" * len(header_line), ConsoleColors.DIM))

        # 打印数据行
        for i, row in enumerate(self.rows):
            row_line = "|".join(
                self._format_cell(cell, w)
                for cell, w in zip(row, self.column_widths)
            )
            print(row_line)

    def _colorize(self, text: str, color: str) -> str:
        if not self.use_colors:
            return text
        return f"{color}{text}{ConsoleColors.RESET}"


class MenuDisplay:
    """菜单显示类"""

    def __init__(self, title: str, use_colors: bool = True):
        self.title = title
        self.use_colors = use_colors and COLORAMA_AVAILABLE
        self.items: List[Dict[str, Any]] = []

    def add_item(self, key: str, label: str, description: str = "") -> None:
        """添加菜单项"""
        self.items.append({
            'key': key,
            'label': label,
            'description': description
        })

    def print_menu(self) -> None:
        """打印菜单"""
        print()
        title_bar = "-" * (50 - len(self.title))
        print(self._colorize("[=] %s [=]%s" % (self.title, title_bar), ConsoleColors.CYAN))
        print(self._colorize("|", ConsoleColors.CYAN))

        for item in self.items:
            key_str = "[%s]" % item['key']
            label = item['label']
            desc = item.get('description', '')

            if desc:
                line = "|  %-4s %-20s  %s" % (key_str, label, desc)
            else:
                line = "|  %-4s %s" % (key_str, label)

            print(self._colorize(line, ConsoleColors.WHITE))

        print(self._colorize("|", ConsoleColors.CYAN))
        print(self._colorize("+" + "-" * 52, ConsoleColors.CYAN))

    def _colorize(self, text: str, color: str) -> str:
        if not self.use_colors:
            return text
        return f"{color}{text}{ConsoleColors.RESET}"


class ConfirmDialog:
    """确认对话框"""

    def __init__(self, use_colors: bool = True):
        self.use_colors = use_colors and COLORAMA_AVAILABLE

    def confirm(self, message: str, default: bool = False) -> bool:
        """显示确认对话框"""
        suffix = "[Y/n]" if default else "[y/N]"
        color = ConsoleColors.GREEN if default else ConsoleColors.YELLOW

        while True:
            prompt = f"{message} {self._colorize(suffix, color)}: "
            response = input(prompt).strip().lower()

            if not response:
                return default

            if response in ('y', 'yes', '是', '确认'):
                return True
            if response in ('n', 'no', '否', '取消'):
                return False

            print(self._colorize("请输入 y 或 n", ConsoleColors.RED))

    def _colorize(self, text: str, color: str) -> str:
        if not self.use_colors:
            return text
        return f"{color}{text}{ConsoleColors.RESET}"


def create_progress_bar(total: int, prefix: str = "进度") -> ProgressBar:
    """创建进度条的工厂函数"""
    return ProgressBar(total, prefix)


def create_table(headers: List[str]) -> TablePrinter:
    """创建表格的工厂函数"""
    return TablePrinter(headers)


def create_menu(title: str) -> MenuDisplay:
    """创建菜单的工厂函数"""
    return MenuDisplay(title)


# 全局输出器
_default_output = ConsoleOutput()


def print_header(text: str, width: int = 60) -> None:
    _default_output.print_header(text, width)


def print_section(text: str) -> None:
    _default_output.print_section(text)


def print_info(text: str) -> None:
    _default_output.print_info(text)


def print_success(text: str) -> None:
    _default_output.print_success(text)


def print_warning(text: str) -> None:
    _default_output.print_warning(text)


def print_error(text: str) -> None:
    _default_output.print_error(text)


def print_question(text: str) -> None:
    _default_output.print_question(text)


def print_bold(text: str) -> None:
    _default_output.print_bold(text)