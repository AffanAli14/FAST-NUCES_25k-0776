# include "iostream"
using namespace std;

struct Slot {
    int key;
    int status; //  {0 : empty} , {1 : occupied} , {2 : deleted} 
};

class booking_table {
    Slot* slots;
    int capacity , used;

    int hashing_index(int key,int step) const {
        return ((key % capacity) + step * step) % capacity;
    }

    bool insert_without_resize(int key) {
        int address_of_first_deleted = -1;

        for(int step = 0; step < capacity; step++) {
            int position = hashing_index(key,step);

            if(slots[position].status == 1 &&  slots[position].key == key) return false; // over duplicates
            if(slots[position].status == 2 && address_of_first_deleted == -1) address_of_first_deleted = position; // if no deleted slot remember yet then remember this deleted slot.
            if(slots[position].status == 0) {
                int destination = (address_of_first_deleted == -1) ? position : address_of_first_deleted;
                slots[destination] = {key,1};
                ++used;
                cout << "Inserted - " << key << " at index " << destination << "\n";
                return true;
            }
        }

        if(address_of_first_deleted != -1) {
            slots[address_of_first_deleted] = {key,1};
            ++used;
            cout << "Inserted - " << key << " at deleted index "  << address_of_first_deleted << "\n";
            return true;
        }

        return false;
    }
    
    void expand() {
        Slot* previous_table = slots;
        int previous_table_capacity = capacity;

        capacity = 23;
        used = 0;
        slots = new Slot[capacity] {};

        cout << "Rehashing into 23 slots\n";
        for(int i = 0; i < previous_table_capacity ; ++i) {
            if(previous_table[i].status == 1) insert_without_resize(previous_table[i].key);
        }

        delete[] previous_table;
    }
    public :
    booking_table() : capacity(11) , used(0) {
        slots = new Slot[capacity];
    }

    ~booking_table() {
        delete[] slots;
    }

    bool contains(int key) const {
        for (int step = 0 ; step < capacity ; ++step) {
            int position = hashing_index(key,step);
            if(slots[position].status == 0) return false; // key not in the table
            if(slots[position].status == 1 && slots[position].key == key) return true; // present
        }
        return false;
    }

    void insertion(int key) {
        if(contains(key)) {
            cout << "Duplicate rejected " << key << "\n";
            return;
        }

        if(!insert_without_resize(key)) {
            if(capacity == 11) {
                cout << "Probe cycle before table full; expanding\n";
                expand();
                insert_without_resize(key);
            } else { 
                cout << "Probe sequence cannot place " << key << "\n";
            }
            return;
        }

        if(capacity == 11 && used*10 > capacity * 6) { // used / capacity > 0.60 -> used / capacity > 6 / 10
            expand();
        } // used exceeds 6 then expand()
    }

    void remove(int key) {
        for(int step = 0; step < capacity; ++step) {
            int position = hashing_index(key,step);
            if(slots[position].status == 0) break;
            if(slots[position].status == 1 && slots[position].key == key) {
                slots[position].status = 2;
                -- used;
                cout << "Deleted - " << key << " from " << position << "\n";
                return;
            }
        }
        cout << "Key - " << key << "not found\n";
    }

    void display() const {
        for(int i = 0; i < capacity; ++i) {
            cout << i << ":";
            if(slots[i].status == 0) cout << "Empty";
            else if(slots[i].status == 2) cout << "Deleted";
            else cout << slots[i].key;
            cout << (i + 1 == capacity ? "\n" : " "); 
        }
    }
};

int main() {
    booking_table university_database;

    for(int k : {22,33,44,55,66,77}) university_database.insertion(k);

    university_database.display();
    university_database.remove(33);
    university_database.display();

    university_database.insertion(88);
    university_database.insertion(88);
    university_database.display();

    university_database.insertion(99);
    university_database.display();
    
    return 0;
}