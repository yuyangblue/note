#include <bits/stdc++.h>
using namespace std;

struct edge {
    int to, line;
};

struct node {
    string name;
    vector<edge> next;
};

map<string, int> ma;
vector<node> nodes;
vector<int> pre, via;

bool read_data(ifstream& file) {
    int n;
    if (!(file >> n)) return false;

    for (int i = 0; i < n; i++) {
        int hao, m;
        if (!(file >> hao >> m)) return false;

        int last = -1;
        for (int j = 0; j < m; j++) {
            string name;
            int change;
            if (!(file >> name >> change)) return false;

            // 同名站共用一个编号，环线的起点和终点也会合在一起。
            if (ma.count(name) == 0) {
                ma[name] = nodes.size();
                nodes.push_back({name, {}});
            }
            int now = ma[name];
            if (last != -1) {
                nodes[last].next.push_back({now, hao});
                nodes[now].next.push_back({last, hao});
            }
            last = now;
        }
    }
    return true;
}

bool dijkstra(int start, int en) {
    int n = nodes.size();
    vector<int> dis(n, INT_MAX);
    vector<bool> visited(n, false);
    pre.assign(n, -1);
    via.assign(n, -1);
    dis[start] = 0;

    for (int i = 0; i < n; i++) {
        // 每轮找一个还没确定最短距离的站。
        int u = -1;
        int best = INT_MAX;
        for (int j = 0; j < n; j++) {
            if (!visited[j] && dis[j] < best) {
                best = dis[j];
                u = j;
            }
        }

        if (u == -1) return false;
        if (u == en) return true;
        visited[u] = true;

        for (edge e : nodes[u].next) {
            int v = e.to;
            if (dis[u] + 1 < dis[v]) {
                dis[v] = dis[u] + 1;
                pre[v] = u;
                via[v] = e.line;
            }
        }
    }
    return false;
}

void print_path(int start, int en) {
    vector<int> path;
    for (int u = en; u != start; u = pre[u]) {
        path.push_back(u);
    }
    reverse(path.begin(), path.end());

    cout << nodes[start].name;
    int m = path.size();
    int stops = 0;
    for (int i = 0; i < m; i++) {
        int hao = via[path[i]];
        stops++;
        // 下一站要换线，或者已经到终点，就输出这段。
        if (i == m - 1 || hao != via[path[i + 1]]) {
            cout << '-' << hao << '(' << stops << ")-" << nodes[path[i]].name;
            stops = 0;
        }
    }
    cout << '\n';
}

int main() {
    ifstream file("bgstations_pinyin.txt");
    if (!file || !read_data(file)) return 1;

    string start, en;
    if (!(cin >> start >> en)) return 1;
    if (ma.count(start) == 0 || ma.count(en) == 0) return 1;

    if (!dijkstra(ma[start], ma[en])) return 1;
    print_path(ma[start], ma[en]);
    return 0;
}
