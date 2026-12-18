// Lords as people: what they think of the player and why, what they ask of them, and what they will do for them.
//
// Each lord has an opinion of the player (-100 to 100) that moves with what the player does: work for their realm,
// their kin ransomed, gifts (prized by the greedy), favours done; ships of their realm brought down. Now and then a lord
// wants something: money for their debts or their projects, or goods for a fief of theirs going short (a job on Helion's
// boards). With a good opinion they tell the player what they know of their realm's security (eyes in their places for a
// week); a ruler grants land to a well-thought-of lord of their own realm who asks; and a lord who thinks well of the
// player and little of their own ruler can be won over to the player's movement, bringing what they hold with them.

#include "SpaceWorld.h"

#include "SpaceEconomy.h"
#include "SpaceFactions.h"

namespace SpaceLordsPart
{
	constexpr double LoDay = FSpaceEconomy::DaySeconds;
}

FString FSpaceWorld::FavourText(const FSpaceLord& Who) const
{
	switch (Who.Favour)
	{
	case FSpaceLord::EFavour::Money:
		return FString::Printf(TEXT("short of money: %d cr would see them right, and they would not forget it"), Who.FavourAmount);
	case FSpaceLord::EFavour::Goods:
		return FString::Printf(TEXT("wants %d t of %s brought to %s, whose people are going without"), Who.FavourAmount,
			*FString(FSpaceEconomy::Good(Who.FavourGood).Name).ToLower(), *NameOf(Who.FavourPlace));
	default:
		return FString();
	}
}

void FSpaceWorld::LordsDaily(FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	for (FSpaceLord& Who : Nobles)
	{
		if (Who.bPlayer)
		{
			continue;
		}
		// What they think of the player fades back toward nothing, slowly.
		Who.Opinion *= 0.985;
		if (Who.Favour != FSpaceLord::EFavour::None && Clock > Who.FavourUntil)
		{
			Who.Favour = FSpaceLord::EFavour::None;
		}
		if (Who.Favour != FSpaceLord::EFavour::None || Who.HeldBy < ESpaceFaction::Count || Chance() > 0.12)
		{
			continue;
		}
		// A fief of theirs in Helion going short of a staple: goods. Short of money, or greedy: money.
		int32 Hungry = -1;
		ESpaceGood Lacking = ESpaceGood::Produce;
		for (const FSpaceSettlement& Town : Towns)
		{
			if (Town.Lord != Who.Id || (Town.Star != Home && Town.Star != Local()) || !Economy.MarketAt(Town.Place))
			{
				continue;
			}
			for (const ESpaceGood Staple : {ESpaceGood::Produce, ESpaceGood::Water, ESpaceGood::Medicine})
			{
				if (Town.Short[static_cast<int32>(Staple)] > 0.2)
				{
					Hungry = Town.Place;
					Lacking = Staple;
				}
			}
		}
		if (Hungry >= 0)
		{
			Who.Favour = FSpaceLord::EFavour::Goods;
			Who.FavourPlace = Hungry;
			Who.FavourGood = Lacking;
			Who.FavourAmount = 6 + static_cast<int32>(Roll() % 9);
		}
		else if (Who.Purse < 1500 || Who.Greed > 60)
		{
			Who.Favour = FSpaceLord::EFavour::Money;
			Who.FavourAmount = (3 + static_cast<int32>(Roll() % 6)) * 500;
		}
		Who.FavourUntil = Clock + 3.0 * SpaceLordsPart::LoDay;
	}
}

void FSpaceWorld::PostLordWork(FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	for (const FSpaceLord& Who : Nobles)
	{
		const int32 Key = LordKeys + Who.Id;
		if (Who.Favour != FSpaceLord::EFavour::Goods || !Economy.MarketAt(Who.FavourPlace))
		{
			Economy.Withdraw(Key);
			continue;
		}
		if (Economy.Posted(Key))
		{
			continue;
		}
		FSpaceJob Job;
		Job.Kind = FSpaceJob::EKind::Supply;
		Job.From = Who.FavourPlace;
		Job.To = Who.FavourPlace;
		Job.Good = Who.FavourGood;
		Job.Tonnes = Who.FavourAmount;
		Job.Reward = FMath::RoundToInt32(Job.Tonnes * FSpaceEconomy::Good(Who.FavourGood).BasePrice * 1.6) + 200;
		Job.Deadline = Who.FavourUntil;
		Job.Giver = static_cast<int32>(Who.Faction);
		Job.WorldKey = Key;
		Job.Title = FString::Printf(TEXT("For %s: %d t of %s to %s"), *Who.Name, Job.Tonnes, *FString(FSpaceEconomy::Good(Who.FavourGood).Name).ToLower(), *NameOf(Who.FavourPlace));
		Job.Text = FString::Printf(TEXT("%s's people at %s are going without. They will pay, and they will remember who brought it."), *Who.Name, *NameOf(Who.FavourPlace));
		Economy.Post(Job);
	}
}

void FSpaceWorld::LordWorkDone(const FSpaceJobResult& Result)
{
	if (Result.WorldKey < LordKeys || Result.WorldKey >= LordKeys + 100000)
	{
		return;
	}
	if (FSpaceLord* Who = FindLord(Result.WorldKey - LordKeys))
	{
		if (Result.bDone)
		{
			Who->Opinion = FMath::Clamp(Who->Opinion + 18.0, -100.0, 100.0);
			Who->Favour = FSpaceLord::EFavour::None;
		}
	}
}

void FSpaceWorld::ShipOfTheirs(const ESpaceFaction Of)
{
	for (FSpaceLord& Who : Nobles)
	{
		if (Who.Faction == Of && !Who.bPlayer)
		{
			Who.Opinion = FMath::Clamp(Who.Opinion - 2.0, -100.0, 100.0);
		}
	}
}

void FSpaceWorld::DoneForRealm(const ESpaceFaction Of)
{
	for (FSpaceLord& Who : Nobles)
	{
		if (Who.Faction == Of && !Who.bPlayer)
		{
			Who.Opinion = FMath::Clamp(Who.Opinion + 1.5, -100.0, 100.0);
		}
	}
}

FString FSpaceWorld::GiveGift(const int32 LordId, const int32 Credits, FSpaceEconomy& Economy)
{
	FSpaceLord* Who = FindLord(LordId);
	if (!Who || Who->bPlayer)
	{
		return TEXT("there is nobody to give it to");
	}
	if (Credits <= 0 || !Economy.Spend(Credits))
	{
		return TEXT("you have not that much");
	}
	// The greedy prize it most; the honourable a little less, and less each time.
	const double Worth = Credits / 100.0 * (0.5 + Who->Greed / 100.0) * (Who->Honour > 20 ? 0.7 : 1.0) / (1.0 + Who->Gifts / 20000.0);
	Who->Opinion = FMath::Clamp(Who->Opinion + FMath::Min(Worth, 25.0), -100.0, 100.0);
	Who->Purse += Credits;
	Who->Gifts += Credits;
	return FString();
}

FString FSpaceWorld::DoMoneyFavour(const int32 LordId, FSpaceEconomy& Economy)
{
	FSpaceLord* Who = FindLord(LordId);
	if (!Who || Who->Favour != FSpaceLord::EFavour::Money)
	{
		return TEXT("they want no money of you");
	}
	if (!Economy.Spend(Who->FavourAmount))
	{
		return FString::Printf(TEXT("it would take %d cr"), Who->FavourAmount);
	}
	Who->Purse += Who->FavourAmount;
	Who->Opinion = FMath::Clamp(Who->Opinion + 15.0 + Who->FavourAmount / 400.0, -100.0, 100.0);
	Who->Favour = FSpaceLord::EFavour::None;
	return FString();
}

FString FSpaceWorld::AskWhatTheyKnow(const int32 LordId, FSpaceFactions& Factions)
{
	FSpaceLord* Who = FindLord(LordId);
	if (!Who || Who->bPlayer)
	{
		return TEXT("there is nobody to ask");
	}
	if (Who->Opinion < 30.0)
	{
		return TEXT("they do not trust you with that");
	}
	if (Clock - Who->LastAudience < SpaceLordsPart::LoDay)
	{
		return TEXT("they have told you what they know: ask again another day");
	}
	Who->LastAudience = Clock;
	int32 Places = 0;
	for (const FSpaceSettlement& Town : Towns)
	{
		if (Factions.Owner(Town.Place) == Who->Faction && (Town.Lord == Who->Id || Places < 2))
		{
			// As good as a contact there for a week.
			Secret.RemoveAll([&Town](const FSpaceAgent& Agent) { return Agent.bPlayers && Agent.Place == Town.Place; });
			FSpaceAgent Ear;
			Ear.Id = NextAgent++;
			Ear.Name = Who->Name;
			Ear.Kind = FSpaceAgent::EKind::Informer;
			Ear.Place = Town.Place;
			Ear.bPlayers = true;
			Ear.Since = Clock;
			Secret.Add(Ear);
			++Places;
		}
	}
	// (Telling tales of their own realm's security costs them a little loyalty to it.)
	Who->Loyalty -= 3.0;
	return Places > 0 ? FString() : FString(TEXT("they know nothing worth telling"));
}

FString FSpaceWorld::AskForLand(const int32 LordId, FSpaceFactions& Factions)
{
	const FSpaceLord* Ruler = Lord(LordId);
	const FSpaceLord* Me = Lord(PlayerId);
	if (!Ruler || !Ruler->bRuler || !Me || Me->Faction != Ruler->Faction)
	{
		return TEXT("only the ruler of your own realm can give you land");
	}
	if (Towns.ContainsByPredicate([this](const FSpaceSettlement& Each) { return Each.Lord == PlayerId; }))
	{
		return TEXT("you hold land already: earn more in war");
	}
	if (Ruler->Opinion < 40.0 || PlayerRank < 3 || Renown < 100)
	{
		return FString::Printf(TEXT("they think you have not earned it yet (they think %.0f of you; you are of rank %d and renown %d)"), Ruler->Opinion, PlayerRank, Renown);
	}
	for (FSpaceSettlement& Town : Towns)
	{
		if (Factions.Owner(Town.Place) == Ruler->Faction && Town.Lord == Ruler->Id && !Town.bCapital)
		{
			Town.Lord = -1;
			Grant(Town.Place, Ruler->Faction, PlayerId, Factions);
			return FString();
		}
	}
	return TEXT("they hold nothing they can spare");
}

FString FSpaceWorld::WinOver(const int32 LordId, FSpaceFactions& Factions)
{
	FSpaceLord* Who = FindLord(LordId);
	if (!Who || Who->bPlayer)
	{
		return TEXT("there is nobody to ask");
	}
	const FSpaceMovement* Mine = Fronts.FindByPredicate([](const FSpaceMovement& Each) { return Each.bPlayerLeads && !Each.bGone; });
	if (!Mine || Mine->Faction >= ESpaceFaction::Count)
	{
		return TEXT("you lead nothing for them to come over to");
	}
	if (Who->Faction == Mine->Faction)
	{
		return TEXT("they are one of yours already");
	}
	if (Who->bRuler)
	{
		return TEXT("a ruler does not go over to anyone");
	}
	if (Who->HeldBy < ESpaceFaction::Count)
	{
		return TEXT("they are held prisoner");
	}
	if (Who->Opinion < 45.0)
	{
		return FString::Printf(TEXT("they do not think enough of you (%.0f)"), Who->Opinion);
	}
	if (Who->Loyalty > 25.0 + Who->Honour * 0.3)
	{
		return FString::Printf(TEXT("they are too loyal to the %s (%.0f)"), FSpaceFactions::Info(Who->Faction).Short, Who->Loyalty);
	}
	const ESpaceFaction Was = Who->Faction;
	Suspect(Was, 30.0, FString::Printf(TEXT("turning %s"), *Who->Name), Factions);
	Defect(*Who, Mine->Faction, Factions);
	if (!Factions.AtWar(Mine->Faction, Was))
	{
		Factions.DeclareWar(Was, Mine->Faction, Clock);
	}
	Who->Opinion = FMath::Clamp(Who->Opinion + 10.0, -100.0, 100.0);
	return FString();
}

// --- the player's own host -----------------------------------------------------------------------------

const FSpaceFleet* FSpaceWorld::PlayerHost() const
{
	const FSpaceLord* Me = Lord(PlayerId);
	const FSpaceFleet* Host = Me ? Fleet(Me->Fleet) : nullptr;
	return Host && Host->State != FSpaceFleet::EState::Gone ? Host : nullptr;
}

FString FSpaceWorld::RaisePlayerHost(FSpaceFactions& Factions)
{
	FSpaceLord* Me = FindLord(PlayerId);
	if (!Me || Me->Faction >= ESpaceFaction::Count || !MakesWar(Me->Faction))
	{
		return TEXT("you are no lord of a realm that makes war");
	}
	if (PlayerHost())
	{
		return TEXT("your host is out already");
	}
	if (PlayerRank < 3 || Renown < 120)
	{
		return FString::Printf(TEXT("nobody would follow you yet: rank 3 and renown 120 (you have %d and %d)"), PlayerRank, Renown);
	}
	// Raised at a place of the player's own, or the realm's seat.
	int32 Seat = -1;
	for (const FSpaceSettlement& Town : Towns)
	{
		Seat = Town.Lord == PlayerId && Factions.Owner(Town.Place) == Me->Faction && !UnderSiege(Town.Place) ? Town.Place : Seat;
	}
	Seat = Seat >= 0 ? Seat : Capital(Me->Faction, Factions);
	if (Seat < 0)
	{
		return TEXT("your realm has nowhere to raise it");
	}
	Me->Renown = Renown;
	RaiseHost(*Me, Seat, Factions);
	if (!PlayerHost())
	{
		return TEXT("the realm has neither the ships laid up nor the money for them");
	}
	Tell(FString::Printf(TEXT("You have raised a host of %d ships at %s."), PlayerHost()->Ships, *NameOf(Seat)), Clock, Seat, Factions);
	return FString();
}

FString FSpaceWorld::SendPlayerHost(const int32 Target, FSpaceFactions& Factions)
{
	const FSpaceLord* Me = Lord(PlayerId);
	FSpaceFleet* Host = Me ? FindFleet(Me->Fleet) : nullptr;
	if (!Host || Host->State == FSpaceFleet::EState::Gone)
	{
		return TEXT("you have no host out");
	}
	if (!Settlement(Target) || !Factions.AtWar(Factions.Owner(Target), Host->Faction))
	{
		return TEXT("your realm is not at war with whoever holds it");
	}
	Host->Goal = Target;
	return FString();
}

FString FSpaceWorld::StandDownPlayerHost()
{
	const FSpaceLord* Me = Lord(PlayerId);
	FSpaceFleet* Host = Me ? FindFleet(Me->Fleet) : nullptr;
	if (!Host || Host->State == FSpaceFleet::EState::Gone)
	{
		return TEXT("you have no host out");
	}
	// (Home, and stood down there: see DecideHost.)
	Host->Goal = -2;
	return FString();
}

// --- fleet battles fought where the player is: settling them in the world -------------------------------------------

void FSpaceWorld::RoutFleet(const int32 FleetId)
{
	FSpaceFleet* Each = FindFleet(FleetId);
	if (!Each || Each->State == FSpaceFleet::EState::Gone)
	{
		return;
	}
	Each->Hurt = FMath::Min(Each->Hurt + 0.3, 1.0);
	Each->Goal = -1;
	Each->At = Each->Home >= 0 ? Each->Home : Each->At;
	Each->State = FSpaceFleet::EState::Docked;
	Each->Wait = 0.0;
}

void FSpaceWorld::ReinforceFleet(const int32 FleetId, const int32 Count, const double Strength)
{
	if (FSpaceFleet* Each = FindFleet(FleetId); Each && Each->State != FSpaceFleet::EState::Gone)
	{
		Each->Ships += Count;
		Each->Strength += Strength;
	}
}

void FSpaceWorld::AddReserve(const ESpaceFaction Of, const double Strength)
{
	if (Of < ESpaceFaction::Count)
	{
		RealmOf(Of).Reserve += Strength;
	}
}

int32 FSpaceWorld::SpawnHost(const ESpaceFaction Of, const int32 Place, const int32 Count, FSpaceFactions& Factions)
{
	FSpaceFleet& Host = NewFleet(FSpaceFleet::EKind::Host, Of, Place, Count);
	for (FSpaceLord& Who : Nobles)
	{
		if (Who.Faction == Of && !Who.bPlayer && Who.Fleet <= 0 && Who.HeldBy >= ESpaceFaction::Count)
		{
			Host.Lord = Who.Id;
			Host.Captain = Who.Name;
			Host.Name = FString::Printf(TEXT("%s's host"), *Who.Name);
			Who.Fleet = Host.Id;
			break;
		}
	}
	(void)Factions;
	return Host.Id;
}

void FSpaceWorld::PlaceFleet(const int32 FleetId, const int32 Place, const bool bInPort)
{
	if (FSpaceFleet* Each = FindFleet(FleetId))
	{
		// (Out on station there, not in port: as a host is at a place not its own; or in port there, staying.)
		Each->At = Each->From = Each->To = Place;
		Each->State = bInPort ? FSpaceFleet::EState::Docked : FSpaceFleet::EState::Working;
		Each->Wait = 1.0e6;
		Each->Goal = -1;
	}
}
