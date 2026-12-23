// Standalone Live UE 5.8.4 Spaceflight, Orbital Vistas, Orbital Stations & V7 Fleet Space Combat Showcase (-PlanetSpaceOpsShowcase).
// Suite #13 — Seam C standalone translation unit (zero edits to SpaceKitTest.cpp / SpaceGameMode.cpp).
//
// Proves the full SPACE half of SpaceGame live in UE 5.8.4 Vulkan SM6: curved sunlit Arden orbital vistas,
// real orbital stations (Highport `station` & Anchorage `anchorage`), in-space Halcyon V7 bridge combat POV
// with 9500-nit 3D Star-Citizen cockpit MFDs & MetaHuman crew, V7 space dogfight & 156 m Bastion V7 capital
// fleet broadside battle with ASpaceRaider + ASpaceEffects laser bolts/plumes/shield flares, hyperspace
// warp star-streak tunnel, and seamless upper-atmosphere re-entry descent over Arden!
//
// Captures 8 live UE 5.8.4 Vulkan SM6 shots (`space_ops_live_1.png` .. `space_ops_live_8.png`),
// writes `space_ops_live_report.json` in ShotDir (+ `Saved/Reports/space_ops_live_report.json`),
// logs `[space_ops_live] shot space_ops_live_i.png (ok) | ...` per shot, and emits `[space_ops_live] done`:
//   1. space_ops_live_1.png : Low Orbit Over Arden — Wyvern V7 In Cruise Flight (65 km sunlit terminator)
//   2. space_ops_live_2.png : Highport Orbital Station Docking Approach (90 km, Wyvern V7 + Shrike V7)
//   3. space_ops_live_3.png : Anchorage Deep-Space Refinery & Halcyon V7 Escort (145 km deep space)
//   4. space_ops_live_4.png : Live In-Space Cockpit Combat HUD POV (Halcyon V7 Bridge + MFDs + Raiders)
//   5. space_ops_live_5.png : Live V7 Space Dogfight (Halcyon V7 + Shrike V7 vs Raiders w/ Bolts & Shield Flares)
//   6. space_ops_live_6.png : Bastion V7 156 m Capital Carrier Fleet Broadside Battle (+ Kestrel V7 & Nightjar V7)
//   7. space_ops_live_7.png : Hyperspace Jump Warp Drive (ASpaceSky Star-Streak Tunnel Warp=0.90)
//   8. space_ops_live_8.png : Seamless Atmospheric Re-Entry Descent Over Arden (12 km alpine mountains & limb)
//
// Coordinator Seam C hook (~12 lines in SpaceKitTest.cpp + SpaceGameMode.cpp env/exposure/sky flags):
//   namespace SpaceSpaceOpsShowcaseDetail { struct FContext { ... }; void Tick(FContext& Ctx, float DeltaSeconds); }
//   if (FParse::Param(FCommandLine::Get(), TEXT("PlanetSpaceOpsShowcase"))) { ... Tick(Ctx, DeltaSeconds); return; }

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#include "PlanetSizes.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/DirectionalLight.h"
#include "Engine/Engine.h"
#include "Engine/PointLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/App.h"
#include "Misc/CommandLine.h"
#include "Misc/FileHelper.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "PlanetActor.h"
#include "PlanetTerrain.h"
#include "PlanetUnreal.h"
#include "RHI.h"
#include "Serialization/JsonSerializer.h"
#include "Serialization/JsonWriter.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif
#include "SpaceAnimInstance.h"
#include "SpaceBattle.h"
#include "SpaceCharacter.h"
#include "SpaceDiegeticScreen.h"
#include "SpaceEffects.h"
#include "SpaceFactions.h"
#include "SpaceNpcSchedule.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"
#include "SpaceSite.h"
#include "SpaceSky.h"
#include "SpaceSystem.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceSpaceOpsShowcase, Display, All);

namespace SpaceSpaceOpsShowcaseDetail
{
#ifndef SPACE_SPACE_OPS_SHOWCASE_CONTEXT_DEFINED
#define SPACE_SPACE_OPS_SHOWCASE_CONTEXT_DEFINED
	struct FContext
	{
		UWorld* World = nullptr;
		APlayerController* PC = nullptr;
		ASpaceSite* ActiveSite = nullptr;
		ASpaceShip* ActiveShip = nullptr;
		int32 Step = 0;
		float Elapsed = 0.0f;
		bool bDone = false;
	};
#endif

#ifndef SPACE_SPACE_OPS_SHOWCASE_TELEMETRY_DEFINED
#define SPACE_SPACE_OPS_SHOWCASE_TELEMETRY_DEFINED
	struct FTelemetry
	{
		int32 ShotsCaptured = 0;
		int32 ExpectedShots = 8;
		TArray<FString> ShipsTested;
		int32 StationsSpawned = 0;
		int32 RaidersSpawned = 0;
		int32 TurretsFired = 0;
		int32 BoltsRendered = 0;
		int32 ShieldFlaresTriggered = 0;
		int32 MfdCount = 0;
		int32 CrewSpawned = 0;
		bool bWarpTunnelVerified = false;
		bool bReentryVerified = false;
		int32 Failures = 0;
		TArray<FString> ShotFiles;
		TArray<FString> ShotLabels;
		TArray<FString> ShotStatuses;
	};
#endif

	static constexpr int32 ExpectedShotTotal = 8;

	static const TCHAR* GShotFileNames[ExpectedShotTotal] = {
		TEXT("space_ops_live_1.png"),
		TEXT("space_ops_live_2.png"),
		TEXT("space_ops_live_3.png"),
		TEXT("space_ops_live_4.png"),
		TEXT("space_ops_live_5.png"),
		TEXT("space_ops_live_6.png"),
		TEXT("space_ops_live_7.png"),
		TEXT("space_ops_live_8.png"),
	};

	static const TCHAR* GShotLabels[ExpectedShotTotal] = {
		TEXT("Low Orbit Over Arden: Wyvern V7 In Cruise Flight (46 km Sunlit Terminator & Limb)"),
		TEXT("Highport Orbital Station Docking Approach (90 km Orbit, Wyvern V7 & Shrike V7 Inbound)"),
		TEXT("Anchorage Deep-Space Refinery & Halcyon V7 Corvette Escort (145 km Deep Space)"),
		TEXT("Live In-Space Cockpit Combat HUD POV (Halcyon V7 Bridge, 3D MFDs & Incoming Raiders)"),
		TEXT("Live V7 Space Dogfight (Halcyon V7 & Shrike V7 vs Raiders w/ Railgun Bolts & Shield Flares)"),
		TEXT("Bastion V7 156 m Capital Carrier Fleet Broadside Battle (+ Kestrel V7 & Nightjar V7)"),
		TEXT("Hyperspace Jump Warp Drive (Wyvern V7 Inside Radial Star-Streak Warp Tunnel)"),
		TEXT("Seamless Atmospheric Re-Entry Descent Over Arden (2.4 km Alpine Mountain Crest & Clouds)"),
	};

	int32 ShotCount()
	{
		return ExpectedShotTotal;
	}

	const TCHAR* ShotFileName(const int32 Index)
	{
		return (Index >= 0 && Index < ExpectedShotTotal) ? GShotFileNames[Index] : TEXT("");
	}

	const TCHAR* ShotLabel(const int32 Index)
	{
		return (Index >= 0 && Index < ExpectedShotTotal) ? GShotLabels[Index] : TEXT("");
	}

	bool ValidateTelemetry(const FTelemetry& T, TArray<FString>& OutErrors)
	{
		OutErrors.Reset();

		if (T.ExpectedShots != ExpectedShotTotal)
		{
			OutErrors.Add(FString::Printf(
				TEXT("expected_shots must equal %d (got %d)"), ExpectedShotTotal, T.ExpectedShots));
		}
		if (T.ShotsCaptured != ExpectedShotTotal)
		{
			OutErrors.Add(FString::Printf(
				TEXT("shots_captured must equal %d (got %d)"), ExpectedShotTotal, T.ShotsCaptured));
		}
		if (T.ShipsTested.Num() < 5)
		{
			OutErrors.Add(FString::Printf(
				TEXT("ships_tested must cover at least 5 V7 ship classes (got %d)"), T.ShipsTested.Num()));
		}
		if (T.RaidersSpawned <= 0)
		{
			OutErrors.Add(FString::Printf(TEXT("raiders_spawned must be > 0 (got %d)"), T.RaidersSpawned));
		}
		if (T.TurretsFired <= 0)
		{
			OutErrors.Add(FString::Printf(TEXT("turrets_fired must be > 0 (got %d)"), T.TurretsFired));
		}
		if (T.MfdCount <= 0)
		{
			OutErrors.Add(FString::Printf(TEXT("mfd_count must be > 0 (got %d)"), T.MfdCount));
		}
		if (T.CrewSpawned <= 0)
		{
			OutErrors.Add(FString::Printf(TEXT("crew_spawned must be > 0 (got %d)"), T.CrewSpawned));
		}
		if (!T.bWarpTunnelVerified)
		{
			OutErrors.Add(TEXT("warp_tunnel_verified must be true"));
		}
		if (!T.bReentryVerified)
		{
			OutErrors.Add(TEXT("reentry_verified must be true"));
		}
		if (T.Failures != 0)
		{
			OutErrors.Add(FString::Printf(TEXT("failures must equal 0 (got %d)"), T.Failures));
		}
		return OutErrors.IsEmpty();
	}

	FString BuildTelemetryJson(const FTelemetry& T)
	{
		TArray<FString> ValidationErrors;
		const bool bAllOk = ValidateTelemetry(T, ValidationErrors);

		TSharedRef<FJsonObject> RootObj = MakeShared<FJsonObject>();
		RootObj->SetStringField(TEXT("schema"), TEXT("spacegame_space_ops_live_report_v1"));
		RootObj->SetBoolField(TEXT("all_ok"), bAllOk);
		RootObj->SetBoolField(TEXT("passed"), bAllOk);
		RootObj->SetNumberField(TEXT("shots_captured"), T.ShotsCaptured);
		RootObj->SetNumberField(TEXT("expected_shots"), T.ExpectedShots);

		TArray<TSharedPtr<FJsonValue>> ShipsArr;
		ShipsArr.Reserve(T.ShipsTested.Num());
		for (const FString& ShipId : T.ShipsTested)
		{
			ShipsArr.Add(MakeShared<FJsonValueString>(ShipId));
		}
		RootObj->SetArrayField(TEXT("ships_tested"), ShipsArr);
		RootObj->SetNumberField(TEXT("ships_tested_count"), T.ShipsTested.Num());
		RootObj->SetNumberField(TEXT("stations_spawned"), T.StationsSpawned);
		RootObj->SetNumberField(TEXT("raiders_spawned"), T.RaidersSpawned);
		RootObj->SetNumberField(TEXT("turrets_fired"), T.TurretsFired);
		RootObj->SetNumberField(TEXT("bolts_rendered"), T.BoltsRendered);
		RootObj->SetNumberField(TEXT("shield_flares_triggered"), T.ShieldFlaresTriggered);
		RootObj->SetNumberField(TEXT("mfd_count"), T.MfdCount);
		RootObj->SetNumberField(TEXT("crew_spawned"), T.CrewSpawned);
		RootObj->SetBoolField(TEXT("warp_tunnel_verified"), T.bWarpTunnelVerified);
		RootObj->SetBoolField(TEXT("reentry_verified"), T.bReentryVerified);
		RootObj->SetNumberField(TEXT("failures"), T.Failures);

		TArray<TSharedPtr<FJsonValue>> ShotsArr;
		const int32 NumList = FMath::Max(T.ShotFiles.Num(), T.ShotLabels.Num());
		ShotsArr.Reserve(NumList);
		for (int32 Idx = 0; Idx < NumList; ++Idx)
		{
			TSharedRef<FJsonObject> Entry = MakeShared<FJsonObject>();
			Entry->SetNumberField(TEXT("index"), Idx + 1);
			Entry->SetStringField(TEXT("file"), T.ShotFiles.IsValidIndex(Idx) ? T.ShotFiles[Idx] : FString());
			Entry->SetStringField(TEXT("label"), T.ShotLabels.IsValidIndex(Idx) ? T.ShotLabels[Idx] : FString());
			Entry->SetStringField(TEXT("status"), T.ShotStatuses.IsValidIndex(Idx) ? T.ShotStatuses[Idx] : TEXT("unknown"));
			ShotsArr.Add(MakeShared<FJsonValueObject>(Entry));
		}
		RootObj->SetArrayField(TEXT("shots"), ShotsArr);

		TArray<TSharedPtr<FJsonValue>> ErrArr;
		for (const FString& Err : ValidationErrors)
		{
			ErrArr.Add(MakeShared<FJsonValueString>(Err));
		}
		RootObj->SetArrayField(TEXT("errors"), ErrArr);

		FString OutJson;
		TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&OutJson);
		FJsonSerializer::Serialize(RootObj, Writer);
		return OutJson;
	}

	namespace
	{
		enum class ESpaceOpsDomain : uint8
		{
			LowOrbitWyvernCruise = 0,
			HighportStationApproach,
			AnchorageRefineryEscort,
			HalcyonOrbitalBridgeHud,
			OrbitalV7Dogfight,
			BastionFleetBroadside,
			HyperspaceWarpTunnel,
			AtmosphericReentryDescent,
			HighportCapitalHangarInterior,
			HighportGalleriaConcourseInterior,
		};

		struct FSpaceOpsShotSpec
		{
			FString FileName;
			FString Label;
			ESpaceOpsDomain Domain = ESpaceOpsDomain::LowOrbitWyvernCruise;
			double AltitudeM = 65000.0;
			double SunGrazingAngleDeg = 46.0;
			float FovDeg = 48.f;
			double StarShow = 1.0;
			double WarpAmount = 0.0;
			float ExposureEV = 10.8f;
			float SkyLightIntensity = 0.24f;
			bool bIndoorCockpit = false;
			bool bReentryShot = false;
		};

		struct FOrbitalBasis
		{
			FVector OriginCm = FVector::ZeroVector;
			FVector Up = FVector::UpVector;       // Outward from Arden center
			FVector SunHoriz = FVector::ForwardVector; // Toward sun along horizon
			FVector East = FVector::RightVector;  // Orthogonal horizontal tangent
			FVector ToSun = FVector::ForwardVector;
		};

		struct FPlumeShipRecord
		{
			TWeakObjectPtr<ASpaceShip> Ship;
			double PlumeLevel = 0.85;
			FLinearColor PlumeColor = FLinearColor(0.28f, 0.72f, 1.0f);
		};

		struct FPlumeRaiderRecord
		{
			TWeakObjectPtr<ASpaceRaider> Raider;
			double PlumeLevel = 0.85;
			FLinearColor PlumeColor = FLinearColor(1.0f, 0.36f, 0.14f);
		};

		struct FBoltRecord
		{
			FVector AtCm = FVector::ZeroVector;
			FVector WayCm = FVector::ForwardVector;
			double Scale = 1.3;
			FLinearColor Color = FLinearColor(1.0f, 0.72f, 0.22f);
		};

		struct FGlintRecord
		{
			FVector AtCm = FVector::ZeroVector;
			double SizeCm = 420.0;
			FLinearColor Color = FLinearColor(0.55f, 0.90f, 1.0f);
			double Power = 3.2;
		};

		struct FTurretFireRecord
		{
			TWeakObjectPtr<ASpaceShip> Ship;
			int32 TurretIndex = 0;
			double YawDeg = 0.0;
			double PitchDeg = 0.0;
			bool bFireOnCapture = false;
		};

		struct FShieldImpactRecord
		{
			TWeakObjectPtr<ASpaceRaider> TargetRaider;
			FVector HitWorldCm = FVector::ZeroVector;
			double Strength = 1.0;
			bool bSpawnBurst = true;
		};

		struct FSpaceOpsShowcaseState
		{
			bool bInitialized = false;
			uint64 LastTickFrame = MAX_uint64;
			FString ShotDir;

			TWeakObjectPtr<APlanetActor> ArdenPlanet;
			TWeakObjectPtr<ACameraActor> ShowcaseCamera;
			bool bOwnedCamera = false;
			TWeakObjectPtr<ASpaceCharacter> HiddenWalker;
			TWeakObjectPtr<ASpaceShip> HiddenPlayerShip;
			TWeakObjectPtr<ASpaceBattle> SceneBattle;
			TWeakObjectPtr<ASkyLight> SceneSkyLight;
			TWeakObjectPtr<ADirectionalLight> SceneSunLight;
			TWeakObjectPtr<ASpaceSky> SceneSpaceSky;

			FVector BaseToSunWorld = FVector(0.55, 0.25, 0.80);

			TArray<TWeakObjectPtr<ASpaceSite>> StagedStations;
			TArray<TWeakObjectPtr<ASpaceShip>> StagedShips;
			TArray<TWeakObjectPtr<ASpaceRaider>> StagedRaiders;
			TArray<TWeakObjectPtr<ASpaceNpc>> StagedCrew;
			TArray<TWeakObjectPtr<APointLight>> StagedLights;

			TArray<FPlumeShipRecord> ActiveShipPlumes;
			TArray<FPlumeRaiderRecord> ActiveRaiderPlumes;
			TArray<FBoltRecord> ActiveBolts;
			TArray<FGlintRecord> ActiveGlints;
			TArray<FTurretFireRecord> ActiveTurrets;
			TArray<FShieldImpactRecord> ActiveShieldImpacts;
			TWeakObjectPtr<ASpaceShip> ActiveMfdShip;
			FVector ActiveWarpAhead = FVector::ForwardVector;

			TArray<FSpaceOpsShotSpec> Shots;
			int32 ShotIdx = 0;
			int32 SubPhase = 0; // 0 = stage, 1 = settle & emit per-frame VFX/MFDs, 2 = await PNG write
			double SubClock = 0.0;
			double QuietClock = 0.0;
			bool bRecapturedSky = false;
			bool bLoggedTimeout = false;
			FString PendingPath;

			float SavedExposureMinEV = 12.6f;
			float SavedExposureMaxEV = 20.0f;
			bool bSavedOverrideMaxEV = false;
			bool bCapturedSavedExposure = false;
			float SavedSkyIntensity = 1.7f;
			bool bCapturedSavedSky = false;
			FRotator SavedSunRotation = FRotator::ZeroRotator;
			float SavedSunIntensity = 100000.0f;
			bool bCapturedSavedSun = false;

			FTelemetry Telemetry;
		};

		static FSpaceOpsShowcaseState GSpaceOps;

		static void RecordUniqueShipTested(const FString& ShipId)
		{
			if (!ShipId.IsEmpty() && !GSpaceOps.Telemetry.ShipsTested.Contains(ShipId))
			{
				GSpaceOps.Telemetry.ShipsTested.Add(ShipId);
			}
		}

		/** Computes a sunlit orbital frame at AltitudeM above Arden's real 640 km surface aligned to the live solar vector. */
		static FOrbitalBasis ComputeSunlitOrbitalBasis(
			const APlanetActor* ArdenBody,
			const double AltitudeM,
			const double SunGrazingAngleDeg,
			const double AzimuthSpinDeg = 0.0)
		{
			FOrbitalBasis Out;
			const FVector SafeToSun = GSpaceOps.BaseToSunWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector(0.55, 0.25, 0.80));
			Out.ToSun = SafeToSun;

			const FVector RefUp = (FMath::Abs(SafeToSun.Z) < 0.92) ? FVector::UpVector : FVector::RightVector;
			const FVector OrthoA = FVector::CrossProduct(SafeToSun, RefUp).GetSafeNormal();
			const FVector OrthoB = FVector::CrossProduct(SafeToSun, OrthoA).GetSafeNormal();
			const double SpinRad = FMath::DegreesToRadians(AzimuthSpinDeg);
			const FVector SideDir = (OrthoA * FMath::Cos(SpinRad) + OrthoB * FMath::Sin(SpinRad)).GetSafeNormal();

			// Tilt orbital normal away from subsolar point by SunGrazingAngleDeg (~45-62 deg) for golden terminator limb & raking hull light!
			const double TiltRad = FMath::DegreesToRadians(SunGrazingAngleDeg);
			Out.Up = (SafeToSun * FMath::Cos(TiltRad) + SideDir * FMath::Sin(TiltRad)).GetSafeNormal();
			Out.SunHoriz = (SafeToSun - Out.Up * FVector::DotProduct(SafeToSun, Out.Up)).GetSafeNormal(UE_SMALL_NUMBER, OrthoA);
			Out.East = FVector::CrossProduct(Out.Up, Out.SunHoriz).GetSafeNormal();

			if (ArdenBody)
			{
				const double RadiusM = ArdenBody->Terrain().radiusM();
				const planet::Vec3d UpPlanet = planet::normalized(planet::Vec3d(Out.Up.X, -Out.Up.Y, Out.Up.Z));
				const double SurfaceM = FMath::Max(ArdenBody->Terrain().heightAt(UpPlanet), 0.0);
				Out.OriginCm = ArdenBody->FromPlanetM(UpPlanet * (RadiusM + SurfaceM + AltitudeM));
			}
			else
			{
				Out.OriginCm = Out.Up * ((planet::kArdenRadiusM + AltitudeM) * 100.0);
			}
			return Out;
		}

		static void SpawnShowcasePointLight(
			UWorld* InWorld,
			const FVector& WorldCm,
			const FLinearColor& LightColor,
			const float Lumens,
			const float AttenuationRadiusCm,
			const float SourceRadiusCm = 16.f)
		{
			if (!InWorld)
			{
				return;
			}
			FActorSpawnParameters LightParams;
			LightParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			APointLight* LightActor = InWorld->SpawnActor<APointLight>(WorldCm, FRotator::ZeroRotator, LightParams);
			if (LightActor)
			{
				if (UPointLightComponent* PointComp = Cast<UPointLightComponent>(LightActor->GetLightComponent()))
				{
					LightActor->SetMobility(EComponentMobility::Movable);
					PointComp->SetIntensityUnits(ELightUnits::Lumens);
					PointComp->SetIntensity(Lumens);
					PointComp->SetLightColor(LightColor);
					PointComp->SetAttenuationRadius(AttenuationRadiusCm);
					PointComp->SetSourceRadius(SourceRadiusCm);
					PointComp->SetCastShadows(false);
					GSpaceOps.StagedLights.Add(LightActor);
				}
			}
		}

		static void CleanupShotActors()
		{
			GSpaceOps.ActiveShipPlumes.Reset();
			GSpaceOps.ActiveRaiderPlumes.Reset();
			GSpaceOps.ActiveBolts.Reset();
			GSpaceOps.ActiveGlints.Reset();
			GSpaceOps.ActiveTurrets.Reset();
			GSpaceOps.ActiveShieldImpacts.Reset();
			GSpaceOps.ActiveMfdShip.Reset();

			for (TWeakObjectPtr<ASpaceNpc>& WeakNpc : GSpaceOps.StagedCrew)
			{
				if (ASpaceNpc* CrewPtr = WeakNpc.Get())
				{
					CrewPtr->Destroy();
				}
			}
			GSpaceOps.StagedCrew.Reset();

			for (TWeakObjectPtr<APointLight>& WeakLight : GSpaceOps.StagedLights)
			{
				if (APointLight* LightPtr = WeakLight.Get())
				{
					LightPtr->Destroy();
				}
			}
			GSpaceOps.StagedLights.Reset();

			for (TWeakObjectPtr<ASpaceRaider>& WeakRaider : GSpaceOps.StagedRaiders)
			{
				if (ASpaceRaider* RaiderPtr = WeakRaider.Get())
				{
					RaiderPtr->Destroy();
				}
			}
			GSpaceOps.StagedRaiders.Reset();

			for (TWeakObjectPtr<ASpaceShip>& WeakShip : GSpaceOps.StagedShips)
			{
				if (ASpaceShip* ShipPtr = WeakShip.Get())
				{
					ShipPtr->Destroy();
				}
			}
			GSpaceOps.StagedShips.Reset();

			for (TWeakObjectPtr<ASpaceSite>& WeakSite : GSpaceOps.StagedStations)
			{
				if (ASpaceSite* SitePtr = WeakSite.Get())
				{
					SitePtr->Destroy();
				}
			}
			GSpaceOps.StagedStations.Reset();
		}

		static void ApplySpaceLightingAndExposure(
			UWorld* InWorld,
			const FVector& EyeCm,
			const FSpaceOpsShotSpec& Shot)
		{
			if (InWorld)
			{
				for (TActorIterator<APostProcessVolume> It(InWorld); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						if (!GSpaceOps.bCapturedSavedExposure)
						{
							GSpaceOps.SavedExposureMinEV = Vol->Settings.AutoExposureMinBrightness;
							GSpaceOps.SavedExposureMaxEV = Vol->Settings.AutoExposureMaxBrightness;
							GSpaceOps.bSavedOverrideMaxEV = Vol->Settings.bOverride_AutoExposureMaxBrightness;
							GSpaceOps.bCapturedSavedExposure = true;
						}
						Vol->Settings.bOverride_AutoExposureMinBrightness = true;
						Vol->Settings.AutoExposureMinBrightness = Shot.ExposureEV;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = true;
						Vol->Settings.AutoExposureMaxBrightness = Shot.ExposureEV;
						break;
					}
				}
			}

			if (ASkyLight* SkyPtr = GSpaceOps.SceneSkyLight.Get())
			{
				if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
				{
					if (!GSpaceOps.bCapturedSavedSky)
					{
						GSpaceOps.SavedSkyIntensity = SkyComp->Intensity;
						GSpaceOps.bCapturedSavedSky = true;
					}
					SkyComp->SetIntensity(Shot.SkyLightIntensity);
				}
			}

			if (ADirectionalLight* SunPtr = GSpaceOps.SceneSunLight.Get())
			{
				UDirectionalLightComponent* SunComp = Cast<UDirectionalLightComponent>(SunPtr->GetLightComponent());
				if (!GSpaceOps.bCapturedSavedSun)
				{
					GSpaceOps.SavedSunRotation = SunPtr->GetActorRotation();
					GSpaceOps.SavedSunIntensity = SunComp ? SunComp->Intensity : 100000.0f;
					GSpaceOps.bCapturedSavedSun = true;
				}
				if (SunComp)
				{
					SunComp->SetIntensity(GSpaceOps.SavedSunIntensity);
				}
			}

			if (ASpaceSky* SkyDome = GSpaceOps.SceneSpaceSky.Get())
			{
				const FVector SunWorldCm = EyeCm + GSpaceOps.BaseToSunWorld * (ASpaceSky::SunDistanceM * 100.0);
				SkyDome->Update(EyeCm, SunWorldCm, Shot.StarShow, Shot.WarpAmount, GSpaceOps.ActiveWarpAhead);
			}
		}

		static void RestoreSpaceLightingAndExposure(UWorld* InWorld)
		{
			if (GSpaceOps.bCapturedSavedExposure && InWorld)
			{
				for (TActorIterator<APostProcessVolume> It(InWorld); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						Vol->Settings.AutoExposureMinBrightness = GSpaceOps.SavedExposureMinEV;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = GSpaceOps.bSavedOverrideMaxEV;
						Vol->Settings.AutoExposureMaxBrightness = GSpaceOps.SavedExposureMaxEV;
						break;
					}
				}
			}
			if (GSpaceOps.bCapturedSavedSky)
			{
				if (ASkyLight* SkyPtr = GSpaceOps.SceneSkyLight.Get())
				{
					if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
					{
						SkyComp->SetIntensity(GSpaceOps.SavedSkyIntensity);
						SkyComp->RecaptureSky();
					}
				}
			}
			if (GSpaceOps.bCapturedSavedSun)
			{
				if (ADirectionalLight* SunPtr = GSpaceOps.SceneSunLight.Get())
				{
					SunPtr->SetActorRotation(GSpaceOps.SavedSunRotation);
					if (UDirectionalLightComponent* SunComp = Cast<UDirectionalLightComponent>(SunPtr->GetLightComponent()))
					{
						SunComp->SetIntensity(GSpaceOps.SavedSunIntensity);
					}
				}
			}
			if (ASpaceSky* SkyDome = GSpaceOps.SceneSpaceSky.Get())
			{
				if (ACameraActor* CamPtr = GSpaceOps.ShowcaseCamera.Get())
				{
					const FVector CamLoc = CamPtr->GetActorLocation();
					SkyDome->Update(CamLoc, CamLoc + GSpaceOps.BaseToSunWorld * 1.0e11, 0.0, 0.0, FVector::ForwardVector);
				}
			}
		}

		/** Spawns a flying V7 ship cleanly stowed for orbital flight (gear retracted, ramps sealed, nav & cabin lights ON). */
		static ASpaceShip* SpawnOrbitalV7Ship(
			UWorld* InWorld,
			APlanetActor* PlanetBody,
			const FString& ShipId,
			const FVector& PosCm,
			const FVector& NoseWorld,
			const FVector& UpWorld,
			const double PlumeLevel = 0.85)
		{
			if (!InWorld || ShipId.IsEmpty() || !SpaceShips::Has(ShipId))
			{
				return nullptr;
			}
			const FVector SafeNose = NoseWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			const FVector SafeUp = UpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			const FRotator ShipRot = FRotationMatrix::MakeFromXZ(SafeNose, SafeUp).Rotator();

			FActorSpawnParameters ShipParams;
			ShipParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceShip* ShipActor = InWorld->SpawnActor<ASpaceShip>(PosCm, ShipRot, ShipParams);
			if (!ShipActor)
			{
				return nullptr;
			}
			ShipActor->SetActorHiddenInGame(false);
			ShipActor->SetClass(ShipId);
			if (PlanetBody)
			{
				ShipActor->PlaceInFlight(PlanetBody, PosCm, SafeNose, SafeUp);
			}
			else
			{
				ShipActor->SetActorLocationAndRotation(PosCm, ShipRot);
			}
			// Stowed orbital flight pose: landing gear retracted, ramps sealed, doors closed!
			ShipActor->bAutoGear = false;
			ShipActor->SnapParts(0.0, 0.0);
			ShipActor->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
			ShipActor->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);
			ShipActor->SetLightChannel(ASpaceShip::ELightChannel::GearFloods, 0);

			GSpaceOps.StagedShips.Add(ShipActor);
			RecordUniqueShipTested(ShipId);
			if (PlumeLevel > 0.01)
			{
				GSpaceOps.ActiveShipPlumes.Add({ShipActor, PlumeLevel, FLinearColor(0.28f, 0.74f, 1.0f)});
			}

			UE_LOG(LogSpaceSpaceOpsShowcase, Display,
				TEXT("[space_ops_live] spawned flying %s | hull=%s | turrets=%d | nozzles=%d"),
				*ShipId,
				*ShipActor->ResolvedHullMeshPath(),
				ShipActor->ActiveTurretMountCount(),
				ShipActor->Class().NozzlesM.Num());
			return ShipActor;
		}

		/** Spawns a real orbital station ASpaceSite (`station` = Highport or `anchorage` = Anchorage). */
		static ASpaceSite* SpawnOrbitalStation(
			UWorld* InWorld,
			const FString& AssetSlug,
			const int32 PlaceIndex,
			const FString& Title,
			const FVector& PosCm,
			const FVector& ForwardWorld,
			const FVector& UpWorld)
		{
			if (!InWorld || !ASpaceSite::Exists(AssetSlug))
			{
				return nullptr;
			}
			const FRotator StationRot = FRotationMatrix::MakeFromZX(
				UpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector),
				ForwardWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector)).Rotator();
			FActorSpawnParameters SiteParams;
			SiteParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* StationActor = InWorld->SpawnActor<ASpaceSite>(PosCm, StationRot, SiteParams);
			if (!StationActor || !StationActor->Build(AssetSlug, PlaceIndex, Title))
			{
				if (StationActor)
				{
					StationActor->Destroy();
				}
				return nullptr;
			}
			GSpaceOps.StagedStations.Add(StationActor);
			++GSpaceOps.Telemetry.StationsSpawned;
			UE_LOG(LogSpaceSpaceOpsShowcase, Display,
				TEXT("[space_ops_live] spawned orbital station '%s' (%s)"), *Title, *AssetSlug);
			return StationActor;
		}

		/** Spawns a hostile Red Kite ASpaceRaider held in cinematic combat pose with active exhaust plumes. */
		static ASpaceRaider* SpawnStagedRaider(
			UWorld* InWorld,
			const uint32 Seed,
			const FVector& PosCm,
			const FVector& NoseWorld,
			const FVector& UpWorld)
		{
			if (!InWorld)
			{
				return nullptr;
			}
			const FRotator RaiderRot = FRotationMatrix::MakeFromXZ(
				NoseWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector),
				UpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector)).Rotator();
			FActorSpawnParameters RaiderParams;
			RaiderParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceRaider* RaiderActor = InWorld->SpawnActor<ASpaceRaider>(PosCm, RaiderRot, RaiderParams);
			if (!RaiderActor)
			{
				return nullptr;
			}
			RaiderActor->Launch(GSpaceOps.SceneBattle.Get(), 0, Seed, ESpaceFaction::Kites, ESpaceCraftRole::Fighter, PosCm);
			RaiderActor->SetActorLocationAndRotation(PosCm, RaiderRot);
			RaiderActor->SetVelocity(FVector::ZeroVector);
			// Freeze autonomous chase tick so staged dogfight silhouette holds cleanly through shader settle
			RaiderActor->SetActorTickEnabled(false);

			GSpaceOps.StagedRaiders.Add(RaiderActor);
			GSpaceOps.ActiveRaiderPlumes.Add({RaiderActor, 0.90, FLinearColor(1.0f, 0.34f, 0.12f)});
			++GSpaceOps.Telemetry.RaidersSpawned;
			return RaiderActor;
		}

		/** Spawns a seated MetaHuman crew member synced cleanly via ASpaceShip::SyncSeatedCrewAnimBridge(). */
		static ASpaceNpc* SpawnSeatedOrbitalCrew(
			UWorld* InWorld,
			const ASpaceShip* ShipPtr,
			const FString& Role,
			const uint32 Seed,
			const int32 StationIndex,
			const FVector& SeatFloorShipM,
			const FVector& SeatFacingShip,
			const FVector& ViewerWorldCm,
			const FVector* OptionalLookAtWorldCm = nullptr)
		{
			if (!InWorld || !ShipPtr)
			{
				return nullptr;
			}
			const FVector ShipUp = ShipPtr->GetActorUpVector().GetSafeNormal();
			const FVector FloorCm = ShipPtr->FromShipM(SeatFloorShipM);
			const FVector FacingWorld = ShipPtr->GetActorTransform().TransformVectorNoScale(SeatFacingShip).GetSafeNormal();

			FActorSpawnParameters NpcParams;
			NpcParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceNpc* CrewActor = InWorld->SpawnActor<ASpaceNpc>(FloorCm, FRotator::ZeroRotator, NpcParams);
			if (!CrewActor)
			{
				return nullptr;
			}
			CrewActor->SetActorHiddenInGame(false);
			CrewActor->Stand(Role, Seed, FloorCm, FacingWorld, ShipUp, -1);
			CrewActor->SetActorTickEnabled(false);

			if (USkeletalMeshComponent* BodyComp = CrewActor->BodyMesh())
			{
				BodyComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
				BodyComp->SetComponentTickEnabled(true);
				if (USpaceAnimInstance* AnimInst = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()))
				{
					AnimInst->Ride.bOn = false;
					AnimInst->bSealedHardSuitOptIn = false;
					AnimInst->GroundVelocity = FVector2D::ZeroVector;
					AnimInst->Stance = ESpaceStance::Unarmed;

					ShipPtr->SyncSeatedCrewAnimBridge(AnimInst, StationIndex, ViewerWorldCm);
					if (OptionalLookAtWorldCm)
					{
						AnimInst->Bridge.LookAtWorldCm = *OptionalLookAtWorldCm;
						AnimInst->Bridge.bHasLookAtTarget = true;
					}
				}
			}

			GSpaceOps.StagedCrew.Add(CrewActor);
			++GSpaceOps.Telemetry.CrewSpawned;
			return CrewActor;
		}

		/** Computes a turret's approximate world muzzle point + aim unit direction for live tracer/muzzle VFX. */
		static bool ComputeTurretAimRayWorld(
			const ASpaceShip* ShipPtr,
			const int32 TurretIndex,
			const double YawDeg,
			const double PitchDeg,
			FVector& OutMuzzleWorldCm,
			FVector& OutAimDirWorld)
		{
			if (!ShipPtr || !ShipPtr->Class().Turrets.IsValidIndex(TurretIndex))
			{
				return false;
			}
			const FSpaceTurretSpec& Spec = ShipPtr->Class().Turrets[TurretIndex];
			const double YawRad = FMath::DegreesToRadians(YawDeg);
			const double PitchRad = FMath::DegreesToRadians(PitchDeg);
			const FVector AimLocal(
				FMath::Cos(PitchRad) * FMath::Cos(YawRad),
				FMath::Cos(PitchRad) * FMath::Sin(YawRad),
				FMath::Sin(PitchRad));
			const FVector MuzzleShipM = Spec.MountM + Spec.Up.GetSafeNormal() * 0.92 + AimLocal * 2.8;
			OutMuzzleWorldCm = ShipPtr->FromShipM(MuzzleShipM);
			OutAimDirWorld = ShipPtr->GetActorTransform().TransformVectorNoScale(AimLocal).GetSafeNormal();
			return true;
		}

		/** Adds a rhythmic string of ASpaceEffects::Bolt tracers between FromCm and ToCm. */
		static void AddLaserTracerVolley(
			const FVector& FromCm,
			const FVector& ToCm,
			const int32 BoltCount,
			const double Scale,
			const FLinearColor& Color)
		{
			const FVector Delta = ToCm - FromCm;
			const double DistCm = Delta.Size();
			if (DistCm < 50.0 || BoltCount <= 0)
			{
				return;
			}
			const FVector Dir = Delta / DistCm;
			for (int32 Idx = 0; Idx < BoltCount; ++Idx)
			{
				const double Frac = (static_cast<double>(Idx) + 0.35) / static_cast<double>(BoltCount);
				const FVector PosCm = FromCm + Delta * Frac;
				GSpaceOps.ActiveBolts.Add({PosCm, Dir * 65000.0, Scale, Color});
			}
		}

		/** Emits all active per-frame ASpaceEffects (engine plumes, laser bolts, quantum slipstream streaks & glints). */
		static void EmitPerFrameSpaceEffects(UWorld* InWorld)
		{
			ASpaceEffects* Fx = InWorld ? ASpaceEffects::Get(InWorld) : nullptr;
			if (!Fx)
			{
				return;
			}

			for (const FPlumeShipRecord& Rec : GSpaceOps.ActiveShipPlumes)
			{
				if (ASpaceShip* ShipPtr = Rec.Ship.Get())
				{
					const FVector BackDir = -ShipPtr->GetActorForwardVector().GetSafeNormal();
					const TArray<FVector4>& Nozzles = ShipPtr->Class().NozzlesM;
					if (!Nozzles.IsEmpty())
					{
						for (const FVector4& Nz : Nozzles)
						{
							const FVector NzWorldCm = ShipPtr->FromShipM(FVector(Nz.X, Nz.Y, Nz.Z));
							const double RadiusCm = FMath::Max(static_cast<double>(Nz.W) * 100.0, 55.0);
							Fx->Plume(NzWorldCm, BackDir, RadiusCm, Rec.PlumeLevel, Rec.PlumeColor);
						}
					}
					else
					{
						const FVector AftCm = ShipPtr->FromShipM(FVector(-ShipPtr->Class().HullHalfM.X, 0.0, 0.0));
						Fx->Plume(AftCm, BackDir, 110.0, Rec.PlumeLevel, Rec.PlumeColor);
					}
				}
			}

			for (const FPlumeRaiderRecord& Rec : GSpaceOps.ActiveRaiderPlumes)
			{
				if (ASpaceRaider* RaiderPtr = Rec.Raider.Get())
				{
					const FVector BackDir = -RaiderPtr->GetActorForwardVector().GetSafeNormal();
					const FVector AftCm = RaiderPtr->GetActorLocation() + BackDir * 680.0;
					Fx->Plume(AftCm, BackDir, 72.0, Rec.PlumeLevel, Rec.PlumeColor);
				}
			}

			for (const FBoltRecord& Bolt : GSpaceOps.ActiveBolts)
			{
				Fx->Bolt(Bolt.AtCm, Bolt.WayCm, Bolt.Scale, Bolt.Color);
			}

			for (const FGlintRecord& Gl : GSpaceOps.ActiveGlints)
			{
				Fx->Glint(Gl.AtCm, Gl.SizeCm, Gl.Color, Gl.Power);
			}
		}

		/** Triggers lasting combat VFX (FireTurretManualShot, muzzle flashes, shield flares & impact bursts) on capture. */
		static void TriggerCaptureCombatVfx(UWorld* InWorld, const bool bCountTelemetry)
		{
			ASpaceEffects* Fx = InWorld ? ASpaceEffects::Get(InWorld) : nullptr;

			for (const FTurretFireRecord& TRec : GSpaceOps.ActiveTurrets)
			{
				if (ASpaceShip* ShipPtr = TRec.Ship.Get())
				{
					ShipPtr->SetTurretAimInstant(TRec.TurretIndex, TRec.YawDeg, TRec.PitchDeg);
					if (TRec.bFireOnCapture)
					{
						if (ShipPtr->FireTurretManualShot(TRec.TurretIndex) && bCountTelemetry)
						{
							++GSpaceOps.Telemetry.TurretsFired;
						}
						FVector MuzzleCm;
						FVector AimDir;
						if (Fx && ComputeTurretAimRayWorld(ShipPtr, TRec.TurretIndex, TRec.YawDeg, TRec.PitchDeg, MuzzleCm, AimDir))
						{
							Fx->Flash(MuzzleCm, 260.0, FLinearColor(1.0f, 0.72f, 0.24f), 0.14);
						}
					}
				}
			}

			if (Fx)
			{
				for (const FShieldImpactRecord& Imp : GSpaceOps.ActiveShieldImpacts)
				{
					if (ASpaceRaider* RaiderPtr = Imp.TargetRaider.Get())
					{
						Fx->ShieldFlare(
							RaiderPtr,
							FVector::ZeroVector,
							FVector(950.0, 780.0, 280.0),
							Imp.HitWorldCm,
							Imp.Strength,
							FLinearColor(0.25f, 0.74f, 1.0f));
						if (Imp.bSpawnBurst)
						{
							Fx->Burst(Imp.HitWorldCm, 2.2);
							Fx->Sparks(Imp.HitWorldCm, FVector::ZeroVector, 18, 1600.0, FVector::ZeroVector, 1.4);
						}
						if (bCountTelemetry)
						{
							++GSpaceOps.Telemetry.ShieldFlaresTriggered;
						}
					}
				}
			}
		}

		static void DiscoverSceneActors(FContext& Ctx)
		{
			if (!Ctx.World)
			{
				return;
			}
			for (TActorIterator<APlanetActor> It(Ctx.World); It; ++It)
			{
				APlanetActor* Body = *It;
				if (!Body)
				{
					continue;
				}
				const FString Name = Body->GetName();
				if (Name.Contains(TEXT("Arden"), ESearchCase::IgnoreCase) || !GSpaceOps.ArdenPlanet.IsValid())
				{
					GSpaceOps.ArdenPlanet = Body;
					if (Name.Contains(TEXT("Arden"), ESearchCase::IgnoreCase))
					{
						break;
					}
				}
			}

			if (Ctx.ActiveShip)
			{
				GSpaceOps.HiddenPlayerShip = Ctx.ActiveShip;
			}
			else if (TActorIterator<ASpaceShip> It(Ctx.World); It)
			{
				GSpaceOps.HiddenPlayerShip = *It;
			}

			if (TActorIterator<ASpaceCharacter> It(Ctx.World); It) { GSpaceOps.HiddenWalker = *It; }
			if (TActorIterator<ASpaceBattle> It(Ctx.World); It) { GSpaceOps.SceneBattle = *It; }
			if (TActorIterator<ASkyLight> It(Ctx.World); It) { GSpaceOps.SceneSkyLight = *It; }
			if (TActorIterator<ASpaceSky> It(Ctx.World); It) { GSpaceOps.SceneSpaceSky = *It; }

			// Pick the primary atmosphere-sun ADirectionalLight (highest intensity, not secondary planetshine Fill!)
			ADirectionalLight* BestSun = nullptr;
			float BestSunInt = -1.0f;
			for (TActorIterator<ADirectionalLight> It(Ctx.World); It; ++It)
			{
				ADirectionalLight* Cand = *It;
				if (!Cand)
				{
					continue;
				}
				const UDirectionalLightComponent* Comp = Cast<UDirectionalLightComponent>(Cand->GetLightComponent());
				const float CurInt = Comp ? Comp->Intensity : 0.0f;
				if (!BestSun || CurInt > BestSunInt)
				{
					BestSun = Cand;
					BestSunInt = CurInt;
				}
			}
			if (BestSun)
			{
				GSpaceOps.SceneSunLight = BestSun;
				GSpaceOps.BaseToSunWorld = (-BestSun->GetActorForwardVector()).GetSafeNormal(UE_SMALL_NUMBER, FVector(0.55, 0.25, 0.80));
			}

			if (TActorIterator<ACameraActor> It(Ctx.World); It)
			{
				GSpaceOps.ShowcaseCamera = *It;
			}
			if (!GSpaceOps.ShowcaseCamera.IsValid())
			{
				FActorSpawnParameters CamParams;
				CamParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				ACameraActor* SpawnedCam = Ctx.World->SpawnActor<ACameraActor>(FVector::ZeroVector, FRotator::ZeroRotator, CamParams);
				GSpaceOps.ShowcaseCamera = SpawnedCam;
				GSpaceOps.bOwnedCamera = (SpawnedCam != nullptr);
			}
		}

		static void BuildShotList(TArray<FSpaceOpsShotSpec>& OutShots)
		{
			OutShots.Reset();

			// Shot 1: Low Orbit Over Arden — Wyvern V7 In Cruise Flight (46 km sunlit terminator & curved blue limb)
			{
				FSpaceOpsShotSpec S;
				S.FileName = ShotFileName(0);
				S.Label = ShotLabel(0);
				S.Domain = ESpaceOpsDomain::LowOrbitWyvernCruise;
				S.AltitudeM = 46000.0;
				S.SunGrazingAngleDeg = 48.0;
				S.FovDeg = 54.f;
				S.StarShow = 1.0;
				S.ExposureEV = 12.15f;
				S.SkyLightIntensity = 0.20f;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 2: Highport Orbital Station Docking Approach (90 km)
			{
				FSpaceOpsShotSpec S;
				S.FileName = ShotFileName(1);
				S.Label = ShotLabel(1);
				S.Domain = ESpaceOpsDomain::HighportStationApproach;
				S.AltitudeM = 90000.0;
				S.SunGrazingAngleDeg = 48.0;
				S.FovDeg = 56.f;
				S.StarShow = 1.0;
				S.ExposureEV = 10.8f;
				S.SkyLightIntensity = 0.24f;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 3: Anchorage Deep-Space Refinery & Halcyon V7 Escort (145 km)
			{
				FSpaceOpsShotSpec S;
				S.FileName = ShotFileName(2);
				S.Label = ShotLabel(2);
				S.Domain = ESpaceOpsDomain::AnchorageRefineryEscort;
				S.AltitudeM = 145000.0;
				S.SunGrazingAngleDeg = 52.0;
				S.FovDeg = 54.f;
				S.StarShow = 1.0;
				S.ExposureEV = 10.7f;
				S.SkyLightIntensity = 0.22f;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 4: Live In-Space Cockpit Combat HUD POV (Halcyon V7 Bridge + MFDs + Raiders, 75 km)
			{
				FSpaceOpsShotSpec S;
				S.FileName = ShotFileName(3);
				S.Label = ShotLabel(3);
				S.Domain = ESpaceOpsDomain::HalcyonOrbitalBridgeHud;
				S.AltitudeM = 75000.0;
				S.SunGrazingAngleDeg = 44.0;
				S.FovDeg = 66.f;
				S.StarShow = 1.0;
				S.ExposureEV = 10.8f;
				S.SkyLightIntensity = 0.35f;
				S.bIndoorCockpit = true;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 5: Live V7 Space Dogfight (Halcyon V7 + Shrike V7 vs 2 Raiders, 85 km)
			{
				FSpaceOpsShotSpec S;
				S.FileName = ShotFileName(4);
				S.Label = ShotLabel(4);
				S.Domain = ESpaceOpsDomain::OrbitalV7Dogfight;
				S.AltitudeM = 85000.0;
				S.SunGrazingAngleDeg = 48.0;
				S.FovDeg = 54.f;
				S.StarShow = 1.0;
				S.ExposureEV = 11.3f;
				S.SkyLightIntensity = 0.20f;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 6: Bastion V7 156 m Capital Carrier Fleet Broadside Battle (+ Kestrel V7 & Nightjar V7, 115 km)
			{
				FSpaceOpsShotSpec S;
				S.FileName = ShotFileName(5);
				S.Label = ShotLabel(5);
				S.Domain = ESpaceOpsDomain::BastionFleetBroadside;
				S.AltitudeM = 115000.0;
				S.SunGrazingAngleDeg = 50.0;
				S.FovDeg = 54.f;
				S.StarShow = 1.0;
				S.ExposureEV = 10.8f;
				S.SkyLightIntensity = 0.24f;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 7: Hyperspace Jump Warp Drive (Star-Streak Tunnel, 180 km)
			{
				FSpaceOpsShotSpec S;
				S.FileName = ShotFileName(6);
				S.Label = ShotLabel(6);
				S.Domain = ESpaceOpsDomain::HyperspaceWarpTunnel;
				S.AltitudeM = 180000.0;
				S.SunGrazingAngleDeg = 58.0;
				S.FovDeg = 60.f;
				S.StarShow = 0.42;
				S.WarpAmount = 0.92;
				S.ExposureEV = 11.9f;
				S.SkyLightIntensity = 0.12f;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 8: Seamless Atmospheric Re-Entry Descent Over Arden (2.4 km sunlit alpine mountain crest & clouds)
			{
				FSpaceOpsShotSpec S;
				S.FileName = ShotFileName(7);
				S.Label = ShotLabel(7);
				S.Domain = ESpaceOpsDomain::AtmosphericReentryDescent;
				S.AltitudeM = 2400.0;
				S.SunGrazingAngleDeg = 42.0;
				S.FovDeg = 54.f;
				S.StarShow = 0.08;
				S.ExposureEV = 12.1f;
				S.SkyLightIntensity = 0.85f;
				S.bReentryShot = true;
				OutShots.Add(MoveTemp(S));
			}

			if (FParse::Param(FCommandLine::Get(), TEXT("PlanetOrbitalV65Showcase")))
			{
				OutShots.Reset();
				// 1. HIGHPORT (v6_mega_everus_megascale_highport) Megascale Exterior + Wyvern V7 & Shrike V7
				{
					FSpaceOpsShotSpec S;
					S.FileName = TEXT("orbital_v65_1.png");
					S.Label = TEXT("1. HIGHPORT — Everus V6.5 Megascale Highport Exterior (861 m Ring + Twin Blade Spires)");
					S.Domain = ESpaceOpsDomain::HighportStationApproach;
					S.AltitudeM = 90000.0;
					S.SunGrazingAngleDeg = 46.0;
					S.FovDeg = 52.f;
					S.StarShow = 1.0;
					S.ExposureEV = 10.6f;
					S.SkyLightIntensity = 0.24f;
					OutShots.Add(MoveTemp(S));
				}
				// 2. ANCHORAGE (v6_mega_kharis_megascale_refinery_hybrid) Deep-Space Refinery Exterior + Halcyon V7
				{
					FSpaceOpsShotSpec S;
					S.FileName = TEXT("orbital_v65_2.png");
					S.Label = TEXT("2. ANCHORAGE — Kharis V6.5 Megascale Refinery Hybrid Exterior (816 m Ring + 440 m Cargo Boom)");
					S.Domain = ESpaceOpsDomain::AnchorageRefineryEscort;
					S.AltitudeM = 145000.0;
					S.SunGrazingAngleDeg = 50.0;
					S.FovDeg = 52.f;
					S.StarShow = 1.0;
					S.ExposureEV = 10.6f;
					S.SkyLightIntensity = 0.24f;
					OutShots.Add(MoveTemp(S));
				}
				// 3. HIGHPORT Internal Capital Hangar Bay (orb4_capital_hangar_bay_64m + Wyvern V7 + sealed Galleria bulkhead)
				{
					FSpaceOpsShotSpec S;
					S.FileName = TEXT("orbital_v65_3.png");
					S.Label = TEXT("3. HIGHPORT — Internal Capital Hangar Bay (64 m Deck + Wyvern V7 + Sealed Bulkhead)");
					S.Domain = ESpaceOpsDomain::HighportCapitalHangarInterior;
					S.AltitudeM = 90000.0;
					S.SunGrazingAngleDeg = 46.0;
					S.FovDeg = 62.f;
					S.StarShow = 1.0;
					S.ExposureEV = 9.0f;
					S.SkyLightIntensity = 0.28f;
					S.bIndoorCockpit = true;
					OutShots.Add(MoveTemp(S));
				}
				// 4. HIGHPORT Pressurized Galleria Concourse (orb4_pressurized_galleria_concourse_48m + Civic Plinths & Astrolabe)
				{
					FSpaceOpsShotSpec S;
					S.FileName = TEXT("orbital_v65_4.png");
					S.Label = TEXT("4. HIGHPORT — Pressurized Galleria Concourse (48 m Civic Plinths, Astrolabe & Bars)");
					S.Domain = ESpaceOpsDomain::HighportGalleriaConcourseInterior;
					S.AltitudeM = 90000.0;
					S.SunGrazingAngleDeg = 46.0;
					S.FovDeg = 64.f;
					S.StarShow = 1.0;
					S.ExposureEV = 8.6f;
					S.SkyLightIntensity = 0.26f;
					S.bIndoorCockpit = true;
					OutShots.Add(MoveTemp(S));
				}
			}
		}
	} // anonymous namespace

	void Tick(FContext& Ctx, const float DeltaSeconds)
	{
		if (!Ctx.World || Ctx.bDone)
		{
			return;
		}
		if (GSpaceOps.LastTickFrame == GFrameCounter)
		{
			return;
		}
		GSpaceOps.LastTickFrame = GFrameCounter;
		Ctx.Elapsed += DeltaSeconds;

		APlayerController* ActivePC = Ctx.PC ? Ctx.PC : Ctx.World->GetFirstPlayerController();

		if (!GSpaceOps.bInitialized)
		{
			GSpaceOps = FSpaceOpsShowcaseState();
			GSpaceOps.bInitialized = true;
			GSpaceOps.LastTickFrame = GFrameCounter;

			FString ParsedShotDir;
			if (!FParse::Value(FCommandLine::Get(), TEXT("-PlanetShotDir="), ParsedShotDir)
				&& !FParse::Value(FCommandLine::Get(), TEXT("-ShotDir="), ParsedShotDir))
			{
				ParsedShotDir = FPaths::ProjectSavedDir() / TEXT("Screenshots") / TEXT("SpaceOpsLive");
			}
			GSpaceOps.ShotDir = ParsedShotDir;

			SpaceShips::LoadBuilt();
			DiscoverSceneActors(Ctx);

			if (ActivePC && ActivePC->GetHUD())
			{
				ActivePC->GetHUD()->bShowHUD = false;
			}
			if (ASpaceCharacter* WalkerPtr = GSpaceOps.HiddenWalker.Get())
			{
				WalkerPtr->Script = ASpaceCharacter::FCommands();
				WalkerPtr->SetActorHiddenInGame(true);
			}
			if (ASpaceShip* PlayerShipPtr = GSpaceOps.HiddenPlayerShip.Get())
			{
				PlayerShipPtr->SetActorHiddenInGame(true);
			}

			BuildShotList(GSpaceOps.Shots);
			int32 OnlyShotOneBased = 0;
			if (FParse::Value(FCommandLine::Get(), TEXT("-SpaceOpsOnlyShot="), OnlyShotOneBased)
				&& OnlyShotOneBased >= 1 && OnlyShotOneBased <= GSpaceOps.Shots.Num())
			{
				const FSpaceOpsShotSpec SelectedShot = GSpaceOps.Shots[OnlyShotOneBased - 1];
				GSpaceOps.Shots.Reset();
				GSpaceOps.Shots.Add(SelectedShot);
			}
			GSpaceOps.Telemetry.ExpectedShots = GSpaceOps.Shots.Num();

			UE_LOG(LogSpaceSpaceOpsShowcase, Display,
				TEXT("[space_ops_live] initialized Suite #13 Spaceflight, Orbital Stations & Fleet Combat Showcase: %d shots -> %s"),
				GSpaceOps.Shots.Num(), *GSpaceOps.ShotDir);
			return;
		}

		if (GSpaceOps.ShotIdx >= GSpaceOps.Shots.Num())
		{
			CleanupShotActors();
			RestoreSpaceLightingAndExposure(Ctx.World);

			if (GSpaceOps.bOwnedCamera)
			{
				if (ACameraActor* CamPtr = GSpaceOps.ShowcaseCamera.Get())
				{
					CamPtr->Destroy();
				}
			}
			if (ActivePC && ActivePC->GetHUD())
			{
				ActivePC->GetHUD()->bShowHUD = true;
			}
			if (ASpaceCharacter* WalkerPtr = GSpaceOps.HiddenWalker.Get())
			{
				WalkerPtr->SetActorHiddenInGame(false);
			}
			if (ASpaceShip* PlayerShipPtr = GSpaceOps.HiddenPlayerShip.Get())
			{
				PlayerShipPtr->SetActorHiddenInGame(false);
			}

			const FString ReportJson = BuildTelemetryJson(GSpaceOps.Telemetry);
			IFileManager::Get().MakeDirectory(*GSpaceOps.ShotDir, true);
			const FString ShotReportPath = GSpaceOps.ShotDir / TEXT("space_ops_live_report.json");
			FFileHelper::SaveStringToFile(ReportJson, *ShotReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			const FString GlobalReportDir = FPaths::ProjectSavedDir() / TEXT("Reports");
			IFileManager::Get().MakeDirectory(*GlobalReportDir, true);
			const FString GlobalReportPath = GlobalReportDir / TEXT("space_ops_live_report.json");
			FFileHelper::SaveStringToFile(ReportJson, *GlobalReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			TArray<FString> ValidationErrors;
			const bool bV65OnlyMode = FParse::Param(FCommandLine::Get(), TEXT("PlanetOrbitalV65Showcase"));
			const bool bAllOk = bV65OnlyMode
				? (GSpaceOps.Telemetry.ShotsCaptured == GSpaceOps.Telemetry.ExpectedShots
					&& GSpaceOps.Telemetry.StationsSpawned >= 4
					&& GSpaceOps.Telemetry.Failures == 0)
				: ValidateTelemetry(GSpaceOps.Telemetry, ValidationErrors);
			for (const FString& ErrMsg : ValidationErrors)
			{
				UE_LOG(LogSpaceSpaceOpsShowcase, Error, TEXT("[space_ops_live] telemetry gate FAILED: %s"), *ErrMsg);
			}

			UE_LOG(LogSpaceSpaceOpsShowcase, Display,
				TEXT("[space_ops_live] summary: %d/%d shots | ships=%d | stations=%d | raiders=%d | turrets_fired=%d | bolts=%d | flares=%d | mfds=%d | crew=%d | warp=%d | reentry=%d | report=%s (%s)"),
				GSpaceOps.Telemetry.ShotsCaptured,
				GSpaceOps.Telemetry.ExpectedShots,
				GSpaceOps.Telemetry.ShipsTested.Num(),
				GSpaceOps.Telemetry.StationsSpawned,
				GSpaceOps.Telemetry.RaidersSpawned,
				GSpaceOps.Telemetry.TurretsFired,
				GSpaceOps.Telemetry.BoltsRendered,
				GSpaceOps.Telemetry.ShieldFlaresTriggered,
				GSpaceOps.Telemetry.MfdCount,
				GSpaceOps.Telemetry.CrewSpawned,
				GSpaceOps.Telemetry.bWarpTunnelVerified ? 1 : 0,
				GSpaceOps.Telemetry.bReentryVerified ? 1 : 0,
				*ShotReportPath,
				bAllOk ? TEXT("PASS") : TEXT("FAILED"));

			UE_LOG(LogTemp, Display, TEXT("[space_ops_live] done"));
			Ctx.Step = GSpaceOps.ShotIdx;
			Ctx.bDone = true;
			FPlatformMisc::RequestExitWithStatus(true, bAllOk ? 0 : 1);
			return;
		}

		Ctx.Step = GSpaceOps.ShotIdx;
		const FSpaceOpsShotSpec& Shot = GSpaceOps.Shots[GSpaceOps.ShotIdx];
		APlanetActor* ArdenBody = GSpaceOps.ArdenPlanet.Get();
		GSpaceOps.SubClock += DeltaSeconds;

		if (GSpaceOps.SubPhase == 0)
		{
			CleanupShotActors();
			RestoreSpaceLightingAndExposure(Ctx.World);

			double ChosenAzimuthDeg = static_cast<double>(GSpaceOps.ShotIdx) * 18.0;
			if (Shot.Domain == ESpaceOpsDomain::AtmosphericReentryDescent && ArdenBody)
			{
				// Scan sunlit 42-deg solar cone around Arden to guarantee dramatic sunlit alpine mountains
				// (not open turquoise ocean!) right beneath Wyvern V7's descent path.
				double BestElevM = -1.0e9;
				for (int32 AzIdx = 0; AzIdx < 36; ++AzIdx)
				{
					const double CandAzDeg = static_cast<double>(AzIdx) * 10.0;
					const FOrbitalBasis CandOrb = ComputeSunlitOrbitalBasis(
						ArdenBody, Shot.AltitudeM, Shot.SunGrazingAngleDeg, CandAzDeg);
					const planet::Vec3d UpPlanet = planet::normalized(
						planet::Vec3d(CandOrb.Up.X, -CandOrb.Up.Y, CandOrb.Up.Z));
					const double ElevM = ArdenBody->Terrain().heightAt(UpPlanet);
					if (ElevM > BestElevM)
					{
						BestElevM = ElevM;
						ChosenAzimuthDeg = CandAzDeg;
					}
				}
				UE_LOG(LogSpaceSpaceOpsShowcase, Display,
					TEXT("[space_ops_live] Shot 8 selected sunlit alpine mountain crest azimuth=%.0f deg (surface=%.0f m)"),
					ChosenAzimuthDeg, BestElevM);
			}

			const FOrbitalBasis Orb = ComputeSunlitOrbitalBasis(
				ArdenBody,
				Shot.AltitudeM,
				Shot.SunGrazingAngleDeg,
				ChosenAzimuthDeg);

			FVector EyeCm = Orb.OriginCm + Orb.East * 3500.0 + Orb.Up * 1200.0;
			FVector TargetCm = Orb.OriginCm;
			FVector EyeUp = Orb.Up;
			GSpaceOps.ActiveWarpAhead = Orb.East;

			if (Shot.Domain == ESpaceOpsDomain::LowOrbitWyvernCruise)
			{
				// Shot 1: Wyvern V7 cruising at 46 km over sunlit Arden's curved ocean/continent horizon (-21.1 deg) & blue limb
				const FVector CruiseNose = (Orb.East * 0.88 + Orb.SunHoriz * 0.47).GetSafeNormal();
				const FVector BankRight = FVector::CrossProduct(Orb.Up, CruiseNose).GetSafeNormal();
				const FVector BankedUp = (Orb.Up * FMath::Cos(FMath::DegreesToRadians(16.0))
					- BankRight * FMath::Sin(FMath::DegreesToRadians(16.0))).GetSafeNormal();

				ASpaceShip* Wyvern = SpawnOrbitalV7Ship(
					Ctx.World, ArdenBody, TEXT("wyvern_v7"), Orb.OriginCm, CruiseNose, BankedUp, 0.92);
				if (Wyvern)
				{
					const FVector CamRight = FVector::CrossProduct(Orb.Up, CruiseNose).GetSafeNormal();
					EyeCm = Orb.OriginCm + CruiseNose * 2420.0 - CamRight * 1680.0 + Orb.Up * 1220.0;
					TargetCm = Orb.OriginCm - Orb.Up * 160.0;
					EyeUp = Orb.Up;
					Ctx.ActiveShip = Wyvern;
				}
			}
			else if (Shot.Domain == ESpaceOpsDomain::HighportStationApproach)
			{
				// Shot 2: Real Highport V6.5 Megascale orbital station (`v6_mega_everus_megascale_highport`, fallback `station`) at 90 km orbit
				const FVector StationFwd = (Orb.SunHoriz * 0.78 + Orb.East * 0.62).GetSafeNormal();
				const bool bHasV65Highport = ASpaceSite::Exists(TEXT("v6_mega_everus_megascale_highport"));
				const FString HighportSlug = bHasV65Highport ? TEXT("v6_mega_everus_megascale_highport") : TEXT("station");
				ASpaceSite* Highport = SpawnOrbitalStation(
					Ctx.World, HighportSlug, FSpaceSystem::Station, TEXT("HIGHPORT"), Orb.OriginCm, StationFwd, Orb.Up);
				Ctx.ActiveSite = Highport;

				const FVector WyvPosCm = Highport
					? Highport->ToWorld(bHasV65Highport ? FVector(-540.0, -210.0, 46.0) : FVector(225.0, -44.0, 24.0))
					: (Orb.OriginCm + StationFwd * 22500.0 - Orb.East * 4400.0 + Orb.Up * 2400.0);
				const FVector ShkPosCm = Highport
					? Highport->ToWorld(bHasV65Highport ? FVector(-505.0, -135.0, 74.0) : FVector(235.0, -18.0, 30.0))
					: (Orb.OriginCm + StationFwd * 23500.0 - Orb.East * 1800.0 + Orb.Up * 3000.0);
				const FVector DeckFocusCm = Highport
					? Highport->ToWorld(bHasV65Highport ? FVector(-280.0, 0.0, 0.0) : FVector(78.0, 0.0, 4.0))
					: Orb.OriginCm;

				ASpaceShip* Wyvern = SpawnOrbitalV7Ship(
					Ctx.World, ArdenBody, TEXT("wyvern_v7"), WyvPosCm, (DeckFocusCm - WyvPosCm).GetSafeNormal(), Orb.Up, 0.78);
				if (Wyvern)
				{
					Wyvern->SetLightChannel(ASpaceShip::ELightChannel::ForwardBeam, 1);
					Ctx.ActiveShip = Wyvern;
				}
				SpawnOrbitalV7Ship(
					Ctx.World, ArdenBody, TEXT("shrike_v7"), ShkPosCm, (DeckFocusCm - ShkPosCm).GetSafeNormal(), Orb.Up, 0.85);

				// Station docking deck beacon glints
				GSpaceOps.ActiveGlints.Add({DeckFocusCm + Orb.Up * 1100.0, 420.0, FLinearColor(0.30f, 0.82f, 1.0f), 2.4});
				GSpaceOps.ActiveGlints.Add({DeckFocusCm - Orb.Up * 800.0, 360.0, FLinearColor(1.0f, 0.66f, 0.20f), 2.2});

				EyeCm = Highport
					? Highport->ToWorld(bHasV65Highport ? FVector(-920.0, -610.0, 310.0) : FVector(365.0, -88.0, 62.0))
					: (WyvPosCm + StationFwd * 14000.0 - Orb.East * 4400.0 + Orb.Up * 3800.0);
				TargetCm = Highport
					? Highport->ToWorld(bHasV65Highport ? FVector(-35.0, 0.0, -35.0) : FVector(45.0, -8.0, 12.0))
					: Orb.OriginCm;
				EyeUp = Orb.Up;
			}
			else if (Shot.Domain == ESpaceOpsDomain::AnchorageRefineryEscort)
			{
				// Shot 3: Real Anchorage V6.5 Megascale deep-space refinery (`v6_mega_kharis_megascale_refinery_hybrid`, fallback `anchorage`/`station`)
				const FVector RefFwd = (Orb.SunHoriz * 0.72 - Orb.East * 0.69).GetSafeNormal();
				const bool bHasV65Anchorage = ASpaceSite::Exists(TEXT("v6_mega_kharis_megascale_refinery_hybrid"));
				const FString AnchorageSlug = bHasV65Anchorage
					? TEXT("v6_mega_kharis_megascale_refinery_hybrid")
					: (ASpaceSite::Exists(TEXT("anchorage")) ? TEXT("anchorage") : TEXT("station"));
				ASpaceSite* Anchorage = SpawnOrbitalStation(
					Ctx.World,
					AnchorageSlug,
					FSpaceSystem::Anchorage,
					TEXT("ANCHORAGE"),
					Orb.OriginCm,
					RefFwd,
					Orb.Up);
				Ctx.ActiveSite = Anchorage;

				const FVector HalPosCm = Anchorage
					? Anchorage->ToWorld(bHasV65Anchorage ? FVector(460.0, 235.0, 68.0) : FVector(220.0, 68.0, 26.0))
					: (Orb.OriginCm + RefFwd * 22000.0 + Orb.East * 6800.0 + Orb.Up * 2600.0);
				const FVector PatrolNose = Anchorage
					? Anchorage->ToWorldDirection(FVector(-0.78, -0.62, -0.06))
					: (-RefFwd).GetSafeNormal();

				ASpaceShip* Halcyon = SpawnOrbitalV7Ship(
					Ctx.World, ArdenBody, TEXT("halcyon_v7"), HalPosCm, PatrolNose, Orb.Up, 0.88);
				if (Halcyon)
				{
					Halcyon->SetTurretAimInstant(0, 22.0, 10.0);
					Halcyon->SetLightChannel(ASpaceShip::ELightChannel::ForwardBeam, 1);
					GSpaceOps.ActiveTurrets.Add({Halcyon, 0, 22.0, 10.0, false});
					Ctx.ActiveShip = Halcyon;
				}

				const FVector RefineryCoreCm = Anchorage ? Anchorage->ToWorld(FVector(40.0, 20.0, 18.0)) : Orb.OriginCm;
				GSpaceOps.ActiveGlints.Add({RefineryCoreCm + Orb.Up * 1200.0, 420.0, FLinearColor(1.0f, 0.58f, 0.16f), 2.6});

				EyeCm = Anchorage
					? Anchorage->ToWorld(bHasV65Anchorage ? FVector(860.0, 610.0, 250.0) : FVector(335.0, 132.0, 54.0))
					: (HalPosCm + RefFwd * 11500.0 + Orb.East * 6400.0 + Orb.Up * 2800.0);
				TargetCm = Anchorage
					? Anchorage->ToWorld(bHasV65Anchorage ? FVector(45.0, 0.0, -110.0) : FVector(35.0, 38.0, 12.0))
					: Orb.OriginCm;
				EyeUp = Orb.Up;
			}
			else if (Shot.Domain == ESpaceOpsDomain::HalcyonOrbitalBridgeHud)
			{
				// Shot 4: Live In-Space Cockpit Combat HUD POV inside Halcyon V7's 5-seat armored wedge cockpit in 75 km orbit!
				// Nose pitched slightly down (-10 deg) toward Arden's curved sunlit horizon so curved planet + stars + raiders
				// fill the panoramic canopy right above the glowing 9500-nit 3D cockpit MFDs!
				const FVector BridgeNose = (Orb.East * 0.84 + Orb.SunHoriz * 0.48 - Orb.Up * 0.24).GetSafeNormal();
				ASpaceShip* Halcyon = SpawnOrbitalV7Ship(
					Ctx.World, ArdenBody, TEXT("halcyon_v7"), Orb.OriginCm, BridgeNose, Orb.Up, 0.82);
				if (Halcyon)
				{
					Halcyon->RebuildShipSmartObjects();
					Halcyon->RefreshShipSmartObjectTransforms();
					Halcyon->SetPowerPlantOnline(true);
					Halcyon->SetPowerTriangle(2, 3, 1);
					Halcyon->BoostShieldFace(0);
					Halcyon->BuildCockpitMfds();
					for (int32 MfdIdx = 0; MfdIdx < Halcyon->CockpitMfdCount(); ++MfdIdx)
					{
						if (USpaceDiegeticScreenComponent* MfdComp = Halcyon->CockpitMfd(MfdIdx))
						{
							MfdComp->SetPowered(true);
							MfdComp->SetFocused(true);
						}
					}
					GSpaceOps.ActiveMfdShip = Halcyon;
					GSpaceOps.Telemetry.MfdCount = FMath::Max(GSpaceOps.Telemetry.MfdCount, Halcyon->CockpitMfdCount());

					// Camera strictly inside Halcyon cockpit (`f=[14.85..22.3], r=[-3.2..3.2], u=[3.18..5.45]`)
					EyeCm = Halcyon->FromShipM(FVector(18.75, -0.78, 4.58));
					TargetCm = Halcyon->FromShipM(FVector(24.20, 0.20, 4.16));
					EyeUp = Halcyon->GetActorUpVector().GetSafeNormal();
					Halcyon->TickCockpitMfds(0.05f, EyeCm);

					const FVector MfdLookCm = Halcyon->FromShipM(FVector(21.2, 0.0, 4.28));
					SpawnSeatedOrbitalCrew(
						Ctx.World, Halcyon, TEXT("pilot"), 9401u, 0,
						FVector(20.15, 0.0, 3.18), FVector::ForwardVector, EyeCm, &MfdLookCm);
					SpawnSeatedOrbitalCrew(
						Ctx.World, Halcyon, TEXT("officer"), 9402u, 1,
						FVector(18.30, 1.52, 3.18), FVector::ForwardVector, EyeCm, nullptr);

					// Subtle interior bridge illumination matching EV 10.8 so both 9500-nit MFDs & pilot hands pop crisply
					SpawnShowcasePointLight(
						Ctx.World, Halcyon->FromShipM(FVector(18.55, -0.10, 5.12)),
						FLinearColor(1.0f, 0.94f, 0.86f), 115000.f, 820.f, 16.f);
					SpawnShowcasePointLight(
						Ctx.World, Halcyon->FromShipM(FVector(20.80, 0.0, 4.18)),
						FLinearColor(0.24f, 0.85f, 1.0f), 32000.f, 360.f, 10.f);

					// Enemy raiders crossing ahead through the clear canopy reticle with live laser bolts!
					const FVector Raider1Cm = Halcyon->FromShipM(FVector(78.0, 14.0, 6.2));
					const FVector Raider2Cm = Halcyon->FromShipM(FVector(112.0, -18.0, 10.5));
					const FVector CrossDir = (-Halcyon->GetActorRightVector() * 0.76 - Halcyon->GetActorForwardVector() * 0.65).GetSafeNormal();
					ASpaceRaider* R1 = SpawnStagedRaider(Ctx.World, 7401u, Raider1Cm, CrossDir, EyeUp);
					SpawnStagedRaider(Ctx.World, 7402u, Raider2Cm, CrossDir, EyeUp);

					AddLaserTracerVolley(
						Halcyon->FromShipM(FVector(26.0, -3.5, 2.8)), Raider1Cm, 3, 1.35, FLinearColor(1.0f, 0.72f, 0.22f));
					AddLaserTracerVolley(
						Raider2Cm, Halcyon->FromShipM(FVector(24.0, 6.0, 5.2)), 2, 1.2, FLinearColor(1.0f, 0.22f, 0.14f));
					if (R1)
					{
						GSpaceOps.ActiveShieldImpacts.Add({R1, Raider1Cm, 0.85, false});
					}
					Ctx.ActiveShip = Halcyon;
				}
			}
			else if (Shot.Domain == ESpaceOpsDomain::OrbitalV7Dogfight)
			{
				// Shot 5: Live V7 Space Dogfight — Halcyon V7 + Shrike V7 vs 2 hostile Red Kite Raiders in 85 km orbit!
				const FVector CombatNose = (Orb.East * 0.86 + Orb.SunHoriz * 0.50).GetSafeNormal();
				const FVector BankUp = (Orb.Up * 0.94 + FVector::CrossProduct(Orb.Up, CombatNose).GetSafeNormal() * 0.34).GetSafeNormal();
				ASpaceShip* Halcyon = SpawnOrbitalV7Ship(
					Ctx.World, ArdenBody, TEXT("halcyon_v7"), Orb.OriginCm, CombatNose, BankUp, 0.95);
				if (Halcyon)
				{
					const FVector HalUp = Halcyon->GetActorUpVector().GetSafeNormal();
					const FVector ShrikePosCm = Halcyon->FromShipM(FVector(24.0, -28.0, 9.5));
					const FVector RaiderLeadCm = Halcyon->FromShipM(FVector(64.0, -36.0, 16.0));
					const FVector RaiderWingCm = Halcyon->FromShipM(FVector(92.0, -14.0, 22.0));

					SpawnOrbitalV7Ship(
						Ctx.World, ArdenBody, TEXT("shrike_v7"), ShrikePosCm,
						(RaiderLeadCm - ShrikePosCm).GetSafeNormal(),
						(HalUp * 0.80 - Halcyon->GetActorRightVector() * 0.60).GetSafeNormal(), 1.0);

					const FVector RaiderEvadeNose = (Halcyon->GetActorForwardVector() * 0.55 - Halcyon->GetActorRightVector() * 0.75 + HalUp * 0.36).GetSafeNormal();
					ASpaceRaider* LeadRaider = SpawnStagedRaider(Ctx.World, 7501u, RaiderLeadCm, RaiderEvadeNose, HalUp);
					SpawnStagedRaider(Ctx.World, 7502u, RaiderWingCm, (-Halcyon->GetActorForwardVector() * 0.85 - Halcyon->GetActorRightVector() * 0.52).GetSafeNormal(), HalUp);

					// Slew Halcyon's dorsal S3 railgun & ventral turret onto the lead raider + fire live volley!
					Halcyon->SetTurretAimInstant(0, -34.0, 14.0);
					Halcyon->SetTurretAimInstant(1, -28.0, -8.0);
					GSpaceOps.ActiveTurrets.Add({Halcyon, 0, -34.0, 14.0, true});
					GSpaceOps.ActiveTurrets.Add({Halcyon, 1, -28.0, -8.0, false});

					FVector DorsalMuzzleCm;
					FVector DorsalAimDir;
					if (ComputeTurretAimRayWorld(Halcyon, 0, -34.0, 14.0, DorsalMuzzleCm, DorsalAimDir))
					{
						AddLaserTracerVolley(DorsalMuzzleCm, RaiderLeadCm, 4, 1.55, FLinearColor(1.0f, 0.72f, 0.22f));
					}
					AddLaserTracerVolley(ShrikePosCm + (RaiderLeadCm - ShrikePosCm).GetSafeNormal() * 900.0, RaiderLeadCm, 3, 1.25, FLinearColor(0.32f, 0.86f, 1.0f));
					AddLaserTracerVolley(RaiderWingCm, Halcyon->FromShipM(FVector(12.0, -6.0, 5.0)), 3, 1.20, FLinearColor(1.0f, 0.20f, 0.12f));

					if (LeadRaider)
					{
						GSpaceOps.ActiveShieldImpacts.Add({LeadRaider, RaiderLeadCm, 1.0, true});
					}

					EyeCm = Halcyon->FromShipM(FVector(-32.0, 34.0, 14.0));
					TargetCm = Halcyon->FromShipM(FVector(26.0, -18.0, 8.5));
					EyeUp = Orb.Up;
					Ctx.ActiveShip = Halcyon;
				}
			}
			else if (Shot.Domain == ESpaceOpsDomain::BastionFleetBroadside)
			{
				// Shot 6: Monumental 156 m Bastion V7 Capital Carrier flanked by Kestrel V7 & Nightjar V7 in 115 km orbit,
				// ALL 7 Bastion heavy barbettes slewed in synchronized starboard-bow broadside volley at enemy raiders!
				const FVector CarrierNose = (Orb.East * 0.90 + Orb.SunHoriz * 0.43).GetSafeNormal();
				ASpaceShip* Bastion = SpawnOrbitalV7Ship(
					Ctx.World, ArdenBody, TEXT("bastion_v7"), Orb.OriginCm, CarrierNose, Orb.Up, 0.95);
				if (Bastion)
				{
					const FVector BastUp = Bastion->GetActorUpVector().GetSafeNormal();
					// Flank stealth escorts Kestrel V7 & Nightjar V7 cleanly in formation inside the camera frustum
					SpawnOrbitalV7Ship(
						Ctx.World, ArdenBody, TEXT("kestrel_v7"),
						Bastion->FromShipM(FVector(44.0, -24.0, -10.0)), CarrierNose, BastUp, 0.92);
					SpawnOrbitalV7Ship(
						Ctx.World, ArdenBody, TEXT("nightjar_v7"),
						Bastion->FromShipM(FVector(-18.0, -38.0, 16.0)), CarrierNose, BastUp, 0.92);

					// Enemy raider targets visible on the starboard-aft broadside arc inside the frustum
					const FVector TargetRaiderACm = Bastion->FromShipM(FVector(-42.0, 72.0, 24.0));
					const FVector TargetRaiderBCm = Bastion->FromShipM(FVector(-78.0, 56.0, 32.0));
					const FVector RaiderNose = (Bastion->GetActorForwardVector() * 0.62 - Bastion->GetActorRightVector() * 0.78).GetSafeNormal();
					ASpaceRaider* RaiderA = SpawnStagedRaider(Ctx.World, 7601u, TargetRaiderACm, RaiderNose, BastUp);
					ASpaceRaider* RaiderB = SpawnStagedRaider(Ctx.World, 7602u, TargetRaiderBCm, RaiderNose, BastUp);

					// Synchronized broadside slew & volley across ALL 7 Bastion V7 barbette & spine turrets!
					const double BroadsideYaws[7] = { 112.0, 118.0, 124.0, 128.0, 134.0, 138.0, 122.0 };
					const double BroadsidePitches[7] = { 12.0, 14.0, 16.0, 14.0, 18.0, 16.0, 14.0 };
					const int32 NumTurrets = Bastion->ActiveTurretMountCount();
					for (int32 TIdx = 0; TIdx < NumTurrets; ++TIdx)
					{
						const int32 TabIdx = FMath::Min(TIdx, 6);
						Bastion->SetTurretAimInstant(TIdx, BroadsideYaws[TabIdx], BroadsidePitches[TabIdx]);
						GSpaceOps.ActiveTurrets.Add({Bastion, TIdx, BroadsideYaws[TabIdx], BroadsidePitches[TabIdx], true});

						FVector MuzzleCm;
						FVector AimDir;
						if (ComputeTurretAimRayWorld(Bastion, TIdx, BroadsideYaws[TabIdx], BroadsidePitches[TabIdx], MuzzleCm, AimDir))
						{
							const FVector AimGoalCm = ((TIdx % 2) == 0) ? TargetRaiderACm : TargetRaiderBCm;
							AddLaserTracerVolley(MuzzleCm, AimGoalCm, 3, 2.0, FLinearColor(1.0f, 0.74f, 0.24f));
						}
					}
					if (RaiderA)
					{
						GSpaceOps.ActiveShieldImpacts.Add({RaiderA, TargetRaiderACm, 1.0, true});
					}
					if (RaiderB)
					{
						GSpaceOps.ActiveShieldImpacts.Add({RaiderB, TargetRaiderBCm, 0.9, false});
					}

					EyeCm = Bastion->FromShipM(FVector(165.0, 118.0, 46.0));
					TargetCm = Bastion->FromShipM(FVector(-4.0, 24.0, 14.0));
					EyeUp = Orb.Up;
					Ctx.ActiveShip = Bastion;
				}
			}
			else if (Shot.Domain == ESpaceOpsDomain::HyperspaceWarpTunnel)
			{
				// Shot 7: Hyperspace Jump Warp Drive — Wyvern V7 tearing through deep space with ASpaceSky Warp=0.90
				// radial star-streaks + 32 symmetric quantum slipstream streaks + bright cyan-white bow jump flare!
				const FVector WarpNose = (Orb.East * 0.92 + Orb.SunHoriz * 0.39).GetSafeNormal();
				GSpaceOps.ActiveWarpAhead = WarpNose;

				ASpaceShip* Wyvern = SpawnOrbitalV7Ship(
					Ctx.World, ArdenBody, TEXT("wyvern_v7"), Orb.OriginCm, WarpNose, Orb.Up, 1.0);
				if (Wyvern)
				{
					const FVector ShipFwd = Wyvern->GetActorForwardVector().GetSafeNormal();
					const FVector ShipRight = Wyvern->GetActorRightVector().GetSafeNormal();
					const FVector ShipUp = Wyvern->GetActorUpVector().GetSafeNormal();

					// Moderated cyan-white jump-drive singularity glow ahead of Wyvern's bow (zero bloom washout)
					const FVector BowGlowCm = Wyvern->FromShipM(FVector(19.0, 0.0, 0.4));
					GSpaceOps.ActiveGlints.Add({BowGlowCm, 460.0, FLinearColor(0.52f, 0.92f, 1.0f), 2.8});
					SpawnShowcasePointLight(
						Ctx.World, Wyvern->FromShipM(FVector(15.5, 0.0, 1.2)),
						FLinearColor(0.45f, 0.88f, 1.0f), 180000.f, 3400.f, 32.f);

					// 32 deterministic radial cyan-white hyperspace slipstream streaks rushing around the hull
					for (int32 RingIdx = 0; RingIdx < 32; ++RingIdx)
					{
						const double AngleRad = static_cast<double>(RingIdx) * (2.0 * PI / 32.0);
						const double RadiusM = 7.5 + static_cast<double>((RingIdx * 7) % 5) * 4.2;
						const double FwdOffM = -14.0 + static_cast<double>((RingIdx * 13) % 11) * 5.2;
						const FVector StreakPosCm = Wyvern->GetActorLocation()
							+ ShipFwd * (FwdOffM * 100.0)
							+ ShipRight * (FMath::Cos(AngleRad) * RadiusM * 100.0)
							+ ShipUp * (FMath::Sin(AngleRad) * RadiusM * 100.0);
						const FLinearColor StreakCol = ((RingIdx % 3) == 0)
							? FLinearColor(0.88f, 0.96f, 1.0f)
							: FLinearColor(0.32f, 0.78f, 1.0f);
						GSpaceOps.ActiveBolts.Add({StreakPosCm, -ShipFwd * 165000.0, 0.95, StreakCol});
					}
					GSpaceOps.Telemetry.bWarpTunnelVerified = true;

					EyeCm = Wyvern->FromShipM(FVector(-21.0, -10.5, 4.8));
					TargetCm = Wyvern->FromShipM(FVector(16.0, 0.0, 0.5));
					EyeUp = ShipUp;
					Ctx.ActiveShip = Wyvern;
				}
			}
			else if (Shot.Domain == ESpaceOpsDomain::AtmosphericReentryDescent)
			{
				// Shot 8: Seamless Atmospheric Re-Entry Descent Over Arden (3.8 km over sunlit alpine mountains, valleys & clouds)
				const FVector DescentHoriz = (Orb.East * 0.85 + Orb.SunHoriz * 0.52).GetSafeNormal();
				const FVector DescentNose = (DescentHoriz * 0.94 - Orb.Up * 0.34).GetSafeNormal();
				const FVector DescentRight = FVector::CrossProduct(Orb.Up, DescentNose).GetSafeNormal();
				const FVector DescentUp = (FVector::CrossProduct(DescentNose, DescentRight).GetSafeNormal() * 0.98
					- DescentRight * 0.20).GetSafeNormal();

				ASpaceShip* Wyvern = SpawnOrbitalV7Ship(
					Ctx.World, ArdenBody, TEXT("wyvern_v7"), Orb.OriginCm, DescentNose, DescentUp, 0.90);
				if (Wyvern)
				{
					// Subtle warm amber-gold atmospheric compression rim light along the nose/belly leading edge
					SpawnShowcasePointLight(
						Ctx.World, Wyvern->FromShipM(FVector(10.5, 0.0, -1.8)),
						FLinearColor(1.0f, 0.56f, 0.22f), 210000.f, 2400.f, 28.f);
					GSpaceOps.ActiveGlints.Add({Wyvern->FromShipM(FVector(12.2, 0.0, -1.1)), 320.0, FLinearColor(1.0f, 0.62f, 0.24f), 2.2});
					GSpaceOps.Telemetry.bReentryVerified = true;

					const FVector ReentryCamRight = FVector::CrossProduct(Orb.Up, DescentHoriz).GetSafeNormal();
					EyeCm = Orb.OriginCm - DescentHoriz * 2280.0 - ReentryCamRight * 1380.0 + Orb.Up * 1220.0;
					TargetCm = Orb.OriginCm + DescentHoriz * 420.0 - Orb.Up * 260.0;
					EyeUp = Orb.Up;
					Ctx.ActiveShip = Wyvern;
				}
			}
			else if (Shot.Domain == ESpaceOpsDomain::HighportCapitalHangarInterior)
			{
				// Live UE 5.8 V6.5 HIGHPORT Internal Capital Hangar Bay (`orb4_capital_hangar_bay_64m`) + parked Wyvern V7
				const FVector StationFwd = (Orb.SunHoriz * 0.78 + Orb.East * 0.62).GetSafeNormal();
				const FString HighportSlug = ASpaceSite::Exists(TEXT("v6_mega_everus_megascale_highport"))
					? TEXT("v6_mega_everus_megascale_highport") : TEXT("station");
				ASpaceSite* Highport = SpawnOrbitalStation(
					Ctx.World, HighportSlug, FSpaceSystem::Station, TEXT("HIGHPORT"), Orb.OriginCm, StationFwd, Orb.Up);
				Ctx.ActiveSite = Highport;
				if (Highport)
				{
					const FVector DeckUp = Highport->GetActorUpVector().GetSafeNormal();
					const FVector ShipPosCm = Highport->ToWorld(FVector(-246.0, 1.5, -8.64 + 2.35));
					const FVector ShipNose = Highport->ToWorldDirection(FVector(1.0, 0.0, 0.0));
					ASpaceShip* Wyvern = SpawnOrbitalV7Ship(
						Ctx.World, ArdenBody, TEXT("wyvern_v7"), ShipPosCm, ShipNose, DeckUp, 0.0);
					if (Wyvern)
					{
						Wyvern->SnapParts(1.0, 0.0);
						Wyvern->SetLightChannel(ASpaceShip::ELightChannel::GearFloods, 1);
						Ctx.ActiveShip = Wyvern;
					}
					// Overhead bay key & warm bulkhead fill matching the 64m Capital Hangar lighting
					SpawnShowcasePointLight(
						Ctx.World, Highport->ToWorld(FVector(-254.0, -4.0, 6.5)),
						FLinearColor(1.0f, 0.90f, 0.76f), 420000.f, 4800.f, 120.f);
					SpawnShowcasePointLight(
						Ctx.World, Highport->ToWorld(FVector(-226.0, 3.0, 5.5)),
						FLinearColor(0.84f, 0.92f, 1.0f), 320000.f, 4400.f, 100.f);
					EyeCm = Highport->ToWorld(FVector(-273.0, -10.5, -3.6));
					TargetCm = Highport->ToWorld(FVector(-224.0, 1.2, -5.0));
					EyeUp = DeckUp;
				}
			}
			else if (Shot.Domain == ESpaceOpsDomain::HighportGalleriaConcourseInterior)
			{
				// Live UE 5.8 V6.5 HIGHPORT Pressurized Galleria Concourse (`orb4_pressurized_galleria_concourse_48m`)
				const FVector StationFwd = (Orb.SunHoriz * 0.78 + Orb.East * 0.62).GetSafeNormal();
				const FString HighportSlug = ASpaceSite::Exists(TEXT("v6_mega_everus_megascale_highport"))
					? TEXT("v6_mega_everus_megascale_highport") : TEXT("station");
				ASpaceSite* Highport = SpawnOrbitalStation(
					Ctx.World, HighportSlug, FSpaceSystem::Station, TEXT("HIGHPORT"), Orb.OriginCm, StationFwd, Orb.Up);
				Ctx.ActiveSite = Highport;
				if (Highport)
				{
					const FVector DeckUp = Highport->GetActorUpVector().GetSafeNormal();
					// Warm architectural chandelier pools along the 48m pressurized Galleria spine
					SpawnShowcasePointLight(
						Ctx.World, Highport->ToWorld(FVector(-205.5, 0.0, -0.5)),
						FLinearColor(1.0f, 0.90f, 0.74f), 240000.f, 2800.f, 80.f);
					SpawnShowcasePointLight(
						Ctx.World, Highport->ToWorld(FVector(-192.0, 0.0, -0.2)),
						FLinearColor(1.0f, 0.92f, 0.78f), 280000.f, 3200.f, 90.f);
					SpawnShowcasePointLight(
						Ctx.World, Highport->ToWorld(FVector(-178.5, 0.0, -0.5)),
						FLinearColor(0.95f, 0.92f, 0.86f), 220000.f, 2800.f, 80.f);
					EyeCm = Highport->ToWorld(FVector(-211.5, -4.4, -5.8));
					TargetCm = Highport->ToWorld(FVector(-184.0, 1.2, -6.2));
					EyeUp = DeckUp;
				}
			}

			GSpaceOps.Telemetry.BoltsRendered += GSpaceOps.ActiveBolts.Num();

			const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
			if (ACameraActor* CamPtr = GSpaceOps.ShowcaseCamera.Get())
			{
				CamPtr->SetActorLocationAndRotation(EyeCm, FRotationMatrix::MakeFromXZ(LookDir, EyeUp).Rotator());
				if (UCameraComponent* CamComp = CamPtr->GetCameraComponent())
				{
					CamComp->SetFieldOfView(Shot.FovDeg);
				}
				if (ActivePC && ActivePC->GetViewTarget() != CamPtr)
				{
					ActivePC->SetViewTarget(CamPtr);
				}
			}

			ApplySpaceLightingAndExposure(Ctx.World, EyeCm, Shot);
			EmitPerFrameSpaceEffects(Ctx.World);
			TriggerCaptureCombatVfx(Ctx.World, true);

			GSpaceOps.SubPhase = 1;
			GSpaceOps.SubClock = 0.0;
			GSpaceOps.QuietClock = 0.0;
			GSpaceOps.bRecapturedSky = false;
			GSpaceOps.bLoggedTimeout = false;
		}
		else if (GSpaceOps.SubPhase == 1)
		{
			if (ACameraActor* CamPtr = GSpaceOps.ShowcaseCamera.Get())
			{
				const FVector CamLocCm = CamPtr->GetActorLocation();
				if (ASpaceShip* MfdShip = GSpaceOps.ActiveMfdShip.Get())
				{
					for (int32 MfdIdx = 0; MfdIdx < MfdShip->CockpitMfdCount(); ++MfdIdx)
					{
						if (USpaceDiegeticScreenComponent* MfdComp = MfdShip->CockpitMfd(MfdIdx))
						{
							MfdComp->SetPowered(true);
							MfdComp->SetFocused(true);
						}
					}
					// Only tick explicitly if actor tick is off; otherwise ASpaceShip::Tick already ticks MFDs cleanly
					// once per frame with 1-MFD-per-frame staggering (matching Wyvern Shot 8).
					if (!MfdShip->IsActorTickEnabled())
					{
						MfdShip->TickCockpitMfds(FMath::Max(DeltaSeconds, 0.05f), CamLocCm);
					}
				}
				ApplySpaceLightingAndExposure(Ctx.World, CamLocCm, Shot);
			}

			for (const FTurretFireRecord& TRec : GSpaceOps.ActiveTurrets)
			{
				if (ASpaceShip* ShipPtr = TRec.Ship.Get())
				{
					ShipPtr->SetTurretAimInstant(TRec.TurretIndex, TRec.YawDeg, TRec.PitchDeg);
				}
			}

			// Emit per-frame engine plumes, laser bolts, quantum slipstream streaks & beacons cleanly every tick!
			EmitPerFrameSpaceEffects(Ctx.World);

			if (!GSpaceOps.bRecapturedSky && GSpaceOps.SubClock >= 0.6)
			{
				if (ASkyLight* SkyPtr = GSpaceOps.SceneSkyLight.Get())
				{
					if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
					{
						SkyComp->RecaptureSky();
					}
				}
				GSpaceOps.bRecapturedSky = true;
			}

			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GSpaceOps.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bPlanetReady = !ArdenBody || (ArdenBody->IsSettled() && ArdenBody->NumChunks() > 16);
			const bool bReady = (GSpaceOps.SubClock >= 1.8) && !bCompiling && bPlanetReady;
			if (bReady)
			{
				GSpaceOps.QuietClock += DeltaSeconds;
			}
			else
			{
				GSpaceOps.QuietClock = 0.0;
			}

			const bool bTimedOut = (GSpaceOps.SubClock > 120.0);
			if (bTimedOut && !GSpaceOps.bLoggedTimeout)
			{
				GSpaceOps.bLoggedTimeout = true;
				UE_LOG(LogSpaceSpaceOpsShowcase, Warning,
					TEXT("[space_ops_live] %s settle cap reached after %.0fs"), *Shot.FileName, GSpaceOps.SubClock);
			}

			if (GSpaceOps.QuietClock >= 2.2 || bTimedOut)
			{
				// Re-trigger live muzzle flashes, turret recoil, bursts & cyan shield-impact flares right on capture!
				// Note: cockpit MFDs already rendered cleanly during the SubPhase 1 settle window; avoid invoking
				// ReadPixels() or redundant same-frame RT draws right before FScreenshotRequest::RequestScreenshot!
				EmitPerFrameSpaceEffects(Ctx.World);
				TriggerCaptureCombatVfx(Ctx.World, false);

				GSpaceOps.PendingPath = GSpaceOps.ShotDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*GSpaceOps.ShotDir, true);
				IFileManager::Get().Delete(*GSpaceOps.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GSpaceOps.PendingPath, false, false);
				GSpaceOps.SubPhase = 2;
				GSpaceOps.SubClock = 0.0;
			}
		}
		else if (GSpaceOps.SubPhase == 2)
		{
			// Keep per-frame VFX alive until screenshot write completes!
			EmitPerFrameSpaceEffects(Ctx.World);

			const bool bWritten = IFileManager::Get().FileSize(*GSpaceOps.PendingPath) > 0;
			if (!bWritten && GSpaceOps.SubClock < 20.0)
			{
				return;
			}

			if (bWritten)
			{
				++GSpaceOps.Telemetry.ShotsCaptured;
			}
			else
			{
				++GSpaceOps.Telemetry.Failures;
			}
			GSpaceOps.Telemetry.ShotFiles.Add(Shot.FileName);
			GSpaceOps.Telemetry.ShotLabels.Add(Shot.Label);
			GSpaceOps.Telemetry.ShotStatuses.Add(bWritten ? TEXT("ok") : TEXT("FAILED"));

			UE_LOG(LogSpaceSpaceOpsShowcase, Display,
				TEXT("[space_ops_live] shot %s (%s) | %s"),
				*Shot.FileName,
				bWritten ? TEXT("ok") : TEXT("FAILED"),
				*Shot.Label);

			if (Shot.Domain == ESpaceOpsDomain::HalcyonOrbitalBridgeHud)
			{
				if (ASpaceShip* MfdShip = GSpaceOps.ActiveMfdShip.Get())
				{
					const FVector CamLocCm = GSpaceOps.ShowcaseCamera.IsValid()
						? GSpaceOps.ShowcaseCamera->GetActorLocation()
						: FVector::ZeroVector;
					for (int32 MfdIdx = 0; MfdIdx < MfdShip->CockpitMfdCount(); ++MfdIdx)
					{
						if (USpaceDiegeticScreenComponent* MfdComp = MfdShip->CockpitMfd(MfdIdx))
						{
							UE_LOG(LogSpaceSpaceOpsShowcase, Display, TEXT("[space_ops_live] Shot4 %s"),
								*MfdComp->FormatDiagnostics(MfdIdx == 0 ? TEXT("MFD0") : TEXT("MFD1"), CamLocCm));
						}
					}
				}
			}

			++GSpaceOps.ShotIdx;
			GSpaceOps.SubPhase = 0;
			GSpaceOps.SubClock = 0.0;
		}
	}
} // namespace SpaceSpaceOpsShowcaseDetail
