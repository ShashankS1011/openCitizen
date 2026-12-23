#pragma once

#include <algorithm>
#include <cmath>

// Standing on a deck that will not keep still. The feet stay with the deck; the hips are left behind
// when it goes, the back leans the other way to make up for it, the knees give, and the arms come out
// when it is sudden. After a shove they stand lower and wider for a while, expecting another.
// The body's own space: +X its left, +Y forward. Centimetres, radians, seconds. No engine types.
namespace SpaceSeaLegs
{
	struct FPose
	{
		double ShiftX = 0., ShiftY = 0.; // the hips, over the feet
		double Drop = 0.;                // and down
		double LeanX = 0., LeanY = 0.;   // the back: toward the left, and forward
		double Width = 0.;               // each foot outward
		double ArmL = 0., ArmR = 0.;     // out from the side, 0 to 1
		bool Any() const { return std::abs(ShiftX)+std::abs(ShiftY)+Drop+ArmL+ArmR > .02; }
	};

	struct FLegs
	{
		double X = 0., Y = 0., VX = 0., VY = 0., Rough = 0., Arms = 0.;

		/** PushX, PushY: how the deck is being driven under them, m/s2, in their own space. Steady: 0 a passenger .. 1 an old hand. Own: 0 to 1, theirs alone. */
		FPose Step(double Dt, double PushX, double PushY, double Steady, double Own)
		{
			Dt = std::clamp(Dt, 0., .25);
			const double Omega = 4.9+1.5*Own, Damping = .42+.22*std::clamp(Steady, 0., 1.);
			const double Push = std::hypot(PushX, PushY), Felt = Push > 1.e-6 ? 11.*std::tanh(Push/11.)/Push : 0.;
			const int Steps = std::clamp(static_cast<int>(std::ceil(Dt*120.)), 1, 32);
			const double H = Dt/Steps;
			for (int I = 0; I < Steps; ++I)
			{
				// Left behind: the hips go against the push.
				VX = (VX-H*(Omega*Omega*X+100.*Felt*PushX*.95))/(1.+2.*Damping*Omega*H); X += VX*H;
				VY = (VY-H*(Omega*Omega*Y+100.*Felt*PushY*.95))/(1.+2.*Damping*Omega*H); Y += VY*H;
			}
			const double Speed = std::hypot(VX, VY), Alarm = std::min(1., Push/9.+Speed/75.);
			// Quick to brace, slow to trust it again.
			Rough += (Alarm-Rough)*(1.-std::exp(-Dt*(Alarm > Rough ? 9. : .38)));
			const double Reach = std::clamp((Speed-12.)/34., 0., 1.);
			Arms += (Reach-Arms)*(1.-std::exp(-Dt*(Reach > Arms ? 11. : 2.4)));
			const auto Soft = [](double V, double Most) { return Most*std::tanh(V/Most); };
			FPose Out;
			Out.ShiftX = Soft(X, 8.); Out.ShiftY = Soft(Y, Y > 0. ? 8. : 5.5);
			Out.LeanX = -.021*Out.ShiftX; Out.LeanY = -.023*Out.ShiftY+.07*Rough;
			Out.Drop = 5.5*Rough+.05*std::abs(Out.ShiftX)+.10*std::abs(Out.ShiftY);
			Out.Width = 4.5*std::clamp((Rough-.12)/.6, 0., 1.);
			// The arm away from the way they are going comes up the more.
			const double Side = std::clamp(VX/60., -1., 1.);
			Out.ArmL = Arms*std::clamp(.75-.45*Side, 0., 1.); Out.ArmR = Arms*std::clamp(.75+.45*Side, 0., 1.);
			return Out;
		}
	};
}
