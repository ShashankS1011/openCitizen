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

	enum EStrip { Ramp, Cargo, HoldDoor, Systems, Berth, BridgeDoor, Pilot, HoldGlow, CabinGlow, Count };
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
		{{ 100.,   7., 181.}, { 100.,  7., 182.}, {.605,.82,1.},11300.f,259.f,21.f,0.f,0.f,.13f,.26f}
	}};
}
