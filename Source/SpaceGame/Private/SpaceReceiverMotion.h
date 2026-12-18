// Harrier hand scanner. Local centimetres from the operator's eye, with
// positive front along the horizontal heading and positive side to the right.
#pragma once

#include "SpaceSurveyLock.h"

namespace SpaceReceiverMotion
{
	inline double Ease(double T)
	{
		T = std::clamp(T, 0., 1.);
		return T*T*(3.-2.*T);
	}

	struct FLift
	{
		double Travel = 0.;
		double Key = 0.;
		double Page = 1.;

		bool Active() const { return Travel > 0.; }
		bool Visible() const { return Travel >= .39; }
		double Grip() const { return Ease(Travel/.38); }
		double Raise() const { return Ease((Travel-.275)/.725); }
		double Dial() const { return Ease(Page/.16) * Ease((.48-Page)/.25); }
		double Press() const { return Ease(Key); }

		void Step(double Seconds, bool Open, bool Pressed, bool Turn, double Pitch)
		{
			if (!std::isfinite(Seconds) || !std::isfinite(Pitch)) { return; }
			const double Dt = std::clamp(Seconds, 0., .10);
			// Close the fingers below the field of view. Let the forearms
			// take longer to reach a high panel. Reverse cleanly on a re-open.
			const double Span = SpaceSurvey::RaiseSec + (Open ? .082 : .045) + .12*Ease(Pitch/1.3);
			Travel = std::clamp(Travel + (Open ? Dt : -Dt)/Span, 0., 1.);
			Key = std::clamp(Key + (Open && Pressed ? 12. : -9.)*Dt, 0., 1.);
			Page = Open && Turn ? 0. : std::min(1.,Page+Dt);
		}
	};

	// Fitted against the reference thumb surface in the receiver's frame.
	// Finger flexion closes on the upper amber key, opposition reaches the
	// encoder under it. Lift the pad over the two smaller keys on the way.
	struct FThumb
	{
		double Base, Middle, End;
		double Across, Around;
	};
	inline FThumb Thumb(double Press, double Dial)
	{
		const double P = Press * (1.-Dial);
		return {16.17 - 2.94*P + 6.83*Dial, 56.79 - 9.94*P - 1.65*Dial,
			36.85 - 5.35*P - 8.79*Dial, 3.96 - 1.02*P + 4.18*Dial + 10.*Dial*(1.-Dial),
			-.42 + 2.67*P - 15.67*Dial};
	}

	struct FArm
	{
		double Front, Side, Height;
		double Length;
		double Palm;
	};
	struct FPoint { double Front, Side, Height; };
	struct FFrame
	{
		double Front, Side, Height;
		double Incline, Roll;

		FPoint Offset(double Sign, double Scale) const
		{
			// Same frame and calibrated palm offsets as ApplyReceiverGrip.
			const double X = Sign * (15.25 + 6.142*Scale);
			const double Y = 1.683*Scale;
			const double Z = -1.40 + 4.894*Scale;
			const double Across = X*std::cos(Roll)-Y*std::sin(Roll);
			const double Down = Y*std::cos(Roll)+X*std::sin(Roll);
			return {-Down*std::sin(Incline)-Z*std::cos(Incline), Across,
				-Down*std::cos(Incline)+Z*std::sin(Incline)};
		}

		// Move the instrument together, along its sightline, before either
		// wrist gets to the two-bone solver's hard reach limit.
		double Limit(const FArm& Arm, double Sign) const
		{
			const FPoint Wrist = Offset(Sign,Arm.Palm);
			const double F = Wrist.Front-Arm.Front, S = Wrist.Side-Arm.Side, H = Wrist.Height-Arm.Height;
			const double A = Front*Front + Side*Side + Height*Height;
			const double B = F*Front + S*Side + H*Height;
			const double Reach = .99*Arm.Length - .65;
			const double C = F*F+S*S+H*H-Reach*Reach;
			if (A+2.*B+C <= 0. || A < 1.) { return 1.; }
			return std::clamp((std::sqrt(std::max(0.,B*B-A*C))-B)/A, .28, 1.);
		}

		void Fit(const FArm& Left, const FArm& Right)
		{
			const double Scale = std::min(Limit(Left,-1.),Limit(Right,1.));
			Front *= Scale;
			Side *= Scale;
			Height *= Scale;
		}
	};

	inline FFrame Pose(double Lift, double Pitch, double Time, double Speed, double Reading,
		double Outside, double TanHalfFov, const FArm& Left, const FArm& Right)
	{
		const double C = std::cos(Pitch), S = std::sin(Pitch);
		const double Breath = std::sin(Time*2.76);
		const double Step = std::clamp(Speed/250.,0.,1.)*std::sin(Time*8.63);
		const double Drop = 8.48-7.54*Reading + Outside*(5.15+2.48*Reading) + .15*Breath + .46*Step*Step;
		const double Distance = 40.8-2.7*Reading-3.8*Outside + .27*Breath;
		FFrame Out{std::max(9., Distance*C+Drop*S), .40*Step+.22*Breath, Distance*S-Drop*C,
			std::clamp(std::atan(.47-.30*Reading)-Pitch,-1.22,1.43), .012*Breath+.012*Step};
		Out.Fit(Left,Right);

		// Pull the lower edge of the glass back inside the view at short
		// reach and narrow FOV. Allow an observer's arms to hang lower.
		const double Depth = Out.Front*C + Out.Height*S;
		const double Below = Out.Front*S - Out.Height*C;
		const double Corner = 5.1*std::cos(Out.Roll) + 8.5*std::abs(std::sin(Out.Roll));
		const double Near = Depth - Corner*std::abs(std::sin(Out.Incline+Pitch));
		const double Margin = std::max(0., .92*TanHalfFov*(9./16.)*Near
			- Corner*std::abs(std::cos(Out.Incline+Pitch)) - .26);
		const double Correction = (std::clamp(Below,-Margin,Margin)-Below)*(1.-Outside);
		Out.Front += S*Correction;
		Out.Height -= C*Correction;
		const double Arc = 4.*Lift*(1.-Lift);
		Out.Front = 15. + (Out.Front-15.)*Lift + 8.*Arc;
		Out.Height = -44. + (Out.Height+44.)*Lift;
		Out.Side = Out.Side*Lift + (1.-Lift)*2.2;
		Out.Incline = .87 + (Out.Incline-.87)*Lift;
		Out.Roll += .073*Arc;
		Out.Fit(Left,Right);
		return Out;
	}
}
