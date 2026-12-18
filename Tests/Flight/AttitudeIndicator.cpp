#include "SpaceAttitudeIndicator.h"

#include <cstdio>
#include <cstdlib>

namespace
{
	using namespace spaceflight;
	using namespace spaceflight::instrument;

	int Checks = 0;
	void Require(bool Good, const char* Why)
	{
		++Checks;
		if (!Good)
		{
			std::fprintf(stderr, "Attitude: %s\n", Why);
			std::abort();
		}
	}

	Vec3d Up(double Pitch, double Roll)
	{
		return {std::sin(Pitch), -std::cos(Pitch)*std::sin(Roll), std::cos(Pitch)*std::cos(Roll)};
	}

	void Globes()
	{
		for (int X=-85; X<=85; X+=5)
		{
			for (int Y=-180; Y<=180; Y+=3)
			{
				const double Roll = Y*planet::kPi/180.;
				const double Pitch = X*planet::kPi/180.;
				const auto Vertical = Up(Pitch,Roll);
				Gauge Card;
				Card.Read(.016,Vertical,60.,0.,false);
				const auto North = Rotate(Rotate({0.,0.,1.},{0.,-Card.PitchRad,0.}),{Card.BankRad,0.,0.});
				Require(planet::length(Vec3d(-North.x,North.y,North.z)-Vertical)<1.e-9,
					"observer sees the same sky and horizon as the vehicle");
			}
		}
		Gauge Card;
		constexpr double Dt = 1./60.;
		for (int I=0; I<=180; ++I)
		{
			const auto Vertical = Up(I*planet::kPi/180.,0.);
			const auto Before = Card.BankRad;
			Card.Read(Dt,Vertical,60.,0.,false);
			Require(std::abs(Gauge::Wrap(Card.BankRad-Before))<=8.*Dt+1.e-9, "finite gimbal speed through pole");
			Require(std::isfinite(Card.PitchRad), "no singular pitch");
		}
		Require(std::abs(std::abs(Card.BankRad)-planet::kPi)<1.e-8, "inverted level after half-loop");
	}

	void Track()
	{
		for (double Hz : {12., 20., 30., 60., 120., 144.})
		{
			Gauge Card;
			const double Dt = 1./Hz;
			Card.Read(Dt,{0.,0.,1.},0.,.8,true);
			Require(std::abs(Card.Drift)<1.e-6, "stationary instrument centred");
			for (int I=0; I<2400; ++I)
			{
				const auto Goal = std::sin(I/Hz*5.)*planet::kPi;
				Card.Read(Dt,{0.,0.,1.},128.,Goal,false);
				const auto Here = Card.BallCm();
				Require(std::abs(Here.y)<=3.8 && std::abs(Here.x+6.5)<1.e-6,"drift travel bounded");
				Require(Here.z>=-9.4 && Here.z<=-9.08+1.e-6,"follows the curve of the tube");
			}
			for (int I=0; I<Hz; ++I) { Card.Read(Dt,{0.,0.,1.},120.,Gauge::MaxSlip*.5,false); }
			Require(std::abs(Card.Drift-.5)<.0001, "half-scale starboard drift independent of frame time");
			for (int I=0; I<Hz; ++I) { Card.Read(Dt,{0.,0.,1.},28.,.25,true); }
			Require(std::abs(Card.Drift)<.0001,"touchdown recentres ball");
		}
	}

	void Annunciators()
	{
		entry::Thermal Heat;
		profile::Trace Ground;
		auto State = Windows::Read(true,false,true,false,Ground,Heat);
		Require(State.Gear==Signal::Green && State.Hold==Signal::Standby, "parked gear down");
		Heat.Sheath = .7;
		Ground.Live = true;
		Ground.Warning = profile::Alert::Terrain;
		State = Windows::Read(true,true,false,false,Ground,Heat);
		Require(State.Heat==Signal::Amber && State.Hold==Signal::Cyan && State.Terrain==Signal::Amber &&
			State.Gear==Signal::Amber, "hold, hot edges, caution and moving gear");
		Heat.Sheath = 0.;
		Heat.Skin = .2;
		Ground.Warning = profile::Alert::PullUp;
		State = Windows::Read(true,false,false,true,Ground,Heat);
		Require(State.Heat==Signal::Cyan && State.Terrain==Signal::Red && State.Gear==Signal::Standby,
			"cooling and immediate recovery");
		Ground.Live = false;
		Require(Windows::Read(true,false,false,true,Ground,Heat).Terrain == Signal::Standby,
			"dormant profile cannot show a stale warning");
		Require(Windows::Read(false,true,true,false,Ground,Heat) == Windows{}, "dark with power removed");
	}
}

int main()
{
	Globes();
	Track();
	Annunciators();
	std::printf("Attitude %d checks\n",Checks);
}
