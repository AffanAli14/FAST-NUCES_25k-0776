# include "iostream"
using namespace std;

const int N = 10;
const int MIN_EDGE = 2; 

char grid[N][N];

int position[N];

int max_towers = 0;
int best_position[N];

bool damaged(int row , int column) {
    if ((row == 1 && column == 3) || (row == 3 && column == 6) || (row == 5 && column == 1) || (row == 7 && column == 8)) return true;
    return false;
}

bool is_safe(int row, int column) {
    for (int i = 0; i < row ; i++) {
        if(position[i] == -1) continue; // no tower in this row to conflict with
        if(position[i] == column) return false; // check for matching slot of towers via columns
        if (row - i == column - position[i] || row - i == position[i] - column) return false; // top-left to bottom-right || top-right to bottom-left
                //  col 1   col 2   col 3   col 4   col 5
        //    row 1   .       .       T       .       .     <- Existing tower at (1, 3)
        //    row 2   .       X       X       X       .     <- Blocked: (2,2), (2,3), (2,4)
        //    row 3   X       .       X       .       X     <- Blocked: (3,1), (3,3), (3,5)

    }
    return true;
}

void backtracking(int row , int count , int edgeCount) { 
    if (count + (N - row) <= max_towers) {
        return;
    }

    if (edgeCount + (N - row) < MIN_EDGE) {
        return;
    }

    if (row == N) {
        if (edgeCount >= MIN_EDGE && count > max_towers) {
            max_towers = count;
            for (int i = 0; i < N; i++) {
                best_position[i] = position[i];
            }
        }
        return;
    }

    for (int col = 0; col < N; col++) {
        if (!damaged(row, col) && is_safe(row, col)) {
            position[row] = col;
            int newEdgeCount = edgeCount + ((col == 0 || col == N - 1) ? 1 : 0);

            backtracking(row + 1, count + 1, newEdgeCount);
            position[row] = -1; 
        }
    }

    if (count + (N - row - 1) > max_towers && edgeCount + (N - row - 1) >= MIN_EDGE) {
        position[row] = -1;
        backtracking(row + 1, count, edgeCount);
    }
}

int main () {
    for (int row = 0; row < N; row++) {
        position[row] = -1;
        for (int col = 0; col < N; col++) {
            if (damaged(row, col)) {
                grid[row][col] = 'X';
            } else {
                grid[row][col] = '.';
            }
        }
    }

    backtracking(0, 0, 0);

    cout << "Maximum number of towers: " << max_towers << "\n";

     for (int row = 0; row < N; row++) {
        for (int col = 0; col < N; col++) {
            if (damaged(row, col)) {
                grid[row][col] = 'X';
            } else {
                grid[row][col] = '.';
            }
        }
    }

    for (int row = 0; row < N; row++) {
        if (best_position[row] != -1) {
            grid[row][best_position[row]] = 'T';
        }
    }

    cout << "\nTower Arrangement:\n";
    for (int row = 0; row < N; row++) {
        for (int col = 0; col < N; col++) {
            cout << grid[row][col] << " ";
        }
        cout << endl;
    }

    return 0;
}
