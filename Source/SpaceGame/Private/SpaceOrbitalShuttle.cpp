#include "SpaceOrbitalShuttle.h"

#include "Components/PointLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceCharacter.h"
#include "SpaceFreightExchange.h"
#include "SpaceSite.h"

namespace OrbitalShuttle
{
	constexpr int32 CarPanel = 2;
	constexpr double Speed = 25.;  // m/s
	constexpr double Ramp = 9.;    // smooth acceleration and braking
	constexpr double GateTime = .91;
	constexpr double LockTime = .43;
	constexpr double SettleTime = .48;
	constexpr double WaitTime = 4.;

	static FVector Local(const ASpaceSite& Site, const FVector& At)
	{
		const FVector P = Site.GetActorTransform().InverseTransformPositionNoScale(At);
		return FVector(P.X, -P.Y, P.Z) * .01;
	}

	static FVector Cm(double X, double Y, double Z)
	{
		return ASpaceSite::SiteLocalCm(FVector(X, Y, Z), true);
	}

	static bool Kit(const TSharedPtr<FJsonObject>& Report, const TCHAR* Field)
	{
		const TArray<TSharedPtr<FJsonValue>>* Paths = nullptr;
		if (!Report->TryGetArrayField(Field, Paths) || Paths->IsEmpty()) { return false; }
		for (const auto& Value : *Paths)
		{
			FString Path;
			if (!Value->TryGetString(Path) || !Path.StartsWith(TEXT("/Game/Art/Modular/"))) { return false; }
			int32 Dot = 0;
			if (Path.FindChar(TEXT('.'), Dot)) { Path.LeftInline(Dot); }
			if (!FPackageName::DoesPackageExist(Path))
			{
				UE_LOG(LogTemp, Warning, TEXT("[OrbitDecks] Missing %s, using original station"), *Path);
				return false;
			}
		}
		return true;
	}

	static UStaticMesh* Resolve(const TSharedPtr<FJsonObject>& Object, const TCHAR* Key)
	{
		FString Path;
		if (!Object->TryGetStringField(Key, Path)
			|| !Path.StartsWith(TEXT("/Game/Art/Modular/OrbitalDecks/SM_od01_"))) { return nullptr; }
		return LoadObject<UStaticMesh>(nullptr, *Path);
	}
}

bool FSpaceOrbitalShuttle::Available(const FString& SiteName)
{
	if (FParse::Param(FCommandLine::Get(), TEXT("LegacyOrbitalDecks"))) { return false; }
	const FString Path = FPaths::ProjectContentDir() / TEXT("Places") / (SiteName + TEXT(".json"));
	FString Text, Schema;
	TSharedPtr<FJsonObject> Report;
	const TSharedPtr<FJsonObject>* Service = nullptr;
	FSpaceOrbitalShuttle Check;
	return FFileHelper::LoadFileToString(Text, *Path)
		&& FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Report) && Report
		&& Report->TryGetStringField(TEXT("orbital_schema_version"), Schema)
		&& Schema == TEXT("orbital_decks_v1")
		&& Report->TryGetObjectField(TEXT("rim_shuttle"), Service) && Check.Read(*Service)
		&& OrbitalShuttle::Kit(Report, TEXT("orbital_kit")) && OrbitalShuttle::Kit(Report, TEXT("blocks"));
}

bool FSpaceOrbitalShuttle::IsDisplayOnly(const FString& Path)
{
	return Path.Contains(TEXT("/OrbitalDecks/")) &&
		(Path.EndsWith(TEXT("_glass")) || Path.EndsWith(TEXT("od01_sign")) || Path.EndsWith(TEXT("od01_tender"))
		|| Path.EndsWith(TEXT("od01_direction")) || Path.EndsWith(TEXT("od01_refinery")));
}

bool FSpaceOrbitalShuttle::Read(const TSharedPtr<FJsonObject>& Source)
{
	const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
	return Source && Source->TryGetArrayField(TEXT("stops_x_m"), Values)
		&& Values->Num() == 2 && (*Values)[0]->TryGetNumber(Stops[0]) && (*Values)[1]->TryGetNumber(Stops[1])
		&& Stops[1] - Stops[0] > 300. && Stops[0] > -700. && Stops[1] < 700.
		&& Source->TryGetNumberField(TEXT("guide_y_m"), TrackY)
		&& Source->TryGetNumberField(TEXT("gate_y_m"), GateY)
		&& Source->TryGetNumberField(TEXT("door_y_m"), DoorY)
		&& Source->TryGetNumberField(TEXT("leaf_x_m"), LeafX)
		&& Source->TryGetNumberField(TEXT("travel_m"), TravelM)
		&& Source->TryGetNumberField(TEXT("deck_z_m"), DeckZ)
		&& Source->TryGetNumberField(TEXT("car_floor_m"), FloorZ)
		&& TravelM > 1.3 && LeafX > .62 && FloorZ < .24 && FloorZ > .1
		&& TrackY + DoorY - GateY > .5 && TrackY + DoorY - GateY < .7;
}

TSharedPtr<FSpaceOrbitalShuttle> FSpaceOrbitalShuttle::Build(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Report)
{
	const TSharedPtr<FJsonObject>* Service = nullptr;
	if (!Report->TryGetObjectField(TEXT("rim_shuttle"), Service)) { return {}; }
	auto Shuttle = MakeShared<FSpaceOrbitalShuttle>();
	if (!Shuttle->Read(*Service) || !Shuttle->Assemble(Site, *Service))
	{
		UE_LOG(LogTemp, Error, TEXT("[OrbitDecks] Could not assemble the passenger shuttle"));
		Shuttle->Shutdown();
		return {};
	}
	const TSharedPtr<FJsonObject>* Dispatch = nullptr;
	if (Report->TryGetObjectField(TEXT("dispatch"), Dispatch))
	{
		Shuttle->Exchange = FSpaceFreightExchange::Build(Site, *Dispatch, Shuttle->DeckZ);
	}
	UE_LOG(LogTemp, Display, TEXT("[OrbitDecks] physical shuttle %.0f m, %.1f s between platforms"),
		Shuttle->Stops[1]-Shuttle->Stops[0], Shuttle->JourneyTime());
	return Shuttle;
}

bool FSpaceOrbitalShuttle::Assemble(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Source)
{
	using namespace OrbitalShuttle;
	UStaticMesh* Body = Resolve(Source, TEXT("car"));
	UStaticMesh* Glass = Resolve(Source, TEXT("glass"));
	UStaticMesh* Leaf = Resolve(Source, TEXT("leaf"));
	UStaticMesh* Pane = Resolve(Source, TEXT("leaf_glass"));
	if (!Body || !Glass || !Leaf || !Pane) { return false; }

	auto Attach = [&](USceneComponent* Part, USceneComponent* Parent, FVector AtCm, double Yaw = 0.)
	{
		Part->SetupAttachment(Parent);
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetRelativeLocationAndRotation(AtCm, FRotator(0., Yaw, 0.));
		Site.AddInstanceComponent(Part);
		Components.Add(Part);
	};
	auto Mesh = [&](UStaticMesh* Model, USceneComponent* Parent, FVector AtCm, double Yaw, bool bGlass)
	{
		auto* Part = NewObject<UStaticMeshComponent>(&Site);
		Attach(Part, Parent, AtCm, Yaw);
		Part->SetStaticMesh(Model);
		Part->SetCanEverAffectNavigation(false);
		Part->SetCollisionProfileName(bGlass ? TEXT("NoCollision") : TEXT("BlockAllDynamic"));
		Part->SetGenerateOverlapEvents(false);
		Part->SetCastShadow(!bGlass);
		if (bGlass) { Part->bAffectDistanceFieldLighting = false; }
		Part->RegisterComponent();
		return Part;
	};
	X = Stops[Dock];
	USceneComponent* Root = Site.GetRootComponent();
	UStaticMeshComponent* Cab = Mesh(Body, Root, Cm(X, TrackY, DeckZ), 0., false);
	Car = Cab;
	Mesh(Glass, Cab, FVector::ZeroVector, 0., true);

	for (int32 End = 0; End <= CarPanel; ++End)
	{
		const bool bCab = End == CarPanel;
		USceneComponent* Parent = bCab ? Cab : Root;
		const double DoorX = bCab ? 0. : Stops[End];
		const double Y = bCab ? DoorY : GateY;
		const double Z = bCab ? 0. : DeckZ;
		for (int32 Side = 0; Side < 2; ++Side)
		{
			const double Sign = Side ? 1. : -1.;
			const double Offset = LeafX + ((bCab || End == Dock) ? TravelM : 0.);
			UStaticMeshComponent* Panel = Mesh(Leaf, Parent, Cm(DoorX + Sign * Offset, Y, Z), Side ? 180. : 0., false);
			Doors[End][Side] = Panel;
			Mesh(Pane, Panel, FVector::ZeroVector, 0., true);
		}
		auto* Board = NewObject<UTextRenderComponent>(&Site);
		const FVector Anchor = bCab ? Cm(0., -1.752, 2.824) : Cm(DoorX, Y-.476, Z+3.332);
		Attach(Board, Parent, Anchor, bCab ? -90. : 90.);
		Board->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Board->SetHorizontalAlignment(EHTA_Center);
		Board->SetVerticalAlignment(EVRTA_TextCenter);
		Board->SetWorldSize(bCab ? 17.f : 18.5f);
		Board->SetCastShadow(false);
		Board->SetTextRenderColor(FColor(177, 233, 255));
		Board->SetCullDistance(5100.f);
		Board->RegisterComponent();
		Signs[End] = Board;
	}
	for (double Along : {-2.21, 2.21})
	{
		auto* Light = NewObject<UPointLightComponent>(&Site);
		Attach(Light, Cab, Cm(Along, 0., 2.624));
		Light->SetIntensityUnits(ELightUnits::Lumens);
		Light->SetIntensity(2780.f);
		Light->SetLightColor(FLinearColor(1.f, .873f, .694f));
		Light->SetAttenuationRadius(415.f);
		Light->SetSourceRadius(57.f);
		Light->SetCastShadows(false);
		Light->MaxDrawDistance = 9800.f;
		Light->MaxDistanceFadeRange = 1800.f;
		Light->RegisterComponent();
	}
	Readouts();
	return true;
}

void FSpaceOrbitalShuttle::LeaveStation()
{
	if (Exchange) { Exchange->Leave(); }
}

void FSpaceOrbitalShuttle::Shutdown()
{
	if (Exchange) { Exchange->Shutdown(); Exchange.Reset(); }
	for (int32 I = Components.Num()-1; I >= 0; --I)
	{
		if (USceneComponent* Component = Components[I].Get()) { Component->DestroyComponent(); }
	}
	Components.Reset();
}

bool FSpaceOrbitalShuttle::OpenAt(int32 Platform) const
{
	return Dock == Platform && Phase == EPhase::Open;
}

bool FSpaceOrbitalShuttle::Travelling() const
{
	return Phase == EPhase::Moving;
}

FVector FSpaceOrbitalShuttle::CabinFloor() const
{
	return FVector(X, TrackY, DeckZ+FloorZ);
}

void FSpaceOrbitalShuttle::PlaceDoors()
{
	for (int32 End : {Dock, OrbitalShuttle::CarPanel})
	{
		for (int32 Side = 0; Side < 2; ++Side)
		{
			if (UStaticMeshComponent* Panel = Doors[End][Side].Get())
			{
				const double Centre = End == Dock ? Stops[Dock] : 0.;
				const double Lateral = (Side ? 1. : -1.) * (LeafX + TravelM * DoorFraction);
				Panel->SetRelativeLocation(OrbitalShuttle::Cm(Centre + Lateral,
					End == Dock ? GateY : DoorY, End == Dock ? DeckZ : 0.));
			}
		}
	}
}

double FSpaceOrbitalShuttle::JourneyTime() const
{
	return (Stops[1] - Stops[0]) / OrbitalShuttle::Speed + OrbitalShuttle::Ramp;
}

double FSpaceOrbitalShuttle::Distance(double Seconds) const
{
	// Integral of smoothstep speed. Acceleration goes to zero at either
	// end of the cruise and the train stops at the exact platform centre.
	const double Ramp = OrbitalShuttle::Ramp;
	const double Speed = OrbitalShuttle::Speed;
	const auto Ease = [Ramp, Speed](double T)
	{
		const double U = FMath::Clamp(T/Ramp, 0., 1.);
		return Speed * Ramp * U * U * U * (1.-.5*U);
	};
	if (Seconds <= Ramp) { return Ease(Seconds); }
	if (Seconds >= JourneyTime()-Ramp) { return Stops[1] - Stops[0] - Ease(JourneyTime()-Seconds); }
	return Speed * (Seconds - .5*Ramp);
}

void FSpaceOrbitalShuttle::Travel(const ASpaceSite& Site, const TArray<AActor*>& Passengers, double Seconds)
{
	UStaticMeshComponent* Cab = Car.Get();
	if (!Cab) { return; }
	const double Old = X;
	X = Stops[Dock] + (Dock ? -1. : 1.) * Distance(Seconds);
	Cab->SetRelativeLocation(OrbitalShuttle::Cm(X, TrackY, DeckZ), false, nullptr, ETeleportType::TeleportPhysics);
	const FVector Delta = Site.GetActorForwardVector() * ((X - Old) * 100.);
	for (AActor* Rider : Passengers)
	{
		// Retain each passenger's own movement and camera input. As on a
		// moving lift, synchronise based movement so it cannot add Delta again.
		Rider->SetActorLocation(Rider->GetActorLocation() + Delta, false, nullptr, ETeleportType::TeleportPhysics);
		if (ASpaceCharacter* Walker = Cast<ASpaceCharacter>(Rider))
		{
			if (Walker->GetMovementBaseObject() == Cab)
			{
				if (UCharacterMovementComponent* Movement = Walker->GetCharacterMovement())
				{
					Movement->SaveBaseLocation();
				}
			}
		}
	}
}

bool FSpaceOrbitalShuttle::Inside(const FVector& P) const
{
	return FMath::Abs(P.X-X) < 4.518 && FMath::Abs(P.Y-TrackY) < 2.107
		&& P.Z > DeckZ+.135 && P.Z < DeckZ+3.151;
}

bool FSpaceOrbitalShuttle::AtDoor(const FVector& P) const
{
	return FMath::Abs(P.X-X) < 1.876 && P.Y > GateY-.651 && P.Y < TrackY+DoorY+.655
		&& P.Z > DeckZ-.086 && P.Z < DeckZ+3.253;
}


int32 FSpaceOrbitalShuttle::AimedPanel(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	if (Phase != EPhase::Open || By.IsRiding() || By.IsAboard() || By.IsDown()) { return INDEX_NONE; }
	const FVector P = OrbitalShuttle::Local(Site, By.GetActorLocation());
	if (P.Z < DeckZ || P.Z > DeckZ+3.2) { return INDEX_NONE; }
	const FVector Eye = By.InteractionHeadCm();
	const FVector Aim = By.InteractionAim();
	const auto Facing = [&](const FVector& Target, double Limit)
	{
		const FVector Delta = Site.ToWorld(Target)-Eye;
		return Delta.SizeSquared() < FMath::Square(Limit)
			&& FVector::DotProduct(Aim, Delta.GetSafeNormal()) > .861;
	};
	if (Inside(P))
	{
		return Facing(FVector(X, TrackY-1.752, DeckZ+2.824), 365.) ? OrbitalShuttle::CarPanel : INDEX_NONE;
	}
	if (P.Y > GateY || P.Y < GateY-3.45) { return INDEX_NONE; }
	for (int32 Platform = 0; Platform < 2; ++Platform)
	{
		if (FMath::Abs(P.X-Stops[Platform]) > 3.5) { continue; }
		for (double Side : {-1., 1.})
		{
			if (Facing(FVector(Stops[Platform]+Side*1.466, GateY-.416, DeckZ+1.443), 305.))
			{
				return Platform;
			}
		}
	}
	return INDEX_NONE;
}

FString FSpaceOrbitalShuttle::Prompt(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	const int32 Panel = AimedPanel(Site, By);
	if (Panel == INDEX_NONE) { return Exchange ? Exchange->Prompt(Site, By) : FString(); }
	if (Panel == OrbitalShuttle::CarPanel)
	{
		return Dock ? TEXT("Depart for the Galleria") : TEXT("Depart for Berth 02");
	}
	if (Panel == Dock) { return DepartIn >= 0. ? TEXT("Hold shuttle doors") : TEXT("Board the rim shuttle"); }
	return bCalled ? TEXT("Shuttle requested") : TEXT("Call rim shuttle");
}

bool FSpaceOrbitalShuttle::Request(const ASpaceSite& Site, const ASpaceCharacter& By)
{
	const int32 Panel = AimedPanel(Site, By);
	if (Panel == INDEX_NONE) { return Exchange && Exchange->Request(Site, By); }
	if (Panel == OrbitalShuttle::CarPanel) { DepartIn = .43; }
	else if (Panel == Dock)
	{
		if (DepartIn >= 0.) { DepartIn = OrbitalShuttle::WaitTime + 3.; }
	}
	else if (!bCalled)
	{
		bCalled = true;
		DepartIn = 1.4;
	}
	PollIn = 0.;
	Readouts();
	return true;
}

void FSpaceOrbitalShuttle::Readouts()
{
	using namespace OrbitalShuttle;
	const auto* Destination = Dock ? TEXT("GALLERIA") : TEXT("BERTH  02");
	const auto* Origin = Dock ? TEXT("BERTH  02") : TEXT("GALLERIA");
	const auto In = [](double Time) { return FString::Printf(TEXT("%ds"), FMath::Max(1, FMath::CeilToInt(Time))); };
	for (int32 I = 0; I <= CarPanel; ++I)
	{
		auto* Sign = Signs[I].Get();
		if (!Sign) { continue; }
		const bool bCab = I == CarPanel;
		FString Text;
		if (Phase == EPhase::Open)
		{
			if (bHold) { Text = (I == Dock || bCab) ? TEXT("CLEAR  DOORS") : TEXT("WAITING"); }
			else if (I != Dock && !bCab) { Text = bCalled ? TEXT("CALLED") : TEXT("APPROACH  TO  CALL"); }
			else if (DepartIn >= 0.) { Text = FString(Destination) + TEXT("   ") + In(DepartIn); }
			else if (bCab) { Text = FString(TEXT("AT   ")) + Origin; }
			else { Text = FString(TEXT("TO   ")) + Destination; }
		}
		else if (Phase == EPhase::Closing || Phase == EPhase::Locked)
		{
			Text = I == Dock || bCab ? TEXT("CLOSING") : TEXT("ON  THE  WAY");
		}
		else if (Phase == EPhase::Moving)
		{
			Text = I == Dock ? TEXT("DEPARTED") : FString(bCab ? Destination : TEXT("ARRIVES"))
				+ TEXT("   ") + In(JourneyTime()-PhaseTime+SettleTime);
		}
		else { Text = I == Dock || bCab ? TEXT("ARRIVING") : TEXT("OTHER  STOP"); }
		if (LastText[I] != Text)
		{
			LastText[I] = Text;
			Sign->SetTextRenderColor(Phase == EPhase::Closing || bHold ? FColor(255, 165, 57) : FColor(166, 232, 253));
			Sign->SetText(FText::FromString(Text));
		}
	}
}

void FSpaceOrbitalShuttle::Tick(ASpaceSite& Site, float DeltaSeconds)
{
	using namespace OrbitalShuttle;
	UWorld* World = Site.GetWorld();
	if (Exchange) { Exchange->Tick(Site, DeltaSeconds); }
	if (!World || Site.IsHidden() || !Car.IsValid() || DeltaSeconds <= 0.f) { return; }
	const double Dt = FMath::Min(.25, static_cast<double>(DeltaSeconds));
	const bool bWaiting = Phase == EPhase::Open && DepartIn < 0.;
	if (bWaiting && (PollIn -= Dt) > 0.) { return; }
	PollIn = bWaiting ? .102 : 0.;
	bool bOccupied = false, bObstructed = false, bRemote = false;
	TArray<AActor*> Passengers;
	for (TActorIterator<ASpaceCharacter> It(World); It; ++It)
	{
		ASpaceCharacter* Person = *It;
		if (!IsValid(Person) || Person->IsRiding() || Person->IsAboard()) { continue; }
		const FVector P = Local(Site, Person->GetActorLocation());
		bObstructed |= AtDoor(P);
		if (Inside(P))
		{
			bOccupied = true;
			if (Travelling()) { Passengers.Add(Person); }
		}
		// Approaching a landing calls the car without the player having to
		// hunt for the small button. Passers-by on the through lane do not.
		bRemote |= P.Y >= GateY-1.986 && P.Y < GateY+.25 && FMath::Abs(P.X-Stops[1-Dock]) < 1.82
			&& P.Z > DeckZ && P.Z < DeckZ+2.55;
	}
	for (AActor* Person : Site.Folk())
	{
		if (!IsValid(Person) || Person->IsHidden()) { continue; }
		const FVector P = Local(Site, Person->GetActorLocation());
		bObstructed |= AtDoor(P);
		if (Travelling() && Inside(P)) { Passengers.Add(Person); }
	}

	PhaseTime += Dt;
	auto Change = [this](EPhase Next)
	{
		Phase = Next;
		PhaseTime = 0.;
	};
	bHold = bObstructed && Phase != EPhase::Moving;
	switch (Phase)
	{
	case EPhase::Open:
		if (bRemote && !bCalled)
		{
			bCalled = true;
			if (DepartIn < 0.) { DepartIn = .85; }
		}
		if (bOccupied && !bWasAboard) { DepartIn = WaitTime; }
		else if (!bOccupied && !bCalled) { DepartIn = -1.; }
		if (DepartIn >= 0.)
		{
			if (bObstructed) { DepartIn = FMath::Max(DepartIn, 2.); }
			else if ((DepartIn -= Dt) <= 0.) { Change(EPhase::Closing); }
		}
		break;
	case EPhase::Closing:
		if (bObstructed || (!bOccupied && !bCalled))
		{
			DepartIn = WaitTime;
			Change(EPhase::Opening);
			break;
		}
		DoorFraction = FMath::Max(0., DoorFraction-Dt/GateTime);
		PlaceDoors();
		if (DoorFraction <= 0.) { Change(EPhase::Locked); }
		break;
	case EPhase::Locked:
		if (bObstructed || (!bOccupied && !bCalled))
		{
			DepartIn = WaitTime;
			Change(EPhase::Opening);
		}
		else if (PhaseTime >= LockTime)
		{
			UE_LOG(LogTemp, Display, TEXT("[OrbitDecks] %d -> %d, riders=%d"), Dock, 1-Dock, int32(bOccupied));
			Change(EPhase::Moving);
		}
		break;
	case EPhase::Moving:
		Travel(Site, Passengers, PhaseTime);
		if (PhaseTime >= JourneyTime())
		{
			Dock = 1-Dock;
			X = Stops[Dock];
			DepartIn = -1.;
			bCalled = false;
			Change(EPhase::Settling);
			UE_LOG(LogTemp, Display, TEXT("[OrbitDecks] arrived %d, passengers=%d"), Dock, Passengers.Num());
		}
		break;
	case EPhase::Settling:
		if (PhaseTime >= SettleTime) { Change(EPhase::Opening); }
		break;
	case EPhase::Opening:
		DoorFraction = FMath::Min(1., DoorFraction+Dt/GateTime);
		PlaceDoors();
		if (DoorFraction >= 1.)
		{
			// A blocked departure restarts its countdown once the rider is clear.
			// Arrivals are open-ended until a different passenger boards or calls.
			DepartIn = bCalled ? 2. : (bOccupied && DepartIn >= 0. ? WaitTime : -1.);
			Change(EPhase::Open);
		}
		break;
	}
	bWasAboard = bOccupied;
	Readouts();
}

