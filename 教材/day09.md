# Day 09 · 公共子表达式消除（CSE）

上一课里，`a + a` 只需要读取一个输入节点。今天再往前一步，看看 `(a + b) * (a + b)` 中的两次加法能不能共用一个结果。这个优化叫公共子表达式消除（Common Subexpression Elimination）。

## 1. 先看哪一行变了

在项目根目录打开 PowerShell，运行下面两条命令。

```powershell
python .\src\scratchv\compiler.py --ir "y = (a + b) * (a + b)"
python .\src\scratchv\compiler.py --cse-ir "y = (a + b) * (a + b)"
```

| 原始 IR | 只做 CSE |
|---|---|
| `%0 = input a` | `%0 = input a` |
| `%1 = input b` | `%1 = input b` |
| `%2 = add %0, %1` | `%2 = add %0, %1` |
| `%3 = add %0, %1` | 删除，复用 `%2` |
| `%4 = mul %2, %3` | `%4 = mul %2, %2` |
| `y = %4` | `y = %4` |

原来的两个加法结果都被乘法使用，所以 [Day 06 的死代码消除](day06.md) 会保留它们。CSE 发现两次加法得到同一个值，先记住替换关系，再把乘法的第二个输入改成 `%2`。乘法仍然有两个操作数。

## 2. 读懂两个字典

打开 [optimizer.py](../src/scratchv/optimizer.py)，找到 `eliminate_common_subexpressions()`。它顺着 Day 04 已经排好的指令扫描，每个输入都在使用前定义。

| 字典 | 要查的问题 | 扫描到第二次加法后的内容 |
|---|---|---|
| `expressions` | 这个计算之前存在哪个临时名下？ | `{("add", ("%0", "%1")): "%2"}` |
| `replacements` | 后面再读到这个名字，该换成谁？ | `{"%3": "%2"}` |

下面这一行会给每条指令更新操作数。

```python
operands = tuple(replacements.get(name, name) for name in instruction.operands)
```

对于乘法的两个操作数，字典里查不到 `%2`，就用默认值 `%2`。查到 `%3` 对应 `%2`，就把它换成 `%2`。最终得到元组 `("%2", "%2")`。

随后用 `(operation, operands)` 作为字典的键。键中保留操作数的先后顺序，所以 `x @ W` 和 `W @ x` 会分开处理。这里不能用 Day 08 的依赖集合来做键，因为集合会丢掉顺序和重复次数。

## 3. 为什么先替换输入，再查重？

回到课堂练习。假设三条输入先统一编号为 `%0 = input a`、`%1 = input b`、`%2 = input c`。

| 读到的指令 | 替换输入后 | 处理结果 |
|---|---|---|
| `%3 = add %0, %1` | 原样 | 首次遇到，保留 `%3` |
| `%4 = add %0, %1` | 原样 | 重复，记下 `%4 → %3` |
| `%5 = mul %3, %2` | 原样 | 首次遇到，保留 `%5` |
| `%6 = mul %4, %2` | `mul %3, %2` | 现在和上一步相同，记下 `%6 → %5` |
| `%7 = add %5, %6` | `add %5, %5` | 保留，作为最终结果 |

如果直接用原指令查重，两次乘法的输入名分别是 `%3` 和 `%4`，就会漏掉第二次合并。**先改写输入再查重，一趟扫描就能连续消掉两条指令。** 最后共保留 6 条 IR 指令，包含 3 条输入声明。

运行同一个算式时，前端在第一次遇到 `c` 时才给它编号，所以临时名略有不同。可以直接对照下面的输出。

```powershell
python .\src\scratchv\compiler.py --cse-ir "y = ((a + b) * c) + ((a + b) * c)"
```

```text
%0 = input a
%1 = input b
%2 = add %0, %1
%3 = input c
%4 = mul %2, %3
%7 = add %4, %4
y = %7
```

## 4. 用矩阵乘试一次

```powershell
python .\src\scratchv\compiler.py --cse-ir "y = (x @ W) + (x @ W)" --shapes "x=2x3 W=3x4"
```

预期只有一条 `matmul`，最后的加法读取两次 `%2`，输出形状仍是 `(2, 4)`。再把权重换成两个不同的输入 `W1` 和 `W2`。

```powershell
python .\src\scratchv\compiler.py --cse-ir "y = (x @ W1) + (x @ W2)" --shapes "x=2x3 W1=3x4 W2=3x4"
```

两个权重的形状相同，数值却可能不同，所以两次矩阵乘都得保留。当前规则只复用相同的常量声明和操作数完全一致的 `add`、`mul`、`matmul`。未知操作可能有副作用，比如打印两次会产生两行输出，因此两条打印指令都要保留。

## 5. 把三次优化串起来

试着把下面的 `--opt-ir` 依次换成 `--ir`、`--folded-ir` 和 `--cse-ir`，再对比完整优化的结果。

```powershell
python .\src\scratchv\compiler.py --opt-ir "y = (a + 2 * 3) * (a + 6)"
python -B -m unittest discover -s tests -v
```

常量折叠先把 `2 * 3` 算成 `6`。CSE 复用常量 `6` 和加法 `a + 6`。死代码消除再清理原来的常量 `2` 和 `3`。整个过程可在 [test_cse.py](../tests/test_cse.py) 中验证。

**面试自测**：为什么只检查结果名找不到重复计算？为什么不能把操作数放到集合里查重？如果恰好合并了最终输出，应该怎样更新 `program.result`？
