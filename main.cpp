#include <iostream>
#include <string>
#include <queue>
#include <stack>
#include <limits>
#include <sstream>   // used only by GUI mode
using namespace std;

struct Flight {
    int id;
    string airline;
    string type;
    int fuel;
    bool emergency;
    string status;
    Flight* next;
};

Flight* head = NULL;

queue<int> landingQueue;
queue<int> takeoffQueue;
priority_queue<pair<int, int> > emergencyQueue;
stack<Flight> history;

bool runway[2] = {true, true};

// Find a flight using its ID
Flight* findFlight(int id) {
    Flight* temp = head;

    while (temp != NULL) {
        if (temp->id == id)
            return temp;

        temp = temp->next;
    }

    return NULL;
}

// Register a new flight
void registerFlight() {
    Flight* f = new Flight;

    cout << "\nEnter Flight ID: ";
    cin >> f->id;

    if (findFlight(f->id) != NULL) {
        cout << "Flight ID already exists!\n";
        delete f;
        return;
    }

    cin.ignore(numeric_limits<streamsize>::max(), '\n');

    cout << "Enter Airline Name: ";
    getline(cin, f->airline);

    int choice;
    cout << "1. Landing\n2. Takeoff\n";
    cout << "Enter operation: ";
    cin >> choice;

    if (choice != 1 && choice != 2) {
        cout << "Invalid operation!\n";
        delete f;
        return;
    }

    f->type = (choice == 1) ? "Landing" : "Takeoff";

    cout << "Enter Fuel Level (0-100): ";
    cin >> f->fuel;

    if (f->fuel < 0 || f->fuel > 100) {
        cout << "Invalid fuel level!\n";
        delete f;
        return;
    }

    cout << "Is it an emergency? (1=Yes, 0=No): ";
    cin >> choice;

    if (choice != 0 && choice != 1) {
        cout << "Invalid choice!\n";
        delete f;
        return;
    }

    f->emergency = (choice == 1);
    f->status = "Waiting";
    f->next = NULL;

    // Add flight to linked list
    if (head == NULL) {
        head = f;
    } else {
        Flight* temp = head;

        while (temp->next != NULL)
            temp = temp->next;

        temp->next = f;
    }

    // Add flight to the correct data structure
    if (f->emergency) {
        emergencyQueue.push(
            make_pair(100 - f->fuel, f->id)
        );
    } else if (f->type == "Landing") {
        landingQueue.push(f->id);
    } else {
        takeoffQueue.push(f->id);
    }

    cout << "Flight registered successfully!\n";
}

// Display all registered flights
void displayFlights() {
    Flight* temp = head;

    if (temp == NULL) {
        cout << "\nNo flights registered.\n";
        return;
    }

    cout << "\n--- ALL FLIGHTS ---\n";

    while (temp != NULL) {
        cout << "\nFlight ID: " << temp->id;
        cout << "\nAirline: " << temp->airline;
        cout << "\nOperation: " << temp->type;
        cout << "\nFuel: " << temp->fuel << "%";
        cout << "\nEmergency: "
             << (temp->emergency ? "Yes" : "No");
        cout << "\nStatus: " << temp->status << "\n";

        temp = temp->next;
    }
}

// Display normal landing queue
void displayLandingQueue() {
    queue<int> temp = landingQueue;

    cout << "\n--- LANDING QUEUE ---\n";

    while (!temp.empty()) {
        Flight* f = findFlight(temp.front());

        if (f != NULL && f->status == "Waiting")
            cout << f->id << " - " << f->airline << "\n";

        temp.pop();
    }
}

// Display normal takeoff queue
void displayTakeoffQueue() {
    queue<int> temp = takeoffQueue;

    cout << "\n--- TAKEOFF QUEUE ---\n";

    while (!temp.empty()) {
        Flight* f = findFlight(temp.front());

        if (f != NULL && f->status == "Waiting")
            cout << f->id << " - " << f->airline << "\n";

        temp.pop();
    }
}

// Change runway availability
void manageRunways() {
    cout << "\nRunway 1: "
         << (runway[0] ? "Available" : "Busy");
    cout << "\nRunway 2: "
         << (runway[1] ? "Available" : "Busy");

    int n, choice;

    cout << "\nEnter runway number (1 or 2): ";
    cin >> n;

    if (n < 1 || n > 2) {
        cout << "Invalid runway number!\n";
        return;
    }

    cout << "1. Available\n2. Busy\n";
    cout << "Enter choice: ";
    cin >> choice;

    if (choice == 1)
        runway[n - 1] = true;
    else if (choice == 2)
        runway[n - 1] = false;
    else {
        cout << "Invalid choice!\n";
        return;
    }

    cout << "Runway status updated.\n";
}

// Remove outdated IDs from a normal queue
void cleanQueue(queue<int>& q) {
    while (!q.empty()) {
        Flight* f = findFlight(q.front());

        if (f != NULL && f->status == "Waiting")
            break;

        q.pop();
    }
}

// Schedule and complete the next flight
void processFlight() {
    int r = -1;

    for (int i = 0; i < 2; i++) {
        if (runway[i]) {
            r = i;
            break;
        }
    }

    if (r == -1) {
        cout << "\nNo runway is available!\n";
        return;
    }

    Flight* f = NULL;

    // Emergency flights have first priority
    while (!emergencyQueue.empty()) {
        int id = emergencyQueue.top().second;
        Flight* temp = findFlight(id);

        if (temp != NULL && temp->status == "Waiting") {
            f = temp;
            emergencyQueue.pop();
            break;
        }

        emergencyQueue.pop();
    }

    // Otherwise, process the oldest landing request
    if (f == NULL) {
        cleanQueue(landingQueue);

        if (!landingQueue.empty()) {
            f = findFlight(landingQueue.front());
            landingQueue.pop();
        }
    }

    // If no landing is waiting, process takeoff
    if (f == NULL) {
        cleanQueue(takeoffQueue);

        if (!takeoffQueue.empty()) {
            f = findFlight(takeoffQueue.front());
            takeoffQueue.pop();
        }
    }

    if (f == NULL) {
        cout << "\nNo flights are waiting.\n";
        return;
    }

    cout << "\nRunway " << r + 1 << " assigned to Flight "
         << f->id << "\n";

    cout << f->airline << " - " << f->type << "\n";

    // Simulate the operation
    runway[r] = false;
    f->status = "Completed";
    history.push(*f);
    runway[r] = true;

    cout << "Flight operation completed!\n";
    cout << "Runway " << r + 1 << " is available again.\n";
}

// Display completed flights, newest first
void displayHistory() {
    stack<Flight> temp = history;

    if (temp.empty()) {
        cout << "\nNo completed flights yet.\n";
        return;
    }

    cout << "\n--- COMPLETED FLIGHT HISTORY ---\n";

    while (!temp.empty()) {
        Flight f = temp.top();

        cout << "Flight ID: " << f.id
             << " | Airline: " << f.airline
             << " | Operation: " << f.type << "\n";

        temp.pop();
    }
}

// Search for a flight
void searchFlight() {
    int id;

    cout << "\nEnter Flight ID to search: ";
    cin >> id;

    Flight* f = findFlight(id);

    if (f == NULL) {
        cout << "Flight not found.\n";
        return;
    }

    cout << "\nAirline: " << f->airline;
    cout << "\nOperation: " << f->type;
    cout << "\nFuel: " << f->fuel << "%";
    cout << "\nStatus: " << f->status << "\n";
}

// ==================== GUI MODE ====================
// gui.py sends one command per line. Fields are separated by TAB.
// C++ replies with some lines and finishes with "END".

// Send one flight to the GUI as a table row
void sendRow(const Flight& f) {
    cout << "ROW\t" << f.id << "\t" << f.airline << "\t" << f.type
         << "\t" << f.fuel << "\t" << (f.emergency ? "Yes" : "No")
         << "\t" << f.status << "\n";
}

// Run an existing menu function using input received from the GUI.
// Its printed text is captured and sent back as messages.
void runForGui(void (*action)(), const string& inputText) {
    istringstream input(inputText);
    ostringstream output;

    streambuf* oldIn = cin.rdbuf(input.rdbuf());
    streambuf* oldOut = cout.rdbuf(output.rdbuf());
    cin.clear();

    action();

    cin.rdbuf(oldIn);
    cout.rdbuf(oldOut);
    cin.clear();

    istringstream lines(output.str());
    string line;
    while (getline(lines, line)) {
        if (!line.empty())
            cout << "MSG\t" << line << "\n";
    }
}

// Send waiting flights of a normal queue, front first (FIFO)
void sendQueue(queue<int> temp) {
    while (!temp.empty()) {
        Flight* f = findFlight(temp.front());

        if (f != NULL && f->status == "Waiting")
            sendRow(*f);

        temp.pop();
    }
}

void guiMode() {
    string line;

    while (getline(cin, line)) {
        // Split "COMMAND<TAB>data" into two parts
        size_t tab = line.find('\t');
        string command = line.substr(0, tab);
        string data = (tab == string::npos) ? "" : line.substr(tab + 1);

        // Each remaining TAB means "next input"
        for (size_t i = 0; i < data.size(); i++) {
            if (data[i] == '\t')
                data[i] = '\n';
        }
        data += "\n";

        if (command == "EXIT") {
            break;
        } else if (command == "REGISTER") {
            runForGui(registerFlight, data);
        } else if (command == "SET_RUNWAY") {
            runForGui(manageRunways, data);
        } else if (command == "PROCESS") {
            runForGui(processFlight, data);
        } else if (command == "ALL") {          // Linked List
            for (Flight* t = head; t != NULL; t = t->next)
                sendRow(*t);
        } else if (command == "SEARCH") {
            istringstream input(data);
            int id;
            if (input >> id) {
                Flight* f = findFlight(id);
                if (f != NULL)
                    sendRow(*f);
            }
        } else if (command == "LANDING") {      // Queue
            sendQueue(landingQueue);
        } else if (command == "TAKEOFF") {      // Queue
            sendQueue(takeoffQueue);
        } else if (command == "EMERGENCY") {    // Priority Queue
            priority_queue<pair<int, int> > temp = emergencyQueue;
            while (!temp.empty()) {
                Flight* f = findFlight(temp.top().second);
                if (f != NULL && f->status == "Waiting")
                    sendRow(*f);
                temp.pop();
            }
        } else if (command == "HISTORY") {      // Stack
            stack<Flight> temp = history;
            while (!temp.empty()) {
                sendRow(temp.top());
                temp.pop();
            }
        } else if (command == "RUNWAYS") {
            for (int i = 0; i < 2; i++) {
                cout << "RUNWAY\t" << i + 1 << "\t"
                     << (runway[i] ? "Available" : "Busy") << "\n";
            }
        } else {
            cout << "MSG\tUnknown command.\n";
        }

        cout << "END" << endl;   // endl also flushes the output
    }
}

// Free linked-list memory
void freeFlights() {
    while (head != NULL) {
        Flight* temp = head;
        head = head->next;
        delete temp;
    }
}

int main(int argc, char* argv[]) {
    // "nexus --gui" is used by gui.py. Without it, the console menu runs.
    if (argc > 1 && string(argv[1]) == "--gui") {
        guiMode();
        freeFlights();
        return 0;
    }

    int choice;

    do {
        cout << "\n===== NEXUS AIRPORT =====\n";
        cout << "1. Register Flight\n";
        cout << "2. Display All Flights\n";
        cout << "3. Search Flight\n";
        cout << "4. Display Landing Queue\n";
        cout << "5. Display Takeoff Queue\n";
        cout << "6. Manage Runways\n";
        cout << "7. Process Next Flight\n";
        cout << "8. Display Completed History\n";
        cout << "9. Exit\n";
        cout << "Enter your choice: ";

        if (!(cin >> choice)) {
            cin.clear();
            cin.ignore(numeric_limits<streamsize>::max(), '\n');
            cout << "Please enter a number.\n";
            continue;
        }

        switch (choice) {
            case 1:
                registerFlight();
                break;

            case 2:
                displayFlights();
                break;

            case 3:
                searchFlight();
                break;

            case 4:
                displayLandingQueue();
                break;

            case 5:
                displayTakeoffQueue();
                break;

            case 6:
                manageRunways();
                break;

            case 7:
                processFlight();
                break;

            case 8:
                displayHistory();
                break;

            case 9:
                cout << "Thank you for using Nexus Airport!\n";
                break;

            default:
                cout << "Invalid choice! Try again.\n";
        }

    } while (choice != 9);

    freeFlights();

    return 0;
}
