
import unittest

from environment import GridEnvironment
from human_agents import JohnConnor
from t800_guardian import T800Guardian


class TestT800Guardian(unittest.TestCase):

    def setUp(self):
        self.environment = GridEnvironment(rows=20, columns=20)
        self.john = JohnConnor(
            self.environment,
            start_position=(10, 2)
        )
        self.guardian = T800Guardian(
            self.environment,
            self.john,
            start_position=(10, 3)
        )

    def test_initial_state(self):
        self.assertEqual(self.guardian.health, 150)
        self.assertEqual(self.guardian.energy, 100)
        self.assertTrue(self.guardian.alive)
        self.assertEqual(self.guardian.position, (10, 3))

    def test_invalid_start_position(self):
        with self.assertRaises(ValueError):
            T800Guardian(
                self.environment,
                self.john,
                start_position=(50, 50)
            )

    def test_guardian_cannot_start_on_john(self):
        with self.assertRaises(ValueError):
            T800Guardian(
                self.environment,
                self.john,
                start_position=self.john.position
            )

    def test_pathfinding(self):
        target = (10, 5)
        path = self.guardian.find_path(target)

        self.assertIsNotNone(path)

        if path:
            self.assertEqual(path[-1], target)

    def test_guardian_detects_t1000(self):
        class DummyT1000:
            position = (10, 6)
            alive = True

        detected = self.guardian.perceive(DummyT1000())

        self.assertTrue(detected)
        self.assertIsNotNone(self.guardian.current_target)
        self.assertEqual(self.guardian.threat_level, "medium")

    def test_guardian_does_not_detect_distant_t1000(self):
        class DummyT1000:
            position = (19, 19)
            alive = True

        detected = self.guardian.perceive(DummyT1000())

        self.assertFalse(detected)
        self.assertIsNone(self.guardian.current_target)

    def test_guardian_follows_john(self):
        self.guardian.position = (10, 5)

        self.guardian.update()

        self.assertGreaterEqual(
            self.guardian.distance_travelled,
            0
        )

        self.assertTrue(
            self.environment.is_walkable(
                *self.guardian.position
            )
        )

    def test_guardian_moves_and_uses_energy(self):
        starting_energy = self.guardian.energy
        target = (10, 4)

        moved = self.guardian.move(target)

        self.assertTrue(moved)
        self.assertEqual(
            self.guardian.position,
            target
        )
        self.assertEqual(
            self.guardian.energy,
            starting_energy - 1
        )

    def test_guardian_takes_damage(self):
        self.guardian.take_damage(30)

        self.assertEqual(self.guardian.health, 120)
        self.assertTrue(self.guardian.alive)

    def test_guardian_is_eliminated_at_zero_health(self):
        self.guardian.take_damage(150)

        self.assertEqual(self.guardian.health, 0)
        self.assertFalse(self.guardian.alive)

    def test_guardian_recharges_energy(self):
        self.guardian.energy = 50

        self.guardian.recharge_energy(20)

        self.assertEqual(self.guardian.energy, 70)

    def test_energy_does_not_exceed_maximum(self):
        self.guardian.energy = 90

        self.guardian.recharge_energy(50)

        self.assertEqual(
            self.guardian.energy,
            self.guardian.max_energy
        )


if __name__ == "__main__":
    unittest.main()
