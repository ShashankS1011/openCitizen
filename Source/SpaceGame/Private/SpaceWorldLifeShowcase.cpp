// Live UE 5.8.4 Universe World-Life MetaHuman & AI Ship Traffic Showcase (-PlanetWorldLifeShowcase).
// Seam C standalone translation unit — captures 8 live Vulkan SM6 shots (`world_life_1.png` .. `world_life_8.png`),
// writes `world_life_report.json` (in ShotDir + Saved/Reports/) with full camera/sun/frustum/LOS telemetry,
// and emits sentinel `[world_life] done`.

#include "SpaceWorldLifeShowcase.h"

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "ChaosClothAsset/ClothComponent.h"
#include "CollisionQueryParams.h"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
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
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceCityInteriors.h"
#include "SpaceDiegeticScreen.h"
#include "SpaceFactions.h"
#include "SpaceGameMode.h"
#include "SpaceMetaHuman.h"
#include "SpaceNpcSchedule.h"
#include "SpaceShip.h"
#include "SpaceShipErgonomicAnim.h"
#include "SpaceShipSystems.h"
#include "SpaceSite.h"
#include "SpaceSky.h"
#include "SpaceSmartObjectRegistry.h"
#include "SpaceSystem.h"
#include "SpaceTraffic.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceWorldLifeShowcase, Display, All);

namespace SpaceWorldLifeShowcase
{
	namespace
	{
		constexpr int32 WorldLifeShotTotal = 8;
		constexpr int32 NpcAlignShotTotal = 6;
		constexpr float PhysicalDaylightSunLux = 100000.0f;

		static bool IsNpcAlignmentShowcaseRequested()
		{
			return FParse::Param(FCommandLine::Get(), TEXT("NpcAlignmentShowcase"))
				|| FParse::Param(FCommandLine::Get(), TEXT("PlanetNpcAlignmentShowcase"));
		}

		static const TCHAR* GAlignShotFiles[NpcAlignShotTotal] = {
			TEXT("npc_align_1.png"),
			TEXT("npc_align_2.png"),
			TEXT("npc_align_3.png"),
			TEXT("npc_align_4.png"),
			TEXT("npc_align_5.png"),
			TEXT("npc_align_6.png"),
		};

		static const TCHAR* GAlignShotLabels[NpcAlignShotTotal] = {
			TEXT("1. Seated at Diner Booth & Table (mkf_padded_booth_table_4m)"),
			TEXT("2. Seated at Cafe / Dining Chair & Table (mkhs_executive_conference_table_5m)"),
			TEXT("3. Seated on Barstool at Cantina Bar (fs_int_bar_counter_4m)"),
			TEXT("4. Working Behind Bar / Vendor Counter (mkhs_upscale_cocktail_bar_4m + fs_market_stall_4m)"),
			TEXT("5. Seated on Outdoor Street / Park Bench (mkf_civic_planter_bench_4m)"),
			TEXT("6. Walking & Standing Outfits Lineup (Single Slim Archetype m_med_nrw)"),
		};

		static const TCHAR* GShotFiles[WorldLifeShotTotal] = {
			TEXT("world_life_1.png"),
			TEXT("world_life_2.png"),
			TEXT("world_life_3.png"),
			TEXT("world_life_4.png"),
			TEXT("world_life_5.png"),
			TEXT("world_life_6.png"),
			TEXT("world_life_7.png"),
			TEXT("world_life_8.png"),
		};

		static const TCHAR* GShotLabels[WorldLifeShotTotal] = {
			TEXT("Port Meridian Civic Plaza & Street Crowd (Naval Officer + 3D-Haired MetaHumans)"),
			TEXT("Port Meridian Underworld / Commercial Street (Smuggler + Vendor + Crate Hauler)"),
			TEXT("Port Meridian Enterable Diner / Cafe Interior (Seated Booth Patrons + Server)"),
			TEXT("Mos Karran Desert Bazaar Street (Desert-Palette MetaHumans Under Canopies)"),
			TEXT("Mos Karran Cantina Interior (Floor-Cushion Tea Drinkers + Bartender)"),
			TEXT("Arden Outpost Courtyard & Workbench (Guards + Workbench Mechanic + Docked Ship)"),
			TEXT("Live Ship Cockpit & Crew Interior (Wyvern V7 Pilot on HOTAS + Co-Pilot/Engineer)"),
			TEXT("Live Moving AI Ship Traffic Over Port Meridian / Spaceport (Multi-Ship Traffic + Pilots)"),
		};

		enum class EWorldLifeShotId : uint8
		{
			MeridianCivicPlaza = 0,
			MeridianCommercialStreet,
			MeridianDinerInterior,
			MosKarranBazaarStreet,
			MosKarranCantinaInterior,
			ArdenOutpostCourtyard,
			ShipCockpitAndCrew,
			LiveAiTrafficOverMeridian,
			AlignDinerBooth,
			AlignCafeChairTable,
			AlignBarstoolCantina,
			AlignBehindBarCounter,
			AlignStreetBench,
			AlignWalkStandOutfits,
		};

		struct FWorldLifeShotSpec
		{
			EWorldLifeShotId Id = EWorldLifeShotId::MeridianCivicPlaza;
			FString FileName;
			FString Label;
			float FovDeg = 52.0f;
			float TargetEV100 = 11.4f;
			double SunElevDeg = 38.0;
			double SunAzimuthOffsetDeg = -124.0;
			bool bIndoorShot = false;
		};

		struct FWorldLifeShotMetric
		{
			FString FileName;
			FString Label;
			bool bOk = false;
			int32 VisibleMetaHumans = 0;
			int32 StreamedInteriorNpcs = 0;
			int32 MovingTrafficShips = 0;
			int32 MovingTrafficPilots = 0;
			int32 MetaHumansInFrustum70Deg = 0;
			int32 MetaHumansLosVisible = 0;
			int32 AuditedNpcs = 0;
			int32 FloatingNpcs = 0;
			int32 WallClipNpcs = 0;
			int32 OutfitDropoutNpcs = 0;
			double SunElevAboveSiteDeg = 0.0;
			double SunIntensityLux = 0.0;
			double TargetEV100 = 11.4;
			FVector CamEyeCm = FVector::ZeroVector;
			FVector CamTargetCm = FVector::ZeroVector;
			bool bHasNavalOfficer = false;
			bool bHasSmuggler = false;
			double Fps = 0.0;
			double AvgMs = 0.0;
		};

		struct FResolvedInteriorRoom
		{
			bool bValid = false;
			int32 BuildingIndex = INDEX_NONE;
			FString BuildingId;
			FString Archetype;
			FString RoomRole;
			FVector RoomCenterWorldCm = FVector::ZeroVector;
			FVector RoomFloorWorldCm = FVector::ZeroVector;
			FVector RoomFwdWorld = FVector::ForwardVector;
			FVector RoomRightWorld = FVector::RightVector;
			FVector RoomSizeM = FVector(8.0, 6.0, 3.2);
			TArray<TPair<FVector, FVector>> CandidateEyeTargetWorldCm;
		};

		struct FPendingShipCrewBinding
		{
			TWeakObjectPtr<ASpaceNpc> Npc;
			int32 StationIndex = 0;
			FVector DeckFloorCm = FVector::ZeroVector;
			double TargetEyeHeightCm = 130.0;
			bool bEyeAligned = false;
		};

		struct FPendingCushionAlign
		{
			TWeakObjectPtr<ASpaceNpc> Npc;
			FVector FloorSurfaceCm = FVector::ZeroVector;
			double CushionTopCm = 14.0;
			bool bDone = false;
		};

		struct FWorldLifeState
		{
			bool bInitialized = false;
			bool bDone = false;
			bool bCleanedUp = false;
			uint64 LastTickFrame = MAX_uint64;

			TArray<FWorldLifeShotSpec> Shots;
			TArray<FWorldLifeShotMetric> Metrics;
			int32 ShotIdx = 0;
			int32 SubPhase = 0; // 0 = stage, 1 = settle/animate, 2 = await screenshot
			double SubClock = 0.0;
			double QuietClock = 0.0;
			bool bRecapturedSky = false;
			bool bLoggedTimeout = false;
			int32 ShotsCaptured = 0;
			FString PendingPath;

			double FrameSum = 0.0;
			int32 FrameCount = 0;

			// Cached built sites (reused cleanly across shots)
			TWeakObjectPtr<APlanetActor> KharisPlanet;
			TWeakObjectPtr<APlanetActor> ActivePlanet;
			TWeakObjectPtr<ASpaceSite> MeridianSite;
			TWeakObjectPtr<ASpaceSite> MosKarranSite;
			TWeakObjectPtr<ASpaceSite> OutpostSite;

			// Transient per-shot staged actors (cleaned up between shots)
			TArray<TWeakObjectPtr<ASpaceNpc>> StagedNpcs;
			TArray<TWeakObjectPtr<AActor>> StagedStaticActors;
			TArray<TWeakObjectPtr<ASpaceVisitor>> StagedTraffic;
			TArray<FPendingShipCrewBinding> PendingCrewBindings;
			TArray<FPendingCushionAlign> PendingCushionAligns;
			TWeakObjectPtr<ASpaceShip> StagedShip;
			TWeakObjectPtr<UPointLightComponent> ShotFillLight;

			// Single-archetype alignment showcase studio state (-NpcAlignmentShowcase)
			FSpaceSmartObjectRegistry AlignRegistry;
			bool bAlignRegistryLoaded = false;
			FVector AlignSlabTopCm = FVector::ZeroVector;

			// Active camera & sun state for current shot
			FVector CamEyeCm = FVector::ZeroVector;
			FVector CamTargetCm = FVector::ZeroVector;
			FVector CamUp = FVector::UpVector;
			FVector SunBasisFwd = FVector::ForwardVector;
			FVector SunBasisUp = FVector::UpVector;
			double LastSunElevDeg = 0.0;
			double LastSunLux = 0.0;

			// Saved exposure/sky state
			bool bSavedExposure = false;
			bool bSavedOverrideMinEV = false;
			bool bSavedOverrideMaxEV = false;
			float SavedMinEV = 12.6f;
			float SavedMaxEV = 14.0f;
			bool bSavedSkyIntensity = false;
			float SavedSkyIntensity = 1.0f;

			// Current shot verification counters
			int32 CurVisibleMetaHumans = 0;
			int32 CurStreamedInteriorNpcs = 0;
			int32 CurMovingTrafficShips = 0;
			int32 CurMovingTrafficPilots = 0;
			bool bCurHasNavalOfficer = false;
			bool bCurHasSmuggler = false;
		};

		FWorldLifeState GState;

		static bool FindGentleGround(
			const planet::TerrainModel& Terrain,
			const uint64 Salt,
			planet::Vec3d& OutDir,
			planet::Vec3d& OutNorth)
		{
			uint64 Rng = (0x501A7E21ull ^ Salt) ^ static_cast<uint64>(Terrain.params().seed);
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
				if (Sample.underWater() || Sample.heightM < 25.0 || Sample.heightM > 450.0)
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

		static void ApplyExposureAndSky(UWorld* InWorld, ASkyLight* InSkyLight, const float TargetEV100, const bool bIndoor)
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
						Vol->Settings.AutoExposureMinBrightness = TargetEV100;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = true;
						Vol->Settings.AutoExposureMaxBrightness = TargetEV100;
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
						GState.bSavedSkyIntensity = true;
					}
					SkyComp->SetRealTimeCapture(true);
					SkyComp->SetIntensity(bIndoor ? 1.15f : 1.70f);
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
				}
				GState.bSavedSkyIntensity = false;
			}
		}

		/**
		 * Positions the sun at exact elevation +SunElevDeg above BasisUp (matching SpacePlayerShowcase.cpp),
		 * preserves physical 100,000 lux sunlight intensity on ADirectionalLight (NEVER 10 lux!),
		 * and records exact live sun elevation & intensity for telemetry verification.
		 */
		static void UpdateDirectionalSun(
			FSpaceKitShowcaseContext& Ctx,
			const FVector& OriginCm,
			const FVector& BasisFwd,
			const FVector& BasisUp,
			const double SunElevDeg,
			const double AzimuthDeg,
			const bool bDesertPalette)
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
				const planet::Vec3d Pole = FMath::Abs(UpPlanet.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
				FlatFwd = planet::normalized(planet::cross(UpPlanet, planet::normalized(planet::cross(Pole, UpPlanet))));
			}
			else
			{
				FlatFwd = planet::normalized(FlatFwd);
			}
			const planet::Vec3d RightPlanet = planet::normalized(planet::cross(FlatFwd, UpPlanet));

			const double AzRad = FMath::DegreesToRadians(AzimuthDeg);
			const double ElRad = FMath::DegreesToRadians(SunElevDeg);
			const planet::Vec3d SunHoriz = planet::normalized(FlatFwd * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
			const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));

			// Exact SpacePlayerShowcase formula so SpaceGameMode + ASpaceSky keep atmosphere & sun disc aligned!
			Ctx.SunPlanetM = PlanetUnreal::ToPlanetPosition(OriginCm) + ToSun * ASpaceSky::SunDistanceM;

			const FVector SunDirWorld = PlanetUnreal::Direction(ToSun).GetSafeNormal();
			GState.LastSunElevDeg = FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(FVector::DotProduct(SunDirWorld, SafeUp), -1.0, 1.0)));

			if (Ctx.World)
			{
				const FRotator LightRot = (-SunDirWorld).Rotation();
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
					// Skip SpaceGameMode's secondary space-bounce Fill light (CastShadows == false, AtmosphereSunLight == false).
					if (!LightComp->CastShadows && !LightComp->IsUsedAsAtmosphereSunLight())
					{
						continue;
					}
					SunActor->SetActorRotation(LightRot);
					LightComp->SetAtmosphereSunLight(true);
					LightComp->bPerPixelAtmosphereTransmittance = true;
					LightComp->SetIntensity(PhysicalDaylightSunLux);
					LightComp->SetLightColor(bDesertPalette
						? FLinearColor(1.0f, 0.92f, 0.78f)
						: FLinearColor(1.0f, 0.95f, 0.87f));
					LightComp->MarkRenderStateDirty();
					GState.LastSunLux = static_cast<double>(LightComp->Intensity);
					break;
				}
			}
		}

		static void DestroyShotTransients()
		{
			for (const TWeakObjectPtr<ASpaceNpc>& WeakNpc : GState.StagedNpcs)
			{
				if (ASpaceNpc* Npc = WeakNpc.Get())
				{
					Npc->ReleaseActiveSmartClaim();
					Npc->Destroy();
				}
			}
			GState.StagedNpcs.Reset();
			GState.PendingCrewBindings.Reset();
			GState.PendingCushionAligns.Reset();

			for (const TWeakObjectPtr<AActor>& WeakProp : GState.StagedStaticActors)
			{
				if (AActor* PropActor = WeakProp.Get())
				{
					PropActor->Destroy();
				}
			}
			GState.StagedStaticActors.Reset();
			GState.AlignRegistry.ClearLiveInstances();

			for (const TWeakObjectPtr<ASpaceVisitor>& WeakVis : GState.StagedTraffic)
			{
				if (ASpaceVisitor* Vis = WeakVis.Get())
				{
					Vis->Destroy();
				}
			}
			GState.StagedTraffic.Reset();

			if (ASpaceShip* OldShip = GState.StagedShip.Get())
			{
				OldShip->Destroy();
			}
			GState.StagedShip = nullptr;

			if (UPointLightComponent* OldFill = GState.ShotFillLight.Get())
			{
				OldFill->DestroyComponent();
			}
			GState.ShotFillLight = nullptr;
		}

		static void SetActiveSiteVisible(ASpaceSite* ActiveSite)
		{
			for (ASpaceSite* Candidate : {GState.MeridianSite.Get(), GState.MosKarranSite.Get(), GState.OutpostSite.Get()})
			{
				if (IsValid(Candidate))
				{
					Candidate->SetShown(Candidate == ActiveSite);
				}
			}
		}

		static ASpaceSite* EnsureSiteBuilt(
			FSpaceKitShowcaseContext& Ctx,
			APlanetActor* HostPlanet,
			TWeakObjectPtr<ASpaceSite>& CacheSlot,
			const FString& AssetId,
			const FString& ManifestSlug,
			const int32 PlaceId,
			const FString& Title,
			const uint64 Salt)
		{
			if (ASpaceSite* Existing = CacheSlot.Get(); IsValid(Existing))
			{
				return Existing;
			}
			if (!Ctx.World || !HostPlanet)
			{
				return nullptr;
			}

			planet::Vec3d SiteDir{1.0, 0.0, 0.0};
			planet::Vec3d SiteNorth{0.0, 0.0, 1.0};
			if (!FindGentleGround(HostPlanet->Terrain(), Salt, SiteDir, SiteNorth))
			{
				const FVector SafeUp = Ctx.AnchorUp.IsNearlyZero() ? FVector::UpVector : Ctx.AnchorUp.GetSafeNormal();
				const FVector SafeNorth = Ctx.AnchorNorth.IsNearlyZero() ? FVector::ForwardVector : Ctx.AnchorNorth.GetSafeNormal();
				SiteDir = planet::normalized(planet::Vec3d(SafeUp.X, -SafeUp.Y, SafeUp.Z));
				SiteNorth = planet::normalized(planet::Vec3d(SafeNorth.X, -SafeNorth.Y, SafeNorth.Z));
			}

			TArray<planet::TerrainModel::SitePadPatch> MicroPatches;
			double OuterBoundR = 520.0;
			ASpaceSite::BuildMicroGradePatchesFromReport(AssetId, MicroPatches, OuterBoundR, 14.0);
			const double SiteAltM = !MicroPatches.IsEmpty()
				? HostPlanet->AddMicroGradedSite(SiteDir, SiteNorth, OuterBoundR, MicroPatches)
				: (HostPlanet->Terrain().heightAt(SiteDir) + 4.0);

			const double PlanetRadiusM = HostPlanet->Terrain().radiusM();
			const FVector SitePosCm = HostPlanet->FromPlanetM(SiteDir * (PlanetRadiusM + SiteAltM));
			const FRotator SiteRot = FRotationMatrix::MakeFromZX(
				PlanetUnreal::Direction(SiteDir),
				PlanetUnreal::Direction(SiteNorth)).Rotator();

			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* Site = Ctx.World->SpawnActor<ASpaceSite>(SitePosCm, SiteRot, SpawnParams);
			if (!Site || !Site->Build(AssetId, PlaceId, Title))
			{
				if (Site)
				{
					Site->Destroy();
				}
				return nullptr;
			}
			Site->RegisterPlanetClearings(HostPlanet);
			if (!ManifestSlug.IsEmpty())
			{
				Site->LoadCityInteriorManifest(ManifestSlug, Site->IsModularV2());
				Site->ConfigureCityInteriorStreaming(48.0, 72.0, 6);
			}
			Site->SetSiteTimeOfDayHours(15.5);
			Site->Populate(static_cast<uint32>(Salt & 0xFFFFu), nullptr);
			CacheSlot = Site;
			Ctx.ArdenStreamedActors.Add(Site);
			return Site;
		}

		static bool TryFindSafeFloorAtColumn(
			UWorld* World,
			const FVector& GuessCm,
			const FVector& Up,
			const double UpProbeCm,
			const double DownProbeCm,
			const FCollisionQueryParams& Params,
			FVector& OutFloorCm,
			const bool bRequireClearCapsule)
		{
			const FVector SafeUp = Up.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			FVector TanA = FVector::CrossProduct(SafeUp, FVector::ForwardVector);
			if (TanA.SizeSquared() < 0.01)
			{
				TanA = FVector::CrossProduct(SafeUp, FVector::RightVector);
			}
			TanA.Normalize();
			const FVector TanB = FVector::CrossProduct(SafeUp, TanA).GetSafeNormal();
			const FQuat StandQuat = FRotationMatrix::MakeFromZ(SafeUp).ToQuat();
			const FCollisionShape StandCapsule = FCollisionShape::MakeCapsule(22.f, 64.f);

			TArray<FHitResult> Hits;
			const FVector Start = GuessCm + SafeUp * UpProbeCm;
			const FVector End = GuessCm - SafeUp * DownProbeCm;
			if (!World->LineTraceMultiByChannel(Hits, Start, End, ECC_Visibility, Params))
			{
				return false;
			}

			const auto HasFootSupport = [&](const FVector& CandFloor) -> bool
			{
				static const double Offs[4][2] = {{16.0, 0.0}, {-16.0, 0.0}, {0.0, 16.0}, {0.0, -16.0}};
				int32 Supported = 0;
				for (int32 i = 0; i < 4; ++i)
				{
					const FVector ProbeBase = CandFloor + TanA * Offs[i][0] + TanB * Offs[i][1];
					FHitResult FHit;
					if (World->LineTraceSingleByChannel(
						FHit, ProbeBase + SafeUp * 26.0, ProbeBase - SafeUp * 28.0, ECC_Visibility, Params))
					{
						if (FMath::Abs(FVector::DotProduct(FHit.ImpactPoint - CandFloor, SafeUp)) <= 16.0
							&& FVector::DotProduct(FHit.ImpactNormal, SafeUp) >= 0.65)
						{
							++Supported;
						}
					}
				}
				return Supported >= 3;
			};

			bool bFound = false;
			double BestScore = 1.0e30;
			FVector BestFloor = GuessCm;
			for (const FHitResult& Hit : Hits)
			{
				if (!Hit.bBlockingHit || FVector::DotProduct(Hit.ImpactNormal, SafeUp) < 0.72)
				{
					continue;
				}
				const double DeltaZ = FVector::DotProduct(Hit.ImpactPoint - GuessCm, SafeUp);
				// Never snap high upward onto a railing, planter top, or counter canopy!
				if (DeltaZ > 60.0 || DeltaZ < -DownProbeCm)
				{
					continue;
				}
				if (!HasFootSupport(Hit.ImpactPoint))
				{
					continue;
				}
				if (bRequireClearCapsule && World->OverlapBlockingTestByChannel(
					Hit.ImpactPoint + SafeUp * 94.0, StandQuat, ECC_Visibility, StandCapsule, Params))
				{
					continue;
				}
				const double Score = FMath::Abs(DeltaZ) + (DeltaZ > 30.0 ? (DeltaZ - 30.0) * 3.0 : 0.0);
				if (Score < BestScore)
				{
					BestScore = Score;
					BestFloor = Hit.ImpactPoint;
					bFound = true;
				}
			}
			if (bFound)
			{
				OutFloorCm = BestFloor;
			}
			return bFound;
		}

		static FVector SnapFloorPoint(UWorld* World, const FVector& GuessCm, const FVector& Up, const double UpProbeCm = 240.0, const double DownProbeCm = 320.0)
		{
			if (!World)
			{
				return GuessCm;
			}
			const FVector SafeUp = Up.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			FCollisionQueryParams Params(SCENE_QUERY_STAT(WorldLifeFloorSnap), false);
			for (TActorIterator<ASpaceNpc> It(World); It; ++It)
			{
				Params.AddIgnoredActor(*It);
			}
			for (TActorIterator<ASpaceCharacter> It(World); It; ++It)
			{
				Params.AddIgnoredActor(*It);
			}

			// 1. Exact column with full walkable footprint + standing capsule clearance
			FVector SafeFloor = GuessCm;
			if (TryFindSafeFloorAtColumn(World, GuessCm, SafeUp, UpProbeCm, DownProbeCm, Params, SafeFloor, /*bRequireClearCapsule=*/true))
			{
				return SafeFloor;
			}

			// 2. Spiral horizontal nudge (45..135 cm) off bollards, railings, planter walls, or counters
			FVector TanA = FVector::CrossProduct(SafeUp, FVector::ForwardVector);
			if (TanA.SizeSquared() < 0.01)
			{
				TanA = FVector::CrossProduct(SafeUp, FVector::RightVector);
			}
			TanA.Normalize();
			const FVector TanB = FVector::CrossProduct(SafeUp, TanA).GetSafeNormal();
			static const double Radii[] = {45.0, 90.0, 135.0};
			for (const double Radius : Radii)
			{
				for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
				{
					const double Angle = (UE_TWO_PI * DirIdx) / 8.0;
					const FVector Candidate = GuessCm + (TanA * FMath::Cos(Angle) + TanB * FMath::Sin(Angle)) * Radius;
					if (TryFindSafeFloorAtColumn(World, Candidate, SafeUp, UpProbeCm, DownProbeCm, Params, SafeFloor, /*bRequireClearCapsule=*/true))
					{
						return SafeFloor;
					}
				}
			}

			// 3. Fallback: walkable footprint without capsule clearance (tight doorway/alcove)
			if (TryFindSafeFloorAtColumn(World, GuessCm, SafeUp, UpProbeCm, DownProbeCm, Params, SafeFloor, /*bRequireClearCapsule=*/false))
			{
				return SafeFloor;
			}
			return GuessCm;
		}

		static void AlignSeatedShipCrewToEyeHeight(
			ASpaceNpc* NpcActor,
			const FVector& DeckFloorCm,
			const double TargetEyeHeightCm,
			const FVector& ShipUp)
		{
			if (!NpcActor)
			{
				return;
			}
			USkeletalMeshComponent* BodyComp = NpcActor->BodyMesh();
			if (!BodyComp || !BodyComp->GetSkeletalMeshAsset())
			{
				return;
			}
			const FVector SafeUp = ShipUp.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			BodyComp->UpdateComponentToWorld();
			BodyComp->TickAnimation(0.05f, false);
			BodyComp->RefreshBoneTransforms();

			static const FName HeadBone(TEXT("head"));
			if (BodyComp->GetBoneIndex(HeadBone) == INDEX_NONE)
			{
				return;
			}
			const double HeadH = FVector::DotProduct(BodyComp->GetSocketLocation(HeadBone) - DeckFloorCm, SafeUp);
			if (!FMath::IsFinite(HeadH))
			{
				return;
			}
			const double CurrentEyeH = HeadH + 6.0;
			const double ShiftCm = FMath::Clamp(TargetEyeHeightCm - CurrentEyeH, -24.0, 24.0);
			if (FMath::Abs(ShiftCm) > 0.25)
			{
				NpcActor->AddActorWorldOffset(SafeUp * ShiftCm, false, nullptr, ETeleportType::TeleportPhysics);
				BodyComp->UpdateComponentToWorld();
				BodyComp->TickAnimation(0.016f, false);
				BodyComp->RefreshBoneTransforms();
			}
		}

		static bool AlignSeatedCushionToFloor(
			ASpaceNpc* NpcActor,
			const FVector& FloorSurfaceCm,
			const double CushionTopCm,
			const FVector& PlanetUp)
		{
			if (!NpcActor)
			{
				return false;
			}
			USkeletalMeshComponent* BodyComp = NpcActor->BodyMesh();
			if (!BodyComp || !BodyComp->GetSkeletalMeshAsset())
			{
				return false;
			}
			const FVector SafeUp = PlanetUp.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			BodyComp->UpdateComponentToWorld();
			BodyComp->TickAnimation(0.05f, false);
			BodyComp->RefreshBoneTransforms();

			static const FName PelvisBone(TEXT("pelvis"));
			if (BodyComp->GetBoneIndex(PelvisBone) == INDEX_NONE)
			{
				return false;
			}
			const double PelvisH = FVector::DotProduct(BodyComp->GetSocketLocation(PelvisBone) - FloorSurfaceCm, SafeUp);
			if (!FMath::IsFinite(PelvisH) || PelvisH > 72.0)
			{
				return false;
			}
			const double TargetPelvisH = CushionTopCm + 12.0;
			const double ShiftCm = FMath::Clamp(TargetPelvisH - PelvisH, -28.0, 15.0);
			if (FMath::Abs(ShiftCm) > 0.25)
			{
				NpcActor->AddActorWorldOffset(SafeUp * ShiftCm, false, nullptr, ETeleportType::TeleportPhysics);
				BodyComp->UpdateComponentToWorld();
				BodyComp->TickAnimation(0.016f, false);
				BodyComp->RefreshBoneTransforms();
			}
			return true;
		}

		/**
		 * Reuses SpaceShipSystemsShowcase::SpawnSeatedBridgeCrew's exact calibrated V7 ship seating setup:
		 * +0.14 m forward bolster clearance, ASpaceShip::SyncSeatedCrewAnimBridge(), SeatPelvisOffsetZ = 10 cm,
		 * HOTAS/console Hand IK, and synchronous 130 cm seated eye-height alignment (zero headrest/backrest clip!).
		 */
		static ASpaceNpc* SpawnSeatedShipCrewMember(
			UWorld* World,
			const ASpaceShip* ShipPtr,
			const FString& RoleKey,
			const uint32 Seed,
			const int32 StationIndex,
			const FVector& SeatFloorShipM,
			const FVector& SeatFacingShip,
			const FVector& ViewerWorldCm)
		{
			if (!World || !ShipPtr)
			{
				return nullptr;
			}
			const FVector ShipUp = ShipPtr->GetActorUpVector().GetSafeNormal();
			const FVector FacingShipNorm = SeatFacingShip.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			const FVector CalibratedSeatShipM = SeatFloorShipM + FacingShipNorm * 0.14;
			const FVector FloorCm = ShipPtr->FromShipM(CalibratedSeatShipM);
			const FVector FacingWorld = ShipPtr->GetActorTransform().TransformVectorNoScale(FacingShipNorm).GetSafeNormal();
			const FVector RightWorld = FVector::CrossProduct(ShipUp, FacingWorld).GetSafeNormal();

			FActorSpawnParameters NpcParams;
			NpcParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceNpc* CrewActor = World->SpawnActor<ASpaceNpc>(FloorCm, FRotator::ZeroRotator, NpcParams);
			if (!CrewActor)
			{
				return nullptr;
			}

			CrewActor->SetActorHiddenInGame(false);
			CrewActor->Stand(RoleKey, Seed, FloorCm, FacingWorld, ShipUp, FSpaceSystem::Meridian);
			CrewActor->SetActorTickEnabled(false);

			if (USkeletalMeshComponent* BodyComp = CrewActor->BodyMesh())
			{
				BodyComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
				BodyComp->bEnableUpdateRateOptimizations = false;
				BodyComp->bPauseAnims = false;
				BodyComp->bNoSkeletonUpdate = false;
				BodyComp->SetComponentTickEnabled(true);
				if (USpaceAnimInstance* AnimInst = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()))
				{
					AnimInst->Ride.bOn = false;
					AnimInst->bSealedHardSuitOptIn = false;
					AnimInst->GroundVelocity = FVector2D::ZeroVector;
					AnimInst->Stance = ESpaceStance::Unarmed;

					ShipPtr->SyncSeatedCrewAnimBridge(AnimInst, StationIndex, ViewerWorldCm);
					AnimInst->Bridge.SeatHipTargetWorldCm = FloorCm + ShipUp * 56.0;
					AnimInst->SeatPelvisOffsetZ = 10.0f;
					AnimInst->Bridge.LeftHandIKWorldCm = FloorCm + FacingWorld * 33.0 - RightWorld * 24.0 + ShipUp * 76.0;
					AnimInst->Bridge.RightHandIKWorldCm = FloorCm + FacingWorld * 35.0 + RightWorld * 23.0 + ShipUp * 77.0;
					AnimInst->Bridge.HandIKAlpha = 1.0f;
					if (CrewActor->IsMetaHumanBody())
					{
						SpaceMetaHuman::UpdateFaceLodAndRigLogic(CrewActor, AnimInst->Bridge, 0);
					}

					BodyComp->UpdateComponentToWorld();
					BodyComp->TickAnimation(0.05f, false);
					BodyComp->RefreshBoneTransforms();
					static const FName HeadBone(TEXT("head"));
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

			GState.StagedNpcs.Add(CrewActor);
			++GState.CurVisibleMetaHumans;
			const FString RoleLow = RoleKey.ToLower();
			if (RoleLow.Contains(TEXT("officer")) || RoleLow.Contains(TEXT("commander")) || RoleLow.Contains(TEXT("admiral")))
			{
				GState.bCurHasNavalOfficer = true;
			}
			if (RoleLow.Contains(TEXT("smuggler")) || RoleLow.Contains(TEXT("outlaw")) || RoleLow.Contains(TEXT("captain")))
			{
				GState.bCurHasSmuggler = true;
			}
			return CrewActor;
		}

		static ASpaceNpc* SpawnStagedMetaHuman(
			UWorld* World,
			const FString& RoleKey,
			const uint32 Seed,
			const FVector& FloorCm,
			const FVector& FacingWorld,
			const FVector& UpWorld,
			const int32 PlaceId,
			const ESpaceLocomotionOverlay Overlay,
			const FName SlotKind,
			const FString& ContextualAnimPath,
			const bool bSeatedSlot,
			const double SeatHipHeightCm,
			const FName HeldPropId,
			const ESpaceConversationMood Mood,
			const bool bWalking,
			const double WalkSpeedCmS = 140.0)
		{
			if (!World)
			{
				return nullptr;
			}
			const FVector SafeUp = UpWorld.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			const FVector SafeFace = (FacingWorld - SafeUp * FVector::DotProduct(FacingWorld, SafeUp))
				.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);

			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceNpc* Npc = World->SpawnActor<ASpaceNpc>(FloorCm, FRotator::ZeroRotator, SpawnParams);
			if (!Npc)
			{
				return nullptr;
			}
			Npc->Stand(RoleKey, Seed, FloorCm, SafeFace, SafeUp, PlaceId);
			// Prevent ASpaceNpc::TickWorld() -> Present() from overwriting our staged pose/seat Bridge!
			Npc->SetActorTickEnabled(false);

			if (HeldPropId != NAME_None)
			{
				Npc->SyncHeldPropVisual(HeldPropId);
			}
			if (USkeletalMeshComponent* BodyComp = Npc->BodyMesh())
			{
				BodyComp->bEnableUpdateRateOptimizations = false;
				BodyComp->bPauseAnims = false;
				BodyComp->bNoSkeletonUpdate = false;
				BodyComp->SetComponentTickEnabled(true);
				BodyComp->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
				if (USpaceAnimInstance* Anim = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()))
				{
					Anim->Ride.bOn = false;
					Anim->bSealedHardSuitOptIn = false;
					Anim->Bridge.bMetaHumanPipelineActive = Npc->IsMetaHumanBody();
					Anim->Bridge.PlanetUpWorld = SafeUp;
					Anim->Bridge.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(Overlay);
					Anim->Bridge.Mood = Mood;
					Anim->Bridge.bIsSpeaking = (Mood == ESpaceConversationMood::Cheerful);
					Anim->Bridge.HeldPropId = HeldPropId;
					Anim->Bridge.ViewerDistanceCm = 300.0f;
					Anim->Bridge.bInSmartObjectSlot = (SlotKind != NAME_None);
					Anim->Bridge.ActiveSlotKind = SlotKind;
					Anim->Bridge.ContextualAnimAssetPath = ContextualAnimPath;

					if (bSeatedSlot)
					{
						Anim->Bridge.bHasSeatHipTarget = true;
						Anim->Bridge.SeatHipTargetWorldCm = FloorCm + SafeUp * SeatHipHeightCm;
						Anim->SeatPelvisOffsetZ = SpaceShipErgonomicConstants::SeatPelvisOffsetZCm;
					}
					else
					{
						Anim->Bridge.bHasSeatHipTarget = false;
						Anim->SeatPelvisOffsetZ = 0.0f;
					}

					if (bWalking)
					{
						Anim->Bridge.DesiredGroundVelLocalCm = FVector2D(static_cast<float>(WalkSpeedCmS), 0.0f);
						Anim->GroundVelocity = FVector2D(static_cast<float>(WalkSpeedCmS * 0.01), 0.0f);
					}
					else
					{
						Anim->Bridge.DesiredGroundVelLocalCm = FVector2D::ZeroVector;
						Anim->GroundVelocity = FVector2D::ZeroVector;
					}
					if (Npc->IsMetaHumanBody())
					{
						SpaceMetaHuman::UpdateFaceLodAndRigLogic(Npc, Anim->Bridge, 0);
					}
				}
				BodyComp->UpdateComponentToWorld();
				BodyComp->TickAnimation(0.05f, false);
				BodyComp->RefreshBoneTransforms();
				BodyComp->TickAnimation(0.05f, false);
				BodyComp->RefreshBoneTransforms();
			}

			GState.StagedNpcs.Add(Npc);
			++GState.CurVisibleMetaHumans;

			const FString RoleLow = RoleKey.ToLower();
			if (RoleLow.Contains(TEXT("officer")) || RoleLow.Contains(TEXT("commander")) || RoleLow.Contains(TEXT("admiral")))
			{
				GState.bCurHasNavalOfficer = true;
			}
			if (RoleLow.Contains(TEXT("smuggler")) || RoleLow.Contains(TEXT("outlaw")) || RoleLow.Contains(TEXT("captain")))
			{
				GState.bCurHasSmuggler = true;
			}
			return Npc;
		}

		/**
		 * Selects the best large ground-floor room in the preferred hollowed interior building
		 * and computes 8 strictly-inside-room candidate camera poses (inset >= 0.90 m from all walls)
		 * matching SpaceNpcLivingShowcase::ResolveStreamedRoomCameras.
		 */
		static bool ResolveBestInteriorRoom(
			ASpaceSite* Site,
			const FString& PreferredId,
			const TArray<FString>& PreferredArchetypes,
			const TArray<FString>& PreferredRoomRoles,
			FResolvedInteriorRoom& OutRoom)
		{
			OutRoom = FResolvedInteriorRoom();
			if (!Site || !Site->HasCityInteriorManifest())
			{
				return false;
			}
			const FSpaceCityInteriorManifest& Manifest = Site->CityInteriors();
			int32 BestBldgIdx = INDEX_NONE;
			const FSpaceCityInteriorRoom* BestRoom = nullptr;
			double BestScore = -1.0e9;

			for (int32 BldgIdx = 0; BldgIdx < Manifest.Buildings.Num(); ++BldgIdx)
			{
				const FSpaceCityBuildingInterior& Bldg = Manifest.Buildings[BldgIdx];
				if (!Bldg.bFullShell || Bldg.Rooms.IsEmpty() || Bldg.Props.Num() < 4)
				{
					continue;
				}
				const bool bExactId = !PreferredId.IsEmpty()
					&& Bldg.BuildingId.Equals(PreferredId, ESearchCase::IgnoreCase);
				double BldgScore = bExactId ? 50000.0 : 0.0;
				if (!bExactId)
				{
					for (int32 ArchIdx = 0; ArchIdx < PreferredArchetypes.Num(); ++ArchIdx)
					{
						if (Bldg.Archetype.Contains(PreferredArchetypes[ArchIdx], ESearchCase::IgnoreCase))
						{
							BldgScore = 6000.0 - static_cast<double>(ArchIdx) * 450.0;
							break;
						}
					}
					if (!PreferredArchetypes.IsEmpty() && BldgScore <= 0.0)
					{
						continue;
					}
				}

				for (const FSpaceCityInteriorRoom& Rm : Bldg.Rooms)
				{
					if ((Rm.FloorIndex != 0 && Rm.FloorIndex != 1) || !Rm.LocalBoundsM.IsValid || Rm.Role == TEXT("elevator_shaft"))
					{
						continue;
					}
					const FVector Sz = Rm.LocalBoundsM.GetSize();
					if (Sz.X < 4.5 || Sz.Y < 4.5 || Sz.Z < 2.6)
					{
						continue;
					}
					double RoleScore = (Rm.FloorIndex == 0) ? 500.0 : 0.0;
					for (int32 RIdx = 0; RIdx < PreferredRoomRoles.Num(); ++RIdx)
					{
						if (Rm.Role.Contains(PreferredRoomRoles[RIdx], ESearchCase::IgnoreCase))
						{
							RoleScore += 20000.0 - static_cast<double>(RIdx) * 2000.0;
							break;
						}
					}
					int32 RoomProps = 0;
					for (const FSpaceCityInteriorProp& Pr : Bldg.Props)
					{
						if (Pr.RoomId == Rm.RoomId)
						{
							++RoomProps;
						}
					}
					const double AreaBonus = FMath::Min(Sz.X * Sz.Y, 180.0) * 10.0;
					const double TotalScore = BldgScore + RoleScore + AreaBonus + static_cast<double>(RoomProps) * 40.0;
					if (TotalScore > BestScore)
					{
						BestScore = TotalScore;
						BestBldgIdx = BldgIdx;
						BestRoom = &Rm;
					}
				}
			}

			if (BestBldgIdx == INDEX_NONE || !BestRoom)
			{
				return false;
			}

			const FSpaceCityBuildingInterior& Bldg = Manifest.Buildings[BestBldgIdx];
			const FBox& B = BestRoom->LocalBoundsM;
			const double RoomW = FMath::Max(B.Max.X - B.Min.X, 2.0);
			const double RoomD = FMath::Max(B.Max.Y - B.Min.Y, 2.0);
			const double RoomH = FMath::Max(B.Max.Z - B.Min.Z, 2.8);
			const double MarginX = FMath::Clamp(RoomW * 0.22, 0.95, 1.45);
			const double MarginY = FMath::Clamp(RoomD * 0.22, 0.95, 1.45);
			const double EyeZ = B.Min.Z + FMath::Clamp(1.56, 1.32, RoomH - 0.85);
			const double TargetZ = B.Min.Z + FMath::Clamp(1.12, 0.92, RoomH * 0.42);
			const double MidX = 0.5 * (B.Min.X + B.Max.X);
			const double MidY = 0.5 * (B.Min.Y + B.Max.Y);

			const TPair<FVector, FVector> LocalCands[] = {
				{FVector(B.Min.X + MarginX, B.Min.Y + MarginY, EyeZ), FVector(MidX, MidY, TargetZ)},
				{FVector(B.Max.X - MarginX, B.Min.Y + MarginY, EyeZ), FVector(MidX, MidY, TargetZ)},
				{FVector(B.Min.X + MarginX, B.Max.Y - MarginY, EyeZ), FVector(MidX, MidY, TargetZ)},
				{FVector(B.Max.X - MarginX, B.Max.Y - MarginY, EyeZ), FVector(MidX, MidY, TargetZ)},
				{FVector(MidX, B.Min.Y + MarginY, EyeZ),              FVector(MidX, MidY, TargetZ)},
				{FVector(MidX, B.Max.Y - MarginY, EyeZ),              FVector(MidX, MidY, TargetZ)},
				{FVector(B.Min.X + MarginX, MidY, EyeZ),              FVector(MidX, MidY, TargetZ)},
				{FVector(B.Max.X - MarginX, MidY, EyeZ),              FVector(MidX, MidY, TargetZ)},
			};

			OutRoom.bValid = true;
			OutRoom.BuildingIndex = BestBldgIdx;
			OutRoom.BuildingId = Bldg.BuildingId;
			OutRoom.Archetype = Bldg.Archetype;
			OutRoom.RoomRole = BestRoom->Role;
			OutRoom.RoomSizeM = FVector(RoomW, RoomD, RoomH);
			OutRoom.RoomCenterWorldCm = Site->ToWorld(Bldg.BuildingLocalToSiteM(FVector(MidX, MidY, B.Min.Z + 1.15)));
			OutRoom.RoomFloorWorldCm = Site->ToWorld(Bldg.BuildingLocalToSiteM(FVector(MidX, MidY, B.Min.Z)));

			const FVector AxisX = (Site->ToWorld(Bldg.BuildingLocalToSiteM(FVector(MidX + 1.0, MidY, B.Min.Z))) - OutRoom.RoomFloorWorldCm).GetSafeNormal();
			const FVector AxisY = (Site->ToWorld(Bldg.BuildingLocalToSiteM(FVector(MidX, MidY + 1.0, B.Min.Z))) - OutRoom.RoomFloorWorldCm).GetSafeNormal();
			OutRoom.RoomFwdWorld = (RoomW >= RoomD) ? AxisX : AxisY;
			OutRoom.RoomRightWorld = (RoomW >= RoomD) ? AxisY : AxisX;

			OutRoom.CandidateEyeTargetWorldCm.Reserve(8);
			for (const TPair<FVector, FVector>& PairLocal : LocalCands)
			{
				OutRoom.CandidateEyeTargetWorldCm.Add(TPair<FVector, FVector>(
					Site->ToWorld(Bldg.BuildingLocalToSiteM(PairLocal.Key)),
					Site->ToWorld(Bldg.BuildingLocalToSiteM(PairLocal.Value))));
			}
			return true;
		}

		/**
		 * Chooses the interior camera candidate with maximum unobstructed LOS to our staged MetaHumans
		 * AND generous wall clearance (>= 55 cm in all 4 directions) so no wall/dome blocks the lens.
		 */
		static void PickBestInteriorCameraWithLos(
			UWorld* World,
			const FResolvedInteriorRoom& Room,
			const FVector& UpWorld,
			const FVector& FocusTargetCm,
			FVector& OutBestEyeCm,
			FVector& OutBestTargetCm)
		{
			if (!Room.bValid || Room.CandidateEyeTargetWorldCm.IsEmpty())
			{
				return;
			}
			OutBestEyeCm = Room.CandidateEyeTargetWorldCm[0].Key;
			OutBestTargetCm = FocusTargetCm;
			if (!World)
			{
				return;
			}

			FCollisionQueryParams LosParams(SCENE_QUERY_STAT(WorldLifeInteriorCamLos), true);
			for (const TWeakObjectPtr<ASpaceNpc>& WeakNpc : GState.StagedNpcs)
			{
				if (ASpaceNpc* Npc = WeakNpc.Get())
				{
					LosParams.AddIgnoredActor(Npc);
				}
			}

			double BestScore = -1.0e9;
			for (const TPair<FVector, FVector>& Cand : Room.CandidateEyeTargetWorldCm)
			{
				const FVector CandEye = Cand.Key;
				const FVector LookDir = (FocusTargetCm - CandEye).GetSafeNormal(UE_SMALL_NUMBER, Room.RoomFwdWorld);
				const FVector LookRight = FVector::CrossProduct(UpWorld, LookDir).GetSafeNormal();

				// Check 4-way horizontal wall clearance + upward ceiling clearance
				double MinWallClearCm = 200.0;
				const FVector ProbeDirs[4] = {LookDir, -LookDir, LookRight, -LookRight};
				for (const FVector& Dir : ProbeDirs)
				{
					FHitResult WallHit;
					if (World->LineTraceSingleByChannel(WallHit, CandEye, CandEye + Dir * 140.0, ECC_Visibility, LosParams))
					{
						MinWallClearCm = FMath::Min(MinWallClearCm, static_cast<double>(WallHit.Distance));
					}
				}

				// Count how many staged MetaHumans are inside the 70 deg FOV cone with clean unobstructed LOS!
				int32 VisibleCount = 0;
				for (const TWeakObjectPtr<ASpaceNpc>& WeakNpc : GState.StagedNpcs)
				{
					const ASpaceNpc* Npc = WeakNpc.Get();
					if (!Npc)
					{
						continue;
					}
					const FVector ChestCm = Npc->GetActorLocation() + UpWorld * 22.0;
					const FVector ToNpc = ChestCm - CandEye;
					const double Dist = ToNpc.Size();
					if (Dist < 90.0 || Dist > 1800.0)
					{
						continue;
					}
					const double CosAng = FVector::DotProduct(ToNpc / Dist, LookDir);
					if (CosAng < 0.819) // cos(35 deg) -> 70 deg full cone
					{
						continue;
					}
					FHitResult LosHit;
					if (!World->LineTraceSingleByChannel(LosHit, CandEye + LookDir * 18.0, ChestCm, ECC_Visibility, LosParams))
					{
						++VisibleCount;
					}
				}

				FHitResult CenterHit;
				const bool bCenterBlocked = World->LineTraceSingleByChannel(
					CenterHit, CandEye + LookDir * 18.0, FocusTargetCm, ECC_Visibility, LosParams);

				const double WallPenalty = (MinWallClearCm < 55.0) ? -500.0 : MinWallClearCm;
				const double Score = static_cast<double>(VisibleCount) * 200.0
					+ (bCenterBlocked ? -350.0 : 120.0)
					+ WallPenalty;
				if (Score > BestScore)
				{
					BestScore = Score;
					OutBestEyeCm = CandEye;
					OutBestTargetCm = FocusTargetCm;
				}
			}
		}

		/**
		 * Computes live MetaHuman visibility inside the camera's forward 70 deg FOV cone (both frustum
		 * count and unobstructed line-of-sight count) across staged NPCs, site folk, streamed interior
		 * occupants, and moving AI traffic pilots.
		 */
		static void MeasureCameraMetaHumanVisibility(
			UWorld* World,
			const FVector& CamEyeCm,
			const FVector& CamTargetCm,
			const FVector& CamUp,
			int32& OutInFrustum70Deg,
			int32& OutLosVisible)
		{
			OutInFrustum70Deg = 0;
			OutLosVisible = 0;
			if (!World)
			{
				return;
			}
			const FVector LookDir = (CamTargetCm - CamEyeCm).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			const FVector SafeUp = CamUp.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			constexpr double CosHalfFov70 = 0.819152; // cos(35 deg) -> 70 deg full cone
			constexpr double MaxVisDistCm = 14000.0;  // 140 m (covers outdoor plaza + flying traffic shots)

			TSet<const AActor*> Checked;
			FCollisionQueryParams LosParams(SCENE_QUERY_STAT(WorldLifeVisCheck), true);

			auto EvaluateCandidate = [&](const AActor* Actor, const FVector& TargetWorldCm)
			{
				if (!IsValid(Actor) || Actor->IsHidden() || Checked.Contains(Actor))
				{
					return;
				}
				Checked.Add(Actor);
				const FVector Delta = TargetWorldCm - CamEyeCm;
				const double Dist = Delta.Size();
				if (Dist < 35.0 || Dist > MaxVisDistCm)
				{
					return;
				}
				const double CosAng = FVector::DotProduct(Delta / Dist, LookDir);
				if (CosAng < CosHalfFov70)
				{
					return;
				}
				++OutInFrustum70Deg;

				FCollisionQueryParams SingleParams = LosParams;
				SingleParams.AddIgnoredActor(Actor);
				if (ASpaceShip* ShipPtr = GState.StagedShip.Get())
				{
					// Inside cockpit shot, glass canopy/seat frame sits around the seated pilot;
					// ignore the ship hull only for cockpit pilot LOS so interior framing is measured accurately.
					if (FVector::Dist(CamEyeCm, ShipPtr->GetActorLocation()) < 1500.0)
					{
						SingleParams.AddIgnoredActor(ShipPtr);
					}
				}
				FHitResult Hit;
				if (!World->LineTraceSingleByChannel(Hit, CamEyeCm + LookDir * 15.0, TargetWorldCm, ECC_Visibility, SingleParams))
				{
					++OutLosVisible;
				}
			};

			for (const TWeakObjectPtr<ASpaceNpc>& WeakNpc : GState.StagedNpcs)
			{
				if (const ASpaceNpc* Npc = WeakNpc.Get())
				{
					EvaluateCandidate(Npc, Npc->GetActorLocation() + SafeUp * 25.0);
				}
			}
			for (ASpaceSite* Site : {GState.MeridianSite.Get(), GState.MosKarranSite.Get(), GState.OutpostSite.Get()})
			{
				if (!IsValid(Site) || Site->IsHidden())
				{
					continue;
				}
				for (const TObjectPtr<ASpaceNpc>& IntNpc : Site->GetStreamedInteriorNpcs())
				{
					if (IsValid(IntNpc))
					{
						EvaluateCandidate(IntNpc.Get(), IntNpc->GetActorLocation() + SafeUp * 25.0);
					}
				}
				for (const TObjectPtr<AActor>& FolkActor : Site->Folk())
				{
					if (const ASpaceNpc* FolkNpc = Cast<ASpaceNpc>(FolkActor.Get()))
					{
						EvaluateCandidate(FolkNpc, FolkNpc->GetActorLocation() + SafeUp * 25.0);
					}
				}
			}
			for (const TWeakObjectPtr<ASpaceVisitor>& WeakVis : GState.StagedTraffic)
			{
				if (const ASpaceVisitor* Vis = WeakVis.Get(); IsValid(Vis) && Vis->HasPilot())
				{
					EvaluateCandidate(Vis, Vis->GetActorLocation());
				}
			}
		}

		/**
		 * Audits every visible MetaHuman NPC near the camera for:
		 *  1. Floating / Grounding error (standing |foot_z - floor_hit_z| > 4.0 cm, or seated pelvis way off seat),
		 *  2. Wall / prop clipping (torso capsule overlap with static world geometry),
		 *  3. Outfit / ChaosCloth torso dropout (masked BodyMesh without a valid full-scale cloth or uniform mesh).
		 */
		static void AuditVisibleNpcSpatialAndOutfitIntegrity(
			UWorld* World,
			const FVector& CamEyeCm,
			const FVector& CamUp,
			const bool bCockpitShot,
			int32& OutAudited,
			int32& OutFloating,
			int32& OutWallClip,
			int32& OutOutfitDropout)
		{
			OutAudited = 0;
			OutFloating = 0;
			OutWallClip = 0;
			OutOutfitDropout = 0;
			if (!World)
			{
				return;
			}
			const FVector SafeUp = CamUp.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			const FQuat StandQuat = FRotationMatrix::MakeFromZ(SafeUp).ToQuat();
			const FCollisionShape TorsoCheckCapsule = FCollisionShape::MakeCapsule(16.f, 38.f);

			FCollisionQueryParams StaticQuery(SCENE_QUERY_STAT(WorldLifeNpcAudit), false);
			for (TActorIterator<ASpaceNpc> It(World); It; ++It)
			{
				StaticQuery.AddIgnoredActor(*It);
			}
			for (TActorIterator<ASpaceCharacter> It(World); It; ++It)
			{
				StaticQuery.AddIgnoredActor(*It);
			}

			TSet<const ASpaceNpc*> AuditedSet;
			auto AuditOne = [&](const ASpaceNpc* Npc)
			{
				if (!IsValid(Npc) || Npc->IsHidden() || AuditedSet.Contains(Npc))
				{
					return;
				}
				if (FVector::Dist(Npc->GetActorLocation(), CamEyeCm) > 4000.0)
				{
					return;
				}
				AuditedSet.Add(Npc);
				++OutAudited;

				// 1. Outfit / Torso Dropout Audit
				if (Npc->IsMetaHumanBody())
				{
					const USkeletalMeshComponent* BodyComp = Npc->BodyMesh();
					const bool bBodyMasked = BodyComp && !BodyComp->bRenderInMainPass;
					bool bHasValidOutfit = false;
					if (bBodyMasked)
					{
						TInlineComponentArray<UChaosClothComponent*, 6> ClothComps;
						Npc->GetComponents<UChaosClothComponent>(ClothComps);
						for (const UChaosClothComponent* Cloth : ClothComps)
						{
							if (Cloth && Cloth->GetVisibleFlag() && !Cloth->bHiddenInGame && Cloth->GetAsset() != nullptr)
							{
								bHasValidOutfit = true;
								break;
							}
						}
						if (!bHasValidOutfit)
						{
							TInlineComponentArray<USkeletalMeshComponent*, 8> SkelComps;
							Npc->GetComponents<USkeletalMeshComponent>(SkelComps);
							for (const USkeletalMeshComponent* Skel : SkelComps)
							{
								if (Skel && Skel != BodyComp && Skel->IsVisible()
									&& Skel->ComponentHasTag(FName(TEXT("SpaceCustomUniform"))))
								{
									if (const USkeletalMesh* Asset = Skel->GetSkeletalMeshAsset())
									{
										if (Asset->GetBounds().BoxExtent.Z >= 30.0f)
										{
											bHasValidOutfit = true;
											break;
										}
									}
								}
							}
						}
						if (!bHasValidOutfit)
						{
							++OutOutfitDropout;
							UE_LOG(LogSpaceWorldLifeShowcase, Warning,
								TEXT("[world_life][AUDIT] OutfitDropout Npc='%s' Role='%s'"),
								*Npc->GetName(), *Npc->Name());
						}
					}
				}

				if (bCockpitShot)
				{
					return;
				}

				// 2. Determine if NPC is seated
				bool bIsSeated = false;
				FVector SeatHipTargetCm = FVector::ZeroVector;
				bool bHasSeatHipTarget = false;
				if (const USkeletalMeshComponent* BodyComp = Npc->BodyMesh())
				{
					if (const USpaceAnimInstance* Anim = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()))
					{
						bHasSeatHipTarget = Anim->Bridge.bHasSeatHipTarget;
						SeatHipTargetCm = Anim->Bridge.SeatHipTargetWorldCm;
						const FName SlotK = Anim->Bridge.ActiveSlotKind;
						bIsSeated = bHasSeatHipTarget
							|| SlotK == SpaceNpcSlotIds::SitDinerBooth()
							|| SlotK == SpaceNpcSlotIds::SitBarStoolHigh()
							|| SlotK == SpaceNpcSlotIds::SitPlazaBench()
							|| SlotK == SpaceNpcSlotIds::SitFloorCushion()
							|| SlotK == SpaceNpcSlotIds::SitLoungeLow()
							|| SlotK == SpaceNpcSlotIds::SitOfficeChair();
					}
				}

				// 3. Floating / Grounding Audit
				const FVector FeetCm = Npc->Feet();
				FHitResult FloorHit;
				const bool bHitFloor = World->LineTraceSingleByChannel(
					FloorHit,
					FeetCm + SafeUp * 35.0,
					FeetCm - SafeUp * 220.0,
					ECC_Visibility,
					StaticQuery);
				if (bIsSeated)
				{
					if (const USkeletalMeshComponent* BodyComp = Npc->BodyMesh())
					{
						static const FName PelvisBone(TEXT("pelvis"));
						if (BodyComp->GetBoneIndex(PelvisBone) != INDEX_NONE && bHasSeatHipTarget)
						{
							const FVector PelvisW = BodyComp->GetSocketLocation(PelvisBone);
							const double PelvisErrCm = FMath::Abs(FVector::DotProduct(PelvisW - (SeatHipTargetCm + SafeUp * 8.0), SafeUp));
							if (PelvisErrCm > 24.0)
							{
								++OutFloating;
								UE_LOG(LogSpaceWorldLifeShowcase, Warning,
									TEXT("[world_life][AUDIT] SeatedFloat Npc='%s' Role='%s' PelvisErrCm=%.1f"),
									*Npc->GetName(), *Npc->Name(), PelvisErrCm);
							}
						}
					}
				}
				else if (bHitFloor)
				{
					const double FootGapCm = FMath::Abs(FVector::DotProduct(FeetCm - FloorHit.ImpactPoint, SafeUp));
					if (FootGapCm > 4.0)
					{
						++OutFloating;
						UE_LOG(LogSpaceWorldLifeShowcase, Warning,
							TEXT("[world_life][AUDIT] StandingFloat Npc='%s' Role='%s' FootGapCm=%.1f"),
							*Npc->GetName(), *Npc->Name(), FootGapCm);
					}
				}
				else
				{
					++OutFloating;
					UE_LOG(LogSpaceWorldLifeShowcase, Warning,
						TEXT("[world_life][AUDIT] NoFloorUnder Npc='%s' Role='%s'"),
						*Npc->GetName(), *Npc->Name());
				}

				// 4. Wall / Prop Clipping Audit (standing torso capsule overlap)
				if (!bIsSeated)
				{
					if (World->OverlapBlockingTestByChannel(
						FeetCm + SafeUp * 105.0,
						StandQuat,
						ECC_Visibility,
						TorsoCheckCapsule,
						StaticQuery))
					{
						++OutWallClip;
						UE_LOG(LogSpaceWorldLifeShowcase, Warning,
							TEXT("[world_life][AUDIT] WallClip Npc='%s' Role='%s'"),
							*Npc->GetName(), *Npc->Name());
					}
				}
			};

			for (const TWeakObjectPtr<ASpaceNpc>& WeakNpc : GState.StagedNpcs)
			{
				AuditOne(WeakNpc.Get());
			}
			for (ASpaceSite* Site : {GState.MeridianSite.Get(), GState.MosKarranSite.Get(), GState.OutpostSite.Get()})
			{
				if (!IsValid(Site) || Site->IsHidden())
				{
					continue;
				}
				for (const TObjectPtr<ASpaceNpc>& IntNpc : Site->GetStreamedInteriorNpcs())
				{
					AuditOne(IntNpc.Get());
				}
				for (const TObjectPtr<AActor>& FolkActor : Site->Folk())
				{
					AuditOne(Cast<ASpaceNpc>(FolkActor.Get()));
				}
			}
		}

		static void AddSoftIndoorFillLight(ASpaceSite* Host, const FVector& WorldPosCm, const FLinearColor& Color, const float Lumens)
		{
			if (!Host)
			{
				return;
			}
			UPointLightComponent* Light = NewObject<UPointLightComponent>(Host);
			Light->SetupAttachment(Host->GetRootComponent());
			Light->SetMobility(EComponentMobility::Movable);
			Light->SetWorldLocation(WorldPosCm);
			Light->SetIntensityUnits(ELightUnits::Lumens);
			Light->SetIntensity(Lumens);
			Light->SetLightColor(Color);
			Light->SetAttenuationRadius(1800.f);
			Light->SetSourceRadius(90.f);
			Light->SetCastShadows(false);
			Light->RegisterComponent();
			GState.ShotFillLight = Light;
		}

		static void PositionShowcaseCamera(FSpaceKitShowcaseContext& Ctx, const FWorldLifeShotSpec& Shot)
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

		static AStaticMeshActor* SpawnStudioStaticMesh(
			UWorld* World,
			const FString& MeshPath,
			const FTransform& WorldXf,
			const bool bEnableCollision,
			UMaterialInterface* OverrideMat = nullptr)
		{
			if (!World || MeshPath.IsEmpty())
			{
				return nullptr;
			}
			UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, *MeshPath);
			if (!Mesh)
			{
				UE_LOG(LogSpaceWorldLifeShowcase, Warning, TEXT("[npc_align] Failed to load StaticMesh '%s'"), *MeshPath);
				return nullptr;
			}
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* Actor = World->SpawnActor<AStaticMeshActor>(WorldXf.GetLocation(), WorldXf.GetRotation().Rotator(), Params);
			if (!Actor)
			{
				return nullptr;
			}
			Actor->SetMobility(EComponentMobility::Movable);
			Actor->SetActorEnableCollision(bEnableCollision);
			if (UStaticMeshComponent* MeshComp = Actor->GetStaticMeshComponent())
			{
				MeshComp->SetStaticMesh(Mesh);
				MeshComp->SetWorldTransform(WorldXf);
				if (OverrideMat)
				{
					MeshComp->SetMaterial(0, OverrideMat);
				}
				MeshComp->SetCollisionEnabled(bEnableCollision ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
				MeshComp->SetCollisionResponseToAllChannels(bEnableCollision ? ECR_Block : ECR_Ignore);
				MeshComp->SetCastShadow(true);
			}
			GState.StagedStaticActors.Add(Actor);
			return Actor;
		}

		static FName SlotKindMaskToFName(const uint32 Mask)
		{
			if (Mask == ESpaceSmartSlotKind::SitDinerBooth)        return SpaceNpcSlotIds::SitDinerBooth();
			if (Mask == ESpaceSmartSlotKind::SitBarStoolHigh)      return SpaceNpcSlotIds::SitBarStoolHigh();
			if (Mask == ESpaceSmartSlotKind::SitPlazaBench)        return SpaceNpcSlotIds::SitPlazaBench();
			if (Mask == ESpaceSmartSlotKind::SitTransitBench)      return SpaceNpcSlotIds::SitTransitBench();
			if (Mask == ESpaceSmartSlotKind::SitLoungeLow)         return SpaceNpcSlotIds::SitLoungeLow();
			if (Mask == ESpaceSmartSlotKind::SitFloorCushion)      return SpaceNpcSlotIds::SitFloorCushion();
			if (Mask == ESpaceSmartSlotKind::SitOfficeChair)       return SpaceNpcSlotIds::SitOfficeChair();
			if (Mask == ESpaceSmartSlotKind::StandVendorCounter)   return SpaceNpcSlotIds::StandVendorCounter();
			if (Mask == ESpaceSmartSlotKind::StandWorkbenchRepair) return SpaceNpcSlotIds::StandWorkbenchRepair();
			if (Mask == ESpaceSmartSlotKind::StandKioskBrowse)     return SpaceNpcSlotIds::StandKioskBrowse();
			return NAME_None;
		}

		static ASpaceNpc* SpawnAlignedNpcOnClaim(
			UWorld* World,
			const FSpaceSmartObjectClaim& Claim,
			const FVector& SlabTopCm,
			const FVector& Up,
			const FString& RoleKey,
			const uint32 Seed,
			const FName HeldPropId = NAME_None)
		{
			if (!World || !Claim.IsValid())
			{
				return nullptr;
			}
			const FVector SafeUp = Up.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			const FVector Face = (Claim.FacingWorld - SafeUp * FVector::DotProduct(Claim.FacingWorld, SafeUp))
				.GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			const FVector Right = FVector::CrossProduct(SafeUp, Face).GetSafeNormal();
			const FName SlotFName = SlotKindMaskToFName(Claim.SlotKindMask);

			FVector FloorCm = SlabTopCm;
			double SeatHipHeightCm = 0.0;
			if (Claim.bHasSeatHip)
			{
				const double HipH = FVector::DotProduct(Claim.SeatHipWorldCm - SlabTopCm, SafeUp);
				FloorCm = Claim.SeatHipWorldCm - SafeUp * HipH;
				SeatHipHeightCm = HipH;
			}
			else
			{
				const double EntryH = FVector::DotProduct(Claim.EntryStandWorldCm - SlabTopCm, SafeUp);
				FloorCm = Claim.EntryStandWorldCm - SafeUp * EntryH;
			}

			ASpaceNpc* Npc = SpawnStagedMetaHuman(
				World, RoleKey, Seed, FloorCm, Face, SafeUp, FSpaceSystem::Meridian,
				ESpaceLocomotionOverlay::RelaxedWalk, SlotFName, Claim.ContextualAnimPath,
				Claim.bHasSeatHip, SeatHipHeightCm, HeldPropId, ESpaceConversationMood::Neutral, false);
			if (!Npc)
			{
				return nullptr;
			}

			if (USkeletalMeshComponent* BodyComp = Npc->BodyMesh())
			{
				if (USpaceAnimInstance* Anim = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()))
				{
					if (Claim.bHasHandIK)
					{
						constexpr uint32 TwoHandMask =
							ESpaceSmartSlotKind::StandWorkbenchRepair
							| ESpaceSmartSlotKind::StandConsoleOperate
							| ESpaceSmartSlotKind::StandVendorCounter
							| ESpaceSmartSlotKind::SitDinerBooth
							| ESpaceSmartSlotKind::SitBarStoolHigh
							| ESpaceSmartSlotKind::SitOfficeChair;
						const bool bTwoHands = (Claim.SlotKindMask & TwoHandMask) != 0u;
						const double SpreadCm = bTwoHands ? 16.0 : 0.0;
						Anim->Bridge.RightHandIKWorldCm = Claim.HandIKTargetWorldCm + Right * SpreadCm;
						Anim->Bridge.LeftHandIKWorldCm = bTwoHands
							? (Claim.HandIKTargetWorldCm - Right * SpreadCm)
							: FVector::ZeroVector;
						Anim->Bridge.HandIKAlpha = 1.0f;
					}
					BodyComp->UpdateComponentToWorld();
					BodyComp->TickAnimation(0.05f, false);
					BodyComp->RefreshBoneTransforms();
					BodyComp->TickAnimation(0.05f, false);
					BodyComp->RefreshBoneTransforms();
				}
			}
			return Npc;
		}

		static void LogAlignmentTelemetryForShot(const FString& ShotFile, const FVector& SlabTopCm, const FVector& Up)
		{
			const FVector SafeUp = Up.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
			for (const TWeakObjectPtr<ASpaceNpc>& WeakNpc : GState.StagedNpcs)
			{
				const ASpaceNpc* Npc = WeakNpc.Get();
				if (!Npc)
				{
					continue;
				}
				const USkeletalMeshComponent* Body = Npc->BodyMesh();
				if (!Body)
				{
					continue;
				}
				const USpaceAnimInstance* Anim = Cast<USpaceAnimInstance>(Body->GetAnimInstance());
				const auto BoneZCm = [&](const TCHAR* BoneName) -> double
				{
					const FName BN(BoneName);
					if (Body->GetBoneIndex(BN) == INDEX_NONE)
					{
						return -999.0;
					}
					return FVector::DotProduct(Body->GetSocketLocation(BN) - SlabTopCm, SafeUp);
				};
				const FString MeshName = Body->GetSkeletalMeshAsset() ? Body->GetSkeletalMeshAsset()->GetName() : TEXT("None");
				const FString SlotStr = Anim ? Anim->Bridge.ActiveSlotKind.ToString() : TEXT("None");
				const double TargetPelvisZ = (Anim && Anim->bHasTargetSeatedPelvisZ) ? static_cast<double>(Anim->TargetSeatedPelvisZCm) : -1.0;
				const double SeatZ = (Anim && Anim->bHasTargetSeatedPelvisZ) ? static_cast<double>(Anim->TargetSeatSurfaceZCm) : -1.0;
				UE_LOG(LogSpaceWorldLifeShowcase, Display,
					TEXT("[npc_align] shot=%s role=%s body=%s slot=%s | pelvisZ=%.1f targetPelvisZ=%.1f seatZ=%.1f | lFootZ=%.1f rFootZ=%.1f | lKneeZ=%.1f rKneeZ=%.1f | lHandZ=%.1f rHandZ=%.1f"),
					*ShotFile,
					*Npc->Name(),
					*MeshName,
					*SlotStr,
					BoneZCm(TEXT("pelvis")),
					TargetPelvisZ,
					SeatZ,
					BoneZCm(TEXT("foot_l")),
					BoneZCm(TEXT("foot_r")),
					BoneZCm(TEXT("calf_l")),
					BoneZCm(TEXT("calf_r")),
					BoneZCm(TEXT("hand_l")),
					BoneZCm(TEXT("hand_r")));
			}
		}

		static void EnsureAlignmentStudioBasis(
			FSpaceKitShowcaseContext& Ctx,
			FVector& OutSlabTopCm,
			FVector& OutFwd,
			FVector& OutRight,
			FVector& OutUp)
		{
			SetActiveSiteVisible(nullptr);
			if (!GState.bAlignRegistryLoaded)
			{
				FString Err;
				GState.bAlignRegistryLoaded = GState.AlignRegistry.LoadFromFile(
					FSpaceSmartObjectRegistry::ResolveDefaultRegistryPath(), &Err);
				if (!GState.bAlignRegistryLoaded)
				{
					UE_LOG(LogSpaceWorldLifeShowcase, Warning, TEXT("[npc_align] Registry load failed: %s"), *Err);
				}
			}

			OutUp = Ctx.AnchorUp.IsNearlyZero() ? FVector::UpVector : Ctx.AnchorUp.GetSafeNormal();
			const FVector RawNorth = Ctx.AnchorNorth.IsNearlyZero() ? FVector::ForwardVector : Ctx.AnchorNorth;
			OutFwd = (RawNorth - OutUp * FVector::DotProduct(RawNorth, OutUp)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
			OutRight = FVector::CrossProduct(OutUp, OutFwd).GetSafeNormal();

			const planet::Vec3d DirP = planet::normalized(planet::Vec3d(OutUp.X, -OutUp.Y, OutUp.Z));
			const double GroundAltM = Ctx.Planet ? Ctx.Planet->Terrain().heightAt(DirP) : 0.0;
			const double PlanetRadM = Ctx.Planet ? Ctx.Planet->Terrain().radiusM() : 6371000.0;
			OutSlabTopCm = Ctx.Planet
				? Ctx.Planet->FromPlanetM(DirP * (PlanetRadM + GroundAltM + 18.0))
				: FVector(0.0, 0.0, 1800.0);
			GState.AlignSlabTopCm = OutSlabTopCm;

			// Flat 24 m x 24 m sunlit matte concrete studio slab with top surface flush at OutSlabTopCm (Z = 0)
			const FQuat SlabQuat = FRotationMatrix::MakeFromZX(OutUp, OutFwd).ToQuat();
			const FTransform SlabXf(SlabQuat, OutSlabTopCm - OutUp * 20.0, FVector(24.0, 24.0, 0.40));
			UMaterialInterface* SlabMat = LoadObject<UMaterialInterface>(
				nullptr, TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
			SpawnStudioStaticMesh(Ctx.World, TEXT("/Engine/BasicShapes/Cube.Cube"), SlabXf, true, SlabMat);
		}

		static void StageCurrentShot(FSpaceKitShowcaseContext& Ctx, const FWorldLifeShotSpec& Shot)
		{
			DestroyShotTransients();
			GState.CurVisibleMetaHumans = 0;
			GState.CurStreamedInteriorNpcs = 0;
			GState.CurMovingTrafficShips = 0;
			GState.CurMovingTrafficPilots = 0;
			GState.bCurHasNavalOfficer = false;
			GState.bCurHasSmuggler = false;
			GState.bRecapturedSky = false;
			GState.bLoggedTimeout = false;
			GState.QuietClock = 0.0;
			GState.FrameSum = 0.0;
			GState.FrameCount = 0;
			GState.ActivePlanet = Ctx.Planet;

			ApplyExposureAndSky(Ctx.World, Ctx.SkyLight, Shot.TargetEV100, Shot.bIndoorShot);

			const FString MeridianAsset = ASpaceSite::Exists(TEXT("meridian_v2")) ? TEXT("meridian_v2") : TEXT("meridian");
			const FString MosKarranAsset = ASpaceSite::Exists(TEXT("mos_karran_v2")) ? TEXT("mos_karran_v2") : TEXT("mos_karran");
			const FString OutpostAsset = ASpaceSite::Exists(TEXT("arden_loc_37"))
				? TEXT("arden_loc_37")
				: (ASpaceSite::Exists(TEXT("arden_loc_10")) ? TEXT("arden_loc_10") : TEXT("outpost"));
			bool bDesertLighting = false;

			switch (Shot.Id)
			{
			case EWorldLifeShotId::MeridianCivicPlaza:
			{
				ASpaceSite* Site = EnsureSiteBuilt(
					Ctx, Ctx.Planet, GState.MeridianSite, MeridianAsset, TEXT("meridian_v11"),
					FSpaceSystem::Meridian, TEXT("PORT MERIDIAN"), 0x101u);
				SetActiveSiteVisible(Site);
				if (!Site)
				{
					break;
				}
				const FVector Up = Site->GetActorUpVector().GetSafeNormal();
				FVector PlazaCm = Site->ToWorld(FVector(313.0, 370.3, 3.4));
				FVector PlazaFwd = Site->ToWorldDirection(FVector(-1.0, 0.03, 0.0));
				if (!Site->PlayerSpot(TEXT("scifi_grand_promenade"), PlazaCm, PlazaFwd)
					&& !Site->PlayerSpot(TEXT("capitol_plaza"), PlazaCm, PlazaFwd)
					&& !Site->Pads().IsEmpty())
				{
					PlazaCm = Site->Pads()[0].CentreCm;
					PlazaFwd = Site->Pads()[0].Nose;
				}
				const FVector Right = FVector::CrossProduct(Up, PlazaFwd).GetSafeNormal();
				const FVector Anchor = SnapFloorPoint(Ctx.World, PlazaCm, Up);

				// Hero Naval Officer in 341-bone SKM_MH_NavalOfficer_Uniform + lively plaza crowd
				SpawnStagedMetaHuman(Ctx.World, TEXT("officer"), 808u,
					SnapFloorPoint(Ctx.World, Anchor + PlazaFwd * 210.0 - Right * 55.0, Up),
					(-PlazaFwd + Right * 0.25).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					NAME_None, ESpaceConversationMood::Neutral, true, 125.0);
				SpawnStagedMetaHuman(Ctx.World, TEXT("meridian_citizen_a"), 2424u,
					SnapFloorPoint(Ctx.World, Anchor + PlazaFwd * 310.0 + Right * 95.0, Up),
					(-Right - PlazaFwd * 0.35).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					NAME_None, ESpaceConversationMood::Cheerful, false);
				SpawnStagedMetaHuman(Ctx.World, TEXT("senate_aide"), 2222u,
					SnapFloorPoint(Ctx.World, Anchor + PlazaFwd * 320.0 + Right * 185.0, Up),
					(-Right - PlazaFwd * 0.15).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					FName(TEXT("prop_datapad")), ESpaceConversationMood::Cheerful, false);
				SpawnStagedMetaHuman(Ctx.World, TEXT("pilot"), 101u,
					SnapFloorPoint(Ctx.World, Anchor + PlazaFwd * 440.0 - Right * 155.0, Up),
					(PlazaFwd + Right * 0.3).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::BriskWalk, NAME_None, FString(), false, 0.0,
					NAME_None, ESpaceConversationMood::Neutral, true, 155.0);
				SpawnStagedMetaHuman(Ctx.World, TEXT("trader"), 404u,
					SnapFloorPoint(Ctx.World, Anchor + PlazaFwd * 500.0 + Right * 40.0, Up),
					(-PlazaFwd - Right * 0.2).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					NAME_None, ESpaceConversationMood::Neutral, true, 120.0);
				SpawnStagedMetaHuman(Ctx.World, TEXT("medbay_medic"), 2323u,
					SnapFloorPoint(Ctx.World, Anchor + PlazaFwd * 370.0 - Right * 220.0, Up),
					(Right + PlazaFwd * 0.2).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					NAME_None, ESpaceConversationMood::Cheerful, true, 118.0);

				GState.CamEyeCm = Anchor - PlazaFwd * 240.0 + Right * 35.0 + Up * 165.0;
				GState.CamTargetCm = Anchor + PlazaFwd * 290.0 + Up * 128.0;
				GState.CamUp = Up;
				GState.SunBasisFwd = PlazaFwd;
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::MeridianCommercialStreet:
			{
				ASpaceSite* Site = EnsureSiteBuilt(
					Ctx, Ctx.Planet, GState.MeridianSite, MeridianAsset, TEXT("meridian_v11"),
					FSpaceSystem::Meridian, TEXT("PORT MERIDIAN"), 0x101u);
				SetActiveSiteVisible(Site);
				if (!Site)
				{
					break;
				}
				const FVector Up = Site->GetActorUpVector().GetSafeNormal();
				FVector StreetCm = Site->ToWorld(FVector(313.0, 370.3, 3.4));
				FVector StreetFwd = Site->ToWorldDirection(FVector(-1.0, 0.03, 0.0));
				if (!Site->PlayerSpot(TEXT("underworld_market"), StreetCm, StreetFwd)
					&& !Site->PlayerSpot(TEXT("commercial_strip"), StreetCm, StreetFwd))
				{
					if (Site->PlayerSpot(TEXT("scifi_grand_promenade"), StreetCm, StreetFwd))
					{
						StreetCm += StreetFwd * 6500.0;
					}
					else if (!Site->Pads().IsEmpty())
					{
						StreetCm = Site->Pads()[0].CentreCm + Site->Pads()[0].Nose * 4500.0;
						StreetFwd = Site->Pads()[0].Nose;
					}
				}
				const FVector Right = FVector::CrossProduct(Up, StreetFwd).GetSafeNormal();
				const FVector Anchor = SnapFloorPoint(Ctx.World, StreetCm, Up);

				// Hero Smuggler in 341-bone SKM_MH_Smuggler_Outfit + vendor + crate hauler + pedestrians
				SpawnStagedMetaHuman(Ctx.World, TEXT("smuggler"), 2626u,
					SnapFloorPoint(Ctx.World, Anchor + StreetFwd * 210.0 - Right * 45.0, Up),
					(-StreetFwd + Right * 0.30).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					NAME_None, ESpaceConversationMood::Cheerful, false);
				SpawnStagedMetaHuman(Ctx.World, TEXT("merchant"), 1010u,
					SnapFloorPoint(Ctx.World, Anchor + StreetFwd * 255.0 + Right * 75.0, Up),
					(-Right - StreetFwd * 0.25).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					FName(TEXT("prop_datapad")), ESpaceConversationMood::Cheerful, false);
				SpawnStagedMetaHuman(Ctx.World, TEXT("dock_master"), 202u,
					SnapFloorPoint(Ctx.World, Anchor + StreetFwd * 330.0 - Right * 150.0, Up),
					(Right + StreetFwd * 0.15).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::CarryCargoCrateTwoHand, SpaceNpcSlotIds::StandCratePickupDrop(),
					TEXT("/Game/Animation/Contextual/CA_stand_crate_pickup_drop"), false, 0.0,
					FName(TEXT("prop_cargo_crate")), ESpaceConversationMood::Neutral, true, 110.0);
				SpawnStagedMetaHuman(Ctx.World, TEXT("traveller"), 606u,
					SnapFloorPoint(Ctx.World, Anchor + StreetFwd * 420.0 + Right * 135.0, Up),
					(-StreetFwd).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::BriskWalk, NAME_None, FString(), false, 0.0,
					NAME_None, ESpaceConversationMood::Neutral, true, 145.0);
				SpawnStagedMetaHuman(Ctx.World, TEXT("mechanic"), 303u,
					SnapFloorPoint(Ctx.World, Anchor + StreetFwd * 470.0 - Right * 55.0, Up),
					(StreetFwd - Right * 0.2).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					FName(TEXT("prop_wrench")), ESpaceConversationMood::Neutral, true, 125.0);

				GState.CamEyeCm = Anchor - StreetFwd * 210.0 - Right * 20.0 + Up * 160.0;
				GState.CamTargetCm = Anchor + StreetFwd * 260.0 + Up * 126.0;
				GState.CamUp = Up;
				GState.SunBasisFwd = StreetFwd;
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::MeridianDinerInterior:
			{
				ASpaceSite* Site = EnsureSiteBuilt(
					Ctx, Ctx.Planet, GState.MeridianSite, MeridianAsset, TEXT("meridian_v11"),
					FSpaceSystem::Meridian, TEXT("PORT MERIDIAN"), 0x101u);
				SetActiveSiteVisible(Site);
				if (!Site)
				{
					break;
				}
				const FVector Up = Site->GetActorUpVector().GetSafeNormal();
				const TArray<FString> DinerArchs = {TEXT("seedy_dive_cantina_cellar"), TEXT("market_diner"), TEXT("cantina"), TEXT("underworld_alley_tenement")};
				const TArray<FString> DinerRoles = {TEXT("noodle_counter_hall"), TEXT("dim_booth_alcove"), TEXT("cantina"), TEXT("dining")};
				FResolvedInteriorRoom Room;
				if (ResolveBestInteriorRoom(Site, TEXT("bldg_04006_u0"), DinerArchs, DinerRoles, Room))
				{
					// Clear any terrain trees/rocks within 16 m of the streamed diner shell so foliage never pokes inside.
					if (Ctx.Planet)
					{
						Ctx.Planet->AddClearing(
							FTransform(Site->GetActorQuat(), Room.RoomCenterWorldCm),
							FBox(FVector(-1600.0, -1600.0, -800.0), FVector(1600.0, 1600.0, 1600.0)),
							/*bTreesAndRocksOnly=*/true);
					}
					// Stream the building -> automatically runs PopulateStreamedBuildingOccupants!
					Site->UpdateCityInteriorStreaming(Room.RoomCenterWorldCm);
					GState.CurStreamedInteriorNpcs = Site->StreamedInteriorNpcCount();
					GState.CurVisibleMetaHumans += GState.CurStreamedInteriorNpcs;

					const FVector FloorMid = SnapFloorPoint(Ctx.World, Room.RoomFloorWorldCm, Up, 140.0, 180.0);
					const FVector Fwd = Room.RoomFwdWorld;
					const FVector Right = Room.RoomRightWorld;

					// Discover real seated SmartObject slots inside the streamed diner room so staged seated
					// patrons ALWAYS sit directly on real chairs/stools/booths (never floating in mid-air or inside crates!).
					TArray<FSpaceSmartObjectClaim> DinerSeatSlots;
					{
						TArray<int32> BldgSlotIds;
						const FName SiteRegKey = !Site->SiteName().IsEmpty() ? FName(*Site->SiteName()) : Site->GetFName();
						Site->SmartObjects().GetBuildingSlotIds(SiteRegKey, Room.BuildingIndex, BldgSlotIds);
						for (const int32 SlotId : BldgSlotIds)
						{
							FSpaceSmartObjectClaim SlotInfo;
							if (!Site->SmartObjects().GetSlotInfo(SlotId, SlotInfo)
								|| SlotInfo.ClaimHandle != INDEX_NONE
								|| !SlotInfo.bHasSeatHip)
							{
								continue;
							}
							const double DistFromRoom = FVector::Dist(SlotInfo.EntryStandWorldCm, FloorMid);
							const double HeightFromFloor = FVector::DotProduct(SlotInfo.EntryStandWorldCm - FloorMid, Up);
							if (DistFromRoom < 650.0 && FMath::Abs(HeightFromFloor) < 95.0)
							{
								DinerSeatSlots.Add(SlotInfo);
							}
						}
						DinerSeatSlots.Sort([&FloorMid](const FSpaceSmartObjectClaim& A, const FSpaceSmartObjectClaim& B)
						{
							return FVector::DistSquared(A.SeatHipWorldCm, FloorMid) < FVector::DistSquared(B.SeatHipWorldCm, FloorMid);
						});
					}

					// Always stage 4 unmistakable clothed MetaHumans directly inside the photographed diner room!
					SpawnStagedMetaHuman(Ctx.World, TEXT("bartender"), 505u,
						SnapFloorPoint(Ctx.World, FloorMid + Fwd * 105.0, Up, 90.0, 140.0),
						-Fwd, Up, FSpaceSystem::Meridian,
						ESpaceLocomotionOverlay::RelaxedWalk, SpaceNpcSlotIds::StandVendorCounter(),
						TEXT("/Game/Animation/Contextual/CA_stand_vendor_counter"), false, 0.0,
						FName(TEXT("prop_drink_glass")), ESpaceConversationMood::Cheerful, false);

					if (DinerSeatSlots.Num() >= 1)
					{
						const FSpaceSmartObjectClaim& SeatA = DinerSeatSlots[0];
						const double HipH = FMath::Clamp(FVector::DotProduct(SeatA.SeatHipWorldCm - FloorMid, Up), 24.0, 82.0);
						const FVector SeatFloorA = SeatA.SeatHipWorldCm - Up * HipH;
						const FName SeatKindA = ASpaceSite::SlotKindMaskToFName(SeatA.SlotKindMask);
						const FString CtxAnimA = (SeatKindA == SpaceNpcSlotIds::SitBarStoolHigh())
							? TEXT("/Game/Animation/Contextual/CA_sit_bar_stool_high")
							: TEXT("/Game/Animation/Contextual/CA_sit_diner_booth");
						SpawnStagedMetaHuman(Ctx.World, TEXT("meridian_citizen_a"), 2425u,
							SeatFloorA, SeatA.FacingWorld, Up, FSpaceSystem::Meridian,
							ESpaceLocomotionOverlay::SeatedDinerEat, SeatKindA,
							CtxAnimA, true, HipH,
							FName(TEXT("prop_noodle_bowl")), ESpaceConversationMood::Cheerful, false);
					}
					else
					{
						SpawnStagedMetaHuman(Ctx.World, TEXT("meridian_citizen_a"), 2425u,
							SnapFloorPoint(Ctx.World, FloorMid - Right * 95.0 - Fwd * 15.0, Up, 90.0, 140.0),
							Right, Up, FSpaceSystem::Meridian,
							ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
							FName(TEXT("prop_noodle_bowl")), ESpaceConversationMood::Cheerful, false);
					}

					if (DinerSeatSlots.Num() >= 2)
					{
						const FSpaceSmartObjectClaim& SeatB = DinerSeatSlots[1];
						const double HipH = FMath::Clamp(FVector::DotProduct(SeatB.SeatHipWorldCm - FloorMid, Up), 24.0, 82.0);
						const FVector SeatFloorB = SeatB.SeatHipWorldCm - Up * HipH;
						const FName SeatKindB = ASpaceSite::SlotKindMaskToFName(SeatB.SlotKindMask);
						const FString CtxAnimB = (SeatKindB == SpaceNpcSlotIds::SitBarStoolHigh())
							? TEXT("/Game/Animation/Contextual/CA_sit_bar_stool_high")
							: TEXT("/Game/Animation/Contextual/CA_sit_diner_booth");
						SpawnStagedMetaHuman(Ctx.World, TEXT("smuggler"), 2627u,
							SeatFloorB, SeatB.FacingWorld, Up, FSpaceSystem::Meridian,
							ESpaceLocomotionOverlay::SeatedBarDrink, SeatKindB,
							CtxAnimB, true, HipH,
							FName(TEXT("prop_drink_glass")), ESpaceConversationMood::Neutral, false);
					}
					else
					{
						SpawnStagedMetaHuman(Ctx.World, TEXT("smuggler"), 2627u,
							SnapFloorPoint(Ctx.World, FloorMid + Right * 95.0 - Fwd * 15.0, Up, 90.0, 140.0),
							-Right, Up, FSpaceSystem::Meridian,
							ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
							FName(TEXT("prop_drink_glass")), ESpaceConversationMood::Neutral, false);
					}

					SpawnStagedMetaHuman(Ctx.World, TEXT("officer"), 812u,
						SnapFloorPoint(Ctx.World, FloorMid - Right * 155.0 + Fwd * 75.0, Up, 90.0, 140.0),
						(Right - Fwd * 0.4).GetSafeNormal(), Up, FSpaceSystem::Meridian,
						ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
						FName(TEXT("prop_datapad")), ESpaceConversationMood::Neutral, false);

					const FVector FocusCm = FloorMid + Up * 112.0;
					PickBestInteriorCameraWithLos(Ctx.World, Room, Up, FocusCm, GState.CamEyeCm, GState.CamTargetCm);
					AddSoftIndoorFillLight(Site, FloorMid + Up * 235.0, FLinearColor(1.0f, 0.92f, 0.80f), 45000.f);
				}
				else
				{
					const FVector Anchor = Site->GetActorLocation();
					GState.CamEyeCm = Anchor - Site->GetActorForwardVector() * 240.0 + Up * 165.0;
					GState.CamTargetCm = Anchor + Up * 120.0;
				}
				GState.CamUp = Up;
				GState.SunBasisFwd = Room.bValid ? Room.RoomFwdWorld : Site->GetActorForwardVector();
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::MosKarranBazaarStreet:
			{
				bDesertLighting = true;
				APlanetActor* DesertWorld = GState.KharisPlanet.IsValid() ? GState.KharisPlanet.Get() : Ctx.Planet;
				GState.ActivePlanet = DesertWorld;
				ASpaceSite* Site = EnsureSiteBuilt(
					Ctx, DesertWorld, GState.MosKarranSite, MosKarranAsset, TEXT("mos_karran_v4"),
					FSpaceSystem::Kharis, TEXT("MOS KARRAN"), 0x202u);
				SetActiveSiteVisible(Site);
				if (!Site)
				{
					break;
				}
				const FVector Up = Site->GetActorUpVector().GetSafeNormal();
				FVector BazaarCm = Site->ToWorld(FVector(0.0, 0.0, 3.5));
				FVector BazaarFwd = Site->GetActorForwardVector().GetSafeNormal();
				if (!Site->PlayerSpot(TEXT("grand_bazaar"), BazaarCm, BazaarFwd)
					&& !Site->PlayerSpot(TEXT("bazaar"), BazaarCm, BazaarFwd)
					&& !Site->PlayerSpot(TEXT("arrivals"), BazaarCm, BazaarFwd)
					&& !Site->Pads().IsEmpty())
				{
					BazaarCm = Site->Pads()[0].CentreCm;
					BazaarFwd = Site->Pads()[0].Nose;
				}
				const FVector Right = FVector::CrossProduct(Up, BazaarFwd).GetSafeNormal();
				const FVector Anchor = SnapFloorPoint(Ctx.World, BazaarCm, Up);

				// Desert-palette MetaHumans (FSpaceSystem::Kharis -> RegionHint="mos_karran")
				SpawnStagedMetaHuman(Ctx.World, TEXT("water_merchant"), 410u,
					SnapFloorPoint(Ctx.World, Anchor + BazaarFwd * 220.0 - Right * 95.0, Up),
					(Right - BazaarFwd * 0.3).GetSafeNormal(), Up, FSpaceSystem::Kharis,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					FName(TEXT("prop_tea_cup")), ESpaceConversationMood::Cheerful, false);
				SpawnStagedMetaHuman(Ctx.World, TEXT("trader"), 404u,
					SnapFloorPoint(Ctx.World, Anchor + BazaarFwd * 240.0 + Right * 30.0, Up),
					(-Right - BazaarFwd * 0.2).GetSafeNormal(), Up, FSpaceSystem::Kharis,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					NAME_None, ESpaceConversationMood::Cheerful, false);
				SpawnStagedMetaHuman(Ctx.World, TEXT("smuggler"), 2628u,
					SnapFloorPoint(Ctx.World, Anchor + BazaarFwd * 330.0 - Right * 35.0, Up),
					(-BazaarFwd + Right * 0.2).GetSafeNormal(), Up, FSpaceSystem::Kharis,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					NAME_None, ESpaceConversationMood::Neutral, true, 128.0);
				SpawnStagedMetaHuman(Ctx.World, TEXT("scrapper"), 315u,
					SnapFloorPoint(Ctx.World, Anchor + BazaarFwd * 410.0 + Right * 155.0, Up),
					(-BazaarFwd - Right * 0.3).GetSafeNormal(), Up, FSpaceSystem::Kharis,
					ESpaceLocomotionOverlay::CarryCargoCrateTwoHand, SpaceNpcSlotIds::StandCratePickupDrop(),
					TEXT("/Game/Animation/Contextual/CA_stand_crate_pickup_drop"), false, 0.0,
					FName(TEXT("prop_cargo_crate")), ESpaceConversationMood::Neutral, true, 108.0);
				SpawnStagedMetaHuman(Ctx.World, TEXT("colonist"), 1111u,
					SnapFloorPoint(Ctx.World, Anchor + BazaarFwd * 450.0 - Right * 145.0, Up),
					(BazaarFwd + Right * 0.25).GetSafeNormal(), Up, FSpaceSystem::Kharis,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					NAME_None, ESpaceConversationMood::Neutral, true, 120.0);

				GState.CamEyeCm = Anchor - BazaarFwd * 220.0 + Right * 45.0 + Up * 165.0;
				GState.CamTargetCm = Anchor + BazaarFwd * 280.0 + Up * 126.0;
				GState.CamUp = Up;
				GState.SunBasisFwd = BazaarFwd;
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::MosKarranCantinaInterior:
			{
				bDesertLighting = true;
				APlanetActor* DesertWorld = GState.KharisPlanet.IsValid() ? GState.KharisPlanet.Get() : Ctx.Planet;
				GState.ActivePlanet = DesertWorld;
				ASpaceSite* Site = EnsureSiteBuilt(
					Ctx, DesertWorld, GState.MosKarranSite, MosKarranAsset, TEXT("mos_karran_v4"),
					FSpaceSystem::Kharis, TEXT("MOS KARRAN"), 0x202u);
				SetActiveSiteVisible(Site);
				if (!Site)
				{
					break;
				}
				const FVector Up = Site->GetActorUpVector().GetSafeNormal();
				const TArray<FString> CantinaArchs = {TEXT("kharis_domed_bazaar_cantina"), TEXT("kharis_cistern_guildhouse"), TEXT("cantina")};
				const TArray<FString> CantinaRoles = {TEXT("kharis_cantina_hall"), TEXT("kharis_booth_alcove"), TEXT("cantina")};
				FResolvedInteriorRoom Room;
				if (ResolveBestInteriorRoom(Site, TEXT("bldg_00235"), CantinaArchs, CantinaRoles, Room))
				{
					if (DesertWorld)
					{
						DesertWorld->AddClearing(
							FTransform(Site->GetActorQuat(), Room.RoomCenterWorldCm),
							FBox(FVector(-1600.0, -1600.0, -800.0), FVector(1600.0, 1600.0, 1600.0)),
							/*bTreesAndRocksOnly=*/true);
					}
					Site->UpdateCityInteriorStreaming(Room.RoomCenterWorldCm);
					GState.CurStreamedInteriorNpcs = Site->StreamedInteriorNpcCount();
					GState.CurVisibleMetaHumans += GState.CurStreamedInteriorNpcs;

					const FVector FloorMid = SnapFloorPoint(Ctx.World, Room.RoomFloorWorldCm, Up, 140.0, 180.0);
					const FVector Fwd = Room.RoomFwdWorld;
					const FVector Right = Room.RoomRightWorld;

					// Always stage 4 desert MetaHumans directly inside the cantina hall (seated cushion tea pair + bartender + smuggler)!
					SpawnStagedMetaHuman(Ctx.World, TEXT("bartender"), 506u,
						SnapFloorPoint(Ctx.World, FloorMid + Fwd * 115.0, Up, 120.0, 140.0),
						-Fwd, Up, FSpaceSystem::Kharis,
						ESpaceLocomotionOverlay::RelaxedWalk, SpaceNpcSlotIds::StandVendorCounter(),
						TEXT("/Game/Animation/Contextual/CA_stand_vendor_counter"), false, 0.0,
						FName(TEXT("prop_tea_cup")), ESpaceConversationMood::Cheerful, false);

					const FVector CushionFloorA = SnapFloorPoint(Ctx.World, FloorMid - Right * 85.0 - Fwd * 10.0, Up, 120.0, 140.0);
					ASpaceNpc* CushionA = SpawnStagedMetaHuman(Ctx.World, TEXT("trader"), 405u,
						CushionFloorA, Right, Up, FSpaceSystem::Kharis,
						ESpaceLocomotionOverlay::SeatedBarDrink, SpaceNpcSlotIds::SitFloorCushion(),
						TEXT("/Game/Animation/Contextual/CA_Sit_FloorCushion"), true, 26.0,
						FName(TEXT("prop_tea_cup")), ESpaceConversationMood::Defensive, false);
					if (CushionA)
					{
						GState.PendingCushionAligns.Add({CushionA, CushionFloorA, 14.0, false});
					}

					const FVector CushionFloorB = SnapFloorPoint(Ctx.World, FloorMid + Right * 85.0 - Fwd * 10.0, Up, 120.0, 140.0);
					ASpaceNpc* CushionB = SpawnStagedMetaHuman(Ctx.World, TEXT("water_merchant"), 412u,
						CushionFloorB, -Right, Up, FSpaceSystem::Kharis,
						ESpaceLocomotionOverlay::SeatedBarDrink, SpaceNpcSlotIds::SitFloorCushion(),
						TEXT("/Game/Animation/Contextual/CA_Sit_FloorCushion"), true, 26.0,
						FName(TEXT("prop_tea_cup")), ESpaceConversationMood::Cheerful, false);
					if (CushionB)
					{
						GState.PendingCushionAligns.Add({CushionB, CushionFloorB, 14.0, false});
					}

					SpawnStagedMetaHuman(Ctx.World, TEXT("smuggler"), 2629u,
						SnapFloorPoint(Ctx.World, FloorMid - Right * 155.0 + Fwd * 75.0, Up, 120.0, 140.0),
						(Right - Fwd * 0.4).GetSafeNormal(), Up, FSpaceSystem::Kharis,
						ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
						NAME_None, ESpaceConversationMood::Neutral, false);

					const FVector FocusCm = FloorMid + Up * 105.0;
					PickBestInteriorCameraWithLos(Ctx.World, Room, Up, FocusCm, GState.CamEyeCm, GState.CamTargetCm);
					AddSoftIndoorFillLight(Site, FloorMid + Up * 230.0, FLinearColor(1.0f, 0.80f, 0.50f), 45000.f);
				}
				else
				{
					const FVector Anchor = Site->GetActorLocation();
					GState.CamEyeCm = Anchor - Site->GetActorForwardVector() * 240.0 + Up * 160.0;
					GState.CamTargetCm = Anchor + Up * 115.0;
				}
				GState.CamUp = Up;
				GState.SunBasisFwd = Room.bValid ? Room.RoomFwdWorld : Site->GetActorForwardVector();
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::ArdenOutpostCourtyard:
			{
				ASpaceSite* Site = EnsureSiteBuilt(
					Ctx, Ctx.Planet, GState.OutpostSite, OutpostAsset, FString(),
					FSpaceSystem::Outpost, TEXT("ARDEN OUTPOST"), 0x303u);
				SetActiveSiteVisible(Site);
				if (!Site)
				{
					break;
				}
				const FVector Up = Site->GetActorUpVector().GetSafeNormal();
				ASpaceShip::FPad Pad;
				if (!Site->Pads().IsEmpty())
				{
					Pad = Site->Pads()[0];
				}
				else
				{
					Pad.CentreCm = Site->GetActorLocation();
					Pad.Up = Up;
					Pad.Nose = Site->GetActorForwardVector().GetSafeNormal();
					Pad.SizeM = 34.0;
				}
				const FVector Fwd = Pad.Nose.GetSafeNormal(UE_SMALL_NUMBER, Site->GetActorForwardVector());
				const FVector Right = FVector::CrossProduct(Up, Fwd).GetSafeNormal();

				SpaceShips::LoadBuilt();
				const FString ShipId = SpaceShips::Has(TEXT("wyvern_v7")) ? TEXT("wyvern_v7") : TEXT("wyvern");
				FActorSpawnParameters ShipParams;
				ShipParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				ASpaceShip* DockedShip = Ctx.World->SpawnActor<ASpaceShip>(
					Pad.CentreCm, FRotationMatrix::MakeFromXZ(Fwd, Up).Rotator(), ShipParams);
				if (DockedShip)
				{
					DockedShip->SetClass(ShipId);
					DockedShip->AddPad(Pad);
					DockedShip->ParkOnPad(Ctx.Planet, Pad);
					DockedShip->SnapParts(1.0, 0.0);
					DockedShip->SetLightChannel(ASpaceShip::ELightChannel::NavStrobes, 1);
					GState.StagedShip = DockedShip;
				}

				const FVector ApronAnchor = SnapFloorPoint(Ctx.World, Pad.CentreCm - Fwd * 2050.0 + Right * 750.0, Up);
				SpawnStagedMetaHuman(Ctx.World, TEXT("mechanic"), 303u,
					SnapFloorPoint(Ctx.World, ApronAnchor + Right * 130.0 + Fwd * 160.0, Up),
					Fwd, Up, FSpaceSystem::Outpost,
					ESpaceLocomotionOverlay::OperateWallPanel, SpaceNpcSlotIds::StandWorkbenchRepair(),
					TEXT("/Game/Animation/Contextual/CA_stand_workbench_repair"), false, 0.0,
					FName(TEXT("prop_wrench")), ESpaceConversationMood::Neutral, false);
				SpawnStagedMetaHuman(Ctx.World, TEXT("guard"), 707u,
					SnapFloorPoint(Ctx.World, ApronAnchor - Right * 120.0 + Fwd * 200.0, Up),
					(Fwd + Right * 0.25).GetSafeNormal(), Up, FSpaceSystem::Outpost,
					ESpaceLocomotionOverlay::ArmedPatrolRifleLow, NAME_None, FString(), false, 0.0,
					FName(TEXT("weapon_rifle")), ESpaceConversationMood::Defensive, true, 130.0);
				SpawnStagedMetaHuman(Ctx.World, TEXT("officer"), 809u,
					SnapFloorPoint(Ctx.World, ApronAnchor + Fwd * 280.0 - Right * 10.0, Up),
					(-Fwd + Right * 0.2).GetSafeNormal(), Up, FSpaceSystem::Outpost,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					FName(TEXT("prop_clipboard")), ESpaceConversationMood::Neutral, false);
				SpawnStagedMetaHuman(Ctx.World, TEXT("engineer"), 909u,
					SnapFloorPoint(Ctx.World, ApronAnchor + Fwd * 360.0 + Right * 170.0, Up),
					(-Right).GetSafeNormal(), Up, FSpaceSystem::Outpost,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					FName(TEXT("prop_datapad")), ESpaceConversationMood::Neutral, true, 125.0);

				GState.CamEyeCm = ApronAnchor - Fwd * 280.0 - Right * 140.0 + Up * 185.0;
				GState.CamTargetCm = ApronAnchor + Fwd * 290.0 + Right * 40.0 + Up * 130.0;
				GState.CamUp = Up;
				GState.SunBasisFwd = Fwd;
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::ShipCockpitAndCrew:
			{
				ASpaceSite* Site = EnsureSiteBuilt(
					Ctx, Ctx.Planet, GState.MeridianSite, MeridianAsset, TEXT("meridian_v11"),
					FSpaceSystem::Meridian, TEXT("PORT MERIDIAN"), 0x101u);
				SetActiveSiteVisible(Site);
				if (!Site)
				{
					break;
				}
				const FVector Up = Site->GetActorUpVector().GetSafeNormal();
				ASpaceShip::FPad Pad;
				if (Site->Pads().Num() > 1)
				{
					Pad = Site->Pads()[1];
				}
				else if (!Site->Pads().IsEmpty())
				{
					Pad = Site->Pads()[0];
				}
				else
				{
					Pad.CentreCm = Site->GetActorLocation();
					Pad.Up = Up;
					Pad.Nose = Site->GetActorForwardVector().GetSafeNormal();
					Pad.SizeM = 34.0;
				}
				const FVector Fwd = Pad.Nose.GetSafeNormal(UE_SMALL_NUMBER, Site->GetActorForwardVector());

				SpaceShips::LoadBuilt();
				const FString ShipId = SpaceShips::Has(TEXT("wyvern_v7")) ? TEXT("wyvern_v7") : TEXT("wyvern");
				FActorSpawnParameters ShipParams;
				ShipParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				ASpaceShip* Wyvern = Ctx.World->SpawnActor<ASpaceShip>(
					Pad.CentreCm, FRotationMatrix::MakeFromXZ(Fwd, Up).Rotator(), ShipParams);
				if (Wyvern)
				{
					Wyvern->SetClass(ShipId);
					Wyvern->AddPad(Pad);
					Wyvern->ParkOnPad(Ctx.Planet, Pad);
					Wyvern->SnapParts(1.0, 0.0);
					Wyvern->SetPowerPlantOnline(true);
					Wyvern->SetEnginesOnline(true);
					Wyvern->SetShieldsOnline(true);
					Wyvern->SetWeaponsOnline(true);
					Wyvern->SetPowerTriangle(2, 2, 2);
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
					GState.StagedShip = Wyvern;

					const FSpaceShipClass& ShipSpec = Wyvern->Class();
					const FVector ShipUp = Wyvern->GetActorUpVector().GetSafeNormal();
					const FVector ShipFwd = Wyvern->GetActorForwardVector().GetSafeNormal();

					// Frame inside the Wyvern V7 cockpit from starboard-aft 3/4 clearing the headrest bolster
					GState.CamEyeCm = Wyvern->FromShipM(ShipSpec.EyeM + FVector(-1.28, 0.76, 0.22));
					GState.CamTargetCm = Wyvern->FromShipM(ShipSpec.EyeM + FVector(1.65, -0.04, -0.10));
					GState.CamUp = ShipUp;
					GState.SunBasisFwd = ShipFwd;
					GState.SunBasisUp = ShipUp;

					// Seat Pilot (Station 0, HOTAS) & Co-Pilot/Officer (Station 1) using SpaceShipSystemsShowcase's exact
					// calibrated SpawnSeatedBridgeCrew setup (zero headrest/backrest clip, zero non-existent clip paths!).
					const double TargetPilotEyeCm = FMath::Clamp((ShipSpec.EyeM.Z - ShipSpec.SeatM.Z) * 100.0, 126.0, 134.0);
					const FVector PilotFloorCm = Wyvern->FromShipM(ShipSpec.SeatM + FVector(0.14, 0.0, 0.0));
					ASpaceNpc* PilotNpc = SpawnSeatedShipCrewMember(
						Ctx.World, Wyvern, TEXT("pilot"), 101u, 0,
						ShipSpec.SeatM, FVector::ForwardVector, GState.CamEyeCm);
					if (PilotNpc)
					{
						GState.PendingCrewBindings.Add({PilotNpc, 0, PilotFloorCm, TargetPilotEyeCm, false});
					}

					FVector EngSeatM = ShipSpec.SeatM + FVector(-1.35, -0.68, 0.0);
					FVector EngFaceLocal = FVector::ForwardVector;
					for (const FSpacePostSpec& Post : ShipSpec.Posts)
					{
						if (Post.Role.Contains(TEXT("engineer"), ESearchCase::IgnoreCase)
							|| Post.Role.Contains(TEXT("copilot"), ESearchCase::IgnoreCase)
							|| Post.Role.Contains(TEXT("nav"), ESearchCase::IgnoreCase))
						{
							EngSeatM = Post.bSeat ? Post.SeatM : Post.AtM;
							EngFaceLocal = Post.Faces.IsNearlyZero() ? FVector::ForwardVector : Post.Faces.GetSafeNormal();
							break;
						}
					}
					const FVector EngFloorCm = Wyvern->FromShipM(EngSeatM + EngFaceLocal.GetSafeNormal() * 0.14);
					ASpaceNpc* EngNpc = SpawnSeatedShipCrewMember(
						Ctx.World, Wyvern, TEXT("officer"), 810u, 1,
						EngSeatM, EngFaceLocal, GState.CamEyeCm);
					if (EngNpc)
					{
						GState.PendingCrewBindings.Add({EngNpc, 1, EngFloorCm, 130.0, false});
					}

					// Subtle realistic cockpit ambient fill (<= 4500 lm) preserving dark Star Citizen titanium walls & glowing cyan MFDs
					AddSoftIndoorFillLight(Site, Wyvern->FromShipM(ShipSpec.SeatM + FVector(-0.35, 0.25, 1.75)),
						FLinearColor(0.84f, 0.93f, 1.0f), 4500.f);
				}
				break;
			}

			case EWorldLifeShotId::LiveAiTrafficOverMeridian:
			{
				ASpaceSite* Site = EnsureSiteBuilt(
					Ctx, Ctx.Planet, GState.MeridianSite, MeridianAsset, TEXT("meridian_v11"),
					FSpaceSystem::Meridian, TEXT("PORT MERIDIAN"), 0x101u);
				SetActiveSiteVisible(Site);
				if (!Site)
				{
					break;
				}
				const FVector Up = Site->GetActorUpVector().GetSafeNormal();
				FVector PadCenterCm = Site->GetActorLocation();
				FVector PadFwd = Site->GetActorForwardVector().GetSafeNormal();
				if (!Site->Pads().IsEmpty())
				{
					PadCenterCm = Site->Pads()[0].CentreCm;
					PadFwd = Site->Pads()[0].Nose.GetSafeNormal(UE_SMALL_NUMBER, PadFwd);
				}
				const FVector Right = FVector::CrossProduct(Up, PadFwd).GetSafeNormal();

				struct FCorridorLaunch
				{
					const TCHAR* ClassId;
					ESpaceFaction Faction;
					FVector StartOffsetM;
					FVector MidOffsetM;
					FVector EndOffsetM;
					double SpeedCmS;
				};
				const FCorridorLaunch Launches[] = {
					{TEXT("wyvern_v7"),  ESpaceFaction::Concord,     FVector(42.0, -55.0, 26.0),  FVector(58.0,  22.0, 29.0),  FVector(95.0,  160.0, 44.0), 1800.0},
					{TEXT("shrike_v7"),  ESpaceFaction::Freeholders, FVector(82.0,  68.0, 44.0),  FVector(64.0, -18.0, 48.0),  FVector(30.0, -170.0, 62.0), 2100.0},
					{TEXT("kestrel_v7"), ESpaceFaction::Guild,       FVector(125.0, -28.0, 68.0), FVector(96.0,  46.0, 56.0),  FVector(55.0,  180.0, 46.0), 2300.0},
					{TEXT("halcyon_v7"), ESpaceFaction::Combine,     FVector(165.0,  45.0, 92.0), FVector(138.0, -65.0, 88.0), FVector(105.0, -220.0, 96.0), 1950.0},
				};

				for (const FCorridorLaunch& L : Launches)
				{
					const auto ToCm = [&](const FVector& OffM) -> FVector
					{
						return PadCenterCm + PadFwd * (OffM.X * 100.0) + Right * (OffM.Y * 100.0) + Up * (OffM.Z * 100.0);
					};
					TArray<FVector> Wps = {ToCm(L.StartOffsetM), ToCm(L.MidOffsetM), ToCm(L.EndOffsetM)};
					FActorSpawnParameters VisParams;
					VisParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					ASpaceVisitor* Vis = Ctx.World->SpawnActor<ASpaceVisitor>(Wps[0], FRotator::ZeroRotator, VisParams);
					if (Vis)
					{
						Vis->FlyCorridor(L.ClassId, L.Faction, Wps, Up, L.SpeedCmS, true);
						GState.StagedTraffic.Add(Vis);
						++GState.CurMovingTrafficShips;
						if (Vis->HasPilot())
						{
							++GState.CurMovingTrafficPilots;
							++GState.CurVisibleMetaHumans;
							if (Vis->PilotRole().Contains(TEXT("officer")))
							{
								GState.bCurHasNavalOfficer = true;
							}
							if (Vis->PilotRole().Contains(TEXT("smuggler")))
							{
								GState.bCurHasSmuggler = true;
							}
						}
					}
				}

				const FVector ApronWatchCm = SnapFloorPoint(Ctx.World, PadCenterCm - PadFwd * 900.0 + Right * 220.0, Up);
				SpawnStagedMetaHuman(Ctx.World, TEXT("dock_master"), 203u,
					ApronWatchCm, PadFwd, Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					FName(TEXT("prop_datapad")), ESpaceConversationMood::Neutral, false);
				SpawnStagedMetaHuman(Ctx.World, TEXT("officer"), 811u,
					SnapFloorPoint(Ctx.World, ApronWatchCm + Right * 150.0 + PadFwd * 80.0, Up),
					(PadFwd - Right * 0.2).GetSafeNormal(), Up, FSpaceSystem::Meridian,
					ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(), false, 0.0,
					NAME_None, ESpaceConversationMood::Neutral, false);

				GState.CamEyeCm = PadCenterCm - PadFwd * 2400.0 - Right * 400.0 + Up * 1150.0;
				GState.CamTargetCm = PadCenterCm + PadFwd * 7500.0 + Up * 3600.0;
				GState.CamUp = Up;
				GState.SunBasisFwd = PadFwd;
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::AlignDinerBooth:
			{
				FVector SlabTop, Fwd, Right, Up;
				EnsureAlignmentStudioBasis(Ctx, SlabTop, Fwd, Right, Up);
				const FQuat PropQuat = FRotationMatrix::MakeFromZX(Up, Fwd).ToQuat();
				const FString PartId = TEXT("mkf_padded_booth_table_4m");
				const FVector Scale = ASpaceSite::ComputeCalibratedPropScale(PartId, 1.0);
				const FTransform PropXf(PropQuat, SlabTop, Scale);
				SpawnStudioStaticMesh(Ctx.World,
					TEXT("/Game/Art/Modular/MicroKitFrontier/SM_mkf_padded_booth_table_4m.SM_mkf_padded_booth_table_4m"),
					PropXf, true);
				GState.AlignRegistry.RegisterSitePropInstance(TEXT("NpcAlign"), 1, PartId, PropXf, true);

				TArray<int32> SlotIds;
				GState.AlignRegistry.GetBuildingSlotIds(TEXT("NpcAlign"), 1, SlotIds);
				int32 Claimant = 1001;
				for (const int32 Sid : SlotIds)
				{
					FSpaceSmartObjectClaim Info;
					if (!GState.AlignRegistry.GetSlotInfo(Sid, Info)) continue;
					if (Info.SlotName == TEXT("booth_left_outer"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("smuggler"), 701u);
					}
					else if (Info.SlotName == TEXT("booth_right_outer"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("trader"), 401u);
					}
					else if (Info.SlotName == TEXT("booth_left_inner"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("colonist"), 201u);
					}
				}

				// Warm diner overhead fill light shining cleanly onto booth tabletop & faces (zero dark silhouette!)
				if (GState.StagedStaticActors.Num() > 0 && GState.StagedStaticActors[0].IsValid())
				{
					AActor* StudioHost = GState.StagedStaticActors[0].Get();
					UPointLightComponent* BoothFill = NewObject<UPointLightComponent>(StudioHost);
					BoothFill->SetupAttachment(StudioHost->GetRootComponent());
					BoothFill->SetMobility(EComponentMobility::Movable);
					BoothFill->SetWorldLocation(SlabTop + Right * 155.0 + Up * 185.0);
					BoothFill->SetIntensityUnits(ELightUnits::Lumens);
					BoothFill->SetIntensity(9500.f);
					BoothFill->SetLightColor(FLinearColor(1.0f, 0.94f, 0.84f));
					BoothFill->SetAttenuationRadius(1200.f);
					BoothFill->SetSourceRadius(75.f);
					BoothFill->SetCastShadows(false);
					BoothFill->RegisterComponent();
					GState.ShotFillLight = BoothFill;
				}

				GState.CamEyeCm = SlabTop + Right * 345.0 - Fwd * 75.0 + Up * 124.0;
				GState.CamTargetCm = SlabTop + Right * 10.0 + Up * 82.0;
				GState.CamUp = Up;
				GState.SunBasisFwd = Right;
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::AlignCafeChairTable:
			{
				FVector SlabTop, Fwd, Right, Up;
				EnsureAlignmentStudioBasis(Ctx, SlabTop, Fwd, Right, Up);
				const FQuat PropQuat = FRotationMatrix::MakeFromZX(Up, Fwd).ToQuat();
				const FString PartId = TEXT("mkhs_executive_conference_table_5m");
				const FVector Scale = ASpaceSite::ComputeCalibratedPropScale(PartId, 1.0);
				const FTransform PropXf(PropQuat, SlabTop, Scale);
				SpawnStudioStaticMesh(Ctx.World,
					TEXT("/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_executive_conference_table_5m.SM_mkhs_executive_conference_table_5m"),
					PropXf, true);
				GState.AlignRegistry.RegisterSitePropInstance(TEXT("NpcAlign"), 2, PartId, PropXf, true);

				TArray<int32> SlotIds;
				GState.AlignRegistry.GetBuildingSlotIds(TEXT("NpcAlign"), 2, SlotIds);
				int32 Claimant = 2001;
				for (const int32 Sid : SlotIds)
				{
					FSpaceSmartObjectClaim Info;
					if (!GState.AlignRegistry.GetSlotInfo(Sid, Info)) continue;
					if (Info.SlotName == TEXT("conf_south_2"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("officer"), 802u);
					}
					else if (Info.SlotName == TEXT("conf_north_2"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("colonist"), 202u);
					}
				}

				GState.CamEyeCm = SlabTop + Fwd * 425.0 + Right * 145.0 + Up * 128.0;
				GState.CamTargetCm = SlabTop + Fwd * 140.0 + Up * 80.0;
				GState.CamUp = Up;
				GState.SunBasisFwd = (GState.CamEyeCm - GState.CamTargetCm).GetSafeNormal();
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::AlignBarstoolCantina:
			{
				FVector SlabTop, Fwd, Right, Up;
				EnsureAlignmentStudioBasis(Ctx, SlabTop, Fwd, Right, Up);
				const FQuat PropQuat = FRotationMatrix::MakeFromZX(Up, Fwd).ToQuat();
				const FString PartId = TEXT("fs_int_bar_counter_4m");
				const FVector Scale = ASpaceSite::ComputeCalibratedPropScale(PartId, 1.0);
				const FTransform PropXf(PropQuat, SlabTop, Scale);
				SpawnStudioStaticMesh(Ctx.World,
					TEXT("/Game/Art/Modular/FrontierShanty/SM_fs_int_bar_counter_4m.SM_fs_int_bar_counter_4m"),
					PropXf, true);
				GState.AlignRegistry.RegisterSitePropInstance(TEXT("NpcAlign"), 3, PartId, PropXf, true);

				TArray<int32> SlotIds;
				GState.AlignRegistry.GetBuildingSlotIds(TEXT("NpcAlign"), 3, SlotIds);
				int32 Claimant = 3001;
				for (const int32 Sid : SlotIds)
				{
					FSpaceSmartObjectClaim Info;
					if (!GState.AlignRegistry.GetSlotInfo(Sid, Info)) continue;
					if (Info.SlotName == TEXT("bar_stool_0"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("smuggler"), 703u);
					}
					else if (Info.SlotName == TEXT("bar_stool_1"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("engineer"), 303u);
					}
					else if (Info.SlotName == TEXT("bartender_station"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("trader"), 403u);
					}
				}

				GState.CamEyeCm = SlabTop - Fwd * 315.0 - Right * 240.0 + Up * 132.0;
				GState.CamTargetCm = SlabTop - Fwd * 35.0 - Right * 45.0 + Up * 94.0;
				GState.CamUp = Up;
				GState.SunBasisFwd = (GState.CamEyeCm - GState.CamTargetCm).GetSafeNormal();
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::AlignBehindBarCounter:
			{
				FVector SlabTop, Fwd, Right, Up;
				EnsureAlignmentStudioBasis(Ctx, SlabTop, Fwd, Right, Up);
				const FQuat PropQuat = FRotationMatrix::MakeFromZX(Up, Fwd).ToQuat();
				const FString PartId = TEXT("mkhs_upscale_cocktail_bar_4m");
				const FVector Scale = ASpaceSite::ComputeCalibratedPropScale(PartId, 1.0);
				const FTransform PropXf(PropQuat, SlabTop, Scale);
				SpawnStudioStaticMesh(Ctx.World,
					TEXT("/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_upscale_cocktail_bar_4m.SM_mkhs_upscale_cocktail_bar_4m"),
					PropXf, false);
				GState.AlignRegistry.RegisterSitePropInstance(TEXT("NpcAlign"), 4, PartId, PropXf, true);

				TArray<int32> SlotIds;
				GState.AlignRegistry.GetBuildingSlotIds(TEXT("NpcAlign"), 4, SlotIds);
				int32 Claimant = 4001;
				for (const int32 Sid : SlotIds)
				{
					FSpaceSmartObjectClaim Info;
					if (!GState.AlignRegistry.GetSlotInfo(Sid, Info)) continue;
					if (Info.SlotName == TEXT("bartender_station"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("trader"), 404u);
					}
					else if (Info.SlotName == TEXT("bar_stool_2"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("officer"), 804u);
					}
				}

				GState.CamEyeCm = SlabTop - Fwd * 165.0 + Right * 225.0 + Up * 140.0;
				GState.CamTargetCm = SlabTop + Fwd * 20.0 - Right * 10.0 + Up * 112.0;
				GState.CamUp = Up;
				GState.SunBasisFwd = (GState.CamEyeCm - GState.CamTargetCm).GetSafeNormal();
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::AlignStreetBench:
			{
				FVector SlabTop, Fwd, Right, Up;
				EnsureAlignmentStudioBasis(Ctx, SlabTop, Fwd, Right, Up);
				const FQuat PropQuat = FRotationMatrix::MakeFromZX(Up, Fwd).ToQuat();
				const FString PartId = TEXT("mkf_civic_planter_bench_4m");
				const FVector Scale = ASpaceSite::ComputeCalibratedPropScale(PartId, 1.0);
				const FTransform PropXf(PropQuat, SlabTop, Scale);
				SpawnStudioStaticMesh(Ctx.World,
					TEXT("/Game/Art/Modular/MicroKitFrontier/SM_mkf_civic_planter_bench_4m.SM_mkf_civic_planter_bench_4m"),
					PropXf, true);
				GState.AlignRegistry.RegisterSitePropInstance(TEXT("NpcAlign"), 5, PartId, PropXf, true);

				TArray<int32> SlotIds;
				GState.AlignRegistry.GetBuildingSlotIds(TEXT("NpcAlign"), 5, SlotIds);
				int32 Claimant = 5001;
				for (const int32 Sid : SlotIds)
				{
					FSpaceSmartObjectClaim Info;
					if (!GState.AlignRegistry.GetSlotInfo(Sid, Info)) continue;
					if (Info.SlotName == TEXT("bench_seat_0"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("colonist"), 205u);
					}
					else if (Info.SlotName == TEXT("bench_seat_1"))
					{
						FSpaceSmartObjectClaim Claim;
						if (GState.AlignRegistry.ClaimSlotById(Sid, Claimant++, Claim))
							SpawnAlignedNpcOnClaim(Ctx.World, Claim, SlabTop, Up, TEXT("engineer"), 305u);
					}
				}

				GState.CamEyeCm = SlabTop - Fwd * 235.0 + Right * 215.0 + Up * 108.0;
				GState.CamTargetCm = SlabTop - Fwd * 65.0 + Right * 45.0 + Up * 76.0;
				GState.CamUp = Up;
				GState.SunBasisFwd = (GState.CamEyeCm - GState.CamTargetCm).GetSafeNormal();
				GState.SunBasisUp = Up;
				break;
			}

			case EWorldLifeShotId::AlignWalkStandOutfits:
			{
				FVector SlabTop, Fwd, Right, Up;
				EnsureAlignmentStudioBasis(Ctx, SlabTop, Fwd, Right, Up);
				struct FLineupSpec
				{
					const TCHAR* Role;
					uint32 Seed;
					double FwdCm;
					bool bWalk;
					double Speed;
				};
				const FLineupSpec Lineup[] = {
					{TEXT("officer"),  806u, -144.0, false, 0.0},
					{TEXT("smuggler"), 706u,  -72.0, true,  135.0},
					{TEXT("engineer"), 306u,    0.0, false, 0.0},
					{TEXT("colonist"), 206u,   72.0, true,  130.0},
					{TEXT("trader"),   406u,  144.0, false, 0.0},
				};
				for (const FLineupSpec& L : Lineup)
				{
					SpawnStagedMetaHuman(
						Ctx.World, L.Role, L.Seed,
						SlabTop + Fwd * L.FwdCm, Right, Up, FSpaceSystem::Meridian,
						ESpaceLocomotionOverlay::RelaxedWalk, NAME_None, FString(),
						false, 0.0, NAME_None, ESpaceConversationMood::Neutral, L.bWalk, L.Speed);
				}

				GState.CamEyeCm = SlabTop + Right * 525.0 + Up * 116.0;
				GState.CamTargetCm = SlabTop + Up * 94.0;
				GState.CamUp = Up;
				GState.SunBasisFwd = (GState.CamEyeCm - GState.CamTargetCm).GetSafeNormal();
				GState.SunBasisUp = Up;
				break;
			}
			}

			PositionShowcaseCamera(Ctx, Shot);
			UpdateDirectionalSun(Ctx, GState.CamEyeCm, GState.SunBasisFwd, GState.SunBasisUp, Shot.SunElevDeg, Shot.SunAzimuthOffsetDeg, bDesertLighting);
		}

		static void WriteWorldLifeReport(const FSpaceKitShowcaseContext& Ctx)
		{
			const bool bAlignMode = IsNpcAlignmentShowcaseRequested();
			TSharedRef<FJsonObject> Root = MakeShared<FJsonObject>();
			Root->SetStringField(TEXT("showcase"), bAlignMode ? TEXT("npc_alignment") : TEXT("world_life"));
			Root->SetNumberField(TEXT("expected_shots"), ExpectedShotCount());
			Root->SetNumberField(TEXT("shots_captured"), GState.ShotsCaptured);
			Root->SetNumberField(TEXT("failures"), Ctx.TestFailures);
			Root->SetNumberField(TEXT("sit_astride_smart_object_calls"), USpaceAnimInstance::GetSitAstrideSmartObjectCallCount());
			Root->SetNumberField(TEXT("straighten_spine_metahuman_calls"), USpaceAnimInstance::GetStraightenSpineMetaHumanCallCount());

			int32 TotalAudited = 0;
			int32 TotalFloating = 0;
			int32 TotalWallClip = 0;
			int32 TotalOutfitDropout = 0;
			TArray<TSharedPtr<FJsonValue>> ShotsArr;
			for (const FWorldLifeShotMetric& M : GState.Metrics)
			{
				TotalAudited += M.AuditedNpcs;
				TotalFloating += M.FloatingNpcs;
				TotalWallClip += M.WallClipNpcs;
				TotalOutfitDropout += M.OutfitDropoutNpcs;

				TSharedRef<FJsonObject> Entry = MakeShared<FJsonObject>();
				Entry->SetStringField(TEXT("file"), M.FileName);
				Entry->SetStringField(TEXT("label"), M.Label);
				Entry->SetBoolField(TEXT("ok"), M.bOk);
				Entry->SetNumberField(TEXT("visible_metahumans"), M.VisibleMetaHumans);
				Entry->SetNumberField(TEXT("streamed_interior_npcs"), M.StreamedInteriorNpcs);
				Entry->SetNumberField(TEXT("moving_traffic_ships"), M.MovingTrafficShips);
				Entry->SetNumberField(TEXT("moving_traffic_pilots"), M.MovingTrafficPilots);
				Entry->SetNumberField(TEXT("metahumans_in_frustum_70deg"), M.MetaHumansInFrustum70Deg);
				Entry->SetNumberField(TEXT("metahumans_los_visible"), M.MetaHumansLosVisible);
				Entry->SetNumberField(TEXT("audited_npcs"), M.AuditedNpcs);
				Entry->SetNumberField(TEXT("floating_npcs"), M.FloatingNpcs);
				Entry->SetNumberField(TEXT("wall_clip_npcs"), M.WallClipNpcs);
				Entry->SetNumberField(TEXT("outfit_dropout_npcs"), M.OutfitDropoutNpcs);
				Entry->SetNumberField(TEXT("sun_elev_above_site_deg"), M.SunElevAboveSiteDeg);
				Entry->SetNumberField(TEXT("sun_intensity_lux"), M.SunIntensityLux);
				Entry->SetNumberField(TEXT("target_ev100"), M.TargetEV100);
				Entry->SetBoolField(TEXT("has_naval_officer"), M.bHasNavalOfficer);
				Entry->SetBoolField(TEXT("has_smuggler"), M.bHasSmuggler);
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
			Root->SetNumberField(TEXT("total_audited_npcs"), TotalAudited);
			Root->SetNumberField(TEXT("total_floating_npcs"), TotalFloating);
			Root->SetNumberField(TEXT("total_wall_clip_npcs"), TotalWallClip);
			Root->SetNumberField(TEXT("total_outfit_dropout_npcs"), TotalOutfitDropout);
			Root->SetArrayField(TEXT("shots"), ShotsArr);

			FString JsonOut;
			const TSharedRef<TJsonWriter<>> Writer = TJsonWriterFactory<>::Create(&JsonOut);
			FJsonSerializer::Serialize(Root, Writer);

			const FString PrimaryDir = Ctx.ShotDir.IsEmpty() ? ShotDirectory() : Ctx.ShotDir;
			const FString ReportsDir = FPaths::ProjectSavedDir() / TEXT("Reports");
			IFileManager::Get().MakeDirectory(*PrimaryDir, true);
			IFileManager::Get().MakeDirectory(*ReportsDir, true);
			const FString ReportName = bAlignMode ? TEXT("npc_alignment_report.json") : TEXT("world_life_report.json");
			FFileHelper::SaveStringToFile(JsonOut, *(PrimaryDir / ReportName));
			FFileHelper::SaveStringToFile(JsonOut, *(ReportsDir / ReportName));
		}

		static void InitializeShowcase(FSpaceKitShowcaseContext& Ctx)
		{
			GState = FWorldLifeState();
			GState.bInitialized = true;
			GState.LastTickFrame = GFrameCounter;

			USpaceAnimInstance::ResetPipelineTelemetryCounters();

			if (Ctx.World)
			{
				for (TActorIterator<APlanetActor> It(Ctx.World); It; ++It)
				{
					APlanetActor* Body = *It;
					if (Body && Body != Ctx.Planet && Body->GetName().Contains(TEXT("Kharis"), ESearchCase::IgnoreCase))
					{
						GState.KharisPlanet = Body;
						break;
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

			if (IsNpcAlignmentShowcaseRequested())
			{
				GState.Shots = {
					{EWorldLifeShotId::AlignDinerBooth,       GAlignShotFiles[0], GAlignShotLabels[0], 46.0f, 10.6f, 30.0,  0.0, false},
					{EWorldLifeShotId::AlignCafeChairTable,   GAlignShotFiles[1], GAlignShotLabels[1], 46.0f, 11.4f, 38.0, 32.0, false},
					{EWorldLifeShotId::AlignBarstoolCantina,  GAlignShotFiles[2], GAlignShotLabels[2], 46.0f, 11.4f, 38.0, 32.0, false},
					{EWorldLifeShotId::AlignBehindBarCounter, GAlignShotFiles[3], GAlignShotLabels[3], 46.0f, 11.4f, 38.0, 32.0, false},
					{EWorldLifeShotId::AlignStreetBench,      GAlignShotFiles[4], GAlignShotLabels[4], 46.0f, 11.4f, 38.0, 32.0, false},
					{EWorldLifeShotId::AlignWalkStandOutfits, GAlignShotFiles[5], GAlignShotLabels[5], 48.0f, 11.4f, 38.0, 28.0, false},
				};
				return;
			}

			// Crisp +38 deg sunny daylight elevation on all outdoor shots, calibrated EV100 indoors & outdoors!
			GState.Shots = {
				{EWorldLifeShotId::MeridianCivicPlaza,        GShotFiles[0], GShotLabels[0], 50.0f, 11.4f, 38.0, -124.0, false},
				{EWorldLifeShotId::MeridianCommercialStreet,  GShotFiles[1], GShotLabels[1], 52.0f, 11.2f, 38.0, -110.0, false},
				{EWorldLifeShotId::MeridianDinerInterior,     GShotFiles[2], GShotLabels[2], 62.0f,  8.8f, 32.0, -120.0, true},
				{EWorldLifeShotId::MosKarranBazaarStreet,     GShotFiles[3], GShotLabels[3], 52.0f, 11.6f, 38.0, -130.0, false},
				{EWorldLifeShotId::MosKarranCantinaInterior,  GShotFiles[4], GShotLabels[4], 60.0f,  8.6f, 28.0, -115.0, true},
				{EWorldLifeShotId::ArdenOutpostCourtyard,     GShotFiles[5], GShotLabels[5], 54.0f, 11.4f, 38.0, -118.0, false},
				{EWorldLifeShotId::ShipCockpitAndCrew,        GShotFiles[6], GShotLabels[6], 64.0f,  9.4f, 36.0,  -52.0, true},
				{EWorldLifeShotId::LiveAiTrafficOverMeridian, GShotFiles[7], GShotLabels[7], 56.0f, 11.5f, 38.0, -128.0, false},
			};
		}
	} // anonymous namespace

	bool IsRequested()
	{
		return FParse::Param(FCommandLine::Get(), TEXT("PlanetWorldLifeShowcase"))
			|| FParse::Param(FCommandLine::Get(), TEXT("WorldLifeShowcase"))
			|| IsNpcAlignmentShowcaseRequested();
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
		return IsNpcAlignmentShowcaseRequested() ? NpcAlignShotTotal : WorldLifeShotTotal;
	}

	const TCHAR* ShotFileName(const int32 Index)
	{
		if (IsNpcAlignmentShowcaseRequested())
		{
			return (Index >= 0 && Index < NpcAlignShotTotal) ? GAlignShotFiles[Index] : TEXT("");
		}
		return (Index >= 0 && Index < WorldLifeShotTotal) ? GShotFiles[Index] : TEXT("");
	}

	const TCHAR* ShotLabel(const int32 Index)
	{
		if (IsNpcAlignmentShowcaseRequested())
		{
			return (Index >= 0 && Index < NpcAlignShotTotal) ? GAlignShotLabels[Index] : TEXT("");
		}
		return (Index >= 0 && Index < WorldLifeShotTotal) ? GShotLabels[Index] : TEXT("");
	}

	void Reset()
	{
		DestroyShotTransients();
		GState = FWorldLifeState();
	}

	void Tick(FSpaceKitShowcaseContext& Ctx, const float DeltaSeconds)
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
			InitializeShowcase(Ctx);
		}

		if (GState.ShotIdx >= GState.Shots.Num())
		{
			if (!GState.bCleanedUp)
			{
				GState.bCleanedUp = true;
				DestroyShotTransients();
				RestoreExposureAndSky(Ctx.World, Ctx.SkyLight);
				WriteWorldLifeReport(Ctx);
			UE_LOG(LogSpaceWorldLifeShowcase, Display,
				TEXT("[world_life] done (captured=%d/%d failures=%d sit_astride=%d straighten_spine=%d)"),
				GState.ShotsCaptured,
				ExpectedShotCount(),
				Ctx.TestFailures,
				USpaceAnimInstance::GetSitAstrideSmartObjectCallCount(),
				USpaceAnimInstance::GetStraightenSpineMetaHumanCallCount());
				GState.bDone = true;
				FPlatformMisc::RequestExit(false);
			}
			return;
		}

		const FWorldLifeShotSpec& Shot = GState.Shots[GState.ShotIdx];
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
			const bool bDesertShot = (Shot.Id == EWorldLifeShotId::MosKarranBazaarStreet
				|| Shot.Id == EWorldLifeShotId::MosKarranCantinaInterior);
			UpdateDirectionalSun(Ctx, GState.CamEyeCm, GState.SunBasisFwd, GState.SunBasisUp, Shot.SunElevDeg, Shot.SunAzimuthOffsetDeg, bDesertShot);

			// Keep seated ship crew synced to live HOTAS / Co-Pilot ergonomic IK & aligned cleanly on seat cushion!
			if (ASpaceShip* Wyvern = GState.StagedShip.Get())
			{
				const FVector ShipUp = Wyvern->GetActorUpVector().GetSafeNormal();
				for (FPendingShipCrewBinding& Crew : GState.PendingCrewBindings)
				{
					if (ASpaceNpc* CrewNpc = Crew.Npc.Get())
					{
						if (USkeletalMeshComponent* BodyComp = CrewNpc->BodyMesh())
						{
							if (USpaceAnimInstance* Anim = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()))
							{
								const FVector FacingW = CrewNpc->GetActorForwardVector().GetSafeNormal();
								const FVector RightW = FVector::CrossProduct(ShipUp, FacingW).GetSafeNormal();
								Wyvern->SyncSeatedCrewAnimBridge(Anim, Crew.StationIndex, GState.CamEyeCm);
								Anim->Bridge.SeatHipTargetWorldCm = Crew.DeckFloorCm + ShipUp * 56.0;
								Anim->SeatPelvisOffsetZ = SpaceShipErgonomicConstants::SeatPelvisOffsetZCm;
								Anim->Bridge.LeftHandIKWorldCm = Crew.DeckFloorCm + FacingW * 33.0 - RightW * 24.0 + ShipUp * 76.0;
								Anim->Bridge.RightHandIKWorldCm = Crew.DeckFloorCm + FacingW * 35.0 + RightW * 23.0 + ShipUp * 77.0;
								Anim->Bridge.HandIKAlpha = 1.0f;
							}
							if (!Crew.bEyeAligned && GState.SubClock >= 0.45)
							{
								AlignSeatedShipCrewToEyeHeight(CrewNpc, Crew.DeckFloorCm, Crew.TargetEyeHeightCm, ShipUp);
								Crew.bEyeAligned = true;
							}
						}
					}
				}
			}

			// Align cross-legged desert floor cushion patrons once their seated pose has evaluated
			if (GState.SubClock >= 0.45)
			{
				for (FPendingCushionAlign& AlignItem : GState.PendingCushionAligns)
				{
					if (!AlignItem.bDone)
					{
						if (ASpaceNpc* Npc = AlignItem.Npc.Get())
						{
							AlignItem.bDone = AlignSeatedCushionToFloor(Npc, AlignItem.FloorSurfaceCm, AlignItem.CushionTopCm, GState.CamUp);
						}
					}
				}
			}

			for (const TWeakObjectPtr<ASpaceNpc>& WeakNpc : GState.StagedNpcs)
			{
				if (ASpaceNpc* Npc = WeakNpc.Get())
				{
					if (USkeletalMeshComponent* BodyComp = Npc->BodyMesh())
					{
						if (USpaceAnimInstance* Anim = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()))
						{
							Anim->Bridge.ViewerDistanceCm = static_cast<float>(FVector::Dist(Npc->GetActorLocation(), GState.CamEyeCm));
							if (Npc->IsMetaHumanBody())
							{
								SpaceMetaHuman::UpdateFaceLodAndRigLogic(Npc, Anim->Bridge, 0);
							}
						}
					}
				}
			}

			if (!GState.bRecapturedSky && GState.SubClock >= 0.6 && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->RecaptureSky();
				GState.bRecapturedSky = true;
			}

			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GState.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			APlanetActor* CheckPlanet = GState.ActivePlanet.IsValid() ? GState.ActivePlanet.Get() : Ctx.Planet;
			const double MinSettleSec = (IsNpcAlignmentShowcaseRequested() && GState.ShotIdx == 0) ? 5.0 : 2.2;
			const bool bReady = GState.SubClock >= MinSettleSec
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
				UE_LOG(LogSpaceWorldLifeShowcase, Warning,
					TEXT("[world_life] %s: settle cap reached after %.0f s"),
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

			int32 InFrustum70 = 0;
			int32 LosVisible = 0;
			MeasureCameraMetaHumanVisibility(Ctx.World, GState.CamEyeCm, GState.CamTargetCm, GState.CamUp, InFrustum70, LosVisible);

			if (IsNpcAlignmentShowcaseRequested())
			{
				LogAlignmentTelemetryForShot(Shot.FileName, GState.AlignSlabTopCm, GState.CamUp);
			}

			int32 AuditedNpcs = 0;
			int32 FloatingNpcs = 0;
			int32 WallClipNpcs = 0;
			int32 OutfitDropoutNpcs = 0;
			AuditVisibleNpcSpatialAndOutfitIntegrity(
				Ctx.World,
				GState.CamEyeCm,
				GState.CamUp,
				Shot.Id == EWorldLifeShotId::ShipCockpitAndCrew,
				AuditedNpcs,
				FloatingNpcs,
				WallClipNpcs,
				OutfitDropoutNpcs);

			FWorldLifeShotMetric Metric;
			Metric.FileName = Shot.FileName;
			Metric.Label = Shot.Label;
			Metric.bOk = bWritten;
			Metric.VisibleMetaHumans = GState.CurVisibleMetaHumans;
			Metric.StreamedInteriorNpcs = GState.CurStreamedInteriorNpcs;
			Metric.MovingTrafficShips = GState.CurMovingTrafficShips;
			Metric.MovingTrafficPilots = GState.CurMovingTrafficPilots;
			Metric.MetaHumansInFrustum70Deg = InFrustum70;
			Metric.MetaHumansLosVisible = LosVisible;
			Metric.AuditedNpcs = AuditedNpcs;
			Metric.FloatingNpcs = FloatingNpcs;
			Metric.WallClipNpcs = WallClipNpcs;
			Metric.OutfitDropoutNpcs = OutfitDropoutNpcs;
			Metric.SunElevAboveSiteDeg = GState.LastSunElevDeg;
			Metric.SunIntensityLux = GState.LastSunLux;
			Metric.TargetEV100 = Shot.TargetEV100;
			Metric.CamEyeCm = GState.CamEyeCm;
			Metric.CamTargetCm = GState.CamTargetCm;
			Metric.bHasNavalOfficer = GState.bCurHasNavalOfficer;
			Metric.bHasSmuggler = GState.bCurHasSmuggler;
			Metric.Fps = Fps;
			Metric.AvgMs = AvgMs;
			GState.Metrics.Add(Metric);

			UE_LOG(LogSpaceWorldLifeShowcase, Display,
				TEXT("[world_life] shot %s (%s) | %s | mh=%d frustum70=%d los=%d audit=%d float=%d clip=%d dropout=%d int_npcs=%d traffic=%d pilots=%d sun=%.1fdeg/%.0flux EV=%.1f | %.1f fps"),
				*Shot.FileName,
				bWritten ? TEXT("ok") : TEXT("FAILED"),
				*Shot.Label,
				Metric.VisibleMetaHumans,
				Metric.MetaHumansInFrustum70Deg,
				Metric.MetaHumansLosVisible,
				Metric.AuditedNpcs,
				Metric.FloatingNpcs,
				Metric.WallClipNpcs,
				Metric.OutfitDropoutNpcs,
				Metric.StreamedInteriorNpcs,
				Metric.MovingTrafficShips,
				Metric.MovingTrafficPilots,
				Metric.SunElevAboveSiteDeg,
				Metric.SunIntensityLux,
				Metric.TargetEV100,
				Fps);

			++GState.ShotIdx;
			GState.SubPhase = 0;
			GState.SubClock = 0.0;
		}
	}
} // namespace SpaceWorldLifeShowcase
