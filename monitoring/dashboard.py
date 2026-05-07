import tkinter as tk

class SystemDashboard:
    def __init__(self, metrics_collector, algorithm_name="Round-Robin"):
        self.metrics = metrics_collector
        self.algorithm_name = algorithm_name
        
        # 1. Setup the main popup window
        self.root = tk.Tk()
        self.root.title("GPU Cluster Monitor")
        self.root.geometry("650x450")
        self.root.configure(bg="#1e1e2e") # Deep dark mode

        self.worker_labels = {}
        self.setup_ui()

    def setup_ui(self):
        # --- HEADER SECTION ---
        title = tk.Label(self.root, text="System Administrator Dashboard", 
                         font=("Arial", 16, "bold"), bg="#1e1e2e", fg="white")
        title.pack(pady=(15, 0))

        # Show the Load Balancing Algorithm
        algo_label = tk.Label(self.root, text=f"Active Algorithm: {self.algorithm_name}", 
                              font=("Courier", 12, "italic"), bg="#1e1e2e", fg="#f9e2af")
        algo_label.pack(pady=(0, 15))

        # --- WORKER CARDS ---
        initial_data = self.metrics.get_system_snapshot()

        for snap in initial_data:
            frame = tk.Frame(self.root, bg="#313244", bd=0, relief="flat", padx=10, pady=10)
            frame.pack(fill="x", padx=20, pady=5)
            
            # Create the dynamic text label for this worker
            label = tk.Label(frame, text="", font=("Courier", 11), bg="#313244", fg="#a6e3a1", justify="left")
            label.pack(anchor="w")
            
            self.worker_labels[snap['worker_id']] = label

    def update_data(self):
        """Fetches fresh data and updates the UI."""
        current_data = self.metrics.get_system_snapshot()

        for snap in current_data:
            wid = snap['worker_id']
            
            # Format the active tasks for display (e.g., "[Req-1, Req-2]")
            active_list = snap.get('active_tasks', [])
            tasks_str = f"[{', '.join(active_list)}]" if active_list else "[Idle]"

            # Build the multi-line text block for the dashboard card
            status_text = (
                f"Node: {wid} | {'🟢 ALIVE' if snap['alive'] else '🔴 DEAD'}\n"
                f"Tasks ({snap['active']}/{snap['capacity']}): {tasks_str}\n"
                f"Metrics: {snap['completed']} Done | {snap['failed']} Failed | Avg Latency: {snap['avg_latency']:.2f}s"
            )
            
            if wid in self.worker_labels:
                self.worker_labels[wid].config(text=status_text)

        # Refresh every 300ms for a snappier visual of tasks jumping around
        self.root.after(300, self.update_data)

    def start(self):
        self.update_data()
        self.root.mainloop()