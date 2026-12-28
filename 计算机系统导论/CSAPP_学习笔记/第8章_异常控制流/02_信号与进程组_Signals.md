# 第八章 异常控制流（ECF）：信号与非本地跳转（8.5–8.6）

![[计算机系统导论/CSAPP_学习笔记/第8章_异常控制流/figure/02_信号与进程组_Signals-导图.canvas|720]]

> 依据：Bryant & O'Hallaron《深入理解计算机系统》第 3 版第 8 章；CMU 15-213 第 14–15 讲课件。课堂讲解与课件内容已融入正文。
> 环境假设：Linux x86-64 系统。
> 📌 配套实验：[[实验8_迷你Shell_msh|实验课：迷你 Shell msh（SIGALRM/SIGCHLD/SIGINT 实战）]]

***

## 目录

- [[#0. 从上一讲到本讲：ECF 的层次]]
- [[#1. 外壳（Shell）与进程层次（15 讲热身）]]
- [[#2. 信号基础（8.5.1）]]
- [[#3. 发送信号（8.5.2）]]
- [[#4. 接收信号（8.5.3）]]
- [[#5. 阻塞与解除阻塞信号（8.5.4）]]
- [[#6. 编写安全信号处理程序（8.5.5）]]
- [[#7. 同步流以避免竞态（8.5.6）]]
- [[#8. 显式等待信号（8.5.7）]]
- [[#9. 非本地跳转（8.6）]]
- [[#10. 本节重点]]
- [[#附：本笔记涉及的命令与函数速查]]

***

## 0. 从上一讲到本讲：ECF 的层次

上一讲（第 14 讲）讲了**异常**（硬件与 OS 内核之间）和**进程控制**（fork/execve/waitpid）。本讲沿着 ECF 层次往上走：

| 层次         | ECF 形式                    | 实现者     | 本讲     |
| ---------- | ------------------------- | ------- | ------ |
| 硬件层        | 异常（中断、陷阱、故障、终止）           | 硬件 + OS | 上一讲    |
| 操作系统层      | 进程上下文切换                   | 内核      | 上一讲    |
| 应用层（OS 接口） | **信号（signal）**            | OS 软件   | **本讲** |
| 应用层（最高）    | **非本地跳转（setjmp/longjmp）** | C 运行库   | **本讲** |

**直观理解**：老师把信号比作"**进程间的小纸条**"：内核（或别的进程）给某个进程递一张小纸条（一个小整数），告诉它"出事了"——比如你按了 Ctrl-C、子进程死了、除零了。收到纸条的进程可以选择不理、去死，或者跳到自己写好的处理函数里干点事。

***

## 1. 外壳（Shell）与进程层次（15 讲热身）

### 1.1 Linux 进程层次结构

![课件 p4：Linux 进程层次结构](../图片/SIG_01_进程层次结构.jpg)

Linux 系统启动后，进程按"祖孙"关系组成一棵树：

- **[0] 号进程**：系统启动时最先运行的进程（调度进程，PID=0，是所有进程的祖先）。0 号进程是最基础的进程，整个操作系统最先启动的就是它。
- **init 进程（PID 1）**：由 0 号创建，是所有其他进程的"老祖宗"；**永不终止**，负责收养孤儿进程（见第 8 章进程部分"回收子进程"）。
- 从 init 繁衍出两类进程：
  - **守护进程（daemon）**：后台常驻、提供服务的进程，如 `httpd`（Web 服务器）。
  - **登录外壳（login shell）**：用户登录后启动的命令解释器。
- 外壳再创建**子进程**、**孙进程**——你每敲一条命令，shell 就 fork 一个子进程去执行它（详见 1.2）。

**守护进程名字的规律**：很多守护进程名字以字母 `d` 结尾（daemon 的 d）：`httpd`（HTTP 服务）、`sshd`（远程登录服务）等。Windows 上叫"服务"（Service），Unix 上叫"守护进程/精灵进程"。

另外，`ps`/`top` 命令可以查看进程；`pstree` 命令可以把进程树画出来（课件 p4 也提示了）。

### 1.2 外壳程序（shell）

**外壳（shell）**：一种**应用程序**，代表用户运行其他程序——它本身不是内核，而是一个普通进程，靠 fork + execve + waitpid 实现"读命令 → 执行命令"的循环。

**常见 shell 及历史**：

| 外壳 | 说明 |
| --- | --- |
| sh | 最初的 Unix 外壳，Stephen Bourne 于 1977 年在 AT&T 贝尔实验室发明 |
| csh / tcsh | BSD Unix 的 C 外壳，命令风格像 C 代码（tcsh 是 csh 的增强版） |
| bash | "Bourne-Again" 外壳，sh 的增强版，**Linux 默认外壳** |

**shell 提示符**：提示符 `#` 表示当前是 **root（超级用户）**：权限最大，"可以破坏自己"；普通用户的提示符通常是美元符号，只能操作自己的数据和文件。Linux 是多用户系统，每个人登录都创建一个登录外壳进程，谁也不能乱动别人的文件。

**shell 的主循环（读/求值循环）**：

```c
/* shellex.c 主循环 */
int main()
{
    char cmdline[MAXLINE]; /* 命令行 */
    while (1) {
        /* 读取 */
        printf("> ");
        Fgets(cmdline, MAXLINE, stdin);
        if (feof(stdin))
            exit(0);
        /* 求值 */
        eval(cmdline);
    }
}
```

执行过程是一系列"读取 → 求值"步骤：打印提示符 → 从键盘读一行命令 → 解析并执行。

**eval 函数（怎么执行一条命令）**：

```c
/* shellex.c eval */
void eval(char *cmdline)
{
    char *argv[MAXARGS]; /* 供 execve() 使用的参数列表 */
    char buf[MAXLINE];   /* 存放修改后的命令行 */
    int bg;              /* 作业应在后台还是前台运行？ */
    pid_t pid;           /* 进程 ID */
    strcpy(buf, cmdline);
    bg = parseline(buf, argv);
    if (argv[0] == NULL)
        return;                     /* 忽略空行 */
    if (!builtin_command(argv)) {   /* 不是内置命令（如 quit） */
        if ((pid = Fork()) == 0) {  /* 子进程运行用户作业 */
            if (execve(argv[0], argv, environ) < 0) {
                printf("%s：找不到命令。\n", argv[0]);
                exit(0);
            }
        }
        /* 父进程等待前台作业终止 */
        if (!bg) {
            int status;
            if (waitpid(pid, &status, 0) < 0)
                unix_error("waitfg：waitpid 错误");
        }
        else
            printf("%d %s", pid, cmdline);
    }
    return;
}
```

要点：

- **parseline** 把一行命令按**空格切分**成 `argv[]` 数组：`argv[0]` 是命令名，后面是参数；若最后参数是 `&` 则返回 1（**后台执行**，shell 不等它），否则返回 0（**前台执行**，shell 等它结束）。
- **builtin_command** 判断是不是内置命令（本示例 shell 只有 quit；真实 shell 还有 pwd、jobs、fg 等）。
- 不是内置命令 → **fork 子进程 → 子进程 execve 运行用户程序**；前台作业父进程 waitpid 等它结束并善后，后台作业只打印 PID 就继续。

**直观理解：shell 命令的"分身"逻辑**。你在 shell 里敲的任何命令，其实都是 shell **fork 一个子进程再去 exec** 那个程序执行的，shell 自己只负责等你执行完（前台）或记下 PID（后台）。**前台 vs 后台**：前台程序占着终端，不能再敲命令，Ctrl-C 可直接终止它；后台程序（命令末尾加 `&`）不占终端，只能 `kill` 发信号。两者在代码里的差别只有一行：前台作业父进程 `waitpid` 等它结束，后台作业直接打印 PID 继续下一轮读命令——而这正是后面 SIGCHLD 的伏笔：前台作业已被 wait 回收，后台作业没人收尸，只能靠 SIGCHLD 信号通知 shell 补回收。

### 1.3 简单外壳示例的问题：后台作业变成僵尸

我们的示例 shell 能正确等待并回收**前台**作业，但**后台**作业呢？

- 后台作业终止时会变成**僵尸进程**；
- 永远不会被回收，因为 shell（通常）不会终止；
- 会造成资源泄漏，可能耗尽内核内存（进程表项、PID）。

**ECF 来救场！** 解决办法：**异常控制流**——当后台进程完成时，内核会**中断常规处理**来提醒 shell。在 Unix 中，这种提醒机制称为**信号（signal）**。这正是本讲的主角。

***

## 2. 信号基础（8.5.1）

### 2.1 什么是信号

**信号（signal）**：一条**小消息**，用于通知进程系统中发生了某类事件。

- **类似异常和中断**：异常是硬件 → 内核的通知，信号是内核（或进程）→ 进程的通知，都是"控制流突变"。
- **由内核发送**（有时应另一个进程的请求）。
- **信号类型由小整数 ID（1–30）标识**；信号中只包含它的 ID 和"已到达"这一事实，**不携带数据**。

**直观理解：信号就是个小整数标签**。信号本质上就是一个 1–30 的小整数。操作系统里很多东西都用整数表示：进程 ID 是整数、文件描述符是整数、信号也是整数。信号很"轻"——它不像消息队列那样能传内容，它只告诉你"某种事件发生了"，具体怎么办由你（或默认动作）决定。

### 2.2 常用信号表

信号名由 **SIG + 英文缩写** 组成。下表在课件 p10 的基础上补充英文助记，编号以 Linux x86-64 为例。

| 编号 | 名称 | 英文助记 | 默认动作 | 记忆方式 |
| --- | --- | --- | --- | --- |
| 2 | SIGINT | Interrupt | 终止 | Ctrl-C，终端中断 |
| 20 | SIGTSTP | Terminal Stop | 停止 | Ctrl-Z，终端请求停止 |
| 19 | SIGSTOP | Stop | 停止 | 强制停止 |
| 18 | SIGCONT | Continue | 继续 | 恢复已停止的进程 |
| 9 | SIGKILL | Kill | 终止 | 强制终止 |
| 15 | SIGTERM | Terminate | 终止 | 请求终止 |
| 17 | SIGCHLD | Child | 忽略 | 子进程停止、继续或终止 |
| 14 | SIGALRM | Alarm | 终止 | 闹钟到期 |
| 11 | SIGSEGV | Segmentation Violation | 终止 | 段错误，非法内存访问 |
| 8 | SIGFPE | Floating-Point Exception | 终止 | 算术异常，包括整数除零 |
| 4 | SIGILL | Illegal Instruction | 终止 | 非法指令 |

**SIGKILL 和 SIGSTOP** 都不能被捕获、忽略或阻塞。记住 Kill（强制终止）和 Stop（强制停止）。

**代码里为什么写 SIGINT 而不是数字**：`SIGINT` 是 `<signal.h>` 里的宏 `#define SIGINT 2`，本质就是整数 2，写 `signal(SIGINT, handler)` 和 `signal(2, handler)` 完全等价。用名字的好处：① **可读**——一看就知道是"键盘中断（Ctrl-C）"；② **可移植**——不同 Unix 系统上同一信号名的编号可能不同，但名字永远一样。信号名规律：`SIG` + 事件缩写，如 INT=interrupt、SEGV=段违规、ALRM=定时器、CHLD=子进程。

**两个"你管不了"的信号**：**SIGKILL（9）** 和 **SIGSTOP（19）** 不能被忽略、不能被捕获——SIGKILL 是"你必须死"，SIGSTOP 是"你必须停"。如果程序能忽略所有信号就无人能管它了，操作系统必须保留"最后手段"。**SIGTERM（15）vs SIGKILL（9）**：SIGTERM 是"礼貌地请你去死"，可被捕获做清理再退出（服务器优雅停机常用）；SIGKILL 是"强行弄死"，毫无反抗机会。默认动作都是终止，区别只在能不能被捕获/忽略。

**SIGCHLD（17）**：子进程终止或停止时内核自动发给父进程；父进程若忽略它，子进程没人收尸 → 僵尸，这正是上一讲"僵尸进程"与本讲的衔接。**停止 ≠ 终止**：SIGTSTP/SIGSTOP 是"暂停"（进程还在内存，可被 SIGCONT 继续）；SIGINT/SIGTERM/SIGKILL 是"终止"。Ctrl-C 是终止，Ctrl-Z 是挂起。

***

## 3. 发送信号（8.5.2）

### 3.1 发送信号的概念

**发送（递送）信号**：内核通过更新目标进程上下文中的某些状态，向目标进程发送信号。

内核因以下两种原因之一发送信号：

1. **内核检测到系统事件**：如除零（SIGFPE）、子进程终止（SIGCHLD）、非法内存引用（SIGSEGV）。
2. **另一进程调用了 `kill` 系统调用**，显式请求内核向目标进程发送信号。

**直观理解：kill 不是"杀死"，是"发信号"**。`kill` 这个名字有误导性——它其实是"**请内核帮我给某进程发一个信号**"。发 9 号（SIGKILL）才会"杀死"，发别的号（如 2 号 SIGINT）可能只是通知。信号都是**内核发的**，kill 只是"告诉内核去发"。

同样地，`signal()` 这个名字也有误导——它**并不"发"任何信号**，只是"登记一下：以后收到 signum 时改成这个动作"。这两个 API 都是早期 Unix 随手起的名，跟实际行为对不上，别被字面意思骗了。

### 3.2 进程组（发送信号的目标）

![课件 p15：发送信号——进程组](../图片/SIG_03_进程组结构.jpg)

每个进程恰好属于一个**进程组（process group）**。PID 标识进程本身，PGID 标识它所属的组。读图时，**连线表示谁创建了谁，灰色方框表示哪些进程属于同一组**。图中 Shell 的 PID 和 PGID 都是 10，说明它是进程组 10 的**组长**。组长的 PID 等于本组的 PGID。

**既然子进程会继承父进程的 PGID，为什么 Shell 创建的三个作业都不在组 10 里？**

图中画的是 Shell 已经为各个作业分好组的情形。以左边的前台作业为例，按时间顺序看进程 20 的 PGID 就清楚了。

| 步骤 | 发生了什么 | 结果 |
| --- | --- | --- |
| ① 继承 | Shell 调用 `fork()`，创建进程 20 | 进程 20 有自己的 PID，但继承了 Shell 的 PGID，此时属于组 **10** |
| ② 建组 | Shell 调用 `setpgid(20, 20)`，为这个作业建立新组 | 进程 20 的 PGID 从 **10** 变成 **20**，它成为组长，父进程仍是 Shell |
| ③ 再继承 | 进程 20 又调用 `fork()`，创建进程 21 和 22 | 两个子进程继承父进程此时的 PGID，三个进程都在组 **20** |

同理，支持作业控制的 Shell 为图中两个后台作业分别建立了组 32 和组 40。三个作业的组长有同一个父进程，却各自属于不同的进程组。

```c
#include <unistd.h>

pid_t getpgrp(void);                 // 返回调用进程的 PGID
int setpgid(pid_t pid, pid_t pgid);  // 将指定进程的进程组 ID 设为 pgid
```

第②步也可以由子进程 20 在 `execve` 前调用 `setpgid(0, 0)` 完成。第一个 `0` 指调用进程自己，第二个 `0` 表示用目标进程的 PID 作为 PGID。因此，进程 20 执行这行代码就相当于执行 `setpgid(20, 20)`。

**终端怎么知道该把 Ctrl+C 发给哪一组？**

Shell 用 `setpgid` 给作业分组，再用 `tcsetpgrp` 把组 20 设为终端的**前台进程组**。此时按下 Ctrl+C，终端驱动程序会向进程 **20、21、22** 分别发送 `SIGINT`。Shell（组 10）和两个后台作业（组 32、40）都收不到这次信号。`SIGINT` 的默认动作是终止进程，进程也可以捕获或忽略它。

**进程组还可以包含哪些进程？**

- **兄弟进程**也可以同组。例如执行 `ls | grep foo | sort` 时，Shell 通常会把整条管道作为一个作业，将三个进程放入同一组。
- **多代进程**可以同组。例如 `./forks 17` 中的子进程若再创建子进程，且期间都没有换组，祖孙三代就会拥有相同的 PGID。
- **组长退出后**，其余成员仍保留原来的 PGID，直到最后一个成员离开，进程组才消失。

### 3.3 用 /bin/kill 程序发送信号

`/bin/kill` 程序可以向进程**或进程组**发送任意信号：

```bash
/bin/kill -9 24818     # 向进程 24818 发送 SIGKILL
/bin/kill -9 -24817    # 向进程组 24817 中的每个进程发送 SIGKILL（注意负号！）
```

课件 p16 示例（`./forks 16` 创建两个子进程后）：

```
linux> ./forks 16
Child1: pid=24818 pgrp=24817
Child2: pid=24819 pgrp=24817
linux> ps
  PID TTY      TIME CMD
24788 pts/2 00:00:00 tcsh
24818 pts/2 00:00:02 forks
24819 pts/2 00:00:02 forks
24820 pts/2 00:00:00 ps
linux> /bin/kill -9 -24817
linux> ps
  PID TTY      TIME CMD
24788 pts/2 00:00:00 tcsh
24823 pts/2 00:00:00 ps
```

**直观理解：负号 = 发给整个进程组**。`kill -9 -24817` 前面的负号是"**发给进程组**"的意思：把 9 号信号发给 pgid=24817 的所有进程（这里 24818 和 24819 两个子进程）。**不加负号**（`kill -9 24818`）就只杀那一个进程。命令里的 `-9` 是"9 号信号"的参数，`-24817` 前面那个 `-` 是"组"的标志，别混淆。

### 3.4 从键盘发送信号（Ctrl-C 与 Ctrl-Z）

![课件 p17：从键盘发送信号](../图片/Signal_04_键盘发送信号.png)

键入 **ctrl-c**（或 **ctrl-z**）会使内核向**前台进程组**中的每个作业发送信号：

- **ctrl-c → SIGINT**：默认动作是**终止**每个进程。
- **ctrl-z → SIGTSTP**：默认动作是**停止（挂起）** 每个进程。

**直观理解：Ctrl-C vs Ctrl-Z 完全不同**。Ctrl-C 是"终止"（进程结束，没了）；Ctrl-Z 是"暂停/挂起"（进程还在内存里，`fg`/`bg` 可让它继续）。Ctrl-Z 后进程状态显示为 **T（Stopped）**。一个要命，一个只是"挂小牌暂停"。

**ctrl-c 与 ctrl-z 示例（课件 p18）**：

```
bluefish> ./forks 17
Child: pid=28108 pgrp=28107
Parent: pid=28107 pgrp=28107
<键入 ctrl-z>
已挂起
bluefish> ps w
  PID TTY      STAT   TIME COMMAND
27699 pts/8    Ss     0:00 -tcsh
28107 pts/8    T      0:01 ./forks 17
28108 pts/8    T      0:01 ./forks 17
28109 pts/8    R+     0:00 ps w
bluefish> fg
./forks 17
<键入 ctrl-c>
bluefish> ps w
  PID TTY      STAT   TIME COMMAND
27699 pts/8    Ss     0:00 -tcsh
28110 pts/8    R+     0:00 ps w
```

**STAT（进程状态）图例（课件 p18）**：

| 字母 | 含义 |
| --- | --- |
| S | 睡眠中（sleeping，等待某事件） |
| T | 已停止（stopped，被 ctrl-z / SIGSTOP 挂起） |
| R | 运行中（running） |
| s（第二个字母） | 会话首进程（session leader，如登录外壳） |
| +（第二个字母） | 前台进程组（foreground） |

> 更多信息参见 `man ps`：`ps` 是 report process status，打印进程状态快照；`ps w` 显示完整命令行。

**作业控制与 fg/bg**：`fg` 是 shell 的**内置命令**（foreground，前台），把挂起的作业调回前台继续：① 用 `tcsetpgrp` 把该作业的进程组设为终端的前台进程组（这样 Ctrl-C/Ctrl-Z 才会发给它）；② 向该组发 **SIGCONT（18）** 恢复运行，然后 shell `wait` 等它结束。`bg` 只发 SIGCONT 让它在后台继续，不抢占终端。

**上面示例的完整流程**：`./forks 17` 里父 28107 与子 28108 同属前台进程组（两次打印的 pgrp 都是 28107）→ **Ctrl-Z** 向前台组发 SIGTSTP，父子一起挂起，STAT 都变成 T → `ps w` 看到两个 T、`ps w` 自己是 R+（R=运行中，+=前台组）、外壳 tcsh 是 Ss（s=会话首进程）→ **fg** 调回前台 + 发 SIGCONT，从 T 恢复 → **Ctrl-C** 向前台组发 SIGINT，**父子一起被终止**（不是只杀父进程）→ 再 `ps w` 两者已消失。**要点**：Ctrl-C/Ctrl-Z/kill 面向的都是**进程组**而非单个进程——一次按键（信号）就能管住整组进程。

### 3.5 用 kill 函数发送信号（C 程序内）

```c
#include <sys/types.h>
#include <signal.h>
int kill(pid_t pid, int sig);
// 返回：成功为 0，错误为 -1
```

课件 p19 示例 `fork12`：创建 N 个子进程死循环，父进程逐个 `kill(pid[i], SIGINT)` 终止它们，再 `wait` 回收：

```c
/* forks.c 中的 fork12 */
void fork12()
{
    pid_t pid[N];
    int i;
    int child_status;
    for (i = 0; i < N; i++)
        if ((pid[i] = fork()) == 0) {
            /* 子进程：无限循环 */
            while(1)
                ;
        }
    for (i = 0; i < N; i++) {
        printf("正在终止进程 %d\n", pid[i]);
        kill(pid[i], SIGINT);
    }
    for (i = 0; i < N; i++) {
        pid_t wpid = wait(&child_status);
        if (WIFEXITED(child_status))
            printf("Child %d terminated with exit status %d\n",
                   wpid, WEXITSTATUS(child_status));
        else
            printf("子进程 %d 异常终止\n", wpid);
    }
}
```

**三个循环分别做了什么？**

1. **创建**。父进程用 `fork()` 创建 N 个子进程，把它们的 PID 存入 `pid[]`。每个子进程进入 `while (1);` 空转。
2. **发送信号**。父进程用 `kill(pid[i], SIGINT)` 逐个发送信号。子进程按 `SIGINT` 的默认动作终止。
3. **回收**。每次 `wait(&child_status)` 回收一个子进程，返回它的 PID，并将终止状态写入 `child_status`。

本例中，子进程都因信号终止，`WIFEXITED(child_status)` 为假，所以程序打印 N 行“子进程 … 异常终止”。若要查信号编号，先用 `WIFSIGNALED` 确认，再用 `WTERMSIG` 读取。

**直观理解：死循环 + sleep 的 CPU 玄学**。上面子进程里的 `while(1);` 是纯空转——写死循环测试时，纯 `while(1);` 会让 CPU 占用率飙到 ~100%；只要在循环里加一句 `sleep(1)`（休息 1 秒），CPU 占用率立刻掉到 ~1%。所以写轮询/忙等代码时记得让进程"喘口气"，不要空转烧 CPU。

**kill 是函数也是命令**：在 C 里用是库函数/系统调用（`man 2 kill`，头文件 `signal.h`），在命令行里用是命令（`kill -9 pid`）。`man` 手册按 section 分类：2 = 系统调用、3 = 库函数、1 = 用户命令。

**代码里的 `WIFEXITED` / `WEXITSTATUS` 宏**：判断子进程是否正常退出、取出退出状态码，讲解见《第8章_异常控制流_进程ECF.md》第 4.5 节"waitpid 等待子进程"（waitpid1.c 那里有逐位拆解）。

***

## 4. 接收信号（8.5.3）

### 4.1 接收信号的含义与三种反应

**接收信号**：当内核强制目标进程以某种方式对信号的递送作出反应时，目标进程就"接收"了信号。

可能的反应方式：

1. **忽略信号**（不做任何事）。
2. **终止进程**（可选择转储 core——保存崩溃现场便于调试）。
3. **捕获信号**：通过执行称为**信号处理程序（signal handler）** 的用户级函数来处理。

![课件 p12：接收信号——三种反应](../图片/Signal_02_接收信号三种反应.png)

**直观理解：三大反应的"人生选择"**。收到信号你有三条路：①**不理它**（忽略）；②**去死**（终止，Windows 程序崩溃时问你"要不要把现场发给微软"就是在转储 core，方便调试定位 bug）；③**接住它，跑自己的处理函数**（捕获）。第三种就像硬件异常处理：主程序正跑着，信号一来，CPU 跳到处理程序，执行完再跳回主程序继续。

**信号处理程序与硬件异常处理程序的类比**（课件 p12 图）：

```
(1) 进程接收到信号
(2) 控制传递给信号处理程序     ← 类似响应异步中断而调用硬件异常处理程序
(3) 信号处理程序运行
(4) 信号处理程序返回到下一条指令
```

### 4.2 接收信号的过程（内核视角）

![课件 p20：接收信号——进程 A/B 上下文切换](../图片/SIG_04_接收信号时间轴.jpg)

假设内核正从异常处理程序返回，准备把控制权交给进程 p，内核执行如下逻辑（课件 p21）：

```
内核计算 pnb = pending & ~blocked
        即进程 p 的"待处理且未阻塞"的信号集合
如果 (pnb == 0)
    把控制权交给 p 逻辑流中的下一条指令
否则
    选择 pnb 中最低的非零位 k，强制进程 p 接收信号 k
    信号的接收会触发 p 的某种动作
    对 pnb 中所有非零位 k 重复此过程
把控制权交给 p 逻辑流中的下一条指令
```

> **直观理解**：内核在每个进程的"信箱"里维护两张表——**待处理表（pending）**：哪些信号来了还没处理；**阻塞表（blocked）**：哪些信号被禁止接收。每次要从内核返回用户态时，先算"来了又没被挡住的信号"（`pending & ~blocked`），有一个就强制进程接收一个（从编号最小的开始），直到没有才把控制权交回进程。

### 4.3 默认动作

每种信号类型都有一个预定义的**默认动作**，可能是以下之一：

- **进程终止**；
- **进程停止**，直到被 SIGCONT 信号重新启动；
- **进程忽略该信号**。

（默认动作表见 2.2 节的信号表。）

### 4.4 安装信号处理程序（signal 函数）

**signal 函数**修改接收信号 signum 时的默认动作：

```c
#include <signal.h>
handler_t *signal(int signum, handler_t *handler);
// 返回：之前的处理程序；出错返回 SIG_ERR（SIG_ERR 是信号库定义的错误标记，
// 表示安装失败，常见于传入的 signum 非法或 handler 参数无效）
```

`handler` 的不同取值：

| 取值 | 含义 |
| --- | --- |
| SIG_IGN | 忽略类型为 signum 的信号 |
| SIG_DFL | 收到类型为 signum 的信号时恢复默认动作 |
| 其他函数指针 | 用户级信号处理程序的地址，进程收到该信号时被调用 |

术语：

- **"安装"处理程序**：调用 signal 设置 handler 的过程。
- **"捕获"/"处理"信号**：执行处理程序的过程。
- 当处理程序执行其 `return` 语句时，控制权交回**被信号接收所中断的进程控制流中的那条指令**。

### 4.5 信号处理示例（sigint.c）

```c
/* sigint.c */
void sigint_handler(int sig) /* SIGINT 处理程序 */
{
    printf("你以为用 ctrl-c 就能停掉炸弹吗？\n");
    sleep(2);
    printf("好吧...");
    fflush(stdout);
    sleep(1);
    printf("好的。:-)\n");
    exit(0);
}
int main()
{
    /* 安装 SIGINT 处理程序 */
    if (signal(SIGINT, sigint_handler) == SIG_ERR)
        unix_error("signal 错误");
    /* 等待信号的接收 */
    pause();
    return 0;
}
```

**按下 Ctrl+C 后，程序怎么执行？**

1. `signal(SIGINT, sigint_handler)` 安装处理程序，随后 `main` 调用 `pause()` 挂起等待信号。
2. 按下 Ctrl+C，终端向前台进程组发送 `SIGINT`。本进程捕获该信号，转去执行 `sigint_handler`。
3. 处理程序打印三句话，调用 `exit(0)` 结束进程。因此**本例的 `pause()` 没有返回**。

如果把处理程序末尾的 `exit(0)` 改成 `return`，处理程序返回后，`pause()` 才会返回 `-1`，并置 `errno = EINTR`（等待被信号中断）。接着 `main` 执行 `return 0`，程序仍会退出。

> 本例用来演示信号捕获。`printf`、`fflush` 和 `exit` 都不是异步信号安全函数，安全写法见 §6.4。检查条件后再调用 `pause()` 可能错过信号，见 §8.2 的 `sigsuspend` 示例。

**信号处理程序作为并发流**

![课件 p25：信号处理程序作为并发流](../图片/Signal_06_处理程序作为并发流.png)

**图一有两个进程、三条逻辑流。** 左栏的主程序和中栏的 `handler` 都属于进程 A，共用同一个 PID 和地址空间。右栏是进程 B。时间从上往下走，黑色竖线表示相应的逻辑流正在占用 CPU。

按竖线的先后顺序读，得到 **A 的主程序 → B → A 的处理程序 → A 的主程序 → B**。处理程序在主程序开始之后、结束之前执行，两条逻辑流的执行时间段重叠，因此称为**并发**。

![课件 p26：并发流的另一视角](../图片/Signal_07_并发流另一视角.png)

**图二放大了其中的两次进程切换。**

1. **A → B**。信号递送给 A 时，A 正在执行 `main`。图中内核随后切换到 B，信号在 A 中处于待处理状态。
2. **B → A**。内核切回 A 时，A 接收该信号，先在用户态执行 `handler`。
3. **A 恢复主程序**。`handler` 返回后，内核恢复被中断的执行现场，A 从图中“下一”所指的指令继续执行 `main`。这一步始终在进程 A 内完成。

**嵌套信号处理程序**：处理程序可能被其他处理程序中断。

![课件 p27：嵌套信号处理程序](../图片/SIG_05_嵌套信号处理.jpg)

沿箭头读，执行顺序是 **主程序 → S → T → S → 主程序**。执行 S 时，进程又捕获了未被阻塞的信号 t，于是先执行 T。T 返回后，S 从被中断处继续执行。

***

## 5. 阻塞与解除阻塞信号（8.5.4）

### 5.1 待处理信号与阻塞信号（两个关键概念）

- **待处理（pending）**：信号**已发送但尚未被接收**，称为待处理。
- **阻塞（blocked）**：进程可以**阻塞某些信号的接收**——阻塞的信号可以被递送（到达进程），但**在解除阻塞之前不会被接收**。

**同类普通信号不排队。** 例如，阻塞 `SIGCHLD` 期间有三个子进程退出，`pending` 中对应的位仍然只有一个 1。解除阻塞后，处理程序可能只执行一次，因此要用 `wait` 的返回结果统计回收了几个子进程。

### 5.2 待处理/阻塞位向量

内核在每个进程的上下文中维护两个**位向量**：

![课件 p14：待处理信号与阻塞信号（位向量）](../图片/SIG_02_pending与blocked位向量.jpg)

- **pending**：表示待处理信号的集合。当类型 k 的信号被**递送**时，内核在 pending 中置位 k；当类型 k 的信号被**接收**时，内核清除 pending 中的位 k。
- **blocked**：表示被阻塞信号的集合。可以用 **sigprocmask 函数**设置和清除，也称为**信号掩码（signal mask）**。

`pending & ~blocked` 得到当前可以接收的信号集合。某一位只有在 `pending` 中为 1、在 `blocked` 中为 0 时，才会出现在结果中。

### 5.3 隐式阻塞与显式阻塞

**隐式阻塞**。默认情况下，执行 `SIGINT` 处理程序时，内核会暂时阻塞 `SIGINT`。期间再次到达的 `SIGINT` 可以成为待处理信号，其他未阻塞的信号仍可能引起嵌套。

**显式阻塞信号（课件 p29）**

假设进程已经阻塞了 `SIGCHLD`，现在想让一段代码执行时也不被 `SIGINT` 打断。用 `mask` 指定要临时阻塞的信号，用 `prev_mask` 备份原来的信号掩码。

```c
sigset_t mask, prev_mask;
Sigemptyset(&mask);                          // 清空 mask
Sigaddset(&mask, SIGINT);                    // 把 SIGINT 加入 mask
Sigprocmask(SIG_BLOCK, &mask, &prev_mask);   // 备份原掩码，再阻塞 SIGINT

/* 这段代码不会被 SIGINT 打断 */

Sigprocmask(SIG_SETMASK, &prev_mask, NULL);  // 恢复原掩码，无需再次备份
```

| 执行后 | `mask` | `prev_mask` | 内核中的 `blocked` |
| --- | --- | --- | --- |
| 初始状态 | 未初始化 | 未初始化 | {SIGCHLD} |
| `Sigemptyset` | ∅ | 未初始化 | {SIGCHLD} |
| `Sigaddset` | {SIGINT} | 未初始化 | {SIGCHLD} |
| `SIG_BLOCK` | {SIGINT} | {SIGCHLD} | **{SIGCHLD, SIGINT}** |
| `SIG_SETMASK` | {SIGINT} | {SIGCHLD} | **{SIGCHLD}** |

前两步只修改程序里的 `mask`。调用 **`sigprocmask(how, set, oldset)`** 才会按 `how` 修改 `blocked`。若 `oldset` 非空，就把修改前的掩码存到它指向的位置。

**为什么恢复时用 `SIG_SETMASK`？** 如果原先就阻塞了 `SIGINT`，再阻塞一次也只占一位。`SIG_UNBLOCK` 会直接删掉这一位，而 `SIG_SETMASK` 用备份替换整个掩码，能保留原有的阻塞。

***

## 6. 编写安全信号处理程序（8.5.5）

### 6.1 为什么处理程序危险

处理程序**与主程序并发执行，并共享相同的全局数据结构**——共享数据结构可能被破坏。本学期后面（第 12 章并发）会深入讨论并发问题；现在先给出几条**避免麻烦的准则**。

### 6.2 编写安全处理程序的准则（G0–G5）

| 准则  | 内容                                 | 解释                                                            |
| --- | ---------------------------------- | ------------------------------------------------------------- |
| G0  | 让处理程序**尽可能简单**                     | 例如只设置一个全局标志然后返回                                               |
| G1  | 处理程序中**只调用异步信号安全函数**               | printf、sprintf、malloc、exit 都是**不安全**的！                        |
| G2  | 进入处理程序时保存 `errno`，返回前恢复            | 避免处理程序中的函数调用覆盖主程序的错误信息                                        |
| G3  | 通过**临时阻塞所有信号**来保护对共享数据结构的访问        | 防止可能的破坏                                                       |
| G4  | 按教材约定，给主程序和处理程序共享的全局变量加 `volatile` | 要求编译器按程序中的访问读写变量，复合操作仍需保护                                     |
| G5  | 将全局标志声明为 **volatile sig_atomic_t** | flag 只被读取或写入（如 `flag = 1`，不要 `flag++`）；这样声明的标志不需要像其他全局变量那样被保护 |

### 6.3 异步信号安全

**异步信号安全**指函数可以安全地在信号处理程序中调用。可重入函数的各次调用能独立执行。有些函数则通过保证操作相对于信号处理是原子的来实现安全性。

例如，主程序调用 `printf` 更新输出缓冲区时被信号中断，处理程序再次调用 `printf`，可能破坏缓冲区的状态。`exit` 也会刷新标准 I/O 缓冲区并运行清理函数。

教材用 `write` 输出，用 `_exit` 终止进程。`write` 是异步信号安全函数，但一次调用仍可能只写出部分数据。

### 6.4 安全地生成格式化输出：SIO 库

使用来自 csapp.c 的**可重入 SIO（Safe I/O）库**：

```c
ssize_t sio_puts(char s[]);   /* 输出字符串 */
ssize_t sio_putl(long v);     /* 输出 long */
void sio_error(char s[]);     /* 输出消息并退出 */
```

教材的 SIO 库在局部数组中完成数字转换，再用 `write` 输出，避开标准 I/O 的共享缓冲区。

| SIO 函数 | 干什么 | 内部实现 | 替代谁 |
| --- | --- | --- | --- |
| `sio_puts(s)` | 原样输出字符串 | `write` + 自写 `sio_strlen` 数长度 | `printf("%s", s)` |
| `sio_putl(v)` | 输出一个 long 整数 | 手写 `sio_ltoa` 转十进制，再调 `sio_puts` | `printf("%ld", v)` |
| `sio_error(s)` | 输出消息并退出 | `sio_puts(s)` + `_exit(1)` | `perror` / `printf` + `exit` |

安全的 SIGINT 处理程序（sigintsafe.c）：

```c
void sigint_handler(int sig) /* 安全的 SIGINT 处理程序 */
{
    Sio_puts("你以为用 ctrl-c 就能停掉炸弹吗？\n");
    sleep(2);
    Sio_puts("好吧...");
    sleep(1);
    Sio_puts("好的。:-)\n");
    _exit(0);   /* 注意是 _exit（系统调用）而不是 exit（库函数）！ */
}
```

### 6.5 待处理信号不会排队（错误示范 fork14）

`fork14` 假定每次子进程退出都会单独触发一次处理程序。下面看这个假设为什么会出错。

```c
/* forks.c 中的 fork14 —— 有缺陷的版本 */
int ccount = 0;
void child_handler(int sig) {
    int olderrno = errno;
    pid_t pid;
    if ((pid = wait(NULL)) < 0)
        Sio_error("wait 错误");
    ccount--;
    Sio_puts("处理程序回收了子进程 ");
    Sio_putl((long)pid);
    Sio_puts(" \n");
    sleep(1);
    errno = olderrno;
}
void fork14() {
    pid_t pid[N];
    int i;
    ccount = N;
    Signal(SIGCHLD, child_handler);
    for (i = 0; i < N; i++) {
        if ((pid[i] = Fork()) == 0) {
            Sleep(1);
            exit(0); /* 子进程退出 */
        }
    }
    while (ccount > 0) /* Parent spins */
        ;
}
```

每次进入处理程序只调用一次 `wait`。若多个子进程退出时产生的 `SIGCHLD` 合并，部分子进程就可能一直没有被回收。此时 `ccount` 仍大于 0，父进程持续空转。下面这次运行只回收了两个子进程。

```
whaleshark> ./forks 14
处理程序回收了子进程 23240
处理程序回收了子进程 23241   （随后一直空转）
```

### 6.6 正确的信号处理（wait 循环，fork15）

每次调用 `wait` 可以回收一个**已经终止但尚未被回收的子进程**（僵尸进程）。`fork15` 在一次处理程序调用中循环执行 `wait`，每成功回收一个子进程就把 `ccount` 减 1。

```c
/* forks.c 中的 fork15 —— 正确版本 */
void child_handler2(int sig)
{
    int olderrno = errno;
    pid_t pid;
    while ((pid = wait(NULL)) > 0) {   /* 循环回收，直到没有子进程可回收 */
        ccount--;
        Sio_puts("处理程序回收了子进程 ");
        Sio_putl((long)pid);
        Sio_puts(" \n");
    }
    if (errno != ECHILD)               /* ECHILD：没有子进程了 */
        Sio_error("wait 错误");
    errno = olderrno;
}
```

```
whaleshark> ./forks 15
处理程序回收了子进程 23246
处理程序回收了子进程 23247
处理程序回收了子进程 23248
处理程序回收了子进程 23249
处理程序回收了子进程 23250
whaleshark>
```

> **注意 `wait` 会阻塞。** 本例中若还有子进程在运行，且暂时没有可回收的子进程，`wait` 会等到有子进程终止。全部回收后，它返回 −1，`errno` 为 `ECHILD`。若只想回收当前已终止的子进程，可循环调用 `waitpid(-1, NULL, WNOHANG)`，返回 0 表示仍有子进程，但当前没有可回收的。

### 6.7 可移植的信号处理（sigaction）

不同 Unix 版本中，`signal` 安装的处理程序是否持续有效、哪些系统调用会自动重启等行为可能不同。课本用 `sigaction` 明确指定处理规则。

**1. 怎么用 `sigaction`？**

```c
#include <signal.h>
int sigaction(int signum, const struct sigaction *act,
              struct sigaction *oldact);
```

调用 `sigaction(SIGINT, &action, &old_action)` 时，三个参数分别表示：

| 参数 | 本例传入 | 作用 |
| --- | --- | --- |
| `signum` | `SIGINT` | 指定要处理的信号 |
| `act` | `&action` | 从这里读取新配置并安装 |
| `oldact` | `&old_action` | 把原配置写到这里，不需要时可传 `NULL` |

`sigaction` 成功返回 0，出错返回 −1。

**2. 课本的 `Signal` 怎么包装它？**

```c
handler_t *Signal(int signum, handler_t *handler)
{
    struct sigaction action, old_action;
    action.sa_handler = handler;       /* 指定处理程序 */
    sigemptyset(&action.sa_mask);      /* 处理期间不额外阻塞其他信号 */
    action.sa_flags = SA_RESTART;      /* 自动重启部分被中断的系统调用 */

    if (sigaction(signum, &action, &old_action) < 0)
        unix_error("Signal 错误");
    return old_action.sa_handler;      /* 返回原来的处理程序 */
}
```

例如，调用 `Signal(SIGINT, sigint_handler)` 后，进程捕获 `SIGINT` 时会执行 `sigint_handler`。执行期间默认阻塞 `SIGINT` 本身，`sa_mask` 只指定额外阻塞的信号。

**3. `old_action` 没写赋值语句，为什么有值？**

和 §5.3 的 `prev_mask` 一样，`old_action` 通过地址传给函数。调用成功后，`sigaction` 已经把旧配置写进了这块内存。假设原来 `SIGINT` 采用默认动作，那么这次 `Signal` 返回的就是 `old_action.sa_handler` 中的 `SIG_DFL`。

***

## 7. 同步流以避免竞态（8.5.6）

### 7.1 有竞态的版本（procmask1.c）

```c
/* procmask1.c —— 有微妙同步错误的简单 shell */
int main(int argc, char **argv)
{
    int pid;
    sigset_t mask_all, prev_all;
    Sigfillset(&mask_all);
    Signal(SIGCHLD, handler);
    initjobs(); /* 初始化作业列表 */
    while (1) {
        if ((pid = Fork()) == 0) { /* 子进程 */
            Execve("/bin/date", argv, NULL);
        }
        Sigprocmask(SIG_BLOCK, &mask_all, &prev_all); /* 父进程 */
        addjob(pid); /* 把子进程加入作业列表 */
        Sigprocmask(SIG_SETMASK, &prev_all, NULL);
    }
    exit(0);
}
```

处理程序：

```c
/* procmask1.c 的 SIGCHLD 处理程序 */
void handler(int sig)
{
    int olderrno = errno;
    sigset_t mask_all, prev_all;
    pid_t pid;
    Sigfillset(&mask_all);
    while ((pid = waitpid(-1, NULL, 0)) > 0) { /* 回收子进程 */
        Sigprocmask(SIG_BLOCK, &mask_all, &prev_all);
        deletejob(pid); /* 从作业列表中删除子进程 */
        Sigprocmask(SIG_SETMASK, &prev_all, NULL);
    }
    if (errno != ECHILD)
        Sio_error("waitpid 错误");
    errno = olderrno;
}
```

**竞态发生在 `addjob` 和 `deletejob` 之间。** 如果子进程很快退出，父进程可能先在 `SIGCHLD` 处理程序里执行 `deletejob(pid)`，此时作业还没登记。随后主程序执行 `addjob(pid)`，作业表里便多出一个已经结束的作业。

### 7.2 无竞态的修正版（procmask2.c）

`Sigfillset(&mask_all)` 只是把所有信号加入集合。真正改变阻塞状态的是 `Sigprocmask`。

```c
/* procmask2.c —— 无竞态的修正版 shell */
int main(int argc, char **argv)
{
    int pid;
    sigset_t mask_all, mask_one, prev_one;
    Sigfillset(&mask_all);
    Sigemptyset(&mask_one);
    Sigaddset(&mask_one, SIGCHLD);
    Signal(SIGCHLD, handler);
    initjobs(); /* 初始化作业列表 */
    while (1) {
        Sigprocmask(SIG_BLOCK, &mask_one, &prev_one); /* 阻塞 SIGCHLD */
        if ((pid = Fork()) == 0) { /* 子进程 */
            Sigprocmask(SIG_SETMASK, &prev_one, NULL); /* 恢复 fork 前的信号掩码 */
            Execve("/bin/date", argv, NULL);
        }
        Sigprocmask(SIG_BLOCK, &mask_all, NULL); /* 父进程 */
        addjob(pid); /* 把子进程加入作业列表 */
        Sigprocmask(SIG_SETMASK, &prev_one, NULL); /* 恢复 fork 前的信号掩码 */
    }
    exit(0);
}
```

假设父进程原来的信号掩码为空（∅），子进程在父进程登记作业前就退出。下表只跟踪这一个作业。

| 执行步骤 | 父进程阻塞的信号 | 子进程阻塞的信号 | 父进程中的 `SIGCHLD` | 作业表 |
| --- | --- | --- | --- | --- |
| 用 `mask_one` 阻塞并保存原掩码 | SIGCHLD | — | 未到达 | 空 |
| `fork()`，子进程继承掩码 | SIGCHLD | SIGCHLD | 未到达 | 空 |
| 子进程在 `execve` 前恢复掩码 | SIGCHLD | ∅ | 未到达 | 空 |
| 子进程退出 | SIGCHLD | 已终止 | **待处理** | 空 |
| 父进程用 `mask_all` 扩大阻塞范围 | 全部可阻塞信号 | — | 待处理 | 空 |
| 父进程执行 `addjob(pid)` | 全部可阻塞信号 | — | 待处理 | **已登记** |
| 父进程恢复 `prev_one`，随后处理信号 | 恢复为 ∅，进入处理程序时自动阻塞 SIGCHLD | — | 已接收 | `deletejob` 删除该作业 |

**为什么分两次阻塞？**

- **第一次保证顺序**。在 `fork` 前阻塞 `SIGCHLD`，即使子进程先退出，处理程序也要等 `addjob` 完成后才能删除作业。
- **第二次保护作业表**。只在修改作业表期间阻塞所有可阻塞信号，防止其他信号处理程序同时访问这张表（§6.2，G3）。

父进程只需恢复一次，因为 `prev_one` 保存了第一次阻塞前的完整掩码。

***

## 8. 显式等待信号（8.5.7）

### 8.1 等待子进程结束的三种尝试

在 `waitforsignal.c` 中，父进程每轮创建一个子进程。`SIGCHLD` 处理程序回收子进程，把返回的 PID 写入全局变量 `pid`。主程序等待的条件是 **`pid` 变为非零**。

处理程序：

```c
/* waitforsignal.c 的处理程序 */
volatile sig_atomic_t pid;
void sigchld_handler(int s)
{
    int olderrno = errno;
    pid = Waitpid(-1, NULL, 0); /* main 正在等待非零 pid */
    errno = olderrno;
}
void sigint_handler(int s)
{
}
```

假设已安装处理程序，并在等待前正确初始化了 `pid`，比较下面三种写法。

| 等待方式 | 代码 | 问题 |
| --- | --- | --- |
| 忙等 | `while (!pid) ;` | 反复读 `pid`，白白占用 CPU |
| 挂起 | `while (!pid) pause();` | 检查后、挂起前若已处理完 `SIGCHLD`，就可能睡到下一个信号到来 |
| 定时检查 | `while (!pid) sleep(1);` | 若在检查后、睡眠前更新了 `pid`，可能多等近一秒 |

### 8.2 用 sigsuspend 等待信号

`sigsuspend` 把**临时替换信号掩码和挂起等待**合成一个原子操作。捕获信号并从处理程序返回后，系统自动恢复调用前的掩码，`sigsuspend` 返回 −1，`errno` 为 `EINTR`。

```c
#include <signal.h>
int sigsuspend(const sigset_t *mask);
// mask 指定等待期间使用的临时信号掩码
```

**正确用法（sigsuspend.c 主程序）**：

```c
int main(int argc, char **argv) {
    sigset_t mask, prev;
    Signal(SIGCHLD, sigchld_handler);
    Signal(SIGINT, sigint_handler);
    Sigemptyset(&mask);
    Sigaddset(&mask, SIGCHLD);
    while (1) {
        Sigprocmask(SIG_BLOCK, &mask, &prev); /* 阻塞 SIGCHLD */
        if (Fork() == 0) /* 子进程 */
            exit(0);
        /* 等待 SIGCHLD 被接收 */
        pid = 0;
        while (!pid)
            Sigsuspend(&prev);   /* 临时使用原掩码并挂起 */
        /* 退出等待循环后恢复本轮 fork 前的掩码 */
        Sigprocmask(SIG_SETMASK, &prev, NULL);
        /* 收到 SIGCHLD 后做一些工作 */
        printf(".");
    }
    exit(0);
}
```

**为什么不会错过 `SIGCHLD`？** 假设原掩码 `prev` 允许接收 `SIGCHLD`。

1. 父进程在 `fork` 前阻塞 `SIGCHLD`，因此即使子进程立即退出，信号也会先处于待处理状态，父进程可以安全地把 `pid` 置零并检查它。
2. `Sigsuspend(&prev)` 同时解除对 `SIGCHLD` 的阻塞并等待。已有待处理信号时可以立即处理，无需再等一次。
3. 处理程序返回后，系统恢复进入 `sigsuspend` 前的掩码，`SIGCHLD` 再次被阻塞。若唤醒进程的是 `SIGINT`，`pid` 仍为 0，循环会继续等待。

***

## 9. 非本地跳转（8.6）

### 9.1 setjmp / longjmp 是什么

**非本地跳转**允许程序从深层函数直接把控制转回先前保存的执行环境，跳过中间各层函数的正常返回过程。

```c
#include <setjmp.h>
int setjmp(jmp_buf j);           // 保存当前调用环境
void longjmp(jmp_buf j, int i);  // 恢复保存的环境，不返回到调用处
```

- `setjmp(j)` 把恢复执行所需的寄存器、栈指针和程序计数器等信息保存在 `j` 中，首次返回 **0**。
- `longjmp(j, i)` 恢复该环境，使原来的 `setjmp` 再次返回。返回值通常为 **`i`**，若 `i` 为 0，则返回 **1**。

### 9.2 setjmp/longjmp 示例：错误恢复

目标：从深度嵌套的函数**直接返回到最初的调用者**。

```c
/* setjmp/longjmp 示例 */
jmp_buf buf;
int error1 = 0;
int error2 = 1;
void foo(void), bar(void);

int main()
{
    switch(setjmp(buf)) {
    case 0:
        foo();
        break;
    case 1:
        printf("在 foo 中检测到 error1 条件\n");
        break;
    case 2:
        printf("在 bar 中检测到 error2 条件\n");
        break;
    default:
        printf("foo 中的未知错误条件\n");
    }
    exit(0);
}

/* 深度嵌套的函数 foo */
void foo(void)
{
    if (error1)
        longjmp(buf, 1);
    bar();
}
void bar(void)
{
    if (error2)
        longjmp(buf, 2);
}
```

第一次 `setjmp(buf)` 返回 0，进入 `case 0` 调用 `foo()`。由于 `error1 == 0`，程序继续调用 `bar()`。此时 `error2 == 1`，`bar` 执行 `longjmp(buf, 2)`，使 `main` 中的 `setjmp` 再次返回 **2**，于是执行 `case 2`。

注意示例的输出字符串写的是 `foo`，实际检测 `error2` 的函数是 `bar`。

### 9.3 非本地跳转的限制（栈纪律）

**只能长跳转到"已被调用但尚未完成的函数"的环境**——longjmp 必须在栈纪律内工作。

![课件 p52：非本地跳转的限制](../图片/Signal_09_长跳转限制.png)

```c
jmp_buf env;
P1() {
    if (setjmp(env)) {
        /* 长跳转到此处 */
    } else {
        P2();
    }
}
P2() { ... P2(); ... P3(); }
P3() {
    longjmp(env, 1);
}
```

- longjmp **之前**：栈帧是 P1 → P2 → P2 → P2 → P3（P3 调用了 longjmp）。
- longjmp **之后**：只剩 P1 栈帧（P2、P3 的栈帧被"抛弃"），控制回到 P1 的 setjmp 处。

![课件 p53：长跳转的限制（续）](../图片/Signal_10_长跳转限制续.png)

**反例（不允许）**：

```c
jmp_buf env;
P1() { P2(); P3(); }
P2() {
    if (setjmp(env)) {
        /* 长跳转到此处 */
    }
}
P3() { longjmp(env, 1); }   /* 此时 P2 已经返回，env 里的环境失效！ */
```

图中 `env` 保存了 `P2` 的环境。等 `P3` 调用 `longjmp` 时，`P2` 已经返回，图中用 × 标出了失效的环境。跳回这个环境会导致未定义行为。

### 9.4 信号版本：sigsetjmp / siglongjmp + 综合应用 restart.c

从信号处理程序跳回主程序时，若还要恢复原来的信号掩码，可用 `sigsetjmp` 和 `siglongjmp`。

```c
#include <setjmp.h>
int sigsetjmp(sigjmp_buf j, int savesigs);   // savesigs 非 0 时保存信号掩码
void siglongjmp(sigjmp_buf j, int i);
```

**综合应用：一个程序在按下 ctrl-c 时自我重启**（课件 p54）：

```c
/* restart.c */
#include "csapp.h"
sigjmp_buf buf;

void handler(int sig)
{
    siglongjmp(buf, 1);
}

int main()
{
    if (!sigsetjmp(buf, 1)) {
        Signal(SIGINT, handler);
        Sio_puts("开始\n");
    }
    else
        Sio_puts("重启\n");
    while(1) {
        Sleep(1);
        Sio_puts("处理中...\n");
    }
    exit(0); /* 控制永远不会到达这里 */
}
```

![课件 p54：restart 程序运行效果](../图片/Signal_11_restart自我重启.png)

运行效果：

```
greatwhite> ./restart
开始
处理中...
处理中...
处理中...
重启      ← 按下 Ctrl+C，处理程序跳回 sigsetjmp 保存的位置
处理中...
处理中...
重启      ← 再按 ctrl-c，再次重启
处理中...
处理中...
处理中...
```

**为什么可以反复按 Ctrl+C？** `sigsetjmp(buf, 1)` 在首次返回 0 时已保存原信号掩码。执行处理程序时，`SIGINT` 默认被阻塞。`siglongjmp(buf, 1)` 跳回 `main` 并恢复原掩码，使 `sigsetjmp` 返回 1。程序打印“重启”，重新进入循环，也能再次接收 `SIGINT`。

***

## 10. 本节重点

- **信号的发送与接收**。内核可因异常或终端输入产生信号，进程也可通过 `kill` 请求发送。Ctrl+C 和 Ctrl+Z 分别向前台进程组发送 `SIGINT` 和 `SIGTSTP`。
- **处理方式**。进程可采用默认动作、忽略信号或捕获信号。默认动作取决于信号类型。`SIGKILL` 和 `SIGSTOP` 不能捕获、阻塞或忽略。
- **位向量**。`pending & ~blocked` 表示当前可以接收的信号。普通信号同类待处理位只有一位，无法记录发生次数。
- **安全处理程序**。复习 §6.2 的六条准则 G0–G5，尤其注意保存和恢复 `errno`、保护共享数据，以及使用异步信号安全函数。
- **回收子进程**。终止后尚未被回收的子进程通常会成为僵尸进程。一次 `SIGCHLD` 可能对应多个子进程退出，要循环回收。教材的 `wait` 可能阻塞，`waitpid` 配合 `WNOHANG` 可避免等待仍在运行的子进程。
- **两处竞态**。登记作业时，在 `fork` 前阻塞 `SIGCHLD`，在 `addjob` 后恢复掩码。等待子进程时，先阻塞信号再检查条件，用 `sigsuspend` 原子地换掩码并挂起。
- **非本地跳转**。`longjmp` 只能回到仍有效的调用环境。`restart.c` 用 `sigsetjmp(buf, 1)` 保存信号掩码，跳回时一并恢复。

***

## 附：本笔记涉及的命令与函数速查

| 命令 / 函数 | 作用 |
| --- | --- |
| `kill -9 PID` / `kill -9 -PGID` | 向进程 / 进程组发送 9 号信号（负号=进程组） |
| `kill(pid, sig)` | C 函数：请求内核给进程发信号 |
| `signal(signum, handler)` | 安装信号处理程序（SIG_IGN / SIG_DFL / 函数指针） |
| `sigaction` / `Signal` | 可移植的信号处理安装（csapp 包装） |
| `sigprocmask(how, set, oldset)` | 设置/清除信号掩码（SIG_BLOCK / SIG_UNBLOCK / SIG_SETMASK） |
| `sigemptyset` / `sigfillset` / `sigaddset` / `sigdelset` | 操作信号集合 |
| `sigsuspend(mask)` | 原子地换掩码并挂起，等待信号 |
| `pause()` | 挂起等待信号，捕获信号并从处理程序返回后，返回 −1，`errno` 为 `EINTR` |
| `getpgrp()` / `setpgid(pid, pgid)` | 获取 / 改变进程组 ID |
| `setjmp(j)` / `longjmp(j, i)` | 非本地跳转（普通版） |
| `sigsetjmp(j, s)` / `siglongjmp(j, i)` | 非本地跳转，`s` 非零时同时保存并恢复信号掩码 |
| `sio_puts` / `sio_putl` / `sio_error` | 异步信号安全的输出函数（SIO 库） |
| `ps` / `ps w` | 查看进程状态快照（STAT：S 睡眠 / T 停止 / R 运行；s 会话首进程 / + 前台） |
| `pstree` | 显示进程树（进程层次结构） |
| `fg` / `bg` | 把作业调回前台 / 放回后台（配合 Ctrl-Z） |
| `man 2 kill` / `man 7 signal` | 查看系统调用（2）/ 信号手册（7） |
| `top` | 动态查看进程资源占用 |
