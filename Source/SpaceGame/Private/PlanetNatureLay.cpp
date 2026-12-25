// Lays a world's baked country (PlanetNature.h, Tools/planet_lab) over it once every site has its ground.
#include "PlanetActor.h"

#include "Async/Async.h"
#include "HAL/PlatformTime.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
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

	// Rivers swing from side to side in flat valleys; -PriorLoops: in long straight stretches, as before.
	double LoopsOf(const TCHAR* World)
	{
		planet::NatureParams Params;
		planet::natureOf(TCHAR_TO_UTF8(World), Params);
		return FParse::Param(FCommandLine::Get(), TEXT("PriorLoops")) ? 0. : Params.riverLoops;
	}

	// The rivers of a map, laid by another thread between the reading of the map and the moment the land wants them (half a minute later, as a rule):
	// done where they were wanted they stopped the start for four seconds. Game thread only.
	std::shared_ptr<const planet::Hydrology> RiversOf(const std::shared_ptr<const planet::NatureMap>& Map, const double RadiusM, const uint32 Seed, const double Loops)
	{
		static TMap<const planet::NatureMap*, TSharedFuture<std::shared_ptr<const planet::Hydrology>>> Laid;
		if (const auto* Found = Laid.Find(Map.get())) { return Found->Get(); }
		const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorRivers"));
		Laid.Add(Map.get(), Async(EAsyncExecution::Thread, [Map, RadiusM, Seed, bPrior, Loops]
		{
			const double Start = FPlatformTime::Seconds();
			auto Rivers = planet::TerrainModel::layRivers(*Map, RadiusM, Seed, bPrior, Loops);
			UE_LOG(LogTemp, Display, TEXT("[nature] rivers laid beside the loading in %.0f ms"), (FPlatformTime::Seconds() - Start) * 1000.0);
			return std::shared_ptr<const planet::Hydrology>(MoveTemp(Rivers));
		}).Share());
		return nullptr;
	}
}

bool APlanetActor::HasNature(const planet::TerrainParams& Params)
{
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorNature"))) { return false; }
	const TCHAR* World = Params.terrainKind == planet::EPlanetTerrainKind::Earthlike && Params.seed == 42u ? TEXT("arden")
		: Params.terrainKind == planet::EPlanetTerrainKind::Desert && Params.seed == 73u ? TEXT("kharis") : nullptr;
	const auto Map = World ? NatureMapOf(World) : nullptr;
	const bool bFits = Map && Map->fits(Params.radiusM);
	if (bFits) { RiversOf(Map, Params.radiusM, Params.seed, LoopsOf(World)); }
	return bFits;
}

bool APlanetActor::LayNature(const TCHAR* World)
{
	if (!Model.IsValid() || FParse::Param(FCommandLine::Get(), TEXT("PriorNature"))) { return false; }
	planet::NatureParams Params;
	if (!planet::natureOf(TCHAR_TO_UTF8(World), Params) || Params.seed != Model->params().seed) { return false; }
	// Woods with glades, reeds along the old river beds, scrub on cones and mounds: not yet the way of the world, only on request.
	// Dunes with crests and slip faces in the basins, bare ledges on the mountainsides above them: likewise.
	Params.greatDunes = FParse::Param(FCommandLine::Get(), TEXT("GreatDunes")) ? 1. : 0.; // (on by itself: SpaceGame.cpp)
	// Desert stones of all sizes in common fields with bare lanes between: likewise.
	Params.stoneHerds = FParse::Param(FCommandLine::Get(), TEXT("StoneHerds")) ? 1. : 0.;
	// Few stones in woods and on soil, sunk, mossy and dark; -PriorStones: groups of clean ones on every plain.
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorStones"))) { Params.soilHidesStones = 0.; }
	// Low open coasts with one waterline, a beach, dunes and a bar, not a belt of specks: likewise.
	if (FParse::Param(FCommandLine::Get(), TEXT("TrueShores"))) { Params.shores = 1.; }
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorPlains"))) { Params.plains = Params.flats = 0.; }
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorBumps"))) { Params.bumps = 0.; }
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorHills"))) { Params.hills = 0.; }
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorDraws"))) { Params.draws = 0.; }
	{ float Turf = 1.f; if (FParse::Value(FCommandLine::Get(), TEXT("-TurfRelief="), Turf) && FMath::IsFinite(Turf)) { Params.turf = FMath::Clamp(double(Turf), 0., 1.5); } }
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorOutcrops")) || !FPackageName::DoesPackageExist(TEXT("/Game/Planet/Rocks/SM_foot_c"))) { if (Params.outcrops > 0.) { Params.outcrops = 0.; Params.tors = .45; } }
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorOutcropSites"))) { Params.evenSites = false; }
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorWoodEdges"))) { Params.woodEdges = 0.; }
	// Made for woods18 all at once, and from the air the land looked worse than before. Each stays out until it has beaten the former picture by itself.
	if (!FParse::Param(FCommandLine::Get(), TEXT("GreenLedges"))) { Params.greenLedges = 0.; }
	// The meadows of Arden: tall stands and short flowery turf by turns, both closed (seen 25 Dec from standing height, from 5 to 30 m, in the wood and in fast low flight). -PriorTurfMix: the thin short
	// turf of before. (-TallMeadow= and -ThickTurf= set them by hand; ThickTurf=2 fills the lean patches up as well and frays the seams; 1 left dark soil and a mown edge between the two. -HeathTurf=1: turf between heather and bracken.)
	if (FCString::Stricmp(World, TEXT("arden")) == 0 && !FParse::Param(FCommandLine::Get(), TEXT("PriorTurfMix"))) { Params.tallMeadow = .6; Params.thickTurf = 2.; }
	{ float Heath = 0.f; if (FParse::Value(FCommandLine::Get(), TEXT("HeathTurf="), Heath) && FMath::IsFinite(Heath)) { Params.heathTurf = FMath::Clamp(double(Heath), 0., 1.); } }
	{ float Thick = 0.f; if (FParse::Value(FCommandLine::Get(), TEXT("ThickTurf="), Thick) && FMath::IsFinite(Thick)) { Params.thickTurf = FMath::Clamp(double(Thick), 0., 2.); } }
	// (Both not seen in the game yet: green grass among lush fern; tufts on bare rock only in its cracks.)
	{ float Fresh = 0.f; if (FParse::Value(FCommandLine::Get(), TEXT("FreshGrass="), Fresh) && FMath::IsFinite(Fresh)) { Params.freshGrass = FMath::Clamp(double(Fresh), 0., 1.); } }
	{ float Tufts = 1.f; if (FParse::Value(FCommandLine::Get(), TEXT("RockTufts="), Tufts) && FMath::IsFinite(Tufts)) { Params.rockTufts = FMath::Clamp(double(Tufts), 0., 1.); } }
	{ float Tall = 0.f; if (FParse::Value(FCommandLine::Get(), TEXT("TallMeadow="), Tall) && FMath::IsFinite(Tall)) { Params.tallMeadow = FMath::Clamp(double(Tall), 0., 1.); } }
	// (The thin straight plates on the river walls: turned and sunk, nothing else. -PriorSlabs: as before. Kharis' walls have not been looked at with it: there only with -SeatSlabs.)
	if (FParse::Param(FCommandLine::Get(), TEXT("SeatSlabs")) || (FCString::Stricmp(World, TEXT("arden")) == 0 && !FParse::Param(FCommandLine::Get(), TEXT("PriorSlabs")))) { Params.seatSlabs = 1.; }
	if (FParse::Param(FCommandLine::Get(), TEXT("FullFloor"))) { Params.fullFloor = 1.; } // (fewer bare patches in the woods; not seen in the game yet)
	if (FParse::Param(FCommandLine::Get(), TEXT("LavaPlants"))) { Params.lavaGrowth = 1.; } // (moss, heath and sedge on lava where it rains; not seen in the game yet)
	if (!FParse::Param(FCommandLine::Get(), TEXT("GorgeWalls"))) { Params.gorgeLedges = 0.; }
	if (!FParse::Param(FCommandLine::Get(), TEXT("Snowfields"))) { Params.snowfields = 0.; }
	if (!FParse::Param(FCommandLine::Get(), TEXT("MoreOutcrops")) && FCString::Strcmp(World, TEXT("arden")) == 0) { Params.outcrops = FMath::Min(Params.outcrops, .55); }
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorWoodAges"))) { Params.oldWoods = 0.; }
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorWoodFloor"))) { Params.gladeGrass = 0.; }
	if (FParse::Param(FCommandLine::Get(), TEXT("PriorRivers"))) { Params.priorRivers = true; }
	Params.riverLoops = LoopsOf(World);
	// Walls that carry their beds, ledges and blocks themselves (PlanetCliff.h) and not as rocks set into them.
	// (On Kharis; its forms for the other worlds have not been seen in the game yet: -RockWallsAll.)
	if (FParse::Param(FCommandLine::Get(), TEXT("RockWallsAll")) || (FParse::Param(FCommandLine::Get(), TEXT("RockWalls")) && FCString::Strcmp(World, TEXT("kharis")) == 0)) { Params.rockWalls = 1.; }
	const auto Map = NatureMapOf(World);
	if (!Map) { UE_LOG(LogTemp, Error, TEXT("[nature] %s MISSING: no readable map in Content/Terrain/Stamps"), World); return false; }
	const double Start = FPlatformTime::Seconds();
	const auto Rivers = RiversOf(Map, Model->params().radiusM, Model->params().seed, Params.riverLoops); // (waits if they are not all laid yet)
	if (!HasActiveStreamWork())
	{
		const_cast<planet::TerrainModel&>(*Model).setNature(Map, Params, Rivers);
	}
	else
	{
		const auto Updated = MakeShared<planet::TerrainModel, ESPMode::ThreadSafe>(*Model);
		Updated->setNature(Map, Params, Rivers);
		CommitUpdatedTerrainModel(Updated);
	}
	MakeSea(FPlanetVisualConfig(VisualConfig));
	const bool bLaid = Model->nature() != nullptr;
	if (bLaid) { UE_LOG(LogTemp, Display, TEXT("[nature] %s laid in %.2f ms"), World, (FPlatformTime::Seconds() - Start) * 1000.0); }
	else { UE_LOG(LogTemp, Error, TEXT("[nature] %s REFUSED: its map is for a radius of %.0f m, the ground has %.0f m"), World, Map->radiusM(), Model->radiusM()); }
	if (Model->lacksDunes()) { UE_LOG(LogTemp, Error, TEXT("[nature] %s MISSING: Content/Terrain/Stamps/Dunes/%s, older dunes are drawn"), World, Params.greatDunes > 0. ? Params.flats > 0. ? TEXT("crests2.pdune") : TEXT("crests.pdune") : TEXT("dunes.pdune")); }
	return bLaid;
}
