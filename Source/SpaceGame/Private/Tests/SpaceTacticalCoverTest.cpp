// Live UE 5.8 Automation Test for Phase B Vertical Slice 2 — Track B2-TacticalWorld:
//   - All 25/25 deployed tactical cover props across 8 families (17 CombatCoverLow + 8 CombatCoverHigh)
//   - Exact multi-occupant lateral slot expansion (1..3 occupants -> 56 total cover slots)
//   - Threat-facing cover scoring (Dot > 0.35), PopUp vs LeanLeft/LeanRight corner peek resolution
//   - Multi-occupant non-overlapping claim mutex across all 25 props & dual-use civilian separation
//   - Tier-2 building streaming UnregisterBuilding zero-leak teardown
//   - VS2 Combat/Cover/CQC locomotion monotonicity & Seam A bridge defaults
#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "SpaceAnimInstance.h"
#include "SpaceNpcSchedule.h"
#include "SpaceSite.h"
#include "SpaceSmartObjectRegistry.h"

namespace SpaceSquadTacticsDetail
{
#ifndef SPACE_SQUAD_TACTICS_DETAIL_TYPES_DEFINED
#define SPACE_SQUAD_TACTICS_DETAIL_TYPES_DEFINED
	constexpr double FlankMinAngleDeg = 35.0;
	constexpr double FlankMaxAngleDeg = 85.0;
	constexpr double FlankedCoverCompromiseDot = 0.15;
	constexpr double CoverReclaimHysteresisSec = 1.8;
	constexpr double CqcCloseTransitionRangeCm = 240.0;
	constexpr double CqcExitHysteresisRangeCm = 280.0;
	constexpr double HeavyIncomingFireHoldSec = 1.6;
	constexpr double BoundingSprintSpeedCm = 320.0;

	enum class ESquadCombatRole : uint8
	{
		Pointman = 0,
		Suppressor = 1,
		Flanker = 2,
	};

	enum class ECombatCadencePhase : uint8
	{
		HoldingCover = 0,
		BoundingToCover = 1,
		PeekingBurst = 2,
		ReloadingInCover = 3,
		CloseQuartersCqc = 4,
	};

	struct FSquadFighterDesc
	{
		int32 FighterId = INDEX_NONE;
		FVector PositionCm = FVector::ZeroVector;
		double DistToThreatCm = 0.0;
		double HealthShare = 1.0;
		bool bHasLongGun = true;
	};

	struct FSquadRoleAssignment
	{
		int32 FighterId = INDEX_NONE;
		ESquadCombatRole Role = ESquadCombatRole::Pointman;
		int32 FlankSideSign = 1;
	};

	struct FCombatCadenceInput
	{
		ESquadCombatRole Role = ESquadCombatRole::Pointman;
		double DistToThreatCm = 1200.0;
		bool bHasCover = false;
		bool bCoverLow = false;
		bool bAtCoverSpot = false;
		bool bPeekWindowOpen = false;
		bool bReloading = false;
		bool bHealing = false;
		bool bUnderHeavyIncomingFire = false;
		bool bWasInCqc = false;
		double MoveSpeedCmPerSec = 0.0;
	};

	struct FCombatCadenceResult
	{
		ECombatCadencePhase Phase = ECombatCadencePhase::HoldingCover;
		ESpaceNpcArmedState DesiredArmedState = ESpaceNpcArmedState::RifleAiming;
		ESpaceNpcCoverState DesiredCoverState = ESpaceNpcCoverState::None;
		bool bEnterCqc = false;
		bool bShouldPeek = false;
		bool bShouldDuckInCover = false;
		bool bUseJogSprintDb = false;
		double DesiredMoveSpeedCm = 0.0;
		FName DesiredMontageSlot = NAME_None;
	};
#endif

	const TCHAR* SquadRoleName(ESquadCombatRole InRole);
	double ComputeFlankAngleOffThreatForwardDeg(
		const FVector& CandidatePosWorldCm,
		const FVector& ThreatWorldCm,
		const FVector& ThreatForwardWorld,
		const FVector& PlanetUpWorld);
	FVector ComputeFlankAnchorWorldCm(
		const FVector& ThreatWorldCm,
		const FVector& ThreatForwardWorld,
		const FVector& FighterWorldCm,
		const FVector& PlanetUpWorld,
		int32 FlankSideSign,
		double TargetAngleDeg,
		double DesiredRadiusCm);
	void AssignSquadRoles(
		const TArray<FSquadFighterDesc>& Allies,
		const FVector& ThreatPosCm,
		const FVector& ThreatForwardWorld,
		const FVector& PlanetUpWorld,
		TArray<FSquadRoleAssignment>& OutAssignments);
	bool IsCoverCompromisedByThreat(
		const FVector& CoverStandWorldCm,
		const FVector& CoverProtectionDirWorld,
		const FVector& ThreatWorldCm,
		const FVector& PlanetUpWorld,
		double& OutProtectionDot);
	bool ShouldReleaseAndReclaimCover(
		const FVector& CoverStandWorldCm,
		const FVector& CoverProtectionDirWorld,
		const FVector& ThreatWorldCm,
		const FVector& PlanetUpWorld,
		double SecondsSinceLastCoverClaim,
		double& OutProtectionDot);
	bool ClaimRoleAwareTacticalCover(
		FSpaceSmartObjectRegistry& Registry,
		ESquadCombatRole Role,
		int32 FlankSideSign,
		const FVector& FighterWorldCm,
		const FVector& ThreatWorldCm,
		const FVector& ThreatForwardWorld,
		const FVector& PlanetUpWorld,
		float MaxRadiusM,
		int32 ClaimantId,
		FSpaceSmartObjectClaim& OutClaim,
		FVector& OutPeekWorldCm,
		uint8& OutPeekMode);
	FCombatCadenceResult EvaluateCombatCadence(const FCombatCadenceInput& In);
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceTacticalCoverTest, "SpaceGame.Combat.TacticalCover",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)
bool FSpaceTacticalCoverTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// -------------------------------------------------------------------------
	// 1. Load 49 Civilian Props + Additive 25 Tactical Cover Props (8 Families)
	// -------------------------------------------------------------------------
	FSpaceSmartObjectRegistry Registry;
	FString CivilianErr;
	const bool bCivLoaded = Registry.LoadFromFile(
		FSpaceSmartObjectRegistry::ResolveDefaultRegistryPath(),
		&CivilianErr);
	TestTrue(FString::Printf(TEXT("LoadFromFile civilian registry succeeded (%s)"), *CivilianErr), bCivLoaded);
	if (!bCivLoaded)
	{
		return false;
	}

	FString CoverErr;
	const bool bCoverLoaded = Registry.LoadCoverPropsFromFile(
		FSpaceSmartObjectRegistry::ResolveDefaultCoverPropsPath(),
		&CoverErr);
	TestTrue(FString::Printf(TEXT("LoadCoverPropsFromFile tactical cover registry succeeded (%s)"), *CoverErr), bCoverLoaded);
	if (!bCoverLoaded)
	{
		return false;
	}

	TestEqual(TEXT("VS1 civilian PropDefinitionCount remains 49"), Registry.PropDefinitionCount(), 49);
	TestEqual(TEXT("VS2 CoverPropDefinitionCount == 25"), Registry.CoverPropDefinitionCount(), 25);
	TestEqual(TEXT("VS2 CoverLowPropDefinitionCount == 17"), Registry.CoverLowPropDefinitionCount(), 17);
	TestEqual(TEXT("VS2 CoverHighPropDefinitionCount == 8"), Registry.CoverHighPropDefinitionCount(), 8);
	TestEqual(TEXT("VS2 CoverDistinctFamilyCount == 8"), Registry.CoverDistinctFamilyCount(), 8);

	// Exact contract table for all 25 deployed tactical cover props (Runbook Section 3).
	struct FExpectedCoverPropSpec
	{
		const TCHAR* PartId;
		const TCHAR* Family;
		uint32 ExpectedMask;
		int32 ExpectedOccupants;
		bool bExpectedPopup;
		bool bCoverOnlyGlb;
	};

	static const FExpectedCoverPropSpec ExpectedProps[] = {
		// cargo_crate (4) — Low Cover
		{ TEXT("mku_metal_milk_crate_stack_1m"),        TEXT("cargo_crate"),      ESpaceSmartSlotKind::CombatCoverLow,  1, true,  false },
		{ TEXT("mkh_ammo_magazine_crate_bank"),         TEXT("cargo_crate"),      ESpaceSmartSlotKind::CombatCoverLow,  1, true,  false },
		{ TEXT("fs_crate_cluster_a"),                   TEXT("cargo_crate"),      ESpaceSmartSlotKind::CombatCoverLow,  1, true,  false },
		{ TEXT("mkvm_alley_crate_barrel_alcove_3m"),    TEXT("cargo_crate"),      ESpaceSmartSlotKind::CombatCoverLow,  2, true,  false },
		// bar_counter (3) — Low Cover
		{ TEXT("mku_noodle_bar_counter_4m"),            TEXT("bar_counter"),      ESpaceSmartSlotKind::CombatCoverLow,  3, true,  false },
		{ TEXT("fs_int_bar_counter_4m"),                TEXT("bar_counter"),      ESpaceSmartSlotKind::CombatCoverLow,  3, true,  false },
		{ TEXT("mkhs_upscale_cocktail_bar_4m"),         TEXT("bar_counter"),      ESpaceSmartSlotKind::CombatCoverLow,  3, true,  false },
		// diner_booth (2) — Low Cover
		{ TEXT("mkf_padded_booth_table_4m"),            TEXT("diner_booth"),      ESpaceSmartSlotKind::CombatCoverLow,  2, true,  false },
		{ TEXT("fs_int_booth_alcove_4m"),               TEXT("diner_booth"),      ESpaceSmartSlotKind::CombatCoverLow,  2, true,  false },
		// plaza_bench (3) — Low Cover
		{ TEXT("mkf_civic_planter_bench_4m"),           TEXT("plaza_bench"),      ESpaceSmartSlotKind::CombatCoverLow,  3, true,  false },
		{ TEXT("mkl_atrium_planter_bench_4m"),          TEXT("plaza_bench"),      ESpaceSmartSlotKind::CombatCoverLow,  3, true,  false },
		{ TEXT("mkst_terraced_amphitheater_bench_6m"),  TEXT("plaza_bench"),      ESpaceSmartSlotKind::CombatCoverLow,  3, true,  false },
		// console_panel (1) — Low Cover
		{ TEXT("mk_int_tactical_console"),              TEXT("console_panel"),    ESpaceSmartSlotKind::CombatCoverLow,  1, true,  false },
		// concrete_barrier (4) — Low Cover (binary_glb_vertices)
		{ TEXT("mku_battered_concrete_bollard_row_4m"), TEXT("concrete_barrier"), ESpaceSmartSlotKind::CombatCoverLow,  3, true,  true  },
		{ TEXT("mil_sandbag_barricade"),                TEXT("concrete_barrier"), ESpaceSmartSlotKind::CombatCoverLow,  2, true,  true  },
		{ TEXT("barricade"),                            TEXT("concrete_barrier"), ESpaceSmartSlotKind::CombatCoverLow,  3, true,  true  },
		{ TEXT("mk_parapet_cap_4m"),                    TEXT("concrete_barrier"), ESpaceSmartSlotKind::CombatCoverLow,  3, true,  true  },
		// workbench (3) — High Cover
		{ TEXT("fs_int_workbench_tech_4m"),             TEXT("workbench"),        ESpaceSmartSlotKind::CombatCoverHigh, 2, false, false },
		{ TEXT("mkf_tool_workbench_4m"),                TEXT("workbench"),        ESpaceSmartSlotKind::CombatCoverHigh, 2, false, false },
		{ TEXT("mkh_armor_workbench_station"),          TEXT("workbench"),        ESpaceSmartSlotKind::CombatCoverHigh, 2, false, false },
		// bulkhead_corner (5) — High Cover (binary_glb_vertices)
		{ TEXT("mk_int_bulkhead_frame"),                TEXT("bulkhead_corner"),  ESpaceSmartSlotKind::CombatCoverHigh, 3, false, true  },
		{ TEXT("mk_int_seam_rib_pillar"),               TEXT("bulkhead_corner"),  ESpaceSmartSlotKind::CombatCoverHigh, 1, false, true  },
		{ TEXT("mk_ibeam_column_4m"),                   TEXT("bulkhead_corner"),  ESpaceSmartSlotKind::CombatCoverHigh, 1, false, true  },
		{ TEXT("hs2_hab_endcap_bulkhead_4m"),           TEXT("bulkhead_corner"),  ESpaceSmartSlotKind::CombatCoverHigh, 3, false, true  },
		{ TEXT("aw_int_armored_blast_bulkhead_4m"),     TEXT("bulkhead_corner"),  ESpaceSmartSlotKind::CombatCoverHigh, 3, false, true  },
	};

	TestEqual(TEXT("ExpectedProps table spans all 25 cover props"), static_cast<int32>(UE_ARRAY_COUNT(ExpectedProps)), 25);

	int32 ExpectedTotalCoverSlots = 0;
	for (const FExpectedCoverPropSpec& Spec : ExpectedProps)
	{
		const FSpacePropInteractionDef* CovDef = Registry.FindCoverPropDef(Spec.PartId);
		TestNotNull(FString::Printf(TEXT("Cover prop '%s' loaded"), Spec.PartId), CovDef);
		if (CovDef == nullptr)
		{
			continue;
		}
		TestEqual(
			FString::Printf(TEXT("Cover prop '%s' family == '%s'"), Spec.PartId, Spec.Family),
			CovDef->Family,
			FString(Spec.Family));
		TestEqual(
			FString::Printf(TEXT("Cover prop '%s' expanded to exact max_occupants == %d"), Spec.PartId, Spec.ExpectedOccupants),
			CovDef->Slots.Num(),
			Spec.ExpectedOccupants);

		for (int32 SlotIdx = 0; SlotIdx < CovDef->Slots.Num(); ++SlotIdx)
		{
			const FSpaceSmartObjectSlotDef& SDef = CovDef->Slots[SlotIdx];
			TestEqual(
				FString::Printf(TEXT("Cover prop '%s'[%d] mask matches expected"), Spec.PartId, SlotIdx),
				SDef.SlotKindMask,
				Spec.ExpectedMask);
			TestEqual(
				FString::Printf(TEXT("Cover prop '%s'[%d] popup fire flag matches expected"), Spec.PartId, SlotIdx),
				SDef.bAllowPopupFire,
				Spec.bExpectedPopup);
			TestTrue(
				FString::Printf(TEXT("Cover prop '%s'[%d] enables left/right corner peeks"), Spec.PartId, SlotIdx),
				SDef.bAllowLeftPeek && SDef.bAllowRightPeek);

			// Adjacent multi-occupant cover anchors must stay well separated (>= 0.75 m) to prevent overlap.
			if (SlotIdx > 0)
			{
				const double SpacingM = FVector::Dist(CovDef->Slots[SlotIdx - 1].EntryStandLocalM, SDef.EntryStandLocalM);
				TestTrue(
					FString::Printf(TEXT("Cover prop '%s' slots %d-%d separated >= 0.75 m (actual=%.2f m)"), Spec.PartId, SlotIdx - 1, SlotIdx, SpacingM),
					SpacingM >= 0.75);
			}
		}
		ExpectedTotalCoverSlots += Spec.ExpectedOccupants;
	}
	TestEqual(TEXT("Total expanded tactical cover slots across all 25 props == 56"), ExpectedTotalCoverSlots, 56);

	// -------------------------------------------------------------------------
	// 2. Threat-Facing Cover Scoring (Dot > 0.35) & PopUp vs Corner Peek Modes
	//    across BOTH +Y-facing (mil_sandbag_barricade, mk_int_bulkhead_frame)
	//    and +X-facing (aw_int_armored_blast_bulkhead_4m) cover props
	// -------------------------------------------------------------------------
	{
		const FName TacticalSite(TEXT("tactical_cover_scoring"));

		// Low cover (+Y local facing -> -Y in UE under bModularYMirror=true)
		TestEqual(
			TEXT("mil_sandbag_barricade registered 2 low cover slots"),
			Registry.RegisterSitePropInstance(TacticalSite, 10, TEXT("mil_sandbag_barricade"), FTransform(FVector(0.0, 0.0, 0.0)), true),
			2);

		// Threat on protected -Y side -> selects LowCover with PopUp (mode 1) and raised Z sightline!
		FSpaceSmartObjectClaim LowCoverClaim;
		FVector LowPeekCm = FVector::ZeroVector;
		uint8 LowPeekMode = 0u;
		TestTrue(
			TEXT("ClaimBestTacticalCover selects mil_sandbag_barricade facing -Y threat"),
			Registry.ClaimBestTacticalCover(
				FVector(0.0, 100.0, 0.0),
				FVector(0.0, -1400.0, 0.0),
				18.0f,
				6001,
				LowCoverClaim,
				LowPeekCm,
				LowPeekMode,
				false,
				ESpaceSmartSlotKind::CombatCoverLow));
		TestEqual(TEXT("Low cover resolves PopUp peek mode (1)"), LowPeekMode, static_cast<uint8>(1u));
		TestTrue(
			TEXT("Low cover PopUp peek sightline clears cover top (> EntryZ + 80 cm)"),
			LowPeekCm.Z > LowCoverClaim.EntryStandWorldCm.Z + 80.0);

		// Perpendicular flank threat (+X) on remaining sandbag slot -> Dot ~ 0 <= 0.35 -> rejected!
		FSpaceSmartObjectClaim FlankClaim;
		FVector FlankPeekCm = FVector::ZeroVector;
		uint8 FlankPeekMode = 0u;
		TestFalse(
			TEXT("ClaimBestTacticalCover rejects flanked cover (Dot <= 0.35)"),
			Registry.ClaimBestTacticalCover(
				FVector(0.0, 100.0, 0.0),
				FVector(1800.0, 100.0, 0.0),
				18.0f,
				6002,
				FlankClaim,
				FlankPeekCm,
				FlankPeekMode,
				false,
				ESpaceSmartSlotKind::CombatCoverLow));

		// +X-facing high cover (aw_int_armored_blast_bulkhead_4m, occ=3): anchor at -X, faces +X!
		TestEqual(
			TEXT("aw_int_armored_blast_bulkhead_4m registered 3 high cover slots"),
			Registry.RegisterSitePropInstance(TacticalSite, 10, TEXT("aw_int_armored_blast_bulkhead_4m"), FTransform(FVector(5000.0, 0.0, 0.0)), true),
			3);

		// Threat behind bulkhead (-X) -> rejected!
		FSpaceSmartObjectClaim RearThreatClaim;
		FVector RearPeekCm = FVector::ZeroVector;
		uint8 RearPeekMode = 0u;
		TestFalse(
			TEXT("Bulkhead cover rejects threat on exposed -X side"),
			Registry.ClaimBestTacticalCover(
				FVector(4910.0, 0.0, 0.0),
				FVector(3500.0, 0.0, 0.0),
				18.0f,
				6003,
				RearThreatClaim,
				RearPeekCm,
				RearPeekMode,
				false,
				ESpaceSmartSlotKind::CombatCoverHigh));

		// Threat across bulkhead (+X): claim all 3 slots -> distinct SlotIds + BOTH LeanLeft (2) & LeanRight (3) covered!
		TSet<int32> BulkheadSlotIds;
		bool bSawLeanLeft = false;
		bool bSawLeanRight = false;
		for (int32 GuardIdx = 0; GuardIdx < 3; ++GuardIdx)
		{
			FSpaceSmartObjectClaim BulkClaim;
			FVector BulkPeekCm = FVector::ZeroVector;
			uint8 BulkPeekMode = 0u;
			TestTrue(
				FString::Printf(TEXT("Bulkhead high cover claim %d succeeded against +X threat"), GuardIdx),
				Registry.ClaimBestTacticalCover(
					FVector(4910.0, static_cast<double>(GuardIdx - 1) * 180.0, 0.0),
					FVector(6500.0, 0.0, 0.0),
					18.0f,
					6010 + GuardIdx,
					BulkClaim,
					BulkPeekCm,
					BulkPeekMode,
					false,
					ESpaceSmartSlotKind::CombatCoverHigh));
			TestFalse(TEXT("High cover never uses PopUp fire"), BulkClaim.bAllowPopupFire);
			TestTrue(TEXT("High cover resolves LeanLeft (2) or LeanRight (3)"), BulkPeekMode == 2u || BulkPeekMode == 3u);
			TestFalse(TEXT("Zero duplicate SlotId across multi-occupant bulkhead"), BulkheadSlotIds.Contains(BulkClaim.SlotId));
			BulkheadSlotIds.Add(BulkClaim.SlotId);
			bSawLeanLeft |= (BulkPeekMode == 2u);
			bSawLeanRight |= (BulkPeekMode == 3u);
		}
		TestTrue(TEXT("Multi-occupant bulkhead covers both LeanLeft and LeanRight corner peeks"), bSawLeanLeft && bSawLeanRight);

		Registry.UnregisterSite(TacticalSite);
		TestEqual(TEXT("Scoring test teardown LiveSlotCount == 0"), Registry.LiveSlotCount(), 0);
		TestEqual(TEXT("Scoring test teardown ActiveClaimCount == 0"), Registry.ActiveClaimCount(), 0);
	}

	// -------------------------------------------------------------------------
	// 3. Full 25-Prop Registration across 2 Tier-2 Buildings + Zero-Overlap
	//    Claim Mutex (56/56 Cover Slots) + Zero-Leak UnregisterBuilding Teardown
	// -------------------------------------------------------------------------
	{
		const FName StreamSite(TEXT("meridian_combat_stream_test"));
		constexpr int32 DualUseBldgId = 101;
		constexpr int32 CoverOnlyBldgId = 102;

		int32 Bldg101TotalSlots = 0;
		int32 Bldg102TotalSlots = 0;
		int32 Bldg102CoverSlots = 0;

		for (int32 PropIdx = 0; PropIdx < static_cast<int32>(UE_ARRAY_COUNT(ExpectedProps)); ++PropIdx)
		{
			const FExpectedCoverPropSpec& Spec = ExpectedProps[PropIdx];
			const int32 TargetBldg = Spec.bCoverOnlyGlb ? CoverOnlyBldgId : DualUseBldgId;
			const FVector PosCm(static_cast<double>(PropIdx % 5) * 800.0, static_cast<double>(PropIdx / 5) * 800.0, 0.0);
			const int32 Added = Registry.RegisterSitePropInstance(
				StreamSite, TargetBldg, Spec.PartId, FTransform(PosCm), true);
			TestTrue(
				FString::Printf(TEXT("Registered >= %d slots for cover prop '%s' (actual=%d)"), Spec.ExpectedOccupants, Spec.PartId, Added),
				Added >= Spec.ExpectedOccupants);
			if (TargetBldg == DualUseBldgId)
			{
				Bldg101TotalSlots += Added;
			}
			else
			{
				Bldg102TotalSlots += Added;
				Bldg102CoverSlots += Spec.ExpectedOccupants;
			}
		}

		// All 9 binary_glb_vertices cover-only props have 0 civilian slots -> exact match to cover slots (22).
		TestEqual(TEXT("Cover-only Building 102 registered exact 22 tactical cover slots"), Bldg102TotalSlots, 22);
		TestEqual(TEXT("Cover-only Building 102 matches sum of ExpectedOccupants"), Bldg102TotalSlots, Bldg102CoverSlots);
		TestEqual(TEXT("Combined LiveSlotCount == Bldg101 + Bldg102"), Registry.LiveSlotCount(), Bldg101TotalSlots + Bldg102TotalSlots);

		// Claim every single one of the 56 CoverAny slots across all 25 props -> 56 distinct wins, 57th fails!
		TSet<int32> AllClaimedCoverSlotIds;
		TSet<int32> AllClaimedCoverHandles;
		for (int32 ClaimIdx = 0; ClaimIdx < 56; ++ClaimIdx)
		{
			FSpaceSmartObjectClaim CovClaim;
			const bool bWon = Registry.ClaimNearestSlot(
				FVector(1600.0, 1600.0, 0.0),
				60.0f,
				ESpaceSmartSlotKind::CoverAny,
				7000 + ClaimIdx,
				CovClaim,
				false);
			TestTrue(FString::Printf(TEXT("Cover claim %d / 56 succeeded"), ClaimIdx + 1), bWon);
			TestTrue(TEXT("Claimed slot has CoverAny bit set"), (CovClaim.SlotKindMask & ESpaceSmartSlotKind::CoverAny) != 0u);
			TestFalse(TEXT("Zero duplicate SlotId across 56 cover claims"), AllClaimedCoverSlotIds.Contains(CovClaim.SlotId));
			TestFalse(TEXT("Zero duplicate ClaimHandle across 56 cover claims"), AllClaimedCoverHandles.Contains(CovClaim.ClaimHandle));
			AllClaimedCoverSlotIds.Add(CovClaim.SlotId);
			AllClaimedCoverHandles.Add(CovClaim.ClaimHandle);
		}
		FSpaceSmartObjectClaim OverflowCoverClaim;
		TestFalse(
			TEXT("57th CoverAny claim cleanly rejected at exact 56-slot capacity"),
			Registry.ClaimNearestSlot(
				FVector(1600.0, 1600.0, 0.0),
				60.0f,
				ESpaceSmartSlotKind::CoverAny,
				7999,
				OverflowCoverClaim,
				false));
		TestEqual(TEXT("ActiveClaimCount == 56"), Registry.ActiveClaimCount(), 56);

		// Verify ASpaceSite::SlotKindMaskToFName maps VS2 additive bits cleanly.
		TestEqual(
			TEXT("SlotKindMaskToFName(CombatCoverLow) == 'combat_cover_low'"),
			ASpaceSite::SlotKindMaskToFName(ESpaceSmartSlotKind::CombatCoverLow),
			FName(TEXT("combat_cover_low")));
		TestEqual(
			TEXT("SlotKindMaskToFName(CombatCoverHigh) == 'combat_cover_high'"),
			ASpaceSite::SlotKindMaskToFName(ESpaceSmartSlotKind::CombatCoverHigh),
			FName(TEXT("combat_cover_high")));
		TestEqual(
			TEXT("SlotKindMaskToFName(SitTurretGunner) == 'sit_turret_gunner'"),
			ASpaceSite::SlotKindMaskToFName(ESpaceSmartSlotKind::SitTurretGunner),
			FName(TEXT("sit_turret_gunner")));

		// Stream out Tier-2 Building 102 -> removes exact 22 cover slots & 22 active claims while leaving 34 intact!
		const int32 RemovedBldg102 = Registry.UnregisterBuilding(StreamSite, CoverOnlyBldgId);
		TestEqual(TEXT("UnregisterBuilding(102) removed exact 22 cover slots"), RemovedBldg102, 22);
		TestEqual(TEXT("ActiveClaimCount decremented cleanly to 34 after Building 102 stream-out"), Registry.ActiveClaimCount(), 34);
		TestEqual(TEXT("LiveSlotCount == Bldg101TotalSlots after Building 102 stream-out"), Registry.LiveSlotCount(), Bldg101TotalSlots);

		// Stream out Tier-2 Building 101 -> zero leaks across slots, claims, grid cells, and buildings!
		const int32 RemovedBldg101 = Registry.UnregisterBuilding(StreamSite, DualUseBldgId);
		TestEqual(TEXT("UnregisterBuilding(101) removed exact Bldg101TotalSlots"), RemovedBldg101, Bldg101TotalSlots);
		TestEqual(TEXT("Zero-leak teardown: LiveSlotCount == 0"), Registry.LiveSlotCount(), 0);
		TestEqual(TEXT("Zero-leak teardown: ActiveClaimCount == 0"), Registry.ActiveClaimCount(), 0);
		TestEqual(TEXT("Zero-leak teardown: GridCellCount == 0"), Registry.GridCellCount(), 0);
		TestEqual(TEXT("Zero-leak teardown: RegisteredBuildingCount == 0"), Registry.RegisteredBuildingCount(), 0);
	}

	// -------------------------------------------------------------------------
	// 4. VS2 Combat Locomotion Monotonicity, CQC HandToHand & Seam A Defaults
	// -------------------------------------------------------------------------
	{
		FSpaceLocomotionContext LowCoverCtx;
		LowCoverCtx.ArmedState = ESpaceNpcArmedState::RifleAiming;
		LowCoverCtx.CoverState = ESpaceNpcCoverState::LowCover;
		const FSpaceLocomotionLayerSpec LowSpec = FSpaceNpcDailySchedule::ResolveLocomotionLayer(LowCoverCtx);

		FSpaceLocomotionContext HighCoverCtx;
		HighCoverCtx.ArmedState = ESpaceNpcArmedState::RifleAiming;
		HighCoverCtx.CoverState = ESpaceNpcCoverState::HighCover;
		const FSpaceLocomotionLayerSpec HighSpec = FSpaceNpcDailySchedule::ResolveLocomotionLayer(HighCoverCtx);

		FSpaceLocomotionContext AimCtx;
		AimCtx.ArmedState = ESpaceNpcArmedState::RifleAiming;
		const FSpaceLocomotionLayerSpec AimSpec = FSpaceNpcDailySchedule::ResolveLocomotionLayer(AimCtx);

		FSpaceLocomotionContext PatrolCtx;
		PatrolCtx.ArmedState = ESpaceNpcArmedState::RifleLowReady;
		const FSpaceLocomotionLayerSpec PatrolSpec = FSpaceNpcDailySchedule::ResolveLocomotionLayer(PatrolCtx);

		FSpaceLocomotionContext CqcCtx;
		CqcCtx.ArmedState = ESpaceNpcArmedState::HandToHand;
		const FSpaceLocomotionLayerSpec CqcSpec = FSpaceNpcDailySchedule::ResolveLocomotionLayer(CqcCtx);

		TestEqual(TEXT("LowCover resolves CombatCoverLow"), LowSpec.Overlay, ESpaceLocomotionOverlay::CombatCoverLow);
		TestEqual(TEXT("HighCover resolves CombatCoverHigh"), HighSpec.Overlay, ESpaceLocomotionOverlay::CombatCoverHigh);
		TestEqual(TEXT("RifleAiming resolves ArmedAimRifle"), AimSpec.Overlay, ESpaceLocomotionOverlay::ArmedAimRifle);
		TestEqual(TEXT("RifleLowReady resolves ArmedPatrolRifleLow"), PatrolSpec.Overlay, ESpaceLocomotionOverlay::ArmedPatrolRifleLow);
		TestEqual(TEXT("HandToHand resolves HandToHandGuard"), CqcSpec.Overlay, ESpaceLocomotionOverlay::HandToHandGuard);

		TestTrue(
			TEXT("Combat speed monotonicity: LowCover (90) < HighCover (105) < AimRifle (125) < PatrolRifle (150) < HandToHand (165)"),
			LowSpec.MaxSpeedCmPerSec < HighSpec.MaxSpeedCmPerSec
			&& HighSpec.MaxSpeedCmPerSec < AimSpec.MaxSpeedCmPerSec
			&& AimSpec.MaxSpeedCmPerSec < PatrolSpec.MaxSpeedCmPerSec
			&& PatrolSpec.MaxSpeedCmPerSec < CqcSpec.MaxSpeedCmPerSec);
		TestTrue(TEXT("HandToHandGuard enables upper-body overlay"), CqcSpec.bUseUpperBodyOverlay);

		// Verify Seam A VS2 additive fields default to neutral/zero for VS1 civilian safety.
		const FSpaceNpcAnimBridgeState DefaultBridge;
		TestTrue(TEXT("Default CoverNormalWorld is zero"), DefaultBridge.CoverNormalWorld.IsNearlyZero());
		TestTrue(TEXT("Default CoverPeekWorldCm is zero"), DefaultBridge.CoverPeekWorldCm.IsNearlyZero());
		TestEqual(TEXT("Default CoverPeekMode == 0"), DefaultBridge.CoverPeekMode, static_cast<uint8>(0u));
		TestFalse(TEXT("Default bWeaponPistol == false"), DefaultBridge.bWeaponPistol);
		TestEqual(TEXT("Default RecoilPulseId == 0"), DefaultBridge.RecoilPulseId, 0u);
		TestEqual(TEXT("Default MeleeActionId == 0"), DefaultBridge.MeleeActionId, 0u);
		TestEqual(TEXT("Default ActiveCombatMontageSlot == NAME_None"), DefaultBridge.ActiveCombatMontageSlot, NAME_None);
	}

	// -------------------------------------------------------------------------
	// 5. Phase B VS3 Coordinated Squad Roles, Flanked-Cover Re-Claim,
	//    Reload-in-Cover Dip & < 2.4 m Seamless CQC Switch
	// -------------------------------------------------------------------------
	{
		using namespace SpaceSquadTacticsDetail;

		const FName SquadSite(TEXT("vs3_squad_tactics_arena"));
		const FVector ThreatPosCm(0.0, -1400.0, 0.0);
		const FVector ThreatFwd(0.0, 1.0, 0.0);
		const FVector PlanetUp(0.0, 0.0, 1.0);

		// Register 3 distinct cover props:
		//  - Frontal High Cover (mk_int_bulkhead_frame, faces -Y) for Suppressor
		//  - Forward Lead Low Cover (fs_crate_cluster_a, faces -Y) for Pointman
		//  - Flanking Low Cover (mil_sandbag_barricade rotated -60 deg, ~60 deg off threat forward) for Flanker
		//  - Perpendicular High Cover (aw_int_armored_blast_bulkhead_4m, faces +X) for flanked re-claim proof
		TestEqual(
			TEXT("VS3 arena registered frontal high cover (mk_int_bulkhead_frame)"),
			Registry.RegisterSitePropInstance(SquadSite, 301, TEXT("mk_int_bulkhead_frame"), FTransform(FVector(0.0, 100.0, 0.0)), true),
			3);
		TestEqual(
			TEXT("VS3 arena registered lead cover (fs_crate_cluster_a)"),
			Registry.RegisterSitePropInstance(SquadSite, 301, TEXT("fs_crate_cluster_a"), FTransform(FVector(-180.0, -450.0, 0.0)), true),
			2);
		TestEqual(
			TEXT("VS3 arena registered 60-deg flanking low cover (mil_sandbag_barricade)"),
			Registry.RegisterSitePropInstance(
				SquadSite, 301, TEXT("mil_sandbag_barricade"),
				FTransform(FRotator(0.0, -60.0, 0.0), FVector(950.0, -850.0, 0.0)), true),
			2);
		TestEqual(
			TEXT("VS3 arena registered +X-facing fallback bulkhead for flanked re-claim"),
			Registry.RegisterSitePropInstance(SquadSite, 301, TEXT("aw_int_armored_blast_bulkhead_4m"), FTransform(FVector(-120.0, 260.0, 0.0)), true),
			3);

		// (a) 3-fighter deterministic role split: Pointman + Suppressor + Flanker with zero duplicate claims!
		TArray<FSquadFighterDesc> Squad;
		Squad.Add({ 8001, FVector(-150.0, -150.0, 0.0), 1259.0, 1.0, true }); // Closest -> Pointman
		Squad.Add({ 8002, FVector(0.0, 50.0, 0.0),      1450.0, 1.0, true }); // Mid long-gun -> Suppressor
		Squad.Add({ 8003, FVector(350.0, 150.0, 0.0),   1589.0, 1.0, true }); // Outer flank -> Flanker

		TArray<FSquadRoleAssignment> Roles;
		AssignSquadRoles(Squad, ThreatPosCm, ThreatFwd, PlanetUp, Roles);
		TestEqual(TEXT("3-fighter squad produces 3 role assignments"), Roles.Num(), 3);
		if (Roles.Num() == 3)
		{
			TestEqual(TEXT("Fighter 8001 assigned Pointman"), Roles[0].Role, ESquadCombatRole::Pointman);
			TestEqual(TEXT("Fighter 8002 assigned Suppressor"), Roles[1].Role, ESquadCombatRole::Suppressor);
			TestEqual(TEXT("Fighter 8003 assigned Flanker"), Roles[2].Role, ESquadCombatRole::Flanker);
		}

		// Also verify 2-fighter fireteam assigns Suppressor + Flanker (never stacking both identically).
		TArray<FSquadFighterDesc> TwoManFireteam = { Squad[1], Squad[2] };
		TArray<FSquadRoleAssignment> TwoManRoles;
		AssignSquadRoles(TwoManFireteam, ThreatPosCm, ThreatFwd, PlanetUp, TwoManRoles);
		TestEqual(TEXT("2-fighter fireteam produces 2 role assignments"), TwoManRoles.Num(), 2);
		if (TwoManRoles.Num() == 2)
		{
			TestEqual(TEXT("2-fighter fireteam assigns primary Suppressor"), TwoManRoles[0].Role, ESquadCombatRole::Suppressor);
			TestEqual(TEXT("2-fighter fireteam assigns secondary Flanker"), TwoManRoles[1].Role, ESquadCombatRole::Flanker);
		}

		// Claim role-aware cover for all 3 fighters -> zero duplicate SlotIds / ClaimHandles, Flanker in [35..85] deg LowCover!
		TSet<int32> SquadSlotIds;
		TSet<int32> SquadClaimHandles;
		FSpaceSmartObjectClaim SuppressorClaim;
		FSpaceSmartObjectClaim FlankerClaim;
		for (int32 SquadIdx = 0; SquadIdx < 3; ++SquadIdx)
		{
			FSpaceSmartObjectClaim RoleClaim;
			FVector RolePeekCm = FVector::ZeroVector;
			uint8 RolePeekMode = 0u;
			const bool bClaimed = ClaimRoleAwareTacticalCover(
				Registry,
				Roles[SquadIdx].Role,
				Roles[SquadIdx].FlankSideSign,
				Squad[SquadIdx].PositionCm,
				ThreatPosCm,
				ThreatFwd,
				PlanetUp,
				18.0f,
				Squad[SquadIdx].FighterId,
				RoleClaim,
				RolePeekCm,
				RolePeekMode);
			TestTrue(
				FString::Printf(TEXT("Squad fighter %d (%s) claimed role-aware tactical cover"), Squad[SquadIdx].FighterId, SquadRoleName(Roles[SquadIdx].Role)),
				bClaimed);
			TestFalse(TEXT("Zero duplicate SlotId across 3-fighter squad"), SquadSlotIds.Contains(RoleClaim.SlotId));
			TestFalse(TEXT("Zero duplicate ClaimHandle across 3-fighter squad"), SquadClaimHandles.Contains(RoleClaim.ClaimHandle));
			SquadSlotIds.Add(RoleClaim.SlotId);
			SquadClaimHandles.Add(RoleClaim.ClaimHandle);

			if (Roles[SquadIdx].Role == ESquadCombatRole::Suppressor)
			{
				SuppressorClaim = RoleClaim;
				TestTrue(
					TEXT("Suppressor claims HighCover (or CoverAny) to pin threat"),
					(RoleClaim.SlotKindMask & ESpaceSmartSlotKind::CombatCoverHigh) != 0u);
			}
			else if (Roles[SquadIdx].Role == ESquadCombatRole::Flanker)
			{
				FlankerClaim = RoleClaim;
				TestTrue(
					TEXT("Flanker claims CombatCoverLow on flanking arc"),
					(RoleClaim.SlotKindMask & ESpaceSmartSlotKind::CombatCoverLow) != 0u);
				const double FlankAngleDeg = ComputeFlankAngleOffThreatForwardDeg(
					RoleClaim.EntryStandWorldCm, ThreatPosCm, ThreatFwd, PlanetUp);
				TestTrue(
					FString::Printf(TEXT("Flanker cover sits strictly inside 35..85 deg off threat forward (actual=%.1f deg)"), FlankAngleDeg),
					FlankAngleDeg >= FlankMinAngleDeg && FlankAngleDeg <= FlankMaxAngleDeg);
			}
		}
		TestEqual(TEXT("3-fighter squad holds exact 3 active claims"), Registry.ActiveClaimCount(), 3);
		TestNotEqual(TEXT("Suppressor and Flanker never stack on the same cover prop"), SuppressorClaim.PartId, FlankerClaim.PartId);

		// (b) Live flanked-cover compromise detection (dot < 0.15) + >= 1.8 s hysteresis + protected re-claim!
		const FVector FlankedThreatCm(1400.0, 260.0, 0.0); // Threat flanks around to +X side!
		double InitialProtectedDot = 0.0;
		TestFalse(
			TEXT("Suppressor cover is protected against initial -Y threat (dot >= 0.15)"),
			IsCoverCompromisedByThreat(SuppressorClaim.EntryStandWorldCm, SuppressorClaim.FacingWorld, ThreatPosCm, PlanetUp, InitialProtectedDot));
		TestTrue(TEXT("Initial cover protection dot > 0.35"), InitialProtectedDot > 0.35);

		double FlankedDot = 1.0;
		TestTrue(
			TEXT("Moving threat to +X compromises -Y-facing bulkhead cover (dot < 0.15)"),
			IsCoverCompromisedByThreat(SuppressorClaim.EntryStandWorldCm, SuppressorClaim.FacingWorld, FlankedThreatCm, PlanetUp, FlankedDot));
		TestTrue(
			FString::Printf(TEXT("Compromised protection dot < 0.15 (actual=%.3f)"), FlankedDot),
			FlankedDot < FlankedCoverCompromiseDot);

		// Hysteresis (< 1.8 s) suppresses premature release/oscillation; >= 1.8 s triggers clean release & re-claim!
		TestFalse(
			TEXT("Hysteresis (< 1.8 s) suppresses immediate cover oscillation"),
			ShouldReleaseAndReclaimCover(SuppressorClaim.EntryStandWorldCm, SuppressorClaim.FacingWorld, FlankedThreatCm, PlanetUp, 0.9, FlankedDot));
		TestTrue(
			TEXT("After >= 1.8 s hysteresis, compromised cover triggers release & re-claim"),
			ShouldReleaseAndReclaimCover(SuppressorClaim.EntryStandWorldCm, SuppressorClaim.FacingWorld, FlankedThreatCm, PlanetUp, 2.0, FlankedDot));

		TestTrue(
			TEXT("Release compromised suppressor cover claim cleanly"),
			Registry.ReleaseClaim(SuppressorClaim.ClaimHandle, 8002));
		TestEqual(TEXT("ActiveClaimCount decremented to 2 after release"), Registry.ActiveClaimCount(), 2);

		FSpaceSmartObjectClaim ReclaimedCover;
		FVector ReclaimedPeekCm = FVector::ZeroVector;
		uint8 ReclaimedPeekMode = 0u;
		TestTrue(
			TEXT("ClaimBestTacticalCover re-claims protected +X bulkhead against flanking threat"),
			Registry.ClaimBestTacticalCover(
				SuppressorClaim.EntryStandWorldCm,
				FlankedThreatCm,
				18.0f,
				8002,
				ReclaimedCover,
				ReclaimedPeekCm,
				ReclaimedPeekMode,
				false,
				ESpaceSmartSlotKind::CoverAny));
		TestNotEqual(TEXT("Re-claimed cover is a fresh SlotId"), ReclaimedCover.SlotId, SuppressorClaim.SlotId);
		double ReclaimedDot = 0.0;
		TestFalse(
			TEXT("Re-claimed cover is protected against new +X threat (dot >= 0.15)"),
			IsCoverCompromisedByThreat(ReclaimedCover.EntryStandWorldCm, ReclaimedCover.FacingWorld, FlankedThreatCm, PlanetUp, ReclaimedDot));
		TestTrue(TEXT("Re-claimed cover protection dot > 0.35"), ReclaimedDot > 0.35);
		TestEqual(TEXT("ActiveClaimCount remains 3 with zero leaked claims"), Registry.ActiveClaimCount(), 3);

		// (c) Authentic Peek / Burst / Bounding JogSprint / Reload-in-Cover / Heavy-Fire Dip cadence
		{
			// Flanker bounding cover-to-cover -> JogSprint DB (> 260 cm/s) then CoverLow upon arrival!
			FCombatCadenceInput BoundIn;
			BoundIn.Role = ESquadCombatRole::Flanker;
			BoundIn.DistToThreatCm = 1100.0;
			BoundIn.bHasCover = true;
			BoundIn.bCoverLow = true;
			BoundIn.bAtCoverSpot = false;
			BoundIn.MoveSpeedCmPerSec = BoundingSprintSpeedCm;
			const FCombatCadenceResult BoundRes = EvaluateCombatCadence(BoundIn);
			TestEqual(TEXT("Flanker moving between cover enters BoundingToCover"), BoundRes.Phase, ECombatCadencePhase::BoundingToCover);
			TestTrue(TEXT("Flanker cover-to-cover bound enables JogSprint DB"), BoundRes.bUseJogSprintDb);
			TestEqual(TEXT("Flanker bounding releases CoverState until arrival"), BoundRes.DesiredCoverState, ESpaceNpcCoverState::None);
			FSpaceLocomotionContext BoundLocoCtx;
			BoundLocoCtx.ArmedState = BoundRes.DesiredArmedState;
			BoundLocoCtx.CoverState = BoundRes.DesiredCoverState;
			BoundLocoCtx.bSprintingOrJogging = true;
			const ESpaceLocomotionOverlay BoundOverlay = FSpaceNpcDailySchedule::ResolveLocomotionOverlay(BoundLocoCtx);
			TestEqual(TEXT("Flanker cover-to-cover bound resolves Jog overlay"), BoundOverlay, ESpaceLocomotionOverlay::Jog);
			FSpaceNpcAnimBridgeState BoundBridge;
			BoundBridge.bMetaHumanPipelineActive = true;
			BoundBridge.LayerSpec = FSpaceNpcDailySchedule::ResolveLocomotionLayer(BoundLocoCtx);
			TestEqual(
				TEXT("Flanker cover-to-cover bound routes to PSD_Unarmed_JogSprint"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(BoundBridge, ESpaceStance::Unarmed, static_cast<float>(BoundRes.DesiredMoveSpeedCm)),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Unarmed_JogSprint")));

			// Reload-in-cover dip state (forces ducking behind cover, disables peek, sets UpperBody.WeaponReload)
			FCombatCadenceInput ReloadIn;
			ReloadIn.Role = ESquadCombatRole::Suppressor;
			ReloadIn.DistToThreatCm = 1200.0;
			ReloadIn.bHasCover = true;
			ReloadIn.bCoverLow = true;
			ReloadIn.bAtCoverSpot = true;
			ReloadIn.bPeekWindowOpen = true;
			ReloadIn.bReloading = true;
			const FCombatCadenceResult ReloadRes = EvaluateCombatCadence(ReloadIn);
			TestEqual(TEXT("Reloading in cover enters ReloadingInCover"), ReloadRes.Phase, ECombatCadencePhase::ReloadingInCover);
			TestFalse(TEXT("Reloading in cover disables peek exposure"), ReloadRes.bShouldPeek);
			TestTrue(TEXT("Reloading in cover dips fighter behind cover"), ReloadRes.bShouldDuckInCover);
			TestEqual(TEXT("Reloading in cover selects UpperBody.WeaponReload montage slot"), ReloadRes.DesiredMontageSlot, FName(TEXT("UpperBody.WeaponReload")));

			// Peeking ADS burst in low cover -> PeekingBurst + FullBody.CoverPeek
			FCombatCadenceInput PeekIn = ReloadIn;
			PeekIn.bReloading = false;
			const FCombatCadenceResult PeekRes = EvaluateCombatCadence(PeekIn);
			TestEqual(TEXT("Clear cover window enters PeekingBurst"), PeekRes.Phase, ECombatCadencePhase::PeekingBurst);
			TestTrue(TEXT("PeekingBurst enables peek exposure"), PeekRes.bShouldPeek);
			TestFalse(TEXT("PeekingBurst raises fighter out of duck"), PeekRes.bShouldDuckInCover);
			TestEqual(TEXT("PeekingBurst selects FullBody.CoverPeek"), PeekRes.DesiredMontageSlot, FName(TEXT("FullBody.CoverPeek")));

			// Heavy incoming fire forces dip back behind cover
			FCombatCadenceInput HeavyFireIn = PeekIn;
			HeavyFireIn.bUnderHeavyIncomingFire = true;
			const FCombatCadenceResult HeavyFireRes = EvaluateCombatCadence(HeavyFireIn);
			TestEqual(TEXT("Heavy incoming fire forces HoldingCover dip"), HeavyFireRes.Phase, ECombatCadencePhase::HoldingCover);
			TestFalse(TEXT("Heavy incoming fire suppresses peek"), HeavyFireRes.bShouldPeek);
			TestTrue(TEXT("Heavy incoming fire ducks fighter in cover"), HeavyFireRes.bShouldDuckInCover);
		}

		// (d) Seamless < 2.4 m close-quarters CQC switch -> HandToHandGuard & PSD_Combat_UnarmedCQC DB!
		{
			FCombatCadenceInput FarIn;
			FarIn.DistToThreatCm = 260.0; // 2.6 m >= 2.4 m -> stays ranged
			FarIn.bHasCover = true;
			FarIn.bCoverLow = true;
			FarIn.bAtCoverSpot = true;
			FarIn.bPeekWindowOpen = true;
			const FCombatCadenceResult FarRes = EvaluateCombatCadence(FarIn);
			TestFalse(TEXT("At 2.6 m (>= 2.4 m), fighter stays in ranged cover"), FarRes.bEnterCqc);

			FCombatCadenceInput CloseIn = FarIn;
			CloseIn.DistToThreatCm = 210.0; // 2.1 m < 2.4 m -> seamless CQC switch!
			const FCombatCadenceResult CloseRes = EvaluateCombatCadence(CloseIn);
			TestEqual(TEXT("At 2.1 m (< 2.4 m), fighter enters CloseQuartersCqc"), CloseRes.Phase, ECombatCadencePhase::CloseQuartersCqc);
			TestTrue(TEXT("At 2.1 m (< 2.4 m), bEnterCqc is true"), CloseRes.bEnterCqc);
			TestEqual(TEXT("CQC switch sets ArmedState::HandToHand"), CloseRes.DesiredArmedState, ESpaceNpcArmedState::HandToHand);
			TestEqual(TEXT("CQC switch leaves cover cleanly"), CloseRes.DesiredCoverState, ESpaceNpcCoverState::None);
			TestEqual(TEXT("CQC switch selects UpperBody.MeleeStrike"), CloseRes.DesiredMontageSlot, FName(TEXT("UpperBody.MeleeStrike")));

			FSpaceLocomotionContext CqcLocoCtx;
			CqcLocoCtx.ArmedState = CloseRes.DesiredArmedState;
			CqcLocoCtx.CoverState = CloseRes.DesiredCoverState;
			const ESpaceLocomotionOverlay CqcOverlay = FSpaceNpcDailySchedule::ResolveLocomotionOverlay(CqcLocoCtx);
			TestEqual(TEXT("CQC switch resolves HandToHandGuard overlay"), CqcOverlay, ESpaceLocomotionOverlay::HandToHandGuard);
			FSpaceNpcAnimBridgeState CqcBridge;
			CqcBridge.bMetaHumanPipelineActive = true;
			CqcBridge.LayerSpec = FSpaceNpcDailySchedule::ResolveLocomotionLayer(CqcLocoCtx);
			TestEqual(
				TEXT("CQC switch routes to PSD_Combat_UnarmedCQC Motion Matching DB"),
				USpaceAnimInstance::SelectMotionMatchingDatabasePath(CqcBridge, ESpaceStance::Unarmed, 165.0f),
				FString(TEXT("/Game/Animation/GASP/Databases/PSD_Combat_UnarmedCQC")));

			// Exit hysteresis: at 2.6 m while already in CQC (< 2.8 m) stays in CQC; at 3.1 m cleanly exits back to ranged!
			FCombatCadenceInput StayCqcIn = FarIn;
			StayCqcIn.bWasInCqc = true;
			TestTrue(TEXT("CQC hysteresis holds melee at 2.6 m (< 2.8 m)"), EvaluateCombatCadence(StayCqcIn).bEnterCqc);
			StayCqcIn.DistToThreatCm = 310.0;
			TestFalse(TEXT("CQC hysteresis cleanly returns to ranged at 3.1 m (>= 2.8 m)"), EvaluateCombatCadence(StayCqcIn).bEnterCqc);
		}

		Registry.UnregisterSite(SquadSite);
		TestEqual(TEXT("VS3 squad arena teardown LiveSlotCount == 0"), Registry.LiveSlotCount(), 0);
		TestEqual(TEXT("VS3 squad arena teardown ActiveClaimCount == 0"), Registry.ActiveClaimCount(), 0);
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
