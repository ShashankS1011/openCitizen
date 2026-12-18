#include "PlanetBiomeRuntime.h"

#include "Dom/JsonObject.h"
#include "Engine/StaticMesh.h"
#include "HAL/CriticalSection.h"
#include "Materials/MaterialInterface.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

namespace
{
	FCriticalSection GBiomeRuntimeMutex;
	TSharedPtr<const planet::BiomeRegistry, ESPMode::ThreadSafe> GCachedBiomeRegistry;
	TSharedPtr<const FPlanetMegascansCatalog, ESPMode::ThreadSafe> GCachedMegascansCatalog;

	bool ContainsAnyToken(const FString& HaystackLower, std::initializer_list<const TCHAR*> Tokens)
	{
		for (const TCHAR* Tok : Tokens)
		{
			if (HaystackLower.Contains(Tok))
			{
				return true;
			}
		}
		return false;
	}

	bool BiomeBelongsToPlanet(const planet::ERuntimeBiomeId Id, const planet::EPlanetTerrainKind PlanetKind)
	{
		switch (PlanetKind)
		{
		case planet::EPlanetTerrainKind::Earthlike:
			return Id >= planet::ERuntimeBiomeId::Arden_ConiferHighlands && Id <= planet::ERuntimeBiomeId::Arden_CoastalMarsh;
		case planet::EPlanetTerrainKind::Desert:
			return Id >= planet::ERuntimeBiomeId::Kharis_ErgDunes && Id <= planet::ERuntimeBiomeId::Kharis_GravelSaltFlats;
		case planet::EPlanetTerrainKind::Alpine:
			return Id >= planet::ERuntimeBiomeId::Vesper_GlacierIce && Id <= planet::ERuntimeBiomeId::Vesper_FrozenTundra;
		case planet::EPlanetTerrainKind::Volcanic:
			return Id >= planet::ERuntimeBiomeId::Cinder_ObsidianLava && Id <= planet::ERuntimeBiomeId::Cinder_SulfurCanyons;
		default:
			return false;
		}
	}

	void ParseCatalogEntriesArray(const TArray<TSharedPtr<FJsonValue>>& Arr, TArray<FBiomeMegascansAssetEntry>& Out)
	{
		Out.Reset();
		for (const TSharedPtr<FJsonValue>& Val : Arr)
		{
			const TSharedPtr<FJsonObject>* ObjPtr = nullptr;
			if (!Val.IsValid() || !Val->TryGetObject(ObjPtr) || !ObjPtr || !(*ObjPtr).IsValid())
			{
				continue;
			}
			const TSharedPtr<FJsonObject>& Obj = *ObjPtr;
			FBiomeMegascansAssetEntry Entry;
			Obj->TryGetStringField(TEXT("asset_path"), Entry.AssetPath);
			Obj->TryGetStringField(TEXT("asset_name"), Entry.AssetName);
			Obj->TryGetStringField(TEXT("pack"), Entry.PackName);
			Obj->TryGetStringField(TEXT("channel_hint"), Entry.ChannelHint);
			double ScoreVal = 1.0;
			if (Obj->TryGetNumberField(TEXT("score"), ScoreVal))
			{
				Entry.Score = static_cast<float>(ScoreVal);
			}
			if (!Entry.AssetPath.IsEmpty())
			{
				Out.Add(MoveTemp(Entry));
			}
		}
	}

	planet::EBiomeScatterSlot InferSlotFromPathAndName(const FString& CombinedLower)
	{
		if (ContainsAnyToken(CombinedLower, {TEXT("cliff"), TEXT("outcrop"), TEXT("butte"), TEXT("canyon_wall"), TEXT("rock_wall"), TEXT("pillar"), TEXT("ledge"), TEXT("headland"), TEXT("column"), TEXT("crevasse")}))
		{
			return planet::EBiomeScatterSlot::Cliffs;
		}
		if (ContainsAnyToken(CombinedLower, {TEXT("tree"), TEXT("pine"), TEXT("spruce"), TEXT("fir"), TEXT("alder"), TEXT("birch"), TEXT("aspen"), TEXT("oak"), TEXT("beech"), TEXT("willow"), TEXT("conifer"), TEXT("sapling"), TEXT("eucalyptus"), TEXT("hawthorn")}))
		{
			return planet::EBiomeScatterSlot::Trees;
		}
		if (ContainsAnyToken(CombinedLower, {TEXT("grass"), TEXT("marram"), TEXT("clover"), TEXT("tuft"), TEXT("turf")}))
		{
			return planet::EBiomeScatterSlot::Grass;
		}
		if (ContainsAnyToken(CombinedLower, {TEXT("debris"), TEXT("scree"), TEXT("talus"), TEXT("rubble"), TEXT("pebble"), TEXT("gravel"), TEXT("log"), TEXT("stump"), TEXT("trunk"), TEXT("branch"), TEXT("twig"), TEXT("driftwood"), TEXT("deadwood"), TEXT("slag"), TEXT("shard")}))
		{
			return planet::EBiomeScatterSlot::Debris;
		}
		if (ContainsAnyToken(CombinedLower, {TEXT("bush"), TEXT("shrub"), TEXT("fern"), TEXT("bracken"), TEXT("scrub"), TEXT("heather"), TEXT("flower"), TEXT("reed"), TEXT("cattail"), TEXT("sedge"), TEXT("bramble"), TEXT("gorse"), TEXT("creosote"), TEXT("sagebrush"), TEXT("thorn"), TEXT("agave"), TEXT("saltbush"), TEXT("tumbleweed"), TEXT("plant")}))
		{
			return planet::EBiomeScatterSlot::Bushes;
		}
		if (ContainsAnyToken(CombinedLower, {TEXT("rock"), TEXT("boulder"), TEXT("stone"), TEXT("crag"), TEXT("cobble"), TEXT("slab"), TEXT("basalt"), TEXT("sandstone"), TEXT("granite"), TEXT("scoria"), TEXT("pumice"), TEXT("lava"), TEXT("ice_block"), TEXT("ice_chunk")}))
		{
			return planet::EBiomeScatterSlot::Rocks;
		}
		return planet::EBiomeScatterSlot::Count;
	}
}

TSharedPtr<const planet::BiomeRegistry, ESPMode::ThreadSafe> FPlanetBiomeRuntime::GetBiomeRegistry()
{
	{
		FScopeLock Lock(&GBiomeRuntimeMutex);
		if (GCachedBiomeRegistry.IsValid())
		{
			return GCachedBiomeRegistry;
		}
	}

	TSharedPtr<planet::BiomeRegistry, ESPMode::ThreadSafe> Loaded =
		MakeShared<planet::BiomeRegistry, ESPMode::ThreadSafe>();
	const FString JsonPath = FPaths::ConvertRelativePathToFull(
		FPaths::ProjectContentDir() / TEXT("Data/Planets/planet_biomes.json"));
	if (FPaths::FileExists(JsonPath))
	{
		const FTCHARToUTF8 Utf8Path(*JsonPath);
		const bool bOk = Loaded->loadFromJsonFile(std::string(Utf8Path.Get(), Utf8Path.Length()));
		if (bOk)
		{
			UE_LOG(LogTemp, Display, TEXT("[biomes] loaded %zu planets / %zu biomes from %s"),
				Loaded->planetCount(), Loaded->totalBiomeCount(), *JsonPath);
		}
		else
		{
			UE_LOG(LogTemp, Warning, TEXT("[biomes] failed parsing %s; using built-in 15-biome defaults"), *JsonPath);
		}
	}
	else
	{
		UE_LOG(LogTemp, Warning, TEXT("[biomes] %s not found; using built-in 15-biome defaults"), *JsonPath);
	}

	FScopeLock Lock(&GBiomeRuntimeMutex);
	if (!GCachedBiomeRegistry.IsValid())
	{
		GCachedBiomeRegistry = Loaded;
	}
	return GCachedBiomeRegistry;
}

TSharedPtr<const FPlanetMegascansCatalog, ESPMode::ThreadSafe> FPlanetBiomeRuntime::GetMegascansCatalog()
{
	{
		FScopeLock Lock(&GBiomeRuntimeMutex);
		if (GCachedMegascansCatalog.IsValid())
		{
			return GCachedMegascansCatalog;
		}
	}

	TSharedPtr<FPlanetMegascansCatalog, ESPMode::ThreadSafe> Catalog =
		MakeShared<FPlanetMegascansCatalog, ESPMode::ThreadSafe>();
	for (int32 i = 0; i < static_cast<int32>(planet::ERuntimeBiomeId::Count); ++i)
	{
		Catalog->Biomes[i].BiomeId = static_cast<planet::ERuntimeBiomeId>(i);
	}

	const FString CatalogPath = FPaths::ConvertRelativePathToFull(
		FPaths::ProjectContentDir() / TEXT("Data/Planets/megascans_catalog.json"));
	FString JsonText;
	if (FPaths::FileExists(CatalogPath) && FFileHelper::LoadFileToString(JsonText, *CatalogPath))
	{
		TSharedPtr<FJsonObject> Root;
		const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(JsonText);
		if (FJsonSerializer::Deserialize(Reader, Root) && Root.IsValid())
		{
			Catalog->bLoadedFromJson = true;
			const TSharedPtr<FJsonObject>* BiomesObj = nullptr;
			if (Root->TryGetObjectField(TEXT("biomes"), BiomesObj) && BiomesObj && (*BiomesObj).IsValid())
			{
				for (const auto& Pair : (*BiomesObj)->Values)
				{
					const FString KeyStr(Pair.Key);
					const FTCHARToUTF8 KeyUtf8(*KeyStr);
					const planet::ERuntimeBiomeId Rid = planet::BiomeRegistry::parseBiomeId(
						std::string(KeyUtf8.Get(), KeyUtf8.Length()));
					if (Rid == planet::ERuntimeBiomeId::Unknown)
					{
						continue;
					}
					const TSharedPtr<FJsonObject>* BObj = nullptr;
					if (!Pair.Value.IsValid() || !Pair.Value->TryGetObject(BObj) || !BObj || !(*BObj).IsValid())
					{
						continue;
					}
					FBiomeMegascansPool& Pool = Catalog->Biomes[static_cast<int32>(Rid)];
					const TArray<TSharedPtr<FJsonValue>>* ArrPtr = nullptr;
					if ((*BObj)->TryGetArrayField(TEXT("surfaces"), ArrPtr) && ArrPtr)
					{
						ParseCatalogEntriesArray(*ArrPtr, Pool.SurfaceMaterials);
					}
					const TCHAR* SlotKeys[6] = {
						TEXT("rocks"), TEXT("cliffs"), TEXT("debris"),
						TEXT("trees"), TEXT("bushes"), TEXT("grass")
					};
					for (int32 S = 0; S < 6; ++S)
					{
						ArrPtr = nullptr;
						if ((*BObj)->TryGetArrayField(SlotKeys[S], ArrPtr) && ArrPtr)
						{
							ParseCatalogEntriesArray(*ArrPtr, Pool.SlotMeshes[S]);
						}
					}
				}
			}
			const TSharedPtr<FJsonObject>* FabricsObj = nullptr;
			if (Root->TryGetObjectField(TEXT("fabrics"), FabricsObj) && FabricsObj && (*FabricsObj).IsValid())
			{
				const TArray<TSharedPtr<FJsonValue>>* ArrPtr = nullptr;
				if ((*FabricsObj)->TryGetArrayField(TEXT("UniformFabrics"), ArrPtr) && ArrPtr)
				{
					ParseCatalogEntriesArray(*ArrPtr, Catalog->UniformFabrics);
				}
				ArrPtr = nullptr;
				if ((*FabricsObj)->TryGetArrayField(TEXT("JakkuTarps"), ArrPtr) && ArrPtr)
				{
					ParseCatalogEntriesArray(*ArrPtr, Catalog->JakkuTarps);
				}
			}
			UE_LOG(LogTemp, Display, TEXT("[biomes] loaded Megascans catalog from %s"), *CatalogPath);
		}
	}

	FScopeLock Lock(&GBiomeRuntimeMutex);
	if (!GCachedMegascansCatalog.IsValid())
	{
		GCachedMegascansCatalog = Catalog;
	}
	return GCachedMegascansCatalog;
}

void FPlanetBiomeRuntime::InvalidateCache()
{
	FScopeLock Lock(&GBiomeRuntimeMutex);
	GCachedBiomeRegistry.Reset();
	GCachedMegascansCatalog.Reset();
}

planet::EBiomeScatterSlot FPlanetBiomeRuntime::ScatterSlotForCoverKindName(const TCHAR* KindName)
{
	if (!KindName)
	{
		return planet::EBiomeScatterSlot::Count;
	}
	if (FCString::Strcmp(KindName, TEXT("rock")) == 0
		|| FCString::Strcmp(KindName, TEXT("crag")) == 0
		|| FCString::Strcmp(KindName, TEXT("shorerock")) == 0
		|| FCString::Strcmp(KindName, TEXT("aridrock")) == 0)
	{
		return planet::EBiomeScatterSlot::Rocks;
	}
	if (FCString::Strcmp(KindName, TEXT("megacliff")) == 0
		|| FCString::Strcmp(KindName, TEXT("ridgecrest")) == 0
		|| FCString::Strcmp(KindName, TEXT("shorecliff")) == 0)
	{
		return planet::EBiomeScatterSlot::Cliffs;
	}
	if (FCString::Strcmp(KindName, TEXT("debris")) == 0
		|| FCString::Strcmp(KindName, TEXT("branch")) == 0
		|| FCString::Strcmp(KindName, TEXT("deadwood")) == 0)
	{
		return planet::EBiomeScatterSlot::Debris;
	}
	if (FCString::Strcmp(KindName, TEXT("aridtree")) == 0)
	{
		return planet::EBiomeScatterSlot::Trees;
	}
	if (FCString::Strcmp(KindName, TEXT("bush")) == 0
		|| FCString::Strcmp(KindName, TEXT("thicket")) == 0
		|| FCString::Strcmp(KindName, TEXT("fern")) == 0
		|| FCString::Strcmp(KindName, TEXT("plant")) == 0
		|| FCString::Strcmp(KindName, TEXT("flower")) == 0
		|| FCString::Strcmp(KindName, TEXT("understory")) == 0
		|| FCString::Strcmp(KindName, TEXT("aridbush")) == 0
		|| FCString::Strcmp(KindName, TEXT("aridplant")) == 0)
	{
		return planet::EBiomeScatterSlot::Bushes;
	}
	if (FCString::Strncmp(KindName, TEXT("grass_"), 6) == 0
		|| FCString::Strcmp(KindName, TEXT("grass")) == 0)
	{
		return planet::EBiomeScatterSlot::Grass;
	}
	return planet::EBiomeScatterSlot::Count;
}

bool FPlanetBiomeRuntime::ClassifyMegascansMeshForPlanet(
	const FString& PackagePath,
	const FString& AssetName,
	const planet::EPlanetTerrainKind PlanetKind,
	planet::ERuntimeBiomeId& OutBiomeId,
	planet::EBiomeScatterSlot& OutSlot)
{
	OutBiomeId = planet::ERuntimeBiomeId::Unknown;
	OutSlot = planet::EBiomeScatterSlot::Count;

	const FString Combined = (PackagePath + TEXT("/") + AssetName).ToLower();

	// 1. Explicit drop folder match (e.g. /Game/Megascans/Rocks/Kharis_BadlandsMesas/...).
	for (int32 i = 1; i < static_cast<int32>(planet::ERuntimeBiomeId::Count); ++i)
	{
		const planet::ERuntimeBiomeId Cand = static_cast<planet::ERuntimeBiomeId>(i);
		const FString FolderKeyLow = FString(UTF8_TO_TCHAR(planet::BiomeRegistry::biomeFolderKey(Cand))).ToLower();
		const FString IdLow = FString(UTF8_TO_TCHAR(planet::BiomeRegistry::biomeIdToString(Cand))).ToLower();
		if (Combined.Contains(TEXT("/") + FolderKeyLow + TEXT("/"))
			|| Combined.Contains(TEXT("/") + IdLow + TEXT("/"))
			|| Combined.EndsWith(TEXT("/") + FolderKeyLow)
			|| Combined.EndsWith(TEXT("/") + IdLow))
		{
			if (!BiomeBelongsToPlanet(Cand, PlanetKind))
			{
				return false; // Strictly belongs to another planet!
			}
			OutBiomeId = Cand;
			break;
		}
	}

	// 2. Hard cross-planet ecological isolation guardrails (zero leakage!).
	const bool bHasMossOrTemperate = ContainsAnyToken(Combined, {
		TEXT("moss"), TEXT("fern"), TEXT("pine"), TEXT("spruce"), TEXT("alder"),
		TEXT("birch"), TEXT("oak"), TEXT("beech"), TEXT("meadow"), TEXT("clover"),
		TEXT("electricdreams"), TEXT("medievalgame"), TEXT("europeanblackalder"), TEXT("swamp")
	});
	const bool bHasDesertArid = ContainsAnyToken(Combined, {
		TEXT("sandstone"), TEXT("desert"), TEXT("mesa"), TEXT("butte"), TEXT("dune"),
		TEXT("red_rock"), TEXT("creosote"), TEXT("sagebrush"), TEXT("agave"), TEXT("playa"),
		TEXT("valleyoftheancient"), TEXT("kharis")
	});
	const bool bHasVolcanic = ContainsAnyToken(Combined, {
		TEXT("lava"), TEXT("obsidian"), TEXT("pahoehoe"), TEXT("scoria"), TEXT("volcanic"),
		TEXT("sulfur"), TEXT("lanzarote"), TEXT("cinder")
	});
	const bool bHasGlacialSnow = ContainsAnyToken(Combined, {
		TEXT("glacier"), TEXT("ice_block"), TEXT("ice_wall"), TEXT("ice_ridge"), TEXT("ice_shard"),
		TEXT("snow"), TEXT("frost"), TEXT("arctic"), TEXT("tundra"), TEXT("vesper")
	});

	if (PlanetKind == planet::EPlanetTerrainKind::Desert && (bHasMossOrTemperate || bHasGlacialSnow || bHasVolcanic))
	{
		return false;
	}
	if (PlanetKind == planet::EPlanetTerrainKind::Volcanic && (bHasMossOrTemperate || bHasGlacialSnow || bHasDesertArid))
	{
		return false;
	}
	if (PlanetKind == planet::EPlanetTerrainKind::Earthlike && (bHasDesertArid || bHasVolcanic))
	{
		return false;
	}
	if (PlanetKind == planet::EPlanetTerrainKind::Alpine && (bHasDesertArid || bHasVolcanic))
	{
		return false;
	}

	OutSlot = InferSlotFromPathAndName(Combined);
	if (OutSlot == planet::EBiomeScatterSlot::Count)
	{
		if (Combined.Contains(TEXT("/rocks/")))
		{
			OutSlot = planet::EBiomeScatterSlot::Rocks;
		}
		else if (Combined.Contains(TEXT("/trees/")))
		{
			OutSlot = planet::EBiomeScatterSlot::Trees;
		}
		else if (Combined.Contains(TEXT("/foliage/")))
		{
			OutSlot = planet::EBiomeScatterSlot::Bushes;
		}
		else
		{
			return false;
		}
	}

	// 3. If no explicit biome folder was matched, infer exact sub-biome for this planet.
	if (OutBiomeId == planet::ERuntimeBiomeId::Unknown)
	{
		switch (PlanetKind)
		{
		case planet::EPlanetTerrainKind::Earthlike:
			if (ContainsAnyToken(Combined, {TEXT("coastal"), TEXT("sea_"), TEXT("driftwood"), TEXT("marram"), TEXT("marsh"), TEXT("swamp"), TEXT("shingle")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Arden_CoastalMarsh;
			}
			else if (ContainsAnyToken(Combined, {TEXT("alpine"), TEXT("mountain"), TEXT("crag"), TEXT("scree"), TEXT("talus"), TEXT("granite_cliff")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Arden_AlpineCrags;
			}
			else if (ContainsAnyToken(Combined, {TEXT("pasture"), TEXT("farmland"), TEXT("field_"), TEXT("hedgerow"), TEXT("bramble"), TEXT("ruralaustralia"), TEXT("trench")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Arden_FoothillFarmland;
			}
			else if (ContainsAnyToken(Combined, {TEXT("meadow"), TEXT("river"), TEXT("birch"), TEXT("alder"), TEXT("aspen"), TEXT("willow"), TEXT("flower"), TEXT("reed"), TEXT("cattail"), TEXT("pebble"), TEXT("medieval")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Arden_RiverMeadows;
			}
			else if (bHasMossOrTemperate || ContainsAnyToken(Combined, {TEXT("forest"), TEXT("woodland"), TEXT("granite"), TEXT("conifer")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Arden_ConiferHighlands;
			}
			break;

		case planet::EPlanetTerrainKind::Desert:
			if (ContainsAnyToken(Combined, {TEXT("dune"), TEXT("erg"), TEXT("wind_rock")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Kharis_ErgDunes;
			}
			else if (ContainsAnyToken(Combined, {TEXT("canyon"), TEXT("gorge"), TEXT("slot"), TEXT("wadi"), TEXT("pillar")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Kharis_RiftCanyons;
			}
			else if (ContainsAnyToken(Combined, {TEXT("salt"), TEXT("playa"), TEXT("hardpack"), TEXT("alkali"), TEXT("gravel"), TEXT("thornbush"), TEXT("tumbleweed")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Kharis_GravelSaltFlats;
			}
			else if (bHasDesertArid)
			{
				OutBiomeId = planet::ERuntimeBiomeId::Kharis_BadlandsMesas;
			}
			break;

		case planet::EPlanetTerrainKind::Alpine:
			if (ContainsAnyToken(Combined, {TEXT("tundra"), TEXT("lichen"), TEXT("pine"), TEXT("spruce"), TEXT("conifer"), TEXT("shrub"), TEXT("heather")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Vesper_FrozenTundra;
			}
			else if (ContainsAnyToken(Combined, {TEXT("basalt"), TEXT("slate"), TEXT("ridge"), TEXT("peak"), TEXT("cliff")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Vesper_FrostBasalt;
			}
			else if (bHasGlacialSnow)
			{
				OutBiomeId = planet::ERuntimeBiomeId::Vesper_GlacierIce;
			}
			break;

		case planet::EPlanetTerrainKind::Volcanic:
			if (ContainsAnyToken(Combined, {TEXT("sulfur"), TEXT("fissure"), TEXT("canyon"), TEXT("caldera_wall"), TEXT("cliff")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Cinder_SulfurCanyons;
			}
			else if (ContainsAnyToken(Combined, {TEXT("ash"), TEXT("pumice"), TEXT("scoria"), TEXT("charred"), TEXT("burnt")}))
			{
				OutBiomeId = planet::ERuntimeBiomeId::Cinder_BlackAshFlats;
			}
			else if (bHasVolcanic)
			{
				OutBiomeId = planet::ERuntimeBiomeId::Cinder_ObsidianLava;
			}
			break;

		default:
			break;
		}
	}

	if (OutBiomeId == planet::ERuntimeBiomeId::Unknown || !BiomeBelongsToPlanet(OutBiomeId, PlanetKind))
	{
		return false;
	}

	// 4. Verify the target biome actually enables this scatter slot in planet_biomes.json.
	TSharedPtr<const planet::BiomeRegistry, ESPMode::ThreadSafe> Registry = GetBiomeRegistry();
	if (Registry.IsValid())
	{
		if (const planet::BiomeDefinition* Def = Registry->findBiome(OutBiomeId))
		{
			if (!Def->slot(OutSlot).enabled)
			{
				return false;
			}
		}
	}
	return true;
}

bool FPlanetBiomeRuntime::IsFallbackCoverMeshCompatibleWithBiome(
	const FString& AssetName,
	const TCHAR* CoverKindName,
	const planet::ERuntimeBiomeId BiomeId)
{
	const planet::EBiomeScatterSlot Slot = ScatterSlotForCoverKindName(CoverKindName);
	if (Slot == planet::EBiomeScatterSlot::Count)
	{
		return false;
	}
	TSharedPtr<const planet::BiomeRegistry, ESPMode::ThreadSafe> Registry = GetBiomeRegistry();
	if (Registry.IsValid())
	{
		if (const planet::BiomeDefinition* Def = Registry->findBiome(BiomeId))
		{
			if (!Def->slot(Slot).enabled)
			{
				return false;
			}
		}
	}

	const FString Lower = AssetName.ToLower();
	// Strict planet-level isolation even for Poly Haven fallbacks:
	// Kharis & Cinder NEVER receive mossy Arden boulders or lush ferns!
	if (BiomeId >= planet::ERuntimeBiomeId::Kharis_ErgDunes && BiomeId <= planet::ERuntimeBiomeId::Kharis_GravelSaltFlats)
	{
		if (Lower.Contains(TEXT("moss")) || Lower.Contains(TEXT("fern")) || Lower.Contains(TEXT("understory")) || Lower.Contains(TEXT("flower")))
		{
			return false;
		}
	}
	if (BiomeId >= planet::ERuntimeBiomeId::Cinder_ObsidianLava && BiomeId <= planet::ERuntimeBiomeId::Cinder_SulfurCanyons)
	{
		if (Lower.Contains(TEXT("moss")) || Lower.Contains(TEXT("fern")) || Lower.Contains(TEXT("grass")) || Lower.Contains(TEXT("flower")))
		{
			return false;
		}
	}
	// On Arden Coastal Marsh, exclude woodland ferns/understory; keep shore rocks, cliffs, driftwood, marram grass.
	if (BiomeId == planet::ERuntimeBiomeId::Arden_CoastalMarsh)
	{
		if (Lower.Contains(TEXT("fern")) || Lower.Contains(TEXT("understory")) || Lower.Contains(TEXT("flower")))
		{
			return false;
		}
	}
	// On Arden Alpine Crags, exclude lowland tropical understory and lush woodland ferns.
	if (BiomeId == planet::ERuntimeBiomeId::Arden_AlpineCrags)
	{
		if (Lower.Contains(TEXT("understory")) || Lower.Contains(TEXT("fern")) || Lower.Contains(TEXT("flower")))
		{
			return false;
		}
	}
	return true;
}

bool FPlanetBiomeRuntime::IsFallbackTreeKindCompatibleWithBiome(const int32 TreeKind, const planet::ERuntimeBiomeId BiomeId)
{
	switch (BiomeId)
	{
	case planet::ERuntimeBiomeId::Arden_ConiferHighlands:
		return TreeKind == 1; // Conifers (pine, fir, spruce)
	case planet::ERuntimeBiomeId::Arden_RiverMeadows:
		return TreeKind == 0; // Broadleaf (birch, alder, aspen, oak, willow)
	case planet::ERuntimeBiomeId::Arden_FoothillFarmland:
		return TreeKind == 0 || TreeKind == 2; // Solitary temperate oak / dry windbreak
	case planet::ERuntimeBiomeId::Vesper_FrozenTundra:
		return TreeKind == 1; // Snow-dusted boreal conifers only
	default:
		return false;
	}
}

FBlendedBiomeVisual FPlanetBiomeRuntime::ComputeBlendedBiomeVisual(
	const planet::BiomeRegistry& Registry,
	const planet::ResolvedBiome& Resolved)
{
	FBlendedBiomeVisual Out;
	const planet::BiomeDefinition* Primary = Registry.findBiome(Resolved.primary);
	if (!Primary)
	{
		return Out;
	}
	const planet::BiomeDefinition* Secondary = Registry.findBiome(Resolved.secondary);
	const float W1 = FMath::Clamp(Resolved.primaryWeight, 0.5f, 1.0f);
	const float W2 = Secondary ? (1.0f - W1) : 0.0f;
	const float Norm1 = Secondary ? W1 : 1.0f;

	auto BlendVec = [Norm1, W2](const planet::Vec3d& A, const planet::Vec3d& B) -> FLinearColor
	{
		return FLinearColor(
			static_cast<float>(A.x * Norm1 + B.x * W2),
			static_cast<float>(A.y * Norm1 + B.y * W2),
			static_cast<float>(A.z * Norm1 + B.z * W2),
			1.0f);
	};

	const planet::BiomeVisualProfile& V1 = Primary->visual;
	const planet::BiomeVisualProfile& V2 = Secondary ? Secondary->visual : V1;
	Out.GroundTint = BlendVec(V1.groundTint, V2.groundTint);
	Out.RoughnessMult = V1.roughnessMult * Norm1 + V2.roughnessMult * W2;
	Out.RockTint = BlendVec(V1.rockTint, V2.rockTint);
	Out.RockDesaturate = V1.rockDesaturate * Norm1 + V2.rockDesaturate * W2;
	Out.RockRoughness = V1.rockRoughness * Norm1 + V2.rockRoughness * W2;
	Out.CliffTint = BlendVec(V1.cliffTint, V2.cliffTint);
	Out.CliffMossAmount = V1.cliffMossAmount * Norm1 + V2.cliffMossAmount * W2;
	Out.CliffSnowAmount = V1.cliffSnowAmount * Norm1 + V2.cliffSnowAmount * W2;
	return Out;
}

UMaterialInterface* FPlanetBiomeRuntime::LoadBiomeSurfaceMaterialOverride(
	const FPlanetMegascansCatalog& Catalog,
	const planet::ERuntimeBiomeId BiomeId)
{
	const FBiomeMegascansPool& Pool = Catalog.GetPool(BiomeId);
	for (const FBiomeMegascansAssetEntry& Entry : Pool.SurfaceMaterials)
	{
		if (UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, *Entry.AssetPath))
		{
			return Mat;
		}
	}
	return nullptr;
}

void FPlanetBiomeRuntime::LoadBiomeSlotMegascansMeshes(
	const FPlanetMegascansCatalog& Catalog,
	const planet::ERuntimeBiomeId BiomeId,
	const planet::EBiomeScatterSlot Slot,
	TArray<UStaticMesh*>& OutMeshes)
{
	const int32 SlotIdx = static_cast<int32>(Slot);
	if (SlotIdx < 0 || SlotIdx >= static_cast<int32>(planet::EBiomeScatterSlot::Count))
	{
		return;
	}
	const FBiomeMegascansPool& Pool = Catalog.GetPool(BiomeId);
	for (const FBiomeMegascansAssetEntry& Entry : Pool.SlotMeshes[SlotIdx])
	{
		if (UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Entry.AssetPath))
		{
			OutMeshes.AddUnique(Mesh);
		}
	}
}
