#pragma once

// Repeatable seated flight from above Arden's atmosphere, without cruise,
// camera cuts, time dilation or changing the streaming view.
#include "SpaceMeadowApproach.h"

namespace orbital_approach
{
	constexpr double AltitudeM = 150000.;
	constexpr double Angle = 32.*planet::kPi/180.;
	constexpr double ShotsM[] = {148000.,100000.,60000.,35000.,18000.,9000.,4500.,2000.,1000.,400.,100.,48.};
	constexpr int Photos = int(sizeof(ShotsM)/sizeof(ShotsM[0]));

	struct Route
	{
		planet::Vec3d Point, Nose;
	};

	inline Route Start(const planet::TerrainModel& Body)
	{
		using namespace planet;
		const double R=Body.radiusM();
		// Aim at the same meadow as the low altitude trial. Lift starts
		// shortly before the contact point. The local horizon rotates on
		// the way down, so hold the initial inertial heading at altitude.
		const auto Origin=meadow_approach::Start(R);
		const auto Ahead=meadow_approach::Course();
		const auto End=normalized(Origin*R+Ahead*meadow_approach::LeadM);
		const auto Tangent=normalized(Ahead-End*dot(Ahead,End));
		const auto Dir=Tangent*std::cos(Angle)-End*std::sin(Angle);
		const double Ground=R+Body.heightAt(End);
		const double Offset=Ground*std::cos(Angle);
		const double Lead=std::sqrt((R+AltitudeM)*(R+AltitudeM)-Offset*Offset)-Ground*std::sin(Angle);
		return {End*Ground-Dir*Lead,Dir};
	}

	inline meadow_approach::Stick Fly(double AGL,double Pitch,double Top,double Climb,double Dt,double& Recovery)
	{
		using namespace planet;
		if (AGL<=180. || Recovery>0.) { return meadow_approach::Fly(AGL,Pitch,Top,Climb,Dt,Recovery); }
		const double Ease=1.-smoothstep(180.,1500.,AGL);
		const double Want=-meadow_approach::AngleRad;
		const double Approach=clampd(105./clampd(Top,20.,8000.),0.,.985);
		const double Dive=.72+.17*smoothstep(3000.,12500.,AGL);
		return {lerpd(Dive,Approach,Ease),0.,Ease*clampd(2.38*(Want-Pitch),-.35,.30)};
	}
}
