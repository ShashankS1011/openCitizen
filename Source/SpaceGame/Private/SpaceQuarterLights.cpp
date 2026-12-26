#include "SpaceQuarterLights.h"
#include "SpaceQuarterLamps.h"

#include "Camera/PlayerCameraManager.h"
#include "Components/RectLightComponent.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpacePlaceLayer.h"
#include "SpaceMeridianEdge.h"
#include "SpaceMeridianDistricts.h"
#include "SpaceMeridianWindward.h"
#include "SpaceSite.h"

namespace QuarterLighting
{
	constexpr double Cell = 3200.;
	constexpr double Reach = 3100.;
	constexpr double Refresh = .125;

	static FIntPoint Tile(const FVector& At)
	{
		return FIntPoint(FMath::FloorToInt(At.X / Cell), FMath::FloorToInt(At.Y / Cell));
	}

	static URectLightComponent* Add(ASpaceSite& Site)
	{
		auto* Panel = NewObject<URectLightComponent>(&Site);
		Panel->SetupAttachment(Site.GetRootComponent());
		Panel->SetMobility(EComponentMobility::Movable);
		Panel->SetIntensityUnits(ELightUnits::Lumens);
		Panel->SetIntensity(0.f);
		Panel->SetBarnDoorAngle(64.f);
		Panel->SetBarnDoorLength(11.f);
		Panel->SetCastShadows(false);
		Panel->SetSpecularScale(.67f);
		Panel->SetVolumetricScatteringIntensity(0.f);
		Panel->bAffectTranslucentLighting = false;
		Panel->MaxDrawDistance = Reach + 300.;
		Panel->MaxDistanceFadeRange = 570.f;
		Panel->RegisterComponent();
		return Panel;
	}
}

TSharedPtr<FSpaceQuarterLights> FSpaceQuarterLights::Read(const TSharedPtr<FJsonObject>& Plan, int32 Count)
{
	using namespace SpacePlaceLayer;
	if (!Plan || FParse::Param(FCommandLine::Get(), TEXT("NoQuarterLights"))) { return {}; }
	auto Result = MakeShared<FSpaceQuarterLights>();
	FParse::Value(FCommandLine::Get(), TEXT("QuarterLights="), Result->Budget);
	Result->Budget = FMath::Clamp(Result->Budget, 0, 48);
	const FRows* Lamps = nullptr;
	const FRows* Instances = nullptr;
	if (!Result->Budget || !Plan->TryGetArrayField(TEXT("luminaires"), Lamps) ||
		!Plan->TryGetArrayField(TEXT("instances"), Instances) || Count > Instances->Num()) { return {}; }

	// One local definition per fitting. Transform it for each instance retained
	// by the active level instead of sending thousands of duplicate JSON rows.
	TMultiMap<int32, const FRows*> ByMesh;
	for (const auto& Def : *Lamps)
	{
		const FRows* L = nullptr;
		if (!Def->TryGetArray(L) || !Numbers(L, 18)) { return {}; }
		ByMesh.Add(static_cast<int32>((*L)[0]->AsNumber()), L);
	}
	FSpaceMeridianDistricts Districts;
	if (!FParse::Param(FCommandLine::Get(),TEXT("NoMeridianGlow"))) { Districts.Build(Plan); }
	float Gain = 3.4f;
	FParse::Value(FCommandLine::Get(), TEXT("QuarterLumens="), Gain);
	Gain = FMath::IsFinite(Gain) ? FMath::Clamp(Gain, 0.f, 20.f) : 3.4f;
	// -QuarterLampReach=<m>: ceiling lamps carry at least this far. They hang about 3 m over the walks, and most end within 1 m of the floor.
	// (-PriorStreetLamps: as far as each fitting says, like before.)
	float LampReach = FParse::Param(FCommandLine::Get(), TEXT("PriorStreetLamps")) ? 0.f : 5.4f;
	FParse::Value(FCommandLine::Get(), TEXT("QuarterLampReach="), LampReach);
	LampReach = FMath::IsFinite(LampReach) ? FMath::Clamp(LampReach, 0.f, 7.5f) : 0.f;
	const TSet<int32>& Gone = SpaceMeridianEdge::Gone();
	for (int32 I = 0; I < Count; ++I)
	{
		if (Gone.Contains(I)) { continue; } // the new edge took this piece away
		const auto& Row = (*Instances)[I]->AsArray();
		const int32 Key = static_cast<int32>(Row[0]->AsNumber());
		const FVector Base(Row[2]->AsNumber(), Row[3]->AsNumber(), Row[4]->AsNumber());
		const FQuat Angle(FVector::UpVector, FMath::DegreesToRadians(Row[5]->AsNumber()));
		const auto* Ward = Districts.IsEmpty() || !ByMesh.Contains(Key) ? nullptr : Districts.At(Base);
		for (auto It = ByMesh.CreateConstKeyIterator(Key); It; ++It)
		{
			const auto& L = *It.Value();
			auto V = [&L](int32 J) { return FVector(L[J]->AsNumber(), L[J+1]->AsNumber(), L[J+2]->AsNumber()); };
			auto A = [&Angle, &V](int32 J) { return ASpaceSite::SiteLocalDirection(Angle.RotateVector(V(J)), true); };
			if (A(5).Cross(A(8)).SizeSquared() < .2 || V(2).SizeSquared() > 20000.) { return {}; }
			FSource Light;
			Light.Point = ASpaceSite::SiteLocalCm(Base + Angle.RotateVector(V(2)), true);
			Light.Rotation = FRotationMatrix::MakeFromXY(A(5), A(8)).Rotator();
			Light.Width = FMath::Clamp(100. * L[11]->AsNumber(), 3., 440.);
			Light.Height = FMath::Clamp(100. * L[12]->AsNumber(), 3., 240.);
			Light.Lumens = FMath::Clamp(Gain * L[13]->AsNumber(), 0., 36000.);
			Light.Reach = FMath::Clamp(100. * L[14]->AsNumber(), 90., 750.);
			if (LampReach > 0.f && FMath::Abs(Light.Rotation.Vector().Z) > .6) { Light.Reach = FMath::Max<double>(Light.Reach, 100. * LampReach); }
			Light.Colour = FLinearColor(V(15));
			Light.Priority = FMath::Clamp(L[1]->AsNumber(), 1., 4.);
			if (Ward)
			{
				// Keep task lighting white at the counter. Stronger colour
				// comes from the overhead shades and the recessed shop lamps.
				const bool Cool = Light.Colour.B>Light.Colour.R;
				const float Mix = Ward->Saturation*(Light.Priority>=3.f ? 1.f : .47f);
				const FLinearColor Dye=Cool ? Ward->Secondary : Ward->Primary;
				Light.Colour = Light.Colour*(1.f-Mix)+Dye*Mix;
				Light.Lumens = FMath::Min(42000.f,Light.Lumens*Ward->Gain);
			}
			Result->Grid.FindOrAdd(QuarterLighting::Tile(Light.Point)).Add(Result->Emitters.Add(Light));
		}
	}
	if (Result->Emitters.IsEmpty()) { return {}; }
	Result->Lamps = FSpaceQuarterLamps::Read();
	UE_LOG(LogTemp, Display, TEXT("[quarter-lights] sources=%d cells=%d limit=%d gain=%.2f"),
		Result->Fixtures(), Result->Grid.Num(), Result->Budget, Gain);
	return Result;
}

void FSpaceQuarterLights::Bind(ASpaceSite& Site, FBinding& Slot, int32 Index)
{
	const FSource& Source = Emitters[Index];
	if (!Slot.Light.IsValid()) { Slot.Light = QuarterLighting::Add(Site); }
	URectLightComponent* P = Slot.Light.Get();
	P->SetIntensity(0.f);
	P->SetRelativeLocationAndRotation(Source.Point, Source.Rotation);
	P->SetLightColor(Source.Colour);
	P->SetSourceWidth(Source.Width);
	P->SetSourceHeight(Source.Height);
	P->SetAttenuationRadius(Source.Reach);
	P->SetVisibility(true);
	Slot.Which = Index;
	Slot.Fraction = 0.f;
}

void FSpaceQuarterLights::Select(ASpaceSite& Site, const FVector& Eye, const FVector& Facing)
{
	using namespace QuarterLighting;
	const FIntPoint Mid = Tile(Eye);
	struct FScore { int32 Emitter; float Cost; float Fade; };
	TArray<FScore, TInlineAllocator<128>> Near;
	for (int32 DX = -1; DX <= 1; ++DX)
	{
		for (int32 DY = -1; DY <= 1; ++DY)
		{
			const auto* Ids = Grid.Find(Mid + FIntPoint(DX, DY));
			if (!Ids) { continue; }
			for (int32 Index : *Ids)
			{
				const FSource& Source = Emitters[Index];
				const FVector Delta = Source.Point - Eye;
				const double D2 = Delta.SizeSquared();
				if (D2 >= Reach * Reach) { continue; }
				const double D = FMath::Sqrt(D2);
				const double Ahead = (Facing | Delta) / FMath::Max(D, 1.);
				// Rank a nearby fixture even when it lights the floor from behind.
				const double Bias = D < 480. ? 1. : FMath::Clamp(1.22 - Ahead*.51, .71, 1.67);
				const double Cost = (D + 250.) * Bias / (.62 + Source.Priority*.115);
				const double Fade = 1. - FMath::SmoothStep(1750., Reach, D);
				Near.Add({Index, static_cast<float>(Cost), static_cast<float>(Fade)});
			}
		}
	}
	Near.Sort([](const FScore& A, const FScore& B)
	{
		return A.Cost != B.Cost ? A.Cost < B.Cost : A.Emitter < B.Emitter;
	});
	if (Near.Num() > Budget) { Near.SetNum(Budget, EAllowShrinking::No); }
	for (auto& Slot : Pool)
	{
		Slot.Target = 0.f;
		if (Slot.Which == INDEX_NONE) { continue; }
		if (auto* InUse = Near.FindByPredicate([&Slot](const FScore& T) { return Slot.Which == T.Emitter; }))
		{
			Slot.Target = InUse->Fade;
			InUse->Emitter = INDEX_NONE;
		}
	}
	// Never reassign a luminous panel. Unselected slots finish fading before
	// reuse. The first selection at a new camera cut can bind immediately.
	for (const FScore& Candidate : Near)
	{
		if (Candidate.Emitter == INDEX_NONE) { continue; }
		auto* Free = Pool.FindByPredicate([](const FBinding& B) { return B.Which == INDEX_NONE; });
		if (!Free)
		{
			if (Pool.Num() >= Budget) { break; }
			Free = &Pool.AddDefaulted_GetRef();
		}
		Bind(Site, *Free, Candidate.Emitter);
		Free->Target = Candidate.Fade;
	}
	Delay = Near.IsEmpty() && Active() == 0 ? .31f : Refresh;
	Previous = Eye;
}

void FSpaceQuarterLights::Tick(ASpaceSite& Site, float DeltaSeconds)
{
	if (DeltaSeconds <= 0.f) { return; }
	auto* PC = Site.GetWorld() ? Site.GetWorld()->GetFirstPlayerController() : nullptr;
	if (!PC || !PC->PlayerCameraManager || Site.IsHidden())
	{
		if (!Pool.IsEmpty() || Lamps) { Stop(); }
		return;
	}
	const FTransform& Origin = Site.GetActorTransform();
	const FVector Camera = PC->PlayerCameraManager->GetCameraLocation();
	const FVector Eye = Origin.InverseTransformPositionNoScale(Camera);
	if ((Delay -= DeltaSeconds) <= 0.f || (Eye - Previous).SizeSquared() > 260.*260.)
	{
		const FVector Forward = PC->PlayerCameraManager->GetCameraRotation().Vector();
		Select(Site, Eye, Origin.InverseTransformVectorNoScale(Forward));
		SpaceMeridianWindward::RoomsAt(FSpaceQuarterLamps::SunHeight(Site));
	}
	if (Lamps) { Lamps->Tick(Site, DeltaSeconds, Eye, Origin.InverseTransformVectorNoScale(PC->PlayerCameraManager->GetCameraRotation().Vector())); }
	for (auto& Slot : Pool)
	{
		if (Slot.Which == INDEX_NONE) { continue; }
		URectLightComponent* P = Slot.Light.Get();
		if (!P) { Slot.Which = INDEX_NONE; continue; }
		if (Slot.Fraction != Slot.Target)
		{
			Slot.Fraction = FMath::FInterpConstantTo(Slot.Fraction, Slot.Target, DeltaSeconds, 3.65f);
			P->SetIntensity(Slot.Fraction * Emitters[Slot.Which].Lumens);
		}
		if (Slot.Fraction <= 0.f && Slot.Target <= 0.f)
		{
			P->SetVisibility(false);
			Slot.Which = INDEX_NONE;
		}
	}
}

int32 FSpaceQuarterLights::Active() const
{
	int32 N = 0;
	for (const auto& Slot : Pool) { N += int32(Slot.Which != INDEX_NONE && Slot.Light.IsValid()); }
	return N;
}

void FSpaceQuarterLights::Stop()
{
	for (const auto& Slot : Pool) { if (auto* Light = Slot.Light.Get()) { Light->DestroyComponent(); } }
	Pool.Reset();
	if (Lamps) { Lamps->Stop(); }
	Delay = 0.f;
}
