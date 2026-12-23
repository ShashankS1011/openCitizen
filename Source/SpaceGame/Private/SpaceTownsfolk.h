#pragma once

#include "CoreMinimal.h"

class ASpaceSite;
class ASpaceNpc;

/**
 * The people of a town besides those its plan names: somebody behind every stall near by, two and three standing together,
 * others on their way through, alone or side by side. As many as the walks near the eye have room for, by the hour and the
 * weather, wherever in the town that is; those far behind are let go. For places on the ground without a crowd of their own
 * (the new quarters have FSpaceQuarterPatrons). -PriorTownsfolk leaves it out.
 */
struct FSpaceTownsfolk
{
	/** Whoever sells and has no counter before them gets the nearest one: the plans stood them outside the shop door with their back to it.
	 * Before the town fills. */
	static void Keepers(ASpaceSite& Site);
	/** Twice a second. */
	void Update(ASpaceSite& Site);
	/** For the tests: a scene is being filmed there, and none of these walk through the picture. */
	static inline bool bStageStands = false;

	/** Who is there, within that range. */
	struct FNear { int32 All = 0, Talking = 0, Walking = 0, Selling = 0, Seated = 0, Busy = 0, Laden = 0, Twins = 0, Close = 0, Street = 0; };
	static FNear Near(const ASpaceSite& Site, const FVector& Eye, double RangeCm);
	/** For the tests: how many ought to be about the eye just now, and why. */
	int32 Wanted = 0, OnStreet = 0;
	double MetresNear = 0., Share = 0.;

private:
	enum class EFor : uint8 { Sell, Buy, Look, Seat, Table };
	struct FStall { int32 Slot = INDEX_NONE; FVector At = FVector::ZeroVector, Facing = FVector::ForwardVector; EFor For = EFor::Look; int32 Set = INDEX_NONE; bool Sells() const { return For == EFor::Sell; } };
	struct FOne { TWeakObjectPtr<ASpaceNpc> Who; EFor For = EFor::Look; bool bPlaced = false, bMends = false, bMet = false; };
	/** What there is in this town: where one can walk, and what one can stand at. */
	void Learn(ASpaceSite& Site);
	/** The chairs of the cafe tables out of doors and both sides of the food carts, which the registry has no places for. */
	int32 Furnish(ASpaceSite& Site);
	bool Free(const ASpaceSite& Site, const FStall& Stall) const;
	/** Somebody who is at this place already. */
	ASpaceNpc* Settled(ASpaceSite& Site, const FStall& Stall, const TCHAR* Role, double Seconds);
	/** Two or three at one table. */
	int32 AtTable(ASpaceSite& Site);
	/** A customer where somebody sells. */
	int32 Buying(ASpaceSite& Site);
	/** Somebody seeing to one of the public screens, with tools. */
	int32 Mending(ASpaceSite& Site);
	/** Nobody near in the same clothes with the same head: which throw of the dice gives somebody else. */
	uint32 Looks(const ASpaceSite& Site, const TCHAR* Role, const FVector& At);
	bool Unseen(const ASpaceSite& Site, const FVector& At) const;
	/** Level ground for somebody to stand on there, and nobody on it. */
	bool Room(const ASpaceSite& Site, const FVector& At, double Apart, FVector& Floor) const;
	ASpaceNpc* Make(ASpaceSite& Site, const TCHAR* Role, const FVector& Floor, const FVector& Facing);
	bool Sell(ASpaceSite& Site, const FStall& Stall);
	int32 Company(ASpaceSite& Site);
	/** The same down the street they look along, a long way off: there by the time they come to it. */
	int32 DownThere(ASpaceSite& Site);
	/** Two or three who begin to talk about there. */
	int32 Stand(ASpaceSite& Site, const FVector& At, double Long);
	/** Who is to be seen down the street they look along, and how many belong in that picture. */
	void Look(const ASpaceSite& Site);
	/** How wide the street is there, from the middle to one side; and how busy. */
	double HalfOf(const FVector& P, double* Busy = nullptr) const;
	int32 InView = 0, View = 0, FarTalk = 0, DownStreet = INDEX_NONE;
	int32 Passing(ASpaceSite& Site, bool bTwo);
	/** One of the streets the eye is in: a straight way with everything that goes on along it. */
	struct FStreet { FVector At, Way; double From = 0., To = 0.; bool Has(const FVector& P, double Aside) const; };
	void FindStreets(const FVector& Up);
	bool InStreet(const FVector& P, double Aside) const { return Streets.ContainsByPredicate([&](const FStreet& S) { return S.Has(P, Aside); }); }
	/** Along the street the eye is in, towards it and past: from out of sight, or so far down that nobody sees them come. */
	int32 Along(ASpaceSite& Site, bool bTwo);
	/** Two who come towards each other stop for a word. */
	void Meet(ASpaceSite& Site);
	/** Off along the walks, past the eye if there is a way. */
	bool SetOff(ASpaceSite& Site, ASpaceNpc& Who) const;
	const TCHAR* Role(const ASpaceSite& Site);
	/** In a big city with quarters of its own: the streets near the eye. False where there is no plan of them (or with -PriorWardFolk). */
	bool Wards(ASpaceSite& Site);
	const struct FSpaceWardStreets* Ward = nullptr;
	TArray<FVector2D> LineIs; // of each line there: how far from its middle one can stand, cm, and how many people belong on a metre of it

	TArray<TPair<FVector, FVector>> Lines;
	TArray<FStall> Stalls;
	TArray<FOne> Here;
	TArray<int32> LinesBy, StallsBy; // those near enough to the eye to matter
	TOptional<FVector> SortedAt;
	TMap<int32, double> Shut;
	double MixedAt = 0., MetAt = 0., AheadAt = 0.;
	TArray<FStreet> Streets;
	TArray<TPair<FVector, FVector>> Doors; // where a way in off the walks ends, and the direction out
	int32 Refused[5] = {}; // by what it was for: how often somebody could not be put there
	TOptional<FVector> LastEye;
	FVector Lens = FVector::ZeroVector; // where the picture is taken from; Eye is that, or the street below it
	FVector Eye = FVector::ZeroVector, Ahead = FVector::ForwardVector;
	FRandomStream Dice;
	bool bLearnt = false, bOnGround = false, bArrived = false;
	int32 Filling = 0;
	double SaidAt = -100.;
};
