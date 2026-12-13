"""Имена после точки: слева псевдоним, справа исходное имя метода или свойства.

Общие группы собраны один раз. Чтобы добавить псевдоним только одному типу,
впишите его в раздел этого типа в METHODS после распаковки общей группы.
"""

_SEARCH = {
    "количество": "count",
    "индекс": "index",
}

_MUTABLE_SEQUENCE = {
    "добавить": "append",
    "очистить": "clear",
    "копия": "copy",
    "расширить": "extend",
    "вставить": "insert",
    "извлечь": "pop",
    "удалить": "remove",
    "развернуть": "reverse",
}

_SET = {
    "копия": "copy",
    "разность": "difference",
    "пересечение": "intersection",
    "не_пересекается": "isdisjoint",
    "подмножество": "issubset",
    "надмножество": "issuperset",
    "симметрическая_разность": "symmetric_difference",
    "объединение": "union",
}

_TEXT = {
    **_SEARCH,
    "с_заглавной": "capitalize",
    "по_центру": "center",
    "заканчивается_на": "endswith",
    "развернуть_табуляции": "expandtabs",
    "найти": "find",
    "только_буквы_и_цифры": "isalnum",
    "только_буквы": "isalpha",
    "только_ASCII": "isascii",
    "только_цифры": "isdigit",
    "в_нижнем_регистре": "islower",
    "только_пробельные": "isspace",
    "в_регистре_заголовка": "istitle",
    "в_верхнем_регистре": "isupper",
    "соединить": "join",
    "выровнять_влево": "ljust",
    "нижний_регистр": "lower",
    "обрезать_слева": "lstrip",
    "таблица_замен": "maketrans",
    "разбить_на_три": "partition",
    "удалить_префикс": "removeprefix",
    "удалить_суффикс": "removesuffix",
    "заменить": "replace",
    "найти_справа": "rfind",
    "индекс_справа": "rindex",
    "выровнять_вправо": "rjust",
    "разбить_на_три_справа": "rpartition",
    "разделить_справа": "rsplit",
    "обрезать_справа": "rstrip",
    "разделить": "split",
    "разделить_строки": "splitlines",
    "начинается_с": "startswith",
    "обрезать": "strip",
    "поменять_регистр": "swapcase",
    "регистр_заголовка": "title",
    "заменить_по_таблице": "translate",
    "верхний_регистр": "upper",
    "дополнить_нулями": "zfill",
}

_HEX = {
    "из_шестнадцатеричной": "fromhex",
    "в_шестнадцатеричную": "hex",
}

_BYTES = {
    **_TEXT,
    **_HEX,
    "декодировать": "decode",
}

_NUMBER = {
    "сопряжённое": "conjugate",
    "действительная_часть": "real",
    "мнимая_часть": "imag",
}

_REAL = {
    **_NUMBER,
    "как_дробь": "as_integer_ratio",
    "это_целое": "is_integer",
}

_INT = {
    **_REAL,
    "число_единиц": "bit_count",
    "длина_в_битах": "bit_length",
    "из_байтов": "from_bytes",
    "в_байты": "to_bytes",
    "знаменатель": "denominator",
    "числитель": "numerator",
}

METHODS: dict[type, dict[str, str]] = {
    list: {
        **_SEARCH,
        **_MUTABLE_SEQUENCE,
        "сортировать": "sort",
    },
    tuple: {**_SEARCH},
    dict: {
        "очистить": "clear",
        "копия": "copy",
        "из_ключей": "fromkeys",
        "получить": "get",
        "пары": "items",
        "ключи": "keys",
        "извлечь": "pop",
        "извлечь_пару": "popitem",
        "задать_по_умолчанию": "setdefault",
        "обновить": "update",
        "значения": "values",
    },
    set: {
        **_SET,
        "добавить": "add",
        "очистить": "clear",
        "вычесть": "difference_update",
        "удалить_если_есть": "discard",
        "оставить_пересечение": "intersection_update",
        "извлечь": "pop",
        "удалить": "remove",
        "оставить_симметрическую_разность": "symmetric_difference_update",
        "обновить": "update",
    },
    frozenset: {**_SET},
    str: {
        **_TEXT,
        "нормализовать_регистр": "casefold",
        "кодировать": "encode",
        "форматировать": "format",
        "форматировать_по_словарю": "format_map",
        "только_десятичные_цифры": "isdecimal",
        "это_идентификатор": "isidentifier",
        "только_числовые_символы": "isnumeric",
        "только_печатные": "isprintable",
    },
    bytes: {**_BYTES},
    bytearray: {**_BYTES, **_MUTABLE_SEQUENCE},
    int: {**_INT},
    bool: {**_INT},
    float: {**_REAL, **_HEX},
    complex: {**_NUMBER},
    range: {
        **_SEARCH,
        "начало": "start",
        "конец": "stop",
        "шаг": "step",
    },
    memoryview: {
        "привести": "cast",
        "в_шестнадцатеричную": "hex",
        "освободить": "release",
        "в_байты": "tobytes",
        "в_список": "tolist",
        "для_чтения": "toreadonly",
        "непрерывный_по_строкам": "c_contiguous",
        "непрерывный": "contiguous",
        "непрерывный_по_столбцам": "f_contiguous",
        "формат": "format",
        "размер_элемента": "itemsize",
        "число_байтов": "nbytes",
        "число_измерений": "ndim",
        "объект": "obj",
        "только_чтение": "readonly",
        "форма": "shape",
        "шаги": "strides",
        "подсмещения": "suboffsets",
    },
}

# Эти методы появились в CPython 3.14. Не подменяем их на старых версиях.
if hasattr(bytearray, "resize"):
    METHODS[bytearray].update({"изменить_размер": "resize"})
if hasattr(memoryview, "count"):
    METHODS[memoryview].update(_SEARCH)
for _type in (float, complex):
    if hasattr(_type, "from_number"):
        METHODS[_type].update({"из_числа": "from_number"})
