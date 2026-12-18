#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "SpaceSite.h"

namespace SpaceMedinaVista
{
	inline bool IsDistrict(int32 Id) { return Id >= 476 && Id <= 479; }
	inline bool IsShot(int32 Id) { return (Id >= 436 && Id <= 439) || IsDistrict(Id); }
	struct FLens
	{
		FVector Eye, Target;
		float Fov;
	};

	inline const FLens& View(int32 Id)
	{
		static const FLens Views[] = {
			{{104.,-70.,53.}, {44.,20.,42.}, 67.f},
			{{-144.,310.,53.}, {-208.,247.,47.}, 69.f},
			{{-76.,30.,24.}, {-117.,-15.,34.}, 67.f},
			{{-583.,-494.,181.}, {0.,0.,18.}, 76.f},
		};
		static const FLens Districts[] = {
			{{-177.1148,1.6308,26.19}, {-186.84,-8.44,22.9578}, 73.f},
			{{-147.8668,188.8032,26.34}, {-155.15,181.52,23.5801}, 79.f},
			{{-238.8209,-125.5541,21.37}, {-246.84,-129.64,18.7893}, 78.f},
			{{33.8981,60.8287,51.56}, {58.45,34.5,28.1813}, 77.f},
		};
		return IsDistrict(Id) ? Districts[Id-476] : Views[Id-436];
	}

	inline bool Verify(const ASpaceSite& Site, int32 Id, const FVector& Eye,
		const FVector& Forward, float Fov, bool bRequested, FString& Note)
	{
		const FLens& Lens = View(Id);
		const FVector At = Site.ToWorld(Lens.Eye);
		const FVector Ahead = (Site.ToWorld(Lens.Target) - At).GetSafeNormal();
		const double Drift = FVector::Dist(Eye, At);
		const bool bLens = Drift < 2. && FVector::DotProduct(Ahead, Forward) > .99999
			&& FMath::Abs(Fov - Lens.Fov) < .05f;
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		const bool bDistrict = IsDistrict(Id);
		const TCHAR* Prefix = bDistrict ? TEXT("/Game/Art/Modular/KharisRoofs/SM_krf_roof_") : TEXT("/Game/Art/Modular/KharisSkyline/SM_ksky_");
		struct FRoof
		{
			const TCHAR* Asset;
			FVector SitePosition;
			double Heading, Scale;
		};
		static const FRoof Seats[] = {
			{TEXT("SM_krf_roof_sail"), {-186.84,-8.44,18.89}, 258., 1.12},
			{TEXT("SM_krf_roof_still"), {-155.15,181.52,21.04}, 168., 1.14},
			{TEXT("SM_krf_roof_furnace"), {-246.84,-129.64,14.97}, 250., 1.12},
			{TEXT("SM_krf_roof_vault"), {58.45,34.5,20.56}, 90., 1.12},
		};
		TSet<FName> Live, Headers;
		int32 Framing=0, ContactChecks=0;
		int32 Count = 0;
		int32 Matched = 0;
		for (auto* Batch : Batches)
		{
			if (!IsValid(Batch) || !Batch->GetStaticMesh()) { continue; }
			const UStaticMesh* Asset = Batch->GetStaticMesh();
			const bool bSupport = bDistrict && Asset->GetPathName().StartsWith(TEXT("/Game/Art/Modular/KharisEaves/SM_ke01_roof_"));
			if (!bSupport && !Asset->GetPathName().StartsWith(Prefix)) { continue; }
			if ((bDistrict && !Batch->HasValidNaniteData()) || !Batch->IsRegistered() || !Batch->IsVisible() || !Batch->GetInstanceCount()
				|| Batch->GetCollisionEnabled() == ECollisionEnabled::NoCollision || Batch->GetNumMaterials() == 0)
			{
				return false;
			}
			for (int32 K = 0; K < Batch->GetNumMaterials(); ++K)
			{
				if (!Batch->GetMaterial(K)) { return false; }
			}
			const FString Key = Asset->GetName();
			if (bSupport)
			{
				Headers.Add(Asset->GetFName());
				Framing+=Batch->GetInstanceCount();
				// Trace the installed collision at a model of each size. A
				// trace on the component can't succeed on a neighbouring wall.
				FCollisionQueryParams Query(FName(TEXT("MedinaHeader")), false);
				FTransform Pose;
				if (!Batch->GetInstanceTransform(0, Pose, true) || Pose.ContainsNaN()
					|| !Pose.GetScale3D().Equals(FVector::OneVector, .001)
					|| Batch->GetCollisionResponseToChannel(ECC_Pawn)!=ECR_Block) { return false; }
				for (const double X : {-120., 0., 120.})
				{
					FHitResult Hit;
					const FVector Centre=Pose.TransformPosition(FVector(X,29.,0.));
					const FVector Up=Pose.GetUnitAxis(EAxis::Z);
					if (!Batch->LineTraceComponent(Hit,Centre+Up*11.,Centre-Up*16.,Query)
						|| Hit.ImpactNormal.Dot(Up)<.98 || FVector::Dist(Centre, Hit.ImpactPoint)>2.) { return false; }
				}
				++ContactChecks;
				continue;
			}
			const FVector* Seat = nullptr;
			const FVector Port(46.,20.,30.31), Guild(-209.2,247.09,32.17), Market(-113.96,-11.87,25.14);
			if (Key == TEXT("SM_ksky_dockmaster")) { Seat = &Port; }
			else if (Key == TEXT("SM_ksky_cistern")) { Seat = &Guild; }
			else if (Key == TEXT("SM_ksky_bazaar")) { Seat = &Market; }
			for (int32 J = 0; J < Batch->GetInstanceCount(); ++J)
			{
				FTransform Pose;
				if (!Batch->GetInstanceTransform(J, Pose, true) || Pose.ContainsNaN()) { return false; }
				++Count;
				if (bDistrict)
				{
					const FVector Size = Pose.GetScale3D();
					if (Size.X < .98 || Size.X > 1.29 || !Size.Equals(FVector(Size.X), .001)) { return false; }
					for (const FRoof& Roof : Seats)
					{
						if (Key != Roof.Asset || FVector::Dist(Pose.GetLocation(),Site.ToWorld(Roof.SitePosition)) >= 2.) { continue; }
						const double Angle = FMath::DegreesToRadians(Roof.Heading);
						const FVector Axis = Site.ToWorldDirection(FVector(FMath::Cos(Angle),FMath::Sin(Angle),0.));
						if (FVector::DotProduct(Pose.GetUnitAxis(EAxis::X),Axis) < .99999 || FMath::Abs(Size.X-Roof.Scale) > .001) { return false; }
						++Matched;
					}
				}
				else
				{
					if (!Pose.GetScale3D().Equals(FVector::OneVector,.001)) { return false; }
					if (Seat && FVector::Dist(Pose.GetLocation(), Site.ToWorld(*Seat)) < 2.) { ++Matched; }
				}
			}
			Live.Add(Asset->GetFName());
		}
		if (bDistrict)
		{
			const bool bKit = bRequested ? Live.Num() == 14 && Count == 2644 && Matched == 4 : Live.IsEmpty() && !Count;
			const bool bEaves = FParse::Param(FCommandLine::Get(), TEXT("KharisEaves"))
				? Headers.Num()==24 && Framing==2797 && ContactChecks>=24 : !Framing;
			const bool bPassed = bKit && bLens && bEaves;
			Note = FString::Printf(TEXT("roof_fit=%d enabled=%d models=%d roofs=%d seated=%d frames=%d support_kits=%d contacts=%d fov=%.1f drift_cm=%.3f"),
				bPassed, bRequested, Live.Num(), Count, Matched, Framing, Headers.Num(), ContactChecks*3, Fov, Drift);
			return bPassed;
		}
		const bool bParts = bRequested ? Live.Num() == 10 && Count == 109 && Matched == 3
			: Live.IsEmpty() && !Count;
		const bool bPass = bLens && bParts;
		Note = FString::Printf(TEXT("vista=%d skyline=%d models=%d roofs=%d towers=%d fov=%.1f drift_cm=%.3f"),
			bPass, bRequested, Live.Num(), Count, Matched, Fov, Drift);
		return bPass;
	}
}
