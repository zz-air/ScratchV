# Day 01 · 让 Python 输出第一条 RISC-V 加法指令

今天从 `c = a + b` 开始。我们用 Python 写一条翻译规则，输入算子名 `add`，输出一小段 RISC-V 汇编。以后接入 AI 模型时，前端会从模型文件里读出类似的算子，再交给后续步骤处理。

今天的翻译规则位于 [`backend.py`](../src/scratchv/backend.py)。运行时从命令行入口 [`compiler.py`](../src/scratchv/compiler.py) 进入。

## 1. 在 PowerShell 里运行

在项目根目录 `AI编译器` 打开 PowerShell，输入下面两行，每行输完按一次 Enter。

```powershell
python --version
python .\src\scratchv\compiler.py
```

第一行显示 Python 版本。第二行运行项目的 Python 脚本，应该看到下面的输出。

```asm
add a0, a0, a1
ret
```

## 2. 读懂两行汇编

`a0` 和 `a1` 是寄存器。你可以先把寄存器理解成 CPU 里能放一个数的小格子。假设调用者已经把两个加数放进 `a0` 和 `a1`。

`add a0, a0, a1` 按 `add 结果位置, 第一个加数位置, 第二个加数位置` 的顺序读。它把两个数相加，把结果写回 `a0`。`ret` 让函数返回到调用它的地方，调用者可以从 `a0` 取出结果。

如果执行前 `a0` 是 `3`、`a1` 是 `4`，执行完 `add` 后，`a0` 就是 `7`。今天运行的 Python 程序只打印这两行文本。以后我们会用模拟器验证指令实际算出的值。

## 3. 看 Python 是怎么翻译的

打开 [`backend.py`](../src/scratchv/backend.py)，找到 `compile_operation`。Day 01 的入口曾直接调用这个函数。现在运行同一条命令时，会先经过后续课程加上的分析步骤。

1. `compile_operation("add")` 把文本 `"add"` 交给上面定义的函数。
2. `if operation != "add"` 检查传入的名字是否与 `add` 不同。如果不同，就报错并指出哪个操作不受支持。
3. `return` 把写好的汇编文本交回给 `print`。字符串里的 `\n` 是换行，所以终端会显示两行。

## 4. 动手试一次

1. 先猜猜传入 `"sub"` 会发生什么，再在项目根目录运行 `python -B -c "from src.scratchv.backend import compile_operation; compile_operation('sub')"`。
2. 看终端最后一行是否出现 `ValueError: Unsupported operation: sub`。
3. 试着回答这个问题。如果执行指令前 `a0 = 8`、`a1 = 5`，执行完 `add` 后，两个寄存器里分别是什么？

当你能运行脚本，并能指出 `add` 的结果写到了哪里，Day 01 就完成了。Day 02 会让程序从一行写出来的 `c = a + b` 里认出变量和加号。
