#pragma once

#include "CoreMinimal.h"
#include "SpaceCoverBody.h"
#include "SpaceCoverGround.h"
#include "SpaceFightSteps.h"

class ASpaceNpc;

/** One person's fight from behind things: what sort of fighter they are, where they are about it, and how hard pressed. */
struct FSpaceCoverMind
{
	enum class EPhase : uint8 { Open, Dash, Hold, Out, Blind };

	// Who they are. Drawn once from the person, so the same one always fights alike.
	bool bKnown = false;
	double Bold = .5;      // how near they like it, and how readily they leave a good wall
	double Nerve = .6;     // how much fire they take before they stay down
	double Patience = .5;  // how long between looks, and how carefully each shot is taken
	double BackTurn = .3;  // how far they turn their back to a wall they stand behind, radians
	int32 Hand = 1;        // the way they would rather go round
	void Know(uint32 Seed, int32 Skill);

	EPhase Phase = EPhase::Open;
	double PhaseFor = 0.;
	SpaceCoverGround::FSpot Spot;
	bool bSpot = false;
	bool bOver = false;    // this time over the top, not round the end
	FVector GoalCm = FVector::ZeroVector;
	TArray<FVector> Legs;  // what is left of the way there
	double Speed = 0.;
	double StuckFor = 0., AwryFor = 0.;
	double Wait = 0.;      // until they next look out
	double PlanIn = 0.;    // until they next think of being somewhere else
	double CheckIn = 0.;
	double Stress = 0.;    // 0 at ease .. 1 pinned
	double Flinch = 0.;    // a round just went by
	double Out = 0., Blind = 0., Weight = 0.;
	bool bKnee = false;    // the weight is a knee in the open, with no wall to it
	int32 Bursts = 0;      // left to fire this time out
	double BlockedFor = 0.; // out, with something in the way of the shot
	bool bTight = false;   // out, and the weapon or the arm under it no longer has the room
	double NoHideTill = 0.; // had a place with no shot from it: rather a shot than another like it
	double LookedFor = 0.; // at the end with the barrel still up, looking for a shot
	bool bRounded = false; // sent round the end once, having come up on the wrong side of it
	int32 Blocked = 0;     // times that has happened here
	int32 BlindLooks = 0;  // times out without seeing anybody
	int32 Moves = 0;
	FIntVector Found = FIntVector::ZeroValue; // the last look round: places, those fit to use, those out of reach
	bool bFellBack = false;
	bool bWaved = false;   // has waved on whoever is running
	double FaceOff = 0.;    // how far they still have to turn to face what they shoot at, radians
	bool bCovering = false; // out for the sake of somebody who is running
	FVector MissFromCm = FVector::ZeroVector;
	// Where they look while they wait: at the end they will come round, at a friend, at the weapon in their hands.
	enum class EEyes : uint8 { End, Friend, Weapon };
	EEyes Eyes = EEyes::End;
	double EyesFor = 0.;    // how long yet
	FVector EyesAt = FVector::ZeroVector, EyesNow = FVector::ZeroVector; // a friend's face; and the way they look at this moment
	uint64 EyesFrame = 0;
	SpaceCoverBody::FFeet Feet;
	uint64 Frame = 0;      // when this was last at work, and by the clock
	double WorkedAt = -10.;
	FVector BeganCm = FVector::ZeroVector; // where this fight found them
	int32 Claim = INDEX_NONE;
	double FaceTurn = 0.;  // how fast they are turning, radians a second
	FVector Sliding = FVector::ZeroVector; // and moving along behind it
	FVector BackOff = FVector::ZeroVector; // away from what they stand too near to, to aim
	double NearIn = 0.;    // until they next look for that
	double LowIn = 0.;     // until they next look whether something low stands between them and the enemy,
	bool bLowBy = false;   // and whether it does
	double BlindIdle = 0.; // firing blind, how long since a shot went
	int32 BlindShots = 0;
	FSpaceFightSteps Steps; // turning to somebody with their feet, out in the open, and the first strides of a run
	bool bTurnsLow = false; // on a knee and coming round to somebody: the clip has them until they face that way,
	double TurnsFor = 0.;   // and for how long already
	double GoneNext = 0.;   // when they next look whether somebody else has got to their place
	double StepsAgain = 0.; // when they may next look for a take to set off by

	/** How far to turn this frame, of what is left: gathering speed and losing it, since nobody spins at once. */
	/** (At a run slower: the hips go round under them as well when the stride changes sides, and the two together were a spin.) */
	double TurnBy(const double Off, const double Dt, const double Speed = 0., const double Share = 1.)
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorRunTurn"));
		const double Most = bPrior ? 6.6 : FMath::Lerp(6.6, 4.3, FMath::Clamp((Speed-120.)/120., 0., 1.))*Share;
		FaceTurn = FMath::FInterpConstantTo(FaceTurn, FMath::Clamp(Off*8., -Most, Most), Dt, 60.);
		const double By = FaceTurn*Dt;
		return FMath::Abs(By) > FMath::Abs(Off) && By*Off > 0. ? Off : By;
	}

	int32 PassSide = 0;    // which side of somebody in the way they are going past
	uint64 BootTold = 0;   // when it was last written down that a boot had been sent under the paving
	bool bMuzzleClear = false;
	bool On() const { return Phase == EPhase::Hold || Phase == EPhase::Out || Phase == EPhase::Blind; }
	void To(EPhase Next) { Phase = Next; PhaseFor = 0.; }
};

/** The most somebody on foot can do, in cm/s, by how far the way they go is from the way they face: a run ahead, a trot sideways, a walk back. */
inline double SpaceFootMost(const FVector& Facing, const FVector& Way, const double Ahead)
{
	const double Off = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Facing.GetSafeNormal() | Way.GetSafeNormal(), -1., 1.)));
	return Off < 50. ? Ahead : Off < 90. ? FMath::Lerp(Ahead, FMath::Min(Ahead, 300.), (Off-50.)/40.)
		: FMath::Lerp(FMath::Min(Ahead, 300.), FMath::Min(Ahead, 210.), FMath::Min((Off-90.)/30., 1.));
}

/** What a side agrees on without a word: how many show themselves at once, and who runs while who shoots. */
namespace SpaceCoverSquad
{
	/** Leave to show themselves to a target. It lapses by itself. */
	bool Ask(const ASpaceNpc* Who, const AActor* Target, int32 Side, int32 Friends, bool bForMover);
	void Done(const ASpaceNpc* Who);
	/** Leave to run for it: one of a side at a time. */
	bool AskMove(const ASpaceNpc* Who, int32 Side, double Now);
	void MoveDone(const ASpaceNpc* Who);
	/** Who of this side is running now, if anyone. */
	const ASpaceNpc* Mover(int32 Side, double Now);
}
