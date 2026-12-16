# CM+Opt 优化手写笔记逐页转录

> 依据 CM+Opt_优化.pdf 的 19 页手写内容，按页保留原编号、例子和批注。公式统一为 LaTeX，省略涂改，明显笔误按上下文校正。图像直接从原页裁出。

## 第 1 页　优化的数学基础与建模

优化问题有三个要素。一组可以选择的对象叫优化变量，一个评价标准叫目标函数，必须满足的限制叫约束条件。前两项构成无约束优化的基本形式，加上限制得到约束优化。

变量 $x\in\Omega$，目标 $x\mapsto f_0(x)$。约束有线性、非线性之分，也有等式、不等式之分。标准形式为

$$
\begin{aligned}
\min_x\quad &f_0(x)\\
\text{s.t.}\quad &f_i(x)\le0,\quad i=1,\ldots,m,\\
&h_i(x)=0,\quad i=1,\ldots,p.
\end{aligned}
$$

例如 $x_1+x_2\ge3$ 写成 $3-x_1-x_2\le0$。$m\le f_i(x)\le M$ 拆成 $f_i(x)-M\le0$ 与 $m-f_i(x)\le0$。

**1.1 优化建模。** 明确实际问题的目标并给出数学表达，收集数据，选择合适的模型，通过验证检验模型的有效性和合理性。

**① 目标函数设计。** 最小二乘为 $\min_{x\in\mathbb R^n}\sum_{i=1}^m(b_i-\phi_i(x))^2$。例如 $\phi_i(x)=x_1\varphi_1(y_i)+x_2\varphi_2(y_i)+\cdots$ 对参数线性，换成 $x_1^2\varphi_1(y_i)+\log x_2\,\varphi_2(y_i)+\cdots$ 则为非线性。

## 第 2 页　损失、正则化和似然

还可最小化 $\sum_i|b_i-\phi_i(x)|$ 或 $\max_i|b_i-\phi_i(x)|$。一般地用损失 $\rho(b_i-\phi_i(x))$ 衡量偏差。

加正则项可使解具备先验性质或克服病态。以平方损失 $L(x)=\sum_i(b_i-\phi_i(x))^2$ 记：

- $L(x)+\mu\|x\|_2^2$，$\mu$ 为给定参数。
- $L(x)+\mu\|x\|_0$，$\|x\|_0$ 表示非零分量个数。为便于求解，考虑 $L(x)+\mu\|x\|_1$。
- $x$ 本身未必稀疏，可以要求某个变换 $W:\mathbb R^n\to\mathbb R^p$ 下稀疏，惩罚 $\|W(x)\|_0$ 或 $\|W(x)\|_1$。

![稀疏惩罚的等值线，手写稿第 2 页](../../最优化/figures/opt-02-sparse-balls.png)

基于最大似然估计，$L(x)=\prod_{i=1}^n p(a_i;x)$，最大化 $L$ 可改为最大化 $\ell(x)=\ln L(x)=\sum_i\ln p(a_i;x)$。其他设计可以基于实际目标、经验或变分。

**② 约束设计。** 等价变换可拆分目标。$\min_x f(Ax+b)$ 改写为 $\min_{x,y} f(y)$，约束 $y=Ax+b$。

## 第 3 页　约束变换、确界和导数

$\min_x f(x)+g(x)$ 改写为 $\min_{x,y}f(x)+g(y)$，约束 $x=y$。将 $c(x)\le0$ 拆成 $c(x)+y=0,\ y\ge0$。

松弛可将 $x\in\{0,1\}$ 放宽为 $x\in[0,1]$。另记混合约束 $x\in\{0\}\cup[g_0,+\infty)$。圆周约束 $x_1^2+x_2^2=1$ 的例子，在平面内先试一步，再拉回圆周。

![圆周外试探与投影，手写稿第 3 页](../../最优化/figures/opt-03-circle-projection.png)

**1.2 优化中的数学概念。** $\Omega=(0,1]$，$f_0(x)=x$，下确界是 $0$，没有最小值。$\sup C$ 是所有上界的最小值，$\inf C$ 是所有下界的最大值。

$$
\partial_i f(x)=\lim_{t\to0}\frac{f(x+te_i)-f(x)}t,\quad
\nabla f(x)=(\partial_1 f,\ldots,\partial_n f)^T,\quad
\nabla^2 f(x)=(\partial_i\partial_j f)_{i,j=1}^n.
$$

## 第 4 页　方向导数、线性规划与 Chebyshev 逼近

$D_df(x)=\lim_{t\to0}[f(x+td)-f(x)]/t=\nabla f(x)^Td$（可微时）。在最优点沿可行方向不能有负的一阶变化率。

$\operatorname{Null}(A)=\{x:Ax=0\}$，$\operatorname{Range}(A)=\{Ax:x\in\mathbb R^n\}$。秩等于像空间维数。$S^\perp=\{x:x^Ty=0,\ \forall y\in S\}$，子空间满足 $\dim S+\dim S^\perp=n$，$\operatorname{Null}(A)=\operatorname{Range}(A^T)^\perp$。

**1.3 几个优化例子。** 本金 10 元，可乐和冰棍的进价分别为 2、3 元，转卖分别赚 1、3 元。数量为 $x,y$，故 $\max(x+3y)$，约束 $2x+3y\le10$，$x,y$ 为非负整数。

![进货预算与等利润线，手写稿第 4 页](../../最优化/figures/opt-04-profit-lines.png)

Chebyshev 逼近求 $\min_x\max_i|b_i-\phi_i(x)|$。引入辅助变量 $t$，利用上界的最小值，得到 $\min_{x,t}t$，其中 $t\ge|b_i-\phi_i(x)|$ 对每个 $i$ 成立。

## 第 5 页　线性回归的高斯假设

上页约束拆为 $-\phi_i(x)-t+b_i\le0$ 和 $\phi_i(x)-t-b_i\le0$。

回归模型为 $b=f(a,x)+\varepsilon$，$x$ 是参数，$a$ 是特征，$b$ 为观测量，$\varepsilon$ 为误差或噪声。在线性模型 $b=Ax+\varepsilon$ 下，若各误差独立同分布为 $N(0,\sigma^2)$，则

$$
p(b_i\mid a_i,x)=\frac{1}{\sqrt{2\pi\sigma^2}}
\exp\left(-\frac{(b_i-a_i^Tx)^2}{2\sigma^2}\right).
$$

相乘取对数，$\ell(x)=-\frac n2\ln(2\pi\sigma^2)-\sum_{i=1}^n(b_i-a_i^Tx)^2/(2\sigma^2)$。蓝注将第一项标为常数，第二项对应最大化负平方和，故可求 $\min_x\frac12\|Ax-b\|_2^2$。

LASSO 问题为 $\min_x\frac12\|Ax-b\|_2^2+\mu\|x\|_1$。

## 第 6 页　稀疏约束与逻辑回归

LASSO 的两种约束写法为

$$
\min_{\|x\|_1\le\sigma}\tfrac12\|Ax-b\|_2^2,\qquad
\min_{\|Ax-b\|_2\le\gamma}\|x\|_1.
$$

两种写法都在控制误差与正则项的大小。〔校注〕等价性需匹配参数。

若 $F$ 每行在相邻两列放 $1,-1$，则 $\frac12\|Ax-b\|_2^2+\mu\|Fx\|_1=\frac12\|Ax-b\|_2^2+\mu\sum_{i=1}^{n-1}|x_i-x_{i+1}|$。

二分类标签 $b_i\in\{-1,1\}$，记 $\theta(z)=1/(1+\exp(-z))$。有 $p(1\mid a_i,x)=\theta(a_i^Tx)$，$p(-1\mid a_i,x)=\theta(-a_i^Tx)$。独立样本的条件似然为 $\prod_i\theta(b_i a_i^Tx)$，最大化似然转成

$$
\min_x\sum_i\ln(1+\exp(-b_i a_i^Tx)).
$$

还可用期望写为 $\min_x\mathbb E[\ln(1+\exp(-b\,a^Tx))]$。

## 第 7 页　最优性条件

**1.4 最优性条件。** 先问最小值是否存在，再问最小值点具有哪些性质。若所有 $x\in\Omega$ 都有 $f_0(x^*)\le f_0(x)$，则 $x^*$ 全局最优。若只要求对某个 $R>0$ 及所有 $x\in\Omega\cap B(x^*,R)$ 成立，则局部最优。

内点满足某个 $B(x,\varepsilon)\subset C$。内点全体为 $\operatorname{int} C$。$C=\operatorname{int} C$ 为开集，补集开则 $C$ 闭。在有限维欧氏空间，有界闭集为紧集。连续函数在非空紧集上取得最大值和最小值。

一维内点极小的必要条件为 $f'(x^*)=0,\ f''(x^*)\ge0$（相应导数存在时）。$f'=0,\ f''>0$ 充分。

多维可微时，对任意可行方向 $v$，$v^T\nabla f_0(x^*)\ge0$。可行指充分小的正 $\varepsilon$ 满足 $x^*+\varepsilon v\in\Omega$。红注取相反的两个方向，内点可得 $\nabla f_0(x^*)=0$。

〔校注〕页末二阶必要条件 $v^T\nabla^2 f_0(x^*)v\ge0$ 对可行直线方向还要求一阶项为零。

## 第 8 页　二阶充分条件、仿射集与凸包

若 $x^*$ 为内点，则各方向可行，二阶必要条件给出 $\nabla^2 f_0(x^*)\succeq0$。对称矩阵半正定等价于特征值均非负，正定等价于均为正。若 $f_0$ 二阶连续可微，$\nabla f_0(x^*)=0$ 且 Hessian 正定，则为严格局部极小点。红笔以 $|x|$ 和端点示意不可微或受限时的例外。

**1.5 凸集与凸函数。** 在凸集上最小化凸函数，局部最优也是全局最优。

非空仿射集包含过任意两点的整条直线，等价于对系数和为 $1$ 的仿射组合封闭，亦可写作 $x_0+V$，$V$ 为线性子空间。凸集只要求两点间的线段在集合中。凸组合 $\sum_i\theta_i x_i$ 满足 $\theta_i\ge0,\ \sum_i\theta_i=1$。所有有限凸组合组成 $\operatorname{conv} C$，即包含 $C$ 的最小凸集。

![三点及月牙形集合的凸包，手写稿第 8 页](../../最优化/figures/opt-08-convex-hull.png)

## 第 9 页　锥、常见凸集与分离

锥对非负数乘封闭。凸锥对非负线性组合封闭。锥包为 $\{\sum_i\theta_i x_i:x_i\in C,\theta_i\ge0\}$，是包含 $C$ 的最小凸锥。

超平面 $\{x:a^Tx=b\}$，$a\ne0$。半空间 $\{x:a^Tx\le b\}$。球 $\{x:\|x-x_c\|_2\le r\}=\{x_c+ru:\|u\|_2\le1\}$。椭球 $\{x:(x-x_c)^TP^{-1}(x-x_c)\le1\}=\{x_c+P^{1/2}u:\|u\|_2\le1\}$，$P=P^T\succ0$。

凸集的交仍凸。仿射映射 $x\mapsto Ax+b$ 下凸集的像和原像均凸。

两个非空不相交凸集 $C,D$ 可由超平面分离。存在 $a\ne0,b$，使 $a^Tx\le b$ 对 $x\in C$ 成立，$a^Tx\ge b$ 对 $x\in D$ 成立。

![分离超平面与非凸反例，手写稿第 9 页](../../最优化/figures/opt-09-separation.png)

## 第 10 页　支撑、凸函数与凸优化

若 $x_0$ 为凸集 $C$ 的边界点，存在 $a\ne0$ 使所有 $x\in C$ 满足 $a^Tx\le a^Tx_0$，则 $a^Tx=a^Tx_0$ 是支撑超平面。线性目标的最优等值面给出一个例子。

凸函数在凸定义域上满足 $f(\theta x+(1-\theta)y)\le\theta f(x)+(1-\theta)f(y)$，$0\le\theta\le1$。

![凸函数图像与弦，手写稿第 10 页](../../最优化/figures/opt-10-convex-chord.png)

零阶判别可限制到任意直线 $g(t)=f(x+tv)$。一阶判别为 $f(y)\ge f(x)+\nabla f(x)^T(y-x)$，二阶判别为 $\nabla^2 f(x)\succeq0$。仿射函数既凸又凹。二次函数 $\frac12x^TPx+q^Tx+r$ 在对称 $P\succeq0$ 时凸。

保凸运算包括非负加权和、复合仿射变换、逐点最大值和上确界。Jensen 不等式为 $f(\sum_i\theta_i x_i)\le\sum_i\theta_i f(x_i)$，概率形式 $f(\mathbb EX)\le\mathbb E f(X)$。

**1.6 凸优化问题。** 目标 $f_0$ 和不等式左端 $f_i$ 都凸，等式约束为 $a_i^Tx-b_i=0$。等式 $h=0$ 可拆为 $h\le0,-h\le0$，二者同时凸要求 $h$ 仿射。

## 第 11 页　无约束优化与下降法

定理：凸优化问题的任意局部最优解也是全局最优解。

**2 无约束优化。** 例 $f(x)=\frac12\|Ax-b\|_2^2$。**2.1 下降法。** 假设 $f$ 凸，梯度与 Hessian 可计算，最优解存在且 $p^*=f(x^*)$。构造目标值下降的序列。两个问题是如何产生下一点，以及何时停止。

选方向 $\Delta x^{(k)}$，再选步长 $t^{(k)}>0$，令 $x^{(k+1)}=x^{(k)}+t^{(k)}\Delta x^{(k)}$。沿线 $g(t)=f(x+t\Delta x)$，$g'(0)=\nabla f(x)^T\Delta x<0$ 给出下降方向。梯度非零时，取 $-\nabla f(x)$ 得 $-\|\nabla f(x)\|_2^2<0$。梯度为零则各方向的一阶导数为零。

精确线搜索求 $\arg\min_{t>0}f(x+t\Delta x)$。回溯先试 $t_0=1$，若 $f(x+t\Delta x)>f(x)+\alpha t\nabla f(x)^T\Delta x$ 则 $t\leftarrow\beta t$，否则接受。

## 第 12 页　Armijo 与不同范数的最速下降

红注：Armijo 条件要求充分下降，$\alpha$ 控制下降要求，$\beta$ 控制步长缩减程度。

![Armijo 充分下降条件，手写稿第 12 页](../../最优化/figures/opt-12-armijo.png)

**2.2 梯度下降法。** $\Delta x=-\nabla f(x)$。例 $f(x)=\frac12(x_1^2+\lambda x_2^2)$，$\nabla f=(x_1,\lambda x_2)^T$。比较 $\lambda=1$ 与 $\lambda$ 很大时的等高线。

![圆形与狭长椭圆上的梯度步，手写稿第 12 页](../../最优化/figures/opt-12-gradient-contours.png)

精确线搜索时，非最优点有 $f(x^{(k+1)})/f(x^{(k)})\le[(\lambda-1)/(\lambda+1)]^2$。

推广为 $\min_{\|v\|=1}\nabla f(x)^Tv$。记 $g=\nabla f(x)\ne0$，二范数下由 Cauchy–Schwarz 得 $v=-g/\|g\|_2$。一范数下取 $v=-\operatorname{sign}(g_i)e_i$，其中 $i\in\arg\max_j|g_j|$。

## 第 13 页　最速方向与强凸性

一范数证明：$|g^Tv|\le\sum_i|g_i||v_i|\le\max_i|g_i|$。一般由 Hölder 不等式 $|g^Tv|\le\|g\|_p\|v\|_q$，$1/p+1/q=1$。若 $\|v\|_P=\sqrt{v^TPv}$，$P\succ0$，可选方向 $-P^{-1}g$，长度由步长吸收。

**下降法理论。** 泰勒展开依次用常数、切线、抛物线近似。令 $d=y-x$，则 $f(y)=f(x)+\nabla f(x)^Td+\frac12d^T\nabla^2 f(z)d$，$z=x+td,\ 0<t<1$。

Hessian 半正定给出切平面下界。若 $\nabla^2 f\succeq mI,\ m>0$，得到强凸下界 $f(y)\ge f(x)+g^Td+\frac m2\|d\|_2^2$。对右侧求最小值得 $p^*\ge f(x)-\|g\|_2^2/(2m)$，故 $\|g\|_2\le\sqrt{2m\varepsilon}$ 可保证目标差至多 $\varepsilon$。

下水平集 $S=\{y:f(y)\le f(x^{(0)})\}$ 包含全部下降迭代点。

![下水平集，手写稿第 13 页](../../最优化/figures/opt-13-sublevel.png)

## 第 14 页　下水平集、条件数与收敛速度

令 $x_0=x^{(0)}$，$g_0=\nabla f(x_0)$。强凸下界与 $f(y)\le f(x_0)$ 合并，配方得

$$
\|y-x_0+g_0/m\|_2^2\le\|g_0/m\|_2^2.
$$

所以 $S$ 有界。蓝注：连续函数在非空有界闭集上取到最值。若 $\nabla^2 f\preceq MI$，由二次上界得到 $p^*\le f(x)-\|\nabla f(x)\|_2^2/(2M)$。〔校注〕需要上界适用于试探步所在的线段。

记 $\kappa=M/m$。前述二次例若 $\lambda\ge1$，则 $m=1,M=\lambda$，若 $0<\lambda\le1$ 则 $m=\lambda,M=1$。对称正定二次型 $P$ 的两界是最小、最大特征值。

精确线搜索梯度下降满足 $e_{n+1}\le(1-m/M)e_n$，其中 $e_n=f(x^{(n)})-p^*$。因此 $e_N\le e^{-N/\kappa}e_0$，取 $N\ge\kappa\ln(e_0/\varepsilon)$ 足够。

## 第 15 页　梯度下降步数与 Newton 步

$\lambda=10$ 时 $\kappa=10$，缩减因子上界 $0.9$。若 $e_0=100,\varepsilon=10^{-6}$，可取 $N\ge10\ln(10^8)$。

**2.3 牛顿法。** 对 $f(x)=\frac12x^TQx,\ Q\succ0$，取 $P=Q$ 得 $-Q^{-1}\nabla f(x)=-x$，一步到达原点。一般函数取 $Q=\nabla^2f(x)$，利用曲率修改梯度方向。

蓝注：局部模型 $\widehat f(x+v)=f(x)+g^Tv+\frac12v^THv$，其中 $H=\nabla^2f(x)$。$H\succ0$ 时模型最小点满足 $Hv=-g$。若 $g\ne0$，则 $g^Tv=-g^TH^{-1}g<0$。

算法依次计算 Newton 步、方向导数 $\Delta=g^Tv$，若 $|\Delta|<\varepsilon$ 则停止，否则回溯选步长并更新 $x\leftarrow x+tv$。

## 第 16 页　阻尼 Newton、收敛性与修正动机

解 $g(x)=0$ 的 Newton 公式为 $x_{k+1}=x_k-g(x_k)/g'(x_k)$。取 $g=f'$ 得一维优化公式。多维取 $g=\nabla f$。回溯得到阻尼 Newton 法，步长取 $1$ 对应标准 Newton。

例 $f(x)=x-\ln x$，$x>0$，$f'=1-1/x,\ f''=1/x^2>0$，唯一极小点 $1$。标准迭代 $x_{k+1}=2x_k-x_k^2$，阻尼迭代 $x_{k+1}=x_k+t_k(x_k-x_k^2)$，$0<t_k\le1$。

若 $e_{k+1}/e_k^2\to C>0$，令 $L_k=\ln e_k$，得 $L_{k+1}\approx\ln C+2L_k$。局部收敛时 $-\ln e_k$ 约按 $2^k$ 增长，$\ln(-\ln e_k)$ 与 $k$ 近似线性。

**2.4 牛顿法的扩充。** Hessian 可能不正定。Newton 步由线性方程组 $H_k\Delta x^{(k)}=-g_k$ 给出。蓝注强调这一步仅用于当前更新，线性系统可考虑近似求解。

![非凸曲线上的曲率，手写稿第 16 页](../../最优化/figures/opt-16-newton-curvature.png)

## 第 17 页　修正 Newton 与拟 Newton

以 $B_k\Delta x^{(k)}=-g_k$ 代替原方程，修正 Newton 取 $B_k=H_k+\tau_k I$，再配合 Armijo 回溯。$\tau_k$ 很小时接近 Newton 步（$H_k$ 可逆），很大时方向近似 $-g_k/\tau_k$。

用 Cholesky 试探。给定 $\beta=10^{-3},\sigma=2$，令 $a=\min_i(H_k)_{ii}$。若 $a>0$，取 $\tau_0=0$，否则取 $\tau_0=-a+\beta$。尝试分解 $H_k+\tau_j I$，成功即返回，失败令 $\tau_{j+1}=\max\{\sigma\tau_j,\beta\}$ 再试。

拟 Newton 用梯度估计曲率。记 $s_k=x^{(k+1)}-x^{(k)}$，$y_k=\nabla f(x^{(k+1)})-\nabla f(x^{(k)})$。由 $y_k\approx\nabla^2 f(x^{(k)})s_k$，要求更新矩阵满足 $B_{k+1}s_k=y_k$。

## 第 18 页　BFGS 与逆矩阵更新

取对称秩二修正 $B_{k+1}=B_k+auu^T+bvv^T$，使 $a(u^Ts_k)u=y_k$，$b(v^Ts_k)v=-B_ks_k$。取 $u=y_k,v=B_ks_k$ 得

$$
B_{k+1}=B_k+\frac{y_ky_k^T}{y_k^Ts_k}
-\frac{B_ks_ks_k^TB_k}{s_k^TB_ks_k}.
$$

Sherman–Morrison–Woodbury 公式为 $(B+UV^T)^{-1}=B^{-1}-B^{-1}U(I+V^TB^{-1}U)^{-1}V^TB^{-1}$。令 $H_k=B_k^{-1}$（此页 $H_k$ 表示逆近似），$\rho_k=1/(s_k^Ty_k)$，得到

$$
H_{k+1}=(I-\rho_ks_ky_k^T)H_k(I-\rho_ky_ks_k^T)+\rho_ks_ks_k^T.
$$

下一步用 $-H_{k+1}\nabla f(x^{(k+1)})$。页末列出 L-BFGS，即有限内存 BFGS。

## 第 19 页　信赖域算法

**2.5 信赖域。** 把 $\min_x f(x)$ 平移成 $\min_s f(x^{(k)}+s)$，再用 $m_k(s)=f(x^{(k)})+g_k^Ts+\frac12s^T\nabla^2 f(x^{(k)})s$ 近似。蓝注：二次模型只在局部有效。

![二次模型的局部有效范围，手写稿第 19 页](../../最优化/figures/opt-19-local-model.png)

给定 $\Delta_k>0$，在 $\|s\|_2\le\Delta_k$ 内最小化模型。Hessian 正定且 Newton 步在球内时可取该步。否则需要解受限子问题。

$$
\rho_k=\frac{f(x^{(k)})-f(x^{(k)}+s)}{m_k(0)-m_k(s)}.
$$

当预测下降为正时，若比值很小则缩小半径，接近 $1$ 表示预测较准，下降充分且步子触边时可扩大半径。

例 $f(x)=x^4-x^2$，从 $x_k=0$ 出发，$f'=0,f''=-2$，故 $m_k(s)=-s^2$。半径为 $2$ 时取 $s=2$，$f(2)=12$，$\rho=-3$，拒绝。半径为 $1/2$ 时取 $s=1/2$，$f(1/2)=-3/16$，$\rho=3/4$，可接受。
