#include "SpaceNpcSchedule.h"

#include "Math/UnrealMathUtility.h"

namespace
{
	// SplitMix32-style deterministic integer hash (pure, thread-safe, zero global state).
	uint32 HashUint32(uint32 InValue)
	{
		uint32 X = InValue + 0x9E3779B9u;
		X = (X ^ (X >> 16)) * 0x85EBCA6Bu;
		X = (X ^ (X >> 13)) * 0xC2B2AE35u;
		return X ^ (X >> 16);
	}

	float HashToUnitFloat(uint32 InSeed)
	{
		// 24-bit mantissa precision in [0.0f, 1.0f).
		const uint32 Bits = HashUint32(InSeed) >> 8;
		return static_cast<float>(Bits) * (1.0f / 16777216.0f);
	}

	float ClampUnit(float InVal)
	{
		return FMath::IsFinite(InVal) ? FMath::Clamp(InVal, 0.0f, 1.0f) : 0.0f;
	}

	struct FScheduleBlock
	{
		float StartHour = 0.0f;
		float EndHour = 24.0f;
		ESpaceNpcActivity Primary = ESpaceNpcActivity::SitRest;
		ESpaceNpcActivity Secondary = ESpaceNpcActivity::SitRest;
		float SecondaryWeight = 0.0f;
		bool bOvernightRest = false;
	};

	struct FSlotPreferenceCandidate
	{
		float Score = 0.0f;
		FName SlotKind = NAME_None;
		FName PropFamily = NAME_None;
	};

	void AppendUniqueName(TArray<FName>& InOutList, FName InValue)
	{
		if (InValue != NAME_None && !InOutList.Contains(InValue))
		{
			InOutList.Add(InValue);
		}
	}

	void SortAndEmitCandidates(
		FSlotPreferenceCandidate* InCandidates,
		int32 InCount,
		TArray<FName>& OutSlotKinds,
		TArray<FName>& OutPropFamilies)
	{
		// In-place descending insertion sort for tiny fixed stack arrays (N <= 8) — zero heap allocs.
		for (int32 OuterIdx = 1; OuterIdx < InCount; ++OuterIdx)
		{
			const FSlotPreferenceCandidate Key = InCandidates[OuterIdx];
			int32 InnerIdx = OuterIdx - 1;
			while (InnerIdx >= 0 && InCandidates[InnerIdx].Score < Key.Score)
			{
				InCandidates[InnerIdx + 1] = InCandidates[InnerIdx];
				--InnerIdx;
			}
			InCandidates[InnerIdx + 1] = Key;
		}

		for (int32 EmitIdx = 0; EmitIdx < InCount; ++EmitIdx)
		{
			AppendUniqueName(OutSlotKinds, InCandidates[EmitIdx].SlotKind);
			AppendUniqueName(OutPropFamilies, InCandidates[EmitIdx].PropFamily);
		}
	}

	const FScheduleBlock* GetRoleScheduleTable(ESpaceNpcRole InRole, int32& OutCount)
	{
		static const FScheduleBlock CivicOfficialBlocks[] = {
			{  0.0f,  6.5f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  6.5f,  7.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::BrowseShop,      0.30f, false },
			{  7.5f,  8.5f, ESpaceNpcActivity::Commute,         ESpaceNpcActivity::RideElevator,    0.45f, false },
			{  8.5f, 12.0f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::InspectTerminal, 0.35f, false },
			{ 12.0f, 13.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Socialize,       0.40f, false },
			{ 13.5f, 17.5f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::RideElevator,    0.25f, false },
			{ 17.5f, 18.5f, ESpaceNpcActivity::Commute,         ESpaceNpcActivity::RideTransit,     0.45f, false },
			{ 18.5f, 21.5f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::SitRest,         0.35f, false },
			{ 21.5f, 24.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
		};

		static const FScheduleBlock CorporateAnalystBlocks[] = {
			{  0.0f,  6.5f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  6.5f,  7.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::BrowseShop,      0.35f, false },
			{  7.5f,  9.0f, ESpaceNpcActivity::RideTransit,     ESpaceNpcActivity::RideElevator,    0.45f, false },
			{  9.0f, 12.0f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::InspectTerminal, 0.35f, false },
			{ 12.0f, 13.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::BrowseShop,      0.30f, false },
			{ 13.5f, 18.0f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::InspectTerminal, 0.30f, false },
			{ 18.0f, 19.0f, ESpaceNpcActivity::RideElevator,    ESpaceNpcActivity::Commute,         0.50f, false },
			{ 19.0f, 22.0f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::EatDrink,        0.45f, false },
			{ 22.0f, 24.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
		};

		static const FScheduleBlock MarketVendorBlocks[] = {
			{  0.0f,  5.5f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  5.5f,  7.0f, ESpaceNpcActivity::CarryCargo,      ESpaceNpcActivity::Commute,         0.35f, false },
			{  7.0f, 12.0f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::CarryCargo,      0.25f, false },
			{ 12.0f, 13.0f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::SitRest,         0.30f, false },
			{ 13.0f, 18.5f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::BrowseShop,      0.20f, false },
			{ 18.5f, 19.5f, ESpaceNpcActivity::CarryCargo,      ESpaceNpcActivity::InspectTerminal, 0.35f, false },
			{ 19.5f, 22.0f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Socialize,       0.45f, false },
			{ 22.0f, 24.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
		};

		static const FScheduleBlock IndustrialTechBlocks[] = {
			{  0.0f,  6.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  6.0f,  7.0f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Commute,         0.40f, false },
			{  7.0f,  8.0f, ESpaceNpcActivity::RideTransit,     ESpaceNpcActivity::RideElevator,    0.45f, false },
			{  8.0f, 12.0f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::InspectTerminal, 0.40f, false },
			{ 12.0f, 13.0f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Socialize,       0.35f, false },
			{ 13.0f, 17.0f, ESpaceNpcActivity::InspectTerminal, ESpaceNpcActivity::Work,            0.45f, false },
			{ 17.0f, 18.0f, ESpaceNpcActivity::RideElevator,    ESpaceNpcActivity::RideTransit,     0.45f, false },
			{ 18.0f, 21.5f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::EatDrink,        0.45f, false },
			{ 21.5f, 24.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
		};

		static const FScheduleBlock DockWorkerBlocks[] = {
			{  0.0f,  5.5f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  5.5f,  6.5f, ESpaceNpcActivity::RideTransit,     ESpaceNpcActivity::EatDrink,        0.40f, false },
			{  6.5f, 11.5f, ESpaceNpcActivity::CarryCargo,      ESpaceNpcActivity::Work,            0.30f, false },
			{ 11.5f, 13.0f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::SitRest,         0.35f, false },
			{ 13.0f, 17.0f, ESpaceNpcActivity::CarryCargo,      ESpaceNpcActivity::InspectTerminal, 0.30f, false },
			{ 17.0f, 18.0f, ESpaceNpcActivity::Commute,         ESpaceNpcActivity::RideTransit,     0.45f, false },
			{ 18.0f, 22.0f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Socialize,       0.50f, false },
			{ 22.0f, 24.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
		};

		static const FScheduleBlock UnderworldFixerBlocks[] = {
			{  0.0f,  2.5f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::Patrol,          0.45f, false },
			{  2.5f, 10.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{ 10.0f, 11.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::BrowseShop,      0.40f, false },
			{ 11.5f, 15.0f, ESpaceNpcActivity::InspectTerminal, ESpaceNpcActivity::Socialize,       0.45f, false },
			{ 15.0f, 18.0f, ESpaceNpcActivity::Patrol,          ESpaceNpcActivity::BrowseShop,      0.40f, false },
			{ 18.0f, 21.5f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::EatDrink,        0.40f, false },
			{ 21.5f, 24.0f, ESpaceNpcActivity::Patrol,          ESpaceNpcActivity::Socialize,       0.45f, false },
		};

		static const FScheduleBlock TransitCommuterBlocks[] = {
			{  0.0f,  6.5f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  6.5f,  7.5f, ESpaceNpcActivity::BrowseShop,      ESpaceNpcActivity::EatDrink,        0.45f, false },
			{  7.5f,  9.5f, ESpaceNpcActivity::RideTransit,     ESpaceNpcActivity::RideElevator,    0.40f, false },
			{  9.5f, 12.0f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::BrowseShop,      0.35f, false },
			{ 12.0f, 13.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::SitRest,         0.40f, false },
			{ 13.5f, 16.5f, ESpaceNpcActivity::BrowseShop,      ESpaceNpcActivity::RideTransit,     0.40f, false },
			{ 16.5f, 18.5f, ESpaceNpcActivity::RideTransit,     ESpaceNpcActivity::Commute,         0.45f, false },
			{ 18.5f, 21.5f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::EatDrink,        0.45f, false },
			{ 21.5f, 24.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
		};

		static const FScheduleBlock CantinaPatronBlocks[] = {
			{  0.0f,  1.5f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::EatDrink,        0.45f, false },
			{  1.5f,  9.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  9.0f, 11.0f, ESpaceNpcActivity::BrowseShop,      ESpaceNpcActivity::EatDrink,        0.45f, false },
			{ 11.0f, 14.0f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Socialize,       0.45f, false },
			{ 14.0f, 17.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::BrowseShop,      0.40f, false },
			{ 17.0f, 22.5f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::EatDrink,        0.45f, false },
			{ 22.5f, 24.0f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Socialize,       0.45f, false },
		};

		static const FScheduleBlock SoukMerchantBlocks[] = {
			{  0.0f,  5.5f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  5.5f,  7.0f, ESpaceNpcActivity::CarryCargo,      ESpaceNpcActivity::EatDrink,        0.40f, false },
			{  7.0f, 12.5f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::BrowseShop,      0.20f, false },
			{ 12.5f, 14.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::SitRest,         0.45f, false },
			{ 14.5f, 19.0f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::CarryCargo,      0.25f, false },
			{ 19.0f, 22.0f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::EatDrink,        0.45f, false },
			{ 22.0f, 24.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
		};

		static const FScheduleBlock SalvageTinkerBlocks[] = {
			{  0.0f,  6.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  6.0f,  7.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Commute,         0.40f, false },
			{  7.5f, 12.0f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::CarryCargo,      0.35f, false },
			{ 12.0f, 13.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::SitRest,         0.35f, false },
			{ 13.5f, 17.5f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::InspectTerminal, 0.35f, false },
			{ 17.5f, 19.0f, ESpaceNpcActivity::BrowseShop,      ESpaceNpcActivity::CarryCargo,      0.40f, false },
			{ 19.0f, 22.0f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::EatDrink,        0.45f, false },
			{ 22.0f, 24.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
		};

		static const FScheduleBlock DesertCantinaRegularBlocks[] = {
			{  0.0f,  2.0f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::EatDrink,        0.45f, false },
			{  2.0f,  9.5f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  9.5f, 12.0f, ESpaceNpcActivity::BrowseShop,      ESpaceNpcActivity::SitRest,         0.45f, false },
			{ 12.0f, 15.0f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Socialize,       0.45f, false },
			{ 15.0f, 18.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::Patrol,          0.35f, false },
			{ 18.0f, 24.0f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::EatDrink,        0.45f, false },
		};

		static const FScheduleBlock HomesteadResidentBlocks[] = {
			{  0.0f,  6.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  6.0f,  7.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Commute,         0.35f, false },
			{  7.5f, 11.5f, ESpaceNpcActivity::BrowseShop,      ESpaceNpcActivity::CarryCargo,      0.35f, false },
			{ 11.5f, 13.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::SitRest,         0.40f, false },
			{ 13.5f, 16.5f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::Socialize,       0.40f, false },
			{ 16.5f, 19.0f, ESpaceNpcActivity::BrowseShop,      ESpaceNpcActivity::Commute,         0.45f, false },
			{ 19.0f, 21.5f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::EatDrink,        0.45f, false },
			{ 21.5f, 24.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
		};

		static const FScheduleBlock BaseEngineerBlocks[] = {
			{  0.0f,  5.5f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  5.5f,  6.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::InspectTerminal, 0.40f, false },
			{  6.5f, 12.0f, ESpaceNpcActivity::InspectTerminal, ESpaceNpcActivity::Work,            0.45f, false },
			{ 12.0f, 13.0f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Socialize,       0.35f, false },
			{ 13.0f, 17.5f, ESpaceNpcActivity::Work,            ESpaceNpcActivity::RideElevator,    0.30f, false },
			{ 17.5f, 19.0f, ESpaceNpcActivity::Patrol,          ESpaceNpcActivity::InspectTerminal, 0.45f, false },
			{ 19.0f, 21.5f, ESpaceNpcActivity::Socialize,       ESpaceNpcActivity::SitRest,         0.40f, false },
			{ 21.5f, 24.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
		};

		static const FScheduleBlock CargoHandlerBlocks[] = {
			{  0.0f,  5.5f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
			{  5.5f,  6.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Commute,         0.40f, false },
			{  6.5f, 11.5f, ESpaceNpcActivity::CarryCargo,      ESpaceNpcActivity::InspectTerminal, 0.30f, false },
			{ 11.5f, 13.0f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::SitRest,         0.35f, false },
			{ 13.0f, 17.0f, ESpaceNpcActivity::CarryCargo,      ESpaceNpcActivity::Work,            0.35f, false },
			{ 17.0f, 18.5f, ESpaceNpcActivity::InspectTerminal, ESpaceNpcActivity::Patrol,          0.45f, false },
			{ 18.5f, 21.5f, ESpaceNpcActivity::EatDrink,        ESpaceNpcActivity::Socialize,       0.45f, false },
			{ 21.5f, 24.0f, ESpaceNpcActivity::SitRest,         ESpaceNpcActivity::SitRest,         0.00f, true  },
		};

		switch (InRole)
		{
		case ESpaceNpcRole::CivicOfficial:
			OutCount = UE_ARRAY_COUNT(CivicOfficialBlocks);
			return CivicOfficialBlocks;
		case ESpaceNpcRole::CorporateAnalyst:
			OutCount = UE_ARRAY_COUNT(CorporateAnalystBlocks);
			return CorporateAnalystBlocks;
		case ESpaceNpcRole::MarketVendor:
			OutCount = UE_ARRAY_COUNT(MarketVendorBlocks);
			return MarketVendorBlocks;
		case ESpaceNpcRole::IndustrialTech:
			OutCount = UE_ARRAY_COUNT(IndustrialTechBlocks);
			return IndustrialTechBlocks;
		case ESpaceNpcRole::DockWorker:
			OutCount = UE_ARRAY_COUNT(DockWorkerBlocks);
			return DockWorkerBlocks;
		case ESpaceNpcRole::UnderworldFixer:
			OutCount = UE_ARRAY_COUNT(UnderworldFixerBlocks);
			return UnderworldFixerBlocks;
		case ESpaceNpcRole::TransitCommuter:
			OutCount = UE_ARRAY_COUNT(TransitCommuterBlocks);
			return TransitCommuterBlocks;
		case ESpaceNpcRole::CantinaPatron:
			OutCount = UE_ARRAY_COUNT(CantinaPatronBlocks);
			return CantinaPatronBlocks;
		case ESpaceNpcRole::SoukMerchant:
			OutCount = UE_ARRAY_COUNT(SoukMerchantBlocks);
			return SoukMerchantBlocks;
		case ESpaceNpcRole::SalvageTinker:
			OutCount = UE_ARRAY_COUNT(SalvageTinkerBlocks);
			return SalvageTinkerBlocks;
		case ESpaceNpcRole::DesertCantinaRegular:
			OutCount = UE_ARRAY_COUNT(DesertCantinaRegularBlocks);
			return DesertCantinaRegularBlocks;
		case ESpaceNpcRole::HomesteadResident:
			OutCount = UE_ARRAY_COUNT(HomesteadResidentBlocks);
			return HomesteadResidentBlocks;
		case ESpaceNpcRole::BaseEngineer:
			OutCount = UE_ARRAY_COUNT(BaseEngineerBlocks);
			return BaseEngineerBlocks;
		case ESpaceNpcRole::CargoHandler:
		default:
			OutCount = UE_ARRAY_COUNT(CargoHandlerBlocks);
			return CargoHandlerBlocks;
		}
	}

	bool IsVendorRole(ESpaceNpcRole InRole)
	{
		return InRole == ESpaceNpcRole::MarketVendor || InRole == ESpaceNpcRole::SoukMerchant;
	}

	bool IsWorkbenchRole(ESpaceNpcRole InRole)
	{
		return InRole == ESpaceNpcRole::IndustrialTech
			|| InRole == ESpaceNpcRole::SalvageTinker
			|| InRole == ESpaceNpcRole::BaseEngineer;
	}

	bool IsOfficeDeskRole(ESpaceNpcRole InRole)
	{
		return InRole == ESpaceNpcRole::CivicOfficial
			|| InRole == ESpaceNpcRole::CorporateAnalyst
			|| InRole == ESpaceNpcRole::TransitCommuter;
	}

	bool IsDrinkHeldProp(FName InProp)
	{
		if (InProp == NAME_None)
		{
			return false;
		}
		static const FName PropCocktailGlass(TEXT("prop_cocktail_glass"));
		static const FName PropCoffeeCup(TEXT("prop_coffee_cup"));
		static const FName PropSpiceTeaCup(TEXT("prop_spice_tea_cup"));
		static const FName PropTinMug(TEXT("prop_tin_mug"));
		return InProp == PropCocktailGlass
			|| InProp == PropCoffeeCup
			|| InProp == PropSpiceTeaCup
			|| InProp == PropTinMug;
	}

	FName ResolveHeldPropForActivity(
		ESpaceNpcRole InRole,
		ESpaceNpcRegion InRegion,
		ESpaceNpcActivity InActivity,
		FName InTopSlotKind,
		double InEffectiveHour)
	{
		static const FName PropCargoCrate(TEXT("prop_cargo_crate_small"));
		static const FName PropCocktailGlass(TEXT("prop_cocktail_glass"));
		static const FName PropCoffeeCup(TEXT("prop_coffee_cup"));
		static const FName PropDatapad(TEXT("prop_datapad"));
		static const FName PropNoodleBowl(TEXT("prop_noodle_bowl"));
		static const FName PropSpiceTeaCup(TEXT("prop_spice_tea_cup"));
		static const FName PropTinMug(TEXT("prop_tin_mug"));
		static const FName PropWrenchTool(TEXT("prop_wrench_tool"));

		switch (InActivity)
		{
		case ESpaceNpcActivity::CarryCargo:
			return PropCargoCrate;

		case ESpaceNpcActivity::EatDrink:
			if (InRegion == ESpaceNpcRegion::MosKarran || InTopSlotKind == SpaceNpcSlotIds::SitFloorCushion())
			{
				return PropSpiceTeaCup;
			}
			if (InEffectiveHour < 10.0)
			{
				return PropCoffeeCup;
			}
			if (InTopSlotKind == SpaceNpcSlotIds::SitBarStoolHigh())
			{
				return (InEffectiveHour >= 17.5 || InEffectiveHour < 3.0) ? PropCocktailGlass : PropTinMug;
			}
			return PropNoodleBowl;

		case ESpaceNpcActivity::Socialize:
			if (InTopSlotKind == SpaceNpcSlotIds::SitFloorCushion())
			{
				return PropSpiceTeaCup;
			}
			if (InTopSlotKind == SpaceNpcSlotIds::SitBarStoolHigh() || InTopSlotKind == SpaceNpcSlotIds::SitLoungeLow())
			{
				return (InRole == ESpaceNpcRole::CivicOfficial || InRole == ESpaceNpcRole::CorporateAnalyst)
					? PropCocktailGlass
					: PropTinMug;
			}
			return NAME_None;

		case ESpaceNpcActivity::Work:
			if (IsWorkbenchRole(InRole) || InTopSlotKind == SpaceNpcSlotIds::StandWorkbenchRepair())
			{
				return PropWrenchTool;
			}
			if (IsOfficeDeskRole(InRole))
			{
				return PropDatapad;
			}
			return NAME_None;

		case ESpaceNpcActivity::InspectTerminal:
		case ESpaceNpcActivity::BrowseShop:
			return PropDatapad;

		default:
			return NAME_None;
		}
	}

	void PopulateSlotPreferences(
		const FSpaceNpcProfile& InProfile,
		ESpaceNpcRegion InRegion,
		ESpaceNpcActivity InActivity,
		bool bInOvernightRest,
		double InEffectiveHour,
		TArray<FName>& OutSlotKinds,
		TArray<FName>& OutPropFamilies)
	{
		OutSlotKinds.Reset();
		OutPropFamilies.Reset();

		const FSpaceNpcPersonality& P = InProfile.Personality;
		const bool bMosKarran = (InRegion == ESpaceNpcRegion::MosKarran);
		const bool bOutpost = (InRegion == ESpaceNpcRegion::Outpost);
		const bool bEveningOrNight = (InEffectiveHour >= 17.5 || InEffectiveHour < 3.0);

		FSlotPreferenceCandidate Candidates[8];
		int32 Count = 0;

		auto AddCandidate = [&Candidates, &Count](float InScore, FName InSlotKind, FName InFamily)
		{
			if (Count < UE_ARRAY_COUNT(Candidates))
			{
				Candidates[Count].Score = InScore;
				Candidates[Count].SlotKind = InSlotKind;
				Candidates[Count].PropFamily = InFamily;
				++Count;
			}
		};

		switch (InActivity)
		{
		case ESpaceNpcActivity::EatDrink:
			AddCandidate(
				(bEveningOrNight ? 0.55f : 0.20f) + P.BarPropensity * 0.90f + (InProfile.Role == ESpaceNpcRole::CantinaPatron ? 0.30f : 0.0f),
				SpaceNpcSlotIds::SitBarStoolHigh(),
				SpaceNpcSlotIds::FamilyBarCounter());
			AddCandidate(
				(bEveningOrNight ? 0.40f : 0.55f) + P.DinerPropensity * 0.90f + (bOutpost ? 0.20f : 0.0f),
				SpaceNpcSlotIds::SitDinerBooth(),
				SpaceNpcSlotIds::FamilyDinerBooth());
			AddCandidate(
				(bMosKarran ? 0.95f : 0.05f) + P.PlazaPropensity * 0.45f,
				SpaceNpcSlotIds::SitFloorCushion(),
				SpaceNpcSlotIds::FamilyFloorCushions());
			AddCandidate(
				0.28f + P.DinerPropensity * 0.50f + (bOutpost || bMosKarran ? 0.25f : 0.0f),
				SpaceNpcSlotIds::SitOfficeChair(),
				SpaceNpcSlotIds::FamilyDiningTable());
			AddCandidate(
				0.18f + P.KioskPropensity * 0.55f,
				SpaceNpcSlotIds::StandKioskBrowse(),
				SpaceNpcSlotIds::FamilyVendingKiosk());
			break;

		case ESpaceNpcActivity::Socialize:
			AddCandidate(
				(bEveningOrNight ? 0.55f : 0.25f) + P.BarPropensity * 0.90f,
				SpaceNpcSlotIds::SitBarStoolHigh(),
				SpaceNpcSlotIds::FamilyBarCounter());
			AddCandidate(
				0.42f + P.DinerPropensity * 0.85f,
				SpaceNpcSlotIds::SitDinerBooth(),
				SpaceNpcSlotIds::FamilyDinerBooth());
			AddCandidate(
				(bEveningOrNight ? 0.25f : 0.55f) + P.PlazaPropensity * 0.90f,
				SpaceNpcSlotIds::SitPlazaBench(),
				SpaceNpcSlotIds::FamilyPlazaBench());
			AddCandidate(
				(bMosKarran ? 1.00f : 0.05f) + P.PlazaPropensity * 0.40f,
				SpaceNpcSlotIds::SitFloorCushion(),
				SpaceNpcSlotIds::FamilyFloorCushions());
			AddCandidate(
				0.30f + P.PlazaPropensity * 0.45f + (InProfile.Role == ESpaceNpcRole::CivicOfficial || InProfile.Role == ESpaceNpcRole::UnderworldFixer ? 0.45f : 0.0f),
				SpaceNpcSlotIds::SitLoungeLow(),
				SpaceNpcSlotIds::FamilyLoungeSeating());
			break;

		case ESpaceNpcActivity::Work:
			if (IsVendorRole(InProfile.Role))
			{
				AddCandidate(1.00f, SpaceNpcSlotIds::StandVendorCounter(), SpaceNpcSlotIds::FamilyMarketStall());
				AddCandidate(0.65f, SpaceNpcSlotIds::StandCratePickupDrop(), SpaceNpcSlotIds::FamilyCargoCrate());
				AddCandidate(0.40f, SpaceNpcSlotIds::StandKioskBrowse(), SpaceNpcSlotIds::FamilyHoloKiosk());
			}
			else if (IsWorkbenchRole(InProfile.Role))
			{
				AddCandidate(1.00f, SpaceNpcSlotIds::StandWorkbenchRepair(), SpaceNpcSlotIds::FamilyWorkbench());
				AddCandidate(0.75f, SpaceNpcSlotIds::StandConsoleOperate(), SpaceNpcSlotIds::FamilyConsolePanel());
				AddCandidate(0.45f, SpaceNpcSlotIds::StandButtonPress(), SpaceNpcSlotIds::FamilyDoorIntercom());
			}
			else if (IsOfficeDeskRole(InProfile.Role))
			{
				AddCandidate(
					1.00f,
					SpaceNpcSlotIds::SitOfficeChair(),
					InProfile.Role == ESpaceNpcRole::CivicOfficial ? SpaceNpcSlotIds::FamilyConferenceTable() : SpaceNpcSlotIds::FamilyWorkstationDesk());
				AddCandidate(0.85f, SpaceNpcSlotIds::SitOfficeChair(), SpaceNpcSlotIds::FamilyOfficeChair());
				AddCandidate(0.60f, SpaceNpcSlotIds::StandConsoleOperate(), SpaceNpcSlotIds::FamilyConsolePanel());
				AddCandidate(0.40f, SpaceNpcSlotIds::StandKioskBrowse(), SpaceNpcSlotIds::FamilyHoloKiosk());
			}
			else
			{
				AddCandidate(0.95f, SpaceNpcSlotIds::StandCratePickupDrop(), SpaceNpcSlotIds::FamilyCargoCrate());
				AddCandidate(0.75f, SpaceNpcSlotIds::StandWorkbenchRepair(), SpaceNpcSlotIds::FamilyWorkbench());
				AddCandidate(0.55f, SpaceNpcSlotIds::StandConsoleOperate(), SpaceNpcSlotIds::FamilyConsolePanel());
			}
			break;

		case ESpaceNpcActivity::CarryCargo:
			AddCandidate(1.00f, SpaceNpcSlotIds::StandCratePickupDrop(), SpaceNpcSlotIds::FamilyCargoCrate());
			AddCandidate(0.55f, SpaceNpcSlotIds::StandConsoleOperate(), SpaceNpcSlotIds::FamilyConsolePanel());
			AddCandidate(0.35f, SpaceNpcSlotIds::StandButtonPress(), SpaceNpcSlotIds::FamilyDoorIntercom());
			break;

		case ESpaceNpcActivity::InspectTerminal:
			AddCandidate(1.00f, SpaceNpcSlotIds::StandConsoleOperate(), SpaceNpcSlotIds::FamilyConsolePanel());
			AddCandidate(0.65f + P.KioskPropensity * 0.35f, SpaceNpcSlotIds::StandKioskBrowse(), SpaceNpcSlotIds::FamilyHoloKiosk());
			AddCandidate(0.45f, SpaceNpcSlotIds::StandButtonPress(), SpaceNpcSlotIds::FamilyDoorIntercom());
			if (InProfile.Role == ESpaceNpcRole::UnderworldFixer)
			{
				AddCandidate(0.90f, SpaceNpcSlotIds::StandKioskBrowse(), SpaceNpcSlotIds::FamilyCommBooth());
			}
			break;

		case ESpaceNpcActivity::BrowseShop:
			AddCandidate(
				0.55f + (bMosKarran ? 0.45f : 0.20f) + P.KioskPropensity * 0.40f,
				SpaceNpcSlotIds::StandKioskBrowse(),
				SpaceNpcSlotIds::FamilyMarketStall());
			AddCandidate(
				0.45f + P.KioskPropensity * 0.70f,
				SpaceNpcSlotIds::StandKioskBrowse(),
				SpaceNpcSlotIds::FamilyHoloKiosk());
			AddCandidate(
				0.35f + P.DinerPropensity * 0.40f,
				SpaceNpcSlotIds::StandKioskBrowse(),
				SpaceNpcSlotIds::FamilyVendingKiosk());
			AddCandidate(
				0.25f + P.PlazaPropensity * 0.35f,
				SpaceNpcSlotIds::SitPlazaBench(),
				SpaceNpcSlotIds::FamilyPlazaBench());
			break;

		case ESpaceNpcActivity::RideTransit:
			AddCandidate(1.00f, SpaceNpcSlotIds::SitTransitBench(), SpaceNpcSlotIds::FamilyTransitVehicle());
			AddCandidate(0.70f, SpaceNpcSlotIds::SitPlazaBench(), SpaceNpcSlotIds::FamilyTransitBench());
			AddCandidate(0.45f, SpaceNpcSlotIds::StandKioskBrowse(), SpaceNpcSlotIds::FamilyTicketKiosk());
			break;

		case ESpaceNpcActivity::RideElevator:
			AddCandidate(1.00f, SpaceNpcSlotIds::StandElevatorRide(), SpaceNpcSlotIds::FamilyElevatorCab());
			AddCandidate(0.80f, SpaceNpcSlotIds::StandButtonPress(), SpaceNpcSlotIds::FamilyElevatorCab());
			AddCandidate(0.40f, SpaceNpcSlotIds::StandButtonPress(), SpaceNpcSlotIds::FamilyDoorIntercom());
			break;

		case ESpaceNpcActivity::Commute:
			AddCandidate(0.80f + P.PaceBias * 0.25f, SpaceNpcSlotIds::SitTransitBench(), SpaceNpcSlotIds::FamilyTransitVehicle());
			if (InRegion == ESpaceNpcRegion::PortMeridian)
			{
				AddCandidate(0.72f + (1.0f - P.PaceBias) * 0.15f, SpaceNpcSlotIds::StandElevatorRide(), SpaceNpcSlotIds::FamilyElevatorCab());
			}
			AddCandidate(0.65f + P.KioskPropensity * 0.30f, SpaceNpcSlotIds::StandKioskBrowse(), SpaceNpcSlotIds::FamilyTicketKiosk());
			AddCandidate(0.55f, SpaceNpcSlotIds::StandButtonPress(), SpaceNpcSlotIds::FamilyDoorIntercom());
			AddCandidate(0.40f + P.PlazaPropensity * 0.35f, SpaceNpcSlotIds::SitPlazaBench(), SpaceNpcSlotIds::FamilyTransitBench());
			break;

		case ESpaceNpcActivity::Patrol:
			AddCandidate(0.95f, SpaceNpcSlotIds::StandButtonPress(), SpaceNpcSlotIds::FamilyDoorIntercom());
			AddCandidate(0.75f, SpaceNpcSlotIds::StandConsoleOperate(), SpaceNpcSlotIds::FamilyConsolePanel());
			AddCandidate(0.50f, SpaceNpcSlotIds::StandKioskBrowse(), SpaceNpcSlotIds::FamilyHoloKiosk());
			AddCandidate(0.35f + P.PlazaPropensity * 0.25f, SpaceNpcSlotIds::SitPlazaBench(), SpaceNpcSlotIds::FamilyPlazaBench());
			break;

		case ESpaceNpcActivity::SitRest:
		default:
			if (bInOvernightRest)
			{
				AddCandidate(1.00f, SpaceNpcSlotIds::LieBunkSleep(), SpaceNpcSlotIds::FamilyCrewBunk());
				AddCandidate(0.60f, SpaceNpcSlotIds::SitLoungeLow(), SpaceNpcSlotIds::FamilyLoungeSeating());
				if (bMosKarran)
				{
					AddCandidate(0.75f, SpaceNpcSlotIds::SitFloorCushion(), SpaceNpcSlotIds::FamilyFloorCushions());
				}
				AddCandidate(0.30f, SpaceNpcSlotIds::SitPlazaBench(), SpaceNpcSlotIds::FamilyPlazaBench());
			}
			else
			{
				AddCandidate(
					(bMosKarran ? 0.95f : 0.10f) + P.PlazaPropensity * 0.45f,
					SpaceNpcSlotIds::SitFloorCushion(),
					SpaceNpcSlotIds::FamilyFloorCushions());
				AddCandidate(
					0.55f + P.PlazaPropensity * 0.85f,
					SpaceNpcSlotIds::SitPlazaBench(),
					SpaceNpcSlotIds::FamilyPlazaBench());
				AddCandidate(
					0.45f + P.DinerPropensity * 0.55f,
					SpaceNpcSlotIds::SitLoungeLow(),
					SpaceNpcSlotIds::FamilyLoungeSeating());
				AddCandidate(
					0.25f + P.BarPropensity * 0.40f,
					SpaceNpcSlotIds::SitDinerBooth(),
					SpaceNpcSlotIds::FamilyDinerBooth());
			}
			break;
		}

		SortAndEmitCandidates(Candidates, Count, OutSlotKinds, OutPropFamilies);
	}
}

// =============================================================================
// SpaceNpcSlotIds
// =============================================================================

namespace SpaceNpcSlotIds
{
	FName SitBarStoolHigh()       { static const FName V(TEXT("sit_bar_stool_high"));      return V; }
	FName SitDinerBooth()         { static const FName V(TEXT("sit_diner_booth"));         return V; }
	FName SitPlazaBench()         { static const FName V(TEXT("sit_plaza_bench"));         return V; }
	FName SitOfficeChair()        { static const FName V(TEXT("sit_office_chair"));        return V; }
	FName SitLoungeLow()          { static const FName V(TEXT("sit_lounge_low"));          return V; }
	FName SitFloorCushion()       { static const FName V(TEXT("sit_floor_cushion"));       return V; }
	FName SitTransitBench()       { static const FName V(TEXT("sit_transit_bench"));       return V; }
	FName LieBunkSleep()          { static const FName V(TEXT("lie_bunk_sleep"));          return V; }
	FName StandVendorCounter()    { static const FName V(TEXT("stand_vendor_counter"));    return V; }
	FName StandKioskBrowse()      { static const FName V(TEXT("stand_kiosk_browse"));      return V; }
	FName StandConsoleOperate()   { static const FName V(TEXT("stand_console_operate"));   return V; }
	FName StandWorkbenchRepair()  { static const FName V(TEXT("stand_workbench_repair"));  return V; }
	FName StandButtonPress()      { static const FName V(TEXT("stand_button_press"));      return V; }
	FName StandCratePickupDrop()  { static const FName V(TEXT("stand_crate_pickup_drop")); return V; }
	FName StandElevatorRide()     { static const FName V(TEXT("stand_elevator_ride"));     return V; }

	FName SitPilotHelm()          { static const FName V(TEXT("sit_pilot_helm"));          return V; }
	FName SitEngineeringChair()   { static const FName V(TEXT("sit_engineering_chair"));   return V; }

	FName FamilyBarCounter()      { static const FName V(TEXT("bar_counter"));      return V; }
	FName FamilyDinerBooth()      { static const FName V(TEXT("diner_booth"));      return V; }
	FName FamilyPlazaBench()      { static const FName V(TEXT("plaza_bench"));      return V; }
	FName FamilyOfficeChair()     { static const FName V(TEXT("office_chair"));     return V; }
	FName FamilyWorkstationDesk() { static const FName V(TEXT("workstation_desk")); return V; }
	FName FamilyWorkbench()       { static const FName V(TEXT("workbench"));        return V; }
	FName FamilyConsolePanel()    { static const FName V(TEXT("console_panel"));    return V; }
	FName FamilyMarketStall()     { static const FName V(TEXT("market_stall"));     return V; }
	FName FamilyHoloKiosk()       { static const FName V(TEXT("holo_kiosk"));       return V; }
	FName FamilyDoorIntercom()    { static const FName V(TEXT("door_intercom"));    return V; }
	FName FamilyCargoCrate()      { static const FName V(TEXT("cargo_crate"));      return V; }
	FName FamilyFloorCushions()   { static const FName V(TEXT("floor_cushions"));   return V; }
	FName FamilyTransitVehicle()  { static const FName V(TEXT("transit_vehicle"));  return V; }
	FName FamilyElevatorCab()     { static const FName V(TEXT("elevator_cab"));     return V; }
	FName FamilyDiningTable()     { static const FName V(TEXT("dining_table"));     return V; }
	FName FamilyLoungeSeating()   { static const FName V(TEXT("lounge_seating"));   return V; }
	FName FamilyVendingKiosk()    { static const FName V(TEXT("vending_kiosk"));    return V; }
	FName FamilyCommBooth()       { static const FName V(TEXT("comm_booth"));       return V; }
	FName FamilyTicketKiosk()     { static const FName V(TEXT("ticket_kiosk"));     return V; }
	FName FamilyTransitBench()    { static const FName V(TEXT("transit_bench"));    return V; }
	FName FamilyConferenceTable() { static const FName V(TEXT("conference_table")); return V; }
	FName FamilyKitchenCounter()  { static const FName V(TEXT("kitchen_counter"));  return V; }
	FName FamilyCrewBunk()        { static const FName V(TEXT("crew_bunk"));        return V; }
	FName FamilyMedbayBed()       { static const FName V(TEXT("medbay_bed"));       return V; }

	const TArray<FName>& AllPropSlotKinds()
	{
		static const TArray<FName> Kinds = {
			SitBarStoolHigh(),
			SitDinerBooth(),
			SitPlazaBench(),
			SitOfficeChair(),
			SitLoungeLow(),
			SitFloorCushion(),
			SitTransitBench(),
			LieBunkSleep(),
			StandVendorCounter(),
			StandKioskBrowse(),
			StandConsoleOperate(),
			StandWorkbenchRepair(),
			StandButtonPress(),
			StandCratePickupDrop(),
			StandElevatorRide(),
		};
		return Kinds;
	}

	const TArray<FName>& AllSlotKinds()
	{
		static const TArray<FName> Kinds = {
			SitBarStoolHigh(),
			SitDinerBooth(),
			SitPlazaBench(),
			SitOfficeChair(),
			SitLoungeLow(),
			SitFloorCushion(),
			SitTransitBench(),
			LieBunkSleep(),
			StandVendorCounter(),
			StandKioskBrowse(),
			StandConsoleOperate(),
			StandWorkbenchRepair(),
			StandButtonPress(),
			StandCratePickupDrop(),
			StandElevatorRide(),
			SitPilotHelm(),
			SitEngineeringChair(),
		};
		return Kinds;
	}

	const TArray<FName>& AllPropFamilies()
	{
		static const TArray<FName> Families = {
			FamilyBarCounter(),
			FamilyDinerBooth(),
			FamilyPlazaBench(),
			FamilyOfficeChair(),
			FamilyWorkstationDesk(),
			FamilyWorkbench(),
			FamilyConsolePanel(),
			FamilyMarketStall(),
			FamilyHoloKiosk(),
			FamilyDoorIntercom(),
			FamilyCargoCrate(),
			FamilyFloorCushions(),
			FamilyTransitVehicle(),
			FamilyElevatorCab(),
			FamilyDiningTable(),
			FamilyLoungeSeating(),
			FamilyVendingKiosk(),
			FamilyCommBooth(),
			FamilyTicketKiosk(),
			FamilyTransitBench(),
			FamilyConferenceTable(),
			FamilyKitchenCounter(),
			FamilyCrewBunk(),
			FamilyMedbayBed(),
		};
		return Families;
	}

	bool IsCanonicalPropSlotKind(FName InSlotKind)
	{
		static const TSet<FName> PropKindSet(AllPropSlotKinds());
		return PropKindSet.Contains(InSlotKind);
	}

	bool IsCanonicalSlotKind(FName InSlotKind)
	{
		static const TSet<FName> AllKindSet(AllSlotKinds());
		return AllKindSet.Contains(InSlotKind);
	}

	bool IsCanonicalPropFamily(FName InFamily)
	{
		static const TSet<FName> FamilySet(AllPropFamilies());
		return FamilySet.Contains(InFamily);
	}

	FName SlotKindForPropFamily(FName InFamily, bool bStaffOperator)
	{
		if (InFamily == FamilyBarCounter())      return bStaffOperator ? StandVendorCounter() : SitBarStoolHigh();
		if (InFamily == FamilyDinerBooth())      return SitDinerBooth();
		if (InFamily == FamilyPlazaBench())      return SitPlazaBench();
		if (InFamily == FamilyTransitBench())    return SitPlazaBench();
		if (InFamily == FamilyOfficeChair())     return SitOfficeChair();
		if (InFamily == FamilyWorkstationDesk()) return SitOfficeChair();
		if (InFamily == FamilyConferenceTable()) return SitOfficeChair();
		if (InFamily == FamilyDiningTable())     return SitOfficeChair();
		if (InFamily == FamilyLoungeSeating())   return SitLoungeLow();
		if (InFamily == FamilyFloorCushions())   return SitFloorCushion();
		if (InFamily == FamilyTransitVehicle())  return SitTransitBench();
		if (InFamily == FamilyCrewBunk())        return LieBunkSleep();
		if (InFamily == FamilyMedbayBed())       return LieBunkSleep();
		if (InFamily == FamilyMarketStall())     return bStaffOperator ? StandVendorCounter() : StandKioskBrowse();
		if (InFamily == FamilyHoloKiosk())       return StandKioskBrowse();
		if (InFamily == FamilyVendingKiosk())    return StandKioskBrowse();
		if (InFamily == FamilyCommBooth())       return StandKioskBrowse();
		if (InFamily == FamilyTicketKiosk())     return StandKioskBrowse();
		if (InFamily == FamilyConsolePanel())    return StandConsoleOperate();
		if (InFamily == FamilyKitchenCounter())  return StandConsoleOperate();
		if (InFamily == FamilyWorkbench())       return StandWorkbenchRepair();
		if (InFamily == FamilyDoorIntercom())    return StandButtonPress();
		if (InFamily == FamilyCargoCrate())      return StandCratePickupDrop();
		if (InFamily == FamilyElevatorCab())     return bStaffOperator ? StandButtonPress() : StandElevatorRide();
		return NAME_None;
	}

	FName PrimaryPropFamilyForSlotKind(FName InSlotKind)
	{
		if (InSlotKind == SitBarStoolHigh())      return FamilyBarCounter();
		if (InSlotKind == SitDinerBooth())        return FamilyDinerBooth();
		if (InSlotKind == SitPlazaBench())        return FamilyPlazaBench();
		if (InSlotKind == SitOfficeChair())       return FamilyOfficeChair();
		if (InSlotKind == SitLoungeLow())         return FamilyLoungeSeating();
		if (InSlotKind == SitFloorCushion())      return FamilyFloorCushions();
		if (InSlotKind == SitTransitBench())      return FamilyTransitVehicle();
		if (InSlotKind == LieBunkSleep())         return FamilyCrewBunk();
		if (InSlotKind == StandVendorCounter())   return FamilyMarketStall();
		if (InSlotKind == StandKioskBrowse())     return FamilyHoloKiosk();
		if (InSlotKind == StandConsoleOperate())  return FamilyConsolePanel();
		if (InSlotKind == StandWorkbenchRepair()) return FamilyWorkbench();
		if (InSlotKind == StandButtonPress())     return FamilyDoorIntercom();
		if (InSlotKind == StandCratePickupDrop()) return FamilyCargoCrate();
		if (InSlotKind == StandElevatorRide())    return FamilyElevatorCab();
		return NAME_None;
	}

	bool IsPairedConversationAnchor(FName InSlotKindOrFamily)
	{
		return InSlotKindOrFamily == SitDinerBooth()
			|| InSlotKindOrFamily == SitBarStoolHigh()
			|| InSlotKindOrFamily == SitPlazaBench()
			|| InSlotKindOrFamily == SitFloorCushion()
			|| InSlotKindOrFamily == SitLoungeLow()
			|| InSlotKindOrFamily == SitOfficeChair()
			|| InSlotKindOrFamily == FamilyDinerBooth()
			|| InSlotKindOrFamily == FamilyBarCounter()
			|| InSlotKindOrFamily == FamilyPlazaBench()
			|| InSlotKindOrFamily == FamilyTransitBench()
			|| InSlotKindOrFamily == FamilyFloorCushions()
			|| InSlotKindOrFamily == FamilyLoungeSeating()
			|| InSlotKindOrFamily == FamilyDiningTable()
			|| InSlotKindOrFamily == FamilyConferenceTable();
	}
}

// =============================================================================
// FSpaceNpcDailySchedule
// =============================================================================

double FSpaceNpcDailySchedule::NormalizeTimeOfDayHours(double InHours)
{
	if (!FMath::IsFinite(InHours))
	{
		return 12.0;
	}
	double Wrapped = FMath::Fmod(InHours, 24.0);
	if (Wrapped < 0.0)
	{
		Wrapped += 24.0;
	}
	if (Wrapped >= 24.0)
	{
		Wrapped = 0.0;
	}
	return Wrapped;
}

ESpaceNpcRegion FSpaceNpcDailySchedule::GetRoleRegion(ESpaceNpcRole InRole)
{
	switch (InRole)
	{
	case ESpaceNpcRole::SoukMerchant:
	case ESpaceNpcRole::SalvageTinker:
	case ESpaceNpcRole::DesertCantinaRegular:
	case ESpaceNpcRole::HomesteadResident:
		return ESpaceNpcRegion::MosKarran;

	case ESpaceNpcRole::BaseEngineer:
	case ESpaceNpcRole::CargoHandler:
		return ESpaceNpcRegion::Outpost;

	case ESpaceNpcRole::CivicOfficial:
	case ESpaceNpcRole::CorporateAnalyst:
	case ESpaceNpcRole::MarketVendor:
	case ESpaceNpcRole::IndustrialTech:
	case ESpaceNpcRole::DockWorker:
	case ESpaceNpcRole::UnderworldFixer:
	case ESpaceNpcRole::TransitCommuter:
	case ESpaceNpcRole::CantinaPatron:
	default:
		return ESpaceNpcRegion::PortMeridian;
	}
}

FName FSpaceNpcDailySchedule::RoleToName(ESpaceNpcRole InRole)
{
	switch (InRole)
	{
	case ESpaceNpcRole::CivicOfficial:        { static const FName V(TEXT("CivicOfficial"));        return V; }
	case ESpaceNpcRole::CorporateAnalyst:     { static const FName V(TEXT("CorporateAnalyst"));     return V; }
	case ESpaceNpcRole::MarketVendor:         { static const FName V(TEXT("MarketVendor"));         return V; }
	case ESpaceNpcRole::IndustrialTech:       { static const FName V(TEXT("IndustrialTech"));       return V; }
	case ESpaceNpcRole::DockWorker:           { static const FName V(TEXT("DockWorker"));           return V; }
	case ESpaceNpcRole::UnderworldFixer:      { static const FName V(TEXT("UnderworldFixer"));      return V; }
	case ESpaceNpcRole::TransitCommuter:      { static const FName V(TEXT("TransitCommuter"));      return V; }
	case ESpaceNpcRole::CantinaPatron:        { static const FName V(TEXT("CantinaPatron"));        return V; }
	case ESpaceNpcRole::SoukMerchant:         { static const FName V(TEXT("SoukMerchant"));         return V; }
	case ESpaceNpcRole::SalvageTinker:        { static const FName V(TEXT("SalvageTinker"));        return V; }
	case ESpaceNpcRole::DesertCantinaRegular: { static const FName V(TEXT("DesertCantinaRegular")); return V; }
	case ESpaceNpcRole::HomesteadResident:    { static const FName V(TEXT("HomesteadResident"));    return V; }
	case ESpaceNpcRole::BaseEngineer:         { static const FName V(TEXT("BaseEngineer"));         return V; }
	case ESpaceNpcRole::CargoHandler:         { static const FName V(TEXT("CargoHandler"));         return V; }
	default:                                  return NAME_None;
	}
}

bool FSpaceNpcDailySchedule::RoleFromName(FName InName, ESpaceNpcRole& OutRole)
{
	if (InName == NAME_None)
	{
		return false;
	}

	const FString Key = InName.ToString().ToLower();
	if (Key == TEXT("civicofficial") || Key == TEXT("senate_aide") || Key == TEXT("leader"))
	{
		OutRole = ESpaceNpcRole::CivicOfficial;
		return true;
	}
	if (Key == TEXT("corporateanalyst") || Key == TEXT("analyst") || Key == TEXT("merchant"))
	{
		OutRole = ESpaceNpcRole::CorporateAnalyst;
		return true;
	}
	if (Key == TEXT("marketvendor") || Key == TEXT("trader"))
	{
		OutRole = ESpaceNpcRole::MarketVendor;
		return true;
	}
	if (Key == TEXT("industrialtech") || Key == TEXT("mechanic"))
	{
		OutRole = ESpaceNpcRole::IndustrialTech;
		return true;
	}
	if (Key == TEXT("dockworker") || Key == TEXT("worker") || Key == TEXT("dock_master"))
	{
		OutRole = ESpaceNpcRole::DockWorker;
		return true;
	}
	if (Key == TEXT("underworldfixer") || Key == TEXT("smuggler_lookout") || Key == TEXT("fixer"))
	{
		OutRole = ESpaceNpcRole::UnderworldFixer;
		return true;
	}
	if (Key == TEXT("transitcommuter") || Key == TEXT("commuter") || Key == TEXT("traveller"))
	{
		OutRole = ESpaceNpcRole::TransitCommuter;
		return true;
	}
	if (Key == TEXT("cantinapatron") || Key == TEXT("bartender") || Key == TEXT("patron"))
	{
		OutRole = ESpaceNpcRole::CantinaPatron;
		return true;
	}
	if (Key == TEXT("soukmerchant") || Key == TEXT("water_merchant"))
	{
		OutRole = ESpaceNpcRole::SoukMerchant;
		return true;
	}
	if (Key == TEXT("salvagetinker") || Key == TEXT("scrapper"))
	{
		OutRole = ESpaceNpcRole::SalvageTinker;
		return true;
	}
	if (Key == TEXT("desertcantinaregular"))
	{
		OutRole = ESpaceNpcRole::DesertCantinaRegular;
		return true;
	}
	if (Key == TEXT("homesteadresident") || Key == TEXT("farmer"))
	{
		OutRole = ESpaceNpcRole::HomesteadResident;
		return true;
	}
	if (Key == TEXT("baseengineer") || Key == TEXT("engineer"))
	{
		OutRole = ESpaceNpcRole::BaseEngineer;
		return true;
	}
	if (Key == TEXT("cargohandler") || Key == TEXT("cargo_loader"))
	{
		OutRole = ESpaceNpcRole::CargoHandler;
		return true;
	}
	return false;
}

FName FSpaceNpcDailySchedule::ActivityToName(ESpaceNpcActivity InActivity)
{
	switch (InActivity)
	{
	case ESpaceNpcActivity::Commute:         { static const FName V(TEXT("Commute"));         return V; }
	case ESpaceNpcActivity::Work:            { static const FName V(TEXT("Work"));            return V; }
	case ESpaceNpcActivity::EatDrink:        { static const FName V(TEXT("EatDrink"));        return V; }
	case ESpaceNpcActivity::Socialize:       { static const FName V(TEXT("Socialize"));       return V; }
	case ESpaceNpcActivity::BrowseShop:      { static const FName V(TEXT("BrowseShop"));      return V; }
	case ESpaceNpcActivity::CarryCargo:      { static const FName V(TEXT("CarryCargo"));      return V; }
	case ESpaceNpcActivity::InspectTerminal: { static const FName V(TEXT("InspectTerminal")); return V; }
	case ESpaceNpcActivity::SitRest:         { static const FName V(TEXT("SitRest"));         return V; }
	case ESpaceNpcActivity::RideTransit:     { static const FName V(TEXT("RideTransit"));     return V; }
	case ESpaceNpcActivity::RideElevator:    { static const FName V(TEXT("RideElevator"));    return V; }
	case ESpaceNpcActivity::Patrol:          { static const FName V(TEXT("Patrol"));          return V; }
	default:                                 return NAME_None;
	}
}

FSpaceNpcPersonality FSpaceNpcDailySchedule::MakeDeterministicPersonality(int32 InNpcId, ESpaceNpcRole InRole)
{
	const uint32 BaseSeed = HashUint32(static_cast<uint32>(InNpcId) ^ (static_cast<uint32>(InRole) * 0x45D9F3Bu));

	FSpaceNpcPersonality Out;
	// Shift start/end jitter strictly within [-0.75, +0.75] hours.
	const float ShiftUnit = HashToUnitFloat(BaseSeed + 11u);
	Out.ShiftOffsetHours = FMath::Lerp(MinShiftOffsetHours, MaxShiftOffsetHours, ShiftUnit);

	// Smart-Object dwell duration strictly within [20.0, 90.0] seconds.
	const float DwellUnit = HashToUnitFloat(BaseSeed + 23u);
	Out.DwellDurationSec = FMath::Lerp(MinDwellDurationSec, MaxDwellDurationSec, DwellUnit);

	// Venue propensities with subtle role flavor, clamped strictly in [0..1].
	float BarBias = 0.0f;
	float DinerBias = 0.0f;
	float PlazaBias = 0.0f;
	float KioskBias = 0.0f;
	if (InRole == ESpaceNpcRole::CantinaPatron || InRole == ESpaceNpcRole::DesertCantinaRegular || InRole == ESpaceNpcRole::UnderworldFixer)
	{
		BarBias = 0.18f;
	}
	else if (InRole == ESpaceNpcRole::CorporateAnalyst || InRole == ESpaceNpcRole::IndustrialTech || InRole == ESpaceNpcRole::DockWorker)
	{
		DinerBias = 0.14f;
	}
	else if (InRole == ESpaceNpcRole::CivicOfficial || InRole == ESpaceNpcRole::HomesteadResident)
	{
		PlazaBias = 0.15f;
	}
	else if (InRole == ESpaceNpcRole::TransitCommuter || InRole == ESpaceNpcRole::MarketVendor || InRole == ESpaceNpcRole::SoukMerchant)
	{
		KioskBias = 0.16f;
	}

	Out.BarPropensity = ClampUnit(HashToUnitFloat(BaseSeed + 37u) * 0.85f + BarBias);
	Out.DinerPropensity = ClampUnit(HashToUnitFloat(BaseSeed + 53u) * 0.85f + DinerBias);
	Out.PlazaPropensity = ClampUnit(HashToUnitFloat(BaseSeed + 71u) * 0.85f + PlazaBias);
	Out.KioskPropensity = ClampUnit(HashToUnitFloat(BaseSeed + 89u) * 0.85f + KioskBias);

	Out.Sociability = ClampUnit(HashToUnitFloat(BaseSeed + 101u));
	Out.PaceBias = ClampUnit(HashToUnitFloat(BaseSeed + 127u));
	Out.ErrandPhaseOffset01 = HashToUnitFloat(BaseSeed + 149u);

	const float MoodRoll = HashToUnitFloat(BaseSeed + 173u);
	if (InRole == ESpaceNpcRole::UnderworldFixer || InRole == ESpaceNpcRole::DesertCantinaRegular)
	{
		if (MoodRoll < 0.30f)      Out.BaselineMood = ESpaceConversationMood::Neutral;
		else if (MoodRoll < 0.55f) Out.BaselineMood = ESpaceConversationMood::Defensive;
		else if (MoodRoll < 0.80f) Out.BaselineMood = ESpaceConversationMood::Cheerful;
		else                       Out.BaselineMood = ESpaceConversationMood::Angry;
	}
	else
	{
		if (MoodRoll < 0.48f)      Out.BaselineMood = ESpaceConversationMood::Neutral;
		else if (MoodRoll < 0.82f) Out.BaselineMood = ESpaceConversationMood::Cheerful;
		else if (MoodRoll < 0.94f) Out.BaselineMood = ESpaceConversationMood::Defensive;
		else                       Out.BaselineMood = ESpaceConversationMood::Angry;
	}

	return Out;
}

FSpaceNpcProfile FSpaceNpcDailySchedule::MakeProfile(int32 InNpcId, ESpaceNpcRole InRole)
{
	FSpaceNpcProfile Profile;
	Profile.NpcId = InNpcId;
	Profile.Role = InRole;
	Profile.Personality = MakeDeterministicPersonality(InNpcId, InRole);
	return Profile;
}

void FSpaceNpcDailySchedule::EvaluateNpc(
	const FSpaceNpcProfile& InProfile,
	double InTimeOfDayHours,
	FSpaceNpcScheduleDecision& OutDecision) const
{
	const float ClampedOffset = FMath::Clamp(
		InProfile.Personality.ShiftOffsetHours,
		MinShiftOffsetHours,
		MaxShiftOffsetHours);

	const double WrappedClock = NormalizeTimeOfDayHours(InTimeOfDayHours);
	const double EffectiveHour = NormalizeTimeOfDayHours(WrappedClock + static_cast<double>(ClampedOffset));

	int32 BlockCount = 0;
	const FScheduleBlock* Blocks = GetRoleScheduleTable(InProfile.Role, BlockCount);

	const FScheduleBlock* ActiveBlock = &Blocks[0];
	for (int32 BlockIdx = 0; BlockIdx < BlockCount; ++BlockIdx)
	{
		const FScheduleBlock& Cand = Blocks[BlockIdx];
		if (EffectiveHour >= static_cast<double>(Cand.StartHour) && EffectiveHour < static_cast<double>(Cand.EndHour))
		{
			ActiveBlock = &Cand;
			break;
		}
	}

	const double BlockSpanHours = FMath::Max(0.05, static_cast<double>(ActiveBlock->EndHour - ActiveBlock->StartHour));
	const float BlockProgress = FMath::Clamp(
		static_cast<float>((EffectiveHour - static_cast<double>(ActiveBlock->StartHour)) / BlockSpanHours),
		0.0f,
		1.0f);

	// Continuous sub-block micro-cycle driven by ErrandPhaseOffset01 and time-of-day
	// so citizens sharing a role stagger naturally across primary & secondary activities.
	const double CyclePos = EffectiveHour * 2.0 + static_cast<double>(InProfile.Personality.ErrandPhaseOffset01) * 4.0;
	const int32 MicroSlice = static_cast<int32>(FMath::FloorToDouble(CyclePos));
	const uint32 SliceHash = HashUint32(
		static_cast<uint32>(InProfile.NpcId * 73856093) ^
		static_cast<uint32>(MicroSlice * 19349663) ^
		static_cast<uint32>(InProfile.Role));
	const float SliceRoll = HashToUnitFloat(SliceHash);

	ESpaceNpcActivity ChosenActivity = ActiveBlock->Primary;
	if (ActiveBlock->SecondaryWeight > 0.0f && SliceRoll < ActiveBlock->SecondaryWeight)
	{
		ChosenActivity = ActiveBlock->Secondary;
	}

	// Sociability nudges solo non-overnight SitRest / BrowseShop occasionally toward Socialize.
	if (!ActiveBlock->bOvernightRest
		&& (ChosenActivity == ESpaceNpcActivity::SitRest || ChosenActivity == ESpaceNpcActivity::BrowseShop)
		&& InProfile.Personality.Sociability > 0.72f
		&& HashToUnitFloat(SliceHash + 19u) < 0.30f)
	{
		ChosenActivity = ESpaceNpcActivity::Socialize;
	}

	const ESpaceNpcRegion Region = GetRoleRegion(InProfile.Role);

	OutDecision.NpcId = InProfile.NpcId;
	OutDecision.Role = InProfile.Role;
	OutDecision.Region = Region;
	OutDecision.EffectiveLocalHour = EffectiveHour;
	OutDecision.Activity = ChosenActivity;
	OutDecision.bOvernightRest = ActiveBlock->bOvernightRest;
	OutDecision.bPrefersPairedSocialSlot =
		(ChosenActivity == ESpaceNpcActivity::Socialize || ChosenActivity == ESpaceNpcActivity::EatDrink);
	OutDecision.DwellDurationSec = FMath::Clamp(
		InProfile.Personality.DwellDurationSec,
		MinDwellDurationSec,
		MaxDwellDurationSec);
	OutDecision.BlockProgress01 = BlockProgress;

	PopulateSlotPreferences(
		InProfile,
		Region,
		ChosenActivity,
		ActiveBlock->bOvernightRest,
		EffectiveHour,
		OutDecision.PreferredSlotKinds,
		OutDecision.PreferredPropFamilies);

	const FName TopSlotKind = OutDecision.PreferredSlotKinds.Num() > 0
		? OutDecision.PreferredSlotKinds[0]
		: SpaceNpcSlotIds::SitPlazaBench();

	OutDecision.SuggestedHeldProp = ResolveHeldPropForActivity(
		InProfile.Role,
		Region,
		ChosenActivity,
		TopSlotKind,
		EffectiveHour);

	// Resolve locomotion overlay & target speed cap for traveling/performing this activity.
	FSpaceLocomotionContext LocoCtx;
	LocoCtx.Activity = ChosenActivity;
	LocoCtx.ActiveSlotKind = TopSlotKind;
	LocoCtx.bInActiveSlot = false; // Travelling toward or operating mobile phase by default.
	LocoCtx.bCarryingCargoCrate = (ChosenActivity == ESpaceNpcActivity::CarryCargo);
	LocoCtx.bHoldingDrink = IsDrinkHeldProp(OutDecision.SuggestedHeldProp);
	LocoCtx.bHurrying = (ChosenActivity == ESpaceNpcActivity::Commute
		|| ChosenActivity == ESpaceNpcActivity::RideTransit
		|| ChosenActivity == ESpaceNpcActivity::RideElevator)
		&& (InProfile.Personality.PaceBias > 0.45f);
	LocoCtx.Urgency01 = InProfile.Personality.PaceBias * 0.65f;

	if (ChosenActivity == ESpaceNpcActivity::Patrol && InProfile.Role == ESpaceNpcRole::UnderworldFixer)
	{
		LocoCtx.ArmedState = ESpaceNpcArmedState::Unarmed;
	}

	const FSpaceLocomotionLayerSpec LayerSpec = ResolveLocomotionLayer(LocoCtx);
	OutDecision.SuggestedOverlay = LayerSpec.Overlay;
	OutDecision.TargetSpeedCmPerSec = LayerSpec.MaxSpeedCmPerSec;
}

FSpaceNpcScheduleDecision FSpaceNpcDailySchedule::EvaluateNpc(
	const FSpaceNpcProfile& InProfile,
	double InTimeOfDayHours) const
{
	FSpaceNpcScheduleDecision Decision;
	EvaluateNpc(InProfile, InTimeOfDayHours, Decision);
	return Decision;
}

void FSpaceNpcDailySchedule::StepPopulation(
	const TArray<FSpaceNpcProfile>& InProfiles,
	double InTimeOfDayHours,
	TArray<FSpaceNpcScheduleDecision>& InOutDecisions) const
{
	const int32 NumProfiles = InProfiles.Num();
	if (InOutDecisions.Num() != NumProfiles)
	{
		InOutDecisions.SetNum(NumProfiles);
	}

	for (int32 ProfileIdx = 0; ProfileIdx < NumProfiles; ++ProfileIdx)
	{
		EvaluateNpc(InProfiles[ProfileIdx], InTimeOfDayHours, InOutDecisions[ProfileIdx]);
	}
}

FSpaceLocomotionLayerSpec FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay InOverlay)
{
	static const FName TagUnarmed(TEXT("PSDB_UnarmedLocomotion"));
	static const FName TagCarry(TEXT("PSDB_CarryCargoCrate"));
	static const FName TagHoldDrink(TEXT("PSDB_CivilianHoldProp"));
	static const FName TagRifleLow(TEXT("PSDB_RifleLowReady"));
	static const FName TagRifleAim(TEXT("PSDB_RifleADS"));
	static const FName TagCover(TEXT("PSDB_CombatCover"));
	static const FName TagHandToHand(TEXT("PSDB_HandToHandGuard"));
	static const FName TagSeated(TEXT("PSDB_SeatedContextual"));
	static const FName TagWallPanel(TEXT("PSDB_StandingContextual"));

	FSpaceLocomotionLayerSpec Spec;
	Spec.Overlay = InOverlay;

	switch (InOverlay)
	{
	case ESpaceLocomotionOverlay::RelaxedWalk:
		Spec.MaxSpeedCmPerSec = 135.0f;
		Spec.MaxAccelCmPerSec2 = 380.0f;
		Spec.TurnRateDegPerSec = 240.0f;
		Spec.InertializationBlendSec = 0.22f;
		Spec.PoseSearchDatabaseTag = TagUnarmed;
		break;

	case ESpaceLocomotionOverlay::BriskWalk:
		Spec.MaxSpeedCmPerSec = 185.0f;
		Spec.MaxAccelCmPerSec2 = 460.0f;
		Spec.TurnRateDegPerSec = 270.0f;
		Spec.InertializationBlendSec = 0.20f;
		Spec.PoseSearchDatabaseTag = TagUnarmed;
		break;

	case ESpaceLocomotionOverlay::Jog:
		Spec.MaxSpeedCmPerSec = 360.0f;
		Spec.MaxAccelCmPerSec2 = 680.0f;
		Spec.TurnRateDegPerSec = 320.0f;
		Spec.InertializationBlendSec = 0.18f;
		Spec.PoseSearchDatabaseTag = TagUnarmed;
		break;

	case ESpaceLocomotionOverlay::CarryCargoCrateTwoHand:
		Spec.MaxSpeedCmPerSec = 110.0f;
		Spec.MaxAccelCmPerSec2 = 260.0f;
		Spec.TurnRateDegPerSec = 160.0f;
		Spec.InertializationBlendSec = 0.26f;
		Spec.bUseUpperBodyOverlay = true;
		Spec.bRequiresLeftHandIK = true;
		Spec.bRequiresRightHandIK = true;
		Spec.PoseSearchDatabaseTag = TagCarry;
		break;

	case ESpaceLocomotionOverlay::HoldDrinkGlass:
		Spec.MaxSpeedCmPerSec = 120.0f;
		Spec.MaxAccelCmPerSec2 = 300.0f;
		Spec.TurnRateDegPerSec = 200.0f;
		Spec.InertializationBlendSec = 0.24f;
		Spec.bUseUpperBodyOverlay = true;
		Spec.bRequiresRightHandIK = true;
		Spec.PoseSearchDatabaseTag = TagHoldDrink;
		break;

	case ESpaceLocomotionOverlay::ArmedPatrolRifleLow:
		Spec.MaxSpeedCmPerSec = 150.0f;
		Spec.MaxAccelCmPerSec2 = 440.0f;
		Spec.TurnRateDegPerSec = 260.0f;
		Spec.InertializationBlendSec = 0.20f;
		Spec.bUseUpperBodyOverlay = true;
		Spec.bRequiresLeftHandIK = true;
		Spec.bRequiresRightHandIK = true;
		Spec.PoseSearchDatabaseTag = TagRifleLow;
		break;

	case ESpaceLocomotionOverlay::ArmedAimRifle:
		Spec.MaxSpeedCmPerSec = 125.0f;
		Spec.MaxAccelCmPerSec2 = 500.0f;
		Spec.TurnRateDegPerSec = 340.0f;
		Spec.InertializationBlendSec = 0.18f;
		Spec.bUseUpperBodyOverlay = true;
		Spec.bRequiresLeftHandIK = true;
		Spec.bRequiresRightHandIK = true;
		Spec.PoseSearchDatabaseTag = TagRifleAim;
		break;

	case ESpaceLocomotionOverlay::CombatCoverLow:
		Spec.MaxSpeedCmPerSec = 90.0f;
		Spec.MaxAccelCmPerSec2 = 340.0f;
		Spec.TurnRateDegPerSec = 280.0f;
		Spec.InertializationBlendSec = 0.22f;
		Spec.bUseUpperBodyOverlay = true;
		Spec.PoseSearchDatabaseTag = TagCover;
		break;

	case ESpaceLocomotionOverlay::CombatCoverHigh:
		Spec.MaxSpeedCmPerSec = 105.0f;
		Spec.MaxAccelCmPerSec2 = 380.0f;
		Spec.TurnRateDegPerSec = 300.0f;
		Spec.InertializationBlendSec = 0.20f;
		Spec.bUseUpperBodyOverlay = true;
		Spec.PoseSearchDatabaseTag = TagCover;
		break;

	case ESpaceLocomotionOverlay::HandToHandGuard:
		Spec.MaxSpeedCmPerSec = 165.0f;
		Spec.MaxAccelCmPerSec2 = 540.0f;
		Spec.TurnRateDegPerSec = 360.0f;
		Spec.InertializationBlendSec = 0.18f;
		Spec.bUseUpperBodyOverlay = true;
		Spec.PoseSearchDatabaseTag = TagHandToHand;
		break;

	case ESpaceLocomotionOverlay::SeatedPilotPrimary:
		Spec.MaxSpeedCmPerSec = 0.0f;
		Spec.MaxAccelCmPerSec2 = 0.0f;
		Spec.TurnRateDegPerSec = 0.0f;
		Spec.InertializationBlendSec = 0.25f;
		Spec.bIsSeated = true;
		Spec.bIsStationaryInteraction = true;
		Spec.bUseUpperBodyOverlay = true;
		Spec.bRequiresLeftHandIK = true;
		Spec.bRequiresRightHandIK = true;
		Spec.bAllowTurnInPlace = false;
		Spec.bAllowFootLockIK = false;
		Spec.PoseSearchDatabaseTag = TagSeated;
		break;

	case ESpaceLocomotionOverlay::SeatedEngineeringSecondary:
		Spec.MaxSpeedCmPerSec = 0.0f;
		Spec.MaxAccelCmPerSec2 = 0.0f;
		Spec.TurnRateDegPerSec = 0.0f;
		Spec.InertializationBlendSec = 0.25f;
		Spec.bIsSeated = true;
		Spec.bIsStationaryInteraction = true;
		Spec.bUseUpperBodyOverlay = true;
		Spec.bRequiresLeftHandIK = true;
		Spec.bRequiresRightHandIK = true;
		Spec.bAllowTurnInPlace = false;
		Spec.bAllowFootLockIK = false;
		Spec.PoseSearchDatabaseTag = TagSeated;
		break;

	case ESpaceLocomotionOverlay::SeatedBarDrink:
		Spec.MaxSpeedCmPerSec = 0.0f;
		Spec.MaxAccelCmPerSec2 = 0.0f;
		Spec.TurnRateDegPerSec = 0.0f;
		Spec.InertializationBlendSec = 0.24f;
		Spec.bIsSeated = true;
		Spec.bIsStationaryInteraction = true;
		Spec.bUseUpperBodyOverlay = true;
		Spec.bRequiresRightHandIK = true;
		Spec.bAllowTurnInPlace = false;
		Spec.bAllowFootLockIK = false;
		Spec.PoseSearchDatabaseTag = TagSeated;
		break;

	case ESpaceLocomotionOverlay::SeatedDinerEat:
		Spec.MaxSpeedCmPerSec = 0.0f;
		Spec.MaxAccelCmPerSec2 = 0.0f;
		Spec.TurnRateDegPerSec = 0.0f;
		Spec.InertializationBlendSec = 0.24f;
		Spec.bIsSeated = true;
		Spec.bIsStationaryInteraction = true;
		Spec.bUseUpperBodyOverlay = true;
		Spec.bRequiresLeftHandIK = true;
		Spec.bRequiresRightHandIK = true;
		Spec.bAllowTurnInPlace = false;
		Spec.bAllowFootLockIK = false;
		Spec.PoseSearchDatabaseTag = TagSeated;
		break;

	case ESpaceLocomotionOverlay::SeatedTransitIdle:
		Spec.MaxSpeedCmPerSec = 0.0f;
		Spec.MaxAccelCmPerSec2 = 0.0f;
		Spec.TurnRateDegPerSec = 0.0f;
		Spec.InertializationBlendSec = 0.24f;
		Spec.bIsSeated = true;
		Spec.bIsStationaryInteraction = true;
		Spec.bAllowTurnInPlace = false;
		Spec.bAllowFootLockIK = false;
		Spec.PoseSearchDatabaseTag = TagSeated;
		break;

	case ESpaceLocomotionOverlay::OperateWallPanel:
	default:
		Spec.Overlay = ESpaceLocomotionOverlay::OperateWallPanel;
		Spec.MaxSpeedCmPerSec = 0.0f;
		Spec.MaxAccelCmPerSec2 = 0.0f;
		Spec.TurnRateDegPerSec = 0.0f;
		Spec.InertializationBlendSec = 0.22f;
		Spec.bIsSeated = false;
		Spec.bIsStationaryInteraction = true;
		Spec.bUseUpperBodyOverlay = true;
		Spec.bRequiresRightHandIK = true;
		Spec.bAllowTurnInPlace = false;
		Spec.bAllowFootLockIK = true;
		Spec.PoseSearchDatabaseTag = TagWallPanel;
		break;
	}

	return Spec;
}

ESpaceLocomotionOverlay FSpaceNpcDailySchedule::ResolveLocomotionOverlay(const FSpaceLocomotionContext& InContext)
{
	// 1. Tactical combat cover takes highest precedence.
	if (InContext.CoverState == ESpaceNpcCoverState::LowCover)
	{
		return ESpaceLocomotionOverlay::CombatCoverLow;
	}
	if (InContext.CoverState == ESpaceNpcCoverState::HighCover)
	{
		return ESpaceLocomotionOverlay::CombatCoverHigh;
	}

	// 2. Active armed / close-quarters combat stances.
	if (InContext.ArmedState == ESpaceNpcArmedState::RifleAiming)
	{
		return ESpaceLocomotionOverlay::ArmedAimRifle;
	}
	if (InContext.ArmedState == ESpaceNpcArmedState::HandToHand)
	{
		return ESpaceLocomotionOverlay::HandToHandGuard;
	}
	if (InContext.ArmedState == ESpaceNpcArmedState::RifleLowReady)
	{
		return ESpaceLocomotionOverlay::ArmedPatrolRifleLow;
	}

	// 3. Docked / seated / wall-panel Smart-Object interactions.
	if (InContext.bInActiveSlot)
	{
		const FName Slot = InContext.ActiveSlotKind;
		if (Slot == SpaceNpcSlotIds::SitPilotHelm())
		{
			return ESpaceLocomotionOverlay::SeatedPilotPrimary;
		}
		if (Slot == SpaceNpcSlotIds::SitEngineeringChair())
		{
			return ESpaceLocomotionOverlay::SeatedEngineeringSecondary;
		}
		if (Slot == SpaceNpcSlotIds::SitBarStoolHigh())
		{
			return ESpaceLocomotionOverlay::SeatedBarDrink;
		}
		if (Slot == SpaceNpcSlotIds::SitDinerBooth())
		{
			return ESpaceLocomotionOverlay::SeatedDinerEat;
		}
		if (Slot == SpaceNpcSlotIds::SitFloorCushion() || Slot == SpaceNpcSlotIds::SitOfficeChair())
		{
			if (InContext.Activity == ESpaceNpcActivity::EatDrink)
			{
				return InContext.bHoldingDrink
					? ESpaceLocomotionOverlay::SeatedBarDrink
					: ESpaceLocomotionOverlay::SeatedDinerEat;
			}
			if (Slot == SpaceNpcSlotIds::SitOfficeChair() && InContext.Activity == ESpaceNpcActivity::Work)
			{
				return ESpaceLocomotionOverlay::SeatedEngineeringSecondary;
			}
			return ESpaceLocomotionOverlay::SeatedTransitIdle;
		}
		if (Slot == SpaceNpcSlotIds::SitTransitBench()
			|| Slot == SpaceNpcSlotIds::SitPlazaBench()
			|| Slot == SpaceNpcSlotIds::SitLoungeLow()
			|| Slot == SpaceNpcSlotIds::LieBunkSleep())
		{
			return InContext.bHoldingDrink
				? ESpaceLocomotionOverlay::SeatedBarDrink
				: ESpaceLocomotionOverlay::SeatedTransitIdle;
		}
		if (Slot == SpaceNpcSlotIds::StandButtonPress()
			|| Slot == SpaceNpcSlotIds::StandConsoleOperate()
			|| Slot == SpaceNpcSlotIds::StandKioskBrowse()
			|| Slot == SpaceNpcSlotIds::StandWorkbenchRepair()
			|| Slot == SpaceNpcSlotIds::StandVendorCounter()
			|| Slot == SpaceNpcSlotIds::StandElevatorRide())
		{
			return ESpaceLocomotionOverlay::OperateWallPanel;
		}
	}

	// 4. Mobile prop-carry overlays.
	if (InContext.bCarryingCargoCrate)
	{
		return ESpaceLocomotionOverlay::CarryCargoCrateTwoHand;
	}
	if (InContext.bHoldingDrink)
	{
		return ESpaceLocomotionOverlay::HoldDrinkGlass;
	}

	// 5. Unarmed civilian gait speed tiers.
	if (InContext.bSprintingOrJogging || InContext.Urgency01 >= 0.75f)
	{
		return ESpaceLocomotionOverlay::Jog;
	}
	if (InContext.bHurrying
		|| InContext.Urgency01 >= 0.35f
		|| InContext.Activity == ESpaceNpcActivity::Commute
		|| InContext.Activity == ESpaceNpcActivity::Patrol)
	{
		return ESpaceLocomotionOverlay::BriskWalk;
	}

	return ESpaceLocomotionOverlay::RelaxedWalk;
}

FSpaceLocomotionLayerSpec FSpaceNpcDailySchedule::ResolveLocomotionLayer(const FSpaceLocomotionContext& InContext)
{
	return GetLocomotionLayerSpec(ResolveLocomotionOverlay(InContext));
}

// =============================================================================
// FSpaceConversationDirector
// =============================================================================

void FSpaceConversationDirector::Reset()
{
	Groups.Reset();
	GroupIdToIndex.Reset();
	NpcIdToGroupId.Reset();
	NextGroupId = 1;
}

int32 FSpaceConversationDirector::CreateGroup(
	const TArray<int32>& InMemberNpcIds,
	ESpaceConversationFormation InFormation,
	FName InAnchorSlotKindOrFamily,
	ESpaceConversationMood InMood,
	const FVector& InAnchorWorldCm,
	uint32 InDeterministicSeed)
{
	const int32 MemberCount = InMemberNpcIds.Num();
	if (MemberCount < MinGroupSize || MemberCount > MaxGroupSize)
	{
		return INDEX_NONE;
	}

	// Reject invalid or duplicate member IDs before mutating state.
	for (int32 CheckIdx = 0; CheckIdx < MemberCount; ++CheckIdx)
	{
		const int32 NpcId = InMemberNpcIds[CheckIdx];
		if (NpcId == INDEX_NONE)
		{
			return INDEX_NONE;
		}
		for (int32 OtherIdx = CheckIdx + 1; OtherIdx < MemberCount; ++OtherIdx)
		{
			if (InMemberNpcIds[OtherIdx] == NpcId)
			{
				return INDEX_NONE;
			}
		}
	}

	FName ResolvedSlotKind = NAME_None;
	FName ResolvedFamily = NAME_None;
	if (InFormation == ESpaceConversationFormation::Seated)
	{
		if (!SpaceNpcSlotIds::IsPairedConversationAnchor(InAnchorSlotKindOrFamily))
		{
			return INDEX_NONE;
		}
		if (SpaceNpcSlotIds::IsCanonicalSlotKind(InAnchorSlotKindOrFamily))
		{
			ResolvedSlotKind = InAnchorSlotKindOrFamily;
			ResolvedFamily = SpaceNpcSlotIds::PrimaryPropFamilyForSlotKind(InAnchorSlotKindOrFamily);
		}
		else
		{
			ResolvedFamily = InAnchorSlotKindOrFamily;
			ResolvedSlotKind = SpaceNpcSlotIds::SlotKindForPropFamily(InAnchorSlotKindOrFamily, false);
		}
	}

	// Remove any member from a prior group cleanly so an NPC is never double-booked.
	for (int32 MemberIdx = 0; MemberIdx < MemberCount; ++MemberIdx)
	{
		if (NpcIdToGroupId.Contains(InMemberNpcIds[MemberIdx]))
		{
			RemoveNpcFromGroup(InMemberNpcIds[MemberIdx]);
		}
	}

	const int32 NewGroupId = NextGroupId++;
	const int32 GroupIndex = Groups.Emplace();
	FSpaceConversationGroup& NewGroup = Groups[GroupIndex];

	NewGroup.GroupId = NewGroupId;
	NewGroup.Formation = InFormation;
	NewGroup.State = ESpaceConversationGroupState::Active;
	NewGroup.Mood = InMood;
	NewGroup.AnchorSlotKind = ResolvedSlotKind;
	NewGroup.AnchorPropFamily = ResolvedFamily;
	NewGroup.AnchorWorldCm = InAnchorWorldCm;
	NewGroup.ActiveSpeakerIndex = 0;
	NewGroup.CompletedTurnCount = 0;
	NewGroup.TurnElapsedSec = 0.0f;
	NewGroup.GroupElapsedSec = 0.0f;
	NewGroup.YieldElapsedSec = 0.0f;

	uint32 SeedMix = InDeterministicSeed != 0u
		? InDeterministicSeed
		: (static_cast<uint32>(NewGroupId) * 0x9E3779B1u);
	for (int32 MemberIdx = 0; MemberIdx < MemberCount; ++MemberIdx)
	{
		SeedMix ^= HashUint32(static_cast<uint32>(InMemberNpcIds[MemberIdx]) + static_cast<uint32>(MemberIdx) * 31u);
	}
	NewGroup.TurnSeed = SeedMix | 1u;
	NewGroup.CurrentTurnDurationSec = ComputeTurnDurationSec(NewGroup.TurnSeed);

	NewGroup.Members.Reserve(MemberCount);
	for (int32 MemberIdx = 0; MemberIdx < MemberCount; ++MemberIdx)
	{
		FSpaceConversationMemberState& Member = NewGroup.Members.Emplace_GetRef();
		Member.NpcId = InMemberNpcIds[MemberIdx];
		Member.bIsSpeaking = (MemberIdx == 0);
		Member.bYieldingToPlayer = false;
		Member.TurnsSpoken = (MemberIdx == 0) ? 1 : 0;
		Member.Gesture = Member.bIsSpeaking
			? PickSpeakerGesture(InMood, InFormation, ResolvedSlotKind, NewGroup.TurnSeed)
			: PickListenerGesture(InMood, InFormation, ResolvedSlotKind, HashUint32(NewGroup.TurnSeed + static_cast<uint32>(MemberIdx) * 17u));

		NpcIdToGroupId.Add(Member.NpcId, NewGroupId);
	}

	GroupIdToIndex.Add(NewGroupId, GroupIndex);
	RefreshGroupExpressions(NewGroup);
	return NewGroupId;
}

int32 FSpaceConversationDirector::FormGroupsFromCandidates(
	const TArray<FSpaceConversationCandidate>& InCandidates,
	float InMaxStandingPairRadiusCm,
	uint32 InDeterministicSeed)
{
	const int32 CandidateCount = InCandidates.Num();
	if (CandidateCount < MinGroupSize)
	{
		return 0;
	}

	TArray<bool> Assigned;
	Assigned.Init(false, CandidateCount);

	int32 GroupsCreated = 0;

	// Pass 1: Form paired seated clusters sharing the same AnchorPropInstanceId.
	TMap<int32, TArray<int32>> SeatedBuckets;
	for (int32 CandIdx = 0; CandIdx < CandidateCount; ++CandIdx)
	{
		const FSpaceConversationCandidate& Cand = InCandidates[CandIdx];
		if (Cand.NpcId == INDEX_NONE || NpcIdToGroupId.Contains(Cand.NpcId))
		{
			Assigned[CandIdx] = true;
			continue;
		}
		if (Cand.bIsSeated
			&& Cand.AnchorPropInstanceId != INDEX_NONE
			&& SpaceNpcSlotIds::IsPairedConversationAnchor(Cand.SlotKindOrFamily))
		{
			SeatedBuckets.FindOrAdd(Cand.AnchorPropInstanceId).Add(CandIdx);
		}
	}

	for (const TPair<int32, TArray<int32>>& BucketPair : SeatedBuckets)
	{
		const TArray<int32>& Indices = BucketPair.Value;
		int32 Cursor = 0;
		while (Cursor + MinGroupSize <= Indices.Num())
		{
			const int32 Remaining = Indices.Num() - Cursor;
			const int32 ClusterSize = (Remaining == 3) ? 3 : 2;

			TArray<int32> MemberIds;
			MemberIds.Reserve(ClusterSize);
			FVector Centroid = FVector::ZeroVector;
			for (int32 SubIdx = 0; SubIdx < ClusterSize; ++SubIdx)
			{
				const int32 CandIdx = Indices[Cursor + SubIdx];
				Assigned[CandIdx] = true;
				MemberIds.Add(InCandidates[CandIdx].NpcId);
				Centroid += InCandidates[CandIdx].WorldLocationCm;
			}
			Centroid /= static_cast<double>(ClusterSize);

			const FSpaceConversationCandidate& Lead = InCandidates[Indices[Cursor]];
			const uint32 Seed = HashUint32(InDeterministicSeed + static_cast<uint32>(GroupsCreated + 1) * 97u);
			if (CreateGroup(
				MemberIds,
				ESpaceConversationFormation::Seated,
				Lead.SlotKindOrFamily,
				Lead.PreferredMood,
				Centroid,
				Seed) != INDEX_NONE)
			{
				++GroupsCreated;
			}
			Cursor += ClusterSize;
		}
	}

	// Pass 2: Form 2-3 NPC standing spatial clusters within InMaxStandingPairRadiusCm.
	const double MaxDistSqCm = static_cast<double>(FMath::Max(10.0f, InMaxStandingPairRadiusCm))
		* static_cast<double>(FMath::Max(10.0f, InMaxStandingPairRadiusCm));

	for (int32 AnchorIdx = 0; AnchorIdx < CandidateCount; ++AnchorIdx)
	{
		if (Assigned[AnchorIdx] || InCandidates[AnchorIdx].bIsSeated)
		{
			continue;
		}

		TArray<int32> ClusterIndices;
		ClusterIndices.Add(AnchorIdx);
		const FVector AnchorPos = InCandidates[AnchorIdx].WorldLocationCm;

		for (int32 PeerIdx = AnchorIdx + 1; PeerIdx < CandidateCount && ClusterIndices.Num() < MaxGroupSize; ++PeerIdx)
		{
			if (Assigned[PeerIdx] || InCandidates[PeerIdx].bIsSeated)
			{
				continue;
			}
			const double DistSq = FVector::DistSquared(AnchorPos, InCandidates[PeerIdx].WorldLocationCm);
			if (DistSq <= MaxDistSqCm)
			{
				ClusterIndices.Add(PeerIdx);
			}
		}

		if (ClusterIndices.Num() >= MinGroupSize)
		{
			TArray<int32> MemberIds;
			MemberIds.Reserve(ClusterIndices.Num());
			FVector Centroid = FVector::ZeroVector;
			for (int32 SubIdx = 0; SubIdx < ClusterIndices.Num(); ++SubIdx)
			{
				const int32 CandIdx = ClusterIndices[SubIdx];
				Assigned[CandIdx] = true;
				MemberIds.Add(InCandidates[CandIdx].NpcId);
				Centroid += InCandidates[CandIdx].WorldLocationCm;
			}
			Centroid /= static_cast<double>(ClusterIndices.Num());

			const uint32 Seed = HashUint32(InDeterministicSeed + static_cast<uint32>(GroupsCreated + 1) * 193u);
			if (CreateGroup(
				MemberIds,
				ESpaceConversationFormation::Standing,
				NAME_None,
				InCandidates[AnchorIdx].PreferredMood,
				Centroid,
				Seed) != INDEX_NONE)
			{
				++GroupsCreated;
			}
		}
	}

	return GroupsCreated;
}

void FSpaceConversationDirector::Tick(float InDeltaSeconds)
{
	if (InDeltaSeconds <= 0.0f || !FMath::IsFinite(InDeltaSeconds))
	{
		return;
	}

	for (int32 GroupIdx = 0; GroupIdx < Groups.Num(); ++GroupIdx)
	{
		FSpaceConversationGroup& Group = Groups[GroupIdx];
		if (Group.State == ESpaceConversationGroupState::Disbanded || Group.Members.Num() < MinGroupSize)
		{
			continue;
		}

		Group.GroupElapsedSec += InDeltaSeconds;

		if (Group.State == ESpaceConversationGroupState::YieldingToPlayer)
		{
			Group.YieldElapsedSec += InDeltaSeconds;
			RefreshGroupExpressions(Group);
			continue;
		}

		Group.TurnElapsedSec += InDeltaSeconds;
		while (Group.TurnElapsedSec >= Group.CurrentTurnDurationSec)
		{
			Group.TurnElapsedSec -= Group.CurrentTurnDurationSec;
			Group.ActiveSpeakerIndex = (Group.ActiveSpeakerIndex + 1) % Group.Members.Num();
			++Group.CompletedTurnCount;
			Group.CurrentTurnDurationSec = ComputeTurnDurationSec(Group.TurnSeed);

			for (int32 MemberIdx = 0; MemberIdx < Group.Members.Num(); ++MemberIdx)
			{
				FSpaceConversationMemberState& Member = Group.Members[MemberIdx];
				Member.bIsSpeaking = (MemberIdx == Group.ActiveSpeakerIndex);
				Member.bYieldingToPlayer = false;
				if (Member.bIsSpeaking)
				{
					++Member.TurnsSpoken;
					Member.Gesture = PickSpeakerGesture(
						Group.Mood,
						Group.Formation,
						Group.AnchorSlotKind,
						HashUint32(Group.TurnSeed + static_cast<uint32>(Group.CompletedTurnCount) * 41u));
				}
				else
				{
					Member.Gesture = PickListenerGesture(
						Group.Mood,
						Group.Formation,
						Group.AnchorSlotKind,
						HashUint32(Group.TurnSeed + static_cast<uint32>(Group.CompletedTurnCount) * 67u + static_cast<uint32>(MemberIdx) * 19u));
				}
			}
		}

		RefreshGroupExpressions(Group);
	}
}

bool FSpaceConversationDirector::InterruptForPlayer(int32 InGroupId, const FVector& InPlayerWorldCm)
{
	const int32* FoundIdx = GroupIdToIndex.Find(InGroupId);
	if (FoundIdx == nullptr)
	{
		return false;
	}

	FSpaceConversationGroup& Group = Groups[*FoundIdx];
	if (Group.State == ESpaceConversationGroupState::Disbanded)
	{
		return false;
	}

	Group.State = ESpaceConversationGroupState::YieldingToPlayer;
	Group.PlayerFocusWorldCm = InPlayerWorldCm;
	Group.YieldElapsedSec = 0.0f;

	for (int32 MemberIdx = 0; MemberIdx < Group.Members.Num(); ++MemberIdx)
	{
		FSpaceConversationMemberState& Member = Group.Members[MemberIdx];
		Member.bIsSpeaking = false;
		Member.bYieldingToPlayer = true;
		Member.Gesture = (Group.Mood == ESpaceConversationMood::Cheerful)
			? ESpaceConversationGesture::NodAgree
			: ESpaceConversationGesture::IdleListen;
	}

	RefreshGroupExpressions(Group);
	return true;
}

bool FSpaceConversationDirector::ResumeAfterPlayer(int32 InGroupId)
{
	const int32* FoundIdx = GroupIdToIndex.Find(InGroupId);
	if (FoundIdx == nullptr)
	{
		return false;
	}

	FSpaceConversationGroup& Group = Groups[*FoundIdx];
	if (Group.State != ESpaceConversationGroupState::YieldingToPlayer || Group.Members.Num() < MinGroupSize)
	{
		return false;
	}

	Group.State = ESpaceConversationGroupState::Active;
	Group.TurnElapsedSec = 0.0f;
	Group.YieldElapsedSec = 0.0f;
	Group.ActiveSpeakerIndex = Group.ActiveSpeakerIndex % Group.Members.Num();
	Group.CurrentTurnDurationSec = ComputeTurnDurationSec(Group.TurnSeed);

	for (int32 MemberIdx = 0; MemberIdx < Group.Members.Num(); ++MemberIdx)
	{
		FSpaceConversationMemberState& Member = Group.Members[MemberIdx];
		Member.bYieldingToPlayer = false;
		Member.bIsSpeaking = (MemberIdx == Group.ActiveSpeakerIndex);
		Member.Gesture = Member.bIsSpeaking
			? PickSpeakerGesture(Group.Mood, Group.Formation, Group.AnchorSlotKind, Group.TurnSeed)
			: PickListenerGesture(Group.Mood, Group.Formation, Group.AnchorSlotKind, HashUint32(Group.TurnSeed + static_cast<uint32>(MemberIdx) * 29u));
	}

	RefreshGroupExpressions(Group);
	return true;
}

bool FSpaceConversationDirector::DisbandGroup(int32 InGroupId)
{
	const int32* FoundIdx = GroupIdToIndex.Find(InGroupId);
	if (FoundIdx == nullptr)
	{
		return false;
	}

	const int32 RemoveIdx = *FoundIdx;
	const FSpaceConversationGroup& TargetGroup = Groups[RemoveIdx];
	for (int32 MemberIdx = 0; MemberIdx < TargetGroup.Members.Num(); ++MemberIdx)
	{
		NpcIdToGroupId.Remove(TargetGroup.Members[MemberIdx].NpcId);
	}

	GroupIdToIndex.Remove(InGroupId);
	Groups.RemoveAtSwap(RemoveIdx, EAllowShrinking::No);
	if (RemoveIdx < Groups.Num())
	{
		GroupIdToIndex.Add(Groups[RemoveIdx].GroupId, RemoveIdx);
	}
	return true;
}

bool FSpaceConversationDirector::RemoveNpcFromGroup(int32 InNpcId)
{
	const int32* FoundGroupId = NpcIdToGroupId.Find(InNpcId);
	if (FoundGroupId == nullptr)
	{
		return false;
	}

	const int32 GroupId = *FoundGroupId;
	const int32* FoundGroupIdx = GroupIdToIndex.Find(GroupId);
	if (FoundGroupIdx == nullptr)
	{
		NpcIdToGroupId.Remove(InNpcId);
		return false;
	}

	FSpaceConversationGroup& Group = Groups[*FoundGroupIdx];
	int32 RemovedMemberIdx = INDEX_NONE;
	for (int32 MemberIdx = 0; MemberIdx < Group.Members.Num(); ++MemberIdx)
	{
		if (Group.Members[MemberIdx].NpcId == InNpcId)
		{
			RemovedMemberIdx = MemberIdx;
			break;
		}
	}

	NpcIdToGroupId.Remove(InNpcId);
	if (RemovedMemberIdx == INDEX_NONE)
	{
		return false;
	}

	if (Group.Members.Num() - 1 < MinGroupSize)
	{
		DisbandGroup(GroupId);
		return true;
	}

	Group.Members.RemoveAt(RemovedMemberIdx);
	if (Group.ActiveSpeakerIndex >= Group.Members.Num())
	{
		Group.ActiveSpeakerIndex = 0;
	}
	for (int32 MemberIdx = 0; MemberIdx < Group.Members.Num(); ++MemberIdx)
	{
		Group.Members[MemberIdx].bIsSpeaking =
			(Group.State == ESpaceConversationGroupState::Active && MemberIdx == Group.ActiveSpeakerIndex);
	}
	RefreshGroupExpressions(Group);
	return true;
}

const FSpaceConversationGroup* FSpaceConversationDirector::FindGroup(int32 InGroupId) const
{
	const int32* FoundIdx = GroupIdToIndex.Find(InGroupId);
	return (FoundIdx != nullptr) ? &Groups[*FoundIdx] : nullptr;
}

const FSpaceConversationGroup* FSpaceConversationDirector::FindGroupForNpc(int32 InNpcId) const
{
	const int32* FoundGroupId = NpcIdToGroupId.Find(InNpcId);
	return (FoundGroupId != nullptr) ? FindGroup(*FoundGroupId) : nullptr;
}

bool FSpaceConversationDirector::GetMemberState(int32 InNpcId, FSpaceConversationMemberState& OutState) const
{
	const FSpaceConversationGroup* Group = FindGroupForNpc(InNpcId);
	if (Group == nullptr)
	{
		return false;
	}

	for (int32 MemberIdx = 0; MemberIdx < Group->Members.Num(); ++MemberIdx)
	{
		if (Group->Members[MemberIdx].NpcId == InNpcId)
		{
			OutState = Group->Members[MemberIdx];
			return true;
		}
	}
	return false;
}

FSpaceConversationFacialWeights FSpaceConversationDirector::EvaluateFacialWeights(
	ESpaceConversationMood InMood,
	bool bInIsSpeaking,
	ESpaceConversationGesture InGesture,
	float InPhaseSeconds,
	bool bInYieldingToPlayer,
	float InTurnBlendAlpha)
{
	const float Phase = FMath::IsFinite(InPhaseSeconds) ? InPhaseSeconds : 0.0f;
	const float Blend = ClampUnit(InTurnBlendAlpha);

	// Smooth syllable speech envelope in [0.35..1.0] for realistic RigLogic jaw motion.
	const float SyllableWave = 0.675f
		+ 0.225f * FMath::Sin(Phase * 7.4f)
		+ 0.100f * FMath::Sin(Phase * 13.2f + 1.1f);
	const float NodWave = 0.50f + 0.50f * FMath::Sin(Phase * 3.1f);

	FSpaceConversationFacialWeights W;
	switch (InMood)
	{
	case ESpaceConversationMood::Cheerful:
		W.Smile = (InGesture == ESpaceConversationGesture::LaughCheerful) ? 0.94f : 0.82f;
		W.BrowFurrow = 0.02f;
		W.JawTalk = bInIsSpeaking ? (0.76f * SyllableWave * Blend) : ((InGesture == ESpaceConversationGesture::LaughCheerful) ? 0.30f : 0.0f);
		W.HeadNod = bInIsSpeaking ? (0.34f + 0.12f * NodWave) : (0.58f + 0.24f * NodWave);
		W.PostureOpenness = bInIsSpeaking ? 0.92f : 0.84f;
		break;

	case ESpaceConversationMood::Defensive:
		W.Smile = 0.03f;
		W.BrowFurrow = bInIsSpeaking ? 0.56f : 0.48f;
		W.JawTalk = bInIsSpeaking ? (0.48f * SyllableWave * Blend) : 0.0f;
		W.HeadNod = bInIsSpeaking ? 0.08f : 0.12f;
		W.PostureOpenness = (InGesture == ESpaceConversationGesture::CrossArmsDefensive) ? 0.15f : 0.24f;
		break;

	case ESpaceConversationMood::Angry:
		W.Smile = 0.0f;
		W.BrowFurrow = bInIsSpeaking ? 0.94f : 0.84f;
		W.JawTalk = bInIsSpeaking ? (0.90f * SyllableWave * Blend) : 0.0f;
		W.HeadNod = bInIsSpeaking ? 0.06f : 0.10f;
		W.PostureOpenness = bInIsSpeaking ? 0.38f : 0.30f;
		break;

	case ESpaceConversationMood::Neutral:
	default:
		W.Smile = bInIsSpeaking ? 0.16f : 0.13f;
		W.BrowFurrow = 0.05f;
		W.JawTalk = bInIsSpeaking ? (0.60f * SyllableWave * Blend) : 0.0f;
		W.HeadNod = bInIsSpeaking ? (0.18f + 0.08f * NodWave) : (0.32f + 0.20f * NodWave);
		W.PostureOpenness = bInIsSpeaking ? 0.58f : 0.52f;
		break;
	}

	// Gesture-specific refinements.
	if (InGesture == ESpaceConversationGesture::NodAgree)
	{
		W.HeadNod = FMath::Max(W.HeadNod, 0.72f);
	}
	else if (InGesture == ESpaceConversationGesture::SipDrink || InGesture == ESpaceConversationGesture::EatBite)
	{
		W.JawTalk *= 0.45f;
	}
	else if (InGesture == ESpaceConversationGesture::CrossArmsDefensive)
	{
		W.PostureOpenness = FMath::Min(W.PostureOpenness, 0.22f);
	}
	else if (InGesture == ESpaceConversationGesture::PointArgumentAngry)
	{
		W.BrowFurrow = FMath::Max(W.BrowFurrow, 0.88f);
	}

	// Player interrupt politely quiets NPC-to-NPC dialogue and opens attentive posture toward player.
	if (bInYieldingToPlayer)
	{
		W.JawTalk = 0.0f;
		W.HeadNod = FMath::Max(W.HeadNod, 0.35f);
		W.PostureOpenness = FMath::Lerp(W.PostureOpenness, 0.60f, 0.35f);
	}

	W.Smile = ClampUnit(W.Smile);
	W.BrowFurrow = ClampUnit(W.BrowFurrow);
	W.JawTalk = ClampUnit(W.JawTalk);
	W.HeadNod = ClampUnit(W.HeadNod);
	W.PostureOpenness = ClampUnit(W.PostureOpenness);
	return W;
}

FName FSpaceConversationDirector::MoodToName(ESpaceConversationMood InMood)
{
	switch (InMood)
	{
	case ESpaceConversationMood::Cheerful:  { static const FName V(TEXT("Cheerful"));  return V; }
	case ESpaceConversationMood::Defensive: { static const FName V(TEXT("Defensive")); return V; }
	case ESpaceConversationMood::Angry:     { static const FName V(TEXT("Angry"));     return V; }
	case ESpaceConversationMood::Neutral:
	default:                                { static const FName V(TEXT("Neutral"));   return V; }
	}
}

bool FSpaceConversationDirector::MoodFromName(FName InName, ESpaceConversationMood& OutMood)
{
	if (InName == NAME_None)
	{
		return false;
	}
	const FString Key = InName.ToString().ToLower();
	if (Key == TEXT("neutral"))   { OutMood = ESpaceConversationMood::Neutral;   return true; }
	if (Key == TEXT("cheerful"))  { OutMood = ESpaceConversationMood::Cheerful;  return true; }
	if (Key == TEXT("defensive")) { OutMood = ESpaceConversationMood::Defensive; return true; }
	if (Key == TEXT("angry"))     { OutMood = ESpaceConversationMood::Angry;     return true; }
	return false;
}

float FSpaceConversationDirector::ComputeTurnDurationSec(uint32& InOutSeed)
{
	InOutSeed = HashUint32(InOutSeed + 0x7F4A7C15u) | 1u;
	const float Unit = HashToUnitFloat(InOutSeed);
	return FMath::Lerp(MinTurnDurationSec, MaxTurnDurationSec, Unit);
}

ESpaceConversationGesture FSpaceConversationDirector::PickSpeakerGesture(
	ESpaceConversationMood InMood,
	ESpaceConversationFormation InFormation,
	FName InAnchorSlotKind,
	uint32 InTurnHash)
{
	const uint32 Pick = HashUint32(InTurnHash) % 4u;
	const bool bBarOrCushion = (InFormation == ESpaceConversationFormation::Seated)
		&& (InAnchorSlotKind == SpaceNpcSlotIds::SitBarStoolHigh()
			|| InAnchorSlotKind == SpaceNpcSlotIds::SitFloorCushion()
			|| InAnchorSlotKind == SpaceNpcSlotIds::SitLoungeLow());
	const bool bDiner = (InFormation == ESpaceConversationFormation::Seated)
		&& (InAnchorSlotKind == SpaceNpcSlotIds::SitDinerBooth());

	switch (InMood)
	{
	case ESpaceConversationMood::Cheerful:
		if (Pick == 0u || Pick == 1u) return ESpaceConversationGesture::LaughCheerful;
		if (Pick == 2u)               return ESpaceConversationGesture::ExplainHands;
		return bBarOrCushion ? ESpaceConversationGesture::SipDrink : ESpaceConversationGesture::ExplainHands;

	case ESpaceConversationMood::Defensive:
		if (Pick == 0u || Pick == 1u) return ESpaceConversationGesture::CrossArmsDefensive;
		if (Pick == 2u)               return ESpaceConversationGesture::ExplainHands;
		return ESpaceConversationGesture::CheckDatapad;

	case ESpaceConversationMood::Angry:
		if (Pick == 0u || Pick == 1u || Pick == 2u) return ESpaceConversationGesture::PointArgumentAngry;
		return ESpaceConversationGesture::ExplainHands;

	case ESpaceConversationMood::Neutral:
	default:
		if (Pick == 0u || Pick == 1u) return ESpaceConversationGesture::ExplainHands;
		if (Pick == 2u)
		{
			if (bDiner)        return ESpaceConversationGesture::EatBite;
			if (bBarOrCushion) return ESpaceConversationGesture::SipDrink;
			return ESpaceConversationGesture::CheckDatapad;
		}
		return ESpaceConversationGesture::CheckDatapad;
	}
}

ESpaceConversationGesture FSpaceConversationDirector::PickListenerGesture(
	ESpaceConversationMood InMood,
	ESpaceConversationFormation InFormation,
	FName InAnchorSlotKind,
	uint32 InListenerHash)
{
	const uint32 Pick = HashUint32(InListenerHash) % 4u;
	const bool bBarOrCushion = (InFormation == ESpaceConversationFormation::Seated)
		&& (InAnchorSlotKind == SpaceNpcSlotIds::SitBarStoolHigh()
			|| InAnchorSlotKind == SpaceNpcSlotIds::SitFloorCushion()
			|| InAnchorSlotKind == SpaceNpcSlotIds::SitLoungeLow());
	const bool bDiner = (InFormation == ESpaceConversationFormation::Seated)
		&& (InAnchorSlotKind == SpaceNpcSlotIds::SitDinerBooth());

	switch (InMood)
	{
	case ESpaceConversationMood::Cheerful:
		if (Pick == 0u) return ESpaceConversationGesture::NodAgree;
		if (Pick == 1u) return ESpaceConversationGesture::LaughCheerful;
		if (Pick == 2u && bBarOrCushion) return ESpaceConversationGesture::SipDrink;
		return ESpaceConversationGesture::IdleListen;

	case ESpaceConversationMood::Defensive:
		if (Pick == 0u || Pick == 1u) return ESpaceConversationGesture::CrossArmsDefensive;
		if (Pick == 2u) return ESpaceConversationGesture::CheckDatapad;
		return ESpaceConversationGesture::IdleListen;

	case ESpaceConversationMood::Angry:
		if (Pick == 0u || Pick == 1u) return ESpaceConversationGesture::CrossArmsDefensive;
		if (Pick == 2u) return ESpaceConversationGesture::PointArgumentAngry;
		return ESpaceConversationGesture::IdleListen;

	case ESpaceConversationMood::Neutral:
	default:
		if (Pick == 0u) return ESpaceConversationGesture::NodAgree;
		if (Pick == 1u) return ESpaceConversationGesture::IdleListen;
		if (Pick == 2u && bDiner) return ESpaceConversationGesture::EatBite;
		if (Pick == 2u && bBarOrCushion) return ESpaceConversationGesture::SipDrink;
		return ESpaceConversationGesture::CheckDatapad;
	}
}

void FSpaceConversationDirector::RefreshGroupExpressions(FSpaceConversationGroup& InOutGroup)
{
	const bool bYielding = (InOutGroup.State == ESpaceConversationGroupState::YieldingToPlayer);

	// Smooth 0.30 s fade-in and 0.25 s fade-out at turn boundaries (never hits 0 mid-turn).
	const float FadeIn = FMath::Clamp((InOutGroup.TurnElapsedSec + 0.08f) / 0.30f, 0.25f, 1.0f);
	const float TimeLeft = FMath::Max(0.0f, InOutGroup.CurrentTurnDurationSec - InOutGroup.TurnElapsedSec);
	const float FadeOut = FMath::Clamp((TimeLeft + 0.08f) / 0.25f, 0.25f, 1.0f);
	const float TurnBlendAlpha = bYielding ? 0.0f : FMath::Min(FadeIn, FadeOut);

	for (int32 MemberIdx = 0; MemberIdx < InOutGroup.Members.Num(); ++MemberIdx)
	{
		FSpaceConversationMemberState& Member = InOutGroup.Members[MemberIdx];
		const float MemberPhase = InOutGroup.GroupElapsedSec + static_cast<float>(MemberIdx) * 1.37f;
		Member.FacialWeights = EvaluateFacialWeights(
			InOutGroup.Mood,
			Member.bIsSpeaking && !bYielding,
			Member.Gesture,
			MemberPhase,
			bYielding,
			TurnBlendAlpha);
	}
}

// =============================================================================
// Phase B VS3: FSpaceCivilianMicroBehaviorDirector & NotifyCivilianHazardPulse
// =============================================================================

namespace
{
	void BuildSafePlanetTangentFrame(
		const FVector& InForwardWorld,
		const FVector& InPlanetUpWorld,
		FVector& OutSafeForward,
		FVector& OutSafeRight,
		FVector& OutSafeUp)
	{
		OutSafeUp = InPlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
		FVector FwdProj = InForwardWorld - OutSafeUp * FVector::DotProduct(InForwardWorld, OutSafeUp);
		if (FwdProj.IsNearlyZero(1.0e-5))
		{
			const FVector RefAxis = (FMath::Abs(OutSafeUp.Z) < 0.9) ? FVector::UpVector : FVector::ForwardVector;
			FwdProj = FVector::CrossProduct(RefAxis, OutSafeUp);
		}
		OutSafeForward = FwdProj.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		OutSafeRight = FVector::CrossProduct(OutSafeUp, OutSafeForward).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	}

	FSpaceConversationFacialWeights BuildHazardFacialWeights(ESpaceCivilianReactionMood InReactionMood)
	{
		FSpaceConversationFacialWeights Weights;
		if (InReactionMood == ESpaceCivilianReactionMood::Fearful)
		{
			Weights.Smile = 0.0f;
			Weights.BrowFurrow = 0.88f;
			Weights.JawTalk = 0.14f;
			Weights.HeadNod = 0.02f;
			Weights.PostureOpenness = 0.14f;
		}
		else if (InReactionMood == ESpaceCivilianReactionMood::Alert)
		{
			Weights.Smile = 0.0f;
			Weights.BrowFurrow = 0.62f;
			Weights.JawTalk = 0.0f;
			Weights.HeadNod = 0.05f;
			Weights.PostureOpenness = 0.28f;
		}
		else
		{
			Weights.Smile = 0.14f;
			Weights.BrowFurrow = 0.04f;
			Weights.JawTalk = 0.0f;
			Weights.HeadNod = 0.12f;
			Weights.PostureOpenness = 0.55f;
		}
		return Weights;
	}
}

FSpaceCivilianMicroBehaviorDirector& FSpaceCivilianMicroBehaviorDirector::GetGlobalDirector()
{
	static FSpaceCivilianMicroBehaviorDirector GlobalDirector;
	return GlobalDirector;
}

void FSpaceCivilianMicroBehaviorDirector::ResetGlobalDirector()
{
	GetGlobalDirector().Reset();
}

FName FSpaceCivilianMicroBehaviorDirector::CivilianSocialDatabaseTag()
{
	static const FName Tag(TEXT("PSD_Seated_CivilianSocial"));
	return Tag;
}

FString FSpaceCivilianMicroBehaviorDirector::CivilianSocialDatabasePath()
{
	return FString(TEXT("/Game/Animation/GASP/Databases/PSD_Seated_CivilianSocial"));
}

FName FSpaceCivilianMicroBehaviorDirector::WalkBriskDatabaseTag()
{
	static const FName Tag(TEXT("PSD_Unarmed_WalkBrisk"));
	return Tag;
}

FString FSpaceCivilianMicroBehaviorDirector::WalkBriskDatabasePath()
{
	return FString(TEXT("/Game/Animation/GASP/Databases/PSD_Unarmed_WalkBrisk"));
}

FName FSpaceCivilianMicroBehaviorDirector::JogSprintDatabaseTag()
{
	static const FName Tag(TEXT("PSD_Unarmed_JogSprint"));
	return Tag;
}

FString FSpaceCivilianMicroBehaviorDirector::JogSprintDatabasePath()
{
	return FString(TEXT("/Game/Animation/GASP/Databases/PSD_Unarmed_JogSprint"));
}

FName FSpaceCivilianMicroBehaviorDirector::CombatCoverLowDatabaseTag()
{
	static const FName Tag(TEXT("PSD_Combat_CoverLow"));
	return Tag;
}

FString FSpaceCivilianMicroBehaviorDirector::CombatCoverLowDatabasePath()
{
	return FString(TEXT("/Game/Animation/GASP/Databases/PSD_Combat_CoverLow"));
}

void FSpaceCivilianMicroBehaviorDirector::Reset()
{
	ActiveEncounters.Reset();
	EncounterIdToIndex.Reset();
	NpcIdToEncounterId.Reset();
	EncounterCooldownUntilSec.Reset();
	PlayerGreetingStates.Reset();
	RecentHazardPulses.Reset();
	ActiveHazardReactions.Reset();
	MaxActiveEncounterPairs = DefaultMaxActiveEncounterPairs;
	NextEncounterId = 1;
	NextHazardPulseId = 1ull;
	LastTickedWorldTimeSec = -1.0;
	LatestKnownWorldTimeSec = 0.0;
}

void FSpaceCivilianMicroBehaviorDirector::SetMaxActiveEncounterPairs(int32 InMaxPairs)
{
	MaxActiveEncounterPairs = FMath::Clamp(InMaxPairs, 1, 16);
}

void FSpaceCivilianMicroBehaviorDirector::Tick(float InDeltaSeconds, double InWorldTimeSec)
{
	const double SafeTimeSec = FMath::IsFinite(InWorldTimeSec) ? InWorldTimeSec : LatestKnownWorldTimeSec;
	LatestKnownWorldTimeSec = SafeTimeSec;

	// Stamp any global hazard pulses that were queued before a world clock sample was observed.
	for (FSpaceCivilianHazardPulse& Pulse : RecentHazardPulses)
	{
		if (Pulse.IssuedWorldTimeSec < 0.0)
		{
			Pulse.IssuedWorldTimeSec = SafeTimeSec;
		}
	}

	// Prune stale hazard pulses beyond HazardPulseMaxAgeSec.
	for (int32 PulseIdx = RecentHazardPulses.Num() - 1; PulseIdx >= 0; --PulseIdx)
	{
		const double AgeSec = SafeTimeSec - RecentHazardPulses[PulseIdx].IssuedWorldTimeSec;
		if (AgeSec > static_cast<double>(HazardPulseMaxAgeSec) || AgeSec < -1.0)
		{
			RecentHazardPulses.RemoveAtSwap(PulseIdx, EAllowShrinking::No);
		}
	}

	if (InDeltaSeconds <= 0.0f || !FMath::IsFinite(InDeltaSeconds))
	{
		return;
	}

	// Advance active passing pedestrian social micro-encounters and expire cleanly onto >= 18 s cooldown.
	for (int32 EncIdx = ActiveEncounters.Num() - 1; EncIdx >= 0; --EncIdx)
	{
		FSpaceSocialMicroEncounter& Enc = ActiveEncounters[EncIdx];
		Enc.ElapsedSec += InDeltaSeconds;
		if (Enc.ElapsedSec >= Enc.DurationSec)
		{
			RemoveEncounterAtSwap(EncIdx, SafeTimeSec, /*bInApplyCooldown=*/true);
			continue;
		}

		// Alternate speaker smoothly mid-encounter so both passing pedestrians speak and nod.
		const int32 InitialSpeaker = static_cast<int32>((Enc.EncounterSeed >> 1) & 1u);
		Enc.SpeakerIndex = (Enc.ElapsedSec >= Enc.DurationSec * 0.5f)
			? (1 - InitialSpeaker)
			: InitialSpeaker;
	}
}

void FSpaceCivilianMicroBehaviorDirector::TickIfNeeded(double InWorldTimeSec)
{
	if (!FMath::IsFinite(InWorldTimeSec))
	{
		return;
	}
	if (LastTickedWorldTimeSec < 0.0 || InWorldTimeSec < LastTickedWorldTimeSec - 1.0)
	{
		// Cleanly resync on first tick or PIE world restart.
		LastTickedWorldTimeSec = InWorldTimeSec;
		Tick(0.0f, InWorldTimeSec);
		return;
	}
	if (InWorldTimeSec > LastTickedWorldTimeSec)
	{
		const float DeltaSec = FMath::Clamp(static_cast<float>(InWorldTimeSec - LastTickedWorldTimeSec), 0.0f, 0.25f);
		LastTickedWorldTimeSec = InWorldTimeSec;
		Tick(DeltaSec, InWorldTimeSec);
	}
}

bool FSpaceCivilianMicroBehaviorDirector::IsMoodCompatibleForMicroEncounter(ESpaceConversationMood InMood)
{
	return InMood == ESpaceConversationMood::Cheerful || InMood == ESpaceConversationMood::Neutral;
}

bool FSpaceCivilianMicroBehaviorDirector::IsActivityCompatibleForMicroEncounter(
	ESpaceNpcActivity InActivity,
	bool bInOvernightRest)
{
	if (bInOvernightRest)
	{
		return false;
	}
	// Heavy cargo haulers and armed watch patrols stay on duty instead of stopping to chat on sidewalks.
	if (InActivity == ESpaceNpcActivity::CarryCargo || InActivity == ESpaceNpcActivity::Patrol)
	{
		return false;
	}
	return static_cast<uint8>(InActivity) < static_cast<uint8>(ESpaceNpcActivity::Count);
}

bool FSpaceCivilianMicroBehaviorDirector::CanPairPedestrians(
	const FSpacePedestrianEncounterCandidate& InA,
	const FSpacePedestrianEncounterCandidate& InB,
	double InWorldTimeSec) const
{
	if (ActiveEncounters.Num() >= MaxActiveEncounterPairs)
	{
		return false;
	}
	if (InA.NpcId == INDEX_NONE || InB.NpcId == INDEX_NONE || InA.NpcId == InB.NpcId)
	{
		return false;
	}
	if (!InA.bIsWalking || !InB.bIsWalking
		|| InA.bInSmartObjectSlot || InB.bInSmartObjectSlot
		|| InA.bIsSeated || InB.bIsSeated
		|| InA.bInConversation || InB.bInConversation)
	{
		return false;
	}
	if (!IsMoodCompatibleForMicroEncounter(InA.Mood) || !IsMoodCompatibleForMicroEncounter(InB.Mood))
	{
		return false;
	}
	if (!IsActivityCompatibleForMicroEncounter(InA.Activity, InA.bOvernightRest)
		|| !IsActivityCompatibleForMicroEncounter(InB.Activity, InB.bOvernightRest))
	{
		return false;
	}
	if (NpcIdToEncounterId.Contains(InA.NpcId) || NpcIdToEncounterId.Contains(InB.NpcId))
	{
		return false;
	}
	if (ActiveHazardReactions.Contains(InA.NpcId) || ActiveHazardReactions.Contains(InB.NpcId))
	{
		return false;
	}
	if (IsNpcOnEncounterCooldown(InA.NpcId, InWorldTimeSec) || IsNpcOnEncounterCooldown(InB.NpcId, InWorldTimeSec))
	{
		return false;
	}

	const FVector SafeUp = InA.PlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	const FVector Delta = InB.WorldLocationCm - InA.WorldLocationCm;
	const double VertDeltaCm = FMath::Abs(FVector::DotProduct(Delta, SafeUp));
	if (VertDeltaCm > static_cast<double>(MicroEncounterMaxVerticalDeltaCm))
	{
		return false;
	}

	const FVector PlanarDelta = Delta - SafeUp * FVector::DotProduct(Delta, SafeUp);
	const double PlanarDistSq = PlanarDelta.SizeSquared();
	const double MaxDistSq = static_cast<double>(MicroEncounterTriggerRadiusCm) * static_cast<double>(MicroEncounterTriggerRadiusCm);
	if (PlanarDistSq > MaxDistSq)
	{
		return false;
	}

	return true;
}

int32 FSpaceCivilianMicroBehaviorDirector::TryStartSocialMicroEncounter(
	const FSpacePedestrianEncounterCandidate& InA,
	const FSpacePedestrianEncounterCandidate& InB,
	double InWorldTimeSec,
	uint32 InDeterministicSeed)
{
	if (!CanPairPedestrians(InA, InB, InWorldTimeSec))
	{
		return INDEX_NONE;
	}

	const int32 NewEncounterId = NextEncounterId++;
	const int32 EncIndex = ActiveEncounters.Emplace();
	FSpaceSocialMicroEncounter& Enc = ActiveEncounters[EncIndex];

	const uint32 SeedMix = HashUint32(
		(InDeterministicSeed != 0u ? InDeterministicSeed : static_cast<uint32>(NewEncounterId) * 0x9E3779B1u)
		^ HashUint32(static_cast<uint32>(InA.NpcId) * 73856093u)
		^ HashUint32(static_cast<uint32>(InB.NpcId) * 19349663u));

	const FVector SafeUp = InA.PlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	Enc.EncounterId = NewEncounterId;
	Enc.NpcAId = InA.NpcId;
	Enc.NpcBId = InB.NpcId;
	Enc.NpcALocationCm = InA.WorldLocationCm;
	Enc.NpcBLocationCm = InB.WorldLocationCm;
	Enc.NpcAEyeWorldCm = !InA.EyeWorldCm.IsNearlyZero() ? InA.EyeWorldCm : (InA.WorldLocationCm + SafeUp * 155.0);
	Enc.NpcBEyeWorldCm = !InB.EyeWorldCm.IsNearlyZero() ? InB.EyeWorldCm : (InB.WorldLocationCm + SafeUp * 155.0);
	Enc.PlanetUpWorld = SafeUp;
	Enc.Mood = (InA.Mood == ESpaceConversationMood::Cheerful || InB.Mood == ESpaceConversationMood::Cheerful)
		? ESpaceConversationMood::Cheerful
		: ESpaceConversationMood::Neutral;
	Enc.DurationSec = FMath::Lerp(
		MinMicroEncounterDurationSec,
		MaxMicroEncounterDurationSec,
		HashToUnitFloat(SeedMix + 17u));
	Enc.ElapsedSec = 0.0f;
	Enc.EncounterSeed = SeedMix | 1u;
	Enc.SpeakerIndex = static_cast<int32>((Enc.EncounterSeed >> 1) & 1u);
	Enc.PoseSearchDatabaseTag = CivilianSocialDatabaseTag();
	Enc.PoseSearchDatabasePath = CivilianSocialDatabasePath();

	EncounterIdToIndex.Add(NewEncounterId, EncIndex);
	NpcIdToEncounterId.Add(InA.NpcId, NewEncounterId);
	NpcIdToEncounterId.Add(InB.NpcId, NewEncounterId);
	return NewEncounterId;
}

int32 FSpaceCivilianMicroBehaviorDirector::EvaluatePassingPedestrians(
	const TArray<FSpacePedestrianEncounterCandidate>& InCandidates,
	double InWorldTimeSec,
	uint32 InDeterministicSeed)
{
	const int32 CandidateCount = InCandidates.Num();
	if (CandidateCount < 2 || ActiveEncounters.Num() >= MaxActiveEncounterPairs)
	{
		return 0;
	}

	int32 PairsStarted = 0;
	for (int32 FirstIdx = 0; FirstIdx < CandidateCount && ActiveEncounters.Num() < MaxActiveEncounterPairs; ++FirstIdx)
	{
		const FSpacePedestrianEncounterCandidate& CandA = InCandidates[FirstIdx];
		if (!CandA.bIsWalking || NpcIdToEncounterId.Contains(CandA.NpcId) || IsNpcOnEncounterCooldown(CandA.NpcId, InWorldTimeSec))
		{
			continue;
		}

		int32 BestPartnerIdx = INDEX_NONE;
		double BestDistSq = static_cast<double>(MicroEncounterTriggerRadiusCm) * static_cast<double>(MicroEncounterTriggerRadiusCm) + 1.0;

		for (int32 SecondIdx = FirstIdx + 1; SecondIdx < CandidateCount; ++SecondIdx)
		{
			const FSpacePedestrianEncounterCandidate& CandB = InCandidates[SecondIdx];
			if (!CanPairPedestrians(CandA, CandB, InWorldTimeSec))
			{
				continue;
			}
			const double DistSq = FVector::DistSquared(CandA.WorldLocationCm, CandB.WorldLocationCm);
			if (DistSq < BestDistSq)
			{
				BestDistSq = DistSq;
				BestPartnerIdx = SecondIdx;
			}
		}

		if (BestPartnerIdx != INDEX_NONE)
		{
			const uint32 PairSeed = HashUint32(InDeterministicSeed + static_cast<uint32>(PairsStarted + 1) * 131u);
			if (TryStartSocialMicroEncounter(CandA, InCandidates[BestPartnerIdx], InWorldTimeSec, PairSeed) != INDEX_NONE)
			{
				++PairsStarted;
			}
		}
	}

	return PairsStarted;
}

bool FSpaceCivilianMicroBehaviorDirector::UpdateEncounterMemberPose(
	int32 InNpcId,
	const FVector& InWorldLocationCm,
	const FVector& InEyeWorldCm)
{
	const int32* FoundEncId = NpcIdToEncounterId.Find(InNpcId);
	if (FoundEncId == nullptr)
	{
		return false;
	}
	const int32* FoundIdx = EncounterIdToIndex.Find(*FoundEncId);
	if (FoundIdx == nullptr || !ActiveEncounters.IsValidIndex(*FoundIdx))
	{
		return false;
	}

	FSpaceSocialMicroEncounter& Enc = ActiveEncounters[*FoundIdx];
	if (Enc.NpcAId == InNpcId)
	{
		Enc.NpcALocationCm = InWorldLocationCm;
		Enc.NpcAEyeWorldCm = !InEyeWorldCm.IsNearlyZero() ? InEyeWorldCm : (InWorldLocationCm + Enc.PlanetUpWorld * 155.0);
		return true;
	}
	if (Enc.NpcBId == InNpcId)
	{
		Enc.NpcBLocationCm = InWorldLocationCm;
		Enc.NpcBEyeWorldCm = !InEyeWorldCm.IsNearlyZero() ? InEyeWorldCm : (InWorldLocationCm + Enc.PlanetUpWorld * 155.0);
		return true;
	}
	return false;
}

bool FSpaceCivilianMicroBehaviorDirector::CancelMicroEncounterForNpc(
	int32 InNpcId,
	double InWorldTimeSec,
	bool bInApplyCooldown)
{
	const int32* FoundEncId = NpcIdToEncounterId.Find(InNpcId);
	if (FoundEncId == nullptr)
	{
		return false;
	}
	const int32* FoundIdx = EncounterIdToIndex.Find(*FoundEncId);
	if (FoundIdx == nullptr || !ActiveEncounters.IsValidIndex(*FoundIdx))
	{
		NpcIdToEncounterId.Remove(InNpcId);
		return false;
	}
	RemoveEncounterAtSwap(*FoundIdx, InWorldTimeSec, bInApplyCooldown);
	return true;
}

bool FSpaceCivilianMicroBehaviorDirector::QueryMicroEncounterForNpc(
	int32 InNpcId,
	FSpaceSocialMicroEncounterView& OutView) const
{
	OutView = FSpaceSocialMicroEncounterView();
	const int32* FoundEncId = NpcIdToEncounterId.Find(InNpcId);
	if (FoundEncId == nullptr)
	{
		return false;
	}
	const int32* FoundIdx = EncounterIdToIndex.Find(*FoundEncId);
	if (FoundIdx == nullptr || !ActiveEncounters.IsValidIndex(*FoundIdx))
	{
		return false;
	}

	const FSpaceSocialMicroEncounter& Enc = ActiveEncounters[*FoundIdx];
	const bool bIsMemberA = (Enc.NpcAId == InNpcId);
	const FVector SelfLoc = bIsMemberA ? Enc.NpcALocationCm : Enc.NpcBLocationCm;
	const FVector PartnerLoc = bIsMemberA ? Enc.NpcBLocationCm : Enc.NpcALocationCm;
	const FVector PartnerEye = bIsMemberA ? Enc.NpcBEyeWorldCm : Enc.NpcAEyeWorldCm;
	const FVector SafeUp = Enc.PlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);

	const FVector RawToPartner = PartnerLoc - SelfLoc;
	const FVector PlanarToPartner = (RawToPartner - SafeUp * FVector::DotProduct(RawToPartner, SafeUp))
		.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);

	const bool bIsSpeaking = (bIsMemberA && Enc.SpeakerIndex == 0) || (!bIsMemberA && Enc.SpeakerIndex == 1);
	ESpaceConversationGesture ResolvedGesture = ESpaceConversationGesture::IdleListen;
	if (bIsSpeaking)
	{
		ResolvedGesture = (Enc.Mood == ESpaceConversationMood::Cheerful && ((Enc.EncounterSeed & 2u) != 0u))
			? ESpaceConversationGesture::LaughCheerful
			: ESpaceConversationGesture::ExplainHands;
	}
	else
	{
		ResolvedGesture = ESpaceConversationGesture::NodAgree;
	}

	const float FadeIn = FMath::Clamp((Enc.ElapsedSec + 0.12f) / 0.30f, 0.25f, 1.0f);
	const float Remaining = FMath::Max(0.0f, Enc.DurationSec - Enc.ElapsedSec);
	const float FadeOut = FMath::Clamp((Remaining + 0.12f) / 0.25f, 0.25f, 1.0f);
	const float TurnBlend = FMath::Min(FadeIn, FadeOut);
	const float PhaseSec = Enc.ElapsedSec + (bIsMemberA ? 0.0f : 1.13f);

	OutView.bActive = true;
	OutView.EncounterId = Enc.EncounterId;
	OutView.PartnerNpcId = bIsMemberA ? Enc.NpcBId : Enc.NpcAId;
	OutView.PartnerLocationCm = PartnerLoc;
	OutView.LookAtPartnerEyeWorldCm = PartnerEye;
	OutView.FacingTowardPartnerWorld = PlanarToPartner;
	OutView.bIsSpeaking = bIsSpeaking;
	OutView.Mood = Enc.Mood;
	OutView.Gesture = ResolvedGesture;
	OutView.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
		Enc.Mood,
		bIsSpeaking,
		ResolvedGesture,
		PhaseSec,
		/*bInYieldingToPlayer=*/false,
		TurnBlend);
	OutView.PoseSearchDatabaseTag = Enc.PoseSearchDatabaseTag;
	OutView.PoseSearchDatabasePath = Enc.PoseSearchDatabasePath;
	OutView.ElapsedSec = Enc.ElapsedSec;
	OutView.RemainingSec = Remaining;
	OutView.DurationSec = Enc.DurationSec;
	return true;
}

bool FSpaceCivilianMicroBehaviorDirector::IsNpcOnEncounterCooldown(int32 InNpcId, double InWorldTimeSec) const
{
	const double* CooldownUntil = EncounterCooldownUntilSec.Find(InNpcId);
	return CooldownUntil != nullptr && InWorldTimeSec < *CooldownUntil;
}

float FSpaceCivilianMicroBehaviorDirector::GetNpcEncounterCooldownRemainingSec(int32 InNpcId, double InWorldTimeSec) const
{
	const double* CooldownUntil = EncounterCooldownUntilSec.Find(InNpcId);
	if (CooldownUntil == nullptr || InWorldTimeSec >= *CooldownUntil)
	{
		return 0.0f;
	}
	return static_cast<float>(*CooldownUntil - InWorldTimeSec);
}

ESpaceCivilianAwarenessRole FSpaceCivilianMicroBehaviorDirector::ClassifyAwarenessRole(
	const FString& InRawRole,
	bool bInIsSeated,
	bool bInIsStandingIdle,
	FName InActiveSlotKind)
{
	const FString LowerRole = InRawRole.ToLower();
	if (LowerRole == TEXT("bartender"))
	{
		return ESpaceCivilianAwarenessRole::Bartender;
	}
	if (LowerRole == TEXT("trader")
		|| LowerRole == TEXT("water_merchant")
		|| LowerRole == TEXT("marketvendor")
		|| LowerRole == TEXT("soukmerchant")
		|| LowerRole == TEXT("merchant")
		|| LowerRole == TEXT("farmer")
		|| InActiveSlotKind == SpaceNpcSlotIds::StandVendorCounter())
	{
		return ESpaceCivilianAwarenessRole::Shopkeeper;
	}
	if (bInIsSeated
		|| InActiveSlotKind == SpaceNpcSlotIds::SitPlazaBench()
		|| InActiveSlotKind == SpaceNpcSlotIds::SitTransitBench()
		|| InActiveSlotKind == SpaceNpcSlotIds::SitDinerBooth()
		|| InActiveSlotKind == SpaceNpcSlotIds::SitBarStoolHigh()
		|| InActiveSlotKind == SpaceNpcSlotIds::SitLoungeLow()
		|| InActiveSlotKind == SpaceNpcSlotIds::SitFloorCushion())
	{
		return ESpaceCivilianAwarenessRole::BenchSitter;
	}
	if (bInIsStandingIdle
		|| InActiveSlotKind == SpaceNpcSlotIds::StandKioskBrowse()
		|| InActiveSlotKind == SpaceNpcSlotIds::StandConsoleOperate()
		|| InActiveSlotKind == SpaceNpcSlotIds::StandElevatorRide())
	{
		return ESpaceCivilianAwarenessRole::StandingPatron;
	}
	return ESpaceCivilianAwarenessRole::None;
}

bool FSpaceCivilianMicroBehaviorDirector::IsEligibleForPlayerGaze(ESpaceCivilianAwarenessRole InRole)
{
	return InRole == ESpaceCivilianAwarenessRole::Shopkeeper
		|| InRole == ESpaceCivilianAwarenessRole::Bartender
		|| InRole == ESpaceCivilianAwarenessRole::BenchSitter
		|| InRole == ESpaceCivilianAwarenessRole::StandingPatron;
}

bool FSpaceCivilianMicroBehaviorDirector::IsVendorOrBarCounterRole(
	ESpaceCivilianAwarenessRole InRole,
	bool bInAtVendorOrBarCounter)
{
	return bInAtVendorOrBarCounter
		|| InRole == ESpaceCivilianAwarenessRole::Shopkeeper
		|| InRole == ESpaceCivilianAwarenessRole::Bartender;
}

FSpacePlayerAwarenessResult FSpaceCivilianMicroBehaviorDirector::EvaluatePlayerAwareness(
	const FSpacePlayerAwarenessInput& InInput,
	double InWorldTimeSec)
{
	FSpacePlayerAwarenessResult Out;
	Out.EffectiveMood = InInput.BaselineMood;

	if (!InInput.bPlayerPresent
		|| InInput.bInHazardReaction
		|| !IsEligibleForPlayerGaze(InInput.AwarenessRole))
	{
		return Out;
	}

	FVector SafeFwd;
	FVector SafeRight;
	FVector SafeUp;
	BuildSafePlanetTangentFrame(InInput.NpcForwardWorld, InInput.PlanetUpWorld, SafeFwd, SafeRight, SafeUp);

	const FVector Delta = InInput.PlayerLocationCm - InInput.NpcLocationCm;
	const double DistCm = Delta.Size();
	Out.DistanceToPlayerCm = static_cast<float>(DistCm);

	const FVector PlanarToPlayer = (Delta - SafeUp * FVector::DotProduct(Delta, SafeUp)).GetSafeNormal();
	const float ForwardDot = PlanarToPlayer.IsNearlyZero()
		? 1.0f
		: static_cast<float>(FVector::DotProduct(SafeFwd, PlanarToPlayer));
	Out.ForwardDot = ForwardDot;

	const bool bWithinGazeEnvelope =
		(DistCm <= static_cast<double>(PlayerGazeMaxDistanceCm))
		&& (ForwardDot > PlayerGazeMinForwardDot);

	if (!bWithinGazeEnvelope)
	{
		return Out;
	}

	Out.bTrackPlayerGaze = true;
	Out.LookAtWorldCm = !InInput.PlayerEyeWorldCm.IsNearlyZero()
		? InInput.PlayerEyeWorldCm
		: (InInput.PlayerLocationCm + SafeUp * 65.0);

	// Vendor / bar counter approach triggers a brief polite nod & welcoming greeting social pulse.
	const bool bIsCounter = IsVendorOrBarCounterRole(InInput.AwarenessRole, InInput.bAtVendorOrBarCounter);
	const bool bWithinCounterApproach = bIsCounter && (DistCm <= static_cast<double>(CounterGreetingMaxDistanceCm));

	if (InInput.NpcId != INDEX_NONE && bIsCounter)
	{
		FGreetingState& Greet = PlayerGreetingStates.FindOrAdd(InInput.NpcId);
		if (bWithinCounterApproach
			&& InWorldTimeSec >= Greet.GreetingEndWorldTimeSec
			&& InWorldTimeSec >= Greet.CooldownUntilWorldTimeSec)
		{
			Greet.GreetingEndWorldTimeSec = InWorldTimeSec + static_cast<double>(CounterGreetingDurationSec);
			Greet.CooldownUntilWorldTimeSec = Greet.GreetingEndWorldTimeSec + static_cast<double>(CounterGreetingCooldownSec);
			Out.bGreetingJustTriggered = true;
		}

		if (InWorldTimeSec < Greet.GreetingEndWorldTimeSec)
		{
			Out.bGreetingPulseActive = true;
			Out.GreetingRemainingSec = static_cast<float>(Greet.GreetingEndWorldTimeSec - InWorldTimeSec);
			Out.EffectiveMood = (InInput.BaselineMood == ESpaceConversationMood::Angry)
				? ESpaceConversationMood::Neutral
				: ESpaceConversationMood::Cheerful;
			Out.GreetingGesture = ESpaceConversationGesture::NodAgree;
			Out.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
				Out.EffectiveMood,
				/*bInIsSpeaking=*/false,
				ESpaceConversationGesture::NodAgree,
				static_cast<float>(InWorldTimeSec),
				/*bInYieldingToPlayer=*/true,
				1.0f);
		}
	}

	return Out;
}

uint64 FSpaceCivilianMicroBehaviorDirector::NotifyHazardPulse(
	const FVector& InWorldPosCm,
	float InRadiusCm,
	bool bInIsGunfire,
	double InWorldTimeSec)
{
	const float MaxRadiusCm = bInIsGunfire ? DefaultGunfireReactionRadiusCm : DefaultShipWashReactionRadiusCm;
	const float ClampedRadiusCm = (InRadiusCm > 0.0f && FMath::IsFinite(InRadiusCm))
		? FMath::Min(InRadiusCm, MaxRadiusCm)
		: MaxRadiusCm;

	const uint64 PulseId = NextHazardPulseId++;
	FSpaceCivilianHazardPulse& Pulse = RecentHazardPulses.Emplace_GetRef();
	Pulse.PulseId = PulseId;
	Pulse.OriginWorldCm = InWorldPosCm;
	Pulse.RadiusCm = ClampedRadiusCm;
	Pulse.bIsGunfire = bInIsGunfire;
	Pulse.IssuedWorldTimeSec = (InWorldTimeSec >= 0.0 && FMath::IsFinite(InWorldTimeSec))
		? InWorldTimeSec
		: -1.0;

	// Cap retained ring size so sustained firefights never grow memory unbounded.
	constexpr int32 MaxBufferedHazardPulses = 32;
	if (RecentHazardPulses.Num() > MaxBufferedHazardPulses)
	{
		RecentHazardPulses.RemoveAt(0, RecentHazardPulses.Num() - MaxBufferedHazardPulses, EAllowShrinking::No);
	}
	return PulseId;
}

bool FSpaceCivilianMicroBehaviorDirector::NotifyHazardPulseIfStale(
	const FVector& InWorldPosCm,
	float InRadiusCm,
	bool bInIsGunfire,
	double InWorldTimeSec,
	double InMinIntervalSec)
{
	const double MinInterval = FMath::Max(0.1, InMinIntervalSec);
	for (const FSpaceCivilianHazardPulse& Existing : RecentHazardPulses)
	{
		if (Existing.bIsGunfire == bInIsGunfire
			&& Existing.IssuedWorldTimeSec >= 0.0
			&& (InWorldTimeSec - Existing.IssuedWorldTimeSec) < MinInterval
			&& FVector::DistSquared(Existing.OriginWorldCm, InWorldPosCm) < FMath::Square(350.0))
		{
			return false;
		}
	}
	NotifyHazardPulse(InWorldPosCm, InRadiusCm, bInIsGunfire, InWorldTimeSec);
	return true;
}

bool FSpaceCivilianMicroBehaviorDirector::EvaluateCivilianHazardReaction(
	int32 InNpcId,
	const FVector& InNpcLocationCm,
	const FVector& InPlanetUpWorld,
	bool bInHasNearbyCover,
	double InWorldTimeSec,
	float InDeltaSeconds,
	FSpaceCivilianHazardReactionState& OutState)
{
	OutState = FSpaceCivilianHazardReactionState();
	if (InNpcId == INDEX_NONE)
	{
		return false;
	}

	const double SafeTimeSec = FMath::IsFinite(InWorldTimeSec) ? InWorldTimeSec : LatestKnownWorldTimeSec;
	LatestKnownWorldTimeSec = SafeTimeSec;

	const FVector SafeUp = InPlanetUpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	FSpaceCivilianHazardReactionState* ExistingState = ActiveHazardReactions.Find(InNpcId);
	const uint64 LastSeenPulseId = ExistingState ? ExistingState->LastProcessedPulseId : 0ull;

	// Scan recent world pulses for any new gunfire (<= 22 m) or starship thruster-wash (<= 16 m) stimulus in range.
	const FSpaceCivilianHazardPulse* TriggerPulse = nullptr;
	double BestTriggerDistSq = 1.0e30;
	for (FSpaceCivilianHazardPulse& Pulse : RecentHazardPulses)
	{
		if (Pulse.IssuedWorldTimeSec < 0.0)
		{
			Pulse.IssuedWorldTimeSec = SafeTimeSec;
		}
		if (Pulse.PulseId <= LastSeenPulseId)
		{
			continue;
		}
		const double AgeSec = SafeTimeSec - Pulse.IssuedWorldTimeSec;
		if (AgeSec > static_cast<double>(HazardPulseMaxAgeSec) || AgeSec < -1.0)
		{
			continue;
		}
		const double DistSq = FVector::DistSquared(InNpcLocationCm, Pulse.OriginWorldCm);
		const double MaxRadSq = static_cast<double>(Pulse.RadiusCm) * static_cast<double>(Pulse.RadiusCm);
		if (DistSq <= MaxRadSq && DistSq < BestTriggerDistSq)
		{
			BestTriggerDistSq = DistSq;
			TriggerPulse = &Pulse;
		}
	}

	if (TriggerPulse != nullptr)
	{
		// Immediately interrupt any ongoing casual sidewalk micro-encounter when gunfire or ship wash hits.
		CancelMicroEncounterForNpc(InNpcId, SafeTimeSec, /*bInApplyCooldown=*/true);

		FSpaceCivilianHazardReactionState& State = ActiveHazardReactions.FindOrAdd(InNpcId);
		const double DistCm = FMath::Sqrt(BestTriggerDistSq);
		const uint32 ReactSeed = HashUint32(
			static_cast<uint32>(InNpcId) * 2654435761u
			^ static_cast<uint32>(TriggerPulse->PulseId & 0xFFFFFFFFull));

		FVector RawAway = InNpcLocationCm - TriggerPulse->OriginWorldCm;
		RawAway -= SafeUp * FVector::DotProduct(RawAway, SafeUp);
		FVector SafeFwd;
		FVector SafeRight;
		FVector UnusedUp;
		if (RawAway.IsNearlyZero(1.0e-3))
		{
			BuildSafePlanetTangentFrame(FVector::ForwardVector, SafeUp, SafeFwd, SafeRight, UnusedUp);
			const float FallbackAngle = HashToUnitFloat(ReactSeed + 7u) * UE_TWO_PI;
			RawAway = SafeFwd * FMath::Cos(FallbackAngle) + SafeRight * FMath::Sin(FallbackAngle);
		}
		const FVector BaseAwayDir = RawAway.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
		// Deterministic per-NPC lateral scatter fan [-30 deg, +30 deg] so crowds disperse organically.
		const float FanAngleRad = FMath::DegreesToRadians((HashToUnitFloat(ReactSeed + 19u) - 0.5f) * 60.0f);
		const FVector ScatterDir = FQuat(SafeUp, static_cast<double>(FanAngleRad)).RotateVector(BaseAwayDir).GetSafeNormal();

		ESpaceCivilianReactionMood NewMood = ESpaceCivilianReactionMood::Alert;
		ESpaceCivilianHazardAction NewAction = ESpaceCivilianHazardAction::BriskScatter;
		ESpaceLocomotionOverlay NewOverlay = ESpaceLocomotionOverlay::BriskWalk;
		FName NewDbTag = WalkBriskDatabaseTag();
		FString NewDbPath = WalkBriskDatabasePath();
		float NewSpeedCm = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::BriskWalk).MaxSpeedCmPerSec;
		double ScatterDistCm = 1900.0;
		bool bShouldDuck = false;

		if (TriggerPulse->bIsGunfire)
		{
			if (DistCm <= static_cast<double>(GunfireInnerFearRadiusCm))
			{
				NewMood = ESpaceCivilianReactionMood::Fearful;
				const bool bDuckHere = bInHasNearbyCover || (DistCm <= 650.0 && (ReactSeed % 10u) < 3u);
				if (bDuckHere)
				{
					NewAction = ESpaceCivilianHazardAction::DuckCover;
					NewOverlay = ESpaceLocomotionOverlay::CombatCoverLow;
					NewDbTag = CombatCoverLowDatabaseTag();
					NewDbPath = CombatCoverLowDatabasePath();
					NewSpeedCm = 0.0f;
					ScatterDistCm = 0.0;
					bShouldDuck = true;
				}
				else
				{
					NewAction = ESpaceCivilianHazardAction::SprintScatter;
					NewOverlay = ESpaceLocomotionOverlay::Jog;
					NewDbTag = JogSprintDatabaseTag();
					NewDbPath = JogSprintDatabasePath();
					NewSpeedCm = 330.0f;
					ScatterDistCm = 2400.0 + static_cast<double>(HashToUnitFloat(ReactSeed + 31u)) * 800.0;
				}
			}
			else if (DistCm <= 1650.0)
			{
				NewMood = ESpaceCivilianReactionMood::Fearful;
				NewAction = ESpaceCivilianHazardAction::SprintScatter;
				NewOverlay = ESpaceLocomotionOverlay::Jog;
				NewDbTag = JogSprintDatabaseTag();
				NewDbPath = JogSprintDatabasePath();
				NewSpeedCm = 300.0f;
				ScatterDistCm = 2000.0 + static_cast<double>(HashToUnitFloat(ReactSeed + 41u)) * 600.0;
			}
			else
			{
				NewMood = ESpaceCivilianReactionMood::Alert;
				NewAction = ESpaceCivilianHazardAction::BriskScatter;
				NewOverlay = ESpaceLocomotionOverlay::BriskWalk;
				NewDbTag = WalkBriskDatabaseTag();
				NewDbPath = WalkBriskDatabasePath();
				NewSpeedCm = 190.0f;
				ScatterDistCm = 1600.0 + static_cast<double>(HashToUnitFloat(ReactSeed + 47u)) * 500.0;
			}
		}
		else
		{
			// Starship landing thruster wash (<= 16 m): shield/scatter swiftly outside downwash plume.
			if (DistCm <= static_cast<double>(ShipWashInnerFearRadiusCm))
			{
				NewMood = ESpaceCivilianReactionMood::Fearful;
				if (bInHasNearbyCover)
				{
					NewAction = ESpaceCivilianHazardAction::DuckCover;
					NewOverlay = ESpaceLocomotionOverlay::CombatCoverLow;
					NewDbTag = CombatCoverLowDatabaseTag();
					NewDbPath = CombatCoverLowDatabasePath();
					NewSpeedCm = 0.0f;
					ScatterDistCm = 0.0;
					bShouldDuck = true;
				}
				else
				{
					NewAction = ESpaceCivilianHazardAction::SprintScatter;
					NewOverlay = ESpaceLocomotionOverlay::Jog;
					NewDbTag = JogSprintDatabaseTag();
					NewDbPath = JogSprintDatabasePath();
					NewSpeedCm = 285.0f;
					ScatterDistCm = 1800.0 + static_cast<double>(HashToUnitFloat(ReactSeed + 53u)) * 500.0;
				}
			}
			else
			{
				NewMood = ESpaceCivilianReactionMood::Alert;
				NewAction = ESpaceCivilianHazardAction::BriskScatter;
				NewOverlay = ESpaceLocomotionOverlay::BriskWalk;
				NewDbTag = WalkBriskDatabaseTag();
				NewDbPath = WalkBriskDatabasePath();
				NewSpeedCm = 185.0f;
				ScatterDistCm = 1400.0 + static_cast<double>(HashToUnitFloat(ReactSeed + 59u)) * 500.0;
			}
		}

		State.bActive = true;
		State.bJustTriggered = true;
		State.bJustRecovered = false;
		State.bLastHazardWasGunfire = TriggerPulse->bIsGunfire;
		State.ReactionMood = NewMood;
		State.Action = NewAction;
		State.SuggestedOverlay = NewOverlay;
		State.PoseSearchDatabaseTag = NewDbTag;
		State.PoseSearchDatabasePath = NewDbPath;
		State.TargetSpeedCmPerSec = NewSpeedCm;
		State.bShouldCrouchDuck = bShouldDuck;
		State.bBreakCasualSmartSlot = true;
		State.HazardOriginWorldCm = TriggerPulse->OriginWorldCm;
		State.ScatterDirectionWorld = ScatterDir;
		State.SuggestedScatterTargetWorldCm = InNpcLocationCm + ScatterDir * ScatterDistCm;
		State.CalmElapsedSec = 0.0f;
		State.RecoveryDurationSec = FMath::Lerp(
			MinHazardRecoveryCalmSec,
			MaxHazardRecoveryCalmSec,
			HashToUnitFloat(ReactSeed + 71u));
		State.LastProcessedPulseId = TriggerPulse->PulseId;
		State.RigLogicMappedMood = ESpaceConversationMood::Defensive;
		State.FacialWeights = BuildHazardFacialWeights(NewMood);

		OutState = State;
		return true;
	}

	if (ExistingState == nullptr || !ExistingState->bActive)
	{
		return false;
	}

	ExistingState->bJustTriggered = false;
	ExistingState->bBreakCasualSmartSlot = false;
	if (InDeltaSeconds > 0.0f && FMath::IsFinite(InDeltaSeconds))
	{
		ExistingState->CalmElapsedSec += InDeltaSeconds;
	}

	if (ExistingState->CalmElapsedSec >= ExistingState->RecoveryDurationSec)
	{
		OutState = FSpaceCivilianHazardReactionState();
		OutState.bActive = false;
		OutState.bJustRecovered = true;
		OutState.ReactionMood = ESpaceCivilianReactionMood::Calm;
		OutState.Action = ESpaceCivilianHazardAction::None;
		OutState.SuggestedOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
		OutState.RecoveryDurationSec = ExistingState->RecoveryDurationSec;
		OutState.CalmElapsedSec = ExistingState->CalmElapsedSec;
		OutState.LastProcessedPulseId = ExistingState->LastProcessedPulseId;
		ActiveHazardReactions.Remove(InNpcId);
		return false;
	}

	OutState = *ExistingState;
	return true;
}

bool FSpaceCivilianMicroBehaviorDirector::QueryCivilianHazardReaction(
	int32 InNpcId,
	FSpaceCivilianHazardReactionState& OutState) const
{
	OutState = FSpaceCivilianHazardReactionState();
	const FSpaceCivilianHazardReactionState* Found = ActiveHazardReactions.Find(InNpcId);
	if (Found == nullptr || !Found->bActive)
	{
		return false;
	}
	OutState = *Found;
	return true;
}

void FSpaceCivilianMicroBehaviorDirector::ClearNpcState(int32 InNpcId, double InWorldTimeSec)
{
	CancelMicroEncounterForNpc(InNpcId, InWorldTimeSec, /*bInApplyCooldown=*/false);
	ActiveHazardReactions.Remove(InNpcId);
	PlayerGreetingStates.Remove(InNpcId);
	EncounterCooldownUntilSec.Remove(InNpcId);
}

int32 FSpaceCivilianMicroBehaviorDirector::ActiveHazardReactorCount() const
{
	int32 ActiveCount = 0;
	for (const TPair<int32, FSpaceCivilianHazardReactionState>& Pair : ActiveHazardReactions)
	{
		if (Pair.Value.bActive)
		{
			++ActiveCount;
		}
	}
	return ActiveCount;
}

FName FSpaceCivilianMicroBehaviorDirector::ReactionMoodToName(ESpaceCivilianReactionMood InMood)
{
	switch (InMood)
	{
	case ESpaceCivilianReactionMood::Alert:   { static const FName V(TEXT("Alert"));   return V; }
	case ESpaceCivilianReactionMood::Fearful: { static const FName V(TEXT("Fearful")); return V; }
	case ESpaceCivilianReactionMood::Calm:
	default:                                  { static const FName V(TEXT("Calm"));    return V; }
	}
}

FName FSpaceCivilianMicroBehaviorDirector::HazardActionToName(ESpaceCivilianHazardAction InAction)
{
	switch (InAction)
	{
	case ESpaceCivilianHazardAction::DuckCover:     { static const FName V(TEXT("DuckCover"));     return V; }
	case ESpaceCivilianHazardAction::BriskScatter:  { static const FName V(TEXT("BriskScatter"));  return V; }
	case ESpaceCivilianHazardAction::SprintScatter: { static const FName V(TEXT("SprintScatter")); return V; }
	case ESpaceCivilianHazardAction::None:
	default:                                        { static const FName V(TEXT("None"));          return V; }
	}
}

FSpaceIdleMicroFidgetState FSpaceCivilianMicroBehaviorDirector::EvaluateIdleMicroFidget(
	int32 InNpcId,
	double InWorldTimeSec,
	bool bInAtCounterOrRail,
	const FVector& InNpcLocationCm,
	const FVector& InNpcForwardWorld,
	const FVector& InPlanetUpWorld,
	ESpaceConversationMood InBaselineMood)
{
	FSpaceIdleMicroFidgetState Out;

	const double SafeTimeSec = (FMath::IsFinite(InWorldTimeSec) && InWorldTimeSec > 0.0) ? InWorldTimeSec : 0.0;
	const uint32 BaseHash = HashUint32(static_cast<uint32>(InNpcId) * 0x9E3779B1u ^ 0x51F15E5u);
	const float CycleDurationSec = FMath::Lerp(
		MinIdleFidgetDurationSec,
		MaxIdleFidgetDurationSec,
		HashToUnitFloat(BaseHash + 13u));
	const double PhaseSaltSec = static_cast<double>(HashToUnitFloat(BaseHash + 29u)) * static_cast<double>(CycleDurationSec);
	const double ShiftedTimeSec = SafeTimeSec + PhaseSaltSec;

	const int32 CycleIndex = static_cast<int32>(FMath::FloorToDouble(ShiftedTimeSec / static_cast<double>(CycleDurationSec)));
	const float Phase01 = FMath::Clamp(
		static_cast<float>(FMath::Fmod(ShiftedTimeSec, static_cast<double>(CycleDurationSec)) / static_cast<double>(CycleDurationSec)),
		0.0f,
		1.0f);

	static constexpr ESpaceIdleMicroFidget CounterCycle[4] = {
		ESpaceIdleMicroFidget::RelaxedCounterLean,
		ESpaceIdleMicroFidget::CheckDatapadWrist,
		ESpaceIdleMicroFidget::WeightShift,
		ESpaceIdleMicroFidget::GlanceSkyShips,
	};
	static constexpr ESpaceIdleMicroFidget OpenGroundCycle[3] = {
		ESpaceIdleMicroFidget::CheckDatapadWrist,
		ESpaceIdleMicroFidget::WeightShift,
		ESpaceIdleMicroFidget::GlanceSkyShips,
	};

	const int32 StartOffset = static_cast<int32>(BaseHash % (bInAtCounterOrRail ? 4u : 3u));
	const ESpaceIdleMicroFidget ChosenFidget = bInAtCounterOrRail
		? CounterCycle[(CycleIndex + StartOffset) % 4]
		: OpenGroundCycle[(CycleIndex + StartOffset) % 3];

	FVector SafeFwd;
	FVector SafeRight;
	FVector SafeUp;
	BuildSafePlanetTangentFrame(InNpcForwardWorld, InPlanetUpWorld, SafeFwd, SafeRight, SafeUp);
	const FVector EyeWorldCm = InNpcLocationCm + SafeUp * 155.0;

	Out.Fidget = ChosenFidget;
	Out.CycleIndex = CycleIndex;
	Out.CycleDurationSec = CycleDurationSec;
	Out.Phase01 = Phase01;
	Out.WeightShiftOffset01 = FMath::Sin(Phase01 * UE_TWO_PI);

	switch (ChosenFidget)
	{
	case ESpaceIdleMicroFidget::CheckDatapadWrist:
	{
		const float ScanSign = ((BaseHash & 1u) != 0u) ? 1.0f : -1.0f;
		Out.Gesture = ESpaceConversationGesture::CheckDatapad;
		Out.bHasLookAtOffset = true;
		Out.HeadYawOffsetRad = 0.12f * ScanSign;
		Out.HeadPitchOffsetRad = -0.28f;
		Out.LookAtWorldCm = EyeWorldCm + SafeFwd * 58.0 + SafeRight * (14.0 * static_cast<double>(ScanSign)) - SafeUp * 34.0;
		break;
	}

	case ESpaceIdleMicroFidget::GlanceSkyShips:
	{
		// Smoothly track passing orbital/atmospheric starship traffic overhead.
		const float SweepCos = FMath::Cos(Phase01 * UE_PI);
		const float SweepSign = ((static_cast<uint32>(CycleIndex) ^ BaseHash) & 1u) != 0u ? 1.0f : -1.0f;
		Out.Gesture = ESpaceConversationGesture::IdleListen;
		Out.bHasLookAtOffset = true;
		Out.HeadYawOffsetRad = 0.36f * SweepCos * SweepSign;
		Out.HeadPitchOffsetRad = 0.30f;
		Out.LookAtWorldCm = EyeWorldCm
			+ SafeFwd * 280.0
			+ SafeRight * (170.0 * static_cast<double>(SweepCos * SweepSign))
			+ SafeUp * 210.0;
		break;
	}

	case ESpaceIdleMicroFidget::RelaxedCounterLean:
	{
		const float Sway = FMath::Sin(Phase01 * UE_PI);
		Out.Gesture = (Phase01 >= 0.35f && Phase01 <= 0.68f)
			? ESpaceConversationGesture::NodAgree
			: ESpaceConversationGesture::IdleListen;
		Out.bHasLookAtOffset = true;
		Out.HeadYawOffsetRad = 0.18f * Sway;
		Out.HeadPitchOffsetRad = -0.04f;
		Out.LookAtWorldCm = EyeWorldCm + SafeFwd * 260.0 + SafeRight * (62.0 * static_cast<double>(Sway)) - SafeUp * 8.0;
		break;
	}

	case ESpaceIdleMicroFidget::WeightShift:
	default:
	{
		Out.Gesture = ESpaceConversationGesture::IdleListen;
		Out.bHasLookAtOffset = true;
		Out.HeadYawOffsetRad = 0.20f * Out.WeightShiftOffset01;
		Out.HeadPitchOffsetRad = 0.02f * FMath::Cos(Phase01 * UE_TWO_PI);
		Out.LookAtWorldCm = EyeWorldCm
			+ SafeFwd * 320.0
			+ SafeRight * (88.0 * static_cast<double>(Out.WeightShiftOffset01))
			+ SafeUp * (8.0 * static_cast<double>(FMath::Cos(Phase01 * UE_TWO_PI)));
		break;
	}
	}

	Out.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
		InBaselineMood,
		/*bInIsSpeaking=*/false,
		Out.Gesture,
		static_cast<float>(ShiftedTimeSec),
		/*bInYieldingToPlayer=*/false,
		1.0f);
	if (ChosenFidget == ESpaceIdleMicroFidget::RelaxedCounterLean)
	{
		Out.FacialWeights.PostureOpenness = FMath::Max(Out.FacialWeights.PostureOpenness, 0.72f);
	}
	else if (ChosenFidget == ESpaceIdleMicroFidget::CheckDatapadWrist)
	{
		Out.FacialWeights.BrowFurrow = FMath::Clamp(Out.FacialWeights.BrowFurrow + 0.06f, 0.0f, 1.0f);
	}

	return Out;
}

FName FSpaceCivilianMicroBehaviorDirector::IdleMicroFidgetToName(ESpaceIdleMicroFidget InFidget)
{
	switch (InFidget)
	{
	case ESpaceIdleMicroFidget::CheckDatapadWrist:  { static const FName V(TEXT("CheckDatapadWrist"));  return V; }
	case ESpaceIdleMicroFidget::WeightShift:        { static const FName V(TEXT("WeightShift"));        return V; }
	case ESpaceIdleMicroFidget::GlanceSkyShips:     { static const FName V(TEXT("GlanceSkyShips"));     return V; }
	case ESpaceIdleMicroFidget::RelaxedCounterLean: { static const FName V(TEXT("RelaxedCounterLean")); return V; }
	default:                                        { static const FName V(TEXT("WeightShift"));        return V; }
	}
}

void FSpaceCivilianMicroBehaviorDirector::RemoveEncounterAtSwap(
	int32 InEncounterIdx,
	double InWorldTimeSec,
	bool bInApplyCooldown)
{
	if (!ActiveEncounters.IsValidIndex(InEncounterIdx))
	{
		return;
	}

	const FSpaceSocialMicroEncounter Removed = ActiveEncounters[InEncounterIdx];
	EncounterIdToIndex.Remove(Removed.EncounterId);
	NpcIdToEncounterId.Remove(Removed.NpcAId);
	NpcIdToEncounterId.Remove(Removed.NpcBId);

	if (bInApplyCooldown)
	{
		const double SafeTimeSec = FMath::IsFinite(InWorldTimeSec) ? InWorldTimeSec : LatestKnownWorldTimeSec;
		const double CooldownEndSec = SafeTimeSec + static_cast<double>(MicroEncounterCooldownSec);
		EncounterCooldownUntilSec.Add(Removed.NpcAId, CooldownEndSec);
		EncounterCooldownUntilSec.Add(Removed.NpcBId, CooldownEndSec);
	}

	ActiveEncounters.RemoveAtSwap(InEncounterIdx, EAllowShrinking::No);
	if (InEncounterIdx < ActiveEncounters.Num())
	{
		EncounterIdToIndex.Add(ActiveEncounters[InEncounterIdx].EncounterId, InEncounterIdx);
	}
}

uint64 NotifyCivilianHazardPulse(
	const FVector& WorldPosCm,
	float RadiusCm,
	bool bIsGunfire)
{
	return FSpaceCivilianMicroBehaviorDirector::GetGlobalDirector().NotifyHazardPulse(
		WorldPosCm,
		RadiusCm,
		bIsGunfire);
}
