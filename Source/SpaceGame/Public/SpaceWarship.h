#pragma once

#include "CoreMinimal.h"
#include "SpaceBattle.h"
#include "SpaceWarship.generated.h"

class UBoxComponent;
class UStaticMeshComponent;

/** The classes of capital ship. Until warships have art of their own they are greybox stand-ins on the models there are:
 *  corvettes and frigates on the Halcyon, destroyers, cruisers and carriers on the Bastion, scaled. */
enum class ESpaceWarshipClass : uint8 { Corvette, Frigate, Destroyer, Cruiser, Carrier, Count };

/** What every warship of a class is. */
struct FSpaceWarshipKind
{
	const TCHAR* Name;
	const TCHAR* Model;     // the ship class whose model and turret mounts it stands in on
	double Scale;
	double Hull;
	double Shield;
	double SpeedMps;
	double TurnDegPerSec;
	int32 MainGuns;         // turrets that hurt capital ships
	int32 PointDefence;     // turrets that track fighters
	double MainRangeM;
	int32 Security;         // who repels boarders, and boards others
	int32 Crew;
	int32 Hangar;           // fighters it carries (0: none)
	static const FSpaceWarshipKind& Of(ESpaceWarshipClass Which);
};

/**
 * A capital ship flown by the game: a corvette, frigate, destroyer, cruiser or carrier of a fleet. It is a craft like a
 * fighter (fighters hunt it, its side's fighters guard it), but flies as a big ship: slowly, turning slowly, keeping
 * its place in its formation and turning its broadside to what it fights. Its turrets work on their own: point defence
 * on fighters near it, main guns on capital ships in range (its captain's target first). Hits beyond its shields hurt
 * its components as well as its hull (engines at the stern, the bridge forward, guns, shields, hangar), and its
 * engineers mend them. A carrier launches fighters from its deck and makes good its losses from its stores. A warship
 * whose engines or shields are gone and whose hull is low is disabled, and may be boarded: a party of the other side's
 * security fights hers aboard, and if they win she is theirs.
 */
UCLASS()
class SPACEGAME_API ASpaceWarship : public ASpaceRaider
{
	GENERATED_BODY()

public:
	ASpaceWarship();

	void LaunchWarship(ASpaceBattle* InBattle, ESpaceWarshipClass InClass, ESpaceFaction InFaction, int32 InTeam, uint32 Seed, const FString& InName);
	virtual void Tick(float DeltaSeconds) override;
	virtual void TakeHit(double Damage, const FVector& AtCm, AActor* By) override;
	virtual FString Title() const override;
	virtual bool IsCapital() const override { return true; }

	ESpaceWarshipClass Class() const { return ShipClass; }
	const FSpaceWarshipKind& Kind() const { return FSpaceWarshipKind::Of(ShipClass); }
	double LengthM() const { return LengthMeters; }
	FString ShipName() const { return Named; }

	// --- components: 0 gone to 1 whole ---
	enum class EPart : uint8 { Engines, Shields, Guns, Hangar, Bridge, Count };
	double Part(EPart Which) const { return Parts[static_cast<int32>(Which)]; }
	/**
	 * A captain's special order (Battlefleet Gothic's): brace for impact (hits do less, her guns slower), all ahead full
	 * (faster, slower to turn), come about (round quicker, slower), lock on (her gunners take their time and shoot
	 * straighter). Each wants a leadership check (the better the captain, the surer); botched, nothing comes of it
	 * for a while. True if it is carried out.
	 */
	enum class ESpecial : uint8 { None, Brace, AllAheadFull, ComeAbout, LockOn, Count };
	bool TrySpecial(ESpecial Which);
	ESpecial SpecialNow() const { return SpecialLeft > 0.0 ? Special : ESpecial::None; }
	double SpecialSecondsLeft() const { return SpecialLeft; }
	bool CanTrySpecial() const { return SpecialLeft <= 0.0 && SpecialRest <= 0.0; }
	static const TCHAR* SpecialName(ESpecial Which);
	/** What the captain would order now, by what is happening to her (the AI's own judgement); None for nothing. */
	ESpecial SpecialWanted() const;
	/** Knocks a component down to a share of itself (a hit there, sabotage, a fire), or mends it up to one. */
	void SetPart(EPart Which, const double Share) { Parts[static_cast<int32>(Which)] = FMath::Clamp(Share, 0.0, 1.0); }
	static const TCHAR* PartName(EPart Which);
	/** What its engineers mend first (the captain's call). */
	EPart RepairFirst = EPart::Engines;
	/** Disabled: engines gone, or shields down and the hull low. It can be boarded. */
	bool IsDisabled() const;
	/** The captain's skill (0..3), and the gunners' and engineers'. */
	int32 CaptainSkill = 1;
	int32 CrewSkill = 1;

	// --- a carrier's deck ---
	int32 FightersAboard() const { return Aboard; }
	int32 FightersSpare() const { return Spare; }
	/** A fighter off its deck, for its side (null if none aboard, or the deck is wrecked). */
	ASpaceRaider* LaunchFighter(int32 Group, uint32 Seed);
	/** A fighter home again and aboard. */
	void TakeAboard() { Aboard = FMath::Min(Aboard + 1, Kind().Hangar); }
	FVector DeckDoorCm() const;

	// --- boarding ---
	int32 SecurityLeft() const { return Security; }
	/**
	 * A boarding party of another side comes across in a boat (CrossSeconds; her point defence may shoot it down), and
	 * fights her people aboard compartment by compartment, from the way in to her bridge. From is the ship they came
	 * from (the survivors go back to her).
	 */
	bool Board(int32 ByTeam, ESpaceFaction ByFaction, int32 Troops, int32 Skill, AActor* From = nullptr, double CrossSeconds = 0.0);
	/** Where a boarding of her stands, in a few words ("the boat crossing", "fighting at her hall door"); empty if none. */
	FString BoardingState() const;
	/** How her people stand against boarders (her captain's call, by the odds): each doorway held, a counter-attack, a last stand at the bridge. */
	enum class EDefence : uint8 { HoldDoors, CounterAttack, LastStand };
	EDefence Defence = EDefence::HoldDoors;
	/** What came of the last boarding of her (for whoever sent it). */
	struct FBoardingResult
	{
		TWeakObjectPtr<AActor> From;
		int32 Sent = 0;
		int32 Survivors = 0;  // of the party, on their feet at the end (taken her: aboard her; thrown back: back to their ship)
		int32 Captives = 0;   // her people taken, if she was taken
		bool bTaken = false;
		bool bScuttled = false;
		bool bBoatLost = false;
		bool bOver = false;
	};
	const FBoardingResult& LastBoarding() const { return Result; }
	/** Lines for the battle's messages from the boarding aboard her, since last asked. */
	TArray<FString> TakeBoardingNews() { TArray<FString> Out = MoveTemp(BoardingNews); BoardingNews.Reset(); return Out; }
	/** Taken by a party that fought through her on foot: hers to the side that took her, with them as her security. */
	void StruckTo(int32 Team, ESpaceFaction Faction, int32 Survivors, int32 Captives);
	/**
	 * Her captain strikes her colours to another side (no fight aboard: beaten, or told to and seeing no way out): her
	 * people prisoners, a prize crew from the side she struck to aboard, and hers to that side.
	 */
	void StrikeColours(int32 Team, ESpaceFaction Faction);
	bool HasStruck() const { return bStruck; }
	/** Whether her captain would strike now, told to by the other side: by how beaten she is, her group's nerve (0..100), and the odds about her (theirs to hers). */
	double StrikeChance(double Nerve, double Odds) const;
	/** Some of her own security back from boarding another. */
	void ReturnSecurity(const int32 Count) { Security += FMath::Max(Count, 0); }
	bool IsBeingBoarded() const { return Boarders > 0 || bBoardedOnFoot; }
	/** Being fought through on foot by a party the player leads (she is out of the battle's reckoning while it lasts). */
	bool bBoardedOnFoot = false;
	int32 BoardersLeft() const { return Boarders; }
	double DefendersLeft() const { return Defenders; }
	/** Who would stand against boarders: her security, and her crew at a quarter. */
	double DefenceStrength() const { return (Security + Kind().Crew * 0.25) * (1.0 + 0.25 * CrewSkill) * 1.15; }
	/** Taken by boarders since it was last asked (the side that took it); -1 if not. */
	int32 TakeCaptured() { const int32 Out = CapturedBy; CapturedBy = -1; return Out; }
	/** Sends some of its own security away to board another (they are gone from here). */
	int32 SendSecurity(int32 Count) { const int32 Sent = FMath::Clamp(Count, 0, Security); Security -= Sent; return Sent; }

private:
	struct FTurret
	{
		FVector MountM = FVector::ZeroVector;   // ship space, metres (scaled)
		FVector Up = FVector::UpVector;
		FVector Forward = FVector::ForwardVector;
		bool bPointDefence = false;
		double Clock = 0.0;
		FVector2D Aim = FVector2D::ZeroVector;
		UStaticMeshComponent* Base = nullptr;
		UStaticMeshComponent* Guns = nullptr;
	};
	void BuildTurrets(const struct FSpaceShipClass& Model);
	void TickTurrets(double Dt);
	void TickHelm(double Dt);
	void TickBoarding(double Dt);
	AActor* TurretTarget(const FTurret& Turret, FVector& OutAimCm) const;
	FVector Lead(const AActor* Target, const FVector& FromCm, double BoltCm) const;

	UPROPERTY()
	TObjectPtr<UBoxComponent> HitBox;
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> TurretMeshes;

	ESpaceWarshipClass ShipClass = ESpaceWarshipClass::Corvette;
	// Going up: she breaks up over a few seconds (fires along her, then the blast that ends her) before she is gone.
	bool bGone = false;
	double BreakClock = 0.0;
	FString Named;
	double LengthMeters = 48.0;
	double Parts[static_cast<int32>(EPart::Count)] = {1.0, 1.0, 1.0, 1.0, 1.0};
	TArray<FTurret> Turrets;
	FVector TurretPivotM = FVector::ZeroVector;
	TArray<FVector> TurretMuzzlesM;
	double TurretScale = 1.0;
	FVector DoorM = FVector::ZeroVector;
	/** Her model's gear and ramp, carried folded. */
	UPROPERTY()
	TArray<TObjectPtr<UStaticMeshComponent>> Stowed;
	FVector DoorOut = FVector::ForwardVector;
	int32 Aboard = 0;
	int32 Spare = 0;
	double DeckClock = 0.0;
	double MendClock = 0.0;
	int32 Security = 6;
	int32 Boarders = 0;
	int32 BoardersStart = 0;
	double BoardersShot = 0.0;   // (casualties among them still to be counted whole)
	double DefendersStart = 0.0;
	double DoorLosses = 0.0;     // what her people have lost holding the doorway now fought over
	double BoatLeft = 0.0;       // seconds before the party is across
	int32 BoardRoom = -1;        // the compartment whose far side the boarders have reached
	int32 BoardPass = -1;        // the doorway they are fighting through
	bool bScuttleWeighed = false;
	ESpecial Special = ESpecial::None;
	double SpecialLeft = 0.0;   // seconds the special order now in hand lasts yet
	double SpecialRest = 0.0;   // seconds before another can be tried
	TArray<FString> SpecialNews;
public:
	TArray<FString> TakeSpecialNews() { TArray<FString> Out = MoveTemp(SpecialNews); SpecialNews.Reset(); return Out; }
private:
	TArray<FString> BoardingNews;
	FBoardingResult Result;
	void EndBoarding(bool bTaken);
	int32 BoardingTeam = -1;
	ESpaceFaction BoardingFaction = ESpaceFaction::None;
	int32 BoarderSkill = 1;
	double Defenders = 0.0;
	double BoardClock = 0.0;
	int32 CapturedBy = -1;
	bool bStruck = false;
	double AngularDeg = 0.0;
};
