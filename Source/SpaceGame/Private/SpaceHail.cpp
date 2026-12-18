// Hailing other ships: X from the pilot's seat, with a ship locked and no fight of hers on, opens a channel to it. Its
// people answer by who they are and how they stand with her: news from a patrol or a hauler (what has been happening
// lately, where the hauler is bound); raiders answer with static. A hauler can be told to put its cargo out the lock to
// her: piracy. Whether its captain does is by the odds as he sees them (her ship and her wing against his own and any
// of his people near); either way his people take it badly (as if she had fired on them), and the talk of it gets about.
// Paid, the goods come out of what the hauler's fleet carries in the world; refused, the hauler runs for it.

#include "SpaceGameMode.h"

#include "GameFramework/PlayerController.h"
#include "SpaceBattle.h"
#include "SpaceEconomy.h"
#include "SpaceFactions.h"
#include "SpaceFleet.h"
#include "SpaceItems.h"
#include "SpaceShip.h"
#include "SpaceWorld.h"

TArray<FString> ASpaceGameMode::NewsToTell(const int32 Count) const
{
	// The latest that is not her own doing, newest first.
	TArray<FString> Lines;
	const TArray<FSpaceNews>& Heard = Factions.Heard();
	for (int32 Index = Heard.Num() - 1; Index >= 0 && Lines.Num() < Count; --Index)
	{
		if (!Heard[Index].bPlayers && !Heard[Index].Line.IsEmpty())
		{
			Lines.Add(Heard[Index].Line);
		}
	}
	return Lines;
}

double ASpaceGameMode::CargoDemandChance(const ASpaceRaider* Hauler) const
{
	if (!Hauler || !Ship || !Battle)
	{
		return 0.0;
	}
	// Hers: her ship as it stands, and her own fighters out. His: his own ships and any of his people's near him.
	double Hers = 1.2 * (0.4 + 0.3 * (Ship->Shield() + Ship->HullLevel()));
	for (const ASpaceRaider* Wing : Battle->Escorts())
	{
		Hers += Wing && Wing->IsAlive() && !Wing->IsRecalled() ? 1.0 + 0.25 * Wing->Grade() : 0.0;
	}
	double His = 0.0;
	for (const ASpaceRaider* Each : Battle->Craft())
	{
		if (Each && Each->IsAlive() && !Each->HasFled() && Each->Faction() == Hauler->Faction() && FVector::Dist(Each->GetActorLocation(), Hauler->GetActorLocation()) < 2000000.0)
		{
			His += Each->Part() == ESpaceCraftRole::Hauler ? 0.3 : 1.0 + 0.25 * Each->Grade();
		}
	}
	// Already shot up by her: the readier to give it.
	const double Shaken = (1.0 - Hauler->HullShare()) * 0.4 + (Hauler->WasPlayers() ? 0.15 : 0.0);
	return FMath::Clamp(0.15 + 0.25 * (Hers / FMath::Max(His, 0.3) - 1.0) + Shaken, 0.05, 0.9);
}

ASpaceGameMode::EHailDemand ASpaceGameMode::DemandCargo(ASpaceRaider* Hauler, int32& OutTonnes)
{
	OutTonnes = 0;
	if (!Hauler || !Hauler->IsAlive() || Hauler->HasFled() || Hauler->Part() != ESpaceCraftRole::Hauler || IsConvoyCraft(Hauler))
	{
		return EHailDemand::NoOne;
	}
	if (const double* At = HailedAt.Find(Hauler); At && GetWorld()->GetTimeSeconds() < *At + 30.0)
	{
		return EHailDemand::TooSoon;
	}
	HailedAt.Add(Hauler, GetWorld()->GetTimeSeconds());
	const ESpaceFaction Theirs = Hauler->Faction();
	const double Chance = CargoDemandChance(Hauler);
	const bool bPays = FMath::FRand() < Chance;
	// Piracy, paid or not: his people take it as they would shots fired, and it is talked of.
	if (Theirs < ESpaceFaction::Count)
	{
		Factions.Attacked(Theirs);
		Announce(Factions.TakeNews());
	}
	// His people suspect her the more (their patrols the likelier to stop her); any of their fighters near enough to see
	// it come for her.
	if (Theirs < ESpaceFaction::Count && Sim.IsBuilt())
	{
		Sim.SuspectPlayer(Theirs, 6.0, TEXT("held up haulers"), Factions);
	}
	int32 Seen = 0;
	for (ASpaceRaider* Each : Battle ? Battle->Craft() : TArray<ASpaceRaider*>())
	{
		if (Each && Each != Hauler && Each->IsAlive() && !Each->HasFled() && Each->Faction() == Theirs && Each->Part() == ESpaceCraftRole::Fighter && !Each->Command.bActive
			&& FVector::Dist(Each->GetActorLocation(), Hauler->GetActorLocation()) < 3000000.0)
		{
			Each->Provoke();
			++Seen;
		}
	}
	const FString Whose = Theirs < ESpaceFaction::Count ? FString(FSpaceFactions::Info(Theirs).Short) : FString(TEXT("a"));
	if (Seen > 0)
	{
		Announce(FString::Printf(TEXT("%d %s FIGHTERS SAW IT, AND COME FOR YOU"), Seen, *Whose.ToUpper()));
	}
	Rumour(FString::Printf(TEXT("A ship held up %s haulers out in the lanes%s."), *Whose, bPays ? TEXT(" and had their cargo off them") : TEXT("; they ran")), -1, true);
	// Her crew, by their own bent: the upright hands sour at it, the hard cases like it fine.
	const FString Sour = Economy.CrewConscience(-4.0, 2.0, 0.0);
	if (!Sour.IsEmpty())
	{
		Announce(FString::Printf(TEXT("%s DID NOT SIGN ON FOR PIRACY"), *Sour.ToUpper()));
	}
	if (!bPays)
	{
		// He runs for it (and his people near are no friends of hers now).
		Hauler->BreakOff();
		UE_LOG(LogTemp, Display, TEXT("[hail] %s refuses to hand over its cargo (%.0f%%) and runs"), *Hauler->Title(), Chance * 100.0);
		return EHailDemand::Refused;
	}
	// Out the lock to her, as much as her hold takes: from what his fleet carries in the world, or (a hauler the world does
	// not keep the books of) a load of something of the kind his people trade in.
	const int32 Room = Economy.HoldRoom();
	TArray<TPair<ESpaceGood, int32>> Goods;
	if (Hauler->FleetId > 0 && Sim.Fleet(Hauler->FleetId))
	{
		Goods = Sim.Plunder(Hauler->FleetId, FMath::Min(Room, 24));
	}
	else if (Room > 0)
	{
		const int32 Good = static_cast<int32>(GetTypeHash(Hauler->GetName()) % static_cast<uint32>(ESpaceGood::Count));
		Goods.Add(TPair<ESpaceGood, int32>(static_cast<ESpaceGood>(Good), FMath::Min(Room, 6 + static_cast<int32>(GetTypeHash(Hauler->GetName()) % 7u))));
	}
	FString What;
	for (const TPair<ESpaceGood, int32>& Each : Goods)
	{
		const int32 Loaded = Economy.Load(Each.Key, Each.Value);
		OutTonnes += Loaded;
		What += FString::Printf(TEXT("%s%d t of %s"), What.IsEmpty() ? TEXT("") : TEXT(", "), Loaded, *SpaceItems::Type(SpaceItems::OfGood(static_cast<int32>(Each.Key))).Name.ToLower());
	}
	Announce(OutTonnes > 0 ? FString::Printf(TEXT("THEY PUT IT OUT THE LOCK: %s ABOARD"), *What.ToUpper()) : FString(TEXT("THEY PUT IT OUT THE LOCK, BUT YOUR HOLD IS FULL")));
	UE_LOG(LogTemp, Display, TEXT("[hail] %s hands over its cargo (%.0f%%): %s"), *Hauler->Title(), Chance * 100.0, What.IsEmpty() ? TEXT("nothing she had room for") : *What);
	return EHailDemand::Paid;
}

void ASpaceGameMode::OpenHail(ASpaceRaider* Who)
{
	if (!Who || !Ship)
	{
		return;
	}
	const TWeakObjectPtr<ASpaceRaider> Them = Who;
	const bool bHauler = Who->Part() == ESpaceCraftRole::Hauler;
	const ESpaceFaction Theirs = Who->Faction();
	const FString Whose = Theirs < ESpaceFaction::Count ? FString(FSpaceFactions::Info(Theirs).Name) : FString(TEXT("nobody's"));
	const FSpaceFleet* Fleet = Who->FleetId > 0 ? Sim.Fleet(Who->FleetId) : nullptr;
	const FString Bound = Fleet && Fleet->To >= 0 ? Spoken(Fleet->To) : FString();
	const TArray<FString> News = NewsToTell(3);
	const double Chance = bHauler ? CargoDemandChance(Who) : 0.0;
	const bool bFriendly = Theirs < ESpaceFaction::Count && Factions.Tier(Theirs) >= ESpaceStanding::Trusted;
	MenuOpenedFrame = GFrameCounter;
	MenuStack.Open([this, Them, bHauler, Whose, Bound, News, Chance, bFriendly](FSpaceMenuPage& Page)
	{
		ASpaceRaider* Hailed = Them.Get();
		Page.Title = Hailed ? FString::Printf(TEXT("%s answers"), *Hailed->Title()) : FString(TEXT("The channel is dead"));
		Page.Glyph = TEXT("ship");
		Page.Subtitle = FString::Printf(TEXT("A %s %s%s. \"%s\""), *Whose, bHauler ? TEXT("hauler") : TEXT("ship"), Bound.IsEmpty() ? TEXT("") : *FString::Printf(TEXT(", bound for %s"), *Bound),
			bFriendly ? TEXT("Good to see you out here, captain.") : bHauler ? TEXT("We're only hauling. What do you want?") : TEXT("Go ahead."));
		FSpaceMenuRow& Heading = Page.Add(TEXT("What they say is going on"));
		Heading.bHeading = true;
		for (const FString& Line : News)
		{
			Page.Add(Line).Glyph = TEXT("star");
		}
		if (News.IsEmpty())
		{
			Page.Add(TEXT("\"Quiet, lately.\"")).Glyph = TEXT("star");
		}
		if (bHauler && Hailed)
		{
			FSpaceMenuRow& Demand = Page.Add(TEXT("Demand their cargo"));
			Demand.Glyph = TEXT("warning");
			Demand.Hint = FString::Printf(TEXT("piracy: their people will take it badly either way. About %d in 10 they hand it over; if not, they run"), FMath::RoundToInt32(Chance * 10.0));
			Demand.Act = [this, Them]()
			{
				MenuStack.Close();
				int32 Tonnes = 0;
				if (DemandCargo(Them.Get(), Tonnes) == EHailDemand::Refused)
				{
					Announce(TEXT("THEY REFUSE AND RUN FOR IT"));
				}
			};
		}
		Page.Add(TEXT("Close the channel")).Act = [this]() { MenuStack.Close(); };
	});
}

void ASpaceGameMode::TickHail()
{
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const bool bConsole = Ship && Ship->ConsumePanelHail();
	if (!Player || !Ship || !Battle || !Ship->HasPilot() || MenuStack.IsOpen() || Ship->IsMapOpen()
		|| (!bConsole && !Player->WasInputKeyJustPressed(EKeys::X)))
	{
		return;
	}
	// (In a fight she has a side in, X tells the enemy to strike: see SpaceFleetGame.cpp.)
	if (FleetWar.IsValid() && !FleetWar->bOver && FleetWar->PlayerSide >= 0)
	{
		return;
	}
	ASpaceRaider* Who = bConsole ? Ship->RadioContact() : Ship->LockedRaider();
	if (!Who || !Who->IsAlive() || Who->HasFled())
	{
		Announce(TEXT("NOBODY LOCKED TO HAIL"));
	}
	else if (FVector::Dist(Who->GetActorLocation(), Ship->GetActorLocation()) > 3000000.0)
	{
		Announce(FString::Printf(TEXT("%s IS OUT OF HAILING RANGE"), *Who->Title().ToUpper()));
	}
	else if (Who->IsHostile())
	{
		Announce(TEXT("THEY ANSWER WITH STATIC"));
	}
	else
	{
		OpenHail(Who);
	}
}

void ASpaceGameMode::SettleMayday()
{
	const FSpaceFleetBattle* War = FleetWar.Get();
	const int32 Side = MaydaySide;
	MaydaySide = -1;
	if (!War || Side < 0)
	{
		return;
	}
	int32 Saved = 0;
	TMap<ESpaceFaction, int32> SavedOf;
	for (const TWeakObjectPtr<ASpaceRaider>& Each : MaydayCraft)
	{
		if (Each.IsValid() && Each->IsAlive() && !Each->HasFled())
		{
			++Saved;
			++SavedOf.FindOrAdd(Each->Faction());
		}
	}
	MaydayCraft.Reset();
	// Only if she took their part, they came through it, and the raiders were seen off.
	if (War->PlayerSide != Side || War->Winner != Side || Saved == 0)
	{
		UE_LOG(LogTemp, Display, TEXT("[skirmish] the haulers' call: %d came through, she %s"), Saved, War->PlayerSide == Side ? TEXT("took their part") : TEXT("did not take their part"));
		return;
	}
	const int32 Reward = 250 * Saved;
	Economy.Pay(Reward);
	Economy.CrewConscience(2.0, 0.0, 2.0); // (all the better for it, the upright hands most)
	++MaydaysAnswered;
	// Each saved hauler's own people think the better of her.
	for (const TPair<ESpaceFaction, int32>& Each : SavedOf)
	{
		if (Each.Key < ESpaceFaction::Count)
		{
			Factions.Adjust(Each.Key, 2.0 * Each.Value, TEXT("saw raiders off its haulers"));
		}
	}
	const FString Whose = MaydayFaction < ESpaceFaction::Count ? FString(FSpaceFactions::Info(MaydayFaction).Short) : FString(TEXT("Independent"));
	Rumour(FString::Printf(TEXT("A ship answered a mayday and saw raiders off %s haulers."), *Whose), -1, true);
	Announce(FString::Printf(TEXT("THE %s HAULERS THANK YOU: %d CR SENT ACROSS"), *Whose.ToUpper(), Reward));
	UE_LOG(LogTemp, Display, TEXT("[skirmish] the haulers' call: %d came through with her help; %d cr"), Saved, Reward);
}
