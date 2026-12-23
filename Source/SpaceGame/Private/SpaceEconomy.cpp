#include "SpaceEconomy.h"

#include "Dom/JsonObject.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"

namespace
{
	constexpr int32 GoodCount = static_cast<int32>(ESpaceGood::Count);
	constexpr double HourSeconds = FSpaceEconomy::DaySeconds / 24.0;
	// How long unseen trade takes to bring a stock most of the way back to where it rests.
	constexpr double SettleSeconds = 900.0;
	constexpr int32 BoardSize = 5;

	const FSpaceGoodInfo Goods[GoodCount] = {
		{TEXT("Produce"), 60.0}, {TEXT("Water ice"), 30.0}, {TEXT("Medicine"), 420.0}, {TEXT("Machine parts"), 260.0}, {TEXT("Electronics"), 520.0},
		{TEXT("Fuel cells"), 180.0}, {TEXT("Ferrite ore"), 90.0}, {TEXT("Lumenite"), 780.0}, {TEXT("Alloys"), 310.0}, {TEXT("Luxuries"), 900.0},
		{TEXT("Hull plating"), 640.0}, {TEXT("Drive assemblies"), 1500.0}, {TEXT("Ordnance"), 1100.0}};

	// What each kind of place holds when settled, and what it makes (+) or uses (-) in an hour:
	// {target, flow} for every good, in the order of ESpaceGood. A target of 0: not traded there.
	struct FPlan
	{
		double Target;
		double Flow;
	};
	const FPlan StationPlan[GoodCount] = {{50, -6}, {40, -4}, {20, 1.5}, {30, 2}, {24, 2}, {30, -2}, {40, -3}, {8, -0.6}, {24, -1.5}, {12, 0.8}};
	const FPlan OutpostPlan[GoodCount] = {{60, 9}, {30, 1}, {8, -0.8}, {12, -1.2}, {6, -0.6}, {14, -1.4}, {0, 0}, {0, 0}, {6, -0.5}, {4, -0.4}};
	// The capital eats and drinks what the country sends it, burns fuel and metal, and makes the fine goods.
	const FPlan CityPlan[GoodCount] = {{90, -11}, {60, -6}, {30, 3}, {40, 3.5}, {36, 3}, {44, -3.5}, {24, -1.5}, {12, -1}, {34, -3}, {22, 1.8}};
	// The base on the moon digs ice and ore and little else: everything it eats and wears out comes up from the planet.
	const FPlan BasePlan[GoodCount] = {{16, -2.2}, {36, 3.5}, {8, -0.9}, {10, -1.1}, {8, -0.7}, {26, 1.6}, {30, 2.2}, {10, 0.5}, {14, 0.6}, {6, -0.6}};
	// The claim on Cinder cuts lumenite and some ore, and wants everything else: water above all, food, medicine, parts.
	const FPlan ClaimPlan[GoodCount] = {{10, -1.6}, {12, -2.4}, {8, -1.0}, {10, -1.2}, {6, -0.6}, {14, -1.2}, {26, 1.8}, {34, 3.2}, {8, -0.4}, {4, -0.5}};
	const FPlan AnchoragePlan[GoodCount] = {{24, -3}, {60, 6}, {10, -1}, {16, -1.5}, {10, -0.8}, {50, 5}, {50, 2}, {6, -0.3}, {40, 4}, {6, -0.6}};

	// Where a stock comes to rest: makers sit on a surplus, users run short. That is the whole
	// of why one place's price differs from another's.
	double Rest(const FSpaceStock& Stock)
	{
		return Stock.Target * (Stock.Flow > 0.0 ? 1.6 : Stock.Flow < 0.0 ? 0.55 : 1.0);
	}

	const TCHAR* Given[] = {TEXT("Ada"), TEXT("Bao"), TEXT("Cyrus"), TEXT("Dalia"), TEXT("Emeka"), TEXT("Freya"), TEXT("Goran"), TEXT("Hana"), TEXT("Idris"), TEXT("Jun"),
		TEXT("Katya"), TEXT("Luc"), TEXT("Mirza"), TEXT("Nell"), TEXT("Oskar"), TEXT("Priya")};
	const TCHAR* Family[] = {TEXT("Ashby"), TEXT("Brandt"), TEXT("Calloway"), TEXT("Drost"), TEXT("Eze"), TEXT("Farrow"), TEXT("Grieve"), TEXT("Holm"), TEXT("Imre"),
		TEXT("Jansen"), TEXT("Kowal"), TEXT("Lindqvist"), TEXT("Mbeki"), TEXT("Nakata"), TEXT("Orsini"), TEXT("Pell")};
	const TCHAR* Models[] = {TEXT("dock_master"), TEXT("mechanic"), TEXT("trader"), TEXT("bartender"), TEXT("traveller")};
}

const FSpaceGoodInfo& FSpaceEconomy::Good(const ESpaceGood Which)
{
	return Goods[static_cast<int32>(Which)];
}

const TCHAR* FSpaceEconomy::RoleName(const FSpaceCrew::ERole Role)
{
	static const TCHAR* Names[] = {TEXT("Gunner"), TEXT("Engineer"), TEXT("Navigator"), TEXT("Quartermaster"), TEXT("Security"), TEXT("Pilot")};
	return Names[static_cast<int32>(Role)];
}

const TCHAR* FSpaceEconomy::RoleWhat(const FSpaceCrew::ERole Role)
{
	static const TCHAR* What[] = {TEXT("works a turret: fires on hostile ships by themself"), TEXT("shields and drive recover faster; mends the hull in flight"),
		TEXT("plots tighter jumps: less fuel, quicker spool"), TEXT("drives harder bargains at every market"),
		TEXT("armed: guards the ship and repels boarders"), TEXT("flies a fighter from the ship's deck, or stands a watch at the helm")};
	return What[static_cast<int32>(Role)];
}

uint32 FSpaceEconomy::Roll()
{
	Dice ^= Dice << 13;
	Dice ^= Dice >> 17;
	Dice ^= Dice << 5;
	return Dice;
}

void FSpaceEconomy::Tell(const FString& Words)
{
	News = News.IsEmpty() ? Words : News + TEXT("  ·  ") + Words;
}

FString FSpaceEconomy::TakeNews()
{
	FString Out = MoveTemp(News);
	News.Reset();
	return Out;
}

void FSpaceEconomy::Build(const int32 StationPlace, const int32 OutpostPlace, const int32 AnchoragePlace, const uint32 Seed, const int32 CityPlace, const int32 BasePlace, const int32 ClaimPlace)
{
	Dice = Seed * 2654435761u + 1u;
	Markets.Reset();
	const auto Add = [this](const int32 Place, const TCHAR* Name, const FPlan* Plan)
	{
		if (Place < 0)
		{
			return;
		}
		FSpaceMarket Market;
		Market.Place = Place;
		Market.Name = Name;
		for (int32 Index = 0; Index < GoodCount; ++Index)
		{
			Market.Goods[Index].Target = Plan[Index].Target;
			Market.Goods[Index].Flow = Plan[Index].Flow;
			// Starting a little off rest, so no two games open on quite the same prices.
			Market.Goods[Index].Stock = Rest(Market.Goods[Index]) * (0.85 + 0.3 * (Roll() % 1000) / 1000.0);
		}
		Markets.Add(Market);
	};
	Add(StationPlace, TEXT("HIGHPORT"), StationPlan);
	Add(OutpostPlace, TEXT("FALLOW"), OutpostPlan);
	Add(AnchoragePlace, TEXT("ANCHORAGE"), AnchoragePlan);
	Add(CityPlace, TEXT("MERIDIAN"), CityPlan);
	Add(BasePlace, TEXT("TYCHO DEEP"), BasePlan);
	Add(ClaimPlace, TEXT("THE KILN"), ClaimPlan);
	for (const FSpaceMarket& Market : Markets)
	{
		FillBoard(Market.Place);
		FillBar(Market.Place);
	}
}

void FSpaceEconomy::AddMarket(const int32 Place, const FString& Name, const FSpaceStock (&Stocks)[static_cast<int32>(ESpaceGood::Count)])
{
	if (MarketAt(Place))
	{
		return;
	}
	FSpaceMarket Made;
	Made.Place = Place;
	Made.Name = Name;
	for (int32 Index = 0; Index < GoodCount; ++Index)
	{
		Made.Goods[Index] = Stocks[Index];
	}
	Markets.Add(Made);
	FillBoard(Place);
	FillBar(Place);
}

FSpaceMarket* FSpaceEconomy::Market(const int32 Place)
{
	return Markets.FindByPredicate([Place](const FSpaceMarket& Each) { return Each.Place == Place; });
}

const FSpaceMarket* FSpaceEconomy::MarketAt(const int32 Place) const
{
	return Markets.FindByPredicate([Place](const FSpaceMarket& Each) { return Each.Place == Place; });
}

FSpaceStock* FSpaceEconomy::StockAt(const int32 Place, const ESpaceGood Which)
{
	FSpaceMarket* Here = Market(Place);
	return Here && Here->Goods[static_cast<int32>(Which)].Target > 0.0 ? &Here->Goods[static_cast<int32>(Which)] : nullptr;
}

double FSpaceEconomy::PriceOf(const int32 Place, const ESpaceGood Which) const
{
	const FSpaceMarket* Here = MarketAt(Place);
	return Here && Trades(Place, Which) ? PriceAt(Here->Goods[static_cast<int32>(Which)], Which) : 0.0;
}

bool FSpaceEconomy::Trades(const int32 Place, const ESpaceGood Which) const
{
	const FSpaceMarket* Here = MarketAt(Place);
	return Here && Here->Goods[static_cast<int32>(Which)].Target > 0.0;
}

double FSpaceEconomy::PriceAt(const FSpaceStock& Stock, const ESpaceGood Which) const
{
	const double Scarce = Stock.Target / FMath::Max(Stock.Stock, Stock.Target * 0.05);
	return Good(Which).BasePrice * FMath::Clamp(FMath::Pow(Scarce, 0.55), 0.2, 3.0);
}

FVector2D FSpaceEconomy::Rates(const int32 Place) const
{
	// The house takes its cut both ways; a quartermaster gets some of it back, and so does a pilot who knows the trade.
	const double Cut = FMath::Max(0.05 - 0.012 * Skill(FSpaceCrew::ERole::Quartermaster) - 0.0033 * TradingLevel, 0.0);
	FVector2D Rate(1.0 + Cut, 1.0 - Cut);
	if (const FVector2D* Deal = Terms.Find(Place))
	{
		// Friends give up part of the house's cut, not of the goods' worth; those who dislike the pilot charge in full.
		constexpr double Favour = 0.25;
		Rate.X *= Deal->X < 1.0 ? FMath::Lerp(1.0, Deal->X, Favour) : Deal->X;
		Rate.Y *= Deal->Y > 1.0 ? FMath::Lerp(1.0, Deal->Y, Favour) : Deal->Y;
	}
	// No place buys back dearer than it sells: the same tonne over the same counter must not make money.
	if (Rate.Y > Rate.X * 0.985)
	{
		const double Middle = (Rate.X + Rate.Y) * 0.5;
		Rate = FVector2D(Middle * 1.0075, Middle * 0.9925);
	}
	return Rate;
}

int32 FSpaceEconomy::BuyPrice(const int32 Place, const ESpaceGood Which) const
{
	const FSpaceMarket* Here = MarketAt(Place);
	return Here && Trades(Place, Which) ? FMath::CeilToInt32(PriceAt(Here->Goods[static_cast<int32>(Which)], Which) * Rates(Place).X) : 0;
}

int32 FSpaceEconomy::SellPrice(const int32 Place, const ESpaceGood Which) const
{
	const FSpaceMarket* Here = MarketAt(Place);
	if (!Here || !Trades(Place, Which))
	{
		return 0;
	}
	// (Priced as the store stands with this tonne in it: or the last tonne of a short good could be bought and sold back at a gain.)
	FSpaceStock With = Here->Goods[static_cast<int32>(Which)];
	With.Stock += 1.0;
	return FMath::FloorToInt32(PriceAt(With, Which) * Rates(Place).Y);
}

int32 FSpaceEconomy::Buy(const int32 Place, const ESpaceGood Which, const int32 Tonnes)
{
	FSpaceMarket* Here = Market(Place);
	if (!Here || !Trades(Place, Which))
	{
		return 0;
	}
	FSpaceStock& Stock = Here->Goods[static_cast<int32>(Which)];
	int32 Done = 0;
	// A tonne at a time: every tonne taken makes the next dearer.
	while (Done < Tonnes && Stock.Stock >= 1.0 && HoldRoom() > 0 && Money >= BuyPrice(Place, Which))
	{
		TradedTotal += BuyPrice(Place, Which);
		Money -= BuyPrice(Place, Which);
		Stock.Stock -= 1.0;
		Cargo.Add(SpaceItems::OfGood(static_cast<int32>(Which)), 1);
		++Done;
	}
	return Done;
}

int32 FSpaceEconomy::Sell(const int32 Place, const ESpaceGood Which, const int32 Tonnes)
{
	FSpaceMarket* Here = Market(Place);
	if (!Here || !Trades(Place, Which))
	{
		return 0;
	}
	FSpaceStock& Stock = Here->Goods[static_cast<int32>(Which)];
	int32 Done = 0;
	while (Done < Tonnes && Held(Which) > 0)
	{
		TradedTotal += SellPrice(Place, Which);
		Money += SellPrice(Place, Which);
		Stock.Stock += 1.0;
		Cargo.Remove(SpaceItems::OfGood(static_cast<int32>(Which)), 1);
		++Done;
	}
	return Done;
}

bool FSpaceEconomy::Spend(const int32 Amount)
{
	if (Amount > Money)
	{
		return false;
	}
	Money -= Amount;
	return true;
}

int32 FSpaceEconomy::HeldForJobs() const
{
	int32 Sum = 0;
	for (const FSpaceJob& Each : Jobs)
	{
		if (Each.State == FSpaceJob::EState::Taken && Each.Kind == FSpaceJob::EKind::Haul)
		{
			Sum += Each.Tonnes;
		}
	}
	return Sum;
}

int32 FSpaceEconomy::HoldUsed() const
{
	// (Whatever is stowed, by weight: a spare engine takes room like anything else.)
	return HeldForJobs() + FMath::CeilToInt32(Cargo.MassKg() / 1000.0 - 1.0e-6);
}

int32 FSpaceEconomy::Load(const ESpaceGood Which, const int32 Tonnes)
{
	const int32 Fits = FMath::Clamp(Tonnes, 0, HoldRoom());
	Cargo.CapacityKg = FMath::Max(HoldKg - HeldForJobs() * 1000.0, 0.0);
	return Cargo.Add(SpaceItems::OfGood(static_cast<int32>(Which)), Fits);
}

void FSpaceEconomy::LoseHold()
{
	Cargo.Clear();
	for (FSpaceJob& Each : Jobs)
	{
		if (Each.State == FSpaceJob::EState::Taken && Each.Kind == FSpaceJob::EKind::Haul)
		{
			Each.State = FSpaceJob::EState::Failed;
		}
	}
}

void FSpaceEconomy::SetHoldKg(const double Kg)
{
	HoldKg = Kg;
	// What is carried for jobs takes its room out of what is left for the rest.
	Cargo.CapacityKg = FMath::Max(HoldKg - HeldForJobs() * 1000.0, 0.0);
	Cargo.Title = TEXT("Ship's hold");
}

TArray<FSpaceJobResult> FSpaceEconomy::TakeResults()
{
	TArray<FSpaceJobResult> Out = MoveTemp(Results);
	Results.Reset();
	return Out;
}

// --- time -------------------------------------------------------------------------------------

void FSpaceEconomy::Tick(const double DeltaSeconds)
{
	Clock += DeltaSeconds;
	StockClock += DeltaSeconds;
	if (StockClock >= 5.0 && bWorldRuns)
	{
		StockClock = 0.0;
	}
	if (StockClock >= 5.0)
	{
		// Making and using, and the pull of unseen trade back toward where each stock rests.
		const double Pull = 1.0 - FMath::Exp(-StockClock / SettleSeconds);
		for (FSpaceMarket& Each : Markets)
		{
			for (FSpaceStock& Stock : Each.Goods)
			{
				if (Stock.Target > 0.0)
				{
					Stock.Stock = FMath::Max(Stock.Stock + Stock.Flow * StockClock / HourSeconds * 0.25, 0.0);
					Stock.Stock += (Rest(Stock) - Stock.Stock) * Pull;
				}
			}
		}
		StockClock = 0.0;
	}
	// Jobs run out of time, taken or not.
	for (FSpaceJob& Each : Jobs)
	{
		if (Each.State == FSpaceJob::EState::Taken && Clock > Each.Deadline)
		{
			Each.State = FSpaceJob::EState::Failed;
			Results.Add({Each.Giver, Each.Reward, false, Each.Kind, Each.To, Each.WorldKey, Each.Tonnes});
			const int32 Fine = Each.Kind == FSpaceJob::EKind::Haul ? Each.Reward / 4 : 0;
			Money = FMath::Max(Money - Fine, 0);
			Tell(Fine > 0 ? FString::Printf(TEXT("JOB FAILED: %s (the cargo is forfeit, %d cr fine)"), *Each.Title, Fine) : FString::Printf(TEXT("JOB LAPSED: %s"), *Each.Title));
		}
	}
	Jobs.RemoveAll([this](const FSpaceJob& Each)
	{
		return (Each.State == FSpaceJob::EState::Offered && Clock > Each.Deadline - 240.0) || ((Each.State == FSpaceJob::EState::Done || Each.State == FSpaceJob::EState::Failed) && Clock > Each.Deadline + 600.0);
	});
	BoardClock += DeltaSeconds;
	if (BoardClock >= 90.0)
	{
		BoardClock = 0.0;
		for (const FSpaceMarket& Each : Markets)
		{
			FillBoard(Each.Place);
		}
	}
	// Wages, at the turn of each day.
	if (Day() > PaidDay)
	{
		PaidDay = Day();
		int32 Bill = 0;
		for (const FSpaceCrew& Each : Hired)
		{
			Bill += FMath::RoundToInt32(Each.Wage * (1.0 - 0.03 * LeadershipLevel));
		}
		// Their keep: food and water from the hold, a share each a day; how they fare tells on how they feel.
		bool bFed = true;
		if (!Hired.IsEmpty())
		{
			const ESpaceGood Keep[2] = {ESpaceGood::Produce, ESpaceGood::Water};
			for (int32 Index = 0; Index < 2; ++Index)
			{
				// (A day's ration is had if what is aboard, less what has been eaten of the tonne opened, covers it.)
				const double Ration = Hired.Num() * CrewStoresPerDay / 100.0;
				const int32 Type = SpaceItems::OfGood(static_cast<int32>(Keep[Index]));
				if (Cargo.Count(Type) - StoresOwed[Index] < Ration - 1.0e-6)
				{
					bFed = false;
					continue;
				}
				StoresOwed[Index] += Ration;
				const int32 Whole = FMath::FloorToInt32(StoresOwed[Index]);
				if (Whole > 0)
				{
					StoresOwed[Index] -= Whole;
					Cargo.Remove(Type, Whole);
				}
			}
			const double Content = 62.0 + 3.0 * LeadershipLevel;
			TArray<FString> Gone;
			for (int32 Index = Hired.Num() - 1; Index >= 0; --Index)
			{
				FSpaceCrew& Each = Hired[Index];
				Each.Morale = bFed ? FMath::Min(Each.Morale + 3.0 + 0.5 * LeadershipLevel, FMath::Max(Each.Morale, Content)) : Each.Morale - 10.0;
				Each.Morale = FMath::Clamp(Each.Morale, 0.0, 100.0);
				if (Each.Morale < 12.0)
				{
					Gone.Add(Each.Name);
					Each.Place = Markets.IsEmpty() ? -1 : Markets[0].Place;
					Bar.Add(Each);
					Hired.RemoveAt(Index);
				}
			}
			if (!bFed)
			{
				Tell(TEXT("THE CREW WENT WITHOUT: CARRY PRODUCE AND WATER FOR THEM"));
			}
			if (Gone.Num() > 0)
			{
				Tell(FString::Printf(TEXT("%s %s had enough of the ship and left"), *FString::Join(Gone, TEXT(", ")), Gone.Num() == 1 ? TEXT("has") : TEXT("have")));
			}
		}
		if (Bill > 0)
		{
			if (Spend(Bill))
			{
				Tell(FString::Printf(TEXT("WAGES PAID: %d cr"), Bill));
			}
			else
			{
				// Nobody works for nothing.
				Tell(TEXT("WAGES UNPAID: THE CREW HAVE LEFT THE SHIP"));
				for (FSpaceCrew& Each : Hired)
				{
					Each.Place = Markets.IsEmpty() ? -1 : Markets[0].Place;
					Bar.Add(Each);
				}
				Hired.Reset();
			}
		}
	}
}

// --- jobs -------------------------------------------------------------------------------------

void FSpaceEconomy::FillBoard(const int32 Place)
{
	const FSpaceMarket* Here = MarketAt(Place);
	if (!Here || Markets.Num() < 1)
	{
		return;
	}
	int32 Offered = 0;
	for (const FSpaceJob& Each : Jobs)
	{
		Offered += Each.From == Place && Each.State == FSpaceJob::EState::Offered ? 1 : 0;
	}
	while (Offered < BoardSize)
	{
		FSpaceJob Job;
		Job.Id = NextId++;
		Job.From = Place;
		// Somewhere else to send things, if there is anywhere else (and, across the galaxy, no more than a lane away).
		TArray<int32> Near;
		for (int32 Index = 0; Index < Markets.Num(); ++Index)
		{
			if (Markets[Index].Place != Place && (!JumpsBetween || JumpsBetween(Place, Markets[Index].Place) <= 1))
			{
				Near.Add(Index);
			}
		}
		const FSpaceMarket& There = Near.IsEmpty() ? *Here : Markets[Near[Roll() % Near.Num()]];
		// (A run that leaves the home planet's own space is a long one, and pays like it; one down a lane to another star, longer.)
		const int32 Lanes = JumpsBetween ? JumpsBetween(Place, There.Place) : 0;
		const auto IsOuterWorld = [](const FString& PortName)
		{
			return PortName == TEXT("ANCHORAGE") || PortName == TEXT("MOS KARRAN") || PortName == TEXT("FROSTHOLD")
				|| PortName == TEXT("HIGHSPIRE") || PortName == TEXT("TIDEWATCH");
		};
		const bool bFar = IsOuterWorld(Here->Name) || IsOuterWorld(There.Name) || Lanes > 0;
		const uint32 Kind = Roll() % 10;
		if (Kind < 4 && There.Place != Place)
		{
			// A haul: by choice, of something made here that is wanted there.
			Job.Kind = FSpaceJob::EKind::Haul;
			Job.To = There.Place;
			Job.Good = static_cast<ESpaceGood>(Roll() % GoodCount);
			for (int32 Try = 0; Try < GoodCount; ++Try)
			{
				const int32 Index = (static_cast<int32>(Job.Good) + Try) % GoodCount;
				if (Here->Goods[Index].Flow > 0.0 && There.Goods[Index].Flow < 0.0)
				{
					Job.Good = static_cast<ESpaceGood>(Index);
					break;
				}
			}
			Job.Tonnes = 4 + Roll() % 9;
			Job.Reward = 150 + Job.Tonnes * (bFar ? 150 : 48) * (1 + Lanes);
			Job.Deadline = Clock + (bFar ? 2400.0 : 1300.0) * (1 + Lanes);
			Job.Title = FString::Printf(TEXT("Haul %d t of %s to %s"), Job.Tonnes, Good(Job.Good).Name, *There.Name);
			Job.Text = FString::Printf(TEXT("Loaded here, signed for there. The cargo stays the shipper's: lose it or run late and there is a fine."));
		}
		else if (Kind < 6 && There.Place != Place)
		{
			Job.Kind = FSpaceJob::EKind::Courier;
			Job.To = There.Place;
			Job.Reward = (bFar ? 950 + Roll() % 300 : 260 + Roll() % 120) * (1 + Lanes);
			Job.Deadline = Clock + (bFar ? 1800.0 : 900.0) * (1 + Lanes);
			Job.Title = FString::Printf(TEXT("Courier: sealed packet for %s"), *There.Name);
			Job.Text = TEXT("Takes no room in the hold. Wanted there quickly.");
		}
		else if (Kind < 8)
		{
			// The place is short of something it uses: bring it, from wherever it can be had.
			Job.Kind = FSpaceJob::EKind::Supply;
			Job.To = Place;
			Job.Good = static_cast<ESpaceGood>(Roll() % GoodCount);
			for (int32 Try = 0; Try < GoodCount; ++Try)
			{
				const int32 Index = (static_cast<int32>(Job.Good) + Try) % GoodCount;
				if (Here->Goods[Index].Flow < 0.0)
				{
					Job.Good = static_cast<ESpaceGood>(Index);
					break;
				}
			}
			const bool bOre = Job.Good == ESpaceGood::Ferrite || Job.Good == ESpaceGood::Lumenite;
			Job.Tonnes = Job.Good == ESpaceGood::Lumenite ? 2 + Roll() % 3 : 4 + Roll() % 7;
			Job.Reward = FMath::RoundToInt32(Job.Tonnes * Good(Job.Good).BasePrice * 1.9) + 200;
			Job.Deadline = Clock + 2700.0;
			Job.Title = FString::Printf(TEXT("%s: %d t of %s wanted"), bOre ? TEXT("Mining contract") : TEXT("Supply"), Job.Tonnes, Good(Job.Good).Name);
			Job.Text = bOre ? TEXT("Cut it from the rocks yourself or buy it where it is cheap: delivered here, it pays well over the market.")
				: TEXT("Buy it where it is cheap and bring it here: it pays well over the market.");
		}
		else
		{
			Job.Kind = FSpaceJob::EKind::Bounty;
			Job.Targets = 1 + Roll() % 3;
			Job.Reward = 1400 * Job.Targets + Roll() % 400;
			Job.Deadline = Clock + 3000.0;
			const int32 Haunt = Haunts.IsEmpty() ? -1 : static_cast<int32>(Roll() % Haunts.Num());
			Job.To = Haunt < 0 ? -1 : Haunts[Haunt];
			Job.Title = FString::Printf(TEXT("Bounty: %d raider%s at %s"), Job.Targets, Job.Targets > 1 ? TEXT("s") : TEXT(""), Haunt < 0 ? TEXT("large") : *HauntNames[Haunt]);
			Job.Text = TEXT("They have been taking ships on the lanes. Paid in full when the last of them is destroyed.");
		}
		const int32* Whose = Owners.Find(Place);
		Job.Giver = Whose ? *Whose : -1;
		Jobs.Add(Job);
		++Offered;
	}
}

TArray<const FSpaceJob*> FSpaceEconomy::Board(const int32 Place) const
{
	TArray<const FSpaceJob*> Out;
	for (const FSpaceJob& Each : Jobs)
	{
		if (Each.From == Place && Each.State == FSpaceJob::EState::Offered)
		{
			Out.Add(&Each);
		}
	}
	return Out;
}

TArray<const FSpaceJob*> FSpaceEconomy::Taken() const
{
	TArray<const FSpaceJob*> Out;
	for (const FSpaceJob& Each : Jobs)
	{
		if (Each.State == FSpaceJob::EState::Taken)
		{
			Out.Add(&Each);
		}
	}
	return Out;
}

FSpaceJob* FSpaceEconomy::FindJob(const int32 Id)
{
	return Jobs.FindByPredicate([Id](const FSpaceJob& Each) { return Each.Id == Id; });
}

const FSpaceJob* FSpaceEconomy::Job(const int32 Id) const
{
	return Jobs.FindByPredicate([Id](const FSpaceJob& Each) { return Each.Id == Id; });
}

FString FSpaceEconomy::CannotTake(const int32 Id) const
{
	const FSpaceJob* Wanted = Job(Id);
	if (!Wanted || Wanted->State != FSpaceJob::EState::Offered)
	{
		return TEXT("no longer on offer");
	}
	if (Taken().Num() >= MaxJobs)
	{
		return TEXT("three jobs in hand already");
	}
	if (Wanted->Kind == FSpaceJob::EKind::Haul && Wanted->Tonnes > HoldRoom())
	{
		return FString::Printf(TEXT("needs %d t of room, the hold has %d"), Wanted->Tonnes, HoldRoom());
	}
	return FString();
}

bool FSpaceEconomy::Take(const int32 Id)
{
	if (!CannotTake(Id).IsEmpty())
	{
		return false;
	}
	FindJob(Id)->State = FSpaceJob::EState::Taken;
	return true;
}

FString FSpaceEconomy::Arrive(const int32 Place)
{
	FString Said;
	for (FSpaceJob& Each : Jobs)
	{
		if (Each.State != FSpaceJob::EState::Taken || Each.To != Place)
		{
			continue;
		}
		if (Each.Kind == FSpaceJob::EKind::Supply)
		{
			if (Held(Each.Good) < Each.Tonnes)
			{
				continue; // not enough aboard yet
			}
			Cargo.Remove(SpaceItems::OfGood(static_cast<int32>(Each.Good)), Each.Tonnes);
		}
		else if (Each.Kind == FSpaceJob::EKind::Bounty || Each.Kind == FSpaceJob::EKind::Escort)
		{
			continue;
		}
		Each.State = FSpaceJob::EState::Done;
		Money += Each.Reward;
		Results.Add({Each.Giver, Each.Reward, true, Each.Kind, Each.To, Each.WorldKey, Each.Tonnes});
		Said += FString::Printf(TEXT("%sJOB DONE: %s  +%d cr"), Said.IsEmpty() ? TEXT("") : TEXT("  ·  "), *Each.Title, Each.Reward);
	}
	return Said;
}

FString FSpaceEconomy::Settle(const int32 JobId, const bool bDone)
{
	FSpaceJob* Each = FindJob(JobId);
	if (!Each || Each->State != FSpaceJob::EState::Taken)
	{
		return FString();
	}
	Each->State = bDone ? FSpaceJob::EState::Done : FSpaceJob::EState::Failed;
	if (bDone)
	{
		Money += Each->Reward;
	}
	Results.Add({Each->Giver, Each->Reward, bDone, Each->Kind, Each->From, Each->WorldKey, Each->Tonnes});
	return bDone ? FString::Printf(TEXT("JOB DONE: %s  +%d cr"), *Each->Title, Each->Reward) : FString::Printf(TEXT("JOB FAILED: %s"), *Each->Title);
}

void FSpaceEconomy::Post(const FSpaceJob& Job)
{
	if (Job.WorldKey != 0 && Posted(Job.WorldKey))
	{
		return;
	}
	FSpaceJob Made = Job;
	Made.Id = NextId++;
	Made.State = FSpaceJob::EState::Offered;
	Jobs.Add(Made);
}

void FSpaceEconomy::Withdraw(const int32 WorldKey)
{
	Jobs.RemoveAll([WorldKey](const FSpaceJob& Each) { return Each.WorldKey == WorldKey && Each.State == FSpaceJob::EState::Offered; });
}

void FSpaceEconomy::WithdrawUnless(const int32 Low, const int32 High, const TSet<int32>& Keep)
{
	Jobs.RemoveAll([&](const FSpaceJob& Each)
	{
		return Each.State == FSpaceJob::EState::Offered && Each.WorldKey >= Low && Each.WorldKey <= High && !Keep.Contains(Each.WorldKey);
	});
}

bool FSpaceEconomy::Posted(const int32 WorldKey) const
{
	return Jobs.ContainsByPredicate([WorldKey](const FSpaceJob& Each)
	{
		return Each.WorldKey == WorldKey && (Each.State == FSpaceJob::EState::Offered || Each.State == FSpaceJob::EState::Taken);
	});
}

FString FSpaceEconomy::Destroyed(const int32 JobId)
{
	FSpaceJob* Bounty = FindJob(JobId);
	if (!Bounty || Bounty->State != FSpaceJob::EState::Taken || Bounty->Kind != FSpaceJob::EKind::Bounty)
	{
		return FString();
	}
	if (--Bounty->Targets > 0)
	{
		return FString::Printf(TEXT("RAIDER DESTROYED: %d TO GO"), Bounty->Targets);
	}
	Bounty->State = FSpaceJob::EState::Done;
	Money += Bounty->Reward;
	Results.Add({Bounty->Giver, Bounty->Reward, true, Bounty->Kind, Bounty->To, Bounty->WorldKey, Bounty->Tonnes});
	return FString::Printf(TEXT("BOUNTY PAID: +%d cr"), Bounty->Reward);
}

TArray<const FSpaceJob*> FSpaceEconomy::BountiesAt(const int32 Place) const
{
	TArray<const FSpaceJob*> Out;
	for (const FSpaceJob& Each : Jobs)
	{
		if (Each.State == FSpaceJob::EState::Taken && Each.Kind == FSpaceJob::EKind::Bounty && (Each.To == Place || Place < 0))
		{
			Out.Add(&Each);
		}
	}
	return Out;
}

// --- crew -------------------------------------------------------------------------------------

void FSpaceEconomy::FillBar(const int32 Place)
{
	for (int32 Index = 0; Index < 3; ++Index)
	{
		FSpaceCrew Person;
		Person.Name = FString::Printf(TEXT("%s %s"), Given[Roll() % UE_ARRAY_COUNT(Given)], Family[Roll() % UE_ARRAY_COUNT(Family)]);
		// Between them the bars of the system offer every trade.
		Person.Role = static_cast<FSpaceCrew::ERole>((Bar.Num() + Hired.Num()) % static_cast<int32>(FSpaceCrew::ERole::Count));
		Person.Skill = 1 + Roll() % 3;
		Person.Fee = 250 + 350 * Person.Skill;
		Person.Wage = 110 * Person.Skill;
		Person.Place = Place;
		Person.Model = Models[Roll() % UE_ARRAY_COUNT(Models)];
		Person.Conscience = ConscienceOf(Person.Name);
		Bar.Add(Person);
	}
}

TArray<const FSpaceCrew*> FSpaceEconomy::ForHire(const int32 Place) const
{
	TArray<const FSpaceCrew*> Out;
	for (const FSpaceCrew& Each : Bar)
	{
		if (Each.Place == Place)
		{
			Out.Add(&Each);
		}
	}
	return Out;
}

bool FSpaceEconomy::Hire(const int32 Place, const FString& Name)
{
	const int32 Index = Bar.IndexOfByPredicate([&](const FSpaceCrew& Each) { return Each.Place == Place && Each.Name == Name; });
	if (Index == INDEX_NONE || Hired.Num() >= Berths || !Spend(Bar[Index].Fee))
	{
		return false;
	}
	Hired.Add(Bar[Index]);
	Bar.RemoveAt(Index);
	return true;
}

void FSpaceEconomy::Dismiss(const FString& Name)
{
	const int32 Index = Hired.IndexOfByPredicate([&](const FSpaceCrew& Each) { return Each.Name == Name; });
	if (Index != INDEX_NONE)
	{
		FSpaceCrew Gone = Hired[Index];
		Hired.RemoveAt(Index);
		Gone.Place = Markets.IsEmpty() ? -1 : Markets[Roll() % Markets.Num()].Place;
		Bar.Add(Gone);
	}
}

int32 FSpaceEconomy::Skill(const FSpaceCrew::ERole Role) const
{
	// (A sour hand works a step worse.)
	int32 Best = 0;
	for (const FSpaceCrew& Each : Hired)
	{
		Best = Each.Role == Role ? FMath::Max(Best, Each.Skill - (Each.Morale < 30.0 ? 1 : 0)) : Best;
	}
	return Best;
}

void FSpaceEconomy::CrewMorale(const double By)
{
	for (FSpaceCrew& Each : Hired)
	{
		Each.Morale = FMath::Clamp(Each.Morale + By, 0.0, 100.0);
	}
}

FString FSpaceEconomy::CrewConscience(const double Upright, const double Hard, const double All)
{
	FString Most;
	double Worst = -1.0;
	for (FSpaceCrew& Each : Hired)
	{
		const double By = All + (Each.Conscience > 0 ? Upright * Each.Conscience : Each.Conscience < 0 ? Hard * -Each.Conscience : 0.0);
		Each.Morale = FMath::Clamp(Each.Morale + By, 0.0, 100.0);
		if (By < Worst)
		{
			Worst = By;
			Most = Each.Name;
		}
	}
	return Most;
}

const TCHAR* FSpaceEconomy::ConscienceName(const int32 Conscience)
{
	return Conscience >= 2 ? TEXT("upright") : Conscience == 1 ? TEXT("straight") : Conscience == 0 ? TEXT("easy-going") : Conscience == -1 ? TEXT("not too particular")
		: TEXT("a hard case");
}

double FSpaceEconomy::StoresDays() const
{
	if (Hired.IsEmpty())
	{
		return 1.0e6;
	}
	const double PerDay = Hired.Num() * CrewStoresPerDay / 100.0;
	return FMath::Min(Held(ESpaceGood::Produce), Held(ESpaceGood::Water)) / PerDay;
}

// --- keeping -----------------------------------------------------------------------------------

FString FSpaceEconomy::Save() const
{
	const TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
	Root->SetNumberField(TEXT("clock"), Clock);
	Root->SetNumberField(TEXT("credits"), Money);
	Root->SetNumberField(TEXT("paid_day"), PaidDay);
	Root->SetNumberField(TEXT("next_id"), NextId);
	TArray<TSharedPtr<FJsonValue>> MarketsOut, JobsOut, CrewOut;
	for (const FSpaceMarket& Each : Markets)
	{
		const TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
		Out->SetNumberField(TEXT("place"), Each.Place);
		TArray<TSharedPtr<FJsonValue>> Stocks;
		for (const FSpaceStock& Stock : Each.Goods)
		{
			Stocks.Add(MakeShared<FJsonValueNumber>(Stock.Stock));
		}
		Out->SetArrayField(TEXT("stock"), Stocks);
		MarketsOut.Add(MakeShared<FJsonValueObject>(Out));
	}
	for (const FSpaceJob& Each : Jobs)
	{
		const TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
		Out->SetNumberField(TEXT("id"), Each.Id);
		Out->SetNumberField(TEXT("kind"), static_cast<int32>(Each.Kind));
		Out->SetNumberField(TEXT("state"), static_cast<int32>(Each.State));
		Out->SetNumberField(TEXT("from"), Each.From);
		Out->SetNumberField(TEXT("to"), Each.To);
		Out->SetNumberField(TEXT("good"), static_cast<int32>(Each.Good));
		Out->SetNumberField(TEXT("tonnes"), Each.Tonnes);
		Out->SetNumberField(TEXT("reward"), Each.Reward);
		Out->SetNumberField(TEXT("deadline"), Each.Deadline);
		Out->SetNumberField(TEXT("targets"), Each.Targets);
		Out->SetNumberField(TEXT("giver"), Each.Giver);
		Out->SetNumberField(TEXT("fleet"), Each.Fleet);
		Out->SetNumberField(TEXT("world_key"), Each.WorldKey);
		Out->SetStringField(TEXT("title"), Each.Title);
		Out->SetStringField(TEXT("text"), Each.Text);
		JobsOut.Add(MakeShared<FJsonValueObject>(Out));
	}
	const auto Person = [](const FSpaceCrew& Each, const bool bHired)
	{
		const TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
		Out->SetStringField(TEXT("name"), Each.Name);
		Out->SetNumberField(TEXT("role"), static_cast<int32>(Each.Role));
		Out->SetNumberField(TEXT("skill"), Each.Skill);
		Out->SetNumberField(TEXT("fee"), Each.Fee);
		Out->SetNumberField(TEXT("wage"), Each.Wage);
		Out->SetNumberField(TEXT("morale"), Each.Morale);
		Out->SetNumberField(TEXT("experience"), Each.Experience);
		Out->SetNumberField(TEXT("conscience"), Each.Conscience);
		Out->SetNumberField(TEXT("place"), Each.Place);
		Out->SetStringField(TEXT("model"), Each.Model);
		Out->SetBoolField(TEXT("hired"), bHired);
		return MakeShared<FJsonValueObject>(Out);
	};
	for (const FSpaceCrew& Each : Hired)
	{
		CrewOut.Add(Person(Each, true));
	}
	for (const FSpaceCrew& Each : Bar)
	{
		CrewOut.Add(Person(Each, false));
	}
	Root->SetObjectField(TEXT("cargo"), Cargo.Save());
	Root->SetArrayField(TEXT("markets"), MarketsOut);
	Root->SetArrayField(TEXT("jobs"), JobsOut);
	Root->SetArrayField(TEXT("crew"), CrewOut);
	FString Text;
	FJsonSerializer::Serialize(Root, TJsonWriterFactory<>::Create(&Text));
	return Text;
}

void FSpaceEconomy::LoadStocks(const TSharedPtr<FJsonObject>& Root, const int32 Only)
{
	const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
	if (!Root.IsValid() || !Root->TryGetArrayField(TEXT("markets"), Values))
	{
		return;
	}
	for (const TSharedPtr<FJsonValue>& Value : *Values)
	{
		const TSharedPtr<FJsonObject> In = Value->AsObject();
		const TArray<TSharedPtr<FJsonValue>>* Stocks = nullptr;
		const int32 Place = static_cast<int32>(In->GetNumberField(TEXT("place")));
		FSpaceMarket* Here = Only < 0 || Place == Only ? Market(Place) : nullptr;
		if (Here && In->TryGetArrayField(TEXT("stock"), Stocks))
		{
			for (int32 Index = 0; Index < FMath::Min(Stocks->Num(), GoodCount); ++Index)
			{
				Here->Goods[Index].Stock = (*Stocks)[Index]->AsNumber();
			}
		}
	}
}

void FSpaceEconomy::LoadStocksOf(const FString& Text, const int32 Place)
{
	TSharedPtr<FJsonObject> Root;
	if (FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root))
	{
		LoadStocks(Root, Place);
	}
}

bool FSpaceEconomy::Load(const FString& Text)
{
	TSharedPtr<FJsonObject> Root;
	if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) || !Root.IsValid())
	{
		return false;
	}
	Clock = Root->GetNumberField(TEXT("clock"));
	Money = static_cast<int32>(Root->GetNumberField(TEXT("credits")));
	PaidDay = static_cast<int32>(Root->GetNumberField(TEXT("paid_day")));
	NextId = static_cast<int32>(Root->GetNumberField(TEXT("next_id")));
	const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
	const TSharedPtr<FJsonObject>* Stowed = nullptr;
	if (Root->TryGetObjectField(TEXT("cargo"), Stowed))
	{
		const double Capacity = Cargo.CapacityKg;
		Cargo.Load(*Stowed);
		Cargo.CapacityKg = Capacity;
	}
	LoadStocks(Root, -1);
	if (Root->TryGetArrayField(TEXT("jobs"), Values))
	{
		Jobs.Reset();
		for (const TSharedPtr<FJsonValue>& Value : *Values)
		{
			const TSharedPtr<FJsonObject> In = Value->AsObject();
			FSpaceJob Each;
			Each.Id = static_cast<int32>(In->GetNumberField(TEXT("id")));
			Each.Kind = static_cast<FSpaceJob::EKind>(static_cast<int32>(In->GetNumberField(TEXT("kind"))));
			Each.State = static_cast<FSpaceJob::EState>(static_cast<int32>(In->GetNumberField(TEXT("state"))));
			Each.From = static_cast<int32>(In->GetNumberField(TEXT("from")));
			Each.To = static_cast<int32>(In->GetNumberField(TEXT("to")));
			Each.Good = static_cast<ESpaceGood>(static_cast<int32>(In->GetNumberField(TEXT("good"))));
			Each.Tonnes = static_cast<int32>(In->GetNumberField(TEXT("tonnes")));
			Each.Reward = static_cast<int32>(In->GetNumberField(TEXT("reward")));
			Each.Deadline = In->GetNumberField(TEXT("deadline"));
			Each.Targets = static_cast<int32>(In->GetNumberField(TEXT("targets")));
			double Giver = -1.0;
			In->TryGetNumberField(TEXT("giver"), Giver);
			Each.Giver = static_cast<int32>(Giver);
			double Fleet = 0.0;
			double Key = 0.0;
			In->TryGetNumberField(TEXT("fleet"), Fleet);
			In->TryGetNumberField(TEXT("world_key"), Key);
			Each.Fleet = static_cast<int32>(Fleet);
			Each.WorldKey = static_cast<int32>(Key);
			Each.Title = In->GetStringField(TEXT("title"));
			Each.Text = In->GetStringField(TEXT("text"));
			Jobs.Add(Each);
		}
	}
	if (Root->TryGetArrayField(TEXT("crew"), Values))
	{
		Hired.Reset();
		Bar.Reset();
		for (const TSharedPtr<FJsonValue>& Value : *Values)
		{
			const TSharedPtr<FJsonObject> In = Value->AsObject();
			FSpaceCrew Each;
			Each.Name = In->GetStringField(TEXT("name"));
			Each.Role = static_cast<FSpaceCrew::ERole>(static_cast<int32>(In->GetNumberField(TEXT("role"))));
			Each.Skill = static_cast<int32>(In->GetNumberField(TEXT("skill")));
			Each.Fee = static_cast<int32>(In->GetNumberField(TEXT("fee")));
			Each.Wage = static_cast<int32>(In->GetNumberField(TEXT("wage")));
			In->TryGetNumberField(TEXT("morale"), Each.Morale);
			In->TryGetNumberField(TEXT("experience"), Each.Experience);
			Each.Conscience = ConscienceOf(Each.Name);
			In->TryGetNumberField(TEXT("conscience"), Each.Conscience);
			Each.Place = static_cast<int32>(In->GetNumberField(TEXT("place")));
			Each.Model = In->GetStringField(TEXT("model"));
			(In->GetBoolField(TEXT("hired")) ? Hired : Bar).Add(Each);
		}
	}
	return true;
}
