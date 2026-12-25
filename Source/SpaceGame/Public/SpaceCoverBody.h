#pragma once

#include "CoreMinimal.h"

/**
 * How somebody holds themselves behind something, as the animation is told it. The mind says where the place is and how far they are
 * out of it; the feet are kept here, each where it was set down until it takes a step of its own.
 */
namespace SpaceCoverBody
{
	struct FFoot
	{
		FVector AtCm = FVector::ZeroVector;   // under the ankle, on the floor
		FVector Toe = FVector::ForwardVector; // level
		double Heel = 0.;                     // radians the heel is up, the foot turned about its ball
		double Lift = 0.;                     // cm clear of the floor, in a step
	};

	struct FPose
	{
		float Weight = 0.f;                   // how much of the body is held this way
		bool bLow = false, bOver = false;     // kneeling; and shooting over the top, not round the end
		double Side = 1.;                     // the end is to the right (1) or left (-1) of somebody facing the wall
		FVector WallCm = FVector::ZeroVector, EdgeCm = FVector::ZeroVector;
		FVector Normal = FVector::ForwardVector, Along = FVector::RightVector, Up = FVector::UpVector;
		double TopCm = 0.;
		double Out = 0.;                      // 0 behind it .. 1 out to shoot
		double Blind = 0.;                    // the weapon put over or round it, with the head kept in
		double Down = 0.;                     // behind something tall: 0 the muzzle up by the shoulder .. 1 down before the thigh
		double Duck = 0.;                     // pressed down smaller than the place asks
		double Bow = 0.;                      // how much further forward this one leans into it when out, radians
		double MuzzleCm = 48.;                // the weapon's own length ahead of the hand that holds it
		FVector Aim = FVector::ForwardVector; // where the shots are to go
		FVector Gaze = FVector::ForwardVector;
		FFoot Feet[2];                        // left, right
		uint64 LiveFrame = 0;                 // when the fight last had a say
		bool bWall = true;                    // false: down on a knee in the open
		bool bRound() const { return bWall; }
	};

	/** Where the feet of a stance belong, from the middle of the body: forward, to their own right, and which way the toes point. */
	struct FPlace { double Ahead, Right, Toes, Heel; };
	using FStance = TStaticArray<FPlace, 2>;
	/** Way, behind something low: 0 the left foot ahead and the right knee down, 1 the other way about, 2 down on the balls of both feet. */
	FStance Stance(bool bLow, bool bOut, double Side, double HipCm, int32 Way = 0);
	bool LowAside();         // behind something low they kneel along it, a shoulder to it (-PriorLowAside)
	bool PriorBlindRifle();  // a rifle held out blind round a corner at the end of one arm, as before

	struct FFeet
	{
		FFoot Foot[2];
		bool bSet = false;
		double Round = 0.; // which way the body is turning, and how far it still has to, radians: a foot goes round the same way

		void Set(const FFoot& Left, const FFoot& Right) { Foot[0] = Left; Foot[1] = Right; bSet = true; Going[0] = Going[1] = -1.; }
		/** Steps toward a stance about a point, a foot at a time. True while either is off the floor. */
		bool Advance(double Dt, const FStance& Want, const FVector& AtCm, const FVector& Facing, const FVector& Up, TFunctionRef<bool(const FVector&, FVector&)> Floor, const FVector& HipsFace = FVector::ZeroVector);
		void Clear() { *this = FFeet(); }

	private:
		double Long[2] = {.27, .27}; // how long the step under way takes, s
		double Going[2] = {-1., -1.};         // seconds into its step; below zero when it is down
		FFoot From[2], To[2];
	};
}
