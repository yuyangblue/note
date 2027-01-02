# 12 实验三 MNIST 手写数字识别

[[00 深度学习目录|目录]] · [[11 正则化与泛化]] · [[13 卷积网络与空间特征]]

**怎样完成一次可复现的分类训练？**

沿用课堂的全连接模型。输入是一批单通道图片，先展平成 $B\times784$，经 500 个隐藏单元得到 $B\times10$ 的 logits。训练时比较真实标签和输出分布，评价时才取最大分数对应的类别。

## 先划分，再训练

下面的脚本使用 PyTorch 和 torchvision，首次运行需要下载 MNIST。训练集留出 5000 张作验证，测试集只在恢复最佳权重后使用。数据加载采用单进程，方便在 Windows 上直接调试。

```python
import copy
import torch
from torch import nn
from torch.utils.data import DataLoader, random_split
from torchvision.datasets import MNIST
from torchvision import transforms

torch.manual_seed(7)
device = 'cuda' if torch.cuda.is_available() else 'cpu'
transform = transforms.Compose([transforms.ToTensor(),
                                transforms.Normalize((.1307,), (.3081,))])
data = MNIST('data', train=True, transform=transform, download=True)
train, val = random_split(data, [55000, 5000],
                          generator=torch.Generator().manual_seed(7))
test = MNIST('data', train=False, transform=transform, download=True)
train_dl = DataLoader(train, batch_size=100, shuffle=True)
val_dl = DataLoader(val, batch_size=256)
test_dl = DataLoader(test, batch_size=256)
model = nn.Sequential(nn.Flatten(), nn.Linear(784, 500), nn.ReLU(),
                      nn.Linear(500, 10)).to(device)
opt = torch.optim.Adam(model.parameters(), lr=.001)
schedule = torch.optim.lr_scheduler.StepLR(opt, step_size=3, gamma=.5)
criterion = nn.CrossEntropyLoss()

def epoch(loader, training):
    model.train(training)
    total, correct, count = 0., 0, 0
    with torch.set_grad_enabled(training):
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            if training:
                opt.zero_grad(set_to_none=True)
            logits = model(x)
            loss = criterion(logits, y)
            if training:
                loss.backward()
                opt.step()
            total += loss.item()*len(y)
            correct += (logits.argmax(1) == y).sum().item()
            count += len(y)
    return total/count, correct/count

best = float('inf')
for i in range(10):
    train_loss, train_acc = epoch(train_dl, True)
    val_loss, val_acc = epoch(val_dl, False)
    print(i+1, train_loss, train_acc, val_loss, val_acc)
    if val_loss < best:
        best = val_loss
        state = copy.deepcopy(model.state_dict())
    schedule.step()
model.load_state_dict(state)
print('test', epoch(test_dl, False))
```

## 读懂一次迭代

1. ToTensor 将字节像素缩放到 $[0,1]$，Normalize 再按给定均值与标准差变换。输出里出现负数是正常现象。
2. 训练和验证共用同一个前向过程。model.train(False) 调整 Dropout 等层的行为，关闭梯度记录则减少内存占用。
3. 每个批次的交叉熵是均值，累加前乘批次大小，最后除以样本总数，避免末批样本被过度加权。
4. 可以在循环前创建 TensorBoard 的 SummaryWriter，在每轮结束时记录两组 loss、accuracy 和当前学习率，训练结束关闭 writer。

## 找出错得最有把握的样本

接着上面的脚本，在验证集上运行。先看图片本身是否含糊，再考虑调整模型。测试结果留作最终报告。

```python
model.eval()
with torch.no_grad():
    x, y = next(iter(val_dl))
    conf, pred = model(x.to(device)).softmax(1).cpu().max(1)
    wrong = (pred != y).nonzero(as_tuple=True)[0]
    for i in wrong[conf[wrong].argsort(descending=True)[:5]]:
        print(int(i), int(y[i]), int(pred[i]), float(conf[i]))
```

记录至少三组容易混淆的数字。下一章保持划分不变，用卷积网络替换全连接网络，对照参数量、验证准确率和错误样本。

---

[[00 深度学习目录|目录]] · [[11 正则化与泛化]] · [[13 卷积网络与空间特征]]
