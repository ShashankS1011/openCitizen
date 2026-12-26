#include "SpaceQuarterLamps.h"

#include "Components/PointLightComponent.h"
#include "Components/SpotLightComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/DirectionalLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceMeridianEdge.h"
#include "SpaceQuarterStamp.h"
#include "SpaceSite.h"

namespace QuarterLamps
{
	constexpr double Cell = 4500.;

	static FIntPoint Tile(const FVector& At) { return FIntPoint(FMath::FloorToInt(At.X / Cell), FMath::FloorToInt(At.Y / Cell)); }

	static bool Row(const TSharedPtr<FJsonValue>& Value, int32 Count, TArray<double>& Out)
	{
		const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
		Out.Reset();
		if (!Value || !Value->TryGetArray(List) || List->Num() != Count) { return false; }
		for (const auto& Each : *List)
		{
			double N = 0.;
			if (!Each->TryGetNumber(N) || !FMath::IsFinite(N)) { return false; }
			Out.Add(N);
		}
		return true;
	}
}

TSharedPtr<FSpaceQuarterLamps> FSpaceQuarterLamps::Read()
{
	const TCHAR* Line = FCommandLine::Get();
	// -PriorStreetLamps: they only glow, as before. -StreetLampFile=<json>: another table, for tests.
	if (FParse::Param(Line, TEXT("PriorStreetLamps"))) { return {}; }
	FString File, Text;
	if (!FParse::Value(Line, TEXT("StreetLampFile="), File))
	{
		// The new edge has its own table: without the lamps of the houses that go, with those of its roads and yards.
		File = FPaths::ProjectContentDir() / FString::Printf(TEXT("Places/meridian_lamps_%s%s.json"), *FString(SpaceQuarterStamp::Layout).Left(8), SpaceMeridianEdge::Stands() ? TEXT("_edge") : TEXT(""));
	}
	TSharedPtr<FJsonObject> Root;
	const TArray<TSharedPtr<FJsonValue>>* KindRows = nullptr;
	const TArray<TSharedPtr<FJsonValue>>* Points = nullptr;
	auto Result = MakeShared<FSpaceQuarterLamps>();
	bool bGood = FFileHelper::LoadFileToString(Text, *File) && FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Root) && Root
		&& Root->TryGetStringField(TEXT("layout"), Text) && Text == SpaceQuarterStamp::Layout
		&& Root->TryGetArrayField(TEXT("kinds"), KindRows) && Root->TryGetArrayField(TEXT("points"), Points);
	TArray<double> N;
	for (int32 I = 0; bGood && I < KindRows->Num(); ++I)
	{
		// form, lumens, reach m, colour (3), seen from m, tilt in degrees, set
		bGood = QuarterLamps::Row((*KindRows)[I], 9, N);
		if (!bGood) { break; }
		FKind Kind;
		Kind.bRound = N[0] > .5;
		Kind.Lumens = static_cast<float>(FMath::Clamp(N[1], 0., 20000.));
		Kind.Reach = static_cast<float>(100. * FMath::Clamp(N[2], 1., 15.));
		Kind.Colour = FLinearColor(static_cast<float>(N[3]), static_cast<float>(N[4]), static_cast<float>(N[5]));
		Kind.Seen = static_cast<float>(100. * FMath::Clamp(N[6], 5., 90.));
		Kind.Tilt = static_cast<float>(FMath::Clamp(N[7], 0., 80.));
		Kind.Set = N[8] > .5 ? 1 : 0;
		Result->Kinds.Add(Kind);
	}
	for (int32 I = 0; bGood && I < Points->Num(); ++I)
	{
		bGood = QuarterLamps::Row((*Points)[I], 5, N) && Result->Kinds.IsValidIndex(FMath::RoundToInt32(N[0]));
		if (!bGood) { break; }
		FLamp Lamp;
		Lamp.Kind = FMath::RoundToInt32(N[0]);
		Lamp.Point = ASpaceSite::SiteLocalCm(FVector(N[1], N[2], N[3]), true);
		// Straight down, or leaning towards the front of the part (its -Y).
		const double Lean = FMath::DegreesToRadians(Result->Kinds[Lamp.Kind].Tilt);
		const FVector Front = FQuat(FVector::UpVector, FMath::DegreesToRadians(N[4])).RotateVector(-FVector::YAxisVector);
		Lamp.Aim = ASpaceSite::SiteLocalDirection(Front * FMath::Sin(Lean) - FVector::UpVector * FMath::Cos(Lean), true).Rotation();
		Result->Grid.FindOrAdd(QuarterLamps::Tile(Lamp.Point)).Add(Result->Lamps.Add(Lamp));
	}
	if (!bGood || Result->Lamps.IsEmpty())
	{
		UE_LOG(LogTemp, Error, TEXT("[meridian-lamps] REFUSED: %s does not belong to this city or cannot be read"), *File);
		return {};
	}
	FParse::Value(Line, TEXT("StreetLampGain="), Result->Gain);
	Result->Gain = FMath::IsFinite(Result->Gain) ? FMath::Clamp(Result->Gain, 0.f, 10.f) : 1.f;
	UE_LOG(LogTemp, Display, TEXT("[meridian-lamps] kinds=%d lamps=%d at once=%d+%d gain=%.2f"), Result->Kinds.Num(), Result->Lamps.Num(), Result->Most[0], Result->Most[1], Result->Gain);
	return Result;
}

// 0 while the sun stands higher than 5 degrees, 1 from the moment it is below the horizon.
float FSpaceQuarterLamps::NightAt(const ASpaceSite& Site)
{
	return static_cast<float>(1. - FMath::SmoothStep(-.5, 5., SunHeight(Site)));
}

double FSpaceQuarterLamps::SunHeight(const ASpaceSite& Site)
{
	const TActorIterator<ADirectionalLight> Sun(Site.GetWorld());
	if (!Sun) { return 90.; }
	return FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(-Sun->GetActorForwardVector().Dot(Site.GetActorUpVector()), -1., 1.)));
}

void FSpaceQuarterLamps::Choose(ASpaceSite& Site, const FVector& Eye, const FVector& Facing)
{
	struct FNear { int32 Lamp; double Cost; float Fade; };
	TArray<FNear> Near[2];
	if (Night > 0.f)
	{
		const FIntPoint Mid = QuarterLamps::Tile(Eye);
		for (int32 DX = -2; DX <= 2; ++DX)
		{
			for (int32 DY = -2; DY <= 2; ++DY)
			{
				const TArray<int32>* Ids = Grid.Find(Mid + FIntPoint(DX, DY));
				if (!Ids) { continue; }
				for (const int32 Id : *Ids)
				{
					const FKind& Kind = Kinds[Lamps[Id].Kind];
					const FVector Way = Lamps[Id].Point - Eye;
					const double D = Way.Size();
					if (D >= Kind.Seen) { continue; }
					// One behind the viewer that cannot reach what they see gives way first.
					const double Ahead = D > Kind.Reach ? (Facing | Way) / D : 1.;
					Near[Kind.Set].Add({ Id, D * (Ahead < -.2 ? 2.2 : 1.), static_cast<float>(1. - FMath::SmoothStep(.7 * Kind.Seen, double(Kind.Seen), D)) });
				}
			}
		}
	}
	for (auto& Slot : Slots) { Slot.Target = 0.f; }
	for (int32 Set = 0; Set < 2; ++Set)
	{
		Near[Set].Sort([](const FNear& A, const FNear& B) { return A.Cost != B.Cost ? A.Cost < B.Cost : A.Lamp < B.Lamp; });
		if (Near[Set].Num() > Most[Set]) { Near[Set].SetNum(Most[Set], EAllowShrinking::No); }
		TArray<FNear> Fresh;
		for (const FNear& Each : Near[Set])
		{
			if (FSlot* Has = Slots.FindByPredicate([&Each](const FSlot& Slot) { return Slot.Lamp == Each.Lamp; })) { Has->Target = Each.Fade; }
			else { Fresh.Add(Each); }
		}
		// A light goes out before it is used for another lamp, so none jumps from one to the next.
		for (const FNear& Each : Fresh)
		{
			const FLamp& Lamp = Lamps[Each.Lamp];
			const FKind& Kind = Kinds[Lamp.Kind];
			FSlot* Free = Slots.FindByPredicate([&Kind](const FSlot& Slot) { return Slot.Lamp == INDEX_NONE && Slot.bRound == Kind.bRound; });
			if (!Free)
			{
				if (Slots.Num() >= 2 * (Most[0] + Most[1])) { continue; }
				Free = &Slots.AddDefaulted_GetRef();
				Free->bRound = Kind.bRound;
			}
			UPointLightComponent* Light = Free->Light.Get();
			if (!Light)
			{
				if (Kind.bRound) { Light = NewObject<UPointLightComponent>(&Site); }
				else { Light = NewObject<USpotLightComponent>(&Site); }
				Light->SetupAttachment(Site.GetRootComponent());
				Light->SetMobility(EComponentMobility::Movable);
				Light->SetIntensityUnits(ELightUnits::Lumens);
				Light->SetIntensity(0.f);
				Light->SetCastShadows(false);
				Light->SetSourceRadius(9.f);
				Light->SetSpecularScale(.6f);
				Light->SetVolumetricScatteringIntensity(0.f);
				Light->bAffectTranslucentLighting = false;
				if (auto* Cone = Cast<USpotLightComponent>(Light)) { Cone->SetInnerConeAngle(22.f); Cone->SetOuterConeAngle(78.f); }
				Light->RegisterComponent();
				Free->Light = Light;
			}
			Light->SetRelativeLocationAndRotation(Lamp.Point, Lamp.Aim);
			Light->SetLightColor(Kind.Colour);
			Light->SetAttenuationRadius(Kind.Reach);
			Light->SetVisibility(true);
			Free->Lamp = Each.Lamp;
			Free->Set = Set;
			Free->Now = 0.f;
			Free->Target = Each.Fade;
		}
	}
}

void FSpaceQuarterLamps::Tick(ASpaceSite& Site, const float DeltaSeconds, const FVector& Eye, const FVector& Facing)
{
	if ((Wait -= DeltaSeconds) <= 0.f)
	{
		Wait = .15f;
		Night = NightAt(Site);
		Choose(Site, Eye, Facing);
		int32 Lit[2] = { 0, 0 };
		for (const auto& Slot : Slots) { if (Slot.Lamp != INDEX_NONE) { ++Lit[Slot.Set]; } }
		if (!bSaid && Lit[0] + Lit[1] > 0)
		{
			bSaid = true;
			UE_LOG(LogTemp, Display, TEXT("[meridian-lamps] the first lamps are lit: %d street, %d near, night %.2f"), Lit[0], Lit[1], Night);
		}
	}
	for (auto& Slot : Slots)
	{
		if (Slot.Lamp == INDEX_NONE) { continue; }
		UPointLightComponent* Light = Slot.Light.Get();
		if (!Light) { Slot.Lamp = INDEX_NONE; continue; }
		Slot.Now = FMath::FInterpConstantTo(Slot.Now, Slot.Target, DeltaSeconds, 2.5f);
		if (Slot.Now <= 0.f && Slot.Target <= 0.f)
		{
			Light->SetVisibility(false);
			Slot.Lamp = INDEX_NONE;
			continue;
		}
		Light->SetIntensity(Slot.Now * Night * Gain * Kinds[Lamps[Slot.Lamp].Kind].Lumens);
	}
}

void FSpaceQuarterLamps::Stop()
{
	for (const auto& Slot : Slots) { if (auto* Light = Slot.Light.Get()) { Light->DestroyComponent(); } }
	Slots.Reset();
	Wait = 0.f;
}
