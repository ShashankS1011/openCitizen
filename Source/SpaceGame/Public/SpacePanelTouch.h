#pragma once

#include <algorithm>
#include <cmath>

// Coordinates in the display frame, centimetres along the line of
// approach, to the viewer's right, and up. These values drive only the
// gesture. Screen input and all of its callbacks remain synchronous.
namespace SpacePanelTouch
{
	struct FPoint
	{
		double X = 0., Y = 0., Z = 0.;
		double Size() const { return std::sqrt(X*X+Y*Y+Z*Z); }
	};

	struct FArm
	{
		FPoint Glass;          // button relative to posed shoulder
		double Length, Scale;  // upper + forearm, hand scale
	};

	struct FSample
	{
		double U = .5, V = .5;
		double Weight = 0., Reach = 0., Press = 0.;
		bool Right = true;

		FPoint Approach(const FArm& Arm) const
		{
			const double Ready = 1.-Reach;
			const double Back = std::clamp(Arm.Glass.X-37., 4., 15.);
			const double Drop = std::clamp(13.+Arm.Glass.Z*.35, 5., 14.);
			return {-.035-.46*(1.-Press)-Ready*Back, (Right ? 1. : -1.)*Ready*4.5, -Drop*Ready};
		}
	};

	struct FFit
	{
		double Pitch = 0., Yaw = 0.;
		double Distance = 0., Cost = 1.e6, Skin = 0.;
		FPoint ToWrist;
		bool CanTouch() const { return Cost < 1.e5; }
	};

	inline FFit Fit(const FArm& Arm, const FSample& Pose)
	{
		const auto& T = Arm.Glass;
		const double S = Pose.Right ? 1. : -1.;
		const double Depth = std::max(30., T.X);
		FFit Plan;
		Plan.Pitch = std::clamp(.49*T.Z/Depth, -.19, .16);
		Plan.Yaw = std::clamp(.48*(T.Y+4.48*S)/Depth, -.20, .20);
		// Index surface fitted to the curled reference hand. The final
		// solve uses the posed knuckles, including each hand's scale.
		const double Cp = std::cos(Plan.Pitch), Sp = std::sin(Plan.Pitch);
		const double Cy = std::cos(Plan.Yaw), Sy = std::sin(Plan.Yaw);
		const double Along = 16.19*Cp - 6.12*Sp;
		const FPoint Hand{Along*Cy + 4.48*S*Sy, Along*Sy - 4.48*S*Cy, 16.19*Sp + 6.12*Cp};
		// The round fingertip rolls a fraction of a millimetre over
		// the glass on an inclined press. Match the skinned pad.
		const double P = Plan.Pitch, Y = Plan.Yaw*S;
		Plan.Skin = Arm.Scale*(.25*P - .16*Y + .30*(P*P+Y*Y) - .36*P*Y);
		const auto Ready = Pose.Approach(Arm);
		Plan.ToWrist = {T.X+Ready.X-Plan.Skin-Hand.X*Arm.Scale, T.Y+Ready.Y-Hand.Y*Arm.Scale, T.Z+Ready.Z-Hand.Z*Arm.Scale};
		Plan.Distance = Plan.ToWrist.Size();
		if (T.X >= 32. && T.X <= 75. && std::abs(T.Y) <= 38. && T.Z >= -37. && T.Z <= 32.
			&& Arm.Scale >= .88 && Arm.Scale <= 1.14 && Arm.Length >= 43. && Arm.Length <= 75.
			&& Plan.Distance >= 13. && Plan.Distance <= .955*Arm.Length)
		{
			Plan.Cost = .42*Plan.Distance + std::abs(Plan.ToWrist.Y) + (Pose.Right ? 0. : 2.7);
		}
		return Plan;
	}

	inline double Ease(double X)
	{
		X = std::clamp(X,0.,1.);
		return X*X*(3.-2.*X);
	}

	struct FStroke
	{
		static constexpr double Duration = .81;
		double Age = Duration;
		FSample Start;
		double U = .5, V = .5;
		double NextU = .5, NextV = .5;
		bool Pending = false, Releasing = false;

		bool Active() const { return Age < (Releasing ? .185 : Duration); }
		FSample Sample() const
		{
			if (Releasing)
			{
				FSample Out = Start;
				Out.Weight *= 1.-Ease(Age/.185);
				Out.Reach *= 1.-Ease(Age/.142);
				Out.Press *= 1.-Ease(Age/.07);
				return Out;
			}
			const double Ready = Ease(Age/.22);
			const double Pull = Ease((Duration-Age)/.26);
			const double Reach = Ease((Age-.08)/.23) * Ease((.62-Age)/.185);
			const double Press = Ease((Age-.28)/.055) * Ease((.46-Age)/.05);
			return {Start.U+(U-Start.U)*Ready, Start.V+(V-Start.V)*Ready,
				(Start.Weight+(1.-Start.Weight)*Ready)*Pull,
				Reach + Start.Reach*(1.-Ease(Age/.095)), Press, Start.Right};
		}
		void Begin(bool Right, double AtU, double AtV)
		{
			Start = {AtU,AtV,0.,0.,0.,Right};
			U = AtU; V = AtV;
			Age = 0.;
			Pending = Releasing = false;
		}
		void Withdraw()
		{
			if (Releasing || !Active()) { return; }
			Start = Sample();
			Age = 0.;
			Pending = false;
			Releasing = true;
		}
		void Again(double AtU, double AtV)
		{
			// Only the latest repeated click on this same screen is
			// queued for display. Lift the finger before moving across.
			NextU = AtU; NextV = AtV;
			Pending = true;
		}
		void Tick(double Dt)
		{
			if (!Active() || !std::isfinite(Dt) || Dt <= 0.) { return; }
			if (Pending && Age >= (Releasing ? .085 : .515))
			{
				Start = Sample();
				Age = 0.;
				U = NextU; V = NextV;
				Pending = Releasing = false;
			}
			Age = std::min(Duration, Age + std::min(.075,Dt));
		}
	};
}
