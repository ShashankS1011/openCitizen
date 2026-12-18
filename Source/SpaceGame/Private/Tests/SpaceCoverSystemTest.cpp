// Live UE 5.8 Automation Tests for Division-Style Tactical Cover & Squad Movement System:
//   - Ergonomic height classification & 1.78 m MetaHuman standoff/posture constants
//   - Smart-Object prop extraction (mkh_deployable_cover_barricade, booth, console, ship bulkhead)
//   - Tactical cover scoring: ballistic concealment dot > 0.45, Rifle vs Pistol range, flank bonus,
//     anti-clustering spacing, and unbroken cover-to-cover dash path verification
//   - Strict single-occupant slot claim/release mutex (zero NPC stacking)
//   - Division state machine: ApproachingCover -> CoverIdle -> High/Low peek selection & shoulder flip
//     -> CoverReloading automatic duck-back -> CoverToCoverDash on flank/suppression -> VaultingOverLowCover
//   - Curved-planet non-Z-up tangent-plane invariance
#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "SpaceAnimInstance.h"
#include "SpaceCoverSystem.h"
#include "SpaceSmartObjectRegistry.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceCoverSystemTest,
	"SpaceGame.Combat.DivisionCoverSystem",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSpaceCoverSystemTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// -------------------------------------------------------------------------
	// 1. Ergonomic Height Classification & Canonical Constants
	// -------------------------------------------------------------------------
	TestEqual(TEXT("50 cm obstacle is too low for cover (None)"),
		static_cast<uint8>(FSpaceCoverQuery::ClassifyCoverHeight(50.0f)),
		static_cast<uint8>(ESpaceCoverHeight::None));
	TestEqual(TEXT("84.9 cm obstacle is below low-cover floor (None)"),
		static_cast<uint8>(FSpaceCoverQuery::ClassifyCoverHeight(84.9f)),
		static_cast<uint8>(ESpaceCoverHeight::None));
	TestEqual(TEXT("85 cm obstacle is Low cover"),
		static_cast<uint8>(FSpaceCoverQuery::ClassifyCoverHeight(85.0f)),
		static_cast<uint8>(ESpaceCoverHeight::Low));
	TestEqual(TEXT("110 cm mkh_deployable_cover_barricade is Low cover"),
		static_cast<uint8>(FSpaceCoverQuery::ClassifyCoverHeight(110.0f)),
		static_cast<uint8>(ESpaceCoverHeight::Low));
	TestEqual(TEXT("135 cm heavy crate bank is Low cover"),
		static_cast<uint8>(FSpaceCoverQuery::ClassifyCoverHeight(135.0f)),
		static_cast<uint8>(ESpaceCoverHeight::Low));
	TestEqual(TEXT("155 cm wall meets High cover floor"),
		static_cast<uint8>(FSpaceCoverQuery::ClassifyCoverHeight(155.0f)),
		static_cast<uint8>(ESpaceCoverHeight::High));
	TestEqual(TEXT("165 cm standardized high cover is High"),
		static_cast<uint8>(FSpaceCoverQuery::ClassifyCoverHeight(165.0f)),
		static_cast<uint8>(ESpaceCoverHeight::High));
	TestEqual(TEXT("330 cm ship blast bulkhead is High cover"),
		static_cast<uint8>(FSpaceCoverQuery::ClassifyCoverHeight(330.0f)),
		static_cast<uint8>(ESpaceCoverHeight::High));

	TestEqual(TEXT("Canonical back-offset matches ergonomic_standards / combat_cover 42 cm"),
		SpaceCoverConstants::CoverBackOffsetCm, 42.0f);
	TestEqual(TEXT("LowCover crouch capsule half-height is 62 cm"),
		SpaceCoverConstants::LowCoverCapsuleHalfHeightCm, 62.0f);
	TestEqual(TEXT("Standing/HighCover capsule half-height is 88 cm"),
		SpaceCoverConstants::StandingCapsuleHalfHeightCm, 88.0f);
	TestEqual(TEXT("Ballistic concealment threshold is 0.45"),
		SpaceCoverConstants::ConcealmentDotMin, 0.45f);

	// -------------------------------------------------------------------------
	// 2. Smart-Object Prop Extraction (mkh_deployable_cover_barricade & Bulkhead)
	// -------------------------------------------------------------------------
	FSpaceCoverQuery Query;
	const FSpaceCoverSmartPropDescriptor BarricadeDesc = FSpaceCoverSmartPropDescriptor::MakeDeployableBarricadeDescriptor();
	TestEqual(TEXT("Barricade descriptor prop id matches mkh_deployable_cover_barricade"),
		BarricadeDesc.PropId, FName(TEXT("mkh_deployable_cover_barricade")));
	TestTrue(TEXT("Barricade height is inside canonical 0.95..1.15 m low-cover band"),
		BarricadeDesc.EffectiveHeightM >= 0.95f && BarricadeDesc.EffectiveHeightM <= 1.15f);

	const int32 BarricadeEdges = Query.RegisterSmartObjectProp(
		BarricadeDesc,
		FTransform(FRotator::ZeroRotator, FVector(0.0, 0.0, 0.0)),
		FName(TEXT("PortMeridian")),
		101);
	TestEqual(TEXT("Double-sided deployable barricade registers 2 opposing cover edges"), BarricadeEdges, 2);
	TestEqual(TEXT("2.4 m barricade spawns 2 slots per side (4 slots total)"), Query.SlotCount(), 4);

	const FSpaceCoverSmartPropDescriptor BulkheadDesc = FSpaceCoverSmartPropDescriptor::MakeShipBulkheadDescriptor();
	const int32 BulkheadEdges = Query.RegisterSmartObjectProp(
		BulkheadDesc,
		FTransform(FRotator::ZeroRotator, FVector(1200.0, 0.0, 0.0)),
		FName(TEXT("PortMeridian")),
		102);
	TestEqual(TEXT("Double-sided ship bulkhead registers 2 high-cover edges"), BulkheadEdges, 2);

	// Verify exact 42 cm standoff between SurfaceLocationCm and StandLocationCm on every extracted slot.
	for (int32 EdgeIdx = 1; EdgeIdx <= Query.EdgeCount(); ++EdgeIdx)
	{
		TArray<FSpaceCoverSlot> EdgeSlots;
		Query.GetSlotsForEdge(EdgeIdx, EdgeSlots);
		for (const FSpaceCoverSlot& Slot : EdgeSlots)
		{
			const float StandOffsetCm = static_cast<float>(FVector::Dist(Slot.SurfaceLocationCm, Slot.StandLocationCm));
			TestTrue(TEXT("Slot standoff equals canonical 42 cm back-offset"),
				FMath::IsNearlyEqual(StandOffsetCm, SpaceCoverConstants::CoverBackOffsetCm, 0.1f));
			if (Slot.CoverHeight == ESpaceCoverHeight::High)
			{
				TestFalse(TEXT("High-cover bulkhead slot disables over-top peek"), Slot.bCanPeekOverTop);
				TestFalse(TEXT("High-cover bulkhead slot disables vaulting"), Slot.bCanVaultOver);
			}
			else
			{
				TestTrue(TEXT("Low-cover barricade slot enables over-top peek"), Slot.bCanPeekOverTop);
				TestTrue(TEXT("Low-cover barricade slot enables vaulting"), Slot.bCanVaultOver);
			}
		}
	}

	// Verify zero-leak building teardown.
	const int32 RemovedBldg102 = Query.UnregisterBuilding(FName(TEXT("PortMeridian")), 102);
	TestEqual(TEXT("UnregisterBuilding removed exactly 2 bulkhead edges"), RemovedBldg102, 2);
	TestEqual(TEXT("Only 2 barricade edges remain after building 102 teardown"), Query.EdgeCount(), 2);
	TestEqual(TEXT("Only 4 barricade slots remain after building 102 teardown"), Query.SlotCount(), 4);

	// -------------------------------------------------------------------------
	// 3. Ballistic Concealment, Flank Detection & Occupancy Mutex
	// -------------------------------------------------------------------------
	Query.Reset();
	// Single cover edge along Y at X=0 facing +X toward a threat at X=+1500.
	const int32 FrontEdgeId = Query.RegisterCoverEdge(
		FVector(0.0, -120.0, 0.0),
		FVector(0.0, 120.0, 0.0),
		FVector(1.0, 0.0, 0.0),
		110.0f,
		true,
		true,
		true,
		FName(TEXT("mkh_deployable_cover_barricade")));
	TestTrue(TEXT("Front cover edge registered"), FrontEdgeId != INDEX_NONE);

	TArray<FSpaceCoverSlot> FrontSlots;
	Query.GetSlotsForEdge(FrontEdgeId, FrontSlots);
	TestEqual(TEXT("240 cm edge subdivided into 2 slots"), FrontSlots.Num(), 2);

	float DotVal = 0.0f;
	const bool bFrontConcealed = FSpaceCoverQuery::IsConcealedFromThreat(
		FrontSlots[0].StandLocationCm,
		FrontSlots[0].WallNormal,
		FVector(1500.0, 0.0, 0.0),
		FVector::UpVector,
		DotVal);
	TestTrue(TEXT("Threat in front (+X) yields valid ballistic concealment (dot > 0.45)"), bFrontConcealed);
	TestTrue(TEXT("Concealment dot > 0.90 for straight-ahead threat"), DotVal > 0.90f);

	const bool bSideFlanked = FSpaceCoverQuery::IsFlankedByThreat(
		FrontSlots[0].StandLocationCm,
		FrontSlots[0].WallNormal,
		FVector(-42.0, 900.0, 0.0),
		FVector::UpVector,
		DotVal);
	TestTrue(TEXT("Threat at 90 deg side triggers flank detection (dot < 0.15)"), bSideFlanked);

	const bool bRearFlanked = FSpaceCoverQuery::IsFlankedByThreat(
		FrontSlots[0].StandLocationCm,
		FrontSlots[0].WallNormal,
		FVector(-800.0, 0.0, 0.0),
		FVector::UpVector,
		DotVal);
	TestTrue(TEXT("Threat behind cover (-X) triggers flank detection"), bRearFlanked);
	TestTrue(TEXT("Rear threat concealment dot is negative"), DotVal < -0.5f);

	// Strict occupancy claim mutex (two NPCs never stack in the same slot).
	int32 HandleNpc1 = INDEX_NONE;
	int32 HandleNpc2 = INDEX_NONE;
	TestTrue(TEXT("NPC 10 claims slot 0"), Query.ClaimSlot(FrontSlots[0].SlotId, 10, HandleNpc1));
	TestFalse(TEXT("NPC 20 cannot steal slot 0 already claimed by NPC 10"), Query.ClaimSlot(FrontSlots[0].SlotId, 20, HandleNpc2));
	TestFalse(TEXT("NPC 20 cannot release NPC 10's claim"), Query.ReleaseSlot(FrontSlots[0].SlotId, 20));
	TestEqual(TEXT("ClaimedSlotCount remains 1"), Query.ClaimedSlotCount(), 1);
	TestTrue(TEXT("NPC 10 cleanly releases slot 0"), Query.ReleaseSlot(FrontSlots[0].SlotId, 10));
	TestEqual(TEXT("ClaimedSlotCount drops to 0 after release"), Query.ClaimedSlotCount(), 0);
	TestTrue(TEXT("NPC 20 can claim slot 0 after NPC 10 releases it"), Query.ClaimSlot(FrontSlots[0].SlotId, 20, HandleNpc2));
	Query.ReleaseAllSlotsForOccupant(20);
	TestEqual(TEXT("ReleaseAllSlotsForOccupant leaves 0 claims"), Query.ClaimedSlotCount(), 0);

	// -------------------------------------------------------------------------
	// 4. Tactical Scoring: Rifle vs Pistol Range, Flank Bonus, Anti-Clustering & Dash Path
	// -------------------------------------------------------------------------
	Query.Reset();
	// Threat stands at X = 2200, Y = 0, facing -X (toward X=0).
	const FVector ThreatPos(2200.0, 0.0, 0.0);
	const FVector ThreatFwd(-1.0, 0.0, 0.0);

	// Edge A: 16 m from threat (optimal Rifle range), straight ahead of threat (0 deg).
	const int32 RifleRangeEdge = Query.RegisterCoverEdge(
		FVector(600.0, -70.0, 0.0),
		FVector(600.0, 70.0, 0.0),
		FVector(1.0, 0.0, 0.0),
		108.0f);
	// Edge B: 7 m from threat (optimal Pistol range), straight ahead of threat.
	const int32 PistolRangeEdge = Query.RegisterCoverEdge(
		FVector(1500.0, -70.0, 0.0),
		FVector(1500.0, 70.0, 0.0),
		FVector(1.0, 0.0, 0.0),
		108.0f);

	FSpaceCoverQueryParams RifleParams;
	RifleParams.SearchOriginCm = FVector(1050.0, 0.0, 0.0); // Equidistant (450 cm) from Edge A and Edge B!
	RifleParams.ThreatLocationCm = ThreatPos;
	RifleParams.RequesterId = 100;
	RifleParams.WeaponStance = ESpaceStance::Rifle;
	const FSpaceCoverQueryResult RiflePick = Query.FindBestCover(RifleParams);
	TestTrue(TEXT("Rifle query found valid cover"), RiflePick.bFound);
	TestEqual(TEXT("Rifle prefers 16 m optimal range cover over 7 m close cover"), RiflePick.Edge.EdgeId, RifleRangeEdge);

	FSpaceCoverQueryParams PistolParams = RifleParams;
	PistolParams.WeaponStance = ESpaceStance::Pistol;
	const FSpaceCoverQueryResult PistolPick = Query.FindBestCover(PistolParams);
	TestTrue(TEXT("Pistol query found valid cover"), PistolPick.bFound);
	TestEqual(TEXT("Pistol prefers 7 m optimal range cover over 16 m distant cover"), PistolPick.Edge.EdgeId, PistolRangeEdge);

	// Flanking angle bonus test: compare equidistant frontal cover (0 deg) vs 60 deg flank cover.
	Query.Reset();
	const double RingDist = 1400.0;
	const FVector FrontalCenter = ThreatPos + FVector(-RingDist, 0.0, 0.0);
	const FVector FlankDir = FVector(-FMath::Cos(FMath::DegreesToRadians(60.0)), FMath::Sin(FMath::DegreesToRadians(60.0)), 0.0);
	const FVector FlankCenter = ThreatPos + FlankDir * RingDist;
	const FVector FlankNormal = (ThreatPos - FlankCenter).GetSafeNormal();
	const FVector FlankRight = FVector::CrossProduct(FVector::UpVector, FlankNormal).GetSafeNormal();

	const int32 FrontalEdge = Query.RegisterCoverEdge(
		FrontalCenter - FVector(0.0, 70.0, 0.0),
		FrontalCenter + FVector(0.0, 70.0, 0.0),
		FVector(1.0, 0.0, 0.0),
		110.0f);
	const int32 FlankEdge = Query.RegisterCoverEdge(
		FlankCenter - FlankRight * 70.0,
		FlankCenter + FlankRight * 70.0,
		FlankNormal,
		110.0f);

	FSpaceCoverQueryParams FlankParams;
	FlankParams.SearchOriginCm = (FrontalCenter + FlankCenter) * 0.5; // Equidistant from both edges
	FlankParams.ThreatLocationCm = ThreatPos;
	FlankParams.ThreatForwardDir = ThreatFwd;
	FlankParams.RequesterId = 101;
	FlankParams.WeaponStance = ESpaceStance::Rifle;
	FlankParams.bPreferFlanking = true;
	const FSpaceCoverQueryResult FlankPick = Query.FindBestCover(FlankParams);
	TestTrue(TEXT("Flank query found valid cover"), FlankPick.bFound);
	TestEqual(TEXT("Flank scoring prefers 60 deg flanking cover over frontal 0 deg cover"), FlankPick.Edge.EdgeId, FlankEdge);
	TestTrue(TEXT("Flanking cover received positive FlankBonusScore"), FlankPick.Score.FlankBonusScore > 15.0f);
	(void)FrontalEdge;

	// Anti-clustering spacing test: two symmetric covers, squadmate occupies slot near Cover 1 -> NPC 2 picks Cover 2.
	Query.Reset();
	const int32 LeftBarricade = Query.RegisterCoverEdge(
		FVector(600.0, -420.0, 0.0),
		FVector(600.0, -180.0, 0.0),
		FVector(1.0, 0.0, 0.0),
		110.0f);
	const int32 RightBarricade = Query.RegisterCoverEdge(
		FVector(600.0, 180.0, 0.0),
		FVector(600.0, 420.0, 0.0),
		FVector(1.0, 0.0, 0.0),
		110.0f);

	TArray<FSpaceCoverSlot> LeftSlots;
	Query.GetSlotsForEdge(LeftBarricade, LeftSlots);
	TestEqual(TEXT("Left barricade has 2 slots"), LeftSlots.Num(), 2);
	int32 SquadmateHandle = INDEX_NONE;
	TestTrue(TEXT("Squadmate 1 claims left barricade slot 0"), Query.ClaimSlot(LeftSlots[0].SlotId, 1, SquadmateHandle));

	FSpaceCoverQueryParams SpreadParams;
	SpreadParams.SearchOriginCm = FVector(450.0, 0.0, 0.0);
	SpreadParams.ThreatLocationCm = ThreatPos;
	SpreadParams.RequesterId = 2;
	SpreadParams.WeaponStance = ESpaceStance::Rifle;
	const FSpaceCoverQueryResult SpreadPick = Query.FindBestCover(SpreadParams);
	TestTrue(TEXT("Squadmate 2 finds cover"), SpreadPick.bFound);
	TestEqual(TEXT("Anti-clustering directs Squadmate 2 to open Right barricade rather than crowding Squadmate 1"),
		SpreadPick.Edge.EdgeId, RightBarricade);

	// Dash-path clear predicate test: block RightBarricade -> must select LeftBarricade slot 1 instead.
	SpreadParams.bRequireDashPathClear = true;
	SpreadParams.DashPathClearPredicate = [](const FVector& /*FromCm*/, const FVector& ToCm) -> bool
	{
		return ToCm.Y < 0.0; // Only negative-Y dash corridor is clear
	};
	const FSpaceCoverQueryResult DashFilteredPick = Query.FindBestCover(SpreadParams);
	TestTrue(TEXT("Dash-filtered query found clear-corridor fallback"), DashFilteredPick.bFound);
	TestEqual(TEXT("Dash-filtered query avoided blocked Right barricade"), DashFilteredPick.Edge.EdgeId, LeftBarricade);

	// -------------------------------------------------------------------------
	// 5. High vs Low Peek Selection, Shoulder Flipping & Cover-Reload Ducking
	// -------------------------------------------------------------------------
	Query.Reset();
	const int32 LowEdgeId = Query.RegisterCoverEdge(
		FVector(0.0, -140.0, 0.0),
		FVector(0.0, 140.0, 0.0),
		FVector(1.0, 0.0, 0.0),
		110.0f,
		true,
		true,
		true,
		FName(TEXT("mkh_deployable_cover_barricade")));
	const int32 HighEdgeId = Query.RegisterCoverEdge(
		FVector(0.0, 600.0, 0.0),
		FVector(0.0, 860.0, 0.0),
		FVector(1.0, 0.0, 0.0),
		240.0f,
		true,
		true,
		false,
		FName(TEXT("aw_int_armored_blast_bulkhead_4m")));

	TArray<FSpaceCoverSlot> LowSlots;
	Query.GetSlotsForEdge(LowEdgeId, LowSlots);
	TArray<FSpaceCoverSlot> HighSlots;
	Query.GetSlotsForEdge(HighEdgeId, HighSlots);
	TestTrue(TEXT("Low and High test slots created"), LowSlots.Num() >= 1 && HighSlots.Num() >= 1);

	// 5A. Low cover: Exposed -> ApproachingCover -> CoverIdle -> CoverPeekOverTop -> CoverReloading (auto-duck!) -> CoverIdle
	FSpaceDivisionCoverController LowCtrl;
	int32 LowHandle = INDEX_NONE;
	TestTrue(TEXT("Claim low cover slot"), Query.ClaimSlot(LowSlots[0].SlotId, 501, LowHandle));
	TestTrue(TEXT("Assign low cover slot"), LowCtrl.AssignClaimedSlot(LowSlots[0].SlotId, LowHandle, Query, false));
	TestEqual(TEXT("Starts in ApproachingCover"),
		static_cast<uint8>(LowCtrl.GetState()),
		static_cast<uint8>(ESpaceCoverState::ApproachingCover));

	FSpaceDivisionCoverInput LowIn;
	LowIn.OccupantId = 501;
	LowIn.ActorLocationCm = LowSlots[0].StandLocationCm;
	LowIn.ThreatLocationCm = FVector(1600.0, 0.0, 0.0);
	LowIn.bHasThreat = true;
	LowIn.bWantsToFire = true;
	LowIn.CoverCooldownSec = 0.2f;
	LowIn.BurstDurationSec = 1.5f;
	LowIn.ReloadDurationSec = 0.6f;

	// Arrive at cover -> CoverIdle
	FSpaceCoverAnimSnapshot Snap = LowCtrl.Tick(0.1f, LowIn, Query);
	TestEqual(TEXT("Arriving at low slot settles into CoverIdle"),
		static_cast<uint8>(Snap.CoverState),
		static_cast<uint8>(ESpaceCoverState::CoverIdle));
	TestEqual(TEXT("Low cover snapshot reports ESpaceCoverHeight::Low"),
		static_cast<uint8>(Snap.CoverHeight),
		static_cast<uint8>(ESpaceCoverHeight::Low));
	TestEqual(TEXT("Low cover snapshot back-offset is canonical 42 cm"),
		Snap.BackOffsetCm, SpaceCoverConstants::CoverBackOffsetCm);
	TestTrue(TEXT("Back is flush to wall in CoverIdle"), Snap.bBackFlushToWall);

	// Advance cooldown -> must select CoverPeekOverTop for low barricade
	for (int32 i = 0; i < 6; ++i)
	{
		Snap = LowCtrl.Tick(0.1f, LowIn, Query);
	}
	TestEqual(TEXT("Low cover transitions to CoverPeekOverTop"),
		static_cast<uint8>(Snap.CoverState),
		static_cast<uint8>(ESpaceCoverState::CoverPeekOverTop));
	TestEqual(TEXT("Pop-up peek sets LegacyBridgePeekMode == 1"), Snap.LegacyBridgePeekMode, static_cast<uint8>(1));
	TestTrue(TEXT("PeekAlpha ramps above 0.65 enabling weapon discharge"), Snap.PeekAlpha >= 0.65f && Snap.bCanFireWeapon);

	// Trigger reload mid-peek -> MUST automatically duck back behind cover into CoverReloading!
	LowIn.bWantsReload = true;
	LowIn.bIsReloading = true;
	for (int32 i = 0; i < 6; ++i)
	{
		Snap = LowCtrl.Tick(0.1f, LowIn, Query);
	}
	TestEqual(TEXT("Reloading mid-peek automatically ducks into CoverReloading"),
		static_cast<uint8>(Snap.CoverState),
		static_cast<uint8>(ESpaceCoverState::CoverReloading));
	TestTrue(TEXT("Ducked CoverReloading drives PeekAlpha back to 0"), Snap.PeekAlpha <= 0.05f);
	TestTrue(TEXT("Ducked CoverReloading restores full low-cover CrouchAlpha -> 1.0"), Snap.CrouchAlpha >= 0.95f);
	TestTrue(TEXT("Ducked CoverReloading presses back flush to cover and blocks firing"),
		Snap.bBackFlushToWall && !Snap.bCanFireWeapon);
	TestTrue(TEXT("Low cover crouch capsule half-height drops to 62 cm"),
		FMath::IsNearlyEqual(Snap.CapsuleHalfHeightCm, SpaceCoverConstants::LowCoverCapsuleHalfHeightCm, 1.0f));

	// Finish reload -> returns cleanly to CoverIdle
	LowIn.bWantsReload = false;
	LowIn.bIsReloading = false;
	for (int32 i = 0; i < 8; ++i)
	{
		Snap = LowCtrl.Tick(0.1f, LowIn, Query);
		if (Snap.CoverState == ESpaceCoverState::CoverIdle)
		{
			break;
		}
	}
	TestEqual(TEXT("Completed reload returns cleanly to CoverIdle"),
		static_cast<uint8>(Snap.CoverState),
		static_cast<uint8>(ESpaceCoverState::CoverIdle));

	// Low cover vaulting -> VaultingOverLowCover -> Exposed & slot released!
	LowIn.bWantsToFire = false;
	LowIn.bWantsVault = true;
	LowIn.bAutoSeekCover = false;
	Snap = LowCtrl.Tick(0.05f, LowIn, Query);
	TestEqual(TEXT("Vault request enters VaultingOverLowCover"),
		static_cast<uint8>(Snap.CoverState),
		static_cast<uint8>(ESpaceCoverState::VaultingOverLowCover));
	TestTrue(TEXT("Vault snapshot sets bVaulting"), Snap.bVaulting);
	LowIn.bWantsVault = false;
	for (int32 i = 0; i < 10; ++i)
	{
		Snap = LowCtrl.Tick(0.1f, LowIn, Query);
	}
	TestEqual(TEXT("Finished vault exits cleanly to Exposed"),
		static_cast<uint8>(Snap.CoverState),
		static_cast<uint8>(ESpaceCoverState::Exposed));
	TestFalse(TEXT("Vaulting released the original low-cover slot"), Query.FindSlot(LowSlots[0].SlotId)->IsClaimed());

	// 5B. High cover: NEVER peeks over top; picks Left/Right corner and flips shoulders cleanly along edge!
	FSpaceDivisionCoverController HighCtrl;
	int32 HighHandle = INDEX_NONE;
	TestTrue(TEXT("Claim high cover slot"), Query.ClaimSlot(HighSlots[0].SlotId, 502, HighHandle));
	TestTrue(TEXT("Assign high cover slot"), HighCtrl.AssignClaimedSlot(HighSlots[0].SlotId, HighHandle, Query, true));

	FSpaceDivisionCoverInput HighIn;
	HighIn.OccupantId = 502;
	HighIn.ActorLocationCm = HighSlots[0].StandLocationCm;
	HighIn.ThreatLocationCm = FVector(1600.0, 730.0, 0.0);
	HighIn.bHasThreat = true;
	HighIn.bWantsToFire = true;
	HighIn.CoverCooldownSec = 0.2f;

	for (int32 i = 0; i < 6; ++i)
	{
		Snap = HighCtrl.Tick(0.1f, HighIn, Query);
	}
	TestTrue(TEXT("High cover peeks around a corner (NEVER CoverPeekOverTop)"),
		Snap.CoverState == ESpaceCoverState::CoverPeekLeftCorner ||
		Snap.CoverState == ESpaceCoverState::CoverPeekRightCorner);
	TestTrue(TEXT("High cover stays standing (CrouchAlpha == 0, CapsuleHalfHeightCm == 88)"),
		FMath::IsNearlyZero(Snap.CrouchAlpha, 0.05f) &&
		FMath::IsNearlyEqual(Snap.CapsuleHalfHeightCm, SpaceCoverConstants::StandingCapsuleHalfHeightCm, 1.0f));

	// Slide right along High cover edge -> flips shoulder cleanly to RightShoulder!
	HighIn.bWantsToFire = false;
	HighCtrl.Tick(0.1f, HighIn, Query); // back to CoverIdle
	HighIn.DesiredEdgeSlideAxis = 1.0f;
	for (int32 i = 0; i < 20; ++i)
	{
		Snap = HighCtrl.Tick(0.1f, HighIn, Query);
	}
	TestEqual(TEXT("Sliding right along high cover enters CoverMoveAlongEdge"),
		static_cast<uint8>(Snap.CoverState),
		static_cast<uint8>(ESpaceCoverState::CoverMoveAlongEdge));
	TestEqual(TEXT("Reaching right corner sets FacingShoulder to RightShoulder"),
		static_cast<uint8>(Snap.FacingShoulder),
		static_cast<uint8>(ESpaceCoverFacing::RightShoulder));

	// Slide left along High cover edge -> flips shoulder cleanly to LeftShoulder!
	HighIn.DesiredEdgeSlideAxis = -1.0f;
	for (int32 i = 0; i < 30; ++i)
	{
		Snap = HighCtrl.Tick(0.1f, HighIn, Query);
	}
	TestEqual(TEXT("Reaching left corner flips FacingShoulder to LeftShoulder"),
		static_cast<uint8>(Snap.FacingShoulder),
		static_cast<uint8>(ESpaceCoverFacing::LeftShoulder));

	// -------------------------------------------------------------------------
	// 6. Division Cover-to-Cover Dash on Flank & Heavy Suppression
	// -------------------------------------------------------------------------
	Query.Reset();
	// Edge 1 protects from +X threats (at origin).
	const int32 Edge1Id = Query.RegisterCoverEdge(
		FVector(0.0, -110.0, 0.0),
		FVector(0.0, 110.0, 0.0),
		FVector(1.0, 0.0, 0.0),
		110.0f);
	// Edge 2 (6 m away at X = -200, Y = -600) protects from +Y threats (when threat flanks to +Y!).
	const int32 Edge2Id = Query.RegisterCoverEdge(
		FVector(-320.0, -600.0, 0.0),
		FVector(-80.0, -600.0, 0.0),
		FVector(0.0, 1.0, 0.0),
		110.0f);

	TArray<FSpaceCoverSlot> E1Slots;
	Query.GetSlotsForEdge(Edge1Id, E1Slots);
	TArray<FSpaceCoverSlot> E2Slots;
	Query.GetSlotsForEdge(Edge2Id, E2Slots);

	FSpaceDivisionCoverController DashCtrl;
	int32 E1Handle = INDEX_NONE;
	TestTrue(TEXT("Claim initial cover Edge 1"), Query.ClaimSlot(E1Slots[0].SlotId, 777, E1Handle));
	TestTrue(TEXT("Start settled in Edge 1 CoverIdle"), DashCtrl.AssignClaimedSlot(E1Slots[0].SlotId, E1Handle, Query, true));

	// Threat flanks around to Y = +1000 (90+ deg to the side of Edge 1 -> dot < 0.15, while Edge 2 faces +Y with dot ~ 1.0!).
	FSpaceDivisionCoverInput DashIn;
	DashIn.OccupantId = 777;
	DashIn.ActorLocationCm = E1Slots[0].StandLocationCm;
	DashIn.ThreatLocationCm = FVector(-150.0, 1000.0, 0.0);
	DashIn.bHasThreat = true;
	DashIn.bAllowCoverToCoverDash = true;
	DashIn.MaxDashDistanceCm = 1200.0f;

	Snap = DashCtrl.Tick(0.1f, DashIn, Query);
	TestEqual(TEXT("Flanked combatant immediately launches CoverToCoverDash"),
		static_cast<uint8>(Snap.CoverState),
		static_cast<uint8>(ESpaceCoverState::CoverToCoverDash));
	TestEqual(TEXT("CoverToCoverDash runs at Division 360 cm/s dash speed"),
		Snap.DashSpeedCmPerSec, SpaceCoverConstants::CoverToCoverDashSpeedCm);
	TestEqual(TEXT("Controller switched claim to Edge 2"), DashCtrl.GetActiveEdgeId(), Edge2Id);
	TestFalse(TEXT("Old Edge 1 slot was cleanly released upon dash start"), Query.FindSlot(E1Slots[0].SlotId)->IsClaimed());
	TestEqual(TEXT("Exactly 1 slot remains claimed globally (zero claim leaks)"), Query.ClaimedSlotCount(), 1);

	// Advance dash until arrival at Edge 2 -> settles smoothly into CoverIdle!
	for (int32 Step = 0; Step < 30; ++Step)
	{
		DashIn.ActorLocationCm = Snap.DesiredActorLocationCm;
		Snap = DashCtrl.Tick(0.1f, DashIn, Query);
		if (Snap.CoverState == ESpaceCoverState::CoverIdle)
		{
			break;
		}
	}
	TestEqual(TEXT("CoverToCoverDash settles cleanly into CoverIdle behind Edge 2"),
		static_cast<uint8>(Snap.CoverState),
		static_cast<uint8>(ESpaceCoverState::CoverIdle));
	TestTrue(TEXT("Settled behind Edge 2 with back flush to wall"), Snap.bBackFlushToWall);

	// Moderate suppression behind valid Edge 2 triggers CoverBlindFire!
	DashIn.bWantsToFire = true;
	DashIn.bUnderSuppression = true;
	DashIn.SuppressionLevel01 = 0.65f;
	DashIn.CoverCooldownSec = 0.15f;
	for (int32 i = 0; i < 6; ++i)
	{
		Snap = DashCtrl.Tick(0.1f, DashIn, Query);
	}
	TestEqual(TEXT("Suppressed fire behind cover transitions to CoverBlindFire"),
		static_cast<uint8>(Snap.CoverState),
		static_cast<uint8>(ESpaceCoverState::CoverBlindFire));
	TestTrue(TEXT("CoverBlindFire keeps back flush while BlindFireAlpha rises"),
		Snap.bBackFlushToWall && Snap.BlindFireAlpha >= 0.5f);

	// -------------------------------------------------------------------------
	// 7. Curved-Planet Non-Z-Up Tangent-Plane Invariance (Planet Equator +X Up)
	// -------------------------------------------------------------------------
	Query.Reset();
	const FVector EquatorUp(1.0, 0.0, 0.0);
	const FVector EquatorWallNormal(0.0, 1.0, 0.0); // Tangent to +X up
	const int32 EquatorEdge = Query.RegisterCoverEdge(
		FVector(0.0, 0.0, -120.0),
		FVector(0.0, 0.0, 120.0),
		EquatorWallNormal,
		110.0f,
		true,
		true,
		true,
		FName(TEXT("mkh_deployable_cover_barricade")),
		NAME_None,
		INDEX_NONE,
		EquatorUp);
	TestTrue(TEXT("Equator (+X up) cover edge registered cleanly"), EquatorEdge != INDEX_NONE);

	TArray<FSpaceCoverSlot> EquatorSlots;
	Query.GetSlotsForEdge(EquatorEdge, EquatorSlots);
	TestTrue(TEXT("Equator cover edge produced valid slots"), EquatorSlots.Num() >= 1);

	float EquatorDot = 0.0f;
	const bool bEquatorConcealed = FSpaceCoverQuery::IsConcealedFromThreat(
		EquatorSlots[0].StandLocationCm,
		EquatorSlots[0].WallNormal,
		FVector(0.0, 1200.0, 0.0),
		EquatorUp,
		EquatorDot);
	TestTrue(TEXT("Curved-planet +X-up concealment math works identically to +Z-up"),
		bEquatorConcealed && EquatorDot > 0.90f);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
