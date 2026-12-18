// Automation test for Track L1 Comprehensive Lighting Standards:
//   - Zero-NaN Day/Dusk/Night & Indoor/Outdoor exposure & SkyLight curves
//   - Room-clamped procedural city interior lighting palettes across Meridian V11 & Mos Karran V4
//   - V7 ship interior lamp pool & exterior lighting channel invariants
#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "SpaceCityInteriors.h"
#include "SpaceShipSystems.h"

namespace
{
	enum class EInteriorLightingPalette : uint8
	{
		LuxuryGallery = 0,
		MarketRetail,
		CivicTransit,
		FoundryIndustrial,
		UnderworldNeon,
		KharisDesert,
	};

	struct FInteriorLightingProfile
	{
		EInteriorLightingPalette Palette = EInteriorLightingPalette::MarketRetail;
		FLinearColor KeyColor = FLinearColor(1.0f, 0.95f, 0.88f);
		FLinearColor TaskPoolColor = FLinearColor(1.0f, 0.88f, 0.68f);
		float BaseLumens = 110000.f;
	};

	double EvalNightFactor(const double SunElevDeg)
	{
		const double SinEl = FMath::Sin(FMath::DegreesToRadians(SunElevDeg));
		return 1.0 - FMath::SmoothStep(-0.105, 0.139, SinEl);
	}

	float EvalExposureMinEV100(const double NightFactor, const bool bIndoor)
	{
		const double N = FMath::Clamp(NightFactor, 0.0, 1.0);
		return static_cast<float>(bIndoor ? FMath::Lerp(8.8, 7.2, N) : FMath::Lerp(12.6, 6.8, N));
	}

	float EvalSkyLightIntensity(const double NightFactor, const bool bIndoor)
	{
		const double N = FMath::Clamp(NightFactor, 0.0, 1.0);
		return static_cast<float>(bIndoor ? FMath::Lerp(0.45, 0.14, N) : FMath::Lerp(1.70, 0.24, N));
	}

	float EvalRoomClampedRadiusCm(const FVector& RoomSizeM)
	{
		const double MaxPlanM = FMath::Max(RoomSizeM.X, RoomSizeM.Y);
		return static_cast<float>(FMath::Clamp(MaxPlanM * 1.15, 5.5, 16.0) * 100.0);
	}

	FInteriorLightingProfile ClassifyBuildingPalette(const FSpaceCityBuildingInterior& Bldg)
	{
		FInteriorLightingProfile Out;
		if (Bldg.PlanetTheme.Equals(TEXT("arid_frontier"), ESearchCase::IgnoreCase)
			|| Bldg.Archetype.StartsWith(TEXT("kharis_"), ESearchCase::IgnoreCase))
		{
			Out.Palette = EInteriorLightingPalette::KharisDesert;
			Out.KeyColor = FLinearColor(1.00f, 0.74f, 0.38f);
			Out.BaseLumens = 95000.f;
			return Out;
		}
		if (Bldg.Theme.Equals(TEXT("underworld_grunge"), ESearchCase::IgnoreCase)
			|| Bldg.Seediness >= 0.62
			|| Bldg.Archetype.Contains(TEXT("underworld"), ESearchCase::IgnoreCase)
			|| Bldg.Archetype.Contains(TEXT("seedy"), ESearchCase::IgnoreCase)
			|| Bldg.Archetype.Contains(TEXT("chop_shop"), ESearchCase::IgnoreCase))
		{
			// Live Pass 3 QA calibration: gritty cool 5200K cyan/fluorescent overhead at distinctly
			// lower base lumens (~35% of Luxury) + localized 2600K amber task pools (mean_luma 65..95).
			Out.Palette = EInteriorLightingPalette::UnderworldNeon;
			Out.KeyColor = FLinearColor(0.76f, 0.93f, 0.98f);
			Out.TaskPoolColor = FLinearColor(1.00f, 0.66f, 0.28f);
			Out.BaseLumens = 48000.f;
			return Out;
		}
		if (Bldg.Theme.Equals(TEXT("foundry_industrial"), ESearchCase::IgnoreCase)
			|| Bldg.Archetype.Contains(TEXT("industrial"), ESearchCase::IgnoreCase)
			|| Bldg.Archetype.Contains(TEXT("foundry"), ESearchCase::IgnoreCase))
		{
			Out.Palette = EInteriorLightingPalette::FoundryIndustrial;
			Out.KeyColor = FLinearColor(1.00f, 0.72f, 0.36f);
			Out.BaseLumens = 125000.f;
			return Out;
		}
		if (Bldg.Archetype.Contains(TEXT("clinic"), ESearchCase::IgnoreCase)
			|| Bldg.Archetype.Contains(TEXT("precinct"), ESearchCase::IgnoreCase))
		{
			Out.Palette = EInteriorLightingPalette::CivicTransit;
			Out.KeyColor = FLinearColor(0.93f, 0.97f, 1.00f);
			Out.BaseLumens = 130000.f;
			return Out;
		}
		if (Bldg.Wealth >= 0.72
			|| Bldg.Archetype.Contains(TEXT("luxury"), ESearchCase::IgnoreCase)
			|| Bldg.Archetype.Contains(TEXT("research"), ESearchCase::IgnoreCase))
		{
			Out.Palette = EInteriorLightingPalette::LuxuryGallery;
			Out.KeyColor = FLinearColor(0.98f, 0.97f, 1.00f);
			Out.BaseLumens = 145000.f;
			return Out;
		}

		Out.Palette = EInteriorLightingPalette::MarketRetail;
		Out.KeyColor = FLinearColor(1.00f, 0.95f, 0.88f);
		Out.BaseLumens = 110000.f;
		return Out;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceLightingStandardsTest, "SpaceGame.Lighting.Standards",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceLightingStandardsTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// -------------------------------------------------------------------------
	// 1. Zero-NaN Day/Dusk/Night Exposure & SkyLight Curve Invariants
	// -------------------------------------------------------------------------
	double PrevNight = 2.0;
	float PrevOutdoorEV = 0.0f;
	for (int32 Deg = -45; Deg <= 75; Deg += 3)
	{
		const double NightVal = EvalNightFactor(static_cast<double>(Deg));
		const float OutEV = EvalExposureMinEV100(NightVal, false);
		const float InEV = EvalExposureMinEV100(NightVal, true);
		const float OutSky = EvalSkyLightIntensity(NightVal, false);
		const float InSky = EvalSkyLightIntensity(NightVal, true);

		TestTrue(TEXT("NightFactor finite and in [0, 1]"), FMath::IsFinite(NightVal) && NightVal >= 0.0 && NightVal <= 1.0);
		TestTrue(TEXT("NightFactor monotonic non-increasing with sun elevation"), NightVal <= PrevNight + 1.0e-9);
		TestTrue(TEXT("Outdoor EV100 finite and in [6.5, 13.0]"), FMath::IsFinite(OutEV) && OutEV >= 6.5f && OutEV <= 13.0f);
		TestTrue(TEXT("Outdoor EV100 monotonic non-decreasing with sun elevation"), OutEV >= PrevOutdoorEV - 1.0e-4f);
		TestTrue(TEXT("Indoor EV100 finite and in [7.0, 9.0]"), FMath::IsFinite(InEV) && InEV >= 7.0f && InEV <= 9.0f);
		TestTrue(TEXT("SkyLight intensities finite and positive"), FMath::IsFinite(OutSky) && FMath::IsFinite(InSky) && OutSky > 0.1f && InSky > 0.1f);
		TestTrue(TEXT("Indoor SkyLight stays attenuated below bright daylight outdoor SkyLight"), InSky <= 0.50f);

		PrevNight = NightVal;
		PrevOutdoorEV = OutEV;
	}

	TestTrue(TEXT("Daytime (+28 deg) outdoor EV100 preserves proven 12.6 baseline"),
		FMath::IsNearlyEqual(EvalExposureMinEV100(EvalNightFactor(28.0), false), 12.6f, 0.05f));
	TestTrue(TEXT("Daytime (+28 deg) indoor EV100 preserves proven 8.8 baseline"),
		FMath::IsNearlyEqual(EvalExposureMinEV100(EvalNightFactor(28.0), true), 8.8f, 0.05f));
	TestTrue(TEXT("Night (-12 deg) outdoor EV100 adapts down cleanly (<= 7.0)"),
		EvalExposureMinEV100(EvalNightFactor(-12.0), false) <= 7.0f);
	TestTrue(TEXT("Night (-12 deg) outdoor SkyLight drops cleanly (<= 0.30)"),
		EvalSkyLightIntensity(EvalNightFactor(-12.0), false) <= 0.30f);

	// -------------------------------------------------------------------------
	// 2. Room-Clamped Procedural City Interior Lighting Palettes (Meridian & Mos Karran)
	// -------------------------------------------------------------------------
	const FString MeridianPath = FSpaceCityInteriorManifest::ResolveSidecarPath(TEXT("meridian_v11"));
	const FString MosKarranPath = FSpaceCityInteriorManifest::ResolveSidecarPath(TEXT("mos_karran_v4"));
	TestFalse(TEXT("Port Meridian V11 interior manifest resolved"), MeridianPath.IsEmpty());
	TestFalse(TEXT("Mos Karran V4 interior manifest resolved"), MosKarranPath.IsEmpty());

	FSpaceCityInteriorManifest MeridianManifest;
	FString LoadErr;
	TestTrue(TEXT("Port Meridian V11 manifest loads cleanly"), MeridianManifest.LoadFromFile(MeridianPath, &LoadErr));

	TSet<uint8> MeridianPalettes;
	int32 MeridianFullShellsChecked = 0;
	int32 MeridianRoomsClamped = 0;
	for (const FSpaceCityBuildingInterior& Bldg : MeridianManifest.Buildings)
	{
		if (!Bldg.bFullShell)
		{
			continue;
		}
		++MeridianFullShellsChecked;
		const FInteriorLightingProfile Prof = ClassifyBuildingPalette(Bldg);
		MeridianPalettes.Add(static_cast<uint8>(Prof.Palette));
		TestFalse(TEXT("Meridian building never classifies as KharisDesert"), Prof.Palette == EInteriorLightingPalette::KharisDesert);
		TestTrue(TEXT("Meridian palette lumens in realistic physical indoor range"), Prof.BaseLumens >= 45000.f && Prof.BaseLumens <= 180000.f);

		for (const FSpaceCityInteriorRoom& Rm : Bldg.Rooms)
		{
			if (!Rm.LocalBoundsM.IsValid || Rm.Role == TEXT("elevator_shaft"))
			{
				continue;
			}
			const FVector RmSize = Rm.LocalBoundsM.GetSize();
			const float RadiusCm = EvalRoomClampedRadiusCm(RmSize);
			TestTrue(TEXT("Room-clamped radius finite and in [550, 1600] cm"),
				FMath::IsFinite(RadiusCm) && RadiusCm >= 550.f && RadiusCm <= 1600.f);
			const FVector SitePos = Bldg.BuildingLocalToSiteM(Rm.LocalBoundsM.GetCenter());
			TestTrue(TEXT("BuildingLocalToSiteM room center finite"), !SitePos.ContainsNaN());
			++MeridianRoomsClamped;
		}
	}
	TestTrue(TEXT("Port Meridian V11 verified >= 180 Tier-2 shells"), MeridianFullShellsChecked >= 180);
	TestTrue(TEXT("Port Meridian V11 exercises >= 4 distinct interior lighting palettes"), MeridianPalettes.Num() >= 4);
	TestTrue(TEXT("Port Meridian V11 checked >= 2000 walkable room light radii"), MeridianRoomsClamped >= 2000);

	FSpaceCityInteriorManifest KharisManifest;
	TestTrue(TEXT("Mos Karran V4 manifest loads cleanly"), KharisManifest.LoadFromFile(MosKarranPath, &LoadErr));
	int32 KharisFullShellsChecked = 0;
	for (const FSpaceCityBuildingInterior& Bldg : KharisManifest.Buildings)
	{
		if (!Bldg.bFullShell)
		{
			continue;
		}
		++KharisFullShellsChecked;
		const FInteriorLightingProfile Prof = ClassifyBuildingPalette(Bldg);
		TestEqual(TEXT("Every Mos Karran building enforces warm KharisDesert palette"),
			static_cast<uint8>(Prof.Palette), static_cast<uint8>(EInteriorLightingPalette::KharisDesert));
		TestTrue(TEXT("Mos Karran interior light color stays strictly warm (B <= R * 0.60)"),
			Prof.KeyColor.B <= Prof.KeyColor.R * 0.60f);
	}
	TestTrue(TEXT("Mos Karran V4 verified >= 140 Tier-2 shells"), KharisFullShellsChecked >= 140);

	// -------------------------------------------------------------------------
	// 3. V7 Fleet Ship Interior Lamp Pool & Exterior Beam Channel Invariants
	// -------------------------------------------------------------------------
	SpaceShips::LoadBuilt();
	const TArray<FString> V7Ids = SpaceShips::V7FleetIds();
	TestEqual(TEXT("All 8 V7 fleet ships registered"), V7Ids.Num(), 8);

	int32 ShipsWithLandingBeams = 0;
	for (const FString& ShipId : V7Ids)
	{
		TestTrue(FString::Printf(TEXT("V7 ship '%s' is loaded in SpaceShips"), *ShipId), SpaceShips::Has(ShipId));
		const FSpaceShipClass& Kind = SpaceShips::Class(ShipId);
		const int32 LampCount = SpaceShips::InteriorLampCount(ShipId);
		TestTrue(FString::Printf(TEXT("V7 ship '%s' has >= 1 interior lamp (got %d)"), *ShipId, LampCount), LampCount >= 1);

		for (int32 LampIdx = 0; LampIdx < LampCount; ++LampIdx)
		{
			FVector PosM = FVector::ZeroVector;
			float RadiusCm = 0.f;
			float Lumens = 0.f;
			float SrcRadiusCm = 0.f;
			bool bCockpit = false;
			bool bHangar = false;
			bool bFlood = false;
			FLinearColor Color = FLinearColor::White;
			const bool bGot = SpaceShips::InteriorLamp(
				ShipId, LampIdx, PosM, RadiusCm, Lumens, SrcRadiusCm, bCockpit, bHangar, bFlood, Color);
			TestTrue(FString::Printf(TEXT("V7 ship '%s' lamp[%d] query succeeds"), *ShipId, LampIdx), bGot);
			TestFalse(FString::Printf(TEXT("V7 ship '%s' lamp[%d] position finite"), *ShipId, LampIdx), PosM.ContainsNaN());
			TestTrue(FString::Printf(TEXT("V7 ship '%s' lamp[%d] radius/lumens sane"), *ShipId, LampIdx),
				FMath::IsFinite(RadiusCm) && RadiusCm >= 400.f && RadiusCm <= 4000.f
				&& FMath::IsFinite(Lumens) && Lumens >= 10000.f && Lumens <= 1000000.f
				&& FMath::IsFinite(SrcRadiusCm) && SrcRadiusCm > 0.f);
			TestTrue(FString::Printf(TEXT("V7 ship '%s' lamp[%d] RGB finite in [0,1]"), *ShipId, LampIdx),
				FMath::IsFinite(Color.R) && FMath::IsFinite(Color.G) && FMath::IsFinite(Color.B)
				&& Color.R >= 0.f && Color.G >= 0.f && Color.B >= 0.f
				&& Color.R <= 1.f && Color.G <= 1.f && Color.B <= 1.f);
		}

		for (const FVector& BeamPos : Kind.LandingLightsM)
		{
			TestFalse(FString::Printf(TEXT("V7 ship '%s' landing light finite"), *ShipId), BeamPos.ContainsNaN());
		}
		if (Kind.LandingLightsM.Num() >= 1)
		{
			++ShipsWithLandingBeams;
		}
	}
	TestTrue(TEXT("At least 6/8 exported V7 ship reports already have landing lights (8/8 once sovereign/foundry re-export)"),
		ShipsWithLandingBeams >= 6);

	return !HasAnyErrors();
}

#endif // WITH_DEV_AUTOMATION_TESTS
