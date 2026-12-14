# ScratchV

ScratchV 是一个用 Python 从零实现的教学编译器，重点是前端和中间表示（IR）优化。学习目标是自己实现算子融合，读懂 TVM 中对应的优化代码，再用深度强化学习策略网络验证优化效果。

**当前进度**　已完成 [Day 09 公共子表达式消除](教材/day09.md)。下一课从 `x @ W + bias` 开始，学习如何判断两个算子能否融合。

[已完成的课程](#已完成的课程) · [后续学习计划](#后续学习计划) · [运行示例](#一行源码经过哪些阶段) · [Day 10 预习](#day-10-预习)

## 已完成的课程

所有示例共用命令行入口 [`compiler.py`](src/scratchv/compiler.py)。点击课程名看教材，点击文件名读对应的实现。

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

## 后续学习计划

每个 Day 是一课。先用例子手推结果，再读写代码、跑测试，最后把推导和实验结果整理到 `教材/`。下面是暂定安排，每完成一课，就在上表补上教材和源码链接。

### Day 10–14 · 在 ScratchV 中实现算子融合

| 课程 | 要解决的问题 | 完成标志 |
|---|---|---|
| Day 10 | 怎么找到可以融合的矩阵乘和偏置加法？ | 沿计算图匹配 `matmul → add`，检查偏置形状和矩阵乘结果的使用者，能解释为什么跳过共享分支。 |
| Day 11 | 找到候选后，怎么改写 IR？ | 把符合条件的 `x @ W + bias` 合成一条指令，更新下游引用，检查输出形状和依赖。 |
| Day 12 | 怎么把激活函数也纳入融合？ | 支持解析 `relu(x @ W + bias)`，对照融合前后的计算图，保留仍被其他分支使用的值。 |
| Day 13 | 怎么确认融合后算得对？ | 用小矩阵做数值对照测试，覆盖偏置广播、负数经过 ReLU 和多分支共享。 |
| Day 14 | 各项优化按什么顺序运行？ | 把每一步优化封装成可单独运行的 Pass，逐步打印 IR，观察公共子表达式消除如何影响融合。 |

这一阶段只做图改写和正确性验证，暂不扩展 RISC-V 后端。IR 指令变少能说明图结构变了，实际耗时要在可执行的模型上测量。

### Day 15–17 · 带着同一个例子读 TVM 源码

| 课程 | 要解决的问题 | 完成标志 |
|---|---|---|
| Day 15 | TVM Relax 怎样表示同一层网络？ | 固定 TVM 版本，把 `x @ W + bias` 在两套 IR 中的输入、形状和依赖逐项对应起来。 |
| Day 16 | 一次优化从哪里进入，又在哪里改写 IR？ | 从常量折叠的调用入口追到实现，记录源码位置，复现优化前后的 IR。 |
| Day 17 | TVM 怎样划分融合范围？ | 用单分支和共享分支做对照，跟踪融合判断，写出与 ScratchV 规则的异同。 |

### Day 18–20 · 在强化学习策略网络上验证

| 课程 | 要解决的问题 | 完成标志 |
|---|---|---|
| Day 18 | 策略网络推理时，时间花在哪里？ | 从实际模型提取一次前向计算，固定权重和观测输入，测量基线，选出值得优化的一段。 |
| Day 19 | 选中的算子在实际运行时融合了吗？ | 为选中的子图应用融合规则，用现有后端运行融合前后的模型，比较输出误差，并从生成代码或性能分析记录中确认融合情况。 |
| Day 20 | 优化对整个网络有多大帮助？ | 在相同设备和批量大小下预热、多次计时，分别报告局部和整网延迟，整理成可复现实验和面试讲解。 |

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

## Day 10 预习

用 Day 09 已有的 `--opt-ir` 运行下面两条命令。留意矩阵乘的结果 `%2` 分别被哪些加法读取。

```powershell
python .\src\scratchv\compiler.py --opt-ir "y = x @ W + bias" --shapes "x=2x3 W=3x4 bias=4"
python .\src\scratchv\compiler.py --opt-ir "y = (x @ W + b1) + (x @ W + b2)" --shapes "x=2x3 W=3x4 b1=4 b2=4"
```

第一条命令中，只有 `%4` 读取 `%2`。第二条命令中，公共子表达式消除让 `%4` 和 `%7` 共用 `%2`。如果把矩阵乘和第一个加法合成一条只输出 `x @ W + b1` 的指令，再删掉 `%2`，第二个加法还能拿到它需要的值吗？
