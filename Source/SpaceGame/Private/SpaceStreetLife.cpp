#include "SpaceStreetLife.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMechAudio.h"
#include "SpaceShip.h"
#include "SpaceSite.h"

namespace StreetLife
{
	using namespace SpaceStreetFlow;
	static FVector Vector(FAt P) { return {P.X,P.Y,P.Z}; }
	static FVector Feet(const ASpaceCharacter& By)
	{
		return By.GetActorLocation()-By.GetActorUpVector()*By.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}
	static void Visible(UStaticMeshComponent* Piece,bool bShow)
	{
		if (Piece && Piece->IsVisible()!=bShow) { Piece->SetVisibility(bShow); }
	}
	static FTransform Local(FVector P,double Yaw=.0)
	{
		return ASpaceSite::InstanceLocalTransform(P,Yaw,.0,.0,1.,true);
	}
	static FTransform Pose(const FPose& Base)
	{
		const FVector Front(Base.X,-Base.Y,Base.Slope());
		const FVector Right(Base.Y,Base.X,Base.Bank());
		const FQuat Rot=FRotationMatrix::MakeFromXY(Front,Right).ToQuat();
		return FTransform(Rot,ASpaceSite::SiteLocalCm(Vector(Base.Point),true));
	}
}

FVector FSpaceStreetLife::Local(const ASpaceSite& Site,FVector PointCm)
{
	const FVector P=Site.GetActorTransform().InverseTransformPositionNoScale(PointCm);
	return FVector(P.X,-P.Y,P.Z)*.01;
}

void FSpaceStreetLife::Start(ASpaceSite& Site)
{
	using namespace StreetLife;
	TMap<FString,UStaticMesh*> Meshes;
	bool bOk=true;
	auto Add=[&](const TCHAR* Label,const FTransform& PoseHere,float Cull,bool bSolid=false,USceneComponent* Parent=nullptr)
	{
		auto& Mesh=Meshes.FindOrAdd(Label);
		if (!Mesh)
		{
			const FString Path=FStringView(Label)==TEXT("wheel")
				? TEXT("/Game/Art/Modular/WinterGarden/SM_wg01_wheel.SM_wg01_wheel")
				: FString::Printf(TEXT("/Game/Art/Modular/MeridianStreets/SM_sl01_%s.SM_sl01_%s"),Label,Label);
			Mesh=LoadObject<UStaticMesh>(nullptr,*Path);
		}
		if (!Mesh) { bOk=false; return static_cast<UStaticMeshComponent*>(nullptr); }
		auto* Block=NewObject<UStaticMeshComponent>(&Site);
		Block->SetupAttachment(Parent ? Parent : Site.GetRootComponent());
		Block->SetMobility(EComponentMobility::Movable);
		Block->SetStaticMesh(Mesh);
		Block->SetCanEverAffectNavigation(false);
		Block->SetGenerateOverlapEvents(false);
		if (bSolid) { Block->SetCollisionProfileName(TEXT("BlockAllDynamic")); }
		Block->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Block->SetRelativeTransform(PoseHere);
		Block->SetCastShadow(bSolid);
		Block->bAffectDistanceFieldLighting=false;
		Block->bCastFarShadow=false;
		Block->SetCullDistance(Cull);
		Block->SetVisibility(false);
		Site.AddInstanceComponent(Block);
		Block->RegisterComponent();
		Components.Add(Block);
		return Block;
	};
	// Select a whole family or keep the original fleet. Key the optical
	// fittings separately from the amber signal lens in the same mesh cache.
	bool bLift=FParse::Param(FCommandLine::Get(),TEXT("MeridianLiftFleet"));
	if (bLift)
	{
		for (const TCHAR* Label : {TEXT("press"),TEXT("civic"),TEXT("freight"),TEXT("fresh"),
			TEXT("pearl"),TEXT("amber"),TEXT("lagoon"),TEXT("fan")})
		{
			const FString Path=FString::Printf(TEXT("/Game/Art/Modular/MeridianLift/SM_lf01_%s.SM_lf01_%s"),Label,Label);
			auto* Object=LoadObject<UStaticMesh>(nullptr,*Path,nullptr,LOAD_NoWarn|LOAD_Quiet);
			if (!Object)
			{
				UE_LOG(LogTemp,Warning,TEXT("[street-life] Missing lift part %s, using wheeled fleet"),Label);
				bLift=false;
				break;
			}
			Meshes.Add(FString::Printf(TEXT("lift_%s"),Label),Object);
		}
	}
	const TCHAR* const Service[]={TEXT("freight"),TEXT("car"),TEXT("fresh"),TEXT("car"),TEXT("car"),TEXT("fresh")};
	const TCHAR* const Lift[]={TEXT("lift_freight"),TEXT("lift_amber"),TEXT("lift_fresh"),
		TEXT("lift_pearl"),TEXT("lift_lagoon"),TEXT("lift_fresh")};
	int32 Count=0;
	for (const auto& Lane : Network.Lanes)
	{
		for (const FVan& Car : Lane.Cars)
		{
			const bool bPost=Lane.Stop>=0.;
			const bool bCivic=bPost && Lane.Axis<0;
			auto& Van=Vans.AddDefaulted_GetRef();
			const TCHAR* RoadBody=bPost ? (bCivic ? TEXT("civic") : TEXT("press")) : Service[Count%6];
			const TCHAR* LiftBody=bPost ? (bCivic ? TEXT("lift_civic") : TEXT("lift_press")) : Lift[Count%6];
			auto* Cab=Add(bLift ? LiftBody : RoadBody,Pose(Lane.At(Car.S)),20700.f,true);
			Van.bLift=bLift;
			++Count;
			Van.Body=Cab;
			Van.Rear=Add(TEXT("brake"),FTransform::Identity,13500.f,false,Cab);
			for (int J=0; J<4; ++J)
			{
				const double HalfSpan=bLift ? .876 : Gauge;
				const FVector Hub(J>=2 ? Axle : -Axle,J%2 ? HalfSpan : -HalfSpan,bLift ? .436 : Radius);
				Van.Wheel[J]=Add(bLift ? TEXT("lift_fan") : TEXT("wheel"),FTransform(Hub*100.),17500.f,false,Cab);
			}
			if (bPost)
			{
				Van.Door=Add(bCivic ? TEXT("postdoor") : TEXT("shutter"),FTransform::Identity,10420.f,false,Cab);
				Van.Bundle=Add(bCivic ? TEXT("envelope") : TEXT("issue"),FTransform::Identity,5000.f,false,Cab);
			}
		}
	}
	for (FHead& Pole:Posts)
	{
		auto At=[&](const TCHAR* Label,double X,double Y,double Z)
		{
			return Add(Label,StreetLife::Local(Pole.Origin+FVector(X,Y,Z).RotateAngleAxis(Pole.Yaw,FVector::UpVector),Pole.Yaw),18080.f);
		};
		if (bFittedSignals)
		{
			Pole.Lens[0]=At(TEXT("red"),-4.819,-.491,5.180);
			Pole.Lens[1]=At(TEXT("amber"),-5.133,-.491,4.640);
			Pole.Lens[2]=At(TEXT("go"),-4.505,-.491,4.640);
		}
		else
		{
			Pole.Lens[0]=At(TEXT("red"),-5.461,-.491,4.849);
			Pole.Lens[1]=At(TEXT("amber"),-4.819,-.491,4.849);
			Pole.Lens[2]=At(TEXT("go"),-4.177,-.491,4.849);
		}
		Pole.Walk[0]=At(TEXT("pause"),.182,-.348,2.168);
		Pole.Walk[1]=At(TEXT("walk"),.182,-.348,2.168);
	}
	for (int J=0; J<3; ++J)
	{
		Objects.Cover[J]=Add(TEXT("tea_lid"),StreetLife::Local({-355.162-1.178*J,813.724,25.121}),4530.f);
	}
	Objects.Platen=Add(TEXT("platen"),StreetLife::Local({432.677,919.362,19.565}),4850.f);
	Objects.Pointer=Add(TEXT("selector"),StreetLife::Local({-56.342,344.159,5.292},-90.),4510.f);
	Objects.Lever=Add(TEXT("lever"),StreetLife::Local({-56.281,342.159,5.163},-90.),4510.f);
	Objects.Capsule=Add(TEXT("carrier"),StreetLife::Local({-55.941,343.178,5.256},-90.),6710.f);
	if (!bOk)
	{
		UE_LOG(LogTemp,Error,TEXT("[street-life] Cannot attach moving parts, closing service"));
		Shutdown();
		return;
	}
	bReady=true;
	UE_LOG(LogTemp,Display,TEXT("[street-life] Attached %d moving parts, %d signal faces, lift=%d fleet=%d"),Components.Num(),Posts.Num(),bLift,Vans.Num());
}

void FSpaceStreetLife::ShowSignals()
{
	using StreetLife::Visible;
	for (const auto& Pole : Posts)
	{
		const auto& Phase=Network.Signals[Pole.Junction];
		for (int I=0;I<3;++I) { Visible(Pole.Lens[I].Get(),I==static_cast<int>(Phase.Light(Pole.Axis))); }
		Visible(Pole.Walk[0].Get(),!Phase.Walk(Pole.Axis));
		Visible(Pole.Walk[1].Get(),Phase.Walk(Pole.Axis));
	}
}

void FSpaceStreetLife::ShowRoom()
{
	using namespace StreetVisit;
	auto Set=[](UStaticMeshComponent* Part,const FTransform& New)
	{
		if (!Part) { return; }
		StreetLife::Visible(Part,true);
		if (!Part->GetRelativeTransform().Equals(New,.000012))
		{
			Part->SetRelativeTransform(New,false,nullptr,ETeleportType::TeleportPhysics);
		}
	};
	for (int K=0; K<3; ++K)
	{
		const double H=Smooth(Stop.Tins[K]);
		const FVector At(-355.162-1.178*K,813.724-.284*H,25.121+.421*H);
		const auto Frame=StreetLife::Local(At);
		const FQuat Roll(FVector::ForwardVector,FMath::DegreesToRadians(H*65.));
		Set(Objects.Cover[K].Get(),FTransform(Frame.GetRotation()*Roll,Frame.GetLocation()));
	}
	Set(Objects.Platen.Get(),StreetLife::Local({432.677,919.362,19.565-Stop.Depth()}));
	auto Spin=[&](UStaticMeshComponent* Part,FVector Here,FVector Axis,double Degrees)
	{
		const auto Frame=StreetLife::Local(Here,-90.);
		const FQuat Tilt(Axis,FMath::DegreesToRadians(Degrees));
		Set(Part,FTransform(Frame.GetRotation()*Tilt,Frame.GetLocation()));
	};
	if (Stop.Letter==ELetter::Read) { StreetLife::Visible(Objects.Capsule.Get(),false); }
	else
	{
		const auto Cart=CaseAt(Stop.Slide);
		Spin(Objects.Capsule.Get(),{-61.06+Cart.Y,343.178,3.64+Cart.Z},FVector::ForwardVector,-Cart.Tilt);
	}
	Spin(Objects.Pointer.Get(),{-56.342,344.159,5.292},FVector::RightVector,Stop.WheelAngle());
	Spin(Objects.Lever.Get(),{-56.281,342.159,5.163},FVector::ForwardVector,-Stop.HandleAngle());
}

void FSpaceStreetLife::Shutdown()
{
	bReady=false;
	for (int I=Components.Num()-1; I>=0; --I)
	{
		if (USceneComponent* Piece=Components[I].Get()) { Piece->DestroyComponent(); }
	}
	Components.Reset();
	Vans.Reset();
	Leave();
}

void FSpaceStreetLife::Leave()
{
	StopAudio();
	WaitingAt=INDEX_NONE;
	WaitingVisitor.Reset();
	bInvited=false;
	if (bRendering)
	{
		for (auto& Piece : Components)
		{
			if (auto* Component=Piece.Get()) { Component->SetVisibility(false); }
		}
		for (auto& V : Vans)
		{
			if (V.Body.IsValid()) { V.Body->SetCollisionEnabled(ECollisionEnabled::NoCollision); }
			V.bNear=V.bAwake=false;
		}
		bRendering=false;
	}
	Bearer.Reset();
	Ship.Reset();
	Which=EDesk::None;
	Stop.Clear();
	Network.Walkers.clear();
}

void FSpaceStreetLife::MoveTraffic(const ASpaceSite& Site,FVector Eye,FVector Foot)
{
	using namespace StreetLife;
	int32 Id=0;
	const auto Teleport=ETeleportType::TeleportPhysics;
	for (const FLane& Lane : Network.Lanes)
	{
		for (const FVan& Car : Lane.Cars)
		{
			FVehicle& Rig=Vans[Id++];
			auto* Body=Rig.Body.Get();
			if (!Body) { continue; }
			const FPose Location=Lane.At(Car.S);
			const FVector P=Vector(Location.Point);
			const double Range=FMath::Min((P-Eye).SizeSquared(),(P-Foot).SizeSquared());
			const bool bVisible=Range<205.*205.;
			const bool bNear=Range<185.*185.;
			const bool bCollide=Range<40.*40.;
			if (!Rig.bAwake && !bVisible) { continue; }
			if (bVisible && (!Rig.bAwake || Rig.Distance!=Car.Total))
			{
				// Pose in the site frame so a world-origin shift, or the
				// rotation of Arden, cannot impart a spurious velocity.
				Body->SetRelativeTransform(Pose(Location),false,nullptr,Teleport);
			}
			if (Body->IsCollisionEnabled()!=bCollide)
			{
				Body->SetCollisionEnabled(bCollide ? ECollisionEnabled::QueryOnly : ECollisionEnabled::NoCollision);
			}
			Visible(Body,bVisible);
			Visible(Rig.Rear.Get(),bNear && Car.bBrake);
			for (int J=0; J<4; ++J)
			{
				auto* Hub=Rig.Wheel[J].Get();
				if (!Hub) { continue; }
				Visible(Hub,bNear);
				if (Rig.bLift)
				{
					// The lift pod is rigidly mounted to the hull. Road camber is
					// already in that transform. Keep the rotor on its spindle.
					if (bNear && Range<32.*32.)
					{
						const double Sign=(J==0 || J==3) ? 1. : -1.;
						const double Phase=Site.GetWorld()->GetTimeSeconds()*5.2+Car.Total*.74;
						Hub->SetRelativeRotation(FQuat(FVector::UpVector,FMath::UnwindRadians(Sign*Phase)),
							false,nullptr,Teleport);
					}
					continue;
				}
				if (!bNear || (Rig.bNear && Rig.Distance==Car.Total)) { continue; }
				const double Fore=J<2 ? -Axle : Axle;
				const double Side=(J&1) ? Gauge : -Gauge;
				const double Steer=-FMath::Atan2(Fore*Location.Curve,1.+Side*Location.Curve);
				const double Residual=Location.Tracks[J]-Location.Point.Z-Fore*Location.Slope()-Side*Location.Bank();
				const FVector Offset(Fore,Side,Radius+Residual);
				const FQuat Pitch(FVector::RightVector,FMath::UnwindRadians(Car.Total/Radius));
				const FQuat Turn(FVector::UpVector,Steer);
				Hub->SetRelativeTransform(FTransform(Turn*Pitch,Offset*100.),false,nullptr,Teleport);
			}
			if (auto* Door=Rig.Door.Get())
			{
				Visible(Door,bNear);
				const bool bLoaded=Lane.Axis<0 ? Car.bTaken : !Car.bTaken;
				Visible(Rig.Bundle.Get(),bNear && bLoaded && Car.Hatch>.386);
				if (bNear && (!Rig.bNear || Car.Hatch!=Rig.Slide))
				{
					Door->SetRelativeLocation(FVector(.0,.0,73.1*StreetVisit::Smooth(Car.Hatch)),false,nullptr,Teleport);
					if (Range<20.*20. && Rig.bNear && Rig.Slide<=.0 && Car.Hatch>.0)
					{
						SpaceMechAudio::PlayOneShot(Site.GetWorld(),ESpaceMechSound::DoorSlideOpen,Body->GetComponentLocation(),.119f,1.05f);
					}
				}
			}
			Rig.Distance=Car.Total;
			Rig.Slide=Car.Hatch;
			Rig.Speed=Car.Speed;
			Rig.bBraking=Car.bBrake;
			Rig.bAwake=bVisible;
			Rig.bNear=bNear;
		}
	}
}

bool FSpaceStreetLife::Eligible(const ASpaceSite& Site,const ASpaceCharacter& By) const
{
	if (!bReady || !Site.GetWorld() || Site.IsHidden() || By.IsDown() || By.IsRiding() || By.IsSeatedInShip()
		|| By.IsAboard() || By.IsHidden()) { return false; }
	const auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	return Game && Game->City==&Site && Game->IsPlayerCharacter(&By);
}

void FSpaceStreetLife::Visit(ASpaceSite& Site,ASpaceCharacter& By,EDesk Place)
{
	if (Place==EDesk::None) { return; }
	auto* Game=Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (Which!=Place || Bearer.Get()!=&By || Session!=Game->ArcadeCard().Session())
	{
		Stop.Clear();
		Which=Place;
		Bearer=&By;
		Ship=Game->PlayerShip();
		bHadShip=Ship.IsValid();
		Session=Game->ArcadeCard().Session();
	}
}

void FSpaceStreetLife::Tick(ASpaceSite& Site,float DeltaSeconds)
{
	if (!bReady || DeltaSeconds<=.0f || Site.IsHidden()) { return; }
	if ((Wake-=DeltaSeconds)>.0) { return; }
	TRACE_CPUPROFILER_EVENT_SCOPE(CommercialStreetLife);
	auto* World=Site.GetWorld();
	auto* PC=World ? World->GetFirstPlayerController() : nullptr;
	auto* Game=World ? World->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	if (!PC || !Game) { return; }
	const FVector Eye=PC->PlayerCameraManager ? Local(Site,PC->PlayerCameraManager->GetCameraLocation()) : FVector(1.e8);
	auto* Player=Game->PlayerCharacter();
	const bool bFoot=IsValid(Player) && Eligible(Site,*Player);
	const FVector Feet=bFoot ? Local(Site,StreetLife::Feet(*Player)) : FVector(1.e8);
	if (!Network.Nearby({Feet.X,Feet.Y,Feet.Z}) && !Network.Nearby({Eye.X,Eye.Y,Eye.Z}))
	{
		if (bRendering || Which!=EDesk::None) { Leave(); }
		Wake=.27;
		return;
	}
	if (Which!=EDesk::None)
	{
		const FVector Centre=Which==EDesk::Library ? FVector(430.,906.,14.) :
			Which==EDesk::Tea ? FVector(-352.,817.,23.7) : FVector(-57.,348.,3.65);
		if (!bFoot || Player!=Bearer.Get() || Game->ArcadeCard().Session()!=Session ||
			Ship.Get()!=Game->PlayerShip() || (bHadShip && !Ship.IsValid()) || (Centre-Feet).SizeSquared()>78.*78.)
		{
			Stop.Clear();
			Which=EDesk::None;
			Bearer.Reset();
			Ship.Reset();
		}
	}
	const bool bWake=!bRendering;
	bRendering=true;
	auto& People=Network.Walkers;
	People.clear();
	const auto AddFoot=[&](FVector P)
	{
		if (P.Z>-.5 && P.Z<29. &&
			((P.X>269. && P.X<651. && P.Y>629. && P.Y<1131.) ||
			(P.X>-332. && P.X<-68. && P.Y>268. && P.Y<891.)))
		{
			People.push_back({P.X,P.Y,P.Z});
		}
	};
	if (bFoot) { AddFoot(Feet); }
	const auto& Origin=Site.GetActorTransform();
	for (const auto& Item : Site.Folk())
	{
		const auto* Person=Cast<ASpaceNpc>(Item.Get());
		if (IsValid(Person) && !Person->IsHidden() && !Person->IsAway() && !Person->IsStreetcarDriver())
		{
			const FVector P=Origin.InverseTransformPositionNoScale(Person->FloorPoint());
			AddFoot(FVector(P.X,-P.Y,P.Z)*.01);
		}
	}
	const double Dt=FMath::Min(.196,static_cast<double>(DeltaSeconds));
	Network.Tick(Dt);
	const auto Previous=Stop;
	Stop.Tick(Dt);
	MoveTraffic(Site,Eye,Feet);
	// The far-side fittings are static most of the time. Only touch the
	// scene when a lamp, a selection or an animated mechanism changes.
	uint32 Colours=0;
	for (const auto& Phase:Network.Signals)
	{
		for (int32 Axis=0; Axis<2; ++Axis)
		{
			Colours=(Colours<<3) | (Phase.Walk(Axis) ? 4u : 0u) | static_cast<uint32>(Phase.Light(Axis));
		}
	}
	if (bWake || Colours!=SignalState) { ShowSignals(); SignalState=Colours; }
	if (Posts.IsValidIndex(WaitingAt))
	{
		const auto& Post=Posts[WaitingAt];
		const auto& Crossing=Network.Signals[Post.Junction];
		const bool bOpen=Crossing.Walk(Post.Axis);
		// The audible repeater is for the person at this pole, once per
		// request. A later signal on the same island must never replay it.
		if (!bFoot || Player!=WaitingVisitor.Get() || (Feet-Post.Origin).SizeSquared()>4.16*4.16 ||
			(bInvited && !bOpen))
		{
			WaitingAt=INDEX_NONE;
			WaitingVisitor.Reset();
			bInvited=false;
		}
		else if (bOpen && !bInvited)
		{
			bInvited=true;
			SpaceMechAudio::PlayOneShot(World,ESpaceMechSound::ElevatorChimeUp,
				Site.ToWorld(Post.Button),.171f,1.326f);
		}
	}
	if (bWake || SeenSerial!=Stop.Serial || Previous.Tins!=Stop.Tins || Previous.Dial!=Stop.Dial ||
		Previous.Slide!=Stop.Slide || Previous.Lower!=Stop.Lower)
	{
		ShowRoom();
		SeenSerial=Stop.Serial;
	}
	UpdateAudio(Site,*Game,bFoot ? Player : nullptr,Dt);
	if (bFoot)
	{
		if (Previous.Page==StreetVisit::EIssue::Printing && Stop.Page==StreetVisit::EIssue::Bound)
		{
			Game->StreetBook.Remember(FSpaceStreetBook::EMemory::Edition);
			Game->Announce(TEXT("One fresh print    Pull the handle to read it again"));
			SpaceMechAudio::PlayOneShot(World,ESpaceMechSound::ElevatorLatch,Site.ToWorld({432.677,919.367,19.}),.156f,1.42f);
		}
		if (Previous.Letter==StreetVisit::ELetter::Ascending && Stop.Letter==StreetVisit::ELetter::Landed)
		{
			Game->Announce(TEXT("Letter received    Collect the receipt at the curb"));
			SpaceMechAudio::PlayOneShot(World,ESpaceMechSound::ElevatorChimeUp,Site.ToWorld({-65.039,343.178,5.296}),.214f,1.33f);
		}
	}
}

bool FSpaceStreetLife::HoldForSignal(const ASpaceSite& Site,FVector Foot,FVector Way,FVector& Look)
{
	if (!bReady || !bRendering) { return false; }
	const FVector Here=Local(Site,Foot);
	if (Here.X<369. || Here.X>547. || Here.Y<855. || Here.Y>904. || FMath::Abs(Here.Z-11.5)>1.55) { return false; }
	const FVector End=Local(Site,Way);
	const auto Signal=Network.Pedestrian({Here.X,Here.Y,Here.Z},{End.X,End.Y,End.Z});
	if (Signal==SpaceStreetFlow::EFootway::Wait)
	{
		Look=(Way-Foot).GetSafeNormal();
		++Holds;
		return true;
	}
	if (Signal==SpaceStreetFlow::EFootway::Walk) { ++Releases; }
	return false;
}
