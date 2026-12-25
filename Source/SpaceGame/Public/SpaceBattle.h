#pragma once

#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "SpaceEconomy.h"
#include "SpaceFactions.h"
#include "SpaceDogfight.h"
#include "SpacePilotFlight.h"
#include "SpaceShipExterior.h"
#include "SpaceRaiderPilot.h"
#include "UObject/Interface.h"
#include "SpaceBattle.generated.h"

class ASpaceBattle;
class ASpaceShip;
class APlanetActor;
class UInstancedStaticMeshComponent;
class UMaterialInstanceDynamic;
class UPointLightComponent;
class UStaticMeshComponent;

UINTERFACE()
class USpaceDamageable : public UInterface
{
	GENERATED_BODY()
};

/** Something shots hurt: a ship, a raider. */
class SPACEGAME_API ISpaceDamageable
{
	GENERATED_BODY()

public:
	/** A shot has struck, at a place in the world. Damage is in points: a ship's shield or hull is about a hundred. */
	virtual void TakeHit(double Damage, const FVector& AtCm, AActor* By) = 0;
};

/** What a ship flown by the game is for. */
enum class ESpaceCraftRole : uint8
{
	Fighter, // hunts whoever its faction is at odds with: a raider, a patrol
	Hauler,  // carries cargo from one place toward another, and runs when shot at
	Escort,  // one of the player's own fighters: keeps station on the player's ship and fights whatever is out for her
	Lander,  // a dropship: down out of the sky to where it is bound, a while on the ground there, and away again
};

/**
 * A ship flown by the game, of one of the factions: a Red Kite raider, a Concord patrol, a
 * Combine hauler. (The class keeps the name of the first of them.)
 *
 * A fighter goes for the nearest ship of anyone its faction is at odds with, the player among
 * them if its faction wants the player dead or the player has fired on it. It closes, fires in
 * bursts when its nose is on where its prey will be, breaks away when it gets too near and
 * comes round again; with nobody to fight it keeps its station. A hauler flies on toward where
 * it is bound, and jinks and runs when shot at. Each has a shield that comes back when left
 * alone, and a hull that does not.
 */
UCLASS()
class SPACEGAME_API ASpaceRaider : public AActor, public ISpaceDamageable
{
	GENERATED_BODY()

public:
	ASpaceRaider();

	virtual void Tick(float DeltaSeconds) override;
	virtual void TakeHit(double Damage, const FVector& AtCm, AActor* By) override;

	/** Bound is where a hauler is making for, or the point a fighter keeps station about. */
	void Launch(ASpaceBattle* InBattle, int32 InJob, uint32 Seed, ESpaceFaction InFaction = ESpaceFaction::Kites, ESpaceCraftRole InRole = ESpaceCraftRole::Fighter,
		const FVector& BoundCm = FVector::ZeroVector);

	bool IsAlive() const { return HullPoints > 0.0; }
	/** What it is doing to get out of the way of somebody's guns, if anything; and whether it is leaving the others room. */
	spaceflight::pilot::EMove Dodging() const { return bDodging ? Dodge.Move : spaceflight::pilot::EMove::None; }
	bool HangingBack() const { return bWaiting; }
	double ShieldShare() const { return ShieldPoints / FMath::Max(MaxShield, 1.0); }
	double HullShare() const { return HullPoints / FMath::Max(MaxHull, 1.0); }
	FVector Velocity() const { return VelocityCm; }
	void SetVelocity(const FVector& InVelocityCm) { VelocityCm = InVelocityCm; }
	int32 Job() const { return JobId; }
	/** The fleet of the world's this ship is one of (see FSpaceWorld), or 0. */
	int32 FleetId = 0;
	/** What it is called on the scope, if not its side's usual (a fleet of the world's by the fleet's name, a garrison's). */
	FString Callsign;
	/** Orders, for a ship of the player's own host: fight whoever is at odds with it (as anyone's would), form on the
	 *  player (and go only for what is out for her, or what she has locked), or hold where it is (and fight only what
	 *  comes within eight kilometres of there). */
	enum class EOrder : uint8 { Free, Follow, Hold };
	void SetOrder(EOrder InOrder, int32 InSeat);
	EOrder Orders() const { return Order; }
	ESpaceFaction Faction() const { return Side; }
	ESpaceCraftRole Part() const { return Role; }
	/** Whether it is out for the player now. */
	bool IsHostile() const;
	/** "Red Kite raider", "Concord patrol", "Combine hauler". */
	virtual FString Title() const;
	/** A capital ship (ASpaceWarship), not a fighter or a hauler. */
	virtual bool IsCapital() const { return false; }
	/** Whether this craft and another are on opposite sides (an engagement's sides if both are in one; else their factions). */
	bool IsFoe(const ASpaceRaider* Other) const;
	/** The engagement side it is on: its own under orders, the player's for one of the player's own fighters; -1 for none. */
	int32 TeamIn() const;
	/** Beaten and out of it: it runs, and is gone once clear. */
	void BreakOff();

	// --- under a fleet's orders (SpaceFleet.cpp sets these; the craft carries them out) ---
	enum class EStance : uint8 { Aggressive, Neutral, Evasive, HoldFire };
	struct FCommand
	{
		bool bActive = false;                 // under a fleet's orders (else as before)
		int32 Team = -1;                      // the battle side it is on
		int32 Group = -1;                     // the group it is one of
		EStance Stance = EStance::Neutral;
		TWeakObjectPtr<AActor> Target;        // attack this
		TWeakObjectPtr<AActor> Guard;         // keep by this, and go for whatever goes for it
		FVector StationCm = FVector::ZeroVector;      // its place in the formation (or the point it holds)
		FVector StationVelocity = FVector::ZeroVector;
		FVector FacingCm = FVector::ForwardVector;    // which way the formation faces
		double LeashCm = 600000.0;            // how far from its place (or what it guards) it goes after something
		bool bPreferCapitals = false;         // a strike: capital ships before fighters
		bool bRecall = false;                 // back to its carrier
		FVector HomeCm = FVector::ZeroVector; // the carrier's deck opening
	};
	FCommand Command;
	/** The battle side the player is on in a fleet battle there is one, for whom the player's ship is a foe. */
	bool IsFoeOfPlayer() const;
	/** Whether the last thing to hit it was the player. */
	bool WasPlayers() const { return bPlayersHit; }
	/** Given cause to fight her (she refused their search, ran from them): out for her from now on. */
	void Provoke() { bProvoked = true; PreyClock = 0.0; }
	/** An escort: which place in the formation is its own, who flies it, and the way out from a deck it is launched from (in the mother ship's own space, metres). */
	void SetEscort(int32 InSlot, const FString& InPilot, const TArray<FVector>& LaunchPathM);
	int32 FormationSlot() const { return Slot; }
	const FString& Pilot() const { return PilotName; }
	/** Calls an escort home: it makes for a point (the deck's opening) and is taken aboard when it gets there. */
	void Recall(const FVector& HomeCm) { bRecalled = true; Bound = HomeCm; }
	bool IsRecalled() const { return bRecalled; }
	/** Home and aboard: the game takes it off the board. */
	bool IsHome() const { return bHome; }
	/** How good whoever flies it is: 0 green, 1 steady, 2 seasoned, 3 an ace. It tells in their shooting, their turning and what they do when hit. */
	int32 Grade() const { return Skill; }
	void SetGrade(const int32 InGrade) { Skill = FMath::Clamp(InGrade, 0, 3); }
	/** What it is about, in a few words (for a check's log): its way of flying, what it is after and how far off that is. */
	FString Doing() const;
	const TCHAR* FlightCue() const;
	double BankRad() const { return FlightStick.BankRad; }
	double GroundClearanceM() const { return LocalSky.GroundM; }
	double AirDensity() const { return LocalSky.Density; }
	/** One of its shots has struck something that can be hurt. */
	void NoteHit() { ++ShotsLanded; }
	int32 ShotsFired = 0;
	int32 ShotsLanded = 0;
	/** Whether it has broken off for good and is running. */
	bool HasFled() const { return bFled; }
	/** A fighter of the pilot's own side (the faction she has joined, or one that trusts her): it goes for whoever is on her tail. */
	bool StandsByPlayer() const;
	/** What it is after now, if anything. */
	const AActor* After() const { return Prey.Get(); }

protected:
	friend struct FRaiderAirRun;
	/** The nearest ship it has cause to fight, and how fast that is going; null for none. */
	AActor* FindPrey(FVector& OutVelocity) const;
	/** The same under a fleet's orders: its given target, else the nearest enemy within its leash. */
	AActor* CommandedPrey(FVector& OutVelocity) const;

	UPROPERTY()
	TObjectPtr<UStaticMeshComponent> Body;

	UPROPERTY()
	TObjectPtr<ASpaceBattle> Battle;

	// Attack: on its prey. Break: away and round again. Evade: under fire, throwing off whoever
	// is shooting. Retire: shields gone and hull going, out of it until they are back (or for good).
	enum class EMode : uint8 { Attack, Break, Evade, Retire };
	int32 Skill = 1;
	double LandedFor = -1.0;   // a dropship: how long it has been down (-1: not yet)
	int32 PressedHits = 0;      // hits lately from a fighter it is not after (enough, and it turns on that one)
	double PressedSince = -100.0;
public:
	/** A dropship that has come down where it was bound. */
	bool HasLanded() const { return LandedFor >= 0.0; }
protected:
	bool bHailed = false;      // has told the pilot it is coming to help
	TWeakObjectPtr<AActor> LastAttacker;
	double HitsLately = 0.0;   // harm taken in the last few seconds
	double PreyHeld = 0.0;     // seconds the present prey has been its prey
	// In a fight between two fighters one has the upper hand at any moment and presses, and the other is on
	// the defensive: whose it is goes by this, thrown afresh every so often, with the better pilot's dice loaded.
	double Edge = 0.5;
	double EdgeClock = 0.0;
	double EvadeTurn = 1.0;
	bool bFled = false;
	bool bHasRetired = false;  // has pulled out of a fight once already: the next time it is hurt it fights on
	EMode Mode = EMode::Attack;
	ESpaceFaction Side = ESpaceFaction::Kites;
	ESpaceCraftRole Role = ESpaceCraftRole::Fighter;
	FVector VelocityCm = FVector::ZeroVector;
	FVector BreakWay = FVector::ForwardVector;
	FVector Bound = FVector::ZeroVector;
	TArray<FVector> Muzzles;
	// For what is drawn about it: the mouths of its engines (its own space, cm; W the radius), the box its shield stands
	// round, and how hard its engines are burning (0 to 1, by how it is being pushed about).
	TArray<FVector4> NozzlesCm;
	FVector ShellMiddleCm = FVector::ZeroVector;
	FVector ShellHalfCm = FVector(600.0, 450.0, 200.0);
	double Burn = 0.4;
	FVector BurnVelocity = FVector::ZeroVector;
	/** Its engines' flames and the smoke of its hurts, said afresh each frame. */
	void ShowEngines(double Dt);
	// Pilot and airframe state are deliberately separate from faction orders.
	void ScanRoute(double Dt);
	void FlyRoute(double Dt, const FVector& Direction, double SpeedCm, const TOptional<FVector>& MatchCm,
		const planet::Vec3d& SharedDeltaMps);
	void FlyLander(double Dt);
	// Defence, and turns at the quarry (SpaceDogfightMind.cpp).
	static bool OldDodge();
	spaceflight::pilot::Scene SceneWith(const AActor* Threat) const;
	void StartDodge(const AActor* Threat);
	bool LinedUp(const AActor* Threat) const;
	const AActor* Menace() const;
	bool MayShoot(const AActor* Threat) const;
	FVector DodgeWay(double Dt, const AActor* Threat, double& SpeedCm);
	FVector PerchWay(const AActor& Quarry, double& SpeedCm) const;
	const TCHAR* DodgeCue() const;
	static void TakeTurns(const TArray<TObjectPtr<ASpaceRaider>>& Wing, const ASpaceShip* Quarry, double Dt);
	friend class ASpaceBattle;
	spaceflight::pilot::Manoeuvre Dodge;
	spaceflight::pilot::Ask DodgeAsk;
	bool bDodging = false;     // this frame's course is the manoeuvre's
	TWeakObjectPtr<const AActor> DodgeFrom; // whom it is getting away from
	double DodgeRest = 0.0;    // not again until this has run out, unless hit
	double LinedUpFor = 0.0;
	bool bWaiting = false;     // others of the wing are on her: up and to the side until there is room
	double TurnFor = 0.0;
	int32 WaitLane = 0;
	FSpaceShipExterior Exterior;
	FSpaceRaiderPilot Flyer;
	spaceflight::pilot::Controls FlightStick;
	spaceflight::pilot::Wing WingState;
	spaceflight::pilot::Sky LocalSky;
	spaceflight::pilot::Approach ApproachPath;
	TWeakObjectPtr<APlanetActor> FlightBody;
	FVector TouchdownCm = FVector::ZeroVector;
	planet::Vec3d Separation;
	double SurfaceRadiusM = 0.0;
	double AheadRadiusM = 0.0;
	double ScanDelay = 0.0;
	double TrafficDelay = 0.0;
	double FormationLane = 0.0;
	int32 PilotSeed = 0;
	TWeakObjectPtr<AActor> Prey;
	FVector PreyVelocity = FVector::ZeroVector;
	double PreyClock = 0.0;
	double ModeClock = 0.0;
	double BurstClock = 0.0;
	double ShotClock = 0.0;
	double SinceHit = 100.0;
	double MaxShield = 60.0;
	double MaxHull = 80.0;
	double ShieldPoints = 60.0;
	double HullPoints = 80.0;
	double DeadFor = 0.0;
	double FarFor = 0.0;
	double Life = 0.0;
	bool bProvoked = false;
	bool bPlayersHit = false;
	bool bRecalled = false;
	EOrder Order = EOrder::Free;
	int32 FollowSeat = 0;
	bool bHome = false;
	int32 Slot = 0;
	FString PilotName;
	TArray<FVector> LaunchPath; // in the mother ship's own space, metres
	double LaunchSpeed = 2.0;   // metres a second along it
	double GearM = 1.25;
	int32 JobId = 0;
	int32 NextMuzzle = 0;
	uint32 Dice = 1;
};

/** A ship of the game's destroyed: the bounty it was wanted for (0 for none), whose it was, and whether the player did it. */
struct FSpaceKill
{
	int32 Job = 0;
	ESpaceFaction Faction = ESpaceFaction::Kites;
	ESpaceCraftRole Role = ESpaceCraftRole::Fighter;
	bool bByPlayer = false;
	int32 Slot = 0;   // an escort's: which of the deck's bays it came from
	FString Pilot;    // and who was flying it
	int32 Fleet = 0;  // the world's fleet it was one of, if any
};

/**
 * A drift of rocks to be mined. Each rock holds a few tonnes of one thing (ferrite mostly, some
 * water ice, now and then lumenite); a mining laser held on it cuts that out, and the rock
 * dwindles as it gives.
 */
UCLASS()
class SPACEGAME_API ASpaceRocks : public AActor
{
	GENERATED_BODY()

public:
	ASpaceRocks();

	/** Scatters Count rocks through a flattened ball RadiusCm across, about where the actor is. */
	void Build(uint32 Seed, double RadiusCm, int32 Count, double IceShare, double RareShare);

	/**
	 * Cuts at the rock that one item of one of this actor's components is. Returns the tonnes
	 * won (nothing if it is spent) and says of what, and how much the rock still holds, 0 to 1.
	 */
	double Cut(const UPrimitiveComponent* Component, int32 Item, double Tonnes, ESpaceGood& OutGood, double& OutLeft);

	int32 NumRocks() const { return Rocks.Num(); }
	/** Where a rock is, for scripts. */
	FVector RockAt(int32 Index) const { return Rocks[Index].AtCm; }
	double RockSizeCm(int32 Index) const { return Rocks[Index].SizeCm; }

private:
	struct FRock
	{
		int32 Shape = 0;
		int32 Item = 0;
		ESpaceGood Good = ESpaceGood::Ferrite;
		double Whole = 1.0; // tonnes when untouched
		double Left = 1.0;
		FVector AtCm = FVector::ZeroVector;
		FQuat Turn = FQuat::Identity;
		double SizeCm = 3000.0;
	};

	UPROPERTY()
	TArray<TObjectPtr<UInstancedStaticMeshComponent>> Shapes;

	TArray<FRock> Rocks;
};

/**
 * Everything of a fight that belongs to no one ship: the shots of the game's own ships in
 * flight, the bursts where shots land and ships die, and the raiders themselves.
 */
UCLASS()
class SPACEGAME_API ASpaceBattle : public AActor
{
	GENERATED_BODY()

public:
	ASpaceBattle();

	virtual void Tick(float DeltaSeconds) override;

	void Build(ASpaceShip* InPlayer);
	ASpaceShip* Player() const { return PlayerShip; }

	/** A shot let fly by someone: where from, how fast and which way (cm/s, through the world), and what it does where it lands. */
	void Fire(AActor* By, const FVector& FromCm, const FVector& VelocityCm, double Damage, double Scale = 1.0);
	/** A blast; Size 1 is a shot landing, 12 a fighter going up, 20 and over a warship. Drift is how fast what it came from was going. */
	void Burst(const FVector& AtCm, double Size, const FVector& DriftCm = FVector::ZeroVector);
	/** What everything that glows and is gone is drawn by. */
	class ASpaceEffects* Effects() const;

	/** Puts raiders somewhere, to come for the player. Job is the bounty they are wanted for, or 0. */
	void SpawnRaiders(const FVector& AboutCm, int32 Count, int32 Job);
	/** Launches one of the player's own fighters from where it stands, to keep station on the player's ship. */
	ASpaceRaider* SpawnEscort(const FTransform& From, int32 Slot, const FString& Pilot, const TArray<FVector>& LaunchPathM);
	/** The player's own fighters that are out. */
	TArray<ASpaceRaider*> Escorts() const;
	/** Puts ships of a faction somewhere. Bound is where haulers make for, or the point fighters keep station about. */
	TArray<ASpaceRaider*> SpawnCraft(const FVector& AboutCm, int32 Count, ESpaceFaction Faction, ESpaceCraftRole Role, const FVector& BoundCm, int32 Fleet = 0);
	/** The ships still flying that are out for the player. */
	TArray<ASpaceRaider*> Raiders() const;
	/** Takes on a craft spawned elsewhere (a warship, a fighter off a carrier's deck), so it is one of those here. */
	void Adopt(ASpaceRaider* Craft) { if (Craft) { Wing.Add(Craft); } }
	/** In a fleet battle, the side the player is on (-1 when there is none). */
	int32 PlayerTeam = -1;
	/**
	 * How the craft out for the player have spent their time, summed over all of them (for the fight check): seconds
	 * attacking, breaking away, evading, retiring; of the attacking, seconds in reach and with the nose on; shots.
	 */
	double Tally[8] = {0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0};
	/** Every ship of the game's still flying, friend or foe. */
	TArray<ASpaceRaider*> Craft() const;
	/** The nearest ship out for the player to a place, and how far, or null. */
	ASpaceRaider* Nearest(const FVector& ToCm, double* OutCm = nullptr) const;
	/** Called by a ship as it dies. */
	void Died(ASpaceRaider* Raider);
	/** Ships shot down while they were out for the player, by anyone, since the beginning. */
	int32 Felled = 0;
	/** Ships destroyed since last asked. */
	TArray<FSpaceKill> TakeKills();

private:
	friend class ASpaceRaider;
	struct FBolt
	{
		FVector AtCm;
		FVector VelocityCm;
		double Damage = 0.0;
		double Age = 0.0;
		double Scale = 1.0; // 1 for a ship's gun; a rifle's shot is a tenth of that
		FLinearColor Colour;
		TWeakObjectPtr<AActor> By;
	};

	UPROPERTY()
	TObjectPtr<USceneComponent> Root;

	bool bBuilt = false;

	UPROPERTY()
	TObjectPtr<ASpaceShip> PlayerShip;

	UPROPERTY()
	TArray<TObjectPtr<ASpaceRaider>> Wing;

	TArray<FBolt> Bolts;
	TArray<FSpaceKill> Kills;
	uint32 Spawned = 0;
};
