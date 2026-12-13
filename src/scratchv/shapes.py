"""根据输入形状和 IR 指令推断每个临时值的形状。"""

from .ir import IRProgram

Shape = tuple[int, ...]


def parse_shapes(text: str) -> dict[str, Shape]:
    """将命令行里的 x=2x3 W=3x4 bias=4 转为按输入名查询的形状表。"""

    shapes = {}
    for item in text.split():
        name, _, dimensions = item.partition("=")
        parts = dimensions.split("x")
        if not name.isidentifier() or not all(part.isdecimal() for part in parts):
            raise ValueError(f"Invalid shape {item!r}, expected a name and dimensions like x=2x3")
        shape = tuple(int(part) for part in parts)
        if any(size <= 0 for size in shape):
            raise ValueError(f"Dimensions must be positive: {item}")
        if name in shapes:
            raise ValueError(f"Duplicate shape for {name}")
        shapes[name] = shape
    if not shapes:
        raise ValueError("Expected at least one shape, e.g. x=2x3")
    return shapes


def matmul_shape(left: Shape, right: Shape) -> Shape:
    """检查二维矩阵的内维是否相等，返回左矩阵行数和右矩阵列数。"""

    if len(left) != 2 or len(right) != 2:
        raise ValueError(f"matmul needs two 2D matrices, got {left} and {right}")
    if left[1] != right[0]:
        raise ValueError(f"matmul inner dimensions differ: {left[1]} != {right[0]}")
    return (left[0], right[1])


def broadcast_shape(left: Shape, right: Shape) -> Shape:
    """逐元素加法和乘法共用广播规则。靠右对齐后，长度为 1 的维度可扩展。"""

    # 在较短形状的左边补 1，例如 (4,) 对齐 (2, 4) 后变成 (1, 4)。
    rank = max(len(left), len(right))
    padded_left = (1,) * (rank - len(left)) + left
    padded_right = (1,) * (rank - len(right)) + right
    result = []
    for a, b in zip(padded_left, padded_right):
        if a != b and a != 1 and b != 1:
            raise ValueError(f"Cannot broadcast shapes {left} and {right}")
        result.append(max(a, b))
    return tuple(result)


def infer_shapes(program: IRProgram, inputs: dict[str, Shape]) -> dict[str, Shape]:
    """顺着数据依赖扫描 IR，返回临时名到形状的映射，标量用空元组表示。"""

    shapes: dict[str, Shape] = {}
    used_inputs = set()
    for instruction in program.instructions:
        operation = instruction.operation
        if operation == "input":
            name, = instruction.operands
            if name not in inputs:
                raise ValueError(f"Missing shape for input {name}")
            used_inputs.add(name)
            shape = inputs[name]
        elif operation == "const":
            shape = ()
        elif operation in {"matmul", "add", "mul"}:
            # 操作数是 %0、%1 等临时名，先查出它们已推断好的形状。
            left, right = instruction.operands
            if operation == "matmul":
                shape = matmul_shape(shapes[left], shapes[right])
            else:
                shape = broadcast_shape(shapes[left], shapes[right])
        else:
            raise ValueError(f"No shape rule for {operation}")
        shapes[instruction.result] = shape

    unused = inputs.keys() - used_inputs
    if unused:
        raise ValueError(f"Unused input shapes: {', '.join(sorted(unused))}")
    return shapes
