// Fleet battles from the world (FLEET_DESIGN.md, phase 2): when the world's fleets meet where the player is, the game
// fights it out as a fleet battle instead of the world rolling dice for it.
//
// What starts one, with the player out in space (not in port, not jumping) and no battle on:
//  - the player's own host out with them, and a fleet of an enemy of theirs within 150 km: the player commands;
//  - a host, patrol or raiders of the realm the player is sworn to near them, and an enemy's: the player fights under
//    its fleet captain (their post by rank and ship: a ship captain with a crewed ship and some rank, else a pilot);
//  - the player's host laying siege to a place there: its garrison comes up to meet it.
// Each world fleet is set out as a group of warships of classes that fit what it is (a host's ships as a frigate or
// destroyer for its lord and corvettes, a carrier with its squadron in a big one; a patrol or raiders as a flight of
// fighters, a corvette leading a big one), each craft standing for a share of the fleet's ships; a garrison as warships
// and a flight from its station. While the battle is on, those fleets are the game's (the world leaves them be); every
// ship lost in it is lost to the world, a ship taken joins the taker's host or reserve. When it is over: the beaten make
// for home, knocked about; the player is spoken of, and paid in renown.

#include "SpaceGameMode.h"

#include "Engine/World.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceFleet.h"
#include "SpaceShip.h"
#include "SpaceWarship.h"

namespace SpaceFleetWorldPart
{
	/** The warships (and the fighters out with them) a fleet of the world's is set out as. */
	void Classes(const FSpaceFleet& Fleet, TArray<ESpaceWarshipClass>& OutShips, int32& OutFighters)
	{
		OutShips.Reset();
		OutFighters = 0;
		const double PerShip = Fleet.Strength / FMath::Max(Fleet.Ships, 1);
		if (Fleet.Ships == 1 && Fleet.Strength >= 10.0)
		{
			OutShips.Add(ESpaceWarshipClass::Cruiser); // (a capital ship of the realm's own)
			return;
		}
		switch (Fleet.Kind)
		{
		case FSpaceFleet::EKind::Host:
		{
			const int32 Count = FMath::Clamp(Fleet.Ships, 1, 7);
			for (int32 Index = 0; Index < Count; ++Index)
			{
				OutShips.Add(Index == 0 ? (PerShip > 1.6 || Fleet.Ships >= 6 ? ESpaceWarshipClass::Destroyer : ESpaceWarshipClass::Frigate)
					: Index == 3 && Fleet.Ships >= 6 ? ESpaceWarshipClass::Carrier : Index % 3 == 2 ? ESpaceWarshipClass::Frigate : ESpaceWarshipClass::Corvette);
			}
			break;
		}
		case FSpaceFleet::EKind::Patrol:
		case FSpaceFleet::EKind::Raider:
			OutFighters = FMath::Clamp(Fleet.Ships * 2, 2, 8);
			if (Fleet.Ships >= 4)
			{
				OutShips.Add(ESpaceWarshipClass::Corvette);
			}
			break;
		default:
			break;
		}
	}

	bool Fights(const FSpaceFleet& Fleet)
	{
		return Fleet.Ships > 0 && Fleet.State != FSpaceFleet::EState::Gone && Fleet.State != FSpaceFleet::EState::Docked
			&& (Fleet.Kind == FSpaceFleet::EKind::Host || Fleet.Kind == FSpaceFleet::EKind::Patrol || Fleet.Kind == FSpaceFleet::EKind::Raider);
	}
}

FVector ASpaceGameMode::FleetWorldCm(const FSpaceFleet& Fleet) const
{
	// At a place (laying siege, on station, lying in wait): high over it, where its traffic comes and goes. Else where the
	// world has it on its lane.
	const int32 Index = Fleet.State != FSpaceFleet::EState::Travelling ? LocalIndexOf(Fleet.At) : -1;
	if (Index >= 0)
	{
		planet::Vec3d Up;
		return PlanetUnreal::Position(PortSkyM(Index, Up) + Up * 8000.0);
	}
	// (Not in the ground: a lane from a place on the ground is high over it until it has climbed.)
	planet::Vec3d AtM = Sim.FleetAt(Fleet, System);
	if (planet::length(AtM) < System.HomeRadiusM() + 60000.0)
	{
		AtM = planet::normalized(AtM) * (System.HomeRadiusM() + 80000.0);
	}
	return PlanetUnreal::Position(AtM);
}

void ASpaceGameMode::TickWorldBattles(const float DeltaSeconds)
{
	using namespace SpaceFleetWorldPart;
	if (!Sim.IsBuilt() || !Ship || !Battle)
	{
		return;
	}
	if (FleetWar.IsValid())
	{
		// A battle on: who comes to it.
		if (!FleetWar->bOver && !WorldBattleSettled)
		{
			TickReinforcements();
		}
		return;
	}
	WorldBattleClock -= DeltaSeconds;
	if (WorldBattleClock > 0.0)
	{
		return;
	}
	WorldBattleClock = 2.0;
	const bool bOut = Ship->HasPilot() && !Ship->IsLanded() && Ship->JumpState() == ASpaceShip::EJump::None && Ship->AltitudeM() > 20000.0 && Ship->SpeedMps() < 6000.0
		&& (!bScripted || FParse::Param(FCommandLine::Get(), TEXT("LivingWorld")));
	if (!bOut || GetWorld()->GetTimeSeconds() < WorldBattleCalm)
	{
		return;
	}
	const ESpaceFaction Me = Factions.Member();
	const FSpaceFleet* MyHost = Sim.PlayerHost();
	const FVector Here = Ship->GetActorLocation();
	const auto Near = [&](const FSpaceFleet& Fleet, const double Cm) { return FVector::Dist(FleetWorldCm(Fleet), Here) < Cm && Sim.StarOf(Fleet.At >= 0 ? Fleet.At : Fleet.To) == StarHere(); };
	const auto Enemy = [&](const ESpaceFaction Of) { return Me < ESpaceFaction::Count && Of != Me && (Factions.AtWar(Me, Of) || Sim.IsPirate(Of)); };
	TArray<int32> Ours;
	TArray<int32> Theirs;
	for (const FSpaceFleet& Each : Sim.Fleets())
	{
		if (!Fights(Each) || !Near(Each, 10000000.0))
		{
			continue;
		}
		if ((MyHost && Each.Id == MyHost->Id) || (Me < ESpaceFaction::Count && Each.Faction == Me))
		{
			Ours.Add(Each.Id);
		}
		else if (Enemy(Each.Faction))
		{
			Theirs.Add(Each.Id);
		}
	}
	// The player's host laying siege to a place here: its garrison is the enemy.
	int32 Besieged = -1;
	if (MyHost && MyHost->State == FSpaceFleet::EState::Besieging && LocalIndexOf(MyHost->At) >= 0 && Near(*MyHost, 15000000.0))
	{
		const FSpaceSettlement* Town = Sim.Settlement(MyHost->At);
		Besieged = Town && Town->Garrison > 0.3 ? MyHost->At : -1;
	}
	if (Ours.IsEmpty() || (Theirs.IsEmpty() && Besieged < 0))
	{
		return;
	}
	StartWorldBattle(Ours, Theirs, Besieged);
}

void ASpaceGameMode::StartWorldBattle(const TArray<int32>& Ours, const TArray<int32>& Theirs, const int32 Besieged)
{
	using namespace SpaceFleetWorldPart;
	const ESpaceFaction Me = Factions.Member();
	const FSpaceFleet* MyHost = Sim.PlayerHost();
	// Where: between the two, square to the local up.
	FVector OurAt = FVector::ZeroVector;
	for (const int32 Id : Ours)
	{
		OurAt += FleetWorldCm(*Sim.Fleet(Id)) / Ours.Num();
	}
	FVector TheirAt = FVector::ZeroVector;
	for (const int32 Id : Theirs)
	{
		TheirAt += FleetWorldCm(*Sim.Fleet(Id)) / Theirs.Num();
	}
	if (Besieged >= 0)
	{
		planet::Vec3d Up;
		TheirAt = PlanetUnreal::Position(PortSkyM(LocalIndexOf(Besieged), Up));
	}
	const FVector Up = BodyAt(OurAt) ? BodyAt(OurAt)->UpAt(OurAt) : PlanetUnreal::Direction(planet::normalized(PlanetUnreal::ToPlanetPosition(OurAt)));
	// (Met close, they are set out some way apart, to come together as fleets do.)
	FVector Toward = (TheirAt - OurAt) - Up * FVector::DotProduct(TheirAt - OurAt, Up);
	Toward = Toward.GetSafeNormal(UE_SMALL_NUMBER, Ship->GetActorForwardVector());
	if (FVector::Dist(OurAt, TheirAt) < 1400000.0)
	{
		const FVector Middle = (OurAt + TheirAt) * 0.5;
		OurAt = Middle - Toward * 700000.0;
		TheirAt = Middle + Toward * 700000.0;
	}
	FSpaceFleetBattle& War = StartFleetBattle((OurAt + TheirAt) * 0.5, Up);
	WorldBattleFleets.Reset();
	const FVector Across = FVector::CrossProduct(Up, Toward);
	const ESpaceFaction TheirFaction = Besieged >= 0 ? Factions.Owner(Besieged) : Sim.Fleet(Theirs[0])->Faction;
	const int32 Side0 = War.AddSide(Me < ESpaceFaction::Count ? Me : (MyHost ? MyHost->Faction : ESpaceFaction::None),
		Me < ESpaceFaction::Count ? FString(FSpaceFactions::Info(Me).Short) : FString(TEXT("Your host")), true);
	const int32 Side1 = War.AddSide(TheirFaction, FSpaceFactions::Info(TheirFaction).Short, false);
	int32 PlayerGroup = -1;
	int32 Order = 0;
	const auto SetOut = [&](const int32 Side, const FSpaceFleet& Fleet, const FVector& At, const FVector& Facing)
	{
		const FVector Spot = At + Across * ((Order % 3) - 1) * 500000.0 - Facing * (Order / 3) * 400000.0;
		++Order;
		return SetOutFleet(Side, Fleet, Spot, Facing, false);
	};
	for (const int32 Id : Ours)
	{
		const int32 Group = SetOut(Side0, *Sim.Fleet(Id), OurAt, Toward);
		PlayerGroup = MyHost && Id == MyHost->Id ? Group : PlayerGroup;
	}
	Order = 0;
	for (const int32 Id : Theirs)
	{
		SetOut(Side1, *Sim.Fleet(Id), TheirAt, -Toward);
	}
	// A garrison: warships for most of it, and a flight from its station.
	if (Besieged >= 0)
	{
		const FSpaceSettlement* Town = Sim.Settlement(Besieged);
		const double Garrison = Town ? Town->Garrison : 0.0;
		TArray<ESpaceWarshipClass> Ships;
		const int32 Count = FMath::Clamp(FMath::FloorToInt32(Garrison / 3.0), 1, 4);
		for (int32 Index = 0; Index < Count; ++Index)
		{
			Ships.Add(Index == 0 && Garrison > 9.0 ? ESpaceWarshipClass::Frigate : ESpaceWarshipClass::Corvette);
		}
		const FString Name = Sim.PlaceName(Besieged);
		const int32 Group = War.AddTaskGroup(Side1, FString::Printf(TEXT("%s garrison"), *Name), Ships, TheirAt, -Toward);
		War.Group(Group)->GarrisonPlace = Besieged;
		War.Group(Group)->CraftWeight = Garrison * 0.75 / Count;
		FFleetOrders Hold = War.Group(Group)->Ordered;
		Hold.Move = EFleetMove::Hold;
		War.Group(Group)->Ordered = War.Group(Group)->Acting = Hold;
		const int32 Flight = War.AddFlight(Side1, FString::Printf(TEXT("%s's station flight"), *Name), TheirAt + Up * 50000.0, -Toward, 4);
		War.Group(Flight)->GarrisonPlace = Besieged;
		War.Group(Flight)->CraftWeight = Garrison * 0.25 / 4.0;
	}
	// The player: in command of their host's fleet, or at a post under their realm's fleet captain.
	EFleetPost Post = EFleetPost::FleetCaptain;
	if (PlayerGroup < 0)
	{
		// (Their own ship as a group of its own, under orders: a crewed ship's captain with some rank, else a pilot.)
		Post = Factions.Rank() >= 3 && Ship->Class().Size >= 2 ? EFleetPost::ShipCaptain : EFleetPost::Pilot;
		PlayerGroup = War.AddTaskGroup(Side0, TEXT("Your ship"), {}, Ship->GetActorLocation(), Toward);
		// The fleet captain is the senior lord there.
		for (const int32 Id : Ours)
		{
			if (const FSpaceLord* Lord = Sim.Lord(Sim.Fleet(Id)->Lord); Lord && !Lord->bPlayer)
			{
				War.Sides[Side0].Captain.Name = Lord->Name;
				War.Sides[Side0].Captain.Rank = TEXT("Lord");
				War.Sides[Side0].Captain.Skill = FMath::Clamp(Lord->Renown / 120, 0, 3);
				break;
			}
		}
	}
	War.SetPlayer(Side0, Post, PlayerGroup);
	// The enemy's fleet captain: the senior lord on their side.
	for (const int32 Id : Theirs)
	{
		if (const FSpaceLord* Lord = Sim.Lord(Sim.Fleet(Id)->Lord))
		{
			War.Sides[Side1].Captain.Name = Lord->Name;
			War.Sides[Side1].Captain.Rank = TEXT("Lord");
			War.Sides[Side1].Captain.Skill = FMath::Clamp(Lord->Renown / 120, 0, 3);
			break;
		}
	}
	WorldBattlePlace = Besieged;
	WorldBattleSettled = false;
	WorldInbound.Reset();
	CallReinforcements();
	Announce(Besieged >= 0 ? FString::Printf(TEXT("BATTLE: THE GARRISON OF %s COMES UP AGAINST YOUR HOST. YOU COMMAND (U)"), *Sim.PlaceName(Besieged).ToUpper())
		: FString::Printf(TEXT("BATTLE: %s AGAINST %s. %s (U)"), *War.Sides[Side0].Name.ToUpper(), *War.Sides[Side1].Name.ToUpper(),
		Post == EFleetPost::FleetCaptain ? TEXT("YOU COMMAND") : *FString::Printf(TEXT("YOUR POST: %s"), FSpaceFleetBattle::PostName(Post)).ToUpper()));
}

int32 ASpaceGameMode::SetOutFleet(const int32 Side, const FSpaceFleet& Fleet, const FVector& Spot, const FVector& Facing, const bool bByJump)
{
	using namespace SpaceFleetWorldPart;
	FSpaceFleetBattle& War = *FleetWar;
	TArray<ESpaceWarshipClass> Ships;
	int32 Fighters = 0;
	Classes(Fleet, Ships, Fighters);
	const double Units = Ships.Num() + Fighters * 0.5;
	const double Weight = Fleet.Ships / FMath::Max(Units, 1.0);
	int32 Group = -1;
	if (Ships.Num() > 0)
	{
		Group = War.AddTaskGroup(Side, Fleet.Name, Ships, Spot, Facing);
		FFleetGroup* Made = War.Group(Group);
		Made->WorldFleet = Fleet.Id;
		Made->CraftWeight = Weight;
		// Its lord leads it, if it has one.
		if (const FSpaceLord* Lord = Sim.Lord(Fleet.Lord); Lord && !Lord->bPlayer)
		{
			Made->Leader.Name = Lord->Name;
			Made->Leader.Rank = TEXT("Lord");
			Made->Leader.Skill = FMath::Clamp(Lord->Renown / 120, 0, 3);
		}
		for (const TWeakObjectPtr<ASpaceRaider>& Each : Made->Members)
		{
			if (ASpaceWarship* Big = Cast<ASpaceWarship>(Each.Get()); Big && Big->Kind().Hangar > 0)
			{
				War.AddSquadron(Side, FString::Printf(TEXT("%s's wing"), *Big->ShipName()), Group, 5);
				War.Group(War.Groups.Last().Id)->CraftWeight = 0.0; // (a carrier's own fighters: not ships of the world's)
				break;
			}
		}
	}
	if (Fighters > 0)
	{
		const int32 Flight = War.AddFlight(Side, Ships.Num() > 0 ? FString::Printf(TEXT("%s flight"), *Fleet.Name) : Fleet.Name, Spot + War.Up * 60000.0, Facing, Fighters);
		War.Group(Flight)->WorldFleet = Fleet.Id;
		War.Group(Flight)->CraftWeight = Weight * 0.5;
		Group = Group < 0 ? Flight : Group;
	}
	// Out of the jump: a flash where each comes out.
	if (bByJump && Battle)
	{
		for (const FFleetGroup& Each : War.Groups)
		{
			if (Each.WorldFleet != Fleet.Id)
			{
				continue;
			}
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
			{
				if (Craft.IsValid())
				{
					Battle->Burst(Craft->GetActorLocation(), Craft->IsCapital() ? 10.0 : 4.0);
				}
			}
		}
	}
	// Another lord's fleet on the player's side fights as its leader sees fit until the player gives it orders.
	const FSpaceFleet* Own = Sim.PlayerHost();
	if (Side == War.PlayerSide && !(Own && Own->Id == Fleet.Id))
	{
		for (FFleetGroup& Each : War.Groups)
		{
			Each.bDelegated |= Each.WorldFleet == Fleet.Id;
		}
	}
	// (While the game fights it, the world leaves it be.)
	Sim.SetShown(Fleet.Id, FMath::Max(Ships.Num() + Fighters, 1));
	WorldBattleFleets.AddUnique(Fleet.Id);
	// Ships of it already put up as craft of their own go: these stand for them now.
	if (TArray<TWeakObjectPtr<ASpaceRaider>>* Put = FleetCraft.Find(Fleet.Id))
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Each : *Put)
		{
			if (Each.IsValid())
			{
				Each->Destroy();
			}
		}
		FleetCraft.Remove(Fleet.Id);
	}
	return Group;
}

int32 ASpaceGameMode::BattleSideOf(const ESpaceFaction Of) const
{
	// Which side a fleet of a faction would fight on: its own realm's, or with whoever its realm is at war with the
	// other's (pirates against anyone); -1 if it has no part in it.
	if (!FleetWar.IsValid() || FleetWar->Sides.Num() < 2)
	{
		return -1;
	}
	for (int32 Side = 0; Side < 2; ++Side)
	{
		if (FleetWar->Sides[Side].Faction == Of)
		{
			return Side;
		}
	}
	for (int32 Side = 0; Side < 2; ++Side)
	{
		const ESpaceFaction Them = FleetWar->Sides[Side == 0 ? 1 : 0].Faction;
		const ESpaceFaction Us = FleetWar->Sides[Side].Faction;
		// (Not for the player's side, a power that would fire on the player.)
		if (Of < ESpaceFaction::Count && Them < ESpaceFaction::Count && Factions.AtWar(Of, Them) && !Factions.AtWar(Of, Us) && !Sim.IsPirate(Of)
			&& !(Side == FleetWar->PlayerSide && Factions.AttacksOnSight(Of)))
		{
			return Side;
		}
	}
	return -1;
}

void ASpaceGameMode::CallReinforcements(const bool bSure, const int32 MostEach, const double Readiness)
{
	// Whoever of either side is elsewhere in the system, out or in port, may come: a lord's host as their valour takes
	// them, a patrol most of the time; each by jump, in a minute or two (the further, the longer).
	using namespace SpaceFleetWorldPart;
	if (!FleetWar.IsValid() || !Sim.IsBuilt())
	{
		return;
	}
	int32 Called[2] = {0, 0};
	// (A side's own realm's fleets hear first, the nearest first; then its allies'.)
	TArray<TPair<double, const FSpaceFleet*>> Heard;
	for (const FSpaceFleet& Each : Sim.Fleets())
	{
		if (Each.Ships <= 0 || Each.State == FSpaceFleet::EState::Gone || Each.State == FSpaceFleet::EState::Besieging || Each.Shown > 0 || WorldBattleFleets.Contains(Each.Id)
			|| !(Each.Kind == FSpaceFleet::EKind::Host || Each.Kind == FSpaceFleet::EKind::Patrol) || Each.bPlayers)
		{
			continue;
		}
		if (Sim.StarOf(Each.At >= 0 ? Each.At : Each.To) != StarHere())
		{
			continue;
		}
		const int32 Side = BattleSideOf(Each.Faction);
		if (Side < 0)
		{
			continue;
		}
		const double Far = FVector::Dist(FleetWorldCm(Each), FleetWar->Centre());
		Heard.Emplace(Far + (FleetWar->Sides[Side].Faction == Each.Faction ? 0.0 : 1.0e12), &Each);
	}
	Heard.Sort([](const TPair<double, const FSpaceFleet*>& A, const TPair<double, const FSpaceFleet*>& B) { return A.Key < B.Key; });
	for (const TPair<double, const FSpaceFleet*>& Hears : Heard)
	{
		const FSpaceFleet& Each = *Hears.Value;
		const int32 Side = BattleSideOf(Each.Faction);
		if (Called[Side] >= MostEach)
		{
			continue;
		}
		const FSpaceLord* Lord = Sim.Lord(Each.Lord);
		const double Willing = Each.Kind == FSpaceFleet::EKind::Patrol ? 0.7 : Lord ? 0.3 + Lord->Valour / 200.0 : 0.5;
		if (!bSure && FMath::FRand() > Willing * Readiness)
		{
			continue;
		}
		const double Far = FVector::Dist(FleetWorldCm(Each), FleetWar->Centre()) / 100000.0; // km
		FWorldInbound Coming;
		Coming.Fleet = Each.Id;
		Coming.Side = Side;
		Coming.At = GetWorld()->GetTimeSeconds() + 30.0 + 40.0 * FMath::FRand() + FMath::Min(Far / 2000.0, 60.0);
		WorldInbound.Add(Coming);
		Sim.SetShown(Each.Id, 1); // (on its way: the world leaves it be)
		++Called[Side];
		if (Side == FleetWar->PlayerSide)
		{
			Announce(FString::Printf(TEXT("%s IS COMING TO YOUR AID: BY JUMP, IN %.0f S"), *Each.Name.ToUpper(), Coming.At - GetWorld()->GetTimeSeconds()));
		}
	}
}

void ASpaceGameMode::TickReinforcements()
{
	using namespace SpaceFleetWorldPart;
	if (!FleetWar.IsValid())
	{
		return;
	}
	FSpaceFleetBattle& War = *FleetWar;
	const double Now = GetWorld()->GetTimeSeconds();
	War.Coming[0] = War.Coming[1] = 0;
	for (int32 Index = WorldInbound.Num() - 1; Index >= 0; --Index)
	{
		const FWorldInbound Coming = WorldInbound[Index];
		const FSpaceFleet* Fleet = Sim.Fleet(Coming.Fleet);
		if (!Fleet || Fleet->Ships <= 0 || War.bOver)
		{
			Sim.SetShown(Coming.Fleet, 0);
			WorldInbound.RemoveAt(Index);
			continue;
		}
		if (Now < Coming.At)
		{
			++War.Coming[FMath::Clamp(Coming.Side, 0, 1)];
			continue;
		}
		// Out of the jump: behind its own side's ships (or where it would be, if it has none left), facing the enemy.
		const FVector Theirs = War.CentreOf(Coming.Side == 0 ? 1 : 0);
		FVector Own = War.CentreOf(Coming.Side);
		FVector Toward = (Theirs - Own) - War.Up * FVector::DotProduct(Theirs - Own, War.Up);
		Toward = Toward.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		const FVector Across = FVector::CrossProduct(War.Up, Toward);
		const FVector Spot = Own - Toward * 600000.0 + Across * (FMath::FRand() - 0.5) * 1000000.0;
		const int32 Group = SetOutFleet(Coming.Side, *Fleet, Spot, Toward, true);
		WorldInbound.RemoveAt(Index);
		if (const FFleetGroup* Made = War.Group(Group))
		{
			Announce(FString::Printf(TEXT("%s: IN BY JUMP, FOR THE %s"), *Made->Name.ToUpper(), *War.Sides[Coming.Side].Name.ToUpper()));
		}
	}
	// And any fleet of either side's that comes near of its own accord (within 60 km) joins in: by jump, as anyone does.
	for (const FSpaceFleet& Each : Sim.Fleets())
	{
		if (!Fights(Each) || Each.Shown > 0 || WorldBattleFleets.Contains(Each.Id) || FVector::Dist(FleetWorldCm(Each), War.Centre()) > 6000000.0 || Sim.StarOf(Each.At >= 0 ? Each.At : Each.To) != StarHere())
		{
			continue;
		}
		const int32 Side = BattleSideOf(Each.Faction);
		if (Side >= 0)
		{
			FWorldInbound Coming;
			Coming.Fleet = Each.Id;
			Coming.Side = Side;
			Coming.At = Now + 5.0;
			WorldInbound.Add(Coming);
			Sim.SetShown(Each.Id, 1);
		}
	}
}

void ASpaceGameMode::SettleWorldBattle()
{
	if (!FleetWar.IsValid())
	{
		return;
	}
	FSpaceFleetBattle& War = *FleetWar;
	// What it cost the world, as it goes.
	for (const FFleetWorldLoss& Loss : War.TakeWorldLosses())
	{
		// (Whole ships at a time: the shares of craft lost add up.)
		double& Owed = WorldBattleOwed.FindOrAdd(Loss.Fleet >= 0 ? Loss.Fleet : -1000 - Loss.Place);
		Owed += Loss.Weight;
		while (Owed >= 0.999)
		{
			Owed -= 1.0;
			if (Loss.Fleet > 0)
			{
				Sim.ShipLost(Loss.Fleet, Loss.bByPlayer, Factions);
			}
			else if (Loss.Place >= 0)
			{
				Sim.GarrisonLost(Loss.Place, Loss.bByPlayer, Factions);
			}
		}
		if (Loss.bCaptured && Loss.CaptorSide == War.PlayerSide)
		{
			if (const FSpaceFleet* Host = Sim.PlayerHost())
			{
				Sim.ReinforceFleet(Host->Id, 1, 1.2);
				Announce(TEXT("THE PRIZE JOINS YOUR HOST"));
			}
			else
			{
				Sim.AddReserve(Factions.Member(), 1.2);
			}
		}
	}
	// A garrison whose place has fallen stands down: what is left of it puts in, and is out of the fight.
	for (FFleetGroup& Each : War.Groups)
	{
		if (Each.GarrisonPlace < 0 || !War.Sides.IsValidIndex(Each.Side) || Factions.Owner(Each.GarrisonPlace) == War.Sides[Each.Side].Faction || War.Alive(Each) == 0)
		{
			continue;
		}
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			if (Craft.IsValid())
			{
				Craft->Destroy();
			}
		}
		Each.Members.Reset();
		Each.CraftWeight = 0.0;
		Announce(FString::Printf(TEXT("%s STANDS DOWN"), *Each.Name.ToUpper()));
	}
	if (!War.bOver || WorldBattleSettled)
	{
		return;
	}
	WorldBattleSettled = true;
	WorldBattleCalm = GetWorld()->GetTimeSeconds() + 90.0;
	// The world has its fleets back: the beaten make for home.
	const int32 Beaten = War.Winner == 0 ? 1 : 0;
	for (const FFleetGroup& Each : War.Groups)
	{
		if (Each.WorldFleet <= 0)
		{
			continue;
		}
		// (Those taken in as they were flying are still put up as craft: TickFleets gives them back when they go.)
		if (!FleetCraft.Contains(Each.WorldFleet))
		{
			Sim.SetShown(Each.WorldFleet, 0);
		}
		if (Each.Side == Beaten)
		{
			Sim.RoutFleet(Each.WorldFleet);
		}
	}
	for (const int32 Id : WorldBattleFleets)
	{
		if (!FleetCraft.Contains(Id))
		{
			Sim.SetShown(Id, 0);
		}
	}
	for (const FWorldInbound& Coming : WorldInbound)
	{
		Sim.SetShown(Coming.Fleet, 0);
	}
	WorldInbound.Reset();
	// The player spoken of, by how great a thing it was (what the enemy brought), the more for a victory they commanded.
	// (Two raiders driven off is a day's work; a lord's host beaten is talked of.)
	const int32 Enemy = War.PlayerSide == 0 ? 1 : 0;
	if (War.Winner == War.PlayerSide && !War.bPlayerLost && !War.bPlayerLeft && War.Sides.IsValidIndex(Enemy))
	{
		const double Size = War.Sides[Enemy].StartPower;
		const int32 Renown = FMath::RoundToInt32(FMath::Clamp(Size / 600.0, 0.0, 30.0) * (War.PlayerPost == EFleetPost::FleetCaptain ? 1.0 : 0.6));
		if (Renown >= 1)
		{
			Sim.AddRenown(Renown);
		}
		if (Renown >= 8 && Factions.Member() < ESpaceFaction::Count)
		{
			Factions.Adjust(Factions.Member(), 6.0, TEXT("a battle won"));
			Sim.DoneForRealm(Factions.Member());
		}
		// (Her crew expect a share of it: more for a greater thing.)
		OwePrizeMoney(FMath::Clamp(40 * FMath::Max(Renown, 1), 40, 1200) * FMath::Max(1, Economy.Crew().Num()), TEXT("the fight won"));
		Announce(Renown >= 8 ? FString::Printf(TEXT("VICTORY: YOUR NAME IS SPOKEN OF (+%d RENOWN)"), Renown)
			: Renown >= 1 ? FString::Printf(TEXT("THE FIGHT IS WON (+%d RENOWN)"), Renown) : FString(TEXT("THE FIGHT IS WON")));
	}
	WorldBattleFleets.Reset();
}
