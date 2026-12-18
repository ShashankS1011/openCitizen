#include "SpaceStreetcar.h"
#include "SpaceStreetCrossing.h"
#include "Misc/CommandLine.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Misc/PackageName.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"

namespace QuayStreet
{
	using FList = TArray<TSharedPtr<FJsonValue>>;
	using namespace SpaceStreetMotion;

	static UStaticMesh* Load(const FString& Path, bool bGlass = false)
	{
		FString Package, Object;
		if (!Path.Split(TEXT("."), &Package, &Object) ||
			!Package.StartsWith(TEXT("/Game/Art/Modular/WinterGarden/SM_wg01_")) ||
			Object != FPackageName::GetShortName(Package)) { return nullptr; }
		if (bGlass)
		{
			Package += TEXT("_glass");
			Object += TEXT("_glass");
		}
		if (!FPackageName::DoesPackageExist(Package)) { return nullptr; }
		return LoadObject<UStaticMesh>(nullptr, *(Package+TEXT(".")+Object));
	}

	static FPoint SitePoint(const FTransform& Inverse, const FVector& World)
	{
		const FVector P = Inverse.TransformPositionNoScale(World)*.01;
		return {P.X,-P.Y,P.Z};
	}

	static FVector Feet(const ASpaceCharacter& By)
	{
		return By.GetActorLocation() - By.GetActorUpVector()*By.GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
	}

	static FVector SeatCm(int32 Index)
	{
		const double X = (Index&4 ? Axle : -Axle) + (Index&1 ? .276 : -.276);
		return FVector(100.*X,Index&2 ? -89.4 : 89.4,99.1);
	}

	static FVector StandCm(int32 Index)
	{
		// The driver's station is at +2.693 m. Both front pairs alight
		// just behind it in the aisle rather than through the operator.
		return FVector(FMath::Min(SeatCm(Index).X,180.5),0.,Floor*100.);
	}

	static bool Matches(const ASpaceCharacter& By, const USceneComponent* Cab, int32 Seat)
	{
		const auto& Claim = By.ActiveSmartObjectClaim();
		return By.IsInSmartObjectSlot() && Claim.MovingSeatFrame.Get()==Cab && Claim.MovingSeatIndex==Seat;
	}
}

TSharedPtr<FSpaceStreetcar> FSpaceStreetcar::Build(ASpaceSite& Site, const TSharedPtr<FJsonObject>& HighLine)
{
	const TSharedPtr<FJsonObject>* Data = nullptr;
	if (!HighLine || !HighLine->TryGetObjectField(TEXT("streetcars"), Data)) { return {}; }
	auto Loop = MakeShared<FSpaceStreetcar>();
	Loop->Home = &Site;
	Loop->bCurbWait=!FParse::Param(FCommandLine::Get(),TEXT("PriorTramYield"));
	if (!Loop->Read(*Data) || !Loop->Assemble(Site,*Data))
	{
		Loop->Shutdown();
		UE_LOG(LogTemp, Warning, TEXT("[streetcars] Q1 unavailable. Keeping the public walkways open."));
		return {};
	}
	UE_LOG(LogTemp, Display, TEXT("[streetcars] Q1 open, %.2f m loop, 3 cars, 4 stops, 24 seats"), Loop->Road.Length());
	return Loop;
}

bool FSpaceStreetcar::Read(const TSharedPtr<FJsonObject>& Service)
{
	using namespace SpaceStreetMotion;
	using QuayStreet::FList;
	const FList *Rows=nullptr, *Stops=nullptr, *Starts=nullptr;
	if (!Service.IsValid() || !Service->TryGetArrayField(TEXT("track"), Rows) || Rows->Num()!=Segments+1 ||
		!Service->TryGetArrayField(TEXT("stops"), Stops) || Stops->Num()!=StopCount ||
		!Service->TryGetArrayField(TEXT("starts"), Starts) || Starts->Num()!=FleetSize) { return false; }
	for (int32 I=0; I<Rows->Num(); ++I)
	{
		const FList* P=nullptr;
		if (!(*Rows)[I]->TryGetArray(P) || P->Num()!=3 ||
			!(*P)[0]->TryGetNumber(Road.Points[I].X) || !(*P)[1]->TryGetNumber(Road.Points[I].Y) ||
			!(*P)[2]->TryGetNumber(Road.Points[I].Z)) { return false; }
	}
	std::array<int, StopCount> Indices{};
	for (int32 I=0; I<StopCount; ++I)
	{
		const TSharedPtr<FJsonObject>* StopInfo=nullptr;
		if (!(*Stops)[I]->TryGetObject(StopInfo) || !(*StopInfo)->TryGetNumberField(TEXT("index"), Indices[I]) ||
			!(*StopInfo)->TryGetStringField(TEXT("label"), Labels[I]) || Labels[I].IsEmpty() || Labels[I].Len()>16) { return false; }
	}
	if (!Road.Finish(Indices)) { return false; }
	int32 Previous=INDEX_NONE;
	for (int32 I=0; I<FleetSize; ++I)
	{
		int32 Station=INDEX_NONE;
		if (!(*Starts)[I]->TryGetNumber(Station) || Station<=Previous || Station>=StopCount) { return false; }
		Previous=Station;
		Cars[I].State.Start(Road,Station);
	}
	return true;
}

bool FSpaceStreetcar::Assemble(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Service)
{
	using namespace SpaceStreetMotion;
	using QuayStreet::FList;
	const FList* Fleet=nullptr;
	FString Tire, Door, Sill;
	if (!Service->TryGetArrayField(TEXT("fleet"), Fleet) || Fleet->Num()!=FleetSize
		|| !Service->TryGetStringField(TEXT("tire"), Tire) || !Service->TryGetStringField(TEXT("door"), Door)
		|| !Service->TryGetStringField(TEXT("step"), Sill)) { return false; }
	auto* Wheel = QuayStreet::Load(Tire);
	auto* Leaf = QuayStreet::Load(Door);
	auto* Glass = QuayStreet::Load(Door,true);
	auto* Tread = QuayStreet::Load(Sill);
	if (!Wheel || !Leaf || !Glass || !Tread) { return false; }
	auto Attach = [&](USceneComponent* Part, USceneComponent* Parent, const FTransform& Pose)
	{
		Part->SetupAttachment(Parent);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetRelativeTransform(Pose);
		Site.AddInstanceComponent(Part);
		Components.Add(Part);
	};
	auto Mesh = [&](UStaticMesh* Asset, USceneComponent* Parent, const FTransform& Pose, bool bSolid)
	{
		auto* Part = NewObject<UStaticMeshComponent>(&Site);
		Attach(Part,Parent,Pose);
		Part->SetStaticMesh(Asset);
		Part->SetCanEverAffectNavigation(false);
		Part->SetGenerateOverlapEvents(false);
		Part->SetCollisionProfileName(bSolid ? TEXT("BlockAllDynamic") : TEXT("NoCollision"));
		if (!bSolid)
		{
			Part->SetCastShadow(false);
			Part->bAffectDistanceFieldLighting = false;
		}
		Part->RegisterComponent();
		return Part;
	};
	for (int32 I=0; I<FleetSize; ++I)
	{
		FVehicle& Car = Cars[I];
		FString Name;
		if (!(*Fleet)[I]->TryGetString(Name)) { return false; }
		UStaticMesh* Shell = QuayStreet::Load(Name);
		UStaticMesh* Pane = QuayStreet::Load(Name,true);
		if (!Shell || !Pane) { return false; }
		auto* Body = Mesh(Shell,Site.GetRootComponent(),PoseAt(Car.State.S),true);
		Car.Body=Body;
		Mesh(Pane,Body,FTransform::Identity,false);
		for (int32 J=0; J<2; ++J)
		{
			auto* Side = Mesh(Leaf,Body,FTransform(FVector(J ? 135.9 : -135.9,141.4,Floor*100.)),true);
			Car.Doors[J]=Side;
			Mesh(Glass,Side,FTransform::Identity,false);
		}
		Car.Step = Mesh(Tread,Body,FTransform(FVector(0.,145.8,26.3)),true);
		for (int32 J=0; J<4; ++J)
		{
			const FVector Offset((J/2 ? Axle : -Axle)*100.,(J%2 ? Gauge : -Gauge)*100.,WheelRadius*100.);
			Car.Wheels[J]=Mesh(Wheel,Body,FTransform(Offset),false);
		}
		auto* Panel = NewObject<UTextRenderComponent>(&Site);
		Attach(Panel,Body,FTransform(FRotator(0.,90.,0.),FVector(0.,-99.1,254.1)));
		Panel->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Panel->SetCastShadow(false);
		Panel->SetHorizontalAlignment(EHTA_Center);
		Panel->SetVerticalAlignment(EVRTA_TextCenter);
		Panel->SetTextRenderColor(FColor(255,204,122));
		Panel->SetWorldSize(13.5f);
		Panel->SetCullDistance(4200.f);
		Panel->RegisterComponent();
		Car.Display=Panel;
		Announce(Car);
		auto* Dome = NewObject<UPointLightComponent>(&Site);
		Attach(Dome,Body,FTransform(FVector(0.,0.,236.3)));
		Dome->SetLightColor(FLinearColor(1.f,.773f,.541f));
		Dome->SetIntensity(2240.f);
		Dome->SetAttenuationRadius(358.f);
		Dome->SetSourceRadius(43.f);
		Dome->SetCastShadows(false);
		Dome->MaxDrawDistance=5700.f;
		Dome->MaxDistanceFadeRange=1600.f;
		Dome->RegisterComponent();
	}
	return true;
}

void FSpaceStreetcar::Shutdown()
{
	ReleaseSeats();
	for (FVehicle& Car : Cars)
	{
		if (ASpaceNpc* Driver = Car.Driver.Get()) { Driver->bStreetcarDriver=false; }
	}
	for (int32 I=Components.Num()-1; I>=0; --I)
	{
		if (USceneComponent* Component=Components[I].Get()) { Component->DestroyComponent(); }
	}
	Components.Reset();
}

FTransform FSpaceStreetcar::PoseAt(double S) const
{
	const auto Pose=Road.At(S);
	return ASpaceSite::InstanceLocalTransform(FVector(Pose.Origin.X,Pose.Origin.Y,Pose.Origin.Z),
		FMath::RadiansToDegrees(Pose.Heading),0.,0.,1.,true);
}

FTransform FSpaceStreetcar::Frame(int32 Car) const
{
	auto* Body=Cars[Car].Body.Get();
	return Body ? Body->GetComponentTransform() : FTransform::Identity;
}

const ASpaceNpc* FSpaceStreetcar::Operator(int32 Car) const
{
	return Cars[Car].Driver.Get();
}

FTransform FSpaceStreetcar::Stop(int32 Station) const
{
	return PoseAt(Road.Stations[Station])*Home->GetActorTransform();
}

FTransform FSpaceStreetcar::Ahead(int32 Car, double Metres) const
{
	return PoseAt(Cars[Car].State.S+Metres)*Home->GetActorTransform();
}

double FSpaceStreetcar::DistanceTo(int32 Car, int32 Station) const
{
	return Road.Wrap(Road.Stations[Station]-Cars[Car].State.S);
}

int32 FSpaceStreetcar::Nearest(int32 Station) const
{
	int32 Choice = 0;
	for (int32 I=1; I<SpaceStreetMotion::FleetSize; ++I)
	{
		if (DistanceTo(I,Station)<DistanceTo(Choice,Station)) { Choice=I; }
	}
	return Choice;
}

void FSpaceStreetcar::Announce(FVehicle& Car)
{
	using SpaceStreetMotion::EStop;
	const auto& C=Car.State;
	const int32 Index = C.Moving() ? C.Next() : C.Station;
	FString Label = Labels[Index].ToUpper();
	if (C.Waiting) { Label = TEXT("KEEP DOORS CLEAR"); }
	else if (C.Brake) { Label = TEXT("Q1   WAITING"); }
	else if (C.Moving()) { Label=TEXT("NEXT  ")+Label; }
	else if (C.Phase==EStop::Boarding)
	{
		Label+=FString::Printf(TEXT("    %d s"),FMath::CeilToInt(C.Dwell));
	}
	else if (C.Phase==EStop::Closing || C.Phase==EStop::Retracting) { Label=TEXT("DOORS CLOSING"); }
	if (Label!=Car.Legend && Car.Display.IsValid())
	{
		Car.Legend=Label;
		Car.Display->SetText(FText::FromString(Label));
	}
}

void FSpaceStreetcar::SetDriver(int32 Car, ASpaceNpc* Driver)
{
	if (!IsValid(Driver) || Car<0 || Car>=SpaceStreetMotion::FleetSize || !Cars[Car].Body.IsValid()) { return; }
	Driver->bStreetcarDriver=true;
	Cars[Car].Driver=Driver;
	UpdateDriver(Cars[Car],Frame(Car));
}

void FSpaceStreetcar::UpdateDriver(FVehicle& Car, const FTransform& Old)
{
	ASpaceNpc* Driver=Car.Driver.Get();
	if (!Driver || !Car.Body.IsValid()) { return; }
	const FTransform& To=Car.Body->GetComponentTransform();
	const FQuat Turn=To.GetRotation()*Old.GetRotation().Inverse();
	const FVector At=To.TransformPositionNoScale(FVector(269.3,0.,34.6));
	const FVector Delta=Driver->GetActorLocation()-Driver->FloorAt;
	Driver->FloorAt=Driver->PostCm=Driver->ErrandAt=At;
	Driver->Up=To.GetUnitAxis(EAxis::Z);
	Driver->HomeFacing=Driver->ErrandFace=To.GetUnitAxis(EAxis::X);
	Driver->Facing=Turn.RotateVector(Driver->Facing);
	Driver->SetActorLocationAndRotation(At+Turn.RotateVector(Delta),Turn*Driver->GetActorQuat(),
		false,nullptr,ETeleportType::TeleportPhysics);
}


void FSpaceStreetcar::Position(FVehicle& Car, TArrayView<ASpaceCharacter*> Guests,
	double OldStep, double OldDoor, double OldS)
{
	using namespace SpaceStreetMotion;
	UStaticMeshComponent* Body=Car.Body.Get();
	if (!Body) { return; }
	const FCar& State=Car.State;
	const auto Teleport=ETeleportType::TeleportPhysics;
	if (State.Door!=OldDoor)
	{
		const double X=43.+92.9*FMath::SmoothStep(0.,1.,State.Door);
		for (int32 J=0; J<2; ++J)
		{
			if (auto* Door=Car.Doors[J].Get())
			{
				Door->SetRelativeLocation(FVector(J ? X : -X,141.4,Floor*100.),false,nullptr,Teleport);
			}
		}
	}
	if (Car.Step.IsValid() && State.Step!=OldStep)
	{
		const double Y=108.4+37.4*FMath::SmoothStep(0.,1.,State.Step);
		Car.Step->SetRelativeLocation(FVector(0.,Y,26.3),false,nullptr,Teleport);
	}
	if (State.S==OldS) { return; }

	const FTransform Old=Body->GetComponentTransform();
	Body->SetRelativeTransform(PoseAt(State.S),false,nullptr,Teleport);
	const FTransform& Now=Body->GetComponentTransform();
	UpdateDriver(Car,Old);
	const FQuat Turn=Now.GetRotation()*Old.GetRotation().Inverse();
	for (ASpaceCharacter* Walker : Guests)
	{
		const FVector Foot=Old.InverseTransformPositionNoScale(Walker->GetActorLocation());
		Walker->SetActorLocationAndRotation(Now.TransformPositionNoScale(Foot),Turn*Walker->GetActorQuat(),
			false,nullptr,Teleport);
		Walker->FollowDeckTurn(Turn);
		if (Walker->ActivePlayerSmartClaim.MovingSeatFrame.Get()==Body)
		{
			RefreshSeat(*Walker, Walker->ActivePlayerSmartClaim);
		}
		if (auto* Motion=Walker->GetCharacterMovement())
		{
			Motion->Velocity=Turn.RotateVector(Motion->Velocity);
			const auto* Base=Cast<USceneComponent>(Walker->GetMovementBaseObject());
			if (Base && (Base==Body || Base->IsAttachedTo(Body))) { Motion->SaveBaseLocation(); }
		}
	}
	const double Roll=FMath::UnwindDegrees(-FMath::RadiansToDegrees(State.Total/WheelRadius));
	const double Curve=Road.Curvature(State.S);
	for (int32 J=0; J<4; ++J)
	{
		if (auto* Wheel=Car.Wheels[J].Get())
		{
			const double Offset=J%2 ? -Gauge : Gauge;
			const double Steer=FMath::RadiansToDegrees(FMath::Atan2((J/2 ? -Axle : Axle)*Curve,1.-Curve*Offset));
			// Rotate about the axle after steering, in the same local frame
			// as the sprung body. The decorated outside face is mirrored.
			const FQuat Spin(FVector::RightVector,FMath::DegreesToRadians(-Roll));
			const FQuat Yaw(FVector::UpVector,FMath::DegreesToRadians(Steer));
			Wheel->SetRelativeRotation(Yaw*Spin,false,nullptr,Teleport);
		}
	}
}

bool FSpaceStreetcar::ClearToPause(const FVector& Feet) const
{
	const ASpaceSite* Site=Home.Get();
	if (!bCurbWait || !Site) { return true; }
	const auto At=QuayStreet::SitePoint(Site->GetActorTransform().Inverse(),Feet);
	return SpaceStreetMotion::FFootway::Locate(Road,At).CanPause();
}

bool FSpaceStreetcar::WaitToCross(const FVector& Feet,const FVector& Way,uint32 Seed,FVector& Look) const
{
	const ASpaceSite* Site=Home.Get();
	if (!bCurbWait || !Site || Wake>0.) { return false; }
	const FTransform Inverse=Site->GetActorTransform().Inverse();
	const auto At=QuayStreet::SitePoint(Inverse,Feet);
	const auto Spot=SpaceStreetMotion::FFootway::Locate(Road,At);
	if (!Spot.Crossing(QuayStreet::SitePoint(Inverse,Way),Seed)) { return false; }
	for (const auto& Car:Cars)
	{
		if (!Spot.Wait(Road,Car.State)) { continue; }
		const auto Front=Road.Position(Car.State.S+2.5);
		const FVector Delta=FVector(Front.X-At.X,At.Y-Front.Y,0.);
		Look=Site->GetActorTransform().TransformVectorNoScale(Delta.GetSafeNormal());
		return true;
	}
	return false;
}

void FSpaceStreetcar::Tick(ASpaceSite& Site, float DeltaSeconds)
{
	using namespace SpaceStreetMotion;
	if (DeltaSeconds<=0.f || Site.IsHidden()) { return; }
	Wake-=DeltaSeconds;
	if (Wake>0.) { return; }
	auto* World=Site.GetWorld();
	auto* PC=World ? World->GetFirstPlayerController() : nullptr;
	if (!PC) { return; }
	const FTransform Inverse=Site.GetActorTransform().Inverse();
	const auto Nearby = [&](const FVector& Location)
	{
		const auto P=QuayStreet::SitePoint(Inverse,Location);
		return std::abs(P.X-201.)<466. && std::abs(P.Y-309.)<401. && std::abs(P.Z-3.5)<283.;
	};
	if ((!PC->PlayerCameraManager || !Nearby(PC->PlayerCameraManager->GetCameraLocation())) &&
		(!PC->GetPawn() || !Nearby(PC->GetPawn()->GetActorLocation())))
	{
		// No searches, passenger animations or motion work at other ports.
		Wake=.37;
		return;
	}

	TArray<FPedestrian,TInlineAllocator<32>> People;
	const auto Pedestrian=[&](const FVector& Feet, ASpaceCharacter* Player, ASpaceNpc* Person)
	{
		const FPoint P=QuayStreet::SitePoint(Inverse,Feet);
		if (std::abs(P.X-200.)<105. && std::abs(P.Y-309.)<28. && std::abs(P.Z-3.5)<5.5)
		{
			People.Add({P,Player,Person});
		}
	};
	for (TActorIterator<ASpaceCharacter> It(World); It; ++It)
	{
		ASpaceCharacter* Player=*It;
		if (IsValid(Player) && !Player->IsHidden() && !Player->IsAboard() && !Player->IsRiding())
		{
			Pedestrian(QuayStreet::Feet(*Player),Player,nullptr);
		}
	}
	for (const TObjectPtr<AActor>& Actor : Site.Folk())
	{
		auto* Local=Cast<ASpaceNpc>(Actor.Get());
		if (IsValid(Local) && !Local->IsHidden() && !Local->IsAway() && !Local->IsStreetcarDriver())
		{
			Pedestrian(Local->FloorPoint(),nullptr,Local);
		}
	}

	Signs-=DeltaSeconds;
	for (int32 I=0; I<FleetSize; ++I)
	{
		FVehicle& Car=Cars[I];
		FCar& State=Car.State;
		const FPose Start=Road.At(State.S);
		const double S=State.S, Doors=State.Door, Sill=State.Step;
		FAccess Access;
		TArray<ASpaceCharacter*,TInlineAllocator<2>> Aboard;
		TArray<FPoint,TInlineAllocator<12>> Crossings;
		for (const FPedestrian& Ped : People)
		{
			const auto P=Start.ToLocal(Ped.At);
			if (std::abs(P.X)>22. || std::abs(P.Y)>21.) { continue; }
			Access.Observe(P,Ped.Player!=nullptr);
			if (Ped.Player && (FAccess::InCabin(P) || FAccess::OnRoof(P)
				|| Ped.Player->ActiveSmartObjectClaim().MovingSeatFrame.Get()==Car.Body.Get()))
			{
				Aboard.Add(Ped.Player);
			}
			else if (P.Z>-.84 && P.Z<3.26)
			{
				Crossings.Add(Ped.At);
			}
		}

		// Stop for pedestrians and for the back of a delayed car. Test
		// along the actual upcoming bend, not a straight line from the cab.
		double Gap=FollowingGap(Road,State,Cars[(I+1)%FleetSize].State);
		if (!Crossings.IsEmpty() && (State.Moving() || State.Phase==EStop::Secured))
		{
			Gap=std::min(Gap,FreeRoad(Road,S,Crossings.GetData(),Crossings.Num()));
		}
		double Remaining=FMath::Min(.155,static_cast<double>(DeltaSeconds));
		while (Remaining>1.e-6)
		{
			const double Dt=std::min(Remaining,.027);
			const double Before=State.Total;
			State.Advance(Road,Dt,Access,Gap);
			Gap=std::max(0.,Gap-(State.Total-Before));
			Remaining-=Dt;
		}
		// Some ambient walks finish early against a stopped car (in
		// particular when a crowd has to wait for a crossing). Ask only
		// the actual obstructing walkers to clear it. The passenger and
		// road sensors still run on their real feet, every frame.
		if ((State.Brake || State.Waiting) && State.Speed<=.025)
		{
			Car.Delayed+=DeltaSeconds;
			if (Car.Delayed>=Car.BellAt)
			{
				const int32 Ring=FMath::FloorToInt((Car.BellAt-.67)/2.66);
				Car.BellAt+=2.66;
				int32 Blockers=0;
				for (const auto& Person : People)
				{
					ASpaceNpc* Local=Person.Local;
					const FVector Aim=Local && !Local->Way.IsEmpty() ? (Local->Way[0]-Local->FloorAt).GetSafeNormal()
						: FVector::ZeroVector;
					const FVector Direction=Inverse.TransformVectorNoScale(Aim);
					FPoint Curb;
					if (!Shoulder(Road,State.S,Person.At,{Direction.X,-Direction.Y,Direction.Z},State.Waiting,Ring%4,Curb))
					{
						continue;
					}
					++Blockers;
					if (Ring==1 || Ring==5)
					{
						UE_LOG(LogTemp, Display, TEXT("[streetcars] Q1 %d held %.1fs S %.2fm at %d by %s %.2f/%.2f/%.2f"),
							I,Car.Delayed,State.S,State.Station,Local ? *Local->GetName() : TEXT("player"),
							Person.At.X,Person.At.Y,Person.At.Z);
					}
					if (!Local || Local->IsDead() || Local->IsArrivedAtSmartSlot() || Local->Site!=&Site) { continue; }
					Local->StreetShoulderCm=FVector(Curb.X,-Curb.Y,Curb.Z)*100.;
					Local->StreetYieldUntil=World->GetTimeSeconds()+2.58;
				}
				if (Blockers==0 && (Ring==1 || Ring==5))
				{
					UE_LOG(LogTemp, Display, TEXT("[streetcars] Q1 %d queued %.1fs S %.2fm gap %.2fm leading car S %.2f"),
						I,Car.Delayed,State.S,Gap,Cars[(I+1)%FleetSize].State.S);
				}
			}
		}
		else
		{
			if (Car.Delayed>3.)
			{
				UE_LOG(LogTemp,Display,TEXT("[streetcars] Q1 %d released after %.2fs S %.2fm at %d"),
					I,Car.Delayed,State.S,State.Station);
			}
			Car.Delayed=.0;
			Car.BellAt=.68;
		}
		Position(Car,MakeArrayView(Aboard),Sill,Doors,S);
		if (Signs<=0.) { Announce(Car); }
	}
	if (Signs<=0.) { Signs=.153; }
}

bool ASpaceNpc::StepAsideForCar(double Dt)
{
	if (!Site || !Site->Streetcars() || StreetYieldUntil<GetWorld()->GetTimeSeconds() || Sitting>.05 ||
		IsArrivedAtSmartSlot() || bAway || IsDead() || bStreetcarDriver || ChatWith.IsValid())
	{
		StreetYieldUntil=0.;
		return false;
	}
	// Use the regular swept walking capsule and grounded foot placement,
	// even when the walker is beyond the cheaper far-walk threshold. Do
	// not consume the scheduled destination or release a reserved seat.
	const FVector Delta=FVector::VectorPlaneProject(
		Site->GetActorTransform().TransformPositionNoScale(StreetShoulderCm)-FloorAt,Up);
	const double GapCm=Delta.Size();
	if (GapCm<13. || GapCm>695.)
	{
		StreetYieldUntil=0.;
		return false;
	}
	const FVector Aside=Delta/GapCm;
	const double StepSpeed=FMath::Min(202.,GapCm/FMath::Max(.001,Dt));
	// At a stopped bumper an extra 26cm of forward feeler can hit
	// the car even when a full capsule sweep of the step is clear.
	const bool Moved=Advance(Aside,StepSpeed,Dt,!FParse::Param(FCommandLine::Get(),TEXT("PriorTramYield")));
	Present(Dt,Moved ? StepSpeed : .0,Moved ? MoveDir : FVector::ZeroVector,Aside,false);
	return true;
}

bool FSpaceStreetcar::RefreshSeat(const ASpaceCharacter& By, FSpaceSmartObjectClaim& Slot)
{
	const USceneComponent* Cab=Slot.MovingSeatFrame.Get();
	if (!Cab || !Cab->IsRegistered() || !IsValid(Cab->GetOwner()) || Cab->GetOwner()->IsHidden()
		|| Slot.MovingSeatIndex<0 || Slot.MovingSeatIndex>=Seats) { return false; }
	const FTransform& Pose=Cab->GetComponentTransform();
	const int32 Index=Slot.MovingSeatIndex;
	Slot.EntryStandWorldCm=Pose.TransformPositionNoScale(QuayStreet::StandCm(Index));
	Slot.SeatHipWorldCm=Pose.TransformPositionNoScale(QuayStreet::SeatCm(Index));
	Slot.FacingWorld=Pose.GetUnitAxis(EAxis::Y)*(Index&2 ? 1. : -1.);
	// An external relocation must never pull the player back to a seat.
	return FVector::DistSquared(By.GetActorLocation(),Slot.SeatHipWorldCm)<FMath::Square(285.);
}

bool FSpaceStreetcar::FindAisle(const ASpaceCharacter& By, FSpaceSmartObjectClaim& Slot)
{
	const auto* Frame=Slot.MovingSeatFrame.Get();
	const UCapsuleComponent* Capsule=By.GetCapsuleComponent();
	if (!Frame || !Capsule || !By.GetWorld()) { return false; }
	const FTransform& Pose=Frame->GetComponentTransform();
	const FVector Up=Pose.GetUnitAxis(EAxis::Z);
	const auto Shape=FCollisionShape::MakeCapsule(Capsule->GetScaledCapsuleRadius(),Capsule->GetScaledCapsuleHalfHeight());
	FCollisionQueryParams Filter(TEXT("StreetcarAisle"),true,&By);
	for (double Offset : {0.,-.39,.39,-.76,.76})
	{
		FVector P=QuayStreet::StandCm(Slot.MovingSeatIndex);
		P.X+=Offset*100.;
		if (P.X>184. || P.X< -291.) { continue; }
		const FVector Here=Pose.TransformPositionNoScale(P);
		if (!By.GetWorld()->OverlapBlockingTestByChannel(Here+Up*(Capsule->GetScaledCapsuleHalfHeight()+2.),
			Pose.GetRotation(),ECC_Pawn,Shape,Filter))
		{
			Slot.EntryStandWorldCm=Here;
			return true;
		}
	}
	return false;
}

bool FSpaceStreetcar::Occupied(const FVehicle& Car, int32 Index) const
{
	const ASpaceCharacter* Person = Car.Occupants[Index].Get();
	return Person && QuayStreet::Matches(*Person,Car.Body.Get(),Index);
}

int32 FSpaceStreetcar::Select(const ASpaceCharacter& By, int32& Car) const
{
	Car=INDEX_NONE;
	if (!Home.IsValid() || By.IsDown() || By.IsRiding() || By.IsAboard() || By.IsCarrying()
		|| By.IsInSmartObjectSlot() || By.IsInTacticalCover()) { return INDEX_NONE; }
	const FVector Feet=QuayStreet::Feet(By);
	for (int32 I=0; I<SpaceStreetMotion::FleetSize; ++I)
	{
		const UStaticMeshComponent* Body=Cars[I].Body.Get();
		if (!Body || FVector::DistSquared(Feet,Body->GetComponentLocation())>FMath::Square(441.)) { continue; }
		const FTransform& Pose=Body->GetComponentTransform();
		const FVector At=Pose.InverseTransformPositionNoScale(Feet);
		if (std::abs(At.Y)>66. || std::abs(At.Z-34.6)>26. || std::abs(At.X)>327.) { continue; }
		const FVector Head=Pose.InverseTransformPositionNoScale(By.InteractionHeadCm());
		const FVector Aim=Pose.InverseTransformVectorNoScale(By.InteractionAim()).GetSafeNormal();
		double Best=1.e6;
		int32 Index=INDEX_NONE;
		for (int32 J=0; J<Seats; ++J)
		{
			if (Occupied(Cars[I],J)) { continue; }
			const FVector Hip=QuayStreet::SeatCm(J);
			const double D=FVector::Dist2D(At,Hip);
			const FVector Sight=(Hip+FVector(0.,0.,19.)-Head).GetSafeNormal();
			const double Alignment=Aim.Dot(Sight);
			if (D>167. || Alignment<.836) { continue; }
			const double Cost=D+390.*(1.-Alignment);
			if (Cost<Best) { Best=Cost; Index=J; }
		}
		if (Index!=INDEX_NONE) { Car=I; }
		return Index;
	}
	return INDEX_NONE;
}

FString FSpaceStreetcar::Prompt(const ASpaceCharacter& By) const
{
	int32 Car=INDEX_NONE;
	return Select(By,Car)==INDEX_NONE ? FString() : TEXT("Take a seat on Q1");
}

bool FSpaceStreetcar::TakeSeat(ASpaceCharacter& By)
{
	int32 Car=INDEX_NONE;
	const int32 Index=Select(By,Car);
	if (Index==INDEX_NONE || Car==INDEX_NONE) { return false; }
	FSpaceSmartObjectClaim Slot;
	Slot.MovingSeatFrame=Cars[Car].Body.Get();
	Slot.MovingSeatIndex=Index;
	Slot.PartId=TEXT("wg01_tram");
	Slot.Family=TEXT("streetcar");
	Slot.SlotName=FString::Printf(TEXT("window_%d"),Index);
	Slot.SlotKindMask=ESpaceSmartSlotKind::SitDinerBooth;
	Slot.bHasSeatHip=true;
	Slot.bAllowNpc=false;
	if (!RefreshSeat(By,Slot) || !FindAisle(By,Slot) || !By.EnterPlayerSmartObject(Home.Get(),Slot)) { return false; }
	Cars[Car].Occupants[Index]=&By;
	return true;
}

void FSpaceStreetcar::ReleaseSeats()
{
	for (FVehicle& Car : Cars)
	{
		for (int32 I=0; I<Seats; ++I)
		{
			if (Occupied(Car,I)) { Car.Occupants[I]->ReleasePlayerSmartObjectClaim(false); }
			Car.Occupants[I].Reset();
		}
	}
}

