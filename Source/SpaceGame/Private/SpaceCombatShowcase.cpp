// Standalone Live UE 5.8.4 Phase B Vertical Slice 2 Combat, Cover, Crate & CQC Showcase (-PlanetCombatShowcase).
// Track B2-CombatProof — Phase B VS2 Lane V2-4 (Seam C standalone translation unit; zero edits to SpaceKitTest.cpp).
//
// Captures 8 crisp live UE 5.8.4 Vulkan SM6 shots (`combat_live_1.png` .. `combat_live_8.png`),
// writes `Saved/Screenshots/CombatLive/combat_live_report.json` (+ `Saved/Reports/combat_live_report.json`),
// logs `[combat_live] shot_i=...` per shot, and emits final sentinel `[combat_live] done`:
//   1. combat_live_1.png : Rifle Low-Ready Patrol (Port Meridian dusk catwalk)
//   2. combat_live_2.png : Rifle ADS 8-Way Strafe & Recoil (Port Meridian alley)
//   3. combat_live_3.png : Pistol Ready & Aimed Stance (Mos Karran souk courtyard, bWeaponPistol=true)
//   4. combat_live_4.png : Two-Handed Cargo Crate Carry (Port Meridian dock, CarryCargoCrateTwoHand)
//   5. combat_live_5.png : Low Tactical Cover Pop-Up & Side-Lean (1.00-1.08 m counter/barricade, crouch stance)
//   6. combat_live_6.png : High Tactical Cover Corner Peek (3.30-3.60 m bulkhead, upright shoulder brace + edge peek)
//   7. combat_live_7.png : Tactical Rifle Reload & Lowered-Gun Movement (Port Meridian apron, MH_MM_Rifle_Reload + Sidearm Patrol)
//   8. combat_live_8.png : V7 Ship Armored Bulkhead & Turret Combat (sit_turret_gunner + armored bulkhead boarding firefight)
//
// Coordinator Step 2 glue (~8 lines in SpaceKitTest.cpp):
//   namespace SpaceCombatShowcaseDetail { struct FContext { ... }; void Tick(FContext& Ctx, float DeltaSeconds); }
//   if (FParse::Param(FCommandLine::Get(), TEXT("PlanetCombatShowcase"))) { ... Tick(Ctx, DeltaSeconds); return; }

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
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/DirectionalLight.h"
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
#include "Serialization/JsonWriter.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceCityInteriors.h"
#include "SpaceMetaHuman.h"
#include "SpaceNpcSchedule.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"
#include "SpaceSite.h"
#include "SpaceSmartObjectRegistry.h"
#include "SpaceSystem.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceCombatShowcase, Display, All);

namespace SpaceCombatShowcaseDetail
{
#ifndef SPACE_COMBAT_SHOWCASE_CONTEXT_DEFINED
#define SPACE_COMBAT_SHOWCASE_CONTEXT_DEFINED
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

#ifndef SPACE_COMBAT_SHOWCASE_TELEMETRY_DEFINED
#define SPACE_COMBAT_SHOWCASE_TELEMETRY_DEFINED
	struct FTelemetry
	{
		int32 ShotsCaptured = 0;
		int32 ExpectedShots = 8;
		int32 CoverPropDefinitionsLoaded = 0;
		int32 RegisteredCoverSlots = 0;
		int32 CoverClaimsVerified = 0;
		int32 DoubleClaims = 0;
		int32 SitAstrideSmartObjectCalls = 0;
		int32 StraightenSpineMetaHumanCalls = 0;
		int32 MotionMatchSearches = 0;
		int32 MotionMatchHits = 0;
		int32 RecoilPulsesTriggered = 0;
		int32 MeleeActionsTriggered = 0;
		double AnimCpuMs = 0.0;
		int32 Failures = 0;
		TArray<FString> ShotFiles;
		TArray<FString> ShotLabels;
	};
#endif

	static constexpr int32 ExpectedShotTotal = 8;
	static constexpr double MaxAnimCpuBudgetMs = 5.0;

	static const TCHAR* GShotFileNames[ExpectedShotTotal] = {
		TEXT("combat_live_1.png"),
		TEXT("combat_live_2.png"),
		TEXT("combat_live_3.png"),
		TEXT("combat_live_4.png"),
		TEXT("combat_live_5.png"),
		TEXT("combat_live_6.png"),
		TEXT("combat_live_7.png"),
		TEXT("combat_live_8.png"),
	};

	static const TCHAR* GShotLabels[ExpectedShotTotal] = {
		TEXT("Rifle Low-Ready Patrol: Port Meridian Dusk Catwalk (Muzzle -28 deg & Foregrip IK)"),
		TEXT("Rifle ADS 8-Way Strafe & Recoil: Port Meridian Alley (AimOffset & Muzzle Flash)"),
		TEXT("Pistol Ready & Aimed Stance: Mos Karran Souk Courtyard (Two-Hand Weaver Support Grip)"),
		TEXT("Two-Handed Cargo Crate Carry: Port Meridian Dock (CarryCargoCrateTwoHand Dual-Handle IK)"),
		TEXT("Low Tactical Cover Pop-Up & Side-Lean: Barricade/Counter (62 cm Crouch & Pop-Up Fire)"),
		TEXT("High Tactical Cover Corner Peek: Armored Bulkhead (88 cm Upright Shoulder Brace & Edge Peek)"),
		TEXT("Tactical Rifle Reload & Lowered-Gun Patrol: Port Meridian Apron (MH_MM_Rifle_Reload & Sidearm Patrol)"),
		TEXT("V7 Ship Armored Bulkhead & Turret Combat: sit_turret_gunner & Boarding Firefight"),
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
		if (T.SitAstrideSmartObjectCalls != 0)
		{
			OutErrors.Add(FString::Printf(
				TEXT("sit_astride_smart_object_calls must equal 0 (got %d)"), T.SitAstrideSmartObjectCalls));
		}
		if (T.StraightenSpineMetaHumanCalls != 0)
		{
			OutErrors.Add(FString::Printf(
				TEXT("straighten_spine_metahuman_calls must equal 0 (got %d)"), T.StraightenSpineMetaHumanCalls));
		}
		if (T.DoubleClaims != 0)
		{
			OutErrors.Add(FString::Printf(
				TEXT("double_claims must equal 0 (got %d)"), T.DoubleClaims));
		}
		if (!FMath::IsFinite(T.AnimCpuMs) || T.AnimCpuMs < 0.0 || T.AnimCpuMs > MaxAnimCpuBudgetMs)
		{
			OutErrors.Add(FString::Printf(
				TEXT("anim_cpu_ms must be finite and in [0.0, %.2f] (got %.3f)"), MaxAnimCpuBudgetMs, T.AnimCpuMs));
		}
		if (T.Failures != 0)
		{
			OutErrors.Add(FString::Printf(TEXT("failures must equal 0 (got %d)"), T.Failures));
		}
		if (T.ShotFiles.Num() != ExpectedShotTotal)
		{
			OutErrors.Add(FString::Printf(
				TEXT("shot_files must contain %d entries (got %d)"), ExpectedShotTotal, T.ShotFiles.Num()));
		}
		if (T.ShotLabels.Num() != ExpectedShotTotal)
		{
			OutErrors.Add(FString::Printf(
				TEXT("shot_labels must contain %d entries (got %d)"), ExpectedShotTotal, T.ShotLabels.Num()));
		}
		return OutErrors.IsEmpty();
	}

	FString BuildTelemetryJson(const FTelemetry& T)
	{
		TArray<FString> ValidationErrors;
		const bool bPassed = ValidateTelemetry(T, ValidationErrors);

		TSharedRef<FJsonObject> RootObj = MakeShared<FJsonObject>();
		RootObj->SetStringField(TEXT("schema"), TEXT("spacegame_combat_live_report_v1"));
		RootObj->SetBoolField(TEXT("passed"), bPassed);
		RootObj->SetNumberField(TEXT("shots_captured"), T.ShotsCaptured);
		RootObj->SetNumberField(TEXT("expected_shots"), T.ExpectedShots);
		RootObj->SetNumberField(TEXT("cover_prop_definitions_loaded"), T.CoverPropDefinitionsLoaded);
		RootObj->SetNumberField(TEXT("registered_cover_slots"), T.RegisteredCoverSlots);
		RootObj->SetNumberField(TEXT("cover_claims_verified"), T.CoverClaimsVerified);
		RootObj->SetNumberField(TEXT("double_claims"), T.DoubleClaims);
		RootObj->SetNumberField(TEXT("sit_astride_smart_object_calls"), T.SitAstrideSmartObjectCalls);
		RootObj->SetNumberField(TEXT("straighten_spine_metahuman_calls"), T.StraightenSpineMetaHumanCalls);
		RootObj->SetNumberField(TEXT("motion_match_searches"), T.MotionMatchSearches);
		RootObj->SetNumberField(TEXT("motion_match_hits"), T.MotionMatchHits);
		RootObj->SetNumberField(TEXT("recoil_pulses_triggered"), T.RecoilPulsesTriggered);
		RootObj->SetNumberField(TEXT("melee_actions_triggered"), T.MeleeActionsTriggered);
		RootObj->SetNumberField(TEXT("anim_cpu_ms"), FMath::IsFinite(T.AnimCpuMs) ? T.AnimCpuMs : -1.0);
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
		enum class ECombatShotDomain : uint8
		{
			RifleLowReadyCatwalk = 0,
			RifleAdsAlleyStrafeRecoil,
			PistolMosKarranSouk,
			CrateCarryMeridianDock,
			LowCoverPopUpLean,
			HighCoverCornerPeek,
			RifleReloadAndPatrol,
			ShipTurretAndBulkheadFight,
		};

		enum class EStagedWeaponKind : uint8
		{
			None = 0,
			Rifle,
			Pistol,
		};

		struct FCombatShotSpec
		{
			FString FileName;
			FString Label;
			ECombatShotDomain Domain = ECombatShotDomain::RifleLowReadyCatwalk;
			FString PlaceName;
			FString ManifestSlug;
			FString SiteTitle;
			int32 PlaceIndex = FSpaceSystem::Meridian;
			FString PreferredBuildingId;
			TArray<FString> PreferredArchetypes;
			TArray<FString> PreferredRoomRoles;
			FVector AnchorSiteM = FVector::ZeroVector;
			FVector ForwardHintSite = FVector::ForwardVector;
			double ElevationAboveGroundCm = 4500.0;
			float FovDeg = 54.f;
			double TimeOfDayHours = 18.2;
			double SunElevDeg = 14.0;
			double SunAzimuthOffsetDeg = -115.0;
			bool bIndoorShot = false;
			bool bRequireStreamedInterior = false;
			float MinEVOverride = -1.0f;
			FString ShipClassId;
		};

		struct FCombatNpcStageSpec
		{
			FString Role = TEXT("guard");
			uint32 Seed = 8100u;
			FVector DesiredFloorWorldCm = FVector::ZeroVector;
			FVector FacingWorld = FVector::ForwardVector;
			FVector PlanetUp = FVector::UpVector;
			ESpaceLocomotionOverlay Overlay = ESpaceLocomotionOverlay::ArmedPatrolRifleLow;
			EStagedWeaponKind Weapon = EStagedWeaponKind::None;
			bool bInSmartObjectSlot = false;
			FName ActiveSlotKind = NAME_None;
			FString ContextualAnimPath;
			bool bHasSeatHip = false;
			FVector SeatHipWorldCm = FVector::ZeroVector;
			bool bHasLeftHandIK = false;
			FVector LeftHandIKWorldCm = FVector::ZeroVector;
			bool bHasRightHandIK = false;
			FVector RightHandIKWorldCm = FVector::ZeroVector;
			FName HeldPropId = NAME_None;
			FVector CoverNormalWorld = FVector::ZeroVector;
			FVector CoverPeekWorldCm = FVector::ZeroVector;
			uint8 CoverPeekMode = 0;
			float AimOffsetYawDeg = 0.0f;
			float AimOffsetPitchDeg = 0.0f;
			float WeaponForegripIKAlpha = 0.0f;
			uint32 RecoilPulseId = 0u;
			uint32 MeleeActionId = 0u;
			FName ActiveCombatMontageSlot = NAME_None;
			ESpaceConversationMood Mood = ESpaceConversationMood::Neutral;
			ESpaceConversationGesture Gesture = ESpaceConversationGesture::IdleListen;
			FVector LookAtWorldCm = FVector::ZeroVector;
			bool bHasLookAt = false;
			FVector2D GroundVelLocalCm = FVector2D::ZeroVector;
			bool bPlayingReload = false;
			float ReloadNormalizedTime = 0.0f;
			bool bPlayingEquip = false;
			float EquipNormalizedTime = 0.0f;
			bool bSpawnMuzzleFlash = false;
			bool bSkipFloorTrace = false;
		};

		struct FActiveClaimRecord
		{
			int32 ClaimHandle = INDEX_NONE;
			int32 ClaimantId = INDEX_NONE;
		};

		struct FResolvedRoomInfo
		{
			bool bValid = false;
			FVector RoomCenterSiteM = FVector::ZeroVector;
			FVector RoomLongAxisSite = FVector::ForwardVector;
			FVector RoomShortAxisSite = FVector::RightVector;
			FVector RoomCornersSiteM[8] = {};
			TArray<FVector> RoomPropPositionsSiteM;
			FVector RoomFloorWorldCm = FVector::ZeroVector;
			FVector RoomLongAxisWorld = FVector::ForwardVector;
			FVector RoomShortAxisWorld = FVector::RightVector;
			FBox RoomWorldBoxCm = FBox(ForceInit);
			TArray<FVector> RoomPropPositionsWorldCm;
			FVector RoomSizeM = FVector::ZeroVector;
			FString DebugLabel;

			void RefreshWorldBounds(const ASpaceSite* SitePtr)
			{
				if (!bValid || !SitePtr)
				{
					return;
				}
				RoomFloorWorldCm = SitePtr->ToWorld(RoomCenterSiteM);
				RoomLongAxisWorld = SitePtr->ToWorldDirection(RoomLongAxisSite);
				RoomShortAxisWorld = SitePtr->ToWorldDirection(RoomShortAxisSite);
				FBox WorldBox(ForceInit);
				for (int32 Idx = 0; Idx < 8; ++Idx)
				{
					WorldBox += SitePtr->ToWorld(RoomCornersSiteM[Idx]);
				}
				RoomWorldBoxCm = WorldBox;
				RoomPropPositionsWorldCm.Reset(RoomPropPositionsSiteM.Num());
				for (const FVector& PropSiteM : RoomPropPositionsSiteM)
				{
					RoomPropPositionsWorldCm.Add(SitePtr->ToWorld(PropSiteM));
				}
			}
		};

		struct FCombatShowcaseState
		{
			bool bInitialized = false;
			uint64 LastTickFrame = MAX_uint64;
			FString ShotDir;

			TWeakObjectPtr<APlanetActor> ArdenPlanet;
			TWeakObjectPtr<APlanetActor> KharisPlanet;
			TWeakObjectPtr<ACameraActor> ShowcaseCamera;
			bool bOwnedCamera = false;
			TWeakObjectPtr<ASpaceShip> ActiveShip;
			TWeakObjectPtr<ASpaceCharacter> HiddenWalker;
			TWeakObjectPtr<ASkyLight> SceneSkyLight;
			TWeakObjectPtr<ADirectionalLight> SceneSunLight;

			FVector ArdenGroundCm = FVector::ZeroVector;
			FVector ArdenUp = FVector::UpVector;
			FVector ArdenNorth = FVector::ForwardVector;
			FVector KharisGroundCm = FVector::ZeroVector;
			FVector KharisUp = FVector::UpVector;
			FVector KharisNorth = FVector::ForwardVector;

			TWeakObjectPtr<ASpaceSite> ActiveSite;
			FString ActiveSitePlace;
			TWeakObjectPtr<AStaticMeshActor> GroundSkirt;
			TArray<TWeakObjectPtr<AStaticMeshActor>> StagedProps;
			TArray<TWeakObjectPtr<APointLight>> StagedLights;
			TArray<TWeakObjectPtr<ASpaceNpc>> StagedNpcs;
			TArray<FActiveClaimRecord> ActiveClaims;
			FName StagedPropSiteKey = NAME_None;
			int32 StagedPropBuildingId = INDEX_NONE;

			TArray<FCombatShotSpec> Shots;
			int32 ShotIdx = 0;
			int32 SubPhase = 0; // 0 = stage scene, 1 = settle & measure, 2 = await PNG write
			double SubClock = 0.0;
			double QuietClock = 0.0;
			bool bRecapturedSky = false;
			bool bLoggedTimeout = false;
			FString PendingPath;

			float SavedExposureMinEV = 12.6f;
			bool bCapturedSavedExposure = false;
			float SavedSkyIntensity = 1.7f;
			bool bCapturedSavedSky = false;
			FRotator SavedSunRotation = FRotator::ZeroRotator;
			bool bCapturedSavedSun = false;

			double AnimTickAccumMs = 0.0;
			int32 AnimTickSamples = 0;
			FTelemetry Telemetry;
		};

		static FCombatShowcaseState GCombatShowcase;

		static bool ReadVec3Field(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, FVector& OutVec)
		{
			const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
			if (!InObj.IsValid() || !InObj->TryGetArrayField(InField, Arr) || !Arr || Arr->Num() < 3)
			{
				return false;
			}
			OutVec = FVector((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber(), (*Arr)[2]->AsNumber());
			return true;
		}

		static bool ReadVec2Field(const TSharedPtr<FJsonObject>& InObj, const TCHAR* InField, FVector2D& OutVec)
		{
			const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
			if (!InObj.IsValid() || !InObj->TryGetArrayField(InField, Arr) || !Arr || Arr->Num() < 2)
			{
				return false;
			}
			OutVec = FVector2D((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber());
			return true;
		}

		static TSharedPtr<FJsonObject> LoadPlaceReportJson(const FString& InPlaceName)
		{
			FString RawText;
			const FString JsonPath = FPaths::ProjectContentDir() / TEXT("Places") / (InPlaceName + TEXT(".json"));
			if (!FFileHelper::LoadFileToString(RawText, *JsonPath))
			{
				return nullptr;
			}
			TSharedPtr<FJsonObject> ParsedObj;
			TSharedRef<TJsonReader<>> Reader = TJsonReaderFactory<>::Create(RawText);
			FJsonSerializer::Deserialize(Reader, ParsedObj);
			return ParsedObj;
		}

		static void FindFlatPlanetAnchor(
			APlanetActor* PlanetBody,
			const FVector& FallbackGroundCm,
			const FVector& FallbackUp,
			const FVector& FallbackNorth,
			FVector& OutGroundCm,
			FVector& OutUp,
			FVector& OutNorth)
		{
			if (!PlanetBody)
			{
				OutGroundCm = FallbackGroundCm;
				OutUp = FallbackUp;
				OutNorth = FallbackNorth;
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
					if (H0 <= 2.0)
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
				OutGroundCm = FallbackGroundCm;
				OutUp = FallbackUp;
				OutNorth = FallbackNorth;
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

		/** Traces ground height from +350 cm down along -UpAxis so zero NPCs clip into floors or props. */
		static bool TraceGroundFrom350Cm(
			UWorld* InWorld,
			const FVector& RefWorldCm,
			const FVector& UpAxis,
			const TArray<AActor*>& IgnoreActors,
			FVector& OutSurfaceCm,
			const double MaxProbeUpCm = 350.0,
			const double MaxProbeDownCm = 520.0)
		{
			OutSurfaceCm = RefWorldCm;
			if (!InWorld)
			{
				return false;
			}
			FCollisionQueryParams Params(FName(TEXT("CombatShowcaseGroundTrace")), true);
			for (AActor* Ign : IgnoreActors)
			{
				if (Ign)
				{
					Params.AddIgnoredActor(Ign);
				}
			}
			const FVector StartCm = RefWorldCm + UpAxis * MaxProbeUpCm;
			const FVector EndCm = RefWorldCm - UpAxis * MaxProbeDownCm;
			FHitResult FloorHit;
			if (InWorld->LineTraceSingleByChannel(FloorHit, StartCm, EndCm, ECC_Visibility, Params)
				&& !FloorHit.bStartPenetrating
				&& FVector::DotProduct(FloorHit.ImpactNormal, UpAxis) > 0.72)
			{
				OutSurfaceCm = FloorHit.ImpactPoint;
				return true;
			}
			return false;
		}

		static void ReleaseStagedClaims()
		{
			if (ASpaceSite* CurSite = GCombatShowcase.ActiveSite.Get())
			{
				FSpaceSmartObjectRegistry& Registry = CurSite->SmartObjects();
				for (const FActiveClaimRecord& Rec : GCombatShowcase.ActiveClaims)
				{
					if (Rec.ClaimHandle != INDEX_NONE)
					{
						Registry.ReleaseClaim(Rec.ClaimHandle, Rec.ClaimantId);
					}
				}
				if (GCombatShowcase.StagedPropBuildingId != INDEX_NONE && GCombatShowcase.StagedPropSiteKey != NAME_None)
				{
					Registry.UnregisterBuilding(GCombatShowcase.StagedPropSiteKey, GCombatShowcase.StagedPropBuildingId);
				}
			}
			GCombatShowcase.ActiveClaims.Reset();
			GCombatShowcase.StagedPropSiteKey = NAME_None;
			GCombatShowcase.StagedPropBuildingId = INDEX_NONE;
		}

		static void CleanupStagedActors()
		{
			ReleaseStagedClaims();

			for (TWeakObjectPtr<ASpaceNpc>& WeakNpc : GCombatShowcase.StagedNpcs)
			{
				if (ASpaceNpc* NpcActor = WeakNpc.Get())
				{
					NpcActor->Destroy();
				}
			}
			GCombatShowcase.StagedNpcs.Reset();

			for (TWeakObjectPtr<AStaticMeshActor>& WeakProp : GCombatShowcase.StagedProps)
			{
				if (AStaticMeshActor* PropActor = WeakProp.Get())
				{
					PropActor->Destroy();
				}
			}
			GCombatShowcase.StagedProps.Reset();

			for (TWeakObjectPtr<APointLight>& WeakLight : GCombatShowcase.StagedLights)
			{
				if (APointLight* LightActor = WeakLight.Get())
				{
					LightActor->Destroy();
				}
			}
			GCombatShowcase.StagedLights.Reset();

			if (AStaticMeshActor* OldSkirt = GCombatShowcase.GroundSkirt.Get())
			{
				OldSkirt->Destroy();
			}
			GCombatShowcase.GroundSkirt.Reset();
		}

		static void DestroyActiveSite(FContext& Ctx)
		{
			CleanupStagedActors();
			if (ASpaceSite* OldSite = GCombatShowcase.ActiveSite.Get())
			{
				OldSite->ClearStreamedCityInteriors();
				OldSite->Destroy();
			}
			GCombatShowcase.ActiveSite.Reset();
			GCombatShowcase.ActiveSitePlace.Reset();
			Ctx.ActiveSite = nullptr;
		}

		static FVector ComputeToSunDirection(
			const FVector& EyeUp,
			const FVector& LookDir,
			const double SunElevDeg,
			const double SunAzimuthOffsetDeg)
		{
			FVector FlatFwd = LookDir - EyeUp * FVector::DotProduct(LookDir, EyeUp);
			FlatFwd = FlatFwd.IsNearlyZero() ? FVector::ForwardVector : FlatFwd.GetSafeNormal();
			const FVector RightAxis = FVector::CrossProduct(EyeUp, FlatFwd).GetSafeNormal();
			const double AzRad = FMath::DegreesToRadians(SunAzimuthOffsetDeg);
			const double ElRad = FMath::DegreesToRadians(SunElevDeg);
			const FVector HorizSun = (FlatFwd * FMath::Cos(AzRad) + RightAxis * FMath::Sin(AzRad)).GetSafeNormal();
			return (HorizSun * FMath::Cos(ElRad) + EyeUp * FMath::Sin(ElRad)).GetSafeNormal();
		}

		static void ApplyCombatLightingAndExposure(
			UWorld* InWorld,
			const FVector& EyeUp,
			const FVector& LookDir,
			const double SunElevDeg,
			const double SunAzimuthOffsetDeg,
			const bool bIndoorShot,
			const float MinEVOverride = -1.0f)
		{
			const float TargetMinEV = (MinEVOverride > 0.0f) ? MinEVOverride : (bIndoorShot ? 8.8f : 12.0f);
			const float TargetSkyInt = bIndoorShot ? 0.58f : ((MinEVOverride > 0.0f) ? 1.85f : 1.55f);

			if (InWorld)
			{
				for (TActorIterator<APostProcessVolume> It(InWorld); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						if (!GCombatShowcase.bCapturedSavedExposure)
						{
							GCombatShowcase.SavedExposureMinEV = Vol->Settings.AutoExposureMinBrightness;
							GCombatShowcase.bCapturedSavedExposure = true;
						}
						Vol->Settings.bOverride_AutoExposureMinBrightness = true;
						Vol->Settings.AutoExposureMinBrightness = TargetMinEV;
						break;
					}
				}
			}

			if (ASkyLight* SkyPtr = GCombatShowcase.SceneSkyLight.Get())
			{
				if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
				{
					if (!GCombatShowcase.bCapturedSavedSky)
					{
						GCombatShowcase.SavedSkyIntensity = SkyComp->Intensity;
						GCombatShowcase.bCapturedSavedSky = true;
					}
					SkyComp->SetIntensity(TargetSkyInt);
				}
			}

			if (ADirectionalLight* SunPtr = GCombatShowcase.SceneSunLight.Get())
			{
				if (!GCombatShowcase.bCapturedSavedSun)
				{
					GCombatShowcase.SavedSunRotation = SunPtr->GetActorRotation();
					GCombatShowcase.bCapturedSavedSun = true;
				}
				const FVector ToSunDir = ComputeToSunDirection(EyeUp, LookDir, SunElevDeg, SunAzimuthOffsetDeg);
				SunPtr->SetActorRotation(FRotationMatrix::MakeFromXZ((-ToSunDir).GetSafeNormal(), EyeUp).Rotator());
			}
		}

		static void RestoreLightingAndExposure(UWorld* InWorld)
		{
			if (GCombatShowcase.bCapturedSavedExposure && InWorld)
			{
				for (TActorIterator<APostProcessVolume> It(InWorld); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						Vol->Settings.AutoExposureMinBrightness = GCombatShowcase.SavedExposureMinEV;
						break;
					}
				}
			}
			if (GCombatShowcase.bCapturedSavedSky)
			{
				if (ASkyLight* SkyPtr = GCombatShowcase.SceneSkyLight.Get())
				{
					if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
					{
						SkyComp->SetIntensity(GCombatShowcase.SavedSkyIntensity);
					}
				}
			}
			if (GCombatShowcase.bCapturedSavedSun)
			{
				if (ADirectionalLight* SunPtr = GCombatShowcase.SceneSunLight.Get())
				{
					SunPtr->SetActorRotation(GCombatShowcase.SavedSunRotation);
				}
			}
		}

		static UMaterialInterface* ResolveGuaranteedPbrMaterial(const TCHAR* PreferredMatPath)
		{
			const TCHAR* Candidates[] = {
				PreferredMatPath,
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_SCInt_WallSlate.MI_PBR_SCInt_WallSlate"),
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_PaintedSteel.MI_PBR_PaintedSteel"),
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_ConcreteBrutalist.MI_PBR_ConcreteBrutalist"),
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_AsphaltPad.MI_PBR_AsphaltPad"),
			};
			for (const TCHAR* MatPath : Candidates)
			{
				if (MatPath && MatPath[0] != TEXT('\0'))
				{
					if (UMaterialInterface* LoadedMat = LoadObject<UMaterialInterface>(nullptr, MatPath))
					{
						return LoadedMat;
					}
				}
			}
			return nullptr;
		}

		static AStaticMeshActor* SpawnStagedStaticProp(
			UWorld* InWorld,
			const TCHAR* MeshAssetPath,
			const FTransform& WorldXf,
			const bool bEnableCollision,
			const TCHAR* FallbackMatPath = nullptr,
			const TCHAR* SecondaryMeshPath = nullptr)
		{
			if (!InWorld)
			{
				return nullptr;
			}
			UStaticMesh* LoadedMesh = MeshAssetPath ? LoadObject<UStaticMesh>(nullptr, MeshAssetPath) : nullptr;
			if (!LoadedMesh && SecondaryMeshPath && SecondaryMeshPath[0] != TEXT('\0'))
			{
				LoadedMesh = LoadObject<UStaticMesh>(nullptr, SecondaryMeshPath);
			}
			bool bUsedFallbackCube = false;
			if (!LoadedMesh)
			{
				LoadedMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
				bUsedFallbackCube = true;
			}
			if (!LoadedMesh)
			{
				return nullptr;
			}
			FActorSpawnParameters PropParams;
			PropParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* PropActor = InWorld->SpawnActor<AStaticMeshActor>(
				WorldXf.GetLocation(), WorldXf.GetRotation().Rotator(), PropParams);
			if (!PropActor || !PropActor->GetStaticMeshComponent())
			{
				if (PropActor)
				{
					PropActor->Destroy();
				}
				return nullptr;
			}
			PropActor->SetMobility(EComponentMobility::Movable);
			UStaticMeshComponent* MeshComp = PropActor->GetStaticMeshComponent();
			MeshComp->SetStaticMesh(LoadedMesh);
			if (bUsedFallbackCube)
			{
				// NEVER allow UE default grey-checkerboard WorldGridMaterial on any fallback shape!
				if (UMaterialInterface* SafePbrMat = ResolveGuaranteedPbrMaterial(FallbackMatPath))
				{
					const int32 NumMats = FMath::Max(1, MeshComp->GetNumMaterials());
					for (int32 MatIdx = 0; MatIdx < NumMats; ++MatIdx)
					{
						MeshComp->SetMaterial(MatIdx, SafePbrMat);
					}
				}
			}
			PropActor->SetActorScale3D(WorldXf.GetScale3D());
			MeshComp->SetCollisionEnabled(
				bEnableCollision ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
			GCombatShowcase.StagedProps.Add(PropActor);
			return PropActor;
		}

		static void SpawnFillPointLight(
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
					GCombatShowcase.StagedLights.Add(FillActor);
				}
			}
		}

		static void SpawnMuzzleFlashLight(UWorld* InWorld, const FVector& WorldCm)
		{
			SpawnFillPointLight(InWorld, WorldCm, FLinearColor(1.0f, 0.72f, 0.32f), 65000.f, 750.f);
		}

		/** Resolves the calibrated HeldPropId for a combat showcase NPC and syncs its visual attachment via ASpaceNpc. */
		static FName ResolveStagedHeldPropId(const FCombatNpcStageSpec& Spec)
		{
			if (Spec.Weapon == EStagedWeaponKind::Rifle)
			{
				return FName(TEXT("weapon_rifle"));
			}
			if (Spec.Weapon == EStagedWeaponKind::Pistol)
			{
				return FName(TEXT("weapon_pistol"));
			}
			return Spec.HeldPropId;
		}

		/** Updates live world-space Left-Hand Two-Bone IK target from ASpaceNpc's calibrated held weapon/crate handle. */
		static void SyncStagedCombatNpcLeftHandIK(ASpaceNpc* NpcActor)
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
			if (AnimInst->bPlayingReload || AnimInst->bPlayingEquip)
			{
				AnimInst->LeftHandIKAlpha = 0.0f;
				return;
			}
			const FSpaceCombatOverlayEval Eval = USpaceAnimInstance::ComputeCombatOverlayWeights(AnimInst->Bridge);
			const bool bWantLeftHandPropLock = Eval.bUseTwoHandGrip
				|| Eval.bIsCrateCarry
				|| (AnimInst->Bridge.WeaponForegripIKAlpha > 0.05f);
			if (!bWantLeftHandPropLock)
			{
				AnimInst->LeftHandIKAlpha = 0.0f;
				return;
			}
			FVector LeftPos = FVector::ZeroVector;
			FRotator LeftRot = FRotator::ZeroRotator;
			if (NpcActor->GetHeldPropLeftHandTargetWorld(LeftPos, LeftRot))
			{
				AnimInst->LeftHandIKTargetWorld = LeftPos;
				AnimInst->LeftHandIKRotationWorld = LeftRot;
				AnimInst->LeftHandIKAlpha = FMath::Max(
					AnimInst->Bridge.WeaponForegripIKAlpha,
					Eval.bIsCrateCarry ? 1.0f : Eval.LeftHandIKWeight);
			}
		}

		static void RefreshAllCombatStagedLeftHandIK()
		{
			for (TWeakObjectPtr<ASpaceNpc>& WeakNpc : GCombatShowcase.StagedNpcs)
			{
				if (ASpaceNpc* NpcActor = WeakNpc.Get())
				{
					SyncStagedCombatNpcLeftHandIK(NpcActor);
				}
			}
		}

		/** Sweeps an unobstructed open plaza floor patch (>= MinRadiusCm clear of benches/bollards/curbs/walls). */
		static FVector FindClearOpenPlazaFloorCm(
			UWorld* InWorld,
			const FVector& SearchOriginCm,
			const FVector& FwdDir,
			const FVector& RightDir,
			const FVector& UpAxis,
			const TArray<AActor*>& IgnoreActors,
			const double MinRadiusCm = 240.0)
		{
			FVector BestFloorCm = SearchOriginCm;
			TraceGroundFrom350Cm(InWorld, SearchOriginCm, UpAxis, IgnoreActors, BestFloorCm);
			if (!InWorld)
			{
				return BestFloorCm;
			}

			FCollisionQueryParams ClearParams(FName(TEXT("CombatOpenPatchCheck")), true);
			for (AActor* Ign : IgnoreActors)
			{
				if (Ign)
				{
					ClearParams.AddIgnoredActor(Ign);
				}
			}

			const double GridOffsetsCm[] = { 0.0, 260.0, -260.0, 520.0, -520.0 };
			const double HeightsCm[3] = { 24.0, 72.0, 128.0 };
			const FVector DiagA = (FwdDir + RightDir).GetSafeNormal();
			const FVector DiagB = (FwdDir - RightDir).GetSafeNormal();
			const FVector Dirs[8] = { FwdDir, -FwdDir, RightDir, -RightDir, DiagA, -DiagA, DiagB, -DiagB };
			double BestScore = -1.0e9;

			for (int32 Fi = 0; Fi < UE_ARRAY_COUNT(GridOffsetsCm); ++Fi)
			{
				for (int32 Ri = 0; Ri < UE_ARRAY_COUNT(GridOffsetsCm); ++Ri)
				{
					const FVector Cand = SearchOriginCm + FwdDir * GridOffsetsCm[Fi] + RightDir * GridOffsetsCm[Ri];
					FVector Surf = Cand;
					if (!TraceGroundFrom350Cm(InWorld, Cand, UpAxis, IgnoreActors, Surf))
					{
						continue;
					}
					// Reject elevated prop tops (benches, curbs, planters) that sit > 35 cm above reference street level.
					const double Dz = FMath::Abs(FVector::DotProduct(Surf - BestFloorCm, UpAxis));
					if (Dz > 35.0)
					{
						continue;
					}
					double MinClear = MinRadiusCm;
					for (int32 Hi = 0; Hi < 3; ++Hi)
					{
						const FVector Orig = Surf + UpAxis * HeightsCm[Hi];
						for (int32 Di = 0; Di < 8; ++Di)
						{
							FHitResult Hit;
							if (InWorld->LineTraceSingleByChannel(Hit, Orig, Orig + Dirs[Di] * MinRadiusCm, ECC_Visibility, ClearParams))
							{
								const double HitCm = Hit.bStartPenetrating ? 0.0 : static_cast<double>(Hit.Distance);
								MinClear = FMath::Min(MinClear, HitCm);
							}
						}
					}
					const double DistPenalty = (FMath::Abs(GridOffsetsCm[Fi]) + FMath::Abs(GridOffsetsCm[Ri])) * 0.25;
					const double Score = (MinClear >= MinRadiusCm - 10.0 ? 25000.0 : 0.0) + MinClear * 60.0 - DistPenalty;
					if (Score > BestScore)
					{
						BestScore = Score;
						BestFloorCm = Surf;
					}
				}
			}
			return BestFloorCm;
		}

		/** Verifies unobstructed open sky straight overhead (+35 m) AND unobstructed direct sunlight ray (+60 m). */
		static bool HasClearOverheadAndSun(
			UWorld* InWorld,
			const FVector& FloorWorldCm,
			const FVector& UpAxis,
			const FVector& ToSunDir,
			const TArray<AActor*>& IgnoreActors,
			bool& bOutSkyClear,
			bool& bOutSunClear)
		{
			bOutSkyClear = true;
			bOutSunClear = true;
			if (!InWorld)
			{
				return true;
			}
			FCollisionQueryParams Params(FName(TEXT("CombatShowcaseSkySunTrace")), true);
			for (AActor* Ign : IgnoreActors)
			{
				if (Ign)
				{
					Params.AddIgnoredActor(Ign);
				}
			}

			const FVector HeadOriginCm = FloorWorldCm + UpAxis * 165.0;
			FHitResult SkyHit;
			bOutSkyClear = !InWorld->LineTraceSingleByChannel(
				SkyHit, HeadOriginCm, HeadOriginCm + UpAxis * 3500.0, ECC_Visibility, Params);

			const FVector SafeSunDir = ToSunDir.IsNearlyZero() ? UpAxis : ToSunDir.GetSafeNormal();
			const FVector ChestOriginCm = FloorWorldCm + UpAxis * 145.0;
			FHitResult SunHit;
			bOutSunClear = !InWorld->LineTraceSingleByChannel(
				SunHit, ChestOriginCm, ChestOriginCm + SafeSunDir * 6000.0, ECC_Visibility, Params);

			return bOutSkyClear && bOutSunClear;
		}

		/**
		 * Sweeps a flat open-air starport apron patch verifying horizontal clearance, clear sky overhead,
		 * AND direct unobstructed sun rays across BOTH lateral operator positions so zero gantries,
		 * overhangs, or floating planters cast shadows over either combatant.
		 */
		static FVector FindSunlitOpenApronFloorCm(
			UWorld* InWorld,
			const FVector& SearchOriginCm,
			const FVector& FwdDir,
			const FVector& RightDir,
			const FVector& UpAxis,
			const FVector& ToSunDir,
			const TArray<AActor*>& IgnoreActors,
			const double MinRadiusCm,
			const double OperatorLateralSpanCm,
			bool& bOutSkyClear,
			bool& bOutSunClear)
		{
			FVector RefFloorCm = SearchOriginCm;
			TraceGroundFrom350Cm(InWorld, SearchOriginCm, UpAxis, IgnoreActors, RefFloorCm);
			bOutSkyClear = true;
			bOutSunClear = true;
			if (!InWorld)
			{
				return RefFloorCm;
			}

			FCollisionQueryParams ClearParams(FName(TEXT("CombatSunlitApronCheck")), true);
			for (AActor* Ign : IgnoreActors)
			{
				if (Ign)
				{
					ClearParams.AddIgnoredActor(Ign);
				}
			}

			const double GridOffsetsCm[] = { 0.0, 400.0, -400.0, 800.0, -800.0, 1200.0, -1200.0 };
			const double HeightsCm[3] = { 35.0, 95.0, 155.0 };
			const FVector DiagA = (FwdDir + RightDir).GetSafeNormal();
			const FVector DiagB = (FwdDir - RightDir).GetSafeNormal();
			const FVector Dirs[8] = { FwdDir, -FwdDir, RightDir, -RightDir, DiagA, -DiagA, DiagB, -DiagB };

			FVector BestFloorCm = RefFloorCm;
			double BestScore = -1.0e9;
			bool bBestSky = false;
			bool bBestSun = false;

			for (int32 Fi = 0; Fi < UE_ARRAY_COUNT(GridOffsetsCm); ++Fi)
			{
				for (int32 Ri = 0; Ri < UE_ARRAY_COUNT(GridOffsetsCm); ++Ri)
				{
					const FVector Cand = SearchOriginCm + FwdDir * GridOffsetsCm[Fi] + RightDir * GridOffsetsCm[Ri];
					FVector Surf = Cand;
					if (!TraceGroundFrom350Cm(InWorld, Cand, UpAxis, IgnoreActors, Surf))
					{
						continue;
					}
					const double Dz = FMath::Abs(FVector::DotProduct(Surf - RefFloorCm, UpAxis));
					if (Dz > 35.0)
					{
						continue;
					}

					double MinClear = MinRadiusCm;
					for (int32 Hi = 0; Hi < 3; ++Hi)
					{
						const FVector Orig = Surf + UpAxis * HeightsCm[Hi];
						for (int32 Di = 0; Di < 8; ++Di)
						{
							FHitResult Hit;
							if (InWorld->LineTraceSingleByChannel(Hit, Orig, Orig + Dirs[Di] * MinRadiusCm, ECC_Visibility, ClearParams))
							{
								const double HitCm = Hit.bStartPenetrating ? 0.0 : static_cast<double>(Hit.Distance);
								MinClear = FMath::Min(MinClear, HitCm);
							}
						}
					}

					bool bSkyC = true, bSunC = true;
					bool bSkyR = true, bSunR = true;
					bool bSkyL = true, bSunL = true;
					HasClearOverheadAndSun(InWorld, Surf, UpAxis, ToSunDir, IgnoreActors, bSkyC, bSunC);
					HasClearOverheadAndSun(InWorld, Surf + RightDir * OperatorLateralSpanCm, UpAxis, ToSunDir, IgnoreActors, bSkyR, bSunR);
					HasClearOverheadAndSun(InWorld, Surf - RightDir * OperatorLateralSpanCm, UpAxis, ToSunDir, IgnoreActors, bSkyL, bSunL);
					const bool bAllSky = bSkyC && bSkyR && bSkyL;
					const bool bAllSun = bSunC && bSunR && bSunL;

					const double DistPenalty = (FMath::Abs(GridOffsetsCm[Fi]) + FMath::Abs(GridOffsetsCm[Ri])) * 0.15;
					const double Score = (bAllSky ? 40000.0 : 0.0)
						+ (bAllSun ? 40000.0 : 0.0)
						+ (MinClear >= MinRadiusCm - 10.0 ? 25000.0 : 0.0)
						+ MinClear * 50.0
						- DistPenalty;
					if (Score > BestScore)
					{
						BestScore = Score;
						BestFloorCm = Surf;
						bBestSky = bAllSky;
						bBestSun = bAllSun;
					}
				}
			}

			bOutSkyClear = bBestSky;
			bOutSunClear = bBestSun;
			return BestFloorCm;
		}

		/** Verifies direct LineTraceSingleByChannel LOS from EyeCm to BOTH staged operator upper-torsos. */
		static bool VerifyDualOperatorLineOfSight(
			UWorld* InWorld,
			const FVector& EyeCm,
			const FVector& OpAChestCm,
			const FVector& OpBChestCm,
			const TArray<AActor*>& IgnoreActors,
			bool& bOutLosA,
			bool& bOutLosB)
		{
			bOutLosA = true;
			bOutLosB = true;
			if (!InWorld)
			{
				return true;
			}
			FCollisionQueryParams Params(FName(TEXT("CombatDualOperatorLOS")), true);
			for (AActor* Ign : IgnoreActors)
			{
				if (Ign)
				{
					Params.AddIgnoredActor(Ign);
				}
			}

			FHitResult HitA;
			bOutLosA = !InWorld->LineTraceSingleByChannel(HitA, EyeCm, OpAChestCm, ECC_Visibility, Params);
			FHitResult HitB;
			bOutLosB = !InWorld->LineTraceSingleByChannel(HitB, EyeCm, OpBChestCm, ECC_Visibility, Params);
			return bOutLosA && bOutLosB;
		}

		/**
		 * Spawns an assembled Phase B MetaHuman combatant with floor grounding from +350 cm down,
		 * SetActorTickEnabled(false) to preserve staged AnimBridge poses, weapon attachment, and
		 * full locked Seam A VS2 FSpaceNpcAnimBridgeState population.
		 */
		static ASpaceNpc* SpawnStagedCombatNpc(
			UWorld* InWorld,
			const FCombatNpcStageSpec& Spec,
			const TArray<AActor*>& GroundIgnoreActors)
		{
			if (!InWorld)
			{
				return nullptr;
			}
			const FVector SafeUp = Spec.PlanetUp.IsNearlyZero() ? FVector::UpVector : Spec.PlanetUp.GetSafeNormal();
			FVector SafeFace = Spec.FacingWorld - SafeUp * FVector::DotProduct(Spec.FacingWorld, SafeUp);
			SafeFace = SafeFace.IsNearlyZero() ? FVector::ForwardVector : SafeFace.GetSafeNormal();

			FVector GroundedFloorCm = Spec.DesiredFloorWorldCm;
			if (!Spec.bSkipFloorTrace)
			{
				FVector TracedCm = GroundedFloorCm;
				const double ProbeUp = Spec.bHasSeatHip ? 120.0 : 350.0;
				const double ProbeDown = Spec.bHasSeatHip ? 200.0 : 520.0;
				if (TraceGroundFrom350Cm(InWorld, GroundedFloorCm, SafeUp, GroundIgnoreActors, TracedCm, ProbeUp, ProbeDown))
				{
					const double DeltaZ = FVector::DotProduct(TracedCm - GroundedFloorCm, SafeUp);
					if (DeltaZ >= -260.0 && DeltaZ <= 240.0)
					{
						GroundedFloorCm = TracedCm;
					}
				}
			}
			if (Spec.bHasSeatHip)
			{
				const double DeltaAlongUp = FVector::DotProduct(Spec.SeatHipWorldCm - GroundedFloorCm, SafeUp);
				GroundedFloorCm = Spec.SeatHipWorldCm - SafeUp * DeltaAlongUp;
			}

			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceNpc* NpcActor = InWorld->SpawnActor<ASpaceNpc>(GroundedFloorCm, FRotator::ZeroRotator, SpawnParams);
			if (!NpcActor)
			{
				return nullptr;
			}

			NpcActor->Stand(Spec.Role, Spec.Seed, GroundedFloorCm, SafeFace, SafeUp, -1);
			// CRITICAL: Disable ASpaceNpc actor tick so ASpaceNpc::TickWorld() never overwrites staged combat Bridge poses!
			NpcActor->SetActorTickEnabled(false);

			const FName ResolvedHeldId = ResolveStagedHeldPropId(Spec);
			if (!ResolvedHeldId.IsNone())
			{
				if (USkeletalMeshComponent* GripBody = NpcActor->BodyMesh())
				{
					const FName VerifiedGripSocket = SpaceMetaHuman::HandGripSocket(GripBody);
					(void)VerifiedGripSocket;
				}
				NpcActor->SyncHeldPropVisual(ResolvedHeldId);
			}
			UStaticMeshComponent* WeaponComp = NpcActor->GetHeldPropMeshComponent();

			if (USkeletalMeshComponent* BodyComp = NpcActor->BodyMesh())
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
					AnimInst->GroundVelocity = Spec.GroundVelLocalCm * 0.01;
					AnimInst->AimPitchRad = static_cast<float>(FMath::DegreesToRadians(Spec.AimOffsetPitchDeg));
					AnimInst->Stance = (Spec.Weapon == EStagedWeaponKind::Rifle)
						? ESpaceStance::Rifle
						: ((Spec.Weapon == EStagedWeaponKind::Pistol) ? ESpaceStance::Pistol : ESpaceStance::Unarmed);
					AnimInst->bPlayingReload = Spec.bPlayingReload;
					AnimInst->ReloadNormalizedTime = FMath::Clamp(Spec.ReloadNormalizedTime, 0.0f, 1.0f);
					AnimInst->bPlayingEquip = Spec.bPlayingEquip;
					AnimInst->EquipNormalizedTime = FMath::Clamp(Spec.EquipNormalizedTime, 0.0f, 1.0f);

					FSpaceNpcAnimBridgeState& Br = AnimInst->Bridge;
					Br.bMetaHumanPipelineActive = true;
					Br.PlanetUpWorld = SafeUp;
					Br.DesiredGroundVelLocalCm = Spec.GroundVelLocalCm;
					Br.FacingYawDeltaRad = 0.0f;
					Br.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(Spec.Overlay);
					if (Spec.bHasSeatHip)
					{
						Br.LayerSpec.bIsSeated = true;
					}
					const bool bUseExplicitHandIK = (Spec.bHasLeftHandIK || Spec.bHasRightHandIK);
					Br.LayerSpec.bRequiresLeftHandIK = Spec.bHasLeftHandIK || (Spec.WeaponForegripIKAlpha > 0.05f);
					Br.LayerSpec.bRequiresRightHandIK = Spec.bHasRightHandIK;
					Br.bInSmartObjectSlot = Spec.bInSmartObjectSlot;
					Br.ActiveSlotKind = Spec.ActiveSlotKind;
					Br.ContextualAnimAssetPath = Spec.ContextualAnimPath;
					Br.SeatHipTargetWorldCm = Spec.SeatHipWorldCm;
					Br.bHasSeatHipTarget = Spec.bHasSeatHip;
					Br.LeftHandIKWorldCm = Spec.bHasLeftHandIK ? Spec.LeftHandIKWorldCm : FVector::ZeroVector;
					Br.RightHandIKWorldCm = Spec.bHasRightHandIK ? Spec.RightHandIKWorldCm : FVector::ZeroVector;
					Br.HandIKAlpha = bUseExplicitHandIK ? 1.0f : 0.0f;
					Br.HeldPropId = ResolvedHeldId;
					Br.LookAtWorldCm = Spec.LookAtWorldCm;
					Br.bHasLookAtTarget = Spec.bHasLookAt;
					Br.Mood = Spec.Mood;
					Br.Gesture = Spec.Gesture;
					Br.bIsSpeaking = false;
					Br.bYieldingToPlayer = false;
					Br.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
						Spec.Mood, false, Spec.Gesture, 1.2f, false, 1.0f);
					Br.ViewerDistanceCm = 300.0f;

					// Locked Seam A VS2 additive combat & tactical cover fields
					Br.CoverNormalWorld = Spec.CoverNormalWorld.IsNearlyZero()
						? FVector::ZeroVector
						: USpaceAnimInstance::ProjectCoverNormalToTangentPlane(Spec.CoverNormalWorld, SafeUp);
					Br.CoverPeekWorldCm = Spec.CoverPeekWorldCm;
					Br.CoverPeekMode = Spec.CoverPeekMode;
					Br.bWeaponPistol = (Spec.Weapon == EStagedWeaponKind::Pistol);
					Br.AimOffsetYawDeg = FMath::Clamp(Spec.AimOffsetYawDeg, -90.0f, 90.0f);
					Br.AimOffsetPitchDeg = FMath::Clamp(Spec.AimOffsetPitchDeg, -65.0f, 70.0f);
					Br.WeaponForegripIKAlpha = FMath::Clamp(Spec.WeaponForegripIKAlpha, 0.0f, 1.0f);
					Br.RecoilPulseId = Spec.RecoilPulseId;
					Br.MeleeActionId = Spec.MeleeActionId;
					Br.ActiveCombatMontageSlot = Spec.ActiveCombatMontageSlot;

					if (Spec.RecoilPulseId > 0u)
					{
						AnimInst->Fire();
						++GCombatShowcase.Telemetry.RecoilPulsesTriggered;
					}
					if (Spec.MeleeActionId > 0u)
					{
						++GCombatShowcase.Telemetry.MeleeActionsTriggered;
					}

					// Seed calibrated Two-Bone Left-Hand IK target immediately from the attached weapon/crate handle.
					BodyComp->UpdateComponentToWorld();
					BodyComp->TickAnimation(0.03f, false);
					BodyComp->RefreshBoneTransforms();
					SyncStagedCombatNpcLeftHandIK(NpcActor);
				}
			}

			if (Spec.bSpawnMuzzleFlash)
			{
				const FVector FlashPosCm = WeaponComp
					? WeaponComp->GetComponentTransform().TransformPosition(
						Spec.Weapon == EStagedWeaponKind::Pistol ? FVector(18.0, 0.0, 7.2) : FVector(52.0, 0.0, 9.2))
					: (GroundedFloorCm + SafeFace * 68.0 + SafeUp * 136.0);
				SpawnMuzzleFlashLight(InWorld, FlashPosCm);
			}

			GCombatShowcase.StagedNpcs.Add(NpcActor);
			return NpcActor;
		}

		struct FFiveRayConeResult
		{
			bool bEyePenetrating = false;
			bool bLensWallsClear = false;
			bool bCenterReachesTarget = false;
			double CenterHitCm = 0.0;
			double MinConeHitCm = 0.0;
		};

		static FFiveRayConeResult EvaluateFiveRayCone(
			UWorld* InWorld,
			const FVector& EyeCm,
			const FVector& TargetCm,
			const FVector& UpAxis,
			const FCollisionQueryParams& TraceParams)
		{
			FFiveRayConeResult Res;
			const FVector Delta = TargetCm - EyeCm;
			const double DistToTarget = Delta.Size();
			if (!InWorld || DistToTarget < 25.0)
			{
				return Res;
			}
			const FVector Fwd = Delta / DistToTarget;
			FVector Right = FVector::CrossProduct(UpAxis, Fwd);
			Right = Right.IsNearlyZero() ? FVector::RightVector : Right.GetSafeNormal();
			const FVector CamUp = FVector::CrossProduct(Fwd, Right).GetSafeNormal();

			auto TraceLenCm = [&](const FVector& RayDir, const double MaxLenCm, bool& bOutPen) -> double
			{
				FHitResult Hit;
				if (InWorld->LineTraceSingleByChannel(Hit, EyeCm, EyeCm + RayDir * MaxLenCm, ECC_Visibility, TraceParams))
				{
					bOutPen = Hit.bStartPenetrating;
					return Hit.bStartPenetrating ? 0.0 : static_cast<double>(Hit.Distance);
				}
				bOutPen = false;
				return MaxLenCm;
			};

			const double CosH = FMath::Cos(FMath::DegreesToRadians(18.0));
			const double SinH = FMath::Sin(FMath::DegreesToRadians(18.0));
			const double CosV = FMath::Cos(FMath::DegreesToRadians(12.0));
			const double SinV = FMath::Sin(FMath::DegreesToRadians(12.0));

			const FVector ConeDirs[5] = {
				Fwd,
				(Fwd * CosH - Right * SinH).GetSafeNormal(),
				(Fwd * CosH + Right * SinH).GetSafeNormal(),
				(Fwd * CosV + CamUp * SinV).GetSafeNormal(),
				(Fwd * CosV - CamUp * SinV).GetSafeNormal(),
			};

			double MinHit = 1.0e9;
			for (int32 RayIdx = 0; RayIdx < 5; ++RayIdx)
			{
				bool bPen = false;
				const double LenCm = TraceLenCm(ConeDirs[RayIdx], FMath::Max(DistToTarget + 120.0, 500.0), bPen);
				if (bPen)
				{
					Res.bEyePenetrating = true;
				}
				if (RayIdx == 0)
				{
					Res.CenterHitCm = LenCm;
				}
				MinHit = FMath::Min(MinHit, LenCm);
			}
			Res.MinConeHitCm = MinHit;
			Res.bCenterReachesTarget = (!Res.bEyePenetrating) && (Res.CenterHitCm >= FMath::Max(DistToTarget - 35.0, 120.0));

			Res.bLensWallsClear = !Res.bEyePenetrating;
			const FVector WallProbes[3] = { Right, -Right, -Fwd };
			for (int32 WIdx = 0; WIdx < 3 && Res.bLensWallsClear; ++WIdx)
			{
				bool bPenW = false;
				const double WallDist = TraceLenCm(WallProbes[WIdx], 42.0, bPenW);
				if (bPenW || WallDist < 32.0)
				{
					Res.bLensWallsClear = false;
				}
			}
			return Res;
		}

		static void ResolveSafeFocusCamera(
			UWorld* InWorld,
			const FVector& FocusWorldCm,
			const FVector& PreferredFrontDir,
			const FVector& UpAxis,
			const double IdealDistCm,
			const double EyeHeightCm,
			const double TargetHeightCm,
			const TArray<AActor*>& IgnoreActors,
			FVector& OutEyeCm,
			FVector& OutTargetCm)
		{
			OutTargetCm = FocusWorldCm + UpAxis * TargetHeightCm;
			FVector FlatFront = PreferredFrontDir - UpAxis * FVector::DotProduct(PreferredFrontDir, UpAxis);
			FlatFront = FlatFront.IsNearlyZero() ? FVector::ForwardVector : FlatFront.GetSafeNormal();
			const FVector RightAxis = FVector::CrossProduct(UpAxis, FlatFront).GetSafeNormal();

			FCollisionQueryParams TraceParams(FName(TEXT("CombatShowcaseSafeCam")), true);
			for (AActor* Ign : IgnoreActors)
			{
				if (Ign)
				{
					TraceParams.AddIgnoredActor(Ign);
				}
			}

			const double CandAnglesDeg[] = { 18.0, -18.0, 36.0, -36.0, 0.0, 54.0, -54.0, 74.0, -74.0 };
			double BestScore = -1.0e9;
			FVector BestEye = FocusWorldCm + FlatFront * IdealDistCm + UpAxis * EyeHeightCm;

			for (int32 AngIdx = 0; AngIdx < UE_ARRAY_COUNT(CandAnglesDeg); ++AngIdx)
			{
				const double Rad = FMath::DegreesToRadians(CandAnglesDeg[AngIdx]);
				const FVector RayOut = (FlatFront * FMath::Cos(Rad) + RightAxis * FMath::Sin(Rad)).GetSafeNormal();
				const FVector IdealEye = FocusWorldCm + RayOut * IdealDistCm + UpAxis * EyeHeightCm;
				const FVector Delta = IdealEye - OutTargetCm;
				const double WantDist = Delta.Size();
				if (WantDist < 20.0)
				{
					continue;
				}
				const FVector DirToEye = Delta / WantDist;

				FVector CandEye = IdealEye;
				double ClearDist = WantDist;
				FHitResult Hit;
				if (InWorld && InWorld->LineTraceSingleByChannel(Hit, OutTargetCm, IdealEye, ECC_Visibility, TraceParams))
				{
					if (Hit.bStartPenetrating)
					{
						ClearDist = 0.0;
					}
					else
					{
						ClearDist = FMath::Max(0.0, static_cast<double>(Hit.Distance) - 38.0);
						CandEye = OutTargetCm + DirToEye * ClearDist;
					}
				}

				const FFiveRayConeResult Cone = EvaluateFiveRayCone(InWorld, CandEye, OutTargetCm, UpAxis, TraceParams);
				const bool bHeroClear = Cone.bCenterReachesTarget && Cone.bLensWallsClear && (Cone.MinConeHitCm > 155.0) && (ClearDist >= 145.0);

				const double Score = (bHeroClear ? 25000.0 : (Cone.bCenterReachesTarget ? 6000.0 : -5000.0))
					+ FMath::Min(ClearDist, IdealDistCm) * 3.0
					+ FMath::Min(Cone.MinConeHitCm, 400.0) * 2.0
					- static_cast<double>(AngIdx) * 45.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					BestEye = CandEye;
				}
			}
			OutEyeCm = BestEye;
		}

		static bool ResolveCantinaInteriorRoom(
			const ASpaceSite* SitePtr,
			FCombatShotSpec& InOutShot,
			FResolvedRoomInfo& OutRoomInfo)
		{
			OutRoomInfo = FResolvedRoomInfo();
			if (!SitePtr || !SitePtr->HasCityInteriorManifest())
			{
				return false;
			}
			const FSpaceCityInteriorManifest& Manifest = SitePtr->CityInteriors();
			const FSpaceCityBuildingInterior* BestBldg = nullptr;
			const FSpaceCityInteriorRoom* BestRoom = nullptr;
			double BestScore = -1.0e9;

			for (const FSpaceCityBuildingInterior& Bldg : Manifest.Buildings)
			{
				if (!Bldg.bFullShell || Bldg.Rooms.IsEmpty() || Bldg.Props.Num() < 4)
				{
					continue;
				}
				const bool bExactId = !InOutShot.PreferredBuildingId.IsEmpty()
					&& Bldg.BuildingId.Equals(InOutShot.PreferredBuildingId, ESearchCase::IgnoreCase);
				double BldgScore = bExactId ? 50000.0 : 0.0;
				if (!bExactId)
				{
					for (int32 ArchIdx = 0; ArchIdx < InOutShot.PreferredArchetypes.Num(); ++ArchIdx)
					{
						if (Bldg.Archetype.Equals(InOutShot.PreferredArchetypes[ArchIdx], ESearchCase::IgnoreCase))
						{
							BldgScore = 6000.0 - static_cast<double>(ArchIdx) * 450.0;
							break;
						}
					}
					if (!InOutShot.PreferredArchetypes.IsEmpty() && BldgScore <= 0.0)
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
					if (RmSize.X < 5.0 || RmSize.Y < 5.0 || RmSize.Z < 2.6)
					{
						continue;
					}
					double RoleScore = (Rm.FloorIndex == 0) ? 500.0 : 0.0;
					for (int32 RIdx = 0; RIdx < InOutShot.PreferredRoomRoles.Num(); ++RIdx)
					{
						if (Rm.Role.Equals(InOutShot.PreferredRoomRoles[RIdx], ESearchCase::IgnoreCase)
							|| Rm.Role.Contains(InOutShot.PreferredRoomRoles[RIdx], ESearchCase::IgnoreCase))
						{
							RoleScore += 20000.0 - static_cast<double>(RIdx) * 2000.0;
							break;
						}
					}
					const double TotalScore = BldgScore + RoleScore + FMath::Min(RmSize.X * RmSize.Y, 180.0) * 12.0;
					if (TotalScore > BestScore)
					{
						BestScore = TotalScore;
						BestBldg = &Bldg;
						BestRoom = &Rm;
					}
				}
			}

			if (!BestBldg || !BestRoom)
			{
				return false;
			}

			const FBox& B = BestRoom->LocalBoundsM;
			const double RoomW = FMath::Max(B.Max.X - B.Min.X, 2.0);
			const double RoomD = FMath::Max(B.Max.Y - B.Min.Y, 2.0);
			const double RoomH = FMath::Max(B.Max.Z - B.Min.Z, 2.8);
			const double MidX = 0.5 * (B.Min.X + B.Max.X);
			const double MidY = 0.5 * (B.Min.Y + B.Max.Y);

			OutRoomInfo.bValid = true;
			OutRoomInfo.RoomCenterSiteM = BestBldg->BuildingLocalToSiteM(FVector(MidX, MidY, B.Min.Z));
			OutRoomInfo.RoomSizeM = FVector(RoomW, RoomD, RoomH);

			const FVector LocalAxisX = BestBldg->BuildingLocalToSiteM(FVector(MidX + 1.0, MidY, B.Min.Z))
				- OutRoomInfo.RoomCenterSiteM;
			const FVector LocalAxisY = BestBldg->BuildingLocalToSiteM(FVector(MidX, MidY + 1.0, B.Min.Z))
				- OutRoomInfo.RoomCenterSiteM;
			OutRoomInfo.RoomLongAxisSite = ((RoomW >= RoomD) ? LocalAxisX : LocalAxisY).GetSafeNormal();
			OutRoomInfo.RoomShortAxisSite = ((RoomW >= RoomD) ? LocalAxisY : LocalAxisX).GetSafeNormal();

			const double Xs[2] = {B.Min.X, B.Max.X};
			const double Ys[2] = {B.Min.Y, B.Max.Y};
			const double Zs[2] = {B.Min.Z, B.Max.Z};
			int32 CornerIdx = 0;
			for (int32 Xi = 0; Xi < 2; ++Xi)
			{
				for (int32 Yi = 0; Yi < 2; ++Yi)
				{
					for (int32 Zi = 0; Zi < 2; ++Zi)
					{
						OutRoomInfo.RoomCornersSiteM[CornerIdx++] = BestBldg->BuildingLocalToSiteM(FVector(Xs[Xi], Ys[Yi], Zs[Zi]));
					}
				}
			}
			OutRoomInfo.RoomPropPositionsSiteM.Reset();
			for (const FSpaceCityInteriorProp& Pr : BestBldg->Props)
			{
				if (Pr.FloorIndex == BestRoom->FloorIndex)
				{
					const FVector PropSiteM = !Pr.WorldPosM.IsNearlyZero()
						? Pr.WorldPosM
						: BestBldg->BuildingLocalToSiteM(Pr.LocalPosM);
					OutRoomInfo.RoomPropPositionsSiteM.Add(PropSiteM);
				}
			}
			OutRoomInfo.RefreshWorldBounds(SitePtr);
			InOutShot.AnchorSiteM = BestBldg->WorldCenterM;
			OutRoomInfo.DebugLabel = FString::Printf(
				TEXT("bldg=%s arch=%s room=%s fl=%d (%.1fx%.1fx%.1fm)"),
				*BestBldg->BuildingId, *BestBldg->Archetype, *BestRoom->Role,
				BestRoom->FloorIndex, RoomW, RoomD, RoomH);
			return true;
		}

		static void BuildShotList(TArray<FCombatShotSpec>& OutShots)
		{
			OutShots.Reset();

			const TSharedPtr<FJsonObject> MeridianJson = LoadPlaceReportJson(TEXT("meridian_v2"));
			const TSharedPtr<FJsonObject> MosKarranJson = LoadPlaceReportJson(TEXT("mos_karran_v2"));

			FVector MeridianPlazaM(313.01, 370.31, 3.42);
			FVector MeridianPlazaDir(-0.999, 0.036, 0.0);
			if (MeridianJson.IsValid())
			{
				const TSharedPtr<FJsonObject>* SpotsObj = nullptr;
				if (MeridianJson->TryGetObjectField(TEXT("player_spots"), SpotsObj) && SpotsObj && SpotsObj->IsValid())
				{
					for (const TCHAR* SpotKey : {TEXT("scifi_grand_promenade"), TEXT("capitol_plaza"), TEXT("arrivals")})
					{
						const TSharedPtr<FJsonObject>* Entry = nullptr;
						FVector ParsedP;
						if ((*SpotsObj)->TryGetObjectField(SpotKey, Entry) && Entry && ReadVec3Field(*Entry, TEXT("point"), ParsedP))
						{
							MeridianPlazaM = ParsedP;
							FVector ParsedF;
							if (ReadVec3Field(*Entry, TEXT("facing"), ParsedF) && ParsedF.SizeSquared2D() > 1.0e-4)
							{
								MeridianPlazaDir = FVector(ParsedF.X, ParsedF.Y, 0.0).GetSafeNormal();
							}
							break;
						}
					}
				}
			}

			FVector MeridianPad1M(-294.02, 252.72, 3.2);
			FVector MeridianPad1Dir(0.995, 0.105, 0.0);
			if (MeridianJson.IsValid())
			{
				const TArray<TSharedPtr<FJsonValue>>* PadsArr = nullptr;
				if (MeridianJson->TryGetArrayField(TEXT("pads"), PadsArr) && PadsArr && !PadsArr->IsEmpty())
				{
					const TSharedPtr<FJsonObject> PadObj = (*PadsArr)[0].IsValid() ? (*PadsArr)[0]->AsObject() : nullptr;
					FVector ParsedPadC;
					if (PadObj.IsValid() && ReadVec3Field(PadObj, TEXT("centre"), ParsedPadC))
					{
						MeridianPad1M = ParsedPadC;
						FVector ParsedNose;
						if (ReadVec3Field(PadObj, TEXT("nose"), ParsedNose) && ParsedNose.SizeSquared2D() > 1.0e-4)
						{
							MeridianPad1Dir = FVector(ParsedNose.X, ParsedNose.Y, 0.0).GetSafeNormal();
						}
					}
				}
			}

			FVector CatwalkOriginM(1875.7, -142.45, 7.42);
			double CatwalkYawDeg = 274.5;
			double CatwalkDeckZM = 11.27;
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
						if (!Obj.IsValid() || !ReadVec2Field(Obj, TEXT("origin"), Org2D))
						{
							continue;
						}
						double SurfZ = 3.42;
						double CurCatZ = 7.27;
						double CurYaw = 0.0;
						bool bUpperTier = false;
						bool bHasStairs = false;
						Obj->TryGetNumberField(TEXT("surf_z"), SurfZ);
						Obj->TryGetNumberField(TEXT("cat_z"), CurCatZ);
						Obj->TryGetNumberField(TEXT("alley_yaw_deg"), CurYaw);
						Obj->TryGetBoolField(TEXT("has_upper_tier"), bUpperTier);
						Obj->TryGetBoolField(TEXT("has_stairs"), bHasStairs);
						const int32 Score = (bUpperTier ? 40 : 0) + (bHasStairs ? 30 : 0);
						if (Score > BestCatScore)
						{
							BestCatScore = Score;
							CatwalkOriginM = FVector(Org2D.X, Org2D.Y, SurfZ);
							CatwalkDeckZM = CurCatZ;
							CatwalkYawDeg = CurYaw;
						}
					}
				}
			}
			const double CatRad = FMath::DegreesToRadians(CatwalkYawDeg);
			const FVector CatDir(FMath::Cos(CatRad), FMath::Sin(CatRad), 0.0);

			FVector KharisAnchorM(0.0, 0.0, 4.0);
			FVector KharisAnchorDir(0.9781, -0.2079, 0.0);
			if (MosKarranJson.IsValid())
			{
				const TSharedPtr<FJsonObject>* SpotsObj = nullptr;
				if (MosKarranJson->TryGetObjectField(TEXT("player_spots"), SpotsObj) && SpotsObj && SpotsObj->IsValid())
				{
					for (const auto& Pair : (*SpotsObj)->Values)
					{
						const TSharedPtr<FJsonObject> SpotObj = Pair.Value.IsValid() ? Pair.Value->AsObject() : nullptr;
						FVector ParsedP;
						if (SpotObj.IsValid() && ReadVec3Field(SpotObj, TEXT("point"), ParsedP))
						{
							KharisAnchorM = ParsedP;
							FVector ParsedF;
							if (ReadVec3Field(SpotObj, TEXT("facing"), ParsedF) && ParsedF.SizeSquared2D() > 1.0e-4)
							{
								KharisAnchorDir = FVector(ParsedF.X, ParsedF.Y, 0.0).GetSafeNormal();
							}
							break;
						}
					}
				}
			}

			// Shot 1: Rifle Low-Ready Patrol (Port Meridian dusk catwalk)
			{
				FCombatShotSpec S;
				S.FileName = ShotFileName(0);
				S.Label = ShotLabel(0);
				S.Domain = ECombatShotDomain::RifleLowReadyCatwalk;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = FVector(CatwalkOriginM.X, CatwalkOriginM.Y, CatwalkDeckZM);
				S.ForwardHintSite = CatDir;
				S.FovDeg = 52.f;
				S.TimeOfDayHours = 18.2;
				S.SunElevDeg = 14.0;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 2: Rifle ADS 8-Way Strafe & Recoil (Port Meridian alley)
			{
				FCombatShotSpec S;
				S.FileName = ShotFileName(1);
				S.Label = ShotLabel(1);
				S.Domain = ECombatShotDomain::RifleAdsAlleyStrafeRecoil;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = CatwalkOriginM;
				S.ForwardHintSite = CatDir;
				S.FovDeg = 52.f;
				S.TimeOfDayHours = 17.6;
				S.SunElevDeg = 18.0;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 3: Pistol Ready & Aimed Stance (Mos Karran souk courtyard, bWeaponPistol=true, golden afternoon +16 deg sun)
			{
				FCombatShotSpec S;
				S.FileName = ShotFileName(2);
				S.Label = ShotLabel(2);
				S.Domain = ECombatShotDomain::PistolMosKarranSouk;
				S.PlaceName = TEXT("mos_karran_v2");
				S.ManifestSlug = TEXT("mos_karran_v4");
				S.SiteTitle = TEXT("MOS KARRAN");
				S.PlaceIndex = FSpaceSystem::Kharis;
				S.AnchorSiteM = KharisAnchorM;
				S.ForwardHintSite = KharisAnchorDir;
				S.ElevationAboveGroundCm = 3200.0;
				S.FovDeg = 52.f;
				S.TimeOfDayHours = 15.2;
				S.SunElevDeg = 16.0;
				S.SunAzimuthOffsetDeg = 142.0; // Front-3/4 golden afternoon key lighting shooters & souk facades
				S.MinEVOverride = 10.2f;       // Prevent shadowed desert souk courtyard from crushing below EV10
				OutShots.Add(MoveTemp(S));
			}

			// Shot 4: Two-Handed Cargo Crate Carry (Port Meridian dock, CarryCargoCrateTwoHand)
			{
				FCombatShotSpec S;
				S.FileName = ShotFileName(3);
				S.Label = ShotLabel(3);
				S.Domain = ECombatShotDomain::CrateCarryMeridianDock;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = MeridianPlazaM;
				S.ForwardHintSite = MeridianPlazaDir;
				S.FovDeg = 52.f;
				S.TimeOfDayHours = 14.5;
				S.SunElevDeg = 28.0;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 5: Low Tactical Cover Pop-Up & Side-Lean (1.00-1.08 m counter/barricade)
			{
				FCombatShotSpec S;
				S.FileName = ShotFileName(4);
				S.Label = ShotLabel(4);
				S.Domain = ECombatShotDomain::LowCoverPopUpLean;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = MeridianPlazaM + MeridianPlazaDir * 24.0;
				S.ForwardHintSite = MeridianPlazaDir;
				S.FovDeg = 54.f;
				S.TimeOfDayHours = 15.8;
				S.SunElevDeg = 24.0;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 6: High Tactical Cover Corner Peek (3.30-3.60 m bulkhead on sunlit 64x64 m starport landing pad apron)
			{
				FCombatShotSpec S;
				S.FileName = ShotFileName(5);
				S.Label = ShotLabel(5);
				S.Domain = ECombatShotDomain::HighCoverCornerPeek;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = MeridianPad1M;
				S.ForwardHintSite = MeridianPad1Dir;
				S.FovDeg = 54.f;
				S.TimeOfDayHours = 15.0;
				S.SunElevDeg = 28.0;
				S.SunAzimuthOffsetDeg = 148.0; // Warm golden front-3/4 daylight illuminating armored bulkhead & both corner peekers
				OutShots.Add(MoveTemp(S));
			}

			// Shot 7: Tactical Rifle Reload & Lowered-Gun Movement (Port Meridian unobstructed sunlit starport apron)
			{
				FCombatShotSpec S;
				S.FileName = ShotFileName(6);
				S.Label = ShotLabel(6);
				S.Domain = ECombatShotDomain::RifleReloadAndPatrol;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = MeridianPad1M + MeridianPad1Dir * 6.0;
				S.ForwardHintSite = -MeridianPad1Dir; // Camera looks east across both sunlit operators toward Port Meridian skyline
				S.FovDeg = 48.f;
				S.TimeOfDayHours = 15.0;
				S.SunElevDeg = 28.0;
				S.SunAzimuthOffsetDeg = 148.0; // Unobstructed warm front-3/4 direct sunlight lighting both patrol & reloading guard
				S.bIndoorShot = false;
				S.bRequireStreamedInterior = false;
				OutShots.Add(MoveTemp(S));
			}

			// Shot 8: V7 Ship Armored Bulkhead & Turret Combat (sit_turret_gunner + armored bulkhead firefight)
			{
				SpaceShips::LoadBuilt();
				const FString ShipId = SpaceShips::Has(TEXT("wyvern_v7"))
					? TEXT("wyvern_v7")
					: (SpaceShips::Has(TEXT("halcyon_v7")) ? TEXT("halcyon_v7") : TEXT("wyvern"));
				FCombatShotSpec S;
				S.FileName = ShotFileName(7);
				S.Label = ShotLabel(7);
				S.Domain = ECombatShotDomain::ShipTurretAndBulkheadFight;
				S.ShipClassId = ShipId;
				S.FovDeg = 64.f;
				S.TimeOfDayHours = 13.0;
				S.SunElevDeg = 26.0;
				S.bIndoorShot = true;
				OutShots.Add(MoveTemp(S));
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
				const FString BodyName = Body->GetName();
				if (BodyName.Contains(TEXT("Kharis"), ESearchCase::IgnoreCase))
				{
					GCombatShowcase.KharisPlanet = Body;
				}
				else if (!GCombatShowcase.ArdenPlanet.IsValid())
				{
					GCombatShowcase.ArdenPlanet = Body;
				}
				else if (!GCombatShowcase.KharisPlanet.IsValid())
				{
					GCombatShowcase.KharisPlanet = Body;
				}
			}

			if (Ctx.ActiveShip)
			{
				GCombatShowcase.ActiveShip = Ctx.ActiveShip;
			}
			else if (TActorIterator<ASpaceShip> It(Ctx.World); It)
			{
				GCombatShowcase.ActiveShip = *It;
			}

			if (TActorIterator<ASpaceCharacter> It(Ctx.World); It) { GCombatShowcase.HiddenWalker = *It; }
			if (TActorIterator<ASkyLight> It(Ctx.World); It) { GCombatShowcase.SceneSkyLight = *It; }
			if (TActorIterator<ADirectionalLight> It(Ctx.World); It) { GCombatShowcase.SceneSunLight = *It; }

			if (TActorIterator<ACameraActor> It(Ctx.World); It)
			{
				GCombatShowcase.ShowcaseCamera = *It;
			}
			if (!GCombatShowcase.ShowcaseCamera.IsValid())
			{
				FActorSpawnParameters CamParams;
				CamParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				ACameraActor* SpawnedCam = Ctx.World->SpawnActor<ACameraActor>(FVector::ZeroVector, FRotator::ZeroRotator, CamParams);
				GCombatShowcase.ShowcaseCamera = SpawnedCam;
				GCombatShowcase.bOwnedCamera = (SpawnedCam != nullptr);
			}
		}

		static void SampleCombatPipelineTelemetry()
		{
			const double T0 = FPlatformTime::Seconds();

			if (ASpaceSite* CurSite = GCombatShowcase.ActiveSite.Get())
			{
				const FSpaceSmartObjectRegistry& Reg = CurSite->SmartObjects();
				GCombatShowcase.Telemetry.CoverPropDefinitionsLoaded = FMath::Max(
					GCombatShowcase.Telemetry.CoverPropDefinitionsLoaded,
					Reg.CoverPropDefinitionCount());
				GCombatShowcase.Telemetry.RegisteredCoverSlots = FMath::Max(
					GCombatShowcase.Telemetry.RegisteredCoverSlots,
					Reg.LiveSlotCount());
			}

			GCombatShowcase.Telemetry.StraightenSpineMetaHumanCalls = FMath::Max(
				GCombatShowcase.Telemetry.StraightenSpineMetaHumanCalls,
				USpaceAnimInstance::GetStraightenSpineMetaHumanCallCount());
			GCombatShowcase.Telemetry.SitAstrideSmartObjectCalls = FMath::Max(
				GCombatShowcase.Telemetry.SitAstrideSmartObjectCalls,
				USpaceAnimInstance::GetSitAstrideSmartObjectCallCount());
			GCombatShowcase.Telemetry.MotionMatchSearches = FMath::Max(
				GCombatShowcase.Telemetry.MotionMatchSearches,
				USpaceAnimInstance::GetMotionMatchSearchCallCount());
			GCombatShowcase.Telemetry.MotionMatchHits = FMath::Max(
				GCombatShowcase.Telemetry.MotionMatchHits,
				USpaceAnimInstance::GetMotionMatchHitCallCount());

			const double ElapsedMs = (FPlatformTime::Seconds() - T0) * 1000.0;
			GCombatShowcase.AnimTickAccumMs += ElapsedMs;
			++GCombatShowcase.AnimTickSamples;
		}
	} // anonymous namespace

	void Tick(FContext& Ctx, const float DeltaSeconds)
	{
		if (!Ctx.World || Ctx.bDone)
		{
			return;
		}
		if (GCombatShowcase.LastTickFrame == GFrameCounter)
		{
			return;
		}
		GCombatShowcase.LastTickFrame = GFrameCounter;
		Ctx.Elapsed += DeltaSeconds;

		APlayerController* ActivePC = Ctx.PC ? Ctx.PC : Ctx.World->GetFirstPlayerController();

		if (!GCombatShowcase.bInitialized)
		{
			GCombatShowcase = FCombatShowcaseState();
			GCombatShowcase.bInitialized = true;
			GCombatShowcase.LastTickFrame = GFrameCounter;

			FString ParsedShotDir;
			if (!FParse::Value(FCommandLine::Get(), TEXT("-PlanetShotDir="), ParsedShotDir)
				&& !FParse::Value(FCommandLine::Get(), TEXT("-ShotDir="), ParsedShotDir))
			{
				ParsedShotDir = FPaths::ProjectSavedDir() / TEXT("Screenshots") / TEXT("CombatLive");
			}
			GCombatShowcase.ShotDir = ParsedShotDir;

			DiscoverSceneActors(Ctx);
			USpaceAnimInstance::ResetPipelineTelemetryCounters();

			if (ActivePC && ActivePC->GetHUD())
			{
				ActivePC->GetHUD()->bShowHUD = false;
			}
			if (ASpaceCharacter* WalkerPtr = GCombatShowcase.HiddenWalker.Get())
			{
				WalkerPtr->Script = ASpaceCharacter::FCommands();
				WalkerPtr->SetActorHiddenInGame(true);
			}
			if (ASpaceShip* ShipPtr = GCombatShowcase.ActiveShip.Get())
			{
				ShipPtr->SetActorHiddenInGame(true);
			}

			APlanetActor* ArdenBody = GCombatShowcase.ArdenPlanet.Get();
			APlanetActor* KharisBody = GCombatShowcase.KharisPlanet.IsValid() ? GCombatShowcase.KharisPlanet.Get() : ArdenBody;
			FindFlatPlanetAnchor(
				ArdenBody,
				FVector::ZeroVector,
				FVector::UpVector,
				FVector::ForwardVector,
				GCombatShowcase.ArdenGroundCm,
				GCombatShowcase.ArdenUp,
				GCombatShowcase.ArdenNorth);
			FindFlatPlanetAnchor(
				KharisBody,
				GCombatShowcase.ArdenGroundCm,
				GCombatShowcase.ArdenUp,
				GCombatShowcase.ArdenNorth,
				GCombatShowcase.KharisGroundCm,
				GCombatShowcase.KharisUp,
				GCombatShowcase.KharisNorth);

			BuildShotList(GCombatShowcase.Shots);
			GCombatShowcase.Telemetry.ExpectedShots = ExpectedShotTotal;
			UE_LOG(LogSpaceCombatShowcase, Display,
				TEXT("[combat_live] initialized Phase B VS2 Combat Showcase: %d shots -> %s"),
				GCombatShowcase.Shots.Num(), *GCombatShowcase.ShotDir);
			return;
		}

		if (GCombatShowcase.ShotIdx >= GCombatShowcase.Shots.Num())
		{
			DestroyActiveSite(Ctx);
			RestoreLightingAndExposure(Ctx.World);

			if (GCombatShowcase.bOwnedCamera)
			{
				if (ACameraActor* CamPtr = GCombatShowcase.ShowcaseCamera.Get())
				{
					CamPtr->Destroy();
				}
			}
			if (ActivePC && ActivePC->GetHUD())
			{
				ActivePC->GetHUD()->bShowHUD = true;
			}
			if (ASpaceCharacter* WalkerPtr = GCombatShowcase.HiddenWalker.Get())
			{
				WalkerPtr->SetActorHiddenInGame(false);
			}
			if (ASpaceShip* ShipPtr = GCombatShowcase.ActiveShip.Get())
			{
				ShipPtr->SetActorHiddenInGame(false);
			}

			GCombatShowcase.Telemetry.AnimCpuMs = GCombatShowcase.AnimTickSamples > 0
				? (GCombatShowcase.AnimTickAccumMs / static_cast<double>(GCombatShowcase.AnimTickSamples))
				: 0.0;
			GCombatShowcase.Telemetry.StraightenSpineMetaHumanCalls = FMath::Max(
				GCombatShowcase.Telemetry.StraightenSpineMetaHumanCalls,
				USpaceAnimInstance::GetStraightenSpineMetaHumanCallCount());
			GCombatShowcase.Telemetry.SitAstrideSmartObjectCalls = FMath::Max(
				GCombatShowcase.Telemetry.SitAstrideSmartObjectCalls,
				USpaceAnimInstance::GetSitAstrideSmartObjectCallCount());
			GCombatShowcase.Telemetry.MotionMatchSearches = FMath::Max(
				GCombatShowcase.Telemetry.MotionMatchSearches,
				USpaceAnimInstance::GetMotionMatchSearchCallCount());
			GCombatShowcase.Telemetry.MotionMatchHits = FMath::Max(
				GCombatShowcase.Telemetry.MotionMatchHits,
				USpaceAnimInstance::GetMotionMatchHitCallCount());

			const FString TelemetryJson = BuildTelemetryJson(GCombatShowcase.Telemetry);
			IFileManager::Get().MakeDirectory(*GCombatShowcase.ShotDir, true);
			const FString ShotReportPath = GCombatShowcase.ShotDir / TEXT("combat_live_report.json");
			FFileHelper::SaveStringToFile(TelemetryJson, *ShotReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			const FString GlobalReportDir = FPaths::ProjectSavedDir() / TEXT("Reports");
			IFileManager::Get().MakeDirectory(*GlobalReportDir, true);
			const FString GlobalReportPath = GlobalReportDir / TEXT("combat_live_report.json");
			FFileHelper::SaveStringToFile(TelemetryJson, *GlobalReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			TArray<FString> ValidationErrors;
			const bool bAllOk = ValidateTelemetry(GCombatShowcase.Telemetry, ValidationErrors);
			for (const FString& ErrMsg : ValidationErrors)
			{
				UE_LOG(LogSpaceCombatShowcase, Error, TEXT("[combat_live] telemetry gate FAILED: %s"), *ErrMsg);
			}

			UE_LOG(LogSpaceCombatShowcase, Display,
				TEXT("[combat_live] summary: %d/%d shots | cover_defs=%d | cover_claims=%d | recoil=%d | melee=%d | sit_astride=%d | straighten_spine=%d | mm_searches=%d | mm_hits=%d | double_claims=%d | report=%s (%s)"),
				GCombatShowcase.Telemetry.ShotsCaptured,
				GCombatShowcase.Telemetry.ExpectedShots,
				GCombatShowcase.Telemetry.CoverPropDefinitionsLoaded,
				GCombatShowcase.Telemetry.CoverClaimsVerified,
				GCombatShowcase.Telemetry.RecoilPulsesTriggered,
				GCombatShowcase.Telemetry.MeleeActionsTriggered,
				GCombatShowcase.Telemetry.SitAstrideSmartObjectCalls,
				GCombatShowcase.Telemetry.StraightenSpineMetaHumanCalls,
				GCombatShowcase.Telemetry.MotionMatchSearches,
				GCombatShowcase.Telemetry.MotionMatchHits,
				GCombatShowcase.Telemetry.DoubleClaims,
				*ShotReportPath,
				bAllOk ? TEXT("PASS") : TEXT("FAILED"));

			UE_LOG(LogTemp, Display, TEXT("[combat_live] done"));
			Ctx.Step = GCombatShowcase.ShotIdx;
			Ctx.bDone = true;
			FPlatformMisc::RequestExitWithStatus(true, bAllOk ? 0 : 1);
			return;
		}

		Ctx.Step = GCombatShowcase.ShotIdx;
		FCombatShotSpec& Shot = GCombatShowcase.Shots[GCombatShowcase.ShotIdx];
		const bool bUsesKharis = (Shot.Domain == ECombatShotDomain::PistolMosKarranSouk);
		APlanetActor* ActivePlanet = (bUsesKharis && GCombatShowcase.KharisPlanet.IsValid())
			? GCombatShowcase.KharisPlanet.Get()
			: GCombatShowcase.ArdenPlanet.Get();
		const FVector UseGroundCm = bUsesKharis ? GCombatShowcase.KharisGroundCm : GCombatShowcase.ArdenGroundCm;
		const FVector UseUp = bUsesKharis ? GCombatShowcase.KharisUp : GCombatShowcase.ArdenUp;
		const FVector UseNorth = bUsesKharis ? GCombatShowcase.KharisNorth : GCombatShowcase.ArdenNorth;

		GCombatShowcase.SubClock += DeltaSeconds;

		if (GCombatShowcase.SubPhase == 0)
		{
			CleanupStagedActors();

			FVector EyeCm = UseGroundCm + UseUp * 3000.0;
			FVector TargetCm = EyeCm + UseNorth * 500.0;
			FVector EyeUp = UseUp;

			TArray<AActor*> BaseIgnoreList;
			if (ASpaceCharacter* WalkerPtr = GCombatShowcase.HiddenWalker.Get()) { BaseIgnoreList.Add(WalkerPtr); }
			if (ASpaceShip* ShipPtr = GCombatShowcase.ActiveShip.Get()) { BaseIgnoreList.Add(ShipPtr); }

			if (Shot.Domain == ECombatShotDomain::ShipTurretAndBulkheadFight)
			{
				// Shot 8: V7 Ship Armored Bulkhead & Turret Combat (`sit_turret_gunner` + armored bulkhead boarding firefight)
				DestroyActiveSite(Ctx);
				ASpaceShip* ShipPtr = GCombatShowcase.ActiveShip.Get();
				if (!ShipPtr)
				{
					FActorSpawnParameters ShipParams;
					ShipParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					ShipPtr = Ctx.World->SpawnActor<ASpaceShip>(UseGroundCm + UseUp * 6000.0, FRotator::ZeroRotator, ShipParams);
					GCombatShowcase.ActiveShip = ShipPtr;
				}
				Ctx.ActiveShip = ShipPtr;

				if (ShipPtr)
				{
					ShipPtr->SetActorHiddenInGame(false);
					if (!Shot.ShipClassId.IsEmpty() && SpaceShips::Has(Shot.ShipClassId))
					{
						ShipPtr->SetClass(Shot.ShipClassId);
					}

					const FVector ApronTopCm = UseGroundCm + UseUp * 6000.0;
					ASpaceShip::FPad ApronPad;
					ApronPad.Place = -1;
					ApronPad.Name = TEXT("CombatShowcaseV7Pad");
					ApronPad.CentreCm = ApronTopCm;
					ApronPad.Nose = UseNorth;
					ApronPad.Up = UseUp;
					ApronPad.SizeM = 60.0;
					ApronPad.ClearM = 50.0;
					ShipPtr->AddPad(ApronPad);
					if (ActivePlanet)
					{
						ShipPtr->ParkOnPad(ActivePlanet, ApronPad);
					}
					else
					{
						ShipPtr->SetActorLocationAndRotation(
							ApronTopCm + UseUp * 150.0,
							FRotationMatrix::MakeFromZX(UseUp, UseNorth).Rotator());
					}
					ShipPtr->SnapParts(1.0, 1.0);
					ShipPtr->SetLights(2);

					const FSpaceShipClass& ShipKind = ShipPtr->Class();
					const FVector ShipUp = ShipPtr->GetActorUpVector().GetSafeNormal();
					const FVector ShipFwd = ShipPtr->GetActorForwardVector().GetSafeNormal();
					const FVector ShipRight = ShipPtr->GetActorRightVector().GetSafeNormal();

					// 1) Seated turret gunner at copilot/gunner station (`sit_turret_gunner`, twin-grip IK)
					FVector GunnerFloorM = ShipKind.SeatM + FVector(-1.15, -0.76, 0.0);
					for (const FSpacePostSpec& Post : ShipKind.Posts)
					{
						if (Post.Role.Contains(TEXT("gunner"), ESearchCase::IgnoreCase)
							|| Post.Role.Contains(TEXT("copilot"), ESearchCase::IgnoreCase)
							|| Post.Role.Contains(TEXT("nav"), ESearchCase::IgnoreCase))
						{
							GunnerFloorM = Post.bSeat ? Post.SeatM : Post.AtM;
							break;
						}
					}
					const FVector GunnerFloorCm = ShipPtr->FromShipM(GunnerFloorM + FVector(0.10, 0.0, 0.0));
					FCombatNpcStageSpec TurretGunner;
					TurretGunner.Role = TEXT("pilot");
					TurretGunner.Seed = 8801u;
					TurretGunner.DesiredFloorWorldCm = GunnerFloorCm;
					TurretGunner.FacingWorld = ShipFwd;
					TurretGunner.PlanetUp = ShipUp;
					TurretGunner.Overlay = ESpaceLocomotionOverlay::SeatedPilotPrimary;
					TurretGunner.bInSmartObjectSlot = true;
					TurretGunner.ActiveSlotKind = FName(TEXT("sit_turret_gunner"));
					TurretGunner.ContextualAnimPath = TEXT("/Game/Animation/Contextual/CA_Sit_TurretGunner");
					TurretGunner.bHasSeatHip = true;
					TurretGunner.SeatHipWorldCm = GunnerFloorCm + ShipUp * 54.0;
					TurretGunner.bHasLeftHandIK = true;
					TurretGunner.LeftHandIKWorldCm = GunnerFloorCm + ShipFwd * 36.0 - ShipRight * 22.0 + ShipUp * 86.0;
					TurretGunner.bHasRightHandIK = true;
					TurretGunner.RightHandIKWorldCm = GunnerFloorCm + ShipFwd * 36.0 + ShipRight * 22.0 + ShipUp * 86.0;
					TurretGunner.Mood = ESpaceConversationMood::Angry;
					TurretGunner.LookAtWorldCm = GunnerFloorCm + ShipFwd * 300.0 + ShipUp * 145.0;
					TurretGunner.bHasLookAt = true;
					TurretGunner.bSkipFloorTrace = true;
					SpawnStagedCombatNpc(Ctx.World, TurretGunner, BaseIgnoreList);

					// 2) Armored blast bulkhead boarding firefight right behind the mid-ship corridor bulkhead
					// Placed cleanly on starboard side so defender leans out into open corridor with >= 0.55 m clearance!
					const FName BulkheadProfileTag(TEXT("aw_int_armored_blast_bulkhead_4m"));
					(void)BulkheadProfileTag;
					const FVector BulkheadCenterCm = ShipPtr->FromShipM(FVector(0.95, 0.70, 0.0));
					const FQuat BulkheadQuat = FRotationMatrix::MakeFromZX(ShipUp, ShipRight).ToQuat();
					SpawnStagedStaticProp(
						Ctx.World,
						TEXT("/Game/Art/Modular/MicroKit/SM_mk_ribbed_bulkhead_4m.SM_mk_ribbed_bulkhead_4m"),
						FTransform(BulkheadQuat, BulkheadCenterCm, FVector(0.32, 0.68, 0.62)),
						false,
						TEXT("/Game/Materials/PBR/Instances/MI_PBR_SCInt_WallSlate.MI_PBR_SCInt_WallSlate"),
						TEXT("/Game/Art/Modular/MicroKitVariantsW1/SM_mk_int_bulkhead_frame__military_heavy.SM_mk_int_bulkhead_frame__military_heavy"));

					// Defender braced in High Tactical Cover >= 0.55 m aft of the bulkhead peeking past its port edge
					const FVector DefenderFloorCm = ShipPtr->FromShipM(FVector(1.70, 0.25, 0.0));
					FCombatNpcStageSpec Defender;
					Defender.Role = TEXT("guard");
					Defender.Seed = 8802u;
					Defender.DesiredFloorWorldCm = DefenderFloorCm;
					Defender.FacingWorld = -ShipFwd;
					Defender.PlanetUp = ShipUp;
					Defender.Overlay = ESpaceLocomotionOverlay::CombatCoverHigh;
					Defender.Weapon = EStagedWeaponKind::Rifle;
					Defender.bInSmartObjectSlot = true;
					Defender.ActiveSlotKind = FName(TEXT("combat_cover_high"));
					Defender.CoverNormalWorld = -ShipFwd;
					Defender.CoverPeekWorldCm = DefenderFloorCm - ShipRight * 38.0 - ShipFwd * 18.0 + ShipUp * 146.0;
					Defender.CoverPeekMode = 3; // LeanRight corner peek into open doorway lane
					Defender.AimOffsetYawDeg = -6.0f;
					Defender.AimOffsetPitchDeg = 0.0f;
					Defender.WeaponForegripIKAlpha = 1.0f;
					Defender.RecoilPulseId = 1u;
					Defender.ActiveCombatMontageSlot = FName(TEXT("FullBody.CoverPeek"));
					Defender.Mood = ESpaceConversationMood::Angry;
					Defender.LookAtWorldCm = ShipPtr->FromShipM(FVector(-3.8, 0.0, 1.45));
					Defender.bHasLookAt = true;
					Defender.bSpawnMuzzleFlash = true;
					Defender.bSkipFloorTrace = true;
					SpawnStagedCombatNpc(Ctx.World, Defender, BaseIgnoreList);

					// Boarder advancing down the open cargo bay centerline (>= 0.60 m clear of both side walls!)
					const FVector BoarderFloorCm = ShipPtr->FromShipM(FVector(-2.55, 0.12, 0.0));
					FCombatNpcStageSpec Boarder;
					Boarder.Role = TEXT("officer");
					Boarder.Seed = 8803u;
					Boarder.DesiredFloorWorldCm = BoarderFloorCm;
					Boarder.FacingWorld = ShipFwd;
					Boarder.PlanetUp = ShipUp;
					Boarder.Overlay = ESpaceLocomotionOverlay::ArmedAimRifle;
					Boarder.Weapon = EStagedWeaponKind::Rifle;
					Boarder.AimOffsetYawDeg = 4.0f;
					Boarder.AimOffsetPitchDeg = 2.0f;
					Boarder.WeaponForegripIKAlpha = 1.0f;
					Boarder.RecoilPulseId = 2u;
					Boarder.ActiveCombatMontageSlot = FName(TEXT("UpperBody.AdditiveRecoil"));
					Boarder.Mood = ESpaceConversationMood::Defensive;
					Boarder.LookAtWorldCm = DefenderFloorCm + ShipUp * 142.0;
					Boarder.bHasLookAt = true;
					Boarder.GroundVelLocalCm = FVector2D(115.0, 10.0);
					Boarder.bSkipFloorTrace = true;
					SpawnStagedCombatNpc(Ctx.World, Boarder, BaseIgnoreList);

					EyeCm = ShipPtr->FromShipM(FVector(-4.25, 0.68, 1.66));
					TargetCm = ShipPtr->FromShipM(FVector(1.85, 0.05, 1.24));
					EyeUp = ShipUp;
				}
			}
			else
			{
				if (ASpaceShip* ShipPtr = GCombatShowcase.ActiveShip.Get())
				{
					ShipPtr->SetActorHiddenInGame(true);
				}

				if (GCombatShowcase.ActiveSitePlace != Shot.PlaceName || !GCombatShowcase.ActiveSite.IsValid())
				{
					DestroyActiveSite(Ctx);
					const FVector InitPosCm = UseGroundCm + UseUp * Shot.ElevationAboveGroundCm;
					const FRotator InitRot = FRotationMatrix::MakeFromZX(UseUp, UseNorth).Rotator();
					FActorSpawnParameters SiteParams;
					SiteParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					ASpaceSite* SpawnedSite = Ctx.World->SpawnActor<ASpaceSite>(InitPosCm, InitRot, SiteParams);
					if (!SpawnedSite || !SpawnedSite->Build(Shot.PlaceName, Shot.PlaceIndex, Shot.SiteTitle))
					{
						UE_LOG(LogSpaceCombatShowcase, Error,
							TEXT("[combat_live] failed spawning site '%s' for %s"),
							*Shot.PlaceName, *Shot.FileName);
						if (SpawnedSite)
						{
							SpawnedSite->Destroy();
						}
						++GCombatShowcase.Telemetry.Failures;
						++GCombatShowcase.ShotIdx;
						GCombatShowcase.SubPhase = 0;
						GCombatShowcase.SubClock = 0.0;
						return;
					}
					if (!Shot.ManifestSlug.IsEmpty() && !SpawnedSite->HasCityInteriorManifest())
					{
						SpawnedSite->LoadCityInteriorManifest(Shot.ManifestSlug, true);
					}
					if (SpawnedSite->SmartObjects().CoverPropDefinitionCount() == 0)
					{
						SpawnedSite->SmartObjects().LoadCoverPropsFromFile(
							FSpaceSmartObjectRegistry::ResolveDefaultCoverPropsPath());
					}
					SpawnedSite->Populate(5301u + static_cast<uint32>(GCombatShowcase.ShotIdx), nullptr);
					GCombatShowcase.ActiveSite = SpawnedSite;
					GCombatShowcase.ActiveSitePlace = Shot.PlaceName;
					Ctx.ActiveSite = SpawnedSite;
				}

				ASpaceSite* SitePtr = GCombatShowcase.ActiveSite.Get();
				SitePtr->SetSiteTimeOfDayHours(Shot.TimeOfDayHours);

				FVector FocusSiteM = Shot.AnchorSiteM;
				FResolvedRoomInfo RoomInfo;
				if (Shot.bRequireStreamedInterior)
				{
					if (ResolveCantinaInteriorRoom(SitePtr, Shot, RoomInfo))
					{
						FocusSiteM = RoomInfo.RoomCenterSiteM;
						UE_LOG(LogSpaceCombatShowcase, Display,
							TEXT("[combat_live] %s resolved interior: %s"), *Shot.FileName, *RoomInfo.DebugLabel);
					}
				}

				const FQuat SiteQuat = FRotationMatrix::MakeFromZX(UseUp, UseNorth).ToQuat();
				const bool bElevateSiteAnchor = (!bUsesKharis) || Shot.bIndoorShot;
				if (!bElevateSiteAnchor)
				{
					SitePtr->SetActorLocationAndRotation(UseGroundCm, SiteQuat.Rotator());
				}
				else
				{
					const FVector AnchorWorldCm = UseGroundCm + UseUp * Shot.ElevationAboveGroundCm;
					const FVector LocalAnchorCm = ASpaceSite::SiteLocalCm(Shot.AnchorSiteM, SitePtr->IsModularV2());
					SitePtr->SetActorLocationAndRotation(AnchorWorldCm - SiteQuat.RotateVector(LocalAnchorCm), SiteQuat.Rotator());
				}

				if (bElevateSiteAnchor)
				{
					if (UStaticMesh* CubeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")))
					{
						UMaterialInterface* SkirtMat = ResolveGuaranteedPbrMaterial(
							bUsesKharis
								? TEXT("/Game/Materials/PBR/Instances/MI_PBR_WarmSandstone.MI_PBR_WarmSandstone")
								: TEXT("/Game/Materials/PBR/Instances/MI_PBR_AsphaltPad.MI_PBR_AsphaltPad"));
						FActorSpawnParameters SkirtParams;
						SkirtParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
						const FVector SkirtSiteM(Shot.AnchorSiteM.X, Shot.AnchorSiteM.Y, Shot.AnchorSiteM.Z - 2.8);
						AStaticMeshActor* Skirt = Ctx.World->SpawnActor<AStaticMeshActor>(
							SitePtr->ToWorld(SkirtSiteM), SiteQuat.Rotator(), SkirtParams);
						if (Skirt && Skirt->GetStaticMeshComponent())
						{
							Skirt->SetMobility(EComponentMobility::Movable);
							Skirt->GetStaticMeshComponent()->SetStaticMesh(CubeMesh);
							if (SkirtMat)
							{
								Skirt->GetStaticMeshComponent()->SetMaterial(0, SkirtMat);
							}
							Skirt->SetActorScale3D(FVector(2200.0, 2200.0, 2.0));
							Skirt->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
							Skirt->GetStaticMeshComponent()->SetCastShadow(false);
							GCombatShowcase.GroundSkirt = Skirt;
							BaseIgnoreList.Add(Skirt);
						}
					}
				}

				if (SitePtr->HasCityInteriorManifest())
				{
					SitePtr->ClearStreamedCityInteriors();
					SitePtr->UpdateCityInteriorStreaming(SitePtr->ToWorld(Shot.AnchorSiteM));
				}
				if (RoomInfo.bValid)
				{
					RoomInfo.RefreshWorldBounds(SitePtr);
				}

				EyeUp = SitePtr->GetActorUpVector().GetSafeNormal();
				const FVector SearchOriginCm = SitePtr->ToWorld(FocusSiteM);
				FVector SiteFwdWorld = SitePtr->ToWorldDirection(Shot.ForwardHintSite);
				SiteFwdWorld = (SiteFwdWorld - EyeUp * FVector::DotProduct(SiteFwdWorld, EyeUp)).GetSafeNormal(UE_SMALL_NUMBER, SitePtr->GetActorForwardVector());
				const FVector SiteRightWorld = FVector::CrossProduct(EyeUp, SiteFwdWorld).GetSafeNormal();

				FSpaceSmartObjectRegistry& Registry = SitePtr->SmartObjects();
				if (Registry.CoverPropDefinitionCount() == 0)
				{
					Registry.LoadCoverPropsFromFile(FSpaceSmartObjectRegistry::ResolveDefaultCoverPropsPath());
				}
				const int32 ClaimantA = 95000 + GCombatShowcase.ShotIdx * 10 + 1;
				const int32 ClaimantB = 95000 + GCombatShowcase.ShotIdx * 10 + 2;
				const FName SiteRegKey(*Shot.PlaceName);
				const int32 TempBuildingId = 9960 + GCombatShowcase.ShotIdx;

				FVector HeroFocusCm = SearchOriginCm;
				FVector HeroPreferredViewDir = SiteFwdWorld;
				double IdealCamDistCm = 325.0;
				double CamEyeHeightCm = 148.0;
				double CamTargetHeightCm = 112.0;
				bool bVerifyDualOpLos = false;
				FVector DualOpAChestCm = FVector::ZeroVector;
				FVector DualOpBChestCm = FVector::ZeroVector;
				bool bApronSkyClear = true;
				bool bApronSunClear = true;

				if (Shot.Domain == ECombatShotDomain::RifleLowReadyCatwalk)
				{
					// Shot 1: Rifle Low-Ready Patrol on Port Meridian dusk steel catwalk — sample 7 lateral offsets
					// (-150..+150 cm in 50 cm steps) starting strictly BELOW the 105 cm handrail top bar (DeckNominalZ + 65 cm),
					// picking the LOWEST solid walkable floor grate hit (rejecting hits > 30 cm above min hit)
					// centered >= 60 cm inside BOTH safety handrails!
					struct FCombatCatwalkCand
					{
						FVector SurfacePt = FVector::ZeroVector;
						double LocalZ = 0.0;
						double LatOff = 0.0;
						bool bHasWideDeck = false;
					};

					FCollisionQueryParams CatClearParams(FName(TEXT("CombatCatwalkCenter")), true);
					for (AActor* Ign : BaseIgnoreList) { if (Ign) { CatClearParams.AddIgnoredActor(Ign); } }

					auto MeasureCatwalkLatRailClear = [&](const FVector& SurfPt, double& OutClearRight, double& OutClearLeft) -> double
					{
						OutClearRight = 110.0;
						OutClearLeft = 110.0;
						const double Heights[3] = { 35.0, 75.0, 115.0 };
						for (int32 Hi = 0; Hi < 3; ++Hi)
						{
							const FVector Mid = SurfPt + EyeUp * Heights[Hi];
							FHitResult HitR;
							if (Ctx.World->LineTraceSingleByChannel(HitR, Mid, Mid + SiteRightWorld * 110.0, ECC_Visibility, CatClearParams))
							{
								OutClearRight = FMath::Min(OutClearRight, HitR.bStartPenetrating ? 0.0 : static_cast<double>(HitR.Distance));
							}
							FHitResult HitL;
							if (Ctx.World->LineTraceSingleByChannel(HitL, Mid, Mid - SiteRightWorld * 110.0, ECC_Visibility, CatClearParams))
							{
								OutClearLeft = FMath::Min(OutClearLeft, HitL.bStartPenetrating ? 0.0 : static_cast<double>(HitL.Distance));
							}
						}
						return FMath::Min(OutClearRight, OutClearLeft);
					};

					const double LatCandsCm[] = { -150.0, -100.0, -50.0, 0.0, 50.0, 100.0, 150.0 };
					TArray<FCombatCatwalkCand> DeckCands;
					DeckCands.Reserve(UE_ARRAY_COUNT(LatCandsCm));
					double MinWideZ = 1.0e9;
					double MinAnyZ = 1.0e9;

					const double FwdCandsCm[] = { 0.0, 120.0, -120.0, 240.0, -240.0 };
					for (int32 Fi = 0; Fi < UE_ARRAY_COUNT(FwdCandsCm); ++Fi)
					{
						for (int32 Li = 0; Li < UE_ARRAY_COUNT(LatCandsCm); ++Li)
						{
							const FVector Cand = SearchOriginCm + SiteFwdWorld * FwdCandsCm[Fi] + SiteRightWorld * LatCandsCm[Li];
							FVector Surf = Cand;
							// Trace from DeckNominalZ + 65 cm (strictly below 105 cm handrail bar!) down -120 cm (above street).
							if (!TraceGroundFrom350Cm(Ctx.World, Cand, EyeUp, BaseIgnoreList, Surf, 65.0, 120.0))
							{
								continue;
							}
							const double LocalZ = FVector::DotProduct(Surf - SearchOriginCm, EyeUp);
							if (LocalZ < -95.0 || LocalZ > 65.0)
							{
								continue;
							}
							FVector LeftDeck = Surf;
							FVector RightDeck = Surf;
							FVector FwdDeck = Surf;
							FVector AftDeck = Surf;
							const bool bHasWideDeck =
								TraceGroundFrom350Cm(Ctx.World, Surf + SiteRightWorld * 30.0, EyeUp, BaseIgnoreList, RightDeck, 25.0, 25.0)
								&& TraceGroundFrom350Cm(Ctx.World, Surf - SiteRightWorld * 30.0, EyeUp, BaseIgnoreList, LeftDeck, 25.0, 25.0)
								&& TraceGroundFrom350Cm(Ctx.World, Surf + SiteFwdWorld * 35.0, EyeUp, BaseIgnoreList, FwdDeck, 25.0, 25.0)
								&& TraceGroundFrom350Cm(Ctx.World, Surf - SiteFwdWorld * 35.0, EyeUp, BaseIgnoreList, AftDeck, 25.0, 25.0)
								&& FMath::Abs(FVector::DotProduct(RightDeck - Surf, EyeUp)) < 6.0
								&& FMath::Abs(FVector::DotProduct(LeftDeck - Surf, EyeUp)) < 6.0
								&& FMath::Abs(FVector::DotProduct(FwdDeck - Surf, EyeUp)) < 6.0
								&& FMath::Abs(FVector::DotProduct(AftDeck - Surf, EyeUp)) < 6.0;

							FCombatCatwalkCand Rec;
							Rec.SurfacePt = Surf;
							Rec.LocalZ = LocalZ;
							Rec.LatOff = LatCandsCm[Li];
							Rec.bHasWideDeck = bHasWideDeck;
							DeckCands.Add(Rec);

							MinAnyZ = FMath::Min(MinAnyZ, LocalZ);
							if (bHasWideDeck)
							{
								MinWideZ = FMath::Min(MinWideZ, LocalZ);
							}
						}
					}

					const double RefMinDeckZ = (MinWideZ < 1.0e8) ? MinWideZ : MinAnyZ;
					FVector DeckFloorCm = SearchOriginCm;
					double BestScore = -1.0e9;
					double BestLeadRailCm = 0.0;
					for (const FCombatCatwalkCand& Rec : DeckCands)
					{
						if (Rec.LocalZ > RefMinDeckZ + 30.0)
						{
							continue;
						}
						double ClearR = 110.0;
						double ClearL = 110.0;
						const double MinRail = MeasureCatwalkLatRailClear(Rec.SurfacePt, ClearR, ClearL);
						const double BalancePenalty = FMath::Abs(ClearR - ClearL) * 8.0;
						const double Score = ((Rec.bHasWideDeck && MinRail >= 60.0) ? 20000.0 : (Rec.bHasWideDeck ? 5000.0 : 0.0))
							+ MinRail * 50.0
							- BalancePenalty
							- (Rec.LocalZ - RefMinDeckZ) * 40.0
							- FMath::Abs(Rec.LatOff) * 0.15;
						if (Score > BestScore)
						{
							BestScore = Score;
							DeckFloorCm = Rec.SurfacePt;
							BestLeadRailCm = MinRail;
						}
					}

					// Ground WingPatrol 175 cm aft along the verified catwalk centerline using the same <= +65 cm trace!
					FVector WingFloorCm = DeckFloorCm - SiteFwdWorld * 175.0;
					double BestWingScore = -1.0e9;
					double BestWingRailCm = 0.0;
					const double WingLatOffs[] = { 0.0, 15.0, -15.0, 35.0, -35.0 };
					for (int32 Wi = 0; Wi < UE_ARRAY_COUNT(WingLatOffs); ++Wi)
					{
						const FVector WingProbe = DeckFloorCm - SiteFwdWorld * 175.0 + SiteRightWorld * WingLatOffs[Wi];
						FVector WingSurf = WingProbe;
						if (!TraceGroundFrom350Cm(Ctx.World, WingProbe, EyeUp, BaseIgnoreList, WingSurf, 65.0, 120.0))
						{
							continue;
						}
						const double WingDz = FVector::DotProduct(WingSurf - DeckFloorCm, EyeUp);
						if (WingDz < -35.0 || WingDz > 30.0)
						{
							continue;
						}
						double ClearR = 110.0;
						double ClearL = 110.0;
						const double MinRail = MeasureCatwalkLatRailClear(WingSurf, ClearR, ClearL);
						const double WingScore = (MinRail >= 60.0 ? 10000.0 : 0.0)
							+ MinRail * 45.0
							- FMath::Abs(ClearR - ClearL) * 6.0
							- FMath::Abs(WingDz) * 20.0;
						if (WingScore > BestWingScore)
						{
							BestWingScore = WingScore;
							WingFloorCm = WingSurf;
							BestWingRailCm = MinRail;
						}
					}

					UE_LOG(LogSpaceCombatShowcase, Display,
						TEXT("[combat_live] Shot 1 catwalk deck: cands=%d min_z=%.1fcm lead_dz=%.1fcm lead_rail=%.1fcm wing_rail=%.1fcm"),
						DeckCands.Num(),
						(RefMinDeckZ < 1.0e8) ? RefMinDeckZ : 0.0,
						FVector::DotProduct(DeckFloorCm - SearchOriginCm, EyeUp),
						BestLeadRailCm,
						BestWingRailCm);

					FCombatNpcStageSpec LeadPatrol;
					LeadPatrol.Role = TEXT("guard");
					LeadPatrol.Seed = 8101u;
					LeadPatrol.DesiredFloorWorldCm = DeckFloorCm;
					LeadPatrol.FacingWorld = SiteFwdWorld;
					LeadPatrol.PlanetUp = EyeUp;
					LeadPatrol.Overlay = ESpaceLocomotionOverlay::ArmedPatrolRifleLow;
					LeadPatrol.Weapon = EStagedWeaponKind::Rifle;
					LeadPatrol.WeaponForegripIKAlpha = 0.95f;
					LeadPatrol.AimOffsetYawDeg = 8.0f;
					LeadPatrol.AimOffsetPitchDeg = -6.0f;
					LeadPatrol.Mood = ESpaceConversationMood::Neutral;
					LeadPatrol.LookAtWorldCm = DeckFloorCm + SiteFwdWorld * 380.0 + EyeUp * 150.0;
					LeadPatrol.bHasLookAt = true;
					LeadPatrol.GroundVelLocalCm = FVector2D(145.0, 0.0);
					LeadPatrol.bSkipFloorTrace = true; // Floor grate already verified strictly below 105 cm handrail bar!
					SpawnStagedCombatNpc(Ctx.World, LeadPatrol, BaseIgnoreList);

					FCombatNpcStageSpec WingPatrol = LeadPatrol;
					WingPatrol.Role = TEXT("officer");
					WingPatrol.Seed = 8102u;
					WingPatrol.DesiredFloorWorldCm = WingFloorCm;
					WingPatrol.GroundVelLocalCm = FVector2D(140.0, 0.0);
					WingPatrol.bSkipFloorTrace = true; // Floor grate already verified strictly below 105 cm handrail bar!
					SpawnStagedCombatNpc(Ctx.World, WingPatrol, BaseIgnoreList);

					HeroFocusCm = DeckFloorCm;
					HeroPreferredViewDir = (SiteFwdWorld * 0.82 + SiteRightWorld * 0.57).GetSafeNormal();
					IdealCamDistCm = 310.0;
					CamEyeHeightCm = 144.0;
				}
				else if (Shot.Domain == ECombatShotDomain::RifleAdsAlleyStrafeRecoil)
				{
					// Shot 2: Rifle ADS 8-Way Strafe & Recoil in Port Meridian alley
					FVector AlleyFloorCm = SearchOriginCm;
					TraceGroundFrom350Cm(Ctx.World, SearchOriginCm, EyeUp, BaseIgnoreList, AlleyFloorCm);

					FCombatNpcStageSpec ShooterA;
					ShooterA.Role = TEXT("guard");
					ShooterA.Seed = 8201u;
					ShooterA.DesiredFloorWorldCm = AlleyFloorCm;
					ShooterA.FacingWorld = SiteFwdWorld;
					ShooterA.PlanetUp = EyeUp;
					ShooterA.Overlay = ESpaceLocomotionOverlay::ArmedAimRifle;
					ShooterA.Weapon = EStagedWeaponKind::Rifle;
					ShooterA.AimOffsetYawDeg = 14.0f;
					ShooterA.AimOffsetPitchDeg = 4.0f;
					ShooterA.WeaponForegripIKAlpha = 1.0f;
					ShooterA.RecoilPulseId = 1u;
					ShooterA.ActiveCombatMontageSlot = FName(TEXT("UpperBody.AdditiveRecoil"));
					ShooterA.Mood = ESpaceConversationMood::Angry;
					ShooterA.LookAtWorldCm = AlleyFloorCm + SiteFwdWorld * 520.0 + EyeUp * 152.0;
					ShooterA.bHasLookAt = true;
					ShooterA.GroundVelLocalCm = FVector2D(72.0, 96.0); // 8-way diagonal strafe <= 125 cm/s
					ShooterA.bSpawnMuzzleFlash = true;
					SpawnStagedCombatNpc(Ctx.World, ShooterA, BaseIgnoreList);

					FCombatNpcStageSpec ShooterB;
					ShooterB.Role = TEXT("officer");
					ShooterB.Seed = 8202u;
					ShooterB.DesiredFloorWorldCm = AlleyFloorCm - SiteFwdWorld * 145.0 - SiteRightWorld * 115.0;
					ShooterB.FacingWorld = (SiteFwdWorld * 0.94 + SiteRightWorld * 0.34).GetSafeNormal();
					ShooterB.PlanetUp = EyeUp;
					ShooterB.Overlay = ESpaceLocomotionOverlay::ArmedAimRifle;
					ShooterB.Weapon = EStagedWeaponKind::Rifle;
					ShooterB.AimOffsetYawDeg = -10.0f;
					ShooterB.AimOffsetPitchDeg = 2.0f;
					ShooterB.WeaponForegripIKAlpha = 1.0f;
					ShooterB.Mood = ESpaceConversationMood::Defensive;
					ShooterB.LookAtWorldCm = AlleyFloorCm + SiteFwdWorld * 520.0 + EyeUp * 150.0;
					ShooterB.bHasLookAt = true;
					ShooterB.GroundVelLocalCm = FVector2D(105.0, -45.0);
					SpawnStagedCombatNpc(Ctx.World, ShooterB, BaseIgnoreList);

					HeroFocusCm = AlleyFloorCm;
					HeroPreferredViewDir = (SiteFwdWorld * 0.72 + SiteRightWorld * 0.69).GetSafeNormal();
					IdealCamDistCm = 265.0;
					CamEyeHeightCm = 148.0;
					CamTargetHeightCm = 128.0;
				}
				else if (Shot.Domain == ECombatShotDomain::PistolMosKarranSouk)
				{
					// Shot 3: Pistol Ready & Aimed Stance in Mos Karran souk courtyard (bWeaponPistol=true)
					FVector SoukFloorCm = SearchOriginCm;
					TraceGroundFrom350Cm(Ctx.World, SearchOriginCm, EyeUp, BaseIgnoreList, SoukFloorCm);

					const FVector AimPosCm = SoukFloorCm - SiteRightWorld * 75.0;
					const FVector ReadyPosCm = SoukFloorCm + SiteRightWorld * 95.0 - SiteFwdWorld * 65.0;

					FCombatNpcStageSpec PistolAds;
					PistolAds.Role = TEXT("trader");
					PistolAds.Seed = 8301u;
					PistolAds.DesiredFloorWorldCm = AimPosCm;
					PistolAds.FacingWorld = SiteFwdWorld;
					PistolAds.PlanetUp = EyeUp;
					PistolAds.Overlay = ESpaceLocomotionOverlay::ArmedAimRifle;
					PistolAds.Weapon = EStagedWeaponKind::Pistol;
					PistolAds.AimOffsetYawDeg = 6.0f;
					PistolAds.AimOffsetPitchDeg = 2.0f;
					PistolAds.WeaponForegripIKAlpha = 0.95f; // Two-hand Weaver support grip
					PistolAds.RecoilPulseId = 1u;
					PistolAds.ActiveCombatMontageSlot = FName(TEXT("UpperBody.AdditiveRecoil"));
					PistolAds.Mood = ESpaceConversationMood::Angry;
					PistolAds.LookAtWorldCm = AimPosCm + SiteFwdWorld * 450.0 + EyeUp * 152.0;
					PistolAds.bHasLookAt = true;
					PistolAds.GroundVelLocalCm = FVector2D(90.0, 50.0);
					SpawnStagedCombatNpc(Ctx.World, PistolAds, BaseIgnoreList);

					FCombatNpcStageSpec PistolPatrol;
					PistolPatrol.Role = TEXT("colonist");
					PistolPatrol.Seed = 8302u;
					PistolPatrol.DesiredFloorWorldCm = ReadyPosCm;
					PistolPatrol.FacingWorld = (SiteFwdWorld * 0.88 - SiteRightWorld * 0.47).GetSafeNormal();
					PistolPatrol.PlanetUp = EyeUp;
					PistolPatrol.Overlay = ESpaceLocomotionOverlay::ArmedPatrolRifleLow;
					PistolPatrol.Weapon = EStagedWeaponKind::Pistol;
					PistolPatrol.WeaponForegripIKAlpha = 0.0f; // Single-hand low-ready at patrol
					PistolPatrol.Mood = ESpaceConversationMood::Defensive;
					PistolPatrol.LookAtWorldCm = AimPosCm + SiteFwdWorld * 380.0 + EyeUp * 150.0;
					PistolPatrol.bHasLookAt = true;
					PistolPatrol.GroundVelLocalCm = FVector2D(135.0, 0.0);
					SpawnStagedCombatNpc(Ctx.World, PistolPatrol, BaseIgnoreList);

					HeroFocusCm = 0.5 * (AimPosCm + ReadyPosCm);
					HeroPreferredViewDir = (SiteFwdWorld * 0.78 + SiteRightWorld * 0.62).GetSafeNormal();
					IdealCamDistCm = 305.0;

					// Golden afternoon desert bounce fill so two-hand Weaver pistol stance & Mos Karran souk pop cleanly!
					SpawnFillPointLight(
						Ctx.World,
						HeroFocusCm + HeroPreferredViewDir * 210.0 + EyeUp * 215.0,
						FLinearColor(1.0f, 0.86f, 0.66f),
						85000.f,
						1400.f);
				}
				else if (Shot.Domain == ECombatShotDomain::CrateCarryMeridianDock)
				{
					// Shot 4: Two-Handed Cargo Crate Carry on Port Meridian dock (CarryCargoCrateTwoHand)
					FVector DockFloorCm = SearchOriginCm;
					TraceGroundFrom350Cm(Ctx.World, SearchOriginCm, EyeUp, BaseIgnoreList, DockFloorCm);
					const FVector CrateCenterCm = DockFloorCm + SiteFwdWorld * 40.0 + EyeUp * 102.0;
					const FVector LeftHandleCm = CrateCenterCm - SiteRightWorld * 26.0 + EyeUp * 6.0;
					const FVector RightHandleCm = CrateCenterCm + SiteRightWorld * 26.0 + EyeUp * 6.0;

					FCombatNpcStageSpec Carrier;
					Carrier.Role = TEXT("dock_master");
					Carrier.Seed = 8401u;
					Carrier.DesiredFloorWorldCm = DockFloorCm;
					Carrier.FacingWorld = SiteFwdWorld;
					Carrier.PlanetUp = EyeUp;
					Carrier.Overlay = ESpaceLocomotionOverlay::CarryCargoCrateTwoHand;
					Carrier.bHasLeftHandIK = true;
					Carrier.LeftHandIKWorldCm = LeftHandleCm;
					Carrier.bHasRightHandIK = true;
					Carrier.RightHandIKWorldCm = RightHandleCm;
					Carrier.HeldPropId = FName(TEXT("prop_cargo_crate_small"));
					Carrier.Mood = ESpaceConversationMood::Neutral;
					Carrier.LookAtWorldCm = DockFloorCm + SiteFwdWorld * 280.0 + EyeUp * 152.0;
					Carrier.bHasLookAt = true;
					Carrier.GroundVelLocalCm = FVector2D(110.0, 0.0);
					ASpaceNpc* CarrierNpc = SpawnStagedCombatNpc(Ctx.World, Carrier, BaseIgnoreList);

					// Only spawn a static fallback crate if SyncHeldPropVisual did not attach a calibrated crate mesh!
					if (!CarrierNpc || !CarrierNpc->GetHeldPropMeshComponent())
					{
						const FQuat CrateQuat = FRotationMatrix::MakeFromZX(EyeUp, SiteFwdWorld).ToQuat();
						SpawnStagedStaticProp(
							Ctx.World,
							TEXT("/Game/Art/Modular/MicroKitUnderworldGrunge/SM_mku_metal_milk_crate_stack_1m.SM_mku_metal_milk_crate_stack_1m"),
							FTransform(CrateQuat, CrateCenterCm - EyeUp * 18.0, FVector(0.46, 0.46, 0.38)),
							false,
							TEXT("/Game/Materials/PBR/Instances/MI_PBR_PaintedSteel.MI_PBR_PaintedSteel"),
							TEXT("/Game/Art/Modular/FrontierShanty/SM_fs_crate_cluster_a.SM_fs_crate_cluster_a"));
					}

					// Armed dock guard escorting the crate carrier in rifle low-ready
					FCombatNpcStageSpec Escort;
					Escort.Role = TEXT("guard");
					Escort.Seed = 8402u;
					Escort.DesiredFloorWorldCm = DockFloorCm - SiteFwdWorld * 110.0 + SiteRightWorld * 135.0;
					Escort.FacingWorld = SiteFwdWorld;
					Escort.PlanetUp = EyeUp;
					Escort.Overlay = ESpaceLocomotionOverlay::ArmedPatrolRifleLow;
					Escort.Weapon = EStagedWeaponKind::Rifle;
					Escort.WeaponForegripIKAlpha = 0.95f;
					Escort.Mood = ESpaceConversationMood::Neutral;
					Escort.LookAtWorldCm = DockFloorCm + SiteFwdWorld * 340.0 + EyeUp * 150.0;
					Escort.bHasLookAt = true;
					Escort.GroundVelLocalCm = FVector2D(115.0, 0.0);
					SpawnStagedCombatNpc(Ctx.World, Escort, BaseIgnoreList);

					HeroFocusCm = DockFloorCm;
					HeroPreferredViewDir = (SiteFwdWorld * 0.76 + SiteRightWorld * 0.65).GetSafeNormal();
					IdealCamDistCm = 320.0;
				}
				else if (Shot.Domain == ECombatShotDomain::LowCoverPopUpLean)
				{
					// Shot 5: Low Tactical Cover Pop-Up & Side-Lean on an unobstructed open plaza floor patch!
					// Uses Tier 2 calibrated SM_mkh_deployable_cover_barricade (~1.12 m solid armor cover)
					// + calibrated flanking crate cluster, with BOTH combatants >= 0.56 m clear behind cover!
					const FVector CoverFloorCm = FindClearOpenPlazaFloorCm(
						Ctx.World, SearchOriginCm, SiteFwdWorld, SiteRightWorld, EyeUp, BaseIgnoreList, 250.0);
					const FQuat PropQuat = FRotationMatrix::MakeFromZX(EyeUp, -SiteRightWorld).ToQuat();
					const FVector BarricadeCalScale = ASpaceSite::ComputeCalibratedPropScale(
						TEXT("mkh_deployable_cover_barricade"), 1.0);
					const FTransform CoverPropXf(PropQuat, CoverFloorCm, BarricadeCalScale);

					SpawnStagedStaticProp(
						Ctx.World,
						TEXT("/Game/Art/Modular/MicroKitHangarArmory/SM_mkh_deployable_cover_barricade.SM_mkh_deployable_cover_barricade"),
						CoverPropXf,
						false,
						TEXT("/Game/Materials/PBR/Instances/MI_PBR_PaintedSteel.MI_PBR_PaintedSteel"),
						TEXT("/Game/Art/Modular/MicroKitUnderworldGrunge/SM_mku_battered_concrete_bollard_row_4m.SM_mku_battered_concrete_bollard_row_4m"));

					// Secondary flanking tactical crate cluster (calibrated human scale, clear of both combatants)
					FVector FlankFloorCm = CoverFloorCm + SiteRightWorld * 245.0;
					TraceGroundFrom350Cm(Ctx.World, FlankFloorCm, EyeUp, BaseIgnoreList, FlankFloorCm);
					const FVector CrateCalScale = ASpaceSite::ComputeCalibratedPropScale(TEXT("fs_crate_cluster_a"), 1.0);
					SpawnStagedStaticProp(
						Ctx.World,
						TEXT("/Game/Art/Modular/FrontierShanty/SM_fs_crate_cluster_a.SM_fs_crate_cluster_a"),
						FTransform(PropQuat, FlankFloorCm, CrateCalScale),
						false,
						TEXT("/Game/Materials/PBR/Instances/MI_PBR_PaintedSteel.MI_PBR_PaintedSteel"),
						TEXT("/Game/Art/Modular/MicroKitUnderworldGrunge/SM_mku_metal_milk_crate_stack_1m.SM_mku_metal_milk_crate_stack_1m"));

					// Register low-cover slots at the barricade origin to verify live claim & double-claim rejection telemetry.
					const int32 AddedCoverSlots = Registry.RegisterSitePropInstance(
						SiteRegKey, TempBuildingId, TEXT("mku_battered_concrete_bollard_row_4m"),
						FTransform(PropQuat, CoverFloorCm, ASpaceSite::ComputeCalibratedPropScale(TEXT("mku_battered_concrete_bollard_row_4m"), 1.0)),
						false);
					if (AddedCoverSlots > 0)
					{
						GCombatShowcase.StagedPropSiteKey = SiteRegKey;
						GCombatShowcase.StagedPropBuildingId = TempBuildingId;
					}

					const FVector VirtualThreatCm = CoverFloorCm + SiteFwdWorld * 1400.0;
					FSpaceSmartObjectClaim ClaimA;
					FVector PeekWorldA = FVector::ZeroVector;
					uint8 PeekModeA = 1;
					const bool bGotA = Registry.ClaimBestTacticalCover(
						CoverFloorCm - SiteFwdWorld * 92.0 - SiteRightWorld * 62.0,
						VirtualThreatCm,
						6.0f,
						ClaimantA,
						ClaimA,
						PeekWorldA,
						PeekModeA,
						false,
						ESpaceSmartSlotKind::CombatCoverLow);
					if (bGotA && ClaimA.IsValid())
					{
						GCombatShowcase.ActiveClaims.Add({ClaimA.ClaimHandle, ClaimantA});
						++GCombatShowcase.Telemetry.CoverClaimsVerified;
						FSpaceSmartObjectClaim DupTest;
						if (Registry.ClaimSlotById(ClaimA.SlotId, ClaimantB + 9, DupTest, false))
						{
							++GCombatShowcase.Telemetry.DoubleClaims;
							Registry.ReleaseClaim(DupTest.ClaimHandle, ClaimantB + 9);
						}
					}

					FSpaceSmartObjectClaim ClaimB;
					FVector PeekWorldB = FVector::ZeroVector;
					uint8 PeekModeB = 3;
					const bool bGotB = Registry.ClaimBestTacticalCover(
						CoverFloorCm - SiteFwdWorld * 92.0 + SiteRightWorld * 62.0,
						VirtualThreatCm,
						6.0f,
						ClaimantB,
						ClaimB,
						PeekWorldB,
						PeekModeB,
						false,
						ESpaceSmartSlotKind::CombatCoverLow);
					if (bGotB && ClaimB.IsValid())
					{
						GCombatShowcase.ActiveClaims.Add({ClaimB.ClaimHandle, ClaimantB});
						++GCombatShowcase.Telemetry.CoverClaimsVerified;
					}

					// Place both combatants strictly >= 0.56 m behind the barricade rear face (-SiteFwdWorld * 96 cm from center)
					// with 1.24 m lateral spacing so zero knees/elbows/rifles clip through the cover barricade!
					const FVector AnchorACm = CoverFloorCm - SiteFwdWorld * 96.0 - SiteRightWorld * 58.0;
					const FVector FaceA = SiteFwdWorld;

					FCombatNpcStageSpec LowCoverPop;
					LowCoverPop.Role = TEXT("guard");
					LowCoverPop.Seed = 8501u;
					LowCoverPop.DesiredFloorWorldCm = AnchorACm;
					LowCoverPop.FacingWorld = FaceA;
					LowCoverPop.PlanetUp = EyeUp;
					LowCoverPop.Overlay = ESpaceLocomotionOverlay::CombatCoverLow;
					LowCoverPop.Weapon = EStagedWeaponKind::Rifle;
					LowCoverPop.bInSmartObjectSlot = true;
					LowCoverPop.ActiveSlotKind = FName(TEXT("combat_cover_low"));
					LowCoverPop.CoverNormalWorld = FaceA;
					LowCoverPop.CoverPeekWorldCm = AnchorACm + EyeUp * 136.0;
					LowCoverPop.CoverPeekMode = 1; // PopUp over-top fire
					LowCoverPop.AimOffsetYawDeg = 4.0f;
					LowCoverPop.AimOffsetPitchDeg = 2.0f;
					LowCoverPop.WeaponForegripIKAlpha = 1.0f;
					LowCoverPop.RecoilPulseId = 1u;
					LowCoverPop.ActiveCombatMontageSlot = FName(TEXT("FullBody.CoverPeek"));
					LowCoverPop.Mood = ESpaceConversationMood::Angry;
					LowCoverPop.LookAtWorldCm = VirtualThreatCm + EyeUp * 140.0;
					LowCoverPop.bHasLookAt = true;
					LowCoverPop.bSpawnMuzzleFlash = true;
					SpawnStagedCombatNpc(Ctx.World, LowCoverPop, BaseIgnoreList);

					const FVector AnchorBCm = CoverFloorCm - SiteFwdWorld * 96.0 + SiteRightWorld * 66.0;
					const FVector FaceB = SiteFwdWorld;

					FCombatNpcStageSpec LowCoverLean;
					LowCoverLean.Role = TEXT("officer");
					LowCoverLean.Seed = 8502u;
					LowCoverLean.DesiredFloorWorldCm = AnchorBCm;
					LowCoverLean.FacingWorld = FaceB;
					LowCoverLean.PlanetUp = EyeUp;
					LowCoverLean.Overlay = ESpaceLocomotionOverlay::CombatCoverLow;
					LowCoverLean.Weapon = EStagedWeaponKind::Rifle;
					LowCoverLean.bInSmartObjectSlot = true;
					LowCoverLean.ActiveSlotKind = FName(TEXT("combat_cover_low"));
					LowCoverLean.CoverNormalWorld = FaceB;
					LowCoverLean.CoverPeekWorldCm = AnchorBCm + SiteRightWorld * 42.0 + EyeUp * 96.0;
					LowCoverLean.CoverPeekMode = 3; // LeanRight side-lean fire
					LowCoverLean.AimOffsetYawDeg = -10.0f;
					LowCoverLean.AimOffsetPitchDeg = 0.0f;
					LowCoverLean.WeaponForegripIKAlpha = 0.95f;
					LowCoverLean.ActiveCombatMontageSlot = FName(TEXT("FullBody.CoverPeek"));
					LowCoverLean.Mood = ESpaceConversationMood::Defensive;
					LowCoverLean.LookAtWorldCm = VirtualThreatCm + EyeUp * 140.0;
					LowCoverLean.bHasLookAt = true;
					SpawnStagedCombatNpc(Ctx.World, LowCoverLean, BaseIgnoreList);

					HeroFocusCm = CoverFloorCm - FaceA * 48.0;
					HeroPreferredViewDir = (-FaceA * 0.52 + SiteRightWorld * 0.85).GetSafeNormal();
					IdealCamDistCm = 355.0;
					CamEyeHeightCm = 145.0;
					CamTargetHeightCm = 96.0;
				}
				else if (Shot.Domain == ECombatShotDomain::HighCoverCornerPeek)
				{
					// Shot 6: High Tactical Cover Corner Peek on Port Meridian's real sunlit 64x64 m landing pad apron!
					// Uses live site-space SearchOriginCm (anchored directly on pad_1_diplomatic_flagship, NEVER stale
					// pre-relocation SitePtr->Pads()[0].CentreCm) + clear sky/sun overhead traces across BOTH operators.
					const FVector EstViewDir = (-SiteFwdWorld * 0.96 + SiteRightWorld * 0.28).GetSafeNormal();
					const FVector EstToSunDir = ComputeToSunDirection(
						EyeUp, -EstViewDir, Shot.SunElevDeg, Shot.SunAzimuthOffsetDeg);
					const FVector BulkFloorCm = FindSunlitOpenApronFloorCm(
						Ctx.World,
						SearchOriginCm,
						SiteFwdWorld,
						SiteRightWorld,
						EyeUp,
						EstToSunDir,
						BaseIgnoreList,
						380.0,
						155.0,
						bApronSkyClear,
						bApronSunClear);
					const FQuat BulkQuat = FRotationMatrix::MakeFromZX(EyeUp, -SiteRightWorld).ToQuat();
					const FTransform BulkXf(BulkQuat, BulkFloorCm, FVector(0.65, 1.0, 0.80));

					SpawnStagedStaticProp(
						Ctx.World,
						TEXT("/Game/Art/Modular/MicroKit/SM_mk_ribbed_bulkhead_4m.SM_mk_ribbed_bulkhead_4m"),
						BulkXf,
						false,
						TEXT("/Game/Materials/PBR/Instances/MI_PBR_SCInt_WallSlate.MI_PBR_SCInt_WallSlate"),
						TEXT("/Game/Art/Modular/MicroKitVariantsW1/SM_mk_int_bulkhead_frame__military_heavy.SM_mk_int_bulkhead_frame__military_heavy"));
					const int32 AddedHighSlots = Registry.RegisterSitePropInstance(
						SiteRegKey, TempBuildingId, TEXT("mk_int_bulkhead_frame"), BulkXf, false);
					if (AddedHighSlots > 0)
					{
						GCombatShowcase.StagedPropSiteKey = SiteRegKey;
						GCombatShowcase.StagedPropBuildingId = TempBuildingId;
					}

					const FVector VirtualThreatCm = BulkFloorCm + SiteFwdWorld * 1400.0;
					FSpaceSmartObjectClaim HighClaimA;
					FVector HighPeekA = FVector::ZeroVector;
					uint8 HighModeA = 3;
					const bool bGotHighA = Registry.ClaimBestTacticalCover(
						BulkFloorCm - SiteFwdWorld * 85.0 + SiteRightWorld * 120.0,
						VirtualThreatCm,
						6.0f,
						ClaimantA,
						HighClaimA,
						HighPeekA,
						HighModeA,
						false,
						ESpaceSmartSlotKind::CombatCoverHigh);
					if (bGotHighA && HighClaimA.IsValid())
					{
						GCombatShowcase.ActiveClaims.Add({HighClaimA.ClaimHandle, ClaimantA});
						++GCombatShowcase.Telemetry.CoverClaimsVerified;
					}

					FSpaceSmartObjectClaim HighClaimB;
					FVector HighPeekB = FVector::ZeroVector;
					uint8 HighModeB = 2;
					const bool bGotHighB = Registry.ClaimBestTacticalCover(
						BulkFloorCm - SiteFwdWorld * 85.0 - SiteRightWorld * 120.0,
						VirtualThreatCm,
						6.0f,
						ClaimantB,
						HighClaimB,
						HighPeekB,
						HighModeB,
						false,
						ESpaceSmartSlotKind::CombatCoverHigh);
					if (bGotHighB && HighClaimB.IsValid())
					{
						GCombatShowcase.ActiveClaims.Add({HighClaimB.ClaimHandle, ClaimantB});
						++GCombatShowcase.Telemetry.CoverClaimsVerified;
					}

					// Place corner peekers strictly behind the rear face (-82 cm from center = ~60 cm from rear wall face)
					// aligned at the right (+142 cm) and left (-142 cm) corners so barrels fire strictly into open air!
					const FVector HighPosACm = BulkFloorCm - SiteFwdWorld * 82.0 + SiteRightWorld * 142.0;
					const FVector HighFaceA = SiteFwdWorld;

					FCombatNpcStageSpec HighCornerR;
					HighCornerR.Role = TEXT("officer");
					HighCornerR.Seed = 8601u;
					HighCornerR.DesiredFloorWorldCm = HighPosACm;
					HighCornerR.FacingWorld = HighFaceA;
					HighCornerR.PlanetUp = EyeUp;
					HighCornerR.Overlay = ESpaceLocomotionOverlay::CombatCoverHigh;
					HighCornerR.Weapon = EStagedWeaponKind::Rifle;
					HighCornerR.bInSmartObjectSlot = true;
					HighCornerR.ActiveSlotKind = FName(TEXT("combat_cover_high"));
					HighCornerR.CoverNormalWorld = HighFaceA;
					HighCornerR.CoverPeekWorldCm = HighPosACm + SiteRightWorld * 38.0 + HighFaceA * 18.0 + EyeUp * 148.0;
					HighCornerR.CoverPeekMode = 3; // LeanRight corner peek past right edge
					HighCornerR.AimOffsetYawDeg = -8.0f;
					HighCornerR.AimOffsetPitchDeg = 2.0f;
					HighCornerR.WeaponForegripIKAlpha = 1.0f;
					HighCornerR.ActiveCombatMontageSlot = FName(TEXT("FullBody.CoverPeek"));
					HighCornerR.Mood = ESpaceConversationMood::Angry;
					HighCornerR.LookAtWorldCm = VirtualThreatCm + EyeUp * 150.0;
					HighCornerR.bHasLookAt = true;
					SpawnStagedCombatNpc(Ctx.World, HighCornerR, BaseIgnoreList);

					const FVector HighPosBCm = BulkFloorCm - SiteFwdWorld * 82.0 - SiteRightWorld * 142.0;
					const FVector HighFaceB = SiteFwdWorld;

					FCombatNpcStageSpec HighCornerL;
					HighCornerL.Role = TEXT("guard");
					HighCornerL.Seed = 8602u;
					HighCornerL.DesiredFloorWorldCm = HighPosBCm;
					HighCornerL.FacingWorld = HighFaceB;
					HighCornerL.PlanetUp = EyeUp;
					HighCornerL.Overlay = ESpaceLocomotionOverlay::CombatCoverHigh;
					HighCornerL.Weapon = EStagedWeaponKind::Rifle;
					HighCornerL.bInSmartObjectSlot = true;
					HighCornerL.ActiveSlotKind = FName(TEXT("combat_cover_high"));
					HighCornerL.CoverNormalWorld = HighFaceB;
					HighCornerL.CoverPeekWorldCm = HighPosBCm - SiteRightWorld * 38.0 + HighFaceB * 18.0 + EyeUp * 148.0;
					HighCornerL.CoverPeekMode = 2; // LeanLeft corner peek past left edge
					HighCornerL.AimOffsetYawDeg = 8.0f;
					HighCornerL.AimOffsetPitchDeg = 0.0f;
					HighCornerL.WeaponForegripIKAlpha = 0.95f;
					HighCornerL.ActiveCombatMontageSlot = FName(TEXT("FullBody.CoverPeek"));
					HighCornerL.Mood = ESpaceConversationMood::Defensive;
					HighCornerL.LookAtWorldCm = VirtualThreatCm + EyeUp * 150.0;
					HighCornerL.bHasLookAt = true;
					SpawnStagedCombatNpc(Ctx.World, HighCornerL, BaseIgnoreList);

					// Frame armored bulkhead & both corner peekers cleanly in warm sunlit daylight with skyline behind!
					HeroFocusCm = BulkFloorCm - SiteFwdWorld * 45.0;
					HeroPreferredViewDir = EstViewDir;
					IdealCamDistCm = 440.0;
					CamEyeHeightCm = 154.0;
					CamTargetHeightCm = 122.0;

					bVerifyDualOpLos = true;
					DualOpAChestCm = HighPosACm + EyeUp * 135.0;
					DualOpBChestCm = HighPosBCm + EyeUp * 135.0;

					// Warm daylight bounce fill on the camera side so bulkhead ribs & tactical armor never crush dark.
					SpawnFillPointLight(
						Ctx.World,
						HeroFocusCm + HeroPreferredViewDir * 240.0 + EyeUp * 220.0,
						FLinearColor(1.0f, 0.92f, 0.80f),
						58000.f,
						1400.f);
				}
				else if (Shot.Domain == ECombatShotDomain::RifleReloadAndPatrol)
				{
					// Shot 7: Tactical Rifle Reload & Lowered-Gun Movement on Port Meridian's unobstructed sunlit apron!
					// Anchored directly on pad_1_diplomatic_flagship with clear sky & SunElevDeg=28 direct sunlight
					// traces across BOTH operators so zero overhead gantries or planters shadow either combatant.
					const FVector EstViewDir = (SiteFwdWorld * 0.80 + SiteRightWorld * 0.60).GetSafeNormal();
					const FVector EstToSunDir = ComputeToSunDirection(
						EyeUp, -EstViewDir, Shot.SunElevDeg, Shot.SunAzimuthOffsetDeg);
					const FVector ApronFloorCm = FindSunlitOpenApronFloorCm(
						Ctx.World,
						SearchOriginCm,
						SiteFwdWorld,
						SiteRightWorld,
						EyeUp,
						EstToSunDir,
						BaseIgnoreList,
						320.0,
						95.0,
						bApronSkyClear,
						bApronSunClear);

					const FVector ReloaderPosCm = ApronFloorCm - SiteRightWorld * 68.0;
					const FVector ReloaderFace = (SiteFwdWorld * 0.96 + SiteRightWorld * 0.28).GetSafeNormal();
					const FVector PatrolPosCm = ApronFloorCm + SiteRightWorld * 80.0 - SiteFwdWorld * 25.0;
					const FVector PatrolFace = (SiteFwdWorld * 0.94 - SiteRightWorld * 0.34).GetSafeNormal();

					// Right-side operator (`guard`): armed with SM_rifle, mid-reload playing retargeted Lyra MH_MM_Rifle_Reload
					// (left hand cleanly on magwell changing magazine, right hand on pistol grip, eyes on rifle!).
					FCombatNpcStageSpec Reloader;
					Reloader.Role = TEXT("guard");
					Reloader.Seed = 8701u;
					Reloader.DesiredFloorWorldCm = ReloaderPosCm;
					Reloader.FacingWorld = ReloaderFace;
					Reloader.PlanetUp = EyeUp;
					Reloader.Overlay = ESpaceLocomotionOverlay::ArmedPatrolRifleLow;
					Reloader.Weapon = EStagedWeaponKind::Rifle;
					Reloader.WeaponForegripIKAlpha = 0.0f; // Yield left-hand foregrip IK cleanly to MH_MM_Rifle_Reload
					Reloader.bPlayingReload = true;
					Reloader.ReloadNormalizedTime = 0.44f; // Mid-reload magwell swap (FadeIn=1.0, FadeOut=1.0)
					Reloader.ActiveCombatMontageSlot = FName(TEXT("UpperBody.WeaponReload"));
					Reloader.Mood = ESpaceConversationMood::Neutral;
					Reloader.LookAtWorldCm = ReloaderPosCm + ReloaderFace * 44.0 + EyeUp * 114.0;
					Reloader.bHasLookAt = true;
					Reloader.GroundVelLocalCm = FVector2D(45.0, 0.0);
					SpawnStagedCombatNpc(Ctx.World, Reloader, BaseIgnoreList);

					// Left-side operator (`officer`): armed with SM_pistol in lowered-gun tactical patrol walk (135 cm/s)
					// covering his reloading partner using retargeted Lyra gun-movement locomotion.
					FCombatNpcStageSpec SidearmPatrol;
					SidearmPatrol.Role = TEXT("officer");
					SidearmPatrol.Seed = 8702u;
					SidearmPatrol.DesiredFloorWorldCm = PatrolPosCm;
					SidearmPatrol.FacingWorld = PatrolFace;
					SidearmPatrol.PlanetUp = EyeUp;
					SidearmPatrol.Overlay = ESpaceLocomotionOverlay::ArmedPatrolRifleLow;
					SidearmPatrol.Weapon = EStagedWeaponKind::Pistol;
					SidearmPatrol.WeaponForegripIKAlpha = 0.0f; // Single-hand lowered sidearm patrol
					SidearmPatrol.Mood = ESpaceConversationMood::Defensive;
					SidearmPatrol.LookAtWorldCm = PatrolPosCm + SiteFwdWorld * 420.0 + EyeUp * 150.0;
					SidearmPatrol.bHasLookAt = true;
					SidearmPatrol.GroundVelLocalCm = FVector2D(135.0, 0.0);
					SpawnStagedCombatNpc(Ctx.World, SidearmPatrol, BaseIgnoreList);

					UE_LOG(LogSpaceCombatShowcase, Display,
						TEXT("[combat_live] Shot 7 rifle reload & sidearm patrol staged on Port Meridian sunlit apron (reload_t=%.2f, patrol_vel=%.0fcm/s, sky_clear=%d, sun_clear=%d)"),
						Reloader.ReloadNormalizedTime,
						SidearmPatrol.GroundVelLocalCm.Size(),
						bApronSkyClear ? 1 : 0,
						bApronSunClear ? 1 : 0);

					HeroFocusCm = 0.5 * (ReloaderPosCm + PatrolPosCm);
					HeroPreferredViewDir = EstViewDir;
					IdealCamDistCm = 275.0;
					CamEyeHeightCm = 144.0;
					CamTargetHeightCm = 118.0;

					bVerifyDualOpLos = true;
					DualOpAChestCm = ReloaderPosCm + EyeUp * 135.0;
					DualOpBChestCm = PatrolPosCm + EyeUp * 135.0;

					// Crisp warm front-3/4 key fill so rifle magwell, reloading hands & lowered sidearm read cleanly.
					SpawnFillPointLight(
						Ctx.World,
						HeroFocusCm + HeroPreferredViewDir * 210.0 + EyeUp * 215.0,
						FLinearColor(1.0f, 0.90f, 0.76f),
						72000.f,
						1300.f);
				}

				TArray<AActor*> CamIgnoreList = BaseIgnoreList;
				for (const TWeakObjectPtr<ASpaceNpc>& StagedWeak : GCombatShowcase.StagedNpcs)
				{
					if (ASpaceNpc* StagedPtr = StagedWeak.Get())
					{
						CamIgnoreList.Add(StagedPtr);
					}
				}
				for (const TWeakObjectPtr<AStaticMeshActor>& PropWeak : GCombatShowcase.StagedProps)
				{
					if (AStaticMeshActor* PropPtr = PropWeak.Get())
					{
						CamIgnoreList.Add(PropPtr);
					}
				}

				ResolveSafeFocusCamera(
					Ctx.World,
					HeroFocusCm,
					HeroPreferredViewDir,
					EyeUp,
					IdealCamDistCm,
					CamEyeHeightCm,
					CamTargetHeightCm,
					CamIgnoreList,
					EyeCm,
					TargetCm);

				if (bVerifyDualOpLos && Ctx.World)
				{
					bool bLosA = true;
					bool bLosB = true;
					if (!VerifyDualOperatorLineOfSight(Ctx.World, EyeCm, DualOpAChestCm, DualOpBChestCm, CamIgnoreList, bLosA, bLosB))
					{
						FCollisionQueryParams SweepConeParams(FName(TEXT("CombatDualLosSweep")), true);
						for (AActor* Ign : CamIgnoreList)
						{
							if (Ign)
							{
								SweepConeParams.AddIgnoredActor(Ign);
							}
						}
						FVector FlatView = HeroPreferredViewDir - EyeUp * FVector::DotProduct(HeroPreferredViewDir, EyeUp);
						FlatView = FlatView.IsNearlyZero() ? FVector::ForwardVector : FlatView.GetSafeNormal();
						const FVector ViewRight = FVector::CrossProduct(EyeUp, FlatView).GetSafeNormal();
						const double SweepAnglesDeg[] = { 0.0, -16.0, 16.0, -32.0, 32.0, -48.0, 48.0 };
						const double DistScales[] = { 1.0, 0.84 };
						bool bFoundClearDual = false;
						for (int32 Di = 0; Di < UE_ARRAY_COUNT(DistScales) && !bFoundClearDual; ++Di)
						{
							for (int32 Ai = 0; Ai < UE_ARRAY_COUNT(SweepAnglesDeg) && !bFoundClearDual; ++Ai)
							{
								const double Rad = FMath::DegreesToRadians(SweepAnglesDeg[Ai]);
								const FVector CandDir = (FlatView * FMath::Cos(Rad) + ViewRight * FMath::Sin(Rad)).GetSafeNormal();
								const FVector CandEye = HeroFocusCm + CandDir * (IdealCamDistCm * DistScales[Di]) + EyeUp * CamEyeHeightCm;
								const FFiveRayConeResult CandCone = EvaluateFiveRayCone(Ctx.World, CandEye, TargetCm, EyeUp, SweepConeParams);
								bool bCandA = false;
								bool bCandB = false;
								if (CandCone.bLensWallsClear
									&& VerifyDualOperatorLineOfSight(Ctx.World, CandEye, DualOpAChestCm, DualOpBChestCm, CamIgnoreList, bCandA, bCandB))
								{
									EyeCm = CandEye;
									bLosA = bCandA;
									bLosB = bCandB;
									bFoundClearDual = true;
								}
							}
						}
					}
					UE_LOG(LogSpaceCombatShowcase, Display,
						TEXT("[combat_live] %s dual-operator LOS & sunlit sky check: los_a=%d los_b=%d sky_clear=%d sun_clear=%d"),
						*Shot.FileName,
						bLosA ? 1 : 0,
						bLosB ? 1 : 0,
						bApronSkyClear ? 1 : 0,
						bApronSunClear ? 1 : 0);
				}
			}

			const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
			if (ACameraActor* CamPtr = GCombatShowcase.ShowcaseCamera.Get())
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

			ApplyCombatLightingAndExposure(
				Ctx.World, EyeUp, LookDir, Shot.SunElevDeg, Shot.SunAzimuthOffsetDeg, Shot.bIndoorShot, Shot.MinEVOverride);

			GCombatShowcase.SubPhase = 1;
			GCombatShowcase.SubClock = 0.0;
			GCombatShowcase.QuietClock = 0.0;
			GCombatShowcase.bRecapturedSky = false;
			GCombatShowcase.bLoggedTimeout = false;
		}
		else if (GCombatShowcase.SubPhase == 1)
		{
			RefreshAllCombatStagedLeftHandIK();
			if (ACameraActor* CamPtr = GCombatShowcase.ShowcaseCamera.Get())
			{
				ApplyCombatLightingAndExposure(
					Ctx.World,
					CamPtr->GetActorUpVector(),
					CamPtr->GetActorForwardVector(),
					Shot.SunElevDeg,
					Shot.SunAzimuthOffsetDeg,
					Shot.bIndoorShot,
					Shot.MinEVOverride);
				SampleCombatPipelineTelemetry();
			}

			if (!GCombatShowcase.bRecapturedSky && GCombatShowcase.SubClock >= 0.6)
			{
				if (ASkyLight* SkyPtr = GCombatShowcase.SceneSkyLight.Get())
				{
					if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
					{
						SkyComp->RecaptureSky();
					}
				}
				GCombatShowcase.bRecapturedSky = true;
			}

			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GCombatShowcase.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bPlanetReady = !ActivePlanet || (ActivePlanet->IsSettled() && ActivePlanet->NumChunks() > 20);
			const bool bReady = (GCombatShowcase.SubClock >= 1.8) && !bCompiling && bPlanetReady;
			if (bReady)
			{
				GCombatShowcase.QuietClock += DeltaSeconds;
			}
			else
			{
				GCombatShowcase.QuietClock = 0.0;
			}

			const bool bTimedOut = (GCombatShowcase.SubClock > 120.0);
			if (bTimedOut && !GCombatShowcase.bLoggedTimeout)
			{
				GCombatShowcase.bLoggedTimeout = true;
				UE_LOG(LogSpaceCombatShowcase, Warning,
					TEXT("[combat_live] %s settle cap reached after %.0fs"), *Shot.FileName, GCombatShowcase.SubClock);
			}

			if (GCombatShowcase.QuietClock >= 2.2 || bTimedOut)
			{
				GCombatShowcase.PendingPath = GCombatShowcase.ShotDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*GCombatShowcase.ShotDir, true);
				IFileManager::Get().Delete(*GCombatShowcase.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GCombatShowcase.PendingPath, false, false);
				GCombatShowcase.SubPhase = 2;
				GCombatShowcase.SubClock = 0.0;
			}
		}
		else if (GCombatShowcase.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GCombatShowcase.PendingPath) > 0;
			if (!bWritten && GCombatShowcase.SubClock < 20.0)
			{
				return;
			}

			if (bWritten)
			{
				++GCombatShowcase.Telemetry.ShotsCaptured;
			}
			else
			{
				++GCombatShowcase.Telemetry.Failures;
			}
			GCombatShowcase.Telemetry.ShotFiles.Add(Shot.FileName);
			GCombatShowcase.Telemetry.ShotLabels.Add(Shot.Label);

			UE_LOG(LogSpaceCombatShowcase, Display,
				TEXT("[combat_live] shot_i=%d file=%s status=%s | %s"),
				GCombatShowcase.ShotIdx + 1,
				*Shot.FileName,
				bWritten ? TEXT("ok") : TEXT("FAILED"),
				*Shot.Label);

			++GCombatShowcase.ShotIdx;
			GCombatShowcase.SubPhase = 0;
			GCombatShowcase.SubClock = 0.0;
		}
	}
} // namespace SpaceCombatShowcaseDetail
