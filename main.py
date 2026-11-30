import tkinter as tk

from environment import GridEnvironment
from human_agents import JohnConnor
from t800_guardian import T800Guardian


class TestThreat:
    def __init__(self, position):
        self.position = position
        self.alive = True


class SimulationApp:
    COLORS = {
        "background": "#101820", "header": "#172635",
        "panel": "#203246", "text": "#DCE6F0",
        "white": "#FFFFFF", "blue": "#6FA8DC",
        "green": "#77BFA3", "good": "#43B581",
        "warning": "#E5A83B", "danger": "#E74C3C",
        "john": "#39B6E8", "guardian": "#A78BFA",
    }

    def __init__(self, root):
        self.root = root
        self.root.title("Terminator 2: Judgment Day")
        self.root.geometry("1280x900")
        self.root.minsize(1150, 780)
        self.root.configure(bg=self.COLORS["background"])

        self.cell_size = 28
        self.reset_agents()
        self.running = False
        self.after_id = None
        self.last_action = "Simulation ready"

        self.build_interface()
        self.update_display()
        for message in (
            "Simulation environment initialised.",
            "John Connor entered the environment.",
            "T-800 Guardian activated.",
        ):
            self.add_log(message)

    def reset_agents(self):
        self.environment = GridEnvironment(cell_size=self.cell_size)
        self.john = JohnConnor(self.environment)
        self.guardian = T800Guardian(self.environment, self.john)
        self.threat_position = None
        self.test_threat = None

    def frame(self, parent, color=None, **kwargs):
        return tk.Frame(parent, bg=color or self.COLORS["panel"], **kwargs)

    def label(self, parent, text, *, color="text", size=9, bold=False, **kwargs):
        return tk.Label(
            parent, text=text, bg=kwargs.pop("bg", self.COLORS["panel"]),
            fg=self.COLORS.get(color, color),
            font=("Arial", size, "bold" if bold else "normal"), **kwargs
        )

    def section(self, parent, title, *, color="blue", padx=12, pady=10, **pack):
        panel = self.frame(parent, padx=padx, pady=pady)
        panel.pack(fill="x", padx=12, pady=6, **pack)
        self.label(panel, title, color=color, size=10, bold=True).pack(anchor="w")
        return panel

    def build_interface(self):
        self.build_header()
        main = self.frame(self.root, self.COLORS["background"])
        main.pack(fill="both", expand=True, padx=18, pady=14)

        map_panel = self.frame(main)
        map_panel.pack(side="left", fill="both", expand=True, padx=(0, 14))
        self.label(map_panel, "SIMULATION ENVIRONMENT", size=12, bold=True).pack(
            anchor="w", padx=15, pady=12
        )
        self.canvas = tk.Canvas(
            map_panel,
            width=self.environment.columns * self.cell_size,
            height=self.environment.rows * self.cell_size,
            bg=self.COLORS["background"], highlightthickness=0,
        )
        self.canvas.pack(padx=12, pady=(0, 10))
        self.create_terrain_legend(map_panel)

        side = self.frame(main, width=340)
        side.pack(side="right", fill="y")
        side.pack_propagate(False)
        self.create_agent_panel(side)
        self.create_guardian_panel(side)
        self.create_control_panel(side)
        self.create_log_panel(side)
        self.build_footer()

    def build_header(self):
        header = self.frame(self.root, self.COLORS["header"], height=75)
        header.pack(fill="x")
        header.pack_propagate(False)
        self.label(header, "TERMINATOR 2", color="white", size=22, bold=True).pack(
            side="left", padx=22, pady=15
        )
        self.label(header, "JUDGMENT DAY SIMULATION", color="blue", bold=True).pack(
            side="left", pady=24
        )

    def build_footer(self):
        footer = self.frame(self.root, self.COLORS["header"], height=32)
        footer.pack(fill="x", side="bottom")
        footer.pack_propagate(False)
        self.label(footer, "SIMULATION STATUS", color="blue", size=8, bold=True).pack(
            side="left", padx=15, pady=7
        )
        self.footer_status = self.label(footer, "READY", color="green", size=8, bold=True)
        self.footer_status.pack(side="left")

    def create_terrain_legend(self, parent):
        panel = self.frame(parent, padx=10, pady=8)
        panel.pack(fill="x", padx=12, pady=(0, 12))
        self.label(panel, "TERRAIN AND AGENT LEGEND", color="blue", size=9, bold=True).pack(
            anchor="w", pady=(0, 5)
        )
        items = [
            ("Ground", "#D9E2D0"), ("Road", "#777777"), ("Building", "#455A64"),
            ("Restricted", "#C65D5D"), ("Hazard", "#E5A83B"), ("Safe zone", "#77BFA3"),
            ("John Connor", self.COLORS["john"]),
            ("T-800 Guardian", self.COLORS["guardian"]), ("Test threat", self.COLORS["danger"]),
        ]
        grid = self.frame(panel)
        grid.pack(fill="x")
        for index, (name, color) in enumerate(items):
            item = self.frame(grid)
            item.grid(row=index // 3, column=index % 3, sticky="w", padx=5, pady=4)
            tk.Label(item, text="  ", bg=color, width=2).pack(side="left", padx=(0, 5))
            self.label(item, name, size=8).pack(side="left")

    def create_value_label(self, parent, attribute, text, *, color="text", bold=False, pady=2):
        widget = self.label(parent, text, color=color, bold=bold)
        widget.pack(anchor="w", pady=pady)
        setattr(self, attribute, widget)
        return widget

    def create_progress(self, parent, attribute):
        canvas = tk.Canvas(parent, width=280, height=12, bg="#34495E", highlightthickness=0)
        canvas.pack(anchor="w")
        setattr(self, attribute, canvas)

    def create_agent_panel(self, parent):
        panel = self.section(parent, "HUMAN AGENT", pady=10)
        self.label(panel, "JOHN CONNOR", color="white", size=16, bold=True).pack(
            anchor="w", pady=(5, 2)
        )
        self.create_value_label(panel, "health_label", "Health: 100 / 100", pady=(5, 3))
        self.create_progress(panel, "health_canvas")
        self.create_value_label(panel, "state_label", "Behaviour: Seeking Safety", color="green", bold=True, pady=(8, 3))
        for attr, text in (
            ("position_label", "Position: (10, 2)"),
            ("distance_label", "Distance travelled: 0"),
            ("threat_label", "Threat: Not detected"),
        ):
            self.create_value_label(panel, attr, text)

    def create_guardian_panel(self, parent):
        panel = self.section(parent, "GUARDIAN AGENT", color="guardian", pady=10)
        self.label(panel, "T-800 GUARDIAN", color="white", size=16, bold=True).pack(
            anchor="w", pady=(5, 2)
        )
        self.create_value_label(panel, "guardian_health_label", "Health: 150 / 150", pady=(5, 3))
        self.create_progress(panel, "guardian_health_canvas")
        self.create_value_label(panel, "energy_label", "Energy: 100 / 100", pady=(8, 3))
        self.create_progress(panel, "energy_canvas")
        self.create_value_label(panel, "guardian_state_label", "Action: Following", color="guardian", bold=True,
                                pady=(8, 3))
        for attr, text in (
                ("protection_label", "Protection: Guarding"),
                ("guardian_position_label", "Position: (10, 3)"),
                ("guardian_distance_label", "Distance travelled: 0"),
                ("guardian_threat_label", "Detected agents: 0"),
        ):
            self.create_value_label(panel, attr, text)

    def create_control_panel(self, parent):
        panel = self.section(parent, "SIMULATION CONTROLS", pady=10)
        buttons = (
            ("START", self.start_simulation, "#287A60"),
            ("PAUSE", self.pause_simulation, "#A56D35"),
            ("STEP", self.step_simulation, "#356A9A"),
            ("TEST THREAT", self.toggle_threat, "#A94444"),
            ("RESET", self.reset_simulation, "#566573"),
        )
        for title, command, color in buttons:
            tk.Button(
                panel, text=title, command=command, font=("Arial", 9, "bold"),
                fg="white", bg=color, activebackground=color,
                activeforeground="white", relief="flat", cursor="hand2",
                padx=10, pady=6,
            ).pack(fill="x", pady=2)

    def create_log_panel(self, parent):
        panel = self.section(parent, "SIMULATION EVENT LOG", pady=10, expand=True)
        frame = self.frame(panel, self.COLORS["background"])
        frame.pack(fill="both", expand=True)
        scrollbar = tk.Scrollbar(frame)
        scrollbar.pack(side="right", fill="y")
        self.event_log = tk.Text(
            frame, height=7, bg=self.COLORS["background"], fg=self.COLORS["text"],
            font=("Consolas", 9), relief="flat", wrap="word", state="disabled",
            yscrollcommand=scrollbar.set,
        )
        self.event_log.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.event_log.yview)

    def add_log(self, message):
        self.event_log.configure(state="normal")
        self.event_log.insert("end", message + "\n")
        self.event_log.see("end")
        self.event_log.configure(state="disabled")

    def draw_agent(self, position, color, marker):
        row, col = position
        x = col * self.cell_size + self.cell_size // 2
        y = row * self.cell_size + self.cell_size // 2
        self.canvas.create_oval(x - 11, y - 11, x + 11, y + 11,
                                fill=color, outline="white", width=2)
        self.canvas.create_text(x, y, text=marker, fill="white", font=("Arial", 8, "bold"))

    def draw_map(self):
        self.canvas.delete("all")
        self.environment.draw(self.canvas)
        if self.john.alive:
            self.draw_agent(self.john.position, self.COLORS["john"], "J")
        if self.guardian.alive:
            self.draw_agent(self.guardian.position, self.COLORS["guardian"], "800")
        if self.threat_position is not None:
            self.draw_agent(self.threat_position, self.COLORS["danger"], "T")

    @staticmethod
    def health_color(value, high, medium):
        return "#43B581" if value > high else "#E5A83B" if value > medium else "#E74C3C"

    def draw_bar(self, canvas, value, maximum, color):
        canvas.delete("all")
        if maximum > 0:
            width = 280 * max(0, min(1, value / maximum))
            canvas.create_rectangle(0, 0, width, 12, fill=color, outline="")

    @staticmethod
    def display_state(value):
        return value.replace("_", " ").title()

    def update_display(self):
        self.draw_map()
        john = self.john
        guardian = self.guardian

        self.health_label.config(text=f"Health: {john.health} / {john.max_health}")
        self.draw_bar(self.health_canvas, john.health, john.max_health,
                      self.health_color(john.health, 50, 20))
        self.state_label.config(text=f"Behaviour: {self.display_state(john.state)}")
        john_state_color = (
            "#43B581" if john.state == "safe" else
            "#E5A83B" if john.state in ("evading", "searching_for_safety") else
            "#E74C3C" if john.state == "eliminated" else "#77BFA3"
        )
        self.state_label.config(fg=john_state_color)
        self.position_label.config(text=f"Position: {john.position}")
        self.distance_label.config(text=f"Distance travelled: {john.distance_travelled}")
        detected = john.detected_threat is not None
        self.threat_label.config(
            text="Threat: Detected" if detected else "Threat: Not detected",
            fg="#E57373" if detected else "#77BFA3",
        )

        self.guardian_health_label.config(
            text=f"Health: {guardian.health} / {guardian.max_health}"
        )
        self.draw_bar(self.guardian_health_canvas, guardian.health, guardian.max_health,
                      self.health_color(guardian.health, 75, 30))
        self.energy_label.config(text=f"Energy: {guardian.energy} / {guardian.max_energy}")
        self.draw_bar(self.energy_canvas, guardian.energy, guardian.max_energy, "#6FA8DC")
        self.guardian_state_label.config(
            text=f"Action: {self.display_state(guardian.action_state)}",
            fg="#E74C3C" if not guardian.alive else
            "#E5A83B" if guardian.current_target is not None else "#A78BFA",
        )
        self.protection_label.config(
            text=f"Protection: {self.display_state(guardian.protection_state)}"
        )
        self.guardian_position_label.config(text=f"Position: {guardian.position}")
        self.guardian_distance_label.config(
            text=f"Distance travelled: {guardian.distance_travelled}"
        )
        self.guardian_threat_label.config(
            text=f"Detected agents: {len(guardian.detected_agents)}"
        )

        if self.running:
            status, color = "RUNNING", "#43B581"
        elif not john.alive:
            status, color = "JOHN ELIMINATED", "#E74C3C"
        elif not guardian.alive:
            status, color = "GUARDIAN ELIMINATED", "#E74C3C"
        else:
            status, color = "PAUSED", "#77BFA3"
        self.footer_status.config(text=status, fg=color)

    def step_simulation(self):
        if not self.john.alive:
            self.add_log("John Connor is eliminated.")
            return
        if not self.guardian.alive:
            self.add_log("T-800 Guardian is eliminated.")

        john_action = self.john.update(self.threat_position)
        guardian_action = self.guardian.update(self.test_threat)
        self.last_action = f"John: {john_action}, T-800: {guardian_action}"

        john_messages = {
            "moving_to_safety": "John moved towards the safe zone.",
            "evading_threat": "John changed position to evade the threat.",
            "waiting": "John is waiting for a safe route.",
            "no_safe_escape": "John could not find a safe escape.",
            "movement_blocked": "John's movement was blocked.",
            "eliminated": "John Connor has been eliminated.",
        }
        guardian_messages = {
            "following": "T-800 is following John Connor.",
            "protecting": "T-800 is positioning itself to protect John.",
            "intercepting": "T-800 is attempting to intercept the threat.",
            "holding_position": "T-800 is holding its protective position.",
            "waiting": "T-800 is waiting for a suitable movement.",
            "no_path": "T-800 could not find a path to its target.",
            "movement_blocked": "T-800 movement was blocked.",
            "eliminated": "T-800 Guardian has been eliminated.",
            "john_eliminated": "T-800 has lost its human protection target.",
        }
        self.add_log(john_messages.get(john_action, john_action))
        self.add_log(guardian_messages.get(guardian_action, guardian_action))
        self.update_display()

    def start_simulation(self):
        if not self.john.alive or not self.guardian.alive or self.running:
            return
        self.running = True
        self.update_display()
        self.add_log("Simulation started.")
        self.after_id = self.root.after(700, self.auto_step)

    def auto_step(self):
        self.after_id = None
        if not self.running:
            return
        self.step_simulation()
        if self.running and self.john.alive and self.guardian.alive:
            self.after_id = self.root.after(700, self.auto_step)
        else:
            self.running = False
            self.update_display()

    def pause_simulation(self):
        if self.running:
            self.running = False
            if self.after_id is not None:
                self.root.after_cancel(self.after_id)
                self.after_id = None
            self.add_log("Simulation paused.")
            self.update_display()

    def toggle_threat(self):
        if self.threat_position is None:
            self.threat_position = (10, 4)
            self.test_threat = TestThreat(self.threat_position)
            self.add_log("Test threat activated.")
        else:
            self.threat_position = None
            self.test_threat = None
            self.add_log("Test threat deactivated.")
        self.update_display()

    def reset_simulation(self):
        self.running = False
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.reset_agents()
        self.last_action = "Simulation reset"
        self.event_log.configure(state="normal")
        self.event_log.delete("1.0", "end")
        self.event_log.configure(state="disabled")
        for message in (
                "Simulation reset.",
                "John Connor returned to his starting position.",
                "T-800 Guardian reactivated.",
        ):
            self.add_log(message)
        self.update_display()

def main():
    root = tk.Tk()
    SimulationApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()