#pragma once

#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "SpaceSite.h"

namespace SpaceTypeSurvey
{
	inline bool IsShot(int32 Id) { return Id >= 500 && Id <= 503; }
	struct FLens
	{
		FVector Eye, Target, Feet;
		float Fov;
	};

	inline const FLens& View(int32 Id)
	{
		// All four marks were surveyed on the same paving with both kits.
		static const FLens Views[] = {
			{{4.466508, 192.451239, 19.209}, {3.539153, 189.92897, 19.825},
				{5.452889, 193.514148, 17.555247}, 69.0f},
			{{1.046314, 190.221589, 19.2}, {2.442987, 189.311439, 19.373},
				{-0.074674, 190.952088, 17.482798}, 71.0f},
			{{56.791, 204.198, 19.402}, {54.515, 206.135, 20.748},
				{58.303562, 204.381426, 17.694114}, 64.0f},
			{{54.752, 209.383, 19.417}, {57.957, 209.791, 19.531},
				{53.424712, 209.214035, 17.687611}, 75.0f},
		};
		return Views[Id - 500];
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

		// Count all permanent assemblies on the street. The separately
		// streamed room props are ordinary static mesh components.
		struct FPair { FName Stock, Type; int32 Expected; int32 Count = 0; };
		FPair Pairs[] = {
			{TEXT("SM_mkst_street_food_synth_cart_3m"), TEXT("SM_ky01_cart"), 64},
			{TEXT("SM_pp01_cart_0"), TEXT("SM_ky01_tea"), 22},
			{TEXT("SM_pp01_cart_1"), TEXT("SM_ky01_oven"), 21},
			{TEXT("SM_pp01_cart_2"), TEXT("SM_ky01_oasis"), 21},
			{TEXT("SM_sh2_multilayer_catenary_canopy_8m"), TEXT("SM_ky01_crossing"), 211},
			{TEXT("SM_fs_market_stall_4m"), TEXT("SM_ky01_stand"), 307},
			{TEXT("SM_kh01_scales"), TEXT("SM_ky01_dates"), 19},
			{TEXT("SM_sh2_bazaar_salvage_stall_4m"), TEXT("SM_ky01_salvage"), 175},
			{TEXT("SM_sh2_holo_banner_pylon"), TEXT("SM_ky01_pylon"), 18},
			{TEXT("SM_mkf_street_kiosk_counter_4m"), TEXT("SM_ky01_kiosk"), 28},
			{TEXT("SM_mku_worn_holo_menu_board_2m"), TEXT("SM_ky01_rates"), 298},
			{TEXT("SM_rh01_clay"), TEXT("SM_ky01_clay"), 1},
			{TEXT("SM_rh01_clock"), TEXT("SM_ky01_clock"), 1},
			{TEXT("SM_rh01_crown"), TEXT("SM_ky01_crown"), 1},
			{TEXT("SM_rh01_desk"), TEXT("SM_ky01_desk"), 1},
			{TEXT("SM_rh01_diverter"), TEXT("SM_ky01_diverter"), 1},
			{TEXT("SM_rh01_ink"), TEXT("SM_ky01_ink"), 1},
			{TEXT("SM_rh01_loom"), TEXT("SM_ky01_loom"), 1},
			{TEXT("SM_rh01_press"), TEXT("SM_ky01_press"), 1},
			{TEXT("SM_rh01_register"), TEXT("SM_ky01_register"), 1},
			{TEXT("SM_rh01_sherbet"), TEXT("SM_ky01_sherbet"), 1},
			{TEXT("SM_rh01_shop"), TEXT("SM_ky01_shop"), 1},
			{TEXT("SM_rh01_stair"), TEXT("SM_ky01_stair"), 1},
			{TEXT("SM_rh01_taps"), TEXT("SM_ky01_taps"), 1},
			{TEXT("SM_rh01_wash"), TEXT("SM_ky01_wash"), 1},
		};
		TArray<UHierarchicalInstancedStaticMeshComponent*> Batches;
		Site.GetComponents<UHierarchicalInstancedStaticMeshComponent>(Batches);
		int32 Wrong = 0, Seated = 0;
		bool bComplete = true;
		for (auto* Batch : Batches)
		{
			if (!IsValid(Batch) || !Batch->GetStaticMesh()) { continue; }
			const UStaticMesh* Mesh = Batch->GetStaticMesh();
			const FName Key = Mesh->GetFName();
			for (FPair& Pair : Pairs)
			{
				if (Key != Pair.Stock && Key != Pair.Type) { continue; }
				if ((Key == Pair.Type) != bRequested)
				{
					Wrong += Batch->GetInstanceCount();
					break;
				}
				Pair.Count += Batch->GetInstanceCount();
				if (!Batch->IsRegistered() || !Batch->IsVisible() || Batch->GetNumMaterials() < 1
					|| (bRequested && !Mesh->HasValidNaniteData())) { bComplete = false; }
				for (int32 K = 0; K < Batch->GetNumMaterials(); ++K)
				{
					if (!Batch->GetMaterial(K)) { bComplete = false; }
				}
				// Inspect both halves of the actual cart in 500 and 501, plus
				// the original wall and service desk in the Guild storey.
				const bool bCart = Pair.Type == TEXT("SM_ky01_cart") || Pair.Type == TEXT("SM_ky01_oasis");
				if (bCart || Pair.Type == TEXT("SM_ky01_register") || Pair.Type == TEXT("SM_ky01_desk"))
				{
					const FVector Local = bCart ? FVector(3.686, 189.34, 17.597) : FVector(54.447, 208.934, 17.69);
					const FVector Anchor = Site.ToWorld(Local);
					const double Angle = FMath::DegreesToRadians(bCart ? 194. : 14.);
					const FVector Right = Site.ToWorldDirection(FVector(FMath::Cos(Angle), FMath::Sin(Angle), 0.));
					for (int32 J = 0; J < Batch->GetInstanceCount(); ++J)
					{
						FTransform Pose;
						if (!Batch->GetInstanceTransform(J, Pose, true) || Pose.ContainsNaN()) { return false; }
						if (FVector::Dist(Pose.GetLocation(), Anchor) > 2.) { continue; }
						if (!Pose.GetScale3D().Equals(FVector::OneVector, .001)
							|| FVector::DotProduct(Pose.GetUnitAxis(EAxis::X), Right) < .99998) { return false; }
						++Seated;
					}
				}
				break;
			}
		}
		int32 Fitted = 0, Occupied = 0;
		for (const FPair& Pair : Pairs)
		{
			if (Pair.Count == Pair.Expected) { ++Fitted; }
			Occupied += Pair.Count;
		}
		const bool bPass = bLens && bComplete && Seated == 4 && Wrong == 0
			&& Fitted == static_cast<int32>(UE_ARRAY_COUNT(Pairs));
		Note = FString::Printf(TEXT("type_ok=%d enabled=%d models=%d instances=%d wrong=%d seated=%d fov=%.1f drift_cm=%.3f"),
			bPass, bRequested, Fitted, Occupied, Wrong, Seated, Fov, Drift);
		return bPass;
	}
}
