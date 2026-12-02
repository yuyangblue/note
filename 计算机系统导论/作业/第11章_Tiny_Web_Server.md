# 第 11 章 Tiny Web Server

## 11.6

A. 修改Tiny使得它会原样返回每个请求行和请求报头。

> [!note]- 答案
>
> ```c
>     strcpy(reqline, buf);
>     sprintf(buf, "HTTP/1.0 200 OK\r\n");
>     Rio_writen(fd, buf, strlen(buf));
>     sprintf(buf, "Server: Tiny Web Server\r\n");
>     Rio_writen(fd, buf, strlen(buf));
>     sprintf(buf, "Content-type: text/plain\r\n\r\n");
>     Rio_writen(fd, buf, strlen(buf));
>     Rio_writen(fd, reqline, strlen(reqline));
>     read_requesthdrs(&rio, fd);
> ```
>
> ```c
> int read_requesthdrs(rio_t *rp, int fd, char *content_type, size_t ctype_size)
> {
>     char buf[MAXLINE];
>     int content_length = 0;
>     content_type[0] = '\0';
>     Rio_readlineb(rp, buf, MAXLINE);
>     printf("%s", buf);
>     while(strcmp(buf, "\r\n")) {
>     if (!strncasecmp(buf, "Content-length:", 15))
>         content_length = atoi(buf + 15);
>     else if (!strncasecmp(buf, "Content-type:", 13)) {
>         char *v = buf + 13;
>         while (*v == ' ' || *v == '\t')
>         v++;
>         strncpy(content_type, v, ctype_size - 1);
>         content_type[ctype_size - 1] = '\0';
>         content_type[strcspn(content_type, "\r\n")] = '\0';
>     }
>     Rio_readlineb(rp, buf, MAXLINE);
>     printf("%s", buf);
>     }
>     return content_length;
> }
> ```

B. 使用你喜欢的浏览器向Tiny发送一个对静态内容的请求。把Tiny的输出记录到一个文件中。

> [!note]- 答案
>
> 客户端1：http://localhost:18080/home.html
>
> 服务端1：
>
> ```
> Accepted connection from (localhost, 60002)
> GET /home.html HTTP/1.1
> Host: localhost:18080
> Connection: keep-alive
> sec-ch-ua: "Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"
> sec-ch-ua-mobile: ?0
> sec-ch-ua-platform: "Windows"
> Upgrade-Insecure-Requests: 1
> User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36
> Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7
> Sec-Fetch-Site: none
> Sec-Fetch-Mode: navigate
> Sec-Fetch-User: ?1
> Sec-Fetch-Dest: document
> Accept-Encoding: gzip, deflate, br, zstd
> Accept-Language: zh-CN,zh;q=0.9
>
> Accepted connection from (localhost, 60004)
> GET /godzilla.gif HTTP/1.1
> Host: localhost:18080
> Connection: keep-alive
> sec-ch-ua-platform: "Windows"
> User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36
> sec-ch-ua: "Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"
> sec-ch-ua-mobile: ?0
> Accept: image/jxl,image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8
> Sec-Fetch-Site: same-origin
> Sec-Fetch-Mode: no-cors
> Sec-Fetch-Dest: image
> Referer: http://localhost:18080/home.html
> Accept-Encoding: gzip, deflate, br, zstd
> Accept-Language: zh-CN,zh;q=0.9
>
> Accepted connection from (localhost, 60032)
> GET /favicon.ico HTTP/1.1
> Host: localhost:18080
> Connection: keep-alive
> sec-ch-ua-platform: "Windows"
> User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36
> sec-ch-ua: "Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"
> sec-ch-ua-mobile: ?0
> Accept: image/jxl,image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8
> Sec-Fetch-Site: same-origin
> Sec-Fetch-Mode: no-cors
> Sec-Fetch-Dest: image
> Referer: http://localhost:18080/home.html
> Accept-Encoding: gzip, deflate, br, zstd
> Accept-Language: zh-CN,zh;q=0.9
> ```
>
> 客户端2：http://localhost:18080/tiny.c
>
> 服务端2：
>
> ```
>
> Accepted connection from (localhost, 45758)
> GET /tiny.c HTTP/1.1
> Host: localhost:18080
> Connection: keep-alive
> sec-ch-ua: "Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"
> sec-ch-ua-mobile: ?0
> sec-ch-ua-platform: "Windows"
> Upgrade-Insecure-Requests: 1
> User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36
> Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7
> Sec-Fetch-Site: none
> Sec-Fetch-Mode: navigate
> Sec-Fetch-User: ?1
> Sec-Fetch-Dest: document
> Accept-Encoding: gzip, deflate, br, zstd
> Accept-Language: zh-CN,zh;q=0.9
> ```
>
> 客户端3：http://localhost:18080/nope.txt
>
> 服务端3：
>
> ```
> Accepted connection from (localhost, 46778)
> GET /nope.txt HTTP/1.1
> Host: localhost:18080
> Connection: keep-alive
> sec-ch-ua: "Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"
> sec-ch-ua-mobile: ?0
> sec-ch-ua-platform: "Windows"
> Upgrade-Insecure-Requests: 1
> User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36
> Accept: text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7
> Sec-Fetch-Site: none
> Sec-Fetch-Mode: navigate
> Sec-Fetch-User: ?1
> Sec-Fetch-Dest: document
> Accept-Encoding: gzip, deflate, br, zstd
> Accept-Language: zh-CN,zh;q=0.9
> ```

C. 检查Tiny的输出，确定你的浏览器使用的HTTP的版本。

> [!note]- 答案
>
> ```
> GET /tiny.c HTTP/1.1
> ```
>
> 是HTTP/1.1

D. 参考RFC2616中的HTTP/1.1标准。确定你的浏览器的HTTP请求中每个报头的含义。你可以从www.rfc-editor.org/rfc.html获得RFC2616。

> [!note]- 答案
>
> | 报头 | RFC 2616 章节 | 类别 | 含义 |
> |------|--------------|------|------|
> | `Host: localhost:18080` | §14.23 | 请求报头 | 告诉服务器请求的目标主机名和端口。**HTTP/1.1 强制要求**（HTTP/1.0 中可省略）。它使得同一台服务器（同一个 IP:端口）可以根据域名托管多个网站（虚拟主机）。Tiny 忽略它，真实服务器靠它选择站点 |
> | `Connection: keep-alive` | §14.10 | 通用报头 | 连接管理。`keep-alive` 表示希望**持久连接**：一个 TCP 连接上连续发送多个请求/响应，避免每个请求都重新建立 TCP 连接的开销。HTTP/1.1 默认就是持久连接，此头是显式声明 |
> | `User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36` | §14.43 | 请求报头 | 客户端身份标识：浏览器类型及版本（Chrome 157）、渲染引擎（WebKit/Blink）、操作系统（Windows 10/11 64 位）。服务器可据此返回适配的页面内容 |
> | `Accept: text/html,application/xhtml+xml,...,*/*;q=0.8` | §14.1 | 请求报头 | 浏览器能接受的**响应媒体类型（MIME 类型）清单**及偏好。`;q=` 是质量因子（0~1，默认 1），数值越小越靠后，如 `;q=0.8` 表示"能接受但优先级稍低"；`*/*` 表示兜底"任意类型都行"。服务器据此决定响应的 Content-type 或返回 406 |
> | `Accept-Encoding: gzip, deflate, br, zstd` | §14.3 | 请求报头 | 浏览器支持并对响应启用的**内容压缩编码**算法（gzip、deflate、br=Brotli、zstd）。服务器可把响应体压缩后发送，客户端负责解压，节省带宽 |
> | `Accept-Language: zh-CN,zh;q=0.9` | §14.4 | 请求报头 | 浏览器用户偏好的**自然语言**：首选简体中文 `zh-CN`，其次任意中文 `zh`（权重 0.9）。服务器据此选择页面语言版本，配合 q 值协商 |
> | `Referer: http://localhost:18080/home.html` | §14.36 | 请求报头 | 本次请求的**来源页面** URL。只出现在第二次请求（`/godzilla.gif`、`/favicon.ico`）：浏览器渲染 `home.html` 时发现需要图片，自动补发请求并附上"我是从哪个页面发过来的"。服务器用于防盗链、统计分析。（注意：拼写 Referer 是协议历史上的著名笔误） |
>
>
>
> ### RFC 2616 之后新增的报头（Chrome 157 新增，2616 中查不到）
>
>
>
> | 报头                                                                             | 规范来源               | 含义                                                                                     |
> | ------------------------------------------------------------------------------ | ------------------ | -------------------------------------------------------------------------------------- |
> | `Upgrade-Insecure-Requests: 1`                                                 | W3C（RFC 7704 相关框架） | 客户端声明"愿意升级到 HTTPS"：若站点支持安全版本，希望服务器重定向过去，属于防混合内容/降级攻击的安全机制                              |
> | `sec-ch-ua: "Not-A.Brand";v="99", "Google Chrome";v="157", "Chromium";v="157"` | UA Client Hints    | 结构化版本的 User-Agent：列出浏览器品牌及版本（`Not-A.Brand` 是 Chrome 依隐私政策故意加的假品牌位）                     |
> | `sec-ch-ua-mobile: ?0`                                                         | UA Client Hints    | `?0` = 非移动设备，`?1` = 移动设备                                                               |
> | `sec-ch-ua-platform: "Windows"`                                                | UA Client Hints    | 操作系统平台名称                                                                               |
> | `Sec-Fetch-Site: none` / `same-origin`                                         | Fetch Metadata     | 请求发起者与目标的关系：`none` = 用户在地址栏直接输入（客户端 1/2/3）；`same-origin` = 由同一站点的页面发起（图片子请求，见 Referer） |
> | `Sec-Fetch-Mode: navigate` / `no-cors`                                         | Fetch Metadata     | 请求模式：`navigate` = 页面导航（地址栏访问）；`no-cors` = 普通资源加载（图片），不允许跨域读取响应                         |
> | `Sec-Fetch-User: ?1`                                                           | Fetch Metadata     | `?1` = 请求由用户主动操作触发（回车/点击），区别于脚本自动发起                                                    |
> | `Sec-Fetch-Dest: document` / `image`                                           | Fetch Metadata     | 请求结果的目标用途：`document` = 浏览器要渲染的文档；`image` = 图片资源。服务器可据此拒绝不匹配的请求                         |

**考点**：[[计算机系统导论/CSAPP_学习笔记/第11章_网络编程/02_Web服务器.md#5. HTTP 请求格式|csapp §11.5 请求格式]]

## 11.7

扩展 Tiny，使得它可以提供 MPG 视频文件，使用一个真正的浏览器来检验你的工作。

> [!note]- 答案
>
> ```c
> strcpy(filetype, "video/mpeg");
>     else if (strstr(filename, ".mp4"))
>     strcpy(filetype, "video/mp4");
> ```

**考点**：[[计算机系统导论/CSAPP_学习笔记/第11章_网络编程/02_Web服务器.md#2. MIME 类型：服务器告诉浏览器"这是什么"|csapp §11.2 MIME]]

## 11.8

修改 Tiny，使得它在 `SIGCHLD` 处理程序中回收操作系统分配给 CGI 子进程的资源，而不是显式地等待它们终止。

> [!note]- 答案
>
> ```c
> void sigchld_handler(int sig)
> {
>     int olderrno = errno;
>     (void)sig;
>     while (waitpid(-1, NULL, WNOHANG) > 0)
>         ;
>     errno = olderrno;
> }
> ```

**考点**：[[计算机系统导论/CSAPP_学习笔记/第11章_网络编程/02_Web服务器.md#8.3 动态响应与 CGI|csapp §11.8.3 CGI]]

## 11.9

修改 Tiny，使得它服务静态内容时，使用 `malloc`、`rio_readn` 和 `rio_writen`，而不是 `mmap` 和 `rio_writen`，来拷贝被请求文件到已连接描述符。

> [!note]- 答案
>
> ```c
> srcfd = Open(filename, O_RDONLY, 0);
> srcp = Malloc(filesize > 0 ? filesize : 1);
> Rio_readn(srcfd, srcp, filesize);
> Close(srcfd);
> Rio_writen(fd, srcp, filesize);
> Free(srcp);
> ```

**考点**：[[计算机系统导论/CSAPP_学习笔记/第11章_网络编程/02_Web服务器.md#8.2 静态响应：serve_static|csapp §11.8.2 serve_static]]

## 11.11

扩展 Tiny，以支持 HTTP `HEAD` 方法。使用 TELNET 作为 Web 客户端来验证你的工作。

> [!note]- 答案
>
> serve_dynamic里面在fork之前加上条件返回
> ```c
>     void serve_dynamic(int fd, char *filename, char *cgiargs, int is_head)
> {
>     char buf[MAXLINE], *emptylist[] = { NULL };
>     sprintf(buf, "HTTP/1.0 200 OK\r\n");
>     Rio_writen(fd, buf, strlen(buf));
>     sprintf(buf, "Server: Tiny Web Server\r\n");
>     Rio_writen(fd, buf, strlen(buf));
>     if (is_head)
>         return;
>     if (Fork() == 0) {
>     setenv("QUERY_STRING", cgiargs, 1);
>     Dup2(fd, STDOUT_FILENO);
>     Execve(filename, emptylist, environ);
>     }
> }
> ```
>
> doit加上判断申请类型是不是head
>
> ```c
> void doit(int fd)
> {
>     int is_static;
>     int is_head;
>     struct stat sbuf;
>     char buf[MAXLINE], method[MAXLINE], uri[MAXLINE], version[MAXLINE];
>     char filename[MAXLINE], cgiargs[MAXLINE];
>     rio_t rio;
>     Rio_readinitb(&rio, fd);
>     if (!Rio_readlineb(&rio, buf, MAXLINE))
>         return;
>     printf("%s", buf);
>     sscanf(buf, "%s %s %s", method, uri, version);
>     if (strcasecmp(method, "GET") && strcasecmp(method, "HEAD")) {
>         clienterror(fd, method, "501", "Not Implemented",
>                     "Tiny does not implement this method");
>         return;
>     }
>     is_head = !strcasecmp(method, "HEAD");
>     read_requesthdrs(&rio, fd);
>     is_static = parse_uri(uri, filename, cgiargs);
>     if (stat(filename, &sbuf) < 0) {
>     clienterror(fd, filename, "404", "Not found",
>             "Tiny couldn't find this file");
>     return;
>     }
>     if (is_static) {
>     if (!(S_ISREG(sbuf.st_mode)) || !(S_IRUSR & sbuf.st_mode)) {
>         clienterror(fd, filename, "403", "Forbidden",
>             "Tiny couldn't read the file");
>         return;
>     }
>     serve_static(fd, filename, sbuf.st_size, is_head);
>     }
>     else {
>     if (!(S_ISREG(sbuf.st_mode)) || !(S_IXUSR & sbuf.st_mode)) {
>         clienterror(fd, filename, "403", "Forbidden",
>             "Tiny couldn't run the CGI program");
>         return;
>     }
>     serve_dynamic(fd, filename, cgiargs, is_head);
>     }
> }
> ```
>
> (d2l) yuyang@localhost:~/workspace/projects$ telnet localhost 18080
> Trying 127.0.0.1...
> Connected to localhost.
> Escape character is '^]'.
> HEAD /home.html HTTP/1.0
> Host: localhost:18080
>
> HTTP/1.0 200 OK
> Server: Tiny Web Server
> Content-length: 200
> Content-type: text/html
>
> Connection closed by foreign host.

**考点**：[[计算机系统导论/CSAPP_学习笔记/第11章_网络编程/02_Web服务器.md#5. HTTP 请求格式|csapp §11.5 请求方法]]

## 11.12

扩展 Tiny，使得它服务以 HTTP `POST` 方式请求的动态内容。使用你喜欢的 Web 浏览器来验证你的工作。

> [!note]- 答案
>
> doit加上判断是不是POST，加了is判断状态
> ```c
>     if (strcasecmp(method, "GET") && strcasecmp(method, "HEAD") &&
> 	strcasecmp(method, "POST")) {
>         clienterror(fd, method, "501", "Not Implemented",
>                     "Tiny does not implement this method");
>         return;
>     }
>     is_head = !strcasecmp(method, "HEAD");
>     is_post = !strcasecmp(method, "POST");
> ```
>
> 预先分配空间来存储请求体
> ```c
>     content_length = read_requesthdrs(&rio, fd, content_type, sizeof(content_type));
>     body = NULL;
>     if (is_post && content_length > 0) {
> 	body = Malloc(content_length + 1);
> 	Rio_readnb(&rio, body, content_length);
> 	body[content_length] = '\0';
>     }
> ```
>
> ```c
> 204:208:tiny/tiny.c
> 	serve_dynamic(fd, filename, cgiargs, is_head,
> 		      body, content_length, content_type);
> 	Free(body);
> ```
>
>
> read_requesthdrs里加上对请求体里面的Content-Length和Content-Type的识别
>
> ```c
> 230:258:tiny/tiny.c
> int read_requesthdrs(rio_t *rp, int fd, char *content_type, size_t ctype_size)
> {
>     char buf[MAXLINE];
>     int content_length = 0;
>     content_type[0] = '\0';
>     ...
>     while(strcmp(buf, "\r\n")) {
> 	if (!strncasecmp(buf, "Content-length:", 15))
> 	    content_length = atoi(buf + 15);
> 	else if (!strncasecmp(buf, "Content-type:", 13)) {
> 	    char *v = buf + 13;
> 	    while (*v == ' ' || *v == '\t')
> 		v++;
> 	    strncpy(content_type, v, ctype_size - 1);
> 	    content_type[ctype_size - 1] = '\0';
> 	    content_type[strcspn(content_type, "\r\n")] = '\0';
> 	}
> 	Rio_readlineb(rp, buf, MAXLINE);
> 	printf("%s", buf);
>     }
>     return content_length;
> }
> ```
>
> serve_dynamic里面加上pipe用来传请求体：
>
> ```c
> 455:472:tiny/tiny.c
>     if (body != NULL)
> 	if (pipe(pipefd) < 0)
> 	    unix_error("pipe error");
>     if (Fork() == 0) {
> 	setenv("QUERY_STRING", cgiargs, 1);
> 	if (body != NULL) {
> 	    setenv("REQUEST_METHOD", "POST", 1);
> 	    sprintf(clen, "%d", content_length);
> 	    setenv("CONTENT_LENGTH", clen, 1);
> 	    setenv("CONTENT_TYPE", (content_type && content_type[0])
> 			 ? content_type
> 			 : "application/x-www-form-urlencoded", 1);
> 	    Close(pipefd[1]);
> 	    Dup2(pipefd[0], STDIN_FILENO);
> 	    Close(pipefd[0]);
> 	} else {
> 	    setenv("REQUEST_METHOD", "GET", 1);
> 	}
> 	Dup2(fd, STDOUT_FILENO);
> 	Execve(filename, emptylist, environ);
>     }
> ```
>
> ```c
> 480:487:tiny/tiny.c
>     if (body != NULL) {
> 	Close(pipefd[0]);
> 	Rio_writen(pipefd[1], body, content_length);
> 	Close(pipefd[1]);
>     }
> ```
>
> adder.c从stdin（重定向之后的）读取
>
> ```c
> 32:48:tiny/cgi-bin/adder.c
>     p = getenv("REQUEST_METHOD");
>     if (p != NULL && strcmp(p, "POST") == 0) {
> 	int clen = 0;
> 	if ((buf = getenv("CONTENT_LENGTH")) != NULL)
> 	    clen = atoi(buf);
> 	if (clen > 0 && clen < sizeof(reqbuf)) {
> 	    Rio_readn(STDIN_FILENO, reqbuf, clen);
> 	    reqbuf[clen] = '\0';
> 	    buf = reqbuf;
> 	} else
> 	    buf = NULL;
>     } else {
> 	buf = getenv("QUERY_STRING");
>     }
> ```
>
> ```c
> 50:59:tiny/cgi-bin/adder.c
>     if (buf != NULL && (p = strchr(buf, '&')) != NULL) {
> 	*p = '\0';
> 	strcpy(arg1, buf);
> 	strcpy(arg2, p+1);
> 	if ((p = strchr(arg1, '=')) != NULL)
> 	    memmove(arg1, p+1, strlen(p+1)+1);
> 	if ((p = strchr(arg2, '=')) != NULL)
> 	    memmove(arg2, p+1, strlen(p+1)+1);
> ```

**考点**：[[计算机系统导论/CSAPP_学习笔记/第11章_网络编程/02_Web服务器.md#8.4 GET 传参与 QUERY_STRING|csapp §11.8.4 动态传参]]

## 11.13

修改 Tiny，使得它可以干净地处理（而不是终止）在 `write` 函数试图写一个过早关闭的连接时发生的 `SIGPIPE` 信号和 `EPIPE` 错误。

> [!note]- 答案
>
> 增加了一个函数
> ```c
> 70:83:tiny/tiny.c
> static void safe_writen(int fd, void *usrbuf, size_t n)
> {
>     if (rio_writen(fd, usrbuf, n) != (ssize_t)n) {
>         if (errno == EPIPE)
>             printf("对端过早关闭连接（EPIPE），放弃写入剩余数据\n");
>         else
>             fprintf(stderr, "write: %s\n", strerror(errno));
>     }
> }
> #define Rio_writen(f, p, len) safe_writen((f), (p), (len))
> ```
>
> 忽略信号
> ```c
> 123:128:tiny/tiny.c
>     Signal(SIGCHLD, sigchld_handler);
>     Signal(SIGPIPE, SIG_IGN);
> ```

**考点**：[[计算机系统导论/CSAPP_学习笔记/第11章_网络编程/01_网络编程_从以太网到套接字.md#16.1 连接中的 EOF 是什么意思|csapp §11.16 连接中的 EOF]]
