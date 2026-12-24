# 概率论板块 6 · Fisher 信息、CRLB 与渐近理论（第9章二）作业（重做册）

> 用法：先自己独立做（动笔或草稿纸），做完再点开每题的「解答」折叠对答案；错题顺着每题的「考点」链接回讲义对应小节重看。

> 对应复习计划：第 6 板块 · 第9章（二）Fisher 信息、Cramér–Rao 与渐近理论（01-04）

> 讲义：[[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法|p18]]、[[统计学完全教程/第9章 参数推断/p19 第9章 参数推断（四）误差尺度与非正态极限|p19]]、[[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计|p20]]

> 原分章作业（第1章 … 第10章、专题、补充习题）原样保留在 `作业/` 里；8 本板块重做册按期末复习计划的 8 个板块切分，总目录见 [[统计学完全教程/作业/00-复习总览|00-复习总览]]。

**本册内容**

- **第9章 参数推断（教材 §9.14 第 6–8 题）**：共 3 节（题目/要点：第 6 题 · 估计正态变量大于零的概率、第 7 题 · 比较两种治疗方案、第 8 题 · 正态模型的 Fisher 信息矩阵）
- **极大似然估计课后补充习题（A 组：M 估计的构造与相合性）**：共 7 题（题目/要点：例题 选择样本正确率最高的分类器、A1 区间内的 Bernoulli MLE、A2 绝对距离与样本中位数、A3 Huber 位置估计、A4 分位数的非对称损失、A5 最小二乘回归与 M 估计、A6 非线性回归与网格搜索）
- **极大似然估计课后补充习题（B 组：Z 估计、MLE 与渐近推断）**：共 6 题（题目/要点：B1 用二阶矩估计标准差、B2 区间测量值的 MLE 与置信区间、B3 振幅超过阈值的概率、B4 参数位于边界时的 MLE、B5 有界得分与二分求根、B6 用真值两侧的符号证明相合）
- **极大似然估计课后补充习题（C 组：CRLB 与估计量改进，C1、C2、C4、C6）**：共 4 节（题目/要点：C1 不同精度的传感器、C2 指数函数的无偏估计、C4 Bernoulli 成功概率的四次方、C6 Poisson 样本方差的改进）

---

## 第9章 参数推断（教材 §9.14 第 6–8 题）

> 来源：Larry Wasserman，《All of Statistics》，§9.14 Exercises，英文版印刷页 147。第 8 题引用的例 9.29 在印刷页 134。
>
> 本次作业第 6、7 题的 (d) 不做。其余小问沿用课本编号。
>
> 用法：每题答案默认收起，点「解答」标题展开；答案后的「考点」一行直接跳到讲义对应小节（Obsidian 与站点都能跳）。
>
> 讲义：[[统计学完全教程/第9章 参数推断/p16 第9章 参数推断（一）矩估计与极大似然.md|p16 矩估计与极大似然]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法.md|p18 渐近理论与 Delta 方法]] · [[统计学完全教程/第9章 参数推断/p19 第9章 参数推断（四）误差尺度与非正态极限.md|p19 误差尺度与非正态极限]]

### 第 6 题 · 估计正态变量大于零的概率

设 $X_1,\ldots,X_n\sim N(\theta,1)$。定义

$$
Y_i=
\begin{cases}
1, & X_i>0,\\
0, & X_i\le 0.
\end{cases}
$$

令 $\psi=\mathbb P(Y_1=1)$。

**(a)** 求 $\psi$ 的极大似然估计量 $\hat\psi$。

**(b)** 求 $\psi$ 的近似 95% 置信区间。

**(c)** 定义 $\tilde\psi=\frac1n\sum_{i=1}^{n}Y_i$。证明 $\tilde\psi$ 是 $\psi$ 的相合估计量。

**(e)** 假设数据实际上不服从正态分布。说明此时 $\hat\psi$ 一般不再是 $\psi$ 的相合估计量。如果 $\hat\psi$ 有极限，它收敛到什么？

> [!note]- 解答（同变性 · Delta 方法 · 相合性 · 模型错位）
> **思路**：这题的骨架是“**参数 → 关注量**”。$\psi$ 不是自由参数，它是 $\theta$ 的函数；于是 (a) 靠同变性白拿，(b) 靠 Delta 方法配误差棒，(c) 换一条不依赖模型的路，(e) 把两条路放在模型错误的情形下对比。
>
> **(a) 先写出 $\psi$ 与 $\theta$ 的关系**。$X_1\sim N(\theta,1)$ 标准化后 $(X_1-\theta)/1\sim N(0,1)$：
> $$\psi=\mathbb P_\theta(X_1>0)=1-\Phi\Big(\frac{0-\theta}{1}\Big)=1-\Phi(-\theta)=\Phi(\theta)$$
> $\theta$ 的 MLE 是样本均值（对 $\ell(\theta)=-\frac12\sum(X_i-\theta)^2$ 求导置零即得），$\hat\theta=\bar X$。由**定理 9.14（同变性）**，把 $\hat\theta$ 代进 $g(\theta)=\Phi(\theta)$ 就是 $\psi$ 的 MLE：
> $$\hat\psi=\Phi(\bar X)$$
> 注意它**不是** $\bar Y$：正态模型用上了每个 $X_i$ 的具体数值，而不只是“是否大于零”，所以两者一般不等。
>
> **(b) Delta 方法配标准误**。$\hat\theta=\bar X$ 的分布是精确的 $N(\theta,1/n)$，即 $\sqrt n(\hat\theta-\theta)\rightsquigarrow N(0,1)$，这里 $I(\theta)=1$（例 9.21）。$g(\theta)=\Phi(\theta)$，$g'(\theta)=\phi(\theta)$（标准正态密度，注意 $\Phi'=\phi$ 在整个实轴上成立），代入定理 9.24：
> $$\sqrt n\big(\hat\psi-\psi\big)\rightsquigarrow N\big(0,\ \phi(\theta)^2\big),\qquad \widehat{\text{se}}(\hat\psi)=\frac{\phi(\bar X)}{\sqrt n}$$
> 其中第二个式子里的 $\phi$ 在 $\hat\theta=\bar X$ 处取值。于是近似 95% 区间
> $$C_n=\hat\psi\pm1.96\,\frac{\phi(\bar X)}{\sqrt n}$$
> **一处值得记的改法**：$\Phi$ 是严格单调的，而 $\bar X$ 的分布精确已知，所以把 $\theta$ 的精确区间两端各过一遍 $\Phi$，得到 $[\Phi(\bar X-1.96/\sqrt n),\ \Phi(\bar X+1.96/\sqrt n)]$——覆盖率是**精确** 95%，而且天然落在 $(0,1)$ 内；Delta 区间是它的一阶线性化，样本少时可能越出 $[0,1]$，也不对称。
> 代入一组数看差别：$n=25$、$\bar X=0.3$ 时 $\hat\psi=\Phi(0.3)=0.618$，$\phi(0.3)=0.381$，$\widehat{\text{se}}=0.076$，Delta 区间约 $(0.468,\,0.768)$；精确区间是 $[\Phi(-0.092),\Phi(0.692)]\approx(0.463,\,0.756)$——下端几乎相同，上端差了 0.01 量级，正是 $\Phi$ 在 0.7 附近比线性更“压”的结果。
>
> **(c) 证明 $\tilde\psi$ 相合**。$\tilde\psi=\bar Y$ 是 IID 均值，$Y_i$ 是 Bernoulli$(\psi)$：
> $$\mathbb E\tilde\psi=\psi,\qquad \mathbb V\tilde\psi=\frac{\psi(1-\psi)}{n}\xrightarrow{n\to\infty}0$$
> 由切比雪夫不等式（或直接弱大数定律）：对任意 $\varepsilon>0$，
> $$\mathbb P\big(|\tilde\psi-\psi|>\varepsilon\big)\le\frac{\psi(1-\psi)}{n\varepsilon^2}\to0$$
> 即 $\tilde\psi\xrightarrow{P}\psi$，相合。**这条证明没有用到正态假设**——只用到 $Y_i$ 独立同分布、方差有限，所以它是非参数结论（$\tilde\psi$ 其实就是“只看指标”时的 Bernoulli 模型 MLE）。顺带 CLT 给出 $\sqrt n(\tilde\psi-\psi)\rightsquigarrow N(0,\psi(1-\psi))$，非参数区间就用它。
>
> **(e) 模型错了会怎样**。设真实分布是某个 $F$（均值 $\mu_F=\mathbb E_F X$ 有限，分布未必正态）。$\bar X$ 由大数定律收敛到 $\mu_F$，$\Phi$ 连续，故
> $$\hat\psi=\Phi(\bar X)\xrightarrow{P}\Phi(\mu_F)$$
> 而真值是 $\psi=F(0)=\mathbb P_F(X>0)$。一般情况下
> $$\Phi(\mu_F)\ne F(0)$$
> 所以 $\hat\psi$ 不再相合：它忠实收敛，但收敛到**错误的靶子**。$\tilde\psi=\bar Y$ 却仍然 $\xrightarrow{P}F(0)$——同样的问题，一个错一个对。
> 三个具体情形把这句结论坐实：
> - **右偏分布**（如对数正态）：$\mu_F=e^{1/2}\approx1.65$，$\Phi(\mu_F)\approx0.95$，而真实的 $F(0)=1$——所有观测都为正，$\hat\psi$ 却稳定地报 0.95。
> - **对称分布**：若 $F$ 关于 0 对称且有均值，则 $\mu_F=0$、$F(0)=1/2=\Phi(0)$，**碰巧仍然相合**——所以“不正态就一定错”的说法过头了，错位出在偏态上。
> - **没有均值**（如 Cauchy）：$\bar X$ 连极限都没有，$\hat\psi$ 也就不收敛。
> 从理论上看，$\hat\psi$ 收敛到的 $\theta_*=\mu_F$ 正是使 KL 散度 $\mathrm{KL}(F,f_\theta)$ 最小的那个正态参数（方差被模型固定在 1，只剩均值可调，最优即匹配均值），这是“模型错位时 MLE 收敛到 KL 投影”的一般现象（p18 §3）。
> **效率的代价**：模型正确时 $\hat\psi$ 更省数据，$\text{ARE}(\tilde\psi,\hat\psi)=\phi(\theta)^2/[\psi(1-\psi)]\le1$，在 $\theta=0$ 处等于 $2/\pi\approx0.64$（p18 例 2）；模型错误时这份“效率”变成偏差，$\tilde\psi$ 反而更稳。这就是参数方法与非参数方法的取舍。

**考点**：[[统计学完全教程/第9章 参数推断/p16 第9章 参数推断（一）矩估计与极大似然.md#5.2 同变性|p16 §5.2 同变性]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法.md#7. Delta 方法|p18 §7 Delta 方法]] · [[统计学完全教程/第6章 模型统计推断与学习/p15 第6章 模型统计推断与学习.md#4.6 相合性（consistency）|p15 §4.6 相合性]] · [[统计学完全教程/第5章 收敛与极限/p13 第5章 收敛（上）收敛类型与大数定律.md#4. 弱大数定律|p13 §4 弱大数定律]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法.md#6. 最优性与渐近相对效率|p18 §6 渐近相对效率]]

### 第 7 题 · 比较两种治疗方案

有 $n_1$ 人接受方案 1，另有 $n_2$ 人接受方案 2。令 $X_1$ 表示方案 1 中对治疗有良好反应的人数，$X_2$ 表示方案 2 中对治疗有良好反应的人数。假设

$$
X_1\sim\operatorname{Binomial}(n_1,p_1),\qquad
X_2\sim\operatorname{Binomial}(n_2,p_2).
$$

令 $\psi=p_1-p_2$。

**(a)** 求 $\psi$ 的极大似然估计量 $\hat\psi$。

**(b)** 求 Fisher 信息矩阵 $I(p_1,p_2)$。

**(c)** 用多参数 Delta 方法求 $\hat\psi$ 的渐近标准误。

> [!note]- 解答（两个比例之差）
> **思路**：两组样本独立、参数也分开，所以对数似然是两块之和，Fisher 信息矩阵自然是对角的；最后一步是把“向量参数 → 标量关注量”的定理 9.28 走一遍。整题只有一项新东西：**方差相加**。
>
> **(a) MLE**。两组独立，联合似然可分离：
> $$\ell(p_1,p_2)=X_1\log p_1+(n_1-X_1)\log(1-p_1)+X_2\log p_2+(n_2-X_2)\log(1-p_2)+\text{const}$$
> 分别求导置零，各自就是单组 Bernoulli 的解（例 9.20）：
> $$\hat p_1=\frac{X_1}{n_1},\qquad \hat p_2=\frac{X_2}{n_2}\quad\Longrightarrow\quad\hat\psi=\hat p_1-\hat p_2=\frac{X_1}{n_1}-\frac{X_2}{n_2}$$
> $g(p_1,p_2)=p_1-p_2$ 连续可微，同变性（定理 9.14 的多参数版本）保证代进去就是 $\psi$ 的 MLE。注意 $\hat\psi$ 可以取负值，这是合法的：$\psi$ 的参数空间是 $(-1,1)$。
>
> **(b) Fisher 信息矩阵**。逐块算二阶导，再用 $\mathbb E X_j=n_jp_j$ 取期望：
> $$\frac{\partial^2\ell}{\partial p_1^2}=-\frac{X_1}{p_1^2}-\frac{n_1-X_1}{(1-p_1)^2},\qquad \mathbb E\Big[\frac{\partial^2\ell}{\partial p_1^2}\Big]=-\frac{n_1p_1}{p_1^2}-\frac{n_1(1-p_1)}{(1-p_1)^2}=-\frac{n_1}{p_1(1-p_1)}$$
> 交叉项为零（$\ell$ 里没有 $p_1p_2$ 的耦合项，两组数据互相不含对方参数的信息），所以
> $$I(p_1,p_2)=-\mathbb E\big[\nabla^2\ell\big]=\begin{pmatrix}\dfrac{n_1}{p_1(1-p_1)}&0\\[6pt]0&\dfrac{n_2}{p_2(1-p_2)}\end{pmatrix},\qquad I^{-1}=\begin{pmatrix}\dfrac{p_1(1-p_1)}{n_1}&0\\[6pt]0&\dfrac{p_2(1-p_2)}{n_2}\end{pmatrix}$$
> 单组 $n/(p(1-p))$ 与例 9.20 一致；对角化正是“两组独立”的信息版表述——没有非对角元，就没有需要担心的参数相关性。
>
> **(c) 多参数 Delta 方法**。$\nabla g=(1,-1)^T$，代入定理 9.28 的 $\widehat{\text{se}}=\sqrt{(\nabla g)^T I_n^{-1}\nabla g}$：
> $$\widehat{\text{se}}(\hat\psi)=\sqrt{\frac{p_1(1-p_1)}{n_1}+\frac{p_2(1-p_2)}{n_2}}\ \Bigg|_{\,p_j=\hat p_j}=\sqrt{\frac{\hat p_1(1-\hat p_1)}{n_1}+\frac{\hat p_2(1-\hat p_2)}{n_2}}$$
> 两步要看清：**先取逆再取组合**（不能把两个对角元分别开根号再相加），交叉项 $2\cdot(1)(-1)\cdot 0=0$ 所以没有协方差贡献。
> **这题的 Delta 方法其实是“精确”的**：$g$ 是线性的，$\mathbb V(\hat p_1-\hat p_2)=p_1(1-p_1)/n_1+p_2(1-p_2)/n_2$ 对每个 $n$ 都成立，Delta 与精确方差一字不差，唯一的近似只剩“用 CLT 当正态”这一步。若 $n_1=n_2=200$、$X_1=160$、$X_2=148$，则 $\hat\psi=0.06$、$\widehat{\text{se}}\approx0.042$，90% 区间约 $(-0.01,0.13)$——包含 0，在这个水平下没有证据说两种方案有差别。

**考点**：[[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法.md#8. 多参数模型|p18 §8 多参数模型]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法.md#4. 得分函数与 Fisher 信息|p18 §4 Fisher 信息]] · [[统计学完全教程/第5章 收敛与极限/p14 第5章 收敛（下）中心极限定理与Delta方法.md#4.2 多变量 Delta 方法|p14 §4.2 多变量 Delta 方法]]

### 第 8 题 · 正态模型的 Fisher 信息矩阵

求例 9.29 中的 Fisher 信息矩阵。

> 例 9.29 的设定（英文版印刷页 134）：$X_1,\ldots,X_n\sim N(\mu,\sigma^2)$，以 $(\mu,\sigma)$ 为参数，关注的量为 $\tau=g(\mu,\sigma)=\sigma/\mu$。

> [!note]- 解答（信息矩阵 + 变异系数的 Delta 标准误）
> **思路**：唯一容易踩的坑是**参数是 $\sigma$ 而不是 $\sigma^2$**——课本这一节特意用标准差做参数，信息矩阵的第二项因此和常见公式差一个因子。做法就是老老实实算 $\log f$ 的 Hessian 再取负期望。
>
> **第一步：对数似然**。先看一个观测 $X_i$。正态密度的分母是 $\sqrt{2\pi\sigma^2}=\sqrt{2\pi}\,\sigma$，所以取对数后，分母里的两项都带负号，指数部分则直接落下来。
>
> $$\log f(X_i;\mu,\sigma)=\log\left[\frac{1}{\sqrt{2\pi}\,\sigma}\exp\left(-\frac{(X_i-\mu)^2}{2\sigma^2}\right)\right]=-\frac12\log(2\pi)-\log\sigma-\frac{(X_i-\mu)^2}{2\sigma^2}.$$
>
> $n$ 个观测独立，联合似然把这些密度相乘，取对数后就把上式相加。前两项每条观测都一样，各出现 $n$ 次。最后一项随 $X_i$ 变化，因此保留求和。
>
> $$\ell(\mu,\sigma)=-\frac{n}{2}\log(2\pi)-n\log\sigma-\frac{1}{2\sigma^2}\sum_{i=1}^{n}(X_i-\mu)^2.$$
>
> 若用方差 $v=\sigma^2$ 作参数，同一项 $-n\log\sigma$ 就写作 $-\frac n2\log v$，因为 $\log(\sigma^2)=2\log\sigma$。本题后面沿用标准差 $\sigma$ 作参数。
>
> **第二步：得分向量**。
> $$\frac{\partial\ell}{\partial\mu}=\frac{1}{\sigma^2}\sum_{i=1}^{n}(X_i-\mu)=\frac{n(\bar X-\mu)}{\sigma^2},\qquad \frac{\partial\ell}{\partial\sigma}=-\frac{n}{\sigma}+\frac{1}{\sigma^3}\sum_{i=1}^{n}(X_i-\mu)^2$$
>
> **第三步：Hessian 的三个元素**。
> $$\frac{\partial^2\ell}{\partial\mu^2}=-\frac{n}{\sigma^2},\qquad \frac{\partial^2\ell}{\partial\mu\,\partial\sigma}=-\frac{2}{\sigma^3}\sum_{i=1}^{n}(X_i-\mu),\qquad \frac{\partial^2\ell}{\partial\sigma^2}=\frac{n}{\sigma^2}-\frac{3}{\sigma^4}\sum_{i=1}^{n}(X_i-\mu)^2$$
>
> **第四步：取负期望**。用 $\mathbb E(X_i-\mu)=0$ 与 $\mathbb E\sum_i(X_i-\mu)^2=n\sigma^2$：
> $$I_{\mu\mu}=\frac{n}{\sigma^2},\qquad I_{\mu\sigma}=0,\qquad I_{\sigma\sigma}=-\frac{n}{\sigma^2}+\frac{3n\sigma^2}{\sigma^4}=\frac{2n}{\sigma^2}$$
> 于是
> $$I(\mu,\sigma)=\begin{pmatrix}\dfrac{n}{\sigma^2}&0\\[6pt]0&\dfrac{2n}{\sigma^2}\end{pmatrix},\qquad I^{-1}(\mu,\sigma)=\begin{pmatrix}\dfrac{\sigma^2}{n}&0\\[6pt]0&\dfrac{\sigma^2}{2n}\end{pmatrix}$$
> 交叉项为零不是“没算”，而是结构性的：$\mu$ 的得分是 $\sum(X_i-\mu)$（奇函数型），$\sigma$ 的得分含 $\sum(X_i-\mu)^2$（偶函数型），对称性让它们的乘积期望归零——同一条结论的样本版就是 $\bar X$ 与 $S^2$ 独立。
>
> **第五步：接回例 9.29 的 $\tau=\sigma/\mu$**。MLE 是 $\hat\mu=\bar X$、$\hat\sigma=\sqrt{n^{-1}\sum_i(X_i-\bar X)^2}$（分母 $n$，不是无偏的 $n-1$ 版），梯度
> $$\nabla g=\Big(-\frac{\sigma}{\mu^2},\ \frac{1}{\mu}\Big)^{T}$$
> 代入定理 9.28：
> $$\widehat{\text{se}}(\hat\tau)=\sqrt{\frac{\sigma^2}{n}\cdot\frac{\sigma^2}{\mu^4}+\frac{\sigma^2}{2n}\cdot\frac{1}{\mu^2}}=\frac{|\tau|}{\sqrt n}\sqrt{\tau^2+\frac{1}{2}}$$
> 最后那个紧凑形式很值得记：**变异系数 $\tau$ 的相对标准误只依赖 $\tau$ 本身**，与 $\mu,\sigma$ 各自的量级无关（尺度变换下 $\tau$ 是不变量，误差自然也只能依赖不变量）。实际算时把 $\hat\mu=\bar X$、$\hat\sigma=\sqrt{n^{-1}\sum(X_i-\bar X)^2}$ 代进去即可。
>
> **自检：换参数化要对得上**。若改用 $(\mu,v)$、$v=\sigma^2$，得 $I(\mu,v)=\mathrm{diag}(n/\sigma^2,\ n/(2\sigma^4))$；按 $I(\sigma)=I(v)\,(dv/d\sigma)^2$ 变换，$\frac{n}{2\sigma^4}\cdot(2\sigma)^2=\frac{2n}{\sigma^2}$ ✓，与上面一致。差一个 2 的常见错误，十有八九就是把参数当成了方差。

**考点**：[[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法.md#8. 多参数模型|p18 §8 多参数模型]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法.md#4. 得分函数与 Fisher 信息|p18 §4 Fisher 信息]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法.md#7. Delta 方法|p18 §7 Delta 方法]] · [[统计学完全教程/第6章 模型统计推断与学习/p15b 第6章 模型统计推断与学习（二）置信集与假设检验.md#5.7 样本均值与样本方差的独立性|p15 §5.7 均值与方差独立]]

---

## 极大似然估计课后补充习题（A 组：M 估计的构造与相合性）

> 说明：本册收 A 组（M 估计）、B 组（Z 估计）与 C 组的 C1、C2、C4、C6（CRLB 与估计量改进）；C3、C5 考充分统计量，放在板块 5。原题见 [[统计学完全教程/作业/极大似然估计课后补充习题|极大似然估计课后补充习题]]。

### 例题 选择样本正确率最高的分类器

设 $(X_i,Y_i)$ 独立同分布，$Y_i\in\{0,1\}$。给定事先固定的候选分类器 $H=\{h_1,\ldots,h_m\}$，$m\ge2$，且 $h(X_i)\in\{0,1\}$。定义
$$
m(x,y;h)=\mathbf1\{h(x)=y\},\qquad
M(h)=P(h(X)=Y),\qquad
M_n(h)=\frac1n\sum_i\mathbf1\{h(X_i)=Y_i\}.
$$
假设 $h_0$ 的总体正确率唯一最高，取 $\hat h_n\in\arg\max_{h\in H}M_n(h)$。

1. 说明这是 M 估计。
2. 验证目标分离。
3. 用 Hoeffding 不等式与并集界证明 $P(\max_h|M_n(h)-M(h)|\ge\varepsilon)\le2me^{-2n\varepsilon^2}$，并验证一致收敛。
4. 验证精确最大化，证明 $P(\hat h_n=h_0)\to1$。
5. 四个分类器的总体正确率为 $0.72,0.85,0.78,0.65$。同一批 100 个样本上的正确次数为 $73,82,84,66$。
   1. 本次选中谁？它是总体最优的吗？
   2. 求 $\Delta=\min_{h\ne h_0}[M(h_0)-M(h)]$。
   3. 用前面的概率界求一个充分的样本量，使重新抽样选错的概率不超过 $0.05$。

**考点** · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#4.5 用分类正确率选模型|有限候选、Hoeffding 与并集界]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> - **M 估计**用每条观测的得分 $m(X_i,Y_i;h)$ 算出样本目标 $M_n(h)$，再选使目标最大的候选。用指示变量作得分时，平均得分就是答对的比例。
> - **目标分离**问的是总体最优能领先其他候选多少。**一致收敛**问的是样本正确率能否同时接近每个候选的总体正确率。两者合起来才能保证样本排序最终选对第一名。
>
> **详细解答**
>
> **(1) 为什么是 M 估计。** 固定 $h$ 后，每次猜对记 $1$，猜错记 $0$。单次得分的期望是 $M(h)=P(h(X)=Y)$，样本得分的平均是 $M_n(h)$。题目规定 $\hat h_n$ 取 $M_n$ 的最大点，正好符合 M 估计的定义。
>
> **(2) 总体目标分离。** 每个 $h\ne h_0$ 都有 $M(h_0)-M(h)>0$。这样的正数一共 $m-1$ 个，取最小值仍然大于零，记作 $\Delta$。因此任何其他候选都至少落后 $\Delta$。
>
> **(3) 同时控制所有候选的误差。** 对一个固定的 $h$，令 $Z_i=\mathbf1\{h(X_i)=Y_i\}$。这些 $Z_i$ 随观测编号 $i$ 独立，且均落在 $[0,1]$，由 Hoeffding 不等式，
>
> $$
> P\!\left(|M_n(h)-M(h)|\ge\varepsilon\right)\le2e^{-2n\varepsilon^2}.
> $$
>
> 令 $D_n=\max_{h\in H}|M_n(h)-M(h)|$。事件 $D_n\ge\varepsilon$ 是“至少一个 $h$ 的误差超标”，所以
>
> $$
> P(D_n\ge\varepsilon)\le\sum_{h\in H}P(|M_n(h)-M(h)|\ge\varepsilon)\le 2me^{-2n\varepsilon^2}.
> $$
>
> 并集界只把概率相加，允许各候选共用同一批数据。对每个固定 $\varepsilon>0$，右侧趋于零，因此 $D_n\xrightarrow{P}0$。
>
> **(4) 样本最大点何时选对。** 题中在有限个候选里直接取最大值，所以优化误差为零。即使 $h_0$ 的样本正确率被低估 $D_n$，对手的正确率被高估 $D_n$，仍有
>
> $$
> M_n(h_0)-M_n(h)\ge M(h_0)-M(h)-2D_n\ge\Delta-2D_n.
> $$
>
> 只要 $D_n<\Delta/2$，$h_0$ 在样本上也严格第一。故 $P(\hat h_n\ne h_0)\le P(D_n\ge\Delta/2)\le 2me^{-n\Delta^2/2}\to0$。
>
> **(5) 代入数据。** 样本正确率是 $0.73,0.82,0.84,0.66$，所以本次选 $h_3$。总体最优是 $h_2$，它与另外三个候选的差是 $0.13,0.07,0.20$，故 $\Delta=0.07$。要求 $8e^{-n(0.07)^2/2}\le0.05$，移项取对数得到
>
> $$
> n\ge \frac{2\log(8/0.05)}{0.07^2},\qquad
> \boxed{n\ge2072}.
> $$
>
> 这是让上界降到 $0.05$ 的充分样本量。实际选错概率还取决于分类器在同一批数据上如何共同出错。

### A1 区间内的 Bernoulli MLE

设 $X_1,\ldots,X_n\overset{\mathrm{iid}}{\sim}\operatorname{Bernoulli}(p_0)$，$0<a<p_0<b<1$，候选 $p\in[a,b]$。

1. 取 $m(x;p)=x\log p+(1-x)\log(1-p)$，写出 $M_n$ 和 $M$，由导数求总体唯一最大点。
2. 求区间上的 MLE。样本均值落到区间外时怎样处理？
3. 用 $M_n(p)-M(p)=(\bar X-p_0)\log[p/(1-p)]$ 验证整体接近，再验证目标分离和精确最大化，证明相合。

提示：闭有界区间上的连续函数若有唯一最大点，则满足目标分离。$\Pi_{[a,b]}(t)=\min(b,\max(a,t))$。

**考点** · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#3. 相合性的三条条件|M 估计相合性]] · [[统计学完全教程/第9章 参数推断/p16 第9章 参数推断（一）矩估计与极大似然#4.1 似然函数|边界与可行参数]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> 独立观测的联合似然是各项概率的乘积。取对数可以把乘积变成和，再除以 $n$ 便得到样本目标 $M_n$。取对数和除以正数都保留最大点。总体目标 $M$ 则是在真值 $p_0$ 下对单条观测的对数似然取期望，优化时改变的是候选参数 $p$。
>
> **详细解答**
>
> **(1) 写目标并找总体最大点。** 记 $\bar X=n^{-1}\sum_iX_i$。分别收集 $\log p$ 和 $\log(1-p)$ 的系数，
>
> $$
> M_n(p)=\bar X\log p+(1-\bar X)\log(1-p),\qquad
> M(p)=p_0\log p+(1-p_0)\log(1-p).
> $$
>
> 这里 $\mathbb E_{p_0}X=p_0$。对候选 $p$ 求导，
>
> $$
> M'(p)=\frac{p_0}{p}-\frac{1-p_0}{1-p}=\frac{p_0-p}{p(1-p)}.
> $$
>
> 分母为正，所以 $p<p_0$ 时上升，$p>p_0$ 时下降。由于 $p_0\in(a,b)$，唯一最大点为 $p_0$。
>
> **(2) 求区间上的 MLE。** 样本目标的导数是 $(\bar X-p)/[p(1-p)]$。当 $\bar X\in[a,b]$ 时，沿区间先增后减，峰值在 $\bar X$。当 $\bar X<a$ 时，全区间递减，取左端 $a$。当 $\bar X>b$ 时，全区间递增，取右端 $b$。合起来就是
>
> $$
> \hat p=\min\{b,\max\{a,\bar X\}\}.
> $$
>
> 例如全是反面时 $\bar X=0$，此时只能在可行区间内选 $a$。
>
> **(3) 验证相合的三条条件。**
>
> 1. **目标分离。** 固定 $\varepsilon>0$，把 $p_0$ 周围距离小于 $\varepsilon$ 的部分去掉。若剩余集合非空，它是紧集；$M$ 在其上能取到最大值，并且此值严格低于唯一最大点 $M(p_0)$。
> 2. **一致收敛。** 两个目标相减得 $(\bar X-p_0)\log[p/(1-p)]$。闭区间 $[a,b]$ 与 $0,1$ 都有正距离，故 $C=\max_{p\in[a,b]}|\log[p/(1-p)]|<\infty$。于是 $\sup_{p\in[a,b]}|M_n(p)-M(p)|\le C|\bar X-p_0|\xrightarrow{P}0$，最后一步用大数定律。
> 3. **精确最大化。** 第 (2) 问的 $\hat p$ 在区间上直接取到最大值，计算误差为零。
>
> 所以 $\hat p\xrightarrow{P}p_0$。

### A2 绝对距离与样本中位数

设 $X_i$ 独立同分布，密度连续且处处为正，分布函数为 $F$，$\mathbb E|X|<\infty$。设 $F(\theta_0)=1/2$。取 $m(x;\theta)=-|x-\theta|$，于是 $M_n(\theta)=-n^{-1}\sum_i|X_i-\theta|$。除 (2)、(4) 外，$\theta\in[-B,B]$ 且 $B>|\theta_0|$。

1. 写出 $M(\theta)$。用 $M'(\theta)=1-2F(\theta)$ 判断真值两侧的导数，并找总体唯一最大点。
2. 对 $1,2,4,7,20$，分别求绝对距离和、平方距离和最小时的 $\theta$。可用样本中位数与样本均值的最优化性质。
3. 若 $n=2k+1$，求区间上的最大点。依次用闭区间上的目标分离、有限网格法和精确最大化证明相合。
4. 再设 $\mathbb EX^2<\infty$。在实线上，$\mathbb E|X-\theta|$ 和 $\mathbb E(X-\theta)^2$ 分别在哪个 $\theta$ 最小？是否必然相同？

提示：$|m(X;\theta)|\le|X|+B$，且 $\big||x-\theta|-|x-\eta|\big|\le|\theta-\eta|$。

**考点** · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#2.1 损失函数决定估计什么|绝对损失与平方损失]] · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#4.2 一致收敛：与参数无关的上界|有限网格]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> **绝对损失对应中位数，平方损失对应均值。** 估计位置向右微移时，左侧样本的绝对距离增加，右侧样本的距离减少。这两边的数量决定绝对距离和的斜率。平方损失的导数还会乘上每个点到估计位置的距离。
>
> **详细解答**
>
> **(1) 总体目标。** $M(\theta)=-\mathbb E|X-\theta|$。对单个 $x$，当 $x>\theta$ 时，$-|x-\theta|$ 关于 $\theta$ 的导数为 $1$；当 $x<\theta$ 时为 $-1$。因为 $P(X=\theta)=0$，而差商的绝对值由 $1$ 控制，可以在期望里求导，得到
>
> $$
> M'(\theta)=P(X>\theta)-P(X<\theta)=1-2F(\theta).
> $$
>
> 密度处处为正使 $F$ 严格递增。于是导数在 $\theta_0$ 左侧为正，在右侧为负，唯一最大点是 $\theta_0$。
>
> **(2) 手算两种位置估计。** 数据 $1,2,4,7,20$ 已排序。对绝对距离和，在 $(2,4)$ 内左侧有两个点、右侧有三个点，斜率为 $2-3=-1$。过了 $4$，在 $(4,7)$ 内斜率为 $3-2=1$。绝对距离和是凸函数，所以在 $4$ 最小。对于平方距离和，
>
> $$
> \frac{d}{d\theta}\sum_i(x_i-\theta)^2=2\left(5\theta-\sum_i x_i\right)=2(5\theta-34).
> $$
>
> 二阶导为 $10>0$，唯一最小点是 $34/5=6.8$。
>
> **(3) 约束估计与相合。** 当 $n=2k+1$，绝对距离和在样本中位数 $X_{(k+1)}$ 处最小。区间放不下中位数时，取最靠近中位数的端点，因此 $\hat\theta_n=\Pi_{[-B,B]}(X_{(k+1)})$，是精确最大点。$M$ 连续，且在闭区间内有唯一最大点，所以目标分离。
>
> 一致收敛用有限网格证明。先固定 $\delta>0$，取有限个网格点 $G_\delta$，使每个 $\theta$ 都能找到距离不超过 $\delta$ 的网格点 $\eta$。$M_n,M$ 都是 1-Lipschitz，也就是参数变化多少，目标最多变化多少。于是
>
> $$
> \sup_{\theta\in[-B,B]}|M_n(\theta)-M(\theta)|
> \le\max_{\eta\in G_\delta}|M_n(\eta)-M(\eta)|+2\delta.
> $$
>
> 对固定网格，每个点的目标可积，由大数定律和有限并集界，最大网格误差依概率趋于零。对任意给定容许误差，先把 $2\delta$ 取得足够小，再让 $n$ 增大。一致收敛、目标分离和精确最大化合起来给出 $\hat\theta_n\xrightarrow{P}\theta_0$。
>
> **(4) 总体损失。** 第 (1) 问说明绝对损失在中位数 $\theta_0$ 最小。平方损失满足
>
> $$
> \mathbb E(X-\theta)^2=\operatorname{Var}(X)+(\mathbb EX-\theta)^2,
> $$
>
> 所以在均值 $\mathbb EX$ 最小。均值和中位数可以不同。例如 $\operatorname{Exp}(1)$ 的均值为 $1$，中位数为 $\log 2$。

### A3 Huber 位置估计

提高题（非考试要求）。五次测量为 $9,10,10,11,30$。对较小残差用平方损失，对较大残差用线性损失。给定 $c>0$，
$$
q_c(u)=\begin{cases}-u^2/2,&|u|\le c,\\-c|u|+c^2/2,&|u|>c.\end{cases}
$$

1. 分别取 $m(x;\theta)=-(x-\theta)^2$、$-|x-\theta|$、$q_2(x-\theta)$，求三种无约束位置估计。
2. 把最后一个读数从 $30$ 改成 $100$，重新计算并比较敏感程度。
3. 设 $X_i$ 独立同分布，总体关于 $\theta_0$ 对称，密度处处为正，且 $\mathbb E|X|<\infty$。证明 $M(\theta)=\mathbb E q_c(X-\theta)$ 的唯一最大点为 $\theta_0$。
4. 在 $[-B,B]$、$B>|\theta_0|$ 上，证明 $|q_c(u)-q_c(v)|\le c|u-v|$，并证明对应估计量相合。

提示：可用 $M'(\theta)=\mathbb E\psi_c(X-\theta)$，其中 $\psi_c=-q_c'$。利用单调性、奇函数性质、对称性与有限网格。

**考点** · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#2.1 损失函数决定估计什么|Huber 损失]] · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#4.2 一致收敛：与参数无关的上界|Lipschitz 控制]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> Huber 损失对小残差像平方损失，对大残差只按线性增长。用负损失最大化时，对位置 $\theta$ 的导数为 $\psi_c(x-\theta)$，其中 $\psi_c(u)=\min\{c,\max(-c,u)\}$。因此一个非常大的残差在求导时最多贡献 $c$，一个非常小的残差最少贡献 $-c$。
>
> **详细解答**
>
> **(1) 原数据。** 平方损失给出均值 $(9+10+10+11+30)/5=14$，绝对损失给出中位数 $10$。Huber 的样本目标关于 $\theta$ 的导数是 $n^{-1}\sum_i\psi_2(x_i-\theta)$。试算 $\theta=10.5$，
>
> $$
> \begin{array}{c|rrrrr}
> x_i&9&10&10&11&30\\
> x_i-\theta&-1.5&-0.5&-0.5&0.5&19.5\\
> \psi_2(x_i-\theta)&-1.5&-0.5&-0.5&0.5&2
> \end{array}
> $$
>
> 五项相加为零。随着 $\theta$ 增大，每一项都不增，所以目标是凹的。在 $10.5$ 附近，至少前四项随 $\theta$ 严格减小，因此导数从正变负，最大点唯一，为 $10.5$。
>
> **(2) 把 $30$ 改成 $100$。** 均值变成 $(40+100)/5=28$。中间的第三个观测仍是 $10$。在 $\theta=10.5$ 处，最后一个残差从 $19.5$ 变为 $89.5$，截断后都取 $2$。其余四项不变，故 Huber 的唯一最大点仍是 $10.5$。
>
> **(3) 总体最大点。** $\psi_c$ 有界，可把求导移进期望。由 $X-\theta_0$ 对称和 $\psi_c$ 为奇函数，有 $M'(\theta_0)=\mathbb E\psi_c(X-\theta_0)=0$。若 $\eta>\theta$，则对所有 $x$ 都有 $\psi_c(x-\eta)\le\psi_c(x-\theta)$。在 $\theta$ 附近的一段开区间内严格小于，因为取 $x=\theta$ 时左边小于 $0$、右边等于 $0$，两边都随 $x$ 连续。密度处处为正使这段区间有正概率，所以取期望后仍严格小于。于是 $M'$ 严格递减，零点唯一，$M$ 在 $\theta_0$ 取最大值。
>
> **(4) 验证相合。** $q_c$ 在拼接点也可微，且 $|q_c'(u)|\le c$，故中值定理给出 $|q_c(u)-q_c(v)|\le c|u-v|$。由 $q_c(0)=0$ 得 $|q_c(X-\theta)|\le c(|X|+B)$，从而目标可积。对 $[-B,B]$ 上的固定 $\delta$ 网格，一致误差至多为网格最大误差加 $2c\delta$，按 [[#A2 绝对距离与样本中位数|A2 的网格证明]] 依次控制两项。总体目标在紧区间内连续且有唯一最大点，所以分离；样本目标连续，也能在区间上精确取到最大值。三条条件给出相合。

### A4 分位数的非对称损失

提高题（非考试要求）。设 $X_i$ 是独立同分布的请求延迟，$F$ 连续且 $\mathbb E|X|<\infty$。给定 $\tau\in(0,1)$，假设 $F(\theta_0)=\tau$ 有唯一解，$\theta_0\in\Theta=[-B,B]$。取 $m(x;\theta)=q_\tau(x-\theta)$，其中
$$
q_\tau(u)=\begin{cases}-\tau u,&u\ge0,\\(1-\tau)u,&u<0.\end{cases}
$$

1. 写出总体与样本目标，证明 $M'(\theta)=\tau-F(\theta)$，求总体唯一最大点。
2. 十次延迟（ms）为 $8,9,10,12,13,14,16,20,25,40$。取 $\tau=0.85$，求无约束估计。说明 $\tau=1/2$ 时与样本中位数的关系。
3. 验证 M 估计的三条条件，证明区间约束估计相合。

提示：可用 $M(\theta+t)-M(\theta)=\int_\theta^{\theta+t}[\tau-F(u)]\,du$。按排序位置求样本斜率。一致收敛可用 $|q_\tau(u)-q_\tau(v)|\le\max\{\tau,1-\tau\}|u-v|$。

**考点** · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#2.1 损失函数决定估计什么|分位数损失]] · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#4.2 一致收敛：与参数无关的上界|有限网格]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> 分位数损失允许左右残差使用不同权重。这里 $\tau=0.85$ 时，观测高于估计位置会按 $0.85$ 倍距离扣分，低于估计位置只按 $0.15$ 倍扣分，所以最大点倾向落在样本较高的位置。
>
> **详细解答**
>
> **(1) 总体导数与最大点。** $M(\theta)=\mathbb E q_\tau(X-\theta)$，$M_n(\theta)=n^{-1}\sum_iq_\tau(X_i-\theta)$。固定一个 $x$，当 $x>\theta$，目标随 $\theta$ 增大，斜率为 $\tau$；当 $x<\theta$，斜率为 $-(1-\tau)$。因为 $F$ 连续，$X=\theta$ 的概率为零；差商有界，所以可以在期望中取极限，得到
>
> $$
> M'(\theta)=\tau[1-F(\theta)]-(1-\tau)F(\theta)=\tau-F(\theta).
> $$
>
> 由 $F$ 不减和 $F(\theta)=\tau$ 的解唯一可知，$\theta_0$ 左侧导数严格为正、右侧严格为负。因此在 $\theta_0$ 处唯一最大，即使它落在区间端点也成立。
>
> **(2) 按样本斜率求位置。** 在两个相邻观测值之间，若左侧有 $k$ 个点，目标斜率为
>
> $$
> \frac{(n-k)\tau-k(1-\tau)}{n}=\tau-\frac kn.
> $$
>
> 在 $(20,25)$ 内，斜率是 $0.85-0.8=0.05$；在 $(25,40)$ 内，斜率是 $0.85-0.9=-0.05$。样本目标是凹的，故唯一最大点是第九个值 $25$ ms。若 $\tau=1/2$，则 $q_\tau(u)=-|u|/2$，最大点就是样本中位数。偶数样本的两个中间值之间斜率为零，这整个区间都是解。
>
> **(3) 验证相合。** 总体目标连续，在紧区间上的最大点唯一，故目标分离。令 $L=\max(\tau,1-\tau)$。由分段斜率可知目标为 $L$-Lipschitz，且 $|q_\tau(X-\theta)|\le L(|X|+B)$ 可积。固定 $\delta$ 网格后，整体误差不超过有限网格点的最大误差加 $2L\delta$，所以一致收敛。最后，样本目标连续且在紧区间精确取到最大值。因此任何这样选出的最大点都依概率趋于 $\theta_0$。

### A5 最小二乘回归与 M 估计

提高题（非考试要求）。传感器输出为 $Y=\theta_0X+\varepsilon$，其中 $X$ 为输入电压，$\mathbb E(\varepsilon\mid X)=0$。观测 $(X_i,Y_i)$ 独立同分布。设 $\Theta=[-B,B]$，$B>0$，$\theta_0\in\Theta$，$0<\mathbb EX^2<\infty$，$\mathbb EY^2<\infty$。估计量最小化 $\sum_i(Y_i-\theta X_i)^2$。

1. 写出 $m,M,M_n$，证明总体唯一最大点是 $\theta_0$。
2. 若 $\sum_iX_i^2>0$，求无约束与区间约束估计。
3. 验证 M 估计相合性定理的条件。

提示：可用 $\mathbb E[X\varepsilon]=0$；用关于 $\theta$ 的二次多项式控制一致收敛。

**考点** · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#2.2 最小二乘回归是 M 估计|最小二乘]] · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#4.2 一致收敛：与参数无关的上界|样本矩控制]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> 最小化残差平方和等价于最大化负的平均残差平方。模型 $Y=\theta_0X+\varepsilon$ 中，$\mathbb E(\varepsilon\mid X)=0$ 保证 $X$ 与误差乘积的期望为零，这样能把候选参数估错造成的损失从误差本身分离出来。
>
> **详细解答**
>
> **(1) 总体目标。** 取 $m(x,y;\theta)=-(y-\theta x)^2$、$M(\theta)=\mathbb Em(X,Y;\theta)$、$M_n(\theta)=n^{-1}\sum_i m(X_i,Y_i;\theta)$。写成 $Y-\theta X=\varepsilon+(\theta_0-\theta)X$。由全期望公式，
>
> $$
> \mathbb E(X\varepsilon)=\mathbb E[X\mathbb E(\varepsilon\mid X)]=0,\qquad
> M(\theta)=-\mathbb E\varepsilon^2-(\theta-\theta_0)^2\mathbb EX^2.
> $$
>
> 因为 $\mathbb EX^2>0$，只在 $\theta=\theta_0$ 时第二项为零，这就是唯一最大点。
>
> **(2) 样本估计。** 对平方和求导得
>
> $$
> -2\sum_iX_i(Y_i-\theta X_i)=0
> \quad\Longrightarrow\quad
> \tilde\theta=\frac{\sum_iX_iY_i}{\sum_iX_i^2}.
> $$
>
> 分母为正时，平方和的二阶导是 $2\sum_iX_i^2>0$。若 $\tilde\theta$ 在区间内就取它，在左侧或右侧区间外就分别取 $-B$ 或 $B$，即 $\hat\theta=\Pi_{[-B,B]}(\tilde\theta)$。若分母为零，则所有 $X_i=0$，平方和不随 $\theta$ 变化，任一可行点都是精确解。
>
> **(3) 验证三条条件。** 离真值至少 $t$ 时，总体目标下降至少 $t^2\mathbb EX^2$。再展开样本与总体目标，记 $d_Z=n^{-1}\sum_i Z_i-\mathbb EZ$，则
>
> $$
> M_n(\theta)-M(\theta)=-d_{Y^2}+2\theta d_{XY}-\theta^2d_{X^2},\qquad
> \sup_{\theta\in[-B,B]}|M_n-M|\le |d_{Y^2}|+2B|d_{XY}|+B^2|d_{X^2}|.
> $$
>
> 右边已没有待优化的 $\theta$。$\mathbb E|XY|\le\sqrt{\mathbb EX^2\,\mathbb EY^2}<\infty$，其他两项也可积，所以逐项应用大数定律即可。第 (2) 问保证精确最大化，故 $\hat\theta\xrightarrow{P}\theta_0$。

### A6 非线性回归与网格搜索

提高题（非考试要求）。设 $(X_i,Y_i)$ 独立同分布，$X_i\sim\operatorname{Unif}(0,1)$，$Y_i=e^{\theta_0X_i}+\varepsilon_i$。误差与 $X_i$ 独立，$\mathbb E\varepsilon_i=0$、$\mathbb E\varepsilon_i^2=1$。设 $\Theta=[0,B]$、$0<\theta_0<B$，取 $m(x,y;\theta)=-(y-e^{\theta x})^2$。

1. 写出总体和样本目标，证明 $M(\theta_0)-M(\theta)=\mathbb E[(e^{\theta X}-e^{\theta_0X})^2]\ge(\theta-\theta_0)^2/3$，验证分离。
2. 证明 $|m(x,y;\theta)-m(x,y;\eta)|\le L(y)|\theta-\eta|$，其中 $L(y)=2e^B(|y|+e^B)$ 且 $\mathbb EL(Y)<\infty$。用有限网格证明一致收敛。
3. 令 $K_n=\lceil nB\rceil$，以 $G_n=\{jB/K_n:j=0,\ldots,K_n\}$ 搜索 $M_n$ 的最大点，并列取最小参数。证明任意参数到某个网格点至多 $1/n$，且 $0\le\sup_\Theta M_n-M_n(\hat\theta_n)\le r_n=n^{-2}\sum_i L(Y_i)$。说明 $r_n\xrightarrow{P}0$ 并完成相合性证明。
4. 若始终用不包含 $\theta_0$ 的固定有限网格 $G$，估计还会相合吗？

提示：前两问可用中值定理和 $\mathbb EX^2=1/3$。第三问比较任意参数与邻近网格点的目标值，第四问考虑真值到网格的最短距离。

**考点** · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#4.2 一致收敛：与参数无关的上界|随机 Lipschitz 界]] · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#4.3 计算误差|网格搜索误差]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> 本题有两个网格。**证明一致收敛的网格**先固定间距，把整条目标曲线与有限个点比较。**计算估计值的网格**随 $n$ 加密，用它找近似最大点。两者都用参数微调时目标变化有多大的 Lipschitz 界。
>
> **详细解答**
>
> **(1) 分离。** 写成 $M=-\mathbb E(Y-e^{\theta X})^2$、$M_n=-n^{-1}\sum_i(Y_i-e^{\theta X_i})^2$。将 $Y=e^{\theta_0X}+\varepsilon$ 代入，交叉项的期望因独立与零均值消失，因此
>
> $$
> M(\theta_0)-M(\theta)=\mathbb E(e^{\theta X}-e^{\theta_0X})^2.
> $$
>
> 固定 $x\in[0,1]$，在 $\theta$ 与 $\theta_0$ 之间取中间点 $\xi$，中值定理给出 $|e^{\theta x}-e^{\theta_0x}|=|\theta-\theta_0|xe^{\xi x}\ge|\theta-\theta_0|x$。平方后取期望，得到 $(\theta-\theta_0)^2\mathbb EX^2=(\theta-\theta_0)^2/3$ 的下界，因而分离。
>
> **(2) 一致收敛。** 由
>
> $$
> |\partial_\theta m(x,y;\theta)|=2|y-e^{\theta x}|\,xe^{\theta x}\le 2e^B(|y|+e^B)=L(y)
> $$
>
> 及中值定理得所需界。因为 $|Y|\le e^B+|\varepsilon|$，$\mathbb EL(Y)<\infty$；平方损失也因 $\mathbb EY^2<\infty$ 可积。取固定的 $\delta$ 网格 $G_\delta$，定义 $\bar L_n=n^{-1}\sum_i L(Y_i)$。对任意 $\theta$ 找最近的网格点再用三角不等式，
>
> $$
> \sup_\Theta|M_n-M|\le
> \max_{\eta\in G_\delta}|M_n(\eta)-M(\eta)|+\delta(\bar L_n+\mathbb EL(Y)).
> $$
>
> 第一项对固定网格由大数定律趋于零。第二项的括号由大数定律趋于有限常数 $2\mathbb EL(Y)$。给定误差上限时，先选足够小的 $\delta$，再取大 $n$ 即可。
>
> **(3) 计算误差。** $K_n=\lceil nB\rceil\ge nB$，故相邻网格点间距 $B/K_n\le1/n$。对任意 $\theta$，选 $g\in G_n$ 使 $|\theta-g|\le1/n$。由于 $\hat\theta_n$ 在网格上最大化，
>
> $$
> M_n(\theta)-M_n(\hat\theta_n)
> \le M_n(\theta)-M_n(g)
> \le \bar L_n|\theta-g|
> \le \frac{\bar L_n}{n}.
> $$
>
> 取上确界，得到 $0\le\sup_\Theta M_n-M_n(\hat\theta_n)\le n^{-2}\sum_iL(Y_i)=r_n$。$\bar L_n$ 依概率趋于有限常数，故 $\bar L_n/n\xrightarrow{P}0$。结合前两问，计算误差、一致收敛和目标分离三个条件都成立，所以估计相合。
>
> **(4) 固定网格。** 若有限网格 $G$ 始终不含 $\theta_0$，则 $d=\min_{g\in G}|g-\theta_0|>0$。每次估计值都在 $G$，所以 $P(|\hat\theta_n-\theta_0|>d/2)=1$。即使样本无限增大，估计也不相合。

---

## 极大似然估计课后补充习题（B 组：Z 估计、MLE 与渐近推断）

### B1 用二阶矩估计标准差

设 $X_i\overset{\mathrm{iid}}{\sim}N(0,\sigma_0^2)$，$\sigma_0>0$ 未知。取 $\psi(x;\sigma)=x^2-\sigma^2$（$\sigma>0$）。记 $Q_n=n^{-1}\sum_iX_i^2$、$\Psi_n(\sigma)=n^{-1}\sum_i\psi(X_i;\sigma)$、$\Psi(\sigma)=\mathbb E_{\sigma_0}\psi(X;\sigma)$。可用 $\mathbb E_{\sigma_0}X^2=\sigma_0^2$、$\operatorname{Var}_{\sigma_0}(X^2)=2\sigma_0^4$。

1. 求 $\Psi_n,\Psi$ 和样本方程的正根 $\tilde\sigma$。
2. 验证 Z 估计相合性的三个条件。提示：$|\sigma^2-\sigma_0^2|=|\sigma-\sigma_0|(\sigma+\sigma_0)$。
3. 对 $Q_n$ 用中心极限定理，再对 $g(v)=\sqrt v$ 用 Delta 方法，求 $\sqrt n(\tilde\sigma-\sigma_0)$ 的极限分布和估计标准误。

**考点** · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#8. Z 估计的三条条件与相合性|Z 估计相合性]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法#7. Delta 方法|Delta 方法]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> Z 估计先写总体方程 $\Psi(\sigma)=0$，再用样本平均替换总体期望，解出 $\Psi_n(\sigma)=0$。证明相合要看总体零点是否分离、经验函数是否整体接近总体函数、求得的样本根是否让经验残差足够小。对估计结果取平方根时，用 Delta 方法把二阶矩的波动换算到标准差的刻度。
>
> **详细解答**
>
> **(1) 写方程。** 代入给定的 $\psi$ 得
>
> $$
> \Psi_n(\sigma)=Q_n-\sigma^2,\qquad
> \Psi(\sigma)=\mathbb E_{\sigma_0}X^2-\sigma^2=\sigma_0^2-\sigma^2.
> $$
>
> 由于候选标准差为正，取正根 $\tilde\sigma=\sqrt{Q_n}$。正态样本同时全为零的概率为零，所以 $Q_n>0$ 几乎必然成立。
>
> **(2) 验证相合。** 当 $|\sigma-\sigma_0|\ge t>0$，有
>
> $$
> |\Psi(\sigma)|=|\sigma-\sigma_0|(\sigma+\sigma_0)\ge t\sigma_0>0.
> $$
>
> 所以真值 $\sigma_0$ 是分离的零点。再注意 $\Psi_n-\Psi=Q_n-\sigma_0^2$ 对所有候选 $\sigma$ 都相同，故 $\sup_{\sigma>0}|\Psi_n-\Psi|=|Q_n-\sigma_0^2|\xrightarrow{P}0$，这里用大数定律。最后 $\Psi_n(\tilde\sigma)=0$，经验残差为零。因此 $\tilde\sigma\xrightarrow{P}\sigma_0$。
>
> **(3) 求极限和标准误。** 对独立的 $X_i^2$ 用中心极限定理，
>
> $$
> \sqrt n(Q_n-\sigma_0^2)\rightsquigarrow N(0,2\sigma_0^4).
> $$
>
> $g(v)=\sqrt v$ 在 $v=\sigma_0^2$ 的导数为 $1/(2\sigma_0)$，所以一阶近似把波动乘以 $1/(2\sigma_0)$，方差要乘上这个数的平方，得到
>
> $$
> \sqrt n(\tilde\sigma-\sigma_0)\rightsquigarrow N\!\left(0,\frac{\sigma_0^2}{2}\right).
> $$
>
> 这是放大 $\sqrt n$ 后的误差方差。回到原估计量的刻度，标准误近似为 $\sigma_0/\sqrt{2n}$；以相合估计代替未知的 $\sigma_0$ 后，$\widehat{\mathrm{se}}(\tilde\sigma)=\tilde\sigma/\sqrt{2n}$。

### B2 区间测量值的 MLE 与置信区间

设 $X_i$ 独立同分布，密度为 $f(x;\theta)=\theta x^{\theta-1}\mathbf1\{0<x<1\}$，$\theta>0$。真值为 $\theta_0$，MLE 记为 $\hat\theta$。可用 $\mathbb E_\theta[-\log X]=1/\theta$、$\operatorname{Var}_\theta(\log X)=1/\theta^2$。本模型满足课堂正则 MLE 定理的求导条件。

1. 求 $\hat\theta$，用大数定律证明相合。
2. 求单观测得分 $s(x;\theta)$ 与 Fisher 信息 $I_1(\theta)$，写出 $\sqrt n(\hat\theta-\theta_0)$ 的极限分布和估计标准误。
3. 若 $n=100$、$\sum_i(-\log x_i)=50$，计算估计值、估计标准误和近似 95% 置信区间。

**考点** · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法#4. 得分函数与 Fisher 信息|Score 与 Fisher 信息]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法#5. 渐近正态与置信区间|标准误和置信区间]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> 联合似然回答“固定这批数据，哪个参数给它的联合密度最高”。独立时把单条观测的密度相乘，再取对数化成和。得分是单条对数密度对参数的导数；单条信息是得分在该参数下的方差，总信息要把 $n$ 条的贡献加起来。
>
> **详细解答**
>
> **(1) 由似然求估计。** 对观测 $0<x_i<1$，每个支撑指示项都是 $1$。固定这些 $x_i$，令 $A_n=\sum_i(-\log x_i)>0$，则
>
> $$
> \begin{aligned}
> L_n(\theta)&=\prod_{i=1}^n \theta x_i^{\theta-1},\\
> \ell_n(\theta)&=\sum_{i=1}^n[\log\theta+(\theta-1)\log x_i]
> =n\log\theta-(\theta-1)A_n.
> \end{aligned}
> $$
>
> 第一项是因为每条观测都带一个 $\log\theta$，第二项是因为 $\theta-1$ 对所有观测相同。求导得 $\ell_n'(\theta)=n/\theta-A_n$，令它为零得到 $\hat\theta=n/A_n$。二阶导为 $-n/\theta^2<0$，所以这个正根是唯一全局最大点。把分母写作 $A_n/n$，由大数定律它依概率趋于 $1/\theta_0>0$，再取倒数得 $\hat\theta\xrightarrow{P}\theta_0$。
>
> **(2) 求信息与标准误。** 单条观测的得分和信息为
>
> $$
> s(x;\theta)=\frac1\theta+\log x,\qquad
> I_1(\theta)=\operatorname{Var}_\theta(s(X;\theta))
> =\operatorname{Var}_\theta(\log X)=\frac1{\theta^2}.
> $$
>
> 计算方差时 $\theta$ 固定，$1/\theta$ 只是常数。总信息 $I_n(\theta)=n/\theta^2$。由正则 MLE 的渐近正态定理，
>
> $$
> \sqrt n(\hat\theta-\theta_0)\rightsquigarrow N(0,\theta_0^2),\qquad
> \widehat{\mathrm{se}}(\hat\theta)=\frac1{\sqrt{I_n(\hat\theta)}}=\frac{\hat\theta}{\sqrt n}.
> $$
>
> **(3) 代入数据。** $\hat\theta=100/50=2$。估计标准误为 $2/\sqrt{100}=0.2$，区间半宽为 $1.96\times0.2=0.392$，近似 $95\%$ 置信区间为 $[1.608,2.392]$。

### B3 振幅超过阈值的概率

设 $X_i$ 独立同分布，密度为 $f(x;\theta)=(2x/\theta)e^{-x^2/\theta}\mathbf1\{x>0\}$，$\theta>0$。给定 $c>0$，目标为 $\tau_0=\tau(\theta_0)$，其中 $\tau(\theta)=P_\theta(X>c)$。可用 $\mathbb E_\theta X^2=\theta$、$\operatorname{Var}_\theta(X^2)=\theta^2$，模型满足课堂正则 MLE 定理的求导条件。

1. 求 $\hat\theta$、单观测得分和 Fisher 信息 $I_1$，说明相合并写出 $\sqrt n(\hat\theta-\theta_0)$ 的极限分布。
2. 积分求 $\tau(\theta)$，用 MLE 等变性求 $\hat\tau=\tau(\hat\theta)$。
3. 用 Delta 方法求 $\sqrt n(\hat\tau-\tau_0)$ 的极限分布和估计标准误。若 $n=100$、$n^{-1}\sum_i x_i^2=9$、$c=3$，计算 $\hat\tau$、估计标准误和近似 95% 区间。

**考点** · [[统计学完全教程/第9章 参数推断/p16 第9章 参数推断（一）矩估计与极大似然#5.2 同变性|MLE 等变性]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法#7. Delta 方法|Delta 方法及误差传播]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> 先用样本估出分布参数 $\theta$，再把它代入尾概率 $\tau(\theta)$，就是 MLE 的同变性。给尾概率估计配标准误还要用 Delta 方法：在估计值附近，$\theta$ 的微小误差乘上 $|\tau'(\hat\theta)|$，近似得到 $\tau$ 的误差。
>
> **详细解答**
>
> **(1) 估计原参数。** 记 $R_n=\sum_i x_i^2$。对 $x_i>0$，单条对数密度为 $\log(2x_i)-\log\theta-x_i^2/\theta$。相加得
>
> $$
> \ell_n(\theta)=\sum_i\log(2x_i)-n\log\theta-\frac{R_n}{\theta},\qquad
> \ell_n'(\theta)=\frac{R_n-n\theta}{\theta^2}.
> $$
>
> 导数在 $R_n/n$ 左侧为正，右侧为负，所以 $\hat\theta=R_n/n=\overline{X^2}$。单条得分是 $(x^2-\theta)/\theta^2$，其方差为 $\operatorname{Var}_\theta(X^2)/\theta^4=1/\theta^2$，即 $I_1(\theta)$。由 $\mathbb E_{\theta_0}X^2=\theta_0$ 和 $\operatorname{Var}_{\theta_0}(X^2)=\theta_0^2$，分别用大数定律与中心极限定理，得到 $\hat\theta\xrightarrow{P}\theta_0$ 以及 $\sqrt n(\hat\theta-\theta_0)\rightsquigarrow N(0,\theta_0^2)$。
>
> **(2) 计算尾概率。** 在积分里取 $u=x^2/\theta$，则 $du=(2x/\theta)\,dx$，下限 $x=c$ 对应 $u=c^2/\theta$，
>
> $$
> \tau(\theta)=\int_c^\infty\frac{2x}{\theta}e^{-x^2/\theta}\,dx
> =\int_{c^2/\theta}^{\infty} e^{-u}\,du=e^{-c^2/\theta}.
> $$
>
> 因此 $\hat\tau=e^{-c^2/\hat\theta}$。
>
> **(3) 把误差换到尾概率刻度。** $\tau'(\theta)=\tau(\theta)c^2/\theta^2$，故
>
> $$
> \sqrt n(\hat\tau-\tau_0)\rightsquigarrow
> N\left(0,[\tau'(\theta_0)]^2\theta_0^2\right)
> =N\left(0,\frac{c^4\tau_0^2}{\theta_0^2}\right).
> $$
>
> 原参数的估计标准误为 $\hat\theta/\sqrt n$。乘上 $\tau'(\hat\theta)$ 得
>
> $$
> \widehat{\mathrm{se}}(\hat\tau)
> =\frac{c^2\hat\tau}{\hat\theta^2}\cdot\frac{\hat\theta}{\sqrt n}
> =\frac{c^2\hat\tau}{\hat\theta\sqrt n}.
> $$
>
> 本题 $\hat\theta=9$，$c^2=9$，所以 $\hat\tau=e^{-1}\approx0.36788$，$\widehat{\mathrm{se}}(\hat\tau)=e^{-1}/10\approx0.03679$。近似 $95\%$ 区间为 $0.36788\pm1.96(0.03679)\approx[0.29578,0.43998]$。

### B4 参数位于边界时的 MLE

提高题（非考试要求）。设 $X_i\overset{\mathrm{iid}}{\sim}N(\theta_0,1)$，$\theta_0\in\Theta=[0,\infty)$。

1. 求约束 MLE 并证明相合。
2. 当 $\theta_0=0$ 时，求 $\sqrt n\hat\theta_n$ 的分布函数及其在零点的概率。
3. 当 $\theta_0>0$ 时，求 $\sqrt n(\hat\theta_n-\theta_0)$ 的极限分布。

**考点** · [[统计学完全教程/第9章 参数推断/p19 第9章 参数推断（四）误差尺度与非正态极限#5.1 真值在边界时的约束估计|边界点与混合极限]] · [[统计学完全教程/第9章 参数推断/p16 第9章 参数推断（一）矩估计与极大似然#4.1 似然函数|最大化须检查边界]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> 参数受区间限制时，似然的最大点可能落在边界。若真值就在边界上，约束可能把一整片原本不同的样本均值变成同一个估计值，于是抽样分布会在该处出现正概率。
>
> **详细解答**
>
> **(1) 求约束 MLE。** 正态对数似然除去常数是 $-\frac12\sum_i(X_i-\theta)^2$。用 $\sum_i(X_i-\bar X_n)=0$ 可写成
>
> $$
> \sum_i(X_i-\theta)^2=\sum_i(X_i-\bar X_n)^2+n(\bar X_n-\theta)^2.
> $$
>
> 第一项与 $\theta$ 无关，最大化对数似然就是找可行区间内离 $\bar X_n$ 最近的点。于是 $\hat\theta_n=\max(0,\bar X_n)$。由大数定律 $\bar X_n\xrightarrow{P}\theta_0$，又因为 $x\mapsto\max(0,x)$ 连续且 $\theta_0\ge0$，有 $\hat\theta_n\xrightarrow{P}\theta_0$。
>
> **(2) 真值在边界。** 当 $\theta_0=0$，对每个 $n$ 都有 $Z=\sqrt n\bar X_n\sim N(0,1)$，且 $\sqrt n\hat\theta_n=\max(0,Z)$。令其分布函数为 $F_W$。若 $t<0$，$W$ 不可能小于等于 $t$。若 $t\ge0$，事件 $\max(0,Z)\le t$ 恰好等于 $Z\le t$，所以
>
> $$
> F_W(t)=
> \begin{cases}
> 0,&t<0,\\
> \Phi(t),&t\ge0.
> \end{cases}
> $$
>
> 特别地，$P(W=0)=P(Z\le0)=1/2$。原来正态分布的整个负半边在加约束后都落到了 $0$。
>
> **(3) 真值在内点。** 当 $\theta_0>0$，$P(\bar X_n<0)=\Phi(-\sqrt n\,\theta_0)\to0$。除这一事件外，$\hat\theta_n$ 与 $\bar X_n$ 完全相同。两者标准化后的分布函数之差至多为 $P(\bar X_n<0)$，所以有同一极限。因为 $\sqrt n(\bar X_n-\theta_0)\sim N(0,1)$，得到 $\sqrt n(\hat\theta_n-\theta_0)\rightsquigarrow N(0,1)$。

### B5 有界得分与二分求根

提高题（非考试要求）。设 $X_i=\theta_0+\varepsilon_i$，误差独立同分布，密度连续且关于零对称，允许均值不存在。设 $\theta_0\in(-B,B)$，$B>0$。取
$$
\psi(x;\theta)=\frac{x-\theta}{\sqrt{1+(x-\theta)^2}},\qquad
\Psi_n(\theta)=n^{-1}\sum_i\psi(X_i;\theta).
$$

1. 令 $\Psi(\theta)=\mathbb E\psi(X;\theta)$。证明 $\Psi(\theta_0)=0$，且 $\Psi$ 连续、严格递减。
2. 证明 $|\psi(x;\theta)-\psi(x;\eta)|\le|\theta-\eta|$，验证 $[-B,B]$ 上的零点分离及一致收敛。
3. 若 $\Psi_n(-B)>0>\Psi_n(B)$，用二分法找零点。中点函数值为正保留右半区间，为负保留左半区间；为零就停止。区间长度不超过 $1/n$ 时取中点为估计。若端点符号条件失败，则暂取 $\hat\theta_n=0$。
   1. 证明端点符号条件成立的概率趋于 1。
   2. 在该条件下，证明估计值与精确零点的距离不超过 $1/(2n)$，残差 $|\Psi_n(\hat\theta_n)|$ 也不超过 $1/(2n)$。
   3. 证明残差依概率趋于零，从而 $\hat\theta_n\xrightarrow{P}\theta_0$。

提示：可用大数定律控制端点。二分法给出足够小的残差即可。

**考点** · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#7.1 用二分法找经验零点|二分法及残差]] · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#8. Z 估计的三条条件与相合性|零点分离和一致收敛]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> 求 Z 估计只要求所选的估计函数 $\psi(X;\theta)$ 有可用的期望。本题把残差压在 $(-1,1)$ 内，即使原始误差的均值不存在，$\Psi(\theta)=\mathbb E\psi(X;\theta)$ 仍然定义良好。证明二分法相合还需区分**离精确根的距离**和**代回经验方程后的残差**。
>
> **详细解答**
>
> **(1) 总体函数的形状。** 在 $\theta_0$ 处，$\psi(X;\theta_0)=\varepsilon/\sqrt{1+\varepsilon^2}$ 是误差的有界奇函数。误差关于零对称，所以期望为零。对固定 $x$ 求导，
>
> $$
> \partial_\theta\psi(x;\theta)=-[1+(x-\theta)^2]^{-3/2}<0.
> $$
>
> 因此对任何 $\eta>\theta$、任何 $x$ 都有 $\psi(x;\eta)<\psi(x;\theta)$，取期望得到 $\Psi(\eta)<\Psi(\theta)$，所以总体根唯一。下面的导数界也给出连续性。
>
> **(2) 分离与一致收敛。** 导数绝对值至多为 $1$，中值定理给出 $|\psi(x;\theta)-\psi(x;\eta)|\le|\theta-\eta|$。取平均和取期望后，$\Psi_n$、$\Psi$ 都满足同样的界。去掉 $\theta_0$ 的任意固定邻域后，若剩余集合非空，则在该紧集上连续的 $|\Psi|$ 取到严格正的最小值，故根分离。取固定的有限 $\delta$ 网格 $G_\delta$，
>
> $$
> \sup_{\theta\in[-B,B]}|\Psi_n(\theta)-\Psi(\theta)|
> \le\max_{\eta\in G_\delta}|\Psi_n(\eta)-\Psi(\eta)|+2\delta.
> $$
>
> $\psi$ 有界，固定网格上可用大数定律。先按容许误差选足够小的 $\delta$，再让 $n$ 增大，便得到一致收敛。
>
> **(3.1) 端点符号。** 因为 $\theta_0$ 在区间内部且 $\Psi$ 严格递减，有 $\Psi(-B)>0>\Psi(B)$。$\Psi_n$ 在两端分别依概率趋于这两个严格非零的值，所以事件 $E_n=\{\Psi_n(-B)>0>\Psi_n(B)\}$ 的概率趋于 $1$。
>
> **(3.2) 二分误差。** 在 $E_n$ 上，$\Psi_n$ 连续、严格递减，故有唯一经验根 $r_n$。中点值为正时，向右走函数值才会降到 $0$，所以保留右半段；值为负时保留左半段。最终区间长度不超过 $1/n$，中点到根的距离最大为 $1/(2n)$。于是
>
> $$
> |\Psi_n(\hat\theta_n)|=|\Psi_n(\hat\theta_n)-\Psi_n(r_n)|\le|\hat\theta_n-r_n|\le\frac1{2n}.
> $$
>
> 若在某一步恰好找到根，这两个误差都为零。
>
> **(3.3) 相合。** 任取 $t>0$。当 $1/(2n)<t$ 时，$E_n$ 上残差一定不超过 $t$，所以 $P(|\Psi_n(\hat\theta_n)|>t)\le P(E_n^c)\to0$。结合第 (2) 问的分离与一致收敛，由 Z 估计相合性定理得 $\hat\theta_n\xrightarrow{P}\theta_0$。

### B6 用真值两侧的符号证明相合

提高题（非考试要求）。设 $X_i\overset{\mathrm{iid}}{\sim}N(\theta_0+\theta_0^3,1)$，$\theta_0\in\mathbb R$。令 $\Psi_n(\theta)=\theta+\theta^3-\bar X_n$，将方程的解记为 $\hat\theta_n$。

1. 求 $\Psi_n'$，结合两端极限证明方程有唯一解。
2. 固定 $\varepsilon>0$，求 $\Psi_n(\theta_0-\varepsilon)$ 与 $\Psi_n(\theta_0+\varepsilon)$ 的依概率极限，说明二者符号。
3. 若两侧的经验函数值一负一正，说明解为什么位于该区间，进而证明相合。

提示：本题可用连续性、唯一零点和真值两边的符号完成证明。

**考点** · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#8.1 真值两侧的符号判别|夹住唯一零点]] · [[统计学完全教程/第9章 参数推断/p20 第9章 参数推断（五）M估计与Z估计#9. 矩估计落在 Z 框架内|矩估计方程]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> 对连续且严格递增的函数，若在两个点上的值分别为负和正，唯一零点必在这两点之间。证明相合时，把两点放在真值左右各 $\varepsilon$ 的位置，只需控制这两个点上的经验函数值。
>
> **详细解答**
>
> **(1) 经验方程有唯一解。** $\Psi_n'(\theta)=1+3\theta^2>0$，所以函数严格递增。$\theta+\theta^3$ 随 $\theta\to-\infty$ 趋于 $-\infty$，随 $\theta\to+\infty$ 趋于 $+\infty$，减去一个已观测的 $\bar X_n$ 后两端极限不变。因此由连续性至少有一个根，由严格递增性至多有一个根。
>
> **(2) 真值两边的符号。** 令 $g(t)=t+t^3$。大数定律给出 $\bar X_n\xrightarrow{P}g(\theta_0)$，因此
>
> $$
> \begin{aligned}
> \Psi_n(\theta_0-\varepsilon)&\xrightarrow{P}g(\theta_0-\varepsilon)-g(\theta_0)<0,\\
> \Psi_n(\theta_0+\varepsilon)&\xrightarrow{P}g(\theta_0+\varepsilon)-g(\theta_0)>0.
> \end{aligned}
> $$
>
> 两个极限的正负来自 $g$ 严格递增。它们各自离零有固定的正距离，所以经验值取错符号的概率各自趋于零。
>
> **(3) 把根夹在真值附近。** 两侧符号都正确的概率趋于 $1$。在该事件上，介值定理给出区间内有根，而第 (1) 问已说明全实线上只有一个根。所以 $\theta_0-\varepsilon<\hat\theta_n<\theta_0+\varepsilon$。对任意 $\varepsilon>0$，都有 $P(|\hat\theta_n-\theta_0|<\varepsilon)\to1$，这就是相合。

---

## 极大似然估计课后补充习题（C 组：CRLB 与估计量改进，C1、C2、C4、C6）

### C1 不同精度的传感器

设 $X_1,\ldots,X_n$ 相互独立，$X_i\sim N(\mu,\sigma_i^2)$，$\mu\in\mathbb R$ 未知，$\sigma_i^2>0$ 已知。考虑固定权重的估计量 $T=\sum_i a_iX_i$。

1. 求 $T$ 无偏的充要条件及方差。
2. 在无偏条件下求使方差最小的权重。
3. 求总 Fisher 信息和 CRLB，判断最优加权估计是否达到下界。
4. 三台传感器方差为 $1,4,9$，读数为 $10,12,9$。写出最优估计，求本次的估计值和该估计量的方差。

**考点** · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法#4. 得分函数与 Fisher 信息|独立观测的信息可加]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法#6.1 有限样本的 Cramér–Rao 下界|函数型方差下界]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> 独立观测的加权和有方差 $\sum_i a_i^2\sigma_i^2$。固定总权重为 $1$ 时，可以通过调整权重平衡各仪器的精度。用柯西–施瓦茨能找出线性估计里的最小方差，再用 Cramér–Rao 下界（CRLB）判断这个结果在所有符合条件的无偏估计中是否还能改进。
>
> **详细解答**
>
> **(1) 无偏条件与方差。** 由期望的线性性，
>
> $$
> \mathbb E_\mu T=\sum_i a_i\mathbb E_\mu X_i=\mu\sum_i a_i.
> $$
>
> 若要求对每个 $\mu$ 都等于 $\mu$，充要条件为 $\sum_i a_i=1$。独立性使不同观测的协方差都为零，因此 $\operatorname{Var}(T)=\sum_i a_i^2\sigma_i^2$。
>
> **(2) 求最优权重。** 在 $\sum_i a_i=1$ 的条件下，
>
> $$
> 1=\left(\sum_i(a_i\sigma_i)\frac1{\sigma_i}\right)^2
> \le\left(\sum_i a_i^2\sigma_i^2\right)\left(\sum_i\frac1{\sigma_i^2}\right).
> $$
>
> 取等需要两列数成比例，即 $a_i\sigma_i=K/\sigma_i$。再用 $\sum_i a_i=1$ 求得 $K=(\sum_j\sigma_j^{-2})^{-1}$，于是
>
> $$
> a_i=\frac{1/\sigma_i^2}{\sum_j1/\sigma_j^2},\qquad
> \operatorname{Var}(T_{\mathrm{opt}})=\frac1{\sum_j1/\sigma_j^2}.
> $$
>
> 方差越小，测量精度越高，分到的权重越大。
>
> **(3) 用 CRLB 比较。** 单条正态对数密度中与 $\mu$ 有关的部分是 $-(X_i-\mu)^2/(2\sigma_i^2)$，导数是 $(X_i-\mu)/\sigma_i^2$。它的方差为 $\sigma_i^2/\sigma_i^4=1/\sigma_i^2$。由于独立，总得分的方差是各项方差之和，所以 $I_n(\mu)=\sum_i\sigma_i^{-2}$。估计 $g(\mu)=\mu$ 时 $g'(\mu)=1$，下界为 $1/I_n(\mu)$，恰与上面算出的方差相同。
>
> **(4) 代入三台仪器。** 逆方差为 $1,1/4,1/9$，同乘 $36$ 成为 $36,9,4$，归一化后分母为 $49$。因此
>
> $$
> T_{\mathrm{opt}}=\frac{36X_1+9X_2+4X_3}{49},\qquad
> T_{\mathrm{obs}}=\frac{36(10)+9(12)+4(9)}{49}=\frac{72}{7}\approx10.2857.
> $$
>
> 总信息是 $49/36$，估计量方差为 $36/49\approx0.7347$。前一个数来自本次读数，后一个数只与三台仪器的已知方差有关。

### C2 指数函数的无偏估计

设 $X_i$ 独立同分布于 $N(\mu,\sigma^2)$，$\mu\in\mathbb R$ 未知，$\sigma^2>0$ 已知，目标为 $g(\mu)=e^\mu$。可用 $Z\sim N(0,w)$ 时 $\mathbb E e^{tZ}=e^{t^2w/2}$。

1. 由等变性求 $g(\mu)$ 的 MLE 和偏差。
2. 求只依赖 $n,\sigma^2$ 的 $c$，令 $T=ce^{\bar X}$ 无偏，计算方差。
3. 求函数型 CRLB，并和 $\operatorname{Var}(T)$ 比较。可用 $e^u-1>u$（$u>0$）。高于下界是否足以断言 $T$ 不是最优无偏估计？

**考点** · [[统计学完全教程/第9章 参数推断/p16 第9章 参数推断（一）矩估计与极大似然#5.2 同变性|参数函数的 MLE]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法#6.1 有限样本的 Cramér–Rao 下界|函数型下界与等号条件]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> MLE 的同变性保证把 $\hat\mu$ 代进 $e^\mu$ 会得到目标的 MLE。无偏性要另算，因为对随机量取指数和先取期望再取指数一般给出不同结果。函数型 CRLB 的分子用目标函数的导数平方 $[g'(\mu)]^2$。
>
> **详细解答**
>
> **(1) MLE 与偏差。** 令 $w=\sigma^2/n$，则 $\bar X=\mu+Z$，其中 $Z\sim N(0,w)$。正态均值的 MLE 是 $\bar X$，故 $e^\mu$ 的 MLE 为 $e^{\bar X}$。利用题给的正态矩母函数，在 $t=1$ 处代入，
>
> $$
> \mathbb E_\mu e^{\bar X}=e^\mu\mathbb Ee^Z=e^{\mu+w/2}.
> $$
>
> 所以偏差为 $e^\mu(e^{w/2}-1)>0$。
>
> **(2) 无偏修正与方差。** 既然估计量的期望多了一个与 $\mu$ 无关的倍数 $e^{w/2}$，就乘以 $c=e^{-w/2}$。于是 $T=e^{\bar X-w/2}$ 满足 $\mathbb ET=e^\mu$。求二阶矩时取 $t=2$，
>
> $$
> \mathbb E_\mu T^2=e^{2\mu-w}\mathbb Ee^{2Z}=e^{2\mu-w}e^{2w}=e^{2\mu+w},
> \qquad
> \operatorname{Var}_\mu(T)=e^{2\mu}(e^w-1).
> $$
>
> **(3) 比较下界。** 总信息 $I_n(\mu)=n/\sigma^2=1/w$，$g'(\mu)=e^\mu$，因此无偏估计的方差下界是 $e^{2\mu}w$。由于 $w>0$ 且 $e^w-1>w$，$T$ 的方差严格高于这个下界。要证明存在更优的无偏估计，需要有别的构造或定理；这个差距本身只能说明 $T$ 没达到理论下界。
>
> **进阶结论。** 已知方差的正态位置族是一参数满秩指数族，自然参数 $\mu/\sigma^2$ 取遍 $\mathbb R$。因此 $\sum_i X_i$ 是完备充分统计量，和它一一对应的 $\bar X$ 也完备充分。这里 $T$ 已是 $\bar X$ 的无偏函数，由 Lehmann–Scheffé 定理，它就是最小方差无偏估计。这道题恰好展示了最优无偏估计仍可能达不到 CRLB。

### C4 Bernoulli 成功概率的四次方

设 $X_i$ 独立同分布于 $\operatorname{Bernoulli}(p)$，$0<p<1$、$n\ge4$。目标为 $p^4$，取 $T=X_1X_2X_3X_4$、$S=\sum_i X_i$。

1. 验证 $T$ 无偏，用因子分解证明 $S$ 充分。
2. 用给定 $S=k$ 后等可能的排列求 $T^*=\mathbb E(T\mid S)$，包括 $k<4$ 的情况。
3. $n=4$ 时，$T$ 是否已由 $S$ 决定？两估计量是否相同？
4. $n=5,p=1/2$ 时，计算 $\operatorname{Var}(T)$、$\operatorname{Var}(T^*)$ 和函数型 CRLB。可用 $I_n(p)=n/[p(1-p)]$。

| $k$ | 0 | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|---|
| $P(S=k)$ | $1/32$ | $5/32$ | $10/32$ | $10/32$ | $5/32$ | $1/32$ |

提示：先写出各 $k$ 对应的 $T^*(k)$，再用 $\mathbb E[(T^*)^2]-(\mathbb ET^*)^2$ 求方差。

**考点** · [[统计学完全教程/第9章 参数推断/p17 第9章 参数推断（二）充分统计量与指数族#5. Rao–Blackwell 定理|给定总成功次数的条件期望]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法#6.1 有限样本的 Cramér–Rao 下界|方差与下界比较]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> Rao–Blackwell 改进把一条估计规则 $T$ 改成 $T^*=\mathbb E(T\mid S)$。给定充分统计量 $S$，把所有与这个 $S$ 相容的样本按条件概率加权平均，就去掉了同一个 $S$ 之下的无关波动。全期望给出无偏性保留，全方差给出方差不增加。
>
> **详细解答**
>
> **(1) 初始估计和充分统计量。** $T=X_1X_2X_3X_4$ 只有在前四次全成功时等于 $1$，所以 $\mathbb E_pT=P_p(X_1=\cdots=X_4=1)=p^4$。对 $0$、$1$ 取值的样本，联合概率为
>
> $$
> \prod_i p^{x_i}(1-p)^{1-x_i}=p^{S}(1-p)^{n-S}.
> $$
>
> 含 $p$ 的部分只依赖于总成功次数 $S$，因此 $S$ 充分。
>
> **(2) 给定总成功次数后计算。** 在 $S=k$ 时，所有含 $k$ 个 $1$ 的排列都有相同的联合概率 $p^k(1-p)^{n-k}$，所以 $\binom nk$ 种排列条件等可能。若前四位都为 $1$，剩下 $k-4$ 个 $1$ 只能从后 $n-4$ 位中挑位置。因此
>
> $$
> T^*(k)=P(T=1\mid S=k)=
> \begin{cases}
> 0,&k<4,\\
> \dfrac{\binom{n-4}{k-4}}{\binom nk}=\dfrac{\binom k4}{\binom n4},&k\ge4.
> \end{cases}
> $$
>
> 最后一个等式可以把组合数展开为阶乘约分得到。这个式子只需要知道 $k$ 和 $n$，能由数据计算。
>
> **(3) $n=4$。** 此时前四位就是全部样本。只要知道 $S$，便知道是否四次全成功，故 $T=\mathbf1\{S=4\}$ 已由 $S$ 决定。取条件期望后仍是原值，所以 $T^*=T$。
>
> **(4) $n=5,p=1/2$。** $T$ 为参数 $p^4=1/16$ 的 Bernoulli 随机变量，故 $\operatorname{Var}(T)=15/256$。$T^*(k)$ 只在 $k=4,5$ 非零，分别为 $1/5,1$。用题给概率表，
>
> $$
> \mathbb E[(T^*)^2]=\frac5{32}\left(\frac15\right)^2+\frac1{32}=\frac3{80},\qquad
> \operatorname{Var}(T^*)=\frac3{80}-\left(\frac1{16}\right)^2=\frac{43}{1280}.
> $$
>
> 这里 $\mathbb ET^*=\mathbb ET=1/16$。再取 $g(p)=p^4$，有 $g'(1/2)=1/2$、$I_5(1/2)=20$，故 CRLB 为 $(1/2)^2/20=1/80$。最终
>
> $$
> \frac1{80}<\frac{43}{1280}<\frac{15}{256}.
> $$
>
> 利用充分统计量确实降低了方差，在本题给定的 $n,p$ 下仍高于下界。

### C6 Poisson 样本方差的改进

提高题（非考试要求）。设 $X_i\overset{\mathrm{iid}}{\sim}\operatorname{Poisson}(\lambda)$，$\lambda>0$、$n\ge2$。可用 Poisson 模型满足 CRLB 的求导条件。记 $S=\sum_iX_i$，$V_n=(n-1)^{-1}\sum_i(X_i-\bar X_n)^2$。

1. 证明 $S$ 对 $\lambda$ 充分，说明 $V_n$ 无偏且有有限二阶矩（可用 Poisson 各阶矩有限）。
2. 证明 $X_1\mid S=k\sim\operatorname{Binomial}(k,1/n)$，求其条件一、二阶矩。
3. 构造 $T^*=\mathbb E(V_n\mid S)$，求方差并判断是否达到 CRLB。
4. 用全方差公式证明 $\operatorname{Var}(T^*)<\operatorname{Var}(V_n)$。

提示：第 (4) 问考察 $S=2$ 时的样本 $(2,0,\ldots,0)$ 与 $(1,1,0,\ldots,0)$。

**考点** · [[统计学完全教程/第9章 参数推断/p17 第9章 参数推断（二）充分统计量与指数族#5. Rao–Blackwell 定理|Poisson 条件分布与严格改进]] · [[统计学完全教程/第9章 参数推断/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法#6.1 有限样本的 Cramér–Rao 下界|是否达到信息下界]]

> [!note]- 知识点与详细解答
>
> **先学知识点**
>
> 在 Poisson 模型里，均值和方差都是 $\lambda$，所以样本方差也可以用来估计 $\lambda$。给定样本总和后，未知的 $\lambda$ 会从计数分配的条件概率里约掉。Rao–Blackwell 改进就是用这种分配规律给样本方差做条件平均。
>
> **详细解答**
>
> **(1) 证明充分性和无偏性。** 联合概率为
>
> $$
> \prod_i\frac{e^{-\lambda}\lambda^{x_i}}{x_i!}
> =\underbrace{e^{-n\lambda}\lambda^{S}}_{\text{含参数}}\underbrace{\frac1{\prod_i x_i!}}_{\text{只含数据}}.
> $$
>
> 故 $S$ 对 $\lambda$ 充分。把平方和展开，
>
> $$
> (n-1)V_n=\sum_iX_i^2-n\bar X_n^2.
> $$
>
> 由 $\mathbb EX_i^2=\lambda+\lambda^2$ 和 $\mathbb E\bar X_n^2=\lambda^2+\lambda/n$，取期望得到 $(n-1)\mathbb EV_n=(n-1)\lambda$，所以 $\mathbb EV_n=\lambda$。$V_n$ 是样本的二次式，Poisson 的四阶矩有限，因此 $V_n^2$ 的期望有限。
>
> **(2) 计算条件分布和矩。** 令 $R=\sum_{i=2}^nX_i$。$X_1$ 与 $R$ 独立，且 $R\sim\operatorname{Poisson}((n-1)\lambda)$、$S\sim\operatorname{Poisson}(n\lambda)$。对 $0\le j\le k$，
>
> $$
> \begin{aligned}
> P(X_1=j\mid S=k)
> &=\frac{P(X_1=j)P(R=k-j)}{P(S=k)}\\
> &=\frac{(e^{-\lambda}\lambda^j/j!)\,(e^{-(n-1)\lambda}[(n-1)\lambda]^{k-j}/(k-j)!)}
> {e^{-n\lambda}(n\lambda)^k/k!}\\
> &=\binom kj\left(\frac1n\right)^j\left(1-\frac1n\right)^{k-j}.
> \end{aligned}
> $$
>
> 这就是 $\operatorname{Binomial}(k,q)$ 的概率，其中 $q=1/n$。因此 $\mathbb E(X_1\mid S=k)=kq$，而 $\mathbb E(X_1^2\mid S=k)=kq(1-q)+(kq)^2$，即条件方差加条件均值的平方。
>
> **(3) 条件平均后求下界。** 给定 $S=k$ 时，$\bar X_n=k/n$ 已固定。每个 $X_i$ 的条件二阶矩由对称性都等于第 (2) 问的结果，所以
>
> $$
> \begin{aligned}
> \mathbb E\!\left[\sum_iX_i^2\mid S=k\right]
> &=n[kq(1-q)+(kq)^2]
> =k(1-1/n)+k^2/n,\\
> \mathbb E(V_n\mid S=k)
> &=\frac{k(1-1/n)+k^2/n-k^2/n}{n-1}
> =\frac{k}{n}.
> \end{aligned}
> $$
>
> 故 $T^*=S/n=\bar X_n$，其方差为 $\lambda/n$。单条 Poisson 得分为 $X/\lambda-1$，方差为 $1/\lambda$，所以 $I_n(\lambda)=n/\lambda$。目标 $g(\lambda)=\lambda$ 的导数是 $1$，CRLB 为 $\lambda/n$，与 $T^*$ 的方差相等。
>
> **(4) 证明严格降低。** 全方差公式给出
>
> $$
> \operatorname{Var}(V_n)-\operatorname{Var}(T^*)=\mathbb E[\operatorname{Var}(V_n\mid S)].
> $$
>
> 在 $S=2$ 时，$(2,0,\ldots,0)$ 和 $(1,1,0,\ldots,0)$ 都有正条件概率。它们的平方和分别为 $4,2$，而 $S^2/n=4/n$ 相同，所以两个样本方差相差 $2/(n-1)>0$。于是 $\operatorname{Var}(V_n\mid S=2)>0$。由于 $P(S=2)>0$，右边的期望严格为正，故 $\operatorname{Var}(T^*)<\operatorname{Var}(V_n)$。
