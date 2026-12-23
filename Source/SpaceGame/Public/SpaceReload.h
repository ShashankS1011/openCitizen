#pragma once

#include "CoreMinimal.h"

/** Where the support hand goes in a magazine change and what it is holding.
 * One timeline serves the player, their own view and every armed resident.
 *
 * Weapon points are centimetres in the weapon's own axes (+X muzzle, +Y its right, +Z up, origin at the grip,
 * as built by Tools/blender/make_weapons.py). Belt points are centimetres from the pelvis in body axes
 * (+X the body's left, +Y ahead, +Z up). */
namespace SpaceReload
{
	/** Fractions of the whole change. */
	struct FBeats
	{
		double Out;    // the old magazine leaves the well
		double Swap;   // the hand is in the pouch
		double Seat;   // the fresh one clicks home
	};

	inline FBeats Beats(bool bPistol) { return bPistol ? FBeats{.13, .42, .76} : FBeats{.21, .52, .77}; }

	/** In the hand between these: a rifle's old magazine is kept, a sidearm's falls free. */
	inline bool InHand(bool bPistol, double At)
	{
		const FBeats B = Beats(bPistol);
		if (At >= B.Seat || At < B.Out) { return false; }
		return bPistol ? At > B.Swap : FMath::Abs(At-B.Swap) > .012;
	}
	inline bool WellEmpty(bool bPistol, double At) { const FBeats B = Beats(bPistol); return At >= B.Out && At < B.Seat; }

	/** The wrist for a palm at a point, with the fingers and the face of the palm along two directions. */
	inline FTransform Wrist(const FVector& Palm, const FVector& Fingers, const FVector& Face)
	{
		// hand_l runs +X to the fingers and -Y out of the palm.
		const FQuat Turn = FRotationMatrix::MakeFromYX(-Face, Fingers).ToQuat();
		return FTransform(Turn, Palm - Turn.RotateVector(FVector(7.521, -2.529, 0.)));
	}

	/** Down the well. */
	inline FVector Drop(bool bPistol) { return (bPistol ? FVector(-.287, 0., -.958) : FVector(.139, 0., -.990)); }

	/** The hand on a magazine that is home in the weapon. */
	inline FTransform Hold(bool bPistol)
	{
		if (bPistol) { return Wrist(FVector(-1.4, -.6, -4.5), FVector(.68, .71, -.2), -Drop(true)); }
		// Palm on the near front corner, fingers round the front and a little up: the wrist stays within 20 degrees of straight.
		return Wrist(FVector(15.7, -1.4, -3.4), FVector(.664, .664, .342), FVector(-.707, .707, 0.));
	}

	/** The magazine as the hand carries it, in the space of hand_l. Its mesh shares the weapon's origin. */
	inline FTransform MagazineInHand(bool bPistol) { return Hold(bPistol).Inverse(); }

	struct FReach
	{
		FTransform Hand = FTransform::Identity;   // wrist, body axes
		double Weight = 0.;
		double Close = 0.;                        // fingers, 0 open to 1 shut
		FVector Elbow = FVector(.32, -.45, -.84); // where the elbow swings, body axes
	};

	/** @param Weapon the weapon in body axes, Support the wrist on its forward grip in body axes, Belt the pelvis point. */
	inline FReach Reach(bool bPistol, double At, const FTransform& Weapon, const FTransform& Support, const FVector& Belt)
	{
		struct FKey { double At; FTransform Hand; bool bStop; double Close; double Belt = 0.; };
		const FTransform Home = Hold(bPistol);
		const auto OnGun = [&](double DownCm, double LeftCm)
		{
			FTransform Out = Home;
			Out.AddToTranslation(Drop(bPistol)*DownCm + FVector(0., -LeftCm, 0.));
			return Out*Weapon;
		};
		// The pouch lies flat on the left of the belt and opens outward, so the hand comes to it without turning over.
		const auto AtBelt = [&](double OutCm)
		{
			const FVector In(-.863, .498, .087);
			const FVector Across = FVector(-.94, -.342, 0.);
			const FVector Face = bPistol ? In : (Across - In*FVector::DotProduct(Across, In)).GetSafeNormal();
			const FVector Fingers = bPistol ? FVector(.20, .50, -.84) : In*.342 + FVector::CrossProduct(Face, In)*.94;
			return Wrist(Belt + FVector(21., 6., 2.) - In*OutCm, Fingers, Face);
		};
		const FTransform Catch = Wrist(FVector(8.2, -3.1, 6.4), FVector(.5, 0., .87), FVector(0., 1., 0.))*Weapon;
		const FBeats B = Beats(bPistol);
		TArray<FKey, TInlineAllocator<10>> Keys;
		Keys.Add({0., Support, true, .7});
		if (!bPistol)
		{
			Keys.Add({.14, OnGun(0., 0.), true, .8});
			Keys.Add({B.Out, OnGun(0., 0.), true, 1.});
			Keys.Add({.31, OnGun(13., 2.5), false, 1.});
		}
		Keys.Add({B.Swap-.08, AtBelt(9.), false, bPistol ? .3 : 1., .8});
		Keys.Add({B.Swap, AtBelt(0.), true, .9, 1.});
		Keys.Add({B.Swap+.08, AtBelt(9.), false, 1., .8});
		Keys.Add({B.Seat-.075, OnGun(9., .8), false, 1.});
		Keys.Add({B.Seat, OnGun(0., 0.), true, 1.});
		if (!bPistol) { Keys.Add({.865, Catch, true, .35}); }
		else { Keys.Add({.80, OnGun(0., 0.), true, .5}); }
		Keys.Add({.985, Support, true, .7});

		int32 I = 0;
		while (I < Keys.Num()-2 && At > Keys[I+1].At) { ++I; }
		const FKey& A = Keys[I];
		const FKey& C = Keys[I+1];
		const double Span = C.At-A.At;
		const double T = FMath::Clamp((At-A.At)/Span, 0., 1.);
		// Through the middle of a reach the hand keeps moving. It only stops where it touches something.
		const auto Slope = [&](int32 K)
		{
			return Keys[K].bStop || K == 0 || K == Keys.Num()-1 ? FVector::ZeroVector
				: (Keys[K+1].Hand.GetLocation()-Keys[K-1].Hand.GetLocation())/(Keys[K+1].At-Keys[K-1].At);
		};
		const double Ease = T*T*(3.-2.*T);
		FReach Out;
		Out.Hand.SetLocation(FMath::CubicInterp(A.Hand.GetLocation(), Slope(I)*Span, C.Hand.GetLocation(), Slope(I+1)*Span, T));
		Out.Hand.SetRotation(FQuat::Slerp(A.Hand.GetRotation(), C.Hand.GetRotation(), Ease).GetNormalized());
		Out.Close = FMath::Lerp(A.Close, C.Close, Ease);
		Out.Elbow = FMath::Lerp(Out.Elbow, FVector(.905, -.30, -.30), FMath::Lerp(A.Belt, C.Belt, Ease)).GetSafeNormal();
		Out.Weight = FMath::SmoothStep(0., .09, At)*(1.-FMath::SmoothStep(.955, 1., At));
		return Out;
	}
}
