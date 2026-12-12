"""The Phase 5 COCO sample: verified lying people plus size-matched upright ones.

    python -m coco.sample

Lying: the 140 people in coco/verified_lying.csv (the torso <= 30° and legs
<= 45° rule, then checked by eye). Upright: for each lying person, the 3 unused
upright people closest in size (square root of box area, compared on a log
scale). Lying people are matched in a seeded random order, so every run picks
the same people. Each upright person remembers its lying partner, so a subset
of the lying set (e.g. without the board-in-water people) keeps its own partners.
"""

import numpy as np
import pandas as pd

from coco.select import PEOPLE_PATH
from dataset import ROOT

VERIFIED_PATH = ROOT / "coco" / "verified_lying.csv"
SAMPLE_PATH = ROOT / "cache" / "coco" / "sample.parquet"
PER_LYING = 3
SEED = 0


def size_matched(lying_sizes, upright_sizes, per=PER_LYING, seed=SEED):
    """For each lying person, the positions of `per` unused upright people
    closest in log size. Returns a list of lists, in the lying input order."""
    rng = np.random.default_rng(seed)
    upright = np.log(np.asarray(upright_sizes, float))
    shuffled = rng.permutation(len(upright))  # breaks ties at random, but repeatably
    used = np.zeros(len(upright), bool)
    partners = [None] * len(lying_sizes)
    for index in rng.permutation(len(lying_sizes)):
        gap = np.abs(upright[shuffled] - np.log(lying_sizes[index]))
        gap[used[shuffled]] = np.inf
        chosen = shuffled[np.argsort(gap, kind="stable")[:per]]
        if np.isinf(np.abs(upright[chosen] - np.log(lying_sizes[index]))).any() or used[chosen].any():
            raise ValueError("not enough upright people to match")
        used[chosen] = True
        partners[index] = [int(c) for c in chosen]
    return partners


def build():
    people = pd.read_parquet(PEOPLE_PATH)
    verified = pd.read_csv(VERIFIED_PATH)
    lying = people.merge(verified, on="annotation_id", validate="one_to_one")
    if len(lying) != len(verified):
        raise ValueError("some verified IDs are not among the lying candidates")
    upright = people[people.group == "upright"].reset_index(drop=True)
    partners = size_matched(lying["size"].to_numpy(), upright["size"].to_numpy())
    lying["partner"] = lying.annotation_id
    picked = []
    for (_, person), chosen in zip(lying.iterrows(), partners):
        rows = upright.iloc[chosen].copy()
        rows["partner"] = person.annotation_id
        rows["board_in_water"] = person.board_in_water
        picked.append(rows)
    sample = pd.concat([lying, *picked], ignore_index=True)
    sample["partner_legs_within_30"] = sample.partner.map(
        lying.set_index("annotation_id").legs_within_30)
    return sample


def main():
    sample = build()
    SAMPLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    sample.to_parquet(SAMPLE_PATH, index=False)
    print(sample.groupby("group")["size"].describe().round(1).to_string())


if __name__ == "__main__":
    main()
