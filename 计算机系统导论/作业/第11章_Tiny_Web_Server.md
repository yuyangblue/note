# 第 11 章 Tiny Web Server

## 11.7

扩展 Tiny，使得它可以提供 MPG 视频文件，使用一个真正的浏览器来检验你的工作。

## 11.8

修改 Tiny，使得它在 `SIGCHLD` 处理程序中回收操作系统分配给 CGI 子进程的资源，而不是显式地等待它们终止。

## 11.9

修改 Tiny，使得它服务静态内容时，使用 `malloc`、`rio_readn` 和 `rio_writen`，而不是 `mmap` 和 `rio_writen`，来拷贝被请求文件到已连接描述符。

## 11.11

扩展 Tiny，以支持 HTTP `HEAD` 方法。使用 TELNET 作为 Web 客户端来验证你的工作。

## 11.12

扩展 Tiny，使得它服务以 HTTP `POST` 方式请求的动态内容。使用你喜欢的 Web 浏览器来验证你的工作。

## 11.13

修改 Tiny，使得它可以干净地处理（而不是终止）在 `write` 函数试图写一个过早关闭的连接时发生的 `SIGPIPE` 信号和 `EPIPE` 错误。
