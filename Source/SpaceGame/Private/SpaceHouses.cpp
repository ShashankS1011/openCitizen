// The lords' houses: feasts and marriages.
//
// A ruler whose realm is at peace and whose treasury is full now and then holds a feast at their seat, three days of it:
// the realm's lords who are free gather there (a lord or two of friendly realms besides), and it costs the treasury.
// The realm's lords come away the more loyal; and at a feast, now and then, a marriage is made between a lord of the
// house holding it and one of a friendly realm's, joining the two houses: their realms get on the better for it and
// make war on each other less readily, and a lord married into another realm is likelier to go over to it.
//
// The player, there in port during a feast, is at it: every lord there thinks a little better of them each day, and
// those not married may be courted (once a day each). A lord courted twice, who thinks well enough of the player (and
// of whose realm the player is in good standing, and not wanted by), may be asked to marry them: they bring a dowry,
// think well of the player from then on, their realm is the warmer to the player, and as the player's spouse they see
// to the player's lands (a little more comes in from them).

#include "SpaceWorld.h"

#include "Dom/JsonObject.h"
#include "SpaceEconomy.h"
#include "SpaceFactions.h"

namespace SpaceHousesPart
{
	constexpr double HDay = FSpaceEconomy::DaySeconds;
	constexpr int32 FeastDays = 3;
	constexpr int32 FactionCount = static_cast<int32>(ESpaceFaction::Count);
	constexpr int32 GoodCount = static_cast<int32>(ESpaceGood::Count);
	constexpr double Hour = FSpaceWorld::HourSeconds;
	int32 I(const ESpaceFaction Which) { return static_cast<int32>(Which); }
}

const FSpaceFeast* FSpaceWorld::FeastAt(const int32 Place) const
{
	return Feasts.FindByPredicate([Place](const FSpaceFeast& Each) { return Each.Place == Place; });
}

const FSpaceFeast* FSpaceWorld::FeastOf(const int32 LordId) const
{
	return Feasts.FindByPredicate([LordId](const FSpaceFeast& Each) { return Each.Guests.Contains(LordId); });
}

int32 FSpaceWorld::Ties(const ESpaceFaction A, const ESpaceFaction B) const
{
	if (A == B)
	{
		return 0;
	}
	int32 Count = 0;
	for (const FSpaceLord& Who : Nobles)
	{
		const FSpaceLord* Wed = Who.Faction == A && Who.Spouse > 0 ? Lord(Who.Spouse) : nullptr;
		Count += Wed && Wed->Faction == B ? 1 : 0;
	}
	return Count;
}

void FSpaceWorld::Marry(FSpaceLord& A, FSpaceLord& B, FSpaceFactions& Factions)
{
	A.Spouse = B.Id;
	B.Spouse = A.Id;
	++MarriageCount;
	if (A.Faction != B.Faction && A.Faction < ESpaceFaction::Count && B.Faction < ESpaceFaction::Count)
	{
		Factions.Sour(A.Faction, B.Faction, 15.0);
	}
}

bool FSpaceWorld::HoldFeast(const ESpaceFaction Host, FSpaceFactions& Factions)
{
	using namespace SpaceHousesPart;
	FSpaceRealm& Mine = RealmOf(Host);
	const int32 Seat = Capital(Host, Factions);
	const FSpaceLord* Ruler = Lord(Mine.Ruler);
	if (Seat < 0 || !Ruler || FeastAt(Seat) || Feasts.ContainsByPredicate([Host](const FSpaceFeast& Each) { return Each.Host == Host; }))
	{
		return false;
	}
	FSpaceFeast Feast;
	Feast.Host = Host;
	Feast.Place = Seat;
	Feast.Until = Clock + FeastDays * HDay;
	int32 Others = 0;
	for (const FSpaceLord& Who : Nobles)
	{
		if (Who.bPlayer || Who.HeldBy < ESpaceFaction::Count || Who.Fleet > 0 || FeastOf(Who.Id))
		{
			continue;
		}
		// The realm's own lords, and a friend or two from realms that get on with it.
		const bool bOwn = Who.Faction == Host;
		const bool bFriend = !bOwn && Who.Faction < ESpaceFaction::Count && !IsPirate(Who.Faction) && !Factions.AtWar(Host, Who.Faction) && Factions.Between(Host, Who.Faction) > 5.0
			&& Others < 3 && Chance() < 0.5;
		if (bOwn || bFriend)
		{
			Feast.Guests.Add(Who.Id);
			Others += bFriend ? 1 : 0;
		}
	}
	Mine.Treasury -= 2500 + 400 * Feast.Guests.Num();
	LastFeast.Add(I(Host), Clock);
	++FeastCount;
	Tell(FString::Printf(TEXT("%s is holding a feast at %s: %d lords are gathering there for three days."), *Ruler->Name, *NameOf(Seat), Feast.Guests.Num()), Clock, Seat, Factions);
	Feasts.Add(Feast);
	return true;
}

void FSpaceWorld::HousesDaily(FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	using namespace SpaceHousesPart;
	// The feasts going on: the realm's lords the more loyal, the player (if there) the better thought of; and the ones
	// ending, perhaps with a marriage made.
	for (int32 Index = Feasts.Num() - 1; Index >= 0; --Index)
	{
		FSpaceFeast& Feast = Feasts[Index];
		for (const int32 Id : Feast.Guests)
		{
			FSpaceLord* Who = FindLord(Id);
			if (!Who)
			{
				continue;
			}
			Who->Loyalty = FMath::Min(Who->Loyalty + (Who->Faction == Feast.Host ? 2.0 : 0.0), 100.0);
			if (PlayerPort == Feast.Place)
			{
				Who->Opinion = FMath::Min(Who->Opinion + 2.0, 100.0);
			}
		}
		if (Clock < Feast.Until)
		{
			continue;
		}
		if (Chance() < 0.5)
		{
			// A match: one of the host's house, one of a friend's (or, failing a friend there, two of the realm's own).
			// (Rulers marry too: that is what alliances are made of.)
			FSpaceLord* Ours = nullptr;
			FSpaceLord* Theirs = nullptr;
			for (const int32 Id : Feast.Guests)
			{
				FSpaceLord* Who = FindLord(Id);
				if (!Who || Who->Spouse != -1 || Who->Id == PlayerSpouse)
				{
					continue;
				}
				if (Who->Faction == Feast.Host && !Ours)
				{
					Ours = Who;
				}
				else if (Who->Faction != Feast.Host && !Theirs)
				{
					Theirs = Who;
				}
			}
			if (!Theirs)
			{
				for (const int32 Id : Feast.Guests)
				{
					FSpaceLord* Who = FindLord(Id);
					Theirs = !Theirs && Who && Who != Ours && Who->Spouse == -1 && Who->Id != PlayerSpouse && Who->Faction == Feast.Host ? Who : Theirs;
				}
			}
			if (Ours && Theirs)
			{
				Marry(*Ours, *Theirs, Factions);
				Tell(Ours->Faction == Theirs->Faction ? FString::Printf(TEXT("%s and %s were married at %s."), *Ours->Name, *Theirs->Name, *NameOf(Feast.Place))
					: FString::Printf(TEXT("%s of the %s and %s of the %s were married at %s: the two houses are joined."), *Ours->Name, FSpaceFactions::Info(Ours->Faction).Short,
					*Theirs->Name, FSpaceFactions::Info(Theirs->Faction).Short, *NameOf(Feast.Place)), Clock, Feast.Place, Factions);
			}
		}
		Feasts.RemoveAt(Index);
	}
	// A spouse thinks well of the player, whatever else.
	if (FSpaceLord* Wed = FindLord(PlayerSpouse))
	{
		Wed->Opinion = FMath::Max(Wed->Opinion, 60.0);
	}
	// New feasts: a ruler at peace, with money to spare, ten days or more since the last.
	for (int32 Index = 0; Index < FactionCount; ++Index)
	{
		const ESpaceFaction Host = static_cast<ESpaceFaction>(Index);
		if (!FSpaceFactions::Exists(Host) || IsPirate(Host) || Realm(Host).Treasury < 15000 || Chance() > 0.06)
		{
			continue;
		}
		const double* Last = LastFeast.Find(Index);
		if (Last && Clock - *Last < 10.0 * HDay)
		{
			continue;
		}
		bool bAtWar = false;
		for (int32 Other = 0; Other < FactionCount && !bAtWar; ++Other)
		{
			bAtWar = Other != Index && MakesWar(static_cast<ESpaceFaction>(Other)) && Factions.AtWar(Host, static_cast<ESpaceFaction>(Other));
		}
		if (!bAtWar)
		{
			HoldFeast(Host, Factions);
		}
	}
}

FString FSpaceWorld::Court(const int32 LordId, FSpaceFactions& Factions)
{
	FSpaceLord* Who = FindLord(LordId);
	const FSpaceFeast* Feast = FeastOf(LordId);
	if (!Who || Who->bPlayer)
	{
		return TEXT("there is nobody to court");
	}
	if (!Feast || Feast->Place != PlayerPort)
	{
		return TEXT("lords are courted at feasts: be at one they are at");
	}
	if (Who->Spouse != -1)
	{
		return TEXT("they are married");
	}
	if (Clock - Who->LastCourted < SpaceHousesPart::HDay * 0.9 && Who->LastCourted > 0.0)
	{
		return TEXT("you have spent time with them today already");
	}
	if (Who->Opinion < -10.0)
	{
		return TEXT("they want nothing to do with you");
	}
	Who->LastCourted = Clock;
	Courted.FindOrAdd(LordId) += 1;
	// (A persuasive pilot, and one of renown, makes the better impression; the honourable care for the pilot's name.)
	Who->Opinion = FMath::Min(Who->Opinion + 4.0 + PersuadeLevel * 0.8 + FMath::Min(Renown / 100.0, 3.0) - (Who->Honour > 20 && SuspicionOf(Who->Faction) > 35.0 ? 6.0 : 0.0), 100.0);
	Tell(FString::Printf(TEXT("You spent the evening with %s at %s."), *Who->Name, *NameOf(Feast->Place)), Clock, Feast->Place, Factions);
	return FString();
}

FString FSpaceWorld::CannotPropose(const int32 LordId, const FSpaceFactions& Factions) const
{
	const FSpaceLord* Who = Lord(LordId);
	if (!Who || Who->bPlayer)
	{
		return TEXT("there is nobody to ask");
	}
	if (PlayerSpouse > 0)
	{
		return TEXT("you are married");
	}
	if (Who->Spouse != -1)
	{
		return TEXT("they are married");
	}
	if (TimesCourted(LordId) < 2)
	{
		return TEXT("court them first, at feasts, twice at least");
	}
	if (Who->Opinion < 45.0)
	{
		return TEXT("they do not think well enough of you yet");
	}
	if (Renown < 120)
	{
		return TEXT("you are not known enough to marry into a house");
	}
	if (Who->Faction < ESpaceFaction::Count && (Factions.Tier(Who->Faction) < ESpaceStanding::Liked || SuspicionOf(Who->Faction) >= 70.0))
	{
		return FString::Printf(TEXT("the %s would not have it: be Liked by them, and not wanted"), FSpaceFactions::Info(Who->Faction).Short);
	}
	const FSpaceLord* Me = Lord(PlayerId);
	if (Me && Me->Faction < ESpaceFaction::Count && Who->Faction < ESpaceFaction::Count && Factions.AtWar(Me->Faction, Who->Faction))
	{
		return TEXT("your realms are at war");
	}
	return FString();
}

FString FSpaceWorld::Propose(const int32 LordId, FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	const FString Why = CannotPropose(LordId, Factions);
	if (!Why.IsEmpty())
	{
		return Why;
	}
	FSpaceLord* Who = FindLord(LordId);
	// (The greedy bring less; the honourable, more.)
	const int32 Dowry = FMath::Clamp(FMath::RoundToInt32(Who->Purse * (0.35 + Who->Honour / 400.0 - Who->Greed / 600.0)), 500, 8000);
	Who->Purse = FMath::Max(Who->Purse - Dowry, 0);
	Economy.Pay(Dowry);
	PlayerSpouse = Who->Id;
	Who->Spouse = PlayerId > 0 ? PlayerId : -2;
	if (FSpaceLord* Me = FindLord(PlayerId))
	{
		Me->Spouse = Who->Id;
	}
	++MarriageCount;
	Who->Opinion = FMath::Max(Who->Opinion, 75.0);
	if (Who->Faction < ESpaceFaction::Count)
	{
		Factions.Adjust(Who->Faction, 15.0, TEXT("you married into one of their houses"));
	}
	AddRenown(30);
	Tell(FString::Printf(TEXT("You are married to %s of the %s, who brings a dowry of %d cr."), *Who->Name, Who->Faction < ESpaceFaction::Count ? FSpaceFactions::Info(Who->Faction).Short : TEXT("free"),
		Dowry), Clock, -1, Factions);
	return FString();
}

TSharedRef<FJsonObject> FSpaceWorld::SaveHouses() const
{
	const TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
	Out->SetNumberField(TEXT("spouse"), PlayerSpouse);
	Out->SetNumberField(TEXT("feasts_held"), FeastCount);
	Out->SetNumberField(TEXT("marriages"), MarriageCount);
	TArray<TSharedPtr<FJsonValue>> List;
	for (const FSpaceFeast& Feast : Feasts)
	{
		const TSharedRef<FJsonObject> Each = MakeShared<FJsonObject>();
		Each->SetNumberField(TEXT("host"), static_cast<int32>(Feast.Host));
		Each->SetNumberField(TEXT("place"), Feast.Place);
		Each->SetNumberField(TEXT("until"), Feast.Until);
		TArray<TSharedPtr<FJsonValue>> Guests;
		for (const int32 Id : Feast.Guests)
		{
			Guests.Add(MakeShared<FJsonValueNumber>(Id));
		}
		Each->SetArrayField(TEXT("guests"), Guests);
		List.Add(MakeShared<FJsonValueObject>(Each));
	}
	Out->SetArrayField(TEXT("feasts"), List);
	TArray<TSharedPtr<FJsonValue>> Last;
	for (const TPair<int32, double>& Each : LastFeast)
	{
		const TSharedRef<FJsonObject> Item = MakeShared<FJsonObject>();
		Item->SetNumberField(TEXT("realm"), Each.Key);
		Item->SetNumberField(TEXT("at"), Each.Value);
		Last.Add(MakeShared<FJsonValueObject>(Item));
	}
	Out->SetArrayField(TEXT("last"), Last);
	TArray<TSharedPtr<FJsonValue>> Suits;
	for (const TPair<int32, int32>& Each : Courted)
	{
		const TSharedRef<FJsonObject> Item = MakeShared<FJsonObject>();
		Item->SetNumberField(TEXT("lord"), Each.Key);
		Item->SetNumberField(TEXT("times"), Each.Value);
		Suits.Add(MakeShared<FJsonValueObject>(Item));
	}
	Out->SetArrayField(TEXT("courted"), Suits);
	return Out;
}

void FSpaceWorld::LoadHouses(const TSharedPtr<FJsonObject>& From)
{
	Feasts.Reset();
	LastFeast.Reset();
	Courted.Reset();
	PlayerSpouse = -1;
	if (!From.IsValid())
	{
		return;
	}
	double Number = -1.0;
	PlayerSpouse = From->TryGetNumberField(TEXT("spouse"), Number) ? static_cast<int32>(Number) : -1;
	FeastCount = From->TryGetNumberField(TEXT("feasts_held"), Number) ? static_cast<int32>(Number) : 0;
	MarriageCount = From->TryGetNumberField(TEXT("marriages"), Number) ? static_cast<int32>(Number) : 0;
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (From->TryGetArrayField(TEXT("feasts"), List))
	{
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			if (!Each.IsValid())
			{
				continue;
			}
			FSpaceFeast Feast;
			Feast.Host = static_cast<ESpaceFaction>(static_cast<int32>(Each->GetNumberField(TEXT("host"))));
			Feast.Place = static_cast<int32>(Each->GetNumberField(TEXT("place")));
			Feast.Until = Each->GetNumberField(TEXT("until"));
			const TArray<TSharedPtr<FJsonValue>>* Guests = nullptr;
			if (Each->TryGetArrayField(TEXT("guests"), Guests))
			{
				for (const TSharedPtr<FJsonValue>& Id : *Guests)
				{
					Feast.Guests.Add(static_cast<int32>(Id->AsNumber()));
				}
			}
			Feasts.Add(Feast);
		}
	}
	if (From->TryGetArrayField(TEXT("last"), List))
	{
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			if (const TSharedPtr<FJsonObject> Each = Value->AsObject(); Each.IsValid())
			{
				LastFeast.Add(static_cast<int32>(Each->GetNumberField(TEXT("realm"))), Each->GetNumberField(TEXT("at")));
			}
		}
	}
	if (From->TryGetArrayField(TEXT("courted"), List))
	{
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			if (const TSharedPtr<FJsonObject> Each = Value->AsObject(); Each.IsValid())
			{
				Courted.Add(static_cast<int32>(Each->GetNumberField(TEXT("lord"))), static_cast<int32>(Each->GetNumberField(TEXT("times"))));
			}
		}
	}
}

// --- what people say of their place -------------------------------------------------------------------------------

TArray<TPair<FString, FString>> FSpaceWorld::TalkOf(const int32 Place, const FSpaceFactions& Factions, const bool bTrusted) const
{
	using namespace SpaceHousesPart;
	TArray<TPair<FString, FString>> Said;
	const FSpaceSettlement* Town = Settlement(Place);
	if (!Town)
	{
		return Said;
	}
	const auto Say = [&Said](const TCHAR* Glyph, const FString& Line) { Said.Add(TPair<FString, FString>(FString::Printf(TEXT("\"%s\""), *Line), Glyph)); };
	const ESpaceFaction Owner = Factions.Owner(Place);
	const TCHAR* Ours = Owner < ESpaceFaction::Count ? FSpaceFactions::Info(Owner).Short : TEXT("nobody");
	// Shut in.
	const TArray<const FSpaceFleet*> AtGates = Besiegers(Place);
	if (AtGates.Num() > 0)
	{
		Say(TEXT("star"), FString::Printf(TEXT("We're shut in. %s %s been at us %.0f hours now, and the garrison's down to %.0f."), *AtGates[0]->Name, AtGates.Num() > 1 ? TEXT("and others have") : TEXT("has"),
			FMath::Max((Clock - Town->SiegeSince) / Hour, 0.0), Town->Garrison));
	}
	// Sickness, and what is short or plentiful.
	if (Clock < Town->SickUntil)
	{
		Say(TEXT("jobs"), FString::Printf(TEXT("It's %s. Half the port's down with it. Medicine's worth its weight here."), *Town->Sickness));
	}
	TArray<FString> Short;
	for (int32 Good = 0; Good < GoodCount; ++Good)
	{
		if (Town->Short[Good] > 0.2)
		{
			Short.Add(FString(FSpaceEconomy::Good(static_cast<ESpaceGood>(Good)).Name).ToLower());
		}
	}
	if (Short.Num() > 0)
	{
		Say(TEXT("market"), FString::Printf(TEXT("We're going without %s. Whoever brings it in names their price."), *FString::Join(Short, TEXT(" and "))));
	}
	if (Clock < Town->PlentyUntil)
	{
		Say(TEXT("market"), TEXT("Best harvest in years. Produce is going for nothing."));
	}
	if (Clock < Town->StrikeUntil)
	{
		Say(TEXT("yard"), TEXT("Half the works are stopped. The workers have walked out."));
	}
	if (Clock < Town->WreckedUntil)
	{
		Say(TEXT("yard"), TEXT("Somebody wrecked the works. Security's been turning the place over."));
	}
	// The slips.
	for (const FSpaceOrder& Each : Book)
	{
		if (Each.Yard != Place)
		{
			continue;
		}
		FString Waiting;
		for (int32 Good = 0; Good < GoodCount; ++Good)
		{
			Waiting = Waiting.IsEmpty() && Each.Need[Good] >= 1.0 ? FString(FSpaceEconomy::Good(static_cast<ESpaceGood>(Good)).Name).ToLower() : Waiting;
		}
		Say(TEXT("yard"), Waiting.IsEmpty() ? FString::Printf(TEXT("There's %s on the slips for the %s. Coming along."), FSpaceWorld::ClassName(Each.Class), FSpaceFactions::Info(Each.Buyer).Short)
			: FString::Printf(TEXT("There's %s on the slips for the %s, waiting on %s."), FSpaceWorld::ClassName(Each.Class), FSpaceFactions::Info(Each.Buyer).Short, *Waiting));
		break;
	}
	// Who holds it, and how they came by it.
	const FSpaceLord* Holder = Lord(Town->Lord);
	if (Town->Native < ESpaceFaction::Count && Owner != Town->Native && Owner < ESpaceFaction::Count)
	{
		Say(TEXT("person"), FString::Printf(TEXT("The %s took this place from the %s. People haven't forgotten."), Ours, FSpaceFactions::Info(Town->Native).Short));
	}
	else if (Holder && !Holder->bRuler)
	{
		Say(TEXT("person"), FString::Printf(TEXT("%s holds it for the %s.%s"), *Holder->Name, Ours, Holder->bPlayer ? TEXT(" That's you, isn't it?") : TEXT("")));
	}
	if (Town->Tax >= 2)
	{
		Say(TEXT("credits"), FString::Printf(TEXT("The %s tax us to the bone."), Ours));
	}
	// The mood.
	if (Town->Unrest > 70.0)
	{
		Say(TEXT("person"), TEXT("There'll be trouble here soon. Mark me."));
	}
	else if (Town->Unrest > 40.0)
	{
		Say(TEXT("person"), TEXT("People grumble. More than they used to."));
	}
	else if (Town->Unrest < 20.0 && Town->Prosperity > 60.0)
	{
		Say(TEXT("person"), TEXT("Folk are content enough. Work's steady."));
	}
	if (Town->Prosperity < 30.0)
	{
		Say(TEXT("market"), TEXT("Times are hard. You can see it in the faces."));
	}
	if (Town->Heat > 2.0)
	{
		Say(TEXT("lock"), TEXT("They took people from here not long ago. Nobody's seen them since."));
	}
	if (Town->Watch > 60.0)
	{
		Say(TEXT("scan"), TEXT("Security's everywhere. Watch what you say, and who to."));
	}
	// The realm's business: wars, feasts.
	if (Owner < ESpaceFaction::Count)
	{
		TArray<FString> Foes;
		for (int32 Index = 0; Index < static_cast<int32>(ESpaceFaction::Count); ++Index)
		{
			const ESpaceFaction Other = static_cast<ESpaceFaction>(Index);
			if (Other != Owner && FSpaceFactions::Exists(Other) && !IsPirate(Other) && Factions.AtWar(Owner, Other))
			{
				Foes.Add(FSpaceFactions::Info(Other).Short);
			}
		}
		if (Foes.Num() > 0)
		{
			Say(TEXT("star"), FString::Printf(TEXT("We're at war with the %s. Every hauler's asked where they've been."), *FString::Join(Foes, TEXT(" and the "))));
		}
	}
	if (const FSpaceFeast* Here = FeastAt(Place))
	{
		const FSpaceLord* Host = Lord(Realm(Here->Host).Ruler);
		Say(TEXT("star"), FString::Printf(TEXT("%s is feasting here. Half the lords of the realm are in port."), Host ? *Host->Name : TEXT("The ruler")));
	}
	else
	{
		for (const FSpaceFeast& Each : Feasts)
		{
			if (Each.Host == Owner)
			{
				Say(TEXT("star"), FString::Printf(TEXT("Our lords are all off to the feast at %s."), *NameOf(Each.Place)));
				break;
			}
		}
	}
	// Raiders about.
	const ESpaceFaction Clan = PirateClanIn(Town->Star);
	if (Clan < ESpaceFaction::Count && Clan != Owner)
	{
		Say(TEXT("lock"), FString::Printf(TEXT("%s raiders have been seen. Don't fly alone if you can help it."), FSpaceFactions::Info(Clan).Short));
	}
	// The underground, to one who is trusted.
	if (const FSpaceMovement* Front = Movement(Town->CellsFor); Front && !Front->bGone && Town->Cells > 0.5)
	{
		Say(TEXT("lock"), bTrusted ? FString::Printf(TEXT("There are people here who'd see the %s gone. %s, they call themselves. That's all I'll say."), FSpaceFactions::Info(Front->Against).Short, *Front->Name)
			: FString(TEXT("Some talk of better days. Not to strangers.")));
	}
	if (Said.IsEmpty())
	{
		Say(TEXT("person"), TEXT("Quiet. Nothing much happens here."));
	}
	return Said;
}
