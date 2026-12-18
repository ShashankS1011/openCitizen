// Live UE 5.8 Automation Test for Phase B Vertical Slice 1:
//   - Rich 24-hour circadian civilian daily routine engine across 14 authentic roles
//     (Port Meridian, Mos Karran, Planetary Outposts) and all 15 canonical Smart-Object slot_kinds
//   - Continuous 0..24 h time wrapping + deterministic per-NPC stagger & activity diversity
//   - Seated (diner_booth / bar_counter / plaza_bench / floor_cushions) & standing 2-3 NPC
//     conversation groups across all 4 moods (Neutral / Cheerful / Defensive / Angry)
//   - Smooth 3.5..7.5 s speaker turn-taking, MetaHuman RigLogic facial weights [0..1], & player interrupt
//   - All 16 locomotion / prop-carry / seated / combat animation overlays with monotonic speeds
//   - 500-civilian simulation benchmark (< 1.0 ms per step)
#if WITH_DEV_AUTOMATION_TESTS

#include "HAL/PlatformTime.h"
#include "Misc/AutomationTest.h"
#include "SpaceNpcSchedule.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceNpcScheduleTest, "SpaceGame.NPC.DailyRoutines",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceNpcScheduleTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	const FSpaceNpcDailySchedule Schedule;

	// -------------------------------------------------------------------------
	// 1. Canonical Slot-Kind Contract & All 14 Civilian Roles Across 0..23h
	// -------------------------------------------------------------------------
	{
		const int32 RoleCount = static_cast<int32>(ESpaceNpcRole::Count);
		TestTrue(
			FString::Printf(TEXT("Civilian role count >= 12 (actual=%d)"), RoleCount),
			RoleCount >= 12);
		TestEqual(
			TEXT("Canonical prop slot_kind catalog matches exact 15 registry slot_kinds"),
			SpaceNpcSlotIds::AllPropSlotKinds().Num(),
			15);
		TestEqual(
			TEXT("Canonical prop family catalog matches exact 24 registry families"),
			SpaceNpcSlotIds::AllPropFamilies().Num(),
			24);

		// Verify role name round-trip and SpaceNpcLife legacy aliases.
		for (int32 RoleIdx = 0; RoleIdx < RoleCount; ++RoleIdx)
		{
			const ESpaceNpcRole Role = static_cast<ESpaceNpcRole>(RoleIdx);
			const FName Label = FSpaceNpcDailySchedule::RoleToName(Role);
			TestFalse(TEXT("RoleToName is non-None"), Label == NAME_None);

			ESpaceNpcRole ParsedRole = ESpaceNpcRole::TransitCommuter;
			const bool bParsed = FSpaceNpcDailySchedule::RoleFromName(Label, ParsedRole);
			TestTrue(FString::Printf(TEXT("RoleFromName round-trip for %s"), *Label.ToString()), bParsed);
			TestEqual(TEXT("RoleFromName returned matching enum"), static_cast<uint8>(ParsedRole), static_cast<uint8>(Role));
		}

		// Verify continuous TimeOfDayHours wrapping edge cases.
		TestTrue(
			TEXT("NormalizeTimeOfDayHours(24.0) wraps to 0.0"),
			FMath::IsNearlyEqual(FSpaceNpcDailySchedule::NormalizeTimeOfDayHours(24.0), 0.0, 1e-6));
		TestTrue(
			TEXT("NormalizeTimeOfDayHours(25.75) wraps to 1.75"),
			FMath::IsNearlyEqual(FSpaceNpcDailySchedule::NormalizeTimeOfDayHours(25.75), 1.75, 1e-6));
		TestTrue(
			TEXT("NormalizeTimeOfDayHours(-2.25) wraps to 21.75"),
			FMath::IsNearlyEqual(FSpaceNpcDailySchedule::NormalizeTimeOfDayHours(-2.25), 21.75, 1e-6));
		TestTrue(
			TEXT("NormalizeTimeOfDayHours(48.5) wraps to 0.5"),
			FMath::IsNearlyEqual(FSpaceNpcDailySchedule::NormalizeTimeOfDayHours(48.5), 0.5, 1e-6));

		// Evaluate every civilian role at every hour 0..23h (with multiple NPC seeds so secondary blocks fire too).
		TSet<FName> ObservedPropSlotKinds;
		TSet<ESpaceNpcRegion> ObservedRegions;
		FSpaceNpcScheduleDecision Decision;

		for (int32 RoleIdx = 0; RoleIdx < RoleCount; ++RoleIdx)
		{
			const ESpaceNpcRole Role = static_cast<ESpaceNpcRole>(RoleIdx);
			ObservedRegions.Add(FSpaceNpcDailySchedule::GetRoleRegion(Role));

			for (int32 SeedIdx = 0; SeedIdx < 3; ++SeedIdx)
			{
				const FSpaceNpcProfile Profile = FSpaceNpcDailySchedule::MakeProfile(1000 + RoleIdx * 31 + SeedIdx, Role);
				TestTrue(
					TEXT("ShiftOffsetHours strictly within [-0.75, +0.75]"),
					Profile.Personality.ShiftOffsetHours >= FSpaceNpcDailySchedule::MinShiftOffsetHours
					&& Profile.Personality.ShiftOffsetHours <= FSpaceNpcDailySchedule::MaxShiftOffsetHours);
				TestTrue(
					TEXT("DwellDurationSec strictly within [20, 90]"),
					Profile.Personality.DwellDurationSec >= FSpaceNpcDailySchedule::MinDwellDurationSec
					&& Profile.Personality.DwellDurationSec <= FSpaceNpcDailySchedule::MaxDwellDurationSec);

				for (int32 HourIdx = 0; HourIdx < 24; ++HourIdx)
				{
					Schedule.EvaluateNpc(Profile, static_cast<double>(HourIdx) + 0.25, Decision);

					TestTrue(
						FString::Printf(TEXT("Role=%s Hour=%d has valid activity"), *FSpaceNpcDailySchedule::RoleToName(Role).ToString(), HourIdx),
						static_cast<uint8>(Decision.Activity) < static_cast<uint8>(ESpaceNpcActivity::Count));
					TestTrue(
						FString::Printf(TEXT("Role=%s Hour=%d has non-empty PreferredSlotKinds"), *FSpaceNpcDailySchedule::RoleToName(Role).ToString(), HourIdx),
						Decision.PreferredSlotKinds.Num() > 0);
					TestTrue(
						FString::Printf(TEXT("Role=%s Hour=%d has non-empty PreferredPropFamilies"), *FSpaceNpcDailySchedule::RoleToName(Role).ToString(), HourIdx),
						Decision.PreferredPropFamilies.Num() > 0);
					TestTrue(
						TEXT("EffectiveLocalHour strictly in [0, 24)"),
						Decision.EffectiveLocalHour >= 0.0 && Decision.EffectiveLocalHour < 24.0);
					TestTrue(
						TEXT("Decision DwellDurationSec within [20, 90]"),
						Decision.DwellDurationSec >= 20.0f && Decision.DwellDurationSec <= 90.0f);

					for (const FName SlotKind : Decision.PreferredSlotKinds)
					{
						TestTrue(
							FString::Printf(TEXT("SlotKind %s is canonical prop_interaction_registry.json slot_kind"), *SlotKind.ToString()),
							SpaceNpcSlotIds::IsCanonicalPropSlotKind(SlotKind));
						ObservedPropSlotKinds.Add(SlotKind);
					}
					for (const FName PropFamily : Decision.PreferredPropFamilies)
					{
						TestTrue(
							FString::Printf(TEXT("PropFamily %s is canonical prop_interaction_registry.json family"), *PropFamily.ToString()),
							SpaceNpcSlotIds::IsCanonicalPropFamily(PropFamily));
					}
				}
			}
		}

		TestEqual(TEXT("Roles span all 3 world regions (Port Meridian, Mos Karran, Outpost)"), ObservedRegions.Num(), 3);
		TestEqual(
			FString::Printf(TEXT("All 15 canonical prop slot_kinds exercised across 24h schedules (observed=%d/15)"), ObservedPropSlotKinds.Num()),
			ObservedPropSlotKinds.Num(),
			15);

		// Confirm wrapped clock produces identical schedule decisions across day rollover.
		const FSpaceNpcProfile WrapProfile = FSpaceNpcDailySchedule::MakeProfile(4242, ESpaceNpcRole::CorporateAnalyst);
		const FSpaceNpcScheduleDecision AtBase = Schedule.EvaluateNpc(WrapProfile, 1.5);
		const FSpaceNpcScheduleDecision AtPlus24 = Schedule.EvaluateNpc(WrapProfile, 25.5);
		const FSpaceNpcScheduleDecision AtMinus24 = Schedule.EvaluateNpc(WrapProfile, -22.5);
		TestEqual(TEXT("25.5h matches 1.5h activity"), static_cast<uint8>(AtPlus24.Activity), static_cast<uint8>(AtBase.Activity));
		TestEqual(TEXT("-22.5h matches 1.5h activity"), static_cast<uint8>(AtMinus24.Activity), static_cast<uint8>(AtBase.Activity));
		TestEqual(TEXT("25.5h matches 1.5h top slot_kind"), AtPlus24.PreferredSlotKinds[0], AtBase.PreferredSlotKinds[0]);
	}

	// -------------------------------------------------------------------------
	// 2. Deterministic Per-NPC Stagger & Simultaneous Activity Diversity (64 NPCs)
	// -------------------------------------------------------------------------
	{
		constexpr int32 CrowdSize = 64;
		const int32 RoleCount = static_cast<int32>(ESpaceNpcRole::Count);

		TArray<FSpaceNpcProfile> Crowd;
		Crowd.Reserve(CrowdSize);
		float MinShift = 99.0f;
		float MaxShift = -99.0f;
		float MinDwell = 999.0f;
		float MaxDwell = -1.0f;

		for (int32 CrowdIdx = 0; CrowdIdx < CrowdSize; ++CrowdIdx)
		{
			const ESpaceNpcRole Role = static_cast<ESpaceNpcRole>(CrowdIdx % RoleCount);
			const FSpaceNpcProfile Profile = FSpaceNpcDailySchedule::MakeProfile(5000 + CrowdIdx, Role);

			// Verify determinism on repeated MakeProfile call.
			const FSpaceNpcProfile Duplicate = FSpaceNpcDailySchedule::MakeProfile(5000 + CrowdIdx, Role);
			TestEqual(TEXT("Deterministic ShiftOffsetHours"), Profile.Personality.ShiftOffsetHours, Duplicate.Personality.ShiftOffsetHours);
			TestEqual(TEXT("Deterministic DwellDurationSec"), Profile.Personality.DwellDurationSec, Duplicate.Personality.DwellDurationSec);
			TestEqual(TEXT("Deterministic BarPropensity"), Profile.Personality.BarPropensity, Duplicate.Personality.BarPropensity);

			MinShift = FMath::Min(MinShift, Profile.Personality.ShiftOffsetHours);
			MaxShift = FMath::Max(MaxShift, Profile.Personality.ShiftOffsetHours);
			MinDwell = FMath::Min(MinDwell, Profile.Personality.DwellDurationSec);
			MaxDwell = FMath::Max(MaxDwell, Profile.Personality.DwellDurationSec);
			Crowd.Add(Profile);
		}

		TestTrue(
			FString::Printf(TEXT("Per-NPC shift jitter spans > 1.0 h across 64 civilians (range=[%.2f, %.2f])"), MinShift, MaxShift),
			(MaxShift - MinShift) > 1.0f);
		TestTrue(
			FString::Printf(TEXT("Per-NPC dwell duration spans > 45 s across 64 civilians (range=[%.1f, %.1f])"), MinDwell, MaxDwell),
			(MaxDwell - MinDwell) > 45.0f);

		TArray<FSpaceNpcScheduleDecision> NoonDecisions;
		TArray<FSpaceNpcScheduleDecision> EveningDecisions;
		Schedule.StepPopulation(Crowd, 12.25, NoonDecisions);
		Schedule.StepPopulation(Crowd, 19.25, EveningDecisions);

		TSet<ESpaceNpcActivity> NoonActivities;
		TSet<ESpaceNpcActivity> EveningActivities;
		for (int32 CrowdIdx = 0; CrowdIdx < CrowdSize; ++CrowdIdx)
		{
			NoonActivities.Add(NoonDecisions[CrowdIdx].Activity);
			EveningActivities.Add(EveningDecisions[CrowdIdx].Activity);
		}

		TestTrue(
			FString::Printf(TEXT("Noon (12:15) produces >= 4 simultaneous civilian activities (actual=%d)"), NoonActivities.Num()),
			NoonActivities.Num() >= 4);
		TestTrue(
			FString::Printf(TEXT("Evening (19:15) produces >= 4 simultaneous civilian activities (actual=%d)"), EveningActivities.Num()),
			EveningActivities.Num() >= 4);

		// Verify venue propensity stagger produces different top venue picks among evening patrons.
		TSet<FName> DistinctEveningTopSlots;
		for (int32 PatronIdx = 0; PatronIdx < 24; ++PatronIdx)
		{
			const FSpaceNpcProfile Patron = FSpaceNpcDailySchedule::MakeProfile(9000 + PatronIdx, ESpaceNpcRole::CantinaPatron);
			const FSpaceNpcScheduleDecision PatronDec = Schedule.EvaluateNpc(Patron, 20.0);
			if (PatronDec.PreferredSlotKinds.Num() > 0)
			{
				DistinctEveningTopSlots.Add(PatronDec.PreferredSlotKinds[0]);
			}
		}
		TestTrue(
			FString::Printf(TEXT("Evening CantinaPatrons stagger across >= 2 distinct top venue slot_kinds (actual=%d)"), DistinctEveningTopSlots.Num()),
			DistinctEveningTopSlots.Num() >= 2);
	}

	// -------------------------------------------------------------------------
	// 3. Seated & Standing Social Conversation Groups, All 4 Moods, RigLogic & Player Interrupt
	// -------------------------------------------------------------------------
	{
		FSpaceConversationDirector Director;

		// Reject invalid group sizes, duplicate members, and non-paired seated anchors.
		TestEqual(
			TEXT("Reject 1-NPC conversation group"),
			Director.CreateGroup({ 101 }, ESpaceConversationFormation::Standing, NAME_None, ESpaceConversationMood::Neutral),
			INDEX_NONE);
		TestEqual(
			TEXT("Reject 4-NPC conversation group"),
			Director.CreateGroup({ 101, 102, 103, 104 }, ESpaceConversationFormation::Standing, NAME_None, ESpaceConversationMood::Neutral),
			INDEX_NONE);
		TestEqual(
			TEXT("Reject duplicate NPC in conversation group"),
			Director.CreateGroup({ 101, 101 }, ESpaceConversationFormation::Standing, NAME_None, ESpaceConversationMood::Neutral),
			INDEX_NONE);
		TestEqual(
			TEXT("Reject seated conversation at non-paired cargo_crate"),
			Director.CreateGroup({ 101, 102 }, ESpaceConversationFormation::Seated, SpaceNpcSlotIds::FamilyCargoCrate(), ESpaceConversationMood::Neutral),
			INDEX_NONE);

		// Create 4 groups spanning Seated (diner_booth, bar_counter, floor_cushions) & Standing across all 4 moods!
		const int32 NeutralBoothGroup = Director.CreateGroup(
			{ 201, 202 },
			ESpaceConversationFormation::Seated,
			SpaceNpcSlotIds::FamilyDinerBooth(),
			ESpaceConversationMood::Neutral,
			FVector(1000.0, 500.0, 0.0),
			1001u);
		const int32 CheerfulBarGroup = Director.CreateGroup(
			{ 203, 204, 205 },
			ESpaceConversationFormation::Seated,
			SpaceNpcSlotIds::FamilyBarCounter(),
			ESpaceConversationMood::Cheerful,
			FVector(2000.0, 500.0, 0.0),
			2002u);
		const int32 DefensiveCushionGroup = Director.CreateGroup(
			{ 206, 207 },
			ESpaceConversationFormation::Seated,
			SpaceNpcSlotIds::FamilyFloorCushions(),
			ESpaceConversationMood::Defensive,
			FVector(3000.0, 500.0, 0.0),
			3003u);
		const int32 AngryStandingGroup = Director.CreateGroup(
			{ 208, 209, 210 },
			ESpaceConversationFormation::Standing,
			NAME_None,
			ESpaceConversationMood::Angry,
			FVector(4000.0, 500.0, 0.0),
			4004u);

		TestTrue(TEXT("Created seated Neutral diner_booth group"), NeutralBoothGroup != INDEX_NONE);
		TestTrue(TEXT("Created seated Cheerful bar_counter 3-NPC group"), CheerfulBarGroup != INDEX_NONE);
		TestTrue(TEXT("Created seated Defensive floor_cushions group"), DefensiveCushionGroup != INDEX_NONE);
		TestTrue(TEXT("Created standing Angry 3-NPC plaza group"), AngryStandingGroup != INDEX_NONE);
		TestEqual(TEXT("ActiveGroupCount == 4"), Director.ActiveGroupCount(), 4);

		// Verify seated anchor resolution mapped families cleanly to canonical slot_kinds.
		const FSpaceConversationGroup* BoothPtr = Director.FindGroup(NeutralBoothGroup);
		TestNotNull(TEXT("FindGroup(NeutralBoothGroup) valid"), BoothPtr);
		if (BoothPtr != nullptr)
		{
			TestEqual(TEXT("Seated diner_booth resolved sit_diner_booth"), BoothPtr->AnchorSlotKind, SpaceNpcSlotIds::SitDinerBooth());
		}

		// Tick 26.0 seconds in 0.5 s increments so every 2- and 3-NPC group completes multiple turns.
		bool bAllTurnDurationsInRange = true;
		bool bAllRigLogicWeightsValid = true;
		bool bAlwaysSingleActiveSpeaker = true;

		for (int32 TickIdx = 0; TickIdx < 52; ++TickIdx)
		{
			Director.Tick(0.5f);

			for (const FSpaceConversationGroup& Grp : Director.GetGroups())
			{
				if (Grp.CurrentTurnDurationSec < FSpaceConversationDirector::MinTurnDurationSec
					|| Grp.CurrentTurnDurationSec > FSpaceConversationDirector::MaxTurnDurationSec)
				{
					bAllTurnDurationsInRange = false;
				}

				int32 SpeakingCount = 0;
				for (const FSpaceConversationMemberState& Member : Grp.Members)
				{
					if (Member.bIsSpeaking)
					{
						++SpeakingCount;
					}
					const FSpaceConversationFacialWeights& W = Member.FacialWeights;
					const bool bValid =
						FMath::IsFinite(W.Smile) && W.Smile >= 0.0f && W.Smile <= 1.0f
						&& FMath::IsFinite(W.BrowFurrow) && W.BrowFurrow >= 0.0f && W.BrowFurrow <= 1.0f
						&& FMath::IsFinite(W.JawTalk) && W.JawTalk >= 0.0f && W.JawTalk <= 1.0f
						&& FMath::IsFinite(W.HeadNod) && W.HeadNod >= 0.0f && W.HeadNod <= 1.0f
						&& FMath::IsFinite(W.PostureOpenness) && W.PostureOpenness >= 0.0f && W.PostureOpenness <= 1.0f;
					if (!bValid)
					{
						bAllRigLogicWeightsValid = false;
					}
				}
				if (Grp.State == ESpaceConversationGroupState::Active && SpeakingCount != 1)
				{
					bAlwaysSingleActiveSpeaker = false;
				}
			}
		}

		TestTrue(TEXT("All speaker turn durations strictly within [3.5, 7.5] s"), bAllTurnDurationsInRange);
		TestTrue(TEXT("All MetaHuman RigLogic facial weights finite and strictly in [0..1]"), bAllRigLogicWeightsValid);
		TestTrue(TEXT("Every active conversation group has exactly 1 speaker at all times"), bAlwaysSingleActiveSpeaker);

		// Confirm every member of all 4 groups took at least 1 speaking turn (clean speaker alternation).
		for (const FSpaceConversationGroup& Grp : Director.GetGroups())
		{
			TestTrue(
				FString::Printf(TEXT("Group %d completed >= 3 turns in 26s (actual=%d)"), Grp.GroupId, Grp.CompletedTurnCount),
				Grp.CompletedTurnCount >= 3);
			for (const FSpaceConversationMemberState& Member : Grp.Members)
			{
				TestTrue(
					FString::Printf(TEXT("Member %d in Group %d spoke >= 1 turn (actual=%d)"), Member.NpcId, Grp.GroupId, Member.TurnsSpoken),
					Member.TurnsSpoken >= 1);
			}
		}

		// Verify perceptual RigLogic ordering across all 4 moods (speaker role).
		const FSpaceConversationFacialWeights WNeutral = FSpaceConversationDirector::EvaluateFacialWeights(
			ESpaceConversationMood::Neutral, true, ESpaceConversationGesture::ExplainHands, 1.0f, false, 1.0f);
		const FSpaceConversationFacialWeights WCheerful = FSpaceConversationDirector::EvaluateFacialWeights(
			ESpaceConversationMood::Cheerful, true, ESpaceConversationGesture::LaughCheerful, 1.0f, false, 1.0f);
		const FSpaceConversationFacialWeights WDefensive = FSpaceConversationDirector::EvaluateFacialWeights(
			ESpaceConversationMood::Defensive, true, ESpaceConversationGesture::CrossArmsDefensive, 1.0f, false, 1.0f);
		const FSpaceConversationFacialWeights WAngry = FSpaceConversationDirector::EvaluateFacialWeights(
			ESpaceConversationMood::Angry, true, ESpaceConversationGesture::PointArgumentAngry, 1.0f, false, 1.0f);
		const FSpaceConversationFacialWeights WListener = FSpaceConversationDirector::EvaluateFacialWeights(
			ESpaceConversationMood::Neutral, false, ESpaceConversationGesture::NodAgree, 1.0f, false, 1.0f);

		TestTrue(TEXT("Cheerful Smile > Neutral Smile > Defensive Smile"), WCheerful.Smile > WNeutral.Smile && WNeutral.Smile > WDefensive.Smile);
		TestTrue(TEXT("Angry BrowFurrow > Defensive BrowFurrow > Neutral BrowFurrow"), WAngry.BrowFurrow > WDefensive.BrowFurrow && WDefensive.BrowFurrow > WNeutral.BrowFurrow);
		TestTrue(TEXT("Cheerful PostureOpenness > Neutral > Defensive"), WCheerful.PostureOpenness > WNeutral.PostureOpenness && WNeutral.PostureOpenness > WDefensive.PostureOpenness);
		TestTrue(TEXT("Active speaker JawTalk > 0.0"), WNeutral.JawTalk > 0.0f && WCheerful.JawTalk > 0.0f && WAngry.JawTalk > 0.0f);
		TestEqual(TEXT("Neutral listener JawTalk == 0.0"), WListener.JawTalk, 0.0f);
		TestTrue(TEXT("NodAgree listener HeadNod >= 0.70"), WListener.HeadNod >= 0.70f);

		// Test InterruptForPlayer(GroupId) graceful yield + ResumeAfterPlayer(GroupId).
		const FSpaceConversationGroup* PreInterrupt = Director.FindGroup(CheerfulBarGroup);
		const int32 TurnsBeforeInterrupt = PreInterrupt ? PreInterrupt->CompletedTurnCount : 0;

		const bool bInterrupted = Director.InterruptForPlayer(CheerfulBarGroup, FVector(1900.0, 420.0, 0.0));
		TestTrue(TEXT("InterruptForPlayer succeeded on CheerfulBarGroup"), bInterrupted);
		Director.Tick(6.0f); // Longer than a normal turn — yielded group must NOT cycle turns!

		const FSpaceConversationGroup* YieldedGrp = Director.FindGroup(CheerfulBarGroup);
		TestNotNull(TEXT("Yielded group remains queryable"), YieldedGrp);
		if (YieldedGrp != nullptr)
		{
			TestEqual(TEXT("Group state is YieldingToPlayer"), static_cast<uint8>(YieldedGrp->State), static_cast<uint8>(ESpaceConversationGroupState::YieldingToPlayer));
			TestEqual(TEXT("Turn counter frozen while yielded to player"), YieldedGrp->CompletedTurnCount, TurnsBeforeInterrupt);
			for (const FSpaceConversationMemberState& Member : YieldedGrp->Members)
			{
				TestFalse(TEXT("Yielded member is not speaking to other NPCs"), Member.bIsSpeaking);
				TestTrue(TEXT("Yielded member flagged bYieldingToPlayer"), Member.bYieldingToPlayer);
				TestEqual(TEXT("Yielded member JawTalk == 0.0"), Member.FacialWeights.JawTalk, 0.0f);
			}
		}

		const bool bResumed = Director.ResumeAfterPlayer(CheerfulBarGroup);
		TestTrue(TEXT("ResumeAfterPlayer cleanly restores Active state"), bResumed);
		const FSpaceConversationGroup* ResumedGrp = Director.FindGroup(CheerfulBarGroup);
		TestTrue(
			TEXT("Resumed group is Active with an active speaker"),
			ResumedGrp != nullptr && ResumedGrp->State == ESpaceConversationGroupState::Active);

		// Test automatic candidate clustering (paired seated plaza_bench + standing trio).
		TArray<FSpaceConversationCandidate> Candidates;
		Candidates.Add({ 301, FVector(0.0, 0.0, 0.0), true, 77, SpaceNpcSlotIds::FamilyPlazaBench(), ESpaceConversationMood::Cheerful });
		Candidates.Add({ 302, FVector(90.0, 0.0, 0.0), true, 77, SpaceNpcSlotIds::FamilyPlazaBench(), ESpaceConversationMood::Neutral });
		Candidates.Add({ 303, FVector(5000.0, 0.0, 0.0), false, INDEX_NONE, NAME_None, ESpaceConversationMood::Neutral });
		Candidates.Add({ 304, FVector(5140.0, 40.0, 0.0), false, INDEX_NONE, NAME_None, ESpaceConversationMood::Neutral });
		Candidates.Add({ 305, FVector(5070.0, -110.0, 0.0), false, INDEX_NONE, NAME_None, ESpaceConversationMood::Neutral });

		const int32 AutoFormed = Director.FormGroupsFromCandidates(Candidates, 450.0f, 888u);
		TestEqual(TEXT("FormGroupsFromCandidates formed 1 seated + 1 standing group"), AutoFormed, 2);
		TestNotNull(TEXT("Seated candidate 301 grouped"), Director.FindGroupForNpc(301));
		TestNotNull(TEXT("Standing candidate 305 grouped"), Director.FindGroupForNpc(305));
	}

	// -------------------------------------------------------------------------
	// 4. All 16 Locomotion, Prop-Carry, Seated & Combat Overlays + Monotonic Speeds
	// -------------------------------------------------------------------------
	{
		TestEqual(
			TEXT("ESpaceLocomotionOverlay defines exact 16 overlays"),
			static_cast<int32>(ESpaceLocomotionOverlay::Count),
			16);

		// Verify every single one of the 16 overlays has valid spec metadata.
		for (int32 OverlayIdx = 0; OverlayIdx < static_cast<int32>(ESpaceLocomotionOverlay::Count); ++OverlayIdx)
		{
			const ESpaceLocomotionOverlay Overlay = static_cast<ESpaceLocomotionOverlay>(OverlayIdx);
			const FSpaceLocomotionLayerSpec Spec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(Overlay);
			TestEqual(TEXT("GetLocomotionLayerSpec preserves enum value"), static_cast<uint8>(Spec.Overlay), static_cast<uint8>(Overlay));
			TestTrue(TEXT("MaxSpeedCmPerSec finite and >= 0"), FMath::IsFinite(Spec.MaxSpeedCmPerSec) && Spec.MaxSpeedCmPerSec >= 0.0f);
			TestTrue(
				TEXT("InertializationBlendSec within AAA target [0.15, 0.35] s"),
				Spec.InertializationBlendSec >= 0.15f && Spec.InertializationBlendSec <= 0.35f);
			TestFalse(TEXT("PoseSearchDatabaseTag is non-None"), Spec.PoseSearchDatabaseTag == NAME_None);
		}

		// Verify context-driven ResolveLocomotionOverlay reaches ALL 16 overlays cleanly.
		auto ResolveOverlay = [](const FSpaceLocomotionContext& Ctx)
		{
			return static_cast<uint8>(FSpaceNpcDailySchedule::ResolveLocomotionOverlay(Ctx));
		};

		FSpaceLocomotionContext Ctx;
		TestEqual(TEXT("Default -> RelaxedWalk"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::RelaxedWalk));

		Ctx = FSpaceLocomotionContext();
		Ctx.bHurrying = true;
		TestEqual(TEXT("Hurrying -> BriskWalk"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::BriskWalk));

		Ctx = FSpaceLocomotionContext();
		Ctx.bSprintingOrJogging = true;
		TestEqual(TEXT("Sprinting/Jogging -> Jog"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::Jog));

		Ctx = FSpaceLocomotionContext();
		Ctx.bCarryingCargoCrate = true;
		TestEqual(TEXT("Carrying crate -> CarryCargoCrateTwoHand"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::CarryCargoCrateTwoHand));

		Ctx = FSpaceLocomotionContext();
		Ctx.bHoldingDrink = true;
		TestEqual(TEXT("Holding drink -> HoldDrinkGlass"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::HoldDrinkGlass));

		Ctx = FSpaceLocomotionContext();
		Ctx.ArmedState = ESpaceNpcArmedState::RifleLowReady;
		TestEqual(TEXT("RifleLowReady -> ArmedPatrolRifleLow"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::ArmedPatrolRifleLow));

		Ctx = FSpaceLocomotionContext();
		Ctx.ArmedState = ESpaceNpcArmedState::RifleAiming;
		TestEqual(TEXT("RifleAiming -> ArmedAimRifle"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::ArmedAimRifle));

		Ctx = FSpaceLocomotionContext();
		Ctx.CoverState = ESpaceNpcCoverState::LowCover;
		TestEqual(TEXT("LowCover -> CombatCoverLow"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::CombatCoverLow));

		Ctx = FSpaceLocomotionContext();
		Ctx.CoverState = ESpaceNpcCoverState::HighCover;
		TestEqual(TEXT("HighCover -> CombatCoverHigh"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::CombatCoverHigh));

		Ctx = FSpaceLocomotionContext();
		Ctx.ArmedState = ESpaceNpcArmedState::HandToHand;
		TestEqual(TEXT("HandToHand -> HandToHandGuard"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::HandToHandGuard));

		Ctx = FSpaceLocomotionContext();
		Ctx.bInActiveSlot = true;
		Ctx.ActiveSlotKind = SpaceNpcSlotIds::SitPilotHelm();
		TestEqual(TEXT("sit_pilot_helm -> SeatedPilotPrimary"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::SeatedPilotPrimary));

		Ctx = FSpaceLocomotionContext();
		Ctx.bInActiveSlot = true;
		Ctx.ActiveSlotKind = SpaceNpcSlotIds::SitEngineeringChair();
		TestEqual(TEXT("sit_engineering_chair -> SeatedEngineeringSecondary"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::SeatedEngineeringSecondary));

		Ctx = FSpaceLocomotionContext();
		Ctx.bInActiveSlot = true;
		Ctx.ActiveSlotKind = SpaceNpcSlotIds::SitBarStoolHigh();
		TestEqual(TEXT("sit_bar_stool_high -> SeatedBarDrink"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::SeatedBarDrink));

		Ctx = FSpaceLocomotionContext();
		Ctx.bInActiveSlot = true;
		Ctx.ActiveSlotKind = SpaceNpcSlotIds::SitDinerBooth();
		TestEqual(TEXT("sit_diner_booth -> SeatedDinerEat"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::SeatedDinerEat));

		Ctx = FSpaceLocomotionContext();
		Ctx.bInActiveSlot = true;
		Ctx.ActiveSlotKind = SpaceNpcSlotIds::SitTransitBench();
		TestEqual(TEXT("sit_transit_bench -> SeatedTransitIdle"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::SeatedTransitIdle));

		Ctx = FSpaceLocomotionContext();
		Ctx.bInActiveSlot = true;
		Ctx.ActiveSlotKind = SpaceNpcSlotIds::StandButtonPress();
		TestEqual(TEXT("stand_button_press -> OperateWallPanel"), ResolveOverlay(Ctx), static_cast<uint8>(ESpaceLocomotionOverlay::OperateWallPanel));

		// Verify strict speed monotonicity across both civilian gait and combat/cover hierarchies!
		const float SpdSeated = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::SeatedTransitIdle).MaxSpeedCmPerSec;
		const float SpdWallPanel = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::OperateWallPanel).MaxSpeedCmPerSec;
		const float SpdCoverLow = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::CombatCoverLow).MaxSpeedCmPerSec;
		const float SpdCoverHigh = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::CombatCoverHigh).MaxSpeedCmPerSec;
		const float SpdCrate = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::CarryCargoCrateTwoHand).MaxSpeedCmPerSec;
		const float SpdDrink = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::HoldDrinkGlass).MaxSpeedCmPerSec;
		const float SpdAimRifle = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::ArmedAimRifle).MaxSpeedCmPerSec;
		const float SpdRelaxed = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::RelaxedWalk).MaxSpeedCmPerSec;
		const float SpdPatrolLow = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::ArmedPatrolRifleLow).MaxSpeedCmPerSec;
		const float SpdGuard = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::HandToHandGuard).MaxSpeedCmPerSec;
		const float SpdBrisk = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::BriskWalk).MaxSpeedCmPerSec;
		const float SpdJog = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::Jog).MaxSpeedCmPerSec;

		TestEqual(TEXT("Seated overlay speed == 0 cm/s"), SpdSeated, 0.0f);
		TestEqual(TEXT("OperateWallPanel overlay speed == 0 cm/s"), SpdWallPanel, 0.0f);
		TestTrue(
			TEXT("Civilian gait monotonic: 0 < CarryCrate < HoldDrink < RelaxedWalk < BriskWalk < Jog"),
			SpdSeated < SpdCrate && SpdCrate < SpdDrink && SpdDrink < SpdRelaxed && SpdRelaxed < SpdBrisk && SpdBrisk < SpdJog);
		TestTrue(
			TEXT("Combat stance monotonic: 0 < CoverLow < CoverHigh < AimRifle < PatrolRifleLow < HandToHand < Jog"),
			SpdSeated < SpdCoverLow && SpdCoverLow < SpdCoverHigh && SpdCoverHigh < SpdAimRifle
			&& SpdAimRifle < SpdPatrolLow && SpdPatrolLow < SpdGuard && SpdGuard < SpdJog);
	}

	// -------------------------------------------------------------------------
	// 5. 500-Civilian Performance Benchmark (< 1.0 ms per step)
	// -------------------------------------------------------------------------
	{
		constexpr int32 BenchNpcCount = 500;
		constexpr int32 BenchSteps = 20;
		const int32 RoleCount = static_cast<int32>(ESpaceNpcRole::Count);

		TArray<FSpaceNpcProfile> BenchPopulation;
		BenchPopulation.Reserve(BenchNpcCount);
		for (int32 Idx = 0; Idx < BenchNpcCount; ++Idx)
		{
			BenchPopulation.Add(FSpaceNpcDailySchedule::MakeProfile(20000 + Idx, static_cast<ESpaceNpcRole>(Idx % RoleCount)));
		}

		TArray<FSpaceNpcScheduleDecision> BenchDecisions;
		FSpaceConversationDirector BenchDirector;
		for (int32 GroupIdx = 0; GroupIdx < 40; ++GroupIdx)
		{
			const int32 BaseId = 20000 + GroupIdx * 3;
			const ESpaceConversationMood Mood = static_cast<ESpaceConversationMood>(GroupIdx % 4);
			const ESpaceConversationFormation Formation = (GroupIdx % 2 == 0)
				? ESpaceConversationFormation::Seated
				: ESpaceConversationFormation::Standing;
			const FName Anchor = (Formation == ESpaceConversationFormation::Seated)
				? SpaceNpcSlotIds::SitDinerBooth()
				: NAME_None;
			BenchDirector.CreateGroup({ BaseId, BaseId + 1, BaseId + 2 }, Formation, Anchor, Mood);
		}

		// Warmup step to pre-size PreferredSlotKinds / PreferredPropFamilies buffers.
		Schedule.StepPopulation(BenchPopulation, 12.0, BenchDecisions);
		BenchDirector.Tick(0.05f);

		const double StartSec = FPlatformTime::Seconds();
		for (int32 StepIdx = 0; StepIdx < BenchSteps; ++StepIdx)
		{
			const double StepHour = 8.0 + static_cast<double>(StepIdx) * 0.45;
			Schedule.StepPopulation(BenchPopulation, StepHour, BenchDecisions);
			BenchDirector.Tick(0.05f);
		}
		const double TotalMs = (FPlatformTime::Seconds() - StartSec) * 1000.0;
		const double AvgMsPerStep = TotalMs / static_cast<double>(BenchSteps);

		TestEqual(TEXT("500-civilian benchmark produced 500 schedule decisions"), BenchDecisions.Num(), BenchNpcCount);
		TestTrue(
			FString::Printf(TEXT("500 civilians + 40 conversation groups stepped in < 1.0 ms/step (actual=%.4f ms/step)"), AvgMsPerStep),
			AvgMsPerStep < 1.0);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceNpcSocialAndReactionsTest, "SpaceGame.NPC.SocialAndReactions",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceNpcSocialAndReactionsTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// -------------------------------------------------------------------------
	// 1. Passing Pedestrian Social Micro-Encounters (Duration, Cooldown, Cap, CivilianSocial DB)
	// -------------------------------------------------------------------------
	{
		FSpaceCivilianMicroBehaviorDirector Dir;
		Dir.SetMaxActiveEncounterPairs(3);

		auto MakeWalker = [](int32 Id, const FVector& LocCm, ESpaceConversationMood Mood, ESpaceNpcActivity Act = ESpaceNpcActivity::Commute)
		{
			FSpacePedestrianEncounterCandidate C;
			C.NpcId = Id;
			C.WorldLocationCm = LocCm;
			C.EyeWorldCm = LocCm + FVector(0.0, 0.0, 155.0);
			C.ForwardWorld = FVector::ForwardVector;
			C.PlanetUpWorld = FVector::UpVector;
			C.Activity = Act;
			C.Mood = Mood;
			C.bIsWalking = true;
			return C;
		};

		// Incompatible moods (Angry / Defensive) and busy duties (CarryCargo / Patrol) must NOT pair.
		const FSpacePedestrianEncounterCandidate WalkA = MakeWalker(101, FVector(0.0, 0.0, 0.0), ESpaceConversationMood::Cheerful);
		const FSpacePedestrianEncounterCandidate WalkB = MakeWalker(102, FVector(150.0, 0.0, 0.0), ESpaceConversationMood::Neutral);
		const FSpacePedestrianEncounterCandidate WalkAngry = MakeWalker(103, FVector(100.0, 0.0, 0.0), ESpaceConversationMood::Angry);
		const FSpacePedestrianEncounterCandidate WalkCargo = MakeWalker(104, FVector(100.0, 0.0, 0.0), ESpaceConversationMood::Neutral, ESpaceNpcActivity::CarryCargo);
		const FSpacePedestrianEncounterCandidate WalkFar = MakeWalker(105, FVector(400.0, 0.0, 0.0), ESpaceConversationMood::Cheerful);

		TestEqual(TEXT("Reject Angry pedestrian micro-encounter"), Dir.TryStartSocialMicroEncounter(WalkA, WalkAngry, 10.0, 11u), INDEX_NONE);
		TestEqual(TEXT("Reject CarryCargo pedestrian micro-encounter"), Dir.TryStartSocialMicroEncounter(WalkA, WalkCargo, 10.0, 12u), INDEX_NONE);
		TestEqual(TEXT("Reject out-of-range (> 240 cm) pedestrian micro-encounter"), Dir.TryStartSocialMicroEncounter(WalkA, WalkFar, 10.0, 13u), INDEX_NONE);

		// Compatible Cheerful + Neutral passing walkers pair cleanly.
		const int32 EncId = Dir.TryStartSocialMicroEncounter(WalkA, WalkB, 10.0, 77u);
		TestTrue(TEXT("Compatible Cheerful+Neutral pedestrians started micro-encounter"), EncId != INDEX_NONE);
		TestEqual(TEXT("ActiveMicroEncounterCount == 1"), Dir.ActiveMicroEncounterCount(), 1);

		FSpaceSocialMicroEncounterView ViewA;
		FSpaceSocialMicroEncounterView ViewB;
		TestTrue(TEXT("QueryMicroEncounterForNpc(101) active"), Dir.QueryMicroEncounterForNpc(101, ViewA));
		TestTrue(TEXT("QueryMicroEncounterForNpc(102) active"), Dir.QueryMicroEncounterForNpc(102, ViewB));
		TestTrue(
			FString::Printf(TEXT("Encounter duration strictly in [2.5, 5.5] s (actual=%.2f)"), ViewA.DurationSec),
			ViewA.DurationSec >= FSpaceCivilianMicroBehaviorDirector::MinMicroEncounterDurationSec
			&& ViewA.DurationSec <= FSpaceCivilianMicroBehaviorDirector::MaxMicroEncounterDurationSec);
		TestEqual(TEXT("Micro-encounter routes through CivilianSocial PoseSearch DB tag"), ViewA.PoseSearchDatabaseTag, FSpaceCivilianMicroBehaviorDirector::CivilianSocialDatabaseTag());
		TestEqual(TEXT("Micro-encounter routes through PSD_Seated_CivilianSocial asset path"), ViewA.PoseSearchDatabasePath, FSpaceCivilianMicroBehaviorDirector::CivilianSocialDatabasePath());
		TestTrue(TEXT("Paired pedestrians orient directly toward each other"), FVector::DotProduct(ViewA.FacingTowardPartnerWorld, ViewB.FacingTowardPartnerWorld) < -0.95);
		TestTrue(TEXT("Eye-contact LookAt targets partner eye location"), FVector::Dist(ViewA.LookAtPartnerEyeWorldCm, WalkB.EyeWorldCm) < 1.0);
		TestTrue(TEXT("Exactly one speaker at encounter start"), ViewA.bIsSpeaking != ViewB.bIsSpeaking);

		// Step past halfway: speaker cleanly alternates so both pedestrians take a turn.
		const bool bInitialSpeakerA = ViewA.bIsSpeaking;
		const float HalfDuration = ViewA.DurationSec * 0.55f;
		Dir.Tick(HalfDuration, 10.0 + static_cast<double>(HalfDuration));
		TestTrue(TEXT("Micro-encounter still active past midpoint"), Dir.QueryMicroEncounterForNpc(101, ViewA));
		TestTrue(TEXT("Micro-encounter partner still active past midpoint"), Dir.QueryMicroEncounterForNpc(102, ViewB));
		TestTrue(TEXT("Active speaker alternated cleanly mid-encounter"), ViewA.bIsSpeaking != ViewB.bIsSpeaking && ViewA.bIsSpeaking != bInitialSpeakerA);

		// Step past end of encounter: cleanly ends and puts both NPCs on >= 18 s cooldown.
		const double ExpiryTimeSec = 10.0 + static_cast<double>(ViewA.DurationSec) + 0.25;
		Dir.Tick(ViewA.DurationSec, ExpiryTimeSec);
		TestEqual(TEXT("Encounter cleanly expired to 0 active pairs"), Dir.ActiveMicroEncounterCount(), 0);
		TestFalse(TEXT("NPC 101 resumes walking after expiry"), Dir.QueryMicroEncounterForNpc(101, ViewA));
		TestTrue(TEXT("NPC 101 on >= 18 s cooldown after encounter"), Dir.IsNpcOnEncounterCooldown(101, ExpiryTimeSec + 0.5));
		TestTrue(TEXT("NPC 102 still on cooldown at +17.5 s"), Dir.IsNpcOnEncounterCooldown(102, ExpiryTimeSec + 17.5));
		TestTrue(
			TEXT("Cooldown remaining at expiry >= 18.0 s"),
			Dir.GetNpcEncounterCooldownRemainingSec(101, ExpiryTimeSec) >= FSpaceCivilianMicroBehaviorDirector::MicroEncounterCooldownSec - 0.01f);
		TestEqual(
			TEXT("Immediate re-pair rejected while on cooldown"),
			Dir.TryStartSocialMicroEncounter(WalkA, WalkB, ExpiryTimeSec + 5.0, 99u),
			INDEX_NONE);
		TestTrue(
			TEXT("Re-pair succeeds cleanly after >= 18 s cooldown elapses"),
			Dir.TryStartSocialMicroEncounter(WalkA, WalkB, ExpiryTimeSec + 18.5, 100u) != INDEX_NONE);

		// Hard active pair cap prevents sidewalk clogging across dense crowds (12 walkers -> cap 3 pairs).
		Dir.Reset();
		Dir.SetMaxActiveEncounterPairs(3);
		TArray<FSpacePedestrianEncounterCandidate> DenseSidewalk;
		for (int32 PairIdx = 0; PairIdx < 6; ++PairIdx)
		{
			const double BaseX = static_cast<double>(PairIdx) * 600.0;
			DenseSidewalk.Add(MakeWalker(200 + PairIdx * 2, FVector(BaseX, 0.0, 0.0), ESpaceConversationMood::Cheerful));
			DenseSidewalk.Add(MakeWalker(201 + PairIdx * 2, FVector(BaseX + 120.0, 0.0, 0.0), ESpaceConversationMood::Neutral));
		}
		const int32 StartedPairs = Dir.EvaluatePassingPedestrians(DenseSidewalk, 50.0, 42u);
		TestEqual(TEXT("Hard active pair cap strictly limits simultaneous pairs to 3"), StartedPairs, 3);
		TestEqual(TEXT("ActiveMicroEncounterCount respects cap == 3"), Dir.ActiveMicroEncounterCount(), 3);
	}

	// -------------------------------------------------------------------------
	// 2. Player-Proximity Gaze Tracking (<= 4.5 m, dot > 0.25) & Counter Greeting Pulse
	// -------------------------------------------------------------------------
	{
		FSpaceCivilianMicroBehaviorDirector Dir;

		FSpacePlayerAwarenessInput VendorIn;
		VendorIn.NpcId = 301;
		VendorIn.AwarenessRole = ESpaceCivilianAwarenessRole::Shopkeeper;
		VendorIn.NpcLocationCm = FVector(0.0, 0.0, 0.0);
		VendorIn.NpcForwardWorld = FVector::ForwardVector;
		VendorIn.PlanetUpWorld = FVector::UpVector;
		VendorIn.bPlayerPresent = true;
		VendorIn.bAtVendorOrBarCounter = true;
		VendorIn.BaselineMood = ESpaceConversationMood::Neutral;

		// Case A: Beyond 4.5 m (470 cm) -> no gaze tracking, no greeting.
		VendorIn.PlayerLocationCm = FVector(470.0, 0.0, 0.0);
		VendorIn.PlayerEyeWorldCm = FVector(470.0, 0.0, 165.0);
		FSpacePlayerAwarenessResult ResFar = Dir.EvaluatePlayerAwareness(VendorIn, 100.0);
		TestFalse(TEXT("Player > 4.5 m does not trigger gaze tracking"), ResFar.bTrackPlayerGaze);
		TestFalse(TEXT("Player > 4.5 m does not trigger greeting"), ResFar.bGreetingPulseActive);

		// Case B: Within 4.5 m (200 cm) but BEHIND vendor (dot = -1.0 <= 0.25) -> no gaze tracking.
		VendorIn.PlayerLocationCm = FVector(-200.0, 0.0, 0.0);
		VendorIn.PlayerEyeWorldCm = FVector(-200.0, 0.0, 165.0);
		FSpacePlayerAwarenessResult ResBehind = Dir.EvaluatePlayerAwareness(VendorIn, 100.5);
		TestFalse(TEXT("Player behind NPC (dot <= 0.25) does not trigger gaze tracking"), ResBehind.bTrackPlayerGaze);
		TestFalse(TEXT("Player behind NPC does not trigger counter greeting"), ResBehind.bGreetingPulseActive);

		// Case C: Within 4.5 m (400 cm) in forward cone (dot > 0.25) but outside counter approach (320 cm) -> tracks gaze only.
		VendorIn.PlayerLocationCm = FVector(380.0, 120.0, 0.0);
		VendorIn.PlayerEyeWorldCm = FVector(380.0, 120.0, 165.0);
		FSpacePlayerAwarenessResult ResMid = Dir.EvaluatePlayerAwareness(VendorIn, 101.0);
		TestTrue(TEXT("Vendor subtly tracks player gaze at ~4.0 m inside forward cone"), ResMid.bTrackPlayerGaze);
		TestTrue(TEXT("ForwardDot > 0.25"), ResMid.ForwardDot > FSpaceCivilianMicroBehaviorDirector::PlayerGazeMinForwardDot);
		TestFalse(TEXT("Counter greeting waits until player steps up to counter (<= 3.2 m)"), ResMid.bGreetingPulseActive);

		// Case D: Player steps up to counter (220 cm, dot > 0.25) -> polite nod & Cheerful greeting pulse fires!
		VendorIn.PlayerLocationCm = FVector(220.0, 30.0, 0.0);
		VendorIn.PlayerEyeWorldCm = FVector(220.0, 30.0, 165.0);
		FSpacePlayerAwarenessResult ResGreet = Dir.EvaluatePlayerAwareness(VendorIn, 102.0);
		TestTrue(TEXT("Counter approach triggers gaze tracking"), ResGreet.bTrackPlayerGaze);
		TestTrue(TEXT("Counter approach fires bGreetingJustTriggered"), ResGreet.bGreetingJustTriggered);
		TestTrue(TEXT("Counter approach activates bGreetingPulseActive"), ResGreet.bGreetingPulseActive);
		TestEqual(TEXT("Greeting gesture is polite NodAgree"), static_cast<uint8>(ResGreet.GreetingGesture), static_cast<uint8>(ESpaceConversationGesture::NodAgree));
		TestTrue(TEXT("Greeting pulse drives warm HeadNod >= 0.70 and silent JawTalk == 0"), ResGreet.FacialWeights.HeadNod >= 0.70f && ResGreet.FacialWeights.JawTalk == 0.0f);

		// Case E: After greeting expires (2.4 s), cooldown blocks immediate re-trigger until cooldown finishes.
		FSpacePlayerAwarenessResult ResCooling = Dir.EvaluatePlayerAwareness(VendorIn, 106.0);
		TestTrue(TEXT("Vendor still tracks gaze while greeting is on cooldown"), ResCooling.bTrackPlayerGaze);
		TestFalse(TEXT("Greeting pulse ended cleanly after duration"), ResCooling.bGreetingPulseActive);
		TestFalse(TEXT("Greeting does not re-trigger during cooldown"), ResCooling.bGreetingJustTriggered);

		// Case F: Bench-sitter tracks gaze within 4.5 m without triggering vendor counter greeting.
		FSpacePlayerAwarenessInput SitterIn = VendorIn;
		SitterIn.NpcId = 302;
		SitterIn.AwarenessRole = ESpaceCivilianAwarenessRole::BenchSitter;
		SitterIn.bAtVendorOrBarCounter = false;
		FSpacePlayerAwarenessResult ResSitter = Dir.EvaluatePlayerAwareness(SitterIn, 102.0);
		TestTrue(TEXT("Bench-sitter tracks player gaze within 4.5 m forward cone"), ResSitter.bTrackPlayerGaze);
		TestFalse(TEXT("Bench-sitter does not fire vendor counter greeting"), ResSitter.bGreetingPulseActive);
	}

	// -------------------------------------------------------------------------
	// 3. Dynamic Gunfire (<= 22 m) & Starship Thruster-Wash (<= 16 m) Reactions + 12-20 s Calm Recovery
	// -------------------------------------------------------------------------
	{
		FSpaceCivilianMicroBehaviorDirector::ResetGlobalDirector();
		FSpaceCivilianMicroBehaviorDirector& GlobalDir = FSpaceCivilianMicroBehaviorDirector::GetGlobalDirector();

		// Start an active sidewalk micro-encounter right near the gunfire origin to prove hazards break casual chat!
		FSpacePedestrianEncounterCandidate TalkA;
		TalkA.NpcId = 401;
		TalkA.WorldLocationCm = FVector(600.0, 0.0, 0.0);
		TalkA.bIsWalking = true;
		TalkA.Mood = ESpaceConversationMood::Cheerful;

		FSpacePedestrianEncounterCandidate TalkB = TalkA;
		TalkB.NpcId = 402;
		TalkB.WorldLocationCm = FVector(720.0, 0.0, 0.0);

		TestTrue(TEXT("Seeded pre-gunfire micro-encounter"), GlobalDir.TryStartSocialMicroEncounter(TalkA, TalkB, 200.0, 55u) != INDEX_NONE);
		TestEqual(TEXT("Pre-gunfire encounter active == 1"), GlobalDir.ActiveMicroEncounterCount(), 1);

		// Fire lightweight global world-event hook: gunfire at origin (22 m radius).
		const uint64 GunPulseId = NotifyCivilianHazardPulse(FVector::ZeroVector, 2200.0f, /*bIsGunfire=*/true);
		TestTrue(TEXT("Global NotifyCivilianHazardPulse returned valid PulseId"), GunPulseId > 0ull);

		// 401 (6 m, no cover): Fearful + SprintScatter (JogSprint) or DuckCover; breaks micro-encounter & Smart-Object slot!
		FSpaceCivilianHazardReactionState ReactClose;
		const bool bCloseActive = GlobalDir.EvaluateCivilianHazardReaction(401, FVector(600.0, 0.0, 0.0), FVector::UpVector, /*bHasNearbyCover=*/false, 200.1, 0.1f, ReactClose);
		TestTrue(TEXT("Gunfire @ 6 m triggers active reaction"), bCloseActive && ReactClose.bActive);
		TestEqual(TEXT("Gunfire @ 6 m shifts mood to Fearful"), static_cast<uint8>(ReactClose.ReactionMood), static_cast<uint8>(ESpaceCivilianReactionMood::Fearful));
		TestTrue(TEXT("Gunfire breaks casual Smart-Object / bench slots"), ReactClose.bBreakCasualSmartSlot);
		TestEqual(TEXT("Gunfire immediately disbanded nearby micro-encounter"), GlobalDir.ActiveMicroEncounterCount(), 0);
		TestTrue(
			TEXT("Gunfire @ 6 m uses JogSprint or DuckCover"),
			ReactClose.PoseSearchDatabaseTag == FSpaceCivilianMicroBehaviorDirector::JogSprintDatabaseTag()
			|| ReactClose.PoseSearchDatabaseTag == FSpaceCivilianMicroBehaviorDirector::CombatCoverLowDatabaseTag());
		TestTrue(
			FString::Printf(TEXT("Recovery duration strictly in [12, 20] s (actual=%.2f)"), ReactClose.RecoveryDurationSec),
			ReactClose.RecoveryDurationSec >= FSpaceCivilianMicroBehaviorDirector::MinHazardRecoveryCalmSec
			&& ReactClose.RecoveryDurationSec <= FSpaceCivilianMicroBehaviorDirector::MaxHazardRecoveryCalmSec);

		// 403 (6 m, WITH nearby cover): ducks into CombatCoverLow!
		FSpaceCivilianHazardReactionState ReactCover;
		TestTrue(
			TEXT("Gunfire @ 6 m with nearby cover activates DuckCover"),
			GlobalDir.EvaluateCivilianHazardReaction(403, FVector(600.0, 100.0, 0.0), FVector::UpVector, /*bHasNearbyCover=*/true, 200.1, 0.1f, ReactCover));
		TestEqual(TEXT("Nearby cover selects DuckCover action"), static_cast<uint8>(ReactCover.Action), static_cast<uint8>(ESpaceCivilianHazardAction::DuckCover));
		TestTrue(TEXT("DuckCover sets bShouldCrouchDuck"), ReactCover.bShouldCrouchDuck);

		// 404 (19 m gunfire): Alert + BriskScatter routed through WalkBrisk Motion Matching DB away from origin!
		FSpaceCivilianHazardReactionState ReactOuter;
		TestTrue(
			TEXT("Gunfire @ 19 m (<= 22 m) triggers outer Alert reaction"),
			GlobalDir.EvaluateCivilianHazardReaction(404, FVector(1900.0, 0.0, 0.0), FVector::UpVector, false, 200.1, 0.1f, ReactOuter));
		TestEqual(TEXT("Gunfire @ 19 m shifts mood to Alert"), static_cast<uint8>(ReactOuter.ReactionMood), static_cast<uint8>(ESpaceCivilianReactionMood::Alert));
		TestEqual(TEXT("Gunfire @ 19 m uses BriskScatter"), static_cast<uint8>(ReactOuter.Action), static_cast<uint8>(ESpaceCivilianHazardAction::BriskScatter));
		TestEqual(TEXT("BriskScatter routes through PSD_Unarmed_WalkBrisk DB"), ReactOuter.PoseSearchDatabaseTag, FSpaceCivilianMicroBehaviorDirector::WalkBriskDatabaseTag());
		TestTrue(TEXT("Scatter target moves strictly farther from gunfire origin"), ReactOuter.SuggestedScatterTargetWorldCm.Size() > 1900.0);

		// 405 (24 m gunfire > 22 m): remains completely Calm!
		FSpaceCivilianHazardReactionState ReactFarGun;
		TestFalse(
			TEXT("Civilian @ 24 m (> 22 m gunfire radius) stays Calm"),
			GlobalDir.EvaluateCivilianHazardReaction(405, FVector(2400.0, 0.0, 0.0), FVector::UpVector, false, 200.1, 0.1f, ReactFarGun));
		TestEqual(TEXT("Out-of-range civilian remains Calm"), static_cast<uint8>(ReactFarGun.ReactionMood), static_cast<uint8>(ESpaceCivilianReactionMood::Calm));

		// Calm recovery after 12-20 s: step 11 s (still reacting), then step past RecoveryDurationSec (recovers to Calm).
		FSpaceCivilianHazardReactionState ReactMidCalm;
		TestTrue(
			TEXT("Civilian still reacting at 11.0 s calm (< 12 s min recovery)"),
			GlobalDir.EvaluateCivilianHazardReaction(404, FVector(3200.0, 0.0, 0.0), FVector::UpVector, false, 211.1, 11.0f, ReactMidCalm));
		FSpaceCivilianHazardReactionState ReactRecovered;
		const bool bStillActiveAfterCalm = GlobalDir.EvaluateCivilianHazardReaction(404, FVector(3200.0, 0.0, 0.0), FVector::UpVector, false, 222.0, 11.0f, ReactRecovered);
		TestFalse(TEXT("Civilian organically recovers after 12-20 s calm"), bStillActiveAfterCalm);
		TestTrue(TEXT("Recovery flags bJustRecovered == true"), ReactRecovered.bJustRecovered);
		TestEqual(TEXT("Recovered mood returns to Calm"), static_cast<uint8>(ReactRecovered.ReactionMood), static_cast<uint8>(ESpaceCivilianReactionMood::Calm));

		// Starship Landing Thruster Wash (<= 16 m): inner plume scatters with JogSprint, outer with WalkBrisk, > 16 m stays Calm.
		FSpaceCivilianMicroBehaviorDirector ShipDir;
		ShipDir.NotifyHazardPulse(FVector(5000.0, 0.0, 0.0), 1600.0f, /*bInIsGunfire=*/false, 300.0);

		FSpaceCivilianHazardReactionState WashInner;
		TestTrue(
			TEXT("Starship thruster wash @ 6 m triggers Fearful SprintScatter"),
			ShipDir.EvaluateCivilianHazardReaction(501, FVector(5600.0, 0.0, 0.0), FVector::UpVector, false, 300.1, 0.1f, WashInner));
		TestEqual(TEXT("Inner thruster wash mood is Fearful"), static_cast<uint8>(WashInner.ReactionMood), static_cast<uint8>(ESpaceCivilianReactionMood::Fearful));
		TestEqual(TEXT("Inner thruster wash routes through PSD_Unarmed_JogSprint"), WashInner.PoseSearchDatabaseTag, FSpaceCivilianMicroBehaviorDirector::JogSprintDatabaseTag());

		FSpaceCivilianHazardReactionState WashOuter;
		TestTrue(
			TEXT("Starship thruster wash @ 13 m (<= 16 m) triggers Alert BriskScatter"),
			ShipDir.EvaluateCivilianHazardReaction(502, FVector(6300.0, 0.0, 0.0), FVector::UpVector, false, 300.1, 0.1f, WashOuter));
		TestEqual(TEXT("Outer thruster wash mood is Alert"), static_cast<uint8>(WashOuter.ReactionMood), static_cast<uint8>(ESpaceCivilianReactionMood::Alert));
		TestEqual(TEXT("Outer thruster wash routes through PSD_Unarmed_WalkBrisk"), WashOuter.PoseSearchDatabaseTag, FSpaceCivilianMicroBehaviorDirector::WalkBriskDatabaseTag());

		FSpaceCivilianHazardReactionState WashBeyond;
		TestFalse(
			TEXT("Civilian @ 18 m (> 16 m ship wash radius) stays Calm"),
			ShipDir.EvaluateCivilianHazardReaction(503, FVector(6800.0, 0.0, 0.0), FVector::UpVector, false, 300.1, 0.1f, WashBeyond));

		FSpaceCivilianMicroBehaviorDirector::ResetGlobalDirector();
	}

	// -------------------------------------------------------------------------
	// 4. Standing Idle Micro-Fidget Variety (Deterministic Salted Timers, Zero Lockstep)
	// -------------------------------------------------------------------------
	{
		const FVector NpcPos(1000.0, 2000.0, 0.0);
		const FVector NpcFwd = FVector::ForwardVector;
		const FVector NpcUp = FVector::UpVector;

		// Deterministic repeatability check.
		const FSpaceIdleMicroFidgetState FirstEval = FSpaceCivilianMicroBehaviorDirector::EvaluateIdleMicroFidget(
			701, 42.5, true, NpcPos, NpcFwd, NpcUp, ESpaceConversationMood::Neutral);
		const FSpaceIdleMicroFidgetState RepeatEval = FSpaceCivilianMicroBehaviorDirector::EvaluateIdleMicroFidget(
			701, 42.5, true, NpcPos, NpcFwd, NpcUp, ESpaceConversationMood::Neutral);
		TestEqual(TEXT("Idle micro-fidget deterministic across repeat calls"), static_cast<uint8>(FirstEval.Fidget), static_cast<uint8>(RepeatEval.Fidget));
		TestTrue(
			TEXT("Idle fidget cycle duration strictly within [4.5, 8.5] s"),
			FirstEval.CycleDurationSec >= FSpaceCivilianMicroBehaviorDirector::MinIdleFidgetDurationSec
			&& FirstEval.CycleDurationSec <= FSpaceCivilianMicroBehaviorDirector::MaxIdleFidgetDurationSec);

		// Counter/rail NPC exercises ALL 4 idle micro-fidgets cleanly across 4 cycles!
		TSet<uint8> ObservedCounterFidgets;
		bool bSawDatapadGesture = false;
		bool bSawSkyUpwardLook = false;
		bool bSawRelaxedCounterOpenPosture = false;
		for (int32 StepIdx = 0; StepIdx < 4; ++StepIdx)
		{
			const double SampleTime = static_cast<double>(StepIdx) * static_cast<double>(FirstEval.CycleDurationSec) + 0.5;
			const FSpaceIdleMicroFidgetState St = FSpaceCivilianMicroBehaviorDirector::EvaluateIdleMicroFidget(
				701, SampleTime, /*bInAtCounterOrRail=*/true, NpcPos, NpcFwd, NpcUp, ESpaceConversationMood::Neutral);
			ObservedCounterFidgets.Add(static_cast<uint8>(St.Fidget));
			if (St.Fidget == ESpaceIdleMicroFidget::CheckDatapadWrist && St.Gesture == ESpaceConversationGesture::CheckDatapad && St.HeadPitchOffsetRad < 0.0f)
			{
				bSawDatapadGesture = true;
			}
			if (St.Fidget == ESpaceIdleMicroFidget::GlanceSkyShips && St.HeadPitchOffsetRad > 0.0f && St.LookAtWorldCm.Z > 250.0)
			{
				bSawSkyUpwardLook = true;
			}
			if (St.Fidget == ESpaceIdleMicroFidget::RelaxedCounterLean && St.FacialWeights.PostureOpenness >= 0.70f)
			{
				bSawRelaxedCounterOpenPosture = true;
			}
		}
		TestEqual(TEXT("Counter NPC rotates through all 4 distinct idle micro-fidgets"), ObservedCounterFidgets.Num(), 4);
		TestTrue(TEXT("CheckDatapadWrist routes CheckDatapad gesture + downward wrist pitch"), bSawDatapadGesture);
		TestTrue(TEXT("GlanceSkyShips looks upward toward sky/passing ships"), bSawSkyUpwardLook);
		TestTrue(TEXT("RelaxedCounterLean produces open relaxed posture >= 0.70"), bSawRelaxedCounterOpenPosture);

		// Open-plaza standing NPC rotates across all 3 non-counter fidgets (never leans on thin air).
		TSet<uint8> ObservedPlazaFidgets;
		for (int32 StepIdx = 0; StepIdx < 3; ++StepIdx)
		{
			const double SampleTime = static_cast<double>(StepIdx) * static_cast<double>(FirstEval.CycleDurationSec) + 0.5;
			const FSpaceIdleMicroFidgetState St = FSpaceCivilianMicroBehaviorDirector::EvaluateIdleMicroFidget(
				701, SampleTime, /*bInAtCounterOrRail=*/false, NpcPos, NpcFwd, NpcUp, ESpaceConversationMood::Neutral);
			ObservedPlazaFidgets.Add(static_cast<uint8>(St.Fidget));
		}
		TestEqual(TEXT("Open-plaza NPC rotates cleanly across 3 open-ground micro-fidgets"), ObservedPlazaFidgets.Num(), 3);
		TestFalse(TEXT("Open-plaza NPC does not lean on empty air"), ObservedPlazaFidgets.Contains(static_cast<uint8>(ESpaceIdleMicroFidget::RelaxedCounterLean)));

		// Per-NPC salted timers desynchronize a crowd of 16 standing NPCs at the exact same timestamp.
		TSet<uint8> SimultaneousFidgets;
		for (int32 CrowdIdx = 0; CrowdIdx < 16; ++CrowdIdx)
		{
			const FSpaceIdleMicroFidgetState St = FSpaceCivilianMicroBehaviorDirector::EvaluateIdleMicroFidget(
				800 + CrowdIdx, 12.0, true, NpcPos, NpcFwd, NpcUp, ESpaceConversationMood::Neutral);
			SimultaneousFidgets.Add(static_cast<uint8>(St.Fidget));
		}
		TestTrue(
			FString::Printf(TEXT("16 standing NPCs display >= 3 simultaneous micro-fidgets (actual=%d)"), SimultaneousFidgets.Num()),
			SimultaneousFidgets.Num() >= 3);
	}

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
