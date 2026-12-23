#pragma once

#include "SpaceBodyStride.h"

// Feet under a captured take that is bent to fit. A turn of 90 degrees that has to be one of 120, or a stop that has to end 20 cm further on, is
// the same take with the body going somewhat further than it was filmed: a foot that stands would be dragged along by that. So a standing foot stays
// where it is in the world, whatever the body does over it, and the difference is made up while it is in the air, for as long as it stands again
// after that. (What is called foot locking and stride warping.) cm and radians in the clip's own size and space, as in SpaceBodyStride.h. No engine types.
namespace SpaceFight
{
	using SpaceBody::FSpot; using SpaceBody::FStride; using SpaceBody::FStrideTake;

	/** When each foot is off the ground, by how fast it goes over it. */
	struct FSwings
	{
		struct FOne { double Lift = 0., Land = 0.; };
		std::vector<FOne> Foot[2];

		static FSpot Ankle(const FStrideTake& T, size_t I, int S) { return SpaceBody::Put(T.Root[I], {T.Feet[I].Foot[S][0], T.Feet[I].Foot[S][1], 0.}); }
		static FSwings Of(const FStrideTake& T)
		{
			FSwings Out;
			const size_t N = std::min(T.Root.size(), T.Feet.size());
			for (int S = 0; S < 2 && N > 3; ++S)
			{
				bool bUp = false; size_t From = 0; double Far = 0.;
				for (size_t I = 0; I < N; ++I)
				{
					const size_t A = I ? I-1 : 0, B = std::min(I+1, N-1);
					const FSpot P = Ankle(T, A, S), Q = Ankle(T, B, S);
					const double Pace = std::hypot(Q.X-P.X, Q.Y-P.Y)*FStrideTake::Rate/std::max(1., double(B-A));
					if (!bUp && Pace > 24.) { bUp = true; From = A; Far = 0.; }
					if (bUp) { const FSpot L = Ankle(T, From, S), Is = Ankle(T, I, S); Far = std::max(Far, std::hypot(Is.X-L.X, Is.Y-L.Y)); }
					if (bUp && (Pace < 18. || I+1 == N))
					{
						bUp = false;
						// (A heel that lifts, or an ankle that sways over a standing foot, is no step.)
						if (Far > 3. && I-From > 2) { Out.Foot[S].push_back({double(From)/FStrideTake::Rate, double(I)/FStrideTake::Rate}); }
					}
				}
			}
			return Out;
		}
		const FOne* At(int S, double T) const { for (const FOne& Each : Foot[S]) { if (T >= Each.Lift-1.e-9 && T < Each.Land-1.e-9) { return &Each; } } return nullptr; }
		double NextLift(int S, double T, double End) const { for (const FOne& Each : Foot[S]) { if (Each.Lift > T-1.e-9) { return std::min(Each.Lift, End); } } return End; }
	};

	class FFeet
	{
	public:
		FSpot Off[2];                 // from where the clip has the ankle: aside, ahead, and round
		void Begin() { *this = {}; }

		/** One step of the take: as it was, as it is now, and how far it took the body. */
		void Step(const FStride& Was, const FStride& Is, const FSpot& D, const FSwings& Swings)
		{
			if (!Is.Take) { return; }
			const FStrideTake& T = *Is.Take;
			for (int S = 0; S < 2; ++S)
			{
				if (const FSwings::FOne* Air = Swings.At(S, Is.Time))
				{
					if (!bAir[S]) { bAir[S] = true; Lift[S] = Was.Time; Before[S] = Off[S]; After[S] = Lands(Is, S, *Air, Swings); }
					const double U = std::clamp((Is.Time-Lift[S])/std::max(.02, Air->Land-Lift[S]), 0., 1.), A = U*U*(3.-2.*U);
					Off[S] = {Before[S].X+(After[S].X-Before[S].X)*A, Before[S].Y+(After[S].Y-Before[S].Y)*A, Before[S].Turn+(After[S].Turn-Before[S].Turn)*A};
					continue;
				}
				if (bAir[S]) { bAir[S] = false; Off[S] = After[S]; }
				const FSpot C = SpaceBody::Seen(T.At(Was.Time), T.At(Is.Time)), A = Foot(T, S, Was.Time), B = Foot(T, S, Is.Time), Rolls = SpaceBody::Put(C, B);
				// (Whatever a standing foot does in the clip, rolling over its toes and turning on them, it does here as well.)
				const FSpot Stands = SpaceBody::Seen({D.X/Is.Size, D.Y/Is.Size, D.Turn}, {Rolls.X+Off[S].X, Rolls.Y+Off[S].Y, 0.});
				Off[S] = Held({Stands.X-B.X, Stands.Y-B.Y, Off[S].Turn+C.Turn-D.Turn}, A);
			}
		}

	private:
		bool bAir[2] = {false, false};
		double Lift[2] = {0., 0.};
		FSpot Before[2], After[2];

		static FSpot Foot(const FStrideTake& T, int S, double Time)
		{
			const double F = std::clamp(Time*FStrideTake::Rate, 0., double(T.Feet.size()-1)); const size_t I = std::min(size_t(F), T.Feet.size()-2); const double A = F-double(I);
			const auto& P = T.Feet[I].Foot[S]; const auto& Q = T.Feet[I+1].Foot[S];
			return {P[0]+(Q[0]-P[0])*A, P[1]+(Q[1]-P[1])*A, 0.};
		}
		/** No further from the clip than a leg can go without looking wrung. */
		static FSpot Held(FSpot O, const FSpot&)
		{
			const double Far = std::hypot(O.X, O.Y);
			if (Far > 34.) { O.X *= 34./Far; O.Y *= 34./Far; }
			O.Turn = std::clamp(O.Turn, -1.05, 1.05);
			return O;
		}
		/** Where a foot has to come down, so that it is right again by the time it next leaves the ground, or at the end. */
		static FSpot Lands(FStride Is, int S, const FSwings::FOne& Air, const FSwings& Swings)
		{
			const FStrideTake& T = *Is.Take;
			struct FBit { double From, To; FSpot D; };
			std::vector<FBit> Way;
			// (On the way somewhere, right in the middle of the step: before that it is ahead of the clip's, after it behind, and neither by much.)
			const bool bWay = T.Kind != SpaceBody::EStride::Turn && T.Kind != SpaceBody::EStride::Stop;
			const double Lift = Swings.NextLift(S, Air.Land, T.Ends), Until = bWay ? .5*(Air.Land+Lift) : Lift;
			for (int I = 0; I < 240 && Is.Time < Until-1.e-6 && !Is.Done(); ++I) { const double A = Is.Time; const FSpot D = Is.Step(1./60.); if (Is.Time > Air.Land) { Way.push_back({A, Is.Time, D}); } }
			FSpot O;
			for (size_t I = Way.size(); I-- > 0;)
			{
				const FBit& W = Way[I];
				const FSpot C = SpaceBody::Seen(T.At(W.From), T.At(W.To)), B = Foot(T, S, W.To), Rolls = SpaceBody::Put(C, B);
				const FSpot Was = SpaceBody::Put({W.D.X/Is.Size, W.D.Y/Is.Size, W.D.Turn}, {B.X+O.X, B.Y+O.Y, 0.});
				O = {Was.X-Rolls.X, Was.Y-Rolls.Y, O.Turn-C.Turn+W.D.Turn};
			}
			return Held(O, O);
		}
	};
}
