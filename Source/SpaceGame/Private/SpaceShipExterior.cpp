#include "SpaceShipExterior.h"

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/Actor.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/PackageName.h"
#include "SpaceFactions.h"
#include "SpaceShip.h"
#include "SpaceShrike.h"
#include "SpaceWyvernSecond.h"
#include "SpaceWyvernLift.h"
#include "SpaceWyvernLanding.h"

namespace
{
	// Retain the original panel normals, roughness, stencils and dirt. Only
	// change the paint multiplier on the flight's recognition stripes and
	// the removable chalk-coloured skins. Reuse one instance per material.
	void PaintFlight(UStaticMeshComponent& Hull, const TArray<TWeakObjectPtr<UStaticMeshComponent>>& Layers,
		const ESpaceFaction Side)
	{
		if (Side >= ESpaceFaction::Count)
		{
			return;
		}
		const FLinearColor Banner = FSpaceFactions::Info(Side).Colour;
		const FLinearColor Stripe(Banner.R * Banner.R + .018f, Banner.G * Banner.G + .012f, Banner.B * Banner.B + .012f);
		const FLinearColor Chalk = Side == ESpaceFaction::Kites ? FLinearColor(.193f, .173f, .164f)
			: FMath::Lerp(FLinearColor(.77f, .79f, .80f), Banner, .44f);
		TMap<FName, UMaterialInstanceDynamic*> Paints;
		const auto Coat = [&](UStaticMeshComponent& Part)
		{
			for (int32 I = 0; I < Part.GetNumMaterials(); ++I)
			{
				UMaterialInterface* Surface = Part.GetMaterial(I);
				if (!Surface)
				{
					continue;
				}
				const FName Name = Surface->GetFName();
				const bool bSkin = Name == TEXT("MI_PBR_SCHull_ChalkLight") || Name == TEXT("MI_Wyv_Ceramic");
				const bool bWing = Name == TEXT("MI_Wyv_Wave");
				if (!bSkin && !bWing && Name != TEXT("MI_PBR_SCHull_PolarisBlue") && Name != TEXT("MI_Wyv_Copper"))
				{
					continue;
				}
				UMaterialInstanceDynamic*& CoatMaterial = Paints.FindOrAdd(Name);
				if (!CoatMaterial)
				{
					CoatMaterial = UMaterialInstanceDynamic::Create(Surface, Hull.GetOwner());
					if (!CoatMaterial)
					{
						continue;
					}
					const FLinearColor Deep = FMath::Lerp(FLinearColor(.028f, .055f, .087f), Stripe, .38f);
					CoatMaterial->SetVectorParameterValue(TEXT("PrimaryTint"), bSkin ? Chalk : bWing ? Deep : Stripe);
				}
				Part.SetMaterial(I, CoatMaterial);
			}
		};
		Coat(Hull);
		for (const TWeakObjectPtr<UStaticMeshComponent>& Layer : Layers)
		{
			if (UStaticMeshComponent* Part = Layer.Get())
			{
				Coat(*Part);
			}
		}
	}
}

UStaticMesh* FSpaceShipExterior::ResolveHull(const FString& ObjectPath)
{
	if (UStaticMesh* Refit = ASpaceShip::ResolveWyvernRefit(FPackageName::ObjectPathToPackageName(ObjectPath)))
	{
		return Refit;
	}
	const FString Package = FPackageName::ObjectPathToPackageName(ObjectPath);
	const FString Fresh = shrike::Fresh(Package);
	return LoadObject<UStaticMesh>(nullptr, *(Fresh == Package ? ObjectPath : Fresh + TEXT(".") + FPackageName::GetShortName(Fresh)));
}

void FSpaceShipExterior::Clear()
{
	if (Landing.IsValid())
	{
		Landing->RemoveExtras();
		Landing.Reset();
	}
	LoadingLights.Reset();
	AppliedSag = 0.;
	if (Lift.IsValid())
	{
		Lift->Remove();
		Lift.Reset();
	}
	for (int32 I = Layers.Num() - 1; I >= 0; --I)
	{
		if (UStaticMeshComponent* Layer = Layers[I].Get())
		{
			Layer->DestroyComponent();
		}
	}
	Moving.Reset();
	Layers.Reset();
	Reactor.Reset();
	Model.Reset();
	LastGear = LastRamp = LastStrokeM = -1.0;
}

void FSpaceShipExterior::Build(UStaticMeshComponent& Hull, const FSpaceShipClass& Kind, const FString& Package,
	const ESpaceFaction Faction, const bool bHasPilot, const bool bLands)
{
	Clear();
	if (!Hull.GetStaticMesh() || !Package.StartsWith(TEXT("/Game/Art/Ships/V7/"))
		|| (Kind.Id != TEXT("wyvern_v7") && Kind.Id != TEXT("shrike_v7")))
	{
		return;
	}
	const auto Mount = [this, bHasPilot](UStaticMeshComponent& Parent, const FString& Source, const bool bGlass = false)
		-> UStaticMeshComponent*
	{
		const FString MeshPackage = FPackageName::ObjectPathToPackageName(Source);
		if (!FPackageName::DoesPackageExist(MeshPackage))
		{
			return nullptr;
		}
		const FString FullPath = MeshPackage + TEXT(".") + FPackageName::GetShortName(MeshPackage);
		UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *FullPath);
		if (!Mesh)
		{
			return nullptr;
		}
		UStaticMeshComponent* Layer = NewObject<UStaticMeshComponent>(Parent.GetOwner());
		Layer->SetupAttachment(&Parent);
		Layer->SetMobility(EComponentMobility::Movable);
		Layer->SetStaticMesh(Mesh);
		Layer->SetCollisionEnabled(ECollisionEnabled::NoCollision);
		Layer->SetGenerateOverlapEvents(false);
		Layer->SetCanEverAffectNavigation(false);
		Layer->SetCastShadow(!bGlass);
		if (bGlass)
		{
			// Traffic with a visible pilot gets the same tint as the playable
			// ship. Distant fighter silhouettes carry a reflective sunshield.
			// (A pane with an outer skin of its own has its tint and its reflections there.)
			const bool bSkinned = Layer->GetMaterialSlotNames().ContainsByPredicate([](const FName Slot) { return Slot.ToString().EndsWith(TEXT("_Shell"), ESearchCase::IgnoreCase); });
			if (bSkinned && bHasPilot) { Layer->RegisterComponent(); Layers.Add(Layer); return Layer; }
			for (int32 I = 0; I < Layer->GetNumMaterials(); ++I)
			{
				const UMaterialInterface* Surface = Layer->GetMaterial(I);
				if (Surface && Surface->GetName().Contains(TEXT("Glass")))
				{
					if (UMaterialInstanceDynamic* Glass = Layer->CreateDynamicMaterialInstance(I))
					{
						Glass->SetVectorParameterValue(TEXT("GlassTint"), bSkinned ? FLinearColor(.010f, .018f, .022f) : FLinearColor(.057f, .164f, .225f));
						Glass->SetScalarParameterValue(TEXT("BaseOpacity"), bSkinned ? .62f : bHasPilot ? .117f : .32f);
						Glass->SetScalarParameterValue(TEXT("FresnelOpacity"), bSkinned ? .70f : bHasPilot ? .34f : .59f);
					}
				}
			}
		}
		Layer->RegisterComponent();
		Layers.Add(Layer);
		return Layer;
	};
	FString Base = Package;
	const bool bSplit = Base.RemoveFromEnd(TEXT("_hull_static"));
	const bool bNewShrike = Hull.GetStaticMesh()->GetName().StartsWith(TEXT("SM_shrike_refit_"));
	if (!bNewShrike)
	{
		Mount(Hull, wyvern2::Glass(Base + TEXT("_glass")), true);
	}
	if (!bSplit)
	{
		PaintFlight(Hull, Layers, Faction);
		return;
	}
	const bool bRefit = Hull.GetStaticMesh()->GetName() == TEXT("SM_wyvern_v7_refit_hull_static") || Hull.GetStaticMesh()->GetName() == TEXT("SM_wyvern2_hull_static")
		|| Hull.GetStaticMesh()->GetName() == TEXT("SM_wyvern3_hull_static");
	Model = Kind.Id;
	Moving.SetNum(Kind.Parts.Num());
	for (int32 I = 0; I < Kind.Parts.Num(); ++I)
	{
		const FSpacePartSpec& Part = Kind.Parts[I];
		// Stowed fighters and long-haul traffic do not need the internal
		// legs or the telescopic mechanisms behind their sealed covers.
		if (!bLands && (Part.bAim || Part.Category == TEXT("gear_strut") || Part.Category == TEXT("ladder")))
		{
			continue;
		}
		const FString Source = shrike::Fresh(Part.Mesh);
		UStaticMeshComponent* Leaf = Mount(Hull, Source, !bNewShrike && Part.Category == TEXT("canopy"));
		if (bNewShrike && Leaf && Part.Category == TEXT("canopy"))
		{
			Mount(*Leaf, Source + TEXT("_glass"), true);
		}
		Moving[I] = Leaf;
		if (bRefit && Leaf && Part.Category == TEXT("ramp") && !wyvern2::Armoured())      // (her new ramp is one piece)
		{
			wyvern2::Repaint(Mount(*Leaf, wyvern2::Package(TEXT("ramp"))));
		}
	}
	if (bRefit)
	{
		Mount(Hull, wyvern2::Package(TEXT("spoiler_port")));
		Mount(Hull, wyvern2::Package(TEXT("spoiler_stbd")));
		wyvern2::Repaint(Mount(Hull, wyvern2::Package(TEXT("service_cover"))));
		wyvern2::Repaint(Mount(Hull, wyvern2::Package(TEXT("service_face"))));
		if (UStaticMeshComponent* Chair = Mount(Hull, wyvern2::Package(TEXT("chair"))))
		{
			Chair->SetRelativeLocation(Kind.SeatM * 100.);
		}
		if (bLands)
		{
			Landing = FSpaceWyvernLanding::Build(Kind,[this](int32 I) { return Moving[I].Get(); });
			Lift = FSpaceWyvernLift::Build(Hull, Kind.NozzlesM, Faction == ESpaceFaction::Kites);
			const auto FindLights = [this](UStaticMeshComponent& Component)
			{
				for (int32 I=0; I<Component.GetNumMaterials(); ++I)
				{
					const UMaterialInterface* MI = Component.GetMaterial(I);
					if (MI && MI->GetFName()==TEXT("MI_Wyv_Lamp"))
					{
						LoadingLights.Add(Component.CreateDynamicMaterialInstance(I));
					}
				}
			};
			FindLights(Hull);
			for (const auto& Layer : Layers)
			{
				if (Layer.IsValid() && Layer->GetStaticMesh() &&
					Layer->GetStaticMesh()->GetName()==TEXT("SM_wyvern_v7_refit_ramp")) { FindLights(*Layer.Get()); }
			}
			for (int32 I = 0; I < Hull.GetNumMaterials(); ++I)
			{
				const UMaterialInterface* Surface = Hull.GetMaterial(I);
				if (Surface && Surface->GetFName() == TEXT("MI_Wyv_Drive"))
				{
					if (Reactor.IsValid())
					{
						Hull.SetMaterial(I, Reactor.Get());
					}
					else
					{
						Reactor = Hull.CreateDynamicMaterialInstance(I);
					}
				}
			}
		}
	}
	PaintFlight(Hull, Layers, Faction);
	Pose(0.0, 0.0);
}

void FSpaceShipExterior::Contact(const AActor& Craft, const APlanetActor* Planet, const double Dt,
	const double Gear, const double Ramp, const double StrokeM, const bool bLanded, const double GapM)
{
	if (Landing.IsValid())
	{
		Landing->Deploy(Gear);
		Landing->Fit(Craft,Planet,Dt,bLanded,GapM,true,Gear>.85 && !bLanded);
	}
	Pose(Gear,Ramp,StrokeM);
}

void FSpaceShipExterior::Pose(const double Gear, const double Ramp, const double StrokeM)
{
	const double Sag = Landing.IsValid() ? Landing->RampDeg() : 0.;
	if (Moving.IsEmpty() || (Gear == LastGear && Ramp == LastRamp && StrokeM == LastStrokeM && Sag == AppliedSag))
	{
		return;
	}
	AppliedSag = Sag;
	if (Landing.IsValid()) { Landing->Deploy(Gear); }
	const FSpaceShipClass& Kind = SpaceShips::Class(Model);
	const TArray<FTransform> Poses = ASpaceShip::PartPoses(Kind, [Gear, Ramp](const FSpacePartSpec& Part)
	{
		return Part.bRamp ? Ramp : Part.Drive == TEXT("canopy") ? 1.0 : Part.Drive == TEXT("service") ? 0.0 : Gear;
	}, Sag);
	for (int32 I = 0; I < Moving.Num() && I < Poses.Num(); ++I)
	{
		if (Landing.IsValid() && Landing->Owns(I)) { continue; }
		if (UStaticMeshComponent* Layer = Moving[I].Get())
		{
			FTransform PartPose = Poses[I];
			if (StrokeM > 0.0 && Kind.Parts[I].Category == TEXT("gear_strut"))
			{
				PartPose.AddToTranslation(FVector(0., 0., StrokeM * 100.));
			}
			Layer->SetRelativeTransform(PartPose);
			if (Kind.Parts[I].Category == TEXT("gear_strut")) { Layer->SetHiddenInGame(shrike::HidesLeg(Kind.Id, Kind.Parts[I].Category, Gear)); }
		}
	}
	if (Gear != LastGear && Reactor.IsValid())
	{
		Reactor->SetScalarParameterValue(TEXT("EmissiveStrength"), static_cast<float>((1.0 - Gear) * 3510.0));
	}
	if (Ramp!=LastRamp || Gear!=LastGear)
	{
		for (const auto& Lamp : LoadingLights)
		{
			if (Lamp.IsValid())
			{
				Lamp->SetScalarParameterValue(TEXT("EmissiveStrength"),Ramp>.04 ? 1780.f : Gear>.04 ? 814.f : 185.f);
			}
		}
	}
	LastGear = Gear;
	LastRamp = Ramp;
	LastStrokeM = StrokeM;
}

