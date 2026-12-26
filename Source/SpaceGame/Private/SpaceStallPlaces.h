#pragma once

#include "CoreMinimal.h"
#include "SpaceQuarterActivity.h"

class ASpaceSite;

/**
 * Where people stand at the shops, carts and machines of a street. The plan of the city has one place at each shop, a step inside its door, and none at the
 * open trays, the windows, the carts and the machinery: 220 of 300 who wanted to look at something found nothing within six metres, and of the ways to the
 * places there are, four in ten were barred by the shop's own front. So every model has its places here, measured on it once
 * (metres; X to the right seen from the street, Y into the shop), and they go wherever the city puts that model. Only with -StallPlaces, until a film has shown the market better with them.
 */
struct FSpaceStallPlaces
{
	using FPlace = FSpaceQuarterActivity::FPlace;
	/** The plan's places, and after them those at the models that stand here. */
	void Take(const ASpaceSite& Site, const FSpaceQuarterActivity& Plan);
	const TArray<FPlace>& Places() const { return All; }
	static bool On();
	bool Ours(const int32 Place) const { return Place >= First; }
	/** Nearest first, by their slots, as the plan's own does it. */
	void Nearby(const FVector& AtM, double RadiusM, TArray<int32>& Out) const;

private:
	TArray<FPlace> All;
	TMap<FIntPoint, TArray<int32>> Cells;
	int32 First = 0;
};
