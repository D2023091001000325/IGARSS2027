"""校验 IGARSS 2027 摘要词数是否满足 400-600 词要求。

用法：
    E:/python312/python.exe check_abstract.py
"""

from __future__ import annotations

import re
from pathlib import Path

MIN_WORDS = 400
MAX_WORDS = 600


def extract_body(text: str) -> str:
    """从 Markdown 中抽取摘要正文（Abstract 段到 Index Terms 之前）。

    Args:
        text: abstract.md 的完整文本。

    Returns:
        摘要正文字符串。
    """
    match = re.search(r"## Abstract\s*\n\s*(.*?)\n\s*\*\*Index Terms", text, re.S)
    if match is None:
        raise ValueError("未找到摘要正文，请检查 abstract.md 的章节标题格式。")
    return match.group(1)


def count_words(body: str) -> int:
    """统计英文词数，连字符连接的复合词按一词计。

    Args:
        body: 摘要正文。

    Returns:
        词数。
    """
    # 把换行与多个空格归一，再按空白切分
    return len(re.findall(r"\b[\w\u2013\-⁻¹]+\b", body))


def main() -> None:
    """执行校验并打印结论。"""
    path = Path(__file__).with_name("abstract.md")
    body = extract_body(path.read_text(encoding="utf-8"))
    words = count_words(body)
    status = "PASS" if MIN_WORDS <= words <= MAX_WORDS else "FAIL"
    print(f"Abstract word count: {words} (limit {MIN_WORDS}-{MAX_WORDS}) -> {status}")


if __name__ == "__main__":
    main()
