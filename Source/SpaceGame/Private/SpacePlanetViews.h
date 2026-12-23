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
		{880, TEXT("conifers"), FSpaceSystem::Home, 43.5384, 65.2540, 10., 1.72, 0., 78.f, Noon},
		{880, TEXT("valley"), FSpaceSystem::Home, -22.0916, -165.7153, 100., 1.72, 0., 78.f, Noon},
		{880, TEXT("alpine"), FSpaceSystem::Home, 17.5559, 92.4810, 50., 1.72, -3., 78.f, Noon},
		{880, TEXT("snow_ridge"), FSpaceSystem::Home, -45.6328, 138.2517, 310., 1.72, -3., 78.f, Noon},
		{880, TEXT("steppe"), FSpaceSystem::Home, 8.7268, 8.7451, 0., 1.72, 0., 78.f, Noon},
		{880, TEXT("beach"), FSpaceSystem::Home, 18.776305, -80.413289, 325., 1.72, -4., 78.f, Noon},
		{880, TEXT("shore_break"), FSpaceSystem::Home, -2.425314, -63.102192, 60., 1.72, -14., 78.f, Noon},
		{880, TEXT("sea_cliff"), FSpaceSystem::Home, -10.7014, -20.3982, 40., 20., -8., 78.f, Noon},
		{880, TEXT("river"), FSpaceSystem::Home, 33.2523, 153.6362, 345., 1.72, -7., 78.f, Noon},
		{880, TEXT("lake"), FSpaceSystem::Home, 11.9815, 150.7540, 100., 1.72, -6., 78.f, Noon},
		{880, TEXT("gorge_river"), FSpaceSystem::Home, 24.1458, 117.3578, 135., 1.72, -5., 78.f, Noon},
		// Arden from the air, over one place so that every height shows the same country.
		{881, TEXT("50m"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 50., -10., 78.f, Noon},
		{881, TEXT("300m"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 300., -14., 78.f, Noon},
		{881, TEXT("1500m"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 1500., -18., 78.f, Noon},
		{881, TEXT("coast_800m"), FSpaceSystem::Home, 18.7677, -80.3617, 20., 800., -16., 78.f, Noon},
		{881, TEXT("range_3km"), FSpaceSystem::Home, -40.8571, -179.5529, 110., 3000., -14., 78.f, Noon},
		{881, TEXT("10km"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 10000., -24., 78.f, Noon},
		{881, TEXT("30km"), FSpaceSystem::Home, 28.8968, 100.6139, 150., 30000., -34., 78.f, Noon},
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
		// Rock meshes on the open slopes: one valley side on Arden, one mesa country on Kharis, from the foot, 12, 150 and 600 m.
		{899, TEXT("rocks_arden_foot"), FSpaceSystem::Home, 22.06081, -60.91439, 45., 1.72, 14., 78.f, Noon},
		{899, TEXT("rocks_arden_slope"), FSpaceSystem::Home, 22.0560, -60.8800, 300., 12., 0., 78.f, Noon},
		{899, TEXT("rocks_arden_150m"), FSpaceSystem::Home, 22.06285, -60.88765, 40., 150., -12., 70.f, Noon},
		{899, TEXT("rocks_arden_600m"), FSpaceSystem::Home, 22.06285, -60.88765, 40., 600., -20., 70.f, Noon},
		{898, TEXT("rocks_kharis_foot"), FSpaceSystem::Kharis, 1.43673, -118.94088, 330., 1.72, 14., 78.f, Noon},
		{898, TEXT("rocks_kharis_150m"), FSpaceSystem::Kharis, 1.4367, -118.9409, 330., 150., -14., 70.f, Noon},
		{898, TEXT("rocks_kharis_600m"), FSpaceSystem::Kharis, 1.45, -118.99, 60., 600., -20., 70.f, Noon},
		// One canyon wall from five distances, with the sun of the pictures made of it outside the game.
		{898, TEXT("wall_5m"), FSpaceSystem::Kharis, 1.3450, -118.8887, 330., 1.72, 14., 78.f, 45., -120.},
		{898, TEXT("wall_50m"), FSpaceSystem::Kharis, 1.3437, -118.8879, 330., 1.72, 22., 78.f, 45., -120.},
		{898, TEXT("wall_140m"), FSpaceSystem::Kharis, 1.3300, -118.8800, 330., 1.72, 14., 78.f, 45., -120.},
		{898, TEXT("wall_300m"), FSpaceSystem::Kharis, 1.3091, -118.8679, 330., 1.72, 8., 78.f, 45., -120.},
		{898, TEXT("wall_2km"), FSpaceSystem::Kharis, 1.0868, -118.7396, 330., 300., -6., 78.f, 45., -120.},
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
		{860, TEXT("front_ground"), FSpaceSystem::Home, bWide ? 33.1 : -31.67, bWide ? 64.29 : 51.35, 0., 1.72, 14., 78.f, 38.},
		{860, TEXT("storm_off"), FSpaceSystem::Home, bWide ? 11.6 : 8., bWide ? -21.5 : -20., 0., 400., 7., 78.f, 25., 110.},
		{860, TEXT("storm_below"), FSpaceSystem::Home, bWide ? 11.5 : 2., bWide ? 63.03 : -96.19, 180., 400., 7., 78.f, 25., 110.},
		{860, TEXT("storm_ice"), FSpaceSystem::Home, bWide ? 17.6 : 17.4, bWide ? -29.5 : -33., 90., 400., 9., 78.f, 25., 110.},
		{860, TEXT("storm_above"), FSpaceSystem::Home, bWide ? 7.4 : -5.2, bWide ? 63.03 : -96.19, 0., 12000., -12., 78.f, 30.},
		{860, TEXT("cirrus"), FSpaceSystem::Home, bWide ? -14.91 : -26.25, bWide ? -113.39 : -90.39, 0., 1.72, 22., 78.f, 38.},
		// One great storm, from far off to underneath it, and from above.
		{865, TEXT("storm_60km"), FSpaceSystem::Home, bWide ? 54.88 : 24.5351, bWide ? 64.77 : -163.0773, bWide ? 150. : 270., 1.72, 9., 78.f, 28., 62.},
		{865, TEXT("storm_sea"), FSpaceSystem::Home, bWide ? 54.2 : 1.9508, bWide ? 65.5 : 25.7191, bWide ? 150. : 270., 1.72, 11., 78.f, 28., 62.},
		{865, TEXT("storm_front"), FSpaceSystem::Home, bWide ? 53.5 : 24.3851, bWide ? 66.2 : -167.6552, bWide ? 150. : 270., 1.72, 14., 84.f, 28., 62.},
		{865, TEXT("storm_low"), FSpaceSystem::Home, bWide ? 54.2 : 1.9508, bWide ? 65.5 : 25.7191, bWide ? 150. : 270., 900., 7., 78.f, 12., 70.},
		{865, TEXT("storm_14km"), FSpaceSystem::Home, bWide ? 54.88 : 1.85, bWide ? 64.77 : 30.9, bWide ? 150. : 270., 14000., -4., 70.f, 25., 110.},
		{865, TEXT("storm_orbit"), FSpaceSystem::Home, bWide ? 55.6 : 40.5, bWide ? 63.8 : 92., bWide ? 150. : 56., 160000., -40., 60.f, 25., 110.},
		{866, TEXT("storm_dusk"), FSpaceSystem::Home, bWide ? 54.2 : 1.9508, bWide ? 65.5 : 25.7191, bWide ? 150. : 270., 1.72, 11., 78.f, 2., 60.},
		{866, TEXT("storm_night"), FSpaceSystem::Home, bWide ? 53.8 : 1.9508, bWide ? 65.9 : 25.7191, bWide ? 150. : 270., 1.72, 11., 78.f, -25., 60.},
		// The hurricane: from orbit, aslant, over its bands, and from inside its eye.
		{867, TEXT("hurricane_orbit"), FSpaceSystem::Home, 18., -22., 0., 400000., -89., 55.f, 30., 120.},
		{867, TEXT("hurricane_aslant"), FSpaceSystem::Home, 9., -28., 32., 250000., -50., 60.f, 22., 78.},
		{867, TEXT("hurricane_bands"), FSpaceSystem::Home, 16., -23.4, 35., 60000., -28., 65.f, 25., 85.},
		{867, TEXT("hurricane_eye"), FSpaceSystem::Home, 18., -22., 35., 3000., 12., 85.f, 30., 85.},
		// A dust storm on Kharis: a wall far off, close by, from inside, from above, and with a low sun behind it.
		{868, TEXT("dust_far"), FSpaceSystem::Kharis, -43.01, -99.1164, 280., 1.72, 5., 78.f, 30., 69.},
		{868, TEXT("dust_near"), FSpaceSystem::Kharis, -20.0, 149.1, 341., 1.72, 6., 78.f, 30., 69.},
		{868, TEXT("dust_inside"), FSpaceSystem::Kharis, -19.0, 148.75, 341., 1.72, 2., 78.f, 30., 69.},
		{868, TEXT("dust_above"), FSpaceSystem::Kharis, -20.9, 149.5, 341., 9000., -14., 78.f, 25., 69.},
		{868, TEXT("dust_dusk"), FSpaceSystem::Kharis, -20.4, 149.26, 341., 1.72, 6., 78.f, 5., -41.},
		// The same planet through the day.
		{861, TEXT("beach_gold"), FSpaceSystem::Home, 18.776305, -80.413289, 325., 1.72, 6., 78.f, 4., 18.},
		{861, TEXT("beach_set"), FSpaceSystem::Home, 18.776305, -80.413289, 325., 1.72, 8., 78.f, 0.3, 14.},
		{861, TEXT("beach_dusk"), FSpaceSystem::Home, 18.776305, -80.413289, 325., 1.72, 10., 78.f, -5., 14.},
		{861, TEXT("beach_night"), FSpaceSystem::Home, 18.776305, -80.413289, 325., 1.72, 20., 78.f, -30., 14.},
		{861, TEXT("fair_gold"), FSpaceSystem::Home, 31.89, -141.42, 0., 60., 10., 78.f, 5., 25.},
		{861, TEXT("above_gold"), FSpaceSystem::Home, 31.89, -141.42, 0., 7000., -7., 78.f, 4., 35.},
		// And from space with the sun low.
		{862, TEXT("hurricane"), FSpaceSystem::Home, 14.0, -24.0, 20., 250000., -52., 70.f, 28.},
		{862, TEXT("terminator"), FSpaceSystem::Home, 20., -60., 250., 400000., -52., 70.f, 14., 10.},
		{862, TEXT("crescent"), FSpaceSystem::Home, 5., 60., 0., 1500000., -90., 60.f, -20., 90.},
		// Skies of Kharis.
		// The night side: moonlit cloud with the day behind the limb, the aurora from high up and from among it, the change of day and night below.
		{879, TEXT("night_limb"), FSpaceSystem::Home, 18., -40., 60., 400000., -48., 75.f, -44., 12.},
		{879, TEXT("night_pole"), FSpaceSystem::Home, 58., 40., -10., 400000., -45., 75.f, -50., 60.},
		{879, TEXT("night_aurora"), FSpaceSystem::Home, 60., 120., 0., 160000., -22., 80.f, -50., -60.},
		{879, TEXT("night_storm"), FSpaceSystem::Home, 14., -24., 20., 250000., -60., 70.f, -40., 60.},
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
		{863, TEXT("crescent"), FSpaceSystem::Kharis, 5., 60., 0., 900000., -90., 60.f, -20., 90.},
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
		{873, TEXT("storm_comes"), FSpaceSystem::Home, 1.9508, 25.7191, 270., 1.72, 1.72, 0., 13., 13., 84.f, 28., 62., 52., 0.},
		// Over the dark side towards the pole.
		{869, TEXT("night_flight"), FSpaceSystem::Home, 44., 40., 0., 300000., 300000., 6500., -38., -38., 75.f, -48., 70.},
		{874, TEXT("storm_flight"), FSpaceSystem::Home, 1.9508, 25.7191, 270., 500., 500., 220., 6., 6., 80.f, 28., 62., 30., 0.},
		{875, TEXT("hurricane"), FSpaceSystem::Home, 6., -30., 34., 330000., 330000., 6500., -46., -46., 60.f, 24., 78.},
		// The same storm at the pace of life, in the middle of its rain.
		{877, TEXT("rain_arrives"), FSpaceSystem::Home, 1.9508, 25.7191, 270., 1.72, 1.72, 0., 9., 9., 84.f, 28., 62., 1., 2240.},
		// By night, some sixteen kilometres off, at the pace of life: lightning in the cloud and over the sea.
		{878, TEXT("night_storm"), FSpaceSystem::Home, 1.9508, 25.7191, 270., 1.72, 1.72, 0., 12., 12., 84.f, -25., 62., 1., 1200.},
		// And a dust front of Kharis, from twenty kilometres off until it has gone over.
		{876, TEXT("dust_comes"), FSpaceSystem::Kharis, -43.01, -99.1164, 280., 1.72, 1.72, 0., 7., 7., 84.f, 32., 110., 40., 1150.},
	};
}
