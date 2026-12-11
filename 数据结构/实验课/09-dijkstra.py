import argparse
from math import inf


SAMPLE_NAMES = tuple("ABCDEF")
SAMPLE_MATRIX = (
    (0, 10, inf, 4, inf, inf),
    (10, 0, 8, 2, 6, inf),
    (inf, 8, 0, 15, 1, 5),
    (4, 2, 15, 0, 6, inf),
    (inf, 6, 1, 6, 0, 12),
    (inf, inf, 5, inf, 12, 0),
)

TARGET = "南京站"
METRO_EDGES = (
    # 1 号线、2 号线和 3 号线的部分相邻站点。权重为实验设定值。
    ("新街口", "珠江路", 3),
    ("珠江路", "鼓楼", 3),
    ("鼓楼", "玄武门", 3),
    ("玄武门", "新模范马路", 3),
    ("新模范马路", TARGET, 4),
    ("新街口", "大行宫", 2),
    ("大行宫", "浮桥", 2),
    ("浮桥", "鸡鸣寺", 3),
    ("鸡鸣寺", "南京林业大学·新庄", 4),
    ("南京林业大学·新庄", TARGET, 3),
)


def dijkstra(matrix, start, trace=None):
    """返回源点到各顶点的最短距离和对应的前驱。"""
    size = len(matrix)
    if not 0 <= start < size:
        raise ValueError("起点下标越界")
    if any(len(row) != size for row in matrix):
        raise ValueError("邻接矩阵必须为方阵")
    if any(weight < 0 for row in matrix for weight in row):
        raise ValueError("Dijkstra 要求边权非负")

    distance = [inf] * size
    predecessor = [None] * size
    settled = [False] * size
    distance[start] = 0
    if trace is not None:
        trace(None, distance)

    for _ in range(size):
        current = None
        best = inf
        for vertex in range(size):
            if not settled[vertex] and distance[vertex] < best:
                current = vertex
                best = distance[vertex]
        if current is None:
            break
        settled[current] = True

        for vertex, weight in enumerate(matrix[current]):
            if settled[vertex] or weight == inf:
                continue
            candidate = distance[current] + weight
            if candidate < distance[vertex]:
                distance[vertex] = candidate
                predecessor[vertex] = current
        if trace is not None:
            trace(current, distance)

    return distance, predecessor


def reconstruct_path(predecessor, start, target):
    """沿前驱回到起点。未到达起点时返回空路径。"""
    path = []
    current = target
    while current is not None:
        path.append(current)
        if current == start:
            return path[::-1]
        current = predecessor[current]
    return []


def build_network(edges):
    """把无向边表转成站名、下标映射和邻接矩阵。"""
    names = tuple(dict.fromkeys(name for left, right, _ in edges for name in (left, right)))
    index = {name: position for position, name in enumerate(names)}
    matrix = [[inf] * len(names) for _ in names]
    for vertex in range(len(names)):
        matrix[vertex][vertex] = 0
    for left, right, weight in edges:
        u, v = index[left], index[right]
        matrix[u][v] = matrix[v][u] = min(matrix[u][v], weight)
    return names, index, matrix


def format_distances(distances):
    return " ".join(f"{'∞' if value == inf else value:>4}" for value in distances)


def run_sample(start_text, show_trace):
    start_text = start_text.strip().upper()
    if start_text in SAMPLE_NAMES:
        start = SAMPLE_NAMES.index(start_text)
    elif start_text in {"0", "1", "2", "3", "4", "5"}:
        start = int(start_text)
    else:
        raise ValueError("讲义算例的起点须为 A–F 或 0–5")

    print(f"讲义算例 | 起点 {SAMPLE_NAMES[start]} | 按 A B C D E F 排列")
    if show_trace:
        print(f"{'':9}{format_distances(SAMPLE_NAMES)}")

    def show_step(vertex, distances):
        label = "init" if vertex is None else f"fix {SAMPLE_NAMES[vertex]}"
        print(f"{label:<9}{format_distances(distances)}")

    distances, predecessor = dijkstra(SAMPLE_MATRIX, start, show_step if show_trace else None)
    print("\n顶点  最短距离  路径")
    for target, name in enumerate(SAMPLE_NAMES):
        path = reconstruct_path(predecessor, start, target)
        print(f"{name:<6}{distances[target]:<10}{' → '.join(SAMPLE_NAMES[v] for v in path)}")


def run_route(start_name, link_args):
    added_edges = []
    for left, right, cost in link_args:
        left, right = left.strip(), right.strip()
        if not left or not right:
            raise ValueError("接入边的两端都需要地点名")
        try:
            weight = int(cost)
        except ValueError:
            raise ValueError(f"接入边的权重须为非负整数，收到 {cost!r}") from None
        if weight < 0:
            raise ValueError("接入边的权重须为非负整数")
        added_edges.append((left, right, weight))

    names, index, matrix = build_network((*METRO_EDGES, *added_edges))
    start_name = start_name.strip()
    if start_name not in index:
        raise ValueError(f"起点 {start_name!r} 未在路网中，请用 --link 接入路网")
    start, target = index[start_name], index[TARGET]
    distances, predecessor = dijkstra(matrix, start)
    path = reconstruct_path(predecessor, start, target)
    print(f"南京路网实验 | {start_name} → {TARGET}（南京火车站）")
    if not path:
        print("结果：在当前路网中不可达")
        return
    print(f"最短路径：{' → '.join(names[vertex] for vertex in path)}")
    weights = [matrix[u][v] for u, v in zip(path, path[1:])]
    calculation = " + ".join(str(weight) for weight in weights)
    if calculation:
        print(f"最小总权重：{calculation} = {distances[target]}（实验权重）")
    else:
        print("最小总权重：0（起点即终点）")


def main():
    parser = argparse.ArgumentParser(description="Dijkstra 最短路径实验")
    commands = parser.add_subparsers(dest="command", required=True)
    sample = commands.add_parser("sample", help="运行讲义的六顶点算例")
    sample.add_argument("--start", default="A", help="起点 A–F 或 0–5")
    sample.add_argument("--trace", action="store_true", help="显示逐轮距离表")
    route = commands.add_parser("route", help="计算到南京火车站的实验路线")
    route.add_argument("--start", required=True, help="起点名")
    route.add_argument("--link", action="append", nargs=3, default=[],
                       metavar=("地点", "相邻点", "权重"), help="加入一条双向边，可重复")
    args = parser.parse_args()
    try:
        if args.command == "sample":
            run_sample(args.start, args.trace)
        else:
            run_route(args.start, args.link)
    except ValueError as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
