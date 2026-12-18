#include "SpaceCanopyWeather.h"

#include <algorithm>
#include <cmath>

namespace spaceflight::canopy
{
	namespace
	{
		double Unit(double Value)
		{
			return std::clamp(Value,0.,1.);
		}

		// Exact first-order deposition on uncovered area, with concurrent
		// drainage or ablation. A dry cell cannot produce water by itself.
		double Deposit(double Value, double Source, double Sink, double Dt)
		{
			const double Rate = Source+Sink;
			const double Target = Source/Rate;
			const double Next = Target+(Value-Target)*std::exp(-Rate*Dt);
			return Next<.00012 && Source<.00001 ? 0. : Next;
		}

		double Wrap(double Travel)
		{
			return Travel-Pane::RepeatM*std::floor(Travel/Pane::RepeatM);
		}
	}

	void Pane::Tick(double Dt, const Conditions& Air)
	{
		if (!Air.Powered) { Heater = false; }
		if (Dt<=0.) { return; }
		const double Pressure = Unit(Air.Column);
		const double Dry = Unit(1.-Pressure*25.);
		const double Flux = Air.Covered ? 0. : Unit(Air.Shower)*(1.-Dry);
		const double Solid = Unit(Air.Solid);
		const double Speed = length(Air.Wind);
		const double Shear = Unit(Speed*Pressure/133.);
		const double Windward = Unit((-.48*Air.Wind.x-.877*Air.Wind.z)*.038);
		const double Fall = Flux*(.68+.32*Unit(Air.Vertical.z)+.41*Windward);
		const double Liquid = (1.-Solid)*Fall;
		const double Frozen = Solid*Fall;
		const double Sense = std::min(Dt,1.);
		const double Aim = Heater ? 1. : 0.;
		const double ThermalRate = Heater ? .87 : .32+.18*Shear;
		const double Before = Heat;
		Heat = Aim+(Heat-Aim)*std::exp(-ThermalRate*Sense);
		if (std::abs(Heat-Aim)<.00012) { Heat=Aim; }
		const double Warm = .5*(Before+Heat);
		const double Cold = 1.-Warm;
		const double Melt = .039+Warm*1.33+.152*Liquid;
		const double FromIce = Rime*Melt*(1.-Dry);
		const double Drain = .188+.36*Shear+2.1*Warm+3.8*Dry;
		const double Sublime = .014+.63*Shear*Shear+2.3*Dry;
		Rime = Deposit(Rime,Frozen*.39*Cold*Cold,Melt+Sublime,Sense);
		Water = Deposit(Water,1.15*Liquid+.67*Frozen*Warm+FromIce,Drain,Sense);
		Impact += (Unit(Liquid*(.78+.41*Shear))-Impact)*(1.-std::exp(-9.*Sense));

		// Gravity drains down the nose while parked. At speed, airflow
		// pushes the beads toward the canopy arch. Integrate the smoothed
		// velocity analytically so a reversal does not rewind the pattern.
		const double WindFactor = .014*Pressure/std::sqrt(1.+std::pow(.014*Speed*Pressure,2.));
		const Vec3d Run = Air.Wind*WindFactor-Air.Vertical*(.207*(1.-.63*Shear));
		const Vec3d Goal = Water>.0001 ? Vec3d{Run.y,-.852*Run.x+.5*Run.z,Run.z} : Vec3d{};
		const double Blend = 1.-std::exp(-8.*Sense);
		const Vec3d Distance = Goal*Sense+(Flow-Goal)*(Blend/8.);
		Track = {Wrap(Track.x+Distance.x),Wrap(Track.y+Distance.y),Wrap(Track.z+Distance.z)};
		Flow = Flow+(Goal-Flow)*Blend;
	}

	void SunFilter::Advance()
	{
		Mode = Mode==FilterMode::Automatic ? FilterMode::Shade
			: Mode==FilterMode::Shade ? FilterMode::Clear : FilterMode::Automatic;
	}

	double SunFilter::DialDeg() const
	{
		return Mode==FilterMode::Automatic ? 0. : Mode==FilterMode::Clear ? -90. : 90.;
	}

	void SunFilter::Tick(double Dt, const Conditions& Air, const Vec3d& ToSun, double HorizonDrop, double Cloud)
	{
		using planet::smoothstep;
		const double Elevation = dot(Air.Vertical,ToSun);
		// A sun below the local horizontal can still clear the planet
		// during a climb. Attenuate cloud only while beneath its deck.
		const double Visible = smoothstep(-.03,.018,Elevation+Unit(HorizonDrop));
		const double Weather = Unit(Cloud)*smoothstep(.26,.85,Air.Column);
		Beam = Air.Covered ? 0. : Visible*(1.-.94*Weather*Weather);

		// A broad sensor cone anticipates the sun entering the view.
		// Side light or a bright sky alone calls for a much paler tint.
		const double Ahead = smoothstep(.28,.82,ToSun.x);
		const double High = 1.-smoothstep(.26,.76,ToSun.z);
		const double Low = smoothstep(-.54,-.12,ToSun.z);
		const double Direct = Beam*Ahead*High*Low;
		const double Scatter = Unit(Air.Column)*smoothstep(-.15,.32,Elevation)*(.18+.06*Ahead);
		const double Auto = Air.Covered ? 0. : Unit(.84*Direct+Scatter);
		const double Goal = !Air.Powered || Mode==FilterMode::Clear ? 0. : Mode==FilterMode::Shade ? 1. : Auto;
		// Fast darkening and slower release avoid a flash during roll-out.
		const double Rate = Goal>Tint ? 5.7 : Mode==FilterMode::Automatic && Air.Powered ? 1.46 : 3.8;
		Tint = Goal+(Tint-Goal)*std::exp(-Rate*std::max(Dt,0.));
		if (std::abs(Tint-Goal)<.0002) { Tint=Goal; }
	}
}
