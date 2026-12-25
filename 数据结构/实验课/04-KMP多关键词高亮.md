## 一、学习目标

1. **理解 KMP 算法的核心思想**：掌握利用已匹配部分的信息避免回溯的原理
    
2. **掌握 next 数组的构建方法**：理解 next 数组的含义和优化构建过程
    
3. **掌握 KMP 匹配过程的实现**：理解 i 指针不回溯，j 指针通过 next 数组跳转
    
4. **掌握多关键词同时匹配**：能够对多个模式串分别执行 KMP 匹配
    
5. **理解控制台 ANSI 颜色代码**：掌握 `\033[1;3Xm` 格式的彩色输出
    
6. **掌握 HTML 文件生成与导出**：能将高亮结果导出为带 `<mark>` 标签的 HTML 文件
    
7. **掌握文本的多行输入处理**：能处理以特定结束符标记的多行文本输入
    
8. **理解 KMP 与朴素匹配的性能差异**：KMP O(n+m) vs 朴素 O(n×m)

## 二、实验介绍

在文本编辑器和信息检索系统中，关键词高亮是基础功能。例如，在代码编辑器中搜索某个函数名、在网页中查找某个关键词，匹配到的结果会被高亮标注。朴素字符串匹配算法在匹配失败时需要回溯，效率较低。

本实验用 C 语言实现 KMP 字符串匹配算法，通过控制台菜单交互方式，支持文本输入、多关键词添加、KMP 匹配、控制台 ANSI 彩色高亮显示、HTML 文件导出和关键词统计等功能。

|功能模块|子功能|详细说明|
| --- | --- | --- |
|输入文本|多行文本输入|用户输入多行文本，以单独一行的 `.` 结束|
|添加关键词|添加匹配模式|逐个添加要匹配的关键词，最多 100 个|
|执行匹配|多关键词 KMP|对所有关键词执行 KMP 匹配，统计出现次数|
|控制台高亮|ANSI 彩色输出|在终端中以不同颜色高亮显示匹配的关键词|
|HTML 导出|生成高亮网页|将高亮结果导出为带 `<mark>` 标签的 HTML 文件|
|关键词统计|统计信息输出|显示每个关键词的出现次数和总计|
|清空|重置状态|清空文本和所有关键词，准备新的匹配|

|算法|时间复杂度|空间复杂度|特点|
| :--- | :--- | :--- | :--- |
|朴素匹配|O(n×m)|O(1)|匹配失败时 i 回溯，j 重置|
|KMP|O(n+m)|O(m)|匹配失败时 i 不回溯，j 通过 next 跳转|

设模式串长度为 $m$（下标 $0$ 到 $m-1$），`next` 数组分配 $m+1$ 个位置，下标 `j` 表示已匹配的字符个数（$0 \le j \le m$）。`next[j]`（$j \ge 1$）表示前缀 `P[0..j-1]` 的最长相等真前后缀长度，并约定哨兵 `next[0] = -1`。匹配时模式串下标 `j` 恰好等于已匹配字符数：当 `txt[i]` 与 `P[j]` 失配时执行 `j = next[j]` 直接退回可复用的前缀长度；若退到 `j = -1`（说明连模式串首字符都不相等），下一轮循环的 `j == -1` 分支让主串下标 `i` 前进一步并把 `j` 重置为 `0`。匹配成功长度为 `m` 时，用 `j = next[m]` 退回最长相等前后缀长度，即可继续查找有重叠的匹配。

`\033[1;3Xm` 格式：`\033` 为 ESC 字符，`1` 为加粗，`3X` 中 X 取值 1-7 表示红绿黄蓝紫青白等颜色。`\033[0m` 重置颜色。

## 三、程序整体设计

![](http://115.156.107.145/cguserImages?_img=9aac6ccdc83246940f96a58e747ad29b.png)

![](http://115.156.107.145/userfiles/markdown/exp/2003/65f7c067b68f037f363921e7cd88a2b5.png)

|设计要点|技术实现|说明|
| --- | --- | --- |
|核心算法|KMP 字符串匹配|O(n+m) 时间，利用 next 数组避免回溯|
|多关键词|循环逐个匹配|对每个关键词独立执行 KMP|
|控制台高亮|ANSI 转义码|`\033[1;3Xm` 不同颜色区分不同关键词|
|HTML 导出|文件操作 + mark 标签|生成的 HTML 可直接在浏览器打开|

|环境项|配置|
| :--- | :--- |
|编译命令|`gcc -std=c99 -o kmp kmp.c main.c -Wall`|
|运行命令|`./kmp`|

|文件|作用|
| :--- | :--- |
|`main.c`|主控程序，菜单循环与用户交互|
|`kmp.c`|KMP 算法核心实现（next 构建、匹配、高亮、HTML 导出）|
|`kmp.h`|头文件，函数声明|

## 四、数据结构定义

```c
static char text[100000];    // 存储文本内容
static char *patterns[100];  // 关键词指针数组
static int pn = 0;           // 关键词数量
static int counts[100];      // 每个关键词匹配次数
static int matched = 0;      // 是否已执行匹配的标志
```

|变量|类型|说明|
| :--- | :--- | :--- |
|`text`|`char[100000]`|存储用户输入的文本|
|`patterns`|`char*[100]`|关键词字符串指针数组|
|`pn`|`int`|当前关键词数量|
|`counts`|`int[100]`|每个关键词的匹配次数|
|`matched`|`int`|标记是否已执行匹配，用于控制流程|

由于不同关键词长度不一，`next` 数组在每次匹配时按 `strlen(pattern) + 1` 动态 `malloc` 分配、用完 `free`，不使用固定大小的 `next[256]`（关键词超过 255 个字符时后者会写越界）。数组含义与上面的约定完全一致：`next[0] = -1`，`next[1] = 0`，`next[j]`（$j \ge 2$）为前缀 `P[0..j-1]` 的最长相等真前后缀长度。

```c
#include <string.h>

// buildNext：生成 next[0..m]；next[0] = -1，next[j]（j >= 1）为前缀 P[0..j-1] 的最长相等真前后缀长度
static void buildNext(const char *p, int *next)
{
    int m = (int)strlen(p);
    if (m == 0) return;
    next[0] = -1;
    next[1] = 0;
    int len = 0;                         // 当前已匹配的最长前后缀长度
    for (int i = 2; i <= m; i++) {       // 求前缀 P[0..i-1]（共 i 个字符）的 next 值
        while (len > 0 && p[i - 1] != p[len])
            len = next[len];             // next[len]（len >= 1）即长度 len 前缀的最长相等真前后缀长度
        if (p[i - 1] == p[len]) len++;
        next[i] = len;
    }
}
```

## 五、多关键词匹配模块

```c
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MAX_PATTERNS 100
#define MAX_POS      10000   // 每个关键词最多记录的起始位置数 + 1 个哨兵位

// kmpMatch：统计 pattern 在 txt 中的匹配总次数（允许重叠匹配），起始位置写入 pos（以 -1 结尾）
// pos 数组容量为 maxPos：最多记录 maxPos - 1 个位置，最后一个位置写 -1 哨兵；返回总匹配次数（可能大于记录的位置数）。
static int kmpMatch(const char *txt, const char *pattern, int pos[], int maxPos)
{
    int m = (int)strlen(pattern);
    if (m == 0 || maxPos < 1) return 0;   // 空关键词不匹配，防止死循环
    int *next = (int *)malloc((m + 1) * sizeof(int));
    if (!next) return 0;
    buildNext(pattern, next);

    int n = (int)strlen(txt);
    int i = 0, j = 0, total = 0, stored = 0;
    while (i < n) {
        if (j == -1 || txt[i] == pattern[j]) { i++; j++; }
        else j = next[j];                 // next[0] = -1 兜底，j > 0 时退回对应前缀长度
        if (j == m) {                     // 在 txt[i - m] 处完成一次完整匹配
            if (stored < maxPos - 1) pos[stored++] = i - m;
            total++;
            j = next[m];                  // 退回前缀的最长相等真前后缀长度，保留重叠匹配能力
        }
    }
    pos[stored] = -1;                     // 结束标记（-1 表示结束）
    free(next);
    return total;
}

// multiKMP：对每个关键词独立执行 KMP，记录起始位置并返回所有关键词的匹配总次数
int multiKMP(const char *txt, const char *patterns[], int pn,
             int matches[][MAX_POS], int *counts)
{
    int total = 0;
    if (pn > MAX_PATTERNS) pn = MAX_PATTERNS;
    for (int k = 0; k < pn; k++) {
        int cnt = kmpMatch(txt, patterns[k], matches[k], MAX_POS);
        counts[k] = cnt;                  // 记录第 k 个关键词的出现总次数
        total += cnt;
    }
    return total;
}
```

1. 为每个关键词单独构建 next 数组
    
2. 对每个关键词执行 KMP 匹配，记录所有匹配的起始位置
    
3. 逐字符遍历文本，判断当前字符是否属于某个匹配区域
    
4. 如果是，则用对应颜色的 ANSI 码包裹输出
    
5. 不同关键词使用不同颜色（模 7 循环），便于区分

## 六、测试用例

|用例|操作|预期|
| :--- | :--- | :--- |
|TC-01|输入三行英文文本|文本输入成功|
|TC-02|添加关键词 "algorithm"|添加成功，共 1 个|
|TC-03|添加关键词 "text"|添加成功，共 2 个|
|TC-04|添加关键词 "data"|添加成功，共 3 个|
|TC-05|执行 KMP 匹配|显示各处匹配次数|
|TC-06|控制台高亮|关键词以颜色高亮显示|
|TC-07|关键词统计|显示各关键词次数和总计|
|TC-08|导出 HTML|文件生成成功|
|TC-09|清空后重新输入|清空成功，可重新开始|
|TC-10|添加单个字符关键词|匹配正确|
|TC-11|关键词在文本开头/结尾|边界匹配正确|
|TC-12|大小写敏感匹配|区分大小写|
|TC-13|多次匹配同一关键词|每次结果一致|
|TC-14|全流程：输入→添加→匹配→高亮→统计→退出|各步骤正常|
|TC-15|关键词包含特殊字符|正确匹配|

|用例|操作|预期|
| :--- | :--- | :--- |
|TC-16|未输入文本时匹配|提示"请先输入文本"|
|TC-17|未添加关键词时匹配|提示"请先添加关键词"|
|TC-18|未匹配时高亮|提示"请先执行 KMP 匹配"|
|TC-19|输入空关键词|提示"关键词不能为空"|
|TC-20|关键词超过 100 个|提示"关键词已达上限"|
|TC-21|输入空文本（直接 .）|文本长度为 0|
|TC-22|无效菜单选项|提示"无效选项"|

## 七、扩展任务

**任务**：增加关键词替换功能，将文本中的关键词替换为指定字符串。

**要求**：

1. 增加 "8-替换关键词" 选项
    
2. 用户选择要替换的关键词和替换文本
    
3. 显示替换后的结果
    

```c
#include <stdlib.h>
#include <string.h>

// replaceKeyword：从左到右进行非重叠替换（已替换输出部分不再参与匹配）
// cap 为 txt 缓冲区的总字节容量；成功返回 1，pattern 为空或结果超出 cap 时返回 0 且不改动 txt
int replaceKeyword(char *txt, size_t cap, const char *pattern, const char *replacement)
{
    int m = (int)strlen(pattern);
    if (m == 0 || cap == 0) return 0;
    int *next = (int *)malloc((m + 1) * sizeof(int));
    char *tmp = (char *)malloc(cap);
    if (!next || !tmp) { free(next); free(tmp); return 0; }
    buildNext(pattern, next);

    size_t rlen = strlen(replacement);
    size_t n = strlen(txt), k = 0, last = 0;   // last 指向尚未写入 tmp 的第一段原文起点
    int i = 0, j = 0;
    while ((size_t)i < n) {
        if (j == -1 || txt[i] == pattern[j]) { i++; j++; }
        else j = next[j];
        if (j == m) {                          // 命中区间为 txt[i - m .. i - 1]
            size_t start = (size_t)i - (size_t)m;
            size_t plain = start - last;       // 上次替换结束点到本次命中起点之间的未替换原文
            if (k + plain + rlen + 1 > cap) { free(next); free(tmp); return 0; }
            memcpy(tmp + k, txt + last, plain);
            k += plain;
            memcpy(tmp + k, replacement, rlen);
            k += rlen;
            last = start + (size_t)m;          // 非重叠语义：跳过本次匹配的 m 个原字符
            j = 0;                             // i 已停在匹配区间末尾之后，从模式串首字符重新比较
        }
    }
    size_t rest = n - last;                    // 文本末尾剩余的未替换原文
    if (k + rest + 1 > cap) { free(next); free(tmp); return 0; }
    memcpy(tmp + k, txt + last, rest);
    k += rest;
    tmp[k] = '\0';
    memcpy(txt, tmp, k + 1);
    free(next);
    free(tmp);
    return 1;
}
```

**任务**：支持从文件读取文本和将结果保存到文件。

**要求**：

1. 增加 "9-从文件读取" 选项
    
2. 增加 "10-保存到文件" 选项
    
3. 支持读取大文件并进行匹配
    

**任务**：对比 KMP 和朴素匹配的性能差异。

**要求**：

1. 实现朴素匹配函数 `naiveMatch()`
    
2. 生成大文本（10 万字以上）和多个关键词
    
3. 分别用 KMP 和朴素匹配执行 100 次
    
4. 输出两种算法的耗时对比

## 运行截图

![[数据结构/实验课/figures/Pasted image 20261024204032.png]]

![[数据结构/实验课/figures/Pasted image 20261024204058.png]]

![[数据结构/实验课/figures/Pasted image 20261024204114.png]]

![[数据结构/实验课/figures/Pasted image 20261024204201.png]]

![[数据结构/实验课/figures/Pasted image 20261024204213.png]]

![[数据结构/实验课/figures/Pasted image 20261024204225.png]]

![[数据结构/实验课/figures/Pasted image 20261024204237.png]]
