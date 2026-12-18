#pragma once

// Offline-testable flight inputs for the opt-in seated Arden pass.
// Position is only used at insertion. Every subsequent frame uses the
// same axis commands as the player and the ship's ordinary flight model.
#include "PlanetTerrain.h"
#include <cmath>

namespace meadow_approach
{
	constexpr double InsertionAGL = 1185.;
	constexpr double LeadM = 2530.;
	constexpr double AngleRad = 24. * planet::kPi / 180.;
	constexpr double GateM[] = {1000.,400.,100.,65.,34.};
	constexpr int DescentShots = int(sizeof(GateM)/sizeof(GateM[0]));
	constexpr int Photos = DescentShots+1;
	constexpr double Duration = 36.;

	inline bool AtGate(int Index,double EyeAGL,double FlightTime,double Recovery)
	{
		if (Index<0 || Index>=Photos) { return false; }
		if (Index==DescentShots) { return FlightTime>=33.5 && Recovery>=3.6; }
		return EyeAGL<=GateM[Index];
	}

	inline planet::Vec3d Course()
	{
		const auto Origin = planet::kArdenValley;
		const auto East = planet::normalized(planet::cross(planet::Vec3d(0.,0.,1.),Origin));
		return planet::normalized(East*1483.+planet::cross(Origin,East)*4565.);
	}

	inline planet::Vec3d Start(double Radius)
	{
		// Same valley, patch and bearing as the unseated #392, with
		// more horizontal lead for a wing-borne descent.
		const auto Origin = planet::kArdenValley;
		const auto East = planet::normalized(planet::cross(planet::Vec3d(0.,0.,1.),Origin));
		return planet::normalized(Origin*Radius+East*8400.-planet::cross(Origin,East)*2100.-Course()*LeadM);
	}

	// Intersect the centre column at 48% image height, above the nose
	// at 16:9. A narrow CPU probe for the stills only. This is terrain
	// distance and does not claim that every pixel is free of foliage.
	inline planet::Vec3d Sight(planet::Vec3d Forward,planet::Vec3d Up,double VerticalRadians)
	{
		return planet::normalized(Forward+Up*(.04*std::tan(.5*VerticalRadians)));
	}

	inline double TerrainRange(const planet::TerrainModel& Ground,planet::Vec3d Eye,planet::Vec3d Ray)
	{
		const auto Gap=[&](double Range)
		{
			const auto At=Eye+Ray*Range;
			return planet::length(At)-Ground.radiusM()-Ground.heightAt(planet::normalized(At));
		};
		double Near=0.,Far=40.;
		while (Far<8000. && Gap(Far)>0.) { Near=Far; Far*=1.5; }
		if (Far>=8000.) { return -1.; }
		for (int Step=0; Step<16; ++Step)
		{
			const double Mid=.5*(Near+Far);
			if (Gap(Mid)>0.) { Near=Mid; }
			else { Far=Mid; }
		}
		return .5*(Near+Far);
	}

	struct Stick
	{
		double Throttle, Lift, PitchRate;
	};

	inline Stick Fly(double AGL,double Pitch,double Top,double Climb,double Dt,double& Recovery)
	{
		using planet::clampd;
		// Keep both speed and field of view responsive to available clearance.
		// The initial dive exposes the meadow past the nose. Flare while
		// approaching it, and finish with a shallow pass across the grass.
		if (AGL<=34. || Recovery>0.) { Recovery+=clampd(Dt,0.,.125); }
		const double Pull = planet::smoothstep(.40,2.40,Recovery);
		const double Desired = -AngleRad*(1.-Pull);
		Top = clampd(Top,20.,8000.);
		const double Power = .8+.185*planet::smoothstep(45.,115.,AGL);
		const double Throttle = clampd(105./Top,0.,Power);
		const double Want = clampd(.40*(26.+13.*Pull-AGL),-35.,10.);
		const double Up = (Want+clampd(.46*(Want-Climb),-6.,8.))/Top;
		// Feather the belly jets while the nose is still down. This
		// keeps the transition in sight before climbing to level flight.
		const double Lift = (Up-Throttle*std::sin(Pitch))/clampd(std::cos(Pitch),.5,1.);
		return {Throttle, (1.-planet::smoothstep(75.,125.,AGL))*clampd(Lift,-.2,.6),
			clampd(2.38*(Desired-Pitch),-.35,.30)};
	}
}
