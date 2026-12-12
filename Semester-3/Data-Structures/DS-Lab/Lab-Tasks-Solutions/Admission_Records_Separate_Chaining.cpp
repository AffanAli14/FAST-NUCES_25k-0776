# include "iostream"
# include "string"
using namespace std;

struct Application {
    string application_number;
    string student_name;
    Application * next_pointer;
}; 

Application* find_application_record(string number);

const int size_of_table = 10;

Application* hash_table[size_of_table] = {nullptr};

//  Adding functionality beyond scenario 

int hashing_index(string number) {
    // int compression = number % size_of_table;
    // int sign_correction = compression + size_of_table;
    // int normalization = sign_correction % size_of_table;
    // return normalization;

    int hash = 0;
    for (char c : number) {
        hash = (hash * 31 + c) % size_of_table;
    }
    return (hash + size_of_table) % size_of_table;
}

bool application_insertion(string number,string name) {
    if(find_application_record(number)) return false;

    int table_index = hashing_index(number);
    Application* application_record = new Application{number,name,nullptr};

    if (!hash_table[table_index]) hash_table[table_index] = application_record; // if no chain 
    else { // traversing through the chain
        Application* last_record = hash_table[table_index];
        while(last_record->next_pointer) last_record = last_record->next_pointer;
        last_record->next_pointer = application_record;
    }
    return true;
} 

bool application_removal(string number) {
    int table_index = hashing_index(number);
    Application* current_record = hash_table[table_index]; // target index where application record is present 
    Application* previous_record = nullptr; // keep record of previous record while traversing to link it to the next of next application
    
    while(current_record && current_record->application_number != number) {
        previous_record = current_record; // update previous pointer
        current_record = current_record->next_pointer; // update current pointer
    }  

    if(!current_record) return false; // the asking application number is not in the table

    if(previous_record) previous_record->next_pointer = current_record->next_pointer; // break the link and re-attach to the next of current so that current float in memory. (middle and end node)
    else hash_table[table_index] = current_record->next_pointer; // deleting head node 

    delete current_record;
    return true;
}

void application_search(string number) {
    Application* found = find_application_record(number);
    
    if(found) {
        cout << "Application Number ( " << found->application_number << " ) -> " << found->student_name << "\n";   
    } else {
        cout << "Application Number ( " << number << " ) not found in the records \n"; 
    }
}

Application *find_application_record(string number) {
    Application *record_pointer = hash_table[hashing_index(number)];

    while(record_pointer) {
        if (record_pointer->application_number == number) return record_pointer; // exact address where record present
        record_pointer = record_pointer->next_pointer; // update for traversal if number not match. 
    }

    return nullptr;
}

void Admission_records() {
    // for (int i = 0; i < size_of_table ; i++) {
    //     cout << i << ": ";
    //     for(Application *pointer = hash_table[i] ; pointer ; pointer = pointer->next_pointer){
    //         cout << "[ " << pointer->application_number << " , " << pointer->student_name << " ] -> ";
    //     }
    //     cout << "Null \n"; 
    // }
    // cout << "\n+------------------+----------------------+\n"
    //      << "| Application No.  | Student Name         |\n"
    //      << "+------------------+----------------------+\n";

    // for (int i = 0; i < size_of_table; i++) {
    //     for (Application* pointer = hash_table[i]; pointer; pointer = pointer->next_pointer) {
    //         string numStr = to_string(pointer->application_number);
    //         string nameStr = pointer->student_name;

    //         // Calculate exact trailing spaces to keep vertical borders aligned
    //         int numPad = (numStr.length() < 16) ? (16 - numStr.length()) : 0;
    //         int namePad = (nameStr.length() < 20) ? (20 - nameStr.length()) : 0;

    //         cout << "| " << numStr << string(numPad, ' ')
    //              << " | " << nameStr << string(namePad, ' ') << " |\n";
    //     }
    // }
    // cout << "+------------------+----------------------+\n";
     cout << "\n+------------------+----------------------+\n"
         << "| Application No.  | Student Name         |\n"
         << "+------------------+----------------------+\n";

    bool hasRecords = false;
    for (int i = 0; i < size_of_table; i++) {
        for (Application* pointer = hash_table[i]; pointer; pointer = pointer->next_pointer) {
            hasRecords = true;
            string numStr = pointer->application_number;
            string nameStr = pointer->student_name;

            int numPad = (numStr.length() < 16) ? (16 - numStr.length()) : 0;
            int namePad = (nameStr.length() < 20) ? (20 - nameStr.length()) : 0;

            cout << "| " << numStr << string(numPad, ' ')
                 << " | " << nameStr << string(namePad, ' ') << " |\n";
        }
    }

    if (!hasRecords) {
        cout << "| No records in the database yet.         |\n";
    }
    cout << "+------------------+----------------------+\n";
} 

void developer_mode() {
    cout << "\n+-------+----------------------------------------------------+\n"
         << "| Index | Separate Chaining (Linked List Buckets)            |\n"
         << "+-------+----------------------------------------------------+\n";

    for (int i = 0; i < size_of_table; i++) {
        string idxStr = to_string(i);
        int idxPad = (idxStr.length() < 5) ? (5 - idxStr.length()) : 0;

        string chain = "";
        for (Application* pointer = hash_table[i]; pointer; pointer = pointer->next_pointer) {
            chain += "[" + pointer->application_number + ", " + pointer->student_name + "] -> ";
        }
        chain += "NULL";

        int chainPad = (chain.length() < 50) ? (50 - chain.length()) : 0;

        cout << "| " << idxStr << string(idxPad, ' ')
             << " | " << chain << string(chainPad, ' ') << " |\n";
    }
    cout << "+-------+----------------------------------------------------+\n";
}

int main() {
    int choice;
    string studentName , applicationNumber;

    while(true) {
        cout << "\n --- Admissions Panel --- \n"
            << "1. New Application \n" 
            << "2. Remove Application \n" 
            << "3. Search Application \n"
            << "4. Records \n"
            << "5. Developer Mode (Hash Table View) \n"
            << "6. Close System \n"
            << "Option : ";
        cin >> choice;
        if (choice >= 1 &&  choice <=6) { 
            if (choice == 1) {
                cout << "Application Number - ";
                cin >> applicationNumber;
                cout << "Student Name - ";
                cin.ignore();
                getline(cin,studentName);
                bool flag = application_insertion(applicationNumber,studentName);
                if(flag) cout << "Application Number - " << applicationNumber << " secured admission. \n";
                else cout << "Application Number - " << applicationNumber << " already exists. \n";
            } else if (choice == 2) {
                cout << "Enter Application Number to remove: ";
                    cin >> applicationNumber;
                    if (application_removal(applicationNumber))
                        cout << "Record " << applicationNumber << " admission cancel.\n";
                    else
                        cout << "Record " << applicationNumber << " not found.\n";
            } else if (choice == 3) {
                    cout << "Enter Application Number to search: ";
                    cin >> applicationNumber;
                    application_search(applicationNumber);
            } else if (choice == 4) {
                Admission_records();
            } else if (choice == 5) {
                developer_mode();
            } else if (choice == 6) {
                break;
            }
        } else {
            cout << "The operation is not listed , Please select below operations (1 - 5). \n";
        }
    }

     for (int i = 0; i < size_of_table; i++) {
        while (hash_table[i]) {
            Application* record = hash_table[i];
            hash_table[i] = record->next_pointer;
            delete record;
        }
    }
    return 0;
}