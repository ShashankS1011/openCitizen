#pragma once

#include "CoreMinimal.h"
#include "SpaceCarry.h"

/** What somebody is doing with their hands, for their body to show: set by FSpaceDailyLife, read by the pose. */
struct FSpaceDailyPose
{
	SpaceDaily::FShown Shown;
	/** The middle of the job in the world: X ahead, Y to the right, Z up. */
	FTransform Work = FTransform::Identity;
	bool bWork = false;
	/** Sitting down or getting up: the hands go with the body, and nothing is said with them. */
	bool bUpOrDown = false;
	/** Their hands have something to do, or are about to: no gesture of a whole body goes over it when they say a word. */
	bool bBusy = false;
	/** On their feet, and leaning on nothing. */
	bool bUpright = false;
	/** On one knee: how high above the soles the top of the thing on the ground is. Below 0: not measured. */
	double GroundTop = -1.;
	SpaceDaily::FVec Places[3];
	/** A load they lift, carry or set down: then Work is where it stands, X the way they face to it. */
	SpaceCarry::FWant Carry;
	/** That load, while it is in their hands: a part of their body mesh. */
	TWeakObjectPtr<class USceneComponent> LoadPart;
	/** A plain body in a seat is only lowered into it. How far its floor is below its hips, or 0. */
	double SeatHeightCm = 0.;

	// Back from the pose, for the tests: how far each hand came short, and how far each wrist is bent.
	mutable float Short[2] = {0.f, 0.f}, Bent[2] = {0.f, 0.f};
	mutable float SackBent = 0.f; // how far a sack hangs over
	mutable uint64 LoadFrame = 0; // when a pose last put the load in the hands
};
