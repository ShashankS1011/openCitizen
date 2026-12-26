#pragma once

#include "CoreMinimal.h"
#include "SpaceItems.h"
#include "SpaceHandGame.h"

/** The powers of the system. */
enum class ESpaceFaction : uint8
{
	Concord,      // the Arden Concord: the system's government and its navy. Highport is theirs.
	Combine,      // the Meridian Combine: the company that owns the capital and most of the money.
	Freeholders,  // the settlers of the open country: Fallow and places like it.
	Guild,        // the Ringers' Guild: the miners and refiners of Brannoch's rings. The Anchorage.
	Kites,        // the Red Kites: raiders.
	Commonwealth, // the galactic government, of which the Concord is a member state.
	// The rest of the galaxy's powers (other worlds' governments, corporations, guilds, pirate clans) are made when the
	// world is made, in the slots after these: see FSpaceFactions::Register and FSpaceWorld.
	FirstGenerated,
	Count = 40,
	None = 255,
};

/** How a faction, or one of its people, looks on the player. */
enum class ESpaceStanding : uint8
{
	Hated,    // shot on sight
	Hostile,  // turned away; their ships will attack if they think they can win
	Wary,     // served at a markup, watched
	Neutral,
	Liked,    // a discount, better work, may join
	Trusted,  // their good components and ships, their leaders will see you
	Honoured,
};

struct FSpaceFactionInfo
{
	const TCHAR* Name;
	const TCHAR* Short;
	const TCHAR* What;
	FLinearColor Colour;
	const TCHAR* Ranks[6];   // of its own people, lowest first: the last leads a place
	const TCHAR* Titles[5];  // of someone who has joined from outside, as they rise
	const TCHAR* Leader;     // what the head of one of its places is called
	const TCHAR* Emblem;     // the glyph drawn for it
};

/** How someone carries themself: it colours what they say and what moves them. */
enum class ESpaceTemper : uint8 { Steady, Warm, Sharp, Greedy, Proud };

/**
 * Somebody. Everyone the player can meet is a person with a name, a place in a faction's
 * hierarchy, someone they answer to, an opinion of the player of their own, and a pack of their
 * own things.
 */
struct FSpacePerson
{
	int32 Id = -1;
	FString Name;
	ESpaceFaction Faction = ESpaceFaction::None;
	int32 Rank = 0;            // 0 to 5 in their faction
	FString Role;              // what they do: "trader", "dock_master", "guard", ...
	int32 Place = -1;          // the place they belong to
	int32 Spot = -1;           // which of the place's spots they stand at; -1 if none
	int32 Superior = -1;       // the person they answer to
	FString Model;             // which of the character models plays them
	uint32 Seed = 1;
	ESpaceTemper Temper = ESpaceTemper::Steady;
	int32 Regard = 0;          // what they think of the player themself, -50 to 50, on top of their faction's view
	int32 Visits = 0;
	int32 LastFavourDay = INDEX_NONE;
	// Completed outings only. A reload returns visitors to their regular post.
	int32 LastFlightDay = INDEX_NONE;
	int32 HighestFlightM = 0;
	TSharedPtr<struct FSpaceFlightMemory> FlightPrint;
	// A personal line belongs to a resident, not to whoever next takes
	// their post. Store the voice selected when we met, even while away.
	int32 CallDay = INDEX_NONE;
	uint32 CallSeed = 0;
	bool bCallUpper = false;
	FString CallWork;
	FString CallPort;
	int32 StoryAnswer = INDEX_NONE; // first question we asked about their life
	int32 StreetResult = INDEX_NONE; // topic*2 + answer, saved for the next meeting
	int32 StreetDay = INDEX_NONE;
	SpaceHandGame::FMemory Questions;
	bool bAlive = true;
	bool bLeader = false;
	bool bKeep = false;        // kept in a saved game though tied to no spot: crew
	bool bPrisoner = false;    // in the brig of the player's ship (taken aboard): kept, to be handed over, ransomed or let go
	FSpaceInventory Pack;
};

/** Something that has happened in the system, as it is told from one port to the next. */
struct FSpaceNews
{
	double At = 0.0;  // when, by the game's clock (seconds)
	FString Line;     // "Red Kites hit Combine haulers off the Shoals."
	int32 Place = -1; // where, if anywhere
	bool bPlayers = false; // the player's own doing
};

/**
 * How firmly a place is held, and who would have it instead. Whatever goes well for its owner
 * there (raids beaten off, work done for them, their enemies' ships destroyed near it) tightens
 * the grip; whatever goes badly (raids that succeed, their people killed, work done for the
 * rival) loosens it. When it fails altogether the place goes to the rival, who is then the one
 * holding on.
 */
struct FSpaceHold
{
	int32 Place = -1;
	ESpaceFaction Rival = ESpaceFaction::None;
	double Grip = 70.0; // 0 to 100
	int32 Changes = 0;  // how many times it has changed hands
};

/** Something the factions are doing that the game should show: ships meeting at a place. */
struct FSpaceEvent
{
	enum class EKind : uint8 { Patrol, Convoy, Raid, Skirmish };

	EKind Kind = EKind::Patrol;
	int32 Place = -1;                 // where
	ESpaceFaction A = ESpaceFaction::None; // whose ships (the patrol, the convoy, the attackers)
	ESpaceFaction B = ESpaceFaction::None; // against whom, if anyone
	int32 Ships = 2;
};

/**
 * Work a faction has for someone it thinks well enough of. It is paid in credits and in
 * standing (which, for one of its own, is merit and so rank).
 */
struct FSpaceCommission
{
	enum class EKind : uint8
	{
		Strike,   // destroy ships of a faction
		Dispatch, // carry something sealed to the head of a place, and put it in their hand
		Procure,  // bring things a place is short of
		Mark,     // kill the one who leads their enemies somewhere
	};

	int32 Id = 0;
	ESpaceFaction For = ESpaceFaction::None;
	EKind Kind = EKind::Strike;
	ESpaceFaction Against = ESpaceFaction::None; // Strike: whose ships. Mark: whose leader
	int32 Place = -1;   // Dispatch: whose head it goes to. Procure: where it is wanted. Mark: where they are
	int32 Item = -1;    // Dispatch: what is carried. Procure: what is wanted
	int32 Count = 1;    // Strike: ships. Procure: how many
	int32 Done = 0;
	int32 Pay = 0;
	double Standing = 0.0;
	ESpaceStanding Wants = ESpaceStanding::Neutral; // how they must look on the player to offer it
	bool bTaken = false;
	FString Title;
	FString Brief;
};

/**
 * The politics of the system: the factions, how each stands with the others and with the
 * player, who is who at every place, and what the factions are up to. Nothing here knows about
 * Unreal's world.
 *
 * Standing runs from -100 to 100 with each faction. What is done for or against one is felt by
 * the rest in proportion to how they stand with it: its friends warm to the player a little,
 * its enemies cool. Standing decides whether a faction's places will serve the player and at
 * what price, what work and goods they offer, and whether their people and ships open fire.
 *
 * A faction that likes the player will take them in. A member rises through its ranks by merit
 * (work done for it) and standing, and each rank brings better pay, prices and goods; no one
 * may belong to two factions, or to one that is at odds with the one they are in.
 */
class SPACEGAME_API FSpaceFactions
{
public:
	static const FSpaceFactionInfo& Info(ESpaceFaction Which);
	/** Gives one of the generated slots its name, its words and its colours (the world does this as it is made). */
	static void Register(ESpaceFaction Slot, const FString& Name, const FString& Short, const FString& What, const FLinearColor& Colour, const FString& Emblem,
		const FString& Leader);
	/** Whether a faction is one of the game's: the named ones, and the generated slots that have been given out. */
	static bool Exists(ESpaceFaction Which);
	/** The five who are in Helion itself. */
	static bool IsLocal(ESpaceFaction Which) { return Which < ESpaceFaction::Commonwealth; }
	static const TCHAR* StandingName(ESpaceStanding Tier);
	static ESpaceStanding TierOf(int32 Standing);

	void Build(uint32 Seed);

	/** Moves time on: grudges cool, and the factions' own business goes on. */
	void Tick(double DeltaSeconds);

	// --- the factions and the player ---------------------------------------------------

	int32 Standing(ESpaceFaction Which) const;
	ESpaceStanding Tier(ESpaceFaction Which) const { return TierOf(Standing(Which)); }
	/** Changes standing with a faction, and by its ties with the rest. Why is for the news ("bounty paid"). */
	void Adjust(ESpaceFaction Which, double Delta, const FString& Why = FString());
	/** How two factions stand with one another, -100 to 100: it drifts with what they do to each other. */
	int32 Between(ESpaceFaction A, ESpaceFaction B) const;
	/** Moves how two factions feel about one another (both ways). */
	void Sour(ESpaceFaction A, ESpaceFaction B, double Delta);
	/** Whether their ships and people fight on sight: they are at war. (The Kites are at war with everyone.) */
	bool AtOdds(ESpaceFaction A, ESpaceFaction B) const { return AtWar(A, B); }
	bool AtWar(ESpaceFaction A, ESpaceFaction B) const;
	/** Since when two are at war, or at peace (game seconds). */
	double WarSince(ESpaceFaction A, ESpaceFaction B) const;
	/** Until when a peace made between two holds whatever happens (game seconds); 0 if there is none. */
	double TruceUntil(ESpaceFaction A, ESpaceFaction B) const;
	void DeclareWar(ESpaceFaction A, ESpaceFaction B, double Now);
	void MakePeace(ESpaceFaction A, ESpaceFaction B, double Now, double TruceSeconds);

	/** Whose a place is, or None. */
	ESpaceFaction Owner(int32 Place) const;
	void SetOwner(int32 Place, ESpaceFaction Which);

	// --- places that can change hands ------------------------------------------------

	/** Says that a place is wanted by someone other than its owner (set once, as the game begins). */
	void Contest(int32 Place, ESpaceFaction Rival);
	/** How a contested place stands; null for one nobody is after. */
	const FSpaceHold* Hold(int32 Place) const;
	/** "firm", "uneasy", "shaky", "failing". */
	static const TCHAR* GripName(double Grip);
	/** Something has helped (+) or hurt (-) the owner's hold on a place. At the bottom the place changes hands. */
	void Press(int32 Place, double Delta);
	/** The same, for whichever contested places a faction holds (+ helps it there) or is after (+ helps it take them). */
	void PressFor(ESpaceFaction Which, double Delta);
	/** A place taken by force, or that has gone over to someone: it is theirs now, and its old owner wants it back. */
	void TakeOver(int32 Place, ESpaceFaction New);
	const TArray<FSpaceHold>& AllHolds() const { return Holds; }
	/** Places that have changed hands since this was last asked (the game puts the new people in them). */
	TArray<int32> TakeChanges();
	/** Places whose owners' grip has gone from one of those words to another since this was last asked. */
	TArray<int32> TakeShifts();

	/** What a faction's places do for the player. */
	bool Serves(ESpaceFaction Which) const { return Which == ESpaceFaction::None || Tier(Which) >= ESpaceStanding::Wary; }
	bool AttacksOnSight(ESpaceFaction Which) const;
	/** Prices: what the player pays is multiplied by the first, what they are paid by the second. */
	double BuyFactor(ESpaceFaction Which) const;
	double SellFactor(ESpaceFaction Which) const;
	/** The best grade of goods a faction will sell the player, 1 to 3. */
	int32 GradeSold(ESpaceFaction Which) const;

	// --- membership ----------------------------------------------------------------------

	ESpaceFaction Member() const { return Joined; }
	/** 1 to 5 in the faction joined, 0 if in none. */
	int32 Rank() const { return Joined == ESpaceFaction::None ? 0 : PlayerRank; }
	/** (For the checks: the rank of one sworn to a realm, as if earned.) */
	void SetRank(const int32 Rank) { PlayerRank = Joined == ESpaceFaction::None ? 0 : FMath::Clamp(Rank, 1, 5); }
	FString Title() const;
	int32 Merit() const { return MeritPoints; }
	/** Merit wanted for the next rank; 0 at the top. */
	int32 MeritForNext() const;
	/** Why the player cannot join a faction now, or empty if they can. */
	FString CannotJoin(ESpaceFaction Which) const;
	bool Join(ESpaceFaction Which);
	void Leave();
	/** Pay a day that comes with the rank held. */
	int32 Stipend() const;

	// --- people ---------------------------------------------------------------------------

	/**
	 * The person who stands at one spot of a place: found, or made the first time they are asked
	 * for. The same spot is always the same person.
	 */
	FSpacePerson& Staff(int32 Place, int32 Spot, const FString& Role, uint32 Seed);
	/** A place was built anew since the game was kept: its people keep trade, name and memory, and take the next spot there for their trade. */
	void Rehouse(int32 Place);
	/** Someone not tied to a spot: crew, a raider in the field. */
	FSpacePerson& Stranger(ESpaceFaction Faction, int32 Rank, const FString& Role, const FString& Model, uint32 Seed);
	FSpacePerson* Person(int32 Id);
	const FSpacePerson* Person(int32 Id) const;
	const TIndirectArray<FSpacePerson>& People() const { return Folk; }
	/** Someone kept (crew) by their name; null if there is none. */
	FSpacePerson* Named(const FString& Name);
	/** The head of a place, once its people have been made; null before. */
	const FSpacePerson* Leader(int32 Place) const;
	/** Who someone answers to: the next up at their place. Null at the top. */
	const FSpacePerson* Boss(const FSpacePerson& Who) const;
	/** The chain of people above someone, nearest first. */
	TArray<const FSpacePerson*> Superiors(int32 Id) const;
	FString RankName(const FSpacePerson& Who) const;

	/** How one person looks on the player: their faction's view and their own. */
	int32 Attitude(const FSpacePerson& Who) const;
	ESpaceStanding AttitudeTier(const FSpacePerson& Who) const { return TierOf(Attitude(Who)); }
	/** Something to say to the player, as they feel about them. */
	FString Greeting(const FSpacePerson& Who, int32 Turn) const;
	/** Their own opinion shifts: a deal done, a gift, a slight. */
	void Regard(int32 Id, int32 Delta);
	// Local couriers meet both parties in person. A letter is never duplicated
	// on save, and never transfers to someone replacing an absent official.
	bool ShareStory(int32 Id, int32 Answer);
	bool JoinDebate(int32 Chosen, int32 Heard, int32 Topic, int32 Vote, int32 Day);
	bool BeginLetter(int32 SenderId, int32 RecipientId, int32 Day);
	bool DeliverLetter(int32 RecipientId, int32 Day);
	void CancelLetter();
	const FSpacePerson* LetterSender() const;
	const FSpacePerson* LetterRecipient() const;
	static constexpr int32 LetterPay = 140;
	/** The player has killed someone. Their faction takes it badly, more for a senior, less if nobody saw. */
	void Killed(int32 Id, bool bSeen);
	/** The player has fired on a faction's people or ships without killing. */
	void Attacked(ESpaceFaction Which);

	// --- work for the factions ----------------------------------------------------------

	/** Tops up what each faction has on offer, three apiece. PlaceName gives a place's name for the words. */
	void OfferWork(TFunctionRef<FString(int32)> PlaceName);
	const TArray<FSpaceCommission>& Commissions() const { return Work; }
	const FSpaceCommission* Commission(int32 Id) const;
	/** Why the player cannot take a piece of work now, or empty if they can. */
	FString CannotTake(const FSpaceCommission& Each) const;
	/** Takes it. A dispatch is put in the pack given. */
	bool TakeWork(int32 Id, FSpaceInventory& Pack);
	/** Gives it up: the faction thinks the less of the player, and takes its dispatch back. */
	void DropWork(int32 Id, FSpaceInventory& Pack);
	/** The player has destroyed one of a faction's ships. */
	void ShipDown(ESpaceFaction Whose);
	/** The dispatch someone is waiting for, if the player has taken one for them; null if none. */
	const FSpaceCommission* DispatchFor(int32 PersonId) const;
	/** Puts a dispatch in the hand of who it is for, from the pack: true if that finished a commission. */
	bool HandOver(int32 PersonId, FSpaceInventory& Pack);
	/** Hands in what a place wants, from the pack and the hold: how many were taken. */
	int32 Deliver(int32 Id, FSpaceInventory& Pack, FSpaceInventory& Hold);
	/** Credits earned by work finished since this was last asked. */
	int32 TakePay();

	// --- what the factions are doing -------------------------------------------------

	/** Places where raiders gather and fights happen, for events. */
	void SetHaunts(const TArray<int32>& Places) { Haunts = Places; }
	TArray<FSpaceEvent> TakeEvents();

	FString TakeNews();

	/** Something has happened that people will talk about: kept, the latest dozen or so. */
	void Report(const FString& Line, double Now, int32 Place = -1, bool bPlayers = false);
	/** What has happened lately, oldest first. */
	const TArray<FSpaceNews>& Heard() const { return Talk; }

	TSharedRef<FJsonObject> Save() const;
	void Load(const TSharedPtr<FJsonObject>& From);

private:
	void Stock(FSpacePerson& Who);
	void Finish(int32 Index);
	uint32 Roll();
	void Tell(const FString& Words);

	double Standings[static_cast<int32>(ESpaceFaction::Count)] = {};
	double Relations[static_cast<int32>(ESpaceFaction::Count)][static_cast<int32>(ESpaceFaction::Count)] = {};
	bool Wars[static_cast<int32>(ESpaceFaction::Count)][static_cast<int32>(ESpaceFaction::Count)] = {};
	double Since[static_cast<int32>(ESpaceFaction::Count)][static_cast<int32>(ESpaceFaction::Count)] = {};
	double Truces[static_cast<int32>(ESpaceFaction::Count)][static_cast<int32>(ESpaceFaction::Count)] = {};
	int32 LetterFromId = INDEX_NONE;
	int32 LetterToId = INDEX_NONE;
	TMap<int32, ESpaceFaction> Owners;
	TIndirectArray<FSpacePerson> Folk; // (each stays where it is in memory as others are added)
	TMap<int64, int32> BySpot;   // place and spot to person
	TArray<int32> Moving;        // people of a place built anew who have no spot there yet
	TArray<int32> Haunts;
	TArray<FSpaceEvent> Events;
	ESpaceFaction Joined = ESpaceFaction::None;
	int32 PlayerRank = 0;
	int32 MeritPoints = 0;
	double EventClock = 40.0;
	double CoolClock = 0.0;
	uint32 Dice = 1;
	FString News;
	TArray<FSpaceNews> Talk;
	TArray<FSpaceHold> Holds;
	TArray<int32> Changed;
	TArray<int32> Shifted;
	void ChangeHands(FSpaceHold& Held);
	TArray<FSpaceCommission> Work;
	int32 WorkIds = 0;
	int32 PayOwed = 0;
};
