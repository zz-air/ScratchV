def compile_operation(operation: str) -> str:
    if operation != "add":
        raise ValueError(f"Unsupported operation: {operation}")

    return "add a0, a0, a1\nret"


if __name__ == "__main__":
    print(compile_operation("add"))
