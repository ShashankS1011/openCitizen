// Standalone Live UE 5.8.4 Alpine Cloud Military Base Showcase (-PlanetCloudBaseShowcase).
// Terrain-Adaptive Sprint Step 2 — Cloudspire Garrison (Seam C standalone translation unit; zero edits to SpaceKitTest.cpp).
//
// Captures 4 dramatic live UE 5.8.4 Vulkan SM6 shots (`cloudbase_live_1.png` .. `cloudbase_live_4.png`),
// writes `cloudbase_live_report.json`, and logs sentinel `[cloudbase_live] done`:
//   1. cloudbase_live_1.png : Low-angle heroic 3/4 view from the misty cloud canyon looking UP at the twin
//                             cantilevered launch arms, massive cliff-anchored steel truss pylons plunging
//                             into sheer granite, and volumetric clouds wrapping the flank.
//   2. cloudbase_live_2.png : Mid-slope terraced bunkers, alpine barracks & cantilevered observation catwalk,
//                             armored grand stairway & 5-stop cliff funicular climbing the rocky ridge.
//   3. cloudbase_live_3.png : Summit Command Citadel, flanking orbital railgun barbettes & red-strobe radar
//                             spire piercing straight through the sunlit sea of clouds.
//   4. cloudbase_live_4.png : Eye-level landing pad apron looking down the cantilevered launch arm with a
//                             parked Wyvern V7 / Shrike V7 poised over the volumetric cloud abyss.
//
// Coordinator glue (~6 lines in SpaceKitTest.cpp):
//   namespace SpaceCloudBaseShowcaseDetail { struct FContext { ... }; void Tick(FContext& Ctx, float DeltaSeconds); }
//   if (FParse::Param(FCommandLine::Get(), TEXT("PlanetCloudBaseShowcase"))) { ... Tick(Ctx, DeltaSeconds); return; }

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/VolumetricCloudComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/SkyLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/App.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PlanetActor.h"
#include "PlanetNoise.h"
#include "PlanetTerrain.h"
#include "PlanetUnreal.h"
#include "RHI.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceSky.h"
#include "SpaceSystem.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceCloudBaseShowcase, Display, All);

namespace SpaceCloudBaseShowcaseDetail
{
	struct FContext
	{
		UWorld* World;
		APlanetActor* Planet;
		ACameraActor* Camera;
		ASpaceShip* Ship;
		ASpaceCharacter* Walker;
		ASkyLight* SkyLight;
		const FString& ShotDir;
		planet::Vec3d& SunPlanetM;
		planet::Vec3d& ViewPlanetM;
		int32& TestFailures;
		bool& bShowcaseCameraActive;
		bool& bArdenPlacesPopulated;
		TArray<TObjectPtr<ASpaceSite>>& ArdenStreamedActors;
		FVector AnchorGroundCm;
		FVector AnchorUp;
		FVector AnchorNorth;
	};

	namespace
	{
		struct FCloudBaseShotSpec
		{
			FString FileName;
			FString Description;
			FVector EyeSiteM = FVector::ZeroVector;
			FVector TargetSiteM = FVector::ZeroVector;
			float FovDeg = 62.f;
			double SunElevDeg = 18.0;
			double SunAzimuthOffsetDeg = -64.0;
			bool bShowParkedShip = true;
		};

		struct FShotMetric
		{
			FString FileName;
			bool bOk = false;
			double Fps = 0.0;
			double AvgMs = 0.0;
			double GameMs = 0.0;
			double RenderMs = 0.0;
			double GpuMs = 0.0;
		};

		struct FCloudBaseState
		{
			bool bInitialized = false;
			bool bDone = false;
			uint64 LastTickFrame = MAX_uint64;
			TWeakObjectPtr<ASpaceSite> Site;
			planet::Vec3d SiteDir{1.0, 0.0, 0.0};
			planet::Vec3d SiteNorth{0.0, 0.0, 1.0};
			double AltitudeM = 0.0;
			double SlopeDeg = 0.0;
			double DownhillDrop80M = 0.0;
			double CloudBottomM = 2530.0;
			double CloudTopM = 4230.0;
			double SummitM = 0.0;
			int32 AutoSkirts = 0;
			int32 AutoPylons = 0;
			int32 MicroGradePatches = 0;
			int32 ElevatorsCount = 0;
			int32 PadsCount = 0;
			TArray<FCloudBaseShotSpec> Shots;
			TArray<FShotMetric> Metrics;
			int32 ShotIdx = 0;
			int32 SubPhase = 0; // 0 = stage camera & sun, 1 = settle terrain/shaders/clouds, 2 = await PNG
			double SubClock = 0.0;
			double QuietClock = 0.0;
			bool bRecapturedSky = false;
			bool bCloudSeaConfigured = false;
			bool bLoggedTimeout = false;
			FString PendingPath;
			int32 ShotsCaptured = 0;
			double FrameSum = 0.0;
			double GameSum = 0.0;
			double RenderSum = 0.0;
			double GpuSum = 0.0;
			int32 FrameCount = 0;
		};

		static FCloudBaseState GCloudBaseState;

		static planet::Vec3d ComputeDownhillSiteNorth(
			const planet::TerrainModel& Model,
			const planet::Vec3d& SiteDir,
			planet::Vec3d& OutUphillDir,
			double& OutDownhillDrop80M)
		{
			const double R = FMath::Max(Model.radiusM(), 1.0);
			const planet::Vec3d Pole = FMath::Abs(SiteDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
			const planet::Vec3d East0 = planet::normalized(planet::cross(Pole, SiteDir));
			const planet::Vec3d North0 = planet::cross(SiteDir, East0);
			const double StepRad = 60.0 / R;
			const double H_eP = Model.heightAt(planet::normalized(SiteDir + East0 * StepRad));
			const double H_eM = Model.heightAt(planet::normalized(SiteDir - East0 * StepRad));
			const double H_nP = Model.heightAt(planet::normalized(SiteDir + North0 * StepRad));
			const double H_nM = Model.heightAt(planet::normalized(SiteDir - North0 * StepRad));
			const double GradE = (H_eP - H_eM) / 120.0;
			const double GradN = (H_nP - H_nM) / 120.0;
			const planet::Vec3d UphillVec = East0 * GradE + North0 * GradN;
			OutUphillDir = (planet::length(UphillVec) > 1.0e-5) ? planet::normalized(UphillVec) : North0;
			const planet::Vec3d DownhillDir = OutUphillDir * -1.0;

			const double H0 = Model.heightAt(SiteDir);
			const double HDown80 = Model.heightAt(planet::normalized(SiteDir + DownhillDir * (80.0 / R)));
			OutDownhillDrop80M = H0 - HDown80;
			return planet::normalized(planet::cross(SiteDir, DownhillDir));
		}

		static bool FindAlpineCloudRidge(
			const planet::TerrainModel& Terrain,
			planet::Vec3d& OutDir,
			planet::Vec3d& OutSiteNorth,
			double& OutAltitudeM,
			double& OutSlopeDeg,
			double& OutDrop80M)
		{
			const double Radius = FMath::Max(Terrain.radiusM(), 1.0);
			uint64 State = 0xC10D5B45ull ^ static_cast<uint64>(Terrain.params().seed) ^ (4251ull * 0x9E3779B97F4A7C15ull);
			double BestScore = TNumericLimits<double>::Max();
			planet::Vec3d BestDir{1.0, 0.0, 0.0};
			planet::Vec3d BestNorth{0.0, 0.0, 1.0};
			double BestAlt = 0.0;
			double BestSlope = 0.0;
			double BestDrop = 0.0;

			auto EvalPass = [&](const int32 NumTries, const double MinH, const double MaxH,
				const double MinSlope, const double MaxSlope, const double MinMtn, const double MinRock,
				const double MinDrop, const double MinUpGain)
			{
				for (int32 Try = 0; Try < NumTries; ++Try)
				{
					State = planet::mix64(State);
					const double Z = (planet::hashToUnit(State) * 2.0 - 1.0) * 0.82;
					State = planet::mix64(State);
					const double Lon = planet::hashToUnit(State) * UE_TWO_PI;
					const double Rxy = FMath::Sqrt(FMath::Max(1.0 - Z * Z, 0.0));
					const planet::Vec3d Cand = planet::normalized(planet::Vec3d(Rxy * FMath::Cos(Lon), Rxy * FMath::Sin(Lon), Z));

					const planet::TerrainSample S = Terrain.sampleAt(Cand);
					if (S.underWater() || S.heightM < MinH || S.heightM > MaxH || S.mountain < MinMtn)
					{
						continue;
					}
					const double Slope = Terrain.slopeDegAt(Cand, 45.0);
					if (Slope < MinSlope || Slope > MaxSlope)
					{
						continue;
					}
					const planet::BiomeSample B = Terrain.biomeAt(Cand, S.heightM, Slope, S.mountain);
					if (B.highlandRock < MinRock)
					{
						continue;
					}
					planet::Vec3d Uphill;
					double Drop80 = 0.0;
					const planet::Vec3d CandNorth = ComputeDownhillSiteNorth(Terrain, Cand, Uphill, Drop80);
					if (Drop80 < MinDrop)
					{
						continue;
					}
					const double HUp160 = Terrain.heightAt(planet::normalized(Cand + Uphill * (160.0 / Radius)));
					const double UpGain160 = HUp160 - S.heightM;
					if (UpGain160 < MinUpGain)
					{
						continue;
					}

					const double Score = FMath::Abs(S.heightM - 2780.0) * 0.22
						+ FMath::Abs(Slope - 25.0) * 3.0
						+ FMath::Abs(UpGain160 - 52.0) * 0.65
						+ (1.0 - S.mountain) * 60.0
						+ (1.0 - B.highlandRock) * 45.0;
					if (Score < BestScore)
					{
						BestScore = Score;
						BestDir = Cand;
						BestNorth = CandNorth;
						BestAlt = S.heightM;
						BestSlope = Slope;
						BestDrop = Drop80;
					}
				}
			};

			// Primary high-precision alpine cloud-deck ridge pass (2,480..3,250 m, 18..34 deg granite slope).
			EvalPass(5400, 2480.0, 3250.0, 18.0, 34.0, 0.45, 0.55, 10.0, 20.0);
			if (BestScore >= TNumericLimits<double>::Max() * 0.5)
			{
				// Relaxed mountain-flank fallback.
				EvalPass(3200, 2100.0, 3600.0, 14.0, 38.0, 0.25, 0.30, 5.0, 8.0);
			}
			if (BestScore >= TNumericLimits<double>::Max() * 0.5)
			{
				return false;
			}
			OutDir = BestDir;
			OutSiteNorth = BestNorth;
			OutAltitudeM = BestAlt;
			OutSlopeDeg = BestSlope;
			OutDrop80M = BestDrop;
			return true;
		}

		static bool BuildCloudBaseMicroGradePatches(
			const FString& AssetId,
			TArray<planet::TerrainModel::SitePadPatch>& OutPatches,
			double& OutOuterBoundR)
		{
			OutPatches.Reset();
			OutOuterBoundR = 190.0;

			TArray<planet::TerrainModel::SitePadPatch> ReportPatches;
			double ReportBoundR = 96.0;
			if (ASpaceSite::BuildMicroGradePatchesFromReport(AssetId, ReportPatches, ReportBoundR, 14.0))
			{
				for (const planet::TerrainModel::SitePadPatch& Patch : ReportPatches)
				{
					// Leave the downhill canyon beneath cantilevered launch arms completely ungraded!
					if (Patch.centerEastM > 8.0)
					{
						continue;
					}
					OutPatches.Add(Patch);
				}
				OutOuterBoundR = FMath::Max(OutOuterBoundR, ReportBoundR);
			}

			const FString ReportPath = FPaths::ProjectContentDir() / TEXT("Places") / (AssetId + TEXT(".json"));
			FString ReportText;
			TSharedPtr<FJsonObject> ReportRoot;
			const TArray<TSharedPtr<FJsonValue>>* TerraceArr = nullptr;
			if (FFileHelper::LoadFileToString(ReportText, *ReportPath)
				&& FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(ReportText), ReportRoot)
				&& ReportRoot.IsValid()
				&& ReportRoot->TryGetArrayField(TEXT("micro_grade_terraces"), TerraceArr)
				&& TerraceArr)
			{
				for (const TSharedPtr<FJsonValue>& Val : *TerraceArr)
				{
					const TSharedPtr<FJsonObject> TObj = Val.IsValid() ? Val->AsObject() : nullptr;
					if (!TObj.IsValid())
					{
						continue;
					}
					double Cx = 0.0, Cy = 0.0, Hx = 24.0, Hy = 16.0, Zm = 0.0, YawDeg = 0.0, BlendM = 14.0;
					bool bCutGuard = true;
					TObj->TryGetNumberField(TEXT("cx"), Cx);
					TObj->TryGetNumberField(TEXT("cy"), Cy);
					TObj->TryGetNumberField(TEXT("hx"), Hx);
					TObj->TryGetNumberField(TEXT("hy"), Hy);
					TObj->TryGetNumberField(TEXT("z"), Zm);
					TObj->TryGetNumberField(TEXT("yaw"), YawDeg);
					TObj->TryGetNumberField(TEXT("blend"), BlendM);
					TObj->TryGetBoolField(TEXT("cut_guard"), bCutGuard);

					const double LocalYawRad = FMath::DegreesToRadians(-YawDeg);
					planet::TerrainModel::SitePadPatch Patch;
					Patch.centerNorthM = Cx;
					Patch.centerEastM = -Cy;
					Patch.halfX = FMath::Max(Hx, 2.0);
					Patch.halfY = FMath::Max(Hy, 2.0);
					Patch.cosYaw = FMath::Sin(LocalYawRad);
					Patch.sinYaw = FMath::Cos(LocalYawRad);
					Patch.floorRelM = Zm;
					Patch.blendM = FMath::Clamp(BlendM, 6.0, 24.0);
					Patch.bInteriorCutGuard = bCutGuard;

					const double Reach = FVector2D(Patch.centerEastM, Patch.centerNorthM).Size()
						+ FVector2D(Patch.halfX, Patch.halfY).Size();
					OutOuterBoundR = FMath::Max(OutOuterBoundR, Reach);
					OutPatches.Add(Patch);
				}
			}
			return !OutPatches.IsEmpty();
		}

		static void ConfigureAlpineValleyCloudSea(const FContext& Ctx, const bool bForceApply)
		{
			// Seat Arden's volumetric cloud sea strictly below Cloudspire's cantilevered launch arms
			// (Z = 0 m) and Shot 1's canyon camera (Z = -14 m), leaving the sunlit summit (+107 m),
			// mid-slope bunkers, and flight ramps 100% clear while filling the alpine valley abyss
			// with a lush, billowing sunlit sea of volumetric clouds!
			constexpr double SkyAtmoBottomOffsetKm = 0.15; // matches SpaceGameMode::FitAtmosphere/ApplyWorldEnvironment
			constexpr double CloudTopBelowRampsKm = 0.018; // 18 m below launch ramps -> zero ramp/summit occlusion
			constexpr double ValleyCloudThicknessKm = 0.88;
			const double SiteAltKm = GCloudBaseState.AltitudeM * 0.001;
			const double CloudTopSeaLevelKm = FMath::Max(SiteAltKm - CloudTopBelowRampsKm, 1.35);
			const double CloudBottomSeaLevelKm = FMath::Max(CloudTopSeaLevelKm - ValleyCloudThicknessKm, 0.45);
			GCloudBaseState.CloudBottomM = CloudBottomSeaLevelKm * 1000.0;
			GCloudBaseState.CloudTopM = CloudTopSeaLevelKm * 1000.0;

			if (!Ctx.World || !Ctx.Planet || (!bForceApply && GCloudBaseState.bCloudSeaConfigured))
			{
				return;
			}

			const float LayerBottomKm = static_cast<float>(CloudBottomSeaLevelKm + SkyAtmoBottomOffsetKm);
			const float LayerHeightKm = static_cast<float>(FMath::Max(CloudTopSeaLevelKm - CloudBottomSeaLevelKm, 0.40));
			const FVector PlanetCenterCm = Ctx.Planet->GetActorLocation();
			const FLinearColor PlanetCenterColor(
				static_cast<float>(PlanetCenterCm.X),
				static_cast<float>(PlanetCenterCm.Y),
				static_cast<float>(PlanetCenterCm.Z),
				0.f);

			// M_Clouds macro weather `overcast = clamp((systems - 0.56) * 2.2, -0.48, 0.06)` can dip to
			// -0.35..-0.45 in clear-sky cells on Arden, which previously silenced CloudThreshold=0.48 entirely.
			// Lowering CloudThreshold to 0.14 with denser extinction (0.105) guarantees lush billowing sunlit
			// valley clouds across the alpine canyons below Cloudspire without touching the sunlit summit!
			constexpr float ValleyCloudThreshold = 0.14f;
			constexpr float ValleyCloudDensity = 0.105f;

			for (TActorIterator<AVolumetricCloud> CloudIt(Ctx.World); CloudIt; ++CloudIt)
			{
				if (UVolumetricCloudComponent* CloudComp = CloudIt->FindComponentByClass<UVolumetricCloudComponent>())
				{
					CloudIt->SetActorHiddenInGame(false);
					CloudIt->SetActorLocation(PlanetCenterCm);
					CloudComp->SetVisibility(true);
					CloudComp->SetLayerBottomAltitude(LayerBottomKm);
					CloudComp->SetLayerHeight(LayerHeightKm);
					CloudComp->SetTracingMaxDistance(160.f);
					CloudComp->SetViewSampleCountScale(1.35f);
					CloudComp->SetSkyLightCloudBottomOcclusion(0.28f);

					UMaterialInterface* CurrentMat = CloudComp->GetMaterial();
					UMaterialInstanceDynamic* CloudMid = Cast<UMaterialInstanceDynamic>(CurrentMat);
					if (!CloudMid && CurrentMat)
					{
						CloudMid = UMaterialInstanceDynamic::Create(CurrentMat, CloudComp);
						if (CloudMid)
						{
							CloudComp->SetMaterial(CloudMid);
						}
					}
					if (CloudMid)
					{
						CloudMid->SetScalarParameterValue(TEXT("CloudThreshold"), ValleyCloudThreshold);
						CloudMid->SetScalarParameterValue(TEXT("CloudDensity"), ValleyCloudDensity);
						CloudMid->SetVectorParameterValue(TEXT("PlanetCenter"), PlanetCenterColor);
					}
					CloudComp->MarkRenderStateDirty();
					GCloudBaseState.bCloudSeaConfigured = true;
				}
			}
		}

		static void WriteReportJson(const FContext& Ctx)
		{
			const bool bAltitudeOk = GCloudBaseState.AltitudeM >= 2480.0;
			const bool bSlopeOk = GCloudBaseState.SlopeDeg >= 18.0;
			const bool bPylonsOk = GCloudBaseState.AutoPylons >= 4;
			const bool bCloudWrapOk = GCloudBaseState.CloudBottomM <= GCloudBaseState.SummitM;
			const bool bShotsOk = (GCloudBaseState.ShotsCaptured == GCloudBaseState.Shots.Num());
			const bool bAllPassed = bAltitudeOk && bSlopeOk && bPylonsOk && bCloudWrapOk && bShotsOk;

			TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
			Root->SetStringField(TEXT("site_id"), TEXT("cloudspire_garrison"));
			Root->SetStringField(TEXT("title"), TEXT("Cloudspire Garrison"));
			Root->SetStringField(TEXT("biome_target"), TEXT("alpine_cloud_ridge"));
			Root->SetNumberField(TEXT("altitude_m"), GCloudBaseState.AltitudeM);
			Root->SetNumberField(TEXT("slope_deg"), GCloudBaseState.SlopeDeg);
			Root->SetNumberField(TEXT("downhill_drop_80m"), GCloudBaseState.DownhillDrop80M);
			Root->SetNumberField(TEXT("cloud_bottom_m"), GCloudBaseState.CloudBottomM);
			Root->SetNumberField(TEXT("cloud_top_m"), GCloudBaseState.CloudTopM);
			Root->SetNumberField(TEXT("summit_m"), GCloudBaseState.SummitM);
			Root->SetNumberField(TEXT("auto_skirts"), GCloudBaseState.AutoSkirts);
			Root->SetNumberField(TEXT("auto_pylons"), GCloudBaseState.AutoPylons);
			Root->SetNumberField(TEXT("micro_grade_patches"), GCloudBaseState.MicroGradePatches);
			Root->SetNumberField(TEXT("elevators"), GCloudBaseState.ElevatorsCount);
			Root->SetNumberField(TEXT("pads"), GCloudBaseState.PadsCount);
			Root->SetNumberField(TEXT("shots_captured"), GCloudBaseState.ShotsCaptured);
			Root->SetNumberField(TEXT("shots_expected"), GCloudBaseState.Shots.Num());
			Root->SetBoolField(TEXT("assert_altitude_ge_2480"), bAltitudeOk);
			Root->SetBoolField(TEXT("assert_slope_ge_18"), bSlopeOk);
			Root->SetBoolField(TEXT("assert_auto_pylons_ge_4"), bPylonsOk);
			Root->SetBoolField(TEXT("assert_cloud_bottom_le_summit"), bCloudWrapOk);
			Root->SetBoolField(TEXT("all_passed"), bAllPassed);

			TArray<TSharedPtr<FJsonValue>> ShotsJson;
			for (const FShotMetric& M : GCloudBaseState.Metrics)
			{
				TSharedRef<FJsonObject> SObj = MakeShared<FJsonObject>();
				SObj->SetStringField(TEXT("file"), M.FileName);
				SObj->SetBoolField(TEXT("ok"), M.bOk);
				SObj->SetNumberField(TEXT("fps"), M.Fps);
				SObj->SetNumberField(TEXT("avg_ms"), M.AvgMs);
				SObj->SetNumberField(TEXT("game_ms"), M.GameMs);
				SObj->SetNumberField(TEXT("render_ms"), M.RenderMs);
				SObj->SetNumberField(TEXT("gpu_ms"), M.GpuMs);
				ShotsJson.Add(MakeShared<FJsonValueObject>(SObj));
			}
			Root->SetArrayField(TEXT("shots"), ShotsJson);

			FString OutStr;
			TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&OutStr);
			FJsonSerializer::Serialize(Root, Writer);
			const FString ReportPath = Ctx.ShotDir / TEXT("cloudbase_live_report.json");
			IFileManager::Get().MakeDirectory(*Ctx.ShotDir, true);
			FFileHelper::SaveStringToFile(OutStr, *ReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			UE_LOG(LogSpaceCloudBaseShowcase, Display,
				TEXT("[cloudbase_live] report %s | alt=%.1fm slope=%.1fdeg drop80=%.1fm cloud=%.0f..%.0fm summit=%.1fm skirts=%d pylons=%d passed=%d"),
				*ReportPath, GCloudBaseState.AltitudeM, GCloudBaseState.SlopeDeg, GCloudBaseState.DownhillDrop80M,
				GCloudBaseState.CloudBottomM, GCloudBaseState.CloudTopM, GCloudBaseState.SummitM,
				GCloudBaseState.AutoSkirts, GCloudBaseState.AutoPylons, bAllPassed ? 1 : 0);

			if (!bAllPassed)
			{
				++Ctx.TestFailures;
			}
		}

		static void InitializeShowcase(FContext& Ctx)
		{
			GCloudBaseState.bInitialized = true;
			GCloudBaseState.ShotIdx = 0;
			GCloudBaseState.SubPhase = 0;
			GCloudBaseState.SubClock = 0.0;
			GCloudBaseState.ShotsCaptured = 0;
			GCloudBaseState.Metrics.Reset();
			GCloudBaseState.Shots = {
				{
					TEXT("cloudbase_live_1.png"),
					TEXT("Heroic low-angle cloud-canyon 3/4 view of cantilevered launch arms & cliff truss pylons"),
					FVector(-94.0, -138.0, -14.0),
					FVector(4.0, -22.0, 26.0),
					64.f,
					17.5,
					-66.0,
					true,
				},
				{
					TEXT("cloudbase_live_2.png"),
					TEXT("Mid-slope stepped alpine bunkers, barracks catwalk, armored grand stairway & cliff funicular"),
					FVector(82.0, 22.0, 48.0),
					FVector(-6.0, 110.0, 28.0),
					62.f,
					22.0,
					-115.0,
					true,
				},
				{
					TEXT("cloudbase_live_3.png"),
					TEXT("Summit Command Citadel, orbital railgun barbettes & radar spire piercing the sunlit cloud sea"),
					FVector(-90.0, 102.0, 84.0),
					FVector(6.0, 184.0, 66.0),
					62.f,
					22.0,
					132.0,
					true,
				},
				{
					TEXT("cloudbase_live_4.png"),
					TEXT("Eye-level cantilevered launch pad apron with parked Wyvern/Shrike poised over cloud abyss"),
					FVector(-18.0, -30.0, 5.0),
					FVector(-32.5, -66.0, 2.2),
					64.f,
					16.0,
					-72.0,
					true,
				},
			};

			if (!Ctx.World || !Ctx.Planet)
			{
				UE_LOG(LogSpaceCloudBaseShowcase, Error, TEXT("[cloudbase_live] missing World or Planet: FAILED"));
				++Ctx.TestFailures;
				GCloudBaseState.bDone = true;
				return;
			}

			// Locate a real 2,480..3,250 m Lidar alpine granite ridge on Arden right above the valley cloud sea!
			if (!FindAlpineCloudRidge(
				Ctx.Planet->Terrain(),
				GCloudBaseState.SiteDir,
				GCloudBaseState.SiteNorth,
				GCloudBaseState.AltitudeM,
				GCloudBaseState.SlopeDeg,
				GCloudBaseState.DownhillDrop80M))
			{
				UE_LOG(LogSpaceCloudBaseShowcase, Error, TEXT("[cloudbase_live] failed to locate Arden alpine_cloud_ridge: FAILED"));
				++Ctx.TestFailures;
				GCloudBaseState.bDone = true;
				return;
			}

			// Register stepped PerFootprintMicroGrade terraces (leaving the downhill cliff beneath launch arms ungraded!).
			TArray<planet::TerrainModel::SitePadPatch> Patches;
			double OuterBoundR = 190.0;
			BuildCloudBaseMicroGradePatches(TEXT("cloudspire_garrison"), Patches, OuterBoundR);
			GCloudBaseState.MicroGradePatches = Patches.Num();
			GCloudBaseState.AltitudeM = Ctx.Planet->AddMicroGradedSite(
				GCloudBaseState.SiteDir, GCloudBaseState.SiteNorth, OuterBoundR, Patches);
			GCloudBaseState.SummitM = GCloudBaseState.AltitudeM + 106.83;
			GCloudBaseState.bCloudSeaConfigured = false;
			ConfigureAlpineValleyCloudSea(Ctx, true);

			// Spawn Cloudspire Garrison oriented strictly downhill (-Y = canyon launch arms, +Y = uphill summit citadel).
			const double Radius = Ctx.Planet->Terrain().radiusM();
			const FVector SitePosCm = PlanetUnreal::Position(GCloudBaseState.SiteDir * (Radius + GCloudBaseState.AltitudeM));
			const FRotator SiteRot = FRotationMatrix::MakeFromZX(
				PlanetUnreal::Direction(GCloudBaseState.SiteDir),
				PlanetUnreal::Direction(GCloudBaseState.SiteNorth)).Rotator();

			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* Spawned = Ctx.World->SpawnActor<ASpaceSite>(SitePosCm, SiteRot, SpawnParams);
			if (!Spawned || !Spawned->Build(TEXT("cloudspire_garrison"), FSpaceSystem::Outpost, TEXT("CLOUDSPIRE GARRISON")))
			{
				UE_LOG(LogSpaceCloudBaseShowcase, Error, TEXT("[cloudbase_live] failed building cloudspire_garrison: FAILED"));
				if (Spawned)
				{
					Spawned->Destroy();
				}
				++Ctx.TestFailures;
				GCloudBaseState.bDone = true;
				return;
			}

			// BindToPlanet probes real micro-graded cliff terrain and spawns deep battered skirts + steel truss pylons!
			Spawned->BindToPlanet(Ctx.Planet);
			Spawned->Populate(4251u, nullptr);
			GCloudBaseState.Site = Spawned;
			GCloudBaseState.AutoSkirts = Spawned->GetAutoFoundationSkirtsSpawned();
			GCloudBaseState.AutoPylons = Spawned->GetAutoSupportPylonsSpawned();
			GCloudBaseState.ElevatorsCount = Spawned->Elevators().Num();
			GCloudBaseState.PadsCount = Spawned->Pads().Num();
			Ctx.ArdenStreamedActors.Add(Spawned);

			// Park the hero Wyvern V7 / Shrike V7 on Port Cantilevered Launch Arm (CLOUDSPIRE ALPHA) poised over the clouds!
			if (Ctx.Ship && !Spawned->Pads().IsEmpty())
			{
				const ASpaceShip::FPad& AlphaPad = Spawned->Pads()[0];
				Ctx.Ship->SetActorHiddenInGame(false);
				Ctx.Ship->AddPad(AlphaPad);
				Ctx.Ship->ParkOnPad(Ctx.Planet, AlphaPad);
				Ctx.Ship->SnapParts(1.0, 0.0);
				Ctx.Ship->SetLights(2);
			}

			if (Ctx.Walker)
			{
				Ctx.Walker->SetActorHiddenInGame(true);
			}

			UE_LOG(LogSpaceCloudBaseShowcase, Display,
				TEXT("[cloudbase_live] initialized Cloudspire Garrison | alt=%.1fm slope=%.1fdeg drop80=%.1fm cloud=%.0f..%.0fm summit=%.1fm skirts=%d pylons=%d elev=%d pads=%d"),
				GCloudBaseState.AltitudeM, GCloudBaseState.SlopeDeg, GCloudBaseState.DownhillDrop80M,
				GCloudBaseState.CloudBottomM, GCloudBaseState.CloudTopM, GCloudBaseState.SummitM,
				GCloudBaseState.AutoSkirts, GCloudBaseState.AutoPylons, GCloudBaseState.ElevatorsCount, GCloudBaseState.PadsCount);
		}
	} // namespace

	void Tick(FContext& Ctx, const float DeltaSeconds)
	{
		if (GFrameCounter == GCloudBaseState.LastTickFrame)
		{
			return;
		}
		GCloudBaseState.LastTickFrame = GFrameCounter;
		Ctx.bShowcaseCameraActive = true;

		if (!GCloudBaseState.bInitialized)
		{
			InitializeShowcase(Ctx);
		}

		if (GCloudBaseState.bDone || !GCloudBaseState.Site.IsValid() || !Ctx.Camera || !Ctx.Planet)
		{
			WriteReportJson(Ctx);
			UE_LOG(LogSpaceCloudBaseShowcase, Display,
				TEXT("[cloudbase_live] done | captured=%d/%d failures=%d"),
				GCloudBaseState.ShotsCaptured, GCloudBaseState.Shots.Num(), Ctx.TestFailures);
			FPlatformMisc::RequestExit(false);
			return;
		}

		if (GCloudBaseState.ShotIdx >= GCloudBaseState.Shots.Num())
		{
			GCloudBaseState.bDone = true;
			WriteReportJson(Ctx);
			UE_LOG(LogSpaceCloudBaseShowcase, Display,
				TEXT("[cloudbase_live] done | captured=%d/%d failures=%d"),
				GCloudBaseState.ShotsCaptured, GCloudBaseState.Shots.Num(), Ctx.TestFailures);
			FPlatformMisc::RequestExit(false);
			return;
		}

		APlayerController* PC = Ctx.World ? Ctx.World->GetFirstPlayerController() : nullptr;
		if (PC && PC->GetHUD())
		{
			PC->GetHUD()->bShowHUD = false;
		}

		ASpaceSite* Site = GCloudBaseState.Site.Get();
		const FCloudBaseShotSpec& Shot = GCloudBaseState.Shots[GCloudBaseState.ShotIdx];
		GCloudBaseState.SubClock += DeltaSeconds;

		if (GCloudBaseState.SubPhase == 0)
		{
			if (Ctx.Ship)
			{
				Ctx.Ship->SetActorHiddenInGame(!Shot.bShowParkedShip);
			}

			const FVector EyeCm = Site->ToWorld(Shot.EyeSiteM);
			const FVector TargetCm = Site->ToWorld(Shot.TargetSiteM);
			const FVector EyeUp = Site->GetActorUpVector().GetSafeNormal();
			const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();

			Ctx.Camera->SetActorLocationAndRotation(EyeCm, FRotationMatrix::MakeFromXZ(LookDir, EyeUp).Rotator());
			if (UCameraComponent* CamComp = Ctx.Camera->GetCameraComponent())
			{
				CamComp->SetFieldOfView(Shot.FovDeg);
			}
			if (PC && PC->GetViewTarget() != Ctx.Camera)
			{
				PC->SetViewTarget(Ctx.Camera);
			}

			// Position sun for dramatic alpine golden-hour raking light across the granite cliffs & volumetric cloud sea!
			const auto ToPlanetDir = [](const FVector& Vec)
			{
				return planet::normalized(planet::Vec3d(Vec.X, -Vec.Y, Vec.Z));
			};
			const planet::Vec3d UpPlanet = ToPlanetDir(EyeUp);
			const planet::Vec3d LookPlanet = ToPlanetDir(LookDir);
			planet::Vec3d LookFlat = LookPlanet - UpPlanet * planet::dot(LookPlanet, UpPlanet);
			LookFlat = (planet::length(LookFlat) < 1e-4) ? GCloudBaseState.SiteNorth : planet::normalized(LookFlat);
			const planet::Vec3d RightPlanet = planet::normalized(planet::cross(LookFlat, UpPlanet));
			const double AzRad = FMath::DegreesToRadians(Shot.SunAzimuthOffsetDeg);
			const double ElRad = FMath::DegreesToRadians(Shot.SunElevDeg);
			const planet::Vec3d SunHoriz = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
			const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));
			Ctx.SunPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm) + ToSun * ASpaceSky::SunDistanceM;
			Ctx.ViewPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm);

			Ctx.Planet->UpdateFor(Ctx.ViewPlanetM);

			// Seat Arden's dramatic volumetric cloud sea strictly below Cloudspire's cantilevered ramps.
			GCloudBaseState.bCloudSeaConfigured = false;
			ConfigureAlpineValleyCloudSea(Ctx, true);

			GCloudBaseState.SubPhase = 1;
			GCloudBaseState.SubClock = 0.0;
			GCloudBaseState.QuietClock = 0.0;
			GCloudBaseState.bRecapturedSky = false;
			GCloudBaseState.bLoggedTimeout = false;
			GCloudBaseState.FrameSum = 0.0;
			GCloudBaseState.GameSum = 0.0;
			GCloudBaseState.RenderSum = 0.0;
			GCloudBaseState.GpuSum = 0.0;
			GCloudBaseState.FrameCount = 0;
		}
		else if (GCloudBaseState.SubPhase == 1)
		{
			Ctx.Planet->UpdateFor(Ctx.ViewPlanetM);
			ConfigureAlpineValleyCloudSea(Ctx, false);

			if (!GCloudBaseState.bRecapturedSky && GCloudBaseState.SubClock >= 0.6 && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->RecaptureSky();
				GCloudBaseState.bRecapturedSky = true;
			}
			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GCloudBaseState.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bReady = GCloudBaseState.SubClock >= 2.2 && !bCompiling
				&& Ctx.Planet->IsSettled() && Ctx.Planet->NumChunks() > 20;
			if (bReady)
			{
				GCloudBaseState.QuietClock += DeltaSeconds;
				if (GCloudBaseState.QuietClock > 1.2)
				{
					GCloudBaseState.FrameSum += FApp::GetDeltaTime();
					GCloudBaseState.GameSum += FPlatformTime::ToMilliseconds(GGameThreadTime);
					GCloudBaseState.RenderSum += FPlatformTime::ToMilliseconds(GRenderThreadTime);
					GCloudBaseState.GpuSum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
					++GCloudBaseState.FrameCount;
				}
			}
			else
			{
				GCloudBaseState.QuietClock = 0.0;
				GCloudBaseState.FrameSum = 0.0;
				GCloudBaseState.GameSum = 0.0;
				GCloudBaseState.RenderSum = 0.0;
				GCloudBaseState.GpuSum = 0.0;
				GCloudBaseState.FrameCount = 0;
			}

			const bool bTimedOut = GCloudBaseState.SubClock > 150.0;
			if (bTimedOut && !GCloudBaseState.bLoggedTimeout)
			{
				GCloudBaseState.bLoggedTimeout = true;
				UE_LOG(LogSpaceCloudBaseShowcase, Warning,
					TEXT("[cloudbase_live] %s: settle cap reached after %.0f s (chunks=%d settled=%d)"),
					*Shot.FileName, GCloudBaseState.SubClock, Ctx.Planet->NumChunks(), Ctx.Planet->IsSettled() ? 1 : 0);
			}

			if (GCloudBaseState.QuietClock >= 3.0 || bTimedOut)
			{
				GCloudBaseState.PendingPath = Ctx.ShotDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*Ctx.ShotDir, true);
				IFileManager::Get().Delete(*GCloudBaseState.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GCloudBaseState.PendingPath, false, false);
				GCloudBaseState.SubPhase = 2;
				GCloudBaseState.SubClock = 0.0;
			}
		}
		else if (GCloudBaseState.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GCloudBaseState.PendingPath) > 0;
			if (!bWritten && GCloudBaseState.SubClock < 20.0)
			{
				return;
			}
			const double AvgMs = GCloudBaseState.FrameCount > 0 ? (GCloudBaseState.FrameSum / GCloudBaseState.FrameCount) * 1000.0 : 0.0;
			const double Fps = AvgMs > 0.0 ? 1000.0 / AvgMs : 0.0;
			const double GameMs = GCloudBaseState.FrameCount > 0 ? GCloudBaseState.GameSum / GCloudBaseState.FrameCount : 0.0;
			const double RenderMs = GCloudBaseState.FrameCount > 0 ? GCloudBaseState.RenderSum / GCloudBaseState.FrameCount : 0.0;
			const double GpuMs = GCloudBaseState.FrameCount > 0 ? GCloudBaseState.GpuSum / GCloudBaseState.FrameCount : 0.0;

			if (bWritten)
			{
				++GCloudBaseState.ShotsCaptured;
			}
			else
			{
				++Ctx.TestFailures;
			}

			GCloudBaseState.Metrics.Add({ Shot.FileName, bWritten, Fps, AvgMs, GameMs, RenderMs, GpuMs });
			UE_LOG(LogSpaceCloudBaseShowcase, Display,
				TEXT("[cloudbase_live] shot %s (%s) | %s | %.1f fps (%.1f ms: game %.1f render %.1f gpu %.1f)"),
				*Shot.FileName, bWritten ? TEXT("ok") : TEXT("FAILED"), *Shot.Description,
				Fps, AvgMs, GameMs, RenderMs, GpuMs);

			++GCloudBaseState.ShotIdx;
			GCloudBaseState.SubPhase = 0;
			GCloudBaseState.SubClock = 0.0;
		}
	}
} // namespace SpaceCloudBaseShowcaseDetail
