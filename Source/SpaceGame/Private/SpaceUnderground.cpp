// The underground: what the people of each place think of those who rule them, and what comes of it in the dark.
//
// A place's unrest follows what is done to it: heavy taxes, hunger, hard times, rule by a power not its own, a
// government's lockdowns and its arrests. Where people are angry enough, cells of an underground form; they grow with
// the anger, with money and with organisers sent among them, and they are hunted by the holder's security, whose
// watch rises with what its informers tell it. Arrests thin the cells and make martyrs (and more anger: as in Andor,
// the crackdown is the movement's best recruiter); the cells kill informers they find; they wreck works and harry
// garrisons; and once they are stronger than the garrison and the people are with them, the place rises and falls to
// the movement, which goes from an underground to a realm at war. A member world whose people have had enough of
// its government's tribute may leave it altogether. The player can join a movement, carry its arms, wreck for it,
// fund it, keep contacts in its places, or found one of their own and call its risings.

#include "SpaceWorld.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "SpaceEconomy.h"
#include "SpaceFactions.h"
#include "SpaceItems.h"
#include "SpaceSystem.h"

namespace SpaceUnderground
{
	constexpr double UgDay = FSpaceEconomy::DaySeconds;
	inline int32 Ix(const ESpaceFaction Which) { return static_cast<int32>(Which); }
	constexpr int32 UgFactions = static_cast<int32>(ESpaceFaction::Count);

	// How much going without each good galls (as the world's own needs reckon it: staples worst).
	const double Galls[] = {1.6, 1.6, 0.6, 0.3, 0.2, 0.5, 0.0, 0.0, 0.1, 0.15};

	// A movement's name: "{P}" is its place's name, "{S}" its system's.
	const TCHAR* NamePatterns[] = {TEXT("{P} Liberation Front"), TEXT("Free {S}"), TEXT("Children of {P}"), TEXT("{S} Patriots"), TEXT("the Unbowed of {P}"),
		TEXT("{S} Resistance"), TEXT("the {P} Commune"), TEXT("the Free {S} Movement"), TEXT("the Partisans of {P}"), TEXT("the {S} Uprising")};
	const TCHAR* ShortNames[] = {TEXT("Front"), TEXT("Free"), TEXT("Children"), TEXT("Patriots"), TEXT("Unbowed"), TEXT("Resistance"), TEXT("Commune"), TEXT("Movement"),
		TEXT("Partisans"), TEXT("Uprising")};
	const TCHAR* Causes[] = {TEXT("bread and fair taxes"), TEXT("an end to occupation"), TEXT("freedom from the Commonwealth's tribute"), TEXT("the workers' own works"),
		TEXT("an end to the lockdowns"), TEXT("justice for the arrested")};
	const TCHAR* AgentGiven[] = {TEXT("Ama"), TEXT("Bix"), TEXT("Cass"), TEXT("Dren"), TEXT("Esk"), TEXT("Fia"), TEXT("Gorrin"), TEXT("Hale"), TEXT("Imre"), TEXT("Jory"),
		TEXT("Kel"), TEXT("Lira"), TEXT("Maarva"), TEXT("Nemik"), TEXT("Orsa"), TEXT("Pell"), TEXT("Quill"), TEXT("Rael"), TEXT("Sela"), TEXT("Tamsin")};
	const TCHAR* AgentFamily[] = {TEXT("Andrel"), TEXT("Bracken"), TEXT("Corvo"), TEXT("Dace"), TEXT("Ebbing"), TEXT("Farrow"), TEXT("Gaunt"), TEXT("Holloway"),
		TEXT("Ironside"), TEXT("Kestrel"), TEXT("Lorne"), TEXT("Marrow"), TEXT("Nettle"), TEXT("Orrin"), TEXT("Pike"), TEXT("Rook"), TEXT("Sallow"), TEXT("Thorne")};

	FString Fill(const TCHAR* Pattern, const FString& Place, const FString& Star)
	{
		FString PlaceWord = Place.ToLower();
		PlaceWord = PlaceWord.Left(1).ToUpper() + PlaceWord.Mid(1);
		return FString(Pattern).Replace(TEXT("{P}"), *PlaceWord).Replace(TEXT("{S}"), *Star);
	}
}

const FSpaceMovement* FSpaceWorld::MovementOf(const ESpaceFaction Banner) const
{
	return Fronts.FindByPredicate([Banner](const FSpaceMovement& Each) { return Each.Faction == Banner && Banner < ESpaceFaction::Count; });
}

FString FSpaceWorld::UnrestName(const double Unrest)
{
	return Unrest < 20.0 ? TEXT("content") : Unrest < 40.0 ? TEXT("grumbling") : Unrest < 60.0 ? TEXT("restless") : Unrest < 80.0 ? TEXT("angry") : TEXT("seething");
}

double FSpaceWorld::UndergroundPace(const FSpaceSettlement& Town) const
{
	return (Clock < Town.StrikeUntil ? 0.5 : 1.0) * (Clock < Town.WreckedUntil ? 0.3 : 1.0);
}

double FSpaceWorld::UnrestTarget(const FSpaceSettlement& Town, const FSpaceFactions& Factions) const
{
	using namespace SpaceUnderground;
	const ESpaceFaction Owner = Factions.Owner(Town.Place);
	double Target = 8.0;
	Target += Town.Tax == 0 ? -6.0 : Town.Tax >= 2 ? 20.0 : 4.0;
	double Want = 0.0;
	for (int32 Good = 0; Good < UE_ARRAY_COUNT(Galls) && Good < static_cast<int32>(ESpaceGood::Count); ++Good)
	{
		Want += Town.Short[Good] * Galls[Good];
	}
	Target += Want * 35.0;
	Target += (55.0 - Town.Prosperity) * 0.35;
	// Ruled by someone not their own: the more so by pirates.
	if (Town.Native < ESpaceFaction::Count && Owner < ESpaceFaction::Count && Owner != Town.Native)
	{
		const FSpaceMovement* Theirs = MovementOf(Owner);
		Target += IsPirate(Owner) ? 40.0 : Theirs ? 0.0 : 28.0; // (liberated by a movement of their own is not occupation)
	}
	if (Realm(Owner).Liege < ESpaceFaction::Count)
	{
		Target += 6.0; // the tribute
	}
	if (Galaxy.IsValidIndex(Town.Star))
	{
		switch (Galaxy[Town.Star].State)
		{
		case ESpaceSystemState::Lockdown: Target += 8.0; break;
		case ESpaceSystemState::Famine: Target += 10.0; break;
		case ESpaceSystemState::Bust: Target += 6.0; break;
		case ESpaceSystemState::Boom: Target -= 6.0; break;
		default: break;
		}
	}
	Target += Town.Heat * 5.0;
	Target -= Town.Garrison / FMath::Max(Town.GarrisonMax, 1.0) * 4.0;
	Target += UnderSiege(Town.Place) ? 8.0 : 0.0;
	return FMath::Clamp(Target, 0.0, 100.0);
}

ESpaceFaction FSpaceWorld::FreeSlot() const
{
	for (int32 Index = static_cast<int32>(ESpaceFaction::FirstGenerated); Index < SpaceUnderground::UgFactions; ++Index)
	{
		if (!FSpaceFactions::Exists(static_cast<ESpaceFaction>(Index)))
		{
			return static_cast<ESpaceFaction>(Index);
		}
	}
	// (All given out: the oldest movement that has come to an end gives up its banner.)
	for (const FSpaceMovement& Each : Fronts)
	{
		if (Each.bGone && Each.Faction < ESpaceFaction::Count)
		{
			return Each.Faction;
		}
	}
	return ESpaceFaction::None;
}

FSpaceMovement& FSpaceWorld::Found(const int32 Place, const ESpaceFaction Against, const FSpaceMovement::EKind Kind, const FString& Named, FSpaceFactions& Factions)
{
	using namespace SpaceUnderground;
	FSpaceSettlement* Town = TownAt(Place);
	FSpaceMovement Front;
	Front.Id = NextMovement++;
	Front.Kind = Kind;
	Front.Against = Against;
	Front.Home = Place;
	Front.Founded = Clock;
	const int32 Pick = static_cast<int32>(Roll() % UE_ARRAY_COUNT(NamePatterns));
	const FString StarName = Town && Galaxy.IsValidIndex(Town->Star) ? Galaxy[Town->Star].Name : FString(TEXT("Helion"));
	Front.Name = Named.IsEmpty() ? Fill(NamePatterns[Pick], NameOf(Place), StarName) : Named;
	Front.Short = Named.IsEmpty() ? FString(ShortNames[Pick]) : Named.Left(14);
	const bool bOccupied = Town && Town->Native < ESpaceFaction::Count && Town->Native != Against;
	Front.Cause = Kind == FSpaceMovement::EKind::Separatist ? FString(Causes[2]) : bOccupied ? FString(Causes[1])
		: FString(Causes[(Roll() % 2 == 0 ? 0 : 3 + Roll() % 3)]);
	Front.Colour = FLinearColor::MakeFromHSV8(static_cast<uint8>(Roll() % 255), 170, 230);
	Front.Faction = FreeSlot();
	if (Front.Faction < ESpaceFaction::Count)
	{
		// Its banner: a faction of the game's like the others, with a realm to fight with once it is in the open.
		if (FSpaceMovement* Old = Fronts.FindByPredicate([&Front](const FSpaceMovement& Each) { return Each.Faction == Front.Faction; }))
		{
			Old->Faction = ESpaceFaction::None;
		}
		FSpaceFactions::Register(Front.Faction, Front.Name, Front.Short, FString::Printf(TEXT("An underground movement for %s, against the %s."), *Front.Cause, FSpaceFactions::Info(Against).Short),
			Front.Colour, TEXT("star"), TEXT("Leader"));
		FSpaceRealm& Banner = RealmOf(Front.Faction);
		Banner = FSpaceRealm();
		Banner.Faction = Front.Faction;
		Banner.Kind = ESpacePolity::Rebels;
		Banner.Treasury = 0;
		Nobles.RemoveAll([&Front](const FSpaceLord& Each) { return Each.Faction == Front.Faction && !Each.bPlayer; });
		AddLords(Front.Faction, 2);
		Front.Leader = Banner.Ruler;
		Factions.Sour(Front.Faction, Against, -60.0);
	}
	if (Town)
	{
		Town->CellsFor = Front.Id;
	}
	Tell(FString::Printf(TEXT("A movement calling itself %s is spreading in %s: it wants %s."), *Front.Name, *NameOf(Place), *Front.Cause), Clock, Place, Factions);
	Fronts.Add(Front);
	return Fronts.Last();
}

void FSpaceWorld::Rise(FSpaceMovement& Front, const int32 Place, FSpaceFactions& Factions)
{
	FSpaceSettlement* Town = TownAt(Place);
	if (!Town || Front.Faction >= ESpaceFaction::Count)
	{
		return;
	}
	// The cells come out with what arms they have: they are the garrison now, and the prisons are opened.
	const double Fighters = Town->Cells * 0.9 + FMath::Min(Front.Arms, 20) * 0.1 + 1.0;
	Front.Arms = FMath::Max(Front.Arms - 10, 0);
	Town->Cells = 0.0;
	Town->Held = 0;
	Town->Heat = 0.0;
	Town->Unrest = 25.0;
	Town->Watch = 10.0;
	Front.bOpen = true;
	++Front.Risings;
	++RisingCount;
	if (!Factions.AtWar(Front.Faction, Front.Against))
	{
		Factions.DeclareWar(Front.Faction, Front.Against, Clock);
	}
	Tell(FString::Printf(TEXT("The people of %s have risen against the %s: %s holds the streets."), *NameOf(Place), FSpaceFactions::Info(Front.Against).Short, *Front.Name), Clock, Place, Factions);
	Fall(Place, Front.Faction, Factions);
	Town->Garrison = Fighters;
	Town->GarrisonMax = FMath::Max(Town->GarrisonMax, Fighters);
	FSpaceRealm& Banner = RealmOf(Front.Faction);
	if (Banner.Capital < 0)
	{
		Banner.Capital = Place;
		Town->bCapital = true;
	}
	Banner.Reserve += 4.0;
	Banner.Treasury += Front.Funds / 2;
	Front.Funds -= Front.Funds / 2;
	RealmOf(Front.Against).Grievance[SpaceUnderground::Ix(Front.Faction)] += 50.0;
}

void FSpaceWorld::Secede(const ESpaceFaction Member, FSpaceFactions& Factions)
{
	FSpaceRealm& Mine = RealmOf(Member);
	const ESpaceFaction Liege = Mine.Liege;
	if (Liege >= ESpaceFaction::Count)
	{
		return;
	}
	Mine.Liege = ESpaceFaction::None;
	Mine.Kind = ESpacePolity::State;
	++SecessionCount;
	Factions.DeclareWar(Liege, Member, Clock);
	Tell(FString::Printf(TEXT("The %s has left the %s: no more tribute, it says, and no more of its lockdowns. The %s calls it treason, and war."),
		FSpaceFactions::Info(Member).Name, FSpaceFactions::Info(Liege).Name, FSpaceFactions::Info(Liege).Short), Clock, Mine.Capital, Factions);
	for (FSpaceSettlement& Town : Towns)
	{
		if (Factions.Owner(Town.Place) == Member)
		{
			Town.Unrest = FMath::Max(Town.Unrest - 20.0, 5.0);
		}
	}
}

void FSpaceWorld::Arrest(FSpaceSettlement& Town, FSpaceFactions& Factions)
{
	const int32 Taken = 1 + static_cast<int32>(Roll() % 3);
	Town.Cells = FMath::Max(Town.Cells - (0.3 + 0.25 * Taken), 0.0);
	Town.Held += Taken;
	Town.Heat += 1.0;
	Town.Unrest = FMath::Min(Town.Unrest + 3.0 * Taken, 100.0); // (every one of them has a family)
	ArrestCount += Taken;
	FSpaceMovement* Front = FindMovement(Town.CellsFor);
	if (Front)
	{
		Front->Arrested += Taken;
	}
	const ESpaceFaction Owner = Factions.Owner(Town.Place);
	if (Front && (Front->bPlayerSworn || Front->bPlayerLeads) && Chance() < 0.3)
	{
		Suspect(Owner, 6.0 * Taken, FString::Printf(TEXT("named by those taken at %s"), *NameOf(Town.Place)), Factions);
	}
	Tell(FString::Printf(TEXT("%d held in %s by the %s's security, as %s."), Taken, *NameOf(Town.Place), FSpaceFactions::Info(Owner).Short,
		Front ? *FString::Printf(TEXT("members of %s"), *Front->Name) : TEXT("agitators")), Clock, Town.Place, Factions);
	// Some of them talk: the movement's own people here are the likelier to be found next.
	for (FSpaceAgent& Agent : Secret)
	{
		if (Agent.Place == Town.Place && Agent.Movement >= 0 && Agent.Kind != FSpaceAgent::EKind::Informer && Chance() < 0.4)
		{
			Agent.Cover -= 0.35;
		}
	}
	const int32 Before = Secret.Num();
	Secret.RemoveAll([&Town](const FSpaceAgent& Agent) { return Agent.Place == Town.Place && Agent.Movement >= 0 && Agent.Kind != FSpaceAgent::EKind::Informer && Agent.Cover <= 0.0; });
	if (Secret.Num() < Before)
	{
		Tell(FString::Printf(TEXT("One of the movement's organisers is among those taken in %s."), *NameOf(Town.Place)), Clock, Town.Place, Factions);
	}
}

void FSpaceWorld::Underground(FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	using namespace SpaceUnderground;
	// Contacts of the player's whose time is up go quiet.
	Secret.RemoveAll([this](const FSpaceAgent& Agent) { return Agent.bPlayers && Clock - Agent.Since > 7.0 * UgDay; });
	for (FSpaceSettlement& Town : Towns)
	{
		const ESpaceFaction Owner = Factions.Owner(Town.Place);
		if (Owner >= ESpaceFaction::Count)
		{
			continue;
		}
		// How its people feel goes the way what is done to them pushes it, a little each day.
		const double Target = UnrestTarget(Town, Factions) + static_cast<double>(static_cast<int32>(Roll() % 7) - 3);
		Town.Unrest = FMath::Clamp(Town.Unrest + (Target - Town.Unrest) * 0.18, 0.0, 100.0);
		Town.Heat *= 0.85;
		const FString Here = NameOf(Town.Place);
		if (Town.Unrest > 60.0 && Clock >= Town.StrikeUntil && Chance() < (Town.Unrest - 60.0) / 120.0)
		{
			Town.StrikeUntil = Clock + UgDay * (1.0 + 2.0 * Chance());
			Tell(FString::Printf(TEXT("A strike in %s: its works are half stopped."), *Here), Clock, Town.Place, Factions);
		}
		if (Town.Unrest > 82.0 && Chance() < (Town.Unrest - 82.0) / 60.0)
		{
			Town.Prosperity = FMath::Max(Town.Prosperity - 4.0, 5.0);
			Town.Garrison *= 0.9;
			Tell(FString::Printf(TEXT("Riots in %s: the %s's garrison is out in the streets."), *Here, FSpaceFactions::Info(Owner).Short), Clock, Town.Place, Factions);
		}
		// Its holder's security: keener the angrier the place and the more its informers tell it, and it costs.
		int32 Informers = 0;
		int32 Organisers = 0;
		int32 Saboteurs = 0;
		for (const FSpaceAgent& Agent : Secret)
		{
			if (Agent.Place == Town.Place)
			{
				Informers += Agent.Kind == FSpaceAgent::EKind::Informer && !Agent.bPlayers && Agent.Master == Owner ? 1 : 0;
				Organisers += Agent.Kind == FSpaceAgent::EKind::Organiser && Agent.Movement == Town.CellsFor ? 1 : 0;
				Saboteurs += Agent.Kind == FSpaceAgent::EKind::Saboteur ? 1 : 0;
			}
		}
		const bool bPolices = !IsPirate(Owner);
		const bool bLockdown = Galaxy.IsValidIndex(Town.Star) && Galaxy[Town.Star].State == ESpaceSystemState::Lockdown;
		const double Known = Town.Cells * FMath::Min(1.0, 0.25 + 0.35 * Informers);
		const double WatchTarget = bPolices ? 8.0 + Town.Unrest * 0.25 + Known * 9.0 + (bLockdown ? 20.0 : 0.0) + (Realm(Owner).Kind == ESpacePolity::Government ? 8.0 : 0.0) : 3.0;
		Town.Watch = FMath::Clamp(Town.Watch + (WatchTarget - Town.Watch) * 0.25, 0.0, 100.0);
		RealmOf(Owner).Treasury -= FMath::RoundToInt32(Town.Watch * 3.0);
		// The cells: they grow with the anger, with money and organisers, and with arms put by; the watch keeps them down.
		FSpaceMovement* Front = FindMovement(Town.CellsFor);
		if (Front && (Front->bGone || (Front->Against != Owner && Front->Faction != Owner)))
		{
			Front = nullptr;
			Town.CellsFor = -1;
		}
		if (Town.Unrest > 32.0 && !(Front && Front->Faction == Owner))
		{
			const double Fed = 1.0 + 0.6 * Organisers + (Front ? FMath::Min(Front->Arms, 20) * 0.02 : 0.0);
			Town.Cells += (Town.Unrest - 32.0) / 100.0 * (1.0 - Town.Watch / 130.0) * Fed * 0.55;
		}
		else
		{
			Town.Cells *= 0.94;
		}
		Town.Cells = Town.Cells < 0.05 ? 0.0 : Town.Cells;
		// Whose they are: a movement against this place's holder near enough to take them in, or a new one.
		if (!Front && Town.Cells > 0.6)
		{
			for (FSpaceMovement& Other : Fronts)
			{
				if (!Other.bGone && Other.Against == Owner && Jumps(StarOf(Other.Home), Town.Star) <= 1)
				{
					Front = &Other;
					Town.CellsFor = Other.Id;
					break;
				}
			}
			if (!Front && Town.Cells > 2.0 && bPolices && Owner != ESpaceFaction::None && !MovementOf(Owner))
			{
				Front = &Found(Town.Place, Owner, FSpaceMovement::EKind::Popular, FString(), Factions);
			}
		}
		// Arrests, the likelier the keener the watch and the more informers there are.
		if (bPolices && Town.Cells > 0.2 && Chance() < FMath::Min(0.55, Town.Watch / 100.0 * (0.25 + 0.3 * Informers)))
		{
			Arrest(Town, Factions);
		}
		// The cells hunt the informers among them; the security puts more where the anger is.
		for (int32 Index = Secret.Num() - 1; Index >= 0; --Index)
		{
			const FSpaceAgent& Agent = Secret[Index];
			if (Agent.Place == Town.Place && Agent.Kind == FSpaceAgent::EKind::Informer && !Agent.bPlayers && Town.Cells > 0.5 && Chance() < Town.Cells * 0.035)
			{
				Tell(FString::Printf(TEXT("%s, an informer for the %s, was found dead in %s."), *Agent.Name, FSpaceFactions::Info(Agent.Master).Short, *Here), Clock, Town.Place, Factions);
				Secret.RemoveAt(Index);
				Town.Watch = FMath::Min(Town.Watch + 12.0, 100.0);
				Town.Heat += 0.5;
			}
		}
		if (bPolices && Town.Unrest > 40.0 && Informers < 2 && Realm(Owner).Treasury > 3000 && Chance() < 0.3)
		{
			FSpaceAgent Agent;
			Agent.Id = NextAgent++;
			Agent.Name = FString::Printf(TEXT("%s %s"), AgentGiven[Roll() % UE_ARRAY_COUNT(AgentGiven)], AgentFamily[Roll() % UE_ARRAY_COUNT(AgentFamily)]);
			Agent.Kind = FSpaceAgent::EKind::Informer;
			Agent.Master = Owner;
			Agent.Place = Town.Place;
			Agent.Since = Clock;
			Secret.Add(Agent);
			RealmOf(Owner).Treasury -= 500;
		}
		if (!Front)
		{
			continue;
		}
		// Wrecking: works stopped, the garrison bled, a yard's ships set back.
		if (Front->Against == Owner && Town.Cells > 1.2 && Chance() < 0.04 * Town.Cells + 0.1 * Saboteurs)
		{
			const int32 What = static_cast<int32>(Roll() % 3);
			FSpaceOrder* AtYard = Book.FindByPredicate([&Town](const FSpaceOrder& Each) { return Each.Yard == Town.Place; });
			if (What == 2 && AtYard)
			{
				AtYard->Hours += 30.0;
				Tell(FString::Printf(TEXT("Sabotage at %s: the %s on the slips set back by days. %s is blamed."), *Here, *FString(ClassName(AtYard->Class)).ToLower(), *Front->Name), Clock, Town.Place, Factions);
			}
			else if (What == 1)
			{
				Town.Garrison = FMath::Max(Town.Garrison - 1.5, 0.5);
				Tell(FString::Printf(TEXT("A bomb at the %s's barracks in %s. %s is blamed."), FSpaceFactions::Info(Owner).Short, *Here, *Front->Name), Clock, Town.Place, Factions);
			}
			else
			{
				Town.WreckedUntil = Clock + UgDay * (1.5 + Chance());
				Tell(FString::Printf(TEXT("Sabotage in %s: its works are stopped. %s is blamed."), *Here, *Front->Name), Clock, Town.Place, Factions);
			}
			++Front->Sabotage;
			Town.Watch = FMath::Min(Town.Watch + 15.0, 100.0);
		}
		// The rising: when the cells are stronger than the garrison, they have arms or numbers enough, and the people are with them.
		if (Front->Against == Owner && Front->Faction < ESpaceFaction::Count && !Front->bPlayerLeads && Town.Unrest > 62.0 && Town.Cells > Town.Garrison * 1.15 + 1.0
			&& (Front->Arms >= 4 || Town.Cells > Town.Garrison * 1.7) && !UnderSiege(Town.Place) && Chance() < 0.5)
		{
			// (An informer among them, and the night is given away.)
			const bool bMole = Secret.ContainsByPredicate([&Town, Front](const FSpaceAgent& Agent) { return Agent.Kind == FSpaceAgent::EKind::Informer && Agent.Movement == Front->Id && Agent.Place == Town.Place; });
			if (bMole && Chance() < 0.5)
			{
				const int32 Taken = 4 + static_cast<int32>(Roll() % 5);
				Town.Cells *= 0.4;
				Town.Held += Taken;
				Town.Heat += 2.0;
				ArrestCount += Taken;
				Front->Arrested += Taken;
				Tell(FString::Printf(TEXT("The rising at %s was betrayed: the %s's security was waiting, and %d of %s's people were taken."), *Here, FSpaceFactions::Info(Owner).Short, Taken,
					*Front->Name), Clock, Town.Place, Factions);
			}
			else
			{
				Rise(*Front, Town.Place, Factions);
			}
		}
	}
	// The movements themselves: dues from their cells, organisers and arms bought with them, and their end.
	for (FSpaceMovement& Front : Fronts)
	{
		if (Front.bGone)
		{
			continue;
		}
		double Strength = 0.0;
		int32 Held = 0;
		int32 Best = -1;
		double BestCells = 0.0;
		for (const FSpaceSettlement& Town : Towns)
		{
			if (Town.CellsFor == Front.Id && Factions.Owner(Town.Place) != Front.Faction)
			{
				Strength += Town.Cells;
				const bool bOrganised = Secret.ContainsByPredicate([&Town, &Front](const FSpaceAgent& Agent) { return Agent.Place == Town.Place && Agent.Movement == Front.Id && Agent.Kind != FSpaceAgent::EKind::Informer; });
				if (!bOrganised && Town.Cells > BestCells)
				{
					BestCells = Town.Cells;
					Best = Town.Place;
				}
			}
			Held += Front.Faction < ESpaceFaction::Count && Factions.Owner(Town.Place) == Front.Faction ? 1 : 0;
		}
		Front.Funds += FMath::RoundToInt32(Strength * 40.0);
		// The security it fights works informers into it: the keener their watch where its cells are, the likelier.
		if (Best >= 0 && !IsPirate(Front.Against) && Chance() < 0.03 + 0.04 * Settlement(Best)->Watch / 50.0
			&& Secret.FilterByPredicate([&Front](const FSpaceAgent& Agent) { return Agent.Kind == FSpaceAgent::EKind::Informer && Agent.Movement == Front.Id; }).Num() < 3)
		{
			FSpaceAgent Mole;
			Mole.Id = NextAgent++;
			Mole.Name = FString::Printf(TEXT("%s %s"), AgentGiven[Roll() % UE_ARRAY_COUNT(AgentGiven)], AgentFamily[Roll() % UE_ARRAY_COUNT(AgentFamily)]);
			Mole.Kind = FSpaceAgent::EKind::Informer;
			Mole.Master = Front.Against;
			Mole.Movement = Front.Id;
			Mole.Place = Best;
			Mole.Since = Clock;
			Secret.Add(Mole);
		}
		const int32 Organisers = Secret.FilterByPredicate([&Front](const FSpaceAgent& Agent) { return Agent.Movement == Front.Id && Agent.Kind != FSpaceAgent::EKind::Informer; }).Num();
		Front.Funds -= Organisers * 60;
		if (!Front.bPlayerLeads)
		{
			if (Best >= 0 && Front.Funds > 800 && Organisers < 6)
			{
				FSpaceAgent Agent;
				Agent.Id = NextAgent++;
				Agent.Name = FString::Printf(TEXT("%s %s"), AgentGiven[Roll() % UE_ARRAY_COUNT(AgentGiven)], AgentFamily[Roll() % UE_ARRAY_COUNT(AgentFamily)]);
				Agent.Kind = Front.Funds > 2500 && Chance() < 0.3 ? FSpaceAgent::EKind::Saboteur : FSpaceAgent::EKind::Organiser;
				Agent.Movement = Front.Id;
				Agent.Place = Best;
				Agent.Since = Clock;
				Secret.Add(Agent);
				Front.Funds -= 600;
			}
			if (Front.Funds > 1500 && Front.Arms < 30)
			{
				Front.Arms += 2; // (from the Kites' back doors, at a price)
				Front.Funds -= 900;
			}
		}
		Front.Funds = FMath::Max(Front.Funds, 0);
		// In the open: its war is paid for from its funds; holding nothing, it goes back underground.
		if (Front.Faction < ESpaceFaction::Count)
		{
			FSpaceRealm& Banner = RealmOf(Front.Faction);
			if (Held > 0)
			{
				Front.bOpen = true;
				Banner.Treasury += Front.Funds / 3;
				Front.Funds -= Front.Funds / 3;
				Banner.Reserve += 0.5 * Held;
				// Won: at peace with the power it fought, and holding its own, it is a state.
				if (!Factions.AtWar(Front.Faction, Front.Against) && Clock - Front.Founded > 3.0 * UgDay && Banner.Kind == ESpacePolity::Rebels)
				{
					Banner.Kind = ESpacePolity::State;
					Tell(FString::Printf(TEXT("%s has won its war with the %s: what it holds is free, and it governs it now."), *Front.Name, FSpaceFactions::Info(Front.Against).Short), Clock, Front.Home, Factions);
				}
			}
			else if (Front.bOpen)
			{
				Front.bOpen = false;
				Tell(FString::Printf(TEXT("%s has lost the last place it held, and gone back underground."), *Front.Name), Clock, Front.Home, Factions);
			}
		}
		if (Strength < 0.1 && Held == 0)
		{
			Front.QuietSince = Front.QuietSince > 0.0 ? Front.QuietSince : Clock;
			if (Clock - Front.QuietSince > 8.0 * UgDay)
			{
				Front.bGone = true;
				Secret.RemoveAll([&Front](const FSpaceAgent& Agent) { return Agent.Movement == Front.Id; });
				Tell(FString::Printf(TEXT("Nothing has been heard of %s for a week: it is broken, or waiting."), *Front.Name), Clock, Front.Home, Factions);
			}
		}
		else
		{
			Front.QuietSince = 0.0;
		}
	}
	// What each power's security suspects of the player fades, and in time they stop hunting them.
	for (int32 Index = 0; Index < UgFactions; ++Index)
	{
		Suspicion[Index] *= 0.97;
		const uint64 Bit = 1ull << Index;
		if ((WantedBits & Bit) != 0 && Suspicion[Index] < 35.0)
		{
			WantedBits &= ~Bit;
			Tell(FString::Printf(TEXT("The %s's security is no longer hunting you."), FSpaceFactions::Info(static_cast<ESpaceFaction>(Index)).Short), Clock, -1, Factions);
		}
	}
	// A member world whose people have had enough of the government's tribute and lockdowns may leave it.
	for (int32 Index = 0; Index < UgFactions; ++Index)
	{
		const FSpaceRealm& Member = Realms[Index];
		if (Member.Kind != ESpacePolity::Member || Member.Liege >= ESpaceFaction::Count)
		{
			continue;
		}
		double Sum = 0.0;
		int32 Count = 0;
		for (const FSpaceSettlement& Town : Towns)
		{
			if (Factions.Owner(Town.Place) == static_cast<ESpaceFaction>(Index))
			{
				Sum += Town.Unrest;
				++Count;
			}
		}
		const double Mean = Count > 0 ? Sum / Count : 0.0;
		const double Odds = FMath::Max((Mean - 48.0) / 350.0, 0.0) + Member.Grievance[Ix(Member.Liege)] / 3000.0;
		if (Count > 0 && Mean > 40.0 && Chance() < Odds)
		{
			Secede(static_cast<ESpaceFaction>(Index), Factions);
		}
	}
	// A power that keeps security has someone at its head: a lord of its own, or a new face.
	for (int32 Index = 0; Index < UgFactions; ++Index)
	{
		FSpaceRealm& Mine = Realms[Index];
		const FSpaceLord* Head = Lord(Mine.Spymaster);
		if ((Mine.Kind == ESpacePolity::Government || Mine.Kind == ESpacePolity::Member || Mine.Kind == ESpacePolity::State) && (!Head || Head->Faction != static_cast<ESpaceFaction>(Index)))
		{
			Mine.Spymaster = -1;
			for (const FSpaceLord& Each : Nobles)
			{
				if (Each.Faction == static_cast<ESpaceFaction>(Index) && !Each.bRuler && !Each.bPlayer)
				{
					Mine.Spymaster = Each.Id;
					break;
				}
			}
		}
	}
}

// --- the security's eye on the player -----------------------------------------------------------------

void FSpaceWorld::Suspect(const ESpaceFaction Power, const double By, const FString& Why, FSpaceFactions& Factions)
{
	if (Power >= ESpaceFaction::Count || IsPirate(Power) || Power == PlayerCorp || MovementOf(Power))
	{
		return;
	}
	double& Of = Suspicion[SpaceUnderground::Ix(Power)];
	Of = FMath::Clamp(Of + By, 0.0, 100.0);
	const uint64 Bit = 1ull << SpaceUnderground::Ix(Power);
	if (Of >= 70.0 && (WantedBits & Bit) == 0)
	{
		WantedBits |= Bit;
		Factions.Adjust(Power, -45.0, FString::Printf(TEXT("wanted by them (%s)"), *Why));
		Tell(FString::Printf(TEXT("The %s's security has named you an enemy of the state: %s."), FSpaceFactions::Info(Power).Short, *Why), Clock, -1, Factions);
	}
}

void FSpaceWorld::Pardon(const ESpaceFaction Power, FSpaceFactions& Factions)
{
	if (Power >= ESpaceFaction::Count)
	{
		return;
	}
	double& Of = Suspicion[SpaceUnderground::Ix(Power)];
	Of = FMath::Min(Of, 20.0);
	const uint64 Bit = 1ull << SpaceUnderground::Ix(Power);
	if ((WantedBits & Bit) != 0)
	{
		WantedBits &= ~Bit;
		Factions.Adjust(Power, 30.0, TEXT("paid the fine their marshals asked"));
	}
}

int32 FSpaceWorld::BribePrice(const int32 Place) const
{
	const FSpaceSettlement* Town = Settlement(Place);
	return Town ? 1500 + FMath::RoundToInt32(Town->Watch * 50.0 / 100.0) * 100 : 0;
}

FString FSpaceWorld::BribeSecurity(const int32 Place, FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	FSpaceSettlement* Town = TownAt(Place);
	const ESpaceFaction Owner = Factions.Owner(Place);
	if (!Town || Owner >= ESpaceFaction::Count || IsPirate(Owner))
	{
		return TEXT("there is no security there to pay");
	}
	if (Town->Watch < 12.0)
	{
		return TEXT("they are hardly watching as it is");
	}
	const int32 Price = BribePrice(Place);
	if (!Economy.Spend(Price))
	{
		return FString::Printf(TEXT("the right officer wants %d cr"), Price);
	}
	// A keen watch is harder to buy, and the more they suspect the player, the likelier the offer is reported.
	const double Reported = FMath::Max((Town->Watch - 60.0) / 100.0, 0.0) + SuspicionOf(Owner) / 200.0;
	if (Chance() < Reported)
	{
		Suspect(Owner, 15.0, FString::Printf(TEXT("offering bribes at %s"), *NameOf(Place)), Factions);
		return TEXT("the officer took the money and reported you");
	}
	Town->Watch = FMath::Max(Town->Watch - 35.0, 0.0);
	Town->Heat = FMath::Max(Town->Heat - 1.0, 0.0);
	Suspicion[SpaceUnderground::Ix(Owner)] = FMath::Max(Suspicion[SpaceUnderground::Ix(Owner)] - 10.0, 0.0);
	return FString();
}

FString FSpaceWorld::RootOutInformers(const int32 MovementId, FSpaceFactions& Factions)
{
	FSpaceMovement* Front = FindMovement(MovementId);
	if (!Front || Front->bGone || (!Front->bPlayerSworn && !Front->bPlayerLeads))
	{
		return TEXT("you have no say in that");
	}
	if (Front->Funds < 800)
	{
		return TEXT("it takes money it has not got: 800 cr of its funds");
	}
	Front->Funds -= 800;
	int32 Found = 0;
	for (int32 Index = Secret.Num() - 1; Index >= 0; --Index)
	{
		const FSpaceAgent& Agent = Secret[Index];
		if (Agent.Kind == FSpaceAgent::EKind::Informer && !Agent.bPlayers && Agent.Movement == Front->Id && Chance() < 0.55)
		{
			Tell(FString::Printf(TEXT("%s, an informer for the %s among the people of %s, was found out and dealt with."), *Agent.Name, FSpaceFactions::Info(Agent.Master).Short, *Front->Name),
				Clock, Agent.Place, Factions);
			Secret.RemoveAt(Index);
			++Found;
		}
	}
	// (And the hunt can find the wrong one.)
	if (Chance() < 0.15)
	{
		FSpaceSettlement* Strongest = nullptr;
		for (FSpaceSettlement& Town : Towns)
		{
			Strongest = Town.CellsFor == Front->Id && (!Strongest || Town.Cells > Strongest->Cells) ? &Town : Strongest;
		}
		if (Strongest)
		{
			Strongest->Cells = FMath::Max(Strongest->Cells - 0.5, 0.0);
			Tell(FString::Printf(TEXT("%s has shot one of its own in %s as an informer. The cells there are shaken."), *Front->Name, *NameOf(Strongest->Place)), Clock, Strongest->Place, Factions);
		}
	}
	return Found > 0 ? FString() : FString(TEXT("nobody was found: there may be nobody, or they are careful"));
}

bool FSpaceWorld::IsContraband(const int32 Place, const ESpaceGood Good, const FSpaceFactions& Factions) const
{
	const ESpaceFaction Owner = Factions.Owner(Place);
	if (Good != ESpaceGood::Ordnance || Owner >= ESpaceFaction::Count)
	{
		return false;
	}
	const ESpacePolity Kind = Realm(Owner).Kind;
	const bool bStrict = Kind == ESpacePolity::Government || Kind == ESpacePolity::Member || Owner == ESpaceFaction::Concord;
	return bStrict && Factions.Standing(Owner) < 30;
}

bool FSpaceWorld::IsContrabandFor(const ESpaceFaction Power, const ESpaceGood Good, const FSpaceFactions& Factions) const
{
	if (Good != ESpaceGood::Ordnance || Power >= ESpaceFaction::Count)
	{
		return false;
	}
	const ESpacePolity Kind = Realm(Power).Kind;
	const bool bStrict = Kind == ESpacePolity::Government || Kind == ESpacePolity::Member || Power == ESpaceFaction::Concord;
	return bStrict && Factions.Standing(Power) < 30;
}

FString FSpaceWorld::SearchedInSpace(const ESpaceFaction Power, FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	const FString Whose = Power < ESpaceFaction::Count ? FString(FSpaceFactions::Info(Power).Short).ToUpper() : FString(TEXT("THE"));
	const int32 Arms = Economy.Held(ESpaceGood::Ordnance);
	if (Arms <= 0 || !IsContrabandFor(Power, ESpaceGood::Ordnance, Factions))
	{
		// Nothing they mind: on her way, and thought the better of for having let them look.
		if (Power < ESpaceFaction::Count)
		{
			Suspicion[static_cast<int32>(Power)] = FMath::Max(Suspicion[static_cast<int32>(Power)] - 2.0, 0.0);
		}
		return FString::Printf(TEXT("THE %s PATROL FINDS NOTHING: ON YOUR WAY"), *Whose);
	}
	Economy.Hold().Remove(SpaceItems::OfGood(static_cast<int32>(ESpaceGood::Ordnance)), Arms);
	const int32 Fine = FMath::Min(150 * Arms, Economy.Credits());
	Economy.Spend(Fine);
	Factions.Adjust(Power, -6.0, TEXT("arms found in the hold by a patrol"));
	Suspect(Power, 6.0 + Arms, TEXT("arms in the hold, found by a patrol"), Factions);
	return FString::Printf(TEXT("THE %s PATROL FINDS ARMS: %d T TAKEN, %d CR FINE"), *Whose, Arms, Fine);
}

FString FSpaceWorld::Customs(const int32 Place, FSpaceEconomy& Economy, FSpaceFactions& Factions, const bool bCameInDark)
{
	const FSpaceSettlement* Town = Settlement(Place);
	if (!Town)
	{
		return FString();
	}
	const ESpaceFaction Owner = Factions.Owner(Place);
	// Coming in to a lawful port with no lights at all is against every port's rules, and makes them wonder why:
	// a fine, a little suspicion, and a likelier look in the hold. (The pirates' havens are used to it.)
	FString Dark;
	const bool bLawful = Owner < ESpaceFaction::Count && !IsPirate(Owner);
	if (bCameInDark && bLawful)
	{
		const int32 Fine = FMath::Min(200, Economy.Credits());
		Economy.Spend(Fine);
		Suspect(Owner, 3.0, FString::Printf(TEXT("came in to %s running dark"), *NameOf(Place)), Factions);
		Dark = FString::Printf(TEXT("CAME IN DARK AT %s: %d CR FINE"), *NameOf(Place).ToUpper(), Fine);
	}
	const int32 Arms = Economy.Held(ESpaceGood::Ordnance);
	if (Arms <= 0 || !IsContraband(Place, ESpaceGood::Ordnance, Factions))
	{
		return Dark;
	}
	const double Searched = FMath::Clamp(0.1 + Town->Watch / 160.0 + SuspicionOf(Owner) / 200.0 + (Dark.IsEmpty() ? 0.0 : 0.25), 0.0, 0.9);
	if (Chance() >= Searched)
	{
		return Dark;
	}
	Economy.Hold().Remove(SpaceItems::OfGood(static_cast<int32>(ESpaceGood::Ordnance)), Arms);
	const int32 Fine = FMath::Min(150 * Arms, Economy.Credits());
	Economy.Spend(Fine);
	Factions.Adjust(Owner, -6.0, FString::Printf(TEXT("arms found in the hold at %s"), *NameOf(Place)));
	Suspect(Owner, 6.0 + Arms, FString::Printf(TEXT("arms in the hold at %s"), *NameOf(Place)), Factions);
	const FString Found = FString::Printf(TEXT("SEARCHED AT %s: %d T OF ARMS TAKEN, %d CR FINE"), *NameOf(Place).ToUpper(), Arms, Fine);
	return Dark.IsEmpty() ? Found : Dark + TEXT("  ·  ") + Found;
}

// --- the player and the underground ------------------------------------------------------------------

bool FSpaceWorld::PlayerSees(const int32 Place) const
{
	const FSpaceSettlement* Town = Settlement(Place);
	if (!Town)
	{
		return false;
	}
	if (IsPlayers(Place) || Secret.ContainsByPredicate([Place](const FSpaceAgent& Agent) { return Agent.bPlayers && Agent.Place == Place; }))
	{
		return true;
	}
	const FSpaceMovement* Front = Movement(Town->CellsFor);
	return Front && (Front->bPlayerSworn || Front->bPlayerLeads);
}

FString FSpaceWorld::JoinMovement(const int32 MovementId, FSpaceFactions& Factions)
{
	FSpaceMovement* Front = FindMovement(MovementId);
	if (!Front || Front->bGone || Front->Faction >= ESpaceFaction::Count)
	{
		return TEXT("there is no such movement");
	}
	if (Front->bPlayerSworn)
	{
		return TEXT("you are one of them already");
	}
	if (Factions.Standing(Front->Faction) < 10)
	{
		return TEXT("they do not know you well enough yet: do something for them first");
	}
	Front->bPlayerSworn = true;
	Factions.Adjust(Front->Faction, 15.0, TEXT("sworn to the movement"));
	Suspect(Front->Against, 6.0, FString::Printf(TEXT("seen with %s"), *Front->Name), Factions);
	Tell(FString::Printf(TEXT("You have been taken into %s."), *Front->Name), Clock, Front->Home, Factions);
	return FString();
}

FString FSpaceWorld::FoundMovement(const int32 Place, const FString& Name, FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	FSpaceSettlement* Town = TownAt(Place);
	if (!Town)
	{
		return TEXT("there is nobody there to rise");
	}
	if (Fronts.ContainsByPredicate([](const FSpaceMovement& Each) { return Each.bPlayerLeads && !Each.bGone; }))
	{
		return TEXT("you lead a movement already");
	}
	const ESpaceFaction Owner = Factions.Owner(Place);
	if (Owner >= ESpaceFaction::Count || IsPirate(Owner) || IsPlayers(Place))
	{
		return TEXT("there is nobody there worth rising against");
	}
	if (Town->Unrest < 45.0)
	{
		return FString::Printf(TEXT("its people are %s: not angry enough to follow anyone"), *UnrestName(Town->Unrest));
	}
	if (Renown < 50)
	{
		return TEXT("nobody there has heard of you: make a name first");
	}
	constexpr int32 Price = 5000;
	if (!Economy.Spend(Price))
	{
		return FString::Printf(TEXT("it takes %d cr to begin: printing, safe houses, the first arms"), Price);
	}
	FSpaceMovement& Front = Found(Place, Owner, FSpaceMovement::EKind::Players, Name, Factions);
	Front.bPlayerLeads = true;
	Front.bPlayerSworn = true;
	Front.Funds = 3000;
	Town->Cells += 1.0;
	Factions.Adjust(Front.Faction, 100.0, TEXT("founded the movement"));
	Suspect(Owner, 25.0, FString::Printf(TEXT("stirring up %s"), *NameOf(Place)), Factions);
	Tell(FString::Printf(TEXT("You have founded %s in %s."), *Front.Name, *NameOf(Place)), Clock, Place, Factions);
	return FString();
}

FString FSpaceWorld::FundCells(const int32 MovementId, const int32 Place, const int32 Credits, FSpaceEconomy& Economy)
{
	FSpaceMovement* Front = FindMovement(MovementId);
	FSpaceSettlement* Town = TownAt(Place);
	if (!Front || Front->bGone || !Town || (!Front->bPlayerSworn && !Front->bPlayerLeads))
	{
		return TEXT("you have no say in that");
	}
	if (Credits <= 0 || !Economy.Spend(Credits))
	{
		return TEXT("you cannot pay that");
	}
	Front->Funds += Credits / 2;
	Town->Cells += Credits / 2500.0;
	Town->CellsFor = Front->Id;
	return FString();
}

FString FSpaceWorld::CallRising(const int32 MovementId, const int32 Place, FSpaceFactions& Factions)
{
	FSpaceMovement* Front = FindMovement(MovementId);
	FSpaceSettlement* Town = TownAt(Place);
	if (!Front || !Front->bPlayerLeads || !Town || Town->CellsFor != Front->Id)
	{
		return TEXT("you do not lead the cells there");
	}
	if (Factions.Owner(Place) != Front->Against)
	{
		return TEXT("it is not held by those you fight");
	}
	if (Town->Cells < Town->Garrison * 0.9 + 0.5)
	{
		return FString::Printf(TEXT("the cells (%.1f) are no match for the garrison (%.1f) yet"), Town->Cells, Town->Garrison);
	}
	Suspect(Front->Against, 35.0, FString::Printf(TEXT("the rising at %s"), *NameOf(Place)), Factions);
	Rise(*Front, Place, Factions);
	return FString();
}

FString FSpaceWorld::HireContact(const int32 Place, FSpaceEconomy& Economy)
{
	if (!Settlement(Place))
	{
		return TEXT("there is nobody there to pay");
	}
	if (Secret.ContainsByPredicate([Place](const FSpaceAgent& Agent) { return Agent.bPlayers && Agent.Place == Place; }))
	{
		return TEXT("you have someone there already");
	}
	constexpr int32 Price = 600;
	if (!Economy.Spend(Price))
	{
		return FString::Printf(TEXT("a contact there wants %d cr for a week"), Price);
	}
	FSpaceAgent Agent;
	Agent.Id = NextAgent++;
	Agent.Name = FString::Printf(TEXT("%s %s"), SpaceUnderground::AgentGiven[Roll() % UE_ARRAY_COUNT(SpaceUnderground::AgentGiven)],
		SpaceUnderground::AgentFamily[Roll() % UE_ARRAY_COUNT(SpaceUnderground::AgentFamily)]);
	Agent.Kind = FSpaceAgent::EKind::Informer;
	Agent.Place = Place;
	Agent.bPlayers = true;
	Agent.Since = Clock;
	Secret.Add(Agent);
	return FString();
}

void FSpaceWorld::ArmsDelivered(const int32 MovementId, const int32 Place, const int32 Tonnes, FSpaceFactions& Factions)
{
	FSpaceMovement* Front = FindMovement(MovementId);
	if (!Front)
	{
		return;
	}
	Front->Arms += Tonnes;
	if (FSpaceSettlement* Town = TownAt(Place))
	{
		Town->Cells += 0.15 * Tonnes;
		Town->CellsFor = Front->Id;
	}
	MovementDeed(MovementId, 4.0 + Tonnes, Factions);
}

void FSpaceWorld::SabotageDone(const int32 MovementId, const int32 Place, FSpaceFactions& Factions)
{
	FSpaceMovement* Front = FindMovement(MovementId);
	FSpaceSettlement* Town = TownAt(Place);
	if (!Front || !Town)
	{
		return;
	}
	Town->WreckedUntil = Clock + 2.0 * SpaceUnderground::UgDay;
	Town->Watch = FMath::Min(Town->Watch + 20.0, 100.0);
	++Front->Sabotage;
	MovementDeed(MovementId, 10.0, Factions);
	Tell(FString::Printf(TEXT("Sabotage in %s: its works are stopped. %s is blamed."), *NameOf(Place), *Front->Name), Clock, Place, Factions);
	// The keener the watch, the likelier the player is seen.
	if (Chance() < Town->Watch / 160.0)
	{
		Factions.Adjust(Factions.Owner(Place), -10.0, FString::Printf(TEXT("seen at the sabotage in %s"), *NameOf(Place)));
		Suspect(Factions.Owner(Place), 20.0, FString::Printf(TEXT("seen at the sabotage in %s"), *NameOf(Place)), Factions);
	}
}

void FSpaceWorld::MovementDeed(const int32 MovementId, const double By, FSpaceFactions& Factions)
{
	if (const FSpaceMovement* Front = FindMovement(MovementId); Front && Front->Faction < ESpaceFaction::Count)
	{
		Factions.Adjust(Front->Faction, By);
	}
}

// --- the underground's work on Helion's boards ---------------------------------------------------------
//
// Helion is where the player flies, so it is where they meet the movements: a movement anywhere has contacts among
// Helion's smugglers and dockhands. Arms are picked up where the Kites sell them (or any port) and carried to a
// contact; a movement with cells in one of Helion's own places wants its works wrecked and its people bought out of
// the cells. Each is paid from the movement's own funds, and each has its risk: the keener the watch where it ends,
// the likelier the player is caught at it.

void FSpaceWorld::PostMovementWork(FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	// (Their work is put where the player can take it: Helion's ports, and those of the system the player is in.)
	TArray<int32> HomePorts;
	for (const FSpaceSettlement& Town : Towns)
	{
		if ((Town.Star == Home || Town.Star == Local()) && Economy.MarketAt(Town.Place))
		{
			HomePorts.Add(Town.Place);
		}
	}
	if (HomePorts.Num() < 2)
	{
		return;
	}
	for (FSpaceMovement& Front : Fronts)
	{
		const int32 ArmsKey = MovementKeys + Front.Id * 8;
		const int32 WreckKey = ArmsKey + 1;
		const int32 FreeKey = ArmsKey + 2;
		if (Front.bGone || Front.Faction >= ESpaceFaction::Count || Factions.Standing(Front.Faction) < -20)
		{
			Economy.Withdraw(ArmsKey);
			Economy.Withdraw(WreckKey);
			Economy.Withdraw(FreeKey);
			continue;
		}
		// Where its people are in Helion, if anywhere: the strongest cells in a port of those it fights.
		int32 Cell = -1;
		int32 Prison = -1;
		for (const int32 Place : HomePorts)
		{
			const FSpaceSettlement* Town = Settlement(Place);
			if (Town->CellsFor == Front.Id && Factions.Owner(Place) == Front.Against)
			{
				Cell = Cell < 0 || Town->Cells > Settlement(Cell)->Cells ? Place : Cell;
				Prison = Town->Held > 0 && (Prison < 0 || Town->Held > Settlement(Prison)->Held) ? Place : Prison;
			}
		}
		const auto Quietest = [this, &HomePorts, &Factions, &Front](const int32 Not)
		{
			int32 Best = -1;
			for (const int32 Place : HomePorts)
			{
				if (Place != Not && Factions.Owner(Place) != Front.Against && (Best < 0 || Settlement(Place)->Watch < Settlement(Best)->Watch))
				{
					Best = Place;
				}
			}
			return Best;
		};
		const auto Watched = [](const double Watch) { return Watch > 60.0 ? TEXT("hard") : Watch > 30.0 ? TEXT("closely") : TEXT("idly"); };
		// Arms: crates from the Kites' back door (or a quiet port) to its people, or to a contact who sees them on.
		if (!Economy.Posted(ArmsKey) && Front.Arms < 30 && Front.Funds >= 1500 && Chance() < 0.12)
		{
			const int32 From = Economy.MarketAt(FSpaceSystem::Camp) ? FSpaceSystem::Camp : Quietest(-1);
			const int32 To = Cell >= 0 ? Cell : Quietest(From);
			if (From >= 0 && To >= 0 && From != To)
			{
				FSpaceJob Job;
				Job.Kind = FSpaceJob::EKind::Haul;
				Job.From = From;
				Job.To = To;
				Job.Good = ESpaceGood::Ordnance;
				Job.Tonnes = 3 + static_cast<int32>(Roll() % 5);
				Job.Reward = 380 * Job.Tonnes + 500;
				Job.Deadline = Economy.Now() + FSpaceWorld::HourSeconds * 30.0;
				Job.Giver = static_cast<int32>(Front.Faction);
				Job.WorldKey = ArmsKey;
				Job.Title = FString::Printf(TEXT("Arms for the %s: %d t to %s"), *Front.Short, Job.Tonnes, *NameOf(To));
				Job.Text = FString::Printf(TEXT("Crates marked as machine parts, for %s (against the %s). %s Its security watch it %s: if they open the crates, the cargo is theirs and they will remember your face."),
					*Front.Name, FSpaceFactions::Info(Front.Against).Short, Cell >= 0 ? TEXT("Their people there are waiting.") : TEXT("A contact there will see them on."),
					Watched(Settlement(To)->Watch));
				if (Front.Funds >= Job.Reward)
				{
					Front.Funds -= Job.Reward;
					Economy.Post(Job);
				}
			}
		}
		// Wrecking: a satchel to its people in a port of those it fights, and the works there stop.
		if (Cell >= 0 && !Economy.Posted(WreckKey) && Settlement(Cell)->Cells > 0.8 && Factions.Standing(Front.Faction) >= 5 && Chance() < 0.08)
		{
			const int32 From = Quietest(Cell);
			if (From >= 0)
			{
				FSpaceJob Job;
				Job.Kind = FSpaceJob::EKind::Courier;
				Job.From = From;
				Job.To = Cell;
				Job.Reward = 1600;
				Job.Deadline = Economy.Now() + FSpaceWorld::HourSeconds * 20.0;
				Job.Giver = static_cast<int32>(Front.Faction);
				Job.WorldKey = WreckKey;
				Job.Title = FString::Printf(TEXT("For the %s: a satchel to %s"), *Front.Short, *NameOf(Cell));
				Job.Text = FString::Printf(TEXT("What is in it will stop the %s's works at %s for days. Hand it over and do not wait to hear it. The watch there is %s."),
					FSpaceFactions::Info(Front.Against).Short, *NameOf(Cell), Watched(Settlement(Cell)->Watch));
				Economy.Post(Job);
			}
		}
		// Prisoners: money for the jailers, and some of the movement's people walk out.
		if (Prison >= 0 && !Economy.Posted(FreeKey) && Front.Funds >= 800 && Chance() < 0.06)
		{
			const int32 From = Quietest(Prison);
			if (From >= 0)
			{
				FSpaceJob Job;
				Job.Kind = FSpaceJob::EKind::Courier;
				Job.From = From;
				Job.To = Prison;
				Job.Reward = 900;
				Job.Deadline = Economy.Now() + FSpaceWorld::HourSeconds * 24.0;
				Job.Giver = static_cast<int32>(Front.Faction);
				Job.WorldKey = FreeKey;
				Job.Title = FString::Printf(TEXT("For the %s: the jailers at %s"), *Front.Short, *NameOf(Prison));
				Job.Text = FString::Printf(TEXT("%d of theirs are held at %s. An envelope for the right guard, and some of them walk out."), Settlement(Prison)->Held, *NameOf(Prison));
				Front.Funds -= Job.Reward / 2;
				Economy.Post(Job);
			}
		}
	}
}

FString FSpaceWorld::MovementWorkDone(const FSpaceJobResult& Result, FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	if (Result.WorldKey < MovementKeys || Result.WorldKey >= MovementKeys + 100000)
	{
		return FString();
	}
	const int32 Id = (Result.WorldKey - MovementKeys) / 8;
	const int32 What = (Result.WorldKey - MovementKeys) % 8;
	FSpaceMovement* Front = FindMovement(Id);
	FSpaceSettlement* Town = TownAt(Result.Place);
	if (!Front || !Town || !Result.bDone)
	{
		return FString();
	}
	const ESpaceFaction Owner = Factions.Owner(Result.Place);
	// Caught at it: what was paid is taken back (a fine, or the price of keeping out of the cells), and they remember.
	const double Caught = What == 0 ? Town->Watch / 400.0 : What == 1 ? Town->Watch / 160.0 : Town->Watch / 260.0;
	Suspect(Owner, 3.0, TEXT("talk of a pilot running errands for the underground"), Factions);
	if (Chance() < Caught)
	{
		Economy.Spend(FMath::Min(Result.Reward, Economy.Credits()));
		Factions.Adjust(Owner, -25.0, FString::Printf(TEXT("caught working for %s"), *Front->Name));
		Suspect(Owner, 30.0, FString::Printf(TEXT("caught working for %s at %s"), *Front->Name, *NameOf(Result.Place)), Factions);
		Town->Watch = FMath::Min(Town->Watch + 10.0, 100.0);
		Tell(FString::Printf(TEXT("The %s's security caught a pilot at %s working for %s."), FSpaceFactions::Info(Owner).Short, *NameOf(Result.Place), *Front->Name), Clock, Result.Place, Factions);
		return FString::Printf(TEXT("CAUGHT AT %s: THE %s'S SECURITY TOOK BACK WHAT YOU WERE PAID, AND WILL REMEMBER YOU"), *NameOf(Result.Place).ToUpper(), *FString(FSpaceFactions::Info(Owner).Short).ToUpper());
	}
	if (What == 0)
	{
		// (Delivered to a contact rather than to its people: they go on to wherever its cells are strongest.)
		int32 Where = Town->CellsFor == Front->Id ? Result.Place : Front->Home;
		ArmsDelivered(Front->Id, Where, Result.Tonnes, Factions);
		return FString::Printf(TEXT("%s HAS ITS ARMS"), *Front->Name.ToUpper());
	}
	if (What == 1)
	{
		SabotageDone(Front->Id, Result.Place, Factions);
		return FString::Printf(TEXT("THE WORKS AT %s ARE WRECKED"), *NameOf(Result.Place).ToUpper());
	}
	const int32 Freed = FMath::Min(Town->Held, 1 + static_cast<int32>(Roll() % 3));
	Town->Held -= Freed;
	Town->Cells += 0.25 * Freed;
	MovementDeed(Front->Id, 6.0, Factions);
	Tell(FString::Printf(TEXT("%d prisoners of the %s's have walked out of the cells at %s."), Freed, FSpaceFactions::Info(Owner).Short, *NameOf(Result.Place)), Clock, Result.Place, Factions);
	return FString::Printf(TEXT("%d OF %s'S PEOPLE WALK FREE"), Freed, *Front->Name.ToUpper());
}

// --- keeping ----------------------------------------------------------------------------------------

TSharedRef<FJsonObject> FSpaceWorld::SaveUnderground() const
{
	const TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
	Out->SetNumberField(TEXT("next_movement"), NextMovement);
	Out->SetNumberField(TEXT("next_agent"), NextAgent);
	Out->SetNumberField(TEXT("risings"), RisingCount);
	Out->SetNumberField(TEXT("arrests"), ArrestCount);
	Out->SetNumberField(TEXT("secessions"), SecessionCount);
	TArray<TSharedPtr<FJsonValue>> Suspected;
	for (const double Each : Suspicion)
	{
		Suspected.Add(MakeShared<FJsonValueNumber>(Each));
	}
	Out->SetArrayField(TEXT("suspicion"), Suspected);
	Out->SetNumberField(TEXT("wanted"), static_cast<double>(WantedBits));
	TArray<TSharedPtr<FJsonValue>> TownList;
	for (const FSpaceSettlement& Town : Towns)
	{
		const TSharedRef<FJsonObject> Each = MakeShared<FJsonObject>();
		Each->SetNumberField(TEXT("place"), Town.Place);
		Each->SetNumberField(TEXT("native"), static_cast<int32>(Town.Native));
		Each->SetNumberField(TEXT("unrest"), Town.Unrest);
		Each->SetNumberField(TEXT("cells"), Town.Cells);
		Each->SetNumberField(TEXT("cells_for"), Town.CellsFor);
		Each->SetNumberField(TEXT("watch"), Town.Watch);
		Each->SetNumberField(TEXT("heat"), Town.Heat);
		Each->SetNumberField(TEXT("held"), Town.Held);
		Each->SetNumberField(TEXT("strike_until"), Town.StrikeUntil);
		Each->SetNumberField(TEXT("wrecked_until"), Town.WreckedUntil);
		TownList.Add(MakeShared<FJsonValueObject>(Each));
	}
	Out->SetArrayField(TEXT("towns"), TownList);
	TArray<TSharedPtr<FJsonValue>> FrontList;
	for (const FSpaceMovement& Front : Fronts)
	{
		const TSharedRef<FJsonObject> Each = MakeShared<FJsonObject>();
		Each->SetNumberField(TEXT("id"), Front.Id);
		Each->SetNumberField(TEXT("kind"), static_cast<int32>(Front.Kind));
		Each->SetNumberField(TEXT("faction"), static_cast<int32>(Front.Faction));
		Each->SetNumberField(TEXT("against"), static_cast<int32>(Front.Against));
		Each->SetStringField(TEXT("name"), Front.Name);
		Each->SetStringField(TEXT("short"), Front.Short);
		Each->SetStringField(TEXT("cause"), Front.Cause);
		Each->SetArrayField(TEXT("colour"), {MakeShared<FJsonValueNumber>(Front.Colour.R), MakeShared<FJsonValueNumber>(Front.Colour.G), MakeShared<FJsonValueNumber>(Front.Colour.B)});
		Each->SetNumberField(TEXT("leader"), Front.Leader);
		Each->SetNumberField(TEXT("home"), Front.Home);
		Each->SetNumberField(TEXT("funds"), Front.Funds);
		Each->SetNumberField(TEXT("arms"), Front.Arms);
		Each->SetNumberField(TEXT("founded"), Front.Founded);
		Each->SetBoolField(TEXT("open"), Front.bOpen);
		Each->SetBoolField(TEXT("gone"), Front.bGone);
		Each->SetNumberField(TEXT("quiet_since"), Front.QuietSince);
		Each->SetNumberField(TEXT("risings"), Front.Risings);
		Each->SetNumberField(TEXT("sabotage"), Front.Sabotage);
		Each->SetNumberField(TEXT("arrested"), Front.Arrested);
		Each->SetBoolField(TEXT("sworn"), Front.bPlayerSworn);
		Each->SetBoolField(TEXT("leads"), Front.bPlayerLeads);
		FrontList.Add(MakeShared<FJsonValueObject>(Each));
	}
	Out->SetArrayField(TEXT("movements"), FrontList);
	TArray<TSharedPtr<FJsonValue>> AgentList;
	for (const FSpaceAgent& Agent : Secret)
	{
		const TSharedRef<FJsonObject> Each = MakeShared<FJsonObject>();
		Each->SetNumberField(TEXT("id"), Agent.Id);
		Each->SetStringField(TEXT("name"), Agent.Name);
		Each->SetNumberField(TEXT("kind"), static_cast<int32>(Agent.Kind));
		Each->SetNumberField(TEXT("master"), static_cast<int32>(Agent.Master));
		Each->SetNumberField(TEXT("movement"), Agent.Movement);
		Each->SetNumberField(TEXT("place"), Agent.Place);
		Each->SetNumberField(TEXT("cover"), Agent.Cover);
		Each->SetBoolField(TEXT("players"), Agent.bPlayers);
		Each->SetNumberField(TEXT("since"), Agent.Since);
		AgentList.Add(MakeShared<FJsonValueObject>(Each));
	}
	Out->SetArrayField(TEXT("agents"), AgentList);
	return Out;
}

void FSpaceWorld::LoadUnderground(const TSharedPtr<FJsonObject>& From)
{
	if (!From.IsValid())
	{
		return;
	}
	const auto Number = [](const TSharedPtr<FJsonObject>& Each, const TCHAR* Field, const double Default = 0.0)
	{
		double Value = Default;
		Each->TryGetNumberField(Field, Value);
		return Value;
	};
	NextMovement = static_cast<int32>(Number(From, TEXT("next_movement"), NextMovement));
	NextAgent = static_cast<int32>(Number(From, TEXT("next_agent"), NextAgent));
	RisingCount = static_cast<int32>(Number(From, TEXT("risings")));
	ArrestCount = static_cast<int32>(Number(From, TEXT("arrests")));
	SecessionCount = static_cast<int32>(Number(From, TEXT("secessions")));
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (From->TryGetArrayField(TEXT("suspicion"), List))
	{
		for (int32 Index = 0; Index < List->Num() && Index < SpaceUnderground::UgFactions; ++Index)
		{
			Suspicion[Index] = (*List)[Index]->AsNumber();
		}
	}
	WantedBits = static_cast<uint64>(Number(From, TEXT("wanted")));
	if (From->TryGetArrayField(TEXT("towns"), List))
	{
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			FSpaceSettlement* Town = Each.IsValid() ? TownAt(static_cast<int32>(Number(Each, TEXT("place"), -1))) : nullptr;
			if (!Town)
			{
				continue;
			}
			Town->Native = static_cast<ESpaceFaction>(static_cast<int32>(Number(Each, TEXT("native"), static_cast<int32>(Town->Native))));
			Town->Unrest = Number(Each, TEXT("unrest"), Town->Unrest);
			Town->Cells = Number(Each, TEXT("cells"));
			Town->CellsFor = static_cast<int32>(Number(Each, TEXT("cells_for"), -1));
			Town->Watch = Number(Each, TEXT("watch"), Town->Watch);
			Town->Heat = Number(Each, TEXT("heat"));
			Town->Held = static_cast<int32>(Number(Each, TEXT("held")));
			Town->StrikeUntil = Number(Each, TEXT("strike_until"));
			Town->WreckedUntil = Number(Each, TEXT("wrecked_until"));
		}
	}
	Fronts.Reset();
	if (From->TryGetArrayField(TEXT("movements"), List))
	{
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			if (!Each.IsValid())
			{
				continue;
			}
			FSpaceMovement Front;
			Front.Id = static_cast<int32>(Number(Each, TEXT("id")));
			Front.Kind = static_cast<FSpaceMovement::EKind>(static_cast<int32>(Number(Each, TEXT("kind"))));
			Front.Faction = static_cast<ESpaceFaction>(static_cast<int32>(Number(Each, TEXT("faction"), 255)));
			Front.Against = static_cast<ESpaceFaction>(static_cast<int32>(Number(Each, TEXT("against"), 255)));
			Each->TryGetStringField(TEXT("name"), Front.Name);
			Each->TryGetStringField(TEXT("short"), Front.Short);
			Each->TryGetStringField(TEXT("cause"), Front.Cause);
			const TArray<TSharedPtr<FJsonValue>>* Colour = nullptr;
			if (Each->TryGetArrayField(TEXT("colour"), Colour) && Colour->Num() >= 3)
			{
				Front.Colour = FLinearColor((*Colour)[0]->AsNumber(), (*Colour)[1]->AsNumber(), (*Colour)[2]->AsNumber());
			}
			Front.Leader = static_cast<int32>(Number(Each, TEXT("leader"), -1));
			Front.Home = static_cast<int32>(Number(Each, TEXT("home"), -1));
			Front.Funds = static_cast<int32>(Number(Each, TEXT("funds")));
			Front.Arms = static_cast<int32>(Number(Each, TEXT("arms")));
			Front.Founded = Number(Each, TEXT("founded"));
			Each->TryGetBoolField(TEXT("open"), Front.bOpen);
			Each->TryGetBoolField(TEXT("gone"), Front.bGone);
			Front.QuietSince = Number(Each, TEXT("quiet_since"));
			Front.Risings = static_cast<int32>(Number(Each, TEXT("risings")));
			Front.Sabotage = static_cast<int32>(Number(Each, TEXT("sabotage")));
			Front.Arrested = static_cast<int32>(Number(Each, TEXT("arrested")));
			Each->TryGetBoolField(TEXT("sworn"), Front.bPlayerSworn);
			Each->TryGetBoolField(TEXT("leads"), Front.bPlayerLeads);
			// (Its banner is given out again, as it was.)
			if (Front.Faction < ESpaceFaction::Count)
			{
				FSpaceFactions::Register(Front.Faction, Front.Name, Front.Short, FString::Printf(TEXT("An underground movement for %s, against the %s."), *Front.Cause,
					FSpaceFactions::Info(Front.Against).Short), Front.Colour, TEXT("star"), TEXT("Leader"));
				RealmOf(Front.Faction).Faction = Front.Faction;
			}
			Fronts.Add(Front);
		}
	}
	Secret.Reset();
	if (From->TryGetArrayField(TEXT("agents"), List))
	{
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			if (!Each.IsValid())
			{
				continue;
			}
			FSpaceAgent Agent;
			Agent.Id = static_cast<int32>(Number(Each, TEXT("id")));
			Each->TryGetStringField(TEXT("name"), Agent.Name);
			Agent.Kind = static_cast<FSpaceAgent::EKind>(static_cast<int32>(Number(Each, TEXT("kind"))));
			Agent.Master = static_cast<ESpaceFaction>(static_cast<int32>(Number(Each, TEXT("master"), 255)));
			Agent.Movement = static_cast<int32>(Number(Each, TEXT("movement"), -1));
			Agent.Place = static_cast<int32>(Number(Each, TEXT("place"), -1));
			Agent.Cover = Number(Each, TEXT("cover"), 1.0);
			Each->TryGetBoolField(TEXT("players"), Agent.bPlayers);
			Agent.Since = Number(Each, TEXT("since"));
			Secret.Add(Agent);
		}
	}
}
