#pragma once

#include <algorithm>
#include <cmath>

// Optional rate steering for a relative mouse. The player moves a spring
// centre once and can sustain the turn without moving the mouse again.
// Input and output are angles per rendered frame, as on the default helm.
namespace spaceflight
{
	// A direct mouse reports displacement for the rendered frame. Clipping
	// that angle to one frame's turn allowance discards more of the same
	// short flick at higher frame rates. Let a flick spend up to 84 ms of
	// steering authority, including the frame it arrived on.
	struct MousePulse
	{
		double PendingRad = 0.;
		double TimeSec = 0.;
		double LastRad = 0.;

		double Feed(double Angle, double Dt, double Limit, double Full)
		{
			if (!std::isfinite(Angle) || !std::isfinite(Dt) || Dt<=0. || Limit<=0.)
			{
				*this = {};
				return 0.;
			}
			constexpr double Window = .084;
			const double Room = Limit * Dt;
			if (PendingRad*Angle<0.)
			{
				// Draw opposite swipes against each other. Any reverse
				// command takes effect on this very frame even if small.
				const double Bound = Limit * std::max(Dt,Window);
				const double Remaining = std::clamp(Angle,-Bound,Bound) + PendingRad;
				const double Reply = std::min(Room,std::abs(Angle));
				Angle = std::copysign(Remaining*Angle>0. ? std::max(std::abs(Remaining),Reply) : Reply, Angle);
				*this = {};
			}
			if (LastRad*Angle<0.) { TimeSec = 0.; }
			LastRad = Angle;
			TimeSec = std::abs(Angle)>Room || PendingRad!=0. ? std::min(.25,TimeSec+Dt) : 0.;
			const double Budget = Limit * std::max(0.,Window-TimeSec);
			const double Requested = PendingRad + Angle;
			const double Turn = std::clamp(Requested,-Room,Room);
			PendingRad = std::clamp(Requested-Turn,-Budget,Budget);
			if (std::abs(Angle)<=Room) { return Turn; }

			// A sustained drag can ask for the full bank even when the
			// wings are limiting yaw. Never store that excess demand.
			const double T = std::clamp((TimeSec-.5*Dt-.025)/.072,0.,1.);
			const double Amount = T*T*(3.-2.*T);
			const double Reach = std::max(Full,Limit)*Dt;
			return Turn + Amount*(std::clamp(Angle,-Reach,Reach)-Turn);
		}
	};

	struct MouseStick
	{
		static constexpr double TravelRad = .3344; // 209 counts at default sensitivity
		static constexpr double DeadZone = .068;
		double X = 0.; // right
		double Y = 0.; // up
		bool Latched = false;
		bool Active = false;
		MousePulse Horizontal;
		MousePulse Vertical;

		void Centre()
		{
			X = Y = 0.;
			Active = false;
			Horizontal = Vertical = {};
		}

		// The thumb button acts as a temporary mode in direct steering and
		// as a centring clutch in latched mode. No stored demand survives
		// opening a panel, looking around or returning to the ground.
		void Step(double& Yaw, double& Pitch, double Dt, double YawRate, double PitchRate,
			bool Enable, bool Thumb, bool Toggle, bool Brake, double YawLimit=0., double PitchLimit=0.)
		{
			if (Toggle)
			{
				Latched = !Latched;
				Centre();
			}
			if (!Enable || (!Latched && !Thumb))
			{
				if (Enable && !Brake && YawLimit>0. && PitchLimit>0.)
				{
					X = Y = 0.;
					Active = false;
					Yaw = Horizontal.Feed(Yaw,Dt,YawLimit,YawRate);
					Pitch = Vertical.Feed(Pitch,Dt,PitchLimit,PitchRate);
				}
				else { Centre(); }
				return;
			}
			Horizontal = Vertical = {};
			if ((Latched && Thumb) || Brake || !std::isfinite(Yaw) || !std::isfinite(Pitch)
				|| Dt <= 0. || !std::isfinite(Dt))
			{
				Centre();
				Yaw = Pitch = 0.;
				return;
			}
			Active = true;
			X += Yaw / TravelRad;
			Y += Pitch / TravelRad;
			// Clamp the point itself. A sweep beyond the rim never winds
			// up hidden travel that must be unwound before reversing.
			const double Radius = std::hypot(X,Y);
			if (Radius > 1.)
			{
				X /= Radius;
				Y /= Radius;
			}
			if (Radius <= DeadZone)
			{
				// Let tiny deltas accumulate, including at high frame
				// rates. Zero output throughout the dead zone.
				Yaw = Pitch = 0.;
				return;
			}
			const double R = std::min(Radius,1.);
			const double F = (R-DeadZone)/(1.-DeadZone);
			const double Gain = F*(.38+.62*F*F)/R;
			Yaw = X*Gain*Dt*YawRate;
			Pitch = Y*Gain*Dt*PitchRate;
		}
	};
}

