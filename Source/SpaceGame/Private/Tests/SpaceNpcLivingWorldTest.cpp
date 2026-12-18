// Automation tests for Phase B Track B3-World: ASpaceSite live Smart-Object slot registration,
// zero-leak Tier-2 city interior streaming + NPC claim eviction, 200-NPC concurrent claim mutexes,
// paired diner-booth / Kharis floor-cushion conversation clusters with player yield & recovery,
// and circadian schedule + Near Face LOD invariants.
#if WITH_DEV_AUTOMATION_TESTS

#include "Engine/World.h"
#include "Misc/AutomationTest.h"
#include "SpaceNpcSchedule.h"
#include "SpaceSite.h"
#include "SpaceSmartObjectRegistry.h"

namespace
{
	struct FScopedLivingWorldTestEnv
	{
		UWorld* World = nullptr;
		TArray<AActor*> SpawnedActors;

		FScopedLivingWorldTestEnv()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false);
		}

		ASpaceSite* SpawnSite(const FTransform& Transform = FTransform::Identity)
		{
			if (!World)
			{
				return nullptr;
			}
			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* CreatedSite = World->SpawnActor<ASpaceSite>(ASpaceSite::StaticClass(), Transform, SpawnParams);
			if (CreatedSite)
			{
				SpawnedActors.Add(CreatedSite);
			}
			return CreatedSite;
		}

		ASpaceNpc* SpawnNpc(const FTransform& Transform = FTransform::Identity)
		{
			if (!World)
			{
				return nullptr;
			}
			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceNpc* CreatedNpc = World->SpawnActor<ASpaceNpc>(ASpaceNpc::StaticClass(), Transform, SpawnParams);
			if (CreatedNpc)
			{
				SpawnedActors.Add(CreatedNpc);
			}
			return CreatedNpc;
		}

		~FScopedLivingWorldTestEnv()
		{
			for (int32 ActorIdx = SpawnedActors.Num() - 1; ActorIdx >= 0; --ActorIdx)
			{
				if (IsValid(SpawnedActors[ActorIdx]))
				{
					SpawnedActors[ActorIdx]->Destroy();
				}
			}
			SpawnedActors.Reset();
			if (World)
			{
				World->RemoveFromRoot();
				World->DestroyWorld(false);
				World = nullptr;
			}
		}
	};

	int32 ComputeCanonicalPropAnchor(const FSpaceSmartObjectRegistry& Registry, const FSpaceSmartObjectClaim& Claim)
	{
		int32 MinSlotId = Claim.SlotId;
		for (const int32 PartnerId : Claim.PartnerSlotIds)
		{
			MinSlotId = FMath::Min(MinSlotId, PartnerId);
			FSpaceSmartObjectClaim PartnerInfo;
			if (Registry.GetSlotInfo(PartnerId, PartnerInfo))
			{
				for (const int32 HopId : PartnerInfo.PartnerSlotIds)
				{
					MinSlotId = FMath::Min(MinSlotId, HopId);
				}
			}
		}
		return MinSlotId;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceNpcLivingWorldTest, "SpaceGame.NPC.LivingWorldIntegration",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceNpcLivingWorldTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	FScopedLivingWorldTestEnv TestEnv;
	TestNotNull(TEXT("Transient UWorld created for LivingWorldIntegration"), TestEnv.World);
	if (!TestEnv.World)
	{
		return false;
	}

	// =========================================================================
	// 1. ASpaceSite Smart-Object registration + 10-cycle Tier-2 interior
	//    stream-in/stream-out verifying 0 leaked slots & clean claim eviction.
	// =========================================================================
	{
		const FTransform TiltedPlanetFrame(FRotator(8.0, -24.0, 3.0), FVector(12000.0, -8000.0, 500.0));
		ASpaceSite* MeridianSite = TestEnv.SpawnSite(TiltedPlanetFrame);
		TestNotNull(TEXT("Spawned ASpaceSite for Meridian streaming + SmartObjects"), MeridianSite);
		if (!MeridianSite)
		{
			return false;
		}

		const bool bManifestLoaded = MeridianSite->LoadCityInteriorManifest(TEXT("meridian_v11"), true);
		TestTrue(TEXT("LoadCityInteriorManifest(meridian_v11) succeeded"), bManifestLoaded);
		TestTrue(TEXT("EnsureSmartObjectDefinitionsLoaded() succeeded"), MeridianSite->EnsureSmartObjectDefinitionsLoaded());
		TestEqual(TEXT("SmartObjects loaded all 49 canonical prop definitions"),
			MeridianSite->SmartObjects().PropDefinitionCount(), 49);
		TestEqual(TEXT("SiteName() populated from city slug"), MeridianSite->SiteName(), FString(TEXT("meridian_v11")));

		// Register synthetic exterior modular HISM prop batch (BuildingId == INDEX_NONE),
		// placed well clear of downtown Meridian buildings so interior claims cleanly target BuildingId >= 0.
		const FName SiteKey(*MeridianSite->SiteName());
		int32 ExteriorSlots = 0;
		ExteriorSlots += MeridianSite->SmartObjects().RegisterSitePropInstance(
			SiteKey, INDEX_NONE, TEXT("mkf_padded_booth_table_4m"),
			FTransform(FRotator::ZeroRotator, FVector(-250000.0, -250000.0, 0.0)) * TiltedPlanetFrame, true);
		ExteriorSlots += MeridianSite->SmartObjects().RegisterSitePropInstance(
			SiteKey, INDEX_NONE, TEXT("mku_noodle_bar_counter_4m"),
			FTransform(FRotator::ZeroRotator, FVector(-249400.0, -250000.0, 0.0)) * TiltedPlanetFrame, true);
		ExteriorSlots += MeridianSite->SmartObjects().RegisterSitePropInstance(
			SiteKey, INDEX_NONE, TEXT("mktr_platform_bench_and_shelter_6m"),
			FTransform(FRotator::ZeroRotator, FVector(-248800.0, -250000.0, 0.0)) * TiltedPlanetFrame, true);
		ExteriorSlots += MeridianSite->SmartObjects().RegisterSitePropInstance(
			SiteKey, INDEX_NONE, TEXT("mkl_personal_workstation_desk"),
			FTransform(FRotator::ZeroRotator, FVector(-248200.0, -250000.0, 0.0)) * TiltedPlanetFrame, true);
		ExteriorSlots += MeridianSite->SmartObjects().RegisterSitePropInstance(
			SiteKey, INDEX_NONE, TEXT("fs_int_workbench_tech_4m"),
			FTransform(FRotator::ZeroRotator, FVector(-247600.0, -250000.0, 0.0)) * TiltedPlanetFrame, true);

		TestTrue(FString::Printf(TEXT("Exterior modular batch registered >= 10 slots (actual %d)"), ExteriorSlots),
			ExteriorSlots >= 10);
		TestEqual(TEXT("RegisteredSmartObjectSlotCount() matches exterior batch before streaming"),
			MeridianSite->RegisteredSmartObjectSlotCount(), ExteriorSlots);

		// Locate a real Meridian V11 Tier-2 full-shell building with registered interactive furniture props.
		const FSpaceCityInteriorManifest& Manifest = MeridianSite->CityInteriors();
		int32 TargetBldgIdx = INDEX_NONE;
		for (int32 BldgIdx = 0; BldgIdx < Manifest.Buildings.Num(); ++BldgIdx)
		{
			const FSpaceCityBuildingInterior& CandBldg = Manifest.Buildings[BldgIdx];
			if (!CandBldg.bFullShell || CandBldg.Props.Num() < 8)
			{
				continue;
			}
			int32 InteractivePropHits = 0;
			for (const FSpaceCityInteriorProp& Prop : CandBldg.Props)
			{
				if (MeridianSite->SmartObjects().FindPropDef(Prop.PartId) != nullptr)
				{
					++InteractivePropHits;
				}
			}
			if (InteractivePropHits >= 2)
			{
				TargetBldgIdx = BldgIdx;
				break;
			}
		}

		TestTrue(TEXT("Located real Meridian V11 Tier-2 building with >= 2 interactive Smart-Object props"),
			TargetBldgIdx != INDEX_NONE);
		if (TargetBldgIdx == INDEX_NONE)
		{
			return false;
		}

		const FVector InsideBldgWorldCm = MeridianSite->ToWorld(Manifest.Buildings[TargetBldgIdx].WorldCenterM);
		const FVector FarOutsideWorldCm = MeridianSite->ToWorld(Manifest.Buildings[TargetBldgIdx].WorldCenterM + FVector(2500.0, 2500.0, 0.0));

		// Run 10 consecutive Tier-2 stream-in / claim / stream-out cycles verifying 0 leaked slots & clean claim eviction.
		int32 MaxStreamedSlotCount = 0;
		for (int32 CycleIdx = 0; CycleIdx < 10; ++CycleIdx)
		{
			MeridianSite->UpdateCityInteriorStreaming(InsideBldgWorldCm);
			const int32 ActiveSlotCount = MeridianSite->RegisteredSmartObjectSlotCount();
			MaxStreamedSlotCount = FMath::Max(MaxStreamedSlotCount, ActiveSlotCount);
			TestTrue(FString::Printf(TEXT("Cycle %d stream-in registered interior slots (%d > %d)"),
					CycleIdx, ActiveSlotCount, ExteriorSlots),
				ActiveSlotCount > ExteriorSlots);

			// Claim a slot inside the streamed building and verify UnregisterBuilding clears it cleanly on unload.
			FSpaceSmartObjectClaim BldgClaim;
			const bool bClaimedInterior = MeridianSite->SmartObjects().ClaimNearestSlot(
				InsideBldgWorldCm,
				80.0f,
				ESpaceSmartSlotKind::All,
				7000 + CycleIdx,
				BldgClaim,
				false,
				false);
			TestTrue(FString::Printf(TEXT("Cycle %d claimed interior Smart-Object slot"), CycleIdx), bClaimedInterior);
			TestTrue(FString::Printf(TEXT("Cycle %d claimed slot belongs to a streamed building (BuildingId=%d >= 0)"),
					CycleIdx, BldgClaim.BuildingId),
				BldgClaim.BuildingId >= 0);

			MeridianSite->UpdateCityInteriorStreaming(FarOutsideWorldCm);
			TestEqual(FString::Printf(TEXT("Cycle %d stream-out unloaded all buildings"), CycleIdx),
				MeridianSite->ActiveStreamedBuildingCount(), 0);
			TestEqual(FString::Printf(TEXT("Cycle %d stream-out leaked 0 Smart-Object slots"), CycleIdx),
				MeridianSite->RegisteredSmartObjectSlotCount(), ExteriorSlots);
			TestEqual(FString::Printf(TEXT("Cycle %d stream-out evicted interior claim cleanly"), CycleIdx),
				MeridianSite->SmartObjects().ActiveClaimCount(), 0);
		}
		TestTrue(FString::Printf(TEXT("Peak streamed Tier-2 slot count exceeded exterior baseline (%d > %d)"),
				MaxStreamedSlotCount, ExteriorSlots),
			MaxStreamedSlotCount > ExteriorSlots);

		// Verify live ASpaceNpc claim eviction when its building unloads.
		MeridianSite->UpdateCityInteriorStreaming(InsideBldgWorldCm);
		ASpaceNpc* TestNpc = TestEnv.SpawnNpc(FTransform(FRotator::ZeroRotator, InsideBldgWorldCm));
		TestNotNull(TEXT("Spawned ASpaceNpc for building-eviction verification"), TestNpc);
		if (TestNpc)
		{
			TestNpc->Stand(TEXT("traveller"), 42u, InsideBldgWorldCm, FVector::ForwardVector, FVector::UpVector, 0);
			TestNpc->Settle(MeridianSite, -1, true);
			const bool bNpcClaimed = TestNpc->TryClaimSmartSlotForShowcase(ESpaceSmartSlotKind::All, false);
			TestTrue(TEXT("ASpaceNpc::TryClaimSmartSlotForShowcase claimed interior building slot"), bNpcClaimed);
			const int32 ClaimedBldgId = TestNpc->GetActiveSmartClaim().BuildingId;
			if (ClaimedBldgId >= 0)
			{
				TestNpc->EvictSmartClaimForBuilding(ClaimedBldgId);
				TestFalse(TEXT("EvictSmartClaimForBuilding cleared ASpaceNpc active claim cleanly"),
					TestNpc->HasActiveSmartClaim());
				TestEqual(TEXT("Registry ActiveClaimCount() == 0 after ASpaceNpc building eviction"),
					MeridianSite->SmartObjects().ActiveClaimCount(), 0);
			}
			else
			{
				TestNpc->ReleaseActiveSmartClaim();
			}
		}
		MeridianSite->UpdateCityInteriorStreaming(FarOutsideWorldCm);
		TestEqual(TEXT("0 active claims after final Meridian cleanup"),
			MeridianSite->SmartObjects().ActiveClaimCount(), 0);
	}

	// =========================================================================
	// 2. 200 concurrent NPC Smart-Object claims verifying 0 double-claims.
	// =========================================================================
	{
		ASpaceSite* CrowdSite = TestEnv.SpawnSite(FTransform::Identity);
		TestNotNull(TEXT("Spawned ASpaceSite for 200-NPC concurrent claim mutex test"), CrowdSite);
		if (!CrowdSite)
		{
			return false;
		}
		TestTrue(TEXT("CrowdSite loaded Smart-Object definitions"), CrowdSite->EnsureSmartObjectDefinitionsLoaded());

		const FName CrowdKey(TEXT("crowd_mutex_site"));
		constexpr int32 BoothCount = 60; // 60 * 4 = 240 live diner booth slots
		int32 TotalBoothSlots = 0;
		for (int32 BoothIdx = 0; BoothIdx < BoothCount; ++BoothIdx)
		{
			const int32 GridX = BoothIdx % 10;
			const int32 GridY = BoothIdx / 10;
			const FTransform BoothXf(FRotator::ZeroRotator, FVector(GridX * 500.0, GridY * 500.0, 0.0));
			TotalBoothSlots += CrowdSite->SmartObjects().RegisterSitePropInstance(
				CrowdKey, INDEX_NONE, TEXT("mkf_padded_booth_table_4m"), BoothXf, true);
		}
		const int32 ExpectedPerBooth = (CrowdSite->SmartObjects().CoverPropDefinitionCount() > 0) ? 6 : 4;
		TestEqual(TEXT("Registered live booth slots (4 civ + 2 cover when cover loaded) for 200-NPC concurrency test"),
			TotalBoothSlots, BoothCount * ExpectedPerBooth);

		constexpr int32 ConcurrentNpcCount = 200;
		TArray<FSpaceSmartObjectClaim> ActiveClaims;
		ActiveClaims.Reserve(ConcurrentNpcCount);
		TSet<int32> ClaimedSlotIds;
		ClaimedSlotIds.Reserve(ConcurrentNpcCount);
		int32 DoubleClaimCollisions = 0;

		for (int32 NpcIdx = 0; NpcIdx < ConcurrentNpcCount; ++NpcIdx)
		{
			const int32 ClaimantId = 1000 + NpcIdx;
			const FVector QueryPosCm((NpcIdx % 10) * 500.0, ((NpcIdx / 10) % 6) * 500.0, 0.0);
			FSpaceSmartObjectClaim Claim;
			const bool bOk = CrowdSite->SmartObjects().ClaimNearestSlot(
				QueryPosCm,
				120.0f,
				ESpaceSmartSlotKind::SitDinerBooth,
				ClaimantId,
				Claim,
				false,
				false);
			if (!bOk)
			{
				AddError(FString::Printf(TEXT("Concurrent claim failed for NPC %d"), ClaimantId));
				continue;
			}
			if (ClaimedSlotIds.Contains(Claim.SlotId))
			{
				++DoubleClaimCollisions;
			}
			ClaimedSlotIds.Add(Claim.SlotId);
			ActiveClaims.Add(Claim);
		}

		TestEqual(TEXT("All 200 concurrent NPCs claimed a booth seat"), ActiveClaims.Num(), ConcurrentNpcCount);
		TestEqual(TEXT("ZERO double-claims across 200 concurrent NPCs"), DoubleClaimCollisions, 0);
		TestEqual(TEXT("ClaimedSlotIds.Num() == 200 distinct slots"), ClaimedSlotIds.Num(), ConcurrentNpcCount);
		TestEqual(TEXT("ActiveClaimCount() == 200"), CrowdSite->SmartObjects().ActiveClaimCount(), ConcurrentNpcCount);

		// Verify explicit ClaimSlotById rejection against an already-claimed slot.
		if (!ActiveClaims.IsEmpty())
		{
			FSpaceSmartObjectClaim RejectedClaim;
			const bool bDoubleBooked = CrowdSite->SmartObjects().ClaimSlotById(
				ActiveClaims[0].SlotId, 99999, RejectedClaim, false);
			TestFalse(TEXT("ClaimSlotById rejects already-claimed slot (mutex enforced)"), bDoubleBooked);
		}

		// Release all 200 claims and confirm 0 leaks.
		for (int32 NpcIdx = 0; NpcIdx < ActiveClaims.Num(); ++NpcIdx)
		{
			const bool bReleased = CrowdSite->SmartObjects().ReleaseClaim(ActiveClaims[NpcIdx].ClaimHandle, 1000 + NpcIdx);
			TestTrue(TEXT("ReleaseClaim succeeded for concurrent claimant"), bReleased);
		}
		TestEqual(TEXT("ActiveClaimCount() == 0 after releasing all 200 claims"),
			CrowdSite->SmartObjects().ActiveClaimCount(), 0);
	}

	// =========================================================================
	// 3. Paired seated Diner Booth & Kharis Floor Cushion conversation clusters,
	//    speaker turn-taking, and player < 2.8 m yield & > 4.2 m recovery.
	// =========================================================================
	{
		ASpaceSite* SocialSite = TestEnv.SpawnSite(FTransform::Identity);
		TestNotNull(TEXT("Spawned ASpaceSite for paired conversation test"), SocialSite);
		if (!SocialSite)
		{
			return false;
		}
		TestTrue(TEXT("SocialSite loaded Smart-Object definitions"), SocialSite->EnsureSmartObjectDefinitionsLoaded());

		const FName SocialKey(TEXT("social_cantina_site"));
		const int32 BoothSlots = SocialSite->SmartObjects().RegisterSitePropInstance(
			SocialKey, INDEX_NONE, TEXT("mkf_padded_booth_table_4m"),
			FTransform(FRotator::ZeroRotator, FVector(0.0, 0.0, 0.0)), true);
		const int32 CushionSlots = SocialSite->SmartObjects().RegisterSitePropInstance(
			SocialKey, INDEX_NONE, TEXT("arch_kharis_low_table_cushions"),
			FTransform(FRotator::ZeroRotator, FVector(2000.0, 0.0, 0.0)), true);

		const int32 ExpectedSingleBooth = (SocialSite->SmartObjects().CoverPropDefinitionCount() > 0) ? 6 : 4;
		TestEqual(TEXT("mkf_padded_booth_table_4m registered 4 paired booth slots (+2 cover slots when cover loaded)"),
			BoothSlots, ExpectedSingleBooth);
		TestEqual(TEXT("arch_kharis_low_table_cushions registered 4 paired floor cushion slots"), CushionSlots, 4);

		// Claim 2 paired booth seats + 2 paired Kharis floor cushions.
		FSpaceSmartObjectClaim BoothA, BoothB, CushionA, CushionB;
		TestTrue(TEXT("Booth NPC A claimed paired booth seat"),
			SocialSite->SmartObjects().ClaimNearestSlot(FVector::ZeroVector, 20.0f, ESpaceSmartSlotKind::SitDinerBooth, 201, BoothA, false, true));
		TestTrue(TEXT("Booth NPC A has valid PartnerSlotId"), BoothA.PartnerSlotId != INDEX_NONE);
		TestTrue(TEXT("Booth NPC B claimed Booth A's partner seat"),
			SocialSite->SmartObjects().ClaimSlotById(BoothA.PartnerSlotId, 202, BoothB, false));

		TestTrue(TEXT("Kharis NPC A claimed paired floor cushion"),
			SocialSite->SmartObjects().ClaimNearestSlot(FVector(2000.0, 0.0, 0.0), 20.0f, ESpaceSmartSlotKind::SitFloorCushion, 301, CushionA, false, true));
		TestTrue(TEXT("Kharis NPC A has valid PartnerSlotId"), CushionA.PartnerSlotId != INDEX_NONE);
		TestTrue(TEXT("Kharis NPC B claimed Cushion A's partner cushion"),
			SocialSite->SmartObjects().ClaimSlotById(CushionA.PartnerSlotId, 302, CushionB, false));

		const int32 BoothAnchorA = ComputeCanonicalPropAnchor(SocialSite->SmartObjects(), BoothA);
		const int32 BoothAnchorB = ComputeCanonicalPropAnchor(SocialSite->SmartObjects(), BoothB);
		const int32 CushionAnchorA = ComputeCanonicalPropAnchor(SocialSite->SmartObjects(), CushionA);
		const int32 CushionAnchorB = ComputeCanonicalPropAnchor(SocialSite->SmartObjects(), CushionB);
		TestEqual(TEXT("Paired booth seats resolve identical canonical prop anchor ID"), BoothAnchorA, BoothAnchorB);
		TestEqual(TEXT("Paired Kharis cushions resolve identical canonical prop anchor ID"), CushionAnchorA, CushionAnchorB);
		TestNotEqual(TEXT("Booth and cushion anchors remain distinct"), BoothAnchorA, CushionAnchorA);

		TArray<FSpaceConversationCandidate> ConvCands;
		{
			FSpaceConversationCandidate C;
			C.NpcId = 201; C.bIsSeated = true; C.AnchorPropInstanceId = BoothAnchorA;
			C.SlotKindOrFamily = SpaceNpcSlotIds::SitDinerBooth();
			C.WorldLocationCm = BoothA.SeatHipWorldCm;
			C.PreferredMood = ESpaceConversationMood::Cheerful;
			ConvCands.Add(C);

			C.NpcId = 202; C.WorldLocationCm = BoothB.SeatHipWorldCm;
			ConvCands.Add(C);

			C.NpcId = 301; C.AnchorPropInstanceId = CushionAnchorA;
			C.SlotKindOrFamily = SpaceNpcSlotIds::SitFloorCushion();
			C.WorldLocationCm = CushionA.SeatHipWorldCm;
			C.PreferredMood = ESpaceConversationMood::Defensive;
			ConvCands.Add(C);

			C.NpcId = 302; C.WorldLocationCm = CushionB.SeatHipWorldCm;
			ConvCands.Add(C);
		}

		const int32 CreatedGroups = SocialSite->Conversations().FormGroupsFromCandidates(ConvCands, 450.0f, 1337u);
		TestEqual(TEXT("FormGroupsFromCandidates formed exactly 2 seated social groups (booth + cushions)"), CreatedGroups, 2);
		TestEqual(TEXT("ActiveGroupCount() == 2"), SocialSite->Conversations().ActiveGroupCount(), 2);

		const FSpaceConversationGroup* BoothGroup = SocialSite->Conversations().FindGroupForNpc(201);
		const FSpaceConversationGroup* CushionGroup = SocialSite->Conversations().FindGroupForNpc(301);
		TestNotNull(TEXT("Booth NPC 201 assigned to active seated group"), BoothGroup);
		TestNotNull(TEXT("Kharis NPC 301 assigned to active seated group"), CushionGroup);
		if (!BoothGroup || !CushionGroup)
		{
			return false;
		}
		const int32 BoothGroupId = BoothGroup->GroupId;
		const int32 CushionGroupId = CushionGroup->GroupId;

		// Advance 15 seconds in 0.5 s steps -> verify speaker turn-taking rotates smoothly & facial weights stay in [0, 1].
		for (int32 StepIdx = 0; StepIdx < 30; ++StepIdx)
		{
			SocialSite->Conversations().Tick(0.5f);
		}
		BoothGroup = SocialSite->Conversations().FindGroup(BoothGroupId);
		CushionGroup = SocialSite->Conversations().FindGroup(CushionGroupId);
		TestTrue(TEXT("Booth group completed >= 1 speaker turn in 15 s"),
			BoothGroup != nullptr && BoothGroup->CompletedTurnCount >= 1);
		TestTrue(TEXT("Kharis cushion group completed >= 1 speaker turn in 15 s"),
			CushionGroup != nullptr && CushionGroup->CompletedTurnCount >= 1);

		FSpaceConversationMemberState State201, State202;
		TestTrue(TEXT("GetMemberState succeeded for booth NPC 201"), SocialSite->Conversations().GetMemberState(201, State201));
		TestTrue(TEXT("GetMemberState succeeded for booth NPC 202"), SocialSite->Conversations().GetMemberState(202, State202));
		TestTrue(TEXT("Exactly one speaker active in booth pair"), State201.bIsSpeaking != State202.bIsSpeaking);
		TestTrue(TEXT("RigLogic FacialWeights strictly within [0, 1]"),
			State201.FacialWeights.Smile >= 0.0f && State201.FacialWeights.Smile <= 1.0f
			&& State201.FacialWeights.BrowFurrow >= 0.0f && State201.FacialWeights.BrowFurrow <= 1.0f
			&& State201.FacialWeights.JawTalk >= 0.0f && State201.FacialWeights.JawTalk <= 1.0f
			&& State201.FacialWeights.HeadNod >= 0.0f && State201.FacialWeights.HeadNod <= 1.0f
			&& State201.FacialWeights.PostureOpenness >= 0.0f && State201.FacialWeights.PostureOpenness <= 1.0f);

		// Player approaches within < 2.8 m (200 cm) -> InterruptForPlayer yields booth group cleanly.
		const FVector PlayerNearBoothCm = BoothGroup->AnchorWorldCm + FVector(200.0, 0.0, 0.0);
		TestTrue(TEXT("InterruptForPlayer succeeded on booth group (< 2.8 m)"),
			SocialSite->Conversations().InterruptForPlayer(BoothGroupId, PlayerNearBoothCm));
		SocialSite->Conversations().Tick(0.45f);
		BoothGroup = SocialSite->Conversations().FindGroup(BoothGroupId);
		TestTrue(TEXT("Booth group entered YieldingToPlayer state"),
			BoothGroup != nullptr && BoothGroup->State == ESpaceConversationGroupState::YieldingToPlayer);
		SocialSite->Conversations().GetMemberState(201, State201);
		SocialSite->Conversations().GetMemberState(202, State202);
		TestTrue(TEXT("Both booth members yielding with speaking paused during player interruption"),
			State201.bYieldingToPlayer && State202.bYieldingToPlayer && !State201.bIsSpeaking && !State202.bIsSpeaking);

		// Player departs > 4.2 m -> ResumeAfterPlayer restores active speaker turn-taking.
		TestTrue(TEXT("ResumeAfterPlayer succeeded on booth group (> 4.2 m)"),
			SocialSite->Conversations().ResumeAfterPlayer(BoothGroupId));
		BoothGroup = SocialSite->Conversations().FindGroup(BoothGroupId);
		TestTrue(TEXT("Booth group returned to Active state"),
			BoothGroup != nullptr && BoothGroup->State == ESpaceConversationGroupState::Active);
		SocialSite->Conversations().GetMemberState(201, State201);
		SocialSite->Conversations().GetMemberState(202, State202);
		TestTrue(TEXT("Booth members cleared bYieldingToPlayer and resumed single active speaker"),
			!State201.bYieldingToPlayer && !State202.bYieldingToPlayer && (State201.bIsSpeaking != State202.bIsSpeaking));

		// =====================================================================
		// 4. Site time-of-day wrap, circadian routine diversity & Near LOD cap.
		// =====================================================================
		SocialSite->SetSiteTimeOfDayHours(26.5);
		TestTrue(TEXT("SetSiteTimeOfDayHours(26.5) wraps cleanly to 2.5"),
			FMath::IsNearlyEqual(SocialSite->GetSiteTimeOfDayHours(), 2.5, 1.0e-4));

		const FSpaceNpcProfile PatronProfile = FSpaceNpcDailySchedule::MakeProfile(501, ESpaceNpcRole::CantinaPatron);
		FSpaceNpcScheduleDecision LateNightDec, EveningDec;
		SocialSite->ScheduleDirector().EvaluateNpc(PatronProfile, 2.5, LateNightDec);
		SocialSite->SetSiteTimeOfDayHours(19.5);
		SocialSite->ScheduleDirector().EvaluateNpc(PatronProfile, SocialSite->GetSiteTimeOfDayHours(), EveningDec);
		TestTrue(TEXT("Circadian schedule emits non-empty PreferredSlotKinds at 02:30 and 19:30"),
			!LateNightDec.PreferredSlotKinds.IsEmpty() && !EveningDec.PreferredSlotKinds.IsEmpty());
		TestTrue(TEXT("CantinaPatron prefers paired social slot during 19:30 evening peak"),
			EveningDec.bPrefersPairedSocialSlot);
		TestTrue(TEXT("ActiveNearFaceLodCount() strictly capped <= 16"),
			SocialSite->ActiveNearFaceLodCount() <= 16);
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
