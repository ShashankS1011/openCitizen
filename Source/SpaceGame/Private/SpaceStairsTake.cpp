#include "SpaceDailyTake.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/GameModeBase.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCharacter.h"
#include "SpaceReviewCamera.h"
#include "SpaceSite.h"

namespace
{
	/** From, To: how far up the run they go, cm from its middle; Side: across it; Later: seconds. The feet of the flight are towards the camera. */
	struct FClimber { const TCHAR* Role; double From, To, Side, Aslant, Speed, Later; };
	const FClimber Climbers[] = {
		{TEXT("colonist"), -760., 560., -255., 0., 128., .2},
		{TEXT("trader"), 560., -760., -165., 0., 124., .4},
		{TEXT("mechanic"), -860., 560., -75., 0., 410., 3.4},  // (running, as whoever flees does: so they were found in the stairs up to the knee)
		{TEXT("colonist"), -760., 560., 70., 190., 118., .9},  // (across it, so that each foot has another part of a tread)
		{TEXT("trader"), 560., -860., 110., 0., 410., 11.},
		{TEXT("mechanic"), 560., -760., 265., 0., 132., 1.6},
	};

	/** How high the flight is there: ten steps of 20 cm on 40, a landing, and ten more (groundworks_kit.py). */
	double Tread(const double X)
	{
		const auto Steps = [](const double In) { return 20.*FMath::Clamp(FMath::FloorToDouble(In/40.)+1., 0., 10.); };
		return X < 120. ? Steps(X+520.) : 200.+Steps(X-120.);
	}
}

bool FSpaceDailyTake::OnStairs() const
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("OnStairs"));
	return bOn && Stage == 775;
}

void FSpaceDailyTake::BeginStairs(ASpaceSite& Site)
{
	AActor* Stand = Set.Get();
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Art/Modular/groundworks_kit/SM_gw_concrete_grand_stairs_8m.SM_gw_concrete_grand_stairs_8m"));
	if (!Stand || !Mesh) { UE_LOG(LogTemp, Error, TEXT("[stairs] the wide steps are not in this game")); return; }
	const FVector Up = Base.GetUnitAxis(EAxis::Z);
	// (X from here on is up the flight, away from the camera. A little above the paving, or the two flicker.)
	Base = FTransform(FRotationMatrix::MakeFromXZ(-Base.GetUnitAxis(EAxis::X), Up).ToQuat(), Base.GetLocation()+Up*2.);
	UStaticMeshComponent* Flight = NewObject<UStaticMeshComponent>(Stand);
	Flight->SetMobility(EComponentMobility::Movable);
	Flight->SetStaticMesh(Mesh);
	Flight->SetupAttachment(Stand->GetRootComponent());
	Flight->SetCollisionProfileName(TEXT("BlockAll"));
	Flight->RegisterComponent();
	Flight->SetWorldTransform(Base);
	UWorld* World = Site.GetWorld();
	FActorSpawnParameters Params;
	Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
	Params.ObjectFlags |= RF_Transient;
	for (int32 I = 0; I < UE_ARRAY_COUNT(Climbers); ++I)
	{
		const FClimber& Each = Climbers[I];
		const FVector At = Base.TransformPosition(FVector(Each.From, Each.Side, Tread(Each.From)+3.)), Face = Base.TransformVectorNoScale(FVector(Each.To > Each.From ? 1. : -1., 0., 0.));
		ASpaceNpc* Person = World->SpawnActor<ASpaceNpc>(ASpaceNpc::StaticClass(), At, Face.Rotation(), Params);
		if (!Person) { continue; }
		Person->SetActorTickEnabled(false);
		Person->Site = &Site;
		const uint32 Seed = 7717u+static_cast<uint32>(I)*613u;
		Person->Stand(Each.Role, Seed, At, Face, Up, Site.PlaceIndex(), true, Seed);
		Person->BodyMesh()->RemoveTickPrerequisiteActor(Person);
		if (AGameModeBase* Director = World->GetAuthGameMode()) { Person->BodyMesh()->AddTickPrerequisiteActor(Director); }
		Person->SetNearFaceSlotIndex(Company.Num());
		Person->ReadyForCloseup(true);
		FPlayer& Player = Company.AddDefaulted_GetRef();
		Player.Who = Person; Player.Cast = I;
	}
	Csv = TEXT("time,who,x,y,z,tread,ball_l,ball_r\n");
}

void FSpaceDailyTake::StepStairs(ASpaceSite& Site, ASpaceCharacter& Walker, ACameraActor& Camera, const double Time, const double Dt, const double Duration)
{
	const FVector Up = Base.GetUnitAxis(EAxis::Z);
	for (FPlayer& Player : Company)
	{
		ASpaceNpc* Person = Player.Who.Get();
		if (!Person) { continue; }
		const FClimber& Each = Climbers[Player.Cast];
		Person->NearCm = 320.;
		if (!Player.bPlaced)
		{
			FVector Ground = Person->FloorAt;
			Person->FloorUnder(Person->FloorAt, Ground);
			Person->Place(Ground, Person->Facing);
			Player.bPlaced = true;
		}
		if (!Person->HasAppearance() && Person->ReadyForCloseup(true)) { Person->BuildAppearance(); }
		if (!Person->HasAppearance()) { continue; }
		double Goes = 0.;
		FVector Look = Person->Facing;
		Person->bSoftSteps = true;
		if (Time > Each.Later && !Player.bSent)
		{
			// (By the way anybody is sent: its points on the floor that is found for them.)
			Player.bSent = true;
			for (const double Part : {.5, 1.})
			{
				const double X = FMath::Lerp(Each.From, Each.To, Part);
				const FVector At = Base.TransformPosition(FVector(X, Each.Side+Each.Aslant*Part, Tread(X)));
				FVector Ground;
				Person->Way.Add(Person->FloorUnder(At, Ground) ? Ground : At);
			}
		}
		if (!Person->Way.IsEmpty())
		{
			Goes = Each.Speed*(Each.Speed < 200. ? Person->GetActorScale3D().X : 1.);
			if (Person->FollowRoute(Goes, Dt)) { Look = Person->MoveDir; } else { Goes = 0.; }
		}
		Person->Present(Dt, Goes, Goes > 0. ? Person->MoveDir : FVector::ZeroVector, Look, false);
		// (Their feet as they came out of the last frame.)
		const FVector Is = Base.InverseTransformPosition(Person->FloorAt);
		const double Here = Tread(Is.X);
		double Ball[2];
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const FVector Foot = Base.InverseTransformPosition(Person->BodyMesh()->GetSocketLocation(Side ? TEXT("ball_r") : TEXT("ball_l")));
			Ball[Side] = Foot.Z-Tread(Foot.X);
			Deepest = FMath::Min(Deepest, Ball[Side]);
			SunkFor += Ball[Side] < -5. ? Dt : 0.;
		}
		// (One riser either way: the middle of them passes the edge before the foot does.)
		OffFor += FMath::Abs(Is.Z-Here) > 24. ? Dt : 0.;
		Csv += FString::Printf(TEXT("%.3f,%d,%.1f,%.1f,%.1f,%.0f,%.1f,%.1f\n"), Time, Player.Cast, Is.X, Is.Y, Is.Z, Here, Ball[0], Ball[1]);
		++Rows;
	}
	Walker.GetRootComponent()->SetHiddenInGame(true, true);
	SpaceReviewCamera::Track(Camera, Walker, [Frame=Base, bSecond=Time > .5*Duration](ACameraActor& Lens, ASpaceCharacter&)
	{
		// From before the lowest step, and then from over the side wall, where one sees the treads and the feet on them.
		const FVector Eye = bSecond ? FVector(-330., -590., 430.) : FVector(-1010., -150., 185.), To = bSecond ? FVector(-250., -60., 120.) : FVector(-250., 0., 150.);
		const FVector At = Frame.TransformPosition(Eye);
		Lens.SetActorLocationAndRotation(At, FRotationMatrix::MakeFromXZ(Frame.TransformPosition(To)-At, Frame.GetUnitAxis(EAxis::Z)).ToQuat());
		Lens.GetCameraComponent()->SetFieldOfView(64.f);
	});
}

bool FSpaceDailyTake::FinishStairs(FString& Note) const
{
	int32 There = 0;
	for (const FPlayer& Player : Company)
	{
		const ASpaceNpc* Person = Player.Who.Get();
		There += Person && FMath::Abs(Base.InverseTransformPosition(Person->FloorAt).X-Climbers[Player.Cast].To) < 120.;
	}
	Note = FString::Printf(TEXT("stairs: people=%d rows=%d arrived=%d deepest foot %.1f cm, %.1f s of a foot more than 5 cm in a tread, %.1f s with no tread under them"), Company.Num(), Rows, There, Deepest, SunkFor, OffFor);
	UE_LOG(LogTemp, Display, TEXT("[stairs] %s"), *Note);
	return Rows > 200 && There == Company.Num() && OffFor < .3;
}
