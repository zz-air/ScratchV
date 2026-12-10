import argparse


def tokenize(source: str) -> list[tuple[str, str]]:
    tokens = []
    symbols = {"=": "EQUALS", "+": "PLUS"}
    position = 0

    while position < len(source):
        char = source[position]
        start = position
        position += 1

        if char.isspace():
            continue

        if char.isalpha() or char == "_":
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


def compile_operation(operation: str) -> str:
    if operation != "add":
        raise ValueError(f"Unsupported operation: {operation}")

    return "add a0, a0, a1\nret"


def compile_assignment(tokens: list[tuple[str, str]]) -> str:
    expected = ["IDENTIFIER", "EQUALS", "IDENTIFIER", "PLUS", "IDENTIFIER"]
    if [kind for kind, _ in tokens] != expected:
        raise ValueError("Expected an assignment like: result = left + right")

    if tokens[2][1] == tokens[4][1]:
        raise ValueError("Use two distinct input names for now")

    return compile_operation("add")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile a simple RISC-V addition.")
    parser.add_argument("source", nargs="?", default="c = a + b")
    parser.add_argument("--tokens", action="store_true", help="show the tokens")
    args = parser.parse_args()

    try:
        tokens = tokenize(args.source)
        if args.tokens:
            for kind, value in tokens:
                print(f"{kind:<10} {value}")
        else:
            print(compile_assignment(tokens))
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
