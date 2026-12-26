#pragma once

#include "Components/CapsuleComponent.h"
#include "CoreMinimal.h"
#include "Engine/OverlapResult.h"
#include "Engine/World.h"
#include "GameFramework/Character.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceShip.h"

/**
 * Nobody stays outside their own ship: whoever pushes on along the ramp for a second and a half without getting
 * anywhere is taken over whatever holds them, along the line of the deck, to the nearest place where they can stand.
 * It says in the log what was in the way. -PriorRampHelp: off, as before.
 */
struct FSpaceRampHelp
{
	static constexpr double WaitSeconds = 1.5, StuckCmPerS = 25.0, CarrySeconds = 0.45;
	static constexpr double PersonSeconds = 4.0; // somebody who stands there may still step aside

	static constexpr double GapSeconds = 0.2; // not asked for longer than this: something else had them meanwhile

	double Pushed = 0.0, Carried = -1.0, LastSec = -1.0;
	FVector FromM = FVector::ZeroVector, ToM = FVector::ZeroVector; // where the feet were and are to be, in the ship

	/** Is this place (metres from the hinge: in, across, over the doorway's floor) one where the ramp can hold somebody up? */
	static bool ByHinge(const FVector& ByRampM, const double FloorM, const double HalfWidthM)
	{
		return ByRampM.X > -1.6 && ByRampM.X < 0.9 && FMath::Abs(ByRampM.Y) < HalfWidthM + 0.15 && FMath::Abs(ByRampM.Z - FloorM) < 0.75;
	}

	/** One moment more of pushing (Along: how much of it goes along the ramp, in is above nothing). True once it has lasted. */
	bool Push(const double Along, const double SpeedCmPerS, const double Dt)
	{
		const bool bStuck = FMath::Abs(Along) > 0.5 && SpeedCmPerS < StuckCmPerS;
		Pushed = bStuck ? Pushed + Dt : 0.0;
		return Pushed >= WaitSeconds;
	}

	/**
	 * Asked again after a pause (a seat, a lift, another world)? Then what was begun before it no longer holds: nobody is put back at the ramp.
	 * The frame's own length does not count, or it would never help anybody on a slow machine.
	 */
	bool Lapsed(const double NowSec, const double Dt)
	{
		const bool bGap = LastSec >= 0.0 && (NowSec < LastSec || NowSec - LastSec > GapSeconds + Dt);
		if (bGap) { *this = {}; }
		LastSec = NowSec;
		return bGap;
	}

	/** Places to try, nearest first: straight on, then a little to one side or the other. Metres on along the ramp, and across it. */
	static TArray<FVector2D> Tries()
	{
		TArray<FVector2D> Out;
		for (double On = 0.45; On < 3.0; On += 0.2)
		{
			for (const double Side : {0.0, 0.25, -0.25, 0.5, -0.5}) { Out.Add(FVector2D(On, Side)); }
		}
		return Out;
	}

	/** True while it carries them: they do not walk by themselves then. */
	bool Tick(ACharacter& Who, const ASpaceShip* Ship, const FVector& PushCm, const double Dt)
	{
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorRampHelp"));
		UCharacterMovementComponent* Movement = Who.GetCharacterMovement();
		const UCapsuleComponent* Capsule = Who.GetCapsuleComponent();
		const bool bWasCarried = Carried >= 0.0;
		if (Lapsed(Who.GetWorld()->GetTimeSeconds(), Dt) && bWasCarried && Movement && Movement->MovementMode == MOVE_None) { Movement->SetMovementMode(MOVE_Falling); }
		if (bPrior || !IsValid(Ship) || !Ship->IsLanded() || !Ship->HasRampDoor() || !Ship->IsRampOpen() || !Movement || !Capsule)
		{
			if (Carried >= 0.0 && Movement) { Movement->SetMovementMode(MOVE_Falling); }
			*this = {};
			return false;
		}
		const FSpaceShipClass& Kind = Ship->Class();
		const FVector Up = Ship->GetActorUpVector();
		const double Half = Capsule->GetScaledCapsuleHalfHeight();
		if (Carried >= 0.0)
		{
			Carried += Dt;
			const double T = FMath::Clamp(Carried / CarrySeconds, 0.0, 1.0);
			Movement->StopMovementImmediately();
			Who.SetActorLocation(Ship->FromShipM(FMath::Lerp(FromM, ToM, FMath::SmoothStep(0.0, 1.0, T))) + Up * (Half + 2.0));
			if (T >= 1.0)
			{
				Movement->SetMovementMode(MOVE_Falling); // (two centimetres)
				*this = {};
			}
			return true;
		}
		const FVector Feet = Ship->ToShipM(Who.GetActorLocation() - Up * Half);
		const FVector By = Kind.ByRamp(Feet);
		const FVector Out = Kind.RampOut.GetSafeNormal2D(UE_SMALL_NUMBER, FVector(-1.0, 0.0, 0.0));
		const double Floor = Kind.bSideRamp ? 0.0 : Kind.DoorM.Z;
		const double Along = -FVector::DotProduct(Ship->GetActorTransform().InverseTransformVectorNoScale(PushCm), Out);
		if (!ByHinge(By, Floor, Kind.RampHalfM))
		{
			Pushed = 0.0;
			return false;
		}
		if (!Push(Along, Who.GetVelocity().Size(), Dt)) { return false; }
		UWorld* World = Who.GetWorld();
		FCollisionQueryParams Query(FName(TEXT("RampHelp")), false, &Who);
		FString InTheWay;
		TArray<FHitResult> Ahead;
		const double Radius = Capsule->GetScaledCapsuleRadius();
		const FQuat Stand = FRotationMatrix::MakeFromZ(Up).ToQuat();
		const FVector On = Ship->GetActorTransform().TransformVectorNoScale(-Out * FMath::Sign(Along));
		World->SweepMultiByChannel(Ahead, Who.GetActorLocation(), Who.GetActorLocation() + On * 60.0, Stand, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, Half), Query);
		for (const FHitResult& Hit : Ahead)
		{
			const FVector At = Ship->ToShipM(Hit.ImpactPoint);
			InTheWay += FString::Printf(TEXT("%s of %s at %.2f/%.2f/%.2f; "), *GetNameSafe(Hit.GetComponent()), *GetNameSafe(Hit.GetActor()), At.X, At.Y, At.Z);
		}
		if (Pushed < PersonSeconds && Ahead.ContainsByPredicate([](const FHitResult& Hit) { return Cast<APawn>(Hit.GetActor()) != nullptr; })) { return false; }
		Pushed = 0.0;
		// How high the deck lies, or outside the hinge the ramp: no place on top of a crate.
		const FVector ToeBy = Kind.ByRamp(Kind.BoardM);
		const double Slope = (Floor - ToeBy.Z) / FMath::Max(-ToeBy.X, 1.0);
		if (InTheWay.IsEmpty()) { InTheWay = TEXT("nothing found"); }
		const FVector Across = FVector::CrossProduct(FVector::UpVector, Out);
		for (const FVector2D& Try : Tries())
		{
			const FVector Over = Ship->FromShipM(Feet - Out * (FMath::Sign(Along) * Try.X) + Across * Try.Y);
			FHitResult Under;
			if (!World->LineTraceSingleByChannel(Under, Over + Up * 60.0, Over - Up * 110.0, ECC_Pawn, Query) || Under.bStartPenetrating || (Under.ImpactNormal | Up) < 0.8) { continue; }
			if (World->OverlapBlockingTestByChannel(Under.ImpactPoint + Up * (Half + 8.0), Stand, ECC_Pawn, FCollisionShape::MakeCapsule(Radius, Half), Query)) { continue; }
			ToM = Ship->ToShipM(Under.ImpactPoint);
			const FVector ToBy = Kind.ByRamp(ToM);
			if (FMath::Abs(ToBy.Z - (Floor + Slope * FMath::Min(ToBy.X, 0.0))) > 0.3) { continue; }
			// (Not through a wall of hers or a door that is shut.)
			FHitResult Wall;
			if (Ship->ActorLineTraceSingle(Wall, Ship->FromShipM(Feet) + Up * 130.0, Under.ImpactPoint + Up * 130.0, ECC_Pawn, Query)) { continue; }
			FromM = Feet;
			Carried = 0.0;
			Movement->SetMovementMode(MOVE_None);
			UE_LOG(LogTemp, Warning, TEXT("[ramp] held up at %.2f/%.2f/%.2f in the ship, taken over to %.2f/%.2f/%.2f; in the way: %s"), Feet.X, Feet.Y, Feet.Z, ToM.X, ToM.Y, ToM.Z, *InTheWay);
			return true;
		}
		UE_LOG(LogTemp, Warning, TEXT("[ramp] held up at %.2f/%.2f/%.2f in the ship and no free place near; in the way: %s"), Feet.X, Feet.Y, Feet.Z, *InTheWay);
		return false;
	}
};
