#pragma once

#include "CoreMinimal.h"
#include "SpaceCarry.h"

class ASpaceNpc;
class USceneComponent;
struct FSpaceDailyPose;

/**
 * One load from one place to another, by one person: up to it, a look, down for it, off with it at the pace its weight
 * allows, and set down where it is wanted. The body's part is SpaceCarry.h; this is the walking, the facing and the load.
 * Whoever gives the errand says where; the person's own life has the hands empty by then.
 */
struct FSpaceCarryErrand
{
	enum class EStep : uint8 { Fetch, Face, Lift, Back, Bring, Square, Set, Leave, Haul, Done, Dropped, Waits };

	~FSpaceCarryErrand();

	/** Places are against Base: X the way they face to it, Z up. Ways are points on the ground against Base, the last step left out. */
	static TSharedPtr<FSpaceCarryErrand> Give(ASpaceNpc& Who, SpaceCarry::ELoad Load, USceneComponent* Part, USceneComponent* Base,
		const FTransform& From, const FTransform& To, const TArray<FVector>& There, const TArray<FVector>& Over);
	/** On their own way with something, since before anybody looked. Whether by these two throws of the dice they have a load, and what. */
	static bool Haul(ASpaceNpc& Who, double Whether, double What);
	/** Of those within forty metres of there, enough carry something: one in seven. In a market everybody stood about with a crate. -PriorPorters */
	static bool Enough(const class ASpaceSite& Site, const FVector& At);
	bool Hauling() const { return Step == EStep::Haul; }
	/** How far it reaches past the shoulder while they have it, cm. */
	double Beyond() const;
	/** How hard it is just now, 0 to 1: most while it comes up. */
	double Strain() const;
	/** Too much of a weight to stop for a word with. */
	bool Weighs() const { return Hauling() && Kind != SpaceCarry::ELoad::Parcel && Kind != SpaceCarry::ELoad::Kit; }
	/** A trunk for two (left and right of it, going its X way). The first of them says the word. */
	static bool GiveTwo(ASpaceNpc& Left, ASpaceNpc& Right, USceneComponent* Part, USceneComponent* Base, const FTransform& From, const FTransform& To, const TArray<FVector>& Over);
	/** Only on foot along these points against Base, with nothing in their hands: out of the way again. */
	static void Go(ASpaceNpc& Who, USceneComponent* Base, const TArray<FVector>& Points);
	static TSharedPtr<FSpaceCarryErrand> Of(const ASpaceNpc& Who);

	/** Their walking for this tick. False: there is nothing of this to do. */
	bool Walk(ASpaceNpc& Who, double Dt, double& Speed, FVector& Look);
	/** What the body is to show. */
	void Show(ASpaceNpc& Who, FSpaceDailyPose& Out, double Dt);
	/** Let go of it where they stand: an alarm. */
	void Drop(ASpaceNpc& Who);

	EStep Step = EStep::Fetch;
	const SpaceCarry::FCarrier& Carrier() const { return Body; }
	USceneComponent* Load() const { return Part.Get(); }
	SpaceCarry::ELoad What() const { return Kind; }
	bool Over() const { return Step == EStep::Done; }
	/** From the moment they bend for it to the last step away from it. */
	bool Bearing() const { return Step >= EStep::Face && Step <= EStep::Leave && !bGo; }
	/** Nothing else may be in their hands. */
	bool Busy() const { return Step != EStep::Done && Step != EStep::Dropped && Step != EStep::Waits; }
	/** Stood down beside them while they see to something else: their hands are their own. */
	bool Waits() const { return Step == EStep::Waits; }
	/** On the way to the load, or before it with nothing taken up yet: what they had in the hand is still theirs to put down. */
	bool Coming() const { return Step == EStep::Fetch; }
	bool Facing() const { return Step == EStep::Face; }
	/** While they take it up or put it down before them: where it stands or is to stand, in the world. */
	bool Before(FVector& At) const;
	/** Bounds of the test: how far from where it was to stand it was let go. */
	double SetOff = 0.;
	/** A step back with it before they turn, and another when it is down: there are others beside it. */
	double BackCm = 0.;

private:
	/** What the two have in common: where the trunk is, how fast it goes, and the one count they lift by. */
	struct FPair
	{
		TWeakObjectPtr<ASpaceNpc> Who[2];
		SpaceCarry::FCarrier Body;
		FVector At = FVector::ZeroVector, Ahead = FVector::ForwardVector; // the ground beneath its middle, in the world
		TArray<FVector> Way;
		EStep Step = EStep::Fetch;
		double Since = 0., Going = 0., Beat = 0.;
		uint64 Frame = 0;
		bool bReady[2] = {false, false}, bOff = false;
		double Waited = 0., Near = 1.e9, Stuck = 0.; // for the other one; how near the next point they have been, and for how long no nearer
		int32 Legs = 0;
	};
	static FString Where(const ASpaceNpc& Who, const FVector& At);
	static void Tell(const ASpaceNpc& Who, SpaceCarry::ELoad Load, const TCHAR* Does, const FVector& At);
	bool WalkTwo(ASpaceNpc& Who, double Dt, double& Speed, FVector& Look);
	void ShowTwo(ASpaceNpc& Who, FSpaceDailyPose& Out, double Dt);
	void LeadTwo(ASpaceNpc& Who, double Dt);
	FTransform TrunkNow(const FPair& P, const FVector& Up) const;
	TSharedPtr<FPair> Pair;
	int32 Mine = 0; // 0 the left of the two
	/** Behind a pallet: on the way they face, and round in a curve. */
	bool Steer(ASpaceNpc& Who, double Pace, double Dt, double& Speed, FVector& Look);
	bool Head(ASpaceNpc& Who, double Pace, double Dt, double& Speed, FVector& Look);
	bool Backwards(ASpaceNpc& Who, double Dt, double& Speed, FVector& Look);
	void Next(EStep To) { Step = To; Since = 0.; Tried = Nudged = 0; }
	bool Stands(ASpaceNpc& Who, const FVector& Spot);
	int32 Nudged = 0;
	bool Again(ASpaceNpc& Who);
	/** Somewhere at their feet for a load of their own, when they have stopped for longer. */
	bool PutBy(ASpaceNpc& Who, double Dt);
	TArray<FVector> Onward; // where they were going when they turned back for it
	double StillFor = 0., TryIn = 0.;
	bool bLeft = false; // (brought, and not theirs any more)
	bool bShort = false; // (set down before it got there)
	TArray<FVector> WayWas; // what was left of the way when it was last walked, in the world
	int32 Tried = 0;

	SpaceCarry::ELoad Kind = SpaceCarry::ELoad::None;
	SpaceCarry::FCarrier Body;
	TWeakObjectPtr<USceneComponent> Part, Base;
	FTransform From, To;
	TArray<FVector> There, Across;
	double Since = 0., Going = 0., Falls = 0.;
	uint32 Seed = 1;
	bool bGo = false;
	FVector TowAt = FVector::ZeroVector; // the ground beneath a pallet drawn along, in the world: it follows its bar
	FTransform TowNow(const ASpaceNpc& Who);
	FVector TowSlip = FVector::ZeroVector; // how far its bar is from where the hand would have it, after a stop
	FVector TowBar = FVector::ZeroVector;
	double TowStood = 0., TowFree = 0.;    // seconds on the spot; 1: they have let go of the bar
	bool bHeld = false, bOwn = false; // (their own: it goes when they go)
};
