// Automation tests for Track E3 procedural city interior manifest loading, spatial grid indexing,
// planet-theme invariants, canonical elevators, and 30 m hysteresis interior streaming.
#if WITH_DEV_AUTOMATION_TESTS

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInterface.h"
#include "Misc/AutomationTest.h"
#include "SpaceCityInteriors.h"
#include "SpaceSite.h"

namespace
{
	struct FCityManifestExpectation
	{
		const TCHAR* Slug;
		const TCHAR* AliasSlug;
		const TCHAR* DisplayName;
		const TCHAR* ExpectedTheme;
		int32 MinBuildings;
		int32 MinFullShells;
		int32 MinCanonicalElevators;
		bool bForbidArdenGlass;
		int32 MinInteriorWalls;
		int32 MinInteriorDoors;
		int32 MinFurnitureProps;
	};

	const FCityManifestExpectation CityExpectations[] = {
		{TEXT("meridian_v11"),  TEXT("meridian_v2"),      TEXT("Port Meridian V11"), TEXT("temperate_metropolis"), 24000, 180, 140, false, 3000, 2000, 15000},
		{TEXT("mos_karran_v4"), TEXT("mos_karran_v2"),    TEXT("Mos Karran V4"),     TEXT("arid_frontier"),         2500, 140,  60, true,  1200, 1000,  8000},
		{TEXT("frostveil_v1"),  TEXT("vesper_frostveil"), TEXT("Frostveil Spire"),   TEXT("temperate_metropolis"),   350, 100,  50, false,    0,    0,     0},
		{TEXT("obsidian_v1"),   TEXT("cinder_obsidian"),  TEXT("Obsidian Forge"),    TEXT("temperate_metropolis"),   350, 100,  50, false,    0,    0,     0},
	};

	bool ContainsForbiddenArdenGlassToken(const FString& InText)
	{
		if (InText.IsEmpty())
		{
			return false;
		}
		const FString Lower = InText.ToLower();
		return Lower.Contains(TEXT("glass_turbolift"))
			|| Lower.Contains(TEXT("glass_elevator"))
			|| Lower.Contains(TEXT("mkl_glass"))
			|| Lower.Contains(TEXT("mkvm_exterior_glass"))
			|| Lower.Contains(TEXT("mktr_panoramic"))
			|| Lower.Contains(TEXT("arden_"));
	}

	int32 FindRepresentativeBuildingIndex(
		const FSpaceCityInteriorManifest& InManifest,
		const TArray<const TCHAR*>& InPreferredArchetypes)
	{
		// Prefer a Tier-2 full shell matching one of the requested archetypes.
		for (int32 Pass = 0; Pass < 2; ++Pass)
		{
			const bool bRequireFullShell = (Pass == 0);
			for (int32 BldgIdx = 0; BldgIdx < InManifest.Buildings.Num(); ++BldgIdx)
			{
				const FSpaceCityBuildingInterior& Bldg = InManifest.Buildings[BldgIdx];
				if (bRequireFullShell && !Bldg.bFullShell)
				{
					continue;
				}
				for (const TCHAR* Arch : InPreferredArchetypes)
				{
					if (Bldg.Archetype.Equals(Arch, ESearchCase::IgnoreCase))
					{
						return BldgIdx;
					}
				}
			}
		}
		return INDEX_NONE;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceCityInteriorsTest, "SpaceGame.Site.CityInteriors",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceCityInteriorsTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// -------------------------------------------------------------------------
	// 1. Load & validate ALL 4 planet cities via ResolveSidecarPath + LoadFromFile
	// -------------------------------------------------------------------------
	FSpaceCityInteriorManifest MeridianManifest;
	int32 TotalMatchedAcrossAllCities = 0;
	int32 TotalCanonicalElevatorsAcrossAllCities = 0;

	for (const FCityManifestExpectation& Exp : CityExpectations)
	{
		const FString Slug(Exp.Slug);
		const FString AliasSlug(Exp.AliasSlug);
		const FString DisplayName(Exp.DisplayName);

		const FString SidecarPath = FSpaceCityInteriorManifest::ResolveSidecarPath(Slug);
		TestFalse(FString::Printf(TEXT("%s: ResolveSidecarPath(%s) located sidecar JSON"), *DisplayName, *Slug),
			SidecarPath.IsEmpty());

		const FString AliasPath = FSpaceCityInteriorManifest::ResolveSidecarPath(AliasSlug);
		TestEqual(FString::Printf(TEXT("%s: alias ResolveSidecarPath(%s) resolves identically"), *DisplayName, *AliasSlug),
			AliasPath, SidecarPath);

		FSpaceCityInteriorManifest Manifest;
		FString LoadError;
		const bool bLoaded = Manifest.LoadFromFile(SidecarPath, &LoadError);
		TestTrue(FString::Printf(TEXT("%s: LoadFromFile succeeded (%s) [err=%s]"), *DisplayName, *SidecarPath, *LoadError),
			bLoaded);
		if (!bLoaded)
		{
			continue;
		}

		// Summary & validation invariants.
		TestFalse(FString::Printf(TEXT("%s: CityId populated"), *DisplayName), Manifest.CityId.IsEmpty());
		TestEqual(FString::Printf(TEXT("%s: PlanetTheme matches expected"), *DisplayName),
			Manifest.PlanetTheme, FString(Exp.ExpectedTheme));
		TestTrue(FString::Printf(TEXT("%s: validation.passed == true"), *DisplayName), Manifest.bValidationPassed);
		TestEqual(FString::Printf(TEXT("%s: 0 exterior protrusions"), *DisplayName), Manifest.ProtrusionCount, 0);
		TestTrue(FString::Printf(TEXT("%s: MaxProtrusionM == 0.0 (actual %.6f)"), *DisplayName, Manifest.MaxProtrusionM),
			FMath::Abs(Manifest.MaxProtrusionM) < 1.0e-6);
		TestTrue(FString::Printf(TEXT("%s: MaxFlushDoorwayErrM < 0.005 (actual %.6f)"), *DisplayName, Manifest.MaxFlushDoorwayErrM),
			Manifest.MaxFlushDoorwayErrM < 0.005);
		TestTrue(FString::Printf(TEXT("%s: BfsWalkabilityPct >= 99.9 (actual %.2f)"), *DisplayName, Manifest.BfsWalkabilityPct),
			Manifest.BfsWalkabilityPct >= 99.9);

		// Building, shell, and elevator counts.
		TestEqual(FString::Printf(TEXT("%s: TotalUnits == Buildings.Num()"), *DisplayName),
			Manifest.TotalUnits, Manifest.Buildings.Num());
		TestTrue(FString::Printf(TEXT("%s: matched buildings >= %d (actual %d)"), *DisplayName, Exp.MinBuildings, Manifest.Buildings.Num()),
			Manifest.Buildings.Num() >= Exp.MinBuildings);
		TestTrue(FString::Printf(TEXT("%s: TotalShells > 0 (actual %d)"), *DisplayName, Manifest.TotalShells),
			Manifest.TotalShells > 0);
		TestTrue(FString::Printf(TEXT("%s: FullShellCount >= %d (actual %d)"), *DisplayName, Exp.MinFullShells, Manifest.FullShellCount),
			Manifest.FullShellCount >= Exp.MinFullShells);
		TestTrue(FString::Printf(TEXT("%s: ElevatorCount >= %d (actual %d)"), *DisplayName, Exp.MinCanonicalElevators, Manifest.ElevatorCount),
			Manifest.ElevatorCount >= Exp.MinCanonicalElevators);
		TestEqual(FString::Printf(TEXT("%s: CanonicalElevators.Num() == ElevatorCount"), *DisplayName),
			Manifest.CanonicalElevators.Num(), Manifest.ElevatorCount);
		TestTrue(FString::Printf(TEXT("%s: 64 m spatial grid populated (%d cells)"), *DisplayName, Manifest.GridCellCount()),
			Manifest.GridCellCount() > 0);

		// Verify top-level canonical elevators parsed cleanly.
		int32 InvalidCanonicalElevators = 0;
		int32 ForbiddenGlassElevators = 0;
		for (const FSpaceCityInteriorElevatorRef& Elev : Manifest.CanonicalElevators)
		{
			bool bAscendingStops = Elev.StopsZM.Num() >= 2;
			for (int32 StopIdx = 1; StopIdx < Elev.StopsZM.Num(); ++StopIdx)
			{
				if (Elev.StopsZM[StopIdx] <= Elev.StopsZM[StopIdx - 1])
				{
					bAscendingStops = false;
					break;
				}
			}

			const bool bElevValid = !Elev.ShaftId.IsEmpty()
				&& Elev.Domain == TEXT("building")
				&& !Elev.Style.IsEmpty()
				&& Elev.SpeedMps > 0.0
				&& bAscendingStops
				&& Elev.CabStaticMeshPath.StartsWith(TEXT("/Game/"));
			if (!bElevValid)
			{
				++InvalidCanonicalElevators;
			}

			if (Exp.bForbidArdenGlass
				&& (ContainsForbiddenArdenGlassToken(Elev.Style) || ContainsForbiddenArdenGlassToken(Elev.CabStaticMeshPath)))
			{
				++ForbiddenGlassElevators;
			}
		}
		TestEqual(FString::Printf(TEXT("%s: 0 invalid canonical elevators"), *DisplayName), InvalidCanonicalElevators, 0);

		// Verify every matched building (Tier-1 seed and Tier-2 full shell) + planet-theme hygiene.
		int32 CountedFullShells = 0;
		int32 CountedBuildingElevators = 0;
		int32 InvalidDoorways = 0;
		int32 InvalidRooms = 0;
		int32 ForbiddenArdenGlassHits = 0;

		for (const FSpaceCityBuildingInterior& Bldg : Manifest.Buildings)
		{
			const bool bDoorValid = Bldg.StreetDoorway.FlushErrorM < 0.005
				&& !Bldg.StreetDoorway.PortalKind.IsEmpty()
				&& FVector2D(Bldg.StreetDoorway.OutwardNormal.X, Bldg.StreetDoorway.OutwardNormal.Y).SizeSquared() > 0.25;
			if (!bDoorValid)
			{
				++InvalidDoorways;
			}

			if (Exp.bForbidArdenGlass)
			{
				if (ContainsForbiddenArdenGlassToken(Bldg.Archetype)
					|| ContainsForbiddenArdenGlassToken(Bldg.Theme)
					|| ContainsForbiddenArdenGlassToken(Bldg.MaterialPalette)
					|| ContainsForbiddenArdenGlassToken(Bldg.ElevatorStyle)
					|| ContainsForbiddenArdenGlassToken(Bldg.ElevatorCabMeshPath))
				{
					++ForbiddenArdenGlassHits;
				}
			}

			if (Bldg.bFullShell)
			{
				++CountedFullShells;
				if (Bldg.Rooms.IsEmpty())
				{
					++InvalidRooms;
				}
				for (const FSpaceCityInteriorRoom& Room : Bldg.Rooms)
				{
					if (Room.RoomId.IsEmpty() || Room.Role.IsEmpty() || !Room.LocalBoundsM.IsValid)
					{
						++InvalidRooms;
					}
					if (Exp.bForbidArdenGlass
						&& (ContainsForbiddenArdenGlassToken(Room.StaticMeshPath)
							|| ContainsForbiddenArdenGlassToken(Room.MaterialPalette)))
					{
						++ForbiddenArdenGlassHits;
					}
				}

				for (const FSpaceCityInteriorWall& Wall : Bldg.InteriorWalls)
				{
					if (Exp.bForbidArdenGlass && Wall.WallType.Contains(TEXT("glass"), ESearchCase::IgnoreCase))
					{
						++ForbiddenArdenGlassHits;
					}
				}

				for (const FSpaceCityInteriorElevatorRef& BldgElev : Bldg.Elevators)
				{
					++CountedBuildingElevators;
					if (Exp.bForbidArdenGlass
						&& (ContainsForbiddenArdenGlassToken(BldgElev.Style)
							|| ContainsForbiddenArdenGlassToken(BldgElev.CabStaticMeshPath)))
					{
						++ForbiddenArdenGlassHits;
					}
				}
			}
		}

		TestEqual(FString::Printf(TEXT("%s: FullShellCount matches parsed full shells"), *DisplayName),
			CountedFullShells, Manifest.FullShellCount);
		TestEqual(FString::Printf(TEXT("%s: sum(Building.Elevators) == CanonicalElevators.Num()"), *DisplayName),
			CountedBuildingElevators, Manifest.CanonicalElevators.Num());
		TestEqual(FString::Printf(TEXT("%s: 0 invalid flush street doorways"), *DisplayName), InvalidDoorways, 0);
		TestEqual(FString::Printf(TEXT("%s: 0 invalid full-shell rooms"), *DisplayName), InvalidRooms, 0);
		if (Exp.MinInteriorWalls > 0)
		{
			TestTrue(FString::Printf(TEXT("%s: Track Q2 architectural partition walls >= %d (actual %d)"), *DisplayName, Exp.MinInteriorWalls, Manifest.TotalInteriorWalls),
				Manifest.TotalInteriorWalls >= Exp.MinInteriorWalls);
			TestTrue(FString::Printf(TEXT("%s: Track Q2 framed interior doors >= %d (actual %d)"), *DisplayName, Exp.MinInteriorDoors, Manifest.TotalInteriorDoors),
				Manifest.TotalInteriorDoors >= Exp.MinInteriorDoors);
			TestTrue(FString::Printf(TEXT("%s: Track Q2 CSP furniture props >= %d (actual %d)"), *DisplayName, Exp.MinFurnitureProps, Manifest.TotalFurnitureProps),
				Manifest.TotalFurnitureProps >= Exp.MinFurnitureProps);
		}

		if (Exp.bForbidArdenGlass)
		{
			TestEqual(FString::Printf(TEXT("%s (arid_frontier): 0 Arden glass / glass_turbolift in canonical elevators"), *DisplayName),
				ForbiddenGlassElevators, 0);
			TestEqual(FString::Printf(TEXT("%s (arid_frontier): 0 Arden glass / glass_turbolift across all %d buildings, rooms, walls, and lifts"), *DisplayName, Manifest.Buildings.Num()),
				ForbiddenArdenGlassHits, 0);
		}

		TotalMatchedAcrossAllCities += Manifest.Buildings.Num();
		TotalCanonicalElevatorsAcrossAllCities += Manifest.CanonicalElevators.Num();

		if (Slug == TEXT("meridian_v11"))
		{
			MeridianManifest = MoveTemp(Manifest);
		}
	}

	TestTrue(TEXT("Legacy monolithic 'meridian' slug does NOT auto-bind V2 city interior sidecar"),
		FSpaceCityInteriorManifest::ResolveSidecarPath(TEXT("meridian")).IsEmpty());

	TestTrue(FString::Printf(TEXT("Total matched building interiors across 4 planet cities >= 10,000 (actual %d)"), TotalMatchedAcrossAllCities),
		TotalMatchedAcrossAllCities >= 10000);
	TestTrue(FString::Printf(TEXT("Total canonical building elevators across 4 planet cities >= 250 (actual %d)"), TotalCanonicalElevatorsAcrossAllCities),
		TotalCanonicalElevatorsAcrossAllCities >= 250);

	if (MeridianManifest.Buildings.IsEmpty())
	{
		AddError(TEXT("Port Meridian V10 manifest failed to load; skipping spatial & streaming tests."));
		return false;
	}

	// -------------------------------------------------------------------------
	// 2. Verify 64 m 2D Spatial Grid QueryRadius Exactness & Sorting
	// -------------------------------------------------------------------------
	{
		const FSpaceCityBuildingInterior& SampleBldg = MeridianManifest.Buildings[0];
		const FSpaceCityBuildingInterior* LookedUp = MeridianManifest.FindBuildingById(SampleBldg.BuildingId);
		TestNotNull(TEXT("FindBuildingById locates valid building"), LookedUp);
		if (LookedUp)
		{
			TestEqual(TEXT("FindBuildingById returns exact matching BuildingId"), LookedUp->BuildingId, SampleBldg.BuildingId);
		}
		TestTrue(TEXT("FindBuildingById returns nullptr for nonexistent id"),
			MeridianManifest.FindBuildingById(TEXT("__nonexistent_city_building_id__")) == nullptr);

		const FVector ProbePosM = SampleBldg.WorldCenterM;
		const double ProbeRadiusM = 120.0;
		TArray<int32> GridResults;
		MeridianManifest.QueryRadius(ProbePosM, ProbeRadiusM, GridResults, 0);

		// Independent brute-force scan across all 9,220 Port Meridian buildings.
		int32 BruteForceCount = 0;
		const double ProbeRadiusSq = ProbeRadiusM * ProbeRadiusM;
		for (int32 BldgIdx = 0; BldgIdx < MeridianManifest.Buildings.Num(); ++BldgIdx)
		{
			if (FVector::DistSquared2D(ProbePosM, MeridianManifest.Buildings[BldgIdx].WorldCenterM) <= ProbeRadiusSq)
			{
				++BruteForceCount;
			}
		}

		TestEqual(TEXT("QueryRadius count matches brute-force scan over all 9,220 Port Meridian buildings"),
			GridResults.Num(), BruteForceCount);
		TestTrue(TEXT("QueryRadius returns >= 1 building at building center"), GridResults.Num() >= 1);

		bool bSortedNearestFirst = true;
		double PrevDistSq = -1.0;
		for (const int32 ResIdx : GridResults)
		{
			const double CurDistSq = FVector::DistSquared2D(ProbePosM, MeridianManifest.Buildings[ResIdx].WorldCenterM);
			if (CurDistSq < PrevDistSq - 1.0e-6)
			{
				bSortedNearestFirst = false;
				break;
			}
			PrevDistSq = CurDistSq;
		}
		TestTrue(TEXT("QueryRadius results are strictly sorted nearest-first"), bSortedNearestFirst);

		TArray<int32> CappedResults;
		MeridianManifest.QueryRadius(ProbePosM, ProbeRadiusM, CappedResults, 5);
		TestTrue(TEXT("QueryRadius respects MaxResults cap (<= 5)"), CappedResults.Num() <= 5);
		if (CappedResults.Num() > 0 && GridResults.Num() >= CappedResults.Num())
		{
			TestEqual(TEXT("QueryRadius capped prefix matches nearest entry"), CappedResults[0], GridResults[0]);
		}
	}

	// -------------------------------------------------------------------------
	// 3. Port Meridian V10 Simulated Player Walk (Civic Core -> Market -> Alley -> Freight Yard)
	//    + Flush Street Doorway Snapping + Active Budget Enforcement
	// -------------------------------------------------------------------------
	const int32 CivicIdx = FindRepresentativeBuildingIndex(
		MeridianManifest, {TEXT("luxury_civic_tower"), TEXT("civic_research_pavilion")});
	const int32 MarketIdx = FindRepresentativeBuildingIndex(
		MeridianManifest, {TEXT("market_shopfront_and_flat"), TEXT("luxury_boutique_galleria")});
	const int32 AlleyIdx = FindRepresentativeBuildingIndex(
		MeridianManifest, {TEXT("underworld_alley_tenement"), TEXT("chop_shop_salvage_den"), TEXT("seedy_dive_cantina_cellar")});
	const int32 FreightIdx = FindRepresentativeBuildingIndex(
		MeridianManifest, {TEXT("industrial_workshop_bay"), TEXT("foundry_worker_canteen")});

	TestTrue(TEXT("Found representative Port Meridian civic core building"), CivicIdx != INDEX_NONE);
	TestTrue(TEXT("Found representative Port Meridian market building"), MarketIdx != INDEX_NONE);
	TestTrue(TEXT("Found representative Port Meridian underworld alley building"), AlleyIdx != INDEX_NONE);
	TestTrue(TEXT("Found representative Port Meridian freight yard building"), FreightIdx != INDEX_NONE);

	if (CivicIdx == INDEX_NONE || MarketIdx == INDEX_NONE || AlleyIdx == INDEX_NONE || FreightIdx == INDEX_NONE)
	{
		return false;
	}

	const TArray<int32> WaypointIndices = {CivicIdx, MarketIdx, AlleyIdx, FreightIdx};
	const TArray<const TCHAR*> WaypointNames = {TEXT("Civic Core"), TEXT("Market"), TEXT("Alley"), TEXT("Freight Yard")};

	// Verify FindNearestDoorway snaps directly to flush street portals at all 4 district waypoints.
	for (int32 WpIdx = 0; WpIdx < WaypointIndices.Num(); ++WpIdx)
	{
		const FSpaceCityBuildingInterior& TargetBldg = MeridianManifest.Buildings[WaypointIndices[WpIdx]];
		const FVector DoorPosM = TargetBldg.StreetDoorway.WorldPosM;
		double SnapDistM = 999.0;
		const FSpaceCityBuildingInterior* Snapped = MeridianManifest.FindNearestDoorway(DoorPosM, 5.0, &SnapDistM);
		TestNotNull(*FString::Printf(TEXT("FindNearestDoorway snaps at %s portal (%s)"), WaypointNames[WpIdx], *TargetBldg.BuildingId),
			Snapped);
		if (Snapped)
		{
			TestTrue(FString::Printf(TEXT("%s doorway snap distance < 0.01 m (actual %.6f m)"), WaypointNames[WpIdx], SnapDistM),
				SnapDistM < 0.01);
			TestTrue(FString::Printf(TEXT("%s snapped doorway FlushErrorM < 0.005 m (actual %.6f m)"), WaypointNames[WpIdx], Snapped->StreetDoorway.FlushErrorM),
				Snapped->StreetDoorway.FlushErrorM < 0.005);
			TestFalse(FString::Printf(TEXT("%s snapped doorway PortalKind populated"), WaypointNames[WpIdx]),
				Snapped->StreetDoorway.PortalKind.IsEmpty());
		}
	}

	// Walk smoothly across all 4 Port Meridian districts.
	FSpaceCityInteriorStreamer Streamer;
	TestEqual(TEXT("Default streamer LoadRadiusM == 85.0"), Streamer.LoadRadiusM, 85.0);
	TestEqual(TEXT("Default streamer UnloadRadiusM == 115.0"), Streamer.UnloadRadiusM, 115.0);
	TestEqual(TEXT("Default streamer MaxActiveBuildings == 12"), Streamer.MaxActiveBuildings, 12);

	TSet<int32> ShadowActiveSet;
	bool bBudgetAlwaysRespected = true;
	bool bZeroDeltaOverlap = true;
	bool bShadowAlwaysMatches = true;
	bool bLoadsWithinRadius = true;
	int32 TotalLoadsObserved = 0;
	int32 TotalUnloadsObserved = 0;

	const int32 StepsPerLeg = 12;
	for (int32 LegIdx = 0; LegIdx < WaypointIndices.Num() - 1; ++LegIdx)
	{
		const FVector FromPosM = MeridianManifest.Buildings[WaypointIndices[LegIdx]].StreetDoorway.WorldPosM;
		const FVector ToPosM = MeridianManifest.Buildings[WaypointIndices[LegIdx + 1]].StreetDoorway.WorldPosM;

		const int32 StartStep = (LegIdx == 0) ? 0 : 1;
		for (int32 StepIdx = StartStep; StepIdx <= StepsPerLeg; ++StepIdx)
		{
			const double Alpha = static_cast<double>(StepIdx) / static_cast<double>(StepsPerLeg);
			const FVector PlayerPosM = FMath::Lerp(FromPosM, ToPosM, Alpha);
			const FSpaceCityInteriorStreamer::FStreamDelta Delta = Streamer.UpdatePlayerPosition(MeridianManifest, PlayerPosM);

			TotalLoadsObserved += Delta.LoadIndices.Num();
			TotalUnloadsObserved += Delta.UnloadIndices.Num();

			if (Streamer.ActiveIndices().Num() > Streamer.MaxActiveBuildings)
			{
				bBudgetAlwaysRespected = false;
			}

			for (const int32 UnloadIdx : Delta.UnloadIndices)
			{
				if (Delta.LoadIndices.Contains(UnloadIdx))
				{
					bZeroDeltaOverlap = false;
				}
				ShadowActiveSet.Remove(UnloadIdx);
			}
			for (const int32 LoadIdx : Delta.LoadIndices)
			{
				const double Dist2D = FVector::Dist2D(PlayerPosM, MeridianManifest.Buildings[LoadIdx].WorldCenterM);
				if (Dist2D > Streamer.LoadRadiusM + 1.0e-3)
				{
					bLoadsWithinRadius = false;
				}
				ShadowActiveSet.Add(LoadIdx);
			}

			if (ShadowActiveSet.Num() != Streamer.ActiveIndices().Num())
			{
				bShadowAlwaysMatches = false;
			}
			else
			{
				for (const int32 ActiveIdx : Streamer.ActiveIndices())
				{
					if (!ShadowActiveSet.Contains(ActiveIdx))
					{
						bShadowAlwaysMatches = false;
						break;
					}
				}
			}
		}
	}

	TestTrue(TEXT("Simulated Port Meridian walk never exceeds MaxActiveBuildings (12)"), bBudgetAlwaysRespected);
	TestTrue(TEXT("Simulated Port Meridian walk has 0 Load/Unload delta overlaps"), bZeroDeltaOverlap);
	TestTrue(TEXT("Simulated Port Meridian walk delta stream maintains exact ActiveIndices() parity"), bShadowAlwaysMatches);
	TestTrue(TEXT("Simulated Port Meridian walk only loads buildings within LoadRadiusM (85 m)"), bLoadsWithinRadius);
	TestTrue(FString::Printf(TEXT("Simulated Port Meridian walk streamed buildings in (loads=%d)"), TotalLoadsObserved),
		TotalLoadsObserved > 0);
	TestTrue(FString::Printf(TEXT("Simulated Port Meridian walk cleanly unloaded departed buildings (unloads=%d)"), TotalUnloadsObserved),
		TotalUnloadsObserved > 0);

	// -------------------------------------------------------------------------
	// 4. Verify Strict 30 m Hysteresis Band (85 m .. 115 m) Zero-Thrash Guarantee
	//    on Port Meridian's Outermost Max-X Edge Building + Vertical Elevator Invariance
	// -------------------------------------------------------------------------
	int32 EdgeBuildingIdx = 0;
	for (int32 BldgIdx = 1; BldgIdx < MeridianManifest.Buildings.Num(); ++BldgIdx)
	{
		if (MeridianManifest.Buildings[BldgIdx].WorldCenterM.X > MeridianManifest.Buildings[EdgeBuildingIdx].WorldCenterM.X)
		{
			EdgeBuildingIdx = BldgIdx;
		}
	}

	const FVector EdgeCenterM = MeridianManifest.Buildings[EdgeBuildingIdx].WorldCenterM;
	Streamer.Reset();
	TestEqual(TEXT("Streamer.Reset() clears ActiveIndices() to 0"), Streamer.ActiveIndices().Num(), 0);

	// 4A. Enter directly at EdgeCenterM -> EdgeBuildingIdx loads cleanly.
	{
		const FSpaceCityInteriorStreamer::FStreamDelta EnterDelta = Streamer.UpdatePlayerPosition(MeridianManifest, EdgeCenterM);
		TestTrue(TEXT("Edge building loads when player stands at its center"),
			EnterDelta.LoadIndices.Contains(EdgeBuildingIdx) && Streamer.IsActive(EdgeBuildingIdx));
	}

	// 4B. Vertical elevator ride invariance: rising +200 m in Z inside the building causes 0 unloads.
	{
		const FSpaceCityInteriorStreamer::FStreamDelta VerticalDelta =
			Streamer.UpdatePlayerPosition(MeridianManifest, EdgeCenterM + FVector(0.0, 0.0, 200.0));
		TestEqual(TEXT("Vertical ascent (+200 m Z) inside tower causes 0 unloads"), VerticalDelta.UnloadIndices.Num(), 0);
		TestEqual(TEXT("Vertical ascent (+200 m Z) inside tower causes 0 loads"), VerticalDelta.LoadIndices.Num(), 0);
		TestTrue(TEXT("Edge building remains active during vertical ascent"), Streamer.IsActive(EdgeBuildingIdx));
	}

	// 4C. Walk outward to +112 m (inside 85..115 m hysteresis band; sole remaining building <= 115 m).
	{
		Streamer.UpdatePlayerPosition(MeridianManifest, EdgeCenterM + FVector(112.0, 0.0, 0.0));
		TestTrue(TEXT("Edge building remains active at +112 m (inside 85..115 m hysteresis band)"),
			Streamer.IsActive(EdgeBuildingIdx));
	}

	// 4D. Oscillate repeatedly inside the 30 m hysteresis band (+90 m .. +112 m): MUST produce 0 loads & 0 unloads.
	{
		const double BandOffsetsM[] = {90.0, 112.0, 95.0, 108.0, 92.0, 110.0};
		int32 ThrashLoads = 0;
		int32 ThrashUnloads = 0;
		bool bEdgeStayedActive = true;

		for (const double OffsetM : BandOffsetsM)
		{
			const FSpaceCityInteriorStreamer::FStreamDelta BandDelta =
				Streamer.UpdatePlayerPosition(MeridianManifest, EdgeCenterM + FVector(OffsetM, 0.0, 0.0));
			ThrashLoads += BandDelta.LoadIndices.Num();
			ThrashUnloads += BandDelta.UnloadIndices.Num();
			if (!Streamer.IsActive(EdgeBuildingIdx))
			{
				bEdgeStayedActive = false;
			}
		}
		TestEqual(TEXT("Zero spurious loads while oscillating inside 85..115 m hysteresis band"), ThrashLoads, 0);
		TestEqual(TEXT("Zero spurious unloads while oscillating inside 85..115 m hysteresis band"), ThrashUnloads, 0);
		TestTrue(TEXT("Edge building stays active across entire 85..115 m hysteresis oscillation"), bEdgeStayedActive);
	}

	// 4E. Step past UnloadRadiusM (115 m) to +125 m -> clean unload to 0 active buildings.
	{
		const FSpaceCityInteriorStreamer::FStreamDelta ExitDelta =
			Streamer.UpdatePlayerPosition(MeridianManifest, EdgeCenterM + FVector(125.0, 0.0, 0.0));
		TestTrue(TEXT("Edge building cleanly unloads at +125 m (> 115 m UnloadRadiusM)"),
			ExitDelta.UnloadIndices.Contains(EdgeBuildingIdx) && !Streamer.IsActive(EdgeBuildingIdx));
		TestEqual(TEXT("Zero active buildings remain beyond +125 m from city edge"), Streamer.ActiveIndices().Num(), 0);
	}

	// 4F. Re-enter the 85..115 m hysteresis band from outside (+110 -> +95 -> +105 -> +88 m):
	//     MUST NOT prematurely reload until distance <= 85 m LoadRadiusM.
	{
		const double ApproachOffsetsM[] = {110.0, 95.0, 105.0, 88.0};
		int32 PrematureLoads = 0;
		for (const double OffsetM : ApproachOffsetsM)
		{
			const FSpaceCityInteriorStreamer::FStreamDelta ApproachDelta =
				Streamer.UpdatePlayerPosition(MeridianManifest, EdgeCenterM + FVector(OffsetM, 0.0, 0.0));
			PrematureLoads += ApproachDelta.LoadIndices.Num();
		}
		TestEqual(TEXT("Zero premature reloads approaching from outside into 85..115 m band"), PrematureLoads, 0);
		TestFalse(TEXT("Edge building remains unloaded at +88 m (> 85 m LoadRadiusM)"), Streamer.IsActive(EdgeBuildingIdx));
	}

	// 4G. Cross inside LoadRadiusM (85 m) at +75 m -> edge building loads back in cleanly.
	{
		const FSpaceCityInteriorStreamer::FStreamDelta ReenterDelta =
			Streamer.UpdatePlayerPosition(MeridianManifest, EdgeCenterM + FVector(75.0, 0.0, 0.0));
		TestTrue(TEXT("Edge building cleanly reloads at +75 m (<= 85 m LoadRadiusM)"),
			ReenterDelta.LoadIndices.Contains(EdgeBuildingIdx) && Streamer.IsActive(EdgeBuildingIdx));
	}

	// 4H. Move far outside city (+300 m) -> clean total unload & null FindNearestDoorway.
	{
		const FVector FarAirspaceM = EdgeCenterM + FVector(300.0, 0.0, 0.0);
		Streamer.UpdatePlayerPosition(MeridianManifest, FarAirspaceM);
		TestEqual(TEXT("Zero active buildings when +300 m outside Port Meridian"), Streamer.ActiveIndices().Num(), 0);
		TestTrue(TEXT("FindNearestDoorway returns nullptr +300 m outside city with 5 m max range"),
			MeridianManifest.FindNearestDoorway(FarAirspaceM, 5.0) == nullptr);
	}

	return true;
}

namespace
{
	struct FScopedCityInteriorTestWorld
	{
		UWorld* World = nullptr;
		TArray<ASpaceSite*> SpawnedSites;

		FScopedCityInteriorTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false);
		}

		ASpaceSite* SpawnSite(const FTransform& Transform = FTransform::Identity)
		{
			if (!World)
			{
				return nullptr;
			}
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* Site = World->SpawnActor<ASpaceSite>(ASpaceSite::StaticClass(), Transform, Params);
			if (Site)
			{
				SpawnedSites.Add(Site);
			}
			return Site;
		}

		void DestroySite(ASpaceSite* Site)
		{
			if (IsValid(Site))
			{
				Site->Destroy();
			}
			SpawnedSites.Remove(Site);
		}

		~FScopedCityInteriorTestWorld()
		{
			for (ASpaceSite* Site : SpawnedSites)
			{
				if (IsValid(Site))
				{
					Site->Destroy();
				}
			}
			SpawnedSites.Reset();
			if (World)
			{
				World->RemoveFromRoot();
				World->DestroyWorld(false);
				World = nullptr;
			}
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceCityInteriorStreamingRuntimeTest, "SpaceGame.Site.CityInteriorStreamingRuntime",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceCityInteriorStreamingRuntimeTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// a. Create transient test UWorld (same UE 5.8 Linux Clang pattern as SpaceElevatorTest / SpaceShipV6Test).
	FScopedCityInteriorTestWorld TestWorld;
	TestNotNull(TEXT("Transient city interior runtime test world created"), TestWorld.World);
	if (!TestWorld.World)
	{
		return false;
	}

	// b. Spawn ASpaceSite on a tilted planetary frame, load meridian_v11 manifest, verify 28/45 m & 10-building defaults.
	const FTransform MeridianFrame(FRotator(6.0, -32.0, 4.0), FVector(18000.0, -9500.0, 1200.0));
	ASpaceSite* MeridianSite = TestWorld.SpawnSite(MeridianFrame);
	TestNotNull(TEXT("Spawned ASpaceSite for meridian_v11 runtime streaming"), MeridianSite);
	if (!MeridianSite)
	{
		return false;
	}

	TestTrue(TEXT("ASpaceSite::LoadCityInteriorManifest(meridian_v11, true) succeeded"),
		MeridianSite->LoadCityInteriorManifest(TEXT("meridian_v11"), true));
	TestTrue(TEXT("ASpaceSite::HasCityInteriorManifest() == true"), MeridianSite->HasCityInteriorManifest());
	TestEqual(TEXT("Default runtime LoadRadiusM == 28.0"),
		MeridianSite->CityInteriorStreamerState().LoadRadiusM, 28.0);
	TestEqual(TEXT("Default runtime UnloadRadiusM == 45.0"),
		MeridianSite->CityInteriorStreamerState().UnloadRadiusM, 45.0);
	TestEqual(TEXT("Default runtime MaxActiveBuildings == 10"),
		MeridianSite->CityInteriorStreamerState().MaxActiveBuildings, 10);
	TestEqual(TEXT("Initial ActiveStreamedBuildingCount() == 0 before viewer approach"),
		MeridianSite->ActiveStreamedBuildingCount(), 0);
	TestEqual(TEXT("Initial ActiveStreamedComponentCount() == 0 before viewer approach"),
		MeridianSite->ActiveStreamedComponentCount(), 0);
	TestTrue(FString::Printf(TEXT("MeridianSite hydrated canonical sidecar elevators >= 100 (actual %d)"),
			MeridianSite->Elevators().Num()),
		MeridianSite->Elevators().Num() >= 100);

	const FSpaceCityInteriorManifest& MeridianManifest = MeridianSite->CityInteriors();

	// Verify LocalOriginM aligns with InteriorWalls to < 0.02 m across ALL Meridian Tier-2 shells (including off-center units!).
	{
		int32 CheckedShells = 0;
		int32 OffCenterShells = 0;
		int32 MissingOriginShells = 0;
		double MaxWallOriginErrM = 0.0;
		for (const FSpaceCityBuildingInterior& Bldg : MeridianManifest.Buildings)
		{
			if (!Bldg.bFullShell)
			{
				continue;
			}
			++CheckedShells;
			if (!Bldg.bHasLocalOrigin)
			{
				++MissingOriginShells;
			}
			if (FVector::Dist2D(Bldg.LocalOriginM, Bldg.WorldCenterM) > 0.05)
			{
				++OffCenterShells;
			}
			for (const FSpaceCityInteriorWall& Wall : Bldg.InteriorWalls)
			{
				const bool bAxisX = Wall.Axis.Equals(TEXT("X"), ESearchCase::IgnoreCase);
				const FVector LocalStartM = bAxisX
					? FVector(Wall.SpanMinM, Wall.FixedCoordM, Wall.Z0M)
					: FVector(Wall.FixedCoordM, Wall.SpanMinM, Wall.Z0M);
				const double ErrM = FVector::Dist(Bldg.BuildingLocalToSiteM(LocalStartM), Wall.WorldStartM);
				MaxWallOriginErrM = FMath::Max(MaxWallOriginErrM, ErrM);
			}
		}
		TestEqual(TEXT("All Meridian V11 Tier-2 shells have bHasLocalOrigin == true"), MissingOriginShells, 0);
		TestTrue(FString::Printf(TEXT("Meridian V11 exercises off-center multi-unit shells >= 100 (actual %d/%d)"),
				OffCenterShells, CheckedShells),
			OffCenterShells >= 100);
		TestTrue(FString::Printf(TEXT("Meridian V11 LocalOriginM wall alignment max error < 0.02 m across %d shells (actual %.6f m)"),
				CheckedShells, MaxWallOriginErrM),
			MaxWallOriginErrM < 0.02);
	}

	// c. Pick a real Tier-2 full-shell building with InteriorWalls.Num() > 0 && Props.Num() > 10.
	//    Prefer one that has an open 36 m hysteresis probe direction with zero budget-pressure eviction.
	int32 TargetBldgIdx = INDEX_NONE;
	FVector BestHysteresisDir(1.0, 0.0, 0.0);
	bool bFoundZeroUnloadDir = false;

	for (int32 BldgIdx = 0; BldgIdx < MeridianManifest.Buildings.Num(); ++BldgIdx)
	{
		const FSpaceCityBuildingInterior& Cand = MeridianManifest.Buildings[BldgIdx];
		if (!Cand.bFullShell || Cand.InteriorWalls.IsEmpty() || Cand.Props.Num() <= 10)
		{
			continue;
		}
		if (TargetBldgIdx == INDEX_NONE)
		{
			TargetBldgIdx = BldgIdx;
		}

		TArray<int32> InitialNearby;
		MeridianManifest.QueryRadius(Cand.WorldCenterM, 28.0, InitialNearby, 10);
		for (int32 DirIdx = 0; DirIdx < 16; ++DirIdx)
		{
			const double AngleRad = static_cast<double>(DirIdx) * (2.0 * PI / 16.0);
			const FVector Dir(FMath::Cos(AngleRad), FMath::Sin(AngleRad), 0.0);
			const FVector Probe36M = Cand.WorldCenterM + Dir * 36.0;

			bool bAllInitialWithinUnload = true;
			for (const int32 InitIdx : InitialNearby)
			{
				if (FVector::Dist2D(Probe36M, MeridianManifest.Buildings[InitIdx].WorldCenterM) > 45.0)
				{
					bAllInitialWithinUnload = false;
					break;
				}
			}
			if (!bAllInitialWithinUnload)
			{
				continue;
			}

			TArray<int32> ProbeNearby;
			MeridianManifest.QueryRadius(Probe36M, 28.0, ProbeNearby, 0);
			TSet<int32> UnionSet;
			for (const int32 Idx : InitialNearby)
			{
				UnionSet.Add(Idx);
			}
			for (const int32 Idx : ProbeNearby)
			{
				UnionSet.Add(Idx);
			}
			if (UnionSet.Num() <= 10)
			{
				TargetBldgIdx = BldgIdx;
				BestHysteresisDir = Dir;
				bFoundZeroUnloadDir = true;
				break;
			}
		}
		if (bFoundZeroUnloadDir)
		{
			break;
		}
	}

	TestTrue(TEXT("Located real Tier-2 full-shell building with InteriorWalls > 0 and Props > 10"),
		TargetBldgIdx != INDEX_NONE);
	if (TargetBldgIdx == INDEX_NONE)
	{
		TestWorld.DestroySite(MeridianSite);
		return false;
	}

	const FSpaceCityBuildingInterior& TargetBldg = MeridianManifest.Buildings[TargetBldgIdx];
	TestTrue(FString::Printf(TEXT("Selected Tier-2 shell '%s' has walls=%d > 0 and props=%d > 10"),
			*TargetBldg.BuildingId, TargetBldg.InteriorWalls.Num(), TargetBldg.Props.Num()),
		TargetBldg.bFullShell && TargetBldg.InteriorWalls.Num() > 0 && TargetBldg.Props.Num() > 10);

	// d. Approach building center -> assert ActiveStreamedBuildingCount() >= 1 && ActiveStreamedComponentCount() >= 25.
	const FSpaceCityInteriorStreamer::FStreamDelta EnterDelta =
		MeridianSite->UpdateCityInteriorStreaming(MeridianSite->ToWorld(TargetBldg.WorldCenterM));
	TestTrue(TEXT("Approaching Tier-2 building center loads target building"),
		EnterDelta.LoadIndices.Contains(TargetBldgIdx)
		&& MeridianSite->CityInteriorStreamerState().IsActive(TargetBldgIdx));
	TestTrue(FString::Printf(TEXT("ActiveStreamedBuildingCount() >= 1 on approach (actual %d)"),
			MeridianSite->ActiveStreamedBuildingCount()),
		MeridianSite->ActiveStreamedBuildingCount() >= 1);
	TestTrue(FString::Printf(TEXT("ActiveStreamedComponentCount() >= 25 on approach (actual %d)"),
			MeridianSite->ActiveStreamedComponentCount()),
		MeridianSite->ActiveStreamedComponentCount() >= 25);

	// e. Move viewer 36 m away (inside 28..45 m hysteresis band) -> assert building stays active with 0 thrash unload.
	const FVector Hysteresis36SiteM = TargetBldg.WorldCenterM + BestHysteresisDir * 36.0;
	const FSpaceCityInteriorStreamer::FStreamDelta HystDelta =
		MeridianSite->UpdateCityInteriorStreaming(MeridianSite->ToWorld(Hysteresis36SiteM));
	TestTrue(TEXT("Target Tier-2 building remains active at 36 m (inside 28..45 m hysteresis band)"),
		MeridianSite->CityInteriorStreamerState().IsActive(TargetBldgIdx));
	TestFalse(TEXT("Zero thrash unload of target building at 36 m"),
		HystDelta.UnloadIndices.Contains(TargetBldgIdx));
	if (bFoundZeroUnloadDir)
	{
		TestEqual(TEXT("Zero total unloads across hysteresis step at 36 m"),
			HystDelta.UnloadIndices.Num(), 0);
	}
	TestTrue(FString::Printf(TEXT("ActiveStreamedBuildingCount() >= 1 at 36 m (actual %d)"),
			MeridianSite->ActiveStreamedBuildingCount()),
		MeridianSite->ActiveStreamedBuildingCount() >= 1);
	TestTrue(FString::Printf(TEXT("ActiveStreamedComponentCount() >= 25 at 36 m (actual %d)"),
			MeridianSite->ActiveStreamedComponentCount()),
		MeridianSite->ActiveStreamedComponentCount() >= 25);

	// f. Move viewer +300 m outside the city -> assert 0 active buildings and 0 active components (ZERO leaks!).
	double MaxCityXM = -1.0e9;
	for (const FSpaceCityBuildingInterior& Bldg : MeridianManifest.Buildings)
	{
		MaxCityXM = FMath::Max(MaxCityXM, Bldg.WorldCenterM.X);
	}
	const FVector FarOutsideCityM(MaxCityXM + 300.0, TargetBldg.WorldCenterM.Y, TargetBldg.WorldCenterM.Z);
	const FSpaceCityInteriorStreamer::FStreamDelta ExitDelta =
		MeridianSite->UpdateCityInteriorStreaming(MeridianSite->ToWorld(FarOutsideCityM));
	TestTrue(TEXT("Moving +300 m outside city unloads previously active buildings"),
		ExitDelta.UnloadIndices.Num() >= 1);
	TestEqual(TEXT("ActiveStreamedBuildingCount() == 0 at +300 m outside Port Meridian"),
		MeridianSite->ActiveStreamedBuildingCount(), 0);
	TestEqual(TEXT("ActiveStreamedComponentCount() == 0 at +300 m outside Port Meridian (ZERO leaked components)"),
		MeridianSite->ActiveStreamedComponentCount(), 0);
	TestEqual(TEXT("Streamer ActiveIndices() == 0 at +300 m outside Port Meridian"),
		MeridianSite->CityInteriorStreamerState().ActiveIndices().Num(), 0);

	// g. Verify mos_karran_v4 loads cleanly into ASpaceSite and spawns > 15 components on approach with ZERO Arden glass walls.
	const FTransform KharisFrame(FRotator(-4.0, 22.0, -3.0), FVector(-24000.0, 11000.0, 600.0));
	ASpaceSite* KharisSite = TestWorld.SpawnSite(KharisFrame);
	TestNotNull(TEXT("Spawned ASpaceSite for mos_karran_v4 runtime streaming"), KharisSite);
	if (KharisSite)
	{
		TestTrue(TEXT("ASpaceSite::LoadCityInteriorManifest(mos_karran_v4, true) succeeded"),
			KharisSite->LoadCityInteriorManifest(TEXT("mos_karran_v4"), true));
		TestTrue(TEXT("Mos Karran HasCityInteriorManifest() == true"), KharisSite->HasCityInteriorManifest());
		TestTrue(FString::Printf(TEXT("KharisSite hydrated canonical sidecar elevators >= 40 (actual %d)"),
				KharisSite->Elevators().Num()),
			KharisSite->Elevators().Num() >= 40);

		const FSpaceCityInteriorManifest& KharisManifest = KharisSite->CityInteriors();
		TestEqual(TEXT("Mos Karran PlanetTheme == arid_frontier"),
			KharisManifest.PlanetTheme, FString(TEXT("arid_frontier")));

		// Verify LocalOriginM aligns with InteriorWalls to < 0.02 m across ALL Mos Karran V4 Tier-2 shells.
		{
			int32 CheckedKharisShells = 0;
			int32 OffCenterKharisShells = 0;
			int32 MissingKharisOrigins = 0;
			double MaxKharisWallErrM = 0.0;
			for (const FSpaceCityBuildingInterior& Bldg : KharisManifest.Buildings)
			{
				if (!Bldg.bFullShell)
				{
					continue;
				}
				++CheckedKharisShells;
				if (!Bldg.bHasLocalOrigin)
				{
					++MissingKharisOrigins;
				}
				if (FVector::Dist2D(Bldg.LocalOriginM, Bldg.WorldCenterM) > 0.05)
				{
					++OffCenterKharisShells;
				}
				for (const FSpaceCityInteriorWall& Wall : Bldg.InteriorWalls)
				{
					const bool bAxisX = Wall.Axis.Equals(TEXT("X"), ESearchCase::IgnoreCase);
					const FVector LocalStartM = bAxisX
						? FVector(Wall.SpanMinM, Wall.FixedCoordM, Wall.Z0M)
						: FVector(Wall.FixedCoordM, Wall.SpanMinM, Wall.Z0M);
					const double ErrM = FVector::Dist(Bldg.BuildingLocalToSiteM(LocalStartM), Wall.WorldStartM);
					MaxKharisWallErrM = FMath::Max(MaxKharisWallErrM, ErrM);
				}
			}
			TestEqual(TEXT("All Mos Karran V4 Tier-2 shells have bHasLocalOrigin == true"), MissingKharisOrigins, 0);
			TestTrue(FString::Printf(TEXT("Mos Karran V4 exercises off-center multi-unit shells >= 50 (actual %d/%d)"),
					OffCenterKharisShells, CheckedKharisShells),
				OffCenterKharisShells >= 50);
			TestTrue(FString::Printf(TEXT("Mos Karran V4 LocalOriginM wall alignment max error < 0.02 m across %d shells (actual %.6f m)"),
					CheckedKharisShells, MaxKharisWallErrM),
				MaxKharisWallErrM < 0.02);
		}

		int32 KharisGlassWallCount = 0;
		int32 KharisTargetIdx = INDEX_NONE;
		for (int32 BldgIdx = 0; BldgIdx < KharisManifest.Buildings.Num(); ++BldgIdx)
		{
			const FSpaceCityBuildingInterior& Bldg = KharisManifest.Buildings[BldgIdx];
			for (const FSpaceCityInteriorWall& Wall : Bldg.InteriorWalls)
			{
				if (Wall.WallType.Contains(TEXT("glass"), ESearchCase::IgnoreCase)
					|| ContainsForbiddenArdenGlassToken(Wall.WallType))
				{
					++KharisGlassWallCount;
				}
			}
			if (KharisTargetIdx == INDEX_NONE
				&& Bldg.bFullShell
				&& Bldg.InteriorWalls.Num() > 0
				&& Bldg.Props.Num() > 10)
			{
				KharisTargetIdx = BldgIdx;
			}
		}

		TestEqual(TEXT("Mos Karran V4 manifest has ZERO Arden glass interior walls"), KharisGlassWallCount, 0);
		TestTrue(TEXT("Found Tier-2 full-shell building in Mos Karran V4"), KharisTargetIdx != INDEX_NONE);

		if (KharisTargetIdx != INDEX_NONE)
		{
			const FSpaceCityBuildingInterior& KharisBldg = KharisManifest.Buildings[KharisTargetIdx];
			KharisSite->UpdateCityInteriorStreaming(KharisSite->ToWorld(KharisBldg.WorldCenterM));
			TestTrue(FString::Printf(TEXT("Mos Karran ActiveStreamedBuildingCount() >= 1 on approach (actual %d)"),
					KharisSite->ActiveStreamedBuildingCount()),
				KharisSite->ActiveStreamedBuildingCount() >= 1);
			TestTrue(FString::Printf(TEXT("Mos Karran ActiveStreamedComponentCount() > 15 on approach (actual %d)"),
					KharisSite->ActiveStreamedComponentCount()),
				KharisSite->ActiveStreamedComponentCount() > 15);

			// Verify ZERO spawned interior wall boxes or meshes on Mos Karran use Arden glass wall materials.
			int32 SpawnedGlassWallMatHits = 0;
			TArray<UStaticMeshComponent*> KharisMeshes;
			KharisSite->GetComponents<UStaticMeshComponent>(KharisMeshes);
			for (const UStaticMeshComponent* MeshComp : KharisMeshes)
			{
				if (!MeshComp)
				{
					continue;
				}
				const UStaticMesh* CompMesh = MeshComp->GetStaticMesh();
				const bool bIsArchWallPiece = CompMesh
					&& CompMesh->GetName().Equals(TEXT("Cube"), ESearchCase::IgnoreCase);
				const int32 NumMats = MeshComp->GetNumMaterials();
				for (int32 MatIdx = 0; MatIdx < NumMats; ++MatIdx)
				{
					if (const UMaterialInterface* Mat = MeshComp->GetMaterial(MatIdx))
					{
						const FString MatName = Mat->GetName();
						const bool bForbiddenWallMat = bIsArchWallPiece
							&& (MatName.Contains(TEXT("glass"), ESearchCase::IgnoreCase)
								|| MatName.Contains(TEXT("MI_PBR_Glass"), ESearchCase::IgnoreCase));
						const bool bForbiddenArdenGlass = ContainsForbiddenArdenGlassToken(MatName);
						if (bForbiddenWallMat || bForbiddenArdenGlass)
						{
							++SpawnedGlassWallMatHits;
						}
					}
				}
			}
			TestEqual(TEXT("Mos Karran V4 streamed components use ZERO Arden glass wall materials"),
				SpawnedGlassWallMatHits, 0);

			KharisSite->ClearStreamedCityInteriors();
			TestEqual(TEXT("Mos Karran ClearStreamedCityInteriors() leaves 0 streamed buildings"),
				KharisSite->ActiveStreamedBuildingCount(), 0);
			TestEqual(TEXT("Mos Karran ClearStreamedCityInteriors() leaves 0 streamed components"),
				KharisSite->ActiveStreamedComponentCount(), 0);
		}
	}

	// h. Cleanly destroy spawned ASpaceSite actors (FScopedCityInteriorTestWorld destructor destroys transient UWorld).
	TestWorld.DestroySite(KharisSite);
	TestWorld.DestroySite(MeridianSite);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
