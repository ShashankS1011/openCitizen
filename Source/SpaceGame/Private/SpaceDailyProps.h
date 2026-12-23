#pragma once

#include "CoreMinimal.h"
#include "SpaceCarry.h"

class AActor;
class USceneComponent;

/** The things people have in their hands of an ordinary day (SpaceDaily.h). What the game has a model for is
 * loaded in its own time; the rest is turned and folded here, once for each person who takes one up. */
namespace SpaceDailyProps
{
	/** Asks for it if need be; true once it can be shown without a wait. */
	bool Ready(SpaceDaily::EItem Item);
	USceneComponent* Make(SpaceDaily::EItem Item, AActor& Owner, uint32 Seed);
	/** Takes it away with everything that hangs on it: a part destroyed alone leaves its own parts behind, on whoever held it. */
	void Remove(USceneComponent* Thing);
	/** What stands on a tray: where the hands of TraySet and TraySetBowl go for it. */
	void Load(USceneComponent* Tray, bool bMug, bool bBowl);
	/** Where it lies in a hand bone that grips it as the plan has it. */
	FTransform InHand(SpaceDaily::EItem Item, bool bRight);
	/** Something to lift and carry (SpaceCarry.h): X away from whoever takes it up, Y to their right, stood on its middle. */
	USceneComponent* MakeLoad(SpaceCarry::ELoad Load, AActor& Owner, USceneComponent* Parent, uint32 Seed);
	/** A sack over a shoulder hangs down before and behind. */
	void BendSack(USceneComponent* Sack, double Bent);
	/** What runs out of a bottle that is tipped, straight down to where it lands. None: it stops. */
	void Stream(USceneComponent* Bottle, double Flow, const FVector& Into, const FVector& Up);
	/** The light a torch or a lamp gives while it is at work. */
	void Shine(USceneComponent* Thing, SpaceDaily::EItem Item, bool bOn, double Seconds);
}
