// The player's company: chartered as a power of its own (a corporation, its treasury its funds), it owns works at
// other powers' places (built with their leave, paid a share of what they make there, the place's owners taking their
// cut), and outposts of its own by the fields of the galaxy, which pay it their taxes. Works and outposts are built as
// their materials come in, drawn from the stock of the place they are built at (or bought where an outpost's are), so
// the world's haulers carry them there like anything else. What they make goes into the place's warehouses and is
// sold like anything else: the company is paid for it, less what its inputs cost.

#include "SpaceWorld.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "SpaceEconomy.h"
#include "SpaceFactions.h"

namespace SpaceCompany
{
	constexpr int32 CoGoods = static_cast<int32>(ESpaceGood::Count);
	inline int32 CoIx(const ESpaceGood Which) { return static_cast<int32>(Which); }

	/** The materials a works of each kind takes to build (tonnes of alloys, machine parts, electronics), and its size once built. */
	struct FBuildPlan
	{
		double Alloys;
		double Machinery;
		double Electronics;
		double Level;
	};
	FBuildPlan PlanFor(const ESpaceWorks Works)
	{
		switch (Works)
		{
		case ESpaceWorks::Wells:
		case ESpaceWorks::Farm:
		case ESpaceWorks::IceCutter: return {10.0, 8.0, 2.0, 3.0};
		case ESpaceWorks::OreDig:
		case ESpaceWorks::LumeniteDig: return {14.0, 12.0, 2.0, 3.0};
		case ESpaceWorks::Smelter:
		case ESpaceWorks::GasPlant:
		case ESpaceWorks::Electrolysis: return {24.0, 14.0, 4.0, 3.0};
		case ESpaceWorks::Fab:
		case ESpaceWorks::Clinic: return {14.0, 10.0, 10.0, 0.8};
		case ESpaceWorks::Workshop: return {16.0, 8.0, 4.0, 2.0};
		case ESpaceWorks::Atelier: return {16.0, 8.0, 4.0, 1.0};
		case ESpaceWorks::Foundry:
		case ESpaceWorks::DriveWorks:
		case ESpaceWorks::Armoury: return {30.0, 18.0, 10.0, 0.6};
		default: return {14.0, 10.0, 4.0, 2.0};
		}
	}
}

int32 FSpaceWorld::WorksPrice(const ESpaceWorks Works)
{
	// The labour only: the materials are bought as they go in.
	const SpaceCompany::FBuildPlan Plan = SpaceCompany::PlanFor(Works);
	return FMath::RoundToInt32((Plan.Alloys + Plan.Machinery + Plan.Electronics) * 50.0 / 500.0) * 500 + 2000;
}

bool FSpaceWorld::WorksInputsThere(const int32 Place, const ESpaceWorks Works, FSpaceEconomy& Economy)
{
	const FSpaceWorksInfo& Info = WorksInfo(Works);
	const double Level = SpaceCompany::PlanFor(Works).Level;
	// (Warehouses already full of what it makes: the works stand idle, there being nobody to sell to.)
	const FSpaceStock* Out = StockOf(Economy, Place, Info.Out);
	if (!Out || Out->Stock > Out->Target * 2.5)
	{
		return false;
	}
	// (Nor where the works of the kind already there run at less than half their pace: they are starved of something.)
	if (const FSpaceSettlement* Town = Settlement(Place))
	{
		double Capacity = 0.0;
		for (int32 Kind = 0; Kind < static_cast<int32>(ESpaceWorks::Count); ++Kind)
		{
			Capacity += WorksInfo(static_cast<ESpaceWorks>(Kind)).Out == Info.Out ? Town->Works[Kind] : 0.0;
		}
		if (Capacity > 0.5 && Town->LastMade[static_cast<int32>(Info.Out)] < Capacity * 0.45)
		{
			return false;
		}
	}
	for (int32 Input = 0; Input < 3; ++Input)
	{
		if (Info.In[Input] < ESpaceGood::Count && Info.PerTonne[Input] > 0.0)
		{
			const FSpaceStock* Here = StockOf(Economy, Place, Info.In[Input]);
			if (!Here || Here->Stock < Level * Info.PerTonne[Input] * 24.0)
			{
				return false;
			}
		}
	}
	return true;
}

double FSpaceWorld::WorksMargin(const int32 Place, const ESpaceWorks Works, FSpaceEconomy& Economy)
{
	const FSpaceWorksInfo& Info = WorksInfo(Works);
	if (!StockOf(Economy, Place, Info.Out))
	{
		return 0.0;
	}
	double Margin = PriceOf(Economy, Place, Info.Out);
	for (int32 Input = 0; Input < 3; ++Input)
	{
		if (Info.In[Input] < ESpaceGood::Count && Info.PerTonne[Input] > 0.0)
		{
			Margin -= Info.PerTonne[Input] * PriceOf(Economy, Place, Info.In[Input]);
		}
	}
	return Margin;
}

FString FSpaceWorld::Charter(const FString& Name, FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	if (PlayerCorp < ESpaceFaction::Count)
	{
		return TEXT("you have a company already");
	}
	ESpaceFaction Slot = ESpaceFaction::None;
	for (int32 Index = static_cast<int32>(ESpaceFaction::FirstGenerated); Index < static_cast<int32>(ESpaceFaction::Count); ++Index)
	{
		if (!FSpaceFactions::Exists(static_cast<ESpaceFaction>(Index)))
		{
			Slot = static_cast<ESpaceFaction>(Index);
			break;
		}
	}
	if (Slot >= ESpaceFaction::Count)
	{
		return TEXT("the Commonwealth's registry has no room for another company");
	}
	if (!Economy.Spend(CharterPrice))
	{
		return FString::Printf(TEXT("a charter costs %d cr"), CharterPrice);
	}
	PlayerCorp = Slot;
	CorpName = Name.IsEmpty() ? FString(TEXT("Your Company")) : Name;
	FSpaceFactions::Register(Slot, CorpName, CorpName.Left(14), TEXT("Your own company: its works, its outposts, its money."), CorpColour, TEXT("hex"), TEXT("Chief Executive"));
	FSpaceRealm& Mine = RealmOf(Slot);
	Mine = FSpaceRealm();
	Mine.Faction = Slot;
	Mine.Kind = ESpacePolity::Corporation;
	Mine.Treasury = 0;
	Factions.Adjust(Slot, 100.0, TEXT("your own company"));
	Tell(FString::Printf(TEXT("%s has been chartered."), *CorpName), Clock, -1, Factions);
	return FString();
}

FString FSpaceWorld::CompanyDeposit(const int32 Credits, FSpaceEconomy& Economy)
{
	if (PlayerCorp >= ESpaceFaction::Count)
	{
		return TEXT("you have no company");
	}
	if (Credits <= 0 || !Economy.Spend(Credits))
	{
		return TEXT("you have not that much");
	}
	RealmOf(PlayerCorp).Treasury += Credits;
	return FString();
}

FString FSpaceWorld::CompanyWithdraw(const int32 Credits, FSpaceEconomy& Economy)
{
	if (PlayerCorp >= ESpaceFaction::Count)
	{
		return TEXT("you have no company");
	}
	FSpaceRealm& Mine = RealmOf(PlayerCorp);
	if (Credits <= 0 || Mine.Treasury < Credits)
	{
		return TEXT("the company has not that much");
	}
	Mine.Treasury -= Credits;
	Economy.Pay(Credits);
	return FString();
}

FString FSpaceWorld::MayBuildAt(const int32 Place, const FSpaceFactions& Factions) const
{
	const FSpaceSettlement* Town = Settlement(Place);
	if (!Town)
	{
		return TEXT("there is nowhere there to build");
	}
	const ESpaceFaction Owner = Factions.Owner(Place);
	if (Owner == PlayerCorp || IsPlayers(Place))
	{
		return FString();
	}
	if (Owner >= ESpaceFaction::Count || IsPirate(Owner))
	{
		return TEXT("nobody there to give leave, or nobody you would trust");
	}
	if (PlayerCorp < ESpaceFaction::Count && Factions.AtWar(Owner, PlayerCorp))
	{
		return FString::Printf(TEXT("the %s are at war with your company"), FSpaceFactions::Info(Owner).Short);
	}
	if (Factions.Standing(Owner) < 10)
	{
		return FString::Printf(TEXT("the %s do not know you well enough to let you build there"), FSpaceFactions::Info(Owner).Short);
	}
	if (UnderSiege(Place))
	{
		return TEXT("it is under siege");
	}
	return FString();
}

FString FSpaceWorld::BuildWorks(const int32 Place, const ESpaceWorks Works, FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	if (PlayerCorp >= ESpaceFaction::Count)
	{
		return TEXT("charter a company first");
	}
	const FString Why = MayBuildAt(Place, Factions);
	if (!Why.IsEmpty())
	{
		return Why;
	}
	const int32 Price = WorksPrice(Works);
	FSpaceRealm& Mine = RealmOf(PlayerCorp);
	if (Mine.Treasury < Price)
	{
		return FString::Printf(TEXT("the company needs %d cr in hand for the labour"), Price);
	}
	Mine.Treasury -= Price;
	// (The place's owners take a tenth, for their leave.)
	const ESpaceFaction Owner = Factions.Owner(Place);
	if (Owner != PlayerCorp)
	{
		RealmOf(Owner).Treasury += Price / 10;
	}
	const SpaceCompany::FBuildPlan Plan = SpaceCompany::PlanFor(Works);
	FSpaceProject Project;
	Project.Id = NextProject++;
	Project.Kind = FSpaceProject::EKind::Works;
	Project.Owner = PlayerCorp;
	Project.Place = Place;
	Project.Works = Works;
	Project.Level = Plan.Level;
	Project.Name = FString::Printf(TEXT("%s at %s"), WorksInfo(Works).Name, *NameOf(Place));
	Project.Need[SpaceCompany::CoIx(ESpaceGood::Alloys)] = Plan.Alloys;
	Project.Need[SpaceCompany::CoIx(ESpaceGood::Machinery)] = Plan.Machinery;
	Project.Need[SpaceCompany::CoIx(ESpaceGood::Electronics)] = Plan.Electronics;
	Project.Hours = 24.0;
	Project.Started = Clock;
	Building.Add(Project);
	Tell(FString::Printf(TEXT("%s is building %s."), *CorpName, *Project.Name.ToLower()), Clock, Place, Factions);
	return FString();
}

FString FSpaceWorld::FoundOutpost(const int32 FieldPlace, const ESpaceTownKind Kind, FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	if (PlayerCorp >= ESpaceFaction::Count)
	{
		return TEXT("charter a company first");
	}
	const FSpaceField* Rocks = Field(FieldPlace);
	if (!Rocks)
	{
		return TEXT("there is no field there");
	}
	if (Rocks->Star == Home)
	{
		return TEXT("Helion's own fields are spoken for");
	}
	if (Building.ContainsByPredicate([FieldPlace](const FSpaceProject& Each) { return Each.Field == FieldPlace; }))
	{
		return TEXT("you are building there already");
	}
	// Its materials are bought at the biggest place in the system that will deal with the company.
	int32 Market = -1;
	for (const FSpaceSettlement& Town : Towns)
	{
		if (Town.Star == Rocks->Star && MayBuildAt(Town.Place, Factions).IsEmpty() && (Market < 0 || Town.Population > Settlement(Market)->Population))
		{
			Market = Town.Place;
		}
	}
	if (Market < 0)
	{
		return TEXT("nobody in that system will sell you what it takes");
	}
	FSpaceRealm& Mine = RealmOf(PlayerCorp);
	if (Mine.Treasury < OutpostPrice)
	{
		return FString::Printf(TEXT("the company needs %d cr in hand: crews, their passage, the first year's stores"), OutpostPrice);
	}
	Mine.Treasury -= OutpostPrice;
	FSpaceProject Project;
	Project.Id = NextProject++;
	Project.Kind = FSpaceProject::EKind::Outpost;
	Project.Owner = PlayerCorp;
	Project.Place = Market;
	Project.Field = FieldPlace;
	Project.Town = Kind == ESpaceTownKind::GasWorks ? ESpaceTownKind::GasWorks : ESpaceTownKind::Mining;
	Project.Name = FString::Printf(TEXT("%s %s"), *CorpName.Left(12).ToUpper(), Project.Town == ESpaceTownKind::GasWorks ? TEXT("GAS STATION") : TEXT("MINE"));
	Project.Need[SpaceCompany::CoIx(ESpaceGood::Alloys)] = 60.0;
	Project.Need[SpaceCompany::CoIx(ESpaceGood::Machinery)] = 40.0;
	Project.Need[SpaceCompany::CoIx(ESpaceGood::Electronics)] = 15.0;
	Project.Need[SpaceCompany::CoIx(ESpaceGood::Produce)] = 20.0;
	Project.Need[SpaceCompany::CoIx(ESpaceGood::Water)] = 20.0;
	Project.Hours = 60.0;
	Project.Started = Clock;
	Building.Add(Project);
	Tell(FString::Printf(TEXT("%s is putting an outpost down by %s, from %s."), *CorpName, *NameOf(FieldPlace), *NameOf(Market)), Clock, Market, Factions);
	return FString();
}

void FSpaceWorld::TickProjects(const double Hours, FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	using namespace SpaceCompany;
	for (int32 Index = Building.Num() - 1; Index >= 0; --Index)
	{
		FSpaceProject& Each = Building[Index];
		if (!Settlement(Each.Place) || UnderSiege(Each.Place) || Realm(Each.Owner).Treasury <= 0)
		{
			continue; // (a company with no money in hand builds nothing)
		}
		// Its materials are bought where it is built, and failing that from places a jump away that will sell to the
		// company (carried in at a quarter over the price); at most half of what any other place holds.
		TArray<int32> Sources;
		Sources.Add(Each.Place);
		for (const int32 Other : Nearby(Each.Place, 1))
		{
			const ESpaceFaction Seller = Factions.Owner(Other);
			if (Other != Each.Place && Seller < ESpaceFaction::Count && !IsPirate(Seller) && !Factions.AtWar(Seller, Each.Owner))
			{
				Sources.Add(Other);
			}
		}
		const auto Spare = [&](const int32 Source, const int32 Good)
		{
			const FSpaceStock* Here = StockOf(Economy, Source, static_cast<ESpaceGood>(Good));
			return Here ? Here->Stock * (Source == Each.Place ? 1.0 : 0.5) : 0.0;
		};
		double Step = FMath::Min(Hours, Each.Hours);
		for (int32 Good = 0; Good < CoGoods; ++Good)
		{
			if (Each.Need[Good] > 0.0)
			{
				double Have = 0.0;
				for (const int32 Source : Sources)
				{
					Have += Spare(Source, Good);
				}
				Step = FMath::Min(Step, Have / (Each.Need[Good] / FMath::Max(Each.Hours, 0.01)));
			}
		}
		if (Step <= 0.0)
		{
			continue;
		}
		for (int32 Good = 0; Good < CoGoods; ++Good)
		{
			if (Each.Need[Good] <= 0.0)
			{
				continue;
			}
			double Left = Each.Need[Good] / FMath::Max(Each.Hours, 0.01) * Step;
			Each.Need[Good] = FMath::Max(Each.Need[Good] - Left, 0.0);
			for (const int32 Source : Sources)
			{
				FSpaceStock* Here = StockOf(Economy, Source, static_cast<ESpaceGood>(Good));
				const double Take = FMath::Min(Left, Spare(Source, Good));
				if (!Here || Take <= 0.0)
				{
					continue;
				}
				Here->Stock -= Take;
				Left -= Take;
				const int32 Paid = FMath::RoundToInt32(Take * PriceOf(Economy, Source, static_cast<ESpaceGood>(Good)));
				RealmOf(Each.Owner).Treasury -= FMath::RoundToInt32(Paid * (Source == Each.Place ? 1.0 : 1.25));
				RealmOf(Factions.Owner(Source)).Treasury += Paid;
				if (Left <= 1.0e-6)
				{
					break;
				}
			}
		}
		Each.Hours -= Step;
		if (Each.Hours > 0.01)
		{
			continue;
		}
		if (Each.Kind == FSpaceProject::EKind::Works)
		{
			FSpaceSettlement* Town = TownAt(Each.Place);
			Town->Works[static_cast<int32>(Each.Works)] += Each.Level;
			FSpaceHolding* Held = Owned.FindByPredicate([&Each](const FSpaceHolding& H) { return H.Place == Each.Place && H.Works == Each.Works && H.Owner == Each.Owner; });
			if (!Held)
			{
				FSpaceHolding Holding;
				Holding.Id = NextHolding++;
				Holding.Owner = Each.Owner;
				Holding.Place = Each.Place;
				Holding.Works = Each.Works;
				Held = &Owned.Add_GetRef(Holding);
			}
			Held->Level += Each.Level;
			Tell(FString::Printf(TEXT("%s's %s is working."), *CorpName, *Each.Name.ToLower()), Clock, Each.Place, Factions);
		}
		else if (const FSpaceField* Rocks = Field(Each.Field))
		{
			FFounded Made;
			Made.Star = Rocks->Star;
			Made.Kind = Each.Town;
			Made.Name = Each.Name;
			Made.Owner = Each.Owner;
			FSpaceSettlement& Town = AddTown(Made.Star, Made.Kind, Made.Name, Made.Owner, Factions);
			// (A first outpost is a few hundred people and a fraction of a mining colony's works.)
			Town.Population = Made.Population;
			for (double& Level : Town.Works)
			{
				Level *= Made.Scale;
			}
			Town.Garrison = Town.GarrisonMax = 2.0;
			Town.Native = Made.Owner;
			Economy.AddMarket(Town.Place, Made.Name, Town.Goods);
			Town.bOwnStock = false;
			Town.Unrest = 10.0;
			Made.Place = Town.Place;
			Founded.Add(Made);
			// Its works are the company's: what they make is sold there and the company paid for it.
			for (int32 Kind = 0; Kind < static_cast<int32>(ESpaceWorks::Count); ++Kind)
			{
				if (Town.Works[Kind] > 0.0)
				{
					FSpaceHolding Holding;
					Holding.Id = NextHolding++;
					Holding.Owner = Made.Owner;
					Holding.Place = Town.Place;
					Holding.Works = static_cast<ESpaceWorks>(Kind);
					Holding.Level = Town.Works[Kind];
					Owned.Add(Holding);
				}
			}
			RealmOf(Made.Owner).Capital = RealmOf(Made.Owner).Capital < 0 ? Town.Place : RealmOf(Made.Owner).Capital;
			Tell(FString::Printf(TEXT("%s is open: %s's own, by %s."), *Made.Name, *CorpName, *NameOf(Each.Field)), Clock, Town.Place, Factions);
		}
		Building.RemoveAt(Index);
	}
}

void FSpaceWorld::PayHoldings(FSpaceEconomy& Economy, FSpaceFactions& Factions)
{
	CorpYesterday = 0;
	for (FSpaceHolding& Each : Owned)
	{
		const FSpaceSettlement* Town = Settlement(Each.Place);
		if (!Town)
		{
			continue;
		}
		const FSpaceWorksInfo& Info = WorksInfo(Each.Works);
		// Its share of what the place made of that good the last hours, at what it sells for there, less its inputs.
		double OfGood = 0.0;
		for (int32 Kind = 0; Kind < static_cast<int32>(ESpaceWorks::Count); ++Kind)
		{
			OfGood += WorksInfo(static_cast<ESpaceWorks>(Kind)).Out == Info.Out ? Town->Works[Kind] : 0.0;
		}
		const double Tonnes = Town->LastMade[static_cast<int32>(Info.Out)] * 24.0 * Each.Level / FMath::Max(OfGood, 0.01);
		double Margin = PriceOf(Economy, Each.Place, Info.Out);
		for (int32 Input = 0; Input < 3; ++Input)
		{
			if (Info.In[Input] < ESpaceGood::Count && Info.PerTonne[Input] > 0.0)
			{
				Margin -= Info.PerTonne[Input] * PriceOf(Economy, Each.Place, Info.In[Input]);
			}
		}
		const int32 Made = FMath::Max(FMath::RoundToInt32(Tonnes * Margin), 0);
		// The place's owners take their cut (more if they think little of the company, or are its enemies).
		const ESpaceFaction Host = Factions.Owner(Each.Place);
		const double Cut = Host == Each.Owner ? 0.0 : Factions.AtWar(Host, Each.Owner) ? 0.6 : 0.15;
		const int32 Theirs = FMath::RoundToInt32(Made * Cut);
		RealmOf(Host).Treasury += Theirs;
		RealmOf(Each.Owner).Treasury += Made - Theirs;
		Each.Yesterday = Made - Theirs;
		Each.Earned += Made - Theirs;
		CorpYesterday += Each.Owner == PlayerCorp ? Made - Theirs : 0;
	}
}

void FSpaceWorld::Rivals(FSpaceFactions& Factions)
{
	// The corporations resent a company that sets up works like theirs in the systems where they have theirs: the
	// more of it, the more; resentful enough, they have its works wrecked (a fire, a "fault in the wiring").
	if (PlayerCorp >= ESpaceFaction::Count)
	{
		return;
	}
	for (int32 Index = 0; Index < static_cast<int32>(ESpaceFaction::Count); ++Index)
	{
		const ESpaceFaction Rival = static_cast<ESpaceFaction>(Index);
		if (Rival == PlayerCorp || Realm(Rival).Kind != ESpacePolity::Corporation || !FSpaceFactions::Exists(Rival))
		{
			continue;
		}
		double Overlap = 0.0;
		for (const FSpaceHolding& Each : Owned)
		{
			const FSpaceSettlement* Where = Settlement(Each.Place);
			if (Each.Owner != PlayerCorp || !Where)
			{
				continue;
			}
			for (const FSpaceSettlement& Theirs : Towns)
			{
				if (Theirs.Star == Where->Star && Factions.Owner(Theirs.Place) == Rival && Theirs.Works[static_cast<int32>(Each.Works)] > 0.0)
				{
					Overlap += Each.Level;
					break;
				}
			}
		}
		if (Overlap <= 0.0)
		{
			continue;
		}
		Factions.Sour(Rival, PlayerCorp, -0.6 * Overlap);
		if (Factions.Between(Rival, PlayerCorp) < -40 && Chance() < 0.06)
		{
			TArray<FSpaceHolding*> Targets;
			for (FSpaceHolding& Each : Owned)
			{
				if (Each.Owner == PlayerCorp)
				{
					Targets.Add(&Each);
				}
			}
			if (Targets.Num() > 0)
			{
				FSpaceHolding& Hit = *Targets[Roll() % Targets.Num()];
				const double Lost = Hit.Level * 0.25;
				Hit.Level -= Lost;
				if (FSpaceSettlement* Town = TownAt(Hit.Place))
				{
					Town->Works[static_cast<int32>(Hit.Works)] = FMath::Max(Town->Works[static_cast<int32>(Hit.Works)] - Lost, 0.0);
				}
				Tell(FString::Printf(TEXT("A fire at %s's %s at %s: a quarter of them lost. Some say %s's people were seen there."), *CorpName,
					*FString(WorksInfo(Hit.Works).Name).ToLower(), *NameOf(Hit.Place), FSpaceFactions::Info(Rival).Short), Clock, Hit.Place, Factions);
			}
		}
	}
}

TSharedRef<FJsonObject> FSpaceWorld::SaveCompany() const
{
	const TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
	Out->SetNumberField(TEXT("corp"), static_cast<int32>(PlayerCorp));
	Out->SetStringField(TEXT("name"), CorpName);
	Out->SetNumberField(TEXT("next_holding"), NextHolding);
	Out->SetNumberField(TEXT("next_project"), NextProject);
	TArray<TSharedPtr<FJsonValue>> HeldList;
	for (const FSpaceHolding& Each : Owned)
	{
		const TSharedRef<FJsonObject> Item = MakeShared<FJsonObject>();
		Item->SetNumberField(TEXT("id"), Each.Id);
		Item->SetNumberField(TEXT("owner"), static_cast<int32>(Each.Owner));
		Item->SetNumberField(TEXT("place"), Each.Place);
		Item->SetNumberField(TEXT("works"), static_cast<int32>(Each.Works));
		Item->SetNumberField(TEXT("level"), Each.Level);
		Item->SetNumberField(TEXT("yesterday"), Each.Yesterday);
		Item->SetNumberField(TEXT("earned"), Each.Earned);
		HeldList.Add(MakeShared<FJsonValueObject>(Item));
	}
	Out->SetArrayField(TEXT("holdings"), HeldList);
	TArray<TSharedPtr<FJsonValue>> ProjectList;
	for (const FSpaceProject& Each : Building)
	{
		const TSharedRef<FJsonObject> Item = MakeShared<FJsonObject>();
		Item->SetNumberField(TEXT("id"), Each.Id);
		Item->SetNumberField(TEXT("kind"), static_cast<int32>(Each.Kind));
		Item->SetNumberField(TEXT("owner"), static_cast<int32>(Each.Owner));
		Item->SetNumberField(TEXT("place"), Each.Place);
		Item->SetNumberField(TEXT("field"), Each.Field);
		Item->SetNumberField(TEXT("works"), static_cast<int32>(Each.Works));
		Item->SetNumberField(TEXT("town"), static_cast<int32>(Each.Town));
		Item->SetNumberField(TEXT("level"), Each.Level);
		Item->SetStringField(TEXT("name"), Each.Name);
		TArray<TSharedPtr<FJsonValue>> Need;
		for (const double Tonnes : Each.Need)
		{
			Need.Add(MakeShared<FJsonValueNumber>(Tonnes));
		}
		Item->SetArrayField(TEXT("need"), Need);
		Item->SetNumberField(TEXT("hours"), Each.Hours);
		Item->SetNumberField(TEXT("started"), Each.Started);
		ProjectList.Add(MakeShared<FJsonValueObject>(Item));
	}
	Out->SetArrayField(TEXT("projects"), ProjectList);
	TArray<TSharedPtr<FJsonValue>> FoundedList;
	for (const FFounded& Each : Founded)
	{
		const TSharedRef<FJsonObject> Item = MakeShared<FJsonObject>();
		Item->SetNumberField(TEXT("place"), Each.Place);
		Item->SetNumberField(TEXT("star"), Each.Star);
		Item->SetNumberField(TEXT("kind"), static_cast<int32>(Each.Kind));
		Item->SetStringField(TEXT("name"), Each.Name);
		Item->SetNumberField(TEXT("owner"), static_cast<int32>(Each.Owner));
		FoundedList.Add(MakeShared<FJsonValueObject>(Item));
	}
	Out->SetArrayField(TEXT("founded"), FoundedList);
	return Out;
}

void FSpaceWorld::LoadCompany(const TSharedPtr<FJsonObject>& From, FSpaceFactions* Factions)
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
	PlayerCorp = static_cast<ESpaceFaction>(static_cast<int32>(Number(From, TEXT("corp"), 255)));
	From->TryGetStringField(TEXT("name"), CorpName);
	NextHolding = static_cast<int32>(Number(From, TEXT("next_holding"), 1));
	NextProject = static_cast<int32>(Number(From, TEXT("next_project"), 1));
	if (PlayerCorp < ESpaceFaction::Count)
	{
		FSpaceFactions::Register(PlayerCorp, CorpName, CorpName.Left(14), TEXT("Your own company: its works, its outposts, its money."), CorpColour, TEXT("hex"), TEXT("Chief Executive"));
		RealmOf(PlayerCorp).Faction = PlayerCorp;
		RealmOf(PlayerCorp).Kind = ESpacePolity::Corporation;
	}
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	// The outposts it founded are put back first, where they were (the places of the world are read after this).
	Founded.Reset();
	if (From->TryGetArrayField(TEXT("founded"), List) && Factions)
	{
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			const TSharedPtr<FJsonObject> Item = Value->AsObject();
			if (!Item.IsValid())
			{
				continue;
			}
			FFounded Made;
			Made.Place = static_cast<int32>(Number(Item, TEXT("place"), -1));
			Made.Star = static_cast<int32>(Number(Item, TEXT("star"), -1));
			Made.Kind = static_cast<ESpaceTownKind>(static_cast<int32>(Number(Item, TEXT("kind"))));
			Item->TryGetStringField(TEXT("name"), Made.Name);
			Made.Owner = static_cast<ESpaceFaction>(static_cast<int32>(Number(Item, TEXT("owner"), 255)));
			if (!Settlement(Made.Place) && Galaxy.IsValidIndex(Made.Star))
			{
				const int32 Was = NextPlace;
				NextPlace = Made.Place;
				FSpaceSettlement& Town = AddTown(Made.Star, Made.Kind, Made.Name, Made.Owner, *Factions);
				NextPlace = FMath::Max(Was, Made.Place + 1);
				// (Its market is made again by whoever keeps the books: see FoundedMarkets.)
				Town.bOwnStock = false;
			}
			Founded.Add(Made);
		}
	}
	Owned.Reset();
	if (From->TryGetArrayField(TEXT("holdings"), List))
	{
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			const TSharedPtr<FJsonObject> Item = Value->AsObject();
			if (!Item.IsValid())
			{
				continue;
			}
			FSpaceHolding Each;
			Each.Id = static_cast<int32>(Number(Item, TEXT("id")));
			Each.Owner = static_cast<ESpaceFaction>(static_cast<int32>(Number(Item, TEXT("owner"), 255)));
			Each.Place = static_cast<int32>(Number(Item, TEXT("place"), -1));
			Each.Works = static_cast<ESpaceWorks>(static_cast<int32>(Number(Item, TEXT("works"))));
			Each.Level = Number(Item, TEXT("level"));
			Each.Yesterday = static_cast<int32>(Number(Item, TEXT("yesterday")));
			Each.Earned = static_cast<int32>(Number(Item, TEXT("earned")));
			Owned.Add(Each);
		}
	}
	Building.Reset();
	if (From->TryGetArrayField(TEXT("projects"), List))
	{
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			const TSharedPtr<FJsonObject> Item = Value->AsObject();
			if (!Item.IsValid())
			{
				continue;
			}
			FSpaceProject Each;
			Each.Id = static_cast<int32>(Number(Item, TEXT("id")));
			Each.Kind = static_cast<FSpaceProject::EKind>(static_cast<int32>(Number(Item, TEXT("kind"))));
			Each.Owner = static_cast<ESpaceFaction>(static_cast<int32>(Number(Item, TEXT("owner"), 255)));
			Each.Place = static_cast<int32>(Number(Item, TEXT("place"), -1));
			Each.Field = static_cast<int32>(Number(Item, TEXT("field"), -1));
			Each.Works = static_cast<ESpaceWorks>(static_cast<int32>(Number(Item, TEXT("works"))));
			Each.Town = static_cast<ESpaceTownKind>(static_cast<int32>(Number(Item, TEXT("town"))));
			Each.Level = Number(Item, TEXT("level"));
			Item->TryGetStringField(TEXT("name"), Each.Name);
			const TArray<TSharedPtr<FJsonValue>>* Need = nullptr;
			if (Item->TryGetArrayField(TEXT("need"), Need))
			{
				for (int32 Good = 0; Good < Need->Num() && Good < SpaceCompany::CoGoods; ++Good)
				{
					Each.Need[Good] = (*Need)[Good]->AsNumber();
				}
			}
			Each.Hours = Number(Item, TEXT("hours"));
			Each.Started = Number(Item, TEXT("started"));
			Building.Add(Each);
		}
	}
}

TArray<int32> FSpaceWorld::FoundedMarkets(FSpaceEconomy& Economy) const
{
	// The outposts the company founded have markets made again after a kept game is read (the books are read before
	// the world, and know nothing of places the world hadn't made yet).
	TArray<int32> Made;
	for (const FFounded& Each : Founded)
	{
		const FSpaceSettlement* Town = Settlement(Each.Place);
		if (Town && !Economy.MarketAt(Each.Place))
		{
			Economy.AddMarket(Each.Place, Each.Name, Town->Goods);
			Made.Add(Each.Place);
		}
	}
	return Made;
}
