from collections import deque

from decision_engine import DecisionEngine


class T1000Adversarial:
    def __init__(self, environment, john, guardian=None,
                 start_position=(2, 15)):
        self.environment = environment
        self.john = john
        self.guardian = guardian
        self.position = start_position

        self.health = 170
        self.max_health = 170
        self.alive = True

        self.movement_capability = 1
        self.detection_range = 8
        self.guardian_detection_range = 6

        self.detected_agents = []
        self.current_target = None
        self.target_information = None

        self.pursuit_state = "searching"
        self.strategy_state = "exploring"
        self.action_state = "searching"

        self.distance_travelled = 0
        self.last_position = None
        self.visited_positions = {self.position}
        self.visit_counts = {self.position: 1}
        self.search_target = None
        self.stuck_steps = 0

        self.attack_range = 1
        self.attack_damage = 10

        self.regeneration_amount = 3
        self.regeneration_interval = 3
        self.regeneration_counter = 0

        self.camouflage_duration = 3
        self.camouflage_turns_remaining = 0
        self.camouflage_cooldown = 0
        self.camouflage_cooldown_length = 8
        self.camouflaged = False

        self.speed_burst_cooldown = 0
        self.speed_burst_cooldown_length = 5
        self.speed_burst_distance = 2

        self.morph_strike_damage = 25
        self.morph_strike_cooldown = 0
        self.morph_strike_cooldown_length = 4

        self.duplicate_positions = []
        self.duplicate_duration = 4
        self.duplicate_turns_remaining = 0
        self.duplication_cooldown = 0
        self.duplication_cooldown_length = 10
        self.duplicate_count = 2

        self.ability_events = []

        self.decision_engine = DecisionEngine()
        self.last_decision = None

        if not self.environment.is_walkable(*self.position):
            raise ValueError("T-1000 starting position is not walkable")
        if self.position == self.john.position:
            raise ValueError("T-1000 cannot start in John's position")
        if guardian is not None and self.position == guardian.position:
            raise ValueError("T-1000 cannot start in the guardian's position")

    def calculate_distance(self, first, second):
        return abs(first[0] - second[0]) + abs(first[1] - second[1])

    def record_performance_metric(self, metric_name, value=1):
        self.decision_engine.record_metric(
            "T-1000 Adversary", metric_name, value
        )

    def _advance_ability_cooldowns(self):
        if self.camouflage_cooldown > 0:
            self.camouflage_cooldown -= 1
        if self.speed_burst_cooldown > 0:
            self.speed_burst_cooldown -= 1
        if self.morph_strike_cooldown > 0:
            self.morph_strike_cooldown -= 1
        if self.duplication_cooldown > 0:
            self.duplication_cooldown -= 1

        if self.duplicate_turns_remaining > 0:
            self.duplicate_turns_remaining -= 1
            if self.duplicate_turns_remaining == 0:
                self.duplicate_positions = []
                self.ability_events.append("T-1000 duplicates dissolved.")

        if self.camouflage_turns_remaining > 0:
            self.camouflage_turns_remaining -= 1
            if self.camouflage_turns_remaining == 0:
                self.camouflaged = False
                self.ability_events.append("T-1000 camouflage ended.")

    def regenerate(self):
        if not self.alive or self.health >= self.max_health:
            self.regeneration_counter = 0
            return False

        self.regeneration_counter += 1
        if self.regeneration_counter < self.regeneration_interval:
            return False

        previous_health = self.health
        self.health = min(
            self.max_health, self.health + self.regeneration_amount
        )
        self.regeneration_counter = 0
        restored = self.health - previous_health
        if restored > 0:
            self.ability_events.append(
                f"T-1000 liquid-metal regeneration restored {restored} health."
            )
            self.record_performance_metric("regeneration_events")
            self.record_performance_metric("health_regenerated", restored)
            return True
        return False

    def activate_camouflage(self, guardian_detected=False):
        if not self.alive or self.camouflage_cooldown > 0 or self.camouflaged:
            return False
        if self.current_target is None:
            return False

        guardian_distance = 99
        if self.guardian is not None and self.guardian.alive:
            guardian_distance = self.calculate_distance(
                self.position, self.guardian.position
            )

        if guardian_detected and guardian_distance <= 2:
            return False

        self.camouflaged = True
        self.camouflage_turns_remaining = self.camouflage_duration
        self.camouflage_cooldown = self.camouflage_cooldown_length
        self.ability_events.append(
            "T-1000 activated liquid-metal mimicry camouflage."
        )
        self.record_performance_metric("camouflage_activations")
        return True

    def activate_duplication(self):
        if (
            not self.alive
            or self.current_target is None
            or self.duplication_cooldown > 0
            or self.duplicate_turns_remaining > 0
        ):
            return False

        occupied = {self.position, self.john.position}
        if self.guardian is not None and self.guardian.alive:
            occupied.add(self.guardian.position)

        candidates = []
        for row_offset, col_offset in (
            (-1, 0), (1, 0), (0, -1), (0, 1),
            (-1, -1), (-1, 1), (1, -1), (1, 1),
            (-2, 0), (2, 0), (0, -2), (0, 2),
        ):
            position = (
                self.position[0] + row_offset,
                self.position[1] + col_offset,
            )
            if (
                position not in occupied
                and self.environment.in_bounds(*position)
                and self.environment.is_walkable(*position)
            ):
                candidates.append(position)

        if not candidates:
            return False

        candidates.sort(
            key=lambda position: (
                self.calculate_distance(position, self.john.position),
                self.visit_counts.get(position, 0),
            )
        )
        self.duplicate_positions = candidates[:self.duplicate_count]
        if not self.duplicate_positions:
            return False

        self.duplicate_turns_remaining = self.duplicate_duration
        self.duplication_cooldown = self.duplication_cooldown_length
        self.ability_events.append(
            f"T-1000 created {len(self.duplicate_positions)} liquid-metal duplicates as decoys."
        )
        self.record_performance_metric("duplication_activations")
        self.record_performance_metric(
            "duplicates_created", len(self.duplicate_positions)
        )
        return True

    def get_decoy_positions(self):
        return list(self.duplicate_positions)

    def perceive(self):
        self.detected_agents = []
        self.current_target = None
        self.target_information = None

        john_distance = self.calculate_distance(self.position, self.john.position)
        if self.john.alive and john_distance <= self.detection_range:
            self.detected_agents.append(self.john)
            self.current_target = self.john
            self.target_information = self.john.position

        guardian_detected = False
        if self.guardian is not None and self.guardian.alive:
            guardian_distance = self.calculate_distance(
                self.position, self.guardian.position
            )
            if guardian_distance <= self.guardian_detection_range:
                self.detected_agents.append(self.guardian)
                guardian_detected = True

        john_detected = self.current_target is not None
        self.record_performance_metric("john_detection", int(john_detected))
        self.record_performance_metric(
            "guardian_detection", int(guardian_detected)
        )
        self.record_performance_metric("detected_agent_count", len(self.detected_agents))
        return john_detected, guardian_detected

    def get_blocked_positions(self):
        blocked = set()
        if self.john.alive:
            blocked.add(self.john.position)
        if self.guardian is not None and self.guardian.alive:
            blocked.add(self.guardian.position)
        blocked.discard(self.position)
        return blocked

    def find_path(self, target_position, blocked_positions=None):
        blocked = set(blocked_positions or ())
        blocked.discard(self.position)

        if target_position in blocked:
            return None
        if not self.environment.is_walkable(*target_position):
            return None

        queue = deque([(self.position, [])])
        visited = {self.position}

        while queue:
            current, path = queue.popleft()
            if current == target_position:
                return path

            for neighbour in self.environment.get_neighbours(*current):
                if neighbour in visited or neighbour in blocked:
                    continue
                visited.add(neighbour)
                queue.append((neighbour, path + [neighbour]))

        return None

    def find_reachable_positions(self, blocked_positions=None):
        blocked = set(
            self.get_blocked_positions()
            if blocked_positions is None else blocked_positions
        )
        blocked.discard(self.position)

        queue = deque([(self.position, [])])
        visited = {self.position}
        paths = {self.position: []}

        while queue:
            current, path = queue.popleft()
            for neighbour in self.environment.get_neighbours(*current):
                if neighbour in visited or neighbour in blocked:
                    continue
                visited.add(neighbour)
                new_path = path + [neighbour]
                paths[neighbour] = new_path
                queue.append((neighbour, new_path))

        return paths

    def choose_search_target(self):
        blocked = self.get_blocked_positions()

        if self.search_target is not None and self.search_target != self.position:
            path = self.find_path(self.search_target, blocked)
            if path:
                return self.search_target

        reachable = self.find_reachable_positions(blocked)
        options = [pos for pos in reachable if pos != self.position]
        if not options:
            self.search_target = None
            return None

        options.sort(key=lambda pos: (
            self.visit_counts.get(pos, 0),
            1 if pos == self.last_position else 0,
            -len(reachable[pos])
        ))
        self.search_target = options[0]
        return self.search_target

    def find_pursuit_path(self):
        if not self.john.alive:
            return None

        blocked = self.get_blocked_positions()
        routes = []

        for target in self.environment.get_neighbours(*self.john.position):
            if target in blocked:
                continue
            path = self.find_path(target, blocked)
            if not path:
                continue

            backtracks = self.last_position is not None and path[0] == self.last_position
            guardian_distance = 0
            if self.guardian is not None and self.guardian.alive:
                guardian_distance = self.calculate_distance(
                    target, self.guardian.position
                )
            routes.append((
                len(path), backtracks, -guardian_distance,
                self.visit_counts.get(target, 0), path
            ))

        if routes:
            routes.sort(key=lambda item: item[:4])
            return routes[0][4]

        reachable = self.find_reachable_positions(blocked)
        fallback = []
        for target, path in reachable.items():
            if not path:
                continue
            distance = self.calculate_distance(target, self.john.position)
            backtracks = bool(self.last_position and path[0] == self.last_position)
            fallback.append((
                distance, backtracks, self.visit_counts.get(target, 0),
                len(path), path
            ))

        if not fallback:
            return None
        fallback.sort(key=lambda item: item[:4])
        return fallback[0][4]

    def choose_strategy(self, guardian_detected):
        if self.current_target is None:
            self.pursuit_state = "searching"
            self.strategy_state = "exploring"
            self.action_state = "searching"
            return

        self.pursuit_state = "pursuing"
        if guardian_detected:
            distance = self.calculate_distance(
                self.position, self.guardian.position
            )
            if distance <= 3:
                self.strategy_state = "flanking"
                self.action_state = "flanking"
                return

        self.strategy_state = "direct_pursuit"
        self.action_state = "pursuing"

    def evaluate_pursuit_options(self):
        options = []
        if not self.john.alive:
            return options

        blocked = self.get_blocked_positions()

        for target in self.environment.get_neighbours(*self.john.position):
            if target in blocked:
                continue

            path = self.find_path(target, blocked)
            if not path:
                continue

            guardian_distance = 0
            if self.guardian is not None and self.guardian.alive:
                guardian_distance = self.calculate_distance(
                    target, self.guardian.position
                )

            backtrack_penalty = (
                1 if self.last_position is not None and path[0] == self.last_position
                else 0
            )
            visit_penalty = self.visit_counts.get(target, 0)

            score = (
                1000
                - len(path) * 20
                + guardian_distance * 3
                - visit_penalty * 10
                - backtrack_penalty * 15
            )

            options.append({
                "action": target,
                "score": score,
                "reason": (
                    f"Pursue John using a route of {len(path)} steps. "
                    f"Guardian separation: {guardian_distance}, "
                    f"previously visited: {visit_penalty} times."
                )
            })

        return options

    def evaluate_search_options(self):
        blocked = self.get_blocked_positions()
        reachable = self.find_reachable_positions(blocked)
        options = []

        for position, path in reachable.items():
            if position == self.position:
                continue

            visit_penalty = self.visit_counts.get(position, 0)
            backtrack_penalty = (
                1 if self.last_position is not None and path
                and path[0] == self.last_position else 0
            )

            score = (
                100
                + len(path)
                - visit_penalty * 20
                - backtrack_penalty * 10
            )

            options.append({
                "action": position,
                "score": score,
                "reason": (
                    f"Explore a reachable position. Route length: {len(path)}, "
                    f"visit count: {visit_penalty}."
                )
            })

        return options

    def decide_action(self):
        if not self.alive:
            self.action_state = "eliminated"
            self.last_decision = None
            return None

        if not self.john.alive:
            self.action_state = "target_eliminated"
            self.last_decision = None
            return None

        if self.calculate_distance(
            self.position, self.john.position
        ) <= self.attack_range:
            options = [{
                "action": self.position,
                "score": 2000,
                "reason": "John is within attack range."
            }]
            self.last_decision = self.decision_engine.select_action(
                "T-1000 Adversary", options
            )
            self.action_state = "attacking"
            return self.last_decision["action"]

        if self.current_target is not None:
            options = self.evaluate_pursuit_options()
            if not options:
                self.action_state = "replanning"
                self.last_decision = None
                return None

            self.last_decision = self.decision_engine.select_action(
                "T-1000 Adversary", options
            )
            self.action_state = "pursuing"
            return self.last_decision["action"]

        options = self.evaluate_search_options()
        if not options:
            self.action_state = "waiting"
            self.last_decision = None
            return None

        self.last_decision = self.decision_engine.select_action(
            "T-1000 Adversary", options
        )
        self.action_state = "searching"
        self.search_target = self.last_decision["action"]
        return self.last_decision["action"]

    def move(self, target_position):
        if not self.alive or target_position is None:
            return False
        if not self.environment.can_move(self.position, target_position):
            return False
        if self.john.alive and target_position == self.john.position:
            return False
        if (
            self.guardian is not None and self.guardian.alive
            and target_position == self.guardian.position
        ):
            return False

        self.last_position = self.position
        self.position = target_position
        self.distance_travelled += 1
        self.visited_positions.add(self.position)
        self.visit_counts[self.position] = self.visit_counts.get(self.position, 0) + 1
        self.stuck_steps = 0
        self.record_performance_metric("successful_moves")
        if self.current_target is not None:
            self.record_performance_metric("pursuit_moves")
        else:
            self.record_performance_metric("search_moves")
        self.record_performance_metric(
            "distance_to_john",
            self.calculate_distance(self.position, self.john.position)
        )
        return True

    def _move_along_path(self, path, maximum_steps=1):
        moved = 0
        for next_position in path[:maximum_steps]:
            if not self.move(next_position):
                break
            moved += 1
        return moved

    def activate_speed_burst(self, path):
        if (
            not self.alive
            or self.speed_burst_cooldown > 0
            or len(path) < self.speed_burst_distance
        ):
            return False

        moved = self._move_along_path(
            path,
            self.speed_burst_distance
        )
        if moved == 0:
            return False

        self.speed_burst_cooldown = self.speed_burst_cooldown_length
        self.ability_events.append(
            "T-1000 used a liquid-metal speed burst to close the distance."
        )
        self.record_performance_metric("speed_burst_activations")
        self.record_performance_metric("speed_burst_cells_moved", moved)
        return True

    def use_morphing_strike(self):
        if not self.alive or self.morph_strike_cooldown > 0:
            return 15, False
        self.morph_strike_cooldown = self.morph_strike_cooldown_length
        self.ability_events.append(
            "T-1000 formed a hardened liquid-metal striking limb."
        )
        self.record_performance_metric("morphing_strike_activations")
        self.record_performance_metric(
            "morphing_strike_damage_available", self.morph_strike_damage
        )
        return self.morph_strike_damage, True

    def attack(self):
        if not self.alive or not self.john.alive:
            return False
        distance = self.calculate_distance(self.position, self.john.position)
        if distance <= self.attack_range:
            self.john.take_damage(self.attack_damage)
            self.record_performance_metric("successful_attacks")
            self.record_performance_metric("damage_dealt_to_john", self.attack_damage)
            self.action_state = "attacking"
            self.camouflaged = False
            self.camouflage_turns_remaining = 0
            return True
        return False

    def update(self):
        if not self.alive:
            self.action_state = "eliminated"
            self.last_decision = None
            return "eliminated"

        if not self.john.alive:
            self.action_state = "target_eliminated"
            self.last_decision = None
            return "target_eliminated"

        self.ability_events = []
        self._advance_ability_cooldowns()
        self.regenerate()

        self.record_performance_metric("health_remaining", self.health)
        self.record_performance_metric(
            "distance_to_john",
            self.calculate_distance(self.position, self.john.position)
        )
        john_detected, guardian_detected = self.perceive()
        self.choose_strategy(guardian_detected)

        if john_detected:
            self.search_target = None
            self.activate_duplication()
            self.activate_camouflage(guardian_detected)

            if self.attack():
                self.last_decision = self.decision_engine.select_action(
                    "T-1000 Adversary",
                    [{
                        "action": self.position,
                        "score": 2000,
                        "reason": "John is within attack range."
                    }]
                )
                return "attacking"

            target = self.decide_action()
            if target is None:
                self.action_state = "replanning"
                self.stuck_steps += 1
                return "replanning"

            path = self.find_path(target, self.get_blocked_positions())
            if not path:
                self.action_state = "replanning"
                self.stuck_steps += 1
                return "replanning"

            if self.activate_speed_burst(path):
                self.action_state = "speed_burst"
                return "speed_burst"

            if self.move(path[0]):
                self.action_state = "pursuing"
                return "pursuing"

            self.action_state = "replanning"
            self.stuck_steps += 1
            return "replanning"

        target = self.decide_action()
        if target is None:
            self.action_state = "waiting"
            return "waiting"

        path = self.find_path(target, self.get_blocked_positions())
        if not path:
            self.search_target = None
            self.action_state = "replanning"
            self.stuck_steps += 1
            return "replanning"

        if self.move(path[0]):
            if self.position == target:
                self.search_target = None
            self.action_state = "searching"
            return "searching"

        self.search_target = None
        self.action_state = "replanning"
        self.stuck_steps += 1
        return "replanning"

    def take_damage(self, amount):
        if amount <= 0 or not self.alive:
            return
        previous_health = self.health
        self.health = max(0, self.health - amount)
        actual_damage = previous_health - self.health
        self.record_performance_metric("damage_received", actual_damage)
        self.record_performance_metric("damage_events")
        self.regeneration_counter = 0
        if self.health == 0:
            self.alive = False
            self.duplicate_positions = []
            self.duplicate_turns_remaining = 0
            self.action_state = "eliminated"
