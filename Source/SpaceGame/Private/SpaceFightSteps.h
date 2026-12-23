#pragma once

#include "CoreMinimal.h"
#include "SpaceFightFeet.h"

class UAnimSequence;
class USpaceAnimInstance;

/** What the takes have to know about whoever does them. */
struct FSpaceFightWho { USpaceAnimInstance* Pose = nullptr; FVector Up = FVector::UpVector, At = FVector::ZeroVector; double Size = 1., Stress = 0.; bool bPistol = false; };

/**
 * Somebody with a weapon in hand moves the way it was filmed. Turning to somebody: the eyes first, then hips and feet in two or three steps, and the
 * weapon comes up at the end of it. Setting off: the first strides of a run, turning into it if need be, or of a walk to any side with the weapon on
 * them. The same takes, chooser and playback as for people in the street (SpaceBodySteps.h), here with the rifle's and the pistol's own clips, and
 * with the feet kept where they stand when a take is bent to fit. (-PriorFightSteps: turned by a curve; -PriorFightStarts: slid into the run.)
 */
struct FSpaceFightSteps
{
	using FWho = FSpaceFightWho;

	static bool On();
	/** Turns Facing toward Look for this frame. True while a take has them. */
	bool Turns(FVector& Facing, const FVector& Look, const FWho& Who, double Dt);
	/** From a stand: the first strides toward Way, facing Faces by the end of them, on to that pace (cm/s). True if there is a take for it. */
	bool SetsOff(const FVector& Facing, const FVector& Way, const FVector& Faces, double Pace, const FWho& Who);
	/** Down behind something or on a knee: whoever goes from there goes bent low, and gets up in the run. And whoever comes to something low comes to it bent, and down onto
	 * the knee in the last two steps. (-PriorFightLow: they rose on the spot, went, and dropped onto their heels at the end of it.) */
	static bool Low();
	bool IsDown() const { return HipsCm < 66.; }
	/** The next step of that: how far it goes, in the world. False when it is over, or no longer what they want. */
	bool Goes(FVector& Facing, const FVector& Way, const FVector& Faces, const FWho& Who, double Dt, FVector& Out);

	/** Carried along at that speed (cm/s) toward To, and to come to a stand there facing Faces: running up to a place, or driven back by a hit. */
	bool Stops(const FVector& Facing, const FVector& To, const FVector& Faces, double Speed, const FWho& Who, double Most = 13., bool bDown = false);
	/** Nothing to do but stand there with the weapon: now and then the weight goes over, they look about, take another grip. Each frame; true while it has them. */
	bool Rests(const FVector& Facing, const FWho& Who, double Dt, uint32 Taste);
	/** Hit so that they go down: the moment on their feet before the knees give, filmed. ToFoe: where it came from. Played by Goes; what comes after it is the fall. */
	bool Buckles(const FVector& Facing, const FVector& ToFoe, const FWho& Who, uint32 Which);
	/** At arm's length: the weapon swung into them, as it was filmed. Played by Goes; when it lands is for whoever asked to see. */
	bool Strikes(const FWho& Who);
	/** (Somebody is near enough that it may come to that: have it loaded.) */
	static bool StrikeReady(bool bPistol);
	/** Where their feet are and how they move, for that. Each frame, beforehand. */
	void Look(const FWho& Who, double Dt);

	/** At a slow walk with the weapon up (Went: how they really go, cm/s): the legs of an ordinary walk. All the rifle's own walks go at 2.8 m/s, and played at under half of that they waded. */
	void Walks(const FVector& Facing, const FVector& Went, const FWho& Who, double Dt);

	bool Playing() const { return Stride.On() && Moved && GFrameCounter-Moved <= 1; }
	/** Where they face is the take's business this frame. */
	bool Owns() const { return Moved == GFrameCounter; }
	bool Going() const { return Playing() && !bTurn; }
	bool Stopping() const { return Stride.On() && bStop; }
	/** Still coming round: not the moment for a shot. */
	bool ComesRound() const { return Playing() && FMath::Abs(Left) > .12; }
	void Drop() { Stride.Drop(); }

private:
	SpaceBody::FStride Stride;
	SpaceFight::FFeet Feet;
	const struct FSpaceFightTakes* From = nullptr;
	bool bWithPistol = false, bTurn = true, bStop = false;
	SpaceBody::FStance Stance;
	FVector Ankle[2] = {FVector::ZeroVector, FVector::ZeroVector};
	double HipsCm = 90.;           // how high the hips are, as drawn
	bool bStays = false;           // they face as they do until this is over: they go another way than they can turn to in it
	bool bFollowed = false;        // (and how fast the feet go is known)
	int32 Walk = -1;               // which walk, how far into it, and when that was
	double WalkTime = 0.;
	uint64 Walked = 0;
	uint64 Seen = 0;
	uint64 Moved = 0;
	double Left = 0.;              // still to turn, by the take, rad to their right
	double Aside = 0.;             // which way they go in the end, seen from where they face then
	bool bRest = false;            // (at ease: the weapon is held as in the clip, and not on anybody)
	double RestIn = 3.;            // until the next of those, s
	uint32 RestLast = 0;
	double Pause = 0.;             // not again before then, s
	FVector Stood = FVector::ZeroVector;

	void Ready(const FWho& Who);
	/** Plays Dt of it: how far and how far round, in their own directions. Bent: how much further round this once. */
	SpaceBody::FSpot Play(const FWho& Who, double Bent, double Dt);
	void Tell(const FWho& Who, double Off) const;
};
