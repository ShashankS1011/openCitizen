#include "SpaceStopTake.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "Components/PrimitiveComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "SpaceCharacter.h"
#include "SpaceProps.h"
#include "SpaceReviewCamera.h"
#include "SpaceSite.h"

namespace
{
	enum class EGait : uint8 { Walk, Jog, Sprint };
	enum class EThen : uint8 { Stand, Back, Aside, Crouch, Aim, Jump, Reload };
	struct FStopLeg { int32 Stage; EGait Gait; double Goes; EThen Then; const TCHAR* Name; };
	const FStopLeg StopLegs[] = {
		{810, EGait::Walk, 260., EThen::Stand, TEXT("walk")}, {810, EGait::Jog, 620., EThen::Stand, TEXT("jog")}, {810, EGait::Sprint, 1050., EThen::Stand, TEXT("sprint")}, {810, EGait::Sprint, 1130., EThen::Stand, TEXT("sprint")},
		{811, EGait::Sprint, 1050., EThen::Back, TEXT("sprint, then back")}, {811, EGait::Jog, 620., EThen::Back, TEXT("jog, then back")}, {811, EGait::Sprint, 1050., EThen::Aside, TEXT("sprint, then aside")},
		{811, EGait::Sprint, 1050., EThen::Crouch, TEXT("sprint, then crouch")}, {811, EGait::Sprint, 1050., EThen::Jump, TEXT("sprint, then jump")}, {811, EGait::Sprint, 1050., EThen::Aim, TEXT("sprint with a rifle, then aim")},
		// (The platform ends at 680; the wall at its near end is at -720.)
		{812, EGait::Sprint, 1230., EThen::Stand, TEXT("sprint, 1 m to the edge")}, {812, EGait::Sprint, 1230., EThen::Stand, TEXT("sprint, 1 m to the wall")},
		{813, EGait::Sprint, 1050., EThen::Stand, TEXT("sprint, first person")}, {813, EGait::Jog, 620., EThen::Stand, TEXT("jog, first person")},
		{816, EGait::Walk, 300., EThen::Stand, TEXT("walk, looking down")}, {816, EGait::Jog, 620., EThen::Stand, TEXT("jog, looking down")}, {816, EGait::Sprint, 1050., EThen::Stand, TEXT("sprint, looking down")},
		{817, EGait::Walk, 300., EThen::Aim, TEXT("walk with a rifle, then aim")}, {817, EGait::Sprint, 1050., EThen::Aim, TEXT("sprint with a rifle, then aim")},
		{817, EGait::Jog, 620., EThen::Reload, TEXT("jog with a rifle, then a fresh magazine")}, {817, EGait::Sprint, 1050., EThen::Reload, TEXT("sprint with a rifle, then a fresh magazine")},
	};
	const FStopLeg* LegOf(int32 Stage, int32 Leg) { for (const FStopLeg& Each : StopLegs) { if (Each.Stage == Stage && !Leg--) { return &Each; } } return nullptr; }
}

void FSpaceStopTake::Begin(const int32 Id, ASpaceSite& Site, const FVector& Floor, const FVector& Front)
{
	End();
	*this = {};
	Stage = Id;
	Base = FTransform(FRotationMatrix::MakeFromXZ(Front, Site.GetActorUpVector()).ToQuat(), Floor);
	if (Stage != 812) { return; }
	FActorSpawnParameters Params;
	Params.ObjectFlags |= RF_Transient;
	AActor* Stand = Site.GetWorld()->SpawnActor<AActor>(AActor::StaticClass(), FTransform::Identity, Params);
	USceneComponent* Root = NewObject<USceneComponent>(Stand);
	Root->SetMobility(EComponentMobility::Movable);
	Stand->SetRootComponent(Root);
	Root->RegisterComponent();
	Root->SetWorldTransform(Base);
	Set = Stand;
	const auto Block = [&](const FVector& Size, const FVector& At)
	{
		USceneComponent* Part = SpaceBuild::AddShape(Stand, Root, TEXT("Cube"), Size, FVector::ZeroVector, FRotator::ZeroRotator, FLinearColor(.24f, .25f, .26f), .1f, .7f, FLinearColor::Black);
		Part->SetWorldLocationAndRotation(Base.TransformPosition(At), Base.GetRotation());
		if (UPrimitiveComponent* Solid = ::Cast<UPrimitiveComponent>(Part)) { Solid->SetCollisionProfileName(TEXT("BlockAll")); }
	};
	Block(FVector(260., 1430., High+20.), FVector(0., -35., .5*High-10.));
	Block(FVector(260., 30., 220.), FVector(0., -735., High+110.));
}

void FSpaceStopTake::End() { if (AActor* Stand = Set.Get()) { Stand->Destroy(); } }

void FSpaceStopTake::Weigh(ASpaceCharacter& Walker)
{
	const UStaticMeshComponent* Gun = nullptr;
	for (const USceneComponent* Child : Walker.GetMesh()->GetAttachChildren())
	{
		const UStaticMeshComponent* Piece = ::Cast<UStaticMeshComponent>(Child);
		if (Piece && Piece->GetStaticMesh() && Piece->GetStaticMesh()->GetName().Contains(TEXT("rifle")) && Piece->GetAttachSocketName().ToString().Contains(TEXT("hand"))) { Gun = Piece; break; }
	}
	if (!Gun) { return; }
	if (Phase == 0) { Grip = Gun->GetRelativeLocation(); return; }
	const double Gap = FVector::Dist(Gun->GetRelativeLocation(), Grip);
	const double Points = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Gun->GetForwardVector(), Walker.LookDirection()), -1., 1.)));
	Off = FMath::Max(Off, Gap); OffFrames += Gap > 1.;
	Aimed = Walker.IsAiming() ? Aimed+1. : 0.;
	if (Aimed > 14.) { Barrel = FMath::Max(Barrel, Points); }
	if (Aimed > 0. && Aimed < 17.) { Row += FString::Printf(TEXT(" %.1f/%.1f"), Gap, Points); }
}

void FSpaceStopTake::Step(ASpaceCharacter& Walker, ACameraActor& Camera, const double Time, const double Dt)
{
	ASpaceCharacter::FCommands Cmd;
	const FVector Up = Base.GetUnitAxis(EAxis::Z), At = Base.InverseTransformPosition(Walker.GetActorLocation()), Goes = Base.InverseTransformVectorNoScale(Walker.GetVelocity());
	const FStopLeg* Is = LegOf(Stage, Leg);
	if (Time <= 0.) { Cmd.Select = 0; From = At.Y; }
	else if (Is)
	{
		const double Way = Leg & 1 ? -1. : 1., Runs = Goes.Y*Way;
		const bool bRifle = Is->Then == EThen::Aim || Is->Then == EThen::Reload;
		Clock += Dt;
		if (Stage == 817) { Weigh(Walker); }
		const double Holds = Stage == 817 ? 1.7 : .7, Stays = Stage == 817 ? (Is->Then == EThen::Reload ? 4.2 : 2.8) : Is->Then == EThen::Stand ? 1.9 : 2.4;
		if (Stage == 816 && Bowed < 1.08) { const double By = FMath::Min(1.08-Bowed, 2.7*Dt); Cmd.PitchRad = -By; Bowed += By; }
		if (Phase == 0)
		{
			// Right about, and a moment's rest.
			if (Clock <= Dt*1.5) { Cmd.Select = bRifle ? 2 : 0; }
			if (Leg && Turned < UE_DOUBLE_PI) { Cmd.YawRad = FMath::Min(UE_DOUBLE_PI-Turned, 4.6*Dt); Turned += Cmd.YawRad; }
			if (Clock > (bRifle ? 2. : Leg ? 1.3 : .5)) { Phase = 1; Clock = 0.; From = At.Y; }
		}
		else if (Phase == 1)
		{
			Cmd.Forward = 1.; Cmd.bRun = Is->Gait == EGait::Sprint; Cmd.bWalk = Is->Gait == EGait::Walk;
			if ((At.Y-From)*Way >= Is->Goes || Clock > 4.)
			{
				Cmd.Forward = 0.; Cmd.bRun = Cmd.bWalk = false;
				Phase = 2; Clock = 0.; From = At.Y; Speed = Goes.Size2D(); bRuled = false; Low = Top = 0.; Asked = Runs;
			}
		}
		else
		{
			if (Is->Then != EThen::Stand && Clock >= .1)
			{
				if (Clock < .1+Dt) { Asked = Runs; Cmd.bToggleCrouch = Is->Then == EThen::Crouch; Cmd.bJump = Is->Then == EThen::Jump; }
				if (Stage == 817) { Cmd.bFire = Is->Then == EThen::Aim ? Clock > .8 && Clock < 1.1 : Clock < .4; Cmd.bReload = Is->Then == EThen::Reload && Clock >= .7 && Clock < .7+Dt; }
				if (Clock < Holds) { Cmd.Forward = Is->Then == EThen::Back ? -1. : 0.; Cmd.Right = Is->Then == EThen::Aside ? 1. : 0.; Cmd.bAim = Is->Then == EThen::Aim; }
				if (Is->Then == EThen::Crouch && Clock >= 1.5 && Clock < 1.5+Dt) { Cmd.bToggleCrouch = true; }
			}
			if (const APlayerController* Whose = Walker.GetWorld()->GetFirstPlayerController(); Whose && Whose->PlayerCameraManager)
			{
				const double Sees = FVector::DotProduct(Whose->PlayerCameraManager->GetCameraLocation()-Walker.GetActorLocation(), Up);
				if (Clock <= Dt*1.5) { Eye = Sees; }
				Low = FMath::Min(Low, Sees-Eye); Top = FMath::Max(Top, Sees-Eye);
			}
			// (They have it their way once nothing is left of the old one: standing, or off the other way, or aside.)
			const bool bJumps = Is->Then == EThen::Jump;
			if (!bRuled && (bJumps ? Walker.GetCharacterMovement()->IsFalling() : Is->Then == EThen::Back ? Runs <= 0. : Is->Then == EThen::Aside ? FMath::Abs(Goes.X) > 100. : Runs < 12.))
			{
				bRuled = true; ++Done;
				const FString Line = FString::Printf(TEXT("%s: let go at %.0f cm/s, %.0f cm and %.2f s to %s, %.0f cm/s when asked"), Is->Name, Speed, (At.Y-From)*Way, Clock,
					bJumps ? TEXT("being in the air") : Is->Then == EThen::Back ? TEXT("turning back") : Is->Then == EThen::Aside ? TEXT("going aside") : TEXT("standing"), Asked);
				UE_LOG(LogTemp, Display, TEXT("[stop] %s"), *Line);
				Said += Line+TEXT("; ");
			}
			if (Clock > Stays)
			{
				if (Stage == 817)
				{
					UE_LOG(LogTemp, Display, TEXT("[gun] %s: %.1f cm off the grip at the most, %d frames over 1 cm; with the sight up the barrel is %.2f deg off the look at the most; from the first frame of aiming, cm/deg:%s"),
						Is->Name, Off, OffFrames, Barrel, *Row);
					Off = Barrel = Aimed = 0.; OffFrames = 0; Row.Reset();
				}
				UE_LOG(LogTemp, Display, TEXT("[stop] %s: stands %.0f cm on, %.0f cm from the height they started at; the view went %.1f down and %.1f up"), Is->Name, (At.Y-From)*Way,
					At.Z-Walker.GetCharacterMovement()->GetCharacterOwner()->GetDefaultHalfHeight()-(Stage == 812 ? High : 0.), -Low, Top);
				++Leg; Phase = 0; Clock = Turned = 0.;
			}
		}
	}
	Walker.Script = Cmd;
	if (FirstPerson(Stage)) { return; }
	SpaceReviewCamera::Track(Camera, Walker, [Frame=Base, bHigh=Stage==812](ACameraActor& Lens, ASpaceCharacter& Pilot)
	{
		const FVector Now = Frame.InverseTransformPosition(Pilot.GetActorLocation());
		const FVector Pivot = Frame.TransformPosition(FVector(0., Now.Y, bHigh ? 190. : 84.)), From = Frame.TransformPosition(FVector(430., Now.Y+40., bHigh ? 240. : 118.));
		Lens.SetActorLocationAndRotation(From, FRotationMatrix::MakeFromXZ(Pivot-From, Frame.GetUnitAxis(EAxis::Z)).ToQuat());
		Lens.GetCameraComponent()->SetFieldOfView(66.f);
	});
}

bool FSpaceStopTake::Finish(FString& Note) const
{
	int32 Legs = 0;
	while (LegOf(Stage, Legs)) { ++Legs; }
	Note = FString::Printf(TEXT("%d of %d: %s"), Done, Legs, *Said);
	return Done == Legs;
}
