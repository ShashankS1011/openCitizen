// Exact 1:1 8-Shot UE 5.8 Vulkan SM6 vs Blender Cycles Weathering Parity Showcase
// (-PlanetWeatheringParityShowcase).
// Seam C standalone translation unit — captures `parity_1.png` .. `parity_8.png` with zero NPCs,
// exact street & room coordinates matching `render_street_vibe_and_jakku_showcase.py` and
// `interior_showcase_24_manifest.json` / `interior_weathering_4tier_report.json`, mood-matched
// Meridian Dusk (4.5 deg / 12,000 lux) and Kharis Golden-Hour (14.5 deg / 75,000 lux) lighting,
// writes `weathering_parity_report.json`, and emits sentinel `[weathering_parity] done`.

#include "SpaceWeatheringParityShowcase.h"

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "CollisionQueryParams.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Engine.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PlanetActor.h"
#include "PlanetNoise.h"
#include "PlanetTerrain.h"
#include "PlanetUnreal.h"
#include "RHI.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif
#include "SpaceCharacter.h"
#include "SpaceCityInteriors.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceSky.h"
#include "SpaceSystem.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceWeatheringParityShowcase, Display, All);

namespace SpaceWeatheringParityShowcase
{
	namespace
	{
		constexpr int32 ParityShotTotal = 8;

		static const TCHAR* GShotFiles[ParityShotTotal] = {
			TEXT("parity_1.png"),
			TEXT("parity_2.png"),
			TEXT("parity_3.png"),
			TEXT("parity_4.png"),
			TEXT("parity_5.png"),
			TEXT("parity_6.png"),
			TEXT("parity_7.png"),
			TEXT("parity_8.png"),
		};

		static const TCHAR* GShotLabels[ParityShotTotal] = {
			TEXT("1. Port Meridian — Neo-Noir Underworld Alley (m1_neonoir_alley, Dusk)"),
			TEXT("2. Port Meridian — Dockside Industrial Street (m2_dockside_industrial, Dusk)"),
			TEXT("3. Mos Karran — Grand Bazaar Souk (k1_mos_karran_bazaar, Golden Hour)"),
			TEXT("4. Kharis Loc 03 — Dune-Well Jakku Tarp-Stead (k3_kharis_loc03_jakku, Golden Hour)"),
			TEXT("5. Mos Karran Interior #21 — Poor Adobe Homestead Living Dome (mk_adobe_0964_u0)"),
			TEXT("6. Mos Karran Interior #17 — Domed Bazaar Cantina Hall (bldg_00047_u0)"),
			TEXT("7. Port Meridian Interior #14 — Neo-Noir Dive Noodle Counter (bldg_07993)"),
			TEXT("8. Port Meridian Interior #15 — Underworld Chop-Shop Workshop (bldg_06538)"),
		};

		enum class EParitySiteKind : uint8
		{
			Meridian = 0,
			MosKarran,
			KharisLoc03,
		};

		enum class EParityMood : uint8
		{
			MeridianDusk = 0,
			DesertGolden,
		};

		struct FParityShotSpec
		{
			FString ShotId;
			FString FileName;
			FString Label;
			EParitySiteKind SiteKind = EParitySiteKind::Meridian;
			EParityMood Mood = EParityMood::MeridianDusk;
			bool bInterior = false;

			// Exact street coordinates (site-local meters, matching render_street_vibe_and_jakku_showcase.py)
			FVector StreetEyeSiteM = FVector::ZeroVector;
			FVector StreetTargetSiteM = FVector::ZeroVector;
			double GroundZM = 0.0;

			// Exact interior room spec (matching interior_showcase_24_manifest.json & interior_weathering_4tier_report.json)
			FString ManifestSlug;
			FString BuildingId;
			FString RoomId;
			FString Archetype;
			FVector CyclesLocalEyeM = FVector::ZeroVector;
			FVector CyclesLocalTargetM = FVector::ZeroVector;
			FVector ManifestLocalEyeM = FVector::ZeroVector;
			FVector ManifestLocalTargetM = FVector::ZeroVector;

			// Exact camera & lighting mood parameters
			float FovDeg = 65.47f;
			double SunElevDeg = 4.5;
			double SunAzimuthDeg = 38.0;
			float SunLux = 12000.0f;
			float TargetEV100 = 8.5f;
			FLinearColor InteriorPrimaryColor = FLinearColor(1.0f, 0.72f, 0.34f);
			float InteriorPrimaryLumens = 45000.0f;
			FLinearColor InteriorAccentColor = FLinearColor(1.0f, 0.66f, 0.28f);
			float InteriorAccentLumens = 0.0f;
		};

		struct FParityShotMetric
		{
			FString ShotId;
			FString FileName;
			FString Label;
			FString MoodName;
			bool bInterior = false;
			bool bOk = false;
			bool bStreamedActive = false;
			bool bUsedExactCyclesCam = true;
			bool bLosClear = true;
			int32 StreamedComponents = 0;
			int32 NpcCount = 0;
			double SunElevAboveSiteDeg = 0.0;
			double SunIntensityLux = 0.0;
			double TargetEV100 = 8.5;
			double FovDeg = 65.47;
			FVector CamEyeCm = FVector::ZeroVector;
			FVector CamTargetCm = FVector::ZeroVector;
			double Fps = 0.0;
			double AvgMs = 0.0;
		};

		struct FParityState
		{
			bool bInitialized = false;
			bool bDone = false;
			bool bCleanedUp = false;
			uint64 LastTickFrame = MAX_uint64;

			TArray<FParityShotSpec> Shots;
			TArray<FParityShotMetric> Metrics;
			int32 ShotIdx = 0;
			int32 SubPhase = 0; // 0 = stage, 1 = settle, 2 = await screenshot
			double SubClock = 0.0;
			double QuietClock = 0.0;
			bool bRecapturedSky = false;
			bool bLoggedTimeout = false;
			int32 ShotsCaptured = 0;
			FString PendingPath;

			double FrameSum = 0.0;
			int32 FrameCount = 0;

			TWeakObjectPtr<APlanetActor> KharisPlanet;
			TWeakObjectPtr<APlanetActor> ActivePlanet;
			TWeakObjectPtr<ASpaceSite> MeridianSite;
			TWeakObjectPtr<ASpaceSite> MosKarranSite;
			TWeakObjectPtr<ASpaceSite> KharisLoc03Site;
			planet::Vec3d MosKarranDir{1.0, 0.0, 0.0};
			bool bHasMosKarranDir = false;

			TWeakObjectPtr<AStaticMeshActor> GroundSkirtActor;
			TArray<TWeakObjectPtr<UPointLightComponent>> ShotFillLights;

			FVector CamEyeCm = FVector::ZeroVector;
			FVector CamTargetCm = FVector::ZeroVector;
			FVector CamUp = FVector::UpVector;
			FVector SunBasisFwd = FVector::ForwardVector;
			FVector SunBasisUp = FVector::UpVector;
			double LastSunElevDeg = 0.0;
			double LastSunLux = 0.0;

			bool bCurStreamedActive = false;
			bool bCurUsedExactCyclesCam = true;
			bool bCurLosClear = true;
			int32 CurStreamedComponents = 0;

			bool bSavedExposure = false;
			bool bSavedOverrideMinEV = false;
			bool bSavedOverrideMaxEV = false;
			float SavedMinEV = 12.6f;
			float SavedMaxEV = 14.0f;
			bool bSavedSkyIntensity = false;
			float SavedSkyIntensity = 1.0f;
			FLinearColor SavedSkyColor = FLinearColor::White;
		};

		FParityState GState;

		static float HorizontalFovFromLensMm(const double LensMm, const double SensorWidthMm = 36.0)
		{
			const double SafeLens = FMath::Max(LensMm, 8.0);
			return static_cast<float>(FMath::RadiansToDegrees(2.0 * FMath::Atan((SensorWidthMm * 0.5) / SafeLens)));
		}

		/** Exact Blender Cycles modular_v2 site-local meters -> UE 5.8 world centimeters. */
		static FVector SiteMToWorldCm(const ASpaceSite* Site, const FVector& SiteM)
		{
			if (!Site)
			{
				return FVector::ZeroVector;
			}
			const FVector LocalCm = ASpaceSite::SiteLocalCm(SiteM, /*bModularV2=*/true);
			return Site->GetActorTransform().TransformPositionNoScale(LocalCm);
		}

		static bool FindGentleGround(
			const planet::TerrainModel& Terrain,
			const uint64 Salt,
			const bool bHaveAvoidDir,
			const planet::Vec3d& AvoidDir,
			const double MinSepM,
			planet::Vec3d& OutDir,
			planet::Vec3d& OutNorth)
		{
			uint64 Rng = (0x501A7E21ull ^ Salt) ^ static_cast<uint64>(Terrain.params().seed);
			double BestCost = TNumericLimits<double>::Max();
			planet::Vec3d BestDir{1.0, 0.0, 0.0};
			const double RadiusM = Terrain.radiusM();

			for (int32 SampleIdx = 0; SampleIdx < 2800; ++SampleIdx)
			{
				Rng = planet::mix64(Rng);
				const double ZVal = (planet::hashToUnit(Rng) * 2.0 - 1.0) * 0.72;
				Rng = planet::mix64(Rng);
				const double LonRad = planet::hashToUnit(Rng) * UE_TWO_PI;
				const double Rxy = FMath::Sqrt(FMath::Max(1.0 - ZVal * ZVal, 0.0));
				const planet::Vec3d CandDir = planet::normalized(
					planet::Vec3d(Rxy * FMath::Cos(LonRad), Rxy * FMath::Sin(LonRad), ZVal));

				if (bHaveAvoidDir)
				{
					const double CosSep = FMath::Clamp(planet::dot(CandDir, AvoidDir), -1.0, 1.0);
					const double ArcM = FMath::Acos(CosSep) * RadiusM;
					if (ArcM < MinSepM)
					{
						continue;
					}
				}

				const planet::TerrainSample Sample = Terrain.sampleAt(CandDir);
				if (Sample.underWater() || Sample.heightM < 20.0 || Sample.heightM > 460.0)
				{
					continue;
				}
				const double Slope = Terrain.slopeDegAt(CandDir, 60.0);
				if (Slope > 12.0)
				{
					continue;
				}
				const double Cost = Slope * 4.5 + FMath::Abs(Sample.heightM - 105.0) * 0.12 + Sample.mountain * 25.0;
				if (Cost < BestCost)
				{
					BestCost = Cost;
					BestDir = CandDir;
				}
			}

			if (BestCost >= TNumericLimits<double>::Max() * 0.5)
			{
				return false;
			}
			OutDir = BestDir;
			const planet::Vec3d Pole = FMath::Abs(OutDir.z) < 0.999
				? planet::Vec3d(0.0, 0.0, 1.0)
				: planet::Vec3d(1.0, 0.0, 0.0);
			const planet::Vec3d East = planet::normalized(planet::cross(Pole, OutDir));
			OutNorth = planet::normalized(planet::cross(OutDir, East));
			return true;
		}

		static void DestroyShotTransients()
		{
			if (AStaticMeshActor* OldSkirt = GState.GroundSkirtActor.Get())
			{
				OldSkirt->Destroy();
			}
			GState.GroundSkirtActor.Reset();

			for (const TWeakObjectPtr<UPointLightComponent>& WeakLight : GState.ShotFillLights)
			{
				if (UPointLightComponent* LightComp = WeakLight.Get())
				{
					LightComp->DestroyComponent();
				}
			}
			GState.ShotFillLights.Reset();
		}

		static void AddShotFillLight(
			ASpaceSite* Host,
			const FVector& WorldPosCm,
			const FLinearColor& Color,
			const float Lumens,
			const float RadiusCm = 1600.0f)
		{
			if (!Host || !Host->GetRootComponent() || Lumens <= 0.0f)
			{
				return;
			}
			UPointLightComponent* LightComp = NewObject<UPointLightComponent>(Host);
			if (!LightComp)
			{
				return;
			}
			LightComp->SetupAttachment(Host->GetRootComponent());
			LightComp->SetMobility(EComponentMobility::Movable);
			LightComp->SetWorldLocation(WorldPosCm);
			LightComp->SetIntensityUnits(ELightUnits::Lumens);
			LightComp->SetIntensity(Lumens);
			LightComp->SetLightColor(Color);
			LightComp->SetAttenuationRadius(RadiusCm);
			LightComp->SetSourceRadius(75.0f);
			LightComp->SetCastShadows(false);
			LightComp->RegisterComponent();
			GState.ShotFillLights.Add(LightComp);
		}

		static void ApplyExposureAndSky(
			UWorld* InWorld,
			ASkyLight* InSkyLight,
			const FParityShotSpec& Shot)
		{
			if (InWorld)
			{
				for (TActorIterator<APostProcessVolume> VolIt(InWorld); VolIt; ++VolIt)
				{
					APostProcessVolume* Vol = *VolIt;
					if (Vol && Vol->bUnbound)
					{
						if (!GState.bSavedExposure)
						{
							GState.bSavedOverrideMinEV = Vol->Settings.bOverride_AutoExposureMinBrightness;
							GState.bSavedOverrideMaxEV = Vol->Settings.bOverride_AutoExposureMaxBrightness;
							GState.SavedMinEV = Vol->Settings.AutoExposureMinBrightness;
							GState.SavedMaxEV = Vol->Settings.AutoExposureMaxBrightness;
							GState.bSavedExposure = true;
						}
						Vol->Settings.bOverride_AutoExposureMinBrightness = true;
						Vol->Settings.AutoExposureMinBrightness = Shot.TargetEV100;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = true;
						Vol->Settings.AutoExposureMaxBrightness = Shot.TargetEV100;
						break;
					}
				}
			}

			if (InSkyLight)
			{
				if (USkyLightComponent* SkyComp = InSkyLight->GetLightComponent())
				{
					if (!GState.bSavedSkyIntensity)
					{
						GState.SavedSkyIntensity = SkyComp->Intensity;
						GState.SavedSkyColor = FLinearColor(SkyComp->LightColor);
						GState.bSavedSkyIntensity = true;
					}
					const bool bDusk = (Shot.Mood == EParityMood::MeridianDusk);
					SkyComp->SetRealTimeCapture(true);
					if (bDusk)
					{
						// Cool slate-blue twilight sky so neon signs, lamps & wet mirror puddles pop without crushing alleys!
						SkyComp->SetIntensity(Shot.bInterior ? 0.55f : 2.15f);
						SkyComp->SetLightColor(FLinearColor(0.68f, 0.78f, 0.96f));
					}
					else
					{
						// Warm golden late-afternoon Kharis desert sky
						SkyComp->SetIntensity(Shot.bInterior ? 0.95f : 1.45f);
						SkyComp->SetLightColor(FLinearColor(1.0f, 0.90f, 0.76f));
					}
					SkyComp->MarkRenderStateDirty();
				}
			}
		}

		static void RestoreExposureAndSky(UWorld* InWorld, ASkyLight* InSkyLight)
		{
			if (InWorld && GState.bSavedExposure)
			{
				for (TActorIterator<APostProcessVolume> VolIt(InWorld); VolIt; ++VolIt)
				{
					APostProcessVolume* Vol = *VolIt;
					if (Vol && Vol->bUnbound)
					{
						Vol->Settings.bOverride_AutoExposureMinBrightness = GState.bSavedOverrideMinEV;
						Vol->Settings.AutoExposureMinBrightness = GState.SavedMinEV;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = GState.bSavedOverrideMaxEV;
						Vol->Settings.AutoExposureMaxBrightness = GState.SavedMaxEV;
						break;
					}
				}
				GState.bSavedExposure = false;
			}
			if (InSkyLight && GState.bSavedSkyIntensity)
			{
				if (USkyLightComponent* SkyComp = InSkyLight->GetLightComponent())
				{
					SkyComp->SetIntensity(GState.SavedSkyIntensity);
					SkyComp->SetLightColor(GState.SavedSkyColor);
					SkyComp->MarkRenderStateDirty();
				}
				GState.bSavedSkyIntensity = false;
			}
		}

		static void UpdateDirectionalSun(
			FSpaceKitShowcaseContext& Ctx,
			const FVector& OriginCm,
			const FVector& BasisFwd,
			const FVector& BasisUp,
			const FParityShotSpec& Shot)
		{
			const auto ToPlanetDir = [](const FVector& Vec) -> planet::Vec3d
			{
				return planet::normalized(planet::Vec3d(Vec.X, -Vec.Y, Vec.Z));
			};
			const FVector SafeUp = BasisUp.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			const planet::Vec3d UpPlanet = ToPlanetDir(SafeUp);
			const planet::Vec3d FwdPlanet = ToPlanetDir(BasisFwd);
			planet::Vec3d FlatFwd = FwdPlanet - UpPlanet * planet::dot(FwdPlanet, UpPlanet);
			if (planet::length(FlatFwd) < 1.0e-4)
			{
				const planet::Vec3d Pole = FMath::Abs(UpPlanet.z) < 0.999
					? planet::Vec3d(0.0, 0.0, 1.0)
					: planet::Vec3d(1.0, 0.0, 0.0);
				FlatFwd = planet::normalized(planet::cross(UpPlanet, planet::normalized(planet::cross(Pole, UpPlanet))));
			}
			else
			{
				FlatFwd = planet::normalized(FlatFwd);
			}
			const planet::Vec3d RightPlanet = planet::normalized(planet::cross(FlatFwd, UpPlanet));

			const double AzRad = FMath::DegreesToRadians(Shot.SunAzimuthDeg);
			const double ElRad = FMath::DegreesToRadians(Shot.SunElevDeg);
			const planet::Vec3d SunHoriz = planet::normalized(FlatFwd * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
			const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));

			Ctx.SunPlanetM = PlanetUnreal::ToPlanetPosition(OriginCm) + ToSun * ASpaceSky::SunDistanceM;

			const FVector SunDirWorld = PlanetUnreal::Direction(ToSun).GetSafeNormal();
			GState.LastSunElevDeg = FMath::RadiansToDegrees(
				FMath::Asin(FMath::Clamp(FVector::DotProduct(SunDirWorld, SafeUp), -1.0, 1.0)));

			if (Ctx.World)
			{
				const FRotator LightRot = (-SunDirWorld).Rotation();
				const bool bDusk = (Shot.Mood == EParityMood::MeridianDusk);
				const FLinearColor SunColor = bDusk
					? FLinearColor(1.0f, 0.62f, 0.36f)
					: FLinearColor(1.0f, 0.84f, 0.60f);

				for (TActorIterator<ADirectionalLight> SunIt(Ctx.World); SunIt; ++SunIt)
				{
					ADirectionalLight* SunActor = *SunIt;
					if (!SunActor)
					{
						continue;
					}
					UDirectionalLightComponent* LightComp = Cast<UDirectionalLightComponent>(SunActor->GetLightComponent());
					if (!LightComp)
					{
						continue;
					}
					if (!LightComp->CastShadows && !LightComp->IsUsedAsAtmosphereSunLight())
					{
						continue;
					}
					SunActor->SetActorRotation(LightRot);
					LightComp->SetAtmosphereSunLight(true);
					LightComp->bPerPixelAtmosphereTransmittance = true;
					LightComp->SetIntensity(Shot.SunLux);
					LightComp->SetLightColor(SunColor);
					LightComp->MarkRenderStateDirty();
					GState.LastSunLux = static_cast<double>(LightComp->Intensity);
					break;
				}
			}
		}

		static void SetActiveSiteVisible(UWorld* World, ASpaceSite* ActiveSite)
		{
			if (World)
			{
				for (TActorIterator<ASpaceSite> SiteIt(World); SiteIt; ++SiteIt)
				{
					ASpaceSite* Candidate = *SiteIt;
					if (IsValid(Candidate))
					{
						Candidate->SetShown(Candidate == ActiveSite);
					}
				}
			}
			else
			{
				for (ASpaceSite* Candidate : {GState.MeridianSite.Get(), GState.MosKarranSite.Get(), GState.KharisLoc03Site.Get()})
				{
					if (IsValid(Candidate))
					{
						Candidate->SetShown(Candidate == ActiveSite);
					}
				}
			}
		}

		static ASpaceSite* EnsureMeridianBuilt(FSpaceKitShowcaseContext& Ctx)
		{
			if (ASpaceSite* Existing = GState.MeridianSite.Get(); IsValid(Existing))
			{
				return Existing;
			}
			if (!Ctx.World || !Ctx.Planet)
			{
				return nullptr;
			}

			const FVector SafeUp = Ctx.AnchorUp.IsNearlyZero() ? FVector::UpVector : Ctx.AnchorUp.GetSafeNormal();
			const FVector SafeNorth = Ctx.AnchorNorth.IsNearlyZero() ? FVector::ForwardVector : Ctx.AnchorNorth.GetSafeNormal();
			const FRotator SiteRot = FRotationMatrix::MakeFromZX(SafeUp, SafeNorth).Rotator();
			const FVector InitialPosCm = Ctx.AnchorGroundCm + SafeUp * 1200.0;

			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* Site = Ctx.World->SpawnActor<ASpaceSite>(InitialPosCm, SiteRot, SpawnParams);
			const FString AssetId = ASpaceSite::Exists(TEXT("meridian_v2")) ? TEXT("meridian_v2") : TEXT("meridian");
			if (!Site || !Site->Build(AssetId, FSpaceSystem::Meridian, TEXT("PORT MERIDIAN")))
			{
				if (Site)
				{
					Site->Destroy();
				}
				return nullptr;
			}

			// Zero NPCs for pure architectural / weathering parity!
			Site->SetSpawnStreamedInteriorNpcs(false);
			if (!Site->HasCityInteriorManifest())
			{
				Site->LoadCityInteriorManifest(TEXT("meridian_v11"), /*bUseModularV2Frame=*/true);
			}
			Site->ConfigureCityInteriorStreaming(48.0, 72.0, 8);
			Site->SetSiteTimeOfDayHours(19.5);
			GState.MeridianSite = Site;
			Ctx.ArdenStreamedActors.Add(Site);
			return Site;
		}

		static ASpaceSite* EnsureMosKarranBuilt(FSpaceKitShowcaseContext& Ctx, APlanetActor* DesertWorld)
		{
			if (ASpaceSite* Existing = GState.MosKarranSite.Get(); IsValid(Existing))
			{
				return Existing;
			}
			if (!Ctx.World || !DesertWorld)
			{
				return nullptr;
			}

			planet::Vec3d SiteDir{1.0, 0.0, 0.0};
			planet::Vec3d SiteNorth{0.0, 0.0, 1.0};
			if (!FindGentleGround(DesertWorld->Terrain(), 0x202u, false, SiteDir, 0.0, SiteDir, SiteNorth))
			{
				SiteDir = planet::normalized(planet::Vec3d(0.65, 0.45, 0.61));
				const planet::Vec3d Pole(0.0, 0.0, 1.0);
				SiteNorth = planet::normalized(planet::cross(SiteDir, planet::normalized(planet::cross(Pole, SiteDir))));
			}
			GState.MosKarranDir = SiteDir;
			GState.bHasMosKarranDir = true;

			const double FlatH = DesertWorld->AddSite(SiteDir, 485.0, 980.0);
			const FVector SitePosCm = DesertWorld->FromPlanetM(
				SiteDir * (DesertWorld->Terrain().radiusM() + FlatH));
			const FRotator SiteRot = FRotationMatrix::MakeFromZX(
				PlanetUnreal::Direction(SiteDir),
				PlanetUnreal::Direction(SiteNorth)).Rotator();

			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* Site = Ctx.World->SpawnActor<ASpaceSite>(SitePosCm, SiteRot, SpawnParams);
			const FString AssetId = ASpaceSite::Exists(TEXT("mos_karran_v2")) ? TEXT("mos_karran_v2") : TEXT("mos_karran");
			if (!Site || !Site->Build(AssetId, FSpaceSystem::Kharis, TEXT("MOS KARRAN")))
			{
				if (Site)
				{
					Site->Destroy();
				}
				return nullptr;
			}

			// Zero NPCs for pure architectural / weathering parity!
			Site->RegisterPlanetClearings(DesertWorld);
			Site->SetSpawnStreamedInteriorNpcs(false);
			if (!Site->HasCityInteriorManifest())
			{
				Site->LoadCityInteriorManifest(TEXT("mos_karran_v4"), /*bUseModularV2Frame=*/true);
			}
			Site->ConfigureCityInteriorStreaming(48.0, 72.0, 8);
			Site->SetSiteTimeOfDayHours(16.8);
			GState.MosKarranSite = Site;
			Ctx.ArdenStreamedActors.Add(Site);
			return Site;
		}

		static ASpaceSite* EnsureKharisLoc03Built(FSpaceKitShowcaseContext& Ctx, APlanetActor* DesertWorld)
		{
			if (ASpaceSite* Existing = GState.KharisLoc03Site.Get(); IsValid(Existing))
			{
				return Existing;
			}
			if (!Ctx.World || !DesertWorld)
			{
				return nullptr;
			}

			planet::Vec3d SiteDir{0.0, 1.0, 0.0};
			planet::Vec3d SiteNorth{0.0, 0.0, 1.0};
			if (!FindGentleGround(
				DesertWorld->Terrain(), 0x404u,
				GState.bHasMosKarranDir, GState.MosKarranDir, 5000.0,
				SiteDir, SiteNorth))
			{
				SiteDir = planet::normalized(planet::Vec3d(-0.55, 0.65, 0.52));
				const planet::Vec3d Pole(0.0, 0.0, 1.0);
				SiteNorth = planet::normalized(planet::cross(SiteDir, planet::normalized(planet::cross(Pole, SiteDir))));
			}

			// Flatten a 90 m circular golden sand basin so Jakku tarp pavilions & ground clutter sit flush at z = 0 m!
			const double FlatH = DesertWorld->AddSite(SiteDir, 90.0, 220.0);
			const FVector SitePosCm = DesertWorld->FromPlanetM(
				SiteDir * (DesertWorld->Terrain().radiusM() + FlatH));
			const FRotator SiteRot = FRotationMatrix::MakeFromZX(
				PlanetUnreal::Direction(SiteDir),
				PlanetUnreal::Direction(SiteNorth)).Rotator();

			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* Site = Ctx.World->SpawnActor<ASpaceSite>(SitePosCm, SiteRot, SpawnParams);
			if (!Site || !Site->Build(TEXT("kharis_loc_03"), FSpaceSystem::Kharis, TEXT("KHARIS DUNE-WELL")))
			{
				if (Site)
				{
					Site->Destroy();
				}
				return nullptr;
			}

			// BindToPlanet clears desert boulders/rocks inside the camp & adds foundation skirts if needed; ZERO Populate()!
			Site->BindToPlanet(DesertWorld);
			Site->SetSpawnStreamedInteriorNpcs(false);
			Site->SetSiteTimeOfDayHours(16.8);
			GState.KharisLoc03Site = Site;
			Ctx.ArdenStreamedActors.Add(Site);
			return Site;
		}

		static void SpawnMeridianAsphaltSkirt(UWorld* World, ASpaceSite* Site, const FVector& AnchorSiteM, const double GroundZM)
		{
			if (!World || !Site)
			{
				return;
			}
			UStaticMesh* CubeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
			if (!CubeMesh)
			{
				return;
			}
			UMaterialInterface* SkirtMat = LoadObject<UMaterialInterface>(
				nullptr, TEXT("/Game/Materials/PBR/Instances/MI_PBR_AsphaltPad.MI_PBR_AsphaltPad"));
			// Place thin dark asphalt backing 1.15 m below street tiles (Cube is 100cm tall -> top sits at GroundZM - 0.15m)
			const FVector SkirtCenterSiteM(AnchorSiteM.X, AnchorSiteM.Y, GroundZM - 1.15);
			FActorSpawnParameters SkirtSpawn;
			SkirtSpawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* SkirtActor = World->SpawnActor<AStaticMeshActor>(
				SiteMToWorldCm(Site, SkirtCenterSiteM), Site->GetActorRotation(), SkirtSpawn);
			if (SkirtActor && SkirtActor->GetStaticMeshComponent())
			{
				SkirtActor->SetMobility(EComponentMobility::Movable);
				UStaticMeshComponent* SkirtComp = SkirtActor->GetStaticMeshComponent();
				SkirtComp->SetStaticMesh(CubeMesh);
				if (SkirtMat)
				{
					SkirtComp->SetMaterial(0, SkirtMat);
				}
				SkirtActor->SetActorScale3D(FVector(260.0, 260.0, 2.0));
				SkirtComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				SkirtComp->SetCastShadow(false);
				GState.GroundSkirtActor = SkirtActor;
			}
		}

		static bool TestInteriorCameraClear(
			UWorld* World,
			const FVector& EyeCm,
			const FVector& TargetCm,
			const FVector& UpWorld,
			double& OutMinWallClearCm,
			FString* OutBlockInfo = nullptr)
		{
			OutMinWallClearCm = 400.0;
			if (!World)
			{
				return true;
			}
			const FVector Delta = TargetCm - EyeCm;
			const double Dist = Delta.Size();
			if (Dist < 80.0)
			{
				if (OutBlockInfo)
				{
					*OutBlockInfo = FString::Printf(TEXT("target too close (%.1fcm)"), Dist);
				}
				return false;
			}
			const FVector LookDir = Delta / Dist;
			const FVector RightDir = FVector::CrossProduct(UpWorld, LookDir).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);

			FCollisionQueryParams Params(SCENE_QUERY_STAT(WeatheringParityLos), true);
			const FVector Probes[4] = { LookDir, -LookDir, RightDir, -RightDir };
			FString ClosestWallInfo;
			for (int32 PIdx = 0; PIdx < 4; ++PIdx)
			{
				FHitResult WallHit;
				if (World->LineTraceSingleByChannel(WallHit, EyeCm, EyeCm + Probes[PIdx] * 120.0, ECC_Visibility, Params))
				{
					const double HitDist = static_cast<double>(WallHit.Distance);
					if (HitDist < OutMinWallClearCm)
					{
						OutMinWallClearCm = HitDist;
						ClosestWallInfo = FString::Printf(
							TEXT("wall_probe[%d] dist=%.1fcm actor=%s comp=%s"),
							PIdx,
							HitDist,
							WallHit.GetActor() ? *WallHit.GetActor()->GetName() : TEXT("none"),
							WallHit.GetComponent() ? *WallHit.GetComponent()->GetName() : TEXT("none"));
					}
				}
			}

			// Verify only immediate near-lens clearance (first 75 cm along LookDir) so furnished interior props
			// (tables, crates, hanging lanterns) at 2-5 m downrange NEVER falsely eject the exact Cycles camera!
			const double CheckLen = FMath::Clamp(Dist * 0.40, 55.0, 75.0);
			FHitResult LosHit;
			const bool bBlocked = World->LineTraceSingleByChannel(
				LosHit, EyeCm + LookDir * 10.0, EyeCm + LookDir * CheckLen, ECC_Visibility, Params);
			if (bBlocked && OutBlockInfo)
			{
				*OutBlockInfo = FString::Printf(
					TEXT("near_los dist=%.1fcm actor=%s comp=%s"),
					static_cast<double>(LosHit.Distance),
					LosHit.GetActor() ? *LosHit.GetActor()->GetName() : TEXT("none"),
					LosHit.GetComponent() ? *LosHit.GetComponent()->GetName() : TEXT("none"));
			}
			else if (OutMinWallClearCm < 16.0 && OutBlockInfo)
			{
				*OutBlockInfo = ClosestWallInfo;
			}
			return !bBlocked && OutMinWallClearCm >= 16.0;
		}

		static void PositionShowcaseCamera(FSpaceKitShowcaseContext& Ctx, const FParityShotSpec& Shot)
		{
			if (!Ctx.Camera)
			{
				return;
			}
			const FVector SafeUp = GState.CamUp.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			const FVector LookDir = (GState.CamTargetCm - GState.CamEyeCm).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			const FRotator CamRot = FRotationMatrix::MakeFromXZ(LookDir, SafeUp).Rotator();
			Ctx.Camera->SetActorLocationAndRotation(GState.CamEyeCm, CamRot);
			if (UCameraComponent* CamComp = Ctx.Camera->GetCameraComponent())
			{
				CamComp->SetFieldOfView(Shot.FovDeg);
			}
			if (Ctx.World)
			{
				if (APlayerController* PC = Ctx.World->GetFirstPlayerController())
				{
					PC->SetViewTarget(Ctx.Camera);
				}
			}
			Ctx.ViewPlanetM = PlanetUnreal::ToPlanetPosition(GState.CamEyeCm);
			if (APlanetActor* CurPlanet = GState.ActivePlanet.Get())
			{
				CurPlanet->UpdateFor(CurPlanet->ToPlanetM(GState.CamEyeCm));
			}
			else if (Ctx.Planet)
			{
				Ctx.Planet->UpdateFor(Ctx.Planet->ToPlanetM(GState.CamEyeCm));
			}
			Ctx.bShowcaseCameraActive = true;
		}

		static void StageCurrentShot(FSpaceKitShowcaseContext& Ctx, const FParityShotSpec& Shot)
		{
			DestroyShotTransients();
			GState.bRecapturedSky = false;
			GState.bLoggedTimeout = false;
			GState.QuietClock = 0.0;
			GState.FrameSum = 0.0;
			GState.FrameCount = 0;
			GState.bCurStreamedActive = false;
			GState.bCurUsedExactCyclesCam = true;
			GState.bCurLosClear = true;
			GState.CurStreamedComponents = 0;

			APlanetActor* DesertWorld = GState.KharisPlanet.IsValid() ? GState.KharisPlanet.Get() : Ctx.Planet;
			ASpaceSite* ActiveSite = nullptr;

			if (Shot.SiteKind == EParitySiteKind::Meridian)
			{
				GState.ActivePlanet = Ctx.Planet;
				ActiveSite = EnsureMeridianBuilt(Ctx);
			}
			else if (Shot.SiteKind == EParitySiteKind::MosKarran)
			{
				GState.ActivePlanet = DesertWorld;
				ActiveSite = EnsureMosKarranBuilt(Ctx, DesertWorld);
			}
			else
			{
				GState.ActivePlanet = DesertWorld;
				ActiveSite = EnsureKharisLoc03Built(Ctx, DesertWorld);
			}

			SetActiveSiteVisible(Ctx.World, ActiveSite);
			ApplyExposureAndSky(Ctx.World, Ctx.SkyLight, Shot);

			if (!ActiveSite)
			{
				UE_LOG(LogSpaceWeatheringParityShowcase, Error,
					TEXT("[weathering_parity] shot %s: failed to build host site: FAILED"), *Shot.FileName);
				++Ctx.TestFailures;
				return;
			}

			// Enforce ZERO NPCs on every shot
			ActiveSite->SetSpawnStreamedInteriorNpcs(false);

			const FVector SiteUp = ActiveSite->GetActorUpVector().GetSafeNormal();
			const FVector SiteFwd = ActiveSite->GetActorForwardVector().GetSafeNormal();

			if (!Shot.bInterior)
			{
				// Street Vibe Shot (exact 1:1 site-local coordinates from render_street_vibe_and_jakku_showcase.py)
				if (Shot.SiteKind == EParitySiteKind::Meridian)
				{
					// Position MeridianSite so the shot's local anchor sits cleanly 45 m above flat Arden ground
					// (well above FALLOW outpost max Z=28.6m and prevents terrain curvature/hills from poking through streets!)
					ActiveSite->ClearStreamedCityInteriors();
					const FVector AnchorUp = Ctx.AnchorUp.IsNearlyZero() ? FVector::UpVector : Ctx.AnchorUp.GetSafeNormal();
					const FVector AnchorNorth = Ctx.AnchorNorth.IsNearlyZero() ? FVector::ForwardVector : Ctx.AnchorNorth.GetSafeNormal();
					const FQuat SiteQuat = FRotationMatrix::MakeFromZX(AnchorUp, AnchorNorth).ToQuat();
					const FVector AnchorSiteM(Shot.StreetEyeSiteM.X, Shot.StreetEyeSiteM.Y, Shot.GroundZM);
					const FVector FocusLocalCm = ASpaceSite::SiteLocalCm(AnchorSiteM, /*bModularV2=*/true);
					const FVector AnchorTargetWorldCm = Ctx.AnchorGroundCm + AnchorUp * 4500.0;
					const FVector SiteOriginCm = AnchorTargetWorldCm - SiteQuat.RotateVector(FocusLocalCm);
					ActiveSite->SetActorLocationAndRotation(SiteOriginCm, SiteQuat.Rotator());

					SpawnMeridianAsphaltSkirt(Ctx.World, ActiveSite, AnchorSiteM, Shot.GroundZM);
				}

				GState.CamEyeCm = SiteMToWorldCm(ActiveSite, Shot.StreetEyeSiteM);
				GState.CamTargetCm = SiteMToWorldCm(ActiveSite, Shot.StreetTargetSiteM);
				GState.CamUp = ActiveSite->GetActorUpVector().GetSafeNormal();
				GState.SunBasisFwd = ActiveSite->GetActorForwardVector().GetSafeNormal();
				GState.SunBasisUp = GState.CamUp;

				// Soft practical dusk street-lamp / neon bounce along tight Meridian canyon alleys
				// (compensates for real-time emissive-mesh GI being dimmer than Cycles path-traced signs/sconces).
				if (Shot.SiteKind == EParitySiteKind::Meridian)
				{
					const FVector AlleyNearCm = FMath::Lerp(GState.CamEyeCm, GState.CamTargetCm, 0.25) + GState.CamUp * 320.0;
					const FVector AlleyMidCm = FMath::Lerp(GState.CamEyeCm, GState.CamTargetCm, 0.65) + GState.CamUp * 400.0;
					AddShotFillLight(ActiveSite, AlleyNearCm, FLinearColor(1.0f, 0.80f, 0.56f), 340000.0f, 3200.0f);
					AddShotFillLight(ActiveSite, AlleyMidCm, FLinearColor(0.86f, 0.82f, 0.98f), 240000.0f, 3600.0f);
				}
			}
			else
			{
				// Procedural Interior Shot (#21, #17, #14, #15) — exact building_id + room_id + Cycles camera
				if (!ActiveSite->HasCityInteriorManifest() && !Shot.ManifestSlug.IsEmpty())
				{
					ActiveSite->LoadCityInteriorManifest(Shot.ManifestSlug, /*bUseModularV2Frame=*/true);
				}

				const FSpaceCityInteriorManifest& Manifest = ActiveSite->CityInteriors();
				int32 TargetBldgIdx = INDEX_NONE;
				for (int32 BIdx = 0; BIdx < Manifest.Buildings.Num(); ++BIdx)
				{
					if (Manifest.Buildings[BIdx].BuildingId.Equals(Shot.BuildingId, ESearchCase::IgnoreCase))
					{
						TargetBldgIdx = BIdx;
						break;
					}
				}
				if (TargetBldgIdx == INDEX_NONE)
				{
					// Fallback match by archetype if building_id ever shifted
					for (int32 BIdx = 0; BIdx < Manifest.Buildings.Num(); ++BIdx)
					{
						if (Manifest.Buildings[BIdx].bFullShell
							&& Manifest.Buildings[BIdx].Archetype.Equals(Shot.Archetype, ESearchCase::IgnoreCase))
						{
							TargetBldgIdx = BIdx;
							break;
						}
					}
				}

				if (TargetBldgIdx == INDEX_NONE)
				{
					UE_LOG(LogSpaceWeatheringParityShowcase, Error,
						TEXT("[weathering_parity] shot %s: building '%s' (%s) not found in manifest '%s': FAILED"),
						*Shot.FileName, *Shot.BuildingId, *Shot.Archetype, *Shot.ManifestSlug);
					++Ctx.TestFailures;
					GState.CamEyeCm = ActiveSite->GetActorLocation() + SiteUp * 170.0;
					GState.CamTargetCm = GState.CamEyeCm + SiteFwd * 500.0;
					GState.CamUp = SiteUp;
					GState.SunBasisFwd = SiteFwd;
					GState.SunBasisUp = SiteUp;
				}
				else
				{
					const FSpaceCityBuildingInterior& Bldg = Manifest.Buildings[TargetBldgIdx];

					// For Meridian interiors (including subterranean cellar #15 at Z=-1.89m), seat MeridianSite cleanly
					// 48 m above Arden terrain so subterranean cellar rooms NEVER clip into planet terrain or FALLOW!
					if (Shot.SiteKind == EParitySiteKind::Meridian)
					{
						ActiveSite->ClearStreamedCityInteriors();
						const FVector AnchorUp = Ctx.AnchorUp.IsNearlyZero() ? FVector::UpVector : Ctx.AnchorUp.GetSafeNormal();
						const FVector AnchorNorth = Ctx.AnchorNorth.IsNearlyZero() ? FVector::ForwardVector : Ctx.AnchorNorth.GetSafeNormal();
						const FQuat SiteQuat = FRotationMatrix::MakeFromZX(AnchorUp, AnchorNorth).ToQuat();
						const FVector FocusLocalCm = ASpaceSite::SiteLocalCm(Bldg.WorldCenterM, /*bModularV2=*/true);
						const FVector AnchorTargetWorldCm = Ctx.AnchorGroundCm + AnchorUp * 4800.0;
						const FVector SiteOriginCm = AnchorTargetWorldCm - SiteQuat.RotateVector(FocusLocalCm);
						ActiveSite->SetActorLocationAndRotation(SiteOriginCm, SiteQuat.Rotator());
					}
					else if (DesertWorld)
					{
						// Clear Kharis rocks/boulders inside the target interior building
						const FVector BldgCenterWorldCm = SiteMToWorldCm(ActiveSite, Bldg.WorldCenterM);
						DesertWorld->AddClearing(
							FTransform(ActiveSite->GetActorQuat(), BldgCenterWorldCm),
							FBox(FVector(-1800.0, -1800.0, -900.0), FVector(1800.0, 1800.0, 1800.0)),
							/*bTreesAndRocksOnly=*/true);
					}

					const FVector UpNow = ActiveSite->GetActorUpVector().GetSafeNormal();

					// Explicitly stream the target building interior around its exact room coordinates (zero NPCs!)
					const FVector ExactEyeSiteM = Bldg.BuildingLocalToSiteM(Shot.CyclesLocalEyeM);
					const FVector ExactTargetSiteM = Bldg.BuildingLocalToSiteM(Shot.CyclesLocalTargetM);
					const FVector ExactEyeWorldCm = SiteMToWorldCm(ActiveSite, ExactEyeSiteM);
					const FVector ExactTargetWorldCm = SiteMToWorldCm(ActiveSite, ExactTargetSiteM);

					ActiveSite->SetSpawnStreamedInteriorNpcs(false);
					ActiveSite->UpdateCityInteriorStreaming(ExactEyeWorldCm);
					if (!ActiveSite->CityInteriorStreamerState().IsActive(TargetBldgIdx))
					{
						// Re-query centered directly on Bldg.WorldCenterM to guarantee this exact building is #1 loaded,
						// then re-assert ExactEyeWorldCm so interior-occupied exterior occlusion runs on the exact room!
						ActiveSite->UpdateCityInteriorStreaming(SiteMToWorldCm(ActiveSite, Bldg.WorldCenterM));
						ActiveSite->UpdateCityInteriorStreaming(ExactEyeWorldCm);
					}

					GState.bCurStreamedActive = ActiveSite->CityInteriorStreamerState().IsActive(TargetBldgIdx);
					GState.CurStreamedComponents = ActiveSite->ActiveStreamedComponentCount();

					// Verify unobstructed near-lens LOS from the exact Cycles camera first; only fall back if truly blocked
					double ExactWallClearCm = 0.0;
					FString ExactBlockInfo;
					const bool bExactClear = TestInteriorCameraClear(
						Ctx.World, ExactEyeWorldCm, ExactTargetWorldCm, UpNow, ExactWallClearCm, &ExactBlockInfo);
					if (!bExactClear)
					{
						UE_LOG(LogSpaceWeatheringParityShowcase, Warning,
							TEXT("[weathering_parity] shot %s exact Cycles camera blocked (%s); testing fallbacks"),
							*Shot.FileName, *ExactBlockInfo);
					}

					FVector ChosenEyeWorldCm = ExactEyeWorldCm;
					FVector ChosenTargetWorldCm = ExactTargetWorldCm;
					bool bChosenClear = bExactClear;
					bool bUsedExact = true;

					if (!bExactClear)
					{
						const FVector ManEyeWorldCm = SiteMToWorldCm(ActiveSite, Bldg.BuildingLocalToSiteM(Shot.ManifestLocalEyeM));
						const FVector ManTargetWorldCm = SiteMToWorldCm(ActiveSite, Bldg.BuildingLocalToSiteM(Shot.ManifestLocalTargetM));
						double ManWallClearCm = 0.0;
						if (TestInteriorCameraClear(Ctx.World, ManEyeWorldCm, ManTargetWorldCm, UpNow, ManWallClearCm))
						{
							ChosenEyeWorldCm = ManEyeWorldCm;
							ChosenTargetWorldCm = ManTargetWorldCm;
							bChosenClear = true;
							bUsedExact = false;
						}
						else
						{
							// Check inset room-corner fallbacks inside the exact room_id
							const FSpaceCityInteriorRoom* TargetRoom = nullptr;
							for (const FSpaceCityInteriorRoom& Rm : Bldg.Rooms)
							{
								if (Rm.RoomId.Equals(Shot.RoomId, ESearchCase::IgnoreCase))
								{
									TargetRoom = &Rm;
									break;
								}
							}
							if (TargetRoom && TargetRoom->LocalBoundsM.IsValid)
							{
								const FBox& B = TargetRoom->LocalBoundsM;
								const double RmW = FMath::Max(B.Max.X - B.Min.X, 2.0);
								const double RmD = FMath::Max(B.Max.Y - B.Min.Y, 2.0);
								const double RmH = FMath::Max(B.Max.Z - B.Min.Z, 2.8);
								const double Mx = FMath::Clamp(RmW * 0.22, 0.70, 1.25);
								const double My = FMath::Clamp(RmD * 0.22, 0.70, 1.25);
								const double Ez = B.Min.Z + FMath::Clamp(1.68, 1.35, RmH - 0.85);
								const double Tz = B.Min.Z + FMath::Clamp(1.25, 0.95, RmH * 0.45);
								const double MidX = 0.5 * (B.Min.X + B.Max.X);
								const double MidY = 0.5 * (B.Min.Y + B.Max.Y);
								const FVector Corners[4] = {
									FVector(B.Min.X + Mx, B.Min.Y + My, Ez),
									FVector(B.Max.X - Mx, B.Min.Y + My, Ez),
									FVector(B.Min.X + Mx, B.Max.Y - My, Ez),
									FVector(B.Max.X - Mx, B.Max.Y - My, Ez),
								};
								const FVector RoomTgtWorldCm = SiteMToWorldCm(
									ActiveSite, Bldg.BuildingLocalToSiteM(FVector(MidX, MidY, Tz)));
								for (int32 CIdx = 0; CIdx < 4; ++CIdx)
								{
									const FVector CandEyeWorldCm = SiteMToWorldCm(
										ActiveSite, Bldg.BuildingLocalToSiteM(Corners[CIdx]));
									double CandClearCm = 0.0;
									if (TestInteriorCameraClear(Ctx.World, CandEyeWorldCm, RoomTgtWorldCm, UpNow, CandClearCm))
									{
										ChosenEyeWorldCm = CandEyeWorldCm;
										ChosenTargetWorldCm = RoomTgtWorldCm;
										bChosenClear = true;
										bUsedExact = false;
										break;
									}
								}
							}
						}
					}

					GState.CamEyeCm = ChosenEyeWorldCm;
					GState.CamTargetCm = ChosenTargetWorldCm;
					GState.CamUp = UpNow;
					GState.SunBasisFwd = ActiveSite->GetActorForwardVector().GetSafeNormal();
					GState.SunBasisUp = UpNow;
					GState.bCurUsedExactCyclesCam = bUsedExact;
					GState.bCurLosClear = bChosenClear;

					// Real architectural room lighting now comes directly from SpaceSite's fixture-height VSM-shadowed
					// luminaires + real directional sunlight pouring through the recessed clerestory/mullioned windows!
					// (No artificial shadowless ceiling-glare fill light that washes out contrast or hotspots ceilings.)
				}
			}

			PositionShowcaseCamera(Ctx, Shot);
			UpdateDirectionalSun(Ctx, GState.CamEyeCm, GState.SunBasisFwd, GState.SunBasisUp, Shot);
		}

		static void WriteParityReport(const FSpaceKitShowcaseContext& Ctx)
		{
			TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
			Root->SetStringField(TEXT("showcase"), TEXT("weathering_parity"));
			Root->SetNumberField(TEXT("expected_shots"), ParityShotTotal);
			Root->SetNumberField(TEXT("shots_captured"), GState.ShotsCaptured);
			Root->SetNumberField(TEXT("failures"), Ctx.TestFailures);
			Root->SetBoolField(TEXT("zero_npcs_enforced"), true);

			TArray<TSharedPtr<FJsonValue>> ShotsArr;
			for (const FParityShotMetric& M : GState.Metrics)
			{
				TSharedRef<FJsonObject> Entry = MakeShared<FJsonObject>();
				Entry->SetStringField(TEXT("shot_id"), M.ShotId);
				Entry->SetStringField(TEXT("file"), M.FileName);
				Entry->SetStringField(TEXT("label"), M.Label);
				Entry->SetStringField(TEXT("mood"), M.MoodName);
				Entry->SetBoolField(TEXT("is_interior"), M.bInterior);
				Entry->SetBoolField(TEXT("ok"), M.bOk);
				Entry->SetBoolField(TEXT("streamed_active"), M.bStreamedActive);
				Entry->SetBoolField(TEXT("used_exact_cycles_cam"), M.bUsedExactCyclesCam);
				Entry->SetBoolField(TEXT("los_clear"), M.bLosClear);
				Entry->SetNumberField(TEXT("streamed_components"), M.StreamedComponents);
				Entry->SetNumberField(TEXT("npc_count"), M.NpcCount);
				Entry->SetNumberField(TEXT("sun_elev_above_site_deg"), M.SunElevAboveSiteDeg);
				Entry->SetNumberField(TEXT("sun_intensity_lux"), M.SunIntensityLux);
				Entry->SetNumberField(TEXT("target_ev100"), M.TargetEV100);
				Entry->SetNumberField(TEXT("fov_deg"), M.FovDeg);
				Entry->SetNumberField(TEXT("fps"), M.Fps);
				Entry->SetNumberField(TEXT("avg_ms"), M.AvgMs);

				TArray<TSharedPtr<FJsonValue>> EyeArr = {
					MakeShared<FJsonValueNumber>(M.CamEyeCm.X),
					MakeShared<FJsonValueNumber>(M.CamEyeCm.Y),
					MakeShared<FJsonValueNumber>(M.CamEyeCm.Z),
				};
				TArray<TSharedPtr<FJsonValue>> TgtArr = {
					MakeShared<FJsonValueNumber>(M.CamTargetCm.X),
					MakeShared<FJsonValueNumber>(M.CamTargetCm.Y),
					MakeShared<FJsonValueNumber>(M.CamTargetCm.Z),
				};
				Entry->SetArrayField(TEXT("cam_eye_cm"), EyeArr);
				Entry->SetArrayField(TEXT("cam_target_cm"), TgtArr);
				ShotsArr.Add(MakeShared<FJsonValueObject>(Entry));
			}
			Root->SetArrayField(TEXT("shots"), ShotsArr);

			FString JsonOut;
			const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&JsonOut);
			FJsonSerializer::Serialize(Root, Writer);

			const FString PrimaryDir = Ctx.ShotDir.IsEmpty() ? ShotDirectory() : Ctx.ShotDir;
			const FString ReportsDir = FPaths::ProjectSavedDir() / TEXT("Reports");
			IFileManager::Get().MakeDirectory(*PrimaryDir, true);
			IFileManager::Get().MakeDirectory(*ReportsDir, true);
			FFileHelper::SaveStringToFile(JsonOut, *(PrimaryDir / TEXT("weathering_parity_report.json")));
			FFileHelper::SaveStringToFile(JsonOut, *(ReportsDir / TEXT("weathering_parity_report.json")));
		}

		static void BuildShotSpecs(TArray<FParityShotSpec>& OutShots)
		{
			OutShots.Reset();
			OutShots.Reserve(ParityShotTotal);

			// 1. m1_neonoir_alley (Port Meridian East Foundry, Dusk 4.5 deg / 12k lux / EV 8.5)
			{
				FParityShotSpec S;
				S.ShotId = TEXT("m1_neonoir_alley");
				S.FileName = GShotFiles[0];
				S.Label = GShotLabels[0];
				S.SiteKind = EParitySiteKind::Meridian;
				S.Mood = EParityMood::MeridianDusk;
				S.bInterior = false;
				S.GroundZM = 3.42;
				S.StreetEyeSiteM = FVector(1900.0, -130.8, 3.42 + 1.68);
				S.StreetTargetSiteM = FVector(1924.0, -140.6, 3.42 + 2.65);
				S.FovDeg = HorizontalFovFromLensMm(28.0);
				S.SunElevDeg = 4.5;
				S.SunAzimuthDeg = 38.0;
				S.SunLux = 12000.0f;
				S.TargetEV100 = 8.5f;
				OutShots.Add(S);
			}

			// 2. m2_dockside_industrial (Port Meridian East Refinery, Dusk 4.5 deg / 12k lux / EV 8.5)
			{
				FParityShotSpec S;
				S.ShotId = TEXT("m2_dockside_industrial");
				S.FileName = GShotFiles[1];
				S.Label = GShotLabels[1];
				S.SiteKind = EParitySiteKind::Meridian;
				S.Mood = EParityMood::MeridianDusk;
				S.bInterior = false;
				S.GroundZM = 3.42;
				S.StreetEyeSiteM = FVector(3608.2, -469.6, 3.42 + 1.68);
				S.StreetTargetSiteM = FVector(3634.0, -481.2, 3.42 + 2.70);
				S.FovDeg = HorizontalFovFromLensMm(26.0);
				S.SunElevDeg = 4.5;
				S.SunAzimuthDeg = 52.0;
				S.SunLux = 12000.0f;
				S.TargetEV100 = 8.5f;
				OutShots.Add(S);
			}

			// 3. k1_mos_karran_bazaar (Mos Karran Grand Bazaar Souk, Kharis Golden Hour 14.5 deg / 75k lux / EV 10.6)
			{
				FParityShotSpec S;
				S.ShotId = TEXT("k1_mos_karran_bazaar");
				S.FileName = GShotFiles[2];
				S.Label = GShotLabels[2];
				S.SiteKind = EParitySiteKind::MosKarran;
				S.Mood = EParityMood::DesertGolden;
				S.bInterior = false;
				S.GroundZM = 8.30;
				S.StreetEyeSiteM = FVector(-234.5, 13.8, 8.30 + 1.68);
				S.StreetTargetSiteM = FVector(-202.0, 6.8, 8.30 + 2.50);
				S.FovDeg = HorizontalFovFromLensMm(28.0);
				S.SunElevDeg = 14.5;
				S.SunAzimuthDeg = 62.0;
				S.SunLux = 75000.0f;
				S.TargetEV100 = 10.6f;
				OutShots.Add(S);
			}

			// 4. k3_kharis_loc03_jakku (Kharis Loc 03 Dune-Well Jakku Tarp-Stead, Golden Hour 14.5 deg / 75k lux / EV 10.6)
			{
				FParityShotSpec S;
				S.ShotId = TEXT("k3_kharis_loc03_jakku");
				S.FileName = GShotFiles[3];
				S.Label = GShotLabels[3];
				S.SiteKind = EParitySiteKind::KharisLoc03;
				S.Mood = EParityMood::DesertGolden;
				S.bInterior = false;
				S.GroundZM = 0.0;
				S.StreetEyeSiteM = FVector(7.5, 21.5, 1.68);
				S.StreetTargetSiteM = FVector(-12.5, 8.5, 2.15);
				S.FovDeg = HorizontalFovFromLensMm(24.0);
				S.SunElevDeg = 14.5;
				S.SunAzimuthDeg = 118.0;
				S.SunLux = 75000.0f;
				S.TargetEV100 = 10.6f;
				OutShots.Add(S);
			}

			// 5. int_21_kharis_adobe_homestead (#21 Mos Karran Poor Adobe Homestead Living Dome — Floor 0 per Building Envelope contract, EV 8.4)
			{
				FParityShotSpec S;
				S.ShotId = TEXT("int_21_kharis_adobe_homestead");
				S.FileName = GShotFiles[4];
				S.Label = GShotLabels[4];
				S.SiteKind = EParitySiteKind::MosKarran;
				S.Mood = EParityMood::DesertGolden;
				S.bInterior = true;
				S.ManifestSlug = TEXT("mos_karran_v4");
				S.BuildingId = TEXT("mk_adobe_0964_u0");
				S.RoomId = TEXT("mk_adobe_0964_u0_f1_front");
				S.Archetype = TEXT("kharis_adobe_homestead");
				S.CyclesLocalEyeM = FVector(-1.45, -2.65, 1.65);
				S.CyclesLocalTargetM = FVector(-5.40, -1.10, 1.18);
				S.ManifestLocalEyeM = FVector(-1.80, -3.10, 1.62);
				S.ManifestLocalTargetM = FVector(-5.50, -0.70, 1.15);
				S.FovDeg = HorizontalFovFromLensMm(19.5);
				S.SunElevDeg = 14.5;
				S.SunAzimuthDeg = 62.0;
				S.SunLux = 75000.0f;
				S.TargetEV100 = 8.4f;
				S.InteriorPrimaryColor = FLinearColor(1.0f, 0.72f, 0.34f);
				S.InteriorPrimaryLumens = 18000.0f;
				S.InteriorAccentColor = FLinearColor(0.96f, 0.64f, 0.26f);
				S.InteriorAccentLumens = 7000.0f;
				OutShots.Add(S);
			}

			// 6. int_17_kharis_bazaar_cantina (#17 Mos Karran Domed Bazaar Cantina Hall, EV 8.4)
			{
				FParityShotSpec S;
				S.ShotId = TEXT("int_17_kharis_bazaar_cantina");
				S.FileName = GShotFiles[5];
				S.Label = GShotLabels[5];
				S.SiteKind = EParitySiteKind::MosKarran;
				S.Mood = EParityMood::DesertGolden;
				S.bInterior = true;
				S.ManifestSlug = TEXT("mos_karran_v4");
				S.BuildingId = TEXT("bldg_00047_u0");
				S.RoomId = TEXT("bldg_00047_u0_f1_lobby");
				S.Archetype = TEXT("kharis_domed_bazaar_cantina");
				S.CyclesLocalEyeM = FVector(-2.00, 1.13, 1.71);
				S.CyclesLocalTargetM = FVector(-5.42, -5.32, 1.28);
				S.ManifestLocalEyeM = FVector(-7.10, -7.20, 1.62);
				S.ManifestLocalTargetM = FVector(-1.042, 1.232, 1.22);
				S.FovDeg = HorizontalFovFromLensMm(22.5);
				S.SunElevDeg = 14.5;
				S.SunAzimuthDeg = 62.0;
				S.SunLux = 75000.0f;
				S.TargetEV100 = 8.4f;
				S.InteriorPrimaryColor = FLinearColor(1.0f, 0.72f, 0.34f);
				S.InteriorPrimaryLumens = 20000.0f;
				S.InteriorAccentColor = FLinearColor(0.96f, 0.64f, 0.26f);
				S.InteriorAccentLumens = 8000.0f;
				OutShots.Add(S);
			}

			// 7. int_14_meridian_dive_noodle_hall (#14 Port Meridian Neo-Noir Dive Noodle Counter, EV 8.3)
			{
				FParityShotSpec S;
				S.ShotId = TEXT("int_14_meridian_dive_noodle_hall");
				S.FileName = GShotFiles[6];
				S.Label = GShotLabels[6];
				S.SiteKind = EParitySiteKind::Meridian;
				S.Mood = EParityMood::MeridianDusk;
				S.bInterior = true;
				S.ManifestSlug = TEXT("meridian_v11");
				S.BuildingId = TEXT("bldg_07993");
				S.RoomId = TEXT("bldg_07993_f1_noodle_hall");
				S.Archetype = TEXT("seedy_dive_cantina_cellar");
				S.CyclesLocalEyeM = FVector(-0.46, -6.75, 1.72);
				S.CyclesLocalTargetM = FVector(-4.42, -1.46, 1.28);
				S.ManifestLocalEyeM = FVector(-6.401, -6.721, 1.62);
				S.ManifestLocalTargetM = FVector(0.728, -0.29, 1.22);
				S.FovDeg = HorizontalFovFromLensMm(22.5);
				S.SunElevDeg = 4.5;
				S.SunAzimuthDeg = 38.0;
				S.SunLux = 12000.0f;
				S.TargetEV100 = 7.8f;
				S.InteriorPrimaryColor = FLinearColor(0.76f, 0.93f, 0.98f);
				S.InteriorPrimaryLumens = 11000.0f;
				S.InteriorAccentColor = FLinearColor(1.0f, 0.66f, 0.28f);
				S.InteriorAccentLumens = 7000.0f;
				OutShots.Add(S);
			}

			// 8. int_15_meridian_chopshop_workshop (#15 Port Meridian Underworld Chop-Shop Workshop, EV 7.8)
			{
				FParityShotSpec S;
				S.ShotId = TEXT("int_15_meridian_chopshop_workshop");
				S.FileName = GShotFiles[7];
				S.Label = GShotLabels[7];
				S.SiteKind = EParitySiteKind::Meridian;
				S.Mood = EParityMood::MeridianDusk;
				S.bInterior = true;
				S.ManifestSlug = TEXT("meridian_v11");
				S.BuildingId = TEXT("bldg_06538");
				S.RoomId = TEXT("bldg_06538_b1_cellar_main");
				S.Archetype = TEXT("chop_shop_salvage_den");
				S.CyclesLocalEyeM = FVector(-10.29, -4.66, -1.89);
				S.CyclesLocalTargetM = FVector(-2.06, 2.87, -2.32);
				S.ManifestLocalEyeM = FVector(-10.63, -4.75, -1.98);
				S.ManifestLocalTargetM = FVector(0.655, 4.758, -2.38);
				S.FovDeg = HorizontalFovFromLensMm(22.5);
				S.SunElevDeg = 4.5;
				S.SunAzimuthDeg = 38.0;
				S.SunLux = 12000.0f;
				S.TargetEV100 = 7.8f;
				S.InteriorPrimaryColor = FLinearColor(0.76f, 0.93f, 0.98f);
				S.InteriorPrimaryLumens = 12000.0f;
				S.InteriorAccentColor = FLinearColor(1.0f, 0.66f, 0.28f);
				S.InteriorAccentLumens = 7000.0f;
				OutShots.Add(S);
			}
		}

		static void InitializeShowcase(FSpaceKitShowcaseContext& Ctx, APlanetActor* KharisPlanet)
		{
			GState = FParityState();
			GState.bInitialized = true;
			GState.LastTickFrame = GFrameCounter;
			GState.KharisPlanet = KharisPlanet;
			Ctx.bShowcaseCameraActive = true;
			Ctx.bArdenPlacesPopulated = true;

			if (Ctx.World)
			{
				if (!GState.KharisPlanet.IsValid())
				{
					for (TActorIterator<APlanetActor> It(Ctx.World); It; ++It)
					{
						APlanetActor* Body = *It;
						if (Body && Body != Ctx.Planet && Body->SystemPlace == FSpaceSystem::Kharis)
						{
							GState.KharisPlanet = Body;
							break;
						}
					}
				}
				if (APlayerController* PC = Ctx.World->GetFirstPlayerController())
				{
					if (PC->GetHUD())
					{
						PC->GetHUD()->bShowHUD = false;
					}
				}
			}
			if (Ctx.Walker)
			{
				Ctx.Walker->Script = ASpaceCharacter::FCommands();
				Ctx.Walker->SetActorHiddenInGame(true);
			}
			if (Ctx.Ship)
			{
				Ctx.Ship->SetActorHiddenInGame(true);
			}
			if (GEngine && Ctx.World)
			{
				GEngine->Exec(Ctx.World, TEXT("r.VT.MaxUploadsPerFrame 64"));
				GEngine->Exec(Ctx.World, TEXT("r.Streaming.Boost 4"));
			}

			BuildShotSpecs(GState.Shots);
			UE_LOG(LogSpaceWeatheringParityShowcase, Display,
				TEXT("[weathering_parity] starting exact 8-shot UE 5.8 vs Cycles parity showcase (zero NPCs, kharis=%d)"),
				GState.KharisPlanet.IsValid() ? 1 : 0);
		}
	} // anonymous namespace

	bool IsRequested()
	{
		return FParse::Param(FCommandLine::Get(), TEXT("PlanetWeatheringParityShowcase"))
			|| FParse::Param(FCommandLine::Get(), TEXT("WeatheringParityShowcase"));
	}

	FString ShotDirectory()
	{
		FString ParsedDir;
		if (FParse::Value(FCommandLine::Get(), TEXT("-PlanetShotDir="), ParsedDir)
			|| FParse::Value(FCommandLine::Get(), TEXT("-ShotDir="), ParsedDir))
		{
			return ParsedDir;
		}
		return FPaths::ProjectSavedDir() / TEXT("Shots");
	}

	int32 ExpectedShotCount()
	{
		return ParityShotTotal;
	}

	const TCHAR* ShotFileName(const int32 Index)
	{
		return (Index >= 0 && Index < ParityShotTotal) ? GShotFiles[Index] : TEXT("");
	}

	const TCHAR* ShotLabel(const int32 Index)
	{
		return (Index >= 0 && Index < ParityShotTotal) ? GShotLabels[Index] : TEXT("");
	}

	void Reset()
	{
		DestroyShotTransients();
		GState = FParityState();
	}

	void Tick(FSpaceKitShowcaseContext& Ctx, APlanetActor* KharisPlanet, const float DeltaSeconds)
	{
		if (!Ctx.World || !Ctx.Planet || GState.bDone)
		{
			return;
		}
		if (GState.LastTickFrame == GFrameCounter)
		{
			return;
		}
		GState.LastTickFrame = GFrameCounter;

		if (!GState.bInitialized)
		{
			InitializeShowcase(Ctx, KharisPlanet);
		}

		if (GState.ShotIdx >= GState.Shots.Num())
		{
			if (!GState.bCleanedUp)
			{
				GState.bCleanedUp = true;
				DestroyShotTransients();
				RestoreExposureAndSky(Ctx.World, Ctx.SkyLight);
				WriteParityReport(Ctx);
				const bool bAllOk = (Ctx.TestFailures == 0 && GState.ShotsCaptured == ParityShotTotal);
				UE_LOG(LogSpaceWeatheringParityShowcase, Display,
					TEXT("[weathering_parity] captured %d/%d exact parity shots (failures=%d) | %s"),
					GState.ShotsCaptured,
					ParityShotTotal,
					Ctx.TestFailures,
					bAllOk ? TEXT("all checks passed") : TEXT("some checks FAILED"));
				UE_LOG(LogSpaceWeatheringParityShowcase, Display, TEXT("[weathering_parity] done"));
				GState.bDone = true;
				FPlatformMisc::RequestExitWithStatus(false, bAllOk ? 0 : 1);
			}
			return;
		}

		const FParityShotSpec& Shot = GState.Shots[GState.ShotIdx];
		GState.SubClock += static_cast<double>(DeltaSeconds);

		if (GState.SubPhase == 0)
		{
			StageCurrentShot(Ctx, Shot);
			GState.SubPhase = 1;
			GState.SubClock = 0.0;
			return;
		}

		if (GState.SubPhase == 1)
		{
			PositionShowcaseCamera(Ctx, Shot);
			ApplyExposureAndSky(Ctx.World, Ctx.SkyLight, Shot);
			UpdateDirectionalSun(Ctx, GState.CamEyeCm, GState.SunBasisFwd, GState.SunBasisUp, Shot);

			if (!GState.bRecapturedSky && GState.SubClock >= 0.6 && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->RecaptureSky();
				GState.bRecapturedSky = true;
			}

			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
			if (GState.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			APlanetActor* CheckPlanet = GState.ActivePlanet.IsValid() ? GState.ActivePlanet.Get() : Ctx.Planet;
			const bool bReady = GState.SubClock >= 2.2
				&& !bCompiling
				&& CheckPlanet->IsSettled()
				&& CheckPlanet->NumChunks() > 20;

			if (bReady)
			{
				GState.QuietClock += static_cast<double>(DeltaSeconds);
				if (GState.QuietClock > 0.6)
				{
					GState.FrameSum += FApp::GetDeltaTime();
					++GState.FrameCount;
				}
			}
			else
			{
				GState.QuietClock = 0.0;
				GState.FrameSum = 0.0;
				GState.FrameCount = 0;
			}

			const bool bTimedOut = GState.SubClock > 110.0;
			if (bTimedOut && !GState.bLoggedTimeout)
			{
				GState.bLoggedTimeout = true;
				UE_LOG(LogSpaceWeatheringParityShowcase, Warning,
					TEXT("[weathering_parity] %s: settle cap reached after %.0f s"),
					*Shot.FileName, GState.SubClock);
			}

			if (GState.QuietClock >= 1.8 || bTimedOut)
			{
				const FString OutDir = Ctx.ShotDir.IsEmpty() ? ShotDirectory() : Ctx.ShotDir;
				GState.PendingPath = OutDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*OutDir, true);
				IFileManager::Get().Delete(*GState.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GState.PendingPath, false, false);
				GState.SubPhase = 2;
				GState.SubClock = 0.0;
			}
		}
		else if (GState.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GState.PendingPath) > 0;
			if (!bWritten && GState.SubClock < 20.0)
			{
				return;
			}

			const double AvgMs = GState.FrameCount > 0 ? (GState.FrameSum / GState.FrameCount) * 1000.0 : 0.0;
			const double Fps = AvgMs > 0.0 ? 1000.0 / AvgMs : 0.0;
			if (bWritten)
			{
				++GState.ShotsCaptured;
			}
			else
			{
				++Ctx.TestFailures;
			}

			ASpaceSite* CheckSite = (Shot.SiteKind == EParitySiteKind::Meridian)
				? GState.MeridianSite.Get()
				: ((Shot.SiteKind == EParitySiteKind::MosKarran) ? GState.MosKarranSite.Get() : GState.KharisLoc03Site.Get());
			const int32 LiveNpcs = CheckSite ? (CheckSite->Folk().Num() + CheckSite->StreamedInteriorNpcCount()) : 0;

			FParityShotMetric Metric;
			Metric.ShotId = Shot.ShotId;
			Metric.FileName = Shot.FileName;
			Metric.Label = Shot.Label;
			Metric.MoodName = (Shot.Mood == EParityMood::MeridianDusk) ? TEXT("meridian_dusk") : TEXT("desert_golden");
			Metric.bInterior = Shot.bInterior;
			Metric.bOk = bWritten;
			Metric.bStreamedActive = GState.bCurStreamedActive;
			Metric.bUsedExactCyclesCam = GState.bCurUsedExactCyclesCam;
			Metric.bLosClear = GState.bCurLosClear;
			Metric.StreamedComponents = GState.CurStreamedComponents;
			Metric.NpcCount = LiveNpcs;
			Metric.SunElevAboveSiteDeg = GState.LastSunElevDeg;
			Metric.SunIntensityLux = GState.LastSunLux;
			Metric.TargetEV100 = Shot.TargetEV100;
			Metric.FovDeg = Shot.FovDeg;
			Metric.CamEyeCm = GState.CamEyeCm;
			Metric.CamTargetCm = GState.CamTargetCm;
			Metric.Fps = Fps;
			Metric.AvgMs = AvgMs;
			GState.Metrics.Add(Metric);

			UE_LOG(LogSpaceWeatheringParityShowcase, Display,
				TEXT("[weathering_parity] shot %s (%s) | %s | mood=%s interior=%d streamed=%d comps=%d exact_cam=%d los=%d npcs=%d sun=%.1fdeg/%.0flux EV=%.1f fov=%.1f | %.1f fps"),
				*Shot.FileName,
				bWritten ? TEXT("ok") : TEXT("FAILED"),
				*Shot.Label,
				*Metric.MoodName,
				Shot.bInterior ? 1 : 0,
				Metric.bStreamedActive ? 1 : 0,
				Metric.StreamedComponents,
				Metric.bUsedExactCyclesCam ? 1 : 0,
				Metric.bLosClear ? 1 : 0,
				Metric.NpcCount,
				Metric.SunElevAboveSiteDeg,
				Metric.SunIntensityLux,
				Metric.TargetEV100,
				Metric.FovDeg,
				Fps);

			++GState.ShotIdx;
			GState.SubPhase = 0;
			GState.SubClock = 0.0;
		}
	}
} // namespace SpaceWeatheringParityShowcase
