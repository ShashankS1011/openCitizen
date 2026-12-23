#pragma once

#include <algorithm>
#include <cmath>
#include <cstdint>

// Someone at a screen for a long watch: where their eyes rest and for how long, and how they sit. Eyes do not
// sweep: they stop on a thing, jump to the next and stop again; along a line of figures in short steps, out of the
// window for longer. And nobody holds one posture: every half minute or so they shift their weight, sit back, come
// in to look closer. No engine types: tested alone (Tests/Flight/SeatedLife.cpp).
namespace SpaceSeatedLife
{
	enum class ELook : std::uint8_t { Screen, Window, Pilot };

	struct FInput
	{
		bool Pilot = false;   // somebody in the other seat to glance at
		bool Alert = false;   // a fight: close to the glass, quick eyes, no lounging
		bool Busy = false;    // a hand is at the keys: sit still for it
	};

	struct FPose
	{
		ELook Look = ELook::Screen;
		double U = 0., V = 0.;     // where on it, -1 to 1 across and up
		double Lean = 0.;          // -1 sat well back, 1 in close to the glass
		double Roll = 0.;          // -1 to 1, weight on the left or the right
		double Slide = 0.;         // 0 to 1, the resting hand forward along its pad
		double Sigh = 0.;          // 0 to 1, a deeper breath as they resettle
	};

	class FLife
	{
	public:
		explicit FLife(std::uint32_t Seed = 1u) : State(Seed*2654435761u+97u) { Shift = Rnd(6., 16.); }

		FPose Step(double Dt, const FInput& In)
		{
			Dt = std::clamp(std::isfinite(Dt) ? Dt : 0., 0., .1);
			if ((Dwell -= Dt) <= 0.) { Next(In); }
			SincePilot += Dt;

			if (In.Alert && !Was) { Shift = 0.; } // (they come forward at once)
			Was = In.Alert;
			if (!In.Busy) { Shift -= Dt; }
			if (Shift <= 0. && Along >= 1.) { Settle(In); }
			if (Along < 1.)
			{
				Along = std::min(1., Along+Dt/Takes);
				const double E = Along*Along*Along*(10.+Along*(-15.+6.*Along));
				Out.Lean = From[0]+(To[0]-From[0])*E;
				// The weight goes over a little ahead of the back, and the hand comes after.
				const double L = std::clamp(Along*1.25, 0., 1.), H = std::clamp(Along*1.3-.3, 0., 1.);
				Out.Roll = From[1]+(To[1]-From[1])*L*L*(3.-2.*L);
				Out.Slide = From[2]+(To[2]-From[2])*H*H*(3.-2.*H);
				Out.Sigh = Deep*std::pow(std::sin(3.14159265358979*Along), 2.);
			}
			else { Out.Sigh = 0.; }
			return Out;
		}

		int Fixations = 0, Settles = 0;

	private:
		double Rnd(double A, double B) { State ^= State << 13; State ^= State >> 17; State ^= State << 5; return A+(B-A)*(State/4294967296.); }

		void Next(const FInput& In)
		{
			++Fixations;
			if (Left > 0)
			{
				// On along the line they are reading, or down to the next.
				--Left;
				Out.U += Rnd(.16, .36);
				if (Out.U > .86) { Out.U = Rnd(-.82, -.62); Out.V -= Rnd(.18, .3); if (Out.V < -.8) { Out.V = Rnd(.3, .75); } }
				Dwell = In.Alert ? Rnd(.16, .34) : Rnd(.22, .52);
				return;
			}
			const double Pick = Rnd(0., 1.);
			if (In.Pilot && !In.Alert && SincePilot > 26. && Pick < .3)
			{
				Out.Look = ELook::Pilot; Out.U = Out.V = 0.; SincePilot = 0.; Dwell = Rnd(.7, 1.5);
			}
			else if (Out.Look == ELook::Screen && Pick > (In.Alert ? .72 : .58))
			{
				Out.Look = ELook::Window; Out.U = Rnd(-.9, .9); Out.V = Rnd(-.35, .5); Dwell = In.Alert ? Rnd(.4, 1.) : Rnd(1.1, 3.4);
			}
			else if (Out.Look == ELook::Window && Pick < .3)
			{
				Out.U = std::clamp(Out.U+Rnd(-.7, .7), -1., 1.); Out.V = Rnd(-.35, .5); Dwell = Rnd(.6, 2.);
			}
			else
			{
				Out.Look = ELook::Screen; Out.U = Rnd(-.82, .1); Out.V = Rnd(-.5, .75);
				Left = Rnd(0., 1.) < .7 ? static_cast<int>(Rnd(2., 7.)) : 0;
				Dwell = Left ? Rnd(.25, .5) : In.Alert ? Rnd(.4, .9) : Rnd(.8, 2.2);
			}
		}

		void Settle(const FInput& In)
		{
			++Settles;
			From[0] = Out.Lean; From[1] = Out.Roll; From[2] = Out.Slide;
			if (In.Alert) { To[0] = Rnd(.65, 1.); To[1] = Rnd(-.2, .2); To[2] = Rnd(.5, .9); }
			else
			{
				// Somewhere other than where they are.
				To[0] = Out.Lean > .1 ? Rnd(-.9, -.1) : Rnd(-.1, .8);
				To[1] = (Out.Roll > 0. ? -1. : 1.)*Rnd(.15, .95);
				To[2] = Rnd(0., 1.);
			}
			const double Far = std::fabs(To[0]-From[0])+.6*std::fabs(To[1]-From[1]);
			Takes = (In.Alert ? .75 : 1.15)+.7*Far;
			Deep = In.Alert ? 0. : Rnd(0., 1.) < .5 ? Rnd(.5, 1.) : 0.;
			Along = 0.;
			Shift = In.Alert ? Rnd(9., 20.) : Rnd(13., 36.);
		}

		FPose Out;
		std::uint32_t State;
		double Dwell = 0., SincePilot = 12., Shift = 10., Along = 1., Takes = 1., Deep = 0.;
		double From[3] = {}, To[3] = {};
		int Left = 0;
		bool Was = false;
	};
}
