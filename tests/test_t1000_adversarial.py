
import unittest

from environment import GridEnvironment
from human_agents import JohnConnor
from t800_guardian import T800Guardian
from t1000_adversarial import T1000Adversarial


class TestT1000Adversarial(unittest.TestCase):

    def setUp(self):
        self.environment = GridEnvironment()
        self.john = JohnConnor(
            self.environment,
            start_position=(10, 2)
        )

        self.t1000 = T1000Adversarial(
            self.environment,
            self.john
        )

    def test_initial_state(self):
        self.assertEqual(self.t1000.health, 170)
        self.assertEqual(self.t1000.max_health, 170)
        self.assertTrue(self.t1000.alive)
        self.assertEqual(self.t1000.position, (2, 15))
        self.assertEqual(self.t1000.pursuit_state, "searching")

    def test_starting_position_is_walkable(self):
        self.assertTrue(
            self.environment.is_walkable(
                *self.t1000.position
            )
        )

    def test_invalid_starting_position(self):
        with self.assertRaises(ValueError):
            T1000Adversarial(
                self.environment,
                self.john,
                start_position=(2, 3)
            )

    def test_guardian_starting_position_is_rejected(self):
        guardian = T800Guardian(
            self.environment,
            self.john,
            start_position=(8, 3)
        )

        with self.assertRaises(ValueError):
            T1000Adversarial(
                self.environment,
                self.john,
                guardian=guardian,
                start_position=(8, 3)
            )

    def test_detects_nearby_john(self):
        t1000 = T1000Adversarial(
            self.environment,
            self.john,
            start_position=(10, 8)
        )

        john_detected, guardian_detected = t1000.perceive()

        self.assertTrue(john_detected)
        self.assertFalse(guardian_detected)
        self.assertIs(t1000.current_target, self.john)

    def test_does_not_detect_distant_john(self):
        john_detected, guardian_detected = self.t1000.perceive()

        self.assertFalse(john_detected)
        self.assertFalse(guardian_detected)
        self.assertIsNone(self.t1000.current_target)

    def test_detects_guardian(self):
        guardian = T800Guardian(
            self.environment,
            self.john,
            start_position=(10, 6)
        )

        t1000 = T1000Adversarial(
            self.environment,
            self.john,
            guardian=guardian,
            start_position=(10, 8)
        )

        john_detected, guardian_detected = t1000.perceive()

        self.assertTrue(john_detected)
        self.assertTrue(guardian_detected)
        self.assertIn(guardian, t1000.detected_agents)

    def test_pathfinding(self):
        path = self.t1000.find_path(self.john.position)

        self.assertIsNotNone(path)
        self.assertGreater(len(path), 0)
        self.assertEqual(path[-1], self.john.position)

    def test_search_target_is_selected(self):
        target = self.t1000.choose_search_target()

        self.assertIsNotNone(target)
        self.assertNotEqual(target, self.t1000.position)

    def test_searching_moves_t1000(self):
        original_position = self.t1000.position

        result = self.t1000.update()

        self.assertEqual(result, "searching")
        self.assertNotEqual(
            self.t1000.position,
            original_position
        )
        self.assertEqual(self.t1000.distance_travelled, 1)

    def test_pursues_detected_john(self):
        t1000 = T1000Adversarial(
            self.environment,
            self.john,
            start_position=(10, 8)
        )

        result = t1000.update()

        self.assertIn(result, ("pursuing", "speed_burst"))
        self.assertEqual(t1000.pursuit_state, "pursuing")

        if result == "speed_burst":
            self.assertEqual(t1000.distance_travelled, 2)
        else:
            self.assertEqual(t1000.distance_travelled, 1)

    def test_attacks_nearby_john(self):
        t1000 = T1000Adversarial(
            self.environment,
            self.john,
            start_position=(10, 3)
        )

        original_health = self.john.health

        result = t1000.update()

        self.assertEqual(result, "attacking")
        self.assertEqual(
            self.john.health,
            original_health - t1000.attack_damage
        )

    def test_guardian_changes_strategy(self):
        guardian = T800Guardian(
            self.environment,
            self.john,
            start_position=(10, 6)
        )

        t1000 = T1000Adversarial(
            self.environment,
            self.john,
            guardian=guardian,
            start_position=(10, 8)
        )

        t1000.perceive()
        t1000.choose_strategy(True)

        self.assertEqual(t1000.strategy_state, "flanking")

    def test_t1000_takes_damage(self):
        self.t1000.take_damage(30)

        self.assertEqual(self.t1000.health, 140)
        self.assertTrue(self.t1000.alive)

    def test_t1000_is_eliminated_at_zero_health(self):
        self.t1000.take_damage(170)

        self.assertEqual(self.t1000.health, 0)
        self.assertFalse(self.t1000.alive)
        self.assertEqual(self.t1000.action_state, "eliminated")

    def test_negative_damage_is_ignored(self):
        self.t1000.take_damage(-10)

        self.assertEqual(self.t1000.health, 170)

    def test_eliminated_t1000_cannot_move(self):
        self.t1000.take_damage(170)

        result = self.t1000.move((2, 14))

        self.assertFalse(result)
        self.assertEqual(self.t1000.position, (2, 15))

    def test_eliminated_t1000_cannot_update(self):
        self.t1000.take_damage(170)

        result = self.t1000.update()

        self.assertEqual(result, "eliminated")


if __name__ == "__main__":
    unittest.main()
