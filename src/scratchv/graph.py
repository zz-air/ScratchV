"""用 IR 指令间的数据依赖建图，再按拓扑顺序分层。"""

from .ir import IRProgram, format_instruction


def build_graph(program: IRProgram) -> tuple[dict[str, list[str]], dict[str, int]]:
    """返回两张表。users 记录谁用我的结果，indegree 记录我还要等几个结果。"""

    users: dict[str, list[str]] = {}
    indegree: dict[str, int] = {}

    # 先登记所有节点，即使传入的指令顺序被打乱，也能找到每个结果的定义。
    for instruction in program.instructions:
        name = instruction.result
        if name in users:
            raise ValueError(f"Duplicate definition of {name}")
        users[name] = []

    if program.result not in users:
        raise ValueError(f"Undefined output {program.result}")

    # 对 %2 = matmul %0, %1，分别登记 %0 -> %2 和 %1 -> %2。
    for instruction in program.instructions:
        dependencies = instruction.dependencies()
        indegree[instruction.result] = len(dependencies)
        for source in dependencies:
            if source not in users:
                raise ValueError(f"{instruction.result} uses undefined value {source}")
            users[source].append(instruction.result)

    return users, indegree


def topological_layers(program: IRProgram) -> list[list[str]]:
    """用 Kahn 算法逐层取出就绪节点。按层展开就是一种合法的拓扑顺序。"""

    users, indegree = build_graph(program)
    ready = [name for name in indegree if indegree[name] == 0]
    layers = []

    while ready:
        layers.append(ready)
        next_ready = []
        for source in ready:
            for user in users[source]:
                # 每满足一个依赖，等待数减一。最后一个依赖满足后才进入下一层。
                indegree[user] -= 1
                if indegree[user] == 0:
                    next_ready.append(user)
        ready = next_ready

    # 没有就绪节点却还有节点在等待，说明图中存在循环依赖。
    blocked = [name for name in indegree if indegree[name] > 0]
    if blocked:
        raise ValueError(f"Dependency cycle detected, blocked values: {', '.join(blocked)}")
    return layers


def format_dag(program: IRProgram, shapes: dict[str, tuple[int, ...]] | None = None) -> str:
    """按层显示各节点的运算和输入，再列出一种串行执行顺序。"""

    definitions = {instruction.result: instruction for instruction in program.instructions}
    lines = []
    order = []
    for level, names in enumerate(topological_layers(program)):
        lines.append(f"Level {level}")
        for name in names:
            lines.append("  " + format_instruction(definitions[name], shapes))
            order.append(name)
    lines.append("Order: " + " -> ".join(order))
    lines.append(f"{program.target} = {program.result}")
    return "\n".join(lines)
