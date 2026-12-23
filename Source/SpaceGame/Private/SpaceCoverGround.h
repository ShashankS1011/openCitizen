#pragma once

#include "CoreMinimal.h"

/**
 * What the solid world offers to get behind. A place is found by looking from round about toward whoever is shooting, and then
 * measured as it is: the face, where it ends to either side, and how high it stands. No authored marks are needed; those there
 * are (the registered barricades and booths) are only places to look first.
 */
namespace SpaceCoverGround
{
	struct FSpot
	{
		FVector WallCm = FVector::ZeroVector;   // the face by the person, at their floor
		FVector Normal = FVector::ZeroVector;   // level, out of the face toward them
		FVector Along = FVector::ZeroVector;    // level, along the face to the end they look round
		FVector EdgeCm = FVector::ZeroVector;   // that end, at their floor
		FVector StandCm = FVector::ZeroVector;  // where they wait
		FVector OutCm = FVector::ZeroVector;    // where they shoot from
		double TopCm = 0.;                      // how high it stands over their floor; Sky where the top is out of reach
		double Side = 1.;                       // the end is to the right (1) or left (-1) of someone facing the wall
		bool bLow = false;                      // something to kneel behind
		bool bOver = false;                     // low enough to shoot over
		bool bRound = false;                    // has an end that can be shot round
		bool bSees = false;                     // the threat can be hit from here as they are now, not only when they next show themselves
		bool Is() const { return !Normal.IsNearlyZero(); }
	};
	constexpr double Sky = 260.;
	constexpr double MostOver = 126.;           // the highest that a person on their feet shoots over
	constexpr double LeastTall = 168.;          // the lowest that hides someone standing

	using FFloor = TFunctionRef<bool(const FVector& AtCm, FVector& OutCm)>;

	struct FAsk
	{
		UWorld* World = nullptr;
		FVector FloorCm, ThreatFloorCm, ThreatChestCm, Up;
		double RadiusCm = 1300.;
		bool bHide = false;                     // anywhere that shields them will do, with or without a shot from it
		double Turn = 0.;                       // turns the pattern of looks, so that no two people look alike
		TArray<FVector> Shown;                  // where else the threat can be hit: where they come out to shoot from
		TArray<FVector> Seeds;                  // places known to be worth a look
		const TArray<AActor*>* Ignore = nullptr;
	};
	/** Places to fight from, nearest first; at most Most of them. */
	TArray<FSpot> Find(const FAsk& Ask, FFloor Floor, int32 Most = 8);
	/** Whether the place still stands between them and the threat. */
	bool Shields(const FSpot& Spot, const FAsk& Ask);
}
