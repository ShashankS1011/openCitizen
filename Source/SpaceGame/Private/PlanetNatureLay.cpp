// Lays a world's baked country (PlanetNature.h, Tools/planet_lab) over it once every site has its ground.
#include "PlanetActor.h"

#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PlanetNature.h"

namespace
{
	std::shared_ptr<const planet::NatureMap> NatureMapOf(const FString& World)
	{
		static TMap<FString, std::shared_ptr<const planet::NatureMap>> Kept; // game thread only
		if (const auto* Found = Kept.Find(World)) { return *Found; }
		const FString Path = FPaths::ConvertRelativePathToFull(FPaths::ProjectContentDir() / TEXT("Terrain/Stamps") / World / FString(UTF8_TO_TCHAR(planet::natureFile(TCHAR_TO_UTF8(*World)).c_str())));
		std::shared_ptr<const planet::NatureMap> Out;
		if (FPaths::FileExists(Path))
		{
			const double Start = FPlatformTime::Seconds();
			auto Map = std::make_shared<planet::NatureMap>();
			if (Map->load(std::string(TCHAR_TO_UTF8(*Path)))) { Out = Map; }
			UE_LOG(LogTemp, Display, TEXT("[nature] %s: %s, %.0f m cells, %.0f MiB, %d river reaches, %.0f ms"), *World, Out ? TEXT("loaded") : TEXT("unreadable"),
				Map->cellM(), static_cast<double>(Map->memoryBytes()) / 1048576.0, static_cast<int32>(Map->reaches().size()), (FPlatformTime::Seconds() - Start) * 1000.0);
		}
		Kept.Add(World, Out);
		return Out;
	}
}

bool APlanetActor::HasNature(const planet::TerrainParams& Params)
{
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorNature"))) { return false; }
	const TCHAR* World = Params.terrainKind == planet::EPlanetTerrainKind::Earthlike && Params.seed == 42u ? TEXT("arden")
		: Params.terrainKind == planet::EPlanetTerrainKind::Desert && Params.seed == 73u ? TEXT("kharis") : nullptr;
	const auto Map = World ? NatureMapOf(World) : nullptr;
	return Map && Map->fits(Params.radiusM);
}

bool APlanetActor::LayNature(const TCHAR* World)
{
	if (!Model.IsValid() || FParse::Param(FCommandLine::Get(), TEXT("PriorNature"))) { return false; }
	planet::NatureParams Params;
	if (!planet::natureOf(TCHAR_TO_UTF8(World), Params) || Params.seed != Model->params().seed) { return false; }
	// Woods with glades, reeds along the old river beds, scrub on cones and mounds: not yet the way of the world, only on request.
	if (FParse::Param(FCommandLine::Get(), TEXT("OpenWoods"))) { Params.mosaic = 1.; }
	// Dunes with crests and slip faces in the basins, bare ledges on the mountainsides above them: likewise.
	if (FParse::Param(FCommandLine::Get(), TEXT("GreatDunes"))) { Params.greatDunes = 1.; }
	// Desert stones of all sizes in common fields with bare lanes between: likewise.
	if (FParse::Param(FCommandLine::Get(), TEXT("StoneHerds"))) { Params.stoneHerds = 1.; }
	// Low open coasts with one waterline, a beach, dunes and a bar, not a belt of specks: likewise.
	if (FParse::Param(FCommandLine::Get(), TEXT("TrueShores"))) { Params.shores = 1.; }
	// Walls that carry their beds, ledges and blocks themselves (PlanetCliff.h) and not as rocks set into them.
	// (On Kharis; its forms for the other worlds have not been seen in the game yet: -RockWallsAll.)
	if (FParse::Param(FCommandLine::Get(), TEXT("RockWallsAll")) || (FParse::Param(FCommandLine::Get(), TEXT("RockWalls")) && FCString::Strcmp(World, TEXT("kharis")) == 0)) { Params.rockWalls = 1.; }
	const auto Map = NatureMapOf(World);
	if (!Map) { UE_LOG(LogTemp, Error, TEXT("[nature] %s MISSING: no readable map in Content/Terrain/Stamps"), World); return false; }
	const double Start = FPlatformTime::Seconds();
	if (!HasActiveStreamWork())
	{
		const_cast<planet::TerrainModel&>(*Model).setNature(Map, Params);
	}
	else
	{
		const auto Updated = MakeShared<planet::TerrainModel, ESPMode::ThreadSafe>(*Model);
		Updated->setNature(Map, Params);
		CommitUpdatedTerrainModel(Updated);
	}
	MakeSea(FPlanetVisualConfig(VisualConfig));
	const bool bLaid = Model->nature() != nullptr;
	if (bLaid) { UE_LOG(LogTemp, Display, TEXT("[nature] %s laid in %.2f ms"), World, (FPlatformTime::Seconds() - Start) * 1000.0); }
	else { UE_LOG(LogTemp, Error, TEXT("[nature] %s REFUSED: its map is for a radius of %.0f m, the ground has %.0f m"), World, Map->radiusM(), Model->radiusM()); }
	if (Model->lacksDunes()) { UE_LOG(LogTemp, Error, TEXT("[nature] %s MISSING: Content/Terrain/Stamps/Dunes/%s, older dunes are drawn"), World, Params.greatDunes > 0. ? TEXT("crests.pdune") : TEXT("dunes.pdune")); }
	return bLaid;
}
