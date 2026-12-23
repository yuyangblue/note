# 实验5：基于 Cache 的程序优化（分块矩阵乘法）

> 来源：CourseGrading 课程 176（计算机系统导论）assignID 3402，编程题。

## 问题描述

实现矩阵乘法 `C = A × B`，其中 `A`、`B`、`C` 均为 `N×N` 的浮点方阵（`float` 类型，4 字节）。模拟一个组相联映射的数据 Cache，并采用分块矩阵乘法（tiling）来优化 Cache Miss 次数。要求在给定 Cache 参数、矩阵 A 和矩阵 B 的情况下，找到 Cache Miss 次数最少的最大分块大小（`tiling_block_size`）。

## 输入形式

- 第一行：`cache_size associativity cache_block_size`
- 第二行：`N`（矩阵维度）
- 接下来 `N` 行：矩阵 A 的 `N×N` 浮点数
- 接下来 `N` 行：矩阵 B 的 `N×N` 浮点数

参数说明：

- `cache_size`：Cache 总容量（字节）；
- `associativity`：组相联度数（1 = 直接映射，>1 = 组相联）；
- `cache_block_size`：每个块大小（字节，4 的整数倍）。

约束：

- 每个浮点数 4 字节（`float`）；
- 分块大小 `tiling_block_size` 是要优化的变量，`1 <= tiling_block_size <= N`；
- 若多个 `tiling_block_size T` 达到相同的最小 Miss 次数，取最大的 `T`；
- 矩阵存储顺序：行优先，如 `A[0][0], A[0][1], ...`；
- Cache 替换策略 LRU（最近最少使用），每组内独立维护；
- 写操作：如果不命中，先读入整块（计一次读 miss），再修改块内数据；写操作不额外计 miss。

分块乘法必须使用三层分块循环，顺序如下：

```text
for ii = 0 to N-1 step T
    for jj = 0 to N-1 step T
        for kk = 0 to N-1 step T
            // 内部为小矩阵乘法：C[ii:ii+T][jj:jj+T] += A[ii:ii+T][kk:kk+T] × B[kk:kk+T][jj:jj+T]
            for i = ii to min(ii+T, N)-1
                for k = kk to min(kk+T, N)-1
                    for j = jj to min(jj+T, N)-1
                        C[i][j] += A[i][k] * B[k][j]
```

## 输出形式

- 第一行：矩阵的最优分块大小 `best_block_size`；
- 第二行：该分块大小下的总 cache miss 次数。

## 样例输入

```text
128 2 16
4
1 2 3 4
5 6 7 8
9 10 11 12
13 14 15 16
16 15 14 13
12 11 10 9
8 7 6 5
4 3 2 1
```

## 样例输出

```text
4
24
```

## 评分标准

4 组测试用例，通过第一组得 25 分，共 100 分。
