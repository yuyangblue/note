# 第十章 系统级 I/O（Unix I/O）

![[计算机系统导论/CSAPP_学习笔记/第10章_系统级IO/figure/01_系统级IO_UnixIO-导图预览.png|720]]

[[计算机系统导论/CSAPP_学习笔记/第10章_系统级IO/figure/01_系统级IO_UnixIO-导图.canvas|打开 Canvas]] · [[#5.3 短计数（short count）|读不满怎么办]] · [[#9.1 内核的三张表|谁共享文件位置]] · [[#13. 文件描述符趣题（PPT p49-51）|练习推演]]

> 依据：Bryant & O'Hallaron《深入理解计算机系统》第 3 版第 10 章；CMU 15-213 第 16 讲课件。课堂讲解与课件内容已融入正文。
> 本章跟着一次文件读写，弄清三个问题。程序怎样找到文件？一次读不够怎么办？多个进程同时读时，下一次从哪里开始？
> 📌 配套实验：[[实验7_静态库打包工具mylib|实验课：静态库打包工具]]、[[实验_TinyWeb服务器|实验课：Tiny Web 服务器]]

---

## 目录

> [!abstract]- 展开完整目录
> - [[#1. 为什么还要学 Unix I/O]]
> - [[#2. Unix I/O 概览]]
>   - [[#2.1 文件就是一个字节序列]]
>   - [[#2.2 一切皆文件]]
>   - [[#2.3 Unix I/O 的四个基本操作]]
>   - [[#2.4 标准描述符 0、1、2]]
> - [[#3. 文件类型]]
>   - [[#3.1 普通文件、目录、套接字与其他类型]]
>   - [[#3.2 文本文件与文本行：EOL 的差异]]
>   - [[#3.3 目录层次结构与路径名]]
> - [[#4. 打开和关闭文件]]
>   - [[#4.1 open 与 flags]]
>   - [[#4.2 mode 与 umask：新文件的权限位]]
>   - [[#4.3 close 与"永远检查返回值"]]
> - [[#5. 读和写文件]]
>   - [[#5.1 read 与 write]]
>   - [[#5.2 旁注：ssize_t 和 size_t 有什么区别]]
>   - [[#5.3 短计数（short count）]]
> - [[#6. RIO 包：健壮地读写]]
>   - [[#6.1 两类 RIO 函数]]
>   - [[#6.2 无缓冲的 rio_readn 与 rio_writen]]
>   - [[#6.3 带缓冲的输入函数]]
>   - [[#6.4 内部核心：rio_read 与缓冲区工作方式]]
>   - [[#6.5 旁注：RIO 包的起源]]
> - [[#7. 读取文件元数据]]
>   - [[#7.1 stat 与 fstat]]
>   - [[#7.2 struct stat 与 st_mode]]
>   - [[#7.3 statcheck 例子]]
> - [[#8. 读取目录内容]]
> - [[#9. 共享文件]]
>   - [[#9.1 内核的三张表]]
>   - [[#9.2 两个描述符通过不同表项共享一个文件]]
>   - [[#9.3 fork 之后的文件共享]]
>   - [[#9.4 练习题 10.2 与 10.3]]
> - [[#10. I/O 重定向]]
>   - [[#10.1 dup2 函数]]
>   - [[#10.2 shell 重定向的两步]]
>   - [[#10.3 练习题 10.4 与 10.5]]
> - [[#11. 标准 I/O]]
>   - [[#11.1 流（stream）]]
>   - [[#11.2 缓冲的动机]]
>   - [[#11.3 printf 怎么攒到缓冲区里]]
>   - [[#11.4 strace 亲眼看到一次 write]]
> - [[#12. 我该使用哪些 I/O 函数]]
>   - [[#12.1 三层 I/O 的关系]]
>   - [[#12.2 Unix I/O 的优缺点]]
>   - [[#12.3 标准 I/O 的优缺点]]
>   - [[#12.4 选择规则 G1/G2/G3]]
>   - [[#12.5 标准 I/O 与网络套接字的冲突]]
>   - [[#12.6 处理二进制文件]]
> - [[#13. 文件描述符趣题（PPT p49-51）]]
>   - [[#13.1 推题前先钉住三件事]]
>   - [[#13.2 例一：三次 open 再加一个 dup2]]
>   - [[#13.3 例二：fork 之后谁读第二个字节]]
>   - [[#13.4 例三：创建、截断、追加与覆盖写]]
>   - [[#13.5 归纳：四种情况一张表]]
>   - [[#13.6 多进程写同一个文件]]
>   - [[#13.7 两个可以借用的类比]]
> - [[#14. 小结与家庭作业]]

---

## 1. 为什么还要学 Unix I/O

**输入**把数据从磁盘、终端或网络送进主存，**输出**把主存里的数据送回设备。

平时用的 C 语言 `printf`、`scanf` 和 C++ 的 `<<`、`>>`，在 Unix 上最终都要借助内核完成 I/O。

**既然有高级接口，为什么还要学 Unix I/O？**

- **理解进程共享。** 父进程读走一个字节，子进程会从头读，还是接着读？这取决于文件在 `fork` 前还是之后打开。

- **获取文件信息。** 想知道文件大小、权限或修改时间，可以用 `stat` 或 `fstat`。

- **编写网络程序。** 一次读取可能只收到半条消息。理解 `read` 的返回值，才能判断还差多少字节。

> [!note]- 课程实验里会在哪里用到？
> CMU 第 16 讲后开放的 Shell Lab 涉及进程和重定向，后面的 Web Proxy Lab 要处理网络读写。阅读手册时，可以对照本章例子看各个接口怎样配合。

---

## 2. Unix I/O 概览

### 2.1 文件就是一个字节序列

一个 Linux 文件就是 $m$ 个字节的序列：

$$B_0,\ B_1,\ \ldots,\ B_k,\ \ldots,\ B_{m-1}$$

例如，按 UTF-8 编码保存的 `A中` 占 4 字节。`A` 占 1 字节，`中` 占 3 字节。若只读前 2 字节，就会得到完整的 `A` 和 `中` 的第一个字节。

**读写按字节计数。** 文本要由程序按编码解释，可执行文件也以字节序列保存。

![课件 p4：文件就是字节序列，当前文件位置为 k](../图片/IO_01_文件字节序列与位置.png)

### 2.2 一切皆文件

Unix 把许多不同的对象都放在同一套读写接口下。程序拿到描述符后，可以用 `read` 和 `write` 访问它们。

| Linux 中的例子 | 它代表什么 |
| --- | --- |
| `/dev/sda2` | 设备 `sda` 的第 2 个分区 |
| `/dev/tty2` | 第 2 个虚拟终端 |
| `/dev/tty` | 当前进程的控制终端（若有） |
| `/proc/cpuinfo` | 内核提供的 CPU 信息 |
| `/boot/vmlinuz-3.13.0-55-generic` | 保存在磁盘上的内核映像 |

> [!note]- 课堂补充 · 分区编号和系统背景
> 在传统 MBR 分区表中，编号 1 到 4 对应四个分区表项。可以把其中一个用作扩展分区，逻辑分区从 5 开始编号。GPT 分区没有这个四项限制。
>
> Linux 是类 Unix 内核。Ubuntu、RHEL 和红旗 Linux 是不同的发行版。macOS 的系统组件有部分源自 BSD。早期 Linux 曾用版本号第二段的奇偶区分开发版和稳定版，这条规则已不适用于现代版本。

### 2.3 Unix I/O 的四个基本操作

- **打开和关闭文件**：`open()` 和 `close()`；
- **读和写文件**：`read()` 和 `write()`；
- **改变当前文件位置（seek）**：`lseek()`，指示下一次读写从文件的哪个偏移开始。

**文件位置就像书签。** 普通文件刚打开时，偏移量 $k=0$，指向第一个字节。每次读到多少字节，书签就向后移多少。

假设文件只有 `ABCDE` 五个字节，每次请求 3 字节。

| 调用 | 调用前的 $k$ | 实际读到 | 返回值 | 新的 $k$ |
| --- | --- | --- | --- | --- |
| 第一次 | 0 | `ABC` | 3 | 3 |
| 第二次 | 3 | `DE` | 2 | 5 |
| 第三次 | 5 | 无 | 0 | 5 |

读到 $n$ 字节后，$k$ 变为 $k+n$。当 $k\ge m$ 时，再向长度为 $m$ 的普通文件请求正数字节，就会读到 **EOF**。文件末尾没有额外的 EOF 字符。

**怎样移动书签？** `lseek(fd, offset, whence)` 的第三个参数决定从哪里开始算。

| 参考点 | 示例 | 新位置 |
| --- | --- | --- |
| `SEEK_SET` 文件开头 | `lseek(fd, 1000, SEEK_SET)` | 跳过前 1000 字节 |
| `SEEK_CUR` 当前位置 | `lseek(fd, -2, SEEK_CUR)` | 往回退 2 字节 |
| `SEEK_END` 文件末尾 | `lseek(fd, -1, SEEK_END)` | 非空文件的最后一个字节 |

偏移量可以为负，结果不能落在文件开头之前。使用 C 标准流时，`fseek` 用来定位，`ftell` 用来查询位置。

> [!tip] 终端和套接字能往回读吗？
> 不能靠 `lseek` 重读。数据一旦被取走，想回看就得由程序自己保存。

### 2.4 标准描述符 0、1、2

从 shell 启动的程序通常继承三个标准描述符。下表中的常量定义在 `<unistd.h>`。

| fd | 标准流 | 常量 | 常见用途 |
| --- | --- | --- | --- |
| 0 | `stdin` | `STDIN_FILENO` | 读取键盘输入 |
| 1 | `stdout` | `STDOUT_FILENO` | `printf` 输出结果 |
| 2 | `stderr` | `STDERR_FILENO` | 打印错误信息 |

Linux 下的 `/dev/stdin`、`/dev/stdout`、`/dev/stderr` 分别指向这三个描述符。重定向后，标准输出也可以写入磁盘文件。

**为什么 fd 是个小整数？** 它是进程描述符表的下标。`open` 会选当前最小的空闲下标。

用 `ulimit -n` 查看当前限制，也可以看 `ulimit -a` 的 `open files` 一项。如果上限是 1024，程序却很快用完了名额，先检查有没有遗漏 `close`。

---

## 3. 文件类型

### 3.1 普通文件、目录、套接字与其他类型

每个 Linux 文件都有一个类型（type）表明它在系统中的角色：

- **普通文件（regular file）**：包含任意数据；
- **目录（directory）**：包含一组链接的文件，每个链接把一个文件名映射到一个文件；
- **套接字（socket）**：用于与另一台机器上的进程跨网络通信（11.4 节详讲）；
- 其他类型（本书不讨论）：命名管道（FIFO）、符号链接、字符设备和块设备。

在目录中，`.` 指自己，`..` 指父目录。用 `mkdir` 创建目录，`ls` 查看内容，`rmdir` 删除空目录。

**如何读懂 `ls -al` 的第一列？**

`ls` 列出当前目录的内容，`-a` 让隐藏文件也显示出来，`-l` 显示详细信息。下面截取三行输出。

```text
-rw-r--r--  1 yang yang 1024 Dec 28 10:00 hello.c
drwxr-xr-x  2 yang yang 4096 Dec 28 10:00 Documents
lrwxrwxrwx  1 yang yang    7 Dec 28 10:00 link -> hello.c
```

看第一行的 `-rw-r--r--`，**首字符表示文件类型，后九位表示访问权限**。

| `-` | `rw-` | `r--` | `r--` |
| --- | --- | --- | --- |
| 普通文件 | 所有者可读写 | 同组用户只读 | 其他用户只读 |

同样看首字符，第二行的 `d` 表示 `Documents` 是目录，第三行的 `l` 表示 `link` 是符号链接，箭头指向它的目标 `hello.c`。

| 首字符 | 类型   | 例子或用途            |
| --- | ---- | ---------------- |
| `-` | 普通文件 | 源码、库文件、可执行文件     |
| `d` | 目录   | `/home`          |
| `l` | 符号链接 | 指向某个版本的动态库       |
| `c` | 字符设备 | `/dev/tty1`      |
| `b` | 块设备  | 硬盘分区             |
| `p` | 命名管道 | 进程间传递数据          |
| `s` | 套接字  | 文件系统中的 Unix 域套接字 |

**例子 · 为什么库目录里有很多链接？**

假设 `libxxx.so.1` 指向 `libxxx.so.1.08`。删掉链接，实际库文件还在，就像删掉桌面快捷方式，程序依然在磁盘上。

升级时，如果新版本保持二进制接口兼容，可以更新链接指向。仍有程序依赖旧版本时，应保留它需要的库文件。

### 3.2 文本文件与文本行：EOL 的差异

内核把普通文件看作字节序列。应用才决定怎样解释这些字节。

- **文本文件**按 ASCII、UTF-8 等编码解释为字符。
- **二进制文件**按特定格式解析，例如目标文件和 JPEG 图片。

文本文件是**文本行**的序列，文本行是以换行符 `\n` 结尾的字符序列。换行符是 `0xa`，即 ASCII 的换行符（LF）。其他系统的行尾（EOL）标记不同：

- Linux 和 Mac OS：`\n`（0xa），即 LF；
- Windows 和 Internet 协议：`\r\n`（0xd 0xa），即回车（CR）加换行（LF）。

> [!note]- 为什么会有回车和换行两个字符？
> 机械打字机换行要做两个动作。回车（CR）把打印位置移回行首，换行（LF）把纸往前送一行。ASCII 分别为它们保留了码位，于是有了不同的行尾约定。

![课件 p6：普通文件、文本行与 EOL（打字机示意 CR/LF）](../图片/IO_02_普通文件文本行与EOL.png)

### 3.3 目录层次结构与路径名

Linux 的目录树从根目录 `/` 开始。每个进程有一个**当前工作目录（cwd）**，表示它在树中的位置。在 shell 中可以用 `cd` 改变这个位置。

![课件 p8：Linux 目录层次结构的一部分](../图片/IO_03_目录层次结构.png)

**同一个文件，换了工作目录，路径要怎么写？**

绝对路径从根目录 `/` 出发，相对路径从当前工作目录出发。以 `/home/droh/hello.c` 为例。

| 当前目录 | 相对路径 | 怎么走 |
| --- | --- | --- |
| `/home/droh` | `./hello.c` | 直接找当前目录下的文件 |
| `/home/bryant` | `../droh/hello.c` | 先回到 `/home`，再进入 `droh` |

![课件 p9：路径名——绝对与相对（目录树中当前目录 /home/bryant）](../图片/IO_04_路径名.png)

> [!note]- Linux 常见目录速查
> | 路径 | 用途 |
> | --- | --- |
> | `/home`、`/root` | 普通用户的主目录通常放在前者，后者是 root 的主目录 |
> | `/dev` | 设备文件 |
> | `/proc` | 进程和系统信息，如 `/proc/cpuinfo` |
> | `/etc` | 系统配置，如 `/etc/passwd` |
> | `/tmp` | 临时文件 |
> | `/mnt`、`/media` | 挂载其他文件系统或移动设备 |
> | `/lost+found` | 部分文件系统中存放修复时找回的文件 |

**为什么运行程序要写 `./hello`？**

输入 `hello` 时，shell 通常按 `PATH` 搜索命令。当前目录往往不在搜索范围内。写成 `./hello` 就明确指定了路径。

Linux 路径用 `/`，Windows 路径常用 `\`。跨平台拼接路径时可使用语言提供的路径库。

- 查看隐藏文件用 `ls -a`。以点开头的文件如 `.bashrc`，默认不显示。
- `rmdir` 只删空目录。`rm -rf` 会递归强制删除内容，使用前要核实路径。

---

## 4. 打开和关闭文件

### 4.1 open 与 flags

进程通过调用 `open` 打开一个已存在的文件或创建一个新文件：

```c
#include <sys/types.h>
#include <sys/stat.h>
#include <fcntl.h>

int open(char *filename, int flags, mode_t mode);
/* 返回：若成功则为新文件描述符，若出错则为 -1 */
```

`open` 成功后返回**当前最小的空闲描述符**。先从下面三种访问模式中选一种。

- `O_RDONLY`：只读；
- `O_WRONLY`：只写；
- `O_RDWR`：可读可写。

例如 `fd = Open("foo.txt", O_RDONLY, 0);` 以读方式打开一个已存在文件。`flags` 也可以是一个或多个位掩码的或，提供额外指示：

- `O_CREAT`：如果文件不存在，就创建它的一个截断的（空）文件；
- `O_TRUNC`：如果文件已经存在，就截断它；
- `O_APPEND`：在每次写操作前，把文件位置设置到文件结尾处。

例如 `fd = Open("foo.txt", O_WRONLY|O_APPEND, 0);` 打开已存在文件并在后面追加数据。

**怎样读懂 `flags`？** 先识别访问模式，再检查附加标志。下表列出 Linux 上常见的八进制取值。

| 宏 | 八进制 | 含义 |
| --- | --- | --- |
| `O_RDONLY` | `0` | 只读 |
| `O_WRONLY` | `01` | 只写 |
| `O_RDWR` | `02` | 可读可写 |
| `O_CREAT` | `0100` | 不存在则创建 |
| `O_EXCL` | `0200` | 与 `O_CREAT` 合用，已存在则报错 |
| `O_TRUNC` | `01000` | 已存在则截断为长度 0 |
| `O_APPEND` | `02000` | 每次写之前定位到文件末尾 |

以 `O_WRONLY|O_CREAT|O_TRUNC` 为例，合起来是八进制 `01101`。

1. **看低两位。** `flags & O_ACCMODE` 得到 `01`，表示只写。
2. **看附加位。** `flags & O_CREAT` 非零，缺少文件就创建。`O_TRUNC` 也置位，已有普通文件就清空。

> [!warning] 只读和只写相或能变成读写吗？
> `O_RDONLY` 的值是 0，所以 `O_RDONLY|O_WRONLY` 仍等于 `O_WRONLY`。需要读写时直接选 `O_RDWR`。

**有了文件名，为什么还要 fd？**

调用 `open("/etc/hosts", O_RDONLY)` 时，内核解析路径并检查访问权限。若返回 `-1`，可以用 `perror("open")` 报错，再用 `exit(1)` 退出。

成功后，内核已经记住了这次打开的状态。后续调用只需给出 fd，就能查到文件和当前读写位置。

### 4.2 mode 与 umask：新文件的权限位

`mode` 参数指定新文件的访问权限位，符号名如图：

| 掩码 | 描述 |
| --- | --- |
| S_IRUSR | 使用者（拥有者）能够读这个文件 |
| S_IWUSR | 使用者（拥有者）能够写这个文件 |
| S_IXUSR | 使用者（拥有者）能够执行这个文件 |
| S_IRGRP | 拥有者所在组的成员能够读这个文件 |
| S_IWGRP | 拥有者所在组的成员能够写这个文件 |
| S_IXGRP | 拥有者所在组的成员能够执行这个文件 |
| S_IROTH | 其他人（任何人）能够读这个文件 |
| S_IWOTH | 其他人（任何人）能够写这个文件 |
| S_IXOTH | 其他人（任何人）能够执行这个文件 |

（在 `sys/stat.h` 中定义）

作为上下文的一部分，每个进程都有一个 `umask`（通过 `umask` 函数设置）。当进程通过带某个 `mode` 的 `open` 调用创建新文件时，文件的访问权限位被设置为：

$$mode\ \&\ \sim umask$$

教材把初始权限和屏蔽位各定义为一个宏。

- `DEF_MODE` 取 `S_IRUSR|S_IWUSR|S_IRGRP|S_IWGRP|S_IROTH|S_IWOTH`，即 `0666`。
- `DEF_UMASK` 取 `S_IWGRP|S_IWOTH`，即 `0022`。

```c
umask(DEF_UMASK);
fd = Open("foo.txt", O_CREAT|O_TRUNC|O_WRONLY, DEF_MODE);
```

**算一遍。** 从 `0666` 中屏蔽同组用户和其他用户的写权限，得到 `0644`（`rw-r--r--`）。所有者可以读写，其他人只能读。

### 4.3 close 与"永远检查返回值"

进程通过 `close` 关闭一个打开的文件：

```c
#include <unistd.h>

int close(int fd);
/* 返回：若成功则为 0，若出错则为 -1 */
```

`close` 也可能失败。教材示例在返回值小于 0 时用 `perror("close")` 报错并退出。

**关掉一个 fd，内核会释放什么？**

1. 进程描述符表中对应的格子空出来，编号可以立刻复用。
2. 打开文件表项的引用计数减 1。还有其他引用时，文件位置仍保留。最后一个引用消失后，内核才释放这次打开的状态。

```c
int a = open("x", O_RDONLY);   /* a = 3 */
int b = open("y", O_RDONLY);   /* b = 4 */
close(a);                      /* 3 号空出来 */
int c = open("z", O_RDONLY);   /* c = 3，复用了 a 的编号 */
```

例子中，第三次 `open` 复用了编号 3。如果 `dup` 或 `fork` 还留下其他引用，原来的打开文件表项仍然存在。

**第一个 `open` 一定返回 3 吗？**

如果只有 0、1、2 被占用，答案是 3。若先用 `prog 2>&-` 关闭标准错误，且 0、1 仍在使用，最小空位就是 2。

把标准错误重定向到 `/dev/null` 时，2 仍被占用。可以用 `ls -l /proc/self/fd` 观察描述符。

| 场景               | 会发生什么                                 |
| ---------------- | ------------------------------------- |
| 同一个 fd 关两次       | 编号仍空闲时返回 `EBADF`。若已被其他线程复用，就可能误关另一个文件 |
| `fork` 后子进程关闭 fd | 子进程撤掉自己的引用，父进程仍能读                     |
| 忘记 `close`       | 进程退出时内核会回收描述符，长期运行的服务可能先耗尽名额          |

---

## 5. 读和写文件

### 5.1 read 与 write

应用通过 `read` 和 `write` 执行输入输出：

```c
#include <unistd.h>

ssize_t read(int fd, void *buf, size_t n);
/* 返回：若成功则为读的字节数，若 EOF 则为 0，若出错则为 -1 */

ssize_t write(int fd, const void *buf, size_t n);
/* 返回：若成功则为写的字节数，若出错则为 -1 */
```

| 调用 | 数据方向 | 成功时返回 |
| --- | --- | --- |
| `read(fd, buf, n)` | 文件或设备 → 内存 | 实际读到的字节数 |
| `write(fd, buf, n)` | 内存 → 文件或设备 | 实际写出的字节数 |

`n` 是本次请求的上限。先检查返回值是否为 `-1`，再看实际传了多少字节。

最简单的例子（图 10-3，`cpstdin.c`）：一次一个字节地把标准输入复制到标准输出：

```c
#include "csapp.h"

int main(void)
{
    char c;

    while(Read(STDIN_FILENO, &c, 1) != 0)
        Write(STDOUT_FILENO, &c, 1);
    exit(0);
}
```

**为什么逐字节复制慢？** 复制 1 MiB，若每次只读写 1 字节，就需要约 210 万次系统调用。换成 8 KiB 一块，每次都能读写整块时，只需 128 次读和 128 次写，另加一次读来确认 EOF。

**为什么看起来按回车才输出？** 在终端的规范模式下，驱动通常等到输入一行才交给程序。程序拿到这行以后，仍然逐字节处理。

运行 `strace -e write ./cpstdin`，就能看到一连串 `write(1, "x", 1)`。每次进入内核都有开销，实际耗时取决于机器和运行环境。

> [!example]- 输入密码时，怎样把回显改成星号？
> 先关闭终端自动回显，并按需要启用逐字节输入。程序每次用 `read(STDIN_FILENO, &c, 1)` 读一个字节，再向标准输出写一个 `*`。星号会暴露输入长度，所以密码提示常常完全不回显。

### 5.2 旁注：ssize_t 和 size_t 有什么区别

| 类型 | Linux x86-64 常见定义 | 在 `read` 中的作用 |
| --- | --- | --- |
| `size_t` | `unsigned long` | 请求长度，不能为负 |
| `ssize_t` | `long` | 实际字节数，出错时还要表示 `-1` |

同样位宽下，有符号类型要留出负数范围，正数上限约为无符号类型的一半。若把返回值直接存进 `size_t`，`-1` 会变成一个很大的正数。

### 5.3 短计数（short count）

**短计数**指实际传输量小于请求量。只要读到了数据，就应先处理实际返回的字节，不能直接假定请求已经完成。

| 场景 | 请求 | 实际可能收到 |
| --- | --- | --- |
| 普通文件还剩 20 字节 | 50 字节 | 20 字节 |
| 规范模式的终端输入 `hi` 后回车 | 50 字节 | `hi\n`，共 3 字节 |
| TCP 流或管道 | 50 字节 | 先收到已就绪的 12 字节，其余稍后再读 |

**短读就说明文件结束了吗？** 回看 [[#2.3 Unix I/O 的四个基本操作|ABCDE 的例子]]。第二次读到 2 字节，第三次才返回 0。

对于请求长度大于 0 的普通文件读取，返回 0 表示到达 EOF。对于 TCP，接收缓冲区已读空且对端正常关闭发送方向时，也会返回 0。

写入同样可能只完成一部分。比如只写出 12 字节，下次应从 `buf + 12` 继续写剩余的 38 字节。下一节的 RIO 就把这类循环封装起来。

---

## 6. RIO 包：健壮地读写

RIO（Robust I/O）把反复读写、处理短计数和被信号中断后重试的逻辑封装在一起。

**例子 · 怎么知道一条 TCP 消息收全了？**

发送端写出 2048 字节，接收端可能先读到 1536 字节，再读到 512 字节。TCP 提供连续字节流，应用需要自己规定消息的边界。

假设协议规定，前 2 字节是标记，接下来 4 字节写明正文长度，最后才是正文。

1. 调用 `rio_readn` 读满 6 字节头部。若提前到达 EOF，不能继续解析残缺的头部。
2. 核对标记，解析长度 $N$，确认它没有超过允许的上限。
3. 再读 $N$ 字节。检查实际返回值，收齐后才交给应用处理。

> [!note]- 正文里还能放什么？
> 可以约定命令编号，例如 1 表示登录，2 表示发消息，3 表示加好友。协议也可以规定 CRC 或校验和，用来检测传输错误。

**RIO 有两类接口。**

- **无缓冲的输入输出函数**：直接在内存和文件之间传送数据，没有应用级缓冲，对把二进制数据读写到网络尤其有用；
- **带缓冲的输入函数**先把一批字节读进内存，再按行或按长度交给程序。两种读取方式可以共用同一个 `rio_t`。

RIO 源码从 http://csapp.cs.cmu.edu/3e/code.html 下载（`src/csapp.c` 和 `include/csapp.h`）。

### 6.1 两类 RIO 函数

```c
#include "csapp.h"

ssize_t rio_readn(int fd, void *usrbuf, size_t n);
ssize_t rio_writen(int fd, void *usrbuf, size_t n);
/* 返回：若成功则为传送的字节数，若 EOF 则为 0（只对 rio_readn 而言），若出错则为 -1 */
```

以及带缓冲的一组：

```c
#include "csapp.h"

void rio_readinitb(rio_t *rp, int fd);              /* 返回：无 */
ssize_t rio_readlineb(rio_t *rp, void *usrbuf, size_t maxlen);
ssize_t rio_readnb(rio_t *rp, void *usrbuf, size_t n);
/* 返回：若成功则为读的字节数，若 EOF 则为 0，若出错则为 -1 */
```

### 6.2 无缓冲的 rio_readn 与 rio_writen

- `rio_readn` 尽量读满 `n` 字节。提前遇到 EOF 时，返回已经读到的字节数。
- `rio_writen` 成功时写满 `n` 字节，失败返回 `-1`。
- 这两个无缓冲函数可以在同一描述符上交替使用。

实现（图 10-4）的关键：循环直到传完，且**被信号处理程序返回中断时手动重启** `read`/`write`（`errno == EINTR` 时把 `nread` 置 0 再调用一次）：

```c
ssize_t rio_readn(int fd, void *usrbuf, size_t n)
{
    size_t nleft = n;
    ssize_t nread;
    char *bufp = usrbuf;

    while (nleft > 0) {
        if ((nread = read(fd, bufp, nleft)) < 0) {
            if (errno == EINTR) /* Interrupted by sig handler return */
                nread = 0;      /* and call read() again */
            else
                return -1;      /* errno set by read() */
        }
        else if (nread == 0)
            break;              /* EOF */
        nleft -= nread;
        bufp += nread;
    }
    return (n - nleft);         /* Return >= 0 */
}
```

`rio_writen` 的结构一样，只是循环条件是 `nwritten <= 0` 时对 EINTR 重启、最终返回 `n`。

**跟着变量走一遍。** 假设想读 10 字节，第一次读到 6 字节，第二次只读到 2 字节，接着遇到 EOF。

| 本次 `read` 返回 | 剩余 `nleft` | 下次写入位置 `bufp` |
| --- | --- | --- |
| 6 | 4 | `usrbuf` 起点后 6 字节 |
| 2 | 2 | `usrbuf` 起点后 8 字节 |
| 0 | 2 | 遇到 EOF，退出循环 |

最终返回 `n - nleft`，即 $10-2=8$。移动 `bufp` 可以避免覆盖前面读到的数据。遇到 EOF 必须退出，否则程序会反复请求不存在的最后 2 字节。

注意区分两种 0。`read` 直接返回 0 表示 EOF。遇到 `EINTR` 时，代码把 `nread` 设为 0，表示本轮没有进展，下轮重试。

### 6.3 带缓冲的输入函数

统计文本行数时，逐个字符检查换行符很方便。为了避免每个字符都调用一次 `read`，可以让 RIO 一次预读一批，再从内存里逐个取。

| 想读什么 | 使用哪个函数 | 在哪里停 |
| --- | --- | --- |
| 一行文本 | `rio_readlineb` | 读到换行符、EOF 或已读 `maxlen - 1` 字节 |
| 一段原始数据 | `rio_readnb` | 读满 `n` 字节或遇到 EOF |

按行读时，读到的换行符会保留，末尾另加 `\0`。如果一行太长，剩下的部分可以在下次调用时继续读。

**例如读取 HTTP 响应。** 先用 `rio_readlineb` 逐行读取头部。若已知正文长度，再用 `rio_readnb` 取正文。两次要共用同一个 `rio_t`，否则会跳过已经预读的字节。

每打开一个描述符都要调用一次 `rio_readinitb`，把描述符 `fd` 和地址 `rp` 处的 `rio_t` 读缓冲区联系起来：

```c
#define RIO_BUFSIZE 8192
typedef struct {
    int rio_fd;                /* Descriptor for this internal buf */
    int rio_cnt;               /* Unread bytes in internal buf */
    char *rio_bufptr;          /* Next unread byte in internal buf */
    char rio_buf[RIO_BUFSIZE]; /* Internal buffer */
} rio_t;

void rio_readinitb(rio_t *rp, int fd)
{
    rp->rio_fd = fd;
    rp->rio_cnt = 0;
    rp->rio_bufptr = rp->rio_buf;
}
```

| 成员 | 它记住了什么 |
| --- | --- |
| `rio_fd` | 从哪个描述符补充数据 |
| `rio_buf` | 预读的字节，容量为 8192 字节 |
| `rio_bufptr` | 下一个待读字节的位置 |
| `rio_cnt` | 还剩多少字节没交给程序 |

**读图时留意两个位置。** 假设内核一次送来 100 字节，程序只取走 30 字节。底层文件位置已经前移 100，缓冲区里还剩 70 字节。下一次应先从这里取。

![课件 p22：带缓冲 I/O 的实现——缓冲区与文件位置的关系](../图片/IO_05_带缓冲I_O实现.png)

![课件 p23：rio_t 读缓冲区数据结构声明](../图片/IO_06_rio_t读缓冲区结构.png)

RIO 例子的完整形态（图 10-5，`cpfile.c`）——把标准输入按行复制到标准输出：

```c
#include "csapp.h"

int main(int argc, char **argv)
{
    int n;
    rio_t rio;
    char buf[MAXLINE];

    Rio_readinitb(&rio, STDIN_FILENO);
    while((n = Rio_readlineb(&rio, buf, MAXLINE)) != 0)
        Rio_writen(STDOUT_FILENO, buf, n);
    exit(0);
}
```

### 6.4 内部核心：rio_read 与缓冲区工作方式

`rio_read` 是带缓冲输入的底层函数。看代码时先判断缓冲区里还有没有数据。

- **还有数据**，直接复制请求量和剩余量中较小的那个数。
- **已经读空**，先调用 `read` 补充数据。即使只补到一部分，也可以先交给调用者。

```c
static ssize_t rio_read(rio_t *rp, char *usrbuf, size_t n)
{
    int cnt;

    while (rp->rio_cnt <= 0) { /* Refill if buf is empty */
        rp->rio_cnt = read(rp->rio_fd, rp->rio_buf,
                           sizeof(rp->rio_buf));
        if (rp->rio_cnt < 0) {
            if (errno != EINTR) /* Interrupted by sig handler return */
                return -1;
        }
        else if (rp->rio_cnt == 0) /* EOF */
            return 0;
        else
            rp->rio_bufptr = rp->rio_buf; /* Reset buffer ptr */
    }

    /* Copy min(n, rp->rio_cnt) bytes from internal buf to user buf */
    cnt = n;
    if (rp->rio_cnt < n)
        cnt = rp->rio_cnt;
    memcpy(usrbuf, rp->rio_bufptr, cnt);
    rp->rio_bufptr += cnt;
    rp->rio_cnt -= cnt;
    return cnt;
}
```

例如请求 10 字节，缓冲区只剩 3 字节，单次 `rio_read` 就先返回 3。遇到 EOF 返回 0，出错返回 `-1` 并设置 `errno`。

上层的两个函数只在停止条件上不同。

- `rio_readnb` 循环调用 `rio_read`，尽量凑够指定长度。
- `rio_readlineb` 每次取 1 字节，检查换行符，最多取 `maxlen - 1` 字节。

### 6.5 旁注：RIO 包的起源

RIO 参考了 W. Richard Stevens 的 `readn`、`writen` 和 `readline`。前两个分别对应 `rio_readn`、`rio_writen`。

| 早期实现的局限 | RIO 如何处理 |
| --- | --- |
| `readline` 有缓冲，`readn` 没有，混用会漏掉预读数据 | `rio_readlineb` 和 `rio_readnb` 共用缓冲区 |
| `readline` 使用静态缓冲区，多个线程会互相干扰 | 由调用者提供 `rio_t`，不同线程可各自管理状态 |

若多个线程操作同一个 `rio_t`，仍需同步。Stevens 后来也提供了线程安全版本 `readline_r`。

---

## 7. 读取文件元数据

### 7.1 stat 与 fstat

应用程序通过 `stat` 和 `fstat` 检索关于文件的信息（文件的**元数据**）：

```c
#include <unistd.h>
#include <sys/stat.h>

int stat(const char *filename, struct stat *buf);
int fstat(int fd, struct stat *buf);
/* 返回：若成功则为 0，若出错则为 -1 */
```

`stat` 以文件名作为输入，填写一个 `struct stat`；`fstat` 类似，但以文件描述符作为输入。后面写 Web 服务器时会用到 `st_mode` 和 `st_size` 成员。

> [!tip] 查手册时怎么选？
> `stat .` 显示当前目录的元数据。`man stat` 通常打开命令说明，`man 2 stat` 查看系统调用。手册第 2 节是系统调用，第 3 节是库函数。

### 7.2 struct stat 与 st_mode

```c
/* Metadata returned by the stat and fstat functions */
struct stat {
    dev_t         st_dev;      /* Device */
    ino_t         st_ino;      /* inode */
    mode_t        st_mode;     /* Protection and file type */
    nlink_t       st_nlink;    /* Number of hard links */
    uid_t         st_uid;      /* User ID of owner */
    gid_t         st_gid;      /* Group ID of owner */
    dev_t         st_rdev;     /* Device type (if inode device) */
    off_t         st_size;     /* Total size, in bytes */
    unsigned long st_blksize;  /* Block size for filesystem I/O */
    unsigned long st_blocks;   /* Number of blocks allocated */
    time_t        st_atime;    /* Time of last access */
    time_t        st_mtime;    /* Time of last modification */
    time_t        st_ctime;    /* Time of last change */
};
```

`st_size` 是文件字节数大小；`st_mode` 编码了文件访问许可位（见 4.2 的权限位表）和文件类型。Linux 在 `sys/stat.h` 中定义宏谓词来确定 `st_mode` 的文件类型：

- `S_ISREG(m)`：这是一个普通文件吗？
- `S_ISDIR(m)`：这是一个目录文件吗？
- `S_ISSOCK(m)`：这是一个网络套接字吗？

**怎样判断两个名字是不是指向同一个文件？**

先比较 `st_dev`（设备号），再比较 `st_ino`（inode 编号）。在同一时刻，两者都相同，就指向同一个文件。`st_nlink` 记录硬链接数。

| 对比项 | 硬链接 | 符号链接 |
| --- | --- | --- |
| 名字指向什么 | 同一个 inode | 另存一条目标路径 |
| 删掉原来的名字 | 仍能通过另一个名字访问 | 若目标路径消失，链接就失效 |
| 修改文件内容 | 所有名字看到相同的改动 | 沿有效链接写入会改动目标文件 |

**试想**，`a` 和 `b` 是同一文件的两个硬链接。删掉 `a`，链接数从 2 变为 1，`b` 还能打开。再删掉 `b`，如果进程仍持有打开的文件，数据仍可通过 fd 访问，直到最后的引用释放。

**三个时间戳怎么分？**

| 字段 | 记录什么 | 典型例子 |
| --- | --- | --- |
| `st_atime` | 最近访问时间 | 读取文件，是否更新受挂载选项影响 |
| `st_mtime` | 内容修改时间 | 写入作业的新内容 |
| `st_ctime` | inode 状态改变时间 | 修改权限、属主或硬链接数 |

想比较两份作业的内容最后何时修改，先看 `mtime`。`ctime` 里的 c 指 change，不能用来判断创建时间。

### 7.3 statcheck 例子

图 10-10（`statcheck.c`）展示了用 `stat` 和这些宏读取并解释 `st_mode` 位：

```c
#include "csapp.h"

int main (int argc, char **argv)
{
    struct stat stat;
    char *type, *readok;

    Stat(argv[1], &stat);
    if (S_ISREG(stat.st_mode))     /* Determine file type */
        type = "regular";
    else if (S_ISDIR(stat.st_mode))
        type = "directory";
    else
        type = "other";
    if ((stat.st_mode & S_IRUSR))  /* Check read access */
        readok = "yes";
    else
        readok = "no";

    printf("type: %s, read: %s\n", type, readok);
    exit(0);
}
```

运行效果：

```
linux> ./statcheck statcheck.c
type: regular, read: yes
linux> chmod 000 statcheck.c
linux> ./statcheck statcheck.c
type: regular, read: no
linux> ./statcheck ..
type: directory, read: yes
```

---

## 8. 读取目录内容

应用程序可以用 `readdir` 系列函数读取目录内容：

```c
#include <sys/types.h>
#include <dirent.h>

DIR *opendir(const char *name);
/* 返回：若成功，则为处理的指针；若出错，则为 NULL */
```

`opendir` 以路径名为参数，返回指向**目录流**（directory stream）的指针。流是对条目有序列表的抽象，这里就是目录项的列表。

```c
#include <dirent.h>

struct dirent *readdir(DIR *dirp);
/* 返回：若成功，则为指向下一个目录项的指针；若没有更多的目录项或出错，则为 NULL */
```

每次 `readdir` 调用返回指向流 `dirp` 中下一个目录项的指针，没有更多目录项则返回 NULL。每个目录项是一个结构：

```c
struct dirent {
    ino_t d_ino;    /* inode number */
    char d_name[256]; /* Filename */
};
```

读目录时先看两个字段。`d_name` 是条目名，`d_ino` 是 inode 编号。想查文件大小，还要进一步读取元数据。

**为什么 `readdir` 返回 `NULL` 后还要检查 `errno`？**

调用前先把 `errno` 清零。返回 `NULL` 时，如果 `errno` 仍为 0，就读完了目录。如果它非零，说明读取出错。结束后用 `closedir` 释放目录流。

下面是图 10-11 的 `readdir.c`。

```c
#include "csapp.h"

int main(int argc, char **argv)
{
    DIR *streamp;
    struct dirent *dep;

    streamp = Opendir(argv[1]);

    errno = 0;
    while ((dep = readdir(streamp)) != NULL) {
        printf("Found file: %s\n", dep->d_name);
    }
    if (errno != 0)
        unix_error("readdir error");

    Closedir(streamp);
    exit(0);
}
```

对照课件 p52，先用 `opendir` 打开目录，再循环调用 `readdir` 取出 `de->d_name`，最后用 `closedir` 关闭目录。

---

## 9. 共享文件

### 9.1 内核的三张表

**两个描述符读同一个文件，第二次读会接着第一次吗？** 顺着教材的三张表查到第二层，就能判断。

| 查哪一层 | 存什么 | 回答什么问题 |
| --- | --- | --- |
| 描述符表（每进程一张） | fd 对应的打开文件表项 | 这个进程的 3 号指向哪里？ |
| 打开文件表（内核共享） | 文件位置、引用计数、v-node 指针 | 下次从哪里读？还有多少引用？ |
| v-node 表（内核共享） | 文件类型、权限、大小等元数据 | 最终访问的是哪个文件？ |

**位置存放在第二层。** 两个描述符指向同一个打开文件表项，就共用一个位置。仅仅指向同一个 v-node，还不能得出这个结论。

![课件 p28：典型的打开文件的内核数据结构（无共享，fd1→终端、fd4→磁盘文件）](../图片/IO_07_三张表无共享.png)

### 9.2 两个描述符通过不同表项共享一个文件

两次 `open` 同一个文件，会得到两个打开文件表项。假设内容为 `foobar`，用第一个 fd 读走 `f` 后，第二个 fd 仍从偏移 0 开始，也读到 `f`。

![课件 p29：两个描述符通过两个打开文件表表项共享同一个磁盘文件](../图片/IO_08_两次open共享文件.png)

### 9.3 fork 之后的文件共享

**先打开，再 `fork`。** 子进程得到一份描述符表副本。父子各有一张表，但对应的格子仍指向同一个打开文件表项。

1. 父进程先从 `foobar` 读走 `foo`，共享位置从 0 移到 3。
2. 子进程接着读 1 字节，得到偏移 3 处的 `b`，也就是第 4 个字节。
3. 子进程关闭自己的 fd。父进程仍能从偏移 4 继续读。

如果父子在 `fork` 后各自 `open` 文件，就回到了上一节的情形，各有自己的位置。`exec` 通常保留描述符，设置了 `FD_CLOEXEC` 的描述符会在成功执行时关闭。

> [!example]- 管道里，父子进程共享的是什么？
> `pipe` 创建一个读端和一个写端，`fork` 后父子都继承这两个描述符。
>
> 要让父进程发、子进程收，父进程关闭读端，子进程关闭写端。父写入的数据进入内核管道缓冲区，子从中取出。双向通信可以用两条管道。
>
> 管道没有可供 `lseek` 移动的文件位置。所有写端关闭且缓冲区读空后，读端才会看到 EOF。

![课件 p30：fork 之前的三张表](../图片/IO_09_fork前三张表.png)

![课件 p31：fork 之后——子的表和父相同，每个 refcnt 加 1](../图片/IO_10_fork后共享refcnt.png)

### 9.4 练习题 10.2 与 10.3

**练习题 10.2**：磁盘文件 `foobar.txt` 由 6 个 ASCII 字符 "foobar" 组成，程序输出什么？

```c
#include "csapp.h"

int main()
{
    int fd1, fd2;
    char c;

    fd1 = Open("foobar.txt", O_RDONLY, 0);
    fd2 = Open("foobar.txt", O_RDONLY, 0);
    Read(fd1, &c, 1);
    Read(fd2, &c, 1);
    printf("c = %c\n", c);
    exit(0);
}
```

**答案为 `c = f`。** 两次 `open` 各自建立一个打开文件表项。`fd1` 读完后只有自己的位置变成 1，`fd2` 仍从 0 开始。

**练习题 10.3**：同样的 `foobar.txt`，下面程序的输出？

```c
#include "csapp.h"

int main()
{
    int fd;
    char c;

    fd = Open("foobar.txt", O_RDONLY, 0);
    if (Fork() == 0) {
        Read(fd, &c, 1);
        exit(0);
    }
    Wait(NULL);
    Read(fd, &c, 1);
    printf("c = %c\n", c);
    exit(0);
}
```

**答案为 `c = o`。** 子进程先读走 `f`，共享位置变成 1。父进程等子进程结束后再读，取到第二个字节 `o`。

---

## 10. I/O 重定向

### 10.1 dup2 函数

在 shell 中执行 `ls > foo.txt`，`ls` 仍往标准输出写，结果却进了文件。Web 服务器运行 CGI 程序时也能用类似的重定向。

**怎样在不改程序的情况下改变输出去向？** 可以用 `dup2` 改变描述符表中的指向。

```c
#include <unistd.h>

int dup2(int oldfd, int newfd);
/* 返回：若成功则为非负的描述符，若出错则为 -1 */
```

假设 fd 1 原来连着终端 A，fd 4 已经指向磁盘文件 B。调用 `dup2(4, 1)` 后，变化如下。

| 描述符 | 调用前 | 调用后 |
| --- | --- | --- |
| 1（标准输出） | 终端 A | 文件 B |
| 4 | 文件 B | 文件 B |

记参数方向时，先读 `oldfd` 找到要沿用的表项，再看 `newfd` 确定要改哪一格。两个编号不同且源有效时，`dup2` 会在替换过程中关闭目标原有的引用。

终端 A 的引用数减少 1，只有最后一个引用消失后，原表项才释放。文件 B 增加一个引用，1 和 4 共享位置。

例如后台服务把 1 重定向到日志文件后，原来写向标准输出的 `printf` 仍可照常使用。

**为什么之后还要 `close(4)`？** fd 1 已经能写日志了，fd 4 仍占着一个名额。关闭这个多余的描述符，不会影响 fd 1。

![课件 p32：dup2(4,1) 前后的描述符表](../图片/IO_11_dup2重定向描述符表.png)

### 10.2 shell 重定向的两步

**第一步，打开目标文件。** shell 创建子进程后，在子进程执行 `exec` 之前打开目标。假设 `open` 返回 4，此时 1 仍指向终端。

![课件 p33：重定向第 1 步——open 打开重定向目标文件](../图片/IO_12_重定向第一步open.png)

**第二步，替换标准输出。** 执行 `dup2(4, 1)` 后，1 和 4 同指文件 B。图中 B 的引用数变成 2。关闭多余的 4 后再执行命令，命令就可以用 1 写入 B。

![课件 p34：重定向第 2 步——dup2(4,1) 之后的三张表](../图片/IO_13_重定向第二步dup2.png)

### 10.3 练习题 10.4 与 10.5

**练习题 10.4**：如何用 `dup2` 将标准输入重定向到描述符 5？——调用 `dup2(5,0)` 或等价地 `dup2(5,STDIN_FILENO)`。

**练习题 10.5**：`foobar.txt` 由 "foobar" 组成，下面程序的输出？

```c
#include "csapp.h"

int main()
{
    int fd1, fd2;
    char c;

    fd1 = Open("foobar.txt", O_RDONLY, 0);
    fd2 = Open("foobar.txt", O_RDONLY, 0);
    Read(fd2, &c, 1);
    Dup2(fd2, fd1);
    Read(fd1, &c, 1);
    printf("c = %c\n", c);
    exit(0);
}
```

**答案为 `c = o`。** 对照练习 10.2，这里多了一句 `Dup2(fd2, fd1)`，两个描述符开始共享位置。

1. `Read(fd2, &c, 1)` 读走 `f`，位置变成 1。
2. `Read(fd1, &c, 1)` 从位置 1 开始，读到 `o`。

（教材旁注：为了避免和其他括号类型操作符如 `]`、`[` 混淆，常把 shell 的 `>` 操作符称为"右 hoinky"，`<` 称为"左 hoinky"。）

---

## 11. 标准 I/O

### 11.1 流（stream）

C 标准 I/O 库把常用操作封装成更方便的接口。

| 用途 | 函数 |
| --- | --- |
| 打开与关闭 | `fopen`、`fclose` |
| 成块读写 | `fread`、`fwrite` |
| 读行和写字符串 | `fgets`、`fputs` |
| 格式化输入输出 | `scanf`、`printf` |

程序通过 `FILE *` 操作**流**。在 Unix 环境中，`stdin`、`stdout`、`stderr` 这三个标准流通常对应描述符 0、1、2。

```c
#include <stdio.h>

extern FILE *stdin;   /* Standard input (descriptor 0) */
extern FILE *stdout;  /* Standard output (descriptor 1) */
extern FILE *stderr;  /* Standard error (descriptor 2) */
```

`FILE` 类型的流是对**文件描述符和流缓冲区**的抽象。流缓冲区的目的和 RIO 读缓冲区一样：让开销较高的 Linux I/O 系统调用数量尽可能小。

### 11.2 缓冲的动机

假设程序反复调用 `getc` 读字符。每取一个字符就进一次内核，开销会很大。标准库可以先用 `read` 读入一批字节，再从内存中逐个交给程序。

这和 RIO 的思路相同。只有缓冲区空了，才需要再次请求数据。

![课件 p38：带缓冲 I/O 的动机（黑底 CMU 原版）](../图片/IO_14_带缓冲I_O动机.png)

### 11.3 printf 怎么攒到缓冲区里

**六次 `printf` 会触发几次 `write`？** 设 `stdout` 连着终端，采用行缓冲。

1. 依次打印 `h`、`e`、`l`、`l`、`o`。字符先留在用户空间的缓冲区。
2. 打印 `\n`。遇到换行，库把 `hello\n` 这 6 个字节一起交给 `write`。

若输出重定向到普通文件，通常采用全缓冲，换行不一定刷新。缓冲区满、显式调用 `fflush` 或程序正常退出（`exit`、从 `main` 返回）时，也会触发刷新。

![课件 p39：printf 攒字符到缓冲区，遇 \n 才 flush](../图片/IO_15_printf攒缓冲flush.png)

### 11.4 strace 亲眼看到一次 write

可以用 Linux 的 `strace` 程序亲眼看到这个缓冲过程：

```
linux> strace ./hello
execve("./hello", ["hello"], [/* ... */]).
...
write(1, "hello\n", 6)               = 6
...
exit_group(0)                        = ?
```

**看最后一个参数。** 这次跟踪只出现一次 `write`，一次交给内核 6 字节。应用调用了六次库函数，实际系统调用次数由缓冲方式决定。

> [!note]- 课堂旁注 · 为什么忙等会占满 CPU？
> `while (1);` 不停执行空循环。改用 `sleep` 可以让进程暂时让出 CPU，但不能保证其他进程何时完成。

---

## 12. 我该使用哪些 I/O 函数

### 12.1 三层 I/O 的关系

应用可以直接调用 Unix I/O，也可以使用标准 I/O 或 RIO。后两者都建立在 Unix I/O 之上，分别解决格式化和健壮读写等问题。

| 接口 | 常用函数 | 帮程序做了什么 |
| --- | --- | --- |
| 标准 I/O | `fopen`、`fdopen`、`fread`、`fwrite`、`fprintf`、`fscanf` | 管理流、缓冲和格式化 |
| RIO | `rio_readn`、`rio_writen`、`rio_readlineb`、`rio_readnb` | 循环处理短计数，支持按行输入 |
| Unix I/O | `open`、`read`、`write`、`lseek`、`stat`、`close` | 直接操作描述符或查询元数据 |

> [!warning] 同一条输入流选一套缓冲机制
> 假设 `rio_readlineb` 一次预读了两行，只把第一行交给你。此时第二行还留在 RIO 的缓冲区里。若改用 `fgets`，它看不到这部分数据，可能从第三行开始读。
>
> 若要接着读二进制正文，沿用同一个 `rio_t`，改调 `rio_readnb`。

### 12.2 Unix I/O 的优缺点

- **适合直接控制描述符。** 查元数据可以用 `stat`，重定向可以用 `dup2`。信号处理程序中可以使用 `write` 等异步信号安全的函数。
- 缺点：处理短计数很棘手、容易出错；高效读文本行需要某种缓冲机制，同样棘手、容易出错——这两个问题都由标准 I/O 和 RIO 包解决。

### 12.3 标准 I/O 的优缺点

- 优点：缓冲减少了 `read`/`write` 系统调用次数、提高效率；短计数自动处理。
- **局限。** 查询文件元数据还要用 `stat` 一类接口。`printf` 等标准 I/O 函数不适合在信号处理程序里调用。套接字上交替读写还会遇到下一节的限制。

### 12.4 选择规则 G1/G2/G3

| 规则 | 使用场景 | 建议 |
| --- | --- | --- |
| G1 | 普通磁盘文件、终端 | 优先用标准 I/O，需要格式化时尤其方便 |
| G2 | 二进制数据 | 用 `fread` 或 `rio_readnb` 按长度读，避免把数据中的 `0x0A` 当成行尾 |
| G3 | 网络套接字 | 教材建议用 RIO，按协议决定读一行还是读指定字节数 |

如果需要直接设置描述符、在信号处理程序中输出，或经测量后确实需要自行控制缓冲，再选择合适的 Unix I/O 接口。

### 12.5 标准 I/O 与网络套接字的冲突

对同一个以更新模式打开的 C 标准流，读写方向切换时有两条规则。

| 切换方向 | 中间需要做什么 |
| --- | --- |
| 写完再读 | 调用 `fflush` 刷新输出，或用 `fseek`、`fsetpos`、`rewind` 重新定位 |
| 读完再写 | 需要重新定位，除非刚才的输入遇到了 EOF |

**冲突出在哪里？** 套接字不能用 `lseek` 定位。写完再读可以靠刷新解决，读完再写却很难满足重新定位的要求。

能不能给同一个描述符分别建一个读流、一个写流？教材用下面的代码展示这样做的隐患。

```c
FILE *fpin, *fpout;
fpin = fdopen(sockfd, "r");
fpout = fdopen(sockfd, "w");
```

但这样又要求应用在两个流上都调用 `fclose` 才能释放内存资源、避免内存泄漏：

```c
fclose(fpin);
fclose(fpout);
```

两个流都持有同一个 fd。第一次 `fclose` 已关掉它，第二次可能报错。如果编号恰好被另一个线程复用，还可能误关别的文件。

**教材推荐的做法**是把格式化和网络传输分开。

- 发送时，先用 `snprintf` 格式化，确认没有截断，再用 `rio_writen` 发送实际字节。
- 接收时，用 `rio_readlineb` 读文本行，检查这一行是否完整，再用 `sscanf` 提取字段。

### 12.6 处理二进制文件

假设要读的四个字节是 `41 00 0A 42`。它们都是有效数据。

| 使用的函数 | 可能出现的结果 |
| --- | --- |
| `strlen` | 遇到 `00` 就停止，得到长度 1 |
| `fgets`、`rio_readlineb` | 缓冲区足够时，读到 `0A` 就结束，本次漏掉最后的 `42` |
| `rio_readn`、`rio_readnb` | 请求 4 字节，数据齐全时可取回全部 4 字节 |

**二进制数据要连同长度一起传递。** 复制前检查目标容量，再按实际字节数用 `memcpy`。`strcpy`、`strcat` 依靠结尾的 `\0`，也不知道目标容量。

即使用 `strncpy`、`strncat`，也要理解各自的长度参数。前者可能不补结尾零，后者还要为原有内容和结尾零留空间。

---

## 13. 文件描述符趣题（PPT p49-51）

课堂（2026-10-28）的三道题都能用同一个问题串起来。**这次操作改变了哪一个打开文件表项的位置？**

试着先遮住答案，给每次 `open` 建一个表项，再逐行更新。CMU 原课把这类题列为考试重点。

### 13.1 推题前先钉住三件事

1. **数空位。** fd 是描述符表的下标。如果只有 0、1、2 已占用，第一次 `open` 返回 3。

2. **记位置。** 同一个打开文件表项里的读和写共用一个位置。每次按实际传输量推进。追加写的特殊规则见 [[#13.4 例三：创建、截断、追加与覆盖写]]。

3. **看指向。** 两次 `open` 会建立两个表项。`dup` 和 `fork` 则让多个描述符指向原有表项。只比较文件名或 fd 数字都不够。

### 13.2 例一：三次 open 再加一个 dup2

**趣题 1（ffiles1.c）**：文件内容为 "abcde"，打印什么？

```c
#include "csapp.h"

int main(int argc, char *argv[])
{
    int fd1, fd2, fd3;
    char c1, c2, c3;
    char *fname = argv[1];

    fd1 = Open(fname, O_RDONLY, 0);
    fd2 = Open(fname, O_RDONLY, 0);
    fd3 = Open(fname, O_RDONLY, 0);
    Dup2(fd2, fd3);
    Read(fd1, &c1, 1);
    Read(fd2, &c2, 1);
    Read(fd3, &c3, 1);
    printf("c1 = %c, c2 = %c, c3 = %c\n", c1, c2, c3);
    return 0;
}
```

逐行推：

| 时刻 | 描述符表（3 号格起） | 各表项位置 | 本次读出 |
| --- | --- | --- | --- |
| 三次 `Open` 之后 | fd1→表项 A，fd2→表项 B，fd3→表项 C | 0 / 0 / 0 | — |
| `Dup2(fd2, fd3)` | fd1→A，fd2→B，fd3→**B**（C 被关掉） | 0 / 0 | — |
| `Read(fd1, &c1, 1)` | 不变 | A：0→1 | `c1 = a` |
| `Read(fd2, &c2, 1)` | 不变 | B：0→1 | `c2 = a` |
| `Read(fd3, &c3, 1)` | 不变 | B：1→2 | `c3 = b` |

**答案：`c1 = a, c2 = a, c3 = b`。** 课堂逐字稿里老师说得同样直白：前两个都是 A，第三个是 B。

三次 `Open` 分别建立 A、B、C 三个表项。它们在 v-node 层指向同一个文件，但 A 和 B 都从位置 0 开始，所以前两次都读到 `a`。

![课件 p29：两个描述符通过两个打开文件表表项共享同一个磁盘文件](../图片/IO_08_两次open共享文件.png)

**第三次为什么是 `b`？**

`Dup2(fd2, fd3)` 让 `fd3` 放弃 C，改为指向 B。C 的引用数降为 0，B 的引用数变成 2。

当 `fd2` 读走 `a` 时，B 的位置已经变成 1。`fd3` 看到的也是这个位置，因此接着读到 `b`。

![课件 p32：`dup2(4,1)` 前后——把描述符表第 1 格改成指向第 4 格原来那个表项](../图片/IO_11_dup2重定向描述符表.png)

**作业里如何检查命令行参数？** 这段演示直接使用 `argv[1]`。运行 `./ffiles1 abcde` 时，参数如下。

| 变量 | 值 | 含义 |
| --- | --- | --- |
| `argc` | 2 | 包括程序名在内的参数个数 |
| `argv[0]` | `"./ffiles1"` | 程序名 |
| `argv[1]` | `"abcde"` | 文件名 |
| `argv[argc]` | `NULL` | 参数数组的结束标记 |

若只运行 `./ffiles1`，`argc` 就是 1，`argv[1]` 为 `NULL`。因此要在打开文件之前先检查参数个数。

```c
if (argc < 2) {
    fprintf(stderr, "usage: %s <file>\n", argv[0]);
    exit(1);
}
```

> [!note]- 和第 3 章的联系
> shell 拆分命令行，调用 `execve` 时传入参数。内核把参数放进新进程的初始栈。`argv` 中每个有效参数都是字符串，需要数字时要显式转换，例如使用 `strtol`。

### 13.3 例二：fork 之后谁读第二个字节

**趣题 2（ffiles2.c）**：内容为 "abcde"，父进程 `getpid() & 0x1` 决定谁先睡，打印什么？

```c
#include "csapp.h"

int main(int argc, char *argv[])
{
    int fd1;
    int s = getpid() & 0x1;
    char c1, c2;
    char *fname = argv[1];

    fd1 = Open(fname, O_RDONLY, 0);
    Read(fd1, &c1, 1);
    if (fork()) { /* Parent */
        sleep(s);
        Read(fd1, &c2, 1);
        printf("Parent: c1 = %c, c2 = %c\n", c1, c2);
    } else { /* Child */
        sleep(1-s);
        Read(fd1, &c2, 1);
        printf("Child: c1 = %c, c2 = %c\n", c1, c2);
    }
    return 0;
}
```

**先看谁有机会先读。** `getpid() & 0x1` 取父进程 PID 的最低位。偶数得到 0，奇数得到 1。父进程睡 `s` 秒，子进程睡 `1-s` 秒。

这样安排通常会让其中一方先读，但 `sleep` 不保证调度顺序，连续运行时 PID 的奇偶也不一定交替。

**为什么两边的 `c1` 都是 `a`？** 第一条 `Read` 在 `fork` 前就执行了。父子各有一份局部变量副本，复制时里面已经是 `a`。

**为什么两个 `c2` 分别是 `b` 和 `c`？** 共享文件位置已经是 1。先读的一方取走 `b`，把位置推到 2。后读的一方只能取到 `c`。

![课件 p31：fork 之后子进程的描述符表是父进程的副本，每个引用计数加 1](../图片/IO_10_fork后共享refcnt.png)

| 父进程先读（`s = 0` 时较常见） | 子进程先读（`s = 1` 时较常见） |
| --- | --- |
| `Parent: c1 = a, c2 = b` | `Parent: c1 = a, c2 = c` |
| `Child: c1 = a, c2 = c` | `Child: c1 = a, c2 = b` |

对照练习 10.3，那里用 `Wait(NULL)` 等待子进程结束，能保证父进程后读。这里要按两种实际读取顺序分别推演。打印顺序还可能受调度和缓冲影响。

**记住这一区别。** 局部变量 `c1` 有两份，打开文件表项中的位置只有一份。

### 13.4 例三：创建、截断、追加与覆盖写

**趣题 3（ffiles3.c）**：最终文件内容是什么？

```c
#include "csapp.h"

int main(int argc, char *argv[])
{
    int fd1, fd2, fd3;
    char *fname = argv[1];

    fd1 = Open(fname, O_CREAT|O_TRUNC|O_RDWR, S_IRUSR|S_IWUSR);
    Write(fd1, "pqrs", 4);
    fd3 = Open(fname, O_APPEND|O_WRONLY, 0);
    Write(fd3, "jklmn", 5);
    fd2 = dup(fd1);  /* Allocates descriptor */
    Write(fd2, "wxyz", 4);
    Write(fd3, "ef", 2);
    return 0;
}
```

逐行推：

| 步骤 | 文件内容 | fd1 位置 | fd3 位置 | 说明 |
| --- | --- | --- | --- | --- |
| `Open(O_CREAT、O_TRUNC、O_RDWR)` | （空，原内容已被清掉） | 0 | — | 不存在就建，存在就清零 |
| `Write(fd1,"pqrs")` | `pqrs` | 4 | — | 写到哪，位置推到哪 |
| `Open(O_APPEND、O_WRONLY)` → fd3 | `pqrs` | 4 | 0 | 新表项，位置从 0 起 |
| `Write(fd3,"jklmn")` | `pqrsjklmn` | 4 | 9 | append 先跳到末尾再写 |
| `fd2 = dup(fd1)` | 同上 | 4 | 9 | fd2 与 fd1 共用位置 4 |
| `Write(fd2,"wxyz")` | `pqrswxyzn` | 8 | 9 | 从 4 开始**覆盖**了 `jklm` |
| `Write(fd3,"ef")` | `pqrswxyznef` | 8 | 11 | 又跳到末尾追加 |

**答案：`pqrswxyznef`。**

三个标志各管一段，别混：

- **`O_CREAT`**：文件不存在时创建它。只在"新建"时生效，已有文件时不起作用（要配合 `O_EXCL` 才能在已存在时报错）。
- **`O_TRUNC`** 在以可写方式成功打开已有普通文件时就将长度清零。即使马上 `close`，原内容也已清空。
- **`O_APPEND`** 在每次写入前定位到文件末尾。本题 `fd3` 打开时位置为 0，首次写入前跳到偏移 4，写完 5 字节后才到 9。

新建文件时，第三个参数 `S_IRUSR|S_IWUSR` 请求所有者读写权限，再由 `umask` 屏蔽相应位。文件已存在时，这个参数不改变原权限。

**最后为什么还留着 `n`？**

1. `fd1` 是 3，`fd3` 是 4。`dup(fd1)` 获得当前最小空位 5，赋给 `fd2`。它与 `fd1` 共享位置 4。
2. `fd2` 写入 `wxyz`，覆盖偏移 4 到 7 的 `jklm`。偏移 8 的 `n` 没被碰到，此时内容为 `pqrswxyzn`。
3. `fd3` 再追加 `ef`，最终得到 `pqrswxyznef`。多进程追加见 [[#13.6 多进程写同一个文件]]。

（课堂上把这一行写成了 `Dup2(fd1, fd2)`、内容用大写的 `PQRS`/`JKLMN`/`WXYZ`/`EF`，两者结构完全一致，答案 `PQRSWXYZNEF`。）

### 13.5 归纳：四种情况一张表

| 场景 | 描述符表 | 打开文件表项 | 文件位置 |
| --- | --- | --- | --- |
| 同一文件 `open` 两次 | 两个独立格 | **两个** | 各自独立 |
| `dup` / `dup2` | 两个格 | **同一个**（引用计数 +1） | **共享** |
| `fork` | 子进程复制整张表 | 指向同样的表项（计数 +1） | **共享** |
| `execve` | 表被保留 | 不变 | **共享**（除非该 fd 设了 `FD_CLOEXEC`） |

一句话：**位置跟着表项走，表项跟着"谁 open 的"走；`fd` 的数值相同不代表位置相同，只有落到同一个表项上才共享。**

`open` 新建表项，`dup` 和 `fork` 增加引用，`execve` 保留未设置关闭标志的描述符。

### 13.6 多进程写同一个文件

这个问题是从例三的覆盖写引出来的：两个人同时往一个文件里写，会怎样？

- **各自 `open`**：两个表项、两个位置，都从 0 开始，谁后写谁覆盖前面的。这就是"内容莫名其妙少了"的来源。
- **`fork` 出来的父子、或者 `dup` 出来的两个描述符**：共享一份位置，写是接续的，不会互相覆盖，但顺序取决于调度，交错位置不可控。
- **`O_APPEND`**：即使各自打开，每次写前都原子地定位到末尾，于是变成"各自接在尾巴上写"，不会覆盖。
- **需要整段互斥**时，可以让各写入方遵守同一套文件锁规则，如 `fcntl` 记录锁或 `flock`。

例如一条日志分两次 `write` 写入时间和正文。即使使用 `O_APPEND`，其他进程仍可能在两次调用中间插入内容。若要保持整条日志连续，可以让锁覆盖这两次写入。

### 13.7 两个可以借用的类比

**类比一，复制指针。** `int *p = q;` 把地址复制给 `p`，两个指针仍指向同一块内存。

对应到例二，`fork` 复制描述符表，父子仍指向同一个内核表项。普通变量 `c1` 则各自保留一份值。

**类比二，复制数组。** 把描述符表想成存放指针的数组，fd 就是下标。

- `dup2(a, b)` 类似于 `tbl[b] = tbl[a]`，还要处理旧引用和引用计数。
- `fork` 类似于复制整张数组。两张表里的对应指针仍然指向原来的内核对象。

两个类比合起来就够推所有这类题了：先画数组，再画指针指向的几个框，最后看哪几格落在同一个框上。

---

## 14. 小结与家庭作业

**复习时，试着回答开头的三个问题。**

1. **程序怎样找到文件？** `open` 解析路径，返回最小的空闲 fd。读写时由 fd 找到打开文件表项，再找到文件。
2. **一次读不够怎么办？** 看实际返回值，按已读字节数推进缓冲区。需要读满指定长度时，可以用 `rio_readn`，并检查是否提前遇到 EOF。

3. **多个进程从哪里接着读？** 看是否共享打开文件表项。两次 `open` 各自计数，`fork` 继承的描述符共享位置，`dup2` 可以改变指向。

选接口时，普通文件和终端优先考虑标准 I/O，网络读写可用 RIO，重定向和元数据查询用 Unix I/O。

> [!note]- 延伸阅读（课件 p47）
> - Stevens & Rago，*Advanced Programming in the Unix Environment*，第 2 版，Addison Wesley，2005。
> - Kerrisk，*The Linux Programming Interface*，No Starch Press，2010。

家庭作业（教材 10.6–10.10）：

- \* 10.6：依次打开 `foo.txt` 和 `bar.txt`，关闭后者，再打开 `baz.txt`。推算 `fd2`。
  - 若最初只有 0、1、2 被占用，前两次得到 3、4。释放 4 后，下一次打开复用 4，输出 `fd2 = 4`。
- \* 10.7：修改图 10-5 的 cpfile，用 RIO 函数从标准输入复制到标准输出，一次 MAXBUF 字节；
- \*\* 10.8：写 statcheck 的版本 `fstatcheck`，从命令行取得描述符数字而不是文件名；
- \*\* 10.9：解释 `fstatcheck 3 < foo.txt` 为什么可能报“坏的文件描述符”。
  - 提示：shell 在 `fork` 和 `execve` 之间用 `dup2(3, STDIN_FILENO)` 重定向后，通常会关掉多余的 3。程序应从 0 读取。
- \*\* 10.10：修改 cpfile 支持可选命令行参数 `infile`，两种情况下都复用原来的复制循环（只允许插入代码，不允许改已存在代码）。
