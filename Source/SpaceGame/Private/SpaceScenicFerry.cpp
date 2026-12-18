#include "SpaceScenicFerry.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/PackageName.h"
#include "SpaceCharacter.h"
#include "SpaceSite.h"

namespace CrescentBay
{
	using FList = TArray<TSharedPtr<FJsonValue>>;
	constexpr int32 Cabin = 2;
	constexpr double Dwell = 6.5;
	constexpr double ReturnWait = 12.;
	constexpr double GateSeconds = 1.33;

	static FVector Cm(double X, double Y, double Z)
	{
		return ASpaceSite::SiteLocalCm(FVector(X,Y,Z), true);
	}

	static FVector LocalM(const FTransform& Frame, const FVector& WorldCm)
	{
		const FVector P = Frame.InverseTransformPositionNoScale(WorldCm);
		return FVector(P.X,-P.Y,P.Z) * .01;
	}

	static bool Inside(const FVector& P)
	{
		return P.Y >= -3.1 && P.Y < 3.488 && P.X > -9.04 && P.X < 7.31 && P.Z > -.025 && P.Z < 2.92;
	}

	static bool Threshold(const FVector& P)
	{
		return FMath::Abs(P.X) < 2.53 && P.Y > 2.986 && P.Y < 4.81 && P.Z > -.083 && P.Z < 3.;
	}

	static UStaticMesh* Load(const TSharedPtr<FJsonObject>& Service, const TCHAR* Key)
	{
		FString Path;
		if (!Service->TryGetStringField(Key, Path) || !Path.StartsWith(TEXT("/Game/Art/Modular/"))) { return nullptr; }
		FString Package, Object;
		if (!Path.Split(TEXT("."), &Package, &Object) || !FPackageName::DoesPackageExist(Package)) { return nullptr; }
		return LoadObject<UStaticMesh>(nullptr, *Path);
	}

	// The compiler supplies evenly spaced positions and unwrapped yaw
	// angles. Preserve the heading across the -180 degree return turn.
	template<typename T>
	static T Interpolate(const T& A, const T& B, const T& C, const T& D, double U)
	{
		return FMath::CubicInterp(B, (C-A)*.5, C, (D-B)*.5, U);
	}
}

bool FSpaceScenicFerry::FSample::Read(const TSharedPtr<FJsonValue>& Value)
{
	const CrescentBay::FList* Values = nullptr;
	return Value && Value->TryGetArray(Values) && Values->Num() == 4
		&& (*Values)[0]->TryGetNumber(PositionM.X) && (*Values)[1]->TryGetNumber(PositionM.Y)
		&& (*Values)[2]->TryGetNumber(PositionM.Z) && (*Values)[3]->TryGetNumber(YawDeg)
		&& !PositionM.ContainsNaN() && PositionM.SizeSquared() < FMath::Square(1200.)
		&& FMath::Abs(YawDeg) < 720.;
}

FTransform FSpaceScenicFerry::FSample::Transform() const
{
	return ASpaceSite::InstanceLocalTransform(PositionM, YawDeg, 0., 0., 1., true);
}

TSharedPtr<FSpaceScenicFerry> FSpaceScenicFerry::Build(ASpaceSite& Site, const TSharedPtr<FJsonObject>& HighLine)
{
	const TSharedPtr<FJsonObject>* Service = nullptr;
	if (!HighLine || !HighLine->TryGetObjectField(TEXT("scenic"), Service)) { return {}; }
	auto State = MakeShared<FSpaceScenicFerry>();
	if (!State->Read(*Service) || !State->Assemble(Site,*Service))
	{
		State->Shutdown();
		UE_LOG(LogTemp, Warning, TEXT("[tide-line] Scenic service unavailable, using fixed piers and express services"));
		return {};
	}
	UE_LOG(LogTemp, Display, TEXT("[tide-line] Crown Quay to East Market %.1fs, return %.1fs"),
		State->SailingTime(0), State->SailingTime(1));
	return State;
}

bool FSpaceScenicFerry::Read(const TSharedPtr<FJsonObject>& Service)
{
	using namespace CrescentBay;
	FString Version;
	const FList *Legs = nullptr, *Rows = nullptr;
	if (!Service || !Service->TryGetStringField(TEXT("schema"),Version) || Version != TEXT("crescent_bay_v1")
		|| !Service->TryGetArrayField(TEXT("departures"), Legs) || Legs->Num() != 2
		|| !Service->TryGetNumberField(TEXT("interval_s"), Interval) || Interval < .05 || Interval > .5
		|| !Service->TryGetNumberField(TEXT("freeboard_m"), Freeboard) || Freeboard < 2. || Freeboard > 2.3
		|| !Service->TryGetNumberField(TEXT("leaf_shut"), ClosedX) || !Service->TryGetNumberField(TEXT("leaf_open"), OpenX)
		|| !Service->TryGetNumberField(TEXT("gate_y"), GateY) || !Service->TryGetNumberField(TEXT("cabin_y"), DoorY)
		|| ClosedX < 1. || ClosedX > 1.1 || OpenX - ClosedX < 2.1 || OpenX > 3.36
		|| GateY < 4.12 || GateY > 4.4 || DoorY < 3.4 || DoorY > 3.59
		|| !Origin.Read(Service->TryGetField(TEXT("origin")))
		|| !Service->TryGetArrayField(TEXT("seating"), Rows) || Rows->Num() > 12) { return false; }
	for (const auto& Seat : *Rows)
	{
		if (!Seats.AddDefaulted_GetRef().Read(Seat)) { return false; }
	}
	for (int32 Leg = 0; Leg < 2; ++Leg)
	{
		if (!(*Legs)[Leg]->TryGetArray(Rows) || Rows->Num() < 16 || Rows->Num() > 1800) { return false; }
		TArray<FSample>& Path = Tracks[Leg];
		for (const auto& Row : *Rows)
		{
			FSample Point;
			if (!Point.Read(Row) || (!Path.IsEmpty() && (FVector::Distance(Path.Last().PositionM, Point.PositionM) > Interval * 21.
				|| FMath::Abs(Path.Last().YawDeg-Point.YawDeg) > Interval * 18.))) { return false; }
			Path.Add(Point);
		}
	}
	for (int32 Leg = 0; Leg < 2; ++Leg)
	{
		const FSample& A = Tracks[Leg].Last();
		const FSample& B = Tracks[1-Leg][0];
		if (!A.PositionM.Equals(B.PositionM,.001) || FMath::Abs(FMath::UnwindDegrees(A.YawDeg-B.YawDeg)) > .005)
		{
			return false;
		}
	}
	return true;
}

bool FSpaceScenicFerry::Assemble(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Service)
{
	using namespace CrescentBay;
	UStaticMesh* HullAsset = Load(Service, TEXT("boat"));
	UStaticMesh* Jetty = Load(Service, TEXT("market"));
	UStaticMesh* Bridge = Load(Service, TEXT("stairs"));
	UStaticMesh* Leaf = Load(Service, TEXT("gate"));
	UStaticMesh* GateGlass = Load(Service, TEXT("gate_glass"));
	UStaticMesh* Canopy = Load(Service, TEXT("cabin"));
	UStaticMesh* Glass = Load(Service, TEXT("glass"));
	UStaticMesh* Arcade = Load(Service, TEXT("arcade"));
	UStaticMesh* Bench = Load(Service, TEXT("bench"));
	if (!HullAsset || !Jetty || !Bridge || !Leaf || !GateGlass || !Canopy || !Glass || !Arcade || !Bench)
	{
		return false;
	}
	auto Attach = [&](USceneComponent* Part, USceneComponent* Parent, const FTransform& Pose)
	{
		Part->SetupAttachment(Parent);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetRelativeTransform(Pose);
		Site.AddInstanceComponent(Part);
		Parts.Add(Part);
	};
	auto Mesh = [&](UStaticMesh* Asset, USceneComponent* Parent, const FTransform& Pose, bool bTrim=false)
	{
		auto* Part = NewObject<UStaticMeshComponent>(&Site);
		Attach(Part, Parent, Pose);
		Part->SetStaticMesh(Asset);
		Part->SetCanEverAffectNavigation(false);
		Part->SetCollisionProfileName(bTrim ? TEXT("NoCollision") : TEXT("BlockAllDynamic"));
		Part->SetGenerateOverlapEvents(false);
		if (bTrim)
		{
			Part->SetCastShadow(false);
			Part->bAffectDistanceFieldLighting = false;
		}
		Part->RegisterComponent();
		return Part;
	};
	// These lamps are registered directly on the pier and boat. Use the
	// same exposure calibration as the other public interiors in SpaceSite.
	const auto Light = [&](USceneComponent* Parent, const FVector& AtCm, float Lumens, float ReachCm, bool bNeutral = false)
	{
		auto* Source = NewObject<UPointLightComponent>(&Site);
		Attach(Source, Parent, FTransform(AtCm));
		Source->SetIntensityUnits(ELightUnits::Lumens);
		Source->SetIntensity(Lumens * 2.8f);
		Source->SetAttenuationRadius(ReachCm);
		Source->SetSourceRadius(FMath::Min(79.f,ReachCm*.098f));
		Source->SetLightColor(bNeutral ? FLinearColor(.888f,.951f,1.f) : FLinearColor(1.f,.824f,.626f));
		Source->SetCastShadows(false);
		Source->MaxDrawDistance = 12500.f;
		Source->MaxDistanceFadeRange = 2900.f;
		Source->RegisterComponent();
	};
	USceneComponent* Root = Site.GetRootComponent();
	Mesh(Arcade, Root, Origin.Transform(), true);
	Piers[0] = Mesh(Bridge, Root, Tracks[0][0].Transform());
	Piers[1] = Mesh(Jetty, Root, Tracks[1][0].Transform());
	UStaticMeshComponent* Boat = Mesh(HullAsset, Root, Tracks[0][0].Transform());
	Launch = Boat;
	Mesh(Canopy, Boat, FTransform::Identity);
	Mesh(Glass, Boat, FTransform::Identity, true);
	for (const auto& Seat : Seats)
	{
		auto* Component = Mesh(Bench, Piers[1].Get(), Seat.Transform());
		Site.SmartObjects().RegisterSitePropInstance(FName(*Site.SiteName()), INDEX_NONE,
			TEXT("mkf_civic_planter_bench_4m"), Component->GetComponentTransform(), true);
	}
	for (int32 I = 0; I <= Cabin; ++I)
	{
		const bool bBoat = I == Cabin;
		USceneComponent* Frame = bBoat ? Boat : Piers[I].Get();
		for (int32 J = 0; J < 2; ++J)
		{
			const double X = (J ? 1. : -1.) * (bBoat || I == Dock ? OpenX : ClosedX);
			const FTransform Placement(FRotator(0.,J ? 180. : 0.,0.), Cm(X, bBoat ? DoorY : GateY, Freeboard));
			auto* Door = Mesh(Leaf, Frame, Placement);
			Gates[I][J] = Door;
			Mesh(GateGlass, Door, FTransform::Identity, true);
		}
		auto* Display = NewObject<UTextRenderComponent>(&Site);
		const FVector Position = bBoat ? Cm(0.,-2.786,Freeboard+2.37) : Cm(0.,4.921,Freeboard+2.792);
		Attach(Display, Frame, FTransform(FRotator(0.,-90.,0.),Position));
		Display->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Display->SetCastShadow(false);
		Display->SetHorizontalAlignment(EHTA_Center);
		Display->SetVerticalAlignment(EVRTA_TextCenter);
		Display->SetWorldSize(bBoat ? 19.f : 22.f);
		Display->SetCullDistance(5600.f);
		Display->RegisterComponent();
		Boards[I] = Display;
		if (!bBoat) { Light(Frame,Cm(0.,5.863,Freeboard+2.39),8730.f,546.f,true); }
	}
	// The two aisle lamps leave a dark gap between them at the entrance.
	// Carry a third source beneath the display and one over the sill.
	Light(Boat,Cm(-5.346,-.484,Freeboard+2.441),12920.f,634.f);
	Light(Boat,Cm(4.711,.252,Freeboard+2.441),11600.f,624.f);
	Light(Boat,Cm(0.,-1.356,Freeboard+2.517),9530.f,477.f,true);
	Light(Boat,Cm(0.,2.926,Freeboard+2.397),5100.f,367.f);
	Light(Piers[0].Get(),Cm(0.,11.853,Freeboard+3.642),8130.f,608.f);
	Light(Piers[1].Get(),Cm(0.,58.6,Freeboard+10.923),18240.f,1147.f);
	for (double Side : {-1.,1.})
	{
		Light(Piers[1].Get(), Cm(6.731*Side,58.6,Freeboard+10.41),8750.f,722.f);
	}
	Light(Piers[1].Get(), Cm(-24.,58.6,Freeboard+10.22),13880.f,823.f,true);
	Light(Piers[1].Get(), Cm(0.,40.7,Freeboard+10.22),13560.f,813.f,true);
	UpdateDisplays();
	return true;
}

void FSpaceScenicFerry::Shutdown()
{
	for (int32 I = Parts.Num()-1; I >= 0; --I)
	{
		if (USceneComponent* Part = Parts[I].Get()) { Part->DestroyComponent(); }
	}
	Parts.Reset();
}

FTransform FSpaceScenicFerry::DeckFrame(const USceneComponent* Parent) const
{
	if (!Parent) { return FTransform::Identity; }
	return FTransform(FVector(0.,0.,Freeboard*100.)) * Parent->GetComponentTransform();
}

FTransform FSpaceScenicFerry::LandingFrame(int32 Stop) const
{
	return DeckFrame(Piers[FMath::Clamp(Stop,0,1)].Get());
}

FTransform FSpaceScenicFerry::CabinFrame() const
{
	return DeckFrame(Launch.Get());
}

bool FSpaceScenicFerry::OpenAt(int32 Stop) const
{
	return Phase == EPhase::Boarding && Dock == Stop && Aperture >= .999;
}

bool FSpaceScenicFerry::UnderWay() const
{
	return Phase == EPhase::Sailing;
}

double FSpaceScenicFerry::SailingTime(int32 Stop) const
{
	return (Tracks[FMath::Clamp(Stop,0,1)].Num()-1)*Interval;
}

FTransform FSpaceScenicFerry::Hull(double Time) const
{
	using namespace CrescentBay;
	const TArray<FSample>& Route = Tracks[Dock];
	const double Duration = SailingTime(Dock);
	if (Time >= Duration) { return Tracks[1-Dock][0].Transform(); }
	if (Time <= 0.) { return Route[0].Transform(); }
	const double Frame = Time / Interval;
	const int32 I = FMath::Clamp(FMath::FloorToInt(Frame), 0, Route.Num()-2);
	const FSample& A = Route[I > 0 ? I-1 : 1];
	const FSample& B = Route[I];
	const FSample& C = Route[I+1];
	const FSample& D = Route[I+2 < Route.Num() ? I+2 : I];
	const double T = Frame-I;
	const double Yaw = Interpolate(A.YawDeg,B.YawDeg,C.YawDeg,D.YawDeg,T);
	FVector Position = Interpolate(A.PositionM,B.PositionM,C.PositionM,D.PositionM,T);
	// Tide follows the curvature of the planet. Add low-frequency heave
	// and a little list on the turns. Dock plates meet flush at rest.
	const double Swell = Time * 1.205 + .032*Position.X - .023*Position.Y;
	const double Fade = FMath::SmoothStep(0.,5.,FMath::Min(Time,Duration-Time));
	const double Rate = FMath::Lerp(C.YawDeg-A.YawDeg,D.YawDeg-B.YawDeg,T)/(2.*Interval);
	Position.Z += Fade*(.071*FMath::Sin(Swell)+.025*FMath::Sin(1.733*Swell));
	const double Pitch = .166*Fade*FMath::Cos(Swell);
	const double Roll = Fade*(.325*FMath::Sin(Swell*.613)+.054*Rate);
	return ASpaceSite::InstanceLocalTransform(Position,Yaw,Pitch,Roll,1.,true);
}

void FSpaceScenicFerry::Sail(const ASpaceSite& Site, TArrayView<ASpaceCharacter*> OnBoard)
{
	auto* Boat = Launch.Get();
	if (!Boat) { return; }
	const FTransform Before = Boat->GetComponentTransform();
	Boat->SetRelativeTransform(Hull(Clock),false,nullptr,ETeleportType::TeleportPhysics);
	const FTransform After = Boat->GetComponentTransform();
	const FVector Up = Site.GetActorUpVector();
	const FVector From = FVector::VectorPlaneProject(Before.GetUnitAxis(EAxis::X),Up).GetSafeNormal();
	const FVector To = FVector::VectorPlaneProject(After.GetUnitAxis(EAxis::X),Up).GetSafeNormal();
	const FQuat Turn = FQuat::FindBetweenNormals(From,To);
	for (ASpaceCharacter* Rider : OnBoard)
	{
		const FVector Local = Before.InverseTransformPositionNoScale(Rider->GetActorLocation());
		const FVector NewPosition = After.TransformPositionNoScale(Local);
		// Carry the capsule in deck space even at the top of a jump.
		// Gaze follows heading only. The player can pan, pitch, walk and
		// use either camera without the horizon rolling under the swell.
		Rider->SetActorLocationAndRotation(NewPosition,Turn*Rider->GetActorQuat(),false,nullptr,ETeleportType::TeleportPhysics);
		Rider->FollowDeckTurn(Turn);
		if (UCharacterMovementComponent* Move = Rider->GetCharacterMovement())
		{
			Move->Velocity = Turn.RotateVector(Move->Velocity);
			if (const auto* Base = Cast<USceneComponent>(Rider->GetMovementBaseObject()))
			{
				if (Base == Boat || Base->IsAttachedTo(Boat)) { Move->SaveBaseLocation(); }
			}
		}
	}
}

void FSpaceScenicFerry::UpdateGates()
{
	using namespace CrescentBay;
	const double Radius = FMath::Lerp(ClosedX,OpenX,FMath::SmoothStep(0.,1.,Aperture));
	for (const int32 I : {Dock, Cabin})
	{
		for (int32 J = 0; J < 2; ++J)
		{
			if (auto* Door = Gates[I][J].Get())
			{
				Door->SetRelativeLocation(Cm(J ? Radius : -Radius, I == Cabin ? DoorY : GateY, Freeboard));
			}
		}
	}
}

void FSpaceScenicFerry::UpdateDisplays()
{
	using namespace CrescentBay;
	const TCHAR* Destination = Dock ? TEXT("CROWN QUAY") : TEXT("EAST MARKET");
	const auto Count = [](double Seconds)
	{
		return FString::Printf(TEXT("  %ds"),FMath::Max(1,FMath::CeilToInt(Seconds)));
	};
	for (int32 I = 0; I <= Cabin; ++I)
	{
		UTextRenderComponent* Board = Boards[I].Get();
		if (!Board) { continue; }
		const bool bCabin = I == Cabin;
		const bool bHere = bCabin || I == Dock;
		FString Line;
		switch (Phase)
		{
		case EPhase::Boarding:
			if (!bHere) { Line = bCalled ? TEXT("CALLED") : TEXT("APPROACH TO CALL"); }
			else if (bThreshold) { Line = TEXT("DOORS HELD"); }
			else if (DepartIn >= 0.) { Line = FString(Destination)+Count(DepartIn); }
			else { Line = FString(TEXT("TO  "))+Destination; }
			break;
		case EPhase::Closing:
		case EPhase::Locked:
			Line = bHere ? TEXT("STAND CLEAR") : TEXT("ON ITS WAY");
			break;
		case EPhase::Sailing:
			Line = I == Dock ? TEXT("DEPARTED") : FString(bCabin ? Destination : TEXT("ARRIVES"))+Count(SailingTime(Dock)-Clock);
			break;
		case EPhase::Arriving:
		case EPhase::Opening:
			Line = bHere ? TEXT("ARRIVING") : TEXT("OTHER PIER");
			break;
		}
		if (Line != Last[I])
		{
			Board->SetText(FText::FromString(Line));
			Board->SetTextRenderColor(bThreshold || Phase == EPhase::Closing ? FColor(255,175,65) : FColor(165,224,255));
			Last[I] = Line;
		}
	}
}

int32 FSpaceScenicFerry::Panel(const ASpaceCharacter& By) const
{
	using namespace CrescentBay;
	if (Phase != EPhase::Boarding || By.IsDown() || By.IsAboard() || By.IsRiding()
		|| By.IsCarrying() || By.IsInSmartObjectSlot()) { return INDEX_NONE; }
	auto Facing = [&](const FTransform& Frame, const FVector& Target, double Range)
	{
		const FVector Sight = Frame.TransformPositionNoScale(Target)-By.InteractionHeadCm();
		return Sight.SizeSquared() <= FMath::Square(Range) && FVector::DotProduct(By.InteractionAim(),Sight.GetSafeNormal())>.877;
	};
	const FVector Here = By.GetActorLocation();
	const FTransform Boat = CabinFrame();
	if (Inside(LocalM(Boat,Here)))
	{
		return Facing(Boat,Cm(0.,-2.786,2.37),435.) || Facing(Boat,Cm(7.07,0.,1.55),275.)
			|| Facing(Boat,Cm(-8.82,0.,1.61),275.) ? Cabin : INDEX_NONE;
	}
	for (int32 I = 0; I < 2; ++I)
	{
		const FTransform Frame = LandingFrame(I);
		const FVector Point = LocalM(Frame,Here);
		if (FMath::Abs(Point.X) > 4.3 || Point.Z < .0 || Point.Z > 3.1 || Point.Y < GateY || Point.Y > 7.61) { continue; }
		for (double Side : {-1.,1.})
		{
			if (Facing(Frame,Cm(Side*2.226,4.95,1.43),290.)) { return I; }
		}
	}
	return INDEX_NONE;
}

FString FSpaceScenicFerry::Prompt(const ASpaceCharacter& By) const
{
	const int32 Target = Panel(By);
	if (Target == INDEX_NONE) { return {}; }
	if (Target == CrescentBay::Cabin)
	{
		return FString::Printf(TEXT("%s  /  %.0f s"), Dock ? TEXT("Return to Crown Quay") : TEXT("Sail to East Market"), SailingTime(Dock));
	}
	if (Target != Dock) { return bCalled ? TEXT("Launch requested") : TEXT("Call the Tide Line"); }
	return DepartIn < 0. ? TEXT("Board the Tide Line") : TEXT("Hold the boarding gate");
}

bool FSpaceScenicFerry::Request(const ASpaceCharacter& By)
{
	const int32 Target = Panel(By);
	if (Target == INDEX_NONE) { return false; }
	if (Target == CrescentBay::Cabin) { DepartIn = .635; }
	else if (Target == Dock)
	{
		if (DepartIn >= 0.) { DepartIn = CrescentBay::ReturnWait; }
	}
	else
	{
		bCalled = true;
		DepartIn = 1.28;
	}
	Poll = 0.;
	UpdateDisplays();
	return true;
}

void FSpaceScenicFerry::Enter(EPhase Next)
{
	Phase = Next;
	Clock = 0.;
}

void FSpaceScenicFerry::Tick(ASpaceSite& Site, float DeltaSeconds)
{
	using namespace CrescentBay;
	UWorld* World = Site.GetWorld();
	if (!World || Site.IsHidden() || !Launch.IsValid() || DeltaSeconds <= 0.f) { return; }
	const double Dt = FMath::Min(.2, static_cast<double>(DeltaSeconds));
	const bool bIdle = Phase == EPhase::Boarding && DepartIn < 0.;
	if (bIdle && (Poll -= Dt)>0.) { return; }
	Poll = bIdle ? .13 : 0.;
	bool bRemote = false, bInside = false;
	bThreshold = false;
	TArray<ASpaceCharacter*,TInlineAllocator<2>> Passengers;
	const FTransform Boat = CabinFrame();
	const FTransform Other = LandingFrame(1-Dock);
	for (TActorIterator<ASpaceCharacter> It(World); It; ++It)
	{
		ASpaceCharacter* Walker = *It;
		if (!IsValid(Walker) || Walker->IsAboard() || Walker->IsRiding()) { continue; }
		const FVector At = Walker->GetActorLocation();
		const FVector Point = LocalM(Boat,At);
		if (Inside(Point))
		{
			Passengers.Add(Walker);
			bInside = true;
		}
		if (!UnderWay())
		{
			bThreshold |= Threshold(Point);
			const FVector P = LocalM(Other,At);
			bRemote |= P.Z > .0 && P.Z < 2.72 && FMath::Abs(P.X) < 1.82 && P.Y > GateY-.117 && P.Y < GateY+2.09;
		}
	}
	// No pedestrian circuit crosses the jetty. Still allow a passerby to
	// clear the boarding bridge before starting the gate motors.
	if (!UnderWay())
	{
		for (const AActor* Npc : Site.Folk())
		{
			if (!IsValid(Npc) || Npc->IsHidden()) { continue; }
			bThreshold |= Threshold(LocalM(Boat,Npc->GetActorLocation()));
		}
	}
	Clock += Dt;
	switch (Phase)
	{
	case EPhase::Boarding:
		if (bRemote && !bCalled) { bCalled = true; DepartIn = 1.36; }
		if (bInside && !bWasInside) { DepartIn = Dwell; }
		else if (!bInside && !bCalled) { DepartIn = -1.; }
		if (DepartIn >= 0.)
		{
			if (bThreshold) { DepartIn = FMath::Max(2.4,DepartIn); }
			else if ((DepartIn -= Dt) <= 0.) { Enter(EPhase::Closing); }
		}
		break;
	case EPhase::Closing:
	case EPhase::Locked:
		if (bThreshold || (!bInside && !bCalled))
		{
			DepartIn = Dwell;
			Enter(EPhase::Opening);
		}
		else if (Phase == EPhase::Closing)
		{
			Aperture = FMath::Max(0.,Aperture-Dt/GateSeconds);
			UpdateGates();
			if (Aperture <= 0.) { Enter(EPhase::Locked); }
		}
		else if (Clock >= .512)
		{
			UE_LOG(LogTemp,Display,TEXT("[tide-line] %d departing, %d aboard"),Dock,Passengers.Num());
			Enter(EPhase::Sailing);
		}
		break;
	case EPhase::Sailing:
		Sail(Site,MakeArrayView(Passengers));
		if (Clock >= SailingTime(Dock))
		{
			Dock = 1-Dock;
			bCalled = false;
			// A through passenger may stay aboard for the scenic return.
			// Step off at East Market and the launch waits there instead.
			DepartIn = Dock == 1 && bInside ? ReturnWait : -1.;
			Enter(EPhase::Arriving);
			UE_LOG(LogTemp,Display,TEXT("[tide-line] %d arrived, %d aboard"),Dock,Passengers.Num());
		}
		break;
	case EPhase::Arriving:
		if (Clock >= .68) { Enter(EPhase::Opening); }
		break;
	case EPhase::Opening:
		Aperture = FMath::Min(1.,Aperture+Dt/GateSeconds);
		UpdateGates();
		if (Aperture >= 1.)
		{
			if (bCalled) { DepartIn = 3.; }
			Enter(EPhase::Boarding);
		}
		break;
	}
	bWasInside = bInside;
	UpdateDisplays();
}
