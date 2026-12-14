# V1 detection comparison

Commit 89b85a8 changed the distance grid from EPSG:32644 to EPSG:5235 without refreshing the historical report. V1 carries the same normalized topology with permanent IDs. Distances now use the national grid. Headings now use projected vectors instead of raw degree differences. Deltas below are current minus previous, before wrapping. Different threshold arguments can also alter membership and status. No human decisions transferred.

metric | previous | current
--- | --- | ---
input | D:\SLIIT\4th year 1st semester\Research\PP1\road_network_graph\data\intermediate\c2_sabaragamuwa_direction_normalized_graph.graphml | data/shared/v1/c2_sabaragamuwa_road_network_v1.graphml
candidate_pair_count | 40 | 40
eligible_count | 0 | 0
endpoint_count | 8106 | 8106
nearby_endpoint_pair_count | 47 | 47
needs_review_count | 6 | 6
redundant_pair_count | 7 | 7
rejected_count | 34 | 34
metric_crs | EPSG:32644 | EPSG:5235
search_distance_m | 20.0 | 20.0
max_heading_deviation_degrees | 45.0 | 45.0
heading_crs | EPSG:4326 | EPSG:5235

## Added

[]

## Removed

[]

## Status_Changes

[]

## Retained candidate IDs and changes

candidate_id | previous | current | distance_m_delta | heading_u_degrees_delta | heading_v_degrees_delta | heading_deviation_degrees_delta
--- | --- | --- | --- | --- | --- | ---
candidate-0f70100b8e0714d3 | rejected | rejected | 0.004464 | -0.05173 | -0.056271 | -0.00454
candidate-1074caa167fa8fc1 | rejected | rejected | 0.005132 | -0.05353 | -0.045791 | -0.007739
candidate-18a0c27d46f3cabd | rejected | rejected | 0.002172 | -0.085771 | -0.088177 | 0.002406
candidate-1d14efe6a5c28d64 | rejected | rejected | 0.004355 | -0.000253 | -0.000301 | 4.8e-05
candidate-24c41e0363ee2e9b | rejected | rejected | 0.004107 | -0.040552 | 359.95389 | -0.005558
candidate-26118467dead2980 | rejected | rejected | 0.005033 | -0.054719 | -0.054688 | -3e-05
candidate-304d37da74e6710c | rejected | rejected | 0.004634 | -0.064551 | -0.063425 | 0.001126
candidate-387721c7724fb553 | rejected | rejected | 0.003346 | -0.086523 | -0.068674 | 0.017849
candidate-4088aa20ed75d188 | needs_review | needs_review | 0.00245 | -0.047028 | -0.051916 | -0.004888
candidate-42211c0bdb44e4fd | rejected | rejected | 0.003819 | -0.068163 | -0.075051 | -0.006888
candidate-44b58c53b9775589 | rejected | rejected | 0.005034 | -0.047486 | -0.047087 | 0.000398
candidate-4574c5d87f3a9dae | rejected | rejected | 0.005291 | -0.002483 | -0.002338 | 0.000146
candidate-490a9fa4c46b6838 | needs_review | needs_review | 0.001032 | -0.011939 | -0.0119 | -3.9e-05
candidate-4ba327be27970d7b | needs_review | needs_review | 0.001912 | 0.018124 | 0.021049 | -0.002923
candidate-50b35f904a6c5c7e | rejected | rejected | 0.00525 | -0.049612 | -0.044003 | 0.005611
candidate-53ee47d9b6e6b8e6 | rejected | rejected | 0.004049 | -0.06324 | -0.052043 | -0.011197
candidate-5e547e00d5a1e3ad | rejected | rejected | 0.002618 | -0.042385 | -0.039122 | 0.003264
candidate-678977a7c88a7b2b | rejected | rejected | 0.005167 | -0.007445 | 0.004658 | -0.012104
candidate-69729ef945ef029b | needs_review | needs_review | 0.003328 | -0.050823 | -0.0454 | -0.005423
candidate-6c6e233ae24da57a | rejected | rejected | 0.004255 | -0.047382 | -0.046124 | 0.001259
candidate-74d4f652cf38ec98 | rejected | rejected | 0.003382 | -0.04437 | -0.053941 | 0.009571
candidate-7c9f674524090dd6 | rejected | rejected | 0.003542 | -0.031609 | -0.030993 | 0.000616
candidate-7d97bf36d9b91ad0 | rejected | rejected | 0.004718 | -0.060461 | -0.063219 | 0.002758
candidate-7f53bfcc1ffb6020 | rejected | rejected | 0.002407 | -0.073185 | -0.071402 | -0.001783
candidate-845ae7eb617a8722 | rejected | rejected | 0.003924 | -0.043833 | -0.044617 | -0.000784
candidate-86857aafd01774a0 | rejected | rejected | 0.00382 | -0.032958 | 0.004502 | 0.03746
candidate-8f33660321875be2 | needs_review | needs_review | 0.004908 | -0.003827 | -0.004278 | -0.000451
candidate-99f1184259d6cb87 | rejected | rejected | 0.004484 | -0.047051 | -0.04581 | -0.00124
candidate-9c95b85a49179601 | rejected | rejected | 0.002015 | -0.043375 | -0.043853 | -0.000478
candidate-9e29d69b6bad5283 | rejected | rejected | 0.004941 | -0.044337 | -0.054354 | 0.010016
candidate-a196d02daee34f7d | rejected | rejected | 0.004418 | -0.047212 | -0.044003 | 0.00321
candidate-a7b4083a52d4a012 | rejected | rejected | 0.005251 | -0.04158 | -0.042291 | -0.000709
candidate-aa0097db3a370d9f | rejected | rejected | 0.004367 | -0.055918 | -0.047996 | -0.00792
candidate-b16ebc0b46fde81e | rejected | rejected | 0.003537 | -0.05158 | -0.050582 | -0.000999
candidate-ca70a9675ece166b | needs_review | needs_review | 0.004668 | -0.040648 | -0.040105 | 0.000542
candidate-d04a8de730415b92 | rejected | rejected | 0.005186 | -0.042561 | -0.054141 | -0.01158
candidate-d8d49f0fbae385b6 | rejected | rejected | 0.001855 | -0.042242 | -0.028553 | 0.01369
candidate-e3771c35e8764d33 | rejected | rejected | 0.004223 | -0.054863 | -0.051275 | 0.003588
candidate-ec9afd28afba9f64 | rejected | rejected | 0.003318 | -0.065463 | -0.068887 | -0.003424
candidate-fb32c3156d1da78b | rejected | rejected | 0.00269 | -0.02169 | -0.072052 | 0.050362
