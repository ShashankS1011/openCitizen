#include "SpaceChangeOver.h"

#include "Components/SkeletalMeshComponent.h"
#include "Containers/Ticker.h"
#include "Engine/SkeletalMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/CommandLine.h"
#include "Misc/PackageName.h"
#include "Misc/Parse.h"
#include "SpaceMetaHuman.h"
#include "SpaceSite.h"

namespace
{
	const FName HereName(TEXT("Here"));
	constexpr float Lasts = .3f;
	struct FVeil { TWeakObjectPtr<const ASpaceNpc> Who; TWeakObjectPtr<USkeletalMeshComponent> Figure; TWeakObjectPtr<UMaterialInstanceDynamic> Paint; float Here = 1.f, Way = -1.f; uint64 Asked = 0; };
	TArray<FVeil> Veils;

	bool Prior() { static const bool bSoft = FParse::Param(FCommandLine::Get(), TEXT("SoftChangeOver")); return !bSoft; }

	bool Step(const float Dt)
	{
		for (int32 I = Veils.Num()-1; I >= 0; --I)
		{
			FVeil& Veil = Veils[I];
			const ASpaceNpc* Who = Veil.Who.Get();
			USkeletalMeshComponent* Figure = Veil.Figure.Get();
			// (They changed their mind, or whoever was due came near again.)
			if (Veil.Way > 0.f && GFrameCounter > Veil.Asked+3) { Veil.Way = -1.f; }
			Veil.Here = FMath::Clamp(Veil.Here+Veil.Way*Dt/Lasts, 0.f, 1.f);
			if (!Who || !Figure || !Who->HasAppearance() || Who->HasDistantBody() || (Veil.Way < 0.f && Veil.Here <= 0.f))
			{
				if (Figure) { Figure->DestroyComponent(); }
				Veils.RemoveAtSwap(I);
				continue;
			}
			if (UMaterialInstanceDynamic* Paint = Veil.Paint.Get()) { Paint->SetScalarParameterValue(HereName, Veil.Here); }
		}
		return true;
	}

	FVeil* Lay(ASpaceNpc& Who, USkeletalMesh* Shape, const float Here, const float Way)
	{
		USkeletalMeshComponent* Body = Who.BodyMesh();
		if (!Shape || !Body) { return nullptr; }
		static const FTSTicker::FDelegateHandle Ticks = FTSTicker::GetCoreTicker().AddTicker(FTickerDelegate::CreateStatic(&Step));
		USkeletalMeshComponent* Figure = NewObject<USkeletalMeshComponent>(&Who);
		Figure->SetupAttachment(Body);
		Figure->SkinCacheUsage.Init(ESkinCacheUsage::Disabled, Shape->GetLODNum());
		Figure->SetSkeletalMesh(Shape);
		Figure->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Figure->SetCanEverAffectNavigation(false);
		Figure->SetCastShadow(false); // the full body throws it
		Figure->SetReceivesDecals(false);
		Figure->LightingChannels = Body->LightingChannels;
		Figure->SetLeaderPoseComponent(Body);
		Figure->RegisterComponent();
		FVeil& Veil = Veils.AddDefaulted_GetRef();
		Veil.Who = &Who; Veil.Figure = Figure; Veil.Here = Here; Veil.Way = Way; Veil.Asked = GFrameCounter;
		return &Veil;
	}

	// (Figures imported before the material could dissolve are exchanged at once.)
	bool Dissolves(const UMaterialInstanceDynamic* Paint) { float Here = 0.f; return Paint && Paint->GetScalarParameterValue(FMaterialParameterInfo(HereName), Here); }
}

SpaceChangeOver::FKept SpaceChangeOver::Keep(const ASpaceNpc& Who)
{
	FKept Kept;
	const USkeletalMeshComponent* Body = Who.BodyMesh();
	if (Prior() || !Body || !Who.HasDistantBody() || Who.IsDead()) { return Kept; }
	UMaterialInstanceDynamic* Paint = Cast<UMaterialInstanceDynamic>(Body->GetMaterial(0));
	if (Dissolves(Paint)) { Kept.Shape = Body->GetSkeletalMeshAsset(); Kept.Paint.Reset(Paint); }
	return Kept;
}

void SpaceChangeOver::Dissolve(ASpaceNpc& Who, const FKept& Kept)
{
	Drop(Who);
	if (!Kept.Shape.IsValid() || !Kept.Paint || Who.HasDistantBody()) { return; }
	if (FVeil* Veil = Lay(Who, Kept.Shape.Get(), 1.f, -1.f)) { Veil->Figure->SetMaterial(0, Kept.Paint.Get()); Veil->Paint = Kept.Paint.Get(); }
}

bool SpaceChangeOver::Covered(ASpaceNpc& Who, const FString& Region)
{
	if (Prior() || Who.IsDead()) { return true; }
	if (FVeil* Veil = Veils.FindByPredicate([&Who](const FVeil& Each) { return Each.Who.Get() == &Who; })) { Veil->Way = 1.f; Veil->Asked = GFrameCounter; return Veil->Here >= 1.f; }
	const FString Street = SpaceMetaHuman::StreetFigure(Who.Trade(), static_cast<int32>(Who.FaceSeed()), Region);
	USkeletalMesh* Shape = Street.IsEmpty() ? nullptr : LoadObject<USkeletalMesh>(nullptr, *(Street+TEXT(".")+FPackageName::GetShortName(Street)));
	FVeil* Veil = Lay(Who, Shape, 0.f, 1.f);
	if (!Veil) { return true; }
	UMaterialInstanceDynamic* Paint = Veil->Figure->CreateDynamicMaterialInstance(0);
	if (!Dissolves(Paint)) { Drop(Who); return true; }
	Veil->Paint = Paint;
	SpaceMetaHuman::PaintStreetFigure(Paint, Who.Trade(), static_cast<int32>(Who.FaceSeed()), Region);
	Paint->SetScalarParameterValue(HereName, 0.f);
	return false;
}

void SpaceChangeOver::Drop(const ASpaceNpc& Who)
{
	for (int32 I = Veils.Num()-1; I >= 0; --I)
	{
		if (Veils[I].Who.Get() != &Who) { continue; }
		if (USkeletalMeshComponent* Figure = Veils[I].Figure.Get()) { Figure->DestroyComponent(); }
		Veils.RemoveAtSwap(I);
	}
}
