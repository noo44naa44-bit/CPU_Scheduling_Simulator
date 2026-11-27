
import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque

# ==============================
# CPU SCHEDULING SIMULATOR
# ==============================

BG = "#172033"
CARD = "#243149"
ACCENT = "#3B82F6"
GREEN = "#16A34A"
WHITE = "#FFFFFF"

root = tk.Tk()
root.title("CPU Scheduling Simulator")
root.geometry("1150x850")
root.minsize(950, 700)
root.configure(bg=BG)

# ==============================
# FUNCTIONS
# ==============================

def add_process():
    pid = process_id.get().strip()
    at = arrival.get().strip()
    bt = burst.get().strip()
    pr = priority.get().strip()

    if not all([pid, at, bt, pr]):
        messagebox.showerror("Error", "Please fill in all fields!")
        return

    if any(table.set(item, "ID") == pid
           for item in table.get_children()):
        messagebox.showerror("Error", "Process ID already exists!")
        return

    try:
        at = int(at)
        bt = int(bt)
        pr = int(pr)

        if at < 0 or bt <= 0 or pr <= 0:
            raise ValueError

    except ValueError:
        messagebox.showerror(
            "Invalid Input",
            "Arrival must be >= 0, Burst and Priority must be > 0"
        )
        return

    table.insert("", "end", values=(pid, at, bt, pr))

    process_id.delete(0, tk.END)
    arrival.delete(0, tk.END)
    burst.delete(0, tk.END)
    priority.delete(0, tk.END)

    process_id.focus()


def delete_process():
    selected = table.selection()

    if not selected:
        messagebox.showwarning("Warning", "Select a process first!")
        return

    for item in selected:
        table.delete(item)


def clear_all():
    for item in table.get_children():
        table.delete(item)

    results.config(text="Simulation Results Will Appear Here")
    gantt_canvas.delete("all")


def get_processes():
    processes = []

    for index, item in enumerate(table.get_children()):
        values = table.item(item, "values")

        processes.append({
            "id": values[0],
            "arrival": int(values[1]),
            "burst": int(values[2]),
            "priority": int(values[3]),
            "order": index
        })

    return processes


def add_segment(timeline, pid, start, end):
    if end > start:
        timeline.append({
            "id": pid,
            "start": start,
            "end": end
        })


# ==============================
# SJF AND PRIORITY
# NON-PREEMPTIVE
# ==============================

def schedule_non_preemptive(processes, algorithm, overhead):

    remaining = processes.copy()
    timeline = []
    completion = {}
    time = 0
    last_pid = None
    switches = 0

    while remaining:

        ready = [
            p for p in remaining
            if p["arrival"] <= time
        ]

        if not ready:
            next_arrival = min(
                p["arrival"] for p in remaining
            )

            add_segment(timeline, "IDLE", time, next_arrival)
            time = next_arrival
            last_pid = None
            continue

        # Context switching
        if last_pid is not None:
            add_segment(
                timeline, "CS", time, time + overhead
            )
            time += overhead
            switches += 1

            ready = [
                p for p in remaining
                if p["arrival"] <= time
            ]

        if algorithm == "Shortest Job First":
            selected = min(
                ready,
                key=lambda p: (
                    p["burst"],
                    p["arrival"],
                    p["order"]
                )
            )

        else:
            selected = min(
                ready,
                key=lambda p: (
                    p["priority"],
                    p["arrival"],
                    p["order"]
                )
            )

        start = time
        finish = time + selected["burst"]

        add_segment(
            timeline, selected["id"], start, finish
        )

        time = finish
        completion[selected["id"]] = finish
        last_pid = selected["id"]

        remaining.remove(selected)

    return timeline, completion, switches


# ==============================
# ROUND ROBIN
# PREEMPTIVE
# ==============================

def schedule_round_robin(processes, quantum, overhead):

    sorted_processes = sorted(
        processes,
        key=lambda p: (p["arrival"], p["order"])
    )

    remaining = {
        p["id"]: p["burst"] for p in processes
    }

    completion = {}
    timeline = []
    ready_queue = deque()

    time = 0
    index = 0
    last_pid = None
    switches = 0

    while len(completion) < len(processes):

        # Add arrived processes
        while (
            index < len(sorted_processes)
            and sorted_processes[index]["arrival"] <= time
        ):
            ready_queue.append(
                sorted_processes[index]["id"]
            )
            index += 1

        # CPU is idle
        if not ready_queue:
            next_arrival = sorted_processes[index]["arrival"]

            add_segment(timeline, "IDLE", time, next_arrival)
            time = next_arrival
            last_pid = None
            continue

        pid = ready_queue.popleft()

        # Context switching between different processes
        if last_pid is not None and pid != last_pid:

            add_segment(
                timeline, "CS", time, time + overhead
            )

            time += overhead
            switches += 1

            # Add arrivals during context switching
            while (
                index < len(sorted_processes)
                and sorted_processes[index]["arrival"] <= time
            ):
                ready_queue.append(
                    sorted_processes[index]["id"]
                )
                index += 1

        execution_time = min(
            quantum, remaining[pid]
        )

        start = time
        finish = time + execution_time

        add_segment(
            timeline, pid, start, finish
        )

        time = finish
        remaining[pid] -= execution_time

        # Add new arrivals
        while (
            index < len(sorted_processes)
            and sorted_processes[index]["arrival"] <= time
        ):
            ready_queue.append(
                sorted_processes[index]["id"]
            )
            index += 1

        if remaining[pid] > 0:
            ready_queue.append(pid)
        else:
            completion[pid] = time

        last_pid = pid

    return timeline, completion, switches


# ==============================
# CALCULATE RESULTS
# ==============================

def calculate_results(processes, completion):

    results_list = []

    for p in processes:

        pid = p["id"]

        turnaround = completion[pid] - p["arrival"]

        waiting = turnaround - p["burst"]

        results_list.append({
            "id": pid,
            "completion": completion[pid],
            "turnaround": turnaround,
            "waiting": waiting
        })

    avg_waiting = sum(
        r["waiting"] for r in results_list
    ) / len(results_list)

    avg_turnaround = sum(
        r["turnaround"] for r in results_list
    ) / len(results_list)

    return results_list, avg_waiting, avg_turnaround


# ==============================
# DRAW GANTT CHART
# ==============================

def draw_gantt(timeline):

    gantt_canvas.delete("all")

    if not timeline:
        return

    total_time = timeline[-1]["end"]

    scale = max(30, 900 / max(total_time, 1))

    colors = [
        "#3B82F6",
        "#16A34A",
        "#9333EA",
        "#EA580C",
        "#0891B2",
        "#CA8A04"
    ]

    process_colors = {}

    for segment in timeline:

        pid = segment["id"]

        if pid not in ("IDLE", "CS"):
            if pid not in process_colors:
                process_colors[pid] = colors[
                    len(process_colors) % len(colors)
                ]

    self_width = max(1050, int(total_time * scale + 100))

    gantt_canvas.configure(
        scrollregion=(0, 0, self_width, 120)
    )

    for segment in timeline:

        pid = segment["id"]
        start = segment["start"]
        end = segment["end"]

        x1 = 30 + start * scale
        x2 = 30 + end * scale

        if pid == "IDLE":
            color = "#64748B"
        elif pid == "CS":
            color = "#DC2626"
        else:
            color = process_colors[pid]

        gantt_canvas.create_rectangle(
            x1, 25, x2, 75,
            fill=color,
            outline=WHITE,
            width=1
        )

        if x2 - x1 > 20:
            gantt_canvas.create_text(
                (x1 + x2) / 2,
                50,
                text=pid,
                fill=WHITE,
                font=("Arial", 10, "bold")
            )

        gantt_canvas.create_text(
            x1, 90,
            text=str(start),
            fill=WHITE,
            font=("Arial", 9)
        )

    gantt_canvas.create_text(
        30 + total_time * scale,
        90,
        text=str(total_time),
        fill=WHITE,
        font=("Arial", 9)
    )


# ==============================
# RUN SIMULATION
# ==============================

def run_simulation():

    processes = get_processes()

    if not processes:
        messagebox.showwarning(
            "Warning", "Please add processes first!"
        )
        return

    try:
        overhead = int(context_entry.get())

        if overhead < 0:
            raise ValueError

        selected_algorithm = algorithm.get()

        if selected_algorithm == "Round Robin":
            quantum = int(quantum_entry.get())

            if quantum <= 0:
                raise ValueError

            timeline, completion, switches = (
                schedule_round_robin(
                    processes, quantum, overhead
                )
            )

        else:
            timeline, completion, switches = (
                schedule_non_preemptive(
                    processes,
                    selected_algorithm,
                    overhead
                )
            )

    except ValueError:
        messagebox.showerror(
            "Invalid Input",
            "Quantum must be > 0 and Context Switching must be >= 0"
        )
        return

    result_list, avg_waiting, avg_turnaround = (
        calculate_results(processes, completion)
    )

    # Clear old results
    for item in result_table.get_children():
        result_table.delete(item)

    # Display new results
    for r in result_list:
        result_table.insert(
            "", "end",
            values=(
                r["id"],
                r["completion"],
                r["turnaround"],
                r["waiting"]
            )
        )

    results.config(
        text=(
            f"Algorithm: {selected_algorithm}    |    "
            f"Average Waiting Time: {avg_waiting:.2f}    |    "
            f"Average Turnaround Time: {avg_turnaround:.2f}    |    "
            f"Context Switches: {switches}"
        )
    )

    draw_gantt(timeline)

# ==============================
# COMPARE ALL ALGORITHMS
# ==============================

def compare_algorithms():

    processes = get_processes()

    if not processes:
        messagebox.showwarning(
            "Warning",
            "Please add processes first!"
        )
        return

    try:
        quantum = int(quantum_entry.get())
        overhead = int(context_entry.get())

        if quantum <= 0 or overhead < 0:
            raise ValueError

    except ValueError:
        messagebox.showerror(
            "Invalid Input",
            "Quantum must be > 0 and Context Switch >= 0"
        )
        return

    algorithms = [
        "Round Robin",
        "Shortest Job First",
        "Priority"
    ]

    comparison_window = tk.Toplevel(root)
    comparison_window.title("Algorithm Comparison")
    comparison_window.geometry("850x450")
    comparison_window.configure(bg=BG)

    tk.Label(
        comparison_window,
        text="Scheduling Algorithms Comparison",
        font=("Arial", 20, "bold"),
        bg=BG,
        fg=WHITE
    ).pack(pady=20)

    columns = (
        "Algorithm",
        "Average Waiting",
        "Average Turnaround",
        "Context Switches"
    )

    comparison_table = ttk.Treeview(
        comparison_window,
        columns=columns,
        show="headings",
        height=5
    )

    for col in columns:
        comparison_table.heading(col, text=col)
        comparison_table.column(
            col,
            anchor="center",
            width=190
        )

    comparison_table.pack(
        fill="x",
        padx=20,
        pady=15
    )

    results_data = []

    for algo in algorithms:

        if algo == "Round Robin":
            timeline, completion, switches = (
                schedule_round_robin(
                    processes, quantum, overhead
                )
            )

        else:
            timeline, completion, switches = (
                schedule_non_preemptive(
                    processes, algo, overhead
                )
            )

        result_list, avg_wait, avg_turn = (
            calculate_results(
                processes, completion
            )
        )

        results_data.append({
            "algorithm": algo,
            "waiting": avg_wait,
            "turnaround": avg_turn,
            "switches": switches
        })

        comparison_table.insert(
            "",
            "end",
            values=(
                algo,
                f"{avg_wait:.2f}",
                f"{avg_turn:.2f}",
                switches
            )
        )

    best = min(
        results_data,
        key=lambda x: x["waiting"]
    )

    tk.Label(
        comparison_window,
        text=(
            f"Best Algorithm by Waiting Time: "
            f"{best['algorithm']} "
            f"({best['waiting']:.2f})"
        ),
        font=("Arial", 13, "bold"),
        bg=CARD,
        fg="#4ADE80",
        pady=15
    ).pack(fill="x", padx=20, pady=20)



# ==============================
# GUI DESIGN
# ==============================

title = tk.Label(
    root,
    text="CPU Scheduling Simulator",
    font=("Arial", 25, "bold"),
    bg=BG,
    fg=WHITE
)
title.pack(pady=(15, 5))

subtitle = tk.Label(
    root,
    text="Process Management & CPU Scheduling",
    font=("Arial", 11),
    bg=BG,
    fg="#AAB8D0"
)
subtitle.pack(pady=(0, 15))


# INPUT FRAME

input_frame = tk.Frame(
    root, bg=CARD, padx=15, pady=12
)
input_frame.pack(fill="x", padx=25, pady=8)

labels = [
    "Process ID",
    "Arrival Time",
    "Burst Time",
    "Priority"
]

for i, text in enumerate(labels):
    tk.Label(
        input_frame,
        text=text,
        bg=CARD,
        fg=WHITE,
        font=("Arial", 10, "bold")
    ).grid(row=0, column=i, padx=10, pady=5)

process_id = ttk.Entry(input_frame, width=15)
arrival = ttk.Entry(input_frame, width=15)
burst = ttk.Entry(input_frame, width=15)
priority = ttk.Entry(input_frame, width=15)

entries = [process_id, arrival, burst, priority]

for i, entry in enumerate(entries):
    entry.grid(row=1, column=i, padx=10, pady=5)


# PROCESS TABLE

table_frame = tk.Frame(root, bg=BG)
table_frame.pack(fill="x", padx=25, pady=8)

columns = ("ID", "Arrival", "Burst", "Priority")

table = ttk.Treeview(
    table_frame,
    columns=columns,
    show="headings",
    height=4
)

for col in columns:
    table.heading(col, text=col)
    table.column(col, anchor="center", width=180)

table.pack(fill="x")


# SETTINGS FRAME

settings_frame = tk.Frame(root, bg=BG)
settings_frame.pack(pady=10)

tk.Label(
    settings_frame,
    text="Algorithm:",
    bg=BG,
    fg=WHITE,
    font=("Arial", 11, "bold")
).grid(row=0, column=0, padx=8)

algorithm = ttk.Combobox(
    settings_frame,
    values=[
        "Round Robin",
        "Shortest Job First",
        "Priority"
    ],
    state="readonly",
    width=20
)
algorithm.set("Round Robin")
algorithm.grid(row=0, column=1, padx=8)

tk.Label(
    settings_frame,
    text="Time Quantum:",
    bg=BG,
    fg=WHITE
).grid(row=0, column=2, padx=8)

quantum_entry = ttk.Entry(settings_frame, width=7)
quantum_entry.insert(0, "2")
quantum_entry.grid(row=0, column=3, padx=8)

tk.Label(
    settings_frame,
    text="Context Switch:",
    bg=BG,
    fg=WHITE
).grid(row=0, column=4, padx=8)

context_entry = ttk.Entry(settings_frame, width=7)
context_entry.insert(0, "0")
context_entry.grid(row=0, column=5, padx=8)



# ==============================
# BUTTONS
# ==============================

button_frame = tk.Frame(root, bg=BG)
button_frame.pack(pady=10)

tk.Button(
    button_frame,
    text="Add Process",
    bg=ACCENT,
    fg=WHITE,
    width=15,
    command=add_process
).pack(side="left", padx=5)

tk.Button(
    button_frame,
    text="Delete Selected",
    bg="#DC2626",
    fg=WHITE,
    width=15,
    command=delete_process
).pack(side="left", padx=5)

tk.Button(
    button_frame,
    text="Run Simulation",
    bg=GREEN,
    fg=WHITE,
    width=17,
    command=run_simulation
).pack(side="left", padx=5)

tk.Button(
    button_frame,
    text="Compare Algorithms",
    bg="#9333EA",
    fg=WHITE,
    width=18,
    command=compare_algorithms
).pack(side="left", padx=5)

tk.Button(
    button_frame,
    text="Clear All",
    bg="#64748B",
    fg=WHITE,
    width=12,
    command=clear_all
).pack(side="left", padx=5)


# RESULTS SUMMARY

results = tk.Label(
    root,
    text="Simulation Results Will Appear Here",
    bg=CARD,
    fg=WHITE,
    font=("Arial", 11, "bold"),
    pady=15,
    wraplength=1050
)
results.pack(fill="x", padx=25, pady=10)


# RESULTS TABLE

result_title = tk.Label(
    root,
    text="Process Performance Results",
    bg=BG,
    fg=WHITE,
    font=("Arial", 12, "bold")
)
result_title.pack(pady=5)

result_frame = tk.Frame(root, bg=BG)
result_frame.pack(fill="x", padx=25)

result_columns = (
    "Process",
    "Completion Time",
    "Turnaround Time",
    "Waiting Time"
)

result_table = ttk.Treeview(
    result_frame,
    columns=result_columns,
    show="headings",
    height=4
)

for col in result_columns:
    result_table.heading(col, text=col)
    result_table.column(
        col, anchor="center", width=180
    )

result_table.pack(fill="x")


# GANTT CHART

gantt_title = tk.Label(
    root,
    text="Gantt Chart",
    bg=BG,
    fg=WHITE,
    font=("Arial", 13, "bold")
)
gantt_title.pack(pady=(12, 5))

gantt_frame = tk.Frame(root, bg=CARD)
gantt_frame.pack(fill="x", padx=25, pady=5)

gantt_canvas = tk.Canvas(
    gantt_frame,
    bg=CARD,
    height=120,
    highlightthickness=0
)

gantt_scroll = ttk.Scrollbar(
    gantt_frame,
    orient="horizontal",
    command=gantt_canvas.xview
)

gantt_canvas.configure(
    xscrollcommand=gantt_scroll.set
)

gantt_canvas.pack(fill="x")
gantt_scroll.pack(fill="x")


# START APPLICATION

root.mainloop()
