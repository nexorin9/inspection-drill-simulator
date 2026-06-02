# 迎检演练话术生成器

> 模拟飞检/等级评审访谈场景，生成科室应知应会话术提示，帮助医务科迎检前高效演练。

## 项目背景

等级评审、飞行检查是每家医院都必须面对的「大考」。以往靠人工背题、口头抽查，效率低、覆盖窄、科室压力大。本工具旨在：

- **降低迎检准备的时间成本**：自动生成问答对，科室可随时自主演练
- **统一话术标准**：回答要点结构化，符合国内合规表述习惯，避免临场紧张导致的表述不当
- **发现薄弱环节**：通过评分和统计，识别科室在哪些问题上最容易失分，针对性加强

## 功能特性

- **多场景覆盖**：支持医疗质量、护理管理、药事管理、院感防控、临床路径、病案管理六大检查类别
- **双模式使用**：CLI 离线演练（适合科室自行练习）和 Web 界面（适合集体演示）
- **智能抽题**：按科室类型、问题分类、难度系数自动筛选，支持去重和进度跟踪
- **模拟回答生成**：基于规则引擎生成符合国内合规表述的回答要点
- **评分与报告**：自动评分，生成可打印的演练报告，支持导出

## 安装

### 环境要求

- Python 3.10+
- pip

### 安装步骤

```bash
# 克隆仓库
git clone <repository-url>
cd inspection-drill-simulator

# 创建虚拟环境（推荐）
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

## 使用方法

### CLI 模式

```bash
cd inspection-drill-simulator

# 选择科室和检查类别开始演练
python -m src.cli --department 内科 --category 医疗质量

# 指定题目数量
python -m src.cli --department 外科 --category 护理管理 --count 10

# 导出报告到指定路径
python -m src.cli --department 内科 --category 医疗质量 --output ./report.html
```

### Web 界面模式

```bash
cd inspection-drill-simulator
python -m src.main --mode web
```

然后在浏览器访问 http://localhost:8000 即可使用图形化界面进行演练。

### Web API 模式

如需通过 API 调用：

```bash
cd inspection-drill-simulator
python -m src.main --mode api
```

API 服务将在 http://localhost:8000 启动，可访问 http://localhost:8000/docs 查看 Swagger API 文档。

#### 主要 API 端点

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/departments` | GET | 获取科室列表 |
| `/api/categories` | GET | 获取检查类别 |
| `/api/drill/start` | POST | 开始新演练 |
| `/api/drill/question` | GET | 获取下一道题 |
| `/api/drill/answer` | POST | 提交回答 |
| `/api/drill/report` | GET | 生成演练报告 |

## 配置说明

### 题库配置

题库存放于 `data/question_bank.yaml`，可按需添加或修改题目：

```yaml
question_bank:
  medical_quality:
    - question: "科室如何开展医疗质量持续改进工作？"
      key_points:
        - "建立了科级质量管理体系"
        - "定期开展质量安全分析"
        - "有明确的改进措施和追踪记录"
      scoring:
        - name: "体系完整性"
          weight: 30
        - name: "数据支撑"
          weight: 30
        - name: "改进效果"
          weight: 40
```

### 难度分布

默认题目难度在 YAML 中通过 `difficulty` 字段设置（1-5 分），可在 `src/config.py` 中调整不同难度题目的抽取比例。

### 日志配置

日志默认输出到控制台和 `logs/app.log`，可在 `src/logging_config.py` 中修改日志级别和输出路径。

## 示例截图

详见 `docs/` 目录：

- `cli-example.txt` - CLI 演练输出示例
- `web-example.txt` - Web 界面示例
- `report-example.txt` - 演练报告示例

## 项目结构

```
inspection-drill-simulator/
├── data/              # 题库数据（YAML 格式）
├── templates/         # Web 页面模板（Jinja2）
├── static/           # 静态资源（CSS）
├── src/              # 源代码
│   ├── models.py     # 数据模型
│   ├── rule_engine.py    # 规则引擎（抽题逻辑）
│   ├── response_generator.py  # 话术生成器
│   ├── scorer.py     # 评分引擎
│   ├── session.py    # 演练会话管理
│   ├── cli.py        # CLI 入口
│   ├── api.py        # FastAPI 服务
│   ├── main.py       # 主程序入口
│   └── config.py     # 配置管理
├── tests/            # 单元测试
└── scripts/          # 工具脚本
```

## 常见问题

**Q: 题目库是否可以自定义？**
A: 可以。直接编辑 `data/question_bank.yaml` 文件，按照现有格式添加新题目即可。

**Q: 如何添加新的检查类别？**
A: 需要同时在 `src/models.py` 的 `InspectionCategory` 枚举和 `data/question_bank.yaml` 中添加新类别。

**Q: 报告支持哪些格式导出？**
A: 目前支持 HTML 格式，可直接打印为 PDF。Excel/PDF 导出功能正在开发中。

**Q: CLI 模式是否支持中文显示？**
A: 支持。CLI 使用 UTF-8 编码，在 Windows 中文系统上可正常显示。

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |