#include "SpaceFreightExchange.h"

#include "Components/StaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMechAudio.h"
#include "SpaceSite.h"

namespace FreightExchange
{
	static FVector Cm(const FVector& P) { return ASpaceSite::SiteLocalCm(P, true); }
	static FVector Local(const ASpaceSite& Site, const FVector& At)
	{
		const FVector P = Site.GetActorTransform().InverseTransformPositionNoScale(At);
		return FVector(P.X, -P.Y, P.Z) * .01;
	}

	static bool Values(const TSharedPtr<FJsonObject>& Source, const TCHAR* Key, double* Items, int32 Count)
	{
		const TArray<TSharedPtr<FJsonValue>>* Data = nullptr;
		if (!Source->TryGetArrayField(Key, Data) || Data->Num() != Count) { return false; }
		for (int32 I = 0; I < Count; ++I)
		{
			if (!(*Data)[I]->TryGetNumber(Items[I]) || !FMath::IsFinite(Items[I])) { return false; }
		}
		return true;
	}

	static const TCHAR* Description(int32 Port)
	{
		static const TCHAR* Labels[] = {TEXT("01  Mail"), TEXT("02  Parts"), TEXT("03  Supplies")};
		return Port >= 0 && Port < SpaceFreight::Ports ? Labels[Port] : TEXT("Clock");
	}

	static double Ease(double X)
	{
		X = FMath::Clamp(X, 0., 1.);
		return X*X*X*(10. + X*(6.*X-15.));
	}
}

TSharedPtr<FSpaceFreightExchange> FSpaceFreightExchange::Build(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Source, double DeckZ)
{
	auto Exchange = MakeShared<FSpaceFreightExchange>();
	if (!Source || !Exchange->Assemble(Site, Source, DeckZ))
	{
		Exchange->Shutdown();
		UE_LOG(LogTemp, Warning, TEXT("[OrbitDecks] Could not start the dispatch shift"));
		return {};
	}
	UE_LOG(LogTemp, Display, TEXT("[OrbitDecks] freight hall, %d berths, %d carriers"), Ports, Fleet);
	return Exchange;
}

bool FSpaceFreightExchange::Assemble(ASpaceSite& Site, const TSharedPtr<FJsonObject>& Source, double DeckZ)
{
	using namespace FreightExchange;
	double O[2], Desk[2], X[Ports], Y = 0., Stop = 0.;
	FString Model;
	if (!Values(Source, TEXT("origin_m"), O, 2) || !Values(Source, TEXT("clock_m"), Desk, 2)
		|| !Values(Source, TEXT("bays_x_m"), X, Ports) || !Source->TryGetNumberField(TEXT("panel_y_m"), Y)
		|| !Source->TryGetNumberField(TEXT("standby_y_m"), Stop) || Y < 14. || Y > 19. || Stop < 29. || Stop > 32.
		|| X[1]-X[0] < 9. || X[2]-X[1] < 9. || O[0] < 370. || O[0] > 520. || FMath::Abs(O[1]-83.25) > .05
		|| !Source->TryGetStringField(TEXT("tender"), Model)
		|| Model != TEXT("/Game/Art/Modular/OrbitalDecks/SM_od01_tender.SM_od01_tender"))
	{
		return false;
	}
	auto* Mesh = LoadObject<UStaticMesh>(nullptr, *Model);
	if (!Mesh) { return false; }
	Origin = FVector(O[0], O[1], DeckZ);
	Shift.FirstOrder = Site.SiteName() == TEXT("orbit_anchorage") ? 4 : 2;
	auto Attach = [&](USceneComponent* Part, const FVector& P, double Yaw)
	{
		Part->SetupAttachment(Site.GetRootComponent());
		Part->SetMobility(EComponentMobility::Movable);
		Part->SetRelativeLocationAndRotation(Cm(P), FRotator(0., Yaw, 0.));
		Site.AddInstanceComponent(Part);
		Components.Add(Part);
	};
	auto Label = [&](int32 Index, FVector P, float Size)
	{
		auto* Board = NewObject<UTextRenderComponent>(&Site);
		Attach(Board, P, 90.);
		Board->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Board->SetHorizontalAlignment(EHTA_Center);
		Board->SetVerticalAlignment(EVRTA_TextCenter);
		Board->SetWorldSize(Size);
		Board->SetCastShadow(false);
		Board->SetCullDistance(6100.f);
		Board->RegisterComponent();
		Boards[Index] = Board;
	};
	auto HullPart = [&](const FVector& P, double Scale)
	{
		auto* Part = NewObject<UStaticMeshComponent>(&Site);
		Attach(Part, P, 0.);
		Part->SetStaticMesh(Mesh);
		Part->SetRelativeScale3D(FVector(Scale));
		Part->SetCollisionProfileName(TEXT("NoCollision"));
		Part->SetGenerateOverlapEvents(false);
		Part->SetCanEverAffectNavigation(false);
		Part->SetCastShadow(false);
		Part->bAffectDistanceFieldLighting = false;
		Part->SetCullDistance(69000.f);
		Part->RegisterComponent();
		return Part;
	};
	for (int32 I = 0; I < Ports; ++I)
	{
		Screens[I] = Origin + FVector(X[I], Y-.314, 1.431);
		Moorings[I] = Origin + FVector(X[I], Stop, 2.219);
		Tugs[I] = HullPart(Moorings[I], 1.);
		Label(I, Screens[I], 12.f);
		Label(Ports+1+I, Origin + FVector(X[I]+.526, 21.063, 4.799), 24.f);
	}
	Screens[SpaceFreight::Clock] = Origin + FVector(Desk[0], Desk[1]-.314, 1.431);
	Label(SpaceFreight::Clock, Screens[SpaceFreight::Clock], 12.f);
	for (auto& Part : Cargo) { Part = HullPart(FVector(100., 94., -6.65), .66); }
	Displays();
	Vehicles(Site.GetWorld()->GetTimeSeconds(), true);
	return true;
}

void FSpaceFreightExchange::Leave()
{
	Pilot.Reset();
	Ship.Reset();
	bInSession = bWithShip = false;
	Shift.Cancel();
	RefreshIn = 0.;
}

void FSpaceFreightExchange::Shutdown()
{
	Leave();
	for (int32 I = Components.Num()-1; I >= 0; --I)
	{
		if (USceneComponent* Part = Components[I].Get()) { Part->DestroyComponent(); }
	}
	Components.Reset();
}

FVector FSpaceFreightExchange::Reader(int32 Panel) const
{
	return Panel >= 0 && Panel <= Ports ? Screens[Panel] : FVector::ZeroVector;
}

FVector FSpaceFreightExchange::Hull(int32 Bay) const
{
	if (Bay < 0 || Bay >= Ports || !Tugs[Bay].IsValid()) { return FVector::ZeroVector; }
	const FVector P = Tugs[Bay]->GetRelativeLocation();
	return FVector(P.X, -P.Y, P.Z) * .01;
}

double FSpaceFreightExchange::NearestTraffic(double X) const
{
	double Near = TNumericLimits<double>::Max();
	for (const auto& Component : Cargo)
	{
		if (Component.IsValid())
		{
			const FVector P = Component->GetRelativeLocation() * .01;
			if (P.Z > -7.8) { Near = FMath::Min(Near, FMath::Abs(P.X-X)); }
		}
	}
	return Near;
}

bool FSpaceFreightExchange::HasPilot(const ASpaceGameMode& Game) const
{
	return Pilot.IsValid() && Game.IsPlayerCharacter(Pilot.Get())
		&& (bWithShip ? Ship.IsValid() && Ship.Get() == Game.PlayerShip() : Game.PlayerShip() == nullptr);
}

bool FSpaceFreightExchange::InHall(const ASpaceSite& Site, const ASpaceCharacter& Walker) const
{
	if (Site.IsHidden() || Walker.IsHidden() || Walker.IsDown() || Walker.IsAboard()
		|| Walker.IsRiding() || Walker.IsSeatedInShip()) { return false; }
	const FVector P = FreightExchange::Local(Site, Walker.GetActorLocation()) - Origin;
	// Include the customs foyer so visitors can turn back for directions.
	return P.X > -34. && P.X < 12. && P.Y > -24. && P.Y < 23. && P.Z > -.2 && P.Z < 6.7;
}

int32 FSpaceFreightExchange::PanelAt(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	if (!InHall(Site, By) || By.IsCarrying()) { return INDEX_NONE; }
	const FVector Eye = By.InteractionHeadCm();
	const FVector LocalEye = FreightExchange::Local(Site, Eye);
	const FVector Aim = By.InteractionAim().GetSafeNormal();
	for (int32 I = 0; I <= Ports; ++I)
	{
		const FVector Delta = Screens[I] - LocalEye;
		if (Delta.Y < .08 || Delta.Y > 2.22 || Delta.SizeSquared() > 2.35 * 2.35
			|| FMath::Abs(Delta.X) > 1.61 || FMath::Abs(Delta.Z) > 1.32) { continue; }
		const FVector At = Site.ToWorld(Screens[I]);
		if (FVector::DotProduct((At-Eye).GetSafeNormal(), Aim) < .829) { continue; }
		// A worker or surface between the visitor and the reader still
		// owns the interaction. The panel sits just proud of the glass.
		FCollisionQueryParams Ray(SCENE_QUERY_STAT(DispatchPanel), true, &By);
		if (!Site.GetWorld()->LineTraceTestByChannel(Eye, At, ECC_Visibility, Ray)) { return I; }
	}
	return INDEX_NONE;
}

FString FSpaceFreightExchange::Prompt(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	using namespace SpaceFreight;
	const int32 Panel = PanelAt(Site, By);
	if (Panel == INDEX_NONE) { return {}; }
	const auto* Game = Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game || !Game->IsPlayerCharacter(&By) || (bInSession && !HasPilot(*Game))) { return {}; }
	if (!Shift.bOnShift)
	{
		if (Shift.RestLeft > Rest-5.) { return FString::Printf(TEXT("Shift complete  /  +%d cr"), Fee); }
		if (Shift.Busy() > 0.) { return FString::Printf(TEXT("Next dispatch in %d s"), FMath::CeilToInt(Shift.Busy())); }
		return Panel == Clock ? FString::Printf(TEXT("Clock in  /  Release three loads for %d cr"), Fee) :
			FString(TEXT("Clock in at the freight desk first"));
	}
	const int Next = Shift.Expected();
	if (Panel == Next)
	{
		return FString::Printf(TEXT("Release %s  /  %d of 3"), FreightExchange::Description(Panel), Shift.Sent+1);
	}
	const TCHAR* Lead = Shift.AlertLeft > 0. ? TEXT("Wrong seal") :
		Panel == Clock ? TEXT("On shift") : Shift.SinceRelease[Panel] < Flight ? TEXT("Dispatched") : TEXT("Hold");
	return FString::Printf(TEXT("%s  /  Next at %s"), Lead, FreightExchange::Description(Next));
}

bool FSpaceFreightExchange::Request(const ASpaceSite& Site, const ASpaceCharacter& By)
{
	using namespace SpaceFreight;
	const int32 Panel = PanelAt(Site, By);
	if (Panel == INDEX_NONE) { return false; }
	auto* Game = Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	if (!Game || !Game->IsPlayerCharacter(&By)) { return false; }
	if (bInSession && !HasPilot(*Game)) { Leave(); Displays(); return true; }
	const EResult Result = Shift.Use(Panel);
	const FVector Terminal = Site.ToWorld(Screens[Panel]);
	auto Tone = [&](ESpaceMechSound Sound, float Pitch)
	{
		SpaceMechAudio::PlayOneShot(Site.GetWorld(), Sound, Terminal, .33f, Pitch);
	};
	switch (Result)
	{
	case EResult::Started:
		Pilot = &By;
		Ship = Game->PlayerShip();
		bWithShip = Ship.IsValid();
		bInSession = true;
		Tone(ESpaceMechSound::PowerBootChime, 1.17f);
		break;
	case EResult::Released:
	case EResult::Paid:
		SpaceMechAudio::PlayOneShot(Site.GetWorld(), ESpaceMechSound::ElevatorLatch,
			Site.ToWorld(Moorings[Panel]), .61f, .72f);
		if (Result == EResult::Paid)
		{
			Game->Books().Pay(Fee);
			Tone(ESpaceMechSound::ElevatorChimeUp, 1.25f);
			UE_LOG(LogTemp, Display, TEXT("[Dispatch] %s walk-in shift %d complete, %d cr"),
				*Site.SiteName(), Shift.Completed, Fee);
		}
		else { Tone(ESpaceMechSound::ElevatorChimeUp, .91f); }
		break;
	case EResult::Manifest:
		Tone(ESpaceMechSound::ElevatorChimeUp, .76f);
		break;
	case EResult::Unavailable:
	case EResult::WrongBay:
	case EResult::StandBy:
		Tone(ESpaceMechSound::DoorDenied, 1.16f);
		break;
	}
	Displays();
	return true;
}

void FSpaceFreightExchange::Displays()
{
	using namespace SpaceFreight;
	auto Set = [&](int I, const FString& Line, FColor Color)
	{
		if (!Boards[I].IsValid() || Line == LastText[I]) { return; }
		LastText[I] = Line;
		Boards[I]->SetTextRenderColor(Color);
		Boards[I]->SetText(FText::FromString(Line));
	};
	const FColor Cool(131, 220, 255), Next(251, 202, 90), Clear(125, 255, 168), Error(255, 107, 79);
	if (Shift.bOnShift)
	{
		Set(Clock, FString::Printf(TEXT("0%d  >  0%d  >  0%d"), Shift.Cargo(0)+1,
			Shift.Cargo(1)+1, Shift.Cargo(2)+1), Next);
	}
	else if (Shift.RestLeft > Rest-5.) { Set(Clock, FString::Printf(TEXT("+ %d CR  PAID"), Fee), Clear); }
	else if (Shift.Busy() > 0.) { Set(Clock, FString::Printf(TEXT("DUE IN %d S"), FMath::CeilToInt(Shift.Busy())), Cool); }
	else { Set(Clock, FString::Printf(TEXT("%d CR  /  3 LOADS"), Fee), Clear); }
	for (int I = 0; I < Ports; ++I)
	{
		FString Detail = TEXT("CLOCK IN");
		FString Header = TEXT("TENDER PORT");
		FColor Shade = Cool;
		const double Age = Shift.SinceRelease[I];
		if (Shift.bOnShift && Shift.Expected() == I)
		{
			Detail = FString::Printf(TEXT("RELEASE  %d / 3"), Shift.Sent+1);
			Header = TEXT("NEXT  RELEASE");
			Shade = Next;
		}
		else if (Shift.bOnShift)
		{
			const bool bBad = Shift.AlertLeft > 0.;
			Detail = FString::Printf(TEXT("%s  0%d"), bBad ? TEXT("RETRY") : TEXT("NEXT"), Shift.Expected()+1);
			Header = Age < Flight ? TEXT("DISPATCHED") : TEXT("ON HOLD");
			Shade = bBad ? Error : Cool;
		}
		else if (Shift.RestLeft > Rest-5.)
		{
			Detail = FString::Printf(TEXT("+ %d CR  PAID"), Fee);
			Header = TEXT("SHIFT  COMPLETE");
			Shade = Clear;
		}
		else if (Shift.Busy() > 0.)
		{
			Detail = FString::Printf(TEXT("WAIT  %d S"), FMath::CeilToInt(Shift.Busy()));
			Header = Age >= Flight ? TEXT("MOORED") : Age < Flight*.5 ? TEXT("OUTBOUND") : TEXT("DOCKING");
		}
		Set(I, Detail, Shade);
		Set(Ports+1+I, Header, Shade);
	}
	RefreshIn = .135;
}

void FSpaceFreightExchange::Vehicles(double Seconds, bool bFullRate)
{
	using namespace FreightExchange;
	// A bay tender exits its own sleeve before increasing altitude. The
	// extension aft of the cargo hold lines up with the return collar.
	for (int I = 0; I < Ports; ++I)
	{
		if (!Tugs[I].IsValid()) { continue; }
		const double Age = Shift.SinceRelease[I];
		const double Leg = FMath::Min(Age, SpaceFreight::Flight-Age);
		const double Path = Ease(Leg / 8.8);
		const double Height = Ease((Path-.148) / .852);
		const FVector P = Moorings[I] + FVector(0., Path*104., Height*17.);
		const double Angle = .287 * 4. * Height * (1.-Height);
		Tugs[I]->SetRelativeLocationAndRotation(Cm(P), FQuat(FVector::ForwardVector, -Angle));
	}

	if (!bFullRate && Seconds < NextFreight) { return; }
	NextFreight = Seconds + (bFullRate ? 0. : .174);
	// Closed loop outside the rail windows. Nose and velocity are tangent
	// throughout both return bends, with no teleport at the hidden end.
	constexpr double X0 = -61., X1 = 354., Radius = 8.6, Top = -6.65;
	constexpr double Run = X1-X0, Arc = UE_DOUBLE_PI*Radius;
	constexpr double Half = Run+Arc, Circuit = 2.*Half;
	for (int I = 0; I < Fleet; ++I)
	{
		if (!Cargo[I].IsValid()) { continue; }
		const double Phase = FMath::Fmod(Seconds * 12.6 + I * (Circuit / Fleet), Circuit);
		const bool bInbound = Phase >= Half;
		const double At = bInbound ? Phase-Half : Phase;
		const double Sense = bInbound ? -1. : 1.;
		const double Theta = FMath::Max(0., (At-Run)/Radius);
		const double Angle = bInbound ? Theta+UE_DOUBLE_PI : Theta;
		const double X = (bInbound ? X1 : X0) + Sense * (FMath::Min(At,Run) + Radius*FMath::Sin(Theta));
		const FVector P(X, 94., Top-Radius + Radius*FMath::Cos(Angle));
		const FQuat Tangent = FQuat(FVector::RightVector, Angle) * FQuat(FVector::UpVector, .5*UE_DOUBLE_PI);
		Cargo[I]->SetRelativeLocationAndRotation(Cm(P), Tangent);
	}
}

void FSpaceFreightExchange::Tick(ASpaceSite& Site, float DeltaSeconds)
{
	if (!Site.GetWorld() || DeltaSeconds <= 0.f) { return; }
	const auto* Game = Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>();
	const auto* Walker = Game ? Game->PlayerCharacter() : nullptr;
	if (bInSession && (!Game || !HasPilot(*Game) || !Walker || !InHall(Site, *Walker)))
	{
		Leave();
	}
	const double Dt = FMath::Min(.25, static_cast<double>(DeltaSeconds));
	const bool bWorking = Shift.bOnShift || Shift.Busy() > 0.;
	Shift.Step(Dt, bInSession);
	if (bInSession && !Shift.bOnShift && Shift.Busy() <= 0.) { Leave(); }
	if (Site.IsHidden()) { return; }
	if (RefreshIn <= 0. || (bWorking && ((RefreshIn -= Dt) <= 0. || (!Shift.bOnShift && Shift.Busy() <= 0.))))
	{
		Displays();
	}
	const double Now = Site.GetWorld()->GetTimeSeconds();
	if (const auto* View = Site.GetWorld()->GetFirstPlayerController())
	{
		const APawn* Observer = View->GetPawn();
		if (!Observer) { return; }
		const FVector Local = FreightExchange::Local(Site, Observer->GetActorLocation());
		if (!bWorking && Local.SizeSquared() > 1330.*1330.) { return; }
		Vehicles(Now, bWorking || (Local.X > -298. && Local.X < Origin.X+147. &&
			FMath::Abs(Local.Y-94.) < 254. && FMath::Abs(Local.Z) < 257.));
	}
}
