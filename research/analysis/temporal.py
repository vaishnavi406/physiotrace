"""RQ2 temporal model: one GRU layer over 1.5 s of frames (Phase 4, decision 13).

    python -m analysis.temporal       # from research/, after features.py

Each frame-joint row is scored from the 15 frames around it at 10 FPS (7
before, 7 after), taken from the same rep and joint; at a rep's edges the
first or last frame is repeated. Inputs are the per-frame features (no window
features, no presence). Same leave-one-subject-out folds as the other models.

Training per fold: every window of eight training subjects (CPU training was
fast enough, so no sample is needed; set SAMPLE to train on a stratified
sample instead), Adam, at most EPOCHS epochs, early stopping on the ninth
training subject, held back for validation.
Scoring: every frame of the test subject.

Writes results/rq2/temporal.csv and its scores to
cache/phase4/temporal_scores.parquet.
"""

import time

import numpy as np
import pandas as pd
import torch
from torch import nn

from analysis.detector import BAD, COVERAGE, HEAVY, OUT_DIR, REPEATS, evaluate
from features import FEATURE_DIR, feature_names, path_for

WINDOW = 15
SAMPLE = None  # None: all training windows; a number: a stratified sample of that size
EPOCHS = 20
PATIENCE = 3
BATCH = 512
HIDDEN = 32
NAME = "GRU, 1.5 s window"
SCORES_PATH = FEATURE_DIR / "temporal_scores.parquet"


def window_index(table):
    """For each row, the row numbers of the 15 frames around it in its rep and joint.

    table must be sorted by video, camera, joint, rep, frame.
    """
    keys = table[["video", "camera", "joint", "rep"]].astype(str).agg("|".join, axis=1).to_numpy()
    starts = np.r_[0, np.flatnonzero(keys[1:] != keys[:-1]) + 1]
    ends = np.r_[starts[1:], len(keys)]
    first = np.repeat(starts, ends - starts)
    last = np.repeat(ends, ends - starts) - 1
    offsets = np.arange(WINDOW) - WINDOW // 2
    rows = np.arange(len(keys))[:, None] + offsets[None, :]
    return np.clip(rows, first[:, None], last[:, None])


class Gru(nn.Module):
    def __init__(self, inputs):
        super().__init__()
        self.gru = nn.GRU(inputs, HIDDEN, batch_first=True)
        self.out = nn.Linear(HIDDEN, 1)

    def forward(self, x):
        _, hidden = self.gru(x)
        return self.out(hidden[-1]).squeeze(-1)


def prepare(values, names, fit_rows):
    """log(1 + x) on long-tailed features, then scale with the training rows only."""
    values = values.copy()
    heavy = [i for i, name in enumerate(names) if name in HEAVY]
    values[:, heavy] = np.log1p(np.maximum(values[:, heavy], 0))
    mean = values[fit_rows].mean(axis=0)
    scale = values[fit_rows].std(axis=0) + 1e-6
    return ((values - mean) / scale).astype(np.float32)


def stratified_sample(rows, bad, size, rng):
    if size is None or len(rows) <= size:
        return rows
    picked = []
    for flag in (False, True):
        group = rows[bad[rows] == flag]
        share = round(size * len(group) / len(rows))
        picked.append(rng.choice(group, share, replace=False))
    return np.concatenate(picked)


def scores_for(model, values, index, rows):
    model.eval()
    found = []
    with torch.no_grad():
        for start in range(0, len(rows), 4096):
            batch = torch.from_numpy(values[index[rows[start:start + 4096]]])
            found.append(torch.sigmoid(model(batch)).numpy())
    return np.concatenate(found) if found else np.zeros(0)


def validation_loss(model, values, index, rows, bad):
    probability = np.clip(scores_for(model, values, index, rows), 1e-7, 1 - 1e-7)
    target = bad[rows]
    return float(-np.mean(target * np.log(probability) + (1 - target) * np.log(1 - probability)))


def train_fold(values, index, bad, train_rows, valid_rows, seed):
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    model = Gru(values.shape[1])
    optimiser = torch.optim.Adam(model.parameters(), lr=1e-3)
    loss_function = nn.BCEWithLogitsLoss()
    best, best_state, waited, epochs = np.inf, None, 0, 0
    for epoch in range(EPOCHS):
        model.train()
        order = rng.permutation(train_rows)
        for start in range(0, len(order), BATCH):
            rows = order[start:start + BATCH]
            x = torch.from_numpy(values[index[rows]])
            y = torch.from_numpy(bad[rows].astype(np.float32))
            optimiser.zero_grad()
            loss_function(model(x), y).backward()
            optimiser.step()
        epochs = epoch + 1
        loss = validation_loss(model, values, index, valid_rows, bad)
        if loss < best - 1e-4:
            best, waited = loss, 0
            best_state = {k: v.clone() for k, v in model.state_dict().items()}
        else:
            waited += 1
            if waited >= PATIENCE:
                break
    model.load_state_dict(best_state)
    return model, epochs


def run(table, sample=SAMPLE):
    names = feature_names(windows=False, presence=False)
    bad = (table.error > BAD).to_numpy()
    index = window_index(table)
    raw = table[names].to_numpy(np.float32)
    subjects = table.subject.to_numpy()
    scores = np.zeros(len(table))
    train_seconds = predict_seconds = 0.0
    log = []
    for number, subject in enumerate(sorted(np.unique(subjects))):
        rng = np.random.default_rng(number)
        others = [s for s in np.unique(subjects) if s != subject]
        valid_subject = rng.choice(others)
        fit = np.isin(subjects, others) & (subjects != valid_subject)
        values = prepare(raw, names, fit | (subjects == valid_subject))
        train_rows = stratified_sample(np.flatnonzero(fit), bad, sample, rng)
        valid_rows = stratified_sample(np.flatnonzero(subjects == valid_subject), bad, 20_000, rng)
        started = time.perf_counter()
        model, epochs = train_fold(values, index, bad, train_rows, valid_rows, number)
        train_seconds += time.perf_counter() - started
        test_rows = np.flatnonzero(subjects == subject)
        started = time.perf_counter()
        scores[test_rows] = scores_for(model, values, index, test_rows)
        predict_seconds += time.perf_counter() - started
        log.append(f"subject {subject}: validation subject {valid_subject}, {epochs} epochs")
        print(log[-1], f"({train_seconds:.0f} s so far)", flush=True)
    timing = {"train_seconds": train_seconds, "microseconds_per_frame": 1e6 * predict_seconds / len(table)}
    return scores, timing, log


def main():
    torch.set_num_threads(max(1, torch.get_num_threads()))
    table = pd.read_parquet(path_for(10))
    table = table.sort_values(["video", "camera", "joint", "rep", "frame"]).reset_index(drop=True)
    scores, timing, log = run(table)
    row = {"model": NAME, "features": "per-frame, 15-frame sequence", "setup": "10 FPS, no presence",
           **timing, **evaluate(table, scores),
           "note": "trained on all windows" if SAMPLE is None
           else f"trained on a stratified sample of {SAMPLE:,} windows per fold"}
    pd.DataFrame([row]).to_csv(OUT_DIR / "temporal.csv", index=False, float_format="%.4f")
    keys = ["video", "camera", "frame", "joint"]
    table[keys].assign(**{NAME: scores}).to_parquet(SCORES_PATH, index=False)
    print(row)
    print("\n".join(log))


if __name__ == "__main__":
    main()
