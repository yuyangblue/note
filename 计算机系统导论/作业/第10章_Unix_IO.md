# 第 10 章 Unix I/O

## 10.6

给出下面程序的输出。

```c
#include "csapp.h"

int main()
{
    int fd1, fd2;

    fd1 = Open("foo.txt", O_RDONLY, 0);
    fd2 = Open("bar.txt", O_RDONLY, 0);
    Close(fd2);
    fd2 = Open("baz.txt", O_RDONLY, 0);
    printf("fd2 = %d\n", fd2);
    exit(0);
}
```

> [!note]- 答案
>
> fd2 = 4

**考点**：[[计算机系统导论/CSAPP_学习笔记/第10章_系统级IO/01_系统级IO_UnixIO.md#10. I/O 重定向|csapp §10.10 重定向]] · [[计算机系统导论/CSAPP_学习笔记/第10章_系统级IO/01_系统级IO_UnixIO.md#9. 共享文件|csapp §10.9 共享文件]]

## 10.7

修改下面的程序，使它用 RIO 函数从标准输入复制到标准输出，每次读取最多 `MAXBUF` 个字节。

```c
#include "csapp.h"

int main(int argc, char **argv)
{
    int n;
    rio_t rio;
    char buf[MAXLINE];

    Rio_readinitb(&rio, STDIN_FILENO);
    while ((n = Rio_readlineb(&rio, buf, MAXLINE)) != 0)
        Rio_writen(STDOUT_FILENO, buf, n);
}
```

> [!note]- 答案
>
> ```c
> #include "csapp.h"
>
> int main(){
> 	int n;
> 	rio_t rio;
> 	char buf[MAXBUF];
> 	
> 	Rio_readinitb(&rio, STDIN_FILENO);
> 	while((n = Rio_readnb(&rio, buf, MAXBUF)) != 0)
> 		Rio_writen(STDOUT_FILENO, buf, n);
> 	exit(0);
> }
> ```

**考点**：[[计算机系统导论/CSAPP_学习笔记/第10章_系统级IO/01_系统级IO_UnixIO.md#6. RIO 包：健壮地读写|csapp §10.6 RIO]]

## 10.8

编写下面的 `statcheck` 程序的一个版本，叫做 `fstatcheck`，它从命令行上取得一个描述符数字而不是文件名。

```c
#include "csapp.h"

int main(int argc, char **argv)
{
    struct stat stat;
    char *type, *readok;

    Stat(argv[1], &stat);
    if (S_ISREG(stat.st_mode))       /* Determine file type */
        type = "regular";
    else if (S_ISDIR(stat.st_mode))
        type = "directory";
    else
        type = "other";

    if ((stat.st_mode & S_IRUSR))    /* Check read access */
        readok = "yes";
    else
        readok = "no";

    printf("type: %s, read: %s\n", type, readok);
    exit(0);
}
```

> [!note]- 答案
>
> ```c
> #include "csapp.h"
>
> int main(int argc, char **argv){
> 	struct stat stat;
> 	char *type, *readok;
> 	
> 	if (argc != 2) {
> 		fprintf(stderr, "usage: %s <fd>\n", argv[0]);
> 		exit(0);
> 	}
> 	fstat(atoi(argv[1]), &stat);
> 	if (S_ISREG(stat.st_mode))     
> 		type = "regular";
> 	else if (S_ISDIR(stat.st_mode))
> 		type = "directory";
> 	else
> 		type = "other";
> 	if ((stat.st_mode & S_IRUSR))  
> 		readok = "yes";
> 	else
> 		readok = "no";
>
> 	printf("type: %s, read: %s\n", type, readok);
> 	exit(0);
> }
> ```

**考点**：[[计算机系统导论/CSAPP_学习笔记/第10章_系统级IO/01_系统级IO_UnixIO.md#7.1 stat 与 fstat|csapp §10.7 stat]]

## 10.9

考虑下面对习题 10.8 中的对 `fstatcheck` 程序的调用：

```text
unix> fstatcheck 3 < foo.txt
```

你可能会预想这个对 `fstatcheck` 的调用将提取和显示文件 `foo.txt` 的元数据。然而，当我们在系统上运行它时，它将失败，返回不正确的文件描述符。根据这种情况，填写出 shell 在 `fork` 和 `execve` 调用之间必须执行的伪代码：

```c
if (Fork() == 0) {  /* child */

    /* What code is the shell executing right here? */

    Execve("fstatcheck", argv, envp);
}
```

> [!note]- 答案
>
> ```c
> fd = open("foo.txt", O_RDONLY, 0);
> dup2(fd, 3);
> close(fd);
> ```

**考点**：[[计算机系统导论/CSAPP_学习笔记/第10章_系统级IO/01_系统级IO_UnixIO.md#10. I/O 重定向|csapp §10.10 重定向]] · [[计算机系统导论/CSAPP_学习笔记/第10章_系统级IO/01_系统级IO_UnixIO.md#7.1 stat 与 fstat|csapp §10.7 stat]]

## 10.10

修改以下代码，使得它有个可选的命令行参数 `infile`。如果给定了 `infile`，那么复制 `infile` 到标准输出；否则像以前那样复制标准输入到标准输出。一个要求是对于两种情况，你的解答都必须使用原来的复制循环（第 9–11 行）。只允许你插入代码，而不允许更改任何已经存在的代码。

```c
#include "csapp.h"

int main(int argc, char **argv)
{
    int n;
    rio_t rio;
    char buf[MAXLINE];

    Rio_readinitb(&rio, STDIN_FILENO);
    while ((n = Rio_readlineb(&rio, buf, MAXLINE)) != 0)
        Rio_writen(STDOUT_FILENO, buf, n);
}
```

> [!note]- 答案
>
> ```c
> #include "csapp.h"
>
> int main(int argc, char **argv){
> 	int n;
> 	rio_t rio;
> 	char buf[MAXLINE];
> 	
> 	if (argc > 1) {
> 		int fd = Open(argv[1], O_RDONLY, 0);
> 		Dup2(fd, STDIN_FILENO);
> 		Close(fd);
> 	}
> 	Rio_readinitb(&rio, STDIN_FILENO);
> 	while((n = Rio_readlineb(&rio, buf, MAXLINE)) != 0)
> 		Rio_writen(STDOUT_FILENO, buf, n);
> 	exit(0);
> }
> ```

**考点**：[[计算机系统导论/CSAPP_学习笔记/第10章_系统级IO/01_系统级IO_UnixIO.md#5.1 read 与 write|csapp §10.5 read/write]] · [[计算机系统导论/CSAPP_学习笔记/第10章_系统级IO/01_系统级IO_UnixIO.md#4.1 open 与 flags|csapp §10.4 open]]
