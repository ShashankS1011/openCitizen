// Automation tests for standalone SpaceNpcLivingDirector:
//   1. 24-hour Time-of-Day Schedule Blocks (Morning/Midday/Evening/Night), per-NPC jitter,
//      ergonomic eye-height compliance, and full 15-slot_kind / 24-family registry coverage.
//   2. Synchronized 2-NPC Social Conversations within [1.3 m, 2.4 m], exact tangent facing yaw,
//      ergonomic eye-gaze targets, Talking->Listening->Nodding->Gesturing turn-taking, RigLogic
//      mood/gesture bridge output, and Vendor-Customer counter loops.
//   3. Unified V7 Ship Crew Deck Rosters (halcyon_v7, wyvern_v7, bastion_v7) across docked/in-flight/
//      combat modes with strict zero double-booking and player-at-helm yield.
//   4. Dynamic Gunfire/Threat Civilian Reactions (Calm -> Startled -> DuckAndCower -> FleeToSafeZone -> Calm)
//      with social interruption, cover/safe-zone selection, and calm-down cooldown recovery.
#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "Misc/Paths.h"
#include "SpaceAnimInstance.h"
#include "SpaceNpcLivingDirector.h"

namespace
{
	FSpaceLivingNpcRuntimePose MakeLivingPose(
		const FVector& InLocationCm,
		FName InSlotKind = NAME_None,
		bool bInSeated = false,
		bool bInIdleOrSocial = true,
		bool bInAtVendorCounter = false,
		const FVector& InPlanetUp = FVector::UpVector)
	{
		FSpaceLivingNpcRuntimePose Pose;
		Pose.WorldLocationCm = InLocationCm;
		Pose.ForwardWorld = FVector::ForwardVector;
		Pose.PlanetUpWorld = InPlanetUp.GetSafeNormal(1e-4f, FVector::UpVector);
		Pose.CurrentSlotKind = InSlotKind;
		Pose.bIsSeated = bInSeated;
		Pose.bIsIdleOrSocializing = bInIdleOrSocial;
		Pose.bAtVendorCounter = bInAtVendorCounter;
		return Pose;
	}
}

// =============================================================================
// Test 1: 24-Hour Time-of-Day Schedule Blocks, Per-NPC Jitter & Ergonomic Standards
// =============================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceNpcLivingDirectorScheduleTest,
	"SpaceGame.NPC.LivingDirector.DailySchedules",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FSpaceNpcLivingDirectorScheduleTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	FSpaceNpcLivingDirector Director;

	// Verify canonical ergonomic eye heights against ergonomic_standards.json
	TestTrue(TEXT("Standing eye height == 1.66 m"),
		FMath::IsNearlyEqual(SpaceErgonomicStandards::ResolveEyeHeightM(NAME_None, false), 1.66f, 0.001f));
	TestTrue(TEXT("Seated diner booth eye height == 1.32 m (0.48 + 0.84)"),
		FMath::IsNearlyEqual(SpaceErgonomicStandards::ResolveEyeHeightM(SpaceNpcSlotIds::SitDinerBooth(), false), 1.32f, 0.001f));
	TestTrue(TEXT("Seated pilot helm eye height == 1.32 m"),
		FMath::IsNearlyEqual(SpaceErgonomicStandards::ResolveEyeHeightM(SpaceNpcSlotIds::SitPilotHelm(), false), 1.32f, 0.001f));
	TestTrue(TEXT("Seated bar stool eye height == 1.60 m (0.76 + 0.84)"),
		FMath::IsNearlyEqual(SpaceErgonomicStandards::ResolveEyeHeightM(SpaceNpcSlotIds::SitBarStoolHigh(), false), 1.60f, 0.001f));
	TestTrue(TEXT("Kharis floor cushion eye height == 1.02 m (0.18 + 0.84)"),
		FMath::IsNearlyEqual(SpaceErgonomicStandards::ResolveEyeHeightM(SpaceNpcSlotIds::SitFloorCushion(), false), 1.02f, 0.001f));
	TestTrue(TEXT("Bunk sleep pillow eye height == 0.62 m"),
		FMath::IsNearlyEqual(SpaceErgonomicStandards::ResolveEyeHeightM(SpaceNpcSlotIds::LieBunkSleep(), false), 0.62f, 0.001f));
	TestTrue(TEXT("Turret gunner eye height == 1.34 m"),
		FMath::IsNearlyEqual(SpaceErgonomicStandards::ResolveEyeHeightM(SpaceErgonomicStandards::SitTurretGunnerSlotKind(), false), 1.34f, 0.001f));
	TestTrue(TEXT("Crouching cover eye height == 1.08 m"),
		FMath::IsNearlyEqual(SpaceErgonomicStandards::ResolveEyeHeightM(SpaceNpcSlotIds::StandConsoleOperate(), true), 1.08f, 0.001f));

	// Verify smooth 24h progression across all 4 blocks for a civilian with zeroed jitter
	FSpaceNpcDailyScheduleProfile RefProfile = FSpaceNpcLivingDirector::MakeDailyScheduleProfile(
		101,
		ESpaceNpcRole::CorporateAnalyst,
		ESpaceLivingDutyRole::Civilian);
	RefProfile.SolarJitterHours = 0.0f;

	const FSpaceNpcScheduleBlockEval MorningEval = Director.EvaluateScheduleBlock(RefProfile, 7.25);
	const FSpaceNpcScheduleBlockEval MiddayEval = Director.EvaluateScheduleBlock(RefProfile, 13.0);
	const FSpaceNpcScheduleBlockEval EveningEval = Director.EvaluateScheduleBlock(RefProfile, 19.5);
	const FSpaceNpcScheduleBlockEval NightLateEval = Director.EvaluateScheduleBlock(RefProfile, 23.5);
	const FSpaceNpcScheduleBlockEval NightEarlyEval = Director.EvaluateScheduleBlock(RefProfile, 2.5);

	TestEqual(TEXT("07:15 -> MorningCommuteCafe"),
		static_cast<uint8>(MorningEval.ActivePhase),
		static_cast<uint8>(ESpaceDailySchedulePhase::MorningCommuteCafe));
	TestEqual(TEXT("13:00 -> MiddayWorkShift"),
		static_cast<uint8>(MiddayEval.ActivePhase),
		static_cast<uint8>(ESpaceDailySchedulePhase::MiddayWorkShift));
	TestEqual(TEXT("19:30 -> EveningSocialDiner"),
		static_cast<uint8>(EveningEval.ActivePhase),
		static_cast<uint8>(ESpaceDailySchedulePhase::EveningSocialDiner));
	TestEqual(TEXT("23:30 -> NightRestBunk"),
		static_cast<uint8>(NightLateEval.ActivePhase),
		static_cast<uint8>(ESpaceDailySchedulePhase::NightRestBunk));
	TestEqual(TEXT("02:30 -> NightRestBunk across midnight wrap"),
		static_cast<uint8>(NightEarlyEval.ActivePhase),
		static_cast<uint8>(ESpaceDailySchedulePhase::NightRestBunk));
	TestTrue(TEXT("NightRestBunk sets bOvernightRest"), NightEarlyEval.bOvernightRest);
	TestTrue(TEXT("EveningSocialDiner prefers paired social"), EveningEval.bPrefersPairedSocial);

	// Verify continuous 24h wrapping parity (26.5h == 2.5h, -21.5h == 2.5h)
	const FSpaceNpcScheduleBlockEval WrapPlus24 = Director.EvaluateScheduleBlock(RefProfile, 26.5);
	const FSpaceNpcScheduleBlockEval WrapMinus24 = Director.EvaluateScheduleBlock(RefProfile, -21.5);
	TestEqual(TEXT("26.5h wraps cleanly to NightRestBunk"),
		static_cast<uint8>(WrapPlus24.ActivePhase),
		static_cast<uint8>(NightEarlyEval.ActivePhase));
	TestEqual(TEXT("-21.5h wraps cleanly to NightRestBunk"),
		static_cast<uint8>(WrapMinus24.ActivePhase),
		static_cast<uint8>(NightEarlyEval.ActivePhase));

	// Verify smooth boundary blend alpha near 09:30 Morning->Midday transition
	const FSpaceNpcScheduleBlockEval NearBoundary = Director.EvaluateScheduleBlock(RefProfile, 9.55);
	const FSpaceNpcScheduleBlockEval MidBlock = Director.EvaluateScheduleBlock(RefProfile, 13.0);
	TestTrue(TEXT("PhaseBlendAlpha ramps smoothly near boundary (0 < alpha < 1)"),
		NearBoundary.PhaseBlendAlpha > 0.0f && NearBoundary.PhaseBlendAlpha < 1.0f);
	TestTrue(TEXT("PhaseBlendAlpha settles to 1.0 mid-block"),
		FMath::IsNearlyEqual(MidBlock.PhaseBlendAlpha, 1.0f, 0.001f));

	// Verify per-NPC jitter staggers a 48-NPC crowd across the 09:30 Morning->Midday boundary
	float MinJitter = 99.0f;
	float MaxJitter = -99.0f;
	int32 StillMorningCount = 0;
	int32 AlreadyWorkCount = 0;

	TSet<FName> CoveredSlotKinds;
	TSet<FName> CoveredFamilies;
	const int32 DutyCount = static_cast<int32>(ESpaceLivingDutyRole::Count);

	for (int32 CrowdIdx = 0; CrowdIdx < 48; ++CrowdIdx)
	{
		const ESpaceNpcRole CivRole = (CrowdIdx % 3 == 0)
			? ESpaceNpcRole::DesertCantinaRegular
			: ((CrowdIdx % 3 == 1) ? ESpaceNpcRole::CorporateAnalyst : ESpaceNpcRole::BaseEngineer);
		const ESpaceLivingDutyRole DutyRole = static_cast<ESpaceLivingDutyRole>(CrowdIdx % DutyCount);
		const FSpaceNpcDailyScheduleProfile CrowdProf = FSpaceNpcLivingDirector::MakeDailyScheduleProfile(
			2000 + CrowdIdx,
			CivRole,
			DutyRole);

		TestTrue(TEXT("Per-NPC solar jitter strictly within [-0.75, +0.75]"),
			CrowdProf.SolarJitterHours >= -0.75f && CrowdProf.SolarJitterHours <= 0.75f);
		MinJitter = FMath::Min(MinJitter, CrowdProf.SolarJitterHours);
		MaxJitter = FMath::Max(MaxJitter, CrowdProf.SolarJitterHours);

		const FSpaceNpcScheduleBlockEval AtShiftBoundary = Director.EvaluateScheduleBlock(CrowdProf, 9.5);
		if (AtShiftBoundary.ActivePhase == ESpaceDailySchedulePhase::MorningCommuteCafe)
		{
			++StillMorningCount;
		}
		else if (AtShiftBoundary.ActivePhase == ESpaceDailySchedulePhase::MiddayWorkShift)
		{
			++AlreadyWorkCount;
		}

		// Accumulate all canonical slot_kinds and prop families across 4 phases
		for (const double SampleHour : { 7.5, 13.0, 20.0, 2.0 })
		{
			const FSpaceNpcScheduleBlockEval SampleEval = Director.EvaluateScheduleBlock(CrowdProf, SampleHour);
			TestTrue(TEXT("PreferredSlotKindMask is non-zero"), SampleEval.PreferredSlotKindMask != ESpaceSmartSlotKind::None);
			for (const FName SlotName : SampleEval.PreferredSlotKinds)
			{
				TestTrue(FString::Printf(TEXT("SlotKind %s is canonical"), *SlotName.ToString()),
					SpaceNpcSlotIds::IsCanonicalSlotKind(SlotName));
				CoveredSlotKinds.Add(SlotName);
			}
			for (const FName FamName : SampleEval.PreferredPropFamilies)
			{
				TestTrue(FString::Printf(TEXT("PropFamily %s is canonical"), *FamName.ToString()),
					SpaceNpcSlotIds::IsCanonicalPropFamily(FamName));
				CoveredFamilies.Add(FamName);
			}
		}
	}

	TestTrue(TEXT("Crowd solar jitter spans > 1.0 h across 48 NPCs"), (MaxJitter - MinJitter) > 1.0f);
	TestTrue(TEXT("At 09:30 boundary, crowd splits naturally between Morning and Midday (zero lockstep)"),
		StillMorningCount > 0 && AlreadyWorkCount > 0);

	// All 15 canonical prop slot_kinds and all 24 prop families must be covered across schedules
	int32 PropSlotCovered = 0;
	for (const FName CanonicalPropSlot : SpaceNpcSlotIds::AllPropSlotKinds())
	{
		if (CoveredSlotKinds.Contains(CanonicalPropSlot))
		{
			++PropSlotCovered;
		}
	}
	TestEqual(TEXT("All 15 canonical prop slot_kinds covered by schedule blocks"), PropSlotCovered, 15);
	TestEqual(TEXT("All 24 canonical prop families covered by schedule blocks"), CoveredFamilies.Num(), 24);

	return true;
}

// =============================================================================
// Test 2: Synchronized 2-NPC Social Conversations & Vendor-Customer Loops
// =============================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceNpcLivingDirectorSocialTest,
	"SpaceGame.NPC.LivingDirector.SocialPairsAndVendors",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FSpaceNpcLivingDirectorSocialTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	FSpaceNpcLivingDirector Director;

	// Register 4 cafe/plaza NPCs at controlled distances:
	//   A(301) at (0,0,0), B(302) at (185,0,0) -> 1.85 m (VALID: within [1.3, 2.4] m)
	//   C(303) at (90,0,0)                     -> 0.90 m from A (TOO CLOSE: < 1.3 m)
	//   D(304) at (320,0,0)                    -> 3.20 m from A (TOO FAR: > 2.4 m)
	const FSpaceNpcDailyScheduleProfile ProfA = FSpaceNpcLivingDirector::MakeDailyScheduleProfile(301, ESpaceNpcRole::CantinaPatron);
	const FSpaceNpcDailyScheduleProfile ProfB = FSpaceNpcLivingDirector::MakeDailyScheduleProfile(302, ESpaceNpcRole::CantinaPatron);
	const FSpaceNpcDailyScheduleProfile ProfC = FSpaceNpcLivingDirector::MakeDailyScheduleProfile(303, ESpaceNpcRole::TransitCommuter);
	const FSpaceNpcDailyScheduleProfile ProfD = FSpaceNpcLivingDirector::MakeDailyScheduleProfile(304, ESpaceNpcRole::TransitCommuter);

	Director.RegisterNpc(ProfA, MakeLivingPose(FVector(0.0, 0.0, 0.0), SpaceNpcSlotIds::SitDinerBooth(), true));
	Director.RegisterNpc(ProfB, MakeLivingPose(FVector(185.0, 0.0, 0.0), SpaceNpcSlotIds::SitDinerBooth(), true));
	Director.RegisterNpc(ProfC, MakeLivingPose(FVector(90.0, 0.0, 0.0), SpaceNpcSlotIds::SitPlazaBench(), false));
	Director.RegisterNpc(ProfD, MakeLivingPose(FVector(320.0, 0.0, 0.0), SpaceNpcSlotIds::SitPlazaBench(), false));

	// Prime schedule at 19:30 (Evening socialize)
	Director.Tick(0.1f, 19.5);

	// Distance bounds enforcement
	TestEqual(TEXT("Reject social pair < 1.3 m (0.90 m)"),
		Director.TryStartSocialPair(301, 303, ESpaceConversationMood::Cheerful),
		INDEX_NONE);
	TestEqual(TEXT("Reject social pair > 2.4 m (3.20 m)"),
		Director.TryStartSocialPair(301, 304, ESpaceConversationMood::Cheerful),
		INDEX_NONE);
	TestEqual(TEXT("Reject self-pairing"),
		Director.TryStartSocialPair(301, 301, ESpaceConversationMood::Neutral),
		INDEX_NONE);

	// Valid pair within [1.3 m, 2.4 m]
	const int32 PairSessionId = Director.TryStartSocialPair(
		301,
		302,
		ESpaceConversationMood::Cheerful,
		SpaceNpcSlotIds::SitDinerBooth(),
		true);
	TestTrue(TEXT("Start synchronized social pair at 1.85 m"), PairSessionId > 0);
	TestEqual(TEXT("ActiveSocialPairCount == 1"), Director.ActiveSocialPairCount(), 1);

	const FSpaceSocialPairSession* LivePair = Director.FindSocialPairForNpc(301);
	TestNotNull(TEXT("FindSocialPairForNpc(301) valid"), LivePair);
	if (LivePair != nullptr)
	{
		TestTrue(TEXT("SeparationDistanceM strictly within [1.3, 2.4]"),
			LivePair->SeparationDistanceM >= 1.3f && LivePair->SeparationDistanceM <= 2.4f);

		// Verify exact opposite facing directions (A faces +X, B faces -X)
		const double FacingDot = FVector::DotProduct(LivePair->CueA.FacingDirectionWorld, LivePair->CueB.FacingDirectionWorld);
		TestTrue(TEXT("Paired NPCs face directly toward each other (dot <= -0.99)"), FacingDot <= -0.99);

		// Verify ergonomic eye-gaze targets (diner booth eye height = 1.32 m = 132 cm)
		TestTrue(TEXT("NpcA LookAtEye Z == 132 cm"),
			FMath::IsNearlyEqual(static_cast<float>(LivePair->CueA.LookAtEyeWorldCm.Z), 132.0f, 0.5f));
		TestTrue(TEXT("NpcB LookAtEye Z == 132 cm"),
			FMath::IsNearlyEqual(static_cast<float>(LivePair->CueB.LookAtEyeWorldCm.Z), 132.0f, 0.5f));
		TestTrue(TEXT("NpcA LookAtEye X targets NpcB at 185 cm"),
			FMath::IsNearlyEqual(static_cast<float>(LivePair->CueA.LookAtEyeWorldCm.X), 185.0f, 0.5f));
	}

	// Step through 12 seconds in 0.25 s steps and verify all 4 turn phases + speaker alternation
	TSet<ESpaceSocialTurnPhase> ObservedPhases;
	bool bObservedASpeaking = false;
	bool bObservedBSpeaking = false;
	int32 MaxCompletedTurns = 0;

	for (int32 StepIdx = 0; StepIdx < 48; ++StepIdx)
	{
		Director.Tick(0.25f, 19.5);
		const FSpaceSocialPairSession* CurPair = Director.FindSocialPairForNpc(301);
		if (CurPair != nullptr)
		{
			ObservedPhases.Add(CurPair->CueA.TurnPhase);
			ObservedPhases.Add(CurPair->CueB.TurnPhase);
			if (CurPair->CueA.bIsSpeaking)
			{
				bObservedASpeaking = true;
			}
			if (CurPair->CueB.bIsSpeaking)
			{
				bObservedBSpeaking = true;
			}
			TestTrue(TEXT("Exactly one speaker at a time"), CurPair->CueA.bIsSpeaking != CurPair->CueB.bIsSpeaking);
			MaxCompletedTurns = FMath::Max(MaxCompletedTurns, CurPair->CompletedTurns);
		}
	}

	TestTrue(TEXT("Observed Talking phase"), ObservedPhases.Contains(ESpaceSocialTurnPhase::Talking));
	TestTrue(TEXT("Observed Listening phase"), ObservedPhases.Contains(ESpaceSocialTurnPhase::Listening));
	TestTrue(TEXT("Observed Nodding phase"), ObservedPhases.Contains(ESpaceSocialTurnPhase::Nodding));
	TestTrue(TEXT("Observed Gesturing phase"), ObservedPhases.Contains(ESpaceSocialTurnPhase::Gesturing));
	TestTrue(TEXT("Both participants alternated speaking turns"), bObservedASpeaking && bObservedBSpeaking);
	TestTrue(TEXT("CompletedTurns >= 2 over 12 s"), MaxCompletedTurns >= 2);

	// Verify direct output to SpaceAnimInstance bridge (RigLogic facial weights + LookAt)
	FSpaceNpcAnimBridgeState AnimBridge;
	TestTrue(TEXT("ApplyToAnimBridge succeeds for paired NPC 301"), Director.ApplyToAnimBridge(301, AnimBridge));
	TestEqual(TEXT("Bridge mood matches Cheerful"), static_cast<uint8>(AnimBridge.Mood), static_cast<uint8>(ESpaceConversationMood::Cheerful));
	TestTrue(TEXT("Bridge LookAt target enabled"), AnimBridge.bHasLookAtTarget);
	TestTrue(TEXT("Bridge Smile weight in [0, 1]"), AnimBridge.FacialWeights.Smile >= 0.0f && AnimBridge.FacialWeights.Smile <= 1.0f);

	// Verify Vendor-Customer counter loop progression (Approaching -> BrowsingMenu -> Transacting -> Farewell -> done)
	const FSpaceNpcDailyScheduleProfile VendorProf = FSpaceNpcLivingDirector::MakeDailyScheduleProfile(
		401,
		ESpaceNpcRole::MarketVendor,
		ESpaceLivingDutyRole::Vendor);
	const FSpaceNpcDailyScheduleProfile CustProf = FSpaceNpcLivingDirector::MakeDailyScheduleProfile(
		402,
		ESpaceNpcRole::TransitCommuter,
		ESpaceLivingDutyRole::Customer);

	Director.RegisterNpc(VendorProf, MakeLivingPose(FVector(5000.0, 0.0, 0.0), SpaceNpcSlotIds::StandVendorCounter(), false, true, true));
	Director.RegisterNpc(CustProf, MakeLivingPose(FVector(5160.0, 0.0, 0.0), SpaceNpcSlotIds::StandVendorCounter(), false, true, false));
	Director.Tick(0.1f, 13.0);

	const int32 VendorPairCount = Director.AutoPairVendorCustomerLoops();
	TestEqual(TEXT("AutoPairVendorCustomerLoops paired 1 vendor-customer loop"), VendorPairCount, 1);

	TSet<ESpaceVendorLoopPhase> ObservedVendorPhases;
	for (int32 VStep = 0; VStep < 30; ++VStep)
	{
		Director.Tick(0.5f, 13.0);
		FSpaceNpcLivingDirectorOutput VendorOut;
		if (Director.GetNpcOutput(401, VendorOut) && VendorOut.bHasVendorSession)
		{
			ObservedVendorPhases.Add(VendorOut.VendorPhase);
		}
	}
	TestTrue(TEXT("Vendor loop observed BrowsingMenu"), ObservedVendorPhases.Contains(ESpaceVendorLoopPhase::BrowsingMenu));
	TestTrue(TEXT("Vendor loop observed Transacting"), ObservedVendorPhases.Contains(ESpaceVendorLoopPhase::Transacting));
	TestTrue(TEXT("Vendor loop observed Farewell"), ObservedVendorPhases.Contains(ESpaceVendorLoopPhase::Farewell));
	TestEqual(TEXT("Vendor loop completed cleanly"), Director.ActiveVendorSessionCount(), 0);

	return true;
}

// =============================================================================
// Test 3: Unified V7 Ship Crew Deck Roster & Zero Double-Booking
// =============================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceNpcLivingDirectorShipCrewTest,
	"SpaceGame.NPC.LivingDirector.ShipCrewRoster",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FSpaceNpcLivingDirectorShipCrewTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// 1. Load real Halcyon V7 report JSON (uses {"f","r","u"} coords + 6 bunks!) if present on disk
	FSpaceShipCrewRoster HalcyonRoster(
		FName(TEXT("halcyon_v7")),
		FName(TEXT("PortMeridian_PadAlpha")),
		FTransform(FRotator(0.0, 45.0, 0.0), FVector(25000.0, -12000.0, 400.0)));

	const FString HalcyonReportPath = FPaths::Combine(
		FPaths::ProjectContentDir(),
		TEXT("Ships/V7/halcyon_v7_report.json"));
	if (FPaths::FileExists(HalcyonReportPath))
	{
		FString LoadErr;
		TestTrue(TEXT("Loaded halcyon_v7_report.json stations[] and bunks[]"),
			HalcyonRoster.LoadFromV7ReportFile(HalcyonReportPath, &LoadErr));
	}
	else
	{
		HalcyonRoster.PopulateCanonicalV7Layout(FName(TEXT("halcyon_v7")));
	}
	TestTrue(TEXT("Halcyon roster has >= 8 stations/bunks/deck slots"), HalcyonRoster.StationCount() >= 8);

	// Register 8 crew spanning all duties (pilot, copilot/weapons, engineer, cargo loader, off-duty rest)
	TestTrue(TEXT("Add Pilot 501"), HalcyonRoster.AddCrewMember(501, FName(TEXT("CmdrVex")), ESpaceShipCrewDuty::Pilot));
	TestTrue(TEXT("Add CopilotWeapons 502"), HalcyonRoster.AddCrewMember(502, FName(TEXT("LtSora")), ESpaceShipCrewDuty::CopilotWeapons));
	TestTrue(TEXT("Add FlightEngineer 503"), HalcyonRoster.AddCrewMember(503, FName(TEXT("EngKael")), ESpaceShipCrewDuty::FlightEngineer));
	TestTrue(TEXT("Add CargoLoader 504"), HalcyonRoster.AddCrewMember(504, FName(TEXT("LoaderMina")), ESpaceShipCrewDuty::CargoDeckLoader));
	TestTrue(TEXT("Add CargoLoader 505"), HalcyonRoster.AddCrewMember(505, FName(TEXT("LoaderDax")), ESpaceShipCrewDuty::CargoDeckLoader));
	TestTrue(TEXT("Add OffDuty 506"), HalcyonRoster.AddCrewMember(506, FName(TEXT("TechRenn")), ESpaceShipCrewDuty::OffDutyBunkRest));
	TestTrue(TEXT("Add Preflight 507"), HalcyonRoster.AddCrewMember(507, FName(TEXT("TechNyx")), ESpaceShipCrewDuty::PreflightDeckCheck));
	TestTrue(TEXT("Add Extra Copilot 508"), HalcyonRoster.AddCrewMember(508, FName(TEXT("GunnerZed")), ESpaceShipCrewDuty::CopilotWeapons));
	TestFalse(TEXT("Reject duplicate crew NpcId 501"), HalcyonRoster.AddCrewMember(501, FName(TEXT("Dup")), ESpaceShipCrewDuty::Pilot));

	// Verify all 4 operational modes x daytime & nighttime maintain strict zero double-booking!
	const TArray<ESpaceShipOperationalMode> Modes = {
		ESpaceShipOperationalMode::DockedAtPad,
		ESpaceShipOperationalMode::PreflightLaunch,
		ESpaceShipOperationalMode::InFlightCruise,
		ESpaceShipOperationalMode::CombatStations
	};

	for (const ESpaceShipOperationalMode Mode : Modes)
	{
		HalcyonRoster.SetOperationalMode(Mode);
		for (const double SolarH : { 13.0, 2.0 })
		{
			const int32 Assigned = HalcyonRoster.AssignCrew(SolarH);
			TestTrue(TEXT("Assigned all 8 crew on Halcyon V7"), Assigned == 8);
			TestEqual(TEXT("OccupiedStationCount equals Assigned"), HalcyonRoster.OccupiedStationCount(), Assigned);
			TestTrue(TEXT("Zero double-booking invariant holds across every mode and solar hour"),
				HalcyonRoster.VerifyZeroDoubleBooking());
		}
	}

	// Verify docked daytime duties: CargoLoader -> stand_crate_pickup_drop, OffDuty -> lie_bunk_sleep
	HalcyonRoster.SetOperationalMode(ESpaceShipOperationalMode::DockedAtPad);
	HalcyonRoster.AssignCrew(13.0);
	const FSpaceShipCrewMember* LoaderMember = HalcyonRoster.FindCrewMember(504);
	const FSpaceShipCrewMember* BunkMember = HalcyonRoster.FindCrewMember(506);
	TestNotNull(TEXT("CargoLoader 504 found"), LoaderMember);
	TestNotNull(TEXT("OffDuty 506 found"), BunkMember);
	if (LoaderMember != nullptr)
	{
		TestEqual(TEXT("Docked CargoLoader assigned stand_crate_pickup_drop"),
			LoaderMember->ActiveSlotKind,
			SpaceNpcSlotIds::StandCratePickupDrop());
	}
	if (BunkMember != nullptr)
	{
		TestEqual(TEXT("Off-duty crew assigned lie_bunk_sleep"),
			BunkMember->ActiveSlotKind,
			SpaceNpcSlotIds::LieBunkSleep());
	}

	// Verify Player-At-Helm yield on Wyvern V7 (oversubscribed crew > station count still zero double-booking!)
	FSpaceShipCrewRoster WyvernRoster(FName(TEXT("wyvern_v7")), FName(TEXT("MosKarran_Pad2")));
	WyvernRoster.PopulateCanonicalV7Layout(FName(TEXT("wyvern_v7")));
	WyvernRoster.SetOperationalMode(ESpaceShipOperationalMode::InFlightCruise);
	WyvernRoster.SetPlayerAtHelm(true);

	for (int32 ExtraIdx = 0; ExtraIdx < 12; ++ExtraIdx)
	{
		const ESpaceShipCrewDuty Duty = static_cast<ESpaceShipCrewDuty>(
			ExtraIdx % static_cast<int32>(ESpaceShipCrewDuty::Count));
		WyvernRoster.AddCrewMember(600 + ExtraIdx, FName(*FString::Printf(TEXT("Crew_%d"), ExtraIdx)), Duty);
	}
	const int32 WyvernAssigned = WyvernRoster.AssignCrew(14.0);
	TestTrue(TEXT("Oversubscribed Wyvern roster assigns <= StationCount - 1 (pilot helm reserved for player)"),
		WyvernAssigned <= WyvernRoster.StationCount() - 1);
	TestTrue(TEXT("Oversubscribed Wyvern roster strictly guarantees zero double-booking"),
		WyvernRoster.VerifyZeroDoubleBooking());

	// Ensure pilot helm station remained free for the player
	for (const FSpaceShipStationSlot& St : WyvernRoster.GetStations())
	{
		if (St.bIsPilotHelm)
		{
			TestEqual(TEXT("Pilot helm station unoccupied when bPlayerAtHelm is true"), St.AssignedNpcId, INDEX_NONE);
		}
	}

	// Register roster in LivingDirector and verify Tick propagates ship duty into director output
	FSpaceNpcLivingDirector Director;
	Director.RegisterShipRoster(HalcyonRoster);
	const FSpaceNpcDailyScheduleProfile PilotProf = FSpaceNpcLivingDirector::MakeDailyScheduleProfile(
		501,
		ESpaceNpcRole::BaseEngineer,
		ESpaceLivingDutyRole::ShipPilot,
		FName(TEXT("halcyon_v7")));
	Director.RegisterNpc(PilotProf, MakeLivingPose(FVector(25000.0, -12000.0, 400.0)));
	Director.Tick(0.1f, 13.0);

	FSpaceNpcLivingDirectorOutput PilotOut;
	TestTrue(TEXT("GetNpcOutput succeeds for ship pilot 501"), Director.GetNpcOutput(501, PilotOut));
	TestTrue(TEXT("Pilot output reports bHasShipDuty == true"), PilotOut.bHasShipDuty);
	TestEqual(TEXT("Pilot output AssignedShipId == halcyon_v7"), PilotOut.AssignedShipId, FName(TEXT("halcyon_v7")));

	return true;
}

// =============================================================================
// Test 4: Dynamic Gunfire/Threat Civilian Reaction State Machine
// =============================================================================
IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceNpcLivingDirectorAlertTest,
	"SpaceGame.NPC.LivingDirector.GunfireAlertReactions",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FSpaceNpcLivingDirectorAlertTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	FSpaceNpcLivingDirector Director;

	// Register booth cover anchor & safe zone refuge
	const int32 BoothCoverId = Director.RegisterCoverAnchor(
		FVector(220.0, 150.0, 0.0),
		FVector(-1.0, 0.0, 0.0),
		SpaceNpcSlotIds::SitDinerBooth(),
		true);
	const int32 SafeZoneId = Director.RegisterSafeZone(
		FName(TEXT("Meridian_TransitShelter")),
		FVector(-3200.0, 400.0, 0.0),
		450.0f);
	TestTrue(TEXT("Registered booth cover anchor"), BoothCoverId > 0);
	TestTrue(TEXT("Registered safe zone refuge"), SafeZoneId > 0);

	// Register two paired cafe civilians near threat + one distant civilian outside alert radius (> 28 m)
	Director.RegisterNpc(
		FSpaceNpcLivingDirector::MakeDailyScheduleProfile(701, ESpaceNpcRole::CantinaPatron),
		MakeLivingPose(FVector(0.0, 0.0, 0.0), SpaceNpcSlotIds::SitDinerBooth(), true));
	Director.RegisterNpc(
		FSpaceNpcLivingDirector::MakeDailyScheduleProfile(702, ESpaceNpcRole::CantinaPatron),
		MakeLivingPose(FVector(170.0, 0.0, 0.0), SpaceNpcSlotIds::SitDinerBooth(), true));
	Director.RegisterNpc(
		FSpaceNpcLivingDirector::MakeDailyScheduleProfile(703, ESpaceNpcRole::TransitCommuter),
		MakeLivingPose(FVector(6000.0, 0.0, 0.0), SpaceNpcSlotIds::SitPlazaBench(), false));

	Director.Tick(0.1f, 20.0);
	TestTrue(TEXT("Establish social pair 701+702 prior to gunfire"),
		Director.TryStartSocialPair(701, 702, ESpaceConversationMood::Cheerful) > 0);
	TestEqual(TEXT("Civilian 701 starts Calm"),
		static_cast<uint8>(Director.GetNpcAlertState(701)),
		static_cast<uint8>(ESpaceCivilianAlertState::Calm));

	// Fire gunshot at (1500, 0, 0) -> 15 m from 701/702 (within 28 m), 45 m from 703 (outside 28 m)
	const FVector GunshotWorldCm(1500.0, 0.0, 0.0);
	const int32 Alerted = Director.NotifyGunfireEvent(GunshotWorldCm, 28.0f, 1.0f);
	TestEqual(TEXT("Exactly 2 nearby civilians alerted (distant 703 stays Calm)"), Alerted, 2);
	TestEqual(TEXT("Gunfire immediately breaks active social pair"), Director.ActiveSocialPairCount(), 0);
	TestEqual(TEXT("Distant civilian 703 remains Calm"),
		static_cast<uint8>(Director.GetNpcAlertState(703)),
		static_cast<uint8>(ESpaceCivilianAlertState::Calm));

	// Stage 1: Calm -> Startled (head turns toward gunshot at +X -> yaw ~ 0 deg)
	TestEqual(TEXT("Civilian 701 enters Startled"),
		static_cast<uint8>(Director.GetNpcAlertState(701)),
		static_cast<uint8>(ESpaceCivilianAlertState::Startled));
	FSpaceCivilianAlertRecord AlertRec;
	TestTrue(TEXT("GetNpcAlertRecord(701) valid"), Director.GetNpcAlertRecord(701, AlertRec));
	TestTrue(TEXT("Startled head yaw faces +X gunshot (~0 deg)"), FMath::Abs(AlertRec.DesiredHeadYawDeg) < 5.0f);
	TestEqual(TEXT("Assigned cover anchor is BoothCoverId"), AlertRec.AssignedCoverAnchorId, BoothCoverId);
	TestEqual(TEXT("Assigned safe zone is SafeZoneId"), AlertRec.AssignedSafeZoneId, SafeZoneId);

	// Stage 2: Startled -> DuckAndCower after ~1.0 s
	Director.Tick(0.5f, 20.0);
	Director.Tick(0.5f, 20.0);
	TestEqual(TEXT("Civilian 701 transitions Startled -> DuckAndCower"),
		static_cast<uint8>(Director.GetNpcAlertState(701)),
		static_cast<uint8>(ESpaceCivilianAlertState::DuckAndCower));

	FSpaceNpcLivingDirectorOutput DuckOut;
	TestTrue(TEXT("GetNpcOutput(701) during DuckAndCower"), Director.GetNpcOutput(701, DuckOut));
	TestTrue(TEXT("DuckAndCower enables crouching"), DuckOut.bIsCrouching);
	TestEqual(TEXT("DuckAndCower uses CombatCoverLow overlay"),
		static_cast<uint8>(DuckOut.ResolvedOverlay),
		static_cast<uint8>(ESpaceLocomotionOverlay::CombatCoverLow));

	// Close gunshot escalation: 702 is within 12 m of a second burst at (900, 0, 0) -> immediate FleeToSafeZone!
	Director.NotifyGunfireEvent(FVector(900.0, 0.0, 0.0), 28.0f, 1.0f);
	TestEqual(TEXT("Close gunfire <= 12 m escalates 701 from DuckAndCower -> FleeToSafeZone"),
		static_cast<uint8>(Director.GetNpcAlertState(701)),
		static_cast<uint8>(ESpaceCivilianAlertState::FleeToSafeZone));

	FSpaceNpcLivingDirectorOutput FleeOut;
	TestTrue(TEXT("GetNpcOutput(701) during FleeToSafeZone"), Director.GetNpcOutput(701, FleeOut));
	TestFalse(TEXT("FleeToSafeZone clears crouching"), FleeOut.bIsCrouching);
	TestEqual(TEXT("FleeToSafeZone uses Jog overlay"),
		static_cast<uint8>(FleeOut.ResolvedOverlay),
		static_cast<uint8>(ESpaceLocomotionOverlay::Jog));
	TestTrue(TEXT("FleeToSafeZone speed >= 300 cm/s"), FleeOut.ResolvedSpeedCmPerSec >= 300.0f);

	// Stage 3: Combat ends -> calm-down cooldown (14.0 s) recovers smoothly back to Calm
	for (int32 CoolStep = 0; CoolStep < 12; ++CoolStep)
	{
		Director.Tick(1.0f, 20.0);
	}
	TestEqual(TEXT("Still FleeToSafeZone before 14 s cooldown elapses (at 12 s)"),
		static_cast<uint8>(Director.GetNpcAlertState(701)),
		static_cast<uint8>(ESpaceCivilianAlertState::FleeToSafeZone));

	Director.Tick(1.0f, 20.0);
	Director.Tick(1.0f, 20.0);
	Director.Tick(0.5f, 20.0);
	TestEqual(TEXT("Recovers cleanly FleeToSafeZone -> Calm after calm-down cooldown"),
		static_cast<uint8>(Director.GetNpcAlertState(701)),
		static_cast<uint8>(ESpaceCivilianAlertState::Calm));

	FSpaceNpcLivingDirectorOutput CalmOut;
	TestTrue(TEXT("GetNpcOutput(701) after recovery"), Director.GetNpcOutput(701, CalmOut));
	TestEqual(TEXT("Resumes EveningSocialDiner schedule after calming down"),
		static_cast<uint8>(CalmOut.Schedule.ActivePhase),
		static_cast<uint8>(ESpaceDailySchedulePhase::EveningSocialDiner));

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
