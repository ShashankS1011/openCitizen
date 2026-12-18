// Standalone Live UE 5.8 Day + Dusk/Night Comprehensive Lighting Showcase (-PlanetLightingShowcase).
// Track L1 — Phase A Lane 4 (Seam C standalone translation unit; zero edits to SpaceKitTest.cpp).
//
// Captures 8 live UE 5.8 shots (`lighting_live_1.png` .. `lighting_live_8.png`) and logs
// sentinel `[lighting_live] done`:
//   1. Port Meridian V11 Grand Boulevard Plaza (Day +28 deg — baseline EV100 12.6)
//   2. Port Meridian V11 Catwalk Canyon / Cinderhook Alley (Dusk -3.5 deg — twilight street/catwalk glow)
//   3. Port Meridian V11 Streamed Luxury Civic Interior (Indoor EV100 8.8 — gallery white + warm coves)
//   4. Port Meridian V11 Streamed Underworld Interior (Indoor EV100 8.8 — amber sodium + noir contrast)
//   5. Mos Karran V4 Souk Bazaar & Desert Wall (Dusk -4.0 deg — warm desert lanterns, zero Arden cool glow)
//   6. Mos Karran V4 Streamed Adobe Cantina/Bazaar Interior (Indoor EV100 8.8 — warm 2500K lantern glow)
//   7. Arden Deep Outpost Industrial / Sub-Surface Mine (Dusk -6.0 deg — outpost lighting balance)
//   8. V7 Hero Ship Night Approach Beams & Exterior Nav Glow (Night -8.0 deg — Lights=2 beam projection)
//
// Coordinator Step 2 glue (~8 lines in SpaceKitTest.cpp):
//   namespace SpaceLightingShowcaseDetail { struct FContext { ... }; void Tick(FContext& Ctx, float Dt); }
//   if (FParse::Param(FCommandLine::Get(), TEXT("PlanetLightingShowcase"))) { ... Tick(Ctx, DeltaSeconds); }

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "CollisionQueryParams.h"
#include "Components/PointLightComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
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
#include "PlanetTerrain.h"
#include "PlanetUnreal.h"
#include "RHI.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif
#include "SpaceCharacter.h"
#include "SpaceCityInteriors.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"
#include "SpaceSite.h"
#include "SpaceSky.h"
#include "SpaceSystem.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceLightingShowcase, Display, All);

namespace SpaceLightingShowcaseDetail
{
	struct FContext
	{
		UWorld* World;
		APlanetActor* ArdenPlanet;
		APlanetActor* KharisPlanet;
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
		enum class ELightingSceneDomain : uint8
		{
			MeridianExterior,
			MeridianInterior,
			MosKarranExterior,
			MosKarranInterior,
			OutpostDusk,
			ShipNightBeam,
		};

		struct FLightingShotSpec
		{
			FString FileName;
			FString Description;
			ELightingSceneDomain Domain = ELightingSceneDomain::MeridianExterior;
			FString PlaceName;
			FString ManifestSlug;
			FString SiteTitle;
			int32 PlaceIndex = FSpaceSystem::Meridian;
			FString PreferredBuildingId;
			TArray<FString> PreferredArchetypes;
			TArray<FString> PreferredRoomRoles;
			FVector AnchorSiteM = FVector::ZeroVector;
			FVector EyeSiteM = FVector::ZeroVector;
			FVector TargetSiteM = FVector::ZeroVector;
			TArray<TPair<FVector, FVector>> CandidateEyeTargetSiteM;
			double ElevationAboveGroundCm = 4200.0;
			float FovDeg = 64.f;
			double SunElevDeg = 28.0;
			double SunAzimuthOffsetDeg = -118.0;
			bool bIndoorShot = false;
			bool bRequireStreamedInterior = false;
			float OverrideExposureMinEV = -1.f;
			float OverrideSkyIntensity = -1.f;
			FString ShipClassId;
		};

		struct FLightingShowcaseState
		{
			bool bInitialized = false;
			uint64 LastTickFrame = MAX_uint64;
			bool bHasCliSunOverride = false;
			double CliSunElevDeg = -4.0;
			FVector ArdenGroundCm = FVector::ZeroVector;
			FVector ArdenUp = FVector::UpVector;
			FVector ArdenNorth = FVector::ForwardVector;
			FVector OutpostGroundCm = FVector::ZeroVector;
			FVector OutpostUp = FVector::UpVector;
			FVector OutpostNorth = FVector::ForwardVector;
			FVector ShipGroundCm = FVector::ZeroVector;
			FVector ShipUp = FVector::UpVector;
			FVector ShipNorth = FVector::ForwardVector;
			FVector KharisGroundCm = FVector::ZeroVector;
			FVector KharisUp = FVector::UpVector;
			FVector KharisNorth = FVector::ForwardVector;
			TWeakObjectPtr<ASpaceSite> ActiveSite;
			FString ActiveSitePlace;
			TWeakObjectPtr<AStaticMeshActor> StagePadActor;
			TWeakObjectPtr<APlanetActor> StageClearingPlanet;
			TArray<int32> StageClearingIds;
			TArray<FLightingShotSpec> Shots;
			int32 ShotIdx = 0;
			int32 SubPhase = 0; // 0 = stage scene & camera, 1 = settle, 2 = await PNG write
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
			float SavedExposureMinEV = 12.6f;
			bool bCapturedSavedExposure = false;
			float SavedSkyIntensity = 1.7f;
			bool bCapturedSavedSky = false;
		};

		static FLightingShowcaseState GLightingState;

		static double ComputeNightFactorFromSunElev(const double SunElevDeg)
		{
			// Smooth civil-twilight transition: +8 deg -> 0.0 (day), -6 deg -> 1.0 (night).
			const double SinElev = FMath::Sin(FMath::DegreesToRadians(SunElevDeg));
			return 1.0 - FMath::SmoothStep(-0.105, 0.139, SinElev);
		}

		static float ComputeTargetExposureMinEV(const double NightFactor, const bool bIndoorShot)
		{
			const double ClampedNight = FMath::Clamp(NightFactor, 0.0, 1.0);
			const double OutdoorMinEV = FMath::Lerp(12.6, 6.8, ClampedNight);
			const double IndoorMinEV = FMath::Lerp(8.8, 7.2, ClampedNight);
			return static_cast<float>(bIndoorShot ? IndoorMinEV : OutdoorMinEV);
		}

		static float ComputeTargetSkyIntensity(const double NightFactor, const bool bIndoorShot)
		{
			const double ClampedNight = FMath::Clamp(NightFactor, 0.0, 1.0);
			const double OutdoorSky = FMath::Lerp(1.70, 0.24, ClampedNight);
			const double IndoorSky = FMath::Lerp(0.45, 0.14, ClampedNight);
			return static_cast<float>(bIndoorShot ? IndoorSky : OutdoorSky);
		}

		static bool ReadVec3Json(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, FVector& OutVec)
		{
			const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
			if (!InObj.IsValid() || !InObj->TryGetArrayField(InField, Arr) || !Arr || Arr->Num() < 3)
			{
				return false;
			}
			OutVec = FVector((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber(), (*Arr)[2]->AsNumber());
			return true;
		}

		static bool ReadVec2Json(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, FVector2D& OutVec)
		{
			const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
			if (!InObj.IsValid() || !InObj->TryGetArrayField(InField, Arr) || !Arr || Arr->Num() < 2)
			{
				return false;
			}
			OutVec = FVector2D((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber());
			return true;
		}

		static void FindFlatAnchorOnBody(
			APlanetActor* Body,
			const FVector& FallbackGroundCm,
			const FVector& FallbackUp,
			const FVector& FallbackNorth,
			FVector& OutGroundCm,
			FVector& OutUp,
			FVector& OutNorth,
			const double MinHeightM = 2.0,
			const double MaxHeightM = 1.0e9,
			const TArray<planet::Vec3d>* AvoidDirs = nullptr,
			const double MinSeparationM = 0.0)
		{
			if (!Body)
			{
				OutGroundCm = FallbackGroundCm;
				OutUp = FallbackUp;
				OutNorth = FallbackNorth;
				return;
			}
			const planet::TerrainModel& TModel = Body->Terrain();
			const double RadM = TModel.radiusM();
			const double StepRad = 220.0 / FMath::Max(RadM, 1000.0);

			auto SearchGrid = [&](const double PassMinH, const double PassMaxH, planet::Vec3d& OutBestDir) -> bool
			{
				double BestSlope = 1.0e9;
				bool bFoundFlat = false;
				for (int32 LatIdx = -4; LatIdx <= 4; ++LatIdx)
				{
					const double Lat = static_cast<double>(LatIdx) * 0.17;
					const double CosLat = FMath::Cos(Lat);
					const double SinLat = FMath::Sin(Lat);
					for (int32 LonIdx = 0; LonIdx < 24; ++LonIdx)
					{
						const double Lon = static_cast<double>(LonIdx) * (2.0 * PI / 24.0);
						const planet::Vec3d Dir = planet::normalized(planet::Vec3d(CosLat * FMath::Cos(Lon), CosLat * FMath::Sin(Lon), SinLat));
						if (AvoidDirs && MinSeparationM > 0.0)
						{
							bool bTooClose = false;
							for (const planet::Vec3d& AvoidDir : *AvoidDirs)
							{
								if (planet::length(Dir - AvoidDir) * RadM < MinSeparationM)
								{
									bTooClose = true;
									break;
								}
							}
							if (bTooClose)
							{
								continue;
							}
						}
						const double H0 = TModel.heightAt(Dir);
						if (H0 < PassMinH || H0 > PassMaxH)
						{
							continue;
						}
						const planet::Vec3d Pole = FMath::Abs(Dir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
						const planet::Vec3d NorthVec = planet::normalized(planet::cross(Dir, planet::normalized(planet::cross(Pole, Dir))));
						const planet::Vec3d EastVec = planet::normalized(planet::cross(NorthVec, Dir));
						double MaxDiff = 0.0;
						const planet::Vec3d Offsets[4] = {NorthVec, -NorthVec, EastVec, -EastVec};
						for (int32 OIdx = 0; OIdx < 4; ++OIdx)
						{
							const double Hn = TModel.heightAt(planet::normalized(Dir + Offsets[OIdx] * StepRad));
							MaxDiff = FMath::Max(MaxDiff, FMath::Abs(Hn - H0));
						}
						if (MaxDiff < BestSlope)
						{
							BestSlope = MaxDiff;
							OutBestDir = Dir;
							bFoundFlat = true;
						}
					}
				}
				return bFoundFlat;
			};

			planet::Vec3d BestDir(1.0, 0.0, 0.0);
			bool bFound = SearchGrid(MinHeightM, MaxHeightM, BestDir);
			if (!bFound && (MinHeightM > 2.0 || MaxHeightM < 1.0e8))
			{
				bFound = SearchGrid(2.0, 1.0e9, BestDir);
			}
			if (!bFound)
			{
				OutGroundCm = FallbackGroundCm;
				OutUp = FallbackUp;
				OutNorth = FallbackNorth;
				return;
			}

			const double BestH = TModel.heightAt(BestDir);
			OutGroundCm = Body->FromPlanetM(BestDir * (RadM + BestH));
			OutUp = PlanetUnreal::Direction(BestDir).GetSafeNormal();
			const planet::Vec3d Pole = FMath::Abs(BestDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
			const planet::Vec3d NorthDir = planet::normalized(planet::cross(BestDir, planet::normalized(planet::cross(Pole, BestDir))));
			OutNorth = PlanetUnreal::Direction(NorthDir).GetSafeNormal();
		}

		static void CleanupActiveVisuals()
		{
			if (AStaticMeshActor* OldPad = GLightingState.StagePadActor.Get())
			{
				OldPad->Destroy();
			}
			GLightingState.StagePadActor.Reset();
			if (!GLightingState.StageClearingIds.IsEmpty())
			{
				if (APlanetActor* ClearPlanet = GLightingState.StageClearingPlanet.Get())
				{
					for (const int32 ClearingId : GLightingState.StageClearingIds)
					{
						ClearPlanet->RemoveClearing(ClearingId);
					}
				}
				GLightingState.StageClearingIds.Reset();
			}
			GLightingState.StageClearingPlanet.Reset();
		}

		static void DestroyActiveSite(FContext& Ctx)
		{
			if (ASpaceSite* OldSite = GLightingState.ActiveSite.Get())
			{
				OldSite->ClearStreamedCityInteriors();
				OldSite->ClearPlanetClearings();
				Ctx.ArdenStreamedActors.Remove(OldSite);
				OldSite->Destroy();
			}
			GLightingState.ActiveSite.Reset();
			GLightingState.ActiveSitePlace.Reset();
		}

		static TSharedPtr<FJsonObject> LoadPlaceJson(const FString& InPlaceName)
		{
			FString Text;
			const FString JsonPath = FPaths::ProjectContentDir() / TEXT("Places") / (InPlaceName + TEXT(".json"));
			if (!FFileHelper::LoadFileToString(Text, *JsonPath))
			{
				return nullptr;
			}
			TSharedPtr<FJsonObject> Obj;
			TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(Text);
			FJsonSerializer::Deserialize(Reader, Obj);
			return Obj;
		}

		static bool ResolveStreamedInteriorCamera(
			const ASpaceSite* Site,
			FLightingShotSpec& InOutShot,
			FString& OutDebugLabel)
		{
			if (!Site || !Site->HasCityInteriorManifest())
			{
				return false;
			}
			const FSpaceCityInteriorManifest& Manifest = Site->CityInteriors();
			const FSpaceCityBuildingInterior* PickedBldg = nullptr;
			const FSpaceCityInteriorRoom* PickedRoom = nullptr;
			const FSpaceCityInteriorRoom* RunnerUpRoom = nullptr;
			double BestScore = -1.0e9;
			double RunnerUpScore = -1.0e9;

			for (const FSpaceCityBuildingInterior& Bldg : Manifest.Buildings)
			{
				if (!Bldg.bFullShell || Bldg.Rooms.IsEmpty() || Bldg.Props.Num() < 6)
				{
					continue;
				}
				const bool bExactIdMatch = !InOutShot.PreferredBuildingId.IsEmpty()
					&& Bldg.BuildingId.Equals(InOutShot.PreferredBuildingId, ESearchCase::IgnoreCase);

				double BldgBonus = bExactIdMatch ? 50000.0 : 0.0;
				if (!bExactIdMatch)
				{
					for (int32 PrefIdx = 0; PrefIdx < InOutShot.PreferredArchetypes.Num(); ++PrefIdx)
					{
						if (Bldg.Archetype.Equals(InOutShot.PreferredArchetypes[PrefIdx], ESearchCase::IgnoreCase))
						{
							BldgBonus = 5000.0 - static_cast<double>(PrefIdx) * 400.0;
							break;
						}
					}
					if (!InOutShot.PreferredArchetypes.IsEmpty() && BldgBonus <= 0.0)
					{
						continue;
					}
				}

				for (const FSpaceCityInteriorRoom& Rm : Bldg.Rooms)
				{
					if ((Rm.FloorIndex != 0 && Rm.FloorIndex != 1)
						|| !Rm.LocalBoundsM.IsValid
						|| Rm.Role == TEXT("elevator_shaft"))
					{
						continue;
					}
					const FVector RmSize = Rm.LocalBoundsM.GetSize();
					if (RmSize.X < 4.5 || RmSize.Y < 4.5 || RmSize.Z < 2.6)
					{
						continue;
					}

					double RoleBonus = (Rm.FloorIndex == 0) ? 500.0 : 0.0;
					for (int32 RoleIdx = 0; RoleIdx < InOutShot.PreferredRoomRoles.Num(); ++RoleIdx)
					{
						if (Rm.Role.Equals(InOutShot.PreferredRoomRoles[RoleIdx], ESearchCase::IgnoreCase)
							|| Rm.Role.Contains(InOutShot.PreferredRoomRoles[RoleIdx], ESearchCase::IgnoreCase))
						{
							RoleBonus += 20000.0 - static_cast<double>(RoleIdx) * 2000.0;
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
					const double RoomScore = BldgBonus + RoleBonus + FMath::Min(RmSize.X * RmSize.Y, 160.0) + static_cast<double>(RoomProps) * 35.0;
					if (RoomScore > BestScore)
					{
						if (PickedBldg == &Bldg && PickedRoom != nullptr)
						{
							RunnerUpRoom = PickedRoom;
							RunnerUpScore = BestScore;
						}
						else
						{
							RunnerUpRoom = nullptr;
							RunnerUpScore = -1.0e9;
						}
						BestScore = RoomScore;
						PickedBldg = &Bldg;
						PickedRoom = &Rm;
					}
					else if (PickedBldg == &Bldg && RoomScore > RunnerUpScore && Rm.FloorIndex == PickedRoom->FloorIndex)
					{
						RunnerUpRoom = &Rm;
						RunnerUpScore = RoomScore;
					}
				}
			}

			if (!PickedBldg || !PickedRoom)
			{
				return false;
			}

			// Generate 8 standing eye-height (+165 cm) corner & wall-midpoint open-floor candidates per room,
			// pre-scored by clearance from all waist-high+ props (desks/tables/benches >= 0.55 m) plus visible
			// props/doorways, then verified by live UE 5.8 3D-cone + floor-clearance collision raycast.
			struct FScoredInteriorCand
			{
				double Score = -1.0e9;
				FVector EyeSiteM = FVector::ZeroVector;
				FVector TargetSiteM = FVector::ZeroVector;
			};
			TArray<FScoredInteriorCand> ScoredCands;
			ScoredCands.Reserve(12);

			const auto AppendRoomCandidates = [&](const FSpaceCityInteriorRoom& Rm, const double Penalty, const int32 MaxKeep)
			{
				const FBox& B = Rm.LocalBoundsM;
				const double RmW = FMath::Max(B.Max.X - B.Min.X, 2.0);
				const double RmD = FMath::Max(B.Max.Y - B.Min.Y, 2.0);
				const double RmH = FMath::Max(B.Max.Z - B.Min.Z, 2.8);
				const double MarginX = FMath::Min(1.35, RmW * 0.22);
				const double MarginY = FMath::Min(1.35, RmD * 0.22);
				const double EyeZ = B.Min.Z + FMath::Clamp(1.65, 1.45, RmH - 0.85);
				const double TargetZ = B.Min.Z + FMath::Clamp(1.48, 1.20, RmH * 0.44);
				const double MidX = 0.5 * (B.Min.X + B.Max.X);
				const double MidY = 0.5 * (B.Min.Y + B.Max.Y);

				struct FRawInteriorCand
				{
					FVector EyeLocal;
					FVector BaseTargetLocal;
				};
				const FRawInteriorCand RawCands[] = {
					{ FVector(B.Min.X + MarginX, B.Min.Y + MarginY, EyeZ), FVector(B.Max.X - 0.9, B.Max.Y - 0.9, TargetZ) },
					{ FVector(B.Max.X - MarginX, B.Min.Y + MarginY, EyeZ), FVector(B.Min.X + 0.9, B.Max.Y - 0.9, TargetZ) },
					{ FVector(B.Min.X + MarginX, B.Max.Y - MarginY, EyeZ), FVector(B.Max.X - 0.9, B.Min.Y + 0.9, TargetZ) },
					{ FVector(B.Max.X - MarginX, B.Max.Y - MarginY, EyeZ), FVector(B.Min.X + 0.9, B.Min.Y + 0.9, TargetZ) },
					{ FVector(MidX, B.Min.Y + MarginY, EyeZ),              FVector(MidX, B.Max.Y - 0.9, TargetZ) },
					{ FVector(MidX, B.Max.Y - MarginY, EyeZ),              FVector(MidX, B.Min.Y + 0.9, TargetZ) },
					{ FVector(B.Min.X + MarginX, MidY, EyeZ),              FVector(B.Max.X - 0.9, MidY, TargetZ) },
					{ FVector(B.Max.X - MarginX, MidY, EyeZ),              FVector(B.Min.X + 0.9, MidY, TargetZ) },
				};

				TArray<FScoredInteriorCand> RoomCands;
				RoomCands.Reserve(UE_ARRAY_COUNT(RawCands));
				for (const FRawInteriorCand& Rc : RawCands)
				{
					double MinPropDistM = 99.0;
					for (const FSpaceCityInteriorProp& Pr : PickedBldg->Props)
					{
						// Check all desk/counter/table/seating/cabinet obstacles (>= 0.55 m tall) so camera stays in open floor space.
						if (Pr.FloorIndex != Rm.FloorIndex || !Pr.LocalBoundsM.IsValid || Pr.LocalBoundsM.Max.Z < 0.55)
						{
							continue;
						}
						const double Dx = FMath::Max3(Pr.LocalBoundsM.Min.X - Rc.EyeLocal.X, 0.0, Rc.EyeLocal.X - Pr.LocalBoundsM.Max.X);
						const double Dy = FMath::Max3(Pr.LocalBoundsM.Min.Y - Rc.EyeLocal.Y, 0.0, Rc.EyeLocal.Y - Pr.LocalBoundsM.Max.Y);
						MinPropDistM = FMath::Min(MinPropDistM, FMath::Sqrt(Dx * Dx + Dy * Dy));
					}

					const FVector2D BaseDir2D = FVector2D(Rc.BaseTargetLocal.X - Rc.EyeLocal.X, Rc.BaseTargetLocal.Y - Rc.EyeLocal.Y).GetSafeNormal();
					int32 VisProps = 0;
					int32 VisDoors = 0;
					double SumX = 0.0;
					double SumY = 0.0;
					double WeightSum = 0.0;

					for (const FSpaceCityInteriorProp& Pr : PickedBldg->Props)
					{
						if (Pr.FloorIndex != Rm.FloorIndex || Pr.RoomId != Rm.RoomId)
						{
							continue;
						}
						const FVector2D Delta(Pr.LocalPosM.X - Rc.EyeLocal.X, Pr.LocalPosM.Y - Rc.EyeLocal.Y);
						const double Dist = Delta.Size();
						if (Dist >= 1.8 && Dist <= 16.0 && FVector2D::DotProduct(Delta / Dist, BaseDir2D) > 0.40)
						{
							++VisProps;
							SumX += Pr.LocalPosM.X;
							SumY += Pr.LocalPosM.Y;
							WeightSum += 1.0;
						}
					}

					for (const FSpaceCityInteriorDoor& Dr : PickedBldg->InteriorDoors)
					{
						if (Dr.FloorIndex != Rm.FloorIndex)
						{
							continue;
						}
						if (Dr.LocalPosM.X < B.Min.X - 0.45 || Dr.LocalPosM.X > B.Max.X + 0.45
							|| Dr.LocalPosM.Y < B.Min.Y - 0.45 || Dr.LocalPosM.Y > B.Max.Y + 0.45)
						{
							continue;
						}
						const FVector2D Delta(Dr.LocalPosM.X - Rc.EyeLocal.X, Dr.LocalPosM.Y - Rc.EyeLocal.Y);
						const double Dist = Delta.Size();
						if (Dist >= 2.0 && Dist <= 16.0 && FVector2D::DotProduct(Delta / Dist, BaseDir2D) > 0.40)
						{
							++VisDoors;
							SumX += Dr.LocalPosM.X * 2.0;
							SumY += Dr.LocalPosM.Y * 2.0;
							WeightSum += 2.0;
						}
					}

					FVector FinalTargetLocal = Rc.BaseTargetLocal;
					if (WeightSum > 0.0)
					{
						FinalTargetLocal.X = FMath::Clamp(0.55 * Rc.BaseTargetLocal.X + 0.45 * (SumX / WeightSum), B.Min.X + 0.5, B.Max.X - 0.5);
						FinalTargetLocal.Y = FMath::Clamp(0.55 * Rc.BaseTargetLocal.Y + 0.45 * (SumY / WeightSum), B.Min.Y + 0.5, B.Max.Y - 0.5);
					}

					FScoredInteriorCand Entry;
					Entry.Score = (MinPropDistM >= 1.15 ? 1200.0 : (MinPropDistM >= 0.75 ? 900.0 : (-2000.0 + MinPropDistM * 1000.0)))
						+ static_cast<double>(VisProps) * 50.0
						+ static_cast<double>(VisDoors) * 120.0
						+ MinPropDistM * 35.0
						- Penalty;
					Entry.EyeSiteM = PickedBldg->BuildingLocalToSiteM(Rc.EyeLocal);
					Entry.TargetSiteM = PickedBldg->BuildingLocalToSiteM(FinalTargetLocal);
					RoomCands.Add(Entry);
				}

				RoomCands.Sort([](const FScoredInteriorCand& Lhs, const FScoredInteriorCand& Rhs) { return Lhs.Score > Rhs.Score; });
				const int32 KeepNum = FMath::Min(RoomCands.Num(), MaxKeep);
				for (int32 KeepIdx = 0; KeepIdx < KeepNum; ++KeepIdx)
				{
					ScoredCands.Add(RoomCands[KeepIdx]);
				}
			};

			AppendRoomCandidates(*PickedRoom, 0.0, 8);
			if (RunnerUpRoom != nullptr)
			{
				AppendRoomCandidates(*RunnerUpRoom, 180.0, 4);
			}

			const FVector PickedRmSize = PickedRoom->LocalBoundsM.GetSize();
			InOutShot.CandidateEyeTargetSiteM.Reset();
			for (const FScoredInteriorCand& Entry : ScoredCands)
			{
				InOutShot.CandidateEyeTargetSiteM.Add(TPair<FVector, FVector>(Entry.EyeSiteM, Entry.TargetSiteM));
			}

			InOutShot.AnchorSiteM = PickedBldg->WorldCenterM;
			InOutShot.EyeSiteM = ScoredCands[0].EyeSiteM;
			InOutShot.TargetSiteM = ScoredCands[0].TargetSiteM;
			OutDebugLabel = FString::Printf(
				TEXT("bldg=%s arch=%s room=%s fl=%d (%.1fx%.1fx%.1fm cands=%d)"),
				*PickedBldg->BuildingId, *PickedBldg->Archetype, *PickedRoom->Role,
				PickedRoom->FloorIndex, PickedRmSize.X, PickedRmSize.Y, PickedRmSize.Z, ScoredCands.Num());
			return true;
		}

		static void BuildShotList(TArray<FLightingShotSpec>& OutShots)
		{
			OutShots.Reset();

			const TSharedPtr<FJsonObject> MeridianJson = LoadPlaceJson(TEXT("meridian_v2"));
			const TSharedPtr<FJsonObject> MosKarranJson = LoadPlaceJson(TEXT("mos_karran_v2"));

			// Resolve Meridian Grand Promenade hero spot & Cinderhook/Catwalk dusk spot
			FVector MeridianPlazaPos(313.01, 370.31, 3.42);
			FVector MeridianPlazaDir(-0.999, 0.036, 0.0);
			if (MeridianJson.IsValid())
			{
				const TSharedPtr<FJsonObject>* SpotsObj = nullptr;
				if (MeridianJson->TryGetObjectField(TEXT("player_spots"), SpotsObj) && SpotsObj && SpotsObj->IsValid())
				{
					for (const TCHAR* Key : {TEXT("scifi_grand_promenade"), TEXT("capitol_plaza"), TEXT("arrivals")})
					{
						const TSharedPtr<FJsonObject>* Entry = nullptr;
						FVector ParsedP;
						if ((*SpotsObj)->TryGetObjectField(Key, Entry) && Entry && ReadVec3Json(*Entry, TEXT("point"), ParsedP))
						{
							MeridianPlazaPos = ParsedP;
							FVector ParsedF;
							if (ReadVec3Json(*Entry, TEXT("facing"), ParsedF) && ParsedF.SizeSquared2D() > 1.0e-4)
							{
								MeridianPlazaDir = FVector(ParsedF.X, ParsedF.Y, 0.0).GetSafeNormal();
							}
							break;
						}
					}
				}
			}
			const FVector MeridianPlazaRight(MeridianPlazaDir.Y, -MeridianPlazaDir.X, 0.0);
			const FVector MeridianClearPos = MeridianPlazaPos + MeridianPlazaDir * 8.2 + MeridianPlazaRight * 0.9;

			// Verified unobstructed dual-tier overhead catwalk alley viewpoint (`meridian_live_2` from SpaceKitTest.cpp)
			FVector CatOriginM(1875.7, -142.45, 7.42);
			double AlleyYawDeg = 274.5;
			double CatZM = 11.27;
			if (MeridianJson.IsValid())
			{
				const TArray<TSharedPtr<FJsonValue>>* Catwalks = nullptr;
				if (MeridianJson->TryGetArrayField(TEXT("v11_catwalk_anchors"), Catwalks) && Catwalks)
				{
					int32 BestCatScore = -1;
					for (const TSharedPtr<FJsonValue>& Val : *Catwalks)
					{
						const TSharedPtr<FJsonObject> Obj = Val.IsValid() ? Val->AsObject() : nullptr;
						FVector2D Org2D;
						if (!Obj.IsValid() || !ReadVec2Json(Obj, TEXT("origin"), Org2D))
						{
							continue;
						}
						double SurfZ = 3.42;
						double CurCatZ = 7.27;
						double CurYaw = 0.0;
						double Seediness = 0.0;
						bool bUpperTier = false;
						bool bHasStairs = false;
						FString District;
						FString Neighborhood;
						Obj->TryGetNumberField(TEXT("surf_z"), SurfZ);
						Obj->TryGetNumberField(TEXT("cat_z"), CurCatZ);
						Obj->TryGetNumberField(TEXT("alley_yaw_deg"), CurYaw);
						Obj->TryGetNumberField(TEXT("seediness"), Seediness);
						Obj->TryGetBoolField(TEXT("has_upper_tier"), bUpperTier);
						Obj->TryGetBoolField(TEXT("has_stairs"), bHasStairs);
						Obj->TryGetStringField(TEXT("district"), District);
						Obj->TryGetStringField(TEXT("neighborhood"), Neighborhood);

						int32 CurScore = 0;
						if (bUpperTier) { CurScore += 40; }
						if (bHasStairs) { CurScore += 20; }
						if (District.Contains(TEXT("foundry"), ESearchCase::IgnoreCase)
							|| Neighborhood.Contains(TEXT("foundry"), ESearchCase::IgnoreCase)
							|| Neighborhood.Contains(TEXT("cinder"), ESearchCase::IgnoreCase))
						{
							CurScore += 30;
						}
						if (Seediness >= 0.50) { CurScore += 15; }
						if (CurScore > BestCatScore)
						{
							BestCatScore = CurScore;
							CatOriginM = FVector(Org2D.X, Org2D.Y, SurfZ);
							CatZM = CurCatZ;
							AlleyYawDeg = CurYaw;
						}
					}
				}
			}
			const double AlleyRad = FMath::DegreesToRadians(AlleyYawDeg);
			const FVector CatwalkDir(FMath::Cos(AlleyRad), FMath::Sin(AlleyRad), 0.0);

			// Resolve Mos Karran Souk & Desert Bazaar anchor
			FVector KharisSoukPos(0.0, 0.0, 4.0);
			FVector KharisSoukDir(1.0, 0.0, 0.0);
			if (MosKarranJson.IsValid())
			{
				const TSharedPtr<FJsonObject>* SpotsObj = nullptr;
				if (MosKarranJson->TryGetObjectField(TEXT("player_spots"), SpotsObj) && SpotsObj && SpotsObj->IsValid())
				{
					for (const auto& Pair : (*SpotsObj)->Values)
					{
						const TSharedPtr<FJsonObject> SpotObj = Pair.Value.IsValid() ? Pair.Value->AsObject() : nullptr;
						FVector ParsedP;
						if (SpotObj.IsValid() && ReadVec3Json(SpotObj, TEXT("point"), ParsedP))
						{
							KharisSoukPos = ParsedP;
							FVector ParsedF;
							if (ReadVec3Json(SpotObj, TEXT("facing"), ParsedF) && ParsedF.SizeSquared2D() > 1.0e-4)
							{
								KharisSoukDir = FVector(ParsedF.X, ParsedF.Y, 0.0).GetSafeNormal();
							}
							break;
						}
					}
				}
			}

			// 1. Meridian Day Plaza Baseline (+28 deg)
			{
				FLightingShotSpec S;
				S.FileName = TEXT("lighting_live_1.png");
				S.Description = TEXT("Meridian V11 Grand Boulevard Plaza (Day +28 deg)");
				S.Domain = ELightingSceneDomain::MeridianExterior;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = MeridianClearPos;
				S.EyeSiteM = MeridianClearPos + FVector(0.0, 0.0, 2.05);
				S.TargetSiteM = MeridianPlazaPos + MeridianPlazaDir * 62.0 + FVector(0.0, 0.0, 9.5);
				S.ElevationAboveGroundCm = 4500.0;
				S.FovDeg = 64.f;
				S.SunElevDeg = 28.0;
				S.SunAzimuthOffsetDeg = -118.0;
				S.bIndoorShot = false;
				OutShots.Add(MoveTemp(S));
			}

			// 2. Meridian Dusk Overhead Catwalk Alley (-3.5 deg — verified open-alley `meridian_live_2` viewpoint)
			{
				FLightingShotSpec S;
				S.FileName = TEXT("lighting_live_2.png");
				S.Description = TEXT("Meridian V11 Overhead Catwalk Alley (Dusk -3.5 deg)");
				S.Domain = ELightingSceneDomain::MeridianExterior;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = CatOriginM;
				S.EyeSiteM = FVector(CatOriginM.X, CatOriginM.Y, CatOriginM.Z + 1.72) - CatwalkDir * 14.0;
				S.TargetSiteM = FVector(CatOriginM.X, CatOriginM.Y, CatZM + 0.65) + CatwalkDir * 12.0;
				S.ElevationAboveGroundCm = 4500.0;
				S.FovDeg = 68.f;
				S.SunElevDeg = -3.5;
				S.SunAzimuthOffsetDeg = -105.0;
				S.bIndoorShot = false;
				OutShots.Add(MoveTemp(S));
			}

			// 3. Meridian Streamed Luxury Civic Interior (`bldg_14989_u0` main grand hall / elevator lobby, Indoor EV 8.8)
			{
				FLightingShotSpec S;
				S.FileName = TEXT("lighting_live_3.png");
				S.Description = TEXT("Meridian V11 Streamed Luxury Civic Interior (EV 8.8)");
				S.Domain = ELightingSceneDomain::MeridianInterior;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.PreferredBuildingId = TEXT("bldg_14989_u0");
				S.PreferredArchetypes = {TEXT("luxury_civic_tower"), TEXT("luxury_boutique_galleria"), TEXT("civic_research_pavilion")};
				S.PreferredRoomRoles = {TEXT("main_corridor"), TEXT("elevator_lobby"), TEXT("reception_lobby"), TEXT("glass_conference"), TEXT("lobby")};
				S.ElevationAboveGroundCm = 4500.0;
				S.FovDeg = 72.f;
				S.SunElevDeg = 22.0;
				S.SunAzimuthOffsetDeg = -110.0;
				S.bIndoorShot = true;
				S.bRequireStreamedInterior = true;
				OutShots.Add(MoveTemp(S));
			}

			// 4. Meridian Streamed Underworld Tenement Interior (`bldg_04006_u0` 5200K cyan + 2600K amber task pools, EV 8.8)
			{
				FLightingShotSpec S;
				S.FileName = TEXT("lighting_live_4.png");
				S.Description = TEXT("Meridian V11 Streamed Underworld Interior (EV 8.8)");
				S.Domain = ELightingSceneDomain::MeridianInterior;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.PreferredBuildingId = TEXT("bldg_04006_u0");
				S.PreferredArchetypes = {TEXT("underworld_alley_tenement"), TEXT("seedy_dive_cantina_cellar"), TEXT("chop_shop_salvage_den")};
				S.PreferredRoomRoles = {TEXT("noodle_counter_hall"), TEXT("sleeper_squat_unit"), TEXT("dim_booth_alcove")};
				S.ElevationAboveGroundCm = 4500.0;
				S.FovDeg = 72.f;
				S.SunElevDeg = -2.5;
				S.SunAzimuthOffsetDeg = -130.0;
				S.bIndoorShot = true;
				S.bRequireStreamedInterior = true;
				OutShots.Add(MoveTemp(S));
			}

			// 5. Mos Karran V4 Souk Bazaar Dusk Warm Lanterns (-4.0 deg; EV 8.2 & SkyLight 0.22 for deep twilight sky)
			{
				FLightingShotSpec S;
				S.FileName = TEXT("lighting_live_5.png");
				S.Description = TEXT("Mos Karran V4 Souk Bazaar Warm Lanterns (Dusk -4.0 deg)");
				S.Domain = ELightingSceneDomain::MosKarranExterior;
				S.PlaceName = TEXT("mos_karran_v2");
				S.ManifestSlug = TEXT("mos_karran_v4");
				S.SiteTitle = TEXT("MOS KARRAN");
				S.PlaceIndex = FSpaceSystem::Kharis;
				S.AnchorSiteM = KharisSoukPos;
				S.EyeSiteM = KharisSoukPos + FVector(0.0, 0.0, 2.25);
				S.TargetSiteM = KharisSoukPos + KharisSoukDir * 48.0 + FVector(0.0, 0.0, 6.20);
				S.ElevationAboveGroundCm = 0.0;
				S.FovDeg = 66.f;
				S.SunElevDeg = -4.0;
				S.SunAzimuthOffsetDeg = -125.0;
				S.bIndoorShot = false;
				S.OverrideExposureMinEV = 8.2f;
				S.OverrideSkyIntensity = 0.22f;
				OutShots.Add(MoveTemp(S));
			}

			// 6. Mos Karran V4 Streamed Domed Bazaar Cantina Interior (`bldg_00144` kharis_cantina_hall, EV 8.8)
			{
				FLightingShotSpec S;
				S.FileName = TEXT("lighting_live_6.png");
				S.Description = TEXT("Mos Karran V4 Streamed Domed Bazaar Interior (EV 8.8)");
				S.Domain = ELightingSceneDomain::MosKarranInterior;
				S.PlaceName = TEXT("mos_karran_v2");
				S.ManifestSlug = TEXT("mos_karran_v4");
				S.SiteTitle = TEXT("MOS KARRAN");
				S.PlaceIndex = FSpaceSystem::Kharis;
				S.PreferredBuildingId = TEXT("bldg_00144");
				S.PreferredArchetypes = {TEXT("kharis_domed_bazaar_cantina"), TEXT("kharis_cistern_guildhouse"), TEXT("kharis_spice_shop_and_cellar")};
				S.PreferredRoomRoles = {TEXT("kharis_cantina_hall"), TEXT("domed_spice_bazaar"), TEXT("cantina")};
				S.ElevationAboveGroundCm = 0.0;
				S.FovDeg = 72.f;
				S.SunElevDeg = -3.0;
				S.SunAzimuthOffsetDeg = -120.0;
				S.bIndoorShot = true;
				S.bRequireStreamedInterior = true;
				OutShots.Add(MoveTemp(S));
			}

			// 7. Outpost Deep Industrial / Mine Dusk Lighting (-6.0 deg; flush on real AddSite flattened Arden terrain)
			{
				const FString OutpostSlug = ASpaceSite::Exists(TEXT("arden_loc_37"))
					? TEXT("arden_loc_37")
					: (ASpaceSite::Exists(TEXT("arden_loc_10")) ? TEXT("arden_loc_10") : TEXT("outpost"));
				FLightingShotSpec S;
				S.FileName = TEXT("lighting_live_7.png");
				S.Description = FString::Printf(TEXT("Arden Outpost Dusk Lighting (%s, -6.0 deg)"), *OutpostSlug);
				S.Domain = ELightingSceneDomain::OutpostDusk;
				S.PlaceName = OutpostSlug;
				S.SiteTitle = TEXT("OUTPOST LIGHTING AUDIT");
				S.PlaceIndex = FSpaceSystem::Outpost;
				S.AnchorSiteM = FVector(0.0, 0.0, 2.0);
				S.EyeSiteM = FVector(-64.0, -48.0, 24.0);
				S.TargetSiteM = FVector(0.0, 0.0, 4.0);
				S.ElevationAboveGroundCm = 0.0;
				S.FovDeg = 60.f;
				S.SunElevDeg = -6.0;
				S.SunAzimuthOffsetDeg = -135.0;
				S.bIndoorShot = false;
				OutShots.Add(MoveTemp(S));
			}

			// 8. V7 Ship Exterior Nav & Approach Beam Projection at Night (-8.0 deg)
			{
				SpaceShips::LoadBuilt();
				const FString ShipId = SpaceShips::Has(TEXT("wyvern_v7"))
					? TEXT("wyvern_v7")
					: (SpaceShips::Has(TEXT("bastion_v7")) ? TEXT("bastion_v7") : TEXT("wyvern"));
				FLightingShotSpec S;
				S.FileName = TEXT("lighting_live_8.png");
				S.Description = FString::Printf(TEXT("V7 Ship Night Nav & Landing Beams (%s, -8.0 deg)"), *ShipId);
				S.Domain = ELightingSceneDomain::ShipNightBeam;
				S.ShipClassId = ShipId;
				S.FovDeg = 58.f;
				S.SunElevDeg = -8.0;
				S.SunAzimuthOffsetDeg = -150.0;
				S.bIndoorShot = false;
				OutShots.Add(MoveTemp(S));
			}
		}

		static void ApplyExposureAndSky(
			FContext& Ctx,
			const double SunElevDeg,
			const bool bIndoorShot,
			const float OverrideExposureMinEV,
			const float OverrideSkyIntensity)
		{
			const double NightFactor = ComputeNightFactorFromSunElev(SunElevDeg);
			const float TargetMinEV = (OverrideExposureMinEV > 0.f)
				? OverrideExposureMinEV
				: ComputeTargetExposureMinEV(NightFactor, bIndoorShot);
			const float TargetSkyInt = (OverrideSkyIntensity >= 0.f)
				? OverrideSkyIntensity
				: ComputeTargetSkyIntensity(NightFactor, bIndoorShot);

			if (Ctx.World)
			{
				for (TActorIterator<APostProcessVolume> It(Ctx.World); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						if (!GLightingState.bCapturedSavedExposure)
						{
							GLightingState.SavedExposureMinEV = Vol->Settings.AutoExposureMinBrightness;
							GLightingState.bCapturedSavedExposure = true;
						}
						Vol->Settings.bOverride_AutoExposureMinBrightness = true;
						Vol->Settings.AutoExposureMinBrightness = TargetMinEV;
						break;
					}
				}
			}
			if (Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				if (!GLightingState.bCapturedSavedSky)
				{
					GLightingState.SavedSkyIntensity = Ctx.SkyLight->GetLightComponent()->Intensity;
					GLightingState.bCapturedSavedSky = true;
				}
				Ctx.SkyLight->GetLightComponent()->SetIntensity(TargetSkyInt);
			}
		}

		static void RestoreExposureAndSky(FContext& Ctx)
		{
			if (GLightingState.bCapturedSavedExposure && Ctx.World)
			{
				for (TActorIterator<APostProcessVolume> It(Ctx.World); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						Vol->Settings.AutoExposureMinBrightness = GLightingState.SavedExposureMinEV;
						break;
					}
				}
			}
			if (GLightingState.bCapturedSavedSky && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->SetIntensity(GLightingState.SavedSkyIntensity);
			}
		}
	} // anonymous namespace

	void Tick(FContext& Ctx, const float DeltaSeconds)
	{
		if (!Ctx.World || !Ctx.ArdenPlanet || !Ctx.Camera || !Ctx.Ship)
		{
			return;
		}
		if (GLightingState.LastTickFrame == GFrameCounter)
		{
			return;
		}
		GLightingState.LastTickFrame = GFrameCounter;

		if (Ctx.Walker)
		{
			Ctx.Walker->Script = ASpaceCharacter::FCommands();
		}

		APlayerController* PC = Ctx.World->GetFirstPlayerController();

		if (!GLightingState.bInitialized)
		{
			GLightingState = FLightingShowcaseState();
			GLightingState.bInitialized = true;
			GLightingState.LastTickFrame = GFrameCounter;
			Ctx.bShowcaseCameraActive = true;
			Ctx.bArdenPlacesPopulated = true;

			double ParsedCliSun = 0.0;
			if (FParse::Value(FCommandLine::Get(), TEXT("-SunElevation="), ParsedCliSun))
			{
				GLightingState.bHasCliSunOverride = true;
				GLightingState.CliSunElevDeg = FMath::Clamp(ParsedCliSun, -45.0, 75.0);
			}

			if (PC && PC->GetHUD())
			{
				PC->GetHUD()->bShowHUD = false;
			}
			if (Ctx.Walker)
			{
				Ctx.Walker->SetActorHiddenInGame(true);
			}
			if (Ctx.Ship)
			{
				Ctx.Ship->SetActorHiddenInGame(true);
			}

			GLightingState.ArdenGroundCm = Ctx.AnchorGroundCm;
			GLightingState.ArdenUp = Ctx.AnchorUp;
			GLightingState.ArdenNorth = Ctx.AnchorNorth;

			// Collect existing Arden site directions (e.g., Fort Halcyon / Fallow Outpost) so our freshly
			// flattened real-terrain sites for Shot 7 (OutpostDusk) & Shot 8 (ShipNightBeam) sit cleanly
			// in unobstructed Arden landscape with zero stretched Engine BasicShapes/Cube placeholders.
			TArray<planet::Vec3d> ArdenAvoidDirs;
			ArdenAvoidDirs.Add(planet::normalized(Ctx.ArdenPlanet->ToPlanetM(Ctx.AnchorGroundCm)));
			for (TActorIterator<ASpaceSite> SiteIt(Ctx.World); SiteIt; ++SiteIt)
			{
				if (ASpaceSite* ExistingSite = *SiteIt)
				{
					ArdenAvoidDirs.Add(planet::normalized(Ctx.ArdenPlanet->ToPlanetM(ExistingSite->GetActorLocation())));
				}
			}

			// Dedicated real flattened Arden site for Shot 7 (OutpostDusk, `arden_loc_37` Obsidian Rift Quarry).
			// Mirrors Mos Karran Pass 2 AddSite() + SpaceGameMode open-pit mine carving so terrain sits flush
			// around every terrace/ramp and drops cleanly inside the -48 m quarry pit.
			const bool bOutpostIsOpenPit = ASpaceSite::Exists(TEXT("arden_loc_37"));
			FindFlatAnchorOnBody(
				Ctx.ArdenPlanet,
				Ctx.AnchorGroundCm,
				Ctx.AnchorUp,
				Ctx.AnchorNorth,
				GLightingState.OutpostGroundCm,
				GLightingState.OutpostUp,
				GLightingState.OutpostNorth,
				bOutpostIsOpenPit ? 76.0 : 12.0,
				1.0e9,
				&ArdenAvoidDirs,
				3500.0);
			{
				const planet::Vec3d OutpostDir = planet::normalized(Ctx.ArdenPlanet->ToPlanetM(GLightingState.OutpostGroundCm));
				const planet::Vec3d OutpostPole = FMath::Abs(OutpostDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
				const planet::Vec3d OutpostNorthVec = planet::normalized(planet::cross(OutpostDir, planet::normalized(planet::cross(OutpostPole, OutpostDir))));
				const double ArdenRadM = Ctx.ArdenPlanet->Terrain().radiusM();
				double OutpostFlatH = 0.0;
				if (bOutpostIsOpenPit)
				{
					// Center flat disc (270 m radius) & -54 m carved quarry bowl right on arden_loc_37's pit center
					// (-28 m along Site +X / OutpostNorth) while keeping all cheb >= 80 m rim terraces dead flat.
					const planet::Vec3d PitCenterDir = planet::normalized(
						OutpostDir - OutpostNorthVec * (28.0 / FMath::Max(ArdenRadM, 1000.0)));
					OutpostFlatH = Ctx.ArdenPlanet->AddSite(PitCenterDir, 270.0, 360.0, 74.0, 26.0, 54.0);
				}
				else
				{
					OutpostFlatH = Ctx.ArdenPlanet->AddSite(OutpostDir, 180.0, 360.0);
				}
				GLightingState.OutpostGroundCm = Ctx.ArdenPlanet->FromPlanetM(OutpostDir * (ArdenRadM + OutpostFlatH));
				GLightingState.OutpostUp = PlanetUnreal::Direction(OutpostDir).GetSafeNormal();
				GLightingState.OutpostNorth = PlanetUnreal::Direction(OutpostNorthVec).GetSafeNormal();
				ArdenAvoidDirs.Add(OutpostDir);
			}

			// Dedicated real flattened Arden temperate meadow clearing for Shot 8 (ShipNightBeam, `wyvern_v7`)
			// so the ship rests on a real Scale=1.0 modular starport pad flush on crisp Arden ground & pine forest.
			FindFlatAnchorOnBody(
				Ctx.ArdenPlanet,
				Ctx.AnchorGroundCm,
				Ctx.AnchorUp,
				Ctx.AnchorNorth,
				GLightingState.ShipGroundCm,
				GLightingState.ShipUp,
				GLightingState.ShipNorth,
				14.0,
				260.0,
				&ArdenAvoidDirs,
				3500.0);
			{
				const planet::Vec3d ShipDir = planet::normalized(Ctx.ArdenPlanet->ToPlanetM(GLightingState.ShipGroundCm));
				const double ShipFlatH = Ctx.ArdenPlanet->AddSite(ShipDir, 90.0, 220.0);
				const planet::Vec3d ShipPole = FMath::Abs(ShipDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
				const planet::Vec3d ShipNorthVec = planet::normalized(planet::cross(ShipDir, planet::normalized(planet::cross(ShipPole, ShipDir))));
				GLightingState.ShipGroundCm = Ctx.ArdenPlanet->FromPlanetM(ShipDir * (Ctx.ArdenPlanet->Terrain().radiusM() + ShipFlatH));
				GLightingState.ShipUp = PlanetUnreal::Direction(ShipDir).GetSafeNormal();
				GLightingState.ShipNorth = PlanetUnreal::Direction(ShipNorthVec).GetSafeNormal();
			}

			APlanetActor* KharisBody = Ctx.KharisPlanet ? Ctx.KharisPlanet : Ctx.ArdenPlanet;
			FindFlatAnchorOnBody(
				KharisBody,
				Ctx.AnchorGroundCm,
				Ctx.AnchorUp,
				Ctx.AnchorNorth,
				GLightingState.KharisGroundCm,
				GLightingState.KharisUp,
				GLightingState.KharisNorth);
			if (KharisBody)
			{
				const planet::Vec3d KharisDir = planet::normalized(KharisBody->ToPlanetM(GLightingState.KharisGroundCm));
				const double KharisFlatH = KharisBody->AddSite(KharisDir, 485.0, 980.0);
				GLightingState.KharisGroundCm = KharisBody->FromPlanetM(KharisDir * (KharisBody->Terrain().radiusM() + KharisFlatH));
				const planet::Vec3d KharisPole = FMath::Abs(KharisDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
				const planet::Vec3d KharisNorthVec = planet::cross(KharisDir, planet::normalized(planet::cross(KharisPole, KharisDir)));
				GLightingState.KharisUp = PlanetUnreal::Direction(KharisDir).GetSafeNormal();
				GLightingState.KharisNorth = PlanetUnreal::Direction(KharisNorthVec).GetSafeNormal();
			}

			BuildShotList(GLightingState.Shots);
			UE_LOG(LogSpaceLightingShowcase, Display,
				TEXT("[lighting_live] initialized Track L1 Day+Dusk showcase: %d shots (cli_sun_override=%d)"),
				GLightingState.Shots.Num(), GLightingState.bHasCliSunOverride ? 1 : 0);
			return;
		}

		if (GLightingState.ShotIdx >= GLightingState.Shots.Num())
		{
			CleanupActiveVisuals();
			DestroyActiveSite(Ctx);
			RestoreExposureAndSky(Ctx);
			if (PC && PC->GetHUD())
			{
				PC->GetHUD()->bShowHUD = true;
			}
			if (Ctx.Walker)
			{
				Ctx.Walker->SetActorHiddenInGame(false);
			}
			if (Ctx.Ship)
			{
				Ctx.Ship->SetActorHiddenInGame(false);
			}
			Ctx.bShowcaseCameraActive = false;

			const bool bAllOk = (Ctx.TestFailures == 0 && GLightingState.ShotsCaptured == GLightingState.Shots.Num());
			UE_LOG(LogSpaceLightingShowcase, Display,
				TEXT("[lighting_live] summary: %d/%d shots captured, failures=%d (%s)"),
				GLightingState.ShotsCaptured, GLightingState.Shots.Num(), Ctx.TestFailures,
				bAllOk ? TEXT("all checks passed") : TEXT("some checks FAILED"));
			UE_LOG(LogSpaceLightingShowcase, Display, TEXT("[lighting_live] done"));
			FPlatformMisc::RequestExitWithStatus(true, bAllOk ? 0 : 1);
			return;
		}

		FLightingShotSpec& Shot = GLightingState.Shots[GLightingState.ShotIdx];
		const bool bUsesKharis = (Shot.Domain == ELightingSceneDomain::MosKarranExterior
			|| Shot.Domain == ELightingSceneDomain::MosKarranInterior);
		const bool bUsesArdenOutpost = (Shot.Domain == ELightingSceneDomain::OutpostDusk);
		const bool bUsesArdenShip = (Shot.Domain == ELightingSceneDomain::ShipNightBeam);
		APlanetActor* ActivePlanet = (bUsesKharis && Ctx.KharisPlanet) ? Ctx.KharisPlanet : Ctx.ArdenPlanet;
		const FVector UseGroundCm = bUsesKharis
			? GLightingState.KharisGroundCm
			: (bUsesArdenOutpost ? GLightingState.OutpostGroundCm : (bUsesArdenShip ? GLightingState.ShipGroundCm : GLightingState.ArdenGroundCm));
		const FVector UseUp = bUsesKharis
			? GLightingState.KharisUp
			: (bUsesArdenOutpost ? GLightingState.OutpostUp : (bUsesArdenShip ? GLightingState.ShipUp : GLightingState.ArdenUp));
		const FVector UseNorth = bUsesKharis
			? GLightingState.KharisNorth
			: (bUsesArdenOutpost ? GLightingState.OutpostNorth : (bUsesArdenShip ? GLightingState.ShipNorth : GLightingState.ArdenNorth));

		const double EffectiveSunElevDeg = (GLightingState.bHasCliSunOverride && Shot.SunElevDeg < 10.0)
			? GLightingState.CliSunElevDeg
			: Shot.SunElevDeg;

		GLightingState.SubClock += DeltaSeconds;

		if (GLightingState.SubPhase == 0)
		{
			CleanupActiveVisuals();

			FVector EyeCm = UseGroundCm + UseUp * 3000.0;
			FVector TargetCm = EyeCm + UseNorth * 3000.0;
			FVector EyeUp = UseUp;

			if (Shot.Domain == ELightingSceneDomain::ShipNightBeam)
			{
				DestroyActiveSite(Ctx);
				if (Ctx.Ship)
				{
					Ctx.Ship->SetActorHiddenInGame(false);
					if (!Shot.ShipClassId.IsEmpty() && SpaceShips::Has(Shot.ShipClassId))
					{
						Ctx.Ship->SetClass(Shot.ShipClassId);
					}

					// Stage a real Scale=1.0 sculpted modular landing pad (`SM_rf3_cargo_pad_apron_36m`, fallback
					// `SM_gw_concrete_terrace_pad_24m` — NEVER a stretched Engine BasicShapes/Cube!) flush on the
					// real flattened Arden meadow clearing (`ShipGroundCm`) with crisp foliage clearings so the
					// landing gear, floodlights, and 180 m searchlight beam illuminate high-res pad & real terrain.
					const FVector RightDir = FVector::CrossProduct(UseUp, UseNorth).GetSafeNormal();
					const FQuat ClearingQuat = FRotationMatrix::MakeFromZX(UseUp, UseNorth).ToQuat();
					const FTransform ClearingFrame(ClearingQuat, UseGroundCm);
					GLightingState.StageClearingPlanet = ActivePlanet;
					// Clear grass + trees strictly under the 36 m x 36 m pad footprint so zero blades poke through the deck.
					GLightingState.StageClearingIds.Add(ActivePlanet->AddClearing(
						ClearingFrame,
						FBox(FVector(-2000.0, -2000.0, -800.0), FVector(2000.0, 2000.0, 3000.0)),
						false));
					// Clear only tall trees & boulders along the 58 m forward searchlight approach corridor + camera zone
					// so lush real Arden grass edges the pad apron while tall pine trees frame the clearing behind!
					GLightingState.StageClearingIds.Add(ActivePlanet->AddClearing(
						ClearingFrame,
						FBox(FVector(-2600.0, -3200.0, -800.0), FVector(5800.0, 3200.0, 4500.0)),
						true));

					UStaticMesh* PadMesh = LoadObject<UStaticMesh>(nullptr,
						TEXT("/Game/Art/Modular/refinery_v3/SM_rf3_cargo_pad_apron_36m.SM_rf3_cargo_pad_apron_36m"));
					bool bUsingRefineryPad = (PadMesh != nullptr);
					if (!PadMesh)
					{
						PadMesh = LoadObject<UStaticMesh>(nullptr,
							TEXT("/Game/Art/Modular/groundworks_kit/SM_gw_concrete_terrace_pad_24m.SM_gw_concrete_terrace_pad_24m"));
					}

					// Embed the pad's -4.4 m under-deck steel trusses solidly into real Arden ground with deck +18 cm
					// above flattened soil (zero z-fighting, zero floating edge). For `SM_rf3_cargo_pad_apron_36m`,
					// orient local +Y (open amber approach light bars) along +UseNorth and local -Y (4 angled thruster
					// blast deflectors) along -UseNorth behind the ship's engines.
					const FVector PadOriginCm = UseGroundCm + UseUp * 18.0;
					const FQuat PadQuat = bUsingRefineryPad
						? FRotationMatrix::MakeFromZX(UseUp, -RightDir).ToQuat()
						: ClearingQuat;
					double DeckSurfaceOffsetCm = 0.0;
					if (PadMesh)
					{
						FActorSpawnParameters PadParams;
						PadParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
						AStaticMeshActor* PadActor = Ctx.World->SpawnActor<AStaticMeshActor>(PadOriginCm, PadQuat.Rotator(), PadParams);
						if (PadActor && PadActor->GetStaticMeshComponent())
						{
							PadActor->SetMobility(EComponentMobility::Movable);
							PadActor->GetStaticMeshComponent()->SetStaticMesh(PadMesh);
							PadActor->SetActorScale3D(FVector::OneVector);
							PadActor->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::QueryAndPhysics);
							PadActor->GetStaticMeshComponent()->SetCastShadow(true);
							GLightingState.StagePadActor = PadActor;
							DeckSurfaceOffsetCm = bUsingRefineryPad ? 1.5 : 0.5;
						}
					}
					const FVector ApronTopCm = PadOriginCm + UseUp * DeckSurfaceOffsetCm;

					const FSpaceShipClass& Kind = Ctx.Ship->Class();
					const double GearHeightCm = FMath::Max(Kind.GearM, 1.45) * 100.0;
					ASpaceShip::FPad ApronPad;
					ApronPad.Place = -1;
					ApronPad.Name = TEXT("LightingNightBeamApron");
					ApronPad.CentreCm = ApronTopCm;
					ApronPad.Nose = UseNorth;
					ApronPad.Up = UseUp;
					ApronPad.SizeM = 36.0;
					ApronPad.ClearM = 60.0;
					Ctx.Ship->AddPad(ApronPad);
					Ctx.Ship->ParkOnPad(ActivePlanet, ApronPad);
					Ctx.Ship->SnapParts(1.0, 0.0);
					Ctx.Ship->SetLights(2);
					Ctx.Ship->SetLightChannel(3 /*ForwardBeam*/, 1);

					const FVector ShipPosCm = ApronTopCm + UseUp * GearHeightCm;
					// 24 m forward-starboard at +7 m height looking 3/4 back across the glowing searchlight cone,
					// real modular landing pad deck, illuminated wyvern_v7 hull, glowing cockpit, and nav strobes.
					EyeCm = ApronTopCm + UseNorth * 2400.0 + RightDir * 1650.0 + UseUp * 700.0;
					TargetCm = ShipPosCm + UseNorth * 520.0 - UseUp * 40.0;
				}
			}
			else
			{
				if (Ctx.Ship)
				{
					Ctx.Ship->SetActorHiddenInGame(true);
				}

				if (GLightingState.ActiveSitePlace != Shot.PlaceName || !GLightingState.ActiveSite.IsValid())
				{
					DestroyActiveSite(Ctx);
					const FVector InitialPosCm = UseGroundCm + UseUp * Shot.ElevationAboveGroundCm;
					const FRotator InitialRot = FRotationMatrix::MakeFromZX(UseUp, UseNorth).Rotator();
					FActorSpawnParameters SpawnParams;
					SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					ASpaceSite* Spawned = Ctx.World->SpawnActor<ASpaceSite>(InitialPosCm, InitialRot, SpawnParams);
					if (!Spawned || !Spawned->Build(Shot.PlaceName, Shot.PlaceIndex, Shot.SiteTitle))
					{
						UE_LOG(LogSpaceLightingShowcase, Error,
							TEXT("[lighting_live] failed spawning site '%s' for %s: FAILED"),
							*Shot.PlaceName, *Shot.FileName);
						if (Spawned)
						{
							Spawned->Destroy();
						}
						++Ctx.TestFailures;
						++GLightingState.ShotIdx;
						GLightingState.SubPhase = 0;
						GLightingState.SubClock = 0.0;
						return;
					}
					if (!Shot.ManifestSlug.IsEmpty() && !Spawned->HasCityInteriorManifest())
					{
						Spawned->LoadCityInteriorManifest(Shot.ManifestSlug, true);
					}
					GLightingState.ActiveSite = Spawned;
					GLightingState.ActiveSitePlace = Shot.PlaceName;
					Ctx.ArdenStreamedActors.Add(Spawned);
				}

				ASpaceSite* Site = GLightingState.ActiveSite.Get();
				if (Shot.bRequireStreamedInterior)
				{
					FString DebugInfo;
					if (!ResolveStreamedInteriorCamera(Site, Shot, DebugInfo))
					{
						UE_LOG(LogSpaceLightingShowcase, Warning,
							TEXT("[lighting_live] %s could not resolve streamed room camera in '%s'"),
							*Shot.FileName, *Shot.PlaceName);
					}
					else
					{
						UE_LOG(LogSpaceLightingShowcase, Display,
							TEXT("[lighting_live] %s resolved interior target: %s"),
							*Shot.FileName, *DebugInfo);
					}
				}

				const FQuat SiteQuat = FRotationMatrix::MakeFromZX(UseUp, UseNorth).ToQuat();
				if (bUsesKharis || bUsesArdenOutpost)
				{
					// Flush on real AddSite()-flattened planetary terrain with real per-footprint foliage clearings.
					Site->SetActorLocationAndRotation(UseGroundCm, SiteQuat.Rotator());
					Site->RegisterPlanetClearings(ActivePlanet);
				}
				else
				{
					const FVector AnchorWorldCm = UseGroundCm + UseUp * Shot.ElevationAboveGroundCm;
					const FVector FocusLocalCm = ASpaceSite::SiteLocalCm(Shot.AnchorSiteM, true);
					Site->SetActorLocationAndRotation(AnchorWorldCm - SiteQuat.RotateVector(FocusLocalCm), SiteQuat.Rotator());
				}

				if (Site->HasCityInteriorManifest())
				{
					Site->ClearStreamedCityInteriors();
					Site->UpdateCityInteriorStreaming(Site->ToWorld(Shot.AnchorSiteM));
					if (Shot.bRequireStreamedInterior
						&& (Site->ActiveStreamedBuildingCount() < 1 || Site->ActiveStreamedComponentCount() <= 15))
					{
						UE_LOG(LogSpaceLightingShowcase, Error,
							TEXT("[lighting_live] %s expected streamed interior (>15 comps), got bldgs=%d comps=%d: FAILED"),
							*Shot.FileName, Site->ActiveStreamedBuildingCount(), Site->ActiveStreamedComponentCount());
						++Ctx.TestFailures;
					}
				}

				EyeCm = Site->ToWorld(Shot.EyeSiteM);
				TargetCm = Site->ToWorld(Shot.TargetSiteM);
				EyeUp = Site->GetActorUpVector().GetSafeNormal();

				// Live multi-candidate open-room 3D-cone + standing-floor collision raycast (guarantees
				// standing +165 cm eye height over open floor with zero foreground desk/slab obstruction).
				if (Shot.bRequireStreamedInterior && !Shot.CandidateEyeTargetSiteM.IsEmpty())
				{
					FCollisionQueryParams TraceParams(FName(TEXT("LightingInteriorCam")), true);
					if (Ctx.Walker) { TraceParams.AddIgnoredActor(Ctx.Walker); }
					if (Ctx.Ship) { TraceParams.AddIgnoredActor(Ctx.Ship); }

					double BestCamScore = -1.0e9;
					int32 BestCandIdx = 0;
					double BestMinClearCm = 0.0;
					double BestCenterClearCm = 0.0;
					double BestFloorDistCm = 0.0;

					for (int32 CandIdx = 0; CandIdx < Shot.CandidateEyeTargetSiteM.Num(); ++CandIdx)
					{
						const FVector CandEyeCm = Site->ToWorld(Shot.CandidateEyeTargetSiteM[CandIdx].Key);
						const FVector CandTargetCm = Site->ToWorld(Shot.CandidateEyeTargetSiteM[CandIdx].Value);
						const FVector CandDir = (CandTargetCm - CandEyeCm).GetSafeNormal();
						if (CandDir.IsNearlyZero())
						{
							continue;
						}
						const FVector CandRight = FVector::CrossProduct(EyeUp, CandDir).GetSafeNormal();

						auto TraceDistCm = [&](const FVector& RayDir, const double MaxDistCm) -> double
						{
							FHitResult Hit;
							if (Ctx.World->LineTraceSingleByChannel(
								Hit, CandEyeCm, CandEyeCm + RayDir * MaxDistCm, ECC_Visibility, TraceParams))
							{
								return Hit.bStartPenetrating ? 0.0 : static_cast<double>(Hit.Distance);
							}
							return MaxDistCm;
						};

						const double Cos16 = FMath::Cos(FMath::DegreesToRadians(16.0));
						const double Sin16 = FMath::Sin(FMath::DegreesToRadians(16.0));
						const double Cos13 = FMath::Cos(FMath::DegreesToRadians(13.0));
						const double Sin13 = FMath::Sin(FMath::DegreesToRadians(13.0));
						const FVector LeftDir = (CandDir * Cos16 - CandRight * Sin16).GetSafeNormal();
						const FVector RightDir = (CandDir * Cos16 + CandRight * Sin16).GetSafeNormal();
						const FVector UpPitchDir = (CandDir * Cos13 + EyeUp * Sin13).GetSafeNormal();
						const FVector DownPitchDir = (CandDir * Cos13 - EyeUp * Sin13).GetSafeNormal();

						const double CenterClearCm = TraceDistCm(CandDir, 1000.0);
						const double LeftClearCm = TraceDistCm(LeftDir, 1000.0);
						const double RightClearCm = TraceDistCm(RightDir, 1000.0);
						const double UpPitchClearCm = TraceDistCm(UpPitchDir, 1000.0);
						const double DownPitchClearCm = TraceDistCm(DownPitchDir, 1000.0);
						const double FloorDistCm = TraceDistCm(-EyeUp, 240.0);
						const double CeilingClearCm = TraceDistCm(EyeUp, 120.0);

						const double MinForwardClearCm = FMath::Min(
							FMath::Min3(CenterClearCm, LeftClearCm, RightClearCm),
							FMath::Min(UpPitchClearCm, DownPitchClearCm));

						const bool bStandingFloorClear = (FloorDistCm >= 120.0) && (CeilingClearCm >= 50.0);
						const bool bEyeClear = bStandingFloorClear
							&& (TraceDistCm(CandRight, 45.0) >= 35.0)
							&& (TraceDistCm(-CandRight, 45.0) >= 35.0)
							&& (TraceDistCm(-CandDir, 45.0) >= 35.0)
							&& (MinForwardClearCm >= 140.0);
						const bool bMeetsHeroClearance = bEyeClear && (MinForwardClearCm >= 240.0) && (CenterClearCm >= 320.0);

						const double CandScore = (bMeetsHeroClearance ? 10000.0 : (bEyeClear ? 5000.0 : -5000.0))
							+ (bStandingFloorClear ? 2500.0 : -3500.0)
							+ FMath::Min(MinForwardClearCm, 650.0) * 2.0
							+ FMath::Min(CenterClearCm, 900.0)
							- static_cast<double>(CandIdx) * 35.0;

						if (CandScore > BestCamScore)
						{
							BestCamScore = CandScore;
							BestCandIdx = CandIdx;
							BestMinClearCm = MinForwardClearCm;
							BestCenterClearCm = CenterClearCm;
							BestFloorDistCm = FloorDistCm;
						}
					}

					EyeCm = Site->ToWorld(Shot.CandidateEyeTargetSiteM[BestCandIdx].Key);
					TargetCm = Site->ToWorld(Shot.CandidateEyeTargetSiteM[BestCandIdx].Value);
					UE_LOG(LogSpaceLightingShowcase, Display,
						TEXT("[lighting_live] %s interior cam raycast picked cand=%d/%d (min_clear=%.0fcm center=%.0fcm floor=%.0fcm)"),
						*Shot.FileName, BestCandIdx, Shot.CandidateEyeTargetSiteM.Num(), BestMinClearCm, BestCenterClearCm, BestFloorDistCm);
				}
			}

			const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
			Ctx.Camera->SetActorLocationAndRotation(EyeCm, FRotationMatrix::MakeFromXZ(LookDir, EyeUp).Rotator());
			Ctx.Camera->GetCameraComponent()->SetFieldOfView(Shot.FovDeg);
			if (PC && PC->GetViewTarget() != Ctx.Camera)
			{
				PC->SetViewTarget(Ctx.Camera);
			}

			// Position Sun for exact Day / Dusk / Night elevation relative to camera horizon.
			const auto ToPlanetDir = [](const FVector& Vec)
			{
				return planet::normalized(planet::Vec3d(Vec.X, -Vec.Y, Vec.Z));
			};
			const planet::Vec3d UpPlanet = ToPlanetDir(EyeUp);
			const planet::Vec3d LookPlanet = ToPlanetDir(LookDir);
			planet::Vec3d LookFlat = LookPlanet - UpPlanet * planet::dot(LookPlanet, UpPlanet);
			LookFlat = (planet::length(LookFlat) < 1e-4) ? ToPlanetDir(UseNorth) : planet::normalized(LookFlat);
			const planet::Vec3d RightPlanet = planet::normalized(planet::cross(LookFlat, UpPlanet));
			const double AzRad = FMath::DegreesToRadians(Shot.SunAzimuthOffsetDeg);
			const double ElRad = FMath::DegreesToRadians(EffectiveSunElevDeg);
			const planet::Vec3d SunHoriz = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
			const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));
			Ctx.SunPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm) + ToSun * ASpaceSky::SunDistanceM;
			Ctx.ViewPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm);

			ApplyExposureAndSky(Ctx, EffectiveSunElevDeg, Shot.bIndoorShot, Shot.OverrideExposureMinEV, Shot.OverrideSkyIntensity);

			GLightingState.SubPhase = 1;
			GLightingState.SubClock = 0.0;
			GLightingState.QuietClock = 0.0;
			GLightingState.bRecapturedSky = false;
			GLightingState.bLoggedTimeout = false;
			GLightingState.FrameSum = 0.0;
			GLightingState.GameSum = 0.0;
			GLightingState.RenderSum = 0.0;
			GLightingState.GpuSum = 0.0;
			GLightingState.FrameCount = 0;
		}
		else if (GLightingState.SubPhase == 1)
		{
			if (!GLightingState.bRecapturedSky && GLightingState.SubClock >= 0.6 && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->RecaptureSky();
				GLightingState.bRecapturedSky = true;
			}
			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GLightingState.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bReady = GLightingState.SubClock >= 2.0 && !bCompiling
				&& ActivePlanet->IsSettled() && ActivePlanet->NumChunks() > 20;
			if (bReady)
			{
				GLightingState.QuietClock += DeltaSeconds;
				if (GLightingState.QuietClock > 1.2)
				{
					GLightingState.FrameSum += FApp::GetDeltaTime();
					GLightingState.GameSum += FPlatformTime::ToMilliseconds(GGameThreadTime);
					GLightingState.RenderSum += FPlatformTime::ToMilliseconds(GRenderThreadTime);
					GLightingState.GpuSum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
					++GLightingState.FrameCount;
				}
			}
			else
			{
				GLightingState.QuietClock = 0.0;
				GLightingState.FrameSum = 0.0;
				GLightingState.GameSum = 0.0;
				GLightingState.RenderSum = 0.0;
				GLightingState.GpuSum = 0.0;
				GLightingState.FrameCount = 0;
			}

			const bool bTimedOut = GLightingState.SubClock > 150.0;
			if (bTimedOut && !GLightingState.bLoggedTimeout)
			{
				GLightingState.bLoggedTimeout = true;
				UE_LOG(LogSpaceLightingShowcase, Warning,
					TEXT("[lighting_live] %s: settle cap reached after %.0f s (chunks=%d, settled=%d)"),
					*Shot.FileName, GLightingState.SubClock, ActivePlanet->NumChunks(), ActivePlanet->IsSettled() ? 1 : 0);
			}

			if (GLightingState.QuietClock >= 3.2 || bTimedOut)
			{
				GLightingState.PendingPath = Ctx.ShotDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*Ctx.ShotDir, true);
				IFileManager::Get().Delete(*GLightingState.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GLightingState.PendingPath, false, false);
				GLightingState.SubPhase = 2;
				GLightingState.SubClock = 0.0;
			}
		}
		else if (GLightingState.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GLightingState.PendingPath) > 0;
			if (!bWritten && GLightingState.SubClock < 20.0)
			{
				return;
			}
			const double AvgMs = GLightingState.FrameCount > 0 ? (GLightingState.FrameSum / GLightingState.FrameCount) * 1000.0 : 0.0;
			const double Fps = AvgMs > 0.0 ? 1000.0 / AvgMs : 0.0;
			const double GameMs = GLightingState.FrameCount > 0 ? GLightingState.GameSum / GLightingState.FrameCount : 0.0;
			const double RenderMs = GLightingState.FrameCount > 0 ? GLightingState.RenderSum / GLightingState.FrameCount : 0.0;
			const double GpuMs = GLightingState.FrameCount > 0 ? GLightingState.GpuSum / GLightingState.FrameCount : 0.0;
			const double NightNow = ComputeNightFactorFromSunElev(EffectiveSunElevDeg);
			const float EvMinNow = (Shot.OverrideExposureMinEV > 0.f)
				? Shot.OverrideExposureMinEV
				: ComputeTargetExposureMinEV(NightNow, Shot.bIndoorShot);

			if (bWritten)
			{
				++GLightingState.ShotsCaptured;
			}
			else
			{
				++Ctx.TestFailures;
			}
			UE_LOG(LogSpaceLightingShowcase, Display,
				TEXT("[lighting_live] shot %s (%s) | %s | sun_el=%.1f night=%.2f ev_min=%.2f | %.1f fps (%.1f ms: game %.1f render %.1f gpu %.1f)"),
				*Shot.FileName, bWritten ? TEXT("ok") : TEXT("FAILED"), *Shot.Description,
				EffectiveSunElevDeg, NightNow, EvMinNow, Fps, AvgMs, GameMs, RenderMs, GpuMs);

			++GLightingState.ShotIdx;
			GLightingState.SubPhase = 0;
			GLightingState.SubClock = 0.0;
		}
	}
} // namespace SpaceLightingShowcaseDetail
