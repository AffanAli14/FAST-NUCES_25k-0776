# include "iostream"
using namespace std;

const int N = 10;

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

void backtracking(int row , int count , bool tower_at_edge) { // tower at edge bool clarifies whether at least one tower in the current arrangement sits on the outermost left-edge (Column : 0) or outermost right-edge (column : n - 1)
    if(count + (N - row) <= max_towers) return; // towers placed so far add to remaining rows which tells how many total towers can be placed in this branch if it still less than max towers recorded then skip it.

    if(row == N) {
        if(tower_at_edge && count > max_towers) { // count holds tower placed in this branch and verifies it with previous highest towers placed branch recorded so far.
            max_towers = count;
            for(int i = 0 ; i  < N ; i++ ) {
                best_position[i] = position[i];
            }
        }
    }

    for (int column = 0 ; column < N ; column++) {
        if(!damaged(row,column) && is_safe(row,column)) {
            position[row] = column;
            bool new_edge_tower = tower_at_edge || column == 0 || column == N - 1;
            backtracking(row + 1 , count + 1 , new_edge_tower) ;
            position[row] = -1; 
        }
    }

    if(count + (N - row - 1) > max_towers) {
        position[row] = -1;
        backtracking(row + 1 , count , tower_at_edge);
    }

    // Rules - 
    //      At least one tower must be placed on the left or right border (col == 0 or col == N - 1), and no tower can ever be placed on a damaged cell (X).
    // General Thought - 
    //      A row can be left empty (position[row] = -1) if no safe cell is available or if skipping it allows more total towers or a required edge tower to be placed in later rows.
   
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

    backtracking(0, 0, false);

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