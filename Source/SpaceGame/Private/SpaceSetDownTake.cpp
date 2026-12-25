#include "SpaceSetDownTake.h"

#include "PlanetActor.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceShipStance.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/BoxComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "UnrealClient.h"

namespace
{
	struct FCase { const TCHAR* Ship; const TCHAR* Name; const TCHAR* Mesh; int32 Count; FVector At; FVector Eye; };
	const TCHAR* const Panel = TEXT("/Game/Art/Modular/MicroKitFrontier/SM_mkf_solar_wing_panel_4m");
	const TCHAR* const Crate = TEXT("/Game/Art/Modular/FrontierShanty/SM_fs_crate_cluster_a");
	const TCHAR* const Bike = TEXT("/Game/Vehicles/Bike/SM_bike");
	// Ship's axes: ahead, right; the eye in metres above the pad.
	const FCase Cases[] = {
		{TEXT("kestrel_v7"), TEXT("solar panels under the wing"), Panel, 3, {-2., 11.5, 0.}, {17., 21., 1.7}},
		{TEXT("kestrel_v7"), TEXT("a crate under the belly"), Crate, 1, {1., .5, 0.}, {17., 9., 1.2}},
		{TEXT("kestrel_v7"), TEXT("a crate under one foot"), Crate, 1, {5.8, 4.8, 0.}, {17., 11., 1.4}},
		{TEXT("kestrel_v7"), TEXT("a parked bike under the belly"), Bike, 1, {1., .5, 0.}, {17., 9., 1.2}},
		{TEXT("shrike_v7"), TEXT("a crate under the belly"), Crate, 1, {-.4, 0., 0.}, {9., 7., 1.2}},
		{TEXT("shrike_v7"), TEXT("a parked bike under the wing"), Bike, 1, {-2., 4.8, 0.}, {8., 10., 1.4}}};
}

void FSpaceSetDownTake::Start(ASpaceShip& Ship)
{
	*this = FSpaceSetDownTake();
	Pad = FTransform(Ship.GetActorQuat(), Ship.GetActorLocation()-Ship.GetActorUpVector()*Ship.StandM()*100.);
}

void FSpaceSetDownTake::Clear()
{
	for (const auto& Thing : Things) { if (Thing.IsValid()) { Thing->Destroy(); } }
	Things.Reset();
}

void FSpaceSetDownTake::Lay(ASpaceShip& Ship, const int32 Index)
{
	Clear();
	const FCase& Now = Cases[Index];
	if (Ship.HasPilot()) { Ship.UnseatPilot(); }
	Ship.SetClass(Now.Ship);
	const FVector Up = Pad.GetUnitAxis(EAxis::Z);
	UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, Now.Mesh);
	for (int32 I = 0; Mesh && I < Now.Count; ++I)
	{
		const FBox Bounds = Mesh->GetBoundingBox();
		const FVector Spot = Pad.TransformPositionNoScale((Now.At+FVector((I-.5*(Now.Count-1))*4.2, 0., 0.))*100.)-Up*Bounds.Min.Z;
		AStaticMeshActor* Thing = Ship.GetWorld()->SpawnActor<AStaticMeshActor>(Spot, Pad.Rotator());
		if (!Thing) { continue; }
		Thing->SetMobility(EComponentMobility::Movable);
		Thing->GetStaticMeshComponent()->SetStaticMesh(Mesh);
		Thing->SetActorEnableCollision(true);
		// (One plain solid of its size: what is tested is the ship, not the collision model of the crate.)
		Thing->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		UBoxComponent* Solid = NewObject<UBoxComponent>(Thing);
		Solid->SetupAttachment(Thing->GetStaticMeshComponent());
		Solid->SetMobility(EComponentMobility::Movable);
		Solid->SetBoxExtent(Bounds.GetExtent());
		Solid->SetRelativeLocation(Bounds.GetCenter());
		Solid->SetCollisionProfileName(TEXT("BlockAll"));
		Solid->SetCollisionObjectType(ECC_WorldStatic);
		Solid->RegisterComponent();
		Things.Add(Thing);
	}
	Ship.bAutoGear = false;
	Ship.PlaceInFlight(Ship.Body(), Pad.GetLocation()+Up*650., Pad.GetUnitAxis(EAxis::X), Up);
	Ship.SnapParts(1., 0.);
	if (auto* Player = Ship.GetWorld()->GetFirstPlayerController())
	{
		TActorIterator<ASpaceCharacter> Walker(Ship.GetWorld());
		if (Walker) { Ship.SeatPilot(*Walker); }
	}
}

void FSpaceSetDownTake::Step(ASpaceShip& Ship, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	const int32 Count = UE_ARRAY_COUNT(Cases);
	const double Each = Duration/Count;
	const int32 Now = FMath::Clamp(static_cast<int32>(Time/Each), 0, Count-1);
	if (Time > 0. && Now != Case) { Case = Now; Lay(Ship, Now); }
	const FCase& View = Cases[Now];
	const FVector Up = Pad.GetUnitAxis(EAxis::Z), Eye = Pad.TransformPositionNoScale(View.Eye*100.), Look = Pad.TransformPositionNoScale(FVector(View.At.X, View.At.Y, 1.)*100.);
	Camera.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Look-Eye, Up).Rotator());
	Camera.GetCameraComponent()->SetFieldOfView(58.f);
	if (auto* Player = Ship.GetWorld()->GetFirstPlayerController(); Player && Player->GetViewTarget() != &Camera) { Player->SetViewTarget(&Camera); }
	if (Case == INDEX_NONE) { return; }
	ASpaceShip::FCommands Fly;
	const double HighM = (Ship.GetActorLocation()-Pad.GetLocation()|Up)*.01-Ship.StandM();
	Fly.Up = Ship.IsLanded() ? 0. : HighM > 1.5 ? -.4 : -.2;
	Ship.Script = Fly;
	if (Shot > Case || Time < (Case+.85)*Each) { return; }
	++Shot;
	// How deep each thing reaches into a box of hers.
	double Deep = 0.;
	if (const auto* Stance = SpaceShipStance::Of(Ship.Class().Id))
	{
		for (const auto& Thing : Things)
		{
			if (!Thing.IsValid()) { continue; }
			const FBox Size = Thing->GetStaticMeshComponent()->GetStaticMesh()->GetBoundingBox();
			FBox In(ForceInit);
			for (int32 Corner = 0; Corner < 8; ++Corner)
			{
				In += Ship.ToShipM(Thing->GetActorTransform().TransformPosition(FVector(Corner&1 ? Size.Max.X : Size.Min.X, Corner&2 ? Size.Max.Y : Size.Min.Y, Corner&4 ? Size.Max.Z : Size.Min.Z)));
			}
			for (const FBox& Box : SpaceShipStance::Boxes(*Stance, Ship.StandM()))
			{
				if (Box.Intersect(In)) { Deep = FMath::Max(Deep, Box.Overlap(In).GetSize().GetMin()); }
			}
		}
	}
	Inside += Deep > .05 ? 1 : 0;
	UE_LOG(LogTemp, Display, TEXT("[set down] %s, %s: %s, her feet %.2f m above the pad, %.1f m/s, %.0f cm of it inside her"), View.Ship, View.Name,
		Ship.IsLanded() ? TEXT("landed") : TEXT("not landed"), HighM, Ship.SpeedMps(), Deep*100.);
	IFileManager::Get().MakeDirectory(*ShotDir, true);
	FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("look_914_%02d.png"), Case), false, false);
}

bool FSpaceSetDownTake::Finish(ASpaceShip& Ship, FString& Note)
{
	Clear();
	Ship.Script = ASpaceShip::FCommands();
	if (Ship.HasPilot()) { Ship.UnseatPilot(); }
	Ship.bAutoGear = true;
	Ship.SetClass(TEXT("wyvern_v7"));
	Note = FString::Printf(TEXT("%d landings over low things, %d came to rest with something inside"), Shot, Inside);
	return Shot == UE_ARRAY_COUNT(Cases) && Inside == 0;
}
