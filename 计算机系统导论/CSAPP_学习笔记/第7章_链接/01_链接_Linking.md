# 第七章 链接（Linking）

![[计算机系统导论/CSAPP_学习笔记/第7章_链接/figure/01_链接_Linking-导图.canvas|720]]

> 依据：Bryant & O'Hallaron《深入理解计算机系统》第 3 版第 7 章；CMU 15-213 第 13 讲课件。课堂讲解与课件内容已融入正文。
> 环境假设：Linux x86-64 系统，ELF-64 格式。
> 📌 配套实验：[[实验7_静态库打包工具mylib|实验课：手写静态库打包工具 mylib]]

***

## 0. 链接是什么？为什么学它？

**链接（linking）**：把各种代码和数据片段收集并组合成**一个单一文件**的过程，该文件可被加载（复制）进内存并执行。

链接发生的**三个时机**：

| 时机                | 说明                      |
| ----------------- | ----------------------- |
| 编译时（compile time） | 源代码被翻译成机器码时（静态链接）       |
| 加载时（load time）    | 程序被加载器（loader）加载进内存并执行时 |
| 运行时（run time）     | 由应用程序自己执行（dlopen 等）     |

**为什么要学链接**（课件 + 书中 5 点）：

1. **构造大型程序**：避免 "缺少模块 / 缺少库 / 库版本不兼容" 类链接错误。

2. **避免危险的编程错误**：链接器解析符号引用时的默认决定会悄悄影响程序正确性（多重定义全局变量不报错！）。

3. **理解作用域规则**：全局 / 局部变量区别、`static` 到底意味着什么。

4. **理解其他系统概念**：加载、虚拟内存、分段、内存映射都依赖可执行目标文件。

5. **利用共享库**：软件升级包、Web 服务器动态内容等都靠动态链接。

***

## 1. 编译器驱动程序与编译流程（7.1）

```
linux> gcc -Og -o prog main.c sum.c

linux> ./prog
```

`gcc` 是**编译器驱动程序**，它依次调用：

* `cpp`：C 预处理器，main.c → main.i（ASCII 中间文件）。

* `cc1`：C 编译器，main.i → main.s（汇编语言）。

* `as`：汇编器，main.s → main.o（可重定位目标文件，机器码）。

* `ld`：链接器，把 main.o、sum.o 及必要的系统目标文件组合成可执行文件 prog。

* 用 `gcc -v` 可查看每一步的实际命令。

![课件 p4：静态链接流程](../图片/LINK_01_静态链接流程.jpg)

> **课堂补充**：平时口头说 "编译" 常把四步全包含；严格说 "编译" 只是 cc1 那一步。
>
> **链接无法跳过**（每次构建都必须重新链接），但**编译可以跳过**：只改一个文件时，只需重编该文件 + 重新链接，其他文件不必重编 ——"是否要重编" 由文件时间戳判断（修改时间变了的文件才重编）。

**为什么需要链接（两大理由）**：

* **模块化（Modularity）**：程序拆成多个小源文件；常用函数可打包成库（数学库、标准 C 库）。一个文件一个类 / 一个模块，高内聚低耦合。

* **效率（Efficiency）**：

  * 时间：分离编译，改一个文件只重编该文件再重新链接；

  * 空间：公共函数聚合到单个文件（库），而可执行文件和运行内存映像**只包含实际用到的函数的代码**。

***

## 2. 链接器做什么？（7.2）

两个主要任务：

**任务一：符号解析（symbol resolution）**

* 程序定义和引用符号（全局变量和函数），符号定义存放在目标文件的**符号表（symbol table）** 中。

* 符号表是一个结构体数组，每个条目含名字、大小、位置。

* 链接器把**每个符号引用**与**恰好一个符号定义**关联起来。

* 例：`swap();` 引用符号 swap；`int *xp = &x;` 定义符号 xp、引用符号 x。

**任务二：重定位（relocation）**

* 把分离的代码节、数据节合并成单一节；

* 把符号从 .o 文件中的相对位置重定位到可执行文件中的**最终绝对内存地址**；

* 更新所有对符号的引用，使其指向新位置。

* 链接器依赖汇编器生成的**重定位记录（relocation entry）** 来执行修改。

> 核心思想（课堂）：链接的本质就是把模块间互相调用的 "地址" 补上 —— 编译时不知道最终地址（占位 0），链接时确定地址后填进去。

***

## 3. 目标文件的三种形式（7.3）

| 类型           | 后缀 / 名称      | 说明                                             |
| ------------ | ------------ | ---------------------------------------------- |
| **可重定位目标文件** | `.o`         | 编译器和汇编器生成，可与其它可重定位文件合并成可执行文件。每个 .o 恰好由一个 .c 生成 |
| **可执行目标文件**  | `a.out`（默认名） | 链接器生成，可被直接复制进内存并执行                             |
| **共享目标文件**   | `.so`        | 特殊的可重定位文件，可在加载时或运行时被动态加载进内存并链接；Windows 叫 DLL   |

> 课堂提醒：可执行文件**不是**只有 `.exe` 结尾的（Windows 靠后缀关联程序，Linux 靠文件内容 / 权限判断）。`a.out` 名字来源于早期 Unix 的 "assembler output"。

**ELF（Executable and Linkable Format）**：目标文件的标准二进制格式，统一用于 .o、可执行、.so 三类文件，统称 ELF 二进制文件。Windows 用 PE，Mac 用 Mach-O，但概念相同。

***

## 4. ELF 可重定位目标文件格式（7.4）

```
ELF 头（ELF header）

段头部表（segment header table，可执行文件必需）

.text   已编译程序的机器代码

.rodata 只读数据（printf 字符串、开关语句跳转表）

.data   已初始化的全局和静态 C 变量

.bss    未初始化的全局/静态变量，以及初始化为 0 的（不占磁盘空间！）

.symtab 符号表（函数和全局变量信息）

.rel.text .text 节中需要修改的位置列表（重定位信息）

.rel.data 被引用/定义的全局变量的重定位信息

.debug  调试符号表（仅 -g 时生成）

.line   源程序行号与机器指令的映射（仅 -g 时生成）

.strtab 字符串表（符号名、节名，以 null 结尾的字符串序列）

节头部表（section header table）
```

要点：

* **ELF 头**：以一个 16 字节的序列开头（描述生成该文件的系统的字大小、字节顺序即小端 / 大端），但 ELF 头整体不止 16 字节 —— 还包含文件类型（.o/exec/.so）、机器类型、节头部表的偏移与条目大小数量。

* **.data vs .bss**：

  * `.bss` 是 "Block Started by Symbol"（块存储开始）的缩写，也记作 **"Better Save Space"（更好地节省空间）**。

  * `.bss` 在目标文件中**不占据实际空间**，只是占位符；运行时在内存中分配并初始化为 0。

  * **局部 C 变量（非静态）在运行时存于栈中，不出现在 .data 也不出现在 .bss**。

* **.symtab**：每个可重定位文件都有符号表（不需要 -g；-g 只是额外生成 .debug/.line）。但 .symtab **不包含局部变量条目**。

* **.rel.text / .rel.data**：任何调用外部函数或引用全局变量的指令都需要重定位；可执行文件中重定位信息通常被省略。

* 多个 .o 链接成可执行文件时：相同类型的节合并（所有 .text 合成一个 .text，所有 .data 合成一个 .data）。

![课件 p11：ELF 目标文件格式](../图片/LINK_02_ELF目标文件格式.jpg)

***

## 5. 符号与符号表（7.5）

### 5.1 三种链接器符号

| 符号类型               | 定义                   | 对应 C 代码                               |
| ------------------ | -------------------- | ------------------------------------- |
| **全局符号（Global）**   | 由模块 m 定义、可被其他模块引用    | 非 static 的 C 函数和全局变量                  |
| **外部符号（External）** | 被模块 m 引用、但在其他模块定义    | 在其他模块定义的非 static 函数 / 全局变量（extern 引用） |
| **本地符号（Local）**    | 在模块 m 内定义，且只被模块 m 引用 | 带 static 属性的 C 函数和全局变量                |

> ⚠️ **本地链接器符号 ≠ 本地程序变量**：本地**非静态**变量（函数内普通局部变量）在运行时管理在**栈**中，`.symtab` 里**没有**条目，链接器不关心。本地**静态**变量（`static int x = 0;`）不在栈中，编译器在 `.data` 或 `.bss` 中分配空间，并在符号表中创建**唯一名字**的本地链接器符号：例如函数 f 和 g 中各有 `static int x`，编译器生成 `x.1`、`x.2`。

```
int f() { static int x = 0; return x; }

int g() { static int x = 1; return x; }

// 编译器在 .data 为每个 x 分配空间，符号名唯一化为 x.1、x.2
```

> **课堂补充**：`static` 修饰的全局变量 / 函数只在**本文件**内可见，链接器不需要处理它们（它们不会与外部冲突）；用 static 保护模块私有名字是好习惯（类似 Java/C++ 的 private）。
>
> **网课补充（CMU 15-213 L13）**：函数内 `static` 局部变量还有个语义要点 —— 它的值在**函数调用之间保留**（普通局部变量每次调用在栈上重新分配，static 的初值只在首次进入时初始化一次）。典型应用：伪随机数生成器把上一个随机数 / 种子存在 static 变量里，下次调用接着用。代价是这种函数**非线程安全**（多个线程共享同一份存储，讲线程时会再讨论）。

### 5.2 ELF 符号表条目结构（Elf64\_Symbol）

```
typedef struct {

    int  name;     /* 字符串表偏移（指向以 null 结尾的符号名）*/

    char type:4,   /* 函数还是数据（4 位）*/

	binding:4;/* 本地还是全局（4 位）*/

    char reserved; /* 未使用 */

    short section; /* 节头部索引 */

    long value;    /* 节偏移（可重定位文件）或绝对地址（可执行文件）*/

    long size;     /* 目标大小（字节）*/

} Elf64_Symbol;
```

* `value`：可重定位文件中是该符号相对**所在节**的偏移量；可执行文件中是该符号的绝对运行时地址。

* `section` 字段通常是一个数字，即节头部表中的节索引（如 1=.text、3=.data）；但下面三个取值不对应任何真实节，节头部表里也没有条目，称为**伪节（pseudosection）**：

  * `ABS`：不该被重定位的符号；

  * `UNDEF`：本模块引用但在别处定义的符号（未定义）；

  * `COMMON`：还未分配位置的未初始化数据目标（value 给对齐要求，size 给最小大小）。

* 伪节**只在可重定位目标文件中出现**，可执行文件中没有。

### 5.3 COMMON 与 .bss 的区别（重要！）

现代 GCC 的分配规则：

| 情况                              | 分配         |
| ------------------------------- | ---------- |
| **未初始化的全局变量**（弱符号）              | **COMMON** |
| 未初始化的**静态**变量、初始化为 0 的全局 / 静态变量 | **.bss**   |

原因：编译器翻译某个模块时，不知道其他模块是否也定义了同名全局变量（弱符号可能被多个模块定义、由链接器选一个），所以把未初始化全局变量放进 COMMON，把决定权留给链接器；而初始化为 0 或 static 的是强 / 唯一符号，可放心放 .bss（详见 6.1）。

需要注意的是，COMMON 只是链接前的临时状态，只出现在 `.o` 中。链接器把同名弱符号合并、选定之后，COMMON 就消失了，这些变量在最终可执行文件里统一落在 `.bss`，运行时整段清零。因此进 COMMON 还是 `.bss`，看的是符号的强弱和可见性，而不是初值是否为 0：未初始化全局是弱符号才进 COMMON，`static` 私有变量和显式 `=0` 的强符号则直接进 `.bss`。用 `readelf` 对比也能看到，`.o` 里显示为 COMMON，而到了可执行文件，该符号的节已经指向 `.bss`。

### 5.4 readelf 查看符号表（main.o 示例）

```
linux> readelf -s main.o

Symbol table '.symtab' contains 11 entries:

  Num:  Value              Size Type    Bind   Vis    Ndx Name

    8:  0000000000000000    24 FUNC   GLOBAL DEFAULT   1 main

    9:  0000000000000000     8 OBJECT GLOBAL DEFAULT   3 array

   10:  0000000000000000     0 NOTYPE GLOBAL DEFAULT   UND sum
```

* `main`：24 字节函数，位于 .text 节（Ndx=1），偏移 0。

* `array`：8 字节对象，位于 .data 节（Ndx=3），偏移 0。

* `sum`：**UND**（未定义），本模块引用、定义在 sum.o。

* 前 8 个条目是链接器内部使用的局部符号（含 FILE 节、SECTION 节等），一般无需关注。

* **Bind（绑定）列**分两类：

  * `LOCAL`：本地符号 ——FILE、SECTION 及 static 变量，仅本文件可见，链接器内部使用，不会与其他模块冲突；

  * `GLOBAL`：全局符号 —— 非 static 的函数和全局变量，跨模块可见（与 5.1 的三种链接器符号对应）。

* **Ndx（节编号）列**含义：

  * 数字 = 节索引（1 → .text，3 → .data，…）；

  * `UND` = 未定义（undefined），即 extern 外部符号，定义在别的目标文件（`sum` 即如此）；

  * `ABS` = 绝对符号（absolute），不该被重定位的符号。

* readelf 用整数索引标识节：Ndx=1 → .text，Ndx=3 → .data。

### 5.5 练习题 7.1（swap.o 符号表分析，重要例题）

```
/* m.c */                    /* swap.c */

void swap();                 extern int buf[];

int buf[2] = {1, 2};         int *bufp0 = &buf[0];

int main() { swap();         int *bufp1;

             return 0; }     void swap() {

                                 int temp;

                                 bufp1 = &buf[1];

                                 temp = *bufp0;

                                 *bufp0 = *bufp1;

                                 *bufp1 = temp;

                             }
```

| 符号      | .symtab 条目？ | 符号类型           | 定义模块   | 节                           |
| ------- | ----------- | -------------- | ------ | --------------------------- |
| `buf`   | 是           | **extern**（外部） | m.o    | .data                       |
| `bufp0` | 是           | 全局             | swap.o | .data（已初始化）                 |
| `bufp1` | 是           | 全局             | swap.o | **COMMON**（未初始化全局 → COMMON） |
| `swap`  | 是           | 全局             | swap.o | .text                       |
| `temp`  | **否**       | —              | —      | —（局部变量在栈中，无符号表条目）           |

**逐条解释**：

* **buf**：swap.c 中只是 `extern int buf[]`（声明 / 引用）；真正定义在 m.o（已初始化 `{1,2}`，位于 .data）。所以 swap.o 符号表里类型是 **extern（外部）**，链接后引用解析到 m.o 的 .data。

* **bufp0**：`int *bufp0 = &buf[0];` **已初始化**的全局指针 → 强符号，定义在 swap.o 的 **.data**。

* **bufp1**：`int *bufp1;` **未初始化**的全局变量 → 弱符号，放 **COMMON**（等链接器合并 / 分配，规则见 5.3）。

* **swap**：函数 → 代码进 **.text**，定义在 swap.o。

* **temp**：函数内**局部变量**，运行时在栈中，**不进 .symtab**，链接器不关心。

***

## 6. 符号解析（7.6）

**基本方法**：把每个引用与输入可重定位目标文件符号表中的一个确定定义关联起来。

* 局部符号解析很简单：每个模块每个局部符号只有一个定义。

* 全局符号解析棘手：多个目标文件可能定义同名全局符号。

* 找不到定义的引用 → **链接错误**：

```
linux> gcc -Wall -Og -o linkerror linkerror.c

/tmp/cc5z5uti.o: In function \`main':

/tmp/cc5z5uti.c:(.text+0x7): undefined reference to \`foo'
```

### 6.1 链接器如何解析多重定义的全局符号：强 / 弱规则

编译器把每个全局符号标记为**强（strong）** 或**弱（weak）**（编码在符号表 binding 中）：

* **强符号**：函数、已初始化的全局变量。

* **弱符号**：未初始化的全局变量。

![课件 p16：强符号与弱符号（p1.c 与 p2.c 对比）](../图片/LINK_03_强符号与弱符号.jpg)

**为什么这样划分**：

* **函数**必须强：代码只能有一份，链接器无法合并两个同名函数 —— 真要执行时该用哪一份？

* **已初始化的全局变量**必须强：初值只有一个，两个不同初值无法决定取哪个。

* **未初始化全局变量**是弱：C 语言的**暂定定义（tentative definition）机制 —— 文件中的** `int x;` **被视为 "暂定"，C 标准允许不同模块都写**`int x;`（都只算声明，不算重复定义错误），链接器把它们的名字合并成**同一份存储**。因为没有初值冲突，所以可以合并、可以是 "弱"。这正是 COMMON 伪节的来历：它继承了 Fortran 的 COMMON 块机制（Fortran 允许不同文件声明同名公共块，由链接器合并，ELF 伪节名 COMMON 即由此得名）。

**三条规则**：

| 规则   | 内容              | 结果                                   |
| ---- | --------------- | ------------------------------------ |
| 规则 1 | 多个同名的**强符号**不允许 | 链接错误（multiple definition）            |
| 规则 2 | 一个强符号 + 多个弱符号同名 | 选**强符号**，弱引用解析到强符号                   |
| 规则 3 | 多个弱符号同名         | **任意选一个**（可用 `gcc -fno-common` 改为报错） |

**危险案例**：

```
/* foo3.c */                 /* bar3.c */

int x = 15213;               int x;          /* 弱 */

int main() {                 void f() {

    f();                         x = 15212;

    printf("x = %d\n", x);   }

    return 0;

}

// 运行时 x = 15212 —— main 的作者完全不知道 bar3.c 改了 x！
```

```
/* foo5.c */                 /* bar5.c */

int y = 15212;               double x;       /* 弱，8 字节 */

int x = 15213;               void f() { x = -0.0; }

int main() { f(); printf("x = 0x%x y = 0x%x\n", x, y); }

// 在一台 x86-64 机器上：x 地址 0x601020，y 地址 0x601024

// 为什么输出 x = 0x0 y = 80000000？

// ① 链接器按规则 2 选强符号 int x，bar5 中按 double 进行的 8 字节访问都重定位到同一地址 0x601020；x、y 仍各占 4 字节且相邻，并非把 x 扩成 8 字节

// ② 强 int x 只占用前 4 字节；紧邻的 y（0x601024）恰好落在后 4 字节里 → 弱符号"吞掉"了 y 的存储

// ③ f() 执行 x = -0.0，把 8 字节整体写成 -0.0 的位模式 0x8000000000000000

//    小端存储：低 4 字节 = 0x00000000（→ x = 0x0），高 4 字节 = 0x80000000（→ y = 0x80000000）
```

* 链接器照常链接成功，只给一条**警告**（alignment 4 of symbol 'x' is smaller than 8），程序运行很久后才表现出来，非常难查。

* 对策：`-fno-common`（多重定义全局符号时报错）、`-Werror`（所有警告变错误）。

![课件 p18：链接器谜题（五种重复定义场景与后果）](../图片/LINK_04_链接器谜题.jpg)

> **课堂补充**：规则 3 的问题在于随机选择一个弱符号，类型还可能不同（int 4 字节 vs double 8 字节），往里面写数据会越界覆盖相邻变量。多人协作时给全局变量 / 函数加**自己的名字前缀**（如 `sum_`）是业界惯例。

**练习题 7.2**（书页 474）：在此题中，`REF(x.i)→DEF(x.k)` 表示链接器将把模块 i 中对符号 x 的任意引用与模块 k 中 x 的定义关联起来。对下面每个示例，用该表示法说明链接器将如何解析每个模块中对多重定义符号的引用。若有链接时错误（规则 1）写 "错误"；若链接器从定义中任意选择一个（规则 3）写 "未知"。

```
/* A. Module 1 */         /* A. Module 2 */

int main()                int main;

{                         int p2()

}                         {

                          }

(a) REF(main.1) → DEF(______)

(b) REF(main.2) → DEF(______)

/* B. Module 1 */         /* B. Module 2 */

void main()               int main = 1;

{                         int p2()

}                         {

                          }

(a) REF(main.1) → DEF(______)

(b) REF(main.2) → DEF(______)

/* C. Module 1 */         /* C. Module 2 */

int x;                    double x = 1.0;

void main()               int p2()

{                         {

}                         }

(a) REF(x.1) → DEF(______)

(b) REF(x.2) → DEF(______)
```

**答案**：

* A. 模块 1 `int main()`（强），模块 2 `int main;`（弱，未初始化全局变量）→ 规则 2 选强：

  * (a) REF(main.1) → DEF(main.1)；(b) REF(main.2) → DEF(main.1)

* B. 模块 1 `void main()`（强函数），模块 2 `int main = 1;`（强，已初始化）→ 规则 1：**错误**

* C. 模块 1 `int x;`（弱），模块 2 `double x = 1.0;`（强）→ 规则 2 选强：

  * (a) REF(x.1) → DEF(x.2)；(b) REF(x.2) → DEF(x.2)

### 6.2 全局变量使用建议（课件第 19 页）

1. 尽量避免使用全局变量；

2. 非用不可时，**尽量用 static**（模块私有）；

3. **定义全局变量时一定要初始化**（否则是弱符号，易被覆盖）；

4. **引用外部全局变量时用 extern 声明**。

### 6.3 与静态库链接（7.6.2）

**为什么需要库**：ISO C99 定义了大量标准函数（I/O、字符串、整数数学在 libc.a；浮点数学 sin/cos/sqrt 在 libm.a）。

* 方法一：编译器直接生成标准函数代码（Pascal 的做法）→ 对 C 不现实（函数太多，每次改动要换编译器）。

* 方法二：所有标准函数放一个 libc.o，大家链接它 → 每个可执行文件都含全部函数副本，磁盘和内存浪费极大，维护困难。

* 方法三：每个函数一个 .o 文件，程序员显式链接 → 高效但程序员负担重。

* **静态库（.a）** 是最终解：把相关可重定位目标文件连接成一个带索引的**存档（archive）** 文件。

```
linux> gcc -c addvec.c multvec.c

linux> ar rcs libvector.a addvec.o multvec.o
```

**命令拆解**：

* `gcc -c addvec.c multvec.c`：`-c` = **只编译不链接**，两个 .c 各自生成一个可重定位目标文件 `.o`（addvec.o、multvec.o），里面是机器码但符号地址未定。

* `ar rcs libvector.a addvec.o multvec.o`（归档器打包静态库）：

  * `r`（replace）：把 `.o` 加入静态库 `.a`，库里已有同名 `.o` 成员时用新文件替换旧文件；

  * `c`（create）：库不存在时直接创建，不报警告；

  * `s`（index）：生成**符号索引表**（记录 "哪个符号定义在哪个成员里"）—— 链接器靠它实现 "按需提取"（见 6.4）；

  * `libvector.a`：静态库命名惯例为 `lib` 前缀 + `.a` 后缀，链接时用 `-lvector` 引用（等价于 `libvector.a`）。

![课件 p26：创建静态库（ar）](../图片/LINK_07_创建静态库ar流程.jpg)

* **ar**：创建静态库，插入 / 删除 / 列出 / 提取成员；支持增量更新（重编改动的函数，替换存档中的 .o）。

* **常用库**：

  * `libc.a`（C 标准库）：4.6 MB，1496 个目标文件（I/O、内存分配、信号、字符串、时间、随机数、整数数学）。

  * `libm.a`（数学库）：2 MB，444 个目标文件（浮点数学 sin/cos/tan/log/exp/sqrt）。

* 头文件（.h）与库（.a/.so）**同时发布**：.h 是 "说明书"（函数声明），.a 是 "实现"（机器码）。用 `#include "vector.h"` 引用本地头文件；`#include <stdio.h>` 从系统默认目录找。

* 链接时**只复制被引用的目标模块**（如 main2.o 用 addvec 就复制 addvec.o，不复制 multvec.o）。

![课件 p29：与静态库链接完整流程](../图片/LINK_08_静态库链接流程.jpg)

### 6.4 链接器如何使用静态库解析引用（7.6.3）—— 命令行顺序陷阱！

链接器从左到右扫描命令行上的可重定位目标文件和存档文件，维护三个集合：

* **E**：将被合并进可执行文件的目标文件集合；

* **U**：未解析符号集合（引用但未定义）；

* **D**：已定义符号集合。

算法：

1. 文件是 .o：加入 E，更新 U/D；

2. 文件是 .a：尝试用存档中成员定义解析 U 中的符号，能解析的成员加入 E 并更新 U/D，反复直到 U/D 不再变化，其余成员丢弃；

3. 扫描结束若 U 非空 → 错误并终止。

**推论：库必须放在引用它的目标文件之后！**

```
linux> gcc -static -o prog2c main2.o ./libvector.a     # 正确

linux> gcc -static ./libvector.a main2.o               # 错误！

# 处理 libvector.a 时 U 为空 → 不复制任何成员 → 后面 main2.o 引用 addvec 无法解析

# undefined reference to 'addvec'
```

* 一般准则：**把库放在命令行结尾**。

* 库之间有依赖（a→b 表示 a 依赖 b 定义的符号）：**被依赖的库放在后面**：

  * `gcc foo.c libx.a libz.a liby.a`（x、z 依赖 y）

  * 循环依赖时**重复列出库**：`gcc foo.c libx.a liby.a libx.a`；或合并成一个存档。

**练习题 7.3**（书页 478）：`a` 和 `b` 表示当前目录中的目标模块或静态库，而 `a → b` 表示 a 依赖于 b，也就是说 b 定义了 a 被引用的符号。对于下面每种场景，请给出**最小的命令行**（即含有最少数量的目标文件和库参数的命令），使得静态链接器能解析所有的符号引用。

* A. `p.o → libx.a`

* B. `p.o → libx.a → liby.a`

* C. `p.o → libx.a → liby.a` 且 `liby.a → libx.a → p.o`

**答案**（最小命令行，依赖方在前、被依赖方在后）：

* A. `gcc p.o libx.a`：p.o 引用 libx.a 中的符号，库须放在引用它的目标文件之后。

* B. `gcc p.o libx.a liby.a`：libx.a 依赖 liby.a 的符号，被依赖的 liby.a 放后面。

* C. `gcc p.o libx.a liby.a libx.a`：libx.a 与 liby.a **循环依赖**（liby.a 也依赖 libx.a），必须把 libx.a 重复列出一次；也可把两个库合并成一个存档。

***

## 7. 重定位（7.7）

重定位第一步：把不同 .o 中的 .text、.data 等节合并到可执行文件的对应节中，再给每个符号分配运行时地址。

![课件 p20：重定位——合并节与符号](../图片/LINK_05_重定位合并示意.jpg)

### 7.1 重定位条目（relocation entry）

编译单个 `.o` 时链接还没有发生，`sum`、`array` 这些符号的最终地址都还不确定。汇编器遇到对它们的引用，只能先在指令的地址字段里填 0 占位（例如 `call` 的位移、`mov` 的立即数），同时另外生成一条重定位条目，记录这个位置将来要按什么规则改成谁的地址。代码段的条目集中放在 `.rel.text`，已初始化数据段的放在 `.rel.data`，这两个节在第 4 节的 ELF 节表中已经出现过；等链接回填完成，可执行文件里通常就不再保留它们。

每条记录是一个 `Elf64_Rela`：

```
typedef struct {

    long offset;   /* 需要被修改的引用的节偏移 */

    long type:32,  /* 重定位类型 */

		 symbol:32;/* 符号表索引 */

    long addend;   /* 有符号常数，对引用值做偏移调整 */

} Elf64_Rela;
```

四个字段合起来回答四件事：改哪里、用哪种算法、引用谁、再叠加多少常数。

`offset` 是待修改字段相对所在节（`.text` 或 `.data`）起始位置的字节偏移，不是绝对地址，也不是整条指令的起始地址——它精确指向指令中那个 4 字节地址字段。例如 main.o 中 `R_X86_64_32 array` 的 `offset=0xa`，指 `.text` 偏移 0xa 处的 imm32 字段（`mov $0x0,%edi` 指令的第 2~5 字节）；`R_X86_64_PC32 sum-0x4` 的 `offset=0xf`，指偏移 0xf 处的 rel32 字段（`call` 指令的位移字段）。这个偏移由汇编器按指令编码布局算出：`call` 起始于 0xe，1 字节操作码 `e8` 之后的位移字段正好从 0xf 开始；`mov` 的 `0xa` 同理，等于指令起始 0x9 加 1 字节操作码 `bf`。节基址加上它才是字段的运行时地址。

`symbol` 是符号表索引，指向被引用符号（`array`、`sum`）在 `.symtab` 中的条目；跨模块符号先经符号解析绑定到唯一的定义，链接器再取它的最终地址 `ADDR(symbol)`。

`addend` 是叠加在符号地址上的有符号常数偏移，并不是 PC 相对重定位独有的字段。只要引用的不是符号起始位置，绝对重定位同样需要它，例如 `&arr[3]` 对应的就是 `ADDR(arr) + 12`（`int` 每个 4 字节）；7.4 节的 `array` 恰好引用数组首地址，所以 `addend=0`。`sum` 的 PC 相对条目里 `addend=-4` 则是为了抵消指令长度造成的基准差，7.2 节结合公式说明。

只需要关心两种基本类型，它们都属于 x86-64 小型代码模型（代码与数据总量小于 2GB，GCC 默认）：

| 类型 | 含义 | 典型场景 |
| --- | --- | --- |
| `R_X86_64_PC32` | 32 位 PC 相对引用，编码目标与当前位置的位移，执行时与 PC（通常是下一条指令地址）相加 | `call`、跳转 |
| `R_X86_64_32` | 32 位绝对地址引用，直接编码符号的有效地址（PPT 中写作同名形式） | 取全局变量地址 |

### 7.2 重定位算法

链接器并不是边合并边填地址，而是先完成符号解析、合并同名节并给每个节分配加载地址，然后才遍历条目回填。`.o` 符号表里的 `st_value` 原本只是节内偏移，加上所在节基址后成为最终地址；外部符号则取符号解析绑定到的定义地址。因此下面公式中的 `ADDR(s)` 和 `ADDR(r.symbol)` 在重定位时都已经确定。

```
foreach section s {

    foreach relocation entry r {

        refptr = s + r.offset;                     /* 待重定位引用的地址 */

        if (r.type == R_X86_64_PC32) {             /* PC 相对引用 */

            refaddr = ADDR(s) + r.offset;          /* 引用的运行时地址 */

            *refptr = (unsigned)(ADDR(r.symbol) + r.addend - refaddr);

        }

        if (r.type == R_X86_64_32) {               /* 绝对引用 */

            *refptr = (unsigned)(ADDR(r.symbol) + r.addend);

        }

    }

}
```

`refptr` 和 `refaddr` 的数值相同，区别只是前者当作指针，通过 `*refptr` 把结果写回指令中的地址字段，后者当作整数参与地址运算。`(unsigned)` 表示结果按 32 位截断后写入这 4 字节；PC 相对位移可能为负，按补码位模式编码，转成无符号只是为了按位写入。

绝对分支填入的是 `S + A`，即符号地址加上常数偏移。PC 相对分支填入的是 `S + A - P`，比绝对分支多减去当前字段地址 `P`（`refaddr`），因为 `call` 和跳转指令编码的本来就是目标相对指令位置的位移，而不是绝对地址。使用相对位移后，整段代码整体加载到不同基址时差值不变，这也是位置无关代码能够在任意地址运行的原因。

`addend=-4` 修正的是 PC 基准：公式里的 `P` 是 4 字节位移字段自身的地址，而 CPU 执行 `call` 时 PC 已经等于下一条指令的地址，两者正好相差 4 字节，所以用 `-4` 把字段地址换算成下一条指令的 PC。7.3 节用 `call sum` 的具体数字把整个计算走完。

### 7.3 例子：重定位 PC 相对引用（main.o 中调用 sum）

```
# objdump -dx main.o  （重定位条目紧跟在引用指令后）

0000000000000000 <main>:

   0:  48 83 ec 08     sub    $0x8,%rsp

   4:  be 02 00 00 00  mov    $0x2,%esi

   9:  bf 00 00 00 00  mov    $0x0,%edi          # %edi = &array

                        a: R_X86_64_32 array     # 重定位条目

   e:  e8 00 00 00 00  callq  13 <main+0x13>     # sum()

                        f: R_X86_64_PC32 sum-0x4 # 重定位条目

  13:  48 83 c4 08     add    $0x8,%rsp

  17:  c3              retq
```

> 注：objdump 显示的地址是十六进制，`callq 13` 中的 13 = 0x13 = 19，即下一条指令（add）的地址 —— 此时 call 目标未知，objdump 按 "跳到下一条指令" 占位显示。

对 `call sum` 的重定位条目：`r.offset = 0xf, r.symbol = sum, r.type = R_X86_64_PC32, r.addend = -4`

假设链接器确定：`ADDR(.text) = 0x4004d0`，`ADDR(sum) = 0x4004e8`：

```
refaddr = ADDR(s) + r.offset = 0x4004d0 + 0xf = 0x4004df

*refptr = ADDR(sum) + (-4) - refaddr = 0x4004e8 - 4 - 0x4004df = 0x5
```

结果：`4004de: e8 05 00 00 00  callq 4004e8 <sum>`

运行时：call 指令在 0x4004de，执行时 PC = 0x4004e3（下一条指令），PC + 0x5 = 0x4004e8 → 跳转到 sum。✔

> 为什么 addend = -4？因为 x86-64 中 call 指令的 PC 相对位移以**下一条指令**为基准，而 refptr 指向的是**当前指令内偏移量字段的地址**（0x4004df），PC（0x4004e3）比 refaddr 大 4，所以要减 4 抵消。

### 7.4 例子：重定位绝对引用（array）

对 mov \$0x0,%edi（array 的引用）的重定位条目：`r.offset = 0xa, r.symbol = array, r.type = R_X86_64_32, r.addend = 0`

```
*refptr = ADDR(array) + 0 = 0x601018
```

结果：

```
4004d9: bf 18 10 60 00  mov $0x601018,%edi  # %edi = &array
```

### 7.5 重定位后的可执行文件（图 7-12）

```
00000000004004d0 <main>:

  4004d0: 48 83 ec 08     sub    $0x8,%rsp

  4004d4: be 02 00 00 00  mov    $0x2,%esi

  4004d9: bf 18 10 60 00  mov    $0x601018,%edi   # %edi = &array

  4004de: e8 05 00 00 00  callq  4004e8 <sum>

  4004e3: 48 83 c4 08     add    $0x8,%rsp

  4004e7: c3              retq

00000000004004e8 <sum>:   ...（循环求和）

.data: 0000000000601018 <array>: 01 00 00 02 00 00 00  # {1, 2}
```

加载时把这些字节**直接复制到内存**，无需再修改。

![课件 p22：重定位后的 .text 节（PC 相对寻址）](../图片/04_重定位后的text节.png)

**练习题 7.4**（书页 482）：本题是关于图 7-12a（重定位后的 .text 节）中的重定位程序的。

* A. 第 5 行中对 sum 的重定位引用的十六进制地址是多少？

* B. 第 5 行中对 sum 的重定位引用的十六进制值是多少？

**答案**：A. 对 sum 的重定位引用地址 = 0x4004de（第 5 行 `4004de: e8 05 00 00 00 callq 4004e8 <sum>` 的指令地址）；B. 引用值 = 0x5（call 指令内编码的 32 位 PC 相对位移）。

**练习题 7.5**（书页 482–483）：考虑目标文件 m.o 中对 swap 函数的调用（图 7-5）。

```
9: e8 00 00 00 00    callq e <main+0xe>    swap()
```

它的重定位条目如下：

```
r.offset = 0xa

r.symbol = swap

r.type = R_X86_64_PC32

r.addend = -4
```

现在假设链接器将 m.o 中的 .text 重定位到地址 0x4004d0，将 swap 重定位到地址 0x4004e8，那么 callq 指令中对 swap 的重定位引用的值是什么？

**答案**：`refaddr = ADDR(.text) + r.offset = 0x4004d0 + 0xa = 0x4004da`；`*refptr = ADDR(swap) + (-4) - refaddr = 0x4004e8 - 4 - 0x4004da = 0xa`，即 callq 的位移值为 0x0000000a。

***

## 8. 可执行目标文件（7.8）

* 格式与可重定位文件类似，但：

  * 已完全重定位（**不再需要 .rel 节**）；

  * ELF 头包含**入口点**（entry point，程序运行时第一条指令的地址）；

  * 新增 `.init` 节（定义 `_init` 小函数，初始化代码调用）；

  * `.text/.rodata/.data` 已重定位到最终运行时地址。

* 可执行文件的连续片（chunk）被映射到连续内存段，映射关系由 **程序头部表（program header table）** 描述：

```
LOAD off 0x400      vaddr 0x400000  ...  filesz 0x690  memsz 0x690  flags r-x   # 只读代码段

LOAD off 0x690      vaddr 0x600df8  ...  filesz 0x220  memsz 0x230  flags rw-   # 读写数据段
```

* 代码段（r-x）：ELF 头 + 程序头部表 + .init + .text + .rodata，起始 0x400000。

* 数据段（rw-）：.data（0x220 字节从文件加载）+ .bss（磁盘上 0 字节；内存中 memsz − filesz = 0x10 字节，运行时分配并清零）。

* **段对齐**：`vaddr mod align = off mod align`（align 通常 2^21 = 0x200000），为了加载时高效传送到内存（与虚拟内存组织有关，第 9 章细讲）。

***

## 9. 加载可执行目标文件（7.9）

* shell 调用**加载器（loader）**（通过 `execve` 系统调用，8.4.6 详述），把代码和数据从磁盘复制到内存，跳转到入口点执行，这个过程叫**加载（loading）**。

* 入口点 `_start` 函数（系统目标文件 ctrl.o 中定义）→ 调用 `__libc_start_main`（在 libc.so 中）→ 初始化执行环境 → 调用 main → 处理返回值 → 控制返回内核。

**Linux x86-64 运行时内存映像**（自高地址到低地址）：

```
内核内存（从 2^48 开始，对用户代码不可见）

用户栈（从最大合法用户地址 2^48 - 1 开始，向下增长，运行时创建）

共享库的内存映射区域

运行时堆（由 malloc 创建，向上增长，brk 指针）

读/写段（.data, .bss）

只读代码段（.init, .text, .rodata）   ← 从 0x400000 开始
```

* 堆向上增长、栈向下增长（都运行时创建）；代码段和数据段之间有对齐间隙。

* 栈、共享库、堆的运行时地址使用**地址空间布局随机化（ASLR）**，每次运行都变，但相对位置不变。

* **网课补充（CMU 15-213 L13，中英精校字幕）**：现代 glibc 的 malloc 实现其实维护**两个堆区**—— 一个在高内存地址区域、**向下增长**，用于分配**大型对象**；另一个**向上增长**的堆用于**小型对象**。这样可以对大、小对象分别使用独立的分配算法，互不干扰。课本 / 课件画的是简化模型（一个堆），理解主流程按简化模型即可。

![课件 p23：加载可执行文件与运行时内存映像](../图片/LINK_06_装载可执行文件与虚拟内存.jpg)

* 实际加载过程（概述）：shell 生成子进程 → 子进程 execve 启动加载器 → 加载器删除旧虚拟内存段、创建新的代码 / 数据 / 堆 / 栈段 → 把虚拟页映射到可执行文件的块（**除头部外无磁盘→内存复制**）→ 跳转 \_start。真正的数据复制发生在 CPU 首次引用被映射的虚拟页时（页面调度），第 8/9 章细讲。

***

## 10. 动态链接共享库（7.10）

**静态库的缺点**：

1. 库更新后，所有应用必须**显式重新链接**；

2. 每个可执行文件都包含用到的函数副本，**磁盘和内存重复浪费**（每个运行进程的文本段都有一份 printf 等）。

**共享库（shared library）**：一个目标模块，运行 / 加载时可加载到**任意内存地址**并和内存中的程序链接 —— 这个过程叫**动态链接**，由 **动态链接器（dynamic linker）** 执行。

* Linux 后缀 `.so`（共享目标），Windows 叫 DLL。

* 两种 "共享"：文件系统中只有一个 .so 文件，所有引用它的可执行文件共享其代码和数据（不复制）；内存中 .text 的一个副本可被多个进程共享。

```
linux> gcc -shared -fpic -o libvector.so addvec.c multvec.c   # 建共享库

linux> gcc -o prog21 main2.c ./libvector.so                   # 链接
```

* `-fpic`：生成位置无关代码（见 12 节）；`-shared`：创建共享目标文件。

![课件 p33：动态链接（加载时）完整流程](../图片/LINK_09_装载时动态链接.jpg)

* 链接时**不复制** libvector.so 的代码 / 数据进可执行文件，只记录对共享库符号的重定位信息（保留未解析引用，交给加载时的动态链接器）。

* 加载时：加载器加载部分链接的可执行文件 prog21 → 注意到 `.interp` 节（含动态链接器路径名，如 ld-linux.so）→ 加载并运行动态链接器 → 动态链接器重定位 libc.so、libvector.so 到内存段，并重定位 prog21 中对它们的引用 → 控制交给应用程序。

* 动态链接器本身也是一个共享目标。

***

## 11. 从应用程序中加载和链接共享库（7.11）

程序**运行时**自己要求动态链接器加载共享库，无需在编译时链接。Linux 接口（`<dlfcn.h>`）：

| 函数                                             | 作用                                                                                               |
| ---------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| `void *dlopen(const char *filename, int flag)` | 加载并链接共享库；成功返回句柄，失败返回 NULL。flag：`RTLD_NOW`（立即解析外部引用）/ `RTLD_LAZY`（推迟到执行库中代码时），可与 `RTLD_GLOBAL` 取或 |
| `void *dlsym(void *handle, char *symbol)`      | 返回符号地址，不存在返回 NULL                                                                                |
| `int dlclose(void *handle)`                    | 卸载共享库（没有其他库再用它时）；成功 0，失败 -1                                                                      |
| `const char *dlerror(void)`                    | 返回最近一次 dlopen/dlsym/dlclose 调用的错误消息，无错误返回 NULL                                                   |

**示例**（dll.c 运行时加载 libvector.so 调用 addvec）：

```
handle = dlopen("./libvector.so", RTLD_LAZY);

if (!handle) { fprintf(stderr, "%s\n", dlerror()); exit(1); }

addvec = dlsym(handle, "addvec");

if ((error = dlerror()) != NULL) { fprintf(stderr, "%s\n", error); exit(1); }

addvec(x, y, z, 2);            /* 像普通函数一样调用 */

if (dlclose(handle) < 0) { ... }
```

编译：`linux> gcc -rdynamic -o prog2r dll.c -ldl`

**现实应用**：分发软件更新（Windows 用新 .dll 替换旧版本）；高性能 Web 服务器（把动态内容函数打包进共享库，请求到来时直接 dlopen 调用，函数缓存在服务器地址空间，后续请求仅一次函数调用开销，且无需停机即可更新函数）。旁注：JNI（Java 本地接口）正是用 dlopen 机制加载本地 C/C++ 共享库。

***

## 12. 位置无关代码 PIC（7.12）

**问题**：多个进程要共享同一个共享库的代码副本。若给每个库分配固定地址片：空间浪费、地址空间碎片化、库更新后要重新找片、各系统不一致。

**PIC（Position-Independent Code）**：共享模块的代码段编译成**可以加载到任何位置而无需链接器修改**的形式。无限多个进程可共享同一份代码段副本（每个进程仍各有自己的读 / 写数据块）。编译：`-fpic`（共享库**必须**用该选项）。

* 对**同一目标模块内**符号的引用：用 PC 相对寻址即可（构造目标文件时由静态链接器重定位），无需特殊处理。

* 对**外部过程 / 全局变量**的引用需要特殊技巧：

### 12.1 PIC 数据引用：全局偏移量表（GOT）

关键事实：**无论模块加载到何处，代码段与数据段的距离不变**，所以代码段中指令与数据段中变量的距离是运行时常量。

* 编译器在数据段开头建**全局偏移量表（GOT）**：每个被引用的全局目标一个 8 字节条目，并为每个条目生成重定位记录。

* 加载时，**动态链接器重定位 GOT 每个条目**，使其包含目标的正确绝对地址。

* 引用全局变量时通过 GOT 间接访问：

```
# libvec.so 中 addvec 例程：

movq 0x2008b9(%rip), %rax   # 取 GOT[3] 的内容 → %rax = &addcnt

addq $1, (%rax)             # addcnt++
```

（GOT \[3] 与 addcnt 指令之间的固定距离 0x2008b9 是运行时常量。）

### 12.2 PIC 函数调用：PLT + GOT 延迟绑定（lazy binding）

**延迟绑定**动机：libc.so 有成百上千个函数，但典型程序只用很少几个。把函数地址解析推迟到**第一次实际调用**，避免加载时做大量不必要的重定位。第一次调用开销大，之后每次只花一条指令 + 一次间接内存引用。

两个数据结构：

* **过程链接表（PLT）**：代码段中的数组，每个条目 16 字节。PLT \[0] 特殊，跳转到动态链接器；PLT \[1] 调用系统启动函数 `__libc_start_main`；从 PLT \[2] 起每个条目调用一个用户代码调用的库函数（如 PLT \[2]→addvec、PLT \[3]→printf）。

* **全局偏移量表（GOT）**：数据段中的 8 字节地址数组。GOT \[0]/GOT \[1] 存动态链接器解析地址所需信息；GOT \[2] 是动态链接器 ld-linux.so 的入口点；其余每个条目对应一个被调函数（如 GOT \[4]↔PLT \[2]↔addvec）。**初始时每个 GOT 条目指向对应 PLT 条目的第二条指令**。

**第一次调用 addvec**（图 7-19a）：

1. 程序 `callq 0x4005c0` 进入 PLT \[2]；

2. 第一条 PLT 指令 `jmpq *GOT[4]`——GOT \[4] 初始指向 PLT \[2] 第二条指令，于是控制回到 PLT \[2] 下一指令；

3. pushq \$0x1（addvec 的 ID）压栈后，`jmpq 4005a0` 跳 PLT \[0]；

4. PLT\[0] `pushq *GOT[1]`（把动态链接器参数压栈），`jmpq *GOT[2]` 进入动态链接器；动态链接器用栈上两个条目确定 addvec 运行时位置，**重写 GOT \[4]**，再把控制交给 addvec。

**后续调用 addvec**（图 7-19b）：同样 `callq 0x4005c0` 进 PLT \[2]，但这次 `jmpq *GOT[4]` **直接跳到 addvec**，零额外开销。

***

## 13. 库打桩（Library Interpositioning）（7.13）

**概念**：截获对共享库函数的调用，改而执行自己的代码。应用：追踪调用次数 / 参数、验证输入输出、替换实现、安全（沙箱 / 加密）、调试（Facebook 用它对 POSIX write 打桩定位 1 年 Bug）、监控与性能剖析（malloc 追踪、内存泄漏检测、地址轨迹生成）。

**基本思想**：给目标函数写一个**原型完全相同**的包装函数（wrapper），用特殊机制 "骗" 系统调用包装函数；包装函数执行自己的逻辑后调用目标函数，再返回结果。

三种打桩时机，以追踪 malloc/free 为例（int.c：`int *p = malloc(32); free(p);`）：

### 13.1 编译时打桩（C 预处理器）

```
/* malloc.h（本地头文件）*/

#define malloc(size) mymalloc(size)

#define free(ptr) myfree(ptr)

void *mymalloc(size_t size);

void myfree(void *ptr);
```

```
/* mymalloc.c */

void *mymalloc(size_t size) {

    void *ptr = malloc(size);          /* 用标准 malloc.h 编译 */

    printf("malloc(%d)=%p\n", (int)size, ptr);

    return ptr;

}
```

```
linux> gcc -DCOMPILETIME -c mymalloc.c

linux> gcc -I. -o intc int.c mymalloc.o   # -I. 让预处理器先找本地 malloc.h
```

* `-I.`：在搜索系统目录**之前**先在当前目录找 malloc.h → 宏展开把 malloc 调用替换为 mymalloc。

* 要求：能访问**源代码**。

### 13.2 链接时打桩（--wrap）

```
/* mymalloc.c */

void *__real_malloc(size_t size);

void __real_free(void *ptr);

void *__wrap_malloc(size_t size) {

    void *ptr = __real_malloc(size);   /* 调用 libc malloc */

    printf("malloc(%d) = %p\n", (int)size, ptr);

    return ptr;

}
```

```
linux> gcc -DLINKTIME -c mymalloc.c

linux> gcc -c int.c

linux> gcc -Wl,--wrap,malloc -Wl,--wrap,free -o intl int.o mymalloc.o
```

* `-Wl,option` 把 option 传给链接器（逗号替换为空格）。

* `--wrap,malloc`：对 malloc 的引用解析为 `__wrap_malloc`；对 `__real_malloc` 的引用解析为 `malloc`。

* 要求：能访问**可重定位目标文件**。

### 13.3 运行时打桩（LD\_PRELOAD）

```
/* mymalloc.c */

#define _GNU_SOURCE

#include <dlfcn.h>

void *malloc(size_t size) {

    void *(*mallocp)(size_t size);

    char *error;

    mallocp = dlsym(RTLD_NEXT, "malloc");   /* 取 libc malloc 地址 */

    if ((error = dlerror()) != NULL) { fputs(error, stderr); exit(1); }

    char *ptr = mallocp(size);

    printf("malloc(%d) = %p\n", (int)size, ptr);

    return ptr;

}
```

```
linux> gcc -DRUNTIME -shared -fpic -o mymalloc.so mymalloc.c -ldl

linux> gcc -o intr int.c

linux> LD_PRELOAD="./mymalloc.so" ./intr
```

* `LD_PRELOAD` 环境变量（空格或分号分隔的库路径列表）：动态链接器**先搜索这些库**再搜索其他库 → 可以对**任何**可执行文件（包括 /usr/bin/uptime！）的任何库函数打桩。

* `dlsym(RTLD_NEXT, "malloc")`：返回**下一个**（真正的 libc）malloc 的地址。

* 要求：只需访问**可执行目标文件**（最强大）。

| 打桩时机     | 需要什么     | 机制                                           |
| -------- | -------- | -------------------------------------------- |
| 编译时      | 源代码      | `-DCOMPILETIME` + 本地 malloc.h 宏 + `-I.`      |
| 链接时      | 可重定位目标文件 | `-Wl,--wrap,f`；`__wrap_f` / `__real_f`       |
| 加载 / 运行时 | 可执行目标文件  | `LD_PRELOAD` + 共享库 + `dlsym(RTLD_NEXT, ...)` |

***

## 14. 处理目标文件的工具（7.14，binutils）

| 工具        | 功能                                                           |
| --------- | ------------------------------------------------------------ |
| `ar`      | 创建静态库，插入 / 删除 / 列出 / 提取成员                                    |
| `strings` | 列出一个目标文件中所有可打印字符串                                            |
| `strip`   | 删除符号表信息                                                      |
| `nm`      | 列出目标文件符号表中定义的符号                                              |
| `size`    | 列出目标文件中段的名字和大小                                               |
| `readelf` | 显示目标文件完整结构（含 ELF 头所有信息，含 size 和 nm 功能）                       |
| `objdump` | "所有二进制工具之母"，显示所有信息，最重要：**反汇编 .text 节**（`objdump -d` / `-dx`） |
| `ldd`     | 列出一个可执行文件运行时需要的共享库                                           |

常用：`objdump -r -d main.o`（反汇编 + 重定位条目）、`readelf -s main.o`（符号表）、`gcc -v`（查看四步命令）、`ldd prog`（共享库依赖）。

***

## 15. 小结与考点清单（7.15）

1. 链接可发生在**编译时**（静态链接器）、**加载时 / 运行时**（动态链接器）。

2. 目标文件三种形式：可重定位（.o）、可执行、共享（.so）。

3. 链接器两大任务：**符号解析**（每个全局符号绑定到唯一定义）+ **重定位**（确定最终内存地址并修改引用）。

4. 静态链接器把多个可重定位文件合并成一个可执行文件；多重定义符号的悄悄解析规则可能引入微妙错误。

5. 多个目标文件可打包成静态库；链接器**从左到右**扫描命令行解析引用 → 命令行顺序是迷惑性链接错误的来源。

6. 加载器把可执行文件映射进内存运行；部分链接的可执行文件在加载时由**动态链接器**完成链接（共享库）。

7. PIC 共享库可加载到任何位置、被多个进程共享；运行时可通过动态链接器（dlopen 接口）加载 / 链接 / 访问共享库。

8. 库打桩（interpositioning）：编译时 / 链接时 / 运行时三种机制。

### 高频考点 / 易错点

* 强符号 vs 弱符号（函数、已初始化全局 = 强；未初始化全局 = 弱）与三条规则，尤其规则 2/3 的 "静默覆盖" 问题。

* `COMMON` vs `.bss` 的分配规则（未初始化全局→COMMON，未初始化 static / 初始化为 0→.bss）。

* 局部变量（非 static）不进符号表；static 局部变量进符号表且名字唯一化。

* 静态库命令行顺序（库放最后；依赖的库放后面；循环依赖重复列出）。

* PC 相对重定位计算：`*refptr = ADDR(sym) + addend - (ADDR(s) + offset)`，注意 addend=-4 和 refaddr 含义。

* 静态链接 vs 动态链接的优缺点：静态 = 简单高效但空间浪费、更新需重链接；动态 = 省内存省磁盘、可更新，第一次调用稍慢（延迟绑定）。

* 打桩三种方式及各自需要的访问级别。

### 考试版极简背诵版

**A. 符号表题型速判**（练习题 7.1 型：给代码填符号表）

判定三步：① 是不是函数内非 static 局部变量 → 是则**无条目**（temp）；② 定义在**本模块**还是**其他模块** → 决定 global /extern；③ 是函数、已初始化全局、还是未初始化全局 → 决定 .text/.data/ **COMMON**。

口诀：**函数进 .text，已初始化全局进 .data，未初始化全局进 COMMON，static 与初始化为 0 进 .bss，局部变量无符号**。

**B. readelf -s 读表速记**

* Bind：`LOCAL` = FILE/SECTION/static（内部）；`GLOBAL` = 函数与全局变量。

* Ndx：数字 = 节编号（1=.text，3=.data）；`UND` = 外部引用（extern）；`ABS` = 绝对符号。

* Type：`FUNC` 函数、`OBJECT` 数据对象、`NOTYPE`（UND 常配 NOTYPE）。

**C. ELF 可执行文件内存布局（低地址 → 高地址）**

1. 只读代码段：`.init`、`.text`、`.rodata`（0x400000 起，从磁盘文件直接加载）；

2. 读写数据段：`.data`（已初始化全局）、`.bss`（未初始化，**磁盘上 0 字节**，运行时分配并清零）；

3. 运行时堆 heap：malloc/free 管理，向上增长，`brk` 标记堆顶；

4. 共享库内存映射区；

5. 用户栈 stack：运行时创建，向下增长，`%rsp` 指向栈顶；

6. 内核虚拟内存（用户代码不可访问，从 2^48 起）。

### 家庭作业 7.6 答案参考（带 static 的 swap.c 版本）

**题目原文**（书页 497）：这道题是关于图 7-5 的 m.o 模块和下面的 swap.c 函数版本的，该函数计算自己被调用的次数：

```
extern int buf[];

int *bufp0 = &buf[0];

static int *bufp1;

static void incr()

{

    static int count = 0;

    count++;

}

void swap()

{

    int temp;

    incr();

    bufp1 = &buf[1];

    temp = *bufp0;

    *bufp0 = *bufp1;

    *bufp1 = temp;

}
```

对于每个 swap.o 中定义和引用的符号，请指出它是否在模块 swap.o 的 .symtab 节中有符号表条目。如果是这样，请指出定义该符号的模块（swap.o 或 m.o）、符号类型（局部、全局或外部）以及它在模块中所处的节（.text、.data 或 .bss）。

**答案**：

| 符号    | 条目？ | 类型     | 模块     | 节         |
| ----- | --- | ------ | ------ | --------- |
| buf   | 是   | extern | m.o    | .data     |
| bufp0 | 是   | 全局     | swap.o | .data     |
| bufp1 | 是   | **局部** | swap.o | **.bss**  |
| swap  | 是   | 全局     | swap.o | .text     |
| temp  | 否   | —      | —      | —         |
| incr  | 是   | **局部** | swap.o | **.text** |
| count | 是   | **局部** | swap.o | **.bss**  |

***

***

### 家庭作业 7.15 答案参考（处理目标文件的工具实操）

**题目**（书页 497）：完成下面任务将帮助你更熟悉处理目标文件的各种工具。

A. 在你的系统上，libc.a 和 libm.a 的版本中包含多少目标文件？
B. gcc -O2 产生的可执行代码与 gcc -O2 -g 产生的不同吗？
C. 在你的系统上，GCC 驱动程序使用的是什么共享库？

**答案**：

**A. 数静态库成员个数**：

```
linux> ls /usr/lib/x86_64-linux-gnu/libc.a /usr/lib/x86_64-linux-gnu/libm.a
linux> ar -t /usr/lib/x86_64-linux-gnu/libc.a | wc -l
linux> ar -t /usr/lib/x86_64-linux-gnu/libm.a | wc -l
```

- 库路径随发行版不同（找不到先用 locate / find 找）；教材参考值：libc.a ≈ 1496 个目标文件，libm.a ≈ 444 个。报告自己系统上 `wc -l` 的实际数字即可。

**B. 机器码相同，-g 只加调试节**：

```
linux> gcc -O2   -o p1 main.c
linux> gcc -O2 -g -o p2 main.c
linux> objdump -d p1 > a.txt && objdump -d p2 > b.txt
linux> diff a.txt b.txt             # 无输出 → 反汇编完全一致
linux> readelf -S p2 | grep debug   # p2 多出 .debug* / .line 节
```

- **.text 节的机器码完全相同**；`-g` 只额外生成 `.debug`、`.line` 等调试信息节（符号名、行号映射），不改指令。

**C. 默认链接 glibc，动态链接器 ld-linux**：

```
linux> gcc -o hello hello.c
linux> ldd hello                          # 看运行时依赖的 .so
linux> gcc -v hello.c -o hello 2>&1 | grep -E "ld-linux|collect2"
```

- GCC 驱动程序（经 collect2 → ld）默认把程序链接到 **libc.so.6（glibc）**，运行时由动态链接器 **ld-linux-x86-64.so.2** 加载共享库。

***

## 附：本笔记涉及的命令速查

```
# 编译链接

gcc -Og -o prog main.c sum.c          # 四步一次完成

gcc -v -o prog main.c sum.c           # 查看每一步命令

gcc -c main.c                         # 只编译成 main.o

gcc -fno-common ...                   # 多重定义全局符号时报错

gcc -static -o prog2c main2.o -L. -lvector   # 静态链接库（-L. 当前目录找，-lvector = libvector.a）

# 库

ar rcs libvector.a addvec.o multvec.o # 创建静态库

ar -t libc.a | sort                   # 列出库成员

gcc -shared -fpic -o libvector.so addvec.c multvec.c  # 创建共享库

# 查看

objdump -dx main.o                    # 反汇编 + 重定位条目

objdump -dx prog                      # 反汇编可执行文件

readelf -s main.o                     # 符号表

readelf -l prog                       # 程序头部表

nm prog                               # 列出符号

ldd prog                              # 共享库依赖

# 运行时动态链接 / 打桩

gcc -rdynamic -o prog2r dll.c -ldl

LD_PRELOAD="./mymalloc.so" ./intr
```

***

## 本节重点

> **本节重点**：
> - **链接是什么**：把各种代码和数据片段收集组合成一个可执行文件的过程；可发生在编译时（静态链接）、加载时/运行时（动态链接）。
> - **符号解析**：每个符号引用绑定到唯一一个定义。强符号（函数、已初始化全局变量）vs 弱符号（未初始化全局变量），三条规则：强强同名 → 链接错误；强弱同名 → 选强；弱弱同名 → 任意选一个（`-fno-common` 可改为报错）。
> - **COMMON vs .bss**：未初始化全局变量 → COMMON；未初始化 static / 初始化为 0 的变量 → .bss；函数内局部变量不进符号表，static 局部变量进符号表且名字唯一化。
> - **静态库命令行顺序**：链接器从左到右扫描，**库必须放在引用它的目标文件之后**；库之间有依赖时被依赖的放后面，循环依赖重复列出。
> - **重定位**：PC 相对引用 `*refptr = ADDR(sym) + addend - refaddr`；`addend=-4` 是因为 PC 指向下一条指令。
> - **动态链接**：共享库用 `-fpic` 编译为 PIC；GOT + PLT 延迟绑定（首次调用解析，之后零额外开销）；运行时用 dlopen/dlsym 加载。
> - **库打桩**：编译时（本地头文件宏 + `-I.`）、链接时（`--wrap` + `__wrap_f`/`__real_f`）、运行时（`LD_PRELOAD` + `dlsym(RTLD_NEXT)`）。
> - **常见坑**：① 多重定义全局变量不报错（规则 2/3 静默覆盖）；② 静态库放错位置 → undefined reference；③ 弱符号类型不同会越界覆盖相邻变量（`-fno-common` 可查）。
