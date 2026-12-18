#pragma once

#include "CoreMinimal.h"
#include "SpaceBattle.h"
#include "SpaceFactions.h"
#include "SpaceWarship.h"

class ASpaceShip;

/**
 * A fleet battle (see FLEET_DESIGN.md): two sides, each a fleet under a fleet captain, made of groups: task groups of
 * capital ships under their senior captain, and squadrons of fighters from a carrier under their leader. Every post in
 * the chain of command is held, by the player at one and by people of the game at the rest, and each does what their
 * post does: the fleet captain gives each group its orders (move, formation, stance, target; for squadrons patrol,
 * strike, escort or recall; boarding), the orders reach the group after a delay (the better the leader, the shorter),
 * the group's leader picks what within those orders to go after, and each ship and fighter carries it out
 * (ASpaceRaider::FCommand). The AI fleet captain reads the battle (strength on each side, carriers, damaged and disabled
 * ships) and gives the orders the player would. The battle ends when one side has nothing left fighting, or has drawn off.
 */
enum class EFleetPost : uint8 { FleetCaptain, ShipCaptain, SquadronLeader, Pilot, Count };
enum class EFleetMove : uint8 { Hold, Advance, FallBack, Follow, FlankLeft, FlankRight, ToPoint, Count };
enum class EFleetFormation : uint8 { Line, Column, Wedge, Wall, Screen, Count };
enum class EFleetStrike : uint8 { Patrol, Strike, Escort, Recall, Count };

struct FFleetOfficer
{
	FString Name;
	FString Rank;
	int32 Skill = 1;          // 0 green .. 3 veteran: how fast their orders get through, how well they are carried out
	bool bPlayer = false;
};

struct FFleetOrders
{
	EFleetMove Move = EFleetMove::Hold;
	EFleetFormation Formation = EFleetFormation::Line;
	ASpaceRaider::EStance Stance = ASpaceRaider::EStance::Neutral;
	int32 TargetGroup = -1;               // attack this group
	FVector Point = FVector::ZeroVector;  // for ToPoint
	EFleetStrike Strike = EFleetStrike::Patrol; // a squadron's
	int32 GuardGroup = -1;                // a squadron on patrol or escort: over this group
	int32 BoardGroup = -1;                // send boarders to a disabled ship of this group

	bool operator==(const FFleetOrders& Other) const
	{
		return Move == Other.Move && Formation == Other.Formation && Stance == Other.Stance && TargetGroup == Other.TargetGroup && Strike == Other.Strike
			&& GuardGroup == Other.GuardGroup && BoardGroup == Other.BoardGroup && (Move != EFleetMove::ToPoint || Point.Equals(Other.Point, 100.0));
	}
};

struct FFleetGroup
{
	int32 Id = 0;
	int32 Side = 0;
	FString Name;
	bool bSquadron = false;
	TArray<TWeakObjectPtr<ASpaceRaider>> Members;
	TWeakObjectPtr<ASpaceWarship> Carrier;   // a squadron's
	int32 Size = 0;                          // what it is meant to have (a squadron makes its losses good to this)
	int32 Lost = 0;
	FFleetOfficer Leader;
	FFleetOrders Ordered;                    // as given
	FFleetOrders Acting;                     // as they have reached it
	double ArrivesAt = 0.0;                  // when the last order given reaches it
	bool bDelegated = false;                 // its own leader decides everything
	bool bPlayers = false;                   // the player's ship is in it (as its leader)
	FVector Anchor = FVector::ZeroVector;    // where the formation is
	FVector AnchorVelocity = FVector::ZeroVector;
	FVector Facing = FVector::ForwardVector;
	TWeakObjectPtr<AActor> Target;           // the ship its leader has picked within its orders
	double LaunchClock = 0.0;
	double ThinkClock = 0.0;
	FString Doing;                           // in a few words, for the map
	// --- what it stands for in the world ---
	int32 WorldFleet = -1;                   // the world's fleet it was put up from
	int32 GarrisonPlace = -1;                // or the garrison of a place
	double CraftWeight = 1.0;                // how many of the world's ships (or garrison) each of its craft stands for
	double LostWeight = 0.0;
	// --- taken in from what was already flying (a small fight that became an engagement) ---
	bool bAdopted = false;                   // its craft were flying before: let go again, not cleared away, at the end
	bool bPlayersWing = false;               // the player's own fighters (off her deck, or flown on her wing), under her command
	// Its nerve (Mount & Blade's morale, by group): losses, its leader's ship lost, the flagship lost, a neighbour
	// breaking and being badly outmatched wear it down; kills and being left alone near the flagship bring it back.
	// Shaken (under 40), it fights cagily and takes orders slower; broken (under 20), it falls back out of the fight (or,
	// raiders, runs for good) until it rallies of itself or is rallied.
	double Morale = -1.0;                    // 0 broken .. 100 eager (set from its leader when it comes into it)
	bool bNerveSet = false;
	bool IsShaken() const { return bNerveSet && !bBroken && Morale < 40.0; }
	bool bBroken = false;
	double BrokenFor = 0.0;
	double QuietFor = 0.0;                   // since it last lost anything
	double RallyRest = 0.0;                  // before it can be rallied again
	FString Key;                             // what it was taken in as (a world fleet, a bounty, a faction's raiders): more of the same join it
};

/** What the battle has cost the world: a ship of a fleet (or some of a garrison) lost, or a ship taken. */
struct FFleetWorldLoss
{
	int32 Fleet = -1;
	int32 Place = -1;
	double Weight = 1.0;
	bool bByPlayer = false;
	bool bCaptured = false;
	int32 CaptorSide = -1;
};

struct FFleetSide
{
	ESpaceFaction Faction = ESpaceFaction::None;
	FString Name;
	FFleetOfficer Captain;
	int32 Flagship = -1;                     // the group the fleet captain is with
	bool bPlayers = false;
	double StartPower = 0.0;
	bool bWithdrawing = false;
	double ThinkClock = 0.0;
	double ClearFor = 0.0;                   // drawn off and clear of the enemy this long
	bool bFlagLost = false;                  // its flagship gone (every group of it the shakier for it, once)
};

class SPACEGAME_API FSpaceFleetBattle
{
public:
	/** Sets out a battle about a point; the battle's plane is square to Up. */
	void Begin(ASpaceBattle* InBattle, ASpaceShip* InPlayer, const FVector& CentreCm, const FVector& InUp, uint32 Seed);
	int32 AddSide(ESpaceFaction Faction, const FString& Name, bool bPlayers);
	/** A task group of capital ships, in line at a point, facing a way; returns its id. */
	int32 AddTaskGroup(int32 Side, const FString& Name, const TArray<ESpaceWarshipClass>& Ships, const FVector& AtCm, const FVector& Facing);
	/** A squadron of fighters flying from a carrier in a task group (launched as the battle begins). */
	int32 AddSquadron(int32 Side, const FString& Name, int32 CarrierGroup, int32 Size);
	/** A squadron already out (a patrol's, raiders', a garrison's from its station): put up at a point, not made good. */
	int32 AddFlight(int32 Side, const FString& Name, const FVector& AtCm, const FVector& Facing, int32 Size);
	/** Craft already flying (raiders on the player, a patrol, a convoy, a bounty's wing) taken in as a group, under the
	 *  same orders as any; they go on with what they were about (at TargetGroup, pressing it) until told otherwise. */
	int32 AdoptGroup(int32 Side, const FString& Name, const FString& Key, const TArray<ASpaceRaider*>& Craft, int32 TargetGroup);
	/** One more craft into a group (a fighter of the player's out with her, more of a fleet come up). */
	void Join(int32 GroupId, ASpaceRaider* Craft);
	/**
	 * One of the player's own fighters into her wing: a squadron of its own on her side, under her command, guarding
	 * her ship until she orders it otherwise (made the first time). Returns the wing's id.
	 */
	int32 PlayersWing(ASpaceRaider* Craft);
	int32 GroupByKey(const FString& Key) const;
	bool InBattle(const ASpaceRaider* Craft) const;
	/** What the battle has cost the world since last asked. */
	TArray<FFleetWorldLoss> TakeWorldLosses() { TArray<FFleetWorldLoss> Out = MoveTemp(WorldLosses); WorldLosses.Reset(); return Out; }
	TArray<FFleetWorldLoss> WorldLosses;
	/** The player's post: fleet captain of a side (their ship leading a group), or a pilot in a squadron. */
	void SetPlayer(int32 Side, EFleetPost Post, int32 Group);

	void Tick(float DeltaSeconds, double Now);
	/** The player's ship is lost: for them the battle is over (won or lost by how it stood). */
	void PlayerLost();

	/** The player's order to a group (as fleet captain to any of their side's; as a leader to their own). */
	FString Give(int32 GroupId, const FFleetOrders& Orders, double Now);
	bool CanOrder(int32 GroupId) const;
	void Delegate(int32 GroupId, bool bOn);
	/** The retreat sounded: every group of the side falls back, its fighters called home; the battle is over for the side
	 *  once it is clear of the enemy (thirty kilometres). */
	void SoundRetreat(int32 Side, double Now);

	FFleetGroup* Group(int32 Id);
	const FFleetGroup* Group(int32 Id) const;
	/** Ships still fighting in a group, and the side's strength (hull and shields of what is left, fighters counted). */
	int32 Alive(const FFleetGroup& Of) const;
	/** The same with the player's own ship counted in her group. */
	int32 Present(const FFleetGroup& Of) const;
	/** Whether a side has the player's ship in sight (any of its craft near enough to make her out). */
	bool SeesPlayer(int32 Side) const;
	double Power(int32 Side) const;
	FVector CentreOf(int32 Side) const;
	FVector Centre() const;
	TArray<FString> TakeNews() { TArray<FString> Out = MoveTemp(News); News.Reset(); return Out; }
	FString Describe(const FFleetOrders& Orders, bool bSquadron) const;
	static const TCHAR* MoveName(EFleetMove Move);
	static const TCHAR* FormationName(EFleetFormation Formation);
	static const TCHAR* StanceName(ASpaceRaider::EStance Stance);
	static const TCHAR* StrikeName(EFleetStrike Strike);
	static const TCHAR* PostName(EFleetPost Post);

	TArray<FFleetSide> Sides;
	TArray<FFleetGroup> Groups;
	int32 PlayerSide = -1;
	EFleetPost PlayerPost = EFleetPost::Pilot;
	int32 PlayerGroup = -1;
	bool bOver = false;
	bool bPlayerLost = false;
	bool bPlayerLeft = false;
	/**
	 * The player's own ship in boardings (set by the game): whether she can be boarded just now (she cannot run or
	 * shield herself); putting a party aboard her (fought on foot through her decks); how many of her own she can send;
	 * and sending them across to a prize.
	 */
	TFunction<bool()> PlayerBoardable;
	TFunction<void(int32 Troops, ESpaceFaction Faction, int32 Skill)> BoardPlayer;
	TFunction<int32()> PlayersParty;
	TFunction<bool(class ASpaceWarship* Prize, int32 Side)> SendPlayersParty;
	double PlayerBoardedAt = -1.0e9;
	double SpecialClock = 0.0;                // the player went from the field (jumped, cruised off) before it was decided
	int32 Winner = -1;
	FVector Up = FVector::UpVector;
	TArray<FString> Log;                     // what has happened, newest last
	FString OrdersForPlayer;                 // the last order to reach the player from above
	int32 Captured = 0;
	int32 Destroyed[2] = {0, 0};
	/** Ships of each side on their way by jump: a side is not beaten while help is coming. */
	int32 Coming[2] = {0, 0};

private:
	FFleetOfficer MakeOfficer(EFleetPost Post, ESpaceFaction Faction);
	void Tell(const FString& What);
	void CommanderThinks(FFleetSide& Side, double Now);
	/** Each group's nerve, a moment at a time: what wears it, what restores it, breaking and rallying of itself. */
	void TickMorale(double DeltaSeconds);
	double MoraleClock = 0.0;
public:
	/** The fleet captain (or the AI one) rallies a shaken or broken group: a leadership check; true if it holds. */
	bool Rally(int32 GroupId, double Chance);
	/** In a few words, how a group's nerve stands. */
	static const TCHAR* NerveOf(const FFleetGroup& Of);
	static double StartingNerve(const FFleetGroup& Of);
	/**
	 * One side tells a ship of another to strike her colours (a warship: hers to them, her people prisoners) or a fighter
	 * to give up the fight (it runs). Whether it does is by how beaten it is, its group's nerve and the odds about it;
	 * a ship once told cannot be told again for twenty seconds.
	 */
	enum class EDemand : uint8 { Struck, Ran, Refused, TooSoon, NoOne };
	EDemand DemandSurrender(ASpaceRaider* Of, int32 BySide);
	/** Each side's weight about a point (warships count six, fighters one, haulers little; the player's ship one and a half). */
	void WeightsAbout(const FVector& AtCm, int32 Side, double& OutMine, double& OutTheirs, double RangeCm = 1500000.0) const;
	/** Ships that struck their colours, all told. */
	int32 Struck = 0;
private:
	TMap<TWeakObjectPtr<ASpaceRaider>, double> DemandedAt;
	void LeaderThinks(FFleetGroup& Group, double Now);
	void Order(FFleetGroup& Group, const FFleetOrders& Orders, double Now, int32 Delay);
	void Reform(FFleetGroup& Group) const;
	void Steer(FFleetGroup& Group, float Dt);
	void Apply(FFleetGroup& Group);
	void TickSquadron(FFleetGroup& Group, double Now);
	void TickBoarding(FFleetGroup& Group);
	FVector SlotOffset(EFleetFormation Formation, int32 Index, int32 Count, double Spacing, const FVector& Facing, const FVector& Right) const;
	double SpeedOf(const FFleetGroup& Of) const;
	int32 EnemySide(int32 Side) const { return Side == 0 ? 1 : 0; }
	AActor* PickTarget(const FFleetGroup& Of, int32 TargetGroup) const;
	const FFleetGroup* MainTarget(int32 Side) const;

	ASpaceBattle* Battle = nullptr;
	TWeakObjectPtr<ASpaceShip> Player;
	int32 NextGroup = 1;
	uint32 Dice = 1;
	TArray<FString> News;
	TSet<FString> UsedNames;
	double Clock = 0.0;
	double AwayFor = 0.0;
};
