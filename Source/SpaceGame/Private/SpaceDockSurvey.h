#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/World.h"
#include "SpaceMeridianDecks.h"
#include "SpaceSite.h"

namespace SpaceDockSurvey
{
	struct FPad
	{
		int32 Tile;
		FVector Point;
		double Yaw;
		double Half;

		FVector At(FVector P) const
		{
			return Point + P.RotateAngleAxis(Yaw,FVector::UpVector);
		}
	};

	// Positions in the native harbour survey, independent of either mesh.
	inline const FPad Pads[] = {
		{17,{213.273,214.470,6.360},6.160,32.},
		{10,{-1503.683,-264.485,5.185},19.937,23.},
		{20,{1211.832,-163.230,4.360},-29.510,28.},
		{14,{-693.922,-37.845,6.000},13.550,22.},
		{6,{-2376.046,-655.150,4.640},25.740,26.},
		{24,{2326.297,-700.972,4.625},9.602,28.},
		{6,{-2180.113,-564.012,4.715},21.125,22.},
		{2,{-3307.715,-603.689,4.580},-29.896,22.},
		{28,{3148.638,-283.038,5.445},-68.906,26.}
	};

	struct FView
	{
		FVector Stand, Eye, Target;
		float Fov;
	};

	inline bool IsShot(int32 Id) { return Id >= 456 && Id <= 459; }

	inline FView View(int32 Id)
	{
		const auto& Crown = Pads[0];
		const auto& Spice = Pads[3];
		const auto& Outer = Pads[7];
		if (Id == 456)
		{
			return {Crown.At({-12.,34.,0.}), Crown.At({8.,-56.,47.}), Crown.At({0.,2.,0.}), 77.f};
		}
		if (Id == 457)
		{
			return {Crown.At({-6.32,35.69,0.}), Crown.At({-6.32,35.69,1.65}),
				Crown.At({-12.5,34.04,-1.6}), 77.f};
		}
		if (Id == 458)
		{
			return {Spice.At({-7.6,-6.2,0.}), Spice.At({-7.6,-6.2,1.66}), Spice.At({-.8,-.6,-1.23}), 82.f};
		}
		return {Outer.At({-4.7,-24.3,0.}), Outer.At({-4.7,-24.3,1.66}),
			Outer.At({.8,-2.62,.55}), 74.f};
	}

	inline bool Verify(const ASpaceSite& Site, int32 Id, const FVector& Eye, const FVector& Ahead,
		float Fov, bool bRequested, FString& Note)
	{
		using namespace SpaceMeridianDecks;
		const FView Lens = View(Id);
		const double Drift = FVector::Dist(Eye, Site.ToWorld(Lens.Eye));
		const bool bLens = Drift<2. && FMath::Abs(Fov-Lens.Fov)<.05f &&
			Ahead.Dot((Site.ToWorld(Lens.Target)-Site.ToWorld(Lens.Eye)).GetSafeNormal())>.99999;
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		bool bGuest = Site.TernHouse()!=nullptr;
		int32 Active=0, Hits=0, Total=0;
		double MaxError=0.;
		FCollisionQueryParams Query(FName(TEXT("DockSurvey")),true);
		for (const auto& Pad : Pads)
		{
			const FString Path = Address(Pad.Tile,bGuest,bRequested,RibbonsRequested());
			const auto* const* Match=Batches.FindByPredicate([&Path](const auto* Batch) {
				return Batch && Batch->IsRegistered() && Batch->IsVisible() && Batch->GetInstanceCount()==1 &&
					Batch->GetStaticMesh() && Batch->GetStaticMesh()->GetPathName()==Path;
			});
			if (Match && (*Match)->GetNumMaterials()>=25) { ++Active; }
			for (const FVector& Point : {FVector(1.67,.51,0.), FVector(-Pad.Half*.6,-.8,0.),
				FVector(3.25,Pad.Half-2.25,0.), FVector(-6.24,Pad.Half+3.29,0.),
				FVector(Pad.Half+4.64,-2.13,0.)})
			{
				++Total;
				const FVector Ground = Site.ToWorld(Pad.At(Point));
				const FVector Up = Site.GetActorUpVector();
				FHitResult Hit;
				if (Site.GetWorld()->LineTraceSingleByChannel(Hit,Ground+Up*31.,Ground-Up*28.,ECC_Visibility,Query)
					&& Match && Hit.GetComponent()==*Match && Hit.ImpactNormal.Dot(Up)>.999)
				{
					++Hits;
					MaxError = FMath::Max(MaxError,FVector::Dist(Ground,Hit.ImpactPoint));
				}
			}
		}
		const bool bOk = bLens && Active==UE_ARRAY_COUNT(Pads) && Hits==Total && MaxError<1.;
		Note += FString::Printf(TEXT(" dock_ok=%d plating=%d tern=%d pads=%d floor=%d/%d error_cm=%.3f drift_cm=%.3f"),
			bOk,bRequested,bGuest,Active,Hits,Total,MaxError,Drift);
		return bOk;
	}
}
