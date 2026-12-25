#pragma once

#include "PlanetTypes.h"

#include <array>

// Ceiling fixtures in the fitted Wyvern. Ship local cm, +Y starboard.
// These are short asymmetric spots under alternate strip diffusers.
// Each one crosses the aisle to reach the opposite bank of equipment.
namespace wyvern::deck
{
	struct Fixture
	{
		planet::Vec3d At;
		planet::Vec3d Target;
		planet::Vec3d Tint;
		float Lumens;
		float ReachCm;
		float RadiusCm;
		float InnerDeg;
		float OuterDeg;
		float Specular;
		float Indirect;
	};

	enum EStrip { Ramp, Cargo, HoldDoor, Systems, Berth, BridgeDoor, Pilot, HoldGlow, CabinGlow, Feet, RackAft, RackFwd, SeatsBack, SeatsPort, SeatsStbd, Power, Shield, Cooling, Avionics, Air, Count };
	inline constexpr std::array<Fixture,Count> Strip = {{
		// Warm arrival threshold, a neutral work pool and an amber edge
		// on the step into the cabin. The cargo task light is separate.
		{{-575., 48., 217.}, {-544.,-44.,  24.}, {1.,.714,.43}, 39500.f,375.f,15.f,24.f,57.f,.43f,.62f},
		{{-381., 72., 231.}, {-368.,-45.,  64.}, {.80,.92,1.}, 41600.f,369.f,13.f,22.f,51.f,.38f,.53f},
		{{-181.,-72., 231.}, {-146., 33.,  65.}, {1.,.765,.53},36300.f,366.f,13.f,24.f,54.f,.46f,.59f},
		// Instrument lockers, bunk and bridge threshold. The reading and
		// desk lamps sit below these and follow their own physical controls.
		{{  45., 72., 231.}, {  61.,-65.,  73.}, {1.,.784,.536},45600.f,399.f,13.f,21.f,51.f,.39f,.59f},
		{{ 245.,-72., 231.}, { 237., 92.,  94.}, {.566,.82,1.},46000.f,394.f,13.f,26.f,55.f,.43f,.71f},
		{{ 400., 72., 231.}, { 448.,-48., 119.}, {1.,.746,.48},38300.f,357.f,12.f,21.f,54.f,.41f,.56f},
		// The flight deck sits lower. Keep the light under the crossbar
		// with a broader cone and a softer highlight on the glazing.
		{{ 647., 18., 183.}, { 624.,-16.,  91.}, {1.,.87,.72},30200.f,329.f,13.f,46.f,77.f,.12f,.78f},
		// Short point sources stand in for spill from the indicator rails
		// in deep recesses. They never light the cockpit or the next room.
		{{-473.,   9., 159.}, {-473.,  9., 160.}, {1.,.81,.674},16400.f,287.f,23.f,0.f,0.f,.18f,.29f},
		{{ 100.,   7., 181.}, { 100.,  7., 182.}, {.605,.82,1.},11300.f,259.f,21.f,0.f,0.f,.13f,.26f},
		// At the pilot's feet, only in the calm rooms: weak, or it shows in the windscreen.
		{{ 706.,   0.,  50.}, { 757.,  0.,   4.}, {1.,.87,.72}, 5200.f,165.f, 6.f,38.f,72.f,.15f,.30f},
		// Under the lockers above the rack, calm rooms only: along the line one sees there, down the wall and over the cases.
		{{-405.,-109., 186.}, {-405.,-104.,  90.}, {1.,.87,.72},60000.f,205.f, 6.f,30.f,78.f,.25f,.30f},
		{{-268.,-109., 186.}, {-268.,-104.,  90.}, {1.,.87,.72},60000.f,205.f, 6.f,30.f,78.f,.25f,.30f},
		// From the strip over the cockpit door down the wall behind the seats: aimed aft and weak, so the windscreen stays black.
		{{ 541.,   0., 236.}, { 500.,  0., 100.}, {1.,.87,.72},14000.f,270.f, 8.f,30.f,62.f,.10f,.30f},
		// Low behind either seat, up the lockers and the handwheel: they face aft, away from the windscreen.
		{{ 552.,-136., 112.}, { 503.,-134., 150.}, {1.,.87,.72}, 6500.f,135.f, 5.f,34.f,76.f,.08f,.25f},
		{{ 552., 136., 112.}, { 503., 134., 150.}, {1.,.87,.72}, 6500.f,135.f, 5.f,34.f,76.f,.08f,.25f},
		// Under the lintel of each machine, down into its bay.
		{{  18.,-125., 164.}, {  18.,-146.,  80.}, {1.,.87,.72},90000.f,185.f, 6.f,34.f,78.f,.25f,.30f},
		{{ 138.,-125., 164.}, { 138.,-146.,  80.}, {1.,.87,.72},90000.f,185.f, 6.f,34.f,78.f,.25f,.30f},
		{{ 258.,-125., 164.}, { 258.,-146.,  80.}, {1.,.87,.72},90000.f,185.f, 6.f,34.f,78.f,.25f,.30f},
		{{ 378.,-125., 164.}, { 378.,-146.,  80.}, {1.,.87,.72},90000.f,185.f, 6.f,34.f,78.f,.25f,.30f},
		{{ 396., 125., 158.}, { 396., 146.,  80.}, {1.,.87,.72},90000.f,185.f, 6.f,34.f,78.f,.25f,.30f}
	}};

	// The armoured ship's plain rooms: one neutral warm white throughout, and more of it by the ramp and in the berth, which were black at night.
	inline constexpr planet::Vec3d CalmTint{1.,.905,.79};
	inline constexpr std::array<float,Count> CalmGain = {10.f,10.f,9.f,4.5f,5.f,4.5f,1.f,14.f,7.f,1.f,1.f,1.f,1.f,1.f,1.f,1.f,1.f,1.f,1.f,1.f};
	// Broad enough to reach walls and floor: in the old cones the lamp showed and the room did not. (Not the pilot's, nor the one at their feet.)
	inline constexpr float CalmOuterDeg = 68.f, CalmInnerDeg = 20.f;
}
