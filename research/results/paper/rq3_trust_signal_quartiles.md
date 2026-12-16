# ROM error by quartile of each trust signal

All rep-joints. Quartiles by value: ties at the edge stay in, so the highest trusted-ratio quartile (all frames trusted) holds 56.6% of rep-joints. Source: results/rq3/trust_signal_quartiles.csv (analysis/trust_signal.py).

| Signal | Quartile | Rep-joints | Share of all | Signal range | Mean ROM error | ROM error > 10° |
|---|---|---|---|---|---|---|
| trusted ratio | lowest quartile | 4,217 | 25.0% | 0.000 to 0.625 | 21.5° (17.3 to 25.7) | 56.2% (51.1% to 61.2%) |
| trusted ratio | highest quartile | 9,526 | 56.6% | 1.000 to 1.000 | 4.6° (4.1 to 5.2) | 9.7% (6.9% to 12.7%) |
| mean visibility | lowest quartile | 4,212 | 25.0% | 0.017 to 0.804 | 17.7° (14.9 to 20.5) | 40.9% (38.1% to 43.9%) |
| mean visibility | highest quartile | 4,211 | 25.0% | 0.990 to 1.000 | 6.4° (5.3 to 7.5) | 18.4% (13.2% to 23.9%) |
