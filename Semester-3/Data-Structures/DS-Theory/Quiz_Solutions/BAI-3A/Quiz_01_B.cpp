#include <iostream>

using namespace std;

class Node {
public:
    int data;
    Node* next;

    Node(int value) {
        data = value;
        next = NULL;
    }
};

class LinkedList {
private:
    Node* head;

    void detachNode(Node* target) {
        if (head == NULL || target == NULL) return;
        if (head == target) {
            head = head->next;
            target->next = NULL;
            return;
        }
        Node* curr = head;
        while (curr->next != NULL && curr->next != target) {
            curr = curr->next;
        }
        if (curr->next == target) {
            curr->next = target->next;
            target->next = NULL;
        }
    }

public:
    LinkedList() {
        head = NULL;
    }

    void insert(int value) {
        Node* newNode = new Node(value);
        if (head == NULL) {
            head = newNode;
            return;
        }
        Node* temp = head;
        while (temp->next != NULL) {
            temp = temp->next;
        }
        temp->next = newNode;
    }

    void display() {
        Node* temp = head;
        if (temp == NULL) {
            cout << "Empty" << endl;
            return;
        }
        while (temp != NULL) {
            cout << temp->data;
            if (temp->next != NULL) cout << " -> ";
            temp = temp->next;
        }
        cout << endl;
    }

    void split(int n) {
        Node* nodes[30];
        int totalNodes = 0;

        Node* temp = head;
        while (temp != NULL) {
            nodes[totalNodes++] = temp;
            temp = temp->next;
        }

        // 1. Collect all possible combinations (bitmasks) whose sum equals n
        int validMasks[1024];
        int validCount = 0;
        int totalMasks = 1 << totalNodes; // 2^totalNodes

        for (int mask = 1; mask < totalMasks; mask++) {
            int sum = 0;
            for (int i = 0; i < totalNodes; i++) {
                if (mask & (1 << i)) {
                    sum += nodes[i]->data;
                }
            }
            if (sum == n) {
                validMasks[validCount++] = mask;
            }
        }

        // 2. Iteratively pick the largest set of non-overlapping masks (maximizes k)
        int bestCombo[30];
        int maxK = 0;

        for (int start = 0; start < validCount; start++) {
            int currentCombo[30];
            int count = 0;
            int usedBits = 0;

            for (int j = 0; j < validCount; j++) {
                int idx = (start + j) % validCount;
                // Bitwise AND checks if any node in this mask is already used
                if ((usedBits & validMasks[idx]) == 0) {
                    usedBits |= validMasks[idx];
                    currentCombo[count++] = validMasks[idx];
                }
            }

            if (count > maxK) {
                maxK = count;
                for (int c = 0; c < count; c++) {
                    bestCombo[c] = currentCombo[c];
                }
            }
        }

        // 3. Unlink chosen nodes from head and build the k sublists
        Node* sublists[30];
        for (int g = 0; g < maxK; g++) {
            Node* subHead = NULL;
            Node* subTail = NULL;

            for (int i = 0; i < totalNodes; i++) {
                if (bestCombo[g] & (1 << i)) {
                    detachNode(nodes[i]);
                    if (subHead == NULL) {
                        subHead = subTail = nodes[i];
                    } else {
                        subTail->next = nodes[i];
                        subTail = nodes[i];
                    }
                }
            }
            sublists[g] = subHead;
        }

        for (int i = 0; i < maxK; i++) {
            cout << "Sublist_" << i + 1 << ": ";
            Node* curr = sublists[i];
            while (curr != NULL) {
                cout << curr->data;
                if (curr->next != NULL) cout << " -> ";
                curr = curr->next;
            }
            cout << endl;
        }
    }
};

int main() {
    LinkedList summing_list;
    
    int initial[] = {10,5,4,11,3,2,1};
    for (int digit : initial) summing_list.insert(digit);

    int n = 16;
    summing_list.split(n);

    cout << "Remaining Original List (head): ";
    summing_list.display();

    return 0;
}