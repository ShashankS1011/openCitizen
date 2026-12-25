#include "SpaceWardrobeTake.h"

#include "SpaceSite.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

namespace
{
	// 755 the people of a port, 756 working hands and settlers.
	const TCHAR* PortRoles[] = {TEXT("citizen"), TEXT("traveller"), TEXT("citizen"), TEXT("trader"), TEXT("traveller"), TEXT("citizen"), TEXT("worker"), TEXT("bartender")};
	const TCHAR* DeckRoles[] = {TEXT("mechanic"), TEXT("worker"), TEXT("colonist"), TEXT("worker"), TEXT("engineer"), TEXT("colonist"), TEXT("worker"), TEXT("mechanic")};
	constexpr double Spacing = 105.;
}

void FSpaceWardrobeTake::Start(const int32 Id, ASpaceSite& Site, const FVector& At, const FVector& Forward, const FVector& InUp)
{
	*this = FSpaceWardrobeTake();
	Up = InUp;
	Ahead = FVector::VectorPlaneProject(Forward, Up).GetSafeNormal();
	Side = Up^Ahead;
	// -WearRoles=guard,medbay_medic fills the row with those, in turn.
	FString Wanted; TArray<FString> Asked;
	if (FParse::Value(FCommandLine::Get(), TEXT("WearRoles="), Wanted, false)) { Wanted.ParseIntoArray(Asked, TEXT(",")); }
	for (int32 Index = 0; Index < UE_ARRAY_COUNT(PortRoles); ++Index)
	{
		FVector Floor;
		const FVector Spot = At+Side*((Index-3.5)*Spacing)+Ahead*(Index%2 ? -28. : 0.);
		FHitResult Hit;
		Floor = Site.GetWorld()->LineTraceSingleByChannel(Hit, Spot+Up*160., Spot-Up*260., ECC_WorldStatic) ? FVector(Hit.ImpactPoint) : Spot;
		ASpaceNpc* Person = Site.GetWorld()->SpawnActor<ASpaceNpc>();
		if (!Person) { continue; }
		Person->Stand(Asked.IsEmpty() ? FString((Id == 755 ? PortRoles : DeckRoles)[Index]) : Asked[Index%Asked.Num()], 7001u+Id*131u+Index*977u, Floor, Ahead, Up);
		Row.Add(Person);
	}
}

void FSpaceWardrobeTake::Step(const int32 Id, ACameraActor& Camera, const FString& ShotDir, const double Time, const double Duration)
{
	for (const auto& Who : Row) { if (Who.IsValid()) { Who->HoldForTake(false, true); } }
	if (Row.IsEmpty() || !Row[0].IsValid() || !Row.Last().IsValid()) { return; }
	const FVector Middle = (Row[0]->FloorPoint()+Row.Last()->FloorPoint())*.5;
	// The whole row, each of them from head to foot, and the row again from behind.
	const int32 Count = Row.Num()+3;
	const double Each = Duration/Count;
	const int32 Shot = Time <= 0. ? 0 : FMath::Clamp(static_cast<int32>(Time/Each), 0, Count-1);
	FVector Lens, Look;
	double Angle = 46.;
	if (Shot == 0 || Shot >= Row.Num()+1)
	{
		const bool bBack = Shot > 0;
		const double Slide = Shot == Row.Num()+1 ? -160. : Shot > 0 ? 160. : 0.;
		Look = Middle+Up*92.+Side*Slide;
		Lens = Look+Ahead*(bBack ? -520. : 780.)+Up*45.+Side*(bBack ? Slide*.4 : 120.);
		Angle = bBack ? 48. : 60.;
	}
	else
	{
		const ASpaceNpc* Who = Row[Shot-1].Get();
		if (!Who) { return; }
		Look = Who->FloorPoint()+Up*94.;
		Lens = Look+Ahead*425.+Side*(Shot%2 ? 150. : -150.)+Up*40.;
	}
	Camera.SetActorLocationAndRotation(Lens, FRotationMatrix::MakeFromXZ(Look-Lens, Up).Rotator());
	Camera.GetCameraComponent()->SetFieldOfView(Angle);
	if (Time > 0. && Stills < Count && Time >= (Stills+.8)*Each)
	{
		IFileManager::Get().MakeDirectory(*ShotDir, true);
		if (Shot > 0 && Shot <= Row.Num() && Row[Shot-1].IsValid())
		{
			UE_LOG(LogTemp, Display, TEXT("[wardrobe] #%d picture %d: %s"), Id, Stills, *Row[Shot-1]->Trade());
		}
		FScreenshotRequest::RequestScreenshot(ShotDir/FString::Printf(TEXT("wear_%d_%02d.png"), Id, Stills++), false, false);
	}
}

bool FSpaceWardrobeTake::Finish(FString& Note)
{
	int32 Here = 0;
	for (const auto& Who : Row)
	{
		if (Who.IsValid()) { ++Here; Who->Destroy(); }
	}
	Note = FString::Printf(TEXT("%d people in the row, %d pictures"), Here, Stills);
	Row.Reset();
	return Here == UE_ARRAY_COUNT(PortRoles) && Stills == Here+3;
}
