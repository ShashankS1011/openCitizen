#pragma once

#include "CoreMinimal.h"

namespace SpaceFacadeKit
{
	// Match Tools/unreal/import_kharis_facades.py. The first 25 have a low
	// complexity collision mesh. The rest are thin relief or high fittings.
	inline constexpr const TCHAR* Names[] = {
		TEXT("kc01_wine"), TEXT("kc01_bread"), TEXT("kc01_resin"), TEXT("kc01_cloth"),
		TEXT("kc01_track"), TEXT("kc01_reed"), TEXT("kc01_salt"), TEXT("kc01_pier"),
		TEXT("kc01_channel"), TEXT("kc01_foot"), TEXT("kc01_sill"), TEXT("kc01_hydria"),
		TEXT("kc01_tea"), TEXT("kc01_cups"), TEXT("kc01_distiller"), TEXT("kc01_spools"),
		TEXT("kc01_arcade"), TEXT("kc01_samovar"), TEXT("kc01_cooler"), TEXT("kc01_still"),
		TEXT("kc01_looms"), TEXT("kc01_bolts"), TEXT("kc01_turn"), TEXT("kc01_elbow"),
		TEXT("kc01_corner"), TEXT("kc01_grate"), TEXT("kc01_comb"), TEXT("kc01_ochre"),
		TEXT("kc01_fan"), TEXT("kc01_pantry"), TEXT("kc01_throat"), TEXT("kc01_oriel"),
		TEXT("kc01_lapis"), TEXT("kc01_madder"), TEXT("kc01_indigo"), TEXT("kc01_flaps"),
		TEXT("kc01_sailing"), TEXT("kc01_filterbank"), TEXT("kc01_lattice"), TEXT("kc01_splint"),
		TEXT("kc01_windpots"), TEXT("kc01_stave"), TEXT("kc01_shroud"), TEXT("kc01_coping"),
		TEXT("kc01_drain"), TEXT("kc01_fin_left"), TEXT("kc01_fin_right"), TEXT("kc01_crest"),
		TEXT("kc01_long_crest"), TEXT("kc01_bypass"), TEXT("kc01_shoe"),
	};
	inline constexpr int32 Models = static_cast<int32>(UE_ARRAY_COUNT(Names));
	inline constexpr int32 SolidModels = 25;
	inline constexpr int32 Hosts = 140;
	inline constexpr int32 Count = 4063;
	inline constexpr int32 Before = 4059; // the list for the rooms before 64 machines were turned round
	inline constexpr bool Whole(const int32 Pieces) { return Pieces == Count || Pieces == Before; }
	inline constexpr int32 SolidCount = 1292;

	inline bool HasBody(const FString& MeshName)
	{
		for (int32 I = 0; I < SolidModels; ++I)
		{
			if (MeshName.EndsWith(Names[I])) { return true; }
		}
		return false;
	}
}
