#pragma once

#include "CoreMinimal.h"

/**
 * What a fight does to a body, over and above whatever it is doing: being hit in one place from one side, the kick of a weapon, a leg
 * that will not take the weight, a hand held to a wound or thrown out to point, breath that will not come. Whoever moves the person fills
 * in an FPose each frame, in the world; SpaceFightPose.inl gives the body its answer to it.
 */
namespace SpaceFightBody
{
	enum class EPart : uint8 { Head, Chest, Belly, ArmL, ArmR, LegL, LegR };

	/** What the left hand is about while the right one keeps the weapon. */
	enum class EHand : uint8
	{
		None,
		Wound,  // held to where they are hurt
		Signal, // out flat toward somewhere: there, that way
		Beckon, // up, and over: come on
		Throw,  // back past the ear and over
		Press,  // on a point of the world: a wound that is not theirs, a collar, a wall
	};

	struct FPose
	{
		bool bOn = false;
		uint64 LiveFrame = 0;

		// A round has struck. Counted, so that the body knows a new one. Way is where it was going.
		int32 Hits = 0;
		EPart Part = EPart::Chest;
		FVector Way = FVector::ForwardVector;
		double Hard = 0.; // 0 a graze .. 1 enough to put them down
		int32 Blows = 0;  // struck with a weapon at arm's length, counted as well: BlowWay is where that was going
		FVector BlowWay = FVector::ForwardVector;

		// The weapon has gone off.
		int32 Shots = 0;
		double Kick = 0.; // 1 for a rifle

		double Limp[2] = {0., 0.}; // left, right: how little weight that leg takes

		EHand Hand = EHand::None;
		EPart Wound = EPart::Belly;
		double HandWeight = 0.; // eased already
		double HandFor = 0.;    // seconds since it began
		FVector HandCm = FVector::ZeroVector, HandWay = FVector::ForwardVector;
		bool bBoth = false;     // the other hand beside it, the weapon being on the back
		int32 Haul = 0;         // hauling somebody by a filmed clip: 1 taking hold, 2 on the way
		double HaulAt = 0.;     // and where in it, s
		int32 Throws = 0;       // throwing by a filmed clip, FSpaceFightThrow::EKind
		double ThrowAt = 0., ThrowLeft = 0.; // where in it, and until it is over, s
		FVector OtherCm = FVector::ZeroVector; // (where that one goes, if not there: each hand round a wrist)

		double Slide = 0.; // down on one thigh, carried on by their own way, 0 to 1
		FVector SlideWay = FVector::ForwardVector;
		double SlideRoom = 200.; // and how far it is to what they are sliding up to, cm
		double Prone = 0.; // how far down flat they are, 0 on their feet to 1
		double ProneUp = 0.; // getting up from there, how far the free hand has the ground to push from
		double OverLegs = 0.; // the legs alone: they stay with it until the foot set down last has been walked over
		double Over = 0., OverAt = 0.; // going over something low, 0 to 1, and how far through it they are
		double OverGone = 0., OverFront = 0., OverBack = 0., OverLong = 0., OverTop = 0.; // cm from where they began: themselves, its near and far edge, where they come down; and how high it is
		FVector OverWay = FVector::ForwardVector;
		double Low = 0.;   // the weapon let down in the one hand, 0 to 1
		double Up = 0.;    // a long one brought up close before the chest, on the run past something, 0 to 1
		double Spent = 0.; // out of breath
		double Shaken = 0.; // how near the shots have been
	};

	/** Something that is knocked and swings back: a turn or a place, on a spring. */
	struct FSway
	{
		FVector Off = FVector::ZeroVector, Speed = FVector::ZeroVector;
		void Step(const double Stiff, const double Damp, const double Dt)
		{
			const int32 N = FMath::Clamp(FMath::CeilToInt32(Dt*240.), 1, 24);
			const double Part = Dt/N;
			for (int32 I = 0; I < N; ++I) { Speed += (Off*(-Stiff*Stiff)-Speed*(2.*Damp*Stiff))*Part; Off += Speed*Part; }
		}
		void Rest() { Off = Speed = FVector::ZeroVector; }
	};
}
