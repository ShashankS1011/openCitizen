#include "SpaceShuttle.h"

#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Engine/StaticMesh.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceSite.h"

namespace StarlingArt
{
	// Metres in the host's authoring convention. The opaque shell has the
	// complete collision, including the glass sill and the transparent panes.
	constexpr double X=-5.37;
	constexpr double Mouth=-25.917;
	constexpr double Lock=-26.812;
	constexpr double Closed=.708;
	constexpr double Open=2.093;

	static UStaticMesh* Module(const TCHAR* Name)
	{
		const FString Path=FString::Printf(TEXT("/Game/Art/Modular/StarlingPost/SM_sp01_%s.SM_sp01_%s"),Name,Name);
		return LoadObject<UStaticMesh>(nullptr,*Path);
	}

	static FTransform Pose(double U,double V,double Z,double Yaw=0.,double Roll=0.)
	{
		return ASpaceSite::InstanceLocalTransform(FVector(U,V,Z),Yaw,0.,Roll,1.,true);
	}

	static UStaticMeshComponent* Mesh(USceneComponent* Parent,UStaticMesh* Shape,
		const FTransform& Local,bool bSolid=false,bool bShade=false)
	{
		AActor* Entity=Parent->GetOwner();
		auto* Result=NewObject<UStaticMeshComponent>(Entity);
		Entity->AddInstanceComponent(Result);
		Result->SetupAttachment(Parent);
		Result->SetMobility(EComponentMobility::Movable);
		Result->SetRelativeTransform(Local);
		Result->SetStaticMesh(Shape);
		Result->SetCanEverAffectNavigation(false);
		Result->SetGenerateOverlapEvents(false);
		Result->SetCollisionProfileName(bSolid ? TEXT("BlockAllDynamic") : TEXT("NoCollision"));
		if (!bSolid && !bShade)
		{
			Result->SetCastShadow(false);
			Result->bAffectDistanceFieldLighting=false;
			Result->SetCullDistance(21800.f);
		}
		Result->RegisterComponent();
		return Result;
	}

	static void CabinLight(USceneComponent* Body,double Y,double Lumens)
	{
		auto* Light=NewObject<UPointLightComponent>(Body->GetOwner());
		Body->GetOwner()->AddInstanceComponent(Light);
		Light->SetupAttachment(Body);
		Light->SetMobility(EComponentMobility::Movable);
		Light->SetRelativeLocation(FVector(0.,Y*100.,242.));
		Light->SetLightColor(FLinearColor(1.f,.796f,.613f));
		Light->SetIntensity(static_cast<float>(Lumens));
		Light->SetAttenuationRadius(374.f);
		Light->SetSourceRadius(39.f);
		Light->SetCastShadows(false);
		Light->bAffectTranslucentLighting=false;
		Light->SetVolumetricScatteringIntensity(0.f);
		Light->MaxDrawDistance=6400.f;
		Light->MaxDistanceFadeRange=1600.f;
		Light->RegisterComponent();
	}

	static Starling::V Metres(const FVector& Value)
	{
		return {Value.X*.01,Value.Y*.01,Value.Z*.01};
	}

	static FVector UnrealVector(Starling::V Value)
	{
		return FVector(Value.X,Value.Y,Value.Z);
	}

	static Starling::Frame Anchor(const FTransform& Frame,const FVector& Origin)
	{
		const FVector F=Frame.GetUnitAxis(EAxis::Y),U=Frame.GetUnitAxis(EAxis::Z);
		return {Metres(Frame.GetLocation()-Origin),{F.X,F.Y,F.Z},{U.X,U.Y,U.Z}};
	}
}

TSharedPtr<FSpaceShuttle> FSpaceShuttle::Build(ASpaceGameMode& Realm,ASpaceSite* Highport,ASpaceSite* Meridian)
{
	if ((!Highport || !Highport->HasShuttleGate()) && (!Meridian || !Meridian->HasShuttleGate())) { return {}; }
	auto State=MakeShared<FSpaceShuttle>();
	for (int32 I=0; I<2; ++I)
	{
		auto* Port=I ? Meridian : Highport;
		FVector At,Facing;
		if (IsValid(Port) && Port->HasShuttleGate() && Port->PlayerSpot(TEXT("starling_door"),At,Facing))
		{
			const FTransform Frame(FRotationMatrix::MakeFromYZ(Facing,Port->GetActorUpVector()).ToQuat(),At);
			State->Ports[I].Site=Port;
			State->Ports[I].Base=Frame.GetRelativeTransform(Port->GetActorTransform());
		}
	}
	State->SetUp(Realm);
	UE_LOG(LogTemp,Display,TEXT("[starling] Skylark active=%d, Highport=%d Meridian=%d, %.1fs"),
		State->InService(), State->Ports[0].Site.IsValid(), State->Ports[1].Site.IsValid(), Starling::Duration);
	return State;
}

void FSpaceShuttle::SetUp(ASpaceGameMode& Realm)
{
	using namespace StarlingArt;
	// If the other site was disabled at launch we still need to seal this
	// pressure gate. Loading travel does not alter either ship's pad list.
	auto* Door=Module(TEXT("gate"));
	auto* Glass=Module(TEXT("gate_glass"));
	auto AddLeaf=[&](USceneComponent* Parent,const FTransform& At)
	{
		auto* Panel=Mesh(Parent,Door,At,true);
		Mesh(Panel,Glass,FTransform::Identity);
		return Panel;
	};
	for (int32 I=0; I<2; ++I)
	{
		FGate& Port=Ports[I];
		ASpaceSite* Place=Port.Site.Get();
		if (!Place) { continue; }
		auto* Base=Place->GetRootComponent();
		for (int32 J=0; J<2; ++J)
		{
			Port.Door[J]=AddLeaf(Base,Pose(X+(J ? Closed : -Closed),Mouth,.0)*Port.Base);
			Port.Hand[J]=Mesh(Base,Module(J ? TEXT("hour") : TEXT("clock")),FTransform::Identity);
			Port.Postmark[J]=Mesh(Base,Module(J ? TEXT("red") : TEXT("blue")),
				Pose(-3.622,-8.021,1.488)*Port.Base);
		}
		UpdateClock(I);
	}
	SetStamps();
	if (!Ports[0].Site.IsValid() || !Ports[1].Site.IsValid()) { return; }

	auto* VesselActor=Realm.GetWorld()->SpawnActor<AActor>();
	if (!VesselActor) { return; }
	Car=VesselActor;
	auto* Base=NewObject<USceneComponent>(VesselActor);
	VesselActor->AddInstanceComponent(Base);
	Base->SetMobility(EComponentMobility::Movable);
	VesselActor->SetRootComponent(Base);
	Base->SetWorldTransform(Berth(0));
	Base->RegisterComponent();
	Body=Mesh(Base,Module(TEXT("skylark")),FTransform::Identity,true);
	Mesh(Base,Module(TEXT("skylark_glass")),FTransform::Identity);
	Visor=Mesh(Base,Module(TEXT("shade")),Pose(.0,-11.971,3.036),false,true);
	Wheels=Mesh(Base,Module(TEXT("gear")),FTransform::Identity,false,true);
	for (int32 J=0; J<2; ++J)
	{
		Leaf[J]=AddLeaf(Base,Pose(J ? Closed : -Closed,.0,.0));
	}
	CabinLight(Base,2.059,1446.);
	CabinLight(Base,5.491,1357.);
	CabinLight(Base,8.914,886.);
	bNoCrew=FParse::Param(FCommandLine::Get(),TEXT("NoNpcs"));
	bAway=true;
	VesselActor->SetActorHiddenInGame(true);
	VesselActor->SetActorEnableCollision(false);
	SetDoors();
}

bool FSpaceShuttle::InService() const
{
	return Car.IsValid() && Body.IsValid() && Visor.IsValid() && Wheels.IsValid()
		&& Leaf[0].IsValid() && Leaf[1].IsValid()
		&& Ports[0].Site.IsValid() && Ports[1].Site.IsValid()
		&& Ports[0].Door[0].IsValid() && Ports[0].Door[1].IsValid()
		&& Ports[1].Door[0].IsValid() && Ports[1].Door[1].IsValid();
}

FTransform FSpaceShuttle::Room(int32 Port) const
{
	const auto* Place=Ports[Port].Site.Get();
	return Place ? Ports[Port].Base*Place->GetActorTransform() : FTransform::Identity;
}

FTransform FSpaceShuttle::Vessel() const
{
	return Body.IsValid() ? Body->GetComponentTransform() : FTransform::Identity;
}

FTransform FSpaceShuttle::Berth(int32 Port) const
{
	return StarlingArt::Pose(StarlingArt::X,StarlingArt::Lock,0.)*Room(Port);
}

void FSpaceShuttle::UpdateClock(int32 Index)
{
	using namespace StarlingArt;
	FGate& Port=Ports[Index];
	const auto* Place=Port.Site.Get();
	if (!Place) { return; }
	const int32 Minute=FMath::FloorToInt(Place->GetSiteTimeOfDayHours()*60.);
	if (Port.LastMinute==Minute) { return; }
	Port.LastMinute=Minute;
	for (int J=0; J<2; ++J)
	{
		if (auto* Hand=Port.Hand[J].Get())
		{
			const double Angle=-Minute*(J ? .5 : 6.);
			const FTransform Frame=Pose(X,-25.347+(J ? .211 : .311),4.813,180.,90.);
			Hand->SetRelativeTransform(Pose(.0,.0,.0,Angle)*Frame*Port.Base);
		}
	}
}

void FSpaceShuttle::SetStamps()
{
	for (int32 I=0; I<2; ++I)
	{
		for (int32 J=0; J<2; ++J)
		{
			if (auto* Stamp=Ports[I].Postmark[J].Get()) { Stamp->SetVisibility(Mail.Marked(I,J)); }
		}
	}
}

int32 FSpaceShuttle::Stamps(int32 Port) const
{
	int32 Count=0;
	for (auto& Mark : Ports[Port].Postmark)
	{
		if (Mark.IsValid() && Mark->IsVisible()) { ++Count; }
	}
	return Count;
}

void FSpaceShuttle::SetDoors()
{
	using namespace StarlingArt;
	constexpr auto Teleport=ETeleportType::TeleportPhysics;
	for (int32 I=0; I<2; ++I)
	{
		FGate& Port=Ports[I];
		const double Position=bAway ? 0. : Run.OpenAt(I);
		if (Port.Open==Position) { continue; }
		Port.Open=Position;
		for (int J=0; J<2; ++J)
		{
			if (auto* Panel=Port.Door[J].Get())
			{
				const double U=(J ? 1. : -1.)*FMath::Lerp(Closed,Open,Starling::Ease(Position));
				Panel->SetRelativeTransform(Pose(X+U,Mouth,.0)*Port.Base,false,nullptr,Teleport);
			}
		}
	}
	const double Position=bAway || Run.Travelling() ? 0. : Run.Gate;
	if (Position==LastOpening) { return; }
	LastOpening=Position;
	for (int J=0; J<2; ++J)
	{
		if (auto* Panel=Leaf[J].Get())
		{
			const double U=(J ? 1. : -1.)*FMath::Lerp(Closed,Open,Starling::Ease(Position));
			Panel->SetRelativeTransform(Pose(U,.0,.0),false,nullptr,Teleport);
		}
	}
}

bool FSpaceShuttle::Sealed() const
{
	if (!InService()) { return false; }
	for (int J=0; J<2; ++J)
	{
		const auto* CabinDoor=Leaf[J].Get();
		const double Offset=J ? StarlingArt::Closed : -StarlingArt::Closed;
		if (!CabinDoor || FMath::Abs(CabinDoor->GetRelativeLocation().X-100.*Offset)>.2) { return false; }
		for (int I=0; I<2; ++I)
		{
			const auto* PortDoor=Ports[I].Door[J].Get();
			if (!PortDoor || FMath::Abs(Room(I).InverseTransformPositionNoScale(PortDoor->GetComponentLocation()).X
				-100.*(StarlingArt::X+Offset))>.2) { return false; }
		}
	}
	return true;
}

void FSpaceShuttle::Moor(int32 Port)
{
	using namespace StarlingArt;
	auto* Craft=Car.Get();
	if (!Craft) { return; }
	Run.Rest(Port);
	Shade=Lift=0.;
	Craft->SetActorTransform(Berth(Port),false,nullptr,ETeleportType::TeleportPhysics);
	Visor->SetRelativeTransform(Pose(.0,-11.971,3.036));
	Wheels->SetRelativeTransform(FTransform::Identity);
	Craft->SetActorHiddenInGame(false);
	Craft->SetActorEnableCollision(true);
	bAway=false;
	SetDoors();
}

void FSpaceShuttle::Move(ASpaceGameMode& Realm, ASpaceCharacter& Passenger)
{
	using namespace StarlingArt;
	const FVector Origin=Realm.Planet ? Realm.Planet->GetActorLocation() : FVector::ZeroVector;
	const auto Sample=Starling::Course(Anchor(Berth(0),Origin),Anchor(Berth(1),Origin),Run.Time,Run.Port==1);
	const FTransform PoseNow(FRotationMatrix::MakeFromYZ(UnrealVector(Sample.Cabin.Ahead),UnrealVector(Sample.Cabin.Up)).ToQuat(),
		Origin+UnrealVector(Sample.Cabin.Origin)*100.);
	constexpr auto Teleport=ETeleportType::TeleportPhysics;
	const auto Turn=PoseNow.GetRotation()*Vessel().GetRotation().Inverse();
	Car->SetActorTransform(PoseNow,false,nullptr,Teleport);
	const double Angle=72.*Sample.Shield;
	if (Angle!=Shade)
	{
		Shade=Angle;
		Visor->SetRelativeTransform(Pose(.0,-11.971,3.036,.0,Shade),false,nullptr,Teleport);
	}
	if (Sample.Lift!=Lift)
	{
		Lift=Sample.Lift;
		Wheels->SetRelativeTransform(Pose(.0,.0,1.237*Lift),false,nullptr,Teleport);
	}
	Passenger.FollowDeckTurn(Turn);
	auto& Slot=Passenger.ActivePlayerSmartClaim;
	Refresh(Slot);
	const FVector Up=PoseNow.GetUnitAxis(EAxis::Z);
	const FVector Hips=Slot.SeatHipWorldCm;
	const double Half=Passenger.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	const FQuat Rotation=FRotationMatrix::MakeFromXZ(Slot.FacingWorld,Up).ToQuat();
	Passenger.SetActorLocationAndRotation(Hips+Up*(Half-47.9),Rotation,false,nullptr,Teleport);
}

