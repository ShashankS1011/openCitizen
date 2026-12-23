#include "SpaceDogfight.h"

#include "SpaceFlightModel.h"

#include <algorithm>
#include <cmath>

namespace spaceflight::pilot
{
	using planet::clampd;
	using planet::cross;
	using planet::dot;
	using planet::length;
	using planet::lerpd;
	using planet::saturate;
	using planet::smoothstep;

	namespace
	{
		constexpr double Pi = 3.14159265358979323846;

		Vec3d Unit(const Vec3d& V, const Vec3d& Else)
		{
			const double N = length(V);
			return N > 1.e-8 ? V * (1. / N) : Else;
		}

		Vec3d Without(const Vec3d& V, const Vec3d& Normal) { return V - Normal * dot(V, Normal); }

		bool NearGround(const Sky& Air) { return Air.GroundM < 6000.; }
	}

	const char* MoveName(const EMove Move)
	{
		static const char* Names[] = {"none", "break", "barrel roll", "split-S", "climbing reversal", "scissors", "flip", "extend"};
		return Names[std::clamp(static_cast<int>(Move), 0, static_cast<int>(EMove::Count) - 1)];
	}

	double Scene::Range() const { return length(ThreatM); }
	double Scene::Astern() const { return -dot(Own.Forward, Unit(ThreatM, Own.Forward)); }
	double Scene::Closing() const { return dot(Own.VelocityMps - ThreatMps, Unit(ThreatM, Own.Forward)); }

	double Manoeuvre::DiveRoomM(const double SpeedMps)
	{
		// Two radii of the pull, the roll before it, and what it takes to flatten out.
		return 2. * std::max(SpeedMps, 120.) / 1.15 + 420.;
	}

	EMove Manoeuvre::Choose(const Scene& Now, const EMove Last, const double U, const double V)
	{
		double Weight[static_cast<int>(EMove::Count)] = {};
		const auto Give = [&Weight](const EMove Move, const double Share) { Weight[static_cast<int>(Move)] += Share; };
		const double Range = Now.Range(), Astern = Now.Astern(), Closing = Now.Closing();
		const bool Void = Now.Air.Density < .04;
		const double Speed = length(Now.Own.VelocityMps);
		const bool Sky = Now.Air.GroundM > DiveRoomM(Speed) && Now.Air.AheadM > DiveRoomM(Speed);
		if (Astern > .35)
		{
			// Coming in too fast to follow a hard turn: turn hard, and they go by.
			Give(EMove::Break, 1. + 1.6 * smoothstep(20., 110., Closing) * (1. - smoothstep(700., 1500., Range)));
			Give(EMove::Barrel, .9 + .7 * (1. - smoothstep(250., 800., Range)));
			// Settled in close behind, at the same speed: cross and cross again until they are not.
			if (Now.Skill >= 1.) { Give(EMove::Scissors, 1.3 * (1. - smoothstep(20., 90., Closing)) * (1. - smoothstep(500., 1100., Range))); }
			if (Now.Skill >= 1. && Sky) { Give(EMove::SplitS, 1.1 * smoothstep(300., 900., Range)); }
			if (Now.Skill >= 1. && !Void) { Give(EMove::Climb, (Sky ? .45 : .9) * smoothstep(170., 300., Speed)); }
			if (Now.Skill >= 2. && Void) { Give(EMove::Flip, 1.9 * smoothstep(250., 700., Range)); }
			if (Range > 1300.) { Give(EMove::Extend, .8); }
		}
		else if (Astern > -.55)
		{
			// Off to one side: into them, so the angle opens quickest.
			Give(EMove::Break, 2.2);
			Give(EMove::Barrel, .5);
			if (Now.Skill >= 2. && Void) { Give(EMove::Flip, 1.); }
		}
		else
		{
			// Nose to nose: round the line of fire, still coming.
			Give(EMove::Barrel, 2.);
			Give(EMove::Break, .5);
			if (Now.Skill >= 1. && !Void) { Give(EMove::Climb, .4); }
		}
		Weight[static_cast<int>(Last)] = 0.;
		double Sum = 0.;
		for (const double Each : Weight) { Sum += Each; }
		if (Sum <= 0.) { return EMove::Break; }
		// The better pilots pick what suits best more often. The green ones pick anything.
		const double Keen = 1. + .8 * clampd(Now.Skill, 0., 3.) * V;
		double Total = 0.;
		for (double& Each : Weight) { Each = std::pow(Each / Sum, Keen); Total += Each; }
		double At = clampd(U, 0., .999999) * Total;
		for (int I = 0; I < static_cast<int>(EMove::Count); ++I)
		{
			if (Weight[I] <= 0.) { continue; }
			At -= Weight[I];
			if (At <= 0.) { return static_cast<EMove>(I); }
		}
		return Last == EMove::Break ? EMove::Barrel : EMove::Break;
	}

	void Manoeuvre::Begin(const EMove Which, const Scene& Now, const double U)
	{
		Move = Which;
		Last = Which;
		Time = 0.;
		Nose0 = Unit(Now.Own.Forward, {1., 0., 0.});
		Up0 = Unit(Without(NearGround(Now.Air) ? Now.Air.Vertical : Now.Own.Up, Nose0), Now.Own.Up);
		Velocity0 = Now.Own.VelocityMps;
		const Vec3d Right = Unit(cross(Up0, Nose0), {0., 1., 0.});
		// Toward the side they are on. Dead astern, either will do.
		const double Which0 = dot(Now.ThreatM, Right);
		Turn = std::abs(Which0) > .05 * Now.Range() ? (Which0 > 0. ? 1. : -1.) : (U < .5 ? -1. : 1.);
		// With air under the wings a break is a level turn, nose a little low to keep its speed. In vacuum any way is as good.
		const double Tilt = NearGround(Now.Air) ? -.14 : (U - .5) * 2.4;
		Side = Unit(Right * (Turn * std::cos(Tilt)) + Up0 * std::sin(Tilt), Right);
		switch (Which)
		{
		case EMove::Break: Duration = 1.7 + .8 * U; break;
		case EMove::Barrel: Duration = 1.9 + .5 * U; break;
		case EMove::SplitS: Duration = 3.1; break;
		case EMove::Climb: Duration = 3.; break;
		case EMove::Scissors: Duration = 3.4 + .8 * U; break;
		case EMove::Flip: Duration = 2.1 + .3 * clampd(Now.Skill, 0., 3.); break;
		case EMove::Extend: Duration = 2.6 + 1.2 * U; break;
		default: Duration = 0.; break;
		}
	}

	Ask Manoeuvre::Step(const double Dt, const Scene& Now)
	{
		Ask Out;
		Out.Direction = Now.Own.Forward;
		Out.SpeedMps = Now.TopMps;
		if (!Active()) { Move = EMove::None; return Out; }
		Time += std::max(Dt, 0.);
		const double T = saturate(Time / std::max(Duration, .01));
		const double Speed = length(Now.Own.VelocityMps);
		if (Move == EMove::SplitS && NearGround(Now.Air) && Time < 1.3
			&& std::min(Now.Air.GroundM, Now.Air.AheadM) < DiveRoomM(Speed) * lerpd(.86, .62, Time / 1.3))
		{
			// Not enough sky for it after all.
			const double Kept = Turn;
			Begin(EMove::Climb, Now, .5);
			Turn = Kept;
			return Step(0., Now);
		}
		switch (Move)
		{
		case EMove::Break:
		{
			// Hard over and slow: the turn is tighter the less speed it carries, and whoever follows runs past.
			Out.Direction = Unit(Side + Now.Own.Forward * .22, Side);
			if (dot(Now.Own.Forward, Side) > .93) { Side = Unit(cross(cross(Nose0, Side), Now.Own.Forward), Side); }
			Out.SpeedMps = lerpd(.56, .84, smoothstep(.45, 1., T)) * Now.TopMps;
			break;
		}
		case EMove::Barrel:
		{
			// Once and a bit round the line of flight, the top of the ship toward the middle of the roll the whole way.
			const double Rate = 2. * Pi * 1.25 / Duration;
			const double Round = Turn * Rate * Time;
			const Vec3d Right = cross(Up0, Nose0);
			const double Wide = .62 * smoothstep(0., .16, T) * (1. - .75 * smoothstep(.8, 1., T));
			// (Right-handed about the nose, the top goes to the left: hence the minus.)
			Out.Direction = Unit(Nose0 + (Up0 * std::sin(std::abs(Round)) - Right * (Turn * std::cos(Round))) * Wide, Nose0);
			Out.RollRadSec = -Turn * Rate * smoothstep(0., .1, T) * (1. - smoothstep(.86, 1., T));
			Out.SpeedMps = .78 * Now.TopMps;
			break;
		}
		case EMove::SplitS:
		{
			// Half a roll, then pull through the bottom of the loop and away underneath.
			constexpr double Rolling = .55;
			const double Pull = smoothstep(0., 1., clampd((Time - Rolling * .8) / (Duration - Rolling), 0., 1.));
			const double Angle = Pi * .97 * Pull;
			Out.Direction = Nose0 * std::cos(Angle) - Up0 * std::sin(Angle);
			Out.RollRadSec = Time < Rolling ? Turn * Pi / Rolling : 0.;
			Out.SpeedMps = .8 * Now.TopMps;
			break;
		}
		case EMove::Climb:
		{
			// Up over the top and back the other way, rolling upright as it levels.
			const double Angle = Pi * .92 * smoothstep(0., .8, T);
			Out.Direction = Unit(Nose0 * std::cos(Angle) + Up0 * std::sin(Angle) + Side * (.34 * std::sin(Angle)), Nose0);
			Out.RollRadSec = T > .66 ? Turn * Pi / (.34 * Duration) * (1. - smoothstep(.9, 1., T)) : 0.;
			Out.SpeedMps = .92 * Now.TopMps;
			break;
		}
		case EMove::Scissors:
		{
			// Across, and back across, slower each time.
			const double Leg = Duration / 4.;
			const int Which = static_cast<int>(Time / Leg);
			const double Way = Which % 2 == 0 ? 1. : -1.;
			Out.Direction = Unit(Nose0 * .52 + Side * Way, Nose0);
			Out.SpeedMps = lerpd(.62, .46, T) * Now.TopMps;
			break;
		}
		case EMove::Flip:
		{
			// Engines off, nose round on whoever is behind, and shoot while falling away from them.
			const Vec3d Drift = Now.ThreatMps - Now.Own.VelocityMps;
			const Vec3d Lead = Now.ThreatM + Drift * clampd(Now.Range() / 1100., 0., 2.);
			Out.Direction = Unit(Lead, Nose0);
			Out.Drift = saturate(1. - Now.Air.Density * 12.);
			const Vec3d Right = cross(Up0, Nose0);
			// (Side thrusters all the while: a ship that only drifts is the easiest shot there is.)
			const double Beat = Time * 2.5;
			Out.DriftMps = Velocity0 + (Right * (Turn * std::sin(Beat)) + Up0 * (.8 * std::sin(Beat * .71 + .5))) * 165.;
			Out.SpeedMps = Speed;
			Out.Guns = dot(Now.Own.Forward, Out.Direction) > .97;
			break;
		}
		case EMove::Extend:
		default:
		{
			// Straight out, faster than they can follow, never quite in a line.
			const Vec3d Away = Unit(Now.ThreatM * -1., Nose0);
			const Vec3d Flat = NearGround(Now.Air) ? Unit(Without(Away, Now.Air.Vertical) + Now.Air.Vertical * .08, Nose0) : Away;
			Out.Direction = Unit(Flat + Side * (.24 * std::sin(Time * 2.7)) + Up0 * (.13 * std::cos(Time * 2.1)), Nose0);
			Out.SpeedMps = 1.12 * Now.TopMps;
			break;
		}
		}
		if (Move != EMove::Flip && Now.Skill >= 1.)
		{
			// Never quite the same curve for as long as a bolt takes to arrive.
			const Vec3d Right = cross(Now.Own.Up, Now.Own.Forward);
			const double Wide = Move == EMove::SplitS || Move == EMove::Climb ? .1 : .17;
			Out.Direction = Unit(Out.Direction + (Right * std::sin(Time * 5.3 + Turn) + Now.Own.Up * std::cos(Time * 4.1)) * Wide, Out.Direction);
		}
		return Out;
	}

	int Pressing(const int Wing, const double Skill)
	{
		// Two on, the rest waiting their turn. The hardened ones bring a third.
		return std::min(Wing, Skill >= 2.5 ? 3 : 2);
	}

	Vec3d Perch(const Vec3d& QuarryForward, const Vec3d& Vertical, const int Lane, const double SkyM)
	{
		const Vec3d Along = Unit(Without(QuarryForward, Vertical), Unit(cross(Vertical, {.3, .5, .8}), {1., 0., 0.}));
		const Vec3d Right = cross(Vertical, Along);
		const int Row = std::abs(Lane) / 2;
		const double Hand = Lane % 2 == 0 ? 1. : -1.;
		return Right * (Hand * (1450. + 420. * Row)) - Along * (650. + 260. * Row)
			+ Vertical * (std::min(480. + 150. * Row, .8 * std::max(SkyM, 0.) + 260.));
	}
}
