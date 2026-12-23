#pragma once

#include "CoreMinimal.h"
#include "SpaceItems.h"

/** What is bought, sold, hauled and dug. */
enum class ESpaceGood : uint8
{
	Produce,     // fresh food: Fallow grows it
	Water,       // water ice: cut from Brannoch's rings
	Medicine,
	Machinery,   // machine parts
	Electronics,
	FuelCells,   // refined at the Anchorage from the giant's gas
	Ferrite,     // common ore, mined from rocks
	Lumenite,    // rare ore, mined from rocks
	Alloys,      // smelted at the Anchorage
	Luxuries,
	// Ship components, made from refined goods and built into ships at the yards.
	Plating,     // hull plating, rolled from alloys
	Drives,      // drive assemblies: alloys, electronics, lumenite
	Ordnance,    // guns, launchers and their charges
	Count,
};

struct FSpaceGoodInfo
{
	const TCHAR* Name;
	double BasePrice; // credits a tonne where supply meets demand
};

/** One good at one market: what is there, what the place tends toward, and how it gets there. */
struct FSpaceStock
{
	double Stock = 0.0;   // tonnes on hand
	double Target = 0.0;  // what the place holds when it neither wants nor has too much; 0 = not traded here
	double Flow = 0.0;    // tonnes an hour made here (positive) or used up (negative)
};

struct FSpaceMarket
{
	int32 Place = -1; // index among the system's places
	FString Name;
	FSpaceStock Goods[static_cast<int32>(ESpaceGood::Count)];
};

/** Work on offer at a place's board, or taken. */
struct FSpaceJob
{
	enum class EKind : uint8 { Haul, Courier, Supply, Bounty, Escort };
	enum class EState : uint8 { Offered, Taken, Done, Failed };

	int32 Id = 0;
	EKind Kind = EKind::Haul;
	EState State = EState::Offered;
	int32 From = -1;      // the place whose board it is on
	int32 To = -1;        // where it ends: deliver here, or the place the bounty haunts
	ESpaceGood Good = ESpaceGood::Produce;
	int32 Tonnes = 0;     // hauled (loaded on taking the job) or to be supplied (found by the pilot)
	int32 Reward = 0;
	double Deadline = 0.0; // game time, seconds
	int32 Targets = 0;    // bounty: ships to destroy, and how many are left
	int32 Giver = -1;     // the faction whose work it is (an ESpaceFaction), or -1
	int32 Fleet = 0;      // a bounty on one of the world's own fleets (see FSpaceWorld): its ships are the targets, wherever they go
	int32 WorldKey = 0;   // posted by the world for a reason it can withdraw: one job for each reason
	FString Title;
	FString Text;
};

/** Someone who can be hired, or has been. */
struct FSpaceCrew
{
	enum class ERole : uint8 { Gunner, Engineer, Navigator, Quartermaster, Security, Pilot, Count };

	FString Name;
	ERole Role = ERole::Gunner;
	int32 Skill = 1;      // 1 to 3
	int32 Fee = 0;        // to sign on
	int32 Wage = 0;       // a day
	int32 Place = -1;     // where they are waiting to be hired
	FString Model;        // which of the people plays them (see /Game/Characters/People)
	double Morale = 70.0; // 0 to 100: paid and fed they are content; hungry, or after a bad fight, they sour; below 30 they work worse, below 12 they leave
	bool bAway = false;   // away from the ship (a boarding party across in another): not at their post until they are back
	double Experience = 0.0; // fights come through: at 10 they are seasoned (grade 2), at 25 veterans (grade 3)
	int32 Conscience = 0;    // -2 a hard case .. 2 upright: how they take what the captain does outside the law (and for it)
};

/** How a job ended, for whoever keeps score of the player's name with its giver. */
struct FSpaceJobResult
{
	int32 Giver = -1;
	int32 Reward = 0;
	bool bDone = false;
	FSpaceJob::EKind Kind = FSpaceJob::EKind::Haul;
	int32 Place = -1; // where it was done (its giver's influence there grows with it)
	int32 WorldKey = 0; // the world's reason for it, if it was the world's
	int32 Tonnes = 0;
};

/**
 * The money side of the game: markets whose prices move with what they hold, a board of jobs at
 * each, and the pilot's own books (credits, the hold, jobs taken, crew, what has been fitted to
 * the ship). Nothing here knows about Unreal's world: the game tells it the time and where the
 * ship has landed, and asks it what things cost.
 *
 * Prices: every good has a price at which supply meets demand. A market that holds less of a
 * good than it likes pays more, one that holds more pays less (by a power law, between a third
 * and three times the price). Places make some goods and use up others, hour by hour, and
 * unseen traders slowly carry every stock back toward what the place likes; so a route that
 * pays is one between a place that makes a thing and one that uses it, and it pays less the
 * more it is run.
 */
class SPACEGAME_API FSpaceEconomy
{
public:
	enum : int32 { MaxJobs = 3, DaySeconds = 1200 };

	/** Where raiders are to be found, for bounties: places, and their names. Before Build. */
	void SetHaunts(const TArray<int32>& Places, const TArray<FString>& Names) { Haunts = Places; HauntNames = Names; }

	/** Sets up the markets at the given places (indices among the system's places; -1 for one that does not exist). */
	void Build(int32 StationPlace, int32 OutpostPlace, int32 AnchoragePlace, uint32 Seed, int32 CityPlace = -1, int32 BasePlace = -1, int32 ClaimPlace = -1);

	/** Moves time on: stocks, wages, deadlines, fresh jobs. */
	void Tick(double DeltaSeconds);
	double Now() const { return Clock; }
	int32 Day() const { return static_cast<int32>(Clock / DaySeconds) + 1; }

	static const FSpaceGoodInfo& Good(ESpaceGood Which);
	static const TCHAR* RoleName(FSpaceCrew::ERole Role);
	static const TCHAR* RoleWhat(FSpaceCrew::ERole Role);

	// --- markets ----------------------------------------------------------------------

	const FSpaceMarket* MarketAt(int32 Place) const;
	/** A market at one of the galaxy's places (beyond Helion), stocked as the world has it. */
	void AddMarket(int32 Place, const FString& Name, const FSpaceStock (&Goods)[static_cast<int32>(ESpaceGood::Count)]);
	const TArray<FSpaceMarket>& AllMarkets() const { return Markets; }
	/** How many hyperlane jumps lie between two places (set by the game once the galaxy is known): jobs on a board go no more than one. */
	TFunction<int32(int32, int32)> JumpsBetween;
	/** The tonnes of a good at a market, for the world's own traders, mines and works to change (null if it is not traded there). */
	FSpaceStock* StockAt(int32 Place, ESpaceGood Which);
	/** The price a tonne goes for between the world's own traders: no house cut, no terms of the player's. */
	double PriceOf(int32 Place, ESpaceGood Which) const;
	/**
	 * Once the world runs (see FSpaceWorld), what places make and use, and every tonne moved between them, is
	 * the world's doing: the markets no longer fill and empty by themselves.
	 */
	void SetWorldRuns(bool bRuns) { bWorldRuns = bRuns; }
	bool WorldRuns() const { return bWorldRuns; }
	bool Trades(int32 Place, ESpaceGood Which) const;
	/** What a tonne costs to buy here, and what the place pays for one, in whole credits. */
	int32 BuyPrice(int32 Place, ESpaceGood Which) const;
	int32 SellPrice(int32 Place, ESpaceGood Which) const;
	/** What a tonne costs here (X) and brings (Y), as shares of the price the store sets: the house's cut and the owners' favour. */
	FVector2D Rates(int32 Place) const;
	/** Buys or sells tonnes; returns how many changed hands (fewer if money, room or stock ran out). */
	int32 Buy(int32 Place, ESpaceGood Which, int32 Tonnes);
	int32 Sell(int32 Place, ESpaceGood Which, int32 Tonnes);

	// --- the pilot's books ------------------------------------------------------------

	int32 Credits() const { return Money; }
	void Pay(int32 Amount) { Money += Amount; }
	bool Spend(int32 Amount);
	int32 Held(ESpaceGood Which) const { return Cargo.Count(SpaceItems::OfGood(static_cast<int32>(Which))); }
	/** The hold itself: trade goods by the tonne, and anything else stowed there (spare components, stores). */
	FSpaceInventory& Hold() { return Cargo; }
	const FSpaceInventory& Hold() const { return Cargo; }
	/** How much the ship in use can carry: the game says, as ships and their racks change. */
	void SetHoldKg(double Kg);
	/** How many crew the ship in use has berths for. */
	void SetBerths(int32 Count) { Berths = Count; }
	int32 BerthCount() const { return Berths; }
	/** Whose a place is, for the jobs on its board; and the terms its market gives the pilot (what they pay is multiplied by Buy, what they get by Sell). */
	void SetOwner(int32 Place, int32 Faction) { Owners.Add(Place, Faction); }
	void SetTerms(int32 Place, double Buy, double Sell) { Terms.Add(Place, FVector2D(Buy, Sell)); }
	/** Jobs that have ended since last asked. */
	TArray<FSpaceJobResult> TakeResults();
	/** Tonnes of job cargo aboard (it takes room but is not the pilot's to sell). */
	int32 HeldForJobs() const;
	int32 HoldUsed() const;
	int32 HoldRoom() const { return HoldSize() - HoldUsed(); }
	int32 HoldSize() const { return FMath::FloorToInt32(HoldKg / 1000.0 + 1.0e-6); }
	/** Puts tonnes of something into the hold (mined, salvaged); returns how many fitted. */
	int32 Load(ESpaceGood Which, int32 Tonnes);
	/** The ship has been lost: everything in the hold with it, and the hauls that were aboard. */
	void LoseHold();

	// --- jobs -------------------------------------------------------------------------

	/** The jobs on a place's board (offered there), and those the pilot has taken. */
	TArray<const FSpaceJob*> Board(int32 Place) const;
	TArray<const FSpaceJob*> Taken() const;
	const FSpaceJob* Job(int32 Id) const;
	/** Why a job cannot be taken, or empty if it can. */
	FString CannotTake(int32 Id) const;
	bool Take(int32 Id);
	/** The ship has landed at a place: deliveries for it are handed over. Returns what to tell the pilot, if anything. */
	FString Arrive(int32 Place);
	/** One of a bounty's ships has been destroyed; returns what to tell the pilot when that finishes the job. */
	FString Destroyed(int32 JobId);
	/** Work the world itself has: a place going short, a pirate fleet loose, a siege to break. Not posted twice for the same reason. */
	void Post(const FSpaceJob& Job);
	/** Ends a taken job that the game itself judges (an escort): done and paid, or failed. Returns what to tell the pilot. */
	FString Settle(int32 JobId, bool bDone);
	/** Takes down an offered job the world posted, its reason gone (a taken one stands). */
	void Withdraw(int32 WorldKey);
	bool Posted(int32 WorldKey) const;
	/** The bounty jobs taken that haunt a place, for the game to put ships there. */
	TArray<const FSpaceJob*> BountiesAt(int32 Place) const;

	// --- crew -------------------------------------------------------------------------

	TArray<const FSpaceCrew*> ForHire(int32 Place) const;
	const TArray<FSpaceCrew>& Crew() const { return Hired; }
	/** Something has happened to the crew as a body (a fight won, one of them killed): their morale moves by this much. */
	void CrewMorale(double By);
	/**
	 * The captain has done something outside the law (or stood by it): each hand takes it by their own bent. Upright
	 * hands' morale moves by Upright a point of their conscience, hard cases' by Hard a point of theirs, and everyone's
	 * by All. Returns the name of the one most put out by it, if anyone was (for the captain to hear of).
	 */
	FString CrewConscience(double Upright, double Hard, double All);
	static const TCHAR* ConscienceName(int32 Conscience);
	/** A hand's bent, from who they are (the same every time for the same name). */
	static int32 ConscienceOf(const FString& Name) { return static_cast<int32>(GetTypeHash(Name) % 5u) - 2; }
	/** Days of food and water aboard for the crew there are now (the lesser of the two); a large number with no crew. */
	double StoresDays() const;
	enum : int32 { CrewStoresPerDay = 20 }; // hundredths of a tonne each of produce and water, a head a day
	bool Hire(int32 Place, const FString& Name);
	/**
	 * One of the crew has come through something (a fight aboard, a boarding): experience, and with enough of it a
	 * better grade. Returns what is said of it if they rose, else nothing.
	 */
	FString Season(const FString& Name, const double Points)
	{
		for (FSpaceCrew& Each : Hired)
		{
			if (Each.Name != Name)
			{
				continue;
			}
			Each.Experience += Points;
			const int32 Earned = Each.Experience >= 25.0 ? 3 : Each.Experience >= 10.0 ? 2 : 1;
			if (Earned > Each.Skill)
			{
				Each.Skill = Earned;
				return FString::Printf(TEXT("%s IS %s NOW"), *Each.Name.ToUpper(), Earned >= 3 ? TEXT("A VETERAN") : TEXT("SEASONED"));
			}
		}
		return FString();
	}
	/** Marks one of the crew away from the ship (across in another with a boarding party), or back. */
	void SetAway(const FString& Name, const bool bAway)
	{
		for (FSpaceCrew& Each : Hired)
		{
			Each.bAway = Each.Name == Name ? bAway : Each.bAway;
		}
	}
	/** Signs someone on directly (not from a port's bar: a prisoner who turns, a check's own crew); false if every berth is full. */
	bool SignOn(const FSpaceCrew& Who)
	{
		if (Hired.Num() >= Berths)
		{
			return false;
		}
		Hired.Add(Who);
		return true;
	}
	void Dismiss(const FString& Name);
	/** The best skill aboard in a role, 0 if nobody. */
	int32 Skill(FSpaceCrew::ERole Role) const;

	/** Credits that have changed hands at markets, in all (for the player's trading skill to learn from). */
	int64 Traded() const { return TradedTotal; }
	/** The player's own skill at the table, and what their leadership saves on wages. */
	void SetDealing(const int32 Trading, const int32 Leadership) { TradingLevel = Trading; LeadershipLevel = Leadership; }
	/** What has just happened that the pilot should hear of (wages paid, a job failed); emptied by reading. */
	FString TakeNews();

	/** The whole state as text, and back. */
	FString Save() const;
	bool Load(const FString& Text);
	/** Withdraws the world's offered jobs with keys in [Low, High] that are not in Keep (their reason gone). */
	void WithdrawUnless(int32 Low, int32 High, const TSet<int32>& Keep);
	/** What one market had in stock in a kept game (for a market made after the books were read: a founded outpost's). */
	void LoadStocksOf(const FString& Text, int32 Place);

private:
	void LoadStocks(const TSharedPtr<class FJsonObject>& Root, int32 Only);
	double PriceAt(const FSpaceStock& Stock, ESpaceGood Which) const;
	void FillBoard(int32 Place);
	void FillBar(int32 Place);
	FSpaceMarket* Market(int32 Place);
	FSpaceJob* FindJob(int32 Id);
	uint32 Roll();
	void Tell(const FString& Words);

	TArray<FSpaceMarket> Markets;
	TArray<int32> Haunts;
	TArray<FString> HauntNames;
	TArray<FSpaceJob> Jobs;
	TArray<FSpaceCrew> Bar;    // waiting to be hired, wherever they are
	TArray<FSpaceCrew> Hired;
	double StoresOwed[2] = {}; // the crew's food and water eaten toward the next whole tonne
	int32 Money = 2500;
	FSpaceInventory Cargo;
	double HoldKg = 16000.0;
	int32 Berths = 3;
	TMap<int32, int32> Owners;
	TMap<int32, FVector2D> Terms;
	TArray<FSpaceJobResult> Results;
	double Clock = 0.0;
	bool bWorldRuns = false;
	int64 TradedTotal = 0;
	int32 TradingLevel = 0;
	int32 LeadershipLevel = 0;
	double StockClock = 0.0;
	double BoardClock = 0.0;
	int32 PaidDay = 1;
	int32 NextId = 1;
	uint32 Dice = 1;
	FString News;
};
