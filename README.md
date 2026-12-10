# ScratchV

一个用 Python 从零实现的教学编译器，侧重前端和 IR 优化。每一课都能用同一个命令行入口 [`compiler.py`](src/scratchv/compiler.py) 运行。看源码时，可以直接打开负责当天内容的模块。

| 课程 | 学到什么 | 从哪里读代码 |
|---|---|---|
| [Day 01](教材/day01.md) | 用两行汇编表示一次加法 | [`backend.py`](src/scratchv/backend.py) 的 `compile_operation` |
| [Day 02](教材/day02.md) | 把一行源码拆成 Token | [`lexer.py`](src/scratchv/lexer.py) 的 `tokenize` |
| [Day 03](教材/day03.md) | 按运算优先级把 Token 组装成 AST | [`parser.py`](src/scratchv/parser.py) 的 `Parser` |
| [Day 04](教材/day04.md) | 把 AST 拆成按顺序排列的 IR 指令 | [`ir.py`](src/scratchv/ir.py) 的 `lower_to_ir` |
| [Day 05](教材/day05.md) | 提前计算常量运算 | [`optimizer.py`](src/scratchv/optimizer.py) 的 `fold_constants` |

## 一行源码经过哪些阶段

```text
源码 → 词法分析 → Token → 语法分析 → AST
                                    ├─ IR 生成 → 原始 IR → 常量折叠 → 优化后的 IR
                                    └─ 后端 → 简单加法的 RISC-V 汇编
```

`--tokens` 和 `--ast` 分别查看前端的两种中间结果。`--ir` 查看原始 IR，`--opt-ir` 查看优化后的 IR。不带参数时，默认编译示例 `c = a + b`。当前汇编分支仍直接处理简单加法的 AST。

以后加优化规则时，可以在 `optimizer.py` 写一个接收和返回 `IRProgram` 的函数，再用测试检查改写结果。先试试现在的常量折叠和测试命令。

```powershell
python .\src\scratchv\compiler.py --opt-ir "c = a + 2 * 3"
python -B -m unittest discover -s tests -v
```
