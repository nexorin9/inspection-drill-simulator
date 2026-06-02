# Inspection Drill Script Generator

> Simulates inspection/grade review interview scenarios, generates department response prompts for medical affairs departments to efficiently prepare for inspections.

## Background

Grade reviews and unannounced inspections are major assessments every hospital must face. Previously, manual memorization and verbal spot-checks were inefficient, narrow in coverage, and placed heavy pressure on departments. This tool aims to:

- **Reduce preparation time**: Auto-generate Q&A pairs for departments to practice independently anytime
- **Standardize response scripts**: Structured response points conforming to domestic compliance expression habits, avoiding improper statements due to stage fright
- **Identify weak areas**: Through scoring and statistics, recognize which questions departments are most likely to lose points on, allowing targeted improvement

## Features

- **Multi-scenario coverage**: Supports six inspection categories - medical quality, nursing management, pharmacy management, hospital infection control, clinical pathways, and medical record management
- **Dual-mode usage**: CLI offline drill (suitable for department self-practice) and Web interface (suitable for group demonstrations)
- **Intelligent question selection**: Auto-filter by department type, question category, and difficulty level; supports deduplication and progress tracking
- **Simulated response generation**: Generates compliance-conforming response points based on a rule engine
- **Scoring and reporting**: Auto-scoring, generates printable drill reports with export support

## Installation

### Requirements

- Python 3.10+
- pip

### Installation Steps

```bash
# Clone the repository
git clone <repository-url>
cd inspection-drill-simulator

# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt
```

## Usage

### CLI Mode

```bash
cd inspection-drill-simulator

# Select department and inspection category to start drill
python -m src.cli --department 内科 --category 医疗质量

# Specify number of questions
python -m src.cli --department 外科 --category 护理管理 --count 10

# Export report to specified path
python -m src.cli --department 内科 --category 医疗质量 --output ./report.html
```

### Web Interface Mode

```bash
cd inspection-drill-simulator
python -m src.main --mode web
```

Then access http://localhost:8000 in your browser to use the graphical interface for drills.

### Web API Mode

For API calls:

```bash
cd inspection-drill-simulator
python -m src.main --mode api
```

The API service will start at http://localhost:8000, visit http://localhost:8000/docs to view Swagger API documentation.

#### Main API Endpoints

| Endpoint | Method | Description |
|------|------|------|
| `/api/departments` | GET | Get department list |
| `/api/categories` | GET | Get inspection categories |
| `/api/drill/start` | POST | Start new drill |
| `/api/drill/question` | GET | Get next question |
| `/api/drill/answer` | POST | Submit answer |
| `/api/drill/report` | GET | Generate drill report |

## Configuration

### Question Bank Configuration

The question bank is stored in `data/question_bank.yaml` and can be added or modified as needed:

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

### Difficulty Distribution

Default question difficulty is set via the `difficulty` field (1-5) in the YAML file. You can adjust the extraction ratio for different difficulty questions in `src/config.py`.

### Logging Configuration

Logs are output to console and `logs/app.log` by default. You can modify log level and output path in `src/logging_config.py`.

## Example Screenshots

See the `docs/` directory:

- `cli-example.txt` - CLI drill output example
- `web-example.txt` - Web interface example
- `report-example.txt` - Drill report example

## Project Structure

```
inspection-drill-simulator/
├── data/              # Question bank data (YAML format)
├── templates/         # Web page templates (Jinja2)
├── static/           # Static resources (CSS)
├── src/              # Source code
│   ├── models.py     # Data models
│   ├── rule_engine.py    # Rule engine (question selection logic)
│   ├── response_generator.py  # Response generator
│   ├── scorer.py     # Scoring engine
│   ├── session.py    # Drill session management
│   ├── cli.py        # CLI entry point
│   ├── api.py        # FastAPI service
│   ├── main.py       # Main program entry
│   └── config.py     # Configuration management
├── tests/            # Unit tests
└── scripts/          # Utility scripts
```

## FAQ

**Q: Can the question bank be customized?**
A: Yes. Simply edit the `data/question_bank.yaml` file, adding new questions following the existing format.

**Q: How to add a new inspection category?**
A: You need to add the new category to both the `InspectionCategory` enum in `src/models.py` and in `data/question_bank.yaml`.

**Q: What formats does the report support for export?**
A: Currently HTML format is supported, which can be directly printed to PDF. Excel/PDF export features are under development.

**Q: Does CLI mode support Chinese display?**
A: Yes. CLI uses UTF-8 encoding and displays correctly on Windows Chinese systems.

## License

MIT License

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
