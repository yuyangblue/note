# 《统计学完全教程》第2章 随机变量（五）：多元分布、IID样本与重要多元分布 - 笔记

![[统计学完全教程/第2章 随机变量/figure/p07 第2章 随机变量（五）多元分布IID与重要多元分布-导图.canvas|720]]

> **参考来源**：课本第 2 章 2.9–2.10 节（多元分布与 IID 样本、两个重要的多元分布：多项分布、多元正态）；**视频主讲：MIT 6.041SC**（BV1JZhFzYEXH 上集）L9（上 p89–p98：联合/多元随机变量）、L12（上 p121–p131：独立变量之和与协方差）；**讲义参考：MIT 18.600 Lecture 2、22**（本地 `原始材料\MIT18.600\Lecture2.pdf`（多项式系数）、`Lecture22.pdf`（联合分布函数））；18.650 视频无对应集。

> [!tip] 期末复习｜武大 Lecture 2_4 第 31–45 页，复习第 3 页涉及协方差
> **先掌握**　区分不同样本之间的独立与同一向量内的相关。会算多项计数的协方差、二维正态的条件分布。
>
> **复习顺序**　§5.3 的构造在课件中标为了解，先会用协方差矩阵判断相关性。

## 目录
- [[#1. 核心概念]]
- [[#2. 多元分布与随机向量]]
- [[#3. IID 样本]]
- [[#4. 多项分布]]
- [[#5. 多元正态分布]]
- [[#6. 例题]]
- [[#7. 本节重点]]

---

## 1. 核心概念

本篇是第 2 章的"多元篇"（课本 2.9-2.10 节）：把二元情形推广到 $n$ 元，并给出**统计推断最核心的假设**——IID 样本，以及两个最重要的多元分布（多项分布、多元正态）。

**"许多统计理论和实践都建立在 IID 观测的基础上"**（课本原话）——这是整本书的基石假设。

---

## 2. 多元分布与随机向量

令 $X = (X_1, \cdots, X_n)$，其中 $X_1, \cdots, X_n$ 为随机变量，则称 $X$ 为**随机向量**。令 $f(x_1, \cdots, x_n)$ 表示 PDF。

同二维情形一样，可以定义边际分布、条件分布等。

**定义（多元独立）**：$X_1, \cdots, X_n$ 是**独立的**，如果对任意集合 $A_1, \cdots, A_n$ 有：

$$P(X_1 \in A_1, \cdots, X_n \in A_n) = \prod_{i=1}^n P(X_i \in A_i) \quad (2.8)$$

**等价检验**：很容易检验 $f(x_1, \cdots, x_n) = \prod_{i=1}^n f_{X_i}(x_i)$ 成立（联合密度 = 边际密度乘积）（多个随机变量独立的层次与"两两独立 ≠ 相互独立"见 [[概率论MIT/笔记/02-离散随机变量/L07 随机变量条件作用与独立性#2.3 独立性的层次|L07 §2.3]]）。

> **白话解读**：$n$ 元独立性就是把二元定义（$P(AB) = P(A)P(B)$）推广到 $n$ 个事件同时成立的情形。所有子集都要满足（课本 2.9 定义对任意集合 $A_i$）。

---

## 3. IID 样本

**定义 2.41**：如果 $X_1, \cdots, X_n$ **独立**并且都有**相同**的边际分布（CDF 均为 $F$），则称 $X_1, \cdots, X_n$ 是 **IID（独立同分布）**，记为：

$$X_1, \cdots, X_n \sim F$$

如果 $F$ 的密度函数为 $f$，也可记为 $X_1, \cdots, X_n \sim f$。有时称 $X_1, \cdots, X_n$ 是**来自 $F$ 样本量为 $n$ 的随机样本**。

> **白话解读**：IID = 独立（互相不提供信息）+ 同分布（来自同一个总体 $F$）。这保证样本能"代表"总体。几乎所有估计、检验、置信区间理论都从"$X_1,\cdots,X_n \sim F$"出发。
>
> **对统计的意义**：第 6 章起，样本 $X_1, \cdots, X_n \sim F$ 就是一切推断的起点——点估计、置信区间、假设检验都在问"$F$（或其参数）是什么"。

---

## 4. 多项分布

### 4.1 定义

二项分布的多元形式称为**多项分布**。假设一个坛子里有 $k$ 种颜色的球，$p = (p_1, \cdots, p_k)$（$p_j \ge 0$，$\sum_j p_j = 1$）为抽到颜色 $j$ 的概率。抽取 $n$ 次（独立重复）并令 $X = (X_1, \cdots, X_k)$，$X_j$ = 颜色 $j$ 出现的次数（$n = \sum_j X_j$）。则 $X$ 服从多项分布，记为 $X \sim \text{Multinomial}(n,p)$，其概率函数：

$$f(x) = \binom{n}{x_1, \cdots, x_k} p_1^{x_1} \cdots p_k^{x_k} \quad (2.9)$$

其中**多项式系数**：

$$\binom{n}{x_1, \cdots, x_k} = \frac{n!}{x_1! \cdots x_k!}$$

### 4.2 边际分布（引理 2.42）

假设 $X \sim \text{Multinomial}(n,p)$，则 $X_j$ 的边际分布为二项分布：

$$X_j \sim \text{Binomial}(n, p_j)$$

> **白话解读**：把 $k$ 种颜色"合并"成"颜色 $j$ vs 其他"，多项就退回二项。这是第 10 章 Pearson $\chi^2$ 检验（多项分布数据的拟合优度）的基础。

**为什么不同类别的计数会负相关？**（Lecture 2_4 第 45 页）每次只能选一个类别。第 $r$ 次落入第 $i$ 类记为 $I_{ri}=1$，否则为 0。对不同的类别 $i,j$，同一次试验有 $I_{ri}I_{rj}=0$，协方差为 $0-p_ip_j$。不同次试验独立，累加 $n$ 次得到

$$
\mathbb E X_i=np_i,\qquad \operatorname{Var}(X_i)=np_i(1-p_i),\qquad
\operatorname{Cov}(X_i,X_j)=-np_ip_j\quad(i\ne j).
$$

例如 $n=10$，三类概率为 $(0.5,0.3,0.2)$，第一类的方差是 $2.5$，前两类的协方差是 $-1.5$。写成矩阵就是 $n(\operatorname{diag}(p)-pp^\top)$。每行之和为零，因为总计数恒为 $n$，与任一类计数的协方差都为零。

### 4.3 合并性质与条件分布

**合并性质**：把任意两类合并，多项仍为多项。例如

$$(X_1+X_2,\ X_3,\ \cdots,\ X_k) \sim \text{Mult}_{k-1}\!\bigl(n,\ (p_1+p_2,\ p_3,\ \cdots,\ p_k)\bigr)$$

第 1 类与第 2 类合并后，落入这一合并类别的概率是 $p_1+p_2$，问题退化为 $n$ 个物品独立放入 $k-1$ 类。反复合并即可退回任意 $X_j\sim\text{Bin}(n,p_j)$。

**条件分布仍是多项**：若已知 $X_1=n_1$，则剩余 $n-n_1$ 个物品在剩余 $k-1$ 类中重新按归一化概率投放：

$$(X_2,\cdots,X_k)\mid X_1=n_1 \sim \text{Mult}_{k-1}\!\bigl(n-n_1,\ (p_2',\cdots,p_k')\bigr),\quad p_j' = \frac{p_j}{p_2+\cdots+p_k}$$

这里固定某些类别的计数后，剩余计数仍服从多项分布，类别概率要重新归一化。另一个常见结论是，若两个二项计数独立且成功概率相同，给定成功总数后，其中一组的成功数服从超几何分布。

---

## 5. 多元正态分布

### 5.1 标准多元正态

令 $Z = (Z_1, \cdots, Z_k)^T$，$Z_1, \cdots, Z_k \sim N(0,1)$ 且独立，则 $Z$ 的密度：

$$f(z) = \prod_{i=1}^k f(z_i) = \frac{1}{(2\pi)^{k/2}}\exp\left\{-\frac{1}{2}\sum_{j=1}^k z_j^2\right\} = \frac{1}{(2\pi)^{k/2}}\exp\left\{-\frac{1}{2}z^T z\right\}$$

称 $Z$ 服从**标准多元正态分布**，记为 $Z \sim N(0, I)$（$0$ 为 $k$ 个 0 的向量，$I$ 为 $k \times k$ 单位矩阵）（独立正态的联合密度推导见 [[概率论MIT/笔记/03-一般随机变量/L10 随机变量条件作用与贝叶斯法则#2.2 独立正态的联合密度|L10 §2.2]]）。

### 5.2 一般多元正态

**等价定义（特征化，比密度更根本）**：称随机向量 $X=(X_1,\cdots,X_k)^T$ 服从多元正态，当且仅当**它的任意线性组合** $a^T X = a_1 X_1 + \cdots + a_k X_k$（$a\in\mathbb{R}^k$ 任意）都是一元正态分布。

这条定义比密度公式更严格：仅要求"每个分量各自正态"**不足以**推出联合正态（见 5.4 反例），必须任意线性组合都正态才行。从这条定义立刻推出：① 任意边际 $X_j$ 是正态（取 $a=e_j$）；② 任意子向量是多元正态（取 $a$ 只在对应位置非零）；③ 仿射变换 $AX+\mu$ 仍是多元正态。

更一般地，如果 $X$ 有密度函数：

$$f(x; \mu, \Sigma) = \frac{1}{(2\pi)^{k/2}|\Sigma|^{1/2}}\exp\left\{-\frac{1}{2}(x-\mu)^T\Sigma^{-1}(x-\mu)\right\} \quad (2.10)$$

则 $X$ 服从**多元正态分布**，记为 $X \sim N(\mu, \Sigma)$。其中 $|\Sigma|$ 是行列式，$\mu$ 是 $k$ 维向量，$\Sigma$ 是 $k \times k$ **正定对称矩阵**（对所有非零向量 $x$ 有 $x^T\Sigma x > 0$）。

**平方根**：对称正定矩阵 $\Sigma$ 存在平方根 $\Sigma^{1/2}$：对称、$\Sigma = \Sigma^{1/2}\Sigma^{1/2}$、$\Sigma^{1/2}\Sigma^{-1/2} = I$。

### 5.3 两个构造定理

> [!info] 课件标为了解
> Lecture 2_4 第 36 页标“了解”的是用标准正态向量作仿射变换来构造多元正态。矩阵平方根的正反两套推导可后看，均值与协方差变换仍要会。

**定理 2.43**：如果 $Z \sim N(0,I)$ 且 $X = \mu + \Sigma^{1/2}Z$，则 $X \sim N(\mu,\Sigma)$。反过来，如果 $X \sim N(\mu,\Sigma)$，则 $\Sigma^{-1/2}(X - \mu) \sim N(0,I)$。

> **白话解读**：多元正态 = "标准正态向量做线性变换（旋转+拉伸+平移）"得来。这是模拟多元正态和推导其性质的基本工具。

**两个方向是同一句话**：$X=\mu+\Sigma^{1/2}Z$ 与 $Z=\Sigma^{-1/2}(X-\mu)$ 互为反解。向右读是"造"——取 $k$ 个独立标准正态，乘 $\Sigma^{1/2}$ 再平移，协方差即为 $\Sigma$；向左读是"还原"——任给 $N(\mu,\Sigma)$，乘 $\Sigma^{-1/2}$ 即标准化，这是多元版的 $z=(x-\mu)/\sigma$。两条合起来给出充分必要条件

$$X\sim N(\mu,\Sigma)\iff \Sigma^{-1/2}(X-\mu)\sim N(0,I)$$

即全体 $N(\mu,\Sigma)$ 恰为 $N(0,I)$ 在可逆仿射变换下的像。

**两侧各验两行**：正向 $E[\Sigma^{1/2}Z]=0$、$\mathrm{Cov}(\Sigma^{1/2}Z)=\Sigma^{1/2}I(\Sigma^{1/2})^T=\Sigma$；反向 $E[\Sigma^{-1/2}(X-\mu)]=0$、$\mathrm{Cov}=\Sigma^{-1/2}\Sigma\Sigma^{-1/2}=I$。两处都用到 $\Sigma^{1/2}$ 对称，即 $(\Sigma^{1/2})^T=\Sigma^{1/2}$。

**正态性为何不丢**：$Z$ 的任意线性组合 $a^TZ$ 是独立正态的线性组合，仍是一元正态；乘矩阵、加向量只改系数不改这一点，故 $AZ+b$ 满足 5.2 的特征化定义。

**注意：$\Sigma^{1/2}$ 不是把元素逐个开根号**。它是矩阵意义的平方根，两种算法：谱分解 $\Sigma=Q\Lambda Q^T$ 给出对称平方根 $Q\Lambda^{1/2}Q^T$（唯一）；Cholesky $\Sigma=LL^T$ 给出下三角的 $L$（不唯一）。定理只要求 $AA^T=\Sigma$、并不要求 $A$ 对称，所以 5.4 的 $L$ 同样可以顶替 $\Sigma^{1/2}$。反例：$\Sigma=\begin{pmatrix}5&4\\4&5\end{pmatrix}$ 的对称平方根是 $\begin{pmatrix}2&1\\1&2\end{pmatrix}$（平方回去正好得 $\Sigma$），而元素开根号得 $\begin{pmatrix}\sqrt5&2\\2&\sqrt5\end{pmatrix}$，平方后是 $\begin{pmatrix}9&4\sqrt5\\4\sqrt5&9\end{pmatrix}\neq\Sigma$。

**定理 2.44 第 4 条由此一眼可得**：$(X-\mu)^T\Sigma^{-1}(X-\mu)=\|\Sigma^{-1/2}(X-\mu)\|^2=\|Z\|^2=Z_1^2+\cdots+Z_k^2\sim\chi^2_k$——它就是 $k$ 个独立标准正态的平方和，按定义即卡方，不必另证。

### 5.4 二维正态的密度、等高线与独立性特例

二维正态 $X,Y\sim N\!\left(\begin{psmallmatrix}\mu_X\\\mu_Y\end{psmallmatrix},\begin{psmallmatrix}\sigma_X^2 & \rho\sigma_X\sigma_Y\\\rho\sigma_X\sigma_Y & \sigma_Y^2\end{psmallmatrix}\right)$ 的联合密度为

$$f(x,y) = \frac{1}{2\pi\sigma_X\sigma_Y\sqrt{1-\rho^2}}\exp\left\{-\frac{1}{2(1-\rho^2)}\left[\frac{(x-\mu_X)^2}{\sigma_X^2} - 2\rho\frac{(x-\mu_X)(y-\mu_Y)}{\sigma_X\sigma_Y} + \frac{(y-\mu_Y)^2}{\sigma_Y^2}\right]\right\}$$

其中 $\rho$ 是相关系数。均值向量 $(\mu_X,\mu_Y)$ 决定等高线椭圆的中心；协方差矩阵 $(\sigma_X,\sigma_Y,\rho)$ 决定椭圆的形状、大小和倾斜方向。

![[p07_mvn_contours.png]]

**$\rho=0$ 时联合因子分解**：当 $\rho=0$，分母 $\sqrt{1-\rho^2}=1$，指数中的交叉项 $-2\rho\cdots=0$，剩下

$$f(x,y) = \frac{1}{\sqrt{2\pi}\sigma_X}e^{-(x-\mu_X)^2/(2\sigma_X^2)}\cdot\frac{1}{\sqrt{2\pi}\sigma_Y}e^{-(y-\mu_Y)^2/(2\sigma_Y^2)} = f_X(x)f_Y(y)$$

所以对联合正态而言，**不相关 $\rho=0$ 等价于独立**。这与一般随机变量"独立⇒不相关、反向不成立"的规律形成对比——正态家族的密度指数形式使得交叉项一旦消失，整个密度立刻因子分解（连续随机变量独立的判据见 [[概率论MIT/笔记/03-一般随机变量/L10 随机变量条件作用与贝叶斯法则#1.3 连续随机变量的独立|L10 §1.3]]）。

![[p07_rho_compare.png]]

**两分量各自正态 ≠ 联合正态**：设 $X\sim N(0,1)$，$S$ 独立且 $P(S=1)=P(S=-1)=1/2$，令 $Y=SX$。则 $Y\sim N(0,1)$（对称分布与 $X$ 同分布），$\text{Cov}(X,Y)=E[X^2]E[S]-E[X]E[Y]=0$（不相关），但 $X+Y$ 在 $S=-1$ 时恒为 0（概率 1/2），不是正态。$(X,Y)$ 不服从二元正态。这一正例反过来说明：定理 2.44 的四条性质（边际正态、条件正态、线性组合正态、二次型 $\chi^2$）必须以"联合正态"为前提，不能由各分量边际正态推出。

**二维 Cholesky 构造**：任意二元正态（零均值，协方差矩阵 $\Sigma=\begin{pmatrix}1&\rho\\\rho&1\end{pmatrix}$）都可由两个独立标准正态 $Z_1,Z_2$ 经下三角矩阵线性变换得到：

$$\begin{pmatrix}X_1\\X_2\end{pmatrix} = LZ = \begin{pmatrix}1 & 0\\ \rho & \sqrt{1-\rho^2}\end{pmatrix}\begin{pmatrix}Z_1\\Z_2\end{pmatrix},\quad \text{即 } X_1=Z_1,\ X_2=\rho Z_1+\sqrt{1-\rho^2}Z_2$$

**这个 $L$ 是解出来的**：设 $X_1=Z_1$、$X_2=aZ_1+bZ_2$（$Z_2$ 独立），两个未知数配两个条件——$\mathrm{Cov}(X_1,X_2)=a=\rho$，$\mathrm{Var}(X_2)=a^2+b^2=1$，解得 $a=\rho$、$b=\sqrt{1-\rho^2}$（取正根，取负根只是把 $Z_2$ 换成 $-Z_2$，同分布）。$\sqrt{1-\rho^2}$ 并非凑出，是被"方差必须为 1"逼出来的。

验证：$X_1\sim N(0,1)$；独立正态的线性组合仍正态，故 $X_2\sim N(0,\rho^2+(1-\rho^2))=N(0,1)$；$\text{Cov}(X_1,X_2)=\text{Cov}(Z_1,\rho Z_1+\sqrt{1-\rho^2}Z_2)=\rho$。这正是 $\Sigma=LL^T$（Cholesky 分解）的二维显式形式，也是模拟任意相关结构二元正态的标准方法。

**为什么验三行就够**：正态分布由均值向量与协方差矩阵唯一确定，验完全部一阶二阶矩，分布即唯一，不必碰密度、不必算雅可比。矩阵形式一行可得：$\mathrm{Cov}(LZ)=L\,\mathrm{Cov}(Z)\,L^T=LIL^T=LL^T=\Sigma$，二维那三行只是把它拆开写。

**与条件分布互为逆用**：5.5 给出 $X_2\mid X_1=x\sim N(\rho x,\,1-\rho^2)$，把这句话倒过来读就是构造式——$X_2=\rho X_1+\sqrt{1-\rho^2}Z_2$，前项是条件均值、后项是残差。Cholesky 的统计含义即"把相关拆成能被 $X_1$ 解释的部分与独立残差"，残差方差 $1-\rho^2$ 就是条件方差，$\rho^2$ 就是 $R^2$。

**一般情形**：$\sigma_1\neq\sigma_2$ 时 $L=\begin{pmatrix}\sigma_1&0\\ \rho\sigma_2&\sigma_2\sqrt{1-\rho^2}\end{pmatrix}$，即 $X_2=\rho\frac{\sigma_2}{\sigma_1}X_1+\sigma_2\sqrt{1-\rho^2}Z_2$，斜率正是回归系数。

**边界**：$\rho\to\pm1$ 时短轴 $\sqrt{1-\rho^2}\to0$，$\Sigma$ 不再正定，$X$ 落在直线 $X_2=\pm X_1$ 上、没有二维密度——这正是密度公式分母必须带 $\sqrt{1-\rho^2}$ 的原因。

**不相关 ⇔ 独立的 MGF 证明**：二元正态的联合 MGF 为

$$E[e^{t_1 X_1+t_2 X_2}] = \exp\!\left(t_1\mu_1+t_2\mu_2+\tfrac12\text{Var}(t_1 X_1+t_2 X_2)\right)$$

当 $\text{Cov}(X_1,X_2)=0$ 时，$\text{Var}(t_1 X_1+t_2 X_2)=t_1^2\text{Var}(X_1)+t_2^2\text{Var}(X_2)$，指数分解为两部分之和，即

$$E[e^{t_1 X_1+t_2 X_2}] = E[e^{t_1 X_1}]\,E[e^{t_2 X_2}]$$

由 MGF 唯一性，$X_1,X_2$ 独立。

**推论（正交线性组合仍独立）**：若 $X,Y$ 独立同分布 $N(0,1)$，则 $X+Y$ 与 $X-Y$ 独立且都 $\sim N(0,2)$。证明：$\text{Cov}(X+Y,X-Y)=\text{Var}(X)-\text{Var}(Y)=0$，且 $(X+Y,X-Y)$ 是 $(X,Y)$ 的可逆线性变换，仍为二元正态，由"二元正态不相关⇔独立"得独立。这是方差分析中"组间平方和与组内平方和独立"的根源（协方差性质的系统整理见 [[概率论MIT/笔记/04-随机变量进一步专题/L12 独立随机变量之和与协方差#2.2 协方差性质|L12 §2.2]]）。

**MVN 等高线的几何意义**：指数部分二次型 $(x-\mu)^T\Sigma^{-1}(x-\mu)=c$ 是椭球：$\mu$ 只平移分布位置；$\Sigma$ 的**特征向量**决定椭球的主轴方向，**特征值**决定主轴方向上的尺度（特征值越大该方向拉得越长）。当 $\Sigma=I$ 时退化为圆（球对称）；当 $\Sigma$ 有大特征值时，分布沿对应特征向量方向被拉长。

### 5.5 二元正态的条件分布

对上述二维正态，给定 $X=x$ 时 $Y$ 的条件分布仍为正态，参数为

$$Y\mid X=x \sim N\!\left(\mu_Y + \rho\frac{\sigma_Y}{\sigma_X}(x-\mu_X),\ \sigma_Y^2(1-\rho^2)\right)$$

**这两个参数是怎么来的（正交分解）**：把 $Y$ 的偏差拆成"能被 $X$ 解释的部分"与"残差"两块，

$$Y-\mu_Y=\underbrace{\frac{\sigma_{XY}}{\sigma_X^2}(X-\mu_X)}_{\text{线性可解释部分}}+\underbrace{\varepsilon}_{\text{残差}},\qquad \beta:=\frac{\sigma_{XY}}{\sigma_X^2}$$

残差的两条性质直接代进去算：

$$\operatorname{Cov}(\varepsilon,X)=\sigma_{XY}-\beta\sigma_X^2=0,\qquad \operatorname{Var}(\varepsilon)=\sigma_Y^2-2\beta\sigma_{XY}+\beta^2\sigma_X^2=\sigma_Y^2-\frac{\sigma_{XY}^2}{\sigma_X^2}$$

$(X,\varepsilon)$ 是 $(X,Y)$ 的线性变换，故仍为二元正态；由协方差为 $0$ 及 §5.4 的"二元正态内不相关即独立"得 $\varepsilon\perp X$。于是给定 $X=x$ 时 $\varepsilon$ 的分布一点没变，整条式子只剩常数平移：

$$\mathbb{E}[Y\mid X=x]=\mu_Y+\beta(x-\mu_X)+\mathbb{E}\varepsilon=\mu_Y+\beta(x-\mu_X),\qquad \operatorname{Var}(Y\mid X=x)=\operatorname{Var}(\varepsilon)=\sigma_Y^2-\frac{\sigma_{XY}^2}{\sigma_X^2}$$

条件方差之所以**不含 $x$**，正是因为 $\varepsilon\perp X$：残差里没有 $X$ 的任何信息，$X$ 取什么值都不改变它的大小。用 $\sigma_{XY}=\rho\sigma_X\sigma_Y$ 换算即得 $\sigma_Y^2(1-\rho^2)$。

**同一件事的密度算法（配方）**：把 §5.4 联合密度指数里的二次型按 $y$ 配平方。记 $u=(x-\mu_X)/\sigma_X$、$v=(y-\mu_Y)/\sigma_Y$，则

$$u^2-2\rho uv+v^2=(v-\rho u)^2+(1-\rho^2)u^2$$

代回密度，$e^{-u^2/2}$ 那一块连同系数 $1/(\sqrt{2\pi}\sigma_X)$ 正好凑成 $f_X(x)$，剩下

$$f_{Y\mid X}(y\mid x)=\frac{1}{\sqrt{2\pi(1-\rho^2)}\,\sigma_Y}\exp\left(-\frac{(v-\rho u)^2}{2(1-\rho^2)}\right)$$

而 $v-\rho u=\dfrac{1}{\sigma_Y}\Big[y-\big(\mu_Y+\rho\frac{\sigma_Y}{\sigma_X}(x-\mu_X)\big)\Big]$，所以这是均值为 $\mu_Y+\rho\frac{\sigma_Y}{\sigma_X}(x-\mu_X)$、方差为 $\sigma_Y^2(1-\rho^2)$ 的正态密度。**配方的全部作用就是把联合密度拆成"边际 × 条件"，条件那部分自动落成正态**，均值和方差就写在指数和系数里。

**哪些性质不需要正态**：$\mu_Y+\frac{\sigma_{XY}}{\sigma_X^2}(X-\mu_X)$ 作为**最优线性预测** $L(Y\mid X)$，对任意二阶矩有限的联合分布都成立（斜率和截距由 $\operatorname{Cov}(\varepsilon,X)=0$ 这条正交条件解出，与 §5.4 的 Cholesky 构造同源）。差别在于：一般分布下 $\mathbb{E}[Y\mid X]$ 未必是 $X$ 的线性函数，$\operatorname{Var}(Y\mid X)$ 也是随机变量，只能说它的期望等于 $\sigma_Y^2(1-\rho^2)$（全方差公式）；只有联合正态时，这两条才恰好变成"条件期望就是这条直线、条件方差恒等于这个常数"。

两个值得记住的特点：

- **条件均值是 $x$ 的线性函数**：斜率 $\rho\sigma_Y/\sigma_X$ 就是总体回归系数，这是线性回归的"正态母体"版本；
- **条件方差不依赖于 $x$**：$\sigma_Y^2(1-\rho^2)$ 是常数，比边际方差 $\sigma_Y^2$ 小一个因子 $(1-\rho^2)$。$\rho$ 越接近 $\pm1$，知道 $X$ 后 $Y$ 的剩余波动越小；$\rho=0$ 时条件方差回到 $\sigma_Y^2$（与独立一致）。

**机器人传感器例**：两传感器独立测量同一位置，校准后 $\mu_X=\mu_Y=0$、$\sigma_X=\sigma_Y=1$，但因共享环境干扰 $\rho=0.8$。已知 $X=1$ 后，$Y$ 的条件均值与条件方差各是多少？

> [!note]- 解答
> 条件均值为 $0.8\cdot1=0.8$，条件方差为 $1-0.64=0.36$——知道 $X=1$ 这一信息把 $Y$ 的方差从 1 降到 0.36，**条件均值解释了 $Y$ 总方差的 64%**（即 $\rho^2$，也是一元线性回归的决定系数 $R^2$）。

**定理 2.44**：令 $X \sim N(\mu, \Sigma)$，分块 $X = (X_a, X_b)$、$\mu = (\mu_a, \mu_b)$、$\Sigma = \begin{pmatrix} \Sigma_{aa} & \Sigma_{ab} \\ \Sigma_{ba} & \Sigma_{bb} \end{pmatrix}$，则：

1. **边际**：$X_a \sim N(\mu_a, \Sigma_{aa})$；
2. **条件**：给定 $X_a = x_a$，$X_b$ 的条件分布为

$$X_b | X_a = x_a \sim N\left(\mu_b + \Sigma_{ba}\Sigma_{aa}^{-1}(x_a - \mu_a),\ \Sigma_{bb} - \Sigma_{ba}\Sigma_{aa}^{-1}\Sigma_{ab}\right)$$

3. **线性组合**：若 $a$ 是向量，则 $a^T X \sim N(a^T\mu, a^T\Sigma a)$；
4. **二次型**：$V = (X-\mu)^T\Sigma^{-1}(X-\mu) \sim \chi_k^2$。

> **白话解读**：多元正态的**边际和条件分布还是正态**——"正态家族闭合性"。条件均值 $\mu_b + \Sigma_{ba}\Sigma_{aa}^{-1}(x_a - \mu_a)$ 是 $x_a$ 的**线性函数**，这正是线性回归的"正态母体"版本（第 13 章）；二次型 $\sim \chi^2_k$ 是第 10 章 Wald 检验的推广形式。

---

## 6. 例题

**例 1（多项分布概率）**：掷骰子 10 次，$X = (X_1, \cdots, X_6)$（各面点数计数），$p = (1/6, \cdots, 1/6)$。求各面点数恰好出现 $2, 2, 2, 2, 1, 1$ 次的概率。

> [!note]- 解答
> $$P(X_1 = 2, X_2 = 2, X_3 = 2, X_4 = 2, X_5 = 1, X_6 = 1) = \frac{10!}{2!2!2!2!1!1!}\left(\frac{1}{6}\right)^{10}$$

**考点**：[[#4.1 定义|多项分布]]、[[#4. 多项分布|多项式系数]]

**例 2（边际退回二项）**：$X \sim \text{Multinomial}(n, p)$，$X_1$ 的边际分布是什么？

> [!note]- 解答
> $X_1 \sim \text{Binomial}(n, p_1)$——"第 1 种颜色 vs 其他所有颜色"。

**考点**：[[#4.2 边际分布（引理 2.42）|边际二项]]、[[#4.3 合并性质与条件分布|合并性质]]、[[统计学完全教程/第2章 随机变量/p04 第2章 随机变量（二）重要的离散分布.md#4. 二项分布|二项分布]]

**例 3（多元正态线性组合）**：$(X_1, X_2) \sim N(\mu, \Sigma)$，求 $X_1 + X_2$ 的分布。

> [!note]- 解答
> $X_1 + X_2 = (1,1)(X_1,X_2)^T \sim N(\mu_1 + \mu_2,\ \sigma_1^2 + \sigma_2^2 + 2\sigma_{12})$，其中 $\sigma_{12} = \text{Cov}(X_1, X_2)$。这与一元正态可加性（$p$05 第 3 性质）一致（独立随机变量之和的方差一般公式见 [[概率论MIT/笔记/04-随机变量进一步专题/L12 独立随机变量之和与协方差#2.4 和的方差|L12 §2.4]]）。

**考点**：[[#5.2 一般多元正态|线性组合]]、[[统计学完全教程/第3章 数学期望/p10 第3章 数学期望（二）方差协方差与数字特征.md#4.3 线性组合的方差（定理 3.20）|方差公式]]

**例 4（二次型）**：$X \sim N(\mu, \Sigma)$（$k$ 维），$(X-\mu)^T\Sigma^{-1}(X-\mu)$ 服从什么分布？

> [!note]- 解答
> $(X-\mu)^T\Sigma^{-1}(X-\mu) \sim \chi_k^2$。这是后面构造"多维置信域/检验统计量"的标准量（对比一元：$Z^2 \sim \chi_1^2$）。

**考点**：[[#5.5 二元正态的条件分布|二次型χ²]]、[[#5.3 两个构造定理|构造定理]]

---

## 7. 本节重点

> **本节重点**：
> - 多元独立：$P(X_1 \in A_1, \cdots, X_n \in A_n) = \prod_i P(X_i \in A_i)$ ⇔ $f = \prod_i f_i$。
> - **IID**：独立 + 同分布，记 $X_1, \cdots, X_n \sim F$——统计推断的基石假设。
> - 多项分布 $X \sim \text{Multinomial}(n,p)$：多项式系数 $\frac{n!}{x_1!\cdots x_k!}$，边际 $X_j \sim \text{Binomial}(n,p_j)$。
> - 多元正态 $N(\mu,\Sigma)$：线性变换构造 $X = \mu + \Sigma^{1/2}Z$；边际/条件/线性组合仍是正态；二次型 $\sim \chi^2$。
> - **常见坑**：把多项分布的"次数向量"当成"概率向量"；多元正态的 $\Sigma$ 是协方差矩阵（对角线是方差）；条件方差 $\Sigma_{bb} - \Sigma_{ba}\Sigma_{aa}^{-1}\Sigma_{ab}$ 忘减第二项。
