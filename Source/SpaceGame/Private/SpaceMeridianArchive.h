#pragma once

#include "CoreMinimal.h"

class FJsonObject;

// One visual-only addition to the existing Archive Way pavilion.
namespace SpaceMeridianArchive
{
	inline constexpr const TCHAR* Modules[] = {
		TEXT("ma01_cornice"), TEXT("ma01_tide"), TEXT("ma01_tide_glass"),
		TEXT("ma01_packet"), TEXT("ma01_packet_glass"), TEXT("ma01_folio"),
		TEXT("ma01_folio_glass"), TEXT("ma01_binding"), TEXT("ma01_register")
	};
	inline constexpr int32 Count = static_cast<int32>(UE_ARRAY_COUNT(Modules));
	inline FVector Datum() { return FVector(430.84, 908.53, 12.50); }

	FString AssetPath(int32 Index);
	void Apply(const FString& Directory, const TSharedPtr<FJsonObject>& Report);
}
