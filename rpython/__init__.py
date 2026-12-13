"""Русский диалект Python с настраиваемыми именами ключевых слов."""

from .config import ConfigError, load_config
from .runner import run_file
from .translator import translate

__all__ = ["ConfigError", "load_config", "run_file", "translate"]
