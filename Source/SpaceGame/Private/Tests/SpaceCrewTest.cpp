// The crew's conscience and live shipboard operational AI (Phase B VS3).
#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "SpaceEconomy.h"
#include "SpaceNpcSchedule.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"
#include "SpaceSmartObjectRegistry.h"

#ifndef SPACE_CREW_OPS_DECLARED
#define SPACE_CREW_OPS_DECLARED
namespace SpaceCrewOps
{
	enum class EShipOperationalAlert : uint8
	{
		Docked = 0,
		Cruise,
		RedAlert,
		DamageControl,
	};

	enum class ECrewMovementUrgency : uint8
	{
		WalkRelaxed = 0,
		WalkBrisk,
		JogSprint,
	};

	struct FShipOperationalTelemetry
	{
		bool bLanded = false;
		bool bActionStations = false;
		bool bBoardersAboard = false;
		bool bHostileCombatNear = false;
		bool bHasFire = false;
		bool bHasBreach = false;
		bool bPlayerAtHelm = false;
		float HullLevel = 1.0f;
		float ShieldLevel = 1.0f;
		float PowerHealth = 1.0f;
		float CoolerHealth = 1.0f;
		float WorstSubsystemHealth = 1.0f;
		float MaxSubsystemHeat = 0.0f;
		float CoreHeat = 0.0f;
		double SimTimeSec = 0.0;
	};

	struct FCrewRosterMember
	{
		int32 ClaimantId = INDEX_NONE;
		FString Name;
		int32 Role = 0;
		int32 Skill = 1;
		FVector ShipPosM = FVector::ZeroVector;
		bool bActive = true;
		bool bArmed = false;
	};

	struct FCrewStationAssignment
	{
		int32 ClaimantId = INDEX_NONE;
		EShipOperationalAlert AlertState = EShipOperationalAlert::Docked;
		ECrewMovementUrgency Urgency = ECrewMovementUrgency::WalkRelaxed;
		FSpaceSmartObjectClaim SmartClaim;
		uint32 RequestedSlotKindMask = ESpaceSmartSlotKind::None;
		FVector StandShipM = FVector::ZeroVector;
		FVector SeatShipM = FVector::ZeroVector;
		FVector FaceShip = FVector::ForwardVector;
		int32 CompartmentIndex = INDEX_NONE;
		double DeckFloorZM = 0.0;
		int32 PatrolPhase = 0;
		bool bSeatedStation = false;
		bool bIsPilotHelm = false;
		bool bIsDamageControlRepair = false;
		FString DutyWords;
	};

	struct FCrewRepairBonusResult
	{
		float SubsystemRepairPerSec = 0.0f;
		float CoolingAssistPerSec = 0.0f;
		float HullStabilizePerSec = 0.0f;
		int32 ActiveEngineersAtStations = 0;
	};

	inline constexpr float DamageIntegrityThreshold = 0.70f;
	inline constexpr float OverheatThreshold = 0.78f;
	inline constexpr float BaseEngineerRepairPerSec = 0.012f;
	inline constexpr float PerSkillEngineerRepairPerSec = 0.004f;
	inline constexpr float MaxTotalSubsystemRepairBonusPerSec = 0.045f;
	inline constexpr float MaxTotalCoolingBonusPerSec = 0.060f;
	inline constexpr float MaxTotalHullStabilizeBonusPerSec = 0.015f;
	inline constexpr double WalkRelaxedSpeedMps = 1.35;
	inline constexpr double WalkBriskSpeedMps = 1.95;
	inline constexpr double JogSprintSpeedMps = 3.10;

	int32 MakeCrewClaimantId(const FString& CrewName, int32 PersonId);
	EShipOperationalAlert EvaluateAlertState(const FShipOperationalTelemetry& Telemetry);
	const TCHAR* AlertStateName(EShipOperationalAlert State);
	double MovementSpeedMpsForUrgency(ECrewMovementUrgency Urgency);
	ESpaceLocomotionOverlay LocomotionOverlayForUrgency(ECrewMovementUrgency Urgency);
	int32 ResolveBridgeCompartment(const FSpaceShipClass& Kind);
	int32 ResolveEngineeringCompartment(const FSpaceShipClass& Kind);
	int32 ResolveCargoOrBayCompartment(const FSpaceShipClass& Kind);
	int32 ResolveEntryOrRampCompartment(const FSpaceShipClass& Kind);
	FVector ClampPointToWalkableDeck(
		const FSpaceShipClass& Kind,
		const FVector& CandidateShipM,
		int32 PreferredRoomIdx,
		int32& OutRoomIdx,
		double& OutDeckFloorZM);
	bool LoadRegistryWithShipStationsForTest(FSpaceSmartObjectRegistry& OutRegistry);
	int32 RegisterOperationalStationsForClass(
		const FSpaceShipClass& Kind,
		const FTransform& ShipWorldXf,
		FName OpsSiteKey,
		FSpaceSmartObjectRegistry& Registry,
		bool bIncludeCoreBridgeStations);
	void PlanAndClaimCrewOperations(
		const FSpaceShipClass& Kind,
		const FTransform& ShipWorldXf,
		const FShipOperationalTelemetry& Telemetry,
		const TArray<FCrewRosterMember>& Roster,
		FSpaceSmartObjectRegistry& Registry,
		TMap<int32, FCrewStationAssignment>& InOutActiveClaims);
	FCrewRepairBonusResult ComputeBoundedCrewRepairBonus(
		EShipOperationalAlert AlertState,
		const FShipOperationalTelemetry& Telemetry,
		const TMap<int32, FCrewStationAssignment>& ActiveAssignments,
		const TMap<int32, bool>& ArrivedAtStationByClaimant,
		const TMap<int32, int32>& SkillByClaimant);
	void ReleaseCrewClaimOnShip(ASpaceShip* Ship, int32 ClaimantId);
	void ReleaseAllCrewClaimsOnShip(ASpaceShip* Ship);
	void PruneInvalidClaimsOnShip(ASpaceShip* Ship, const TSet<int32>* LiveClaimants = nullptr);
}
#endif

namespace
{
	SpaceCrewOps::FCrewRosterMember MakeTestCrewMember(
		const int32 InId,
		const TCHAR* InName,
		const FSpaceCrew::ERole InRole,
		const int32 InSkill,
		const FVector& InPosM,
		const bool bInActive = true)
	{
		SpaceCrewOps::FCrewRosterMember Member;
		Member.ClaimantId = InId;
		Member.Name = InName;
		Member.Role = static_cast<int32>(InRole);
		Member.Skill = InSkill;
		Member.ShipPosM = InPosM;
		Member.bActive = bInActive;
		Member.bArmed = (InRole == FSpaceCrew::ERole::Security || InRole == FSpaceCrew::ERole::Gunner);
		return Member;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceCrewConscienceTest, "SpaceGame.CrewConscience", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceCrewConscienceTest::RunTest(const FString& Parameters)
{
	FSpaceEconomy Economy;
	Economy.SetBerths(4);
	const auto Hand = [](const TCHAR* Name, const int32 Conscience)
	{
		FSpaceCrew Each;
		Each.Name = Name;
		Each.Role = FSpaceCrew::ERole::Gunner;
		Each.Morale = 70.0;
		Each.Conscience = Conscience;
		return Each;
	};
	TestTrue(TEXT("three hands sign on"), Economy.SignOn(Hand(TEXT("Ada Upright"), 2)) && Economy.SignOn(Hand(TEXT("Bram Hard"), -2)) && Economy.SignOn(Hand(TEXT("Corin Easy"), 0)));
	// Piracy: the upright hand sours, the hard case likes it, the easy-going one does not mind.
	const FString Sour = Economy.CrewConscience(-4.0, 2.0, 0.0);
	const auto MoraleOf = [&Economy](const TCHAR* Name)
	{
		for (const FSpaceCrew& Each : Economy.Crew())
		{
			if (Each.Name == Name)
			{
				return Each.Morale;
			}
		}
		return -1.0;
	};
	TestEqual(TEXT("piracy: the upright hand sours"), MoraleOf(TEXT("Ada Upright")), 62.0);
	TestEqual(TEXT("piracy: the hard case likes it"), MoraleOf(TEXT("Bram Hard")), 74.0);
	TestEqual(TEXT("piracy: the easy-going one does not mind"), MoraleOf(TEXT("Corin Easy")), 70.0);
	TestEqual(TEXT("the one most put out is named"), Sour, FString(TEXT("Ada Upright")));
	// Paying raiders off: the hard case takes it worst.
	Economy.CrewConscience(0.0, -2.0, -1.0);
	TestEqual(TEXT("paying raiders: the hard case worst"), MoraleOf(TEXT("Bram Hard")), 69.0);
	TestEqual(TEXT("paying raiders: the upright hand a little"), MoraleOf(TEXT("Ada Upright")), 61.0);
	TestTrue(TEXT("each bent has a name"), FString(FSpaceEconomy::ConscienceName(2)) == TEXT("upright") && FString(FSpaceEconomy::ConscienceName(-2)) == TEXT("a hard case"));
	TestTrue(TEXT("a hand's bent is the same for the same name"), FSpaceEconomy::ConscienceOf(TEXT("Dagny Ellery")) == FSpaceEconomy::ConscienceOf(TEXT("Dagny Ellery")));
	// Kept through a save.
	FSpaceEconomy Again;
	TestTrue(TEXT("the books load"), Again.Load(Economy.Save()));
	int32 Kept = 99;
	for (const FSpaceCrew& Each : Again.Crew())
	{
		Kept = Each.Name == TEXT("Bram Hard") ? Each.Conscience : Kept;
	}
	TestEqual(TEXT("kept through a save"), Kept, -2);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceShipCrewOperationsAlertLifecycleTest, "SpaceGame.ShipCrewOperations.AlertLifecycle", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceShipCrewOperationsAlertLifecycleTest::RunTest(const FString& Parameters)
{
	SpaceShips::LoadBuilt();

	// 1. Verify alert state precedence and all threshold triggers.
	auto AlertByte = [](const SpaceCrewOps::EShipOperationalAlert State) -> uint8
	{
		return static_cast<uint8>(State);
	};

	SpaceCrewOps::FShipOperationalTelemetry NominalDocked;
	NominalDocked.bLanded = true;
	TestEqual(TEXT("landed nominal -> Docked"),
		AlertByte(SpaceCrewOps::EvaluateAlertState(NominalDocked)),
		AlertByte(SpaceCrewOps::EShipOperationalAlert::Docked));

	SpaceCrewOps::FShipOperationalTelemetry NominalCruise;
	NominalCruise.bLanded = false;
	TestEqual(TEXT("in-flight nominal -> Cruise"),
		AlertByte(SpaceCrewOps::EvaluateAlertState(NominalCruise)),
		AlertByte(SpaceCrewOps::EShipOperationalAlert::Cruise));

	SpaceCrewOps::FShipOperationalTelemetry CombatRed = NominalCruise;
	CombatRed.bHostileCombatNear = true;
	TestEqual(TEXT("hostile near -> RedAlert"),
		AlertByte(SpaceCrewOps::EvaluateAlertState(CombatRed)),
		AlertByte(SpaceCrewOps::EShipOperationalAlert::RedAlert));

	SpaceCrewOps::FShipOperationalTelemetry LowHull = CombatRed;
	LowHull.HullLevel = 0.69f;
	TestEqual(TEXT("hull < 70% overrides RedAlert -> DamageControl"),
		AlertByte(SpaceCrewOps::EvaluateAlertState(LowHull)),
		AlertByte(SpaceCrewOps::EShipOperationalAlert::DamageControl));

	SpaceCrewOps::FShipOperationalTelemetry LowShield = NominalCruise;
	LowShield.ShieldLevel = 0.65f;
	TestEqual(TEXT("shield < 70% -> DamageControl"),
		AlertByte(SpaceCrewOps::EvaluateAlertState(LowShield)),
		AlertByte(SpaceCrewOps::EShipOperationalAlert::DamageControl));

	SpaceCrewOps::FShipOperationalTelemetry LowPower = NominalDocked;
	LowPower.PowerHealth = 0.68f;
	TestEqual(TEXT("power < 70% -> DamageControl"),
		AlertByte(SpaceCrewOps::EvaluateAlertState(LowPower)),
		AlertByte(SpaceCrewOps::EShipOperationalAlert::DamageControl));

	SpaceCrewOps::FShipOperationalTelemetry LowCooler = NominalCruise;
	LowCooler.CoolerHealth = 0.60f;
	TestEqual(TEXT("cooler < 70% -> DamageControl"),
		AlertByte(SpaceCrewOps::EvaluateAlertState(LowCooler)),
		AlertByte(SpaceCrewOps::EShipOperationalAlert::DamageControl));

	SpaceCrewOps::FShipOperationalTelemetry Overheated = NominalCruise;
	Overheated.MaxSubsystemHeat = SpaceCrewOps::OverheatThreshold;
	TestEqual(TEXT("subsystem heat >= 0.78 -> DamageControl"),
		AlertByte(SpaceCrewOps::EvaluateAlertState(Overheated)),
		AlertByte(SpaceCrewOps::EShipOperationalAlert::DamageControl));

	SpaceCrewOps::FShipOperationalTelemetry CoreHot = NominalCruise;
	CoreHot.CoreHeat = 0.82f;
	TestEqual(TEXT("core heat >= 0.78 -> DamageControl"),
		AlertByte(SpaceCrewOps::EvaluateAlertState(CoreHot)),
		AlertByte(SpaceCrewOps::EShipOperationalAlert::DamageControl));

	// 2. Verify full Docked -> Cruise -> RedAlert -> DamageControl crew station lifecycle.
	const TArray<FString> TestHulls = { TEXT("wyvern_v7"), TEXT("halcyon_v7"), TEXT("bastion_v7") };
	for (const FString& HullId : TestHulls)
	{
		TestTrue(FString::Printf(TEXT("%s registered in SpaceShips"), *HullId), SpaceShips::Has(HullId));
		if (!SpaceShips::Has(HullId))
		{
			continue;
		}
		const FSpaceShipClass& Kind = SpaceShips::Class(HullId);

		FSpaceSmartObjectRegistry Registry;
		TestTrue(FString::Printf(TEXT("%s loads smart-object registry"), *HullId),
			SpaceCrewOps::LoadRegistryWithShipStationsForTest(Registry));

		const FTransform ShipXf(FRotator(0.0, 25.0, 0.0), FVector(5000.0, -3000.0, 1200.0), FVector::OneVector);
		const FName SiteKey(*FString::Printf(TEXT("test_ops_%s"), *HullId));
		const int32 RegisteredSlots = SpaceCrewOps::RegisterOperationalStationsForClass(
			Kind, ShipXf, SiteKey, Registry, /*bIncludeCoreBridgeStations=*/true);
		TestTrue(FString::Printf(TEXT("%s registered >= 8 operational slots (got %d)"), *HullId, RegisteredSlots),
			RegisteredSlots >= 8);

		const FVector StartM = Kind.StandBySeatM;
		const int32 PilotId = SpaceCrewOps::MakeCrewClaimantId(TEXT("Elena Helm"), 101);
		const int32 NavId = SpaceCrewOps::MakeCrewClaimantId(TEXT("Soren Nav"), 102);
		const int32 EngId = SpaceCrewOps::MakeCrewClaimantId(TEXT("Maren Wrench"), 103);
		const int32 GunId = SpaceCrewOps::MakeCrewClaimantId(TEXT("Tarek Guns"), 104);
		const int32 SecId = SpaceCrewOps::MakeCrewClaimantId(TEXT("Juno Ramp"), 105);
		const int32 QmId = SpaceCrewOps::MakeCrewClaimantId(TEXT("Kira Cargo"), 106);

		const TArray<SpaceCrewOps::FCrewRosterMember> Roster = {
			MakeTestCrewMember(PilotId, TEXT("Elena Helm"), FSpaceCrew::ERole::Pilot, 2, StartM),
			MakeTestCrewMember(NavId, TEXT("Soren Nav"), FSpaceCrew::ERole::Navigator, 2, StartM),
			MakeTestCrewMember(EngId, TEXT("Maren Wrench"), FSpaceCrew::ERole::Engineer, 3, StartM),
			MakeTestCrewMember(GunId, TEXT("Tarek Guns"), FSpaceCrew::ERole::Gunner, 2, StartM),
			MakeTestCrewMember(SecId, TEXT("Juno Ramp"), FSpaceCrew::ERole::Security, 1, StartM),
			MakeTestCrewMember(QmId, TEXT("Kira Cargo"), FSpaceCrew::ERole::Quartermaster, 1, StartM),
		};

		TMap<int32, SpaceCrewOps::FCrewStationAssignment> ActiveClaims;

		auto VerifyUniqueClaims = [&](const TCHAR* PhaseLabel)
		{
			TSet<int32> SeenSlotIds;
			for (const TPair<int32, SpaceCrewOps::FCrewStationAssignment>& Pair : ActiveClaims)
			{
				TestTrue(FString::Printf(TEXT("%s %s claimant %d has valid SmartClaim"), *HullId, PhaseLabel, Pair.Key),
					Pair.Value.SmartClaim.IsValid());
				TestFalse(FString::Printf(TEXT("%s %s zero double-claim on SlotId %d"), *HullId, PhaseLabel, Pair.Value.SmartClaim.SlotId),
					SeenSlotIds.Contains(Pair.Value.SmartClaim.SlotId));
				SeenSlotIds.Add(Pair.Value.SmartClaim.SlotId);
			}
			TestEqual(FString::Printf(TEXT("%s %s Registry.ActiveClaimCount matches ledger"), *HullId, PhaseLabel),
				Registry.ActiveClaimCount(), ActiveClaims.Num());
		};

		// --- State A: Docked / Landed on Starport Pad ---
		SpaceCrewOps::FShipOperationalTelemetry DockedTel;
		DockedTel.bLanded = true;
		SpaceCrewOps::PlanAndClaimCrewOperations(Kind, ShipXf, DockedTel, Roster, Registry, ActiveClaims);
		TestEqual(FString::Printf(TEXT("%s Docked: all 6 crew assigned"), *HullId), ActiveClaims.Num(), Roster.Num());
		VerifyUniqueClaims(TEXT("Docked"));

		const SpaceCrewOps::FCrewStationAssignment* DockPilot = ActiveClaims.Find(PilotId);
		const SpaceCrewOps::FCrewStationAssignment* DockEng = ActiveClaims.Find(EngId);
		const SpaceCrewOps::FCrewStationAssignment* DockSec = ActiveClaims.Find(SecId);
		const SpaceCrewOps::FCrewStationAssignment* DockQm = ActiveClaims.Find(QmId);
		TestTrue(FString::Printf(TEXT("%s Docked: pilot at helm standby"), *HullId),
			DockPilot != nullptr && DockPilot->bIsPilotHelm && DockPilot->Urgency == SpaceCrewOps::ECrewMovementUrgency::WalkRelaxed);
		TestTrue(FString::Printf(TEXT("%s Docked: engineer at diagnostics workbench/console"), *HullId),
			DockEng != nullptr && (DockEng->SmartClaim.SlotKindMask & (ESpaceSmartSlotKind::StandWorkbenchRepair | ESpaceSmartSlotKind::StandConsoleOperate)) != 0u);
		TestTrue(FString::Printf(TEXT("%s Docked: security at ramp inspection button"), *HullId),
			DockSec != nullptr && (DockSec->SmartClaim.SlotKindMask & ESpaceSmartSlotKind::StandButtonPress) != 0u);
		TestTrue(FString::Printf(TEXT("%s Docked: quartermaster at cargo bay check"), *HullId),
			DockQm != nullptr && (DockQm->SmartClaim.SlotKindMask & ESpaceSmartSlotKind::StandCratePickupDrop) != 0u);

		// --- State B: In-Flight Cruise (plus 20 s engineer patrol rotation & player-at-helm yield) ---
		SpaceCrewOps::FShipOperationalTelemetry CruiseTel;
		CruiseTel.bLanded = false;
		CruiseTel.SimTimeSec = 2.0;
		SpaceCrewOps::PlanAndClaimCrewOperations(Kind, ShipXf, CruiseTel, Roster, Registry, ActiveClaims);
		VerifyUniqueClaims(TEXT("Cruise_T0"));

		const SpaceCrewOps::FCrewStationAssignment* CruisePilot = ActiveClaims.Find(PilotId);
		const SpaceCrewOps::FCrewStationAssignment* CruiseNav = ActiveClaims.Find(NavId);
		const SpaceCrewOps::FCrewStationAssignment* CruiseEng0 = ActiveClaims.Find(EngId);
		TestTrue(FString::Printf(TEXT("%s Cruise: pilot holds SitPilotHelm"), *HullId),
			CruisePilot != nullptr && CruisePilot->bIsPilotHelm);
		TestTrue(FString::Printf(TEXT("%s Cruise: navigator at secondary bridge seat/console"), *HullId),
			CruiseNav != nullptr && (CruiseNav->SmartClaim.SlotKindMask & (ESpaceSmartSlotKind::SitEngineeringChair | ESpaceSmartSlotKind::StandConsoleOperate)) != 0u);
		const int32 EngPhase0 = CruiseEng0 ? CruiseEng0->PatrolPhase : -1;
		const int32 EngSlot0 = CruiseEng0 ? CruiseEng0->SmartClaim.SlotId : INDEX_NONE;

		// Advance past 20 s patrol cadence -> engineer cleanly rotates station without leaking old slot.
		CruiseTel.SimTimeSec = 26.0;
		SpaceCrewOps::PlanAndClaimCrewOperations(Kind, ShipXf, CruiseTel, Roster, Registry, ActiveClaims);
		VerifyUniqueClaims(TEXT("Cruise_T26"));
		const SpaceCrewOps::FCrewStationAssignment* CruiseEng1 = ActiveClaims.Find(EngId);
		TestTrue(FString::Printf(TEXT("%s Cruise: engineer patrol phase rotates after 20s"), *HullId),
			CruiseEng1 != nullptr && CruiseEng1->PatrolPhase != EngPhase0 && CruiseEng1->SmartClaim.SlotId != EngSlot0);

		// Player sits at pilot helm -> NPC pilot yields SitPilotHelm cleanly to avoid double-seating/MFD occlusion.
		CruiseTel.bPlayerAtHelm = true;
		SpaceCrewOps::PlanAndClaimCrewOperations(Kind, ShipXf, CruiseTel, Roster, Registry, ActiveClaims);
		VerifyUniqueClaims(TEXT("Cruise_PlayerAtHelm"));
		const SpaceCrewOps::FCrewStationAssignment* YieldPilot = ActiveClaims.Find(PilotId);
		TestTrue(FString::Printf(TEXT("%s Cruise: NPC pilot yields helm when player seated"), *HullId),
			YieldPilot != nullptr && !YieldPilot->bIsPilotHelm);

		// --- State C: Red Alert / Active Combat ---
		SpaceCrewOps::FShipOperationalTelemetry RedTel;
		RedTel.bLanded = false;
		RedTel.bHostileCombatNear = true;
		RedTel.bActionStations = true;
		RedTel.bPlayerAtHelm = false;
		SpaceCrewOps::PlanAndClaimCrewOperations(Kind, ShipXf, RedTel, Roster, Registry, ActiveClaims);
		VerifyUniqueClaims(TEXT("RedAlert"));

		const SpaceCrewOps::FCrewStationAssignment* RedGunner = ActiveClaims.Find(GunId);
		const SpaceCrewOps::FCrewStationAssignment* RedPilot = ActiveClaims.Find(PilotId);
		const SpaceCrewOps::FCrewStationAssignment* RedEng = ActiveClaims.Find(EngId);
		TestTrue(FString::Printf(TEXT("%s RedAlert: gunner claims SitTurretGunner with JogSprint"), *HullId),
			RedGunner != nullptr
			&& (RedGunner->SmartClaim.SlotKindMask & ESpaceSmartSlotKind::SitTurretGunner) != 0u
			&& RedGunner->Urgency == SpaceCrewOps::ECrewMovementUrgency::JogSprint);
		TestTrue(FString::Printf(TEXT("%s RedAlert: pilot holds SitPilotHelm with JogSprint"), *HullId),
			RedPilot != nullptr && RedPilot->bIsPilotHelm && RedPilot->Urgency == SpaceCrewOps::ECrewMovementUrgency::JogSprint);
		TestTrue(FString::Printf(TEXT("%s RedAlert: engineer urgent WalkBrisk"), *HullId),
			RedEng != nullptr && RedEng->Urgency == SpaceCrewOps::ECrewMovementUrgency::WalkBrisk);
		TestTrue(TEXT("JogSprint speed > WalkBrisk > WalkRelaxed"),
			SpaceCrewOps::MovementSpeedMpsForUrgency(SpaceCrewOps::ECrewMovementUrgency::JogSprint)
				> SpaceCrewOps::MovementSpeedMpsForUrgency(SpaceCrewOps::ECrewMovementUrgency::WalkBrisk)
			&& SpaceCrewOps::MovementSpeedMpsForUrgency(SpaceCrewOps::ECrewMovementUrgency::WalkBrisk)
				> SpaceCrewOps::MovementSpeedMpsForUrgency(SpaceCrewOps::ECrewMovementUrgency::WalkRelaxed));
		TestEqual(TEXT("JogSprint maps to Jog overlay"),
			static_cast<uint8>(SpaceCrewOps::LocomotionOverlayForUrgency(SpaceCrewOps::ECrewMovementUrgency::JogSprint)),
			static_cast<uint8>(ESpaceLocomotionOverlay::Jog));
		TestEqual(TEXT("WalkBrisk maps to BriskWalk overlay"),
			static_cast<uint8>(SpaceCrewOps::LocomotionOverlayForUrgency(SpaceCrewOps::ECrewMovementUrgency::WalkBrisk)),
			static_cast<uint8>(ESpaceLocomotionOverlay::BriskWalk));

		// --- State D: Damage Control / Overheat Response ---
		SpaceCrewOps::FShipOperationalTelemetry DmgTel;
		DmgTel.bLanded = false;
		DmgTel.bHostileCombatNear = true;
		DmgTel.PowerHealth = 0.52f;
		DmgTel.MaxSubsystemHeat = 0.86f;
		SpaceCrewOps::PlanAndClaimCrewOperations(Kind, ShipXf, DmgTel, Roster, Registry, ActiveClaims);
		VerifyUniqueClaims(TEXT("DamageControl"));

		const SpaceCrewOps::FCrewStationAssignment* DmgEng = ActiveClaims.Find(EngId);
		TestTrue(FString::Printf(TEXT("%s DamageControl: engineer sprints to repair workbench/console"), *HullId),
			DmgEng != nullptr
			&& DmgEng->bIsDamageControlRepair
			&& DmgEng->Urgency == SpaceCrewOps::ECrewMovementUrgency::JogSprint
			&& (DmgEng->SmartClaim.SlotKindMask & (ESpaceSmartSlotKind::StandWorkbenchRepair | ESpaceSmartSlotKind::StandConsoleOperate)) != 0u);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceShipCrewWalkInV7DeckSafetyTest, "SpaceGame.ShipCrewOperations.WalkInV7DeckSafetyAndRelease", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceShipCrewWalkInV7DeckSafetyTest::RunTest(const FString& Parameters)
{
	SpaceShips::LoadBuilt();

	// All 6 primary walk-in V7 hulls (+ Kestrel V7 walkable gunship) verified under rotated world transforms.
	const TArray<FString> WalkInV7Hulls = {
		TEXT("wyvern_v7"),
		TEXT("halcyon_v7"),
		TEXT("sovereign_v7"),
		TEXT("foundry_v7"),
		TEXT("nightjar_v7"),
		TEXT("bastion_v7"),
		TEXT("kestrel_v7"),
	};

	const FTransform RotatedShipXf(FRotator(7.0, 35.0, -4.0), FVector(12000.0, -8500.0, 4200.0), FVector::OneVector);

	for (const FString& HullId : WalkInV7Hulls)
	{
		TestTrue(FString::Printf(TEXT("%s loaded"), *HullId), SpaceShips::Has(HullId));
		if (!SpaceShips::Has(HullId))
		{
			continue;
		}
		const FSpaceShipClass& Kind = SpaceShips::Class(HullId);
		TestTrue(FString::Printf(TEXT("%s is walk-in with >= 4 compartments"), *HullId),
			Kind.bWalkIn && Kind.Compartments.Num() >= 4);

		// Halcyon 2-story atrium safety: mezzanine floor (Z=3.2 m) must never snap down to lower engineering Z=0.0 m.
		if (HullId == TEXT("halcyon_v7"))
		{
			int32 MezzRoom = INDEX_NONE;
			double MezzDeckZ = -99.0;
			const FVector ClampedMezz = SpaceCrewOps::ClampPointToWalkableDeck(
				Kind, FVector(-5.0, 0.0, 3.2), INDEX_NONE, MezzRoom, MezzDeckZ);
			TestTrue(TEXT("halcyon_v7 mezzanine Z=3.2 preserved without dropping to 0.0"),
				FMath::IsNearlyEqual(ClampedMezz.Z, 3.2, 0.05) && FMath::IsNearlyEqual(MezzDeckZ, 3.2, 0.05));
		}

		FSpaceSmartObjectRegistry Registry;
		TestTrue(FString::Printf(TEXT("%s registry load"), *HullId),
			SpaceCrewOps::LoadRegistryWithShipStationsForTest(Registry));
		const FName SiteKey(*FString::Printf(TEXT("deck_safety_%s"), *HullId));
		SpaceCrewOps::RegisterOperationalStationsForClass(
			Kind, RotatedShipXf, SiteKey, Registry, /*bIncludeCoreBridgeStations=*/true);

		TArray<SpaceCrewOps::FCrewRosterMember> Roster = {
			MakeTestCrewMember(1001, TEXT("Pilot One"), FSpaceCrew::ERole::Pilot, 2, Kind.StandBySeatM),
			MakeTestCrewMember(1002, TEXT("Eng One"), FSpaceCrew::ERole::Engineer, 3, Kind.StandBySeatM),
			MakeTestCrewMember(1003, TEXT("Gunner One"), FSpaceCrew::ERole::Gunner, 2, Kind.StandBySeatM),
			MakeTestCrewMember(1004, TEXT("Nav One"), FSpaceCrew::ERole::Navigator, 2, Kind.StandBySeatM),
			MakeTestCrewMember(1005, TEXT("Sec One"), FSpaceCrew::ERole::Security, 1, Kind.StandBySeatM),
		};

		TMap<int32, SpaceCrewOps::FCrewStationAssignment> ActiveClaims;

		// Cycle all 4 alert states and verify exact deck floor Z & bulkhead containment on every hull.
		SpaceCrewOps::FShipOperationalTelemetry States[4];
		States[0].bLanded = true;                            // Docked
		States[1].bLanded = false;                           // Cruise
		States[2].bLanded = false; States[2].bActionStations = true; // RedAlert
		States[3].bLanded = false; States[3].HullLevel = 0.55f;      // DamageControl

		for (int32 StateIdx = 0; StateIdx < 4; ++StateIdx)
		{
			SpaceCrewOps::PlanAndClaimCrewOperations(Kind, RotatedShipXf, States[StateIdx], Roster, Registry, ActiveClaims);
			TestEqual(FString::Printf(TEXT("%s state %d all 5 crew claimed"), *HullId, StateIdx),
				ActiveClaims.Num(), Roster.Num());
			TestEqual(FString::Printf(TEXT("%s state %d registry claim count exact"), *HullId, StateIdx),
				Registry.ActiveClaimCount(), ActiveClaims.Num());

			TSet<int32> UsedSlotIds;
			for (const TPair<int32, SpaceCrewOps::FCrewStationAssignment>& Pair : ActiveClaims)
			{
				const SpaceCrewOps::FCrewStationAssignment& Assign = Pair.Value;
				TestFalse(FString::Printf(TEXT("%s state %d no double-claim on slot %d"), *HullId, StateIdx, Assign.SmartClaim.SlotId),
					UsedSlotIds.Contains(Assign.SmartClaim.SlotId));
				UsedSlotIds.Add(Assign.SmartClaim.SlotId);

				TestTrue(FString::Printf(TEXT("%s state %d valid compartment index"), *HullId, StateIdx),
					Kind.Compartments.IsValidIndex(Assign.CompartmentIndex));
				if (Kind.Compartments.IsValidIndex(Assign.CompartmentIndex))
				{
					const FBox& RoomBox = Kind.Compartments[Assign.CompartmentIndex].Box;
					TestTrue(FString::Printf(TEXT("%s state %d StandShipM inside XY bulkhead bounds"), *HullId, StateIdx),
						Assign.StandShipM.X >= RoomBox.Min.X - 0.01 && Assign.StandShipM.X <= RoomBox.Max.X + 0.01
						&& Assign.StandShipM.Y >= RoomBox.Min.Y - 0.01 && Assign.StandShipM.Y <= RoomBox.Max.Y + 0.01);
					TestTrue(FString::Printf(TEXT("%s state %d StandShipM.Z matches exact deck floor %.2f (got %.2f)"), *HullId, StateIdx, RoomBox.Min.Z, Assign.StandShipM.Z),
						FMath::IsNearlyEqual(Assign.StandShipM.Z, RoomBox.Min.Z, 0.02));
					if (Assign.bSeatedStation)
					{
						TestTrue(FString::Printf(TEXT("%s state %d SeatShipM.Z preserves dais height [%.2f, %.2f] (got %.2f)"), *HullId, StateIdx, RoomBox.Min.Z, RoomBox.Min.Z + 0.65, Assign.SeatShipM.Z),
							Assign.SeatShipM.Z >= RoomBox.Min.Z - 0.02 && Assign.SeatShipM.Z <= RoomBox.Min.Z + 0.67);
					}
				}
			}
		}

		// Verify clean release on crew DEATH / DOWNED (bActive = false) -> slot freed & re-claimable.
		const int32 DeadEngSlotId = ActiveClaims.FindChecked(1002).SmartClaim.SlotId;
		Roster[1].bActive = false;
		SpaceCrewOps::PlanAndClaimCrewOperations(Kind, RotatedShipXf, States[3], Roster, Registry, ActiveClaims);
		TestFalse(TEXT("dead engineer removed from ActiveClaims"), ActiveClaims.Contains(1002));
		TestEqual(TEXT("registry active claim count decremented on death"), Registry.ActiveClaimCount(), 4);
		FSpaceSmartObjectClaim ReclaimedSlot;
		TestTrue(FString::Printf(TEXT("%s dead engineer slot %d cleanly re-claimable"), *HullId, DeadEngSlotId),
			Registry.ClaimSlotById(DeadEngSlotId, 9999, ReclaimedSlot, /*bForPlayer=*/false));
		TestTrue(TEXT("temp probe release succeeds"), Registry.ReleaseClaim(ReclaimedSlot.ClaimHandle, 9999));

		// Verify clean release on DISEMBARKATION (removed from roster).
		Roster.RemoveAt(4); // Sec One disembarks
		SpaceCrewOps::PlanAndClaimCrewOperations(Kind, RotatedShipXf, States[2], Roster, Registry, ActiveClaims);
		TestFalse(TEXT("disembarked security removed from ActiveClaims"), ActiveClaims.Contains(1005));
		TestEqual(TEXT("registry active claim count == 3 after disembark"), Registry.ActiveClaimCount(), 3);

		// Verify clean release on ROLE SWITCH (Nav One reassigned to Engineer during DamageControl).
		const int32 OldNavSlotId = ActiveClaims.FindChecked(1004).SmartClaim.SlotId;
		Roster[3].Role = static_cast<int32>(FSpaceCrew::ERole::Engineer);
		SpaceCrewOps::PlanAndClaimCrewOperations(Kind, RotatedShipXf, States[3], Roster, Registry, ActiveClaims);
		const SpaceCrewOps::FCrewStationAssignment& SwitchedNav = ActiveClaims.FindChecked(1004);
		TestTrue(FString::Printf(TEXT("%s role-switched crew claimed DamageControl repair slot"), *HullId),
			SwitchedNav.bIsDamageControlRepair && SwitchedNav.SmartClaim.SlotId != OldNavSlotId);
		TestEqual(TEXT("zero leaked claims after role switch"), Registry.ActiveClaimCount(), ActiveClaims.Num());

		// Full crew evacuation -> zero lingering claims in registry.
		TArray<SpaceCrewOps::FCrewRosterMember> EmptyRoster;
		SpaceCrewOps::PlanAndClaimCrewOperations(Kind, RotatedShipXf, States[0], EmptyRoster, Registry, ActiveClaims);
		TestEqual(FString::Printf(TEXT("%s empty roster -> 0 ledger claims"), *HullId), ActiveClaims.Num(), 0);
		TestEqual(FString::Printf(TEXT("%s empty roster -> 0 registry claims"), *HullId), Registry.ActiveClaimCount(), 0);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceShipCrewBoundedRepairBonusTest, "SpaceGame.ShipCrewOperations.BoundedRepairBonus", EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceShipCrewBoundedRepairBonusTest::RunTest(const FString& Parameters)
{
	TMap<int32, SpaceCrewOps::FCrewStationAssignment> Assignments;
	TMap<int32, bool> Arrived;
	TMap<int32, int32> Skills;

	auto AddEngineerAssign = [&](const int32 Cid, const int32 Skill, const bool bArrived)
	{
		SpaceCrewOps::FCrewStationAssignment Assign;
		Assign.ClaimantId = Cid;
		Assign.AlertState = SpaceCrewOps::EShipOperationalAlert::DamageControl;
		Assign.bIsDamageControlRepair = true;
		Assign.SmartClaim.ClaimHandle = Cid;
		Assign.SmartClaim.SlotId = Cid;
		Assignments.Add(Cid, Assign);
		Arrived.Add(Cid, bArrived);
		Skills.Add(Cid, Skill);
	};

	AddEngineerAssign(1, 1, /*bArrived=*/true);

	SpaceCrewOps::FShipOperationalTelemetry DmgCool;
	DmgCool.PowerHealth = 0.55f;
	DmgCool.HullLevel = 0.85f;
	DmgCool.MaxSubsystemHeat = 0.40f;

	// 1. Strictly zero outside DamageControl.
	for (const SpaceCrewOps::EShipOperationalAlert NonDmg : {
		SpaceCrewOps::EShipOperationalAlert::Docked,
		SpaceCrewOps::EShipOperationalAlert::Cruise,
		SpaceCrewOps::EShipOperationalAlert::RedAlert })
	{
		const SpaceCrewOps::FCrewRepairBonusResult OffBonus = SpaceCrewOps::ComputeBoundedCrewRepairBonus(
			NonDmg, DmgCool, Assignments, Arrived, Skills);
		TestEqual(TEXT("non-DamageControl repair bonus == 0"), OffBonus.SubsystemRepairPerSec, 0.0f);
		TestEqual(TEXT("non-DamageControl cooling bonus == 0"), OffBonus.CoolingAssistPerSec, 0.0f);
		TestEqual(TEXT("non-DamageControl hull bonus == 0"), OffBonus.HullStabilizePerSec, 0.0f);
		TestEqual(TEXT("non-DamageControl active engineers == 0"), OffBonus.ActiveEngineersAtStations, 0);
	}

	// 2. Strictly zero when engineer has not arrived at station yet.
	Arrived[1] = false;
	const SpaceCrewOps::FCrewRepairBonusResult WalkingBonus = SpaceCrewOps::ComputeBoundedCrewRepairBonus(
		SpaceCrewOps::EShipOperationalAlert::DamageControl, DmgCool, Assignments, Arrived, Skills);
	TestEqual(TEXT("unarrived engineer bonus == 0"), WalkingBonus.SubsystemRepairPerSec, 0.0f);
	TestEqual(TEXT("unarrived engineer count == 0"), WalkingBonus.ActiveEngineersAtStations, 0);

	// 3. Single arrived engineer (skill 1) in DamageControl: exact bounded rate; cooling & hull only when triggered.
	Arrived[1] = true;
	const SpaceCrewOps::FCrewRepairBonusResult OneEngCool = SpaceCrewOps::ComputeBoundedCrewRepairBonus(
		SpaceCrewOps::EShipOperationalAlert::DamageControl, DmgCool, Assignments, Arrived, Skills);
	TestEqual(TEXT("1 arrived engineer count == 1"), OneEngCool.ActiveEngineersAtStations, 1);
	TestTrue(TEXT("1 arrived skill-1 engineer yields 0.016/s subsystem repair"),
		FMath::IsNearlyEqual(OneEngCool.SubsystemRepairPerSec, 0.016f, 0.0005f));
	TestEqual(TEXT("cool ship gets 0 cooling assist"), OneEngCool.CoolingAssistPerSec, 0.0f);
	TestEqual(TEXT("healthy hull >= 70% gets 0 hull stabilize"), OneEngCool.HullStabilizePerSec, 0.0f);

	SpaceCrewOps::FShipOperationalTelemetry DmgHotLowHull = DmgCool;
	DmgHotLowHull.MaxSubsystemHeat = 0.88f;
	DmgHotLowHull.HullLevel = 0.52f;
	const SpaceCrewOps::FCrewRepairBonusResult OneEngHot = SpaceCrewOps::ComputeBoundedCrewRepairBonus(
		SpaceCrewOps::EShipOperationalAlert::DamageControl, DmgHotLowHull, Assignments, Arrived, Skills);
	TestTrue(TEXT("overheated DamageControl gets positive bounded cooling assist"),
		OneEngHot.CoolingAssistPerSec > 0.0f && OneEngHot.CoolingAssistPerSec <= SpaceCrewOps::MaxTotalCoolingBonusPerSec);
	TestTrue(TEXT("hull < 70% DamageControl gets positive bounded hull stabilize"),
		OneEngHot.HullStabilizePerSec > 0.0f && OneEngHot.HullStabilizePerSec <= SpaceCrewOps::MaxTotalHullStabilizeBonusPerSec);

	// 4. Stacking 6 veteran (skill 3) engineers NEVER exceeds strict hard caps!
	for (int32 Id = 2; Id <= 6; ++Id)
	{
		AddEngineerAssign(Id, 3, /*bArrived=*/true);
	}
	Skills[1] = 3;
	const SpaceCrewOps::FCrewRepairBonusResult SixVets = SpaceCrewOps::ComputeBoundedCrewRepairBonus(
		SpaceCrewOps::EShipOperationalAlert::DamageControl, DmgHotLowHull, Assignments, Arrived, Skills);
	TestEqual(TEXT("6 arrived veteran engineers counted"), SixVets.ActiveEngineersAtStations, 6);
	TestTrue(TEXT("stacked subsystem repair strictly <= MaxTotalSubsystemRepairBonusPerSec (0.045/s)"),
		SixVets.SubsystemRepairPerSec > OneEngHot.SubsystemRepairPerSec
		&& SixVets.SubsystemRepairPerSec <= SpaceCrewOps::MaxTotalSubsystemRepairBonusPerSec + 1.0e-5f);
	TestTrue(TEXT("stacked cooling strictly <= MaxTotalCoolingBonusPerSec (0.060/s)"),
		SixVets.CoolingAssistPerSec > OneEngHot.CoolingAssistPerSec
		&& SixVets.CoolingAssistPerSec <= SpaceCrewOps::MaxTotalCoolingBonusPerSec + 1.0e-5f);
	TestTrue(TEXT("stacked hull stabilize strictly <= MaxTotalHullStabilizeBonusPerSec (0.015/s)"),
		SixVets.HullStabilizePerSec > OneEngHot.HullStabilizePerSec
		&& SixVets.HullStabilizePerSec <= SpaceCrewOps::MaxTotalHullStabilizeBonusPerSec + 1.0e-5f);

	return true;
}

#endif
