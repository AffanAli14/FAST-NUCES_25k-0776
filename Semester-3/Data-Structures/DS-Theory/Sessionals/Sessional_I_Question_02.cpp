# include "iostream"
using namespace std;

struct Node{
    int digit;
    Node* next;
    Node(int d) : digit(d) , next(nullptr) {}
};

void append(Node*& head , int digit) {
    Node* node = new Node(digit);
    if(!head) {
        head = node; 
        return;
    }
    Node *p = head;
    while(p->next) p = p->next;
    p->next = node;
}

void display(Node *p) {
    while(p) {
        cout << p->digit;
        p = p->next;
    }
    cout << "\n";
}

void reverse(Node*& head) {
    Node *previous = nullptr;
    Node* current = head;

    while(current) {
        Node* ahead = current->next;
        current->next = previous;
        previous = current;
        current = ahead;
    }
    head = previous;
}

Node* adder(Node* left, Node* right) {
    reverse(left); reverse(right);
    Node* result = nullptr;
    int carry = 0;
    while(left || right || carry) {
        int total = carry;
        if(left) {
            total += left->digit;
            left = left->next;
        }
        if(right) {
            total += right->digit;
            right = right->next;
        }
        Node* node = new Node(total % 10);
        node->next = result;
        result = node;
        carry = total / 10;
    }
    return result;
}

int main(){
    Node *a = nullptr; 
    Node *b = NULL;

    for(int x : {1,9,5,6}) append(a,x);
    for(int x : {1,2,3,9}) append(b,x);

    Node* result = adder(a,b);
    display(result);
}