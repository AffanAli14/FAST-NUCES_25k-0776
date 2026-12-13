# include <iostream>
# include "string"
using namespace std;

struct team {
    string team_name;
    int goals_scored;
};

bool comes_before(team a , team b) {
    if(a.goals_scored != b.goals_scored) return a.goals_scored > b.goals_scored;
    return a.team_name.length() > b.team_name.length();
}

int main() {
    team gfa[] = {
        {"Portugal" , 34},
        {"Brazil" , 52},
        {"Argentina" , 26},
        {"Germany" , 29},
        {"Spain" , 27},
        {"France" , 34}
    };

    int teams = 6;
    for (int i = 1 ; i < teams ; i++) {
        team saved = gfa[i];
        int j = i - 1;
        while(j >= 0 && comes_before(saved,gfa[j])) {
            gfa[j + 1] = gfa[j];
            j--;   
        }
        gfa[j + 1] = saved;
    }

    for(int i = 0 ; i < teams ; i++) cout << gfa[i].team_name << " " << gfa[i].goals_scored << "\n";
}