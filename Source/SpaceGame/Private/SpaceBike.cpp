#include "SpaceBike.h"

#include "SpaceOptions.h"
#include "SpaceGameMode.h"

#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "InputCoreTypes.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"

namespace
{
	const TCHAR* BikeMeshPath = TEXT("/Game/Vehicles/Bike/SM_bike.SM_bike");

	// From Tools/blender/make_bike.py (its report.json): metres forward, right and up from the
	// ground under the saddle.
	const FVector RiderEyeM(0.35, 0.0, 1.64);
	const FVector HeadlightM(1.18, 0.0, 0.77);
	const FVector StandBesideM(0.05, -0.75, 0.0); // on its left
	constexpr double HipsM = 0.92;                // the rider's hip joints, above the bike's origin
	constexpr double HoverM = 0.5;
	constexpr double HoverAboardM = 0.12;         // inside the ship there is a ceiling

	constexpr double CruiseCm = 6000.0;           // 60 m/s, 216 km/h
	constexpr double BoostCm = 9500.0;
	constexpr double ReverseCm = 1000.0;
	constexpr double MouseRadPerCount = 0.0016;

	/** Where the rider's limbs go, in the rider's own space (see FSpaceRidePose): from the report's stand-in rider. */
	FSpaceRidePose RidePose(const double FeetM)
	{
		FSpaceRidePose Pose;
		Pose.LeanDeg = 20.f;
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const double Left = Side == 0 ? 1.0 : -1.0;
			const auto At = [Left, FeetM](const double Forward, const double Out, const double Up)
			{
				return FVector(Left * Out * 100.0, Forward * 100.0, (Up - FeetM) * 100.0);
			};
			Pose.Knee[Side] = At(0.378, 0.30, 0.815);
			Pose.Ankle[Side] = At(0.34, 0.27, 0.378);
			Pose.Elbow[Side] = At(0.305, 0.293, 1.173);
			Pose.Wrist[Side] = At(0.55, 0.29, 1.06);
		}
		return Pose;
	}
}

ASpaceBike::ASpaceBike()
{
	PrimaryActorTick.bCanEverTick = true;
	// After the ship, so that left aboard it is carried before it draws.
	PrimaryActorTick.TickGroup = TG_PostPhysics;
	Frame = CreateDefaultSubobject<USceneComponent>(TEXT("Frame"));
	Frame->SetMobility(EComponentMobility::Movable);
	SetRootComponent(Frame);

	Body = CreateDefaultSubobject<UStaticMeshComponent>(TEXT("Body"));
	Body->SetupAttachment(Frame);
	Body->SetMobility(EComponentMobility::Movable);
	// The model's nose points along its +Y, as the ship's does.
	Body->SetRelativeRotation(FRotator(0.0, -90.0, 0.0));
	Body->SetCollisionProfileName(TEXT("BlockAll"));
	Body->SetCanEverAffectNavigation(false);

	Headlight = CreateDefaultSubobject<USpotLightComponent>(TEXT("Headlight"));
	Headlight->SetupAttachment(Frame);
	Headlight->SetRelativeLocation(HeadlightM * 100.0 + FVector(12.0, 0.0, 0.0));
	Headlight->SetRelativeRotation(FRotator(-8.0, 0.0, 0.0));
	Headlight->SetIntensityUnits(ELightUnits::Lumens);
	Headlight->SetIntensity(0.f);
	Headlight->SetOuterConeAngle(32.f);
	Headlight->SetInnerConeAngle(14.f);
	Headlight->SetAttenuationRadius(9000.f);
	Headlight->SetCastShadows(false);

	Eye = CreateDefaultSubobject<UCameraComponent>(TEXT("Eye"));
	Eye->SetupAttachment(Frame);
	Eye->SetUsingAbsoluteLocation(true);
	Eye->SetUsingAbsoluteRotation(true);
	Eye->SetFieldOfView(80.f);
	Eye->SetConstraintAspectRatio(false);
	Eye->bUsePawnControlRotation = false;
}

planet::Vec3d ASpaceBike::EyePositionM() const
{
	return PlanetUnreal::ToPlanetPosition(Eye->GetComponentLocation());
}

bool ASpaceBike::IsAboardShip(const FVector& AtCm) const
{
	return Ship && Ship->IsInCabin(AtCm + GetActorUpVector() * 60.0);
}

FVector ASpaceBike::SurfaceUnder(const FVector& AtCm, const FVector& UpCm) const
{
	FCollisionQueryParams Query(FName(TEXT("BikeGround")), true, this);
	if (Rider)
	{
		Query.AddIgnoredActor(Rider);
	}
	FHitResult Hit;
	// (From waist height down: what is overhead, a wing or the ship's tail, is not what it rides on.)
	// A ball a hand and a half across is dropped, not a point: a ramp of open treads or a
	// grating is a floor to the cushion, where a point would fall through the gaps.
	if (GetWorld()->SweepSingleByChannel(Hit, AtCm + UpCm * 90.0, AtCm - UpCm * 500.0, FQuat::Identity, ECC_WorldStatic,
		FCollisionShape::MakeSphere(18.f), Query) && !Hit.bStartPenetrating)
	{
		// Water is not solid, but the cushion rides on it.
		const planet::Vec3d P = Planet->ToPlanetM(Hit.ImpactPoint);
		const double Radius = Planet->Terrain().radiusM();
		return planet::length(P) < Radius ? Planet->FromPlanetM(planet::normalized(P) * Radius) : Hit.ImpactPoint;
	}
	const planet::TerrainModel& Terrain = Planet->Terrain();
	const planet::Vec3d Dir = planet::normalized(Planet->ToPlanetM(AtCm));
	const planet::TerrainSample Sample = Terrain.sampleAt(Dir);
	const double Level = Sample.underWater() ? static_cast<double>(Sample.waterHeightM) : Sample.heightM;
	return Planet->FromPlanetM(Dir * (Terrain.radiusM() + Level));
}

void ASpaceBike::Park(APlanetActor* InPlanet, const planet::Vec3d& GroundDir, const planet::Vec3d& Heading)
{
	Planet = InPlanet;
	if (!Body->GetStaticMesh())
	{
		// Loaded here, not when the class is set up (see ASpaceShip::Park).
		Body->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, BikeMeshPath));
	}
	const planet::TerrainModel& Terrain = Planet->Terrain();
	const planet::Vec3d Up = planet::normalized(GroundDir);
	const planet::Vec3d Ahead = planet::normalized(Heading - Up * planet::dot(Heading, Up));
	SetActorLocationAndRotation(Planet->FromPlanetM(Up * (Terrain.radiusM() + FMath::Max(Terrain.heightAt(Up), 0.0))),
		FRotationMatrix::MakeFromXZ(PlanetUnreal::Direction(Ahead), PlanetUnreal::Direction(Up)).Rotator());
	SmoothUp = PlanetUnreal::Direction(Up);
	SpeedCm = 0.0;
	RiseCm = 0.0;
}

void ASpaceBike::Mount(ASpaceCharacter* Character)
{
	if (!Character || Rider || !Planet)
	{
		return;
	}
	Rider = Character;
	APlayerController* Player = Cast<APlayerController>(Character->GetController());
	if (bStowed)
	{
		DetachFromActor(FDetachmentTransformRules::KeepWorldTransform);
		bStowed = false;
	}
	// The body's middle goes where its hip joints will sit on the saddle. (Standing, the hips
	// are 94.5 cm above the soles and the middle of the body 88.)
	const double FeetM = HipsM - 0.945;
	Character->StartRiding(this, FVector(0.0, 0.0, (FeetM + 0.88) * 100.0), RidePose(FeetM));
	SmoothUp = GetActorUpVector();
	ViewYawRad = 0.0;
	ViewPitchRad = 0.0;
	Headlight->SetIntensity(900000.f);
	if (Player)
	{
		Player->Possess(this);
	}
}

void ASpaceBike::Dismount()
{
	if (!Rider)
	{
		return;
	}
	ASpaceCharacter* Character = Rider;
	Rider = nullptr;
	APlayerController* Player = Cast<APlayerController>(GetController());
	SpeedCm = 0.0;
	Headlight->SetIntensity(0.f);

	// The bike settles onto its skids where it is; in the ship's cabin it is the ship's from then on.
	const bool bAboard = IsAboardShip(GetActorLocation());
	const FVector UpCm = bAboard ? Ship->GetActorUpVector() : Planet->UpAt(GetActorLocation());
	const FVector Ground = SurfaceUnder(GetActorLocation(), UpCm);
	const FVector Ahead = FVector::VectorPlaneProject(GetActorForwardVector(), UpCm).GetSafeNormal();
	SetActorLocationAndRotation(Ground, FRotationMatrix::MakeFromXZ(Ahead, UpCm).Rotator());
	RiseCm = 0.0;
	RiseSpeedCm = 0.0;
	BankRad = 0.0;
	if (bAboard)
	{
		AttachToActor(Ship, FAttachmentTransformRules::KeepWorldTransform);
		bStowed = true;
	}

	// The rider steps off on the left.
	Character->StopRiding();
	const double HalfHeightCm = Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FVector Beside = GetActorTransform().TransformPositionNoScale(StandBesideM * 100.0);
	if (bAboard)
	{
		Character->SetActorLocation(Beside + UpCm * (HalfHeightCm + 3.0));
		Character->StandUpAboard(Ahead);
	}
	else
	{
		Character->Place(Planet, planet::normalized(PlanetUnreal::ToPlanetPosition(Beside)),
			planet::normalized(PlanetUnreal::ToPlanetPosition(Ahead * 100.0)));
	}
	if (Player)
	{
		Player->Possess(Character);
	}
}

ASpaceBike::FCommands ASpaceBike::ReadInput() const
{
	FCommands Commands;
	const APlayerController* Player = Cast<APlayerController>(GetController());
	if (!Player || ASpaceGameMode::IsMenuOpen(this))
	{
		return Commands;
	}
	const auto Held = [Player](const FKey& Key) { return Player->IsInputKeyDown(Key) ? 1.0 : 0.0; };
	Commands.Throttle = Held(EKeys::W) - Held(EKeys::S);
	Commands.Steer = Held(EKeys::D) - Held(EKeys::A);
	Commands.bBoost = Player->IsInputKeyDown(EKeys::LeftShift);
	Commands.bLeave = Player->WasInputKeyJustPressed(EKeys::F);
	Commands.bSwapView = Player->WasInputKeyJustPressed(EKeys::V);
	float MouseX = 0.f;
	float MouseY = 0.f;
	Player->GetInputMouseDelta(MouseX, MouseY);
	Commands.LookYawRad = static_cast<double>(MouseX) * MouseRadPerCount * FSpaceOptions::Get().LookSpeed;
	Commands.LookPitchRad = FSpaceOptions::Get().Pitch(static_cast<double>(MouseY)) * MouseRadPerCount * FSpaceOptions::Get().LookSpeed;
	return Commands;
}

void ASpaceBike::Tick(const float DeltaSeconds)
{
	Super::Tick(DeltaSeconds);
	if (!Planet || !Rider)
	{
		return; // parked: it stands where it was left, or rides with the ship it was left in
	}
	// The world it is ridden on is whichever is nearest.
	if (const ASpaceGameMode* Realm = GetWorld()->GetAuthGameMode<ASpaceGameMode>())
	{
		if (APlanetActor* Near = Realm->BodyAt(GetActorLocation()))
		{
			Planet = Near;
		}
	}
	const FCommands Commands = Script.IsSet() ? Script.GetValue() : ReadInput();
	if (Commands.bLeave)
	{
		Dismount();
		return;
	}
	if (Commands.bSwapView)
	{
		bThirdPerson = !bThirdPerson;
	}
	const double Dt = DeltaSeconds;
	FVector Location = GetActorLocation();
	const bool bAboard = IsAboardShip(Location);
	const double ShipAwayCm = Ship ? FVector::Dist(Location, Ship->GetActorLocation()) : 1.0e9;
	const bool bNearShip = ShipAwayCm < 3000.0;
	const FVector UpCm = bAboard ? Ship->GetActorUpVector() : Planet->UpAt(Location);

	// Speed: the twist grip asks for a speed and the engine goes toward it, quicker to slow than to gather way.
	// (Walking pace aboard, and gently round the ship: there is a ramp to line up with.)
	const double TopCm = bAboard ? 300.0 : ShipAwayCm < 1500.0 ? 500.0 : bNearShip ? 900.0 : Commands.bBoost ? BoostCm : CruiseCm;
	const double Wanted = Commands.Throttle > 0.0 ? Commands.Throttle * TopCm : Commands.Throttle * ReverseCm;
	const double Rate = (FMath::Abs(Wanted) < FMath::Abs(SpeedCm) || Wanted * SpeedCm < 0.0) ? 2600.0 : 1700.0;
	SpeedCm = FMath::FInterpConstantTo(SpeedCm, Wanted, DeltaSeconds, Rate);

	// Steering: quick at a crawl, gentle at speed; the bike leans into its turns.
	const double Fast = FMath::Clamp(FMath::Abs(SpeedCm) / CruiseCm, 0.0, 1.0);
	const double YawRate = Commands.Steer * FMath::Lerp(1.7, 0.55, Fast) * (SpeedCm < -50.0 ? -1.0 : 1.0);
	FVector Ahead = FVector::VectorPlaneProject(GetActorForwardVector(), UpCm).GetSafeNormal();
	Ahead = FQuat(UpCm, YawRate * Dt).RotateVector(Ahead);
	BankRad = FMath::FInterpTo(BankRad, FMath::Clamp(YawRate * Fast * 0.75, -0.6, 0.6), DeltaSeconds, 5.f);

	// Travel, stopping short of anything solid in the way (trees, rocks, the ship's hull).
	const FVector Step = Ahead * SpeedCm * Dt;
	if (!Step.IsNearlyZero())
	{
		FCollisionQueryParams Query(FName(TEXT("BikeBody")), false, this);
		Query.AddIgnoredActor(Rider);
		FHitResult Hit;
		const FVector Chest = Location + UpCm * 95.0;
		const bool bWall = GetWorld()->SweepSingleByChannel(Hit, Chest, Chest + Step + Step.GetSafeNormal() * 60.0, FQuat::Identity, ECC_WorldStatic,
			FCollisionShape::MakeSphere(38.f), Query) && FVector::DotProduct(Hit.ImpactNormal, UpCm) < 0.6;
		// Nor will it climb a step higher than its cushion: a ledge, a boulder, the ship's hull.
		// (Nor a slope much over forty degrees: without this it would creep up the ship's side.)
		// The rise is measured over at least an arm's length ahead, so a ramp's lip is not taken for a wall.
		const FVector Probe = Step.GetSafeNormal() * FMath::Max(Step.Size(), 60.0);
		const double Climb = FVector::DotProduct(SurfaceUnder(Location + Probe, UpCm) - SurfaceUnder(Location, UpCm), UpCm);
		const bool bLedge = Climb > FMath::Max(55.0, 0.85 * Probe.Size());
		if (bWall || bLedge)
		{
			UE_LOG(LogTemp, Verbose, TEXT("[bike] stopped by %s: %s of %s, climb %.0f cm"), bWall ? TEXT("a wall") : TEXT("a ledge"),
				Hit.GetComponent() ? *Hit.GetComponent()->GetName() : TEXT("-"), Hit.GetActor() ? *Hit.GetActor()->GetName() : TEXT("-"), Climb);
			SpeedCm *= -0.15; // a thump, and a little bounce back
		}
		else
		{
			Location += Step;
		}
	}

	// The cushion: it holds the bike a set height over whatever is under it, with some give, and
	// lets go when the ground falls away faster than the bike can follow (off a crest it flies).
	const FVector Under = SurfaceUnder(Location, UpCm);
	const double Height = FVector::DotProduct(Location - Under, UpCm);
	const double Hold = (bAboard ? HoverAboardM : bNearShip ? 0.3 : HoverM) * 100.0;
	if (Height > Hold + 45.0)
	{
		RiseSpeedCm -= (bAboard ? 980.0 : Planet->SurfaceGravityCm) * Dt;
	}
	else
	{
		RiseSpeedCm += ((Hold - Height) * 42.0 - RiseSpeedCm * 9.0) * Dt;
	}
	// (However deep it finds itself in something, it is lifted out briskly, not fired out.)
	RiseSpeedCm = FMath::Min(RiseSpeedCm, 320.0);
	double NewHeight = Height + RiseSpeedCm * Dt;
	if (NewHeight < 6.0)
	{
		NewHeight = 6.0;
		RiseSpeedCm = FMath::Max(RiseSpeedCm, 0.0);
	}
	Location = Under + UpCm * NewHeight;
	RiseCm = NewHeight;

	// It lies along the surface: the slope is taken from the ground ahead, behind and to each side.
	const FVector Right = FVector::CrossProduct(UpCm, Ahead);
	const FVector Fore = SurfaceUnder(Location + Ahead * 130.0, UpCm);
	const FVector Aft = SurfaceUnder(Location - Ahead * 90.0, UpCm);
	const FVector Port = SurfaceUnder(Location - Right * 45.0, UpCm);
	const FVector Starboard = SurfaceUnder(Location + Right * 45.0, UpCm);
	FVector Lie = FVector::CrossProduct(Fore - Aft, Starboard - Port).GetSafeNormal();
	if (FVector::DotProduct(Lie, UpCm) < 0.0)
	{
		Lie = -Lie;
	}
	if (FVector::DotProduct(Lie, UpCm) < 0.5 || Height > Hold + 60.0)
	{
		Lie = UpCm; // in the air, or the samples straddle a wall: level
	}
	SmoothUp = FMath::VInterpTo(SmoothUp, Lie, DeltaSeconds, 6.f).GetSafeNormal();
	const FVector Nose = FVector::VectorPlaneProject(Ahead, SmoothUp).GetSafeNormal();
	const FQuat Attitude = FQuat(Nose, -BankRad) * FRotationMatrix::MakeFromXZ(Nose, SmoothUp).ToQuat();
	SetActorLocationAndRotation(Location, Attitude);

	// The view: from behind and above, turning with the bike but not leaning with it; or from the saddle.
	ViewYawRad = FMath::Clamp(ViewYawRad + Commands.LookYawRad, -2.6, 2.6);
	ViewPitchRad = FMath::Clamp(ViewPitchRad + Commands.LookPitchRad, -0.6, 0.9);
	if (FMath::Abs(SpeedCm) > 300.0 && Commands.LookYawRad == 0.0)
	{
		ViewYawRad = FMath::FInterpTo(ViewYawRad, 0.0, DeltaSeconds, 0.9f);
	}
	const FVector Look = FQuat(UpCm, ViewYawRad).RotateVector(Ahead);
	const FVector LookRight = FVector::CrossProduct(UpCm, Look);
	const FVector Gaze = FQuat(LookRight, -ViewPitchRad).RotateVector(Look);
	if (bThirdPerson && !bAboard)
	{
		const FVector Focus = Location + UpCm * 150.0;
		FVector From = Focus - Gaze * 620.0 + UpCm * 110.0;
		FCollisionQueryParams Query(FName(TEXT("BikeView")), false, this);
		Query.AddIgnoredActor(Rider);
		FHitResult Hit;
		if (GetWorld()->SweepSingleByChannel(Hit, Focus, From, FQuat::Identity, ECC_WorldStatic, FCollisionShape::MakeSphere(25.f), Query))
		{
			From = Hit.Location;
		}
		Eye->SetWorldLocationAndRotation(From, FRotationMatrix::MakeFromXZ((Focus + Gaze * 900.0 - From).GetSafeNormal(), UpCm).Rotator());
		Eye->SetFieldOfView(static_cast<float>(80.0 + 12.0 * Fast));
	}
	else
	{
		Eye->SetWorldLocationAndRotation(GetActorTransform().TransformPositionNoScale(RiderEyeM * 100.0),
			FRotationMatrix::MakeFromXZ(Gaze, SmoothUp).Rotator());
		Eye->SetFieldOfView(static_cast<float>(84.0 + 14.0 * Fast));
	}
}

FString ASpaceBike::InteractPrompt(const ASpaceCharacter& By) const
{
	const bool bNear = FVector::Dist(By.GetActorLocation(), GetActorLocation() + GetActorUpVector() * 90.0) < 260.0;
	const bool bShipFlying = bStowed && Ship && !Ship->IsLanded();
	return !Rider && !By.IsCarrying() && bNear && !bShipFlying ? FString(TEXT("Ride the bike")) : FString();
}

void ASpaceBike::Interact(ASpaceCharacter& By)
{
	Mount(&By);
}
