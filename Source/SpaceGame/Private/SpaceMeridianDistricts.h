#pragma once

#include "CoreMinimal.h"

class FJsonObject;

// Surveyed terrace outlines in the procedural city's local metres.
// A single mesh can have instances on every side of the city.
class FSpaceMeridianDistricts
{
public:
	struct FProfile
	{
		int32 Block = INDEX_NONE;
		float Wealth = 0.f;
		float Wear = 0.f;
		float Industry = 0.f;
		float Drainage = 1.f;
		float Gain = 1.f;
		float Saturation = 0.f;
		FLinearColor Primary = FLinearColor::White;
		FLinearColor Secondary = FLinearColor::White;
	};

	bool Build(const TSharedPtr<FJsonObject>& Plan);
	const FProfile* At(const FVector& CityMetres) const;
	const FProfile* Surface(const FString& Path) const;
	bool IsEmpty() const { return Lots.IsEmpty(); }

private:
	struct FLot
	{
		FProfile Profile;
		TArray<FVector2D> Boundary;
		double DistanceSquared(const FVector2D& P) const;
	};
	TArray<FLot> Lots;
	TMap<FIntPoint,TArray<int32>> Grid;
	TMap<FString,FProfile> Paving;
};

