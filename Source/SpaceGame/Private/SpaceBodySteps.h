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
	static void Before(); // what costs a moment the first time, while nobody looks yet
	/** The next step of what is playing; false where nothing is, and the route is walked as ever. */
	static bool Goes(ASpaceNpc& Who, double Dt);
	/** Whether something fits what the route wants now: Dir to the next point of it, Left cm away. Takes the first step of it. */
	static bool Begins(ASpaceNpc& Who, double Speed, const FVector& Dir, double Left, double Dt);
	/** Whether somebody in the street sets off by the route: from a stand, with nobody close before them, they turn first and start the way it was
	 *  filmed. The pavement (WalkPavement) takes over at the pace they have by then. (-PriorStreetStart: it has them from the first step.) */
	static bool SetsOff(const ASpaceNpc& Who);
	/** Somebody who stands turns to look that way, with their feet. True while they do. */
	static bool Turns(ASpaceNpc& Who, const FVector& Look, double Dt);
	/** The last step of a walk is still under way: whatever they want to look at now, the feet come first and the body after. The eyes need not wait. A captured
	 *  turn waited for that already; a word from somebody, or a look the other way, turned the body all the same, and the gait laid a turn over half a stride:
	 *  seven of 113 such turns went round in a squat, and three of 88 from a stand. (-StepThenTurn, until a film has shown it better.) */
	static bool Lands(ASpaceNpc& Who, double Speed, const FVector& Look, double Dt);
	/** Round a corner of their way in an arc (SpaceBodyCorner.h): how far before its point that begins, cm; 0 where they go up to it and turn there. */
	static double Early(ASpaceNpc& Who, double Speed);
	/** The way they go now, for one to the next point: no further round than a walker comes in this step, and a little slower. (-PriorCornerArc: all at once.) */
	static void Rounds(ASpaceNpc& Who, FVector& Dir, double Far, double& Speed, double Dt);
	/** The pace for a step or two to a place near by, To cm away on the ground, and where they look on the way (SpaceBodyShort.h; -PriorShortStep: Then, at once). */
	static double Short(const ASpaceNpc& Who, const FVector& To, double Then, double Dt, FVector& Look, const FVector& There);
	/** One step out of the way or to their place among others, by somebody who goes on standing: their hands and eyes stay with what they were at, one foot goes out,
	 *  the weight goes over and the other closes up (SpaceBodyPlant.h, Ahead). The walk's own loops, cut to half a metre, went there at 105 cm/s on two bent knees.
	 *  To: where, from where they are, on the ground. (-CalmRoom, until a film has shown it better.) */
	enum class EAside : uint8 { None, Goes, There };
	/** The same as it was filmed (CMU, MH_Step_*): one or two ordinary steps out of a stand and into it again, upright, to any side, and round to where they want to
	 *  look by the end of it. The computed one shuffled there on two bent knees. (-CapturedSteps, until a film has shown it better.) */
	static EAside Captured(ASpaceNpc& Who, const FVector& To, const FVector& Look, double& Speed, double Dt);
	static EAside Over(ASpaceNpc& Who, const FVector& To, double& Speed, double Dt);
	/** In the middle of a captured step, which they finish before they step aside for somebody who is not yet close. (-PriorPushedTake) */
	static bool Commits(const ASpaceNpc& Who);
	/** Whether where they face is the take's business this frame. */
	static bool Owns(const ASpaceNpc& Who);
	/** With the tape on: what keeps somebody back who is told to go and hardly gets on. Pushed: how far the others moved them this frame, cm. */
	static void Held(ASpaceNpc& Who, double Speed, const FVector& Pushed, double Dt);

	/** How fast the captured step goes that they are in, cm/s over the ground. Nought while none moves them: who waits for the end of a stop was told the pace of a step long over. */
	FVector Going() const { return Moved == GFrameCounter ? Pace : FVector::ZeroVector; }

private:
	SpaceBody::FStride Stride;
	SpaceBody::FStance Stance;
	FVector Foot[2] = {FVector::ZeroVector, FVector::ZeroVector};
	uint64 Seen = 0, Moved = 0;
	double Clock = 0.;              // when it last moved them
	double Again = 0.;              // not before then: something was in the way
	double OverClock = -9., OverPace = 0.; // (Over)
	double Lands_ = 0.;             // for how long the end of a walk has held a turn back
	double RoundBy = 0., RoundAt = -9.; // the last turn on the spot: how far, to the right positive, and when it began
	FVector Stood = FVector::ZeroVector;   // and where to
	FVector Pace = FVector::ZeroVector;
	FVector From = FVector::ZeroVector, Shoved = FVector::ZeroVector; // (Held: over the last second)
	FVector Arc = FVector::ZeroVector; uint64 ArcFrame = 0; // the way they went last
	double Watched = 0., Told = 0., Halted = 0., Quiet = 0.;

	static bool Can(const ASpaceNpc& Who);
	static bool Curves(const ASpaceNpc& Who);
	static FSpaceBodySteps& Of(ASpaceNpc& Who);
	void Look(const ASpaceNpc& Who, double Dt);
	void Leave(ASpaceNpc& Who, const FVector& Last);
};
