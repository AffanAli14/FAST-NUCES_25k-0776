# include "iostream"
# include "string"
using namespace std;


struct Student {
    string student_name, course_enrolledIn;
};

struct Node {
    Student data;
    Node* next;
    Node(Student s) : data(s),next(NULL) {} 
};

struct Queue {
    Node *front = nullptr , *rear = nullptr;
    
    void enqueue (Student s) {
        Node * n = new Node(s);
        if (rear) rear->next = n;
        else front = n;
        rear = n;
    }

    bool empty() {
        return front == nullptr;
    }

    Student dequeue() {
        Student s = front->data;
        Node* old = front;
        front = front->next;
        if(!front) {
            rear = nullptr;
        }
        delete old;
        return s;
    }
};

struct Stack {
    Node *top = NULL;

    void push(Student s) {
        Node* n = new Node(s);
        n->next = top; // link the new node to the head which is top
        top = n ; //  advance the top over new node inorder to make it new head of the list
    }

    bool empty() {
        return top == NULL;
    }

    Student pop() {
        Student s = top->data;
        Node * old = top;
        top = top->next;
        delete old;
        return s;
    }

    void display () {
        while(!empty()) {
            Student s = pop ();
            cout << s.student_name << " (" << s.course_enrolledIn << ") \n"; 
        }
    }
};

int main () {
    Queue examination_room;
    Stack data_structures, coal , data_science;
    
    Student s[] = {
        {"Ali" , "DS"},
        {"Sara" , "COAL"},
        {"Ahmed" , "DS"},
        {"Hira" , "Data Science"}
    };

    for (Student x : s) examination_room.enqueue(x);

    while(!examination_room.empty()) {
        Student s = examination_room.dequeue();
        if(s.course_enrolledIn == "DS") data_structures.push(s);
        else if(s.course_enrolledIn == "COAL") coal.push(s);
        else data_science.push(s);
    }

    cout << "Data Structures stack top to bottom : \n";
    data_structures.display();
    cout << "COAL stack top to bottom : \n";
    coal.display();
    cout << "Data Science stack top to bottom : \n";
    data_science.display();

    return 0;
}