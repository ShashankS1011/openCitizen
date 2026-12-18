#include "SpaceSaffronRun.h"

#include "Components/CapsuleComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/World.h"
#include "SpaceCharacter.h"
#include "SpaceGameMode.h"
#include "SpaceMechAudio.h"
#include "SpaceShip.h"
#include "SpaceSite.h"

namespace SpaceSaffronDisplays
{
	using namespace SpaceSaffron;
	struct FBoard
	{
		FVector At;
		double Yaw;
		float Height;
	};
	const FBoard Displays[] = {
		{{-380.615, 728.831, 20.676}, 229.63, 9.f},
		{{Landing, 727.636, 21.046}, 0., 28.f},
		{{Landing, 757.364, 30.06}, 0., 32.f},
		{{CounterX, CounterY, 25.088}, 0., 9.f},
	};
	constexpr int32 Departure = 0;
	constexpr int32 Finish = 3;

	static FVector Metres(const ASpaceSite& Site, FVector Cm)
	{
		const FVector P = Site.GetActorTransform().InverseTransformPositionNoScale(Cm);
		return FVector(P.X, -P.Y, P.Z)*.01;
	}

	static FFoot Feet(const ASpaceSite& Site, const ASpaceCharacter& Walker)
	{
		const FVector P = Metres(Site, Walker.GetActorLocation());
		return {P.X, P.Y, P.Z - Walker.GetCapsuleComponent()->GetScaledCapsuleHalfHeight()*.01};
	}

	static void Chime(const ASpaceSite& Site, int Index, float Pitch)
	{
		SpaceMechAudio::PlayOneShot(Site.GetWorld(), ESpaceMechSound::ElevatorChimeUp,
			Site.ToWorld(Displays[Index].At), .27f, Pitch);
	}
}

TSharedPtr<FSpaceSaffronRun> FSpaceSaffronRun::Open(ASpaceSite& Site)
{
	using namespace SpaceSaffronDisplays;
	static_assert(UE_ARRAY_COUNT(Displays) == 4);
	auto Run = MakeShared<FSpaceSaffronRun>();
	for (int32 I = 0; I < 4; ++I)
	{
		const auto& Datum = Displays[I];
		auto* Label = NewObject<UTextRenderComponent>(&Site);
		Label->SetupAttachment(Site.GetRootComponent());
		Label->SetMobility(EComponentMobility::Movable);
		Label->SetRelativeLocationAndRotation(FVector(Datum.At.X, -Datum.At.Y, Datum.At.Z)*100.,
			FRotator(0., 90.-Datum.Yaw, 0.));
		Site.AddInstanceComponent(Label);
		Label->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Label->SetHorizontalAlignment(EHTA_Center);
		Label->SetVerticalAlignment(EVRTA_TextCenter);
		Label->SetWorldSize(Datum.Height);
		Label->SetCastShadow(false);
		Label->SetCullDistance(I == Departure || I == Finish ? 2700.f : 6400.f);
		Label->RegisterComponent();
		Run->Clocks[I] = Label;
	}
	Run->Boards();
	return Run;
}

void FSpaceSaffronRun::Shutdown()
{
	for (auto& Board : Clocks)
	{
		if (Board.IsValid()) { Board->DestroyComponent(); }
		Board.Reset();
	}
}

void FSpaceSaffronRun::Cancel()
{
	if (Clock.State == SpaceSaffron::EStep::Ready) { return; }
	Clock.Reset();
	Boards();
	Runner.Reset();
	Ship.Reset();
	bHadShip = false;
}

void FSpaceSaffronRun::Boards()
{
	using namespace SpaceSaffron;
	static const TCHAR* Legends[] = {TEXT("START  /  40 S"), TEXT("55 STEPS"), TEXT("HIGH WALK"), TEXT("SPICE TEA")};
	const bool bSuccess = Clock.State == EStep::Finished || Clock.State == EStep::Collected;
	const bool bLate = Clock.State == EStep::Late;
	for (int I = 0; I < 4; ++I)
	{
		if (!Clocks[I].IsValid()) { continue; }
		FString Line = Legends[I];
		if (Clock.Active()) { Line = FString::Printf(TEXT("%02d SEC"), FMath::CeilToInt(Limit-Clock.Elapsed)); }
		else if (bLate) { Line = TEXT("TIME UP"); }
		else if (bSuccess) { Line = FString::Printf(TEXT("%.1f SEC"), Clock.Elapsed); }
		if (LastText[I] == Line) { continue; }
		LastText[I] = Line;
		Clocks[I]->SetTextRenderColor(bLate ? FColor(255, 107, 72) : bSuccess ? FColor(129,248,193) :
			Clock.Active() ? FColor(255,195,88) : FColor(190,234,255));
		Clocks[I]->SetText(FText::FromString(Line));
	}
}

bool FSpaceSaffronRun::Eligible(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	if (Site.IsHidden() || By.IsAboard() || By.IsRiding() || By.IsSeatedInShip() || By.IsDown()) { return false; }
	if (!SpaceSaffronDisplays::Feet(Site, By).InMarket()) { return false; }
	const auto* World = Site.GetWorld();
	const auto* Game = World ? World->GetAuthGameMode<ASpaceGameMode>() : nullptr;
	return Game && Game->IsPlayerCharacter(&By);
}

bool FSpaceSaffronRun::SamePilot(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	if (Runner.Get() != &By || !Eligible(Site, By)) { return false; }
	const auto* Live = Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>()->PlayerShip();
	return bHadShip ? Ship.IsValid() && Live == Ship.Get() : !Live;
}

void FSpaceSaffronRun::Tick(const ASpaceSite& Site)
{
	using namespace SpaceSaffron;
	using namespace SpaceSaffronDisplays;
	if (Clock.State == EStep::Ready) { return; }
	const auto* Walker = Runner.Get();
	if (!Walker || !SamePilot(Site, *Walker)) { Cancel(); return; }
	const EStep Before = Clock.State;
	const double Previous = Clock.Elapsed;
	// This UE clock stops when gameplay pauses and is independent of
	// time dilation, frame-rate caps and clamped simulation steps.
	Clock.Step(Site.GetWorld()->GetAudioTimeSeconds(), Feet(Site,*Walker), true);
	if (Before != Clock.State)
	{
		if (Clock.State == EStep::Upper) { Chime(Site, 1, 1.03f); }
		if (Clock.State == EStep::Sprint) { Chime(Site, 2, 1.19f); }
		if (Clock.State == EStep::Finished) { Chime(Site, Finish, 1.37f); }
		if (Clock.State == EStep::Ready) { Runner.Reset(); Ship.Reset(); bHadShip = false; }
	}
	if (Before != Clock.State || FMath::FloorToInt(Previous) != FMath::FloorToInt(Clock.Elapsed)) { Boards(); }
}

int32 FSpaceSaffronRun::Card(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	using namespace SpaceSaffronDisplays;
	if (!Eligible(Site, By) || By.IsCarrying()) { return INDEX_NONE; }
	const auto Eye = By.InteractionHeadCm();
	const auto Local = Metres(Site,Eye);
	for (int I : {Departure, Finish})
	{
		const auto& Plate = Displays[I];
		const FVector Delta = Plate.At-Local;
		if (Delta.SizeSquared() > 2.4*2.4 || FMath::Abs(Delta.Z) > 1.25) { continue; }
		const double Yaw = FMath::DegreesToRadians(Plate.Yaw);
		if (Delta.Y*FMath::Cos(Yaw)-Delta.X*FMath::Sin(Yaw) < .04) { continue; }
		const FVector At = Site.ToWorld(Plate.At);
		if (FVector::DotProduct((At-Eye).GetSafeNormal(), By.InteractionAim().GetSafeNormal()) < .889) { continue; }
		FCollisionQueryParams Query(SCENE_QUERY_STAT(SaffronClock), true, &By);
		if (!Site.GetWorld()->LineTraceTestByChannel(Eye, At, ECC_Visibility, Query)) { return I; }
	}
	return INDEX_NONE;
}

FString FSpaceSaffronRun::Prompt(const ASpaceSite& Site, const ASpaceCharacter& By) const
{
	using namespace SpaceSaffron;
	using namespace SpaceSaffronDisplays;
	const int I = Card(Site,By);
	if (I == INDEX_NONE || (Clock.State != EStep::Ready && !SamePilot(Site, By))) { return {}; }
	if (I == Departure)
	{
		if (Clock.Active()) { return TEXT("Stop this run"); }
		if (!By.Drink().CanReceive()) { return TEXT("Finish your drink before the run"); }
		return TEXT("Run the Saffron Steps  /  40 s for a free spice tea");
	}
	if (Clock.State == EStep::Finished)
	{
		return FString::Printf(TEXT("Saffron Steps in %.1f s  /  Collect your spice tea"), Clock.Elapsed);
	}
	if (Clock.State == EStep::Late) { return TEXT("Time up  /  Try again at Neon Market station"); }
	if (Clock.State == EStep::Collected) { return FString::Printf(TEXT("Served  /  %.1f s"), Clock.Elapsed); }
	if (Clock.Active()) { return TEXT("Go up the lantern stairs and over the bridge"); }
	return TEXT("Tea run starts at Neon Market station");
}

bool FSpaceSaffronRun::Request(const ASpaceSite& Site, ASpaceCharacter& By)
{
	using namespace SpaceSaffron;
	using namespace SpaceSaffronDisplays;
	const int I = Card(Site,By);
	if (I == INDEX_NONE) { return false; }
	Tick(Site);
	if (I == Departure)
	{
		if (Clock.Active()) { Cancel(); return true; }
		if (!By.Drink().CanReceive()) { return true; }
		Runner = &By;
		Ship = Site.GetWorld()->GetAuthGameMode<ASpaceGameMode>()->PlayerShip();
		bHadShip = Ship.IsValid();
		Clock.Start(Site.GetWorld()->GetAudioTimeSeconds(), Feet(Site,By));
		Chime(Site, Departure, .89f);
		Boards();
	}
	else if (Clock.State == EStep::Finished && SamePilot(Site,By))
	{
		ASpaceNpc* Server = nullptr;
		const FVector Post = Site.ToWorld(FVector(ClerkX, ClerkY, 23.67));
		for (const auto& Person : Site.Folk())
		{
			auto* Clerk = Cast<ASpaceNpc>(Person.Get());
			if (IsValid(Clerk) && !Clerk->IsDead() && Clerk->Trade() == TEXT("bartender")
				&& FVector::DistSquared(Clerk->FloorPoint(), Post) < 85.*85.)
			{
				Server = Clerk;
				break;
			}
		}
		if (By.AcceptDrink(SpaceRefreshment::EDrink::Spice, Server) && Clock.Collect())
		{
			Chime(Site,Finish,1.05f);
			UE_LOG(LogTemp,Display,TEXT("[saffron] served at Neon Market, %.2f s"), Clock.Elapsed);
		}
	}
	return true;
}

