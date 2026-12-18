// Sieges near the player: a place under siege in the system the player is in, with the ship out in space within
// 400 km of it, has its garrison put up as ships over it (up to four, a ship for every three of the garrison), there
// to meet the besiegers (whose fleets TickFleets puts up a little way out). They fight each other as anyone at war
// does, and the player can join in on either side. Every one of the garrison shot down is a ship the fewer in the
// world's garrison, and a garrison shot down to nothing cannot hold out: the place falls to the besiegers when the
// world next looks at its sieges (with the player's host among them, its leader likeliest to be given it).

#include "SpaceGameMode.h"

#include "GameFramework/PlayerController.h"
#include "PlanetUnreal.h"
#include "SpaceBattle.h"
#include "SpaceShip.h"

void ASpaceGameMode::TickHostOrders()
{
	const FSpaceFleet* Host = Sim.PlayerHost();
	TArray<TWeakObjectPtr<ASpaceRaider>>* Craft = Host ? FleetCraft.Find(Host->Id) : nullptr;
	if (!Craft || Craft->IsEmpty())
	{
		Ship->OrdersHint.Reset();
		return;
	}
	static const TCHAR* Said[] = {TEXT("ENGAGE AS YOU SEE FIT"), TEXT("FORM ON ME"), TEXT("HOLD WHERE YOU ARE")};
	static const TCHAR* Next[] = {TEXT("host: form on me"), TEXT("host: hold"), TEXT("host: engage")};
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (Player && Ship->HasPilot() && !MenuStack.IsOpen() && !Ship->IsMapOpen() && Player->WasInputKeyJustPressed(EKeys::O))
	{
		HostOrder = (HostOrder + 1) % 3;
		Announce(FString::Printf(TEXT("TO YOUR HOST: \"%s\""), Said[HostOrder]));
	}
	Ship->OrdersHint = Next[HostOrder];
	int32 Seat = 0;
	for (const TWeakObjectPtr<ASpaceRaider>& Each : *Craft)
	{
		if (Each.IsValid() && Each->IsAlive())
		{
			Each->SetOrder(static_cast<ASpaceRaider::EOrder>(HostOrder), Seat++);
		}
	}
}

void ASpaceGameMode::TickSieges(const float DeltaSeconds)
{
	if (!Sim.IsBuilt() || !Ship || !Battle)
	{
		return;
	}
	TickHostOrders();
	if (FleetBattle())
	{
		return; // (a fleet battle on: sieges near the player are fought in it)
	}
	SiegeClock += DeltaSeconds;
	if (SiegeClock < 1.0)
	{
		return;
	}
	SiegeClock = 0.0;
	const planet::Vec3d HereM = PlanetUnreal::ToPlanetPosition(Ship->GetActorLocation());
	const bool bOut = Ship->HasPilot() && !Ship->IsLanded() && Ship->JumpState() == ASpaceShip::EJump::None && Ship->AltitudeM() > 20000.0 && Ship->SpeedMps() < 6000.0
		&& (!bScripted || FParse::Param(FCommandLine::Get(), TEXT("LivingWorld")));
	// Those put up already: gone from sight, all shot down, or the siege over (lifted, or the place fallen), they go
	// back down into it.
	for (auto It = GarrisonCraft.CreateIterator(); It; ++It)
	{
		TArray<TWeakObjectPtr<ASpaceRaider>>& Craft = It.Value();
		Craft.RemoveAll([](const TWeakObjectPtr<ASpaceRaider>& Each) { return !Each.IsValid() || !Each->IsAlive(); });
		double Nearest = 1.0e18;
		for (const TWeakObjectPtr<ASpaceRaider>& Each : Craft)
		{
			Nearest = FMath::Min(Nearest, FVector::Dist(Each->GetActorLocation(), Ship->GetActorLocation()));
		}
		const bool bOver = !Sim.UnderSiege(It.Key());
		if (bOver)
		{
			SiegesSeen.Remove(It.Key());
			GarrisonCalm.Remove(It.Key());
		}
		else if (Craft.IsEmpty())
		{
			GarrisonCalm.Add(It.Key(), GetWorld()->GetTimeSeconds() + 12.0);
		}
		if (bOver || !bOut || Nearest > 60000000.0)
		{
			for (const TWeakObjectPtr<ASpaceRaider>& Each : Craft)
			{
				Each->Destroy();
			}
			// (A siege still on, left behind: its garrison may be put up again when the player comes back.)
			It.RemoveCurrent();
		}
	}
	if (!bOut || Battle->Craft().Num() > 12)
	{
		return;
	}
	for (const FSpaceSettlement& Town : Sim.Settlements())
	{
		if (GarrisonCraft.Contains(Town.Place) || Town.Garrison <= 0.3 || !Sim.UnderSiege(Town.Place))
		{
			continue;
		}
		const int32 Index = LocalIndexOf(Town.Place);
		if (Index < 0)
		{
			continue;
		}
		planet::Vec3d Up;
		const planet::Vec3d SkyM = PortSkyM(Index, Up);
		if (planet::length(SkyM - HereM) > 400000.0)
		{
			continue;
		}
		const ESpaceFaction Owner = Factions.Owner(Town.Place);
		const int32 Count = FMath::Clamp(FMath::CeilToInt32(Town.Garrison / 3.0), 1, 4);
		const FVector SkyCm = PlanetUnreal::Position(SkyM);
		// (A flight shot down, the next comes up after a while.)
		if (const double* Calm = GarrisonCalm.Find(Town.Place); Calm && GetWorld()->GetTimeSeconds() < *Calm)
		{
			continue;
		}
		TArray<TWeakObjectPtr<ASpaceRaider>>& Kept = GarrisonCraft.Add(Town.Place);
		for (ASpaceRaider* Craft : Battle->SpawnCraft(SkyCm, Count, Owner, ESpaceCraftRole::Fighter, SkyCm, GarrisonFleet(Town.Place)))
		{
			Craft->Callsign = FString::Printf(TEXT("%s garrison"), *System.Place(Index).Name);
			Kept.Add(Craft);
		}
		// Who is at its gates.
		FString Against;
		int32 Ships = 0;
		for (const FSpaceFleet* Each : Sim.Besiegers(Town.Place))
		{
			Against = Against.IsEmpty() ? Each->Name : Against;
			Ships += Each->Ships;
		}
		const FString Name = System.Place(Index).Name.ToUpper();
		Announce(SiegesSeen.Contains(Town.Place) ? FString::Printf(TEXT("MORE OF %s'S GARRISON COMING UP: %d SHIP%s (%.0f LEFT IN ALL)"), *Name, Count, Count == 1 ? TEXT("") : TEXT("S"), Town.Garrison)
			: FString::Printf(TEXT("THE SIEGE OF %s: %d OF ITS GARRISON'S SHIPS UP AGAINST %s (%d SHIPS)"), *Name, Count, *Against.ToUpper(), Ships));
		SiegesSeen.Add(Town.Place);
		break;
	}
}
