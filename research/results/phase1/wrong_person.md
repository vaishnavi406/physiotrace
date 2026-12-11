# Phase 1: wrong-person frames

Made by `wrong_person.py`.

## Cutoffs

Global cutoff: **0.10** body sizes (95% CI 0.10 to 0.11).

Push-ups' 99.9th percentile is 1.46 times that of the other exercises, against a limit of 1.5, so this uses one global cutoff. A group needs 5,000 clean frames (nobody else in view) for its own cutoff. The 95% CI belongs to the cutoff in use. It comes from 2,000 bootstrap draws of whole reps.

| Group | Clean reps | Clean frames | 99.9th percentile | Cutoff | 95% CI | Source |
|---|---|---|---|---|---|---|
| c17 Ex1 | 127 | 18,447 | 0.080 | 0.10 | 0.10 to 0.11 | global |
| c17 Ex2 | 139 | 20,075 | 0.074 | 0.10 | 0.10 to 0.11 | global |
| c17 Ex3 | 56 | 6,012 | 0.068 | 0.10 | 0.10 to 0.11 | global |
| c17 Ex4 | 116 | 10,633 | 0.086 | 0.10 | 0.10 to 0.11 | global |
| c17 Ex5 | 117 | 11,496 | 0.069 | 0.10 | 0.10 to 0.11 | global |
| c17 Ex6 | 127 | 12,538 | 0.090 | 0.10 | 0.10 to 0.11 | global |
| c18 Ex1 | 174 | 26,782 | 0.071 | 0.10 | 0.10 to 0.11 | global |
| c18 Ex2 | 207 | 33,510 | 0.065 | 0.10 | 0.10 to 0.11 | global |
| c18 Ex3 | 91 | 10,286 | 0.119 | 0.10 | 0.10 to 0.11 | global |
| c18 Ex4 | 197 | 17,215 | 0.091 | 0.10 | 0.10 to 0.11 | global |
| c18 Ex5 | 174 | 17,606 | 0.063 | 0.10 | 0.10 to 0.11 | global |
| c18 Ex6 | 172 | 17,313 | 0.068 | 0.10 | 0.10 to 0.11 | global |

## Hip distance with nobody else in view

| Group | Reps | Frames | No pose | Median | 95th | 99th | 99.9th | Max |
|---|---|---|---|---|---|---|---|---|
| all | 1697 | 201,913 | 0 | 0.035 | 0.060 | 0.072 | 0.098 | 0.127 |
| c17 | 682 | 79,201 | 0 | 0.041 | 0.062 | 0.073 | 0.084 | 0.093 |
| c17 Ex1 | 127 | 18,447 | 0 | 0.044 | 0.065 | 0.074 | 0.080 | 0.083 |
| c17 Ex2 | 139 | 20,075 | 0 | 0.042 | 0.061 | 0.071 | 0.074 | 0.091 |
| c17 Ex3 | 56 | 6,012 | 0 | 0.035 | 0.057 | 0.062 | 0.068 | 0.077 |
| c17 Ex4 | 116 | 10,633 | 0 | 0.044 | 0.064 | 0.075 | 0.086 | 0.091 |
| c17 Ex5 | 117 | 11,496 | 0 | 0.031 | 0.056 | 0.062 | 0.069 | 0.075 |
| c17 Ex6 | 127 | 12,538 | 0 | 0.035 | 0.066 | 0.079 | 0.090 | 0.093 |
| c18 | 1015 | 122,712 | 0 | 0.032 | 0.058 | 0.070 | 0.103 | 0.127 |
| c18 Ex1 | 174 | 26,782 | 0 | 0.039 | 0.059 | 0.066 | 0.071 | 0.074 |
| c18 Ex2 | 207 | 33,510 | 0 | 0.029 | 0.053 | 0.062 | 0.065 | 0.072 |
| c18 Ex3 | 91 | 10,286 | 0 | 0.042 | 0.087 | 0.104 | 0.119 | 0.127 |
| c18 Ex4 | 197 | 17,215 | 0 | 0.033 | 0.056 | 0.062 | 0.091 | 0.108 |
| c18 Ex5 | 174 | 17,606 | 0 | 0.028 | 0.045 | 0.054 | 0.063 | 0.066 |
| c18 Ex6 | 172 | 17,313 | 0 | 0.026 | 0.052 | 0.059 | 0.068 | 0.071 |

## Hip distance with someone else in view

| Group | Reps | Frames | No pose | Median | 95th | 99th | 99.9th | Max |
|---|---|---|---|---|---|---|---|---|
| all | 417 | 51,697 | 0 | 0.038 | 0.061 | 0.069 | 0.082 | 0.092 |
| c17 | 375 | 47,604 | 0 | 0.039 | 0.061 | 0.070 | 0.082 | 0.092 |
| c17 Ex1 | 51 | 8,995 | 0 | 0.041 | 0.060 | 0.068 | 0.077 | 0.078 |
| c17 Ex2 | 69 | 13,566 | 0 | 0.036 | 0.059 | 0.068 | 0.072 | 0.075 |
| c17 Ex3 | 40 | 4,836 | 0 | 0.034 | 0.051 | 0.062 | 0.065 | 0.067 |
| c17 Ex4 | 94 | 7,695 | 0 | 0.047 | 0.063 | 0.069 | 0.080 | 0.083 |
| c17 Ex5 | 57 | 6,110 | 0 | 0.033 | 0.056 | 0.063 | 0.069 | 0.072 |
| c17 Ex6 | 64 | 6,402 | 0 | 0.037 | 0.068 | 0.080 | 0.088 | 0.092 |
| c18 | 42 | 4,093 | 0 | 0.025 | 0.049 | 0.066 | 0.084 | 0.084 |
| c18 Ex1 | 4 | 660 | 0 | 0.031 | 0.049 | 0.053 | 0.054 | 0.054 |
| c18 Ex2 | 1 | 131 | 0 | 0.032 | 0.052 | 0.053 | 0.053 | 0.053 |
| c18 Ex3 | 5 | 562 | 0 | 0.044 | 0.070 | 0.083 | 0.084 | 0.084 |
| c18 Ex4 | 13 | 1,113 | 0 | 0.021 | 0.040 | 0.049 | 0.051 | 0.052 |
| c18 Ex6 | 19 | 1,627 | 0 | 0.019 | 0.037 | 0.045 | 0.049 | 0.050 |

## Flagged, all reps

| Group | Wrong-person frames | Reps with any | Reps with over half |
|---|---|---|---|
| all | 159 of 253,610 (0.06%) | 11 of 2114 | 1 |
| c17 | 0 of 126,805 (0.00%) | 0 of 1057 | 0 |
| c17 Ex1 | 0 of 27,442 (0.00%) | 0 of 178 | 0 |
| c17 Ex2 | 0 of 33,641 (0.00%) | 0 of 208 | 0 |
| c17 Ex3 | 0 of 10,848 (0.00%) | 0 of 96 | 0 |
| c17 Ex4 | 0 of 18,328 (0.00%) | 0 of 210 | 0 |
| c17 Ex5 | 0 of 17,606 (0.00%) | 0 of 174 | 0 |
| c17 Ex6 | 0 of 18,940 (0.00%) | 0 of 191 | 0 |
| c18 | 159 of 126,805 (0.13%) | 11 of 1057 | 1 |
| c18 Ex1 | 0 of 27,442 (0.00%) | 0 of 178 | 0 |
| c18 Ex2 | 0 of 33,641 (0.00%) | 0 of 208 | 0 |
| c18 Ex3 | 148 of 10,848 (1.36%) | 8 of 96 | 1 |
| c18 Ex4 | 11 of 18,328 (0.06%) | 3 of 210 | 0 |
| c18 Ex5 | 0 of 17,606 (0.00%) | 0 of 174 | 0 |
| c18 Ex6 | 0 of 18,940 (0.00%) | 0 of 191 | 0 |

## Flagged, nobody else in view (false alarms)

| Group | Wrong-person frames | Reps with any | Reps with over half |
|---|---|---|---|
| all | 159 of 201,913 (0.08%) | 11 of 1697 | 1 |
| c17 | 0 of 79,201 (0.00%) | 0 of 682 | 0 |
| c17 Ex1 | 0 of 18,447 (0.00%) | 0 of 127 | 0 |
| c17 Ex2 | 0 of 20,075 (0.00%) | 0 of 139 | 0 |
| c17 Ex3 | 0 of 6,012 (0.00%) | 0 of 56 | 0 |
| c17 Ex4 | 0 of 10,633 (0.00%) | 0 of 116 | 0 |
| c17 Ex5 | 0 of 11,496 (0.00%) | 0 of 117 | 0 |
| c17 Ex6 | 0 of 12,538 (0.00%) | 0 of 127 | 0 |
| c18 | 159 of 122,712 (0.13%) | 11 of 1015 | 1 |
| c18 Ex1 | 0 of 26,782 (0.00%) | 0 of 174 | 0 |
| c18 Ex2 | 0 of 33,510 (0.00%) | 0 of 207 | 0 |
| c18 Ex3 | 148 of 10,286 (1.44%) | 8 of 91 | 1 |
| c18 Ex4 | 11 of 17,215 (0.06%) | 3 of 197 | 0 |
| c18 Ex5 | 0 of 17,606 (0.00%) | 0 of 174 | 0 |
| c18 Ex6 | 0 of 17,313 (0.00%) | 0 of 172 | 0 |

## Flagged, extra person level 1

| Group | Wrong-person frames | Reps with any | Reps with over half |
|---|---|---|---|
| all | 0 of 18,902 (0.00%) | 0 of 145 | 0 |
| c17 | 0 of 15,981 (0.00%) | 0 of 111 | 0 |
| c17 Ex1 | 0 of 4,293 (0.00%) | 0 of 23 | 0 |
| c17 Ex2 | 0 of 4,437 (0.00%) | 0 of 23 | 0 |
| c17 Ex3 | 0 of 1,311 (0.00%) | 0 of 9 | 0 |
| c17 Ex4 | 0 of 974 (0.00%) | 0 of 10 | 0 |
| c17 Ex5 | 0 of 2,009 (0.00%) | 0 of 17 | 0 |
| c17 Ex6 | 0 of 2,957 (0.00%) | 0 of 29 | 0 |
| c18 | 0 of 2,921 (0.00%) | 0 of 34 | 0 |
| c18 Ex3 | 0 of 311 (0.00%) | 0 of 3 | 0 |
| c18 Ex4 | 0 of 1,113 (0.00%) | 0 of 13 | 0 |
| c18 Ex6 | 0 of 1,497 (0.00%) | 0 of 18 | 0 |

## Flagged, extra person level 2

| Group | Wrong-person frames | Reps with any | Reps with over half |
|---|---|---|---|
| all | 0 of 25,625 (0.00%) | 0 of 208 | 0 |
| c17 | 0 of 25,117 (0.00%) | 0 of 204 | 0 |
| c17 Ex1 | 0 of 3,483 (0.00%) | 0 of 22 | 0 |
| c17 Ex2 | 0 of 8,298 (0.00%) | 0 of 42 | 0 |
| c17 Ex3 | 0 of 1,984 (0.00%) | 0 of 16 | 0 |
| c17 Ex4 | 0 of 4,213 (0.00%) | 0 of 53 | 0 |
| c17 Ex5 | 0 of 3,940 (0.00%) | 0 of 38 | 0 |
| c17 Ex6 | 0 of 3,199 (0.00%) | 0 of 33 | 0 |
| c18 | 0 of 508 (0.00%) | 0 of 4 | 0 |
| c18 Ex1 | 0 of 127 (0.00%) | 0 of 1 | 0 |
| c18 Ex3 | 0 of 251 (0.00%) | 0 of 2 | 0 |
| c18 Ex6 | 0 of 130 (0.00%) | 0 of 1 | 0 |

## Flagged, extra person level 3

| Group | Wrong-person frames | Reps with any | Reps with over half |
|---|---|---|---|
| all | 0 of 7,170 (0.00%) | 0 of 64 | 0 |
| c17 | 0 of 6,506 (0.00%) | 0 of 60 | 0 |
| c17 Ex1 | 0 of 1,219 (0.00%) | 0 of 6 | 0 |
| c17 Ex2 | 0 of 831 (0.00%) | 0 of 4 | 0 |
| c17 Ex3 | 0 of 1,541 (0.00%) | 0 of 15 | 0 |
| c17 Ex4 | 0 of 2,508 (0.00%) | 0 of 31 | 0 |
| c17 Ex5 | 0 of 161 (0.00%) | 0 of 2 | 0 |
| c17 Ex6 | 0 of 246 (0.00%) | 0 of 2 | 0 |
| c18 | 0 of 664 (0.00%) | 0 of 4 | 0 |
| c18 Ex1 | 0 of 533 (0.00%) | 0 of 3 | 0 |
| c18 Ex2 | 0 of 131 (0.00%) | 0 of 1 | 0 |

## Example frames

Picked at random, spread over videos.

1. PM_027-c18, rep 17, frame 2427: distance 0.106, extra person level 0
2. PM_119-c18, rep 11, frame 1317: distance 0.103, extra person level 0
3. PM_107-c18, rep 10, frame 1295: distance 0.114, extra person level 0
4. PM_027-c18, rep 16, frame 2286: distance 0.104, extra person level 0
5. PM_119-c18, rep 11, frame 1280: distance 0.106, extra person level 0
