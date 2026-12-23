#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"

/**
 * Stalls, lockers, booths, benches and cafe tables along a town's streets have a front, and it belongs to the street. The plans of the
 * towns took the wrong side of the models for it: of 204 pieces 177 stood with their back to the walk they line. Whatever does so is
 * turned about its own middle as it is set down, in these three towns and nowhere else, until their plans are written the right way.
 * Tools/qa/check_street_fronts.py measures the room before each and says which had better stay. -PriorFronts leaves them as planned.
 */
struct FSpaceStreetFronts
{
	static bool In(const FString& Site)
	{
		static const TCHAR* Towns[] = {TEXT("arden_town_valehaven"), TEXT("arden_town_ironcreek"), TEXT("arden_town_saltreach")};
		for (const TCHAR* Each : Towns) { if (Site == Each) { return true; } }
		return false;
	}

	/** All of these have their front on their own +Y. */
	static bool Has(const FString& Block)
	{
		static const TCHAR* Known[] = {TEXT("mkst_parcel_drop_locker_bank_4m"), TEXT("mkst_cafe_bistro_patio_set_3m"), TEXT("mkst_street_food_synth_cart_3m"),
			TEXT("mkf_street_kiosk_counter_4m"), TEXT("mkst_public_comm_booth_pod_3m"), TEXT("mkf_civic_planter_bench_4m")};
		for (const TCHAR* Each : Known) { if (Block.Contains(Each)) { return true; } }
		return false;
	}

	template <typename F> void Learn(const FString& Site, const FJsonObject& Plan, F&& ToLocal)
	{
		// Turned, these would have a wall or a neighbour before them (metres, as in the plan).
		struct FStays { const TCHAR* Town; double X, Y; };
		static const FStays Stays[] = {
			{TEXT("arden_town_valehaven"), -21.4, 12.7}, // civic_planter_bench_4m: 2 cm clear before it: cdi_interior_tech_market_shop_16m
			{TEXT("arden_town_valehaven"), -42.1, -23.0}, // public_comm_booth_pod_3m: 2 cm clear before it: ard_field_supply_depot_16m
			{TEXT("arden_town_valehaven"), 22.0, 49.2}, // street_kiosk_counter_4m: 2 cm clear before it: mkf_civic_planter_bench_4m
			{TEXT("arden_town_valehaven"), 12.0, -38.8}, // street_kiosk_counter_4m: 2 cm clear before it: mkf_civic_planter_bench_4m
			{TEXT("arden_town_valehaven"), 22.0, -38.0}, // street_food_synth_cart_3m: 2 cm clear before it: mkst_public_comm_booth_pod_3m
			{TEXT("arden_town_valehaven"), -1.8, -22.0}, // street_kiosk_counter_4m: 13 cm clear before it: mkst_public_comm_booth_pod_3m
			{TEXT("arden_town_valehaven"), -24.7, -6.8}, // street_food_synth_cart_3m: queue off the paving
			{TEXT("arden_town_valehaven"), -2.6, -12.5}, // street_food_synth_cart_3m: 34 cm clear before it: mkst_low_path_bollard_cluster_4m
			{TEXT("arden_town_valehaven"), -28.0, 38.0}, // civic_planter_bench_4m: 35 cm clear before it: mkf_civic_planter_bench_4m
			{TEXT("arden_town_valehaven"), 47.8, 30.0}, // street_kiosk_counter_4m: 38 cm clear before it: mkst_neighborhood_holo_map_kiosk_3m
			{TEXT("arden_town_valehaven"), 38.0, 40.1}, // civic_planter_bench_4m: 34 cm into its neighbour
			{TEXT("arden_town_valehaven"), -14.2, -60.0}, // street_food_synth_cart_3m: 50 cm clear before it: mkst_street_food_synth_cart_3m
			{TEXT("arden_town_valehaven"), 2.0, 38.0}, // street_food_synth_cart_3m: queue off the paving
			{TEXT("arden_town_valehaven"), 61.0, -6.2}, // civic_planter_bench_4m: 55 cm clear before it: mkf_civic_planter_bench_4m
			{TEXT("arden_town_valehaven"), 21.0, 47.9}, // civic_planter_bench_4m: 25 cm into its neighbour
			{TEXT("arden_town_valehaven"), 12.5, -40.1}, // civic_planter_bench_4m: 25 cm into its neighbour
			{TEXT("arden_town_valehaven"), -21.1, -76.5}, // street_food_synth_cart_3m: 75 cm clear before it: cdi2_interior_ship_parts_garage_20m
			{TEXT("arden_town_ironcreek"), 58.5, 10.2}, // street_food_synth_cart_3m: queue off the paving
			{TEXT("arden_town_ironcreek"), 37.8, 6.2}, // civic_planter_bench_4m: queue off the paving
			{TEXT("arden_town_ironcreek"), 81.5, 12.2}, // civic_planter_bench_4m: 19 cm into its neighbour
		};
		if (!In(Site)) { return; }
		static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorFronts"));
		const TArray<TSharedPtr<FJsonValue>>* Walks = nullptr;
		if (bPrior || !(Plan.TryGetArrayField(TEXT("walk_paths"), Walks) || Plan.TryGetArrayField(TEXT("walks"), Walks))) { return; }
		for (const FStays& Each : Stays) { if (Site == Each.Town) { Left.Add(ToLocal(FVector(Each.X, Each.Y, 0.))); } }
		for (const TSharedPtr<FJsonValue>& Walk : *Walks)
		{
			const TArray<TSharedPtr<FJsonValue>>* Points = nullptr;
			if (!Walk.IsValid()) { continue; }
			if (!Walk->TryGetArray(Points))
			{
				const TSharedPtr<FJsonObject> Object = Walk->AsObject();
				if (!Object.IsValid() || !(Object->TryGetArrayField(TEXT("points"), Points) || Object->TryGetArrayField(TEXT("waypoints"), Points))) { continue; }
			}
			TOptional<FVector> Last;
			for (const TSharedPtr<FJsonValue>& Point : *Points)
			{
				const TArray<TSharedPtr<FJsonValue>>* At = nullptr;
				if (!Point.IsValid() || !Point->TryGetArray(At) || At->Num() < 3) { continue; }
				const FVector Now = ToLocal(FVector((*At)[0]->AsNumber(), (*At)[1]->AsNumber(), (*At)[2]->AsNumber()));
				if (Last) { Lines.Emplace(*Last, Now); }
				Last = Now;
			}
		}
	}

	/** In the site's own space. */
	bool Face(const FString& Block, FTransform& At)
	{
		if (Lines.IsEmpty() || !Has(Block)) { return false; }
		++Known;
		FVector To = FVector::ZeroVector;
		double Least = 900.*900.;
		for (const auto& Line : Lines)
		{
			const FVector Gap = FMath::ClosestPointOnSegment(At.GetLocation(), Line.Key, Line.Value)-At.GetLocation();
			if (Gap.SizeSquared2D() < Least) { Least = Gap.SizeSquared2D(); To = Gap; }
		}
		if (To.Size2D() < 100. || At.GetUnitAxis(EAxis::Y).Dot(To.GetSafeNormal2D()) > -.5) { return false; }
		if (Left.ContainsByPredicate([&](const FVector& P) { return FVector::DistSquared2D(P, At.GetLocation()) < 20.*20.; })) { ++Stayed; return false; }
		At.SetRotation(At.GetRotation()*FQuat(FVector::UpVector, UE_DOUBLE_PI));
		++Turned;
		return true;
	}

	TArray<TPair<FVector, FVector>> Lines;
	TArray<FVector> Left;
	int32 Known = 0, Turned = 0, Stayed = 0;
};
