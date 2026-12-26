#include "SpaceBattle.h"

#include "SpaceFightCharge.h"
#include "SpaceGameMode.h"
#include "SpaceShipSystems.h"
#include "Misc/PackageName.h"
#include "Misc/Paths.h"

#include "Components/InstancedStaticMeshComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/Texture2D.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "SpaceEffects.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceWyvernLift.h"
#include "PlanetActor.h"

namespace
{
	constexpr double BoltSpeedCm = 150000.0; // a raider's shot: 1.5 km a second on top of its own speed
	constexpr double BoltSeconds = 2.2;
	constexpr double BurstSeconds = 0.4;

	uint32 Next(uint32& Dice)
	{
		Dice ^= Dice << 13;
		Dice ^= Dice >> 17;
		Dice ^= Dice << 5;
		return Dice;
	}

	double Unit(uint32& Dice)
	{
		return (Next(Dice) % 100000) / 100000.0;
	}

	FVector AnyWay(uint32& Dice)
	{
		const double Z = Unit(Dice) * 2.0 - 1.0;
		const double A = Unit(Dice) * UE_TWO_PI;
		const double R = FMath::Sqrt(FMath::Max(1.0 - Z * Z, 0.0));
		return FVector(R * FMath::Cos(A), R * FMath::Sin(A), Z);
	}

	FVector ClearSpawnPoint(const ASpaceGameMode* Game, const FVector& Requested)
	{
		if (const APlanetActor* Planet = Game ? Game->BodyAt(Requested) : nullptr)
		{
			const double Distance = FVector::Dist(Requested, Planet->GetActorLocation()) * .01;
			if (Distance - Planet->Terrain().radiusM() < 12000.)
			{
				const FVector Up = Planet->UpAt(Requested);
				const double ClearanceCm = FVector::DotProduct(Requested - Planet->GroundUnder(Requested), Up);
				return Requested + Up * FMath::Max(0.0, 27500.0 - ClearanceCm);
			}
		}
		return Requested;
	}
}

// --- the raider -------------------------------------------------------------------------------

ASpaceRaider::ASpaceRaider()
{
	PrimaryActorTick.bCanEverTick = true;
	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetMobility(EComponentMobility::Movable);
	Body->SetCollisionProfileName(TEXT("BlockAll"));
	Body->SetCanEverAffectNavigation(false);
	USceneComponent* Frame = CreateDefaultSubobject<USceneComponent>(TEXT("Frame"));
	Frame->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Frame);
	Body->SetupAttachment(Frame);
	// (The model's nose is along its own +Y.)
	Body->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
}

void ASpaceRaider::Launch(ASpaceBattle* InBattle, const int32 InJob, const uint32 Seed, const ESpaceFaction InFaction, const ESpaceCraftRole InRole, const FVector& BoundCm)
{
	Battle = InBattle;
	// Sample the leader at a consistent instant throughout a join and a
	// turn, even at orbital speeds where a frame exceeds the wing spacing.
	if (Battle && Battle->Player())
	{
		AddTickPrerequisiteActor(Battle->Player());
	}
	JobId = InJob;
	Side = InFaction;
	Role = InRole;
	Bound = BoundCm.IsNearlyZero() ? GetActorLocation() : BoundCm;
	Dice = Seed * 747796405u + 2891336453u;
	// Who is flying: raiders are a mixed lot, a navy's pilots are trained, and whoever has a bounty on them earned it.
	Skill = Side == ESpaceFaction::Kites ? static_cast<int32>(Seed % 3) + (InJob > 0 ? 1 : 0) : Side == ESpaceFaction::Concord ? 1 + static_cast<int32>(Seed % 3) : 1 + static_cast<int32>(Seed % 2);
	Skill = FMath::Clamp(Skill, 0, 3);
	PilotSeed = static_cast<int32>(Seed % 4096u);
	FormationLane = (PilotSeed % 2 == 0 ? 1.0 : -1.0) * (0.68 + 0.08 * ((PilotSeed / 2) % 5));
	// Preserve the encounter's original shields and durability. A dropship
	// needs the cargo deck of a courier when it puts its passengers down.
	SpaceShips::LoadBuilt();
	const FSpaceShipClass& Stats = SpaceShips::Class(Role != ESpaceCraftRole::Hauler && SpaceShips::Has(TEXT("shrike")) ? TEXT("shrike") : TEXT("wyvern"));
	const bool bCourier = Role == ESpaceCraftRole::Hauler || Role == ESpaceCraftRole::Lander;
	const FString Modern = bCourier ? TEXT("wyvern_v7") : TEXT("shrike_v7");
	FString Resolved;
	const bool bModern = !IsCapital() && SpaceShips::Has(Modern)
		&& SpaceShips::ResolveHullStaticMeshObjectPath(SpaceShips::Class(Modern), Resolved)
		&& Resolved.StartsWith(TEXT("/Game/Art/Ships/V7/"));
	const FSpaceShipClass& Kind = bModern ? SpaceShips::Class(Modern)
		: bCourier ? SpaceShips::Class(TEXT("wyvern")) : Stats;
	if (!bModern)
	{
		Resolved = Kind.Mesh + TEXT(".") + FPaths::GetBaseFilename(Kind.Mesh);
	}
	Body->SetStaticMesh(FSpaceShipExterior::ResolveHull(Resolved));
	Body->SetRelativeRotation(bModern ? FRotator::ZeroRotator : FRotator(0.0, -90.0, 0.0));
	Body->EmptyOverrideMaterials();
	Exterior.Build(*Body, Kind, FPackageName::ObjectPathToPackageName(Resolved), Side, bModern && FSpaceRaiderPilot::Wanted(), Role == ESpaceCraftRole::Lander);
	if (bModern) { Flyer.Seat(*Body, Kind, Side, PilotSeed); }
	Muzzles = Kind.Muzzles;
	NozzlesCm.Reset();
	for (const FVector4& Each : Kind.NozzlesM)
	{
		NozzlesCm.Add(Each * 100.0);
	}
	ShellMiddleCm = Kind.HullMiddleM * 100.0;
	ShellHalfCm = Kind.HullHalfM * 100.0;
	MaxShield = ShieldPoints = Stats.ShieldPoints * 0.75;
	MaxHull = HullPoints = Stats.HullPoints * (Role == ESpaceCraftRole::Hauler ? 1.0 : 1.1);
	GearM = Kind.GearM;
	// In its faction's colours.
	static const FLinearColor Hulls[] = {FLinearColor(0.10f, 0.14f, 0.22f), FLinearColor(0.40f, 0.40f, 0.38f), FLinearColor(0.15f, 0.21f, 0.11f), FLinearColor(0.20f, 0.13f, 0.09f),
		FLinearColor(0.035f, 0.03f, 0.032f)};
	static const FLinearColor Accents[] = {FLinearColor(0.08f, 0.3f, 0.85f), FLinearColor(0.8f, 0.55f, 0.04f), FLinearColor(0.55f, 0.48f, 0.18f), FLinearColor(0.75f, 0.28f, 0.04f),
		FLinearColor(0.45f, 0.012f, 0.01f)};
	const int32 Colours = FMath::Clamp(static_cast<int32>(Side), 0, 4);
	if (Role == ESpaceCraftRole::Escort)
	{
		// One of the player's own: left in the paint she was built in.
		ModeClock = 1.0;
		return;
	}
	const auto Paint = [this](const TCHAR* Part, const FLinearColor& Colour)
	{
		const int32 Index = Body->GetMaterialIndex(FName(Part));
		UMaterialInterface* Plain = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Planet/M_Prop.M_Prop"));
		if (Index != INDEX_NONE && Plain)
		{
			UMaterialInstanceDynamic* Look = UMaterialInstanceDynamic::Create(Plain, this);
			Look->SetVectorParameterValue(TEXT("Color"), Colour);
			Body->SetMaterial(Index, Look);
		}
	};
	if (!bModern)
	{
		Paint(TEXT("hull_primary"), Hulls[Colours]);
		Paint(TEXT("hull_accent"), Accents[Colours]);
	}
	ModeClock = 1.0 + Unit(Dice) * 2.0;
}

void ASpaceRaider::SetEscort(const int32 InSlot, const FString& InPilot, const TArray<FVector>& LaunchPathM)
{
	Slot = InSlot;
	PilotName = InPilot;
	LaunchPath = LaunchPathM;
}

bool ASpaceRaider::IsHostile() const
{
	if (Role == ESpaceCraftRole::Escort || bFled)
	{
		return false; // (one that has broken off and is running is out of the fight)
	}
	// In a fleet battle the player is on a side: the other side's ships are out for her.
	if (Command.bActive && Battle && Battle->PlayerTeam >= 0 && Command.Team >= 0)
	{
		return Command.Team != Battle->PlayerTeam;
	}
	if (bProvoked)
	{
		return true;
	}
	const ASpaceGameMode* Game = GetWorld() ? GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	// (Haulers fight nobody; anyone wanted for a bounty has it coming.)
	return Role == ESpaceCraftRole::Fighter && (JobId != 0 || !Game || Game->Politics().AttacksOnSight(Side));
}

FString ASpaceRaider::Doing() const
{
	static const TCHAR* Modes[] = {TEXT("attacking"), TEXT("breaking away"), TEXT("evading"), TEXT("retiring")};
	const AActor* After = Prey.Get();
	const ASpaceRaider* Craft = Cast<ASpaceRaider>(After);
	return FString::Printf(TEXT("%s %s at %.0f m, nose %.0f deg off it, %.0f m/s, grade %d, %d guns, %d shots of %d landed, shield %.0f%% hull %.0f%%"), Modes[static_cast<int32>(Mode)],
		!After ? TEXT("nothing") : Craft ? *Craft->Title() : TEXT("the player"), After ? FVector::Dist(After->GetActorLocation(), GetActorLocation()) / 100.0 : 0.0,
		After ? FMath::RadiansToDegrees(FMath::Acos(FVector::DotProduct(GetActorForwardVector(), (After->GetActorLocation() - GetActorLocation()).GetSafeNormal()))) : 0.0, VelocityCm.Size() / 100.0, Skill,
		Muzzles.Num(), ShotsLanded, ShotsFired, ShieldShare() * 100.0, HullShare() * 100.0);
}

AActor* ASpaceRaider::CommandedPrey(FVector& OutVelocity) const
{
	if (Command.Stance == EStance::HoldFire || Command.bRecall)
	{
		return nullptr;
	}
	// One of the player's own: whatever the captain has locked comes first, as it always has.
	if (Role == ESpaceCraftRole::Escort && !bRecalled)
	{
		const ASpaceShip* Mother = Battle->Player();
		ASpaceRaider* Marked = Mother ? Mother->LockedRaider() : nullptr;
		if (Marked && Marked->IsAlive() && !Marked->HasFled() && IsFoe(Marked) && FVector::Dist(Marked->GetActorLocation(), Mother->GetActorLocation()) < 900000.0)
		{
			OutVelocity = Marked->Velocity();
			return Marked;
		}
	}
	const FVector Here = GetActorLocation();
	const AActor* Guarded = Command.Guard.Get();
	const FVector Anchor = Guarded ? Guarded->GetActorLocation() : Command.StationCm;
	const double Leash = Command.LeashCm * (Command.Stance == EStance::Evasive ? 0.5 : Command.Stance == EStance::Aggressive ? 1.6 : 1.0);
	// The target it has been given, while it lives (and, unless it was told to press home, while it is in reach).
	if (AActor* Given = Command.Target.Get())
	{
		const ASpaceRaider* Craft = Cast<ASpaceRaider>(Given);
		const bool bLives = !Craft || (Craft->IsAlive() && !Craft->HasFled());
		if (bLives && (Command.Stance == EStance::Aggressive || FVector::Dist(Given->GetActorLocation(), Anchor) < Leash * 1.5))
		{
			OutVelocity = Craft ? Craft->Velocity() : FVector::ZeroVector;
			if (const ASpaceShip* Flown = Cast<ASpaceShip>(Given))
			{
				OutVelocity = Flown->Velocity();
			}
			return Given;
		}
	}
	// Else the nearest enemy in reach of its place: first whatever is after what it guards, or after it; a fighter on a
	// strike goes for capital ships before fighters, any other fighter the other way about.
	AActor* Best = nullptr;
	double BestScore = 1.0e18;
	for (ASpaceRaider* Other : Battle->Craft())
	{
		if (!Other->IsAlive() || Other->HasFled() || !IsFoe(Other) || FVector::Dist(Other->GetActorLocation(), Anchor) > Leash)
		{
			continue;
		}
		double Score = FVector::Dist(Other->GetActorLocation(), Here);
		Score *= Guarded && Other->After() == Guarded ? 0.4 : 1.0;
		Score *= Other->After() == this ? 0.6 : 1.0;
		if (!IsCapital())
		{
			Score *= Other->IsCapital() == Command.bPreferCapitals ? 1.0 : 2.5;
		}
		if (Score < BestScore)
		{
			Best = Other;
			BestScore = Score;
			OutVelocity = Other->Velocity();
		}
	}
	// The player's ship, if she is on the other side.
	ASpaceShip* Player = Battle->Player();
	if (Player && Player->HasPilotAboard() && !Player->IsWrecked() && IsFoeOfPlayer())
	{
		const double Far = FVector::Dist(Player->GetActorLocation(), Here);
		const double Seen = Player->SeenAtM() * 100.0 * (Prey.Get() == Player ? 1.6 : 1.0);
		if (FVector::Dist(Player->GetActorLocation(), Anchor) < Leash && (Far < Seen || LastAttacker.Get() == Player) && Far * (Guarded && Player == Guarded ? 0.4 : 1.0) < BestScore)
		{
			Best = Player;
			OutVelocity = Player->Velocity();
		}
	}
	return Best;
}

void ASpaceRaider::SetOrder(const EOrder InOrder, const int32 InSeat)
{
	if (Order != InOrder)
	{
		PreyClock = 0.0;
	}
	if (InOrder == EOrder::Hold && Order != EOrder::Hold)
	{
		Bound = GetActorLocation();
	}
	Order = InOrder;
	FollowSeat = InSeat;
}

FString ASpaceRaider::Title() const
{
	if (Role == ESpaceCraftRole::Escort)
	{
		return PilotName.IsEmpty() ? FString(TEXT("Your fighter")) : PilotName;
	}
	if (!Callsign.IsEmpty())
	{
		return Callsign;
	}
	const TCHAR* Whose = FSpaceFactions::Info(Side).Short;
	return Side == ESpaceFaction::Kites ? FString(Role == ESpaceCraftRole::Lander ? TEXT("Red Kite dropship") : TEXT("Red Kite raider"))
		: FString::Printf(TEXT("%s %s"), Whose, Role == ESpaceCraftRole::Hauler ? TEXT("hauler") : Role == ESpaceCraftRole::Lander ? TEXT("dropship") : TEXT("patrol"));
}

int32 ASpaceRaider::TeamIn() const
{
	if (Command.bActive && Command.Team >= 0)
	{
		return Command.Team;
	}
	// (The player's own fighters are on the player's side of any engagement there is, flown as they are.)
	return Role == ESpaceCraftRole::Escort && Battle && Battle->PlayerTeam >= 0 ? Battle->PlayerTeam : -1;
}

void ASpaceRaider::BreakOff()
{
	Command = FCommand();
	Mode = EMode::Retire;
	ModeClock = 30.0;
	bFled = true;
	bHasRetired = true;
}

bool ASpaceRaider::IsFoe(const ASpaceRaider* Other) const
{
	if (!Other || Other == this)
	{
		return false;
	}
	const int32 Mine = TeamIn();
	const int32 Theirs = Other->TeamIn();
	if (Mine >= 0 && Theirs >= 0)
	{
		return Mine != Theirs;
	}
	const ASpaceGameMode* Game = GetWorld() ? GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	return Game && Game->Politics().AtOdds(Side, Other->Faction());
}

bool ASpaceRaider::IsFoeOfPlayer() const
{
	return IsHostile();
}

bool ASpaceRaider::StandsByPlayer() const
{
	if (Command.bActive && Battle && Battle->PlayerTeam >= 0 && Command.Team >= 0)
	{
		return Command.Team == Battle->PlayerTeam && Role == ESpaceCraftRole::Fighter && !bProvoked;
	}
	// A fighter of the faction the pilot has joined, or of one that trusts her: and not one she has fired on.
	const ASpaceGameMode* Game = GetWorld() ? GetWorld()->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	return Game && Role == ESpaceCraftRole::Fighter && Side < ESpaceFaction::Count && Side != ESpaceFaction::Kites && !bProvoked
		&& (Game->Politics().Member() == Side || Game->Politics().Tier(Side) >= ESpaceStanding::Trusted);
}

AActor* ASpaceRaider::FindPrey(FVector& OutVelocity) const
{
	if (Role == ESpaceCraftRole::Hauler || Role == ESpaceCraftRole::Lander || !Battle)
	{
		return nullptr;
	}
	if (Command.bActive)
	{
		return CommandedPrey(OutVelocity);
	}
	const FVector Here = GetActorLocation();
	AActor* Best = nullptr;
	double BestCm = 4.0e6; // nothing more than forty kilometres off is its business
	if (Role == ESpaceCraftRole::Escort || Order == EOrder::Follow)
	{
		// The player's own: what the captain has locked, first; else whatever is out for the player,
		// within reach of the ship it guards, and not all of them on the same one.
		BestCm = 2.5e6;
		const ASpaceShip* Mother = Battle->Player();
		ASpaceRaider* Marked = Mother ? Mother->LockedRaider() : nullptr;
		if (Marked && Marked->IsAlive() && Marked->IsHostile() && !bRecalled && FVector::Dist(Marked->GetActorLocation(), Mother->GetActorLocation()) < 900000.0)
		{
			OutVelocity = Marked->Velocity();
			return Marked;
		}
		for (ASpaceRaider* Other : Battle->Raiders())
		{
			double Far = FVector::Dist(Other->GetActorLocation(), Here);
			// (Nothing is chased further than seven kilometres from the ship they are there to guard.)
			if (Far >= BestCm || (Mother && FVector::Dist(Other->GetActorLocation(), Mother->GetActorLocation()) > 700000.0))
			{
				continue;
			}
			for (const ASpaceRaider* Friend : Battle->Escorts())
			{
				Far *= Friend != this && Friend->Prey.Get() == Other ? 1.5 : 1.0;
			}
			// (Whoever is on the captain's own tail comes first, by a long way: that is what a wingman is for.)
			Far *= Other->Prey.Get() == Mother ? 0.3 : 1.0;
			if (Far < BestCm)
			{
				Best = Other;
				BestCm = Far;
				OutVelocity = Other->Velocity();
			}
		}
		return bRecalled ? nullptr : Best;
	}
	ASpaceShip* Player = Battle->Player();
	if (Player && Player->HasPilotAboard() && !Player->IsWrecked() && IsHostile())
	{
		const double Far = FVector::Dist(Player->GetActorLocation(), Here);
		// Only as far as she can be made out (running dark, a third as far as lit), and once on her a good way further;
		// a ship she has fired on knows where she is. Those out hunting her (job -1) look for her however far, but must
		// still make her out. (A ship wanted for a bounty comes for the one who took it from however far.)
		const double SeenCm = Player->SeenAtM() * 100.0 * (Prey.Get() == Player ? 1.6 : 1.0);
		const bool bSees = Far < SeenCm || bProvoked || LastAttacker.Get() == Player;
		if ((Far < BestCm && bSees) || (JobId < 0 && bSees) || JobId > 0)
		{
			Best = Player;
			BestCm = Far;
			OutVelocity = Player->Velocity();
		}
	}
	const ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	const bool bStandsBy = StandsByPlayer();
	for (ASpaceRaider* Other : Battle->Craft())
	{
		// (The player's own fighters are fair game to whoever is out for the player.)
		// (Raiders and the independents they prey on are always each other's business.)
		const bool bPrey = (Side == ESpaceFaction::Kites && Other->Faction() == ESpaceFaction::None) || (Side == ESpaceFaction::None && Other->Faction() == ESpaceFaction::Kites);
		bool bFoe = Other->Part() == ESpaceCraftRole::Escort ? IsHostile() : (Game && Game->Politics().AtOdds(Side, Other->Faction())) || bPrey;
		// One of their own with someone on her tail: that one is their business too, whoever it flies for.
		const bool bOnHerTail = bStandsBy && Player && Other->Part() != ESpaceCraftRole::Escort && Other->Faction() != Side && Other->Prey.Get() == Player && Other->IsHostile();
		bFoe = bFoe || bOnHerTail;
		if (Other == this || !bFoe)
		{
			continue;
		}
		double Far = FVector::Dist(Other->GetActorLocation(), Here);
		if (Far >= BestCm)
		{
			continue;
		}
		// The player's ship is the prize: one of her fighters is turned on only if it is nearer by a good way, or has hit them.
		if (Other->Part() == ESpaceCraftRole::Escort && LastAttacker.Get() != Other)
		{
			Far *= 2.0;
		}
		// (Whoever is after one of their own comes before the rest.)
		Far *= bOnHerTail ? 0.45 : 1.0;
		// Not the one all its friends are already on; and whoever is after one of its own haulers before the rest.
		for (const ASpaceRaider* Friend : Battle->Craft())
		{
			Far *= Friend != this && Friend->Side == Side && Friend->Prey.Get() == Other ? 1.4 : 1.0;
		}
		if (const ASpaceRaider* Theirs = Cast<ASpaceRaider>(Other->Prey.Get()))
		{
			Far *= Theirs->Side == Side && Theirs->Role == ESpaceCraftRole::Hauler ? 0.6 : 1.0;
		}
		if (Far < BestCm)
		{
			Best = Other;
			BestCm = Far;
			OutVelocity = Other->Velocity();
		}
	}
	// Told to hold: only what comes near where it holds is its business.
	if (Order == EOrder::Hold && Best && FVector::Dist(Best->GetActorLocation(), Bound) > 800000.0 && LastAttacker.Get() != Best)
	{
		return nullptr;
	}
	return Best;
}

void ASpaceRaider::TakeHit(const double Damage, const FVector& AtCm, AActor* By)
{
	if (!IsAlive())
	{
		return;
	}
	SinceHit = 0.0;
	bPlayersHit = Battle && By && By == Battle->Player();
	if (Role == ESpaceCraftRole::Escort)
	{
		bPlayersHit = false; // a stray shot from one's own side is only that
	}
	else if (bPlayersHit && !IsHostile())
	{
		// Fired on by someone it had no quarrel with: it has one now, and so do its people.
		bProvoked = true;
		if (ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>())
		{
			Game->Politics().Attacked(Side);
			Game->Announce(Game->Politics().TakeNews());
			Game->Announce(FString::Printf(TEXT("YOU HAVE FIRED ON A %s"), *Title().ToUpper()));
		}
	}
	else if (bPlayersHit)
	{
		bProvoked = true;
	}
	// (One fighter's guns on another tell: they are built to kill each other, and whoever is being hit
	// has lost the upper hand in the fight between them.)
	const ASpaceRaider* Shooter = Cast<ASpaceRaider>(By);
	const double Harm = Shooter ? Damage * 1.8 : Damage;
	if (Shooter && Shooter->Prey.Get() == this)
	{
		Edge -= 0.06;
	}
	// Shot at again and again by a fighter it is not after: it turns on that one (a pilot worth the name does not
	// let someone sit on their tail while they chase another).
	if (Shooter && !Shooter->IsCapital() && Prey.Get() != By && Role == ESpaceCraftRole::Fighter && Skill >= 1 && Shooter->IsAlive())
	{
		PressedHits = Life - PressedSince < 6.0 ? PressedHits + 1 : 1;
		PressedSince = PressedHits == 1 ? Life : PressedSince;
		if (PressedHits >= 3)
		{
			Prey = By;
			PreyClock = 4.0;
			PreyHeld = 0.0;
			PressedHits = 0;
			Mode = Mode == EMode::Retire ? Mode : EMode::Attack;
		}
	}
	const double Soaked = FMath::Min(ShieldPoints, Harm);
	ShieldPoints -= Soaked;
	HullPoints -= Harm - Soaked;
	if (Battle)
	{
		// On the shield, a flare of it where it was struck; through to the hull, fire and sparks.
		if (Soaked >= Harm * 0.5)
		{
			if (ASpaceEffects* Show = Battle->Effects())
			{
				Show->ShieldFlare(this, ShellMiddleCm, ShellHalfCm, AtCm, 0.6 + Harm / 20.0);
			}
		}
		else
		{
			Battle->Burst(AtCm, 2.2, VelocityCm);
		}
	}
	// Under fire: once it has taken enough to notice, it throws itself about to spoil the other's aim.
	if (Role != ESpaceCraftRole::Escort || !Battle || By != Battle->Player()) { LastAttacker = By; } // (a stray shot of her own is no quarrel)
	HitsLately += Damage;
	if (Role != ESpaceCraftRole::Hauler && Skill >= 1 && (Mode == EMode::Attack || Mode == EMode::Break) && HitsLately > 34.0 - 3.0 * Skill + 8.0 * Unit(Dice))
	{
		Mode = EMode::Evade;
		ModeClock = 0.8 + Unit(Dice) * 0.6 + 0.25 * Skill;
		EvadeTurn = Unit(Dice) < 0.5 ? 1.0 : -1.0;
		HitsLately = 0.0;
		if (!OldDodge())
		{
			StartDodge(By);
			ModeClock = Dodge.Duration;
		}
	}
	if (HullPoints <= 0.0)
	{
		HullPoints = 0.0;
		if (Battle)
		{
			Battle->Burst(GetActorLocation(), 14.0, VelocityCm);
			Battle->Burst(GetActorLocation() + GetActorForwardVector() * 500.0, 8.0, VelocityCm);
			Battle->Burst(GetActorLocation() - GetActorForwardVector() * 600.0 + GetActorRightVector() * 300.0, 9.0, VelocityCm);
			if (ASpaceEffects* Show = Battle->Effects())
			{
				// (And what is left of it, tumbling on the way it was going.)
				Show->Wreck(GetActorLocation(), VelocityCm, ShellHalfCm.X * 2.0, 9);
			}
			Battle->Died(this);
		}
		Body->SetVisibility(false, true);
		Body->SetCollisionEnabled(ECollisionEnabled::NoCollision);
	}
}

void ASpaceRaider::ShowEngines(const double Dt)
{
	ASpaceEffects* Show = Battle ? Battle->Effects() : nullptr;
	if (!Show || Dt <= 0.0)
	{
		return;
	}
	// How hard they burn: by how hard it is being pushed about (a ship holding its course and speed burns low).
	const double Push = (VelocityCm - BurnVelocity).Size() / Dt;
	BurnVelocity = VelocityCm;
	Burn = FMath::FInterpTo(Burn, FMath::Clamp(0.3 + Push / (IsCapital() ? 900.0 : 4500.0), 0.3, 1.0), Dt, 3.0);
	const FTransform Frame = GetActorTransform();
	const FVector Back = -GetActorForwardVector();
	const FLinearColor Flame = Side == ESpaceFaction::Kites ? FLinearColor(121000.f, 32000.f, 9700.f)
		: Role == ESpaceCraftRole::Escort ? FLinearColor(19000.f, 124000.f, 145000.f)
		: FLinearColor(25500.f, 72000.f, 158000.f);
	const double Thrust = Role == ESpaceCraftRole::Lander
		? (LandedFor < 0.0 ? FMath::Clamp(VelocityCm.Size() / 30000.0, 0., .64) : FMath::SmoothStep(14.0, 17.0, LandedFor)) : Burn;
	const auto* Freighter = Exterior.LiftDrives();
	const bool bDrawLegacy = !Freighter || !Freighter->HasExhaust();
	for (const FVector4& Each : NozzlesCm)
	{
		if (bDrawLegacy && Thrust > .01)
		{
			Show->Plume(Frame.TransformPositionNoScale(FVector(Each.X, Each.Y, Each.Z)), Back, Each.W, Thrust, Flame);
		}
	}
	// Badly hurt, it trails fire and sparks from where it was holed.
	if (HullPoints < MaxHull * 0.5 && FMath::FRand() < Dt * 14.0 * (1.0 - HullPoints / FMath::Max(MaxHull * 0.5, 1.0)))
	{
		const FVector From = Frame.TransformPositionNoScale(ShellMiddleCm + FVector(FMath::FRandRange(-0.5, 0.2) * ShellHalfCm.X, FMath::FRandRange(-0.5, 0.5) * ShellHalfCm.Y, FMath::FRandRange(0.0, 0.6) * ShellHalfCm.Z));
		Show->Burst(From, IsCapital() ? 2.2 : 0.7, VelocityCm * 0.97);
	}
}

void ASpaceRaider::Tick(const float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	const double Dt = DeltaSeconds;
	if (!IsAlive())
	{
		DeadFor += Dt;
		if (DeadFor > 3.0)
		{
			Destroy();
		}
		return;
	}
	SinceHit += Dt;
	Life += Dt;
	Flyer.Look(Prey.Get(), Dt);
	HitsLately = FMath::Max(HitsLately - 6.0 * Dt, 0.0);
	// Shields gone and the hull going: out of it, until the shields are back. A green raider keeps going.
	// (Only the seasoned know to do it and come back; a green or middling raider, hurt that badly, is gone; the rest fight on.)
	const bool bRuns = Side == ESpaceFaction::Kites && Skill <= 1 && JobId <= 0 && Role == ESpaceCraftRole::Fighter;
	// (One of the player's own always knows to: back toward the ship they guard, where there is help.)
	const bool bOurs = Role == ESpaceCraftRole::Escort;
	if (Role != ESpaceCraftRole::Hauler && Mode != EMode::Retire && !bHasRetired && (Skill >= 2 || bRuns || bOurs) && ShieldPoints <= 1.0
		&& HullPoints < MaxHull * (bRuns ? 0.3 : bOurs ? 0.6 : 0.4 - 0.05 * Skill) && SinceHit < 4.0 && LaunchPath.Num() <= 1)
	{
		Mode = EMode::Retire;
		ModeClock = 9.0 + Unit(Dice) * 5.0;
		bFled = bRuns;
		bHasRetired = true;
		if (ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>(); Game && IsHostile() && bPlayersHit)
		{
			Game->Announce(bFled ? TEXT("A RAIDER BREAKS OFF AND RUNS") : TEXT("ONE OF THEM IS BREAKING OFF: SHIELDS DOWN"));
		}
	}
	if (SinceHit > 5.0)
	{
		ShieldPoints = FMath::Min(MaxShield, ShieldPoints + 4.0 * Dt);
	}
	const FVector Here = GetActorLocation();
	// Left far behind by the player, with no bounty on it, it goes about its business unseen.
	if (const ASpaceShip* Player = Battle ? Battle->Player() : nullptr)
	{
		FarFor = FVector::Dist(Player->GetActorLocation(), Here) > 1.2e7 ? FarFor + Dt : 0.0;
		if (Role != ESpaceCraftRole::Escort && JobId <= 0 && !Command.bActive && (FarFor > 15.0 || (JobId == 0 && Life > 900.0)))
		{
			Destroy();
			return;
		}
	}
	// Who to fight: looked for afresh every second or so.
	EdgeClock -= Dt;
	if (EdgeClock <= 0.0)
	{
		EdgeClock = 16.0 + Unit(Dice) * 12.0;
		Edge = Unit(Dice) + 0.3 * Skill + (Role == ESpaceCraftRole::Escort ? 0.12 : 0.0);
	}
	PreyClock -= Dt;
	PreyHeld += Dt;
	if (PreyClock <= 0.0 || Prey.IsStale())
	{
		PreyClock = 0.8 + Unit(Dice) * 0.6;
		FVector FoundVelocity = PreyVelocity;
		AActor* Found = FindPrey(FoundVelocity);
		// Once on something they stay on it a while (ten seconds at least), rather than turning from one to another
		// and finishing neither: unless it is dead or gone, or (for one of the player's own) has drawn them too far off.
		const ASpaceRaider* Held = Cast<ASpaceRaider>(Prey.Get());
		const ASpaceShip* Mother = Role == ESpaceCraftRole::Escort && Battle ? Battle->Player() : nullptr;
		const bool bStill = Prey.IsValid() && (!Held || (Held->IsAlive() && !Held->HasFled()))
			&& (!Mother || FVector::Dist(Prey->GetActorLocation(), Mother->GetActorLocation()) < 900000.0) && !(Role == ESpaceCraftRole::Escort && bRecalled);
		if (!(bStill && Found && PreyHeld < 10.0))
		{
			// (A ship of the pilot's own side turning on whoever is after her says so, the once.)
			const ASpaceRaider* Now = Cast<ASpaceRaider>(Found);
			if (Now && Found != Prey.Get() && !bHailed && Role == ESpaceCraftRole::Fighter && Battle && Now->Prey.Get() == Battle->Player() && StandsByPlayer())
			{
				bHailed = true;
				if (ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>())
				{
					Game->Announce(FString::Printf(TEXT("%s: \"WE HAVE THE ONE ON YOUR TAIL. HOLD YOUR COURSE.\""), *Title().ToUpper()));
				}
			}
			PreyHeld = Found != Prey.Get() ? 0.0 : PreyHeld;
			// A hunter that loses her (she has gone dark, or got clear) goes round where she was last made out.
			if (JobId < 0 && !Found && Battle && Prey.Get() && Prey.Get() == Battle->Player())
			{
				Bound = Prey->GetActorLocation();
			}
			Prey = Found;
			PreyVelocity = FoundVelocity;
		}
	}
	if (const ASpaceRaider* Other = Cast<ASpaceRaider>(Prey.Get()))
	{
		PreyVelocity = Other->Velocity();
		if (!Other->IsAlive())
		{
			Prey = nullptr;
		}
	}
	else if (const ASpaceShip* Flown = Cast<ASpaceShip>(Prey.Get()))
	{
		PreyVelocity = Flown->Velocity();
	}
	if (Role == ESpaceCraftRole::Lander)
	{
		FlyLander(Dt);
		if (!IsActorBeingDestroyed()) { ShowEngines(Dt); }
		return;
	}
	ScanRoute(Dt);
	const bool bWasDodging = bDodging;
	bDodging = false;
	DodgeRest -= Dt;
	// Those who know their business do not wait to be hit: a nose held on them is enough.
	if (!OldDodge() && Role != ESpaceCraftRole::Hauler && !IsCapital() && (Mode == EMode::Attack || Mode == EMode::Break) && LaunchPath.Num() <= 1 && !bRecalled)
	{
		const AActor* Shooter = Menace();
		LinedUpFor = LinedUp(Shooter) ? LinedUpFor + Dt : 0.0;
		if (LinedUpFor > 0.95 - 0.18 * Skill && DodgeRest <= 0.0 && !bWasDodging)
		{
			LinedUpFor = 0.0;
			Mode = EMode::Evade;
			StartDodge(Shooter);
			ModeClock = Dodge.Duration;
		}
	}
	const FQuat Attitude = GetActorQuat();
	FVector Want = Attitude.GetForwardVector();
	double Speed = 12000.0;
	TOptional<FVector> MatchCm;
	planet::Vec3d SharedDeltaMps;
	if (Role == ESpaceCraftRole::Hauler)
	{
		// On toward where it is bound; shot at, it weaves and opens the taps.
		const FVector To = Bound - Here;
		Want = To.GetSafeNormal(UE_SMALL_NUMBER, Want);
		Speed = 16000.0;
		if (SinceHit < 10.0)
		{
			Want = (Want + GetActorRightVector() * 0.5 * FMath::Sin(Life * 1.3) + GetActorUpVector() * 0.35 * FMath::Cos(Life * 0.9)).GetSafeNormal();
			Speed = 30000.0;
		}
		if (To.Size() < 300000.0)
		{
			Destroy(); // arrived: down to the port, out of the fight
			return;
		}
	}
	else if (Role == ESpaceCraftRole::Escort && LaunchPath.Num() > 1)
	{
		// Out along the deck and through the opening, before anything else: carried by the ship
		// until it is clear of her, along the way her plans give, in her own space (metres).
		const ASpaceShip* Mother = Battle ? Battle->Player() : nullptr;
		if (!Mother)
		{
			LaunchPath.Reset();
			return;
		}
		LaunchSpeed = FMath::Min(LaunchSpeed + 9.0 * Dt, 60.0);
		double Left = LaunchSpeed * Dt;
		while (LaunchPath.Num() > 1 && Left > 0.0)
		{
			const double Leg = FVector::Dist(LaunchPath[0], LaunchPath[1]);
			if (Leg <= Left)
			{
				Left -= Leg;
				LaunchPath.RemoveAt(0);
			}
			else
			{
				LaunchPath[0] += (LaunchPath[1] - LaunchPath[0]) / Leg * Left;
				Left = 0.0;
			}
		}
		const FVector Along = LaunchPath.Num() > 1 ? (LaunchPath[1] - LaunchPath[0]).GetSafeNormal() : FVector::ForwardVector;
		const FQuat Facing = Mother->GetActorQuat() * FRotationMatrix::MakeFromXZ(Along, FVector::UpVector).ToQuat();
		VelocityCm = Mother->Velocity() + Facing.GetForwardVector() * LaunchSpeed * 100.0;
		// (A fighter's origin stands above the deck by the height of her gear.)
		SetActorLocationAndRotation(Mother->FromShipM(LaunchPath[0] + FVector(0.0, 0.0, GearM)), Facing);
		ShowEngines(Dt);
		if (LaunchPath.Num() <= 1)
		{
			LaunchPath.Reset();
		}
		return;
	}
	else if (Role == ESpaceCraftRole::Escort && bRecalled)
	{
		// Called home: to the deck's opening, slowing as it comes, and aboard.
		const ASpaceShip* Mother = Battle ? Battle->Player() : nullptr;
		const FVector To = Bound - Here;
		Want = To.GetSafeNormal(UE_SMALL_NUMBER, Want);
		const FVector Chase = (Mother ? Mother->Velocity() : FVector::ZeroVector) + Want * FMath::Clamp(To.Size() * 0.6, 2500.0, 40000.0);
		MatchCm = Chase;
		Speed = Chase.Size();
		if (To.Size() < 2500.0)
		{
			bHome = true;
		}
	}
	else if (Mode == EMode::Retire || Mode == EMode::Evade)
	{
		ModeClock -= Dt;
		const AActor* Threat = Mode == EMode::Evade && !OldDodge() ? (DodgeFrom.IsValid() ? DodgeFrom.Get() : Menace())
			: LastAttacker.IsValid() ? LastAttacker.Get() : Prey.Get();
		const FVector From = Threat ? (Here - Threat->GetActorLocation()).GetSafeNormal(UE_SMALL_NUMBER, Want) : Want;
		if (Mode == EMode::Evade)
		{
			if (OldDodge())
			{
				// A corkscrew across the line of fire, at full power.
				Want = (GetActorForwardVector() * 0.7 + GetActorRightVector() * 0.6 * EvadeTurn * FMath::Sin(Life * 2.4) + GetActorUpVector() * 0.5 * FMath::Cos(Life * 2.0)).GetSafeNormal();
				Speed = 46000.0;
			}
			else
			{
				Want = DodgeWay(Dt, Threat, Speed);
				// Tail first and still falling away, the guns are on whoever is behind.
				ShotClock -= Dt;
				if (DodgeAsk.Guns && MayShoot(Threat) && ShotClock <= 0.0 && Battle && Muzzles.Num() > 0 && FVector::Dist(Threat->GetActorLocation(), Here) < 150000.0)
				{
					ShotClock = 0.2;
					NextMuzzle = NextMuzzle % Muzzles.Num();
					const FVector Muzzle = GetActorTransform().TransformPositionNoScale(Muzzles[NextMuzzle] * 100.0);
					NextMuzzle = (NextMuzzle + 1) % Muzzles.Num();
					Battle->Fire(this, Muzzle, VelocityCm + (Want + AnyWay(Dice) * 0.017).GetSafeNormal() * BoltSpeedCm, 4.0);
					++ShotsFired;
				}
			}
			// (A dive that turns into a climb is longer than the dive was going to be.)
			if (OldDodge() ? ModeClock <= 0.0 : !Dodge.Active())
			{
				Mode = EMode::Attack;
				// The better pilots come round on whoever was shooting at them.
				const ASpaceRaider* Shooter = Cast<ASpaceRaider>(LastAttacker.Get());
				if (Skill >= 2 && LastAttacker.IsValid() && LastAttacker.Get() != Prey.Get() && (!Shooter || Shooter->IsAlive()) && Role != ESpaceCraftRole::Escort)
				{
					Prey = LastAttacker;
					PreyClock = 4.0;
				}
			}
		}
		else
		{
			// Away from whoever did it (an escort, back toward the ship it guards), weaving.
			const ASpaceShip* Mother = Role == ESpaceCraftRole::Escort && Battle ? Battle->Player() : nullptr;
			const FVector Away = Mother ? (Mother->GetActorLocation() - Here).GetSafeNormal(UE_SMALL_NUMBER, From) : From;
			Want = (Away + GetActorRightVector() * 0.2 * FMath::Sin(Life * 1.7) + GetActorUpVector() * 0.15 * FMath::Cos(Life * 1.3)).GetSafeNormal();
			Speed = bFled ? 44000.0 : 50000.0;
			if (bFled)
			{
				// Gone: no more seen of it once it is clear.
				const ASpaceShip* Player = Battle ? Battle->Player() : nullptr;
				if (!Player || FVector::Dist(Player->GetActorLocation(), Here) > 600000.0)
				{
					Destroy();
					return;
				}
			}
			else if (ModeClock <= 0.0 || ShieldPoints > MaxShield * 0.5)
			{
				Mode = EMode::Attack;
			}
		}
	}
	else if (AActor* Target = Prey.Get())
	{
		const FVector To = Target->GetActorLocation() - Here;
		const double Far = To.Size();
		// Where the prey will be when a shot let go now gets there: its middle (not wherever its model's own
		// origin is), carried on by how it is moving past for as long as the shot takes to meet it.
		const FVector Middle = Target->GetComponentsBoundingBox(false).GetCenter();
		const FVector Gap = Middle - Here;
		const FVector Past = PreyVelocity - VelocityCm;
		const double A = Past.SizeSquared() - BoltSpeedCm * BoltSpeedCm;
		const double B = 2.0 * FVector::DotProduct(Gap, Past);
		const double C = Gap.SizeSquared();
		const double Root = B * B - 4.0 * A * C;
		const double Flight = Root >= 0.0 && A < -1.0 ? (-B - FMath::Sqrt(Root)) / (2.0 * A) : Far / BoltSpeedCm;
		const FVector Lead = Middle + Past * FMath::Clamp(Flight, 0.0, 3.0);
		const FVector Aim = (Lead - Here).GetSafeNormal();
		ModeClock -= Dt;
		// Two fighters after one another: whoever has not the upper hand just now is on the defensive, running
		// and weaving to shake the other off their tail, and not shooting.
		const ASpaceRaider* Duellist = Cast<ASpaceRaider>(Target);
		if (Duellist && Duellist->Prey.Get() == this && Duellist->Mode != EMode::Retire && Edge < Duellist->Edge && Far < 200000.0)
		{
			if (OldDodge() || IsCapital() || Far > 120000.0)
			{
				const FVector From = (-To).GetSafeNormal(UE_SMALL_NUMBER, Want);
				Want = (From + GetActorRightVector() * 0.55 * FMath::Sin(Life * 1.9 + Slot) + GetActorUpVector() * 0.45 * FMath::Cos(Life * 1.5)).GetSafeNormal();
				Speed = 40000.0;
			}
			else
			{
				if (!bWasDodging || !Dodge.Active()) { StartDodge(Target); }
				Want = DodgeWay(Dt, Target, Speed);
			}
			Mode = EMode::Attack;
		}
		else if (Mode == EMode::Attack && bWaiting && Battle && Target == Battle->Player() && Far < 500000.0)
		{
			Want = PerchWay(*Target, Speed);
		}
		else if (Mode == EMode::Attack)
		{
			Want = Aim;
			// Flat out to close. Behind its prey, it sits there: the prey's own speed, eased to hold about half a
			// kilometre off. Coming at it from ahead or abeam, a little faster than the prey, and through.
			// (A fighter is a small thing to hit: against one they come in closer, sit closer, and hold their fire for longer.)
			const bool bSmall = Target->IsA<ASpaceRaider>();
			const bool bOnTail = FVector::DotProduct(Target->GetActorForwardVector(), To.GetSafeNormal()) > 0.35 && Skill >= 1;
			const double Hold = bSmall ? 26000.0 : 52000.0;
			// (Out of reach of its guns, it closes flat out: a fight is won by those who can get at the other.)
			const double Reach = bSmall ? 75000.0 : 170000.0;
			Speed = Far > Reach * 1.1 ? 52000.0 : bOnTail ? FMath::Clamp(PreyVelocity.Size() + (Far - Hold) * 0.45, 9000.0, 52000.0)
				: FMath::Clamp(PreyVelocity.Size() * 1.05 + 4000.0, 16000.0, bSmall ? 42000.0 : 34000.0);
			if (Far < (bOnTail ? (bSmall ? 9000.0 : 20000.0) : (bSmall ? 20000.0 : 24000.0)))
			{
				// Too close: away to one side, and round again (quickly: the fight is won by staying in it).
				Mode = EMode::Break;
				ModeClock = 1.4 + Unit(Dice) * 1.4;
				const FVector Aside = FVector::CrossProduct(To.GetSafeNormal(), AnyWay(Dice)).GetSafeNormal();
				BreakWay = (Aside + To.GetSafeNormal() * 0.5).GetSafeNormal();
			}
			// Firing: in bursts, when the nose is on.
			BurstClock -= Dt;
			ShotClock -= Dt;
			// Its guns are on gimbals, as the player's are: they follow the lead point within a cone about the nose (the
			// better the pilot, the wider they can work it), so firing wants the nose near it, not on it.
			const double ConeDeg = (bSmall ? 3.5 : 4.5) + 0.75 * Skill;
			const bool bOn = Far < (bSmall ? 75000.0 : 170000.0) && FVector::DotProduct(Attitude.GetForwardVector(), Aim) > FMath::Cos(FMath::DegreesToRadians(ConeDeg));
			if (Battle && Target == Battle->Player())
			{
				Battle->Tally[4] += Far < 170000.0 ? Dt : 0.0;
				Battle->Tally[5] += bOn ? Dt : 0.0;
			}
			if (bOn && BurstClock <= (bOnTail ? -0.35 : -0.7))
			{
				// (Sat on a tail, the bursts are long and close together.)
				BurstClock = (bOnTail ? 1.5 : 0.9) + Unit(Dice) * 0.5;
			}
			if (bOn && BurstClock > 0.0 && ShotClock <= 0.0 && Battle && Muzzles.Num() > 0)
			{
				ShotClock = 0.17;
				NextMuzzle = NextMuzzle % Muzzles.Num();
				const FVector Muzzle = GetActorTransform().TransformPositionNoScale(Muzzles[NextMuzzle] * 100.0);
				NextMuzzle = (NextMuzzle + 1) % Muzzles.Num();
				// Nobody is a perfect shot; some are better than others.
				// (Those who fly for the player have been picked and paid: they shoot a little straighter.)
				static const double Wide[] = {0.021, 0.016, 0.0115, 0.0085};
				const FVector Way = (Aim + AnyWay(Dice) * Wide[FMath::Clamp(Skill, 0, 3)] * (Role == ESpaceCraftRole::Escort ? 0.7 : 1.0)).GetSafeNormal();
				Battle->Fire(this, Muzzle, VelocityCm + Way * BoltSpeedCm, 4.0);
				++ShotsFired;
				Battle->Tally[6] += Target == Battle->Player() ? 1.0 : 0.0;
			}
		}
		else
		{
			Want = BreakWay;
			Speed = 44000.0;
			if (ModeClock <= 0.0 || Far > 120000.0)
			{
				Mode = EMode::Attack;
			}
		}
	}
	else if (const ASpaceShip* Mother = ((Role == ESpaceCraftRole::Escort && (!Command.bActive || Command.bRecall || Command.Guard.Get() == Battle->Player())) || Order == EOrder::Follow) && Battle
		? Battle->Player() : nullptr)
	{
		// Nothing to fight: in formation on the ship it guards, off her quarter.
		// (Deck fighters take the places from 0; ships flown on the wing, from 10, the places outside them; a host
		// told to form on her, the places outside those.)
		const int32 Seat = Order == EOrder::Follow ? FollowSeat + 6 : Slot >= 10 ? Slot - 10 + 3 : Slot;
		const double Side0 = (Seat % 2 == 0 ? -1.0 : 1.0) * (7000.0 + 4500.0 * (Seat / 2));
		const FVector Station = Mother->GetActorLocation() + Mother->GetActorRightVector() * Side0 - Mother->GetActorForwardVector() * (4000.0 + 2500.0 * Seat) + Mother->GetActorUpVector() * 1200.0;
		const FVector To = Station - Here;
		const double Far = To.Size();
		if (Far > 4.0e6)
		{
			// Left behind by a cruise or a jump: it catches up out of sight.
			SetActorLocation(Station);
			VelocityCm = Mother->Velocity();
			ScanDelay = TrafficDelay = 0.0;
			return;
		}
		else
		{
			const auto Metres = [](const FVector& V) { return planet::Vec3d(V.X, V.Y, V.Z) * .01; };
			const spaceflight::pilot::WingTarget Join = WingState.Follow(Life, Dt, LocalSky.Density,
				Metres(Mother->Velocity()), Metres(Mother->GetActorLocation() - Here), Metres(Station - Mother->GetActorLocation()));
			const FVector Chase = FVector(Join.VelocityMps.x, Join.VelocityMps.y, Join.VelocityMps.z) * 100.;
			SharedDeltaMps = Join.SharedDeltaMps;
			Want = planet::length(Join.ErrorM) > 15. ? Chase.GetSafeNormal(UE_SMALL_NUMBER, Want) : Mother->GetActorForwardVector();
			Speed = Chase.Size();
			// (Held to its place firmly: it is flying formation, not hunting.)
			MatchCm = Chase;
		}
	}
	else if (Command.bActive)
	{
		// Under a fleet's orders with nothing to fight: back to its carrier if called home, else to its place in the
		// formation, the faster the further off, and in place keeping the formation's own course and speed.
		const FVector Station = Command.bRecall ? Command.HomeCm : Command.StationCm;
		const FVector To = Station - Here;
		const double Far = To.Size();
		if (Command.bRecall && Far < 40000.0)
		{
			bHome = true;
		}
		const FVector Drift = Command.bRecall ? FVector::ZeroVector : Command.StationVelocity;
		const FVector Chase = To.GetSafeNormal() * FMath::Clamp(Far * 0.6, 0.0, 52000.0) + Drift;
		Want = Far > 2000.0 ? Chase.GetSafeNormal(UE_SMALL_NUMBER, Want) : Command.FacingCm.GetSafeNormal(UE_SMALL_NUMBER, Want);
		Speed = FMath::Max(Chase.Size(), 3000.0);
		MatchCm = Chase;
	}
	else
	{
		// Circle in the local sky. An outlying moon orbits far from the
		// origin and therefore has a quite different horizon to Arden's.
		const FVector Up(LocalSky.Vertical.x, LocalSky.Vertical.y, LocalSky.Vertical.z);
		const FVector Out = Here - Bound;
		const FVector Radial = FVector::VectorPlaneProject(Out, Up);
		const double Far = Radial.Size();
		const FVector Tangent = FVector::CrossProduct(Up, Radial).GetSafeNormal(UE_SMALL_NUMBER, Want);
		const double Height = FMath::Clamp(FVector::DotProduct(Out, Up) / 220000.0, -0.72, 0.72);
		const double Radius = 215000.0 + (PilotSeed % 4) * 18500.0;
		const double Inward = FMath::Clamp((Far - Radius) / (Radius * 0.65), -1.0, 1.0);
		Want = (Tangent - Radial.GetSafeNormal() * Inward - Up * Height).GetSafeNormal(UE_SMALL_NUMBER, Want);
		Speed = 14000.0;
	}
	if (Battle && Battle->Player() && Prey.Get() == Battle->Player())
	{
		Battle->Tally[FMath::Clamp(static_cast<int32>(Mode), 0, 3)] += Dt;
	}
	FlyRoute(Dt, Want, Speed, MatchCm, SharedDeltaMps);
	// Plumes are submitted in world space for the current render pass.
	// Submit after movement so they stay seated in the moving engine bells.
	ShowEngines(Dt);
}

// --- the rocks --------------------------------------------------------------------------------

ASpaceRocks::ASpaceRocks()
{
	PrimaryActorTick.bCanEverTick = false;
	USceneComponent* Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Root);
}

void ASpaceRocks::Build(const uint32 Seed, const double RadiusCm, const int32 Count, const double IceShare, const double RareShare)
{
	static const TCHAR* Names[] = {TEXT("02"), TEXT("03"), TEXT("04")};
	UMaterialInterface* Stone = LoadObject<UMaterialInterface>(nullptr, TEXT("/Game/Space/M_Rock.M_Rock"));
	for (const TCHAR* Name : Names)
	{
		UInstancedStaticMeshComponent* Shape = NewObject<UInstancedStaticMeshComponent>(this);
		Shape->SetupAttachment(GetRootComponent());
		Shape->SetMobility(EComponentMobility::Movable);
		Shape->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, *FString::Printf(TEXT("/Game/Planet/Cover/SM_aridrock_boulder_%s.SM_aridrock_boulder_%s"), Name, Name)));
		// Solid to ships and to the eye (and so to a mining laser).
		Shape->SetCollisionProfileName(TEXT("BlockAll"));
		Shape->SetCastShadow(false);
		Shape->bNeverDistanceCull = true;
		Shape->SetCanEverAffectNavigation(false);
		Shape->RegisterComponent();
		if (Stone)
		{
			// (The boulders' own materials fade out a little way off, as ground cover should; these must not.)
			UMaterialInstanceDynamic* Look = UMaterialInstanceDynamic::Create(Stone, this);
			Look->SetTextureParameterValue(TEXT("Diffuse"), LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Planet/Cover/T_namaqualand_boulder_%s_diff.T_namaqualand_boulder_%s_diff"), Name, Name)));
			Look->SetTextureParameterValue(TEXT("Normal"), LoadObject<UTexture2D>(nullptr, *FString::Printf(TEXT("/Game/Planet/Cover/T_namaqualand_boulder_%s_nor_gl.T_namaqualand_boulder_%s_nor_gl"), Name, Name)));
			for (int32 Each = 0; Each < Shape->GetNumMaterials(); ++Each)
			{
				Shape->SetMaterial(Each, Look);
			}
		}
		Shapes.Add(Shape);
	}
	uint32 Dice = Seed * 2246822519u + 3266489917u;
	Rocks.Reset();
	for (int32 Index = 0; Index < Count; ++Index)
	{
		FRock Rock;
		Rock.Shape = Index % Shapes.Num();
		// Thick toward the middle, thinning out; a drift, flatter than it is wide.
		const FVector Way = AnyWay(Dice);
		const double Out = RadiusCm * FMath::Pow(Unit(Dice), 0.6);
		Rock.AtCm = FVector(Way.X, Way.Y, Way.Z * 0.28) * Out;
		Rock.Turn = FQuat(AnyWay(Dice), Unit(Dice) * UE_TWO_PI);
		// From the size of a house to the size of a hill, most of them small.
		Rock.SizeCm = 1400.0 + 7000.0 * FMath::Pow(Unit(Dice), 2.2);
		const double Kind = Unit(Dice);
		Rock.Good = Kind < RareShare ? ESpaceGood::Lumenite : Kind < RareShare + IceShare ? ESpaceGood::Water : ESpaceGood::Ferrite;
		Rock.Whole = Rock.Good == ESpaceGood::Lumenite ? 2.0 + Rock.SizeCm / 2500.0 : 3.0 + Rock.SizeCm / 900.0;
		Rock.Left = Rock.Whole;
		// (The boulder models are about a metre and a half across.)
		Rock.Item = Shapes[Rock.Shape]->AddInstance(FTransform(Rock.Turn, Rock.AtCm, FVector(Rock.SizeCm / 150.0)), false);
		Rocks.Add(Rock);
	}
}

double ASpaceRocks::Cut(const UPrimitiveComponent* Component, const int32 Item, const double Tonnes, ESpaceGood& OutGood, double& OutLeft)
{
	for (FRock& Rock : Rocks)
	{
		if (Shapes[Rock.Shape] != Component || Rock.Item != Item)
		{
			continue;
		}
		OutGood = Rock.Good;
		const double Won = FMath::Min(Tonnes, Rock.Left);
		Rock.Left -= Won;
		OutLeft = Rock.Left / Rock.Whole;
		if (Won > 0.0)
		{
			// The rock dwindles as it gives, down to a third of what it was.
			const double Size = Rock.SizeCm * (0.34 + 0.66 * OutLeft);
			Shapes[Rock.Shape]->UpdateInstanceTransform(Rock.Item, FTransform(Rock.Turn, Rock.AtCm, FVector(Size / 150.0)), false, true);
		}
		return Won;
	}
	OutLeft = 0.0;
	return 0.0;
}

// --- the fight --------------------------------------------------------------------------------

ASpaceBattle::ASpaceBattle()
{
	PrimaryActorTick.bCanEverTick = true;
	// After the ships have moved, so that shots start from where their muzzles now are.
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	Root = CreateDefaultSubobject<USceneComponent>(TEXT("Root"));
	Root->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Root);
}

void ASpaceBattle::Build(ASpaceShip* InPlayer)
{
	PlayerShip = InPlayer;
	bBuilt = true;
	// (What shots and blasts are drawn by is there from the start, not made in the middle of the first fight.)
	Effects();
}

ASpaceEffects* ASpaceBattle::Effects() const
{
	return ASpaceEffects::Get(this);
}

void ASpaceBattle::Fire(AActor* By, const FVector& FromCm, const FVector& VelocityCm, const double Damage, const double Scale)
{
	FBolt Bolt;
	Bolt.Scale = Scale;
	Bolt.AtCm = FromCm;
	Bolt.VelocityCm = VelocityCm;
	Bolt.Damage = Damage;
	Bolt.By = By;
	// By whose it is: those out for the player red, her own side's and anyone else's a cold green-blue (a fleet's
	// heavy guns the same, and bigger: see Scale).
	const ASpaceRaider* Shooter = Cast<ASpaceRaider>(By);
	const bool bFoe = Shooter && (Shooter->IsFoeOfPlayer() || Shooter->IsHostile());
	Bolt.Colour = bFoe ? FLinearColor(520000.f, 52000.f, 26000.f) : By == PlayerShip.Get() ? FLinearColor(520000.f, 230000.f, 40000.f) : FLinearColor(40000.f, 330000.f, 430000.f);
	Bolts.Add(Bolt);
	if (ASpaceEffects* Show = Effects())
	{
		// The flash at the gun's mouth.
		static const bool bPriorMuzzle = FParse::Param(FCommandLine::Get(), TEXT("PriorMuzzle"));
		if (Scale < .2 && !bPriorMuzzle) { Show->Muzzle(FromCm, VelocityCm, Bolt.Colour, By ? By->GetVelocity() : FVector::ZeroVector); }
		else { Show->Flash(FromCm, 150.0 * Scale, Bolt.Colour * 0.7f, 0.05, By ? By->GetVelocity() : FVector::ZeroVector); }
	}
}

void ASpaceBattle::Burst(const FVector& AtCm, const double Size, const FVector& DriftCm)
{
	if (ASpaceEffects* Show = Effects())
	{
		Show->Burst(AtCm, Size, DriftCm);
	}
}

void ASpaceBattle::SpawnRaiders(const FVector& AboutCm, const int32 Count, const int32 Job)
{
	const ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	uint32 Dice = (Spawned + 1) * 2654435761u;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FVector At = ClearSpawnPoint(Game, AboutCm + AnyWay(Dice) * (60000.0 + 90000.0 * Index));
		ASpaceRaider* Raider = GetWorld()->SpawnActor<ASpaceRaider>(At, PlayerShip ? (PlayerShip->GetActorLocation() - At).Rotation() : FRotator::ZeroRotator);
		if (!Raider)
		{
			continue;
		}
		// (A raider with no bounty on it still has one thing on its mind: marked so with a job of -1.)
		Raider->Launch(this, Job > 0 ? Job : -1, ++Spawned);
		Wing.Add(Raider);
	}
}

TArray<ASpaceRaider*> ASpaceBattle::SpawnCraft(const FVector& AboutCm, const int32 Count, const ESpaceFaction Faction, const ESpaceCraftRole Role, const FVector& BoundCm,
	const int32 Fleet)
{
	TArray<ASpaceRaider*> Made;
	const ASpaceGameMode* Game = GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	uint32 Dice = (Spawned + 7) * 2654435761u;
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FVector At = ClearSpawnPoint(Game, AboutCm + AnyWay(Dice) * (40000.0 + 50000.0 * Index));
		ASpaceRaider* Craft = GetWorld()->SpawnActor<ASpaceRaider>(At, (BoundCm - At).Rotation());
		if (!Craft)
		{
			continue;
		}
		Craft->FleetId = Fleet;
		Craft->Launch(this, 0, ++Spawned, Faction, Role, BoundCm);
		Wing.Add(Craft);
		Made.Add(Craft);
	}
	return Made;
}

TArray<ASpaceRaider*> ASpaceBattle::Raiders() const
{
	TArray<ASpaceRaider*> Out;
	for (ASpaceRaider* Each : Wing)
	{
		if (IsValid(Each) && Each->IsAlive() && Each->IsHostile())
		{
			Out.Add(Each);
		}
	}
	return Out;
}

ASpaceRaider* ASpaceBattle::SpawnEscort(const FTransform& From, const int32 Slot, const FString& Pilot, const TArray<FVector>& LaunchPathM)
{
	ASpaceRaider* Craft = GetWorld()->SpawnActor<ASpaceRaider>(From.GetLocation(), From.GetRotation().Rotator());
	Craft->Launch(this, 0, ++Spawned, ESpaceFaction::None, ESpaceCraftRole::Escort, From.GetLocation());
	Craft->SetEscort(Slot, Pilot, LaunchPathM);
	Wing.Add(Craft);
	return Craft;
}

TArray<ASpaceRaider*> ASpaceBattle::Escorts() const
{
	TArray<ASpaceRaider*> Out;
	for (ASpaceRaider* Each : Wing)
	{
		if (IsValid(Each) && Each->IsAlive() && Each->Part() == ESpaceCraftRole::Escort)
		{
			Out.Add(Each);
		}
	}
	return Out;
}

TArray<ASpaceRaider*> ASpaceBattle::Craft() const
{
	TArray<ASpaceRaider*> Out;
	for (ASpaceRaider* Each : Wing)
	{
		if (IsValid(Each) && Each->IsAlive())
		{
			Out.Add(Each);
		}
	}
	return Out;
}

ASpaceRaider* ASpaceBattle::Nearest(const FVector& ToCm, double* OutCm) const
{
	ASpaceRaider* Best = nullptr;
	double BestCm = TNumericLimits<double>::Max();
	for (ASpaceRaider* Each : Wing)
	{
		if (IsValid(Each) && Each->IsAlive() && Each->IsHostile())
		{
			const double Far = FVector::Dist(Each->GetActorLocation(), ToCm);
			if (Far < BestCm)
			{
				BestCm = Far;
				Best = Each;
			}
		}
	}
	if (OutCm)
	{
		*OutCm = BestCm;
	}
	return Best;
}

void ASpaceBattle::Died(ASpaceRaider* Raider)
{
	FSpaceKill Kill;
	Kill.Job = FMath::Max(Raider->Job(), 0);
	Kill.Faction = Raider->Faction();
	Kill.Role = Raider->Part();
	Kill.bByPlayer = Raider->WasPlayers();
	Kill.Slot = Raider->FormationSlot();
	Kill.Pilot = Raider->Pilot();
	Kill.Fleet = Raider->FleetId;
	Kills.Add(Kill);
	Felled += Raider->IsHostile();
}

TArray<FSpaceKill> ASpaceBattle::TakeKills()
{
	TArray<FSpaceKill> Out = MoveTemp(Kills);
	Kills.Reset();
	return Out;
}

void ASpaceBattle::Tick(const float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!bBuilt)
	{
		return;
	}
	Wing.RemoveAll([](const TObjectPtr<ASpaceRaider>& Each) { return !IsValid(Each); });
	const double Dt = DeltaSeconds;
	SpaceFightCharge::Step(*GetWorld(), Dt);
	ASpaceRaider::TakeTurns(Wing, PlayerShip, Dt);
	// Shots: each goes straight until it meets something solid, or fades.
	for (int32 Index = Bolts.Num() - 1; Index >= 0; --Index)
	{
		FBolt& Bolt = Bolts[Index];
		const FVector Onward = Bolt.AtCm + Bolt.VelocityCm * Dt;
		Bolt.Age += Dt;
		// (Against every triangle of what it might strike: a fighter's model has no plainer shape to be hit by.)
		FCollisionQueryParams Query(FName(TEXT("BattleBolt")), true, Bolt.By.Get());
		FHitResult Hit;
		const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, Bolt.AtCm, Onward, ECC_Visibility, Query);
		if (Bolt.Scale < .2) { ASpaceNpc::Whistle(GetWorld(), Bolt.AtCm, bHit ? FVector(Hit.ImpactPoint) : Onward, Bolt.By.Get()); }
		if (bHit)
		{
			if (ISpaceDamageable* Struck = Cast<ISpaceDamageable>(Hit.GetActor()))
			{
				if (ASpaceRaider* Shooter = Cast<ASpaceRaider>(Bolt.By.Get()))
				{
					Shooter->NoteHit();
				}
				Struck->TakeHit(Bolt.Damage, Hit.ImpactPoint, Bolt.By.Get());
			}
			else
			{
				Burst(Hit.ImpactPoint, Bolt.Scale);
			}
		}
		if (bHit || Bolt.Age > BoltSeconds)
		{
			Bolts.RemoveAtSwap(Index);
		}
		else
		{
			Bolt.AtCm = Onward;
		}
	}
	// Drawing: each as the eye sees it, which is going along with the player's ship.
	SetActorLocation(PlayerShip ? PlayerShip->GetActorLocation() : FVector::ZeroVector);
	const FVector Drift = PlayerShip ? PlayerShip->Velocity() : FVector::ZeroVector;
	if (ASpaceEffects* Show = Effects())
	{
		for (const FBolt& Bolt : Bolts)
		{
			static const bool bPriorRounds = FParse::Param(FCommandLine::Get(), TEXT("PriorRounds"));
			if (Bolt.Scale < .2 && !bPriorRounds) { Show->Round(Bolt.AtCm, Bolt.VelocityCm - Drift, Bolt.VelocityCm.Size() * Bolt.Age, Bolt.Colour); }
			else { Show->Bolt(Bolt.AtCm, Bolt.VelocityCm - Drift, Bolt.Scale, Bolt.Colour); }
		}
	}
}
