#pragma once

#include "CoreMinimal.h"
#include "SpaceFightFeet.h"

class ASpaceNpc;

/**
 * Residents who set off, turn right about, round a corner or stop the way somebody did it in front of the cameras (SpaceBodyStride.h).
 * While such a take plays it is the one that says where they go next: FollowRoute hands over, Advance still sweeps every step, and the
 * route takes over again where it leaves off. Whatever else moves them in the meantime ends it. (-PriorStrideClips: the turned body and the played-on walk.)
 */
struct FSpaceBodySteps
{
	static bool On();
	/** The next step of what is playing; false where nothing is, and the route is walked as ever. */
	static bool Goes(ASpaceNpc& Who, double Dt);
	/** Whether something fits what the route wants now: Dir to the next point of it, Left cm away. Takes the first step of it. */
	static bool Begins(ASpaceNpc& Who, double Speed, const FVector& Dir, double Left, double Dt);
	/** Whether somebody in the street sets off by the route: from a stand, with nobody close before them, they turn first and start the way it was
	 *  filmed. The pavement (WalkPavement) takes over at the pace they have by then. (-PriorStreetStart: it has them from the first step.) */
	static bool SetsOff(const ASpaceNpc& Who);
	/** Somebody who stands turns to look that way, with their feet. True while they do. */
	static bool Turns(ASpaceNpc& Who, const FVector& Look, double Dt);
	/** Whether where they face is the take's business this frame. */
	static bool Owns(const ASpaceNpc& Who);
	/** With the tape on: what keeps somebody back who is told to go and hardly gets on. Pushed: how far the others moved them this frame, cm. */
	static void Held(ASpaceNpc& Who, double Speed, const FVector& Pushed, double Dt);

private:
	SpaceBody::FStride Stride;
	SpaceBody::FStance Stance;
	SpaceFight::FFeet Feet;         // where a foot that stands stays, while the take is bent to fit
	FVector Foot[2] = {FVector::ZeroVector, FVector::ZeroVector};
	uint64 Seen = 0, Moved = 0;
	double Clock = 0.;              // when it last moved them
	double Again = 0.;              // not before then: something was in the way
	FVector Stood = FVector::ZeroVector;   // and where to
	FVector Pace = FVector::ZeroVector;
	FVector From = FVector::ZeroVector, Shoved = FVector::ZeroVector; // (Held: over the last second)
	double Watched = 0., Told = 0., Halted = 0., Quiet = 0.;

	static bool Can(const ASpaceNpc& Who);
	static FSpaceBodySteps& Of(ASpaceNpc& Who);
	void Look(const ASpaceNpc& Who, double Dt);
	void Leave(ASpaceNpc& Who, const FVector& Last);
};
