# 实验10：带缓冲的 Web 日志读取器

> 来源：CourseGrading 课程 176（计算机系统导论）assignID 3674，编程题。

## 问题描述

编写一个程序 `logread`，高效读取一个大的 Nginx 日志文件（格式自定义，如 `IP - - [time] "GET ..." status`），要求：

1. 使用 `open`、`read`、`close` 系统调用（不使用标准 I/O 函数如 `fopen`）；
2. 实现一个 RIO（Robust I/O）缓冲读取函数 `rio_readlineb`，每次读取一行；
3. 统计指定状态码（如 404）的出现次数，并输出对应的请求 URL；
4. 支持 `-n N` 参数，只读取前 N 行，并用 `lseek` 快速跳转到指定偏移量。

## 核心概念

文件描述符、RIO 包、缓冲 I/O、`lseek`、`stat`。

## 提示

RIO 的缓冲区设计参考 CSAPP 第 10 章，注意处理短计数。

## 评分标准

以平台评判详情为准。
