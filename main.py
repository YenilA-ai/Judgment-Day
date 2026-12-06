import tkinter as tk
import random

from environment import GridEnvironment
from human_agents import JohnConnor
from t800_guardian import T800Guardian
from t1000_adversarial import T1000Adversarial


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
        "john": "#39B6E8", "guardian": "#A78BFA", "t1000": "#E74C3C",
    }

    WINDOW_WIDTH = 1400
    WINDOW_HEIGHT = 950

    MIN_WINDOW_WIDTH = 1200
    MIN_WINDOW_HEIGHT = 800

    SIDE_PANEL_WIDTH = 420
    SIDE_PANEL_POSITION = "right"

    PROGRESS_BAR_WIDTH = 350

    # MAP SETTINGS
    MAP_CELL_SIZE = 26

    def __init__(self, root):
        self.root = root
        self.root.title("Terminator 2: Judgment Day")
        self.root.geometry(
            f"{self.WINDOW_WIDTH}x{self.WINDOW_HEIGHT}"
        )
        self.root.minsize(
            self.MIN_WINDOW_WIDTH,
            self.MIN_WINDOW_HEIGHT
        )
        self.root.configure(bg=self.COLORS["background"])
        self.cell_size = self.MAP_CELL_SIZE
        self.reset_agents()
        self.guardian_recharging = False
        self.simulation_step = 0
        self.simulation_duration_steps = 0
        self.john_survival_steps = 0
        self.encounter_count = 0
        self.successful_evasions = 0
        self.john_was_detecting_t1000 = False
        self.hazard_trapped_turns = {"john": 0, "guardian": 0}
        self.hazard_inside_previous = {"john": False, "guardian": False}
        self.decision_history = []
        self.running = False
        self.after_id = None
        self.outcome = None
        self.last_action = "Simulation ready"
        self.build_interface()
        self.update_display()
        for message in (
            "Simulation environment initialised.",
            "John Connor entered the environment.",
            "T-800 Guardian activated.",
            "T-1000 Adversary activated.",
            "T-1000 can create temporary liquid-metal duplicates. D markers are decoys.",
        ):
            self.add_log(message)

    def get_random_spawn_positions(self):
        safe_zone_positions = [
            (row, col)
            for row in range(self.environment.rows)
            for col in range(self.environment.columns)
            if self.environment.get_terrain(row, col) == "safe"
        ]

        spawn_positions = [
            (row, col)
            for row in range(self.environment.rows)
            for col in range(self.environment.columns)
            if self.environment.is_walkable(row, col)
            and self.environment.get_terrain(row, col) != "safe"
            and all(
                abs(row - safe_row) + abs(col - safe_col) >= 6
                for safe_row, safe_col in safe_zone_positions
            )
        ]

        random.shuffle(spawn_positions)
        selected_positions = []

        for position in spawn_positions:
            if all(
                abs(position[0] - chosen[0]) + abs(position[1] - chosen[1]) >= 5
                for chosen in selected_positions
            ):
                selected_positions.append(position)

                if len(selected_positions) == 3:
                    return selected_positions

        raise RuntimeError("Could not find three suitable agent spawn positions")

    def reset_agents(self):
        self.environment = GridEnvironment(cell_size=self.cell_size)
        john_position, guardian_position, t1000_position = (
            self.get_random_spawn_positions()
        )

        self.john = JohnConnor(
            self.environment,
            start_position=john_position
        )
        self.guardian = T800Guardian(
            self.environment,
            self.john,
            start_position=guardian_position
        )
        self.t1000 = T1000Adversarial(
            self.environment,
            self.john,
            self.guardian,
            start_position=t1000_position
        )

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
        self.canvas.pack(padx=12, pady=(0, 8))
        self.create_decision_monitor(map_panel)
        self.create_decision_history_panel(map_panel)
        self.create_terrain_legend(map_panel)

        side = self.frame(
            main,
            width=self.SIDE_PANEL_WIDTH
        )
        side.pack(
            side=self.SIDE_PANEL_POSITION,
            fill="y"
        )
        side.pack_propagate(False)
        self.create_agent_panel(side)
        self.create_guardian_panel(side)
        self.create_t1000_panel(side)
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
        self.step_counter_label = self.label(
            footer, "STEP: 000", color="white", size=8, bold=True
        )
        self.step_counter_label.pack(side="right", padx=15)
        self.survival_time_label = self.label(
            footer, "JOHN SURVIVAL: 000 TURNS",
            color="green", size=8, bold=True
        )
        self.survival_time_label.pack(side="right", padx=12)
        self.duration_label = self.label(
            footer, "DURATION: 000 TURNS",
            color="white", size=8, bold=True
        )
        self.duration_label.pack(side="right", padx=12)
        self.encounter_label = self.label(
            footer, "ENCOUNTERS: 0",
            color="white", size=8, bold=True
        )
        self.encounter_label.pack(side="right", padx=12)
        self.evasion_label = self.label(
            footer, "EVASIONS: 0",
            color="white", size=8, bold=True
        )
        self.evasion_label.pack(side="right", padx=12)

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
            ("T-800 Guardian", self.COLORS["guardian"]), ("T-1000 Adversary", self.COLORS["t1000"]),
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
        canvas = tk.Canvas(
            parent,
            width=self.PROGRESS_BAR_WIDTH,
            height=12,
            bg="#34495E",
            highlightthickness=0
        )
        canvas.pack(anchor="w")
        setattr(self, attribute, canvas)

    def draw_bar(self, canvas, value, maximum, color):
        canvas.delete("all")

        if maximum > 0:
            available_width = canvas.winfo_width()
            if available_width <= 1:
                available_width = self.PROGRESS_BAR_WIDTH

            width = available_width * max(
                0, min(1, value / maximum)
            )

            canvas.create_rectangle(
                0, 0, width, 12,
                fill=color,
                outline=""
            )

    def create_agent_panel(self, parent):
        panel = self.section(parent, "HUMAN AGENT", pady=10)
        self.label(panel, "JOHN CONNOR", color="white", size=16, bold=True).pack(
            anchor="w", pady=(5, 2)
        )
        self.create_value_label(panel, "health_label", "Health: 100 / 100", pady=(5, 3))
        self.create_progress(panel, "health_canvas")
        self.create_value_label(panel, "state_label", "Behaviour: Seeking Safety", color="green", bold=True, pady=(8, 3))
        for attr, text in (
            ("position_label", "Position: Random"),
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
        self.create_value_label(panel, "guardian_state_label", "Action: Following", color="guardian", bold=True, pady=(8, 3))
        for attr, text in (
            ("protection_label", "Protection: Guarding"),
            ("guardian_position_label", "Position: Random"),
            ("guardian_distance_label", "Distance travelled: 0"),
            ("guardian_threat_label", "Detected agents: 0"),
        ):
            self.create_value_label(panel, attr, text)

    def create_t1000_panel(self, parent):
        panel = self.section(parent, "ADVERSARIAL AGENT", color="danger", pady=8)
        self.label(panel, "T-1000 ADVERSARY", color="white", size=15, bold=True).pack(
            anchor="w", pady=(4, 2)
        )
        self.create_value_label(panel, "t1000_health_label", "Health: 120 / 120", pady=(4, 2))
        self.create_progress(panel, "t1000_health_canvas")
        self.create_value_label(panel, "t1000_state_label", "Action: Searching", color="danger", bold=True, pady=(6, 2))
        for attr, text in (
            ("t1000_position_label", "Position: Random"),
            ("t1000_distance_label", "Distance travelled: 0"),
            ("t1000_detection_label", "Detected agents: 0"),
            ("t1000_strategy_label", "Strategy: Exploring"),
            ("t1000_abilities_label", "Abilities: Ready"),
        ):
            self.create_value_label(panel, attr, text, pady=1)

    def create_decision_monitor(self, parent):
        panel = self.section(
            parent,
            "AI DECISION MONITOR AND PERFORMANCE",
            color="blue",
            padx=10,
            pady=6
        )

        cards = self.frame(panel)
        cards.pack(fill="x", expand=True, pady=(5, 0))

        self.john_decision_label = self.label(
            cards,
            "JOHN CONNOR\\nWaiting for decision",
            size=8,
            wraplength=260,
            justify="left",
            anchor="nw"
        )
        self.john_decision_label.grid(
            row=0, column=0, sticky="nw", padx=(0, 12), pady=2
        )

        self.guardian_decision_label = self.label(
            cards,
            "T-800 GUARDIAN\\nWaiting for decision",
            size=8,
            wraplength=260,
            justify="left",
            anchor="nw"
        )
        self.guardian_decision_label.grid(
            row=0, column=1, sticky="nw", padx=12, pady=2
        )

        self.t1000_decision_label = self.label(
            cards,
            "T-1000 ADVERSARY\\nWaiting for decision",
            size=8,
            wraplength=260,
            justify="left",
            anchor="nw"
        )
        self.t1000_decision_label.grid(
            row=0, column=2, sticky="nw", padx=(12, 0), pady=2
        )

        for column in range(3):
            cards.grid_columnconfigure(
                column,
                weight=1,
                uniform="decision_cards"
            )

        cards.bind("<Configure>", self.resize_decision_cards)

    def resize_decision_cards(self, event):
        card_width = max(170, (event.width // 3) - 28)

        self.john_decision_label.configure(wraplength=card_width)
        self.guardian_decision_label.configure(wraplength=card_width)
        self.t1000_decision_label.configure(wraplength=card_width)

    def create_decision_history_panel(self, parent):
        panel = self.section(
            parent,
            "AI DECISION HISTORY",
            color="blue",
            padx=10,
            pady=5
        )

        history_frame = self.frame(panel, self.COLORS["background"])
        history_frame.pack(fill="x", expand=True, pady=(4, 0))

        scrollbar = tk.Scrollbar(history_frame)
        scrollbar.pack(side="right", fill="y")

        self.decision_history_text = tk.Text(
            history_frame,
            height=5,
            bg=self.COLORS["background"],
            fg=self.COLORS["text"],
            font=("Consolas", 8),
            relief="flat",
            wrap="word",
            state="disabled",
            yscrollcommand=scrollbar.set
        )
        self.decision_history_text.pack(
            side="left",
            fill="both",
            expand=True
        )
        scrollbar.config(command=self.decision_history_text.yview)

        self.decision_history_text.configure(state="normal")
        self.decision_history_text.insert(
            "end",
            "Decision history will appear here after the simulation starts."
        )
        self.decision_history_text.configure(state="disabled")

    def record_decision_history(self):
        agents = (
            ("JOHN", self.john, self.john.state),
            ("T-800", self.guardian, self.guardian.action_state),
            ("T-1000", self.t1000, self.t1000.action_state),
        )

        for name, agent, fallback_action in agents:
            decision = getattr(agent, "last_decision", None)

            if isinstance(decision, dict):
                action = decision.get("action", fallback_action)
                score = decision.get("score", "N/A")
                reason = decision.get("reason", "No reason recorded.")
            else:
                action = fallback_action
                score = "N/A"
                reason = "This agent did not provide a scored decision."

            entry = (
                f"Step {self.simulation_step:03d} | {name} | "
                f"Action: {action} | Score: {score} | Reason: {reason}"
            )
            self.decision_history.append(entry)

        self.decision_history = self.decision_history[-60:]

        self.decision_history_text.configure(state="normal")
        self.decision_history_text.delete("1.0", "end")
        self.decision_history_text.insert(
            "end",
            "\n".join(self.decision_history)
        )
        self.decision_history_text.see("end")
        self.decision_history_text.configure(state="disabled")

    def clear_decision_history(self):
        self.simulation_step = 0
        self.decision_history.clear()

        self.decision_history_text.configure(state="normal")
        self.decision_history_text.delete("1.0", "end")
        self.decision_history_text.insert(
            "end",
            "Decision history will appear here after the simulation starts."
        )
        self.decision_history_text.configure(state="disabled")

    @staticmethod
    def format_performance_summary(agent, agent_name):
        engine = getattr(agent, "decision_engine", None)
        if engine is None:
            return "Performance: Evaluation data unavailable."

        summary = engine.get_evaluation_summary(agent_name)
        if summary is None:
            return "Performance: No decisions recorded yet."

        action_counts = summary.get("action_counts", {})
        if action_counts:
            action_text = ", ".join(
                f"{action}: {count}"
                for action, count in action_counts.items()
            )
        else:
            action_text = "No actions recorded"

        metrics = summary.get("metrics", {})
        if metrics:
            visible_metrics = list(metrics.items())[:4]
            metric_text = ", ".join(
                f"{name.replace('_', ' ')}: {value:.1f}"
                for name, value in visible_metrics
            )
            remaining = len(metrics) - len(visible_metrics)
            if remaining > 0:
                metric_text += f", +{remaining} more"
        else:
            metric_text = "No extra metrics recorded"

        return (
            f"Performance: {summary['total_decisions']} decisions | "
            f"Average score: {summary['average_score']}\n"
            f"Actions: {action_text}\n"
            f"Metrics: {metric_text}"
        )

    @staticmethod
    def format_decision(agent, fallback_action, agent_name):
        decision = getattr(agent, "last_decision", None)

        if not isinstance(decision, dict):
            decision_text = (
                f"Action: {fallback_action}. "
                "Detailed decision score and reasoning are not available "
                "from this agent yet."
            )
        else:
            action = decision.get("action", fallback_action)
            score = decision.get("score", "N/A")
            reason = decision.get("reason", "No reason recorded.")
            decision_text = (
                f"Action: {action} | Score: {score}\n"
                f"Reason: {reason}"
            )

        performance_text = SimulationApp.format_performance_summary(
            agent, agent_name
        )
        return f"{decision_text}\n{performance_text}"

    def update_decision_monitor(self):
        self.john_decision_label.config(
            text="JOHN CONNOR\n" + self.format_decision(
                self.john, self.john.state, "John Connor"
            )
        )
        self.guardian_decision_label.config(
            text="T-800 GUARDIAN\n" + self.format_decision(
                self.guardian, self.guardian.action_state, "T-800 Guardian"
            )
        )
        self.t1000_decision_label.config(
            text="T-1000 ADVERSARY\n" + self.format_decision(
                self.t1000, self.t1000.action_state, "T-1000 Adversary"
            )
        )

    def create_control_panel(self, parent):
        panel = self.section(parent, "SIMULATION CONTROLS", pady=10)
        buttons = (
            ("START", self.start_simulation, "#287A60"),
            ("PAUSE", self.pause_simulation, "#A56D35"),
            ("STEP", self.step_simulation, "#356A9A"),
            ("TOGGLE T-1000", self.toggle_t1000, "#A94444"),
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
        marker_radius = max(11, int(self.cell_size * 0.38))
        marker_font_size = max(8, int(self.cell_size * 0.29))

        self.canvas.create_oval(
            x - marker_radius, y - marker_radius,
            x + marker_radius, y + marker_radius,
            fill=color, outline="white", width=2
        )
        self.canvas.create_text(
            x, y, text=marker, fill="white",
            font=("Arial", marker_font_size, "bold")
        )

    def draw_map(self):
        self.canvas.delete("all")
        self.environment.draw(self.canvas)
        if self.john.alive:
            self.draw_agent(self.john.position, self.COLORS["john"], "J")
        if self.guardian.alive:
            self.draw_agent(self.guardian.position, self.COLORS["guardian"], "800")
        if self.t1000.alive:
            for duplicate_position in self.t1000.get_decoy_positions():
                self.draw_agent(duplicate_position, "#AAB7B8", "D")
            marker = "M" if self.t1000.camouflaged else "T"
            marker_color = "#AAB7B8" if self.t1000.camouflaged else self.COLORS["t1000"]
            self.draw_agent(self.t1000.position, marker_color, marker)
        trapped_status = []
        if self.hazard_trapped_turns["john"] > 0:
            trapped_status.append(f"JOHN TRAPPED: {self.hazard_trapped_turns['john']}")
        if self.hazard_trapped_turns["guardian"] > 0:
            trapped_status.append(f"T-800 TRAPPED: {self.hazard_trapped_turns['guardian']}")
        if trapped_status:
            width = self.environment.columns * self.cell_size
            self.canvas.create_rectangle(
                25, 18, width - 25, 62,
                fill="#7B241C", outline="#F5B041", width=2
            )
            self.canvas.create_text(
                width // 2, 40, text="  |  ".join(trapped_status),
                fill="#FFFFFF", font=("Arial", 13, "bold")
            )

        if self.outcome:
            width = self.environment.columns * self.cell_size
            height = self.environment.rows * self.cell_size
            self.canvas.create_rectangle(
                25, height // 2 - 42, width - 25, height // 2 + 42,
                fill="#101820", outline="#FFFFFF", width=2
            )
            self.canvas.create_text(
                width // 2, height // 2, text=self.outcome,
                fill="#43B581" if self.outcome == "JOHN IS SAFE" else "#E74C3C",
                font=("Arial", 20, "bold")
            )

    @staticmethod
    def health_color(value, high, medium):
        return "#43B581" if value > high else "#E5A83B" if value > medium else "#E74C3C"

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
        energy_text = f"Energy: {guardian.energy} / {guardian.max_energy}"
        if self.guardian_recharging:
            energy_text += " (Recharging)"
        self.energy_label.config(text=energy_text)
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

        t1000 = self.t1000
        self.t1000_health_label.config(
            text=f"Health: {t1000.health} / {t1000.max_health}"
        )
        self.draw_bar(
            self.t1000_health_canvas, t1000.health, t1000.max_health,
            self.health_color(t1000.health, 60, 25),
        )
        self.t1000_state_label.config(
            text=f"Action: {self.display_state(t1000.action_state)}",
            fg="#E74C3C" if t1000.alive else "#777777",
        )
        self.t1000_position_label.config(text=f"Position: {t1000.position}")
        self.t1000_distance_label.config(
            text=f"Distance travelled: {t1000.distance_travelled}"
        )
        self.t1000_detection_label.config(
            text=f"Detected agents: {len(t1000.detected_agents)}"
        )
        self.t1000_strategy_label.config(
            text=f"Strategy: {self.display_state(t1000.strategy_state)}"
        )
        if t1000.camouflaged:
            camouflage_status = f"Mimicry: Active ({t1000.camouflage_turns_remaining})"
        elif t1000.camouflage_cooldown > 0:
            camouflage_status = f"Mimicry cooldown: {t1000.camouflage_cooldown}"
        else:
            camouflage_status = "Mimicry: Ready"
        burst_status = "Speed burst: Ready" if t1000.speed_burst_cooldown == 0 else f"Speed burst cooldown: {t1000.speed_burst_cooldown}"
        regen_status = "Regenerating" if t1000.health < t1000.max_health else "Regeneration: Full"
        if t1000.duplicate_turns_remaining > 0:
            duplicate_status = f"Duplicates: Active ({t1000.duplicate_turns_remaining})"
        elif t1000.duplication_cooldown > 0:
            duplicate_status = f"Duplicates cooldown: {t1000.duplication_cooldown}"
        else:
            duplicate_status = "Duplicates: Ready"
        self.t1000_abilities_label.config(
            text=(
                f"Abilities: {camouflage_status} | {burst_status} | "
                f"{regen_status} | {duplicate_status}"
            )
        )

        if self.outcome:
            status, color = self.outcome, "#E74C3C" if self.outcome.startswith("YOU FAILED") else "#43B581"
        elif any(turns > 0 for turns in self.hazard_trapped_turns.values()):
            status, color = "HAZARD TRAP ACTIVE", "#E74C3C"
        elif self.running:
            status, color = "RUNNING", "#43B581"
        elif not john.alive:
            status, color = "JOHN ELIMINATED", "#E74C3C"
        elif not guardian.alive:
            status, color = "GUARDIAN ELIMINATED", "#E74C3C"
        elif not self.t1000.alive:
            status, color = "T-1000 DEACTIVATED", "#E5A83B"
        else:
            status, color = "PAUSED", "#77BFA3"
        self.footer_status.config(text=status, fg=color)
        self.step_counter_label.config(
            text=f"STEP: {self.simulation_step:03d}"
        )
        self.duration_label.config(
            text=f"DURATION: {self.simulation_duration_steps:03d} TURNS"
        )
        self.survival_time_label.config(
            text=f"JOHN SURVIVAL: {self.john_survival_steps:03d} TURNS"
        )
        self.encounter_label.config(text=f"ENCOUNTERS: {self.encounter_count}")
        self.evasion_label.config(text=f"EVASIONS: {self.successful_evasions}")
        self.update_decision_monitor()

    def show_outcome(self, message):
        if self.outcome is not None:
            return
        self.outcome = message
        self.running = False
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.add_log(message)
        self.update_display()

    def check_outcome(self):
        if not self.john.alive or not self.guardian.alive:
            self.show_outcome("YOU FAILED, TRY AGAIN")
            return True

        if not self.t1000.alive and self.t1000.health <= 0:
            self.show_outcome("JOHN IS SAFE")
            return True

        john_is_in_safe_zone = (
            self.environment.get_terrain(*self.john.position) == "safe"
        )
        john_detected = False
        if self.t1000.alive:
            john_detected, _ = self.t1000.perceive()

        if john_is_in_safe_zone and not john_detected:
            self.show_outcome("JOHN IS SAFE")
            return True

        return False

    def update_encounter_metrics(self):
        # Use John's actual AI perception result rather than estimating detection
        # from distance. This keeps the metrics consistent with the agent panel.
        threat_detected = (
            self.john.alive
            and self.t1000.alive
            and self.john.detected_threat is not None
        )

        if threat_detected and not self.john_was_detecting_t1000:
            self.encounter_count += 1
            self.add_log("ENCOUNTER: John detected a threat.")

        elif (
            self.john_was_detecting_t1000
            and not threat_detected
            and self.john.alive
            and self.t1000.alive
        ):
            self.successful_evasions += 1
            self.add_log("EVASION: John is no longer detecting the threat.")

        self.john_was_detecting_t1000 = threat_detected

    def resolve_combat(self):
        if not self.guardian.alive or not self.t1000.alive:
            return

        distance = abs(self.guardian.position[0] - self.t1000.position[0]) + abs(
            self.guardian.position[1] - self.t1000.position[1]
        )
        if distance > 1:
            return

        if not self.guardian_recharging and self.guardian.energy > 0:
            self.t1000.take_damage(20)
            self.guardian.energy = max(0, self.guardian.energy - 5)
            self.guardian.action_state = "attacking"
            self.add_log("T-800 attacks the T-1000. T-1000 loses 20 health.")

        if self.t1000.alive:
            damage, morphing = self.t1000.use_morphing_strike()
            self.guardian.take_damage(damage)
            if morphing:
                self.add_log(
                    f"T-1000 uses a morphing strike. T-800 loses {damage} health."
                )
            else:
                self.add_log(
                    f"T-1000 counterattacks the T-800. T-800 loses {damage} health."
                )

    def is_in_hazard(self, agent):
        return (
            agent.alive
            and self.environment.get_terrain(*agent.position) == "hazard"
        )

    def process_agent_hazards(self):
        """Apply individual hazard effects without freezing the whole simulation."""
        trapped_at_start = {
            "john": self.hazard_trapped_turns["john"] > 0,
            "guardian": self.hazard_trapped_turns["guardian"] > 0,
        }

        if trapped_at_start["john"] and self.john.alive:
            self.john.take_damage(5)
            self.hazard_trapped_turns["john"] -= 1
            self.add_log(
                f"HAZARD: John is trapped and loses 5 health. "
                f"{self.hazard_trapped_turns['john']} turns remain."
            )
            if self.hazard_trapped_turns["john"] == 0:
                self.john.state = "seeking_safety"
                self.john.action_state = "ready"
                self.add_log("John has escaped the hazard trap.")

        if trapped_at_start["guardian"] and self.guardian.alive:
            self.guardian.take_damage(3)
            self.hazard_trapped_turns["guardian"] -= 1
            self.add_log(
                f"HAZARD: T-800 is trapped and loses 3 health. "
                f"{self.hazard_trapped_turns['guardian']} turns remain."
            )
            if self.hazard_trapped_turns["guardian"] == 0:
                self.guardian.action_state = "ready"
                self.add_log("T-800 has escaped the hazard trap.")

        # T-1000 is never immobilised, but takes damage on every turn it remains
        # inside a hazard tile.
        if self.is_in_hazard(self.t1000):
            self.t1000.take_damage(5)
            self.add_log(
                f"HAZARD: T-1000 takes 5 damage while inside the hazard zone. "
                f"Remaining health: {self.t1000.health}."
            )

        # Trap John and T-800 only when they newly enter a hazard tile.
        for key, agent, name in (
            ("john", self.john, "John"),
            ("guardian", self.guardian, "T-800"),
        ):
            inside_now = self.is_in_hazard(agent)
            entered_hazard = inside_now and not self.hazard_inside_previous[key]
            if entered_hazard and self.hazard_trapped_turns[key] == 0:
                self.hazard_trapped_turns[key] = 4
                trapped_at_start[key] = True
                agent.action_state = "trapped"
                if key == "john":
                    agent.state = "trapped"
                self.add_log(
                    f"HAZARD: {name} entered the zone and is trapped for 4 turns."
                )
            self.hazard_inside_previous[key] = inside_now

        return trapped_at_start

    def step_simulation(self):
        if self.outcome is not None:
            return

        self.simulation_step += 1
        self.simulation_duration_steps += 1
        if self.john.alive:
            self.john_survival_steps += 1

        trapped_at_start = self.process_agent_hazards()
        if not self.john.alive or not self.guardian.alive:
            self.check_outcome()
            self.record_decision_history()
            self.update_display()
            return

        if self.guardian.energy <= 0 or self.guardian_recharging:
            self.guardian.last_decision = None
        if not self.john.alive or not self.guardian.alive:
            self.check_outcome()
            return

        t1000_action = self.t1000.update() if self.t1000.alive else "eliminated"
        john_threat = None
        if self.t1000.alive:
            visible_threats = self.t1000.get_decoy_positions()
            if not self.t1000.camouflaged:
                visible_threats.append(self.t1000.position)
            if visible_threats:
                john_threat = min(
                    visible_threats,
                    key=lambda position: (
                        abs(self.john.position[0] - position[0])
                        + abs(self.john.position[1] - position[1])
                    ),
                )
        if trapped_at_start["john"]:
            john_action = "trapped"
        else:
            john_action = self.john.update(john_threat)

        guardian_action = "recharging"
        if self.guardian.alive and trapped_at_start["guardian"]:
            guardian_action = "trapped"
        elif self.guardian.alive:
            if self.guardian.energy <= 0 or self.guardian_recharging:
                if not self.guardian_recharging:
                    self.guardian_recharging = True
                    self.guardian.action_state = "recharging"
                    self.add_log("T-800 is recharging. It will remain in place until fully charged.")

                self.guardian.action_state = "recharging"
                self.guardian.recharge_energy(10)
                guardian_action = "recharging"

                if self.guardian.energy >= self.guardian.max_energy:
                    self.guardian.energy = self.guardian.max_energy
                    self.guardian_recharging = False
                    self.guardian.action_state = "ready"
                    self.add_log("T-800 energy is fully restored. It is tracking John again.")
            else:
                guardian_action = self.guardian.update(
                    self.t1000 if self.t1000.alive else None
                )

        self.resolve_combat()
        self.update_encounter_metrics()

        messages = {
            "searching": "T-1000 is searching the environment for John.",
            "pursuing": "T-1000 is pursuing John Connor.",
            "flanking": "T-1000 is changing its route around the guardian.",
            "replanning": "T-1000 is selecting an alternative route.",
            "attacking": "T-1000 is attacking John Connor.",
            "camouflaged": "T-1000 is using mimicry camouflage while pursuing John.",
            "speed_burst": "T-1000 uses a liquid-metal speed burst.",
            "waiting": "T-1000 is waiting for a reachable route.",
            "recharging": "T-800 is recharging and staying in its current position.",
            "trapped": "Agent is temporarily trapped in the hazard zone.",
            "eliminated": "T-1000 has been eliminated.",
            "target_eliminated": "T-1000 has lost its target.",
            "moving_to_safety": "John moved towards the safe zone.",
            "evading_threat": "John changed position to evade the threat.",
            "no_safe_escape": "John could not find a safe escape.",
            "following": "T-800 is following John Connor.",
            "protecting": "T-800 is positioning itself to protect John.",
            "intercepting": "T-800 is attempting to intercept the threat.",
            "holding_position": "T-800 is holding its protective position.",
            "no_path": "T-800 could not find a path to its target.",
            "john_eliminated": "T-800 has lost its human protection target.",
        }
        for action in (t1000_action, john_action, guardian_action):
            self.add_log(messages.get(action, action))
        for ability_event in self.t1000.ability_events:
            self.add_log(ability_event)

        self.record_decision_history()
        self.update_display()
        self.check_outcome()

    def start_simulation(self):
        if self.outcome is not None or not self.john.alive or not self.guardian.alive or not self.t1000.alive or self.running:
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
        if self.running and self.outcome is None and self.john.alive and self.guardian.alive and self.t1000.alive:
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

    def toggle_t1000(self):
        self.pause_simulation()

        if self.t1000.alive:
            self.t1000.alive = False
            self.t1000.action_state = "deactivated"
            self.t1000.duplicate_positions = []
            self.t1000.duplicate_turns_remaining = 0
            self.add_log("T-1000 adversary deactivated.")
        else:
            if self.t1000.health <= 0:
                self.t1000.health = self.t1000.max_health

            self.t1000.alive = True
            self.t1000.action_state = "searching"
            self.t1000.pursuit_state = "searching"
            self.t1000.strategy_state = "exploring"
            self.add_log("T-1000 adversary reactivated.")

        self.update_display()

    def reset_simulation(self):
        self.running = False
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        self.reset_agents()
        self.guardian_recharging = False
        self.simulation_step = 0
        self.simulation_duration_steps = 0
        self.john_survival_steps = 0
        self.encounter_count = 0
        self.successful_evasions = 0
        self.john_was_detecting_t1000 = False
        self.hazard_trapped_turns = {"john": 0, "guardian": 0}
        self.hazard_inside_previous = {"john": False, "guardian": False}
        self.outcome = None
        self.last_action = "Simulation reset"
        self.clear_decision_history()
        self.event_log.configure(state="normal")
        self.event_log.delete("1.0", "end")
        self.event_log.configure(state="disabled")
        for message in (
            "Simulation reset.",
            f"John Connor randomly spawned at {self.john.position}.",
            f"T-800 Guardian randomly spawned at {self.guardian.position}.",
            f"T-1000 Adversary randomly spawned at {self.t1000.position}.",
        ):
            self.add_log(message)
        self.update_display()


def main():
    root = tk.Tk()
    SimulationApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
