# include "iostream"
using namespace std;

const int table_size = 11;

const int never_used = 0 , occupied = 1 , deleted = 2;

int keys[table_size] = {0} , status[table_size] = {0};

int probing_sequence(int authentication_code, int attempt) {
    return ((authentication_code % table_size + table_size) % table_size + attempt * attempt) % table_size;
}

int iskey_available(int authentication_code) {
    for (int attempt = 0; attempt < table_size ; attempt++) {
        int index = probing_sequence(authentication_code,attempt);
        if(status[index] == never_used) return -1;
        if(status[index] == occupied && keys[index] == authentication_code) return index;
    }
    return -1;
}

bool key_insertion(int authentication_code) {
    if(iskey_available(authentication_code) != -1) return false; // duplicate
    int address_of_first_deleted_slot = -1;
    for(int attempt = 0; attempt < table_size ; attempt++) {
        int index = probing_sequence(authentication_code,attempt);
        if(status[index] == deleted && address_of_first_deleted_slot == -1) address_of_first_deleted_slot = index;
        if(status[index] == never_used) {
            if(address_of_first_deleted_slot != -1) index = address_of_first_deleted_slot; // why inserting at deleted not at empty slot because it makes our searches efficient by lessen the lengths of probing to trail.
            keys[index] = authentication_code;
            status[index] = occupied;
            return true;
        }
    }
    if(address_of_first_deleted_slot != -1) { // While probing it finds a deleted slot but couldn't find any empty slot in the table.
        keys[address_of_first_deleted_slot] = authentication_code;
        status[address_of_first_deleted_slot] = occupied;
        return true;
    }
    return false;
}

bool key_removal(int authentication_code) {
   int index = iskey_available(authentication_code);
   if (index == -1) return false;
   status[index] = deleted;
   return true;
}

void key_search(int authentication_code) {
    int found = iskey_available(authentication_code);
    cout << "Searching... " << authentication_code << "\n" << authentication_code << (found == -1 ? " Transaction not available in the system" : " Transaction available in the system") << "\n";
}

int main() {
    int initial[] = {22,33,44,55,66,77};
    for(int code : initial) key_insertion(code);
    key_search(55);
    key_search(77);
    key_removal(33);
    key_search(66);
    key_insertion(88);
    int key = 55;
    cout << "Duplicate "<< key << " accepted? "  << (key_insertion(key) ? "Yes" : "No") << "\n";
    key_removal(44);
    key_insertion(99);
    for(int i = 0; i < table_size ; i++) {
        cout << i << ": ";
        if(status[i] == occupied) cout << keys[i];
        else if(status[i] == deleted) cout << "Deleted";
        else cout << "Empty";
        cout << "\n";
    }
}