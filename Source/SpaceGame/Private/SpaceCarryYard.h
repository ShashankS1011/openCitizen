#pragma once

#include "CoreMinimal.h"
#include "SpaceCarry.h"

class AActor;
class ASpaceNpc;
class ASpaceShip;
class ASpaceSite;
class USceneComponent;

/**
 * Loads that have to go from here to there: two low pallets at the edge of a landing pad, and one or two people who
 * shift what stands on the one to the other, and later back. And in the streets of the new quarters the dock carts, which
 * are loaded from the ground beside them, and the counters that take in stock. And at the player's own ship, when she is down with room in her hold: from a
 * pallet behind the ramp up into her and out again. Only where the player is about. -PriorCarry leaves it out.
 */
struct FSpaceCarryYards
{
	~FSpaceCarryYards() { Close(); }
	/** Twice a second. */
	void Update(ASpaceSite& Site);
	void Close();
	/** For the tests: one with its people, near to this. */
	bool Nearest(const FVector& To, FTransform& Where, TArray<ASpaceNpc*>& People, bool bHold = false) const;
	int32 Moved() const { return Shifted; }
	/** For the tests: how many of what stands on the ground has none within this many cm beneath it. */
	int32 Hangs(const ASpaceSite& Site, double Cm) const;
	/** For the tests: set one up whoever is looking. */
	static inline bool bAtOnce = false;

private:
	struct FPlace { FTransform At = FTransform::Identity; int32 Under = INDEX_NONE; TWeakObjectPtr<USceneComponent> Load; bool bSpoken = false; };
	struct FHand { TWeakObjectPtr<ASpaceNpc> Who; int32 From = INDEX_NONE, To = INDEX_NONE; double Rest = 0.; };
	struct FYard
	{
		int32 Pad = INDEX_NONE;
		SpaceCarry::ELoad Kind = SpaceCarry::ELoad::Carton;
		TWeakObjectPtr<AActor> Set;
		TArray<FPlace> Places; // the first half here, the rest there
		TArray<FHand> Hands;
		int32 Toward = 1;
		TWeakObjectPtr<ASpaceShip> Ship; // hers, if it is her hold: the places are in her own space then
		bool bHold = false, bShop = false;
		FVector Berth = FVector::ZeroVector; // where the ship lies, against the town
		FString Class; // which ship it was set up for: another may take her place under the same name
		int32 Cart = INDEX_NONE; // the city's place it stands at, if it is one of its carts
	};
	bool Build(ASpaceSite& Site, int32 Pad);
	/** bShop: not a cart but a counter, and stock for it on the ground beside. */
	bool BuildCart(ASpaceSite& Site, int32 Slot, const FTransform& Stand, bool bShop);
	bool BuildHold(ASpaceSite& Site, ASpaceShip& Ship);
	double HoldTried = -1.e6;
	FString Stood; // the ship that stood here when we last looked
	/** True: carry on. False: she is leaving, and what stood on the ground stays with the place. */
	bool Holds(ASpaceSite& Site, FYard& Yard);
	void Staff(ASpaceSite& Site, FYard& Yard);
	void Work(FYard& Yard, double Dt);
	TArray<FYard> Yards;
	int32 Carts() const;
	TMap<int32, double> Never; // a pad with no room beside it: until when it is not asked again
	double Last = 0.;
	int32 Shifted = 0;
};
