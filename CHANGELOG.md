# 更新日志

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-06-02

### 添加

- **多场景检查类别支持**
  - 医疗质量
  - 护理管理
  - 药事管理
  - 院感防控
  - 临床路径
  - 病案管理

- **双模式使用**
  - CLI 离线演练模式
  - Web 界面模式（支持图形化操作）
  - Web API 模式（提供 RESTful 接口）

- **智能抽题系统**
  - 按科室类型筛选
  - 按问题分类筛选
  - 按难度系数筛选
  - 题目去重逻辑
  - 演练进度跟踪

- **话术生成器**
  - 基于规则引擎生成回答要点
  - 支持多种问题类型（专业知识/制度流程/应急处理/知情告知）
  - 合规表述校验

- **评分引擎**
  - 要点覆盖率计算
  - 合规表述加分逻辑
  - 总分和分项分计算
  - 评分建议生成

- **演练报告**
  - HTML 格式报告生成
  - 可打印样式
  - 答案要点对比显示

- **数据管理**
  - 题库 YAML 格式管理
  - Excel 导入导出功能（exporter.py）
  - 测试数据生成工具

- **统计模块**
  - 演练记录存储
  - 科室得分统计
  - 问题类别正确率分析
  - 薄弱环节识别

- **部署支持**
  - Dockerfile
  - docker-compose.yml
  - 环境变量配置示例（.env.example）

- **测试覆盖**
  - 数据模型测试
  - 规则引擎测试
  - 评分引擎测试
  - API 集成测试
  - CLI 测试

### 已知问题

- Excel/PDF 导出功能仍在完善中，当前版本仅支持 HTML 格式报告
- LLM 辅助生成模拟回答功能需要配置外部 API密钥，当前版本基于规则引擎生成回答要点

### 技术栈

- Python 3.10+
- FastAPI (Web API)
- Jinja2 (模板渲染)
- PyYAML (配置管理)
- pytest (测试框架)
- colorama (CLI 美化)