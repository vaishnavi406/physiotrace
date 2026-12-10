# TrustPose progress

The plan and the decisions made so far are in [CLAUDE.md](CLAUDE.md).

| Phase | Status |
|---|---|
| 0. Explore | Done |
| 1. Extract MediaPipe keypoints | Extraction running |
| 2 to 8 | Not started |

## Limitations

For the paper. Add to this list as they come up.

### Wrong-person cutoff (rule frozen on 2026-12-10)

Each cutoff has a 95% confidence interval from a bootstrap over whole reps.

1. **The interval shows a bad rep's influence but doesn't remove it.** One bad rep can still set the cutoff. The sign of this is a wide interval.
2. **The upper end is probably too low.** A bootstrap can't draw a value larger than any in the data, so for a percentile as extreme as the 99.9th the true upper limit could be higher.
3. **The interval may be a little too narrow.** Reps from the same person are alike, but the bootstrap treats them as independent. With only 10 subjects, resampling people instead would be less stable.
