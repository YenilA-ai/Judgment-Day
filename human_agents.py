from collections import deque

from decision_engine import DecisionEngine


class JohnConnor:
    def __init__(self, environment, start_position=(10, 2)):
        self.environment = environment
        self.position = start_position
        self.health = 100
        self.max_health = 100
        self.alive = True

        self.detection_range = 6
        self.detected_threat = None
        self.threat_distance = None

        self.state = "seeking_safety"
        self.last_position = None
        self.distance_travelled = 0

        self.decision_engine = DecisionEngine()
        self.last_decision = None

        if not self.environment.is_walkable(*self.position):
            raise ValueError("John's starting position is not walkable")

    def perceive(self, threat_position=None):
        self.detected_threat = None
        self.threat_distance = None

        if threat_position is None:
            return False

        threat_row, threat_col = threat_position

        if not self.environment.in_bounds(threat_row, threat_col):
            return False

        distance = (
            abs(self.position[0] - threat_row)
            + abs(self.position[1] - threat_col)
        )

        if distance <= self.detection_range:
            self.detected_threat = threat_position
            self.threat_distance = distance
            return True

        return False

    def find_safe_path(self):
        safe_positions = [
            (row, col)
            for row in range(self.environment.rows)
            for col in range(self.environment.columns)
            if self.environment.get_terrain(row, col) == "safe"
        ]

        queue = deque([(self.position, [])])
        visited = {self.position}

        while queue:
            current_position, path = queue.popleft()

            if current_position in safe_positions:
                return path

            for neighbour in self.environment.get_neighbours(*current_position):
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append((neighbour, path + [neighbour]))

        return []

    def find_path_from(self, start_position):
        safe_positions = {
            (row, col)
            for row in range(self.environment.rows)
            for col in range(self.environment.columns)
            if self.environment.get_terrain(row, col) == "safe"
        }

        queue = deque([(start_position, [])])
        visited = {start_position}

        while queue:
            current_position, path = queue.popleft()

            if current_position in safe_positions:
                return path

            for neighbour in self.environment.get_neighbours(*current_position):
                if neighbour not in visited:
                    visited.add(neighbour)
                    queue.append((neighbour, path + [neighbour]))

        return None

    def get_safe_zone_distance(self, position=None):
        if position is None:
            position = self.position

        safe_path = self.find_path_from(position)

        if safe_path is None:
            return None

        return len(safe_path)

    def choose_evasion_move(self):
        neighbours = self.environment.get_neighbours(*self.position)

        if not neighbours or self.detected_threat is None:
            return self.position

        threat_row, threat_col = self.detected_threat

        def safety_score(position):
            row, col = position
            distance_from_threat = abs(row - threat_row) + abs(col - threat_col)
            terrain = self.environment.get_terrain(row, col)
            hazard_penalty = 2 if terrain == "hazard" else 0
            safe_path = self.find_path_from(position)
            safe_distance = len(safe_path) if safe_path is not None else 100
            previous_position_penalty = 1 if position == self.last_position else 0

            return (
                distance_from_threat,
                -hazard_penalty,
                -safe_distance,
                -previous_position_penalty
            )

        return max(neighbours, key=safety_score)

    def evaluate_evasion_options(self):
        options = []

        if self.detected_threat is None:
            return options

        threat_row, threat_col = self.detected_threat

        for position in self.environment.get_neighbours(*self.position):
            row, col = position
            distance_from_threat = abs(row - threat_row) + abs(col - threat_col)
            terrain = self.environment.get_terrain(row, col)
            hazard_penalty = 2 if terrain == "hazard" else 0
            safe_path = self.find_path_from(position)
            safe_distance = len(safe_path) if safe_path is not None else 100
            previous_position_penalty = 1 if position == self.last_position else 0

            score = (
                distance_from_threat * 10000
                - hazard_penalty * 1000
                - safe_distance * 10
                - previous_position_penalty
            )

            options.append({
                "action": position,
                "score": score,
                "reason": (
                    f"Evade threat. Distance from threat: {distance_from_threat}, "
                    f"safe route distance: {safe_distance}, "
                    f"hazard penalty: {hazard_penalty}"
                )
            })

        return options

    def evaluate_safety_options(self):
        options = []

        for position in self.environment.get_neighbours(*self.position):
            safe_path = self.find_path_from(position)

            if safe_path is None:
                continue

            terrain = self.environment.get_terrain(*position)
            hazard_penalty = 2 if terrain == "hazard" else 0
            previous_position_penalty = (
                1 if position == self.last_position else 0
            )

            safe_distance = len(safe_path)

            score = (
                    -safe_distance * 100
                    - hazard_penalty * 1000
                    - previous_position_penalty * 10
            )

            options.append({
                "action": position,
                "score": score,
                "reason": (
                    f"Move towards safety. "
                    f"Remaining safe route: {safe_distance}, "
                    f"hazard penalty: {hazard_penalty}, "
                    f"previous position penalty: "
                    f"{previous_position_penalty}"
                )
            })

        if not options:
            return [{
                "action": self.position,
                "score": 0,
                "reason": "No reachable safe route was found"
            }]

        return options

    def decide_action(self):
        if not self.alive:
            self.state = "eliminated"
            self.last_decision = None
            return self.position

        current_terrain = self.environment.get_terrain(*self.position)

        if current_terrain == "safe" and self.detected_threat is None:
            options = [{
                "action": self.position,
                "score": 100,
                "reason": "Already in a safe zone with no detected threat"
            }]
            self.last_decision = self.decision_engine.select_action("John Connor", options)
            self.state = "safe"
            return self.last_decision["action"]

        if self.detected_threat is not None:
            options = self.evaluate_evasion_options()

            if not options:
                self.state = "evading"
                self.last_decision = None
                return self.position

            self.last_decision = self.decision_engine.select_action("John Connor", options)
            self.state = "evading"
            return self.last_decision["action"]

        options = self.evaluate_safety_options()
        self.last_decision = self.decision_engine.select_action("John Connor", options)

        if self.last_decision["action"] == self.position:
            self.state = "searching_for_safety"
        else:
            self.state = "seeking_safety"

        return self.last_decision["action"]

    def record_performance_metrics(self, previous_safe_distance):
        current_safe_distance = self.get_safe_zone_distance()

        if current_safe_distance is not None:
            self.decision_engine.record_metric(
                "John Connor", "safe_zone_distance", current_safe_distance
            )

            if previous_safe_distance is not None:
                safety_progress = previous_safe_distance - current_safe_distance
                self.decision_engine.record_metric(
                    "John Connor", "safety_progress", safety_progress
                )

        if self.detected_threat is not None:
            current_threat_distance = (
                abs(self.position[0] - self.detected_threat[0])
                + abs(self.position[1] - self.detected_threat[1])
            )
            self.threat_distance = current_threat_distance
            self.decision_engine.record_metric(
                "John Connor", "distance_from_threat", current_threat_distance
            )

    def move(self, target_position):
        if not self.alive:
            return False

        if not self.environment.can_move(self.position, target_position):
            return False

        self.last_position = self.position
        self.position = target_position
        self.distance_travelled += 1
        return True

    def update(self, threat_position=None):
        if not self.alive:
            self.state = "eliminated"
            return "eliminated"

        self.perceive(threat_position)
        previous_safe_distance = self.get_safe_zone_distance()
        target_position = self.decide_action()

        if target_position == self.position:
            self.record_performance_metrics(previous_safe_distance)

            if self.state == "evading":
                return "no_safe_escape"
            return "waiting"

        if self.move(target_position):
            self.record_performance_metrics(previous_safe_distance)

            if self.state == "evading":
                return "evading_threat"
            return "moving_to_safety"

        self.record_performance_metrics(previous_safe_distance)
        return "movement_blocked"

    def take_damage(self, amount):
        if amount <= 0 or not self.alive:
            return

        self.health = max(0, self.health - amount)

        if self.health == 0:
            self.alive = False
            self.state = "eliminated"
