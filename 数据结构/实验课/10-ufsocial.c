#include <ctype.h>
#include <errno.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
#endif

#define MAX_USERS 100
#define DEMO_USERS 8
#define TRIALS 10

typedef struct {
    int count;
    int parent[MAX_USERS];
    int rank[MAX_USERS];
} Dsu;

typedef struct {
    int first;
    int last;
    int size;
} Circle;

static void init(Dsu *dsu, int count)
{
    dsu->count = count;
    for (int i = 0; i < count; ++i) {
        dsu->parent[i] = i;
        dsu->rank[i] = 0;
    }
}

static int find(Dsu *dsu, int user, bool compress, size_t *steps)
{
    int parent = dsu->parent[user];
    if (parent == user)
        return user;
    if (steps != NULL)
        ++*steps;
    int root = find(dsu, parent, compress, steps);
    if (compress)
        dsu->parent[user] = root;
    return root;
}

static bool unite(Dsu *dsu, int a, int b)
{
    int ra = find(dsu, a, true, NULL);
    int rb = find(dsu, b, true, NULL);
    if (ra == rb)
        return false;
    if (dsu->rank[ra] < dsu->rank[rb]) {
        int temp = ra;
        ra = rb;
        rb = temp;
    }
    dsu->parent[rb] = ra;
    if (dsu->rank[ra] == dsu->rank[rb])
        ++dsu->rank[ra];
    return true;
}

static int compare_circles(const void *left, const void *right)
{
    const Circle *a = left;
    const Circle *b = right;
    if (a->size != b->size)
        return b->size - a->size;
    return a->first - b->first;
}

static void print_circles(Dsu *dsu)
{
    int by_root[MAX_USERS];
    int next[MAX_USERS];
    Circle circles[MAX_USERS];
    int count = 0;
    for (int i = 0; i < dsu->count; ++i)
        by_root[i] = -1;

    for (int i = 0; i < dsu->count; ++i) {
        int root = find(dsu, i, true, NULL);
        next[i] = -1;
        if (by_root[root] == -1) {
            by_root[root] = count;
            circles[count++] = (Circle){i, i, 1};
        } else {
            Circle *circle = &circles[by_root[root]];
            next[circle->last] = i;
            circle->last = i;
            ++circle->size;
        }
    }

    qsort(circles, (size_t)count, sizeof circles[0], compare_circles);
    printf("共 %d 个朋友圈（人数降序）\n", count);
    for (int i = 0; i < count; ++i) {
        printf("  第 %d 圈（%d 人）:", i + 1, circles[i].size);
        for (int user = circles[i].first; user != -1; user = next[user])
            printf(" %d", user);
        putchar('\n');
    }
}

static void recommend(Dsu *dsu, int user)
{
    int root = find(dsu, user, true, NULL);
    printf("用户 %d 的同圈候选:", user);
    for (int i = 0; i < dsu->count; ++i)
        if (i != user && find(dsu, i, true, NULL) == root)
            printf(" %d", i);
    printf("\n用户 %d 的跨圈候选:", user);
    for (int i = 0; i < dsu->count; ++i)
        if (find(dsu, i, true, NULL) != root)
            printf(" %d", i);
    putchar('\n');
}

static void show_query(Dsu *dsu, int a, int b)
{
    int ra = find(dsu, a, true, NULL);
    int rb = find(dsu, b, true, NULL);
    printf("用户 %d 和 %d：%s\n", a, b, ra == rb ? "同一朋友圈" : "不同朋友圈");
}

static void show_demo(Dsu *dsu)
{
    const int edges[][2] = {{0, 1}, {1, 2}, {3, 4}, {5, 6}, {6, 7}, {0, 3}};
    init(dsu, DEMO_USERS);
    for (size_t i = 0; i < sizeof edges / sizeof edges[0]; ++i)
        unite(dsu, edges[i][0], edges[i][1]);
    puts("预设关系：0-1、1-2、3-4、5-6、6-7、0-3");
    print_circles(dsu);
    show_query(dsu, 0, 3);
    show_query(dsu, 0, 5);
    recommend(dsu, 0);
}

static void dynamic_analysis(void)
{
    const int edges[][2] = {{0, 1}, {2, 3}, {4, 5}, {0, 2}, {1, 3}};
    Dsu sample;
    init(&sample, 6);
    puts("初始状态：");
    print_circles(&sample);
    for (size_t i = 0; i < sizeof edges / sizeof edges[0]; ++i) {
        int a = edges[i][0], b = edges[i][1];
        bool merged = unite(&sample, a, b);
        printf("第 %zu 步，添加 %d-%d：%s\n", i + 1, a, b,
               merged ? "两个朋友圈合并" : "已在同一朋友圈");
        print_circles(&sample);
    }
}

static void compare_find(void)
{
    const int edges[][2] = {{0, 1}, {2, 3}, {4, 5}, {6, 7},
                            {0, 2}, {4, 6}, {0, 4}};
    Dsu initial = {0};
    init(&initial, DEMO_USERS);
    for (size_t i = 0; i < sizeof edges / sizeof edges[0]; ++i)
        unite(&initial, edges[i][0], edges[i][1]);

    Dsu without = initial;
    Dsu with = initial;
    size_t total_without = 0, total_with = 0;
    fputs("初始父链：7", stdout);
    for (int user = 7; initial.parent[user] != user;) {
        user = initial.parent[user];
        printf(" -> %d", user);
    }
    putchar('\n');
    printf("连续查找用户 7 共 %d 次，每沿父指针向上移动一次计 1 步。\n", TRIALS);
    puts("次数      无压缩      有压缩      根");
    for (int i = 1; i <= TRIALS; ++i) {
        size_t steps_without = 0, steps_with = 0;
        find(&without, 7, false, &steps_without);
        int root = find(&with, 7, true, &steps_with);
        total_without += steps_without;
        total_with += steps_with;
        printf("%4d      %6zu      %6zu      %d\n", i, steps_without, steps_with, root);
    }
    printf("总计      %6zu      %6zu\n", total_without, total_with);
    printf("少走 %zu 步，查找步数减少 %.0f%%。\n", total_without - total_with,
           100.0 * (double)(total_without - total_with) / (double)total_without);
}

enum InputResult { INPUT_EOF, INPUT_INVALID, INPUT_OK };

static enum InputResult read_numbers(const char *prompt, int *values, int count, int max)
{
    char buffer[128];
    fputs(prompt, stdout);
    fflush(stdout);
    if (fgets(buffer, sizeof buffer, stdin) == NULL)
        return INPUT_EOF;
    if (strchr(buffer, '\n') == NULL && !feof(stdin)) {
        int ch;
        while ((ch = getchar()) != '\n' && ch != EOF)
            ;
        return INPUT_INVALID;
    }
    char *position = buffer;
    for (int i = 0; i < count; ++i) {
        if (i > 0 && !isspace((unsigned char)*position))
            return INPUT_INVALID;
        char *end;
        errno = 0;
        long value = strtol(position, &end, 10);
        if (end == position || errno == ERANGE || value < 0 || value > max)
            return INPUT_INVALID;
        values[i] = (int)value;
        position = end;
    }
    while (isspace((unsigned char)*position))
        ++position;
    return *position == '\0' ? INPUT_OK : INPUT_INVALID;
}

static void menu(Dsu *dsu)
{
    puts("并查集社交网络");
    puts("1 预设演示（重置网络）  2 显示朋友圈  3 查询同圈  4 添加好友");
    puts("5 好友推荐              6 动态分析    7 路径压缩对照  0 退出");
    for (;;) {
        int option, users[2];
        enum InputResult result = read_numbers("选项 0-7 > ", &option, 1, 7);
        if (result == INPUT_EOF || (result == INPUT_OK && option == 0))
            break;
        if (result == INPUT_INVALID) {
            puts("请输入 0 到 7 的菜单编号。");
            continue;
        }
        if (option == 3 || option == 4 || option == 5) {
            result = read_numbers(option == 5 ? "用户编号 0-7 > " : "两个用户编号 0-7 > ",
                                  users, option == 5 ? 1 : 2, dsu->count - 1);
            if (result == INPUT_EOF)
                break;
            if (result == INPUT_INVALID || (option == 4 && users[0] == users[1])) {
                puts("用户编号无效。添加好友时须输入两个不同的编号。");
                continue;
            }
        }
        switch (option) {
        case 1: show_demo(dsu); break;
        case 2: print_circles(dsu); break;
        case 3: show_query(dsu, users[0], users[1]); break;
        case 4:
            printf("%d-%d：%s\n", users[0], users[1], unite(dsu, users[0], users[1]) ?
                   "好友关系已加入，两个朋友圈合并" : "已在同一朋友圈，分组保持原状");
            break;
        case 5: recommend(dsu, users[0]); break;
        case 6: dynamic_analysis(); break;
        case 7: compare_find(); break;
        }
    }
    puts("再见。");
}

int main(int argc, char *argv[])
{
#ifdef _WIN32
    SetConsoleOutputCP(CP_UTF8);
#endif
    Dsu dsu;
    init(&dsu, DEMO_USERS);
    if (argc == 1)
        menu(&dsu);
    else if (argc == 2 && strcmp(argv[1], "--demo") == 0)
        show_demo(&dsu);
    else if (argc == 2 && strcmp(argv[1], "--compare") == 0)
        compare_find();
    else if (argc == 2 && strcmp(argv[1], "--dynamic") == 0)
        dynamic_analysis();
    else {
        fprintf(stderr, "用法：%s [--demo | --compare | --dynamic]\n", argv[0]);
        return EXIT_FAILURE;
    }
    return EXIT_SUCCESS;
}
