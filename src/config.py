"""
配置管理 - 实现配置文件管理，支持自定义题库路径和难度分布
"""
import os
import yaml
from typing import Dict, Optional, Any
from pathlib import Path
from dataclasses import dataclass, field


DEFAULT_CONFIG = {
    'data_dir': 'data',
    'question_bank_path': 'data/question_bank.yaml',
    'templates_dir': 'templates',
    'static_dir': 'static',
    'logs_dir': 'logs',
    'difficulty_distribution': {
        '简单': 0.2,
        '中等': 0.5,
        '困难': 0.3
    },
    'category_weights': {
        '医疗质量': 1.0,
        '护理管理': 1.0,
        '药事管理': 1.0,
        '院感防控': 1.0,
        '临床路径': 1.0,
        '病案管理': 1.0
    },
    'session': {
        'max_duration_minutes': 60,
        'default_num_questions': 5,
        'enable_hints': True,
        'max_hints_per_question': 3
    },
    'scoring': {
        'mandatory_point_weight': 2.0,
        'optional_point_weight': 1.0,
        'compliance_bonus': 0.5,
        'passing_score': 60
    },
    'api': {
        'host': '0.0.0.0',
        'port': 8000,
        'enable_cors': True,
        'api_keys': []
    },
    'logging': {
        'level': 'INFO',
        'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        'file_enabled': True,
        'console_enabled': True
    }
}


@dataclass
class Config:
    """配置类"""
    data_dir: str = 'data'
    question_bank_path: str = 'data/question_bank.yaml'
    templates_dir: str = 'templates'
    static_dir: str = 'static'
    logs_dir: str = 'logs'

    difficulty_distribution: Dict[str, float] = field(default_factory=lambda: {
        '简单': 0.2,
        '中等': 0.5,
        '困难': 0.3
    })

    category_weights: Dict[str, float] = field(default_factory=lambda: {
        '医疗质量': 1.0,
        '护理管理': 1.0,
        '药事管理': 1.0,
        '院感防控': 1.0,
        '临床路径': 1.0,
        '病案管理': 1.0
    })

    session_config: Dict[str, Any] = field(default_factory=lambda: {
        'max_duration_minutes': 60,
        'default_num_questions': 5,
        'enable_hints': True,
        'max_hints_per_question': 3
    })

    scoring_config: Dict[str, Any] = field(default_factory=lambda: {
        'mandatory_point_weight': 2.0,
        'optional_point_weight': 1.0,
        'compliance_bonus': 0.5,
        'passing_score': 60
    })

    api_config: Dict[str, Any] = field(default_factory=lambda: {
        'host': '0.0.0.0',
        'port': 8000,
        'enable_cors': True,
        'api_keys': []
    })

    logging_config: Dict[str, Any] = field(default_factory=lambda: {
        'level': 'INFO',
        'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        'file_enabled': True,
        'console_enabled': True
    })

    @classmethod
    def from_dict(cls, data: Dict) -> 'Config':
        """从字典创建配置"""
        config = cls()
        for key, value in data.items():
            if hasattr(config, key):
                setattr(config, key, value)
        return config

    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            'data_dir': self.data_dir,
            'question_bank_path': self.question_bank_path,
            'templates_dir': self.templates_dir,
            'static_dir': self.static_dir,
            'logs_dir': self.logs_dir,
            'difficulty_distribution': self.difficulty_distribution,
            'category_weights': self.category_weights,
            'session_config': self.session_config,
            'scoring_config': self.scoring_config,
            'api_config': self.api_config,
            'logging_config': self.logging_config
        }


class ConfigManager:
    """配置管理器"""

    def __init__(self, config_path: Optional[str] = None):
        self.config_path = config_path
        self.config: Config = Config()
        if config_path and os.path.exists(config_path):
            self.load(config_path)
        else:
            self.config = Config.from_dict(DEFAULT_CONFIG)

    def load(self, config_path: str) -> None:
        """加载配置文件"""
        with open(config_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        self.config = Config.from_dict(data)
        self._validate()

    def save(self, config_path: Optional[str] = None) -> None:
        """保存配置文件"""
        path = config_path or self.config_path
        if not path:
            raise ValueError("未指定配置文件路径")

        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as f:
            yaml.dump(self.config.to_dict(), f, allow_unicode=True, default_flow_style=False)

    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        return getattr(self.config, key, default)

    def set(self, key: str, value: Any) -> None:
        """设置配置值"""
        if hasattr(self.config, key):
            setattr(self.config, key, value)

    def update_difficulty_distribution(self, distribution: Dict[str, float]) -> None:
        """更新难度分布"""
        self._validate_difficulty_distribution(distribution)
        self.config.difficulty_distribution = distribution

    def update_category_weights(self, weights: Dict[str, float]) -> None:
        """更新类别权重"""
        self._validate_category_weights(weights)
        self.config.category_weights = weights

    def _validate(self) -> None:
        """验证配置"""
        self._validate_difficulty_distribution(self.config.difficulty_distribution)
        self._validate_category_weights(self.config.category_weights)

        if self.config.session_config['max_duration_minutes'] <= 0:
            raise ValueError("最大演练时长必须大于0")
        if self.config.session_config['default_num_questions'] <= 0:
            raise ValueError("默认题目数量必须大于0")
        if self.config.scoring_config['passing_score'] < 0 or self.config.scoring_config['passing_score'] > 100:
            raise ValueError("及格分数必须在0-100之间")

    def _validate_difficulty_distribution(self, distribution: Dict[str, float]) -> None:
        """验证难度分布"""
        total = sum(distribution.values())
        if abs(total - 1.0) > 0.001:
            raise ValueError(f"难度分布总和必须为1.0，当前为{total}")

        valid_levels = {'简单', '中等', '困难'}
        for level in distribution.keys():
            if level not in valid_levels:
                raise ValueError(f"无效的难度级别: {level}，有效值为: {valid_levels}")

    def _validate_category_weights(self, weights: Dict[str, float]) -> None:
        """验证类别权重"""
        valid_categories = {'医疗质量', '护理管理', '药事管理', '院感防控', '临床路径', '病案管理'}
        for category in weights.keys():
            if category not in valid_categories:
                raise ValueError(f"无效的检查类别: {category}，有效值为: {valid_categories}")

    @staticmethod
    def create_default_config(config_dir: str = '.') -> str:
        """创建默认配置文件，返回配置文件路径"""
        config_path = os.path.join(config_dir, 'config.yaml')
        os.makedirs(config_dir, exist_ok=True)

        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(DEFAULT_CONFIG, f, allow_unicode=True, default_flow_style=False)

        return config_path

    @staticmethod
    def get_default_config() -> Dict:
        """获取默认配置字典"""
        return DEFAULT_CONFIG.copy()


def get_config_manager(config_path: Optional[str] = None) -> ConfigManager:
    """获取配置管理器单例"""
    return ConfigManager(config_path)


def load_config(config_path: Optional[str] = None) -> Dict:
    """
    加载配置（兼容接口）

    Args:
        config_path: 配置文件路径，默认使用 config.yaml

    Returns:
        配置字典
    """
    if config_path is None:
        config_path = os.path.join(os.path.dirname(__file__), '..', 'config.yaml')

    manager = ConfigManager(config_path) if os.path.exists(config_path) else ConfigManager()
    return manager.config.to_dict()


def get_default_config() -> Dict:
    """获取默认配置（兼容接口）"""
    return DEFAULT_CONFIG.copy()
