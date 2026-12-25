#pragma once

#include "CoreMinimal.h"

class AActor;
class USceneComponent;

/**
 * What a load stands on and what people work at, built of a few painted parts: a pallet, a transit case, a bench with a shelf
 * under it, a counter, a table, a stool, a service panel. Foot is the middle of it on the floor, X deep. For the filmed stages, and pallets anywhere.
 */
namespace SpaceDailySets
{
	constexpr double PalletHigh = 13.;
	void Pallet(AActor& Set, USceneComponent* Root, const FTransform& Foot, double Deep, double Wide);
	/** The right one for its height: a pallet, a case or a bench, with its top just there. */
	void Under(AActor& Set, USceneComponent* Root, const FTransform& Foot, double Deep, double Wide, double High, uint32 Seed);
	void Counter(AActor& Set, USceneComponent* Root, const FTransform& Foot, double Deep, double Wide, double High);
	void Table(AActor& Set, USceneComponent* Root, const FTransform& Foot, double Deep, double Wide, double High);
	void Stool(AActor& Set, USceneComponent* Root, const FTransform& Foot, double High);
	void Rail(AActor& Set, USceneComponent* Root, const FTransform& Foot, double Wide, double High);
	/** Its front is half its depth before the middle. The open hatch is in the middle, OpenHigh up. */
	void Panel(AActor& Set, USceneComponent* Root, const FTransform& Foot, double Deep, double Wide, double High, double OpenHigh);

	/** The work of one trade on its own stand, the point the hands go to in the middle of its front, WorkHigh up and 7 cm before Foot: a plate with a raw
	 * seam, a pipe with a hot joint, a flange full of bolts, a plate half painted. (Four trades at four grey walls were one trade.) */
	enum class ETrade : uint8 { Grind, Weld, Bolt, Paint };
	void Trade(AActor& Set, USceneComponent* Root, const FTransform& Foot, double WorkHigh, ETrade What);

	/** A unit let into the deck with its cover off, High at the top of what is in it; the cover lies beyond it. Foot: its middle. */
	void Unit(AActor& Set, USceneComponent* Root, const FTransform& Foot, double Deep, double Wide, double High, uint32 Seed);

	/** How far there is nothing under a thing that stands with its own lowest point at At; 60 if there is nothing at all. */
	double Gap(const UWorld& World, const FVector& At, const FVector& Up, const AActor* Not);
	/** How many things were left with more than 3 cm of air under them since the last call with bReset. */
	int32 Aloft(bool bReset = false);
	void Check(const UWorld& World, const FVector& At, const FVector& Up, const AActor* Not, const FString& What);
}
