// Every fight is one kind of event (FLEET_DESIGN.md): a small one too. Raiders on the player, a bounty's wing found where
// the board said, an ambush on a convoy she escorts, a patrol of her side's at it with someone near her: once a ship out
// for her (or for one of hers) is in it within thirty kilometres, the fight is set out as an engagement, the same as a
// battle of fleets. Nothing is put up afresh: the craft already flying are taken in as they are, each side's in groups of
// their own kind (a fleet of the world's, the wing wanted for a bounty, a faction's raiders, haulers), the player in
// command of her side (her ship, and her fighters with her). The enemy's go on with what they were about until their own
// leader thinks again. Then it is open as any engagement is: the side's fleets elsewhere in the system may be called and
// come by jump (a small fight draws fewer), any world fleet that comes within sixty kilometres jumps in, and whatever
// comes near later (more raiders, a patrol put up as it passes, a fighter off her deck) joins the side it is on. When it
// is over, what was taken in is let go to go about its business, the beaten running.

#include "SpaceGameMode.h"
#include "SpaceLog.h"

#include "Engine/World.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceBattle.h"
#include "SpaceFleet.h"
#include "SpaceNpcSchedule.h"
#include "SpaceShip.h"
#include "SpaceSmartObjectRegistry.h"
#include "SpaceWarship.h"

namespace SpaceSkirmishPart
{
	constexpr double InItCm = 3000000.0; // a ship out for the player's side this near is in a fight with her
	constexpr double NearCm = 4000000.0; // and the rest about it come into it too
}

bool ASpaceGameMode::IsConvoyCraft(const ASpaceRaider* Craft) const
{
	for (const TPair<int32, FEscortRun>& Each : Escorts)
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Hauler : Each.Value.Convoy)
		{
			if (Hauler.Get() == Craft)
			{
				return true;
			}
		}
	}
	return false;
}

bool ASpaceGameMode::InTheFight(const ASpaceRaider* Craft) const
{
	using namespace SpaceSkirmishPart;
	if (!Ship || !Craft || !Craft->IsAlive() || Craft->HasFled() || !Craft->IsHostile() || FVector::Dist(Craft->GetActorLocation(), Ship->GetActorLocation()) > InItCm)
	{
		return false;
	}
	// After her, or shot at by her; or after one of hers (her own fighters, a hauler she escorts, a ship of her side).
	if (Craft->After() == Ship || Craft->WasPlayers())
	{
		return true;
	}
	const ASpaceRaider* Other = Cast<ASpaceRaider>(Craft->After());
	return Other && (Other->Part() == ESpaceCraftRole::Escort || IsConvoyCraft(Other) || Other->StandsByPlayer());
}

void ASpaceGameMode::TickSkirmishes(const float DeltaSeconds)
{
	using namespace SpaceSkirmishPart;
	if (!Ship || !Battle || bNoSkirmish)
	{
		return;
	}
	SkirmishClock -= DeltaSeconds;
	if (SkirmishClock > 0.0)
	{
		return;
	}
	SkirmishClock = 0.5;
	// One on: whoever comes near joins it.
	if (FleetWar.IsValid() && !FleetWar->bOver)
	{
		TickJoiners();
		return;
	}
	if (!Ship->HasPilot() || Ship->IsLanded() || Ship->JumpState() != ASpaceShip::EJump::None || Ship->IsWrecked())
	{
		return;
	}
	if (Shakedown.bOpen)
	{
		return; // (raiders holding off on her quarter, waiting on her answer)
	}
	bool bFight = false;
	TArray<ASpaceRaider*> OnHer;
	for (ASpaceRaider* Each : Battle->Craft())
	{
		if (Each->Command.bActive)
		{
			continue;
		}
		// (Or a ship of her side's at it, near her, with one that is out for her too.)
		const ASpaceRaider* Foe = Cast<ASpaceRaider>(Each->After());
		if (InTheFight(Each))
		{
			bFight = true;
			OnHer.Add(Each);
		}
		else if (Each->StandsByPlayer() && Foe && !Foe->Command.bActive && Foe->IsAlive() && !Foe->HasFled() && Foe->IsHostile()
			&& FVector::Dist(Foe->GetActorLocation(), Ship->GetActorLocation()) < InItCm)
		{
			bFight = true;
		}
	}
	// Raiders after her goods may hail her first (or think better of it).
	if (bFight && !FleetWar.IsValid() && OfferShakedown(OnHer))
	{
		return;
	}
	if (!bFight)
	{
		// None with her: two others at it near her, perhaps.
		ASpaceRaider* A = nullptr;
		ASpaceRaider* B = nullptr;
		if (!FleetWar.IsValid() && FindNearbyFight(A, B))
		{
			StartObservedFight(A, B);
		}
		return;
	}
	// (One over and still lingering is done with: this is another.)
	if (FleetWar.IsValid())
	{
		EndEngagement();
	}
	StartSkirmish();
}

bool ASpaceGameMode::FindNearbyFight(ASpaceRaider*& OutA, ASpaceRaider*& OutB) const
{
	using namespace SpaceSkirmishPart;
	const FVector Here = Ship->GetActorLocation();
	for (ASpaceRaider* Each : Battle->Craft())
	{
		if (Each->Command.bActive || !Each->IsAlive() || Each->HasFled() || Each->Part() == ESpaceCraftRole::Hauler || Each->Part() == ESpaceCraftRole::Escort
			|| FVector::Dist(Each->GetActorLocation(), Here) > InItCm)
		{
			continue;
		}
		const ASpaceRaider* After = Cast<ASpaceRaider>(Each->After());
		ASpaceRaider* Foe = nullptr;
		for (ASpaceRaider* Other : Battle->Craft())
		{
			Foe = Other == After ? Other : Foe;
		}
		if (!Foe || Foe->Command.bActive || !Foe->IsAlive() || Foe->HasFled() || Foe->Faction() == Each->Faction() || Foe->Part() == ESpaceCraftRole::Escort
			|| FVector::Dist(Foe->GetActorLocation(), Here) > InItCm || IsConvoyCraft(Foe) || Foe->StandsByPlayer() || Each->StandsByPlayer())
		{
			continue;
		}
		OutA = Each;
		OutB = Foe;
		return true;
	}
	return false;
}

int32 ASpaceGameMode::SideOfCraft(const ASpaceRaider* Craft) const
{
	if (!Craft || !FleetWar.IsValid() || FleetWar->Sides.Num() < 2)
	{
		return -1;
	}
	for (int32 Side = 0; Side < 2; ++Side)
	{
		if (FleetWar->Sides[Side].Faction == Craft->Faction())
		{
			return Side;
		}
	}
	return BattleSideOf(Craft->Faction());
}

void ASpaceGameMode::StartObservedFight(ASpaceRaider* A, ASpaceRaider* B)
{
	using namespace SpaceSkirmishPart;
	const FVector Middle = (A->GetActorLocation() + B->GetActorLocation()) * 0.5;
	const APlanetActor* Body = BodyAt(Middle);
	const FVector Up = Body ? Body->UpAt(Middle) : PlanetUnreal::Direction(planet::normalized(PlanetUnreal::ToPlanetPosition(Middle)));
	FSpaceFleetBattle& War = StartFleetBattle(Middle, Up);
	WorldBattleFleets.Reset();
	WorldInbound.Reset();
	WorldBattlePlace = -1;
	WorldBattleSettled = false;
	EngagementOverAt = 0.0;
	const auto Named = [](const ESpaceFaction Of) { return Of < ESpaceFaction::Count ? FString(FSpaceFactions::Info(Of).Short) : FString(TEXT("Raiders")); };
	War.AddSide(A->Faction(), Named(A->Faction()), false);
	War.AddSide(B->Faction(), Named(B->Faction()), false);
	// Everything about it taken in, on the side its colours put it (anything with no part in it left be).
	int32 Count = 0;
	for (ASpaceRaider* Each : Battle->Craft())
	{
		if (Each->Command.bActive || Each->HasFled() || !Each->IsAlive() || Each->Part() == ESpaceCraftRole::Escort || FVector::Dist(Each->GetActorLocation(), Middle) > NearCm)
		{
			continue;
		}
		const int32 Side = SideOfCraft(Each);
		if (Side >= 0)
		{
			AdoptCraft(Side, Each, -1);
			++Count;
		}
	}
	// Haulers set on by raiders call for help on the open channel.
	MaydaySide = -1;
	MaydayCraft.Reset();
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const int32 Other = Side == 0 ? 1 : 0;
		if (War.Sides[Other].Faction != ESpaceFaction::Kites)
		{
			continue;
		}
		for (const FFleetGroup& Group : War.Groups)
		{
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Group.Side == Side ? Group.Members : TArray<TWeakObjectPtr<ASpaceRaider>>())
			{
				// (Not one she has held up herself: they will not call on her.)
				if (Craft.IsValid() && Craft->Part() == ESpaceCraftRole::Hauler && !HailedAt.Contains(Craft))
				{
					MaydaySide = Side;
					MaydayCraft.Add(Craft);
				}
			}
		}
	}
	if (MaydaySide >= 0)
	{
		// (Named for the most of them: whose they are, not whose side they fight on.)
		TMap<ESpaceFaction, int32> Haulers;
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : MaydayCraft)
		{
			++Haulers.FindOrAdd(Craft->Faction());
		}
		Haulers.ValueSort([](const int32 A, const int32 B) { return A > B; });
		MaydayFaction = Haulers.begin()->Key;
		const FString Whose = MaydayFaction < ESpaceFaction::Count ? FString(FSpaceFactions::Info(MaydayFaction).Short) : FString(TEXT("Independent"));
		SpaceLog::Alarm(*this, FString::Printf(TEXT("MAYDAY: %s HAULERS UNDER ATTACK BY RAIDERS CALL FOR HELP"), *Whose.ToUpper()));
		UE_LOG(LogTemp, Display, TEXT("[skirmish] %d %s haulers set on by raiders call for help (on the %s' side)"), MaydayCraft.Num(), *Whose, *War.Sides[MaydaySide].Name);
	}
	// Word gets out to both sides' fleets in the system.
	CallReinforcements(false, 1, 0.4);
	Announce(FString::Printf(TEXT("A FIGHT %.0f KM OFF: THE %s AGAINST THE %s, %d SHIPS. FIRE ON EITHER TO TAKE A SIDE"), FVector::Dist(Middle, Ship->GetActorLocation()) / 100000.0,
		*War.Sides[0].Name.ToUpper(), *War.Sides[1].Name.ToUpper(), Count));
	UE_LOG(LogTemp, Display, TEXT("[skirmish] a fight the player watches: %s against %s, %d craft"), *War.Sides[0].Name, *War.Sides[1].Name, Count);
}

void ASpaceGameMode::TakeSide(const int32 Side)
{
	if (!FleetWar.IsValid() || FleetWar->PlayerSide >= 0 || !FleetWar->Sides.IsValidIndex(Side) || !Ship)
	{
		return;
	}
	FSpaceFleetBattle& War = *FleetWar;
	const int32 Other = Side == 0 ? 1 : 0;
	FVector Toward = War.CentreOf(Other) - Ship->GetActorLocation();
	Toward = (Toward - War.Up * FVector::DotProduct(Toward, War.Up)).GetSafeNormal(UE_SMALL_NUMBER, Ship->GetActorForwardVector());
	// A volunteer, not one of theirs: her own ship a group of its own, under their fleet captain; a captain with a
	// crewed ship and some rank, else a pilot.
	const EFleetPost Post = Factions.Rank() >= 3 && Ship->Class().Size >= 2 ? EFleetPost::ShipCaptain : EFleetPost::Pilot;
	const int32 Mine = War.AddTaskGroup(Side, TEXT("Your ship"), {}, Ship->GetActorLocation(), Toward);
	War.Sides[Side].bPlayers = true;
	War.SetPlayer(Side, Post, Mine);
	if (Battle)
	{
		Battle->PlayerTeam = Side;
		for (ASpaceRaider* Each : Battle->Escorts())
		{
			War.PlayersWing(Each);
		}
	}
	Announce(FString::Printf(TEXT("YOU HAVE TAKEN THE %s' PART AGAINST THE %s"), *War.Sides[Side].Name.ToUpper(), *War.Sides[Other].Name.ToUpper()));
	UE_LOG(LogTemp, Display, TEXT("[skirmish] the player takes the %s' side"), *War.Sides[Side].Name);
}

void ASpaceGameMode::StartSkirmish()
{
	using namespace SpaceSkirmishPart;
	const FVector Here = Ship->GetActorLocation();
	TArray<ASpaceRaider*> Ours;
	TArray<ASpaceRaider*> Theirs;
	for (ASpaceRaider* Each : Battle->Craft())
	{
		if (Each->Command.bActive || Each->HasFled() || FVector::Dist(Each->GetActorLocation(), Here) > NearCm)
		{
			continue;
		}
		if (Each->Part() == ESpaceCraftRole::Escort || IsConvoyCraft(Each) || Each->StandsByPlayer())
		{
			Ours.Add(Each);
		}
		else if (Each->IsHostile())
		{
			Theirs.Add(Each);
		}
	}
	if (Theirs.IsEmpty())
	{
		return;
	}
	// The enemy's colours: what most of them fly under.
	TMap<ESpaceFaction, int32> Colours;
	FVector TheirAt = FVector::ZeroVector;
	for (const ASpaceRaider* Each : Theirs)
	{
		++Colours.FindOrAdd(Each->Faction());
		TheirAt += Each->GetActorLocation() / Theirs.Num();
	}
	ESpaceFaction Enemy = Theirs[0]->Faction();
	int32 Most = 0;
	for (const TPair<ESpaceFaction, int32>& Each : Colours)
	{
		if (Each.Value > Most)
		{
			Most = Each.Value;
			Enemy = Each.Key;
		}
	}
	const APlanetActor* Body = BodyAt(Here);
	const FVector Up = Body ? Body->UpAt(Here) : PlanetUnreal::Direction(planet::normalized(PlanetUnreal::ToPlanetPosition(Here)));
	FVector Toward = (TheirAt - Here) - Up * FVector::DotProduct(TheirAt - Here, Up);
	Toward = Toward.GetSafeNormal(UE_SMALL_NUMBER, Ship->GetActorForwardVector());
	FSpaceFleetBattle& War = StartFleetBattle((Here + TheirAt) * 0.5, Up);
	WorldBattleFleets.Reset();
	WorldInbound.Reset();
	WorldBattlePlace = -1;
	WorldBattleSettled = false;
	EngagementOverAt = 0.0;
	const ESpaceFaction Me = Factions.Member();
	const int32 Side0 = War.AddSide(Me < ESpaceFaction::Count ? Me : ESpaceFaction::None, Me < ESpaceFaction::Count ? FString(FSpaceFactions::Info(Me).Short) : FString(TEXT("You")), true);
	const int32 Side1 = War.AddSide(Enemy, Enemy < ESpaceFaction::Count ? FString(FSpaceFactions::Info(Enemy).Short) : FString(TEXT("Raiders")), false);
	// The player's own ship, with her fighters: she has the command of her side.
	const int32 Mine = War.AddTaskGroup(Side0, TEXT("Your ship"), {}, Here, Toward);
	War.SetPlayer(Side0, EFleetPost::FleetCaptain, Mine);
	for (ASpaceRaider* Each : Ours)
	{
		if (Each->Part() == ESpaceCraftRole::Escort)
		{
			War.PlayersWing(Each);
		}
		else
		{
			AdoptCraft(Side0, Each, -1);
		}
	}
	for (ASpaceRaider* Each : Theirs)
	{
		AdoptCraft(Side1, Each, Mine);
	}
	// Word gets out: the system's fleets of either side may come (a small fight draws fewer, and less surely).
	CallReinforcements(false, 1, 0.5);
	Announce(FString::Printf(TEXT("ENGAGED: %s, %d OF THEM. YOU COMMAND YOUR SIDE (U)"), *War.Sides[Side1].Name.ToUpper(), Theirs.Num()));
	UE_LOG(LogTemp, Display, TEXT("[skirmish] an engagement: %d of the %s against the player (and %d with her); %d groups"), Theirs.Num(), *War.Sides[Side1].Name, Ours.Num(),
		War.Groups.Num());
}

void ASpaceGameMode::AdoptCraft(const int32 Side, ASpaceRaider* Craft, const int32 TargetGroup, const bool bJoining)
{
	if (!FleetWar.IsValid() || !Craft)
	{
		return;
	}
	FSpaceFleetBattle& War = *FleetWar;
	// Its group: the world's fleet it is of, else the bounty it is wanted for, else its colours (and haulers apart).
	const ESpaceFaction Whose = Craft->Faction();
	const FString Short = Whose < ESpaceFaction::Count ? FString(FSpaceFactions::Info(Whose).Short) : FString(TEXT("Free"));
	FString Key;
	FString Name;
	if (Craft->FleetId > 0)
	{
		Key = FString::Printf(TEXT("fleet %d"), Craft->FleetId);
		const FSpaceFleet* Of = Sim.Fleet(Craft->FleetId);
		Name = Of ? Of->Name : Craft->Callsign;
	}
	else if (Craft->Job() > 0)
	{
		Key = FString::Printf(TEXT("bounty %d"), Craft->Job());
		Name = FString::Printf(TEXT("%s (wanted)"), Whose == ESpaceFaction::Kites ? TEXT("Red Kite raiders") : *FString::Printf(TEXT("%s raiders"), *Short));
	}
	else if (Craft->Part() == ESpaceCraftRole::Hauler)
	{
		Key = FString::Printf(TEXT("haulers %d"), static_cast<int32>(Whose));
		Name = FString::Printf(TEXT("%s haulers"), *Short);
	}
	else
	{
		Key = FString::Printf(TEXT("colours %d"), static_cast<int32>(Whose));
		Name = Whose == ESpaceFaction::Kites ? FString(TEXT("Red Kite raiders")) : FString::Printf(TEXT("%s patrol"), *Short);
	}
	Key = FString::Printf(TEXT("%d %s"), Side, *Key);
	if (const int32 Found = War.GroupByKey(Key); Found >= 0)
	{
		War.Join(Found, Craft);
		return;
	}
	const int32 Made = War.AdoptGroup(Side, Name, Key, TArray<ASpaceRaider*>{Craft}, TargetGroup);
	FFleetGroup* Group = War.Group(Made);
	if (!Group)
	{
		return;
	}
	// Another of the player's side: it fights as its leader sees fit until she orders it.
	Group->bDelegated = Side == War.PlayerSide;
	// One of the world's fleets as it was put up: what it loses goes to the world as kills do, a ship each (see TickFight).
	if (Craft->FleetId > 0 && FleetCraft.Contains(Craft->FleetId))
	{
		Group->WorldFleet = Craft->FleetId;
		Group->CraftWeight = 0.0;
		WorldBattleFleets.AddUnique(Craft->FleetId);
	}
	// (Come later, into a fight already on: the player is told.)
	if (bJoining)
	{
		Announce(FString::Printf(TEXT("%s: %s"), *Name.ToUpper(), War.PlayerSide < 0 ? *FString::Printf(TEXT("INTO THE FIGHT WITH THE %s"), *War.Sides[Side].Name.ToUpper())
			: Side == War.PlayerSide ? TEXT("WITH YOU IN THE FIGHT") : TEXT("IN THE FIGHT AGAINST YOU")));
	}
}

void ASpaceGameMode::TickJoiners()
{
	using namespace SpaceSkirmishPart;
	if (!FleetWar.IsValid() || FleetWar->bOver || !Ship || !Battle)
	{
		return;
	}
	if (FleetWar->PlayerSide < 0)
	{
		// A fight she is watching: shooting at one side puts her on the other; anything coming near joins by its colours.
		FSpaceFleetBattle& Watched = *FleetWar;
		for (const FFleetGroup& Each : Watched.Groups)
		{
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
			{
				// (Or one side comes for her: she is on the other, like it or not.)
				if (Craft.IsValid() && (Craft->WasPlayers() || (Craft->After() == Ship && Craft->IsHostile())))
				{
					TakeSide(Each.Side == 0 ? 1 : 0);
					return;
				}
			}
		}
		const FVector Middle = Watched.Centre();
		for (ASpaceRaider* Each : Battle->Craft())
		{
			if (Each->Command.bActive || Each->HasFled() || !Each->IsAlive() || Watched.InBattle(Each) || Each->Part() == ESpaceCraftRole::Escort
				|| FVector::Dist(Each->GetActorLocation(), Middle) > NearCm)
			{
				continue;
			}
			const int32 Side = SideOfCraft(Each);
			if (Side >= 0)
			{
				AdoptCraft(Side, Each, -1, true);
			}
		}
		return;
	}
	FSpaceFleetBattle& War = *FleetWar;
	const FVector Middle = War.Centre();
	const int32 Foe = War.PlayerSide == 0 ? 1 : 0;
	for (ASpaceRaider* Each : Battle->Craft())
	{
		if (Each->Command.bActive || Each->HasFled() || War.InBattle(Each)
			|| FMath::Min(FVector::Dist(Each->GetActorLocation(), Ship->GetActorLocation()), FVector::Dist(Each->GetActorLocation(), Middle)) > NearCm)
		{
			continue;
		}
		if (Each->Part() == ESpaceCraftRole::Escort)
		{
			War.PlayersWing(Each);
		}
		else if (IsConvoyCraft(Each) || Each->StandsByPlayer())
		{
			AdoptCraft(War.PlayerSide, Each, -1, true);
		}
		else if (Each->IsHostile())
		{
			AdoptCraft(Foe, Each, War.PlayerGroup, true);
		}
	}
}

void ASpaceGameMode::EndEngagement()
{
	EngagementOverAt = 0.0;
	if (!FleetWar.IsValid())
	{
		return;
	}
	FSpaceFleetBattle& War = *FleetWar;
	if (Ship)
	{
		Ship->bTacticalMap = false;
	}
	TickCommandView(0.f);
	if (Battle)
	{
		Battle->PlayerTeam = -1;
	}
	// The field is left. What the engagement put there goes on its way, out of sight; what it took in as it was flying is
	// let go to go about its business again (the beaten running); the player's own fighters stay with her.
	const int32 Beaten = War.Winner == 0 ? 1 : War.Winner == 1 ? 0 : -1;
	for (const FFleetGroup& Each : War.Groups)
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			ASpaceRaider* It = Craft.Get();
			if (!It)
			{
				continue;
			}
			if (!Each.bAdopted && It->Part() != ESpaceCraftRole::Escort)
			{
				It->Destroy();
				continue;
			}
			It->Command = ASpaceRaider::FCommand();
			if (It->Part() == ESpaceCraftRole::Escort)
			{
				continue; // (the player's own stay with her, on the wing's own orders again)
			}
			if (Each.Side == Beaten && Each.Side != War.PlayerSide && It->IsAlive() && It->Part() == ESpaceCraftRole::Fighter)
			{
				It->BreakOff();
			}
		}
	}
	FleetWar.Reset();
}

// =================================================================================================
// Phase B VS3 — Coordinated On-Foot Tactical Combat Squad AI (SpaceSquadTacticsDetail)
// Pure zero-UWorld helpers shared via Seam linkage between SpaceNpcMind.cpp & SpaceTacticalCoverTest.cpp.
// =================================================================================================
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
		int32 FlankSideSign = 1; // +1 starboard of threat forward, -1 port of threat forward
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

	const TCHAR* SquadRoleName(const ESquadCombatRole InRole)
	{
		switch (InRole)
		{
		case ESquadCombatRole::Suppressor:
			return TEXT("Suppressor");
		case ESquadCombatRole::Flanker:
			return TEXT("Flanker");
		case ESquadCombatRole::Pointman:
		default:
			return TEXT("Pointman");
		}
	}

	double ComputeFlankAngleOffThreatForwardDeg(
		const FVector& CandidatePosWorldCm,
		const FVector& ThreatWorldCm,
		const FVector& ThreatForwardWorld,
		const FVector& PlanetUpWorld)
	{
		const FVector SafeUp = PlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		const FVector FlatThreatFwd = (ThreatForwardWorld - SafeUp * FVector::DotProduct(ThreatForwardWorld, SafeUp))
			.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		const FVector Delta = CandidatePosWorldCm - ThreatWorldCm;
		const FVector FlatFromThreat = (Delta - SafeUp * FVector::DotProduct(Delta, SafeUp)).GetSafeNormal();
		if (FlatFromThreat.IsNearlyZero())
		{
			return 0.0;
		}
		const double DotVal = FMath::Clamp(FVector::DotProduct(FlatThreatFwd, FlatFromThreat), -1.0, 1.0);
		return FMath::RadiansToDegrees(FMath::Acos(DotVal));
	}

	FVector ComputeFlankAnchorWorldCm(
		const FVector& ThreatWorldCm,
		const FVector& ThreatForwardWorld,
		const FVector& FighterWorldCm,
		const FVector& PlanetUpWorld,
		const int32 FlankSideSign,
		const double TargetAngleDeg,
		const double DesiredRadiusCm)
	{
		const FVector SafeUp = PlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		const FVector FallbackFwd = (FighterWorldCm - ThreatWorldCm - SafeUp * FVector::DotProduct(FighterWorldCm - ThreatWorldCm, SafeUp))
			.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		const FVector FlatThreatFwd = (ThreatForwardWorld - SafeUp * FVector::DotProduct(ThreatForwardWorld, SafeUp))
			.GetSafeNormal(UE_SMALL_NUMBER, FallbackFwd);
		const FVector FlatThreatRight = FVector::CrossProduct(SafeUp, FlatThreatFwd).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);

		const double ClampedAngleRad = FMath::DegreesToRadians(FMath::Clamp(TargetAngleDeg, FlankMinAngleDeg, FlankMaxAngleDeg));
		const double Side = (FlankSideSign >= 0) ? 1.0 : -1.0;
		const FVector FlankRay = (FlatThreatFwd * FMath::Cos(ClampedAngleRad)
			+ FlatThreatRight * (Side * FMath::Sin(ClampedAngleRad))).GetSafeNormal();
		const double RadiusCm = FMath::Clamp(DesiredRadiusCm, 550.0, 1800.0);
		return ThreatWorldCm + FlankRay * RadiusCm;
	}

	void AssignSquadRoles(
		const TArray<FSquadFighterDesc>& Allies,
		const FVector& ThreatPosCm,
		const FVector& ThreatForwardWorld,
		const FVector& PlanetUpWorld,
		TArray<FSquadRoleAssignment>& OutAssignments)
	{
		OutAssignments.Reset();
		const int32 Count = Allies.Num();
		if (Count <= 0)
		{
			return;
		}

		OutAssignments.SetNum(Count);
		for (int32 Idx = 0; Idx < Count; ++Idx)
		{
			OutAssignments[Idx].FighterId = Allies[Idx].FighterId;
			OutAssignments[Idx].Role = ESquadCombatRole::Pointman;
			OutAssignments[Idx].FlankSideSign = 1;
		}

		const FVector SafeUp = PlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		const FVector FlatThreatFwd = (ThreatForwardWorld - SafeUp * FVector::DotProduct(ThreatForwardWorld, SafeUp))
			.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		const FVector FlatThreatRight = FVector::CrossProduct(SafeUp, FlatThreatFwd).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);

		auto EffectiveDistCm = [&Allies, &ThreatPosCm](const int32 Index) -> double
		{
			return (Allies[Index].DistToThreatCm > 0.0)
				? Allies[Index].DistToThreatCm
				: FVector::Dist(Allies[Index].PositionCm, ThreatPosCm);
		};

		auto NaturalFlankSide = [&Allies, &ThreatPosCm, &FlatThreatRight](const int32 Index, const int32 FallbackSign) -> int32
		{
			const double Lateral = FVector::DotProduct(Allies[Index].PositionCm - ThreatPosCm, FlatThreatRight);
			if (FMath::Abs(Lateral) > 40.0)
			{
				return (Lateral >= 0.0) ? 1 : -1;
			}
			return FallbackSign;
		};

		if (Count == 1)
		{
			OutAssignments[0].Role = ESquadCombatRole::Pointman;
			OutAssignments[0].FlankSideSign = NaturalFlankSide(0, 1);
			return;
		}

		TArray<int32> SortedIndices;
		SortedIndices.Reserve(Count);
		for (int32 Idx = 0; Idx < Count; ++Idx)
		{
			SortedIndices.Add(Idx);
		}
		SortedIndices.Sort([&Allies, &EffectiveDistCm](const int32 LeftIdx, const int32 RightIdx)
		{
			const double LeftDist = EffectiveDistCm(LeftIdx);
			const double RightDist = EffectiveDistCm(RightIdx);
			if (!FMath::IsNearlyEqual(LeftDist, RightDist, 1.0))
			{
				return LeftDist < RightDist;
			}
			return Allies[LeftIdx].FighterId < Allies[RightIdx].FighterId;
		});

		if (Count == 2)
		{
			// 2-fighter fireteam: one Suppressor pins the threat while the second Flanker bounds to a flanking arc.
			int32 SuppressorSlot = 0;
			int32 FlankerSlot = 1;
			if (Allies[SortedIndices[1]].bHasLongGun && !Allies[SortedIndices[0]].bHasLongGun)
			{
				SuppressorSlot = 1;
				FlankerSlot = 0;
			}
			const int32 SuppOrigIdx = SortedIndices[SuppressorSlot];
			const int32 FlankOrigIdx = SortedIndices[FlankerSlot];
			OutAssignments[SuppOrigIdx].Role = ESquadCombatRole::Suppressor;
			OutAssignments[SuppOrigIdx].FlankSideSign = NaturalFlankSide(SuppOrigIdx, -1);
			OutAssignments[FlankOrigIdx].Role = ESquadCombatRole::Flanker;
			OutAssignments[FlankOrigIdx].FlankSideSign = NaturalFlankSide(FlankOrigIdx, 1);
			return;
		}

		// 3+ fighter squad: deterministic Pointman (closest) + primary Suppressor (long-gun anchor) + Flankers (pincer sides).
		const int32 PointmanOrigIdx = SortedIndices[0];
		OutAssignments[PointmanOrigIdx].Role = ESquadCombatRole::Pointman;
		OutAssignments[PointmanOrigIdx].FlankSideSign = NaturalFlankSide(PointmanOrigIdx, 1);

		int32 PrimarySuppressorSortedPos = 1;
		for (int32 SortedPos = 1; SortedPos < Count; ++SortedPos)
		{
			if (Allies[SortedIndices[SortedPos]].bHasLongGun)
			{
				PrimarySuppressorSortedPos = SortedPos;
				break;
			}
		}
		const int32 SuppOrigIdx = SortedIndices[PrimarySuppressorSortedPos];
		OutAssignments[SuppOrigIdx].Role = ESquadCombatRole::Suppressor;
		OutAssignments[SuppOrigIdx].FlankSideSign = NaturalFlankSide(SuppOrigIdx, -1);

		int32 FlankerAssignedCount = 0;
		int32 FirstFlankSide = 1;
		int32 ExtraPoolIndex = 0;
		for (int32 SortedPos = 1; SortedPos < Count; ++SortedPos)
		{
			if (SortedPos == PrimarySuppressorSortedPos)
			{
				continue;
			}
			const int32 OrigIdx = SortedIndices[SortedPos];
			if (FlankerAssignedCount == 0)
			{
				FirstFlankSide = NaturalFlankSide(OrigIdx, 1);
				OutAssignments[OrigIdx].Role = ESquadCombatRole::Flanker;
				OutAssignments[OrigIdx].FlankSideSign = FirstFlankSide;
				++FlankerAssignedCount;
			}
			else if (FlankerAssignedCount == 1)
			{
				OutAssignments[OrigIdx].Role = ESquadCombatRole::Flanker;
				OutAssignments[OrigIdx].FlankSideSign = -FirstFlankSide;
				++FlankerAssignedCount;
			}
			else
			{
				const bool bAssignExtraSuppressor = ((ExtraPoolIndex % 2) == 0);
				OutAssignments[OrigIdx].Role = bAssignExtraSuppressor ? ESquadCombatRole::Suppressor : ESquadCombatRole::Flanker;
				OutAssignments[OrigIdx].FlankSideSign = ((ExtraPoolIndex % 2) == 0) ? FirstFlankSide : -FirstFlankSide;
				++ExtraPoolIndex;
			}
		}
	}

	bool IsCoverCompromisedByThreat(
		const FVector& CoverStandWorldCm,
		const FVector& CoverProtectionDirWorld,
		const FVector& ThreatWorldCm,
		const FVector& PlanetUpWorld,
		double& OutProtectionDot)
	{
		const FVector SafeUp = PlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		const FVector FlatCoverDir = (CoverProtectionDirWorld - SafeUp * FVector::DotProduct(CoverProtectionDirWorld, SafeUp)).GetSafeNormal();
		const FVector ToThreat = ThreatWorldCm - CoverStandWorldCm;
		const FVector FlatToThreat = (ToThreat - SafeUp * FVector::DotProduct(ToThreat, SafeUp)).GetSafeNormal();
		if (FlatCoverDir.IsNearlyZero() || FlatToThreat.IsNearlyZero())
		{
			OutProtectionDot = 1.0;
			return false;
		}
		OutProtectionDot = FVector::DotProduct(FlatCoverDir, FlatToThreat);
		return OutProtectionDot < FlankedCoverCompromiseDot;
	}

	bool ShouldReleaseAndReclaimCover(
		const FVector& CoverStandWorldCm,
		const FVector& CoverProtectionDirWorld,
		const FVector& ThreatWorldCm,
		const FVector& PlanetUpWorld,
		const double SecondsSinceLastCoverClaim,
		double& OutProtectionDot)
	{
		const bool bCompromised = IsCoverCompromisedByThreat(
			CoverStandWorldCm,
			CoverProtectionDirWorld,
			ThreatWorldCm,
			PlanetUpWorld,
			OutProtectionDot);
		return bCompromised && (SecondsSinceLastCoverClaim >= CoverReclaimHysteresisSec);
	}

	bool ClaimRoleAwareTacticalCover(
		FSpaceSmartObjectRegistry& Registry,
		const ESquadCombatRole Role,
		const int32 FlankSideSign,
		const FVector& FighterWorldCm,
		const FVector& ThreatWorldCm,
		const FVector& ThreatForwardWorld,
		const FVector& PlanetUpWorld,
		const float MaxRadiusM,
		const int32 ClaimantId,
		FSpaceSmartObjectClaim& OutClaim,
		FVector& OutPeekWorldCm,
		uint8& OutPeekMode)
	{
		OutClaim = FSpaceSmartObjectClaim();
		OutPeekWorldCm = FVector::ZeroVector;
		OutPeekMode = 0u;

		if (MaxRadiusM <= 0.0f || ClaimantId == INDEX_NONE)
		{
			return false;
		}

		const FVector SafeUp = PlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		const double MaxReachCm = static_cast<double>(MaxRadiusM) * 100.0;

		if (Role == ESquadCombatRole::Suppressor)
		{
			// Suppressor prioritizes standing/high cover to lay sustained pinning fire, falling back cleanly to any cover.
			if (Registry.ClaimBestTacticalCover(
				FighterWorldCm,
				ThreatWorldCm,
				MaxRadiusM,
				ClaimantId,
				OutClaim,
				OutPeekWorldCm,
				OutPeekMode,
				/*bForPlayer=*/false,
				ESpaceSmartSlotKind::CombatCoverHigh))
			{
				return true;
			}
			return Registry.ClaimBestTacticalCover(
				FighterWorldCm,
				ThreatWorldCm,
				MaxRadiusM,
				ClaimantId,
				OutClaim,
				OutPeekWorldCm,
				OutPeekMode,
				/*bForPlayer=*/false,
				ESpaceSmartSlotKind::CoverAny);
		}

		if (Role == ESquadCombatRole::Flanker)
		{
			const double FighterThreatDistCm = FVector::Dist(FighterWorldCm, ThreatWorldCm);
			const double DesiredFlankRadiusCm = FMath::Clamp(FighterThreatDistCm * 0.85, 700.0, 1450.0);
			const float FlankSearchRadiusM = FMath::Clamp(MaxRadiusM * 0.72f, 6.0f, 14.0f);
			const int32 SidesToTry[2] = { (FlankSideSign >= 0) ? 1 : -1, (FlankSideSign >= 0) ? -1 : 1 };
			const uint32 MasksToTry[2] = { ESpaceSmartSlotKind::CombatCoverLow, ESpaceSmartSlotKind::CoverAny };

			for (int32 MaskPass = 0; MaskPass < 2; ++MaskPass)
			{
				for (int32 SidePass = 0; SidePass < 2; ++SidePass)
				{
					const FVector FlankAnchorCm = ComputeFlankAnchorWorldCm(
						ThreatWorldCm,
						ThreatForwardWorld,
						FighterWorldCm,
						SafeUp,
						SidesToTry[SidePass],
						60.0,
						DesiredFlankRadiusCm);

					FSpaceSmartObjectClaim CandidateClaim;
					FVector CandidatePeekCm = FVector::ZeroVector;
					uint8 CandidatePeekMode = 0u;
					if (!Registry.ClaimBestTacticalCover(
						FlankAnchorCm,
						ThreatWorldCm,
						FlankSearchRadiusM,
						ClaimantId,
						CandidateClaim,
						CandidatePeekCm,
						CandidatePeekMode,
						/*bForPlayer=*/false,
						MasksToTry[MaskPass]))
					{
						continue;
					}

					const double ReachFromFighterCm = FVector::Dist(FighterWorldCm, CandidateClaim.EntryStandWorldCm);
					const double FlankAngleDeg = ComputeFlankAngleOffThreatForwardDeg(
						CandidateClaim.EntryStandWorldCm,
						ThreatWorldCm,
						ThreatForwardWorld,
						SafeUp);

					if (ReachFromFighterCm <= MaxReachCm
						&& FlankAngleDeg >= FlankMinAngleDeg
						&& FlankAngleDeg <= FlankMaxAngleDeg)
					{
						OutClaim = CandidateClaim;
						OutPeekWorldCm = CandidatePeekCm;
						OutPeekMode = CandidatePeekMode;
						return true;
					}

					// Outside desired flank arc or beyond fighter search radius: release cleanly with zero leaked claims!
					Registry.ReleaseClaim(CandidateClaim.ClaimHandle, ClaimantId);
				}
			}

			// Fallback if no flanking cover exists within 35..85 deg: claim best available low/any cover from fighter position.
			if (Registry.ClaimBestTacticalCover(
				FighterWorldCm,
				ThreatWorldCm,
				MaxRadiusM,
				ClaimantId,
				OutClaim,
				OutPeekWorldCm,
				OutPeekMode,
				/*bForPlayer=*/false,
				ESpaceSmartSlotKind::CombatCoverLow))
			{
				return true;
			}
			return Registry.ClaimBestTacticalCover(
				FighterWorldCm,
				ThreatWorldCm,
				MaxRadiusM,
				ClaimantId,
				OutClaim,
				OutPeekWorldCm,
				OutPeekMode,
				/*bForPlayer=*/false,
				ESpaceSmartSlotKind::CoverAny);
		}

		// Pointman: presses slightly forward into lead cover without overlapping the Suppressor's backline prop.
		const FVector ToThreat = ThreatWorldCm - FighterWorldCm;
		const FVector FlatToThreat = (ToThreat - SafeUp * FVector::DotProduct(ToThreat, SafeUp)).GetSafeNormal();
		const double FlatDistCm = (ToThreat - SafeUp * FVector::DotProduct(ToThreat, SafeUp)).Size();
		const double ForwardBiasCm = FMath::Clamp(FlatDistCm - 650.0, 0.0, 420.0);
		const FVector AdvanceOriginCm = FighterWorldCm + FlatToThreat * ForwardBiasCm;

		FSpaceSmartObjectClaim AdvanceClaim;
		FVector AdvancePeekCm = FVector::ZeroVector;
		uint8 AdvancePeekMode = 0u;
		if (Registry.ClaimBestTacticalCover(
			AdvanceOriginCm,
			ThreatWorldCm,
			MaxRadiusM,
			ClaimantId,
			AdvanceClaim,
			AdvancePeekCm,
			AdvancePeekMode,
			/*bForPlayer=*/false,
			ESpaceSmartSlotKind::CoverAny))
		{
			if (FVector::Dist(FighterWorldCm, AdvanceClaim.EntryStandWorldCm) <= MaxReachCm)
			{
				OutClaim = AdvanceClaim;
				OutPeekWorldCm = AdvancePeekCm;
				OutPeekMode = AdvancePeekMode;
				return true;
			}
			Registry.ReleaseClaim(AdvanceClaim.ClaimHandle, ClaimantId);
		}

		return Registry.ClaimBestTacticalCover(
			FighterWorldCm,
			ThreatWorldCm,
			MaxRadiusM,
			ClaimantId,
			OutClaim,
			OutPeekWorldCm,
			OutPeekMode,
			/*bForPlayer=*/false,
			ESpaceSmartSlotKind::CoverAny);
	}

	FCombatCadenceResult EvaluateCombatCadence(const FCombatCadenceInput& In)
	{
		FCombatCadenceResult Out;
		const double CqcThresholdCm = In.bWasInCqc ? CqcExitHysteresisRangeCm : CqcCloseTransitionRangeCm;

		// 1. Close-quarters melee/brawl switch whenever an enemy closes inside 2.4 m (< 240 cm).
		if (In.DistToThreatCm < CqcThresholdCm)
		{
			Out.Phase = ECombatCadencePhase::CloseQuartersCqc;
			Out.DesiredArmedState = ESpaceNpcArmedState::HandToHand;
			Out.DesiredCoverState = ESpaceNpcCoverState::None;
			Out.bEnterCqc = true;
			Out.bShouldPeek = false;
			Out.bShouldDuckInCover = false;
			Out.bUseJogSprintDb = false;
			Out.DesiredMoveSpeedCm = 165.0;
			Out.DesiredMontageSlot = FName(TEXT("UpperBody.MeleeStrike"));
			return Out;
		}

		// 2. Cover-to-cover bounding: sprint via JogSprint Motion Matching DB until arriving at destination cover.
		if (In.bHasCover && !In.bAtCoverSpot)
		{
			Out.Phase = ECombatCadencePhase::BoundingToCover;
			Out.bUseJogSprintDb = (In.Role == ESquadCombatRole::Flanker) || (In.MoveSpeedCmPerSec >= 260.0);
			Out.DesiredMoveSpeedCm = (In.Role == ESquadCombatRole::Flanker) ? BoundingSprintSpeedCm : 300.0;
			Out.DesiredCoverState = ESpaceNpcCoverState::None;
			Out.DesiredArmedState = Out.bUseJogSprintDb ? ESpaceNpcArmedState::Unarmed : ESpaceNpcArmedState::RifleLowReady;
			Out.bShouldPeek = false;
			Out.bShouldDuckInCover = false;
			Out.DesiredMontageSlot = NAME_None;
			return Out;
		}

		const ESpaceNpcCoverState ActiveCoverState = In.bHasCover
			? (In.bCoverLow ? ESpaceNpcCoverState::LowCover : ESpaceNpcCoverState::HighCover)
			: ESpaceNpcCoverState::None;

		// 3. Reloading in cover: duck behind cover immediately (CoverPeekMode = 0, UpperBody.WeaponReload).
		if (In.bReloading)
		{
			Out.Phase = ECombatCadencePhase::ReloadingInCover;
			Out.DesiredArmedState = ESpaceNpcArmedState::RifleLowReady;
			Out.DesiredCoverState = ActiveCoverState;
			Out.bShouldPeek = false;
			Out.bShouldDuckInCover = true;
			Out.DesiredMoveSpeedCm = 0.0;
			Out.DesiredMontageSlot = FName(TEXT("UpperBody.WeaponReload"));
			return Out;
		}

		// 4. Healing or dipping behind cover under heavy incoming fire.
		if (In.bHealing || In.bUnderHeavyIncomingFire)
		{
			Out.Phase = ECombatCadencePhase::HoldingCover;
			Out.DesiredArmedState = ESpaceNpcArmedState::RifleLowReady;
			Out.DesiredCoverState = ActiveCoverState;
			Out.bShouldPeek = false;
			Out.bShouldDuckInCover = true;
			Out.DesiredMoveSpeedCm = 0.0;
			Out.DesiredMontageSlot = NAME_None;
			return Out;
		}

		// 5. Peeking ADS burst from cover (or open RifleADS engagement if no cover exists).
		if (!In.bHasCover || In.bPeekWindowOpen)
		{
			Out.Phase = ECombatCadencePhase::PeekingBurst;
			Out.DesiredArmedState = ESpaceNpcArmedState::RifleAiming;
			Out.DesiredCoverState = ActiveCoverState;
			Out.bShouldPeek = true;
			Out.bShouldDuckInCover = false;
			Out.DesiredMoveSpeedCm = 0.0;
			Out.DesiredMontageSlot = In.bHasCover ? FName(TEXT("FullBody.CoverPeek")) : NAME_None;
			return Out;
		}

		// 6. Holding cover between peek bursts.
		Out.Phase = ECombatCadencePhase::HoldingCover;
		Out.DesiredArmedState = ESpaceNpcArmedState::RifleAiming;
		Out.DesiredCoverState = ActiveCoverState;
		Out.bShouldPeek = false;
		Out.bShouldDuckInCover = true;
		Out.DesiredMoveSpeedCm = 0.0;
		Out.DesiredMontageSlot = NAME_None;
		return Out;
	}
} // namespace SpaceSquadTacticsDetail
