from collections import deque

from decision_engine import DecisionEngine


class T800Guardian:
    def __init__(self, environment, john, start_position=(10, 3)):
        self.environment = environment
        self.john = john

        self.position = start_position

        self.health = 150
        self.max_health = 150

        self.energy = 100
        self.max_energy = 100

        self.alive = True

        self.detection_range = 8
        self.detected_agents = []

        self.current_target = None
        self.threat_level = "low"

        self.protection_state = "guarding"
        self.action_state = "following"

        self.distance_travelled = 0
        self.last_position = None

        self.decision_engine = DecisionEngine()
        self.last_decision = None

        if not self.environment.is_walkable(*self.position):
            raise ValueError("T-800 starting position is not walkable")

        if self.position == self.john.position:
            raise ValueError("T-800 cannot start in John's position")

    def perceive(self, t1000=None):
        self.detected_agents = []
        self.current_target = None
        self.threat_level = "low"

        if t1000 is None or not t1000.alive:
            return False

        t1000_position = t1000.position

        if not self.environment.in_bounds(*t1000_position):
            return False

        distance = (
            abs(self.position[0] - t1000_position[0])
            + abs(self.position[1] - t1000_position[1])
        )

        if distance <= self.detection_range:
            self.detected_agents.append(t1000)
            self.current_target = t1000

            if distance <= 2:
                self.threat_level = "high"
            elif distance <= 5:
                self.threat_level = "medium"
            else:
                self.threat_level = "low"

            return True

        return False

    def find_path(self, target_position):
        if not self.environment.is_walkable(*target_position):
            return None

        queue = deque([(self.position, [])])
        visited = {self.position}

        while queue:
            current_position, path = queue.popleft()

            if current_position == target_position:
                return path

            for neighbour in self.environment.get_neighbours(*current_position):
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append((neighbour, path + [neighbour]))

        return None

    def choose_protection_position(self):
        if self.current_target is None:
            return self.john.position

        john_row, john_col = self.john.position
        threat_row, threat_col = self.current_target.position

        john_distance = (
            abs(john_row - threat_row)
            + abs(john_col - threat_col)
        )

        possible_positions = self.environment.get_neighbours(
            john_row, john_col
        )

        protection_positions = []

        for position in possible_positions:
            row, col = position

            threat_distance = (
                abs(row - threat_row)
                + abs(col - threat_col)
            )

            if threat_distance < john_distance:
                path = self.find_path(position)

                if path is None:
                    continue

                terrain = self.environment.get_terrain(row, col)
                hazard_penalty = 1 if terrain == "hazard" else 0

                score = (
                    threat_distance,
                    hazard_penalty,
                    len(path)
                )

                protection_positions.append((score, position))

        if not protection_positions:
            return None

        protection_positions.sort(key=lambda item: item[0])
        return protection_positions[0][1]

    def choose_follow_position(self):
        possible_positions = self.environment.get_neighbours(
            *self.john.position
        )

        reachable_positions = []

        for position in possible_positions:
            path = self.find_path(position)

            if path is not None:
                terrain = self.environment.get_terrain(*position)
                hazard_penalty = 1 if terrain == "hazard" else 0
                score = (hazard_penalty, len(path))
                reachable_positions.append((score, position))

        if not reachable_positions:
            return None

        reachable_positions.sort(key=lambda item: item[0])
        return reachable_positions[0][1]

    def evaluate_protection_options(self):
        options = []

        if self.current_target is None:
            return options

        john_row, john_col = self.john.position
        threat_row, threat_col = self.current_target.position

        john_distance = (
            abs(john_row - threat_row)
            + abs(john_col - threat_col)
        )

        possible_positions = self.environment.get_neighbours(
            john_row, john_col
        )

        for position in possible_positions:
            row, col = position

            threat_distance = (
                abs(row - threat_row)
                + abs(col - threat_col)
            )

            if threat_distance >= john_distance:
                continue

            path = self.find_path(position)

            if path is None:
                continue

            terrain = self.environment.get_terrain(row, col)
            hazard_penalty = 1 if terrain == "hazard" else 0

            score = (
                -threat_distance * 1000
                -hazard_penalty * 100
                -len(path)
            )

            options.append({
                "action": position,
                "score": score,
                "reason": (
                    f"Protect John by intercepting the threat. "
                    f"Threat distance: {threat_distance}, "
                    f"path length: {len(path)}, "
                    f"hazard penalty: {hazard_penalty}"
                )
            })

        return options

    def evaluate_follow_options(self):
        options = []

        possible_positions = self.environment.get_neighbours(
            *self.john.position
        )

        for position in possible_positions:
            path = self.find_path(position)

            if path is None:
                continue

            terrain = self.environment.get_terrain(*position)
            hazard_penalty = 1 if terrain == "hazard" else 0

            score = -hazard_penalty * 100 - len(path)

            options.append({
                "action": position,
                "score": score,
                "reason": (
                    f"Stay close to John. "
                    f"Path length: {len(path)}, "
                    f"hazard penalty: {hazard_penalty}"
                )
            })

        return options

    def decide_action(self):
        if not self.alive:
            self.action_state = "eliminated"
            self.last_decision = None
            return None

        if not self.john.alive:
            self.action_state = "john_eliminated"
            self.last_decision = None
            return None

        if self.current_target is not None:
            options = self.evaluate_protection_options()

            if options:
                self.last_decision = self.decision_engine.select_action(
                    "T-800 Guardian", options
                )

                self.action_state = "protecting"
                self.protection_state = "protecting"
                return self.last_decision["action"]

            intercept_option = {
                "action": self.john.position,
                "score": 0,
                "reason": (
                    "No suitable interception position found. "
                    "Move towards John to provide protection."
                )
            }

            self.last_decision = self.decision_engine.select_action(
                "T-800 Guardian", [intercept_option]
            )

            self.action_state = "intercepting"
            self.protection_state = "under_threat"
            return self.last_decision["action"]

        self.protection_state = "guarding"
        options = self.evaluate_follow_options()

        if options:
            self.last_decision = self.decision_engine.select_action(
                "T-800 Guardian", options
            )

            self.action_state = "following"
            return self.last_decision["action"]

        self.last_decision = None
        self.action_state = "waiting"
        return None

    def move(self, target_position):
        if not self.alive or self.energy <= 0:
            return False

        if target_position is None:
            return False

        if not self.environment.can_move(self.position, target_position):
            return False

        self.last_position = self.position
        self.position = target_position

        self.distance_travelled += 1
        self.energy = max(0, self.energy - 1)

        return True

    def record_performance_metrics(self, previous_energy):
        john_distance = (
            abs(self.position[0] - self.john.position[0])
            + abs(self.position[1] - self.john.position[1])
        )

        self.decision_engine.record_metric(
            "T-800 Guardian", "distance_to_john", john_distance
        )
        self.decision_engine.record_metric(
            "T-800 Guardian", "energy_remaining", self.energy
        )
        self.decision_engine.record_metric(
            "T-800 Guardian", "energy_consumed",
            max(0, previous_energy - self.energy)
        )
        self.decision_engine.record_metric(
            "T-800 Guardian", "threat_detected",
            1 if self.current_target is not None else 0
        )
        self.decision_engine.record_metric(
            "T-800 Guardian", "protection_active",
            1 if self.action_state in ("protecting", "intercepting") else 0
        )
        self.decision_engine.record_metric(
            "T-800 Guardian", "distance_travelled",
            self.distance_travelled
        )

    def update(self, t1000=None):
        if not self.alive:
            self.action_state = "eliminated"
            return "eliminated"

        if not self.john.alive:
            self.action_state = "john_eliminated"
            return "john_eliminated"

        previous_energy = self.energy
        self.perceive(t1000)
        target_position = self.decide_action()

        if target_position is None:
            self.record_performance_metrics(previous_energy)
            return "waiting"

        if target_position == self.position:
            self.record_performance_metrics(previous_energy)
            return "holding_position"

        path = self.find_path(target_position)

        if not path:
            self.record_performance_metrics(previous_energy)
            return "no_path"

        if self.move(path[0]):
            self.record_performance_metrics(previous_energy)
            return self.action_state

        self.record_performance_metrics(previous_energy)
        return "movement_blocked"

    def take_damage(self, amount):
        if amount <= 0 or not self.alive:
            return

        self.health = max(0, self.health - amount)

        if self.health == 0:
            self.alive = False
            self.action_state = "eliminated"

    def recharge_energy(self, amount):
        if amount <= 0 or not self.alive:
            return

        self.energy = min(
            self.max_energy,
            self.energy + amount
        )
