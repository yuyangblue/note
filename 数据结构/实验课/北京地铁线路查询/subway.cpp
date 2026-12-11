#include <fstream>
#include <functional>
#include <iostream>
#include <limits>
#include <queue>
#include <string>
#include <unordered_map>
#include <utility>
#include <vector>

using namespace std;

struct Edge {
    int to;
    int line;
};

struct Network {
    unordered_map<string, int> station_id;
    vector<string> station_name;
    vector<vector<Edge>> neighbors;

    int add_station(const string& name)
    {
        auto station = station_id.emplace(name, static_cast<int>(station_name.size()));
        if (station.second) {
            station_name.push_back(name);
            neighbors.emplace_back();
        }
        return station.first->second;
    }
};

bool read_network(istream& file, Network& network)
{
    int line_count;
    if (!(file >> line_count) || line_count <= 0) {
        return false;
    }

    for (int i = 0; i < line_count; ++i) {
        int line, station_count;
        if (!(file >> line >> station_count) || station_count <= 0) {
            return false;
        }

        int previous = -1;
        for (int j = 0; j < station_count; ++j) {
            string name;
            int transfer;
            if (!(file >> name >> transfer)) {
                return false;
            }

            // Same-name stations share an ID, including both ends of a loop.
            int current = network.add_station(name);
            if (previous != -1) {
                network.neighbors[previous].push_back({current, line});
                network.neighbors[current].push_back({previous, line});
            }
            previous = current;
        }
    }
    return true;
}

bool dijkstra(const Network& network, int start, int end,
              vector<int>& parent, vector<int>& via_line)
{
    vector<int> distance(network.station_name.size(), numeric_limits<int>::max());
    using QueueEntry = pair<int, int>;  // (distance, station ID)
    priority_queue<QueueEntry, vector<QueueEntry>, greater<QueueEntry>> pending;
    distance[start] = 0;
    pending.emplace(0, start);

    while (!pending.empty()) {
        const auto entry = pending.top();
        pending.pop();
        int current = entry.second;
        if (entry.first != distance[current]) {
            continue;
        }
        if (current == end) {
            return true;
        }

        for (const Edge& edge : network.neighbors[current]) {
            int candidate = distance[current] + 1;
            if (candidate < distance[edge.to]) {
                distance[edge.to] = candidate;
                parent[edge.to] = current;
                via_line[edge.to] = edge.line;
                pending.emplace(candidate, edge.to);
            }
        }
    }
    return false;
}

void print_route(const Network& network, int start, int end,
                 const vector<int>& parent, const vector<int>& via_line)
{
    vector<int> path;
    for (int current = end; current != start; current = parent[current]) {
        path.push_back(current);
    }

    cout << network.station_name[start];
    int stops = 0;
    for (auto station = path.rbegin(); station != path.rend(); ++station) {
        auto next = station + 1;
        int line = via_line[*station];
        ++stops;
        if (next == path.rend() || line != via_line[*next]) {
            cout << '-' << line << '(' << stops << ")-" << network.station_name[*station];
            stops = 0;
        }
    }
    cout << '\n';
}

int main()
{
    ifstream file("bgstations_pinyin.txt");
    Network network;
    if (!file || !read_network(file, network)) {
        return 1;
    }

    string start_name, end_name;
    if (!(cin >> start_name >> end_name)) {
        return 1;
    }
    const auto start = network.station_id.find(start_name);
    const auto end = network.station_id.find(end_name);
    if (start == network.station_id.end() || end == network.station_id.end()) {
        return 1;
    }

    vector<int> parent(network.station_name.size(), -1);
    vector<int> via_line(network.station_name.size(), -1);
    if (!dijkstra(network, start->second, end->second, parent, via_line)) {
        return 1;
    }
    print_route(network, start->second, end->second, parent, via_line);
    return 0;
}
