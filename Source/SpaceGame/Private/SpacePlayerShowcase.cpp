// Standalone Live UE 5.8 Playable MetaHuman 1st-Person & 3rd-Person Visual Verification Showcase (-PlanetPlayerShowcase).
// Seam C standalone translation unit — captures 4 live Vulkan SM6 renders (`player_live_1.png` .. `player_live_4.png`),
// writes `player_live_report.json` (in shot directory + `Saved/Reports/`), and logs sentinel `[player_live] done`.

#include "SpacePlayerShowcase.h"

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "CollisionQueryParams.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/ConfigCacheIni.h"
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
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceDiegeticScreen.h"
#include "SpaceGameMode.h"
#include "SpaceItems.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceSky.h"
#include "SpaceSystem.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpacePlayerShowcase, Display, All);

namespace SpacePlayerShowcase
{
	namespace
	{
		constexpr int32 PlayerShotTotal = 4;
		constexpr float TargetGoldenAfternoonEV = 11.4f;
		constexpr double CockpitLookPitchRad = -0.11; // ~-6.3 deg: frames HOTAS hands, both cyan MFDs & clear canopy without triggering zoom-in

		enum class EPlayerShotMode : uint8
		{
			FirstPersonLowReady = 0,
			FirstPersonRifleAds,
			ThirdPersonOtsRifleAds,
			FirstPersonWyvernCockpit,
		};

		struct FPlayerShotSpec
		{
			FString FileName;
			FString Label;
			EPlayerShotMode Mode = EPlayerShotMode::FirstPersonLowReady;
			double TargetPitchDeg = 0.0;
			double SunElevDeg = 24.0;
			double SunAzimuthOffsetDeg = -132.0;
		};

		struct FPlayerShotMetric
		{
			FString FileName;
			FString Label;
			bool bOk = false;
			bool bThirdPerson = false;
			bool bAiming = false;
			bool bSeatedInShip = false;
			FString HeldItem;
			double PitchDeg = 0.0;
			double ViewBlendAlpha = 0.0;
			double BoomCm = 0.0;
			double Fps = 0.0;
			double AvgMs = 0.0;
			double GameMs = 0.0;
			double RenderMs = 0.0;
			double GpuMs = 0.0;
		};

		struct FPlayerShowcaseState
		{
			bool bInitialized = false;
			bool bDone = false;
			bool bCleanedUp = false;
			uint64 LastTickFrame = MAX_uint64;

			FString SiteAssetId;
			TWeakObjectPtr<ASpaceSite> Site;
			TWeakObjectPtr<ASpaceCharacter> PlayerChar;
			bool bOwnedPlayerChar = false;
			TWeakObjectPtr<ASpaceShip> StagedWyvern;
			TWeakObjectPtr<ASpaceShip> HiddenDefaultShip;
			bool bDefaultShipWasHidden = false;
			bool bDefaultShipHadCollision = true;

			ASpaceShip::FPad ApronPad;
			FVector ApronFloorCm = FVector::ZeroVector;
			FVector ApronFacing = FVector::ForwardVector;
			FVector ApronUp = FVector::UpVector;
			planet::Vec3d SiteDir{1.0, 0.0, 0.0};
			planet::Vec3d SiteNorth{0.0, 0.0, 1.0};

			bool bSavedExposure = false;
			bool bSavedOverrideMinEV = false;
			bool bSavedOverrideMaxEV = false;
			float SavedMinEV = 12.6f;
			float SavedMaxEV = 14.0f;

			bool bSavedSkyIntensity = false;
			float SavedSkyIntensity = 1.0f;

			float NearClipPlaneCm = 0.0f;
			bool bNearClipOk = false;
			int32 WyvernMfdCount = 0;
			bool bFirstPersonVerified = false;
			bool bFirstPersonAdsVerified = false;
			bool bThirdPersonAdsVerified = false;
			bool bPilotSeatedVerified = false;
			bool bCockpitLookApplied = false;

			TArray<FPlayerShotSpec> Shots;
			TArray<FPlayerShotMetric> Metrics;
			int32 ShotIdx = 0;
			int32 SubPhase = 0; // 0 = stage pose/mode/sun, 1 = settle anim/camera/shaders/terrain, 2 = await PNG
			double SubClock = 0.0;
			double QuietClock = 0.0;
			bool bRecapturedSky = false;
			bool bLoggedTimeout = false;
			FString PendingPath;
			int32 ShotsCaptured = 0;
			double FrameSum = 0.0;
			double GameSum = 0.0;
			double RenderSum = 0.0;
			double GpuSum = 0.0;
			int32 FrameCount = 0;
		};

		static FPlayerShowcaseState GPlayerState;

		static const TCHAR* HeldItemToString(const ESpaceItem Item)
		{
			switch (Item)
			{
			case ESpaceItem::Pistol:
				return TEXT("Pistol");
			case ESpaceItem::Rifle:
				return TEXT("Rifle");
			default:
				return TEXT("Hands");
			}
		}

		static float ReadConfiguredNearClipPlaneCm()
		{
			float NearClipCm = 0.0f;
			if (GConfig && GConfig->GetFloat(TEXT("/Script/Engine.Engine"), TEXT("NearClipPlane"), NearClipCm, GEngineIni))
			{
				return NearClipCm;
			}
			FString IniText;
			const FString IniPath = FPaths::ProjectConfigDir() / TEXT("DefaultEngine.ini");
			if (FFileHelper::LoadFileToString(IniText, *IniPath))
			{
				TArray<FString> IniLines;
				IniText.ParseIntoArrayLines(IniLines);
				for (const FString& RawIniLine : IniLines)
				{
					const FString TrimmedLine = RawIniLine.TrimStartAndEnd();
					if (TrimmedLine.StartsWith(TEXT("NearClipPlane=")))
					{
						return FCString::Atof(*TrimmedLine.RightChop(14));
					}
				}
			}
			return 0.0f;
		}

		static bool FindGentleMeridianGround(
			const planet::TerrainModel& Terrain,
			planet::Vec3d& OutDir,
			planet::Vec3d& OutNorth)
		{
			uint64 Rng = 0x501A7E21ull ^ static_cast<uint64>(Terrain.params().seed);
			double BestCost = TNumericLimits<double>::Max();
			planet::Vec3d BestDir{1.0, 0.0, 0.0};

			for (int32 SampleIdx = 0; SampleIdx < 2400; ++SampleIdx)
			{
				Rng = planet::mix64(Rng);
				const double ZVal = (planet::hashToUnit(Rng) * 2.0 - 1.0) * 0.72;
				Rng = planet::mix64(Rng);
				const double LonRad = planet::hashToUnit(Rng) * UE_TWO_PI;
				const double Rxy = FMath::Sqrt(FMath::Max(1.0 - ZVal * ZVal, 0.0));
				const planet::Vec3d CandDir = planet::normalized(
					planet::Vec3d(Rxy * FMath::Cos(LonRad), Rxy * FMath::Sin(LonRad), ZVal));

				const planet::TerrainSample Sample = Terrain.sampleAt(CandDir);
				if (Sample.underWater() || Sample.heightM < 30.0 || Sample.heightM > 420.0)
				{
					continue;
				}
				const double Slope = Terrain.slopeDegAt(CandDir, 60.0);
				if (Slope > 12.0)
				{
					continue;
				}
				const double Cost = Slope * 4.5 + FMath::Abs(Sample.heightM - 110.0) * 0.12 + Sample.mountain * 25.0;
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
			const planet::Vec3d Pole = FMath::Abs(OutDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
			const planet::Vec3d East = planet::normalized(planet::cross(Pole, OutDir));
			OutNorth = planet::normalized(planet::cross(OutDir, East));
			return true;
		}

		static void ApplyGoldenAfternoonExposure(UWorld* InWorld, ASkyLight* InSkyLight)
		{
			if (InWorld)
			{
				for (TActorIterator<APostProcessVolume> VolIt(InWorld); VolIt; ++VolIt)
				{
					APostProcessVolume* Vol = *VolIt;
					if (Vol && Vol->bUnbound)
					{
						if (!GPlayerState.bSavedExposure)
						{
							GPlayerState.bSavedOverrideMinEV = Vol->Settings.bOverride_AutoExposureMinBrightness;
							GPlayerState.bSavedOverrideMaxEV = Vol->Settings.bOverride_AutoExposureMaxBrightness;
							GPlayerState.SavedMinEV = Vol->Settings.AutoExposureMinBrightness;
							GPlayerState.SavedMaxEV = Vol->Settings.AutoExposureMaxBrightness;
							GPlayerState.bSavedExposure = true;
						}
						Vol->Settings.bOverride_AutoExposureMinBrightness = true;
						Vol->Settings.AutoExposureMinBrightness = TargetGoldenAfternoonEV;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = true;
						Vol->Settings.AutoExposureMaxBrightness = TargetGoldenAfternoonEV;
						break;
					}
				}
			}

			if (InSkyLight)
			{
				if (USkyLightComponent* SkyComp = InSkyLight->GetLightComponent())
				{
					if (!GPlayerState.bSavedSkyIntensity)
					{
						GPlayerState.SavedSkyIntensity = SkyComp->Intensity;
						GPlayerState.bSavedSkyIntensity = true;
					}
					SkyComp->SetIntensity(1.35f);
				}
			}
		}

		static void RestoreLightingAndExposure(UWorld* InWorld, ASkyLight* InSkyLight)
		{
			if (InWorld && GPlayerState.bSavedExposure)
			{
				for (TActorIterator<APostProcessVolume> VolIt(InWorld); VolIt; ++VolIt)
				{
					APostProcessVolume* Vol = *VolIt;
					if (Vol && Vol->bUnbound)
					{
						Vol->Settings.bOverride_AutoExposureMinBrightness = GPlayerState.bSavedOverrideMinEV;
						Vol->Settings.AutoExposureMinBrightness = GPlayerState.SavedMinEV;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = GPlayerState.bSavedOverrideMaxEV;
						Vol->Settings.AutoExposureMaxBrightness = GPlayerState.SavedMaxEV;
						break;
					}
				}
				GPlayerState.bSavedExposure = false;
			}

			if (InSkyLight && GPlayerState.bSavedSkyIntensity)
			{
				if (USkyLightComponent* SkyComp = InSkyLight->GetLightComponent())
				{
					SkyComp->SetIntensity(GPlayerState.SavedSkyIntensity);
				}
				GPlayerState.bSavedSkyIntensity = false;
			}
		}

		static void UpdateGoldenSun(
			FSpaceKitShowcaseContext& Ctx,
			const FVector& EyeWorldCm,
			const FVector& ForwardWorld,
			const FVector& UpWorld,
			const double SunElevDeg,
			const double SunAzimuthOffsetDeg)
		{
			const auto ToPlanetDir = [](const FVector& Vec) -> planet::Vec3d
			{
				return planet::normalized(planet::Vec3d(Vec.X, -Vec.Y, Vec.Z));
			};
			const planet::Vec3d UpPlanet = ToPlanetDir(UpWorld);
			const planet::Vec3d FwdPlanet = ToPlanetDir(ForwardWorld);
			planet::Vec3d FlatFwd = FwdPlanet - UpPlanet * planet::dot(FwdPlanet, UpPlanet);
			FlatFwd = (planet::length(FlatFwd) < 1.0e-4) ? GPlayerState.SiteNorth : planet::normalized(FlatFwd);
			const planet::Vec3d RightPlanet = planet::normalized(planet::cross(FlatFwd, UpPlanet));

			const double AzRad = FMath::DegreesToRadians(SunAzimuthOffsetDeg);
			const double ElRad = FMath::DegreesToRadians(SunElevDeg);
			const planet::Vec3d SunHoriz = planet::normalized(FlatFwd * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
			const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));

			Ctx.SunPlanetM = PlanetUnreal::ToPlanetPosition(EyeWorldCm) + ToSun * ASpaceSky::SunDistanceM;
		}

		static void SyncViewContext(FSpaceKitShowcaseContext& Ctx, const planet::Vec3d& LiveEyePlanetM)
		{
			Ctx.bShowcaseCameraActive = false;
			Ctx.ViewPlanetM = LiveEyePlanetM;
			if (Ctx.Camera)
			{
				Ctx.Camera->SetActorLocation(PlanetUnreal::Position(LiveEyePlanetM));
			}
			if (Ctx.Planet)
			{
				Ctx.Planet->UpdateFor(LiveEyePlanetM);
			}
		}

		static void EnsurePlayerArmedInventory(UWorld* InWorld)
		{
			ASpaceGameMode* GameMode = InWorld ? InWorld->GetAuthGameMode<ASpaceGameMode>() : nullptr;
			if (!GameMode)
			{
				return;
			}
			FSpaceInventory& Pack = GameMode->Pack();
			if (Pack.Count(TEXT("rifle")) == 0 && Pack.Count(TEXT("rifle_2")) == 0)
			{
				Pack.Add(TEXT("rifle"));
			}
			if (Pack.Count(TEXT("pistol")) == 0 && Pack.Count(TEXT("pistol_2")) == 0)
			{
				Pack.Add(TEXT("pistol"));
			}
			if (Pack.Count(TEXT("charge_pack")) == 0)
			{
				Pack.Add(TEXT("charge_pack"), 4);
			}
		}

		static bool TraceApronSurfaceCm(
			UWorld* InWorld,
			const FVector& HintCm,
			const FVector& UpAxis,
			AActor* IgnoreA,
			AActor* IgnoreB,
			FVector& OutFloorCm)
		{
			OutFloorCm = HintCm;
			if (!InWorld)
			{
				return false;
			}
			FCollisionQueryParams QueryParams(FName(TEXT("PlayerShowcaseApronFloor")), true);
			if (IgnoreA)
			{
				QueryParams.AddIgnoredActor(IgnoreA);
			}
			if (IgnoreB)
			{
				QueryParams.AddIgnoredActor(IgnoreB);
			}
			FHitResult FloorHit;
			const FVector TraceStart = HintCm + UpAxis * 320.0;
			const FVector TraceEnd = HintCm - UpAxis * 420.0;
			if (InWorld->LineTraceSingleByChannel(FloorHit, TraceStart, TraceEnd, ECC_Visibility, QueryParams))
			{
				OutFloorCm = FloorHit.ImpactPoint;
				return true;
			}
			return false;
		}

		static void Cleanup(FSpaceKitShowcaseContext& Ctx)
		{
			if (GPlayerState.bCleanedUp)
			{
				return;
			}
			GPlayerState.bCleanedUp = true;

			APlayerController* PC = Ctx.World ? Ctx.World->GetFirstPlayerController() : nullptr;
			ASpaceCharacter* CharPtr = GPlayerState.PlayerChar.Get();
			ASpaceShip* WyvernPtr = GPlayerState.StagedWyvern.Get();

			if (WyvernPtr)
			{
				WyvernPtr->Script.Reset();
				if (WyvernPtr->HasPilot())
				{
					WyvernPtr->UnseatPilot();
				}
			}

			if (CharPtr)
			{
				CharPtr->Script.Reset();
				CharPtr->OrbitRad = 0.0;
				CharPtr->SetShip(Ctx.Ship);
				if (PC && !GPlayerState.bOwnedPlayerChar)
				{
					CharPtr->SetOwner(PC);
					PC->Possess(CharPtr);
					PC->SetViewTarget(CharPtr);
				}
			}

			if (WyvernPtr)
			{
				WyvernPtr->Destroy();
			}
			GPlayerState.StagedWyvern.Reset();

			if (ASpaceShip* DefaultShip = GPlayerState.HiddenDefaultShip.Get())
			{
				DefaultShip->SetActorHiddenInGame(GPlayerState.bDefaultShipWasHidden);
				DefaultShip->SetActorEnableCollision(GPlayerState.bDefaultShipHadCollision);
			}
			GPlayerState.HiddenDefaultShip.Reset();

			if (GPlayerState.bOwnedPlayerChar && CharPtr)
			{
				CharPtr->Destroy();
			}
			GPlayerState.PlayerChar.Reset();
			GPlayerState.bOwnedPlayerChar = false;

			if (ASpaceSite* SitePtr = GPlayerState.Site.Get())
			{
				Ctx.ArdenStreamedActors.Remove(SitePtr);
				SitePtr->Destroy();
			}
			GPlayerState.Site.Reset();

			RestoreLightingAndExposure(Ctx.World, Ctx.SkyLight);
		}

		static void WriteReportJson(const FSpaceKitShowcaseContext& Ctx)
		{
			const bool bShotsOk = (GPlayerState.ShotsCaptured == GPlayerState.Shots.Num()) && (GPlayerState.Shots.Num() == PlayerShotTotal);
			const bool bMfdsOk = GPlayerState.WyvernMfdCount >= 2;
			const bool bModesOk = GPlayerState.bFirstPersonVerified
				&& GPlayerState.bFirstPersonAdsVerified
				&& GPlayerState.bThirdPersonAdsVerified
				&& GPlayerState.bPilotSeatedVerified;
			const bool bAllPassed = bShotsOk && bMfdsOk && bModesOk && GPlayerState.bNearClipOk;

			TSharedRef<FJsonObject> RootObj = MakeShared<FJsonObject>();
			RootObj->SetStringField(TEXT("schema"), TEXT("spacegame_player_live_report_v1"));
			RootObj->SetStringField(TEXT("site_id"), GPlayerState.SiteAssetId);
			RootObj->SetNumberField(TEXT("near_clip_plane_cm"), static_cast<double>(GPlayerState.NearClipPlaneCm));
			RootObj->SetBoolField(TEXT("near_clip_ok"), GPlayerState.bNearClipOk);
			RootObj->SetNumberField(TEXT("exposure_ev"), static_cast<double>(TargetGoldenAfternoonEV));
			RootObj->SetNumberField(TEXT("shots_captured"), GPlayerState.ShotsCaptured);
			RootObj->SetNumberField(TEXT("shots_expected"), PlayerShotTotal);
			RootObj->SetNumberField(TEXT("wyvern_mfd_count"), GPlayerState.WyvernMfdCount);
			RootObj->SetBoolField(TEXT("first_person_verified"), GPlayerState.bFirstPersonVerified);
			RootObj->SetBoolField(TEXT("first_person_ads_verified"), GPlayerState.bFirstPersonAdsVerified);
			RootObj->SetBoolField(TEXT("third_person_ads_verified"), GPlayerState.bThirdPersonAdsVerified);
			RootObj->SetBoolField(TEXT("pilot_seated_verified"), GPlayerState.bPilotSeatedVerified);
			RootObj->SetBoolField(TEXT("all_passed"), bAllPassed);

			TArray<TSharedPtr<FJsonValue>> ShotsJson;
			ShotsJson.Reserve(GPlayerState.Metrics.Num());
			for (const FPlayerShotMetric& Entry : GPlayerState.Metrics)
			{
				TSharedRef<FJsonObject> ShotObj = MakeShared<FJsonObject>();
				ShotObj->SetStringField(TEXT("file"), Entry.FileName);
				ShotObj->SetStringField(TEXT("label"), Entry.Label);
				ShotObj->SetBoolField(TEXT("ok"), Entry.bOk);
				ShotObj->SetBoolField(TEXT("third_person"), Entry.bThirdPerson);
				ShotObj->SetBoolField(TEXT("aiming"), Entry.bAiming);
				ShotObj->SetBoolField(TEXT("seated_in_ship"), Entry.bSeatedInShip);
				ShotObj->SetStringField(TEXT("held_item"), Entry.HeldItem);
				ShotObj->SetNumberField(TEXT("pitch_deg"), Entry.PitchDeg);
				ShotObj->SetNumberField(TEXT("view_blend_alpha"), Entry.ViewBlendAlpha);
				ShotObj->SetNumberField(TEXT("boom_cm"), Entry.BoomCm);
				ShotObj->SetNumberField(TEXT("fps"), Entry.Fps);
				ShotObj->SetNumberField(TEXT("avg_ms"), Entry.AvgMs);
				ShotObj->SetNumberField(TEXT("game_ms"), Entry.GameMs);
				ShotObj->SetNumberField(TEXT("render_ms"), Entry.RenderMs);
				ShotObj->SetNumberField(TEXT("gpu_ms"), Entry.GpuMs);
				ShotsJson.Add(MakeShared<FJsonValueObject>(ShotObj));
			}
			RootObj->SetArrayField(TEXT("shots"), ShotsJson);

			FString OutJson;
			TSharedRef<TJsonWriter<>> JsonWriter = TJsonWriterFactory<>::Create(&OutJson);
			FJsonSerializer::Serialize(RootObj, JsonWriter);

			const FString OutDir = Ctx.ShotDir.IsEmpty() ? ShotDirectory() : Ctx.ShotDir;
			const FString PrimaryReportPath = OutDir / TEXT("player_live_report.json");
			IFileManager::Get().MakeDirectory(*OutDir, true);
			FFileHelper::SaveStringToFile(OutJson, *PrimaryReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			const FString ReportsDir = FPaths::ProjectSavedDir() / TEXT("Reports");
			const FString MirrorReportPath = ReportsDir / TEXT("player_live_report.json");
			IFileManager::Get().MakeDirectory(*ReportsDir, true);
			FFileHelper::SaveStringToFile(OutJson, *MirrorReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			UE_LOG(LogSpacePlayerShowcase, Display,
				TEXT("[player_live] report %s | shots=%d/%d near_clip=%.2fcm mfds=%d 1p=%d 1p_ads=%d 3p_ads=%d cockpit=%d passed=%d"),
				*PrimaryReportPath,
				GPlayerState.ShotsCaptured,
				PlayerShotTotal,
				GPlayerState.NearClipPlaneCm,
				GPlayerState.WyvernMfdCount,
				GPlayerState.bFirstPersonVerified ? 1 : 0,
				GPlayerState.bFirstPersonAdsVerified ? 1 : 0,
				GPlayerState.bThirdPersonAdsVerified ? 1 : 0,
				GPlayerState.bPilotSeatedVerified ? 1 : 0,
				bAllPassed ? 1 : 0);

			if (!bAllPassed)
			{
				++Ctx.TestFailures;
			}
		}

		static void InitializeShowcase(FSpaceKitShowcaseContext& Ctx)
		{
			GPlayerState.bInitialized = true;
			GPlayerState.bDone = false;
			GPlayerState.bCleanedUp = false;
			GPlayerState.ShotIdx = 0;
			GPlayerState.SubPhase = 0;
			GPlayerState.SubClock = 0.0;
			GPlayerState.ShotsCaptured = 0;
			GPlayerState.Metrics.Reset();

			GPlayerState.NearClipPlaneCm = ReadConfiguredNearClipPlaneCm();
			GPlayerState.bNearClipOk = (GPlayerState.NearClipPlaneCm > 0.0f && GPlayerState.NearClipPlaneCm <= 3.0f);

			GPlayerState.Shots = {
				{
					TEXT("player_live_1.png"),
					TEXT("1st-Person True-Body & Rifle Low-Ready (-18 deg pitch, grounded 1P shadow, zero clip)"),
					EPlayerShotMode::FirstPersonLowReady,
					-18.0,
					26.0,
					-132.0,
				},
				{
					TEXT("player_live_2.png"),
					TEXT("1st-Person Rifle ADS Sightline (reflex optic alignment & forward handguard left-hand IK)"),
					EPlayerShotMode::FirstPersonRifleAds,
					0.0,
					24.0,
					-58.0,
				},
				{
					TEXT("player_live_3.png"),
					TEXT("3rd-Person Over-the-Shoulder Rifle ADS (damped 3P ADS spring arm & full MetaHuman body)"),
					EPlayerShotMode::ThirdPersonOtsRifleAds,
					-3.0,
					24.0,
					-126.0,
				},
				{
					TEXT("player_live_4.png"),
					TEXT("1st-Person Seated Playable MetaHuman Pilot Inside Wyvern V7 Cockpit (HOTAS + twin cyan MFDs)"),
					EPlayerShotMode::FirstPersonWyvernCockpit,
					0.0,
					22.0,
					-48.0,
				},
			};

			if (!Ctx.World || !Ctx.Planet)
			{
				UE_LOG(LogSpacePlayerShowcase, Error, TEXT("[player_live] missing World or Planet: FAILED"));
				++Ctx.TestFailures;
				GPlayerState.bDone = true;
				return;
			}

			EnsurePlayerArmedInventory(Ctx.World);

			// Spawn Port Meridian (meridian_v2 preferred, meridian fallback) on gentle micro-graded terrain on Arden.
			const bool bUseMeridianV2 = ASpaceSite::Exists(TEXT("meridian_v2"));
			GPlayerState.SiteAssetId = bUseMeridianV2 ? TEXT("meridian_v2") : TEXT("meridian");

			if (!FindGentleMeridianGround(Ctx.Planet->Terrain(), GPlayerState.SiteDir, GPlayerState.SiteNorth))
			{
				const FVector SafeUp = Ctx.AnchorUp.IsNearlyZero() ? FVector::UpVector : Ctx.AnchorUp.GetSafeNormal();
				const FVector SafeNorth = Ctx.AnchorNorth.IsNearlyZero() ? FVector::ForwardVector : Ctx.AnchorNorth.GetSafeNormal();
				GPlayerState.SiteDir = planet::normalized(planet::Vec3d(SafeUp.X, -SafeUp.Y, SafeUp.Z));
				GPlayerState.SiteNorth = planet::normalized(planet::Vec3d(SafeNorth.X, -SafeNorth.Y, SafeNorth.Z));
			}

			TArray<planet::TerrainModel::SitePadPatch> MicroPatches;
			double OuterBoundR = bUseMeridianV2 ? 600.0 : 240.0;
			ASpaceSite::BuildMicroGradePatchesFromReport(GPlayerState.SiteAssetId, MicroPatches, OuterBoundR, 14.0);
			const double SiteAltM = !MicroPatches.IsEmpty()
				? Ctx.Planet->AddMicroGradedSite(GPlayerState.SiteDir, GPlayerState.SiteNorth, OuterBoundR, MicroPatches)
				: (Ctx.Planet->Terrain().heightAt(GPlayerState.SiteDir) + 4.0);

			const double PlanetRadiusM = Ctx.Planet->Terrain().radiusM();
			const FVector SitePosCm = PlanetUnreal::Position(GPlayerState.SiteDir * (PlanetRadiusM + SiteAltM));
			const FRotator SiteRot = FRotationMatrix::MakeFromZX(
				PlanetUnreal::Direction(GPlayerState.SiteDir),
				PlanetUnreal::Direction(GPlayerState.SiteNorth)).Rotator();

			FActorSpawnParameters SiteSpawnParams;
			SiteSpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* MeridianSite = Ctx.World->SpawnActor<ASpaceSite>(SitePosCm, SiteRot, SiteSpawnParams);
			if (!MeridianSite || !MeridianSite->Build(GPlayerState.SiteAssetId, FSpaceSystem::Meridian, TEXT("PORT MERIDIAN")))
			{
				UE_LOG(LogSpacePlayerShowcase, Error, TEXT("[player_live] failed building Port Meridian (%s): FAILED"), *GPlayerState.SiteAssetId);
				if (MeridianSite)
				{
					MeridianSite->Destroy();
				}
				++Ctx.TestFailures;
				GPlayerState.bDone = true;
				return;
			}
			MeridianSite->RegisterPlanetClearings(Ctx.Planet);
			MeridianSite->SetSiteTimeOfDayHours(16.5);
			GPlayerState.Site = MeridianSite;
			Ctx.ArdenStreamedActors.Add(MeridianSite);

			// Resolve a guaranteed flat, open concrete starport apron pad (prefer diplomatic courier berth pad_2).
			const TArray<ASpaceShip::FPad>& SitePads = MeridianSite->Pads();
			if (SitePads.Num() > 1)
			{
				GPlayerState.ApronPad = SitePads[1];
			}
			else if (!SitePads.IsEmpty())
			{
				GPlayerState.ApronPad = SitePads[0];
			}
			else
			{
				GPlayerState.ApronPad.Place = FSpaceSystem::Meridian;
				GPlayerState.ApronPad.Name = TEXT("PORT MERIDIAN APRON");
				GPlayerState.ApronPad.CentreCm = MeridianSite->ToWorld(FVector(0.0, 0.0, 0.1));
				GPlayerState.ApronPad.Nose = MeridianSite->GetActorForwardVector().GetSafeNormal();
				GPlayerState.ApronPad.Up = MeridianSite->GetActorUpVector().GetSafeNormal();
				GPlayerState.ApronPad.SizeM = 48.0;
				GPlayerState.ApronPad.ClearM = 200.0;
			}

			GPlayerState.ApronUp = GPlayerState.ApronPad.Up.GetSafeNormal(UE_SMALL_NUMBER, MeridianSite->GetActorUpVector());
			const FVector RawPadNose = GPlayerState.ApronPad.Nose - GPlayerState.ApronUp * FVector::DotProduct(GPlayerState.ApronPad.Nose, GPlayerState.ApronUp);
			GPlayerState.ApronFacing = RawPadNose.GetSafeNormal(UE_SMALL_NUMBER, MeridianSite->GetActorForwardVector());

			// Hide default game ship during on-foot shots so the concrete apron backdrop stays spotless.
			if (Ctx.Ship)
			{
				GPlayerState.HiddenDefaultShip = Ctx.Ship;
				GPlayerState.bDefaultShipWasHidden = Ctx.Ship->IsHidden();
				GPlayerState.bDefaultShipHadCollision = Ctx.Ship->GetActorEnableCollision();
				Ctx.Ship->SetActorHiddenInGame(true);
				Ctx.Ship->SetActorEnableCollision(false);
			}

			// Use the real playable ASpaceCharacter (or spawn one if GameMode has not spawned Walker yet).
			ASpaceCharacter* PlayableChar = Ctx.Walker;
			if (!PlayableChar)
			{
				FActorSpawnParameters CharParams;
				CharParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				PlayableChar = Ctx.World->SpawnActor<ASpaceCharacter>(
					GPlayerState.ApronPad.CentreCm + GPlayerState.ApronUp * 120.0,
					FRotationMatrix::MakeFromXZ(GPlayerState.ApronFacing, GPlayerState.ApronUp).Rotator(),
					CharParams);
				GPlayerState.bOwnedPlayerChar = (PlayableChar != nullptr);
			}
			if (!PlayableChar)
			{
				UE_LOG(LogSpacePlayerShowcase, Error, TEXT("[player_live] failed resolving playable ASpaceCharacter: FAILED"));
				++Ctx.TestFailures;
				GPlayerState.bDone = true;
				return;
			}
			GPlayerState.PlayerChar = PlayableChar;
			PlayableChar->EnsureBodyBuilt();
			PlayableChar->SetActorHiddenInGame(false);
			PlayableChar->SetActorEnableCollision(true);
			PlayableChar->OrbitRad = 0.0;

			TraceApronSurfaceCm(
				Ctx.World,
				GPlayerState.ApronPad.CentreCm,
				GPlayerState.ApronUp,
				PlayableChar,
				Ctx.Ship,
				GPlayerState.ApronFloorCm);

			PlayableChar->PlaceOnFloor(Ctx.Planet, GPlayerState.ApronFloorCm, GPlayerState.ApronFacing);

			if (APlayerController* PC = Ctx.World->GetFirstPlayerController())
			{
				PC->Possess(PlayableChar);
				PC->SetViewTarget(PlayableChar);
				if (PC->GetHUD())
				{
					PC->GetHUD()->bShowHUD = false;
				}
			}

			ApplyGoldenAfternoonExposure(Ctx.World, Ctx.SkyLight);
			SyncViewContext(Ctx, PlayableChar->EyePositionM());

			UE_LOG(LogSpacePlayerShowcase, Display,
				TEXT("[player_live] initialized on %s pad '%s' | near_clip=%.2fcm ev=%.1f"),
				*GPlayerState.SiteAssetId,
				*GPlayerState.ApronPad.Name,
				GPlayerState.NearClipPlaneCm,
				TargetGoldenAfternoonEV);
		}

		static void DriveOnFootShotCommands(ASpaceCharacter* CharPtr, const FPlayerShotSpec& Shot)
		{
			if (!CharPtr)
			{
				return;
			}
			ASpaceCharacter::FCommands Cmd;
			if (CharPtr->Held() != ESpaceItem::Rifle)
			{
				Cmd.Select = static_cast<int32>(ESpaceItem::Rifle);
			}
			Cmd.bAim = (Shot.Mode == EPlayerShotMode::FirstPersonRifleAds)
				|| (Shot.Mode == EPlayerShotMode::ThirdPersonOtsRifleAds);

			const double TargetPitchRad = FMath::DegreesToRadians(Shot.TargetPitchDeg);
			const double PitchErrorRad = TargetPitchRad - CharPtr->LookPitchRad();
			Cmd.PitchRad = FMath::Clamp(PitchErrorRad, -0.35, 0.35);
			CharPtr->Script = Cmd;
		}

		static void StageCurrentShot(FSpaceKitShowcaseContext& Ctx, const FPlayerShotSpec& Shot)
		{
			ASpaceCharacter* CharPtr = GPlayerState.PlayerChar.Get();
			APlayerController* PC = Ctx.World ? Ctx.World->GetFirstPlayerController() : nullptr;
			if (!CharPtr)
			{
				return;
			}

			ApplyGoldenAfternoonExposure(Ctx.World, Ctx.SkyLight);

			if (Shot.Mode == EPlayerShotMode::FirstPersonWyvernCockpit)
			{
				// Spawn parked Wyvern V7 on Port Meridian concrete starport apron with glowing cyan 3D cockpit MFDs.
				if (!GPlayerState.StagedWyvern.IsValid())
				{
					FActorSpawnParameters ShipParams;
					ShipParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					const FRotator PadRot = FRotationMatrix::MakeFromXZ(GPlayerState.ApronFacing, GPlayerState.ApronUp).Rotator();
					ASpaceShip* Wyvern = Ctx.World->SpawnActor<ASpaceShip>(GPlayerState.ApronPad.CentreCm, PadRot, ShipParams);
					if (Wyvern)
					{
						Wyvern->SetClass(TEXT("wyvern_v7"));
						Wyvern->AddPad(GPlayerState.ApronPad);
						Wyvern->ParkOnPad(Ctx.Planet, GPlayerState.ApronPad);
						Wyvern->SnapParts(1.0, 0.0);
						Wyvern->SetPowerPlantOnline(true);
						Wyvern->SetEnginesOnline(true);
						Wyvern->SetShieldsOnline(true);
						Wyvern->SetWeaponsOnline(true);
						Wyvern->SetPowerTriangle(2, 2, 2);
						Wyvern->BoostShieldFace(0);
						Wyvern->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);
						Wyvern->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
						Wyvern->RebuildShipSmartObjects();
						Wyvern->RefreshShipSmartObjectTransforms();
						Wyvern->BuildCockpitMfds();
						for (int32 MfdIdx = 0; MfdIdx < Wyvern->CockpitMfdCount(); ++MfdIdx)
						{
							if (USpaceDiegeticScreenComponent* MfdComp = Wyvern->CockpitMfd(MfdIdx))
							{
								MfdComp->SetPowered(true);
								MfdComp->SetFocused(true);
							}
						}
						GPlayerState.WyvernMfdCount = Wyvern->CockpitMfdCount();
						GPlayerState.StagedWyvern = Wyvern;
					}
				}

				if (ASpaceShip* Wyvern = GPlayerState.StagedWyvern.Get())
				{
					CharPtr->Script.Reset();
					CharPtr->SetShip(Wyvern);
					if (!Wyvern->HasPilot())
					{
						Wyvern->SeatPilot(CharPtr);
					}
					// Ensure Walker's MetaHuman head/grooms (bOwnerNoSee=true) stay hidden from Wyvern's 1P Eye camera while casting shadow.
					CharPtr->SetOwner(Wyvern);
					CharPtr->SetFirstPerson(true);

					if (PC)
					{
						PC->Possess(Wyvern);
						PC->SetViewTarget(Wyvern);
					}
					GPlayerState.bCockpitLookApplied = false;
					ASpaceShip::FCommands ShipCmd;
					ShipCmd.bLook = true;
					Wyvern->Script = ShipCmd;

					const planet::Vec3d CockpitEyeM = Wyvern->EyePositionM();
					SyncViewContext(Ctx, CockpitEyeM);
					UpdateGoldenSun(
						Ctx,
						PlanetUnreal::Position(CockpitEyeM),
						Wyvern->GetActorForwardVector(),
						Wyvern->GetActorUpVector(),
						Shot.SunElevDeg,
						Shot.SunAzimuthOffsetDeg);
				}
			}
			else
			{
				// On-foot Port Meridian concrete starport apron shots (1P Low-Ready, 1P Rifle ADS, 3P OTS Rifle ADS).
				if (ASpaceShip* Wyvern = GPlayerState.StagedWyvern.Get())
				{
					if (Wyvern->HasPilot())
					{
						Wyvern->UnseatPilot();
					}
					Wyvern->SetActorHiddenInGame(true);
					Wyvern->SetActorEnableCollision(false);
				}

				CharPtr->SetActorHiddenInGame(false);
				CharPtr->SetActorEnableCollision(true);
				CharPtr->OrbitRad = 0.0;

				const bool bWantFirstPerson = (Shot.Mode != EPlayerShotMode::ThirdPersonOtsRifleAds);
				CharPtr->SetFirstPerson(bWantFirstPerson);

				if (GPlayerState.ShotIdx == 0)
				{
					TraceApronSurfaceCm(
						Ctx.World,
						GPlayerState.ApronPad.CentreCm,
						GPlayerState.ApronUp,
						CharPtr,
						Ctx.Ship,
						GPlayerState.ApronFloorCm);
					CharPtr->PlaceOnFloor(Ctx.Planet, GPlayerState.ApronFloorCm, GPlayerState.ApronFacing);
				}
				else
				{
					CharPtr->FaceAlong(GPlayerState.ApronFacing);
				}

				if (PC)
				{
					CharPtr->SetOwner(PC);
					PC->Possess(CharPtr);
					PC->SetViewTarget(CharPtr);
				}

				DriveOnFootShotCommands(CharPtr, Shot);

				const planet::Vec3d CharEyeM = CharPtr->EyePositionM();
				SyncViewContext(Ctx, CharEyeM);
				UpdateGoldenSun(
					Ctx,
					PlanetUnreal::Position(CharEyeM),
					GPlayerState.ApronFacing,
					GPlayerState.ApronUp,
					Shot.SunElevDeg,
					Shot.SunAzimuthOffsetDeg);
			}
		}

		static void FinishShowcase(FSpaceKitShowcaseContext& Ctx)
		{
			GPlayerState.bDone = true;
			WriteReportJson(Ctx);
			Cleanup(Ctx);
			UE_LOG(LogSpacePlayerShowcase, Display,
				TEXT("[player_live] summary captured=%d/%d failures=%d"),
				GPlayerState.ShotsCaptured,
				PlayerShotTotal,
				Ctx.TestFailures);
			UE_LOG(LogTemp, Display, TEXT("[player_live] done"));
			FPlatformMisc::RequestExit(false);
		}
	} // namespace

	bool IsRequested()
	{
		return FParse::Param(FCommandLine::Get(), TEXT("PlanetPlayerShowcase"));
	}

	FString ShotDirectory()
	{
		FString Dir;
		FParse::Value(FCommandLine::Get(), TEXT("-PlanetShotDir="), Dir, false);
		if (Dir.IsEmpty())
		{
			Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Shots"));
		}
		return Dir;
	}

	int32 ExpectedShotCount()
	{
		return PlayerShotTotal;
	}

	void Reset()
	{
		GPlayerState = FPlayerShowcaseState();
	}

	void Tick(FSpaceKitShowcaseContext& Ctx, const float DeltaSeconds)
	{
		if (GFrameCounter == GPlayerState.LastTickFrame)
		{
			return;
		}
		GPlayerState.LastTickFrame = GFrameCounter;

		if (GPlayerState.bDone)
		{
			return;
		}

		if (!GPlayerState.bInitialized)
		{
			InitializeShowcase(Ctx);
		}

		if (GPlayerState.bDone || !GPlayerState.Site.IsValid() || !GPlayerState.PlayerChar.IsValid() || !Ctx.Planet)
		{
			FinishShowcase(Ctx);
			return;
		}

		if (GPlayerState.ShotIdx >= GPlayerState.Shots.Num())
		{
			FinishShowcase(Ctx);
			return;
		}

		APlayerController* PC = Ctx.World ? Ctx.World->GetFirstPlayerController() : nullptr;
		if (PC && PC->GetHUD())
		{
			PC->GetHUD()->bShowHUD = false;
		}

		const FPlayerShotSpec& Shot = GPlayerState.Shots[GPlayerState.ShotIdx];
		ASpaceCharacter* CharPtr = GPlayerState.PlayerChar.Get();
		GPlayerState.SubClock += static_cast<double>(DeltaSeconds);

		if (GPlayerState.SubPhase == 0)
		{
			StageCurrentShot(Ctx, Shot);

			GPlayerState.SubPhase = 1;
			GPlayerState.SubClock = 0.0;
			GPlayerState.QuietClock = 0.0;
			GPlayerState.bRecapturedSky = false;
			GPlayerState.bLoggedTimeout = false;
			GPlayerState.FrameSum = 0.0;
			GPlayerState.GameSum = 0.0;
			GPlayerState.RenderSum = 0.0;
			GPlayerState.GpuSum = 0.0;
			GPlayerState.FrameCount = 0;
		}
		else if (GPlayerState.SubPhase == 1)
		{
			ApplyGoldenAfternoonExposure(Ctx.World, Ctx.SkyLight);

			bool bPoseReady = false;
			if (Shot.Mode == EPlayerShotMode::FirstPersonWyvernCockpit)
			{
				ASpaceShip* Wyvern = GPlayerState.StagedWyvern.Get();
				if (Wyvern)
				{
					// Let ASpaceShip::Tick() drive TickCockpitMfds() cleanly without double-ticking!
					ASpaceShip::FCommands HoldLookCmd;
					HoldLookCmd.bLook = true;
					if (!Wyvern->IsSeatTransitioning() && !GPlayerState.bCockpitLookApplied)
					{
						HoldLookCmd.Look = FVector2D(0.0, CockpitLookPitchRad);
						GPlayerState.bCockpitLookApplied = true;
					}
					Wyvern->Script = HoldLookCmd;

					if (PC && PC->GetViewTarget() != Wyvern)
					{
						PC->SetViewTarget(Wyvern);
					}
					const planet::Vec3d LiveEyeM = Wyvern->EyePositionM();
					SyncViewContext(Ctx, LiveEyeM);
					UpdateGoldenSun(
						Ctx,
						PlanetUnreal::Position(LiveEyeM),
						Wyvern->GetActorForwardVector(),
						Wyvern->GetActorUpVector(),
						Shot.SunElevDeg,
						Shot.SunAzimuthOffsetDeg);

					bPoseReady = Wyvern->HasPilot()
						&& CharPtr->IsSeatedInShip()
						&& !Wyvern->IsSeatTransitioning()
						&& GPlayerState.bCockpitLookApplied
						&& Wyvern->CockpitMfdCount() >= 2;
				}
			}
			else
			{
				DriveOnFootShotCommands(CharPtr, Shot);
				if (PC && PC->GetViewTarget() != CharPtr)
				{
					PC->SetViewTarget(CharPtr);
				}
				const planet::Vec3d LiveEyeM = CharPtr->EyePositionM();
				SyncViewContext(Ctx, LiveEyeM);
				UpdateGoldenSun(
					Ctx,
					PlanetUnreal::Position(LiveEyeM),
					GPlayerState.ApronFacing,
					GPlayerState.ApronUp,
					Shot.SunElevDeg,
					Shot.SunAzimuthOffsetDeg);

				const bool bPitchSettled = FMath::Abs(FMath::RadiansToDegrees(CharPtr->LookPitchRad()) - Shot.TargetPitchDeg) < 1.5;
				const bool bWeaponReady = (CharPtr->Held() == ESpaceItem::Rifle) && !CharPtr->IsEquipping();
				if (Shot.Mode == EPlayerShotMode::FirstPersonLowReady)
				{
					bPoseReady = !CharPtr->bThirdPerson && CharPtr->ViewBlendAlpha() <= 0.01f && bWeaponReady && !CharPtr->IsAiming() && bPitchSettled;
				}
				else if (Shot.Mode == EPlayerShotMode::FirstPersonRifleAds)
				{
					bPoseReady = !CharPtr->bThirdPerson && CharPtr->ViewBlendAlpha() <= 0.01f && bWeaponReady && CharPtr->IsAiming() && bPitchSettled;
				}
				else
				{
					bPoseReady = CharPtr->bThirdPerson && CharPtr->ViewBlendAlpha() >= 0.99f && bWeaponReady && CharPtr->IsAiming() && bPitchSettled;
				}
			}

			if (!GPlayerState.bRecapturedSky && GPlayerState.SubClock >= 0.6 && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->RecaptureSky();
				GPlayerState.bRecapturedSky = true;
			}

			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GPlayerState.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bReady = GPlayerState.SubClock >= 2.2
				&& bPoseReady
				&& !bCompiling
				&& Ctx.Planet->IsSettled()
				&& Ctx.Planet->NumChunks() > 20;

			if (bReady)
			{
				GPlayerState.QuietClock += static_cast<double>(DeltaSeconds);
				if (GPlayerState.QuietClock > 0.8)
				{
					GPlayerState.FrameSum += FApp::GetDeltaTime();
					GPlayerState.GameSum += FPlatformTime::ToMilliseconds(GGameThreadTime);
					GPlayerState.RenderSum += FPlatformTime::ToMilliseconds(GRenderThreadTime);
					GPlayerState.GpuSum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
					++GPlayerState.FrameCount;
				}
			}
			else
			{
				GPlayerState.QuietClock = 0.0;
				GPlayerState.FrameSum = 0.0;
				GPlayerState.GameSum = 0.0;
				GPlayerState.RenderSum = 0.0;
				GPlayerState.GpuSum = 0.0;
				GPlayerState.FrameCount = 0;
			}

			const bool bTimedOut = GPlayerState.SubClock > 120.0;
			if (bTimedOut && !GPlayerState.bLoggedTimeout)
			{
				GPlayerState.bLoggedTimeout = true;
				UE_LOG(LogSpacePlayerShowcase, Warning,
					TEXT("[player_live] %s: settle cap reached after %.0f s (pose_ready=%d chunks=%d settled=%d)"),
					*Shot.FileName,
					GPlayerState.SubClock,
					bPoseReady ? 1 : 0,
					Ctx.Planet->NumChunks(),
					Ctx.Planet->IsSettled() ? 1 : 0);
			}

			if (GPlayerState.QuietClock >= 2.2 || bTimedOut)
			{
				if (Shot.Mode == EPlayerShotMode::FirstPersonLowReady)
				{
					GPlayerState.bFirstPersonVerified = (!CharPtr->bThirdPerson && CharPtr->Held() == ESpaceItem::Rifle);
				}
				else if (Shot.Mode == EPlayerShotMode::FirstPersonRifleAds)
				{
					GPlayerState.bFirstPersonAdsVerified = (!CharPtr->bThirdPerson && CharPtr->Held() == ESpaceItem::Rifle && CharPtr->IsAiming());
				}
				else if (Shot.Mode == EPlayerShotMode::ThirdPersonOtsRifleAds)
				{
					GPlayerState.bThirdPersonAdsVerified = (CharPtr->bThirdPerson && CharPtr->Held() == ESpaceItem::Rifle && CharPtr->IsAiming());
				}
				else if (Shot.Mode == EPlayerShotMode::FirstPersonWyvernCockpit)
				{
					ASpaceShip* Wyvern = GPlayerState.StagedWyvern.Get();
					GPlayerState.bPilotSeatedVerified = (Wyvern != nullptr && Wyvern->HasPilot() && CharPtr->IsSeatedInShip());
				}

				const FString OutDir = Ctx.ShotDir.IsEmpty() ? ShotDirectory() : Ctx.ShotDir;
				GPlayerState.PendingPath = OutDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*OutDir, true);
				IFileManager::Get().Delete(*GPlayerState.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GPlayerState.PendingPath, false, false);
				GPlayerState.SubPhase = 2;
				GPlayerState.SubClock = 0.0;
			}
		}
		else if (GPlayerState.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GPlayerState.PendingPath) > 0;
			if (!bWritten && GPlayerState.SubClock < 20.0)
			{
				return;
			}

			const double AvgMs = GPlayerState.FrameCount > 0 ? (GPlayerState.FrameSum / GPlayerState.FrameCount) * 1000.0 : 0.0;
			const double Fps = AvgMs > 0.0 ? 1000.0 / AvgMs : 0.0;
			const double GameMs = GPlayerState.FrameCount > 0 ? GPlayerState.GameSum / GPlayerState.FrameCount : 0.0;
			const double RenderMs = GPlayerState.FrameCount > 0 ? GPlayerState.RenderSum / GPlayerState.FrameCount : 0.0;
			const double GpuMs = GPlayerState.FrameCount > 0 ? GPlayerState.GpuSum / GPlayerState.FrameCount : 0.0;

			if (bWritten)
			{
				++GPlayerState.ShotsCaptured;
			}
			else
			{
				++Ctx.TestFailures;
			}

			FPlayerShotMetric Metric;
			Metric.FileName = Shot.FileName;
			Metric.Label = Shot.Label;
			Metric.bOk = bWritten;
			Metric.bThirdPerson = CharPtr->bThirdPerson;
			Metric.bAiming = CharPtr->IsAiming();
			Metric.bSeatedInShip = CharPtr->IsSeatedInShip();
			Metric.HeldItem = HeldItemToString(CharPtr->Held());
			Metric.PitchDeg = FMath::RadiansToDegrees(CharPtr->LookPitchRad());
			Metric.ViewBlendAlpha = static_cast<double>(CharPtr->ViewBlendAlpha());
			Metric.BoomCm = CharPtr->CurrentCameraBoomCm();
			Metric.Fps = Fps;
			Metric.AvgMs = AvgMs;
			Metric.GameMs = GameMs;
			Metric.RenderMs = RenderMs;
			Metric.GpuMs = GpuMs;
			GPlayerState.Metrics.Add(Metric);

			UE_LOG(LogSpacePlayerShowcase, Display,
				TEXT("[player_live] shot %s (%s) | %s | 3p=%d ads=%d seated=%d held=%s pitch=%.1fdeg | %.1f fps (%.1f ms: game %.1f render %.1f gpu %.1f)"),
				*Shot.FileName,
				bWritten ? TEXT("ok") : TEXT("FAILED"),
				*Shot.Label,
				Metric.bThirdPerson ? 1 : 0,
				Metric.bAiming ? 1 : 0,
				Metric.bSeatedInShip ? 1 : 0,
				*Metric.HeldItem,
				Metric.PitchDeg,
				Fps,
				AvgMs,
				GameMs,
				RenderMs,
				GpuMs);

			++GPlayerState.ShotIdx;
			GPlayerState.SubPhase = 0;
			GPlayerState.SubClock = 0.0;
		}
	}
} // namespace SpacePlayerShowcase
