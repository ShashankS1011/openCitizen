#include "SpaceLookTake.h"

#include "PlanetActor.h"
#include "SpaceMetaHuman.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "Animation/SkeletalMeshActor.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/DirectionalLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "HAL/FileManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
	struct FView { FVector Eye, Look; float Lens; };
	// Metres in the Wyvern's own axes: ahead, right, up.
	const FView Outside[] = {
		{{19., -14., 4.}, {2., 0., .6}, 50.f}, {{6.5, -8.5, 1.2}, {2., -1.5, .7}, 48.f}, {{-15., -11., 3.4}, {-3., 0., .8}, 50.f},
		{{-13.5, .6, 1.}, {-6.5, 0., 1.2}, 55.f}, {{-2., -10., 5.5}, {-2.5, -3., 1.2}, 46.f}, {{12.5, 2.6, 1.9}, {7., 0., .9}, 48.f},
		{{26., 44., 3.}, {12., 30., 1.5}, 55.f}, {{4., 22.5, 2.2}, {11., 29., 1.6}, 50.f}};
	const FView Inside[] = {
		{{-10., -.8, 1.7}, {-6.6, 0., 1.55}, 60.f}, {{-1.6, -.2, 1.5}, {-4.2, .9, 1.}, 70.f}, {{-4.6, 0., 1.5}, {0., 0., 1.35}, 70.f},
		{{.6, -.4, 1.5}, {3., 1.2, 1.4}, 72.f}, {{2.4, .6, 1.5}, {2.6, -1.4, 1.2}, 72.f}, {{.6, .5, 1.5}, {.6, -1.2, 1.2}, 72.f},
		{{4.3, 0., 1.5}, {7.4, 0., 1.}, 72.f}, {{6.2, -.3, 1.3}, {7.3, 1.1, .7}, 74.f}};
	const FView Pad[] = {
		{{15., -13., 3.2}, {6., -9., -1.5}, 58.f}, {{-16., 9., 2.4}, {-9., 9.5, -1.5}, 58.f}, {{0., -15.5, 5.}, {0., -8., -1.5}, 60.f}, {{13., 12., .4}, {8., 7., -1.4}, 60.f}};
	// The big ships hang beside the pad: the frigate, behind it the light carrier, behind that the fleet carrier.
	const FView Fleet[] = {
		{{80., 14., 18.}, {57., 60., 13.}, 55.f}, {{98., 78., 46.}, {36., 130., 33.}, 55.f}, {{14., 96., 37.}, {24., 118., 33.}, 55.f},
		{{160., 120., 96.}, {0., 260., 66.}, 58.f}, {{-37., 214., 67.}, {-34., 240., 62.}, 60.f}, {{104., 214., 72.}, {66., 242., 63.}, 58.f}};
	// The Shrike, in her own axes: shut, then with her service bay open, then from the pilot's eye.
	const FView Shrike[] = {
		{{13., -9., 2.4}, {-.5, 0., .3}, 46.f}, {{0., 14., 1.6}, {-1., 0., .3}, 66.f}, {{-15., -8.5, 4.}, {-3., 0., .4}, 46.f}, {{9.5, 3.2, .9}, {3.8, 0., .35}, 48.f},
		{{-1., -7., 3.2}, {-3.4, -.6, .8}, 52.f}, {{-14.5, 2.5, 1.8}, {-7., 0., .5}, 50.f}, {{1.09, 0., 1.32}, {4., 0., 1.12}, 78.f}, {{1.09, 0., 1.32}, {1.9, 0., .72}, 78.f}};
	// The other two of the yard hang in the air: bow, side, stern, from above, near; from the sixth on, their rooms and the seats.
	const FView Kestrel[] = {
		{{30., -17., 6.}, {1.5, 1., 1.2}, 42.f}, {{0., -46., 3.}, {1., 0., 1.4}, 44.f}, {{-33., -15., 8.}, {-1., 1., 1.2}, 42.f}, {{10., 8., 40.}, {0., 3., 0.}, 50.f},
		{{19., -10., 3.2}, {10.5, -3.8, 1.1}, 46.f}, {{-21., 2., 2.6}, {-12., .2, 1.}, 52.f},
		{{10.12, -3.8, 1.52}, {20.12, -3.8, -.2}, 78.f}, {{10.12, -3.8, 1.52}, {11.1, -3.8, .95}, 78.f}, {{7.22, -3.8, 1.76}, {17., -3.8, -.6}, 78.f}};
	// The same ship on her wheels on the pad, seen by somebody who stands there; then from both seats.
	const FView Parked[] = {
		{{25., -13., .2}, {3., -1.2, 1.1}, 58.f}, {{1., -31., .2}, {.5, 0., 1.3}, 62.f}, {{-26., -12., .6}, {-3., 0., 1.4}, 58.f}, {{21.5, -7.5, .1}, {14., -3.6, .4}, 52.f},
		{{20., 10.5, .1}, {11.5, 4.7, .5}, 55.f}, {{17., -9.5, -.4}, {8.5, -3.6, -.7}, 52.f},
		{{10.12, -3.8, 1.52}, {20.12, -3.8, .6}, 78.f}, {{10.12, -3.8, 1.52}, {11.1, -3.8, .95}, 78.f}, {{7.22, -3.8, 1.76}, {17., -3.8, .3}, 78.f}};
	const FView Nightjar[] = {
		{{33., -17., 7.}, {1.5, .5, 1.2}, 42.f}, {{0., -54., 3.}, {-.5, 0., 2.}, 44.f}, {{-38., -17., 10.}, {-1., 0., 1.4}, 42.f}, {{6., 8., 48.}, {-1., 0., 0.}, 50.f},
		{{23., -8., 3.}, {13., -1., .9}, 46.f}, {{-23., -3.5, 1.4}, {-11., -.4, 1.3}, 58.f},
		{{6.6, 0., 1.72}, {12., 0., 1.1}, 78.f}, {{8.55, -1.08, 1.60}, {9.6, -.78, 1.05}, 78.f}, {{10.79, 0., 1.60}, {20.79, 0., -.12}, 78.f}, {{10.79, 0., 1.60}, {11.8, 0., 1.03}, 78.f}};
	const FView Halcyon[] = {
		{{50., -29., 11.}, {2., 1., 3.2}, 44.f}, {{0., -80., 4.}, {0., 0., 3.2}, 46.f}, {{-52., -26., 13.}, {-2., 0., 3.4}, 44.f}, {{62., 0., 4.6}, {0., 0., 3.4}, 46.f},
		{{35., -13., 5.4}, {19.5, -.6, 3.2}, 46.f}, {{-34., -7., 1.8}, {-19., -.4, 3.4}, 58.f},
		{{12.9, 0., 4.9}, {20., 0., 4.2}, 78.f}, {{18.8, -.4, 4.9}, {12., .4, 4.2}, 78.f}, {{20.09, 0., 4.5}, {30.09, 0., 2.7}, 78.f}, {{20.09, 0., 4.5}, {21.1, 0., 3.93}, 78.f}};
	constexpr int32 FirstInside = 6;
	const TCHAR* const Makes[] = {TEXT("wyvern_v7"), TEXT("shrike_v7"), TEXT("kestrel_v7"), TEXT("nightjar_v7"), TEXT("halcyon_v7"), TEXT("sovereign_v7"), TEXT("foundry_v7"), TEXT("bastion_v7")};
	struct FGuest { const TCHAR* Mesh; FVector At; };
	const FGuest Yard[] = {{TEXT("/Game/Art/Ships/V7/Shrike/SM_shrike_v7_hull_static"), {12., 32., 0.}}, {TEXT("/Game/Art/Ships/V7/Halcyon/SM_halcyon_v7_hull_static"), {-30., 46., 0.}}};
	const FGuest Line[] = {{TEXT("/Game/Ships/Halcyon/SM_ship_halcyon"), {60., 60., 12.}}, {TEXT("/Game/Ships/Bastion/SM_ship_bastion"), {40., 130., 30.}}, {TEXT("/Game/Ships/Citadel/SM_ship_citadel"), {0., 260., 60.}}};

	TConstArrayView<FView> Views(const int32 Id)
	{
		return Id == 907 ? TConstArrayView<FView>(Shrike) : Id == 910 ? TConstArrayView<FView>(Kestrel) : Id == 916 ? TConstArrayView<FView>(Parked) : Id == 911 ? TConstArrayView<FView>(Nightjar) : Id == 914 ? TConstArrayView<FView>(Halcyon) : Id == 905 ? TConstArrayView<FView>(Fleet) : Id == 900 ? TConstArrayView<FView>(Outside) : Id == 901 ? TConstArrayView<FView>(Inside) : TConstArrayView<FView>(Pad);
	}
}

void FSpaceLookTake::Start(const int32 Id, ASpaceShip& Ship)
{
	*this = FSpaceLookTake();
	if (Id == 907)
	{
		// (Finish gives the usual ship back.)
		Ship.SetClass(TEXT("shrike_v7"));
		Changed = &Ship;
	}
	if (Id == 908 || Id == 910 || Id == 911 || Id == 914)
	{
		// All of them hang well clear of the ground, the largest too, with the same sun and sky.
		Changed = &Ship;
		if (Id != 908) { Ship.SetClass(Id == 910 ? TEXT("kestrel_v7") : Id == 911 ? TEXT("nightjar_v7") : TEXT("halcyon_v7")); }
		Berth = FTransform(Ship.GetActorQuat(), Ship.GetActorLocation()+Ship.GetActorUpVector()*40000.);
		return;
	}
	if (Id == 916)
	{
		// (Her legs are a fifth of a metre longer than the Wyvern's, who was parked here.)
		Changed = &Ship;
		Ship.SetClass(TEXT("kestrel_v7"));
		Berth = FTransform(Ship.GetActorQuat(), Ship.GetActorLocation()+Ship.GetActorUpVector()*20.);
		return;
	}
	Ship.SnapParts(1., Id == 902 ? 0. : 1.);
	if (Id != 900 && Id != 905) { return; }
	// The other makers' hulls wear the same skins. They stand on the grass beside the pad.
	for (const FGuest& Hull : Id == 905 ? TConstArrayView<FGuest>(Line) : TConstArrayView<FGuest>(Yard))
	{
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, Hull.Mesh);
		if (!Mesh) { continue; }
		const FVector Up = Ship.GetActorUpVector(), Spot = Ship.FromShipM(Hull.At);
		FHitResult Hit;
		const FVector Floor = Id == 900 && Ship.GetWorld()->LineTraceSingleByChannel(Hit, Spot+Up*1500., Spot-Up*3000., ECC_WorldStatic) ? FVector(Hit.ImpactPoint) : Spot;
		AStaticMeshActor* Guest = Ship.GetWorld()->SpawnActor<AStaticMeshActor>(Floor, Ship.GetActorRotation());
		if (!Guest) { continue; }
		Guest->SetMobility(EComponentMobility::Movable);
		Guest->GetStaticMeshComponent()->SetStaticMesh(Mesh);
		Guest->SetActorEnableCollision(false);
		if (Id == 900) { Guest->SetActorLocation(Floor-Up*(Mesh->GetBoundingBox().Min.Z-60.)); }
		Guests.Add(Guest);
	}
}

// Built ground at a level with its neighbours: a pad or a road, not meadow, whose plants stand in front of the people.
static bool Paved(const UWorld& World, const FVector& Spot, const FVector& Up)
{
	FHitResult Hit;
	return World.LineTraceSingleByChannel(Hit, Spot+Up*160., Spot-Up*120., ECC_WorldStatic) && Hit.GetActor() && !Hit.GetActor()->IsA<APlanetActor>()
		&& FMath::Abs((Hit.ImpactPoint-Spot)|Up) < 60.;
}

// The middle of a row whose people, and the lenses at these distances before them, all stand on the pad with nothing between.
static FVector PavedSpot(const UWorld& World, const FVector& At, const FVector& Ahead, const FVector& Up, const double Width, const TConstArrayView<double> Lenses)
{
	const FVector Side = Up^Ahead;
	FVector Best = At;
	double BestScore = -1.e9;
	for (int32 Ring = 0; Ring <= 8; ++Ring)
	{
		for (int32 Turn = 0; Turn < (Ring ? 16 : 1); ++Turn)
		{
			const FVector Middle = At+(Ahead*FMath::Cos(Turn*UE_PI/8.)+Side*FMath::Sin(Turn*UE_PI/8.))*Ring*400.;
			double Score = -.1*Ring;
			for (int32 Step = -3; Step <= 3; ++Step)
			{
				const FVector Foot = Middle+Side*(Step*Width/6.);
				FHitResult Hit;
				Score += Paved(World, Foot, Up) ? 1. : 0.;
				Score -= World.LineTraceSingleByChannel(Hit, Foot+Up*110.-Ahead*330., Foot+Up*110.+Ahead*330., ECC_Visibility) ? 2. : 0.;
				for (const double Away : Lenses)
				{
					Score += Paved(World, Foot+Ahead*Away, Up) ? .4 : 0.;
					Score -= World.LineTraceSingleByChannel(Hit, Foot+Up*120., Foot+Up*140.+Ahead*Away, ECC_Visibility) ? .6 : 0.;
				}
			}
			if (Score > BestScore) { BestScore = Score; Best = Middle; }
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[look] the row stands %.0f m from where it was asked, score %.1f of %.1f"), FVector::Dist(Best, At)/100., BestScore, 7.+2.8*Lenses.Num());
	return Best;
}

void FSpaceLookTake::StartPeople(const int32 Id, ASpaceSite& Site, const FVector& At, const FVector& Forward, const FVector& InUp)
{
	*this = FSpaceLookTake();
	Up = InUp;
	Ahead = FVector::VectorPlaneProject(Forward, Up).GetSafeNormal();
	Side = Up^Ahead;
	const TCHAR* Roles[] = {TEXT("worker"), TEXT("citizen"), TEXT("mechanic"), TEXT("traveller"), TEXT("trader"), TEXT("colonist"), TEXT("bartender"), TEXT("medbay_medic")};
	if (Id == 915) { Middle = PavedSpot(*Site.GetWorld(), At, Ahead, Up, 200., TArray<double>{150., 480.}); return; }
	const int32 Count = Id == 903 ? 6 : 8;
	const double Spacing = Id == 903 ? 230. : 120.;
	const FVector Centre = PavedSpot(*Site.GetWorld(), At, Ahead, Up, Spacing*Count, Id == 903 ? TArray<double>{330., 1600.} : TArray<double>{150.});
	for (int32 Index = 0; Index < Count; ++Index)
	{
		const FVector Spot = Centre+Side*((Index-.5*(Count-1))*Spacing);
		FHitResult Hit;
		const FVector Floor = Site.GetWorld()->LineTraceSingleByChannel(Hit, Spot+Up*160., Spot-Up*260., ECC_WorldStatic) ? FVector(Hit.ImpactPoint) : Spot;
		const FString Role = Roles[Index];
		const uint32 Seed = 9103u+Id*131u+Index*1187u;
		ASpaceNpc* Person = Site.GetWorld()->SpawnActor<ASpaceNpc>();
		if (!Person) { continue; }
		Person->Stand(Role, Seed, Floor, Ahead, Up);
		Row.Add(Person);
		if (Id != 903) { continue; }
		const FString Cut = SpaceMetaHuman::StreetFigure(Role, static_cast<int32>(Seed), FString());
		USkeletalMesh* Mesh = Cut.IsEmpty() ? nullptr : LoadObject<USkeletalMesh>(nullptr, *Cut);
		if (!Mesh) { UE_LOG(LogTemp, Warning, TEXT("[look] no distant figure for %s"), *Role); continue; }
		// (The meshes face their own +Y.)
		ASkeletalMeshActor* Double = Site.GetWorld()->SpawnActor<ASkeletalMeshActor>(Floor+Side*105., FRotationMatrix::MakeFromYZ(Ahead, Up).Rotator());
		if (!Double) { continue; }
		USkeletalMeshComponent* Figure = Double->GetSkeletalMeshComponent();
		Figure->SetSkeletalMesh(Mesh);
		SpaceMetaHuman::PaintStreetFigure(Figure->CreateDynamicMaterialInstance(0), Role, static_cast<int32>(Seed), FString());
		SpaceMetaHuman::PutOnHeadwear(Figure, Double, Role, static_cast<int32>(Seed), FString());
		Doubles.Add(Double);
	}
}

void FSpaceLookTake::StartSkins(ASpaceSite& Site, ASpaceShip& Ship)
{
	*this = FSpaceLookTake();
	UWorld* World = Site.GetWorld();
	Up = Ship.GetActorUpVector();
	Middle = Ship.FromShipM(FVector(-10., 17., -1.45));
	Room = Ship.FromShipM(FVector(-5.6, 0., 0.));
	RoomAhead = Ship.GetActorForwardVector();
	float Best = 0.f;
	for (TActorIterator<ADirectionalLight> It(World); It; ++It)
	{
		const auto* Light = It->GetLightComponent();
		if (Light && Light->IsVisible() && Light->Intensity > Best) { Best = Light->Intensity; ToSun = -It->GetActorForwardVector(); }
	}
	// Faces to the sun, a little turned so that they keep their shape. The far lens stands on the pad if any way allows it.
	const FVector Sunward = FVector::VectorPlaneProject(ToSun, Up).GetSafeNormal(UE_SMALL_NUMBER, Ship.GetActorForwardVector());
	const FVector Asked = Middle;
	double BestWay = -1.e9;
	for (const FVector& Place : {FVector(-10., 17., -1.45), FVector(10., 17., -1.45), FVector(-10., -17., -1.45), FVector(10., -17., -1.45), FVector(-24., 0., -1.45), FVector(26., 0., -1.45)})
	{
		for (const double Turn : {35., -35., 20., -20., 50., -50., 65., -65.})
		{
			const FVector Way = Sunward.RotateAngleAxis(Turn, Up), From = Ship.FromShipM(Place);
			double Score = -.004*FMath::Abs(FMath::Abs(Turn)-35.);
			FHitResult Hit;
			for (const double Across : {-160., 0., 160.})
			{
				const FVector Foot = From+(Up^Way)*Across;
				Score += Paved(*World, Foot, Up) ? 2. : 0.;
				for (const double Away : {500., 1000., 1500., 2500., 4000.}) { Score += Paved(*World, Foot+Way*Away, Up) ? (Away > 1500. ? .3 : 1.) : 0.; }
				Score -= World->LineTraceSingleByChannel(Hit, Foot+Up*140.+Way*60., Foot+Up*160.+Way*1500., ECC_Visibility) ? 4. : 0.;
				Score -= World->LineTraceSingleByChannel(Hit, Foot+Up*140.+Way*1500., Foot+Up*170.+Way*4000., ECC_Visibility) ? 1.5 : 0.;
			}
			if (Score > BestWay) { BestWay = Score; Ahead = Way; Middle = From; }
		}
	}
	UE_LOG(LogTemp, Display, TEXT("[look] skins stand %.0f m from the usual place, score %.1f"), FVector::Dist(Middle, Asked)/100., BestWay);
	Side = Up^Ahead;
	// From the fairest to the darkest.
	struct FWho { const TCHAR* Role; const TCHAR* Head; };
	const FWho Four[] = {{TEXT("senate_aide"), TEXT("MHC_senate_aide")}, {TEXT("guard"), TEXT("TallMale_Head01")}, {TEXT("citizen"), TEXT("ShortFemale_Head0")}, {TEXT("citizen"), TEXT("TallFemale_Head0")}};
	for (int32 Index = 0; Index < 8; ++Index)
	{
		const FWho& Who = Four[Index%4];
		uint32 Seed = 38329u;
		for (int32 Try = 0; Try < 400 && !SpaceMetaHuman::HeadOf(Who.Role, static_cast<int32>(Seed)).Contains(Who.Head); ++Try) { Seed += 613u; }
		const bool bRoom = Index >= 4;
		const FVector Spot = bRoom ? Room+(Up^RoomAhead)*((Index-5.5)*62.) : Middle+Side*((Index-1.5)*105.);
		FHitResult Hit;
		const FVector Floor = World->LineTraceSingleByChannel(Hit, Spot+Up*(bRoom ? 90. : 160.), Spot-Up*260., ECC_WorldStatic) ? FVector(Hit.ImpactPoint) : Spot;
		ASpaceNpc* Person = World->SpawnActor<ASpaceNpc>();
		if (!Person) { continue; }
		Person->Stand(Who.Role, Seed, Floor, bRoom ? RoomAhead : Ahead, Up);
		Row.Add(Person);
		UE_LOG(LogTemp, Display, TEXT("[look] skin %d: %s %u %s"), Index, Who.Role, Seed, *SpaceMetaHuman::HeadOf(Who.Role, static_cast<int32>(Seed)));
		if (bRoom) { continue; }
		const FString Cut = SpaceMetaHuman::StreetFigure(Who.Role, static_cast<int32>(Seed), FString());
		USkeletalMesh* Mesh = Cut.IsEmpty() ? nullptr : LoadObject<USkeletalMesh>(nullptr, *Cut);
		ASkeletalMeshActor* Double = Mesh ? World->SpawnActor<ASkeletalMeshActor>(Floor, FRotationMatrix::MakeFromYZ(Ahead, Up).Rotator()) : nullptr;
		if (!Double) { continue; }
		USkeletalMeshComponent* Figure = Double->GetSkeletalMeshComponent();
		Figure->SetSkeletalMesh(Mesh);
		SpaceMetaHuman::PaintStreetFigure(Figure->CreateDynamicMaterialInstance(0), Who.Role, static_cast<int32>(Seed), FString());
		SpaceMetaHuman::PutOnHeadwear(Figure, Double, Who.Role, static_cast<int32>(Seed), FString());
		Double->SetActorHiddenInGame(true);
		Doubles.Add(Double);
	}
	// The shade: a board between them and the sun that only the light sees.
	AStaticMeshActor* Board = World->SpawnActor<AStaticMeshActor>(Middle+Up*110.+ToSun*450., FRotationMatrix::MakeFromZ(ToSun).Rotator());
	if (!Board) { return; }
	Board->SetMobility(EComponentMobility::Movable);
	Board->GetStaticMeshComponent()->SetStaticMesh(LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")));
	Board->SetActorScale3D(FVector(9., 9., .1));
	Board->SetActorEnableCollision(false);
	Board->SetActorHiddenInGame(true);
	Guests.Add(Board);
}

void FSpaceLookTake::StepSkins(ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	for (const auto& Who : Row) { if (Who.IsValid()) { Who->HoldForTake(false, true); } }
	constexpr int32 Count = 13;
	const double Span = Duration/Count, Away[] = {500., 1500., 4000.};
	const int32 Shot = Time <= 0. ? 0 : FMath::Clamp(static_cast<int32>(Time/Span), 0, Count-1);
	const bool bRoom = Shot == 12, bShade = Shot >= 6 && !bRoom, bFar = !bRoom && Shot%2;
	for (int32 Index = 0; Index < Row.Num(); ++Index) { if (Row[Index].IsValid()) { Row[Index]->SetActorHiddenInGame(Index < 4 && bFar); } }
	for (const auto& Double : Doubles) { if (Double.IsValid()) { Double->SetActorHiddenInGame(!bFar); } }
	for (const auto& Board : Guests) { if (Board.IsValid()) { Board->GetStaticMeshComponent()->SetCastHiddenShadow(bShade); } }
	const FVector Look = bRoom ? Room+Up*140. : Middle+Up*120.;
	const FVector Lens = Look+(bRoom ? RoomAhead*330. : Ahead*Away[Shot%6/2])+Up*(bRoom ? 10. : 30.);
	Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Look-Lens, Up).Rotator());
	// (A longer lens further off, so that a face stays large enough to judge.)
	const float Lenses[] = {55.f, 26.f, 11.f};
	Camera.GetCameraComponent()->SetFieldOfView(bRoom ? 55.f : Lenses[Shot%6/2]);
	if (Time > 0. && Stills < Count && Time >= (Stills+.85)*Span)
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("look_906_%02d.png"), Stills++), false, false);
	}
}

void FSpaceLookTake::StepPeople(const int32 Id, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	for (const auto& Who : Row) { if (Who.IsValid()) { Who->HoldForTake(false, true); } }
	if (Row.IsEmpty()) { return; }
	const int32 Each = Id == 903 ? 3 : 2, Count = Row.Num()*Each;
	const double Span = Duration/Count;
	const int32 Shot = Time <= 0. ? 0 : FMath::Clamp(static_cast<int32>(Time/Span), 0, Count-1);
	const ASpaceNpc* Who = Row[Shot/Each].Get();
	if (!Who) { return; }
	const int32 Kind = Shot%Each;
	const FVector Foot = Who->FloorPoint(), Pair = Foot+Side*52.;
	FVector Look, Lens;
	double Angle = 40.;
	if (Id == 903)
	{
		// The two together from close by, at the distance of the switch through a long lens, and from behind.
		Look = Pair+Up*98.;
		Lens = Look+(Kind == 2 ? -Ahead*330. : Ahead*(Kind == 1 ? 1600. : 330.))+Up*22.;
		Angle = Kind == 1 ? 11. : 52.;
	}
	else if (Kind == 0)
	{
		const USkeletalMeshComponent* Body = Who->FindComponentByClass<USkeletalMeshComponent>();
		Look = Body && Body->GetBoneIndex(TEXT("head")) != INDEX_NONE ? Body->GetBoneLocation(TEXT("head"))+Up*3. : Foot+Up*160.;
		Lens = Look+Ahead*92.+Side*(Shot/Each%2 ? 34. : -34.)+Up*3.;
		Angle = 30.;
	}
	else
	{
		Look = Foot+Up*112.;
		Lens = Look+Ahead*150.+Side*(Shot/Each%2 ? 70. : -70.)+Up*22.;
	}
	Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Look-Lens, Up).Rotator());
	Camera.GetCameraComponent()->SetFieldOfView(Angle);
	if (Time > 0. && Stills < Count && Time >= (Stills+.8)*Span)
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("look_%d_%02d.png"), Id, Stills++), false, false);
	}
}

// Every head that anybody may get, one after the other on the same spot. Each is found by asking for people of a role until
// one of them has it, so what is shown is what the game hands out.
struct FFaceInUse { const TCHAR* Role; const TCHAR* Head; };
static const FFaceInUse FacesInUse[] = {
	{TEXT("citizen"), TEXT("AverageFemale_Head01")}, {TEXT("citizen"), TEXT("AverageFemale_Head02")}, {TEXT("citizen"), TEXT("AverageMale_Head01")}, {TEXT("citizen"), TEXT("AverageMale_Head02")},
	{TEXT("citizen"), TEXT("ShortFemale_Head01")}, {TEXT("citizen"), TEXT("ShortFemale_Head02")}, {TEXT("citizen"), TEXT("ShortMale_Head01")}, {TEXT("citizen"), TEXT("ShortMale_Head02")},
	{TEXT("citizen"), TEXT("TallFemale_Head01")}, {TEXT("citizen"), TEXT("TallFemale_Head02")}, {TEXT("citizen"), TEXT("TallMale_Head01")}, {TEXT("citizen"), TEXT("TallMale_Head02")},
	{TEXT("citizen"), TEXT("MHC_colonist")}, {TEXT("dock_master"), TEXT("MHC_dock_master")}, {TEXT("engineer"), TEXT("MHC_engineer")}, {TEXT("guard"), TEXT("MHC_guard")},
	{TEXT("mechanic"), TEXT("MHC_mechanic")}, {TEXT("medbay_medic"), TEXT("MHC_medbay_medic")}, {TEXT("citizen"), TEXT("MHC_merchant")}, {TEXT("citizen"), TEXT("MHC_meridian_citizen_a")},
	{TEXT("officer"), TEXT("MHC_officer")}, {TEXT("pilot"), TEXT("MHC_pilot")}, {TEXT("citizen"), TEXT("MHC_senate_aide")}, {TEXT("citizen"), TEXT("MHC_trader")}};

void FSpaceLookTake::StepHeads(ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	constexpr int32 People = UE_ARRAY_COUNT(FacesInUse), Count = People*2;
	const double Span = Duration/Count;
	const int32 Shot = Time <= 0. ? 0 : FMath::Clamp(static_cast<int32>(Time/Span), 0, Count-1), Now = Shot/2;
	UWorld* World = Camera.GetWorld();
	// The next two are there already, out of the picture, while their hair and skin arrive.
	for (; Row.Num() < FMath::Min(People, Now+3);)
	{
		const FFaceInUse& Face = FacesInUse[Row.Num()];
		const FString Head = FString(TEXT("_"))+Face.Head;
		uint32 Seed = 7043u;
		bool bFound = false;
		for (int32 Try = 0; Try < 4000 && !bFound; ++Try)
		{
			Seed += 613u;
			bFound = (TEXT("_")+SpaceMetaHuman::HeadOf(Face.Role, static_cast<int32>(Seed))).Contains(Head);
		}
		UE_LOG(LogTemp, Display, TEXT("[look] face %d: %s %s %u, scale %.3f%s"), Row.Num(), Face.Role, Face.Head, Seed, SpaceMetaHuman::BodyScale(Face.Role, static_cast<int32>(Seed)), bFound ? TEXT("") : TEXT(", NOT IN USE"));
		ASpaceNpc* Person = bFound ? World->SpawnActor<ASpaceNpc>() : nullptr;
		if (Person)
		{
			const FVector Spot = Middle-Ahead*(140.*(Row.Num()%3));
			FHitResult Hit;
			Person->Stand(Face.Role, Seed, World->LineTraceSingleByChannel(Hit, Spot+Up*160., Spot-Up*260., ECC_WorldStatic) ? FVector(Hit.ImpactPoint) : Spot, Ahead, Up);
			++Shown;
		}
		Row.Add(Person);
	}
	for (int32 Index = 0; Index < Row.Num(); ++Index)
	{
		if (!Row[Index].IsValid()) { continue; }
		if (Index < Now) { Row[Index]->Destroy(); continue; }
		Row[Index]->HoldForTake(false, true);
		// (Hidden people lose their detail: those who wait stand behind, covered by nobody but not looked at either.)
		Row[Index]->SetActorHiddenInGame(Index != Now && Time-Now*2*Span > Span*.6);
	}
	const ASpaceNpc* Who = Row[Now].Get();
	if (Who)
	{
		const USkeletalMeshComponent* Body = Who->FindComponentByClass<USkeletalMeshComponent>();
		const FVector Foot = Who->FloorPoint();
		const bool bWhole = Shot%2 == 1;
		const FVector Look = bWhole ? Foot+Up*96. : Body && Body->GetBoneIndex(TEXT("head")) != INDEX_NONE ? Body->GetBoneLocation(TEXT("head"))+Up*5. : Foot+Up*160.;
		const FVector Lens = Look+(bWhole ? Ahead*480. : Ahead*130.+Side*24.)+Up*(bWhole ? 20. : 2.);
		Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Look-Lens, Up).Rotator());
		Camera.GetCameraComponent()->SetFieldOfView(bWhole ? 42.f : 26.f);
	}
	if (Time > 0. && Stills < Count && Time >= (Stills+.85)*Span)
	{
		if (Who)
		{
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("look_915_%02d_%s_%d.png"), Stills/2, FacesInUse[Stills/2].Head, Stills%2), false, false);
		}
		++Stills;
	}
}

// Black blades stood beside two heads for a frame when the camera cut to them. Three kinds of cut, twice each: from
// people out of sight, from the same people far off, and from far off with the detail of their heads held still.
void FSpaceLookTake::StepCuts(ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	for (const auto& Who : Row) { if (Who.IsValid()) { Who->HoldForTake(false, true); } }
	if (Row.IsEmpty()) { return; }
	constexpr int32 Cuts = 6, Frames = 3;
	const double Span = Duration/Cuts;
	const int32 Now = Time <= 0. ? 0 : FMath::Clamp(static_cast<int32>(Time/Span), 0, Cuts-1);
	const int32 Kind = Now/2;
	const bool bNear = Time > 0. && Time-Now*Span > Span*.7;
	const ASpaceNpc* Pair[] = {Row[(Now*2)%Row.Num()].Get(), Row[(Now*2+1)%Row.Num()].Get()};
	if (!Pair[0] || !Pair[1]) { return; }
	const FVector Look = (Pair[0]->FloorPoint()+Pair[1]->FloorPoint())*.5+Up*140.;
	const FVector Lens = bNear ? Look+Ahead*210.+Up*8. : Kind == 0 ? Look+Ahead*210. : Look+Ahead*4000.+Up*60.;
	const FVector To = bNear || Kind ? Look-Lens : Ahead;
	Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(To, Up).Rotator());
	Camera.GetCameraComponent()->SetFieldOfView(55.f);
	for (const ASpaceNpc* Who : Pair)
	{
		TInlineComponentArray<USkeletalMeshComponent*> Meshes(Who);
		for (USkeletalMeshComponent* Mesh : Meshes) { if (Kind == 2) { Mesh->SetForcedLOD(1); } }
	}
	if (!bNear) { Cut = -1; return; }
	if (Cut != Now) { Cut = Now; FramesSince = 0; }
	if (FramesSince < Frames)
	{
		for (const ASpaceNpc* Who : Pair)
		{
			TInlineComponentArray<USkeletalMeshComponent*> Meshes(Who);
			for (const USkeletalMeshComponent* Mesh : Meshes)
			{
				UE_LOG(LogTemp, Display, TEXT("[look] cut %d frame %d: %s detail %d, last drawn %.2f s ago"), Now, FramesSince, *GetNameSafe(Mesh->GetSkeletalMeshAsset()), Mesh->GetPredictedLODLevel(), Mesh->GetWorld()->GetTimeSeconds()-Mesh->GetLastRenderTimeOnScreen());
			}
		}
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("look_909_%d_%d.png"), Now, FramesSince), false, false);
		++Stills;
	}
	++FramesSince;
}

void FSpaceLookTake::StepMakes(ASpaceShip& Ship, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	constexpr int32 Each = 3, Count = UE_ARRAY_COUNT(Makes)*Each;
	const double Span = Duration/Count;
	const int32 Shot = Time <= 0. ? 0 : FMath::Clamp(static_cast<int32>(Time/Span), 0, Count-1);
	if (Shot/Each != Make)
	{
		Make = Shot/Each;
		Ship.SetClass(Makes[Make]);
	}
	Ship.SnapParts(0., 0.);
	Ship.SetActorLocationAndRotation(Berth.GetLocation(), Berth.GetRotation(), false, nullptr, ETeleportType::ResetPhysics);
	// Ahead and to port, behind and to port, and what the pilot sees. The distance follows the size of the ship.
	const FSpaceShipClass& Kind = Ship.Class();
	const int32 View = Shot%Each;
	const FVector Way = View == 0 ? FVector(1., -.72, .34).GetSafeNormal() : FVector(-1., -.72, .42).GetSafeNormal();
	const FVector LookM = View == 2 ? Kind.EyeM+FVector(3., 0., -.55) : Kind.HullMiddleM;
	const FVector LensM = View == 2 ? Kind.EyeM : Kind.HullMiddleM+Way*Kind.HullHalfM.Size()*2.35;
	const FVector Look = Ship.FromShipM(LookM), Lens = Ship.FromShipM(LensM);
	Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Look-Lens, Ship.GetActorUpVector()).Rotator());
	Camera.GetCameraComponent()->SetFieldOfView(View == 2 ? 80.f : 42.f);
	if (Time > 0. && Stills < Count && Time >= (Stills+.85)*Span)
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("look_908_%02d_%s.png"), Stills, Makes[Stills/Each]), false, false);
		++Stills;
	}
}

void FSpaceLookTake::Step(const int32 Id, ASpaceShip& Ship, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	if (Id == 906) { StepSkins(Camera, ShotDir, Time, Duration); return; }
	if (Id == 908) { StepMakes(Ship, Camera, ShotDir, Time, Duration); return; }
	if (Id == 909) { StepCuts(Camera, ShotDir, Time, Duration); return; }
	if (Id == 915) { StepHeads(Camera, ShotDir, Time, Duration); return; }
	if (IsPeople(Id)) { StepPeople(Id, Camera, ShotDir, Time, Duration); return; }
	const auto Shots = Views(Id);
	const double Each = Duration/Shots.Num();
	const int32 Shot = Time <= 0. ? 0 : FMath::Clamp(static_cast<int32>(Time/Each), 0, Shots.Num()-1);
	const FView& View = Shots[Shot];
	if (Id == 907) { Ship.SetDrive(TEXT("service"), Shot >= 3 && Shot < 6 ? 1. : 0.); }
	if (Id == 910 || Id == 911 || Id == 914 || Id == 916)
	{
		// (The ramps are down for the pictures of the sterns.)
		Ship.SnapParts(Id == 916 ? 1. : 0., (Id == 911 || Id == 914) && Shot == 5 ? 1. : 0.);
		Ship.SetActorLocationAndRotation(Berth.GetLocation(), Berth.GetRotation(), false, nullptr, ETeleportType::ResetPhysics);
	}
	// A little sideways travel shows how the light runs over the bevels.
	const double Slide = Id >= 907 && Shot >= FirstInside ? 0. : FMath::Clamp(Time/Each-Shot, 0., 1.)-.5;
	const FVector Look = Ship.FromShipM(View.Look), Up = Ship.GetActorUpVector();
	FVector Lens = Ship.FromShipM(View.Eye);
	const FVector Way = (Look-Lens).GetSafeNormal();
	Lens += (Up^Way).GetSafeNormal()*(Slide*FMath::Min(90., .10*FVector::Dist(Look, Lens)));
	Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Look-Lens, Up).Rotator());
	Camera.GetCameraComponent()->SetFieldOfView(View.Lens);
	if (Time > 0. && Stills < Shots.Num() && Time >= (Stills+.8)*Each)
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("look_%d_%02d.png"), Id, Stills++), false, false);
	}
}

bool FSpaceLookTake::Finish(const int32 Id, FString& Note)
{
	const int32 Beside = Guests.Num();
	if (Changed.IsValid()) { Changed->SetClass(TEXT("wyvern_v7")); }
	Changed.Reset();
	for (const auto& Guest : Guests) { if (Guest.IsValid()) { Guest->Destroy(); } }
	Guests.Reset();
	if (IsPeople(Id))
	{
		const int32 People = Row.Num(), Far = Doubles.Num();
		for (const auto& Who : Row) { if (Who.IsValid()) { Who->Destroy(); } }
		for (const auto& Double : Doubles) { if (Double.IsValid()) { Double->Destroy(); } }
		Row.Reset(); Doubles.Reset();
		Note = FString::Printf(TEXT("%d people, %d distant figures, %d pictures"), People, Far, Stills);
		if (Id == 915) { Note = FString::Printf(TEXT("%d faces in use of %d asked for"), Shown, UE_ARRAY_COUNT(FacesInUse)); return Shown >= 12 && Stills == 2*UE_ARRAY_COUNT(FacesInUse); }
		if (Id == 909) { return People == 8 && Stills == 18; }
		if (Id == 906) { return People == 8 && Far == 4 && Beside == 1 && Stills == 13; }
		return Id == 903 ? Far == 6 && Stills == 18 : People == 8 && Stills == 16;
	}
	Note = FString::Printf(TEXT("%d pictures, %d other hulls"), Stills, Beside);
	if (Id == 908) { return Stills == UE_ARRAY_COUNT(Makes)*3; }
	return Stills == Views(Id).Num() && Beside == (Id == 900 ? 2 : Id == 905 ? 3 : 0);
}
