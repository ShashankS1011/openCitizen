#include "SpaceLandingGuidance.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstdlib>

namespace
{
	using namespace spaceflight::landing;
	using planet::length;

	int Total = 0;
	void Check(const bool Good, const char* Name)
	{
		++Total;
		if (!Good)
		{
			std::fprintf(stderr, "FAIL  %s\n", Name);
			std::exit(1);
		}
	}

	struct Landing
	{
		double Time;
		double OffsetM;
		double Yaw;
		double SinkMps;
	};

	Landing Trial(const int Fps, const Vec3d& From, const Vec3d& Initially, const double Heading,
		const bool Enclosed, const double Power = 1., const double Legs = 0.)
	{
		const double Dt = 1. / Fps;
		Reading Pad;
		Route Path;
		Pad.ClearM = Enclosed ? 26.6 : 200.;
		Pad.Power = Power;
		Pad.PositionM = From;
		Pad.VelocityMps = Initially;
		Pad.YawRad = Heading;
		double Impact = 0.;
		bool Premature = false;
		bool HitRoof = false;
		bool Jam = false;
		bool HighTouch = false;
		for (int I = 0; I <= Fps * 185; ++I)
		{
			const double Time = I * Dt;
			Pad.TopMps = Enclosed ? 250. : std::clamp(25. + std::max(0., Pad.PositionM.z) * .35, 25., 250.) * Power;
			Pad.GearDown = Time >= Legs;
			const Step Out = Guide(Dt, Pad, Path);
			Jam |= Out.Obstructed;
			if (Out.Touchdown)
			{
				Check(Pad.GearDown && !Premature && !Jam, "landing leg and obstruction interlocks");
				Check(!HighTouch && !HitRoof, "clears floor and hangar ceiling throughout");
				Check(Pad.OffsetM() < .48 && std::abs(Pad.YawRad) < .02, "lands on centreline facing along the pad");
				Check(Impact > .2 && Impact <= 1.06, "soft contact");
				return {Time, Pad.OffsetM(), Pad.YawRad, Impact};
			}
			Premature |= Path.Stage == Phase::Descend && !Pad.GearDown;
			Pad.VelocityMps = Out.VelocityMps;
			Pad.PositionM = Pad.PositionM + Pad.VelocityMps * Dt;
			const double Error = std::remainder(Out.YawRad - Pad.YawRad, 6.283185307179586);
			Pad.YawRad += std::clamp(Error * -std::expm1(-1.7 * Dt), -1.45 * Dt, 1.45 * Dt);
			Pad.YawRad = std::remainder(Pad.YawRad, 6.283185307179586);
			HitRoof |= Enclosed && Pad.PositionM.z + Pad.RoofM > Pad.ClearM;
			if (Pad.PositionM.z < .034)
			{
				Pad.OnGround = true;
				HighTouch |= Pad.OffsetM() > 3.;
				Impact = -Pad.VelocityMps.z;
				Pad.VelocityMps = {};
			}
		}
		std::fprintf(stderr, "Approach from %.2f,%.2f,%.2f to %.2f,%.2f,%.2f in phase %d\n",
			From.x, From.y, From.z, Pad.PositionM.x, Pad.PositionM.y, Pad.PositionM.z, static_cast<int>(Path.Stage));
		Check(false, "autoland completed");
		return {};
	}
}

int main()
{
	using namespace spaceflight::landing;
	Reading Pad;
	Check(Pad.Fits(), "Wyvern fits a normal berth");
	Pad.SpanM = 22.;
	Check(!Pad.Fits(), "no reservation on an apron smaller than the wings");
	Pad.SpanM = 64.;
	Pad.ClearM = 7.;
	Check(!Pad.Fits(), "reject low roofs");
	Pad.ClearM = 26.6;
	Pad.PositionM = {0., 0., 13.};
	Pad.GearDown = true;
	Check(Pad.Steady(), "aligned hover");
	Pad.YawRad = -.34;
	Check(!Pad.Steady(), "misaligned yaw");
	Pad.YawRad = 0.;
	Pad.VelocityMps.y = 2.;
	Check(!Pad.Steady(), "excess lateral speed");
	Pad.VelocityMps = {};
	Pad.PositionM.y = 220.;
	Route Occupied;
	Step Hold;
	for (int I = 0; I < 125; ++I) { Hold = Guide(1./30., Pad, Occupied); }
	Check(Hold.Obstructed, "solid obstruction releases pilot control");
	for (const int Fps : {20, 30, 60, 144})
	{
		const Landing Station = Trial(Fps, {-990., -84., 14.}, {15., 0., 0.}, 2.8, true, 1., 6.);
		const Landing Planet = Trial(Fps, {500., 320., 240.}, {-60., 0., -13.}, -1.8, false, 1., 6.);
		const Landing Close = Trial(Fps, {.2, -.5, 2.2}, {}, 0., false);
		const Landing Roof = Trial(Fps, {53., .4, 7.5}, {}, 3.14, true, .7, 6.);
		std::printf("Landing %3dHz  station %.1fs, surface %.1fs, short %.1fs, close roof %.1fs, sink %.2f/%.2f m/s\n",
			Fps, Station.Time, Planet.Time, Close.Time, Roof.Time, Station.SinkMps, Planet.SinkMps);
		Check(Close.Time < 4.5 && Station.Time < 51. && Planet.Time < 55., "bounded approach time");
	}
	for (const double Power : {.55, .86, 1.3})
	{
		for (const double Phi : {0., 1.12, 2.85, 4.92})
		{
			const Vec3d Radial(std::cos(Phi), std::sin(Phi), 0.);
			Trial(30, Radial * 177. + Vec3d(0., 0., 37.), Radial * -42., Phi, false, Power, 6.);
			Trial(30, Radial * 2900. + Vec3d(0., 0., 1560.), {31., -12., -46.}, Phi, false, Power, 6.);
			Trial(30, Radial * 30. + Vec3d(0., 0., 6.), {}, Phi, true, Power, 14.4);
		}
	}
	std::printf("PASS  %d autoland checks\n", Total);
}
