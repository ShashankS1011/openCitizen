#pragma once

#include "CoreMinimal.h"
#include "SpaceTripCamera.h"

class FJsonObject;
class UTexture2D;

struct FSpaceFlightMemory
{
	SpaceTripCamera::EView View = SpaceTripCamera::EView::Town;
	int32 Day = INDEX_NONE;
	int32 HeightM = 0;
	// One retained print per contact. The player has to bring that person
	// back before the new print replaces the one from their previous flight.
	TArray<uint8> Jpeg;
	TSharedRef<FJsonObject> Save() const;
	static TSharedPtr<FSpaceFlightMemory> Load(const TSharedPtr<FJsonObject>& Record);
	UTexture2D* Develop() const;
	// The page owns the strong reference. Menu rebuilds may reuse the last
	// decoded image while the collector is free to reclaim it off screen.
	mutable TWeakObjectPtr<UTexture2D> LastDisplay;
	const TCHAR* Title() const;
	const TCHAR* Reply(uint32 Speaker) const;
};
