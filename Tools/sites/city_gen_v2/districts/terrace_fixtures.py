"""Measured footings for the corrected terrace footprints.

Original tape addresses and poses stay fixed. Each target preserves the
asset, scale and yaw except for the bench shelter turned along its new kerb.
Replay is limited to the ground with repaired terrace outlines. Entries are
in metres. Tree 20742 and crown 51086 must move as a pair.
"""

# (city instance index, original ID, required source pose, target)
REFITS = (
    (13414, "mktr_ticket_holo_kiosk_2m", [1030.93, 67.38, 4.14, -34.9], [1030.2605, 67.2608, 3.9605]),
    (13612, "mkst_tall_civic_streetlamp_7m", [2571.59, -269.22, 5.14, 67.46], [2571.59, -269.22, 4.4202]),
    (13614, "mkf_civic_planter_bench_4m", [2580.43, -247.92, 5.14, 67.46], [2580.43, -247.92, 4.4417]),
    (13671, "mkst_tall_civic_streetlamp_7m", [2997.85, 217.12, 5.14, -33.67], [2997.85, 217.12, 4.2436]),
    (13673, "mkst_civic_water_fountain_dispenser_2m", [3006.69, 211.23, 5.14, -33.67], [3006.69, 211.23, 4.2529]),
    (13676, "mkst_tall_civic_streetlamp_7m", [3034.15, 185.08, 5.14, -47.78], [3034.15, 185.08, 4.3576]),
    (13679, "mkl_atrium_planter_bench_4m", [3025.99, 194.07, 5.14, -47.78], [3025.99, 194.07, 4.3089]),
    (13680, "mku_grimy_vending_kiosk_2m", [3042.31, 176.09, 5.14, -47.78], [3042.31, 176.09, 4.3994]),
    (13682, "mkst_tall_civic_streetlamp_7m", [3061.09, 151.33, 5.14, -56.98], [3061.09, 151.33, 4.741]),
    (13980, "mkl_potted_palm_planter", [1026.68, 230.51, 5.64, 250.44], [1026.0392, 230.7377, 4.88]),
    (14011, "mkhs_sculpted_olive_tree_planter_3m", [1162.29, 685.71, 10.14, 255.67], [1162.8749, 686.0569, 10.0271]),
    (14744, "mkf_awning_membrane_civic_4m", [-3161.99, -508.97, 4.14, 153.55], [-3163.1214, -511.2441, 4.136]),
    (14817, "mkhs_sculpted_olive_tree_planter_3m", [2718.36, 120.87, 5.14, 59.12], [2714.927, 122.923, 5.136]),
    (14917, "mkst_tall_civic_streetlamp_7m", [3178.3, 970.12, 23.151, 140.63], [3178.3667, 969.4433, 23.136]),
    (15049, "mkst_tall_civic_streetlamp_7m", [2228.51, 2463.79, 66.14, 160.96], [2228.51, 2463.79, 65.695]),
    (20739, "mkst_neighborhood_holo_map_kiosk_3m", [-68.65, 921.76, 19.64, 270.0], [-65.4364, 921.5578, 18.0675]),
    (20742, "mkst_tree_grate_planter_bed_4m", [-68.65, 933.28, 19.64, 270.0], [-64.0554, 937.7353, 19.636]),
    (32733, "mkst_tall_civic_streetlamp_7m", [2462.68, -478.24, 5.14, 282.0], [2462.68, -478.24, 4.8572]),
    (32735, "mku_worn_holo_menu_board_2m", [2461.49, -472.6, 5.14, 282.0], [2461.49, -472.6, 4.9444]),
    (35033, "mkst_tall_civic_streetlamp_7m", [3420.73, -57.2, 16.14, 192.0], [3420.73, -57.2, 15.2793]),
    (35036, "mktr_emergency_comm_pillar_2m", [3426.36, -56.0, 16.14, 192.0], [3426.36, -56.0, 15.4443]),
    (35447, "mkf_sculpted_planter_tree", [2984.31, 234.49, 5.14, 192.0], [3015.9365, 211.6698, 5.136]),
    (35842, "mkst_tall_civic_streetlamp_7m", [3547.64, 500.07, 27.64, 12.0], [3547.64, 500.07, 27.3285]),
    (35843, "mkf_civic_planter_bench_4m", [3553.74, 501.36, 27.64, 12.0], [3553.74, 501.36, 27.3684]),
    (35844, "mkst_solar_shade_pergola_6m", [3571.12, 505.05, 27.64, 12.0], [3571.4904, 505.6203, 27.4886]),
    (35845, "mkst_tree_grate_planter_bed_4m", [3564.54, 503.66, 27.64, 12.0], [3562.04, 507.9901, 27.636]),
    (35846, "mkf_sculpted_planter_tree", [3577.69, 506.45, 27.64, 12.0], [3578.0604, 507.0203, 27.537]),
    (36384, "mku_industrial_air_scrubber_3m", [1118.69, 490.26, 7.209, 14.44], [1139.995, 495.7461, 7.0434]),
    (39201, "mkst_tall_civic_streetlamp_7m", [-712.1, 2560.53, 49.64, 76.0], [-712.1, 2560.53, 48.8661]),
    (39203, "mkf_civic_planter_bench_4m", [-710.58, 2566.62, 49.64, 76.0], [-713.7387, 2565.9946, 49.636]),
    (39205, "mkst_tall_civic_streetlamp_7m", [-706.26, 2583.97, 49.64, 76.0], [-706.26, 2583.97, 49.2957]),
    (40414, "mkst_parcel_drop_locker_bank_4m", [-2657.29, 2088.17, 61.64, -14.0], [-2657.29, 2088.17, 61.4972]),
    (40416, "mkst_low_path_bollard_cluster_4m", [-2651.2, 2086.66, 61.64, -14.0], [-2651.2, 2086.66, 61.5236]),
    (41819, "mkst_tall_civic_streetlamp_7m", [-463.39, 386.09, 7.152, 10.06], [-463.7794, 385.5326, 6.55]),
    (41916, "mktr_platform_bench_and_shelter_6m", [-361.59, 685.89, 17.64, -51.01], [-397.34, 672.64, 16.856, 90.0]),
    (49947, "mkhs_sculpted_olive_tree_planter_3m", [508.06, 2287.4, 46.651, 330.0], [500.6313, 2271.0045, 46.636]),
    (51086, "meridian_next_olive_crown", [-68.65, 933.28, 19.527, 129.3, 0.0, 0.0, 1.1027], [-64.0554, 937.7353, 19.523]),
)
