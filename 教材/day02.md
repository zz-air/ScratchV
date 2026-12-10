# Day 02 · 把一行源码拆成 Token

Day 01 的编译器直接收到算子名 `add`。今天给它一行源码，由程序读出名字和符号，再把一个简单的加法交给 Day 01 的代码生成函数。

## 1. 先看程序怎么拆

在 `AI编译器` 项目根目录打开 PowerShell，运行下面这条命令。双引号把整行源码作为一个命令行参数交给 Python 脚本。

```powershell
python .\src\scratchv\compiler.py --tokens "total = price + 12"
```

```text
IDENTIFIER total
EQUALS     =
IDENTIFIER price
PLUS       +
INTEGER    12
```

每一行是一个 Token（词法单元）。左边是类型，右边是源码里的原文。`IDENTIFIER` 表示标识符，也就是程序里用的名字。`12` 的类型是 `INTEGER`，这一阶段先保留它的原文。

## 2. 顺着源码读一遍

打开 [`lexer.py`](../src/scratchv/lexer.py)，找到 `tokenize`。`position` 表示读到哪个字符，`start` 记住当前 Token 的开头。

1. 读到空格就跳过。
2. 读到字母或下划线，就继续读后面的字母、数字或下划线。这样 `price2` 会被读成一个完整的名字。
3. 读到数字就继续读数字，让 `12` 成为一个 Token。读到 `=` 或 `+` 就各生成一个符号 Token。
4. 读到 `@` 之类的陌生字符，就抛出 `ValueError`，告诉你字符在源码里的位置。位置从 1 开始数。

## 3. 从源码走到汇编

```powershell
python .\src\scratchv\compiler.py "c = a + b"
```

```asm
add a0, a0, a1
ret
```

Day 02 当时用固定的 Token 顺序来检查 `结果名 = 输入名 + 输入名`。现在 [`backend.py`](../src/scratchv/backend.py) 的 `compile_assignment` 先调用 Day 03 的 `Parser` 完成语法分析，再检查能否用 Day 01 的 `compile_operation("add")` 生成汇编。当前汇编只支持两个不同输入名的一次加法。调用者按表达式顺序把输入放进 `a0`、`a1`，结果返回到 `a0`。

## 4. 动手验证

1. 分别用 `--tokens` 试 `c=a+b` 和 `c = a + b`，看看它们的输出是否一样。
2. 用 `--tokens` 试 `c = a @ b`，从左往右数一数报错的位置。
3. 去掉 `--tokens` 并运行 `total = price + 12`，对比词法分析能读出的内容和当前代码生成支持的范围。
