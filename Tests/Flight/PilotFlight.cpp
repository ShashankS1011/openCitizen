#include "SpaceFlightModel.h"
#include "SpacePilotFlight.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

namespace
{
	using namespace spaceflight::pilot;
	using planet::dot;
	using planet::length;
	using planet::normalized;

	int N = 0;
	void Check(const bool Good, const char* Caption)
	{
		++N;
		if (!Good)
		{
			std::fprintf(stderr, "FAIL  %s\n", Caption);
			std::exit(1);
		}
	}

	struct Trial
	{
		Sky Air;
		Order Goal;
		Motion Ship;
		Controls Pilot;
		Vec3d Travel;
		double Bank = 0.;
		double Slip = 0.;
		void Step(const double Dt)
		{
			const Vec3d Delta = Fly(Dt, Air, Goal, Pilot, Ship);
			Travel = Travel + Delta;
			Air.GroundM += dot(Delta, Air.Vertical);
			Air.AheadM += dot(Delta, Air.Vertical);
			Bank = std::max(Bank, std::abs(Pilot.BankRad));
			Slip = std::max(Slip, length(planet::cross(Ship.VelocityMps, Ship.Forward)));
		}
	};

	void TurnTrials()
	{
		const auto Corner = [](const int Fps, const double Density)
		{
			Trial A;
			A.Air.Density = Density;
			A.Ship.VelocityMps = {160., 0., 0.};
			A.Goal.SpeedMps = 160.;
			A.Goal.Direction = {0., 1., 0.};
			for (int I = 0; I < Fps * 5; ++I)
			{
				A.Step(1. / Fps);
				if (I == Fps / 2)
				{
					Check(A.Pilot.BankRad > 0. && A.Ship.Up.y > .12, "pilot banks into a right turn");
				}
			}
			return A;
		};
		const Trial A = Corner(30, 1.);
		const Trial B = Corner(144, 1.);
		const Trial C = Corner(30, 0.);
		std::printf("Cornering  bank %.1f / %.1f deg, slip %.1f / %.1f m/s, 30 vs 144 Hz %.2fm\n",
			A.Bank * 57.296, C.Bank * 57.296, A.Slip, C.Slip, length(A.Travel-B.Travel));
		Check(A.Bank > .85 && A.Bank < 1.17, "hard bank in air");
		Check(C.Bank < .53 && C.Slip > 1.2*A.Slip, "longer arc in vacuum");
		Check(length(A.Travel-B.Travel) < 1.5, "frame-independent corner");
		Check(A.Ship.Forward.y > .999 && A.Ship.Up.z > .999, "wings level on exit");

		Trial Reversal;
		Reversal.Goal.Direction = {-1., 0., 0.};
		for (int I = 0; I < 300; ++I) { Reversal.Step(1./60.); }
		Check(Reversal.Ship.Forward.x < -.999, "wake reversal from exactly astern");
		Trial Zenith;
		Zenith.Air.Density = .9;
		double WorstJump = 0.;
		for (int I = 0; I < 900; ++I)
		{
			const double Phase = I * .012;
			Zenith.Goal.Direction = {std::cos(Phase), 0., std::sin(Phase)};
			const Vec3d Previous = Zenith.Ship.Up;
			Zenith.Step(1./60.);
			WorstJump = std::max(WorstJump, length(Previous-Zenith.Ship.Up));
		}
		Check(WorstJump < .066 && std::abs(dot(Zenith.Ship.Forward, Zenith.Ship.Up)) < 1.e-9,
			"no snap rolls through a vertical loop");
	}

	void TerrainTrials()
	{
		const auto Dive = [](const int Fps, const Vec3d& Spin)
		{
			const Vec3d Up = spaceflight::Rotate({0., 0., 1.}, Spin);
			const Vec3d Nose = spaceflight::Rotate({1., 0., 0.}, Spin);
			Trial A;
			A.Air.GroundM = 730.;
			A.Air.AheadM = 730.;
			A.Air.Vertical = Up;
			A.Air.Density = .96;
			A.Ship.Forward = normalized(Nose - Up * .96);
			A.Ship.Up = normalized(Nose * .96 + Up);
			A.Ship.VelocityMps = A.Ship.Forward * 405.;
			A.Goal.Direction = -Up;
			A.Goal.SpeedMps = 440.;
			double Closest = 1.e8;
			for (int I = 0; I < Fps * 16; ++I)
			{
				A.Step(1./Fps);
				Closest = std::min(Closest, A.Air.GroundM);
			}
			std::printf("Dive  nearest %.1fm end %.1fm at %d Hz\n", Closest, A.Air.GroundM, Fps);
			Check(Closest > 35. && A.Air.GroundM < 360., "safe recovery remains low for atmospheric pass");
			return A;
		};
		const Vec3d Tilt(-.37, -.45, .622);
		const Trial A = Dive(30, {});
		const Trial B = Dive(30, Tilt);
		const Trial C = Dive(144, {});
		Check(length(B.Travel - spaceflight::Rotate(A.Travel, Tilt)) < .1, "arbitrary planet orientation");
		Check(std::abs(A.Air.GroundM - C.Air.GroundM) < 2.5, "recovery altitude at 30 vs 144 Hz");
		Trial Ridge;
		Ridge.Air.GroundM = 245.;
		Ridge.Air.AheadM = -2.;
		Ridge.Ship.VelocityMps = {180., 0., 0.};
		Ridge.Goal.SpeedMps = 160.;
		for (int I = 0; I < 120; ++I) { Ridge.Step(1./60.); }
		Check(Ridge.Air.AheadM > 85., "climbs before reaching a ridge");
		Trial Formation;
		Formation.Air.GroundM = 110.;
		Formation.Air.AheadM = 110.;
		Formation.Goal.Joining = true;
		Formation.Goal.MatchMps = {20., 0., -180.};
		for (int I = 0; I < 240; ++I) { Formation.Step(1./60.); }
		Check(Formation.Air.GroundM > 35., "formation cannot drag a wingman underground");
	}

	void WeatherTrials()
	{
		const auto Cruise = [](const Vec3d& Wind, const bool Join, const double Speed)
		{
			Trial A;
			A.Air.Density = .84;
			A.Air.WindMps = Wind;
			A.Goal.SpeedMps = Speed;
			A.Goal.Joining = Join;
			A.Goal.MatchMps = A.Ship.VelocityMps = {Speed, 0., 0.};
			for (int I = 0; I < 300; ++I) { A.Step(1./30.); }
			return A;
		};
		const Trial Crossing = Cruise({0., 17., 0.}, false, 125.);
		const Trial Head = Cruise({-17., 0., 0.}, false, 125.);
		const Trial Tail = Cruise({17., 0., 0.}, false, 125.);
		const Trial Join = Cruise({0., -18., 0.}, true, 90.);
		const Trial Hover = Cruise({17., -18., 0.}, false, 0.);
		std::printf("Wind  17 m/s gust, course error %.2fm, crab %.1f deg, speed %.0f / %.0f m/s\n",
			Crossing.Travel.y, std::asin(Crossing.Ship.Forward.y) * 57.296, Head.Ship.VelocityMps.x, Tail.Ship.VelocityMps.x);
		Check(Crossing.Ship.Forward.y < -.065 && length(Crossing.Ship.VelocityMps) > 120., "banks into a crosswind");
		Check(Crossing.Travel.y > .15 && Crossing.Travel.y < 6., "limited displacement under gusts");
		Check(Head.Travel.x + 125. < Tail.Travel.x, "course speed responds to the wind");
		Check(std::abs(Join.Travel.y) < .0001 && length(Hover.Travel) < .0001, "hold station in a gale");
	}

	void WingTrials()
	{
		const auto Run = [](const int Fps, const double Density)
		{
			Trial A;
			Wing Link;
			A.Air.Density = Density;
			A.Goal.Joining = true;
			A.Goal.Skill = 2.;
			A.Travel = {-385., 70., 12.};
			A.Ship.Forward = {0., -1., 0.};
			A.Ship.VelocityMps = A.Ship.Forward * 125.;
			Vec3d Lead, Speed;
			double MaxError = 0.;
			double MinSeparation = 1.e9;
			const double Dt = 1. / Fps;
			for (int I = 0; I <= Fps*12; ++I)
			{
				const double T = I * Dt;
				const double Yaw = planet::clampd(T-6.5, 0., 2.)*.38;
				const double Tilt = .55 * std::sin(planet::clampd(T-6.5, 0., 3.) * 1.04719755);
				const Vec3d Spin(0., 0., Yaw);
				const Vec3d Nose = spaceflight::Rotate({1., 0., 0.}, Spin);
				const Vec3d Offset = spaceflight::Rotate(spaceflight::Rotate({-65., 70., 12.}, {-Tilt, 0., 0.}), Spin);
				const Vec3d Before = Speed;
				const double Max = Density > .1 ? 211. : 4040.;
				const double Pace = Max * planet::clampd((T - 5.)/1.74, 0., 1.) * std::exp(-4. * std::max(0., T - 8.45));
				Speed = Nose * Pace;
				Lead = Lead + (Before + Speed)*(.5*Dt);
				const WingTarget Target = Link.Follow(T, Dt, Density, Speed, Lead-A.Travel, Offset);
				A.Goal.SharedDeltaMps = Target.SharedDeltaMps;
				A.Goal.MatchMps = Target.VelocityMps;
				A.Goal.SpeedMps = length(Target.VelocityMps);
				A.Goal.Direction = length(Target.ErrorM) > 15. ? normalized(Target.VelocityMps) : Nose;
				A.Step(Dt);
				const double Error = length(A.Travel - Lead - Offset);
				if (I == 5*Fps) { Check(Error < 3., "joins before departure"); }
				if (T > 5.)
				{
					MaxError = std::max(MaxError, Error);
					MinSeparation = std::min(MinSeparation, length(A.Travel - Lead));
				}
			}
			std::printf("Wing  %.0f%% air at %d Hz, peak station error %.2fm, separation %.2fm\n",
				100.*Density, Fps, MaxError, MinSeparation);
			Check(MaxError < 27., "escort stays visible through turn and sudden brake");
			Check(MinSeparation > 72., "wing never clips leader");
			const WingTarget Leave = Link.Follow(22., Dt, Density, {}, {}, {});
			Check(length(Leave.SharedDeltaMps) < .0001 && length(Leave.VelocityMps) < .0001,
				"no acceleration from stale sample after recall");
			return MaxError;
		};
		for (const double Air : {.91, 0.})
		{
			const double Low = Run(20, Air);
			const double High = Run(144, Air);
			Check(std::abs(Low - High) < 5., "station accuracy independent of frame rate");
		}
		Trial Stall;
		Stall.Goal.Joining = true;
		Stall.Goal.MatchMps = Stall.Ship.VelocityMps = {4040., 0., 0.};
		Stall.Step(.4);
		Check(std::abs(Stall.Travel.x - 4040.*spaceflight::MotionSeconds(.4)) < .001,
			"screenshot stall keeps both ships on one simulation clock");
	}

	void TrafficTrials()
	{
		const Vec3d F(1., 0., 0.);
		const Vec3d U(0., 0., 1.);
		Check(length(MakeRoom(F, U, {140., 0., 0.}, F * 300., 45.)) < 1.e-6, "ignore receding traffic");
		Check(length(MakeRoom(F, U, {130., 90., 0.}, F * -220., 44.)) < 1.e-6, "safe passing distance");
		Check(MakeRoom(F, U, {130., 0., 0.}, F * -220., 40.).y > .4, "face-to-face traffic takes opposite lanes");
		for (const double Speed : {95., 270., 420.})
		{
			Trial A;
			Trial B;
			A.Travel = F * (-1.7*Speed);
			B.Travel = -A.Travel;
			A.Ship.VelocityMps = F * Speed;
			B.Ship.VelocityMps = -A.Ship.VelocityMps;
			A.Goal.Direction = A.Ship.Forward = F;
			B.Goal.Direction = B.Ship.Forward = -F;
			A.Goal.SpeedMps = B.Goal.SpeedMps = Speed;
			double Closest = 1.e8;
			for (int I = 0; I < 180; ++I)
			{
				if (I % 6 == 0)
				{
					const Vec3d Rel = B.Ship.VelocityMps-A.Ship.VelocityMps;
					A.Goal.Separation = MakeRoom(A.Ship.Forward, U, B.Travel-A.Travel, Rel, 40.);
					B.Goal.Separation = MakeRoom(B.Ship.Forward, U, A.Travel-B.Travel, -Rel, 40.);
				}
				A.Step(1./60.);
				B.Step(1./60.);
				Closest = std::min(Closest, length(A.Travel-B.Travel));
			}
			std::printf("Traffic  two %.0f m/s ships pass %.1fm apart\n", Speed, Closest);
			Check(Closest > 28. && Closest < 105., "room for both wings");
		}
	}

	void LandingTrials()
	{
		for (const Vec3d& Up : {Vec3d(0., 0., 1.), normalized({.233, .55, -.82}), Vec3d(0., 1., 0.)})
		{
			const Vec3d Offset = Up * 3000. + normalized(planet::cross({1., 0., 0.}, Up)) * 2100.;
			Approach Arc;
			Arc.Begin(Offset, Up, {0., 0., 1.});
			const double T = Arc.Duration;
			Check(length(Arc.At(0.).PositionM-Offset) < 1.e-6 && Arc.At(0.).Gear == 0., "starts at spawn, gear stowed");
			Check(T > 14. && T < 38., "bounded approach time");
			Check(length(Arc.At(T-.01).PositionM) < .011 && Arc.At(T-.01).OnGroundSec < 0., "slow final sink");
			Check(Arc.At(T).Gear == 1. && length(Arc.At(T).PositionM) < .0001, "touchdown, legs deployed");
			const auto Down = Arc.At(T+.1);
			Check(Down.StrokeM > .03 && Down.StrokeM < .075, "settle on struts");
			Check(Arc.At(T+5.).Ramp == 1. && Arc.At(T+13.99).Ramp == 0., "ramp open only when grounded");
			const auto Gone = Arc.At(T+21.);
			Check(Gone.Gear == 0. && dot(Gone.PositionM, Up) > 350., "lifts off and retracts gear");
			double Lowest = 1.e8;
			double Peak = 0.;
			for (int I = 1; I < static_cast<int>((T+14.)*30.); ++I)
			{
				const auto Moved = Arc.At(I/30.);
				const auto Prev = Arc.At((I-1)/30.);
				Lowest = std::min(Lowest, dot(Moved.PositionM, Up)+Moved.StrokeM);
				Peak = std::max(Peak, length(Moved.PositionM-Prev.PositionM)*30.);
			}
			Check(Lowest > -1.e-7 && Peak < 332., "bounded speed and no gear penetration");
		}
	}
}

int main()
{
	TurnTrials();
	TerrainTrials();
	WeatherTrials();
	WingTrials();
	TrafficTrials();
	LandingTrials();
	std::printf("PASS  %d pilot checks\n", N);
}

