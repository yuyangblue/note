# 2026-11-16：Tiny Web Server

相关已有笔记：`ntepro/11.6.md` 至 `ntepro/11.13.md`。

图片来源：`D:\29469\Documents\notes\计算机系统导论\作业\figures`。

### Pasted image 20261116113620.png

扩展 Tiny，使得它可以提供 MPG 视频文件，使用一个真正的浏览器来检验你的工作。

### Pasted image 20261116113635.png

修改 Tiny，使得它在 `SIGCHLD` 处理程序中回收操作系统分配给 CGI 子进程的资源，而不是显式地等待它们终止。

### Pasted image 20261116113647.png

修改 Tiny，使得它服务静态内容时，使用 `malloc`、`rio_readn` 和 `rio_writen`，而不是 `mmap` 和 `rio_writen`，来拷贝被请求文件到已连接描述符。

### Pasted image 20261116113701.png

扩展 Tiny，以支持 HTTP `HEAD` 方法。使用 TELNET 作为 Web 客户端来验证你的工作。

### Pasted image 20261116113717.png

扩展 Tiny，使得它服务以 HTTP `POST` 方式请求的动态内容。使用你喜欢的 Web 浏览器来验证你的工作。

### Pasted image 20261116113729.png

修改 Tiny，使得它可以干净地处理（而不是终止）在 `write` 函数试图写一个过早关闭的连接时发生的 `SIGPIPE` 信号和 `EPIPE` 错误。
