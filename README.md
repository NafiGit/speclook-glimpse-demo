# SpecLook glimpse simulation

A small stdlib simulation of the speculate-and-verify idea in SpecLook (Ding and Zhang, 2026). A scout proposes a glimpse of a synthetic grid scene and re-answers. Confident unchanged answers exit at level 1, an overseer verifies or corrects at level 2, and tile search handles the rest at level 3. It compares step counts with a sequential zoom loop.

![Real demo output](screenshot.png)

## Run

```bash
python3 demo.py
python3 -m unittest test_demo -v
```

Python standard library only.

## Real output

```text
case  exit level  steps  baseline steps  correct
----  ----------  -----  --------------  -------
   1           2      4              19      yes
   2           2      4               5      yes
   3           1      2               3      yes
   4           2      4               8      yes
   5           3      5              20      yes
   6           2      4               4      yes
   7           3      5               4      yes
   8           2      4              18      yes
   9           3      6              21      yes
  10           3      6              13      yes
  11           1      2               3      yes
  12           1      2              14      yes
TOTAL cases=12 exits L1/L2/L3=3/5/4 steps=48 baseline=132 correct=12/12 baseline_correct=12/12
```

## Sources

- https://arxiv.org/abs/2611.23483

## Limits

This is not the paper model and uses no images or MLLM. Correctness is built into the simulation, the baseline searches in reading order with no hint, and a real model can be confidently wrong. The step gap illustrates the exit logic only.
