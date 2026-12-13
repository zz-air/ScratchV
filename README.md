# ScratchV

一个用 Python 从零实现的教学编译器，侧重前端和 IR 优化。每一课都能用同一个命令行入口 [`compiler.py`](src/scratchv/compiler.py) 运行。看源码时，可以直接打开负责当天内容的模块。

| 课程 | 学到什么 | 从哪里读代码 |
|---|---|---|
| [Day 01](教材/day01.md) | 用两行汇编表示一次加法 | [`backend.py`](src/scratchv/backend.py) 的 `compile_operation` |
| [Day 02](教材/day02.md) | 把一行源码拆成 Token | [`lexer.py`](src/scratchv/lexer.py) 的 `tokenize` |
| [Day 03](教材/day03.md) | 按运算优先级把 Token 组装成 AST | [`parser.py`](src/scratchv/parser.py) 的 `Parser` |
| [Day 04](教材/day04.md) | 把 AST 拆成按顺序排列的 IR 指令 | [`ir.py`](src/scratchv/ir.py) 的 `lower_to_ir` |
| [Day 05](教材/day05.md) | 提前计算常量运算 | [`optimizer.py`](src/scratchv/optimizer.py) 的 `fold_constants` |
| [Day 06](教材/day06.md) | 从最终输出反向追踪依赖，消除死代码 | [`optimizer.py`](src/scratchv/optimizer.py) 的 `eliminate_dead_code` |
| [Day 07](教材/day07.md) | 推断矩阵乘法和偏置加法的张量形状 | [`shapes.py`](src/scratchv/shapes.py) 的 `infer_shapes` |
| [Day 08](教材/day08.md) | 建立计算图，按数据依赖做拓扑排序 | [`graph.py`](src/scratchv/graph.py) 的 `build_graph` 和 `topological_layers` |
| [Day 09](教材/day09.md) | 识别重复计算，复用已有结果 | [`optimizer.py`](src/scratchv/optimizer.py) 的 `eliminate_common_subexpressions` |

## 一行源码经过哪些阶段

```text
源码 → 词法分析 → Token → 语法分析 → AST
                                    ├─ IR 生成 → 原始 IR → 常量折叠 → 公共子表达式消除 → 死代码消除
                                    └─ 后端 → 简单加法的 RISC-V 汇编
```

`--tokens` 和 `--ast` 分别查看前端的两种中间结果。不带参数时，默认编译示例 `c = a + b`。当前汇编分支仍直接处理简单加法的 AST。

在项目根目录运行下面的命令。`--ir` 显示原始 IR，`--folded-ir` 只做常量折叠，`--cse-ir` 只做公共子表达式消除。`--opt-ir` 依次做常量折叠、公共子表达式消除和死代码消除。

```powershell
python .\src\scratchv\compiler.py --ir "c = a + 2 * 3"
python .\src\scratchv\compiler.py --folded-ir "c = a + 2 * 3"
python .\src\scratchv\compiler.py --cse-ir "y = (a + b) * (a + b)"
python .\src\scratchv\compiler.py --opt-ir "c = a + 2 * 3"
python -B -m unittest discover -s tests -v
```

## 查看张量形状

给任意一种 IR 输出加上 `--shapes`，可以在编译时检查二维矩阵乘法和逐元素运算的形状。下面的例子把两条各含 3 个特征的输入变成两条各含 4 个值的输出。

```powershell
python .\src\scratchv\compiler.py --ir "y = x @ W + bias" --shapes "x=2x3 W=3x4 bias=4"
```

## 查看计算图

`--dag` 把原始 IR 按依赖分层，并输出一种合法的拓扑顺序。下面的两个矩阵乘可以互换顺序，最后的加法需要两边的结果。

```powershell
python .\src\scratchv\compiler.py --dag "y = (x @ W1) + (x @ W2)" --shapes "x=2x3 W1=3x4 W2=3x4"
```
