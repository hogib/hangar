# bench/prov-evidence: results

Written by `run.py --report`; the protocol and what the numbers mean are in [../README.md](../README.md). **A laptop and a simulator: not a result about the vehicle.**

## Runs

| condition | runs | seeds | seconds each | disturbances | load average at start | modules that failed |
|---|---|---|---|---|---|---|
| quiet | 5 | 1, 2, 3, 4, 5 | 90.0 | 0 | 0.4, 0.5, 0.5, 5.6, 0.3 | 0 |
| load | 5 | 1, 2, 3, 4, 5 | 90.0 | 0 | 0.6, 0.8, 0.2, 1.2, 0.1 | 0 |
| delay | 5 | 1, 2, 3, 4, 5 | 90.0 | 1679 | 11.7, 11.6, 11.4, 11.4, 11.4 | 0 |
| stall-depth_hold | 5 | 1, 2, 3, 4, 5 | 90.0 | 210 | 2.6, 2.5, 8.8, 2.5, 2.4 | 0 |
| stall-nav | 5 | 1, 2, 3, 4, 5 | 90.0 | 210 | 0.9, 1.2, 11.9, 0.8, 0.8 | 0 |

## 1. The message a module read, by reference and by time

Outputs summed over a condition's runs. `differ` = the join by time names another input message than the reference (or none). In brackets: of those, joined a newer message / an older one / none.

### quiet

| output <- input | outputs with a reference | reused | as-of stamp | nearest stamp | as-of publish | nearest publish |
|---|---|---|---|---|---|---|
| `ctl.depth_hold <- nav.state` | 23268 | 387 | 2040 (8.767 %) [2040/0/0] | 22691 (97.520 %) [22691/0/0] | 143 (0.615 %) [143/0/0] | 22691 (97.520 %) [22691/0/0] |
| `ctl.depth_hold.target <- nav.state` | 23268 | 387 | 2040 (8.767 %) [2040/0/0] | 22691 (97.520 %) [22691/0/0] | 3905 (16.783 %) [3905/0/0] | 22691 (97.520 %) [22691/0/0] |
| `ctl.wrench <- ctl.depth_hold` | 23262 | 2431 | 2361 (10.150 %) [0/2361/0] | 16427 (70.617 %) [16427/0/0] | 57 (0.245 %) [57/0/0] | 16427 (70.617 %) [16427/0/0] |
| `nav.state <- nav.imu` | 23268 | 0 | 0 (0.000 %) [0/0/0] | 4699 (20.195 %) [4134/0/565] | 0 (0.000 %) [0/0/0] | 4505 (19.361 %) [3945/0/560] |
| `nav.state <- nav.depth` | 23267 | 0 | 0 (0.000 %) [0/0/0] | 23267 (100.000 %) [23267/0/0] | 0 (0.000 %) [0/0/0] | 23267 (100.000 %) [23267/0/0] |
| `nav.state <- nav.attitude` | 23267 | 0 | 0 (0.000 %) [0/0/0] | 23267 (100.000 %) [23267/0/0] | 0 (0.000 %) [0/0/0] | 23267 (100.000 %) [23267/0/0] |
| `policy.depth_ff.wrench <- nav.state` | 23272 | 0 | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] |
| `policy.depth_ff.wrench <- ctl.depth_hold.target` | 23269 | 1707 | 0 (0.000 %) [0/0/0] | 2574 (11.062 %) [2574/0/0] | 2202 (9.463 %) [2202/0/0] | 2574 (11.062 %) [2574/0/0] |
| `sim.thrust <- thr.cmd` | 93083 | 69811 | 48 (0.052 %) [8/40/0] | 48848 (52.478 %) [44720/0/4128] | 147 (0.158 %) [147/0/0] | 49013 (52.655 %) [45292/0/3721] |
| `thr.cmd <- ctl.wrench` | 23262 | 0 | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] |
| `thr.out <- ctl.wrench` | 23262 | 0 | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] |

### load

| output <- input | outputs with a reference | reused | as-of stamp | nearest stamp | as-of publish | nearest publish |
|---|---|---|---|---|---|---|
| `ctl.depth_hold <- nav.state` | 23266 | 776 | 95 (0.408 %) [95/0/0] | 21375 (91.872 %) [21374/0/1] | 19 (0.082 %) [19/0/0] | 21375 (91.872 %) [21374/0/1] |
| `ctl.depth_hold.target <- nav.state` | 23266 | 776 | 95 (0.408 %) [95/0/0] | 21375 (91.872 %) [21374/0/1] | 174 (0.748 %) [174/0/0] | 21375 (91.872 %) [21374/0/1] |
| `ctl.wrench <- ctl.depth_hold` | 23261 | 609 | 112 (0.481 %) [0/112/0] | 20439 (87.868 %) [20439/0/0] | 13 (0.056 %) [13/0/0] | 20439 (87.868 %) [20439/0/0] |
| `nav.state <- nav.imu` | 23266 | 0 | 5 (0.021 %) [5/0/0] | 3124 (13.427 %) [2933/0/191] | 0 (0.000 %) [0/0/0] | 3087 (13.268 %) [2899/0/188] |
| `nav.state <- nav.depth` | 23265 | 542 | 1 (0.004 %) [1/0/0] | 22367 (96.140 %) [22354/0/13] | 0 (0.000 %) [0/0/0] | 22367 (96.140 %) [22354/0/13] |
| `nav.state <- nav.attitude` | 23265 | 542 | 1 (0.004 %) [1/0/0] | 22367 (96.140 %) [22354/0/13] | 0 (0.000 %) [0/0/0] | 22367 (96.140 %) [22354/0/13] |
| `policy.depth_ff.wrench <- nav.state` | 23270 | 0 | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] |
| `policy.depth_ff.wrench <- ctl.depth_hold.target` | 23268 | 842 | 57 (0.245 %) [57/0/0] | 2042 (8.776 %) [2042/0/0] | 135 (0.580 %) [135/0/0] | 2042 (8.776 %) [2042/0/0] |
| `sim.thrust <- thr.cmd` | 93066 | 69798 | 10 (0.011 %) [0/10/0] | 47250 (50.770 %) [45341/0/1909] | 43 (0.046 %) [43/0/0] | 47309 (50.834 %) [45417/0/1892] |
| `thr.cmd <- ctl.wrench` | 23260 | 42 | 0 (0.000 %) [0/0/0] | 67 (0.288 %) [67/0/0] | 0 (0.000 %) [0/0/0] | 67 (0.288 %) [67/0/0] |
| `thr.out <- ctl.wrench` | 23260 | 42 | 0 (0.000 %) [0/0/0] | 67 (0.288 %) [67/0/0] | 0 (0.000 %) [0/0/0] | 67 (0.288 %) [67/0/0] |

### delay

| output <- input | outputs with a reference | reused | as-of stamp | nearest stamp | as-of publish | nearest publish |
|---|---|---|---|---|---|---|
| `ctl.depth_hold <- nav.state` | 23257 | 410 | 348 (1.496 %) [348/0/0] | 16226 (69.768 %) [16063/0/163] | 88 (0.378 %) [88/0/0] | 16226 (69.768 %) [16063/0/163] |
| `ctl.depth_hold.target <- nav.state` | 23257 | 410 | 348 (1.496 %) [348/0/0] | 16226 (69.768 %) [16063/0/163] | 1355 (5.826 %) [1355/0/0] | 16226 (69.768 %) [16065/0/161] |
| `ctl.wrench <- ctl.depth_hold` | 23251 | 631 | 569 (2.447 %) [0/569/0] | 13937 (59.942 %) [13811/1/125] | 15 (0.065 %) [15/0/0] | 13952 (60.006 %) [13822/0/130] |
| `nav.state <- nav.imu` | 23250 | 54 | 690 (2.968 %) [689/1/0] | 11800 (50.753 %) [11309/1/490] | 18 (0.077 %) [18/0/0] | 11747 (50.525 %) [11252/0/495] |
| `nav.state <- nav.depth` | 23245 | 226 | 50 (0.215 %) [49/1/0] | 12334 (53.061 %) [12124/0/210] | 0 (0.000 %) [0/0/0] | 12279 (52.824 %) [12056/0/223] |
| `nav.state <- nav.attitude` | 23245 | 226 | 51 (0.219 %) [50/1/0] | 12335 (53.065 %) [12125/0/210] | 2 (0.009 %) [2/0/0] | 12282 (52.837 %) [12061/0/221] |
| `policy.depth_ff.wrench <- nav.state` | 23252 | 0 | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 23 (0.099 %) [23/0/0] | 119 (0.512 %) [118/0/1] |
| `policy.depth_ff.wrench <- ctl.depth_hold.target` | 23252 | 585 | 0 (0.000 %) [0/0/0] | 7524 (32.359 %) [7403/0/121] | 551 (2.370 %) [551/0/0] | 7655 (32.922 %) [7516/0/139] |
| `sim.thrust <- thr.cmd` | 93140 | 69945 | 13 (0.014 %) [9/4/0] | 47264 (50.745 %) [46051/0/1213] | 46 (0.049 %) [46/0/0] | 47302 (50.786 %) [46123/0/1179] |
| `thr.cmd <- ctl.wrench` | 23245 | 543 | 91 (0.391 %) [91/0/0] | 6827 (29.370 %) [6734/0/93] | 7 (0.030 %) [7/0/0] | 6827 (29.370 %) [6732/0/95] |
| `thr.out <- ctl.wrench` | 23245 | 543 | 91 (0.391 %) [91/0/0] | 6827 (29.370 %) [6734/0/93] | 10 (0.043 %) [10/0/0] | 6827 (29.370 %) [6733/0/94] |

### stall-depth_hold

| output <- input | outputs with a reference | reused | as-of stamp | nearest stamp | as-of publish | nearest publish |
|---|---|---|---|---|---|---|
| `ctl.depth_hold <- nav.state` | 22290 | 151 | 276 (1.238 %) [276/0/0] | 10282 (46.128 %) [10113/0/169] | 44 (0.197 %) [44/0/0] | 10282 (46.128 %) [10113/0/169] |
| `ctl.depth_hold.target <- nav.state` | 22290 | 151 | 276 (1.238 %) [276/0/0] | 10282 (46.128 %) [10113/0/169] | 367 (1.646 %) [367/0/0] | 10295 (46.187 %) [10129/0/166] |
| `ctl.wrench <- ctl.depth_hold` | 22650 | 572 | 265 (1.170 %) [0/265/0] | 12057 (53.232 %) [11424/0/633] | 5 (0.022 %) [5/0/0] | 12091 (53.382 %) [11470/0/621] |
| `nav.state <- nav.imu` | 23492 | 0 | 66 (0.281 %) [66/0/0] | 6164 (26.239 %) [5648/0/516] | 10 (0.043 %) [10/0/0] | 6008 (25.575 %) [5511/0/497] |
| `nav.state <- nav.depth` | 23491 | 0 | 0 (0.000 %) [0/0/0] | 22048 (93.857 %) [21908/0/140] | 0 (0.000 %) [0/0/0] | 21997 (93.640 %) [21848/0/149] |
| `nav.state <- nav.attitude` | 23491 | 0 | 0 (0.000 %) [0/0/0] | 22048 (93.857 %) [21908/0/140] | 0 (0.000 %) [0/0/0] | 22000 (93.653 %) [21850/0/150] |
| `policy.depth_ff.wrench <- nav.state` | 23494 | 0 | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] |
| `policy.depth_ff.wrench <- ctl.depth_hold.target` | 23494 | 1446 | 9 (0.038 %) [9/0/0] | 13649 (58.096 %) [12288/0/1361] | 325 (1.383 %) [325/0/0] | 13714 (58.372 %) [12323/0/1391] |
| `sim.thrust <- thr.cmd` | 93972 | 70478 | 75 (0.080 %) [30/45/0] | 49035 (52.180 %) [45940/0/3095] | 236 (0.251 %) [236/0/0] | 49227 (52.385 %) [46315/0/2912] |
| `thr.cmd <- ctl.wrench` | 23484 | 17 | 0 (0.000 %) [0/0/0] | 18 (0.077 %) [17/0/1] | 0 (0.000 %) [0/0/0] | 18 (0.077 %) [17/0/1] |
| `thr.out <- ctl.wrench` | 23484 | 17 | 0 (0.000 %) [0/0/0] | 18 (0.077 %) [17/0/1] | 0 (0.000 %) [0/0/0] | 18 (0.077 %) [17/0/1] |

### stall-nav

| output <- input | outputs with a reference | reused | as-of stamp | nearest stamp | as-of publish | nearest publish |
|---|---|---|---|---|---|---|
| `ctl.depth_hold <- nav.state` | 23492 | 1350 | 236 (1.005 %) [236/0/0] | 14493 (61.693 %) [13054/0/1439] | 60 (0.255 %) [60/0/0] | 14494 (61.698 %) [13054/0/1440] |
| `ctl.depth_hold.target <- nav.state` | 23492 | 1350 | 236 (1.005 %) [236/0/0] | 14493 (61.693 %) [13054/0/1439] | 490 (2.086 %) [490/0/0] | 14508 (61.757 %) [13068/0/1440] |
| `ctl.wrench <- ctl.depth_hold` | 23489 | 1645 | 1551 (6.603 %) [0/1551/0] | 20092 (85.538 %) [20089/0/3] | 40 (0.170 %) [40/0/0] | 20092 (85.538 %) [20089/0/3] |
| `nav.state <- nav.imu` | 22284 | 1 | 595 (2.670 %) [595/0/0] | 10327 (46.343 %) [10056/0/271] | 22 (0.099 %) [22/0/0] | 10281 (46.136 %) [10018/0/263] |
| `nav.state <- nav.depth` | 22283 | 143 | 200 (0.898 %) [200/0/0] | 11229 (50.393 %) [11155/0/74] | 0 (0.000 %) [0/0/0] | 11205 (50.285 %) [11129/0/76] |
| `nav.state <- nav.attitude` | 22283 | 144 | 202 (0.907 %) [202/0/0] | 11231 (50.402 %) [11157/0/74] | 6 (0.027 %) [6/0/0] | 11209 (50.303 %) [11134/0/75] |
| `policy.depth_ff.wrench <- nav.state` | 22287 | 0 | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] |
| `policy.depth_ff.wrench <- ctl.depth_hold.target` | 22286 | 226 | 0 (0.000 %) [0/0/0] | 9439 (42.354 %) [9227/0/212] | 343 (1.539 %) [343/0/0] | 9508 (42.664 %) [9277/0/231] |
| `sim.thrust <- thr.cmd` | 93981 | 70485 | 79 (0.084 %) [19/60/0] | 48621 (51.735 %) [45740/0/2881] | 240 (0.255 %) [240/0/0] | 48769 (51.892 %) [46068/0/2701] |
| `thr.cmd <- ctl.wrench` | 22650 | 0 | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] |
| `thr.out <- ctl.wrench` | 22650 | 0 | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] | 0 (0.000 %) [0/0/0] |

### Run by run: the as-of join by stamp

The share of a pair's outputs for which the as-of join by stamp names another message, in each run (in the order of the seeds). It is set by where the two modules' 50 Hz ticks fell against each other when they started, which no run controls.

| condition | output <- input | each run (%) |
|---|---|---|
| quiet | `ctl.depth_hold <- nav.state` | 0.77, 3.98, 0.54, 17.86, 20.69 |
| quiet | `ctl.depth_hold.target <- nav.state` | 0.77, 3.98, 0.54, 17.86, 20.69 |
| quiet | `ctl.wrench <- ctl.depth_hold` | 16.91, 1.10, 22.72, 3.48, 6.53 |
| quiet | `sim.thrust <- thr.cmd` | 0.13, 0.03, 0.02, 0.04, 0.03 |
| load | `ctl.depth_hold <- nav.state` | 0.75, 0.06, 0.09, 1.01, 0.13 |
| load | `ctl.depth_hold.target <- nav.state` | 0.75, 0.06, 0.09, 1.01, 0.13 |
| load | `ctl.wrench <- ctl.depth_hold` | 0.62, 0.21, 0.56, 0.15, 0.86 |
| load | `nav.state <- nav.imu` | 0.06, 0.00, 0.00, 0.04, 0.00 |
| load | `nav.state <- nav.depth` | 0.00, 0.00, 0.00, 0.02, 0.00 |
| load | `nav.state <- nav.attitude` | 0.00, 0.00, 0.00, 0.02, 0.00 |
| load | `policy.depth_ff.wrench <- ctl.depth_hold.target` | 0.30, 0.04, 0.21, 0.45, 0.21 |
| load | `sim.thrust <- thr.cmd` | 0.00, 0.02, 0.01, 0.00, 0.03 |
| delay | `ctl.depth_hold <- nav.state` | 0.17, 0.37, 0.06, 3.63, 3.25 |
| delay | `ctl.depth_hold.target <- nav.state` | 0.17, 0.37, 0.06, 3.63, 3.25 |
| delay | `ctl.wrench <- ctl.depth_hold` | 0.43, 7.09, 0.82, 2.78, 1.12 |
| delay | `nav.state <- nav.imu` | 3.38, 0.00, 1.12, 5.85, 4.50 |
| delay | `nav.state <- nav.depth` | 0.02, 0.00, 0.99, 0.00, 0.06 |
| delay | `nav.state <- nav.attitude` | 0.02, 0.00, 1.01, 0.00, 0.06 |
| delay | `sim.thrust <- thr.cmd` | 0.02, 0.01, 0.02, 0.03, 0.00 |
| delay | `thr.cmd <- ctl.wrench` | 0.26, 0.37, 0.02, 0.00, 1.31 |
| delay | `thr.out <- ctl.wrench` | 0.26, 0.37, 0.02, 0.00, 1.31 |
| stall-depth_hold | `ctl.depth_hold <- nav.state` | 0.52, 0.29, 0.16, 2.71, 2.51 |
| stall-depth_hold | `ctl.depth_hold.target <- nav.state` | 0.52, 0.29, 0.16, 2.71, 2.51 |
| stall-depth_hold | `ctl.wrench <- ctl.depth_hold` | 1.72, 0.86, 0.09, 1.94, 1.24 |
| stall-depth_hold | `nav.state <- nav.imu` | 0.00, 0.00, 1.41, 0.00, 0.00 |
| stall-depth_hold | `policy.depth_ff.wrench <- ctl.depth_hold.target` | 0.00, 0.00, 0.15, 0.04, 0.00 |
| stall-depth_hold | `sim.thrust <- thr.cmd` | 0.05, 0.21, 0.07, 0.05, 0.03 |
| stall-nav | `ctl.depth_hold <- nav.state` | 1.51, 0.68, 1.64, 0.21, 0.98 |
| stall-nav | `ctl.depth_hold.target <- nav.state` | 1.51, 0.68, 1.64, 0.21, 0.98 |
| stall-nav | `ctl.wrench <- ctl.depth_hold` | 4.95, 12.11, 0.13, 6.20, 9.60 |
| stall-nav | `nav.state <- nav.imu` | 2.06, 2.83, 1.19, 4.11, 3.16 |
| stall-nav | `nav.state <- nav.depth` | 0.49, 0.29, 0.97, 1.57, 1.17 |
| stall-nav | `nav.state <- nav.attitude` | 0.52, 0.31, 0.97, 1.57, 1.17 |
| stall-nav | `sim.thrust <- thr.cmd` | 0.05, 0.27, 0.02, 0.00, 0.08 |

### How far off the values are, where the as-of join by stamp differs

The largest difference over a condition's runs of one field of the input between the message joined and the message read; `step` is the field's median change from one message to the next.

| condition | output <- input | field | largest | median (of that run) | step |
|---|---|---|---|---|---|
| quiet | `ctl.depth_hold <- nav.state` | `depth_m` | 0.02247 | 0.002877 | 0.002901 |
| quiet | `ctl.depth_hold.target <- nav.state` | `depth_m` | 0.02247 | 0.002877 | 0.002901 |
| quiet | `ctl.wrench <- ctl.depth_hold` | `heave` | 0.4011 | 0.001098 | 0.001124 |
| load | `ctl.depth_hold <- nav.state` | `depth_m` | 0.0194 | 0.0005724 | 0.00289 |
| load | `ctl.depth_hold.target <- nav.state` | `depth_m` | 0.0194 | 0.0005724 | 0.00289 |
| load | `ctl.wrench <- ctl.depth_hold` | `heave` | 0.3194 | 0.001898 | 0.001083 |
| load | `nav.state <- nav.imu` | `temp_c` | 0 | 0 | 0 |
| load | `nav.state <- nav.depth` | `depth_m` | 0.002534 | 0.002534 | 0.005435 |
| load | `nav.state <- nav.attitude` | `pitch` | 0.01234 | 0.01234 | 0.008117 |
| load | `policy.depth_ff.wrench <- ctl.depth_hold.target` | `accel_z` | 2.392 | 0.003364 | 0.01247 |
| delay | `ctl.depth_hold <- nav.state` | `depth_m` | 0.02178 | 0.002735 | 0.00293 |
| delay | `ctl.depth_hold.target <- nav.state` | `depth_m` | 0.02178 | 0.002735 | 0.00293 |
| delay | `ctl.wrench <- ctl.depth_hold` | `heave` | 0.4011 | 0.0008505 | 0.001113 |
| delay | `nav.state <- nav.imu` | `temp_c` | 0 | 0 | 0 |
| delay | `nav.state <- nav.depth` | `depth_m` | 0.02211 | 0.004605 | 0.005424 |
| delay | `nav.state <- nav.attitude` | `pitch` | 0.02314 | 0.007514 | 0.008335 |
| delay | `thr.cmd <- ctl.wrench` | `heave` | 0.01088 | 0.001501 | 0.001096 |
| delay | `thr.out <- ctl.wrench` | `heave` | 0.01088 | 0.001501 | 0.001096 |
| stall-depth_hold | `ctl.depth_hold <- nav.state` | `depth_m` | 0.02282 | 0.001276 | 0.002031 |
| stall-depth_hold | `ctl.depth_hold.target <- nav.state` | `depth_m` | 0.02282 | 0.001276 | 0.002031 |
| stall-depth_hold | `ctl.wrench <- ctl.depth_hold` | `heave` | 0.3042 | 0.000853 | 0.001197 |
| stall-depth_hold | `nav.state <- nav.imu` | `temp_c` | 0 | 0 | 0 |
| stall-depth_hold | `policy.depth_ff.wrench <- ctl.depth_hold.target` | `accel_z` | 0.0702 | 0.007022 | 0.01176 |
| stall-nav | `ctl.depth_hold <- nav.state` | `depth_m` | 0.0224 | 0.01027 | 0.002944 |
| stall-nav | `ctl.depth_hold.target <- nav.state` | `depth_m` | 0.0224 | 0.01027 | 0.002944 |
| stall-nav | `ctl.wrench <- ctl.depth_hold` | `heave` | 0.3975 | 0.001091 | 0.001123 |
| stall-nav | `nav.state <- nav.imu` | `temp_c` | 0 | 0 | 0 |
| stall-nav | `nav.state <- nav.depth` | `depth_m` | 0.02404 | 0.006031 | 0.005604 |
| stall-nav | `nav.state <- nav.attitude` | `pitch` | 0.03816 | 0.00871 | 0.008149 |

### The learning loop's rows against what the policy read

`dataset.depth_ff` is joined by time by design (as-of the anchor's stamp); the policy's output names the `ctl.depth_hold.target` message it read at the same anchor.

| condition | ticks with a row | same message | another | policy read newer | older | rows with a part missing | largest accel_z difference |
|---|---|---|---|---|---|---|---|
| quiet | 23266 | 23266 | 0 | 0 | 0 | 0 | 0 |
| load | 23265 | 23264 | 1 | 0 | 1 | 0 | 0.01681 |
| delay | 23243 | 23243 | 0 | 0 | 0 | 0 | 0 |
| stall-depth_hold | 23487 | 23485 | 2 | 2 | 0 | 0 | 0.009143 |
| stall-nav | 22286 | 22286 | 0 | 0 | 0 | 0 | 0 |

### The same pairs built twice by `hangar dataset build`

`ctl.depth_hold` with its `nav.state` by `Join=provenance` and by `Join=asof:0`: lib/hg's own joins, which must agree with the first table's `ctl.depth_hold <- nav.state`, as-of stamp.

| condition | rows | compared | another nav.state message | provjoin.py's count | missing by reference / by time |
|---|---|---|---|---|---|
| quiet | 23271 | 23268 | 2040 | 2040 | 3 / 2 |
| load | 23271 | 23266 | 95 | 95 | 5 / 3 |
| delay | 23262 | 23257 | 348 | 348 | 5 / 5 |
| stall-depth_hold | 22295 | 22290 | 276 | 276 | 5 / 5 |
| stall-nav | 23495 | 23492 | 236 | 236 | 3 / 3 |

## 2. Stale inputs

Truth from the recorded publish times: the input topic's newest message was older than its `StaleAfter` when the output was published (2 ms each side of the bound counted apart). Flagged = the output's reference to that input carries `stale` or `absent`. `stamp would flag` = the output's own `publish - stamp` exceeds the same bound: what a reader with the message's times alone has.

### delay

| output <- input | outputs | from a stale input | flagged | **unflagged** | slot flag set | fresh but flagged | at the bound | stamp would flag | largest publish - stamp (ms) |
|---|---|---|---|---|---|---|---|---|---|
| `sim.thrust <- thr.cmd` | 93150 | 2 | 0 | 2 | 0 | 0 | 0 (0 flagged) | 0 | 0.012 |

### stall-depth_hold

| output <- input | outputs | from a stale input | flagged | **unflagged** | slot flag set | fresh but flagged | at the bound | stamp would flag | largest publish - stamp (ms) |
|---|---|---|---|---|---|---|---|---|---|
| `policy.depth_ff.wrench <- ctl.depth_hold.target` | 23494 | 827 | 827 | 0 | 827 | 0 | 29 (12 flagged) | 0 | 0.408 |

### stall-nav

| output <- input | outputs | from a stale input | flagged | **unflagged** | slot flag set | fresh but flagged | at the bound | stamp would flag | largest publish - stamp (ms) |
|---|---|---|---|---|---|---|---|---|---|
| `ctl.depth_hold <- nav.state` | 23492 | 827 | 827 | 0 | 827 | 0 | 25 (9 flagged) | 0 | 0.017 |
| `ctl.depth_hold.target <- nav.state` | 23492 | 827 | 827 | 0 | 827 | 0 | 25 (9 flagged) | 0 | 2.373 |

### Does the flag travel

Messages that reference a message carrying slot flag bit 0 (computed from stale inputs), and whether they carry it too.

| condition | output <- input | reference a flagged message | carry the flag | **do not** |
|---|---|---|---|---|
| stall-nav | `ctl.wrench <- ctl.depth_hold` | 837 | 837 | 0 |

### By the length of the stall

Messages of the topics downstream of the stopped module, from the stop to 40 ms after its end. `fresh`: published while the stopped module's own topic was not yet stale (its newest message younger than the bound, less 2 ms); `stale`: while it was (older than the bound plus 2 ms). A message published in the stale part is `flagged` (slot flag bit 0), or `apart` (unflagged, and no chain of references leads from it to the stopped module's topic: the module had stopped using it), or `rests on it, unflagged` (a chain of references leads to a message of that topic), with the largest age of that message at the publish.

| condition | asked (ms) | stalls | topic | fresh | of those flagged | of those `reused` | stale | flagged | apart | **rests on it, unflagged** | its age, largest (ms) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| stall-depth_hold | 20 | 42 | `ctl.wrench` | 126 | 0 | 34 | 0 | 0 | 0 | 0 | - |
| stall-depth_hold | 20 | 42 | `thr.cmd` | 126 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| stall-depth_hold | 40 | 41 | `ctl.wrench` | 163 | 0 | 69 | 0 | 0 | 0 | 0 | - |
| stall-depth_hold | 40 | 41 | `thr.cmd` | 160 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| stall-depth_hold | 80 | 44 | `ctl.wrench` | 180 | 0 | 84 | 75 | 0 | 75 | 0 | - |
| stall-depth_hold | 80 | 44 | `thr.cmd` | 175 | 0 | 0 | 78 | 0 | 72 | 6 | 63.8 |
| stall-depth_hold | 150 | 41 | `ctl.wrench` | 166 | 0 | 77 | 215 | 0 | 215 | 0 | - |
| stall-depth_hold | 150 | 41 | `thr.cmd` | 167 | 0 | 0 | 215 | 0 | 210 | 5 | 63.3 |
| stall-depth_hold | 300 | 42 | `ctl.wrench` | 173 | 0 | 82 | 537 | 0 | 537 | 0 | - |
| stall-depth_hold | 300 | 42 | `thr.cmd` | 171 | 0 | 0 | 531 | 0 | 528 | 3 | 64.5 |
| stall-nav | 20 | 42 | `ctl.depth_hold` | 127 | 0 | 37 | 0 | 0 | 0 | 0 | - |
| stall-nav | 20 | 42 | `ctl.wrench` | 126 | 0 | 10 | 0 | 0 | 0 | 0 | - |
| stall-nav | 20 | 42 | `thr.cmd` | 126 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| stall-nav | 40 | 41 | `ctl.depth_hold` | 162 | 0 | 74 | 0 | 0 | 0 | 0 | - |
| stall-nav | 40 | 41 | `ctl.wrench` | 161 | 0 | 13 | 0 | 0 | 0 | 0 | - |
| stall-nav | 40 | 41 | `thr.cmd` | 161 | 0 | 0 | 0 | 0 | 0 | 0 | - |
| stall-nav | 80 | 44 | `ctl.depth_hold` | 180 | 0 | 81 | 73 | 73 | 0 | 0 | - |
| stall-nav | 80 | 44 | `ctl.wrench` | 183 | 42 | 13 | 71 | 38 | 0 | 33 | 79.4 |
| stall-nav | 80 | 44 | `thr.cmd` | 180 | 0 | 0 | 74 | 0 | 32 | 42 | 83.2 |
| stall-nav | 150 | 41 | `ctl.depth_hold` | 163 | 0 | 78 | 218 | 218 | 0 | 0 | - |
| stall-nav | 150 | 41 | `ctl.wrench` | 165 | 33 | 11 | 219 | 189 | 0 | 30 | 79.3 |
| stall-nav | 150 | 41 | `thr.cmd` | 164 | 0 | 0 | 219 | 0 | 181 | 38 | 82.7 |
| stall-nav | 300 | 42 | `ctl.depth_hold` | 173 | 0 | 80 | 536 | 536 | 0 | 0 | - |
| stall-nav | 300 | 42 | `ctl.wrench` | 172 | 33 | 9 | 537 | 501 | 0 | 36 | 79.1 |
| stall-nav | 300 | 42 | `thr.cmd` | 167 | 0 | 0 | 533 | 0 | 492 | 41 | 83.8 |
