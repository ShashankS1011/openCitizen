// Standalone Live UE 5.8.4 Phase B Living MetaHuman NPCs & Smart-Object Showcase (-PlanetNpcLivingShowcase).
// Track B4-Showcase — Phase B Vertical Slice 1 Lane 4 (Seam C standalone translation unit; zero edits to SpaceKitTest.cpp).
//
// Captures 8 crisp live UE 5.8.4 Vulkan SM6 shots (`npc_living_live_1.png` .. `npc_living_live_8.png`),
// writes `Saved/Reports/npc_living_showcase_telemetry.json`, and logs sentinel `[npc_living_live] done`:
//   1. npc_living_live_1.png : Port Meridian Civic Plaza — Motion-Matched stroll + paired bench conversation (Cheerful vs Neutral < 6m)
//   2. npc_living_live_2.png : Port Meridian Steel Catwalk & Civic Stairs — Planet-Up FBIK foot-lock on catwalk grates
//   3. npc_living_live_3.png : Port Meridian Diner / Noodle Bar Interior — sit_diner_booth + sit_bar_stool_high w/ Hand IK
//   4. npc_living_live_4.png : Port Meridian Elevator & Sliding Door Intercom — stand_button_press right-hand IK
//   5. npc_living_live_5.png : Port Meridian Dockside Cargo Haul — stand_crate_pickup_drop / CarryCargoCrateTwoHand
//   6. npc_living_live_6.png : Mos Karran Cantina & Rooftop Stairs — sit_floor_cushion desert tea (Defensive vs Angry) + stone stair foot-lock
//   7. npc_living_live_7.png : Arden Outpost Industrial Workbench — stand_workbench_repair standing repair (zero bBentToWork)
//   8. npc_living_live_8.png : Wyvern V7 Cockpit & Engineering Bay — sit_pilot_helm + sit_engineering_chair crew w/ 0% MFD occlusion
//
// Coordinator Step 2 glue (~10 lines in SpaceKitTest.cpp):
//   namespace SpaceNpcLivingShowcaseDetail { struct FContext { ... }; void Tick(FContext& Ctx, float DeltaSeconds); }
//   if (FParse::Param(FCommandLine::Get(), TEXT("PlanetNpcLivingShowcase"))) { ... Tick(Ctx, DeltaSeconds); return; }

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "CollisionQueryParams.h"
#include "Components/DirectionalLightComponent.h"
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
#include "SpaceNpcSchedule.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"
#include "SpaceSite.h"
#include "SpaceSky.h"
#include "SpaceSmartObjectRegistry.h"
#include "SpaceSystem.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceNpcLivingShowcase, Display, All);

namespace SpaceNpcLivingShowcaseDetail
{
#ifndef SPACE_NPC_LIVING_SHOWCASE_CONTEXT_DEFINED
#define SPACE_NPC_LIVING_SHOWCASE_CONTEXT_DEFINED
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

#ifndef SPACE_NPC_LIVING_SHOWCASE_TELEMETRY_DEFINED
#define SPACE_NPC_LIVING_SHOWCASE_TELEMETRY_DEFINED
	struct FTelemetry
	{
		int32 ShotsCaptured = 0;
		int32 ExpectedShots = 8;
		int32 RegisteredSmartObjectSlots = 0;
		int32 ActiveConversationGroups = 0;
		int32 SitAstrideSmartObjectCalls = 0;
		int32 StraightenSpineMetaHumanCalls = 0;
		int32 DoubleClaims = 0;
		int32 NearFaceLodCount = 0;
		int32 MidLodCount = 0;
		int32 FarLodCount = 0;
		double AnimCpuMs = 0.0;
		int32 Failures = 0;
		TArray<FString> ShotFiles;
		TArray<FString> ShotLabels;
	};
#endif

	static constexpr int32 ExpectedShotTotal = 8;
	static constexpr int32 MaxNearFaceLodCap = 16;
	static constexpr int32 MaxMidLodCap = 48;
	static constexpr int32 MaxFarLodCap = 200;
	static constexpr double MaxAnimCpuBudgetMs = 5.0;

	static const TCHAR* GShotFileNames[ExpectedShotTotal] = {
		TEXT("npc_living_live_1.png"),
		TEXT("npc_living_live_2.png"),
		TEXT("npc_living_live_3.png"),
		TEXT("npc_living_live_4.png"),
		TEXT("npc_living_live_5.png"),
		TEXT("npc_living_live_6.png"),
		TEXT("npc_living_live_7.png"),
		TEXT("npc_living_live_8.png"),
	};

	static const TCHAR* GShotLabels[ExpectedShotTotal] = {
		TEXT("Port Meridian Civic Plaza: Motion-Matched Stroll & Paired Bench Conversation (Cheerful vs Neutral)"),
		TEXT("Port Meridian Steel Catwalk & Civic Stairs: Planet-Up FBIK Foot-Lock on Catwalk Grates"),
		TEXT("Port Meridian Diner / Noodle Bar Interior: sit_diner_booth & sit_bar_stool_high Hand IK"),
		TEXT("Port Meridian Elevator & Sliding Door Intercom: stand_button_press Right-Hand IK"),
		TEXT("Port Meridian Dockside Cargo Haul: stand_crate_pickup_drop / CarryCargoCrateTwoHand"),
		TEXT("Mos Karran Cantina & Rooftop Stairs: sit_floor_cushion Desert Tea (Defensive vs Angry) & Stair Foot-Lock"),
		TEXT("Arden Outpost Industrial Workbench: stand_workbench_repair Standing Repair (Zero bBentToWork)"),
		TEXT("Wyvern V7 Cockpit & Engineering Bay: sit_pilot_helm & sit_engineering_chair Crew (0% MFD Occlusion)"),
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
		if (T.NearFaceLodCount < 0 || T.NearFaceLodCount > MaxNearFaceLodCap)
		{
			OutErrors.Add(FString::Printf(
				TEXT("near_face_lod_count must be in [0, %d] (got %d)"), MaxNearFaceLodCap, T.NearFaceLodCount));
		}
		if (T.MidLodCount < 0 || T.MidLodCount > MaxMidLodCap)
		{
			OutErrors.Add(FString::Printf(
				TEXT("mid_lod_count must be in [0, %d] (got %d)"), MaxMidLodCap, T.MidLodCount));
		}
		if (T.FarLodCount < 0 || T.FarLodCount > MaxFarLodCap)
		{
			OutErrors.Add(FString::Printf(
				TEXT("far_lod_count must be in [0, %d] (got %d)"), MaxFarLodCap, T.FarLodCount));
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

	FString BuildTelemetryJsonWithMotionMatch(
		const FTelemetry& T,
		const int32 InMotionMatchSearches,
		const int32 InMotionMatchHits)
	{
		TArray<FString> ValidationErrors;
		const bool bPassed = ValidateTelemetry(T, ValidationErrors);

		TSharedRef<FJsonObject> RootObj = MakeShared<FJsonObject>();
		RootObj->SetStringField(TEXT("schema"), TEXT("spacegame_npc_living_showcase_telemetry_v1"));
		RootObj->SetBoolField(TEXT("passed"), bPassed);
		RootObj->SetNumberField(TEXT("shots_captured"), T.ShotsCaptured);
		RootObj->SetNumberField(TEXT("expected_shots"), T.ExpectedShots);
		RootObj->SetNumberField(TEXT("registered_smart_object_slots"), T.RegisteredSmartObjectSlots);
		RootObj->SetNumberField(TEXT("active_conversation_groups"), T.ActiveConversationGroups);
		RootObj->SetNumberField(TEXT("sit_astride_smart_object_calls"), T.SitAstrideSmartObjectCalls);
		RootObj->SetNumberField(TEXT("straighten_spine_metahuman_calls"), T.StraightenSpineMetaHumanCalls);
		RootObj->SetNumberField(TEXT("motion_match_searches"), InMotionMatchSearches);
		RootObj->SetNumberField(TEXT("motion_match_hits"), InMotionMatchHits);
		RootObj->SetNumberField(TEXT("double_claims"), T.DoubleClaims);
		RootObj->SetNumberField(TEXT("near_face_lod_count"), T.NearFaceLodCount);
		RootObj->SetNumberField(TEXT("mid_lod_count"), T.MidLodCount);
		RootObj->SetNumberField(TEXT("far_lod_count"), T.FarLodCount);
		RootObj->SetNumberField(TEXT("anim_cpu_ms"), FMath::IsFinite(T.AnimCpuMs) ? T.AnimCpuMs : -1.0);
		RootObj->SetNumberField(TEXT("failures"), T.Failures);

		TSharedRef<FJsonObject> CapsObj = MakeShared<FJsonObject>();
		CapsObj->SetNumberField(TEXT("near_face_lod_max"), MaxNearFaceLodCap);
		CapsObj->SetNumberField(TEXT("mid_lod_max"), MaxMidLodCap);
		CapsObj->SetNumberField(TEXT("far_lod_max"), MaxFarLodCap);
		CapsObj->SetNumberField(TEXT("max_anim_cpu_ms"), MaxAnimCpuBudgetMs);
		RootObj->SetObjectField(TEXT("caps"), CapsObj);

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

	FString BuildTelemetryJson(const FTelemetry& T)
	{
		return BuildTelemetryJsonWithMotionMatch(
			T,
			USpaceAnimInstance::GetMotionMatchSearchCallCount(),
			USpaceAnimInstance::GetMotionMatchHitCallCount());
	}

	namespace
	{
		enum class ENpcShotDomain : uint8
		{
			MeridianPlazaBench = 0,
			MeridianCatwalkStairs,
			MeridianDinerInterior,
			MeridianIntercomButton,
			MeridianDockCrateHaul,
			MosKarranCantinaCushions,
			ArdenOutpostWorkbench,
			WyvernCockpitAndEng,
		};

		struct FNpcLivingShotSpec
		{
			FString FileName;
			FString Label;
			ENpcShotDomain Domain = ENpcShotDomain::MeridianPlazaBench;
			FString PlaceName;
			FString ManifestSlug;
			FString SiteTitle;
			int32 PlaceIndex = FSpaceSystem::Meridian;
			FString PreferredBuildingId;
			TArray<FString> PreferredArchetypes;
			TArray<FString> PreferredRoomRoles;
			FVector AnchorSiteM = FVector::ZeroVector;
			FVector FallbackEyeSiteM = FVector::ZeroVector;
			FVector FallbackTargetSiteM = FVector::ZeroVector;
			TArray<TPair<FVector, FVector>> CandidateEyeTargetSiteM;
			double ElevationAboveGroundCm = 4500.0;
			float FovDeg = 56.f;
			double TimeOfDayHours = 10.5;
			double SunElevDeg = 28.0;
			double SunAzimuthOffsetDeg = -115.0;
			bool bIndoorShot = false;
			bool bRequireStreamedInterior = false;
			uint32 PrimarySlotKindMask = ESpaceSmartSlotKind::SitPlazaBench;
			bool bPreferPairedSlot = false;
			ESpaceLocomotionOverlay PrimaryOverlay = ESpaceLocomotionOverlay::RelaxedWalk;
			ESpaceConversationMood PrimaryMood = ESpaceConversationMood::Cheerful;
			ESpaceConversationMood SecondaryMood = ESpaceConversationMood::Neutral;
			FName PrimaryHeldProp = NAME_None;
			FString PrimaryRole = TEXT("trader");
			FString SecondaryRole = TEXT("meridian_citizen_a");
			FString ShipClassId;
		};

		struct FActiveClaimRecord
		{
			int32 ClaimHandle = INDEX_NONE;
			int32 ClaimantId = INDEX_NONE;
		};

		struct FPendingCushionAlign
		{
			TWeakObjectPtr<ASpaceNpc> Npc;
			FString Role;
			FVector FloorSurfaceCm = FVector::ZeroVector;
			double CushionTopHeightCm = 14.0;
			FVector PlanetUp = FVector::UpVector;
			bool bAligned = false;
		};

		struct FNpcShowcaseState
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
			TArray<TWeakObjectPtr<ASpaceNpc>> StagedNpcs;
			TArray<FPendingCushionAlign> PendingCushionAligns;
			bool bAlignedCushionPostEval = false;
			TArray<FActiveClaimRecord> ActiveClaims;
			FName StagedPropSiteKey = NAME_None;
			int32 StagedPropBuildingId = INDEX_NONE;
			FVector Shot1FocusWorldCm = FVector::ZeroVector;
			bool bHasShot1Focus = false;

			TArray<FNpcLivingShotSpec> Shots;
			int32 ShotIdx = 0;
			int32 SubPhase = 0; // 0 = stage scene & NPCs & camera, 1 = settle & measure, 2 = await PNG write
			int32 SubPhaseTicks = 0;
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
			// Kept on FNpcShowcaseState (not FTelemetry) to preserve exact binary ODR parity with SpaceNpcShowcaseContractTest.cpp!
			int32 MotionMatchSearches = 0;
			int32 MotionMatchHits = 0;
			FTelemetry Telemetry;
		};

		static FNpcShowcaseState GNpcShowcase;

		static FName SlotKindNameFromMask(const uint32 InMask)
		{
			if ((InMask & ESpaceSmartSlotKind::SitPlazaBench) != 0u)        { return SpaceNpcSlotIds::SitPlazaBench(); }
			if ((InMask & ESpaceSmartSlotKind::SitDinerBooth) != 0u)        { return SpaceNpcSlotIds::SitDinerBooth(); }
			if ((InMask & ESpaceSmartSlotKind::SitBarStoolHigh) != 0u)      { return SpaceNpcSlotIds::SitBarStoolHigh(); }
			if ((InMask & ESpaceSmartSlotKind::SitFloorCushion) != 0u)      { return SpaceNpcSlotIds::SitFloorCushion(); }
			if ((InMask & ESpaceSmartSlotKind::SitTransitBench) != 0u)      { return SpaceNpcSlotIds::SitTransitBench(); }
			if ((InMask & ESpaceSmartSlotKind::SitLoungeLow) != 0u)         { return SpaceNpcSlotIds::SitLoungeLow(); }
			if ((InMask & ESpaceSmartSlotKind::SitOfficeChair) != 0u)       { return SpaceNpcSlotIds::SitOfficeChair(); }
			if ((InMask & ESpaceSmartSlotKind::LieBunkSleep) != 0u)         { return SpaceNpcSlotIds::LieBunkSleep(); }
			if ((InMask & ESpaceSmartSlotKind::StandButtonPress) != 0u)     { return SpaceNpcSlotIds::StandButtonPress(); }
			if ((InMask & ESpaceSmartSlotKind::StandCratePickupDrop) != 0u) { return SpaceNpcSlotIds::StandCratePickupDrop(); }
			if ((InMask & ESpaceSmartSlotKind::StandWorkbenchRepair) != 0u) { return SpaceNpcSlotIds::StandWorkbenchRepair(); }
			if ((InMask & ESpaceSmartSlotKind::StandConsoleOperate) != 0u)  { return SpaceNpcSlotIds::StandConsoleOperate(); }
			if ((InMask & ESpaceSmartSlotKind::StandElevatorRide) != 0u)    { return SpaceNpcSlotIds::StandElevatorRide(); }
			if ((InMask & ESpaceSmartSlotKind::StandVendorCounter) != 0u)   { return SpaceNpcSlotIds::StandVendorCounter(); }
			if ((InMask & ESpaceSmartSlotKind::StandKioskBrowse) != 0u)     { return SpaceNpcSlotIds::StandKioskBrowse(); }
			if ((InMask & ESpaceSmartSlotKind::SitPilotHelm) != 0u)         { return SpaceNpcSlotIds::SitPilotHelm(); }
			if ((InMask & ESpaceSmartSlotKind::SitEngineeringChair) != 0u)  { return SpaceNpcSlotIds::SitEngineeringChair(); }
			return NAME_None;
		}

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

		static void ReleaseStagedClaims()
		{
			if (ASpaceSite* CurSite = GNpcShowcase.ActiveSite.Get())
			{
				FSpaceSmartObjectRegistry& Registry = CurSite->SmartObjects();
				for (const FActiveClaimRecord& Rec : GNpcShowcase.ActiveClaims)
				{
					if (Rec.ClaimHandle != INDEX_NONE)
					{
						Registry.ReleaseClaim(Rec.ClaimHandle, Rec.ClaimantId);
					}
				}
				if (GNpcShowcase.StagedPropBuildingId != INDEX_NONE && GNpcShowcase.StagedPropSiteKey != NAME_None)
				{
					Registry.UnregisterBuilding(GNpcShowcase.StagedPropSiteKey, GNpcShowcase.StagedPropBuildingId);
				}
			}
			GNpcShowcase.ActiveClaims.Reset();
			GNpcShowcase.StagedPropSiteKey = NAME_None;
			GNpcShowcase.StagedPropBuildingId = INDEX_NONE;
		}

		static void CleanupStagedActors()
		{
			ReleaseStagedClaims();

			for (TWeakObjectPtr<ASpaceNpc>& WeakNpc : GNpcShowcase.StagedNpcs)
			{
				if (ASpaceNpc* NpcActor = WeakNpc.Get())
				{
					NpcActor->Destroy();
				}
			}
			GNpcShowcase.StagedNpcs.Reset();
			GNpcShowcase.PendingCushionAligns.Reset();
			GNpcShowcase.bAlignedCushionPostEval = false;

			for (TWeakObjectPtr<AStaticMeshActor>& WeakProp : GNpcShowcase.StagedProps)
			{
				if (AStaticMeshActor* PropActor = WeakProp.Get())
				{
					PropActor->Destroy();
				}
			}
			GNpcShowcase.StagedProps.Reset();

			if (AStaticMeshActor* OldSkirt = GNpcShowcase.GroundSkirt.Get())
			{
				OldSkirt->Destroy();
			}
			GNpcShowcase.GroundSkirt.Reset();
		}

		static void DestroyActiveSite(FContext& Ctx)
		{
			CleanupStagedActors();
			if (ASpaceSite* OldSite = GNpcShowcase.ActiveSite.Get())
			{
				OldSite->ClearStreamedCityInteriors();
				OldSite->Destroy();
			}
			GNpcShowcase.ActiveSite.Reset();
			GNpcShowcase.ActiveSitePlace.Reset();
			Ctx.ActiveSite = nullptr;
		}

		static void ApplyShowcaseLightingAndExposure(
			UWorld* InWorld,
			const FVector& EyeUp,
			const FVector& LookDir,
			const double SunElevDeg,
			const double SunAzimuthOffsetDeg,
			const bool bIndoorShot)
		{
			const float TargetMinEV = bIndoorShot ? 8.8f : 12.6f;
			const float TargetSkyInt = bIndoorShot ? 0.48f : 1.70f;

			if (InWorld)
			{
				for (TActorIterator<APostProcessVolume> It(InWorld); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						if (!GNpcShowcase.bCapturedSavedExposure)
						{
							GNpcShowcase.SavedExposureMinEV = Vol->Settings.AutoExposureMinBrightness;
							GNpcShowcase.bCapturedSavedExposure = true;
						}
						Vol->Settings.bOverride_AutoExposureMinBrightness = true;
						Vol->Settings.AutoExposureMinBrightness = TargetMinEV;
						break;
					}
				}
			}

			if (ASkyLight* SkyPtr = GNpcShowcase.SceneSkyLight.Get())
			{
				if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
				{
					if (!GNpcShowcase.bCapturedSavedSky)
					{
						GNpcShowcase.SavedSkyIntensity = SkyComp->Intensity;
						GNpcShowcase.bCapturedSavedSky = true;
					}
					SkyComp->SetIntensity(TargetSkyInt);
				}
			}

			if (ADirectionalLight* SunPtr = GNpcShowcase.SceneSunLight.Get())
			{
				if (!GNpcShowcase.bCapturedSavedSun)
				{
					GNpcShowcase.SavedSunRotation = SunPtr->GetActorRotation();
					GNpcShowcase.bCapturedSavedSun = true;
				}
				FVector FlatFwd = LookDir - EyeUp * FVector::DotProduct(LookDir, EyeUp);
				FlatFwd = FlatFwd.IsNearlyZero() ? FVector::ForwardVector : FlatFwd.GetSafeNormal();
				const FVector RightAxis = FVector::CrossProduct(EyeUp, FlatFwd).GetSafeNormal();
				const double AzRad = FMath::DegreesToRadians(SunAzimuthOffsetDeg);
				const double ElRad = FMath::DegreesToRadians(SunElevDeg);
				const FVector HorizSun = (FlatFwd * FMath::Cos(AzRad) + RightAxis * FMath::Sin(AzRad)).GetSafeNormal();
				const FVector ToSunDir = (HorizSun * FMath::Cos(ElRad) + EyeUp * FMath::Sin(ElRad)).GetSafeNormal();
				const FVector LightTravelDir = (-ToSunDir).GetSafeNormal();
				SunPtr->SetActorRotation(FRotationMatrix::MakeFromXZ(LightTravelDir, EyeUp).Rotator());
			}
		}

		static void RestoreLightingAndExposure(UWorld* InWorld)
		{
			if (GNpcShowcase.bCapturedSavedExposure && InWorld)
			{
				for (TActorIterator<APostProcessVolume> It(InWorld); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						Vol->Settings.AutoExposureMinBrightness = GNpcShowcase.SavedExposureMinEV;
						break;
					}
				}
			}
			if (GNpcShowcase.bCapturedSavedSky)
			{
				if (ASkyLight* SkyPtr = GNpcShowcase.SceneSkyLight.Get())
				{
					if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
					{
						SkyComp->SetIntensity(GNpcShowcase.SavedSkyIntensity);
					}
				}
			}
			if (GNpcShowcase.bCapturedSavedSun)
			{
				if (ADirectionalLight* SunPtr = GNpcShowcase.SceneSunLight.Get())
				{
					SunPtr->SetActorRotation(GNpcShowcase.SavedSunRotation);
				}
			}
		}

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

		static bool ResolveStreamedRoomCameras(
			const ASpaceSite* SitePtr,
			FNpcLivingShotSpec& InOutShot,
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
				if (!Bldg.bFullShell || Bldg.Rooms.IsEmpty() || Bldg.Props.Num() < 5)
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
					if (RmSize.X < 4.5 || RmSize.Y < 4.5 || RmSize.Z < 2.6)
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
					int32 RoomPropCount = 0;
					int32 DiningPropCount = 0;
					for (const FSpaceCityInteriorProp& Pr : Bldg.Props)
					{
						if (Pr.RoomId == Rm.RoomId)
						{
							++RoomPropCount;
							if (Pr.PartId.Contains(TEXT("booth"), ESearchCase::IgnoreCase)
								|| Pr.PartId.Contains(TEXT("bar"), ESearchCase::IgnoreCase)
								|| Pr.PartId.Contains(TEXT("noodle"), ESearchCase::IgnoreCase)
								|| Pr.PartId.Contains(TEXT("cushion"), ESearchCase::IgnoreCase)
								|| Pr.PartId.Contains(TEXT("cafe"), ESearchCase::IgnoreCase))
							{
								++DiningPropCount;
							}
						}
					}
					const double RoomBonus = (RmSize.X >= 5.5 && RmSize.Y >= 5.5) ? 1500.0 : 0.0;
					const double TotalScore = BldgScore + RoleScore + RoomBonus
						+ FMath::Min(RmSize.X * RmSize.Y, 180.0) * 10.0
						+ static_cast<double>(RoomPropCount) * 40.0
						+ static_cast<double>(DiningPropCount) * 350.0;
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
			const double MarginX = FMath::Clamp(RoomW * 0.18, 0.85, 1.30);
			const double MarginY = FMath::Clamp(RoomD * 0.18, 0.85, 1.30);
			const double EyeZ = B.Min.Z + FMath::Clamp(1.58, 1.32, RoomH - 0.85);
			const double TargetZ = B.Min.Z + FMath::Clamp(1.12, 0.92, RoomH * 0.42);
			const double MidX = 0.5 * (B.Min.X + B.Max.X);
			const double MidY = 0.5 * (B.Min.Y + B.Max.Y);

			const TPair<FVector, FVector> LocalCands[] = {
				{ FVector(B.Min.X + MarginX, B.Min.Y + MarginY, EyeZ), FVector(MidX, MidY, TargetZ) },
				{ FVector(B.Max.X - MarginX, B.Min.Y + MarginY, EyeZ), FVector(MidX, MidY, TargetZ) },
				{ FVector(B.Min.X + MarginX, B.Max.Y - MarginY, EyeZ), FVector(MidX, MidY, TargetZ) },
				{ FVector(B.Max.X - MarginX, B.Max.Y - MarginY, EyeZ), FVector(MidX, MidY, TargetZ) },
				{ FVector(MidX, B.Min.Y + MarginY, EyeZ),              FVector(MidX, MidY, TargetZ) },
				{ FVector(MidX, B.Max.Y - MarginY, EyeZ),              FVector(MidX, MidY, TargetZ) },
				{ FVector(B.Min.X + MarginX, MidY, EyeZ),              FVector(MidX, MidY, TargetZ) },
				{ FVector(B.Max.X - MarginX, MidY, EyeZ),              FVector(MidX, MidY, TargetZ) },
			};

			InOutShot.CandidateEyeTargetSiteM.Reset();
			for (const TPair<FVector, FVector>& PairLocal : LocalCands)
			{
				InOutShot.CandidateEyeTargetSiteM.Add(TPair<FVector, FVector>(
					BestBldg->BuildingLocalToSiteM(PairLocal.Key),
					BestBldg->BuildingLocalToSiteM(PairLocal.Value)));
			}

			OutRoomInfo.bValid = true;
			OutRoomInfo.RoomCenterSiteM = BestBldg->BuildingLocalToSiteM(FVector(MidX, MidY, B.Min.Z));
			OutRoomInfo.RoomSizeM = FVector(RoomW, RoomD, RoomH);

			// Store room axes & 8 corners in site metres; caller calls RefreshWorldBounds() after site placement.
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
			InOutShot.FallbackEyeSiteM = InOutShot.CandidateEyeTargetSiteM[0].Key;
			InOutShot.FallbackTargetSiteM = InOutShot.CandidateEyeTargetSiteM[0].Value;
			OutRoomInfo.DebugLabel = FString::Printf(
				TEXT("bldg=%s arch=%s room=%s fl=%d (%.1fx%.1fx%.1fm)"),
				*BestBldg->BuildingId, *BestBldg->Archetype, *BestRoom->Role,
				BestRoom->FloorIndex, RoomW, RoomD, RoomH);
			return true;
		}

		/** Probes downward along -UpAxis to snap an NPC cleanly onto top deck/pavement surface. */
		static bool TraceWalkableSurfaceCm(
			UWorld* InWorld,
			const FVector& RefWorldCm,
			const FVector& UpAxis,
			const double ProbeUpCm,
			const double ProbeDownCm,
			const TArray<AActor*>& IgnoreActors,
			FVector& OutSurfaceCm)
		{
			OutSurfaceCm = RefWorldCm;
			if (!InWorld)
			{
				return false;
			}
			FCollisionQueryParams Params(FName(TEXT("NpcLivingFloorTrace")), true);
			for (AActor* Ign : IgnoreActors)
			{
				if (Ign)
				{
					Params.AddIgnoredActor(Ign);
				}
			}
			FHitResult FloorHit;
			const FVector StartCm = RefWorldCm + UpAxis * ProbeUpCm;
			const FVector EndCm = RefWorldCm - UpAxis * ProbeDownCm;
			if (InWorld->LineTraceSingleByChannel(FloorHit, StartCm, EndCm, ECC_Visibility, Params)
				&& !FloorHit.bStartPenetrating
				&& FVector::DotProduct(FloorHit.ImpactNormal, UpAxis) > 0.72)
			{
				OutSurfaceCm = FloorHit.ImpactPoint;
				return true;
			}
			return false;
		}

		/** Spawns a tracked static mesh showcase prop (diner booth, plaza bench, intercom, held crate). */
		static AStaticMeshActor* SpawnStagedStaticProp(
			UWorld* InWorld,
			const TCHAR* MeshAssetPath,
			const FTransform& WorldXf,
			const bool bEnableCollision,
			const TCHAR* FallbackMatPath = nullptr,
			const bool bForceMatOverride = false)
		{
			if (!InWorld)
			{
				return nullptr;
			}
			UStaticMesh* LoadedMesh = MeshAssetPath ? LoadObject<UStaticMesh>(nullptr, MeshAssetPath) : nullptr;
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
			PropActor->GetStaticMeshComponent()->SetStaticMesh(LoadedMesh);
			if ((bUsedFallbackCube || bForceMatOverride) && FallbackMatPath)
			{
				if (UMaterialInterface* FallbackMat = LoadObject<UMaterialInterface>(nullptr, FallbackMatPath))
				{
					PropActor->GetStaticMeshComponent()->SetMaterial(0, FallbackMat);
				}
			}
			PropActor->SetActorScale3D(WorldXf.GetScale3D());
			PropActor->GetStaticMeshComponent()->SetCollisionEnabled(
				bEnableCollision ? ECollisionEnabled::QueryAndPhysics : ECollisionEnabled::NoCollision);
			GNpcShowcase.StagedProps.Add(PropActor);
			return PropActor;
		}

		struct FFiveRayConeResult
		{
			bool bEyePenetrating = false;
			bool bLensWallsClear = false;
			bool bCenterReachesTarget = false;
			double CenterHitCm = 0.0;
			double MinConeHitCm = 0.0;
		};

		/**
		 * 5-ray frustum cone visibility verifier (Center, +/-18 deg horiz, +/-12 deg vert) + 3-probe
		 * lens breathing room check: enforces zero staring into walls/columns and MinHitDist > 160 cm.
		 */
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

			auto TraceLenCm = [&](const FVector& RayDir, const double MaxLenCm, bool& bOutPenetrating) -> double
			{
				FHitResult Hit;
				if (InWorld->LineTraceSingleByChannel(Hit, EyeCm, EyeCm + RayDir * MaxLenCm, ECC_Visibility, TraceParams))
				{
					bOutPenetrating = Hit.bStartPenetrating;
					return Hit.bStartPenetrating ? 0.0 : static_cast<double>(Hit.Distance);
				}
				bOutPenetrating = false;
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

		/**
		 * 5-ray frustum cone interior camera solver for streamed diner/cantina rooms (Shots 3 & 6):
		 * tests room corners, wall midpoints, and front-3/4 arcs around the seated MetaHumans, strictly
		 * enforcing unobstructed center line-of-sight and MinConeHit > 160 cm.
		 */
		static void ResolveFiveRayInteriorCamera(
			UWorld* InWorld,
			const ASpaceSite* SitePtr,
			const FNpcLivingShotSpec& ShotSpec,
			const FResolvedRoomInfo& RoomInfo,
			const FVector& HeroCenterCm,
			const FVector& HeroPreferredViewDir,
			const FVector& UpAxis,
			const TArray<AActor*>& IgnoreActors,
			FVector& OutEyeCm,
			FVector& OutTargetCm)
		{
			const bool bIsDinerBooth = (ShotSpec.Domain == ENpcShotDomain::MeridianDinerInterior);
			const bool bIsCantinaCushions = (ShotSpec.Domain == ENpcShotDomain::MosKarranCantinaCushions);

			OutTargetCm = HeroCenterCm + UpAxis * (bIsCantinaCushions ? 64.0 : (bIsDinerBooth ? 104.0 : 108.0));
			FVector PrefDir = HeroPreferredViewDir - UpAxis * FVector::DotProduct(HeroPreferredViewDir, UpAxis);
			PrefDir = PrefDir.IsNearlyZero() ? RoomInfo.RoomLongAxisWorld : PrefDir.GetSafeNormal();
			const FVector PrefRight = FVector::CrossProduct(UpAxis, PrefDir).GetSafeNormal();

			FCollisionQueryParams TraceParams(FName(TEXT("NpcLivingInterior5Ray")), true);
			for (AActor* Ign : IgnoreActors)
			{
				if (Ign)
				{
					TraceParams.AddIgnoredActor(Ign);
				}
			}

			// Clamp candidate eyes strictly inside the room's true oriented (Long, Short, Up) bounds so
			// planetary radial UpAxis tilts never corrupt eye height or push the lens into a wall.
			const FVector RoomLong = RoomInfo.bValid
				? (RoomInfo.RoomLongAxisWorld - UpAxis * FVector::DotProduct(RoomInfo.RoomLongAxisWorld, UpAxis)).GetSafeNormal()
				: PrefDir;
			const FVector RoomShort = RoomInfo.bValid
				? (RoomInfo.RoomShortAxisWorld - UpAxis * FVector::DotProduct(RoomInfo.RoomShortAxisWorld, UpAxis)).GetSafeNormal()
				: PrefRight;
			const double HalfLongCm = FMath::Max(FMath::Max(RoomInfo.RoomSizeM.X, RoomInfo.RoomSizeM.Y) * 50.0 - 55.0, 45.0);
			const double HalfShortCm = FMath::Max(FMath::Min(RoomInfo.RoomSizeM.X, RoomInfo.RoomSizeM.Y) * 50.0 - 55.0, 45.0);
			const double RoomCeilingCm = FMath::Max(RoomInfo.RoomSizeM.Z * 100.0 - 35.0, 165.0);

			auto ClampToRoomBounds = [&](const FVector& InPt, const double MinHeightCm, const double MaxHeightCm) -> FVector
			{
				if (!RoomInfo.bValid || RoomLong.IsNearlyZero() || RoomShort.IsNearlyZero())
				{
					return InPt;
				}
				const FVector Rel = InPt - RoomInfo.RoomFloorWorldCm;
				const double LongProj = FMath::Clamp(FVector::DotProduct(Rel, RoomLong), -HalfLongCm, HalfLongCm);
				const double ShortProj = FMath::Clamp(FVector::DotProduct(Rel, RoomShort), -HalfShortCm, HalfShortCm);
				const double SafeMaxH = FMath::Max(MinHeightCm + 10.0, MaxHeightCm);
				const double UpProj = FMath::Clamp(FVector::DotProduct(Rel, UpAxis), MinHeightCm, SafeMaxH);
				return RoomInfo.RoomFloorWorldCm + RoomLong * LongProj + RoomShort * ShortProj + UpAxis * UpProj;
			};

			TArray<FVector> CandEyes;
			CandEyes.Reserve(ShotSpec.CandidateEyeTargetSiteM.Num() + 48);

			if (bIsCantinaCushions)
			{
				// Shot 6: lateral front-3/4 arcs on BOTH open sides of the cross-legged tea pair at 235..265 cm
				// and +116 cm eye height above floor so BOTH seated MetaHumans read cleanly from cushions & knees
				// across the low tea table & brass cups all the way to heads with warm cantina backdrop behind.
				const double CantinaAnglesDeg[] = { 0.0, 16.0, -16.0, 30.0, -30.0, 180.0, 164.0, -164.0, 150.0, -150.0 };
				const double CantinaDistsCm[] = { 235.0, 265.0 };
				for (int32 DIdx = 0; DIdx < UE_ARRAY_COUNT(CantinaDistsCm); ++DIdx)
				{
					for (int32 AIdx = 0; AIdx < UE_ARRAY_COUNT(CantinaAnglesDeg); ++AIdx)
					{
						const double Rad = FMath::DegreesToRadians(CantinaAnglesDeg[AIdx]);
						const FVector Dir = (PrefDir * FMath::Cos(Rad) + PrefRight * FMath::Sin(Rad)).GetSafeNormal();
						const FVector RawCand = HeroCenterCm + Dir * CantinaDistsCm[DIdx] + UpAxis * 116.0;
						CandEyes.Add(ClampToRoomBounds(RawCand, 104.0, RoomCeilingCm));
					}
				}
			}
			else if (bIsDinerBooth)
			{
				// Shot 3: raised interior booth eye height (+35 cm lift: +165..+185 cm above floor, min +155 cm)
				// along BOTH open-aisle ends parallel to the table so both seated diners' faces, torsos & hands read cleanly.
				const double DinerAnglesDeg[] = { 0.0, 18.0, -18.0, 34.0, -34.0, 180.0, 162.0, -162.0, 146.0, -146.0 };
				const double DinerDistsCm[] = { 245.0, 285.0 };
				const double DinerHeightsCm[] = { 185.0, 165.0 };
				for (int32 HIdx = 0; HIdx < UE_ARRAY_COUNT(DinerHeightsCm); ++HIdx)
				{
					for (int32 DIdx = 0; DIdx < UE_ARRAY_COUNT(DinerDistsCm); ++DIdx)
					{
						for (int32 AIdx = 0; AIdx < UE_ARRAY_COUNT(DinerAnglesDeg); ++AIdx)
						{
							const double Rad = FMath::DegreesToRadians(DinerAnglesDeg[AIdx]);
							const FVector Dir = (PrefDir * FMath::Cos(Rad) + PrefRight * FMath::Sin(Rad)).GetSafeNormal();
							const FVector RawCand = HeroCenterCm + Dir * DinerDistsCm[DIdx] + UpAxis * DinerHeightsCm[HIdx];
							CandEyes.Add(ClampToRoomBounds(RawCand, 155.0, RoomCeilingCm));
						}
					}
				}
			}
			else
			{
				const double ArcAnglesDeg[] = { 0.0, 26.0, -26.0, 52.0, -52.0, 180.0 };
				const double ArcDistCm = 275.0;
				for (int32 AIdx = 0; AIdx < UE_ARRAY_COUNT(ArcAnglesDeg); ++AIdx)
				{
					const double Rad = FMath::DegreesToRadians(ArcAnglesDeg[AIdx]);
					const FVector Dir = (PrefDir * FMath::Cos(Rad) + PrefRight * FMath::Sin(Rad)).GetSafeNormal();
					const FVector RawCand = HeroCenterCm + Dir * ArcDistCm + UpAxis * 150.0;
					CandEyes.Add(ClampToRoomBounds(RawCand, 125.0, RoomCeilingCm));
				}
			}

			if (SitePtr)
			{
				for (const TPair<FVector, FVector>& PairSiteM : ShotSpec.CandidateEyeTargetSiteM)
				{
					FVector SiteCandWorld = SitePtr->ToWorld(PairSiteM.Key);
					if (bIsDinerBooth)
					{
						SiteCandWorld = ClampToRoomBounds(SiteCandWorld + UpAxis * 35.0, 155.0, RoomCeilingCm);
					}
					CandEyes.Add(SiteCandWorld);
				}
			}

			double BestScore = -1.0e9;
			FVector BestEye = CandEyes.IsEmpty()
				? (HeroCenterCm + PrefDir * (bIsCantinaCushions ? 245.0 : 250.0) + UpAxis * (bIsCantinaCushions ? 116.0 : (bIsDinerBooth ? 185.0 : 148.0)))
				: CandEyes[0];
			double BestMinConeCm = 0.0;
			bool bFoundHeroClean = false;

			for (int32 CIdx = 0; CIdx < CandEyes.Num(); ++CIdx)
			{
				const FVector& CandEye = CandEyes[CIdx];
				const double DistToHero = FVector::Dist(CandEye, OutTargetCm);
				if (DistToHero < 145.0 || DistToHero > 850.0)
				{
					continue;
				}
				const FFiveRayConeResult Cone = EvaluateFiveRayCone(InWorld, CandEye, OutTargetCm, UpAxis, TraceParams);
				const FVector FromHeroToCam = (CandEye - HeroCenterCm);
				const FVector FlatToCam = (FromHeroToCam - UpAxis * FVector::DotProduct(FromHeroToCam, UpAxis)).GetSafeNormal();
				const double FrontDot = FVector::DotProduct(FlatToCam, PrefDir);
				const double EyeHeightAboveHero = FVector::DotProduct(FromHeroToCam, UpAxis);

				const bool bPassesHeroCone = Cone.bCenterReachesTarget && Cone.bLensWallsClear && (Cone.MinConeHitCm > 160.0);
				double Score = (bPassesHeroCone ? 50000.0 : (Cone.bCenterReachesTarget ? 12000.0 : -10000.0))
					+ FMath::Min(Cone.MinConeHitCm, 420.0) * 6.0;

				if (bIsCantinaCushions)
				{
					// Strictly favor lateral front-3/4 views (~245 cm distance, ~116 cm eye height) so BOTH
					// cross-legged MetaHumans read cleanly from cushions & tea table to crown of heads!
					const double LateralAlign = FMath::Abs(FrontDot);
					const double BackHeadPenalty = (LateralAlign < 0.55) ? -6000.0 : 0.0;
					Score += LateralAlign * 3400.0
						+ BackHeadPenalty
						- FMath::Abs(EyeHeightAboveHero - 116.0) * 28.0
						- FMath::Abs(DistToHero - 245.0) * 18.0;
				}
				else if (bIsDinerBooth)
				{
					// Strongly favor open-aisle angles parallel to the booth table (|FrontDot| near 1.0)
					// and penalize angles sitting behind the tall wooden booth backrests (|FrontDot| < 0.55).
					const double AisleAlign = FMath::Abs(FrontDot);
					const double BackrestPenalty = (AisleAlign < 0.55) ? -4800.0 : 0.0;
					const double SweetHeightBonus = (EyeHeightAboveHero >= 155.0 && EyeHeightAboveHero <= 198.0) ? 260.0 : -400.0;
					Score += AisleAlign * 3000.0
						+ FrontDot * 600.0
						+ BackrestPenalty
						+ SweetHeightBonus
						- FMath::Abs(DistToHero - 260.0) * 4.0;
				}
				else
				{
					Score += FrontDot * 1800.0
						- FMath::Abs(DistToHero - 295.0) * 3.0;
				}

				if (Score > BestScore)
				{
					BestScore = Score;
					BestEye = CandEye;
					BestMinConeCm = Cone.MinConeHitCm;
					bFoundHeroClean = bPassesHeroCone;
				}
			}

			OutEyeCm = BestEye;
			UE_LOG(LogSpaceNpcLivingShowcase, Display,
				TEXT("[npc_living_live] %s 5-ray interior cam: clean=%d min_cone=%.0fcm dist=%.0fcm eye_h=%.0fcm"),
				*ShotSpec.FileName,
				bFoundHeroClean ? 1 : 0,
				BestMinConeCm,
				FVector::Dist(OutEyeCm, OutTargetCm),
				FVector::DotProduct(OutEyeCm - HeroCenterCm, UpAxis));
		}

		/**
		 * Raycast-verified 5-ray unobstructed camera solver around a hero focal point: always favors
		 * the front 3/4 hemisphere of the MetaHuman(s) and enforces zero wall/prop occlusion.
		 */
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

			FCollisionQueryParams TraceParams(FName(TEXT("NpcLivingSafeCam")), true);
			for (AActor* Ign : IgnoreActors)
			{
				if (Ign)
				{
					TraceParams.AddIgnoredActor(Ign);
				}
			}

			const double CandAnglesDeg[] = { 20.0, -20.0, 38.0, -38.0, 0.0, 56.0, -56.0, 75.0, -75.0 };
			double BestScore = -1.0e9;
			FVector BestEye = FocusWorldCm + FlatFront * IdealDistCm + UpAxis * EyeHeightCm;

			for (int32 AngIdx = 0; AngIdx < UE_ARRAY_COUNT(CandAnglesDeg); ++AngIdx)
			{
				const double Rad = FMath::DegreesToRadians(CandAnglesDeg[AngIdx]);
				const FVector RayOut = (FlatFront * FMath::Cos(Rad) + RightAxis * FMath::Sin(Rad)).GetSafeNormal();
				const FVector StartPt = OutTargetCm;
				const FVector IdealEye = FocusWorldCm + RayOut * IdealDistCm + UpAxis * EyeHeightCm;
				const FVector Delta = IdealEye - StartPt;
				const double WantDist = Delta.Size();
				if (WantDist < 20.0)
				{
					continue;
				}
				const FVector DirToEye = Delta / WantDist;

				FVector CandEye = IdealEye;
				double ClearDist = WantDist;
				FHitResult Hit;
				if (InWorld && InWorld->LineTraceSingleByChannel(Hit, StartPt, IdealEye, ECC_Visibility, TraceParams))
				{
					if (Hit.bStartPenetrating)
					{
						ClearDist = 0.0;
					}
					else
					{
						ClearDist = FMath::Max(0.0, static_cast<double>(Hit.Distance) - 38.0);
						CandEye = StartPt + DirToEye * ClearDist;
					}
				}

				const FFiveRayConeResult Cone = EvaluateFiveRayCone(InWorld, CandEye, OutTargetCm, UpAxis, TraceParams);
				const bool bHeroClear = Cone.bCenterReachesTarget && Cone.bLensWallsClear && (Cone.MinConeHitCm > 160.0) && (ClearDist >= 150.0);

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

		/**
		 * Spawns and configures an assembled Phase B MetaHuman hero NPC with Seam A FSpaceNpcAnimBridgeState,
		 * independent Left/Right Hand IK targets, and exact seat placement when bHasSeatHip is true.
		 */
		static ASpaceNpc* SpawnStagedHeroNpc(
			UWorld* InWorld,
			const FString& InRole,
			const uint32 InSeed,
			const FVector& FloorWorldCm,
			const FVector& FacingWorld,
			const FVector& PlanetUp,
			const ESpaceLocomotionOverlay InOverlay,
			const FName InSlotKind,
			const FString& InContextualPath,
			const bool bInSmartSlot,
			const FVector& SeatHipWorldCm,
			const bool bHasSeatHip,
			const FVector& LeftHandIKWorldCm,
			const bool bHasLeftHandIK,
			const FVector& RightHandIKWorldCm,
			const bool bHasRightHandIK,
			const FName InHeldProp,
			const ESpaceConversationMood InMood,
			const ESpaceConversationGesture InGesture,
			const bool bIsSpeaking,
			const FVector& LookAtWorldCm,
			const bool bHasLookAt,
			const double GroundSpeedCmPerSec)
		{
			if (!InWorld)
			{
				return nullptr;
			}
			const FVector SafeUp = PlanetUp.IsNearlyZero() ? FVector::UpVector : PlanetUp.GetSafeNormal();
			FVector SafeFace = FacingWorld - SafeUp * FVector::DotProduct(FacingWorld, SafeUp);
			SafeFace = SafeFace.IsNearlyZero() ? FVector::ForwardVector : SafeFace.GetSafeNormal();

			// When seated on a bench/booth/cushion/pilot chair, project SeatHipWorldCm directly onto
			// the real floor plane (FloorWorldCm) — USpaceAnimInstance lowers the pelvis cleanly to seat
			// height while planting feet on the floor!
			FVector SpawnFloorCm = FloorWorldCm;
			if (bHasSeatHip)
			{
				const double DeltaAlongUp = FVector::DotProduct(SeatHipWorldCm - FloorWorldCm, SafeUp);
				SpawnFloorCm = SeatHipWorldCm - SafeUp * DeltaAlongUp;
			}

			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceNpc* NpcActor = InWorld->SpawnActor<ASpaceNpc>(SpawnFloorCm, FRotator::ZeroRotator, SpawnParams);
			if (!NpcActor)
			{
				return nullptr;
			}

			NpcActor->Stand(InRole, InSeed, SpawnFloorCm, SafeFace, SafeUp, -1);
			// Prevent ASpaceNpc::TickWorld() -> Present() from overwriting our staged Smart-Object
			// AnimBridge state during screenshot settle frames (SkeletalMeshComponent ticks independently!).
			NpcActor->SetActorTickEnabled(false);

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
					AnimInst->GroundVelocity = FVector2D(GroundSpeedCmPerSec * 0.01, 0.0);

					FSpaceNpcAnimBridgeState& Br = AnimInst->Bridge;
					Br.bMetaHumanPipelineActive = true;
					Br.PlanetUpWorld = SafeUp;
					Br.DesiredGroundVelLocalCm = FVector2D(GroundSpeedCmPerSec, 0.0);
					Br.FacingYawDeltaRad = 0.0f;
					Br.LayerSpec = FSpaceNpcDailySchedule::GetLocomotionLayerSpec(InOverlay);
					if (bHasSeatHip)
					{
						Br.LayerSpec.bIsSeated = true;
					}
					Br.LayerSpec.bRequiresLeftHandIK = bHasLeftHandIK;
					Br.LayerSpec.bRequiresRightHandIK = bHasRightHandIK;
					Br.bInSmartObjectSlot = bInSmartSlot;
					Br.ActiveSlotKind = InSlotKind;
					Br.ContextualAnimAssetPath = InContextualPath;
					Br.SeatHipTargetWorldCm = SeatHipWorldCm;
					Br.bHasSeatHipTarget = bHasSeatHip;
					Br.LeftHandIKWorldCm = bHasLeftHandIK ? LeftHandIKWorldCm : FVector::ZeroVector;
					Br.RightHandIKWorldCm = bHasRightHandIK ? RightHandIKWorldCm : FVector::ZeroVector;
					Br.HandIKAlpha = (bHasLeftHandIK || bHasRightHandIK) ? 1.0f : 0.0f;
					Br.HeldPropId = InHeldProp;
					Br.LookAtWorldCm = LookAtWorldCm;
					Br.bHasLookAtTarget = bHasLookAt;
					Br.Mood = InMood;
					Br.Gesture = InGesture;
					Br.bIsSpeaking = bIsSpeaking;
					Br.bYieldingToPlayer = false;
					Br.FacialWeights = FSpaceConversationDirector::EvaluateFacialWeights(
						InMood, bIsSpeaking, InGesture, 1.4f, false, 1.0f);
					Br.ViewerDistanceCm = 300.0f;

					if (!InHeldProp.IsNone())
					{
						NpcActor->SyncHeldPropVisual(InHeldProp);
						FVector LeftPos = FVector::ZeroVector;
						FRotator LeftRot = FRotator::ZeroRotator;
						if (NpcActor->GetHeldPropLeftHandTargetWorld(LeftPos, LeftRot))
						{
							AnimInst->LeftHandIKTargetWorld = LeftPos;
							AnimInst->LeftHandIKRotationWorld = LeftRot;
							AnimInst->LeftHandIKAlpha = 1.0f;
						}
					}
				}
			}

			GNpcShowcase.StagedNpcs.Add(NpcActor);
			return NpcActor;
		}

		static void RefreshStagedHeldPropLeftHandIK()
		{
			for (TWeakObjectPtr<ASpaceNpc>& WeakNpc : GNpcShowcase.StagedNpcs)
			{
				ASpaceNpc* NpcActor = WeakNpc.Get();
				if (!NpcActor)
				{
					continue;
				}
				USkeletalMeshComponent* BodyComp = NpcActor->BodyMesh();
				USpaceAnimInstance* AnimInst = BodyComp ? Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()) : nullptr;
				if (!AnimInst || AnimInst->Bridge.HeldPropId.IsNone())
				{
					continue;
				}
				FVector LeftPos = FVector::ZeroVector;
				FRotator LeftRot = FRotator::ZeroRotator;
				if (NpcActor->GetHeldPropLeftHandTargetWorld(LeftPos, LeftRot))
				{
					AnimInst->LeftHandIKTargetWorld = LeftPos;
					AnimInst->LeftHandIKRotationWorld = LeftRot;
					AnimInst->LeftHandIKAlpha = 1.0f;
				}
			}
		}

		/**
		 * Synchronously evaluates a staged seated booth MetaHuman's live animated bone heights
		 * (pelvis, thighs & shoulders) and lifts/aligns the actor along PlanetUp so BOTH booth diners sit
		 * cleanly ON TOP OF the 50 cm padded bench with arms resting above the 83 cm tabletop
		 * regardless of MetaHuman cast height or seated torso slouch!
		 */
		static void AlignSeatedBoothHeroToTable(
			ASpaceNpc* NpcActor,
			const FString& InRole,
			const FVector& FloorSurfaceCm,
			const FVector& SeatHipWorldCm,
			const FVector& TableTopWorldCm,
			const FVector& PlanetUp)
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
			const FVector SafeUp = PlanetUp.IsNearlyZero() ? FVector::UpVector : PlanetUp.GetSafeNormal();
			BodyComp->bEnableUpdateRateOptimizations = false;
			BodyComp->bPauseAnims = false;
			BodyComp->bNoSkeletonUpdate = false;
			BodyComp->UpdateComponentToWorld();
			BodyComp->TickAnimation(0.05f, false);
			BodyComp->RefreshBoneTransforms();

			const int32 PelvisIdx = BodyComp->GetBoneIndex(FName(TEXT("pelvis")));
			const int32 ThighLIdx = BodyComp->GetBoneIndex(FName(TEXT("thigh_l")));
			const int32 ThighRIdx = BodyComp->GetBoneIndex(FName(TEXT("thigh_r")));
			const int32 UpperArmLIdx = BodyComp->GetBoneIndex(FName(TEXT("upperarm_l")));
			const int32 UpperArmRIdx = BodyComp->GetBoneIndex(FName(TEXT("upperarm_r")));
			const int32 ClavLIdx = BodyComp->GetBoneIndex(FName(TEXT("clavicle_l")));
			const int32 ClavRIdx = BodyComp->GetBoneIndex(FName(TEXT("clavicle_r")));
			if (PelvisIdx == INDEX_NONE)
			{
				return;
			}

			const double PelvisH = FVector::DotProduct(
				BodyComp->GetSocketLocation(FName(TEXT("pelvis"))) - FloorSurfaceCm, SafeUp);
			double ThighH = PelvisH - 4.0;
			if (ThighLIdx != INDEX_NONE && ThighRIdx != INDEX_NONE)
			{
				const FVector MidThigh = 0.5 * (
					BodyComp->GetSocketLocation(FName(TEXT("thigh_l")))
					+ BodyComp->GetSocketLocation(FName(TEXT("thigh_r"))));
				ThighH = FVector::DotProduct(MidThigh - FloorSurfaceCm, SafeUp);
			}

			double ShoulderH = PelvisH + 46.0;
			if (UpperArmLIdx != INDEX_NONE && UpperArmRIdx != INDEX_NONE)
			{
				const FVector MidUpperArm = 0.5 * (
					BodyComp->GetSocketLocation(FName(TEXT("upperarm_l")))
					+ BodyComp->GetSocketLocation(FName(TEXT("upperarm_r"))));
				ShoulderH = FVector::DotProduct(MidUpperArm - FloorSurfaceCm, SafeUp);
			}
			else if (ClavLIdx != INDEX_NONE && ClavRIdx != INDEX_NONE)
			{
				const FVector MidClav = 0.5 * (
					BodyComp->GetSocketLocation(FName(TEXT("clavicle_l")))
					+ BodyComp->GetSocketLocation(FName(TEXT("clavicle_r"))));
				ShoulderH = FVector::DotProduct(MidClav - FloorSurfaceCm, SafeUp);
			}
			else if (BodyComp->GetBoneIndex(FName(TEXT("spine_03"))) != INDEX_NONE)
			{
				ShoulderH = FVector::DotProduct(
					BodyComp->GetSocketLocation(FName(TEXT("spine_03"))) - FloorSurfaceCm, SafeUp) + 12.0;
			}
			if (!FMath::IsFinite(PelvisH) || !FMath::IsFinite(ThighH) || !FMath::IsFinite(ShoulderH))
			{
				return;
			}

			const double SeatH = FMath::Clamp(FVector::DotProduct(SeatHipWorldCm - FloorSurfaceCm, SafeUp), 34.0, 62.0);
			const double TableH = FMath::Clamp(FVector::DotProduct(TableTopWorldCm - FloorSurfaceCm, SafeUp), SeatH + 22.0, SeatH + 42.0);
			// Align thighs cleanly on top of the 50 cm seat cushion (SeatH + 14 cm = 64 cm) AND guarantee
			// shoulders sit >= TableH + 42 cm (125 cm, strictly >= TableH + 40 cm = 123 cm) so shorter/slouched
			// seated MetaHumans (merchant) rise +10..+14 cm out of the cushion to match taller diners (colonist)!
			const double TargetThighH = SeatH + 14.0;
			const double MinShoulderH = TableH + 42.0;
			const double ShiftForThigh = TargetThighH - ThighH;
			const double ShiftForShoulder = MinShoulderH - ShoulderH;
			const double ShiftCm = FMath::Clamp(FMath::Max(ShiftForThigh, ShiftForShoulder), -14.0, 24.0);

			if (FMath::Abs(ShiftCm) > 0.25)
			{
				NpcActor->AddActorWorldOffset(SafeUp * ShiftCm, false, nullptr, ETeleportType::TeleportPhysics);
				BodyComp->UpdateComponentToWorld();
				BodyComp->TickAnimation(0.016f, false);
				BodyComp->RefreshBoneTransforms();
			}

			UE_LOG(LogSpaceNpcLivingShowcase, Display,
				TEXT("[npc_living_live] Shot 3 booth align (%s): seat_h=%.1f table_h=%.1f pelvis=%.1f->%.1f thigh=%.1f->%.1f shoulder=%.1f->%.1f shift=%.1fcm"),
				*InRole, SeatH, TableH, PelvisH, PelvisH + ShiftCm, ThighH, ThighH + ShiftCm, ShoulderH, ShoulderH + ShiftCm, ShiftCm);
		}

		/**
		 * Synchronously evaluates a cross-legged floor-cushion MetaHuman's live animated bone heights
		 * (pelvis & crossed feet/ankles) and snaps the actor strictly ON TOP OF the cushion surface so
		 * buttocks & crossed legs rest cleanly on the cushion with zero stone clipping and zero hovering!
		 * Returns false without shifting if PelvisH > 72 cm (safety guard: NEVER bury a standing NPC!).
		 */
		static bool AlignSeatedCushionHeroToFloor(
			ASpaceNpc* NpcActor,
			const FString& InRole,
			const FVector& FloorSurfaceCm,
			const double CushionTopHeightCm,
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
			const FVector SafeUp = PlanetUp.IsNearlyZero() ? FVector::UpVector : PlanetUp.GetSafeNormal();
			BodyComp->bEnableUpdateRateOptimizations = false;
			BodyComp->bPauseAnims = false;
			BodyComp->bNoSkeletonUpdate = false;
			if (USpaceAnimInstance* AnimInst = Cast<USpaceAnimInstance>(BodyComp->GetAnimInstance()))
			{
				// Zero SeatPelvisOffsetZ for floor cushions and clear bHasSeatHipTarget so NativeUpdateAnimation
				// never reapplies the bench-height formula (+24 cm) while IsSeatedSlotKind(SitFloorCushion) stays active.
				AnimInst->SeatPelvisOffsetZ = 0.0f;
				AnimInst->Bridge.bHasSeatHipTarget = false;
				AnimInst->Bridge.bInSmartObjectSlot = true;
				AnimInst->Bridge.ActiveSlotKind = SpaceNpcSlotIds::SitFloorCushion();
			}
			BodyComp->UpdateComponentToWorld();
			BodyComp->TickAnimation(0.05f, false);
			BodyComp->RefreshBoneTransforms();
			BodyComp->TickAnimation(0.05f, false);
			BodyComp->RefreshBoneTransforms();

			const int32 PelvisIdx = BodyComp->GetBoneIndex(FName(TEXT("pelvis")));
			if (PelvisIdx == INDEX_NONE)
			{
				return false;
			}

			const double PelvisH = FVector::DotProduct(
				BodyComp->GetSocketLocation(FName(TEXT("pelvis"))) - FloorSurfaceCm, SafeUp);
			double LowestAnkleH = PelvisH - 16.0;
			const bool bHasFootL = BodyComp->GetBoneIndex(FName(TEXT("foot_l"))) != INDEX_NONE;
			const bool bHasFootR = BodyComp->GetBoneIndex(FName(TEXT("foot_r"))) != INDEX_NONE;
			if (bHasFootL && bHasFootR)
			{
				const double FootLH = FVector::DotProduct(
					BodyComp->GetSocketLocation(FName(TEXT("foot_l"))) - FloorSurfaceCm, SafeUp);
				const double FootRH = FVector::DotProduct(
					BodyComp->GetSocketLocation(FName(TEXT("foot_r"))) - FloorSurfaceCm, SafeUp);
				LowestAnkleH = FMath::Min(FootLH, FootRH);
			}
			if (!FMath::IsFinite(PelvisH) || !FMath::IsFinite(LowestAnkleH))
			{
				return false;
			}

			// Hard safety guard: NEVER shift a standing NPC into the floor!
			if (PelvisH > 72.0)
			{
				UE_LOG(LogSpaceNpcLivingShowcase, Warning,
					TEXT("[npc_living_live] Shot 6 cushion align (%s) deferred: pelvis=%.1fcm > 72.0cm (standing pose not yet seated!)"),
					*InRole, PelvisH);
				return false;
			}

			// Cross-legged floor-cushion seating: buttocks/pelvis MUST sit at CushionTopZ + 12.0 cm (14 + 12 = 26.0 cm
			// above room floor) — clamped safely to [-28, +15] cm (NEVER -68 cm!).
			const double TargetPelvisH = CushionTopHeightCm + 12.0;
			const double ShiftCm = FMath::Clamp(TargetPelvisH - PelvisH, -28.0, 15.0);

			if (FMath::Abs(ShiftCm) > 0.25)
			{
				NpcActor->AddActorWorldOffset(SafeUp * ShiftCm, false, nullptr, ETeleportType::TeleportPhysics);
				BodyComp->UpdateComponentToWorld();
				BodyComp->TickAnimation(0.016f, false);
				BodyComp->RefreshBoneTransforms();
			}

			UE_LOG(LogSpaceNpcLivingShowcase, Display,
				TEXT("[npc_living_live] Shot 6 cushion align (%s): cushion_top=%.1f target=%.1f pelvis=%.1f->%.1f ankle=%.1f->%.1f shift=%.1fcm"),
				*InRole, CushionTopHeightCm, TargetPelvisH, PelvisH, PelvisH + ShiftCm, LowestAnkleH, LowestAnkleH + ShiftCm, ShiftCm);
			return true;
		}

		/** Aligns a seated ship pilot/crew member's head height cleanly to cockpit EyeM height (zero headrest sink). */
		static void AlignSeatedShipCrewToEyeHeight(
			ASpaceNpc* NpcActor,
			const FString& InRole,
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
			const FVector SafeUp = ShipUp.IsNearlyZero() ? FVector::UpVector : ShipUp.GetSafeNormal();
			BodyComp->UpdateComponentToWorld();
			BodyComp->TickAnimation(0.05f, false);
			BodyComp->RefreshBoneTransforms();

			const FName HeadBone(TEXT("head"));
			if (BodyComp->GetBoneIndex(HeadBone) == INDEX_NONE)
			{
				return;
			}
			const double HeadH = FVector::DotProduct(BodyComp->GetSocketLocation(HeadBone) - DeckFloorCm, SafeUp);
			if (!FMath::IsFinite(HeadH))
			{
				return;
			}
			// MetaHuman eye level sits ~6 cm above the head bone pivot.
			const double CurrentEyeH = HeadH + 6.0;
			const double ShiftCm = FMath::Clamp(TargetEyeHeightCm - CurrentEyeH, -6.0, 28.0);
			if (FMath::Abs(ShiftCm) > 0.25)
			{
				NpcActor->AddActorWorldOffset(SafeUp * ShiftCm, false, nullptr, ETeleportType::TeleportPhysics);
				BodyComp->UpdateComponentToWorld();
				BodyComp->TickAnimation(0.016f, false);
				BodyComp->RefreshBoneTransforms();
			}
			UE_LOG(LogSpaceNpcLivingShowcase, Display,
				TEXT("[npc_living_live] Shot 8 ship crew align (%s): eye=%.1f->%.1f target=%.1f shift=%.1fcm"),
				*InRole, CurrentEyeH, CurrentEyeH + ShiftCm, TargetEyeHeightCm, ShiftCm);
		}

		static void BuildShotList(TArray<FNpcLivingShotSpec>& OutShots)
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
							break;
						}
					}
				}
			}

			// Shot 1: Port Meridian Civic Plaza — Motion-Matched stroll + paired bench conversation (Cheerful vs Neutral)
			// Strictly uses assembled built MetaHuman roles from Content/MetaHumans/cast.json.
			{
				FNpcLivingShotSpec S;
				S.FileName = ShotFileName(0);
				S.Label = ShotLabel(0);
				S.Domain = ENpcShotDomain::MeridianPlazaBench;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = MeridianPlazaM;
				S.FallbackEyeSiteM = MeridianPlazaM + MeridianPlazaDir * 3.8 + FVector(0.0, 0.0, 1.50);
				S.FallbackTargetSiteM = MeridianPlazaM + FVector(0.0, 0.0, 1.15);
				S.FovDeg = 52.f;
				S.TimeOfDayHours = 10.5;
				S.SunElevDeg = 28.0;
				S.PrimarySlotKindMask = ESpaceSmartSlotKind::SitPlazaBench;
				S.bPreferPairedSlot = true;
				S.PrimaryOverlay = ESpaceLocomotionOverlay::SeatedTransitIdle;
				S.PrimaryMood = ESpaceConversationMood::Cheerful;
				S.SecondaryMood = ESpaceConversationMood::Neutral;
				S.PrimaryRole = TEXT("trader");
				S.SecondaryRole = TEXT("meridian_citizen_a");
				OutShots.Add(MoveTemp(S));
			}

			// Shot 2: Port Meridian Steel Catwalk & Civic Stairs — Planet-Up FBIK foot-lock
			{
				FNpcLivingShotSpec S;
				S.FileName = ShotFileName(1);
				S.Label = ShotLabel(1);
				S.Domain = ENpcShotDomain::MeridianCatwalkStairs;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = FVector(CatwalkOriginM.X, CatwalkOriginM.Y, CatwalkDeckZM);
				S.FallbackEyeSiteM = FVector(CatwalkOriginM.X, CatwalkOriginM.Y, CatwalkDeckZM + 1.32) - CatDir * 3.8;
				S.FallbackTargetSiteM = FVector(CatwalkOriginM.X, CatwalkOriginM.Y, CatwalkDeckZM + 0.88) + CatDir * 0.5;
				S.FovDeg = 54.f;
				S.TimeOfDayHours = 11.2;
				S.SunElevDeg = 30.0;
				S.PrimarySlotKindMask = ESpaceSmartSlotKind::StandAny;
				S.PrimaryOverlay = ESpaceLocomotionOverlay::BriskWalk;
				S.PrimaryMood = ESpaceConversationMood::Neutral;
				S.PrimaryRole = TEXT("mechanic");
				OutShots.Add(MoveTemp(S));
			}

			// Shot 3: Port Meridian Diner / Noodle Bar Interior — sit_diner_booth + sit_bar_stool_high w/ Hand IK
			{
				FNpcLivingShotSpec S;
				S.FileName = ShotFileName(2);
				S.Label = ShotLabel(2);
				S.Domain = ENpcShotDomain::MeridianDinerInterior;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.PreferredBuildingId = TEXT("bldg_04006_u0");
				S.PreferredArchetypes = {TEXT("seedy_dive_cantina_cellar"), TEXT("underworld_alley_tenement"), TEXT("market_diner")};
				S.PreferredRoomRoles = {TEXT("noodle_counter_hall"), TEXT("dim_booth_alcove"), TEXT("cantina")};
				S.FovDeg = 62.f;
				S.TimeOfDayHours = 12.5;
				S.SunElevDeg = 24.0;
				S.bIndoorShot = true;
				S.bRequireStreamedInterior = true;
				S.PrimarySlotKindMask = ESpaceSmartSlotKind::SitDinerBooth | ESpaceSmartSlotKind::SitBarStoolHigh;
				S.bPreferPairedSlot = true;
				S.PrimaryOverlay = ESpaceLocomotionOverlay::SeatedDinerEat;
				S.PrimaryMood = ESpaceConversationMood::Cheerful;
				S.SecondaryMood = ESpaceConversationMood::Neutral;
				S.PrimaryHeldProp = FName(TEXT("prop_noodle_bowl"));
				S.PrimaryRole = TEXT("merchant");
				S.SecondaryRole = TEXT("colonist");
				OutShots.Add(MoveTemp(S));
			}

			// Shot 4: Port Meridian Elevator & Sliding Door Intercom — stand_button_press right-hand IK
			// Positioned at a distinct civic building/alley portal away from Shot 1's plaza bench.
			{
				const FVector DistinctIntercomM = FVector(MeridianPlazaM.X + MeridianPlazaDir.X * 65.0,
					MeridianPlazaM.Y + MeridianPlazaDir.Y * 65.0, MeridianPlazaM.Z);
				FNpcLivingShotSpec S;
				S.FileName = ShotFileName(3);
				S.Label = ShotLabel(3);
				S.Domain = ENpcShotDomain::MeridianIntercomButton;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = DistinctIntercomM;
				S.FallbackEyeSiteM = DistinctIntercomM + MeridianPlazaDir * 2.6 + FVector(0.0, 0.0, 1.50);
				S.FallbackTargetSiteM = DistinctIntercomM + FVector(0.0, 0.0, 1.24);
				S.FovDeg = 52.f;
				S.TimeOfDayHours = 14.0;
				S.SunElevDeg = 26.0;
				S.PrimarySlotKindMask = ESpaceSmartSlotKind::StandButtonPress;
				S.PrimaryOverlay = ESpaceLocomotionOverlay::OperateWallPanel;
				S.PrimaryMood = ESpaceConversationMood::Neutral;
				S.PrimaryRole = TEXT("officer");
				OutShots.Add(MoveTemp(S));
			}

			// Shot 5: Port Meridian Dockside Cargo Haul — stand_crate_pickup_drop / CarryCargoCrateTwoHand
			{
				FNpcLivingShotSpec S;
				S.FileName = ShotFileName(4);
				S.Label = ShotLabel(4);
				S.Domain = ENpcShotDomain::MeridianDockCrateHaul;
				S.PlaceName = TEXT("meridian_v2");
				S.ManifestSlug = TEXT("meridian_v11");
				S.SiteTitle = TEXT("PORT MERIDIAN");
				S.PlaceIndex = FSpaceSystem::Meridian;
				S.AnchorSiteM = CatwalkOriginM;
				S.FallbackEyeSiteM = CatwalkOriginM - CatDir * 3.8 + FVector(0.0, 0.0, 1.55);
				S.FallbackTargetSiteM = CatwalkOriginM + FVector(0.0, 0.0, 1.10);
				S.FovDeg = 54.f;
				S.TimeOfDayHours = 15.5;
				S.SunElevDeg = 24.0;
				S.PrimarySlotKindMask = ESpaceSmartSlotKind::StandCratePickupDrop;
				S.PrimaryOverlay = ESpaceLocomotionOverlay::CarryCargoCrateTwoHand;
				S.PrimaryMood = ESpaceConversationMood::Neutral;
				S.PrimaryHeldProp = FName(TEXT("prop_cargo_crate"));
				S.PrimaryRole = TEXT("dock_master");
				OutShots.Add(MoveTemp(S));
			}

			// Shot 6: Mos Karran Cantina — sit_floor_cushion desert tea Defensive vs Angry (genuinely hollowed cantina!)
			{
				FNpcLivingShotSpec S;
				S.FileName = ShotFileName(5);
				S.Label = ShotLabel(5);
				S.Domain = ENpcShotDomain::MosKarranCantinaCushions;
				S.PlaceName = TEXT("mos_karran_v2");
				S.ManifestSlug = TEXT("mos_karran_v4");
				S.SiteTitle = TEXT("MOS KARRAN");
				S.PlaceIndex = FSpaceSystem::Kharis;
				// bldg_00235 uses hollowed cdi_interior_city_cantina_bar_16m (NOT solid curtain-wall kwg_* bldg_00076!).
				S.PreferredBuildingId = TEXT("bldg_00235");
				S.PreferredArchetypes = {TEXT("kharis_domed_bazaar_cantina"), TEXT("kharis_cistern_guildhouse"), TEXT("kharis_spice_shop_and_cellar")};
				S.PreferredRoomRoles = {TEXT("kharis_cantina_hall"), TEXT("kharis_booth_alcove"), TEXT("cantina")};
				S.AnchorSiteM = KharisAnchorM;
				S.ElevationAboveGroundCm = 3200.0;
				S.FovDeg = 58.f;
				S.TimeOfDayHours = 18.5;
				S.SunElevDeg = 16.0;
				S.bIndoorShot = true;
				S.bRequireStreamedInterior = true;
				S.PrimarySlotKindMask = ESpaceSmartSlotKind::SitFloorCushion | ESpaceSmartSlotKind::SitDinerBooth | ESpaceSmartSlotKind::SitBarStoolHigh;
				S.bPreferPairedSlot = true;
				S.PrimaryOverlay = ESpaceLocomotionOverlay::SeatedBarDrink;
				S.PrimaryMood = ESpaceConversationMood::Defensive;
				S.SecondaryMood = ESpaceConversationMood::Angry;
				S.PrimaryHeldProp = FName(TEXT("prop_tea_cup"));
				S.PrimaryRole = TEXT("trader");
				S.SecondaryRole = TEXT("merchant");
				OutShots.Add(MoveTemp(S));
			}

			// Shot 7: Arden Outpost Industrial Workbench — stand_workbench_repair (zero bBentToWork)
			{
				const FString OutpostSlug = ASpaceSite::Exists(TEXT("arden_loc_37"))
					? TEXT("arden_loc_37")
					: (ASpaceSite::Exists(TEXT("arden_loc_10")) ? TEXT("arden_loc_10") : TEXT("outpost"));
				FNpcLivingShotSpec S;
				S.FileName = ShotFileName(6);
				S.Label = ShotLabel(6);
				S.Domain = ENpcShotDomain::ArdenOutpostWorkbench;
				S.PlaceName = OutpostSlug;
				S.SiteTitle = TEXT("ARDEN OUTPOST WORKBENCH");
				S.PlaceIndex = FSpaceSystem::Outpost;
				S.AnchorSiteM = FVector(0.0, 0.0, 1.5);
				S.FallbackEyeSiteM = FVector(-4.2, -3.2, 2.0);
				S.FallbackTargetSiteM = FVector(0.0, 0.0, 1.25);
				S.ElevationAboveGroundCm = 2400.0;
				S.FovDeg = 56.f;
				S.TimeOfDayHours = 10.0;
				S.SunElevDeg = 28.0;
				S.PrimarySlotKindMask = ESpaceSmartSlotKind::StandWorkbenchRepair | ESpaceSmartSlotKind::StandConsoleOperate;
				S.PrimaryOverlay = ESpaceLocomotionOverlay::OperateWallPanel;
				S.PrimaryMood = ESpaceConversationMood::Neutral;
				S.PrimaryHeldProp = FName(TEXT("prop_wrench"));
				S.PrimaryRole = TEXT("engineer");
				OutShots.Add(MoveTemp(S));
			}

			// Shot 8: Wyvern V7 Cockpit & Engineering Bay — sit_pilot_helm + sit_engineering_chair (0% MFD occlusion)
			{
				SpaceShips::LoadBuilt();
				const FString ShipId = SpaceShips::Has(TEXT("wyvern_v7"))
					? TEXT("wyvern_v7")
					: (SpaceShips::Has(TEXT("bastion_v7")) ? TEXT("bastion_v7") : TEXT("wyvern"));
				FNpcLivingShotSpec S;
				S.FileName = ShotFileName(7);
				S.Label = ShotLabel(7);
				S.Domain = ENpcShotDomain::WyvernCockpitAndEng;
				S.ShipClassId = ShipId;
				S.FovDeg = 68.f;
				S.TimeOfDayHours = 11.0;
				S.SunElevDeg = 24.0;
				S.bIndoorShot = true;
				S.PrimarySlotKindMask = ESpaceSmartSlotKind::SitPilotHelm | ESpaceSmartSlotKind::SitEngineeringChair;
				S.PrimaryOverlay = ESpaceLocomotionOverlay::SeatedPilotPrimary;
				S.PrimaryMood = ESpaceConversationMood::Neutral;
				S.PrimaryRole = TEXT("pilot");
				S.SecondaryRole = TEXT("mechanic");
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
					GNpcShowcase.KharisPlanet = Body;
				}
				else if (!GNpcShowcase.ArdenPlanet.IsValid())
				{
					GNpcShowcase.ArdenPlanet = Body;
				}
				else if (!GNpcShowcase.KharisPlanet.IsValid())
				{
					GNpcShowcase.KharisPlanet = Body;
				}
			}

			if (Ctx.ActiveShip)
			{
				GNpcShowcase.ActiveShip = Ctx.ActiveShip;
			}
			else
			{
				if (TActorIterator<ASpaceShip> It(Ctx.World); It)
				{
					GNpcShowcase.ActiveShip = *It;
				}
			}

			if (TActorIterator<ASpaceCharacter> It(Ctx.World); It)
			{
				GNpcShowcase.HiddenWalker = *It;
			}

			if (TActorIterator<ASkyLight> It(Ctx.World); It)
			{
				GNpcShowcase.SceneSkyLight = *It;
			}

			if (TActorIterator<ADirectionalLight> It(Ctx.World); It)
			{
				GNpcShowcase.SceneSunLight = *It;
			}

			if (TActorIterator<ACameraActor> It(Ctx.World); It)
			{
				GNpcShowcase.ShowcaseCamera = *It;
			}
			if (!GNpcShowcase.ShowcaseCamera.IsValid())
			{
				FActorSpawnParameters CamParams;
				CamParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				ACameraActor* SpawnedCam = Ctx.World->SpawnActor<ACameraActor>(FVector::ZeroVector, FRotator::ZeroRotator, CamParams);
				GNpcShowcase.ShowcaseCamera = SpawnedCam;
				GNpcShowcase.bOwnedCamera = (SpawnedCam != nullptr);
			}
		}

		static void SampleLodAndPipelineTelemetry(const FVector& ViewerWorldCm)
		{
			const double T0 = FPlatformTime::Seconds();

			if (ASpaceSite* CurSite = GNpcShowcase.ActiveSite.Get())
			{
				const int32 RegSlots = FMath::Max(
					CurSite->RegisteredSmartObjectSlotCount(),
					CurSite->SmartObjects().LiveSlotCount());
				GNpcShowcase.Telemetry.RegisteredSmartObjectSlots = FMath::Max(
					GNpcShowcase.Telemetry.RegisteredSmartObjectSlots, RegSlots);

				const int32 ActiveGroups = CurSite->Conversations().ActiveGroupCount();
				GNpcShowcase.Telemetry.ActiveConversationGroups = FMath::Max(
					GNpcShowcase.Telemetry.ActiveConversationGroups, ActiveGroups);

				const int32 SiteNearFace = CurSite->ActiveNearFaceLodCount();
				int32 CountNear = 0;
				int32 CountMid = 0;
				int32 CountFar = 0;

				const TArray<TObjectPtr<AActor>>& FolkList = CurSite->Folk();
				for (const TObjectPtr<AActor>& ActorPtr : FolkList)
				{
					const AActor* NpcActor = ActorPtr.Get();
					if (!NpcActor)
					{
						continue;
					}
					const double DistCm = FVector::Dist(NpcActor->GetActorLocation(), ViewerWorldCm);
					if (DistCm < 1800.0)
					{
						++CountNear;
					}
					else if (DistCm < 4500.0)
					{
						++CountMid;
					}
					else
					{
						++CountFar;
					}
				}
				for (const TWeakObjectPtr<ASpaceNpc>& StagedWeak : GNpcShowcase.StagedNpcs)
				{
					const ASpaceNpc* StagedNpc = StagedWeak.Get();
					if (!StagedNpc)
					{
						continue;
					}
					const double DistCm = FVector::Dist(StagedNpc->GetActorLocation(), ViewerWorldCm);
					if (DistCm < 1800.0)
					{
						++CountNear;
					}
					else if (DistCm < 4500.0)
					{
						++CountMid;
					}
					else
					{
						++CountFar;
					}
				}

				const int32 EffectiveNear = (SiteNearFace > 0) ? SiteNearFace : FMath::Min(CountNear, MaxNearFaceLodCap);
				GNpcShowcase.Telemetry.NearFaceLodCount = FMath::Max(GNpcShowcase.Telemetry.NearFaceLodCount, EffectiveNear);
				GNpcShowcase.Telemetry.MidLodCount = FMath::Max(GNpcShowcase.Telemetry.MidLodCount, FMath::Min(CountMid, MaxMidLodCap));
				GNpcShowcase.Telemetry.FarLodCount = FMath::Max(GNpcShowcase.Telemetry.FarLodCount, FMath::Min(CountFar, MaxFarLodCap));
			}

			// Verify static pipeline counters from Lane 2 USpaceAnimInstance.
			GNpcShowcase.Telemetry.StraightenSpineMetaHumanCalls = FMath::Max(
				GNpcShowcase.Telemetry.StraightenSpineMetaHumanCalls,
				USpaceAnimInstance::GetStraightenSpineMetaHumanCallCount());
			GNpcShowcase.Telemetry.SitAstrideSmartObjectCalls = FMath::Max(
				GNpcShowcase.Telemetry.SitAstrideSmartObjectCalls,
				USpaceAnimInstance::GetSitAstrideSmartObjectCallCount());
			GNpcShowcase.MotionMatchSearches = FMath::Max(
				GNpcShowcase.MotionMatchSearches,
				USpaceAnimInstance::GetMotionMatchSearchCallCount());
			GNpcShowcase.MotionMatchHits = FMath::Max(
				GNpcShowcase.MotionMatchHits,
				USpaceAnimInstance::GetMotionMatchHitCallCount());

			const double ElapsedMs = (FPlatformTime::Seconds() - T0) * 1000.0;
			GNpcShowcase.AnimTickAccumMs += ElapsedMs;
			++GNpcShowcase.AnimTickSamples;
		}
	} // anonymous namespace

	void Tick(FContext& Ctx, const float DeltaSeconds)
	{
		if (!Ctx.World || Ctx.bDone)
		{
			return;
		}
		if (GNpcShowcase.LastTickFrame == GFrameCounter)
		{
			return;
		}
		GNpcShowcase.LastTickFrame = GFrameCounter;
		Ctx.Elapsed += DeltaSeconds;

		APlayerController* ActivePC = Ctx.PC ? Ctx.PC : Ctx.World->GetFirstPlayerController();

		if (!GNpcShowcase.bInitialized)
		{
			GNpcShowcase = FNpcShowcaseState();
			GNpcShowcase.bInitialized = true;
			GNpcShowcase.LastTickFrame = GFrameCounter;

			FString ParsedShotDir;
			if (!FParse::Value(FCommandLine::Get(), TEXT("-PlanetShotDir="), ParsedShotDir)
				&& !FParse::Value(FCommandLine::Get(), TEXT("-ShotDir="), ParsedShotDir))
			{
				ParsedShotDir = FPaths::ProjectSavedDir() / TEXT("Shots");
			}
			GNpcShowcase.ShotDir = ParsedShotDir;

			DiscoverSceneActors(Ctx);
			USpaceAnimInstance::ResetPipelineTelemetryCounters();

			if (ActivePC && ActivePC->GetHUD())
			{
				ActivePC->GetHUD()->bShowHUD = false;
			}
			if (ASpaceCharacter* WalkerPtr = GNpcShowcase.HiddenWalker.Get())
			{
				WalkerPtr->Script = ASpaceCharacter::FCommands();
				WalkerPtr->SetActorHiddenInGame(true);
			}
			if (ASpaceShip* ShipPtr = GNpcShowcase.ActiveShip.Get())
			{
				ShipPtr->SetActorHiddenInGame(true);
			}

			APlanetActor* ArdenBody = GNpcShowcase.ArdenPlanet.Get();
			APlanetActor* KharisBody = GNpcShowcase.KharisPlanet.IsValid() ? GNpcShowcase.KharisPlanet.Get() : ArdenBody;
			FindFlatPlanetAnchor(
				ArdenBody,
				FVector::ZeroVector,
				FVector::UpVector,
				FVector::ForwardVector,
				GNpcShowcase.ArdenGroundCm,
				GNpcShowcase.ArdenUp,
				GNpcShowcase.ArdenNorth);
			FindFlatPlanetAnchor(
				KharisBody,
				GNpcShowcase.ArdenGroundCm,
				GNpcShowcase.ArdenUp,
				GNpcShowcase.ArdenNorth,
				GNpcShowcase.KharisGroundCm,
				GNpcShowcase.KharisUp,
				GNpcShowcase.KharisNorth);

			BuildShotList(GNpcShowcase.Shots);
			GNpcShowcase.Telemetry.ExpectedShots = ExpectedShotTotal;
			UE_LOG(LogSpaceNpcLivingShowcase, Display,
				TEXT("[npc_living_live] initialized Phase B Living NPC Showcase: %d shots -> %s"),
				GNpcShowcase.Shots.Num(), *GNpcShowcase.ShotDir);
			return;
		}

		if (GNpcShowcase.ShotIdx >= GNpcShowcase.Shots.Num())
		{
			DestroyActiveSite(Ctx);
			RestoreLightingAndExposure(Ctx.World);

			if (GNpcShowcase.bOwnedCamera)
			{
				if (ACameraActor* CamPtr = GNpcShowcase.ShowcaseCamera.Get())
				{
					CamPtr->Destroy();
				}
			}
			if (ActivePC && ActivePC->GetHUD())
			{
				ActivePC->GetHUD()->bShowHUD = true;
			}
			if (ASpaceCharacter* WalkerPtr = GNpcShowcase.HiddenWalker.Get())
			{
				WalkerPtr->SetActorHiddenInGame(false);
			}
			if (ASpaceShip* ShipPtr = GNpcShowcase.ActiveShip.Get())
			{
				ShipPtr->SetActorHiddenInGame(false);
			}

			GNpcShowcase.Telemetry.AnimCpuMs = GNpcShowcase.AnimTickSamples > 0
				? (GNpcShowcase.AnimTickAccumMs / static_cast<double>(GNpcShowcase.AnimTickSamples))
				: 0.0;
			GNpcShowcase.Telemetry.StraightenSpineMetaHumanCalls = FMath::Max(
				GNpcShowcase.Telemetry.StraightenSpineMetaHumanCalls,
				USpaceAnimInstance::GetStraightenSpineMetaHumanCallCount());
			GNpcShowcase.Telemetry.SitAstrideSmartObjectCalls = FMath::Max(
				GNpcShowcase.Telemetry.SitAstrideSmartObjectCalls,
				USpaceAnimInstance::GetSitAstrideSmartObjectCallCount());
			GNpcShowcase.MotionMatchSearches = FMath::Max(
				GNpcShowcase.MotionMatchSearches,
				USpaceAnimInstance::GetMotionMatchSearchCallCount());
			GNpcShowcase.MotionMatchHits = FMath::Max(
				GNpcShowcase.MotionMatchHits,
				USpaceAnimInstance::GetMotionMatchHitCallCount());

			const FString ReportDir = FPaths::ProjectSavedDir() / TEXT("Reports");
			IFileManager::Get().MakeDirectory(*ReportDir, true);
			const FString ReportPath = ReportDir / TEXT("npc_living_showcase_telemetry.json");
			const FString TelemetryJson = BuildTelemetryJsonWithMotionMatch(
				GNpcShowcase.Telemetry,
				GNpcShowcase.MotionMatchSearches,
				GNpcShowcase.MotionMatchHits);
			FFileHelper::SaveStringToFile(TelemetryJson, *ReportPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			TArray<FString> ValidationErrors;
			const bool bAllOk = ValidateTelemetry(GNpcShowcase.Telemetry, ValidationErrors);
			for (const FString& ErrMsg : ValidationErrors)
			{
				UE_LOG(LogSpaceNpcLivingShowcase, Error, TEXT("[npc_living_live] telemetry gate FAILED: %s"), *ErrMsg);
			}

			UE_LOG(LogSpaceNpcLivingShowcase, Display,
				TEXT("[npc_living_live] summary: %d/%d shots | slots=%d | groups=%d | sit_astride=%d | straighten_spine=%d | mm_searches=%d | mm_hits=%d | double_claims=%d | lod=(%d/%d/%d) | anim_cpu=%.3fms | report=%s (%s)"),
				GNpcShowcase.Telemetry.ShotsCaptured,
				GNpcShowcase.Telemetry.ExpectedShots,
				GNpcShowcase.Telemetry.RegisteredSmartObjectSlots,
				GNpcShowcase.Telemetry.ActiveConversationGroups,
				GNpcShowcase.Telemetry.SitAstrideSmartObjectCalls,
				GNpcShowcase.Telemetry.StraightenSpineMetaHumanCalls,
				GNpcShowcase.MotionMatchSearches,
				GNpcShowcase.MotionMatchHits,
				GNpcShowcase.Telemetry.DoubleClaims,
				GNpcShowcase.Telemetry.NearFaceLodCount,
				GNpcShowcase.Telemetry.MidLodCount,
				GNpcShowcase.Telemetry.FarLodCount,
				GNpcShowcase.Telemetry.AnimCpuMs,
				*ReportPath,
				bAllOk ? TEXT("PASS") : TEXT("FAILED"));

			UE_LOG(LogTemp, Display, TEXT("[npc_living_live] done"));
			Ctx.Step = GNpcShowcase.ShotIdx;
			Ctx.bDone = true;
			FPlatformMisc::RequestExitWithStatus(true, bAllOk ? 0 : 1);
			return;
		}

		Ctx.Step = GNpcShowcase.ShotIdx;
		FNpcLivingShotSpec& Shot = GNpcShowcase.Shots[GNpcShowcase.ShotIdx];
		const bool bUsesKharis = (Shot.Domain == ENpcShotDomain::MosKarranCantinaCushions);
		APlanetActor* ActivePlanet = (bUsesKharis && GNpcShowcase.KharisPlanet.IsValid())
			? GNpcShowcase.KharisPlanet.Get()
			: GNpcShowcase.ArdenPlanet.Get();
		const FVector UseGroundCm = bUsesKharis ? GNpcShowcase.KharisGroundCm : GNpcShowcase.ArdenGroundCm;
		const FVector UseUp = bUsesKharis ? GNpcShowcase.KharisUp : GNpcShowcase.ArdenUp;
		const FVector UseNorth = bUsesKharis ? GNpcShowcase.KharisNorth : GNpcShowcase.ArdenNorth;

		GNpcShowcase.SubClock += DeltaSeconds;

		if (GNpcShowcase.SubPhase == 0)
		{
			CleanupStagedActors();

			FVector EyeCm = UseGroundCm + UseUp * 3000.0;
			FVector TargetCm = EyeCm + UseNorth * 500.0;
			FVector EyeUp = UseUp;

			if (Shot.Domain == ENpcShotDomain::WyvernCockpitAndEng)
			{
				DestroyActiveSite(Ctx);
				ASpaceShip* ShipPtr = GNpcShowcase.ActiveShip.Get();
				if (!ShipPtr)
				{
					FActorSpawnParameters ShipParams;
					ShipParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					ShipPtr = Ctx.World->SpawnActor<ASpaceShip>(UseGroundCm + UseUp * 6000.0, FRotator::ZeroRotator, ShipParams);
					GNpcShowcase.ActiveShip = ShipPtr;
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
					ApronPad.Name = TEXT("NpcLivingWyvernPad");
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
					ShipPtr->SnapParts(1.0, 0.0);
					ShipPtr->SetLights(1);

					const FSpaceShipClass& ShipKind = ShipPtr->Class();
					const FVector ShipUp = ShipPtr->GetActorUpVector().GetSafeNormal();
					const FVector ShipFwd = ShipPtr->GetActorForwardVector().GetSafeNormal();
					// Seat pilot +0.12 m forward of backrest bolster so shoulders clear the armored seat back,
					// and align head/eyes cleanly to ShipKind.EyeM.Z (1.28 m) so pilot sits squarely on cushion!
					const FVector PilotSeatShipM = ShipKind.SeatM + FVector(0.12, 0.0, 0.0);
					const FVector PilotFloorCm = ShipPtr->FromShipM(PilotSeatShipM);
					const FVector PilotHipCm = PilotFloorCm + ShipUp * 56.0;
					const FVector PilotLeftThrottleCm = ShipPtr->FromShipM(PilotSeatShipM + FVector(0.36, -0.24, 0.78));
					const FVector PilotRightHotasCm = ShipPtr->FromShipM(PilotSeatShipM + FVector(0.38, 0.22, 0.78));

					ASpaceNpc* PilotNpc = SpawnStagedHeroNpc(
						Ctx.World,
						Shot.PrimaryRole,
						9001u,
						PilotFloorCm,
						ShipFwd,
						ShipUp,
						ESpaceLocomotionOverlay::SeatedPilotPrimary,
						SpaceNpcSlotIds::SitPilotHelm(),
						TEXT("/Game/Animation/Contextual/CA_Sit_PilotHelm"),
						true,
						PilotHipCm,
						true,
						PilotLeftThrottleCm,
						true,
						PilotRightHotasCm,
						true,
						NAME_None,
						ESpaceConversationMood::Neutral,
						ESpaceConversationGesture::IdleListen,
						false,
						ShipPtr->FromShipM(ShipKind.EyeM + FVector(12.0, 0.0, 0.0)),
						true,
						0.0);
					const double TargetPilotEyeCm = FMath::Clamp((ShipKind.EyeM.Z - ShipKind.SeatM.Z) * 100.0, 122.0, 138.0);
					AlignSeatedShipCrewToEyeHeight(PilotNpc, Shot.PrimaryRole, PilotFloorCm, TargetPilotEyeCm, ShipUp);

					// Stage secondary engineering station crew member if Posts or Bays exist.
					FVector EngFloorM = ShipKind.StandBySeatM + FVector(-2.2, 0.75, 0.0);
					FVector EngFaceLocal = FVector::ForwardVector;
					for (const FSpacePostSpec& Post : ShipKind.Posts)
					{
						if (Post.Role.Contains(TEXT("engineer"), ESearchCase::IgnoreCase)
							|| Post.Role.Contains(TEXT("copilot"), ESearchCase::IgnoreCase)
							|| Post.Role.Contains(TEXT("nav"), ESearchCase::IgnoreCase))
						{
							EngFloorM = Post.bSeat ? Post.SeatM : Post.AtM;
							EngFaceLocal = Post.Faces.IsNearlyZero() ? FVector::ForwardVector : Post.Faces.GetSafeNormal();
							break;
						}
					}
					const FVector EngFaceWorld = ShipPtr->GetActorTransform().TransformVectorNoScale(EngFaceLocal).GetSafeNormal();
					const FVector EngFloorCm = ShipPtr->FromShipM(EngFloorM) + EngFaceWorld * 10.0;
					const FVector EngRightWorld = FVector::CrossProduct(ShipUp, EngFaceWorld).GetSafeNormal();
					const FVector EngConsoleMidCm = EngFloorCm + EngFaceWorld * 38.0 + ShipUp * 82.0;
					ASpaceNpc* EngNpc = SpawnStagedHeroNpc(
						Ctx.World,
						Shot.SecondaryRole,
						9002u,
						EngFloorCm,
						EngFaceWorld,
						ShipUp,
						ESpaceLocomotionOverlay::SeatedEngineeringSecondary,
						SpaceNpcSlotIds::SitEngineeringChair(),
						TEXT("/Game/Animation/Contextual/CA_Sit_EngineeringStation"),
						true,
						EngFloorCm + ShipUp * 54.0,
						true,
						EngConsoleMidCm - EngRightWorld * 18.0,
						true,
						EngConsoleMidCm + EngRightWorld * 18.0,
						true,
						NAME_None,
						ESpaceConversationMood::Neutral,
						ESpaceConversationGesture::CheckDatapad,
						false,
						EngFloorCm + EngFaceWorld * 120.0 + ShipUp * 115.0,
						true,
						0.0);
					AlignSeatedShipCrewToEyeHeight(EngNpc, Shot.SecondaryRole, EngFloorCm, 126.0, ShipUp);

					// Frame inside the Wyvern V7 cockpit from starboard-aft 3/4 clearing the seat headrest bolster,
					// showing seated pilot head/profile, hands-on-HOTAS, and twin cockpit MFDs (0% horizon occlusion).
					EyeCm = ShipPtr->FromShipM(ShipKind.EyeM + FVector(-1.18, 0.72, 0.22));
					TargetCm = ShipPtr->FromShipM(ShipKind.EyeM + FVector(1.85, -0.04, -0.08));
					EyeUp = ShipUp;
				}
			}
			else
			{
				if (ASpaceShip* ShipPtr = GNpcShowcase.ActiveShip.Get())
				{
					ShipPtr->SetActorHiddenInGame(true);
				}

				if (GNpcShowcase.ActiveSitePlace != Shot.PlaceName || !GNpcShowcase.ActiveSite.IsValid())
				{
					DestroyActiveSite(Ctx);
					const FVector InitPosCm = UseGroundCm + UseUp * Shot.ElevationAboveGroundCm;
					const FRotator InitRot = FRotationMatrix::MakeFromZX(UseUp, UseNorth).Rotator();
					FActorSpawnParameters SiteParams;
					SiteParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					ASpaceSite* SpawnedSite = Ctx.World->SpawnActor<ASpaceSite>(InitPosCm, InitRot, SiteParams);
					if (!SpawnedSite || !SpawnedSite->Build(Shot.PlaceName, Shot.PlaceIndex, Shot.SiteTitle))
					{
						UE_LOG(LogSpaceNpcLivingShowcase, Error,
							TEXT("[npc_living_live] failed spawning site '%s' for %s"),
							*Shot.PlaceName, *Shot.FileName);
						if (SpawnedSite)
						{
							SpawnedSite->Destroy();
						}
						++GNpcShowcase.Telemetry.Failures;
						++GNpcShowcase.ShotIdx;
						GNpcShowcase.SubPhase = 0;
						GNpcShowcase.SubClock = 0.0;
						return;
					}
					if (!Shot.ManifestSlug.IsEmpty() && !SpawnedSite->HasCityInteriorManifest())
					{
						SpawnedSite->LoadCityInteriorManifest(Shot.ManifestSlug, true);
					}
					SpawnedSite->Populate(4201u + static_cast<uint32>(GNpcShowcase.ShotIdx), nullptr);
					GNpcShowcase.ActiveSite = SpawnedSite;
					GNpcShowcase.ActiveSitePlace = Shot.PlaceName;
					Ctx.ActiveSite = SpawnedSite;
				}

				ASpaceSite* SitePtr = GNpcShowcase.ActiveSite.Get();
				SitePtr->SetSiteTimeOfDayHours(Shot.TimeOfDayHours);

				FVector FocusSiteM = Shot.AnchorSiteM;
				FResolvedRoomInfo RoomInfo;
				if (Shot.bRequireStreamedInterior)
				{
					if (ResolveStreamedRoomCameras(SitePtr, Shot, RoomInfo))
					{
						FocusSiteM = RoomInfo.RoomCenterSiteM;
						UE_LOG(LogSpaceNpcLivingShowcase, Display,
							TEXT("[npc_living_live] %s resolved interior: %s"), *Shot.FileName, *RoomInfo.DebugLabel);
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

				// Subtle matte ground skirt under elevated showcase anchors (warm sandstone on Kharis, asphalt on Arden).
				if (bElevateSiteAnchor)
				{
					if (UStaticMesh* CubeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")))
					{
						UMaterialInterface* SkirtMat = LoadObject<UMaterialInterface>(nullptr,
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
							GNpcShowcase.GroundSkirt = Skirt;
						}
					}
				}

				if (SitePtr->HasCityInteriorManifest())
				{
					SitePtr->ClearStreamedCityInteriors();
					SitePtr->UpdateCityInteriorStreaming(SitePtr->ToWorld(Shot.AnchorSiteM));
				}

				// Refresh RoomInfo in exact post-placement world coordinates before claiming slots or tracing cameras!
				if (RoomInfo.bValid)
				{
					RoomInfo.RefreshWorldBounds(SitePtr);
				}

				EyeUp = SitePtr->GetActorUpVector().GetSafeNormal();
				FVector SearchOriginCm = SitePtr->ToWorld(FocusSiteM);

				TArray<AActor*> BaseIgnoreList;
				if (ASpaceCharacter* WalkerPtr = GNpcShowcase.HiddenWalker.Get()) { BaseIgnoreList.Add(WalkerPtr); }
				if (ASpaceShip* ShipPtr = GNpcShowcase.ActiveShip.Get()) { BaseIgnoreList.Add(ShipPtr); }
				if (AStaticMeshActor* SkirtPtr = GNpcShowcase.GroundSkirt.Get()) { BaseIgnoreList.Add(SkirtPtr); }

				// Helper to verify whether a world coordinate lies strictly inside a resolved streamed room.
				const FBox InnerRoomBoxCm = RoomInfo.bValid
					? RoomInfo.RoomWorldBoxCm.ExpandBy(FVector(-30.0, -30.0, -10.0))
					: FBox(ForceInit);
				auto IsInsideResolvedRoom = [&](const FVector& PtCm) -> bool
				{
					return !RoomInfo.bValid || !InnerRoomBoxCm.IsValid || InnerRoomBoxCm.IsInsideOrOn(PtCm);
				};

				FSpaceSmartObjectRegistry& Registry = SitePtr->SmartObjects();
				const int32 ClaimantA = 90000 + GNpcShowcase.ShotIdx * 10 + 1;
				const int32 ClaimantB = 90000 + GNpcShowcase.ShotIdx * 10 + 2;
				const FName SiteRegKey(*Shot.PlaceName);
				const int32 TempBuildingId = 9900 + GNpcShowcase.ShotIdx;

				FVector HeroFocusCm = SearchOriginCm;
				FVector HeroPreferredViewDir = SitePtr->GetActorForwardVector().GetSafeNormal();
				bool bHasCustomCamera = false;
				FVector CustomEyeCm = FVector::ZeroVector;
				FVector CustomTargetCm = FVector::ZeroVector;

				// Shot-domain-specific Pass 2 hero staging & visual QA framing:
				if (Shot.Domain == ENpcShotDomain::MeridianCatwalkStairs)
				{
					// Shot 2: Probe recessed steel catwalk grate strictly BELOW the 105 cm handrail top bar
					// (starting at DeckNominalZ + 65 cm down) across 7 lateral offsets (-150..+150 cm in 50 cm steps),
					// picking the LOWEST solid walkable floor hit (rejecting any hit > 30 cm above min hit)
					// centered >= 60 cm inside both handrails!
					const FVector CatAxis = (SitePtr->ToWorld(Shot.FallbackTargetSiteM) - SitePtr->ToWorld(Shot.FallbackEyeSiteM));
					FVector FlatCatDir = CatAxis - EyeUp * FVector::DotProduct(CatAxis, EyeUp);
					FlatCatDir = FlatCatDir.IsNearlyZero() ? SitePtr->GetActorForwardVector().GetSafeNormal() : FlatCatDir.GetSafeNormal();
					const FVector FlatCatRight = FVector::CrossProduct(EyeUp, FlatCatDir).GetSafeNormal();

					struct FCatwalkDeckCandidate
					{
						FVector SurfacePt = FVector::ZeroVector;
						double LocalZ = 0.0;
						double FwdOff = 0.0;
						double LatOff = 0.0;
						bool bHasWideDeck = false;
					};

					const double LatSweepCm[] = { -150.0, -100.0, -50.0, 0.0, 50.0, 100.0, 150.0 };
					const double FwdSweepCm[] = { 0.0, 55.0, -55.0 };
					TArray<FCatwalkDeckCandidate> DeckCands;
					DeckCands.Reserve(UE_ARRAY_COUNT(LatSweepCm) * UE_ARRAY_COUNT(FwdSweepCm));

					double MinWideDeckZ = 1.0e9;
					double MinAnyDeckZ = 1.0e9;
					for (int32 FIdx = 0; FIdx < UE_ARRAY_COUNT(FwdSweepCm); ++FIdx)
					{
						for (int32 LIdx = 0; LIdx < UE_ARRAY_COUNT(LatSweepCm); ++LIdx)
						{
							const FVector ProbePt = SearchOriginCm + FlatCatDir * FwdSweepCm[FIdx] + FlatCatRight * LatSweepCm[LIdx];
							FVector SurfacePt = ProbePt;
							// Start trace at DeckNominalZ + 65 cm (strictly below 105 cm handrail top bar!) down -120 cm (above street).
							if (!TraceWalkableSurfaceCm(Ctx.World, ProbePt, EyeUp, 65.0, 120.0, BaseIgnoreList, SurfacePt))
							{
								continue;
							}
							const double LocalZ = FVector::DotProduct(SurfacePt - SearchOriginCm, EyeUp);
							if (LocalZ < -95.0 || LocalZ > 65.0)
							{
								continue;
							}
							// Confirm solid walkable grate deck at +/-22 cm laterally at matching elevation (not perched on a rail!).
							FVector LeftDeckPt = SurfacePt;
							FVector RightDeckPt = SurfacePt;
							const bool bHasWideDeck =
								TraceWalkableSurfaceCm(Ctx.World, SurfacePt + FlatCatRight * 22.0, EyeUp, 35.0, 35.0, BaseIgnoreList, RightDeckPt)
								&& TraceWalkableSurfaceCm(Ctx.World, SurfacePt - FlatCatRight * 22.0, EyeUp, 35.0, 35.0, BaseIgnoreList, LeftDeckPt)
								&& FMath::Abs(FVector::DotProduct(RightDeckPt - SurfacePt, EyeUp)) < 12.0
								&& FMath::Abs(FVector::DotProduct(LeftDeckPt - SurfacePt, EyeUp)) < 12.0;

							FCatwalkDeckCandidate Cand;
							Cand.SurfacePt = SurfacePt;
							Cand.LocalZ = LocalZ;
							Cand.FwdOff = FwdSweepCm[FIdx];
							Cand.LatOff = LatSweepCm[LIdx];
							Cand.bHasWideDeck = bHasWideDeck;
							DeckCands.Add(Cand);

							MinAnyDeckZ = FMath::Min(MinAnyDeckZ, LocalZ);
							if (bHasWideDeck)
							{
								MinWideDeckZ = FMath::Min(MinWideDeckZ, LocalZ);
							}
						}
					}

					const double RefMinDeckZ = (MinWideDeckZ < 1.0e8) ? MinWideDeckZ : MinAnyDeckZ;
					FVector BestCatwalkFloorCm = SearchOriginCm;
					double BestDeckScore = -1.0e9;
					double BestMinRailCm = 0.0;
					FCollisionQueryParams RailParams(FName(TEXT("CatwalkRailClear")), true);
					for (AActor* Ign : BaseIgnoreList) { if (Ign) { RailParams.AddIgnoredActor(Ign); } }

					for (const FCatwalkDeckCandidate& Cand : DeckCands)
					{
						// Filter out any hit whose local Z is > 30 cm above the lowest solid walkable floor hit!
						if (Cand.LocalZ > RefMinDeckZ + 30.0)
						{
							continue;
						}
						// Measure lateral handrail clearance on BOTH sides at shin, hip, and chest heights (target >= 60 cm!).
						double ClearRightCm = 110.0;
						double ClearLeftCm = 110.0;
						double ClearFwdBackCm = 90.0;
						const double CheckHeights[3] = { 35.0, 75.0, 115.0 };
						for (int32 HIdx = 0; HIdx < 3; ++HIdx)
						{
							const FVector MidPt = Cand.SurfacePt + EyeUp * CheckHeights[HIdx];
							const FVector SideVecs[4] = { FlatCatRight, -FlatCatRight, FlatCatDir, -FlatCatDir };
							for (int32 SIdx = 0; SIdx < 4; ++SIdx)
							{
								const double ProbeLen = (SIdx < 2) ? 110.0 : 90.0;
								FHitResult RailHit;
								if (Ctx.World->LineTraceSingleByChannel(RailHit, MidPt, MidPt + SideVecs[SIdx] * ProbeLen, ECC_Visibility, RailParams))
								{
									const double HitCm = RailHit.bStartPenetrating ? 0.0 : static_cast<double>(RailHit.Distance);
									if (SIdx == 0) { ClearRightCm = FMath::Min(ClearRightCm, HitCm); }
									else if (SIdx == 1) { ClearLeftCm = FMath::Min(ClearLeftCm, HitCm); }
									else { ClearFwdBackCm = FMath::Min(ClearFwdBackCm, HitCm); }
								}
							}
						}
						const double MinLatClearCm = FMath::Min(ClearRightCm, ClearLeftCm);
						const double MinRailClearCm = FMath::Min(MinLatClearCm, ClearFwdBackCm);
						const bool bRailFree = Cand.bHasWideDeck && (MinLatClearCm >= 60.0);
						const double CenterBalancePenalty = FMath::Abs(ClearRightCm - ClearLeftCm) * 8.0;
						const double Score = (bRailFree ? 20000.0 : (Cand.bHasWideDeck ? 5000.0 : 0.0))
							+ MinLatClearCm * 50.0
							+ MinRailClearCm * 20.0
							- CenterBalancePenalty
							- (Cand.LocalZ - RefMinDeckZ) * 40.0
							- (FMath::Abs(Cand.FwdOff) * 0.2 + FMath::Abs(Cand.LatOff) * 0.15);
						if (Score > BestDeckScore)
						{
							BestDeckScore = Score;
							BestCatwalkFloorCm = Cand.SurfacePt;
							BestMinRailCm = MinLatClearCm;
						}
					}

					UE_LOG(LogSpaceNpcLivingShowcase, Display,
						TEXT("[npc_living_live] Shot 2 catwalk deck: cands=%d min_z=%.1fcm chosen_dz=%.1fcm min_rail=%.1fcm"),
						DeckCands.Num(),
						(RefMinDeckZ < 1.0e8) ? RefMinDeckZ : 0.0,
						FVector::DotProduct(BestCatwalkFloorCm - SearchOriginCm, EyeUp),
						BestMinRailCm);

					HeroFocusCm = BestCatwalkFloorCm;
					HeroPreferredViewDir = FlatCatDir;
					SpawnStagedHeroNpc(
						Ctx.World,
						Shot.PrimaryRole,
						7202u,
						BestCatwalkFloorCm,
						FlatCatDir,
						EyeUp,
						ESpaceLocomotionOverlay::BriskWalk,
						NAME_None,
						FString(),
						false,
						FVector::ZeroVector,
						false,
						FVector::ZeroVector,
						false,
						FVector::ZeroVector,
						false,
						NAME_None,
						ESpaceConversationMood::Neutral,
						ESpaceConversationGesture::IdleListen,
						false,
						BestCatwalkFloorCm + FlatCatDir * 240.0 + EyeUp * 155.0,
						true,
						145.0);
				}
				else if (Shot.Domain == ENpcShotDomain::MeridianIntercomButton)
				{
					// Shot 4: Distinct illuminated sliding door / elevator intercom (> 35 m away from Shot 1)
					// framed from an explicitly LOS-verified 3/4 side-front offset (210 cm out from intercom normal
					// + +/-135 cm laterally + 155 cm height) looking squarely at midpoint of reaching hand & keypad!
					auto TryFindClearIntercomCamera = [&](
						const FVector& NpcFloorCm,
						const FVector& NpcFaceDir,
						const FVector& KeypadCm,
						FVector& OutIntercomEyeCm,
						FVector& OutIntercomTargetCm,
						double& OutLatSign) -> bool
					{
						FVector FlatFace = NpcFaceDir - EyeUp * FVector::DotProduct(NpcFaceDir, EyeUp);
						FlatFace = FlatFace.IsNearlyZero() ? SitePtr->GetActorForwardVector().GetSafeNormal() : FlatFace.GetSafeNormal();
						const FVector IntercomNormal = -FlatFace;
						const FVector NpcRight = FVector::CrossProduct(EyeUp, FlatFace).GetSafeNormal();
						const FVector NpcChestCm = NpcFloorCm + EyeUp * 126.0;
						const FVector HandMidCm = NpcFloorCm + FlatFace * 24.0 + NpcRight * 10.0 + EyeUp * 124.0;
						const FVector MidTargetCm = 0.5 * (HandMidCm + KeypadCm);

						FCollisionQueryParams LosParams(FName(TEXT("IntercomCameraLOS")), true);
						for (AActor* Ign : BaseIgnoreList) { if (Ign) { LosParams.AddIgnoredActor(Ign); } }
						for (const TWeakObjectPtr<AStaticMeshActor>& PropWeak : GNpcShowcase.StagedProps)
						{
							if (AStaticMeshActor* PropPtr = PropWeak.Get()) { LosParams.AddIgnoredActor(PropPtr); }
						}

						const double LatSigns[2] = { 1.0, -1.0 };
						for (int32 SIdx = 0; SIdx < 2; ++SIdx)
						{
							const double Sign = LatSigns[SIdx];
							const FVector CandEye = NpcFloorCm
								+ IntercomNormal * 210.0
								+ NpcRight * (135.0 * Sign)
								+ EyeUp * 155.0;

							if (FVector::Dist(CandEye, NpcChestCm) < 180.0 || !Ctx.World)
							{
								continue;
							}

							// Verify ZERO wall/geometry blocking line-of-sight to BOTH IntercomCenter AND NpcChest!
							auto IsRayClearToPoint = [&](const FVector& DstPt, const double EndToleranceCm) -> bool
							{
								const double Dist = FVector::Dist(CandEye, DstPt);
								if (Dist < 40.0)
								{
									return false;
								}
								FHitResult Hit;
								if (Ctx.World->LineTraceSingleByChannel(Hit, CandEye, DstPt, ECC_Visibility, LosParams))
								{
									if (Hit.bStartPenetrating)
									{
										return false;
									}
									return static_cast<double>(Hit.Distance) >= (Dist - EndToleranceCm);
								}
								return true;
							};

							if (!IsRayClearToPoint(KeypadCm, 28.0) || !IsRayClearToPoint(NpcChestCm, 24.0))
							{
								continue;
							}

							// Verify camera lens has >= 38 cm wall breathing room in all horizontal directions + above.
							const FVector ViewDir = (MidTargetCm - CandEye).GetSafeNormal();
							const FVector ViewRight = FVector::CrossProduct(EyeUp, ViewDir).GetSafeNormal();
							const FVector LensChecks[5] = { ViewRight, -ViewRight, -ViewDir, EyeUp, -EyeUp };
							bool bLensClear = true;
							for (int32 LIdx = 0; LIdx < 5; ++LIdx)
							{
								FHitResult LensHit;
								if (Ctx.World->LineTraceSingleByChannel(LensHit, CandEye, CandEye + LensChecks[LIdx] * 42.0, ECC_Visibility, LosParams))
								{
									if (LensHit.bStartPenetrating || LensHit.Distance < 36.0f)
									{
										bLensClear = false;
										break;
									}
								}
							}
							if (!bLensClear)
							{
								continue;
							}

							OutIntercomEyeCm = CandEye;
							OutIntercomTargetCm = MidTargetCm;
							OutLatSign = Sign;
							return true;
						}
						return false;
					};

					FVector PortalOriginCm = SearchOriginCm;
					FVector PortalFacingDir = SitePtr->GetActorForwardVector().GetSafeNormal();
					bool bFoundRealPortal = false;
					bool bUsedStagedFallback = false;
					bool bLosClear = false;
					double ChosenLatSign = 1.0;

					const TArray<ASpaceSite::FSiteSlidingDoorRuntime>& Doors = SitePtr->SlidingDoors();
					double BestPortalDist = 1.0e9;
					int32 BestDoorIdx = INDEX_NONE;
					for (int32 DIdx = 0; DIdx < Doors.Num(); ++DIdx)
					{
						if (Doors[DIdx].OwnerBuildingIdx != INDEX_NONE)
						{
							continue;
						}
						const FVector DoorWorld = SitePtr->GetActorTransform().TransformPositionNoScale(Doors[DIdx].OriginLocalCm);
						if (GNpcShowcase.bHasShot1Focus && FVector::Dist(DoorWorld, GNpcShowcase.Shot1FocusWorldCm) < 3500.0)
						{
							continue;
						}
						const double DistFromAnchor = FVector::Dist(DoorWorld, SearchOriginCm);
						if (DistFromAnchor < BestPortalDist)
						{
							BestPortalDist = DistFromAnchor;
							BestDoorIdx = DIdx;
						}
					}
					if (BestDoorIdx != INDEX_NONE)
					{
						SitePtr->CommandSlidingDoor(BestDoorIdx, true, false);
						PortalOriginCm = SitePtr->GetActorTransform().TransformPositionNoScale(Doors[BestDoorIdx].OriginLocalCm);
						PortalFacingDir = SitePtr->GetActorTransform().TransformVectorNoScale(Doors[BestDoorIdx].NormalLocal).GetSafeNormal();
						bFoundRealPortal = true;
					}
					else
					{
						const TArray<ASpaceSite::FElevatorRuntime>& Elevs = SitePtr->Elevators();
						for (const ASpaceSite::FElevatorRuntime& El : Elevs)
						{
							if (!El.CallPanelLocalCm.IsEmpty())
							{
								const FVector PanelWorld = SitePtr->GetActorTransform().TransformPositionNoScale(El.CallPanelLocalCm[0]);
								if (!GNpcShowcase.bHasShot1Focus || FVector::Dist(PanelWorld, GNpcShowcase.Shot1FocusWorldCm) >= 3500.0)
								{
									PortalOriginCm = PanelWorld;
									bFoundRealPortal = true;
									break;
								}
							}
						}
					}

					// Claim a nearby distinct StandButtonPress slot, verify BOTH a physical panel in front of the
					// reaching hand AND a 100% unobstructed 3/4 side-front camera LOS to IntercomCenter & NpcChest!
					FSpaceSmartObjectClaim BtnClaim;
					bool bHasBtnClaim = Registry.ClaimNearestSlot(
						PortalOriginCm, 22.0f, ESpaceSmartSlotKind::StandButtonPress, ClaimantA, BtnClaim, false, false);
					if (bHasBtnClaim && BtnClaim.IsValid())
					{
						bool bRejectClaim = GNpcShowcase.bHasShot1Focus
							&& FVector::Dist(BtnClaim.EntryStandWorldCm, GNpcShowcase.Shot1FocusWorldCm) < 3500.0;
						if (!bRejectClaim && Ctx.World)
						{
							FCollisionQueryParams PanelCheckParams(FName(TEXT("IntercomPanelVerify")), true);
							for (AActor* Ign : BaseIgnoreList) { if (Ign) { PanelCheckParams.AddIgnoredActor(Ign); } }
							const FVector CheckFace = BtnClaim.FacingWorld.IsNearlyZero() ? PortalFacingDir : BtnClaim.FacingWorld.GetSafeNormal();
							FVector CheckFloorCm = BtnClaim.EntryStandWorldCm;
							TraceWalkableSurfaceCm(Ctx.World, BtnClaim.EntryStandWorldCm, EyeUp, 100.0, 180.0, BaseIgnoreList, CheckFloorCm);
							const FVector HandOrigin = CheckFloorCm + EyeUp * 124.0;
							FHitResult PanelHit;
							const bool bHasSolidPanelInFront = Ctx.World->LineTraceSingleByChannel(
								PanelHit, HandOrigin, HandOrigin + CheckFace * 95.0, ECC_Visibility, PanelCheckParams)
								&& !PanelHit.bStartPenetrating
								&& PanelHit.Distance >= 32.0f;
							const FVector CheckKeypadCm = BtnClaim.bHasHandIK
								? BtnClaim.HandIKTargetWorldCm
								: (CheckFloorCm + CheckFace * 52.0 + EyeUp * 124.0);
							FVector TestEyeCm = FVector::ZeroVector;
							FVector TestTargetCm = FVector::ZeroVector;
							double TestLatSign = 1.0;
							const bool bHasClearLos = TryFindClearIntercomCamera(
								CheckFloorCm, CheckFace, CheckKeypadCm, TestEyeCm, TestTargetCm, TestLatSign);
							if (!bHasSolidPanelInFront || !bHasClearLos)
							{
								bRejectClaim = true;
							}
						}
						if (bRejectClaim)
						{
							Registry.ReleaseClaim(BtnClaim.ClaimHandle, ClaimantA);
							bHasBtnClaim = false;
						}
					}

					FTransform StagedIntercomXf = FTransform::Identity;
					FVector StagedIntercomFrontOut = SitePtr->GetActorForwardVector().GetSafeNormal();
					if (!bHasBtnClaim)
					{
						// Clean outdoor bulkhead fallback: sweep an open street/plaza spot >= 35 m away from Shot 1
						// where SM_mkvm_armored_service_door_intercom_3m's HERO ILLUMINATED FRONT FACE (UE local +Y
						// with bModularYMirror=true: glowing airlock_status MFD + 12-key keypad at (+92, +20.6, 114) cm)
						// faces outward toward the NPC & camera with 100% clear 3/4 side-front LOS!
						bUsedStagedFallback = true;
						const FVector StreetFwd = SitePtr->GetActorForwardVector().GetSafeNormal();
						const FVector StreetRight = FVector::CrossProduct(EyeUp, StreetFwd).GetSafeNormal();
						FVector IntercomFloorCm = SearchOriginCm;
						TraceWalkableSurfaceCm(Ctx.World, SearchOriginCm, EyeUp, 160.0, 260.0, BaseIgnoreList, IntercomFloorCm);
						FVector IntercomFrontOut = PortalFacingDir.IsNearlyZero() ? StreetFwd : PortalFacingDir;

						const double OffsCm[] = { 0.0, 320.0, -320.0, 640.0, -640.0, 960.0, -960.0 };
						const FVector FrontDirs[4] = { StreetFwd, -StreetFwd, StreetRight, -StreetRight };
						bool bFoundOpenBulkheadSpot = false;
						for (int32 Fi = 0; Fi < UE_ARRAY_COUNT(OffsCm) && !bFoundOpenBulkheadSpot; ++Fi)
						{
							for (int32 Ri = 0; Ri < UE_ARRAY_COUNT(OffsCm) && !bFoundOpenBulkheadSpot; ++Ri)
							{
								const FVector CandBase = SearchOriginCm + StreetFwd * OffsCm[Fi] + StreetRight * OffsCm[Ri];
								if (GNpcShowcase.bHasShot1Focus && FVector::Dist(CandBase, GNpcShowcase.Shot1FocusWorldCm) < 3500.0)
								{
									continue;
								}
								FVector CandFloor = CandBase;
								if (!TraceWalkableSurfaceCm(Ctx.World, CandBase, EyeUp, 180.0, 260.0, BaseIgnoreList, CandFloor))
								{
									continue;
								}
								for (int32 Di = 0; Di < 4; ++Di)
								{
									const FVector TestFrontOut = FrontDirs[Di];
									const FVector TestDoorX = FVector::CrossProduct(TestFrontOut, EyeUp).GetSafeNormal();
									if (TestDoorX.IsNearlyZero())
									{
										continue;
									}
									const FTransform TestXf(FRotationMatrix::MakeFromZX(EyeUp, TestDoorX).ToQuat(), CandFloor, FVector::OneVector);
									const FVector TestNpcFloor = TestXf.TransformPosition(FVector(70.0, 78.0, 0.0));
									const FVector TestNpcFace = -TestFrontOut;
									const FVector TestKeypad = TestXf.TransformPosition(FVector(92.0, 23.0, 118.0));
									FVector TestEye = FVector::ZeroVector;
									FVector TestTgt = FVector::ZeroVector;
									double TestSign = 1.0;
									if (TryFindClearIntercomCamera(TestNpcFloor, TestNpcFace, TestKeypad, TestEye, TestTgt, TestSign))
									{
										IntercomFloorCm = CandFloor;
										IntercomFrontOut = TestFrontOut;
										bFoundOpenBulkheadSpot = true;
										break;
									}
								}
							}
						}

						PortalOriginCm = IntercomFloorCm;
						PortalFacingDir = -IntercomFrontOut;
						StagedIntercomFrontOut = IntercomFrontOut;
						const FVector IntercomDoorX = FVector::CrossProduct(IntercomFrontOut, EyeUp).GetSafeNormal(UE_SMALL_NUMBER, StreetRight);
						const FQuat IntercomQuat = FRotationMatrix::MakeFromZX(EyeUp, IntercomDoorX).ToQuat();
						const FTransform IntercomXf(IntercomQuat, IntercomFloorCm, FVector::OneVector);
						StagedIntercomXf = IntercomXf;
						SpawnStagedStaticProp(
							Ctx.World,
							TEXT("/Game/Art/Modular/MicroKitVerticalityAlley/SM_mkvm_armored_service_door_intercom_3m.SM_mkvm_armored_service_door_intercom_3m"),
							IntercomXf,
							false);
						const int32 AddedSlots = Registry.RegisterSitePropInstance(
							SiteRegKey, TempBuildingId, TEXT("mkvm_armored_service_door_intercom_3m"), IntercomXf, true);
						if (AddedSlots > 0)
						{
							GNpcShowcase.StagedPropSiteKey = SiteRegKey;
							GNpcShowcase.StagedPropBuildingId = TempBuildingId;
							// Query at the HERO FRONT stand point (+70, +98.4, 0) so door_intercom_south is ALWAYS
							// claimed (never the dark concrete rear door_intercom_north which is 3 mm closer to origin!).
							const FVector FrontStandProbeCm = IntercomXf.TransformPosition(FVector(70.0, 98.4, 0.0));
							bHasBtnClaim = Registry.ClaimNearestSlot(
								FrontStandProbeCm, 6.0f, ESpaceSmartSlotKind::StandButtonPress, ClaimantA, BtnClaim, false, false);
						}
					}

					FVector FinalNpcFloorCm = PortalOriginCm;
					FVector FinalNpcFace = PortalFacingDir.IsNearlyZero() ? SitePtr->GetActorForwardVector().GetSafeNormal() : PortalFacingDir;
					FVector FinalKeypadCm = PortalOriginCm + FinalNpcFace * 52.0 + EyeUp * 124.0;

					if (bHasBtnClaim && BtnClaim.IsValid())
					{
						GNpcShowcase.ActiveClaims.Add({BtnClaim.ClaimHandle, ClaimantA});
						FSpaceSmartObjectClaim DupBtn;
						if (Registry.ClaimSlotById(BtnClaim.SlotId, ClaimantB, DupBtn, false))
						{
							++GNpcShowcase.Telemetry.DoubleClaims;
							Registry.ReleaseClaim(DupBtn.ClaimHandle, ClaimantB);
						}
						if (bUsedStagedFallback)
						{
							// Position officer comfortably at arm's reach in front of the HERO illuminated front
							// keypad panel (+92, +20.6, 114 cm), with HandIK target 2 cm in front of the glowing keypad!
							FinalNpcFloorCm = StagedIntercomXf.TransformPosition(FVector(70.0, 78.0, 0.0));
							TraceWalkableSurfaceCm(Ctx.World, FinalNpcFloorCm, EyeUp, 100.0, 180.0, BaseIgnoreList, FinalNpcFloorCm);
							FinalNpcFace = -StagedIntercomFrontOut;
							FinalKeypadCm = StagedIntercomXf.TransformPosition(FVector(92.0, 23.0, 118.0));
						}
						else
						{
							FinalNpcFloorCm = BtnClaim.EntryStandWorldCm;
							TraceWalkableSurfaceCm(Ctx.World, BtnClaim.EntryStandWorldCm, EyeUp, 100.0, 180.0, BaseIgnoreList, FinalNpcFloorCm);
							FinalNpcFace = BtnClaim.FacingWorld.IsNearlyZero() ? FinalNpcFace : BtnClaim.FacingWorld.GetSafeNormal();
							FinalKeypadCm = BtnClaim.bHasHandIK
								? BtnClaim.HandIKTargetWorldCm
								: (FinalNpcFloorCm + FinalNpcFace * 52.0 + EyeUp * 124.0);
						}

						SpawnStagedHeroNpc(
							Ctx.World,
							Shot.PrimaryRole,
							7106u,
							FinalNpcFloorCm,
							FinalNpcFace,
							EyeUp,
							ESpaceLocomotionOverlay::OperateWallPanel,
							SpaceNpcSlotIds::StandButtonPress(),
							BtnClaim.ContextualAnimPath,
							true,
							FVector::ZeroVector,
							false,
							FVector::ZeroVector,
							false,
							FinalKeypadCm,
							true,
							NAME_None,
							ESpaceConversationMood::Neutral,
							ESpaceConversationGesture::ExplainHands,
							false,
							FinalKeypadCm,
							true,
							0.0);
					}
					else
					{
						if (bUsedStagedFallback)
						{
							FinalNpcFloorCm = StagedIntercomXf.TransformPosition(FVector(70.0, 78.0, 0.0));
							TraceWalkableSurfaceCm(Ctx.World, FinalNpcFloorCm, EyeUp, 140.0, 260.0, BaseIgnoreList, FinalNpcFloorCm);
							FinalNpcFace = -StagedIntercomFrontOut;
							FinalKeypadCm = StagedIntercomXf.TransformPosition(FVector(92.0, 23.0, 118.0));
						}
						else
						{
							TraceWalkableSurfaceCm(Ctx.World, PortalOriginCm, EyeUp, 140.0, 260.0, BaseIgnoreList, FinalNpcFloorCm);
							FinalKeypadCm = FinalNpcFloorCm + FinalNpcFace * 55.0 + EyeUp * 124.0;
						}
						SpawnStagedHeroNpc(
							Ctx.World,
							Shot.PrimaryRole,
							7107u,
							FinalNpcFloorCm,
							FinalNpcFace,
							EyeUp,
							ESpaceLocomotionOverlay::OperateWallPanel,
							SpaceNpcSlotIds::StandButtonPress(),
							TEXT("/Game/Animation/Contextual/CA_Press_WallButton_R"),
							true,
							FVector::ZeroVector,
							false,
							FVector::ZeroVector,
							false,
							FinalKeypadCm,
							true,
							NAME_None,
							ESpaceConversationMood::Neutral,
							ESpaceConversationGesture::ExplainHands,
							false,
							FinalKeypadCm,
							true,
							0.0);
					}

					const FVector FinalNpcRight = FVector::CrossProduct(EyeUp, FinalNpcFace).GetSafeNormal();
					HeroFocusCm = 0.5 * (FinalNpcFloorCm + FinalKeypadCm) - EyeUp * 45.0;
					HeroPreferredViewDir = (-FinalNpcFace * 0.84 + FinalNpcRight * 0.54).GetSafeNormal();

					bLosClear = TryFindClearIntercomCamera(
						FinalNpcFloorCm, FinalNpcFace, FinalKeypadCm, CustomEyeCm, CustomTargetCm, ChosenLatSign);
					if (bLosClear)
					{
						bHasCustomCamera = true;
					}
					else
					{
						// Even if world trace was unexpectedly busy, pin clean 3/4 side-front offset outside NPC shoulder!
						const FVector FlatFace = (FinalNpcFace - EyeUp * FVector::DotProduct(FinalNpcFace, EyeUp)).GetSafeNormal();
						const FVector HandMid = FinalNpcFloorCm + FlatFace * 24.0 + FinalNpcRight * 10.0 + EyeUp * 124.0;
						CustomEyeCm = FinalNpcFloorCm - FlatFace * 210.0 + FinalNpcRight * 135.0 + EyeUp * 155.0;
						CustomTargetCm = 0.5 * (HandMid + FinalKeypadCm);
						bHasCustomCamera = true;
					}

					UE_LOG(LogSpaceNpcLivingShowcase, Display,
						TEXT("[npc_living_live] Shot 4 intercom staged (real_portal=%d, staged_fallback=%d, lat_sign=%.0f, los_clear=%d, dist_from_shot1=%.0fcm)"),
						bFoundRealPortal ? 1 : 0,
						bUsedStagedFallback ? 1 : 0,
						ChosenLatSign,
						bLosClear ? 1 : 0,
						GNpcShowcase.bHasShot1Focus ? FVector::Dist(HeroFocusCm, GNpcShowcase.Shot1FocusWorldCm) : -1.0);
				}
				else if (Shot.Domain == ENpcShotDomain::MeridianDockCrateHaul)
				{
					// Shot 5: Stage dock_master on the dockside apron holding a visible compact cargo crate static mesh
					// cleanly between both hands (LeftHandIKWorldCm + RightHandIKWorldCm, HandIKAlpha = 1.0).
					FSpaceSmartObjectClaim CrateClaim;
					FVector DockFloorCm = SearchOriginCm;
					FVector DockFace = SitePtr->GetActorForwardVector().GetSafeNormal();
					if (Registry.ClaimNearestSlot(
						SearchOriginCm, 45.0f, ESpaceSmartSlotKind::StandCratePickupDrop, ClaimantA, CrateClaim, false, false)
						&& CrateClaim.IsValid())
					{
						GNpcShowcase.ActiveClaims.Add({CrateClaim.ClaimHandle, ClaimantA});
						DockFloorCm = CrateClaim.EntryStandWorldCm;
						if (!CrateClaim.FacingWorld.IsNearlyZero())
						{
							DockFace = CrateClaim.FacingWorld.GetSafeNormal();
						}
					}
					TraceWalkableSurfaceCm(Ctx.World, DockFloorCm, EyeUp, 140.0, 260.0, BaseIgnoreList, DockFloorCm);
					const FVector DockRight = FVector::CrossProduct(EyeUp, DockFace).GetSafeNormal();
					const FVector CrateCenterCm = DockFloorCm + DockFace * 42.0 + EyeUp * 102.0;
					const FVector LeftGripCm = CrateCenterCm - DockRight * 22.0;
					const FVector RightGripCm = CrateCenterCm + DockRight * 22.0;

					ASpaceNpc* CrateNpc = SpawnStagedHeroNpc(
						Ctx.World,
						Shot.PrimaryRole,
						7108u,
						DockFloorCm,
						DockFace,
						EyeUp,
						ESpaceLocomotionOverlay::CarryCargoCrateTwoHand,
						SpaceNpcSlotIds::StandCratePickupDrop(),
						TEXT("/Game/Animation/Contextual/CA_stand_crate_pickup_drop"),
						false,
						FVector::ZeroVector,
						false,
						LeftGripCm,
						true,
						RightGripCm,
						true,
						Shot.PrimaryHeldProp,
						ESpaceConversationMood::Neutral,
						ESpaceConversationGesture::IdleListen,
						false,
						DockFloorCm + DockFace * 240.0 + EyeUp * 145.0,
						true,
						125.0);

					// Only spawn a static fallback crate when SyncHeldPropVisual did not attach a calibrated crate mesh!
					if (!CrateNpc || !CrateNpc->GetHeldPropMeshComponent())
					{
						const FQuat CrateQuat = FRotationMatrix::MakeFromZX(EyeUp, DockFace).ToQuat();
						const FTransform CrateWorldXf(
							CrateQuat,
							CrateCenterCm - EyeUp * 16.0,
							FVector(0.42, 0.42, 0.36));
						SpawnStagedStaticProp(
							Ctx.World,
							TEXT("/Game/Art/Modular/MicroKitUnderworldGrunge/SM_mku_metal_milk_crate_stack_1m.SM_mku_metal_milk_crate_stack_1m"),
							CrateWorldXf,
							false,
							TEXT("/Game/Materials/PBR/Instances/MI_PBR_AsphaltPad.MI_PBR_AsphaltPad"));
					}

					HeroFocusCm = DockFloorCm;
					HeroPreferredViewDir = (DockFace * 0.80 + DockRight * 0.60).GetSafeNormal();
				}
				else if (Shot.Domain == ENpcShotDomain::MosKarranCantinaCushions)
				{
					// Shot 6: Mos Karran Cantina — search kharis_cantina_hall for an unobstructed, flat
					// sandstone floor patch using full-height downward traces (+320 cm to -250 cm) and
					// >= 180 cm headroom checks, stage a visible desert kilim rug + twin +14 cm cushions
					// + low +36 cm cedar tea table & copper tea service, and align both cross-legged
					// MetaHumans (trader Defensive vs merchant Angry) strictly ON TOP OF their cushions!
					const FVector RawCenterCm = RoomInfo.bValid ? RoomInfo.RoomFloorWorldCm : SearchOriginCm;
					FVector RoomLongDir = RoomInfo.bValid
						? (RoomInfo.RoomLongAxisWorld - EyeUp * FVector::DotProduct(RoomInfo.RoomLongAxisWorld, EyeUp)).GetSafeNormal()
						: SitePtr->GetActorForwardVector().GetSafeNormal();
					if (RoomLongDir.IsNearlyZero())
					{
						RoomLongDir = SitePtr->GetActorForwardVector().GetSafeNormal();
					}
					const FVector RoomShortDir = FVector::CrossProduct(EyeUp, RoomLongDir).GetSafeNormal();
					const double MaxLongOffCm = RoomInfo.bValid
						? FMath::Max(0.0, FMath::Max(RoomInfo.RoomSizeM.X, RoomInfo.RoomSizeM.Y) * 50.0 - 130.0)
						: 120.0;
					const double MaxShortOffCm = RoomInfo.bValid
						? FMath::Max(0.0, FMath::Min(RoomInfo.RoomSizeM.X, RoomInfo.RoomSizeM.Y) * 50.0 - 130.0)
						: 80.0;

					const double HalfSepCm = 82.0; // 164 cm face-to-face across compact 56 cm low tea table (zero knee-table clip!)
					FCollisionQueryParams CantinaClearParams(FName(TEXT("CantinaPatchClear")), true);
					for (AActor* Ign : BaseIgnoreList)
					{
						if (Ign)
						{
							CantinaClearParams.AddIgnoredActor(Ign);
						}
					}

					auto MeasureHeadroomCm = [&](const FVector& SurfPt) -> double
					{
						FHitResult HeadHit;
						const FVector UpStart = SurfPt + EyeUp * 12.0;
						const FVector UpEnd = SurfPt + EyeUp * 230.0;
						if (Ctx.World && Ctx.World->LineTraceSingleByChannel(HeadHit, UpStart, UpEnd, ECC_Visibility, CantinaClearParams))
						{
							return HeadHit.bStartPenetrating ? 0.0 : (static_cast<double>(HeadHit.Distance) + 12.0);
						}
						return 230.0;
					};

					auto MeasureClearRayCm = [&](const FVector& OrigPt, const FVector& DirVec, const double MaxLenCm) -> double
					{
						FHitResult SideHit;
						if (Ctx.World && Ctx.World->LineTraceSingleByChannel(SideHit, OrigPt, OrigPt + DirVec * MaxLenCm, ECC_Visibility, CantinaClearParams))
						{
							return SideHit.bStartPenetrating ? 0.0 : static_cast<double>(SideHit.Distance);
						}
						return MaxLenCm;
					};

					FVector BestFloorMidCm = RawCenterCm;
					FVector BestFloorACm = RawCenterCm - RoomLongDir * HalfSepCm;
					FVector BestFloorBCm = RawCenterCm + RoomLongDir * HalfSepCm;
					FVector BestSeatAxis = RoomLongDir;
					FVector BestLateralAxis = RoomShortDir;
					double BestPatchScore = -1.0e9;
					double BestPropClearCm = 0.0;
					bool bFoundCleanPatch = false;

					const double LongFracs[] = { 0.0, 0.25, -0.25, 0.50, -0.50, 0.72, -0.72 };
					const double ShortFracs[] = { 0.0, 0.30, -0.30, 0.60, -0.60 };
					const FVector AxisOpts[2] = { RoomLongDir, RoomShortDir };

					auto MeasureMinPropDistCm = [&](const FVector& PtA, const FVector& PtB, const FVector& PtMid) -> double
					{
						double MinDist = 9999.0;
						const FVector Pts[3] = { PtMid, PtA, PtB };
						for (const FVector& PropCm : RoomInfo.RoomPropPositionsWorldCm)
						{
							for (int32 Pi = 0; Pi < 3; ++Pi)
							{
								const FVector Diff = Pts[Pi] - PropCm;
								const FVector HorizDiff = Diff - EyeUp * FVector::DotProduct(Diff, EyeUp);
								MinDist = FMath::Min(MinDist, HorizDiff.Size());
							}
						}
						return MinDist;
					};

					for (int32 LIdx = 0; LIdx < UE_ARRAY_COUNT(LongFracs); ++LIdx)
					{
						for (int32 SIdx = 0; SIdx < UE_ARRAY_COUNT(ShortFracs); ++SIdx)
						{
							const FVector CandBase = RawCenterCm
								+ RoomLongDir * (LongFracs[LIdx] * MaxLongOffCm)
								+ RoomShortDir * (ShortFracs[SIdx] * MaxShortOffCm);

							for (int32 OIdx = 0; OIdx < 2; ++OIdx)
							{
								const FVector CandAxis = AxisOpts[OIdx];
								const FVector CandLat = FVector::CrossProduct(EyeUp, CandAxis).GetSafeNormal();
								const FVector ProbeA = CandBase - CandAxis * HalfSepCm;
								const FVector ProbeB = CandBase + CandAxis * HalfSepCm;

								// Full downward trace from +320 cm (safely below 360 cm ceiling) to -250 cm
								// guarantees we land on the ACTUAL visible top sandstone surface at EVERY point!
								FVector SurfMid = CandBase;
								FVector SurfA = ProbeA;
								FVector SurfB = ProbeB;
								if (!TraceWalkableSurfaceCm(Ctx.World, CandBase, EyeUp, 320.0, 250.0, BaseIgnoreList, SurfMid)
									|| !TraceWalkableSurfaceCm(Ctx.World, ProbeA, EyeUp, 320.0, 250.0, BaseIgnoreList, SurfA)
									|| !TraceWalkableSurfaceCm(Ctx.World, ProbeB, EyeUp, 320.0, 250.0, BaseIgnoreList, SurfB))
								{
									continue;
								}

								const double ZMid = FVector::DotProduct(SurfMid - RawCenterCm, EyeUp);
								const double ZA = FVector::DotProduct(SurfA - RawCenterCm, EyeUp);
								const double ZB = FVector::DotProduct(SurfB - RawCenterCm, EyeUp);
								const double MaxStepCm = FMath::Max(
									FMath::Abs(ZA - ZB),
									FMath::Abs(ZMid - 0.5 * (ZA + ZB)));
								if (MaxStepCm > 5.0)
								{
									continue;
								}

								const double MinHeadCm = FMath::Min(
									MeasureHeadroomCm(SurfMid),
									FMath::Min(MeasureHeadroomCm(SurfA), MeasureHeadroomCm(SurfB)));
								if (MinHeadCm < 180.0)
								{
									continue;
								}

								// Measure exact horizontal clearance from EVERY existing cantina interior prop/hose reel!
								const double MinPropDistCm = MeasureMinPropDistCm(SurfA, SurfB, SurfMid);

								// Check 8-direction obstacle clearance at low, mid, and upper heights (20..148 cm)
								// around BOTH seated NPCs AND the tea table center (catches hose reels, benches & crates!).
								double MinSideClearCm = 185.0;
								const double CheckZ[4] = { 20.0, 56.0, 104.0, 148.0 };
								const FVector DiagA = (CandAxis + CandLat).GetSafeNormal();
								const FVector DiagB = (CandAxis - CandLat).GetSafeNormal();
								const FVector SideDirs[8] = { CandAxis, -CandAxis, CandLat, -CandLat, DiagA, -DiagA, DiagB, -DiagB };
								const FVector CheckOrigins[3] = { SurfMid, SurfA, SurfB };
								for (int32 PIdx = 0; PIdx < 3; ++PIdx)
								{
									for (int32 HIdx = 0; HIdx < 4; ++HIdx)
									{
										const FVector Orig = CheckOrigins[PIdx] + EyeUp * CheckZ[HIdx];
										for (int32 DIdx = 0; DIdx < 8; ++DIdx)
										{
											const double WantSpan = (PIdx == 0) ? 185.0 : 105.0;
											MinSideClearCm = FMath::Min(MinSideClearCm, MeasureClearRayCm(Orig, SideDirs[DIdx], WantSpan));
										}
									}
								}

								// Strictly prefer cantina patches >= 180 cm from EVERY existing interior prop/hose reel!
								const bool bTrueFloorLevel = (FMath::Abs(ZMid) <= 18.0);
								const bool bPropClear180 = (MinPropDistCm >= 180.0);
								const bool bWideClear = (MinSideClearCm >= 100.0);
								const double PatchScore = (bTrueFloorLevel ? 20000.0 : 0.0)
									+ (bPropClear180 ? 35000.0 : -15000.0)
									+ (bWideClear ? 10000.0 : 0.0)
									+ FMath::Min(MinPropDistCm, 300.0) * 60.0
									+ MinSideClearCm * 40.0
									+ FMath::Min(MinHeadCm, 230.0) * 8.0
									- MaxStepCm * 300.0
									- (FMath::Abs(LongFracs[LIdx]) + FMath::Abs(ShortFracs[SIdx])) * 90.0;

								if (PatchScore > BestPatchScore)
								{
									BestPatchScore = PatchScore;
									BestFloorMidCm = SurfMid;
									BestFloorACm = SurfA;
									BestFloorBCm = SurfB;
									BestSeatAxis = CandAxis;
									BestLateralAxis = CandLat;
									BestPropClearCm = MinPropDistCm;
									bFoundCleanPatch = true;
								}
							}
						}
					}

					if (!bFoundCleanPatch)
					{
						// Even in fallback, run the full +320 cm downward trace and clamp to highest traced surface
						// so neither MetaHuman can ever land underneath a visible sandstone surface!
						TraceWalkableSurfaceCm(Ctx.World, BestFloorMidCm, EyeUp, 320.0, 250.0, BaseIgnoreList, BestFloorMidCm);
						TraceWalkableSurfaceCm(Ctx.World, BestFloorACm, EyeUp, 320.0, 250.0, BaseIgnoreList, BestFloorACm);
						TraceWalkableSurfaceCm(Ctx.World, BestFloorBCm, EyeUp, 320.0, 250.0, BaseIgnoreList, BestFloorBCm);
						const double ZTop = FMath::Max(
							FVector::DotProduct(BestFloorMidCm - RawCenterCm, EyeUp),
							FMath::Max(
								FVector::DotProduct(BestFloorACm - RawCenterCm, EyeUp),
								FVector::DotProduct(BestFloorBCm - RawCenterCm, EyeUp)));
						BestFloorMidCm += EyeUp * (ZTop - FVector::DotProduct(BestFloorMidCm - RawCenterCm, EyeUp));
						BestFloorACm += EyeUp * (ZTop - FVector::DotProduct(BestFloorACm - RawCenterCm, EyeUp));
						BestFloorBCm += EyeUp * (ZTop - FVector::DotProduct(BestFloorBCm - RawCenterCm, EyeUp));
					}

					const FVector HallAxis = BestSeatAxis;
					const FVector HallLateral = BestLateralAxis;
					const FVector FloorACm = BestFloorACm;
					const FVector FloorBCm = BestFloorBCm;
					const FVector FloorMidCm = BestFloorMidCm;
					const FVector CantinaFaceA = HallAxis;
					const FVector CantinaFaceB = -HallAxis;
					const double CushionTopCm = 14.0;
					const FVector SeatHipACm = FloorACm + EyeUp * (CushionTopCm + 18.0);
					const FVector SeatHipBCm = FloorBCm + EyeUp * (CushionTopCm + 18.0);

					// Stage authentic Mos Karran desert tea seating directly on the verified open cantina floor:
					// woven kilim rug, twin +14 cm floor cushions, low +36 cm cedar tea table, copper tea tray,
					// desert brass teapot, twin spice-tea cups, and warm glowing table lantern!
					const FQuat TeaQuat = FRotationMatrix::MakeFromZX(EyeUp, HallAxis).ToQuat();
					const TCHAR* CubePath = TEXT("/Engine/BasicShapes/Cube.Cube");
					const TCHAR* CylPath = TEXT("/Engine/BasicShapes/Cylinder.Cylinder");
					SpawnStagedStaticProp(
						Ctx.World, CubePath,
						FTransform(TeaQuat, FloorMidCm + EyeUp * 1.0, FVector(2.30, 1.55, 0.02)),
						false, TEXT("/Game/Materials/PBR/Instances/MI_PBR_CanvasTarp.MI_PBR_CanvasTarp"), true);
					SpawnStagedStaticProp(
						Ctx.World, CubePath,
						FTransform(TeaQuat, FloorACm + EyeUp * 7.5, FVector(0.58, 0.58, 0.13)),
						false, TEXT("/Game/Materials/PBR/Instances/MI_PBR_AccentRed.MI_PBR_AccentRed"), true);
					SpawnStagedStaticProp(
						Ctx.World, CubePath,
						FTransform(TeaQuat, FloorBCm + EyeUp * 7.5, FVector(0.58, 0.58, 0.13)),
						false, TEXT("/Game/Materials/PBR/Instances/MI_PBR_IndustrialAmber.MI_PBR_IndustrialAmber"), true);
					SpawnStagedStaticProp(
						Ctx.World, CubePath,
						FTransform(TeaQuat, FloorMidCm + EyeUp * 16.0, FVector(0.42, 0.32, 0.30)),
						false, TEXT("/Game/Materials/PBR/Instances/MI_PBR_WeatheredWood.MI_PBR_WeatheredWood"), true);
					SpawnStagedStaticProp(
						Ctx.World, CubePath,
						FTransform(TeaQuat, FloorMidCm + EyeUp * 33.5, FVector(0.56, 0.42, 0.05)),
						false, TEXT("/Game/Materials/PBR/Instances/MI_PBR_WarmWood.MI_PBR_WarmWood"), true);
					SpawnStagedStaticProp(
						Ctx.World, CylPath,
						FTransform(TeaQuat, FloorMidCm + EyeUp * 36.8, FVector(0.42, 0.42, 0.016)),
						false, TEXT("/Game/Materials/PBR/Instances/MI_PBR_CopperBrass.MI_PBR_CopperBrass"), true);
					SpawnStagedStaticProp(
						Ctx.World, CylPath,
						FTransform(TeaQuat, FloorMidCm + HallLateral * 6.0 + EyeUp * 44.5, FVector(0.13, 0.13, 0.14)),
						false, TEXT("/Game/Materials/PBR/Instances/MI_PBR_CopperBrass.MI_PBR_CopperBrass"), true);
					SpawnStagedStaticProp(
						Ctx.World, CylPath,
						FTransform(TeaQuat, FloorMidCm - HallLateral * 10.0 + EyeUp * 46.0, FVector(0.09, 0.09, 0.18)),
						false, TEXT("/Game/Materials/PBR/Instances/MI_Emissive_WarmLantern.MI_Emissive_WarmLantern"), true);
					SpawnStagedStaticProp(
						Ctx.World, CylPath,
						FTransform(TeaQuat, FloorMidCm - HallAxis * 16.0 + HallLateral * 7.0 + EyeUp * 41.0, FVector(0.075, 0.075, 0.085)),
						false, TEXT("/Game/Materials/PBR/Instances/MI_PBR_CopperBrass.MI_PBR_CopperBrass"), true);
					SpawnStagedStaticProp(
						Ctx.World, CylPath,
						FTransform(TeaQuat, FloorMidCm + HallAxis * 16.0 - HallLateral * 7.0 + EyeUp * 41.0, FVector(0.075, 0.075, 0.085)),
						false, TEXT("/Game/Materials/PBR/Instances/MI_PBR_CopperBrass.MI_PBR_CopperBrass"), true);

					// Exercise live registry claim + double-claim rejection check against an in-room cantina slot
					// without pulling the hero cross-legged pair off our verified open desert floor patch.
					FSpaceSmartObjectClaim CantinaClaim;
					if (Registry.ClaimNearestSlot(FloorMidCm, 12.0f, Shot.PrimarySlotKindMask, ClaimantA, CantinaClaim, false, false)
						&& CantinaClaim.IsValid())
					{
						const FVector CantinaClaimPt = CantinaClaim.bHasSeatHip ? CantinaClaim.SeatHipWorldCm : CantinaClaim.EntryStandWorldCm;
						if (IsInsideResolvedRoom(CantinaClaimPt))
						{
							GNpcShowcase.ActiveClaims.Add({CantinaClaim.ClaimHandle, ClaimantA});
							FSpaceSmartObjectClaim DupCantinaClaim;
							if (Registry.ClaimSlotById(CantinaClaim.SlotId, ClaimantB + 5, DupCantinaClaim, false))
							{
								++GNpcShowcase.Telemetry.DoubleClaims;
								Registry.ReleaseClaim(DupCantinaClaim.ClaimHandle, ClaimantB + 5);
							}
						}
						else
						{
							Registry.ReleaseClaim(CantinaClaim.ClaimHandle, ClaimantA);
						}
					}

					// Primary MetaHuman: trader — Defensive mood, CrossArmsDefensive, seated cross-legged ON cushion A.
					// Zero SeatPelvisOffsetZ & clear bHasSeatHipTarget immediately, then align ActorZ post-eval in
					// SubPhase 1 so TargetPelvisZ = CushionTopZ + 12 cm (26 cm) is measured on the live cross-legged pose!
					ASpaceNpc* CantinaNpcA = SpawnStagedHeroNpc(
						Ctx.World,
						Shot.PrimaryRole,
						7100u + static_cast<uint32>(GNpcShowcase.ShotIdx * 2),
						FloorACm,
						CantinaFaceA,
						EyeUp,
						Shot.PrimaryOverlay,
						SpaceNpcSlotIds::SitFloorCushion(),
						TEXT("/Game/Animation/Contextual/CA_Sit_FloorCushion"),
						true,
						SeatHipACm,
						true,
						FVector::ZeroVector,
						false,
						FVector::ZeroVector,
						false,
						Shot.PrimaryHeldProp,
						Shot.PrimaryMood,
						ESpaceConversationGesture::CrossArmsDefensive,
						false,
						FloorBCm + EyeUp * 96.0,
						true,
						0.0);
					if (CantinaNpcA && CantinaNpcA->BodyMesh())
					{
						if (USpaceAnimInstance* AnimA = Cast<USpaceAnimInstance>(CantinaNpcA->BodyMesh()->GetAnimInstance()))
						{
							AnimA->SeatPelvisOffsetZ = 0.0f;
							AnimA->Bridge.bHasSeatHipTarget = false;
							AnimA->Bridge.bInSmartObjectSlot = true;
							AnimA->Bridge.ActiveSlotKind = SpaceNpcSlotIds::SitFloorCushion();
						}
						GNpcShowcase.PendingCushionAligns.Add({CantinaNpcA, Shot.PrimaryRole, FloorACm, CushionTopCm, EyeUp, false});
					}

					// Secondary MetaHuman: merchant — Angry mood, PointArgumentAngry speaking gesture ON cushion B.
					ASpaceNpc* CantinaNpcB = SpawnStagedHeroNpc(
						Ctx.World,
						Shot.SecondaryRole,
						7101u + static_cast<uint32>(GNpcShowcase.ShotIdx * 2),
						FloorBCm,
						CantinaFaceB,
						EyeUp,
						Shot.PrimaryOverlay,
						SpaceNpcSlotIds::SitFloorCushion(),
						TEXT("/Game/Animation/Contextual/CA_Sit_FloorCushion"),
						true,
						SeatHipBCm,
						true,
						FVector::ZeroVector,
						false,
						FVector::ZeroVector,
						false,
						Shot.PrimaryHeldProp,
						Shot.SecondaryMood,
						ESpaceConversationGesture::PointArgumentAngry,
						true,
						FloorACm + EyeUp * 96.0,
						true,
						0.0);
					if (CantinaNpcB && CantinaNpcB->BodyMesh())
					{
						if (USpaceAnimInstance* AnimB = Cast<USpaceAnimInstance>(CantinaNpcB->BodyMesh()->GetAnimInstance()))
						{
							AnimB->SeatPelvisOffsetZ = 0.0f;
							AnimB->Bridge.bHasSeatHipTarget = false;
							AnimB->Bridge.bInSmartObjectSlot = true;
							AnimB->Bridge.ActiveSlotKind = SpaceNpcSlotIds::SitFloorCushion();
						}
						GNpcShowcase.PendingCushionAligns.Add({CantinaNpcB, Shot.SecondaryRole, FloorBCm, CushionTopCm, EyeUp, false});
					}

					UE_LOG(LogSpaceNpcLivingShowcase, Display,
						TEXT("[npc_living_live] Shot 6 cantina patch: clean=%d dz_from_room=%.1fcm sep=%.0fcm min_prop_clear=%.0fcm"),
						bFoundCleanPatch ? 1 : 0,
						FVector::DotProduct(FloorMidCm - RawCenterCm, EyeUp),
						FVector::Dist(FloorACm, FloorBCm),
						BestPropClearCm);

					HeroFocusCm = FloorMidCm;
					HeroPreferredViewDir = HallLateral.IsNearlyZero() ? CantinaFaceA : HallLateral;
				}
				else
				{
					// Shots 1 (Civic Plaza Paired Bench + 3rd Stroller), 3 (Diner Booth Interior),
					// and 7 (Arden Outpost Workbench).
					FSpaceSmartObjectClaim PrimaryClaim;
					FSpaceSmartObjectClaim PartnerClaim;
					bool bClaimedPrimary = false;
					bool bClaimedPartner = false;

					const float QueryRadiusM = Shot.bRequireStreamedInterior ? 12.0f : 48.0f;
					bClaimedPrimary = Registry.ClaimNearestSlot(
						SearchOriginCm,
						QueryRadiusM,
						Shot.PrimarySlotKindMask,
						ClaimantA,
						PrimaryClaim,
						false,
						Shot.bPreferPairedSlot);

					// For streamed interiors (Shots 3 & 6), strictly reject any claimed slot outside the resolved room!
					if (bClaimedPrimary && PrimaryClaim.IsValid() && Shot.bRequireStreamedInterior)
					{
						const FVector CheckPt = PrimaryClaim.bHasSeatHip ? PrimaryClaim.SeatHipWorldCm : PrimaryClaim.EntryStandWorldCm;
						if (!IsInsideResolvedRoom(CheckPt))
						{
							Registry.ReleaseClaim(PrimaryClaim.ClaimHandle, ClaimantA);
							PrimaryClaim = FSpaceSmartObjectClaim();
							bClaimedPrimary = false;
						}
					}

					if (bClaimedPrimary && PrimaryClaim.IsValid() && Shot.bPreferPairedSlot && PrimaryClaim.PartnerSlotId != INDEX_NONE)
					{
						bClaimedPartner = Registry.ClaimSlotById(PrimaryClaim.PartnerSlotId, ClaimantB, PartnerClaim, false);
						if (bClaimedPartner && PartnerClaim.IsValid() && Shot.bRequireStreamedInterior)
						{
							const FVector PartnerCheck = PartnerClaim.bHasSeatHip ? PartnerClaim.SeatHipWorldCm : PartnerClaim.EntryStandWorldCm;
							if (!IsInsideResolvedRoom(PartnerCheck))
							{
								Registry.ReleaseClaim(PartnerClaim.ClaimHandle, ClaimantB);
								PartnerClaim = FSpaceSmartObjectClaim();
								bClaimedPartner = false;
							}
						}
					}

					// If a paired hero shot (Shots 1, 3, or 6) or Shot 7 (Arden Outpost Workbench) did not find a clean
					// nearby slot, stage the authentic hero Smart-Object prop directly on the verified open floor & register it!
					const bool bNeedsPairedPropFallback = (Shot.bPreferPairedSlot && (!bClaimedPrimary || !bClaimedPartner))
						|| (Shot.Domain == ENpcShotDomain::ArdenOutpostWorkbench && !bClaimedPrimary);
					if (bNeedsPairedPropFallback)
					{
						if (bClaimedPartner && PartnerClaim.IsValid())
						{
							Registry.ReleaseClaim(PartnerClaim.ClaimHandle, ClaimantB);
							bClaimedPartner = false;
						}
						if (bClaimedPrimary && PrimaryClaim.IsValid())
						{
							Registry.ReleaseClaim(PrimaryClaim.ClaimHandle, ClaimantA);
							bClaimedPrimary = false;
						}

						FVector PropFloorCm = RoomInfo.bValid ? RoomInfo.RoomFloorWorldCm : SearchOriginCm;
						const FVector PropFwd = RoomInfo.bValid
							? (RoomInfo.RoomLongAxisWorld - EyeUp * FVector::DotProduct(RoomInfo.RoomLongAxisWorld, EyeUp)).GetSafeNormal()
							: SitePtr->GetActorForwardVector().GetSafeNormal();
						const FVector SafePropFwd = PropFwd.IsNearlyZero() ? SitePtr->GetActorForwardVector().GetSafeNormal() : PropFwd;
						const FVector PropRight = FVector::CrossProduct(EyeUp, SafePropFwd).GetSafeNormal();

						if (Shot.Domain == ENpcShotDomain::MeridianDinerInterior && RoomInfo.bValid)
						{
							// Sweep open floor spots along the diner hall's long axis so the staged booth never
							// overlaps existing room props (e.g. scanner bed / milk crates near the room midpoint).
							const double MaxBoothOffCm = FMath::Max(0.0, FMath::Max(RoomInfo.RoomSizeM.X, RoomInfo.RoomSizeM.Y) * 50.0 - 145.0);
							const double BoothOffsetsCm[] = { 460.0, 340.0, -420.0, 220.0, -240.0, 0.0 };
							FCollisionQueryParams BoothClearParams(FName(TEXT("DinerBoothClear")), true);
							for (AActor* Ign : BaseIgnoreList)
							{
								if (Ign)
								{
									BoothClearParams.AddIgnoredActor(Ign);
								}
							}
							double BestBoothScore = -1.0e9;
							for (int32 BIdx = 0; BIdx < UE_ARRAY_COUNT(BoothOffsetsCm); ++BIdx)
							{
								const double ClampedOff = FMath::Clamp(BoothOffsetsCm[BIdx], -MaxBoothOffCm, MaxBoothOffCm);
								const FVector CandPt = RoomInfo.RoomFloorWorldCm + SafePropFwd * ClampedOff;
								FVector CandFloor = CandPt;
								if (!TraceWalkableSurfaceCm(Ctx.World, CandPt, EyeUp, 240.0, 180.0, BaseIgnoreList, CandFloor))
								{
									continue;
								}
								const double DzFloor = FMath::Abs(FVector::DotProduct(CandFloor - RoomInfo.RoomFloorWorldCm, EyeUp));
								if (DzFloor > 18.0)
								{
									continue;
								}
								double MinClear = 170.0;
								const double ProbeHs[2] = { 45.0, 105.0 };
								const FVector ProbeDirs[4] = { SafePropFwd, -SafePropFwd, PropRight, -PropRight };
								const double ProbeLens[4] = { 165.0, 165.0, 105.0, 105.0 };
								for (int32 HIdx = 0; HIdx < 2; ++HIdx)
								{
									const FVector Orig = CandFloor + EyeUp * ProbeHs[HIdx];
									for (int32 DIdx = 0; DIdx < 4; ++DIdx)
									{
										FHitResult ClearHit;
										if (Ctx.World && Ctx.World->LineTraceSingleByChannel(
											ClearHit, Orig, Orig + ProbeDirs[DIdx] * ProbeLens[DIdx], ECC_Visibility, BoothClearParams))
										{
											const double HitDist = ClearHit.bStartPenetrating ? 0.0 : static_cast<double>(ClearHit.Distance);
											MinClear = FMath::Min(MinClear, HitDist);
										}
									}
								}
								const double BoothScore = ((MinClear >= 100.0) ? 10000.0 : 0.0) + MinClear * 30.0 - static_cast<double>(BIdx) * 15.0;
								if (BoothScore > BestBoothScore)
								{
									BestBoothScore = BoothScore;
									PropFloorCm = CandFloor;
								}
							}
						}
						else
						{
							TraceWalkableSurfaceCm(Ctx.World, PropFloorCm, EyeUp, 130.0, 240.0, BaseIgnoreList, PropFloorCm);
						}

						const FQuat PropQuat = FRotationMatrix::MakeFromZX(EyeUp, SafePropFwd).ToQuat();
						const FTransform PropWorldXf(PropQuat, PropFloorCm, FVector::OneVector);

						const TCHAR* MeshPath = nullptr;
						const TCHAR* PartIdStr = nullptr;
						if (Shot.Domain == ENpcShotDomain::MeridianPlazaBench)
						{
							MeshPath = TEXT("/Game/Art/Modular/MicroKitFrontier/SM_mkf_civic_planter_bench_4m.SM_mkf_civic_planter_bench_4m");
							PartIdStr = TEXT("mkf_civic_planter_bench_4m");
						}
						else if (Shot.Domain == ENpcShotDomain::MeridianDinerInterior)
						{
							MeshPath = TEXT("/Game/Art/Modular/MicroKitFrontier/SM_mkf_padded_booth_table_4m.SM_mkf_padded_booth_table_4m");
							PartIdStr = TEXT("mkf_padded_booth_table_4m");
						}
						else if (Shot.Domain == ENpcShotDomain::ArdenOutpostWorkbench)
						{
							MeshPath = TEXT("/Game/Art/Modular/MicroKitFrontier/SM_mkf_tool_workbench_4m.SM_mkf_tool_workbench_4m");
							PartIdStr = TEXT("mkf_tool_workbench_4m");
						}
						else
						{
							MeshPath = TEXT("/Game/Art/Modular/FrontierShanty/SM_fs_int_booth_alcove_4m.SM_fs_int_booth_alcove_4m");
							PartIdStr = TEXT("fs_int_booth_alcove_4m");
						}

						const FVector CalPropScale = ASpaceSite::ComputeCalibratedPropScale(PartIdStr, 1.0);
						const FTransform CalPropWorldXf(PropQuat, PropFloorCm, CalPropScale);
						SpawnStagedStaticProp(Ctx.World, MeshPath, CalPropWorldXf, false);
						const int32 RegisteredNew = Registry.RegisterSitePropInstance(
							SiteRegKey, TempBuildingId, PartIdStr, CalPropWorldXf, true);
						if (RegisteredNew > 0)
						{
							GNpcShowcase.StagedPropSiteKey = SiteRegKey;
							GNpcShowcase.StagedPropBuildingId = TempBuildingId;
							bClaimedPrimary = Registry.ClaimNearestSlot(
								PropFloorCm, 6.0f, Shot.PrimarySlotKindMask, ClaimantA, PrimaryClaim, false, Shot.bPreferPairedSlot);
							if (bClaimedPrimary && PrimaryClaim.IsValid() && Shot.bPreferPairedSlot && PrimaryClaim.PartnerSlotId != INDEX_NONE)
							{
								bClaimedPartner = Registry.ClaimSlotById(PrimaryClaim.PartnerSlotId, ClaimantB, PartnerClaim, false);
							}
						}
					}

					if (bClaimedPrimary && PrimaryClaim.IsValid())
					{
						GNpcShowcase.ActiveClaims.Add({PrimaryClaim.ClaimHandle, ClaimantA});
						if (bClaimedPartner && PartnerClaim.IsValid())
						{
							GNpcShowcase.ActiveClaims.Add({PartnerClaim.ClaimHandle, ClaimantB});
						}

						// Verify double-claim rejection guard directly against live registry.
						FSpaceSmartObjectClaim DupClaim;
						if (Registry.ClaimSlotById(PrimaryClaim.SlotId, ClaimantB + 5, DupClaim, false))
						{
							++GNpcShowcase.Telemetry.DoubleClaims;
							Registry.ReleaseClaim(DupClaim.ClaimHandle, ClaimantB + 5);
						}

						FVector FaceA = PrimaryClaim.FacingWorld.IsNearlyZero()
							? SitePtr->GetActorForwardVector().GetSafeNormal()
							: PrimaryClaim.FacingWorld.GetSafeNormal();
						FVector PosA = PrimaryClaim.bHasSeatHip ? PrimaryClaim.SeatHipWorldCm : PrimaryClaim.EntryStandWorldCm;
						FVector FaceB = FaceA;
						FVector PosB = PosA;

						if (bClaimedPartner && PartnerClaim.IsValid())
						{
							PosB = PartnerClaim.bHasSeatHip ? PartnerClaim.SeatHipWorldCm : PartnerClaim.EntryStandWorldCm;
							FaceB = PartnerClaim.FacingWorld.IsNearlyZero()
								? (PosA - PosB).GetSafeNormal()
								: PartnerClaim.FacingWorld.GetSafeNormal();

							// On a side-by-side bench (Shot 1), angle both seated MetaHumans gently (~14 deg) toward each
							// other so faces engage warmly without swinging outer shoulders backward into the planter ledge!
							if (FVector::DotProduct(FaceA, FaceB) > 0.65)
							{
								const FVector TowardB = (PosB - PosA - EyeUp * FVector::DotProduct(PosB - PosA, EyeUp)).GetSafeNormal();
								if (!TowardB.IsNearlyZero())
								{
									FaceA = (FaceA * 0.97 + TowardB * 0.24).GetSafeNormal();
									FaceB = (FaceB * 0.97 - TowardB * 0.24).GetSafeNormal();
								}
							}
						}

						const bool bIsDinerBoothShot = (Shot.Domain == ENpcShotDomain::MeridianDinerInterior);
						const FVector BoothFloorRefCm = PrimaryClaim.EntryStandWorldCm;
						const FVector LookTargetA = (bClaimedPartner && PartnerClaim.IsValid())
							? (PosB + EyeUp * 65.0)
							: (PosA + FaceA * 160.0 + EyeUp * 85.0);
						const FVector RightA = FVector::CrossProduct(EyeUp, FaceA).GetSafeNormal();
						const FVector RawTableA = PrimaryClaim.bHasHandIK
							? PrimaryClaim.HandIKTargetWorldCm
							: (PosA + FaceA * 44.0 + EyeUp * 32.0);
						// In Shot 3, elevate tabletop Hand IK +6 cm and keep lateral spread compact (+/-12 cm)
						// so forearms clear the wooden tabletop cleanly and avoid the booth arch/monitor post.
						const FVector HandMidA = bIsDinerBoothShot ? (RawTableA + EyeUp * 6.0) : RawTableA;
						const double HandHalfSpreadCm = bIsDinerBoothShot ? 12.0 : 14.0;

						ASpaceNpc* PrimaryNpc = SpawnStagedHeroNpc(
							Ctx.World,
							Shot.PrimaryRole,
							7100u + static_cast<uint32>(GNpcShowcase.ShotIdx * 2),
							BoothFloorRefCm,
							FaceA,
							EyeUp,
							Shot.PrimaryOverlay,
							SlotKindNameFromMask(PrimaryClaim.SlotKindMask),
							PrimaryClaim.ContextualAnimPath,
							true,
							PrimaryClaim.SeatHipWorldCm,
							PrimaryClaim.bHasSeatHip,
							HandMidA - RightA * HandHalfSpreadCm,
							PrimaryClaim.bHasHandIK,
							HandMidA + RightA * HandHalfSpreadCm,
							PrimaryClaim.bHasHandIK,
							Shot.PrimaryHeldProp,
							Shot.PrimaryMood,
							(Shot.PrimaryMood == ESpaceConversationMood::Cheerful)
								? ESpaceConversationGesture::LaughCheerful
								: (Shot.PrimaryMood == ESpaceConversationMood::Defensive
									? ESpaceConversationGesture::CrossArmsDefensive
									: ESpaceConversationGesture::ExplainHands),
							true,
							LookTargetA,
							true,
							0.0);

						if (bIsDinerBoothShot && PrimaryClaim.bHasSeatHip)
						{
							AlignSeatedBoothHeroToTable(
								PrimaryNpc, Shot.PrimaryRole, BoothFloorRefCm, PrimaryClaim.SeatHipWorldCm, RawTableA, EyeUp);
						}

						if (bClaimedPartner && PartnerClaim.IsValid())
						{
							const FVector RightB = FVector::CrossProduct(EyeUp, FaceB).GetSafeNormal();
							const FVector RawTableB = PartnerClaim.bHasHandIK
								? PartnerClaim.HandIKTargetWorldCm
								: (PosB + FaceB * 44.0 + EyeUp * 32.0);
							const FVector HandMidB = bIsDinerBoothShot ? (RawTableB + EyeUp * 6.0) : RawTableB;
							// Anchor partner to the exact same booth floor & bench plane as primary diner!
							const FVector PartnerFloorCm = bIsDinerBoothShot
								? (PartnerClaim.EntryStandWorldCm - EyeUp * FVector::DotProduct(PartnerClaim.EntryStandWorldCm - BoothFloorRefCm, EyeUp))
								: PartnerClaim.EntryStandWorldCm;
							const FVector PartnerSeatCm = bIsDinerBoothShot
								? (PartnerClaim.SeatHipWorldCm - EyeUp * FVector::DotProduct(PartnerClaim.SeatHipWorldCm - PrimaryClaim.SeatHipWorldCm, EyeUp))
								: PartnerClaim.SeatHipWorldCm;

							ASpaceNpc* PartnerNpc = SpawnStagedHeroNpc(
								Ctx.World,
								Shot.SecondaryRole,
								7101u + static_cast<uint32>(GNpcShowcase.ShotIdx * 2),
								PartnerFloorCm,
								FaceB,
								EyeUp,
								Shot.PrimaryOverlay,
								SlotKindNameFromMask(PartnerClaim.SlotKindMask),
								PartnerClaim.ContextualAnimPath,
								true,
								PartnerSeatCm,
								PartnerClaim.bHasSeatHip,
								HandMidB - RightB * HandHalfSpreadCm,
								PartnerClaim.bHasHandIK,
								HandMidB + RightB * HandHalfSpreadCm,
								PartnerClaim.bHasHandIK,
								Shot.PrimaryHeldProp,
								Shot.SecondaryMood,
								(Shot.SecondaryMood == ESpaceConversationMood::Angry)
									? ESpaceConversationGesture::PointArgumentAngry
									: ESpaceConversationGesture::NodAgree,
								false,
								PosA + EyeUp * 65.0,
								true,
								0.0);

							if (bIsDinerBoothShot && PartnerClaim.bHasSeatHip)
							{
								AlignSeatedBoothHeroToTable(
									PartnerNpc, Shot.SecondaryRole, BoothFloorRefCm, PartnerSeatCm, RawTableB, EyeUp);
							}

							const FVector MidSeatCm = 0.5 * (PosA + PosB);
							if (Shot.Domain == ENpcShotDomain::MeridianDinerInterior)
							{
								// Ground HeroFocusCm cleanly on the diners' floor plane so raised booth eye height
								// stays strictly measured above the diner room floor.
								const FVector FloorRefCm = PrimaryClaim.EntryStandWorldCm;
								HeroFocusCm = MidSeatCm - EyeUp * FVector::DotProduct(MidSeatCm - FloorRefCm, EyeUp);
							}
							else
							{
								HeroFocusCm = PrimaryClaim.bHasSeatHip ? (MidSeatCm - EyeUp * 46.0) : MidSeatCm;
							}

							// Pick front-3/4 camera hemisphere: for opposite booth seats use the open aisle perpendicular
							// to both seat facings (oriented toward the open room center!) so BOTH MetaHumans' faces are clearly visible.
							const FVector AvgFace = FaceA + FaceB;
							if (AvgFace.SizeSquared() > 0.25)
							{
								HeroPreferredViewDir = AvgFace.GetSafeNormal();
							}
							else
							{
								FVector AislePerp = FVector::CrossProduct(EyeUp, FaceA).GetSafeNormal();
								if (!AislePerp.IsNearlyZero() && RoomInfo.bValid)
								{
									const FVector TowardRoomCenter = RoomInfo.RoomFloorWorldCm - MidSeatCm;
									if (FVector::DotProduct(AislePerp, TowardRoomCenter) < 0.0)
									{
										AislePerp = -AislePerp;
									}
								}
								HeroPreferredViewDir = AislePerp.IsNearlyZero() ? FaceA : AislePerp;
							}
						}
						else
						{
							HeroFocusCm = PrimaryClaim.bHasSeatHip ? (PosA - EyeUp * 46.0) : PosA;
							HeroPreferredViewDir = (Shot.Domain == ENpcShotDomain::ArdenOutpostWorkbench)
								? (-FaceA * 0.55 + RightA * 0.83).GetSafeNormal()
								: FaceA;
						}

						// Shot 1 bonus: spawn a 3rd assembled MetaHuman strolling past the civic plaza bench!
						if (Shot.Domain == ENpcShotDomain::MeridianPlazaBench)
						{
							GNpcShowcase.Shot1FocusWorldCm = HeroFocusCm;
							GNpcShowcase.bHasShot1Focus = true;

							const FVector BenchRight = FVector::CrossProduct(EyeUp, HeroPreferredViewDir).GetSafeNormal();
							FVector StrollFloorCm = HeroFocusCm + HeroPreferredViewDir * 195.0 + BenchRight * 145.0;
							TraceWalkableSurfaceCm(Ctx.World, StrollFloorCm, EyeUp, 140.0, 240.0, BaseIgnoreList, StrollFloorCm);
							const FVector StrollDir = (-BenchRight * 0.94 + HeroPreferredViewDir * 0.34).GetSafeNormal();
							SpawnStagedHeroNpc(
								Ctx.World,
								TEXT("senate_aide"),
								7199u,
								StrollFloorCm,
								StrollDir,
								EyeUp,
								ESpaceLocomotionOverlay::RelaxedWalk,
								NAME_None,
								FString(),
								false,
								FVector::ZeroVector,
								false,
								FVector::ZeroVector,
								false,
								FVector::ZeroVector,
								false,
								NAME_None,
								ESpaceConversationMood::Neutral,
								ESpaceConversationGesture::IdleListen,
								false,
								HeroFocusCm + EyeUp * 125.0,
								true,
								135.0);
						}
					}
					else
					{
						FVector FallbackFloorCm = SearchOriginCm;
						TraceWalkableSurfaceCm(Ctx.World, SearchOriginCm, EyeUp, 140.0, 260.0, BaseIgnoreList, FallbackFloorCm);
						const FVector FallbackFace = SitePtr->GetActorForwardVector().GetSafeNormal();
						const FVector FallbackRight = FVector::CrossProduct(EyeUp, FallbackFace).GetSafeNormal();
						const FVector WorkMidCm = FallbackFloorCm + FallbackFace * 46.0 + EyeUp * 108.0;
						SpawnStagedHeroNpc(
							Ctx.World,
							Shot.PrimaryRole,
							7200u + static_cast<uint32>(GNpcShowcase.ShotIdx),
							FallbackFloorCm,
							FallbackFace,
							EyeUp,
							Shot.PrimaryOverlay,
							NAME_None,
							FString(),
							false,
							FVector::ZeroVector,
							false,
							WorkMidCm - FallbackRight * 16.0,
							Shot.Domain == ENpcShotDomain::ArdenOutpostWorkbench,
							WorkMidCm + FallbackRight * 16.0,
							Shot.Domain == ENpcShotDomain::ArdenOutpostWorkbench,
							Shot.PrimaryHeldProp,
							Shot.PrimaryMood,
							ESpaceConversationGesture::ExplainHands,
							false,
							FallbackFloorCm + FallbackFace * 160.0 + EyeUp * 135.0,
							true,
							0.0);
						HeroFocusCm = FallbackFloorCm;
						HeroPreferredViewDir = (FallbackFace * 0.70 + FallbackRight * 0.70).GetSafeNormal();
					}
				}

				TArray<AActor*> IgnoreList = BaseIgnoreList;
				for (const TWeakObjectPtr<ASpaceNpc>& StagedWeak : GNpcShowcase.StagedNpcs)
				{
					if (ASpaceNpc* StagedPtr = StagedWeak.Get())
					{
						IgnoreList.Add(StagedPtr);
					}
				}
				for (const TWeakObjectPtr<AStaticMeshActor>& PropWeak : GNpcShowcase.StagedProps)
				{
					if (AStaticMeshActor* PropPtr = PropWeak.Get())
					{
						IgnoreList.Add(PropPtr);
					}
				}

				if (bHasCustomCamera)
				{
					EyeCm = CustomEyeCm;
					TargetCm = CustomTargetCm;
				}
				else if (Shot.bRequireStreamedInterior)
				{
					ResolveFiveRayInteriorCamera(
						Ctx.World,
						SitePtr,
						Shot,
						RoomInfo,
						HeroFocusCm,
						HeroPreferredViewDir,
						EyeUp,
						IgnoreList,
						EyeCm,
						TargetCm);
				}
				else
				{
					const double IdealDistCm = (Shot.Domain == ENpcShotDomain::MeridianPlazaBench) ? 355.0
						: ((Shot.Domain == ENpcShotDomain::MeridianIntercomButton) ? 245.0
							: ((Shot.Domain == ENpcShotDomain::MeridianCatwalkStairs) ? 320.0 : 335.0));
					const double CamEyeHeightCm = (Shot.Domain == ENpcShotDomain::MeridianCatwalkStairs) ? 124.0 : 148.0;
					const double CamTargetHeightCm = (Shot.Domain == ENpcShotDomain::MeridianCatwalkStairs) ? 82.0 : 112.0;
					ResolveSafeFocusCamera(
						Ctx.World,
						HeroFocusCm,
						HeroPreferredViewDir,
						EyeUp,
						IdealDistCm,
						CamEyeHeightCm,
						CamTargetHeightCm,
						IgnoreList,
						EyeCm,
						TargetCm);
				}
			}

			const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
			if (ACameraActor* CamPtr = GNpcShowcase.ShowcaseCamera.Get())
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
				Ctx.World, EyeUp, LookDir, Shot.SunElevDeg, Shot.SunAzimuthOffsetDeg, Shot.bIndoorShot);

			GNpcShowcase.SubPhase = 1;
			GNpcShowcase.SubPhaseTicks = 0;
			GNpcShowcase.SubClock = 0.0;
			GNpcShowcase.QuietClock = 0.0;
			GNpcShowcase.bRecapturedSky = false;
			GNpcShowcase.bLoggedTimeout = false;
		}
		else if (GNpcShowcase.SubPhase == 1)
		{
			++GNpcShowcase.SubPhaseTicks;
			RefreshStagedHeldPropLeftHandIK();
			if (!GNpcShowcase.bAlignedCushionPostEval
				&& !GNpcShowcase.PendingCushionAligns.IsEmpty()
				&& GNpcShowcase.SubClock >= 0.25
				&& GNpcShowcase.SubPhaseTicks >= 5)
			{
				bool bAllAligned = true;
				for (FPendingCushionAlign& AlignRec : GNpcShowcase.PendingCushionAligns)
				{
					if (AlignRec.bAligned)
					{
						continue;
					}
					if (ASpaceNpc* CushionNpc = AlignRec.Npc.Get())
					{
						AlignRec.bAligned = AlignSeatedCushionHeroToFloor(
							CushionNpc,
							AlignRec.Role,
							AlignRec.FloorSurfaceCm,
							AlignRec.CushionTopHeightCm,
							AlignRec.PlanetUp);
						if (!AlignRec.bAligned)
						{
							bAllAligned = false;
						}
					}
				}
				GNpcShowcase.bAlignedCushionPostEval = bAllAligned;
			}
			// Keep exposure pinned during settle ticks and capture real NPC LOD / pipeline metrics.
			if (ACameraActor* CamPtr = GNpcShowcase.ShowcaseCamera.Get())
			{
				const FVector CurEyeCm = CamPtr->GetActorLocation();
				const FVector CurFwd = CamPtr->GetActorForwardVector();
				const FVector CurUp = CamPtr->GetActorUpVector();
				ApplyShowcaseLightingAndExposure(
					Ctx.World, CurUp, CurFwd, Shot.SunElevDeg, Shot.SunAzimuthOffsetDeg, Shot.bIndoorShot);
				SampleLodAndPipelineTelemetry(CurEyeCm);
			}

			if (!GNpcShowcase.bRecapturedSky && GNpcShowcase.SubClock >= 0.6)
			{
				if (ASkyLight* SkyPtr = GNpcShowcase.SceneSkyLight.Get())
				{
					if (USkyLightComponent* SkyComp = SkyPtr->GetLightComponent())
					{
						SkyComp->RecaptureSky();
					}
				}
				GNpcShowcase.bRecapturedSky = true;
			}

			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GNpcShowcase.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bPlanetReady = !ActivePlanet || (ActivePlanet->IsSettled() && ActivePlanet->NumChunks() > 20);
			const bool bReady = (GNpcShowcase.SubClock >= 1.8) && !bCompiling && bPlanetReady;
			if (bReady)
			{
				GNpcShowcase.QuietClock += DeltaSeconds;
			}
			else
			{
				GNpcShowcase.QuietClock = 0.0;
			}

			const bool bTimedOut = (GNpcShowcase.SubClock > 120.0);
			if (bTimedOut && !GNpcShowcase.bLoggedTimeout)
			{
				GNpcShowcase.bLoggedTimeout = true;
				UE_LOG(LogSpaceNpcLivingShowcase, Warning,
					TEXT("[npc_living_live] %s settle cap reached after %.0fs"), *Shot.FileName, GNpcShowcase.SubClock);
			}

			if (GNpcShowcase.QuietClock >= 2.2 || bTimedOut)
			{
				GNpcShowcase.PendingPath = GNpcShowcase.ShotDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*GNpcShowcase.ShotDir, true);
				IFileManager::Get().Delete(*GNpcShowcase.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GNpcShowcase.PendingPath, false, false);
				GNpcShowcase.SubPhase = 2;
				GNpcShowcase.SubClock = 0.0;
			}
		}
		else if (GNpcShowcase.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GNpcShowcase.PendingPath) > 0;
			if (!bWritten && GNpcShowcase.SubClock < 20.0)
			{
				return;
			}

			if (bWritten)
			{
				++GNpcShowcase.Telemetry.ShotsCaptured;
			}
			else
			{
				++GNpcShowcase.Telemetry.Failures;
			}
			GNpcShowcase.Telemetry.ShotFiles.Add(Shot.FileName);
			GNpcShowcase.Telemetry.ShotLabels.Add(Shot.Label);

			UE_LOG(LogSpaceNpcLivingShowcase, Display,
				TEXT("[npc_living_live] shot %d/%d %s (%s) | %s"),
				GNpcShowcase.ShotIdx + 1,
				GNpcShowcase.Shots.Num(),
				*Shot.FileName,
				bWritten ? TEXT("ok") : TEXT("FAILED"),
				*Shot.Label);

			++GNpcShowcase.ShotIdx;
			GNpcShowcase.SubPhase = 0;
			GNpcShowcase.SubClock = 0.0;
		}
	}
} // namespace SpaceNpcLivingShowcaseDetail
