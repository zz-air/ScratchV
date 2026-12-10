# Day 03 · 从 Token 读出计算顺序

今天把 Day 02 的固定格式检查升级成语法分析器（Parser）。它接收 Token 列表，返回抽象语法树（AST）。树上的每个运算符都有两个子表达式，表示它需要的两个值。

## 1. 看括号怎么改变语法树

在项目根目录用 PowerShell 运行这两条命令。

```powershell
python .\src\scratchv\compiler.py --ast "c = a + b * 2"
python .\src\scratchv\compiler.py --ast "c = (a + b) * 2"
```

```text
(= c (+ a (* b 2)))
(= c (* (+ a b) 2))
```

输出用 `(运算符 左边 右边)` 把树写成一行。最外层的 `(= c ...)` 表示赋值，往里看才是右侧表达式的根节点。

- 第一棵树的右侧以 `+` 为根。先算 `b * 2`，再加 `a`。如果 `a = 3`、`b = 4`，结果是 `11`。
- 第二棵树的右侧以 `*` 为根。先算 `a + b`，再乘 `2`。用同样的输入，结果是 `14`。

## 2. 看代码怎么决定先后顺序

打开 [`compiler.py`](../src/scratchv/compiler.py)，找到 `Parser`。它用 `position` 记录读到了第几个 Token。`peek` 看一眼当前 Token，`consume` 检查类型并往前移动一格。

1. `parse_assignment` 读出结果名和等号，然后交给 `parse_sum` 处理右边。
2. `parse_sum` 在找 `+` 之前，先用 `parse_product` 读完一项。遇到 `+` 后，也用同样的办法读右边一项。
3. `parse_product` 在遇到 `*` 时继续读下一个基本表达式，所以乘法先组成子树。
4. `parse_atom` 负责读取名字、整数或括号。遇到左括号时，它用 `parse_sum` 读出括号里的一整段表达式，再要求读到右括号。

以 `a + b * 2` 为例，`parse_sum` 先读到 `a`。它消费加号，再读右边的一项。这次 `parse_product` 会把 `b * 2` 整体读完，最后 `parse_sum` 才把这棵乘法子树挂到 `+` 的右边。

## 3. 验证今天的边界

1. 用 `--ast` 试 `c = a + b + d`。猜猜树是先把 `a` 和 `b` 放到一起，还是先把 `b` 和 `d` 放到一起。
2. 用 `--ast` 试 `c = (a + b`。看程序报告缺了哪个 Token。
3. 去掉 `--ast` 跑 `c = a + b`，看看 Day 02 的汇编还能不能生成。当前后端依然支持两个不同变量的单次加法。乘法、整数和多步计算已经能进入语法树，汇编生成会在后续继续实现。
