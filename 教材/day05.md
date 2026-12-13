# Day 05 · 在自己的 IR 上实现常量折叠

Day 04 把表达式拆成了按顺序排列的 IR 指令。今天把其中能在编译时算完的整数运算提前算掉。`a + 2 * 3` 里的 `2` 和 `3` 已知，所以可以把乘法换成常量 `6`。`a` 是运行时输入，最后的加法仍然要保留。

## 1. 对比优化前后

在 `AI编译器` 根目录打开 PowerShell，分别用 `--ir` 看原始 IR，用 `--folded-ir` 看折叠后的 IR。加上 [Day 06](day06.md) 的优化后，`--opt-ir` 还会删除无用指令。

```powershell
python .\src\scratchv\compiler.py --ir "c = a + 2 * 3"
python .\src\scratchv\compiler.py --folded-ir "c = a + 2 * 3"
```

| 原始 IR | 优化后 IR |
|---|---|
| `%0 = input a` | `%0 = input a` |
| `%1 = const 2` | `%1 = const 2` |
| `%2 = const 3` | `%2 = const 3` |
| `%3 = mul %1, %2` | `%3 = const 6` |
| `%4 = add %0, %3` | `%4 = add %0, %3` |
| `c = %4` | `c = %4` |

乘法消失了，算术指令从两条减到一条。`%3` 的名字保留下来，后面的加法仍然使用 `%3`。今天只做折叠，所以已经没人使用的 `%1` 和 `%2` 还在，IR 总行数也一样。下一课可以练习删掉它们。

## 2. 顺着代码看规则怎么跑

打开 [`optimizer.py`](../src/scratchv/optimizer.py)，找到 `fold_constants()`。它从上到下扫描 IR，并用字典 `constants` 记录已经知道的值。输入和输出都是 [`ir.py`](../src/scratchv/ir.py) 定义的 `IRProgram`。

1. 遇到 `%1 = const 2`，就记下 `constants["%1"] = 2`。
2. 遇到 `%3 = mul %1, %2`，用 `left in constants and right in constants` 检查两个操作数是否都已知。满足条件就计算出 `6`，新建 `%3 = const 6`。
3. 同时把 `%3` 的值 `6` 记进字典。如果后面遇到另一个两边都已知的运算，就可以接着折叠。`%4 = add %0, %3` 的 `%0` 来自 `input a`，字典里没有它，所以这条加法原样保留。

这个函数输出一份新的 IR，便于用原件与优化结果对照。当前规则处理的是整数 `add` 和 `mul`，今天的测试检查改写结果，不需要运行整份 IR 或生成汇编。

## 3. 验证与面试复述

先猜每种输入哪些指令会被折叠，再用 `--folded-ir` 验证。

| 输入 | 应该看到什么 |
|---|---|
| `c = a + 2 * 3` | 乘法换成 `const 6`，运行时加法保留 |
| `c = (2 + 3) * 4` | 加法先折成 `const 5`，乘法接着折成 `const 20` |
| `c = a * 3` | 有一个操作数来自运行时，乘法保留 |

用下面的命令运行项目里的验证用例。

```powershell
python -B -m unittest discover -s tests -v
```

试着用自己的话回答三个问题：什么时候能提前算？替换后为什么保留原来的临时名？为什么运行时算术变少了，IR 行数暂时没变？
