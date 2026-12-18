#pragma once

#include "SpaceDockSurvey.h"

// Standing cameras on the unmodified floors. The powered readers and
// destinations must exist independently of the labels in the visual mesh.
namespace SpaceConcourseSurvey
{
	using FView = SpaceDockSurvey::FView;
	inline bool IsShot(int32 Id) { return Id>=472 && Id<=475; }

	inline FView View(int32 Id)
	{
		auto Place = [](FVector Base, double Yaw, FVector Feet, FVector Aim, float Angle)
		{
			const FVector P = Base + Feet.RotateAngleAxis(Yaw,FVector::UpVector);
			return FView{P, P + FVector(0.,0.,1.626), Base + Aim.RotateAngleAxis(Yaw,FVector::UpVector),Angle};
		};
		switch (Id)
		{
		case 472: return Place({18.66,438.116,7.50},358.17,{-1.64,-7.75,-2.36},{0.,0.,3.24},75.f);
		case 473: return Place({18.44,443.766,7.50},358.17,{.737,-2.26,0.},{-.197,0.,1.849},81.f);
		case 474: return Place({560.43,550.046,8.22},78.77,{.46,-3.76,.016},{.318,0.,1.731},92.f);
		default:  return Place({195.20,251.455,6.36},6.16,{-.676,-2.432,0.},{.582,0.,1.671},78.f);
		}
	}

	inline bool Verify(const ASpaceSite& Site, const AActor* Visitor, int32 Id,
		const FVector& Eye, const FVector& Ahead, float Fov, FString& Note)
	{
		using namespace SpaceMeridianDecks;
		const FView Lens = View(Id);
		const double Drift = FVector::Distance(Eye,Site.ToWorld(Lens.Eye));
		const FVector Aim = Site.ToWorld(Lens.Target);
		const bool bLens = Drift<2. && FMath::Abs(Fov-Lens.Fov)<.05f && Ahead.Dot((Aim-Eye).GetSafeNormal())>.99999;
		const bool bGuest = Site.TernHouse()!=nullptr;
		const bool bRibbons = RibbonsRequested();
		TArray<UHierarchicalInstancedStaticMeshComponent*> Streets;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Streets);
		int32 Count = 0;
		for (const int32 Tile : Galleries)
		{
			const FString Path = Address(Tile,bGuest,Requested() && (Tile==14 || Tile==17),bRibbons);
			const auto* const* Part = Streets.FindByPredicate([&](const auto* Component) {
				return Component && Component->IsRegistered() && Component->IsVisible() && Component->GetInstanceCount()==1
					&& Component->GetStaticMesh() && Component->GetStaticMesh()->GetPathName()==Path;
			});
			if (!Part || (*Part)->GetNumMaterials()<18) { continue; }
			bool bAll = true;
			for (int32 I=0; I<(*Part)->GetNumMaterials(); ++I)
			{
				if (!(*Part)->GetMaterial(I)) { bAll=false; break; }
			}
			Count+=bAll;
		}

		const FVector Pier{191.729,246.342,6.36};
		const bool bReaders = Site.HasMeridianTransfer({18.44,443.766,8.52},Pier)
			&& Site.HasMeridianTransfer({560.43,550.046,9.32},Pier)
			&& Site.HasMeridianTransfer({195.20,251.455,7.74},{18.399,442.487,7.51});
		const FVector Up = Site.GetActorUpVector();
		const FVector Stand = Site.ToWorld(Lens.Stand);
		FCollisionQueryParams Query(FName(TEXT("ConcourseRead")),true,Visitor);
		FHitResult Hit;
		const bool bContact = Site.GetWorld()->LineTraceSingleByChannel(Hit,Stand+Up*24.,Stand-Up*24.,ECC_Visibility,Query);
		const double Error = bContact ? FVector::Dist(Hit.ImpactPoint,Stand) : -1.;
		const bool bFloor = bContact && Hit.ImpactNormal.Dot(Up)>.92 && Error<6.;
		const bool bClear = !Site.GetWorld()->LineTraceTestByChannel(Eye,Aim-(Aim-Eye).GetSafeNormal()*32.,ECC_Visibility,Query);
		const bool bOk = bFloor && bClear && bLens && bReaders && Count==UE_ARRAY_COUNT(Galleries);
		Note+=FString::Printf(TEXT(" station_fit=%d headers=%d tiles=%d tern=%d readers=%d floor=%d err_cm=%.3f sight=%d lens=%d drift_cm=%.3f"),
			bOk,bRibbons,Count,bGuest,bReaders,bFloor,Error,bClear,bLens,Drift);
		return bOk;
	}
}
