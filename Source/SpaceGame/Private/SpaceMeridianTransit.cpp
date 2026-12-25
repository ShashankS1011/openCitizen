#include "SpaceMeridianTransit.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/CapsuleComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "PlanetActor.h"
#include "SpaceCharacter.h"
#include "SpaceMeshWatch.h"
#include "SpaceSite.h"
#include "SpaceScenicFerry.h"
#include "SpaceStreetcar.h"

namespace MeridianTransit
{
	using FValues = TArray<TSharedPtr<FJsonValue>>;

	static bool Triple(const FValues& Values, FVector& Out)
	{
		return Values.Num() == 3 && Values[0]->TryGetNumber(Out.X)
			&& Values[1]->TryGetNumber(Out.Y) && Values[2]->TryGetNumber(Out.Z)
			&& !Out.ContainsNaN();
	}

	static bool ReadPoint(const FJsonObject& Source, const TCHAR* Name, FVector& Out)
	{
		const FValues* Values = nullptr;
		return Source.TryGetArrayField(Name, Values) && Triple(*Values, Out);
	}

	// Find the first knot of the segment containing the query.
	static int32 Bracket(const TArray<double>& Knots, double Query)
	{
		int32 Lo = 0, Hi = Knots.Num() - 1;
		while (Hi - Lo > 1)
		{
			const int32 Mid = (Hi + Lo) / 2;
			if (Knots[Mid] <= Query) { Lo = Mid; }
			else { Hi = Mid; }
		}
		return Lo;
	}

	static UInstancedStaticMeshComponent* RollingStock(ASpaceSite& Site, UStaticMesh* Mesh)
	{
		auto* Cars = NewObject<UInstancedStaticMeshComponent>(&Site);
		Site.AddInstanceComponent(Cars);
		Cars->SetupAttachment(Site.GetRootComponent());
		Cars->SetMobility(EComponentMobility::Movable);
		Cars->SetStaticMesh(Mesh);
		Cars->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Cars->SetCanEverAffectNavigation(false);
		Cars->SetCullDistances(220000, 260000);
		Cars->RegisterComponent();
		return Cars;
	}

	static APlayerCameraManager* Camera(const ASpaceCharacter& By)
	{
		const APlayerController* PC = Cast<APlayerController>(By.GetController());
		if (PC) { return PC->PlayerCameraManager; }
		return nullptr;
	}

	static bool CanTravel(const ASpaceCharacter& By)
	{
		return !By.IsDown() && !By.IsCarrying() && !By.IsAboard() && !By.IsRiding();
	}
}

bool FSpaceMeridianTransit::FLine::ReadTrack(const FJsonObject& Source)
{
	const MeridianTransit::FValues *Track = nullptr, *Knot = nullptr;
	if (!Source.TryGetArrayField(TEXT("track"), Track)) { return false; }
	for (const auto& Point : *Track)
	{
		FVector P;
		if (!Point->TryGetArray(Knot) || !MeridianTransit::Triple(*Knot, P)) { return false; }
		P.Y *= -1.; // Modular site handedness, still in metres.
		const double S = TrackM.IsEmpty() ? 0. : DistanceM.Last() + FVector::Dist(P, TrackM.Last());
		if (!DistanceM.IsEmpty() && S <= DistanceM.Last()) { return false; }
		TrackM.Add(P);
		DistanceM.Add(S);
	}
	return TrackM.Num() >= 3 && DistanceM.Last() >= 60.;
}

bool FSpaceMeridianTransit::FLine::Read(const FJsonObject& Source)
{
	const MeridianTransit::FValues *Schedule = nullptr, *Knot = nullptr;
	double Count = 0.;
	if (!Source.TryGetBoolField(TEXT("closed"), bLoop) || !Source.TryGetNumberField(TEXT("pairs"), Count)
		|| Count < 1. || Count > 16. || !Source.TryGetArrayField(TEXT("motion"), Schedule)
		|| !ReadTrack(Source))
	{
		return false;
	}
	Pairs = static_cast<int32>(Count);
	for (const auto& SamplePoint : *Schedule)
	{
		FVector Key; // seconds, metres along the track, metres per second
		if (!SamplePoint->TryGetArray(Knot) || !MeridianTransit::Triple(*Knot, Key)
			|| Key.X < 0. || Key.Y < 0. || Key.Y > DistanceM.Last() + .05 || Key.Z < 0.
			|| (!Times.IsEmpty() && (Key.X <= Times.Last() || Key.Y < Motion.Last().Y)))
		{
			return false;
		}
		Motion.Add(Key);
		Times.Add(Key.X);
	}
	return Times.Num() >= 2 && Times[0] == 0. && Times.Last() >= 1.;
}

FVector FSpaceMeridianTransit::FLine::Sample(double S) const
{
	const double Length = DistanceM.Last();
	if (bLoop)
	{
		if (S < 0.) { S += Length; }
		if (S >= Length) { S -= Length; }
	}
	S = FMath::Clamp(S, 0., Length);
	const int32 I = MeridianTransit::Bracket(DistanceM, S);
	return FMath::Lerp(TrackM[I], TrackM[I+1], (S - DistanceM[I]) / (DistanceM[I+1] - DistanceM[I]));
}

double FSpaceMeridianTransit::FLine::Progress(double Phase) const
{
	const int32 I = MeridianTransit::Bracket(Times, Phase);
	const FVector& A = Motion[I];
	const FVector& B = Motion[I+1];
	const double Dt = Phase - A.X;
	const double Acceleration = (B.Z - A.Z) / (B.X - A.X);
	return FMath::Clamp(A.Y + (A.Z + .5 * Acceleration * Dt) * Dt, A.Y, B.Y);
}

FTransform FSpaceMeridianTransit::FLine::Car(double S, double Lane, bool bReverse) const
{
	// Each car is a rigid chord between its own two bogies. Sampling across
	// both axles prevents a heading snap at a station or ground tile edge.
	const FVector Tail = Sample(S - 5.);
	const FVector Head = Sample(S + 5.);
	const FVector Direction = Head - Tail;
	const FVector Right = FVector(-Direction.Y, Direction.X, 0.).GetSafeNormal();
	const FVector Centre = (Tail + Head) * .5 + Right * Lane + FVector(0., 0., .12);
	return FTransform((bReverse ? -Direction : Direction).Rotation(), Centre * 100.);
}

bool FSpaceMeridianTransit::FSailing::Read(const FJsonObject& Source)
{
	double Number = 0.;
	Course.bLoop = true;
	if (!Source.TryGetNumberField(TEXT("count"), Number) || Number < 1. || Number > 16.
		|| !Source.TryGetNumberField(TEXT("phase"), Phase) || Phase < 0. || Phase >= 1.
		|| !Source.TryGetNumberField(TEXT("speed"), Speed) || Speed < .2 || Speed > 90.
		|| !Source.TryGetBoolField(TEXT("fly"), bAir) || !Course.ReadTrack(Source)
		|| !Course.TrackM[0].Equals(Course.TrackM.Last(), .01))
	{
		return false;
	}
	Count = static_cast<int32>(Number);
	return true;
}

FTransform FSpaceMeridianTransit::FSailing::Vehicle(int32 Index, double Clock) const
{
	const double Length = Course.DistanceM.Last();
	const double Offset = (Phase + static_cast<double>(Index) / Count) * Length;
	const double S = FMath::Fmod(Clock * Speed + Offset, Length);
	const double Arm = bAir ? 5. : 9.;
	FVector Centre = Course.Sample(S);
	const FVector Bow = Course.Sample(S + Arm);
	const FVector Stern = Course.Sample(S - Arm);
	FRotator Facing = (Bow - Stern).Rotation();
	// Estimate lateral acceleration at the centre of the turn. Sample
	// either side of the hull for a smooth bank across individual knots.
	const double Curvature = FVector::CrossProduct((Centre - Stern).GetSafeNormal(),
		(Bow - Centre).GetSafeNormal()).Z / Arm;
	const double Bank = FMath::RadiansToDegrees(FMath::Atan(Curvature * Speed * Speed / 9.81));
	if (bAir)
	{
		Facing.Roll = FMath::Clamp(Bank, -31., 31.);
	}
	else
	{
		// Tide and planetary curvature are in the track heights. A small
		// independent heave prevents vessels from bobbing in formation.
		const double Swell = 1.28 * Clock + .048 * Centre.X - .061 * Centre.Y;
		Centre.Z += .105 * FMath::Sin(Swell) + .052 * FMath::Cos(1.9 * Swell);
		Facing.Pitch += .71 * FMath::Cos(Swell);
		Facing.Roll = FMath::Clamp(-.23 * Bank, -4., 4.) + .76 * FMath::Sin(.63 * Swell);
	}
	return FTransform(Facing, Centre * 100.);
}

void FSpaceMeridianTransit::FFleet::Animate(double Clock) const
{
	UInstancedStaticMeshComponent* Group = Vehicles.Get();
	if (!Group) { return; }
	// One component and one render-state update per hull type.
	const int32 Total = Group->GetInstanceCount();
	int32 Index = 0;
	for (const FSailing& Sailing : Sailings)
	{
		for (int32 I = 0; I < Sailing.Count; ++I, ++Index)
		{
			const FTransform Next = Sailing.Vehicle(I, Clock);
			if (Total == 0) { Group->AddInstance(Next, false); }
			else { Group->UpdateInstanceTransform(Index, Next, false, Index + 1 == Total, false); }
		}
	}
}

void FSpaceMeridianTransit::Animate()
{
	for (const FFleet& Fleet : Fleets) { Fleet.Animate(Elapsed); }
	auto* Cab = Cabs.Get();
	auto* Coach = Coaches.Get();
	if (!Cab || !Coach) { return; }
	const bool bFirst = Cab->GetInstanceCount() == 0;
	int32 Index = 0;
	for (const FLine& Line : Lines)
	{
		const double Duration = Line.Times.Last();
		const double Period = Line.bLoop ? Duration : 2. * Duration;
		for (int32 Pair = 0; Pair < Line.Pairs; ++Pair)
		{
			for (int32 Side = 0; Side < 2; ++Side)
			{
				const double Offset = Line.bLoop ? (Pair + Side * .5) / Line.Pairs : Side * .5;
				const double Time = FMath::Fmod(Elapsed + Offset * Period, Period);
				const double Phase = Line.bLoop ? (Side ? Duration - Time : Time)
					: (Time <= Duration ? Time : Period - Time);
				const double S = Line.Progress(Phase);
				const double Lane = Side ? -2.79 : 2.79;
				const FTransform Left = Line.Car(S - 14.72, Lane, true);
				const FTransform Centre = Line.Car(S, Lane, false);
				const FTransform Right = Line.Car(S + 14.72, Lane, false);
				if (bFirst)
				{
					Cab->AddInstance(Left, false);
					Cab->AddInstance(Right, false);
					Coach->AddInstance(Centre, false);
				}
				else
				{
					const bool bLast = Index + 1 == Coach->GetInstanceCount();
					Cab->UpdateInstanceTransform(2 * Index, Left, false, false, false);
					Cab->UpdateInstanceTransform(2 * Index + 1, Right, false, bLast, false);
					Coach->UpdateInstanceTransform(Index, Centre, false, bLast, false);
				}
				++Index;
			}
		}
	}
}

TSharedPtr<FSpaceMeridianTransit> FSpaceMeridianTransit::Build(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Report)
{
	const TSharedPtr<FJsonObject>* Service = nullptr;
	if (!Report->TryGetObjectField(TEXT("high_line"), Service)) { return nullptr; }

	auto State = MakeShared<FSpaceMeridianTransit>();
	const MeridianTransit::FValues* Entries = nullptr;
	FString CabPath, CoachPath;
	if ((*Service)->TryGetArrayField(TEXT("lines"), Entries)
		&& (*Service)->TryGetStringField(TEXT("cab"), CabPath)
		&& (*Service)->TryGetStringField(TEXT("coach"), CoachPath))
	{
		for (const auto& Entry : *Entries)
		{
			const TSharedPtr<FJsonObject> Source = Entry->AsObject();
			FLine Line;
			if (Source && Line.Read(*Source)) { State->Lines.Add(MoveTemp(Line)); }
		}
		auto* CabMesh = LoadObject<UStaticMesh>(nullptr, *CabPath);
		auto* CoachMesh = LoadObject<UStaticMesh>(nullptr, *CoachPath);
		if (!State->Lines.IsEmpty() && CabMesh && CoachMesh)
		{
			State->Cabs = MeridianTransit::RollingStock(Site, CabMesh);
			State->Coaches = MeridianTransit::RollingStock(Site, CoachMesh);
		}
	}
	int32 VesselCount = 0;
	if ((*Service)->TryGetArrayField(TEXT("harbour_traffic"), Entries))
	{
		TMap<FString, int32> Groups;
		for (const auto& Entry : *Entries)
		{
			const TSharedPtr<FJsonObject> Source = Entry->AsObject();
			FString Path;
			FSailing Sailing;
			if (!Source || !Source->TryGetStringField(TEXT("mesh"), Path) || !Sailing.Read(*Source))
			{
				continue;
			}
			int32* GroupIndex = Groups.Find(Path);
			if (!GroupIndex)
			{
				UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *Path);
				if (!Mesh) { continue; }
				const int32 NewIndex = State->Fleets.AddDefaulted();
				State->Fleets[NewIndex].Vehicles = MeridianTransit::RollingStock(Site, Mesh);
				GroupIndex = &Groups.Add(Path, NewIndex);
			}
			VesselCount += Sailing.Count;
			State->Fleets[*GroupIndex].Sailings.Add(MoveTemp(Sailing));
		}
	}
	State->TideLine = FSpaceScenicFerry::Build(Site, *Service);
	State->QuayLoop = FSpaceStreetcar::Build(Site, *Service);
	State->Animate();
	for (const TCHAR* Kind : {TEXT("transfers"), TEXT("ferry_transfers")})
	{
		if (!(*Service)->TryGetArrayField(Kind, Entries)) { continue; }
		for (const auto& Entry : *Entries)
		{
			const TSharedPtr<FJsonObject> Source = Entry->AsObject();
			FGate Gate;
			if (Source && MeridianTransit::ReadPoint(*Source, TEXT("reader"), Gate.ReaderM)
				&& MeridianTransit::ReadPoint(*Source, TEXT("arrival"), Gate.DestinationM)
				&& MeridianTransit::ReadPoint(*Source, TEXT("heading"), Gate.Heading)
				&& Source->TryGetStringField(TEXT("label"), Gate.Label) && !Gate.Heading.IsNearlyZero())
			{
				if (Source->HasField(TEXT("reader_normal")) &&
					(!MeridianTransit::ReadPoint(*Source,TEXT("reader_normal"),Gate.ReaderNormal) || !Gate.ReaderNormal.Normalize()))
				{
					continue;
				}
				State->Gates.Add(MoveTemp(Gate));
			}
		}
	}
	const int32 TrainCount = State->Coaches.IsValid() ? State->Coaches->GetInstanceCount() : 0;
	UE_LOG(LogTemp, Display, TEXT("[meridian] %d lines, %d moving trains, %d ticket gates, %d harbour vehicles"),
		State->Lines.Num(), TrainCount, State->Gates.Num(), VesselCount);
	return State;
}

bool FSpaceMeridianTransit::HasTransfer(const FVector& ReaderM, const FVector& DestinationM) const
{
	return Gates.ContainsByPredicate([&](const FGate& Gate) {
		return Gate.ReaderM.Equals(ReaderM,.005) && Gate.DestinationM.Equals(DestinationM,.005);
	});
}

bool ASpaceSite::HasMeridianTransfer(const FVector& ReaderM, const FVector& DestinationM) const
{
	return NextTransit && NextTransit->HasTransfer(ReaderM,DestinationM);
}

const FSpaceScenicFerry* ASpaceSite::ScenicFerry() const
{
	return NextTransit ? NextTransit->ScenicFerry() : nullptr;
}

const FSpaceStreetcar* ASpaceSite::Streetcars() const
{
	return NextTransit ? NextTransit->Streetcars() : nullptr;
}

void FSpaceMeridianTransit::Shutdown()
{
	CancelJourney();
	if (QuayLoop)
	{
		QuayLoop->Shutdown();
		QuayLoop.Reset();
	}
	if (TideLine)
	{
		TideLine->Shutdown();
		TideLine.Reset();
	}
	if (Cabs.IsValid()) { Cabs->DestroyComponent(); }
	if (Coaches.IsValid()) { Coaches->DestroyComponent(); }
	for (FFleet& Fleet : Fleets)
	{
		if (Fleet.Vehicles.IsValid()) { Fleet.Vehicles->DestroyComponent(); }
	}
	Fleets.Empty();
}

bool FSpaceMeridianTransit::UsesTicketKioskAt(const FVector& BaseM) const
{
	// A freestanding ticket machine is 1.58 x 1.05 m. The reader sits
	// 29-32 cm forward of its centre at a height of 1.38 m. The gate
	// handler owns this machine, so ambient use cannot squat at its keys.
	const FVector Panel = BaseM + FVector(0., 0., 1.38);
	return Gates.ContainsByPredicate([&Panel](const FGate& Gate)
	{
		return FVector::DistSquared(Panel, Gate.ReaderM) <= FMath::Square(.55);
	});
}

int32 FSpaceMeridianTransit::FindGate(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	if (Pending != INDEX_NONE || !MeridianTransit::CanTravel(By)) { return INDEX_NONE; }
	const APlayerCameraManager* Camera = MeridianTransit::Camera(By);
	const FVector Eye = Camera ? Camera->GetCameraLocation() : By.GetActorLocation();
	const FVector Look = Camera ? Camera->GetCameraRotation().Vector() : By.GetActorForwardVector();
	double Best = .78;
	int32 Found = INDEX_NONE;
	for (int32 I = 0; I < Gates.Num(); ++I)
	{
		const FVector Reader = Site.ToWorld(Gates[I].ReaderM);
		if (FVector::DistSquared(By.GetActorLocation(), Reader) > FMath::Square(270.)) { continue; }
		// Original two-sided plinths also serve people on the reverse
		// platform. The recessed Arcade screen only works from in front.
		const auto& Face=Gates[I].ReaderNormal;
		if (!Face.IsZero())
		{
			const auto Normal=Site.ToWorldDirection(Face);
			if ((Eye-Reader).Dot(Normal)<10. || (By.GetActorLocation()-Reader).Dot(Normal)<8.) { continue; }
			FCollisionQueryParams Query(SCENE_QUERY_STAT(PierReader),true,&By);
			const auto End=Reader+(Eye-Reader).GetSafeNormal()*7.;
			if (Site.GetWorld()->LineTraceTestByChannel(Eye,End,ECC_Visibility,Query)) { continue; }
		}
		const double Dot = FVector::DotProduct(Look, (Reader - Eye).GetSafeNormal());
		if (Dot > Best)
		{
			Best = Dot;
			Found = I;
		}
	}
	return Found;
}

FString FSpaceMeridianTransit::Prompt(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	if (Pending != INDEX_NONE && Passenger.Get() == &By) { return Gates[Pending].Label; }
	if (QuayLoop)
	{
		const FString Message = QuayLoop->Prompt(By);
		if (!Message.IsEmpty()) { return Message; }
	}
	if (TideLine)
	{
		const FString Message = TideLine->Prompt(By);
		if (!Message.IsEmpty()) { return Message; }
	}
	const int32 Index = FindGate(Site, By);
	return Index == INDEX_NONE ? FString() : Gates[Index].Label;
}

bool FSpaceMeridianTransit::Depart(const ASpaceSite& Site, ASpaceCharacter& By)
{
	if (QuayLoop && Pending == INDEX_NONE && QuayLoop->TakeSeat(By)) { return true; }
	if (TideLine && Pending == INDEX_NONE && TideLine->Request(By)) { return true; }
	const int32 Index = FindGate(Site, By);
	if (Index == INDEX_NONE) { return Pending != INDEX_NONE; }
	Pending = Index;
	Passenger = &By;
	DepartIn = .32;
	if (auto* Camera = MeridianTransit::Camera(By))
	{
		Camera->StartCameraFade(0.f, 1.f, .28f, FLinearColor::Black, false, true);
	}
	return true;
}

void FSpaceMeridianTransit::CancelJourney()
{
	if (Passenger.IsValid())
	{
		if (auto* Camera = MeridianTransit::Camera(*Passenger.Get()))
		{
			Camera->StartCameraFade(1.f, 0.f, .48f, FLinearColor::Black);
		}
	}
	Pending = INDEX_NONE;
	Passenger.Reset();
}

bool FSpaceMeridianTransit::Arrive(ASpaceSite& Site, APlanetActor& Planet, ASpaceCharacter& By, const FGate& Gate)
{
	UWorld* World = Site.GetWorld();
	const FVector Target = Site.ToWorld(Gate.DestinationM);
	const FVector Facing = Site.ToWorldDirection(Gate.Heading);
	const FVector Up = Planet.UpAt(Target);
	const FVector Right = FVector::CrossProduct(Up, Facing).GetSafeNormal();
	const FQuat Upright = FQuat::FindBetweenNormals(FVector::UpVector, Up);
	const UCapsuleComponent* Capsule = By.GetCapsuleComponent();
	const float Height = Capsule->GetScaledCapsuleHalfHeight();
	const FCollisionShape Shape = FCollisionShape::MakeCapsule(Capsule->GetScaledCapsuleRadius(), Height);
	FCollisionQueryParams Query(FName(TEXT("MeridianTravel")), true, &By);
	Site.UpdateCityInteriorStreaming(Target);
	// Check the actual cooked walkable floor, including late streamed
	// occupants. Never place a passenger inside a waiting commuter.
	for (double Offset : {0., 78., -78., 125., -125.})
	{
		const FVector Candidate = Target + Right * Offset;
		FHitResult Floor;
		if (!World->LineTraceSingleByChannel(Floor, Candidate + Up * 38., Candidate - Up * 48., ECC_Visibility, Query)
			|| FVector::DotProduct(Up, Floor.ImpactNormal) < .78)
		{
			continue;
		}
		const FVector Feet = Floor.ImpactPoint;
		if (!World->OverlapBlockingTestByChannel(Feet + Up * (Height + 5.), Upright, ECC_Pawn, Shape, Query))
		{
			By.PlaceOnFloor(&Planet, Feet, Facing);
			UE_LOG(LogTemp, Display, TEXT("[meridian] arrived %s"), *Gate.Label);
			return true;
		}
	}
	Site.UpdateCityInteriorStreaming(By.GetActorLocation());
	UE_LOG(LogTemp, Warning, TEXT("[meridian] platform occupied, stayed at gate %s"), *Gate.Label);
	return false;
}

// -GateTrial=<seconds>: after that time a test's traveller goes once through the gate that leads farthest away.
void FSpaceMeridianTransit::TryGate(const ASpaceSite& Site, const APlanetActor* Planet, float DeltaSeconds)
{
	static float Left = [] { float Asked = 0.f; FParse::Value(FCommandLine::Get(), TEXT("GateTrial="), Asked); return Asked; }();
	if (Left <= 0.f || !Planet || Gates.IsEmpty() || Pending != INDEX_NONE) { return; }
	const APlayerController* Player = Site.GetWorld()->GetFirstPlayerController();
	auto* Walker = Player ? Cast<ASpaceCharacter>(Player->GetPawn()) : nullptr;
	if (!Walker || (Left -= DeltaSeconds) > 0.f) { return; }
	const FVector Here = Walker->GetActorLocation();
	for (int32 I = 0; I < Gates.Num(); ++I)
	{
		if (Pending == INDEX_NONE || FVector::DistSquared(Here, Site.ToWorld(Gates[I].DestinationM)) > FVector::DistSquared(Here, Site.ToWorld(Gates[Pending].DestinationM))) { Pending = I; }
	}
	Passenger = Walker;
	DepartIn = .32;
	UE_LOG(LogTemp, Display, TEXT("[meridian] trial of a gate, %.0f m: %s"), FVector::Dist(Here, Site.ToWorld(Gates[Pending].DestinationM)) / 100., *Gates[Pending].Label);
}

void FSpaceMeridianTransit::Tick(ASpaceSite& Site, APlanetActor* Planet, float DeltaSeconds)
{
	if (QuayLoop) { QuayLoop->Tick(Site, DeltaSeconds); }
	if (TideLine) { TideLine->Tick(Site, DeltaSeconds); }
	Elapsed += DeltaSeconds;
	Animate();
	TryGate(Site, Planet, DeltaSeconds);
	if (Pending != INDEX_NONE && (DepartIn -= DeltaSeconds) <= 0.)
	{
		const bool bMoved = Planet && Passenger.IsValid() && MeridianTransit::CanTravel(*Passenger.Get())
			&& Arrive(Site, *Planet, *Passenger.Get(), Gates[Pending]);
		CancelJourney();
		if (bMoved) { SpaceMeshWatch::HoldArrival(*Site.GetWorld()); }
	}
}
