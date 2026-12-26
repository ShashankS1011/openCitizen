#pragma once

#include "SpacePlanetViews.h"

/**
 * Where the fixed cameras of SpacePlanetViews.h stand once Arden and Kharis have their full size: places whose picture is most like the old one.
 * Written by Tools/planet_lab/wide_views.py; whoever adds a camera without a place of its own here looks at the same degrees as before.
 */
namespace SpacePlanetViews
{
	struct FWidePlace { int32 World; double Lat, Lon, Heading, ToLat, ToLon, ToHeading; };
	inline const FWidePlace WidePlaces[] = {
		{FSpaceSystem::Home, 28.8968, 100.6139, 150.0, 28.79491, 100.68856, 156.5}, // foothill, foothill_feet, 50m, 300m, 1500m, 10km, 30km, walk, ascent
		{FSpaceSystem::Home, -47.26967, 87.99568, 330.0, -46.41075, 88.85902, 354.6}, // conifers
		{FSpaceSystem::Home, -22.0916, -165.7153, 100.0, -22.52354, -168.04159, 85.3}, // valley
		{FSpaceSystem::Home, 17.5559, 92.481, 50.0, 18.40120, 91.31589, 293.8}, // alpine
		{FSpaceSystem::Home, -45.6328, 138.2517, 310.0, -45.57831, 138.37687, 314.8}, // snow_ridge
		{FSpaceSystem::Home, 8.7268, 8.7451, 0.0, 8.67229, 8.69883, 337.7}, // steppe
		{FSpaceSystem::Home, 27.27084, 53.90976, 285.0, 26.42786, 50.84980, 144.1}, // beach, shore_beach_walk
		{FSpaceSystem::Home, -2.425314, -63.102192, 60.0, -0.47250, -62.48598, 48.0}, // shore_break, surf_break
		{FSpaceSystem::Home, -10.7014, -20.3982, 40.0, -8.76923, -17.80738, 353.9}, // sea_cliff (not very like)
		{FSpaceSystem::Home, 33.2523, 153.6362, 345.0, 33.42436, 153.97392, 328.3}, // river
		{FSpaceSystem::Home, 11.9815, 150.754, 100.0, 11.87390, 152.16080, 163.4}, // lake
		{FSpaceSystem::Home, 24.1458, 117.3578, 135.0, 21.13605, 115.68733, 133.0}, // gorge_river
		{FSpaceSystem::Home, -42.39933, -119.32287, 150.0, -42.40742, -119.45650, 132.0}, // coast_350m (not very like)
		{FSpaceSystem::Home, -43.30987, -122.09904, 270.0, -46.64858, -121.21479, 289.9}, // range_700m (not very like)
		{FSpaceSystem::Home, 28.7, 100.64, 170.0, 28.78943, 100.72089, 162.3}, // loops_120m
		{FSpaceSystem::Home, 28.665, 100.655, 200.0, 28.68351, 100.78230, 294.2}, // loops_60m
		{FSpaceSystem::Home, 28.665, 100.65, 190.0, 28.74040, 100.64926, 171.4}, // loops_14m
		{FSpaceSystem::Home, -49.0982, -66.6761, 300.0, -50.95307, -62.97065, 317.2}, // flat_valley, flat_valley_50m
		{FSpaceSystem::Home, 7.3829, 165.2608, 120.0, 7.22610, 165.00224, 114.7}, // flat_plain, flat_plain_15m (not very like)
		{FSpaceSystem::Home, 16.4891, 166.6489, 210.0, 17.52310, 165.76138, 226.3}, // flat_edge_5m
		{FSpaceSystem::Home, -20.9672, -90.9306, 10.0, -21.29358, -91.05435, 10.0}, // flat_crest (not very like)
		{FSpaceSystem::Kharis, 57.7884, 41.2677, 20.0, 57.64225, 35.49802, 155.5}, // dunes, dunes_feet, dunes_gold, dunes_dusk, dunes_night
		{FSpaceSystem::Kharis, 8.6678, -155.436, 240.0, 9.09428, -154.96864, 266.3}, // mesa_foot
		{FSpaceSystem::Kharis, 52.0696, 99.0388, 150.0, 53.31092, 102.36060, 82.5}, // red_wall, red_wall_feet, air_50m, air_300m, air_1500m, air_10km, air_30km, 12km, 60km_low, walk, ascent, climb
		{FSpaceSystem::Kharis, 58.4597, -17.577, 0.0, 57.24498, -15.00325, 145.4}, // plain, plain_sky
		{FSpaceSystem::Kharis, 37.7014, -101.053, 300.0, 36.86359, -100.82880, 0.8}, // highland
		{FSpaceSystem::Kharis, -19.9963, 158.811, 330.0, -22.56912, 159.59589, 338.9}, // air_erg_600m, erg_wall
		{FSpaceSystem::Home, -9.54537, -80.33434, 165.0, -9.62967, -80.08934, 106.1}, // ravine, card_ravine (not very like)
		{FSpaceSystem::Home, 10.8584, 110.6472, 140.0, 10.88426, 107.74884, 138.6}, // lake_woods (not very like)
		{FSpaceSystem::Home, 22.06425, -60.885, 180.0, 20.98686, -61.19042, 359.1}, // river_wall (not very like)
		{FSpaceSystem::Home, 34.8324, -161.4856, 0.0, 33.62005, -162.95936, 15.3}, // river_dome
		{FSpaceSystem::Home, -41.0347, -154.4166, 280.0, -43.62951, -156.70298, 291.3}, // cove (not very like)
		{FSpaceSystem::Home, -45.2211, -130.32, 220.0, -44.33427, -126.15004, 162.0}, // snow_face (not very like)
		{FSpaceSystem::Home, 17.2301, -57.8315, 20.0, 16.93422, -58.31182, 11.5}, // forest_wall
		{FSpaceSystem::Home, 24.3851, -167.6552, 270.0, 24.52157, -166.72308, 270.0}, // quiver_plain, plain_foot
		{FSpaceSystem::Home, -43.674, 145.57, 20.0, -44.28575, 144.94722, 210.9}, // lake_300m
		{FSpaceSystem::Home, 22.0, 56.0, 300.0, 24.39924, 57.46146, 354.0}, // ria_1300m (not very like)
		{FSpaceSystem::Kharis, 1.45, -118.99, 135.0, 0.63635, -120.91820, 166.4}, // card_canyon, towers (not very like)
		{FSpaceSystem::Kharis, 71.765, -116.4985, 150.0, 72.72448, -116.52917, 41.0}, // card_lava_dunes
		{FSpaceSystem::Kharis, 31.62, 148.407, 0.0, 31.50580, 148.32492, 348.7}, // card_star_dunes
		{FSpaceSystem::Kharis, 36.4645, -39.617, 60.0, 36.55245, -39.23186, 132.3}, // card_dune_rim
		{FSpaceSystem::Kharis, -28.514, -173.638, 45.0, -26.51120, -172.03768, 74.4}, // card_yardangs
		{FSpaceSystem::Kharis, -9.05, 104.3, 0.0, -10.71090, 106.12760, 2.4}, // card_cones
		{FSpaceSystem::Home, 27.269, 53.915, 300.0, 25.72966, 51.07934, 114.7}, // shore_beach (not very like)
		{FSpaceSystem::Home, 27.066, 58.54, 30.0, 30.32485, 59.35533, 0.0}, // shore_tideflat
		{FSpaceSystem::Home, -4.755, 103.3767, 260.0, -5.75384, 105.13312, 31.8}, // card_gorge
		{FSpaceSystem::Home, -38.6245, -52.675, 160.0, -37.28477, -53.67240, 151.2}, // card_lava_coast
		{FSpaceSystem::Home, 4.06, 32.4, 0.0, 4.51677, 32.94769, 116.6}, // card_cone
		{FSpaceSystem::Home, -27.74, 124.84, 30.0, -27.44343, 125.03360, 29.9}, // card_river_plain (not very like)
		{FSpaceSystem::Home, 22.102, 56.276, 290.0, 24.02919, 57.19158, 345.1}, // card_drowned_valley (not very like)
		{FSpaceSystem::Home, -44.027, -163.952, 20.0, -43.21540, -165.71597, 22.0}, // card_lake (not very like)
		{FSpaceSystem::Kharis, 37.84, 17.3002, 160.0, 38.36312, 17.44431, 263.1}, // butte
		{FSpaceSystem::Kharis, 19.6439, 128.6091, 20.0, 22.09629, 130.16229, 20.5}, // red_mesa, wall_low (not very like)
		{FSpaceSystem::Kharis, -44.632, -30.4056, 240.0, -44.62945, -30.20848, 229.4}, // great_wall
		{FSpaceSystem::Kharis, 1.33, -118.88, 330.0, 1.85823, -120.85941, 181.1}, // canyon_wall, wall_140m (not very like)
		{FSpaceSystem::Kharis, 24.2742, 55.8777, 280.0, 24.15964, 55.82581, 10.7}, // sand_sea
		{FSpaceSystem::Kharis, -43.01, -99.1164, 280.0, -42.01383, -101.26018, 246.6}, // scrub_plain, flat_noon, flat_low, dust_comes
		{FSpaceSystem::Kharis, -8.0, 70.0, 60.0, -5.69671, 68.17375, 199.1}, // dunes_500m, namib_12km
		{FSpaceSystem::Kharis, 36.1526, -73.062, 200.0, 34.83292, -74.73775, 231.3}, // erg
		{FSpaceSystem::Kharis, 24.5031, -79.6079, 60.0, 24.49771, -79.66640, 42.5}, // erg_600m
		{FSpaceSystem::Kharis, 27.97615, 129.46124, 220.0, 25.25791, 130.51677, 220.5}, // crest_edge (not very like)
		{FSpaceSystem::Kharis, 30.28575, 28.71771, 130.0, 30.57177, 32.05328, 104.1}, // crest_slope
		{FSpaceSystem::Home, 22.06081, -60.91439, 45.0, 21.91852, -60.30273, 160.0}, // rocks_arden_foot (not very like)
		{FSpaceSystem::Home, 22.056, -60.88, 300.0, 21.92715, -61.67051, 338.1}, // rocks_arden_slope (not very like)
		{FSpaceSystem::Home, 22.06285, -60.88765, 40.0, 21.87654, -60.53726, 150.5}, // rocks_arden_150m, rocks_arden_600m (not very like)
		{FSpaceSystem::Home, 45.9995, 76.6305, 200.0, 44.06546, 129.31459, 58.4}, // meadow_foot, meadow_30m, meadow_300m, meadow_5m (more/like_meadow: moist, short turf at the feet, open to 1,500 m; before 45.73399, 77.34985, 322.3, dry and in a tall stand)
		{FSpaceSystem::Home, 31.8255, 77.7485, 120.0, 33.18254, 78.55721, 226.1}, // pasture_foot, pasture_30m, pasture_5m, pasture_12m
		{FSpaceSystem::Home, 31.89, -141.42, 0.0, 31.25091, -143.15609, 326.4}, // steppe_foot, steppe_30m, steppe_300m, fair_ground, fair_level, fair_above, fair_gold, above_gold, climb, among
		{FSpaceSystem::Home, 22.0125, 55.975, 60.0, 24.38289, 56.99247, 29.1}, // glade_foot (not very like)
		{FSpaceSystem::Home, 9.10955, 91.90982, 179.0, 8.92966, 92.63278, 197.9}, // crag_foot
		{FSpaceSystem::Home, 9.11231, 91.91022, 184.0, 8.77666, 92.33695, 173.0}, // crag_55m
		{FSpaceSystem::Home, 9.13418, 91.91193, 184.0, 8.95472, 92.40605, 220.8}, // crag_300m
		{FSpaceSystem::Home, 9.28592, 91.92378, 184.0, 8.75639, 92.32734, 38.8}, // crag_2km
		{FSpaceSystem::Home, 28.64998, -148.84599, 132.0, 26.32677, -149.97698, 72.1}, // crag2_110m
		{FSpaceSystem::Home, -46.70491, -51.1923, 325.0, -47.00674, -49.70919, 157.5}, // crag3_55m
		{FSpaceSystem::Kharis, 1.43673, -118.94088, 330.0, 1.48287, -120.81024, 321.1}, // rocks_kharis_foot (not very like)
		{FSpaceSystem::Kharis, 1.4367, -118.9409, 330.0, 1.78254, -120.71249, 356.5}, // rocks_kharis_150m (not very like)
		{FSpaceSystem::Kharis, 1.45, -118.99, 60.0, 1.43427, -120.76592, 35.1}, // rocks_kharis_600m
		{FSpaceSystem::Kharis, 1.345, -118.8887, 330.0, 2.23835, -120.93559, 245.0}, // wall_5m (not very like)
		{FSpaceSystem::Kharis, 1.3437, -118.8879, 330.0, 1.09051, -121.01047, 204.8}, // wall_50m (not very like)
		{FSpaceSystem::Kharis, 1.3091, -118.8679, 330.0, 0.60194, -121.06437, 329.8}, // wall_300m (not very like)
		{FSpaceSystem::Kharis, 1.0868, -118.7396, 330.0, 1.21560, -120.75173, 332.4}, // wall_2km (not very like)
		{FSpaceSystem::Kharis, -27.5162, -131.4906, 300.0, -25.78406, -131.81402, 7.7}, // wash_foot, wash_30m
		{FSpaceSystem::Kharis, -25.6331, -156.4062, 285.0, -26.68585, -154.85527, 329.7}, // flow_front (not very like)
		{FSpaceSystem::Kharis, 32.0571, 38.2335, 270.0, 31.17439, 40.39201, 246.6}, // steepest_step (not very like)
		{FSpaceSystem::Kharis, 12.468, -150.364, 20.0, 12.82005, -149.12711, 127.9}, // sand_300m
		{FSpaceSystem::Home, 18.776305, -80.413289, 325.0, 18.77752, -80.41228, 355.9}, // surf, beach_gold, beach_set, beach_dusk, beach_night
		{FSpaceSystem::Home, 18.776305, -80.413289, 20.0, 18.77669, -80.41306, 358.8}, // coast_120m
		{FSpaceSystem::Home, 18.7677, -80.3617, 20.0, 18.76829, -80.36136, 354.5}, // coast_800m
		{FSpaceSystem::Home, 1.9508, 25.7191, 270.0, 1.95090, 25.71980, 314.0}, // open_6m, open_900m, open_8km, storm_comes, storm_flight, rain_arrives, night_storm
		{FSpaceSystem::Kharis, -21.737, 149.652, 341.0, -21.44514, 151.05102, 120.1}, // dust_far
		{FSpaceSystem::Kharis, -20.0, 149.1, 341.0, -20.35954, 149.54394, 313.5}, // dust_near
		{FSpaceSystem::Kharis, -19.0, 148.75, 341.0, -20.44170, 149.47292, 60.1}, // dust_inside
		{FSpaceSystem::Kharis, -20.4, 149.26, 341.0, -21.39403, 151.24951, 74.8}, // dust_dusk
		{FSpaceSystem::Home, 63.5, 100.0, 20.0, 62.83394, 99.34374, 268.6}, // night_below
		{FSpaceSystem::Home, 22.01, -60.96, 45.0, 21.42154, -61.08794, 85.4}, // ship_5km, ship_12km, ship_30km, flight, fast (not very like)
		{FSpaceSystem::Kharis, 1.6, -119.14, 135.0, 1.80068, -120.96372, 357.6}, // fast, flight (not very like)
		{FSpaceSystem::Home, 7.21, -71.08, 0.0, 6.54865, -70.75497, 352.9}, // film_wood
		{FSpaceSystem::Home, 27.0642, 58.5396, 190.0, 27.94229, 58.03010, 192.2}, // film_flat
		{FSpaceSystem::Home, 27.082, 58.544, 190.0, 30.32399, 59.43544, 246.6}, // film_flat_high
		{FSpaceSystem::Home, 7.1516, -71.0999, 180.0, 7.50338, -71.14402, 177.8}, // film_walk
	};

	template <class T> void StandWide(T& One)
	{
		if (!bWide) { return; }
		for (const FWidePlace& P : WidePlaces)
		{
			if (P.World == One.World && P.Lat == One.Lat && P.Lon == One.Lon && P.Heading == One.Heading) { One.Lat = P.ToLat; One.Lon = P.ToLon; One.Heading = P.ToHeading; return; }
		}
	}
	/** The same for a place given on the command line, whichever way it looks: it turns as the camera did that stands there. */
	inline void StandWideFilm(const int32 World, double& Lat, double& Lon, double& Heading)
	{
		if (!bWide) { return; }
		for (const FWidePlace& P : WidePlaces)
		{
			if (P.World == World && FMath::Abs(P.Lat - Lat) < 1e-5 && FMath::Abs(P.Lon - Lon) < 1e-5) { Heading += P.ToHeading - P.Heading; Lat = P.ToLat; Lon = P.ToLon; return; }
		}
	}
}
