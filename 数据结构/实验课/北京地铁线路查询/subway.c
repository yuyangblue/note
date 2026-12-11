#include <limits.h>
#include <stdio.h>
#include <string.h>

#define MAX_STATIONS 512
#define MAX_EDGES 4096

typedef struct {
    int to;
    int line;
    int next;
} Edge;

static char station_names[MAX_STATIONS][128];
static int first_edge[MAX_STATIONS];
static Edge edges[MAX_EDGES];
static int station_count;
static int edge_count;

static int find_station(const char *name)
{
    for (int i = 0; i < station_count; ++i) {
        if (strcmp(station_names[i], name) == 0) {
            return i;
        }
    }
    return -1;
}

static int add_station(const char *name)
{
    int id = find_station(name);
    if (id >= 0 || station_count == MAX_STATIONS) {
        return id;
    }
    id = station_count++;
    strcpy(station_names[id], name);
    first_edge[id] = -1;
    return id;
}

static void add_edge(int from, int to, int line)
{
    edges[edge_count] = (Edge){to, line, first_edge[from]};
    first_edge[from] = edge_count++;
}

static int read_network(FILE *file)
{
    int line_count;
    if (fscanf(file, "%d", &line_count) != 1 || line_count <= 0) {
        return 0;
    }

    for (int i = 0; i < line_count; ++i) {
        int line, count;
        if (fscanf(file, "%d%d", &line, &count) != 2 || count <= 0) {
            return 0;
        }

        int previous = -1;
        for (int j = 0; j < count; ++j) {
            char name[128];
            int transfer;
            if (fscanf(file, "%127s%d", name, &transfer) != 2) {
                return 0;
            }

            /* Shared names also join the first and last stops of a loop. */
            int current = add_station(name);
            if (current < 0) {
                return 0;
            }
            if (previous >= 0) {
                if (edge_count > MAX_EDGES - 2) {
                    return 0;
                }
                add_edge(previous, current, line);
                add_edge(current, previous, line);
            }
            previous = current;
        }
    }
    return 1;
}

static int dijkstra(int start, int end, int parent[], int via_line[])
{
    int distance[MAX_STATIONS];
    int settled[MAX_STATIONS] = {0};
    for (int i = 0; i < station_count; ++i) {
        distance[i] = INT_MAX;
    }
    distance[start] = 0;

    for (int step = 0; step < station_count; ++step) {
        int current = -1;
        for (int i = 0; i < station_count; ++i) {
            if (!settled[i] && (current < 0 || distance[i] < distance[current])) {
                current = i;
            }
        }

        if (current < 0 || distance[current] == INT_MAX) {
            return 0;
        }
        if (current == end) {
            return 1;
        }
        settled[current] = 1;

        for (int e = first_edge[current]; e >= 0; e = edges[e].next) {
            int next = edges[e].to;
            int candidate = distance[current] + 1;
            if (candidate < distance[next]) {
                distance[next] = candidate;
                parent[next] = current;
                via_line[next] = edges[e].line;
            }
        }
    }
    return 0;
}

static void print_route(int start, int end, const int parent[], const int via_line[])
{
    int path[MAX_STATIONS];
    int length = 0;
    for (int current = end; current != start; current = parent[current]) {
        path[length++] = current;
    }

    printf("%s", station_names[start]);
    int stops = 0;
    for (int i = length - 1; i >= 0; --i) {
        int line = via_line[path[i]];
        ++stops;
        if (i == 0 || line != via_line[path[i - 1]]) {
            printf("-%d(%d)-%s", line, stops, station_names[path[i]]);
            stops = 0;
        }
    }
    putchar('\n');
}

int main(void)
{
    FILE *file = fopen("bgstations_pinyin.txt", "r");
    if (file == NULL) {
        return 1;
    }
    int loaded = read_network(file);
    fclose(file);
    if (!loaded) {
        return 1;
    }

    char start_name[128], end_name[128];
    if (scanf("%127s%127s", start_name, end_name) != 2) {
        return 1;
    }
    int start = find_station(start_name);
    int end = find_station(end_name);
    if (start < 0 || end < 0) {
        return 1;
    }

    int parent[MAX_STATIONS], via_line[MAX_STATIONS];
    if (!dijkstra(start, end, parent, via_line)) {
        return 1;
    }
    print_route(start, end, parent, via_line);
    return 0;
}
