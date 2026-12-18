#pragma once

#include <algorithm>
#include <cmath>

// Tessel Wyvern drive. The flight solver owns the motion of the ship.
// The nozzle, its flow indication and the plume share this actuator state.
namespace spaceflight::vane
{
	constexpr int Port = 0;
	constexpr int Starboard = 1;
	constexpr double BearingM = .658;
	constexpr double PivotXM = -9.977;
	constexpr double PivotYM = 4.05;
	constexpr double PivotZM = 1.513;
	constexpr double FullRad = 13. * .017453292519943295;
	constexpr double PointerXM = 7.611944;
	constexpr double PointerZM = 1.1574873;
	constexpr double InnerMarkM = .0205;
	constexpr double DialTravelM = .048;

	struct Supply
	{
		double Boost;
		double Flow;
	};

	// The governor can pull the throttle back to zero at top speed.
	// Keep a narrow jet against atmospheric drag. Free drift in vacuum
	// has no sustained load and retains only the core illumination.
	inline Supply ReadSupply(double AxialLoad, double SpeedMps, double Density, double Boost,
		double Spool, bool Braking, bool Coupled)
	{
		const double Load = std::clamp(AxialLoad,0.,1.);
		const double Air = std::clamp(Density,0.,1.);
		const double Sustain = Braking || !Coupled ? 0. : std::clamp(SpeedMps/81.,0.,1.)*Air;
		const double Burn = std::clamp(Boost,0.,1.)*std::min(1.,Load*2.75);
		const double Base = Coupled ? .069 + .044*Air : 0.;
		const double Level = Base+.67*Load+.28*Burn+.19*Sustain*(1.-Load);
		return {Burn,std::clamp(Level*Spool,0.,1.)};
	}

	struct Command
	{
		double Demand = 0.;    // [0,1] allowance from the power plant
		double YawRad = 0.;    // signed angular rate, positive to starboard
		double Density = 0.;
		double Boost = 0.;
		double Spool = 0.;
		bool Braking = false;
		bool Landed = false;
		bool Ready = false;
	};

	struct Bank
	{
		double Position = 0.;
		double Level = 0.;
		double Angle() const { return FullRad * Position; }
		double PointerM() const { return InnerMarkM + DialTravelM * Position; }

		// Minimum distance between the five central blade tips and
		// the thrust axis, including the lower copy rotated 180 degrees.
		double GapM() const { return BearingM + .918*std::sin(Angle()) - .357*std::cos(Angle()); }
		double MouthXM() const { return PivotXM - .943*std::cos(Angle()) - .307*std::sin(Angle()); }
		double RadiusM() const { return .482 + .043*Position; }
		double Aspect() const { return RadiusM() / (.877*GapM()); }

		void Step(double Seconds, double Target)
		{
			if (Seconds <= 0. || Target == Position) { return; }
			// Rate-limited travel, then damped as the setpoint approaches.
			// Split the elapsed time at the knee for the same motion through
			// a long frame as through a series of short frames.
			const double Distance = std::abs(Target - Position);
			const bool Opening = Target > Position;
			const double Rate = Opening ? 3.65 : 2.38;
			const double Tau = Opening ? .074 : .115;
			const double Linear = std::min(Seconds,std::max(0.,Distance/Rate - Tau));
			const double Remaining = (Distance-Rate*Linear) * std::exp((Linear-Seconds)/Tau);
			Position = Remaining < .0001 ? Target : Target + (Opening ? -Remaining : Remaining);
		}
	};

	struct Banks
	{
		Bank Jets[2];

		void Tick(double Dt, const Command& Pilot)
		{
			const double Seconds = std::clamp(Dt,.0,.32);
			const double Power = std::clamp(Pilot.Spool,.0,1.);
			const double Limit = Pilot.Landed ? 0. : Pilot.Braking ? .13*Power : Power;
			const double Flow = std::clamp(Pilot.Demand,.0,Limit);
			const double Idle = Power * (Pilot.Landed ? Pilot.Ready ? .074 : .0 : .032);
			const double Vacuum = 1. - std::clamp(Pilot.Density,0.,1.);
			const double Boost = std::clamp(Pilot.Boost,.0,1.);

			// Bias the opposed pair into the turn while preserving total
			// demand. At full output neither side can carry the other.
			const double Margin = std::min(Flow,Power-Flow);
			const double Rudder = std::clamp(Pilot.YawRad*1.83,-1.,1.);
			const double Delta = Pilot.Braking ? .0 : Rudder*std::min(Margin,.166);
			for (int I=0; I<2; ++I)
			{
				auto& Jet = Jets[I];
				Jet.Level = Flow + (I==Port ? Delta : -Delta);
				const double Expansion = Jet.Level * (.883 + .116*Boost) + .18*Vacuum*std::min(.8,Jet.Level*2.6);
				Jet.Step(Seconds, std::min(1.,Idle+Expansion));
			}
		}
	};
}

