# include "iostream"
using namespace std;

const int table_size = 13;

int keys[table_size] = {0} , status[table_size] = {0};
int collision_counter = 0;

int probing_sequence(int identification_number, int attempt) {
    int first_hashing = (identification_number % table_size + table_size) % table_size;
    int second_hashing = 7 - ((identification_number % 7 + 7) % 7);
    return (first_hashing + attempt * second_hashing) % table_size;
}

int iskey_available(int patient_identity) {
    for(int attempt = 0; attempt < table_size ; attempt++) {
        int index = probing_sequence(patient_identity,attempt);
        if(status[index] == 0) return -1;
        if(status[index] == 1 && keys[index] == patient_identity) return index; 
    }
    return -1;
}

bool key_insertion(int identification_number) {
    if(iskey_available(identification_number) != -1) return false;
    int address_of_first_deleted_slot = -1 , encountered_occupied = 0;
    for(int attempt = 0;attempt < table_size;attempt++) {
        int index = probing_sequence(identification_number,attempt);
        if(status[index] == 1) encountered_occupied++;
        if(status[index] == 2 && address_of_first_deleted_slot == -1) index = address_of_first_deleted_slot;
        if(status[index] == 0) {
            if(address_of_first_deleted_slot != -1) index = address_of_first_deleted_slot;
            keys[index] = identification_number;
            status[index] = 1;
            collision_counter += encountered_occupied;
            return true;
        }
    } 
    if(address_of_first_deleted_slot != -1) {
        keys[address_of_first_deleted_slot] = identification_number;
        status[address_of_first_deleted_slot] = 1;
        collision_counter += encountered_occupied;
        return true;
    }
    return false;
}

bool key_removal (int identification_number) {
    int index = iskey_available(identification_number);
    if(index == -1) return false;
    status[index] = 2;
    return true;
}

void key_search(int patient_identity) {
    cout << "Searching ... " << patient_identity << "\n" << "Patient Identification Number - " << patient_identity << (iskey_available(patient_identity) < 0 ? " sorry sir ,but this patient is not in our records" : " patient is in our records") << "\n";
}

int main() {
    int initial[] = {18,31,44,57,70,83,96,109};
    for (int id : initial) key_insertion(id);
    key_search(83);
    key_search(120);
    key_removal(44);
    key_insertion(135);
    key_search(135);
    key_search(44);
    key_insertion(148);
    int key = 83;
    cout << "Duplicate " << key << " accepted ?  " << (key_insertion(key) ? "Yes" : "No") << "\n";
    key_removal(57);

    for (int i = 0; i < table_size ;i++) {
        cout << i << ": ";
        if(status[i] == 1) cout << keys[i];
        else if(status[i] == 2) cout << "Deleted";
        else cout << "Empty";
        cout << "\n";
    }
    cout << "Collisions during successful insertions - " << collision_counter << "\n";
    return 0;
} 