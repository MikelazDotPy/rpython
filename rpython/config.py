"""Поиск и проверка словаря. Конфигурация читается заново при каждом запуске."""

import json
import keyword
from dataclasses import dataclass
from pathlib import Path
from unicodedata import normalize

from .builtins_ru import BUILTINS


_DEFAULT = Path(__file__).resolve().parent.parent / "rpython.json"
_GROUPS = {"keywords": keyword.kwlist, "soft_keywords": keyword.softkwlist}


class ConfigError(ValueError):
    """Некорректная конфигурация диалекта."""


@dataclass(frozen=True)
class Config:
    # Обратные словари для поиска по словам из .rpy.
    keywords: dict[str, str]
    soft_keywords: dict[str, str]


def _unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ConfigError(f"ключ {key!r} указан дважды")
        result[key] = value
    return result


def _read(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=_unique)
        if not isinstance(data, dict):
            raise ConfigError("ожидается JSON-объект")
        for group, words in data.items():
            if group not in _GROUPS:
                raise ConfigError(f"неизвестный раздел {group!r}")
            if not isinstance(words, dict):
                raise ConfigError(f"раздел {group!r} должен быть объектом")
            for name in words:
                if name not in _GROUPS[group]:
                    raise ConfigError(f"неизвестное слово {group}.{name}")
        return data
    except (OSError, ValueError) as error:
        raise ConfigError(f"{path}: {error}") from error


def _nearest(filename):
    if filename is not None:
        for folder in Path(filename).resolve().parents:
            candidate = folder / "rpython.json"
            if candidate.is_file():
                return candidate
    return _DEFAULT


def load_config(path=None, *, filename=None) -> Config:
    """Явный файл или ближайший к программе rpython.json уточняет базовые имена."""
    location = Path(path).resolve() if path is not None else _nearest(filename)
    defaults = _read(_DEFAULT)
    overrides = {} if location == _DEFAULT else _read(location)
    seen = {}
    reverse = {}
    for group, names in _GROUPS.items():
        aliases = defaults.get(group, {}) | overrides.get(group, {})
        target = reverse[group] = {}
        for name in names:
            if name not in aliases:
                raise ConfigError(f"{_DEFAULT}: не задано слово {group}.{name}")
            alias = aliases[name]
            where = location if name in overrides.get(group, {}) else _DEFAULT
            if not isinstance(alias, str) or not alias.isidentifier() or normalize("NFKC", alias) != alias:
                raise ConfigError(f"{where}: {group}.{name} = {alias!r} не является корректным именем")
            if name != alias and (keyword.iskeyword(alias) or keyword.issoftkeyword(alias)):
                raise ConfigError(f"{where}: {alias!r} уже имеет другое значение в Python")
            if group == "keywords" and alias in BUILTINS:
                raise ConfigError(f"{where}: {alias!r} уже используется в builtins_ru.py")
            if alias in seen:
                raise ConfigError(f"{location}: одно имя {alias!r} задано для {seen[alias]} и {name}")
            target[alias] = seen[alias] = name
    return Config(**reverse)
