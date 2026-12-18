#pragma once

#include "CoreMinimal.h"
#include "PlanetBiomes.h"

#include <memory>

class UMaterialInterface;
class UStaticMesh;

/** Cataloged Megascans asset entry loaded from Content/Data/Planets/megascans_catalog.json. */
struct SPACEGAME_API FBiomeMegascansAssetEntry
{
	FString AssetPath;
	FString AssetName;
	FString PackName;
	FString ChannelHint;
	float Score = 1.0f;
};

/** Per-biome Megascans catalog buckets (strictly isolated to one ERuntimeBiomeId). */
struct SPACEGAME_API FBiomeMegascansPool
{
	planet::ERuntimeBiomeId BiomeId = planet::ERuntimeBiomeId::Unknown;
	TArray<FBiomeMegascansAssetEntry> SurfaceMaterials;
	TArray<FBiomeMegascansAssetEntry> SlotMeshes[static_cast<int32>(planet::EBiomeScatterSlot::Count)];
};

/** Complete runtime Megascans catalog loaded from Content/Data/Planets/megascans_catalog.json. */
struct SPACEGAME_API FPlanetMegascansCatalog
{
	bool bLoadedFromJson = false;
	FBiomeMegascansPool Biomes[static_cast<int32>(planet::ERuntimeBiomeId::Count)];
	TArray<FBiomeMegascansAssetEntry> UniformFabrics;
	TArray<FBiomeMegascansAssetEntry> JakkuTarps;

	const FBiomeMegascansPool& GetPool(planet::ERuntimeBiomeId Id) const
	{
		const int32 Idx = static_cast<int32>(Id);
		return (Idx >= 0 && Idx < static_cast<int32>(planet::ERuntimeBiomeId::Count)) ? Biomes[Idx] : Biomes[0];
	}
};

/** Smoothly edge-blended visual parameters for a resolved primary/secondary biome pair. */
struct SPACEGAME_API FBlendedBiomeVisual
{
	FLinearColor GroundTint = FLinearColor::White;
	float RoughnessMult = 1.0f;
	FLinearColor RockTint = FLinearColor::White;
	float RockDesaturate = 0.0f;
	float RockRoughness = 0.88f;
	FLinearColor CliffTint = FLinearColor::White;
	float CliffMossAmount = 0.0f;
	float CliffSnowAmount = 0.0f;
};

/**
 * Thread-safe runtime bridge connecting PlanetCore's data-driven 15-biome registry
 * (Content/Data/Planets/planet_biomes.json) and Megascans auto-catalog
 * (Content/Data/Planets/megascans_catalog.json) into APlanetActor's streaming terrain & scatter.
 */
class SPACEGAME_API FPlanetBiomeRuntime
{
public:
	/** Returns the thread-safe cached BiomeRegistry (loads planet_biomes.json once, with built-in fallback). */
	static TSharedPtr<const planet::BiomeRegistry, ESPMode::ThreadSafe> GetBiomeRegistry();

	/** Returns the thread-safe cached Megascans catalog (loads megascans_catalog.json if present). */
	static TSharedPtr<const FPlanetMegascansCatalog, ESPMode::ThreadSafe> GetMegascansCatalog();

	/** Clears cached registry & catalog so hot-reloading JSON files in-editor picks up changes. */
	static void InvalidateCache();

	/** Maps a PlanetActor FCoverKind name (e.g. "aridrock", "megacliff", "debris", "grass_near") to EBiomeScatterSlot. */
	static planet::EBiomeScatterSlot ScatterSlotForCoverKindName(const TCHAR* KindName);

	/**
	 * Classifies an arbitrary Megascans / Fab asset path + name into a strictly isolated
	 * (ERuntimeBiomeId, EBiomeScatterSlot) for the given PlanetKind.
	 * Returns false if the asset belongs to a different planet or is ecologically incompatible
	 * (enforcing zero cross-planet leakage, e.g. zero Arden mossy rocks on Kharis).
	 */
	static bool ClassifyMegascansMeshForPlanet(
		const FString& PackagePath,
		const FString& AssetName,
		planet::EPlanetTerrainKind PlanetKind,
		planet::ERuntimeBiomeId& OutBiomeId,
		planet::EBiomeScatterSlot& OutSlot);

	/**
	 * Checks whether a legacy Poly Haven / procedural fallback cover mesh is ecologically compatible
	 * with a specific runtime biome when Content/Megascans/ is not yet populated.
	 */
	static bool IsFallbackCoverMeshCompatibleWithBiome(
		const FString& AssetName,
		const TCHAR* CoverKindName,
		planet::ERuntimeBiomeId BiomeId);

	/**
	 * Checks whether a legacy Poly Haven tree mesh kind (0=Broadleaf, 1=Conifer, 2=Dry, 3=Tropical)
	 * is ecologically compatible with a specific runtime biome.
	 */
	static bool IsFallbackTreeKindCompatibleWithBiome(int32 TreeKind, planet::ERuntimeBiomeId BiomeId);

	/** Computes C1-smooth edge-blended shading parameters from a ResolvedBiome pair. */
	static FBlendedBiomeVisual ComputeBlendedBiomeVisual(
		const planet::BiomeRegistry& Registry,
		const planet::ResolvedBiome& Resolved);

	/** Loads an optional biome Megascans surface material override if cataloged & valid (else nullptr). */
	static UMaterialInterface* LoadBiomeSurfaceMaterialOverride(
		const FPlanetMegascansCatalog& Catalog,
		planet::ERuntimeBiomeId BiomeId);

	/** Loads all valid cataloged Megascans UStaticMeshes for one (BiomeId, Slot) pair. */
	static void LoadBiomeSlotMegascansMeshes(
		const FPlanetMegascansCatalog& Catalog,
		planet::ERuntimeBiomeId BiomeId,
		planet::EBiomeScatterSlot Slot,
		TArray<UStaticMesh*>& OutMeshes);
};
