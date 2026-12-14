# include "iostream"
using namespace std;

const int max_rows = 4 , max_columns = 6 , maximum_path_length = max_rows * max_columns;

char evidence[max_rows][max_columns + 1 ] = {"CARTX","AXREX" ,"RSAFX","EXEEX"};

bool used[max_rows][max_columns] = {};

int row_path[max_rows],column_path[max_columns];

int directions_of_row[4] = {-1,1,0,0};
int directions_of_column[4] = {0,0,-1,1};
int found_count = 0;

int get_length(const char word[]) {
    int len = 0;
    while(word[len] != '\0') {
        len++;
    }
    return len;
}

void search_word(const char word[],int row,int column,int at) {
    if(row < 0 || row >= max_rows || column < 0 || column >= max_columns || used[row][column] || evidence[row][column] != word[at]) return;

    used[row][column] = true;
    row_path[at] = row;
    column_path[at] = column;

    if(at + 1 == get_length(word)) {
        ++found_count;
        cout << word << " #" << found_count << " path: ";
        for(int i = 0; i <= at; i++) {
            cout << " (" << row_path[i] << "," << column_path[i] << ")";
        }
        cout << "\n";
    } else {
        for(int d = 0; d < 4; d++) {
            search_word(word,row + directions_of_row[d] , column + directions_of_column[d] , at + 1);
        }
    }

    used[row][column] = false;
}

void investigate(const char word[]) {
    found_count = 0;
    for(int r = 0; r < max_rows; r++) {
        for(int c = 0; c < max_columns; c++) {
            search_word(word,r,c,0);
        }
    }

    if(found_count == 0) {
        cout << word << ": not found (review evidence)\n";
    } else {
        cout << word << ": " << found_count << " distinct path(s)\n";
    }
}

int main() {
    for(int r = 0; r < max_rows;r++) {
        cout << evidence[r] << "\n";
    }

    investigate("CAR");
    investigate("CART");
    investigate("SAFE");
    investigate("RISK");
}