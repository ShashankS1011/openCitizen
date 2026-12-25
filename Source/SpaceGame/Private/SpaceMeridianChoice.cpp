#include "SpaceMeridianChoice.h"

#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "SpaceCityInteriors.h"
#include "SpaceMeridianQuarters.h"
#include "SpaceSite.h"

namespace SpaceMeridianChoice
{
	// Nobody is put on an unfinished cook with only part of its ground.
	static FString Missing()
	{
		if (!ASpaceSite::Exists(TEXT("meridian_next_v2"))) { return TEXT("the site"); }
		if (FSpaceCityInteriorManifest::ResolveSidecarPath(TEXT("meridian_next_v2")).IsEmpty()) { return TEXT("the room list"); }
		const auto Kit = [](const FString& Part)
		{
			return FPackageName::DoesPackageExist(TEXT("/Game/Art/Modular/meridian_next_ground_kit/SM_meridian_next_") + Part);
		};
		for (int32 Chunk = 0; Chunk < 33; ++Chunk)
		{
			const FString Part = FString::Printf(TEXT("chunk_%02d"), Chunk);
			if (!Kit(Part)) { return Part; }
		}
		// A launch doubles as a walkable passenger cabin. Old terrain-only
		// kits leave players standing over water when they board.
		for (const TCHAR* Part : {TEXT("coastal_launch"), TEXT("air_taxi"), TEXT("container_lighter"),
			TEXT("tower_aerostat"), TEXT("tower_confluence"), TEXT("tower_consulate"), TEXT("tower_gatehouse"),
			TEXT("tower_laguna"), TEXT("tower_mistral"), TEXT("tower_observatory"), TEXT("tower_solarium"),
			TEXT("linden"), TEXT("olive_crown")})
		{
			if (!Kit(Part)) { return Part; }
		}
		if (SpaceMeridianQuarters::Requested() && !SpaceMeridianQuarters::Matches()) { return TEXT("the layout of the quarters that belongs to this build"); }
		return FString();
	}

	bool Next()
	{
		static const bool bNext = []
		{
			if (FParse::Param(FCommandLine::Get(), TEXT("MeridianOld"))) { return false; }
			const FString Lacks = Missing();
			if (!Lacks.IsEmpty()) { UE_LOG(LogTemp, Error, TEXT("[places] REFUSED: the new Meridian lacks %s. Loading the old one."), *Lacks); }
			return Lacks.IsEmpty();
		}();
		return bNext;
	}

	FString Site()
	{
		return Next() ? TEXT("meridian_next_v2") : ASpaceSite::Exists(TEXT("meridian_v2")) ? TEXT("meridian_v2") : TEXT("meridian");
	}
}
