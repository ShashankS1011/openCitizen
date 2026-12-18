// A battle over the ground (FLEET_DESIGN.md, step 4): a siege engagement over a place on a world's surface, with the
// player near it, is fought on the ground as well as in the air. Once the besiegers have the better of it overhead (or
// near enough), a dropship puts their troops down beyond the place's way in; the troops come on on foot and the place's
// watch turns out against them (the raid on foot the game already has, with the besiegers' own people). The fighters
// of each side over the place strafe the other side's people on the ground. If the troops are still on their feet
// when the watch is beaten (or after long enough), the place's garrison is broken and it falls to the besiegers when
// the world next looks at its sieges; if they are all down, the assault has failed. The player can land and fight
// with the watch or the troops, or give the one side or the other air support with her own guns.

#include "SpaceGameMode.h"

#include "PlanetActor.h"
#include "SpaceBattle.h"
#include "SpaceFleet.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceWorld.h"

namespace
{
	/** Picks a garrison reinforcement spawn point on the site walk net.
	 *  - Compact outposts (<= 64 nodes): keeps direct deterministic hashing across the outpost.
	 *  - Multi-kilometre cities (Port Meridian V11 9.2 km, Mos Karran V4 1.5 km): selects a perimeter
	 *    node within 20..200 m of GateCm so reinforcements reach the assault instead of spawning 4+ km away. */
	FVector PickGarrisonSpawnNearGate(const TArray<FVector>& Nodes, const FVector& GateCm, const uint32 Seed)
	{
		if (Nodes.IsEmpty())
		{
			return GateCm;
		}
		if (Nodes.Num() <= 64)
		{
			return Nodes[(Seed * 2654435761u >> 9) % Nodes.Num()];
		}
		TArray<int32> NearBand;
		int32 ClosestIdx = 0;
		double ClosestSq = 1.0e30;
		const double MinBandSq = FMath::Square(2000.0);
		const double MaxBandSq = FMath::Square(20000.0);
		for (int32 Idx = 0; Idx < Nodes.Num(); ++Idx)
		{
			const double DistSq = FVector::DistSquared(Nodes[Idx], GateCm);
			if (DistSq < ClosestSq)
			{
				ClosestSq = DistSq;
				ClosestIdx = Idx;
			}
			if (DistSq >= MinBandSq && DistSq <= MaxBandSq)
			{
				NearBand.Add(Idx);
			}
		}
		if (!NearBand.IsEmpty())
		{
			return Nodes[NearBand[(Seed * 2654435761u >> 9) % NearBand.Num()]];
		}
		return Nodes[ClosestIdx];
	}
}

void ASpaceGameMode::TickGroundAssault(const float DeltaSeconds)
{
	if (!FleetWar.IsValid() || !Battle || !Ship)
	{
		bAssaultTried = false;
		bTroopsOrdered = false;
		bSecondWaveOrdered = false;
		AssaultWaves = 0;
		AssaultPlace = -1;
		TroopsAboard = 0;
		return;
	}
	FSpaceFleetBattle& War = *FleetWar;
	const int32 Place = WorldBattlePlace;
	ASpaceSite* Site = Place >= 0 ? SiteOf(Place) : nullptr;
	if (!Site || War.Sides.Num() < 2)
	{
		return;
	}
	AssaultClock += DeltaSeconds;
	const ESpaceFaction Owner = Factions.Owner(Place);
	if (bAssaultTried && Owner == AssaultBy)
	{
		// (The place is theirs already, its garrison gone: troops still aboard stay there, and no more are sent.)
		TroopsAboard = 0;
		AssaultWaves = FMath::Max(AssaultWaves, 3);
		return;
	}
	const int32 Defending = War.Sides[0].Faction == Owner ? 0 : War.Sides[1].Faction == Owner ? 1 : -1;
	if (Defending < 0)
	{
		return;
	}
	const int32 Attacking = Defending == 0 ? 1 : 0;
	// Troops down: once, when the besiegers have the better of it overhead (or near enough), half a minute in; or, the
	// player commanding them, when she orders it (F10 in the command view), whatever the air.
	const bool bHerCall = Attacking == War.PlayerSide && War.PlayerPost == EFleetPost::FleetCaptain;
	const bool bGo = bHerCall ? bTroopsOrdered : AssaultClock > 30.0 && War.Power(Attacking) >= War.Power(Defending) * 0.6;
	const auto SendDropship = [this, Site](const int32 Troops)
	{
		// The dropship: down out of the sky to beyond the place's way in, grounded on the actual host planet
		// (Arden, Kharis, or moon) so sloped desert dunes outside Mos Karran or coastal ridges never clip the LZ.
		const FVector Gate = Site->Gate();
		const FVector Up = Site->GetActorUpVector();
		const FVector Out = (Gate - Site->GetActorLocation() - Up * FVector::DotProduct(Gate - Site->GetActorLocation(), Up)).GetSafeNormal(UE_SMALL_NUMBER, Site->GetActorForwardVector());
		FVector Down = Gate + Out * 5500.0;
		if (APlanetActor* SiteBody = BodyAt(Site->GetActorLocation()))
		{
			const FVector GroundDown = SiteBody->GroundUnder(Down);
			if (FVector::Dist(GroundDown, Down) < 25000.0)
			{
				Down = GroundDown;
			}
		}
		const TArray<ASpaceRaider*> Lander = Battle->SpawnCraft(Down + Up * 300000.0 + Out * 200000.0, 1, AssaultBy, ESpaceCraftRole::Lander, Down);
		AssaultLander = Lander.Num() > 0 ? Lander[0] : nullptr;
		TroopsAboard = Troops;
	};
	const ESpaceFaction By = bAssaultTried ? AssaultBy : War.Sides[Attacking].Faction;
	const FString Them = By < ESpaceFaction::Count ? FString(FSpaceFactions::Info(By).Short) : FString(TEXT("raiders"));
	if (!bAssaultTried && !War.bOver && bGo && RaidPlace < 0)
	{
		bAssaultTried = true;
		AssaultWaves = 1;
		AssaultPlace = Place;
		AssaultBy = War.Sides[Attacking].Faction;
		AssaultSide = Attacking;
		SendDropship(FMath::Clamp(3 + FMath::FloorToInt32(War.Power(Attacking) / 2500.0), 3, 7));
		Announce(FString::Printf(TEXT("A %s DROPSHIP IS COMING DOWN AT %s WITH %d TROOPS"), *Them.ToUpper(), *Spoken(Place).ToUpper(), TroopsAboard));
		return;
	}
	// The dropship on its way down: shot down, the troops are lost with it; landed, they come out.
	if (TroopsAboard > 0)
	{
		ASpaceRaider* Lander = AssaultLander.Get();
		if (!Lander || !Lander->IsAlive())
		{
			Announce(FString::Printf(TEXT("THE DROPSHIP IS SHOT DOWN OVER %s WITH ALL %d TROOPS ABOARD"), *Spoken(Place).ToUpper(), TroopsAboard));
			UE_LOG(LogTemp, Display, TEXT("[assault] the dropship shot down over %s with %d aboard"), *Spoken(Place), TroopsAboard);
			TroopsAboard = 0;
			AssaultPlace = -1;
			return;
		}
		if (!Lander->HasLanded())
		{
			return;
		}
		const int32 Count = TroopsAboard;
		TroopsAboard = 0;
		const FVector Gate = Site->Gate();
		const FVector Up = Site->GetActorUpVector();
		FRaidAt At;
		At.Place = Place;
		At.Middle = Site->GetActorLocation();
		At.Up = Up;
		At.Gate = Gate;
		At.Ahead = Site->GetActorForwardVector();
		At.Spots = Site->NavNodes();
		At.Site = Site;
		// Explicitly bind the host planet under Site (critical for Kharis / Mos Karran & non-Arden worlds,
		// preventing PutRaidersDown from falling back to Planet.Get() and spawning troops on Arden!).
		At.Body = BodyAt(Site->GetActorLocation());
		for (AActor* Each : Site->Folk())
		{
			const ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
			At.OnWatch += Npc && Npc->IsFighter() && !Npc->IsDead() && !Npc->IsAway() ? 1 : 0;
		}
		// (A second wave joins the fight if the first is still at it; beaten off, it starts it again.)
		const bool bJoining = RaidPlace == Place;
		const int32 Landed = bJoining ? ReinforceRaid(At, Count, AssaultBy) : StartRaid(At, Count, AssaultBy);
		AssaultPlace = Place;
		if (!bJoining)
		{
			ReinforceClock = 40.0;
			Reinforced = 0;
		}
		Announce(bJoining ? FString::Printf(TEXT("THE SECOND DROPSHIP IS DOWN: %d MORE %s TROOPS JOIN THE FIGHT AT %s"), Landed, *Them.ToUpper(), *Spoken(Place).ToUpper())
			: FString::Printf(TEXT("THE DROPSHIP IS DOWN: %d %s TROOPS ARE COMING ON FOOT AT %s"), Landed, *Them.ToUpper(), *Spoken(Place).ToUpper()));
		UE_LOG(LogTemp, Display, TEXT("[assault] %d of the %s put down at %s, wave %d (the air %.0f against %.0f)"), Landed, *Them, *Spoken(Place), AssaultWaves, War.Power(Attacking),
			War.Power(Defending));
		return;
	}
	// The troops' lot, and the watch's.
	const bool bRaidOn = AssaultPlace >= 0 && RaidPlace == AssaultPlace;
	int32 Troops = 0;
	for (const TObjectPtr<ASpaceNpc>& Each : bRaidOn ? RaidFolk : TArray<TObjectPtr<ASpaceNpc>>())
	{
		Troops += IsValid(Each) && !Each->IsDead() && !Each->HasGivenUp() && !Each->IsFleeing() ? 1 : 0;
	}
	int32 Watch = 0;
	// (Those who have given up or run from it are out of it.)
	for (const TObjectPtr<ASpaceNpc>& Each : bRaidOn ? RaidWatch : TArray<TObjectPtr<ASpaceNpc>>())
	{
		Watch += IsValid(Each) && !Each->IsOutOfIt() && !Each->IsFleeing() ? 1 : 0;
	}
	for (AActor* Each : bRaidOn ? Site->Folk() : TArray<TObjectPtr<AActor>>())
	{
		const ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
		Watch += Npc && Npc->IsFighter() && !Npc->IsOutOfIt() && !Npc->IsFleeing() && !Npc->IsAway() && !Npc->IsHostile() ? 1 : 0;
	}
	// A second wave, once: the first faring badly a while on the ground (or beaten off, or shot down), the air still the
	// besiegers' (or near enough; surely so, the first beaten); or, the player commanding them, when she orders it (F10
	// again).
	if (AssaultWaves == 1 && !War.bOver && (RaidPlace < 0 || RaidPlace == Place))
	{
		const bool bFailed = !bRaidOn;
		const bool bBadly = bFailed || (RaidFor > 20.0 && (Troops <= FMath::Max(1, Watch / 2) || (RaidFor > 90.0 && Watch >= Troops)));
		const bool bSend = bHerCall ? bSecondWaveOrdered : bBadly && War.Power(Attacking) >= War.Power(Defending) * (bFailed ? 1.2 : 0.8);
		if (bSend)
		{
			AssaultWaves = 2;
			SendDropship(FMath::Clamp(2 + FMath::FloorToInt32(War.Power(Attacking) / 3500.0), 2, 5));
			Announce(FString::Printf(TEXT("A SECOND %s DROPSHIP IS COMING DOWN AT %s WITH %d TROOPS"), *Them.ToUpper(), *Spoken(Place).ToUpper(), TroopsAboard));
			UE_LOG(LogTemp, Display, TEXT("[assault] a second wave of %d sent down at %s (%d of the first standing against %d)"), TroopsAboard, *Spoken(Place), Troops, Watch);
			return;
		}
	}
	if (AssaultPlace < 0 || RaidPlace != AssaultPlace)
	{
		// (The raid is over, beaten off as TickRaid tells it: the assault with it.)
		if (AssaultPlace >= 0 && RaidPlace < 0)
		{
			AssaultPlace = -1;
		}
		return;
	}
	if (Troops > 0 && (Watch == 0 || RaidFor > 240.0))
	{
		// Taken: the garrison broken, the place the besiegers' when the world next looks at its sieges.
		for (int32 Guard = 0; Guard < 20; ++Guard)
		{
			Sim.GarrisonLost(Place, AssaultSide == War.PlayerSide, Factions);
		}
		Announce(FString::Printf(TEXT("%s'S WATCH IS BEATEN: THE %s HOLD IT ON THE GROUND"), *Spoken(Place).ToUpper(),
			AssaultBy < ESpaceFaction::Count ? *FString(FSpaceFactions::Info(AssaultBy).Short).ToUpper() : TEXT("RAIDERS")));
		UE_LOG(LogTemp, Display, TEXT("[assault] %s taken on the ground: %d troops standing"), *Spoken(Place), Troops);
		RaidFor = 1.0e6; // (the raid is done with: TickRaid sees it off)
		AssaultPlace = -1;
		AssaultWaves = 3; // (done with: no more waves)
		return;
	}
	// The garrison turning out: every so often, while it has the strength, two more of its people come out of the place
	// to meet the troops (a share of the garrison each; at most three times).
	ReinforceClock -= DeltaSeconds;
	const FSpaceSettlement* Town = Sim.Settlement(Place);
	if (ReinforceClock <= 0.0 && Reinforced < 3 && Town && Town->Garrison > 1.5 && Site->NavNodes().Num() > 0)
	{
		ReinforceClock = 40.0;
		++Reinforced;
		const FVector Up = Site->GetActorUpVector();
		const FVector Gate = Site->Gate();
		const FVector Out = (Gate - Site->GetActorLocation() - Up * FVector::DotProduct(Gate - Site->GetActorLocation(), Up)).GetSafeNormal(UE_SMALL_NUMBER, Site->GetActorForwardVector());
		for (int32 Index = 0; Index < 2; ++Index)
		{
			const uint32 Seed = 7000 + 17 * Reinforced + Index;
			const FVector At = PickGarrisonSpawnNearGate(Site->NavNodes(), Gate, Seed);
			ASpaceNpc* Guard = GetWorld()->SpawnActor<ASpaceNpc>();
			Guard->Stand(TEXT("guard"), Seed, At, Out, Up, Place);
			FSpacePerson& Person = Factions.Stranger(Owner, 1 + Index, TEXT("guard"), TEXT("guard"), Seed);
			Person.Place = Place;
			Guard->Bind(Person.Id, Person.Name, Factions.RankName(Person));
			Guard->Settle(Site, -1, false);
			Guard->Warn(Gate + Out * 4000.0, nullptr);
			RaidWatch.Add(Guard);
		}
		Announce(FString::Printf(TEXT("MORE OF %s'S GARRISON TURN OUT AGAINST THE TROOPS"), *Spoken(Place).ToUpper()));
	}
	// Air support: each side's fighters over the place strafe the other's people on the ground in reach of their guns.
	StrafeClock -= DeltaSeconds;
	if (StrafeClock > 0.0)
	{
		return;
	}
	StrafeClock = 0.8;
	TArray<ASpaceNpc*> Ground[2];
	for (const TObjectPtr<ASpaceNpc>& Each : RaidFolk)
	{
		if (IsValid(Each) && !Each->IsOutOfIt())
		{
			Ground[AssaultSide].Add(Each);
		}
	}
	for (const TObjectPtr<ASpaceNpc>& Each : RaidWatch)
	{
		if (IsValid(Each) && !Each->IsOutOfIt())
		{
			Ground[AssaultSide == 0 ? 1 : 0].Add(Each);
		}
	}
	for (const FFleetGroup& Group : War.Groups)
	{
		const TArray<ASpaceNpc*>& Targets = Ground[Group.Side == 0 ? 1 : 0];
		if (Targets.IsEmpty() || !Group.bSquadron)
		{
			continue;
		}
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Group.Members)
		{
			ASpaceRaider* Flier = Craft.Get();
			if (!Flier || !Flier->IsAlive() || FMath::FRand() > 0.35)
			{
				continue;
			}
			// The nearest of them within reach and before its nose.
			ASpaceNpc* Mark = nullptr;
			double Best = 160000.0;
			for (ASpaceNpc* Target : Targets)
			{
				const FVector Gap = Target->GetActorLocation() - Flier->GetActorLocation();
				const double Far = Gap.Size();
				if (Far < Best && FVector::DotProduct(Gap / FMath::Max(Far, 1.0), Flier->GetActorForwardVector()) > 0.5)
				{
					Best = Far;
					Mark = Target;
				}
			}
			if (Mark)
			{
				// A short burst at them: shots that land where they are, more or less.
				const FVector From = Flier->GetActorLocation() + Flier->GetActorForwardVector() * 800.0;
				for (int32 Shot = 0; Shot < 3; ++Shot)
				{
					const FVector Way = (Mark->GetActorLocation() + FMath::VRand() * 250.0 - From).GetSafeNormal();
					Battle->Fire(Flier, From, Flier->Velocity() + Way * 150000.0, 9.0, 0.8);
				}
			}
		}
	}
}
