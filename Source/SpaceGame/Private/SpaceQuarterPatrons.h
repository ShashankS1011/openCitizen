#pragma once

#include "CoreMinimal.h"
#include "SpaceQuarterActivity.h"
#include "SpaceStallPlaces.h"

class ASpaceSite;
class ASpaceNpc;
struct FSpaceSmartObjectClaim;
struct FSpaceQuarterWalks;

/**
 * People using the places of the new quarters: at the cafe tables, on the benches, at the counters and behind them.
 * Every place in the plan becomes a slot that can be claimed (by the player too). A few are taken already when one
 * arrives. Somebody walking past one may stop there, and afterwards goes on with the walk they were on.
 */
struct FSpaceQuarterPatrons
{
	/** Takes up the places of this plan, afresh each time the site fills with people. */
	void Open(ASpaceSite& Site);
	/** Twice a second: people at the places near the eye, and none kept far from it. */
	void Update(ASpaceSite& Site);
	/** After a stop: back to their post, or on with the walk. False when they have neither. */
	static bool Resume(ASpaceNpc& Person);
	/** With a tray before a table and not standing right for it: round to another side of the same table. After two of those they take it back again. */
	bool AnotherSide(ASpaceNpc& Who);
	/** What the place this slot of the registry belongs to is for ("shrine", "haul", ...), or null. */
	const FString* KindAt(int32 SlotId) const;
	/** The free standing places of this kind within so many metres: where one stands, X towards the thing. */
	void Standing(const ASpaceSite& Site, const TCHAR* Kind, const FVector& Eye, double Metres, TArray<TPair<int32, FTransform>>& Out) const;
	/** Waiting in a line at a counter, with somebody before or behind them. */
	bool InLine(const ASpaceNpc& Who) const { return Lines.ContainsByPredicate([&](const FLine& Each) { return Each.In.Num() > 1 && Each.In.ContainsByPredicate([&](const FWaiter& One) { return One.Who.Get() == &Who; }); }); }
	/** All places there are, or null. */
	const FSpaceStallPlaces* Places() const { return Plan; }
	/** Somebody else sees to this place for now. */
	void Keep(int32 SlotId, double Until) { Shut.Add(SlotId, Until); }
	/** Somebody who has just set off: perhaps they stop at something on the way. */
	void Divert(ASpaceNpc& Person) const;
	/** For the tests: somebody walks up the row to the seat nearest to this point, sits there for a while, and goes back. */
	ASpaceNpc* Bring(ASpaceSite& Site, const FVector& SeatM, double Dwell);
	/** For the tests: somebody who is serving at tables, and how often they have gone out so far. */
	ASpaceNpc* Waiter(int32& Laps) const;
	/** For the tests: a waiter is wanted here now, whoever is looking, with guests at the table they go to. */
	void Call(const bool bWanted) { bCalled = bWanted; }
	/** For the tests: they wait at the counter until told. */
	void HoldRounds(ASpaceSite& Site) const;
	/** And off: a moment at the counter with the order standing on it, then they take it up. */
	void StartRounds() const;
	/** For the tests: where the first round goes from and to, in the world: the floor at the counter, the floor at the table, the board. */
	bool RoundPlan(const ASpaceSite& Site, FVector& From, FVector& To, FVector& Board) const;
	/** For the tests: why no waiter went out, and how often. */
	FString Refusals() const;
	int32 CafeTables(const FVector& AtM, double* Nearest = nullptr) const { return Plan ? TablesNear(AtM, Nearest) : 0; }
	/** For the tests: how far a waiter walks from this counter to the nearest table, metres. Below zero: no way there. */
	double ServingWay(const FSpaceQuarterWalks& Walks, const FVector& CounterM) const;
	/** For the tests: people at places within that range, how many of them sit, and how many serve. */
	int32 PeopleNear(const ASpaceSite& Site, const FVector& Eye, double RangeCm, int32& Seated, int32& Serving) const;

	/** The furthest guest nobody can see gives up their place, and it stays free for a while: somebody is wanted on the street instead. */
	bool Lend(ASpaceSite& Site, const FVector& Eye, TFunctionRef<bool(const FVector&)> Unseen);

	/** On along the plan's walks from wherever they are. False where none can be reached. */
	bool Wander(ASpaceNpc& Who);

private:
	struct FStop
	{
		int32 Slot = INDEX_NONE; // in the site's registry
		int32 Place = INDEX_NONE;
		FVector EntryM = FVector::ZeroVector;
		FSpaceQuarterActivity::EUse Use = FSpaceQuarterActivity::EUse::Stand;
	};
	double Busy(const ASpaceSite& Site, int32 Place) const;
	void Send(ASpaceNpc& Person, const FStop& Stop, FSpaceSmartObjectClaim&& Claim, TArray<FVector>&& Route, TArray<FVector>&& Rest, double Dwell) const;
	bool Free(const ASpaceSite& Site, const FStop& Stop) const;
	/** Somebody waits only where somebody is being served. */
	bool Served(const ASpaceSite& Site, const FStop& Stop) const;
	static FName Holds(const FString& Kind, bool bSeat, uint32 Seed);

	/** A waiter's work (SpaceQuarterServers.cpp): to a table and back, again and again. Site metres. */
	struct FRound
	{
		TWeakObjectPtr<ASpaceNpc> Who;
		int32 Place = INDEX_NONE, HomeSlot = INDEX_NONE, Claim = INDEX_NONE, Claimant = 0, Laps = 0;
		TArray<FVector> WayM;
		FVector TableM = FVector(1.e6), FaceM = FVector::ForwardVector, BoardM = FVector::ZeroVector, CounterM = FVector::ZeroVector, StandM = FVector::ZeroVector;
		bool bAtTable = false, bPlates = false;
		int32 Sides = 0; // of this table, tried and not stood at
		int32 Caught = 0; // on this way: how often they have stood before a door post and tried again
		bool bNextPlates = false, bAside = false, bAsked = false; // what they take next; room on the counter for a tray beside it; the place cleared for them already
		bool bKnown = false; // the table below was found already, and is where they go next
		int32 Waits = 0;     // at the counter for an order that is not there yet: how many times they have looked for it, and one
	};
	/** Tables of a cafe near enough to a counter to be served from it. */
	int32 TablesNear(const FVector& AtM, double* Nearest = nullptr) const;
	bool FindTable(ASpaceSite& Site, FRound& Round, ASpaceNpc& Who) const;
	void Link(const FSpaceQuarterWalks& Walks) const;
	/** Where the walks pass nearest to a place. (The plan's own places are never quite on them.) */
	int32 NodeNear(const FSpaceQuarterWalks& Walks, const FVector& AtM) const;
	bool NextRound(ASpaceNpc& Who);
	void EndRound(ASpaceSite& Site, FRound& Round);
	void UpdateRounds(ASpaceSite& Site, const FVector& Eye, const FVector& Ahead, bool bArrived);
	TArray<FRound> Rounds;
	mutable TArray<TArray<int32>> Neighbours; // of the walks' nodes
public:
	/** From one place to another along the walks (world); empty if there is no such way. */
	TArray<FVector> RouteTo(const ASpaceSite& Site, const FVector& From, const FVector& To) const;
	/** Some point of the walks that far from there, by that throw of the dice. */
	TOptional<FVector> SomeWhere(const ASpaceSite& Site, const FVector& From, double LeastM, double MostM, int32 Throw) const;
private:
	/** People one behind the other at a counter (SpaceQuarterLines.cpp). World, cm. */
	struct FWaiter { TWeakObjectPtr<ASpaceNpc> Who; double MoveAt = 0.; };
	struct FLine
	{
		int32 Stop = INDEX_NONE, Want = 0; // where they are served; how many wait at most
		FVector CounterCm = FVector::ZeroVector;
		TArray<FVector> Spots; // the first is next
		TArray<FWaiter> In;
		TWeakObjectPtr<const ASpaceNpc> Told; // whoever is served and has been told that others wait
		double FreeAt = 0., FillAt = 0.;
		FVector Spot(const int32 K) const { return Spots[FMath::Clamp(K, 0, Spots.Num()-1)]; }
	};
	void UpdateLines(ASpaceSite& Site, const FVector& Eye, const FVector& Ahead, bool bArrived);
	static bool Waits(const ASpaceNpc* Who);
	static const ASpaceNpc* Within(const ASpaceSite& Site, const FVector& At, double Cm, const ASpaceNpc* But);
	static void StepUp(ASpaceNpc& Who, const FVector& Spot, const FVector& Towards);
	TArray<FLine> Lines;
	double LineAt = 0.;
	TMap<int32, double> NoRound;
	bool bCalled = false;
	mutable TMap<FString, int32> Refused;
	/** For the tests: somebody at the table they go to, if nobody is. */
	void Seat(ASpaceSite& Site, const FRound& Round);

	FSpaceStallPlaces Known; // the plan's places and those at every shop front, cart and machine
	const FSpaceStallPlaces* Plan = nullptr; // these, once they are taken up
	TArray<FStop> Stops;
	TMap<int32, int32> PlaceOf; // slot of the registry -> place of the plan
	TArray<TArray<int32>> StopsOf; // place of the plan -> its stops above
	int32 Filling = 0; // updates left in which people may be there already, wherever one looks
	TArray<TWeakObjectPtr<ASpaceNpc>> Here;
	TArray<double> Lent; // until when each of those is not asked back
	TMap<int32, double> Shut; // slot -> until when: something stands in it
	TOptional<FVector> LastEye;
	double SaidAt = -100.;
};
