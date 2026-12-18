#pragma once

#include "CoreMinimal.h"

class FJsonObject;

// Small fitted additions to the existing Arden Library. The six shells
// share its datum. Each practical keeps its own site-space frame.
namespace SpaceMeridianReading
{
	inline constexpr const TCHAR* Modules[] = {
		TEXT("mr38_fittings"), TEXT("mr38_crossing"), TEXT("mr38_launch"),
		TEXT("mr38_chairs"), TEXT("mr38_makers"), TEXT("mr38_returns")
	};
	inline constexpr int32 Count = static_cast<int32>(UE_ARRAY_COUNT(Modules));

	struct FDiffuser
	{
		FVector At, Aim, Axis;
		double WidthM, HeightM, Lumens, ReachM;
		bool bCool;
	};
	inline constexpr int32 LightCount = 5;

	FString AssetPath(int32 Index);
	const FDiffuser& Lens(int32 Index);
	void Apply(const FString& Directory, const TSharedPtr<FJsonObject>& Report);
}
