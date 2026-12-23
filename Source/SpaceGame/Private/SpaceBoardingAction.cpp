// The captain leading her boarding party herself, on foot through the prize's own decks (FLEET_DESIGN.md, Boarding).
//
// A beaten warship stands on one of the ships that can be walked (a corvette or a frigate on the Halcyon, the bigger
// ships on the Bastion). When the captain goes across with her security, a shell of the prize's own model is put where
// the prize lies (the prize herself hidden and held still while it lasts), and the fight is had on foot: the captain
// and her people in through the prize's way in, the prize's people (her security and her crew with arms) holding the
// doorways back to her bridge, falling back on it, making a last stand there, giving up when it is hopeless. Her bridge
// held, or her people all down or given up, she is taken (she fights on for the captain's side, her people to the
// brig); the captain shot down, the party carries her back and the prize is still her own. Either way the captain and
// her people go back to their own ship as they come out of it.

#include "SpaceGameMode.h"

#include "Components/CapsuleComponent.h"
#include "EngineUtils.h"
#include "SpaceCharacter.h"
#include "SpaceFleet.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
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

namespace
{
	using EDuty = ASpaceNpc::FDuty::EKind;

	bool IsBoardableShipClass(const FString& Id)
	{
		return !Id.IsEmpty()
			&& SpaceShips::Has(Id)
			&& SpaceShips::Class(Id).bWalkIn
			&& SpaceShips::Class(Id).Passes.IsValidIndex(SpaceShips::Class(Id).EntryPass);
	}

	/** Resolves a walkable, boardable ship model with a valid EntryPass (supporting all 7 walkable V7 classes
	 *  and upgrading unavailable/non-entry legacy hulls to Bastion V7 / Bastion / Halcyon V7 / Halcyon). */
	FString ResolveBoardingModel(const FString& RequestedModel)
	{
		SpaceShips::LoadBuilt();
		if (IsBoardableShipClass(RequestedModel))
		{
			return RequestedModel;
		}
		if (!RequestedModel.IsEmpty() && !RequestedModel.EndsWith(TEXT("_v7")) && !RequestedModel.EndsWith(TEXT("_v6")))
		{
			const FString V7Candidate = RequestedModel + TEXT("_v7");
			if (IsBoardableShipClass(V7Candidate))
			{
				return V7Candidate;
			}
		}
		for (const TCHAR* Fallback : {TEXT("bastion_v7"), TEXT("bastion"), TEXT("halcyon_v7"), TEXT("halcyon")})
		{
			if (IsBoardableShipClass(Fallback))
			{
				return Fallback;
			}
		}
		return RequestedModel;
	}

	/** Resolves the true command bridge/cockpit compartment across legacy and V7 ships.
	 *  Explicitly skips corridor/lobby/hall prefixes so Foundry V7 picks `mining_control_bridge`
	 *  instead of `bridge_corridor`, and handles `command_bridge`, `stealth_flight_deck`, `cockpit`, `tandem_cockpit`. */
	int32 ResolveBridgeRoom(const FSpaceShipClass& Kind)
	{
		for (int32 Index = 0; Index < Kind.Compartments.Num(); ++Index)
		{
			if (Kind.Compartments[Index].Name == TEXT("bridge"))
			{
				return Index;
			}
		}
		for (int32 Index = 0; Index < Kind.Compartments.Num(); ++Index)
		{
			const FString Lower = Kind.Compartments[Index].Name.ToLower();
			const bool bIsCommand = Lower.Contains(TEXT("bridge")) || Lower.Contains(TEXT("cockpit")) || Lower.Contains(TEXT("flight_deck"));
			const bool bIsPassage = Lower.Contains(TEXT("corridor")) || Lower.Contains(TEXT("lobby")) || Lower.Contains(TEXT("hall"));
			if (bIsCommand && !bIsPassage)
			{
				return Index;
			}
		}
		const int32 FallbackNamed = Kind.RoomNamed(TEXT("bridge"));
		if (Kind.Compartments.IsValidIndex(FallbackNamed))
		{
			return FallbackNamed;
		}
		const int32 SeatRoom = Kind.RoomOf(Kind.StandBySeatM + FVector(0.0, 0.0, 0.2));
		if (Kind.Compartments.IsValidIndex(SeatRoom))
		{
			return SeatRoom;
		}
		return Kind.Compartments.Num() > 0 ? Kind.Compartments.Num() - 1 : -1;
	}

	/** Clamps a ship-local floor spawn point cleanly inside the specified compartment's walkable bounds. */
	FVector ClampInsideCompartment(const FSpaceShipClass& Kind, const int32 RoomIdx, const FVector& CandidateM)
	{
		if (!Kind.Compartments.IsValidIndex(RoomIdx))
		{
			return CandidateM;
		}
		const FBox& Box = Kind.Compartments[RoomIdx].Box;
		const double MarginX = FMath::Min(0.45, (Box.Max.X - Box.Min.X) * 0.25);
		const double MarginY = FMath::Min(0.45, (Box.Max.Y - Box.Min.Y) * 0.25);
		return FVector(
			FMath::Clamp(CandidateM.X, Box.Min.X + MarginX, Box.Max.X - MarginX),
			FMath::Clamp(CandidateM.Y, Box.Min.Y + MarginY, Box.Max.Y - MarginY),
			Box.Min.Z);
	}
}

bool ASpaceGameMode::StartBoardingAction(ASpaceWarship* Prize, const int32 Side, const TArray<ASpaceNpc*>& Going)
{
	if (!Prize || !Ship || !Walker || Action.bOn || Going.IsEmpty())
	{
		return false;
	}
	// (Her own decks, if they can be come aboard by a door; otherwise fall back to a boardable V7/legacy hull.)
	const FString Model = ResolveBoardingModel(Prize->Kind().Model);
	if (!IsBoardableShipClass(Model))
	{
		return false;
	}
	// Her decks, where she lies; she herself out of sight and held still while they are fought through.
	ASpaceShip* Shell = GetWorld()->SpawnActor<ASpaceShip>();
	if (!Shell)
	{
		return false;
	}
	Shell->bShell = true;
	Shell->SetSystem(&System);
	Shell->SetClass(Model);
	Shell->PlaceInFlight(BodyAt(Prize->GetActorLocation()) ? BodyAt(Prize->GetActorLocation()) : Planet.Get(), Prize->GetActorLocation(), Prize->GetActorForwardVector(), Prize->GetActorUpVector());
	Shell->SetActorTickEnabled(false);
	BoardingShell = Shell;
	Prize->SetActorHiddenInGame(true);
	Prize->SetActorEnableCollision(false);
	Prize->SetActorTickEnabled(false);
	Prize->bBoardedOnFoot = true;
	const FSpaceShipClass& Kind = Shell->Class();
	Action = FBoardingActionState();
	Action.bOn = true;
	Action.Prize = Prize;
	Action.Side = Side;
	Action.Ours = Factions.Member();
	Action.Theirs = Prize->Faction();
	Action.PrizeName = Prize->Title();
	Action.ReturnM = Ship->ToShipM(Walker->GetActorLocation()) - FVector(0.0, 0.0, 0.92);
	// In by her way in: the captain first, her people behind — clamped strictly inside the entry compartment
	// so multi-rank boarding parties never spawn backward through the airlock/ramp into open space.
	const FSpacePassSpec& Way = Kind.Passes[Kind.EntryPass];
	const int32 EntryRoom = Way.Room[1];
	const FVector Inside = ClampInsideCompartment(Kind, EntryRoom, Way.MouthM[1] + Way.IntoM[1] * 1.9);
	const FVector Across = FVector::CrossProduct(FVector::UpVector, Way.IntoM[1]).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	Walker->SetShip(Shell);
	Walker->StandAt(Shell->FromShipM(Inside + FVector(0.0, 0.0, 0.95)));
	Walker->bGroundFound = true;
	Walker->StandUpAboard(Shell->GetActorQuat().RotateVector(Way.IntoM[1]));
	int32 Slot = 0;
	for (ASpaceNpc* Each : Going)
	{
		const FString Name = Each->Name();
		const int32 Person = Each->Person();
		const int32 Grade = Each->SkillLevel();
		FString Look = TEXT("guard");
		for (const FSpaceCrew& Hand : Economy.Crew())
		{
			Look = Hand.Name == Name ? Hand.Model : Look;
		}
		// Release any shipboard Smart-Object station claim on the player's ship before disembarking.
		SpaceCrewOps::ReleaseCrewClaimOnShip(Ship, SpaceCrewOps::MakeCrewClaimantId(Name, Person));
		Economy.SetAway(Name, true);
		CrewAboard.Remove(Name);
		Each->Destroy();
		const FVector RawAt = Inside - Way.IntoM[1] * (0.75 + 0.65 * (Slot / 2)) + Across * ((Slot % 2 == 0 ? 1.0 : -1.0) * 0.65);
		const FVector At = ClampInsideCompartment(Kind, EntryRoom, RawAt);
		ASpaceNpc* Hand = GetWorld()->SpawnActor<ASpaceNpc>();
		Hand->Stand(Look, GetTypeHash(Name), Shell->FromShipM(At), Shell->GetActorForwardVector(), Shell->GetActorUpVector(), -1, /*bDeferAppearance=*/true);
		Hand->Board(Shell, At, Name, TEXT("security"), TEXT("With you, captain."));
		Hand->Bind(Person, Name, FString());
		Hand->SetTrade(static_cast<int32>(FSpaceCrew::ERole::Security), Grade);
		Hand->SetFollowSlot(Slot);
		ASpaceNpc::FDuty Duty;
		Duty.Kind = EDuty::Follow;
		Duty.Who = Walker;
		Duty.Words = TEXT("with you, aboard her");
		Hand->SetDuty(Duty);
		Action.Party.Add(Hand);
		Action.PartyNames.Add(Name);
		++Slot;
	}
	// Her people: her security, and those of her crew with arms, at the doorways back from her way in to her bridge.
	const int32 Bridge = ResolveBridgeRoom(Kind);
	const TArray<int32> Line = Kind.PassesBetween(EntryRoom, Bridge);
	const int32 StartPassIdx = Line.Num() >= 3 ? 1 : 0;
	const int32 Count = FMath::Clamp(FMath::RoundToInt32(Prize->DefenceStrength() / 1.8), 3, 8);
	static const TCHAR* Looks[] = {TEXT("guard"), TEXT("worker"), TEXT("guard"), TEXT("traveller")};
	for (int32 Index = 0; Index < Count; ++Index)
	{
		// Two to the first interior doorway past her way in, then back along the way to her bridge, the last few in the bridge itself.
		FVector At = Kind.Compartments.IsValidIndex(Bridge) ? Kind.ShelterSpot(Bridge, Index, Inside) : Kind.StandBySeatM;
		FVector Face = (Inside - At).GetSafeNormal2D(UE_SMALL_NUMBER, -FVector::ForwardVector);
		const int32 Door = Line.IsValidIndex(StartPassIdx + Index / 2) ? Line[StartPassIdx + Index / 2] : -1;
		if (Door >= 0)
		{
			const FSpacePassSpec& Pass = Kind.Passes[Door];
			// (From the side of it nearer her bridge.)
			const int32 Far = Kind.Hops(Pass.Room[0], Bridge) < Kind.Hops(Pass.Room[1], Bridge) ? Pass.Room[0] : Pass.Room[1];
			Kind.HoldSpot(Door, Far, Index % 2, At, Face);
			At = ClampInsideCompartment(Kind, Far, At);
		}
		else if (Kind.Compartments.IsValidIndex(Bridge))
		{
			At = ClampInsideCompartment(Kind, Bridge, At);
		}
		const uint32 Seed = 5100 + 37 * Index + static_cast<uint32>(Action.PrizeName.Len());
		ASpaceNpc* Guard = GetWorld()->SpawnActor<ASpaceNpc>();
		Guard->Stand(Looks[Index % UE_ARRAY_COUNT(Looks)], Seed, Shell->FromShipM(At), Shell->GetActorForwardVector(), Shell->GetActorUpVector(), -1);
		FSpacePerson& Who = Factions.Stranger(Action.Theirs < ESpaceFaction::Count ? Action.Theirs : ESpaceFaction::Kites, Index == 0 ? 3 : 1 + Index % 2,
			Action.Theirs == ESpaceFaction::Kites ? TEXT("raider") : TEXT("guard"), Looks[Index % UE_ARRAY_COUNT(Looks)], Seed);
		Guard->Bind(Who.Id, Who.Name, Factions.RankName(Who));
		Guard->BoardAsEnemy(Shell, At, Seed, Action.Theirs < ESpaceFaction::Count ? Action.Theirs : ESpaceFaction::Kites);
		ASpaceNpc::FDuty Duty;
		Duty.Kind = EDuty::Hold;
		Duty.AtM = At;
		Duty.FaceM = Face;
		Duty.Words = TEXT("holding her");
		Guard->SetDuty(Duty);
		Action.Defenders.Add(Guard);
	}
	Action.DefendersStart = Action.Defenders.Num();
	Announce(FString::Printf(TEXT("YOU ARE ABOARD THE %s WITH %d OF YOURS: %d OF HERS STAND BETWEEN YOU AND HER BRIDGE"), *Action.PrizeName.ToUpper(), Action.Party.Num(), Action.DefendersStart));
	UE_LOG(LogTemp, Display, TEXT("[aboard] the captain leads the boarding of %s: %d with her, %d against"), *Action.PrizeName, Action.Party.Num(), Action.DefendersStart);
	return true;
}

void ASpaceGameMode::TickBoardingAction(const float DeltaSeconds)
{
	if (!Action.bOn)
	{
		return;
	}
	ASpaceWarship* Prize = Action.Prize.Get();
	ASpaceShip* Shell = BoardingShell.Get();
	if (!Prize || !Shell || !Walker)
	{
		EndBoardingAction(false);
		return;
	}
	// Drive canonical multi-deck ship elevators (Bastion V7, Foundry V7, Sovereign V7, Halcyon V7)
	// even though BoardingShell's main flight Tick() is disabled during on-foot boarding actions.
	Shell->StepShipElevators(DeltaSeconds);
	Action.Clock += DeltaSeconds;
	Action.ThinkClock -= DeltaSeconds;
	if (Walker->IsDown())
	{
		// Shot down in her: her people carry the captain back, and the prize is still her own.
		EndBoardingAction(false);
		return;
	}
	if (Action.ThinkClock > 0.0)
	{
		return;
	}
	Action.ThinkClock = 0.5;
	// Clean up any shipboard Smart-Object station claims belonging to downed/dead/surrendered actors on BoardingShell.
	SpaceCrewOps::PruneInvalidClaimsOnShip(Shell);
	const FSpaceShipClass& Kind = Shell->Class();
	const int32 Bridge = ResolveBridgeRoom(Kind);
	TArray<ASpaceNpc*> Standing;
	TArray<ASpaceNpc*> Out;
	for (const TWeakObjectPtr<ASpaceNpc>& Each : Action.Defenders)
	{
		if (ASpaceNpc* Guard = Each.Get())
		{
			(Guard->IsOutOfIt() ? Out : Standing).Add(Guard);
		}
	}
	// Where the boarders are: the captain and her people on their feet.
	TArray<FVector> Ours;
	Ours.Add(Shell->ToShipM(Walker->GetActorLocation()) - FVector(0.0, 0.0, 0.92));
	for (const TWeakObjectPtr<ASpaceNpc>& Each : Action.Party)
	{
		if (Each.IsValid() && !Each->IsOutOfIt())
		{
			Ours.Add(Each->ShipPoint());
		}
	}
	// Taken: her people all down or given up; or her bridge ours, with nobody of hers on their feet in it, a few seconds.
	bool bHersInBridge = false;
	bool bOursInBridge = false;
	if (Kind.Compartments.IsValidIndex(Bridge))
	{
		for (const ASpaceNpc* Guard : Standing)
		{
			bHersInBridge = bHersInBridge || Kind.RoomOf(Guard->ShipPoint()) == Bridge;
		}
		for (const FVector& At : Ours)
		{
			bOursInBridge = bOursInBridge || Kind.RoomOf(At) == Bridge;
		}
	}
	Action.BridgeHeldFor = bOursInBridge && !bHersInBridge ? Action.BridgeHeldFor + 0.5 : 0.0;
	if (Standing.IsEmpty() || Action.BridgeHeldFor >= 6.0)
	{
		EndBoardingAction(true);
		return;
	}
	// Where the boarders have got to: the compartment of whichever of them is nearest her bridge.
	int32 Front = -1;
	int32 FrontHops = 1000;
	for (const FVector& At : Ours)
	{
		const int32 Room = Kind.RoomOf(At);
		const int32 Hops = Room >= 0 && Bridge >= 0 ? Kind.Hops(Room, Bridge) : 1000;
		if (Hops < FrontHops)
		{
			Front = Room;
			FrontHops = Hops;
		}
	}
	if (Kind.Compartments.IsValidIndex(Front) && Front != Action.CalledRoom && Standing.Num() > 0)
	{
		Action.CalledRoom = Front;
		CrewCalls(Standing[0]->Name(), FString::Printf(TEXT("They're in the %s! Hold them!"), *Kind.Compartments[Front].Label.ToLower()), 1.5);
	}
	// Her people's nerve: too few left against too many, and those close to the boarders give up; the rest fall back on
	// her bridge for a last stand.
	const bool bHopeless = Standing.Num() <= FMath::Max(1, Action.DefendersStart / 3) && Ours.Num() >= Standing.Num();
	// Their way of holding her: the first doorway between the boarders and her bridge, from its far side; hunting them
	// while they are the more; and at the last, the bridge itself.
	const TArray<int32> Way = Front >= 0 && Bridge >= 0 ? Kind.PassesBetween(Front, Bridge) : TArray<int32>();
	const bool bHunt = Standing.Num() >= Ours.Num() + 2;
	int32 Slot = 0;
	for (ASpaceNpc* Guard : Standing)
	{
		const double Near = [&]() { double Best = 1.0e9; for (const FVector& At : Ours) { Best = FMath::Min(Best, FVector::Dist(At, Guard->ShipPoint())); } return Best; }();
		if (bHopeless && Near < 9.0 && FMath::FRand() < 0.25 + 0.1 * (Ours.Num() - Standing.Num()))
		{
			Guard->Surrender();
			CrewCalls(TEXT("Ship"), FString::Printf(TEXT("One of hers has given up: %s."), *Guard->Name()), 0.0);
			continue;
		}
		ASpaceNpc::FDuty Duty;
		if (bHunt && !bHopeless)
		{
			Duty.Kind = EDuty::Hunt;
			Duty.Words = TEXT("after the boarders");
		}
		else if (!bHopeless && Way.Num() > 0)
		{
			const FSpacePassSpec& Pass = Kind.Passes[Way[0]];
			const int32 Far = Pass.Room[0] == Front ? Pass.Room[1] : Pass.Room[0];
			FVector At, Face;
			if (Kind.HoldSpot(Way[0], Far, Slot++, At, Face))
			{
				Duty.Kind = EDuty::Hold;
				Duty.AtM = At;
				Duty.FaceM = Face;
				Duty.Words = TEXT("holding her");
			}
		}
		if (Duty.Kind == EDuty::Post && Kind.Compartments.IsValidIndex(Bridge))
		{
			// The last stand: in the bridge, round its door (or sheltered inside the bridge if no explicit bridge pass exists).
			int32 Door = -1;
			for (int32 Index = 0; Index < Kind.Passes.Num() && Door < 0; ++Index)
			{
				Door = Kind.Passes[Index].Room[0] == Bridge || Kind.Passes[Index].Room[1] == Bridge ? Index : Door;
			}
			FVector At, Face;
			if (Door >= 0 && Kind.HoldSpot(Door, Bridge, Slot++, At, Face))
			{
				Duty.Kind = EDuty::Hold;
				Duty.AtM = At;
				Duty.FaceM = Face;
				Duty.Words = TEXT("a last stand on her bridge");
			}
			else
			{
				const FVector ThreatFrom = Ours.Num() > 0 ? Ours[0] : FVector::ZeroVector;
				Duty.Kind = EDuty::Hold;
				Duty.AtM = Kind.ShelterSpot(Bridge, Slot++, ThreatFrom);
				Duty.FaceM = (ThreatFrom - Duty.AtM).GetSafeNormal2D(UE_SMALL_NUMBER, -FVector::ForwardVector);
				Duty.Words = TEXT("a last stand on her bridge");
			}
		}
		Guard->SetDuty(Duty);
	}
	// The captain's people: with her (or, those she has left behind hurt, patching themselves up where they are).
	for (const TWeakObjectPtr<ASpaceNpc>& Each : Action.Party)
	{
		ASpaceNpc* Hand = Each.Get();
		if (Hand && !Hand->IsOutOfIt() && Hand->Duty().Kind != EDuty::Follow)
		{
			ASpaceNpc::FDuty Duty;
			Duty.Kind = EDuty::Follow;
			Duty.Who = Walker;
			Duty.Words = TEXT("with you, aboard her");
			Hand->SetDuty(Duty);
		}
	}
}

void ASpaceGameMode::EndBoardingAction(const bool bTaken)
{
	if (!Action.bOn)
	{
		return;
	}
	ASpaceWarship* Prize = Action.Prize.Get();
	// Her people taken: those who gave up, and those down who can be patched, to the brig; the dead stay with her.
	int32 Captives = 0;
	for (const TWeakObjectPtr<ASpaceNpc>& Each : Action.Defenders)
	{
		ASpaceNpc* Guard = Each.Get();
		if (!Guard)
		{
			continue;
		}
		if (bTaken && (Guard->HasGivenUp() || Guard->IsDown() || !Guard->IsOutOfIt()) && !Guard->IsDead())
		{
			if (FSpacePerson* Who = Factions.Person(Guard->Person()))
			{
				Who->bPrisoner = true;
				Who->bKeep = true;
				Who->bAlive = true;
			}
			++Captives;
		}
		Guard->Destroy();
	}
	// Her own people back: those on their feet, and (with the prize taken) those down, patched up; the dead are lost.
	int32 Back = 0;
	TArray<FString> Lost;
	for (int32 Index = 0; Index < Action.PartyNames.Num(); ++Index)
	{
		const FString& Name = Action.PartyNames[Index];
		ASpaceNpc* Hand = Action.Party.IsValidIndex(Index) ? Action.Party[Index].Get() : nullptr;
		const bool bAlive = Hand && !Hand->IsDead() && (!Hand->IsDown() || bTaken || Hand->IsStable());
		if (bAlive)
		{
			Economy.SetAway(Name, false);
			const FString Rose = Economy.Season(Name, bTaken ? 6.0 : 3.0);
			if (!Rose.IsEmpty())
			{
				Announce(Rose);
			}
			++Back;
		}
		else
		{
			Lost.Add(Name);
			int32 LostPersonId = INDEX_NONE;
			if (FSpacePerson* Who = Factions.Named(Name))
			{
				LostPersonId = Who->Id;
				Who->bAlive = false;
				Who->bKeep = false;
			}
			SpaceCrewOps::ReleaseCrewClaimOnShip(Ship, SpaceCrewOps::MakeCrewClaimantId(Name, LostPersonId));
			Economy.Dismiss(Name);
		}
		if (Hand)
		{
			Hand->Destroy();
		}
	}
	// The prize as she was, out of hiding: taken, she is the captain's side's now.
	if (Prize)
	{
		Prize->SetActorHiddenInGame(false);
		Prize->SetActorEnableCollision(true);
		Prize->SetActorTickEnabled(true);
		Prize->bBoardedOnFoot = false;
		if (bTaken)
		{
			Prize->StruckTo(Action.Side, Action.Ours < ESpaceFaction::Count ? Action.Ours : ESpaceFaction::None, Back, Captives);
		}
	}
	// The captain back aboard her own ship, where she left it.
	if (Walker && Ship)
	{
		Walker->SetShip(Ship);
		if (Walker->IsDown())
		{
			Walker->Revive();
		}
		Walker->StandAt(Ship->FromShipM(Action.ReturnM + FVector(0.0, 0.0, 0.95)));
		Walker->bGroundFound = true;
		Walker->StandUpAboard(Ship->GetActorForwardVector());
	}
	if (BoardingShell)
	{
		SpaceCrewOps::ReleaseAllCrewClaimsOnShip(BoardingShell);
		BoardingShell->Destroy();
		BoardingShell = nullptr;
	}
	Economy.CrewMorale(bTaken ? 8.0 : -5.0);
	if (bTaken)
	{
		OwePrizeMoney(250 * FMath::Max(1, Economy.Crew().Num()), FString::Printf(TEXT("the %s taken"), *Action.PrizeName));
	}
	const FString Fallen = Lost.IsEmpty() ? FString(TEXT("none lost")) : FString::Printf(TEXT("lost: %s"), *FString::Join(Lost, TEXT(", ")));
	Announce(bTaken ? FString::Printf(TEXT("THE %s IS YOURS: %d OF HER PEOPLE TO THE BRIG, %d OF YOURS BACK, %s"), *Action.PrizeName.ToUpper(), Captives, Back, *Fallen.ToUpper())
		: FString::Printf(TEXT("THROWN BACK FROM THE %s: YOUR PEOPLE BRING YOU BACK ABOARD, %d OF THEM, %s"), *Action.PrizeName.ToUpper(), Back, *Fallen.ToUpper()));
	UE_LOG(LogTemp, Display, TEXT("[aboard] the boarding the captain led is over after %.0f s: %s, %d back, %d prisoners, %s"), Action.Clock, bTaken ? TEXT("taken") : TEXT("thrown back"), Back,
		Captives, *Fallen);
	Action = FBoardingActionState();
}
