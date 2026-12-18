// Standalone Live UE 5.8.4 Track S-FULL Articulated V7 Ship Systems & Crew Action Showcase (-PlanetShipSystemsShowcase).
// Suite #12 — Seam C standalone translation unit (zero edits to SpaceKitTest.cpp / SpaceGameMode.cpp).
//
// Proves all 165 live articulated V7 .uassets (8/8 split ships, 76 moving sub-parts, 16 split turrets w/ glass
// optics, 6/6 sliding SharedDoors w/ non-Nanite glass viewports, 4-channel exterior/interior lights, 3D Star-Citizen
// cockpit MFDs, and live MetaHuman crew boarding/stations) IN MOTION on real Fort Halcyon (arden_loc_25) concrete
// tarmac & Arden highland terrain (ZERO /Engine/BasicShapes/Cube ground and ZERO WorldGridMaterial!).
//
// Captures 8 crisp live UE 5.8.4 Vulkan SM6 shots (`ship_sys_live_1.png` .. `ship_sys_live_8.png`),
// writes `Saved/Screenshots/ShipSystemsLive/ship_sys_live_report.json` (+ `Saved/Reports/ship_sys_live_report.json`),
// logs `[ship_sys_live] shot ship_sys_live_i.png (ok) | ...` per shot, and emits final sentinel `[ship_sys_live] done`:
//   1. ship_sys_live_1.png : Wyvern V7 Articulated Boarding Ramp, Extended Gear, Slewed Turret & MetaHuman Boarding
//   2. ship_sys_live_2.png : Shrike V7 Open Bubble Canopy, Boarding Ladder & Dorsal S1 Service Hatch
//   3. ship_sys_live_3.png : Halcyon V7 Split Articulated Turrets Slewed & Fired + Stern Cargo Ramp Deployed
//   4. ship_sys_live_4.png : Bastion V7 156 m Capital Carrier Open Bow/Stern Hangar Gates & 6+ Slewed Barbettes
//   5. ship_sys_live_5.png : Foundry V7 & Sovereign V7 Articulated Mining/Salvage Ramps & Slewed Defensive Turrets
//   6. ship_sys_live_6.png : Live Articulated SharedDoors Bulkhead Action (Half-Open Sliding Leaves + Glass Viewports)
//   7. ship_sys_live_7.png : Night Ops Star-Citizen Ship Lighting (Floodlights, Landing Beams, Nav Strobes & Cockpit Glow)
//   8. ship_sys_live_8.png : Live MetaHuman Crew Aboard Ship Stations (Seated Pilot + Tactical Officer + 3D Cockpit MFDs)
//
// Coordinator Seam C hook (~8 lines in SpaceKitTest.cpp):
//   namespace SpaceShipSystemsShowcaseDetail { struct FContext { ... }; void Tick(FContext& Ctx, float DeltaSeconds); }
//   if (FParse::Param(FCommandLine::Get(), TEXT("PlanetShipSystemsShowcase"))) { ... Tick(Ctx, DeltaSeconds); return; }

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "CollisionQueryParams.h"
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
#include "SpaceCharacter.h"
#include "SpaceDiegeticScreen.h"
#include "SpaceNpcSchedule.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"
#include "SpaceSite.h"
#include "SpaceSky.h"
#include "SpaceSystem.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceShipSystemsShowcase, Display, All);

namespace SpaceShipSystemsShowcaseDetail
{
#ifndef SPACE_SHIP_SYSTEMS_SHOWCASE_CONTEXT_DEFINED
#define SPACE_SHIP_SYSTEMS_SHOWCASE_CONTEXT_DEFINED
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

#ifndef SPACE_SHIP_SYSTEMS_SHOWCASE_TELEMETRY_DEFINED
#define SPACE_SHIP_SYSTEMS_SHOWCASE_TELEMETRY_DEFINED
	struct FTelemetry
	{
		int32 ShotsCaptured = 0;
		int32 ExpectedShots = 8;
		TArray<FString> ShipsTested;
		int32 MovingPartsTotal = 0;
		int32 TurretsSlewed = 0;
		int32 TurretShotsFired = 0;
		double MaxTurretRecoilM = 0.0;
		int32 SharedDoorsAnimated = 0;
		int32 MfdCount = 0;
		int32 CrewSpawned = 0;
		int32 Failures = 0;
		TArray<FString> ShotFiles;
		TArray<FString> ShotLabels;
		TArray<FString> ShotShipIds;
		TArray<FString> ShotStatuses;
	};
#endif

	static constexpr int32 ExpectedShotTotal = 8;

	static const TCHAR* GShotFileNames[ExpectedShotTotal] = {
		TEXT("ship_sys_live_1.png"),
		TEXT("ship_sys_live_2.png"),
		TEXT("ship_sys_live_3.png"),
		TEXT("ship_sys_live_4.png"),
		TEXT("ship_sys_live_5.png"),
		TEXT("ship_sys_live_6.png"),
		TEXT("ship_sys_live_7.png"),
		TEXT("ship_sys_live_8.png"),
	};

	static const TCHAR* GShotLabels[ExpectedShotTotal] = {
		TEXT("Wyvern V7 Articulated Boarding Ramp, Extended Gear, Slewed Turret & MetaHuman Boarding"),
		TEXT("Shrike V7 Open Bubble Canopy, Boarding Ladder & Dorsal S1 Service Hatch"),
		TEXT("Halcyon V7 Split Articulated Turrets Slewed & Fired + Stern Cargo Ramp Deployed"),
		TEXT("Bastion V7 156 m Capital Carrier Open Bow/Stern Hangar Gates & 6+ Slewed Barbettes"),
		TEXT("Foundry V7 & Sovereign V7 Articulated Mining/Salvage Ramps & Slewed Defensive Turrets"),
		TEXT("Halcyon V7 Live SharedDoors Bulkhead Action (Half-Open Sliding Leaves + Glass Viewports)"),
		TEXT("Night Ops Ship Exterior Lighting (Floodlights, Landing Beams, Nav Strobes & Cockpit Glow)"),
		TEXT("Halcyon V7 Live MetaHuman Bridge Crew & Interactive 3D Star-Citizen Cockpit MFDs"),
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
		if (T.ShipsTested.Num() < 6)
		{
			OutErrors.Add(FString::Printf(
				TEXT("ships_tested must cover at least 6 V7 ship classes (got %d)"), T.ShipsTested.Num()));
		}
		if (T.MovingPartsTotal <= 0)
		{
			OutErrors.Add(FString::Printf(
				TEXT("moving_parts_total must be > 0 (got %d)"), T.MovingPartsTotal));
		}
		if (T.TurretsSlewed <= 0)
		{
			OutErrors.Add(FString::Printf(
				TEXT("turrets_slewed must be > 0 (got %d)"), T.TurretsSlewed));
		}
		if (T.SharedDoorsAnimated <= 0)
		{
			OutErrors.Add(FString::Printf(
				TEXT("shared_doors_animated must be > 0 (got %d)"), T.SharedDoorsAnimated));
		}
		if (T.MfdCount <= 0)
		{
			OutErrors.Add(FString::Printf(
				TEXT("mfd_count must be > 0 (got %d)"), T.MfdCount));
		}
		if (T.CrewSpawned <= 0)
		{
			OutErrors.Add(FString::Printf(
				TEXT("crew_spawned must be > 0 (got %d)"), T.CrewSpawned));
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
		RootObj->SetStringField(TEXT("schema"), TEXT("spacegame_ship_systems_live_report_v1"));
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
		RootObj->SetNumberField(TEXT("moving_parts_total"), T.MovingPartsTotal);
		RootObj->SetNumberField(TEXT("turrets_slewed"), T.TurretsSlewed);
		RootObj->SetNumberField(TEXT("turret_shots_fired"), T.TurretShotsFired);
		RootObj->SetNumberField(TEXT("max_turret_recoil_m"), T.MaxTurretRecoilM);
		RootObj->SetNumberField(TEXT("shared_doors_animated"), T.SharedDoorsAnimated);
		RootObj->SetNumberField(TEXT("mfd_count"), T.MfdCount);
		RootObj->SetNumberField(TEXT("crew_spawned"), T.CrewSpawned);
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
			Entry->SetStringField(TEXT("ship_id"), T.ShotShipIds.IsValidIndex(Idx) ? T.ShotShipIds[Idx] : FString());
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
		enum class EShipSysShotDomain : uint8
		{
			WyvernRampAndBoarding = 0,
			ShrikeCanopyLadderServiceHatch,
			HalcyonTurretsAndSternRamp,
			BastionCapitalHangarAndBarbettes,
			FoundryAndSovereignRampsTurrets,
			HalcyonSharedDoorsHalfOpen,
			NightOpsExteriorLighting,
			HalcyonBridgeCrewAndMfds,
		};

		struct FShipSysShotSpec
		{
			FString FileName;
			FString Label;
			FString PrimaryShipId;
			EShipSysShotDomain Domain = EShipSysShotDomain::WyvernRampAndBoarding;
			float FovDeg = 46.f;
			double SunElevDeg = 24.0;
			double SunAzimuthOffsetDeg = 132.0;
			bool bIndoorShot = false;
			bool bNightShot = false;
			float MinEVOverride = -1.0f;
			float MaxEVOverride = -1.0f;
		};

		struct FTurretAimRecord
		{
			TWeakObjectPtr<ASpaceShip> Ship;
			int32 TurretIndex = 0;
			double YawDeg = 0.0;
			double PitchDeg = 0.0;
			bool bFireBeforeCapture = false;
		};

		struct FDoorPoseRecord
		{
			TWeakObjectPtr<ASpaceShip> Ship;
			int32 DoorIndex = 0;
			double TargetAlpha = 0.45;
		};

		struct FShipSysShowcaseState
		{
			bool bInitialized = false;
			uint64 LastTickFrame = MAX_uint64;
			FString ShotDir;

			TWeakObjectPtr<APlanetActor> ArdenPlanet;
			TWeakObjectPtr<ACameraActor> ShowcaseCamera;
			bool bOwnedCamera = false;
			TWeakObjectPtr<ASpaceCharacter> HiddenWalker;
			TWeakObjectPtr<ASpaceShip> HiddenPlayerShip;
			TWeakObjectPtr<ASkyLight> SceneSkyLight;
			TWeakObjectPtr<ADirectionalLight> SceneSunLight;
			TWeakObjectPtr<ASpaceSky> SceneSpaceSky;

			FVector AnchorGroundCm = FVector::ZeroVector;
			FVector AnchorUp = FVector::UpVector;
			FVector AnchorNorth = FVector::ForwardVector;
			TWeakObjectPtr<ASpaceSite> FortHalcyonSite;

			TArray<TWeakObjectPtr<ASpaceShip>> StagedShips;
			TArray<TWeakObjectPtr<ASpaceNpc>> StagedCrew;
			TArray<TWeakObjectPtr<APointLight>> StagedLights;
			TArray<FTurretAimRecord> ActiveTurretPoses;
			TArray<FDoorPoseRecord> ActiveDoorPoses;
			TWeakObjectPtr<ASpaceShip> ActiveMfdShip;

			TArray<FShipSysShotSpec> Shots;
			int32 ShotIdx = 0;
			int32 SubPhase = 0; // 0 = stage shot, 1 = settle + maintain poses/MFDs, 2 = await PNG write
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
			float SavedSunIntensity = 10.0f;
			bool bCapturedSavedSun = false;

			FTelemetry Telemetry;
		};

		static FShipSysShowcaseState GShipSys;

		static void RecordUniqueShipTested(const FString& ShipId)
		{
			if (!ShipId.IsEmpty() && !GShipSys.Telemetry.ShipsTested.Contains(ShipId))
			{
				GShipSys.Telemetry.ShipsTested.Add(ShipId);
			}
		}

		static void FindFlatHighlandAnchor(
			APlanetActor* PlanetBody,
			FVector& OutGroundCm,
			FVector& OutUp,
			FVector& OutNorth)
		{
			OutGroundCm = FVector::ZeroVector;
			OutUp = FVector::UpVector;
			OutNorth = FVector::ForwardVector;
			if (!PlanetBody)
			{
				return;
			}

			const planet::TerrainModel& TModel = PlanetBody->Terrain();
			const double RadM = TModel.radiusM();
			const double StepRad = 220.0 / FMath::Max(RadM, 1000.0);
			planet::Vec3d BestDir(1.0, 0.0, 0.0);
			double BestSlope = 1.0e9;
			bool bFound = false;

			for (int32 LatIdx = -3; LatIdx <= 3; ++LatIdx)
			{
				const double Lat = static_cast<double>(LatIdx) * 0.22;
				const double CosLat = FMath::Cos(Lat);
				const double SinLat = FMath::Sin(Lat);
				for (int32 LonIdx = 0; LonIdx < 16; ++LonIdx)
				{
					const double Lon = static_cast<double>(LonIdx) * (2.0 * PI / 16.0);
					const planet::Vec3d Dir = planet::normalized(
						planet::Vec3d(CosLat * FMath::Cos(Lon), CosLat * FMath::Sin(Lon), SinLat));
					const double H0 = TModel.heightAt(Dir);
					if (H0 <= 8.0)
					{
						continue;
					}
					const planet::Vec3d Pole = FMath::Abs(Dir.z) < 0.999
						? planet::Vec3d(0.0, 0.0, 1.0)
						: planet::Vec3d(1.0, 0.0, 0.0);
					const planet::Vec3d NorthVec = planet::normalized(
						planet::cross(Dir, planet::normalized(planet::cross(Pole, Dir))));
					const planet::Vec3d EastVec = planet::normalized(planet::cross(NorthVec, Dir));
					double MaxDiff = 0.0;
					const planet::Vec3d ProbeDirs[4] = {NorthVec, -NorthVec, EastVec, -EastVec};
					for (int32 PIdx = 0; PIdx < 4; ++PIdx)
					{
						const double Hn = TModel.heightAt(planet::normalized(Dir + ProbeDirs[PIdx] * StepRad));
						MaxDiff = FMath::Max(MaxDiff, FMath::Abs(Hn - H0));
					}
					if (MaxDiff < BestSlope)
					{
						BestSlope = MaxDiff;
						BestDir = Dir;
						bFound = true;
					}
				}
			}

			if (!bFound)
			{
				return;
			}

			const double BestH = TModel.heightAt(BestDir);
			OutGroundCm = PlanetBody->FromPlanetM(BestDir * (RadM + BestH));
			OutUp = PlanetUnreal::Direction(BestDir).GetSafeNormal();
			const planet::Vec3d Pole = FMath::Abs(BestDir.z) < 0.999
				? planet::Vec3d(0.0, 0.0, 1.0)
				: planet::Vec3d(1.0, 0.0, 0.0);
			const planet::Vec3d NorthDir = planet::normalized(
				planet::cross(BestDir, planet::normalized(planet::cross(Pole, BestDir))));
			OutNorth = PlanetUnreal::Direction(NorthDir).GetSafeNormal();
		}

		static bool TraceWalkableSurfaceCm(
			UWorld* InWorld,
			const FVector& RefWorldCm,
			const FVector& UpAxis,
			const TArray<AActor*>& IgnoreActors,
			FVector& OutSurfaceCm,
			const double ProbeUpCm = 240.0,
			const double ProbeDownCm = 320.0)
		{
			OutSurfaceCm = RefWorldCm;
			if (!InWorld)
			{
				return false;
			}
			FCollisionQueryParams Params(FName(TEXT("ShipSysShowcaseGroundTrace")), true);
			for (AActor* Ign : IgnoreActors)
			{
				if (Ign)
				{
					Params.AddIgnoredActor(Ign);
				}
			}
			const FVector StartCm = RefWorldCm + UpAxis * ProbeUpCm;
			const FVector EndCm = RefWorldCm - UpAxis * ProbeDownCm;
			FHitResult FloorHit;
			if (InWorld->LineTraceSingleByChannel(FloorHit, StartCm, EndCm, ECC_Visibility, Params)
				&& !FloorHit.bStartPenetrating
				&& FVector::DotProduct(FloorHit.ImpactNormal, UpAxis) > 0.65)
			{
				OutSurfaceCm = FloorHit.ImpactPoint;
				return true;
			}
			return false;
		}

		static void SpawnShowcasePointLight(
			UWorld* InWorld,
			const FVector& WorldCm,
			const FLinearColor& LightColor,
			const float Lumens,
			const float AttenuationRadiusCm,
			const float SourceRadiusCm = 14.f)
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
					GShipSys.StagedLights.Add(LightActor);
				}
			}
		}

		static void CleanupShotActors()
		{
			GShipSys.ActiveTurretPoses.Reset();
			GShipSys.ActiveDoorPoses.Reset();
			GShipSys.ActiveMfdShip.Reset();

			for (TWeakObjectPtr<ASpaceNpc>& WeakNpc : GShipSys.StagedCrew)
			{
				if (ASpaceNpc* CrewPtr = WeakNpc.Get())
				{
					CrewPtr->Destroy();
				}
			}
			GShipSys.StagedCrew.Reset();

			for (TWeakObjectPtr<APointLight>& WeakLight : GShipSys.StagedLights)
			{
				if (APointLight* LightPtr = WeakLight.Get())
				{
					LightPtr->Destroy();
				}
			}
			GShipSys.StagedLights.Reset();

			for (TWeakObjectPtr<ASpaceShip>& WeakShip : GShipSys.StagedShips)
			{
				if (ASpaceShip* ShipPtr = WeakShip.Get())
				{
					ShipPtr->Destroy();
				}
			}
			GShipSys.StagedShips.Reset();
		}

		static void ApplyShowcaseLightingAndExposure(
			UWorld* InWorld,
			const FVector& EyeCm,
			const FVector& EyeUp,
			const FVector& LookDir,
			const double SunElevDeg,
			const double SunAzimuthOffsetDeg,
			const bool bIndoorShot,
			const bool bNightShot,
			const float MinEVOverride = -1.0f,
			const float MaxEVOverride = -1.0f)
		{
			const float TargetMinEV = (MinEVOverride > 0.0f)
				? MinEVOverride
				: (bNightShot ? 6.1f : (bIndoorShot ? 8.8f : 12.2f));
			const float TargetSkyInt = bNightShot ? 0.28f : (bIndoorShot ? 0.52f : 1.65f);

			if (InWorld)
			{
				for (TActorIterator<APostProcessVolume> It(InWorld); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						if (!GShipSys.bCapturedSavedExposure)
						{
							GShipSys.SavedExposureMinEV = Vol->Settings.AutoExposureMinBrightness;
							GShipSys.SavedExposureMaxEV = Vol->Settings.AutoExposureMaxBrightness;
							GShipSys.bSavedOverrideMaxEV = Vol->Settings.bOverride_AutoExposureMaxBrightness;
							GShipSys.bCapturedSavedExposure = true;
						}
						Vol->Settings.bOverride_AutoExposureMinBrightness = true;
						Vol->Settings.AutoExposureMinBrightness = TargetMinEV;
						if (MaxEVOverride > 0.0f)
						{
							Vol->Settings.bOverride_AutoExposureMaxBrightness = true;
							Vol->Settings.AutoExposureMaxBrightness = MaxEVOverride;
						}
						else
						{
							Vol->Settings.bOverride_AutoExposureMaxBrightness = GShipSys.bSavedOverrideMaxEV;
							Vol->Settings.AutoExposureMaxBrightness = GShipSys.SavedExposureMaxEV;
						}
						break;
					}
				}
			}

			if (ASkyLight* SkyPtr = GShipSys.SceneSkyLight.Get())
			{
				if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
				{
					if (!GShipSys.bCapturedSavedSky)
					{
						GShipSys.SavedSkyIntensity = SkyComp->Intensity;
						GShipSys.bCapturedSavedSky = true;
					}
					SkyComp->SetIntensity(TargetSkyInt);
				}
			}

			FVector FlatFwd = LookDir - EyeUp * FVector::DotProduct(LookDir, EyeUp);
			FlatFwd = FlatFwd.IsNearlyZero() ? FVector::ForwardVector : FlatFwd.GetSafeNormal();
			const FVector RightAxis = FVector::CrossProduct(EyeUp, FlatFwd).GetSafeNormal();
			const double AzRad = FMath::DegreesToRadians(SunAzimuthOffsetDeg);
			const double ElRad = FMath::DegreesToRadians(SunElevDeg);
			const FVector HorizSun = (FlatFwd * FMath::Cos(AzRad) + RightAxis * FMath::Sin(AzRad)).GetSafeNormal();
			const FVector ToSunDir = (HorizSun * FMath::Cos(ElRad) + EyeUp * FMath::Sin(ElRad)).GetSafeNormal();

			if (ADirectionalLight* SunPtr = GShipSys.SceneSunLight.Get())
			{
				UDirectionalLightComponent* SunComp = Cast<UDirectionalLightComponent>(SunPtr->GetLightComponent());
				if (!GShipSys.bCapturedSavedSun)
				{
					GShipSys.SavedSunRotation = SunPtr->GetActorRotation();
					GShipSys.SavedSunIntensity = SunComp ? SunComp->Intensity : 10.0f;
					GShipSys.bCapturedSavedSun = true;
				}
				SunPtr->SetActorRotation(FRotationMatrix::MakeFromXZ((-ToSunDir).GetSafeNormal(), EyeUp).Rotator());
				if (SunComp)
				{
					SunComp->SetIntensity(bNightShot ? 0.14f : GShipSys.SavedSunIntensity);
				}
			}

			if (ASpaceSky* SkyDome = GShipSys.SceneSpaceSky.Get())
			{
				SkyDome->Update(EyeCm, EyeCm + ToSunDir * 1.0e9, bNightShot ? 0.80 : 0.0, 0.0, LookDir);
			}
		}

		static void RestoreLightingAndExposure(UWorld* InWorld)
		{
			if (GShipSys.bCapturedSavedExposure && InWorld)
			{
				for (TActorIterator<APostProcessVolume> It(InWorld); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						Vol->Settings.AutoExposureMinBrightness = GShipSys.SavedExposureMinEV;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = GShipSys.bSavedOverrideMaxEV;
						Vol->Settings.AutoExposureMaxBrightness = GShipSys.SavedExposureMaxEV;
						break;
					}
				}
			}
			if (GShipSys.bCapturedSavedSky)
			{
				if (ASkyLight* SkyPtr = GShipSys.SceneSkyLight.Get())
				{
					if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
					{
						SkyComp->SetIntensity(GShipSys.SavedSkyIntensity);
						SkyComp->RecaptureSky();
					}
				}
			}
			if (GShipSys.bCapturedSavedSun)
			{
				if (ADirectionalLight* SunPtr = GShipSys.SceneSunLight.Get())
				{
					SunPtr->SetActorRotation(GShipSys.SavedSunRotation);
					if (UDirectionalLightComponent* SunComp = Cast<UDirectionalLightComponent>(SunPtr->GetLightComponent()))
					{
						SunComp->SetIntensity(GShipSys.SavedSunIntensity);
					}
				}
			}
		}

		/** Spawns a fully dressed V7 ASpaceShip with articulated moving sub-parts, turrets, SharedDoors, and MFDs. */
		static ASpaceShip* SpawnV7ShowcaseShip(
			UWorld* InWorld,
			const FString& ShipId,
			const FVector& SpawnWorldCm,
			const FRotator& SpawnRot)
		{
			if (!InWorld || ShipId.IsEmpty() || !SpaceShips::Has(ShipId))
			{
				return nullptr;
			}
			FActorSpawnParameters ShipParams;
			ShipParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceShip* ShipActor = InWorld->SpawnActor<ASpaceShip>(SpawnWorldCm, SpawnRot, ShipParams);
			if (!ShipActor)
			{
				return nullptr;
			}
			ShipActor->SetActorHiddenInGame(false);
			ShipActor->SetClass(ShipId);
			GShipSys.StagedShips.Add(ShipActor);
			RecordUniqueShipTested(ShipId);
			GShipSys.Telemetry.MovingPartsTotal += ShipActor->Class().Parts.Num();

			UE_LOG(LogSpaceShipSystemsShowcase, Display,
				TEXT("[ship_sys_live] spawned %s | hull=%s | parts=%d | turrets=%d | doors=%d"),
				*ShipId,
				*ShipActor->ResolvedHullMeshPath(),
				ShipActor->Class().Parts.Num(),
				ShipActor->ActiveTurretMountCount(),
				ShipActor->InteriorDoorCount());
			return ShipActor;
		}

		static ASpaceShip::FPad MakeFortHalcyonPad(
			const ASpaceSite* SitePtr,
			const int32 PadIndex,
			const FVector& FallbackSiteM,
			const double FallbackYawDeg,
			const double PadSizeM)
		{
			if (SitePtr && SitePtr->Pads().IsValidIndex(PadIndex))
			{
				ASpaceShip::FPad OutPad = SitePtr->Pads()[PadIndex];
				OutPad.SizeM = FMath::Max(OutPad.SizeM, PadSizeM);
				return OutPad;
			}

			ASpaceShip::FPad CustomPad;
			CustomPad.Place = 25;
			CustomPad.Name = TEXT("FORT HALCYON APRON");
			CustomPad.SizeM = PadSizeM;
			CustomPad.ClearM = 200.0;
			if (SitePtr)
			{
				CustomPad.CentreCm = SitePtr->ToWorld(FallbackSiteM);
				const FQuat YawQ(SitePtr->GetActorUpVector(), FMath::DegreesToRadians(FallbackYawDeg));
				CustomPad.Nose = YawQ.RotateVector(SitePtr->GetActorForwardVector()).GetSafeNormal();
				CustomPad.Up = SitePtr->GetActorUpVector().GetSafeNormal();
			}
			else
			{
				CustomPad.CentreCm = GShipSys.AnchorGroundCm;
				CustomPad.Nose = GShipSys.AnchorNorth;
				CustomPad.Up = GShipSys.AnchorUp;
			}
			return CustomPad;
		}

		static void RegisterAndApplyTurretAim(
			ASpaceShip* ShipPtr,
			const int32 TurretIndex,
			const double YawDeg,
			const double PitchDeg,
			const bool bFireBeforeCapture = false)
		{
			if (!ShipPtr || TurretIndex < 0 || TurretIndex >= ShipPtr->ActiveTurretMountCount())
			{
				return;
			}
			ShipPtr->SetTurretAimInstant(TurretIndex, YawDeg, PitchDeg);
			++GShipSys.Telemetry.TurretsSlewed;
			GShipSys.ActiveTurretPoses.Add({ShipPtr, TurretIndex, YawDeg, PitchDeg, bFireBeforeCapture});
		}

		/** Spawns a walking or standing MetaHuman crew member with GASP locomotion mocap and foot grounding. */
		static ASpaceNpc* SpawnCrewMemberWalking(
			UWorld* InWorld,
			const FString& Role,
			const uint32 Seed,
			const FVector& DesiredFloorCm,
			const FVector& FacingWorld,
			const FVector& UpAxis,
			const ESpaceLocomotionOverlay Overlay,
			const FVector2D& GroundVelMps,
			const FVector& LookAtWorldCm,
			const bool bTraceFloor,
			const TArray<AActor*>& GroundIgnoreActors)
		{
			if (!InWorld)
			{
				return nullptr;
			}
			const FVector SafeUp = UpAxis.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			FVector SafeFace = FacingWorld - SafeUp * FVector::DotProduct(FacingWorld, SafeUp);
			SafeFace = SafeFace.IsNearlyZero() ? FVector::ForwardVector : SafeFace.GetSafeNormal();

			FVector FloorCm = DesiredFloorCm;
			if (bTraceFloor)
			{
				FVector TracedCm = FloorCm;
				if (TraceWalkableSurfaceCm(InWorld, FloorCm, SafeUp, GroundIgnoreActors, TracedCm, 160.0, 220.0))
				{
					const double DeltaZ = FVector::DotProduct(TracedCm - FloorCm, SafeUp);
					if (DeltaZ >= -120.0 && DeltaZ <= 120.0)
					{
						FloorCm = TracedCm;
					}
				}
			}

			FActorSpawnParameters NpcParams;
			NpcParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceNpc* CrewActor = InWorld->SpawnActor<ASpaceNpc>(FloorCm, FRotator::ZeroRotator, NpcParams);
			if (!CrewActor)
			{
				return nullptr;
			}

			CrewActor->SetActorHiddenInGame(false);
			CrewActor->Stand(Role, Seed, FloorCm, SafeFace, SafeUp, -1);
			CrewActor->SetActorTickEnabled(false);

			if (USkeletalMeshComponent* BodyComp = CrewActor->BodyMesh())
			{
				BodyComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
				BodyComp->SetComponentTickEnabled(true);
				if (USpaceAnimInstance* AnimInst = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()))
				{
					AnimInst->Ride.bOn = false;
					AnimInst->bSealedHardSuitOptIn = false;
					AnimInst->GroundVelocity = GroundVelMps;
					AnimInst->Stance = ESpaceStance::Unarmed;

					FSpaceNpcAnimBridgeState& Br = AnimInst->Bridge;
					Br.bMetaHumanPipelineActive = true;
					Br.PlanetUpWorld = SafeUp;
					Br.DesiredGroundVelLocalCm = GroundVelMps * 100.0;
					Br.FacingYawDeltaRad = 0.0f;
					Br.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(Overlay);
					Br.bInSmartObjectSlot = false;
					Br.ActiveSlotKind = NAME_None;
					Br.bHasSeatHipTarget = false;
					Br.HandIKAlpha = 0.0f;
					Br.LookAtWorldCm = LookAtWorldCm;
					Br.bHasLookAtTarget = true;
					Br.Mood = ESpaceConversationMood::Neutral;
					Br.Gesture = ESpaceConversationGesture::IdleListen;
					Br.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
						ESpaceConversationMood::Neutral, false, ESpaceConversationGesture::IdleListen, 0.8f, false, 1.0f);
					Br.ViewerDistanceCm = 350.0f;
				}
			}

			GShipSys.StagedCrew.Add(CrewActor);
			++GShipSys.Telemetry.CrewSpawned;
			return CrewActor;
		}

		/** Spawns a seated MetaHuman crew member synced directly via ASpaceShip::SyncSeatedCrewAnimBridge(). */
		static ASpaceNpc* SpawnSeatedBridgeCrew(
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
			const FVector FacingShipNorm = SeatFacingShip.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			// Shift seated crew +0.14 m forward of raw chair pivot so shoulders/back clear armored seat bolsters!
			const FVector CalibratedSeatShipM = SeatFloorShipM + FacingShipNorm * 0.14;
			const FVector FloorCm = ShipPtr->FromShipM(CalibratedSeatShipM);
			const FVector FacingWorld = ShipPtr->GetActorTransform().TransformVectorNoScale(FacingShipNorm).GetSafeNormal();
			const FVector RightWorld = FVector::CrossProduct(ShipUp, FacingWorld).GetSafeNormal();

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
					// Refine seat pelvis elevation (+10 cm pedestal cushion) & ergonomic HOTAS/console reach
					// so forearms bend naturally onto the throttle/stick with zero console-lip clipping!
					AnimInst->Bridge.SeatHipTargetWorldCm = FloorCm + ShipUp * 56.0;
					AnimInst->SeatPelvisOffsetZ = 10.0f;
					AnimInst->Bridge.LeftHandIKWorldCm = FloorCm + FacingWorld * 33.0 - RightWorld * 24.0 + ShipUp * 76.0;
					AnimInst->Bridge.RightHandIKWorldCm = FloorCm + FacingWorld * 35.0 + RightWorld * 23.0 + ShipUp * 77.0;
					AnimInst->Bridge.HandIKAlpha = 1.0f;
					if (OptionalLookAtWorldCm)
					{
						AnimInst->Bridge.LookAtWorldCm = *OptionalLookAtWorldCm;
						AnimInst->Bridge.bHasLookAtTarget = true;
					}

					// Synchronously align seated eye height cleanly to bridge deck standard (~130 cm above floor)
					// so pilot head sits squarely in front of the headrest pad with zero sinking or MFD occlusion!
					BodyComp->UpdateComponentToWorld();
					BodyComp->TickAnimation(0.05f, false);
					BodyComp->RefreshBoneTransforms();
					const FName HeadBone(TEXT("head"));
					if (BodyComp->GetBoneIndex(HeadBone) != INDEX_NONE)
					{
						const double HeadH = FVector::DotProduct(BodyComp->GetSocketLocation(HeadBone) - FloorCm, ShipUp);
						if (FMath::IsFinite(HeadH))
						{
							const double ShiftCm = FMath::Clamp(130.0 - (HeadH + 6.0), -6.0, 22.0);
							if (FMath::Abs(ShiftCm) > 0.25)
							{
								CrewActor->AddActorWorldOffset(ShipUp * ShiftCm, false, nullptr, ETeleportType::TeleportPhysics);
								BodyComp->UpdateComponentToWorld();
								BodyComp->TickAnimation(0.016f, false);
								BodyComp->RefreshBoneTransforms();
							}
						}
					}
				}
			}

			GShipSys.StagedCrew.Add(CrewActor);
			++GShipSys.Telemetry.CrewSpawned;
			return CrewActor;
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
				if (Name.Contains(TEXT("Arden"), ESearchCase::IgnoreCase) || !GShipSys.ArdenPlanet.IsValid())
				{
					GShipSys.ArdenPlanet = Body;
					if (Name.Contains(TEXT("Arden"), ESearchCase::IgnoreCase))
					{
						break;
					}
				}
			}

			if (Ctx.ActiveShip)
			{
				GShipSys.HiddenPlayerShip = Ctx.ActiveShip;
			}
			else if (TActorIterator<ASpaceShip> It(Ctx.World); It)
			{
				GShipSys.HiddenPlayerShip = *It;
			}

			if (TActorIterator<ASpaceCharacter> It(Ctx.World); It) { GShipSys.HiddenWalker = *It; }
			if (TActorIterator<ASkyLight> It(Ctx.World); It) { GShipSys.SceneSkyLight = *It; }
			if (TActorIterator<ADirectionalLight> It(Ctx.World); It) { GShipSys.SceneSunLight = *It; }
			if (TActorIterator<ASpaceSky> It(Ctx.World); It) { GShipSys.SceneSpaceSky = *It; }

			if (TActorIterator<ACameraActor> It(Ctx.World); It)
			{
				GShipSys.ShowcaseCamera = *It;
			}
			if (!GShipSys.ShowcaseCamera.IsValid())
			{
				FActorSpawnParameters CamParams;
				CamParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				ACameraActor* SpawnedCam = Ctx.World->SpawnActor<ACameraActor>(FVector::ZeroVector, FRotator::ZeroRotator, CamParams);
				GShipSys.ShowcaseCamera = SpawnedCam;
				GShipSys.bOwnedCamera = (SpawnedCam != nullptr);
			}
		}

		static void BuildShotList(TArray<FShipSysShotSpec>& OutShots)
		{
			OutShots.Reset();

			// Shot 1: Wyvern V7 Articulated Boarding Ramp, Extended Gear, Slewed Turret & MetaHuman Boarding
			{
				FShipSysShotSpec S;
				S.FileName = ShotFileName(0);
				S.Label = ShotLabel(0);
				S.PrimaryShipId = TEXT("wyvern_v7");
				S.Domain = EShipSysShotDomain::WyvernRampAndBoarding;
				S.FovDeg = 46.f;
				S.SunElevDeg = 22.0;
				S.SunAzimuthOffsetDeg = 132.0;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 2: Shrike V7 Open Bubble Canopy, Boarding Ladder & Dorsal S1 Service Hatch
			{
				FShipSysShotSpec S;
				S.FileName = ShotFileName(1);
				S.Label = ShotLabel(1);
				S.PrimaryShipId = TEXT("shrike_v7");
				S.Domain = EShipSysShotDomain::ShrikeCanopyLadderServiceHatch;
				S.FovDeg = 44.f;
				S.SunElevDeg = 26.0;
				S.SunAzimuthOffsetDeg = 135.0;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 3: Halcyon V7 Split Articulated Turrets Slewed & Fired + Stern Cargo Ramp Deployed
			{
				FShipSysShotSpec S;
				S.FileName = ShotFileName(2);
				S.Label = ShotLabel(2);
				S.PrimaryShipId = TEXT("halcyon_v7");
				S.Domain = EShipSysShotDomain::HalcyonTurretsAndSternRamp;
				S.FovDeg = 52.f;
				S.SunElevDeg = 24.0;
				S.SunAzimuthOffsetDeg = 130.0;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 4: Bastion V7 156 m Capital Carrier Open Bow/Stern Hangar Gates & 6+ Slewed Barbettes
			{
				FShipSysShotSpec S;
				S.FileName = ShotFileName(3);
				S.Label = ShotLabel(3);
				S.PrimaryShipId = TEXT("bastion_v7");
				S.Domain = EShipSysShotDomain::BastionCapitalHangarAndBarbettes;
				S.FovDeg = 44.f;
				S.SunElevDeg = 26.0;
				S.SunAzimuthOffsetDeg = 138.0;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 5: Foundry V7 & Sovereign V7 Articulated Mining/Salvage Ramps & Slewed Defensive Turrets
			{
				FShipSysShotSpec S;
				S.FileName = ShotFileName(4);
				S.Label = ShotLabel(4);
				S.PrimaryShipId = TEXT("foundry_v7");
				S.Domain = EShipSysShotDomain::FoundryAndSovereignRampsTurrets;
				S.FovDeg = 52.f;
				S.SunElevDeg = 24.0;
				S.SunAzimuthOffsetDeg = 132.0;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 6: Halcyon V7 Live SharedDoors Bulkhead Action (Half-Open Sliding Leaves + Glass Viewports)
			{
				FShipSysShotSpec S;
				S.FileName = ShotFileName(5);
				S.Label = ShotLabel(5);
				S.PrimaryShipId = TEXT("halcyon_v7");
				S.Domain = EShipSysShotDomain::HalcyonSharedDoorsHalfOpen;
				S.FovDeg = 58.f;
				S.SunElevDeg = 22.0;
				S.SunAzimuthOffsetDeg = 130.0;
				S.bIndoorShot = true;
				S.MinEVOverride = 8.8f;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 7: Night Ops Star-Citizen Ship Exterior Lighting (Floodlights, Landing Beams, Nav Strobes & Cockpit Glow)
			{
				FShipSysShotSpec S;
				S.FileName = ShotFileName(6);
				S.Label = ShotLabel(6);
				S.PrimaryShipId = TEXT("wyvern_v7");
				S.Domain = EShipSysShotDomain::NightOpsExteriorLighting;
				S.FovDeg = 56.f;
				S.SunElevDeg = -10.0;
				S.SunAzimuthOffsetDeg = -60.0;
				S.bNightShot = true;
				S.MinEVOverride = 6.1f;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 8: Halcyon V7 Live MetaHuman Bridge Crew & Interactive 3D Star-Citizen Cockpit MFDs
			{
				FShipSysShotSpec S;
				S.FileName = ShotFileName(7);
				S.Label = ShotLabel(7);
				S.PrimaryShipId = TEXT("halcyon_v7");
				S.Domain = EShipSysShotDomain::HalcyonBridgeCrewAndMfds;
				S.FovDeg = 64.f;
				S.SunElevDeg = 22.0;
				S.SunAzimuthOffsetDeg = -52.0;
				S.bIndoorShot = true;
				// Lock exposure cleanly at EV 11.2 so bright noon canopy sky never crushes the 9500-nit 3D cockpit MFDs!
				S.MinEVOverride = 11.2f;
				S.MaxEVOverride = 11.2f;
				OutShots.Add(MoveTemp(S));
			}
		}

		/** Spawns a crisp turret muzzle glow at the aimed dorsal S3 railgun muzzle for live action capture. */
		static void SpawnTurretMuzzleFlash(ASpaceShip* ShipPtr, const int32 TurretIndex, const double YawDeg, const double PitchDeg)
		{
			if (!ShipPtr || !ShipPtr->GetWorld())
			{
				return;
			}
			const FSpaceShipClass& Kind = ShipPtr->Class();
			if (!Kind.Turrets.IsValidIndex(TurretIndex))
			{
				return;
			}
			const FSpaceTurretSpec& Spec = Kind.Turrets[TurretIndex];
			const double YawRad = FMath::DegreesToRadians(YawDeg);
			const double PitchRad = FMath::DegreesToRadians(PitchDeg);
			const FVector AimLocal(
				FMath::Cos(PitchRad) * FMath::Cos(YawRad),
				FMath::Cos(PitchRad) * FMath::Sin(YawRad),
				FMath::Sin(PitchRad));
			const FVector MuzzleShipM = Spec.MountM + FVector(0.0, 0.0, 0.95) + AimLocal * 3.1;
			SpawnShowcasePointLight(
				ShipPtr->GetWorld(),
				ShipPtr->FromShipM(MuzzleShipM),
				FLinearColor(1.0f, 0.72f, 0.28f),
				220000.f,
				1400.f,
				22.f);
		}
	} // anonymous namespace

	void Tick(FContext& Ctx, const float DeltaSeconds)
	{
		if (!Ctx.World || Ctx.bDone)
		{
			return;
		}
		if (GShipSys.LastTickFrame == GFrameCounter)
		{
			return;
		}
		GShipSys.LastTickFrame = GFrameCounter;
		Ctx.Elapsed += DeltaSeconds;

		APlayerController* ActivePC = Ctx.PC ? Ctx.PC : Ctx.World->GetFirstPlayerController();

		if (!GShipSys.bInitialized)
		{
			GShipSys = FShipSysShowcaseState();
			GShipSys.bInitialized = true;
			GShipSys.LastTickFrame = GFrameCounter;

			FString ParsedShotDir;
			if (!FParse::Value(FCommandLine::Get(), TEXT("-PlanetShotDir="), ParsedShotDir)
				&& !FParse::Value(FCommandLine::Get(), TEXT("-ShotDir="), ParsedShotDir))
			{
				ParsedShotDir = FPaths::ProjectSavedDir() / TEXT("Screenshots") / TEXT("ShipSystemsLive");
			}
			GShipSys.ShotDir = ParsedShotDir;

			SpaceShips::LoadBuilt();
			DiscoverSceneActors(Ctx);

			if (ActivePC && ActivePC->GetHUD())
			{
				ActivePC->GetHUD()->bShowHUD = false;
			}
			if (ASpaceCharacter* WalkerPtr = GShipSys.HiddenWalker.Get())
			{
				WalkerPtr->Script = ASpaceCharacter::FCommands();
				WalkerPtr->SetActorHiddenInGame(true);
			}
			if (ASpaceShip* PlayerShipPtr = GShipSys.HiddenPlayerShip.Get())
			{
				PlayerShipPtr->SetActorHiddenInGame(true);
			}

			APlanetActor* ArdenBody = GShipSys.ArdenPlanet.Get();
			FindFlatHighlandAnchor(ArdenBody, GShipSys.AnchorGroundCm, GShipSys.AnchorUp, GShipSys.AnchorNorth);

			// Spawn real Fort Halcyon (arden_loc_25) concrete tarmac landing pads on Arden highland terrain!
			const FRotator SiteRot = FRotationMatrix::MakeFromZX(GShipSys.AnchorUp, GShipSys.AnchorNorth).Rotator();
			FActorSpawnParameters SiteParams;
			SiteParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* HalcyonSite = Ctx.World->SpawnActor<ASpaceSite>(GShipSys.AnchorGroundCm, SiteRot, SiteParams);
			if (!HalcyonSite || !HalcyonSite->Build(TEXT("arden_loc_25"), 25, TEXT("FORT HALCYON")))
			{
				UE_LOG(LogSpaceShipSystemsShowcase, Error,
					TEXT("[ship_sys_live] failed spawning Fort Halcyon tarmac site arden_loc_25: FAILED"));
				if (HalcyonSite)
				{
					HalcyonSite->Destroy();
				}
				++GShipSys.Telemetry.Failures;
				UE_LOG(LogTemp, Display, TEXT("[ship_sys_live] done"));
				Ctx.bDone = true;
				FPlatformMisc::RequestExitWithStatus(true, 1);
				return;
			}
			if (ArdenBody)
			{
				HalcyonSite->RegisterPlanetClearings(ArdenBody);
			}
			GShipSys.FortHalcyonSite = HalcyonSite;
			Ctx.ActiveSite = HalcyonSite;

			BuildShotList(GShipSys.Shots);
			GShipSys.Telemetry.ExpectedShots = ExpectedShotTotal;

			UE_LOG(LogSpaceShipSystemsShowcase, Display,
				TEXT("[ship_sys_live] initialized Track S-FULL Ship Systems Showcase at Fort Halcyon (pads=%d): %d shots -> %s"),
				HalcyonSite->Pads().Num(), GShipSys.Shots.Num(), *GShipSys.ShotDir);
			return;
		}

		if (GShipSys.ShotIdx >= GShipSys.Shots.Num())
		{
			CleanupShotActors();
			if (ASpaceSite* HalcyonSite = GShipSys.FortHalcyonSite.Get())
			{
				HalcyonSite->Destroy();
			}
			GShipSys.FortHalcyonSite.Reset();
			Ctx.ActiveSite = nullptr;

			RestoreLightingAndExposure(Ctx.World);

			if (GShipSys.bOwnedCamera)
			{
				if (ACameraActor* CamPtr = GShipSys.ShowcaseCamera.Get())
				{
					CamPtr->Destroy();
				}
			}
			if (ActivePC && ActivePC->GetHUD())
			{
				ActivePC->GetHUD()->bShowHUD = true;
			}
			if (ASpaceCharacter* WalkerPtr = GShipSys.HiddenWalker.Get())
			{
				WalkerPtr->SetActorHiddenInGame(false);
			}
			if (ASpaceShip* PlayerShipPtr = GShipSys.HiddenPlayerShip.Get())
			{
				PlayerShipPtr->SetActorHiddenInGame(false);
			}

			const FString ReportJson = BuildTelemetryJson(GShipSys.Telemetry);
			IFileManager::Get().MakeDirectory(*GShipSys.ShotDir, true);
			const FString ShotReportPath = GShipSys.ShotDir / TEXT("ship_sys_live_report.json");
			FFileHelper::SaveStringToFile(ReportJson, *ShotReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			const FString GlobalReportDir = FPaths::ProjectSavedDir() / TEXT("Reports");
			IFileManager::Get().MakeDirectory(*GlobalReportDir, true);
			const FString GlobalReportPath = GlobalReportDir / TEXT("ship_sys_live_report.json");
			FFileHelper::SaveStringToFile(ReportJson, *GlobalReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			TArray<FString> ValidationErrors;
			const bool bAllOk = ValidateTelemetry(GShipSys.Telemetry, ValidationErrors);
			for (const FString& ErrMsg : ValidationErrors)
			{
				UE_LOG(LogSpaceShipSystemsShowcase, Error, TEXT("[ship_sys_live] telemetry gate FAILED: %s"), *ErrMsg);
			}

			UE_LOG(LogSpaceShipSystemsShowcase, Display,
				TEXT("[ship_sys_live] summary: %d/%d shots | ships=%d | parts=%d | turrets_slewed=%d | shots_fired=%d | max_recoil=%.3fm | shared_doors=%d | mfds=%d | crew=%d | report=%s (%s)"),
				GShipSys.Telemetry.ShotsCaptured,
				GShipSys.Telemetry.ExpectedShots,
				GShipSys.Telemetry.ShipsTested.Num(),
				GShipSys.Telemetry.MovingPartsTotal,
				GShipSys.Telemetry.TurretsSlewed,
				GShipSys.Telemetry.TurretShotsFired,
				GShipSys.Telemetry.MaxTurretRecoilM,
				GShipSys.Telemetry.SharedDoorsAnimated,
				GShipSys.Telemetry.MfdCount,
				GShipSys.Telemetry.CrewSpawned,
				*ShotReportPath,
				bAllOk ? TEXT("PASS") : TEXT("FAILED"));

			UE_LOG(LogTemp, Display, TEXT("[ship_sys_live] done"));
			Ctx.Step = GShipSys.ShotIdx;
			Ctx.bDone = true;
			FPlatformMisc::RequestExitWithStatus(true, bAllOk ? 0 : 1);
			return;
		}

		Ctx.Step = GShipSys.ShotIdx;
		const FShipSysShotSpec& Shot = GShipSys.Shots[GShipSys.ShotIdx];
		APlanetActor* ArdenBody = GShipSys.ArdenPlanet.Get();
		ASpaceSite* HalcyonSite = GShipSys.FortHalcyonSite.Get();
		GShipSys.SubClock += DeltaSeconds;

		if (GShipSys.SubPhase == 0)
		{
			CleanupShotActors();
			// Restore crisp daylight baseline before staging each shot (guarantees Shot 8 cleanly recovers after Shot 7 Night Ops).
			RestoreLightingAndExposure(Ctx.World);

			const FVector SiteUp = HalcyonSite ? HalcyonSite->GetActorUpVector().GetSafeNormal() : GShipSys.AnchorUp;
			const FVector SiteFwd = HalcyonSite ? HalcyonSite->GetActorForwardVector().GetSafeNormal() : GShipSys.AnchorNorth;
			const FRotator DefaultRot = FRotationMatrix::MakeFromZX(SiteUp, SiteFwd).Rotator();

			TArray<AActor*> TraceIgnore;
			if (ASpaceCharacter* WalkerPtr = GShipSys.HiddenWalker.Get()) { TraceIgnore.Add(WalkerPtr); }
			if (ASpaceShip* PlayerShipPtr = GShipSys.HiddenPlayerShip.Get()) { TraceIgnore.Add(PlayerShipPtr); }

			FVector EyeCm = HalcyonSite ? HalcyonSite->ToWorld(FVector(-95.0, -25.0, 8.0)) : (GShipSys.AnchorGroundCm + SiteUp * 800.0);
			FVector TargetCm = HalcyonSite ? HalcyonSite->ToWorld(FVector(-65.0, 5.0, 2.5)) : GShipSys.AnchorGroundCm;
			FVector EyeUp = SiteUp;

			if (Shot.Domain == EShipSysShotDomain::WyvernRampAndBoarding)
			{
				// Shot 1: Wyvern V7 parked on Fort Halcyon DECK ALPHA shifted +3.2m forward along nose so lowered
				// boarding ramp toe lands cleanly on smooth unobstructed concrete tarmac (zero wheel-chock overlap!).
				ASpaceShip::FPad Pad0 = MakeFortHalcyonPad(HalcyonSite, 0, FVector(-64.5, 7.4, 0.1), 180.0, 28.0);
				Pad0.CentreCm += Pad0.Nose.GetSafeNormal() * 320.0;
				ASpaceShip* Wyvern = SpawnV7ShowcaseShip(Ctx.World, TEXT("wyvern_v7"), Pad0.CentreCm, DefaultRot);
				if (Wyvern)
				{
					Wyvern->AddPad(Pad0);
					if (ArdenBody)
					{
						Wyvern->ParkOnPad(ArdenBody, Pad0);
					}
					Wyvern->SetGear(true);
					Wyvern->SetRamp(true);
					Wyvern->SnapParts(1.0, 1.0);
					Wyvern->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);
					Wyvern->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
					Wyvern->SetLightChannel(ASpaceShip::ELightChannel::GearFloods, 1);
					RegisterAndApplyTurretAim(Wyvern, 0, 35.0, 14.0, false);

					// Wyvern ramp runs linearly from ramp_foot (-11.35, 0, -1.45) to hinge (-6.78, 0, 0.0).
					const FVector RampCrewShipM(-9.40, -0.15, -0.82);
					const FVector ShipFwd = Wyvern->GetActorForwardVector().GetSafeNormal();
					const FVector ShipUp = Wyvern->GetActorUpVector().GetSafeNormal();
					SpawnCrewMemberWalking(
						Ctx.World,
						TEXT("pilot"),
						9101u,
						Wyvern->FromShipM(RampCrewShipM),
						ShipFwd,
						ShipUp,
						ESpaceLocomotionOverlay::BriskWalk,
						FVector2D(1.30, 0.0),
						Wyvern->FromShipM(FVector(-5.2, 0.0, 1.48)),
						true,
						TraceIgnore);

					// Subtle warm cabin spill inside open aft airlock so interior depth reads cleanly from outside
					SpawnShowcasePointLight(
						Ctx.World,
						Wyvern->FromShipM(FVector(-5.6, 0.0, 2.1)),
						FLinearColor(1.0f, 0.90f, 0.74f),
						55000.f,
						750.f);

					EyeCm = Wyvern->FromShipM(FVector(-17.8, -8.8, 1.18));
					TargetCm = Wyvern->FromShipM(FVector(-5.8, 0.0, 0.45));
					EyeUp = ShipUp;
					Ctx.ActiveShip = Wyvern;
				}
			}
			else if (Shot.Domain == EShipSysShotDomain::ShrikeCanopyLadderServiceHatch)
			{
				// Shot 2: Shrike V7 parked on Fort Halcyon DECK ALPHA with hinged +48 deg bubble canopy swung WIDE OPEN
				// (`SetDrive("canopy", 0.0)` because PartPoses Amount = 1.0 - Drive rotates the closed-modeled canopy +48 deg!),
				// deployed port boarding ladder, raised +52 deg port dorsal S1 service hatch (`SetDrive("service", 1.0)`),
				// and un-clipped ground mechanic standing cleanly on tarmac outside the port wing leading edge!
				const ASpaceShip::FPad Pad0 = MakeFortHalcyonPad(HalcyonSite, 0, FVector(-64.5, 7.4, 0.1), 180.0, 24.0);
				ASpaceShip* Shrike = SpawnV7ShowcaseShip(Ctx.World, TEXT("shrike_v7"), Pad0.CentreCm, DefaultRot);
				if (Shrike)
				{
					Shrike->AddPad(Pad0);
					if (ArdenBody)
					{
						Shrike->ParkOnPad(ArdenBody, Pad0);
					}
					Shrike->SetGear(true);
					Shrike->SetRamp(true);
					Shrike->SnapParts(1.0, 1.0);
					Shrike->SetDrive(TEXT("service"), 1.0);
					Shrike->SetDrive(TEXT("canopy"), 0.0);
					Shrike->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);
					Shrike->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
					Shrike->SetLightChannel(ASpaceShip::ELightChannel::GearFloods, 1);

					// Ground mechanic cleanly on tarmac forward of Shrike's swept port wing leading edge beside cockpit ladder
					const FVector ShipUp = Shrike->GetActorUpVector().GetSafeNormal();
					const FVector MechPosCm = Shrike->FromShipM(FVector(2.25, -4.45, -1.55));
					const FVector BayFocusCm = Shrike->FromShipM(FVector(-1.55, -0.55, 0.92));
					SpawnCrewMemberWalking(
						Ctx.World,
						TEXT("mechanic"),
						9201u,
						MechPosCm,
						(BayFocusCm - MechPosCm).GetSafeNormal(),
						ShipUp,
						ESpaceLocomotionOverlay::RelaxedWalk,
						FVector2D::ZeroVector,
						BayFocusCm,
						true,
						TraceIgnore);

					EyeCm = Shrike->FromShipM(FVector(5.40, -9.80, 2.85));
					TargetCm = Shrike->FromShipM(FVector(-0.75, -0.85, 0.45));
					EyeUp = ShipUp;
					Ctx.ActiveShip = Shrike;
				}
			}
			else if (Shot.Domain == EShipSysShotDomain::HalcyonTurretsAndSternRamp)
			{
				// Shot 3: Halcyon V7 parked on spacious Fort Halcyon concrete apron framing BOTH the firing dorsal
				// S3 railgun turret (muzzle flash + recoil) AND the lowered stern cargo ramp & hydraulic pistons!
				const ASpaceShip::FPad ApronPad = MakeFortHalcyonPad(HalcyonSite, -1, FVector(-75.0, 0.0, 0.1), 180.0, 60.0);
				ASpaceShip* Halcyon = SpawnV7ShowcaseShip(Ctx.World, TEXT("halcyon_v7"), ApronPad.CentreCm, DefaultRot);
				if (Halcyon)
				{
					Halcyon->AddPad(ApronPad);
					if (ArdenBody)
					{
						Halcyon->ParkOnPad(ArdenBody, ApronPad);
					}
					Halcyon->SetGear(true);
					Halcyon->SetRamp(true);
					Halcyon->SnapParts(1.0, 1.0);
					Halcyon->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);
					Halcyon->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
					Halcyon->SetLightChannel(ASpaceShip::ELightChannel::GearFloods, 1);

					RegisterAndApplyTurretAim(Halcyon, 0, -42.0, 22.0, true);
					RegisterAndApplyTurretAim(Halcyon, 1, 35.0, -10.0, false);
					if (Halcyon->FireTurretManualShot(0))
					{
						++GShipSys.Telemetry.TurretShotsFired;
						GShipSys.Telemetry.MaxTurretRecoilM = FMath::Max(
							GShipSys.Telemetry.MaxTurretRecoilM, Halcyon->TurretRecoilOffsetM(0));
					}
					SpawnTurretMuzzleFlash(Halcyon, 0, -42.0, 22.0);

					// Mathematically verified frustum (FOV 52 deg): dorsal S3 turret 10 deg off-axis, stern ramp foot 20 deg off-axis!
					EyeCm = Halcyon->FromShipM(FVector(-38.0, -28.0, 10.5));
					TargetCm = Halcyon->FromShipM(FVector(-9.5, 0.0, 3.0));
					EyeUp = Halcyon->GetActorUpVector().GetSafeNormal();
					Ctx.ActiveShip = Halcyon;
				}
			}
			else if (Shot.Domain == EShipSysShotDomain::BastionCapitalHangarAndBarbettes)
			{
				// Shot 4: Bastion V7 156 m capital carrier cleanly hovering over Fort Halcyon highland backdrop,
				// bow/stern/broadside hangar gates wide open and all 6+ heavy barbette & spine turrets slewed!
				const FVector HoverCm = HalcyonSite
					? HalcyonSite->ToWorld(FVector(-40.0, 0.0, 92.0))
					: (GShipSys.AnchorGroundCm + SiteUp * 9200.0);
				const FQuat CarrierYawQ(SiteUp, FMath::DegreesToRadians(-125.0));
				const FVector CarrierNose = CarrierYawQ.RotateVector(SiteFwd).GetSafeNormal();
				ASpaceShip* Bastion = SpawnV7ShowcaseShip(
					Ctx.World, TEXT("bastion_v7"), HoverCm, FRotationMatrix::MakeFromZX(SiteUp, CarrierNose).Rotator());
				if (Bastion)
				{
					if (ArdenBody)
					{
						Bastion->PlaceInFlight(ArdenBody, HoverCm, CarrierNose, SiteUp);
					}
					Bastion->SetDrive(TEXT("hangar_bow"), 1.0);
					Bastion->SetDrive(TEXT("hangar_stern"), 1.0);
					Bastion->SetDrive(TEXT("hangar_broadside"), 1.0);
					Bastion->SnapParts(1.0, 1.0);
					Bastion->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);
					Bastion->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
					Bastion->SetLightChannel(ASpaceShip::ELightChannel::GearFloods, 1);
					Bastion->SetLightChannel(ASpaceShip::ELightChannel::ForwardBeam, 1);

					// Slew all 7 Bastion V7 barbettes (prow/mid/aft port & stbd + stern spine) in coordinated arcs
					const double BarbetteYaws[7] = { -32.0, 36.0, -55.0, 52.0, -68.0, 64.0, 45.0 };
					const double BarbettePitches[7] = { 16.0, 18.0, 20.0, 22.0, 18.0, 24.0, 26.0 };
					const int32 NumTurrets = Bastion->ActiveTurretMountCount();
					for (int32 TIdx = 0; TIdx < NumTurrets; ++TIdx)
					{
						const int32 TabIdx = FMath::Min(TIdx, 6);
						RegisterAndApplyTurretAim(Bastion, TIdx, BarbetteYaws[TabIdx], BarbettePitches[TabIdx], false);
					}

					// Monumental 3/4 bow-starboard vista framing open bow hangar mouth, capital bridge & slewed barbettes
					EyeCm = Bastion->FromShipM(FVector(122.0, 82.0, 34.0));
					TargetCm = Bastion->FromShipM(FVector(14.0, 4.0, 6.0));
					EyeUp = Bastion->GetActorUpVector().GetSafeNormal();
					Ctx.ActiveShip = Bastion;
				}
			}
			else if (Shot.Domain == EShipSysShotDomain::FoundryAndSovereignRampsTurrets)
			{
				// Shot 5: Foundry V7 & Sovereign V7 angled in clean aft-quarter V-echelon facing Fort Halcyon (+X) so
				// BOTH lowered stern mining/salvage ramps, quad blue thrusters, hulls & slewed dorsal turrets face the
				// elevated west-apron camera cleanly with zero nacelle occlusion or cropping!
				const ASpaceShip::FPad FoundryPad = MakeFortHalcyonPad(HalcyonSite, -1, FVector(-72.0, 19.0, 0.1), 14.0, 70.0);
				ASpaceShip* Foundry = SpawnV7ShowcaseShip(Ctx.World, TEXT("foundry_v7"), FoundryPad.CentreCm, DefaultRot);
				if (Foundry)
				{
					Foundry->AddPad(FoundryPad);
					if (ArdenBody)
					{
						Foundry->ParkOnPad(ArdenBody, FoundryPad);
					}
					Foundry->SetGear(true);
					Foundry->SetRamp(true);
					Foundry->SnapParts(1.0, 1.0);
					Foundry->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);
					Foundry->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
					Foundry->SetLightChannel(ASpaceShip::ELightChannel::GearFloods, 1);
					RegisterAndApplyTurretAim(Foundry, 0, -142.0, 18.0, false);
					RegisterAndApplyTurretAim(Foundry, 1, 52.0, 14.0, false);

					// Paired Sovereign V7 wingmate angled cleanly on port-apron with >8 m wingtip clearance
					const ASpaceShip::FPad SovPad = MakeFortHalcyonPad(HalcyonSite, -1, FVector(-64.0, -23.0, 0.1), -14.0, 56.0);
					ASpaceShip* Sovereign = SpawnV7ShowcaseShip(Ctx.World, TEXT("sovereign_v7"), SovPad.CentreCm, DefaultRot);
					if (Sovereign)
					{
						Sovereign->AddPad(SovPad);
						if (ArdenBody)
						{
							Sovereign->ParkOnPad(ArdenBody, SovPad);
						}
						Sovereign->SetGear(true);
						Sovereign->SetRamp(true);
						Sovereign->SnapParts(1.0, 1.0);
						Sovereign->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);
						Sovereign->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
						Sovereign->SetLightChannel(ASpaceShip::ELightChannel::GearFloods, 1);
						RegisterAndApplyTurretAim(Sovereign, 0, 138.0, 20.0, false);
						RegisterAndApplyTurretAim(Sovereign, 1, -38.0, 14.0, false);
					}

					// Elevated open-air west-apron camera framing BOTH ships' aft ramps, thrusters & turrets (all <= 17 deg off-axis!)
					EyeCm = HalcyonSite
						? HalcyonSite->ToWorld(FVector(-148.0, -2.0, 23.0))
						: Foundry->FromShipM(FVector(-76.0, -18.0, 19.0));
					TargetCm = HalcyonSite
						? HalcyonSite->ToWorld(FVector(-76.0, -2.0, 4.8))
						: Foundry->FromShipM(FVector(-4.0, -18.0, 2.0));
					EyeUp = SiteUp;
					Ctx.ActiveShip = Foundry;
				}
			}
			else if (Shot.Domain == EShipSysShotDomain::HalcyonSharedDoorsHalfOpen)
			{
				// Shot 6: Live articulated SharedDoors bulkhead action inside Halcyon V7 (`eng_quarters` at [-0.45, 0, 0]),
				// all interior bulkhead doors posed half-open (alpha=0.45) revealing sliding Nanite leaves + non-Nanite glass viewports!
				const ASpaceShip::FPad ApronPad = MakeFortHalcyonPad(HalcyonSite, -1, FVector(-75.0, 0.0, 0.1), 180.0, 60.0);
				ASpaceShip* Halcyon = SpawnV7ShowcaseShip(Ctx.World, TEXT("halcyon_v7"), ApronPad.CentreCm, DefaultRot);
				if (Halcyon)
				{
					Halcyon->AddPad(ApronPad);
					if (ArdenBody)
					{
						Halcyon->ParkOnPad(ArdenBody, ApronPad);
					}
					Halcyon->SnapParts(1.0, 1.0);
					Halcyon->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);

					const int32 NumDoors = Halcyon->InteriorDoorCount();
					for (int32 DIdx = 0; DIdx < NumDoors; ++DIdx)
					{
						Halcyon->SetInteriorDoorAlpha(DIdx, 0.45);
						GShipSys.ActiveDoorPoses.Add({Halcyon, DIdx, 0.45});
						++GShipSys.Telemetry.SharedDoorsAnimated;
					}

					// Live MetaHuman engineer inside quarters approaching the half-open bulkhead door (`eng_quarters` @ X=-0.45)
					const FVector ShipFwd = Halcyon->GetActorForwardVector().GetSafeNormal();
					const FVector ShipUp = Halcyon->GetActorUpVector().GetSafeNormal();
					SpawnCrewMemberWalking(
						Ctx.World,
						TEXT("engineer"),
						9601u,
						Halcyon->FromShipM(FVector(1.55, -0.35, 0.0)),
						-ShipFwd,
						ShipUp,
						ESpaceLocomotionOverlay::RelaxedWalk,
						FVector2D(1.10, 0.0),
						Halcyon->FromShipM(FVector(-3.5, 0.0, 1.48)),
						false,
						TraceIgnore);

					// Balanced warm corridor key + cool engineering-bay backlight so transparent _glass viewports pop crisply!
					SpawnShowcasePointLight(
						Ctx.World,
						Halcyon->FromShipM(FVector(2.25, 0.20, 2.35)),
						FLinearColor(1.0f, 0.94f, 0.85f),
						95000.f,
						750.f,
						16.f);
					SpawnShowcasePointLight(
						Ctx.World,
						Halcyon->FromShipM(FVector(-3.60, 0.0, 2.60)),
						FLinearColor(0.55f, 0.85f, 1.0f),
						125000.f,
						950.f,
						20.f);

					// Camera strictly inside quarters room bounds (f=[-0.3..8.2], r=[-2.4..2.4], u=[0..2.7])
					EyeCm = Halcyon->FromShipM(FVector(3.45, 0.72, 1.48));
					TargetCm = Halcyon->FromShipM(FVector(-0.45, -0.08, 1.18));
					EyeUp = ShipUp;
					Ctx.ActiveShip = Halcyon;
				}
			}
			else if (Shot.Domain == EShipSysShotDomain::NightOpsExteriorLighting)
			{
				// Shot 7: Night Ops (SunPitch=-10 deg deep twilight) on Fort Halcyon concrete flightline with
				// Wyvern V7 & Halcyon V7 side-by-side: all 4 light channels ON (Cabin, NavStrobes, GearFloods, ForwardBeam=2)!
				const ASpaceShip::FPad WyvPad = MakeFortHalcyonPad(HalcyonSite, 0, FVector(-64.5, 7.4, 0.1), 180.0, 28.0);
				ASpaceShip* Wyvern = SpawnV7ShowcaseShip(Ctx.World, TEXT("wyvern_v7"), WyvPad.CentreCm, DefaultRot);
				if (Wyvern)
				{
					Wyvern->AddPad(WyvPad);
					if (ArdenBody)
					{
						Wyvern->ParkOnPad(ArdenBody, WyvPad);
					}
					Wyvern->SnapParts(1.0, 1.0);
					Wyvern->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);
					Wyvern->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
					Wyvern->SetLightChannel(ASpaceShip::ELightChannel::GearFloods, 1);
					Wyvern->SetLightChannel(ASpaceShip::ELightChannel::ForwardBeam, 2);
					Wyvern->BuildCockpitMfds();
					GShipSys.Telemetry.MfdCount = FMath::Max(GShipSys.Telemetry.MfdCount, Wyvern->CockpitMfdCount());

					const ASpaceShip::FPad HalPad = MakeFortHalcyonPad(HalcyonSite, -1, FVector(-58.0, -21.0, 0.1), 180.0, 60.0);
					ASpaceShip* Halcyon = SpawnV7ShowcaseShip(Ctx.World, TEXT("halcyon_v7"), HalPad.CentreCm, DefaultRot);
					if (Halcyon)
					{
						Halcyon->AddPad(HalPad);
						if (ArdenBody)
						{
							Halcyon->ParkOnPad(ArdenBody, HalPad);
						}
						Halcyon->SnapParts(1.0, 1.0);
						Halcyon->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);
						Halcyon->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
						Halcyon->SetLightChannel(ASpaceShip::ELightChannel::GearFloods, 1);
						Halcyon->SetLightChannel(ASpaceShip::ELightChannel::ForwardBeam, 2);
						Halcyon->BuildCockpitMfds();
						GShipSys.Telemetry.MfdCount = FMath::Max(GShipSys.Telemetry.MfdCount, Halcyon->CockpitMfdCount());
					}

					// Low flightline forward-starboard camera showcasing Wyvern's ForwardBeam headlight cone sweeping across
					// concrete tarmac alongside gear floods, glowing cockpit glass, Halcyon beams & neon Fort Halcyon hangar!
					EyeCm = Wyvern->FromShipM(FVector(48.0, 14.0, 4.8));
					TargetCm = Wyvern->FromShipM(FVector(12.0, 14.5, 0.8));
					EyeUp = Wyvern->GetActorUpVector().GetSafeNormal();
					Ctx.ActiveShip = Wyvern;
				}
			}
			else if (Shot.Domain == EShipSysShotDomain::HalcyonBridgeCrewAndMfds)
			{
				// Shot 8: Halcyon V7 sunlit 5-seat armored wedge cockpit (`f=[14.85..22.3], r=[-3.2..3.2], u=[3.18..5.45]`)
				// with BuildCockpitMfds() + SetFocused(true) + locked EV11.2 + SetPowerTriangle(3,2,1) + BoostShieldFace(0)!
				const ASpaceShip::FPad ApronPad = MakeFortHalcyonPad(HalcyonSite, -1, FVector(-75.0, 0.0, 0.1), 180.0, 60.0);
				ASpaceShip* Halcyon = SpawnV7ShowcaseShip(Ctx.World, TEXT("halcyon_v7"), ApronPad.CentreCm, DefaultRot);
				if (Halcyon)
				{
					Halcyon->AddPad(ApronPad);
					if (ArdenBody)
					{
						Halcyon->ParkOnPad(ArdenBody, ApronPad);
					}
					Halcyon->SnapParts(1.0, 1.0);
					Halcyon->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 1);
					Halcyon->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
					Halcyon->RebuildShipSmartObjects();
					Halcyon->RefreshShipSmartObjectTransforms();
					Halcyon->SetPowerTriangle(3, 2, 1);
					Halcyon->BoostShieldFace(0);
					Halcyon->BuildCockpitMfds();
					for (int32 MfdIdx = 0; MfdIdx < Halcyon->CockpitMfdCount(); ++MfdIdx)
					{
						if (USpaceDiegeticScreenComponent* MfdComp = Halcyon->CockpitMfd(MfdIdx))
						{
							MfdComp->SetFocused(true);
						}
					}
					GShipSys.ActiveMfdShip = Halcyon;
					GShipSys.Telemetry.MfdCount = FMath::Max(GShipSys.Telemetry.MfdCount, Halcyon->CockpitMfdCount());

					// Over-the-shoulder 3/4 cockpit camera strictly inside Halcyon's 6.4m wide cockpit bounds
					EyeCm = Halcyon->FromShipM(FVector(18.65, -0.92, 4.62));
					TargetCm = Halcyon->FromShipM(FVector(21.10, 0.12, 4.22));
					EyeUp = Halcyon->GetActorUpVector().GetSafeNormal();
					Halcyon->TickCockpitMfds(0.05f, EyeCm);

					// 1) Seated MetaHuman Pilot at helm (`[20.15, 0.0, 3.18]`) looking toward glowing twin 3D MFDs + canopy
					const FVector MfdLookWorldCm = Halcyon->FromShipM(FVector(20.84, 0.0, 4.26));
					SpawnSeatedBridgeCrew(
						Ctx.World,
						Halcyon,
						TEXT("pilot"),
						9801u,
						0,
						FVector(20.15, 0.0, 3.18),
						FVector::ForwardVector,
						EyeCm,
						&MfdLookWorldCm);

					// 2) Seated MetaHuman Tactical Officer at starboard console (`[18.30, 1.52, 3.18]`)
					SpawnSeatedBridgeCrew(
						Ctx.World,
						Halcyon,
						TEXT("officer"),
						9802u,
						1,
						FVector(18.30, 1.52, 3.18),
						FVector::ForwardVector,
						EyeCm,
						nullptr);

					// Clean overhead bridge illumination + subtle cyan console fill matching ship_int_live
					SpawnShowcasePointLight(
						Ctx.World,
						Halcyon->FromShipM(FVector(18.50, -0.10, 5.15)),
						FLinearColor(1.0f, 0.94f, 0.86f),
						145000.f,
						850.f,
						18.f);
					SpawnShowcasePointLight(
						Ctx.World,
						Halcyon->FromShipM(FVector(20.80, 0.0, 4.18)),
						FLinearColor(0.25f, 0.84f, 1.0f),
						34000.f,
						360.f,
						10.f);

					Ctx.ActiveShip = Halcyon;
				}
			}

			const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
			if (ACameraActor* CamPtr = GShipSys.ShowcaseCamera.Get())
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

			ApplyShowcaseLightingAndExposure(
				Ctx.World,
				EyeCm,
				EyeUp,
				LookDir,
				Shot.SunElevDeg,
				Shot.SunAzimuthOffsetDeg,
				Shot.bIndoorShot,
				Shot.bNightShot,
				Shot.MinEVOverride,
				Shot.MaxEVOverride);

			GShipSys.SubPhase = 1;
			GShipSys.SubClock = 0.0;
			GShipSys.QuietClock = 0.0;
			GShipSys.bRecapturedSky = false;
			GShipSys.bLoggedTimeout = false;
		}
		else if (GShipSys.SubPhase == 1)
		{
			// Maintain deterministic half-open SharedDoors, slewed turrets, and focused live 3D MFD refreshes throughout settle!
			for (const FDoorPoseRecord& DoorRec : GShipSys.ActiveDoorPoses)
			{
				if (ASpaceShip* ShipPtr = DoorRec.Ship.Get())
				{
					ShipPtr->SetInteriorDoorAlpha(DoorRec.DoorIndex, DoorRec.TargetAlpha);
				}
			}
			for (const FTurretAimRecord& TurretRec : GShipSys.ActiveTurretPoses)
			{
				if (ASpaceShip* ShipPtr = TurretRec.Ship.Get())
				{
					ShipPtr->SetTurretAimInstant(TurretRec.TurretIndex, TurretRec.YawDeg, TurretRec.PitchDeg);
				}
			}
			if (ACameraActor* CamPtr = GShipSys.ShowcaseCamera.Get())
			{
				const FVector CamLocCm = CamPtr->GetActorLocation();
				if (ASpaceShip* MfdShip = GShipSys.ActiveMfdShip.Get())
				{
					for (int32 MfdIdx = 0; MfdIdx < MfdShip->CockpitMfdCount(); ++MfdIdx)
					{
						if (USpaceDiegeticScreenComponent* MfdComp = MfdShip->CockpitMfd(MfdIdx))
						{
							MfdComp->SetFocused(true);
						}
					}
					MfdShip->TickCockpitMfds(FMath::Max(DeltaSeconds, 0.05f), CamLocCm);
				}
				ApplyShowcaseLightingAndExposure(
					Ctx.World,
					CamLocCm,
					CamPtr->GetActorUpVector(),
					CamPtr->GetActorForwardVector(),
					Shot.SunElevDeg,
					Shot.SunAzimuthOffsetDeg,
					Shot.bIndoorShot,
					Shot.bNightShot,
					Shot.MinEVOverride,
					Shot.MaxEVOverride);
			}

			if (!GShipSys.bRecapturedSky && GShipSys.SubClock >= 0.6)
			{
				if (ASkyLight* SkyPtr = GShipSys.SceneSkyLight.Get())
				{
					if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
					{
						SkyComp->RecaptureSky();
					}
				}
				GShipSys.bRecapturedSky = true;
			}

			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GShipSys.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bPlanetReady = !ArdenBody || (ArdenBody->IsSettled() && ArdenBody->NumChunks() > 20);
			bool bDrivesSettled = true;
			if (Shot.Domain == EShipSysShotDomain::ShrikeCanopyLadderServiceHatch && Ctx.ActiveShip)
			{
				// Wait for Shrike's hinged glass bubble canopy (`Drive = 1.0 -> 0.0`, 2.0s) to swing fully +48 deg open!
				bDrivesSettled = Ctx.ActiveShip->Drive(TEXT("canopy")) <= 0.02;
			}
			const bool bReady = (GShipSys.SubClock >= 1.8) && !bCompiling && bPlanetReady && bDrivesSettled;
			if (bReady)
			{
				GShipSys.QuietClock += DeltaSeconds;
			}
			else
			{
				GShipSys.QuietClock = 0.0;
			}

			const bool bTimedOut = (GShipSys.SubClock > 120.0);
			if (bTimedOut && !GShipSys.bLoggedTimeout)
			{
				GShipSys.bLoggedTimeout = true;
				UE_LOG(LogSpaceShipSystemsShowcase, Warning,
					TEXT("[ship_sys_live] %s settle cap reached after %.0fs"), *Shot.FileName, GShipSys.SubClock);
			}

			if (GShipSys.QuietClock >= 2.2 || bTimedOut)
			{
				// Fire live turret manual recoil right on the capture frame so recoil offset & muzzle glow are visible!
				for (const FTurretAimRecord& TurretRec : GShipSys.ActiveTurretPoses)
				{
					if (TurretRec.bFireBeforeCapture)
					{
						if (ASpaceShip* ShipPtr = TurretRec.Ship.Get())
						{
							if (ShipPtr->FireTurretManualShot(TurretRec.TurretIndex))
							{
								GShipSys.Telemetry.MaxTurretRecoilM = FMath::Max(
									GShipSys.Telemetry.MaxTurretRecoilM, ShipPtr->TurretRecoilOffsetM(TurretRec.TurretIndex));
							}
						}
					}
				}

				GShipSys.PendingPath = GShipSys.ShotDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*GShipSys.ShotDir, true);
				IFileManager::Get().Delete(*GShipSys.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GShipSys.PendingPath, false, false);
				GShipSys.SubPhase = 2;
				GShipSys.SubClock = 0.0;
			}
		}
		else if (GShipSys.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GShipSys.PendingPath) > 0;
			if (!bWritten && GShipSys.SubClock < 20.0)
			{
				return;
			}

			if (bWritten)
			{
				++GShipSys.Telemetry.ShotsCaptured;
			}
			else
			{
				++GShipSys.Telemetry.Failures;
			}
			GShipSys.Telemetry.ShotFiles.Add(Shot.FileName);
			GShipSys.Telemetry.ShotLabels.Add(Shot.Label);
			GShipSys.Telemetry.ShotShipIds.Add(Shot.PrimaryShipId);
			GShipSys.Telemetry.ShotStatuses.Add(bWritten ? TEXT("ok") : TEXT("FAILED"));

			UE_LOG(LogSpaceShipSystemsShowcase, Display,
				TEXT("[ship_sys_live] shot %s (%s) | %s"),
				*Shot.FileName,
				bWritten ? TEXT("ok") : TEXT("FAILED"),
				*Shot.Label);

			++GShipSys.ShotIdx;
			GShipSys.SubPhase = 0;
			GShipSys.SubClock = 0.0;
		}
	}
} // namespace SpaceShipSystemsShowcaseDetail
