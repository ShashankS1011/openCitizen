#pragma once

#include <algorithm>
#include <cmath>
#include <initializer_list>

// Walk a short piece of a scheduled civilian's route in its local tangent
// plane. X follows the incoming edge, Y points right. Units are cm and s.
// No scene references survive a frame. The caller tests each displacement
// against scenery and the actual supporting surface before accepting it.
namespace SpacePavement
{
	// A kerb can stand 17 cm above the raised road and 21 cm over
	// a drain. Use the same limit for the forward sweep, the three
	// support probes and the step itself. Keep the head envelope.
	inline constexpr double MaxCurbCm = 22.;
	inline constexpr double SweepBottom = MaxCurbCm+1.;
	inline constexpr double SweepTop = 175.;
	inline constexpr double SweepHalf = (SweepTop-SweepBottom)*.5;
	inline constexpr double SweepCenter = SweepBottom+SweepHalf;

	struct FPair
	{
		double X = 0., Y = 0.;
		FPair operator+(FPair V) const { return {X + V.X, Y + V.Y}; }
		FPair operator-(FPair V) const { return {X - V.X, Y - V.Y}; }
		FPair operator*(double A) const { return {X*A, Y*A}; }
		FPair Right() const { return {-Y, X}; }
		double Dot(FPair V) const { return X*V.X + Y*V.Y; }
		double Sq() const { return Dot(*this); }
		double Size() const { return std::sqrt(Sq()); }
		FPair Unit() const { return *this * (1./std::max(1.e-8, Size())); }
		FPair Limit(double Length) const { return Sq() <= Length*Length ? *this : Unit()*Length; }
	};

	struct FLeg
	{
		FPair Goal;        // from the feet to the waypoint
		FPair Next;        // waypoint to next waypoint, zero on last leg
		bool Stop;
		double Lane = 38.;

		bool CanRound() const { return !Stop && Next.Sq() > 70.*70. && Next.X > -.50 * Next.Size(); }
		bool Passed() const
		{
			if (Goal.Sq() <= 1.) { return true; }
			if (!CanRound()) { return false; }
			// Cross the bisector without ever snapping the feet to the node.
			return Goal.Sq() < 115.*115. && Goal.Dot((FPair{1.,0.} + Next.Unit()).Unit()) <= 2.;
		}

		FPair Aim() const
		{
			if (!CanRound())
			{
				// Settle exactly at destinations and tight reversals.
				const double Shift = Lane * std::clamp((Goal.Size()-60.)/160., 0., 1.);
				return (Goal + FPair{0., Shift}).Unit();
			}
			const FPair Exit = Next.Unit();
			// Intersect the two right-hand walking lines, then turn the
			// shoulders toward the next leg in the last half stride.
			const double Shift = Lane / std::max(.7, 1. + Exit.X);
			const FPair Corner = Goal + (FPair{1.,0.}+Exit).Right()*Shift;
			return (Corner + Exit*std::max(0., 64.-Corner.X)).Unit();
		}

		double OffRouteSq(FPair Delta) const
		{
			const FPair D = Delta - Goal;
			const double In = D.Y*D.Y + std::max(0., D.X)*std::max(0., D.X);
			if (Stop || Next.Sq() < 1.) { return In; }
			const FPair Out = D - Next*std::clamp(D.Dot(Next)/Next.Sq(), 0., 1.);
			return std::min(In, Out.Sq());
		}
	};

	struct FOther
	{
		FPair Offset, Velocity;
		double Room;
		bool Priority;
	};

	struct FCrossing
	{
		static constexpr int Capacity = 7;
		FOther Nearby[Capacity]{};
		int Count = 0;

		void Notice(FOther Other)
		{
			const double Range = Other.Offset.Sq();
			if (Range > 326.*326. || (Other.Offset.X < -24. && Range > 90.*90.)) { return; }
			if (Count < Capacity) { Nearby[Count++] = Other; return; }
			int Replace = -1;
			double Far = Range;
			for (int I=0; I<Count; ++I)
			{
				const double D = Nearby[I].Offset.Sq();
				if (D > Far) { Far = D; Replace = I; }
			}
			if (Replace >= 0) { Nearby[Replace] = Other; }
		}

		double Risk(FPair Velocity) const
		{
			double Cost = 0.;
			for (int I=0; I<Count; ++I)
			{
				const FOther& P = Nearby[I];
				const FPair Relative = Velocity - P.Velocity;
				const double Closing = P.Offset.Dot(Relative);
				// At a crossing one yields earlier, so both don't perform
				// the same left/right correction every frame.
				const bool Crossing = std::abs(P.Velocity.Y) > std::max(62., std::abs(P.Velocity.X));
				const double Horizon = Crossing && !P.Priority ? .54 : 1.53;
				const double T = std::clamp(Closing/std::max(1., Relative.Sq()), 0., Horizon);
				const double D = (P.Offset - Relative*T).Sq();
				const double Margin = P.Room+19.;
				if (D >= Margin*Margin) { continue; }
				const double Near = std::sqrt(D);
				const double Overlap = (Margin-Near)/Margin;
				Cost += (1.65-T*.70)*Overlap*Overlap*11.;
				if (Near < P.Room)
				{
					Cost += .30 + (P.Room-Near)*.16 + std::clamp(Closing*.0002, -.25, 1.);
				}
			}
			return Cost;
		}

		FPair Protect(FPair Step) const
		{
			// Regardless of what another person does next tick, don't
			// enter their current footprint, even while sliding at a wall.
			bool Limited = false;
			for (int I=0; I<Count; ++I)
			{
				const FOther& P = Nearby[I];
				const double Sq = P.Offset.Sq();
				if (Sq >= 100.*100. || Sq < .01) { continue; }
				const double Room = std::max(0., Sq-(P.Room-4.)*std::sqrt(Sq));
				const double Excess = Step.Dot(P.Offset) - Room;
				if (Excess > 0.)
				{
					Step = Step - P.Offset*(Excess/Sq);
					Limited = true;
				}
			}
			if (Limited && Count > 1)
			{
				// The final projection can tighten a previous constraint.
				double Ratio = 1.;
				for (int I=0; I<Count; ++I)
				{
					const FOther& P = Nearby[I];
					const double Closing = P.Offset.Dot(Step);
					if (Closing <= 0.) { continue; }
					const double Sq = P.Offset.Sq();
					Ratio = std::min(Ratio, std::max(0., Sq-(P.Room-4.)*std::sqrt(Sq))/Closing);
				}
				Step = Step*Ratio;
			}
			return Step;
		}
	};

	struct FGait
	{
		double Pace = 0., Side = 0., Wait = 0., Hold = 0., Reverse = 0., Detour = 0.;

		template<class FProbe>
		FPair Step(double Seconds, double Desired, const FLeg& Leg, FPair Previous, const FCrossing& Street, FProbe&& Probe)
		{
			const double Dt = std::clamp(Seconds, 0., .10);
			if (!(Dt > 0. && Desired > 0.) || Leg.Passed()) { return {}; }
			const FPair Aim = Leg.Aim(), Right = Aim.Right();
			const bool Round = Leg.CanRound();
			const double Gap = Round ? std::max(32., Leg.Goal.Size()) : Leg.Goal.Size();
			const double Top = Leg.Stop ? std::min(Desired, std::sqrt(830.*Gap)) : Desired;
			double Speed = Top, Bias = 0.;
			if (Street.Count)
			{
				double Best = 1.e9;
				const auto Try = [&](double Ratio, double Y)
				{
					const double X = std::sqrt(std::max(0., 1.-Y*Y));
					const double F = Ratio*X, S = Ratio*Y;
					const double Loss = 1.-F, Change = Y-Side;
					double Cost = .90*Loss*Loss + .38*S*S + .19*Change*Change + (Y<-.01 ? .021 : 0.);
					const FPair V = (Aim*F + Right*S)*Top;
					if (!Round || Leg.Goal.X >= 75.)
					{
						const double Wide = std::max(0., std::abs(V.Y*.40-Leg.Goal.Y)-52.);
						Cost += .002*Wide*Wide;
					}
					if (Cost >= Best) { return; }
					Cost += Street.Risk(V);
					if (Cost < Best) { Best = Cost; Speed = Top*Ratio; Bias = Y; }
				};
				for (double Y : {0.,.18,-.18,.36,-.36,.52,-.52,.68,-.68,.83,-.83,.94,-.94})
				{
					Try(1.,Y);
					Try(.58,Y);
				}
				Try(.58,1.); Try(.58,-1.); Try(.26,0.); Try(0.,0.);
			}

			// Two people stopped nose to nose. Give the nearer person's
			// shoulder room, with a consistent choice at exact symmetry.
			Wait = Speed < 15. ? Wait+Dt : std::max(0., Wait-Dt*.68);
			if (Wait > .38 && Street.Count)
			{
				const FOther* Nearest = Street.Nearby;
				for (int I=1; I<Street.Count; ++I)
				{
					if (Street.Nearby[I].Offset.Sq() < Nearest->Offset.Sq()) { Nearest = Street.Nearby+I; }
				}
				if (Nearest->Offset.Sq() < 102.*102.)
				{
					Bias = Nearest->Offset.Dot(Right) > 2. ? -1. : 1.;
					Speed = std::min(67., Top);
				}
			}

			// If a shoulder is pinned between a walker and scenery, a
			// short backstep opens a second way around the obstruction.
			Hold = Previous.Sq() < 12.*12. ? Hold + Dt : std::max(0., Hold-Dt*1.5);
			Reverse = std::max(0., Reverse-Dt);
			if (Street.Count && Hold > .58 && Reverse <= 0.)
			{
				Reverse = 1.48;
				Hold = 0.;
				Detour = Leg.Goal.Y > 0. ? .91 : -.91;
			}
			if (Reverse > 0.) { Speed = std::min(73., Top); Bias = Detour; Hold = 0.; Wait = 0.; }

			Pace = std::clamp(Speed, Pace-620.*Dt, Pace+355.*Dt);
			Side = std::clamp(Bias, Side-3.9*Dt, Side+3.9*Dt);
			const double Budget = std::min({18., Gap, std::min(Pace, Desired)*Dt});
			FPair Wish = (Aim*std::sqrt(std::max(0., 1.-Side*Side)) + Right*Side)*Budget;
			if (Reverse > .84) { Wish = FPair{-.77,Detour*.65}.Unit()*Budget; }
			if (Budget > 12.*Seconds && Previous.Sq() > 12.*12.)
			{
				const FPair Last = Previous*Seconds;
				Wish = (Last+(Wish-Last).Limit(Dt*Seconds*465.)).Limit(Budget);
			}
			Wish = Street.Protect(Wish);

			// Probe ahead once. A wall in the next quarter second bends
			// this step toward its tangent, always within the same budget.
			// Every alternative must still pass its own sweep and support.
			FPair Wall;
			const double Bound = std::max(79.*79., Leg.OffRouteSq({}));
			double Open = 0.;
			const auto Clear = [&](FPair Delta, double Extra=0.)
			{
				if (Delta.Sq() <= .0001) { return false; }
				if (Leg.OffRouteSq(Delta) > Bound)
				{
					Wall = {0., Leg.Goal.Y > 0. ? 1. : -1.};
					return false;
				}
				return Probe(Delta, Extra, Wall, Open);
			};
			if (Clear(Wish, std::min({36., Desired*.23, Gap*.53}))) { return Wish; }
			if (Wall.Sq() > .5)
			{
				const FPair Tangent = Wall.Right().Unit();
				double Along = Tangent.Dot(Wish);
				if (Along*Along < .36*Wish.Sq())
				{
					Along = Tangent.Dot(Leg.Goal) > 0. ? .58*Wish.Size() : -.58*Wish.Size();
				}
				const FPair Slide = Street.Protect(Tangent*Along);
				if (Open > 0.)
				{
					const double Free = std::clamp(Open,0.,1.)*.78;
					const FPair Turn = Wish*Free + Slide*(1.-Free);
					if (Clear(Turn)) { return Turn; }
				}
				if (Clear(Slide)) { return Slide; }
			}
			const FPair Back = Street.Protect(Leg.Goal.Limit(Wish.Size()));
			if (Clear(Back)) { return Back; }

			// At a paving joint the centre probe can hit a narrow bevel
			// without a usable wall normal. A straight retry lands on the
			// same bevel every tick. Place a short oblique step on the
			// adjacent slab. Do not change contact, clearance or speed limits.
			if (Wall.Sq() < .5 && Wish.Sq() > .01)
			{
				const double Sign = Leg.Goal.Y < 0. ? -1. : 1.;
				for (double Sideward : {.8, -.8, 1., -1.})
				{
					const FPair Across = (Aim*(std::abs(Sideward)<1. ? .6 : 0.)
						+ Right*(Sign*Sideward))*Wish.Size();
					const FPair Supported = Street.Protect(Across);
					if (Clear(Supported)) { return Supported; }
				}
			}
			return {};
		}
	};
}
