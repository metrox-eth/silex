from contextlib import nullcontext
import unittest
from math import pi

from phase_progress import Lift
from replay import basket, odometry, regressions


class TestReplay(unittest.TestCase):
    def test_recorded_basket(self):
        basket()

    def test_original_regression_traces(self):
        regressions()

    def test_body_frame_left(self):
        self.assertEqual(odometry([1, 2, pi/2], [0.9, 2.25, pi/2]), (250, 100, 0))

    def test_shoulder_phases(self):
        for load, delta, stops in [(184, 0, False), (184, -1, True), (244, 0, True)]:
            with self.subTest(load=load, delta=delta):
                lift = Lift()
                expectation = self.assertRaises(RuntimeError) if stops else nullcontext()
                with expectation:
                    for i in range(50):
                        lift.observe(i / 100, 2033, 1990 + delta*i, load)


if __name__ == "__main__":
    unittest.main()
