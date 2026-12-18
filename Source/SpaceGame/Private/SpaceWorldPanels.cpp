// The pages that show the world as it goes on by itself: its realms and lords, its places and what they are short of,
// the lords held for ransom, and the traffic on the lanes (see FSpaceWorld).
#include "SpaceGameMode.h"
#include "SpaceMenu.h"
#include "SpaceUi.h"

namespace
{
	using namespace SpaceUi;
	const FLinearColor& Faint = GlassDim;

	FString Credits(const int32 Amount)
	{
		return FString::Printf(TEXT("%s cr"), *FText::AsNumber(Amount).ToString());
	}

	FString GoodsLine(const int32* Cargo)
	{
		FString Out;
		for (int32 Good = 0; Good < static_cast<int32>(ESpaceGood::Count); ++Good)
		{
			if (Cargo[Good] > 0)
			{
				Out += FString::Printf(TEXT("%s%d t %s"), Out.IsEmpty() ? TEXT("") : TEXT(", "), Cargo[Good], *FString(FSpaceEconomy::Good(static_cast<ESpaceGood>(Good)).Name).ToLower());
			}
		}
		return Out;
	}
}

FString ASpaceGameMode::FleetDoing(const FSpaceFleet& Each) const
{
	const auto Name = [this](const int32 Place) { return Sim.PlaceName(Place); };
	const FString Load = GoodsLine(Each.Cargo);
	switch (Each.State)
	{
	case FSpaceFleet::EState::Travelling:
		return Load.IsEmpty() ? FString::Printf(TEXT("bound for %s"), *Name(Each.To)) : FString::Printf(TEXT("bound for %s with %s"), *Name(Each.To), *Load);
	case FSpaceFleet::EState::Working:
		return Each.Kind == FSpaceFleet::EKind::Miner ? FString::Printf(TEXT("mining at %s (%d of %d t aboard)"), *Name(Each.At), Each.Held(), Each.Capacity)
			: Each.Kind == FSpaceFleet::EKind::Raider ? FString::Printf(TEXT("lying in wait at %s"), *Name(Each.At)) : FString::Printf(TEXT("on watch at %s"), *Name(Each.At));
	case FSpaceFleet::EState::Besieging:
		return FString::Printf(TEXT("besieging %s"), *Name(Each.At));
	case FSpaceFleet::EState::Docked:
		return FString::Printf(TEXT("in port at %s"), *Name(Each.At));
	default:
		return TEXT("gone");
	}
}

void ASpaceGameMode::WorldPage(FSpaceMenuPage& Page)
{
	Page.Glyph = TEXT("star");
	if (!Sim.IsBuilt())
	{
		Page.Subtitle = TEXT("The world is standing still for this check.");
		return;
	}
	Page.Subtitle = FString::Printf(TEXT("Day %d. %d systems, %d places. Every place makes and uses things; every tonne and every ship is made and carried by someone."), Economy.Day(),
		Sim.Stars().Num(), Sim.Settlements().Num());
	const auto PlaceName = [this](const int32 Place) { return Sim.PlaceName(Place); };

	// The player's own standing as a lord, and their lands.
	{
		const FSpaceLord* Me = Sim.PlayerLord();
		const bool bSworn = Me && Me->Faction < ESpaceFaction::Count;
		Page.Heading(TEXT("you"), TEXT("sworn to"), TEXT("renown"));
		FSpaceMenuRow& Row = Page.Add(TEXT("Your name"), bSworn ? FString(FSpaceFactions::Info(Me->Faction).Name) : FString(TEXT("nobody")), FString::FromInt(Sim.PlayerRenown()));
		Row.Glyph = TEXT("person");
		Row.Colour = Amber;
		Row.Hint = bSworn ? FString(TEXT("a lord of theirs: given land as you rise and are talked of; your places pay you a third of their taxes"))
			: FString(TEXT("join a realm (at one of its places) and rise in it to be given land of your own"));
		for (const FSpaceSettlement& Town : Sim.Settlements())
		{
			if (Me && Town.Lord == Me->Id)
			{
				FSpaceMenuRow& Held = Page.Add(Sim.PlaceName(Town.Place), Sim.UnderSiege(Town.Place) ? FString(TEXT("UNDER SIEGE")) : FString(TEXT("yours to hold")),
					FString::Printf(TEXT("%d cr a day"), Sim.HolderShare(Town)));
				Held.Glyph = TEXT("market");
				Held.Colour = Sim.UnderSiege(Town.Place) ? Red : Green;
				Held.Meter = Town.Prosperity / 100.0;
				Held.Hint = TEXT("Enter: its taxes, garrison and works");
				const int32 Place = Town.Place;
				Held.Act = [this, Place]() { MenuStack.Push([this, Place](FSpaceMenuPage& Next) { HoldingPage(Next, Place); Next.Status = BooksStatus(); }); };
			}
		}
		// Married: to whom, and what it is worth.
		if (const FSpaceLord* Wed = Sim.Lord(Sim.PlayerSpouseId()))
		{
			FSpaceMenuRow& Row_ = Page.Add(FString::Printf(TEXT("Married to %s"), *Wed->Name), FSpaceFactions::Info(Wed->Faction).Short, TEXT(""));
			Row_.Glyph = TEXT("person");
			Row_.Colour = Green;
			Row_.Hint = TEXT("they see to your lands (a little more comes in from them), think well of you whatever happens, and their realm is the warmer to you");
			const int32 Id = Wed->Id;
			Row_.Act = [this, Id]() { MenuStack.Push([this, Id](FSpaceMenuPage& Next) { LordPage(Next, Id); Next.Status = BooksStatus(); }); };
		}
	}

	// Feasts going on: where, whose, and who is there (Enter: the guests).
	if (Sim.FeastsNow().Num() > 0)
	{
		Page.Heading(TEXT("feasts"), TEXT("at"), TEXT("days left"));
		for (const FSpaceFeast& Feast : Sim.FeastsNow())
		{
			const FSpaceLord* Host = Sim.Lord(Sim.Realm(Feast.Host).Ruler);
			const double Left = FMath::Max((Feast.Until - Sim.Now()) / FSpaceEconomy::DaySeconds, 0.0);
			const bool bThere = DockedPlace() == Feast.Place;
			FSpaceMenuRow& Row = Page.Add(FString::Printf(TEXT("%s's feast"), Host ? *Host->Name : FSpaceFactions::Info(Feast.Host).Short), PlaceName(Feast.Place),
				FString::Printf(TEXT("%.1f"), Left));
			Row.Glyph = TEXT("star");
			Row.Colour = bThere ? Green : Amber;
			Row.Hint = bThere ? FString::Printf(TEXT("you are at it: %d lords here; Enter to see them, and court the unmarried"), Feast.Guests.Num())
				: FString::Printf(TEXT("%d lords there; be in port at %s to attend: each day there, every lord present thinks a little better of you"), Feast.Guests.Num(), *PlaceName(Feast.Place));
			const int32 Place = Feast.Place;
			Row.Act = [this, Place]() { MenuStack.Push([this, Place](FSpaceMenuPage& Next) { FeastPage(Next, Place); Next.Status = BooksStatus(); }); };
		}
	}

	// The player's company: chartered, its treasury, and what it owns.
	{
		static const TCHAR* Names[] = {TEXT("Lantern Freight & Mining"), TEXT("Northlight Holdings"), TEXT("Brannoch Ice Company"), TEXT("Free Helion Works"),
			TEXT("Ashfall Consolidated"), TEXT("Wayfarer Trading Company")};
		Page.Heading(TEXT("your company"), TEXT(""), TEXT("treasury"));
		const ESpaceFaction Corp = Sim.PlayerCorporation();
		if (Corp >= ESpaceFaction::Count)
		{
			const int32 Pick = ((CompanyNamePick % UE_ARRAY_COUNT(Names)) + UE_ARRAY_COUNT(Names)) % UE_ARRAY_COUNT(Names);
			FSpaceMenuRow& Row = Page.Add(TEXT("Charter a company"), Names[Pick], Credits(FSpaceWorld::CharterPrice));
			Row.Glyph = TEXT("hex");
			Row.Hint = TEXT("left and right: its name; Enter: charter it. A power of your own: works at others' places, outposts by the fields, a treasury");
			Row.ActLeft = [this]() { --CompanyNamePick; };
			Row.ActRight = [this]() { ++CompanyNamePick; };
			Row.Act = [this, Pick]()
			{
				static const TCHAR* Chosen[] = {TEXT("Lantern Freight & Mining"), TEXT("Northlight Holdings"), TEXT("Brannoch Ice Company"), TEXT("Free Helion Works"),
					TEXT("Ashfall Consolidated"), TEXT("Wayfarer Trading Company")};
				const FString Why = Sim.Charter(Chosen[Pick], Economy, Factions);
				Announce(Why.IsEmpty() ? FString::Printf(TEXT("%s IS CHARTERED"), *FString(Chosen[Pick]).ToUpper()) : Why.ToUpper());
			};
		}
		else
		{
			FSpaceMenuRow& Row = Page.Add(FSpaceFactions::Info(Corp).Name, FString::Printf(TEXT("%d works, %d building"), Sim.Holdings().Num(), Sim.Projects().Num()),
				Credits(Sim.Realm(Corp).Treasury));
			Row.Glyph = TEXT("hex");
			Row.Colour = FSpaceFactions::Info(Corp).Colour;
			Row.Hint = FString::Printf(TEXT("made %d cr the last day. Enter: its books, and building"), Sim.CompanyYesterday());
			Row.Act = [this]() { MenuStack.Push([this](FSpaceMenuPage& Next) { CompanyPage(Next); Next.Status = BooksStatus(); }); };
		}
	}

	// The player's own host, as a lord of a realm at war.
	if (const FSpaceLord* Me = Sim.PlayerLord(); Me && Me->Faction < ESpaceFaction::Count && Sim.MakesWar(Me->Faction))
	{
		Page.Heading(TEXT("your host"), TEXT("doing"), TEXT("ships"));
		if (const FSpaceFleet* Host = Sim.PlayerHost())
		{
			FSpaceMenuRow& Row = Page.Add(Host->Name, FleetDoing(*Host), FString::FromInt(Host->Ships));
			Row.Glyph = TEXT("ship");
			Row.Colour = Green;
			Row.Hint = FString::Printf(TEXT("%s. Enter: send them against an enemy place, or stand them down"), Host->Goal >= 0 ? *FString::Printf(TEXT("sent against %s"), *Sim.PlaceName(Host->Goal))
				: TEXT("doing as the realm's war needs"));
			Row.Act = [this]() { MenuStack.Push([this](FSpaceMenuPage& Next) { HostPage(Next); Next.Status = BooksStatus(); }); };
		}
		else
		{
			FSpaceMenuRow& Row = Page.Add(TEXT("Raise a host"), TEXT("of the realm's ships, under you"), TEXT(""));
			Row.Glyph = TEXT("ship");
			Row.Hint = TEXT("rank 3 and renown 120: the realm's laid-up warships and its treasury, yours to send against its enemies; what you take, you are likeliest given");
			Row.Act = [this]() { const FString Why = Sim.RaisePlayerHost(Factions); Announce(Why.IsEmpty() ? FString(TEXT("YOUR HOST IS RAISED")) : Why.ToUpper()); };
		}
	}

	// The player's own freighters, and the ordering of more.
	{
		Page.Heading(TEXT("your freighters"), TEXT("doing"), TEXT("sent home"));
		for (const FSpaceFleet& Each : Sim.Fleets())
		{
			if (!Each.bPlayers || Each.State == FSpaceFleet::EState::Gone)
			{
				continue;
			}
			const int32 Id = Each.Id;
			FSpaceMenuRow& Row = Page.Add(Each.Captain, FleetDoing(Each), FString::Printf(TEXT("%d cr"), Each.Earned));
			Row.Glyph = TEXT("crate");
			Row.Colour = Each.Hurt > 0.3 ? Amber : Green;
			Row.Hint = FString::Printf(TEXT("%d ships, %d t hold, %d cr in their purse. They trade near %s and send home what they make%s. Enter: their orders"), Each.Ships, Each.Capacity,
				Each.Purse, *Sim.PlaceName(Each.Home), Each.Only.Num() > 0 ? *FString::Printf(TEXT(", keeping to %d places"), Each.Only.Num()) : TEXT(""));
			Row.Act = [this, Id]() { MenuStack.Push([this, Id](FSpaceMenuPage& Next) { FreighterPage(Next, Id); Next.Status = BooksStatus(); }); };
		}
		for (const FSpaceOrder& Each : Sim.Orders())
		{
			if (Each.bPlayers)
			{
				Page.Add(FString::Printf(TEXT("On order at %s"), *Sim.PlaceName(Each.Yard)), FString::Printf(TEXT("%.0f h of work left"), Each.Hours), TEXT("")).Colour = Faint;
			}
		}
		const int32 HomePort = DockedPlace() >= 0 ? DockedPlace() : FSpaceSystem::Station;
		FSpaceMenuRow& Buy = Page.Add(TEXT("Order a pair of freighters"), FString::Printf(TEXT("to work from %s"), *Sim.PlaceName(HomePort)), Credits(FSpaceWorld::FreighterPrice));
		Buy.Glyph = TEXT("hex");
		Buy.Hint = TEXT("built at the nearest yard as its components come in; their captain trades for you and sends home the takings each day");
		Buy.Act = [this, HomePort]()
		{
			const bool bBought = Sim.BuyFreighters(HomePort, Economy, Factions);
			Announce(bBought ? FString() : FString(TEXT("NOT ENOUGH MONEY, OR NO YARD WILL BUILD")));
			if (bBought)
			{
				Learn(ESpaceSkill::Leadership, 25.0);
			}
		};
	}

	// The systems: where they are from here, and who holds what in them.
	Page.Heading(TEXT("systems"), TEXT("controlled by"), TEXT("state  ·  jumps"));
	for (const FSpaceStar& Star : Sim.Stars())
	{
		TMap<ESpaceFaction, int32> Holds;
		for (const FSpaceSettlement& Town : Sim.Settlements())
		{
			if (Town.Star == Star.Id)
			{
				Holds.FindOrAdd(Factions.Owner(Town.Place))++;
			}
		}
		FString Who;
		for (const TPair<ESpaceFaction, int32>& Each : Holds)
		{
			Who += FString(Who.IsEmpty() ? TEXT("") : TEXT(", ")) + FSpaceFactions::Info(Each.Key).Short;
		}
		const int32 Jumps = Sim.Jumps(Sim.HomeStar(), Star.Id);
		FSpaceMenuRow& Row = Page.Add(Star.Name, FSpaceFactions::Info(Star.Controller).Short,
			FString::Printf(TEXT("%s  ·  %s"), FSpaceWorld::StateName(Star.State), Star.bHome ? TEXT("here") : *FString::FromInt(Jumps)));
		Row.Glyph = TEXT("star");
		Row.Colour = Star.bHome ? Amber : Star.State == ESpaceSystemState::Famine || Star.State == ESpaceSystemState::Unrest ? Red
			: Star.State == ESpaceSystemState::Boom ? Green : Sim.Sectors().IsValidIndex(Star.Sector) && Sim.Sectors()[Star.Sector].bFrontier ? Faint : Glass;
		// Its card: who has how much sway there.
		FSpaceMenuDetail& Card = Row.Detail;
		Card.Title = Star.Name;
		Card.Kind = Sim.Sectors().IsValidIndex(Star.Sector) ? Sim.Sectors()[Star.Sector].Name : FString();
		Card.Glyph = TEXT("star");
		Card.Body = FString::Printf(TEXT("%s. Held mostly by the %s."), *FString(FSpaceWorld::StateName(Star.State)).Left(1).ToUpper().Append(FString(FSpaceWorld::StateName(Star.State)).Mid(1)),
			FSpaceFactions::Info(Star.Controller).Name);
		TArray<TPair<double, int32>> Ranked;
		for (int32 Index = 0; Index < static_cast<int32>(ESpaceFaction::Count); ++Index)
		{
			if (Star.Sway[Index] >= 0.02)
			{
				Ranked.Add({Star.Sway[Index], Index});
			}
		}
		Ranked.Sort([](const TPair<double, int32>& A, const TPair<double, int32>& B) { return A.Key > B.Key; });
		for (const TPair<double, int32>& Each : Ranked)
		{
			const FSpaceFactionInfo& Info = FSpaceFactions::Info(static_cast<ESpaceFaction>(Each.Value));
			Card.Stat(Info.Name, FString::Printf(TEXT("%.0f%%"), Each.Key * 100.0), Each.Key).Colour = Info.Colour;
		}
		FString Lanes;
		for (const int32 Next : Star.Lanes)
		{
			Lanes += FString(Lanes.IsEmpty() ? TEXT("") : TEXT(", ")) + Sim.Stars()[Next].Name;
		}
		Row.Hint = FString::Printf(TEXT("held by %s; lanes to %s"), Who.IsEmpty() ? TEXT("nobody") : *Who, *Lanes);
	}

	// The realms, and who is at war with whom.
	Page.Heading(TEXT("powers"), TEXT("led by"), TEXT("at war with"));
	for (int32 Index = 0; Index < static_cast<int32>(ESpaceFaction::Count); ++Index)
	{
		const ESpaceFaction Which = static_cast<ESpaceFaction>(Index);
		if (!FSpaceFactions::Exists(Which))
		{
			continue;
		}
		const FSpaceFactionInfo& Info = FSpaceFactions::Info(Which);
		const FSpaceRealm& Realm = Sim.Realm(Which);
		const FSpaceLord* Ruler = Sim.Lord(Realm.Ruler);
		FString Wars;
		for (int32 Other = 0; Other < static_cast<int32>(ESpaceFaction::Count); ++Other)
		{
			// (Nobody's war with the pirates is news: everyone is always at war with them.)
			if (Other != Index && FSpaceFactions::Exists(static_cast<ESpaceFaction>(Other)) && Factions.AtWar(Which, static_cast<ESpaceFaction>(Other)) && !Sim.IsPirate(static_cast<ESpaceFaction>(Other)))
			{
				Wars += FString(Wars.IsEmpty() ? TEXT("") : TEXT(", ")) + FSpaceFactions::Info(static_cast<ESpaceFaction>(Other)).Short;
			}
		}
		FSpaceMenuRow& Row = Page.Add(Info.Name, Ruler ? Ruler->Name : FString(TEXT("nobody")), Sim.IsPirate(Which) ? FString(TEXT("everyone")) : Wars.IsEmpty() ? FString(TEXT("at peace")) : Wars);
		Row.Glyph = Info.Emblem;
		Row.Colour = Info.Colour;
		Row.Hint = Realm.Target >= 0 ? FString::Printf(TEXT("their lords are gathering against %s"), *PlaceName(Realm.Target)) : FString(Info.What);
		Row.Act = [this, Which]() { MenuStack.Push([this, Which](FSpaceMenuPage& Next) { RealmPage(Next, Which); Next.Status = BooksStatus(); }); };
	}

	// The movements against the powers: underground, in arms, or won.
	if (Sim.Movements().ContainsByPredicate([](const FSpaceMovement& Each) { return !Each.bGone; }))
	{
		Page.Heading(TEXT("movements"), TEXT("against"), TEXT("where they stand"));
		for (const FSpaceMovement& Front : Sim.Movements())
		{
			if (Front.bGone)
			{
				continue;
			}
			const bool bWon = Front.Faction < ESpaceFaction::Count && Sim.Realm(Front.Faction).Kind == ESpacePolity::State;
			FSpaceMenuRow& Row = Page.Add(Front.Name, FSpaceFactions::Info(Front.Against).Short, bWon ? FString(TEXT("won its war")) : Front.bOpen ? FString(TEXT("IN ARMS")) : FString(TEXT("underground")));
			Row.Glyph = TEXT("star");
			Row.Colour = Front.Colour;
			Row.Hint = FString::Printf(TEXT("for %s%s. Enter: what is known of it"), *Front.Cause, Front.bPlayerLeads ? TEXT("; yours to lead") : Front.bPlayerSworn ? TEXT("; you are one of them") : TEXT(""));
			const int32 Id = Front.Id;
			Row.Act = [this, Id]() { MenuStack.Push([this, Id](FSpaceMenuPage& Next) { MovementPage(Next, Id); Next.Status = BooksStatus(); }); };
		}
	}

	// Who is looking for the player, and the player's own eyes.
	{
		bool bHeading = false;
		for (int32 Index = 0; Index < static_cast<int32>(ESpaceFaction::Count); ++Index)
		{
			const ESpaceFaction Which = static_cast<ESpaceFaction>(Index);
			const double Of = Sim.SuspicionOf(Which);
			if (Of < 5.0 || !FSpaceFactions::Exists(Which))
			{
				continue;
			}
			if (!bHeading)
			{
				Page.Heading(TEXT("who suspects you"), TEXT(""), TEXT("wanted at 70"));
				bHeading = true;
			}
			const bool bWanted = Sim.IsWantedBy(Which);
			FSpaceMenuRow& Row = Page.Add(FString::Printf(TEXT("The %s's security"), FSpaceFactions::Info(Which).Short), bWanted ? FString(TEXT("WANTS YOU")) : FString(TEXT("has heard of you")),
				FString::Printf(TEXT("%.0f"), Of));
			Row.Glyph = TEXT("warning");
			Row.Colour = bWanted ? Red : Of > 40.0 ? Amber : Glass;
			Row.Meter = Of / 100.0;
			Row.MeterColour = bWanted ? Red : Amber;
			Row.Hint = TEXT("it fades with time; a bribe in the right place helps; work for the underground and being named by those arrested raise it");
		}
		bool bContacts = false;
		for (const FSpaceAgent& Agent : Sim.Agents())
		{
			if (!Agent.bPlayers)
			{
				continue;
			}
			if (!bContacts)
			{
				Page.Heading(TEXT("your contacts"), TEXT("at"), TEXT("for"));
				bContacts = true;
			}
			const double Left = FMath::Max(7.0 - (Sim.Now() - Agent.Since) / FSpaceEconomy::DaySeconds, 0.0);
			FSpaceMenuRow& Row = Page.Add(Agent.Name, Sim.PlaceName(Agent.Place), FString::Printf(TEXT("%.0f more days"), Left));
			Row.Glyph = TEXT("scan");
			Row.Hint = TEXT("Enter: what they tell you of the place");
			const int32 Place = Agent.Place;
			Row.Act = [this, Place]() { MenuStack.Push([this, Place](FSpaceMenuPage& Next) { PlacePage(Next, Place); Next.Status = BooksStatus(); }); };
		}
	}

	// The shipyards: what is on their slips, and what it is waiting on.
	if (Sim.Orders().Num() > 0)
	{
		Page.Heading(TEXT("on the slips"), TEXT("for"), TEXT("waiting on"));
		for (const FSpaceOrder& Each : Sim.Orders())
		{
			FString Waiting;
			for (const ESpaceGood Part : {ESpaceGood::Plating, ESpaceGood::Drives, ESpaceGood::Ordnance, ESpaceGood::Electronics})
			{
				if (Each.Need[static_cast<int32>(Part)] >= 1.0)
				{
					Waiting += FString::Printf(TEXT("%s%.0f t %s"), Waiting.IsEmpty() ? TEXT("") : TEXT(", "), Each.Need[static_cast<int32>(Part)],
						*FString(FSpaceEconomy::Good(Part).Name).ToLower());
				}
			}
			FSpaceMenuRow& Row = Page.Add(FString::Printf(TEXT("%s%s at %s"), *FString(FSpaceWorld::ClassName(Each.Class)).Left(1).ToUpper(), *FString(FSpaceWorld::ClassName(Each.Class)).Mid(1),
				*Sim.PlaceName(Each.Yard)), FSpaceFactions::Info(Each.Buyer).Short, Waiting.IsEmpty() ? FString::Printf(TEXT("%.0f h of work"), Each.Hours) : Waiting);
			Row.Glyph = TEXT("hex");
			Row.Colour = Each.Class == FSpaceOrder::EClass::Capital ? Amber : Glass;
			Row.Hint = Each.Name.IsEmpty() ? FString(TEXT("built as its components are hauled in")) : FString::Printf(TEXT("to be named %s"), *Each.Name);
		}
	}

	// The places: how they are doing.
	Page.Heading(TEXT("places"), TEXT("held by"), TEXT("doing"));
	for (const FSpaceSettlement& Town : Sim.Settlements())
	{
		const ESpaceFaction Owner = Factions.Owner(Town.Place);
		// (The worst of what it is going without, and how many more besides, to fit the row.)
		FString Short;
		int32 Worst = -1;
		int32 Others = 0;
		for (int32 Good = 0; Good < static_cast<int32>(ESpaceGood::Count); ++Good)
		{
			if (Town.Short[Good] > 0.25)
			{
				Others += Worst >= 0 ? 1 : 0;
				Worst = Worst < 0 || Town.Short[Good] > Town.Short[Worst] ? Good : Worst;
			}
		}
		if (Worst >= 0)
		{
			Short = FString::Printf(TEXT("short of %s%s"), *FString(FSpaceEconomy::Good(static_cast<ESpaceGood>(Worst)).Name).ToLower(), Others > 0 ? *FString::Printf(TEXT(" +%d"), Others) : TEXT(""));
		}
		const bool bSiege = Sim.UnderSiege(Town.Place);
		const bool bSick = Sim.Now() < Town.SickUntil;
		const FString State = bSiege ? FString(TEXT("UNDER SIEGE")) : bSick ? FString::Printf(TEXT("%s going round"), *Town.Sickness) : !Short.IsEmpty() ? Short
			: Town.Prosperity > 75.0 ? FString(TEXT("thriving")) : Town.Prosperity > 40.0 ? FString(TEXT("getting by")) : FString(TEXT("struggling"));
		FSpaceMenuRow& Row = Page.Add(FString::Printf(TEXT("%s%s"), *Sim.PlaceName(Town.Place), Town.Star == Sim.HomeStar() ? TEXT("") : *FString::Printf(TEXT("  (%s)"), *Sim.Stars()[Town.Star].Name)),
			FSpaceFactions::Info(Owner).Short, State);
		Row.Glyph = TEXT("market");
		Row.Colour = bSiege || bSick ? Red : !Short.IsEmpty() ? Amber : Glass;
		Row.Meter = Town.Prosperity / 100.0;
		Row.MeterColour = Town.Prosperity > 50.0 ? Green : Town.Prosperity > 25.0 ? Amber : Red;
		const FSpaceLord* Holder = Sim.Lord(Town.Lord);
		Row.Hint = FString::Printf(TEXT("%s; its people %s. Enter: its people and its underground"), Holder ? *FString::Printf(TEXT("held for the %s by %s"), FSpaceFactions::Info(Owner).Short, *Holder->Name)
			: TEXT("held by nobody in particular"), *FSpaceWorld::UnrestName(Town.Unrest));
		{
			const int32 Place = Town.Place;
			Row.Act = [this, Place]() { MenuStack.Push([this, Place](FSpaceMenuPage& Next) { PlacePage(Next, Place); Next.Status = BooksStatus(); }); };
		}
		FSpaceMenuDetail& Card = Row.Detail;
		Card.Title = Sim.PlaceName(Town.Place);
		Card.Kind = FString::Printf(TEXT("%s%s"), FSpaceFactions::Info(Owner).Name, Town.bCapital ? TEXT("  ·  seat of the realm") : TEXT(""));
		Card.Glyph = FSpaceFactions::Info(Owner).Emblem;
		Card.Accent = FSpaceFactions::Info(Owner).Colour;
		FString Works;
		for (int32 Kind = 0; Kind < static_cast<int32>(ESpaceWorks::Count); ++Kind)
		{
			if (Town.Works[Kind] > 0.0)
			{
				Works += FString::Printf(TEXT("%s%s"), Works.IsEmpty() ? TEXT("") : TEXT(", "), *FString(FSpaceWorld::WorksInfo(static_cast<ESpaceWorks>(Kind)).Name).ToLower());
			}
		}
		Card.Body = FString::Printf(TEXT("Works: %s.%s"), *Works, bSiege ? TEXT(" Shut in by a siege: nothing comes in, and the garrison is wearing down.") : TEXT(""));
		Card.Stat(TEXT("People"), FString::Printf(TEXT("%.1f thousand"), Town.Population));
		Card.Stat(TEXT("Prosperity"), FString::Printf(TEXT("%.0f"), Town.Prosperity), Town.Prosperity / 100.0).Colour = Row.MeterColour;
		Card.Stat(TEXT("Garrison"), FString::Printf(TEXT("%.0f of %.0f"), Town.Garrison, Town.GarrisonMax), Town.Garrison / FMath::Max(Town.GarrisonMax, 1.0));
		Card.Stat(TEXT("Its people"), FString::Printf(TEXT("%s (%.0f)"), *FSpaceWorld::UnrestName(Town.Unrest), Town.Unrest), Town.Unrest / 100.0).Colour = Town.Unrest > 60.0 ? Red : Town.Unrest > 35.0 ? Amber : Green;
		if (Sim.PlayerSees(Town.Place) && Town.Cells > 0.05)
		{
			const FSpaceMovement* Front = Sim.Movement(Town.CellsFor);
			Card.Stat(TEXT("Underground"), FString::Printf(TEXT("%.1f%s"), Town.Cells, Front ? *FString::Printf(TEXT(", for %s"), *Front->Name) : TEXT(""))).Colour = Amber;
		}
		if (Holder)
		{
			Card.Stat(TEXT("Held by"), Holder->Name);
		}
		for (int32 Good = 0; Good < static_cast<int32>(ESpaceGood::Count); ++Good)
		{
			if (Town.Short[Good] > 0.1)
			{
				Card.Stat(FString::Printf(TEXT("Going without %s"), *FString(FSpaceEconomy::Good(static_cast<ESpaceGood>(Good)).Name).ToLower()), FString::Printf(TEXT("%.0f%%"), Town.Short[Good] * 100.0),
					Town.Short[Good]).Colour = Red;
			}
		}
	}

	// Lords taken in battle, and what it would cost to free them.
	bool bAny = false;
	for (const FSpaceLord& Who : Sim.Lords())
	{
		if (Who.HeldBy >= ESpaceFaction::Count)
		{
			continue;
		}
		if (!bAny)
		{
			Page.Heading(TEXT("held for ransom"), TEXT("held by"), TEXT("ransom"));
			bAny = true;
		}
		const int32 Id = Who.Id;
		FSpaceMenuRow& Row = Page.Add(Who.Name, FString::Printf(TEXT("the %s, at %s"), FSpaceFactions::Info(Who.HeldBy).Short, *PlaceName(Who.HeldAt)), Credits(Sim.RansomFor(Who)));
		Row.Glyph = FSpaceFactions::Info(Who.Faction).Emblem;
		Row.Colour = FSpaceFactions::Info(Who.Faction).Colour;
		Row.Hint = FString::Printf(TEXT("a lord of the %s; pay the ransom and they will remember it (Enter)"), FSpaceFactions::Info(Who.Faction).Short);
		Row.Act = [this, Id]()
		{
			const FSpaceLord* Freed = Sim.Lord(Id);
			const FString Name = Freed ? Freed->Name : FString();
			const bool bPaid = Sim.PayRansom(Id, Economy, Factions);
			Announce(bPaid ? FString::Printf(TEXT("RANSOM PAID: %s IS FREE"), *Name.ToUpper()) : FString(TEXT("NOT ENOUGH MONEY FOR THE RANSOM")));
			if (bPaid)
			{
				Learn(ESpaceSkill::Persuasion, 30.0);
			}
		};
	}

	// The traffic in Helion and on the lanes in and out of it: who is carrying what where. (Raiders keep their own counsel.)
	Page.Heading(TEXT("in and around Helion"), TEXT("ships"), TEXT("doing"));
	TArray<const FSpaceFleet*> Seen;
	for (const FSpaceFleet& Each : Sim.Fleets())
	{
		const bool bHere = Sim.StarOf(Each.At) == Sim.HomeStar() || (Each.Moving() && (Sim.StarOf(Each.To) == Sim.HomeStar() || Sim.StarOf(Each.From) == Sim.HomeStar()));
		if (Each.Kind != FSpaceFleet::EKind::Raider && Each.State != FSpaceFleet::EState::Gone && bHere)
		{
			Seen.Add(&Each);
		}
	}
	Seen.Sort([](const FSpaceFleet& A, const FSpaceFleet& B) { return static_cast<int32>(A.Kind) == static_cast<int32>(B.Kind) ? A.Id < B.Id : static_cast<int32>(A.Kind) > static_cast<int32>(B.Kind); });
	for (const FSpaceFleet* Each : Seen)
	{
		FSpaceMenuRow& Row = Page.Add(Each->Name, FString::FromInt(Each->Ships), FleetDoing(*Each));
		Row.Glyph = Each->Kind == FSpaceFleet::EKind::Hauler || Each->Kind == FSpaceFleet::EKind::Miner ? TEXT("crate") : FSpaceFactions::Info(Each->Faction).Emblem;
		Row.Colour = Each->Faction < ESpaceFaction::Count ? FSpaceFactions::Info(Each->Faction).Colour : Glass;
		Row.Hint = FString::Printf(TEXT("led by %s%s"), *Each->Captain, Each->Hurt > 0.3 ? TEXT(", knocked about") : TEXT(""));
	}
}

void ASpaceGameMode::RealmPage(FSpaceMenuPage& Page, const ESpaceFaction Which)
{
	const FSpaceFactionInfo& Info = FSpaceFactions::Info(Which);
	const FSpaceRealm& Realm = Sim.Realm(Which);
	const auto PlaceName = [this](const int32 Place) { return Sim.PlaceName(Place); };
	Page.Title = Info.Name;
	Page.Glyph = Info.Emblem;
	Page.Subtitle = FString::Printf(TEXT("Treasury %s  ·  %s%s"), *Credits(Realm.Treasury), Realm.Weariness > 40.0 ? TEXT("tired of war") : Realm.Weariness > 15.0 ? TEXT("feeling the war") : TEXT("in good heart"),
		Realm.Target >= 0 ? *FString::Printf(TEXT("  ·  marching on %s"), *PlaceName(Realm.Target)) : TEXT(""));
	Page.Heading(TEXT("how they stand with the others"), TEXT(""), TEXT(""));
	for (int32 Other = 0; Other < static_cast<int32>(ESpaceFaction::Count); ++Other)
	{
		const ESpaceFaction Them = static_cast<ESpaceFaction>(Other);
		if (Them == Which || !FSpaceFactions::Exists(Them))
		{
			continue;
		}
		const int32 Tie = Factions.Between(Which, Them);
		const bool bWar = Factions.AtWar(Which, Them);
		const double Truce = Factions.TruceUntil(Which, Them) - Economy.Now();
		FSpaceMenuRow& Row = Page.Add(FSpaceFactions::Info(Them).Name, bWar ? FString(TEXT("AT WAR")) : Truce > 0.0 ? FString::Printf(TEXT("truce, %.0f h left"), Truce / FSpaceWorld::HourSeconds)
			: FString(TEXT("at peace")), FString::Printf(TEXT("%+d"), Tie));
		Row.Glyph = FSpaceFactions::Info(Them).Emblem;
		Row.Colour = bWar ? Red : Tie > 20 ? Green : Glass;
		Row.Meter = (Tie + 100) / 200.0;
		Row.Hint = Realm.Grievance[Other] > 10.0 ? FString::Printf(TEXT("they have a grievance against the %s"), FSpaceFactions::Info(Them).Short) : FString();
	}
	Page.Heading(TEXT("lords"), TEXT("holds"), TEXT("doing"));
	for (const FSpaceLord& Who : Sim.Lords())
	{
		if (Who.Faction != Which)
		{
			continue;
		}
		FString Holds;
		for (const FSpaceSettlement& Town : Sim.Settlements())
		{
			if (Town.Lord == Who.Id && Factions.Owner(Town.Place) == Which)
			{
				Holds += FString(Holds.IsEmpty() ? TEXT("") : TEXT(", ")) + PlaceName(Town.Place);
			}
		}
		const FSpaceFleet* Host = Sim.Fleet(Who.Fleet);
		const FString Doing = Who.HeldBy < ESpaceFaction::Count ? FString::Printf(TEXT("held by the %s"), FSpaceFactions::Info(Who.HeldBy).Short)
			: Host ? FleetDoing(*Host) : FString(TEXT("at home"));
		FSpaceMenuRow& Row = Page.Add(Who.Name, Holds.IsEmpty() ? FString(TEXT("no land")) : Holds, Doing);
		Row.Glyph = Who.bRuler ? Info.Emblem : TEXT("person");
		Row.Colour = Who.HeldBy < ESpaceFaction::Count ? Faint : Who.bRuler ? Amber : Glass;
		Row.Hint = Who.bRuler ? FString(TEXT("rules the realm")) : Who.Loyalty < -20.0 ? FString(TEXT("restless: thinks little of their ruler")) : Who.Loyalty > 50.0 ? FString(TEXT("loyal to the bone"))
			: FString(TEXT("serves well enough"));
		FSpaceMenuDetail& Card = Row.Detail;
		Card.Title = Who.Name;
		Card.Kind = FString::Printf(TEXT("%s of the %s"), Who.bRuler ? TEXT("Ruler") : TEXT("Lord"), Info.Short);
		Card.Glyph = Info.Emblem;
		Card.Accent = Info.Colour;
		Card.Body = FString::Printf(TEXT("%s%s %s"), Who.Valour > 70 ? TEXT("Fearless in a fight. ") : Who.Valour < 35 ? TEXT("Careful with their ships. ") : TEXT(""),
			Who.Honour > 20 ? TEXT("Keeps their word.") : Who.Honour < -20 ? TEXT("Not to be trusted far.") : TEXT(""), Who.Greed > 70 ? TEXT("Wants land and money above all.") : TEXT(""));
		Card.Stat(TEXT("Renown"), FString::FromInt(Who.Renown), FMath::Min(Who.Renown / 400.0, 1.0));
		Card.Stat(TEXT("Battles won"), FString::Printf(TEXT("%d of %d"), Who.Won, Who.Battles));
		Card.Stat(TEXT("Loyalty to their ruler"), FString::Printf(TEXT("%+.0f"), Who.Loyalty), (Who.Loyalty + 100.0) / 200.0);
		Card.Stat(TEXT("Thinks of you"), FString::Printf(TEXT("%+.0f"), Who.Opinion), (Who.Opinion + 100.0) / 200.0).Colour = Who.Opinion >= 0.0 ? Green : Red;
		if (Host)
		{
			Card.Stat(TEXT("Host"), FString::Printf(TEXT("%d ships"), Host->Ships));
		}
		const FString Wants = Sim.FavourText(Who);
		if (!Wants.IsEmpty())
		{
			Card.Body += FString::Printf(TEXT(" Just now %s."), *Wants);
			Row.Hint = FString::Printf(TEXT("%s; wants something of you. Enter: an audience"), *Row.Hint);
		}
		else
		{
			Row.Hint = FString::Printf(TEXT("%s. Enter: an audience"), *Row.Hint);
		}
		if (!Who.bPlayer)
		{
			const int32 Id = Who.Id;
			Row.Act = [this, Id]() { MenuStack.Push([this, Id](FSpaceMenuPage& Next) { LordPage(Next, Id); Next.Status = BooksStatus(); }); };
		}
	}
}

void ASpaceGameMode::LordPage(FSpaceMenuPage& Page, const int32 LordId)
{
	const FSpaceLord* Who = Sim.Lord(LordId);
	if (!Who)
	{
		Page.Title = TEXT("Gone");
		return;
	}
	const FSpaceFactionInfo& Info = FSpaceFactions::Info(Who->Faction);
	Page.Title = Who->Name;
	Page.Glyph = Who->bRuler ? Info.Emblem : TEXT("person");
	Page.Subtitle = FString::Printf(TEXT("%s of the %s  ·  thinks %+.0f of you  ·  loyalty to their ruler %+.0f"), Who->bRuler ? TEXT("Ruler") : TEXT("Lord"), Info.Short, Who->Opinion, Who->Loyalty);
	const FString Wants = Sim.FavourText(*Who);
	Page.Heading(TEXT("what they want"), TEXT(""), TEXT(""));
	{
		FSpaceMenuRow& Row = Page.Add(Wants.IsEmpty() ? FString(TEXT("Nothing of you, just now")) : FString::Printf(TEXT("They are %s"), *Wants), TEXT(""), TEXT(""));
		Row.Glyph = TEXT("jobs");
		if (Who->Favour == FSpaceLord::EFavour::Money)
		{
			Row.Hint = TEXT("Enter: give it");
			Row.Act = [this, LordId]() { const FString Why = Sim.DoMoneyFavour(LordId, Economy); Announce(Why.IsEmpty() ? FString(TEXT("THEY WILL NOT FORGET IT")) : Why.ToUpper()); };
		}
		else if (Who->Favour == FSpaceLord::EFavour::Goods)
		{
			Row.Hint = FString::Printf(TEXT("the job is on the board at %s"), *Sim.PlaceName(Who->FavourPlace));
		}
	}
	Page.Heading(TEXT("what you can do"), TEXT(""), TEXT(""));
	for (const int32 Amount : {1000, 5000})
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Give them a gift"), TEXT("money, discreetly"), Credits(Amount));
		Row.Glyph = TEXT("credits");
		Row.Hint = Who->Greed > 60 ? FString(TEXT("they love money")) : Who->Honour > 20 ? FString(TEXT("they are not easily bought")) : FString(TEXT("it will not hurt"));
		Row.Act = [this, LordId, Amount]() { const FString Why = Sim.GiveGift(LordId, Amount, Economy); Announce(Why.IsEmpty() ? FString(TEXT("THE GIFT IS TAKEN")) : Why.ToUpper()); };
	}
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Ask what they know"), TEXT("of their realm's security"), TEXT(""));
		Row.Glyph = TEXT("scan");
		Row.Hint = TEXT("if they trust you: the underground in their places, and the informers watching it, for a week");
		Row.Act = [this, LordId]() { const FString Why = Sim.AskWhatTheyKnow(LordId, Factions); Announce(Why.IsEmpty() ? FString(TEXT("THEY TELL YOU WHAT THEY KNOW")) : Why.ToUpper()); };
	}
	if (Who->bRuler)
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Ask for land of your own"), TEXT("as one of their lords"), TEXT(""));
		Row.Glyph = TEXT("market");
		Row.Hint = TEXT("if you are sworn to them, of some rank and renown, and they think well of you");
		Row.Act = [this, LordId]() { const FString Why = Sim.AskForLand(LordId, Factions); Announce(Why.IsEmpty() ? FString(TEXT("YOU HAVE BEEN GIVEN LAND")) : Why.ToUpper()); };
	}
	// Their house: whom they are married to, where they are feasting, and courting them.
	Page.Heading(TEXT("their house"), TEXT(""), TEXT(""));
	{
		const FSpaceLord* Wed = Sim.Lord(Who->Spouse);
		const FSpaceFeast* Feast = Sim.FeastOf(LordId);
		FSpaceMenuRow& Row = Page.Add(Who->Spouse == -1 ? FString(TEXT("Not married")) : Wed && Wed->bPlayer ? FString(TEXT("Married to you"))
			: Wed ? FString::Printf(TEXT("Married to %s of the %s"), *Wed->Name, FSpaceFactions::Info(Wed->Faction).Short) : FString(TEXT("Married to you")),
			Feast ? FString::Printf(TEXT("feasting at %s"), *Sim.PlaceName(Feast->Place)) : FString(), Sim.TimesCourted(LordId) > 0 ? FString::Printf(TEXT("courted %d"), Sim.TimesCourted(LordId)) : FString());
		Row.Glyph = TEXT("person");
		Row.Hint = TEXT("marriages join houses: their realms make war on each other less readily");
	}
	if (Who->Spouse == -1 && Sim.PlayerSpouseId() <= 0)
	{
		const FSpaceFeast* Feast = Sim.FeastOf(LordId);
		FSpaceMenuRow& Court = Page.Add(TEXT("Court them"), TEXT("an evening in their company"), TEXT(""));
		Court.Glyph = TEXT("star");
		Court.Hint = Feast && Feast->Place == DockedPlace() ? FString(TEXT("once a day: they think the better of you, the more so for a persuasive pilot of renown"))
			: Feast ? FString::Printf(TEXT("they are at a feast at %s: be in port there"), *Sim.PlaceName(Feast->Place)) : FString(TEXT("lords are courted at feasts: they are at none now"));
		Court.Act = [this, LordId]() { const FString Why = Sim.Court(LordId, Factions); Announce(Why.IsEmpty() ? FString(TEXT("A PLEASANT EVENING")) : Why.ToUpper()); };
		const FString Bar = Sim.CannotPropose(LordId, Factions);
		FSpaceMenuRow& Ask = Page.Add(TEXT("Ask them to marry you"), TEXT("joining your house to theirs"), TEXT(""));
		Ask.Glyph = TEXT("star");
		Ask.Colour = Bar.IsEmpty() ? Green : InkDim;
		Ask.Hint = Bar.IsEmpty() ? FString(TEXT("they would say yes: a dowry, a lasting friend, their realm the warmer to you")) : Bar;
		Ask.Act = [this, LordId]() { const FString Why = Sim.Propose(LordId, Economy, Factions); Announce(Why.IsEmpty() ? FString(TEXT("YOU ARE MARRIED")) : Why.ToUpper()); };
	}
	if (Sim.Movements().ContainsByPredicate([](const FSpaceMovement& Each) { return Each.bPlayerLeads && !Each.bGone; }) && !Who->bRuler)
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Win them over to your movement"), TEXT("with all they hold"), TEXT(""));
		Row.Glyph = TEXT("star");
		Row.Colour = Amber;
		Row.Hint = TEXT("one who thinks well of you and little of their own ruler may come over, bringing their places; their realm will make war on you for it");
		Row.Act = [this, LordId]() { const FString Why = Sim.WinOver(LordId, Factions); Announce(Why.IsEmpty() ? FString(TEXT("THEY HAVE COME OVER TO YOU")) : Why.ToUpper()); };
	}
}

void ASpaceGameMode::FeastPage(FSpaceMenuPage& Page, const int32 Place)
{
	const FSpaceFeast* Feast = Sim.FeastAt(Place);
	Page.Title = FString::Printf(TEXT("A feast at %s"), *Sim.PlaceName(Place));
	Page.Glyph = TEXT("star");
	if (!Feast)
	{
		Page.Subtitle = TEXT("It is over.");
		return;
	}
	const bool bThere = DockedPlace() == Place;
	Page.Subtitle = FString::Printf(TEXT("Held by the %s  ·  %d lords  ·  %s"), FSpaceFactions::Info(Feast->Host).Short, Feast->Guests.Num(),
		bThere ? TEXT("you are here") : TEXT("be in port here to attend"));
	Page.Heading(TEXT("the guests"), TEXT("of"), TEXT("thinks of you"));
	for (const int32 Id : Feast->Guests)
	{
		const FSpaceLord* Who = Sim.Lord(Id);
		if (!Who)
		{
			continue;
		}
		FSpaceMenuRow& Row = Page.Add(Who->Name, FSpaceFactions::Info(Who->Faction).Short, FString::Printf(TEXT("%+.0f"), Who->Opinion));
		Row.Glyph = Who->bRuler ? FSpaceFactions::Info(Who->Faction).Emblem : TEXT("person");
		Row.Colour = Who->Spouse == -1 ? Caution : InkDim;
		Row.Hint = Who->Spouse == -1 ? FString::Printf(TEXT("not married%s; Enter: an audience"), Sim.TimesCourted(Id) > 0 ? *FString::Printf(TEXT(", courted %d"), Sim.TimesCourted(Id)) : TEXT(""))
			: FString(TEXT("married; Enter: an audience"));
		Row.Act = [this, Id]() { MenuStack.Push([this, Id](FSpaceMenuPage& Next) { LordPage(Next, Id); Next.Status = BooksStatus(); }); };
	}
}

void ASpaceGameMode::HoldingPage(FSpaceMenuPage& Page, const int32 Place)
{
	const FSpaceSettlement* Town = Sim.Settlement(Place);
	Page.Title = Sim.PlaceName(Place);
	Page.Glyph = TEXT("market");
	if (!Town || !Sim.IsPlayers(Place))
	{
		Page.Subtitle = TEXT("No longer yours.");
		return;
	}
	Page.Subtitle = FString::Printf(TEXT("Yours to hold for the %s  ·  %.1f thousand people  ·  prosperity %.0f%s"), FSpaceFactions::Info(Factions.Owner(Place)).Short, Town->Population,
		Town->Prosperity, Sim.UnderSiege(Place) ? TEXT("  ·  UNDER SIEGE") : TEXT(""));
	Page.Heading(TEXT("taxes"), TEXT(""), TEXT("pays you a day"));
	static const TCHAR* Levels[] = {TEXT("light"), TEXT("usual"), TEXT("heavy")};
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Tax"), Levels[FMath::Clamp(Town->Tax, 0, 2)], FString::Printf(TEXT("%d cr"), Sim.HolderShare(*Town)));
		Row.Glyph = TEXT("market");
		Row.Meter = Town->Tax / 2.0;
		Row.Hint = TEXT("left and right: a light tax lets the place grow; a heavy one pays half again and wears its people down");
		Row.ActLeft = [this, Place]() { if (const FSpaceSettlement* Each = Sim.Settlement(Place)) { Sim.SetTax(Place, Each->Tax - 1); } };
		Row.ActRight = [this, Place]() { if (const FSpaceSettlement* Each = Sim.Settlement(Place)) { Sim.SetTax(Place, Each->Tax + 1); } };
	}
	Page.Heading(TEXT("defences"), TEXT("strength"), TEXT("cost"));
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Strengthen the garrison"), FString::Printf(TEXT("%.0f of %.0f"), Town->Garrison, Town->GarrisonMax),
			FString::Printf(TEXT("%d cr"), FSpaceWorld::FortifyPrice));
		Row.Glyph = TEXT("shield");
		Row.Meter = Town->Garrison / FMath::Max(Town->GarrisonMax, 1.0);
		Row.Hint = TEXT("more guns and ships to hold it with: a siege takes longer, and needs more to storm it");
		Row.Act = [this, Place]() { Announce(Sim.Fortify(Place, Economy) ? FString(TEXT("THE GARRISON IS STRENGTHENED")) : FString(TEXT("NOT ENOUGH MONEY, OR IT CANNOT HOLD MORE"))); };
	}
	Page.Heading(TEXT("works"), TEXT("tonnes an hour"), TEXT("enlarge"));
	for (int32 Kind = 0; Kind < static_cast<int32>(ESpaceWorks::Count); ++Kind)
	{
		if (Town->Works[Kind] <= 0.0)
		{
			continue;
		}
		const FSpaceWorksInfo& Info = FSpaceWorld::WorksInfo(static_cast<ESpaceWorks>(Kind));
		FSpaceMenuRow& Row = Page.Add(Info.Name, FString::Printf(TEXT("%.1f of %s"), Town->Works[Kind], *FString(FSpaceEconomy::Good(Info.Out).Name).ToLower()),
			FString::Printf(TEXT("%d cr"), FSpaceWorld::EnlargePrice));
		Row.Glyph = TEXT("part");
		Row.Hint = TEXT("a fifth more of what it makes: more to sell, and more for the place to live on");
		const ESpaceWorks Which = static_cast<ESpaceWorks>(Kind);
		Row.Act = [this, Place, Which]() { Announce(Sim.Enlarge(Place, Which, Economy) ? FString(TEXT("THE WORKS ARE ENLARGED")) : FString(TEXT("NOT ENOUGH MONEY"))); };
	}
}

void ASpaceGameMode::PlacePage(FSpaceMenuPage& Page, const int32 Place)
{
	const FSpaceSettlement* Town = Sim.Settlement(Place);
	Page.Title = Sim.PlaceName(Place);
	Page.Glyph = TEXT("market");
	if (!Town)
	{
		return;
	}
	const ESpaceFaction Owner = Factions.Owner(Place);
	const bool bSees = Sim.PlayerSees(Place);
	Page.Subtitle = FString::Printf(TEXT("Held by the %s  ·  %.1f thousand people  ·  their mood: %s"), FSpaceFactions::Info(Owner).Short, Town->Population, *FSpaceWorld::UnrestName(Town->Unrest));
	Page.Heading(TEXT("its people"), TEXT(""), TEXT(""));
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("How they feel"), FSpaceWorld::UnrestName(Town->Unrest), FString::Printf(TEXT("%.0f of 100"), Town->Unrest));
		Row.Glyph = TEXT("person");
		Row.Meter = Town->Unrest / 100.0;
		Row.MeterColour = Town->Unrest > 60.0 ? Fault : Town->Unrest > 35.0 ? Caution : Green;
		FString Why;
		const auto Because = [&Why](const bool bTrue, const TCHAR* What) { if (bTrue) { Why += FString(Why.IsEmpty() ? TEXT("") : TEXT(", ")) + What; } };
		Because(Town->Tax >= 2, TEXT("heavy taxes"));
		Because(Town->Prosperity < 35.0, TEXT("hard times"));
		Because(Town->Native < ESpaceFaction::Count && Owner != Town->Native && !Sim.MovementOf(Owner), TEXT("rule by outsiders"));
		Because(Sim.Realm(Owner).Liege < ESpaceFaction::Count, TEXT("the Commonwealth's tribute"));
		Because(Town->Heat > 0.5, TEXT("the arrests"));
		bool bHungry = false;
		for (int32 Good = 0; Good < 2; ++Good)
		{
			bHungry |= Town->Short[Good] > 0.15;
		}
		Because(bHungry, TEXT("hunger"));
		Row.Hint = Why.IsEmpty() ? FString(TEXT("nothing much to complain of")) : FString::Printf(TEXT("what galls them: %s"), *Why);
	}
	if (Sim.Now() < Town->StrikeUntil || Sim.Now() < Town->WreckedUntil)
	{
		Page.Add(Sim.Now() < Town->WreckedUntil ? TEXT("Its works are wrecked") : TEXT("Its workers are on strike"), TEXT(""), TEXT("")).Colour = Caution;
	}
	Page.Heading(TEXT("in the dark"), TEXT(""), TEXT(""));
	if (bSees)
	{
		const FSpaceMovement* Front = Sim.Movement(Town->CellsFor);
		FSpaceMenuRow& Cells = Page.Add(TEXT("The underground"), Town->Cells > 0.05 ? FString::Printf(TEXT("%.1f strong"), Town->Cells) : FString(TEXT("none to speak of")),
			Front ? Front->Short : FString());
		Cells.Glyph = TEXT("star");
		Cells.Meter = FMath::Clamp(Town->Cells / FMath::Max(Town->Garrison, 1.0), 0.0, 1.0);
		Cells.Hint = FString::Printf(TEXT("against a garrison of %.0f: stronger than it, with the people angry and arms put by, they can rise"), Town->Garrison);
		int32 Informers = 0;
		for (const FSpaceAgent& Agent : Sim.Agents())
		{
			Informers += Agent.Place == Place && Agent.Kind == FSpaceAgent::EKind::Informer && !Agent.bPlayers ? 1 : 0;
		}
		FSpaceMenuRow& Watch = Page.Add(TEXT("The security"), FString::Printf(TEXT("watching %s"), Town->Watch > 60.0 ? TEXT("hard") : Town->Watch > 30.0 ? TEXT("closely") : TEXT("idly")),
			FString::Printf(TEXT("%d informer%s, %d held"), Informers, Informers == 1 ? TEXT("") : TEXT("s"), Town->Held));
		Watch.Glyph = TEXT("scan");
		Watch.Meter = Town->Watch / 100.0;
		Watch.Hint = TEXT("the keener the watch and the more informers, the more arrests; and every arrest makes the people angrier");
	}
	else
	{
		Page.Add(TEXT("You know nothing of what goes on here out of sight"), TEXT(""), TEXT("")).Hint = TEXT("a contact here would tell you");
	}
	// What can be done.
	Page.Heading(TEXT("what you can do"), TEXT(""), TEXT("cost"));
	if (!Sim.Agents().ContainsByPredicate([Place](const FSpaceAgent& Agent) { return Agent.bPlayers && Agent.Place == Place; }))
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Pay someone here to keep you told"), TEXT("for a week"), TEXT("600 cr"));
		Row.Glyph = TEXT("scan");
		Row.Hint = TEXT("a contact: the underground here, the security's informers, who is held");
		Row.Act = [this, Place]() { const FString Why = Sim.HireContact(Place, Economy); Announce(Why.IsEmpty() ? FString(TEXT("YOU HAVE A CONTACT THERE NOW")) : Why.ToUpper()); };
	}
	if (Town->Watch >= 12.0 && !Sim.IsPirate(Owner) && Owner < ESpaceFaction::Count)
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Pay the security to look the other way"), TEXT("for a few days"), Credits(Sim.BribePrice(Place)));
		Row.Glyph = TEXT("credits");
		Row.Hint = FString::Printf(TEXT("the watch here eases off, and they think a little less of you; a keen watch, or one that suspects you already (%.0f), may report the offer"),
			Sim.SuspicionOf(Owner));
		Row.Act = [this, Place]() { const FString Why = Sim.BribeSecurity(Place, Economy, Factions); Announce(Why.IsEmpty() ? FString(TEXT("THEY WILL LOOK THE OTHER WAY")) : Why.ToUpper()); };
	}
	const FSpaceMovement* Front = Sim.Movement(Town->CellsFor);
	if (Front && !Front->bGone && !Front->bPlayerSworn)
	{
		FSpaceMenuRow& Row = Page.Add(FString::Printf(TEXT("Join %s"), *Front->Name), FString::Printf(TEXT("they think %d of you"), Factions.Standing(Front->Faction)), TEXT(""));
		Row.Glyph = TEXT("star");
		Row.Colour = Front->Colour;
		Row.Hint = FString::Printf(TEXT("against the %s, for %s: they take in those who have done something for them"), FSpaceFactions::Info(Front->Against).Short, *Front->Cause);
		const int32 Id = Front->Id;
		Row.Act = [this, Id]() { const FString Why = Sim.JoinMovement(Id, Factions); Announce(Why.IsEmpty() ? FString(TEXT("YOU ARE ONE OF THEM NOW")) : Why.ToUpper()); };
	}
	if (Front && (Front->bPlayerSworn || Front->bPlayerLeads) && !Front->bGone)
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Fund the cells here"), FString::Printf(TEXT("for %s"), *Front->Short), TEXT("2,500 cr"));
		Row.Glyph = TEXT("market");
		Row.Hint = TEXT("safe houses, printing, people's wages: the cells grow");
		const int32 Id = Front->Id;
		Row.Act = [this, Id, Place]() { const FString Why = Sim.FundCells(Id, Place, 2500, Economy); Announce(Why.IsEmpty() ? FString(TEXT("THE CELLS ARE FUNDED")) : Why.ToUpper()); };
	}
	if (Front && Front->bPlayerLeads && Owner == Front->Against)
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Call the rising"), FString::Printf(TEXT("%.1f against %.1f"), Town->Cells, Town->Garrison), TEXT(""));
		Row.Glyph = TEXT("gun");
		Row.Colour = Fault;
		Row.Hint = TEXT("the cells come out and take the place: there is no going back from it");
		const int32 Id = Front->Id;
		Row.Act = [this, Id, Place]() { const FString Why = Sim.CallRising(Id, Place, Factions); Announce(Why.IsEmpty() ? FString(TEXT("THE RISING HAS BEGUN")) : Why.ToUpper()); };
	}
	if (!Sim.Movements().ContainsByPredicate([](const FSpaceMovement& Each) { return Each.bPlayerLeads && !Each.bGone; }))
	{
		FSpaceMenuRow& Row = Page.Add(TEXT("Found a movement here"), TEXT("against its masters"), TEXT("5,000 cr"));
		Row.Glyph = TEXT("star");
		Row.Hint = TEXT("printing, safe houses, the first arms: you lead it, where the people are angry enough to follow");
		Row.Act = [this, Place]() { const FString Why = Sim.FoundMovement(Place, FString(), Economy, Factions); Announce(Why.IsEmpty() ? FString(TEXT("YOUR MOVEMENT IS BORN")) : Why.ToUpper()); };
	}
}

void ASpaceGameMode::MovementPage(FSpaceMenuPage& Page, const int32 MovementId)
{
	const FSpaceMovement* Front = Sim.Movement(MovementId);
	if (!Front)
	{
		Page.Title = TEXT("Gone");
		return;
	}
	const bool bInside = Front->bPlayerSworn || Front->bPlayerLeads;
	const FSpaceLord* Leader = Sim.Lord(Front->Leader);
	Page.Title = Front->Name;
	Page.Glyph = TEXT("star");
	Page.Subtitle = FString::Printf(TEXT("Against the %s, for %s  ·  led by %s%s"), FSpaceFactions::Info(Front->Against).Short, *Front->Cause,
		Front->bPlayerLeads ? TEXT("you") : Leader ? *Leader->Name : TEXT("nobody known"), Front->bOpen ? TEXT("  ·  IN ARMS") : TEXT(""));
	Page.Heading(TEXT("what it has done"), TEXT(""), TEXT(""));
	Page.Add(TEXT("Risings"), FString::FromInt(Front->Risings), TEXT("")).Glyph = TEXT("gun");
	Page.Add(TEXT("Sabotage"), FString::FromInt(Front->Sabotage), TEXT("")).Glyph = TEXT("part");
	Page.Add(TEXT("Its people arrested"), FString::FromInt(Front->Arrested), TEXT("")).Glyph = TEXT("person");
	if (bInside)
	{
		Page.Add(TEXT("Funds"), FString::Printf(TEXT("%d cr"), Front->Funds), FString::Printf(TEXT("%d t of arms put by"), Front->Arms)).Glyph = TEXT("market");
		FSpaceMenuRow& Rooting = Page.Add(TEXT("Look for informers among us"), TEXT("800 cr of its funds"), TEXT(""));
		Rooting.Glyph = TEXT("scan");
		Rooting.Hint = TEXT("the security works its people into every movement; a hunt finds some, and now and then the wrong one");
		Rooting.Act = [this, MovementId]() { const FString Why = Sim.RootOutInformers(MovementId, Factions); Announce(Why.IsEmpty() ? FString(TEXT("INFORMERS FOUND AND DEALT WITH")) : Why.ToUpper()); };
	}
	Page.Heading(TEXT("where it is"), TEXT("held by"), TEXT("strength"));
	for (const FSpaceSettlement& Town : Sim.Settlements())
	{
		const bool bHeld = Factions.Owner(Town.Place) == Front->Faction;
		if (!bHeld && (Town.CellsFor != Front->Id || Town.Cells < 0.05 || (!bInside && !Sim.PlayerSees(Town.Place))))
		{
			continue;
		}
		FSpaceMenuRow& Row = Page.Add(Sim.PlaceName(Town.Place), FSpaceFactions::Info(Factions.Owner(Town.Place)).Short,
			bHeld ? FString::Printf(TEXT("held, garrison %.0f"), Town.Garrison) : FString::Printf(TEXT("cells %.1f"), Town.Cells));
		Row.Glyph = bHeld ? TEXT("shield") : TEXT("star");
		Row.Colour = bHeld ? Front->Colour : Caution;
		Row.Hint = TEXT("Enter: the place");
		const int32 Place = Town.Place;
		Row.Act = [this, Place]() { MenuStack.Push([this, Place](FSpaceMenuPage& Next) { PlacePage(Next, Place); Next.Status = BooksStatus(); }); };
	}
}

void ASpaceGameMode::CompanyPage(FSpaceMenuPage& Page)
{
	const ESpaceFaction Corp = Sim.PlayerCorporation();
	Page.Title = Corp < ESpaceFaction::Count ? FString(FSpaceFactions::Info(Corp).Name) : FString(TEXT("No company"));
	Page.Glyph = TEXT("hex");
	if (Corp >= ESpaceFaction::Count)
	{
		return;
	}
	const FSpaceRealm& Books = Sim.Realm(Corp);
	Page.Subtitle = FString::Printf(TEXT("Treasury %d cr  ·  made %d cr the last day"), Books.Treasury, Sim.CompanyYesterday());
	Page.Heading(TEXT("money"), TEXT(""), TEXT(""));
	{
		FSpaceMenuRow& In = Page.Add(TEXT("Put money in"), TEXT("from your purse"), TEXT("5,000 cr"));
		In.Glyph = TEXT("credits");
		In.Act = [this]() { const FString Why = Sim.CompanyDeposit(5000, Economy); Announce(Why.IsEmpty() ? FString(TEXT("5,000 CR PUT INTO THE COMPANY")) : Why.ToUpper()); };
		FSpaceMenuRow& Out = Page.Add(TEXT("Take money out"), TEXT("into your purse"), TEXT("5,000 cr"));
		Out.Glyph = TEXT("credits");
		Out.Act = [this]() { const FString Why = Sim.CompanyWithdraw(5000, Economy); Announce(Why.IsEmpty() ? FString(TEXT("5,000 CR TAKEN OUT")) : Why.ToUpper()); };
	}
	Page.Heading(TEXT("works it owns"), TEXT("where"), TEXT("last day  ·  in all"));
	for (const FSpaceHolding& Each : Sim.Holdings())
	{
		if (Each.Owner != Corp)
		{
			continue;
		}
		FSpaceMenuRow& Row = Page.Add(FSpaceWorld::WorksInfo(Each.Works).Name, FString::Printf(TEXT("%s, %.1f t an hour"), *Sim.PlaceName(Each.Place), Each.Level),
			FString::Printf(TEXT("%d  ·  %d cr"), Each.Yesterday, Each.Earned));
		Row.Glyph = TEXT("part");
		Row.Hint = FString::Printf(TEXT("its share of what %s makes of %s, sold there, less its inputs and the owners' cut"), *Sim.PlaceName(Each.Place),
			*FString(FSpaceEconomy::Good(FSpaceWorld::WorksInfo(Each.Works).Out).Name).ToLower());
	}
	for (const FSpaceSettlement& Town : Sim.Settlements())
	{
		if (Factions.Owner(Town.Place) == Corp)
		{
			FSpaceMenuRow& Row = Page.Add(Sim.PlaceName(Town.Place), FString::Printf(TEXT("its own, %.1f thousand people"), Town.Population), FString::Printf(TEXT("pays its taxes")));
			Row.Glyph = TEXT("market");
			Row.Hint = TEXT("an outpost of the company's: its works are listed above, and its people's taxes are the company's too");
		}
	}
	Page.Heading(TEXT("building"), TEXT("waiting on"), TEXT("work left"));
	if (Books.Treasury <= 0 && Sim.Projects().ContainsByPredicate([Corp](const FSpaceProject& Each) { return Each.Owner == Corp; }))
	{
		FSpaceMenuRow& Broke = Page.Add(TEXT("Nothing is being built: the treasury is empty"), TEXT("materials are bought as they go in"), TEXT(""));
		Broke.Glyph = TEXT("warning");
		Broke.Colour = Caution;
	}
	for (const FSpaceProject& Each : Sim.Projects())
	{
		if (Each.Owner != Corp)
		{
			continue;
		}
		FString Waiting;
		for (int32 Good = 0; Good < static_cast<int32>(ESpaceGood::Count); ++Good)
		{
			if (Each.Need[Good] > 0.5)
			{
				Waiting += FString::Printf(TEXT("%s%.0f t %s"), Waiting.IsEmpty() ? TEXT("") : TEXT(", "), Each.Need[Good], *FString(FSpaceEconomy::Good(static_cast<ESpaceGood>(Good)).Name).ToLower());
			}
		}
		FSpaceMenuRow& Row = Page.Add(Each.Name, Waiting.IsEmpty() ? FString(TEXT("nothing")) : Waiting, FString::Printf(TEXT("%.0f h"), Each.Hours));
		Row.Glyph = TEXT("yard");
		Row.Hint = FString::Printf(TEXT("built as its materials are there at %s: what you sell there goes into it"), *Sim.PlaceName(Each.Place));
	}
	Page.Heading(TEXT("build"), TEXT(""), TEXT(""));
	{
		FSpaceMenuRow& Works = Page.Add(TEXT("Works at a place"), TEXT("wells to drive works"), TEXT(""));
		Works.Glyph = TEXT("part");
		Works.Hint = TEXT("at a place whose owners know you well enough to give leave; they take a tenth, and a cut of what it makes");
		Works.Act = [this]() { MenuStack.Push([this](FSpaceMenuPage& Next) { CompanyBuildPage(Next); Next.Status = BooksStatus(); }); };
		FSpaceMenuRow& Colony = Page.Add(TEXT("An outpost by a field"), TEXT("in another system"), Credits(FSpaceWorld::OutpostPrice));
		Colony.Glyph = TEXT("ore");
		Colony.Hint = TEXT("a mine or gas station of the company's own: its people's taxes are yours, and what it digs is sold in its system");
		Colony.Act = [this]() { MenuStack.Push([this](FSpaceMenuPage& Next) { CompanyOutpostPage(Next); Next.Status = BooksStatus(); }); };
	}
}

void ASpaceGameMode::CompanyBuildPage(FSpaceMenuPage& Page)
{
	Page.Title = TEXT("Where to build");
	Page.Glyph = TEXT("part");
	Page.Subtitle = TEXT("Places whose owners will give your company leave; the rest, and why not");
	Page.Heading(TEXT("place"), TEXT("held by"), TEXT(""));
	for (const FSpaceSettlement& Town : Sim.Settlements())
	{
		const FString Why = Sim.MayBuildAt(Town.Place, Factions);
		FSpaceMenuRow& Row = Page.Add(FString::Printf(TEXT("%s%s"), *Sim.PlaceName(Town.Place), Town.Star == Sim.HomeStar() ? TEXT("") : *FString::Printf(TEXT("  (%s)"), *Sim.Stars()[Town.Star].Name)),
			FSpaceFactions::Info(Factions.Owner(Town.Place)).Short, Why.IsEmpty() ? FString(TEXT("will give leave")) : FString());
		Row.Glyph = TEXT("market");
		Row.Colour = Why.IsEmpty() ? Green : InkDim;
		Row.Hint = Why.IsEmpty() ? FString(TEXT("Enter: what to build there")) : Why;
		if (Why.IsEmpty())
		{
			const int32 Place = Town.Place;
			Row.Act = [this, Place]() { MenuStack.Push([this, Place](FSpaceMenuPage& Next) { CompanyWorksPage(Next, Place); Next.Status = BooksStatus(); }); };
		}
	}
}

void ASpaceGameMode::CompanyWorksPage(FSpaceMenuPage& Page, const int32 Place)
{
	Page.Title = FString::Printf(TEXT("Build at %s"), *Sim.PlaceName(Place));
	Page.Glyph = TEXT("part");
	Page.Subtitle = TEXT("The labour is paid now from the company's treasury; the materials are drawn from the place's own stock as they come in");
	Page.Heading(TEXT("works"), TEXT("makes"), TEXT("labour"));
	for (int32 Kind = 0; Kind < static_cast<int32>(ESpaceWorks::Count); ++Kind)
	{
		const ESpaceWorks Which = static_cast<ESpaceWorks>(Kind);
		const FSpaceWorksInfo& Info = FSpaceWorld::WorksInfo(Which);
		const double Margin = Sim.WorksMargin(Place, Which, Economy);
		const bool bFed = Sim.WorksInputsThere(Place, Which, Economy);
		FSpaceMenuRow& Row = Page.Add(Info.Name, FString::Printf(TEXT("%s, %+.0f cr a tonne%s"), FSpaceEconomy::Good(Info.Out).Name, Margin, bFed ? TEXT("") : TEXT(", would stand idle")),
			Credits(FSpaceWorld::WorksPrice(Which)));
		Row.Glyph = TEXT("part");
		Row.Colour = Margin > 0.0 && bFed ? Green : InkDim;
		FString Inputs;
		for (int32 Input = 0; Input < 3; ++Input)
		{
			if (Info.In[Input] < ESpaceGood::Count && Info.PerTonne[Input] > 0.0)
			{
				Inputs += FString::Printf(TEXT("%s%s"), Inputs.IsEmpty() ? TEXT("") : TEXT(", "), *FString(FSpaceEconomy::Good(Info.In[Input]).Name).ToLower());
			}
		}
		Row.Hint = FString::Printf(TEXT("%s; what it makes sells here for %+.0f cr a tonne over its inputs now (prices move)%s; its materials are bought as they go in"),
			Inputs.IsEmpty() ? TEXT("needs nothing but its people") : *FString::Printf(TEXT("uses %s"), *Inputs), Margin,
			bFed ? TEXT("") : TEXT(", but it would stand idle: its inputs are short here, or its warehouses already full of what it makes"));
		Row.Act = [this, Place, Which]() { const FString Why = Sim.BuildWorks(Place, Which, Economy, Factions); Announce(Why.IsEmpty() ? FString(TEXT("BUILDING HAS BEGUN")) : Why.ToUpper()); };
	}
}

void ASpaceGameMode::CompanyOutpostPage(FSpaceMenuPage& Page)
{
	Page.Title = TEXT("An outpost by a field");
	Page.Glyph = TEXT("ore");
	Page.Subtitle = FString::Printf(TEXT("%d cr from the company's treasury now; its materials bought in its system as they are there"), static_cast<int32>(FSpaceWorld::OutpostPrice));
	Page.Heading(TEXT("field"), TEXT("system"), TEXT(""));
	for (const FSpaceField& Each : Sim.Fields())
	{
		if (Each.Star == Sim.HomeStar())
		{
			continue;
		}
		const int32 Field = Each.Place;
		FSpaceMenuRow& Mine = Page.Add(FString::Printf(TEXT("A mine by %s"), *Sim.PlaceName(Field)), Sim.Stars()[Each.Star].Name, TEXT("ore, lumenite, ice"));
		Mine.Glyph = TEXT("ore");
		Mine.Act = [this, Field]() { const FString Why = Sim.FoundOutpost(Field, ESpaceTownKind::Mining, Economy, Factions); Announce(Why.IsEmpty() ? FString(TEXT("THE OUTPOST IS BEGUN")) : Why.ToUpper()); };
		FSpaceMenuRow& Gas = Page.Add(FString::Printf(TEXT("A gas station by %s"), *Sim.PlaceName(Field)), Sim.Stars()[Each.Star].Name, TEXT("fuel cells"));
		Gas.Glyph = TEXT("tank");
		Gas.Act = [this, Field]() { const FString Why = Sim.FoundOutpost(Field, ESpaceTownKind::GasWorks, Economy, Factions); Announce(Why.IsEmpty() ? FString(TEXT("THE OUTPOST IS BEGUN")) : Why.ToUpper()); };
	}
}

void ASpaceGameMode::FreighterPage(FSpaceMenuPage& Page, const int32 FleetId)
{
	const FSpaceFleet* Each = Sim.Fleet(FleetId);
	if (!Each || !Each->bPlayers)
	{
		Page.Title = TEXT("Gone");
		return;
	}
	Page.Title = Each->Captain;
	Page.Glyph = TEXT("crate");
	Page.Subtitle = FString::Printf(TEXT("%d ships from %s  ·  %s  ·  %d cr sent home"), Each->Ships, *Sim.PlaceName(Each->Home), *FleetDoing(*Each), Each->Earned);
	Page.Heading(TEXT("where they may trade"), TEXT("orders"), TEXT("held by"));
	static const TCHAR* Orders[] = {TEXT("as they please"), TEXT("keep to it"), TEXT("never go there")};
	for (const int32 Place : Sim.FreighterReach(FleetId))
	{
		const int32 Order = Sim.FreighterOrder(FleetId, Place);
		FSpaceMenuRow& Row = Page.Add(Sim.PlaceName(Place), Orders[Order], FSpaceFactions::Info(Factions.Owner(Place)).Short);
		Row.Glyph = TEXT("market");
		Row.Colour = Order == 1 ? Green : Order == 2 ? Red : Glass;
		Row.Hint = TEXT("Enter, left and right: as they please, keep to it (with any kept to, they trade only between those and home), or never go there");
		Row.Act = [this, FleetId, Place]() { Sim.SetFreighterOrder(FleetId, Place, (Sim.FreighterOrder(FleetId, Place) + 1) % 3); };
		Row.ActRight = Row.Act;
		Row.ActLeft = [this, FleetId, Place]() { Sim.SetFreighterOrder(FleetId, Place, (Sim.FreighterOrder(FleetId, Place) + 2) % 3); };
	}
	Page.Heading(TEXT("the ships"), TEXT(""), TEXT(""));
	FSpaceMenuRow& Sell = Page.Add(TEXT("Sell them"), TEXT("half what they cost, and their purse"), TEXT(""));
	Sell.Glyph = TEXT("credits");
	Sell.Act = [this, FleetId]()
	{
		const int32 Got = Sim.SellFreighters(FleetId);
		Economy.Pay(Got);
		Announce(FString::Printf(TEXT("FREIGHTERS SOLD: +%d cr"), Got));
		MenuStack.Back();
	};
}

void ASpaceGameMode::HostPage(FSpaceMenuPage& Page)
{
	const FSpaceFleet* Host = Sim.PlayerHost();
	Page.Title = Host ? Host->Name : FString(TEXT("No host"));
	Page.Glyph = TEXT("ship");
	if (!Host)
	{
		return;
	}
	Page.Subtitle = FString::Printf(TEXT("%d ships, strength %.0f  ·  %s"), Host->Ships, Host->Strength, *FleetDoing(*Host));
	Page.Heading(TEXT("send them against"), TEXT("held by"), TEXT("garrison"));
	for (const FSpaceSettlement& Town : Sim.Settlements())
	{
		const ESpaceFaction Owner = Factions.Owner(Town.Place);
		if (Owner >= ESpaceFaction::Count || !Factions.AtWar(Owner, Host->Faction) || Sim.IsPirate(Owner))
		{
			continue;
		}
		FSpaceMenuRow& Row = Page.Add(FString::Printf(TEXT("%s%s"), *Sim.PlaceName(Town.Place), Town.Star == Sim.HomeStar() ? TEXT("") : *FString::Printf(TEXT("  (%s)"), *Sim.Stars()[Town.Star].Name)),
			FSpaceFactions::Info(Owner).Short, FString::Printf(TEXT("%.0f"), Town.Garrison));
		Row.Glyph = TEXT("shield");
		Row.Colour = Host->Goal == Town.Place ? Green : Glass;
		Row.Hint = FString::Printf(TEXT("%d jumps; a siege of eight hours or more before it can be stormed"), Sim.Jumps(Sim.StarOf(Host->At >= 0 ? Host->At : Host->Home), Town.Star));
		const int32 Place = Town.Place;
		Row.Act = [this, Place]() { const FString Why = Sim.SendPlayerHost(Place, Factions); Announce(Why.IsEmpty() ? FString::Printf(TEXT("YOUR HOST MARCHES ON %s"), *Sim.PlaceName(Place).ToUpper()) : Why.ToUpper()); };
	}
	Page.Heading(TEXT("orders"), TEXT(""), TEXT(""));
	FSpaceMenuRow& Home = Page.Add(TEXT("Stand them down"), TEXT("home, and the ships laid up"), TEXT(""));
	Home.Glyph = TEXT("check");
	Home.Act = [this]() { const FString Why = Sim.StandDownPlayerHost(); Announce(Why.IsEmpty() ? FString(TEXT("YOUR HOST IS GOING HOME")) : Why.ToUpper()); };
}
