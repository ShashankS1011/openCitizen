#pragma once

#include "CoreMinimal.h"
#include "SpaceFightBody.h"
#include "SpaceTraversalSystem.h"
#include "SpaceFightRise.h"

class ASpaceNpc;
class UStaticMeshComponent;

/** For the take that measures what posing every fighter every frame costs. Nothing in the game sets it. */
namespace SpaceFightRate { inline bool bOff = false; inline int32 Held = 0; }

/** Everything one person does in a fight besides shooting from behind things: what it has done to them, and what they do for one another. */
struct FSpaceFightActs
{
	// --- the sort of fighter they are, by whose they are ---
	bool bKnown = false;
	bool bDrilled = false; // a guard, the watch, a ship's own security: signs and calls, covers, fetches the wounded in
	bool bWild = false;    // a raider: shoots from the hip on the run, throws first, and looks after themself
	int32 Charges = 0;
	double Flung = 0.;     // thrown by a blast: how far off the ground at the most
	bool bSidearm = false; // has one, besides the rifle

	// --- what the fight has done to them ---
	SpaceFightBody::FPose Body; // handed to the pose as it is, each frame
	double Jar = 0.;       // hits lately, one on another: staggered at 1, off their feet at 2
	double Pain = 0.;      // 0 to 1, and slow to go
	double Leg[2] = {0., 0.};
	double Spent = 0.;     // out of breath
	FVector Shove = FVector::ZeroVector; // how fast they are driven back
	double ReelFor = 0.;   // and for how much longer
	bool bBuckles = false; // (hit, and on the way down, but still on their feet)
	double BuckleFor = 0.; // for how long yet, s
	bool bReels = false;   // and has begun to
	bool bFloored = false; // thrown down, but not out of it
	double FlooredFor = 0.;
	bool bRising = false;
	double StrikeFor = -1.;    // since they began to swing the weapon at somebody, or less than none
	double StrikeNext = 0.;    // not again before then, s
	double StrikeOut = 0.;     // how far before them the hand has been in it, cm
	bool bStruck = false;      // it has landed, or missed
	TWeakObjectPtr<AActor> StrikeAt;
	double FallenStuck = 0.;   // no way to them, for how long
	int32 FallenSide = 0;      // which side of somebody lying there they go up to: 1 or -1
	bool bFilmed = false;      // getting up as somebody was filmed doing it, and which of those it is
	SpaceFightRise::FTake Filmed{};
	double FilmedSecs = 0.;    // and how long it takes them
	FVector FilmedTo = FVector::ZeroVector; // and where it brings them to their feet
	TWeakObjectPtr<AActor> Weapon; // let go of, and lying there

	// --- the free hand ---
	SpaceFightBody::EHand Sign = SpaceFightBody::EHand::None;
	double SignFor = -1., SignLen = 0.;
	FVector SignWay = FVector::ForwardVector;
	void Show(const SpaceFightBody::EHand What, const FVector& Way, const double Seconds)
	{
		if (SignFor >= 0. && SignFor < SignLen) { return; }
		Sign = What; SignWay = Way; SignLen = Seconds; SignFor = 0.;
	}
	bool Showing() const { return SignFor >= 0. && SignFor < SignLen; }

	// --- the other weapon ---
	struct FArm { double Bite = 0., Every = .14, Reach = 13000.; int32 Burst = 3, Whole = 30, Left = 0; };
	FArm Long;             // the rifle, as it was when it was let go of
	bool bSideOut = false, bSwapToSide = false;
	double RoundFor = 0., RoundNext = 0.; // walking round what is in the way, for how long yet, and when to look for a way again
	FVector RoundWay = FVector::ZeroVector;
	SpaceFightLie::FHow Lies; // wounded: which way they lie
	bool bLies = false;
	double KneelIn = 0.; // giving up, how long they may still take to step clear before they go down
	double HelpStuck = 0., HelpLeft = 0., NotMateTill = 0.; // no nearer to the one they are going to help since, how near that was, and until when they leave them be
	bool bOtherSide = false;
	TWeakObjectPtr<ASpaceNpc> NotMate;
	double SwapFor = -1.;  // since they began to change, or less than none
	TWeakObjectPtr<UStaticMeshComponent> Slung;

	// --- a charge, theirs or somebody else's ---
	double ThrowFor = -1.; // since the arm began, or less than none
	double ThrowNext = 4.;
	double FloorIn = 0., FloorOff = 0.; // when they next feel for the floor, and how far they are from it, cm
	/** Acts nobody chose in five minutes of a fight, though they were there to be chosen. */
	static bool More() { static const bool bOn = !FParse::Param(FCommandLine::Get(), TEXT("PriorFightMore")); return bOn; }
	double BareAt = -99.; // when they last looked for something to get behind and there was nothing
	bool bPutUp = false; // they put the weapon up to look at somebody on the ground, and it stays there until something else happens
	bool bArmsDown = false; // they threw it down and gave up: nothing puts it back in their hands
	FVector FloorWas = FVector::ZeroVector; // and where they were on it a frame ago
	double Turning = 0.;   // how long they have been turning to what they are about to do something to
	FVector YieldTo = FVector::ZeroVector; // whom they gave up to
	bool bWantThrow = false; // coming out to do it
	bool Throwing() const { return ThrowFor >= 0. || bWantThrow; }
	FVector HandWas = FVector::ZeroVector;
	int32 InHand = 0;
	bool bAway = false;
	FVector ThrowCm = FVector::ZeroVector;
	double Loft = 1., WasSpeed = 0.;
	int32 Known = 0;       // the one they have seen
	double NoticeIn = 0.;
	double RunFor = 0.;    // from it
	FVector RunCm = FVector::ZeroVector;
	double DuckFor = 0.;

	// --- over something low ---
	FSpaceTraversalController Vault;
	struct FOver { bool bOn = false; double For = 0., Secs = .8, Front = 0., Back = 0., Long = 0., Top = 0.; FVector From = FVector::ZeroVector, To = FVector::ZeroVector, Way = FVector::ForwardVector; } Over;
	bool Vaulting() const { return Over.bOn || Vault.IsActive(); }

	// --- somebody of theirs who is down ---
	enum class EHelp : uint8 { None, Go, Drag, Tend };
	EHelp Help = EHelp::None;
	TWeakObjectPtr<ASpaceNpc> Mate, HelpedBy;
	double HelpFor = 0., HelpAt = 0., HelpNext = 0.; // the whole of it; this part of it; when they next look
	double Pace = 0.;
	int32 TendSide = 0;
	TArray<FVector> WayRound;
	double Lifted = 0., HaulWay = 0., HaulGap = 110.;
	FVector HavenCm = FVector::ZeroVector; // where they are hauled to
	bool bHaul = false;
	bool bHauled = false;  // (they themselves are being)
	double HauledAt = -10.;

	// --- when it is over ---
	enum class EAfter : uint8 { None, Watch, Approach, Look, Kneel, Ease, Guard }; // (Guard: over somebody who gave up)
	EAfter After = EAfter::None;
	double AfterFor = 0., GuardFor = 0.;
	/** What they do while it goes out of them, one thing after another, each in an order of their own. */
	enum class ECalm : uint8 { Half, Reload, Breathe, Call, Join, Away };
	TArray<ECalm, TInlineAllocator<6>> Calming;
	int32 CalmAt = -1;
	double CalmFor = 0., CalmLong = 0., LowTo = .92, AnswerIn = 0.; // (AnswerIn: until they answer somebody who called to them)
	FVector CalmLook = FVector::ZeroVector;
	TWeakObjectPtr<ASpaceNpc> Friend;
	TWeakObjectPtr<ASpaceNpc> Fallen;
	TWeakObjectPtr<ASpaceNpc> Prisoner, WatchedBy; // whom they stand over, and who stands over them
	bool bLookedAt = false; // somebody has been to see to them already
	double WonAt = -1.e9;
	double GivenUpFor = 0.;
	bool bLooked = false, bAskedYield = false;
	bool bEveryFrame = false; // posed every frame for the fight, where they would not be for how far off they are
	enum class EGoing : uint8 { Run, Fire, Low }; // how they go to the next place
	EGoing Going = EGoing::Run;
	double GoingFor = 0., GoingMost = 0.;
	bool bSliding = false, bSlideAsked = false; // the last two metres to something low
	/** Which way they may face while they slide: no further round than the hips go. Turned to the other side at once, they had their legs behind them. */
	FVector SlideFaces(const FVector& Want, const FVector& Up) const
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorSlideHips"));
		if (bPrior || Body.Slide < .1 || Body.SlideWay.IsNearlyZero()) { return Want; }
		const FVector Flat = FVector::VectorPlaneProject(Want, Up).GetSafeNormal(UE_SMALL_NUMBER, Body.SlideWay);
		const double Off = FMath::Atan2((Body.SlideWay^Flat) | Up, Body.SlideWay | Flat);
		return FQuat(Up, FMath::Clamp(Off, -1.05, 1.05)).RotateVector(Body.SlideWay);
	}
	enum class EFear : uint8 { Run, Freeze, Cower }; // somebody with no part in it
	EFear Fear = EFear::Run;
	double FearFor = 0., FearAsk = 0., HeldUp = 0., FrightAt = -1.e9;
	FVector VaultAt = FVector::ZeroVector;
	bool bProne = false;    // flat on the ground, for want of anything to get behind
	double Prone = 0., ProneFor = 0., ProneNext = 0.;
	bool bWounded = false;  // (went down as somebody shot does, not as somebody thrown)

	int32 Seen = 0;        // which of all these they have done, a bit each, for the tests
	enum : int32 { Reeled = 1, WentDown = 2, GotUp = 4, Threw = 8, RanFrom = 16, Ducked = 32, Vaulted = 64, Hauled = 128, Tended = 256, Signed = 512, Clutched = 1024,
		Limped = 2048, Checked = 4096, Eased = 8192, GaveUp = 16384, WalkedFire = 32768, Slid = 65536, WentLow = 131072, HandsUp = 262144, Cowered = 524288, DrewSide = 1048576, LayDown = 2097152, Guarded = 4194304, StruckOut = 8388608 };
};

/** What a side keeps count of together, so that not everybody has the same idea. */
namespace SpaceFightSquad
{
	/** One charge at a time from a side, and a while between them. */
	bool AskThrow(int32 Side, double Now, double Between);
	/** One goes to look at the fallen, and the rest stay where they are. */
	bool AskLook(const ASpaceNpc* Who, int32 Side, double Now);
}
