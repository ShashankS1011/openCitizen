#pragma once

#include "CoreMinimal.h"
#include "PlanetSizes.h"
#include "SpaceSystem.h"

/**
 * The natural ground's fixed cameras, shared by the ground and sky stages and reused for every comparison.
 * Places come from Tools/planet_lab ("find", "aim", "view"). A new world needs rows here, not code.
 */
namespace SpacePlanetViews
{
	inline constexpr double Noon = 56., Low = 8.;
	inline constexpr bool bWide = planet::kArdenRadiusM > 800000.; // the weather stands elsewhere on worlds of full size

	struct FView
	{
		int32 Stage;
		const TCHAR* Name;
		int32 World;
		double Lat, Lon;   // degrees, PlanetCore axes
		double Heading;    // degrees east of north
		double EyeM;       // above the ground or the water
		double Pitch;
		float Fov;         // across
		double Sun;        // height, degrees
		double SunSide = 70.; // degrees clockwise from the heading
	};

	inline const FView Views[] = {
		// Arden on foot.
		{880, TEXT("foothill"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 1.72, 1., 78.f, Noon},
		{880, TEXT("foothill_feet"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 1.72, -52., 78.f, Noon},
		{880, TEXT("conifers"), FSpaceSystem::Home, -47.26967, 87.99568, 330., 1.72, 0., 78.f, Noon},
		{880, TEXT("valley"), FSpaceSystem::Home, -22.0916, -165.7153, 100., 1.72, 0., 78.f, Noon},
		{880, TEXT("alpine"), FSpaceSystem::Home, 17.5559, 92.4810, 50., 1.72, -3., 78.f, Noon},
		{880, TEXT("snow_ridge"), FSpaceSystem::Home, -45.6328, 138.2517, 310., 1.72, -3., 78.f, Noon},
		{880, TEXT("steppe"), FSpaceSystem::Home, 8.7268, 8.7451, 0., 1.72, 0., 78.f, Noon},
		{880, TEXT("beach"), FSpaceSystem::Home, 27.27084, 53.90976, 285., 1.72, -4., 78.f, Noon},
		{880, TEXT("shore_break"), FSpaceSystem::Home, -2.425314, -63.102192, 60., 1.72, -14., 78.f, Noon},
		{880, TEXT("sea_cliff"), FSpaceSystem::Home, -10.7014, -20.3982, 40., 20., -8., 78.f, Noon},
		{880, TEXT("river"), FSpaceSystem::Home, 33.2523, 153.6362, 345., 1.72, -7., 78.f, Noon},
		{880, TEXT("lake"), FSpaceSystem::Home, 11.9815, 150.7540, 100., 1.72, -6., 78.f, Noon},
		{880, TEXT("gorge_river"), FSpaceSystem::Home, 24.1458, 117.3578, 135., 1.72, -5., 78.f, Noon},
		// Arden from the air, over one place so that every height shows the same country.
		{881, TEXT("50m"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 50., -10., 78.f, Noon},
		{881, TEXT("300m"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 300., -14., 78.f, Noon},
		{881, TEXT("1500m"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 1500., -18., 78.f, Noon},
		{881, TEXT("coast_350m"), FSpaceSystem::Home, -42.39933, -119.32287, 150., 350., -10., 78.f, Noon},
		{881, TEXT("range_700m"), FSpaceSystem::Home, -43.30987, -122.09904, 270., 700., -6., 78.f, Noon},
		{881, TEXT("10km"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 10000., -24., 78.f, Noon},
		{881, TEXT("30km"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 30000., -34., 78.f, Noon},
		// A river of the plains in its loops: sand inside the bends, a cut bank outside.
		{881, TEXT("loops_120m"), FSpaceSystem::Home, 28.7000, 100.6400, 170., 120., -14., 78.f, 45.},
		{881, TEXT("loops_60m"), FSpaceSystem::Home, 28.6650, 100.6550, 200., 60., -14., 78.f, 45.},
		{881, TEXT("loops_14m"), FSpaceSystem::Home, 28.6650, 100.6500, 190., 14., -10., 78.f, 45.},
		// Far woods seen flat (more/far_view.cpp): a wooded slope across open land, woods behind woods to the horizon, a wood's edge, woods against the sky.
		{881, TEXT("flat_valley"), FSpaceSystem::Home, -49.0982, -66.6761, 300., 1.72, 1., 60.f, 40.},
		{881, TEXT("flat_valley_50m"), FSpaceSystem::Home, -49.0982, -66.6761, 300., 50., -4., 60.f, 40.},
		{881, TEXT("flat_plain"), FSpaceSystem::Home, 7.3829, 165.2608, 120., 1.72, 1., 60.f, 40.},
		{881, TEXT("flat_plain_15m"), FSpaceSystem::Home, 7.3829, 165.2608, 120., 15., -2., 60.f, 40.},
		{881, TEXT("flat_edge_5m"), FSpaceSystem::Home, 16.4891, 166.6489, 210., 5., 0., 60.f, 40.},
		{881, TEXT("flat_crest"), FSpaceSystem::Home, -20.9672, -90.9306, 10., 1.72, 4., 60.f, 40.},
		// Arden from space.
		{882, TEXT("100km"), FSpaceSystem::Home, 22., 92., 60., 100000., -40., 70.f, Noon},
		{882, TEXT("400km_land"), FSpaceSystem::Home, 10., 100., 40., 400000., -45., 70.f, Noon},
		{882, TEXT("400km_coast"), FSpaceSystem::Home, 10., 20., 90., 400000., -45., 70.f, 40.},
		{882, TEXT("globe_east"), FSpaceSystem::Home, 8., 95., 0., 1500000., -90., 60.f, 55.},
		{882, TEXT("globe_west"), FSpaceSystem::Home, 5., -90., 0., 1500000., -90., 60.f, 55.},
		// Kharis on foot.
		{883, TEXT("dunes"), FSpaceSystem::Kharis, 57.7884, 41.2677, 20., 1.72, 1., 78.f, Noon},
		{883, TEXT("dunes_feet"), FSpaceSystem::Kharis, 57.7884, 41.2677, 20., 1.72, -52., 78.f, Noon},
		{883, TEXT("mesa_foot"), FSpaceSystem::Kharis, 8.6678, -155.4360, 240., 1.72, 1., 78.f, Noon},
		{883, TEXT("red_wall"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 1.72, 1., 78.f, Noon},
		{883, TEXT("red_wall_feet"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 1.72, -52., 78.f, Noon},
		{883, TEXT("plain"), FSpaceSystem::Kharis, 58.4597, -17.5770, 0., 1.72, 0., 78.f, Noon},
		{883, TEXT("highland"), FSpaceSystem::Kharis, 37.7014, -101.0530, 300., 1.72, 0., 78.f, Noon},
		// Kharis from the air.
		{883, TEXT("air_50m"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 50., -10., 78.f, Noon},
		{883, TEXT("air_300m"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 300., -14., 78.f, Noon},
		{883, TEXT("air_1500m"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 1500., -18., 78.f, Noon},
		{883, TEXT("air_erg_600m"), FSpaceSystem::Kharis, -19.9963, 158.8110, 330., 600., -14., 78.f, Noon},
		{883, TEXT("air_10km"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 10000., -24., 78.f, Noon},
		{883, TEXT("air_30km"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 30000., -34., 78.f, Noon},
		// Kharis from space.
		{885, TEXT("100km"), FSpaceSystem::Kharis, 40., 95., 150., 100000., -42., 70.f, Noon},
		{885, TEXT("400km"), FSpaceSystem::Kharis, 10., 100., 40., 400000., -48., 70.f, 40.},
		{885, TEXT("globe_a"), FSpaceSystem::Kharis, 10., 95., 0., 900000., -90., 60.f, 55.},
		{885, TEXT("globe_b"), FSpaceSystem::Kharis, 5., -110., 0., 900000., -90., 60.f, 55.},
		// The open country as it is now, from places chosen in it (Tools/planet_lab "vista"); the rows above stand where the older land was.
		{894, TEXT("ravine"), FSpaceSystem::Home, -9.54537, -80.33434, 165., 1.72, 10., 78.f, Noon},
		{894, TEXT("lake_woods"), FSpaceSystem::Home, 10.8584, 110.6472, 140., 1.72, 0., 78.f, Low},
		{894, TEXT("river_wall"), FSpaceSystem::Home, 22.06425, -60.88500, 180., 1.72, 6., 78.f, Noon},
		{894, TEXT("river_dome"), FSpaceSystem::Home, 34.8324, -161.4856, 0., 1.72, 3., 78.f, Noon},
		{894, TEXT("cove"), FSpaceSystem::Home, -41.0347, -154.4166, 280., 1.72, 2., 78.f, Noon},
		{894, TEXT("snow_face"), FSpaceSystem::Home, -45.2211, -130.32, 220., 1.72, 6., 78.f, Noon},
		{894, TEXT("forest_wall"), FSpaceSystem::Home, 17.2301, -57.8315, 20., 1.72, 6., 78.f, Noon},
		{894, TEXT("quiver_plain"), FSpaceSystem::Home, 24.3851, -167.6552, 270., 1.72, 6., 84.f, 28., 62.},
		{894, TEXT("lake_300m"), FSpaceSystem::Home, -43.674, 145.57, 20., 300.0, -16., 78.f, Noon},
		{894, TEXT("ria_1300m"), FSpaceSystem::Home, 22.0, 56.0, 300., 1300.0, -22., 78.f, Noon},
		{894, TEXT("snow_range_4km"), FSpaceSystem::Home, -46.0, -128.0, 30., 4000.0, -20., 78.f, Noon},
		// The ten postcards and a lake: filmed in every round from the same places, to see the worlds grow.
		{897, TEXT("card_canyon"), FSpaceSystem::Kharis, 1.45, -118.99, 135., 120., -10., 70.f, Noon},
		{897, TEXT("card_lava_dunes"), FSpaceSystem::Kharis, 71.765, -116.4985, 150., 90., -8., 65.f, Noon},
		{897, TEXT("card_star_dunes"), FSpaceSystem::Kharis, 31.620, 148.407, 0., 90., -10., 65.f, Low},
		{897, TEXT("card_dune_rim"), FSpaceSystem::Kharis, 36.4645, -39.6170, 60., 220., -16., 65.f, Low},
		{897, TEXT("card_yardangs"), FSpaceSystem::Kharis, -28.514, -173.638, 45., 60., -8., 65.f, Noon},
		{897, TEXT("card_cones"), FSpaceSystem::Kharis, -9.05, 104.30, 0., 260., -10., 65.f, Noon},
		{896, TEXT("shore_beach_walk"), FSpaceSystem::Home, 27.27084, 53.90976, 285., 1.7, -4., 75.f, Noon},
		{896, TEXT("shore_beach"), FSpaceSystem::Home, 27.2690, 53.9150, 300., 110., -16., 65.f, Noon},
		{896, TEXT("shore_tideflat"), FSpaceSystem::Home, 27.0660, 58.5400, 30., 190., -22., 65.f, Noon},
		{896, TEXT("card_gorge"), FSpaceSystem::Home, -4.7550, 103.3767, 260., 140., -14., 65.f, Noon},
		{896, TEXT("card_lava_coast"), FSpaceSystem::Home, -38.6245, -52.675, 160., 110., -12., 65.f, Noon},
		{896, TEXT("card_cone"), FSpaceSystem::Home, 4.06, 32.40, 0., 180., -8., 60.f, Noon},
		{896, TEXT("card_ravine"), FSpaceSystem::Home, -9.54537, -80.33434, 165., 90., -12., 70.f, Noon},
		{896, TEXT("card_river_plain"), FSpaceSystem::Home, -27.74, 124.84, 30., 260., -14., 65.f, Noon},
		{896, TEXT("card_drowned_valley"), FSpaceSystem::Home, 22.102, 56.276, 290., 450., -14., 65.f, Noon},
		{896, TEXT("card_lake"), FSpaceSystem::Home, -44.027, -163.952, 20., 70., -10., 65.f, Noon},
		{895, TEXT("butte"), FSpaceSystem::Kharis, 37.8400, 17.3002, 160., 1.72, 4., 78.f, Noon},
		{895, TEXT("red_mesa"), FSpaceSystem::Kharis, 19.6439, 128.6091, 20., 1.72, 4., 78.f, Noon},
		{895, TEXT("great_wall"), FSpaceSystem::Kharis, -44.632, -30.4056, 240., 1.72, 4., 78.f, Noon},
		{895, TEXT("towers"), FSpaceSystem::Kharis, 1.45, -118.99, 135., 1.72, 2., 78.f, Noon},
		{895, TEXT("canyon_wall"), FSpaceSystem::Kharis, 1.33, -118.88, 330., 1.72, 6., 78.f, Noon},
		{895, TEXT("sand_sea"), FSpaceSystem::Kharis, 24.2742, 55.8777, 280., 1.72, 1., 78.f, Noon},
		{895, TEXT("wall_low"), FSpaceSystem::Kharis, 19.6439, 128.6091, 20., 1.72, 4., 78.f, Low},
		{895, TEXT("scrub_plain"), FSpaceSystem::Kharis, -43.01, -99.1164, 280., 1.72, 1., 78.f, 30., 69.},
		{895, TEXT("dunes_500m"), FSpaceSystem::Kharis, -8.0, 70.0, 60., 500.0, -16., 78.f, Noon},
		{895, TEXT("namib_12km"), FSpaceSystem::Kharis, -8.0, 70.0, 60., 12000.0, -32., 78.f, Noon},
		{883, TEXT("erg_wall"), FSpaceSystem::Kharis, -19.9963, 158.8110, 330., 1.72, 1., 78.f, Noon},
		{895, TEXT("erg"), FSpaceSystem::Kharis, 36.1526, -73.0620, 200., 1.72, 2., 78.f, Low},
		{895, TEXT("erg_600m"), FSpaceSystem::Kharis, 24.5031, -79.6079, 60., 600.0, -22., 78.f, Low},
		// Beside a real crest (more/crest_view.cpp; with -GreatDunes): the average place on deep sand has none within sight.
		{895, TEXT("crest_edge"), FSpaceSystem::Kharis, 27.97615, 129.46124, 220., 1.72, 1., 78.f, 26., 70.},
		{895, TEXT("crest_slope"), FSpaceSystem::Kharis, 30.28575, 28.71771, 130., 1.72, 4., 78.f, 26., 70.},
		// Rock meshes on the open slopes: one valley side on Arden, one mesa country on Kharis, from the foot, 12, 150 and 600 m.
		{899, TEXT("rocks_arden_foot"), FSpaceSystem::Home, 22.06081, -60.91439, 45., 1.72, 14., 78.f, Noon},
		{899, TEXT("rocks_arden_slope"), FSpaceSystem::Home, 22.0560, -60.8800, 300., 12., 0., 78.f, Noon},
		{899, TEXT("rocks_arden_150m"), FSpaceSystem::Home, 22.06285, -60.88765, 40., 150., -12., 70.f, Noon},
		{899, TEXT("rocks_arden_600m"), FSpaceSystem::Home, 22.06285, -60.88765, 40., 600., -20., 70.f, Noon},
		// The land as it is walked on: relief with a cause and plants in layers (-PriorBumps -PriorMeadow: without). A meadow, a pasture, the dry steppe, a gap in a wood, a grass plain.
		{899, TEXT("meadow_foot"), FSpaceSystem::Home, 45.9995, 76.6305, 200., 1.72, -3., 78.f, 34.},
		{899, TEXT("meadow_30m"), FSpaceSystem::Home, 45.9995, 76.6305, 200., 30., -10., 78.f, 34.},
		{899, TEXT("meadow_300m"), FSpaceSystem::Home, 45.9995, 76.6305, 200., 300., -14., 78.f, 34.},
		{899, TEXT("pasture_foot"), FSpaceSystem::Home, 31.8255, 77.7485, 120., 1.72, -3., 78.f, 34.},
		{899, TEXT("pasture_30m"), FSpaceSystem::Home, 31.8255, 77.7485, 120., 30., -10., 78.f, 34.},
		{899, TEXT("steppe_foot"), FSpaceSystem::Home, 31.89, -141.42, 0., 1.72, -3., 78.f, 34.},
		{899, TEXT("steppe_30m"), FSpaceSystem::Home, 31.89, -141.42, 0., 30., -10., 78.f, 34.},
		{899, TEXT("steppe_300m"), FSpaceSystem::Home, 31.89, -141.42, 0., 300., -14., 78.f, 34.},
		{899, TEXT("glade_foot"), FSpaceSystem::Home, 22.0125, 55.9750, 60., 1.72, -6., 78.f, 34.},
		{899, TEXT("plain_foot"), FSpaceSystem::Home, 24.3851, -167.6552, 270., 1.72, -2., 78.f, 34.},
		// Whole outcrops (more/crop_scene.cpp gives the places; -PriorOutcrops: the land without them): at the foot, across the meadow, from the air; then the largest, and a third of another kind.
		{899, TEXT("crag_foot"), FSpaceSystem::Home, 9.10955, 91.90982, 179., 1.72, 6., 78.f, 18., -115.},
		{899, TEXT("crag_55m"), FSpaceSystem::Home, 9.11231, 91.91022, 184., 1.72, 4., 70.f, 18., -115.},
		{899, TEXT("crag_300m"), FSpaceSystem::Home, 9.13418, 91.91193, 184., 40., -6., 60.f, 26., -115.},
		{899, TEXT("crag_2km"), FSpaceSystem::Home, 9.28592, 91.92378, 184., 300., -8., 60.f, 26., -115.},
		{899, TEXT("crag2_110m"), FSpaceSystem::Home, 28.64998, -148.84599, 132., 1.72, 3., 70.f, 18., -115.},
		{899, TEXT("crag3_55m"), FSpaceSystem::Home, -46.70491, -51.19230, 325., 1.72, 4., 70.f, 18., -115.},
		// The small form of the turf seen flat: does it go over into light and shade without a ring?
		{899, TEXT("meadow_5m"), FSpaceSystem::Home, 45.9995, 76.6305, 200., 5., -3., 78.f, 34.},
		{899, TEXT("pasture_5m"), FSpaceSystem::Home, 31.8255, 77.7485, 120., 5., -3., 78.f, 34.},
		{899, TEXT("pasture_12m"), FSpaceSystem::Home, 31.8255, 77.7485, 120., 12., -14., 78.f, 34.},
		{898, TEXT("rocks_kharis_foot"), FSpaceSystem::Kharis, 1.43673, -118.94088, 330., 1.72, 14., 78.f, Noon},
		{898, TEXT("rocks_kharis_150m"), FSpaceSystem::Kharis, 1.4367, -118.9409, 330., 150., -14., 70.f, Noon},
		{898, TEXT("rocks_kharis_600m"), FSpaceSystem::Kharis, 1.45, -118.99, 60., 600., -20., 70.f, Noon},
		// One canyon wall from five distances, with the sun of the pictures made of it outside the game.
		{898, TEXT("wall_5m"), FSpaceSystem::Kharis, 1.3450, -118.8887, 330., 1.72, 14., 78.f, 45., -120.},
		{898, TEXT("wall_50m"), FSpaceSystem::Kharis, 1.3437, -118.8879, 330., 1.72, 22., 78.f, 45., -120.},
		{898, TEXT("wall_140m"), FSpaceSystem::Kharis, 1.3300, -118.8800, 330., 1.72, 14., 78.f, 45., -120.},
		{898, TEXT("wall_300m"), FSpaceSystem::Kharis, 1.3091, -118.8679, 330., 1.72, 8., 78.f, 45., -120.},
		{898, TEXT("wall_2km"), FSpaceSystem::Kharis, 1.0868, -118.7396, 330., 300., -6., 78.f, 45., -120.},
		// A wash with its bushes, the front of a lava flow and the steepest step of the land from below, a sand sea from above.
		{898, TEXT("wash_foot"), FSpaceSystem::Kharis, -27.5162, -131.4906, 300., 1.72, -3., 78.f, 36.},
		{898, TEXT("wash_30m"), FSpaceSystem::Kharis, -27.5162, -131.4906, 300., 30., -10., 78.f, 36.},
		{898, TEXT("flow_front"), FSpaceSystem::Kharis, -25.6331, -156.4062, 285., 1.72, 3., 78.f, 36.},
		{898, TEXT("steepest_step"), FSpaceSystem::Kharis, 32.0571, 38.2335, 270., 1.72, 3., 78.f, 36.},
		{898, TEXT("sand_300m"), FSpaceSystem::Kharis, 12.468, -150.364, 20., 300., -12., 78.f, 36.},
		// The sea: at its edge, close over it, and from 300 m to 8 km, where no square of its waves may be seen twice; and a lake's mirror.
		{884, TEXT("surf"), FSpaceSystem::Home, 18.776305, -80.413289, 325., 1.72, -3., 60.f, Noon},
		{884, TEXT("surf_break"), FSpaceSystem::Home, -2.425314, -63.102192, 60., 1.72, -8., 78.f, 25.},
		{884, TEXT("sea_cliff"), FSpaceSystem::Home, -10.7014, -20.3982, 40., 20., -8., 78.f, Noon},
		{884, TEXT("coast_120m"), FSpaceSystem::Home, 18.776305, -80.413289, 20., 120., -20., 70.f, Noon},
		{884, TEXT("coast_800m"), FSpaceSystem::Home, 18.7677, -80.3617, 20., 800., -16., 78.f, Noon},
		{884, TEXT("open_6m"), FSpaceSystem::Home, 1.9508, 25.7191, 270., 6., -4., 78.f, 14., 20.},
		{884, TEXT("open_900m"), FSpaceSystem::Home, 1.9508, 25.7191, 270., 900., -14., 78.f, 30., 40.},
		{884, TEXT("open_8km"), FSpaceSystem::Home, 1.9508, 25.7191, 270., 8000., -26., 78.f, 30., 40.},
		{884, TEXT("lake_300m"), FSpaceSystem::Home, -43.674, 145.57, 20., 300., -16., 78.f, Noon},
		// Skies of Arden (sky stages): each kind of cloud from the ground, in the layer and above it.
		{860, TEXT("fair_ground"), FSpaceSystem::Home, 31.89, -141.42, 0., 1.72, 14., 78.f, 38.},
		{860, TEXT("fair_level"), FSpaceSystem::Home, 31.89, -141.42, 0., 1500., 6., 78.f, 38.},
		{860, TEXT("fair_above"), FSpaceSystem::Home, 31.89, -141.42, 0., 4500., -12., 78.f, 38.},
		{860, TEXT("deck_above"), FSpaceSystem::Home, bWide ? -27.42 : 7.21, bWide ? 116.79 : -71.08, 0., 4000., -10., 78.f, 38.},
		{860, TEXT("front_ground"), FSpaceSystem::Home, bWide ? 33.1 : -31.67, bWide ? 64.29 : 51.35, 0., 6., 14., 78.f, 38.},
		{860, TEXT("storm_off"), FSpaceSystem::Home, bWide ? 11.6 : 8., bWide ? -21.5 : -20., 0., 400., 7., 78.f, 25., 110.},
		{860, TEXT("storm_below"), FSpaceSystem::Home, bWide ? 11.5 : 2., bWide ? 63.03 : -96.19, 180., 400., 7., 78.f, 25., 110.},
		{860, TEXT("storm_ice"), FSpaceSystem::Home, bWide ? 17.6 : 17.4, bWide ? -29.5 : -33., 90., 400., 9., 78.f, 25., 110.},
		{860, TEXT("storm_above"), FSpaceSystem::Home, bWide ? 7.4 : -5.2, bWide ? 63.03 : -96.19, 0., 12000., -12., 78.f, 30.},
		{860, TEXT("cirrus"), FSpaceSystem::Home, bWide ? -14.91 : -26.25, bWide ? -113.39 : -90.39, 0., 1.72, 22., 78.f, 38.},
		// One great storm, from far off to underneath it, and from above.
		{865, TEXT("storm_60km"), FSpaceSystem::Home, bWide ? -46.884 : 24.5351, bWide ? 119.09 : -163.0773, bWide ? 267. : 270., 1.72, 9., 78.f, 28., 62.},
		{865, TEXT("storm_sea"), FSpaceSystem::Home, bWide ? -46.944 : 1.9508, bWide ? 116.956 : 25.7191, bWide ? 270. : 270., 1.72, 11., 78.f, 28., 62.},
		{865, TEXT("storm_front"), FSpaceSystem::Home, bWide ? -47.274 : 24.3851, bWide ? 115.8364 : -167.6552, bWide ? 283. : 270., 1.72, 14., 84.f, 28., 62.},
		{865, TEXT("storm_low"), FSpaceSystem::Home, bWide ? -46.944 : 1.9508, bWide ? 116.956 : 25.7191, bWide ? 270. : 270., 900., 7., 78.f, 12., 70.},
		{865, TEXT("storm_14km"), FSpaceSystem::Home, bWide ? -47.0665 : 1.85, bWide ? 122.9253 : 30.9, bWide ? 268. : 270., 14000., -4., 70.f, 25., 110.},
		{865, TEXT("storm_orbit"), FSpaceSystem::Home, bWide ? -53.8227 : 40.5, bWide ? 100.4325 : 92., bWide ? 56. : 56., 160000., -40., 60.f, 25., 110.},
		{866, TEXT("storm_dusk"), FSpaceSystem::Home, bWide ? -46.944 : 1.9508, bWide ? 116.956 : 25.7191, bWide ? 270. : 270., 1.72, 11., 78.f, 2., 60.},
		{866, TEXT("storm_night"), FSpaceSystem::Home, bWide ? -46.944 : 1.9508, bWide ? 116.956 : 25.7191, bWide ? 270. : 270., 1.72, 11., 78.f, -25., 60.},
		// The hurricane: from orbit, aslant, over its bands, and from inside its eye.
		{867, TEXT("hurricane_orbit"), FSpaceSystem::Home, 18., -22., 0., 400000., -89., 55.f, 30., 120.},
		{867, TEXT("hurricane_aslant"), FSpaceSystem::Home, bWide ? 12.23 : 9., bWide ? -25.849 : -28., bWide ? 32. : 32., 250000., -50., 60.f, 22., 78.},
		{867, TEXT("hurricane_bands"), FSpaceSystem::Home, bWide ? 16.719 : 16., bWide ? -22.896 : -23.4, bWide ? 35. : 35., 60000., -28., 65.f, 25., 85.},
		{867, TEXT("hurricane_eye"), FSpaceSystem::Home, 18., -22., 35., 3000., 12., 85.f, 30., 85.},
		// A dust storm on Kharis: a wall far off, close by, from inside, from above, and with a low sun behind it.
		{868, TEXT("dust_far"), FSpaceSystem::Kharis, bWide ? 44.22 : -21.737, bWide ? -7.5603 : 149.652, bWide ? 270. : 341., 1.72, 3., 78.f, 30., 69.}, // (some 20 km before the front, over open ground)
		{868, TEXT("dust_near"), FSpaceSystem::Kharis, bWide ? 44.22 : -20.0, bWide ? -8.36 : 149.1, bWide ? 270. : 341., 1.72, 6., 78.f, 30., 69.},
		{868, TEXT("dust_inside"), FSpaceSystem::Kharis, bWide ? 44.4 : -19.0, bWide ? -10.604 : 148.75, bWide ? 270. : 341., 1.72, 2., 78.f, 30., 69.},
		{868, TEXT("dust_above"), FSpaceSystem::Kharis, bWide ? 44.22 : -20.9, bWide ? -7.5603 : 149.5, bWide ? 270. : 341., 9000., -14., 78.f, 25., 69.},
		// Clear air over an open plain: does the land meet the sky without a line?
		{868, TEXT("flat_noon"), FSpaceSystem::Kharis, -43.01, -99.1164, 280., 1.72, 1., 78.f, Noon},
		{868, TEXT("flat_low"), FSpaceSystem::Kharis, -43.01, -99.1164, 280., 1.72, 1., 78.f, Low},
		{868, TEXT("dust_dusk"), FSpaceSystem::Kharis, bWide ? 44.22 : -20.4, bWide ? -8.36 : 149.26, bWide ? 270. : 341., 1.72, 6., 78.f, 5., -41.},
		// The same planet through the day.
		{861, TEXT("beach_gold"), FSpaceSystem::Home, 18.776305, -80.413289, 325., 1.72, 6., 78.f, 4., 18.},
		{861, TEXT("beach_set"), FSpaceSystem::Home, 18.776305, -80.413289, 325., 1.72, 8., 78.f, 0.3, 14.},
		{861, TEXT("beach_dusk"), FSpaceSystem::Home, 18.776305, -80.413289, 325., 1.72, 10., 78.f, -5., 14.},
		{861, TEXT("beach_night"), FSpaceSystem::Home, 18.776305, -80.413289, 325., 1.72, 20., 78.f, -30., 14.},
		{861, TEXT("fair_gold"), FSpaceSystem::Home, 31.89, -141.42, 0., 60., 10., 78.f, 5., 25.},
		{861, TEXT("above_gold"), FSpaceSystem::Home, 31.89, -141.42, 0., 7000., -7., 78.f, 4., 35.},
		// And from space with the sun low.
		{862, TEXT("hurricane"), FSpaceSystem::Home, bWide ? 15.438 : 14.0, bWide ? -23.281 : -24.0, bWide ? 20. : 20., 250000., -52., 70.f, 28.},
		{862, TEXT("terminator"), FSpaceSystem::Home, 20., -60., 250., 400000., -52., 70.f, 14., 10.},
		{862, TEXT("crescent"), FSpaceSystem::Home, 5., 60., 0., bWide ? 2344000. : 1500000., -90., 60.f, -20., 90.},
		// Skies of Kharis.
		// The night side: moonlit cloud with the day behind the limb, the aurora from high up and from among it, the change of day and night below.
		{879, TEXT("night_limb"), FSpaceSystem::Home, 18., -40., 60., 400000., -48., 75.f, -44., 12.},
		{879, TEXT("night_pole"), FSpaceSystem::Home, 58., 40., -10., 400000., -45., 75.f, -50., 60.},
		{879, TEXT("night_aurora"), FSpaceSystem::Home, 60., 120., 0., 160000., -22., 80.f, -50., -60.},
		{879, TEXT("night_storm"), FSpaceSystem::Home, bWide ? 15.438 : 14., bWide ? -23.281 : -24., bWide ? 20. : 20., 250000., -60., 70.f, -40., 60.},
		{879, TEXT("night_below"), FSpaceSystem::Home, 63.5, 100., 20., 1.72, 24., 90.f, -30., 60.},
		{879, TEXT("night_line"), FSpaceSystem::Home, 20., -60., 250., 400000., -60., 70.f, -8., 10.},
		// The three other worlds, each on foot, from the air, with the sun low from sixty kilometres, and whole.
		{864, TEXT("vesper_high"), FSpaceSystem::Vesper, -36., 105., 40., 1.72, 4., 78.f, 32.},
		{864, TEXT("vesper_coast"), FSpaceSystem::Vesper, 9., -65.5, 90., 1500., -8., 78.f, 24.},
		{864, TEXT("vesper_60km"), FSpaceSystem::Vesper, 9., -65.5, 60., 60000., -26., 70.f, 12., 40.},
		{864, TEXT("vesper_whole"), FSpaceSystem::Vesper, 5., -40., 0., 500000., -90., 60.f, 45.},
		{864, TEXT("cinder_plain"), FSpaceSystem::Cinder, 10., 30., 60., 1.72, 4., 78.f, 28.},
		{864, TEXT("cinder_low_sun"), FSpaceSystem::Cinder, 10., 30., 60., 1500., -6., 78.f, 6., 20.},
		{864, TEXT("cinder_60km"), FSpaceSystem::Cinder, 10., 30., 60., 60000., -26., 70.f, 12., 40.},
		{864, TEXT("cinder_whole"), FSpaceSystem::Cinder, 5., 40., 0., 600000., -90., 60.f, 45.},
		// (-PlanetWorld=ship: the player's ship in the air of Arden, her shaded side to the camera.)
		{864, TEXT("ship_5km"), FSpaceSystem::Home, 22.01, -60.96, 45., 5000., -7., 70.f, 34., 38.},
		{864, TEXT("ship_12km"), FSpaceSystem::Home, 22.01, -60.96, 45., 12000., -9., 70.f, 34., 38.},
		{864, TEXT("ship_30km"), FSpaceSystem::Home, 22.01, -60.96, 45., 30000., -13., 70.f, 34., 38.},
		// (nightship, nightseat, nightstation: can a ship, her cabin and a station still be made out over the dark side?)
		{864, TEXT("nightship_250km"), FSpaceSystem::Home, bWide ? 15.438 : 14., bWide ? -23.281 : -24., 20., 250000., -34., 70.f, -40., 60.},
		{864, TEXT("nightship_30km"), FSpaceSystem::Home, bWide ? 15.438 : 14., bWide ? -23.281 : -24., 20., 30000., -12., 60.f, -40., 60.},
		{864, TEXT("nightseat_250km"), FSpaceSystem::Home, bWide ? 15.438 : 14., bWide ? -23.281 : -24., 20., 250000., -36., 90.f, -40., 60.},
		{864, TEXT("nightstation_near"), FSpaceSystem::Home, -20.812, 16.621, 180., 300300., -7., 75.f, -35., 60.},
		{864, TEXT("pelagos_sea"), FSpaceSystem::Pelagos, -7., 70.5, 180., 12., 4., 78.f, 40.},
		{864, TEXT("pelagos_gold"), FSpaceSystem::Pelagos, -7., 70.5, 200., 900., -5., 78.f, 7., 25.},
		{864, TEXT("pelagos_60km"), FSpaceSystem::Pelagos, -7., 70.5, 200., 60000., -26., 70.f, 12., 40.},
		{864, TEXT("pelagos_whole"), FSpaceSystem::Pelagos, -5., 60., 0., 1200000., -90., 60.f, 45.},
		{863, TEXT("plain_sky"), FSpaceSystem::Kharis, 58.4597, -17.577, 0., 1.72, 12., 78.f, 50.},
		{863, TEXT("dunes_gold"), FSpaceSystem::Kharis, 57.7884, 41.2677, 20., 1.72, 5., 78.f, 4., 18.},
		{863, TEXT("dunes_dusk"), FSpaceSystem::Kharis, 57.7884, 41.2677, 20., 1.72, 9., 78.f, -4., 14.},
		{863, TEXT("dunes_night"), FSpaceSystem::Kharis, 57.7884, 41.2677, 20., 1.72, 20., 78.f, -30., 14.},
		{863, TEXT("dust_wall"), FSpaceSystem::Kharis, bWide ? -19.22 : -20.4, bWide ? 28.2 : 149.26, bWide ? 356. : 341., 250., 5., 78.f, 30.},
		{863, TEXT("dust_top"), FSpaceSystem::Kharis, bWide ? -19.4 : -20.7, bWide ? 28.2 : 149.4, bWide ? 356. : 341., 9000., -14., 78.f, 25.},
		{863, TEXT("12km"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 12000., -10., 78.f, 30.},
		{863, TEXT("60km_low"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 60000., -22., 70.f, 10., 40.},
		{863, TEXT("crescent"), FSpaceSystem::Kharis, 5., 60., 0., bWide ? 2370000. : 900000., -90., 60.f, -20., 90.},
	};

	/** A camera on the move: on foot, low in a ship, or straight up into space (ToM above FromM). */
	struct FTrack
	{
		int32 Stage;
		const TCHAR* Name;
		int32 World;
		double Lat, Lon, Heading;
		double FromM, ToM; // heights above the ground
		double Speed;      // over the ground, m/s
		double Pitch, PitchEnd;
		float Fov;
		double Sun;
		double SunSide = 70.;
		// Weather coming in while one looks on: so many times faster than life, begun so many seconds ahead.
		double Pace = 1., AheadS = 0.;
		double TurnS = 0.; // degrees a second the look turns to the right
		bool bSunStays = false; // the sun stands over the start, so that one flies from night into day; otherwise it comes along
	};

	/** Where a ship comes down in the tour (-PlanetTour): what each place is there to show, and the way one looks on standing there. */
	struct FLanding { const TCHAR* Name; int32 World; double Lat, Lon, Heading, Pitch, Sun, SunSide; };
	inline const FLanding Landings[] = {
		{TEXT("spruce_wood"), FSpaceSystem::Home, -47.42000, 108.05769, 270., 0., 40., 70.},
		{TEXT("loops"), FSpaceSystem::Home, 28.77110, 100.65981, 204.7, -4., 40., 70.},
		{TEXT("snow_range"), FSpaceSystem::Home, -33.76799, -80.27803, 150., 3., 34., 70.},
		{TEXT("coast"), FSpaceSystem::Home, -25.13049, 68.39966, 270., -3., 40., 70.},
		{TEXT("gorge"), FSpaceSystem::Home, 21.55322, -59.77268, 160., 5., 46., 70.},
		{TEXT("canyon_wall"), FSpaceSystem::Kharis, .87440, -121.01244, 258., 6., 45., -100.},
		{TEXT("sand_sea"), FSpaceSystem::Kharis, 24.29023, 55.59231, 316.5, 1., 28., 70.},
		{TEXT("mesas"), FSpaceSystem::Kharis, 22.09629, 130.16229, 20.5, 4., 40., 70.},
		{TEXT("stone_plain"), FSpaceSystem::Kharis, -41.95406, -101.18433, 298.5, 0., 34., 70.},
		{TEXT("wash"), FSpaceSystem::Kharis, -25.81968, -131.81737, 346., -3., 36., 70.},
	};

	inline const FTrack Tracks[] = {
		{888, TEXT("walk"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 1.72, 1.72, 2.2, -8., -8., 84.f, 40.},
		{889, TEXT("flight"), FSpaceSystem::Home, 22.0100, -60.9600, 45., 90., 90., 150., -9., -9., 84.f, 40.},
		// The speed and height at which most of the flying is done.
		{886, TEXT("fast"), FSpaceSystem::Home, 22.0100, -60.9600, 45., 300., 300., 300., -12., -12., 84.f, 40.},
		{887, TEXT("fast"), FSpaceSystem::Kharis, 1.6000, -119.1400, 135., 300., 300., 300., -12., -12., 84.f, 40.},
		{890, TEXT("ascent"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 2., 900000., 60., -6., -62., 78.f, 40.},
		{891, TEXT("walk"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 1.72, 1.72, 2.2, -8., -8., 84.f, 40.},
		{892, TEXT("flight"), FSpaceSystem::Kharis, 1.6000, -119.1400, 135., 90., 90., 150., -9., -9., 84.f, 40.},
		{893, TEXT("ascent"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 2., 600000., 60., -6., -62., 78.f, 40.},
		// Up through the clouds, slowly enough to see every change of detail; and level through them (sky stages).
		{870, TEXT("climb"), FSpaceSystem::Home, 31.89, -141.42, 0., 700., 26000., 120., 4., -14., 78.f, 35.},
		{871, TEXT("climb"), FSpaceSystem::Kharis, 52.0696, 99.0388, 150., 300., 40000., 120., 2., -16., 78.f, 30.},
		{872, TEXT("among"), FSpaceSystem::Home, 31.89, -141.42, 0., 2300., 2300., 260., -1., -1., 78.f, 30.},
		// A great thunderstorm from fifty kilometres off until its rain is overhead: standing, and flying low to meet it.
		{873, TEXT("storm_comes"), FSpaceSystem::Home, bWide ? -46.944 : 1.9508, bWide ? 116.956 : 25.7191, bWide ? 270. : 270., 1.72, 1.72, 0., 13., 13., 84.f, 28., 62., 52., bWide ? 1000. : 0.},
		// Over the dark side towards the pole.
		{869, TEXT("night_flight"), FSpaceSystem::Home, 44., 40., 0., 300000., 300000., 6500., -38., -38., 75.f, -48., 70.},
		{874, TEXT("storm_flight"), FSpaceSystem::Home, bWide ? -46.944 : 1.9508, bWide ? 116.956 : 25.7191, bWide ? 270. : 270., 500., 500., 220., 6., 6., 80.f, 28., 62., 30., bWide ? 500. : 0.},
		{875, TEXT("hurricane"), FSpaceSystem::Home, bWide ? 6.362 : -.2, bWide ? -30.1445 : -34.6, bWide ? 34. : 34., 330000., 110000., 2850., -60., -38., 60.f, 24., 78.}, // (down towards its eye)
		// The same storm at the pace of life, in the middle of its rain.
		{877, TEXT("rain_arrives"), FSpaceSystem::Home, bWide ? -46.944 : 1.9508, bWide ? 116.956 : 25.7191, bWide ? 270. : 270., 1.72, 1.72, 0., 9., 9., 84.f, 28., 62., 1., bWide ? 3600. : 2240.},
		// By night, some sixteen kilometres off, at the pace of life: lightning in the cloud and over the sea.
		{878, TEXT("night_storm"), FSpaceSystem::Home, bWide ? -46.944 : 1.9508, bWide ? 116.956 : 25.7191, bWide ? 270. : 270., 1.72, 1.72, 0., 12., 12., 84.f, -25., 62., 1., bWide ? 1800. : 1200.},
		// And a dust front of Kharis, from twenty kilometres off until it has gone over.
		{876, TEXT("dust_comes"), FSpaceSystem::Kharis, bWide ? 43.39 : -43.01, bWide ? -6.397 : -99.1164, bWide ? 270. : 280., 1.72, 1.72, 0., 7., 7., 84.f, 32., 110., 40., bWide ? 840. : 1150.},
	};
}
