#pragma once

#include "SpaceFlightModel.h"

#include <algorithm>
#include <array>
#include <cmath>

namespace spaceflight::profile
{
	constexpr int Intervals = 20;
	constexpr double Seconds = 5.;
	constexpr double Interval = Seconds / Intervals;
	constexpr double Inactive = 1.e6;

	enum class Alert { Clear, Terrain, PullUp };

	struct Sample
	{
		double ShipM = 0.;
		double SurfaceM = 0.;
	};

	struct Trace
	{
		std::array<Sample,Intervals+1> Values{};
		Vec3d CrossingM;
		double MinimumM = Inactive;
		double UntilSec = Inactive;
		double MarginM = 0.;
		Alert Warning = Alert::Clear;
		bool Live = false;
	};

	inline bool Needed(double Speed, double Sink, double Height, bool Gear, bool HasPad, double DeckGap)
	{
		// An approach to a built surface belongs to the pad instruments.
		// Fast dives still need a warning if the gear is out by mistake.
		if (Height>3200. || Height<0. || HasPad || DeckGap<35.) { return false; }
		if (Gear && Sink<16. && Speed<80.) { return false; }
		return Speed>24. || Sink>11.;
	}

	// Trace from the instantaneous body frame. A dynamics snapshot lets
	// the instruments run steering and handling without mutating the ship.
	// The caller evaluates the real radial terrain and ocean at each point.
	template<class Query>
	Trace Forecast(const Environment& Initial, const Controls& Input, const State& InitialState,
		Vec3d Velocity, const Vec3d& InitialUp, Vec3d Rate, const Query& Height, double LimitFactor = 0.)
	{
		Trace Out;
		const double InitialGap = Height(Vec3d());
		if (!std::isfinite(InitialGap)) { return Out; }
		Out.MinimumM = InitialGap;
		Out.Values[0] = {0.,-InitialGap};
		Out.MarginM = std::clamp(5.5+.024*length(Velocity),6.,18.);
		constexpr int Substeps = 6;
		constexpr double H = Interval/Substeps;
		Environment Env = Initial;
		State Pilot = InitialState;
		Controls Held = Input;
		Vec3d Right{0.,1.,0.}, Roof{0.,0.,1.}, Forward{1.,0.,0.}, Travel;
		Vec3d Up = InitialUp;
		double PreviousGap = InitialGap;
		// A steady contour flight within the buffer is deliberate. Warn
		// only for further loss of clearance or a genuine crossing.
		const double Threshold = std::min(Out.MarginM, std::max(.5, InitialGap-2.5));
		for (int I=1; I<=Intervals; ++I)
		{
			const Vec3d Before = Travel;
			for (int J=0; J<Substeps; ++J)
			{
				// Stick translation and speed hold persist. Mouse movement
				// settles quickly instead of predicting five seconds of spin.
				const double T = (I-1)*Interval + J*H;
				Held.Rates = Input.Rates*std::max(0.,1.-T/.27);
				const Impulse Next = Step(H,Env,Held,Pilot,Velocity,Up,Rate);
				const auto Map = [&](const Vec3d& P) { return Forward*P.x + Right*P.y + Roof*P.z; };
				const Vec3d Delta = Rotate(Next.DeltaMps,Next.RotationRad);
				Travel = Travel + Map(Velocity+Delta*.5)*H;
				const Vec3d X = Map(Rotate({1.,0.,0.},Next.RotationRad));
				const Vec3d Y = Map(Rotate({0.,1.,0.},Next.RotationRad));
				Forward = X;
				Right = Y;
				Roof = cross(X,Y);
				Velocity = Rotate(Velocity,-Next.RotationRad)+Next.DeltaMps;
				Rate = Next.Rate;
				Up = Rotate(Up,-Next.RotationRad);
				Env.WindMps = Rotate(Env.WindMps,-Next.RotationRad);
			}
			const double Gap = Height(Travel);
			if (!std::isfinite(Gap)) { return {}; }
			const double Rise = dot(Travel,InitialUp);
			Out.Values[I] = {Rise,Rise-Gap};
			Out.MinimumM = std::min(Out.MinimumM,Gap);
			if (Out.UntilSec==Inactive && Gap<Threshold && Gap<PreviousGap)
			{
				const double F = std::clamp((PreviousGap-Threshold)/(PreviousGap-Gap),0.,1.);
				Out.UntilSec = (I-1+F)*Interval;
				Out.CrossingM = Before+(Travel-Before)*F-InitialUp*Threshold;
			}
			PreviousGap = Gap;
			Env.GroundGapM = std::max(0.,Gap);
			if (LimitFactor>0.)
			{
				// The governor winds back when descending. Preserve any
				// tighter existing restriction for the rest of the trace.
				Env.LimitMps = std::min(Initial.LimitMps,LimitFactor*(25.+Env.GroundGapM*.35));
			}
		}
		Out.Warning = Out.UntilSec < 2.65 ? Alert::PullUp : Out.UntilSec < Seconds ? Alert::Terrain : Alert::Clear;
		Out.Live = true;
		return Out;
	}

	struct Latch
	{
		double LeftSec = 0.;
		Alert Last = Alert::Clear;

		// Escalate on the first confirmed sample, require a quarter of
		// a second of improving flight before extinguishing the warning.
		Alert Read(Alert Current, double Elapsed)
		{
			if (Current>=Last)
			{
				LeftSec = .245;
				Last=Current;
			}
			else if ((LeftSec-=Elapsed)<=0.) { Last=Current; }
			return Last;
		}
	};
}
