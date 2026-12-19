"""SpecLook-style speculate-and-verify: a toy simulation, NOT the paper's model.

A scene is a 16x16 grid with one marked target cell holding a digit. The
"models" are seeded rules with hand-picked noise. Each model call is one step.
"""
import random
from dataclasses import dataclass

SIZE = 16
CROP = 4
THRESHOLD = 0.8
SEEDS = range(1, 13)


@dataclass(frozen=True)
class Scene:
    grid: tuple           # grid[row][col] -> digit
    target: tuple         # (row, col) of the marked cell

    @property
    def truth(self):
        return self.grid[self.target[0]][self.target[1]]


@dataclass(frozen=True)
class Case:
    seed: int
    scene: Scene
    global_answer: int    # low-resolution first answer (may be wrong)
    scout_hint: tuple     # rough target location
    overseer_hint: tuple  # better, but not exact, location


@dataclass(frozen=True)
class Result:
    answer: int
    level: int
    steps: int


def _jitter(rng, cell, spread):
    return tuple(min(SIZE - 1, max(0, x + rng.randint(-spread, spread))) for x in cell)


def make_case(seed):
    rng = random.Random(seed)
    grid = tuple(tuple(rng.randrange(10) for _ in range(SIZE)) for _ in range(SIZE))
    scene = Scene(grid, (rng.randrange(SIZE), rng.randrange(SIZE)))
    guess = scene.truth if rng.random() < 0.6 else (scene.truth + rng.randint(1, 9)) % 10
    return Case(seed, scene, guess, _jitter(rng, scene.target, 3), _jitter(rng, scene.target, 1))


def crop_around(cell):
    """(top, left) of a CROP x CROP window centred on cell, kept inside the grid."""
    return tuple(min(SIZE - CROP, max(0, x - CROP // 2)) for x in cell)


def read_crop(scene, origin, size=CROP):
    """Return (answer, confidence) for the window at origin.

    Target well inside: correct, 0.95. Target on the window border (context cut
    off): correct, 0.6. Target outside: reads the centre cell, 0.3.
    """
    offsets = [t - o for t, o in zip(scene.target, origin)]
    if not all(0 <= d < size for d in offsets):
        return scene.grid[origin[0] + size // 2][origin[1] + size // 2], 0.3
    on_border = any(
        (d == 0 and o > 0) or (d == size - 1 and o + size < SIZE)
        for d, o in zip(offsets, origin)
    )
    return scene.truth, 0.6 if on_border else 0.95


def contains(origin, cell, size=CROP):
    return all(o <= x < o + size for o, x in zip(origin, cell))


def speclook(case):
    scene = case.scene
    # Steps: 1 = global answer, 2 = scout glimpse + re-answer.
    answer, conf = read_crop(scene, crop_around(case.scout_hint))
    if answer == case.global_answer and conf >= THRESHOLD:
        return Result(answer, 1, 2)

    # Steps: 3 = overseer checks/corrects the glimpse, 4 = re-read it.
    answer, conf = read_crop(scene, crop_around(case.overseer_hint))
    if conf >= THRESHOLD:
        return Result(answer, 2, 4)

    # Tile search, nearest to the overseer hint first. A tile containing the
    # target is assumed to be read correctly (the border penalty is ignored).
    tiles = [(r, c) for r in range(0, SIZE, CROP) for c in range(0, SIZE, CROP)]
    tiles.sort(key=lambda t: sum((o + CROP / 2 - h) ** 2 for o, h in zip(t, case.overseer_hint)))
    for n, tile in enumerate(tiles, 1):
        if contains(tile, scene.target):
            return Result(read_crop(scene, tile)[0], 3, 4 + n)
    raise AssertionError("tiles cover the grid")


def baseline(case):
    """Sequential zoom loop with no location hint.

    One global look, then 8x8 quadrants in reading order, then each quadrant's
    4x4 tiles in reading order, until the target is found. Returns (answer, steps).
    """
    steps = 1
    half = SIZE // 2
    for qr in (0, half):
        for qc in (0, half):
            steps += 1
            for r in (qr, qr + CROP):
                for c in (qc, qc + CROP):
                    steps += 1
                    if contains((r, c), case.scene.target):
                        return read_crop(case.scene, (r, c))[0], steps
    raise AssertionError("tiles cover the grid")


def run(seeds=SEEDS):
    rows = []
    for seed in seeds:
        case = make_case(seed)
        result = speclook(case)
        base_answer, base_steps = baseline(case)
        rows.append({
            "case": seed, "level": result.level, "steps": result.steps,
            "baseline": base_steps, "correct": result.answer == case.scene.truth,
            "baseline_correct": base_answer == case.scene.truth,
        })
    return rows


def format_report(rows):
    lines = ["case  exit level  steps  baseline steps  correct",
             "----  ----------  -----  --------------  -------"]
    for r in rows:
        lines.append(f"{r['case']:>4}  {r['level']:>10}  {r['steps']:>5}  "
                     f"{r['baseline']:>14}  {'yes' if r['correct'] else 'NO':>7}")
    n = len(rows)
    levels = "/".join(str(sum(r["level"] == k for r in rows)) for k in (1, 2, 3))
    lines.append(
        f"TOTAL cases={n} exits L1/L2/L3={levels} "
        f"steps={sum(r['steps'] for r in rows)} "
        f"baseline={sum(r['baseline'] for r in rows)} "
        f"correct={sum(r['correct'] for r in rows)}/{n} "
        f"baseline_correct={sum(r['baseline_correct'] for r in rows)}/{n}")
    return "\n".join(lines)


if __name__ == "__main__":
    print(format_report(run()))
