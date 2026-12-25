#pragma once

#include "CoreMinimal.h"

class ASpaceSite;
class FJsonObject;
class URectLightComponent;
class FSpaceQuarterLamps;

// Baked fixture positions and a small, view-relative set of actual light components.
// Keep positions in the site frame so floating-origin shifts never rebuild the grid.
class FSpaceQuarterLights
{
public:
	static TSharedPtr<FSpaceQuarterLights> Read(const TSharedPtr<FJsonObject>& Plan, int32 Count);
	void Tick(ASpaceSite& Site, float DeltaSeconds);
	void Stop();
	int32 Active() const;
	int32 Fixtures() const { return Emitters.Num(); }
	int32 Capacity() const { return Budget; }

private:
	struct FSource
	{
		FVector Point;
		FRotator Rotation;
		FLinearColor Colour;
		float Lumens;
		float Reach;
		float Width;
		float Height;
		float Priority;
	};

	struct FBinding
	{
		TWeakObjectPtr<URectLightComponent> Light;
		int32 Which = INDEX_NONE;
		float Fraction = 0.f;
		float Target = 0.f;
	};

	TArray<FBinding> Pool;
	TSharedPtr<FSpaceQuarterLamps> Lamps; // street lamps, bollards and other lamps that had no light of their own
	TArray<FSource> Emitters;
	TMap<FIntPoint, TArray<int32>> Grid;
	int32 Budget = 18;
	float Delay = 0.f;
	FVector Previous = FVector(1.e9);

	void Select(ASpaceSite& Site, const FVector& Eye, const FVector& Facing);
	void Bind(ASpaceSite& Site, FBinding& Slot, int32 Index);
};
