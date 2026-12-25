#pragma once

#include "CoreMinimal.h"
#include "Dom/JsonValue.h"
#include "SpaceMeridianStone.h"
#include "UObject/StrongObjectPtr.h"

class FSpaceMeridianDistricts;
class UHierarchicalInstancedStaticMeshComponent;
class UMaterialInterface;
class UMaterialInstanceDynamic;

// The tiered master uses two ordinary material parameters for the baked edge
// and cavity masks. Its six instance floats control the independent dirt,
// abrasion, streaks, puddles, scuffs and random seed. Keep both layers.
namespace SpaceMeridianWear
{
	enum class ECondition : uint8 { Original, Maintained, Working, Weathered };
	struct FPair { float Wealth; float Wear; };

	// The smooth address field still drives the six individual channels.
	// Only the two scalar overrides require separate material batches.
	constexpr ECondition Condition(float Wealth, float Wear)
	{
		const float Age = .5f * ((1.f - Wealth) + Wear);
		return Age < .30f ? ECondition::Maintained :
			Age < .62f ? ECondition::Working : ECondition::Weathered;
	}

	// All parameters use the existing tiered master. Only the per-instance
	// channels below can vary along the same row of otherwise identical shops.
	struct FDeposits
	{
		float Soot, Abrasion, Runoff, Water, Scuffs;
	};
	FDeposits Deposits(float Wealth, float Wear, float Industry, float Retention, float WetLimit);

	constexpr FPair Adjust(FPair Source, ECondition State, bool bStreetFinish = true)
	{
		if (State == ECondition::Original) { return Source; }
		// Preserve the source ordering of metal, plaster and decking. The
		// master's open-panel patina begins below .45 wealth. Even polished
		// stock ribs should cross that threshold in the weathered batch.
		if (bStreetFinish && State == ECondition::Weathered)
		{
			return { .28f * Source.Wealth + .72f * .085f, .28f * Source.Wear + .72f * .955f };
		}
		const FPair Ward = State == ECondition::Maintained ? FPair{ .96f, .04f } :
			State == ECondition::Working ? FPair{ .54f, .44f } : FPair{ .12f, .91f };
		return { .46f * Source.Wealth + .54f * Ward.Wealth,
			.46f * Source.Wear + .54f * Ward.Wear };
	}

	struct FGroup
	{
		int32 Key;
		ECondition State = ECondition::Original;
		int32 Coat = 0;   // which paint of its kind
	};

	class FCollection
	{
	public:
		using FRow = TArray<TSharedPtr<FJsonValue>>;
		void Prepare(const FRow& Paths, int32 ExtraKinds, const FSpaceMeridianDistricts& Wards,
			bool bUseStreetFinish = true);
		FGroup Group(int32 Kind, int32 Block, const FRow& Instance) const;
		void Apply(UHierarchicalInstancedStaticMeshComponent& Shapes, FGroup Batch);
		void Report() const;

	private:
		FGroup Ward(int32 Kind, int32 Block, const FRow& Instance) const;
		enum class EScope : uint8 { None, Building, Paving, Shared };
		struct FRule
		{
			EScope Scope = EScope::None;
			ECondition Fixed = ECondition::Original;
			int32 Coats = 1;
		};
		struct FStock
		{
			FPair Authored{};
			bool bEligible = false;
			bool bRefinish = false;
			// Three conditions, then a clean base alone for everything without an address.
			TStrongObjectPtr<UMaterialInstanceDynamic> Variants[4];
		};

		const FSpaceMeridianDistricts* Districts = nullptr;
		TArray<FRule> Rules;
		int32 Stride = 0;
		bool bStreetFinish = false;
		bool bCleanMetals = false;
		TMap<UMaterialInterface*, FStock> Stock;
		SpaceMeridianStone::FTable Stone;
		int32 Groups[3]{}, Slots = 0, Instances = 0, Fallbacks = 0, Refinished = 0;
	};
}
