# 实验4：Cache 模拟器

> 来源：CourseGrading 课程 176（计算机系统导论）assignID 3401，编程题。

## 问题描述

设计一个 C++ 程序，模拟一个固定容量 Cache，分别实现以下三种映射方式：

- 直接映射（Direct Mapped）；
- 2 路组相联（2-way Set Associative）；
- 4 路组相联（4-way Set Associative）。

Cache 基本信息：

- 固定容量：64 Byte；
- Block 大小：4 Word；
- 替换算法：LRU；
- 写策略：Write Back；
- 内存地址宽度：8 位（`0x00 ~ 0xFF`）。

打印 Cache 每个 Block 的内容、命中次数、未命中次数、命中率（精确到小数点后 2 位）。

## 输入形式

访问的十六进制内存地址及访问类型（`R` 读，`W` 写），一行一条访问内存记录。

## 输出形式

Cache 每个 Block 的内存内容、命中次数（十进制）、未命中次数（十进制）、命中率（十进制小数，精确到小数点后 2 位）。

## 样例输入

```text
0x00 R
0x04 R
0x40 W
```

## 样例输出

```text
Cache-direct:
    index 0: MEM[0x40]-MEM[0x4F]
    index 1: null
    index 2: null
    index 3: null
    Hit: 1; Miss: 2; Hit rate: 0.33

Cache-2-way:
    index 0: MEM[0x00]-MEM[0x0F], MEM[0x40]-MEM[0x4F]
    index 1: null, null
    Hit: 1; Miss: 2; Hit rate: 0.33

Cache-4-way:
    index 0: MEM[0x00]-MEM[0x0F], MEM[0x40]-MEM[0x4F], null, null
    Hit: 1; Miss: 2; Hit rate: 0.33
```

## 评分标准

5 组测试用例，通过一组得 20 分，共 100 分。
