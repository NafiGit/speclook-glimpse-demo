import unittest

import demo


def fixed_case(target, global_answer_ok, scout_hint, overseer_hint):
    grid = tuple(tuple((r + 3 * c) % 10 for c in range(16)) for r in range(16))
    scene = demo.Scene(grid, target)
    guess = scene.truth if global_answer_ok else (scene.truth + 1) % 10
    return demo.Case(0, scene, guess, scout_hint, overseer_hint)


class ExitLogic(unittest.TestCase):
    def check(self, case, level, steps):
        result = demo.speclook(case)
        self.assertEqual((result.level, result.steps), (level, steps))
        self.assertEqual(result.answer, case.scene.truth)

    def test_level1_unchanged_and_confident(self):
        self.check(fixed_case((6, 6), True, (6, 6), (6, 6)), 1, 2)

    def test_changed_answer_goes_to_overseer(self):
        self.check(fixed_case((6, 6), False, (6, 6), (6, 6)), 2, 4)

    def test_low_confidence_goes_to_overseer(self):
        # Target on the crop border: same answer, confidence 0.6 < 0.8.
        self.check(fixed_case((4, 6), True, (6, 6), (4, 6)), 2, 4)

    def test_overseer_miss_falls_back_to_tile_search(self):
        # Overseer's crop misses; the second-nearest tile holds the target.
        result = demo.speclook(fixed_case((6, 10), False, (1, 1), (6, 6)))
        self.assertEqual(result.level, 3)
        self.assertGreater(result.steps, 4)
        self.assertEqual(result.answer, 6)  # (row + 3 * col) % 10

    def test_simulated_reader_is_never_confidently_wrong(self):
        # A simplification: a real model can be confidently wrong twice and
        # pass the level 1 exit. This simulation cannot show that failure.
        scene = fixed_case((6, 6), True, (0, 0), (0, 0)).scene
        for r in range(13):
            for c in range(13):
                answer, conf = demo.read_crop(scene, (r, c))
                if conf >= demo.THRESHOLD:
                    self.assertEqual(answer, scene.truth)


class SeededRun(unittest.TestCase):
    def setUp(self):
        self.rows = demo.run()

    def test_deterministic(self):
        self.assertEqual(demo.format_report(self.rows), demo.format_report(demo.run()))

    def test_all_levels_exercised(self):
        self.assertEqual({r["level"] for r in self.rows}, {1, 2, 3})

    def test_all_correct(self):
        for r in self.rows:
            self.assertTrue(r["correct"] and r["baseline_correct"], r)

    def test_fewer_total_steps_than_baseline(self):
        self.assertLess(sum(r["steps"] for r in self.rows),
                        sum(r["baseline"] for r in self.rows))

    def test_cases_without_a_saving_are_known(self):
        # Not every case wins: when the target is early in reading order the
        # baseline ties (case 6) or is faster (case 7).
        self.assertEqual([r["case"] for r in self.rows if r["steps"] >= r["baseline"]], [6, 7])


if __name__ == "__main__":
    unittest.main()
