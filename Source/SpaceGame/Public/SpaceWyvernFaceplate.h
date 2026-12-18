#pragma once

#include <algorithm>
#include <cmath>

namespace wyvern::faceplate
{
	constexpr double Degrees(double Governor)
	{
		return -120. + 240.*(std::clamp(Governor,.1,1.)-.1)/.9;
	}

	// Thumbwheel steps set the governor immediately. Only a pilot looking
	// directly at the physical LIM selector reaches for it. The dial then
	// follows the same live reading as a remote setting on the column.
	struct Wheel
	{
		static constexpr double ReachS=.25;
		static constexpr double HoldS=.125;
		static constexpr double ReleaseS=.17;
		static constexpr double PeakRate=522.;
		static constexpr double Response=25.;
		static constexpr double PadRadiusCm=.93;

		double CapDeg=0.;
		double TwistDeg=0.;
		double PadCm=0.;
		double Age=0.;
		double LastNotchS=0.;
		double FirstAngle=0.;
		double InitialWrist=0.;
		double InitialRadius=0.;
		double ReleaseAge=0.;
		double ReleaseWrist=0.;
		double ReleaseRadius=0.;
		int Direction=0;
		bool Active=false;

		bool Settling() const { return !Active && (PadCm>0. || TwistDeg!=0.); }
		static double Ease(double U)
		{
			const double F=std::clamp(U,0.,1.);
			return F*F*(3.-2.*F);
		}

		void Step(int Ticks,double AngleDeg)
		{
			if (!Ticks) { return; }
			if (!Active)
			{
				Active=true;
				Age=0.;
				CapDeg=FirstAngle=AngleDeg;
				InitialWrist=TwistDeg;
				InitialRadius=PadCm;
				Direction=Ticks>0 ? 1 : -1;
			}
			LastNotchS=Age;
		}

		void Stop()
		{
			if (!Active) { return; }
			Active=false;
			ReleaseAge=0.;
			ReleaseWrist=TwistDeg;
			ReleaseRadius=PadCm;
		}

		// Exact approach for a rate-limited first order response. One
		// notch takes the exponential path, a burst of steps first
		// traverses the centre of the arc at constant angular speed.
		static double Follow(double Value,double Target,double Dt)
		{
			const double Dist=std::abs(Target-Value);
			const double Linear=std::max(0.,Dist-PeakRate/Response)/PeakRate;
			const double Time=std::min(Linear,Dt);
			const double Left=(Dist-Time*PeakRate)*std::exp(-Response*(Dt-Time));
			return Left<.075 ? Target : Target-std::copysign(Left,Target-Value);
		}

		// Return true if this frame still owns the moving dial.
		bool Advance(double Dt,double Target)
		{
			Dt=std::clamp(Dt,0.,.125);
			if (!Active)
			{
				if (Settling())
				{
					ReleaseAge+=Dt;
					const double Back=1.-Ease(ReleaseAge/ReleaseS);
					TwistDeg=ReleaseWrist*Back;
					PadCm=ReleaseRadius*Back;
				}
				return false;
			}
			const double Before=Age;
			Age+=Dt;
			const double T=std::max(0.,Age-std::max(Before,ReachS));
			if (T>0.) { CapDeg=Follow(CapDeg,Target,T); }
			// The forearm points into the panel. A positive rotation
			// about its outward normal is negative in the hand frame.
			const double Turn=std::clamp(10.*Direction-.73*(CapDeg-FirstAngle),-26.,26.);
			TwistDeg=InitialWrist+(Turn-InitialWrist)*Ease(Age/ReachS);
			PadCm=InitialRadius+(PadRadiusCm-InitialRadius)*Ease(Age/.124);
			if (Age>=std::max(LastNotchS,ReachS)+HoldS && CapDeg==Target) { Stop(); }
			return true;
		}
	};
}

