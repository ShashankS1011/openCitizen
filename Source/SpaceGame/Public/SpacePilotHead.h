#pragma once

#include <algorithm>
#include <cmath>

// The pilot's head in the seat: a weight on a neck, held up by somebody who is trying to see where they are
// going. It is left behind when the ship surges, tips with the turns, leads a little into them, and is
// knocked by what strikes the hull, from the side it was struck. No engine types: tested on its own.
namespace spaceflight::head
{
	struct Three { double X = 0., Y = 0., Z = 0.; };

	/** Ship space: X forward, Y to the right, Z up. Offsets in centimetres, turns in radians: Roll toward the right shoulder, Pitch up, Yaw right. */
	struct State
	{
		Three At, Going;
		Three Tilt, Turning; // X roll, Y pitch, Z yaw

		/** Felt: how the seat accelerates, m/s2. Rate: the ship rolling right, nose up and nose right, rad/s. */
		void Step(double Dt, const Three& Felt, const Three& Rate)
		{
			if (!(Dt > 0.)) { return; }
			const auto Give = [](double Push, double Soft, double Most) { return Most * std::tanh(Push / Soft); };
			// Back against the rest there is hardly any way to go; forward and down there is.
			const Three Rest = {Give(-Felt.X, 42., Felt.X > 0. ? 1.7 : 4.2), Give(-Felt.Y, 34., 3.1), Give(-Felt.Z, 48., Felt.Z > 0. ? 2.4 : 1.6)};
			const Three Lean = {
				Give(-Felt.Y, 34., .024) + Give(-Rate.X, 2.2, .055),
				Give(-Felt.Z, 60., .026) + Give(Felt.X, 60., Felt.X > 0. ? .010 : .024) + Give(Rate.Y, 1.2, .022),
				Give(Rate.Z, .9, .042)};
			const int Steps = std::clamp(static_cast<int>(std::ceil(Dt * 240.)), 1, 64);
			const double H = std::min(Dt, .25) / Steps;
			for (int I = 0; I < Steps; ++I)
			{
				Spring(At.X, Going.X, Rest.X, 13., .62, H); Spring(At.Y, Going.Y, Rest.Y, 11.5, .55, H); Spring(At.Z, Going.Z, Rest.Z, 14., .60, H);
				Spring(Tilt.X, Turning.X, Lean.X, 9.5, .66, H); Spring(Tilt.Y, Turning.Y, Lean.Y, 12., .62, H); Spring(Tilt.Z, Turning.Z, Lean.Z, 7., .85, H);
			}
			Hold(At.X, Going.X, -2.6, 6.); Hold(At.Y, Going.Y, -5.2, 5.2); Hold(At.Z, Going.Z, -4., 3.);
			Hold(Tilt.X, Turning.X, -.11, .11); Hold(Tilt.Y, Turning.Y, -.075, .075); Hold(Tilt.Z, Turning.Z, -.08, .08);
		}

		/** The hull is knocked along Way (a unit vector); the head is not, and so goes the other way about the cabin. Hard: 0 to 1. */
		void Knock(const Three& Way, double Hard)
		{
			const double V = 18. + 62. * std::clamp(Hard, 0., 1.);
			Going.X -= Way.X * V; Going.Y -= Way.Y * V; Going.Z -= Way.Z * V * .8;
			const double W = .20 + .75 * std::clamp(Hard, 0., 1.);
			Turning.X -= Way.Y * W; Turning.Y += (Way.X * .7 - Way.Z * .5) * W; Turning.Z -= Way.Y * .35 * W;
		}

		/** One of the ship's own guns: felt through the frame, not seen as a sway. */
		void Thump(double Side, double Hard)
		{
			Going.X += 4.5 * Hard; Going.Z += 2.2 * Hard;
			Turning.X += .030 * Side * Hard; Turning.Y += .045 * Hard;
		}

	private:
		static void Spring(double& X, double& V, double Goal, double Omega, double Damping, double H)
		{
			V = (V + H * Omega * Omega * (Goal - X - H * V)) / (1. + 2. * Damping * Omega * H);
			X += V * H;
		}
		static void Hold(double& X, double& V, double Low, double High)
		{
			if (X < Low) { X = Low; V = std::max(V, 0.); }
			if (X > High) { X = High; V = std::min(V, 0.); }
		}
	};
}
