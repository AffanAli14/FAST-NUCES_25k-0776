# include "iostream"
using namespace std;

class Node {
    public :
    int data;
    Node* next;
    Node (int value) {
        data = value;
        next = NULL;
    }
};

class Linked_list {
    Node* head;
    public :
    Linked_list() { head = nullptr;}

    void insert(int value) {
        Node* new_node = new Node(value);
        if(head == NULL) {
            head = new_node;
            return;
        }

        Node* temp = head;
        while(temp->next != NULL) {
            temp = temp->next;
        }

        temp->next = new_node;
    }

    void split(int n) {
        Node* temp = head;
        int sum = 0;

        cout << "Sublists:" << "\n";

        while(temp != nullptr) {
            sum = 0;
            cout << "Sublist: ";

            while(temp != nullptr && sum + temp->data <= n) {
                sum += temp->data;
                cout << temp->data << "->";
                temp = temp->next; 
            }

            if(sum == n) {
                cout << "Sum - " << n << "\n";
            } else {
                cout << "No valid sublist" << endl;
            }
        }
    }
};

int main() {
    Linked_list summing_list;
    int initial[] = {10,5,4,11,3,2,1};
    for (int digit : initial) summing_list.insert(digit);
    int n = 16;
    summing_list.split(16);

    return 0;
}