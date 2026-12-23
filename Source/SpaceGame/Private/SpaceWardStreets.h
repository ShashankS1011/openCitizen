#pragma once

#include "CoreMinimal.h"
#include <atomic>

/**
 * The streets of a big city as its people know them: every stretch with its width and how busy a stretch of that kind is.
 * Read once from Content/Places/meridian_next_people_streets_v1.json, away from the game's own thread. It names the plan it
 * was measured on: with another plan in the game it is not used.
 */
struct FSpaceWardStreets
{
	struct FPiece
	{
		TArray<FVector3f> PointsM;
		float HalfCm = 300.f;    // how far from the middle one can stand, on the narrower side
		float PerMetre = .14f;   // people at noon
	};
	TArray<FPiece> Pieces;
	/** Those that may come within that range of the place, in the plan's metres. */
	void Near(const FVector& AtM, double RangeM, TArray<int32>& Out) const;
	/** From above: the height of the street below that place, no more than so far down. Unset where there is none, or they are in it already. */
	TOptional<double> GroundBelow(const FVector& AtM, double DeepM) const;

	/** Begins to read, if nobody has; null until it is there, or if it is not for this plan. */
	static const FSpaceWardStreets* Get();

private:
	void Read();
	static constexpr double CellM = 60.;
	TMap<FIntPoint, TArray<int32>> Cells;
	std::atomic<int32> State{0}; // 1 being read, 2 there, 3 none
};
