// A fight aboard a ship: the ship's company holding her against boarders, and the boarders' own party.
//
// Two minds, one for each side, give everyone aboard a duty (FDuty) twice a second; each person carries theirs out
// with their own reflexes (shooting what they see, patching themself up, keeping behind a doorway's edge). The
// ship's company goes by the captain's standing order (Y) or, by default, the senior hand's own judgement: hold the
// first doorway between the boarders and the bridge, hunt them once there are enough to, the unarmed out of it, the
// downed tended and those who give up taken. The boarders' party has a leader and something it came for (her bridge,
// her hold, her machinery): it stacks up at doors and goes through together, does what it came to do, and breaks
// when it has lost too many, some giving up and the rest making for the way they came in.

#include "SpaceCrewRoutine.h"
#include "SpaceCrewTake.h"
#include "SpaceDownedPose.h"
#include "SpaceSite.h"

#include "Components/CapsuleComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/FileHelper.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceAnimInstance.h"
#include "SpaceBattle.h"
#include "SpaceFallComponent.h"
#include "SpaceFightActs.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceLog.h"
#include "SpaceMenu.h"
#include "SpaceMetaHuman.h"
#include "SpaceShip.h"
#include "SpaceWarship.h"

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

namespace SpaceCrewOps
{
	namespace Internal
	{
		static constexpr const TCHAR* PartPilotHelm = TEXT("ship_station_pilot_helm");
		static constexpr const TCHAR* PartEngChair = TEXT("ship_station_engineering_chair");
		static constexpr const TCHAR* PartTurretGunner = TEXT("ship_station_turret_gunner");
		static constexpr const TCHAR* PartWorkbenchRepair = TEXT("mkh_armor_workbench_station");
		static constexpr const TCHAR* PartConsoleOperate = TEXT("mk_int_tactical_console");
		static constexpr const TCHAR* PartCargoCrate = TEXT("mku_metal_milk_crate_stack_1m");
		static constexpr const TCHAR* PartRampInspect = TEXT("mkvm_armored_service_door_intercom_3m");

		struct FShipRuntimeOpsLedger
		{
			FString ClassId;
			FName OpsSiteKey = NAME_None;
			FTransform LastOpsRegisterXf = FTransform::Identity;
			EShipOperationalAlert LastAlert = EShipOperationalAlert::Docked;
			bool bHasAlertSample = false;
			double DamageCalledAt = -1.e9; // world seconds
			int32 DamageCalls = 0;
			TMap<int32, FCrewStationAssignment> ActiveClaims;
			TMap<int32, TWeakObjectPtr<ASpaceNpc>> ClaimedNpcById;
		};

		TMap<TWeakObjectPtr<ASpaceShip>, FShipRuntimeOpsLedger>& GetShipOpsLedgers()
		{
			static TMap<TWeakObjectPtr<ASpaceShip>, FShipRuntimeOpsLedger> Ledgers;
			return Ledgers;
		}

		void PruneStaleShipLedgers()
		{
			TMap<TWeakObjectPtr<ASpaceShip>, FShipRuntimeOpsLedger>& Ledgers = GetShipOpsLedgers();
			for (auto It = Ledgers.CreateIterator(); It; ++It)
			{
				if (!It.Key().IsValid())
				{
					It.RemoveCurrent();
				}
			}
		}

		FTransform MakeLocalSlotWorldXf(
			const FTransform& ShipWorldXf,
			const FVector& OriginShipM,
			const FVector& FacingShip)
		{
			const FVector FlatFace = FVector(FacingShip.X, FacingShip.Y, 0.0).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			const FQuat LocalRot = FRotationMatrix::MakeFromXZ(FlatFace, FVector::UpVector).ToQuat();
			const FTransform LocalSlotXf(LocalRot, OriginShipM * 100.0, FVector::OneVector);
			const FTransform UnscaledShipXf(ShipWorldXf.GetRotation(), ShipWorldXf.GetLocation(), FVector::OneVector);
			return LocalSlotXf * UnscaledShipXf;
		}

		FVector WorldCmToShipM(const FTransform& ShipWorldXf, const FVector& WorldCm)
		{
			const FTransform UnscaledShipXf(ShipWorldXf.GetRotation(), ShipWorldXf.GetLocation(), FVector::OneVector);
			return UnscaledShipXf.InverseTransformPosition(WorldCm) * 0.01;
		}

		FVector WorldDirToShip(const FTransform& ShipWorldXf, const FVector& WorldDir)
		{
			const FVector ShipDir = ShipWorldXf.GetRotation().UnrotateVector(WorldDir);
			return FVector(ShipDir.X, ShipDir.Y, 0.0).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		}

		bool IsPilotPost(const FString& Name, const FString& Role)
		{
			const FString NameLow = Name.ToLower();
			const FString RoleLow = Role.ToLower();
			if (NameLow.Contains(TEXT("copilot")) || RoleLow.Contains(TEXT("copilot")))
			{
				return false;
			}
			return RoleLow == TEXT("pilot") || NameLow == TEXT("pilot") || NameLow.Contains(TEXT("helm"));
		}

		bool IsTurretOrWeaponsPost(const FString& Name, const FString& Role)
		{
			const FString NameLow = Name.ToLower();
			const FString RoleLow = Role.ToLower();
			return RoleLow.Contains(TEXT("gunner"))
				|| RoleLow.Contains(TEXT("weapon"))
				|| RoleLow.Contains(TEXT("turret"))
				|| NameLow.Contains(TEXT("gunner"))
				|| NameLow.Contains(TEXT("weapon"))
				|| NameLow.Contains(TEXT("turret"))
				|| NameLow.Contains(TEXT("laser"));
		}

		TSharedRef<FJsonValueObject> MakeTestStationPropJson(
			const TCHAR* InPartId,
			const TCHAR* InFamily,
			const TCHAR* InSlotName,
			const TCHAR* InSlotKind,
			const TCHAR* InAnimPath,
			const FVector& InEntryM,
			const FVector& InSeatM,
			const FVector& InHandM)
		{
			auto MakeVec3 = [](const FVector& V)
			{
				TArray<TSharedPtr<FJsonValue>> Arr;
				Arr.Reserve(3);
				Arr.Add(MakeShared<FJsonValueNumber>(V.X));
				Arr.Add(MakeShared<FJsonValueNumber>(V.Y));
				Arr.Add(MakeShared<FJsonValueNumber>(V.Z));
				return Arr;
			};

			TSharedRef<FJsonObject> SlotObj = MakeShared<FJsonObject>();
			SlotObj->SetStringField(TEXT("slot_name"), InSlotName);
			SlotObj->SetStringField(TEXT("slot_kind"), InSlotKind);
			SlotObj->SetStringField(TEXT("contextual_anim"), InAnimPath);
			SlotObj->SetArrayField(TEXT("entry_stand_local_m"), MakeVec3(InEntryM));
			SlotObj->SetArrayField(TEXT("seat_hip_local_m"), MakeVec3(InSeatM));
			SlotObj->SetArrayField(TEXT("facing_local"), MakeVec3(FVector::ForwardVector));
			SlotObj->SetArrayField(TEXT("hand_ik_target_local_m"), MakeVec3(InHandM));
			SlotObj->SetBoolField(TEXT("allow_player"), true);
			SlotObj->SetBoolField(TEXT("allow_npc"), true);
			SlotObj->SetNumberField(TEXT("vertical_slice_tier"), 1.0);

			TArray<TSharedPtr<FJsonValue>> SlotsArr;
			SlotsArr.Add(MakeShared<FJsonValueObject>(SlotObj));

			TSharedRef<FJsonObject> PropObj = MakeShared<FJsonObject>();
			PropObj->SetStringField(TEXT("part_id"), InPartId);
			PropObj->SetStringField(TEXT("family"), InFamily);
			PropObj->SetNumberField(TEXT("vertical_slice_tier"), 1.0);
			PropObj->SetArrayField(TEXT("slots"), SlotsArr);
			return MakeShared<FJsonValueObject>(PropObj);
		}

		FVector RoomAnchorM(const FSpaceShipClass& Kind, const int32 RoomIdx, const FVector& OffsetFrac = FVector::ZeroVector)
		{
			if (!Kind.Compartments.IsValidIndex(RoomIdx))
			{
				return Kind.StandBySeatM;
			}
			const FBox& Box = Kind.Compartments[RoomIdx].Box;
			const FVector Center = Box.GetCenter();
			const FVector Extent = Box.GetExtent();
			int32 UnusedRoom = INDEX_NONE;
			double UnusedDeckZ = 0.0;
			return ClampPointToWalkableDeck(
				Kind,
				FVector(Center.X + Extent.X * OffsetFrac.X, Center.Y + Extent.Y * OffsetFrac.Y, Box.Min.Z),
				RoomIdx,
				UnusedRoom,
				UnusedDeckZ);
		}

		FName SlotKindNameFromMask(const uint32 Mask)
		{
			if ((Mask & ESpaceSmartSlotKind::SitPilotHelm) != 0u)        return SpaceNpcSlotIds::SitPilotHelm();
			if ((Mask & ESpaceSmartSlotKind::SitTurretGunner) != 0u)     return FName(TEXT("sit_turret_gunner"));
			if ((Mask & ESpaceSmartSlotKind::SitEngineeringChair) != 0u) return SpaceNpcSlotIds::SitEngineeringChair();
			if ((Mask & ESpaceSmartSlotKind::StandWorkbenchRepair) != 0u)return SpaceNpcSlotIds::StandWorkbenchRepair();
			if ((Mask & ESpaceSmartSlotKind::StandConsoleOperate) != 0u) return SpaceNpcSlotIds::StandConsoleOperate();
			if ((Mask & ESpaceSmartSlotKind::StandCratePickupDrop) != 0u)return SpaceNpcSlotIds::StandCratePickupDrop();
			if ((Mask & ESpaceSmartSlotKind::StandButtonPress) != 0u)    return SpaceNpcSlotIds::StandButtonPress();
			if ((Mask & ESpaceSmartSlotKind::LieBunkSleep) != 0u)        return SpaceNpcSlotIds::LieBunkSleep();
			return NAME_None;
		}

		int32 MatchShipStationIndex(const FSpaceShipClass& Kind, const FCrewStationAssignment& Assign)
		{
			if (Assign.bIsPilotHelm)
			{
				return 0;
			}
			int32 BestIdx = 0;
			double BestDistSq = 1.0e12;
			for (int32 Idx = 0; Idx < Kind.Posts.Num(); ++Idx)
			{
				const FVector RefM = Kind.Posts[Idx].bSeat ? Kind.Posts[Idx].SeatM : Kind.Posts[Idx].AtM;
				const double DistSq = FVector::DistSquared(RefM, Assign.SeatShipM);
				if (DistSq < BestDistSq)
				{
					BestDistSq = DistSq;
					BestIdx = Idx;
				}
			}
			return BestIdx;
		}
	}

	int32 MakeCrewClaimantId(const FString& CrewName, const int32 PersonId)
	{
		if (PersonId >= 0)
		{
			return 200000 + PersonId;
		}
		const uint32 NameHash = GetTypeHash(CrewName) & 0x00FFFFFFu;
		return 500000 + static_cast<int32>(NameHash);
	}

	EShipOperationalAlert EvaluateAlertState(const FShipOperationalTelemetry& Telemetry)
	{
		const bool bCriticalIntegrity =
			Telemetry.bHasFire
			|| Telemetry.bHasBreach
			|| Telemetry.HullLevel < DamageIntegrityThreshold
			// (A shield is empty too when the plant has been off or it has just been fitted: only in a fight does that mean somebody hits her.)
			|| (Telemetry.ShieldLevel < DamageIntegrityThreshold && (Telemetry.bActionStations || Telemetry.bBoardersAboard || Telemetry.bHostileCombatNear))
			|| Telemetry.PowerHealth < DamageIntegrityThreshold
			|| Telemetry.CoolerHealth < DamageIntegrityThreshold
			|| Telemetry.WorstSubsystemHealth < DamageIntegrityThreshold;
		const bool bOverheated =
			Telemetry.MaxSubsystemHeat >= OverheatThreshold
			|| Telemetry.CoreHeat >= OverheatThreshold;
		if (bCriticalIntegrity || bOverheated)
		{
			return EShipOperationalAlert::DamageControl;
		}
		if (Telemetry.bActionStations || Telemetry.bBoardersAboard || Telemetry.bHostileCombatNear)
		{
			return EShipOperationalAlert::RedAlert;
		}
		return Telemetry.bLanded ? EShipOperationalAlert::Docked : EShipOperationalAlert::Cruise;
	}

	const TCHAR* AlertStateName(const EShipOperationalAlert State)
	{
		switch (State)
		{
		case EShipOperationalAlert::Docked:        return TEXT("Docked");
		case EShipOperationalAlert::Cruise:        return TEXT("Cruise");
		case EShipOperationalAlert::RedAlert:      return TEXT("RedAlert");
		case EShipOperationalAlert::DamageControl: return TEXT("DamageControl");
		default:                                   return TEXT("Docked");
		}
	}

	double MovementSpeedMpsForUrgency(const ECrewMovementUrgency Urgency)
	{
		switch (Urgency)
		{
		case ECrewMovementUrgency::JogSprint:   return JogSprintSpeedMps;
		case ECrewMovementUrgency::WalkBrisk:   return WalkBriskSpeedMps;
		case ECrewMovementUrgency::WalkRelaxed:
		default:                                return WalkRelaxedSpeedMps;
		}
	}

	ESpaceLocomotionOverlay LocomotionOverlayForUrgency(const ECrewMovementUrgency Urgency)
	{
		switch (Urgency)
		{
		case ECrewMovementUrgency::JogSprint:   return ESpaceLocomotionOverlay::Jog;
		case ECrewMovementUrgency::WalkBrisk:   return ESpaceLocomotionOverlay::BriskWalk;
		case ECrewMovementUrgency::WalkRelaxed:
		default:                                return ESpaceLocomotionOverlay::RelaxedWalk;
		}
	}

	int32 ResolveBridgeCompartment(const FSpaceShipClass& Kind)
	{
		for (int32 Idx = 0; Idx < Kind.Compartments.Num(); ++Idx)
		{
			if (Kind.Compartments[Idx].Name.Equals(TEXT("bridge"), ESearchCase::IgnoreCase))
			{
				return Idx;
			}
		}
		for (int32 Idx = 0; Idx < Kind.Compartments.Num(); ++Idx)
		{
			const FString Lower = Kind.Compartments[Idx].Name.ToLower();
			const bool bCommand = Lower.Contains(TEXT("bridge")) || Lower.Contains(TEXT("cockpit")) || Lower.Contains(TEXT("flight_deck"));
			const bool bPassage = Lower.Contains(TEXT("corridor")) || Lower.Contains(TEXT("lobby")) || Lower.Contains(TEXT("hall"));
			if (bCommand && !bPassage)
			{
				return Idx;
			}
		}
		const int32 SeatRoom = Kind.RoomOf(Kind.StandBySeatM + FVector(0.0, 0.0, 0.2));
		if (Kind.Compartments.IsValidIndex(SeatRoom))
		{
			return SeatRoom;
		}
		const int32 NamedBridge = Kind.RoomNamed(TEXT("bridge"));
		return Kind.Compartments.IsValidIndex(NamedBridge) ? NamedBridge : (Kind.Compartments.IsEmpty() ? INDEX_NONE : Kind.Compartments.Num() - 1);
	}

	int32 ResolveEngineeringCompartment(const FSpaceShipClass& Kind)
	{
		for (int32 Idx = 0; Idx < Kind.Compartments.Num(); ++Idx)
		{
			const FString Lower = Kind.Compartments[Idx].Name.ToLower();
			if (Lower.Contains(TEXT("engineering")) || Lower.Contains(TEXT("reactor")))
			{
				return Idx;
			}
		}
		for (const FSpacePostSpec& Post : Kind.Posts)
		{
			if (Post.Role.Equals(TEXT("engineer"), ESearchCase::IgnoreCase))
			{
				const int32 PostRoom = Kind.RoomOf(Post.AtM + FVector(0.0, 0.0, 0.2));
				if (Kind.Compartments.IsValidIndex(PostRoom))
				{
					return PostRoom;
				}
			}
		}
		for (const FSpaceBaySpec& Bay : Kind.Bays)
		{
			if (Bay.Kind == ESpaceBay::PowerPlant || Bay.Kind == ESpaceBay::Cooler || Bay.Kind == ESpaceBay::Engine)
			{
				const int32 BayRoom = Kind.RoomOf(Bay.StandM + FVector(0.0, 0.0, 0.2));
				if (Kind.Compartments.IsValidIndex(BayRoom))
				{
					return BayRoom;
				}
			}
		}
		const int32 NamedEng = Kind.RoomNamed(TEXT("engineering"));
		if (Kind.Compartments.IsValidIndex(NamedEng))
		{
			return NamedEng;
		}
		return Kind.Compartments.Num() > 1 ? 1 : (Kind.Compartments.IsEmpty() ? INDEX_NONE : 0);
	}

	int32 ResolveCargoOrBayCompartment(const FSpaceShipClass& Kind)
	{
		for (int32 Idx = 0; Idx < Kind.Compartments.Num(); ++Idx)
		{
			const FString Lower = Kind.Compartments[Idx].Name.ToLower();
			if (Lower.Contains(TEXT("cargo")) || Lower.Contains(TEXT("hangar")) || Lower.Contains(TEXT("drop_bay")) || Lower.Contains(TEXT("hold")))
			{
				return Idx;
			}
		}
		const int32 NamedCargo = Kind.RoomNamed(TEXT("cargo"));
		if (Kind.Compartments.IsValidIndex(NamedCargo))
		{
			return NamedCargo;
		}
		return ResolveEntryOrRampCompartment(Kind);
	}

	int32 ResolveEntryOrRampCompartment(const FSpaceShipClass& Kind)
	{
		if (Kind.Passes.IsValidIndex(Kind.EntryPass) && Kind.Compartments.IsValidIndex(Kind.Passes[Kind.EntryPass].Room[1]))
		{
			return Kind.Passes[Kind.EntryPass].Room[1];
		}
		for (int32 Idx = 0; Idx < Kind.Compartments.Num(); ++Idx)
		{
			const FString Lower = Kind.Compartments[Idx].Name.ToLower();
			if (Lower.Contains(TEXT("airlock")) || Lower.Contains(TEXT("ramp")) || Lower.Contains(TEXT("hangar")) || Lower.Contains(TEXT("drop_bay")))
			{
				return Idx;
			}
		}
		return Kind.Compartments.IsEmpty() ? INDEX_NONE : 0;
	}

	FVector ClampPointToWalkableDeck(
		const FSpaceShipClass& Kind,
		const FVector& CandidateShipM,
		const int32 PreferredRoomIdx,
		int32& OutRoomIdx,
		double& OutDeckFloorZM)
	{
		OutRoomIdx = INDEX_NONE;
		OutDeckFloorZM = CandidateShipM.Z;
		if (Kind.Compartments.IsEmpty())
		{
			return CandidateShipM;
		}

		// 1. Exact compartment containment check (lifting +0.15 m above deck floor).
		// On multi-story atriums (e.g., Halcyon 2-story engineering + mezzanine), pick the
		// containing compartment whose floor Z best matches CandidateShipM.Z so upper-deck crew
		// are never snapped down to the lower atrium floor.
		const FVector ProbeM = CandidateShipM + FVector(0.0, 0.0, 0.15);
		int32 BestContaining = INDEX_NONE;
		double BestContainingDz = 1.0e9;
		for (int32 Idx = 0; Idx < Kind.Compartments.Num(); ++Idx)
		{
			const FBox& Box = Kind.Compartments[Idx].Box;
			if (Box.IsInsideOrOn(ProbeM))
			{
				const double Dz = FMath::Abs(Box.Min.Z - CandidateShipM.Z);
				if (Dz < BestContainingDz)
				{
					BestContainingDz = Dz;
					BestContaining = Idx;
				}
			}
		}

		if (Kind.Compartments.IsValidIndex(BestContaining))
		{
			OutRoomIdx = BestContaining;
		}
		else if (Kind.Compartments.IsValidIndex(PreferredRoomIdx)
			&& FMath::Abs(Kind.Compartments[PreferredRoomIdx].Box.Min.Z - CandidateShipM.Z) < 1.15
			&& Kind.Compartments[PreferredRoomIdx].Box.ComputeSquaredDistanceToPoint(CandidateShipM) < (2.5 * 2.5))
		{
			OutRoomIdx = PreferredRoomIdx;
		}
		else
		{
			// 2. Nearest compartment, strongly preferring the same deck height.
			int32 BestSameDeck = INDEX_NONE;
			double BestSameDeckSq = 1.0e12;
			int32 BestAny = 0;
			double BestAnySq = 1.0e12;
			for (int32 Idx = 0; Idx < Kind.Compartments.Num(); ++Idx)
			{
				const FBox& Box = Kind.Compartments[Idx].Box;
				const double DistSq = Box.ComputeSquaredDistanceToPoint(CandidateShipM);
				if (DistSq < BestAnySq)
				{
					BestAnySq = DistSq;
					BestAny = Idx;
				}
				if (FMath::Abs(Box.Min.Z - CandidateShipM.Z) < 0.95 && DistSq < BestSameDeckSq)
				{
					BestSameDeckSq = DistSq;
					BestSameDeck = Idx;
				}
			}
			OutRoomIdx = BestSameDeck != INDEX_NONE ? BestSameDeck : BestAny;
		}

		const FBox& RoomBox = Kind.Compartments[OutRoomIdx].Box;
		const double MarginX = FMath::Min(0.45, (RoomBox.Max.X - RoomBox.Min.X) * 0.22);
		const double MarginY = FMath::Min(0.45, (RoomBox.Max.Y - RoomBox.Min.Y) * 0.22);
		OutDeckFloorZM = RoomBox.Min.Z;
		return FVector(
			FMath::Clamp(CandidateShipM.X, RoomBox.Min.X + MarginX, RoomBox.Max.X - MarginX),
			FMath::Clamp(CandidateShipM.Y, RoomBox.Min.Y + MarginY, RoomBox.Max.Y - MarginY),
			RoomBox.Min.Z);
	}

	bool LoadRegistryWithShipStationsForTest(FSpaceSmartObjectRegistry& OutRegistry)
	{
		TSharedPtr<FJsonObject> Root;
		FString RegistryText;
		const FString RegistryPath = FSpaceSmartObjectRegistry::ResolveDefaultRegistryPath();
		if (FFileHelper::LoadFileToString(RegistryText, *RegistryPath))
		{
			const TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(RegistryText);
			FJsonSerializer::Deserialize(Reader, Root);
		}
		if (!Root.IsValid())
		{
			Root = MakeShared<FJsonObject>();
		}

		TArray<TSharedPtr<FJsonValue>> PropsArr;
		const TArray<TSharedPtr<FJsonValue>>* ExistingProps = nullptr;
		if (Root->TryGetArrayField(TEXT("props"), ExistingProps) && ExistingProps != nullptr)
		{
			PropsArr = *ExistingProps;
		}

		PropsArr.Add(Internal::MakeTestStationPropJson(
			Internal::PartPilotHelm, TEXT("ship_pilot_helm"), TEXT("station_pilot"), TEXT("sit_pilot_helm"),
			TEXT("/Game/Animation/Contextual/CA_Sit_PilotHelm"),
			FVector(-0.85, 0.0, 0.0), FVector(0.0, 0.0, 0.48), FVector(0.42, 0.0, 0.76)));
		PropsArr.Add(Internal::MakeTestStationPropJson(
			Internal::PartEngChair, TEXT("ship_engineering_chair"), TEXT("station_engineering"), TEXT("sit_engineering_chair"),
			TEXT("/Game/Animation/Contextual/CA_Sit_EngineeringStation"),
			FVector(-0.78, 0.0, 0.0), FVector(0.0, 0.0, 0.48), FVector(0.44, 0.0, 0.80)));
		PropsArr.Add(Internal::MakeTestStationPropJson(
			Internal::PartTurretGunner, TEXT("ship_turret_seat"), TEXT("station_turret_gunner"), TEXT("sit_turret_gunner"),
			TEXT("/Game/Animation/Contextual/CA_Sit_TurretGunner"),
			FVector(-0.82, 0.0, 0.0), FVector(0.0, 0.0, 0.48), FVector(0.38, 0.0, 0.86)));

		Root->SetArrayField(TEXT("props"), PropsArr);
		return OutRegistry.LoadFromJsonObject(Root);
	}

	int32 RegisterOperationalStationsForClass(
		const FSpaceShipClass& Kind,
		const FTransform& ShipWorldXf,
		const FName OpsSiteKey,
		FSpaceSmartObjectRegistry& Registry,
		const bool bIncludeCoreBridgeStations)
	{
		if (OpsSiteKey == NAME_None)
		{
			return 0;
		}
		Registry.UnregisterSite(OpsSiteKey);

		int32 BucketId = 0;
		int32 TotalRegistered = 0;
		auto RegisterPropAtDeck = [&](const TCHAR* PartId, const FVector& RawOriginShipM, const FVector& FacingShip, const int32 PreferredRoomIdx, const bool bPreserveSeatDaisZ)
		{
			int32 ResolvedRoom = INDEX_NONE;
			double DeckZ = RawOriginShipM.Z;
			FVector OriginM = ClampPointToWalkableDeck(Kind, RawOriginShipM, PreferredRoomIdx, ResolvedRoom, DeckZ);
			if (bPreserveSeatDaisZ)
			{
				OriginM.Z = FMath::Clamp(RawOriginShipM.Z, DeckZ, DeckZ + 0.65);
			}
			const FTransform SlotXf = Internal::MakeLocalSlotWorldXf(ShipWorldXf, OriginM, FacingShip);
			TotalRegistered += Registry.RegisterSitePropInstance(OpsSiteKey, BucketId++, PartId, SlotXf, /*bModularYMirror=*/false);
		};

		const int32 BridgeRoom = ResolveBridgeCompartment(Kind);
		const int32 EngRoom = ResolveEngineeringCompartment(Kind);
		const int32 CargoRoom = ResolveCargoOrBayCompartment(Kind);
		const int32 EntryRoom = ResolveEntryOrRampCompartment(Kind);

		if (bIncludeCoreBridgeStations)
		{
			bool bRegisteredPilot = false;
			bool bRegisteredTurret = false;
			for (const FSpacePostSpec& Post : Kind.Posts)
			{
				const FVector AnchorM = Post.bSeat ? Post.SeatM : Post.AtM;
				const int32 PostRoom = Kind.RoomOf(Post.AtM + FVector(0.0, 0.0, 0.2));
				if (Internal::IsTurretOrWeaponsPost(Post.Name, Post.Role))
				{
					RegisterPropAtDeck(Internal::PartTurretGunner, AnchorM, Post.Faces, PostRoom, /*bPreserveSeatDaisZ=*/true);
					bRegisteredTurret = true;
				}
				else if (Internal::IsPilotPost(Post.Name, Post.Role))
				{
					RegisterPropAtDeck(Internal::PartPilotHelm, AnchorM, Post.Faces, PostRoom != INDEX_NONE ? PostRoom : BridgeRoom, /*bPreserveSeatDaisZ=*/true);
					bRegisteredPilot = true;
				}
				else
				{
					RegisterPropAtDeck(Internal::PartEngChair, AnchorM, Post.Faces, PostRoom, /*bPreserveSeatDaisZ=*/true);
				}
			}
			if (!bRegisteredPilot && Kind.bWalkIn)
			{
				RegisterPropAtDeck(Internal::PartPilotHelm, Kind.SeatM, FVector::ForwardVector, BridgeRoom, /*bPreserveSeatDaisZ=*/true);
			}
			if (!bRegisteredTurret && Kind.Turrets.Num() > 0)
			{
				const FVector TurretFallbackM = Internal::RoomAnchorM(Kind, BridgeRoom, FVector(-0.25, 0.35, 0.0));
				RegisterPropAtDeck(Internal::PartTurretGunner, TurretFallbackM, FVector::ForwardVector, BridgeRoom, /*bPreserveSeatDaisZ=*/false);
			}
		}

		// Engineering repair workbench & console stations (stand_workbench_repair + stand_console_operate) at exact engineering deck Z.
		const FVector EngWorkbenchA = Internal::RoomAnchorM(Kind, EngRoom, FVector(-0.22, -0.25, 0.0));
		RegisterPropAtDeck(Internal::PartWorkbenchRepair, EngWorkbenchA, FVector::ForwardVector, EngRoom, /*bPreserveSeatDaisZ=*/false);
		if (Kind.Compartments.IsValidIndex(EngRoom) && Kind.Compartments[EngRoom].Box.GetSize().GetMax() >= 7.0)
		{
			const FVector EngWorkbenchB = Internal::RoomAnchorM(Kind, EngRoom, FVector(0.24, 0.25, 0.0));
			RegisterPropAtDeck(Internal::PartWorkbenchRepair, EngWorkbenchB, -FVector::ForwardVector, EngRoom, /*bPreserveSeatDaisZ=*/false);
		}
		const FVector EngConsoleM = Internal::RoomAnchorM(Kind, EngRoom, FVector(0.18, -0.22, 0.0));
		RegisterPropAtDeck(Internal::PartConsoleOperate, EngConsoleM, FVector::RightVector, EngRoom, /*bPreserveSeatDaisZ=*/false);

		// Bridge / Ops standing console station (stand_console_operate) at exact bridge deck Z.
		const FVector BridgeConsoleM = Internal::RoomAnchorM(Kind, BridgeRoom, FVector(-0.30, 0.0, 0.0));
		RegisterPropAtDeck(Internal::PartConsoleOperate, BridgeConsoleM, FVector::ForwardVector, BridgeRoom, /*bPreserveSeatDaisZ=*/false);

		// Cargo / Hangar / Drop-bay cargo-check station (stand_crate_pickup_drop) at exact cargo deck Z.
		const FVector CargoCheckM = Internal::RoomAnchorM(Kind, CargoRoom, FVector(0.0, 0.20, 0.0));
		RegisterPropAtDeck(Internal::PartCargoCrate, CargoCheckM, -FVector::RightVector, CargoRoom, /*bPreserveSeatDaisZ=*/false);

		// Entry / Ramp pre-flight inspection station (stand_button_press) at exact entry deck Z.
		FVector RampAnchorM = Internal::RoomAnchorM(Kind, EntryRoom, FVector(-0.20, 0.0, 0.0));
		if (Kind.Passes.IsValidIndex(Kind.EntryPass))
		{
			RampAnchorM = Kind.Passes[Kind.EntryPass].MouthM[1] + Kind.Passes[Kind.EntryPass].IntoM[1] * 1.1;
		}
		RegisterPropAtDeck(Internal::PartRampInspect, RampAnchorM, FVector::ForwardVector, EntryRoom, /*bPreserveSeatDaisZ=*/false);

		return TotalRegistered;
	}

	void PlanAndClaimCrewOperations(
		const FSpaceShipClass& Kind,
		const FTransform& ShipWorldXf,
		const FShipOperationalTelemetry& Telemetry,
		const TArray<FCrewRosterMember>& Roster,
		FSpaceSmartObjectRegistry& Registry,
		TMap<int32, FCrewStationAssignment>& InOutActiveClaims)
	{
		// 1. Release claims for any crew member who died, went down, disembarked, or left the active roster.
		TSet<int32> ActiveIds;
		ActiveIds.Reserve(Roster.Num());
		for (const FCrewRosterMember& Member : Roster)
		{
			if (Member.bActive && Member.ClaimantId != INDEX_NONE)
			{
				ActiveIds.Add(Member.ClaimantId);
			}
		}
		for (auto It = InOutActiveClaims.CreateIterator(); It; ++It)
		{
			if (!ActiveIds.Contains(It.Key()))
			{
				if (It.Value().SmartClaim.IsValid())
				{
					Registry.ReleaseClaim(It.Value().SmartClaim.ClaimHandle, It.Key());
				}
				It.RemoveCurrent();
			}
		}

		const EShipOperationalAlert Alert = EvaluateAlertState(Telemetry);
		const int32 BridgeRoom = ResolveBridgeCompartment(Kind);
		const int32 EngRoom = ResolveEngineeringCompartment(Kind);
		const int32 CargoRoom = ResolveCargoOrBayCompartment(Kind);
		const int32 EntryRoom = ResolveEntryOrRampCompartment(Kind);

		const FVector BridgeAnchorM = Kind.Compartments.IsValidIndex(BridgeRoom)
			? Internal::RoomAnchorM(Kind, BridgeRoom)
			: Kind.StandBySeatM;
		const FVector EngAnchorM = Internal::RoomAnchorM(Kind, EngRoom);
		const FVector CargoAnchorM = Internal::RoomAnchorM(Kind, CargoRoom);
		const FVector EntryAnchorM = Internal::RoomAnchorM(Kind, EntryRoom);
		const float ShipSearchRadiusM = FMath::Max(65.0f, static_cast<float>(Kind.HullHalfM.Size() * 2.6));
		const int32 PatrolBucket = FMath::FloorToInt32(FMath::Max(0.0, Telemetry.SimTimeSec) / 20.0);

		// 2. Sort active crew deterministically by role priority for the current alert state.
		TArray<const FCrewRosterMember*> Ordered;
		Ordered.Reserve(Roster.Num());
		for (const FCrewRosterMember& Member : Roster)
		{
			if (Member.bActive && Member.ClaimantId != INDEX_NONE)
			{
				Ordered.Add(&Member);
			}
		}

		auto RolePriority = [Alert](const int32 RoleInt) -> int32
		{
			const FSpaceCrew::ERole R = static_cast<FSpaceCrew::ERole>(RoleInt);
			switch (Alert)
			{
			case EShipOperationalAlert::DamageControl:
				if (R == FSpaceCrew::ERole::Engineer)      return 0;
				if (R == FSpaceCrew::ERole::Pilot)         return 1;
				if (R == FSpaceCrew::ERole::Gunner)        return 2;
				if (R == FSpaceCrew::ERole::Navigator)     return 3;
				if (R == FSpaceCrew::ERole::Security)      return 4;
				return 5;
			case EShipOperationalAlert::RedAlert:
				if (R == FSpaceCrew::ERole::Gunner)        return 0;
				if (R == FSpaceCrew::ERole::Pilot)         return 1;
				if (R == FSpaceCrew::ERole::Navigator)     return 2;
				if (R == FSpaceCrew::ERole::Security)      return 3;
				if (R == FSpaceCrew::ERole::Engineer)      return 4;
				return 5;
			case EShipOperationalAlert::Cruise:
				if (R == FSpaceCrew::ERole::Pilot)         return 0;
				if (R == FSpaceCrew::ERole::Navigator)     return 1;
				if (R == FSpaceCrew::ERole::Engineer)      return 2;
				if (R == FSpaceCrew::ERole::Gunner)        return 3;
				if (R == FSpaceCrew::ERole::Security)      return 4;
				return 5;
			case EShipOperationalAlert::Docked:
			default:
				if (R == FSpaceCrew::ERole::Engineer)      return 0;
				if (R == FSpaceCrew::ERole::Pilot)         return 1;
				if (R == FSpaceCrew::ERole::Security)      return 2;
				if (R == FSpaceCrew::ERole::Quartermaster) return 3;
				if (R == FSpaceCrew::ERole::Navigator)     return 4;
				return 5;
			}
		};

		Ordered.Sort([&RolePriority](const FCrewRosterMember& A, const FCrewRosterMember& B)
		{
			const int32 PrioA = RolePriority(A.Role);
			const int32 PrioB = RolePriority(B.Role);
			if (PrioA != PrioB)
			{
				return PrioA < PrioB;
			}
			if (A.Skill != B.Skill)
			{
				return A.Skill > B.Skill;
			}
			return A.ClaimantId < B.ClaimantId;
		});

		struct FClaimAttempt
		{
			FVector QueryAnchorShipM = FVector::ZeroVector;
			int32 PreferredRoomIdx = INDEX_NONE;
			uint32 KindMask = ESpaceSmartSlotKind::None;
			ECrewMovementUrgency Urgency = ECrewMovementUrgency::WalkRelaxed;
			bool bIsDamageControlRepair = false;
			const TCHAR* Words = TEXT("at station");
		};

		const FTransform UnscaledShipXf(ShipWorldXf.GetRotation(), ShipWorldXf.GetLocation(), FVector::OneVector);
		int32 DockedInspectCount = 0;

		for (const FCrewRosterMember* MemberPtr : Ordered)
		{
			const FCrewRosterMember& Member = *MemberPtr;
			const FSpaceCrew::ERole CrewRole = static_cast<FSpaceCrew::ERole>(Member.Role);
			const bool bEngPatrol = (Alert == EShipOperationalAlert::Cruise && CrewRole == FSpaceCrew::ERole::Engineer);
			const int32 DesiredPatrolPhase = bEngPatrol ? ((PatrolBucket + (Member.ClaimantId & 3)) % 2) : 0;

			TArray<FClaimAttempt, TInlineAllocator<5>> Attempts;
			switch (Alert)
			{
			case EShipOperationalAlert::Docked:
				if (CrewRole == FSpaceCrew::ERole::Pilot)
				{
					if (!Telemetry.bPlayerAtHelm)
					{
						Attempts.Add({ Kind.SeatM, BridgeRoom, ESpaceSmartSlotKind::SitPilotHelm, ECrewMovementUrgency::WalkRelaxed, false, TEXT("helm standby, pre-flight check") });
					}
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitEngineeringChair | ESpaceSmartSlotKind::StandConsoleOperate, ECrewMovementUrgency::WalkRelaxed, false, TEXT("bridge pre-flight avionics check") });
				}
				else if (CrewRole == FSpaceCrew::ERole::Engineer)
				{
					Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::StandWorkbenchRepair | ESpaceSmartSlotKind::StandConsoleOperate, ECrewMovementUrgency::WalkRelaxed, false, TEXT("engineering bay diagnostics") });
					Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::WalkRelaxed, false, TEXT("reactor diagnostics console") });
				}
				else if (CrewRole == FSpaceCrew::ERole::Quartermaster)
				{
					Attempts.Add({ CargoAnchorM, CargoRoom, ESpaceSmartSlotKind::StandCratePickupDrop, ECrewMovementUrgency::WalkRelaxed, false, TEXT("cargo bay manifest check") });
					Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::StandConsoleOperate, ECrewMovementUrgency::WalkRelaxed, false, TEXT("cargo manifest console") });
				}
				else if (CrewRole == FSpaceCrew::ERole::Navigator)
				{
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitEngineeringChair | ESpaceSmartSlotKind::StandConsoleOperate, ECrewMovementUrgency::WalkRelaxed, false, TEXT("plotting departure course") });
				}
				else
				{
					// Security / Gunner on pad: first inspects ramp/airlock deck, extras check cargo or bridge consoles.
					if (DockedInspectCount == 0)
					{
						Attempts.Add({ EntryAnchorM, EntryRoom, ESpaceSmartSlotKind::StandButtonPress, ECrewMovementUrgency::WalkRelaxed, false, TEXT("pre-flight ramp and deck inspection") });
					}
					Attempts.Add({ CargoAnchorM, CargoRoom, ESpaceSmartSlotKind::StandCratePickupDrop, ECrewMovementUrgency::WalkRelaxed, false, TEXT("pre-flight cargo bay check") });
					Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::StandConsoleOperate | ESpaceSmartSlotKind::StandWorkbenchRepair, ECrewMovementUrgency::WalkRelaxed, false, TEXT("pre-flight systems check") });
					++DockedInspectCount;
				}
				break;

			case EShipOperationalAlert::Cruise:
				if (CrewRole == FSpaceCrew::ERole::Pilot)
				{
					if (!Telemetry.bPlayerAtHelm)
					{
						Attempts.Add({ Kind.SeatM, BridgeRoom, ESpaceSmartSlotKind::SitPilotHelm, ECrewMovementUrgency::WalkBrisk, false, TEXT("at the helm, cruise watch") });
					}
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::WalkRelaxed, false, TEXT("co-pilot watch on the bridge") });
				}
				else if (CrewRole == FSpaceCrew::ERole::Navigator)
				{
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::WalkRelaxed, false, TEXT("at the nav console, cruise watch") });
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::StandConsoleOperate, ECrewMovementUrgency::WalkRelaxed, false, TEXT("at the bridge astrogation panel") });
				}
				else if (CrewRole == FSpaceCrew::ERole::Engineer)
				{
					if (DesiredPatrolPhase == 0)
					{
						Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::StandConsoleOperate | ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::WalkRelaxed, false, TEXT("patrolling engineering consoles") });
						Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::StandWorkbenchRepair, ECrewMovementUrgency::WalkRelaxed, false, TEXT("inspecting reactor diagnostics") });
					}
					else
					{
						Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::StandWorkbenchRepair, ECrewMovementUrgency::WalkRelaxed, false, TEXT("inspecting engineering workbench") });
						Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::StandConsoleOperate | ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::WalkRelaxed, false, TEXT("monitoring reactor console") });
					}
				}
				else if (CrewRole == FSpaceCrew::ERole::Gunner)
				{
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitTurretGunner | ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::WalkRelaxed, false, TEXT("weapons watch, cruise") });
				}
				else
				{
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitEngineeringChair | ESpaceSmartSlotKind::StandConsoleOperate, ECrewMovementUrgency::WalkRelaxed, false, TEXT("on cruise watch") });
					Attempts.Add({ CargoAnchorM, CargoRoom, ESpaceSmartSlotKind::StandCratePickupDrop | ESpaceSmartSlotKind::StandButtonPress, ECrewMovementUrgency::WalkRelaxed, false, TEXT("deck security watch") });
				}
				break;

			case EShipOperationalAlert::RedAlert:
				if (CrewRole == FSpaceCrew::ERole::Gunner)
				{
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitTurretGunner, ECrewMovementUrgency::JogSprint, false, TEXT("red alert: manning turret gunnery") });
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::JogSprint, false, TEXT("red alert: tactical bridge weapons") });
				}
				else if (CrewRole == FSpaceCrew::ERole::Pilot)
				{
					if (!Telemetry.bPlayerAtHelm)
					{
						Attempts.Add({ Kind.SeatM, BridgeRoom, ESpaceSmartSlotKind::SitPilotHelm, ECrewMovementUrgency::JogSprint, false, TEXT("red alert: combat helm") });
					}
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitTurretGunner | ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::JogSprint, false, TEXT("red alert: combat bridge station") });
				}
				else if (CrewRole == FSpaceCrew::ERole::Navigator)
				{
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::WalkBrisk, false, TEXT("red alert: tactical sensors") });
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitTurretGunner | ESpaceSmartSlotKind::StandConsoleOperate, ECrewMovementUrgency::WalkBrisk, false, TEXT("red alert: combat navigation") });
				}
				else if (CrewRole == FSpaceCrew::ERole::Engineer)
				{
					Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::StandConsoleOperate | ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::WalkBrisk, false, TEXT("red alert: reactor and shields standby") });
					Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::StandWorkbenchRepair, ECrewMovementUrgency::WalkBrisk, false, TEXT("red alert: damage control ready") });
				}
				else
				{
					// Security / Quartermaster: grab any free turret seat first, else tactical console / bridge station.
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitTurretGunner, ECrewMovementUrgency::JogSprint, false, TEXT("red alert: manning auxiliary turret") });
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitEngineeringChair | ESpaceSmartSlotKind::StandConsoleOperate, ECrewMovementUrgency::WalkBrisk, false, TEXT("red alert: tactical battle station") });
				}
				break;

			case EShipOperationalAlert::DamageControl:
				if (CrewRole == FSpaceCrew::ERole::Engineer)
				{
					Attempts.Add({ Member.ShipPosM, EngRoom, ESpaceSmartSlotKind::StandWorkbenchRepair, ECrewMovementUrgency::JogSprint, true, TEXT("damage control: emergency repair workbench") });
					Attempts.Add({ Member.ShipPosM, EngRoom, ESpaceSmartSlotKind::StandConsoleOperate, ECrewMovementUrgency::JogSprint, true, TEXT("damage control: engineering repair console") });
					Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::JogSprint, true, TEXT("damage control: stabilizing reactor") });
				}
				else if (CrewRole == FSpaceCrew::ERole::Pilot)
				{
					if (!Telemetry.bPlayerAtHelm)
					{
						Attempts.Add({ Kind.SeatM, BridgeRoom, ESpaceSmartSlotKind::SitPilotHelm, ECrewMovementUrgency::JogSprint, false, TEXT("damage control: holding ship steady") });
					}
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitEngineeringChair | ESpaceSmartSlotKind::StandConsoleOperate, ECrewMovementUrgency::WalkBrisk, false, TEXT("damage control: flight telemetry") });
				}
				else if (CrewRole == FSpaceCrew::ERole::Gunner && Telemetry.bHostileCombatNear)
				{
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitTurretGunner, ECrewMovementUrgency::JogSprint, false, TEXT("damage control: covering turrets under fire") });
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::WalkBrisk, false, TEXT("damage control: point defense console") });
				}
				else
				{
					// Available non-pilot/non-engaged crew assist at free engineering repair/console stations!
					Attempts.Add({ EngAnchorM, EngRoom, ESpaceSmartSlotKind::StandWorkbenchRepair | ESpaceSmartSlotKind::StandConsoleOperate, ECrewMovementUrgency::WalkBrisk, true, TEXT("damage control: assisting subsystem repair") });
					Attempts.Add({ BridgeAnchorM, BridgeRoom, ESpaceSmartSlotKind::SitEngineeringChair, ECrewMovementUrgency::WalkBrisk, false, TEXT("damage control: monitoring hull status") });
				}
				break;
			}

			// Universal fallback so no active crew member is ever left unclaimed while ship slots exist.
			Attempts.Add({ Member.ShipPosM, EngRoom, ESpaceSmartSlotKind::StandConsoleOperate | ESpaceSmartSlotKind::SitEngineeringChair | ESpaceSmartSlotKind::StandWorkbenchRepair | ESpaceSmartSlotKind::StandButtonPress | ESpaceSmartSlotKind::StandCratePickupDrop, ECrewMovementUrgency::WalkRelaxed, false, TEXT("standing by at station") });

			const uint32 PrimaryDesiredMask = Attempts.Num() > 0 ? Attempts[0].KindMask : ESpaceSmartSlotKind::None;
			const FCrewStationAssignment* Existing = InOutActiveClaims.Find(Member.ClaimantId);
			if (Existing && Existing->SmartClaim.IsValid())
			{
				const bool bSameAlert = Existing->AlertState == Alert;
				const bool bSamePatrol = Existing->PatrolPhase == DesiredPatrolPhase;
				const bool bMatchesPrimary = (Existing->SmartClaim.SlotKindMask & PrimaryDesiredMask) != 0u;
				const bool bConflictWithPlayerHelm = Telemetry.bPlayerAtHelm && Existing->bIsPilotHelm;
				FSpaceSmartObjectClaim LiveInfo;
				const bool bStillLive = Registry.GetSlotInfo(Existing->SmartClaim.SlotId, LiveInfo);
				if (bSameAlert && bSamePatrol && bMatchesPrimary && !bConflictWithPlayerHelm && bStillLive)
				{
					continue;
				}
				// Switching alert state, role station, or patrol target -> release old claim cleanly FIRST!
				Registry.ReleaseClaim(Existing->SmartClaim.ClaimHandle, Member.ClaimantId);
				InOutActiveClaims.Remove(Member.ClaimantId);
			}

			for (const FClaimAttempt& Try : Attempts)
			{
				const FVector QueryWorldCm = UnscaledShipXf.TransformPosition(Try.QueryAnchorShipM * 100.0);
				FSpaceSmartObjectClaim Claimed;
				if (!Registry.ClaimNearestSlot(QueryWorldCm, ShipSearchRadiusM, Try.KindMask, Member.ClaimantId, Claimed, /*bForPlayer=*/false, /*bPreferPairedFree=*/false))
				{
					continue;
				}

				const FVector RawStandM = Internal::WorldCmToShipM(ShipWorldXf, Claimed.EntryStandWorldCm);
				int32 OutRoomIdx = INDEX_NONE;
				double OutDeckZ = 0.0;
				const FVector SafeStandM = ClampPointToWalkableDeck(Kind, RawStandM, Try.PreferredRoomIdx, OutRoomIdx, OutDeckZ);

				bool bIsSeated = Claimed.bHasSeatHip
					&& (Claimed.SlotKindMask & (ESpaceSmartSlotKind::SitPilotHelm | ESpaceSmartSlotKind::SitEngineeringChair | ESpaceSmartSlotKind::SitTurretGunner)) != 0u;
				FVector SafeSeatM = SafeStandM;
				if (bIsSeated)
				{
					const FVector RawSeatHipM = Internal::WorldCmToShipM(ShipWorldXf, Claimed.SeatHipWorldCm);
					int32 SeatRoomIdx = INDEX_NONE;
					double SeatDeckZ = OutDeckZ;
					SafeSeatM = ClampPointToWalkableDeck(Kind, FVector(RawSeatHipM.X, RawSeatHipM.Y, RawSeatHipM.Z - 0.48), OutRoomIdx, SeatRoomIdx, SeatDeckZ);
					SafeSeatM.Z = FMath::Clamp(RawSeatHipM.Z - 0.48, SeatDeckZ, SeatDeckZ + 0.65);
				}

				// Every post is on the books as a chair. Where she has none, they stand to it.
				if (bIsSeated && !FSpaceCrewWatch::RealSeat(Kind, SafeSeatM))
				{
					bIsSeated = false;
					SafeSeatM = SafeStandM;
				}

				FCrewStationAssignment Assign;
				Assign.ClaimantId = Member.ClaimantId;
				Assign.AlertState = Alert;
				Assign.Urgency = Try.Urgency;
				Assign.SmartClaim = Claimed;
				Assign.RequestedSlotKindMask = Try.KindMask;
				Assign.StandShipM = SafeStandM;
				Assign.SeatShipM = SafeSeatM;
				Assign.FaceShip = Internal::WorldDirToShip(ShipWorldXf, Claimed.FacingWorld);
				Assign.CompartmentIndex = OutRoomIdx;
				Assign.DeckFloorZM = OutDeckZ;
				Assign.PatrolPhase = DesiredPatrolPhase;
				Assign.bSeatedStation = bIsSeated;
				Assign.bIsPilotHelm = (Claimed.SlotKindMask & ESpaceSmartSlotKind::SitPilotHelm) != 0u;
				Assign.bIsDamageControlRepair = Try.bIsDamageControlRepair
					&& (Claimed.SlotKindMask & (ESpaceSmartSlotKind::StandWorkbenchRepair | ESpaceSmartSlotKind::StandConsoleOperate | ESpaceSmartSlotKind::SitEngineeringChair)) != 0u;
				Assign.DutyWords = Try.Words;

				InOutActiveClaims.Add(Member.ClaimantId, MoveTemp(Assign));
				break;
			}
		}
	}

	FCrewRepairBonusResult ComputeBoundedCrewRepairBonus(
		const EShipOperationalAlert AlertState,
		const FShipOperationalTelemetry& Telemetry,
		const TMap<int32, FCrewStationAssignment>& ActiveAssignments,
		const TMap<int32, bool>& ArrivedAtStationByClaimant,
		const TMap<int32, int32>& SkillByClaimant)
	{
		FCrewRepairBonusResult Out;
		if (AlertState != EShipOperationalAlert::DamageControl)
		{
			return Out;
		}

		TArray<int32> ArrivedSkills;
		for (const TPair<int32, FCrewStationAssignment>& Pair : ActiveAssignments)
		{
			const FCrewStationAssignment& Assign = Pair.Value;
			if (!Assign.bIsDamageControlRepair || !Assign.SmartClaim.IsValid())
			{
				continue;
			}
			if (!ArrivedAtStationByClaimant.FindRef(Pair.Key))
			{
				continue;
			}
			const int32 Skill = FMath::Clamp(SkillByClaimant.FindRef(Pair.Key), 0, 3);
			ArrivedSkills.Add(Skill);
		}
		if (ArrivedSkills.IsEmpty())
		{
			return Out;
		}

		// Sort highest-skilled engineers first so diminishing returns scale deterministically.
		ArrivedSkills.Sort([](const int32 A, const int32 B) { return A > B; });
		static constexpr float DiminishingWeights[] = { 1.0f, 0.65f, 0.40f, 0.25f };

		float RawRepairPerSec = 0.0f;
		float RawCoolingPerSec = 0.0f;
		float RawHullPerSec = 0.0f;
		for (int32 Idx = 0; Idx < ArrivedSkills.Num(); ++Idx)
		{
			const float Weight = Idx < static_cast<int32>(UE_ARRAY_COUNT(DiminishingWeights)) ? DiminishingWeights[Idx] : 0.15f;
			const float SingleRate = BaseEngineerRepairPerSec + PerSkillEngineerRepairPerSec * static_cast<float>(ArrivedSkills[Idx]);
			RawRepairPerSec += SingleRate * Weight;
			RawCoolingPerSec += (0.024f + 0.006f * static_cast<float>(ArrivedSkills[Idx])) * Weight;
			RawHullPerSec += (0.005f + 0.0015f * static_cast<float>(ArrivedSkills[Idx])) * Weight;
		}

		Out.ActiveEngineersAtStations = ArrivedSkills.Num();
		Out.SubsystemRepairPerSec = FMath::Clamp(RawRepairPerSec, 0.0f, MaxTotalSubsystemRepairBonusPerSec);
		const bool bOverheated = Telemetry.MaxSubsystemHeat >= OverheatThreshold || Telemetry.CoreHeat >= OverheatThreshold;
		Out.CoolingAssistPerSec = bOverheated ? FMath::Clamp(RawCoolingPerSec, 0.0f, MaxTotalCoolingBonusPerSec) : 0.0f;
		Out.HullStabilizePerSec = (Telemetry.HullLevel < DamageIntegrityThreshold)
			? FMath::Clamp(RawHullPerSec, 0.0f, MaxTotalHullStabilizeBonusPerSec)
			: 0.0f;
		return Out;
	}

	void ReleaseCrewClaimOnShip(ASpaceShip* Ship, const int32 ClaimantId)
	{
		if (!IsValid(Ship) || ClaimantId == INDEX_NONE)
		{
			return;
		}
		Internal::PruneStaleShipLedgers();
		if (Internal::FShipRuntimeOpsLedger* Ledger = Internal::GetShipOpsLedgers().Find(Ship))
		{
			if (const FCrewStationAssignment* Assign = Ledger->ActiveClaims.Find(ClaimantId))
			{
				if (Assign->SmartClaim.IsValid())
				{
					Ship->ShipSmartObjects().ReleaseClaim(Assign->SmartClaim.ClaimHandle, ClaimantId);
				}
				Ledger->ActiveClaims.Remove(ClaimantId);
			}
			Ledger->ClaimedNpcById.Remove(ClaimantId);
		}
	}

	void ReleaseAllCrewClaimsOnShip(ASpaceShip* Ship)
	{
		if (!IsValid(Ship))
		{
			return;
		}
		Internal::PruneStaleShipLedgers();
		TMap<TWeakObjectPtr<ASpaceShip>, Internal::FShipRuntimeOpsLedger>& Ledgers = Internal::GetShipOpsLedgers();
		if (Internal::FShipRuntimeOpsLedger* Ledger = Ledgers.Find(Ship))
		{
			for (const TPair<int32, FCrewStationAssignment>& Pair : Ledger->ActiveClaims)
			{
				if (Pair.Value.SmartClaim.IsValid())
				{
					Ship->ShipSmartObjects().ReleaseClaim(Pair.Value.SmartClaim.ClaimHandle, Pair.Key);
				}
			}
			if (Ledger->OpsSiteKey != NAME_None)
			{
				Ship->ShipSmartObjects().UnregisterSite(Ledger->OpsSiteKey);
			}
			Ledgers.Remove(Ship);
		}
	}

	void PruneInvalidClaimsOnShip(ASpaceShip* Ship, const TSet<int32>* LiveClaimants)
	{
		if (!IsValid(Ship))
		{
			return;
		}
		Internal::PruneStaleShipLedgers();
		Internal::FShipRuntimeOpsLedger* Ledger = Internal::GetShipOpsLedgers().Find(Ship);
		if (!Ledger)
		{
			return;
		}
		for (auto It = Ledger->ActiveClaims.CreateIterator(); It; ++It)
		{
			const int32 Cid = It.Key();
			const ASpaceNpc* Npc = Ledger->ClaimedNpcById.FindRef(Cid).Get();
			const bool bNpcInvalid = (Npc != nullptr) && (Npc->IsDead() || Npc->IsOutOfIt() || !Npc->IsAboard(Ship));
			const bool bMissingFromLive = (LiveClaimants != nullptr) && !LiveClaimants->Contains(Cid);
			if (bNpcInvalid || bMissingFromLive)
			{
				if (It.Value().SmartClaim.IsValid())
				{
					Ship->ShipSmartObjects().ReleaseClaim(It.Value().SmartClaim.ClaimHandle, Cid);
				}
				Ledger->ClaimedNpcById.Remove(Cid);
				It.RemoveCurrent();
			}
		}
	}
}

namespace
{
	const FLinearColor Glass(0.42f, 0.95f, 1.f, 0.95f);
	const FLinearColor Amber(1.f, 0.66f, 0.18f, 0.95f);
	const FLinearColor Dim(0.42f, 0.95f, 1.f, 0.4f);
	const FLinearColor Red(1.f, 0.32f, 0.26f, 0.95f);

	using EDuty = ASpaceNpc::FDuty::EKind;

	constexpr double CrouchDropCm = 42.0;
	constexpr double KneelDropCm = 44.0;

	/** Down behind something: the legs folded under, the rest as it was. */
	FSpaceRidePose CrouchPoseAboard(const double Down)
	{
		FSpaceRidePose Pose;
		Pose.bLegsOnly = true;
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const double Left = Side == 0 ? 1.0 : -1.0;
			Pose.Knee[Side] = FVector(Left * 17.0, 37.0, Down + 46.0);
			Pose.Ankle[Side] = FVector(Left * 14.0, 4.0, Down + 9.0);
		}
		return Pose;
	}

	/** On their knees with their hands up: someone who has given up. */
	FSpaceRidePose KneelPose(const double Down)
	{
		FSpaceRidePose Pose;
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const double Left = Side == 0 ? 1.0 : -1.0;
			Pose.Knee[Side] = FVector(Left * 13.0, 14.0, Down + 7.0);
			Pose.Ankle[Side] = FVector(Left * 12.0, -30.0, Down + 9.0);
			Pose.Elbow[Side] = FVector(Left * 33.0, 4.0, 150.0);
			Pose.Wrist[Side] = FVector(Left * 20.0, 8.0, 181.0);
		}
		return Pose;
	}

	/** Where someone stands aboard, as a point of the ship's floor (metres, her own space). */
	FVector FloorPointOf(const ASpaceShip* Ship, const AActor* Who)
	{
		if (const ASpaceNpc* Person = Cast<ASpaceNpc>(Who))
		{
			return Person->ShipPoint();
		}
		const FVector At = Ship->ToShipM(Who->GetActorLocation());
		return At - FVector(0.0, 0.0, 0.92);
	}

	bool IsOut(const AActor* Who)
	{
		if (const ASpaceNpc* Person = Cast<ASpaceNpc>(Who))
		{
			return Person->IsOutOfIt();
		}
		const ASpaceCharacter* Player = Cast<ASpaceCharacter>(Who);
		return !Player || Player->IsDown();
	}

	FString PassWords(const FSpaceShipClass& Kind, const int32 Pass)
	{
		if (!Kind.Passes.IsValidIndex(Pass))
		{
			return TEXT("holding here");
		}
		const FSpacePassSpec& Way = Kind.Passes[Pass];
		if (Way.bStairs)
		{
			return TEXT("holding the stairs");
		}
		if (Pass == Kind.EntryPass)
		{
			return Way.Name == TEXT("ramp") ? TEXT("holding the ramp") : FString::Printf(TEXT("holding the %s"), *Way.Name);
		}
		return FString::Printf(TEXT("holding the %s door"), *Way.Name.Replace(TEXT("_"), TEXT(" ")));
	}

	FString RoomWords(const FSpaceShipClass& Kind, const int32 Room)
	{
		if (!Kind.Compartments.IsValidIndex(Room))
		{
			return TEXT("aboard");
		}
		const FString& Name = Kind.Compartments[Room].Name;
		if (Name == TEXT("cargo"))
		{
			return TEXT("the hold");
		}
		if (Name == TEXT("hall"))
		{
			return TEXT("midships");
		}
		if (Name == TEXT("quarters"))
		{
			return TEXT("the crew's quarters");
		}
		// (Engineering, avionics, gunnery, flight control are named as they are; the rest are "the" something.)
		const bool bBare = Name == TEXT("engineering") || Name == TEXT("avionics") || Name == TEXT("gunnery") || Name == TEXT("flight_control");
		return FString::Printf(TEXT("%s%s"), bBare ? TEXT("") : TEXT("the "), *Name.Replace(TEXT("_"), TEXT(" ")));
	}
}

// --- one person aboard: carrying out their duty ------------------------------------------------------

void ASpaceNpc::SetDuty(const FDuty& InDuty)
{
	const bool bNew = InDuty.Kind != Doing_.Kind
		|| FVector::Dist(InDuty.AtM, Doing_.AtM) > 0.3
		|| FVector::Dist(InDuty.SeatM, Doing_.SeatM) > 0.25
		|| InDuty.Who != Doing_.Who
		|| InDuty.Words != Doing_.Words;
	const bool bWasPost = Doing_.Kind == EDuty::Post;
	Doing_ = InDuty;

	// Sync active shipboard Smart-Object claim mirror on this crew member whenever present in the ledger.
	if (Berth && !bBoarder)
	{
		const int32 Cid = SpaceCrewOps::MakeCrewClaimantId(Called, PersonId);
		if (const SpaceCrewOps::Internal::FShipRuntimeOpsLedger* Ledger = SpaceCrewOps::Internal::GetShipOpsLedgers().Find(Berth))
		{
			if (const SpaceCrewOps::FCrewStationAssignment* Assign = Ledger->ActiveClaims.Find(Cid))
			{
				SmartClaimantId = Cid;
				ActiveSmartClaim = Assign->SmartClaim;
				bHasSmartClaim = Assign->SmartClaim.IsValid();
				bArrivedAtSmartSlot = Route.IsEmpty()
					&& FVector::Dist2D(AtM, Assign->StandShipM) < 0.75
					&& FMath::Abs(AtM.Z - Assign->DeckFloorZM) < 0.5;
			}
			else
			{
				bHasSmartClaim = false;
				bArrivedAtSmartSlot = false;
				ActiveSmartClaim = FSpaceSmartObjectClaim();
			}
		}
	}

	if (!bNew)
	{
		return;
	}
	RouteAgain = 0.0;
	TendFor = 0.0;
	bWayBlocked = false;
	GoalGapBefore = 1.0e9;
	GoalCheckClock = 4.0;
	if (Doing_.Kind != EDuty::Post)
	{
		// Whatever they were mending waits.
		bHasJob = false;
	}
	else if (Berth && CrewTrade >= 0)
	{
		// Operational Smart-Object station assignment updates StationM/SeatAtM while preserving exact deck floor Z.
		if (!Doing_.AtM.IsZero())
		{
			int32 ClampedRoom = INDEX_NONE;
			double ClampedDeckZ = Doing_.AtM.Z;
			StationM = SpaceCrewOps::ClampPointToWalkableDeck(Berth->Class(), Doing_.AtM, INDEX_NONE, ClampedRoom, ClampedDeckZ);
			PostFaces = Doing_.FaceM.GetSafeNormal2D(UE_SMALL_NUMBER, PostFaces);
			if (!Doing_.SeatM.IsZero())
			{
				bPostSeat = true;
				SeatAtM = Doing_.SeatM - PostFaces * 0.1;
			}
			else
			{
				bPostSeat = false;
				SeatAtM = StationM;
			}
		}
		if (!bWasPost || FVector::Dist2D(AtM, StationM) > 0.4 || FMath::Abs(AtM.Z - StationM.Z) > 0.45)
		{
			// Back to the post (or to the newly claimed operational station), by the ship's own ways.
			Route = Berth->Class().Walk(AtM, StationM);
		}
	}
}

void ASpaceNpc::HeadFor(const FVector& GoalM, const double Slack)
{
	if (!Berth)
	{
		return;
	}
	if (!Route.IsEmpty() && FVector::Dist(Route.Last(), GoalM) <= Slack)
	{
		return;
	}
	// (Blocked near enough to it, or in the very compartment of it: this is where they stay.)
	if (bWayBlocked && (FVector::Dist2D(AtM, GoalM) < 2.2 || (Doing_.Kind == EDuty::Shelter && Berth->Class().RoomOf(AtM) == Berth->Class().RoomOf(GoalM))))
	{
		return;
	}
	bWayBlocked = false;
	const FSpaceShipClass& Kind = Berth->Class();
	if (!Route.IsEmpty())
	{
		// (Halfway up or down a stair: finish it first.)
		bool bOnDeck = Kind.Compartments.IsEmpty();
		for (const FSpaceRoomSpec& Room : Kind.Compartments)
		{
			bOnDeck = bOnDeck || FMath::Abs(AtM.Z - Room.Box.Min.Z) < 0.25;
		}
		if (!bOnDeck)
		{
			return;
		}
	}
	Route = Kind.Walk(AtM, GoalM);
}

AActor* ASpaceNpc::FoeAboard(bool& bOutSeen, double& OutM) const
{
	bOutSeen = false;
	OutM = 1.0e9;
	if (!Berth)
	{
		return nullptr;
	}
	AActor* Nearest = nullptr;
	double NearestM = 1.0e9;
	AActor* Seen = nullptr;
	double SeenM = 1.0e9;
	const auto Consider = [&](AActor* Other, const FVector& OtherM)
	{
		const double M = FVector::Dist(OtherM, AtM);
		if (M < NearestM)
		{
			Nearest = Other;
			NearestM = M;
		}
		if (M < 20.0 && M < SeenM && SeesAboard(Other))
		{
			Seen = Other;
			SeenM = M;
		}
	};
	for (TActorIterator<ASpaceNpc> It(GetWorld()); It; ++It)
	{
		ASpaceNpc* Other = *It;
		if (Other != this && Other->IsAboard(Berth) && !Other->IsOutOfIt() && Other->bBoarder != bBoarder)
		{
			Consider(Other, Other->AtM);
		}
	}
	if (bBoarder)
	{
		// The captain: on their feet aboard; or at the helm, for whoever has got as far as the compartment the seat is in.
		const ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
		ASpaceCharacter* Captain = Game ? Game->PlayerCharacter() : nullptr;
		if (Captain && !Captain->IsDown() && Captain->IsAboard() && Captain->ShipOf() == Berth && !Berth->HasPilot())
		{
			Consider(Captain, FloorPointOf(Berth, Captain));
		}
	}
	if (Seen)
	{
		bOutSeen = true;
		OutM = SeenM;
		return Seen;
	}
	OutM = NearestM;
	return Nearest;
}

void ASpaceNpc::TickDuty(const double Dt, const double Speed)
{
	const FSpaceShipClass& Kind = Berth->Class();
	ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	FSpacePerson* Who = Game ? Game->Politics().Person(PersonId) : nullptr;
	RouteAgain -= Dt;
	ShotClock -= Dt;
	bHoldingCover = false;
	double CrouchTo = 0.0;
	// How fast their business takes them: brisk or at a run for an alarm, a fire or a fight. One pace for the whole
	// body, so the legs keep time with the deck (WalkAboard goes at it). Nobody hurries about a quiet watch.
	HasteMps = 0.0;
	const bool bAtLeisure = Doing_.Kind == EDuty::Chore || Doing_.Kind == EDuty::Mess || Doing_.Kind == EDuty::Galley || Doing_.Kind == EDuty::Rest;
	if (!bBoarder && !bAtLeisure)
	{
		const int32 Cid = SpaceCrewOps::MakeCrewClaimantId(Called, PersonId);
		if (const SpaceCrewOps::Internal::FShipRuntimeOpsLedger* Ledger = SpaceCrewOps::Internal::GetShipOpsLedgers().Find(Berth))
		{
			if (const SpaceCrewOps::FCrewStationAssignment* Assign = Ledger->ActiveClaims.Find(Cid))
			{
				HasteMps = SpaceCrewOps::MovementSpeedMpsForUrgency(Assign->Urgency);
			}
		}
		if (Doing_.Kind == EDuty::Firefight || Doing_.Kind == EDuty::Patch || Doing_.Kind == EDuty::Hold || Doing_.Kind == EDuty::Hunt || Doing_.Kind == EDuty::Tend)
		{
			HasteMps = FMath::Max(HasteMps, SpaceCrewOps::JogSprintSpeedMps);
		}
	}
	// Every few seconds: no nearer where they are going, though on their way? Someone is in it who will not give way.
	GoalCheckClock -= Dt;
	if (GoalCheckClock <= 0.0)
	{
		GoalCheckClock = 4.0;
		const double Gap = FVector::Dist2D(AtM, Doing_.AtM);
		if (Route.Num() > 0 && Gap > 0.4 && Gap > GoalGapBefore - 0.5 && Doing_.Kind != EDuty::Hunt && Doing_.Kind != EDuty::Follow && Doing_.Kind != EDuty::Advance)
		{
			bWayBlocked = true;
			Route.Reset();
		}
		GoalGapBefore = Gap;
	}

	// Patching themself up: down behind whatever there is, a stim or a kit.
	if (PatchFor > 0.0)
	{
		PatchFor -= Dt;
		Route.Reset();
		CrouchAboard = FMath::FInterpConstantTo(CrouchAboard, 1.0, Dt, 3.0);
		if (PatchFor <= 0.0 && Who)
		{
			const bool bKit = Who->Pack.Remove(TEXT("medkit"), 1) > 0;
			if (bKit || Who->Pack.Remove(TEXT("stim"), 1) > 0)
			{
				Health = FMath::Min(MaxHealth, Health + MaxHealth * (bKit ? 0.55 : 0.3));
				Say(bKit ? TEXT("Patched. Back in it.") : TEXT("Stim's in. I'm good."), 2500.0);
			}
		}
		return;
	}
	bool bSeen = false;
	double FoeM = 1.0e9;
	AActor* Threat = FoeAboard(bSeen, FoeM);
	if (HealthShare() < 0.4 && Who && (Who->Pack.Count(TEXT("medkit")) > 0 || Who->Pack.Count(TEXT("stim")) > 0) && !(bSeen && FoeM < 5.0))
	{
		PatchFor = FMath::Max(1.6, 3.4 - 0.45 * Skill);
		Say(TEXT("I'm hit. Patching up."), 2500.0);
		return;
	}

	// Whatever comes in sight and in reach, shot at (by those with something to shoot with).
	const bool bShoots = IsArmed() && bSeen && FoeM < 18.0 && Doing_.Kind != EDuty::Shelter && Doing_.Kind != EDuty::Helm;
	if (bShoots)
	{
		FaceM = (FloorPointOf(Berth, Threat) - AtM).GetSafeNormal2D(UE_SMALL_NUMBER, FaceM);
		if (ShotClock <= 0.0)
		{
			ShotClock = (bBoarder ? 0.85 : 0.75) + FMath::FRand() * 0.5 - 0.06 * Skill;
			double Aim = (bBoarder ? 0.36 + 0.05 * Skill : 0.48 + 0.08 * Skill) - FoeM * 0.012;
			// (A sharp one shoots straighter.)
			Aim *= Who && Who->Temper == ESpaceTemper::Sharp ? 1.08 : 1.0;
			// (The captain on their feet close by: the crew round them steadier for it.)
			if (!bBoarder && Game && Game->PlayerCharacter() && Game->PlayerCharacter()->IsAboard() && !Game->PlayerCharacter()->IsDown()
				&& FVector::Dist(Game->PlayerCharacter()->GetActorLocation(), GetActorLocation()) < 800.0)
			{
				Aim *= 1.15;
			}
			const ASpaceNpc* Target = Cast<ASpaceNpc>(Threat);
			Aim *= Target && Target->IsInCoverAboard() ? 0.55 : 1.0;   // behind a doorway's edge, most of them is hidden
			Aim *= Route.Num() > 0 ? 0.75 : 1.0;                         // shooting on the move
			Aim *= CrouchAboard > 0.4 && !bHoldingCover ? 0.9 : 1.0;
			ShootAt(Threat, FMath::Clamp(Aim, 0.08, 0.9));
		}
	}

	switch (Doing_.Kind)
	{
	case EDuty::Hold:
	{
		const double Off = FVector::Dist2D(AtM, Doing_.AtM);
		if (Off > 0.35 && !(bWayBlocked && Off < 2.2))
		{
			HeadFor(Doing_.AtM, 0.3);
		}
		else
		{
			Route.Reset();
			bHoldingCover = true;
			CrouchTo = 0.55;
			if (!bShoots)
			{
				FaceM = Doing_.FaceM;
			}
		}
		break;
	}
	case EDuty::Hunt:
	{
		AActor* Target = Doing_.Who.IsValid() && !IsOut(Doing_.Who.Get()) ? Doing_.Who.Get() : Threat;
		if (!Target)
		{
			break;
		}
		const bool bInSight = Target == Threat ? bSeen : SeesAboard(Target);
		const FVector TargetM = FloorPointOf(Berth, Target);
		if (bInSight && FVector::Dist(TargetM, AtM) < 9.0)
		{
			Route.Reset();
		}
		else
		{
			HeadFor(TargetM, 2.0);
		}
		break;
	}
	case EDuty::Shelter:
	{
		// (Blocked on the way, anywhere in the right compartment will do to keep out of it.)
		const bool bThereEnough = bWayBlocked && Berth->Class().RoomOf(AtM) == Berth->Class().RoomOf(Doing_.AtM);
		if (FVector::Dist2D(AtM, Doing_.AtM) > 0.4 && !bThereEnough)
		{
			HeadFor(Doing_.AtM, 0.3);
		}
		else
		{
			Route.Reset();
			FaceM = Doing_.FaceM;
			CrouchTo = 1.0;
		}
		break;
	}
	case EDuty::Tend:
	case EDuty::Secure:
	{
		ASpaceNpc* Mate = Cast<ASpaceNpc>(Doing_.Who.Get());
		const bool bWanted = Mate && (Doing_.Kind == EDuty::Tend ? Mate->IsDown() : Mate->HasGivenUp() && !Mate->IsDead());
		if (!bWanted)
		{
			break;
		}
		const double Gap = FVector::Dist2D(AtM, Mate->AtM);
		if (Gap > (Doing_.Kind == EDuty::Tend ? 1.3 : 2.0))
		{
			TendFor = 0.0;
			HeadFor(Mate->AtM, 1.0);
			break;
		}
		Route.Reset();
		FaceM = (Mate->AtM - AtM).GetSafeNormal2D(UE_SMALL_NUMBER, FaceM);
		CrouchTo = Doing_.Kind == EDuty::Tend ? 1.0 : 0.0;
		TendFor += Dt;
		if (Doing_.Kind == EDuty::Tend && TendFor > FMath::Max(2.5, 5.5 - 0.8 * Skill))
		{
			// A kit: their own, else the one the hurt carry, else from the ship's stores; a stim does less; with nothing,
			// the bleeding is stopped.
			double Share = 0.0;
			FSpaceInventory* Stores = Game ? &Game->Books().Hold() : nullptr;
			FSpacePerson* Hurt = Game ? Game->Politics().Person(Mate->Person()) : nullptr;
			const auto Use = [&](const TCHAR* Item)
			{
				return (Who && Who->Pack.Remove(Item, 1) > 0) || (Hurt && Hurt->Pack.Remove(Item, 1) > 0) || (Stores && Stores->Remove(Item, 1) > 0);
			};
			if (Use(TEXT("medkit")))
			{
				Share = 0.45;
			}
			else if (Use(TEXT("stim")))
			{
				Share = 0.25;
			}
			Mate->Revive(Share);
			Say(Share > 0.0 ? FString::Printf(TEXT("Up you get, %s."), *Mate->Name()) : FString::Printf(TEXT("Bleeding's stopped, %s. Lie still: no kit for you."), *Mate->Name()), 2500.0);
			Doing_ = FDuty();
		}
		else if (Doing_.Kind == EDuty::Secure && TendFor > 2.2 && Game)
		{
			Say(TEXT("Hands where I can see them. Walk."), 2500.0);
			Game->TakePrisoner(Mate);
			Doing_ = FDuty();
		}
		break;
	}
	case EDuty::Firefight:
	case EDuty::Patch:
		CrouchTo = Route.IsEmpty() && FVector::Dist2D(AtM, Doing_.AtM) <= 0.4 ? (Doing_.Kind == EDuty::Patch ? 0.8 : 0.3) : 0.0;
		[[fallthrough]]; // (and there, as below)
	case EDuty::Mess:
	case EDuty::Galley:
	case EDuty::Rest:
	case EDuty::Chore:
	{
		// Off watch: to the stool, the counter or the berth, and settled there.
		if (FVector::Dist2D(AtM, Doing_.AtM) > 0.4)
		{
			HeadFor(Doing_.AtM, 0.3);
			if (bWayBlocked && Route.IsEmpty())
			{
				// Somebody is standing just there: they wait beside them, turned to it, and try again before long.
				FaceM = (Doing_.Kind == EDuty::Chore && !Doing_.HandM.IsZero() ? Doing_.HandM - AtM : Doing_.AtM - AtM).GetSafeNormal2D(UE_SMALL_NUMBER, FaceM);
				BlockedFor += Dt;
				if (BlockedFor > 5.0) { BlockedFor = 0.0; bWayBlocked = false; }
			}
		}
		else
		{
			Route.Reset();
			FaceM = FVector(Doing_.FaceM.X, Doing_.FaceM.Y, 0.0).GetSafeNormal(UE_SMALL_NUMBER, FaceM);
		}
		break;
	}
	case EDuty::Helm:
	{
		// To the controls, and into the seat facing forward.
		if (FVector::Dist2D(AtM, Doing_.AtM) > 0.4)
		{
			HeadFor(Doing_.AtM, 0.3);
		}
		else
		{
			Route.Reset();
			FaceM = FVector::ForwardVector;
		}
		break;
	}
	case EDuty::Follow:
	{
		AActor* Captain = Doing_.Who.Get();
		if (!Captain)
		{
			break;
		}
		const FVector CaptainM = FloorPointOf(Berth, Captain);
		if (FVector::Dist2D(CaptainM, AtM) > 2.6 + 0.6 * FollowSlot)
		{
			HeadFor(CaptainM, 1.5);
		}
		else if (Route.Num() > 0 && FVector::Dist2D(CaptainM, AtM) < 1.8 + 0.6 * FollowSlot)
		{
			Route.Reset();
		}
		break;
	}
	case EDuty::Advance:
	case EDuty::Withdraw:
	case EDuty::Work:
	{
		const double Near = Doing_.Kind == EDuty::Advance && Doing_.FaceM.Z > 0.0 ? Doing_.FaceM.Z : 0.5;
		const bool bStopToFight = Doing_.Kind == EDuty::Advance && !Doing_.bPush && bSeen && FoeM < 11.0;
		if (bStopToFight)
		{
			Route.Reset();
			RouteAgain = 0.5;
		}
		else if (FVector::Dist2D(AtM, Doing_.AtM) > Near)
		{
			HeadFor(Doing_.AtM, 1.2);
		}
		else
		{
			Route.Reset();
			if (Doing_.Kind == EDuty::Work)
			{
				CrouchTo = 0.7;
				if (!bShoots)
				{
					FaceM = FVector(Doing_.FaceM.X, Doing_.FaceM.Y, 0.0).GetSafeNormal(UE_SMALL_NUMBER, FaceM);
				}
			}
		}
		break;
	}
	default:
		break;
	}
	CrouchAboard = FMath::FInterpConstantTo(CrouchAboard, Route.IsEmpty() ? CrouchTo : 0.0, Dt, 3.0);
}

void ASpaceNpc::WearLaidPose(USpaceAnimInstance& Pose, const SpaceBerth::FPose& Way, const FVector& From, const FVector& AlongX, const FVector& AlongY, const FVector& AlongZ)
{
	// (Falling by their weight, the body is somewhere else than the clip that goes on under it: that one goes by what it was measured from last.)
	FSpaceFightActs::FFell& Fell = Acts().Fell;
	const bool bFallsNow = Fell.bLoose && Fall && Fall->IsLoose();
	if (!bFallsNow) { Fell.HipsKept = Body->GetSocketTransform(TEXT("pelvis"), RTS_Component); Fell.CarriedKept = GetActorQuat().UnrotateVector(Body->GetSocketLocation(TEXT("pelvis")) - GetActorLocation()); }
	const FTransform Hips = Fell.HipsKept;
	const double Size = GetActorScale3D().Z;
	const auto Along = [&](const SpaceBerth::FPoint& P) { return AlongX*P.X + AlongY*P.Y + AlongZ*P.Z; };
	const FVector Ahead = Along(Way.Ahead).GetSafeNormal(), Crown = Along(Way.Up).GetSafeNormal();
	const FVector Left = FVector::CrossProduct(Ahead, Crown);
	const FQuat Turn = FRotationMatrix::MakeFromXZ(Ahead, Crown).ToQuat();
	const FVector Carried = Fell.CarriedKept;
	SetActorLocationAndRotation(From + Along(Way.Pelvis)*100. - Turn.RotateVector(Carried), Turn);
	FSpaceRidePose Laid;
	Laid.bOn = true;
	Laid.HipsCm = From + Along(Way.Pelvis)*100.;
	Laid.HipsFrom = Hips.GetLocation();
	// The mesh stands with its left along X and faces along Y.
	const auto InBody = [&](const FVector& FromPelvis)
	{
		return Hips.GetLocation() + FVector(FVector::DotProduct(FromPelvis, Left), FVector::DotProduct(FromPelvis, Ahead), FVector::DotProduct(FromPelvis, Crown))/Size;
	};
	for (int32 Limb = 0; Limb < 2; ++Limb)
	{
		Laid.Knee[Limb] = InBody(Along(Way.Knee[Limb] - Way.Pelvis)*100.);
		Laid.Ankle[Limb] = InBody(Along(Way.Ankle[Limb] - Way.Pelvis)*100.);
		Laid.Elbow[Limb] = Hips.GetLocation() + FVector(Way.Elbow[Limb].X, Way.Elbow[Limb].Y, Way.Elbow[Limb].Z)*100./Size;
		Laid.Wrist[Limb] = Hips.GetLocation() + FVector(Way.Wrist[Limb].X, Way.Wrist[Limb].Y, Way.Wrist[Limb].Z)*100./Size;
	}
	Pose.ClearWork();
	Pose.GroundVelocity = FVector2D::ZeroVector;
	Pose.bInAir = false;
	Pose.Stance = ESpaceStance::Unarmed;
	Pose.Ride = Laid;
	Pose.Panel.Touch = SpacePanelTouch::FSample();
	Pose.SetShipErgonomicPose(FSpaceShipErgonomicPoseTarget());
	Pose.Bridge.bMetaHumanPipelineActive = true;
	Pose.Bridge.PlanetUpWorld = Up;
	Pose.Bridge.bInSmartObjectSlot = false;
	Pose.Bridge.ActiveSlotKind = NAME_None;
	Pose.Bridge.bHasSeatHipTarget = false;
	Pose.Bridge.bHasLookAtTarget = false;
	Pose.Bridge.HandIKAlpha = 0.f;
	Pose.Bridge.HeldPropId = NAME_None;
	ShowGun(bKeepLaidGun && GunBite > 0.0);
	Pose.Ride.bGun = bKeepLaidGun && GunBite > 0.0;
	if (const APlayerController* Viewer = GetWorld()->GetFirstPlayerController(); Viewer && Viewer->PlayerCameraManager)
	{
		Pose.Bridge.ViewerDistanceCm = static_cast<float>(FVector::Dist(Viewer->PlayerCameraManager->GetCameraLocation(), GetActorLocation()));
	}
	SpaceMetaHuman::UpdateFaceLodAndRigLogic(this, Pose.Bridge, FMath::Max(ActiveNearFaceSlotIndex, 0));
}

bool ASpaceNpc::LayDown(const double Seconds, const bool bAlive, const double Rising)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFall"));
	USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (bPrior || !Berth || !bIsMetaHumanBody || !Pose || !Body->GetSkeletalMeshAsset()) { return false; }
	if (!bLaidDown)
	{
		// As tall as they stand, measured before anything of it is worn.
		bLaidDown = true;
		LaidScale = FMath::Clamp(Body->GetSocketTransform(TEXT("pelvis"), RTS_Component).GetLocation().Z * GetActorScale3D().Z / 95., .9, 1.12);
	}
	Pose->bIsDead = false; // (nothing of the clip, which stops bent double with the hips still up)
	Up = Berth->GetActorUpVector();
	FloorAt = Berth->FromShipM(AtM);
	Facing = Berth->GetActorQuat().RotateVector(FallFaceM);
	Facing = (Facing - Up * FVector::DotProduct(Facing, Up)).GetSafeNormal(UE_SMALL_NUMBER, Berth->GetActorForwardVector());
	const double T = FMath::Clamp(Seconds / SpaceDowned::FallSec, 0., 1.);
	// The shot turns them as the knees go, to where there is deck to lie on.
	const double Turned = Rising >= 0. ? 1. : FMath::SmoothStep(0., .5, T);
	const FVector Ahead = FQuat(Up, FallTurn * Turned).RotateVector(Facing);
	const SpaceBerth::FPose Way = Rising >= 0. ? SpaceDowned::Rise(FMath::Clamp(Rising, 0., 1.), LaidScale)
		: SpaceDowned::Fall(T, LaidScale, bAlive ? Seconds : 0.);
	WearLaidPose(*Pose, Way, FloorAt, FVector::CrossProduct(Ahead, Up), Ahead, Up);
	Facing = Ahead;
	return true;
}

void ASpaceNpc::LieAboard(const double Dt)
{
	DownedFor += Dt;
	if (LayDown(DownedFor, true)) { return; }
	if (Berth)
	{
		Up = Berth->GetActorUpVector();
		FloorAt = Berth->FromShipM(AtM);
		Facing = (Facing - Up * FVector::DotProduct(Facing, Up)).GetSafeNormal(UE_SMALL_NUMBER, Berth->GetActorForwardVector());
	}
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFall"));
	const FQuat Stood = FRotationMatrix::MakeFromZX(Up, Facing).ToQuat();
	USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Body->GetAnimInstance());
	if (Pose)
	{
		Pose->GroundVelocity = FVector2D::ZeroVector;
		Pose->Ride.bOn = false;
		if (!bPrior && Pose->HasDeathMocapClip())
		{
			// They go down as anyone shot does, and stay down: nothing of it is the body tipped over whole.
			Pose->bIsDead = true;
			Pose->DeathElapsedSec = static_cast<float>(DownedFor);
			SetActorLocationAndRotation(FloorAt + Up * (91.0 * GetActorScale3D().Z), Stood);
			return;
		}
	}
	const double Fall = FMath::Min(DownedFor / 0.5, 1.0);
	const FVector Side = FVector::CrossProduct(Up, Facing).GetSafeNormal();
	SetActorLocationAndRotation(FloorAt + Up * FMath::Lerp(91.0, 22.0, Fall), FQuat(Side, -UE_HALF_PI * Fall) * Stood);
}

void ASpaceNpc::PickFall(const FVector& FromCm)
{
	USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (!Pose) { return; }
	const FVector Right = FVector::CrossProduct(Up, Facing).GetSafeNormal();
	const FVector Local = GetActorQuat().UnrotateVector(FromCm - GetActorLocation()).GetSafeNormal2D();
	// Away from the shot if there is deck to fall on that way, and otherwise whichever way there is.
	const FVector Ways[] = {FVector(1., 0., 0.), FVector(-1., 0., 0.), FVector(0., 1., 0.), FVector(0., -1., 0.)};
	double Best = -1.e9;
	for (const FVector& Way : Ways)
	{
		const FVector Lands = FloorAt - (Facing * Way.X + Right * Way.Y) * 125. + Up * 60.;
		const double Score = Way.Dot(Local) + (!Berth || Berth->IsInCabin(Lands) ? 3. : 0.);
		if (Score > Best) { Best = Score; Pose->DeathDirLocal = Way; }
	}
	Pose->DeathSeed = PersonId >= 0 ? PersonId : static_cast<int32>(GetUniqueID());
	if (!Berth)
	{
		// Out on the ground: away from the shot, onto something level with nothing in the way.
		FallFaceM = Facing;
		bLaidDown = false;
		const FVector From = FVector::VectorPlaneProject(FromCm - FloorAt, Up).GetSafeNormal();
		FCollisionQueryParams Query(TEXT("FallWay"), true, this);
		Best = -1.e9;
		// (And not across somebody who lies there already: whoever was shot tending one fell with their legs through them, and lay so for half a minute.)
		static const bool bPriorOnto = FParse::Param(FCommandLine::Get(), TEXT("PriorFallsOnto"));
		TArray<FVector, TInlineAllocator<32>> Lying;
		if (!bPriorOnto && GetWorld())
		{
			for (TActorIterator<ASpaceNpc> It(GetWorld()); It; ++It)
			{
				if (*It == this || !It->IsOutOfIt() || !It->Body || FVector::DistSquared(It->GetActorLocation(), GetActorLocation()) > FMath::Square(420.)) { continue; }
				for (const TCHAR* Bone : {TEXT("head"), TEXT("spine_03"), TEXT("pelvis"), TEXT("calf_l"), TEXT("calf_r"), TEXT("foot_l"), TEXT("foot_r")}) { Lying.Add(FVector::VectorPlaneProject(It->Body->GetSocketLocation(Bone) - FloorAt, Up)); }
			}
		}
		for (const double Turn : {0., .8, -.8, 1.57, -1.57, 2.4, -2.4, UE_DOUBLE_PI})
		{
			const FVector Ahead = FQuat(Up, Turn).RotateVector(Facing);
			double Nearest = 60.;
			for (const FVector& Point : Lying) { Nearest = FMath::Min(Nearest, FMath::PointDistToSegment(Point, Ahead*45., -Ahead*130.)); }
			double Score = -3.*(1. - Nearest/60.) + .9*Ahead.Dot(From) - .12*FMath::Abs(Turn);
			for (const double Far : {60., 115.})
			{
				FVector Floor;
				Score += FloorUnder(FloorAt - Ahead*Far, Floor) && FMath::Abs((Floor - FloorAt) | Up) < .3*Far ? .7 : 0.;
			}
			for (const double High : {22., 60.})
			{
				FHitResult Met;
				Score += 1.4*(GetWorld()->LineTraceSingleByChannel(Met, FloorAt + Up*High, FloorAt + Up*High - Ahead*150., ECC_Visibility, Query) ? Met.Distance/150. : 1.);
			}
			if (Score > Best) { Best = Score; FallTurn = Turn; }
		}
		return;
	}
	// The same for a body laid down aboard: which way round leaves a clear length of deck behind them.
	FallFaceM = Berth->GetActorQuat().UnrotateVector(Facing);
	bLaidDown = false;
	const FVector From = FVector::VectorPlaneProject(FromCm - FloorAt, Up).GetSafeNormal();
	FCollisionQueryParams Query(TEXT("FallWay"), true, this);
	Best = -1.e9;
	for (const double Turn : {0., .8, -.8, 1.57, -1.57, 2.4, -2.4, UE_DOUBLE_PI})
	{
		const FVector Ahead = FQuat(Up, Turn).RotateVector(Facing);
		double Score = .5*Ahead.Dot(From) - .12*FMath::Abs(Turn);
		for (const double Far : {60., 105., 145.}) { Score += Berth->IsInCabin(FloorAt - Ahead*Far + Up*60.) ? .6 : 0.; }
		for (const double High : {22., 60.})
		{
			FHitResult Met;
			const bool bMet = GetWorld()->LineTraceSingleByChannel(Met, FloorAt + Up*High, FloorAt + Up*High - Ahead*150., ECC_Visibility, Query);
			Score += 1.4*(bMet ? Met.Distance/150. : 1.);
		}
		if (Score > Best) { Best = Score; FallTurn = Turn; }
	}
}

bool ASpaceNpc::TickRise(const double Dt)
{
	USpaceAnimInstance* Pose = Body ? Cast<USpaceAnimInstance>(Body->GetAnimInstance()) : nullptr;
	if (RiseFor <= 0. || !Pose) { return false; }
	if (RiseFromGround(Dt)) { return true; }
	if (RiseFor <= 0.) { return false; } // (up, and the fight goes on with them in this very frame)
	RiseFor -= Dt;
	if (bLaidDown && LayDown(DownedFor, true, 1. - FMath::Max(RiseFor, 0.) / SpaceDowned::RiseSec))
	{
		if (RiseFor <= 0.)
		{
			bLaidDown = false;
			Pose->Ride.bOn = false;
			FaceM = Berth->GetActorQuat().UnrotateVector(Facing);
			SetActorLocationAndRotation(FloorAt + Up * (91.0 * GetActorScale3D().Z), FRotationMatrix::MakeFromZX(Up, Facing).ToQuat());
		}
		return true;
	}
	if (Berth)
	{
		Up = Berth->GetActorUpVector();
		FloorAt = Berth->FromShipM(AtM);
		Facing = (Facing - Up * FVector::DotProduct(Facing, Up)).GetSafeNormal(UE_SMALL_NUMBER, Berth->GetActorForwardVector());
	}
	// Up again the way they went down, but a hurt body takes its time over it, most of all to begin with.
	const double Left = FMath::Clamp(RiseFor / 2.6, 0., 1.);
	Pose->bIsDead = RiseFor > 0.;
	Pose->GroundVelocity = FVector2D::ZeroVector;
	Pose->DeathElapsedSec = static_cast<float>(Pose->DeathClipSec() * FMath::Lerp(Left, FMath::SmoothStep(0., 1., Left), .8));
	SetActorLocationAndRotation(FloorAt + Up * (91.0 * GetActorScale3D().Z), FRotationMatrix::MakeFromZX(Up, Facing).ToQuat());
	return true;
}

void ASpaceNpc::TickDowned(const double Dt)
{
	if (BleedLeft < 1.0e6)
	{
		BleedLeft -= Dt;
		if (BleedLeft <= 0.0)
		{
			// Bled out: dead, by the hand of whoever put them down.
			bDowned = false;
			Health = 0.5;
			DeadFor = 30.0; // (they are on the deck already: no falling down a second time)
			TakeHit(1000.0, GetActorLocation(), DownedBy.Get());
			// (And on in the same pose at once: until they were next looked at they stood upright, for one frame.)
			static const bool bPriorDead = FParse::Param(FCommandLine::Get(), TEXT("PriorLieDead"));
			if (!bPriorDead && !Berth && IsDead()) { LieDead(); }
			return;
		}
	}
	if (Berth) { LieAboard(Dt); }
	else { TickDownedGround(Dt); }
}

void ASpaceNpc::GoDown(AActor* By)
{
	// (On the ground it is FallsWounded that says who does, and their health may have gone below nothing already.)
	if (bDowned || (Berth && Health <= 0.0))
	{
		return;
	}
	LetGoPortSeat();
	if (Berth && !bBoarder)
	{
		SpaceCrewOps::ReleaseCrewClaimOnShip(Berth, SpaceCrewOps::MakeCrewClaimantId(Called, PersonId));
		bHasSmartClaim = false;
		bArrivedAtSmartSlot = false;
		ActiveSmartClaim = FSpaceSmartObjectClaim();
	}
	Health = 1.0;
	bDowned = true;
	bSurrendered = false;
	BleedLeft = 45.0 + 10.0 * Skill;
	DownedFor = 0.0;
	DownedBy = By;
	PatchFor = 0.0;
	CrouchAboard = 0.0;
	Route.Reset();
	Doing_ = FDuty();
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Ignore);
	// (On the ground it falls out of their hands as they go down: TickDownedGround. It was gone at the very shot.)
	static const bool bPriorDropGun = FParse::Param(FCommandLine::Get(), TEXT("PriorBuckle"));
	if (Berth || bPriorDropGun || !bGunShown || GunBite <= 0. || !bIsMetaHumanBody) { ShowGun(false); }
	RiseFor = 0.0;
	PickFall(By ? By->GetActorLocation() : GetActorLocation() + Facing * 100.0);
	if (!Berth)
	{
		LeaveCover();
		LetGoOfMate();
		StandWhereSeen();
		ReleaseActiveSmartClaim();
		Way.Reset();
		bLaidDown = false;
	}
	Say(TEXT("Agh! I'm hit, I'm down!"), 3000.0);
}

void ASpaceNpc::Revive(const double Share)
{
	if (!bDowned)
	{
		return;
	}
	if (Share <= 0.0)
	{
		BleedLeft = 1.0e9; // stable: down, but no longer dying
		return;
	}
	bDowned = false;
	Health = FMath::Max(1.0, MaxHealth * Share);
	if (const USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Body->GetAnimInstance()); Pose && (Pose->bIsDead || bLaidDown)) { RiseFor = bLaidDown ? SpaceDowned::RiseSec : 2.6; }
	DownedFor = 0.0;
	BleedLeft = 0.0;
	Route.Reset();
	Doing_ = FDuty();
	Capsule->SetCollisionResponseToChannel(ECC_Pawn, ECR_Block);
}

void ASpaceNpc::Surrender()
{
	if (bSurrendered || Health <= 0.0)
	{
		return;
	}
	if (Berth && !bBoarder)
	{
		SpaceCrewOps::ReleaseCrewClaimOnShip(Berth, SpaceCrewOps::MakeCrewClaimantId(Called, PersonId));
		bHasSmartClaim = false;
		bArrivedAtSmartSlot = false;
		ActiveSmartClaim = FSpaceSmartObjectClaim();
	}
	bSurrendered = true;
	Route.Reset();
	Doing_ = FDuty();
	ShowGun(false);
	bGunShown = false;
	static const TCHAR* Words[] = {TEXT("Enough! I yield!"), TEXT("Don't shoot! I'm done!"), TEXT("All right, all right. Hands up.")};
	Say(Words[PersonId >= 0 ? PersonId % 3 : 0], 4000.0);
}

void ASpaceNpc::KeepFooting(USpaceAnimInstance& Pose, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorSeaLegs"));
	if (bPrior || !Berth) { Pose.Sea = {}; return; }
	const FVector Push = GetActorQuat().UnrotateVector(Berth->GetActorQuat().RotateVector(Berth->DeckFelt()));
	Pose.Sea = SeaLegs.Step(Dt, -Push.Y, Push.X, Skill / 3.0, FMath::Frac(GetUniqueID() * 0.6180339));
}

void ASpaceNpc::PresentAboard(const double Dt, const double Speed)
{
	// Their place on her floor, lower for a crouch or on their knees; their gun out if they have one and a fight is on.
	const bool bFight = bBoarder || (Doing_.Kind != EDuty::Post && Doing_.Kind != EDuty::Shelter && Doing_.Kind != EDuty::Tend);
	KneelFor = FMath::FInterpConstantTo(KneelFor, bSurrendered ? 1.0 : 0.0, Dt, 2.5);
	// (Only the old bodies are let down whole. The others bend their legs, with their feet left where they are.)
	static const bool bPriorLow = FParse::Param(FCommandLine::Get(), TEXT("PriorCrouchAboard"));
	const double Low = bIsMetaHumanBody && !bPriorLow ? 0.0 : FMath::Max(KneelDropCm * FMath::SmoothStep(0.0, 1.0, KneelFor), CrouchDropCm * FMath::SmoothStep(0.0, 1.0, CrouchAboard));
	FloorAt = Berth->FromShipM(AtM);
	Facing = Berth->GetActorQuat().RotateVector(FaceM).GetSafeNormal(UE_SMALL_NUMBER, Berth->GetActorForwardVector());
	Facing = (Facing - Up * FVector::DotProduct(Facing, Up)).GetSafeNormal(UE_SMALL_NUMBER, Berth->GetActorForwardVector());
	SetActorLocationAndRotation(FloorAt + Up * (91.0 * GetActorScale3D().Z - Low), FRotationMatrix::MakeFromZX(Up, Facing).ToQuat());
	const bool bArmedNow = bFight && IsArmed() && !bSurrendered;
	ShowGun(bArmedNow);
	if (USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Body->GetAnimInstance()))
	{
		Pose->GroundVelocity = FVector2D(Speed * 0.01, 0.0);
		Pose->bInAir = false;
		Pose->Stance = bArmedNow ? ESpaceStance::Rifle : ESpaceStance::Unarmed;
		Pose->AimPitchRad = 0.f;
		Pose->HeadYawRad = 0.f;
		Pose->HeadPitchRad = 0.f;

		// Retire legacy SitAstride (KneelPose / CrouchPoseAboard) for MetaHuman crew and boarders.
		if (bIsMetaHumanBody)
		{
			Pose->Ride.bOn = false;
		}
		else if (KneelFor > 0.3)
		{
			Pose->Ride = KneelPose(KneelDropCm * KneelFor);
			Pose->Ride.bOn = true;
		}
		else if (CrouchAboard > 0.3)
		{
			Pose->Ride = CrouchPoseAboard(CrouchDropCm * CrouchAboard);
			Pose->Ride.bOn = true;
		}
		else
		{
			Pose->Ride.bOn = false;
		}

		// Wire shipboard crew and boarders into the full MetaHuman animation, held-prop IK, and RigLogic face pipeline.
		SyncAnimBridgeAndFaceLod(Pose, Dt, Speed, Facing, Facing, bArmedNow);
		if (bIsMetaHumanBody)
		{
			Pose->Bridge.bMetaHumanPipelineActive = true;
			Pose->bYielding = bSurrendered && !bPriorLow;
			KeepFooting(*Pose, Dt);
			if ((KneelFor > 0.3 && bPriorLow) || CrouchAboard > 0.3)
			{
				Pose->Bridge.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::CombatCoverLow);
			}
			const int32 AboardNearRank = (ActiveNearFaceSlotIndex != INDEX_NONE) ? ActiveNearFaceSlotIndex : 0;
			if (bSurrendered)
			{
				Pose->Bridge.Mood = ESpaceConversationMood::Defensive;
				SpaceMetaHuman::UpdateFaceLodAndRigLogic(this, Pose->Bridge, AboardNearRank);
			}
			else if (bFight || bBoarder)
			{
				Pose->Bridge.Mood = ESpaceConversationMood::Angry;
				SpaceMetaHuman::UpdateFaceLodAndRigLogic(this, Pose->Bridge, AboardNearRank);
			}
		}

		// Sync calibrated two-handed weapon/prop left-hand IK directly onto USpaceAnimInstance aboard ships.
		FVector LeftPos = FVector::ZeroVector;
		FRotator LeftRot = FRotator::ZeroRotator;
		if (GetHeldPropLeftHandTargetWorld(LeftPos, LeftRot))
		{
			Pose->LeftHandIKTargetWorld = LeftPos;
			Pose->LeftHandIKRotationWorld = LeftRot;
			Pose->LeftHandIKAlpha = 1.0f;
		}
		else
		{
			Pose->LeftHandIKTargetWorld = FVector::ZeroVector;
			Pose->LeftHandIKRotationWorld = FRotator::ZeroRotator;
			Pose->LeftHandIKAlpha = 0.0f;
		}
	}
}

// --- the ship's company ------------------------------------------------------------------------------

const TCHAR* ASpaceGameMode::CompanyOrderName(const ECompanyOrder Order)
{
	switch (Order)
	{
	case ECompanyOrder::Repel: return TEXT("Repel boarders");
	case ECompanyOrder::HoldBridge: return TEXT("Hold the bridge");
	case ECompanyOrder::HoldEngines: return TEXT("Hold engineering");
	case ECompanyOrder::GuardHold: return TEXT("Guard the hold");
	case ECompanyOrder::OnMe: return TEXT("On me");
	default: return TEXT("Your own judgement");
	}
}

TArray<ASpaceNpc*> ASpaceGameMode::CompanyAboard() const
{
	TArray<ASpaceNpc*> Out;
	for (const TPair<FString, TObjectPtr<ASpaceNpc>>& Each : CrewAboard)
	{
		if (IsValid(Each.Value) && !Each.Value->IsDead() && Ship && Each.Value->IsAboard(Ship))
		{
			Out.Add(Each.Value);
		}
	}
	return Out;
}

void ASpaceGameMode::CrewCalls(const FString& Who, const FString& Words, const double Gap)
{
	if (Words.IsEmpty())
	{
		return;
	}
	UE_LOG(LogTemp, Display, TEXT("[aboard] %s: %s"), *Who, *Words);
	if (CallClock > 0.0 && Gap > 0.0)
	{
		return;
	}
	CallClock = Gap;
	// Over the ship's speakers: the captain hears it anywhere aboard, at the helm or on foot.
	if (Walker && (Walker->IsAboard() || (Ship && Ship->HasPilot())))
	{
		Walker->Hear(Who, Words);
	}
}

void ASpaceGameMode::OrderCompany(const ECompanyOrder Order)
{
	CompanyOrders = Order;
	// They act on it a beat later; the senior hands answer.
	CompanyClock = 0.6;
	static const TCHAR* Answers[] = {TEXT("Aye. As we see fit."), TEXT("Aye, captain. We'll go and get them."), TEXT("Aye. Falling back to the bridge."),
		TEXT("Aye. To engineering, all hands."), TEXT("Aye. Holding the hold."), TEXT("Aye. With you, captain.")};
	TArray<ASpaceNpc*> Crew = CompanyAboard();
	Crew.Sort([](const ASpaceNpc& A, const ASpaceNpc& B) { return A.SkillLevel() > B.SkillLevel(); });
	const double Now = GetWorld()->GetTimeSeconds();
	// A dangerous order (out after them, or along with the captain) is not carried out by everyone low in spirits: some
	// would sooner hold the bridge, and say so (the lower they are, the likelier; a veteran less so).
	Unwilling.Reset();
	const bool bDangerous = Order == ECompanyOrder::Repel || Order == ECompanyOrder::OnMe;
	int32 Answered = 0;
	for (ASpaceNpc* Each : Crew)
	{
		if (Each->IsOutOfIt())
		{
			continue;
		}
		double Spirits = 70.0;
		for (const FSpaceCrew& Hand : Economy.Crew())
		{
			Spirits = Hand.Name == Each->Name() ? Hand.Morale : Spirits;
		}
		// (A steady one is less put off by low spirits; a greedy one, more.)
		const FSpacePerson* Person = Factions.Person(Each->Person());
		const double Temper = Person && Person->Temper == ESpaceTemper::Steady ? 0.15 : Person && Person->Temper == ESpaceTemper::Greedy ? -0.1 : 0.0;
		if (bDangerous && Spirits < 35.0 && FMath::FRand() > Spirits / 35.0 + 0.15 * Each->SkillLevel() + Temper)
		{
			Unwilling.Add(Each->Name());
			Acks.Add(TPair<double, TPair<FString, FString>>(Now + 0.8 + 0.9 * Answered, TPair<FString, FString>(Each->Name(), TEXT("Not me, captain. Not out there. I'll hold the bridge."))));
			++Answered;
			continue;
		}
		if (Answered >= 2)
		{
			continue;
		}
		Acks.Add(TPair<double, TPair<FString, FString>>(Now + 0.5 + 0.9 * Answered + 0.2 * (3 - Each->SkillLevel()), TPair<FString, FString>(Each->Name(), Answers[static_cast<int32>(Order)])));
		++Answered;
	}
	UE_LOG(LogTemp, Display, TEXT("[aboard] the captain orders: %s"), CompanyOrderName(Order));
	if (Answered == 0)
	{
		Announce(TEXT("NOBODY ABOARD TO HEAR THE ORDER"));
	}
}

void ASpaceGameMode::TickCompany(const float DeltaSeconds)
{
	const double Now = GetWorld()->GetTimeSeconds();
	BraceRest = FMath::Max(BraceRest - DeltaSeconds, 0.0);
	for (int32 Index = Acks.Num() - 1; Index >= 0; --Index)
	{
		if (Now >= Acks[Index].Key)
		{
			CallClock = 0.0;
			CrewCalls(Acks[Index].Value.Key, Acks[Index].Value.Value, 0.8);
			Acks.RemoveAt(Index);
		}
	}
	CompanyClock -= DeltaSeconds;
	CallClock -= DeltaSeconds;
	if (!Ship || !Ship->Class().bWalkIn)
	{
		return;
	}

	// Build real ship operational telemetry (used both per-frame for DamageControl bonus & AnimBridge sync
	// and every 0.5 s for Docked / Cruise / RedAlert / DamageControl station planning).
	const FSpaceShipClass& ShipClassRef = Ship->Class();
	auto BuildTelemetrySnapshot = [&]() -> SpaceCrewOps::FShipOperationalTelemetry
	{
		SpaceCrewOps::FShipOperationalTelemetry Snap;
		Snap.bLanded = Ship->IsLanded();
		Snap.bActionStations = bActionStations || bAlertSounded || BreachClock >= 0.0;
		for (const ASpaceNpc* EachBoarder : Boarders)
		{
			if (IsValid(EachBoarder) && EachBoarder->IsAboard(Ship) && !EachBoarder->IsOutOfIt())
			{
				Snap.bBoardersAboard = true;
				break;
			}
		}
		if (Battle && !Ship->IsLanded())
		{
			for (const ASpaceRaider* Raider : Battle->Raiders())
			{
				if (Raider && Raider->IsFoeOfPlayer() && FVector::Dist(Raider->GetActorLocation(), Ship->GetActorLocation()) < 3000000.0)
				{
					Snap.bHostileCombatNear = true;
					break;
				}
			}
		}
		for (int32 RoomIdx = 0; RoomIdx < ShipClassRef.Compartments.Num(); ++RoomIdx)
		{
			Snap.bHasFire = Snap.bHasFire || FireIn(RoomIdx) > 0.0;
			Snap.bHasBreach = Snap.bHasBreach || IsBreached(RoomIdx);
		}
		Snap.bPlayerAtHelm = Ship->HasPilot();
		Snap.HullLevel = static_cast<float>(Ship->HullLevel());
		const FSpaceShipSystems& SysRef = Ship->Machinery();
		Snap.ShieldLevel = SysRef.Has(ESpaceBay::Shield) ? static_cast<float>(Ship->Shield()) : 1.0f;
		float MinPower = 1.0f;
		float MinCooler = 1.0f;
		for (const FSpaceBay& Bay : SysRef.Bays())
		{
			if (!Bay.IsFitted())
			{
				continue;
			}
			if (Bay.Kind == ESpaceBay::PowerPlant)
			{
				MinPower = FMath::Min(MinPower, Bay.Health);
			}
			else if (Bay.Kind == ESpaceBay::Cooler)
			{
				MinCooler = FMath::Min(MinCooler, Bay.Health);
			}
		}
		Snap.PowerHealth = MinPower;
		Snap.CoolerHealth = MinCooler;
		Snap.WorstSubsystemHealth = SysRef.WorstHealth();
		Snap.MaxSubsystemHeat = SysRef.MaxCoreHeat();
		Snap.CoreHeat = static_cast<float>(Ship->CoreHeat());
		Snap.SimTimeSec = Now;
		return Snap;
	};

	const SpaceCrewOps::FShipOperationalTelemetry LiveTelemetry = BuildTelemetrySnapshot();
	const SpaceCrewOps::EShipOperationalAlert LiveAlert = SpaceCrewOps::EvaluateAlertState(LiveTelemetry);

	// Per-frame live shipboard operational runtime:
	// 1) Sync MetaHuman USpaceAnimInstance::Bridge (HOTAS pilot helm with zero MFD occlusion, turret gunner twin-grip,
	//    engineering/console HandIK, and urgent WalkBrisk/JogSprint locomotion overlays).
	// 2) Apply strictly bounded DamageControl crew-repair & thermal relief bonuses while engineers actively work at stations.
	if (SpaceCrewOps::Internal::FShipRuntimeOpsLedger* ActiveLedger = SpaceCrewOps::Internal::GetShipOpsLedgers().Find(Ship))
	{
		const FVector ViewerWorldCm = Walker ? Walker->GetActorLocation() : Ship->GetActorLocation();
		TMap<int32, bool> ArrivedByClaimant;
		TMap<int32, int32> SkillByClaimant;

		for (const TPair<FString, TObjectPtr<ASpaceNpc>>& Pair : CrewAboard)
		{
			ASpaceNpc* Hand = Pair.Value.Get();
			if (!IsValid(Hand) || Hand->IsOutOfIt() || !Hand->IsAboard(Ship) || Hand->Duty().Kind == EDuty::Chore || Hand->TakesPortSeat())
			{
				continue;
			}
			const int32 Cid = SpaceCrewOps::MakeCrewClaimantId(Hand->Name(), Hand->Person());
			const SpaceCrewOps::FCrewStationAssignment* Assign = ActiveLedger->ActiveClaims.Find(Cid);
			if (!Assign || !Assign->SmartClaim.IsValid())
			{
				continue;
			}

			const bool bArrived = !Hand->IsWalkingAboard()
				&& FVector::Dist2D(Hand->ShipPoint(), Assign->StandShipM) < 0.95
				&& FMath::Abs(Hand->ShipPoint().Z - Assign->DeckFloorZM) < 0.65;
			ArrivedByClaimant.Add(Cid, bArrived);
			SkillByClaimant.Add(Cid, Hand->SkillLevel());

			if (USkeletalMeshComponent* BodyComp = Hand->BodyMesh())
			{
				if (USpaceAnimInstance* AnimInst = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()))
				{
					if (bArrived && Assign->bSeatedStation)
					{
						const bool bNativeShipStation = Assign->SmartClaim.SiteKey != ActiveLedger->OpsSiteKey
							&& Assign->SmartClaim.BuildingId >= 0
							&& Assign->SmartClaim.BuildingId < Ship->ShipSmartStationCount();
						const int32 StationIdx = bNativeShipStation
							? Assign->SmartClaim.BuildingId
							: SpaceCrewOps::Internal::MatchShipStationIndex(ShipClassRef, *Assign);
						Ship->SyncSeatedCrewAnimBridge(AnimInst, StationIdx, ViewerWorldCm);
					}
					else if (bArrived && !Assign->bSeatedStation)
					{
						AnimInst->Bridge.bMetaHumanPipelineActive = Hand->IsMetaHumanBody();
						AnimInst->Bridge.PlanetUpWorld = Ship->GetActorUpVector().GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
						AnimInst->Bridge.DesiredGroundVelLocalCm = FVector2D::ZeroVector;
						AnimInst->Bridge.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::OperateWallPanel);
						AnimInst->Bridge.bInSmartObjectSlot = true;
						const bool bChairOnly = (Assign->SmartClaim.SlotKindMask & (ESpaceSmartSlotKind::SitEngineeringChair | ESpaceSmartSlotKind::SitTurretGunner)) != 0u;
						AnimInst->Bridge.ActiveSlotKind = bChairOnly ? SpaceNpcSlotIds::StandConsoleOperate()
							: SpaceCrewOps::Internal::SlotKindNameFromMask(Assign->SmartClaim.SlotKindMask);
						AnimInst->Bridge.ContextualAnimAssetPath = bChairOnly ? FString() : Assign->SmartClaim.ContextualAnimPath;
						AnimInst->Bridge.bHasSeatHipTarget = false;
						if (Assign->SmartClaim.bHasHandIK)
						{
							AnimInst->Bridge.LeftHandIKWorldCm = Assign->SmartClaim.HandIKTargetWorldCm;
							AnimInst->Bridge.RightHandIKWorldCm = Assign->SmartClaim.HandIKTargetWorldCm;
							AnimInst->Bridge.HandIKAlpha = 1.0f;
							AnimInst->Bridge.LookAtWorldCm = Assign->SmartClaim.HandIKTargetWorldCm + AnimInst->Bridge.PlanetUpWorld * 22.0;
							AnimInst->Bridge.bHasLookAtTarget = true;
						}
						AnimInst->Bridge.ViewerDistanceCm = static_cast<float>(FVector::Dist(Hand->GetActorLocation(), ViewerWorldCm));
						if (Hand->IsMetaHumanBody())
						{
							const FVector StandUp = Ship->GetActorUpVector().GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
							const FVector StandFwd = (Assign->SmartClaim.FacingWorld - StandUp * FVector::DotProduct(Assign->SmartClaim.FacingWorld, StandUp))
								.GetSafeNormal(UE_SMALL_NUMBER, Ship->GetActorForwardVector());
							const FTransform StandWorldXf(
								FRotationMatrix::MakeFromXZ(StandFwd, StandUp).ToQuat(),
								Assign->SmartClaim.EntryStandWorldCm,
								FVector::OneVector);
							FSpacePilotFlightInputs StandInputs;
							StandInputs.TimeSec = static_cast<float>(Now);
							FSpaceShipErgonomicSolver StandSolver;
							AnimInst->SetShipErgonomicPose(StandSolver.EvaluateWorldPose(
								ESpaceShipStationAnimMode::EngineeringStandConsole,
								StandInputs,
								StandWorldXf,
								0.0f));
						}
					}
					else
					{
						AnimInst->SetShipErgonomicPose(FSpaceShipErgonomicPoseTarget());
						AnimInst->Bridge.bMetaHumanPipelineActive = Hand->IsMetaHumanBody();
						AnimInst->Bridge.PlanetUpWorld = Ship->GetActorUpVector().GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
						AnimInst->Bridge.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(
							SpaceCrewOps::LocomotionOverlayForUrgency(Assign->Urgency));
						AnimInst->Bridge.bInSmartObjectSlot = false;
						AnimInst->Bridge.ActiveSlotKind = NAME_None;
						AnimInst->Bridge.HandIKAlpha = 0.0f;
						AnimInst->Bridge.ViewerDistanceCm = static_cast<float>(FVector::Dist(Hand->GetActorLocation(), ViewerWorldCm));
					}
					if (Hand->IsMetaHumanBody())
					{
						const int32 CrewNearRank = (Hand->GetNearFaceSlotIndex() != INDEX_NONE) ? Hand->GetNearFaceSlotIndex() : 0;
						SpaceMetaHuman::UpdateFaceLodAndRigLogic(Hand, AnimInst->Bridge, CrewNearRank);
					}
				}
			}
		}

		// Strictly bounded DamageControl crew-repair & overheat relief bonus while engineers actively work at stations.
		if (LiveAlert == SpaceCrewOps::EShipOperationalAlert::DamageControl && DeltaSeconds > 0.0f)
		{
			const SpaceCrewOps::FCrewRepairBonusResult Bonus = SpaceCrewOps::ComputeBoundedCrewRepairBonus(
				LiveAlert, LiveTelemetry, ActiveLedger->ActiveClaims, ArrivedByClaimant, SkillByClaimant);
			if (Bonus.ActiveEngineersAtStations > 0)
			{
				if (Bonus.SubsystemRepairPerSec > 0.0f)
				{
					FSpaceShipSystems& SysMut = Ship->Machinery();
					TArray<FSpaceFault> Faults = SysMut.Faults(0.95f);
					if (RepairFirst != ESpaceBay::Count)
					{
						Faults.StableSort([&SysMut, FirstKind = RepairFirst](const FSpaceFault& A, const FSpaceFault& B)
						{
							const int32 BayA = A.bConduit ? (SysMut.Conduits().IsValidIndex(A.Index) ? SysMut.Conduits()[A.Index].To : -1) : A.Index;
							const int32 BayB = B.bConduit ? (SysMut.Conduits().IsValidIndex(B.Index) ? SysMut.Conduits()[B.Index].To : -1) : B.Index;
							const bool bMatchA = SysMut.Bays().IsValidIndex(BayA) && SysMut.Bays()[BayA].Kind == FirstKind;
							const bool bMatchB = SysMut.Bays().IsValidIndex(BayB) && SysMut.Bays()[BayB].Kind == FirstKind;
							return bMatchA > bMatchB;
						});
					}
					for (const FSpaceFault& Fault : Faults)
					{
						const float Limit = Fault.bConduit ? 1.0f : SysMut.FieldLimit(Fault.Index);
						if (Fault.Health < Limit - 0.01f)
						{
							SysMut.Mend(Fault, Bonus.SubsystemRepairPerSec * DeltaSeconds, /*bYard=*/false);
							Ship->MarkWorked(Fault);
							break;
						}
					}
				}
				if (Bonus.CoolingAssistPerSec > 0.0f)
				{
					Ship->Machinery().VentHeat(Bonus.CoolingAssistPerSec * DeltaSeconds);
				}
				if (Bonus.HullStabilizePerSec > 0.0f && Ship->HullLevel() < SpaceCrewOps::DamageIntegrityThreshold)
				{
					const double MaxGain = FMath::Max(0.0, static_cast<double>(SpaceCrewOps::DamageIntegrityThreshold) - Ship->HullLevel());
					Ship->MendHull(FMath::Min(MaxGain, static_cast<double>(Bonus.HullStabilizePerSec) * DeltaSeconds));
				}
			}
		}
	}

	if (CompanyClock > 0.0)
	{
		return;
	}
	CompanyClock = 0.5;
	const FSpaceShipClass& Kind = Ship->Class();
	TArray<ASpaceNpc*> Crew = CompanyAboard();
	TArray<ASpaceNpc*> Standing;
	for (ASpaceNpc* Each : Crew)
	{
		if (!Each->IsOutOfIt())
		{
			Standing.Add(Each);
		}
	}
	TArray<ASpaceNpc*> Foes;
	TArray<ASpaceNpc*> GaveUp;
	for (ASpaceNpc* Each : Boarders)
	{
		if (IsValid(Each) && Each->IsAboard(Ship) && !Each->IsDead())
		{
			if (!Each->IsOutOfIt())
			{
				Foes.Add(Each);
			}
			else if (Each->HasGivenUp())
			{
				GaveUp.Add(Each);
			}
		}
	}
	const bool bBreach = BreachClock >= 0.0;
	const bool bWas = bActionStations;
	bActionStations = Foes.Num() > 0 || bBreach || bAlertSounded;
	Ship->SetAlarm(bActionStations);
	// The senior hand on their feet: who calls things out.
	ASpaceNpc* Senior = nullptr;
	for (ASpaceNpc* Each : Standing)
	{
		const bool bSecurity = Each->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Security);
		const bool bSeniorSecurity = Senior && Senior->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Security);
		if (!Senior || (bSecurity && !bSeniorSecurity) || (bSecurity == bSeniorSecurity && Each->SkillLevel() > Senior->SkillLevel()))
		{
			Senior = Each;
		}
	}
	const FString Caller = Senior ? Senior->Name() : FString(TEXT("Ship"));
	if (bActionStations && !bWas)
	{
		CallClock = 0.0;
		CrewCalls(Caller, bBreach && Foes.IsEmpty() ? TEXT("Action stations! They're cutting through the door. Stand to!")
			: Foes.IsEmpty() ? TEXT("Action stations, all hands! Stand to!") : TEXT("Boarders! Action stations, all hands!"));
	}
	else if (!bActionStations && bWas)
	{
		CallClock = 0.0;
		CrewCalls(Caller, TEXT("All clear. Stand down, back to your posts."));
		CompanyOrders = ECompanyOrder::OwnJudgement;
	}
	// Our own who are down: called, once each.
	for (ASpaceNpc* Each : Crew)
	{
		if (Each->IsDown() && !CrewDownCalled.Contains(Each->Name()))
		{
			CrewDownCalled.Add(Each->Name());
			CallClock = 0.0;
			CrewCalls(Senior && Senior != Each ? Senior->Name() : FString(TEXT("Ship")), FString::Printf(TEXT("Man down! %s is down!"), *Each->Name()));
		}
		else if (!Each->IsDown() && CrewDownCalled.Contains(Each->Name()))
		{
			CrewDownCalled.Remove(Each->Name());
		}
	}

	// Where the boarders are: the compartment of whichever of them has got nearest her bridge.
	const int32 Bridge = Kind.RoomNamed(TEXT("bridge"));
	const int32 Engines = Kind.RoomNamed(TEXT("engineering"));
	const int32 HoldRoom = Kind.RoomNamed(TEXT("cargo"));
	const int32 EntryRoom = Kind.Passes.IsValidIndex(Kind.EntryPass) ? Kind.Passes[Kind.EntryPass].Room[1] : -1;
	int32 FoeRoom = -1;
	int32 FoeHops = 1000;
	for (const ASpaceNpc* Each : Foes)
	{
		const int32 Room = Kind.RoomOf(Each->ShipPoint());
		const int32 Hops = Bridge >= 0 ? Kind.Hops(Room, Bridge) : 0;
		if (Room >= 0 && Hops < FoeHops)
		{
			FoeRoom = Room;
			FoeHops = Hops;
		}
	}
	if (FoeRoom < 0 && Foes.IsEmpty() && (bBreach || bAlertSounded))
	{
		FoeRoom = EntryRoom;
	}
	if (Foes.Num() > 0 && FoeRoom >= 0 && FoeRoom != Party.CalledRoom)
	{
		Party.CalledRoom = FoeRoom;
		CrewCalls(Caller, FString::Printf(TEXT("Boarders in %s!"), *RoomWords(Kind, FoeRoom)), 1.5);
	}

	TMap<ASpaceNpc*, ASpaceNpc::FDuty> Given;
	// How near the fight someone is: a boarder in the same compartment, or close.
	const auto Engaged = [&Kind, &Foes](const ASpaceNpc* Who)
	{
		const int32 Room = Kind.RoomOf(Who->ShipPoint());
		for (const ASpaceNpc* Foe : Foes)
		{
			if (FVector::Dist(Foe->ShipPoint(), Who->ShipPoint()) < 8.0 || (Room >= 0 && Kind.RoomOf(Foe->ShipPoint()) == Room))
			{
				return true;
			}
		}
		return false;
	};
	const auto Nearest = [&Standing, &Given, &Engaged](const FVector& AtM, const TFunctionRef<bool(const ASpaceNpc*)> Fits, const AActor* Already = nullptr) -> ASpaceNpc*
	{
		// Whoever is already about it keeps it (no handing it back and forth as one or the other is a step nearer).
		for (ASpaceNpc* Each : Standing)
		{
			if (Already && !Given.Contains(Each) && Each->Duty().Who.Get() == Already && (Each->Duty().Kind == EDuty::Tend || Each->Duty().Kind == EDuty::Secure))
			{
				return Each;
			}
		}
		ASpaceNpc* Best = nullptr;
		double BestM = 1.0e9;
		for (ASpaceNpc* Each : Standing)
		{
			const double M = FVector::Dist(Each->ShipPoint(), AtM);
			if (!Given.Contains(Each) && !Engaged(Each) && Fits(Each) && M < BestM)
			{
				Best = Each;
				BestM = M;
			}
		}
		return Best;
	};
	// The helm: with the captain away from the seat in flight, her pilot (else her navigator) takes it, unless the
	// fight is in the compartment the controls are in.
	Helmsman = nullptr;
	if (!Ship->HasPilot() && !Ship->IsLanded() && Ship->JumpState() == ASpaceShip::EJump::None)
	{
		ASpaceNpc* Best = nullptr;
		for (ASpaceNpc* Each : Standing)
		{
			const int32 Trade = Each->CrewTradeOf();
			const int32 Rank = Trade == static_cast<int32>(FSpaceCrew::ERole::Pilot) ? 2 : Trade == static_cast<int32>(FSpaceCrew::ERole::Navigator) ? 1 : 0;
			const int32 BestRank = !Best ? -1 : Best->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Pilot) ? 2 : Best->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Navigator) ? 1 : 0;
			if (Rank > 0 && (Rank > BestRank || (Rank == BestRank && Each->SkillLevel() > Best->SkillLevel())))
			{
				Best = Each;
			}
		}
		const int32 Controls = Kind.RoomOf(Kind.StandBySeatM);
		bool bFightAtControls = false;
		for (const ASpaceNpc* Foe : Foes)
		{
			bFightAtControls = bFightAtControls || (Controls >= 0 && Kind.RoomOf(Foe->ShipPoint()) == Controls);
		}
		if (Best && !bFightAtControls)
		{
			ASpaceNpc::FDuty Duty;
			Duty.Kind = EDuty::Helm;
			Duty.AtM = Kind.StandBySeatM;
			Duty.SeatM = Kind.SeatM - FVector(0.1, 0.0, 0.0);
			Duty.FaceM = FVector::ForwardVector;
			Duty.Words = FString::Printf(TEXT("at the helm: %s"), *FString(HelmOrderName(HelmOrders)).ToLower());
			Given.Add(Best, Duty);
			Helmsman = Best;
		}
	}
	// The downed tended first (by whoever has a kit, else whoever is free), where it is safe to get to them; and those
	// whose bleeding was stopped without a kit, got up as soon as there is one to hand (theirs, a mate's, the stores').
	const auto KitFor = [this](const ASpaceNpc* Hurt)
	{
		const FSpacePerson* Theirs = Factions.Person(Hurt->Person());
		if ((Theirs && (Theirs->Pack.Count(TEXT("medkit")) > 0 || Theirs->Pack.Count(TEXT("stim")) > 0)) || Economy.Hold().Count(TEXT("medkit")) > 0 || Economy.Hold().Count(TEXT("stim")) > 0)
		{
			return true;
		}
		for (const ASpaceNpc* Mate : CompanyAboard())
		{
			const FSpacePerson* Person = Factions.Person(Mate->Person());
			if (!Mate->IsOutOfIt() && Person && (Person->Pack.Count(TEXT("medkit")) > 0 || Person->Pack.Count(TEXT("stim")) > 0))
			{
				return true;
			}
		}
		return false;
	};
	for (ASpaceNpc* Each : Crew)
	{
		if (!Each->IsDown() || (Each->IsStable() && !KitFor(Each)) || Engaged(Each))
		{
			continue;
		}
		ASpaceNpc* Medic = Nearest(Each->ShipPoint(), [this](const ASpaceNpc* Who)
		{
			const FSpacePerson* Person = Factions.Person(Who->Person());
			return Person && (Person->Pack.Count(TEXT("medkit")) > 0 || Person->Pack.Count(TEXT("stim")) > 0);
		}, Each);
		Medic = Medic ? Medic : Nearest(Each->ShipPoint(), [](const ASpaceNpc*) { return true; }, Each);
		if (Medic)
		{
			ASpaceNpc::FDuty Duty;
			Duty.Kind = EDuty::Tend;
			Duty.Who = Each;
			Duty.AtM = Each->ShipPoint();
			Duty.Words = FString::Printf(TEXT("patching up %s"), *Each->Name());
			Given.Add(Medic, Duty);
		}
	}
	// Those who have given up, taken by someone armed.
	for (ASpaceNpc* Each : GaveUp)
	{
		if (Engaged(Each) && Foes.Num() > 0)
		{
			continue;
		}
		if (ASpaceNpc* Guard = Nearest(Each->ShipPoint(), [](const ASpaceNpc* Who) { return Who->IsArmed(); }, Each))
		{
			ASpaceNpc::FDuty Duty;
			Duty.Kind = EDuty::Secure;
			Duty.Who = Each;
			Duty.AtM = Each->ShipPoint();
			Duty.Words = FString::Printf(TEXT("taking %s prisoner"), *Each->Name());
			Given.Add(Guard, Duty);
		}
	}

	// Damage control: two to each fire, one (an engineer first) to each breach; while boarders are aboard, only those
	// without arms (the armed are fighting), and not where the boarders are.
	for (int32 Room = 0; Room < Kind.Compartments.Num(); ++Room)
	{
		const bool bFire = FireIn(Room) > 0.0;
		const bool bHole = IsBreached(Room);
		if (!bFire && !bHole)
		{
			continue;
		}
		bool bFoesThere = false;
		for (const ASpaceNpc* Foe : Foes)
		{
			bFoesThere = bFoesThere || Kind.RoomOf(Foe->ShipPoint()) == Room;
		}
		if (bFoesThere)
		{
			continue;
		}
		const FVector Middle = Kind.Compartments[Room].Box.GetCenter();
		const auto Free = [&](const ASpaceNpc* Who) { return Who != Helmsman.Get() && (Foes.IsEmpty() || !Who->IsArmed()); };
		for (int32 Slot = 0; bFire && Slot < 2; ++Slot)
		{
			if (ASpaceNpc* Hand = Nearest(Middle, Free))
			{
				ASpaceNpc::FDuty Duty;
				Duty.Kind = EDuty::Firefight;
				Duty.AtM = Kind.ShelterSpot(Room, Slot, Middle + FVector(1.0, 0.0, 0.0));
				Duty.FaceM = (Middle - Duty.AtM).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector);
				Duty.Words = FString::Printf(TEXT("fighting the fire in %s"), *RoomWords(Kind, Room));
				Given.Add(Hand, Duty);
			}
		}
		if (bHole)
		{
			ASpaceNpc* Hand = Nearest(BreachPoints[Room], [&](const ASpaceNpc* Who) { return Free(Who) && Who->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Engineer); });
			Hand = Hand ? Hand : Nearest(BreachPoints[Room], Free);
			if (Hand)
			{
				ASpaceNpc::FDuty Duty;
				Duty.Kind = EDuty::Patch;
				Duty.AtM = BreachPoints[Room];
				Duty.FaceM = (BreachPoints[Room] - Middle).GetSafeNormal2D(UE_SMALL_NUMBER, FVector::ForwardVector);
				Duty.Words = FString::Printf(TEXT("patching the breach in %s"), *RoomWords(Kind, Room));
				Given.Add(Hand, Duty);
			}
		}
	}
	if (bActionStations)
	{
		// Is there a fight in space as well? Her gunners stay on her turrets for that.
		bool bSpaceFight = false;
		if (Battle && !Ship->IsLanded())
		{
			for (const ASpaceRaider* Raider : Battle->Raiders())
			{
				bSpaceFight = bSpaceFight || (Raider && Raider->IsFoeOfPlayer() && FVector::Dist(Raider->GetActorLocation(), Ship->GetActorLocation()) < 3000000.0);
			}
		}
		ECompanyOrder Order = CompanyOrders;
		const bool bCaptainOnFoot = Walker && Walker->IsAboard() && Walker->ShipOf() == Ship && !Walker->IsDown() && !Ship->HasPilot();
		if (Order == ECompanyOrder::OnMe && !bCaptainOnFoot)
		{
			Order = ECompanyOrder::OwnJudgement;
		}
		const int32 Held = Order == ECompanyOrder::HoldBridge ? Bridge : Order == ECompanyOrder::HoldEngines ? Engines : Order == ECompanyOrder::GuardHold ? HoldRoom : -1;
		if ((Order == ECompanyOrder::HoldBridge || Order == ECompanyOrder::HoldEngines || Order == ECompanyOrder::GuardHold) && Held < 0)
		{
			Order = ECompanyOrder::OwnJudgement;
		}
		// Who fights: everyone armed, but her gunners stay at their guns while there is a fight outside too (unless it is in their compartment).
		int32 SecurityUp = 0;
		for (const ASpaceNpc* Each : Standing)
		{
			SecurityUp += Each->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Security) && Each->HealthShare() > 0.4 ? 1 : 0;
		}
		int32 FoesFit = 0;
		for (const ASpaceNpc* Each : Foes)
		{
			FoesFit += Each->HealthShare() > 0.4 ? 1 : 0;
		}
		// The crew's own judgement: hunt them once there are enough to; else hold the first doorway between them and the bridge.
		const bool bHunt = Order == ECompanyOrder::Repel || (Order == ECompanyOrder::OwnJudgement && Foes.Num() > 0 && (SecurityUp >= FoesFit + 1 || FoeRoom == Bridge));
		int32 LinePass = -1;
		int32 LineRoom = -1;
		if (Order == ECompanyOrder::OwnJudgement && !bHunt)
		{
			if (Foes.IsEmpty() && Kind.Passes.IsValidIndex(Kind.EntryPass))
			{
				// They are not in yet: stand to inside the way they will come.
				LinePass = Kind.EntryPass;
				LineRoom = EntryRoom;
			}
			else
			{
				const TArray<int32> Way = Kind.PassesBetween(FoeRoom, Bridge >= 0 ? Bridge : FoeRoom);
				if (Way.Num() > 0)
				{
					LinePass = Way[0];
					const FSpacePassSpec& Pass = Kind.Passes[LinePass];
					LineRoom = Pass.Room[0] == FoeRoom ? Pass.Room[1] : Pass.Room[0];
				}
			}
		}
		// The passes into the room to be held, the one nearest the boarders first.
		TArray<int32> Into;
		if (Held >= 0)
		{
			for (int32 Index = 0; Index < Kind.Passes.Num(); ++Index)
			{
				if (Kind.Passes[Index].Room[0] == Held || Kind.Passes[Index].Room[1] == Held)
				{
					Into.Add(Index);
				}
			}
			const int32 From = FoeRoom >= 0 ? FoeRoom : EntryRoom;
			Into.Sort([&Kind, From, Held](const int32 A, const int32 B)
			{
				const auto Far = [&](const int32 P) { const FSpacePassSpec& Pass = Kind.Passes[P]; return Kind.Hops(From, Pass.Room[0] == Held ? Pass.Room[1] : Pass.Room[0]); };
				return Far(A) < Far(B);
			});
		}
		// Where the unarmed keep out of it: the compartment furthest from the boarders (the held one, if one is held).
		int32 Haven = Held;
		if (Haven < 0)
		{
			int32 Best = -1;
			for (int32 Room = 0; Room < Kind.Compartments.Num(); ++Room)
			{
				const int32 Hops = FoeRoom >= 0 ? Kind.Hops(FoeRoom, Room) : 0;
				if (Hops < 50 && (Haven < 0 || Hops > Best || (Hops == Best && Room == Bridge)))
				{
					Haven = Room;
					Best = Hops;
				}
			}
		}
		int32 HoldSlot = 0;
		int32 ShelterSlot = 0;
		int32 FollowSlot = 0;
		for (ASpaceNpc* Each : Standing)
		{
			if (Given.Contains(Each))
			{
				continue;
			}
			ASpaceNpc::FDuty Duty;
			const int32 Trade = Each->CrewTradeOf();
			const bool bGunner = Trade == static_cast<int32>(FSpaceCrew::ERole::Gunner);
			const bool bEngineer = Trade == static_cast<int32>(FSpaceCrew::ERole::Engineer);
			if (!Each->IsArmed())
			{
				// An engineer keeps the machinery going while the fight is well away from it; otherwise, out of it.
				if (bEngineer && Engines >= 0 && (FoeRoom < 0 || Kind.Hops(FoeRoom, Engines) >= 2) && Held < 0)
				{
					Duty.Kind = EDuty::Post;
					Duty.Words = TEXT("keeping the machinery going");
				}
				else
				{
					Duty.Kind = EDuty::Shelter;
					Duty.AtM = Kind.ShelterSpot(Haven, ShelterSlot++, FoeRoom >= 0 ? Kind.Compartments[FoeRoom].Box.GetCenter() : FVector::ZeroVector);
					Duty.FaceM = Kind.Compartments.IsValidIndex(Haven) ? (Kind.Compartments[Haven].Box.GetCenter() - Duty.AtM).GetSafeNormal2D() : FVector::ForwardVector;
					Duty.Words = FString::Printf(TEXT("keeping out of it in %s"), *RoomWords(Kind, Haven));
				}
			}
			else if (bGunner && bSpaceFight && !Engaged(Each))
			{
				Duty.Kind = EDuty::Post;
				Duty.Words = TEXT("on the turret");
			}
			else if (Unwilling.Contains(Each->Name()) && (Order == ECompanyOrder::Repel || Order == ECompanyOrder::OnMe) && Bridge >= 0)
			{
				// (Would not go: holding the bridge door from inside it instead.)
				int32 BridgeDoor = -1;
				for (int32 Index = 0; Index < Kind.Passes.Num() && BridgeDoor < 0; ++Index)
				{
					BridgeDoor = Kind.Passes[Index].Room[0] == Bridge || Kind.Passes[Index].Room[1] == Bridge ? Index : BridgeDoor;
				}
				FVector At, Face;
				if (Kind.HoldSpot(BridgeDoor, Bridge, HoldSlot++, At, Face))
				{
					Duty.Kind = EDuty::Hold;
					Duty.AtM = At;
					Duty.FaceM = Face;
					Duty.Words = TEXT("holding the bridge (would not go)");
				}
			}
			else if (Order == ECompanyOrder::OnMe)
			{
				Duty.Kind = EDuty::Follow;
				Duty.Who = Walker;
				Each->SetFollowSlot(FollowSlot++);
				Duty.Words = TEXT("with you");
			}
			else if (bHunt && Foes.Num() > 0)
			{
				// After the nearest of them.
				ASpaceNpc* Target = nullptr;
				for (ASpaceNpc* Foe : Foes)
				{
					Target = !Target || FVector::Dist(Foe->ShipPoint(), Each->ShipPoint()) < FVector::Dist(Target->ShipPoint(), Each->ShipPoint()) ? Foe : Target;
				}
				Duty.Kind = EDuty::Hunt;
				Duty.Who = Target;
				Duty.Words = TEXT("after the boarders");
			}
			else if (Held >= 0 && Into.Num() > 0)
			{
				// Two to the doorway nearest the boarders, then one to each of the others, round again.
				const int32 Slot = HoldSlot++;
				const int32 Pass = Slot < 2 ? Into[0] : Into[(Slot - 2) % Into.Num()];
				const int32 Rank = Slot < 2 ? Slot : 2 + (Slot - 2) / Into.Num();
				FVector At, Face;
				if (Kind.HoldSpot(Pass, Held, Rank, At, Face))
				{
					Duty.Kind = EDuty::Hold;
					Duty.AtM = At;
					Duty.FaceM = Face;
					Duty.Words = PassWords(Kind, Pass);
				}
			}
			else if (LinePass >= 0)
			{
				FVector At, Face;
				if (Kind.HoldSpot(LinePass, LineRoom, HoldSlot++, At, Face))
				{
					Duty.Kind = EDuty::Hold;
					Duty.AtM = At;
					Duty.FaceM = Face;
					Duty.Words = PassWords(Kind, LinePass);
				}
			}
			else if (Foes.Num() > 0)
			{
				Duty.Kind = EDuty::Hunt;
				Duty.Words = TEXT("after the boarders");
			}
			Given.Add(Each, Duty);
		}
	}
	// No fight aboard: the watches. With four or more aboard they keep two by turns (the ship's day in two); fewer keep
	// the one, and take their meals in turn. Off watch: something from the galley, a meal at the mess, then their berth
	// until it is nearly time again. A fight outside (or an alarm) turns everyone out.
	bool bAllHands = bActionStations;
	for (int32 Room = 0; Room < Kind.Compartments.Num(); ++Room)
	{
		bAllHands = bAllHands || FireIn(Room) > 0.0 || IsBreached(Room);
	}
	Ship->SetAlarm(bAllHands);
	if (!bAllHands && Battle && !Ship->IsLanded())
	{
		for (const ASpaceRaider* Raider : Battle->Raiders())
		{
			bAllHands = bAllHands || (Raider && Raider->IsFoeOfPlayer() && FVector::Dist(Raider->GetActorLocation(), Ship->GetActorLocation()) < 3000000.0);
		}
	}
	if (!bAllHands && LiveAlert != SpaceCrewOps::EShipOperationalAlert::DamageControl
		&& LiveAlert != SpaceCrewOps::EShipOperationalAlert::RedAlert
		&& (!Ship->IsLanded() || FSpaceCrewTake::WantsRest())
		&& (Kind.Bunks.Num() > 0 || Kind.Mess.Num() > 0))
	{
		TArray<ASpaceNpc*> Order = Standing;
		Order.Sort([](const ASpaceNpc& A, const ASpaceNpc& B) { return A.Name() < B.Name(); });
		constexpr double WatchSeconds = 600.0;
		const double Clock = Economy.Now();
		const int32 WatchNow = static_cast<int32>(Clock / WatchSeconds) % 2;
		const double Into = FMath::Fmod(Clock, WatchSeconds);
		const bool bTwoWatches = Order.Num() >= 4;
		int32 Seat = 0;
		int32 Bunk = 0;
		bool bFaults = false;
		for (const FSpaceFault& Fault : Ship->Machinery().Faults(0.5f))
		{
			bFaults = bFaults || !Fault.Name.IsEmpty();
		}
		for (int32 Index = 0; Index < Order.Num(); ++Index)
		{
			ASpaceNpc* Each = Order[Index];
			if (Given.Contains(Each) || Each == Helmsman.Get())
			{
				continue;
			}
			// (An engineer with something badly wanting mending is up for it, watch or no watch.)
			const bool bEngineer = Each->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Engineer);
			const bool bOnWatch = (bTwoWatches ? Index % 2 == WatchNow : true) || (bEngineer && bFaults);
			ASpaceNpc::FDuty Duty;
			if (bOnWatch)
			{
				// One watch for all: each takes a meal break of a minute and a bit, in turn.
				const double Break = FMath::Fmod(Into + Index * (WatchSeconds / FMath::Max(Order.Num(), 1)), WatchSeconds);
				// (No mess in a small ship: they turn in for a while instead, one at a time, and the rest keep her.)
				if (!bTwoWatches && Order.Num() >= 2 && Kind.Mess.IsEmpty() && Kind.Bunks.Num() > 0 && Break < 110.0 && !(bEngineer && bFaults))
				{
					Duty.Kind = EDuty::Rest;
				}
				else if (!bTwoWatches && FSpaceCrewTake::WantsRest() && Each->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Quartermaster) && Kind.Bunks.Num() > 0)
				{
					Duty.Kind = EDuty::Rest; // (for the test stage that watches somebody turn in)
				}
				else if (bTwoWatches || bEngineer || Break > 75.0 || Kind.Mess.IsEmpty())
				{
					// Leave on-watch crew free for live Smart-Object operational station assignment below.
					continue;
				}
				else { Duty.Kind = Break < 15.0 && !Kind.GalleyM.IsZero() ? EDuty::Galley : EDuty::Mess; }
			}
			else
			{
				// Off watch: the galley, the mess, the berth; up again a little before their watch.
				const double Off = FMath::Fmod(Into + Index * 23.0, WatchSeconds);
				Duty.Kind = Off < 15.0 && !Kind.GalleyM.IsZero() ? EDuty::Galley : Off < 95.0 && Kind.Mess.Num() > 0 ? EDuty::Mess
					: Off < WatchSeconds - 50.0 && Kind.Bunks.Num() > 0 ? EDuty::Rest : EDuty::Mess;
				if (Duty.Kind == EDuty::Mess && Kind.Mess.IsEmpty())
				{
					continue;
				}
			}
			if (Duty.Kind == EDuty::Galley)
			{
				Duty.AtM = Kind.GalleyM;
				Duty.FaceM = Kind.GalleyFaces;
				Duty.Words = TEXT("off watch, at the galley");
			}
			else if (Duty.Kind == EDuty::Mess)
			{
				const FSpacePostSpec& Stool = Kind.Mess[Seat++ % Kind.Mess.Num()];
				Duty.AtM = Stool.AtM;
				Duty.SeatM = Stool.SeatM;
				Duty.FaceM = Stool.Faces;
				Duty.Words = TEXT("off watch, at the mess");
			}
			else if (Duty.Kind == EDuty::Rest)
			{
				if (Bunk >= Kind.Bunks.Num()) { continue; } // every berth taken: up and about until one is free
				const FSpaceBunkSpec& Berth = Kind.Bunks[Bunk++];
				Duty.AtM = Berth.StandM;
				Duty.SeatM = Berth.BedM;
				Duty.FaceM = Berth.Faces.GetSafeNormal2D(UE_SMALL_NUMBER, FVector::RightVector); // (their back to it, ready to sit)
				Duty.Words = TEXT("off watch, asleep");
			}
			else
			{
				continue;
			}
			Given.Add(Each, Duty);
		}
	}

	// Phase B VS3 — Live Shipboard Crew Operational AI (Docked / Cruise / RedAlert / DamageControl):
	// Uses the ship's real FSpaceSmartObjectRegistry for atomic non-overlapping station claims across all
	// walk-in hulls while preserving anti-boarder Hold/Hunt/Shelter/Tend/Secure and Firefight/Patch duties.
	{
		SpaceCrewOps::Internal::PruneStaleShipLedgers();
		SpaceCrewOps::Internal::FShipRuntimeOpsLedger& Ledger = SpaceCrewOps::Internal::GetShipOpsLedgers().FindOrAdd(Ship);
		const FTransform CurShipXf = Ship->GetActorTransform();
		const bool bClassChanged = Ledger.ClassId != Kind.Id || Ledger.OpsSiteKey == NAME_None;
		const bool bShipMoved = FVector::DistSquared(CurShipXf.GetLocation(), Ledger.LastOpsRegisterXf.GetLocation()) > (50.0 * 50.0)
			|| CurShipXf.GetRotation().AngularDistance(Ledger.LastOpsRegisterXf.GetRotation()) > FMath::DegreesToRadians(1.0);
		if (bClassChanged || bShipMoved)
		{
			for (auto It = Ledger.ActiveClaims.CreateIterator(); It; ++It)
			{
				if (bClassChanged || It.Value().SmartClaim.SiteKey == Ledger.OpsSiteKey)
				{
					if (It.Value().SmartClaim.IsValid())
					{
						Ship->ShipSmartObjects().ReleaseClaim(It.Value().SmartClaim.ClaimHandle, It.Key());
					}
					It.RemoveCurrent();
				}
			}
			if (bClassChanged)
			{
				Ledger.ClaimedNpcById.Reset();
				Ledger.ClassId = Kind.Id;
				Ledger.OpsSiteKey = FName(*FString::Printf(TEXT("ship_ops_%s_%u"), Kind.Id.IsEmpty() ? TEXT("ship") : *Kind.Id, Ship->GetUniqueID()));
			}
			if (Ship->RegisteredShipSmartSlotCount() == 0)
			{
				Ship->RebuildShipSmartObjects();
			}
			const bool bNeedCoreStations = Ship->RegisteredShipSmartSlotCount() == 0;
			SpaceCrewOps::RegisterOperationalStationsForClass(Kind, CurShipXf, Ledger.OpsSiteKey, Ship->ShipSmartObjects(), bNeedCoreStations);
			Ledger.LastOpsRegisterXf = CurShipXf;
		}

		// Build active operational roster for crew not currently bound to anti-boarder combat, fire/breach, or off-watch rest.
		TArray<SpaceCrewOps::FCrewRosterMember> OpsRoster;
		TSet<int32> OpsRosterIds;
		TMap<int32, ASpaceNpc*> NpcByClaimantId;
		OpsRoster.Reserve(Standing.Num());
		for (ASpaceNpc* Each : Standing)
		{
			const ASpaceNpc::FDuty* AssignedDuty = Given.Find(Each);
			const bool bBusyWithOtherDuty = AssignedDuty != nullptr && AssignedDuty->Kind != EDuty::Post && AssignedDuty->Kind != EDuty::Helm;
			if (bBusyWithOtherDuty)
			{
				continue;
			}
			const int32 Cid = SpaceCrewOps::MakeCrewClaimantId(Each->Name(), Each->Person());
			SpaceCrewOps::FCrewRosterMember Member;
			Member.ClaimantId = Cid;
			Member.Name = Each->Name();
			Member.Role = Each->CrewTradeOf();
			Member.Skill = Each->SkillLevel();
			Member.ShipPosM = Each->ShipPoint();
			Member.bActive = true;
			Member.bArmed = Each->IsArmed();
			OpsRoster.Add(MoveTemp(Member));
			OpsRosterIds.Add(Cid);
			NpcByClaimantId.Add(Cid, Each);
			Ledger.ClaimedNpcById.Add(Cid, Each);
		}

		// Release claims for anyone who died, went down, disembarked, or switched to off-watch / anti-boarder duty.
		SpaceCrewOps::PruneInvalidClaimsOnShip(Ship, &OpsRosterIds);
		SpaceCrewOps::PlanAndClaimCrewOperations(Kind, CurShipXf, LiveTelemetry, OpsRoster, Ship->ShipSmartObjects(), Ledger.ActiveClaims);

		if (!Ledger.bHasAlertSample || Ledger.LastAlert != LiveAlert)
		{
			UE_LOG(LogTemp, Display, TEXT("[crew_ops] %s alert %s -> %s (claimed=%d/%d)"),
				*Kind.Id,
				Ledger.bHasAlertSample ? SpaceCrewOps::AlertStateName(Ledger.LastAlert) : TEXT("Init"),
				SpaceCrewOps::AlertStateName(LiveAlert),
				Ledger.ActiveClaims.Num(),
				OpsRoster.Num());
			if (Ledger.bHasAlertSample && LiveAlert == SpaceCrewOps::EShipOperationalAlert::DamageControl && Foes.IsEmpty())
			{
				// In a fight the alert goes to and fro as the shields give and come back. It is called once per hit
				// that matters, not each time, and never in the same words twice running.
				static const TCHAR* const Calls[] = {TEXT("We're taking damage. Engineering, get on it."), TEXT("Damage control, stations."),
					TEXT("Something's burning back there. Repair crew, go."), TEXT("She's hurt. Patch what you can.")};
				if (const double Now = Ship->GetWorld()->GetTimeSeconds(); Now-Ledger.DamageCalledAt > 75.)
				{
					Ledger.DamageCalledAt = Now;
					CrewCalls(Caller, Calls[Ledger.DamageCalls++ % UE_ARRAY_COUNT(Calls)], 2.0);
				}
			}
			Ledger.LastAlert = LiveAlert;
			Ledger.bHasAlertSample = true;
		}

		// Update alarm lighting for RedAlert / DamageControl states as well.
		Ship->SetAlarm(bAllHands
			|| LiveAlert == SpaceCrewOps::EShipOperationalAlert::RedAlert
			|| LiveAlert == SpaceCrewOps::EShipOperationalAlert::DamageControl);

		for (const TPair<int32, SpaceCrewOps::FCrewStationAssignment>& Pair : Ledger.ActiveClaims)
		{
			ASpaceNpc* Each = NpcByClaimantId.FindRef(Pair.Key);
			if (!Each)
			{
				continue;
			}
			const SpaceCrewOps::FCrewStationAssignment& Assign = Pair.Value;
			// Keep existing Helm duty if Helmsman already claimed pilot helm in flight; otherwise translate cleanly.
			if (Given.Contains(Each) && Each == Helmsman.Get() && Assign.bIsPilotHelm)
			{
				continue;
			}
			ASpaceNpc::FDuty Duty;
			if (Assign.bIsPilotHelm && !Ship->HasPilot() && !Ship->IsLanded() && Ship->JumpState() == ASpaceShip::EJump::None)
			{
				Duty.Kind = EDuty::Helm;
				Duty.AtM = Assign.StandShipM;
				Duty.SeatM = Assign.SeatShipM - Assign.FaceShip * 0.1;
				Duty.FaceM = Assign.FaceShip;
				Duty.Words = Assign.DutyWords;
				Helmsman = Each;
			}
			else
			{
				Duty.Kind = EDuty::Post;
				Duty.AtM = Assign.StandShipM;
				Duty.SeatM = Assign.bSeatedStation ? Assign.SeatShipM : FVector::ZeroVector;
				Duty.FaceM = Assign.FaceShip;
				Duty.Words = Assign.DutyWords;
			}
			Given.Add(Each, Duty);
		}
	}

	if (!CrewWatch) { CrewWatch = MakeShared<FSpaceCrewWatch>(); }
	CrewWatch->Plan(*Ship, Standing, Helmsman.Get(), Given, !bAllHands && !bActionStations && (LiveAlert == SpaceCrewOps::EShipOperationalAlert::Cruise
		|| LiveAlert == SpaceCrewOps::EShipOperationalAlert::Docked));

	for (ASpaceNpc* Each : Crew)
	{
		if (!Each->IsOutOfIt())
		{
			const ASpaceNpc::FDuty* Duty = Given.Find(Each);
			Each->SetDuty(Duty ? *Duty : ASpaceNpc::FDuty());
		}
	}
}

// --- the boarding party ------------------------------------------------------------------------------

FString ASpaceGameMode::BoardersAim() const
{
	if (Boarders.IsEmpty())
	{
		return FString();
	}
	return Party.bBroken ? TEXT("falling back") : Party.Aim == FBoardingPartyState::EAim::Seize ? TEXT("making for the bridge")
		: Party.Aim == FBoardingPartyState::EAim::Wreck ? TEXT("making for engineering") : TEXT("making for the hold");
}

void ASpaceGameMode::TickParty(const float DeltaSeconds)
{
	PartyClock -= DeltaSeconds;
	if (!Ship || Boarders.IsEmpty() || PartyClock > 0.0)
	{
		return;
	}
	PartyClock = 0.5;
	const FSpaceShipClass& Kind = Ship->Class();
	TArray<ASpaceNpc*> Live;
	for (ASpaceNpc* Each : Boarders)
	{
		if (IsValid(Each) && Each->IsAboard(Ship) && !Each->IsOutOfIt())
		{
			Live.Add(Each);
		}
	}
	if (Live.IsEmpty())
	{
		return;
	}
	// Their leader: the one they came aboard under while standing; else the best of those left.
	bool bLeaderLost = false;
	if (!Party.Leader.IsValid() || Party.Leader->IsOutOfIt())
	{
		bLeaderLost = Party.Leader.IsValid() || Party.Leader.IsStale();
		ASpaceNpc* Best = Live[0];
		for (ASpaceNpc* Each : Live)
		{
			Best = Each->SkillLevel() > Best->SkillLevel() ? Each : Best;
		}
		if (Party.Leader.IsValid() && Party.Leader.Get() != Best)
		{
			CrewCalls(Best->Name(), FString::Printf(TEXT("%s is down! On me, keep moving!"), *Party.Leader->Name()), 0.0);
		}
		Party.Leader = Best;
	}
	ASpaceNpc* Leader = Party.Leader.Get();
	// Those standing against them: the crew on their feet with arms, and the captain on foot aboard.
	TArray<FVector> Defenders;
	for (const ASpaceNpc* Each : CompanyAboard())
	{
		if (!Each->IsOutOfIt() && Each->IsArmed())
		{
			Defenders.Add(Each->ShipPoint());
		}
	}
	if (Walker && Walker->IsAboard() && Walker->ShipOf() == Ship && !Walker->IsDown() && !Ship->HasPilot())
	{
		Defenders.Add(Ship->ToShipM(Walker->GetActorLocation()) - FVector(0.0, 0.0, 0.92));
	}
	const auto DefendersIn = [&Kind, &Defenders](const int32 Room)
	{
		int32 Count = 0;
		for (const FVector& At : Defenders)
		{
			Count += Kind.RoomOf(At) == Room ? 1 : 0;
		}
		return Count;
	};
	const auto NearestDefenderM = [&Defenders](const FVector& AtM)
	{
		double Best = 1.0e9;
		for (const FVector& At : Defenders)
		{
			Best = FMath::Min(Best, FVector::Dist(At, AtM));
		}
		return Best;
	};

	// Their nerve: too many down (or their leader), and as many against them as they are, and they break.
	Party.MoraleClock -= 0.5;
	if (!Party.bBroken && Party.MoraleClock <= 0.0 && Party.Started > 0)
	{
		Party.MoraleClock = 2.0;
		const double Strength = static_cast<double>(Live.Num()) / Party.Started;
		// (At what they came for, they hold on harder: it is what they risked themselves for.)
		const bool bAtWork = Party.Goal >= 0 && Kind.RoomOf(Leader->ShipPoint()) == Party.Goal;
		if ((Strength <= (bAtWork ? 0.34 : 0.5) && Defenders.Num() >= Live.Num()) || (bLeaderLost && Strength <= 0.75 && Defenders.Num() > Live.Num()))
		{
			Party.bBroken = true;
			CallClock = 0.0;
			CrewCalls(CompanyAboard().Num() > 0 ? CompanyAboard()[0]->Name() : FString(TEXT("Ship")), TEXT("They're breaking! They're falling back!"));
			Announce(TEXT("THE BOARDERS ARE FALLING BACK"));
		}
	}
	const FVector EntryInside = Kind.Passes.IsValidIndex(Kind.EntryPass) ? Kind.Passes[Kind.EntryPass].MouthM[1] + Kind.Passes[Kind.EntryPass].IntoM[1] * 0.6
		: Kind.StandBySeatM - FVector(6.0, 0.0, 0.0);
	if (Party.bBroken)
	{
		for (ASpaceNpc* Each : Live)
		{
			// Cornered and hurt, or simply outnumbered close to: some give up rather than run.
			const double Near = NearestDefenderM(Each->ShipPoint());
			if (Each->Duty().Kind != EDuty::Withdraw)
			{
				// (A proud one is slow to give up; a greedy one quick, if it saves their skin.)
				const FSpacePerson* Person = Factions.Person(Each->Person());
				const double Temper = Person && Person->Temper == ESpaceTemper::Proud ? -0.2 : Person && Person->Temper == ESpaceTemper::Greedy ? 0.15 : 0.0;
				const double Odds = 0.3 + 0.12 * (Defenders.Num() - Live.Num()) - 0.08 * Each->SkillLevel() + (Each->HealthShare() < 0.4 ? 0.25 : 0.0) + Temper;
				if (Near < 9.0 && FMath::FRand() < Odds)
				{
					Each->Surrender();
					CallClock = 0.0;
					CrewCalls(TEXT("Ship"), FString::Printf(TEXT("One of them has given up: %s."), *Each->Name()));
					continue;
				}
			}
			else if (Near < 5.0 && Each->HealthShare() < 0.4 && FMath::FRand() < 0.1)
			{
				Each->Surrender();
				continue;
			}
			ASpaceNpc::FDuty Duty;
			Duty.Kind = EDuty::Withdraw;
			Duty.AtM = EntryInside;
			Duty.bPush = true;
			Duty.Words = TEXT("falling back");
			Each->SetDuty(Duty);
			// At the way in: off her, and gone.
			if (FVector::Dist2D(Each->ShipPoint(), EntryInside) < 1.2 && FMath::Abs(Each->ShipPoint().Z - EntryInside.Z) < 1.0)
			{
				++Party.GotAway;
				Each->Destroy();
			}
		}
		return;
	}

	const int32 Goal = Party.Goal;
	const int32 LeaderRoom = Kind.RoomOf(Leader->ShipPoint());
	if (Goal >= 0 && LeaderRoom == Goal)
	{
		// There: at what they came for, spread about the compartment.
		const bool bClear = DefendersIn(Goal) == 0;
		int32 Slot = 0;
		for (ASpaceNpc* Each : Live)
		{
			ASpaceNpc::FDuty Duty;
			Duty.Kind = EDuty::Work;
			Duty.AtM = Kind.ShelterSpot(Goal, Slot++, EntryInside);
			Duty.FaceM = (Kind.Compartments[Goal].Box.GetCenter() - Duty.AtM).GetSafeNormal2D();
			Duty.Words = BoardersAim();
			Each->SetDuty(Duty);
		}
		if (!bClear)
		{
			return;
		}
		Party.WorkFor += 0.5;
		Party.WorkClock -= 0.5;
		bool bDone = false;
		if (Party.Aim == FBoardingPartyState::EAim::Loot && Party.WorkClock <= 0.0)
		{
			// A tonne at a time out of the hold, carried with them.
			Party.WorkClock = 5.0;
			FSpaceInventory& Hold = Economy.Hold();
			bool bTook = false;
			for (int32 Index = Hold.Num() - 1; Index >= 0 && !bTook; --Index)
			{
				const FSpaceStack Stack = Hold.Stacks()[Index];
				if (SpaceItems::Type(Stack.Type).Kind == ESpaceItemKind::Commodity && Stack.Count > 0)
				{
					Hold.Take(Index, 1);
					Party.TakenGoods.Add(Stack.Type);
					++Party.Tonnes;
					bTook = true;
					if (Party.Tonnes == 1)
					{
						CrewCalls(TEXT("Ship"), TEXT("They're in the hold! They're taking the cargo!"), 0.0);
					}
				}
			}
			// (Nothing in the hold worth the carrying: her bridge, and her purse, instead.)
			if (!bTook && Party.Tonnes == 0)
			{
				Party.Aim = FBoardingPartyState::EAim::Seize;
				Party.Goal = Kind.RoomNamed(TEXT("bridge"));
				Party.WorkFor = 0.0;
				CrewCalls(TEXT("Ship"), TEXT("The hold's empty: they're making for the bridge!"), 0.0);
				return;
			}
			bDone = !bTook || Party.Tonnes >= 8;
		}
		else if (Party.Aim == FBoardingPartyState::EAim::Wreck && Party.WorkClock <= 0.0)
		{
			// Whatever machinery is in reach, smashed.
			Party.WorkClock = 4.0;
			TArray<FSpaceBay>& Bays = Ship->Machinery().Bays();
			int32 Pick = -1;
			for (int32 Index = 0; Index < Bays.Num(); ++Index)
			{
				if (Bays[Index].IsFitted() && Bays[Index].Health > 0.2f && (Pick < 0 || Kind.RoomOf(Bays[Index].StandM) == Goal))
				{
					Pick = Index;
				}
			}
			if (Pick >= 0)
			{
				Bays[Pick].Health = FMath::Max(0.05f, Bays[Pick].Health - 0.35f);
				++Party.Wrecked;
				CrewCalls(TEXT("Ship"), FString::Printf(TEXT("They're wrecking the %s!"), *Bays[Pick].Name.ToLower()), 1.0);
			}
			bDone = Pick < 0 || Party.Wrecked >= 4;
		}
		else if (Party.Aim == FBoardingPartyState::EAim::Seize)
		{
			Party.HeldBridgeFor += 0.5;
			// Whoever is at the helm is dragged out of the seat.
			if (Ship->HasPilot() && Party.HeldBridgeFor > 3.0)
			{
				Ship->UnseatPilot();
				SpaceLog::Alarm(*this, TEXT("BOARDERS ON THE BRIDGE: THEY HAVE DRAGGED YOU FROM THE SEAT"));
			}
			if (!Party.bHaveBridge && Party.HeldBridgeFor > 25.0)
			{
				// Hers is theirs for long enough to strip her: the purse and what they can carry.
				Party.bHaveBridge = true;
				const int32 Purse = Economy.Credits() / 5;
				Economy.Spend(Purse);
				FSpaceInventory& Hold = Economy.Hold();
				for (int32 Index = Hold.Num() - 1; Index >= 0 && Party.Tonnes < 6; --Index)
				{
					const FSpaceStack Stack = Hold.Stacks()[Index];
					if (SpaceItems::Type(Stack.Type).Kind == ESpaceItemKind::Commodity)
					{
						const int32 Took = Hold.Take(Index, FMath::Min(Stack.Count, 6 - Party.Tonnes)).Count;
						for (int32 Tonne = 0; Tonne < Took; ++Tonne)
						{
							Party.TakenGoods.Add(Stack.Type);
						}
						Party.Tonnes += Took;
					}
				}
				SpaceLog::Alarm(*this, FString::Printf(TEXT("THE BOARDERS HAVE THE BRIDGE: THEY HAVE TAKEN %d cr AND %d t, AND ARE MAKING OFF"), Purse, Party.Tonnes));
				bDone = true;
			}
		}
		if (bDone || Party.WorkFor > 70.0)
		{
			// Got what they came for: back the way they came.
			Party.bBroken = true;
			CrewCalls(TEXT("Ship"), TEXT("They're making off! Stop them at the door!"), 0.0);
		}
		return;
	}
	Party.WorkFor = 0.0;
	Party.HeldBridgeFor = 0.0;
	// On the way: through the next doorway together. The leader waits at it for the rest; they keep close behind.
	const TArray<int32> Way = Kind.PassesBetween(LeaderRoom, Goal);
	FVector Next = Kind.Compartments.IsValidIndex(Goal) ? Kind.ShelterSpot(Goal, 0, EntryInside) : Kind.StandBySeatM;
	FVector NearMouth = Next;
	if (Way.Num() > 0)
	{
		const FSpacePassSpec& Pass = Kind.Passes[Way[0]];
		const int32 Side = Pass.Room[0] == LeaderRoom ? 0 : 1;
		NearMouth = Pass.MouthM[Side] + Pass.IntoM[Side] * 1.2;
		Next = Pass.MouthM[1 - Side] + Pass.IntoM[1 - Side] * 1.5;
	}
	double Rearmost = 0.0;
	for (const ASpaceNpc* Each : Live)
	{
		Rearmost = FMath::Max(Rearmost, FVector::Dist(Each->ShipPoint(), Leader->ShipPoint()));
	}
	const bool bStack = Way.Num() > 0 && FVector::Dist2D(Leader->ShipPoint(), NearMouth) < 2.0 && FMath::Abs(Leader->ShipPoint().Z - NearMouth.Z) < 1.8 && Rearmost > 4.5;
	// They push on while they outnumber those in the way; else they stop and trade shots.
	const int32 Ahead = DefendersIn(LeaderRoom) + (Way.Num() > 0 ? DefendersIn(Kind.Passes[Way[0]].Room[0] == LeaderRoom ? Kind.Passes[Way[0]].Room[1] : Kind.Passes[Way[0]].Room[0]) : 0);
	const bool bPush = Live.Num() > Ahead + 1;
	{
		ASpaceNpc::FDuty Duty;
		Duty.Kind = EDuty::Advance;
		Duty.AtM = bStack ? NearMouth : Next;
		Duty.bPush = bPush;
		Duty.Words = bStack ? TEXT("stacking up at the door") : BoardersAim();
		Leader->SetDuty(Duty);
	}
	int32 Behind = 0;
	for (ASpaceNpc* Each : Live)
	{
		if (Each == Leader)
		{
			continue;
		}
		ASpaceNpc::FDuty Duty;
		Duty.Kind = EDuty::Advance;
		Duty.AtM = Leader->ShipPoint();
		Duty.FaceM = FVector(0.0, 0.0, 1.4 + 0.9 * Behind++); // (how close behind the leader they keep)
		Duty.bPush = bPush;
		Duty.Words = TEXT("with their leader");
		Each->SetDuty(Duty);
	}
}

// --- prisoners -----------------------------------------------------------------------------------------

void ASpaceGameMode::TakePrisoner(ASpaceNpc* Who)
{
	if (!IsValid(Who) || Who->IsDead())
	{
		return;
	}
	if (FSpacePerson* Person = Factions.Person(Who->Person()))
	{
		Person->bPrisoner = true;
		Person->bKeep = true;
		Person->bAlive = true;
	}
	++Party.Taken;
	Boarders.Remove(Who);
	Announce(FString::Printf(TEXT("%s IS IN THE BRIG"), *Who->Name().ToUpper()));
	UE_LOG(LogTemp, Display, TEXT("[aboard] %s taken prisoner"), *Who->Name());
	Economy.CrewMorale(2.0);
	Who->Destroy();
}

TArray<int32> ASpaceGameMode::Prisoners() const
{
	TArray<int32> Out;
	for (const FSpacePerson& Each : Factions.People())
	{
		if (Each.bPrisoner && Each.bAlive)
		{
			Out.Add(Each.Id);
		}
	}
	return Out;
}

// --- the captain's orders (Y) --------------------------------------------------------------------------

void ASpaceGameMode::OpenShipsCompany()
{
	MenuOpenedFrame = GFrameCounter;
	MenuStack.Open([this](FSpaceMenuPage& Page) { ShipsCompanyPage(Page); });
}

void ASpaceGameMode::ShipsCompanyPage(FSpaceMenuPage& Page)
{
	Page.Title = TEXT("The ship's company");
	Page.Glyph = TEXT("person");
	const TArray<ASpaceNpc*> Crew = CompanyAboard();
	int32 Live = 0;
	for (const ASpaceNpc* Each : Boarders)
	{
		Live += IsValid(Each) && !Each->IsOutOfIt() ? 1 : 0;
	}
	Page.Subtitle = bActionStations ? FString::Printf(TEXT("ACTION STATIONS  ·  %d boarders aboard, %s"), Live, *BoardersAim()) : FString(TEXT("All quiet aboard"));
	Page.Accent = bActionStations ? Red : Page.Accent;
	Page.Status = FString::Printf(TEXT("%d aboard    %d in the brig"), Crew.Num(), Prisoners().Num());
	Page.Heading(TEXT("The ship"));
	{
		FSpaceMenuRow& Alarm = Page.Add(bAlertSounded ? TEXT("Stand down from action stations") : TEXT("Sound action stations"));
		Alarm.Glyph = TEXT("warning");
		Alarm.Colour = bAlertSounded ? Amber : Glass;
		Alarm.Hint = bAlertSounded ? TEXT("back to the watches: those off watch to their meals and berths")
			: TEXT("everyone out of their berths to their battle posts: security standing to at the way in, the lamps red");
		Alarm.Act = [this]()
		{
			bAlertSounded = !bAlertSounded;
			CompanyClock = 0.0;
			MenuStack.Close();
		};
		if (PrizeOwed > 0)
		{
			const bool bCan = Economy.Credits() >= PrizeOwed;
			FSpaceMenuRow& Share = Page.Add(TEXT("Share out the prize money"), PrizeFor, FString::Printf(TEXT("%d cr"), PrizeOwed));
			Share.Glyph = TEXT("credits");
			Share.Colour = bCan ? Amber : Dim;
			Share.Hint = bCan ? TEXT("their share of it: they think the better of the ship for it (left owing past a day, they sour)") : TEXT("more than you have");
			if (bCan)
			{
				Share.Act = [this]()
				{
					Economy.Spend(PrizeOwed);
					Economy.CrewMorale(6.0 + FMath::Min(PrizeOwed / FMath::Max(1, Economy.Crew().Num()) / 60.0, 10.0));
					CallClock = 0.0;
					CrewCalls(TEXT("Ship"), TEXT("Prize money! Three cheers for the captain!"));
					Announce(FString::Printf(TEXT("%d cr OF PRIZE MONEY SHARED OUT AMONG THE CREW"), PrizeOwed));
					PrizeOwed = 0;
					PrizeFor.Reset();
					MenuStack.Close();
				};
			}
		}
		FSpaceMenuRow& Lead = Page.Add(bLeadBoarding ? TEXT("Send the boarding party without you") : TEXT("Lead the boarding party yourself"));
		Lead.Glyph = TEXT("person");
		Lead.Colour = bLeadBoarding ? Amber : Glass;
		Lead.Hint = bLeadBoarding ? TEXT("you go across with them, if you are on your feet aboard when they go (F6 in the command view)")
			: TEXT("go across with them when they board a beaten warship, and fight through her decks on foot yourself");
		Lead.Act = [this]()
		{
			bLeadBoarding = !bLeadBoarding;
			MenuStack.Close();
		};
		const bool bCanBrace = Crew.Num() > 0 && BraceRest <= 0.0 && Ship;
		FSpaceMenuRow& Brace = Page.Add(TEXT("Brace for impact"), FString(), Ship && Ship->BracedFor() > 0.0 ? FString::Printf(TEXT("%.0f s"), Ship->BracedFor()) : FString());
		Brace.Glyph = TEXT("shield");
		Brace.Colour = bCanBrace ? Glass : Dim;
		Brace.Hint = bCanBrace ? TEXT("for twelve seconds every hit does less; her turrets fire slower while they hold on") : TEXT("not again yet");
		if (bCanBrace)
		{
			Brace.Act = [this]()
			{
				Ship->Brace(12.0);
				BraceRest = 35.0;
				CallClock = 0.0;
				CrewCalls(TEXT("Ship"), TEXT("Brace, brace, brace!"));
				MenuStack.Close();
			};
		}
		int32 GunnersAt = 0;
		for (const FSpaceCrew& Each : Economy.Crew())
		{
			GunnersAt += Each.Role == FSpaceCrew::ERole::Gunner ? 1 : 0;
		}
		const bool bCanLock = GunnersAt > 0 && Ship && Ship->LockedOnFor() <= 0.0 && Ship->BracedFor() <= 0.0;
		FSpaceMenuRow& Lock = Page.Add(TEXT("Lock on"), FString(), Ship && Ship->LockedOnFor() > 0.0 ? FString::Printf(TEXT("%.0f s"), Ship->LockedOnFor()) : FString());
		Lock.Glyph = TEXT("target");
		Lock.Colour = bCanLock ? Glass : Dim;
		Lock.Hint = GunnersAt == 0 ? TEXT("she has no gunners") : TEXT("for twenty seconds her gunners take their time: straighter shooting, a little slower");
		if (bCanLock)
		{
			Lock.Act = [this]()
			{
				Ship->LockOn(20.0);
				CallClock = 0.0;
				CrewCalls(TEXT("Guns"), TEXT("Locking on. Steady... steady..."));
				MenuStack.Close();
			};
		}
	}
	Page.Heading(TEXT("Orders to all hands"));
	static const TCHAR* Hints[] = {
		TEXT("the senior hand decides: hold the first doorway between the boarders and the bridge, hunt them once there are enough to"),
		TEXT("everyone armed goes after the boarders; the unarmed keep out of it"),
		TEXT("everyone falls back to the bridge and holds its doors: her helm is not to be lost"),
		TEXT("everyone falls back to engineering and holds it: her machinery is not to be wrecked"),
		TEXT("everyone holds the cargo hold's doors: her cargo is not to be carried off"),
		TEXT("those with arms come to you and fight what you fight (on foot aboard)")};
	for (int32 Index = 0; Index < static_cast<int32>(ECompanyOrder::Count); ++Index)
	{
		const ECompanyOrder Order = static_cast<ECompanyOrder>(Index);
		FSpaceMenuRow& Row = Page.Add(CompanyOrderName(Order));
		Row.Glyph = TEXT("person");
		Row.Colour = CompanyOrders == Order ? Amber : Glass;
		Row.Hint = CompanyOrders == Order ? FString::Printf(TEXT("the order now: %s"), Hints[Index]) : FString(Hints[Index]);
		Row.Act = [this, Order]()
		{
			OrderCompany(Order);
			MenuStack.Close();
		};
	}
	// The helm: who would take it, and how they are to fly her while the captain is away from the seat.
	FString Helm;
	for (const FSpaceCrew& Each : Economy.Crew())
	{
		Helm = Helm.IsEmpty() && Each.Role == FSpaceCrew::ERole::Pilot ? Each.Name : Helm;
	}
	for (const FSpaceCrew& Each : Economy.Crew())
	{
		Helm = Helm.IsEmpty() && Each.Role == FSpaceCrew::ERole::Navigator ? Each.Name : Helm;
	}
	if (!Helm.IsEmpty() && Ship)
	{
		const ASpaceNpc* Flying = Helmsman.Get();
		Page.Heading(Flying && Flying->IsAtHelm() ? FString::Printf(TEXT("At the helm  ·  %s has her"), *Flying->Name())
			: FString::Printf(TEXT("At the helm  ·  %s takes her when you leave the seat"), *Helm));
		static const TCHAR* HelmHints[] = {TEXT("the flight computer holds her as she is"), TEXT("weaving and rolling, burning now and then: hard to hold a sight on"),
			TEXT("onto your locked target (or the nearest hostile), the guns brought to bear"), TEXT("away from it, on the burners")};
		for (int32 Index = 0; Index < static_cast<int32>(EHelmOrder::Count); ++Index)
		{
			const EHelmOrder Which = static_cast<EHelmOrder>(Index);
			FSpaceMenuRow& Row = Page.Add(HelmOrderName(Which));
			Row.Glyph = TEXT("ship");
			Row.Colour = HelmOrders == Which ? Amber : Glass;
			Row.Hint = HelmHints[Index];
			Row.Act = [this, Which, Helm]()
			{
				HelmOrders = Which;
				CallClock = 0.0;
				CrewCalls(Helm, FString::Printf(TEXT("Aye. %s."), HelmOrderName(Which)));
				MenuStack.Close();
			};
		}
	}
	// Her gunners: what they shoot at.
	int32 Gunners = 0;
	FString GunnerName = TEXT("Guns");
	for (const FSpaceCrew& Each : Economy.Crew())
	{
		GunnerName = Each.Role == FSpaceCrew::ERole::Gunner && Gunners == 0 ? Each.Name : GunnerName;
		Gunners += Each.Role == FSpaceCrew::ERole::Gunner ? 1 : 0;
	}
	if (Gunners > 0 && Ship)
	{
		Page.Heading(FString::Printf(TEXT("At the guns  ·  %d gunner%s"), Gunners, Gunners == 1 ? TEXT("") : TEXT("s")));
		static const TCHAR* GunHints[] = {TEXT("each turret on the nearest hostile ship in its arc"), TEXT("only what you have locked: nothing else is fired on"),
			TEXT("only what comes within nine hundred metres: fighters on her, not ships at a distance"), TEXT("the turrets track but do not fire")};
		for (int32 Index = 0; Index < static_cast<int32>(ASpaceShip::EGunnery::Count); ++Index)
		{
			const ASpaceShip::EGunnery Which = static_cast<ASpaceShip::EGunnery>(Index);
			FSpaceMenuRow& Row = Page.Add(ASpaceShip::GunneryName(Which));
			Row.Glyph = TEXT("target");
			Row.Colour = Ship->Gunnery == Which ? Amber : Glass;
			Row.Hint = GunHints[Index];
			Row.Act = [this, Which, GunnerName]()
			{
				if (Ship)
				{
					Ship->Gunnery = Which;
					CallClock = 0.0;
					CrewCalls(GunnerName, FString::Printf(TEXT("Aye. %s."), ASpaceShip::GunneryName(Which)));
				}
				MenuStack.Close();
			};
		}
	}
	// Her engineers: what they see to first.
	int32 Engineers = 0;
	FString EngineerName = TEXT("Engineering");
	for (const FSpaceCrew& Each : Economy.Crew())
	{
		EngineerName = Each.Role == FSpaceCrew::ERole::Engineer && Engineers == 0 ? Each.Name : EngineerName;
		Engineers += Each.Role == FSpaceCrew::ERole::Engineer ? 1 : 0;
	}
	if (Engineers > 0)
	{
		Page.Heading(TEXT("Damage control"));
		struct FFirst { ESpaceBay Kind; const TCHAR* Words; };
		static const FFirst Firsts[] = {{ESpaceBay::Count, TEXT("Whatever matters most")}, {ESpaceBay::Engine, TEXT("Engines first")}, {ESpaceBay::Shield, TEXT("Shields first")},
			{ESpaceBay::PowerPlant, TEXT("The power plant first")}, {ESpaceBay::Turret, TEXT("The turrets first")}, {ESpaceBay::LifeSupport, TEXT("Life support first")}};
		for (const FFirst& Each : Firsts)
		{
			FSpaceMenuRow& Row = Page.Add(Each.Words);
			Row.Glyph = TEXT("part");
			Row.Colour = RepairFirst == Each.Kind ? Amber : Glass;
			Row.Hint = Each.Kind == ESpaceBay::Count ? TEXT("they mend whatever the ship misses most") : TEXT("they see to this before anything else that wants mending");
			const ESpaceBay Kind = Each.Kind;
			const FString Words = Each.Words;
			Row.Act = [this, Kind, Words, EngineerName]()
			{
				RepairFirst = Kind;
				CallClock = 0.0;
				CrewCalls(EngineerName, FString::Printf(TEXT("Aye. %s."), *Words));
				MenuStack.Close();
			};
		}
	}
	if (!AwayParty.IsEmpty())
	{
		// The boarding party, away in another ship.
		const ASpaceWarship* Prize = AwayPrize.Get();
		Page.Heading(FString::Printf(TEXT("Boarding party away  ·  %d for the %s"), AwayParty.Num(), *AwayPrizeName));
		FSpaceMenuRow& Row = Page.Add(FString::Join(AwayParty, TEXT(", ")), Prize ? Prize->BoardingState() : FString(TEXT("no word")));
		Row.Glyph = TEXT("person");
		Row.Colour = Amber;
	}
	if (Ship)
	{
		const FSpaceShipClass& Plans = Ship->Class();
		bool bHeaded = false;
		for (int32 Room = 0; Room < Plans.Compartments.Num(); ++Room)
		{
			if (FireIn(Room) <= 0.0 && !IsBreached(Room))
			{
				continue;
			}
			if (!bHeaded)
			{
				Page.Heading(TEXT("Damage aboard"));
				bHeaded = true;
			}
			FString At;
			for (const ASpaceNpc* Each : Crew)
			{
				const bool bThere = (Each->Duty().Kind == EDuty::Firefight || Each->Duty().Kind == EDuty::Patch) && Each->Duty().Words.EndsWith(RoomWords(Plans, Room));
				At += bThere ? (At.IsEmpty() ? Each->Name() : TEXT(", ") + Each->Name()) : FString();
			}
			FSpaceMenuRow& Row = Page.Add(FString::Printf(TEXT("%s%s"), FireIn(Room) > 0.0 ? *FString::Printf(TEXT("Fire in %s"), *RoomWords(Plans, Room)) : TEXT(""),
				IsBreached(Room) ? *FString::Printf(TEXT("%sbreach in %s"), FireIn(Room) > 0.0 ? TEXT(", and a ") : TEXT("Hull "), *RoomWords(Plans, Room)) : TEXT("")),
				At.IsEmpty() ? FString(TEXT("nobody at it yet")) : At, FireIn(Room) > 0.0 ? FString::Printf(TEXT("%.0f%%"), FireIn(Room) * 100.0) : FString());
			Row.Glyph = TEXT("warning");
			Row.Colour = Red;
			Row.Meter = FireIn(Room);
		}
	}
	// The brig: who is in it, each to be questioned or offered a berth.
	const TArray<int32> Brig = Prisoners();
	if (Brig.Num() > 0)
	{
		Page.Heading(FString::Printf(TEXT("In the brig  ·  %d"), Brig.Num()));
		for (const int32 Id : Brig)
		{
			const FSpacePerson* Who = Factions.Person(Id);
			if (!Who)
			{
				continue;
			}
			FSpaceMenuRow& Row = Page.Add(Who->Name, FString::Printf(TEXT("%s%s"), *Factions.RankName(*Who), Who->Faction < ESpaceFaction::Count ? *FString::Printf(TEXT(" of the %s"), FSpaceFactions::Info(Who->Faction).Name) : TEXT("")),
				Questioned.Contains(Id) ? FString(TEXT("questioned")) : FString());
			Row.Glyph = TEXT("lock");
			Row.Hint = TEXT("question them, or offer them a berth");
			Row.Act = [this, Id]() { MenuStack.Push([this, Id](FSpaceMenuPage& Next) { BrigPage(Next, Id); }); };
		}
	}
	Page.Heading(TEXT("Who is doing what"));
	for (const ASpaceNpc* Each : Crew)
	{
		const FString State = Each->IsDown() ? (Each->IsStable() ? FString(TEXT("down, the bleeding stopped")) : FString::Printf(TEXT("DOWN, bleeding (%.0f s)"), Each->BleedingFor()))
			: !Each->Duty().Words.IsEmpty() ? Each->Duty().Words : Each->Doing();
		static const TCHAR* Grades[] = {TEXT("green"), TEXT("green"), TEXT("seasoned"), TEXT("veteran")};
		FSpaceMenuRow& Row = Page.Add(FString::Printf(TEXT("%s  ·  %s"), *Each->Name(), Grades[FMath::Clamp(Each->SkillLevel(), 0, 3)]), State,
			FString::Printf(TEXT("%.0f%%"), Each->HealthShare() * 100.0));
		Row.Glyph = TEXT("person");
		Row.Colour = Each->IsDown() ? Red : Each->HealthShare() < 0.4 ? Amber : Glass;
		Row.Meter = Each->HealthShare();
	}
	Page.Add(TEXT("Carry on")).Act = [this]() { MenuStack.Close(); };
}

// --- handing prisoners over at a port --------------------------------------------------------------------

void ASpaceGameMode::PrisonerRows(FSpaceMenuPage& Page, const int32 Place)
{
	const TArray<int32> Held = Prisoners();
	if (Held.IsEmpty() || Place < 0)
	{
		return;
	}
	const ESpaceFaction Owner = Factions.Owner(Place);
	int32 Bounty = 0;
	int32 Ransom = 0;
	int32 Handed = 0;
	int32 Ransomed = 0;
	for (const int32 Id : Held)
	{
		const FSpacePerson* Who = Factions.Person(Id);
		const bool bTheirs = Who->Faction == Owner && Owner != ESpaceFaction::None;
		// Raiders, and anyone of a faction at war with this port's, are wanted here; one of its own is bought back.
		if (bTheirs)
		{
			Ransom += 250 + 200 * Who->Rank;
			++Ransomed;
		}
		else if (Who->Faction == ESpaceFaction::Kites || (Owner != ESpaceFaction::None && Factions.AtWar(Owner, Who->Faction)))
		{
			Bounty += 150 + 110 * Who->Rank;
			++Handed;
		}
	}
	Page.Heading(FString::Printf(TEXT("Prisoners  ·  %d in the brig"), Held.Num()));
	if (Handed > 0)
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Hand over your prisoners"), FString::Printf(TEXT("%d wanted here"), Handed), TEXT("+") + FString::FromInt(Bounty) + TEXT(" cr"));
		Row.Glyph = TEXT("lock");
		Row.Colour = Amber;
		Row.Hint = TEXT("the port's own people take them off your hands, with a bounty for each, and think the better of you");
		Row.Act = [this, Owner, Place]()
		{
			int32 Paid = 0;
			int32 Count = 0;
			for (const int32 Id : Prisoners())
			{
				FSpacePerson* Who = Factions.Person(Id);
				if (Who->Faction != Owner && (Who->Faction == ESpaceFaction::Kites || (Owner != ESpaceFaction::None && Factions.AtWar(Owner, Who->Faction))))
				{
					Paid += 150 + 110 * Who->Rank;
					++Count;
					Who->bPrisoner = false;
					Who->bKeep = false;
				}
			}
			Economy.Pay(Paid);
			if (Owner != ESpaceFaction::None)
			{
				Factions.Adjust(Owner, 1.5 * Count, TEXT("prisoners handed over"));
			}
			Announce(FString::Printf(TEXT("%d PRISONERS HANDED OVER: +%d cr"), Count, Paid));
			MenuStack.Close();
		};
	}
	if (Ransomed > 0)
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Let them buy back their own"), FString::Printf(TEXT("%d of theirs"), Ransomed), TEXT("+") + FString::FromInt(Ransom) + TEXT(" cr"));
		Row.Glyph = TEXT("credits");
		Row.Hint = TEXT("a ransom for their people: paid, but not liked");
		Row.Act = [this, Owner]()
		{
			int32 Paid = 0;
			int32 Count = 0;
			for (const int32 Id : Prisoners())
			{
				FSpacePerson* Who = Factions.Person(Id);
				if (Who->Faction == Owner)
				{
					Paid += 250 + 200 * Who->Rank;
					++Count;
					Who->bPrisoner = false;
					Who->bKeep = false;
				}
			}
			Economy.Pay(Paid);
			Factions.Adjust(Owner, -1.0 * Count, TEXT("ransom taken for their people"));
			Announce(FString::Printf(TEXT("%d PRISONERS RANSOMED: +%d cr"), Count, Paid));
			MenuStack.Close();
		};
	}
	FSpaceMenuRow& Free = Page.Add(TEXT("Let your prisoners go"), FString::Printf(TEXT("all %d"), Held.Num()));
	Free.Glyph = TEXT("person");
	Free.Hint = TEXT("they walk off down the ramp: their own people think the better of you for it");
	Free.Act = [this]()
	{
		TMap<ESpaceFaction, int32> Freed;
		for (const int32 Id : Prisoners())
		{
			FSpacePerson* Who = Factions.Person(Id);
			Who->bPrisoner = false;
			Who->bKeep = false;
			Freed.FindOrAdd(Who->Faction) += 1;
		}
		for (const TPair<ESpaceFaction, int32>& Each : Freed)
		{
			if (Each.Key != ESpaceFaction::None)
			{
				Factions.Adjust(Each.Key, 1.0 * Each.Value, TEXT("prisoners let go"));
			}
		}
		Announce(TEXT("YOUR PRISONERS HAVE BEEN LET GO"));
		MenuStack.Close();
	};
}

// --- the player's own boarding party, sent across to a beaten warship --------------------------------------

int32 ASpaceGameMode::PartyAvailable() const
{
	int32 Count = 0;
	for (const ASpaceNpc* Each : CompanyAboard())
	{
		Count += Each->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Security) && !Each->IsOutOfIt() && Each->HealthShare() > 0.5 && Each->IsArmed() ? 1 : 0;
	}
	return AwayParty.IsEmpty() && !bActionStations ? Count : 0;
}

bool ASpaceGameMode::SendBoardingParty(ASpaceWarship* Prize, const int32 Side)
{
	if (!Prize || !Ship || !AwayParty.IsEmpty() || bActionStations)
	{
		return false;
	}
	TArray<ASpaceNpc*> Going;
	int32 SkillSum = 0;
	for (ASpaceNpc* Each : CompanyAboard())
	{
		if (Each->CrewTradeOf() == static_cast<int32>(FSpaceCrew::ERole::Security) && !Each->IsOutOfIt() && Each->HealthShare() > 0.5 && Each->IsArmed())
		{
			Going.Add(Each);
			SkillSum += Each->SkillLevel();
		}
	}
	if (Going.Num() < 2)
	{
		return false;
	}
	// The player's people are worth more than their number: picked, paid, and with the captain's kit.
	const int32 Grade = FMath::Clamp(FMath::RoundToInt32(static_cast<double>(SkillSum) / Going.Num()), 1, 3);
	const double Cross = FMath::Clamp(FVector::Dist(Ship->GetActorLocation(), Prize->GetActorLocation()) / 25000.0, 6.0, 30.0);
	const ESpaceFaction Theirs = Prize->Faction();
	const ESpaceFaction Ours = Factions.Member() != ESpaceFaction::None ? Factions.Member() : ESpaceFaction::None;
	// The captain going across with them herself, on her feet aboard her ship: fought through on foot (SpaceBoardingAction.cpp).
	if (bLeadBoarding && Walker && Walker->IsAboard() && Walker->ShipOf() == Ship && !Ship->HasPilot() && !Walker->IsDown() && StartBoardingAction(Prize, Side, Going))
	{
		return true;
	}
	if (!Prize->Board(Side, Ours, Going.Num(), Grade, Ship, Cross))
	{
		return false;
	}
	AwayParty.Reset();
	AwayPrize = Prize;
	AwayFaction = Theirs;
	AwayPrizeName = Prize->Title();
	for (ASpaceNpc* Each : Going)
	{
		SpaceCrewOps::ReleaseCrewClaimOnShip(Ship, SpaceCrewOps::MakeCrewClaimantId(Each->Name(), Each->Person()));
		AwayParty.Add(Each->Name());
		Economy.SetAway(Each->Name(), true);
		CrewAboard.Remove(Each->Name());
		Each->Destroy();
	}
	Announce(FString::Printf(TEXT("YOUR BOARDING PARTY IS AWAY: %d OF YOUR SECURITY, FOR THE %s"), AwayParty.Num(), *AwayPrizeName.ToUpper()));
	UE_LOG(LogTemp, Display, TEXT("[aboard] boarding party away for %s: %s"), *AwayPrizeName, *FString::Join(AwayParty, TEXT(", ")));
	return true;
}

void ASpaceGameMode::TickAwayParty()
{
	if (AwayParty.IsEmpty())
	{
		return;
	}
	ASpaceWarship* Prize = AwayPrize.Get();
	const bool bLost = !Prize || !Prize->IsAlive();
	const ASpaceWarship::FBoardingResult Went = Prize ? Prize->LastBoarding() : ASpaceWarship::FBoardingResult();
	const bool bOurs = Went.From.Get() == Ship;
	if (!bLost && !(bOurs && Went.bOver))
	{
		return;
	}
	// Who comes back: those on their feet at the end; with her taken, half the rest too (wounded, but theirs to fetch).
	int32 Back = bLost || !bOurs ? 0 : Went.Survivors;
	if (bOurs && Went.bTaken)
	{
		Back = FMath::Min(AwayParty.Num(), Went.Survivors + (AwayParty.Num() - Went.Survivors) / 2);
	}
	TArray<FString> Lost;
	for (int32 Index = 0; Index < AwayParty.Num(); ++Index)
	{
		const FString& Name = AwayParty[Index];
		if (Index < Back)
		{
			Economy.SetAway(Name, false);
			const FString Rose = Economy.Season(Name, Went.bTaken ? 6.0 : 3.0);
			if (!Rose.IsEmpty())
			{
				Announce(Rose);
			}
			continue;
		}
		Lost.Add(Name);
		if (FSpacePerson* Who = Factions.Named(Name))
		{
			Who->bAlive = false;
			Who->bKeep = false;
		}
		Economy.Dismiss(Name);
	}
	// Her people, taken: into the brig (as many as the boat brings back; the rest go to the prize crew's keeping).
	int32 Brigged = 0;
	if (bOurs && Went.bTaken && !bLost)
	{
		const int32 Room = FMath::Min(Went.Captives, 6);
		for (int32 Index = 0; Index < Room; ++Index)
		{
			FSpacePerson& Who = Factions.Stranger(AwayFaction, Index == 0 ? 2 : 1, TEXT("guard"), TEXT("guard"), 9100 + 31 * Index + Party.Started);
			Who.bPrisoner = true;
			Who.bKeep = true;
			++Brigged;
		}
	}
	Economy.CrewMorale(Went.bTaken ? 6.0 : Lost.Num() > 0 ? -6.0 : 0.0);
	if (bOurs && Went.bTaken)
	{
		OwePrizeMoney(250 * FMath::Max(1, Economy.Crew().Num()), FString::Printf(TEXT("the %s taken"), *AwayPrizeName));
	}
	const FString Fallen = Lost.IsEmpty() ? FString(TEXT("none lost")) : FString::Printf(TEXT("lost: %s"), *FString::Join(Lost, TEXT(", ")));
	Announce(bLost ? FString::Printf(TEXT("THE %s IS GONE WITH YOUR BOARDING PARTY ABOARD: %s"), *AwayPrizeName.ToUpper(), *Fallen.ToUpper())
		: Went.bBoatLost ? FString::Printf(TEXT("YOUR BOARDING PARTY'S BOAT WAS SHOT DOWN: %s"), *Fallen.ToUpper())
		: Went.bTaken ? FString::Printf(TEXT("YOUR BOARDING PARTY HAS TAKEN THE %s: %d BACK, %d PRISONERS IN THE BRIG, %s"), *AwayPrizeName.ToUpper(), Back, Brigged, *Fallen.ToUpper())
		: FString::Printf(TEXT("YOUR BOARDING PARTY WAS THROWN BACK FROM THE %s: %d BACK, %s"), *AwayPrizeName.ToUpper(), Back, *Fallen.ToUpper()));
	UE_LOG(LogTemp, Display, TEXT("[aboard] the boarding party is back from %s: %s, %d back, %d prisoners, %s"), *AwayPrizeName, Went.bTaken ? TEXT("taken") : TEXT("not taken"), Back, Brigged,
		*Fallen);
	AwayParty.Reset();
	AwayPrize = nullptr;
}

// --- the helm, while the captain is away from it ---------------------------------------------------------------

const TCHAR* ASpaceGameMode::HelmOrderName(const EHelmOrder Order)
{
	switch (Order)
	{
	case EHelmOrder::Evade: return TEXT("Evade");
	case EHelmOrder::Close: return TEXT("Close with the target");
	case EHelmOrder::BreakOff: return TEXT("Break off");
	default: return TEXT("Hold her steady");
	}
}

void ASpaceGameMode::TickHelm(const float DeltaSeconds)
{
	if (!Ship)
	{
		return;
	}
	const ASpaceNpc* At = Helmsman.Get();
	if (!At || !At->IsAtHelm() || Ship->HasPilot() || Ship->IsLanded())
	{
		Ship->Helm.Reset();
		return;
	}
	HelmClock += DeltaSeconds;
	const double Dt = FMath::Max(static_cast<double>(DeltaSeconds), 1.0e-4);
	// How hard they throw her about: the better the hand, the more.
	const double Hand = 0.7 + 0.15 * At->SkillLevel();
	ASpaceShip::FCommands Fly;
	// What they steer by: the captain's locked target, else the nearest ship out for her.
	const AActor* Mark = Ship->LockedRaider();
	if (!Mark && Battle)
	{
		double Best = 1.0e12;
		for (const ASpaceRaider* Each : Battle->Raiders())
		{
			const double Far = FVector::Dist(Each->GetActorLocation(), Ship->GetActorLocation());
			if (Far < Best)
			{
				Best = Far;
				Mark = Each;
			}
		}
	}
	const auto Steer = [&](const FVector& WayWorld)
	{
		const FVector Local = Ship->GetActorQuat().UnrotateVector(WayWorld).GetSafeNormal();
		const double Yaw = FMath::Atan2(Local.Y, Local.X);
		const double Pitch = FMath::Atan2(Local.Z, FVector2D(Local.X, Local.Y).Size());
		const double Most = 1.2 * Hand * Dt;
		Fly.YawRad = FMath::Clamp(Yaw * 2.0 * Dt, -Most, Most);
		Fly.PitchRad = FMath::Clamp(Pitch * 2.0 * Dt, -Most, Most);
		return Local.X;
	};
	switch (HelmOrders)
	{
	case EHelmOrder::Evade:
		// Weaving, rolling, now and then a burst on the burners: hard to hold a sight on.
		Fly.Forward = 1.0;
		Fly.YawRad = FMath::Sin(HelmClock * 1.1) * 0.55 * Hand * Dt;
		Fly.PitchRad = FMath::Cos(HelmClock * 0.9) * 0.4 * Hand * Dt;
		Fly.RollRad = FMath::Sin(HelmClock * 0.7) * 0.5 * Dt;
		Fly.bBurn = FMath::Fmod(HelmClock, 9.0) < 3.0;
		break;
	case EHelmOrder::Close:
		if (Mark)
		{
			const double Ahead = Steer(Mark->GetActorLocation() - Ship->GetActorLocation());
			const double Far = FVector::Dist(Mark->GetActorLocation(), Ship->GetActorLocation());
			Fly.Forward = Ahead > 0.6 ? (Far > 120000.0 ? 1.0 : 0.3) : 0.2;
			Fly.bBurn = Ahead > 0.9 && Far > 300000.0;
		}
		break;
	case EHelmOrder::BreakOff:
		if (Mark)
		{
			const double Ahead = Steer(Ship->GetActorLocation() - Mark->GetActorLocation());
			Fly.Forward = Ahead > 0.3 ? 1.0 : 0.4;
			Fly.bBurn = Ahead > 0.7;
		}
		else
		{
			Fly.Forward = 1.0;
		}
		break;
	default:
		break; // (the flight computer holds her as she is)
	}
	Ship->Helm = Fly;
}

// --- fires and breaches ------------------------------------------------------------------------------------------

namespace
{
	/** The compartment a point on (or just outside) her hull is nearest, within a few metres; -1 for none. */
	int32 NearestRoom(const FSpaceShipClass& Kind, const FVector& AtM)
	{
		int32 Best = -1;
		double BestM = 5.0;
		for (int32 Index = 0; Index < Kind.Compartments.Num(); ++Index)
		{
			const double Far = FMath::Sqrt(Kind.Compartments[Index].Box.ComputeSquaredDistanceToPoint(AtM));
			if (Far < BestM)
			{
				Best = Index;
				BestM = Far;
			}
		}
		return Best;
	}
}

void ASpaceGameMode::SetAlight(const int32 Room, const double Fire)
{
	if (!Ship || !Ship->Class().Compartments.IsValidIndex(Room))
	{
		return;
	}
	const FSpaceShipClass& Kind = Ship->Class();
	Fires.SetNumZeroed(Kind.Compartments.Num());
	if (Fires[Room] <= 0.0)
	{
		CallClock = 0.0;
		CrewCalls(TEXT("Ship"), FString::Printf(TEXT("Fire! Fire in %s!"), *RoomWords(Kind, Room)));
		SpaceLog::Alarm(*this, FString::Printf(TEXT("FIRE IN %s"), *RoomWords(Kind, Room).ToUpper()));
	}
	Fires[Room] = FMath::Clamp(FMath::Max(Fires[Room], Fire), 0.0, 1.0);
}

void ASpaceGameMode::Breach(const int32 Room, const FVector& AtM)
{
	if (!Ship || !Ship->Class().Compartments.IsValidIndex(Room))
	{
		return;
	}
	const FSpaceShipClass& Kind = Ship->Class();
	Breaches.SetNumZeroed(Kind.Compartments.Num());
	BreachPoints.SetNumZeroed(Kind.Compartments.Num());
	if (Breaches[Room] > 0.0)
	{
		return;
	}
	// (Where the hole is, at the foot of the wall nearest it, for whoever patches it to stand at.)
	const FBox Inner = Kind.Compartments[Room].Box.ExpandBy(FVector(-0.5, -0.5, 0.0));
	FVector At = Inner.IsValid ? Inner.GetClosestPointTo(AtM) : Kind.Compartments[Room].Box.GetCenter();
	At.Z = Kind.Compartments[Room].Box.Min.Z;
	Breaches[Room] = 14.0;
	BreachPoints[Room] = At;
	CallClock = 0.0;
	CrewCalls(TEXT("Ship"), FString::Printf(TEXT("Hull breach in %s! She's venting!"), *RoomWords(Kind, Room)));
	SpaceLog::Alarm(*this, FString::Printf(TEXT("HULL BREACH IN %s"), *RoomWords(Kind, Room).ToUpper()));
}

void ASpaceGameMode::HullHit(const FVector& AtCm, const double Through)
{
	if (!Ship || !Ship->Class().bWalkIn || Ship->Class().Compartments.IsEmpty() || Through <= 0.0)
	{
		return;
	}
	const FSpaceShipClass& Kind = Ship->Class();
	const FVector AtM = Ship->ToShipM(AtCm);
	const int32 Room = NearestRoom(Kind, AtM);
	if (Room < 0)
	{
		return;
	}
	// A fire, the likelier the harder the hit; a breach, from a heavy hit on a hull already weakened.
	if (FMath::FRand() < FMath::Clamp(Through / 40.0, 0.0, 0.45))
	{
		SetAlight(Room, 0.12 + Through / 200.0);
	}
	if (Through > 16.0 && Ship->HullLevel() < 0.6 && FMath::FRand() < 0.15 + (0.6 - Ship->HullLevel()))
	{
		Breach(Room, AtM);
	}
}

void ASpaceGameMode::TickFires(const float DeltaSeconds)
{
	if (!Ship)
	{
		return;
	}
	const FSpaceShipClass& Kind = Ship->Class();
	if (FiresShip != Kind.Id)
	{
		for (int32 Index = 0; Index < Fires.Num(); ++Index)
		{
			Ship->SetFireGlow(Index, FVector::ZeroVector, 0.0);
		}
		Fires.Init(0.0, Kind.Compartments.Num());
		Breaches.Init(0.0, Kind.Compartments.Num());
		BreachPoints.Init(FVector::ZeroVector, Kind.Compartments.Num());
		FiresShip = Kind.Id;
	}
	FireClock -= DeltaSeconds;
	if (FireClock > 0.0)
	{
		return;
	}
	constexpr double Step = 0.5;
	FireClock = Step;
	const TArray<ASpaceNpc*> Crew = CompanyAboard();
	TArray<ASpaceNpc*> Aboard = Crew;
	for (ASpaceNpc* Each : Boarders)
	{
		if (IsValid(Each) && Each->IsAboard(Ship))
		{
			Aboard.Add(Each);
		}
	}
	const int32 PlayerRoom = Walker && Walker->IsAboard() && Walker->ShipOf() == Ship && !Ship->HasPilot() ? Kind.RoomOf(Ship->ToShipM(Walker->GetActorLocation()) - FVector(0.0, 0.0, 0.92)) : -1;
	TArray<FSpaceBay>& Bays = Ship->Machinery().Bays();
	for (int32 Room = 0; Room < Kind.Compartments.Num(); ++Room)
	{
		const FBox Space = Kind.Compartments[Room].Box;
		if (Fires[Room] > 0.0)
		{
			// Those at it put it out (the better hands faster); left alone it grows; open to space, it starves.
			double Hands = 0.0;
			for (const ASpaceNpc* Each : Crew)
			{
				if (Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Firefight && !Each->IsOutOfIt() && !Each->IsWalkingAboard() && Kind.RoomOf(Each->ShipPoint()) == Room)
				{
					Hands += 1.0 + 0.25 * Each->SkillLevel();
				}
			}
			Fires[Room] += (Hands > 0.0 ? -0.075 * Hands : 0.02) * Step - (IsBreached(Room) ? 0.2 * Step : 0.0);
			Fires[Room] = FMath::Clamp(Fires[Room], 0.0, 1.0);
			Ship->SetFireGlow(Room, FVector(Space.GetCenter().X, Space.GetCenter().Y, Space.Min.Z + 0.6), Fires[Room]);
			if (Fires[Room] <= 0.0)
			{
				CallClock = 0.0;
				CrewCalls(TEXT("Ship"), FString::Printf(TEXT("The fire in %s is out."), *RoomWords(Kind, Room)));
				continue;
			}
			const double Fire = Fires[Room];
			// Through the doorways, once it is well alight.
			if (Fire > 0.6)
			{
				for (const FSpacePassSpec& Pass : Kind.Passes)
				{
					for (int32 Side = 0; Side < 2; ++Side)
					{
						const int32 Other = Pass.Room[1 - Side];
						if (Pass.Room[Side] == Room && Kind.Compartments.IsValidIndex(Other) && Fires[Other] <= 0.0 && FMath::FRand() < 0.02 * Step)
						{
							SetAlight(Other, 0.1);
						}
					}
				}
			}
			// The machinery in it cooks; raging, the hull itself suffers.
			for (FSpaceBay& Bay : Bays)
			{
				if (Bay.IsFitted() && Kind.RoomOf(Bay.StandM) == Room)
				{
					Bay.Health = FMath::Max(0.02f, Bay.Health - static_cast<float>(0.01 * Fire * Step));
				}
			}
			if (Fire > 0.8)
			{
				Ship->MendHull(-0.002 * Step);
			}
			// Heat and smoke for whoever is in it (those fighting it, less).
			for (ASpaceNpc* Each : Aboard)
			{
				if (!Each->IsOutOfIt() && Kind.RoomOf(Each->ShipPoint()) == Room)
				{
					const bool bAtIt = Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Firefight;
					Each->TakeHit(2.0 * Fire * Step * (bAtIt ? 0.35 : 1.0), Ship->FromShipM(Each->ShipPoint()), nullptr);
				}
			}
			if (PlayerRoom == Room)
			{
				Walker->TakeHit(1.6 * Fire * Step, Walker->GetActorLocation(), nullptr);
			}
			// What it looks like: flames about the compartment, more the worse it is.
			if (Battle)
			{
				for (int32 Flame = 0; Flame < 1 + FMath::FloorToInt32(Fire * 3.0); ++Flame)
				{
					const FVector At(FMath::FRandRange(Space.Min.X + 0.4, Space.Max.X - 0.4), FMath::FRandRange(Space.Min.Y + 0.4, Space.Max.Y - 0.4), Space.Min.Z + FMath::FRandRange(0.2, 1.4));
					Battle->Burst(Ship->FromShipM(At), 0.25 + 0.55 * Fire);
				}
			}
		}
		if (IsBreached(Room))
		{
			// Patched by whoever is at the hole: quickly with a hull patch to hand, slowly without.
			const bool bPatches = Economy.Hold().Count(TEXT("hull_patch")) > 0 || PlayerPack.Count(TEXT("hull_patch")) > 0;
			double Work = 0.0;
			for (const ASpaceNpc* Each : Crew)
			{
				if (Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Patch && !Each->IsOutOfIt() && !Each->IsWalkingAboard()
					&& FVector::Dist2D(Each->ShipPoint(), BreachPoints[Room]) < 1.6)
				{
					Work += (bPatches ? 1.0 : 0.35) * (1.0 + 0.2 * Each->SkillLevel());
				}
			}
			Breaches[Room] -= Work * Step;
			if (Breaches[Room] <= 0.0)
			{
				Breaches[Room] = 0.0;
				if (Economy.Hold().Remove(TEXT("hull_patch"), 1) == 0)
				{
					PlayerPack.Remove(TEXT("hull_patch"), 1);
				}
				CallClock = 0.0;
				CrewCalls(TEXT("Ship"), FString::Printf(TEXT("The breach in %s is sealed."), *RoomWords(Kind, Room)));
				continue;
			}
			// Open to space: cold and airless for whoever is in it; the hull weakening round the hole.
			for (ASpaceNpc* Each : Aboard)
			{
				if (!Each->IsOutOfIt() && Kind.RoomOf(Each->ShipPoint()) == Room)
				{
					const bool bAtIt = Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Patch;
					Each->TakeHit(1.5 * Step * (bAtIt ? 0.5 : 1.0), Ship->FromShipM(Each->ShipPoint()), nullptr);
				}
			}
			if (PlayerRoom == Room)
			{
				Walker->TakeHit(1.2 * Step, Walker->GetActorLocation(), nullptr);
			}
			Ship->MendHull(-0.001 * Step);
			if (Battle)
			{
				Battle->Burst(Ship->FromShipM(BreachPoints[Room] + FVector(0.0, 0.0, 1.0)), 0.2);
			}
		}
	}
}

FString ASpaceGameMode::AboardStatus() const
{
	if (!Ship || !Ship->Class().bWalkIn)
	{
		return FString();
	}
	TArray<FString> Parts;
	if (Action.bOn)
	{
		// Leading a boarding herself: how it stands aboard the prize.
		int32 Hers = 0;
		int32 Mine = 0;
		for (const TWeakObjectPtr<ASpaceNpc>& Each : Action.Defenders)
		{
			Hers += Each.IsValid() && !Each->IsOutOfIt() ? 1 : 0;
		}
		for (const TWeakObjectPtr<ASpaceNpc>& Each : Action.Party)
		{
			Mine += Each.IsValid() && !Each->IsOutOfIt() ? 1 : 0;
		}
		Parts.Add(FString::Printf(TEXT("BOARDING THE %s: %d OF HERS STANDING, %d OF YOURS WITH YOU"), *Action.PrizeName.ToUpper(), Hers, Mine));
	}
	int32 Live = 0;
	for (const ASpaceNpc* Each : Boarders)
	{
		Live += IsValid(Each) && !Each->IsOutOfIt() ? 1 : 0;
	}
	if (Live > 0)
	{
		Parts.Add(FString::Printf(TEXT("%d BOARDER%s ABOARD, %s"), Live, Live == 1 ? TEXT("") : TEXT("S"), *BoardersAim().ToUpper()));
	}
	else if (bActionStations)
	{
		Parts.Add(BreachClock >= 0.0 ? TEXT("ACTION STATIONS: THEY ARE CUTTING IN") : TEXT("ACTION STATIONS"));
	}
	const FSpaceShipClass& Kind = Ship->Class();
	bool bHasFireOrBreach = false;
	for (int32 Room = 0; Room < Kind.Compartments.Num(); ++Room)
	{
		if (FireIn(Room) > 0.0)
		{
			bHasFireOrBreach = true;
			Parts.Add(FString::Printf(TEXT("FIRE IN %s"), *RoomWords(Kind, Room).ToUpper()));
		}
		if (IsBreached(Room))
		{
			bHasFireOrBreach = true;
			Parts.Add(FString::Printf(TEXT("BREACH IN %s"), *RoomWords(Kind, Room).ToUpper()));
		}
	}
	if (!bHasFireOrBreach
		&& (Ship->HullLevel() < SpaceCrewOps::DamageIntegrityThreshold
			|| Ship->Machinery().WorstHealth() < SpaceCrewOps::DamageIntegrityThreshold
			|| Ship->Machinery().MaxCoreHeat() >= SpaceCrewOps::OverheatThreshold
			|| Ship->CoreHeat() >= SpaceCrewOps::OverheatThreshold))
	{
		Parts.Add(TEXT("DAMAGE CONTROL"));
	}
	if (!AwayParty.IsEmpty())
	{
		const ASpaceWarship* Prize = AwayPrize.Get();
		Parts.Add(FString::Printf(TEXT("BOARDING PARTY AWAY: %s"), Prize ? *Prize->BoardingState().ToUpper() : TEXT("NO WORD")));
	}
	if (Parts.IsEmpty())
	{
		return FString();
	}
	return FString::Join(Parts, TEXT("  ·  ")) + TEXT("  ·  Y: ORDERS");
}

// --- talk at the mess ----------------------------------------------------------------------------------------------

void ASpaceGameMode::TickMessTalk(const float DeltaSeconds)
{
	if (!Ship || !Walker)
	{
		return;
	}
	const double Now = GetWorld()->GetTimeSeconds();
	// What is being said: heard by the captain if she is near whoever says it.
	for (int32 Index = MessLines.Num() - 1; Index >= 0; --Index)
	{
		if (Now < MessLines[Index].Key)
		{
			continue;
		}
		const TPair<FString, FString> Said = MessLines[Index].Value;
		MessLines.RemoveAt(Index);
		const ASpaceNpc* Speaker = CrewAboard.FindRef(Said.Key).Get();
		if (Speaker && Walker->IsAboard() && Walker->ShipOf() == Ship && FVector::Dist(Speaker->GetActorLocation(), Walker->GetActorLocation()) < 900.0)
		{
			Walker->Hear(Said.Key, Said.Value);
		}
		UE_LOG(LogTemp, Display, TEXT("[aboard] at the mess, %s: %s"), *Said.Key, *Said.Value);
	}
	MessTalkClock -= DeltaSeconds;
	if (MessTalkClock > 0.0 || bActionStations || !MessLines.IsEmpty())
	{
		return;
	}
	MessTalkClock = 28.0 + FMath::FRand() * 12.0;
	// Two of them sat at the mess.
	TArray<const ASpaceNpc*> Sat;
	for (const ASpaceNpc* Each : CompanyAboard())
	{
		if (!Each->IsOutOfIt() && Each->Duty().Kind == ASpaceNpc::FDuty::EKind::Mess && Each->IsSitting())
		{
			Sat.Add(Each);
		}
	}
	if (Sat.Num() < 2)
	{
		return;
	}
	const FString A = Sat[0]->Name();
	const FString B = Sat[1]->Name();
	const FString BFirst = B.Left(B.Find(TEXT(" ")) > 0 ? B.Find(TEXT(" ")) : B.Len());
	double Spirits = 0.0;
	for (const FSpaceCrew& Hand : Economy.Crew())
	{
		Spirits += Hand.Morale / FMath::Max(1, Economy.Crew().Num());
	}
	// What there is to talk about, in turn: the last fight aboard, the brig, the machinery, how they feel, where she is bound.
	TArray<TPair<FString, FString>> Topics;
	if (LastParty.bOver && LastParty.Started > 0)
	{
		Topics.Add(TPair<FString, FString>(FString::Printf(TEXT("%d of them came aboard, last time. I still hear them on the stairs."), LastParty.Started),
			LastParty.GotAway > 0 ? FString(TEXT("And some of them walked off with the cargo. Next time we hold the hold.")) : FString(TEXT("None of them walked off her, though. Not one."))));
	}
	if (PrizeOwed > 0)
	{
		Topics.Add(TPair<FString, FString>(FString::Printf(TEXT("Still no sign of our share for %s."), *PrizeFor), Economy.Now() - PrizeOwedSince > FSpaceEconomy::DaySeconds
			? FString(TEXT("A day and more. A captain who holds back prize money doesn't keep a crew.")) : FString(TEXT("Give it time. The captain's good for it."))));
	}
	if (Prisoners().Num() > 0)
	{
		Topics.Add(TPair<FString, FString>(FString::Printf(TEXT("%d in the brig. Feeding them out of our rations."), Prisoners().Num()), TEXT("The captain'll sell them on at the next port. Bounty's good for raiders.")));
	}
	const TArray<FSpaceFault> Faults = Ship->Machinery().Faults(0.6f);
	if (Faults.Num() > 0)
	{
		Topics.Add(TPair<FString, FString>(FString::Printf(TEXT("The %s is playing up again."), *Faults[0].Name.ToLower()), Economy.Hold().Count(TEXT("spares")) > 0 ? FString(TEXT("There's spares in the hold. It'll be seen to."))
			: FString(TEXT("And no spares aboard. Somebody tell the captain."))));
	}
	Topics.Add(Spirits >= 65.0 ? TPair<FString, FString>(TEXT("Best berth I've had. Captain pays on the day."), TEXT("And feeds us. Don't jinx it."))
		: Spirits >= 35.0 ? TPair<FString, FString>(TEXT("Could be worse. Could be hauling ore for the Combine."), TEXT("Could be better, too."))
		: TPair<FString, FString>(TEXT("When did we last see a credit, eh?"), TEXT("If it goes on like this, I'm off at the next port.")));
	const int32 Bound = Ship->Destination();
	Topics.Add(TPair<FString, FString>(TEXT("Where are we bound, anyway?"), Bound >= 0 && System.Place(Bound).bExists ? FString::Printf(TEXT("%s, the captain says."), *System.Place(Bound).Name)
		: FString(TEXT("Nobody's told me. Wherever the work is."))));
	const TPair<FString, FString> Talk = Topics[MessTopic++ % Topics.Num()];
	MessLines.Add(TPair<double, TPair<FString, FString>>(Now, TPair<FString, FString>(A, FString::Printf(TEXT("%s. %s"), *BFirst, *Talk.Key))));
	MessLines.Add(TPair<double, TPair<FString, FString>>(Now + 4.0, TPair<FString, FString>(B, Talk.Value)));
}

// --- the brig --------------------------------------------------------------------------------------------------------

void ASpaceGameMode::BrigPage(FSpaceMenuPage& Page, const int32 PersonId)
{
	FSpacePerson* Who = Factions.Person(PersonId);
	if (!Who || !Who->bPrisoner)
	{
		Page.Title = TEXT("The brig");
		Page.Add(TEXT("Back")).Act = [this]() { MenuStack.Back(); };
		return;
	}
	static const TCHAR* Tempers[] = {TEXT("steady"), TEXT("warm"), TEXT("sharp"), TEXT("greedy"), TEXT("proud")};
	Page.Title = Who->Name;
	Page.Glyph = TEXT("lock");
	Page.Subtitle = FString::Printf(TEXT("In the brig  ·  %s%s  ·  %s"), *Factions.RankName(*Who), Who->Faction < ESpaceFaction::Count ? *FString::Printf(TEXT(" of the %s"), FSpaceFactions::Info(Who->Faction).Name) : TEXT(""),
		Tempers[FMath::Clamp(static_cast<int32>(Who->Temper), 0, 4)]);
	// Questioned: what their side has about the system, if they will say. The proud and the senior say least; the
	// greedy and the frightened (the junior) most.
	const bool bAsked = Questioned.Contains(PersonId);
	FSpaceMenuRow& Ask = Page.Add(TEXT("Question them"));
	Ask.Glyph = TEXT("person");
	Ask.Colour = bAsked ? Dim : Glass;
	Ask.Hint = bAsked ? TEXT("they have said all they will") : TEXT("where their people's ships are, if they will say");
	if (!bAsked)
	{
		Ask.Act = [this, PersonId]()
		{
			Questioned.Add(PersonId);
			FSpacePerson* Them = Factions.Person(PersonId);
			if (!Them)
			{
				return;
			}
			const double Willing = 0.65 - 0.12 * Them->Rank + (Them->Temper == ESpaceTemper::Greedy ? 0.2 : Them->Temper == ESpaceTemper::Proud ? -0.3 : 0.0);
			FString Said = TEXT("They look at the deck and say nothing at all.");
			if (FMath::FRand() < Willing && Sim.IsBuilt())
			{
				// Their side's ships in this system, the biggest first.
				const FSpaceFleet* Best = nullptr;
				for (const FSpaceFleet& Each : Sim.Fleets())
				{
					const int32 Where = Each.Moving() ? Each.To : Each.At;
					if (Each.Faction == Them->Faction && Each.State != FSpaceFleet::EState::Gone && Where >= 0 && Sim.StarOf(Where) == StarHere() && (!Best || Each.Ships > Best->Ships))
					{
						Best = &Each;
					}
				}
				if (Best)
				{
					const int32 Where = Best->Moving() ? Best->To : Best->At;
					Said = FString::Printf(TEXT("\"%s. %d ships, %s %s.\""), *Best->Name, Best->Ships, Best->Moving() ? TEXT("on the way to") : TEXT("at"), *Sim.PlaceName(Where));
					Rumour(FString::Printf(TEXT("A prisoner says %s is %s %s with %d ships."), *Best->Name, Best->Moving() ? TEXT("bound for") : TEXT("at"), *Sim.PlaceName(Where), Best->Ships), Where, true);
				}
				else
				{
					Said = TEXT("\"There's none of ours in this system. You've had the lot of us.\"");
				}
			}
			Announce(FString::Printf(TEXT("%s: %s"), *Them->Name.ToUpper(), *Said.ToUpper()));
			MenuStack.Back();
		};
	}
	// Offered a berth: some will (raiders more readily than soldiers, the junior more than the senior); in low spirits.
	const bool bRoom = Economy.Crew().Num() < Ship->Class().Berths;
	FSpaceMenuRow& Berth = Page.Add(TEXT("Offer them a berth"));
	Berth.Glyph = TEXT("person");
	Berth.Colour = bRoom ? Glass : Dim;
	Berth.Hint = bRoom ? TEXT("sign them on as security: they may, and if they do they start low in spirits") : TEXT("every berth is taken");
	if (bRoom)
	{
		Berth.Act = [this, PersonId]()
		{
			FSpacePerson* Them = Factions.Person(PersonId);
			if (!Them)
			{
				return;
			}
			const double Willing = (Them->Faction == ESpaceFaction::Kites || Sim.IsPirate(Them->Faction) ? 0.55 : 0.25) - 0.1 * Them->Rank + (Them->Temper == ESpaceTemper::Greedy ? 0.2 : 0.0);
			if (FMath::FRand() < Willing)
			{
				FSpaceCrew Hand;
				Hand.Name = Them->Name;
				Hand.Role = FSpaceCrew::ERole::Security;
				Hand.Skill = FMath::Clamp(Them->Rank, 1, 2);
				Hand.Wage = 30;
				Hand.Model = Them->Model.IsEmpty() ? FString(TEXT("guard")) : Them->Model;
				Hand.Morale = 25.0;
				Hand.Conscience = FMath::Min(FSpaceEconomy::ConscienceOf(Hand.Name), 0); // (they fought for the other side: not the most particular)
				if (Economy.SignOn(Hand))
				{
					Them->bPrisoner = false;
					Them->bKeep = true;
					Announce(FString::Printf(TEXT("%s SIGNS ON: OUT OF THE BRIG, INTO A BERTH"), *Them->Name.ToUpper()));
				}
			}
			else
			{
				Announce(FString::Printf(TEXT("%s: \"I'd sooner rot in here.\""), *Them->Name.ToUpper()));
			}
			MenuStack.Back();
		};
	}
	Page.Add(TEXT("Back")).Act = [this]() { MenuStack.Back(); };
}

// --- prize money ---------------------------------------------------------------------------------------------------

void ASpaceGameMode::OwePrizeMoney(const int32 Credits, const FString& For)
{
	if (Credits <= 0 || Economy.Crew().IsEmpty())
	{
		return;
	}
	if (PrizeOwed <= 0)
	{
		PrizeOwedSince = Economy.Now();
	}
	PrizeOwed += Credits;
	PrizeFor = PrizeFor.IsEmpty() ? For : PrizeFor + TEXT(", ") + For;
	Announce(FString::Printf(TEXT("THE CREW EXPECT THEIR SHARE: %d cr OF PRIZE MONEY (Y)"), PrizeOwed));
}

void ASpaceGameMode::TickPrizeMoney(const float DeltaSeconds)
{
	PrizeSourClock -= DeltaSeconds;
	if (PrizeOwed <= 0 || PrizeSourClock > 0.0)
	{
		return;
	}
	PrizeSourClock = 60.0;
	// Owed past a day: a little sourer each time it is looked at (a few points a day in all).
	if (Economy.Now() - PrizeOwedSince > FSpaceEconomy::DaySeconds)
	{
		Economy.CrewMorale(-0.2);
	}
}
