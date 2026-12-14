# include "iostream"
using namespace std;

const int N = 6, INF = 100000000;
int road[N][N] = {};

void add_road(int from,int to,int minutes) {
    road[from][to] = minutes;
}

bool shortest_path(int start,int target,int parent[],int &answer) {
    int distance[N];
    bool finished[N] = {};

    for(int i = 0; i < N; i++) {
        distance[i] = INF;
        parent[i] = -1;
    }

    distance[start] = 0;

    for(int step = 0; step < N;step++) {
        int current = -1;
        for(int i = 0; i < N;i++) {
            if(!finished[i] && (current == -1 || distance[i] < distance[current])) {
                current = i;
            }
        }
        // step 0 - current is nobody and no one is finalized 
        // for loop vertex 0 (unmarked) and ( current holds any vertex -> true or d0 < d(current) -> false ) current becomes vertex 0.

        if (current == -1 || distance[current] == INF) { 
            break; // current holds no vertex and distance of current vertex stays infinity, means no further vertex can be included to our path.
        }

        finished[current] = true; // 0 marked

        for (int next = 0; next < N ; ++next) {
            if(road[current][next] > 0 // 0 -> 0 no weight , 0 - > 1 weight is 4
                && !finished[next] // 1 is unmarked (true)
                && distance[current] + road[current][next] < distance[next] // d0(0) + weight(0->1)(4) < d1(INF)  
            ) {
                distance[next] = distance[current] + road[current][next]; // d1 becomes 4 and d2 becomes 2 due to link with vertex(0) , no further links found for vertex(0).
                parent[next] = current;
            }
        }
    }

    answer = distance[target];
    return answer < INF;
}


void route(int destination, int parent[]) {
    int reversed[N] , length = 0;
    for(int x = destination; x != -1; x = parent[x]) {
        reversed[length++] = x;
    }
    for(int i = length - 1; i >= 0 ; --i) {
        cout << reversed[i] << (i ? " -> " : "");
    }
}

void emergency_trip(int source, int pharmacy, int hospital) {
    int first_parents[N] , last_parents[N] , first_cost , last_cost;

    if(!shortest_path(source,pharmacy,first_parents,first_cost) || !shortest_path(pharmacy,hospital,last_parents,last_cost)) {
        cout << "Route couldn't construct\n";
        return;
    }

    cout << "Ambulance to medicine depot : ";
    route(pharmacy,first_parents);
    cout << " | " << first_cost << " min\n";
    
    cout << "Depot to hospital : ";
    route(hospital,last_parents);
    cout << " | " << last_cost << " min\n";
    
    cout << "Total : " << first_cost + last_cost << " min\n";  
}

int main() {
    int initial[][3] = {
        {0,1,4},
        {0,2,2},
        {2,1,1},
        {1,3,5},
        {2,3,8},
        {1,4,9},
        {3,4,2},
        {4,5,3},
        {3,5,6}
    };

    for (auto& x : initial) add_road(x[0],x[1],x[2]);

    cout << "Before road closure: \n";
    emergency_trip(0,3,5);

    road[3][4] = 0;

    cout << "After closing directed road 3->4 : \n";
    emergency_trip(0,3,5);
}