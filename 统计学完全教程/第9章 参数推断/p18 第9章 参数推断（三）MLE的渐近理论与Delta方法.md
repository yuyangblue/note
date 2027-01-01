# 《统计学完全教程》第9章 参数推断（三）：MLE 的渐近理论与 Delta 方法 - 笔记

![[统计学完全教程/第9章 参数推断/figure/p18 第9章 参数推断（三）MLE的渐近理论与Delta方法-导图.canvas|720]]

> **参考来源**：课本第 9 章 9.5、9.7–9.12 节与附录 9.13.1（证明）；**18.650 视频**（B站合集 `BV1hp4y1i77w` 分P p05：MLE 相合性/渐近正态/最优性；p06 末尾：Delta 方法；课件 `03_Lectures4-5_Maximum_Likelihood.pdf`、`04_Lecture6_Method_of_Moments.pdf`，逐字稿 Lec5/Lec6）；**CMU 36-705 Lecture Notes 15–16**（渐近理论、MLE 最优性，桌面 `All of Statistics 统计部分\01_主线_Wasserman_36-705_Fall2020\LectureNotes\`，对照表见 `统计学完全教程/原始材料/CMU36-705_课程资源与章节对照.md`）。

> **课堂课件**。武大刘常钰 Lecture 4 第 57–59、82–83 页和 Lecture 5 第 14–16、49–67 页。

> [!tip] 期末复习｜武大 Lecture 5_1 第 13–26、48–68 页，5_2 第 3–17 页，复习第 6–7 页
> **先掌握**　重点算得分、Fisher 信息、标准误和 CRLB。分清固定样本量的无偏下界与渐近近似。
>
> **复习顺序**　渐近效率比较和参数 Bootstrap 有作业关联，做对应题时回看。多参数信息矩阵在授课课件中。

## 目录

- [[#1. 核心概念]]
**一、为什么能估准**

- [[#2. Kullback–Leibler 散度与可识别性]]
- [[#3. MLE 的相合性]]

**二、误差有多大，能否更小**

- [[#4. 得分函数与 Fisher 信息]]
- [[#5. 渐近正态与置信区间]]
- [[#6. 最优性与渐近相对效率]]
  - [[#6.1 有限样本的 Cramér–Rao 下界]]
  - [[#6.2 渐近效率]]

**三、估计目标变了怎么办**

- [[#7. Delta 方法]]
- [[#8. 多参数模型]]
- [[#9. 参数 Bootstrap]]
- [[#10. 检验假设条件]]
- [[#11. 例题]]
- [[#12. 本节重点]]

---

## 1. 核心概念

抛 10 次得到 7 次正面，[[p16 第9章 参数推断（一）矩估计与极大似然#1.1 贯穿例题：一枚不知道多偏的硬币|p16 §1.1]] 已经算出 $\hat p=0.7$。这里沿用同一个估计量，依次问三个问题。性质总览见 [[统计学完全教程/第9章 参数推断/p16 第9章 参数推断（一）矩估计与极大似然.md#5.1 五条主要性质（9.4 节）|p16 §5.1]]。

| 学习单元 | 硬币问题 | 要带走的结论 |
| --- | --- | --- |
| §2–§3 相合性 | 抛得越来越多，哪个候选值最终胜出？ | 总体目标在真值处最高，还要保证样本目标足够接近它 |
| §4–§6 精度与效率 | $0.7$ 会波动多少？换个估计量能更稳吗？ | 用信息量算标准误，在规定范围内比较方差下界 |
| §7–§10 参数变换与应用 | 要估计正反面的对数比，原来的标准误还能用吗？ | 先看变换的导数，再选择 Delta 方法或其他近似 |

贯穿例题还是那枚硬币（$n = 10$、$S = 7$、$\widehat{\theta} = 0.7$，背景见 p16 §1.1），本篇给它算出最后三个数：标准误 $\widehat{\text{se}} \approx 0.145$、近似 95% 置信区间 $[0.416,0.984]$、以及 logit 变换后的区间 $[0.376,0.900]$。 样本量只有 10，这里用于演示算法，有限样本覆盖率见 [[p15b 第6章 模型统计推断与学习（二）置信集与假设检验|p15b]] §5.5。

除 §6.1 的有限样本下界等结论外，本篇主要讨论大样本近似（$n \to \infty$），用到第 5 章的几种工具：大数定律（[[统计学完全教程/第5章 收敛与极限/p13 第5章 收敛（上）收敛类型与大数定律.md#5. 强大数定律|p13 §5]]）、CLT（[[统计学完全教程/第5章 收敛与极限/p14 第5章 收敛（下）中心极限定理与Delta方法.md#2. 中心极限定理 CLT|p14 §2]]）、Slutsky（[[统计学完全教程/第5章 收敛与极限/p13 第5章 收敛（上）收敛类型与大数定律.md#3. 收敛的关系|p13 §3]]）与 Delta 方法（[[统计学完全教程/第5章 收敛与极限/p14 第5章 收敛（下）中心极限定理与Delta方法.md#4. Delta 方法|p14 §4]]）。读证明时把"这一步用的是第 5 章的哪个定理"认出来，证明就不再是符号堆。

## 2. Kullback–Leibler 散度与可识别性

**为什么突然引入 KL 散度？** 设硬币真值是 $0.6$。即使某一轮的样本让 $0.7$ 胜出，我们仍想知道，长期平均下来哪个参数的对数似然更大。把真模型与候选模型每次观测的对数似然相减，再按真模型取期望，就得到 KL 散度。

例如候选值为 $0.5$ 时，平均差为 $0.6\log(0.6/0.5)+0.4\log(0.4/0.5)\approx0.0201$。换回真值 $0.6$，差就是 $0$。所以比较总体平均对数似然，等价于寻找 KL 散度最小的模型。

**定义**：两个 PDF $f, g$ 的 **Kullback–Leibler 散度**

$$D(f,g) = \int f(x)\log\frac{f(x)}{g(x)}\,dx \qquad (9.6)$$

**为什么 KL 非负（Lecture 5，第 14–15 页）**。在 $f>0$ 的地方令 $R=g(X)/f(X)$，并在 $X\sim f$ 下取期望。$\mathbb E_f R=\int_{\{f>0\}}g(x)\,dx\le1$。由 $\log$ 的凹性，$\mathbb E_f\log R\le\log\mathbb E_f R\le0$，而左边等于 $-D(f,g)$。若 $D(f,g)=0$，Jensen 取等要求 $R$ 几乎处处为常数，同时 $\mathbb E_f R=1$，故该常数为 1 且 $g$ 在 $\{f>0\}$ 外无概率质量。于是两者给出同一分布。

读法：$\log\frac{f}{g}$ 逐点比较两个密度在同一处的取值，再用 $f$ 加权平均——"真分布 $f$ 觉得 $g$ 有多不像它"。可证 $D(f,g) \ge 0$ 且 $D(f,f) = 0$。注意：$D$ **不对称**（$D(f,g) \ne D(g,f)$），所以形式上不是距离——课本脚注明确说它只是"类距离"。

硬币的 KL 散度可以手算。Bernoulli 分布只有两个点，积分变求和：

$$D(\theta_*, \theta) = \theta_* \log\frac{\theta_*}{\theta} + (1-\theta_*)\log\frac{1-\theta_*}{1-\theta}$$

取真值 $\theta_* = 0.7$、候选 $\theta = 0.5$：$D = 0.7\log\frac{0.7}{0.5} + 0.3\log\frac{0.3}{0.5} = 0.7 \times 0.336 - 0.3 \times 0.511 \approx 0.082 > 0$。可以（并值得）再试几个 $\theta$：离 0.7 越远 $D$ 越大，$\theta = 0.7$ 时 $D = 0$ 取最小。

**概念（可识别性）**：记 $D(\theta,\psi) \equiv D(f(x;\theta), f(x;\psi))$。称模型 $\mathfrak{F}$ **可识别**（identifiable），如果 $\theta \ne \psi$ 蕴涵 $D(\theta,\psi) > 0$——不同的参数值对应**不同的分布**。此后默认模型可识别。

**动机**：可识别性是相合性的最低要求——如果两个参数值给出同一个分布，数据根本无法区分它们，任何估计量都谈不上收敛到"真值"。

## 3. MLE 的相合性

**思路（整个证明只做一件事：说明对数似然的平均值的最大点收敛到真值）**。设 $\theta_*$ 为真值。最大化 $\ell_n(\theta)$ 等价于最大化

$$M_n(\theta) = \frac{1}{n}\left(\ell_n(\theta) - \ell_n(\theta_*)\right)$$

把总对数似然除以 $n$，得到可以用大数定律的样本平均。再减去真值处的平均对数似然，让 $M_n(\theta_*)=0$，便于比较任意候选参数和真值的差距。这两步不改变最大点，因此仍在分析同一个 MLE。真值出现在这里，是因为我们在证明算法的性质，实际求 MLE 时仍直接最大化 $\ell_n(\theta)$。

由大数定律，$M_n(\theta)$ 逐点收敛到

$$M(\theta)=\int \log\frac{f(x;\theta)}{f(x;\theta_*)}f(x;\theta_*)\,dx=-D(\theta_*,\theta)$$

这里固定候选值 $\theta$，但所有观测都来自 $f(\cdot;\theta_*)$，所以期望是在**真值** $\theta_*$ 下取的。对数比的分子是候选密度，分母是真密度，因此这个期望等于 KL 散度的负值。可识别性保证 $\theta_*$ 是 $M$ 的唯一最高点。要判断样本最高点是否靠近它，还需控制整条样本曲线。

**为什么大数定律还不够？** 逐点收敛允许我们先选定 $0.5$ 或 $0.7$，再让样本量增大。实际胜出的 $\hat\theta_n$ 却是看完数据才选出的，每一轮都可能变化。若某处有随样本移动的窄高峰，固定位置可能看不见它，最大化却会选中它。下面是一组足够条件。

- **一致收敛**。$\sup_\theta |M_n(\theta)-M(\theta)|\xrightarrow{P}0$。连所有候选点中最大的偏差都趋于零，自然也控制了随机选中的 $\hat\theta_n$。
- **可识别 + $M(\theta)$ 表现良好**：对每个 $\varepsilon > 0$，$\sup_{\lvert\theta - \theta_*\rvert \ge \varepsilon} M(\theta) < M(\theta_*)$——真值处的总体目标与邻域外的目标值之间有间隙。

**定理 9.13**：上述两条成立时，MLE $\widehat{\theta}_n \xrightarrow{P} \theta_*$。

**证明（课本附录 9.13.1）**。记 $d_n=\sup_{\theta\in\Theta}|M_n(\theta)-M(\theta)|$。MLE 满足 $M_n(\hat\theta_n)\ge M_n(\theta_*)$，所以
$$M(\theta_*)-M(\hat\theta_n)
\le [M_n(\hat\theta_n)-M(\hat\theta_n)]+[M(\theta_*)-M_n(\theta_*)]
\le 2d_n\xrightarrow{P}0.$$

任给 $\varepsilon>0$，目标分离给出 $\delta>0$，使 $\lvert\theta-\theta_*\rvert\ge\varepsilon$ 时 $M(\theta_*)-M(\theta)\ge\delta$。因此
$$\mathbb P\bigl(\lvert\hat\theta_n-\theta_*\rvert\ge\varepsilon\bigr)
\le\mathbb P\bigl(M(\theta_*)-M(\hat\theta_n)\ge\delta\bigr)\to0.$$

上面的 $2d_n$ 来自两个位置：在 $\hat\theta_n$ 处，样本目标可能比总体目标高。在 $\theta_*$ 处，样本目标可能比总体目标低。每一边最多差 $d_n$。$\hat\theta_n$ 会随样本移动，所以这里需要对所有候选同时成立的误差界。

可识别性保证真值是唯一最高点，目标分离还要求离真值一定距离以外，所有候选的目标都低一截。逐点收敛可能漏掉位置在变的尖峰。两个具体反例和数值近似最大点的证明见 [[p20 第9章 参数推断（五）M估计与Z估计#3. 相合性的三条条件|p20 §3]]。（Lecture 5，第 17–23 页）

CMU L15 的例子中，第 $i$ 组有两个独立的 $N(\mu_i,\sigma^2)$ 观测，每组各有一个未知均值。最大化似然后得到 $\hat\sigma^2=(4n)^{-1}\sum_i(Y_{i1}-Y_{i2})^2$。各组差值服从 $N(0,2\sigma^2)$，所以由大数定律，$\hat\sigma^2\xrightarrow{P}\sigma^2/2$。这里随着组数 $n$ 增大，待估的均值个数也随之增大。

## 4. 得分函数与 Fisher 信息

**第二单元 · 误差有多大，能否更小？** 相合性只告诉我们误差会缩小。要知道它缩得多快，先看两件事：一批随机数据能让对数似然的斜率波动多少，以及曲线在峰顶有多弯。

**定义 9.16（得分函数）**：

$$s(X;\theta) = \frac{\partial \log f(X;\theta)}{\partial \theta} \qquad (9.9)$$

读法：单条观测的**对数似然的斜率**——数据 $X$ 停在 $x$ 处时，把参数 $\theta$ 微调一点，"这批数据的可能性"变大还是变小、变化多快。

硬币（$n=1$）的得分可以手算。$\log f(X;\theta) = X\log\theta + (1-X)\log(1-\theta)$，求导：

$$s(X;\theta) = \frac{X}{\theta} - \frac{1-X}{1-\theta}$$

$X=1$（正面）时 $s = 1/\theta$——观察到正面后，把 $\theta$ 调大会显著提高可能性；$X=0$ 时 $s = -1/(1-\theta)$，方向相反。

**定义（Fisher 信息）**：

$$I_n(\theta) = \sum_{i=1}^n \mathbb{V}_\theta\left(s(X_i;\theta)\right) \qquad (9.10)$$

这里 $\mathbb V_\theta$ 表示在参数为 $\theta$ 的分布下取方差。固定 $\theta$ 后，观测 $X_i$ 的随机性使得分 $s(X_i;\theta)$ 发生波动，方差衡量的就是这种波动。

$n=1$ 时记 $I(\theta)$。

**引理 9.31**：$\mathbb{E}_\theta\left[s(X;\theta)\right] = 0$，从而 $\mathbb{V}_\theta(s) = \mathbb{E}_\theta(s^2)$。

**证明**：
整段只做一件事：对"密度积分为 1"这条恒等式求导。归一化 $1 = \int f(x;\theta)\,dx$ 两边对 $\theta$ 求导（先展开：积分号下求导）：
$$0 = \int \frac{\partial f(x;\theta)}{\partial\theta}dx = \int \frac{\partial f / \partial\theta}{f}\,f(x;\theta)\,dx = \int s(x;\theta)f(x;\theta)\,dx = \mathbb{E}_\theta\,s(X;\theta)$$
（再除：除以 $f$ 把导数改写成 $\log f$ 的导数即得分；积分回来正好是期望。）∎

硬币复算：$\mathbb{E}_\theta\,s = \dfrac{\mathbb{E}(X)}{\theta} - \dfrac{1-\mathbb{E}(X)}{1-\theta} = \dfrac{\theta}{\theta} - \dfrac{1-\theta}{1-\theta} = 0$。得分正负相抵、期望为零——观察到正面想把 $\theta$ 往上调、观察到反面想往下调，平均不偏不倚。

**定理 9.17**：$I_n(\theta) = n\,I(\theta)$，且有第二种算法

$$I(\theta) = -\mathbb{E}_\theta\left(\frac{\partial^2 \log f(X;\theta)}{\partial\theta^2}\right) \qquad (9.11)$$

（$n$ 个独立观测的得分方差直接相加，所以 $I_n = nI$——信息随样本量**线性**积累。）

为什么信息也能用二阶导数算？从 $\mathbb E_\theta[s(X;\theta)]=0$ 出发对 $\theta$ 再求导。写成积分后，乘积里一项是 $s$ 的导数，另一项是密度的导数。利用 $\partial_\theta f=sf$ 得到
$$0=\mathbb E_\theta[\partial_\theta s(X;\theta)]+\mathbb E_\theta[s(X;\theta)^2].$$
第一项的被积函数是对数密度的二阶导数，第二项是均值为零的得分的方差。移项后就得到上面的等式。

**动机（Fisher 信息在测什么）**：得分期望为零（引理 9.31），但它的**波动幅度**取决于数据对 $\theta$ 有多敏感——数据越能"暴露"参数（分布越尖、越依赖 $\theta$），单条观测的得分越舍得给大数值，方差越大，Fisher 信息越大。期望为零、方差非零：得分本质是一个**均值为零的噪声项**，这正是 §5 的证明里分子走 CLT 的原因。


硬币复算：$s = X/\theta - (1-X)/(1-\theta)$ 是 $X$ 的线性函数，斜率 $\frac{1}{\theta} + \frac{1}{1-\theta}$，故

$$I(\theta) = \mathbb{V}(s) = \left(\frac{1}{\theta} + \frac{1}{1-\theta}\right)^2 \mathbb{V}(X) = \frac{\mathbb{V}(X)}{\theta^2(1-\theta)^2} = \frac{\theta(1-\theta)}{\theta^2(1-\theta)^2} = \frac{1}{\theta(1-\theta)}$$

在 $\theta = 0.7$ 处 $I = \frac{1}{0.21} \approx 4.76$，$n = 10$ 条观测合计 $I_n = 47.6$。顺带一个值得记的现象：$I(\theta)$ 在 $\theta = 0.5$（公平硬币）处最小、$\theta$ 靠近 0 或 1 时反而变大——稀有事件一旦出现，信息量很大。

![[统计学完全教程/第9章 参数推断/figure/p18_Fisher信息与得分方差.png|820]]

*画图时固定真值 $p=0.7$。变的是重新抛一次后看到的正面或反面，因此对这两个得分按对应概率取方差。*

**独立但不同分布时怎样累计信息**。若每个 $X_i$ 用自己的密度 $f_i(x;\theta)$，总得分仍是 $\sum_i s_i(X_i;\theta)$。在各分量满足正则条件时，独立性让得分之间的协方差为零，所以总信息是 $\sum_i I_i(\theta)$。只有各个 $I_i$ 相同才可简写成 $nI(\theta)$。例如用精度不同的正态传感器测同一个 $\mu$，第 $i$ 台的已知方差为 $\sigma_i^2$，它提供的信息是 $1/\sigma_i^2$。因此以信息为权重、再归一化，就得到逆方差加权。

## 5. 渐近正态与置信区间

**定理 9.18（MLE 的渐近正态）**：令 $\text{se} = \sqrt{\mathbb{V}(\widehat{\theta}_n)}$，在适当的正则条件下：

1. $\text{se} \approx \sqrt{1/I_n(\theta)}$ 且 $\dfrac{\widehat{\theta}_n - \theta}{\text{se}} \rightsquigarrow N(0,1)$；
2. 用估计值 $\widehat{\text{se}} = \sqrt{1/I_n(\widehat{\theta}_n)}$ 替换后 $\dfrac{\widehat{\theta}_n - \theta}{\widehat{\text{se}}} \rightsquigarrow N(0,1)$ 仍成立。

这个定理可以直接读成 $\hat\theta_n-\theta\approx Z/\sqrt{I_n(\theta)}$，其中 $Z$ 近似标准正态。直观上，整批得分的标准差是 $\sqrt{I_n}$，而峰顶附近的曲率的绝对值量级是 $I_n$。从真值走到斜率为零的最大点，典型位移约为 $\sqrt{I_n}/I_n=1/\sqrt{I_n}$。独立同分布时样本量变成 4 倍，标准误约减半。

使用该定理时，要能在真值附近对对数似然求导、控制平均曲率，得分要有有限方差且信息量为正，估计量也要以趋于 1 的概率落在可用得分方程的内点。下面的推导会逐项用到这些条件。均匀上端点的 MLE 位于由数据确定的可行边界，支撑随参数变化。它仍然相合，误差在 $n$ 尺度上趋于单侧指数分布，计算见 [[p19 第9章 参数推断（四）误差尺度与非正态极限#3. Uniform 最大值的非正态极限|p19 §3]]。（Lecture 5，第 64 页）

**证明思路（课本附录 9.13.1；每步用了哪个工具要认出来）**：
整段只做一件事：从"MLE 是驻点"推出一个"分子分母都能用大数定律/CLT 处理"的比值。
**在真值处展开得分（Lecture 5，第 49–53 页）**。设真值为 $\theta_0$、$\ell_n$ 为整批样本的对数似然。对一阶导数用中值定理，在真值和内点 MLE 之间存在 $\tilde\theta_n$，使
$$0=\ell_n'(\hat\theta_n)=\ell_n'(\theta_0)+\ell_n''(\tilde\theta_n)(\hat\theta_n-\theta_0),
\qquad \sqrt n(\hat\theta_n-\theta_0)=
\frac{n^{-1/2}\sum_i s(X_i;\theta_0)}{-n^{-1}\ell_n''(\tilde\theta_n)}.$$

- **分子用中心极限定理。** 真值处的单条得分期望为零、方差为 $I(\theta_0)$。将 $n$ 条得分相加后除以 $\sqrt n$，得到极限 $N(0,I(\theta_0))$。
- **分母用大数定律。** 分母是负曲率的样本平均。相合性给出 $\tilde\theta_n\xrightarrow{P}\theta_0$。用真值附近二阶导数的一致大数定律和总体曲率的连续性，得到分母依概率趋于 $I(\theta_0)>0$。
- **相除用 Slutsky。** 分子除以趋向常数 $I(\theta_0)$ 的量，极限方差除以 $I(\theta_0)^2$，因此 $\sqrt n(\hat\theta_n-\theta_0)\rightsquigarrow N(0,1/I(\theta_0))$。

**最后换掉真值**：$I(\theta)$ 连续时 $I(\widehat{\theta}) \xrightarrow{P} I(\theta)$（相合性的直接推论），再用一次 Slutsky 得第 2 条——真值 $\theta$ 未知时也能算出 $\widehat{\text{se}}$。∎

**定理 9.19（渐近置信区间）**：令

$$C_n = \left(\widehat{\theta} - z_{\alpha/2}\,\widehat{\text{se}},\ \widehat{\theta} + z_{\alpha/2}\,\widehat{\text{se}}\right)$$

则 $\mathbb{P}_\theta(\theta \in C_n) \to 1 - \alpha$。

**证明**：
令 $Z \sim N(0,1)$：
$$\mathbb{P}_\theta(\theta \in C_n) = \mathbb{P}_\theta\left(-z_{\alpha/2} \le \frac{\widehat{\theta} - \theta}{\widehat{\text{se}}} \le z_{\alpha/2}\right) \to \mathbb{P}(-z_{\alpha/2} < Z < z_{\alpha/2}) = 1-\alpha$$
第一步只是移项，第二步用定理 9.18 第 2 条。∎

**严格化（课件 Lecture_4 p77–p78：分布函数收敛 + 夹逼）**：上面第二步 "$Z_n\leadsto Z\Rightarrow$ 区间概率收敛"需要一点小心——依分布收敛只保证在 $F_Z$ 的连续点有 $F_{Z_n}(x)\to F_Z(x)$，而 $F_Z=\Phi$ 虽处处连续，左端点涉及**严格不等号** $\{Z_n<-z\}$，必须用夹逼。记 $F_n(x)=\mathbb{P}_\theta(Z_n\le x)$、$z=z_{\alpha/2}$：
- 右端点直接由收敛得 $F_n(z)\to\Phi(z)$；
- 左端点：对任意 $\delta>0$，$F_n(-z-\delta)\le\mathbb{P}_\theta(Z_n<-z)\le F_n(-z)$。取 $n\to\infty$ 再令 $\delta\downarrow0$，两边都趋于 $\Phi(-z)$，故 $\mathbb{P}_\theta(Z_n<-z)\to\Phi(-z)$。
于是 $\mathbb{P}_\theta(\theta\in C_n)=F_n(z)-\mathbb{P}_\theta(Z_n<-z)\to\Phi(z)-\Phi(-z)=1-\alpha$。∎

**注意**：这正是课本定理 6.16 的一般形式（$T_n$ 不必是 MLE，只需 $(T_n-\theta)/s_n\leadsto N(0,1)$；见 [[统计学完全教程/第6章 模型统计推断与学习/p15b 第6章 模型统计推断与学习（二）置信集与假设检验.md#5.5 基于正态的置信区间|p15 §5.5]]）。$Z_n$ 对每个 $n$ 精确正态时（如 $\sigma$ 已知的正态均值），覆盖率对每个 $n$ 精确为 $1-\alpha$；这里只有极限保证，有限样本可能明显低于 nominal 水平。

**例 9.20（Bernoulli）：用 Fisher 信息求硬币比例的标准误。** §4 已求得 $I(p)=1/[p(1-p)]$，所以把 $\hat p$ 代入后，$\widehat{\operatorname{se}}(\hat p)=1/\sqrt{nI(\hat p)}=\sqrt{\hat p(1-\hat p)/n}$。这与第 6 章从正面比例的方差直接得到的公式一致。$n=10,\hat p=0.7$ 时约为 $0.145$。区间端点及这个小样本下的实际覆盖率见 [[p15b 第6章 模型统计推断与学习（二）置信集与假设检验#5.5 基于正态的置信区间|p15 §5.5]]。

另外两个例子说明怎样从模型得到信息和标准误。

- **例 9.21（正态，$\sigma^2$ 已知）**：$s(X;\theta) = (X-\theta)/\sigma^2$，$s' = -1/\sigma^2$，$I(\theta) = 1/\sigma^2$；由定理 9.18 $\overline{X}_n \approx N(\theta, \sigma^2/n)$——本例正态近似**精确成立**而非渐近。
- **例 9.22（Poisson）**：$\widehat{\lambda} = \overline{X}_n$，$I(\lambda) = 1/\lambda$，$\widehat{\text{se}} = \sqrt{\widehat{\lambda}_n/n}$，$1-\alpha$ 区间 $\widehat{\lambda}_n \pm z_{\alpha/2}\sqrt{\widehat{\lambda}_n/n}$。

**课件例题（Lecture 5，第 57、60–61 页）**。

- **Poisson 来电率**。100 分钟共 250 次，样本单位是一分钟，故 $\hat\lambda=2.5$ 次/分钟。$s(X;\lambda)=X/\lambda-1$，所以 $I(\lambda)=1/\lambda$，估计标准误为 $\sqrt{2.5/100}\approx0.158$，渐近 95% 区间约为 $[2.19,2.81]$。
- **几何分布**。这里 $X$ 数的是首次成功**之前的失败次数**，从 0 起算。$P_p(X=x)=p(1-p)^x$，所以 $s(X;p)=1/p-X/(1-p)$，$I(p)=\operatorname{Var}_p(X)/(1-p)^2=1/[p^2(1-p)]$。当 $n=100,\bar x=3$，$\hat p=1/(1+\bar x)=0.25$，估计标准误为 $\hat p\sqrt{(1-\hat p)/n}\approx0.02165$，渐近 95% 区间约为 $[0.2076,0.2924]$。

## 6. 最优性与渐近相对效率

**比较之前先限定范围。** 永远输出常数的估计量方差为零，却可能一直偏离真值。§6.1 固定样本量，比较满足条件的无偏估计量。§6.2 让样本量增大，比较正则估计量的极限方差。达到后一种下界，并不保证小样本时 MSE 最小。

### 6.1 有限样本的 Cramér–Rao 下界

先固定样本量，问**任意无偏估计量的方差至少有多大**。设 $\theta$ 是单个未知参数，$T(X^n)$ 对关注量 $g(\theta)$ 无偏且有有限方差。记整批数据的得分为 $U_n(\theta)=\ell_n'(\theta)$，样本 Fisher 信息为 $I_n(\theta)=\operatorname{Var}_\theta(U_n)=nI(\theta)>0$。若支撑固定、真值位于参数空间内部，并且相应的积分或求和可以和求导交换，则
$$\operatorname{Var}_\theta(T)\ge\frac{[g'(\theta)]^2}{I_n(\theta)}.$$

**分子的导数从哪里来？** 因为对每个 $\theta$ 都有 $\mathbb E_\theta T=g(\theta)$，对两边求导。$T$ 是给定的样本函数，参数只出现在联合密度或质量函数 $f_n$ 中，所以 $\partial_\theta f_n=f_nU_n$ 把导数变成了 $\mathbb E_\theta(TU_n)$。得分期望为零，这就是 $\operatorname{Cov}_\theta(T,U_n)$。柯西–施瓦茨不等式给出
$$[g'(\theta)]^2=\operatorname{Cov}_\theta(T,U_n)^2
\le\operatorname{Var}_\theta(T)I_n(\theta).$$
当 $T-g(\theta)=g'(\theta)U_n/I_n(\theta)$ 几乎处处成立时取等。

- **正态均值，方差已知。** $X_i\sim N(\mu,\sigma^2)$ 时，$I_n(\mu)=n/\sigma^2$。样本均值对 $\mu$ 无偏且方差为 $\sigma^2/n$，恰好达到下界。若估的是 $g(\mu)=a\mu+b$，下界为 $a^2\sigma^2/n$，$a\bar X_n+b$ 同样达到下界。
- **Poisson 来电率。** $I_n(\lambda)=n/\lambda$，因此任意对 $\lambda$ 无偏的估计量方差至少为 $\lambda/n$。$\bar X_n$ 的实际方差就是 $\lambda/n$。
- **Bernoulli 正面概率。** 当 $0<p<1$ 时，$I_n(p)=n/[p(1-p)]$，所以 $\bar X_n$ 的实际方差 $p(1-p)/n$ 等于下界。[[p17 第9章 参数推断（二）充分统计量与指数族#5. Rao–Blackwell 定理|p17 §5]] 也从条件期望出发，由 $X_1$ 得到了同一个估计量。

检查题目时先拿模型算信息，拿目标 $g$ 算导数，再判断手头的估计量是否无偏以及实际方差是否取等。正态均值的样本均值在有限样本就取等。一般的正则 MLE 则由 §5 给出 $1/I_n(\theta)$ 的大样本误差近似。关注量为 $\mu^2$ 的算例和求导的条件见[[统计相关内容讲解_整理稿|11 月 30 日课堂讲解整理稿]]。

**什么时候能达到下界**。CRLB 的证明使用了 $\operatorname{Cov}_\theta(T,U_n)=g'(\theta)$ 和柯西–施瓦茨不等式。它的等号条件为
$$
T-g(\theta)=\frac{g'(\theta)}{I_n(\theta)}U_n(\theta)
\quad\text{几乎必然}.
$$
如果右边与 $g(\theta)$ 合在一起能化为只依赖数据的统计量，就可能实现等号。例如不同精度的正态传感器给出 $T=\sum_i X_i/\sigma_i^2\big/\sum_i1/\sigma_i^2$。如果没有无偏统计量能实现等号，最小方差仍可能高于下界。要比较无偏估计量是否最优，还可以检查它是不是完备充分统计量的函数，再用 Rao–Blackwell 与完备性来论证。配套练习见 [[统计学完全教程/作业/板块6 Fisher信息CRLB与渐近理论（第9章二）作业#C1 不同精度的传感器|C1]]、[[统计学完全教程/作业/板块6 Fisher信息CRLB与渐近理论（第9章二）作业#C2 指数函数的无偏估计|C2]]。

### 6.2 渐近效率

> [!info] 作业涉及
> 课件未展开中位数与均值的渐近效率比较。做教材第 147 页第 7 题时回看，勿与无偏估计量的 CRLB 混淆。

**动机（一个具体比较）**：$X_1,\cdots,X_n \sim N(\theta,\sigma^2)$ 时 MLE 是 $\overline{X}_n$，另一个合理估计是样本中位数 $\widetilde{\theta}_n$。两者都相合，但

$$\sqrt{n}(\overline{X}_n - \theta) \rightsquigarrow N(0, \sigma^2), \qquad \sqrt{n}(\widetilde{\theta}_n - \theta) \rightsquigarrow N\left(0, \sigma^2\frac{\pi}{2}\right)$$

中位数收敛到正确的值，但方差比 MLE 大 $\pi/2 \approx 1.57$ 倍。"都相合"只是及格线，相合的估计量之间还要比**谁晃得少**。

**概念（渐近相对效率）**：设两个估计量 $T_n, U_n$ 满足 $\sqrt{n}(T_n - \theta) \rightsquigarrow N(0,t^2)$、$\sqrt{n}(U_n - \theta) \rightsquigarrow N(0,u^2)$，定义

$$\text{ARE}(U, T) = \frac{t^2}{u^2}$$

即 $U$ 相对 $T$ 的**渐近相对效率**。读法：$U$ 要达到 $T$ 的精度，大约需要 $1/\text{ARE}$ 倍的样本。正态例子里 $\text{ARE}(\text{中位数}, \text{MLE}) = 2/\pi \approx 0.64$——中位数要凑出均值 100 个样本的精度，大约得用 157 个。

**定理 9.23**：若 $\widehat{\theta}_n$ 是 MLE，$\widetilde{\theta}_n$ 是正则比较范围内的其他估计量，则（渐近意义下）

$$\mathbb{V}(\widetilde{\theta}_n) \ \gtrsim\ \mathbb{V}(\widehat{\theta}_n)$$

即 MLE 渐近方差最小，称 MLE **有效**（efficient）或**渐近最优**。

注意两条边界，都是考点：

- 这一切**以模型正确为前提**：模型错了 MLE 未必最优（本节例题 2 的 (e) 问就是模型错时估计量收敛到错误靶子的例子）；
- 定理的精确表述比"MLE 方差最小"微妙（课本脚注明说细节复杂），更一般的 optimality 理论在第 12 章决策论（对应 CMU 讲义 L14）。

## 7. Delta 方法

**第三单元 · 换一个估计目标。** 设 $g(p)=2p-1$ 表示正面概率减反面概率。$\hat p$ 偏高 $0.01$ 时，$g(\hat p)$ 就偏高 $0.02$，标准误也变成原来的两倍。对弯曲的函数，在真值附近用切线近似，局部放大倍数就是 $\lvert g'(p)\rvert$。

现在处理关注参数：$T = g(\theta)$，$g$ 光滑。MLE 的同变性（p16 定理 9.14）给出 $\widehat{T} = g(\widehat{\theta})$；问题变成：$\widehat{T}$ 的分布是什么、给它配什么标准误？
 
**定理 9.24（Delta 方法）**：若 $g$ 可微且 $g'(\theta) \ne 0$，则

$$\frac{\widehat{T} - \tau}{\widehat{\text{se}}(\widehat{T})} \rightsquigarrow N(0,1), \qquad \widehat{\text{se}}(\widehat{T}) = \left\lvert g'(\widehat{\theta})\right\rvert \widehat{\text{se}}(\widehat{\theta}) \qquad (9.15)$$

其中 $\tau = g(\theta)$。右边的 $\widehat{\text{se}}(\widehat{\theta})$ 是原估计量的估计标准误，正则 MLE 用 [[#5. 渐近正态与置信区间|§5]] 的 $1/\sqrt{I_n(\widehat\theta)}$ 计算。左边的 $\widehat{\text{se}}(\widehat T)$ 衡量变换后的估计量在换样本时有多大波动。由此构造渐近 $1-\alpha$ 置信区间 $\widehat{T} \pm z_{\alpha/2}\,\widehat{\text{se}}(\widehat{T})$。

**思路**：对 $g$ 做一阶泰勒展开 $g(\widehat{\theta}) \approx g(\theta) + g'(\theta)(\widehat{\theta} - \theta)$——渐近正态的估计量乘常数、加常数后仍是渐近正态，方差按 $(g')^2$ 缩放。直觉：$g'(\theta)$ 是参数空间到关注量空间的"局部汇率"，误差按汇率折算。（单变量 Delta 方法的完整推导见 [[统计学完全教程/第5章 收敛与极限/p14 第5章 收敛（下）中心极限定理与Delta方法.md#4.1 单变量 Delta 方法|p14 §4.1]]，这里只是把它用到 MLE 上并配上 Fisher 信息。）

硬币的 logit 区间，全程算一遍：关注参数 $\psi = g(p) = \log\frac{p}{1-p}$（对数几率）。同变性给 $\widehat{\psi} = \log\frac{0.7}{0.3} \approx 0.847$。Delta 方法给标准误：$g'(p) = \frac{1}{p(1-p)}$，所以

$$\widehat{\text{se}}(\widehat{\psi}) = \left|g'(\widehat{p})\right|\widehat{\text{se}}(\hat p) = \frac{1}{0.7 \times 0.3} \times 0.145 \approx 0.690 \qquad \left(= \frac{1}{\sqrt{n\widehat{p}(1-\widehat{p})}}\right)$$

在 logit 刻度上，近似 95% 区间为 $0.847\pm1.96(0.690)\approx[-0.505,2.200]$。因为 $g^{-1}(x)=1/(1+e^{-x})$ 单调递增，可以分别变换两个端点，得到概率刻度上的 $[0.376,0.900]$。这样变换不改变覆盖事件，因为 $g(p)\in[a,b]$ 等价于 $p\in[g^{-1}(a),g^{-1}(b)]$。§5 的 $[0.416,0.984]$ 来自在概率刻度直接做正态近似。两个程序的计算刻度不同，有限样本结果可以不同。

- **例 9.25（logit）**：一般情形即上面的推导：$\widehat{\text{se}}(\widehat{\psi}) = \frac{1}{\sqrt{n\,\widehat{p}(1-\widehat{p})}}$，95% 区间 $\widehat{\psi} \pm \dfrac{2}{\sqrt{n\widehat{p}(1-\widehat{p})}}$。
- **例 9.26（对数标准差）**：$X_1,\cdots,X_n \sim N(\mu,\sigma^2)$，$\mu$ 已知。$\widehat{\sigma}^2 = \frac{1}{n}\sum(X_i-\mu)^2$，$I(\sigma) = 2/\sigma^2$（对 $\log f$ 求 $\sigma$ 的两阶导可得），$\widehat{\text{se}} = \widehat{\sigma}/\sqrt{2n}$。取 $\psi = g(\sigma) = \log\sigma$，$g' = 1/\sigma$，则 $\widehat{\text{se}}(\widehat{\psi}) = \frac{1}{\sqrt{2n}}$，95% 区间 $\widehat{\psi} \pm \frac{2}{\sqrt{2n}}$——区间长度与数据完全无关，因为对数刻度把尺度参数的误差"标准化"了。

**课件中的两种变换（Lecture 5，第 59、62–63 页）**。

- **成功率转对数几率**。200 次中有 80 次成功，$\hat p=0.4$，$\hat\tau=\log(2/3)\approx-0.4055$，估计标准误为 $1/\sqrt{200(0.4)(0.6)}\approx0.1443$，渐近 95% 区间约为 $[-0.6884,-0.1226]$。
- **方差转对数方差**。$X_i\sim N(0,v)$，均值 0 已知，$\hat v=n^{-1}\sum_i X_i^2$，$I(v)=1/(2v^2)$。因此 $\widehat{\mathrm{se}}(\hat v)=\hat v\sqrt{2/n}$，而 $\widehat{\mathrm{se}}(\log\hat v)=\sqrt{2/n}$。若 $n=50,\hat v=4$，两者分别为 $0.8,0.2$。在对数刻度上得到 $\log 4\pm1.96(0.2)$，对两端取指数后，得到 $v$ 的渐近 95% 区间约为 $[2.70,5.92]$。

**两组 Logistic 的系数区间（Lecture 4，第 57–59、82–83 页）**。延续 [[p16 第9章 参数推断（一）矩估计与极大似然#4.3 条件似然与 Logistic 分类|p16 的两组邮件模型]]，$\hat\beta_1=\operatorname{logit}(\hat p_1)-\operatorname{logit}(\hat p_0)$。若 $0<p_j<1$，每组样本量都增大，则先由大数定律和连续映射得到相合性。再分别对两组的比例用中心极限定理和 Delta 方法。两组独立，所以作差时方差相加，得到
$$\widehat{\operatorname{se}}(\hat\beta_1)=
\sqrt{\frac{1}{n_0\hat p_0(1-\hat p_0)}+\frac{1}{n_1\hat p_1(1-\hat p_1)}}.$$
每组 100 次，分别成功 30 次与 70 次时，$\hat\beta_1=2\log(7/3)\approx1.6946$，标准误约为 $0.3086$，渐近 95% 区间约为 $[1.090,2.299]$。两端均为正，数据支持第 1 组的成功几率高于第 0 组。若某组全成功或全失败，组内 $\hat p_j$ 落在边界，以上 logit 估计和标准误无法直接计算。

## 8. 多参数模型

把单个观测的得分写成列向量 $s(X;\theta)=\nabla_\theta\log f(X;\theta)$。在正则条件下，单个观测与整批样本的信息矩阵分别为
$$I(\theta)=\mathbb E_\theta[s(X;\theta)s(X;\theta)^T]
=-\mathbb E_\theta[\nabla^2_\theta\log f(X;\theta)],\qquad I_n(\theta)=nI(\theta).$$

**如何从一维推广到向量（Lecture 5，第 65–67 页）**。记 $U_n=\nabla\ell_n$、$H_n=\nabla^2\ell_n$，其中 $\ell_n$ 是总对数似然。沿真值 $\theta_0$ 到估计值 $\hat\theta_n$ 的线段积分，得到
$$0=U_n(\hat\theta_n)
=U_n(\theta_0)+\left[\int_0^1 H_n\bigl(\theta_0+t(\hat\theta_n-\theta_0)\bigr)\,dt\right](\hat\theta_n-\theta_0).$$
各得分分量各自使用标量中值定理时，得到的中间点可能不同。沿线段积分会得到一个对整个向量都适用的平均 Hessian。设 $A_n$ 是方括号内的矩阵乘以 $-1/n$，则 $\sqrt n(\hat\theta_n-\theta_0)=A_n^{-1}n^{-1/2}U_n(\theta_0)$。平均曲率 $A_n$ 依概率趋于 $I(\theta_0)$，标准化得分由多元中心极限定理趋于 $N(0,I(\theta_0))$，结合起来得到下面的结论。

**定理 9.27**：正则条件下 $\widehat{\theta} \approx N(\theta, I_n(\theta)^{-1})$（即 $\sqrt{n}(\widehat{\theta}-\theta) \rightsquigarrow N(0, I(\theta)^{-1})$）。第 $j$ 个分量的标准误 $se_j = \sqrt{I_n^{-1}(j,j)}$（$I_n^{-1}$ 的第 $j$ 个对角元开方），近似协方差 $\text{Cov}(\widehat{\theta}_j, \widehat{\theta}_k) \approx I_n^{-1}(j,k)$。

注意：多参数情形方差和协方差**一起**由 $I_n^{-1}$ 给出——参数之间的相关性藏在矩阵的非对角元里，这是单参数公式 $\text{se} = 1/\sqrt{I_n}$ 的正确推广（先取逆、再取对角元；不是把各参数的 $I_n$ 分别取倒数）
**定理 9.28（多参数 Delta 方法）**：设 $T = g(\theta_1,\cdots,\theta_k)$，梯度 $\nabla g = \left(\frac{\partial g}{\partial\theta_1},\cdots,\frac{\partial g}{\partial\theta_k}\right)^T$ 在 $\theta$ 处非零。$\widehat{T} = g(\widehat{\theta})$ 满足

$$\frac{\widehat{T} - \tau}{\widehat{\text{se}}(\widehat{T})} \rightsquigarrow N(0,1), \qquad \widehat{\text{se}}(\widehat{T}) = \sqrt{(\nabla g)^T\, I_n^{-1}(\widehat{\theta})\, \nabla g} \qquad (9.20)$$

（式中的梯度在 $\hat\theta$ 处计算。单参数版本 $|g'|\,\widehat{\text{se}}$ 变成了二次型：每个参数的误差按各自"汇率"$\partial g/\partial\theta_j$ 折算，再考虑它们之间的相关。多变量 Delta 方法的一般形式见 [[统计学完全教程/第5章 收敛与极限/p14 第5章 收敛（下）中心极限定理与Delta方法.md#4.2 多变量 Delta 方法|p14 §4.2]]。）

**例 9.29（变异系数）**：$X_1,\cdots,X_n \sim N(\mu,\sigma^2)$，$T = g(\mu,\sigma) = \sigma/\mu$（课本把这题的 Fisher 信息矩阵留作习题 8）。推导：

> [!note]- 解答（自行推导，全链条可验证）
> 由 $\log f = -\log\sigma - \frac{(x-\mu)^2}{2\sigma^2} - \frac{1}{2}\log 2\pi$：
> $$I(\mu,\sigma) = \begin{pmatrix} 1/\sigma^2 & 0 \\ 0 & 2/\sigma^2 \end{pmatrix} \qquad\Longrightarrow\qquad I^{-1} = \begin{pmatrix} \sigma^2 & 0 \\ 0 & \sigma^2/2 \end{pmatrix}$$
> 梯度 $\nabla g = \left(-\dfrac{\sigma}{\mu^2},\ \dfrac{1}{\mu}\right)^T$，代入定理 9.28（多参数 Delta 用 $I_n^{-1} = I^{-1}/n$）：
> $$\text{se}(\widehat{\tau}) = \sqrt{\frac{1}{n}\left(\frac{\sigma^4}{\mu^4} + \frac{\sigma^2}{2\mu^2}\right)} = \frac{1}{\sqrt{n}}\sqrt{\tau^4 + \frac{\tau^2}{2}}, \qquad \tau = \frac{\sigma}{\mu}$$
> 标准误自己也是参数的函数——实操中代入 $\widehat{\mu},\widehat{\sigma}$。

## 9. 参数 Bootstrap

> [!info] 作业涉及
> 参数 Bootstrap 的重复模拟步骤在课件中未见专讲，但板块 5 有对应作业。

参数模型下，标准误与置信区间也可以用 Bootstrap 估计——唯一的改动是**抽样来源**：

| 方法 | 从哪里抽 |
| --- | --- |
| 非参数 Bootstrap（第 8 章，笔记未写） | 经验分布 $\widehat{F}_n$ |
| **参数 Bootstrap** | 模型密度 $f(x;\widehat{\theta}_n)$（$\widehat{\theta}_n$ 可取 MLE 或矩估计） |

直觉：手里有了拟合好的模型，就**假装它是真的**，从它生成一批"假数据"，把整套估计流程在假数据上重跑一遍，看估计量晃动多大——晃动多大，就是标准误的估计。重复 $B$ 次取标准差。

**例 9.30（续例 9.29）**：求 $\tau = \sigma/\mu$ 的 Bootstrap 标准误：模拟 $X_1^*,\cdots,X_n^* \sim N(\widehat{\mu},\widehat{\sigma}^2)$，算 $\widehat{\mu}^* = n^{-1}\sum X_i^*$、$\widehat{\sigma}^{2*} = n^{-1}\sum(X_i^* - \widehat{\mu}^*)^2$、$\widehat{\tau}^* = \widehat{\sigma}^*/\widehat{\mu}^*$；重复 $B$ 次得 $\widehat{\tau}_1^*,\cdots,\widehat{\tau}_B^*$，取标准误

$$\text{se}_{boot} = \sqrt{\frac{1}{B}\sum_{b=1}^B\left(\widehat{\tau}_b^* - \frac{1}{B}\sum_{b'}\widehat{\tau}_{b'}^*\right)^2}$$

**两种方法的分工**（课本原话归纳）：Bootstrap 比 Delta 方法**容易得多**（不用手算梯度与信息矩阵）；Delta 方法的优势是给出**闭式表达式**，便于看误差如何随参数变化。两者互补，不是替代。

## 10. 检验假设条件

> [!tip] 课件涉及
> 这里的通用模型检查思路可后看。Pearson 拟合优度检验在 Lecture 6_2 中有专门例题，不能一起略过。

既然整套推断建立在"数据来自参数模型"上，就该检查这个假设。两条路：

- **非正式**：看图。直方图明显双峰，正态假设就该存疑；
- **正式**：拟合优度检验（goodness-of-fit test），见课本 10.5 节（第 10 章，对应 18.650 p07–p09 与 CMU 讲义 L16 尾–L18）。

## 11. 例题

**例 1（Uniform(0,θ) 的 MLE 相合性，课本习题 4）**
$X_1,\cdots,X_n \sim \text{Unif}(0,\theta)$，MLE $\widehat{\theta} = X_{(n)} = \max\{X_1,\cdots,X_n\}$。证明 $\widehat{\theta}$ 相合。

> [!note]- 解答
> 对任意 $\varepsilon > 0$（取 $0 < \varepsilon < \theta$）：
> $$\mathbb{P}\left(\lvert\widehat{\theta} - \theta\rvert > \varepsilon\right) = \mathbb{P}(X_{(n)} < \theta - \varepsilon) = \mathbb{P}(X_1 < \theta-\varepsilon, \cdots, X_n < \theta-\varepsilon) = \left(\frac{\theta-\varepsilon}{\theta}\right)^n \to 0$$
> 第二个等号用独立性、第三个等号用 $\mathbb{P}(X_i < c) = c/\theta$。结论：依概率收敛，$\widehat{\theta}$ 相合。
>
> 注意这是 p16 例 9.12 的续篇：正则条件失效的模型里 MLE 仍可能相合（定理 9.13 只是充分条件），但收敛**速度**变了——$((\theta-\varepsilon)/\theta)^n$ 是指数速度，比通常的 $1/\sqrt{n}$ 快得多，$\sqrt{n}(\widehat{\theta}-\theta)$ 的极限分布退化，定理 9.18 的正态近似在这里不成立。

**考点**：[[#3. MLE 的相合性|相合性]]、[[统计学完全教程/第5章 收敛与极限/p13 第5章 收敛（上）收敛类型与大数定律.md#2.1 依概率收敛|依概率收敛]]

**例 2（MLE vs 矩估计的效率对决，课本习题 6）**
$X_1,\cdots,X_n \sim N(\theta,1)$。令 $Y_i = \mathbb{1}(X_i > 0)$，$\psi = \mathbb{P}(Y_1 = 1)$。(a) 求 $\psi$ 的 MLE $\widehat{\psi}$ 及其 Delta 方法标准误；(b) $\widehat{\psi} = \frac{1}{n}\sum Y_i$ 也是相合估计，求渐近相对效率 $\text{ARE}(\overline{\psi}, \widehat{\psi})$；(c) 若数据其实不正态，两者各收敛到什么？

> [!note]- 解答
> (a) $\psi = \mathbb{P}(X > 0) = \Phi(\theta)$，由同变性 $\widehat{\psi} = \Phi(\overline{X}_n)$。
>
> Delta 方法：$g(\theta) = \Phi(\theta)$，$g'(\theta) = \phi(\theta)$（标准正态密度），$I(\theta) = 1$，故 $\text{se}(\widehat{\psi}) = \phi(\theta)/\sqrt{n}$，估计为 $\phi(\overline{X}_n)/\sqrt{n}$。
>
> (b) $\overline{\psi} = \frac{1}{n}\sum Y_i$ 是 IID 均值，CLT 给 $\sqrt{n}(\overline{\psi} - \psi) \rightsquigarrow N(0, \psi(1-\psi))$，即 $u^2 = \psi(1-\psi)$；而 MLE 的 $t^2 = \phi(\theta)^2$。
>
> 于是
> $$\text{ARE}(\overline{\psi}, \widehat{\psi}) = \frac{\phi(\theta)^2}{\psi(1-\psi)}$$
> 在 $\theta = 0$ 处：$\psi = 1/2$，$\phi(0) = 1/\sqrt{2\pi}$，ARE $= \frac{1/(2\pi)}{1/4} = \frac{2}{\pi} \approx 0.64$——与中位数对 MLE 的效率比完全相同（$Y_i = \mathbb{1}(X_i>0)$ 恰是中位数的数据压缩版）。
>
> (c) 若 $X_i$ 的真实分布是 $F \ne N(\theta,1)$，则 $\widehat{\psi} = \Phi(\overline{X}_n)$ 收敛到 $\Phi(\mathbb{E}_F X)$，一般不等于真实的 $\mathbb{P}_F(X>0)$——**MLE 收敛到了错误的靶子**；而 $\overline{\psi}$ 由大数定律仍收敛到真实的 $\mathbb{P}_F(X>0)$。
>
> 模型错了，"渐近最优"的 MLE 可以输给笨办法：定理 9.23 的前提是模型正确。

**考点**：[[#6. 最优性与渐近相对效率|ARE]]、[[#7. Delta 方法|Delta 方法]]、[[#5. 渐近正态与置信区间|渐近正态]]

**例 3（两处理的比较，课本习题 7）**
$n_1$ 人接受处理 1，$n_2$ 人接受处理 2；有效人数 $X_1 \sim \text{Bin}(n_1,p_1)$、$X_2 \sim \text{Bin}(n_2,p_2)$（独立）。$\psi = p_1 - p_2$。(a) 求 MLE；(b) 求 Fisher 信息矩阵；(c) 用多参数 Delta 方法求 $\widehat{\psi}$ 的渐近标准误；(d) $n_1 = n_2 = 200$、$X_1 = 160$、$X_2 = 148$，给出 90% 置信区间。

> [!note]- 解答
> (a) 同变性 + 各自的 MLE：$\widehat{p}_1 = X_1/n_1$、$\widehat{p}_2 = X_2/n_2$，$\widehat{\psi} = \widehat{p}_1 - \widehat{p}_2$。
>
> (b) 两组独立，对数似然可加，Fisher 信息矩阵是对角的：
> $$I(p_1,p_2) = \begin{pmatrix} \dfrac{n_1}{p_1(1-p_1)} & 0 \\ 0 & \dfrac{n_2}{p_2(1-p_2)} \end{pmatrix} \qquad\Longrightarrow\qquad I^{-1} = \begin{pmatrix} \dfrac{p_1(1-p_1)}{n_1} & 0 \\ 0 & \dfrac{p_2(1-p_2)}{n_2} \end{pmatrix}$$
> (c) $\nabla g = (1, -1)^T$，代入定理 9.28：
> $$\text{se}(\widehat{\psi}) = \sqrt{\frac{p_1(1-p_1)}{n_1} + \frac{p_2(1-p_2)}{n_2}}$$
> (d) $\widehat{p}_1 = 0.8$、$\widehat{p}_2 = 0.74$、$\widehat{\psi} = 0.06$；
>
> $\text{se} = \sqrt{0.0008 + 0.000962} \approx 0.042$。
> $z_{0.05} = 1.645$，90% 区间
> $$0.06 \pm 1.645 \times 0.042 = 0.06 \pm 0.069 \approx (-0.01,\ 0.13)$$
> 区间包含 0——在这个置信水平下没有证据表明两种处理有效比例不同。

**考点**：[[#8. 多参数模型|Fisher 信息矩阵]]、[[#8. 多参数模型|多参数 Delta 方法]]、[[#5. 渐近正态与置信区间|渐近置信区间]]

**例 4（三种方法估同一个标准误，课本习题 9 的骨架）**
$X_1,\cdots,X_n \sim N(\mu,1)$，$T = e^\mu$。比较 Delta 方法、参数 Bootstrap、非参数 Bootstrap 三条路给 $\widehat{T} = e^{\overline{X}}$ 配标准误。

> [!note]- 解答
> - **Delta 方法**：$g'(\mu) = e^\mu$，$I(\mu) = 1$，$\text{se}(\widehat{T}) = e^\mu/\sqrt{n}$，代入 $\widehat{\mu}$ 得 $e^{\overline{X}}/\sqrt{n}$——闭式，一步出；
> - **参数 Bootstrap**：从 $N(\widehat{\mu},1)$ 抽 $B$ 组样本，每组算 $\widehat{T}^* = e^{\overline{X}^*}$，取标准差；
> - **非参数 Bootstrap**：从经验分布 $\widehat{F}_n$（即对原数据有放回重抽）做同样的事。
> 三者在大样本下应给出接近的答案；课本这题还要求把 Bootstrap 直方图与真实抽样分布（模拟获得）叠着比——教材的结论方向是 Bootstrap 直方图通常比单一的正态近似更贴近真实分布，代价是计算量。

**考点**：[[#7. Delta 方法|Delta 方法]]、[[#9. 参数 Bootstrap|参数 Bootstrap]]、[[统计学完全教程/第9章 参数推断/p16 第9章 参数推断（一）矩估计与极大似然.md#5.2 同变性|同变性]]

## 12. 本节重点

> **本节重点**：
> - 相合性证明的主线：最大化 $\ell_n$ ⟺ 最大化平均版 $M_n$，LLN 把 $M_n$ 压到 $-D(\theta_*,\theta)$（硬币例：$D(0.7,0.5)\approx 0.082$，真值处最深），可识别性保证最大点唯一，一致收敛堵住"窄缝溜走"；正则条件失效（支撑依赖参数、参数在边界上）时不相合。
> - 得分函数 = 对数似然斜率，期望为 0（归一化求导；硬币例 $s = X/\theta - (1-X)/(1-\theta)$）；Fisher 信息 = 得分的方差 = $-\mathbb{E}(\ell'')$（硬币例 $1/(\theta(1-\theta))$），衡量数据暴露参数的能力；$I_n = nI$。
> - 渐近正态的证明 = 分子 CLT + 分母 LLN + Slutsky；由此得 $\widehat{\theta} \pm z_{\alpha/2}\widehat{\text{se}}$，$\widehat{\text{se}} = 1/\sqrt{nI(\widehat{\theta})}$（硬币例：$0.7\pm1.96(0.145)\approx[0.416,0.984]$）。
> - 正则条件下，MLE 在相应的正则估计量范围内达到渐近方差下界。比较有限样本无偏估计量时，另用 §6.1 的 CRLB。
> - 关注参数 $T = g(\theta)$：同变性给点估计，Delta 方法给标准误 $\lvert g'(\widehat{\theta})\rvert\,\widehat{\text{se}}$（硬币 logit 例：$0.847\pm1.96(0.690)$，拉回概率刻度是 $[0.376,0.900]$）；多参数版本 $I_n^{-1}$ 整矩阵进公式。
> - （选读）参数 Bootstrap 从 $f(x;\widehat{\theta})$ 抽样（非参数版从 $\widehat{F}_n$ 抽）；Bootstrap 易算、Delta 有闭式，互补使用。
> - **常见坑**：忘给 ARE 写前提（模型正确）；多参数时只取 $I_n^{-1}$ 对角元而忽略协方差；对正则条件失效的模型（Uniform、边界参数）硬套定理 9.18 的正态近似。

---
