# 《统计学完全教程》第5章 收敛（下）：中心极限定理与 Delta 方法 - 笔记

![[统计学完全教程/第5章 收敛与极限/figure/p14 第5章 收敛（下）中心极限定理与Delta方法-导图.canvas|720]]

> **参考来源**：课本第 5 章 5.4–5.5 节（中心极限定理、Delta 方法）；**视频主讲：MIT 6.041SC**（BV1JZhFzYEXH 上集）L19（上 p191–p197：中心极限定理与二项正态近似）；**讲义参考：MIT 18.600 Lecture 31**（本地 `原始材料\MIT18.600\Lecture31.pdf`：中心极限定理；Delta 方法不在 18.600 范围）；18.650 视频无对应集；补充讲义 CMU 36-705 Lec6（随机阶记号、Lyapunov CLT）。**武大课件**：刘常钰《工科概率论与数理统计》Lecture_3_1 补充 A、B（特征函数与 CLT 证明线索），补入 §4.3。

> [!tip] 期末复习｜武大 Lecture 3_1 第 53–84 页，复习第 4 页
> **先掌握**　会标准化、连续性修正、用样本标准差替代总体标准差，并用 Delta 方法求变换后的方差。
>
> **复习顺序**　Berry–Esseen、多元 CLT、二阶 Delta 都有课件依据。第 83–84 页把特征函数证明列为补充。

## 目录
- [[#1. 核心概念]]
- [[#2. 中心极限定理 CLT]]
- [[#3. Berry-Esseen 界]]
- [[#4. Delta 方法]]
- [[#5. 随机阶记号]]
- [[#6. 例题]]
- [[#7. 本节重点]]

---

## 1. 核心概念

第 5 章下半部分给出**渐近正态**的两个主定理：CLT（均值近似正态）和 Delta 方法（均值的函数也近似正态）。统计推断（置信区间、检验、p 值）几乎全部建立在"$\sqrt{n}(\hat\theta_n - \theta) \leadsto N(0, \sigma^2)$"这一范式上。

---

## 2. 中心极限定理 CLT

**定理 5.8（中心极限定理）**：$X_1, \cdots, X_n$ 为 IID，$\mu = \mathbb{E}(X_i)$，$\sigma^2 = \mathbb{V}(X_i)$（$0 < \sigma^2 < \infty$），则：

$$\frac{\sqrt{n}(\bar{X}_n - \mu)}{\sigma} \leadsto N(0,1)$$

（定理的陈述、含义与"$\sqrt{n}$ 尺度"的说明见 [[概率论MIT/笔记/05-极限定理/L19 中心极限定理#1.1 中心极限定理|L19 §1.1]]–§1.2。）

即对任意实数 $x$：

$$P\left(\frac{\sqrt{n}(\bar{X}_n - \mu)}{\sigma} \le x\right) \to \Phi(x) = \int_{-\infty}^x \frac{1}{\sqrt{2\pi}}e^{-u^2/2}du$$

**等价表述**：$\bar{X}_n \approx N(\mu, \sigma^2/n)$，或 $\sum_{i=1}^n X_i \approx N(n\mu, n\sigma^2)$（两种写法的选择与使用场合见 [[概率论MIT/笔记/05-极限定理/L19 中心极限定理#2.1 正态近似的两种写法|L19 §2.1]]）。

![[p14_clt_experiment.png]]

**连续性修正（离散变量用正态近似时）**：当被近似的随机变量 $S$ 只取整数值（如二项、泊松），用连续正态 $Y\approx N(n\mu,n\sigma^2)$ 近似 $P(a\le S\le b)$ 时，应在整数区间两端各向外延伸半个单位：

$$P(a\le S\le b) \approx P(a-1/2 \le Y \le b+1/2)$$

（连续性修正的原理与演示见 [[概率论MIT/笔记/05-极限定理/L19 中心极限定理#2.3 连续性修正|L19 §2.3]]。）

直觉：离散点 $k$ 对应连续近似中长度为 1、中心在 $k$ 的条形；$S\in[a,b]$ 等价于条形覆盖的连续区间是 $[a-1/2, b+1/2]$。

![[p14_continuity_correction.png]]

**例**：$S\sim\text{Bin}(100, 1/2)$，求 $P(45\le S\le 55)$。

> [!note]- 解答
> （二项正态近似的 De Moivre–Laplace 形式与同类演示见 [[概率论MIT/笔记/05-极限定理/L19 中心极限定理#2.2 二项分布的正态近似（De Moivre-Laplace）|L19 §2.2]]。）精确值约为 0.7287。不做修正：$P(45\le Y\le55)=P((45-50)/5\le Z\le(55-50)/5)=\Phi(1)-\Phi(-1)=0.6826$；做半格修正：$P(44.5\le Y\le55.5)=\Phi(1.1)-\Phi(-1.1)=0.7286$，与精确值几乎一致。

**考点**：[[#3. Berry-Esseen 界|Berry-Esseen]]、[[统计学完全教程/第5章 收敛与极限/p13 第5章 收敛（上）收敛类型与大数定律.md#2.3 依分布收敛|依分布收敛]]

**中心近似好 ≠ 尾部近似好**：同一 $n=100$ 二项分布，中心区间 $[45,55]$ 修正后误差仅 $10^{-4}$；但稀有事件 $P(S=0)$ 用 $P(-0.5\le Y\le 0.5)$ 近似约为 0.242，真实值仅 $2^{-100}\approx 10^{-30}$，误差十几个数量级。原因是 CLT 描述的是"中心附近"的分布形状，而尾部被正态的指数衰减严重高估——在稀有事件、尾部风险、极端值推断中不能直接套 CLT（近似质量的讨论——中心好、尾部差，以及何时该改用泊松近似——见 [[概率论MIT/笔记/05-极限定理/L19 中心极限定理#2.4 近似质量|L19 §2.4]]、§3.2）。

**证明思路（MGF 法）**：这里证的就是定理本身——标准化样本均值的分布收敛到 $N(0,1)$，只是不走「卷积」而走「MGF」这条通道。设 $\phi$ 为 $X_i$ 的 MGF（在 0 附近存在）。$Y_i = (X_i - \mu)/\sigma$，$M_{Y}(t) = \phi(t/\sigma)e^{-\mu t/\sigma}$，$M_Y(0) = 1$，$M_Y'(0) = E[Y_i] = 0$，$M_Y''(0) = E[Y_i^2] = 1$。记 $Z_n = \frac{\sqrt{n}(\bar X_n-\mu)}{\sigma} = \frac{1}{\sqrt n}\sum_{i=1}^n Y_i$，由独立得

$$M_n(t) = \left[M_Y\left(\frac{t}{\sqrt{n}}\right)\right]^n$$

对 $M_Y(t/\sqrt{n})$ 做二阶泰勒展开：$M_Y\left(\frac{t}{\sqrt{n}}\right) = 1 + \frac{t^2}{2n} + o\left(\frac{1}{n}\right)$，因此 $M_n(t) \to e^{t^2/2}$ = $N(0,1)$ 的 MGF。

**幂次与阶数正好配对**：$\sqrt n$ 缩放后，一阶项是 $O(n^{-1/2})$、二阶项是 $O(n^{-1})$、三阶以上是 $O(n^{-3/2})$；取 $n$ 次幂分别趋于 $0$、常数 $\frac{t^2}{2}$、$0$。所以只需展开到二阶，而 $\frac{t^2}{2}$ 恰来自 $M_Y''(0)=1$——方差归一成 $1$，指数上才正好是 $\frac{t^2}{2}$ 而不是 $\frac{ct^2}{2}$。反过来，若不做 $\sqrt n$ 缩放、直接看 $\bar X_n$，二阶项是 $O(n^{-2})$，取幂后消失，极限退化为常数——那正是大数定律。

**"MGF 收敛 → 分布收敛"这一步的依据**是 Lévy 连续性定理：若 $M_n(t)$ 在 $t=0$ 的某邻域内逐点收敛到某个随机变量的 MGF，则 $Z_n \xrightarrow{d} Z$。它比 p11 定理 3.33（MGF 处处相同 ⇒ 分布相同）更强，因为这里是极限而非相等（[[统计学完全教程/第3章 数学期望/p11 第3章 数学期望（三）条件期望与矩母函数#5.3 MGF 的性质（引理 3.31）|p11 §5.3]]）。代价是要求 MGF 在 0 邻域存在，重尾分布（柯西、帕累托）不满足，故完整证明改用恒存在的特征函数 $\varphi(t)=E[e^{itX}]$（CLT 证明思路的展开与推广形式见 [[概率论MIT/笔记/05-极限定理/L19 中心极限定理#3.3 CLT 的推广与证明思路|L19 §3.3]]）。

> **白话解读**：对独立同分布、方差有限且为正的样本，标准化后的样本均值都收敛到标准正态。$n$ 越大，$\bar{X}_n$ 越像 $N(\mu, \sigma^2/n)$。这就是"正态分布无处不在"的原因——大量独立小效应的叠加必正态。这正是第 18 讲之前 Wasserman 说的"CLT 是统计推断的心脏"。

**例 5.9**：$X_1, \cdots, X_n \sim \text{Bernoulli}(p)$，$\hat p_n = \bar{X}_n$，$\sigma^2 = p(1-p)$。$\hat p_n$ 的渐近分布是什么？

> [!note]- 解答
> $$\frac{\sqrt{n}(\hat p_n - p)}{\sqrt{p(1-p)}} \leadsto N(0,1), \quad \text{即} \quad \hat p_n \approx N\left(p, \frac{p(1-p)}{n}\right)$$

**考点**：[[统计学完全教程/第5章 收敛与极限/p13 第5章 收敛（上）收敛类型与大数定律.md#2.3 依分布收敛|依分布收敛]]、[[统计学完全教程/第6章 模型统计推断与学习/p15 第6章 模型统计推断与学习.md#4.4 标准误|标准误]]

**例 5.10**：$X \sim \text{Poisson}(n)$（均值=方差=$n$），$X = \sum_{i=1}^n Y_i$（$Y_i \sim \text{Poisson}(1)$ 独立）。$X$ 标准化后收敛到什么分布？

> [!note]- 解答
> $$\frac{X - n}{\sqrt{n}} \leadsto N(0,1), \quad X \approx N(n, n)$$
>
> （泊松与正态近似的取舍判据见 [[概率论MIT/笔记/05-极限定理/L19 中心极限定理#3.2 泊松 vs 正态近似|L19 §3.2]]。）

> **白话解读**：泊松（参数 $n$ 很大时）可用正态近似——均值 $n$、方差 $n$。这是"大数目的稀有事件计数 ≈ 正态"的体现。

**考点**：[[统计学完全教程/第5章 收敛与极限/p13 第5章 收敛（上）收敛类型与大数定律.md#2.3 依分布收敛|依分布收敛]]、[[统计学完全教程/第6章 模型统计推断与学习/p15 第6章 模型统计推断与学习.md#4.4 标准误|标准误]]

---

## 3. Berry-Esseen 界

CLT 只给"极限"，不回答"$n$ 多大才够"。Berry-Esseen 给出**收敛速度**：

**定理 5.11**：$X_1, \cdots, X_n$ 为 IID，$\mu = \mathbb{E}(X_i)$，$\sigma^2 = \mathbb{V}(X_i)$，$\gamma = \mathbb{E}|X_i - \mu|^3 < \infty$。设 $Z_n = \frac{\sqrt{n}(\bar{X}_n - \mu)}{\sigma}$，$F_n$ 为其 CDF，则：

$$\sup_x |F_n(x) - \Phi(x)| \le \frac{33\gamma}{4\sigma^3\sqrt{n}}$$

> **白话解读**：CLT 近似的误差以 $O(1/\sqrt{n})$ 衰减，常数由三阶绝对矩 $\gamma$ 决定。**偏态/厚尾分布（$\gamma$ 大）需要更大的 $n$** 才能让正态近似可靠。$\sqrt{n}$ 速率的直觉：标准化幅度是 $1/\sqrt{n}$，误差自然也是这个量级。

---

## 4. Delta 方法

**这一节要解决什么问题**：前面几节的终点是 $\bar X_n \approx N(\mu, \sigma^2/n)$，说的是"样本均值本身"的近似分布。但统计里真正要用的往往是**均值的函数**：估计速率时用 $\hat\lambda = 1/\bar X$，估计对数尺度时用 $\log \bar X$，估计变异程度时用 $\hat p(1-\hat p)$。这些量都不是 $\bar X_n$ 的线性函数，所以 $g(\bar X_n)$ 的分布**不能**由 $\bar X_n$ 的正态近似直接读出——$1/\bar X_n$ 并不服从正态，把正态的均值和方差往 $g$ 里一塞是错的。

Delta 方法回答的就是这一步：**已知 $\sqrt n(Y_n-\theta)$ 的极限分布，求 $\sqrt n(g(Y_n)-g(\theta))$ 的极限分布**。它用的工具只有一次一阶泰勒展开，本质是"在 $\theta$ 附近用切线代替曲线"。

### 4.1 单变量 Delta 方法

**定理 5.12（Delta 方法）**：$Y_n$ 满足 $\sqrt{n}(Y_n - \theta) \leadsto N(0, \sigma^2)$，$g$ 在 $\theta$ 处可导且 $g'(\theta) \ne 0$，则：

$$\sqrt{n}(g(Y_n) - g(\theta)) \leadsto N(0, \sigma^2(g'(\theta))^2)$$

**证明思路**：把"一次一阶泰勒展开"写成可以逐项取极限的形式。

1. 在 $\theta$ 处展开：$g(Y_n) = g(\theta) + g'(\theta)(Y_n - \theta) + R_n$，余项 $R_n = O_p\big((Y_n-\theta)^2\big)$（二阶泰勒的拉格朗日余项，因为 $Y_n\to\theta$）；
2. 移项并乘 $\sqrt{n}$：$\sqrt{n}\big(g(Y_n) - g(\theta)\big) = g'(\theta)\cdot\sqrt{n}(Y_n - \theta) + \sqrt{n}\,R_n$；
3. 第一项由题设直接给出 $\leadsto N(0,\sigma^2)$；第二项的量级是 $\sqrt{n}\cdot O_p(n^{-1}) = O_p(n^{-1/2})$，故依概率趋于 $0$，可扔；
4. 由 Slutsky 定理，常数 $g'(\theta)$ 乘一个依分布收敛的正态仍是正态，加上一个趋于 $0$ 的项不改变极限，得 $N\big(0,\sigma^2(g'(\theta))^2\big)$。

注意第 3 步的量纲：$Y_n-\theta$ 本身是 $O_p(n^{-1/2})$，平方后是 $O_p(n^{-1})$，再乘 $n^{1/2}$ 得 $n^{-1/2}$。**余项能被扔掉，是因为它比一阶项矮了一个 $\sqrt{n}$ 的量级**——这正是 $g'(\theta)\ne0$ 必须写进条件的原因：一阶项一旦为 0，它就压不住余项，$\sqrt{n}$ 的尺度也就不够用了。

**为什么"乘以斜率"就是全部**：$g$ 在 $\theta$ 附近近似为一条直线，直线不改变分布的形状，只把横向距离按斜率放大。所以 $Y_n$ 的误差 $Y_n-\theta$ 被替换成 $g'(\theta)(Y_n-\theta)$：中心从 $\theta$ 搬到 $g(\theta)$，标准差从 $\sigma/\sqrt{n}$ 变成 $|g'(\theta)|\sigma/\sqrt{n}$。$g'$ 取负号不影响结论，方差只认绝对值。

![[统计学完全教程/第5章 收敛与极限/figure/p14_Delta方法的切线近似.png|820]]

*沿切线，纵向变化约等于横向变化乘上斜率 $g'(\theta)$。因此标准误乘以 $|g'(\theta)|$，方差乘以 $[g'(\theta)]^2$。*

**例（用 $\bar X_n$ 估计速率）**　设 $X_i$ 独立同分布于 $\mathrm{Exp}(\beta)$，按课件约定 $\beta$ 是尺度，也就是平均等待时间。估计尺度用 $\hat\beta=\bar X_n$，估计速率 $\lambda=1/\beta$ 则用 $\hat\lambda=1/\bar X_n$。后者的渐近分布是什么？

> [!note]- 解答
> 取 $g(x)=1/x$、$g'(\beta)=-1/\beta^2$，则
>
> $$\sqrt{n}\left(\frac{1}{\bar X_n}-\frac{1}{\beta}\right)\leadsto N\left(0,\ \beta^2\cdot\frac{1}{\beta^4}\right)=N\left(0,\frac{1}{\beta^2}\right)$$
>
> 所以 $\hat\lambda\approx N(1/\beta,\,1/(n\beta^2))$。例如平均等待 2 分钟，速率是每分钟 0.5 次。这个近似描述大样本误差；有限样本下，$n>1$ 时由 Jensen 不等式得 $\mathbb E(1/\bar X_n)>1/\beta$，速率估计偏高。

**Slutsky 定理**：若 $X_n\xrightarrow{d}X$、$Y_n\xrightarrow{P}c$（$c$ 为常数），则

$$X_n+Y_n\xrightarrow{d}X+c,\qquad X_nY_n\xrightarrow{d}cX,\qquad X_n/Y_n\xrightarrow{d}X/c\quad(c\ne0)$$

"依分布收敛的项"与"依概率收敛到常数的项"相加/相乘/相除，极限分别是对应组合。Delta 方法证明中把 $g'(\theta)$ 当成常数、把 $o_p(1/\sqrt n)$ 扔掉，靠的就是这条。

**二阶 Delta 方法（$g'(\theta)=0$ 时）**：一阶项消失后，$g(Y_n)-g(\theta)$ 由二阶项主导，而 $(Y_n-\theta)^2$ 是 $O_p(1/n)$ 的量级。此时乘 $\sqrt{n}$ 只能得到 $O_p(n^{-1/2})$，极限是 0——用 $\sqrt{n}$ 已经放大不出非退化的极限了。要放大到 $O_p(1)$，尺度必须换成 $n$：

$$g(Y_n)-g(\theta) = \frac12 g''(\theta)(Y_n-\theta)^2 + o_p\big((Y_n-\theta)^2\big)$$

$$n\bigl(g(Y_n)-g(\theta)\bigr) = \frac12 g''(\theta)\Big[\sqrt{n}(Y_n-\theta)\Big]^2 + o_p(1) \xrightarrow{d} \frac12 g''(\theta)\sigma^2 Z^2,\qquad Z\sim N(0,1)$$

而 $Z^2\sim\chi_1^2$。**例**：$X_i\sim\text{Exp}(1)$，$\theta=1$，$h(x)=(x-1)^2$，则 $h'(1)=0$、$h''(1)=2$，故 $n(\bar X_n-1)^2\xrightarrow{d}\chi_1^2$。

> **白话解读**：**"均值的函数 ≈ 均值处的函数 + 斜率×误差"**——一阶泰勒近似把问题线性化。$g$ 是光滑函数时，$g(\bar{X}_n) \approx N(g(\mu),\ (g'(\mu))^2 \sigma^2/n)$。方差乘上"斜率平方"。
>
> **用途**：$\hat\theta = 1/\bar{X}$、$e^{\hat\theta}$、$\log \hat\theta$、$\hat p(1-\hat p)$ 等估计量的渐近分布都能由 Delta 方法得到。

**考点**：[[#2. 中心极限定理 CLT|中心极限定理]]、[[统计学完全教程/第5章 收敛与极限/p13 第5章 收敛（上）收敛类型与大数定律.md#2.3 依分布收敛|依分布收敛]]

### 4.2 多变量 Delta 方法

**前提定理（多变量 CLT）**：$Y_1,\ldots,Y_n$ 为 $k$ 维 iid 随机向量，均值向量 $\mu$、协方差矩阵 $\Sigma$（有限），则样本均值向量满足：

$$\sqrt{n}(\bar{Y}_n - \mu) \xrightarrow{d} N_k(0,\ \Sigma)$$

**证明思路（Cramér–Wold）**。令 $Z_n=\sqrt n(\bar Y_n-\mu)$。只需验证对任意固定向量 $a$ 都有 $a^\top Z_n\xrightarrow{d}N(0,a^\top\Sigma a)$。因为 $a^\top Y_i$ 是一维独立同分布样本，均值为 $a^\top\mu$，方差为 $a^\top\Sigma a$，可以直接用一维 CLT。若该方差为零，投影后的中心化变量恒为零。

**定理 5.14（多变量版本）**：$\nabla g$ 为梯度（在 $\theta$ 处取值），$Y_n$ 满足 $\sqrt{n}(Y_n - \theta) \leadsto N(0, \Sigma)$，则：

$$\sqrt{n}(g(Y_n) - g(\theta)) \leadsto N(0,\ \nabla g(\theta)^T\Sigma\nabla g(\theta))$$

多变量版与单变量版只差一个替换：**斜率 $g'(\theta)$ 换成梯度 $\nabla g(\theta)$，方差 $\sigma^2(g')^2$ 换成二次型 $\nabla g^T\Sigma\nabla g$**。理由同 §4.1 的"直线局部替代"：$g$ 在 $\theta$ 附近是线性的，$g(Y_n)-g(\theta)\approx\nabla g(\theta)^T(Y_n-\theta)$，而线性变换 $y\mapsto\nabla g^T y$ 把协方差矩阵 $\Sigma$ 变换成 $\nabla g^T\Sigma\nabla g$（标量）；当 $\Sigma$ 是对角阵、$\nabla g=(1,-1)$ 时它就退化成方差相加。

**记号**：$n$ 始终是**样本量，是个标量**；$Y_n$、$\theta$、$\nabla g(\theta)$ 是 $k$ 维向量，$\Sigma$ 是 $k\times k$ 矩阵。写法 $\sqrt n(Y_n-\theta)$ 的意思是"把向量的**每个分量都乘上** $\sqrt n$"，并不是向量与向量相乘。而 $g:\mathbb R^k\to\mathbb R$ 是标量值函数，所以 $\sqrt n\big(g(Y_n)-g(\theta)\big)$ 是**标量**，它的极限方差 $\nabla g^T\Sigma\nabla g$ 也是标量——一个 $1\times k$ 的行向量乘 $k\times k$ 矩阵再乘 $k\times1$ 的列向量，维度上就是 $1\times1$。

**证明思路**：多变量泰勒展开 $g(y) = g(\theta) + \nabla g(\theta)^T(y-\theta) + \text{余项}$，余项 $= o_p(\|y - \theta\|)$，乘 $\sqrt{n}$ 后消失，再用多变量 Slutsky 定理整理。

> **白话解读**：方差变成"梯度转置 × 协方差矩阵 × 梯度"（二次型）。$g$ 的每个分量方向上的不确定性按梯度权重累加。**估计多个参数的函数**（如比例差 $g(p_1,p_2) = p_1 - p_2$）时用这个版本。

### 4.3 特征函数：为什么 CLT 可以证（武大课件补充 A、B）

> [!info] 课件补充
> Lecture 3_1 第 83–84 页标为补充。先能用 CLT 算概率，再读特征函数证明。

前面把 CLT 当结论用；课件用「补充 A、B」两页交代了它的证明工具——特征函数（characteristic function）。

**定义**：$\varphi_X(t)=\mathbb E\,e^{itX}=\mathbb E\cos(tX)+i\,\mathbb E\sin(tX)$，$i^2=-1$。

**三条性质**

1. **总是存在**：$|e^{itX}|=1$，所以期望总存在，不需要任何矩条件；
2. **独立求和 ↔ 相乘**：$X,Y$ 独立时 $\varphi_{X+Y}(t)=\varphi_X(t)\,\varphi_Y(t)$；
3. **唯一确定分布**：分布由特征函数唯一确定；$X_n\xRightarrow{d}X$ 当且仅当 $\varphi_{X_n}(t)\to\varphi_X(t)$ 对每个 $t$ 成立（连续性定理）。

性质 2 把「独立求和」变成「相乘」，这就是用特征函数证 CLT 的关键。

**CLT 的证明线索（有限方差）**：设 $X_i$ 独立同分布、均值 $\mu$、方差 $\sigma^2$，令 $Y_i=\dfrac{X_i-\mu}{\sigma}$（均值 0、方差 1），$Z_n=\dfrac1{\sqrt n}\sum_{i=1}^n Y_i$。对单个 $Y_i$ 的特征函数在 0 附近做二阶展开：$\varphi_Y(u)=1-\dfrac{u^2}{2}+o(u^2)$（$u\to0$）。独立性给出乘积：

$$\varphi_{Z_n}(t)=\varphi_Y\!\left(\frac{t}{\sqrt n}\right)^n=\left(1-\frac{t^2}{2n}+o\!\left(\frac1n\right)\right)^n\longrightarrow e^{-t^2/2}=\varphi_Z(t),$$

最后一步用连续性定理得到 $Z_n\xRightarrow{d}N(0,1)$。二阶展开只用到均值 0 与方差 1——**有限方差条件就在这一步用掉**，CLT 不要求三阶、四阶矩。

---

## 5. 随机阶记号

> [!info] 课件未见单列 · 可后看
> 随机阶记号的系统运算。阅读后续证明时先认出 $o_P(1)$ 表示依概率趋于零。

**定义 5.16（随机阶）**：

$$Y_n = O_p(a_n) \iff \frac{Y_n}{a_n} \xrightarrow{P} 0 \text{ 的补集情形：对任意 } \epsilon \text{ 存在 } M_\epsilon \text{ 使 } P\left(\left|\frac{Y_n}{a_n}\right| > M_\epsilon\right) < \epsilon \text{（最终有界）}$$

$$Y_n = o_p(a_n) \iff \frac{Y_n}{a_n} \xrightarrow{P} 0$$

**例 5.17**：$\sqrt{n}(\bar{X}_n - \mu)$ 与 $\bar{X}_n - \mu$ 各是什么随机阶？依据是哪条定理？

> [!note]- 解答
> $\sqrt{n}(\bar{X}_n - \mu) = O_p(1)$——CLT 说它依分布收敛到 $N(0,\sigma^2)$（分布有界）；$\bar{X}_n - \mu = o_p(1)$——WLLN 说它依概率趋于 0；$\bar{X}_n - \mu = O_p(n^{-1/2})$。

> **白话解读**：$O_p$ 表示"数量级不会超过 $a_n$"（概率意义下的有界），$o_p$ 表示"比 $a_n$ 小得多"（除以 $a_n$ 后趋于 0）。这是渐近论证的"速记语言"——Delta 方法证明里的"余项是 $o_p$ 的所以能扔"就是用它表达。

**学生化（总体 $\sigma$ 未知时仍能用 CLT）**：实践中总体标准差 $\sigma$ 通常未知，只能用样本标准差 $S_n$。由 $S_n^2\xrightarrow{P}\sigma^2$（p10 定理 3.17）及连续映射，$S_n/\sigma\xrightarrow{P}1$。结合 CLT：

$$\frac{\sqrt n(\bar X_n-\mu)}{\sigma}\xrightarrow{d}N(0,1),\qquad \frac{\sigma}{S_n}\xrightarrow{P}1$$

由 Slutsky 定理两式相乘：

$$T_n = \frac{\sqrt n(\bar X_n-\mu)}{S_n}\xrightarrow{d}N(0,1)$$

这就是**学生化统计量**——把 CLT 里的 $\sigma$ 换成样本 $S_n$ 后渐近仍为标准正态。这是构造 $t$ 区间、$t$ 检验的渐近依据（小样本下若总体正态则精确分布是 $t_{n-1}$，见 p05）。

---

## 6. 例题

**例 1（比例估计的 CLT）**：$n = 100$，$X_i \sim \text{Bernoulli}(0.5)$，$\hat p = \bar{X}$。求 $\hat p$ 的近似分布与 $P(|\hat p - 0.5| \le 0.1)$。

> [!note]- 解答
> $\hat p \approx N(0.5, 0.25/100)$，$P(|\hat p - 0.5| \le 0.1) \approx \Phi(2) - \Phi(-2) \approx 0.95$。

**考点**：[[#2. 中心极限定理 CLT|中心极限定理]]、[[统计学完全教程/第5章 收敛与极限/p13 第5章 收敛（上）收敛类型与大数定律.md#2.3 依分布收敛|依分布收敛]]

**例 2（Delta 方法：$g(x) = 1/x$）**：$X_i \sim \text{Exp}(\beta)$，$\bar{X}_n \approx N(\beta, \beta^2/n)$，取 $g(x) = 1/x$。求 $\sqrt{n}\left(\frac{1}{\bar{X}_n} - \frac{1}{\beta}\right)$ 的极限分布。

> [!note]- 解答
> $g'(x) = -1/x^2$，$g'(\beta) = -1/\beta^2$：
>
> $$\sqrt{n}\left(\frac{1}{\bar{X}_n} - \frac{1}{\beta}\right) \leadsto N\left(0,\ \frac{\beta^2}{\beta^4}\right) = N\left(0,\ \frac{1}{\beta^2}\right)$$

**考点**：[[#4.1 单变量 Delta 方法|单变量 Delta]]、[[#2. 中心极限定理 CLT|中心极限定理]]

**例 3（Delta 方法：$g(x) = \log x$）**：$\bar{X}_n \approx N(\mu, \sigma^2/n)$，取 $g(x) = \log x$。求 $\sqrt{n}(\log \bar{X}_n - \log \mu)$ 的极限分布。

> [!note]- 解答
> $g'(x) = 1/x$：
>
> $$\sqrt{n}(\log \bar{X}_n - \log \mu) \leadsto N\left(0, \frac{\sigma^2}{\mu^2}\right)$$

**考点**：[[#4.1 单变量 Delta 方法|单变量 Delta]]、[[#2. 中心极限定理 CLT|中心极限定理]]

**例 4（方差稳定变换思路）**：对泊松 $X \approx N(\lambda, \lambda)$ 取 $g(x) = \sqrt{x}$，渐近方差是多少？这说明什么？

> [!note]- 解答
> 选择 $g$ 使渐近方差常数（与 $\theta$ 无关）。$g'(\lambda) = 1/(2\sqrt\lambda)$，渐近方差 $= \lambda \cdot \frac{1}{4\lambda} = 1/4$——**开方变换稳定泊松方差**。

**考点**：[[#4.1 单变量 Delta 方法|单变量 Delta]]、[[#2. 中心极限定理 CLT|中心极限定理]]

**例 5（多变量 Delta：比例差）**：$\hat p_1, \hat p_2$ 独立，分别来自样本量为 $n_1, n_2$ 的两组观测，$g(p_1, p_2) = p_1 - p_2$。求 $\hat p_1 - \hat p_2$ 的近似分布。

> [!note]- 解答
> 取 $Y_n=(\hat p_1,\hat p_2)$、$\theta=(p_1,p_2)$，梯度 $\nabla g=(1,-1)$。单组情形 $\hat p_i\approx N\big(p_i,\ \frac{p_i(1-p_i)}{n_i}\big)$，两组独立故协方差为 $0$，$\Sigma=\operatorname{diag}\Big(\frac{p_1(1-p_1)}{n_1},\ \frac{p_2(1-p_2)}{n_2}\Big)$。$\Sigma$ 对角时梯度二次型退化成加权相加：
>
> $$\nabla g^T\Sigma\nabla g=\frac{p_1(1-p_1)}{n_1}+\frac{p_2(1-p_2)}{n_2}$$
>
> 于是
>
> $$\hat p_1-\hat p_2\approx N\left(p_1-p_2,\ \frac{p_1(1-p_1)}{n_1}+\frac{p_2(1-p_2)}{n_2}\right)$$
>
> **尺度要小心**：$n_1\ne n_2$ 时没有统一的 $n$，不能直接套定理 5.14 的 $\sqrt n$ 形式，只能写成上面的近似分布。若 $n_1=n_2=n$，定理直接给出 $\sqrt n\big[(\hat p_1-\hat p_2)-(p_1-p_2)\big]\leadsto N\big(0,\ p_1(1-p_1)+p_2(1-p_2)\big)$——与上式是同一句话，只是除以了 $\sqrt n$。
>
> 这里 $g$ 是线性的，本来可以直接用"独立正态相减"得到同样结论；写进 Delta 框架只是为了演示 $\nabla g^T\Sigma\nabla g$ 如何退化成分量方差之和。

**考点**：[[#4.2 多变量 Delta 方法|多变量 Delta]]、[[#2. 中心极限定理 CLT|中心极限定理]]

---

## 7. 本节重点

> **本节重点**：
> - **CLT**：$\frac{\sqrt{n}(\bar{X}_n - \mu)}{\sigma} \leadsto N(0,1)$，即 $\bar{X}_n \approx N(\mu, \sigma^2/n)$——任何分布（二阶矩有限）的均值近似正态；MGF 泰勒展开证明。
> - Berry-Esseen：误差 $\le \frac{33\gamma}{4\sigma^3\sqrt{n}}$——偏态厚尾需要更大 $n$。
> - **Delta 方法**：$\sqrt{n}(g(Y_n) - g(\theta)) \leadsto N(0, \sigma^2(g'(\theta))^2)$——在 $\theta$ 处线性化，方差乘斜率的平方；多变量版本把斜率换成梯度，方差换成二次型 $\nabla g^T\Sigma\nabla g$。
> - （选读）随机阶：$O_p$（数量级有界）、$o_p$（相对 $a_n$ 可忽略）；$\bar{X}_n - \mu = O_p(n^{-1/2})$。
> - **常见坑**：$g'(\theta) = 0$ 时 Delta 方法失效（退化，需要二阶展开）；CLT 要求 $\sigma < \infty$；正态近似在小 $n$ + 强偏态时误差大（Berry-Esseen）。
