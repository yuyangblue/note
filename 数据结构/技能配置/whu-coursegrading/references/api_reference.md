# CourseGrading 8.2.0 站内页面参考

入口 http://115.156.107.145/ 。以下路径来自用户说明与本机参考资料，用于辨认登录后可见的链接。以当前页面为准，不推测编号。

| 页面 | 识别方式 |
| --- | --- |
| 主页 | /indexcs/simple.jsp 或 /main.jsp |
| 课程切换 | /includes/redirect.jsp 的课程标签 |
| 作业概览 | /assignment/index.jsp，核对 courseID 和 assignID |
| 题目详情 | /assignment/problemContent.jsp，核对 problemID，openAILeftFrame 可能在左侧框架内打开题目 |
| 单选分页 | /assignment/singleOptionList.jsp，proNum 对应题号，其他题型按可见标签打开 |
| 编程评判 | /assignment/judgeDetailsRedirect.jsp，核对作业和题目 |
| 源文件 | /downloadFile，使用页面当前生成的下载链接，不保存或转发链接参数 |

页面空白时先确认框架加载和课程选择，再从主页重新进入。直接打开深层链接可能缺少站内来源（Referer）。HTTP 200 也可能是登录页。若仍无内容，区分会话失效、作业未开放和页面加载失败，无法确认时如实说明。
