"""把源码拆成供语法分析器读取的 Token。"""


def tokenize(source: str) -> list[tuple[str, str]]:
    """从左到右读取源码，区分逐元素乘号 * 和矩阵乘号 @ 等符号。"""

    tokens = []
    symbols = {
        "=": "EQUALS", "+": "PLUS", "*": "STAR", "@": "MATMUL",
        "(": "LPAREN", ")": "RPAREN",
    }
    position = 0

    while position < len(source):
        char = source[position]
        start = position
        position += 1

        if char.isspace():
            continue

        if char.isalpha() or char == "_":
            # 连续读完名字里的字符，让 price2 成为一个 Token。
            while position < len(source) and (
                source[position].isalnum() or source[position] == "_"
            ):
                position += 1
            tokens.append(("IDENTIFIER", source[start:position]))
        elif char.isdecimal():
            while position < len(source) and source[position].isdecimal():
                position += 1
            tokens.append(("INTEGER", source[start:position]))
        elif char in symbols:
            tokens.append((symbols[char], char))
        else:
            raise ValueError(f"Unexpected character {char!r} at position {start + 1}")

    return tokens
