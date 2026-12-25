// What a port offers, as pages of the game's menu: the market, the board of jobs, the shipyard,
// the bar's crew for hire, and the pilot's own books. Also the housekeeping that goes with them:
// the clock of the economy, paying for fuel, handing over deliveries on landing, and keeping
// the game between sessions.

#include "SpaceGameMode.h"
#include "SpaceLog.h"

#include "SpaceProps.h"

#include "SpaceOptions.h"
#include "SpaceTraffic.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "EngineUtils.h"

#include "Dom/JsonObject.h"
#include "GameFramework/PlayerController.h"
#include "GameFramework/PlayerInput.h"
#include "HAL/FileManager.h"
#include "InputCoreTypes.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#include "SpaceBattle.h"
#include "SpaceBike.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceGreybox.h"
#include "SpaceSite.h"
#include "SpaceShuttle.h"
#include "SpaceMeridianChoice.h"

namespace
{
	const FLinearColor Glass(0.42f, 0.95f, 1.f, 0.95f);
	const FLinearColor Amber(1.f, 0.66f, 0.18f, 0.95f);
	const FLinearColor Dim(0.42f, 0.95f, 1.f, 0.5f);

	FString Cr(const int32 Amount)
	{
		return FString::Printf(TEXT("%s cr"), *FText::AsNumber(Amount).ToString());
	}

	FString Minutes(const double Seconds)
	{
		return Seconds <= 0.0 ? FString(TEXT("out of time")) : FString::Printf(TEXT("%d min"), FMath::CeilToInt32(Seconds / 60.0));
	}

	FString SavePath()
	{
		// (-SaveName=other keeps a game apart from the usual one.)
		FString Name = TEXT("space");
		FParse::Value(FCommandLine::Get(), TEXT("-SaveName="), Name);
		return FPaths::ProjectSavedDir() / TEXT("SaveGames") / (Name + TEXT(".json"));
	}

	bool IsCapitalBerthPad(const ASpaceShip::FPad& Pad)
	{
		// Dedicated XL capital-ship berths (e.g. 128x64 m CAPITAL BERTH ALPHA, Port Meridian flagship &
		// 72 m heavy berths; SpaceSite stores Min(L,W) in Pad.SizeM) have >= 64 m beam deck and open sky.
		return Pad.SizeM >= 64.0 && Pad.ClearM >= 200.0
			&& (Pad.SizeM >= 72.0
				|| Pad.Name.Contains(TEXT("CAPITAL"), ESearchCase::IgnoreCase)
				|| Pad.Name.Contains(TEXT("FLAGSHIP"), ESearchCase::IgnoreCase));
	}

	FString DeckFighterClassId(const FSpaceShipClass& Carrier)
	{
		if (Carrier.Id.EndsWith(TEXT("_v7")) && SpaceShips::Has(TEXT("shrike_v7")))
		{
			return TEXT("shrike_v7");
		}
		if (Carrier.Id.EndsWith(TEXT("_v6")) && SpaceShips::Has(TEXT("shrike_v6")))
		{
			return TEXT("shrike_v6");
		}
		return TEXT("shrike");
	}

	FString PickVisitorClassId(const ESpaceFaction Whose, const ASpaceShip::FPad& Pad)
	{
		TArray<FString> Candidates;
		const auto TryAdd = [&Candidates, &Pad](const TCHAR* Id, const int32 Weight = 1)
		{
			if (!SpaceShips::Has(Id))
			{
				return;
			}
			const FSpaceShipClass& Kind = SpaceShips::Class(Id);
			const double LengthM = Kind.HullHalfM.X * 2.0;
			const double BeamM = Kind.HullHalfM.Y * 2.0;
			const bool bFits = LengthM <= Pad.SizeM + 14.0
				|| (IsCapitalBerthPad(Pad) && BeamM <= Pad.SizeM + 18.0 && LengthM <= 180.0);
			if (bFits)
			{
				for (int32 i = 0; i < Weight; ++i)
				{
					Candidates.Add(Id);
				}
			}
		};

		// Prefer the full 8-ship V7 bespoke fleet, weighted by faction doctrine & pad size.
		if (Whose == ESpaceFaction::Concord)
		{
			TryAdd(TEXT("shrike_v7"), 3);
			TryAdd(TEXT("kestrel_v7"), 2);
			TryAdd(TEXT("nightjar_v7"), 2);
			TryAdd(TEXT("halcyon_v7"), 2);
			TryAdd(TEXT("bastion_v7"), 1);
			TryAdd(TEXT("wyvern_v7"), 1);
		}
		else if (Whose == ESpaceFaction::Guild)
		{
			TryAdd(TEXT("foundry_v7"), 3);
			TryAdd(TEXT("sovereign_v7"), 2);
			TryAdd(TEXT("wyvern_v7"), 2);
			TryAdd(TEXT("halcyon_v7"), 1);
			TryAdd(TEXT("kestrel_v7"), 1);
		}
		else if (Whose == ESpaceFaction::Combine)
		{
			TryAdd(TEXT("wyvern_v7"), 2);
			TryAdd(TEXT("halcyon_v7"), 2);
			TryAdd(TEXT("sovereign_v7"), 2);
			TryAdd(TEXT("foundry_v7"), 2);
			TryAdd(TEXT("nightjar_v7"), 1);
			TryAdd(TEXT("shrike_v7"), 1);
		}
		else
		{
			TryAdd(TEXT("wyvern_v7"), 3);
			TryAdd(TEXT("kestrel_v7"), 2);
			TryAdd(TEXT("sovereign_v7"), 2);
			TryAdd(TEXT("halcyon_v7"), 1);
			TryAdd(TEXT("nightjar_v7"), 1);
			TryAdd(TEXT("foundry_v7"), 1);
			TryAdd(TEXT("shrike_v7"), 1);
		}

		if (!Candidates.IsEmpty())
		{
			return Candidates[FMath::RandRange(0, Candidates.Num() - 1)];
		}
		// Fallback for stripped builds without V7 reports.
		return Whose == ESpaceFaction::Concord && FMath::FRand() < 0.5 ? FString(TEXT("shrike"))
			: Pad.SizeM >= 60.0 && FMath::FRand() < 0.4 ? FString(TEXT("halcyon")) : FString(TEXT("wyvern"));
	}

	ESpaceFaction DefaultFactionForServicePlace(const FString& Name, const FString& What)
	{
		const FString Text = (Name + TEXT(" ") + What).ToUpper();
		if (Text.Contains(TEXT("CITADEL")) || Text.Contains(TEXT("FORT")) || Text.Contains(TEXT("GARRISON"))
			|| Text.Contains(TEXT("BASTION")) || Text.Contains(TEXT("VANGUARD")) || Text.Contains(TEXT("BASE")))
		{
			return ESpaceFaction::Concord;
		}
		if (Text.Contains(TEXT("MINE")) || Text.Contains(TEXT("QUARRY")) || Text.Contains(TEXT("REFINERY"))
			|| Text.Contains(TEXT("SMELTER")) || Text.Contains(TEXT("FOUNDRY")) || Text.Contains(TEXT("CRYO"))
			|| Text.Contains(TEXT("DRILL")) || Text.Contains(TEXT("ORE")))
		{
			return ESpaceFaction::Guild;
		}
		if (Text.Contains(TEXT("MOS KARRAN")) || Text.Contains(TEXT("SKYPORT")) || Text.Contains(TEXT("STARPORT"))
			|| Text.Contains(TEXT("TERMINAL")) || Text.Contains(TEXT("CAPITAL")) || Text.Contains(TEXT("PORT")))
		{
			return ESpaceFaction::Combine;
		}
		return ESpaceFaction::Freeholders;
	}

	void BuildServiceMarketStocks(const FString& Name, const FString& What, FSpaceStock (&OutStocks)[static_cast<int32>(ESpaceGood::Count)])
	{
		constexpr int32 GoodCount = static_cast<int32>(ESpaceGood::Count);
		struct FStockSeed { double Target; double Flow; };
		static const FStockSeed CitySeed[GoodCount] = {
			{84, -9}, {56, -5}, {28, 2.5}, {36, 3.0}, {32, 2.5}, {40, -3.0}, {22, -1.5}, {12, -1.0}, {30, -2.5}, {20, 1.5}};
		static const FStockSeed IndustrialSeed[GoodCount] = {
			{18, -2.0}, {28, 2.5}, {10, -1.0}, {16, -1.2}, {10, -0.8}, {32, 2.5}, {44, 3.5}, {14, 1.2}, {34, 3.0}, {6, -0.5}};
		static const FStockSeed OutpostSeed[GoodCount] = {
			{48, 6.0}, {28, 1.5}, {10, -0.8}, {14, -1.0}, {8, -0.6}, {18, -1.2}, {10, 0.5}, {0, 0.0}, {10, -0.5}, {6, -0.4}};

		const FString Text = (Name + TEXT(" ") + What).ToUpper();
		const FStockSeed* Plan = (Text.Contains(TEXT("MOS KARRAN")) || Text.Contains(TEXT("CAPITAL")) || Text.Contains(TEXT("SKYPORT")) || Text.Contains(TEXT("STARPORT")))
			? CitySeed
			: (Text.Contains(TEXT("MINE")) || Text.Contains(TEXT("QUARRY")) || Text.Contains(TEXT("REFINERY")) || Text.Contains(TEXT("SMELTER")) || Text.Contains(TEXT("CRYO")))
				? IndustrialSeed
				: OutpostSeed;

		for (int32 Index = 0; Index < GoodCount; ++Index)
		{
			OutStocks[Index].Target = Plan[Index].Target;
			OutStocks[Index].Flow = Plan[Index].Flow;
			const double RestScale = Plan[Index].Flow > 0.0 ? 1.5 : Plan[Index].Flow < 0.0 ? 0.6 : 1.0;
			OutStocks[Index].Stock = Plan[Index].Target * RestScale;
		}
	}
}

bool ASpaceGameMode::IsMenuOpen(const UObject* WorldContext)
{
	const UWorld* World = WorldContext ? WorldContext->GetWorld() : nullptr;
	const ASpaceGameMode* Game = World ? World->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	return Game && Game->MenuStack.IsOpen();
}

FString ASpaceGameMode::BooksStatus() const
{
	return FString::Printf(TEXT("%s    hold %d/%d t"), *Cr(Economy.Credits()), Economy.HoldUsed(), Economy.HoldSize());
}

void ASpaceGameMode::Announce(const FString& Words)
{
	if (!Words.IsEmpty())
	{
		// (No banner: it is kept in the log, and shown only if it answers a key just pressed. The text stays for the self-tests.)
		BannerText = Words;
		static const bool bPriorBanner = FParse::Param(FCommandLine::Get(), TEXT("PriorFootHud"));
		BannerUntil = bPriorBanner ? GetWorld()->GetTimeSeconds() + 6.0 : 0.0;
		SpaceLog::Note(*this, Words);
		UE_LOG(LogTemp, Display, TEXT("[books] %s"), *Words);
	}
}

double ASpaceGameMode::BannerFresh() const
{
	return BannerText.IsEmpty() ? 0.0 : FMath::Clamp((BannerUntil - GetWorld()->GetTimeSeconds()) / 0.8, 0.0, 1.0);
}

// --- lumenite on Cinder -------------------------------------------------------------------------

void ASpaceGameMode::TickOutcrops(const float DeltaSeconds)
{
	OutcropClock -= DeltaSeconds;
	if (OutcropClock > 0.0 || !CinderPlanet)
	{
		return;
	}
	OutcropClock = 1.5;
	// Round whoever is there to see them: the pilot on foot, or the ship low over the ground.
	const AActor* Eye = Ship && Ship->HasPilot() ? static_cast<const AActor*>(Ship.Get()) : static_cast<const AActor*>(Walker.Get());
	const bool bThere = Eye && BodyAt(Eye->GetActorLocation()) == CinderPlanet && CinderPlanet->HeightAboveGroundM(Eye->GetActorLocation()) < 2500.0;
	const planet::Vec3d HereM = bThere ? CinderPlanet->ToPlanetM(Eye->GetActorLocation()) : planet::Vec3d(0.0, 0.0, 0.0);
	// The ground is cut into blocks 420 m on a side (blocks of space, of which those the ground runs through
	// count); about one in three has a clump, somewhere in it, the same every time.
	constexpr double BlockM = 420.0;
	constexpr int32 Reach = 4;
	TSet<int64> Wanted;
	if (bThere)
	{
		const double Radius = CinderPlanet->Terrain().radiusM();
		const int64 X0 = FMath::FloorToInt64(HereM.x / BlockM);
		const int64 Y0 = FMath::FloorToInt64(HereM.y / BlockM);
		const int64 Z0 = FMath::FloorToInt64(HereM.z / BlockM);
		for (int64 X = X0 - Reach; X <= X0 + Reach; ++X)
		{
			for (int64 Y = Y0 - Reach; Y <= Y0 + Reach; ++Y)
			{
				for (int64 Z = Z0 - Reach; Z <= Z0 + Reach; ++Z)
				{
					const uint32 Seed = HashCombineFast(HashCombineFast(GetTypeHash(X), GetTypeHash(Y)), GetTypeHash(Z));
					if (Seed % 3 != 0)
					{
						continue;
					}
					FRandomStream Dice(static_cast<int32>(Seed));
					const planet::Vec3d InBlock((static_cast<double>(X) + Dice.FRand()) * BlockM, (static_cast<double>(Y) + Dice.FRand()) * BlockM, (static_cast<double>(Z) + Dice.FRand()) * BlockM);
					const planet::Vec3d Dir = planet::normalized(InBlock);
					const double GroundM = Radius + CinderPlanet->Terrain().heightAt(Dir);
					// (Only where the ground really passes through the block, and not on a slope nothing would stand on.)
					if (FMath::Abs(planet::length(InBlock) - GroundM) > BlockM * 0.5 || planet::length(Dir * GroundM - HereM) > BlockM * Reach
						|| CinderPlanet->Terrain().slopeDegAt(Dir, 12.0) > 24.0)
					{
						continue;
					}
					const int64 Key = (X & 0x1FFFFF) | ((Y & 0x1FFFFF) << 21) | ((Z & 0x1FFFFF) << 42);
					if (OutcropsCut.Contains(Key))
					{
						continue;
					}
					Wanted.Add(Key);
					if (!Outcrops.Contains(Key))
					{
						const FVector At = CinderPlanet->FromPlanetM(Dir * (GroundM - 0.15));
						const FVector Up = CinderPlanet->UpAt(At);
						ASpaceOutcrop* Clump = GetWorld()->SpawnActor<ASpaceOutcrop>(At, FRotationMatrix::MakeFromZX(Up, FVector::CrossProduct(Up, FVector(0.3, 0.5, 0.8)).GetSafeNormal()).Rotator());
						Clump->Cell = Key;
						Clump->Fit(Seed);
						Outcrops.Add(Key, Clump);
					}
				}
			}
		}
	}
	for (auto Each = Outcrops.CreateIterator(); Each; ++Each)
	{
		if (!Wanted.Contains(Each.Key()))
		{
			if (IsValid(Each.Value()))
			{
				Each.Value()->Destroy();
			}
			Each.RemoveCurrent();
		}
	}
}

ASpaceOutcrop* ASpaceGameMode::OutcropNear(const FVector& WorldCm, const double ReachCm) const
{
	ASpaceOutcrop* Best = nullptr;
	double BestSq = FMath::Square(ReachCm);
	for (const TPair<int64, TObjectPtr<ASpaceOutcrop>>& Each : Outcrops)
	{
		const double Sq = IsValid(Each.Value) ? FVector::DistSquared(Each.Value->GetActorLocation(), WorldCm) : 1.0e30;
		if (Sq < BestSq && Each.Value->ShardsLeft() > 0)
		{
			BestSq = Sq;
			Best = Each.Value;
		}
	}
	return Best;
}

int32 ASpaceGameMode::HoldNear(const int32 Place) const
{
	// What happens anywhere about the home world tells on Fallow; about the giant, on the Anchorage.
	switch (Place)
	{
	case FSpaceSystem::Home: case FSpaceSystem::Outpost: case FSpaceSystem::Shoals: case FSpaceSystem::Station: case FSpaceSystem::Meridian: case FSpaceSystem::Camp:
		return FSpaceSystem::Outpost;
	case FSpaceSystem::Giant: case FSpaceSystem::Anchorage: case FSpaceSystem::Rings: case FSpaceSystem::Hale:
		return FSpaceSystem::Anchorage;
	default:
		return -1;
	}
}

void ASpaceGameMode::TickHolds()
{
	for (const int32 Place : Factions.TakeChanges())
	{
		const FSpaceHold* Held = Factions.Hold(Place);
		const ESpaceFaction Now = Factions.Owner(Place);
		const TCHAR* New = FSpaceFactions::Info(Now).Name;
		const TCHAR* Old = Held ? FSpaceFactions::Info(Held->Rival).Name : TEXT("old owners");
		Rumour(FString::Printf(TEXT("%s has changed hands. The %s are out, and the %s have put their own people in."), *Spoken(Place), Old, New), Place);
		Announce(FString::Printf(TEXT("%s NOW BELONGS TO THE %s"), *System.Place(Place).Name, *FString(New).ToUpper()));
		if (ASpaceSite* Site = SiteOf(Place))
		{
			Site->Repopulate(&Factions);
		}
	}
	for (const int32 Place : Factions.TakeShifts())
	{
		const FSpaceHold* Held = Factions.Hold(Place);
		if (!Held)
		{
			continue;
		}
		const TCHAR* Owner = FSpaceFactions::Info(Factions.Owner(Place)).Name;
		const TCHAR* Rival = FSpaceFactions::Info(Held->Rival).Name;
		const FString Grip = FSpaceFactions::GripName(Held->Grip);
		Rumour(Grip == TEXT("firm") ? FString::Printf(TEXT("The %s have %s well in hand again."), Owner, *Spoken(Place))
			: Grip == TEXT("uneasy") ? FString::Printf(TEXT("Things are uneasy at %s. The %s are counting their friends."), *Spoken(Place), Owner)
			: Grip == TEXT("shaky") ? FString::Printf(TEXT("The %s' hold on %s is shaky, and the %s have been seen measuring the place."), Owner, *Spoken(Place), Rival)
			: FString::Printf(TEXT("%s is slipping away from the %s. The %s only have to wait."), *Spoken(Place), Owner, Rival), Place);
	}
}

void ASpaceGameMode::Rumour(const FString& Line, const int32 Place, const bool bPlayers)
{
	Factions.Report(Line, Economy.Now(), Place, bPlayers);
}

FString ASpaceGameMode::Spoken(const int32 Place) const
{
	FString Name = Place >= 0 && Place < FSpaceSystem::Count ? System.Place(Place).Name : Place >= FSpaceSystem::Count && Sim.IsBuilt() ? Sim.PlaceName(Place) : FString();
	if (Name.IsEmpty() || !Name.Equals(Name.ToUpper(), ESearchCase::CaseSensitive))
	{
		return Name;
	}
	bool bStart = true;
	for (TCHAR& Letter : Name)
	{
		Letter = bStart ? FChar::ToUpper(Letter) : FChar::ToLower(Letter);
		bStart = FChar::IsWhitespace(Letter);
	}
	return Name;
}

FString ASpaceGameMode::PlaceNear(const FVector& WorldCm, int32* OutPlace) const
{
	const planet::Vec3d AtM = PlanetUnreal::ToPlanetPosition(WorldCm);
	int32 Best = -1;
	double BestM = 1.0e30;
	for (int32 Place = 0; Place < FSpaceSystem::Count; ++Place)
	{
		const FSpacePlace& Each = System.Place(Place);
		// (Not the sun, nor the pilot's own mark on the map; and a world counts from its ground, not its middle.)
		if (!Each.bExists || Place == FSpaceSystem::Sun || Place == FSpaceSystem::Mark)
		{
			continue;
		}
		const double Far = FMath::Max(planet::length(Each.CentreM - AtM) - Each.RadiusM, 0.0);
		if (Far < BestM)
		{
			BestM = Far;
			Best = Place;
		}
	}
	if (OutPlace)
	{
		*OutPlace = Best;
	}
	return Best >= 0 ? Spoken(Best) : FString(TEXT("the deep"));
}

// --- people -----------------------------------------------------------------------------------

void ASpaceGameMode::PersonHurt(const int32 PersonId, const bool bKilled)
{
	FSpacePerson* Who = Factions.Person(PersonId);
	if (!Who)
	{
		return;
	}
	if (bKilled)
	{
		const ESpaceFaction Theirs = Who->Faction;
		// (Who they were, before the factions reckon with it: a place may change hands over a death, and its people with it.)
		const FString Dead = Who->Name;
		const bool bLed = Who->bLeader;
		Factions.Killed(PersonId, true);
		// People talk.
		const FString Where = Who->Place >= 0 && System.Place(Who->Place).bExists ? Spoken(Who->Place) : FString();
		if (bLed && Theirs < ESpaceFaction::Count)
		{
			Rumour(FString::Printf(TEXT("%s, who led the %s%s, has been shot dead."), *Dead, FSpaceFactions::Info(Theirs).Name, Where.IsEmpty() ? TEXT("") : *(TEXT(" at ") + Where)), Who->Place, true);
		}
		else if (Theirs != ESpaceFaction::Kites && Theirs < ESpaceFaction::Count && !Where.IsEmpty())
		{
			Rumour(FString::Printf(TEXT("%s of the %s was killed at %s, and nobody has been taken for it."), *Dead, FSpaceFactions::Info(Theirs).Name, *Where), Who->Place, true);
		}
		// A raider dead is a favour to everyone they prey on (the factions' ties see to that); a
		// taken bounty on the camp is counted where the camp is kept.
		if (Theirs == ESpaceFaction::Kites || (Theirs < ESpaceFaction::Count && Sim.IsBuilt() && Sim.IsPirate(Theirs)))
		{
			RaidKills += RaidPlace >= 0 ? 1 : 0;
			// (There is a standing bounty on every raider's head, paid by the ports they prey on.)
			Economy.Pay(120);
			Announce(FString::Printf(TEXT("%s IS DOWN: BOUNTY +120 cr. SEARCH THEM FOR WHAT THEY CARRIED"), *Who->Name.ToUpper()));
		}
	}
	else
	{
		Factions.Attacked(Who->Faction);
	}
	Announce(Factions.TakeNews());
}

TArray<ASpaceNpc*> ASpaceGameMode::Followers() const
{
	TArray<ASpaceNpc*> Out;
	for (const TPair<FString, TObjectPtr<ASpaceNpc>>& Each : CrewAboard)
	{
		if (IsValid(Each.Value) && !Each.Value->IsDead() && (Each.Value->IsOutWithPlayer() || Each.Value->Order() != ASpaceNpc::EOrder::Post))
		{
			Out.Add(Each.Value);
		}
	}
	return Out;
}

void ASpaceGameMode::Noise(const FVector& AtCm, AActor* By, const double RangeCm)
{
	for (TActorIterator<ASpaceNpc> It(GetWorld()); It; ++It)
	{
		if (*It != By && FVector::DistSquared(It->GetActorLocation(), AtCm) < FMath::Square(RangeCm))
		{
			It->Warn(AtCm, By);
		}
	}
}

int32 ASpaceGameMode::StartGroundRaid(ASpaceSite* Where, const int32 Count)
{
	if (!Where)
	{
		return 0;
	}
	FRaidAt At;
	At.Place = Where->PlaceIndex();
	At.Middle = Where->GetActorLocation();
	At.Up = Where->GetActorUpVector();
	At.Gate = Where->Gate();
	At.Ahead = Where->GetActorForwardVector();
	At.Spots = Where->NavNodes();
	At.Site = Where;
	for (AActor* Each : Where->Folk())
	{
		const ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
		At.OnWatch += Npc && Npc->IsFighter() && !Npc->IsDead() ? 1 : 0;
	}
	return StartRaid(At, Count, ESpaceFaction::Kites);
}

int32 ASpaceGameMode::StartGreyboxRaid(const ASpaceGreybox* Where, const int32 Count, const ESpaceFaction Clan)
{
	if (!Where || Where->IsStation())
	{
		return 0;
	}
	FRaidAt At;
	At.Place = Where->Place();
	At.Middle = Where->GetActorLocation();
	At.Up = Where->UpVector();
	At.Gate = Where->Gate();
	At.Ahead = Where->GetActorForwardVector();
	At.Spots = Where->WatchSpots();
	At.Body = Where->Body();
	return StartRaid(At, Count, Clan);
}

int32 ASpaceGameMode::StartRaid(const FRaidAt& Where, const int32 Count, const ESpaceFaction Clan)
{
	if (ASpaceNpc::AreNpcsDisabled())
	{
		return 0;
	}
	APlanetActor* Body = Where.Body ? Where.Body : Planet.Get();
	if (!Body || RaidPlace >= 0)
	{
		return 0;
	}
	const FVector Up = Where.Up;
	const FVector Gate = Where.Gate;
	const FVector Out = (Gate - Where.Middle - Up * FVector::DotProduct(Gate - Where.Middle, Up)).GetSafeNormal(UE_SMALL_NUMBER, Where.Ahead);
	const FString Who = Clan == ESpaceFaction::Kites ? FString(TEXT("Red Kites")) : FString(FSpaceFactions::Info(Clan).Name);
	Rumour(FString::Printf(TEXT("%s came at %s on foot, out of the open country."), *Who, *Spoken(Where.Place)), Where.Place);
	++RaidRound;
	RaidFolk.Reset();
	RaidWatch.Reset();
	RaidClan = Clan;
	bRaidBroken = false;
	bWatchBroken = false;
	RaidTaken = 0;
	RaidNerveFrom = 0;
	PutRaidersDown(Where, Count, Clan, 0);
	// The watch turns out: those off duty take up arms beside those on it.
	const ESpaceFaction Owner = Factions.Owner(Where.Place);
	const TArray<FVector>& Nodes = Where.Spots;
	for (int32 Index = 0; Index < FMath::Clamp(Count - Where.OnWatch + 1, 1, 4) && Owner < ESpaceFaction::Count && Nodes.Num() > 0; ++Index)
	{
		const uint32 Seed = 5000 + Index + 53 * RaidRound;
		const FVector At = Where.Site ? Nodes[(Seed * 2654435761u >> 9) % Nodes.Num()] : Nodes[Index % Nodes.Num()];
		ASpaceNpc* Guard = GetWorld()->SpawnActor<ASpaceNpc>();
		Guard->Stand(TEXT("guard"), Seed, At, Out, Up, Where.Place);
		FSpacePerson& Person = Factions.Stranger(Owner, 1 + Index % 2, TEXT("guard"), TEXT("guard"), Seed);
		Person.Place = Where.Place;
		Guard->Bind(Person.Id, Person.Name, Factions.RankName(Person));
		if (Where.Site)
		{
			Guard->Settle(Where.Site, -1, false);
		}
		else
		{
			Guard->Arm(Battle, Body, Seed);
		}
		Guard->Warn(Gate + Out * 4000.0, nullptr);
		RaidWatch.Add(Guard);
	}
	RaidPlace = Where.Place;
	RaidKills = 0;
	RaidFor = 0.0;
	SpaceLog::Alarm(*this, FString::Printf(TEXT("RAIDERS ARE COMING IN ON %s ON FOOT: THE WATCH IS TURNING OUT"), *Spoken(RaidPlace).ToUpper()));
	return RaidFolk.Num();
}

void ASpaceGameMode::PutRaidersDown(const FRaidAt& Where, const int32 Count, const ESpaceFaction Clan, const int32 First)
{
	APlanetActor* Body = Where.Body ? Where.Body : Planet.Get();
	if (!Body)
	{
		return;
	}
	const planet::TerrainModel& Terrain = Body->Terrain();
	const double Radius = Terrain.radiusM();
	const FVector Up = Where.Up;
	const FVector Gate = Where.Gate;
	const FVector Out = (Gate - Where.Middle - Up * FVector::DotProduct(Gate - Where.Middle, Up)).GetSafeNormal(UE_SMALL_NUMBER, Where.Ahead);
	const FVector Across = FVector::CrossProduct(Up, Out);
	static const TCHAR* Looks[] = {TEXT("worker"), TEXT("traveller"), TEXT("guard"), TEXT("trader"), TEXT("bartender")};
	for (int32 Index = 0; Index < Count; ++Index)
	{
		// Out beyond the way in, in a loose line, coming on.
		const FVector At = Gate + Out * (5200.0 + 700.0 * (Index % 2)) + Across * (Index - (Count - 1) * 0.5) * 650.0;
		const planet::Vec3d Dir = planet::normalized(Body->ToPlanetM(At));
		const FVector Floor = Body->FromPlanetM(Dir * (Radius + FMath::Max(Terrain.heightAt(Dir), 0.0)));
		const uint32 Seed = 3000 + First + Index + 41 * RaidRound;
		ASpaceNpc* Raider = GetWorld()->SpawnActor<ASpaceNpc>();
		Raider->Stand(Looks[(First + Index) % 5], Seed, Floor, -Out, Body->UpAt(Floor), -1);
		Raider->Arm(Battle, Body, Seed);
		FSpacePerson& Person = Factions.Stranger(Clan, First + Index == 0 ? 3 : 1 + Index % 2, TEXT("raider"), Looks[(First + Index) % 5], Seed);
		Raider->Bind(Person.Id, Person.Name, Factions.RankName(Person));
		Raider->March(Gate + (Where.Middle - Gate) * 0.45 + Across * (Index - (Count - 1) * 0.5) * 500.0);
		RaidFolk.Add(Raider);
	}
}

int32 ASpaceGameMode::ReinforceRaid(const FRaidAt& Where, const int32 Count, const ESpaceFaction Clan)
{
	if (RaidPlace != Where.Place || RaidPlace < 0)
	{
		return 0;
	}
	const int32 Before = RaidFolk.Num();
	if (bRaidBroken)
	{
		// (The first broken: these are fresh, with a nerve of their own.)
		bRaidBroken = false;
		RaidNerveFrom = Before;
	}
	PutRaidersDown(Where, Count, Clan, Before);
	return RaidFolk.Num() - Before;
}

void ASpaceGameMode::TickTraffic(const float DeltaSeconds)
{
	if (!Ship)
	{
		return;
	}
	// Prune departed or far-away ambient corridor traffic ships.
	AmbientTraffic.RemoveAllSwap([this](const TObjectPtr<ASpaceVisitor>& Entry)
	{
		if (!IsValid(Entry) || Entry->IsGone())
		{
			return true;
		}
		if (Ship && FVector::Dist(Ship->GetActorLocation(), Entry->GetActorLocation()) > 1600000.0)
		{
			Entry->Destroy();
			return true;
		}
		return false;
	});

	if (Visitor && (!IsValid(Visitor) || Visitor->IsGone()))
	{
		// Gone: its pad is free again.
		Ship->SetPadTaken(Visitor->Pad().CentreCm, false);
		Visitor = nullptr;
		bVisitorDown = false;
		TrafficClock = 60.0 + FMath::FRand() * 120.0;
	}
	if (Visitor)
	{
		if (Visitor->IsDown() && !bVisitorDown)
		{
			bVisitorDown = true;
			if (Walker && FVector::Dist(Walker->GetActorLocation(), Visitor->GetActorLocation()) < 40000.0)
			{
				Announce(FString::Printf(TEXT("%s IS DOWN ON %s"), *Visitor->Name().ToUpper(), *Visitor->Pad().Name.ToUpper().Replace(TEXT("_"), TEXT(" "))));
			}
		}
		// Left behind by the player: it goes about its business unseen.
		if (FVector::Dist(Ship->GetActorLocation(), Visitor->GetActorLocation()) > 1500000.0)
		{
			Ship->SetPadTaken(Visitor->Pad().CentreCm, false);
			Visitor->Destroy();
			Visitor = nullptr;
			bVisitorDown = false;
		}
	}
	// The port the player is at or near (within three kilometres), if it has at least one pad.
	ASpaceSite* Port = nullptr;
	double PortCm = 300000.0;
	auto CheckPort = [&](ASpaceSite* Site)
	{
		if (IsValid(Site) && !Site->IsHidden() && Site->Pads().Num() >= 1)
		{
			const double DistCm = FVector::Dist(Site->GetActorLocation(), Ship->GetActorLocation());
			if (DistCm < PortCm)
			{
				Port = Site;
				PortCm = DistCm;
			}
		}
	};
	for (ASpaceSite* Site : {Outpost.Get(), Station.Get(), Anchorage.Get(), City.Get(), Base.Get(), Claim.Get()})
	{
		CheckPort(Site);
	}
	for (const TObjectPtr<ASpaceSite>& Extra : HelionExtraSites)
	{
		CheckPort(Extra.Get());
	}
	for (const TObjectPtr<ASpaceSite>& Streamed : ArdenStreamedActors)
	{
		CheckPort(Streamed.Get());
	}

	// Keep 2-3 live moving AI traffic ships cruising overhead approach/departure corridors above cities & ports.
	if (Port && !bScripted && AmbientTraffic.Num() < 3)
	{
		AmbientTrafficClock -= DeltaSeconds;
		if (AmbientTrafficClock <= 0.0)
		{
			SpawnAmbientTrafficOver(Port);
			AmbientTrafficClock = 14.0 + FMath::FRand() * 14.0;
		}
	}

	if (Visitor || !Port || Port->Pads().Num() < 2)
	{
		return;
	}
	TrafficClock -= !bScripted ? DeltaSeconds : 0.0;
	if (TrafficClock > 0.0)
	{
		return;
	}
	TrafficClock = 20.0;
	CallVisitorTo(Port);
}

bool ASpaceGameMode::SpawnAmbientTrafficOver(ASpaceSite* Port)
{
	if (!Port || !GetWorld() || AmbientTraffic.Num() >= 3)
	{
		return false;
	}
	const FVector SiteOrigin = Port->GetActorLocation();
	const FVector Up = Port->GetActorUpVector().GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	const FVector Fwd = Port->GetActorForwardVector().GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	const FVector Right = FVector::CrossProduct(Up, Fwd).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);

	const int32 LaneIdx = AmbientTrafficSeq++;
	static const TCHAR* CorridorClasses[] = {
		TEXT("wyvern_v7"), TEXT("shrike_v7"), TEXT("kestrel_v7"), TEXT("halcyon_v7"), TEXT("nightjar_v7")
	};
	static const ESpaceFaction CorridorFactions[] = {
		ESpaceFaction::Concord, ESpaceFaction::Freeholders, ESpaceFaction::Guild, ESpaceFaction::Combine
	};
	const FString ClassId = CorridorClasses[LaneIdx % 5];
	const ESpaceFaction Side = CorridorFactions[LaneIdx % 4];

	// High skyline-clearing corridors (160..320 m on open-air cities/outposts, staggered laterally so lanes never collide).
	double ClearBaseCm = 18000.0;
	if (!Port->Pads().IsEmpty() && Port->Pads()[0].ClearM > 0.0)
	{
		const double EffClearM = Port->Pads()[0].ClearM;
		if (EffClearM < 45.0)
		{
			// Enclosed orbital station: fly external approach lane outside station hull.
			ClearBaseCm = 14000.0;
		}
		else
		{
			ClearBaseCm = FMath::Clamp(EffClearM * 100.0 * 1.15, 16000.0, 32000.0);
		}
	}

	const double LaneSign = (LaneIdx % 2 == 0) ? 1.0 : -1.0;
	const double LateralCm = ((LaneIdx % 3) - 1) * 18000.0 + LaneSign * 7500.0;
	const double AltCm = ClearBaseCm + static_cast<double>(LaneIdx % 3) * 4500.0;

	TArray<FVector> Waypoints;
	Waypoints.Reserve(4);
	Waypoints.Add(SiteOrigin - Fwd * (110000.0 * LaneSign) + Right * (LateralCm - 12000.0) + Up * (AltCm + 14000.0));
	Waypoints.Add(SiteOrigin - Fwd * (28000.0 * LaneSign) + Right * LateralCm + Up * AltCm);
	Waypoints.Add(SiteOrigin + Fwd * (34000.0 * LaneSign) + Right * (LateralCm + 9000.0) + Up * (AltCm + 3500.0));
	Waypoints.Add(SiteOrigin + Fwd * (120000.0 * LaneSign) + Right * (LateralCm + 22000.0) + Up * (AltCm + 24000.0));

	ASpaceVisitor* TrafficShip = GetWorld()->SpawnActor<ASpaceVisitor>(Waypoints[0], FRotator::ZeroRotator);
	if (!TrafficShip)
	{
		return false;
	}
	const double SpeedCm = 4200.0 + static_cast<double>(LaneIdx % 3) * 1400.0;
	TrafficShip->FlyCorridor(ClassId, Side, Waypoints, Up, SpeedCm, false);
	AmbientTraffic.Add(TrafficShip);
	return true;
}

bool ASpaceGameMode::CallVisitorTo(ASpaceSite* Port)
{
	if (!Port || !Ship || Visitor)
	{
		return false;
	}
	// A pad the player's ship is not on or over; the biggest ships only where they fit.
	const ASpaceShip::FPad* Free = nullptr;
	for (const ASpaceShip::FPad& Pad : Port->Pads())
	{
		const bool bPlayers = Ship->HoldsPad(Pad.CentreCm)
			|| FVector::Dist(Ship->GetActorLocation(), Pad.CentreCm) < Pad.SizeM * 50.0 + 2500.0;
		if (!bPlayers && (!Free || FMath::RandBool()))
		{
			Free = &Pad;
		}
	}
	if (!Free)
	{
		return false;
	}
	const ESpaceFaction Owner = Factions.Owner(Port->PlaceIndex());
	static const ESpaceFaction Carriers[] = {ESpaceFaction::Combine, ESpaceFaction::Freeholders, ESpaceFaction::Guild, ESpaceFaction::Concord};
	const ESpaceFaction Whose = FMath::FRand() < 0.55 && Owner < ESpaceFaction::Count ? Owner : Carriers[FMath::RandRange(0, 3)];
	const FString ClassId = PickVisitorClassId(Whose, *Free);
	// In from the port's own approach if it gives one, else from up and out beyond the pad's nose.
	FVector From, Face;
	if (!Port->Approach(From, Face))
	{
		From = Free->CentreCm - Free->Nose * 160000.0 + Free->Up * 50000.0;
	}
	From += Free->Up * 12000.0 + FVector::CrossProduct(Free->Up, Free->Nose) * FMath::FRandRange(-30000.0, 30000.0);
	Visitor = GetWorld()->SpawnActor<ASpaceVisitor>(From, FRotator::ZeroRotator);
	Visitor->Call(ClassId, Whose, *Free, From, 70.0 + FMath::FRand() * 110.0);
	Ship->SetPadTaken(Free->CentreCm, true);
	bVisitorDown = false;
	return true;
}

void ASpaceGameMode::TickRaid(const float DeltaSeconds)
{
	if (RaidPlace < 0)
	{
		// Now and then, while the pilot is on foot at a place on the ground that raiders prey on.
		// (In Helion, Fallow and Meridian, the Kites' prey; elsewhere, a port on the ground of a system where a pirate clan
		// is about, not its own.)
		const int32 Docked = DockedPlace();
		const ASpaceGreybox* Box = nullptr;
		for (const ASpaceGreybox* Each : Greyboxes)
		{
			Box = Each && Each->Place() == Docked && Docked >= 0 && !Each->IsStation() ? Each : Box;
		}
		const ESpaceFaction Clan = Box && Sim.IsBuilt() ? Sim.PirateClanIn(StarHere()) : ESpaceFaction::None;
		const bool bPrey = IsHomeSystem() ? (Docked == FSpaceSystem::Outpost || Docked == FSpaceSystem::Meridian) : Clan < ESpaceFaction::Count && Factions.Owner(Docked) != Clan;
		const bool bHere = !bScripted && Walker && Ship && !Ship->HasPilot() && !Walker->IsAboard() && bPrey;
		RaidClock -= bHere ? DeltaSeconds : 0.0;
		if (bHere && RaidClock <= 0.0)
		{
			RaidClock = 700.0 + FMath::FRand() * 700.0;
			if (IsHomeSystem())
			{
				StartGroundRaid(SiteOf(Docked), 3 + FMath::RandRange(0, 1));
			}
			else
			{
				StartGreyboxRaid(Box, 3 + FMath::RandRange(0, 1), Clan);
			}
		}
		return;
	}
	// (Gone from the system it is in: it is over, as far as the player can tell.)
	RaidFor += LocalIndexOf(RaidPlace) < 0 ? 1.0e6 : DeltaSeconds;
	TickRaidNerve(DeltaSeconds);
	// (Those who gave themselves up are out of it: the watch has them.)
	int32 Left = 0;
	for (const TObjectPtr<ASpaceNpc>& Each : RaidFolk)
	{
		Left += IsValid(Each) && !Each->IsDead() && !Each->HasGivenUp() ? 1 : 0;
	}
	if (Left > 0 && RaidFor < 600.0)
	{
		return;
	}
	// Over, one way or the other: the place remembers who stood with it.
	const ESpaceFaction Owner = Factions.Owner(RaidPlace);
	Factions.Press(RaidPlace, Left > 0 ? -12.0 : 6.0 + 2.0 * RaidKills);
	const FString Clan = RaidClan == ESpaceFaction::Kites ? FString(TEXT("Kite")) : FString(FSpaceFactions::Info(RaidClan).Short);
	Rumour(Left > 0 ? FString::Printf(TEXT("%s raiders walked into %s and walked out again when they were ready."), *Clan, *Spoken(RaidPlace))
		: RaidTaken > 0 ? FString::Printf(TEXT("The watch at %s broke a %s raid on the ground and took %d of them alive."), *Spoken(RaidPlace), *Clan, RaidTaken)
		: RaidKills > 0 ? FString::Printf(TEXT("The watch at %s beat off a %s raid, and a pilot off the pad shot %d of them."), *Spoken(RaidPlace), *Clan, RaidKills)
		: FString::Printf(TEXT("The watch at %s beat off a %s raid on the ground."), *Spoken(RaidPlace), *Clan), RaidPlace, RaidKills > 0);
	Announce(Left == 0 ? FString::Printf(TEXT("THE RAID ON %s IS BEATEN OFF%s"), *Spoken(RaidPlace).ToUpper(), RaidKills > 0 ? *FString::Printf(TEXT(": %d OF THEM WERE YOURS"), RaidKills) : TEXT(""))
		: FString::Printf(TEXT("THE RAIDERS HAVE DRAWN OFF FROM %s"), *Spoken(RaidPlace).ToUpper()));
	if (RaidKills > 0)
	{
		Factions.Adjust(Owner, 2.0 + 2.5 * RaidKills, TEXT("you stood with them against the raiders"));
		Factions.Adjust(RaidClan, -2.0 * RaidKills, TEXT("you shot their raiders"));
	}
	for (const TObjectPtr<ASpaceNpc>& Each : RaidFolk)
	{
		if (IsValid(Each) && !Each->IsDead())
		{
			Each->Destroy();
		}
	}
	for (const TObjectPtr<ASpaceNpc>& Each : RaidWatch)
	{
		if (IsValid(Each) && !Each->IsDead())
		{
			Each->Dismiss();
		}
	}
	RaidFolk.Reset();
	RaidWatch.Reset();
	RaidPlace = -1;
}

void ASpaceGameMode::TickRaidNerve(const float DeltaSeconds)
{
	RaidNerveClock -= DeltaSeconds;
	if (RaidNerveClock > 0.0 || RaidPlace < 0 || bRaidBroken || bWatchBroken || RaidFolk.IsEmpty())
	{
		return;
	}
	RaidNerveClock = 1.0;
	// Theirs: how many came, how many are still in it; their leader (the first of them).
	const int32 First = FMath::Clamp(RaidNerveFrom, 0, RaidFolk.Num() - 1);
	const int32 Came = RaidFolk.Num() - First;
	int32 Standing = 0;
	FVector Middle = FVector::ZeroVector;
	for (int32 Index = First; Index < RaidFolk.Num(); ++Index)
	{
		const ASpaceNpc* Each = RaidFolk[Index];
		if (IsValid(Each) && !Each->IsOutOfIt() && !Each->IsFleeing())
		{
			++Standing;
			Middle += Each->GetActorLocation();
		}
	}
	const bool bLeaderDown = !IsValid(RaidFolk[First]) || RaidFolk[First]->IsOutOfIt() || RaidFolk[First]->IsFleeing();
	// The watch's: turned out, and the place's own fighters (how many in all, and how many still in it); and the player,
	// on foot by them and not at odds with the place.
	int32 Watch = 0;
	int32 WatchCame = RaidWatch.Num();
	TArray<ASpaceNpc*> Watchmen;
	for (const TObjectPtr<ASpaceNpc>& Each : RaidWatch)
	{
		if (IsValid(Each) && !Each->IsOutOfIt() && !Each->IsFleeing())
		{
			++Watch;
			Watchmen.Add(Each);
		}
	}
	ASpaceSite* Site = SiteOf(RaidPlace);
	for (AActor* Each : Site ? Site->Folk() : TArray<TObjectPtr<AActor>>())
	{
		ASpaceNpc* Npc = Cast<ASpaceNpc>(Each);
		if (Npc && Npc->IsFighter() && !Npc->IsHostile())
		{
			++WatchCame;
			if (!Npc->IsOutOfIt() && !Npc->IsFleeing())
			{
				++Watch;
				Watchmen.Add(Npc);
			}
		}
	}
	const ESpaceFaction Owner = Factions.Owner(RaidPlace);
	const bool bSheFights = Walker && Ship && !Ship->HasPilot() && Walker->HealthShare() > 0.0 && Site && FVector::Dist(Walker->GetActorLocation(), Site->GetActorLocation()) < 15000.0
		&& !(Owner < ESpaceFaction::Count && Factions.AttacksOnSight(Owner));
	const int32 Defending = Watch + (bSheFights ? 1 : 0);
	// The watch breaks: cut down by half or more and outnumbered two to one, or down to its last against three.
	const int32 WatchLost = FMath::Max(WatchCame - Watch, 0);
	if (Watch > 0 && Standing >= 2 && ((WatchLost * 2 >= WatchCame && Standing >= Defending * 2) || (Defending == 1 && Standing >= 3)))
	{
		bWatchBroken = true;
		int32 Gave = 0;
		Middle /= FMath::Max(Standing, 1);
		for (ASpaceNpc* Each : Watchmen)
		{
			if (Each->HealthShare() < 0.4)
			{
				Each->Surrender();
				++Gave;
			}
			else
			{
				Each->BreakAndRun(Middle);
			}
		}
		// (A raid: they take what they came for, and go within the minute.)
		RaidFor = FMath::Max(RaidFor, 540.0);
		Announce(FString::Printf(TEXT("THE WATCH AT %s BREAKS%s"), *Spoken(RaidPlace).ToUpper(), Gave > 0 ? *FString::Printf(TEXT(": %d GIVE THEMSELVES UP"), Gave) : TEXT("")));
		UE_LOG(LogTemp, Display, TEXT("[raid] the watch at %s breaks: %d of %d lost, %d standing (%s) against %d"), *Spoken(RaidPlace), WatchLost, WatchCame, Watch,
			bSheFights ? TEXT("and the player") : TEXT("alone"), Standing);
		return;
	}
	const int32 Lost = Came - Standing;
	const bool bBreaks = Standing > 0 && ((Lost * 2 >= Came && Defending >= Standing) || (bLeaderDown && Lost * 3 >= Came && Defending > Standing)
		|| (Defending >= 2 * Standing && Lost >= 1 && RaidFor > 30.0));
	if (!bBreaks)
	{
		return;
	}
	// Broken: the badly hurt give themselves up; the rest run for it.
	bRaidBroken = true;
	Middle /= FMath::Max(Standing, 1);
	const FVector From = Site ? Site->GetActorLocation() : Middle;
	int32 Ran = 0;
	for (const TObjectPtr<ASpaceNpc>& Each : RaidFolk)
	{
		if (!IsValid(Each) || Each->IsOutOfIt() || Each->IsFleeing())
		{
			continue;
		}
		if (Each->HealthShare() < 0.5)
		{
			Each->Surrender();
			++RaidTaken;
		}
		else
		{
			Each->BreakAndRun(From);
			++Ran;
		}
	}
	const FString Clan = RaidClan == ESpaceFaction::Kites ? FString(TEXT("RAIDERS")) : FString::Printf(TEXT("%s TROOPS"), *FString(FSpaceFactions::Info(RaidClan).Short).ToUpper());
	Announce(RaidTaken > 0 ? FString::Printf(TEXT("THE %s BREAK: %d RUN FOR IT, %d GIVE THEMSELVES UP"), *Clan, Ran, RaidTaken)
		: FString::Printf(TEXT("THE %s BREAK AND RUN"), *Clan));
	UE_LOG(LogTemp, Display, TEXT("[raid] the party breaks at %s: %d of %d lost%s, %d of the watch against %d; %d run, %d give up"), *Spoken(RaidPlace), Lost, Came,
		bLeaderDown ? TEXT(" (their leader down)") : TEXT(""), Defending, Standing, Ran, RaidTaken);
}

void ASpaceGameMode::RaiseAlarm(const int32 Place, const double Seconds)
{
	if (Place >= 0)
	{
		Alarms.Add(Place, GetWorld()->GetTimeSeconds() + Seconds);
	}
}

bool ASpaceGameMode::IsAlarmed(const int32 Place) const
{
	const double* Until = Alarms.Find(Place);
	return Until && GetWorld()->GetTimeSeconds() < *Until;
}

// --- ships owned ------------------------------------------------------------------------------

int32 ASpaceGameMode::ShipPrice(const int32 Place, const FString& ClassId) const
{
	return FMath::CeilToInt32(SpaceShips::Class(ClassId).Price * Factions.BuyFactor(Factions.Owner(Place)) / 100.0) * 100;
}

FString ASpaceGameMode::CannotBuyShip(const int32 Place, const FString& ClassId) const
{
	if (Ship && Ship->NavigatorPerson() != INDEX_NONE && !Ship->NavigatorIsCrew()) { return TEXT("let your guest off at their home port first"); }
	const FSpaceShipClass& Kind = SpaceShips::Class(ClassId);
	const ESpaceFaction Owner = Factions.Owner(Place);
	if (Ship && Ship->Class().Id == ClassId)
	{
		return TEXT("you are flying one");
	}
	for (const FKeptShip& Kept : LaidUp)
	{
		if (Kept.Class == ClassId)
		{
			return FString::Printf(TEXT("you own one already, laid up at %s"), *System.Place(Kept.Place).Name);
		}
	}
	// (A ship that never lands has no way aboard her from a pad, yet.)
	if (Kind.GearM <= 0.0 && Kind.Lifts.Num() > 0)
	{
		return TEXT("she is laid down in orbit and never comes down: no yard hands her over to a captain");
	}
	// A yard sells warships and big ships only to those its people have some reason to trust.
	if (Kind.Role != TEXT("courier") && Owner < ESpaceFaction::Count && Factions.Tier(Owner) < (Kind.Size >= 3 ? ESpaceStanding::Trusted : ESpaceStanding::Liked))
	{
		return FString::Printf(TEXT("the %s sell her only to those they %s"), FSpaceFactions::Info(Owner).Short, Kind.Size >= 3 ? TEXT("trust") : TEXT("like"));
	}
	if (!PadTakes(ClassId))
	{
		return Kind.HullHalfM.X > 50.0 ? TEXT("this pad is too small for a capital ship: dock at a Capital Berth or set down on open ground outside the port")
			: TEXT("the pad you stand on is too small for her: she wants a bigger port");
	}
	if (ShipPrice(Place, ClassId) > Economy.Credits())
	{
		return TEXT("more than you have");
	}
	return FString();
}

bool ASpaceGameMode::PadTakes(const FString& ClassId) const
{
	// A ship may overhang a pad a little at each end, no more.
	const ASpaceShip::FPad* Pad = Ship ? Ship->PadInReach() : nullptr;
	if (!Pad)
	{
		return true;
	}
	const FSpaceShipClass& Kind = SpaceShips::Class(ClassId);
	const double LengthM = Kind.HullHalfM.X * 2.0;
	if (LengthM <= Pad->SizeM + 14.0)
	{
		return true;
	}
	// Dedicated XL capital-ship berths (e.g. 128x64 m CAPITAL BERTH ALPHA, Port Meridian flagship &
	// 72 m heavy berths) accept capital carriers like Bastion V7 whose beam fits the 64+ m deck width.
	if (IsCapitalBerthPad(*Pad))
	{
		const double BeamM = Kind.HullHalfM.Y * 2.0;
		return BeamM <= Pad->SizeM + 18.0 && LengthM <= 180.0;
	}
	return false;
}

ASpaceGameMode::FKeptShip ASpaceGameMode::LayUp(const int32 Place) const
{
	FKeptShip Kept;
	Kept.Class = Ship->Class().Id;
	Kept.Place = Place;
	Kept.Fuel = Ship->JumpFuel();
	Kept.Hull = Ship->HullLevel();
	Kept.Machinery = Ship->Machinery().Save();
	Kept.Cargo = Economy.Hold().Save();
	return Kept;
}

void ASpaceGameMode::TakeOut(const FKeptShip& Kept)
{
	Ship->SetClass(Kept.Class);
	if (Kept.Machinery.IsValid())
	{
		Ship->Machinery().Load(Kept.Machinery);
	}
	Ship->Restore(Kept.Fuel, Kept.Hull);
	// Her own hold, with whatever was left in it.
	Economy.Hold().Clear();
	Economy.SetHoldKg(Ship->Class().HoldKg + Ship->Machinery().ExtraHoldKg());
	if (Kept.Cargo.IsValid())
	{
		const double Capacity = Economy.Hold().CapacityKg;
		Economy.Hold().Load(Kept.Cargo);
		Economy.Hold().CapacityKg = Capacity;
	}
	Economy.SetBerths(Ship->Class().Berths);
	LastFuel = Ship->JumpFuel();
}

bool ASpaceGameMode::BuyShip(const int32 Place, const FString& ClassId, const bool bCharge)
{
	if (!Ship || !SpaceShips::Has(ClassId) || (bCharge && !CannotBuyShip(Place, ClassId).IsEmpty()))
	{
		return false;
	}
	if (bCharge)
	{
		Economy.Spend(ShipPrice(Place, ClassId));
	}
	LaidUp.Add(LayUp(Place));
	FKeptShip New;
	New.Class = ClassId;
	TakeOut(New);
	Announce(FString::Printf(TEXT("THE %s IS YOURS. THE %s IS LAID UP AT %s"), *Ship->Class().Name.ToUpper(), *SpaceShips::Class(LaidUp.Last().Class).Name.ToUpper(), *System.Place(Place).Name));
	return true;
}

bool ASpaceGameMode::BringOut(const int32 Index)
{
	if (Ship && Ship->NavigatorPerson() != INDEX_NONE && !Ship->NavigatorIsCrew())
	{
		Announce(TEXT("RETURN YOUR GUEST TO THEIR HOME PORT BEFORE CHANGING SHIPS"));
		return false;
	}
	if (!Ship || !LaidUp.IsValidIndex(Index))
	{
		return false;
	}
	const FKeptShip Wanted = LaidUp[Index];
	if (!PadTakes(Wanted.Class))
	{
		Announce(TEXT("THE PAD YOU STAND ON IS TOO SMALL FOR HER"));
		return false;
	}
	LaidUp[Index] = LayUp(Wanted.Place);
	TakeOut(Wanted);
	Announce(FString::Printf(TEXT("THE %s IS ON THE PAD"), *Ship->Class().Name.ToUpper()));
	return true;
}

// --- boarders -----------------------------------------------------------------------------------

void ASpaceGameMode::StartBoarding(const int32 Count, const ESpaceFaction Faction, const int32 Grade)
{
	if (!Ship || !Ship->Class().bWalkIn || !Boarders.IsEmpty())
	{
		return;
	}
	const FSpaceShipClass& Kind = Ship->Class();
	// In by the after end: the ramp, the cargo door.
	FVector Entry = Kind.StandBySeatM - FVector(6.0, 0.0, 0.0);
	bool bFound = false;
	for (const FVector& Node : Kind.WalkNodes)
	{
		// (The aftermost point of her own decks: not the ground at the ramp's foot.)
		if (Node.Z > Kind.BoardM.Z + 1.0 && (!bFound || Node.X < Entry.X))
		{
			Entry = Node;
			bFound = true;
		}
	}
	// (Her own way in, where her plans give one: her ramp's head, her gangway.)
	FVector Across = FVector(0.0, 1.0, 0.0);
	if (Kind.Passes.IsValidIndex(Kind.EntryPass))
	{
		const FSpacePassSpec& Way = Kind.Passes[Kind.EntryPass];
		Entry = Way.MouthM[1] + Way.IntoM[1] * 1.2;
		Across = FVector::CrossProduct(FVector::UpVector, Way.IntoM[1]);
	}
	static const TCHAR* Looks[] = {TEXT("worker"), TEXT("guard"), TEXT("traveller"), TEXT("trader")};
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FVector At = Entry + Across * (Index - (Count - 1) * 0.5) * 0.8;
		ASpaceNpc* Raider = GetWorld()->SpawnActor<ASpaceNpc>();
		Raider->Stand(Looks[Index % UE_ARRAY_COUNT(Looks)], 700 + Index + 17 * BoardingRound, Ship->FromShipM(At), Ship->GetActorForwardVector(), Ship->GetActorUpVector(), -1);
		// Raiders, or a faction's marines off a warship (armed and armoured as its guards are).
		const bool bRaiders = Faction == ESpaceFaction::Kites || Faction >= ESpaceFaction::Count;
		FSpacePerson& Who = Factions.Stranger(bRaiders ? ESpaceFaction::Kites : Faction, Index == 0 ? Grade + 1 : Grade, bRaiders ? TEXT("raider") : TEXT("guard"),
			Looks[Index % UE_ARRAY_COUNT(Looks)], 700 + Index + 17 * BoardingRound);
		Raider->Bind(Who.Id, Who.Name, Factions.RankName(Who));
		Raider->BoardAsEnemy(Ship, At, 700 + Index + 17 * BoardingRound, bRaiders ? ESpaceFaction::Kites : Faction);
		Boarders.Add(Raider);
	}
	++BoardingRound;
	BoardingClock = 0.0;
	// The party: a leader (the first, the best of them), and what they came for. A ship with cargo in her hold is
	// stripped of it; one with none has her bridge taken (and her purse with it); now and then they are out to wreck her.
	Party = FBoardingPartyState();
	Party.Started = Count;
	Party.Leader = Boarders.Num() > 0 ? Boarders[0] : nullptr;
	int32 Cargo = 0;
	for (const FSpaceStack& Stack : Economy.Hold().Stacks())
	{
		Cargo += SpaceItems::Type(Stack.Type).Kind == ESpaceItemKind::Commodity ? Stack.Count : 0;
	}
	Party.CargoAtStart = Cargo;
	const uint32 Roll = (BoardingRound * 2654435761u) >> 16;
	Party.Aim = Roll % 4 == 0 ? FBoardingPartyState::EAim::Wreck : Cargo >= 3 ? FBoardingPartyState::EAim::Loot : FBoardingPartyState::EAim::Seize;
	// (Set by a check, or on the command line, to see a party with a given aim.)
	FString Given = BoardersAimGiven;
	if (Given.IsEmpty())
	{
		FParse::Value(FCommandLine::Get(), TEXT("BoardersAim="), Given);
	}
	if (!Given.IsEmpty())
	{
		Party.Aim = Given == TEXT("loot") ? FBoardingPartyState::EAim::Loot : Given == TEXT("wreck") ? FBoardingPartyState::EAim::Wreck : FBoardingPartyState::EAim::Seize;
	}
	const FSpaceShipClass& Plans = Ship->Class();
	Party.Goal = Plans.RoomNamed(Party.Aim == FBoardingPartyState::EAim::Loot ? TEXT("cargo") : Party.Aim == FBoardingPartyState::EAim::Wreck ? TEXT("engineering") : TEXT("bridge"));
	if (Party.Goal < 0)
	{
		Party.Aim = FBoardingPartyState::EAim::Seize;
		Party.Goal = Plans.RoomNamed(TEXT("bridge"));
	}
	UE_LOG(LogTemp, Display, TEXT("[aboard] %d boarders aboard, led by %s, %s"), Count, Boarders.Num() > 0 ? *Boarders[0]->Name() : TEXT("nobody"), *BoardersAim());
	SpaceLog::Alarm(*this, FString::Printf(TEXT("BOARDERS! %d %s ARE ABOARD%s  ·  Y: ORDERS TO THE CREW"), Count, Faction == ESpaceFaction::Kites || Faction >= ESpaceFaction::Count ? TEXT("RED KITES")
		: *FString::Printf(TEXT("%s MARINES"), *FString(FSpaceFactions::Info(Faction).Short).ToUpper()), Ship->HasRampDoor() && Ship->IsRampShut() ? TEXT(", THROUGH THE REAR DOOR") : TEXT("")));
}

void ASpaceGameMode::TickBoarding(const float DeltaSeconds)
{
	if (!Ship || !Battle)
	{
		return;
	}
	BoardingCooldown = FMath::Max(BoardingCooldown - DeltaSeconds, 0.0);
	if (Boarders.IsEmpty())
	{
		// A raider that gets alongside a ship that cannot run or shield herself puts people aboard.
		static const bool bForce = FParse::Param(FCommandLine::Get(), TEXT("Boarders"));
		bool bAlongside = false;
		for (const ASpaceRaider* Raider : Battle->Raiders())
		{
			bAlongside = bAlongside || (Raider->Faction() == ESpaceFaction::Kites && FVector::Dist(Raider->GetActorLocation(), Ship->GetActorLocation()) < 60000.0);
		}
		const bool bHelpless = !Ship->IsLanded() && Ship->Shield() < 0.05 && Ship->SpeedMps() < 70.0;
		AlongsideFor = bAlongside && bHelpless ? AlongsideFor + DeltaSeconds : 0.0;
		if (BreachClock >= 0.0)
		{
			// Cutting through her shut rear door: it takes them half a minute, if she stays helpless alongside.
			BreachClock += DeltaSeconds;
			BreachLost = bAlongside && bHelpless ? 0.0 : BreachLost + DeltaSeconds;
			if (BreachLost > 4.0)
			{
				Announce(TEXT("THE RED KITES HAVE PULLED AWAY FROM THE REAR DOOR"));
				BreachClock = -1.0;
				BoardingCooldown = 120.0;
			}
			else if (BreachClock > 30.0)
			{
				Ship->MendHull(-0.05);
				BreachClock = -1.0;
				StartBoarding(FMath::RandRange(2, 3));
				BoardingCooldown = 240.0;
			}
			return;
		}
		if (!bScripted && BoardingCooldown <= 0.0 && Ship->Class().bWalkIn && (AlongsideFor > 6.0 || (bForce && GetWorld()->GetTimeSeconds() > 25.0)))
		{
			if (Ship->HasRampDoor() && Ship->IsRampShut())
			{
				// Her ramp is up: they have to cut their way in, and she has that long to get clear.
				BreachClock = 0.0;
				BreachLost = 0.0;
				SpaceLog::Alarm(*this, TEXT("RED KITES ALONGSIDE: THEY ARE CUTTING THROUGH THE REAR DOOR. GET CLEAR OR GET READY"));
				return;
			}
			StartBoarding(FMath::RandRange(2, 3));
			BoardingCooldown = 240.0;
		}
		return;
	}
	BoardingClock += DeltaSeconds;
	// Those still in it (on their feet, not given up); those down, given up or gone are not.
	int32 Fighting = 0;
	int32 Dead = 0;
	int32 Down = 0;
	int32 GivenUp = 0;
	for (int32 Index = Boarders.Num() - 1; Index >= 0; --Index)
	{
		ASpaceNpc* Each = Boarders[Index];
		if (!IsValid(Each))
		{
			Boarders.RemoveAt(Index); // (got away, or taken)
			continue;
		}
		Fighting += !Each->IsOutOfIt() ? 1 : 0;
		Dead += Each->IsDead() ? 1 : 0;
		Down += Each->IsDown() ? 1 : 0;
		GivenUp += Each->HasGivenUp() && !Each->IsDead() ? 1 : 0;
	}
	if (Fighting == 0 && !Party.bOver)
	{
		// Over: what they took is back in the hold if none of them got away with it.
		Party.bOver = true;
		const bool bKept = Party.GotAway == 0 && Party.TakenGoods.Num() > 0;
		if (bKept)
		{
			for (const int32 Good : Party.TakenGoods)
			{
				Economy.Hold().Add(Good, 1);
			}
		}
		Announce(Party.GotAway > 0 && Dead + Down + GivenUp + Party.Taken == 0
			? FString::Printf(TEXT("THE BOARDERS HAVE GONE%s"), Party.Tonnes > 0 ? *FString::Printf(TEXT(", WITH %d t OF CARGO"), Party.Tonnes) : TEXT(""))
			: FString::Printf(TEXT("THE BOARDERS ARE BEATEN: %d DEAD, %d DOWN, %d GIVEN UP OR TAKEN, %d GOT AWAY%s"), Dead, Down, GivenUp + Party.Taken, Party.GotAway,
				bKept ? TEXT(". THE CARGO IS BACK IN THE HOLD") : TEXT("")));
		UE_LOG(LogTemp, Display, TEXT("[aboard] the boarding is over after %.0f s: %d dead, %d down, %d given up, %d taken, %d got away, %d t taken (%s)"), BoardingClock, Dead, Down,
			GivenUp, Party.Taken, Party.GotAway, Party.Tonnes, bKept ? TEXT("back") : TEXT("gone"));
		Economy.CrewMorale(Party.GotAway > 0 ? 1.0 : 5.0);
		BoardingCooldown = 240.0;
		bAlertSounded = false; // (the fight it was sounded for is over)
		// Those who stood it come out of it the better for it (the more so if they beat them).
		for (const ASpaceNpc* Hand : CompanyAboard())
		{
			if (!Hand->IsDead())
			{
				const FString Rose = Economy.Season(Hand->Name(), Party.GotAway == 0 ? 3.0 : 1.5);
				if (!Rose.IsEmpty())
				{
					Announce(Rose);
				}
			}
		}
		for (const FSpaceCrew& Each : Economy.Crew())
		{
			if (ASpaceNpc* Hand = CrewAboard.FindRef(Each.Name).Get())
			{
				Hand->SetSkillLevel(Each.Skill);
			}
		}
	}
	// When the last of them is dead, taken or gone, the boarding is done with (the dead lie where they fell, to be searched).
	if (Fighting == 0 && Down == 0 && GivenUp == 0)
	{
		Boarders.Reset();
		LastParty = Party;
		Party = FBoardingPartyState();
		return;
	}
	if (Fighting > 0 && BoardingClock > 300.0)
	{
		// A long while aboard and not beaten: they take what they have and go.
		for (ASpaceNpc* Each : Boarders)
		{
			if (IsValid(Each) && !Each->IsOutOfIt())
			{
				++Party.GotAway;
				Each->Destroy();
			}
		}
	}
}

// --- the flight deck ------------------------------------------------------------------------------

bool ASpaceGameMode::BuyDeckFighter(const int32 Place)
{
	const FString FighterId = Ship ? DeckFighterClassId(Ship->Class()) : FString(TEXT("shrike"));
	if (!Ship || DeckFighters >= Ship->Class().DeckBays.Num() || !SpaceShips::Has(FighterId) || !Economy.Spend(ShipPrice(Place, FighterId)))
	{
		return false;
	}
	++DeckFighters;
	Announce(FString::Printf(TEXT("A %s IS STOWED ON THE FLIGHT DECK: %d OF %d BAYS FULL"), *SpaceShips::Class(FighterId).Name.ToUpper(), DeckFighters, Ship->Class().DeckBays.Num()));
	return true;
}

int32 ASpaceGameMode::LaunchFighters()
{
	if (!Ship || !Battle)
	{
		return 0;
	}
	const FSpaceShipClass& Kind = Ship->Class();
	BayOut.SetNum(Kind.DeckBays.Num());
	// Every fighter needs someone to fly it.
	TArray<FString> Pilots;
	for (const FSpaceCrew& Each : Economy.Crew())
	{
		if (Each.Role == FSpaceCrew::ERole::Pilot)
		{
			Pilots.Add(Each.Name);
		}
	}
	for (const ASpaceRaider* Out : Battle->Escorts())
	{
		Pilots.Remove(Out->Pilot());
	}
	for (const FKeptShip& Kept : LaidUp)
	{
		Pilots.Remove(Kept.Pilot); // (those with a ship of their own to fly on the wing)
	}
	int32 Sent = 0;
	for (int32 Bay = 0; Bay < Kind.DeckBays.Num() && Bay < DeckFighters && Pilots.Num() > 0; ++Bay)
	{
		if (BayOut[Bay])
		{
			continue;
		}
		const FSpaceDeckBay& Spec = Kind.DeckBays[Bay];
		TArray<FVector> Path;
		Path.Add(Spec.AtM);
		Path.Append(Spec.PathM);
		const FQuat Facing = Ship->GetActorQuat() * FRotationMatrix::MakeFromXZ(Spec.Nose, FVector::UpVector).ToQuat();
		const FString Flier = Pilots.Pop();
		const FString FighterId = DeckFighterClassId(Kind);
		ASpaceRaider* Craft = Battle->SpawnEscort(FTransform(Facing, Ship->FromShipM(Spec.AtM + FVector(0.0, 0.0, SpaceShips::Class(FighterId).GearM))), Bay, Flier, Path);
		for (const FSpaceCrew& Each : Economy.Crew())
		{
			if (Each.Name == Flier)
			{
				Craft->SetGrade(Each.Skill); // (they fly as well as they were hired to)
			}
		}
		BayOut[Bay] = true;
		++Sent;
	}
	bRecalling = false;
	Announce(Sent > 0 ? FString::Printf(TEXT("FIGHTERS AWAY: %d"), Sent) : DeckFighters == 0 ? FString(TEXT("NO FIGHTERS ABOARD: YARDS SELL THEM"))
		: FString(TEXT("NO PILOT FREE TO FLY: BARS HAVE PILOTS LOOKING FOR A BERTH")));
	return Sent;
}

void ASpaceGameMode::RecallFighters()
{
	if (Battle && Battle->Escorts().Num() > 0)
	{
		bRecalling = true;
		Announce(TEXT("FIGHTERS RECALLED"));
	}
}

FString ASpaceGameMode::FreePilot() const
{
	for (const FSpaceCrew& Each : Economy.Crew())
	{
		if (Each.Role != FSpaceCrew::ERole::Pilot)
		{
			continue;
		}
		bool bFlying = false;
		for (const FKeptShip& Kept : LaidUp)
		{
			bFlying |= Kept.Pilot == Each.Name;
		}
		if (!bFlying)
		{
			return Each.Name;
		}
	}
	return FString();
}

bool ASpaceGameMode::SetWingPilot(const int32 Index, const FString& Pilot)
{
	if (!LaidUp.IsValidIndex(Index))
	{
		return false;
	}
	FKeptShip& Kept = LaidUp[Index];
	if (Pilot.IsEmpty())
	{
		if (!Kept.Pilot.IsEmpty())
		{
			Announce(FString::Printf(TEXT("%s STANDS DOWN: THE %s STAYS LAID UP"), *Kept.Pilot.ToUpper(), *SpaceShips::Class(Kept.Class).Name.ToUpper()));
		}
		Kept.Pilot.Reset();
		return true;
	}
	if (SpaceShips::Class(Kept.Class).Size > 1)
	{
		return false; // only a fighter is flown single-handed
	}
	Kept.Pilot = Pilot;
	Announce(FString::Printf(TEXT("%s WILL FLY THE %s ON YOUR WING"), *Pilot.ToUpper(), *SpaceShips::Class(Kept.Class).Name.ToUpper()));
	return true;
}

void ASpaceGameMode::TickWing(const float DeltaSeconds)
{
	if (!Ship || !Battle)
	{
		return;
	}
	WingClock = FMath::Max(WingClock - DeltaSeconds, 0.0);
	const bool bFlying = Ship->HasPilot() && !Ship->IsLanded() && Ship->AltitudeM() > 250.0;
	const int32 Docked = DockedPlace();
	for (int32 Index = 0; Index < LaidUp.Num(); ++Index)
	{
		FKeptShip& Kept = LaidUp[Index];
		if (Kept.Pilot.IsEmpty())
		{
			continue;
		}
		// (Paid off, or lost: nobody flies her.)
		const FSpaceCrew* Flier = nullptr;
		for (const FSpaceCrew& Each : Economy.Crew())
		{
			Flier = Each.Name == Kept.Pilot ? &Each : Flier;
		}
		if (!Flier)
		{
			Kept.Pilot.Reset();
			continue;
		}
		ASpaceRaider* Out = nullptr;
		for (ASpaceRaider* Each : Battle->Escorts())
		{
			Out = Each->FormationSlot() == 10 + Index ? Each : Out;
		}
		if (bFlying && !Out && WingClock <= 0.0)
		{
			// Up after the captain, and into her place off the quarter.
			const FVector At = Ship->GetActorLocation() - Ship->GetActorForwardVector() * 12000.0 + Ship->GetActorRightVector() * (Index % 2 == 0 ? -9000.0 : 9000.0) - Ship->GetActorUpVector() * 2500.0;
			ASpaceRaider* Craft = Battle->SpawnEscort(FTransform(Ship->GetActorQuat(), At), 10 + Index, Kept.Pilot, TArray<FVector>());
			Craft->SetGrade(Flier->Skill);
			WingClock = 4.0;
			Announce(FString::Printf(TEXT("%s IS ON YOUR WING"), *Kept.Pilot.ToUpper()));
		}
		else if (!bFlying && Out && Ship->IsLanded())
		{
			// Down beside the captain: she lies wherever that is, if it is a port.
			Out->Destroy();
			if (Docked >= 0)
			{
				Kept.Place = Docked;
			}
			Announce(FString::Printf(TEXT("%s SETS DOWN BESIDE YOU"), *Kept.Pilot.ToUpper()));
		}
	}
}

void ASpaceGameMode::TickFlightDeck(const float DeltaSeconds)
{
	if (!Ship || !Battle)
	{
		return;
	}
	const FSpaceShipClass& Kind = Ship->Class();
	BayOut.SetNum(Kind.DeckBays.Num());
	// The fighters standing in their bays: a model for each bay, shown while its fighter is aboard.
	if (ParkedFighters.Num() != Kind.DeckBays.Num() || (ParkedFighters.Num() > 0 && ParkedFighters[0] && ParkedFighters[0]->GetOwner() != static_cast<AActor*>(Ship.Get())))
	{
		for (UStaticMeshComponent* Old : ParkedFighters)
		{
			if (Old)
			{
				Old->DestroyComponent();
			}
		}
		ParkedFighters.Reset();
		const FString FighterId = DeckFighterClassId(Kind);
		if (Kind.DeckBays.Num() > 0 && SpaceShips::Has(FighterId))
		{
			const FSpaceShipClass& Fighter = SpaceShips::Class(FighterId);
			UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *(Fighter.Mesh + TEXT(".") + FPaths::GetBaseFilename(Fighter.Mesh)));
			for (const FSpaceDeckBay& Spec : Kind.DeckBays)
			{
				UStaticMeshComponent* Parked = NewObject<UStaticMeshComponent>(Ship);
				Parked->SetupAttachment(Ship->GetRootComponent());
				Parked->SetMobility(EComponentMobility::Movable);
				Parked->SetStaticMesh(Mesh);
				// (The model's nose is along its own +Y.)
				Parked->SetRelativeLocationAndRotation((Spec.AtM + FVector(0.0, 0.0, Fighter.GearM)) * 100.0, FRotationMatrix::MakeFromXZ(Spec.Nose, FVector::UpVector).ToQuat() * FRotator(0.0, -90.0, 0.0).Quaternion());
				Parked->SetCollisionProfileName(TEXT("BlockAll"));
				Parked->RegisterComponent();
				ParkedFighters.Add(Parked);
			}
		}
	}
	for (int32 Bay = 0; Bay < ParkedFighters.Num(); ++Bay)
	{
		const bool bAboard = Bay < DeckFighters && !BayOut[Bay];
		ParkedFighters[Bay]->SetVisibility(bAboard);
		ParkedFighters[Bay]->SetCollisionEnabled(bAboard ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
	}
	if (Kind.DeckBays.IsEmpty())
	{
		return;
	}
	// H, from the pilot's seat: out with those there are pilots for; or, with any out, home again.
	const APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (Player && Ship->HasPilot() && !MenuStack.IsOpen() && !Ship->IsMapOpen() && Player->WasInputKeyJustPressed(EKeys::H))
	{
		if (Battle->Escorts().Num() > 0 && !bRecalling)
		{
			RecallFighters();
		}
		else
		{
			LaunchFighters();
		}
	}
	// Coming home: to a point off the deck's recovery opening (stern on a through-deck carrier like the Citadel), and aboard.
	FVector RecDoorM = Kind.DeckDoorM;
	FVector RecDoorOut = Kind.DeckDoorOut;
	SpaceShips::RecoveryDoor(Kind.Id, RecDoorM, RecDoorOut);
	const FVector Door = Ship->FromShipM(RecDoorM + RecDoorOut.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector) * 45.0);
	for (ASpaceRaider* Out : Battle->Escorts())
	{
		if (Out->FormationSlot() >= 10)
		{
			continue; // flying a ship of her own on the wing, not one of the deck's
		}
		// (Called home by the captain's key, or by her order to her wing in an engagement.)
		if (bRecalling || (Out->Command.bActive && Out->Command.bRecall))
		{
			Out->Recall(Door);
		}
		if (Out->IsHome())
		{
			if (BayOut.IsValidIndex(Out->FormationSlot()))
			{
				BayOut[Out->FormationSlot()] = false;
			}
			Announce(FString::Printf(TEXT("%s IS ABOARD"), *Out->Pilot().ToUpper()));
			Out->Destroy();
		}
	}
	if (bRecalling && Battle->Escorts().IsEmpty())
	{
		bRecalling = false;
	}
}

// --- what things cost ------------------------------------------------------------------------

int32 ASpaceGameMode::ComponentPrice(const int32 Place, const int32 Item) const
{
	return FMath::CeilToInt32(SpaceItems::Type(Item).Price * Factions.BuyFactor(Factions.Owner(Place)));
}

int32 ASpaceGameMode::TradeIn(const int32 Bay) const
{
	if (!Ship || !Ship->Machinery().Bays().IsValidIndex(Bay) || !Ship->Machinery().Bays()[Bay].IsFitted())
	{
		return 0;
	}
	// A yard gives two fifths of what a part is worth in the state it comes out in.
	const FSpaceBay& Slot = Ship->Machinery().Bays()[Bay];
	FSpaceStack Old;
	Old.Type = Slot.Item;
	Old.Count = 1;
	Old.Condition = Slot.Health * (1.f - 0.5f * Slot.Wear);
	return FMath::RoundToInt32(SpaceItems::Worth(Old) * 0.4);
}

bool ASpaceGameMode::FitComponent(const int32 Place, const int32 Bay, const int32 Item, const bool bCharge)
{
	if (!Ship || !Ship->Machinery().Fits(Bay, Item))
	{
		return false;
	}
	if (bCharge)
	{
		const int32 Bill = ComponentPrice(Place, Item) - TradeIn(Bay);
		if (Bill > Economy.Credits())
		{
			return false;
		}
		if (Bill >= 0)
		{
			Economy.Spend(Bill);
		}
		else
		{
			Economy.Pay(-Bill);
		}
	}
	Ship->Machinery().Swap(Bay, Item, 1.f);
	return true;
}

// --- housekeeping -----------------------------------------------------------------------------

void ASpaceGameMode::SetUpFactions()
{
	Factions.Build(20261115u);
	Factions.SetOwner(FSpaceSystem::Station, ESpaceFaction::Concord);
	Factions.SetOwner(FSpaceSystem::Outpost, ESpaceFaction::Freeholders);
	Factions.SetOwner(FSpaceSystem::Anchorage, ESpaceFaction::Guild);
	Factions.SetOwner(FSpaceSystem::Camp, ESpaceFaction::Kites);
	Factions.SetOwner(FSpaceSystem::Meridian, ESpaceFaction::Combine);
	Factions.SetOwner(FSpaceSystem::Tycho, ESpaceFaction::Concord);
	Factions.SetOwner(FSpaceSystem::Kiln, ESpaceFaction::Guild);
	Factions.SetHaunts({FSpaceSystem::Shoals, FSpaceSystem::Rings, FSpaceSystem::Station, FSpaceSystem::Anchorage});
	// The Combine wants Fallow's fields and the Guild's refinery, and will have them if their owners' grip fails.
	Factions.Contest(FSpaceSystem::Outpost, ESpaceFaction::Combine);
	Factions.Contest(FSpaceSystem::Anchorage, ESpaceFaction::Combine);
	// What a pilot starts with on their own person.
	PlayerPack = FSpaceInventory();
	PlayerPack.Title = TEXT("Your pack");
	PlayerPack.CapacityKg = 45.0;
	PlayerPack.Add(TEXT("pistol"));
	PlayerPack.Add(TEXT("rifle"));
	PlayerPack.Add(TEXT("jacket"));
	PlayerPack.Add(TEXT("multitool"));
	PlayerPack.Add(TEXT("scanner"));
	SurveyBook = {};
	PlayerPack.Add(TEXT("spares"), 6);
	PlayerPack.Add(TEXT("splice"), 2);
	PlayerPack.Add(TEXT("charge_pack"), 4);
	PlayerPack.Add(TEXT("medkit"), 2);
}

void ASpaceGameMode::SetUpBooks()
{
	SetUpFactions();
	for (int32 Place = 0; Place < FSpaceSystem::Count; ++Place)
	{
		if (Factions.Owner(Place) < ESpaceFaction::Count)
		{
			Economy.SetOwner(Place, static_cast<int32>(Factions.Owner(Place)));
		}
	}
	const auto Has = [this](const ASpaceSite* Site, const int32 Place) { return Site ? Place : -1; };
	TArray<int32> Haunts = {FSpaceSystem::Shoals, FSpaceSystem::Rings, FSpaceSystem::Moon, FSpaceSystem::Cinder};
	if (System.Place(FSpaceSystem::Camp).bExists)
	{
		Haunts.Add(FSpaceSystem::Camp);
	}
	TArray<FString> Names;
	for (const int32 Haunt : Haunts)
	{
		Names.Add(System.Place(Haunt).Name);
	}
	Economy.SetHaunts(Haunts, Names);
	Economy.Build(Has(Station, FSpaceSystem::Station), Has(Outpost, FSpaceSystem::Outpost), Has(Anchorage, FSpaceSystem::Anchorage), 20261114u, Has(City, FSpaceSystem::Meridian),
		Has(Base, FSpaceSystem::Tycho), Has(Claim, FSpaceSystem::Kiln));
	// The world that goes on whether the player is there or not: its works, its traffic, its lords and wars.
	// (A scripted check keeps it standing still unless it asks otherwise, so that it starts the same every time.)
	if (!bScripted || FParse::Param(FCommandLine::Get(), TEXT("LivingWorld")))
	{
		Sim.Build(System, Economy, Factions, 20261119u);
	}
	// Register live service markets (Shipyard, Market, Jobs, Crew, Repair) for Mos Karran V4,
	// outer-planet settlements (Frosthold, Highspire, Tidewatch), and all 65 streamed Arden/Kharis outposts
	// AFTER Economy.Build & Sim.Build so core-6 & SpaceWorld RNG streams stay 100% deterministic.
	const int32 HelionPlaceCap = FMath::Min(System.Num(), 100);
	for (int32 Place = FSpaceSystem::Count; Place < HelionPlaceCap; ++Place)
	{
		const FSpacePlace& Info = System.Place(Place);
		if (!Info.bExists || !Info.bServices || Economy.MarketAt(Place))
		{
			continue;
		}
		ESpaceFaction Owner = Factions.Owner(Place);
		if (Owner >= ESpaceFaction::Count)
		{
			Owner = DefaultFactionForServicePlace(Info.Name, Info.What);
			Factions.SetOwner(Place, Owner);
		}
		Economy.SetOwner(Place, static_cast<int32>(Owner));
		FSpaceStock Stocks[static_cast<int32>(ESpaceGood::Count)];
		BuildServiceMarketStocks(Info.Name, Info.What, Stocks);
		Economy.AddMarket(Place, Info.Name, Stocks);
	}
}

namespace
{
	SpacePad::FInput ReadConversationPad(const APlayerController& Player)
	{
		SpacePad::FInput Buttons;
		if (!Player.PlayerInput) { return Buttons; }
		// Use the raw axes for a single circular dead zone. The ordinary
		// analog getter has already applied a square .25 dead zone.
		const auto Raw = [&](const FKey& Key) { return Player.PlayerInput->GetRawKeyValue(Key); };
		const auto Edge = [&](const FKey& Key) { return Player.WasInputKeyJustPressed(Key); };
		const auto Held = [&](const FKey& Key) { return Player.IsInputKeyDown(Key) || Edge(Key); };
		Buttons.Walk = {Raw(EKeys::Gamepad_LeftX),Raw(EKeys::Gamepad_LeftY)};
		Buttons.Look = {Raw(EKeys::Gamepad_RightX),Raw(EKeys::Gamepad_RightY)};
		Buttons.South = Edge(EKeys::Gamepad_FaceButton_Bottom);
		Buttons.East = Edge(EKeys::Gamepad_FaceButton_Right);
		Buttons.West = Edge(EKeys::Gamepad_FaceButton_Left);
		Buttons.North = Edge(EKeys::Gamepad_FaceButton_Top);
		Buttons.LB = Edge(EKeys::Gamepad_LeftShoulder);
		Buttons.RB = Edge(EKeys::Gamepad_RightShoulder);
		Buttons.Start = Edge(EKeys::Gamepad_Special_Right);
		Buttons.Select = Edge(EKeys::Gamepad_Special_Left);
		Buttons.Up = Held(EKeys::Gamepad_DPad_Up);
		Buttons.Down = Held(EKeys::Gamepad_DPad_Down);
		Buttons.Left = Held(EKeys::Gamepad_DPad_Left);
		Buttons.Right = Held(EKeys::Gamepad_DPad_Right);
		return Buttons;
	}
}

void ASpaceGameMode::TickBooks(const float DeltaSeconds)
{
	Economy.Tick(DeltaSeconds);
	Announce(Economy.TakeNews());
	// The factions: their own business, what work done or botched does to the player's name with
	// its giver, and what that name is worth at each market.
	Factions.Tick(DeltaSeconds);
	if (Sim.IsBuilt())
	{
		Sim.SetPlayer(Factions.Member(), Factions.Rank(), Factions);
		Sim.SetPlayerPort(DockedPlace());
		Sim.Tick(DeltaSeconds, System, Economy, Factions);
		Announce(Sim.TakeNews());
		if (const int32 Rents = Sim.TakePlayerIncome(); Rents > 0)
		{
			Economy.Pay(Rents);
			Announce(FString::Printf(TEXT("YOUR LANDS PAY YOU: +%d cr"), Rents));
		}
		for (const int32 Place : Sim.TakePlayerAlarms())
		{
			Announce(FString::Printf(TEXT("YOUR PLACE %s IS UNDER SIEGE"), *Sim.PlaceName(Place).ToUpper()));
		}
		for (const FSpaceClash& Clash : Sim.TakeClashes())
		{
			Rumour(Clash.Line, Clash.Place);
		}
		// (Who owns each market, as the world now has it: for the jobs on its board.)
		const int32 LocalPlaceCount = FMath::Min(System.Num(), 100);
		for (int32 Place = 0; Place < LocalPlaceCount; ++Place)
		{
			if (Economy.MarketAt(Place) && Factions.Owner(Place) < ESpaceFaction::Count)
			{
				Economy.SetOwner(Place, static_cast<int32>(Factions.Owner(Place)));
			}
		}
	}
	if (const int32 Earned = Factions.TakePay(); Earned > 0)
	{
		Economy.Pay(Earned);
	}
	for (const FSpaceJobResult& Result : Economy.TakeResults())
	{
		if (Result.Giver >= 0)
		{
			// (A persuasive pilot's work is better spoken of.)
			const double Spoken = 1.0 + 0.05 * Skill.Level(ESpaceSkill::Persuasion);
			Factions.Adjust(static_cast<ESpaceFaction>(Result.Giver), Result.bDone ? FMath::Clamp(Result.Reward / 350.0, 1.5, 7.0) * Spoken : -3.0, Result.bDone ? TEXT("work done") : TEXT("a job botched"));
			if (Result.bDone)
			{
				Learn(ESpaceSkill::Persuasion, 10.0);
			}
			if (Result.bDone && Sim.IsBuilt())
			{
				Sim.DoneForRealm(static_cast<ESpaceFaction>(Result.Giver));
				Sim.AddRenown(2);
				Sim.Deed(Result.Place, static_cast<ESpaceFaction>(Result.Giver), 0.04);
			}
			// The underground's work: arms to its people, a works wrecked, prisoners out; or the pilot caught at it.
			if (Sim.IsBuilt())
			{
				Announce(Sim.MovementWorkDone(Result, Economy, Factions));
				Sim.LordWorkDone(Result);
				Sim.SupplyDelivered(Result, Economy);
			}
		}
	}
	Announce(Factions.TakeNews());
	const int32 TermsPlaceCount = FMath::Min(System.Num(), 100);
	for (int32 Place = 0; Place < TermsPlaceCount; ++Place)
	{
		const ESpaceFaction Owner = Factions.Owner(Place);
		if (Economy.MarketAt(Place) && Owner < ESpaceFaction::Count)
		{
			// (Where the owners' grip is failing, less comes in and what there is costs more.)
			const FSpaceHold* Held = Factions.Hold(Place);
			const double Scarce = Held ? FMath::Clamp((45.0 - Held->Grip) / 45.0, 0.0, 1.0) : 0.0;
			Economy.SetTerms(Place, Factions.BuyFactor(Owner) * (1.0 + 0.25 * Scarce), Factions.SellFactor(Owner));
		}
	}
	if (Economy.Day() > StipendDay)
	{
		StipendDay = Economy.Day();
		if (Factions.Stipend() > 0)
		{
			Economy.Pay(Factions.Stipend());
			Announce(FString::Printf(TEXT("STIPEND FROM THE %s: +%d cr"), *FString(FSpaceFactions::Info(Factions.Member()).Short).ToUpper(), Factions.Stipend()));
		}
	}
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	if (bPaused && !MenuStack.IsOpen())
	{
		// The Escape menu has closed: time goes on.
		bPaused = false;
		GetWorldSettings()->SetTimeDilation(1.f);
		FSpaceOptions::Get().Save();
	}
	if (Player)
	{
		// The mouse points at things while the menu is up, and goes back to the view when it closes.
		const bool bWant = MenuStack.IsOpen() && !bScripted;
		if (Player->bShowMouseCursor != bWant)
		{
			Player->bShowMouseCursor = bWant;
		}
	}
	static const bool bSupportPad = !FParse::Param(FCommandLine::Get(),TEXT("LegacyConversationPad"));
	SpacePad::EAction PadAction = SpacePad::EAction::Idle;
	bool bEnteredWithPad = false;
	if (Player && !bScripted && bSupportPad)
	{
		const bool bCard = StarlingRoute && StarlingRoute->CardTookInput(GFrameCounter);
		const auto& Input = MenuStack.ReadPad(ReadConversationPad(*Player),FApp::GetDeltaTime(),bCard);
		PadAction = Input.Action;
		bEnteredWithPad = Input.Entered && MenuStack.UsingPad();
		// Retain pointer tracking so the first real mouse movement can
		// take over. A static cursor need not cover the speaker's face.
		if (MenuStack.IsOpen() && MenuStack.UsingPad() && Player->CurrentMouseCursor == Player->DefaultMouseCursor)
		{
			Player->CurrentMouseCursor = EMouseCursor::None;
		}
		else if ((!MenuStack.IsOpen() || !MenuStack.UsingPad()) && Player->CurrentMouseCursor == EMouseCursor::None)
		{
			Player->CurrentMouseCursor = Player->DefaultMouseCursor;
		}
		if (MenuStack.UsingPad() && !MenuStack.IsOpen() && !bCard)
		{
			float DX = 0.f, DY = 0.f;
			Player->GetInputMouseDelta(DX,DY);
			if (FMath::Abs(DX)+FMath::Abs(DY) > .03f || Player->WasInputKeyJustPressed(EKeys::F) ||
				Player->WasInputKeyJustPressed(EKeys::E) || Player->WasInputKeyJustPressed(EKeys::W) ||
				Player->WasInputKeyJustPressed(EKeys::A) || Player->WasInputKeyJustPressed(EKeys::S) ||
				Player->WasInputKeyJustPressed(EKeys::D) || Player->WasInputKeyJustPressed(EKeys::I) ||
				Player->WasInputKeyJustPressed(EKeys::Escape))
			{
				MenuStack.KeyboardHints();
			}
		}
	}
	if (Player && MenuStack.IsOpen() && MenuOpenedFrame != GFrameCounter)
	{
		const auto Pressed = [Player](const FKey& Key) { return Player->WasInputKeyJustPressed(Key); };
		bool bHandled = false;
		bool bKeyboard = true;
		// The mouse, in the layout's own units (a 1080-line screen).
		float MouseX = 0.f;
		float MouseY = 0.f;
		int32 ViewX = 0;
		int32 ViewY = 0;
		Player->GetViewportSize(ViewX, ViewY);
		if (!bScripted && ViewY > 0 && Player->GetMousePosition(MouseX, MouseY))
		{
			const FVector2D At(MouseX * 1080.0 / ViewY, MouseY * 1080.0 / ViewY);
			if (!At.Equals(LastMouse, 0.5))
			{
				// Showing the mouse may move the pointer. Preserve the first
				// actionable row when the player just opened with the pad.
				if (!bEnteredWithPad && PadAction == SpacePad::EAction::Idle)
				{
					MenuStack.KeyboardHints();
					MenuStack.Hover(At);
				}
				LastMouse = At;
			}
			if (Pressed(EKeys::LeftMouseButton))
			{
				bHandled = MenuStack.Press(At);
			}
		}
		if (!bHandled && !MenuStack.Page().SpokenLine.IsEmpty())
		{
			if (Pressed(EKeys::H)) { bHandled = MenuStack.ToggleHistory(); }
			else if (Pressed(EKeys::R)) { bHandled = MenuStack.RepeatReply(); }
			const FKey Choices[] = {EKeys::One, EKeys::Two, EKeys::Three, EKeys::Four, EKeys::Five, EKeys::Six, EKeys::Seven, EKeys::Eight, EKeys::Nine, EKeys::Zero};
			for (int32 Index = 0; Index < UE_ARRAY_COUNT(Choices); ++Index)
			{
				if (!bHandled && Pressed(Choices[Index]) && MenuStack.PickResponse(Index)) { bHandled = true; break; }
			}
		}
		if (bHandled) { /* One choice per frame, even if the click and F arrive together. */ }
		else if (Pressed(EKeys::Up) || Pressed(EKeys::W) || Pressed(EKeys::MouseScrollUp))
		{
			MenuStack.Move(-1);
		}
		else if (Pressed(EKeys::Down) || Pressed(EKeys::S) || Pressed(EKeys::MouseScrollDown))
		{
			MenuStack.Move(1);
		}
		else if (Pressed(EKeys::Right) || Pressed(EKeys::D))
		{
			MenuStack.Right();
		}
		else if (Pressed(EKeys::Left) || Pressed(EKeys::A))
		{
			MenuStack.Left();
		}
		else if (Pressed(EKeys::Enter) || Pressed(EKeys::F) || Pressed(EKeys::SpaceBar))
		{
			MenuStack.Pick();
		}
		else if (Pressed(EKeys::Q))
		{
			if (MenuStack.Reading()) { MenuStack.Left(); } else { MenuStack.StepTab(-1); }
		}
		else if (Pressed(EKeys::E))
		{
			if (MenuStack.Reading()) { MenuStack.Right(); } else { MenuStack.StepTab(1); }
		}
		else if (Pressed(EKeys::Tab) || Pressed(EKeys::BackSpace) || Pressed(EKeys::Escape) || Pressed(EKeys::RightMouseButton) || Pressed(EKeys::I))
		{
			MenuStack.Back();
		}
		else
		{
			bKeyboard = false;
			if (PadAction != SpacePad::EAction::Idle) { MenuStack.ApplyPad(PadAction); }
		}
		if (bKeyboard) { MenuStack.KeyboardHints(); }
	}
	else if (Player && !MenuStack.IsOpen())
	{
		if ((Player->WasInputKeyJustPressed(EKeys::I) || PadAction == SpacePad::EAction::Ledger) && !(Ship && Ship->IsMapOpen()))
		{
			OpenLedger();
		}
		else if ((Player->WasInputKeyJustPressed(EKeys::Escape) || PadAction == SpacePad::EAction::Pause) && !(Ship && Ship->IsMapOpen()) && !bScripted)
		{
			OpenPause();
		}
		else if (Player->WasInputKeyJustPressed(EKeys::Enter) && Ship && Ship->HasPilot() && Ship->IsLanded() && !Ship->IsMapOpen() && DockedPlace() >= 0)
		{
			OpenServices(DockedPlace(), FString());
		}
	}
	if (!Ship)
	{
		return;
	}
	// Landing at a port: deliveries are handed over, and the game is kept.
	const int32 Docked = DockedPlace();
	if (Docked >= 0 && Docked != LastDocked)
	{
		// (The port's security may look in the hold first.)
		if (Sim.IsBuilt())
		{
			Announce(Sim.Customs(Docked, Economy, Factions, Ship->IsDark()));
		}
		Announce(Economy.Arrive(Docked));
		SavedPlace = Docked;
		SaveGame();
	}
	LastDocked = Docked;
	// Fuel is paid for as it comes aboard; with nothing to pay with, none comes.
	const double Fuel = Ship->JumpFuel();
	if (Ship->IsRefuelling() && Fuel > LastFuel)
	{
		FuelOwed += (Fuel - LastFuel) * FuelPrice;
		const int32 Whole = FMath::FloorToInt32(FuelOwed);
		if (Whole > 0)
		{
			Economy.Spend(FMath::Min(Whole, Economy.Credits()));
			FuelOwed -= Whole;
		}
	}
	LastFuel = Fuel;
	Ship->AllowRefuel(Economy.Credits() > 0);
	// The hold and the berths are the ship's own: its class, and what racks are fitted.
	Economy.SetHoldKg(Ship->Class().HoldKg + Ship->Machinery().ExtraHoldKg());
	Economy.SetBerths(Ship->Class().Berths);
	// The crew are people aboard: whoever has signed on has a post, whoever has left is gone, and
	// whoever has been killed is paid off for good. A ship with no inside carries nobody.
	const FSpaceShipClass& Kind = Ship->Class();
	if (CrewShip != Kind.Id)
	{
		// Another ship: everyone finds their post in her afresh.
		for (TPair<FString, TObjectPtr<ASpaceNpc>>& Each : CrewAboard)
		{
			if (IsValid(Each.Value) && !Each.Value->IsDead())
			{
				Each.Value->Destroy();
			}
		}
		CrewAboard.Reset();
		CrewShip = Kind.Id;
	}
	for (auto It = CrewAboard.CreateIterator(); It; ++It)
	{
		const bool bDead = IsValid(It.Value()) && It.Value()->IsDead();
		if (bDead)
		{
			Announce(FString::Printf(TEXT("%s HAS BEEN KILLED"), *It.Key().ToUpper()));
			Economy.Dismiss(It.Key());
			Economy.CrewMorale(-10.0); // (the rest take it hard)
		}
		if (bDead || !Economy.Crew().ContainsByPredicate([&It](const FSpaceCrew& Each) { return Each.Name == It.Key(); }))
		{
			if (FSpacePerson* Gone = Factions.Named(It.Key()))
			{
				Gone->bKeep = false;
				Gone->bAlive = Gone->bAlive && !bDead;
			}
			// (The dead are left where they fell.)
			if (IsValid(It.Value()) && !bDead)
			{
				It.Value()->Destroy();
			}
			It.RemoveCurrent();
		}
	}
	TSet<int32> PostsTaken;
	for (int32 Index = 0; Index < Economy.Crew().Num() && Kind.bWalkIn && Kind.Berths > 0 && !ASpaceNpc::AreNpcsDisabled(); ++Index)
	{
		const FSpaceCrew& Each = Economy.Crew()[Index];
		if (Each.bAway)
		{
			continue; // (across in another ship with the boarding party)
		}
		const FString TradeName = FString(FSpaceEconomy::RoleName(Each.Role)).ToLower();
		// Their post: one meant for their trade if the ship has one free, else any free, else by the pilot.
		int32 Post = -1;
		for (int32 Pass = 0; Pass < 2 && Post < 0; ++Pass)
		{
			for (int32 Which = 0; Which < Kind.Posts.Num() && Post < 0; ++Which)
			{
				if (!PostsTaken.Contains(Which) && (Pass == 1 || Kind.Posts[Which].Role == TradeName))
				{
					Post = Which;
				}
			}
		}
		PostsTaken.Add(Post);
		if (!CrewAboard.Contains(Each.Name))
		{
			ASpaceNpc* Person = GetWorld()->SpawnActor<ASpaceNpc>();
			const FVector At = Kind.Posts.IsValidIndex(Post) ? Kind.Posts[Post].AtM : Kind.StandBySeatM - FVector(1.0 + 0.7 * Index, 0.0, 0.0);
			// Someone of the game's own, with a pack of their trade's things; kept with the game.
			FSpacePerson* Who = Factions.Named(Each.Name);
			if (!Who)
			{
				Who = &Factions.Stranger(ESpaceFaction::None, Each.Skill, TradeName, Each.Model, GetTypeHash(Each.Name));
				Who->Name = Each.Name;
				Who->Pack.Title = Each.Name;
				Who->bKeep = true;
			}
			static const TCHAR* Says[] = {TEXT("have the turret: anything hostile in reach gets shot at"), TEXT("keep her machinery in trim: what breaks, I go and mend, while the spares last"),
				TEXT("plot the jumps: we burn less fuel my way"), TEXT("do the bargaining: we pay less and get more"), TEXT("keep the ship: nobody comes aboard her that you have not asked"),
				TEXT("fly what you give me to fly")};
			Person->Stand(Each.Model, GetTypeHash(Each.Name), Ship->FromShipM(At), Ship->GetActorForwardVector(), Ship->GetActorUpVector(), -1, /*bDeferAppearance=*/true);
			Person->Board(Ship, At, Each.Name, TradeName, FString::Printf(TEXT("%s. I %s."), FSpaceEconomy::RoleName(Each.Role), Says[FMath::Clamp(static_cast<int32>(Each.Role), 0, 5)]));
			Person->Bind(Who->Id, Who->Name, FString());
			Person->SetTrade(static_cast<int32>(Each.Role), Each.Skill);
			if (Kind.Posts.IsValidIndex(Post))
			{
				Person->SetPost(Kind.Posts[Post]);
			}
			CrewAboard.Add(Each.Name, Person);
		}
	}
	// Her turrets are worked by the gunners at them: aboard a ship that can be walked in, those at their posts (not
	// away, down, or sent to fight boarders); in a small one, every gunner signed on.
	int32 GunnersAboard = 0;
	for (const FSpaceCrew& Each : Economy.Crew())
	{
		if (Each.Role != FSpaceCrew::ERole::Gunner || Each.bAway)
		{
			continue;
		}
		const ASpaceNpc* Hand = Kind.bWalkIn ? CrewAboard.FindRef(Each.Name).Get() : nullptr;
		GunnersAboard += !Kind.bWalkIn || (Hand && !Hand->IsOutOfIt() && Hand->Duty().Kind == ASpaceNpc::FDuty::EKind::Post) ? 1 : 0;
	}
	Ship->SetGunners(GunnersAboard);
	TickBoarding(DeltaSeconds);
	TickBoardingAction(DeltaSeconds);
	TickAwayParty();
	TickParty(DeltaSeconds);
	TickCompany(DeltaSeconds);
	TickMessTalk(DeltaSeconds);
	TickPrizeMoney(DeltaSeconds);
	TickHelm(DeltaSeconds);
	TickFires(DeltaSeconds);
	TickGroundAssault(DeltaSeconds);
	TickShakedown(DeltaSeconds);
	TickHail();
	TickInspection(DeltaSeconds);
	TickHunters(DeltaSeconds);
	TickRaid(DeltaSeconds);
	TickTraffic(DeltaSeconds);
	TickOutcrops(DeltaSeconds);
	TickHolds();
	TickFlightDeck(DeltaSeconds);
	TickWing(DeltaSeconds);
	Ship->SetCrewSkills(Economy.Skill(FSpaceCrew::ERole::Gunner), Economy.Skill(FSpaceCrew::ERole::Engineer), Economy.Skill(FSpaceCrew::ERole::Navigator));
}

int32 ASpaceGameMode::DockedPlace() const
{
	if (!Ship || !Ship->IsLanded())
	{
		return -1;
	}
	const FVector ShipLoc = Ship->GetActorLocation();
	const ASpaceShip::FPad* Pad = Ship->PadInReach();
	if (Pad && FVector::Dist(Pad->CentreCm, ShipLoc) < Pad->SizeM * 80.0 && Economy.MarketAt(Pad->Place))
	{
		return Pad->Place;
	}
	// A ship too large for pads (such as the Citadel) docks from open ground within 500 m of a port site.
	if (!PadTakes(Ship->Class().Id) || Ship->Class().HullHalfM.X > 50.0)
	{
		constexpr double OpenGroundDockCm = 50000.0;
		if (Pad && FVector::Dist(Pad->CentreCm, ShipLoc) <= OpenGroundDockCm && Economy.MarketAt(Pad->Place))
		{
			return Pad->Place;
		}
		if (const ASpaceSite* Site = SiteNear(ShipLoc, OpenGroundDockCm))
		{
			if (Economy.MarketAt(Site->PlaceIndex()))
			{
				return Site->PlaceIndex();
			}
		}
		for (const TObjectPtr<ASpaceGreybox>& StandIn : Greyboxes)
		{
			if (StandIn && FVector::Dist(StandIn->GetActorLocation(), ShipLoc) <= OpenGroundDockCm && Economy.MarketAt(StandIn->Place()))
			{
				return StandIn->Place();
			}
		}
	}
	return -1;
}

void ASpaceGameMode::SaveGame()
{
	if (bScripted)
	{
		return; // the checks start from the same state every time, and leave no trace
	}
	const TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("books"), Economy.Save());
	Root->SetStringField(TEXT("meridian"), SpaceMeridianChoice::Site());
	SaveReception(Root);
	FSpaceShuttle::Save(*this,Root);
	Root->SetNumberField(TEXT("place"), SavedPlace);
	Root->SetNumberField(TEXT("star"), StarHere());
	Root->SetNumberField(TEXT("fuel"), Ship ? Ship->JumpFuel() : 1.0);
	Root->SetNumberField(TEXT("hull"), Ship ? Ship->HullLevel() : 1.0);
	Root->SetBoolField(TEXT("ramp_shut"), Ship && Ship->HasRampDoor() && !Ship->IsRampGoingOpen());
	Root->SetBoolField(TEXT("auto_gear"), !Ship || Ship->bAutoGear);
	if (Ship)
	{
		Root->SetObjectField(TEXT("machinery"), Ship->Machinery().Save());
	}
	TArray<TSharedPtr<FJsonValue>> Ships;
	for (const FKeptShip& Kept : LaidUp)
	{
		const TSharedRef<FJsonObject> Each = MakeShared<FJsonObject>();
		Each->SetStringField(TEXT("class"), Kept.Class);
		Each->SetNumberField(TEXT("place"), Kept.Place);
		Each->SetNumberField(TEXT("fuel"), Kept.Fuel);
		Each->SetNumberField(TEXT("hull"), Kept.Hull);
		if (Kept.Machinery.IsValid())
		{
			Each->SetObjectField(TEXT("machinery"), Kept.Machinery);
		}
		if (Kept.Cargo.IsValid())
		{
			Each->SetObjectField(TEXT("cargo"), Kept.Cargo);
		}
		Each->SetStringField(TEXT("pilot"), Kept.Pilot);
		Ships.Add(MakeShared<FJsonValueObject>(Each));
	}
	Root->SetArrayField(TEXT("laid_up"), Ships);
	Root->SetNumberField(TEXT("deck_fighters"), DeckFighters);
	Root->SetNumberField(TEXT("prize_owed"), PrizeOwed);
	Root->SetNumberField(TEXT("prize_since"), PrizeOwedSince);
	Root->SetStringField(TEXT("prize_for"), PrizeFor);
	Root->SetObjectField(TEXT("pack"), PlayerPack.Save());
	Root->SetObjectField(TEXT("factions"), Factions.Save());
	Root->SetObjectField(TEXT("skills"), Skill.Save());
	Root->SetObjectField(TEXT("surveys"), SurveyBook.Save());
	if (Sim.IsBuilt())
	{
		Root->SetObjectField(TEXT("world"), Sim.Save());
	}
	FString Text;
	FJsonSerializer::Serialize(Root, TJsonWriterFactory<>::Create(&Text));
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(SavePath()), true);
	FFileHelper::SaveStringToFile(Text, *SavePath());
}

void ASpaceGameMode::WriteTestSave()
{
	// -LoadMove=write: the game is kept at a Meridian pad, with a ship laid up there, a job to deliver there, a filed survey site and an
	// open bearing. A second copy stays beside it. -LoadMove=read, in a later build: nothing is written, that copy is loaded as it is.
	FString Move;
	FParse::Value(FCommandLine::Get(), TEXT("LoadMove="), Move);
	const FString Aside = FPaths::ChangeExtension(SavePath(), TEXT("moved.json"));
	if (!Move.IsEmpty()) { LoadTestPlace = FSpaceSystem::Meridian; }
	if (Move == TEXT("read"))
	{
		const bool bThere = IFileManager::Get().Copy(*SavePath(), *Aside) == COPY_OK;
		UE_LOG(LogTemp, Display, TEXT("[loadmove] the game kept before: %s"), bThere ? *Aside : TEXT("MISSING"));
		return;
	}
	// A game as it would be kept after a day's trading, landed at the station.
	Economy.Pay(4321);
	Economy.Load(ESpaceGood::Alloys, 5);
	const bool bMove = Move == TEXT("write");
	if (bMove)
	{
		// (Goods she has not got aboard, so that the job is still open after the landing.)
		FSpaceJob Errand;
		Errand.Kind = FSpaceJob::EKind::Supply;
		Errand.From = FSpaceSystem::Station;
		Errand.To = FSpaceSystem::Meridian;
		Errand.Good = ESpaceGood::Produce;
		Errand.Tonnes = 7;
		Errand.Reward = 900;
		Errand.Deadline = 1.e7;
		Errand.Title = TEXT("LoadMove");
		Economy.Post(Errand);
		for (const FSpaceJob* Each : Economy.Board(FSpaceSystem::Station))
		{
			if (Each->Title == Errand.Title) { Economy.Take(Each->Id); break; }
		}
	}
	const TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetStringField(TEXT("books"), Economy.Save());
	Root->SetStringField(TEXT("meridian"), SpaceMeridianChoice::Site());
	SaveReception(Root);
	FSpaceShuttle::Save(*this,Root);
	Root->SetNumberField(TEXT("place"), FSpaceSystem::Station);
	// (-LoadElsewhere: kept instead at a port in another system, the first a lane or more away.)
	if (FParse::Param(FCommandLine::Get(), TEXT("LoadElsewhere")) && Sim.IsBuilt())
	{
		for (const FSpaceSettlement& Town : Sim.Settlements())
		{
			if (LoadTestPlace < 0 && Town.Star != Sim.HomeStar() && Economy.MarketAt(Town.Place))
			{
				LoadTestPlace = Town.Place;
				LoadTestStar = Town.Star;
			}
		}
		Root->SetNumberField(TEXT("place"), LoadTestPlace);
		Root->SetNumberField(TEXT("star"), LoadTestStar);
		UE_LOG(LogTemp, Display, TEXT("[loadaway] the game is kept at %s, in the %s system"), *Sim.PlaceName(LoadTestPlace), Sim.Stars().IsValidIndex(LoadTestStar) ? *Sim.Stars()[LoadTestStar].Name : TEXT("?"));
	}
	Root->SetNumberField(TEXT("fuel"), 0.42);
	Root->SetNumberField(TEXT("hull"), 0.8);
	const ASpaceSite* Port = bMove ? SiteOf(FSpaceSystem::Meridian) : nullptr;
	if (bMove)
	{
		Root->SetNumberField(TEXT("place"), FSpaceSystem::Meridian);
		const TSharedRef<FJsonObject> Parked = MakeShared<FJsonObject>();
		Parked->SetStringField(TEXT("class"), TEXT("shrike_v7"));
		Parked->SetNumberField(TEXT("place"), FSpaceSystem::Meridian);
		Parked->SetNumberField(TEXT("fuel"), 0.7);
		Parked->SetNumberField(TEXT("hull"), 0.9);
		Root->SetArrayField(TEXT("laid_up"), {MakeShared<FJsonValueObject>(Parked)});
	}
	if (Port && Planet && !Port->Pads().IsEmpty())
	{
		SpaceSurvey::FBook Notes;
		if (Notes.Suggest(*Planet, Port->Pads()[0].CentreCm, 1))
		{
			const SpaceSurvey::FSite First = *Notes.Lead();
			Notes.Add(First);
			Notes.File();
			Notes.Suggest(*Planet, Port->Pads()[0].CentreCm, 1);
		}
		Root->SetObjectField(TEXT("surveys"), Notes.Save());
	}
	FString Text;
	FJsonSerializer::Serialize(Root, TJsonWriterFactory<>::Create(&Text));
	IFileManager::Get().MakeDirectory(*FPaths::GetPath(SavePath()), true);
	FFileHelper::SaveStringToFile(Text, *SavePath());
	if (bMove)
	{
		UE_LOG(LogTemp, Display, TEXT("[loadmove] kept at %s: %s"), *Aside, FFileHelper::SaveStringToFile(Text, *Aside) ? TEXT("ok") : TEXT("FAILED"));
	}
	// (And the books are set back, so that what is found afterwards can only have come from the file.)
	SetUpBooks();
}

bool ASpaceGameMode::LoadGame()
{
	FString Text;
	TSharedPtr<FJsonObject> Root;
	if ((bScripted && !bLoadTest) || FParse::Param(FCommandLine::Get(), TEXT("NewGame")) || !FFileHelper::LoadFileToString(Text, *SavePath())
		|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid() || !Economy.Load(Root->GetStringField(TEXT("books"))))
	{
		return false;
	}
	LoadReception(Root);
	FSpaceShuttle::Load(*this,Root);
	SavedPlace = static_cast<int32>(Root->GetNumberField(TEXT("place")));
	SavedStar = -1;
	Root->TryGetNumberField(TEXT("star"), SavedStar);
	SavedStarPlace = SavedPlace; // (SavedPlace is put to where the game starts, before the world is up and the kept system can be gone back to)
	SavedFuel = Root->GetNumberField(TEXT("fuel"));
	SavedHull = Root->GetNumberField(TEXT("hull"));
	bSavedRampShut = false;
	Root->TryGetBoolField(TEXT("ramp_shut"), bSavedRampShut);
	bSavedAutoGear = true;
	Root->TryGetBoolField(TEXT("auto_gear"), bSavedAutoGear);
	const TSharedPtr<FJsonObject>* Part = nullptr;
	if (Root->TryGetObjectField(TEXT("machinery"), Part))
	{
		SavedMachinery = *Part; // put into the ship when it has been built
	}
	double Fighters = 0.0;
	Root->TryGetNumberField(TEXT("deck_fighters"), Fighters);
	Root->TryGetNumberField(TEXT("prize_owed"), PrizeOwed);
	Root->TryGetNumberField(TEXT("prize_since"), PrizeOwedSince);
	Root->TryGetStringField(TEXT("prize_for"), PrizeFor);
	DeckFighters = static_cast<int32>(Fighters);
	const TArray<TSharedPtr<FJsonValue>>* Ships = nullptr;
	if (Root->TryGetArrayField(TEXT("laid_up"), Ships))
	{
		LaidUp.Reset();
		for (const TSharedPtr<FJsonValue>& Value : *Ships)
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			if (!Each.IsValid() || !SpaceShips::Has(Each->GetStringField(TEXT("class"))))
			{
				continue;
			}
			FKeptShip Kept;
			Kept.Class = Each->GetStringField(TEXT("class"));
			Kept.Place = static_cast<int32>(Each->GetNumberField(TEXT("place")));
			Kept.Fuel = Each->GetNumberField(TEXT("fuel"));
			Kept.Hull = Each->GetNumberField(TEXT("hull"));
			Each->TryGetStringField(TEXT("pilot"), Kept.Pilot);
			const TSharedPtr<FJsonObject>* Inner = nullptr;
			if (Each->TryGetObjectField(TEXT("machinery"), Inner))
			{
				Kept.Machinery = *Inner;
			}
			if (Each->TryGetObjectField(TEXT("cargo"), Inner))
			{
				Kept.Cargo = *Inner;
			}
			LaidUp.Add(Kept);
		}
	}
	if (Root->TryGetObjectField(TEXT("pack"), Part))
	{
		PlayerPack.Load(*Part);
	}
	if (Root->TryGetObjectField(TEXT("factions"), Part))
	{
		Factions.Load(*Part);
		// (Games from before the new city do not say which one they were kept in.)
		FString Town = TEXT("meridian_v2");
		Root->TryGetStringField(TEXT("meridian"), Town);
		if (Town != SpaceMeridianChoice::Site()) { Factions.Rehouse(FSpaceSystem::Meridian); }
	}
	if (Root->TryGetObjectField(TEXT("world"), Part))
	{
		Sim.Load(*Part, &Factions);
		for (const int32 Place : Sim.FoundedMarkets(Economy))
		{
			Economy.LoadStocksOf(Root->GetStringField(TEXT("books")), Place);
		}
	}
	if (Root->TryGetObjectField(TEXT("surveys"), Part))
	{
		SurveyBook.Load(*Part);
		if (Planet) { SurveyBook.OntoTheLand(*Planet); }
		for (const auto& World : LandableWorlds) { if (World.Value && World.Value != Planet) { SurveyBook.OntoTheLand(*World.Value); } }
	}
	else
	{
		SurveyBook = {};
	}
	if (Root->TryGetObjectField(TEXT("skills"), Part))
	{
		Skill.Load(*Part);
	}
	UE_LOG(LogTemp, Display, TEXT("[books] game loaded: day %d, %d cr, at place %d"), Economy.Day(), Economy.Credits(), SavedPlace);
	return true;
}
