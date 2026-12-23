#include "SpaceBattle.h"

#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceGameMode.h"
#include "SpaceShip.h"

// How the fighters of the game defend themselves and share out a quarry between them. The moves
// themselves are in SpaceDogfight.cpp, which knows nothing of the engine and is tested without it.

namespace
{
	planet::Vec3d Axes(const FVector& V) { return {V.X, V.Y, V.Z}; }

	double Roll(uint32& Dice)
	{
		Dice = Dice * 1664525u + 1013904223u;
		return (Dice >> 8) / 16777216.0;
	}
}

bool ASpaceRaider::OldDodge()
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorDogfight"));
	return bPrior;
}

spaceflight::pilot::Scene ASpaceRaider::SceneWith(const AActor* Threat) const
{
	spaceflight::pilot::Scene Now;
	Now.Own.Forward = Axes(GetActorForwardVector());
	Now.Own.Up = Axes(GetActorUpVector());
	Now.Own.VelocityMps = Axes(VelocityCm) * .01;
	Now.Air = LocalSky;
	Now.Skill = Skill;
	if (Threat)
	{
		const ASpaceRaider* Craft = Cast<ASpaceRaider>(Threat);
		const ASpaceShip* Ship = Cast<ASpaceShip>(Threat);
		Now.ThreatM = Axes(Threat->GetActorLocation() - GetActorLocation()) * .01;
		Now.ThreatMps = Axes(Craft ? Craft->Velocity() : Ship ? Ship->Velocity() : FVector::ZeroVector) * .01;
		Now.ThreatNose = Axes(Threat->GetActorForwardVector());
	}
	else { Now.ThreatM = Now.Own.Forward * -700.; Now.ThreatMps = Now.Own.VelocityMps; Now.ThreatNose = Now.Own.Forward; }
	return Now;
}

void ASpaceRaider::StartDodge(const AActor* Threat)
{
	const spaceflight::pilot::Scene Now = SceneWith(Threat);
	const double U = Roll(Dice), V = Roll(Dice);
	Dodge.Begin(spaceflight::pilot::Manoeuvre::Choose(Now, Dodge.Last, U, V), Now, Roll(Dice));
	DodgeFrom = Threat;
	DodgeRest = 2.6 + 2.8 * Roll(Dice) - .5 * Skill;
	UE_LOG(LogTemp, Verbose, TEXT("[dogfight] %s: %hs, shooter %.0f m, %.0f m/s closing"), *Title(), spaceflight::pilot::MoveName(Dodge.Move), Now.Range(), Now.Closing());
}

const AActor* ASpaceRaider::Menace() const
{
	// Whoever has just hit them, else whoever they are fighting: not one who did so long ago.
	const AActor* Last = LastAttacker.Get();
	return Last && SinceHit < 6. ? Last : Prey.Get();
}

bool ASpaceRaider::MayShoot(const AActor* Threat) const
{
	if (const ASpaceRaider* Them = Cast<ASpaceRaider>(Threat)) { return IsFoe(Them); }
	return Threat && Battle && Threat == Battle->Player() && IsHostile();
}

bool ASpaceRaider::LinedUp(const AActor* Threat) const
{
	if (!Threat || Skill < 2) { return false; }
	// Somebody's nose has been on them long enough to notice, close enough to matter.
	const FVector To = GetActorLocation() - Threat->GetActorLocation();
	const double Far = To.Size();
	return Far < 135000. && FVector::DotProduct(Threat->GetActorForwardVector(), To / FMath::Max(Far, 1.)) > .9965
		&& FVector::DotProduct(GetActorForwardVector(), To) > .25 * Far;
}

FVector ASpaceRaider::DodgeWay(const double Dt, const AActor* Threat, double& SpeedCm)
{
	DodgeAsk = Dodge.Step(Dt, SceneWith(Threat));
	SpeedCm = DodgeAsk.SpeedMps * 100.;
	bDodging = true;
	return FVector(DodgeAsk.Direction.x, DodgeAsk.Direction.y, DodgeAsk.Direction.z);
}

FVector ASpaceRaider::PerchWay(const AActor& Quarry, double& SpeedCm) const
{
	const planet::Vec3d Offset = spaceflight::pilot::Perch(Axes(Quarry.GetActorForwardVector()), LocalSky.Vertical, WaitLane, FMath::Min(LocalSky.GroundM, 4000.));
	const FVector Station = Quarry.GetActorLocation() + FVector(Offset.x, Offset.y, Offset.z) * 100.;
	const FVector Chase = PreyVelocity + (Station - GetActorLocation()) * .42;
	SpeedCm = FMath::Clamp(Chase.Size(), 12000., 50000.);
	return Chase.GetSafeNormal(UE_SMALL_NUMBER, GetActorForwardVector());
}

void ASpaceRaider::TakeTurns(const TArray<TObjectPtr<ASpaceRaider>>& Wing, const ASpaceShip* Quarry, const double Dt)
{
	// Those after the player: two or three on her, the others up and out to the side until one of those has had a go.
	TArray<ASpaceRaider*, TInlineAllocator<16>> After;
	int32 Best = 0;
	for (ASpaceRaider* Each : Wing)
	{
		if (!IsValid(Each) || !Each->IsAlive()) { continue; }
		const bool bAfter = Quarry && !OldDodge() && Each->Role == ESpaceCraftRole::Fighter && !Each->IsCapital() && !Each->Command.bActive
			&& Each->Prey.Get() == Quarry && FVector::Dist(Each->GetActorLocation(), Quarry->GetActorLocation()) < 500000. && Each->Mode != EMode::Retire && !Each->bFled;
		if (!bAfter) { Each->bWaiting = false; Each->TurnFor = 0.; continue; }
		After.Add(Each);
		Best = FMath::Max(Best, Each->Skill);
	}
	const int32 Room = spaceflight::pilot::Pressing(After.Num(), Best);
	int32 On = 0;
	for (ASpaceRaider* Each : After)
	{
		Each->TurnFor += Dt;
		On += !Each->bWaiting;
	}
	const auto Swap = [&](const bool bToWait)
	{
		ASpaceRaider* Pick = nullptr;
		double Most = -1.;
		for (ASpaceRaider* Each : After)
		{
			if (Each->bWaiting == bToWait) { continue; }
			// Out goes whoever has been at it longest. In comes whoever has waited longest, the nearer first.
			const double Claim = Each->TurnFor + (bToWait ? 0. : 6. * FMath::Exp(-FVector::Dist(Each->GetActorLocation(), Quarry->GetActorLocation()) / 200000.));
			if (Claim > Most) { Most = Claim; Pick = Each; }
		}
		if (Pick) { Pick->bWaiting = bToWait; Pick->TurnFor = 0.; }
	};
	while (On > Room) { Swap(true); --On; }
	while (On < Room) { Swap(false); ++On; }
	if (After.Num() > Room)
	{
		// (Between passes only: nobody lets go with their guns on her.)
		for (ASpaceRaider* Each : After)
		{
			if (!Each->bWaiting && Each->TurnFor > 13. + Each->PilotSeed % 5 && Each->Mode != EMode::Attack)
			{
				Swap(false);
				Each->bWaiting = true;
				Each->TurnFor = 0.;
				break;
			}
		}
	}
	int32 Lane = 0;
	for (ASpaceRaider* Each : After) { if (Each->bWaiting) { Each->WaitLane = Lane++; } }
}

const TCHAR* ASpaceRaider::DodgeCue() const
{
	using EMove = spaceflight::pilot::EMove;
	switch (Dodge.Move)
	{
	case EMove::Break: return TEXT("BREAKING HARD");
	case EMove::Barrel: return TEXT("ROLLING");
	case EMove::SplitS: return TEXT("DIVING UNDER");
	case EMove::Climb: return TEXT("OVER THE TOP");
	case EMove::Scissors: return TEXT("SCISSORS");
	case EMove::Flip: return TEXT("NOSE ON YOU");
	case EMove::Extend: return TEXT("RUNNING OUT");
	default: return TEXT("EVADING");
	}
}
