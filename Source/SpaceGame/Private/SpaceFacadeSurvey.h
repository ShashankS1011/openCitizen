#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "SpaceFacadeKit.h"
#include "SpaceSite.h"

namespace SpaceFacadeSurvey
{
	inline bool IsShot(int32 Id) { return Id >= 488 && Id <= 491; }
	struct FLens
	{
		FVector Eye, Target, Feet;
		float Fov;
	};

	inline const FLens& View(int32 Id)
	{
		// Surveyed in site metres. The walker stands on clear paving just
		// behind the camera so the same interior and stairs stream either way.
		static const FLens Views[] = {
			{{28.90303, -88.8755, 8.906654}, {37.95655, -80.77182, 11.68964},
				{27.744381, -89.912591, 7.174698}, 78.f},
			{{79.04443, -180.99236, 5.235118}, {75.75493, -174.784, 5.8594},
				{80.65703, -181.14174, 3.512566}, 81.f},
			{{-72.427, 175.45977, 15.503008}, {-71.19265, 180.03281, 16.03712},
				{-72.832222, 173.958497, 13.771241}, 78.f},
			{{86.71747, 50.48093, 12.917562}, {91.48369, 47.82936, 13.43712},
				{85.3586, 51.236904, 11.194992}, 77.f},
		};
		return Views[Id-488];
	}

	inline bool Verify(const ASpaceSite& Site, int32 Id, const FVector& Eye, const FVector& Forward,
		float Fov, bool bRequested, FString& Note)
	{
		const FLens& Lens = View(Id);
		const FVector At = Site.ToWorld(Lens.Eye);
		const FVector Ahead = (Site.ToWorld(Lens.Target) - At).GetSafeNormal();
		const double Drift = FVector::Dist(Eye, At);
		const bool bLens = Drift < 2. && FVector::DotProduct(Ahead, Forward) > .99999
			&& FMath::Abs(Fov - Lens.Fov) < .05f;
		// One principal fitting at each camera. Check also the opposite
		// tea counter, a hanging shoe, glass trim and nonstandard scales.
		struct FSeat { const TCHAR* Name; FVector Position; double Yaw, Scale; };
		const FSeat Seats[] = {
			{TEXT("SM_kc01_lapis"), {37.66, -83.50672, 7.74}, 270.0, 0.88},
			{TEXT("SM_kc01_resin"), {75.7, -174.54, 4.464}, 0.0, 0.88},
			{TEXT("SM_kc01_samovar"), {-71.588078, 180.411008, 14.204}, 14.0, 0.88},
			{TEXT("SM_kc01_bolts"), {92.06, 48.33856, 11.424}, 270.0, 0.88},
			{TEXT("SM_kc01_shoe"), {38.02608, -86.24, 10.952}, 0.0, 0.88},
			{TEXT("SM_kc01_arcade"), {-60.66225, 186.432331, 14.234}, 284.0, 0.88},
			{TEXT("SM_kc01_fin_left"), {78.17896, -174.54, 7.28}, 0.0, 0.88},
			{TEXT("SM_kc01_bypass"), {-14.8, -185.65528, 3.085}, 90.0, 0.92},
			{TEXT("SM_kc01_corner"), {147.600831, 295.661922, 14.654}, 104.0, 0.92},
			{TEXT("SM_kc01_track"), {32.1, 11.14912, 9.128}, 90.0, 0.96},
		};
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		TSet<FName> Live, Seated;
		int32 Count = 0, Bodies = 0;
		for (auto* Batch : Batches)
		{
			if (!IsValid(Batch) || !Batch->GetStaticMesh()) { continue; }
			const UStaticMesh* Mesh = Batch->GetStaticMesh();
			if (!Mesh->GetPathName().StartsWith(TEXT("/Game/Art/Modular/KharisFacades/SM_kc01_"))) { continue; }
			const FString Key = Mesh->GetName();
			const bool bBody = SpaceFacadeKit::HasBody(Key);
			const bool bSolid = Batch->GetCollisionEnabled() != ECollisionEnabled::NoCollision;
			if (!Batch->IsRegistered() || !Batch->IsVisible() || !Batch->HasValidNaniteData()
				|| bBody != bSolid || Batch->GetNumMaterials() < 1 || !Batch->GetInstanceCount()) { return false; }
			for (int32 K = 0; K < Batch->GetNumMaterials(); ++K)
			{
				if (!Batch->GetMaterial(K)) { return false; }
			}
			Live.Add(Mesh->GetFName());
			Count += Batch->GetInstanceCount();
			if (bBody) { Bodies += Batch->GetInstanceCount(); }
			for (const FSeat& Seat : Seats)
			{
				if (Key != Seat.Name) { continue; }
				const FVector Anchor = Site.ToWorld(Seat.Position);
				const double Angle = FMath::DegreesToRadians(Seat.Yaw);
				const FVector Right = Site.ToWorldDirection(FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.));
				for (int32 J = 0; J < Batch->GetInstanceCount(); ++J)
				{
					FTransform Pose;
					if (!Batch->GetInstanceTransform(J, Pose, true) || Pose.ContainsNaN()) { return false; }
					if (FVector::Dist(Pose.GetLocation(), Anchor) > 2.) { continue; }
					if (!Pose.GetScale3D().Equals(FVector(Seat.Scale), .001)
						|| FVector::DotProduct(Pose.GetUnitAxis(EAxis::X), Right) < .99998) { return false; }
					Seated.Add(Mesh->GetFName());
				}
			}
		}
		const bool bKit = bRequested ? Live.Num() == SpaceFacadeKit::Models && Count == SpaceFacadeKit::Count
			&& Bodies == SpaceFacadeKit::SolidCount && Seated.Num() == static_cast<int32>(UE_ARRAY_COUNT(Seats))
			: Live.IsEmpty() && Count == 0;
		const bool bPass = bLens && bKit;
		Note = FString::Printf(TEXT("facades_ok=%d enabled=%d models=%d fittings=%d solid=%d seated=%d fov=%.1f drift_cm=%.3f"),
			bPass, bRequested, Live.Num(), Count, Bodies, Seated.Num(), Fov, Drift);
		return bPass;
	}
}
