"""NEXUS AIRPORT - Tkinter GUI.

Python only draws the screen. All flight data and all logic stay in the
C++ program (main.cpp), which runs in the background with the --gui option.
"""
import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox, ttk

# Colours
NAVY = "#0b1a33"
PANEL = "#13294b"
LIGHT_BLUE = "#7cc8ff"
HOVER = "#2563a8"
WHITE = "#f4f9ff"
GREEN = "#4ade80"
RED = "#ff7a7a"

FOLDER = os.path.dirname(os.path.abspath(__file__))
BACKEND = os.path.join(FOLDER, "nexus.exe" if os.name == "nt" else "nexus")


class Backend:
    """Talks to the C++ program through its input and output."""

    def __init__(self):
        flags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        self.process = subprocess.Popen(
            [BACKEND, "--gui"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace",
            creationflags=flags)

    def send(self, command, *values):
        """Send one command and return the reply lines (split by TAB)."""
        line = "\t".join([command] + [str(v) for v in values])
        self.process.stdin.write(line + "\n")
        self.process.stdin.flush()

        reply = []
        while True:
            answer = self.process.stdout.readline()
            if answer == "":
                raise OSError("The C++ backend stopped unexpectedly.")
            answer = answer.rstrip("\n")
            if answer == "END":
                return reply
            reply.append(answer.split("\t"))

    def close(self):
        try:
            self.process.stdin.write("EXIT\n")
            self.process.stdin.close()
            self.process.wait(timeout=3)
        except (OSError, subprocess.TimeoutExpired):
            self.process.kill()


def rows_from(reply):
    return [parts[1:] for parts in reply if parts[0] == "ROW"]


def message_from(reply):
    return [parts[1] for parts in reply if parts[0] == "MSG"]


def is_number(text, low, high):
    return text.isascii() and text.isdigit() and low <= int(text) <= high


class NexusApp:
    def __init__(self, root, backend):
        self.root = root
        self.backend = backend

        root.title("NEXUS AIRPORT")
        root.geometry("1050x620")
        root.minsize(900, 560)
        root.configure(bg=NAVY)
        root.protocol("WM_DELETE_WINDOW", self.exit_app)

        self.build_header()
        self.build_sidebar()
        self.build_main_area()
        self.show_all()
        self.refresh_runways()

    # ---------- Screen layout ----------
    def build_header(self):
        header = tk.Frame(self.root, bg=PANEL, pady=12)
        header.pack(side="top", fill="x")
        tk.Label(header, text="✈  NEXUS AIRPORT", bg=PANEL, fg=LIGHT_BLUE,
                 font=("Segoe UI", 22, "bold")).pack()
        tk.Label(header, text="Smart Airport Management & Runway Simulation System",
                 bg=PANEL, fg=WHITE, font=("Segoe UI", 11)).pack()

    def build_sidebar(self):
        sidebar = tk.Frame(self.root, bg=PANEL, padx=12, pady=8)
        sidebar.pack(side="left", fill="y", padx=(12, 0), pady=12)

        buttons = [
            ("Register Flight", self.open_register),
            ("Show All Flights", self.show_all),
            ("Search Flight", self.open_search),
            ("Landing Queue", self.show_landing),
            ("Takeoff Queue", self.show_takeoff),
            ("Emergency Queue", self.show_emergency),
            ("Process Next Flight", self.process_next),
            ("Runway Status", self.open_runways),
            ("Completed History", self.show_history),
            ("Exit", self.exit_app),
        ]
        for text, command in buttons:
            self.make_button(sidebar, text, command).pack(fill="x", pady=4)

    def make_button(self, parent, text, command):
        button = tk.Button(
            parent, text=text, command=command, width=20, pady=5,
            bg=LIGHT_BLUE, fg=NAVY, activebackground=HOVER,
            activeforeground=WHITE, relief="flat", cursor="hand2",
            font=("Segoe UI", 10, "bold"))
        return button

    def build_main_area(self):
        main = tk.Frame(self.root, bg=NAVY, padx=12, pady=12)
        main.pack(side="left", fill="both", expand=True)

        # Runway cards
        cards = tk.Frame(main, bg=NAVY)
        cards.pack(fill="x")
        self.runway_labels = []
        for number in (1, 2):
            label = tk.Label(cards, bg=PANEL, fg=WHITE, pady=10,
                             font=("Segoe UI", 13, "bold"))
            label.pack(side="left", fill="x", expand=True, padx=4)
            self.runway_labels.append(label)

        self.title_label = tk.Label(main, bg=NAVY, fg=LIGHT_BLUE, anchor="w",
                                    font=("Segoe UI", 15, "bold"))
        self.title_label.pack(fill="x", pady=(14, 6))

        # Message bar (packed before the table so it is always visible)
        self.status_label = tk.Label(
            main, text="Welcome! Register a flight to begin.", bg=PANEL,
            fg=WHITE, anchor="w", justify="left", padx=10, pady=8,
            font=("Segoe UI", 10))
        self.status_label.pack(side="bottom", fill="x", pady=(8, 0))

        # Table
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Treeview", background=PANEL, fieldbackground=PANEL,
                        foreground=WHITE, rowheight=28, font=("Segoe UI", 10))
        style.configure("Treeview.Heading", background=LIGHT_BLUE,
                        foreground=NAVY, font=("Segoe UI", 10, "bold"))
        style.map("Treeview", background=[("selected", HOVER)])

        frame = tk.Frame(main, bg=NAVY)
        frame.pack(fill="both", expand=True)
        columns = ("no", "id", "airline", "type", "fuel", "emergency", "status")
        headings = ("No.", "Flight ID", "Airline", "Operation", "Fuel",
                    "Emergency", "Status")
        widths = (50, 90, 180, 100, 70, 90, 100)
        self.table = ttk.Treeview(frame, columns=columns, show="headings")
        for column, heading, width in zip(columns, headings, widths):
            self.table.heading(column, text=heading)
            self.table.column(column, width=width, anchor="center")
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        self.table.pack(side="left", fill="both", expand=True)

    # ---------- Helpers ----------
    def ask_backend(self, command, *values):
        try:
            return self.backend.send(command, *values)
        except OSError as error:
            messagebox.showerror("Backend error", str(error))
            return []

    def set_status(self, text, colour=WHITE):
        self.status_label.config(text=text, fg=colour)

    def fill_table(self, title, rows, empty_text):
        self.title_label.config(text=title)
        self.table.delete(*self.table.get_children())
        for number, row in enumerate(rows, start=1):
            flight_id, airline, kind, fuel, emergency, status = row
            self.table.insert("", "end", values=(
                number, flight_id, airline, kind, fuel + "%", emergency, status))
        if rows:
            self.set_status(f"{len(rows)} flight(s) shown.")
        else:
            self.set_status(empty_text)

    def refresh_runways(self):
        for parts in self.ask_backend("RUNWAYS"):
            number, state = int(parts[1]), parts[2]
            colour = GREEN if state == "Available" else RED
            self.runway_labels[number - 1].config(
                text=f"Runway {number}:  {state}", fg=colour)

    def make_window(self, title):
        window = tk.Toplevel(self.root)
        window.title(title)
        window.configure(bg=NAVY, padx=20, pady=15)
        window.resizable(False, False)
        window.transient(self.root)
        window.grab_set()
        return window

    def make_label(self, parent, text):
        return tk.Label(parent, text=text, bg=NAVY, fg=WHITE,
                        font=("Segoe UI", 10))

    # ---------- Table buttons ----------
    def show_all(self):
        rows = rows_from(self.ask_backend("ALL"))
        self.fill_table("All Flights (Linked List)", rows, "No flights registered.")

    def show_landing(self):
        rows = rows_from(self.ask_backend("LANDING"))
        self.fill_table("Landing Queue (FIFO)", rows,
                        "No normal landing requests are waiting.")

    def show_takeoff(self):
        rows = rows_from(self.ask_backend("TAKEOFF"))
        self.fill_table("Takeoff Queue (FIFO)", rows,
                        "No normal takeoff requests are waiting.")

    def show_emergency(self):
        rows = rows_from(self.ask_backend("EMERGENCY"))
        self.fill_table("Emergency Flights (Priority Queue: lowest fuel first)",
                        rows, "No emergency flights are waiting.")

    def show_history(self):
        rows = rows_from(self.ask_backend("HISTORY"))
        self.fill_table("Completed History (Stack: newest first)", rows,
                        "No completed flights yet.")

    def process_next(self):
        lines = message_from(self.ask_backend("PROCESS"))
        self.show_all()
        self.refresh_runways()
        done = "Flight operation completed!" in lines
        self.set_status("  |  ".join(lines), GREEN if done else RED)

    # ---------- Register ----------
    def open_register(self):
        window = self.make_window("Register Flight")
        id_var = tk.StringVar()
        airline_var = tk.StringVar()
        type_var = tk.StringVar(value="Landing")
        fuel_var = tk.StringVar()
        emergency_var = tk.IntVar(value=0)

        self.make_label(window, "Flight ID").grid(row=0, column=0, sticky="w", pady=5)
        first = tk.Entry(window, textvariable=id_var, width=25)
        first.grid(row=0, column=1, pady=5)
        self.make_label(window, "Airline Name").grid(row=1, column=0, sticky="w", pady=5)
        tk.Entry(window, textvariable=airline_var, width=25).grid(row=1, column=1)
        self.make_label(window, "Operation").grid(row=2, column=0, sticky="w", pady=5)
        ttk.Combobox(window, textvariable=type_var, values=("Landing", "Takeoff"),
                     state="readonly", width=22).grid(row=2, column=1)
        self.make_label(window, "Fuel Level (0-100)").grid(row=3, column=0, sticky="w", pady=5)
        tk.Entry(window, textvariable=fuel_var, width=25).grid(row=3, column=1)
        tk.Checkbutton(window, text="Emergency flight", variable=emergency_var,
                       bg=NAVY, fg=WHITE, selectcolor=PANEL,
                       activebackground=NAVY, activeforeground=WHITE
                       ).grid(row=4, column=1, sticky="w", pady=5)

        def submit():
            flight_id = id_var.get().strip()
            # split/join removes tabs and extra spaces from the name
            airline = " ".join(airline_var.get().split())
            fuel = fuel_var.get().strip()

            if not is_number(flight_id, 1, 999999999):
                messagebox.showerror("Invalid input",
                                     "Flight ID must be a positive number (max 9 digits).",
                                     parent=window)
                return
            if airline == "":
                messagebox.showerror("Invalid input", "Enter the airline name.",
                                     parent=window)
                return
            if not is_number(fuel, 0, 100):
                messagebox.showerror("Invalid input",
                                     "Fuel level must be a number from 0 to 100.",
                                     parent=window)
                return

            operation = 1 if type_var.get() == "Landing" else 2
            lines = message_from(self.ask_backend(
                "REGISTER", int(flight_id), airline, operation,
                int(fuel), emergency_var.get()))
            result = lines[-1] if lines else "No reply from backend."

            # The C++ code checks for duplicate IDs
            if result.endswith("Flight registered successfully!"):
                window.destroy()
                self.show_all()
                self.set_status(result, GREEN)
            else:
                # Remove the console prompt printed before the message
                result = result.replace("Enter Flight ID: ", "")
                messagebox.showerror("Not registered", result, parent=window)

        self.make_button(window, "Register", submit).grid(
            row=5, column=0, columnspan=2, pady=(10, 0))
        first.focus_set()

    # ---------- Search ----------
    def open_search(self):
        window = self.make_window("Search Flight")
        id_var = tk.StringVar()
        self.make_label(window, "Flight ID").grid(row=0, column=0, padx=(0, 10))
        entry = tk.Entry(window, textvariable=id_var, width=20)
        entry.grid(row=0, column=1)

        def submit():
            flight_id = id_var.get().strip()
            if not is_number(flight_id, 1, 999999999):
                messagebox.showerror("Invalid input",
                                     "Flight ID must be a positive number (max 9 digits).",
                                     parent=window)
                return
            rows = rows_from(self.ask_backend("SEARCH", flight_id))
            if not rows:
                messagebox.showinfo("Search", "Flight not found.", parent=window)
                return
            window.destroy()
            self.fill_table("Search Result", rows, "")

        self.make_button(window, "Search", submit).grid(
            row=1, column=0, columnspan=2, pady=(12, 0))
        entry.focus_set()

    # ---------- Runways ----------
    def open_runways(self):
        window = self.make_window("Runway Status")
        self.refresh_runways()

        def change(number, choice):
            # choice: 1 = Available, 2 = Busy (same as the C++ menu)
            lines = message_from(self.ask_backend("SET_RUNWAY", number, choice))
            self.refresh_runways()
            state = "Available" if choice == 1 else "Busy"
            if lines and lines[-1].endswith("Runway status updated."):
                self.set_status(f"Runway {number} is now {state}.", GREEN)
            else:
                self.set_status("Runway status was not changed.", RED)

        for number in (1, 2):
            self.make_label(window, f"Runway {number}").grid(
                row=number - 1, column=0, padx=(0, 10), pady=6)
            self.make_button(window, "Set Available",
                             lambda n=number: change(n, 1)).grid(
                row=number - 1, column=1, padx=4)
            self.make_button(window, "Set Busy",
                             lambda n=number: change(n, 2)).grid(
                row=number - 1, column=2, padx=4)

        self.make_button(window, "Close", window.destroy).grid(
            row=2, column=0, columnspan=3, pady=(12, 0))

    def exit_app(self):
        self.backend.close()
        self.root.destroy()


def main():
    root = tk.Tk()
    try:
        backend = Backend()
    except OSError:
        root.withdraw()
        messagebox.showerror(
            "Backend not found",
            "Compile main.cpp first (double-click run.bat).")
        sys.exit(1)
    NexusApp(root, backend)
    root.mainloop()


if __name__ == "__main__":
    main()
