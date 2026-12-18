// Standalone Live UE 5.8 MetaHuman Animation Gym Showcase (-PlanetAnimGymShowcase / -AnimGymShowcase).
// Seam C standalone translation unit — stages a brightly sunlit Port Meridian concrete test apron with
// a calibrated metric height ruler backdrop (0.0 m, 0.5 m, 1.0 m, 1.5 m, 1.75 m) and captures 10 core
// animation motion strips x 36 frames stepped at 0.0556 s (18 FPS, 2.0 s cycle per clip):
//   anim_gym_<clip>_f00.png .. anim_gym_<clip>_f35.png
// Writes `Saved/Reports/anim_gym_telemetry.json` (plus shot-dir mirror) and logs sentinel `[anim_gym] done`.

#include "SpaceAnimGymShowcase.h"

#include "Animation/AnimSequence.h"
#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "CollisionQueryParams.h"
#include "CollisionShape.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/Engine.h"
#include "Engine/PointLight.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "HAL/IConsoleManager.h"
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
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceCoverSystem.h"
#include "SpaceFaceAnimInstance.h"
#include "SpaceMetaHuman.h"
#include "SpaceNpcSchedule.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceSky.h"
#include "SpaceSystem.h"
#include "SpaceTraversalSystem.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceAnimGymShowcase, Display, All);

namespace SpaceAnimGymShowcase
{
	namespace
	{
		constexpr int32 FramesPerClip = 36;
		constexpr float FrameStepSec = 1.0f / 18.0f; // 0.055556 s -> 18 FPS = 2.0 s full cycle
		constexpr int32 CoreClipTotal = 10;
		constexpr int32 ExpectedTotalFrames = CoreClipTotal * FramesPerClip;
		constexpr int32 KimodoClipTotal = 5;
		constexpr int32 ExpectedKimodoTotalFrames = KimodoClipTotal * FramesPerClip;
		constexpr float TargetGymDaylightEV = 12.6f;
		constexpr double GymRulerHeightsCm[5] = { 0.0, 50.0, 100.0, 150.0, 175.0 };
		constexpr double GymBarricadeHeightCm = static_cast<double>(SpaceTraversalConstants::BarricadeCanonicalHeightCm);
		constexpr double GymBarricadeDepthCm = 56.0;
		constexpr double GymBarricadeWidthCm = 240.0;
		constexpr int32 GymCoverOccupantId = 7101;

		enum class EAnimGymClipKind : uint8
		{
			WalkUnarmedProfile = 0,
			WalkCatwalkProfile,
			RifleAdsCloseup,
			RifleWalkLowered,
			RifleReloadSeq,
			PistolAdsCloseup,
			CrateCarryWalk,
			GaspBarricadeVault,
			DivisionCoverPeekReload,
			FacialMoodCloseup,
			KimodoRiflePatrolLowReady,
			KimodoDivisionCoverPeek,
			KimodoDinerSeatedDrink,
			KimodoWorkbenchWrenchRepair,
			KimodoBunkLieSleep,
		};

		enum class EAnimGymKimodoPropKind : uint8
		{
			None = 0,
			LowCoverBarricade,
			DinerBoothAndTable,
			Workbench,
			CrewBunk,
		};

		struct FAnimGymClipSpec
		{
			FString ClipName;
			FString Label;
			EAnimGymClipKind Kind = EAnimGymClipKind::WalkUnarmedProfile;
			FString Role;
			uint32 RoleSeed = 1u;
			ESpaceLocomotionOverlay Overlay = ESpaceLocomotionOverlay::RelaxedWalk;
			ESpaceStance Stance = ESpaceStance::Unarmed;
			bool bWeaponPistol = false;
			FName HeldPropId = NAME_None;
			double WalkSpeedCmPerSec = 0.0;
			float WeaponForegripIKAlpha = 0.0f;
			bool bOnOpenGrateCatwalk = false;
			bool bReloadSequence = false;
			bool bTurntableOrbit = false;
			bool bStageBarricade = false;
			bool bTraversalVault = false;
			bool bDivisionCover = false;
			bool bFacialMoodShowcase = false;
			bool bKimodoDirectSequence = false;
			bool bLoopableSequence = false;
			bool bFollowLivePelvisXY = false;
			EAnimGymKimodoPropKind KimodoPropKind = EAnimGymKimodoPropKind::None;
			FString PrimarySequencePath;
			FString FallbackSequencePath;
			double CameraAzimuthDeg = 60.0; // Angle from actor forward (+ = actor right / camera front-right 3/4)
			double OrbitHalfSpanDeg = 0.0;
			double CameraDistCm = 320.0;
			double CameraHeightCm = 104.0;
			double LookAtHeightCm = 92.0;
			float FovDeg = 46.0f;
			double SunElevDeg = 35.0;
		};

		struct FAnimGymFrameMetric
		{
			int32 FrameIndex = 0;
			FString FileName;
			bool bOk = false;
			double TimeSec = 0.0;
			double PelvisZCm = 0.0;
			double LeftFootOffsetCm = 0.0;
			double RightFootOffsetCm = 0.0;
			double LeftHandGripErrCm = 0.0;
			FString MotionMatchedClip;
			FString TraversalClip;
			FString CoverState;
			FString FacialMood;
			double FacialBlinkAlpha = 0.0;
			double FacialJawOpenAlpha = 0.0;
		};

		struct FAnimGymClipTelemetry
		{
			FString ClipName;
			FString Label;
			int32 FramesCaptured = 0;
			int32 FramesExpected = FramesPerClip;
			double PelvisZMinCm = 0.0;
			double PelvisZMaxCm = 0.0;
			double LeftFootOffsetCm = 0.0;
			double RightFootOffsetCm = 0.0;
			double MaxAbsFootOffsetCm = 0.0;
			double LeftHandGripErrCm = 0.0;
			int32 MmHitCount = 0;
			int32 MmSearchCount = 0;
			FString TraversalClipPath;
			double TraversalApexZCm = 0.0;
			bool bTraversalCompleted = false;
			TArray<FString> CoverStatesVisited;
			TArray<FString> FacialMoodsVisited;
			int32 FacialCurveCount = 0;
			double FacialMaxBlinkAlpha = 0.0;
			double FacialMaxJawOpenAlpha = 0.0;
			FString KimodoSequencePath;
			bool bKimodoSequenceLoaded = false;
			bool bKimodoFallbackUsed = false;
			bool bPassed = false;
			TArray<FAnimGymFrameMetric> Frames;
		};

		struct FAnimGymState
		{
			bool bInitialized = false;
			bool bActive = false;
			bool bDone = false;
			bool bCleanedUp = false;
			bool bForceKimodoMode = false;
			bool bKimodoModeActive = false;
			uint64 LastTickFrame = MAX_uint64;

			FString SiteAssetId;
			bool bOwnedSite = false;
			TWeakObjectPtr<ASpaceSite> Site;
			TWeakObjectPtr<ACameraActor> GymCamera;
			bool bOwnedCamera = false;
			TWeakObjectPtr<ASpaceNpc> SubjectNpc;
			TArray<TWeakObjectPtr<AStaticMeshActor>> RulerActors;
			TArray<TWeakObjectPtr<AStaticMeshActor>> CatwalkActors;
			TArray<TWeakObjectPtr<AStaticMeshActor>> BarricadeActors;
			TArray<TWeakObjectPtr<AStaticMeshActor>> KimodoPropActors;
			TArray<TWeakObjectPtr<APointLight>> FillLights;
			TWeakObjectPtr<UAnimSequence> ActiveKimodoSequence;
			bool bActiveClipKimodoLoaded = false;

			TWeakObjectPtr<ASpaceShip> HiddenDefaultShip;
			bool bDefaultShipWasHidden = false;
			bool bDefaultShipHadCollision = true;
			TWeakObjectPtr<ASpaceCharacter> HiddenWalker;
			bool bWalkerWasHidden = false;
			bool bWalkerHadCollision = true;

			ASpaceShip::FPad ApronPad;
			FVector ApronOriginCm = FVector::ZeroVector;
			FVector ApronForward = FVector::ForwardVector;
			FVector ApronRight = FVector::RightVector;
			FVector ApronUp = FVector::UpVector;
			FVector ActiveFloorOriginCm = FVector::ZeroVector;
			double SubjectRootOffsetAlongUpCm = 91.0;
			planet::Vec3d SiteDir{ 1.0, 0.0, 0.0 };
			planet::Vec3d SiteNorth{ 0.0, 0.0, 1.0 };

			bool bSavedExposure = false;
			bool bSavedOverrideMinEV = false;
			bool bSavedOverrideMaxEV = false;
			float SavedMinEV = 12.6f;
			float SavedMaxEV = 14.0f;
			bool bSavedSkyIntensity = false;
			float SavedSkyIntensity = 1.0f;

			TArray<FAnimGymClipSpec> Clips;
			TArray<FAnimGymClipTelemetry> ClipTelemetry;
			int32 ActiveFramesPerClip = FramesPerClip;
			float ActiveFrameStepSec = FrameStepSec;
			int32 ClipIdx = 0;
			int32 FrameIdx = 0;
			int32 SubPhase = 0; // 0 = stage clip, 1 = settle clip, 2 = step & render wait, 3 = await PNG
			double SubClock = 0.0;
			double QuietClock = 0.0;
			int32 VtWarmupFrames = 0;
			int32 RenderWaitFrames = 0;
			bool bRecapturedSky = false;
			bool bLoggedTimeout = false;
			FString PendingPath;
			int32 TotalFramesCaptured = 0;
			FVector SmoothedFollowFloorCm = FVector::ZeroVector;
			bool bHasSmoothedFollowFloor = false;

			// Per-clip running accumulators
			int32 ClipStartMmHits = 0;
			int32 ClipStartMmSearches = 0;
			FAnimGymClipTelemetry CurrentClipMetric;
			bool bClipPelvisInitialized = false;

			// Active showcase sub-controllers for Clips 8-10 (GASP vault, Division cover, RigLogic facial closeup)
			FSpaceTraversalController TraversalController;
			FSpaceTraversalAnimSnapshot LastTraversalSnapshot;
			FVector BarricadeCenterCm = FVector::ZeroVector;
			FVector VaultLandingFloorCm = FVector::ZeroVector;
			bool bVaultStarted = false;
			int32 VaultPostLandingFrames = 0;

			FSpaceCoverQuery CoverQuery;
			FSpaceDivisionCoverController CoverController;
			FSpaceCoverAnimSnapshot LastCoverSnapshot;
			FVector CoverThreatWorldCm = FVector::ZeroVector;

			float FacialTimeOffsetSec = 0.0f;
			ESpaceFacialMood LastFacialMood = ESpaceFacialMood::Neutral;
			double LastFacialBlinkAlpha = 0.0;
			double LastFacialJawOpenAlpha = 0.0;
			int32 LastFacialCurveCount = 0;

			// Standalone RunAnimGymShowcase(UWorld*) fallback backing fields
			FString FallbackShotDir;
			planet::Vec3d FallbackSunPlanetM{ 0.0, 0.0, 0.0 };
			planet::Vec3d FallbackViewPlanetM{ 0.0, 0.0, 0.0 };
			int32 FallbackTestFailures = 0;
			bool bFallbackShowcaseCameraActive = true;
			bool bFallbackArdenPlacesPopulated = false;
			TArray<TObjectPtr<ASpaceSite>> FallbackStreamedActors;
		};

		static FAnimGymState GAnimGym;

		static bool FindGentleGymGround(
			const planet::TerrainModel& Terrain,
			planet::Vec3d& OutDir,
			planet::Vec3d& OutNorth)
		{
			uint64 Rng = 0xA17B69E1ull ^ static_cast<uint64>(Terrain.params().seed);
			double BestCost = TNumericLimits<double>::Max();
			planet::Vec3d BestDir{ 1.0, 0.0, 0.0 };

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

		static void ApplyGymDaylightExposure(UWorld* InWorld, ASkyLight* InSkyLight)
		{
			if (InWorld)
			{
				for (TActorIterator<APostProcessVolume> VolIt(InWorld); VolIt; ++VolIt)
				{
					APostProcessVolume* Vol = *VolIt;
					if (Vol && Vol->bUnbound)
					{
						if (!GAnimGym.bSavedExposure)
						{
							GAnimGym.bSavedOverrideMinEV = Vol->Settings.bOverride_AutoExposureMinBrightness;
							GAnimGym.bSavedOverrideMaxEV = Vol->Settings.bOverride_AutoExposureMaxBrightness;
							GAnimGym.SavedMinEV = Vol->Settings.AutoExposureMinBrightness;
							GAnimGym.SavedMaxEV = Vol->Settings.AutoExposureMaxBrightness;
							GAnimGym.bSavedExposure = true;
						}
						Vol->Settings.bOverride_AutoExposureMinBrightness = true;
						Vol->Settings.AutoExposureMinBrightness = TargetGymDaylightEV;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = true;
						Vol->Settings.AutoExposureMaxBrightness = TargetGymDaylightEV;
						break;
					}
				}
			}

			if (InSkyLight)
			{
				if (USkyLightComponent* SkyComp = InSkyLight->GetLightComponent())
				{
					if (!GAnimGym.bSavedSkyIntensity)
					{
						GAnimGym.SavedSkyIntensity = SkyComp->Intensity;
						GAnimGym.bSavedSkyIntensity = true;
					}
					SkyComp->SetIntensity(1.45f);
				}
			}
		}

		static void RestoreLightingAndExposure(UWorld* InWorld, ASkyLight* InSkyLight)
		{
			if (InWorld && GAnimGym.bSavedExposure)
			{
				for (TActorIterator<APostProcessVolume> VolIt(InWorld); VolIt; ++VolIt)
				{
					APostProcessVolume* Vol = *VolIt;
					if (Vol && Vol->bUnbound)
					{
						Vol->Settings.bOverride_AutoExposureMinBrightness = GAnimGym.bSavedOverrideMinEV;
						Vol->Settings.AutoExposureMinBrightness = GAnimGym.SavedMinEV;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = GAnimGym.bSavedOverrideMaxEV;
						Vol->Settings.AutoExposureMaxBrightness = GAnimGym.SavedMaxEV;
						break;
					}
				}
				GAnimGym.bSavedExposure = false;
			}

			if (InSkyLight && GAnimGym.bSavedSkyIntensity)
			{
				if (USkyLightComponent* SkyComp = InSkyLight->GetLightComponent())
				{
					SkyComp->SetIntensity(GAnimGym.SavedSkyIntensity);
				}
				GAnimGym.bSavedSkyIntensity = false;
			}
		}

		static void UpdateGymSun(
			FSpaceKitShowcaseContext& Ctx,
			const FVector& SubjectWorldCm,
			const FVector& CamToSubjectDir,
			const FVector& UpWorld,
			const double SunElevDeg)
		{
			// Position bright front-3/4 sunlight behind & slightly right of the camera so faces, hands,
			// weapons, knees, and height ruler bars are 100% clearly lit with zero dark silhouettes.
			const auto ToPlanetDir = [](const FVector& Vec) -> planet::Vec3d
			{
				return planet::normalized(planet::Vec3d(Vec.X, -Vec.Y, Vec.Z));
			};
			const FVector TowardCamera = (-CamToSubjectDir).GetSafeNormal(UE_SMALL_NUMBER, GAnimGym.ApronRight);
			FVector KeyHoriz = TowardCamera - UpWorld * FVector::DotProduct(TowardCamera, UpWorld);
			KeyHoriz = KeyHoriz.GetSafeNormal(UE_SMALL_NUMBER, GAnimGym.ApronRight);
			const FVector KeySide = FVector::CrossProduct(UpWorld, KeyHoriz).GetSafeNormal(UE_SMALL_NUMBER, GAnimGym.ApronForward);

			const double KeyAngleRad = FMath::DegreesToRadians(28.0);
			const double ElRad = FMath::DegreesToRadians(SunElevDeg);
			const FVector SunDirWorld = (
				(KeyHoriz * FMath::Cos(KeyAngleRad) + KeySide * FMath::Sin(KeyAngleRad)) * FMath::Cos(ElRad)
				+ UpWorld * FMath::Sin(ElRad)).GetSafeNormal();

			Ctx.SunPlanetM = PlanetUnreal::ToPlanetPosition(SubjectWorldCm) + ToPlanetDir(SunDirWorld) * ASpaceSky::SunDistanceM;
		}

		static bool SweepDeckSurfaceCm(
			UWorld* InWorld,
			const FVector& HintCm,
			const FVector& UpAxis,
			const TArray<AActor*>& IgnoreActors,
			const double UpProbeCm,
			const double DownProbeCm,
			FVector& OutFloorCm)
		{
			OutFloorCm = HintCm;
			if (!InWorld)
			{
				return false;
			}
			FCollisionQueryParams QueryParams(FName(TEXT("AnimGymDeckSweep")), true);
			for (AActor* Ign : IgnoreActors)
			{
				if (Ign)
				{
					QueryParams.AddIgnoredActor(Ign);
				}
			}
			FHitResult Hit;
			const FVector StartCm = HintCm + UpAxis * UpProbeCm;
			const FVector EndCm = HintCm - UpAxis * DownProbeCm;
			// Use 7.5 cm foot-sole sphere sweep so open-grid steel catwalk grates resolve cleanly to deck top!
			if (InWorld->SweepSingleByChannel(
				Hit,
				StartCm,
				EndCm,
				FQuat::Identity,
				ECC_Visibility,
				FCollisionShape::MakeSphere(7.5f),
				QueryParams)
				&& !Hit.bStartPenetrating)
			{
				OutFloorCm = Hit.ImpactPoint;
				return true;
			}
			return false;
		}

		static UStaticMesh* LoadFirstValidMesh(const TCHAR* PrimaryPath, const TCHAR* FallbackPath)
		{
			if (PrimaryPath && *PrimaryPath)
			{
				if (UStaticMesh* Primary = LoadObject<UStaticMesh>(nullptr, PrimaryPath))
				{
					return Primary;
				}
			}
			if (FallbackPath && *FallbackPath)
			{
				if (UStaticMesh* Fallback = LoadObject<UStaticMesh>(nullptr, FallbackPath))
				{
					return Fallback;
				}
			}
			return nullptr;
		}

		static AStaticMeshActor* SpawnScaledGymMesh(
			UWorld* InWorld,
			const TCHAR* PrimaryMeshPath,
			const TCHAR* FallbackMeshPath,
			const TCHAR* OptionalMatPath,
			const FVector& WorldCenterCm,
			const FQuat& WorldRot,
			const FVector& DesiredSizeCm,
			const bool bEnableCollision,
			TArray<TWeakObjectPtr<AStaticMeshActor>>& OutBucket)
		{
			if (!InWorld)
			{
				return nullptr;
			}
			UStaticMesh* MeshAsset = LoadFirstValidMesh(PrimaryMeshPath, FallbackMeshPath);
			if (!MeshAsset)
			{
				return nullptr;
			}
			const FBox LocalBox = MeshAsset->GetBoundingBox();
			const FVector RawSize = LocalBox.GetSize();
			const FVector Scale3D(
				(RawSize.X > 1.0) ? (DesiredSizeCm.X / RawSize.X) : 1.0,
				(RawSize.Y > 1.0) ? (DesiredSizeCm.Y / RawSize.Y) : 1.0,
				(RawSize.Z > 1.0) ? (DesiredSizeCm.Z / RawSize.Z) : 1.0);
			const FVector LocalCenterScaled = LocalBox.GetCenter() * Scale3D;
			const FVector SpawnLoc = WorldCenterCm - WorldRot.RotateVector(LocalCenterScaled);

			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* MeshActor = InWorld->SpawnActor<AStaticMeshActor>(SpawnLoc, WorldRot.Rotator(), SpawnParams);
			if (!MeshActor || !MeshActor->GetStaticMeshComponent())
			{
				if (MeshActor)
				{
					MeshActor->Destroy();
				}
				return nullptr;
			}
			MeshActor->SetMobility(EComponentMobility::Movable);
			UStaticMeshComponent* MeshComp = MeshActor->GetStaticMeshComponent();
			MeshComp->SetStaticMesh(MeshAsset);
			MeshActor->SetActorScale3D(Scale3D);
			if (OptionalMatPath && *OptionalMatPath)
			{
				if (UMaterialInterface* OverrideMat = LoadObject<UMaterialInterface>(nullptr, OptionalMatPath))
				{
					const int32 MatCount = FMath::Max(1, MeshComp->GetNumMaterials());
					for (int32 MatIdx = 0; MatIdx < MatCount; ++MatIdx)
					{
						MeshComp->SetMaterial(MatIdx, OverrideMat);
					}
				}
			}
			if (bEnableCollision)
			{
				MeshComp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
				MeshComp->SetCollisionResponseToAllChannels(ECR_Block);
			}
			else
			{
				MeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			}
			OutBucket.Add(MeshActor);
			return MeshActor;
		}

		static void DestroyActorBucket(TArray<TWeakObjectPtr<AStaticMeshActor>>& Bucket)
		{
			for (TWeakObjectPtr<AStaticMeshActor>& WeakProp : Bucket)
			{
				if (AStaticMeshActor* PropPtr = WeakProp.Get())
				{
					PropPtr->Destroy();
				}
			}
			Bucket.Reset();
		}

		static void DestroyLightBucket(TArray<TWeakObjectPtr<APointLight>>& Bucket)
		{
			for (TWeakObjectPtr<APointLight>& WeakLight : Bucket)
			{
				if (APointLight* LightPtr = WeakLight.Get())
				{
					LightPtr->Destroy();
				}
			}
			Bucket.Reset();
		}

		static void SpawnGymFillLight(
			UWorld* InWorld,
			const FVector& WorldCm,
			const FLinearColor& LightColor,
			const float Lumens,
			const float AttenuationRadiusCm)
		{
			if (!InWorld)
			{
				return;
			}
			FActorSpawnParameters LightParams;
			LightParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			APointLight* FillActor = InWorld->SpawnActor<APointLight>(WorldCm, FRotator::ZeroRotator, LightParams);
			if (FillActor)
			{
				if (UPointLightComponent* PointComp = Cast<UPointLightComponent>(FillActor->GetLightComponent()))
				{
					FillActor->SetMobility(EComponentMobility::Movable);
					PointComp->SetIntensityUnits(ELightUnits::Lumens);
					PointComp->SetIntensity(Lumens);
					PointComp->SetLightColor(LightColor);
					PointComp->SetAttenuationRadius(AttenuationRadiusCm);
					PointComp->SetCastShadows(false);
					GAnimGym.FillLights.Add(FillActor);
				}
			}
		}

		/**
		 * Spawns the high-contrast calibrated metric height ruler backdrop directly behind the actor
		 * at exact heights 0.0 m, 0.5 m, 1.0 m, 1.5 m, and 1.75 m (zero collision so foot traces stay pure).
		 */
		static void BuildCalibratedHeightRuler(
			UWorld* InWorld,
			const FVector& FloorOriginCm,
			const FVector& WalkFwd,
			const FVector& ActorRight,
			const FVector& UpAxis)
		{
			DestroyActorBucket(GAnimGym.RulerActors);
			if (!InWorld)
			{
				return;
			}

			// Place ruler 145 cm to actor's left (directly behind the actor from the front-right 3/4 camera).
			const FVector RulerBaseCm = FloorOriginCm - ActorRight * 145.0;
			const FQuat RulerRot = FRotationMatrix::MakeFromXZ(WalkFwd, UpAxis).ToQuat();

			// Twin structural vertical I-beam posts at +/- 132 cm along walk axis, 205 cm tall.
			const double PostOffsetsCm[2] = { -132.0, 132.0 };
			for (int32 PostIdx = 0; PostIdx < 2; ++PostIdx)
			{
				const FVector PostCenterCm = RulerBaseCm + WalkFwd * PostOffsetsCm[PostIdx] + UpAxis * 102.5;
				SpawnScaledGymMesh(
					InWorld,
					TEXT("/Game/Art/Modular/MicroKit/SM_mk_ibeam_column_4m.SM_mk_ibeam_column_4m"),
					TEXT("/Game/Blocks/SM_sign_pylon.SM_sign_pylon"),
					TEXT("/Game/Blocks/M_Block_armor_plate.M_Block_armor_plate"),
					PostCenterCm,
					RulerRot,
					FVector(9.0, 9.0, 205.0),
					false,
					GAnimGym.RulerActors);
			}

			// High-contrast calibrated horizontal scale bars at 0.0 m, 0.5 m, 1.0 m, 1.5 m, 1.75 m.
			// Uses bright luminous SM_lamp_strip bars at major heights (0.0, 1.0, 1.75 m) and brushed-metal
			// crossbars at 0.5 m and 1.5 m so pelvis/knee/heel elevations read instantly to the centimeter!
			for (int32 MarkIdx = 0; MarkIdx < UE_ARRAY_COUNT(GymRulerHeightsCm); ++MarkIdx)
			{
				const double MarkZCm = GymRulerHeightsCm[MarkIdx];
				const bool bMajorMark = (MarkIdx == 0 || MarkIdx == 2 || MarkIdx == 4);
				const FVector BarCenterCm = RulerBaseCm + UpAxis * (MarkZCm + (MarkIdx == 0 ? 1.5 : 0.0));
				const TCHAR* BarMesh = bMajorMark
					? TEXT("/Game/Blocks/SM_lamp_strip.SM_lamp_strip")
					: TEXT("/Game/Blocks/SM_arch_beam.SM_arch_beam");
				const TCHAR* BarMat = bMajorMark
					? nullptr
					: TEXT("/Game/Blocks/M_Block_brushed_metal.M_Block_brushed_metal");
				SpawnScaledGymMesh(
					InWorld,
					BarMesh,
					TEXT("/Game/Blocks/SM_arch_beam.SM_arch_beam"),
					BarMat,
					BarCenterCm,
					RulerRot,
					FVector(262.0, 4.0, bMajorMark ? 3.2 : 2.4),
					false,
					GAnimGym.RulerActors);
			}
		}

		/**
		 * Spawns an elevated open-grid steel catwalk span (48 cm clear air void above the apron pad)
		 * so Clip 2 (`walk_catwalk_profile`) tests Foot-Lock IK sphere sweeps over real steel grate bars!
		 */
		static FVector BuildOpenGrateCatwalkStage(
			UWorld* InWorld,
			const FVector& ApronFloorCm,
			const FVector& WalkFwd,
			const FVector& UpAxis)
		{
			DestroyActorBucket(GAnimGym.CatwalkActors);
			if (!InWorld)
			{
				return ApronFloorCm;
			}

			const double CatwalkElevCm = 48.0;
			const FQuat DeckRot = FRotationMatrix::MakeFromXZ(WalkFwd, UpAxis).ToQuat();

			// Twin support piers at +/- 175 cm along walk line
			const double PierOffsetsCm[2] = { -175.0, 175.0 };
			for (int32 PierIdx = 0; PierIdx < 2; ++PierIdx)
			{
				const FVector PierCenterCm = ApronFloorCm + WalkFwd * PierOffsetsCm[PierIdx] + UpAxis * (CatwalkElevCm * 0.5);
				SpawnScaledGymMesh(
					InWorld,
					TEXT("/Game/Art/Modular/MicroKit/SM_mk_ibeam_column_4m.SM_mk_ibeam_column_4m"),
					TEXT("/Game/Blocks/SM_bollard.SM_bollard"),
					TEXT("/Game/Blocks/M_Block_armor_plate.M_Block_armor_plate"),
					PierCenterCm,
					DeckRot,
					FVector(24.0, 130.0, CatwalkElevCm),
					true,
					GAnimGym.CatwalkActors);
			}

			// Primary open-grid steel catwalk grate span (400 cm long x 145 cm wide)
			UStaticMesh* CatwalkMesh = LoadFirstValidMesh(
				TEXT("/Game/Art/Modular/MicroKit/SM_mk_catwalk_grate_4m.SM_mk_catwalk_grate_4m"),
				TEXT("/Game/Art/Modular/MicroKitVerticalityAlley/SM_mkvm_open_mezzanine_catwalk_6m.SM_mkvm_open_mezzanine_catwalk_6m"));
			FVector DeckTopCm = ApronFloorCm + UpAxis * (CatwalkElevCm + 12.0);
			if (CatwalkMesh)
			{
				const FBox RawBox = CatwalkMesh->GetBoundingBox();
				const FVector RawSize = RawBox.GetSize();
				const bool bLongIsY = (RawSize.Y > RawSize.X);
				const FQuat AlignedRot = bLongIsY
					? (DeckRot * FQuat(FVector::UpVector, UE_HALF_PI))
					: DeckRot;
				const FVector SpawnLoc = ApronFloorCm + UpAxis * (CatwalkElevCm - RawBox.Min.Z);

				FActorSpawnParameters CatParams;
				CatParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				AStaticMeshActor* CatActor = InWorld->SpawnActor<AStaticMeshActor>(SpawnLoc, AlignedRot.Rotator(), CatParams);
				if (CatActor && CatActor->GetStaticMeshComponent())
				{
					CatActor->SetMobility(EComponentMobility::Movable);
					UStaticMeshComponent* CatComp = CatActor->GetStaticMeshComponent();
					CatComp->SetStaticMesh(CatwalkMesh);
					CatComp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
					CatComp->SetCollisionResponseToAllChannels(ECR_Block);
					CatComp->UpdateComponentToWorld();
					CatComp->RecreatePhysicsState();
					GAnimGym.CatwalkActors.Add(CatActor);

					// Measure the actual spawned catwalk component's top bounding Z & walkable grate deck along UpAxis.
					// SM_mk_catwalk_grate_4m has under-deck trusses down to Min.Z (~-82.2 cm), walkable open steel grate
					// at local Z = 0.0 cm, and 14 cm outer side toe-kick curbs rising to Max.Z (~+14.0 cm).
					const FBox WorldCatBox = CatComp->CalcBounds(CatComp->GetComponentTransform()).GetBox();
					double CompTopLiftCm = CatwalkElevCm + RawSize.Z;
					if (WorldCatBox.IsValid)
					{
						const FVector BoxCorners[8] = {
							FVector(WorldCatBox.Min.X, WorldCatBox.Min.Y, WorldCatBox.Min.Z),
							FVector(WorldCatBox.Max.X, WorldCatBox.Min.Y, WorldCatBox.Min.Z),
							FVector(WorldCatBox.Min.X, WorldCatBox.Max.Y, WorldCatBox.Min.Z),
							FVector(WorldCatBox.Max.X, WorldCatBox.Max.Y, WorldCatBox.Min.Z),
							FVector(WorldCatBox.Min.X, WorldCatBox.Min.Y, WorldCatBox.Max.Z),
							FVector(WorldCatBox.Max.X, WorldCatBox.Min.Y, WorldCatBox.Max.Z),
							FVector(WorldCatBox.Min.X, WorldCatBox.Max.Y, WorldCatBox.Max.Z),
							FVector(WorldCatBox.Max.X, WorldCatBox.Max.Y, WorldCatBox.Max.Z),
						};
						double MaxProjCm = -TNumericLimits<double>::Max();
						for (int32 CornerIdx = 0; CornerIdx < 8; ++CornerIdx)
						{
							MaxProjCm = FMath::Max(MaxProjCm, FVector::DotProduct(BoxCorners[CornerIdx] - ApronFloorCm, UpAxis));
						}
						if (MaxProjCm > CatwalkElevCm)
						{
							CompTopLiftCm = MaxProjCm;
						}
					}

					const double GrateDeckLiftCm = (RawBox.Min.Z < -10.0 && RawBox.Max.Z >= -2.0)
						? (CatwalkElevCm - RawBox.Min.Z)
						: CompTopLiftCm;

					// Sphere-sweep straight down the catwalk centerline (between outer curbs) from above CompTopLiftCm
					// so walker feet land directly ON TOP of the open steel grating matching Foot-Lock IK 1:1.
					TArray<AActor*> EmptyIgnore;
					FVector SweptDeckCm = ApronFloorCm + UpAxis * GrateDeckLiftCm;
					const bool bSweptCatwalk = SweepDeckSurfaceCm(
						InWorld,
						ApronFloorCm + UpAxis * CompTopLiftCm,
						UpAxis,
						EmptyIgnore,
						80.0,
						RawSize.Z + 40.0,
						SweptDeckCm);
					const double MeasuredLiftCm = FVector::DotProduct(SweptDeckCm - ApronFloorCm, UpAxis);
					const double ResolvedDeckLiftCm = (bSweptCatwalk
						&& MeasuredLiftCm >= (GrateDeckLiftCm - 8.0)
						&& MeasuredLiftCm <= (CompTopLiftCm + 5.0))
						? MeasuredLiftCm
						: GrateDeckLiftCm;
					DeckTopCm = ApronFloorCm + UpAxis * ResolvedDeckLiftCm;
					UE_LOG(LogSpaceAnimGymShowcase, Display,
						TEXT("[anim_gym] catwalk deck resolved: elev=%.1fcm grate=%.1fcm top=%.1fcm swept=%.1fcm -> deck=%.1fcm"),
						CatwalkElevCm,
						GrateDeckLiftCm,
						CompTopLiftCm,
						bSweptCatwalk ? MeasuredLiftCm : -1.0,
						ResolvedDeckLiftCm);
				}
			}
			return DeckTopCm;
		}

		/**
		 * Spawns our Tier-3 `mkh_deployable_cover_barricade` (exact 1.05 m canonical height,
		 * 2.40 m width perpendicular to WalkFwd, 0.56 m thickness) flush on FloorCm with full collision.
		 */
		static void BuildBarricadeStage(
			UWorld* InWorld,
			const FVector& BarricadeFloorCm,
			const FVector& ActorRight,
			const FVector& UpAxis)
		{
			DestroyActorBucket(GAnimGym.BarricadeActors);
			if (!InWorld)
			{
				return;
			}

			UStaticMesh* BarricadeMesh = LoadFirstValidMesh(
				TEXT("/Game/Art/Modular/MicroKitHangarArmory/SM_mkh_deployable_cover_barricade.SM_mkh_deployable_cover_barricade"),
				TEXT("/Game/Art/Modular/MicroKitUnderworldGrunge/SM_mku_battered_concrete_bollard_row_4m.SM_mku_battered_concrete_bollard_row_4m"));
			if (!BarricadeMesh)
			{
				return;
			}

			const FBox RawBox = BarricadeMesh->GetBoundingBox();
			const FVector RawSize = RawBox.GetSize();
			const bool bWidthIsX = (RawSize.X >= RawSize.Y);
			// Align the barricade's long axis along -ActorRight so its ballistic face is perpendicular to WalkFwd.
			const FQuat BaseRot = FRotationMatrix::MakeFromXZ(-ActorRight, UpAxis).ToQuat();
			const FQuat AlignedRot = bWidthIsX
				? BaseRot
				: (BaseRot * FQuat(FVector::UpVector, UE_HALF_PI));
			const FVector DesiredSizeLocal = bWidthIsX
				? FVector(GymBarricadeWidthCm, GymBarricadeDepthCm, GymBarricadeHeightCm)
				: FVector(GymBarricadeDepthCm, GymBarricadeWidthCm, GymBarricadeHeightCm);
			const FVector Scale3D(
				(RawSize.X > 1.0) ? (DesiredSizeLocal.X / RawSize.X) : 1.0,
				(RawSize.Y > 1.0) ? (DesiredSizeLocal.Y / RawSize.Y) : 1.0,
				(RawSize.Z > 1.0) ? (DesiredSizeLocal.Z / RawSize.Z) : 1.0);
			const FVector LocalBottomCenterScaled(
				RawBox.GetCenter().X * Scale3D.X,
				RawBox.GetCenter().Y * Scale3D.Y,
				RawBox.Min.Z * Scale3D.Z);
			const FVector SpawnLoc = BarricadeFloorCm - AlignedRot.RotateVector(LocalBottomCenterScaled);

			FActorSpawnParameters BarParams;
			BarParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* BarActor = InWorld->SpawnActor<AStaticMeshActor>(SpawnLoc, AlignedRot.Rotator(), BarParams);
			if (BarActor && BarActor->GetStaticMeshComponent())
			{
				BarActor->SetMobility(EComponentMobility::Movable);
				UStaticMeshComponent* BarComp = BarActor->GetStaticMeshComponent();
				BarComp->SetStaticMesh(BarricadeMesh);
				BarActor->SetActorScale3D(Scale3D);
				BarComp->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
				BarComp->SetCollisionResponseToAllChannels(ECR_Block);
				BarComp->UpdateComponentToWorld();
				BarComp->RecreatePhysicsState();
				GAnimGym.BarricadeActors.Add(BarActor);
			}
		}

		/**
		 * Spawns calibrated ergonomic reference props for the 5-clip NVIDIA Kimodo PoC Showcase:
		 *   - LowCoverBarricade:  1.05 m ballistic barricade (SM_mkh_deployable_cover_barricade)
		 *   - DinerBoothAndTable: 0.48 m seat bench + 0.76 m dining table
		 *   - Workbench:          0.95 m industrial metal workbench 0.58 m ahead of operator
		 *   - CrewBunk:           0.52 m crew bunk mattress + 0.62 m pillow bolster
		 */
		static void BuildKimodoPropStage(
			UWorld* InWorld,
			const EAnimGymKimodoPropKind PropKind,
			const FVector& FloorOriginCm,
			const FVector& WalkFwd,
			const FVector& ActorRight,
			const FVector& UpAxis)
		{
			DestroyActorBucket(GAnimGym.KimodoPropActors);
			if (!InWorld || PropKind == EAnimGymKimodoPropKind::None)
			{
				return;
			}

			const FQuat StageRot = FRotationMatrix::MakeFromXZ(WalkFwd, UpAxis).ToQuat();
			if (PropKind == EAnimGymKimodoPropKind::LowCoverBarricade)
			{
				BuildBarricadeStage(InWorld, FloorOriginCm + WalkFwd * 72.0, ActorRight, UpAxis);
			}
			else if (PropKind == EAnimGymKimodoPropKind::DinerBoothAndTable)
			{
				// 0.48 m diner booth seat pan (canonical ergonomic_standards.json: seat_pan_z_m = 0.48 m)
				SpawnScaledGymMesh(
					InWorld,
					TEXT("/Game/Blocks/SM_bench.SM_bench"),
					TEXT("/Game/Blocks/SM_arch_beam.SM_arch_beam"),
					TEXT("/Game/Blocks/M_Block_fabric_weave.M_Block_fabric_weave"),
					FloorOriginCm - WalkFwd * 8.0 + UpAxis * 24.0,
					StageRot,
					FVector(52.0, 128.0, 48.0),
					false,
					GAnimGym.KimodoPropActors);
				// 0.76 m dining table surface (canonical ergonomic_standards.json: table_or_desk_top_z_m = 0.76 m)
				SpawnScaledGymMesh(
					InWorld,
					TEXT("/Game/Art/Modular/MicroKitVerticalityAlley/SM_mkvm_alley_folding_noodle_table_2m.SM_mkvm_alley_folding_noodle_table_2m"),
					TEXT("/Game/Blocks/SM_bar_counter.SM_bar_counter"),
					nullptr,
					FloorOriginCm + WalkFwd * 62.0 + UpAxis * 38.0,
					StageRot,
					FVector(76.0, 136.0, 76.0),
					false,
					GAnimGym.KimodoPropActors);
			}
			else if (PropKind == EAnimGymKimodoPropKind::Workbench)
			{
				// 0.95 m industrial workbench standing 0.58 m in front of operator (depth 80 cm -> center +98 cm)
				SpawnScaledGymMesh(
					InWorld,
					TEXT("/Game/Art/Modular/MicroKitFrontier/SM_mkf_tool_workbench_4m.SM_mkf_tool_workbench_4m"),
					TEXT("/Game/Blocks/SM_bar_counter.SM_bar_counter"),
					nullptr,
					FloorOriginCm + WalkFwd * 98.0 + UpAxis * 47.5,
					StageRot,
					FVector(80.0, 185.0, 95.0),
					false,
					GAnimGym.KimodoPropActors);
			}
			else if (PropKind == EAnimGymKimodoPropKind::CrewBunk)
			{
				// 0.52 m crew bunk mattress (canonical mattress_surface_z_m = 0.52 m)
				SpawnScaledGymMesh(
					InWorld,
					TEXT("/Game/Art/Modular/MicroKitLivingCivic/SM_mkl_medbay_scanner_bed.SM_mkl_medbay_scanner_bed"),
					TEXT("/Game/Blocks/SM_bench.SM_bench"),
					TEXT("/Game/Blocks/M_Block_fabric_weave.M_Block_fabric_weave"),
					FloorOriginCm + WalkFwd * 52.0 + UpAxis * 26.0,
					StageRot,
					FVector(95.0, 205.0, 52.0),
					false,
					GAnimGym.KimodoPropActors);
				// 0.62 m pillow bolster resting on mattress top (+72 cm along bunk, 10 cm tall -> top at 62 cm)
				SpawnScaledGymMesh(
					InWorld,
					TEXT("/Game/Blocks/SM_bench.SM_bench"),
					TEXT("/Game/Blocks/SM_arch_beam.SM_arch_beam"),
					TEXT("/Game/Blocks/M_Block_interior_panel.M_Block_interior_panel"),
					FloorOriginCm + WalkFwd * 52.0 + ActorRight * 72.0 + UpAxis * 57.0,
					StageRot,
					FVector(62.0, 34.0, 10.0),
					false,
					GAnimGym.KimodoPropActors);
			}
		}

		static UAnimSequence* ResolveKimodoAnimSequence(
			const FAnimGymClipSpec& ClipSpec,
			FString& OutResolvedPath)
		{
			OutResolvedPath.Reset();
			if (!ClipSpec.PrimarySequencePath.IsEmpty())
			{
				if (UAnimSequence* PrimarySeq = LoadObject<UAnimSequence>(nullptr, *ClipSpec.PrimarySequencePath))
				{
					OutResolvedPath = ClipSpec.PrimarySequencePath;
					return PrimarySeq;
				}
			}
			if (!ClipSpec.FallbackSequencePath.IsEmpty())
			{
				if (UAnimSequence* SecondarySeq = LoadObject<UAnimSequence>(nullptr, *ClipSpec.FallbackSequencePath))
				{
					OutResolvedPath = ClipSpec.FallbackSequencePath;
					return SecondarySeq;
				}
			}
			return nullptr;
		}

		static const TCHAR* CoverStateToName(const ESpaceCoverState InState)
		{
			switch (InState)
			{
			case ESpaceCoverState::Exposed:              return TEXT("Exposed");
			case ESpaceCoverState::ApproachingCover:     return TEXT("ApproachingCover");
			case ESpaceCoverState::CoverIdle:            return TEXT("CoverIdle");
			case ESpaceCoverState::CoverMoveAlongEdge:   return TEXT("CoverMoveAlongEdge");
			case ESpaceCoverState::CoverPeekOverTop:     return TEXT("CoverPeekOverTop");
			case ESpaceCoverState::CoverPeekLeftCorner:  return TEXT("CoverPeekLeftCorner");
			case ESpaceCoverState::CoverPeekRightCorner: return TEXT("CoverPeekRightCorner");
			case ESpaceCoverState::CoverBlindFire:       return TEXT("CoverBlindFire");
			case ESpaceCoverState::CoverReloading:       return TEXT("CoverReloading");
			case ESpaceCoverState::CoverToCoverDash:     return TEXT("CoverToCoverDash");
			case ESpaceCoverState::VaultingOverLowCover: return TEXT("VaultingOverLowCover");
			default:                                     return TEXT("Exposed");
			}
		}

		/**
		 * Finds the earliest deterministic natural blink peak in SpaceMetaHuman::EvaluateExpressiveRigLogicCurves
		 * for PersonalitySeed and returns a time offset that lands that authentic blink cleanly at ~0.33 s (Beat 1).
		 */
		static float ComputeFacialBlinkTimeOffsetSec(const uint32 PersonalitySeed)
		{
			static const FName CurveBlinkL(TEXT("CTRL_expressions_eyeBlinkL"));
			FSpaceFacialStateInput ProbeIn;
			ProbeIn.Mood = ESpaceFacialMood::RelaxedSmile;
			ProbeIn.MoodWeight = 1.0f;
			ProbeIn.PersonalitySeed = PersonalitySeed;
			ProbeIn.bIsSpeaking = true;

			float BestBlinkVal = 0.0f;
			float BestBlinkTime = 0.33f;
			for (int32 StepIdx = 0; StepIdx < 160; ++StepIdx)
			{
				const float CandTime = static_cast<float>(StepIdx) * 0.04f;
				ProbeIn.TimeSec = CandTime;
				const SpaceMetaHuman::FRigLogicCurveFrame CandFrame = SpaceMetaHuman::EvaluateExpressiveRigLogicCurves(ProbeIn);
				for (const TPair<FName, float>& Entry : CandFrame.Curves)
				{
					if (Entry.Key == CurveBlinkL && Entry.Value > BestBlinkVal)
					{
						BestBlinkVal = Entry.Value;
						BestBlinkTime = CandTime;
					}
				}
				if (BestBlinkVal >= 0.85f)
				{
					break;
				}
			}
			return FMath::Max(0.0f, BestBlinkTime - 0.33f);
		}

		/**
		 * Evaluates the 4-beat RigLogic Expressive Facial State Machine choreography across a 2.0 s clip:
		 *   Beat 1 [0.00..0.34): RelaxedSmile + natural blink + live speech jaw + eye dart
		 *   Beat 2 [0.34..0.60): FocusedCombat brow furrow + inner eye squint + gaze shift
		 *   Beat 3 [0.60..0.82): PainFlinch acute grimace (eye squeeze, nose wrinkle, lip raise)
		 *   Beat 4 [0.82..1.00]: Neutral calm attentive recovery
		 */
		static void EvaluateFacialShowcaseFrame(
			const int32 InFrameIdx,
			const int32 TotalFrames,
			const float StepSec,
			const uint32 PersonalitySeed,
			const float TimeOffsetSec,
			const FSpaceNpcAnimBridgeState& BaseBridge,
			FSpaceFacialStateInput& OutInput,
			FSpaceNpcAnimBridgeState& OutFaceBridge)
		{
			const double NormFrac = (TotalFrames > 1)
				? (static_cast<double>(InFrameIdx) / static_cast<double>(TotalFrames - 1))
				: 0.0;
			const float ClipTimeSec = static_cast<float>(InFrameIdx) * StepSec;

			OutInput = FSpaceFacialStateInput();
			OutInput.TimeSec = ClipTimeSec + TimeOffsetSec;
			OutInput.PersonalitySeed = PersonalitySeed;
			OutInput.MoodWeight = 1.0f;

			OutFaceBridge = BaseBridge;
			OutFaceBridge.ActiveSlotKind = NAME_None;
			OutFaceBridge.ActiveCombatMontageSlot = NAME_None;
			OutFaceBridge.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::RelaxedWalk);
			OutFaceBridge.WeaponForegripIKAlpha = 0.0f;
			OutFaceBridge.RecoilPulseId = 0u;
			OutFaceBridge.MeleeActionId = 0u;

			if (NormFrac < 0.34)
			{
				const float BeatU = static_cast<float>(NormFrac / 0.34);
				const float JawWave = 0.35f + 0.50f * (0.5f + 0.5f * FMath::Sin(ClipTimeSec * 11.5f));
				OutInput.Mood = ESpaceFacialMood::RelaxedSmile;
				OutInput.bIsSpeaking = true;
				OutInput.SpeechEnergy = 1.25f;
				OutInput.DirectorSmile = 0.72f;
				OutInput.DirectorJawTalk = JawWave;
				OutInput.LookYawRad = FMath::Lerp(0.24f, -0.06f, BeatU);
				OutInput.LookPitchRad = 0.04f;

				OutFaceBridge.ActiveSlotKind = FName(TEXT("sit_cafe_chair"));
				OutFaceBridge.Mood = ESpaceConversationMood::Cheerful;
				OutFaceBridge.bIsSpeaking = true;
				OutFaceBridge.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
					ESpaceConversationMood::Cheerful, true, ESpaceConversationGesture::ExplainHands, 0.85f, false, 1.0f);
				OutFaceBridge.FacialWeights.Smile = 0.72f;
				OutFaceBridge.FacialWeights.JawTalk = JawWave;
			}
			else if (NormFrac < 0.60)
			{
				const float BeatU = static_cast<float>((NormFrac - 0.34) / 0.26);
				OutInput.Mood = ESpaceFacialMood::FocusedCombat;
				OutInput.bIsSpeaking = false;
				OutInput.DirectorBrowFurrow = 0.90f;
				OutInput.LookYawRad = FMath::Lerp(-0.28f, 0.12f, BeatU);
				OutInput.LookPitchRad = -0.05f;

				OutFaceBridge.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::ArmedAimRifle);
				OutFaceBridge.Mood = ESpaceConversationMood::Defensive;
				OutFaceBridge.bIsSpeaking = false;
				OutFaceBridge.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
					ESpaceConversationMood::Defensive, false, ESpaceConversationGesture::IdleListen, 0.9f, false, 1.0f);
				OutFaceBridge.FacialWeights.BrowFurrow = 0.90f;
			}
			else if (NormFrac < 0.82)
			{
				const float BeatU = static_cast<float>((NormFrac - 0.60) / 0.22);
				const float FlinchEnv = FMath::Sin(FMath::Clamp(BeatU, 0.0f, 1.0f) * UE_PI);
				OutInput.Mood = ESpaceFacialMood::PainFlinch;
				OutInput.bIsSpeaking = false;
				OutInput.HitReactAlpha = FMath::Clamp(0.45f + 0.55f * FlinchEnv, 0.0f, 1.0f);
				OutInput.DirectorBrowFurrow = 0.92f;
				OutInput.LookYawRad = -0.10f * FlinchEnv;
				OutInput.LookPitchRad = -0.08f * FlinchEnv;

				OutFaceBridge.ActiveCombatMontageSlot = FName(TEXT("UpperBody.HitReact"));
				OutFaceBridge.Mood = ESpaceConversationMood::Angry;
				OutFaceBridge.bIsSpeaking = false;
				OutFaceBridge.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
					ESpaceConversationMood::Angry, false, ESpaceConversationGesture::IdleListen, 0.95f, false, 1.0f);
				OutFaceBridge.FacialWeights.BrowFurrow = 0.92f;
			}
			else
			{
				const float BeatU = static_cast<float>((NormFrac - 0.82) / 0.18);
				OutInput.Mood = ESpaceFacialMood::Neutral;
				OutInput.bIsSpeaking = false;
				OutInput.LookYawRad = FMath::Lerp(0.10f, 0.0f, BeatU);
				OutInput.LookPitchRad = 0.02f;

				OutFaceBridge.Mood = ESpaceConversationMood::Neutral;
				OutFaceBridge.bIsSpeaking = false;
				OutFaceBridge.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
					ESpaceConversationMood::Neutral, false, ESpaceConversationGesture::IdleListen, 0.8f, false, 1.0f);
			}
		}

		static FSpaceTraversalProbeResult BuildBarricadeVaultProbe(
			UWorld* InWorld,
			const AActor* IgnoreActor,
			const FVector& CurrentFeetCm,
			const FVector& BarricadeCenterCm,
			const FVector& WalkFwd,
			const FVector& UpAxis,
			const float ApproachSpeedCmS)
		{
			if (InWorld)
			{
				FSpaceTraversalProbeParams LiveParams;
				LiveParams.ActorFeetLocationCm = CurrentFeetCm;
				LiveParams.ForwardDir = WalkFwd;
				LiveParams.UpVector = UpAxis;
				LiveParams.ApproachSpeedCmS = ApproachSpeedCmS;
				LiveParams.MaxProbeDistanceCm = SpaceTraversalConstants::DefaultMaxProbeDistanceCm;
				const FSpaceTraversalProbeResult LiveResult = FSpaceTraversalProber::ProbeWorld(InWorld, LiveParams, IgnoreActor);
				if (LiveResult.bValid && LiveResult.Action == ESpaceTraversalAction::VaultCover)
				{
					return LiveResult;
				}
			}

			// Deterministic ergonomic fallback matching the exact staged 1.05 m Tier-3 deployable barricade.
			const double HalfDepthCm = GymBarricadeDepthCm * 0.5;
			FSpaceTraversalProbeResult FallbackProbe;
			FallbackProbe.UpVector = UpAxis;
			FallbackProbe.WallNormal = -WalkFwd;
			FallbackProbe.ObstacleHeightCm = static_cast<float>(GymBarricadeHeightCm);
			FallbackProbe.ObstacleDepthCm = static_cast<float>(GymBarricadeDepthCm);
			FallbackProbe.ApproachDistanceCm = static_cast<float>(FMath::Max(
				10.0,
				FVector::DotProduct((BarricadeCenterCm - WalkFwd * HalfDepthCm) - CurrentFeetCm, WalkFwd)));
			FallbackProbe.DropHeightCm = 0.0f;
			FallbackProbe.FrontLedgePoint = BarricadeCenterCm - WalkFwd * HalfDepthCm + UpAxis * GymBarricadeHeightCm;
			FallbackProbe.BackLedgePoint = BarricadeCenterCm + WalkFwd * HalfDepthCm + UpAxis * GymBarricadeHeightCm;
			FallbackProbe.LandingPoint = BarricadeCenterCm + WalkFwd * (HalfDepthCm + static_cast<double>(SpaceTraversalConstants::LandingForwardOffsetCm));
			FallbackProbe.bHasFrontWall = true;
			FallbackProbe.bHasTopSurface = true;
			FallbackProbe.bHasBackEdge = true;
			FallbackProbe.bHasHeadroom = true;
			FallbackProbe.bClearLandingSpace = true;
			FSpaceTraversalProber::ClassifyObstacle(FallbackProbe, ApproachSpeedCmS);
			return FallbackProbe;
		}

		static void SyncGymNpcLeftHandIK(ASpaceNpc* NpcActor)
		{
			if (!NpcActor)
			{
				return;
			}
			USkeletalMeshComponent* BodyComp = NpcActor->BodyMesh();
			USpaceAnimInstance* AnimInst = BodyComp ? Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()) : nullptr;
			if (!AnimInst)
			{
				return;
			}
			if (AnimInst->bPlayingEquip || (AnimInst->bPlayingReload && AnimInst->ReloadNormalizedTime <= 0.80f))
			{
				AnimInst->SetExplicitLeftHandIKTarget(FVector::ZeroVector, FRotator::ZeroRotator, 0.0f);
				return;
			}
			const FSpaceCombatOverlayEval Eval = USpaceAnimInstance::ComputeCombatOverlayWeights(AnimInst->Bridge);
			const bool bReloadBlendBack = AnimInst->bPlayingReload && (AnimInst->ReloadNormalizedTime > 0.80f);
			const bool bWantTwoHand = Eval.bUseTwoHandGrip
				|| Eval.bIsCrateCarry
				|| bReloadBlendBack
				|| (AnimInst->Bridge.WeaponForegripIKAlpha > 0.05f);
			if (!bWantTwoHand)
			{
				AnimInst->SetExplicitLeftHandIKTarget(FVector::ZeroVector, FRotator::ZeroRotator, 0.0f);
				return;
			}
			FVector LeftTargetWorld = FVector::ZeroVector;
			FRotator LeftRotWorld = FRotator::ZeroRotator;
			if (NpcActor->GetHeldPropLeftHandTargetWorld(LeftTargetWorld, LeftRotWorld))
			{
				const float TargetAlpha = bReloadBlendBack
					? 1.0f
					: FMath::Max(
						AnimInst->Bridge.WeaponForegripIKAlpha,
						Eval.bIsCrateCarry ? 1.0f : Eval.LeftHandIKWeight);
				AnimInst->SetExplicitLeftHandIKTarget(LeftTargetWorld, LeftRotWorld, TargetAlpha);
			}
		}

		static double MeasureLeftHandGripErrorCm(ASpaceNpc* NpcActor, const FAnimGymClipSpec& ClipSpec)
		{
			if (!NpcActor || ClipSpec.bReloadSequence || ClipSpec.HeldPropId.IsNone())
			{
				return 0.0;
			}
			USkeletalMeshComponent* BodyComp = NpcActor->BodyMesh();
			if (!BodyComp)
			{
				return 0.0;
			}
			if (const USpaceAnimInstance* GripAnimInst = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()))
			{
				if (GripAnimInst->bPlayingReload && GripAnimInst->ReloadNormalizedTime <= 0.80f)
				{
					return 0.0;
				}
			}
			FVector TargetWorldCm = FVector::ZeroVector;
			FRotator TargetRotWorld = FRotator::ZeroRotator;
			if (!NpcActor->GetHeldPropLeftHandTargetWorld(TargetWorldCm, TargetRotWorld))
			{
				return 0.0;
			}

			static const FName SocketGripL(TEXT("HandGrip_L"));
			static const FName BoneHandL(TEXT("hand_l"));
			FVector ActualPalmWorldCm = FVector::ZeroVector;
			if (BodyComp->DoesSocketExist(SocketGripL))
			{
				ActualPalmWorldCm = BodyComp->GetSocketLocation(SocketGripL);
			}
			else if (BodyComp->DoesSocketExist(BoneHandL))
			{
				const FTransform HandLWorld = BodyComp->GetSocketTransform(BoneHandL, RTS_World);
				ActualPalmWorldCm = (SpaceMetaHuman::CanonicalHandGripInHandL() * HandLWorld).GetLocation();
			}
			else
			{
				return 0.0;
			}
			return FVector::Dist(ActualPalmWorldCm, TargetWorldCm);
		}

		static double MeasurePelvisHeightCm(const ASpaceNpc* NpcActor, const FVector& FloorCm, const FVector& UpAxis)
		{
			if (!NpcActor)
			{
				return 0.0;
			}
			const USkeletalMeshComponent* BodyComp = NpcActor->BodyMesh();
			if (!BodyComp)
			{
				return 0.0;
			}
			static const FName BonePelvis(TEXT("pelvis"));
			if (!BodyComp->DoesSocketExist(BonePelvis))
			{
				return 0.0;
			}
			const FVector PelvisWorldCm = BodyComp->GetSocketLocation(BonePelvis);
			return FVector::DotProduct(PelvisWorldCm - FloorCm, UpAxis);
		}

		static FVector ProjectLivePelvisFloorCm(
			const ASpaceNpc* NpcActor,
			const FVector& BaseFloorCm,
			const FVector& UpAxis)
		{
			if (!NpcActor)
			{
				return BaseFloorCm;
			}
			const USkeletalMeshComponent* BodyComp = NpcActor->BodyMesh();
			if (!BodyComp)
			{
				return BaseFloorCm;
			}
			static const FName BonePelvis(TEXT("pelvis"));
			static const FName BoneRoot(TEXT("root"));
			FVector AnchorWorldCm = BaseFloorCm;
			if (BodyComp->DoesSocketExist(BonePelvis))
			{
				AnchorWorldCm = BodyComp->GetSocketLocation(BonePelvis);
			}
			else if (BodyComp->DoesSocketExist(BoneRoot))
			{
				AnchorWorldCm = BodyComp->GetSocketLocation(BoneRoot);
			}
			else
			{
				return BaseFloorCm;
			}
			// Project live root/pelvis horizontal offset onto the apron tangent plane (orthogonal to UpAxis)
			// so the studio camera smoothly follows walking root-motion clips without vertical bobbing.
			const FVector DeltaFromBase = AnchorWorldCm - BaseFloorCm;
			const FVector HorizontalDelta = DeltaFromBase - UpAxis * FVector::DotProduct(DeltaFromBase, UpAxis);
			return BaseFloorCm + HorizontalDelta;
		}

		static FVector ResolveSmoothedFollowFloorCm(
			const ASpaceNpc* NpcActor,
			const bool bSnapImmediately)
		{
			const FVector LiveFloorCm = ProjectLivePelvisFloorCm(NpcActor, GAnimGym.ActiveFloorOriginCm, GAnimGym.ApronUp);
			if (bSnapImmediately || !GAnimGym.bHasSmoothedFollowFloor)
			{
				GAnimGym.SmoothedFollowFloorCm = LiveFloorCm;
				GAnimGym.bHasSmoothedFollowFloor = true;
			}
			else
			{
				GAnimGym.SmoothedFollowFloorCm = FMath::Lerp(GAnimGym.SmoothedFollowFloorCm, LiveFloorCm, 0.55);
			}
			return GAnimGym.SmoothedFollowFloorCm;
		}

		static FVector ComputeVaultVisualFloorCm(
			const FVector& WarpedFeetCm,
			const FVector& BaseFloorCm,
			const FVector& UpAxis)
		{
			// GASP vault clips (MH_M_Neutral_Traversal_Vault_1_0_*) already author pelvis lift (~106 cm above root)
			// and leg tuck over the obstacle; scale actor vertical warp lift so it doesn't double-count on top
			// of the clip's baked height, keeping hand plant flush on the 1.05 m barricade (pelvis apex ~150-158 cm).
			const FVector Delta = WarpedFeetCm - BaseFloorCm;
			const double RawLiftCm = FVector::DotProduct(Delta, UpAxis);
			const FVector HorzDelta = Delta - UpAxis * RawLiftCm;
			const double ScaledLiftCm = (RawLiftCm > 0.0) ? (RawLiftCm * 0.42) : RawLiftCm;
			return BaseFloorCm + HorzDelta + UpAxis * ScaledLiftCm;
		}

		static void PositionGymCameraForFrame(
			FSpaceKitShowcaseContext& Ctx,
			const FAnimGymClipSpec& ClipSpec,
			const FVector& SubjectFloorCm,
			const int32 InFrameIdx)
		{
			ACameraActor* CamActor = GAnimGym.GymCamera.Get();
			if (!CamActor)
			{
				return;
			}

			const double FrameFrac = (GAnimGym.ActiveFramesPerClip > 1)
				? (static_cast<double>(InFrameIdx) / static_cast<double>(GAnimGym.ActiveFramesPerClip - 1))
				: 0.0;
			const double OrbitOffsetDeg = ClipSpec.bTurntableOrbit
				? ((FrameFrac * 2.0 - 1.0) * ClipSpec.OrbitHalfSpanDeg)
				: 0.0;
			const double AzRad = FMath::DegreesToRadians(ClipSpec.CameraAzimuthDeg + OrbitOffsetDeg);

			const FVector CamOffsetDir = (
				GAnimGym.ApronForward * FMath::Cos(AzRad)
				+ GAnimGym.ApronRight * FMath::Sin(AzRad)).GetSafeNormal();

			FVector AnchorFloorCm = SubjectFloorCm;
			if (ClipSpec.bTraversalVault)
			{
				// Keep the 1.05 m Tier-3 barricade centered in frame with gentle 35% horizontal follow.
				const double FwdDeltaCm = FVector::DotProduct(SubjectFloorCm - GAnimGym.ActiveFloorOriginCm, GAnimGym.ApronForward);
				AnchorFloorCm = GAnimGym.ActiveFloorOriginCm + GAnimGym.ApronForward * (FwdDeltaCm * 0.35);
			}
			else if (ClipSpec.bDivisionCover)
			{
				// Frame both the crouched operator and the 1.05 m Tier-3 barricade ahead of them cleanly.
				AnchorFloorCm = GAnimGym.ActiveFloorOriginCm + GAnimGym.ApronForward * 24.0;
			}

			FVector TargetPosCm = AnchorFloorCm + GAnimGym.ApronUp * ClipSpec.LookAtHeightCm;
			FVector CamPosCm = AnchorFloorCm
				+ CamOffsetDir * ClipSpec.CameraDistCm
				+ GAnimGym.ApronUp * ClipSpec.CameraHeightCm;

			if (ClipSpec.bFacialMoodShowcase)
			{
				// Lock tight portrait framing (~85 cm, slight 3/4 angle) directly onto the live MetaHuman head bone.
				if (const ASpaceNpc* PortraitNpc = GAnimGym.SubjectNpc.Get())
				{
					if (const USkeletalMeshComponent* PortraitBody = PortraitNpc->BodyMesh())
					{
						static const FName BoneHead(TEXT("head"));
						if (PortraitBody->DoesSocketExist(BoneHead))
						{
							const FVector HeadWorldCm = PortraitBody->GetSocketLocation(BoneHead);
							TargetPosCm = HeadWorldCm + GAnimGym.ApronUp * 3.5;
							CamPosCm = TargetPosCm
								+ CamOffsetDir * ClipSpec.CameraDistCm
								+ GAnimGym.ApronUp * 2.0;
						}
					}
				}
			}

			const FVector LookDir = (TargetPosCm - CamPosCm).GetSafeNormal(UE_SMALL_NUMBER, -GAnimGym.ApronRight);
			const FRotator CamRot = FRotationMatrix::MakeFromXZ(LookDir, GAnimGym.ApronUp).Rotator();

			CamActor->SetActorLocationAndRotation(CamPosCm, CamRot);
			if (UCameraComponent* CamComp = CamActor->GetCameraComponent())
			{
				CamComp->SetFieldOfView(ClipSpec.FovDeg);
				CamComp->bConstrainAspectRatio = false;
			}

			if (APlayerController* PC = Ctx.World ? Ctx.World->GetFirstPlayerController() : nullptr)
			{
				if (PC->GetViewTarget() != CamActor)
				{
					PC->SetViewTarget(CamActor);
				}
				if (PC->GetHUD())
				{
					PC->GetHUD()->bShowHUD = false;
				}
			}

			Ctx.bShowcaseCameraActive = true;
			Ctx.ViewPlanetM = PlanetUnreal::ToPlanetPosition(CamPosCm);
			if (Ctx.Planet)
			{
				Ctx.Planet->UpdateFor(Ctx.ViewPlanetM);
			}
			UpdateGymSun(Ctx, TargetPosCm, LookDir, GAnimGym.ApronUp, ClipSpec.SunElevDeg);
		}

		static void BuildKimodoClipManifest(TArray<FAnimGymClipSpec>& OutAllClips)
		{
			OutAllClips.Reset();

			auto MakeKimodoClip = [](
				const TCHAR* Name,
				const TCHAR* Label,
				const EAnimGymClipKind Kind,
				const TCHAR* Role,
				const uint32 Seed,
				const ESpaceLocomotionOverlay FallbackOverlay,
				const ESpaceStance FallbackStance,
				const TCHAR* PropId,
				const bool bLoopable,
				const EAnimGymKimodoPropKind PropStageKind,
				const TCHAR* PrimarySeqPath,
				const TCHAR* FallbackSeqPath,
				const double CamAzDeg,
				const double CamDistCm,
				const double CamHeightCm,
				const double LookHeightCm,
				const float Fov) -> FAnimGymClipSpec
			{
				FAnimGymClipSpec Spec;
				Spec.ClipName = Name;
				Spec.Label = Label;
				Spec.Kind = Kind;
				Spec.Role = Role;
				Spec.RoleSeed = Seed;
				Spec.Overlay = FallbackOverlay;
				Spec.Stance = FallbackStance;
				Spec.HeldPropId = (PropId && *PropId) ? FName(PropId) : NAME_None;
				Spec.WalkSpeedCmPerSec = (Kind == EAnimGymClipKind::KimodoRiflePatrolLowReady) ? 150.0 : 0.0;
				Spec.WeaponForegripIKAlpha = (Spec.HeldPropId == FName(TEXT("weapon_rifle"))) ? 1.0f : 0.0f;
				Spec.bKimodoDirectSequence = true;
				Spec.bLoopableSequence = bLoopable;
				Spec.bFollowLivePelvisXY = (Kind == EAnimGymClipKind::KimodoRiflePatrolLowReady
					|| Kind == EAnimGymClipKind::KimodoDivisionCoverPeek);
				Spec.KimodoPropKind = PropStageKind;
				Spec.PrimarySequencePath = PrimarySeqPath;
				Spec.FallbackSequencePath = FallbackSeqPath;
				Spec.CameraAzimuthDeg = CamAzDeg;
				Spec.CameraDistCm = CamDistCm;
				Spec.CameraHeightCm = CamHeightCm;
				Spec.LookAtHeightCm = LookHeightCm;
				Spec.FovDeg = Fov;
				Spec.SunElevDeg = 35.0;
				return Spec;
			};

			OutAllClips.Add(MakeKimodoClip(
				TEXT("kimodo_rifle_patrol_lowready"),
				TEXT("NVIDIA Kimodo — Rifle Patrol Low-Ready Walk (SOMA-77 -> MetaHuman)"),
				EAnimGymClipKind::KimodoRiflePatrolLowReady,
				TEXT("guard"), 101u,
				ESpaceLocomotionOverlay::ArmedPatrolRifleLow, ESpaceStance::Rifle,
				TEXT("weapon_rifle"), true, EAnimGymKimodoPropKind::None,
				TEXT("/Game/Animation/MetaHuman/Retargeted/KimodoPoC/MH_kimodo_rifle_patrol_lowready.MH_kimodo_rifle_patrol_lowready"),
				TEXT("/Game/Animation/Kimodo/MH_kimodo_rifle_patrol_lowready.MH_kimodo_rifle_patrol_lowready"),
				54.0, 320.0, 112.0, 96.0, 46.0f));

			OutAllClips.Add(MakeKimodoClip(
				TEXT("kimodo_division_cover_peek"),
				TEXT("NVIDIA Kimodo — Division 1.05 m Low-Cover Peek & Duck (SOMA-77 -> MetaHuman)"),
				EAnimGymClipKind::KimodoDivisionCoverPeek,
				TEXT("guard"), 102u,
				ESpaceLocomotionOverlay::CombatCoverLow, ESpaceStance::Rifle,
				TEXT("weapon_rifle"), false, EAnimGymKimodoPropKind::LowCoverBarricade,
				TEXT("/Game/Animation/MetaHuman/Retargeted/KimodoPoC/MH_kimodo_division_cover_peek.MH_kimodo_division_cover_peek"),
				TEXT("/Game/Animation/Kimodo/MH_kimodo_division_cover_peek.MH_kimodo_division_cover_peek"),
				62.0, 285.0, 118.0, 102.0, 44.0f));

			OutAllClips.Add(MakeKimodoClip(
				TEXT("kimodo_diner_seated_drink"),
				TEXT("NVIDIA Kimodo — Diner Booth 0.48 m / 0.76 m Seated Mug Drink (SOMA-77 -> MetaHuman)"),
				EAnimGymClipKind::KimodoDinerSeatedDrink,
				TEXT("meridian_citizen_a"), 103u,
				ESpaceLocomotionOverlay::RelaxedWalk, ESpaceStance::Unarmed,
				TEXT("prop_tin_mug"), false, EAnimGymKimodoPropKind::DinerBoothAndTable,
				TEXT("/Game/Animation/MetaHuman/Retargeted/KimodoPoC/MH_kimodo_diner_seated_drink.MH_kimodo_diner_seated_drink"),
				TEXT("/Game/Animation/Kimodo/MH_kimodo_diner_seated_drink.MH_kimodo_diner_seated_drink"),
				56.0, 250.0, 118.0, 94.0, 42.0f));

			OutAllClips.Add(MakeKimodoClip(
				TEXT("kimodo_workbench_wrench_repair"),
				TEXT("NVIDIA Kimodo — Industrial 0.95 m Workbench Wrench Repair (SOMA-77 -> MetaHuman)"),
				EAnimGymClipKind::KimodoWorkbenchWrenchRepair,
				TEXT("dock_master"), 104u,
				ESpaceLocomotionOverlay::RelaxedWalk, ESpaceStance::Unarmed,
				TEXT("prop_wrench_tool"), true, EAnimGymKimodoPropKind::Workbench,
				TEXT("/Game/Animation/MetaHuman/Retargeted/KimodoPoC/MH_kimodo_workbench_wrench_repair.MH_kimodo_workbench_wrench_repair"),
				TEXT("/Game/Animation/Kimodo/MH_kimodo_workbench_wrench_repair.MH_kimodo_workbench_wrench_repair"),
				58.0, 265.0, 120.0, 102.0, 44.0f));

			OutAllClips.Add(MakeKimodoClip(
				TEXT("kimodo_bunk_lie_sleep"),
				TEXT("NVIDIA Kimodo — Crew Bunk 0.52 m Climb-In & Lie Down to Sleep (SOMA-77 -> MetaHuman)"),
				EAnimGymClipKind::KimodoBunkLieSleep,
				TEXT("pilot"), 105u,
				ESpaceLocomotionOverlay::RelaxedWalk, ESpaceStance::Unarmed,
				nullptr, false, EAnimGymKimodoPropKind::CrewBunk,
				TEXT("/Game/Animation/MetaHuman/Retargeted/KimodoPoC/MH_kimodo_bunk_lie_sleep.MH_kimodo_bunk_lie_sleep"),
				TEXT("/Game/Animation/Kimodo/MH_kimodo_bunk_lie_sleep.MH_kimodo_bunk_lie_sleep"),
				52.0, 300.0, 138.0, 72.0, 46.0f));
		}

		static void BuildDefaultClipManifest(TArray<FAnimGymClipSpec>& OutClips)
		{
			OutClips.Reset();
			GAnimGym.bKimodoModeActive = IsKimodoModeRequested();

			auto MakeClip = [](
				const TCHAR* Name,
				const TCHAR* Label,
				const EAnimGymClipKind Kind,
				const TCHAR* Role,
				const uint32 Seed,
				const ESpaceLocomotionOverlay Overlay,
				const ESpaceStance Stance,
				const bool bPistol,
				const TCHAR* PropId,
				const double WalkCmPerSec,
				const float ForegripAlpha,
				const bool bCatwalk,
				const bool bReload,
				const bool bOrbit,
				const double CamAzDeg,
				const double OrbitHalfDeg,
				const double CamDistCm,
				const double CamHeightCm,
				const double LookHeightCm,
				const float Fov) -> FAnimGymClipSpec
			{
				FAnimGymClipSpec Spec;
				Spec.ClipName = Name;
				Spec.Label = Label;
				Spec.Kind = Kind;
				Spec.Role = Role;
				Spec.RoleSeed = Seed;
				Spec.Overlay = Overlay;
				Spec.Stance = Stance;
				Spec.bWeaponPistol = bPistol;
				Spec.HeldPropId = (PropId && *PropId) ? FName(PropId) : NAME_None;
				Spec.WalkSpeedCmPerSec = WalkCmPerSec;
				Spec.WeaponForegripIKAlpha = ForegripAlpha;
				Spec.bOnOpenGrateCatwalk = bCatwalk;
				Spec.bReloadSequence = bReload;
				Spec.bTurntableOrbit = bOrbit;
				Spec.CameraAzimuthDeg = CamAzDeg;
				Spec.OrbitHalfSpanDeg = OrbitHalfDeg;
				Spec.CameraDistCm = CamDistCm;
				Spec.CameraHeightCm = CamHeightCm;
				Spec.LookAtHeightCm = LookHeightCm;
				Spec.FovDeg = Fov;
				Spec.SunElevDeg = 35.0;
				return Spec;
			};

			TArray<FAnimGymClipSpec> AllClips;
			AllClips.Add(MakeClip(
				TEXT("walk_unarmed_profile"),
				TEXT("Unarmed MetaHuman Walk Profile (Flat Apron Pad + Height Ruler)"),
				EAnimGymClipKind::WalkUnarmedProfile,
				TEXT("meridian_citizen_a"), 11u,
				ESpaceLocomotionOverlay::RelaxedWalk, ESpaceStance::Unarmed, false, nullptr,
				135.0, 0.0f, false, false, false,
				72.0, 0.0, 325.0, 104.0, 92.0, 46.0f));

			AllClips.Add(MakeClip(
				TEXT("walk_catwalk_profile"),
				TEXT("Unarmed MetaHuman Walk Across Open-Grate Steel Catwalk (Sphere-Sweep Foot-IK Proof)"),
				EAnimGymClipKind::WalkCatwalkProfile,
				TEXT("meridian_citizen_a"), 11u,
				ESpaceLocomotionOverlay::RelaxedWalk, ESpaceStance::Unarmed, false, nullptr,
				135.0, 0.0f, true, false, false,
				72.0, 0.0, 415.0, 122.0, 84.0, 46.0f));

			AllClips.Add(MakeClip(
				TEXT("rifle_ads_closeup"),
				TEXT("SM_rifle v3 Lyra ADS Tight 3/4 Upper-Body & Hands Close-Up"),
				EAnimGymClipKind::RifleAdsCloseup,
				TEXT("guard"), 21u,
				ESpaceLocomotionOverlay::ArmedAimRifle, ESpaceStance::Rifle, false, TEXT("weapon_rifle"),
				0.0, 1.0f, false, false, true,
				42.0, 22.0, 128.0, 148.0, 140.0, 36.0f));

			AllClips.Add(MakeClip(
				TEXT("rifle_walk_lowered"),
				TEXT("SM_rifle v3 Lowered Patrol Walk / Jog Locomotion (Full-Body 3/4 Tracking)"),
				EAnimGymClipKind::RifleWalkLowered,
				TEXT("guard"), 21u,
				ESpaceLocomotionOverlay::ArmedPatrolRifleLow, ESpaceStance::Rifle, false, TEXT("weapon_rifle"),
				175.0, 1.0f, false, false, false,
				52.0, 0.0, 320.0, 112.0, 98.0, 46.0f));

			AllClips.Add(MakeClip(
				TEXT("rifle_reload_seq"),
				TEXT("Lyra Rifle Reload Sequence (Mag-Out -> Mag-In -> Bolt Rack)"),
				EAnimGymClipKind::RifleReloadSeq,
				TEXT("guard"), 21u,
				ESpaceLocomotionOverlay::ArmedPatrolRifleLow, ESpaceStance::Rifle, false, TEXT("weapon_rifle"),
				0.0, 0.0f, false, true, false,
				38.0, 0.0, 148.0, 144.0, 132.0, 38.0f));

			AllClips.Add(MakeClip(
				TEXT("pistol_ads_closeup"),
				TEXT("SM_pistol v3 Lyra ADS Tight 3/4 Two-Handed Weaver Grip Close-Up"),
				EAnimGymClipKind::PistolAdsCloseup,
				TEXT("officer"), 31u,
				ESpaceLocomotionOverlay::ArmedAimRifle, ESpaceStance::Pistol, true, TEXT("weapon_pistol"),
				0.0, 1.0f, false, false, true,
				40.0, 22.0, 140.0, 148.0, 140.0, 36.0f));

			AllClips.Add(MakeClip(
				TEXT("crate_carry_walk"),
				TEXT("Two-Handed Cargo Crate Carry Walk (Full-Body 3/4 Dual-Handle Grip)"),
				EAnimGymClipKind::CrateCarryWalk,
				TEXT("dock_master"), 41u,
				ESpaceLocomotionOverlay::CarryCargoCrateTwoHand, ESpaceStance::Unarmed, false, TEXT("prop_cargo_crate_small"),
				118.0, 1.0f, false, false, false,
				52.0, 0.0, 320.0, 110.0, 96.0, 46.0f));

			// Clip 8: GASP Barricade Vault (1.05 m Tier-3 mkh_deployable_cover_barricade + FSpaceTraversalController)
			FAnimGymClipSpec VaultSpec = MakeClip(
				TEXT("gasp_barricade_vault"),
				TEXT("GASP Barricade Vault over 1.05 m Tier-3 Barricade (Motion-Warped MH_M_Neutral_Traversal_Vault_1_0)"),
				EAnimGymClipKind::GaspBarricadeVault,
				TEXT("pilot"), 51u,
				ESpaceLocomotionOverlay::RelaxedWalk, ESpaceStance::Unarmed, false, nullptr,
				220.0, 0.0f, false, false, false,
				76.0, 0.0, 395.0, 128.0, 108.0, 46.0f);
			VaultSpec.bStageBarricade = true;
			VaultSpec.bTraversalVault = true;
			AllClips.Add(VaultSpec);

			// Clip 9: Division Tactical Cover Peek & Reload behind 1.05 m Tier-3 Barricade
			FAnimGymClipSpec CoverSpec = MakeClip(
				TEXT("division_cover_peek_reload"),
				TEXT("Division Cover Peek & Reload (CoverIdle -> CoverPeekOverTop -> CoverReloading)"),
				EAnimGymClipKind::DivisionCoverPeekReload,
				TEXT("guard"), 61u,
				ESpaceLocomotionOverlay::CombatCoverLow, ESpaceStance::Rifle, false, TEXT("weapon_rifle"),
				0.0, 1.0f, false, false, false,
				64.0, 0.0, 275.0, 118.0, 104.0, 42.0f);
			CoverSpec.bStageBarricade = true;
			CoverSpec.bDivisionCover = true;
			AllClips.Add(CoverSpec);

			// Clip 10: RigLogic Expressive Facial State Machine Sunlit Portrait Close-Up (~85 cm)
			FAnimGymClipSpec FacialSpec = MakeClip(
				TEXT("facial_mood_closeup"),
				TEXT("RigLogic Expressive Facial State Machine (RelaxedSmile + Blink/Speech -> FocusedCombat -> PainFlinch -> Neutral)"),
				EAnimGymClipKind::FacialMoodCloseup,
				TEXT("meridian_citizen_a"), 71u,
				ESpaceLocomotionOverlay::RelaxedWalk, ESpaceStance::Unarmed, false, nullptr,
				0.0, 0.0f, false, false, false,
				20.0, 0.0, 85.0, 162.0, 160.0, 32.0f);
			FacialSpec.bFacialMoodShowcase = true;
			FacialSpec.SunElevDeg = 28.0;
			AllClips.Add(FacialSpec);

			if (GAnimGym.bKimodoModeActive)
			{
				BuildKimodoClipManifest(AllClips);
			}

			// Optional smooth clip length/rate overrides: -AnimGymFrames=36 -AnimGymFps=18
			int32 ParsedFrames = FramesPerClip;
			if (FParse::Value(FCommandLine::Get(), TEXT("-AnimGymFrames="), ParsedFrames))
			{
				GAnimGym.ActiveFramesPerClip = FMath::Clamp(ParsedFrames, 4, 96);
			}
			else
			{
				GAnimGym.ActiveFramesPerClip = FramesPerClip;
			}
			float ParsedFps = 18.0f;
			if (FParse::Value(FCommandLine::Get(), TEXT("-AnimGymFps="), ParsedFps) && ParsedFps >= 4.0f && ParsedFps <= 60.0f)
			{
				GAnimGym.ActiveFrameStepSec = 1.0f / ParsedFps;
			}
			else
			{
				GAnimGym.ActiveFrameStepSec = FrameStepSec;
			}

			// Optional fast subset filter: -AnimGymClips=walk_catwalk_profile,rifle_ads_closeup
			FString FilterCsv;
			if (FParse::Value(FCommandLine::Get(), TEXT("-AnimGymClips="), FilterCsv, false) && !FilterCsv.IsEmpty())
			{
				TArray<FString> AllowedNames;
				FilterCsv.ParseIntoArray(AllowedNames, TEXT(","), true);
				for (FString& Item : AllowedNames)
				{
					Item.TrimStartAndEndInline();
				}
				for (const FAnimGymClipSpec& Cand : AllClips)
				{
					for (const FString& Allowed : AllowedNames)
					{
						if (Cand.ClipName.Equals(Allowed, ESearchCase::IgnoreCase))
						{
							OutClips.Add(Cand);
							break;
						}
					}
				}
			}

			if (OutClips.IsEmpty())
			{
				OutClips = MoveTemp(AllClips);
			}
		}

		static void DestroyCurrentSubject()
		{
			if (ASpaceNpc* OldNpc = GAnimGym.SubjectNpc.Get())
			{
				OldNpc->Destroy();
			}
			GAnimGym.SubjectNpc.Reset();
		}

		static void Cleanup(FSpaceKitShowcaseContext& Ctx)
		{
			if (GAnimGym.bCleanedUp)
			{
				return;
			}
			GAnimGym.bCleanedUp = true;

			DestroyCurrentSubject();
			DestroyActorBucket(GAnimGym.RulerActors);
			DestroyActorBucket(GAnimGym.CatwalkActors);
			DestroyActorBucket(GAnimGym.BarricadeActors);
			DestroyActorBucket(GAnimGym.KimodoPropActors);
			DestroyLightBucket(GAnimGym.FillLights);
			GAnimGym.ActiveKimodoSequence.Reset();
			GAnimGym.bActiveClipKimodoLoaded = false;
			GAnimGym.SmoothedFollowFloorCm = FVector::ZeroVector;
			GAnimGym.bHasSmoothedFollowFloor = false;
			GAnimGym.TraversalController.Reset();
			GAnimGym.CoverController.Reset(&GAnimGym.CoverQuery, GymCoverOccupantId);
			GAnimGym.CoverQuery.Reset();

			if (GAnimGym.bOwnedCamera && GAnimGym.GymCamera.IsValid())
			{
				GAnimGym.GymCamera->Destroy();
			}
			GAnimGym.GymCamera.Reset();
			GAnimGym.bOwnedCamera = false;

			if (ASpaceShip* DefaultShip = GAnimGym.HiddenDefaultShip.Get())
			{
				DefaultShip->SetActorHiddenInGame(GAnimGym.bDefaultShipWasHidden);
				DefaultShip->SetActorEnableCollision(GAnimGym.bDefaultShipHadCollision);
			}
			GAnimGym.HiddenDefaultShip.Reset();

			if (ASpaceCharacter* DefaultWalker = GAnimGym.HiddenWalker.Get())
			{
				DefaultWalker->SetActorHiddenInGame(GAnimGym.bWalkerWasHidden);
				DefaultWalker->SetActorEnableCollision(GAnimGym.bWalkerHadCollision);
			}
			GAnimGym.HiddenWalker.Reset();

			if (GAnimGym.bOwnedSite && GAnimGym.Site.IsValid())
			{
				Ctx.ArdenStreamedActors.Remove(GAnimGym.Site.Get());
				GAnimGym.Site->Destroy();
			}
			GAnimGym.Site.Reset();
			GAnimGym.bOwnedSite = false;

			RestoreLightingAndExposure(Ctx.World, Ctx.SkyLight);
		}

		static void WriteTelemetryJson(const FSpaceKitShowcaseContext& Ctx)
		{
			const int32 PerClip = GAnimGym.ActiveFramesPerClip;
			const float StepSec = GAnimGym.ActiveFrameStepSec;
			int32 TotalExpected = GAnimGym.Clips.Num() * PerClip;
			bool bAllClipsPassed = (GAnimGym.Clips.Num() > 0) && (GAnimGym.TotalFramesCaptured == TotalExpected);

			TSharedRef<FJsonObject> RootObj = MakeShared<FJsonObject>();
			RootObj->SetStringField(TEXT("schema"), TEXT("spacegame_anim_gym_telemetry_v1"));
			RootObj->SetStringField(TEXT("mode"), GAnimGym.bKimodoModeActive ? TEXT("kimodo_poc") : TEXT("core"));
			RootObj->SetStringField(TEXT("site_id"), GAnimGym.SiteAssetId);
			RootObj->SetNumberField(TEXT("fps"), (StepSec > 1.0e-4f) ? (1.0 / static_cast<double>(StepSec)) : 18.0);
			RootObj->SetNumberField(TEXT("frame_step_sec"), static_cast<double>(StepSec));
			RootObj->SetNumberField(TEXT("frames_per_clip"), PerClip);
			RootObj->SetNumberField(TEXT("clips_total"), GAnimGym.Clips.Num());
			RootObj->SetNumberField(TEXT("frames_captured"), GAnimGym.TotalFramesCaptured);
			RootObj->SetNumberField(TEXT("frames_expected"), TotalExpected);
			RootObj->SetNumberField(TEXT("exposure_ev"), static_cast<double>(TargetGymDaylightEV));

			TArray<TSharedPtr<FJsonValue>> RulerMarksArr;
			for (int32 MarkIdx = 0; MarkIdx < UE_ARRAY_COUNT(GymRulerHeightsCm); ++MarkIdx)
			{
				RulerMarksArr.Add(MakeShared<FJsonValueNumber>(GymRulerHeightsCm[MarkIdx] * 0.01));
			}
			RootObj->SetArrayField(TEXT("height_ruler_marks_m"), RulerMarksArr);

			TArray<TSharedPtr<FJsonValue>> ClipsArr;
			ClipsArr.Reserve(GAnimGym.ClipTelemetry.Num());
			for (const FAnimGymClipTelemetry& ClipRec : GAnimGym.ClipTelemetry)
			{
				if (!ClipRec.bPassed)
				{
					bAllClipsPassed = false;
				}
				TSharedRef<FJsonObject> ClipObj = MakeShared<FJsonObject>();
				ClipObj->SetStringField(TEXT("clip_name"), ClipRec.ClipName);
				ClipObj->SetStringField(TEXT("label"), ClipRec.Label);
				ClipObj->SetNumberField(TEXT("frames_captured"), ClipRec.FramesCaptured);
				ClipObj->SetNumberField(TEXT("frames_expected"), ClipRec.FramesExpected);
				ClipObj->SetNumberField(TEXT("pelvis_z_min_cm"), ClipRec.PelvisZMinCm);
				ClipObj->SetNumberField(TEXT("pelvis_z_max_cm"), ClipRec.PelvisZMaxCm);
				ClipObj->SetNumberField(TEXT("pelvis_z_range_cm"), ClipRec.PelvisZMaxCm - ClipRec.PelvisZMinCm);
				ClipObj->SetNumberField(TEXT("left_foot_offset_cm"), ClipRec.LeftFootOffsetCm);
				ClipObj->SetNumberField(TEXT("right_foot_offset_cm"), ClipRec.RightFootOffsetCm);
				ClipObj->SetNumberField(TEXT("max_abs_foot_offset_cm"), ClipRec.MaxAbsFootOffsetCm);
				ClipObj->SetNumberField(TEXT("left_hand_grip_err_cm"), ClipRec.LeftHandGripErrCm);
				ClipObj->SetNumberField(TEXT("mm_hit_count"), ClipRec.MmHitCount);
				ClipObj->SetNumberField(TEXT("mm_search_count"), ClipRec.MmSearchCount);
				if (!ClipRec.TraversalClipPath.IsEmpty())
				{
					ClipObj->SetStringField(TEXT("traversal_clip"), ClipRec.TraversalClipPath);
					ClipObj->SetNumberField(TEXT("traversal_apex_z_cm"), ClipRec.TraversalApexZCm);
					ClipObj->SetBoolField(TEXT("traversal_completed"), ClipRec.bTraversalCompleted);
				}
				if (!ClipRec.CoverStatesVisited.IsEmpty())
				{
					TArray<TSharedPtr<FJsonValue>> CoverStatesArr;
					for (const FString& StateLabel : ClipRec.CoverStatesVisited)
					{
						CoverStatesArr.Add(MakeShared<FJsonValueString>(StateLabel));
					}
					ClipObj->SetArrayField(TEXT("cover_states_visited"), CoverStatesArr);
				}
				if (!ClipRec.FacialMoodsVisited.IsEmpty())
				{
					TArray<TSharedPtr<FJsonValue>> FacialMoodsArr;
					for (const FString& MoodLabel : ClipRec.FacialMoodsVisited)
					{
						FacialMoodsArr.Add(MakeShared<FJsonValueString>(MoodLabel));
					}
					ClipObj->SetArrayField(TEXT("facial_moods_visited"), FacialMoodsArr);
					ClipObj->SetNumberField(TEXT("facial_curve_count"), ClipRec.FacialCurveCount);
					ClipObj->SetNumberField(TEXT("facial_max_blink_alpha"), ClipRec.FacialMaxBlinkAlpha);
					ClipObj->SetNumberField(TEXT("facial_max_jaw_open_alpha"), ClipRec.FacialMaxJawOpenAlpha);
				}
				if (GAnimGym.bKimodoModeActive || !ClipRec.KimodoSequencePath.IsEmpty() || ClipRec.bKimodoFallbackUsed)
				{
					ClipObj->SetStringField(TEXT("kimodo_sequence_path"), ClipRec.KimodoSequencePath);
					ClipObj->SetBoolField(TEXT("kimodo_sequence_loaded"), ClipRec.bKimodoSequenceLoaded);
					ClipObj->SetBoolField(TEXT("kimodo_fallback_used"), ClipRec.bKimodoFallbackUsed);
				}
				ClipObj->SetBoolField(TEXT("passed"), ClipRec.bPassed);

				TArray<TSharedPtr<FJsonValue>> FramesArr;
				FramesArr.Reserve(ClipRec.Frames.Num());
				for (const FAnimGymFrameMetric& FrameRec : ClipRec.Frames)
				{
					TSharedRef<FJsonObject> FrameObj = MakeShared<FJsonObject>();
					FrameObj->SetNumberField(TEXT("frame"), FrameRec.FrameIndex);
					FrameObj->SetStringField(TEXT("file"), FrameRec.FileName);
					FrameObj->SetBoolField(TEXT("ok"), FrameRec.bOk);
					FrameObj->SetNumberField(TEXT("time_sec"), FrameRec.TimeSec);
					FrameObj->SetNumberField(TEXT("pelvis_z_cm"), FrameRec.PelvisZCm);
					FrameObj->SetNumberField(TEXT("left_foot_offset_cm"), FrameRec.LeftFootOffsetCm);
					FrameObj->SetNumberField(TEXT("right_foot_offset_cm"), FrameRec.RightFootOffsetCm);
					FrameObj->SetNumberField(TEXT("left_hand_grip_err_cm"), FrameRec.LeftHandGripErrCm);
					FrameObj->SetStringField(TEXT("mm_clip"), FrameRec.MotionMatchedClip);
					if (!FrameRec.TraversalClip.IsEmpty())
					{
						FrameObj->SetStringField(TEXT("traversal_clip"), FrameRec.TraversalClip);
					}
					if (!FrameRec.CoverState.IsEmpty())
					{
						FrameObj->SetStringField(TEXT("cover_state"), FrameRec.CoverState);
					}
					if (!FrameRec.FacialMood.IsEmpty())
					{
						FrameObj->SetStringField(TEXT("facial_mood"), FrameRec.FacialMood);
						FrameObj->SetNumberField(TEXT("facial_blink_alpha"), FrameRec.FacialBlinkAlpha);
						FrameObj->SetNumberField(TEXT("facial_jaw_open_alpha"), FrameRec.FacialJawOpenAlpha);
					}
					FramesArr.Add(MakeShared<FJsonValueObject>(FrameObj));
				}
				ClipObj->SetArrayField(TEXT("frames"), FramesArr);
				ClipsArr.Add(MakeShared<FJsonValueObject>(ClipObj));
			}
			RootObj->SetArrayField(TEXT("clips"), ClipsArr);
			RootObj->SetBoolField(TEXT("all_passed"), bAllClipsPassed);

			FString OutJson;
			TSharedRef<TJsonWriter<>> JsonWriter = TJsonWriterFactory<>::Create(&OutJson);
			FJsonSerializer::Serialize(RootObj, JsonWriter);

			const FString ReportsDir = FPaths::ProjectSavedDir() / TEXT("Reports");
			const FString PrimaryReportPath = ReportsDir / TEXT("anim_gym_telemetry.json");
			IFileManager::Get().MakeDirectory(*ReportsDir, true);
			FFileHelper::SaveStringToFile(OutJson, *PrimaryReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			const FString OutDir = Ctx.ShotDir.IsEmpty() ? ShotDirectory() : Ctx.ShotDir;
			const FString MirrorReportPath = OutDir / TEXT("anim_gym_telemetry.json");
			IFileManager::Get().MakeDirectory(*OutDir, true);
			FFileHelper::SaveStringToFile(OutJson, *MirrorReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			if (GAnimGym.bKimodoModeActive)
			{
				const FString KimodoReportPath = ReportsDir / TEXT("kimodo_anim_gym_telemetry.json");
				FFileHelper::SaveStringToFile(OutJson, *KimodoReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
				const FString KimodoMirrorPath = OutDir / TEXT("kimodo_anim_gym_telemetry.json");
				FFileHelper::SaveStringToFile(OutJson, *KimodoMirrorPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
			}

			UE_LOG(LogSpaceAnimGymShowcase, Display,
				TEXT("[anim_gym] telemetry %s | clips=%d frames=%d/%d passed=%d"),
				*PrimaryReportPath,
				GAnimGym.ClipTelemetry.Num(),
				GAnimGym.TotalFramesCaptured,
				TotalExpected,
				bAllClipsPassed ? 1 : 0);

			if (!bAllClipsPassed)
			{
				++Ctx.TestFailures;
			}
		}

		static void InitializeShowcase(FSpaceKitShowcaseContext& Ctx)
		{
			GAnimGym.bInitialized = true;
			GAnimGym.bActive = true;
			GAnimGym.bDone = false;
			GAnimGym.bCleanedUp = false;
			GAnimGym.ClipIdx = 0;
			GAnimGym.FrameIdx = 0;
			GAnimGym.SubPhase = 0;
			GAnimGym.SubClock = 0.0;
			GAnimGym.TotalFramesCaptured = 0;
			GAnimGym.ClipTelemetry.Reset();

			BuildDefaultClipManifest(GAnimGym.Clips);

			if (!Ctx.World || !Ctx.Planet)
			{
				UE_LOG(LogSpaceAnimGymShowcase, Error, TEXT("[anim_gym] missing World or Planet: FAILED"));
				++Ctx.TestFailures;
				GAnimGym.bDone = true;
				GAnimGym.bActive = false;
				return;
			}

			// Spawn Port Meridian (meridian_v2 preferred, meridian fallback) on gentle micro-graded Arden terrain.
			ASpaceSite* GymSite = nullptr;
			for (TActorIterator<ASpaceSite> SiteIt(Ctx.World); SiteIt; ++SiteIt)
			{
				ASpaceSite* ExistingSite = *SiteIt;
				if (ExistingSite && !ExistingSite->Pads().IsEmpty())
				{
					GymSite = ExistingSite;
					GAnimGym.SiteAssetId = TEXT("existing_site");
					GAnimGym.bOwnedSite = false;
					break;
				}
			}

			if (!GymSite)
			{
				const bool bUseMeridianV2 = ASpaceSite::Exists(TEXT("meridian_v2"));
				GAnimGym.SiteAssetId = bUseMeridianV2 ? TEXT("meridian_v2") : TEXT("meridian");

				if (!FindGentleGymGround(Ctx.Planet->Terrain(), GAnimGym.SiteDir, GAnimGym.SiteNorth))
				{
					const FVector SafeUp = Ctx.AnchorUp.IsNearlyZero() ? FVector::UpVector : Ctx.AnchorUp.GetSafeNormal();
					const FVector SafeNorth = Ctx.AnchorNorth.IsNearlyZero() ? FVector::ForwardVector : Ctx.AnchorNorth.GetSafeNormal();
					GAnimGym.SiteDir = planet::normalized(planet::Vec3d(SafeUp.X, -SafeUp.Y, SafeUp.Z));
					GAnimGym.SiteNorth = planet::normalized(planet::Vec3d(SafeNorth.X, -SafeNorth.Y, SafeNorth.Z));
				}

				TArray<planet::TerrainModel::SitePadPatch> MicroPatches;
				double OuterBoundR = bUseMeridianV2 ? 600.0 : 240.0;
				ASpaceSite::BuildMicroGradePatchesFromReport(GAnimGym.SiteAssetId, MicroPatches, OuterBoundR, 14.0);
				const double SiteAltM = !MicroPatches.IsEmpty()
					? Ctx.Planet->AddMicroGradedSite(GAnimGym.SiteDir, GAnimGym.SiteNorth, OuterBoundR, MicroPatches)
					: (Ctx.Planet->Terrain().heightAt(GAnimGym.SiteDir) + 4.0);

				const double PlanetRadiusM = Ctx.Planet->Terrain().radiusM();
				const FVector SitePosCm = PlanetUnreal::Position(GAnimGym.SiteDir * (PlanetRadiusM + SiteAltM));
				const FRotator SiteRot = FRotationMatrix::MakeFromZX(
					PlanetUnreal::Direction(GAnimGym.SiteDir),
					PlanetUnreal::Direction(GAnimGym.SiteNorth)).Rotator();

				FActorSpawnParameters SiteSpawnParams;
				SiteSpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				GymSite = Ctx.World->SpawnActor<ASpaceSite>(SitePosCm, SiteRot, SiteSpawnParams);
				if (!GymSite || !GymSite->Build(GAnimGym.SiteAssetId, FSpaceSystem::Meridian, TEXT("PORT MERIDIAN")))
				{
					UE_LOG(LogSpaceAnimGymShowcase, Error, TEXT("[anim_gym] failed building Port Meridian (%s): FAILED"), *GAnimGym.SiteAssetId);
					if (GymSite)
					{
						GymSite->Destroy();
					}
					++Ctx.TestFailures;
					GAnimGym.bDone = true;
					GAnimGym.bActive = false;
					return;
				}
				GymSite->RegisterPlanetClearings(Ctx.Planet);
				GAnimGym.bOwnedSite = true;
				Ctx.ArdenStreamedActors.Add(GymSite);
			}

			GymSite->SetSiteTimeOfDayHours(11.0);
			GAnimGym.Site = GymSite;

			// Use Port Meridian's flat starport apron pad (ActiveSite->Pads()[0] preferred).
			const TArray<ASpaceShip::FPad>& SitePads = GymSite->Pads();
			if (!SitePads.IsEmpty())
			{
				GAnimGym.ApronPad = SitePads[0];
			}
			else
			{
				GAnimGym.ApronPad.Place = FSpaceSystem::Meridian;
				GAnimGym.ApronPad.Name = TEXT("ANIM GYM APRON");
				GAnimGym.ApronPad.CentreCm = GymSite->ToWorld(FVector(0.0, 0.0, 0.1));
				GAnimGym.ApronPad.Nose = GymSite->GetActorForwardVector().GetSafeNormal();
				GAnimGym.ApronPad.Up = GymSite->GetActorUpVector().GetSafeNormal();
				GAnimGym.ApronPad.SizeM = 48.0;
				GAnimGym.ApronPad.ClearM = 200.0;
			}

			GAnimGym.ApronUp = GAnimGym.ApronPad.Up.GetSafeNormal(UE_SMALL_NUMBER, GymSite->GetActorUpVector());
			const FVector RawPadNose = GAnimGym.ApronPad.Nose - GAnimGym.ApronUp * FVector::DotProduct(GAnimGym.ApronPad.Nose, GAnimGym.ApronUp);
			GAnimGym.ApronForward = RawPadNose.GetSafeNormal(UE_SMALL_NUMBER, GymSite->GetActorForwardVector());
			GAnimGym.ApronRight = FVector::CrossProduct(GAnimGym.ApronUp, GAnimGym.ApronForward).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);

			// Hide default game ship and player walker so the test apron backdrop is spotless.
			if (Ctx.Ship)
			{
				GAnimGym.HiddenDefaultShip = Ctx.Ship;
				GAnimGym.bDefaultShipWasHidden = Ctx.Ship->IsHidden();
				GAnimGym.bDefaultShipHadCollision = Ctx.Ship->GetActorEnableCollision();
				Ctx.Ship->SetActorHiddenInGame(true);
				Ctx.Ship->SetActorEnableCollision(false);
			}
			if (Ctx.Walker)
			{
				GAnimGym.HiddenWalker = Ctx.Walker;
				GAnimGym.bWalkerWasHidden = Ctx.Walker->IsHidden();
				GAnimGym.bWalkerHadCollision = Ctx.Walker->GetActorEnableCollision();
				Ctx.Walker->SetActorHiddenInGame(true);
				Ctx.Walker->SetActorEnableCollision(false);
			}

			TArray<AActor*> FloorIgnore;
			if (Ctx.Ship) { FloorIgnore.Add(Ctx.Ship); }
			if (Ctx.Walker) { FloorIgnore.Add(Ctx.Walker); }
			SweepDeckSurfaceCm(Ctx.World, GAnimGym.ApronPad.CentreCm, GAnimGym.ApronUp, FloorIgnore, 300.0, 400.0, GAnimGym.ApronOriginCm);

			// Resolve or spawn dedicated gym camera actor.
			ACameraActor* ResolvedCam = Ctx.Camera;
			if (!ResolvedCam)
			{
				FActorSpawnParameters CamParams;
				CamParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				ResolvedCam = Ctx.World->SpawnActor<ACameraActor>(GAnimGym.ApronOriginCm + GAnimGym.ApronUp * 150.0, FRotator::ZeroRotator, CamParams);
				GAnimGym.bOwnedCamera = (ResolvedCam != nullptr);
			}
			GAnimGym.GymCamera = ResolvedCam;

			ApplyGymDaylightExposure(Ctx.World, Ctx.SkyLight);

			UE_LOG(LogSpaceAnimGymShowcase, Display,
				TEXT("[anim_gym] initialized on %s pad '%s' | clips=%d frames_per_clip=%d ev=%.1f"),
				*GAnimGym.SiteAssetId,
				*GAnimGym.ApronPad.Name,
				GAnimGym.Clips.Num(),
				GAnimGym.ActiveFramesPerClip,
				TargetGymDaylightEV);
		}

		static void ConfigureSubjectAnimState(
			ASpaceNpc* NpcActor,
			const FAnimGymClipSpec& ClipSpec,
			const int32 InFrameIdx,
			const bool bIsSteppingFrames)
		{
			if (!NpcActor)
			{
				return;
			}
			USkeletalMeshComponent* BodyComp = NpcActor->BodyMesh();
			USpaceAnimInstance* AnimInst = BodyComp ? Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()) : nullptr;
			if (!AnimInst)
			{
				return;
			}

			const double NormFrac = (GAnimGym.ActiveFramesPerClip > 1)
				? (static_cast<double>(InFrameIdx) / static_cast<double>(GAnimGym.ActiveFramesPerClip - 1))
				: 0.0;

			AnimInst->Ride.bOn = false;
			AnimInst->bSealedHardSuitOptIn = false;
			AnimInst->GroundVelocity = FVector2D(ClipSpec.WalkSpeedCmPerSec * 0.01, 0.0);
			AnimInst->AimPitchRad = 0.0f;
			AnimInst->Stance = ClipSpec.Stance;
			AnimInst->bPlayingEquip = false;
			AnimInst->EquipNormalizedTime = 0.0f;

			if (ClipSpec.bReloadSequence)
			{
				AnimInst->bPlayingReload = true;
				const float ReloadAlpha = bIsSteppingFrames
					? FMath::Lerp(0.04f, 0.98f, static_cast<float>(NormFrac))
					: 0.04f;
				AnimInst->ReloadNormalizedTime = ReloadAlpha;
			}
			else
			{
				AnimInst->bPlayingReload = false;
				AnimInst->ReloadNormalizedTime = 0.0f;
			}

			const bool bReloadForegripReengage = ClipSpec.bReloadSequence && (AnimInst->ReloadNormalizedTime > 0.80f);
			FSpaceNpcAnimBridgeState& Br = AnimInst->Bridge;
			Br.bMetaHumanPipelineActive = true;
			Br.PlanetUpWorld = GAnimGym.ApronUp;
			Br.DesiredGroundVelLocalCm = FVector2D(ClipSpec.WalkSpeedCmPerSec, 0.0);
			Br.FacingYawDeltaRad = 0.0f;
			Br.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ClipSpec.Overlay);
			Br.LayerSpec.bAllowFootLockIK = true;
			Br.LayerSpec.bRequiresLeftHandIK = bReloadForegripReengage
				|| (!ClipSpec.bReloadSequence && ClipSpec.WeaponForegripIKAlpha > 0.05f);
			Br.LayerSpec.bRequiresRightHandIK = false;
			Br.bInSmartObjectSlot = false;
			Br.ActiveSlotKind = NAME_None;
			Br.ActiveCombatMontageSlot = NAME_None;
			Br.bHasSeatHipTarget = false;
			Br.HeldPropId = ClipSpec.HeldPropId;
			Br.bWeaponPistol = ClipSpec.bWeaponPistol;
			Br.CoverNormalWorld = FVector::ZeroVector;
			Br.CoverPeekWorldCm = FVector::ZeroVector;
			Br.CoverPeekMode = 0;
			Br.AimOffsetYawDeg = 0.0f;
			Br.AimOffsetPitchDeg = 0.0f;
			Br.WeaponForegripIKAlpha = bReloadForegripReengage
				? 1.0f
				: (ClipSpec.bReloadSequence ? 0.0f : ClipSpec.WeaponForegripIKAlpha);
			Br.Mood = ESpaceConversationMood::Neutral;
			Br.Gesture = ESpaceConversationGesture::IdleListen;
			Br.bIsSpeaking = false;
			Br.bYieldingToPlayer = false;
			Br.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
				ESpaceConversationMood::Neutral, false, ESpaceConversationGesture::IdleListen, 0.8f, false, 1.0f);
			Br.ViewerDistanceCm = static_cast<float>(ClipSpec.CameraDistCm);

			// Reset optional snapshots before applying active traversal or Division cover state.
			AnimInst->SetTraversalSnapshot(FSpaceTraversalAnimSnapshot());
			AnimInst->SetDivisionCoverSnapshot(FSpaceCoverAnimSnapshot());

			if (ClipSpec.bTraversalVault)
			{
				if (bIsSteppingFrames && GAnimGym.LastTraversalSnapshot.bActive)
				{
					AnimInst->SetTraversalSnapshot(GAnimGym.LastTraversalSnapshot);
					Br.LayerSpec.bAllowFootLockIK = false;
					AnimInst->GroundVelocity = FVector2D(2.2, 0.0);
					Br.DesiredGroundVelLocalCm = FVector2D(220.0, 0.0);
				}
				else
				{
					const double VaultRunCmS = GAnimGym.bVaultStarted ? 210.0 : ClipSpec.WalkSpeedCmPerSec;
					AnimInst->GroundVelocity = FVector2D(VaultRunCmS * 0.01, 0.0);
					Br.DesiredGroundVelLocalCm = FVector2D(VaultRunCmS, 0.0);
					Br.LayerSpec.bAllowFootLockIK = true;
				}
			}
			else if (ClipSpec.bDivisionCover)
			{
				const FSpaceCoverAnimSnapshot& CoverSnap = GAnimGym.LastCoverSnapshot;
				AnimInst->SetDivisionCoverSnapshot(CoverSnap);
				Br.CoverNormalWorld = CoverSnap.WallNormalWorld;
				Br.CoverPeekWorldCm = CoverSnap.PeekTargetWorldCm;
				Br.CoverPeekMode = CoverSnap.LegacyBridgePeekMode;

				if (CoverSnap.CoverState == ESpaceCoverState::CoverPeekOverTop)
				{
					Br.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::ArmedAimRifle);
					Br.LayerSpec.bAllowFootLockIK = true;
					Br.LayerSpec.bRequiresLeftHandIK = true;
					Br.WeaponForegripIKAlpha = 1.0f;
					AnimInst->bPlayingReload = false;
					AnimInst->ReloadNormalizedTime = 0.0f;
					Br.bHasLookAtTarget = true;
					Br.LookAtWorldCm = GAnimGym.CoverThreatWorldCm;
				}
				else if (CoverSnap.CoverState == ESpaceCoverState::CoverReloading)
				{
					Br.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::CombatCoverLow);
					Br.LayerSpec.bAllowFootLockIK = true;
					const float ReloadSegmentU = FMath::Clamp(static_cast<float>((NormFrac - 0.64) / 0.36), 0.0f, 1.0f);
					const float CoverReloadAlpha = FMath::Lerp(0.06f, 0.96f, ReloadSegmentU);
					AnimInst->bPlayingReload = true;
					AnimInst->ReloadNormalizedTime = CoverReloadAlpha;
					const bool bCoverReloadReengage = (CoverReloadAlpha > 0.80f);
					Br.LayerSpec.bRequiresLeftHandIK = bCoverReloadReengage;
					Br.WeaponForegripIKAlpha = bCoverReloadReengage ? 1.0f : 0.0f;
					Br.bHasLookAtTarget = false;
				}
				else
				{
					Br.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(ESpaceLocomotionOverlay::CombatCoverLow);
					Br.LayerSpec.bAllowFootLockIK = true;
					Br.LayerSpec.bRequiresLeftHandIK = true;
					Br.WeaponForegripIKAlpha = 1.0f;
					AnimInst->bPlayingReload = false;
					AnimInst->ReloadNormalizedTime = 0.0f;
					Br.bHasLookAtTarget = false;
				}
			}
			else if (ClipSpec.bFacialMoodShowcase)
			{
				// Engage camera cleanly at natural eye level while RigLogic drives the 4-beat facial cycle.
				Br.bHasLookAtTarget = true;
				Br.LookAtWorldCm = GAnimGym.ActiveFloorOriginCm
					+ GAnimGym.ApronForward * 220.0
					+ GAnimGym.ApronRight * 55.0
					+ GAnimGym.ApronUp * 164.0;
			}
			else if (ClipSpec.Overlay == ESpaceLocomotionOverlay::ArmedAimRifle)
			{
				// Aim gaze strictly at horizontal eye height (162 cm above deck) so ADS subjects look
				// level through the elevated top-rail holographic optic / sights instead of ducking down.
				Br.bHasLookAtTarget = true;
				Br.LookAtWorldCm = GAnimGym.ActiveFloorOriginCm
					+ GAnimGym.ApronForward * 600.0
					+ GAnimGym.ApronUp * 162.0;
			}
			else
			{
				Br.bHasLookAtTarget = false;
			}
		}

		static FVector ComputeSubjectFloorForFrame(const FAnimGymClipSpec& ClipSpec, const int32 InFrameIdx)
		{
			if (ClipSpec.bTraversalVault)
			{
				if (GAnimGym.bVaultStarted)
				{
					if (GAnimGym.TraversalController.IsActive() || GAnimGym.LastTraversalSnapshot.bActive)
					{
						return ComputeVaultVisualFloorCm(
							GAnimGym.LastTraversalSnapshot.WarpedActorLocationCm,
							GAnimGym.ActiveFloorOriginCm,
							GAnimGym.ApronUp);
					}
					const double PostDistCm = static_cast<double>(GAnimGym.VaultPostLandingFrames)
						* 210.0
						* static_cast<double>(GAnimGym.ActiveFrameStepSec);
					return GAnimGym.VaultLandingFloorCm + GAnimGym.ApronForward * PostDistCm;
				}
				const double NormFrac = (GAnimGym.ActiveFramesPerClip > 1)
					? (static_cast<double>(InFrameIdx) / static_cast<double>(GAnimGym.ActiveFramesPerClip - 1))
					: 0.0;
				const double ApproachU = FMath::Clamp(NormFrac / 0.28, 0.0, 1.0);
				return GAnimGym.ActiveFloorOriginCm + GAnimGym.ApronForward * FMath::Lerp(-165.0, -72.0, ApproachU);
			}
			if (ClipSpec.bDivisionCover
				|| (ClipSpec.bKimodoDirectSequence && GAnimGym.bActiveClipKimodoLoaded)
				|| ClipSpec.WalkSpeedCmPerSec <= 1.0)
			{
				return GAnimGym.ActiveFloorOriginCm;
			}
			// Advance cleanly across the center span of the 4 m catwalk / 2.6 m height ruler so every frame
			// tests a distinct grate bar/gap contact while showing authentic locomotion progress.
			const double MidFrame = 0.5 * static_cast<double>(FMath::Max(GAnimGym.ActiveFramesPerClip - 1, 1));
			const double TravelOffsetCm = (static_cast<double>(InFrameIdx) - MidFrame)
				* ClipSpec.WalkSpeedCmPerSec
				* static_cast<double>(GAnimGym.ActiveFrameStepSec);
			const double ClampedTravelCm = FMath::Clamp(TravelOffsetCm, -95.0, 95.0);
			return GAnimGym.ActiveFloorOriginCm + GAnimGym.ApronForward * ClampedTravelCm;
		}

		static void StageCurrentClip(FSpaceKitShowcaseContext& Ctx, const FAnimGymClipSpec& ClipSpec)
		{
			DestroyCurrentSubject();
			DestroyLightBucket(GAnimGym.FillLights);
			DestroyActorBucket(GAnimGym.CatwalkActors);
			DestroyActorBucket(GAnimGym.BarricadeActors);
			DestroyActorBucket(GAnimGym.KimodoPropActors);
			GAnimGym.ActiveKimodoSequence.Reset();
			GAnimGym.bActiveClipKimodoLoaded = false;
			GAnimGym.SmoothedFollowFloorCm = FVector::ZeroVector;
			GAnimGym.bHasSmoothedFollowFloor = false;

			UAnimSequence* LoadedKimodoSeq = nullptr;
			FString ResolvedKimodoPath;
			if (ClipSpec.bKimodoDirectSequence)
			{
				LoadedKimodoSeq = ResolveKimodoAnimSequence(ClipSpec, ResolvedKimodoPath);
				GAnimGym.ActiveKimodoSequence = LoadedKimodoSeq;
				GAnimGym.bActiveClipKimodoLoaded = (LoadedKimodoSeq != nullptr);
				if (LoadedKimodoSeq)
				{
					UE_LOG(LogSpaceAnimGymShowcase, Display,
						TEXT("[anim_gym] kimodo loaded sequence %s (len=%.2fs) for clip %s"),
						*ResolvedKimodoPath,
						LoadedKimodoSeq->GetPlayLength(),
						*ClipSpec.ClipName);
				}
				else
				{
					UE_LOG(LogSpaceAnimGymShowcase, Display,
						TEXT("[anim_gym] kimodo sequence not yet imported for %s (checked %s / %s); using graceful MetaHuman fallback pose"),
						*ClipSpec.ClipName,
						*ClipSpec.PrimarySequencePath,
						*ClipSpec.FallbackSequencePath);
				}
			}

			GAnimGym.TraversalController.Reset();
			GAnimGym.LastTraversalSnapshot = FSpaceTraversalAnimSnapshot();
			GAnimGym.bVaultStarted = false;
			GAnimGym.VaultPostLandingFrames = 0;

			GAnimGym.CoverController.Reset(&GAnimGym.CoverQuery, GymCoverOccupantId);
			GAnimGym.CoverQuery.Reset();
			GAnimGym.LastCoverSnapshot = FSpaceCoverAnimSnapshot();

			GAnimGym.FacialTimeOffsetSec = 0.0f;
			GAnimGym.LastFacialMood = ESpaceFacialMood::Neutral;
			GAnimGym.LastFacialBlinkAlpha = 0.0;
			GAnimGym.LastFacialJawOpenAlpha = 0.0;
			GAnimGym.LastFacialCurveCount = 0;

			ApplyGymDaylightExposure(Ctx.World, Ctx.SkyLight);

			if (ClipSpec.bOnOpenGrateCatwalk)
			{
				GAnimGym.ActiveFloorOriginCm = BuildOpenGrateCatwalkStage(
					Ctx.World,
					GAnimGym.ApronOriginCm,
					GAnimGym.ApronForward,
					GAnimGym.ApronUp);
			}
			else
			{
				GAnimGym.ActiveFloorOriginCm = GAnimGym.ApronOriginCm;
			}

			BuildCalibratedHeightRuler(
				Ctx.World,
				GAnimGym.ActiveFloorOriginCm,
				GAnimGym.ApronForward,
				GAnimGym.ApronRight,
				GAnimGym.ApronUp);

			if (ClipSpec.KimodoPropKind != EAnimGymKimodoPropKind::None)
			{
				BuildKimodoPropStage(
					Ctx.World,
					ClipSpec.KimodoPropKind,
					GAnimGym.ActiveFloorOriginCm,
					GAnimGym.ApronForward,
					GAnimGym.ApronRight,
					GAnimGym.ApronUp);
			}

			if (ClipSpec.bStageBarricade)
			{
				if (ClipSpec.bTraversalVault)
				{
					GAnimGym.BarricadeCenterCm = GAnimGym.ActiveFloorOriginCm;
					BuildBarricadeStage(Ctx.World, GAnimGym.BarricadeCenterCm, GAnimGym.ApronRight, GAnimGym.ApronUp);
					GAnimGym.VaultLandingFloorCm = GAnimGym.BarricadeCenterCm
						+ GAnimGym.ApronForward * (GymBarricadeDepthCm * 0.5 + static_cast<double>(SpaceTraversalConstants::LandingForwardOffsetCm));
				}
				else if (ClipSpec.bDivisionCover)
				{
					// Barricade center sits 72 cm forward of the crouched operator (30 cm half-depth + 42 cm cover standoff).
					GAnimGym.BarricadeCenterCm = GAnimGym.ActiveFloorOriginCm + GAnimGym.ApronForward * 72.0;
					BuildBarricadeStage(Ctx.World, GAnimGym.BarricadeCenterCm, GAnimGym.ApronRight, GAnimGym.ApronUp);

					const FQuat CoverBarricadeQuat = FRotationMatrix::MakeFromXZ(-GAnimGym.ApronRight, GAnimGym.ApronUp).ToQuat();
					const FSpaceCoverSmartPropDescriptor BarricadeDesc = FSpaceCoverSmartPropDescriptor::MakeDeployableBarricadeDescriptor();
					GAnimGym.CoverQuery.RegisterSmartObjectProp(
						BarricadeDesc,
						FTransform(CoverBarricadeQuat, GAnimGym.BarricadeCenterCm),
						FName(TEXT("AnimGym")),
						1);
					GAnimGym.CoverThreatWorldCm = GAnimGym.ActiveFloorOriginCm
						+ GAnimGym.ApronForward * 1500.0
						+ GAnimGym.ApronUp * 162.0;

					FSpaceCoverQueryParams CoverParams;
					CoverParams.SearchOriginCm = GAnimGym.ActiveFloorOriginCm;
					CoverParams.ThreatLocationCm = GAnimGym.CoverThreatWorldCm;
					CoverParams.UpVector = GAnimGym.ApronUp;
					CoverParams.RequesterId = GymCoverOccupantId;
					CoverParams.WeaponStance = ESpaceStance::Rifle;
					CoverParams.MaxSearchRadiusCm = 500.0f;

					FSpaceCoverQueryResult ClaimedCover;
					int32 ClaimHandle = INDEX_NONE;
					if (GAnimGym.CoverQuery.ClaimBestCover(CoverParams, ClaimedCover, ClaimHandle))
					{
						GAnimGym.CoverController.AssignClaimedSlot(
							ClaimedCover.Slot.SlotId,
							ClaimHandle,
							GAnimGym.CoverQuery,
							/*bStartInCoverIdle=*/true);
						FSpaceDivisionCoverInput InitCoverIn;
						InitCoverIn.ActorLocationCm = GAnimGym.ActiveFloorOriginCm;
						InitCoverIn.ThreatLocationCm = GAnimGym.CoverThreatWorldCm;
						InitCoverIn.UpVector = GAnimGym.ApronUp;
						InitCoverIn.OccupantId = GymCoverOccupantId;
						InitCoverIn.WeaponStance = ESpaceStance::Rifle;
						InitCoverIn.bHasThreat = true;
						InitCoverIn.bAllowCoverToCoverDash = false;
						InitCoverIn.CoverCooldownSec = 10.0f;
						GAnimGym.LastCoverSnapshot = GAnimGym.CoverController.Tick(0.01f, InitCoverIn, GAnimGym.CoverQuery);
					}
				}
			}

			// Soft shadowless daylight bounce fill light on the camera's front-3/4 side so grips/faces are never crushed.
			const FVector BounceLightCm = GAnimGym.ActiveFloorOriginCm
				+ GAnimGym.ApronForward * 140.0
				+ GAnimGym.ApronRight * 185.0
				+ GAnimGym.ApronUp * 165.0;
			SpawnGymFillLight(Ctx.World, BounceLightCm, FLinearColor(0.96f, 0.98f, 1.0f), 18000.0f, 520.0f);

			if (ClipSpec.bFacialMoodShowcase)
			{
				GAnimGym.FacialTimeOffsetSec = ComputeFacialBlinkTimeOffsetSec(ClipSpec.RoleSeed);
				const FVector PortraitFillCm = GAnimGym.ActiveFloorOriginCm
					+ GAnimGym.ApronForward * 95.0
					- GAnimGym.ApronRight * 55.0
					+ GAnimGym.ApronUp * 172.0;
				SpawnGymFillLight(Ctx.World, PortraitFillCm, FLinearColor(1.0f, 0.96f, 0.92f), 6500.0f, 240.0f);
			}

			const FVector StartFloorCm = ComputeSubjectFloorForFrame(ClipSpec, 0);
			FActorSpawnParameters NpcSpawnParams;
			NpcSpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceNpc* NpcActor = Ctx.World->SpawnActor<ASpaceNpc>(StartFloorCm, FRotator::ZeroRotator, NpcSpawnParams);
			if (NpcActor)
			{
				NpcActor->Stand(ClipSpec.Role, ClipSpec.RoleSeed, StartFloorCm, GAnimGym.ApronForward, GAnimGym.ApronUp, -1);
				// Lock 1.0 scale in the Animation Gym so the calibrated height ruler matches true MetaHuman stature!
				NpcActor->SetActorScale3D(FVector::OneVector);
				NpcActor->SetActorTickEnabled(false);
				GAnimGym.SubjectRootOffsetAlongUpCm = FVector::DotProduct(NpcActor->GetActorLocation() - StartFloorCm, GAnimGym.ApronUp);

				if (!ClipSpec.HeldPropId.IsNone())
				{
					NpcActor->SyncHeldPropVisual(ClipSpec.HeldPropId);
				}

				if (USkeletalMeshComponent* BodyComp = NpcActor->BodyMesh())
				{
					BodyComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
					BodyComp->bEnableUpdateRateOptimizations = false;
					BodyComp->bPauseAnims = false;
					BodyComp->bNoSkeletonUpdate = false;
					BodyComp->SetComponentTickEnabled(true);
				}

				if (USkeletalMeshComponent* InitFaceComp = SpaceMetaHuman::FindFaceComponent(NpcActor))
				{
					InitFaceComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
					InitFaceComp->bEnableUpdateRateOptimizations = false;
					InitFaceComp->bPauseAnims = false;
					InitFaceComp->bNoSkeletonUpdate = false;
				}

				if (ClipSpec.bKimodoDirectSequence && LoadedKimodoSeq != nullptr)
				{
					if (USkeletalMeshComponent* KimodoBodyComp = NpcActor->BodyMesh())
					{
						KimodoBodyComp->SetAnimationMode(EAnimationMode::AnimationSingleNode);
						KimodoBodyComp->SetAnimation(LoadedKimodoSeq);
						KimodoBodyComp->SetPlayRate(1.0f);
						KimodoBodyComp->Play(ClipSpec.bLoopableSequence);
						KimodoBodyComp->SetPosition(0.0f, false);
						KimodoBodyComp->UpdateComponentToWorld();
						KimodoBodyComp->TickAnimation(0.0f, false);
						KimodoBodyComp->RefreshBoneTransforms();
						KimodoBodyComp->UpdateChildTransforms();
					}
					if (USkeletalMeshComponent* KimodoInitFace = SpaceMetaHuman::FindFaceComponent(NpcActor))
					{
						KimodoInitFace->UpdateComponentToWorld();
						KimodoInitFace->RefreshBoneTransforms();
						KimodoInitFace->UpdateChildTransforms();
					}
				}
				else
				{
					ConfigureSubjectAnimState(NpcActor, ClipSpec, 0, false);

					if (USkeletalMeshComponent* EvalBodyComp = NpcActor->BodyMesh())
					{
						if (USpaceAnimInstance* InitAnimInst = Cast<USpaceAnimInstance>(EvalBodyComp->GetAnimInstance()))
						{
							SpaceMetaHuman::UpdateFaceLodAndRigLogic(NpcActor, InitAnimInst->Bridge, 0, 0.0f, 0.0f, 1.0f);
						}
						EvalBodyComp->UpdateComponentToWorld();
						EvalBodyComp->TickAnimation(0.05f, false);
						EvalBodyComp->RefreshBoneTransforms();
						EvalBodyComp->UpdateChildTransforms();
						SyncGymNpcLeftHandIK(NpcActor);
					}
				}
				GAnimGym.SubjectNpc = NpcActor;
			}

			GAnimGym.FrameIdx = 0;
			GAnimGym.ClipStartMmHits = USpaceAnimInstance::GetMotionMatchHitCallCount();
			GAnimGym.ClipStartMmSearches = USpaceAnimInstance::GetMotionMatchSearchCallCount();
			GAnimGym.bClipPelvisInitialized = false;
			GAnimGym.CurrentClipMetric = FAnimGymClipTelemetry();
			GAnimGym.CurrentClipMetric.ClipName = ClipSpec.ClipName;
			GAnimGym.CurrentClipMetric.Label = ClipSpec.Label;
			GAnimGym.CurrentClipMetric.FramesExpected = GAnimGym.ActiveFramesPerClip;
			GAnimGym.CurrentClipMetric.KimodoSequencePath = ResolvedKimodoPath;
			GAnimGym.CurrentClipMetric.bKimodoSequenceLoaded = (LoadedKimodoSeq != nullptr);
			GAnimGym.CurrentClipMetric.bKimodoFallbackUsed = (ClipSpec.bKimodoDirectSequence && LoadedKimodoSeq == nullptr);

			const FVector InitialCamFloorCm = (ClipSpec.bFollowLivePelvisXY && NpcActor)
				? ResolveSmoothedFollowFloorCm(NpcActor, true)
				: StartFloorCm;
			PositionGymCameraForFrame(Ctx, ClipSpec, InitialCamFloorCm, 0);
		}

		static void StepSubjectForFrame(
			FSpaceKitShowcaseContext& Ctx,
			const FAnimGymClipSpec& ClipSpec,
			const int32 InFrameIdx)
		{
			ASpaceNpc* NpcActor = GAnimGym.SubjectNpc.Get();
			if (!NpcActor)
			{
				return;
			}

			const double StepNormFrac = (GAnimGym.ActiveFramesPerClip > 1)
				? (static_cast<double>(InFrameIdx) / static_cast<double>(GAnimGym.ActiveFramesPerClip - 1))
				: 0.0;

			FVector FrameFloorCm = GAnimGym.ActiveFloorOriginCm;
			if (ClipSpec.bTraversalVault)
			{
				if (!GAnimGym.bVaultStarted && StepNormFrac >= 0.28)
				{
					const FVector TakeoffFloorCm = ComputeSubjectFloorForFrame(ClipSpec, InFrameIdx);
					const FSpaceTraversalProbeResult VaultProbe = BuildBarricadeVaultProbe(
						Ctx.World,
						NpcActor,
						TakeoffFloorCm,
						GAnimGym.BarricadeCenterCm,
						GAnimGym.ApronForward,
						GAnimGym.ApronUp,
						static_cast<float>(ClipSpec.WalkSpeedCmPerSec));
					FSpaceTraversalStartParams StartParams;
					StartParams.StartLocationCm = TakeoffFloorCm;
					StartParams.StartRotation = FRotationMatrix::MakeFromXZ(GAnimGym.ApronForward, GAnimGym.ApronUp).Rotator();
					StartParams.ApproachSpeedCmS = static_cast<float>(ClipSpec.WalkSpeedCmPerSec);
					StartParams.Probe = VaultProbe;
					StartParams.Style = ESpaceTraversalStyle::Neutral;
					StartParams.LeadFoot = ESpaceTraversalFoot::Right;
					if (GAnimGym.TraversalController.StartTraversal(StartParams))
					{
						GAnimGym.bVaultStarted = true;
						GAnimGym.VaultLandingFloorCm = VaultProbe.LandingPoint;
						GAnimGym.VaultPostLandingFrames = 0;
						GAnimGym.CurrentClipMetric.TraversalClipPath = GAnimGym.TraversalController.GetActiveClip().AssetPath;
					}
				}

				if (GAnimGym.bVaultStarted)
				{
					if (GAnimGym.TraversalController.IsActive())
					{
						GAnimGym.LastTraversalSnapshot = GAnimGym.TraversalController.Tick(GAnimGym.ActiveFrameStepSec);
						if (!GAnimGym.LastTraversalSnapshot.ActiveClipPath.IsEmpty())
						{
							GAnimGym.CurrentClipMetric.TraversalClipPath = GAnimGym.LastTraversalSnapshot.ActiveClipPath;
						}
						if (GAnimGym.LastTraversalSnapshot.bCompleted)
						{
							GAnimGym.CurrentClipMetric.bTraversalCompleted = true;
						}
						FrameFloorCm = ComputeVaultVisualFloorCm(
							GAnimGym.LastTraversalSnapshot.WarpedActorLocationCm,
							GAnimGym.ActiveFloorOriginCm,
							GAnimGym.ApronUp);
						NpcActor->SetActorLocationAndRotation(
							FrameFloorCm + GAnimGym.ApronUp * GAnimGym.SubjectRootOffsetAlongUpCm,
							GAnimGym.LastTraversalSnapshot.WarpedActorRotation);
					}
					else
					{
						GAnimGym.LastTraversalSnapshot = FSpaceTraversalAnimSnapshot();
						++GAnimGym.VaultPostLandingFrames;
						FrameFloorCm = ComputeSubjectFloorForFrame(ClipSpec, InFrameIdx);
						NpcActor->SetActorLocationAndRotation(
							FrameFloorCm + GAnimGym.ApronUp * GAnimGym.SubjectRootOffsetAlongUpCm,
							FRotationMatrix::MakeFromXZ(GAnimGym.ApronForward, GAnimGym.ApronUp).Rotator());
					}
				}
				else
				{
					FrameFloorCm = ComputeSubjectFloorForFrame(ClipSpec, InFrameIdx);
					NpcActor->SetActorLocationAndRotation(
						FrameFloorCm + GAnimGym.ApronUp * GAnimGym.SubjectRootOffsetAlongUpCm,
						FRotationMatrix::MakeFromXZ(GAnimGym.ApronForward, GAnimGym.ApronUp).Rotator());
				}
			}
			else if (ClipSpec.bDivisionCover)
			{
				FSpaceDivisionCoverInput CoverIn;
				CoverIn.ActorLocationCm = GAnimGym.ActiveFloorOriginCm;
				CoverIn.ThreatLocationCm = GAnimGym.CoverThreatWorldCm;
				CoverIn.UpVector = GAnimGym.ApronUp;
				CoverIn.OccupantId = GymCoverOccupantId;
				CoverIn.WeaponStance = ESpaceStance::Rifle;
				CoverIn.bHasThreat = true;
				CoverIn.bAllowCoverToCoverDash = false;
				CoverIn.BurstDurationSec = 4.0f;
				CoverIn.ReloadDurationSec = 4.0f;

				if (StepNormFrac < 0.25)
				{
					CoverIn.bWantsToFire = false;
					CoverIn.bWantsReload = false;
					CoverIn.bIsReloading = false;
					CoverIn.CoverCooldownSec = 10.0f;
				}
				else if (StepNormFrac < 0.64)
				{
					CoverIn.bWantsToFire = true;
					CoverIn.bWantsReload = false;
					CoverIn.bIsReloading = false;
					CoverIn.CoverCooldownSec = 0.0f;
				}
				else
				{
					CoverIn.bWantsToFire = false;
					CoverIn.bWantsReload = true;
					CoverIn.bIsReloading = true;
					CoverIn.CoverCooldownSec = 0.0f;
				}

				GAnimGym.LastCoverSnapshot = GAnimGym.CoverController.Tick(
					GAnimGym.ActiveFrameStepSec,
					CoverIn,
					GAnimGym.CoverQuery);
				FrameFloorCm = GAnimGym.ActiveFloorOriginCm;
				NpcActor->SetActorLocationAndRotation(
					FrameFloorCm + GAnimGym.ApronUp * GAnimGym.SubjectRootOffsetAlongUpCm,
					FRotationMatrix::MakeFromXZ(GAnimGym.ApronForward, GAnimGym.ApronUp).Rotator());
			}
			else
			{
				FrameFloorCm = ComputeSubjectFloorForFrame(ClipSpec, InFrameIdx);
				if (ClipSpec.WalkSpeedCmPerSec > 1.0)
				{
					NpcActor->SetActorLocation(FrameFloorCm + GAnimGym.ApronUp * GAnimGym.SubjectRootOffsetAlongUpCm);
				}
			}

			if (ClipSpec.bKimodoDirectSequence && GAnimGym.ActiveKimodoSequence.IsValid())
			{
				FrameFloorCm = GAnimGym.ActiveFloorOriginCm;
				if (USkeletalMeshComponent* KimodoStepBody = NpcActor->BodyMesh())
				{
					UAnimSequence* KimodoSeq = GAnimGym.ActiveKimodoSequence.Get();
					const float SeqLenSec = FMath::Max(KimodoSeq ? KimodoSeq->GetPlayLength() : 2.0f, 0.05f);
					const float KimodoSampleSec = (GAnimGym.ActiveFramesPerClip > 1)
						? FMath::Clamp(static_cast<float>(StepNormFrac) * SeqLenSec, 0.0f, FMath::Max(SeqLenSec - 0.001f, 0.0f))
						: 0.0f;
					KimodoStepBody->SetComponentTickEnabled(false);
					KimodoStepBody->bPauseAnims = false;
					KimodoStepBody->UpdateComponentToWorld();
					KimodoStepBody->SetPosition(KimodoSampleSec, false);
					KimodoStepBody->TickAnimation(0.0f, false);
					KimodoStepBody->RefreshBoneTransforms();
					KimodoStepBody->UpdateChildTransforms();
				}
				if (USkeletalMeshComponent* KimodoStepFace = SpaceMetaHuman::FindFaceComponent(NpcActor))
				{
					KimodoStepFace->SetComponentTickEnabled(false);
					KimodoStepFace->bPauseAnims = false;
					KimodoStepFace->UpdateComponentToWorld();
					KimodoStepFace->TickAnimation(GAnimGym.ActiveFrameStepSec, false);
					KimodoStepFace->RefreshBoneTransforms();
					KimodoStepFace->UpdateChildTransforms();
				}
				if (ClipSpec.bFollowLivePelvisXY)
				{
					FrameFloorCm = ResolveSmoothedFollowFloorCm(NpcActor, InFrameIdx == 0);
				}
				PositionGymCameraForFrame(Ctx, ClipSpec, FrameFloorCm, InFrameIdx);
				return;
			}

			ConfigureSubjectAnimState(NpcActor, ClipSpec, InFrameIdx, true);

			if (USkeletalMeshComponent* BodyComp = NpcActor->BodyMesh())
			{
				// Disable automatic component tick during deterministic frame stepping so the exact
				// stepped pose stays frozen pixel-perfect while Vulkan flushes the PNG!
				BodyComp->SetComponentTickEnabled(false);
				BodyComp->bPauseAnims = false;
				BodyComp->UpdateComponentToWorld();
				// Step animation by exactly ActiveFrameStepSec (1/18 s) and refresh bone & weapon transforms.
				BodyComp->TickAnimation(GAnimGym.ActiveFrameStepSec, false);
				BodyComp->RefreshBoneTransforms();
				BodyComp->UpdateChildTransforms();
				SyncGymNpcLeftHandIK(NpcActor);

				USpaceAnimInstance* StepAnimInst = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance());
				const bool bReloadSuppressingIK = (StepAnimInst != nullptr)
					&& StepAnimInst->bPlayingReload
					&& (StepAnimInst->ReloadNormalizedTime <= 0.80f);
				// Apply second micro-eval pass so freshly updated LeftHandIKTargetWorld locks onto the newly moved grip!
				if (!ClipSpec.HeldPropId.IsNone() && !bReloadSuppressingIK)
				{
					BodyComp->TickAnimation(0.001f, false);
					BodyComp->RefreshBoneTransforms();
					BodyComp->UpdateChildTransforms();
				}

				if (StepAnimInst)
				{
					USkeletalMeshComponent* StepFaceComp = SpaceMetaHuman::FindFaceComponent(NpcActor);
					if (ClipSpec.bFacialMoodShowcase)
					{
						FSpaceFacialStateInput FacialIn;
						FSpaceNpcAnimBridgeState FaceBridge;
						EvaluateFacialShowcaseFrame(
							InFrameIdx,
							GAnimGym.ActiveFramesPerClip,
							GAnimGym.ActiveFrameStepSec,
							ClipSpec.RoleSeed,
							GAnimGym.FacialTimeOffsetSec,
							StepAnimInst->Bridge,
							FacialIn,
							FaceBridge);

						SpaceMetaHuman::UpdateFaceLodAndRigLogic(
							NpcActor,
							FaceBridge,
							0,
							FacialIn.LookYawRad,
							FacialIn.LookPitchRad,
							FacialIn.MoodWeight);

						const SpaceMetaHuman::FRigLogicCurveFrame ExprFrame = SpaceMetaHuman::EvaluateExpressiveRigLogicCurves(FacialIn);
						static const FName CurveEyeBlinkL(TEXT("CTRL_expressions_eyeBlinkL"));
						static const FName CurveJawOpen(TEXT("CTRL_expressions_jawOpen"));
						double EvalBlink = 0.0;
						double EvalJaw = 0.0;
						for (const TPair<FName, float>& CurveEntry : ExprFrame.Curves)
						{
							if (CurveEntry.Key == CurveEyeBlinkL)
							{
								EvalBlink = static_cast<double>(CurveEntry.Value);
							}
							else if (CurveEntry.Key == CurveJawOpen)
							{
								EvalJaw = static_cast<double>(CurveEntry.Value);
							}
						}
						GAnimGym.LastFacialMood = FacialIn.Mood;
						GAnimGym.LastFacialBlinkAlpha = EvalBlink;
						GAnimGym.LastFacialJawOpenAlpha = EvalJaw;
						GAnimGym.LastFacialCurveCount = ExprFrame.Curves.Num();

						if (StepFaceComp)
						{
							if (USpaceFaceAnimInstance* StepFaceAnim = Cast<USpaceFaceAnimInstance>(StepFaceComp->GetAnimInstance()))
							{
								StepFaceAnim->PersonalitySeed = ClipSpec.RoleSeed;
								StepFaceAnim->SpeechEnergy = FacialIn.SpeechEnergy;
							}
							StepFaceComp->SetComponentTickEnabled(false);
							StepFaceComp->bPauseAnims = false;
							StepFaceComp->UpdateComponentToWorld();
							StepFaceComp->TickAnimation(GAnimGym.ActiveFrameStepSec, false);
							for (const TPair<FName, float>& CurveEntry : ExprFrame.Curves)
							{
								StepFaceComp->SetMorphTarget(CurveEntry.Key, CurveEntry.Value, false);
							}
							StepFaceComp->RefreshBoneTransforms();
							StepFaceComp->UpdateChildTransforms();
						}
					}
					else
					{
						SpaceMetaHuman::UpdateFaceLodAndRigLogic(NpcActor, StepAnimInst->Bridge, 0, 0.0f, 0.0f, 1.0f);
						if (StepFaceComp)
						{
							StepFaceComp->SetComponentTickEnabled(false);
							StepFaceComp->bPauseAnims = false;
							StepFaceComp->UpdateComponentToWorld();
							StepFaceComp->TickAnimation(GAnimGym.ActiveFrameStepSec, false);
							StepFaceComp->RefreshBoneTransforms();
							StepFaceComp->UpdateChildTransforms();
						}
					}
				}
			}

			PositionGymCameraForFrame(Ctx, ClipSpec, FrameFloorCm, InFrameIdx);
		}

		static void RecordCapturedFrameTelemetry(
			const FAnimGymClipSpec& ClipSpec,
			const int32 InFrameIdx,
			const FString& FileName,
			const bool bWritten)
		{
			ASpaceNpc* NpcActor = GAnimGym.SubjectNpc.Get();
			const FVector ReferenceFloorCm = (ClipSpec.bTraversalVault || ClipSpec.bDivisionCover)
				? GAnimGym.ActiveFloorOriginCm
				: ComputeSubjectFloorForFrame(ClipSpec, InFrameIdx);
			const double PelvisZCm = MeasurePelvisHeightCm(NpcActor, ReferenceFloorCm, GAnimGym.ApronUp);
			const double HandErrCm = MeasureLeftHandGripErrorCm(NpcActor, ClipSpec);

			double LeftFootOffCm = 0.0;
			double RightFootOffCm = 0.0;
			FString MatchedClipName;
			if (NpcActor && NpcActor->BodyMesh())
			{
				if (const USpaceAnimInstance* AnimInst = Cast<USpaceAnimInstance>(NpcActor->BodyMesh()->GetAnimInstance()))
				{
					LeftFootOffCm = static_cast<double>(AnimInst->BpLeftFootOffsetCm);
					RightFootOffCm = static_cast<double>(AnimInst->BpRightFootOffsetCm);
					MatchedClipName = AnimInst->BpMotionMatchedClipName.ToString();
				}
			}

			FAnimGymFrameMetric FrameRec;
			FrameRec.FrameIndex = InFrameIdx;
			FrameRec.FileName = FileName;
			FrameRec.bOk = bWritten;
			FrameRec.TimeSec = static_cast<double>(InFrameIdx) * static_cast<double>(GAnimGym.ActiveFrameStepSec);
			FrameRec.PelvisZCm = PelvisZCm;
			FrameRec.LeftFootOffsetCm = LeftFootOffCm;
			FrameRec.RightFootOffsetCm = RightFootOffCm;
			FrameRec.LeftHandGripErrCm = HandErrCm;
			FrameRec.MotionMatchedClip = MatchedClipName;

			if (ClipSpec.bTraversalVault)
			{
				FrameRec.TraversalClip = GAnimGym.LastTraversalSnapshot.ActiveClipPath;
				const double WarpedFeetLiftCm = GAnimGym.LastTraversalSnapshot.bActive
					? FVector::DotProduct(GAnimGym.LastTraversalSnapshot.WarpedActorLocationCm - GAnimGym.ActiveFloorOriginCm, GAnimGym.ApronUp)
					: 0.0;
				GAnimGym.CurrentClipMetric.TraversalApexZCm = FMath::Max3(
					GAnimGym.CurrentClipMetric.TraversalApexZCm,
					PelvisZCm,
					WarpedFeetLiftCm);
			}
			if (ClipSpec.bDivisionCover)
			{
				const FString ActiveCoverName(CoverStateToName(GAnimGym.LastCoverSnapshot.CoverState));
				FrameRec.CoverState = ActiveCoverName;
				GAnimGym.CurrentClipMetric.CoverStatesVisited.AddUnique(ActiveCoverName);
			}
			if (ClipSpec.bFacialMoodShowcase)
			{
				const FString ActiveMoodName(SpaceMetaHuman::FacialMoodName(GAnimGym.LastFacialMood));
				FrameRec.FacialMood = ActiveMoodName;
				FrameRec.FacialBlinkAlpha = GAnimGym.LastFacialBlinkAlpha;
				FrameRec.FacialJawOpenAlpha = GAnimGym.LastFacialJawOpenAlpha;
				GAnimGym.CurrentClipMetric.FacialMoodsVisited.AddUnique(ActiveMoodName);
				GAnimGym.CurrentClipMetric.FacialCurveCount = FMath::Max(
					GAnimGym.CurrentClipMetric.FacialCurveCount,
					GAnimGym.LastFacialCurveCount);
				GAnimGym.CurrentClipMetric.FacialMaxBlinkAlpha = FMath::Max(
					GAnimGym.CurrentClipMetric.FacialMaxBlinkAlpha,
					GAnimGym.LastFacialBlinkAlpha);
				GAnimGym.CurrentClipMetric.FacialMaxJawOpenAlpha = FMath::Max(
					GAnimGym.CurrentClipMetric.FacialMaxJawOpenAlpha,
					GAnimGym.LastFacialJawOpenAlpha);
			}

			GAnimGym.CurrentClipMetric.Frames.Add(FrameRec);

			if (bWritten)
			{
				++GAnimGym.CurrentClipMetric.FramesCaptured;
				++GAnimGym.TotalFramesCaptured;
			}

			if (!GAnimGym.bClipPelvisInitialized)
			{
				GAnimGym.CurrentClipMetric.PelvisZMinCm = PelvisZCm;
				GAnimGym.CurrentClipMetric.PelvisZMaxCm = PelvisZCm;
				GAnimGym.bClipPelvisInitialized = true;
			}
			else
			{
				GAnimGym.CurrentClipMetric.PelvisZMinCm = FMath::Min(GAnimGym.CurrentClipMetric.PelvisZMinCm, PelvisZCm);
				GAnimGym.CurrentClipMetric.PelvisZMaxCm = FMath::Max(GAnimGym.CurrentClipMetric.PelvisZMaxCm, PelvisZCm);
			}

			if (FMath::Abs(LeftFootOffCm) > FMath::Abs(GAnimGym.CurrentClipMetric.LeftFootOffsetCm))
			{
				GAnimGym.CurrentClipMetric.LeftFootOffsetCm = LeftFootOffCm;
			}
			if (FMath::Abs(RightFootOffCm) > FMath::Abs(GAnimGym.CurrentClipMetric.RightFootOffsetCm))
			{
				GAnimGym.CurrentClipMetric.RightFootOffsetCm = RightFootOffCm;
			}
			GAnimGym.CurrentClipMetric.MaxAbsFootOffsetCm = FMath::Max3(
				GAnimGym.CurrentClipMetric.MaxAbsFootOffsetCm,
				FMath::Abs(LeftFootOffCm),
				FMath::Abs(RightFootOffCm));
			GAnimGym.CurrentClipMetric.LeftHandGripErrCm = FMath::Max(
				GAnimGym.CurrentClipMetric.LeftHandGripErrCm,
				HandErrCm);
		}

		static void FinalizeCurrentClipTelemetry(const FAnimGymClipSpec& ClipSpec)
		{
			GAnimGym.CurrentClipMetric.MmHitCount = FMath::Max(
				0,
				USpaceAnimInstance::GetMotionMatchHitCallCount() - GAnimGym.ClipStartMmHits);
			GAnimGym.CurrentClipMetric.MmSearchCount = FMath::Max(
				0,
				USpaceAnimInstance::GetMotionMatchSearchCallCount() - GAnimGym.ClipStartMmSearches);

			const bool bAllFramesOk = (GAnimGym.CurrentClipMetric.FramesCaptured == GAnimGym.ActiveFramesPerClip);
			const bool bCatwalkNoDropOk = (!ClipSpec.bOnOpenGrateCatwalk)
				|| (GAnimGym.CurrentClipMetric.MaxAbsFootOffsetCm <= 8.0
					&& (GAnimGym.CurrentClipMetric.PelvisZMaxCm - GAnimGym.CurrentClipMetric.PelvisZMinCm) <= 14.0);
			const bool bVaultOk = (!ClipSpec.bTraversalVault)
				|| (!GAnimGym.CurrentClipMetric.TraversalClipPath.IsEmpty()
					&& GAnimGym.CurrentClipMetric.TraversalApexZCm > 100.0);
			const bool bCoverOk = (!ClipSpec.bDivisionCover)
				|| (GAnimGym.CurrentClipMetric.CoverStatesVisited.Num() >= 3);
			const bool bFacialOk = (!ClipSpec.bFacialMoodShowcase)
				|| (GAnimGym.CurrentClipMetric.FacialMoodsVisited.Num() >= 4
					&& GAnimGym.CurrentClipMetric.FacialCurveCount >= 40);
			GAnimGym.CurrentClipMetric.bPassed = bAllFramesOk && bCatwalkNoDropOk && bVaultOk && bCoverOk && bFacialOk;

			UE_LOG(LogSpaceAnimGymShowcase, Display,
				TEXT("[anim_gym] clip %s | frames=%d/%d pelvis_z=[%.1f, %.1f]cm foot_off=(%.1f, %.1f)cm hand_err=%.1fcm mm_hits=%d passed=%d"),
				*GAnimGym.CurrentClipMetric.ClipName,
				GAnimGym.CurrentClipMetric.FramesCaptured,
				GAnimGym.CurrentClipMetric.FramesExpected,
				GAnimGym.CurrentClipMetric.PelvisZMinCm,
				GAnimGym.CurrentClipMetric.PelvisZMaxCm,
				GAnimGym.CurrentClipMetric.LeftFootOffsetCm,
				GAnimGym.CurrentClipMetric.RightFootOffsetCm,
				GAnimGym.CurrentClipMetric.LeftHandGripErrCm,
				GAnimGym.CurrentClipMetric.MmHitCount,
				GAnimGym.CurrentClipMetric.bPassed ? 1 : 0);

			GAnimGym.ClipTelemetry.Add(GAnimGym.CurrentClipMetric);
		}

		static void FinishShowcase(FSpaceKitShowcaseContext& Ctx)
		{
			GAnimGym.bDone = true;
			GAnimGym.bActive = false;
			WriteTelemetryJson(Ctx);
			Cleanup(Ctx);
			UE_LOG(LogSpaceAnimGymShowcase, Display,
				TEXT("[anim_gym] summary mode=%s clips=%d frames=%d/%d failures=%d"),
				GAnimGym.bKimodoModeActive ? TEXT("kimodo_poc") : TEXT("core"),
				GAnimGym.ClipTelemetry.Num(),
				GAnimGym.TotalFramesCaptured,
				GAnimGym.Clips.Num() * GAnimGym.ActiveFramesPerClip,
				Ctx.TestFailures);
			if (GAnimGym.bKimodoModeActive)
			{
				UE_LOG(LogTemp, Display, TEXT("[kimodo_gym] done"));
			}
			UE_LOG(LogTemp, Display, TEXT("[anim_gym] done"));
			FPlatformMisc::RequestExit(false);
		}

		static FSpaceKitShowcaseContext BuildStandaloneContext(UWorld* InWorld)
		{
			APlanetActor* FoundPlanet = nullptr;
			ACameraActor* FoundCam = nullptr;
			ASpaceShip* FoundShip = nullptr;
			ASpaceCharacter* FoundWalker = nullptr;
			ASkyLight* FoundSky = nullptr;

			if (InWorld)
			{
				if (TActorIterator<APlanetActor> It(InWorld); It) { FoundPlanet = *It; }
				if (TActorIterator<ACameraActor> It(InWorld); It) { FoundCam = *It; }
				if (TActorIterator<ASpaceShip> It(InWorld); It) { FoundShip = *It; }
				if (TActorIterator<ASpaceCharacter> It(InWorld); It) { FoundWalker = *It; }
				if (TActorIterator<ASkyLight> It(InWorld); It) { FoundSky = *It; }
			}

			GAnimGym.FallbackShotDir = ShotDirectory();
			return FSpaceKitShowcaseContext{
				InWorld,
				FoundPlanet,
				FoundCam,
				FoundShip,
				FoundWalker,
				FoundSky,
				GAnimGym.FallbackShotDir,
				GAnimGym.FallbackSunPlanetM,
				GAnimGym.FallbackViewPlanetM,
				GAnimGym.FallbackTestFailures,
				GAnimGym.bFallbackShowcaseCameraActive,
				GAnimGym.bFallbackArdenPlacesPopulated,
				GAnimGym.FallbackStreamedActors,
				FVector::ZeroVector,
				FVector::UpVector,
				FVector::ForwardVector
			};
		}
	} // namespace

	bool IsKimodoModeRequested()
	{
		if (GAnimGym.bForceKimodoMode)
		{
			return true;
		}
		if (FParse::Param(FCommandLine::Get(), TEXT("PlanetKimodoGymShowcase"))
			|| FParse::Param(FCommandLine::Get(), TEXT("KimodoAnimGymShowcase"))
			|| FParse::Param(FCommandLine::Get(), TEXT("KimodoPocShowcase")))
		{
			return true;
		}
		FString ModeArg;
		if (FParse::Value(FCommandLine::Get(), TEXT("-AnimGymMode="), ModeArg, false))
		{
			ModeArg.TrimStartAndEndInline();
			if (ModeArg.Equals(TEXT("kimodo"), ESearchCase::IgnoreCase)
				|| ModeArg.Equals(TEXT("kimodo_poc"), ESearchCase::IgnoreCase))
			{
				return true;
			}
		}
		FString EnvMode = FPlatformMisc::GetEnvironmentVariable(TEXT("SPACEGAME_ANIM_GYM_MODE"));
		EnvMode.TrimStartAndEndInline();
		if (EnvMode.Equals(TEXT("kimodo"), ESearchCase::IgnoreCase)
			|| EnvMode.Equals(TEXT("kimodo_poc"), ESearchCase::IgnoreCase))
		{
			return true;
		}
		return false;
	}

	bool IsRequested()
	{
		return FParse::Param(FCommandLine::Get(), TEXT("PlanetAnimGymShowcase"))
			|| FParse::Param(FCommandLine::Get(), TEXT("AnimGymShowcase"))
			|| IsKimodoModeRequested();
	}

	bool IsAnimGymShowcaseActive()
	{
		return GAnimGym.bActive && !GAnimGym.bDone;
	}

	FString ShotDirectory()
	{
		FString Dir;
		FParse::Value(FCommandLine::Get(), TEXT("-PlanetShotDir="), Dir, false);
		if (Dir.IsEmpty())
		{
			Dir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Screenshots/LinuxEditor"));
		}
		return Dir;
	}

	int32 ExpectedShotCount()
	{
		return IsKimodoModeRequested() ? ExpectedKimodoTotalFrames : ExpectedTotalFrames;
	}

	void Reset()
	{
		GAnimGym = FAnimGymState();
	}

	void RunAnimGymShowcase(UWorld* World)
	{
		Reset();
		FSpaceKitShowcaseContext Ctx = BuildStandaloneContext(World);
		InitializeShowcase(Ctx);
	}

	void RunKimodoAnimGymShowcase(UWorld* World)
	{
		Reset();
		GAnimGym.bForceKimodoMode = true;
		FSpaceKitShowcaseContext Ctx = BuildStandaloneContext(World);
		InitializeShowcase(Ctx);
	}

	void TickAnimGymShowcase(UWorld* World, const float DeltaSeconds)
	{
		FSpaceKitShowcaseContext Ctx = BuildStandaloneContext(World);
		Tick(Ctx, DeltaSeconds);
	}

	void Tick(FSpaceKitShowcaseContext& Ctx, const float DeltaSeconds)
	{
		if (GFrameCounter == GAnimGym.LastTickFrame)
		{
			return;
		}
		GAnimGym.LastTickFrame = GFrameCounter;

		if (GAnimGym.bDone)
		{
			return;
		}

		if (!GAnimGym.bInitialized)
		{
			InitializeShowcase(Ctx);
		}

		if (GAnimGym.bDone || !GAnimGym.Site.IsValid() || !GAnimGym.GymCamera.IsValid() || !Ctx.Planet)
		{
			FinishShowcase(Ctx);
			return;
		}

		if (GAnimGym.ClipIdx >= GAnimGym.Clips.Num())
		{
			FinishShowcase(Ctx);
			return;
		}

		const FAnimGymClipSpec& ClipSpec = GAnimGym.Clips[GAnimGym.ClipIdx];
		GAnimGym.SubClock += static_cast<double>(DeltaSeconds);

		if (GAnimGym.SubPhase == 0)
		{
			StageCurrentClip(Ctx, ClipSpec);
			GAnimGym.SubPhase = 1;
			GAnimGym.SubClock = 0.0;
			GAnimGym.QuietClock = 0.0;
			GAnimGym.VtWarmupFrames = 0;
			GAnimGym.RenderWaitFrames = 0;
			GAnimGym.bRecapturedSky = false;
			GAnimGym.bLoggedTimeout = false;
		}
		else if (GAnimGym.SubPhase == 1)
		{
			// Clip warm-up, shader/terrain/Motion-Matching settle, and Virtual Texture streaming warmup.
			ApplyGymDaylightExposure(Ctx.World, Ctx.SkyLight);
			ASpaceNpc* ActiveNpc = GAnimGym.SubjectNpc.Get();
			if (ActiveNpc)
			{
				if (ClipSpec.bKimodoDirectSequence && GAnimGym.bActiveClipKimodoLoaded)
				{
					if (USkeletalMeshComponent* SettleKimodoBody = ActiveNpc->BodyMesh())
					{
						SettleKimodoBody->SetPosition(0.0f, false);
						SettleKimodoBody->TickAnimation(0.0f, false);
						SettleKimodoBody->RefreshBoneTransforms();
						SettleKimodoBody->UpdateChildTransforms();
					}
					if (USkeletalMeshComponent* SettleKimodoFace = SpaceMetaHuman::FindFaceComponent(ActiveNpc))
					{
						SettleKimodoFace->UpdateComponentToWorld();
						SettleKimodoFace->RefreshBoneTransforms();
						SettleKimodoFace->UpdateChildTransforms();
					}
				}
				else
				{
					ConfigureSubjectAnimState(ActiveNpc, ClipSpec, 0, false);
					SyncGymNpcLeftHandIK(ActiveNpc);
				}
			}
			const FVector WarmupCamFloorCm = (ClipSpec.bFollowLivePelvisXY && ActiveNpc)
				? ResolveSmoothedFollowFloorCm(ActiveNpc, true)
				: ComputeSubjectFloorForFrame(ClipSpec, 0);
			PositionGymCameraForFrame(Ctx, ClipSpec, WarmupCamFloorCm, 0);

			if (!GAnimGym.bRecapturedSky && GAnimGym.SubClock >= 0.5 && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->RecaptureSky();
				GAnimGym.bRecapturedSky = true;
			}

			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			const double AssetCompileCapSec = ClipSpec.bKimodoDirectSequence ? 45.0 : 25.0;
			if (GAnimGym.SubClock < AssetCompileCapSec)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const double MinSettleSec = (GAnimGym.ClipIdx == 0)
				? 2.0
				: (ClipSpec.bKimodoDirectSequence ? 1.5 : 0.7);
			const bool bReady = GAnimGym.SubClock >= MinSettleSec
				&& !bCompiling
				&& Ctx.Planet->IsSettled()
				&& Ctx.Planet->NumChunks() > 20;

			if (bReady)
			{
				// Cap per-tick contribution to 0.1 s in Kimodo mode so a single hitch frame cannot skip
				// the 1.5-second Virtual Texture streaming warmup needed for MetaHuman face VTs (T_Head_BC_VT).
				const double WarmupStepSec = ClipSpec.bKimodoDirectSequence
					? FMath::Min(static_cast<double>(DeltaSeconds), 0.1)
					: static_cast<double>(DeltaSeconds);
				GAnimGym.QuietClock += WarmupStepSec;
				++GAnimGym.VtWarmupFrames;
			}
			else
			{
				GAnimGym.QuietClock = 0.0;
				GAnimGym.VtWarmupFrames = 0;
			}

			const bool bTimedOut = GAnimGym.SubClock > 90.0;
			if (bTimedOut && !GAnimGym.bLoggedTimeout)
			{
				GAnimGym.bLoggedTimeout = true;
				UE_LOG(LogSpaceAnimGymShowcase, Warning,
					TEXT("[anim_gym] %s: settle cap reached after %.0f s (chunks=%d settled=%d)"),
					*ClipSpec.ClipName,
					GAnimGym.SubClock,
					Ctx.Planet->NumChunks(),
					Ctx.Planet->IsSettled() ? 1 : 0);
			}

			const double TargetQuietSec = ClipSpec.bKimodoDirectSequence
				? 1.5
				: ((GAnimGym.ClipIdx == 0) ? 1.2 : 0.35);
			const int32 MinWarmupFrames = ClipSpec.bKimodoDirectSequence ? 18 : 0;
			if ((GAnimGym.QuietClock >= TargetQuietSec && GAnimGym.VtWarmupFrames >= MinWarmupFrames) || bTimedOut)
			{
				// Step immediately into frame 0 of the deterministic motion strip!
				GAnimGym.FrameIdx = 0;
				StepSubjectForFrame(Ctx, ClipSpec, GAnimGym.FrameIdx);
				GAnimGym.SubPhase = 2;
				GAnimGym.SubClock = 0.0;
				GAnimGym.RenderWaitFrames = 0;
			}
		}
		else if (GAnimGym.SubPhase == 2)
		{
			// Allow 2 rendered frames after deterministic pose step so skinning + weapon transforms + GI settle cleanly.
			++GAnimGym.RenderWaitFrames;
			if (GAnimGym.RenderWaitFrames >= 2)
			{
				const FString OutDir = Ctx.ShotDir.IsEmpty() ? ShotDirectory() : Ctx.ShotDir;
				const FString FrameFileName = FString::Printf(TEXT("anim_gym_%s_f%02d.png"), *ClipSpec.ClipName, GAnimGym.FrameIdx);
				GAnimGym.PendingPath = OutDir / FrameFileName;
				IFileManager::Get().MakeDirectory(*OutDir, true);
				IFileManager::Get().Delete(*GAnimGym.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GAnimGym.PendingPath, false, false);
				GAnimGym.SubPhase = 3;
				GAnimGym.SubClock = 0.0;
			}
		}
		else if (GAnimGym.SubPhase == 3)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GAnimGym.PendingPath) > 0;
			if (!bWritten && GAnimGym.SubClock < 15.0)
			{
				return;
			}

			const FString FrameFileName = FString::Printf(TEXT("anim_gym_%s_f%02d.png"), *ClipSpec.ClipName, GAnimGym.FrameIdx);
			if (!bWritten)
			{
				++Ctx.TestFailures;
			}
			RecordCapturedFrameTelemetry(ClipSpec, GAnimGym.FrameIdx, FrameFileName, bWritten);

			++GAnimGym.FrameIdx;
			if (GAnimGym.FrameIdx < GAnimGym.ActiveFramesPerClip)
			{
				StepSubjectForFrame(Ctx, ClipSpec, GAnimGym.FrameIdx);
				GAnimGym.SubPhase = 2;
				GAnimGym.SubClock = 0.0;
				GAnimGym.RenderWaitFrames = 0;
			}
			else
			{
				FinalizeCurrentClipTelemetry(ClipSpec);
				++GAnimGym.ClipIdx;
				GAnimGym.SubPhase = 0;
				GAnimGym.SubClock = 0.0;
			}
		}
	}

	namespace
	{
		FAutoConsoleCommandWithWorldAndArgs GSpaceAnimGymCaptureCmd(
			TEXT("Space.AnimGymCapture"),
			TEXT("Starts the MetaHuman Animation Gym showcase. Pass 'kimodo' or 'kimodo_poc' for the 5-clip NVIDIA Kimodo PoC mode."),
			FConsoleCommandWithWorldAndArgsDelegate::CreateLambda([](const TArray<FString>& CmdArgs, UWorld* CmdWorld)
			{
				bool bWantKimodo = false;
				for (const FString& ArgItem : CmdArgs)
				{
					if (ArgItem.Equals(TEXT("kimodo"), ESearchCase::IgnoreCase)
						|| ArgItem.Equals(TEXT("kimodo_poc"), ESearchCase::IgnoreCase))
					{
						bWantKimodo = true;
						break;
					}
				}
				if (bWantKimodo)
				{
					RunKimodoAnimGymShowcase(CmdWorld);
				}
				else
				{
					RunAnimGymShowcase(CmdWorld);
				}
			}));

		FAutoConsoleCommandWithWorld GSpaceKimodoAnimGymCaptureCmd(
			TEXT("Space.KimodoAnimGymCapture"),
			TEXT("Starts the 5-clip NVIDIA Kimodo PoC MetaHuman Animation Gym showcase (36 frames @ 18 FPS per clip)."),
			FConsoleCommandWithWorldDelegate::CreateLambda([](UWorld* CmdWorld)
			{
				RunKimodoAnimGymShowcase(CmdWorld);
			}));
	} // namespace
} // namespace SpaceAnimGymShowcase
