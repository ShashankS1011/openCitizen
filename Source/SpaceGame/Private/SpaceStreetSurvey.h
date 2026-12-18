#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "SpaceSite.h"

namespace SpaceStreetSurvey
{
	inline bool IsShot(int32 Id) { return Id >= 452 && Id <= 455; }
	struct FLens
	{
		FVector Eye, Target;
		float Fov;
	};

	inline const FLens& View(int32 Id)
	{
		// Surveyed eye positions and targets in right-handed site metres.
		static const FLens Views[] = {
			{{-194.960, 6.478, 10.053}, {-190.137, 6.035, 10.343}, 70.f},
			{{2.135, 191.348, 19.196}, {5.899, 190.807, 20.317}, 81.f},
			{{-9.710, 191.669, 19.199}, {-7.917, 193.526, 19.183}, 78.f},
			{{3.565, 186.716, 15.427}, {-.832, 187.844, 15.583}, 78.f},
		};
		return Views[Id-452];
	}

	inline bool Verify(const ASpaceSite& Site, int32 Id, const FVector& Eye, const FVector& Forward,
		float Fov, bool bRequested, FString& Note)
	{
		const FLens& Lens = View(Id);
		const FVector At = Site.ToWorld(Lens.Eye);
		const FVector Ahead = (Site.ToWorld(Lens.Target)-At).GetSafeNormal();
		const double Drift = FVector::Dist(Eye, At);
		const bool bLens = Drift < 2. && FVector::DotProduct(Ahead, Forward) > .99999
			&& FMath::Abs(Fov - Lens.Fov) < .05f;
		// Check both a tilted arm with its wall bearing and attachments
		// mounted on non-unit posts. The first four mark the four lenses.
		struct FSeat { const TCHAR* Name; FVector At; double Yaw, Pitch, Scale; };
		const FSeat Seats[] = {
			{TEXT("SM_kt01_madder"), {-190.23,4.50,8.41}, 78.,0.,1.18},
			{TEXT("SM_kt01_span"), {5.657,191.191,17.56}, 14.,0.,.9455},
			{TEXT("SM_kt01_winding"), {-7.65,193.45,17.53}, 104.,0.,1.},
			{TEXT("SM_kt01_rain"), {-.38,189.08,13.93}, 194.,0.,1.},
			{TEXT("SM_kt01_outrigger"), {-192.646664,9.371115,13.4496}, 29.02,12.,.8711217},
			{TEXT("SM_kt01_iris"), {48.505,199.728,17.683}, 14.,0.,.88},
			{TEXT("SM_kt01_basin"), {42.474,199.113,17.687}, 194.,0.,1.},
		};
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		TSet<FName> Live;
		TSet<FName> Seated;
		int32 Count = 0;
		for (auto* Batch : Batches)
		{
			if (!IsValid(Batch) || !Batch->GetStaticMesh()) { continue; }
			const UStaticMesh* Mesh = Batch->GetStaticMesh();
			if (!Mesh->GetPathName().StartsWith(TEXT("/Game/Art/Modular/KharisStreet/SM_kt01_"))) { continue; }
			if (!Batch->IsRegistered() || !Batch->IsVisible() || !Batch->HasValidNaniteData()
				|| Batch->GetCollisionEnabled() != ECollisionEnabled::NoCollision || Batch->GetNumMaterials() < 1
				|| !Batch->GetInstanceCount()) { return false; }
			for (int32 K = 0; K < Batch->GetNumMaterials(); ++K)
			{
				if (!Batch->GetMaterial(K)) { return false; }
			}
			Live.Add(Mesh->GetFName());
			const FString Key = Mesh->GetName();
			const FSeat* Match = nullptr;
			for (const FSeat& Seat : Seats)
			{
				if (Key == Seat.Name) { Match = &Seat; break; }
			}
			for (int32 K = 0; K < Batch->GetInstanceCount(); ++K)
			{
				FTransform Pose;
				if (!Batch->GetInstanceTransform(K, Pose, true) || Pose.ContainsNaN()) { return false; }
				++Count;
				if (!Match || FVector::Dist(Pose.GetLocation(), Site.ToWorld(Match->At)) > 2.) { continue; }
				const double A = FMath::DegreesToRadians(Match->Yaw);
				const double P = FMath::DegreesToRadians(Match->Pitch);
				const FVector X(FMath::Cos(A)*FMath::Cos(P), FMath::Sin(A)*FMath::Cos(P), -FMath::Sin(P));
				if (!Pose.GetScale3D().Equals(FVector(Match->Scale), .001)
					|| FVector::DotProduct(Pose.GetUnitAxis(EAxis::X), Site.ToWorldDirection(X)) < .99998)
				{
					return false;
				}
				Seated.Add(Mesh->GetFName());
			}
		}
		const bool bParts = bRequested ? Live.Num() == 24 && Count == 2304 && Seated.Num() == static_cast<int32>(UE_ARRAY_COUNT(Seats))
			: Live.IsEmpty() && !Count;
		const bool bPass = bLens && bParts;
		Note = FString::Printf(TEXT("street_ok=%d enabled=%d models=%d fittings=%d seated=%d fov=%.1f drift_cm=%.3f"),
			bPass, bRequested, Live.Num(), Count, Seated.Num(), Fov, Drift);
		return bPass;
	}
}
