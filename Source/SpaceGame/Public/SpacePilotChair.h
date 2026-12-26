#pragma once

#include <algorithm>
#include <cmath>
#include <cstddef>

// Chair and body share one clock in ship space. Under a long frame the runner
// can never advance past a still-turning seat. Values in metres and degrees.
namespace wyvern::chair
{
	constexpr double ForwardX = 6.720;
	// Hips against the lumbar pad, eyes over them, looking a little down at the panel.
	// The takes were captured on a flat bench, whose sitter ends up further forward.
	constexpr double SeatedForward = .08;
	constexpr double BenchForward = .14;
	constexpr double EyeAhead = -.07;
	constexpr double RestPitch = -4.5;
	constexpr double TravelX = .533;
	constexpr double TravelY = .424;
	constexpr double OpenYaw = 169.;
	constexpr double SitSeconds = 3.24;
	constexpr double RiseSeconds = 2.98;

	struct Pose
	{
		double X = ForwardX;
		double Y = 0.;
		double Yaw = 0.;
		double BodyForward = SeatedForward;
		double BodyYaw = 0.;
		double BodyAlign = 1.;   // take up short differences in the walk-up
		double EyePitch = RestPitch;
		double EyeYaw = 0.;
		double EyeDip = 0.;
		double ClipSeconds = 0.;
		double ClipWeight = 0.;
		double Sitting = 1.;    // pelvis on cushion
		double Hands = 1.;      // hands supporting weight
		double Tucked = 1.;     // feet with chair
		double Grasp[2] = {1., 1.};
		double Pedals = 1.;
		double Drive = 0.;      // absolute runner / pivot motor demand
	};

	inline double Ease(double A, double B, double T)
	{
		const double U = std::clamp((T-A)/(B-A), 0., 1.);
		return U*U*(3.-2.*U);
	}

	inline double Pulse(double A, double B, double T)
	{
		const double U = std::clamp((T-A)/(B-A), 0., 1.);
		return 4.*U*(1.-U);
	}

	template<std::size_t N>
	inline double Key(const double (&Values)[N], double Sample)
	{
		const double S = std::clamp(Sample, 0., static_cast<double>(N-1));
		const auto I = std::min(N-2, static_cast<std::size_t>(S));
		return Values[I] + (Values[I+1]-Values[I]) * (S-static_cast<double>(I));
	}

	inline Pose Sample(double Elapsed, bool Rising)
	{
		Pose P;
		// The chair comes straight off the pedals, shifts to starboard on
		// the curved portion of the track, then pivots in the free space.
		const double T = Rising ? Elapsed : SitSeconds - Elapsed;
		P.BodyForward = BenchForward;
		P.X -= TravelX*Ease(.09, .64, T);
		P.Y += TravelY*Ease(.475, .875, T);
		P.Yaw = OpenYaw*Ease(.875, 1.935, T);
		P.BodyYaw = P.Yaw;
		P.Drive = std::max({Pulse(.09, .64, T), .78*Pulse(.475,.875,T), .86*Pulse(.875,1.935,T)});
		P.Grasp[0] = 1.-Ease(.018, .45, T);
		P.Grasp[1] = 1.-Ease(.066, .51, T);
		P.Pedals = 1.-Ease(.015, .42, T);

		// Five-frame root samples from the 30 Hz retargeted GASP bench takes.
		// Animation evaluation removes the root for physics. Reconstruct its
		// travel along the *turned chair's* centre line before solving limbs.
		if (Rising)
		{
			// MH_int_sit_bench_sit_out_stand, frames 15..75.
			constexpr double ForwardCm[] = {0.,0.,0.,1.4,7.3,16.4,27.3,38.4,48.4,57.,63.8,68.3,69.9};
			const double U = std::clamp((Elapsed-1.74)/(RiseSeconds-1.74), 0., 1.);
			P.ClipSeconds = .5+U*2.;
			P.ClipWeight = Ease(.00,.21,U);
			P.BodyForward += Key(ForwardCm, U*12.)*.01;
			P.Sitting = 1.-Ease(.225,.658,U);
			P.Hands = 1.-Ease(.255,.448,U);
			P.Tucked = 1.-Ease(.153,.341,U);
			// The open runner sits to starboard. Finish looking down the
			// centre of the aisle as the feet come off the footrest.
			P.BodyYaw += 26.*Ease(.62,.982,U);
			P.EyeYaw = OpenYaw*Ease(.79,1.89,T)+26.*Ease(.36,.954,U);
			P.EyePitch -= 14.*Pulse(.01,1.89,T) + 7.*Pulse(.05,.71,U);
			P.EyePitch -= RestPitch*Ease(.57,1.,U);
			P.EyeDip = .048*Pulse(.09,.61,U);
		}
		else
		{
			// MH_int_sit_bench_sit_into_fwd, frames 25..105. Turn to face
			// the aisle by the short starboard arc then look ahead of the
			// swivel so the first-person camera never does a full revolution.
			constexpr double ForwardCm[] = {102.1,87.2,73.7,61.5,50.5,40.7,32.1,24.6,18.2,12.8,8.5,5.1,2.6,.9,.1,0.,0.};
			constexpr double Facing[] = {179.9,171.9,153.,126.7,96.3,65.2,36.8,14.5,1.8,0.,0.};
			const double U = std::clamp(Elapsed/1.445, 0., 1.);
			P.ClipSeconds = (25.+U*80.)/30.;
			P.ClipWeight = 1.-Ease(.832, 1., U);
			P.BodyAlign = Ease(.0, .34, U);
			P.BodyForward += Key(ForwardCm, U*16.)*.01;
			P.BodyYaw -= Key(Facing, U*16.);
			P.Sitting = Ease(.545,.872,U);
			P.Hands = Ease(.635,.835,U);
			P.Tucked = Ease(.71,.897,U);
			P.EyeYaw = 114.*Ease(.015,.972,Elapsed)*(1.-Ease(1.146,2.357,Elapsed));
			// Glance down to place the near hand and then find the grips.
			P.EyePitch -= 21.*Pulse(.17,2.21,Elapsed) + 11.*Pulse(2.19,SitSeconds,Elapsed);
			P.EyeDip = .024*Pulse(.77,1.52,Elapsed);
		}
		P.BodyForward += (SeatedForward-BenchForward)*P.Sitting;
		return P;
	}
}
