#include "SpaceCourierRack.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "SpaceCharacter.h"
#include "SpaceCourierMotion.h"
#include "SpaceGameMode.h"
#include "SpaceMechAudio.h"
#include "SpaceProps.h"
#include "SpaceShip.h"

bool FSpaceCourierRack::Install(ASpaceShip& Owner,TFunctionRef<UStaticMesh*(const TCHAR*)> Resolve,FModel Model)
{
	using namespace wyvern::courier;
	static const bool bKits = !FParse::Param(FCommandLine::Get(),TEXT("NoWyvernCourier"));
	if (!bKits) { return false; }
	UStaticMesh* Rail = Resolve(TEXT("saddle"));
	UStaticMesh* Skid = Resolve(TEXT("carriage"));
	if (!Rail || !Skid || !Resolve(TEXT("courier"))) { return false; }
	Ship = &Owner;
	Model(Rail,FVector(RackX,BaseY,BaseZ));
	Tray = Model(Skid,FVector(RackX,DrawerY,DrawerZ));
	for (int32 Index=0; Index<Tray->GetNumMaterials(); ++Index)
	{
		UMaterialInterface* Mat = Tray->GetMaterial(Index);
		if (!Mat || Mat->GetFName()!=FName(TEXT("MI_Wyv_Lock"))) { continue; }
		Lamp = Tray->CreateDynamicMaterialInstance(Index);
		break;
	}
	return true;
}

bool FSpaceCourierRack::Valid() const { return Ship.IsValid() && Tray.IsValid(); }
ASpaceCrate* FSpaceCourierRack::Load() const { return Stowed.Get(); }
const UStaticMeshComponent* FSpaceCourierRack::TrayMesh() const { return Tray.Get(); }

void FSpaceCourierRack::Tick(const bool bNear,const bool bPowered)
{
	if (!Valid()) { return; }
	if (bNear && !Ship->bCourierIssued && !Stowed.IsValid())
	{
		auto* Game = Ship->GetWorld()->GetAuthGameMode<ASpaceGameMode>();
		if (!Game || Game->PlayerShip()!=Ship.Get()) { return; }
		// Issue a single loose kit. The shelf never exchanges, creates or
		// debits bulk freight. Taking the kit leaves a visibly empty tray.
		Ship->bCourierIssued = true;
		FActorSpawnParameters Spawn;
		Spawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
		const FTransform At = Socket();
		if (auto* Box = Ship->GetWorld()->SpawnActor<ASpaceCrate>(At.GetLocation(),At.Rotator(),Spawn))
		{
			if (!Secure(*Box)) { Box->Destroy(); }
		}
	}
	if (Stowed.IsValid() && Stowed->IsHidden()!=Ship->IsHidden())
	{
		Stowed->SetActorHiddenInGame(Ship->IsHidden());
	}
	const int32 State = !bPowered ? 0 : Travel>.003 ? 1 : Stowed.IsValid() ? 2 : 3;
	if (State!=Light && Lamp.IsValid())
	{
		Light=State;
		Lamp->SetVectorParameterValue(TEXT("EmissiveColor"),State==1 ? FLinearColor(1.f,.24f,.011f)
			: State==2 ? FLinearColor(.04f,1.f,.41f) : FLinearColor(.28f,.74f,1.f));
		Lamp->SetScalarParameterValue(TEXT("EmissiveStrength"),State==0 ? 0.f : 1070.f);
	}
}

void FSpaceCourierRack::Remove()
{
	if (ASpaceCrate* Box=Stowed.Get())
	{
		// When a fitted ship is rebuilt its cabin parts are regenerated
		// too. A kit left outside stays in the world, with no duplicate.
		Box->Destroy();
		if (Ship.IsValid()) { Ship->bCourierIssued=false; }
	}
	Stowed.Reset();
	Ship.Reset();
	Tray.Reset();
	Lamp.Reset();
}

FTransform FSpaceCourierRack::Socket() const
{
	using namespace wyvern::courier;
	const FTransform Relative(FRotator(0.,-90.,0.),FVector(0.,0.,CaseZ-DrawerZ));
	return Tray.IsValid() ? Relative*Tray->GetComponentTransform() : FTransform::Identity;
}

bool FSpaceCourierRack::Aimed(const ASpaceCharacter& By) const
{
	if (!Valid() || !By.IsAboard() || Ship->HasPilot()) { return false; }
	const auto& Frame = Ship->GetActorTransform();
	const FVector P = Frame.InverseTransformPositionNoScale(By.InteractionHeadCm());
	const FVector V = Frame.InverseTransformVectorNoScale(By.InteractionAim());
	return wyvern::courier::Aimed(P.X,P.Y,P.Z,V.X,V.Y,V.Z,Stowed.IsValid());
}

bool FSpaceCourierRack::Retrieve(ASpaceCharacter& By)
{
	if (!Aimed(By) || By.IsCarrying() || !Stowed.IsValid()) { return false; }
	By.Carry(Stowed.Get());
	return By.IsCarrying();
}

bool FSpaceCourierRack::Secure(ASpaceCrate& Box)
{
	using namespace wyvern::courier;
	if (!Valid() || Stowed.IsValid() || !Box.IsPortableKit()) { return false; }
	Box.SetCarried(true);
	// A kit is symmetric about the handle line. Keep the nearer face
	// outward so a pickup from the opposite side never causes a half turn.
	const bool bReverse=Box.GetActorForwardVector().Dot(Socket().GetRotation().GetForwardVector())<0.;
	if (!Box.AttachToComponent(Tray.Get(),FAttachmentTransformRules::SnapToTargetNotIncludingScale)) { return false; }
	Box.Body()->SetRelativeLocationAndRotation(FVector(0.,0.,CaseZ-DrawerZ),FRotator(0.,bReverse ? 90. : -90.,0.));
	Stowed=&Box;
	return true;
}

void FSpaceCourierRack::Release()
{
	if (Stowed.IsValid()) { Stowed->DetachFromActor(FDetachmentTransformRules::KeepWorldTransform); }
	Stowed.Reset();
}

void FSpaceCourierRack::SetSlide(double Out)
{
	using namespace wyvern::courier;
	Out=FMath::Clamp(Out,0.,1.);
	if (!Valid() || FMath::IsNearlyEqual(Travel,Out,1.e-6)) { return; }
	if (Travel<=.001 && Out>.001)
	{
		SpaceMechAudio::PlayOneShot(Ship->GetWorld(),ESpaceMechSound::ElevatorHumPulse,Socket().GetLocation(),.39f,1.48f);
	}
	else if (Out<=.001 && Travel>.001)
	{
		SpaceMechAudio::PlayOneShot(Ship->GetWorld(),ESpaceMechSound::ElevatorChimeDown,Socket().GetLocation(),.29f,1.66f);
	}
	Travel=Out;
	Tray->SetRelativeLocation(FVector(RackX,DrawerY+DrawerStroke*Out,DrawerZ));
}
