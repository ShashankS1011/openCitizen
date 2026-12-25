// Live UE 5.8 Automation Test for Phase B Vertical Slice 1:
//   - Standalone zero-actor FSpaceSmartObjectRegistry (16 m 2D spatial hash)
//   - Loading Content/Animation/SmartObjects/prop_interaction_registry.json (49+ props, 14+ VS1 families)
//   - Exact local->world cm transform math (bModularYMirror true/false + 3D planet-up rotation)
//   - Bulk registration benchmark (2,000+ prop instances / > 4,000 live slots in < 20 ms)
//   - Strict zero-double-booking claims, paired-conversation partner slots, & caller role filtering
//   - Zero-leak UnregisterBuilding / UnregisterSite teardown & free-list slot reuse
//   - GetMoodCurves RigLogic facial & posture targets across Neutral / Cheerful / Defensive / Angry
#if WITH_DEV_AUTOMATION_TESTS

#include "HAL/PlatformTime.h"
#include "Misc/AutomationTest.h"
#include "SpaceSmartObjectRegistry.h"
#include "../SpacePieceFronts.h"
#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceSmartObjectTest, "SpaceGame.NPC.SmartObjects",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceSmartObjectTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// -------------------------------------------------------------------------
	// 1. Load canonical Content/Animation/SmartObjects/prop_interaction_registry.json
	// -------------------------------------------------------------------------
	FSpaceSmartObjectRegistry Registry;
	const FString RegistryPath = FSpaceSmartObjectRegistry::ResolveDefaultRegistryPath();
	FString LoadError;
	const bool bLoaded = Registry.LoadFromFile(RegistryPath, &LoadError);
	TestTrue(FString::Printf(TEXT("LoadFromFile(%s) succeeded (%s)"), *RegistryPath, *LoadError), bLoaded);
	if (!bLoaded)
	{
		return false;
	}

	TestTrue(
		FString::Printf(TEXT("PropDefinitionCount >= 49 (actual=%d)"), Registry.PropDefinitionCount()),
		Registry.PropDefinitionCount() >= 49);
	TestTrue(
		FString::Printf(TEXT("DistinctFamilyCount >= 14 (actual=%d)"), Registry.DistinctFamilyCount()),
		Registry.DistinctFamilyCount() >= 14);
	TestTrue(
		FString::Printf(TEXT("ShipStationTemplateCount >= 5 (actual=%d)"), Registry.ShipStationTemplateCount()),
		Registry.ShipStationTemplateCount() >= 5);
	TestTrue(
		FString::Printf(TEXT("ShipStationSummaries >= 8 V7 ships (actual=%d)"), Registry.GetShipStationSummaries().Num()),
		Registry.GetShipStationSummaries().Num() >= 8);

	// Verify every loaded prop definition has valid slot kinds and contextual anim paths.
	for (const FSpacePropInteractionDef& Def : Registry.GetPropDefs())
	{
		TestTrue(FString::Printf(TEXT("Prop %s has >= 1 slot"), *Def.PartId), Def.Slots.Num() >= 1);
		for (const FSpaceSmartObjectSlotDef& SDef : Def.Slots)
		{
			TestTrue(
				FString::Printf(TEXT("Prop %s.%s resolved valid SlotKindMask (%s)"), *Def.PartId, *SDef.SlotName, *SDef.SlotKindName),
				SDef.SlotKindMask != ESpaceSmartSlotKind::None);
			TestFalse(
				FString::Printf(TEXT("Prop %s.%s has ContextualAnimPath"), *Def.PartId, *SDef.SlotName),
				SDef.ContextualAnimPath.IsEmpty());
		}
	}

	// Verify lookup by part_id, UE static mesh path, arch_* ensemble id, and family alias.
	const FSpacePropInteractionDef* BoothDef = Registry.FindPropDef(TEXT("mkf_padded_booth_table_4m"));
	TestNotNull(TEXT("Lookup mkf_padded_booth_table_4m by part_id"), BoothDef);
	if (BoothDef != nullptr)
	{
		TestEqual(TEXT("mkf_padded_booth_table_4m has 4 slots"), BoothDef->Slots.Num(), 4);
	}

	const FSpacePropInteractionDef* BarDef = Registry.FindPropDef(TEXT("mku_noodle_bar_counter_4m"));
	TestNotNull(TEXT("Lookup mku_noodle_bar_counter_4m by part_id"), BarDef);
	if (BarDef != nullptr)
	{
		TestEqual(TEXT("mku_noodle_bar_counter_4m has 4 slots"), BarDef->Slots.Num(), 4);
	}

	// Whoever uses a piece has its front before them: by the models, not by the registry's own word.
	int32 Judged = 0;
	for (const FSpacePropInteractionDef& Def : Registry.GetPropDefs())
	{
		for (const FSpaceSmartObjectSlotDef& Slot : Def.Slots)
		{
			const TOptional<bool> Holds = SpacePieceFronts::Holds(Def, Slot);
			if (Holds.IsSet()) { ++Judged; TestTrue(FString::Printf(TEXT("%s.%s is at the right side of the piece"), *Def.PartId, *Slot.SlotName), Holds.GetValue()); }
		}
	}
	TestTrue(FString::Printf(TEXT("Places judged by the front of their piece (%d)"), Judged), Judged >= 34);

	// The first registry and the present one give the same places, and none is moved twice.
	for (const SpacePieceFronts::FMoved& Each : SpacePieceFronts::Moved)
	{
		for (const bool bFirst : {true, false})
		{
			if (!bFirst && Each.Faces == 0.) { continue; }
			const FVector At = bFirst ? FVector(.3, Each.WasY, 0.) : Each.Entry;
			const double Looks = bFirst ? (Each.WasY > 0. ? -1. : 1.) : Each.Faces;
			const FString Json = FString::Printf(TEXT("{\"props\":[{\"part_id\":\"%s\",\"family\":\"test\",\"slots\":[{\"slot_name\":\"%s\",\"slot_kind\":\"%s\",\"entry_stand_local_m\":[%f,%f,0],\"facing_local\":[0,%f,0],\"hand_ik_target_local_m\":[%f,%f,%f]}]}]}"),
				Each.Part, Each.Slot, FCString::Strcmp(Each.Slot, TEXT("vendor_post")) == 0 || FCString::Strcmp(Each.Slot, TEXT("bartender_station")) == 0 ? TEXT("stand_vendor_counter") : TEXT("stand_kiosk_browse"), At.X, At.Y, Looks, Each.Hand.X, bFirst ? -Each.Hand.Y : Each.Hand.Y, Each.Hand.Z);
			TSharedPtr<FJsonObject> Root;
			FSpaceSmartObjectRegistry Small;
			const FString Called = FString::Printf(TEXT("%s.%s from the %s registry"), Each.Part, Each.Slot, bFirst ? TEXT("first") : TEXT("present"));
			TestTrue(Called+TEXT(" loads"), FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Json), Root) && Small.LoadFromJsonObject(Root));
			const FSpacePropInteractionDef* Def = Small.FindPropDef(Each.Part);
			if (!Def) { AddError(Called+TEXT(" is missing")); continue; }
			if (Each.Faces == 0.) { TestEqual(Called+TEXT(" is left out"), Def->Slots.Num(), 0); continue; }
			if (Def->Slots.Num() != 1) { AddError(Called+TEXT(" has not its one place")); continue; }
			TestTrue(Called+TEXT(" stands right"), Def->Slots[0].EntryStandLocalM.Equals(Each.Entry, .001) && Def->Slots[0].HandIKTargetLocalM.Equals(Each.Hand, .001) && FMath::IsNearlyEqual(Def->Slots[0].FacingLocal.Y, Each.Faces, .001));
			TestTrue(Called+TEXT(" has the front where it belongs"), SpacePieceFronts::Holds(*Def, Def->Slots[0]).Get(false));
		}
	}

	// Tram and coach: on the cabin floor, on its real seats, nobody in the joint between the cars, nobody seated where there is no seat.
	if (const FSpacePropInteractionDef* Tram = Registry.FindPropDef(TEXT("mktr_street_tram_articulated_car_12m")))
	{
		TestEqual(TEXT("Tram places"), Tram->Slots.Num(), 4);
		for (const FSpaceSmartObjectSlotDef& Slot : Tram->Slots) { TestTrue(Slot.SlotName+TEXT(" is on a seat of the tram"), Slot.bHasSeatHip && FMath::Abs(FMath::Abs(Slot.SeatHipLocalM.X)-4.) < .5 && FMath::IsNearlyEqual(Slot.EntryStandLocalM.Z, .86, .02) && FMath::IsNearlyEqual(Slot.SeatHipLocalM.Z, 1.26, .05)); }
	}
	else { AddError(TEXT("no tram in the registry")); }
	if (const FSpacePropInteractionDef* Coach = Registry.FindPropDef(TEXT("mktr_maglev_passenger_coach_14m")))
	{
		TestEqual(TEXT("Coach places"), Coach->Slots.Num(), 8);
		for (const FSpaceSmartObjectSlotDef& Slot : Coach->Slots) { TestTrue(Slot.SlotName+TEXT(" stands on the floor of the coach"), !Slot.bHasSeatHip && Slot.SlotKindMask == ESpaceSmartSlotKind::StandElevatorRide && FMath::IsNearlyEqual(Slot.EntryStandLocalM.Z, 1.56, .02)); }
	}
	else { AddError(TEXT("no coach in the registry")); }

	const FSpacePropInteractionDef* ChairByPath = Registry.FindPropDef(
		TEXT("/Game/Art/Modular/MicroKit/SM_mk_int_ergo_chair.SM_mk_int_ergo_chair"));
	TestNotNull(TEXT("Lookup mk_int_ergo_chair by UE StaticMesh path"), ChairByPath);
	if (ChairByPath != nullptr)
	{
		TestEqual(TEXT("Chair lookup resolved part_id"), ChairByPath->PartId, FString(TEXT("mk_int_ergo_chair")));
		TestEqual(TEXT("Chair has 1 slot"), ChairByPath->Slots.Num(), 1);
	}

	const FSpacePropInteractionDef* CushionArchDef = Registry.FindPropDef(TEXT("arch_kharis_low_table_cushions"));
	TestNotNull(TEXT("Lookup arch_kharis_low_table_cushions ensemble"), CushionArchDef);
	if (CushionArchDef != nullptr)
	{
		TestEqual(TEXT("arch_kharis_low_table_cushions has 4 slots"), CushionArchDef->Slots.Num(), 4);
	}

	const FSpacePropInteractionDef* BenchByFamily = Registry.FindPropDef(TEXT("plaza_bench"));
	TestNotNull(TEXT("Lookup plaza_bench by family alias"), BenchByFamily);

	// A seat in the player's room is never a destination for a resident
	// in the street. Unloading and recycling its slot restores the public policy.
	{
		const FName Key(TEXT("tern_guest_test"));
		const FTransform Pose(FQuat::Identity, FVector(1000., 2000., 100.));
		for (bool bPrivate : {true, false})
		{
			TestEqual(TEXT("Register a guest chair"), Registry.RegisterSitePropInstance(
				Key, 201, TEXT("mk_int_ergo_chair"), Pose, true, bPrivate), 1);
			TArray<int32> Ids;
			Registry.GetBuildingSlotIds(Key, 201, Ids);
			if (!Ids.IsEmpty())
			{
				FSpaceSmartObjectClaim Seat;
				TestTrue(TEXT("Find guest chair"), Registry.GetSlotInfo(Ids[0], Seat));
				TestEqual(TEXT("Claim metadata has effective permission"), Seat.bAllowNpc, !bPrivate);
				int32 Count = 0;
				Registry.VisitOpenSlots(Pose.GetLocation(), 3.f, ESpaceSmartSlotKind::SitOfficeChair,
					false, [&Count](int32,double) { ++Count; });
				TestEqual(TEXT("NPC lookup respects permission"), Count, bPrivate ? 0 : 1);
				if (bPrivate)
				{
					TestFalse(TEXT("Private seat unavailable by ID"), Registry.ClaimSlotById(Ids[0], 27, Seat));
					TestFalse(TEXT("Private seat unavailable by range"), Registry.ClaimNearestSlot(
						Pose.GetLocation(), 3.f, ESpaceSmartSlotKind::SitOfficeChair, 28, Seat));
				}
				TestTrue(TEXT("Eligible user can occupy the chair"), Registry.ClaimSlotById(Ids[0], 29, Seat, bPrivate));
			}
			TestEqual(TEXT("Release a guest chair"), Registry.UnregisterBuilding(Key, 201), 1);
		}
	}

	// -------------------------------------------------------------------------
	// 2. Exact World-Space Transform Math (Rotation + Translation + Y-Mirror)
	// -------------------------------------------------------------------------
	{
		const FName TransformSite(TEXT("transform_unit_test"));
		const FTransform Rotated90(FRotator(0.0, 90.0, 0.0), FVector(1000.0, 2000.0, 300.0));

		// With bModularYMirror = true:
		//   mk_int_ergo_chair, entry [0, -y, 0] -> mirrored local (0, +y, 0) -> yaw +90 -> (-y, 0, 0) from the chair
		//   seat hip [0, h, z] -> mirrored local (0, -h, z) -> yaw +90 -> (+h, 0, z)
		//   (y, h and z come from the registry: written down here they were older than the registry, and the test failed for that alone.)
		//   facing_local = [0, -1, 0] -> mirrored = (0, +1, 0) -> yaw +90 -> (-1, 0, 0)
		const FSpacePropInteractionDef* ChairDef = Registry.FindPropDef(TEXT("mk_int_ergo_chair"));
		if (!ChairDef || ChairDef->Slots.Num() != 1) { AddError(TEXT("no chair with one place to turn")); return false; }
		const FVector EntryCm = ChairDef->Slots[0].EntryStandLocalM*100., HipCm = ChairDef->Slots[0].SeatHipLocalM*100.;
		TestTrue(TEXT("The chair is entered from its front and sat on at seat height"), EntryCm.Y < -40. && FMath::Abs(EntryCm.X) < .1 && HipCm.Z > 35. && HipCm.Z < 60.);
		const FVector MirroredEntry(1000.+EntryCm.Y, 2000.+EntryCm.X, 300.+EntryCm.Z), MirroredHip(1000.+HipCm.Y, 2000.+HipCm.X, 300.+HipCm.Z);
		const int32 MirroredCount = Registry.RegisterSitePropInstance(
			TransformSite, 101, TEXT("mk_int_ergo_chair"), Rotated90, /*bModularYMirror=*/true);
		TestEqual(TEXT("Chair mirrored registration added 1 slot"), MirroredCount, 1);

		FSpaceSmartObjectClaim MirroredClaim;
		const bool bClaimedMirrored = Registry.ClaimNearestSlot(
			MirroredEntry, 5.0f, ESpaceSmartSlotKind::SitOfficeChair, 7001, MirroredClaim);
		TestTrue(TEXT("Claimed mirrored chair"), bClaimedMirrored);
		TestTrue(TEXT("Mirrored chair has SeatHip"), MirroredClaim.bHasSeatHip);
		TestTrue(
			TEXT("Mirrored EntryStandWorldCm matches exact rotated+Y-mirrored math"),
			MirroredClaim.EntryStandWorldCm.Equals(MirroredEntry, 0.1));
		TestTrue(
			TEXT("Mirrored SeatHipWorldCm matches exact rotated+Y-mirrored math"),
			MirroredClaim.SeatHipWorldCm.Equals(MirroredHip, 0.1));
		TestTrue(
			TEXT("Mirrored FacingWorld matches exact rotated+Y-mirrored unit vector"),
			MirroredClaim.FacingWorld.Equals(FVector(-1.0, 0.0, 0.0), 0.001));

		// With bModularYMirror = false on Building 102 (shifted +5000 cm in X):
		//   entry [0, -y, 0] stays -> yaw +90 -> (+y, 0, 0) from the chair
		//   facing_local = [0, -1, 0] -> yaw +90 -> (+1, 0, 0)
		const FTransform UnmirroredXf(FRotator(0.0, 90.0, 0.0), FVector(6000.0, 2000.0, 300.0));
		const FVector UnmirroredEntry(6000.-EntryCm.Y, 2000.+EntryCm.X, 300.+EntryCm.Z);
		const int32 UnmirroredCount = Registry.RegisterSitePropInstance(
			TransformSite, 102, TEXT("mk_int_ergo_chair"), UnmirroredXf, /*bModularYMirror=*/false);
		TestEqual(TEXT("Chair unmirrored registration added 1 slot"), UnmirroredCount, 1);

		FSpaceSmartObjectClaim UnmirroredClaim;
		const bool bClaimedUnmirrored = Registry.ClaimNearestSlot(
			UnmirroredEntry, 5.0f, ESpaceSmartSlotKind::SitOfficeChair, 7002, UnmirroredClaim);
		TestTrue(TEXT("Claimed unmirrored chair"), bClaimedUnmirrored);
		TestTrue(
			TEXT("Unmirrored EntryStandWorldCm matches exact rotated math"),
			UnmirroredClaim.EntryStandWorldCm.Equals(UnmirroredEntry, 0.1));
		TestTrue(
			TEXT("Unmirrored FacingWorld matches exact rotated unit vector"),
			UnmirroredClaim.FacingWorld.Equals(FVector(1.0, 0.0, 0.0), 0.001));

		// Full 3D planet-up tilted frame check on multi-slot booth:
		const FQuat TiltedPlanetQ(FVector(1.0, 0.0, 0.0), FMath::DegreesToRadians(35.0));
		const FTransform TiltedXf(TiltedPlanetQ, FVector(-4000.0, 8000.0, 1200.0));
		const int32 TiltedSlots = Registry.RegisterSitePropInstance(
			TransformSite, 103, TEXT("mkf_padded_booth_table_4m"), TiltedXf, /*bModularYMirror=*/true);
		TestEqual(TEXT("Tilted 3D planet-up booth registered 4 slots"), TiltedSlots, 4);

		FSpaceSmartObjectClaim TiltedClaim;
		const bool bClaimedTilted = Registry.ClaimNearestSlot(
			FVector(-4000.0, 8000.0, 1200.0), 6.0f, ESpaceSmartSlotKind::SitDinerBooth, 7003, TiltedClaim);
		TestTrue(TEXT("Claimed tilted planet-up booth seat"), bClaimedTilted);
		TestTrue(
			TEXT("Tilted FacingWorld is unit-length"),
			FMath::IsNearlyEqual(TiltedClaim.FacingWorld.Size(), 1.0, 0.001));
		const FVector TiltedUp = TiltedXf.GetUnitAxis(EAxis::Z);
		TestTrue(
			TEXT("Tilted FacingWorld stays orthogonal to tilted planet-up axis"),
			FMath::Abs(FVector::DotProduct(TiltedClaim.FacingWorld, TiltedUp)) < 0.001);

		const int32 ClearedTransformSlots = Registry.UnregisterSite(TransformSite);
		TestEqual(TEXT("Transform test site teardown removed all 6 slots"), ClearedTransformSlots, 6);
		TestEqual(TEXT("Post-transform teardown LiveSlotCount == 0"), Registry.LiveSlotCount(), 0);
		TestEqual(TEXT("Post-transform teardown ActiveClaimCount == 0"), Registry.ActiveClaimCount(), 0);
		TestEqual(TEXT("Post-transform teardown GridCellCount == 0"), Registry.GridCellCount(), 0);
	}

	// -------------------------------------------------------------------------
	// 3. Strict Reservation Lock, Caller Eligibility, & Paired Conversation
	// -------------------------------------------------------------------------
	{
		const FName SocialSite(TEXT("social_unit_test"));
		const FTransform BoothXf(FQuat::Identity, FVector(0.0, 0.0, 0.0));
		const FTransform BarXf(FQuat::Identity, FVector(800.0, 0.0, 0.0));

		TestEqual(
			TEXT("Booth registered 4 slots"),
			Registry.RegisterSitePropInstance(SocialSite, 1, TEXT("mkf_padded_booth_table_4m"), BoothXf, true),
			4);
		TestEqual(
			TEXT("Noodle bar counter registered 4 slots"),
			Registry.RegisterSitePropInstance(SocialSite, 1, TEXT("mku_noodle_bar_counter_4m"), BarXf, true),
			4);

		// Player role filter: bartender_station has allow_player = false, allow_npc = true.
		FSpaceSmartObjectClaim PlayerVendorTry;
		TestFalse(
			TEXT("Player cannot claim NPC-only bartender_station"),
			Registry.ClaimNearestSlot(
				FVector(800.0, 0.0, 0.0), 8.0f, ESpaceSmartSlotKind::StandVendorCounter, 9000, PlayerVendorTry, /*bForPlayer=*/true));

		FSpaceSmartObjectClaim NpcVendorClaim;
		TestTrue(
			TEXT("NPC claims bartender_station cleanly"),
			Registry.ClaimNearestSlot(
				FVector(800.0, 0.0, 0.0), 8.0f, ESpaceSmartSlotKind::StandVendorCounter, 9001, NpcVendorClaim, /*bForPlayer=*/false));
		TestTrue(TEXT("NPC bartender claim valid"), NpcVendorClaim.IsValid());
		TestEqual(TEXT("Bartender slot has 3 stool partners"), NpcVendorClaim.PartnerSlotIds.Num(), 3);

		// Concurrent claim lock: 6 claimants competing for 4 booth seats -> 4 distinct wins, 2 clean rejections.
		TArray<FSpaceSmartObjectClaim> BoothClaims;
		TSet<int32> ClaimedSlotIds;
		TSet<int32> ClaimedHandles;
		for (int32 AgentIdx = 0; AgentIdx < 6; ++AgentIdx)
		{
			FSpaceSmartObjectClaim Attempt;
			const int32 ClaimantId = 1000 + AgentIdx;
			const bool bWon = Registry.ClaimNearestSlot(
				FVector(0.0, 0.0, 0.0), 6.0f, ESpaceSmartSlotKind::SitDinerBooth, ClaimantId, Attempt);
			if (AgentIdx < 4)
			{
				TestTrue(FString::Printf(TEXT("Booth claimant %d succeeded"), AgentIdx), bWon);
				TestFalse(TEXT("Zero double-booking on SlotId"), ClaimedSlotIds.Contains(Attempt.SlotId));
				TestFalse(TEXT("Unique ClaimHandle issued"), ClaimedHandles.Contains(Attempt.ClaimHandle));
				ClaimedSlotIds.Add(Attempt.SlotId);
				ClaimedHandles.Add(Attempt.ClaimHandle);
				BoothClaims.Add(Attempt);
			}
			else
			{
				TestFalse(FString::Printf(TEXT("Overflow booth claimant %d cleanly rejected"), AgentIdx), bWon);
			}
		}
		TestEqual(TEXT("Exactly 4 booth seats claimed"), BoothClaims.Num(), 4);

		// Wrong claimant release must fail and preserve reservation.
		TestFalse(
			TEXT("Wrong ClaimantId cannot release another NPC's reservation"),
			Registry.ReleaseClaim(BoothClaims[0].ClaimHandle, 999999));

		// Valid release frees every booth seat cleanly.
		for (int32 ReleaseIdx = 0; ReleaseIdx < BoothClaims.Num(); ++ReleaseIdx)
		{
			TestTrue(
				FString::Printf(TEXT("Valid ReleaseClaim %d succeeded"), ReleaseIdx),
				Registry.ReleaseClaim(BoothClaims[ReleaseIdx].ClaimHandle, 1000 + ReleaseIdx));
		}

		// Paired-conversation flow: NPC A claims a booth seat -> PartnerSlotId is live & unclaimed -> NPC B claims PartnerSlotId!
		FSpaceSmartObjectClaim PairClaimA;
		TestTrue(
			TEXT("NPC A claims paired booth seat"),
			Registry.ClaimNearestSlot(
				FVector(0.0, 0.0, 0.0), 6.0f, ESpaceSmartSlotKind::SitDinerBooth, 2001, PairClaimA, false, /*bPreferPairedFree=*/true));
		TestTrue(TEXT("NPC A claim exposes valid PartnerSlotId"), PairClaimA.PartnerSlotId != INDEX_NONE);
		TestTrue(TEXT("PartnerSlotId differs from SlotId"), PairClaimA.PartnerSlotId != PairClaimA.SlotId);

		FSpaceSmartObjectClaim PairClaimB;
		TestTrue(
			TEXT("NPC B claims exact PartnerSlotId for paired conversation"),
			Registry.ClaimSlotById(PairClaimA.PartnerSlotId, 2002, PairClaimB, false));
		TestEqual(TEXT("NPC B landed on exact PartnerSlotId"), PairClaimB.SlotId, PairClaimA.PartnerSlotId);
		TestTrue(TEXT("Partner link is symmetric"), PairClaimB.PartnerSlotIds.Contains(PairClaimA.SlotId));

		// Attempting to double-claim PairClaimB.SlotId directly via ClaimSlotById must fail!
		FSpaceSmartObjectClaim DoubleClaimTry;
		TestFalse(
			TEXT("Direct ClaimSlotById rejects already-claimed partner seat"),
			Registry.ClaimSlotById(PairClaimB.SlotId, 2003, DoubleClaimTry, false));

		Registry.UnregisterSite(SocialSite);
		TestEqual(TEXT("Social site teardown cleared LiveSlotCount to 0"), Registry.LiveSlotCount(), 0);
		TestEqual(TEXT("Social site teardown cleared ActiveClaimCount to 0"), Registry.ActiveClaimCount(), 0);
		TestEqual(TEXT("Social site teardown cleared GridCellCount to 0"), Registry.GridCellCount(), 0);
	}

	// -------------------------------------------------------------------------
	// 4. Bulk Registration Benchmark (2,000+ prop instances / > 4,000 slots < 20 ms)
	//    + Zero-Leak Building & Site Streaming Teardown
	// -------------------------------------------------------------------------
	{
		const FName MeridianSite(TEXT("meridian_v2"));
		const FName MosKarranSite(TEXT("mos_karran_v2"));
		const TArray<FString> BenchProps = {
			TEXT("mkf_padded_booth_table_4m"),       // 4 slots
			TEXT("mku_noodle_bar_counter_4m"),       // 4 slots
			TEXT("arch_kharis_low_table_cushions"),  // 4 slots
			TEXT("mk_int_ergo_chair"),               // 1 slot
			TEXT("plaza_bench"),                     // 2+ slots
			TEXT("workbench"),                       // 1+ slots
		};

		constexpr int32 TotalPropsToRegister = 2100;
		constexpr int32 NumBuildings = 30;
		int32 ExpectedTotalSlots = 0;
		int32 ExpectedBldg1Slots = 0;

		const double StartSec = FPlatformTime::Seconds();
		for (int32 PropIdx = 0; PropIdx < TotalPropsToRegister; ++PropIdx)
		{
			const int32 BldgId = (PropIdx % NumBuildings) + 1;
			const FName TargetSite = (BldgId <= 20) ? MeridianSite : MosKarranSite;
			const FString& PropName = BenchProps[PropIdx % BenchProps.Num()];

			const double GridXCm = static_cast<double>(PropIdx % 50) * 950.0;
			const double GridYCm = static_cast<double>(PropIdx / 50) * 950.0;
			const double YawDeg = static_cast<double>((PropIdx * 45) % 360);
			const FTransform PropXf(FRotator(0.0, YawDeg, 0.0), FVector(GridXCm, GridYCm, 0.0));

			const int32 Added = Registry.RegisterSitePropInstance(TargetSite, BldgId, PropName, PropXf, true);
			ExpectedTotalSlots += Added;
			if (TargetSite == MeridianSite && BldgId == 1)
			{
				ExpectedBldg1Slots += Added;
			}
		}
		const double ElapsedMs = (FPlatformTime::Seconds() - StartSec) * 1000.0;

		TestTrue(
			FString::Printf(TEXT("Bulk registered > 4,000 live slots from 2,100 props (actual=%d)"), ExpectedTotalSlots),
			ExpectedTotalSlots > 4000);
		TestEqual(TEXT("Registry.LiveSlotCount matches exact bulk total"), Registry.LiveSlotCount(), ExpectedTotalSlots);
		TestTrue(
			FString::Printf(TEXT("Bulk 2,100-prop registration completed in < 20 ms (actual=%.2f ms)"), ElapsedMs),
			ElapsedMs < 20.0);

		// Claim a slot inside Meridian Building 1, then verify UnregisterBuilding(meridian_v2, 1)
		// removes every single slot & active claim of Building 1 with zero leaks while preserving all others!
		FSpaceSmartObjectClaim Bldg1Claim;
		const bool bClaimedBldg1 = Registry.ClaimNearestSlot(
			FVector(0.0, 0.0, 0.0), 12.0f, ESpaceSmartSlotKind::All, 5001, Bldg1Claim);
		TestTrue(TEXT("Claimed slot in Meridian Building 1 before stream-out"), bClaimedBldg1);
		TestEqual(TEXT("Claim belongs to Meridian Building 1"), Bldg1Claim.BuildingId, 1);

		const int32 RemovedBldg1 = Registry.UnregisterBuilding(MeridianSite, 1);
		TestEqual(TEXT("UnregisterBuilding(meridian_v2, 1) removed exact slot count"), RemovedBldg1, ExpectedBldg1Slots);
		TestEqual(
			TEXT("LiveSlotCount decremented cleanly after UnregisterBuilding"),
			Registry.LiveSlotCount(),
			ExpectedTotalSlots - ExpectedBldg1Slots);
		TestEqual(TEXT("Active claim inside streamed-out Building 1 auto-cleared"), Registry.ActiveClaimCount(), 0);

		FSpaceSmartObjectClaim StaleInfo;
		TestFalse(TEXT("GetSlotInfo returns false for streamed-out Building 1 slot"), Registry.GetSlotInfo(Bldg1Claim.SlotId, StaleInfo));

		// Teardown both sites completely -> zero leaks across LiveSlotCount, ActiveClaimCount, GridCellCount, RegisteredBuildingCount.
		const int32 RemovedMeridianRest = Registry.UnregisterSite(MeridianSite);
		const int32 RemovedMosKarran = Registry.UnregisterSite(MosKarranSite);
		TestEqual(
			TEXT("Total slots removed across UnregisterBuilding + UnregisterSite matches registered total"),
			RemovedBldg1 + RemovedMeridianRest + RemovedMosKarran,
			ExpectedTotalSlots);
		TestEqual(TEXT("Zero-leak teardown: LiveSlotCount == 0"), Registry.LiveSlotCount(), 0);
		TestEqual(TEXT("Zero-leak teardown: ActiveClaimCount == 0"), Registry.ActiveClaimCount(), 0);
		TestEqual(TEXT("Zero-leak teardown: GridCellCount == 0"), Registry.GridCellCount(), 0);
		TestEqual(TEXT("Zero-leak teardown: RegisteredBuildingCount == 0"), Registry.RegisteredBuildingCount(), 0);

		// Confirm free-list slot reuse works cleanly after full teardown.
		const int32 ReusedSlots = Registry.RegisterSitePropInstance(
			MeridianSite, 99, TEXT("mkf_padded_booth_table_4m"), FTransform::Identity, true);
		TestEqual(TEXT("Post-teardown free-list reuse registered 4 booth slots cleanly"), ReusedSlots, 4);
		TestEqual(TEXT("Post-reuse LiveSlotCount == 4"), Registry.LiveSlotCount(), 4);
		Registry.ClearLiveInstances();
		TestEqual(TEXT("ClearLiveInstances leaves LiveSlotCount == 0"), Registry.LiveSlotCount(), 0);
	}

	// -------------------------------------------------------------------------
	// 5. GetMoodCurves RigLogic Facial & Posture Targets
	// -------------------------------------------------------------------------
	{
		const FSpaceNpcMoodCurves Neutral = FSpaceSmartObjectRegistry::GetMoodCurves(ESpaceNpcMood::Neutral);
		const FSpaceNpcMoodCurves Cheerful = FSpaceSmartObjectRegistry::GetMoodCurves(ESpaceNpcMood::Cheerful);
		const FSpaceNpcMoodCurves Defensive = FSpaceSmartObjectRegistry::GetMoodCurves(ESpaceNpcMood::Defensive);
		const FSpaceNpcMoodCurves Angry = FSpaceSmartObjectRegistry::GetMoodCurves(ESpaceNpcMood::Angry);

		const TArray<FSpaceNpcMoodCurves> AllCurves = { Neutral, Cheerful, Defensive, Angry };
		for (const FSpaceNpcMoodCurves& C : AllCurves)
		{
			TestTrue(TEXT("MouthSmile bounded [0..1]"), FMath::IsFinite(C.MouthSmile) && C.MouthSmile >= 0.0f && C.MouthSmile <= 1.0f);
			TestTrue(TEXT("MouthFrown bounded [0..1]"), FMath::IsFinite(C.MouthFrown) && C.MouthFrown >= 0.0f && C.MouthFrown <= 1.0f);
			TestTrue(TEXT("BrowRaise bounded [0..1]"), FMath::IsFinite(C.BrowRaise) && C.BrowRaise >= 0.0f && C.BrowRaise <= 1.0f);
			TestTrue(TEXT("BrowFurrow bounded [0..1]"), FMath::IsFinite(C.BrowFurrow) && C.BrowFurrow >= 0.0f && C.BrowFurrow <= 1.0f);
			TestTrue(TEXT("JawClench bounded [0..1]"), FMath::IsFinite(C.JawClench) && C.JawClench >= 0.0f && C.JawClench <= 1.0f);
			TestTrue(TEXT("ArmCrossWeight bounded [0..1]"), FMath::IsFinite(C.ArmCrossWeight) && C.ArmCrossWeight >= 0.0f && C.ArmCrossWeight <= 1.0f);
			TestTrue(TEXT("GestureEnergy bounded [0..1]"), FMath::IsFinite(C.GestureEnergy) && C.GestureEnergy >= 0.0f && C.GestureEnergy <= 1.0f);
		}

		TestTrue(TEXT("Cheerful smile > Neutral smile"), Cheerful.MouthSmile > Neutral.MouthSmile);
		TestTrue(TEXT("Cheerful gesture energy > Defensive"), Cheerful.GestureEnergy > Defensive.GestureEnergy);
		TestTrue(TEXT("Defensive crosses arms > Neutral"), Defensive.ArmCrossWeight > Neutral.ArmCrossWeight);
		TestTrue(TEXT("Defensive leans back (< 0 deg)"), Defensive.SpineLeanDeg < 0.0f);
		TestTrue(TEXT("Angry brow furrow > Defensive > Neutral"), Angry.BrowFurrow > Defensive.BrowFurrow && Defensive.BrowFurrow > Neutral.BrowFurrow);
		TestTrue(TEXT("Angry jaw clench > Neutral"), Angry.JawClench > Neutral.JawClench);
		TestTrue(TEXT("Angry leans forward (> 0 deg)"), Angry.SpineLeanDeg > 0.0f);
	}

	// -------------------------------------------------------------------------
	// 6. Phase B VS2 Additive Tactical Cover Props & SlotKind Bits 17..19
	//    (LoadCoverPropsFromFile, 25 cover props: 17 Low + 8 High, 0 double-claims,
	//     dual-use separation, threat-facing selection, zero-leak UnregisterBuilding)
	// -------------------------------------------------------------------------
	{
		// Verify bits 17..19 and SlotKindFromString parity without overlapping VS1 bits 0..16.
		TestEqual(
			TEXT("SlotKindFromString('combat_cover_low') == CombatCoverLow"),
			FSpaceSmartObjectRegistry::SlotKindFromString(TEXT("combat_cover_low")),
			ESpaceSmartSlotKind::CombatCoverLow);
		TestEqual(
			TEXT("SlotKindFromString('combat_cover_high') == CombatCoverHigh"),
			FSpaceSmartObjectRegistry::SlotKindFromString(TEXT("combat_cover_high")),
			ESpaceSmartSlotKind::CombatCoverHigh);
		TestEqual(
			TEXT("SlotKindFromString('sit_turret_gunner') == SitTurretGunner"),
			FSpaceSmartObjectRegistry::SlotKindFromString(TEXT("sit_turret_gunner")),
			ESpaceSmartSlotKind::SitTurretGunner);
		TestEqual(
			TEXT("CoverAny equals CombatCoverLow | CombatCoverHigh"),
			ESpaceSmartSlotKind::CoverAny,
			ESpaceSmartSlotKind::CombatCoverLow | ESpaceSmartSlotKind::CombatCoverHigh);
		TestEqual(
			TEXT("CoverAny has zero overlap with VS1 SitAny | StandAny | WorkAny | LieBunkSleep"),
			ESpaceSmartSlotKind::CoverAny & (ESpaceSmartSlotKind::SitAny | ESpaceSmartSlotKind::StandAny | ESpaceSmartSlotKind::WorkAny | ESpaceSmartSlotKind::LieBunkSleep),
			0u);
		TestEqual(
			TEXT("SitTurretGunner has zero overlap with VS1 SitAny | StandAny | CoverAny"),
			ESpaceSmartSlotKind::SitTurretGunner & (ESpaceSmartSlotKind::SitAny | ESpaceSmartSlotKind::StandAny | ESpaceSmartSlotKind::CoverAny),
			0u);

		// Before LoadCoverPropsFromFile, civilian count is 49 and cover count is 0.
		const int32 CivilianPropCountBefore = Registry.PropDefinitionCount();
		TestEqual(TEXT("Civilian PropDefinitionCount == 49 before LoadCoverPropsFromFile"), CivilianPropCountBefore, 49);
		TestEqual(TEXT("CoverPropDefinitionCount == 0 before LoadCoverPropsFromFile"), Registry.CoverPropDefinitionCount(), 0);

		const FString CoverPropsPath = FSpaceSmartObjectRegistry::ResolveDefaultCoverPropsPath();
		FString CoverLoadError;
		const bool bCoverLoaded = Registry.LoadCoverPropsFromFile(CoverPropsPath, &CoverLoadError);
		TestTrue(FString::Printf(TEXT("LoadCoverPropsFromFile(%s) succeeded (%s)"), *CoverPropsPath, *CoverLoadError), bCoverLoaded);
		if (!bCoverLoaded)
		{
			return false;
		}

		// Additive invariant: PropDefinitionCount() remains 49 while all 25 cover props (17 Low + 8 High) load cleanly.
		TestEqual(TEXT("Civilian PropDefinitionCount stays 49 after LoadCoverPropsFromFile"), Registry.PropDefinitionCount(), 49);
		TestEqual(TEXT("CoverPropDefinitionCount == 25 deployed tactical cover props"), Registry.CoverPropDefinitionCount(), 25);
		TestEqual(TEXT("CoverLowPropDefinitionCount == 17 low cover props"), Registry.CoverLowPropDefinitionCount(), 17);
		TestEqual(TEXT("CoverHighPropDefinitionCount == 8 high cover props"), Registry.CoverHighPropDefinitionCount(), 8);
		TestEqual(TEXT("CoverDistinctFamilyCount == 8 cover families"), Registry.CoverDistinctFamilyCount(), 8);

		// Confirm VS1 civilian prop slot counts were NOT mutated.
		const FSpacePropInteractionDef* PostCoverBoothDef = Registry.FindPropDef(TEXT("mkf_padded_booth_table_4m"));
		TestNotNull(TEXT("Civilian mkf_padded_booth_table_4m still resolvable"), PostCoverBoothDef);
		if (PostCoverBoothDef != nullptr)
		{
			TestEqual(TEXT("Civilian mkf_padded_booth_table_4m retains exact 4 slots"), PostCoverBoothDef->Slots.Num(), 4);
		}

		// Every one of the 25 cover defs must resolve by part_id and UEStaticMeshPath with valid cover slots.
		int32 TotalDefinedCoverSlots = 0;
		for (const FSpacePropInteractionDef& CovDef : Registry.GetCoverPropDefs())
		{
			TestTrue(FString::Printf(TEXT("Cover prop %s has >= 1 slot"), *CovDef.PartId), CovDef.Slots.Num() >= 1);
			TestNotNull(
				FString::Printf(TEXT("FindCoverPropDef(%s) resolves by part_id"), *CovDef.PartId),
				Registry.FindCoverPropDef(CovDef.PartId));
			if (!CovDef.UEStaticMeshPath.IsEmpty())
			{
				TestNotNull(
					FString::Printf(TEXT("FindCoverPropDef(%s) resolves by UEStaticMeshPath"), *CovDef.PartId),
					Registry.FindCoverPropDef(CovDef.UEStaticMeshPath));
			}
			for (const FSpaceSmartObjectSlotDef& CovSlotDef : CovDef.Slots)
			{
				TestTrue(
					FString::Printf(TEXT("Cover prop %s.%s has CoverAny bit set"), *CovDef.PartId, *CovSlotDef.SlotName),
					(CovSlotDef.SlotKindMask & ESpaceSmartSlotKind::CoverAny) != 0u);
				TestEqual(
					FString::Printf(TEXT("Cover prop %s.%s marked VerticalSliceTier == 2"), *CovDef.PartId, *CovSlotDef.SlotName),
					CovSlotDef.VerticalSliceTier,
					2);
				++TotalDefinedCoverSlots;
			}
		}
		TestEqual(TEXT("Total expanded cover slots across all 25 cover props == 56"), TotalDefinedCoverSlots, 56);

		// Register cover-only low (mil_sandbag_barricade: 2), cover-only high (mk_int_bulkhead_frame: 3),
		// and dual-use prop (mku_noodle_bar_counter_4m: 4 civilian + 3 low cover = 7) into Building 77.
		const FName CoverSite(TEXT("cover_tactical_test"));
		const int32 SandbagSlots = Registry.RegisterSitePropInstance(
			CoverSite, 77, TEXT("mil_sandbag_barricade"), FTransform(FVector(0.0, 0.0, 0.0)), true);
		const int32 BulkheadSlots = Registry.RegisterSitePropInstance(
			CoverSite, 77, TEXT("mk_int_bulkhead_frame"), FTransform(FVector(600.0, 0.0, 0.0)), true);
		const int32 DualCounterSlots = Registry.RegisterSitePropInstance(
			CoverSite, 77, TEXT("mku_noodle_bar_counter_4m"), FTransform(FVector(1200.0, 0.0, 0.0)), true);

		TestEqual(TEXT("mil_sandbag_barricade registered 2 CombatCoverLow slots"), SandbagSlots, 2);
		TestEqual(TEXT("mk_int_bulkhead_frame registered 3 CombatCoverHigh slots"), BulkheadSlots, 3);
		TestEqual(TEXT("mku_noodle_bar_counter_4m registered 4 civilian + 3 cover = 7 slots"), DualCounterSlots, 7);
		TestEqual(TEXT("Combined LiveSlotCount == 12"), Registry.LiveSlotCount(), 12);

		// Verify civilian queries NEVER claim cover slots on the dual-use bar counter.
		FSpaceSmartObjectClaim CivilianCounterClaim;
		TestTrue(
			TEXT("Civilian query claims non-cover slot on dual-use noodle bar counter"),
			Registry.ClaimNearestSlot(
				FVector(1200.0, 0.0, 0.0),
				5.0f,
				ESpaceSmartSlotKind::StandVendorCounter | ESpaceSmartSlotKind::SitBarStoolHigh,
				8001,
				CivilianCounterClaim,
				false));
		TestEqual(
			TEXT("Civilian claim has zero CoverAny bits"),
			CivilianCounterClaim.SlotKindMask & ESpaceSmartSlotKind::CoverAny,
			0u);
		TestTrue(
			TEXT("Release civilian counter claim cleanly"),
			Registry.ReleaseClaim(CivilianCounterClaim.ClaimHandle, 8001));

		// Claim all 5 CombatCoverLow slots (2 sandbag + 3 noodle bar) -> zero double-claims, 6th fails!
		TSet<int32> ClaimedLowSlotIds;
		for (int32 OccIdx = 0; OccIdx < 5; ++OccIdx)
		{
			FSpaceSmartObjectClaim LowClaim;
			const bool bClaimedLow = Registry.ClaimNearestSlot(
				FVector(600.0, 0.0, 0.0),
				25.0f,
				ESpaceSmartSlotKind::CombatCoverLow,
				9001 + OccIdx,
				LowClaim,
				false);
			TestTrue(FString::Printf(TEXT("CombatCoverLow claim %d succeeded"), OccIdx), bClaimedLow);
			TestEqual(TEXT("Claimed slot is CombatCoverLow"), LowClaim.SlotKindMask, ESpaceSmartSlotKind::CombatCoverLow);
			TestTrue(TEXT("Low cover claim allows pop-up fire"), LowClaim.bAllowPopupFire);
			TestFalse(TEXT("Zero double-booking on CombatCoverLow slots"), ClaimedLowSlotIds.Contains(LowClaim.SlotId));
			ClaimedLowSlotIds.Add(LowClaim.SlotId);
		}
		FSpaceSmartObjectClaim OverflowLowClaim;
		TestFalse(
			TEXT("6th CombatCoverLow claim rejected cleanly at full capacity"),
			Registry.ClaimNearestSlot(
				FVector(600.0, 0.0, 0.0),
				25.0f,
				ESpaceSmartSlotKind::CombatCoverLow,
				9099,
				OverflowLowClaim,
				false));

		// Verify ClaimBestTacticalCover threat orientation (bModularYMirror flips +Y facing -> -Y in UE):
		// A threat behind the bulkhead (+Y) must be rejected; a threat across the bulkhead (-Y) claims all 3 high slots.
		FSpaceSmartObjectClaim WrongSideClaim;
		FVector WrongSidePeek = FVector::ZeroVector;
		uint8 WrongSideMode = 0u;
		TestFalse(
			TEXT("ClaimBestTacticalCover rejects bulkhead cover when threat is on exposed +Y side"),
			Registry.ClaimBestTacticalCover(
				FVector(600.0, 80.0, 0.0),
				FVector(600.0, 1500.0, 0.0),
				12.0f,
				9100,
				WrongSideClaim,
				WrongSidePeek,
				WrongSideMode,
				false,
				ESpaceSmartSlotKind::CombatCoverHigh));

		TSet<int32> ClaimedHighSlotIds;
		for (int32 HighIdx = 0; HighIdx < 3; ++HighIdx)
		{
			FSpaceSmartObjectClaim HighClaim;
			FVector HighPeekCm = FVector::ZeroVector;
			uint8 HighPeekMode = 0u;
			const bool bClaimedHigh = Registry.ClaimBestTacticalCover(
				FVector(600.0, 80.0, 0.0),
				FVector(600.0, -1500.0, 0.0),
				12.0f,
				9101 + HighIdx,
				HighClaim,
				HighPeekCm,
				HighPeekMode,
				false,
				ESpaceSmartSlotKind::CombatCoverHigh);
			TestTrue(FString::Printf(TEXT("ClaimBestTacticalCover high cover %d succeeded"), HighIdx), bClaimedHigh);
			TestEqual(TEXT("High cover claim is CombatCoverHigh"), HighClaim.SlotKindMask, ESpaceSmartSlotKind::CombatCoverHigh);
			TestFalse(TEXT("High cover disallows pop-up fire"), HighClaim.bAllowPopupFire);
			TestTrue(TEXT("High cover returns LeanLeft (2) or LeanRight (3) peek mode"), HighPeekMode == 2u || HighPeekMode == 3u);
			TestFalse(TEXT("Zero double-booking on CombatCoverHigh slots"), ClaimedHighSlotIds.Contains(HighClaim.SlotId));
			ClaimedHighSlotIds.Add(HighClaim.SlotId);
		}
		FSpaceSmartObjectClaim OverflowHighClaim;
		FVector OverflowHighPeek = FVector::ZeroVector;
		uint8 OverflowHighMode = 0u;
		TestFalse(
			TEXT("4th CombatCoverHigh claim rejected cleanly at full capacity"),
			Registry.ClaimBestTacticalCover(
				FVector(600.0, 80.0, 0.0),
				FVector(600.0, -1500.0, 0.0),
				12.0f,
				9199,
				OverflowHighClaim,
				OverflowHighPeek,
				OverflowHighMode,
				false,
				ESpaceSmartSlotKind::CombatCoverHigh));
		TestEqual(TEXT("ActiveClaimCount == 8 across 5 low + 3 high cover claims"), Registry.ActiveClaimCount(), 8);

		// Zero-leak UnregisterBuilding teardown must clear every civilian + cover slot and all 8 active claims!
		const int32 RemovedCoverBldg = Registry.UnregisterBuilding(CoverSite, 77);
		TestEqual(TEXT("UnregisterBuilding(cover_tactical_test, 77) removed all 12 slots"), RemovedCoverBldg, 12);
		TestEqual(TEXT("Cover teardown zero-leak: LiveSlotCount == 0"), Registry.LiveSlotCount(), 0);
		TestEqual(TEXT("Cover teardown zero-leak: ActiveClaimCount == 0"), Registry.ActiveClaimCount(), 0);
		TestEqual(TEXT("Cover teardown zero-leak: GridCellCount == 0"), Registry.GridCellCount(), 0);
		TestEqual(TEXT("Cover teardown zero-leak: RegisteredBuildingCount == 0"), Registry.RegisteredBuildingCount(), 0);

		// Idempotent reload check: calling LoadCoverPropsFromFile a second time keeps exact 49 civilian + 25 cover counts.
		FString ReloadCoverError;
		TestTrue(
			TEXT("Second LoadCoverPropsFromFile call is idempotent"),
			Registry.LoadCoverPropsFromFile(CoverPropsPath, &ReloadCoverError));
		TestEqual(TEXT("Civilian PropDefinitionCount remains 49 after idempotent reload"), Registry.PropDefinitionCount(), 49);
		TestEqual(TEXT("CoverPropDefinitionCount remains 25 after idempotent reload"), Registry.CoverPropDefinitionCount(), 25);
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
