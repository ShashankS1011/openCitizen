// A place laid out from building blocks, run by `python3 Tools/ue.py kit [site]`: one of the generator's places
// (Tools/sites/sitegen.py) is stood where the outpost is (-OutpostAs=), and this checks that the game can live in it:
// it is there and solid (the pad, the street and a floor indoors are stood on, a wall stops a line), it is peopled
// and its people can find their way about it, and takes the pictures the place's own file names, with how long each
// frame took.

#include "SpaceGameMode.h"

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/Engine.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "GroomAsset.h"
#include "GroomComponent.h"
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
#include "SpaceAnimGymShowcase.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceMetaHuman.h"
#include "SpacePlayerShowcase.h"
#include "SpaceWeatheringParityShowcase.h"
#include "SpaceWorldLifeShowcase.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"
#include "SpaceSite.h"
#include "SpaceSky.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceKit, Display, All);

namespace SpaceCityInteriorShowcaseDetail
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

	void Tick(FContext& Ctx, float DeltaSeconds);
}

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

	void Tick(FContext& Ctx, float DeltaSeconds);
}

namespace SpaceLiveCityShowcaseDetail
{
	enum class ECityMode : uint8
	{
		Meridian,
		MosKarran,
	};

	struct FContext
	{
		ECityMode Mode;
		UWorld* World;
		APlanetActor* TargetPlanet;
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
		FVector DefaultGroundCm;
		FVector DefaultUp;
		FVector DefaultNorth;
	};

	void Tick(FContext& Ctx, float DeltaSeconds);
}

namespace SpaceShipInteriorShowcaseDetail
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

	void Tick(FContext& Ctx, float DeltaSeconds);
}

namespace SpaceDiegeticShowcaseDetail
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

	void Tick(FContext& Ctx, float DeltaSeconds);
}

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

	void Tick(FContext& Ctx, float DeltaSeconds);
}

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

	void Tick(FContext& Ctx, float DeltaSeconds);
}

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

	void Tick(FContext& Ctx, float DeltaSeconds);
}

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

	void Tick(FContext& Ctx, float DeltaSeconds);
}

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

	void Tick(FContext& Ctx, float DeltaSeconds);
}

namespace SpaceKharisOutpostShowcaseDetail
{
	struct FContext
	{
		UWorld* World;
		APlanetActor* KharisPlanet;
		ACameraActor* Camera;
		ASpaceShip* Ship;
		ASpaceCharacter* Walker;
		ASkyLight* SkyLight;
		FSpaceFactions* Factions;
		const TArray<TObjectPtr<ASpaceSite>>& ExistingSites;
		const FString& ShotDir;
		planet::Vec3d& SunPlanetM;
		planet::Vec3d& ViewPlanetM;
		int32& TestFailures;
		bool& bShowcaseCameraActive;
		bool& bArdenPlacesPopulated;
		TArray<TObjectPtr<ASpaceSite>>& ArdenStreamedActors;
	};

	void Tick(FContext& Ctx, float DeltaSeconds);
}

void ASpaceGameMode::TickKitTest(const float DeltaSeconds)
{
	if (!Walker || !Ship || (TestPhase == 0 && !StandingReady(DeltaSeconds, TEXT("kit"))))
	{
		return;
	}
	TestClock += DeltaSeconds;
	const double T = TestClock;
	APlayerController* Player = GetWorld()->GetFirstPlayerController();
	const auto Check = [this](const bool bOk, const FString& What)
	{
		TestFailures += bOk ? 0 : 1;
		UE_LOG(LogSpaceKit, Display, TEXT("[kit] %s: %s"), *What, bOk ? TEXT("ok") : TEXT("FAILED"));
	};
	struct FView { FString Name; FVector Eye; FVector Target; double Lens = 35.0; };
	static TArray<FView> Views;
	static double FrameSum = 0.0;
	static int32 Frames = 0;
	FrameSum += FApp::GetDeltaTime();
	++Frames;
	const auto Three = [](const TSharedPtr<FJsonObject>& In, const TCHAR* Field, FVector& Out)
	{
		const TArray<TSharedPtr<FJsonValue>>* Values = nullptr;
		if (In.IsValid() && In->TryGetArrayField(Field, Values) && Values->Num() >= 3)
		{
			Out = FVector((*Values)[0]->AsNumber(), (*Values)[1]->AsNumber(), (*Values)[2]->AsNumber());
			return true;
		}
		return false;
	};

	if (TestPhase == 0)
	{
		FString Name = TEXT("outpost");
		FParse::Value(FCommandLine::Get(), TEXT("-OutpostAs="), Name);
		FString Text;
		TSharedPtr<FJsonObject> Report;
		const bool bRead = FFileHelper::LoadFileToString(Text, *(FPaths::ProjectContentDir() / TEXT("Places") / (Name + TEXT(".json"))))
			&& FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text), Report) && Report.IsValid();
		Check(bRead && Outpost && Report->HasField(TEXT("instances")), FString::Printf(TEXT("%s is laid out from blocks and stands where the outpost was"), *Name));
		if (!bRead || !Outpost)
		{
			TestPhase = 3;
			return;
		}
		const TArray<TSharedPtr<FJsonValue>>* Entries = nullptr;
		Views.Reset();
		if (Report->TryGetArrayField(TEXT("views"), Entries))
		{
			for (const TSharedPtr<FJsonValue>& Entry : *Entries)
			{
				FView View;
				const TSharedPtr<FJsonObject> Object = Entry->AsObject();
				if (Object.IsValid() && Object->TryGetStringField(TEXT("name"), View.Name) && Three(Object, TEXT("eye"), View.Eye) && Three(Object, TEXT("target"), View.Target))
				{
					Object->TryGetNumberField(TEXT("lens"), View.Lens);
					Views.Add(View);
				}
			}
		}
		// Solid: the pad under the ship, the street, the floor of the first building that can be gone into; and a wall stops a line.
		const FVector Up = Outpost->GetActorUpVector();
		const auto FloorUnder = [this, &Up](const FVector& PlaceM, double& OutOffCm)
		{
			const FVector At = Outpost->ToWorld(PlaceM);
			FHitResult Hit;
			FCollisionQueryParams Query(FName(TEXT("KitFloor")), true);
			Query.AddIgnoredActor(Ship);
			Query.AddIgnoredActor(Walker);
			const bool bHit = GetWorld()->LineTraceSingleByChannel(Hit, At + Up * 150.0, At - Up * 300.0, ECC_Visibility, Query);
			OutOffCm = bHit ? FVector::DotProduct(Hit.ImpactPoint - At, Up) : -999.0;
			return bHit && Hit.GetActor() == Outpost;
		};
		double Off = 0.0;
		// (At the first of a few places along it that nothing stands on: a table or a bed of green may be at any one.)
		bool bStreet = false;
		for (const FVector& Probe : {FVector(10.0, 0.0, 0.06), FVector(10.0, 3.2, 0.06), FVector(6.0, -3.2, 0.06), FVector(15.0, 3.2, 0.06), FVector(8.0, 1.6, 0.06)})
		{
			double Here = 0.0;
			const bool bFound = FloorUnder(Probe, Here);
			if (!bStreet || FMath::Abs(Here) < FMath::Abs(Off))
			{
				Off = Here;
			}
			bStreet = bStreet || bFound;
			if (bFound && FMath::Abs(Here) < 6.0)
			{
				break;
			}
		}
		Check(bStreet && FMath::Abs(Off) < 6.0, FString::Printf(TEXT("the street is paving that is stood on (%.1f cm from where the layout has it)"), Off));
		const TSharedPtr<FJsonObject>* Rooms = nullptr;
		int32 RoomsOk = 0, RoomsSeen = 0;
		if (Report->TryGetObjectField(TEXT("enterable"), Rooms))
		{
			for (const auto& Pair : (*Rooms)->Values)
			{
				const TSharedPtr<FJsonObject> Room = Pair.Value->AsObject();
				const TArray<TSharedPtr<FJsonValue>>* F = nullptr;
				const TArray<TSharedPtr<FJsonValue>>* R = nullptr;
				double FloorU = 0.0, CeilingU = 0.0;
				if (Room.IsValid() && Room->TryGetArrayField(TEXT("f"), F) && Room->TryGetArrayField(TEXT("r"), R) && Room->TryGetNumberField(TEXT("floor_u"), FloorU)
					&& Room->TryGetNumberField(TEXT("ceiling_u"), CeilingU))
				{
					++RoomsSeen;
					const FVector Middle(((*F)[0]->AsNumber() + (*F)[1]->AsNumber()) / 2.0 + 0.9, ((*R)[0]->AsNumber() + (*R)[1]->AsNumber()) / 2.0 + 0.9, FloorU);
					// A floor under, and a roof over.
					FHitResult Roof;
					FCollisionQueryParams Query(FName(TEXT("KitRoof")), true);
					// (Looked for at a few places about its middle: someone may be standing at any one of them, or a table.)
					bool bRoof = false;
					bool bFloor = false;
					for (const FVector& Aside : {FVector::ZeroVector, FVector(-1.8, 0.0, 0.0), FVector(0.0, -1.8, 0.0), FVector(-1.3, -1.3, 0.0), FVector(1.0, -2.0, 0.0)})
					{
						bFloor = bFloor || (FloorUnder(Middle + Aside, Off) && FMath::Abs(Off) < 8.0);
						bRoof = bRoof || (GetWorld()->LineTraceSingleByChannel(Roof, Outpost->ToWorld(Middle + Aside) + Up * 120.0, Outpost->ToWorld(Middle + Aside) + Up * 100.0 * (CeilingU + 2.0), ECC_Visibility, Query)
							&& Roof.GetActor() == Outpost);
					}
					RoomsOk += bFloor && bRoof ? 1 : 0;
					if (!bFloor || !bRoof)
					{
						UE_LOG(LogSpaceKit, Display, TEXT("[kit]   %s: %s, %s (probed about %.1f, %.1f; the floor at %.2f m, the ceiling at %.2f m)"), *Pair.Key, bFloor ? TEXT("a floor") : TEXT("NO FLOOR found"),
							bRoof ? TEXT("a roof") : TEXT("NO ROOF found"), Middle.X, Middle.Y, FloorU, CeilingU);
					}
				}
			}
		}
		Check(RoomsSeen > 0 && RoomsOk == RoomsSeen, FString::Printf(TEXT("%d of its %d buildings that can be gone into have a floor to stand on and a roof over it"), RoomsOk, RoomsSeen));
		Check(Outpost->Pads().Num() >= 1 && Ship->IsLanded(), FString::Printf(TEXT("%d landing pads, the ship stood on the first"), Outpost->Pads().Num()));
		int32 Reach = 0;
		for (int32 Index = 0; Index < Outpost->PeopleSpots().Num(); ++Index)
		{
			Reach += Outpost->SpotReachable(Index) ? 1 : 0;
		}
		Check(Outpost->Folk().Num() >= 8 && Reach * 10 >= Outpost->PeopleSpots().Num() * 7, FString::Printf(TEXT("%d people in it; %d of its %d places for them can be walked to across %d points of its floors"),
			Outpost->Folk().Num(), Reach, Outpost->PeopleSpots().Num(), Outpost->NavNodes().Num()));
		if (Player && Player->GetHUD())
		{
			Player->GetHUD()->bShowHUD = false;
		}
		++TestPhase;
		TestClock = 0.0;
		TestNote = 0;
		FrameSum = 0.0;
		Frames = 0;
	}
	else if (TestPhase == 1)
	{
		// Each view the place's file names: the camera put there, a few seconds for the picture to settle, then taken.
		if (TestNote >= Views.Num())
		{
			++TestPhase;
			return;
		}
		const FView& View = Views[TestNote];
		const FVector Eye = Outpost->ToWorld(View.Eye);
		Camera->SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Outpost->ToWorld(View.Target) - Eye, Outpost->GetActorUpVector()).Rotator());
		// (The file gives a lens for a 36 mm frame; the camera here wants the angle across.)
		Camera->GetCameraComponent()->SetFieldOfView(static_cast<float>(FMath::RadiansToDegrees(2.0 * FMath::Atan(18.0 / FMath::Max(View.Lens, 8.0)))));
		if (Player->GetViewTarget() != Camera)
		{
			Player->SetViewTarget(Camera);
		}
		if (T > 4.5)
		{
			const FString File = ShotDir / FString::Printf(TEXT("kit_%s.png"), *View.Name);
			IFileManager::Get().Delete(*File, false, true, true);
			FScreenshotRequest::RequestScreenshot(File, false, false);
			UE_LOG(LogSpaceKit, Display, TEXT("[kit] picture %s: %.1f ms a frame"), *View.Name, Frames > 0 ? FrameSum / Frames * 1000.0 : 0.0);
			++TestNote;
			TestClock = 0.0;
			FrameSum = 0.0;
			Frames = 0;
		}
	}
	else if (TestPhase == 2)
	{
		if (T > 1.0)
		{
			++TestPhase;
		}
	}
	else
	{
		if (Player && Player->GetHUD())
		{
			Player->GetHUD()->bShowHUD = true;
		}
		UE_LOG(LogSpaceKit, Display, TEXT("[kit] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceKit, Display, TEXT("[kit] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
	}
	Walker->Script = ASpaceCharacter::FCommands();
}

// --- Live Full-Alive Arden Biome Location Showcase (-PlanetArdenShowcase) -------------------

namespace SpaceArdenShowcaseDetail
{
	struct FShowcaseFillLight
	{
		FVector LocalPosM = FVector::ZeroVector;
		float Lumens = 220000.f;
		float RadiusCm = 2400.f;
		FLinearColor Color = FLinearColor(1.0f, 0.88f, 0.72f);
	};

	struct FShowcaseView
	{
		FString ShotName;      // e.g. "1_timberline_aerial"
		FVector EyeSiteM = FVector::ZeroVector;
		FVector TargetSiteM = FVector::ZeroVector;
		float FovDeg = 58.f;
		double SunElevDeg = 30.0;
		double SunAzimuthOffsetDeg = -115.0; // front-left 3/4 golden-hour daylight
		bool bGroundLevel = false;
		bool bInterior = false;
		TArray<FShowcaseFillLight> FillLights;
	};

	struct FShowcaseSitePlan
	{
		FString AssetId;
		FString ShortSlug;
		int32 ManifestIdx = -1;
		TArray<FShowcaseView> Views;
	};

	struct FShowcaseState
	{
		bool bInitialized = false;
		TArray<FShowcaseSitePlan> Plans;
		int32 PlanIdx = 0;
		int32 ViewIdx = 0;
		int32 SubPhase = 0; // 0 = setup site+view, 1 = settle planet+shaders, 2 = await file write
		double SubClock = 0.0;
		double QuietClock = 0.0;
		double FrameSum = 0.0;
		double GameSum = 0.0;
		double RenderSum = 0.0;
		double GpuSum = 0.0;
		int32 FrameCount = 0;
		bool bLoggedTimeout = false;
		bool bRecapturedSky = false;
		int32 ActiveManifestIdx = -1;
		int32 CamClearId = -1;
		TArray<TWeakObjectPtr<UPointLightComponent>> ActiveFillLights;
		FString PendingPath;
		int32 ShotsCaptured = 0;
	};

	static FShowcaseState GShowcase;

	static void ClearFillLights()
	{
		for (TWeakObjectPtr<UPointLightComponent>& WeakLight : GShowcase.ActiveFillLights)
		{
			if (UPointLightComponent* Comp = WeakLight.Get())
			{
				Comp->DestroyComponent();
			}
		}
		GShowcase.ActiveFillLights.Reset();
	}

	static void AddPresetViews(const int32 Ordinal, const FString& AssetId, FShowcaseSitePlan& Plan)
	{
		if (AssetId == TEXT("arden_loc_32"))
		{
			Plan.ShortSlug = TEXT("timberline");
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_aerial"), Ordinal, *Plan.ShortSlug),
				FVector(-245.0, -145.0, 95.0), FVector(10.0, 5.0, 8.0), 58.f, 20.0, -112.0, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_ground"), Ordinal, *Plan.ShortSlug),
				FVector(-156.0, -34.0, 5.2), FVector(-60.0, 12.0, 10.0), 56.f, 19.0, -118.0, true
			});
		}
		else if (AssetId == TEXT("arden_loc_25"))
		{
			Plan.ShortSlug = TEXT("halcyon");
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_aerial"), Ordinal, *Plan.ShortSlug),
				FVector(-165.0, -140.0, 78.0), FVector(0.0, 0.0, 8.0), 58.f, 20.0, -112.0, false, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_ground"), Ordinal, *Plan.ShortSlug),
				FVector(-76.0, -14.0, 4.6), FVector(-6.0, 4.0, 10.0), 56.f, 19.0, -116.0, true, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_hangar_inside"), Ordinal, *Plan.ShortSlug),
				FVector(4.5, 1.5, 4.2), FVector(30.0, 10.5, 4.4), 68.f, 22.0, -110.0, false, true
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_threshold"), Ordinal, *Plan.ShortSlug),
				FVector(10.2, 41.5, 1.85), FVector(22.0, 41.5, 1.75), 68.f, 22.0, -110.0, false, true
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_hq_bridge"), Ordinal, *Plan.ShortSlug),
				FVector(36.5, 37.3, 34.0), FVector(32.5, 33.5, 33.1), 68.f, 20.0, -112.0, false, true
			});
		}
		else if (AssetId == TEXT("arden_loc_45"))
		{
			Plan.ShortSlug = TEXT("deepvein");
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_aerial"), Ordinal, *Plan.ShortSlug),
				FVector(-275.0, -245.0, 155.0), FVector(5.0, 5.0, -52.0), 58.f, 22.0, -112.0, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_rim"), Ordinal, *Plan.ShortSlug),
				FVector(-166.0, -68.0, 24.0), FVector(32.0, 22.0, -68.0), 60.f, 21.0, -115.0, true
			});
			{
				// -8 m subsurface mine extraction drift (2-story oii_smelter_catwalk_hall_16m at (-68, 244.2, -8))
				FShowcaseView DriftView{
					FString::Printf(TEXT("%d_%s_mine_drift_inside"), Ordinal, *Plan.ShortSlug),
					FVector(-73.8, 240.2, -4.8), FVector(-62.5, 248.2, -6.0), 70.f, 22.0, -112.0, false, true
				};
				DriftView.FillLights.Add({FVector(-71.0, 241.8, -2.6), 260000.f, 2200.f, FLinearColor(1.0f, 0.78f, 0.48f)});
				DriftView.FillLights.Add({FVector(-65.0, 246.8, -2.6), 260000.f, 2200.f, FLinearColor(1.0f, 0.74f, 0.42f)});
				DriftView.FillLights.Add({FVector(-68.0, 244.2, -5.8), 180000.f, 1800.f, FLinearColor(0.76f, 0.90f, 1.0f)});
				Plan.Views.Add(MoveTemp(DriftView));
			}
		}
		else if (AssetId == TEXT("arden_loc_33"))
		{
			Plan.ShortSlug = TEXT("amberfield");
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_aerial"), Ordinal, *Plan.ShortSlug),
				FVector(-195.0, -145.0, 92.0), FVector(-20.0, 20.0, 12.0), 58.f, 24.0, -114.0, false, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_ground"), Ordinal, *Plan.ShortSlug),
				FVector(-130.0, 62.0, 6.2), FVector(-42.0, 114.0, 14.0), 58.f, 22.0, -116.0, true, false
			});
			{
				// 384 m^2 walkable oii_cargo_loading_bay_24m inside hollowed cg1_automated_container_vault_44m at (-42, 115, 0)
				// Frames ISO container lanes, overhead crane, Dock Master, 2F manifest balcony & 2-stop freight lift.
				FShowcaseView CargoView{
					FString::Printf(TEXT("%d_%s_cargo_dock_inside"), Ordinal, *Plan.ShortSlug),
					FVector(-40.2, 109.0, 2.7), FVector(-43.2, 121.2, 2.4), 70.f, 24.0, -112.0, false, true
				};
				CargoView.FillLights.Add({FVector(-42.0, 112.5, 5.8), 260000.f, 2400.f, FLinearColor(1.0f, 0.90f, 0.74f)});
				CargoView.FillLights.Add({FVector(-42.0, 119.5, 5.8), 260000.f, 2400.f, FLinearColor(0.94f, 0.96f, 1.0f)});
				CargoView.FillLights.Add({FVector(-46.5, 115.5, 5.0), 160000.f, 1800.f, FLinearColor(1.0f, 0.80f, 0.56f)});
				Plan.Views.Add(MoveTemp(CargoView));
			}
		}
		else if (AssetId == TEXT("arden_loc_47"))
		{
			Plan.ShortSlug = TEXT("highreach");
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_aerial"), Ordinal, *Plan.ShortSlug),
				FVector(-360.0, -340.0, 145.0), FVector(-80.0, -110.0, 18.0), 58.f, 24.0, -114.0, false, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_ground"), Ordinal, *Plan.ShortSlug),
				FVector(-128.0, -172.0, 6.5), FVector(-76.0, -248.0, 14.0), 58.f, 22.0, -116.0, true, false
			});
			{
				// 384 m^2 walkable oii_cargo_loading_bay_24m (yaw 180) inside hollowed cg1_automated_container_vault_44m at (-76, -251, 0)
				FShowcaseView CargoView{
					FString::Printf(TEXT("%d_%s_cargo_dock_inside"), Ordinal, *Plan.ShortSlug),
					FVector(-77.8, -245.0, 2.7), FVector(-74.8, -257.2, 2.4), 70.f, 24.0, -112.0, false, true
				};
				CargoView.FillLights.Add({FVector(-76.0, -248.5, 5.8), 260000.f, 2400.f, FLinearColor(1.0f, 0.90f, 0.74f)});
				CargoView.FillLights.Add({FVector(-76.0, -255.5, 5.8), 260000.f, 2400.f, FLinearColor(0.94f, 0.96f, 1.0f)});
				CargoView.FillLights.Add({FVector(-71.5, -251.5, 5.0), 160000.f, 1800.f, FLinearColor(1.0f, 0.80f, 0.56f)});
				Plan.Views.Add(MoveTemp(CargoView));
			}
		}
		else if (AssetId == TEXT("arden_loc_37"))
		{
			Plan.ShortSlug = TEXT("obsidian");
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_aerial"), Ordinal, *Plan.ShortSlug),
				FVector(-185.0, -165.0, 110.0), FVector(-20.0, 10.0, -12.0), 58.f, 23.0, -114.0, false, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_rim"), Ordinal, *Plan.ShortSlug),
				FVector(-128.0, -22.0, 15.0), FVector(-28.0, 0.0, -32.0), 60.f, 22.0, -115.0, true, false
			});
			{
				// -8 m subsurface extraction cavern (2-story oii_smelter_catwalk_hall_16m at (-52, 186.2, -8))
				FShowcaseView DriftView{
					FString::Printf(TEXT("%d_%s_mine_drift_inside"), Ordinal, *Plan.ShortSlug),
					FVector(-57.8, 182.2, -4.8), FVector(-46.5, 190.2, -6.0), 70.f, 22.0, -112.0, false, true
				};
				DriftView.FillLights.Add({FVector(-55.0, 183.8, -2.6), 260000.f, 2200.f, FLinearColor(1.0f, 0.78f, 0.48f)});
				DriftView.FillLights.Add({FVector(-49.0, 188.8, -2.6), 260000.f, 2200.f, FLinearColor(1.0f, 0.74f, 0.42f)});
				DriftView.FillLights.Add({FVector(-52.0, 186.2, -5.8), 180000.f, 1800.f, FLinearColor(0.76f, 0.90f, 1.0f)});
				Plan.Views.Add(MoveTemp(DriftView));
			}
			{
				// -8 m heavy mine elevator cage at (-52, 169.2, -8) looking straight down the extraction drift into the cavern
				FShowcaseView CageView{
					FString::Printf(TEXT("%d_%s_mine_cage_drift"), Ordinal, *Plan.ShortSlug),
					FVector(-52.0, 171.2, -6.15), FVector(-52.0, 191.0, -6.0), 68.f, 22.0, -112.0, false, true
				};
				CageView.FillLights.Add({FVector(-52.0, 170.5, -5.2), 160000.f, 1400.f, FLinearColor(1.0f, 0.88f, 0.68f)});
				CageView.FillLights.Add({FVector(-52.0, 176.2, -5.0), 220000.f, 1800.f, FLinearColor(1.0f, 0.78f, 0.48f)});
				CageView.FillLights.Add({FVector(-52.0, 185.0, -3.0), 280000.f, 2400.f, FLinearColor(1.0f, 0.74f, 0.44f)});
				Plan.Views.Add(MoveTemp(CageView));
			}
		}
		else if (AssetId == TEXT("arden_loc_43"))
		{
			Plan.ShortSlug = TEXT("vanguard");
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_aerial"), Ordinal, *Plan.ShortSlug),
				FVector(-265.0, -395.0, 182.0), FVector(0.0, -32.0, 18.0), 60.f, 20.0, -112.0, false, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_ground"), Ordinal, *Plan.ShortSlug),
				FVector(-52.0, -108.0, 9.0), FVector(8.0, 58.0, 44.0), 56.f, 19.0, -116.0, true, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_capital_pad"), Ordinal, *Plan.ShortSlug),
				FVector(-96.0, -238.0, 18.0), FVector(8.0, -108.0, 26.0), 58.f, 20.0, -114.0, false, false
			});
		}
		else if (AssetId == TEXT("arden_loc_42"))
		{
			Plan.ShortSlug = TEXT("cascade");
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_aerial"), Ordinal, *Plan.ShortSlug),
				FVector(-245.0, -175.0, 96.0), FVector(-10.0, 10.0, 14.0), 58.f, 27.0, -115.0, false, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_ground"), Ordinal, *Plan.ShortSlug),
				FVector(-170.0, -124.0, 5.8), FVector(-80.0, -24.0, 16.0), 58.f, 25.0, -115.0, true, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_smelter_inside"), Ordinal, *Plan.ShortSlug),
				FVector(148.0, -126.5, 9.6), FVector(166.5, -116.5, 6.2), 70.f, 24.0, -112.0, false, true
			});
		}
		else
		{
			Plan.ShortSlug = AssetId;
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_aerial"), Ordinal, *Plan.ShortSlug),
				FVector(-140.0, -95.0, 68.0), FVector(0.0, 0.0, 8.0), 58.f, 26.0, -115.0, false
			});
			Plan.Views.Add({
				FString::Printf(TEXT("%d_%s_ground"), Ordinal, *Plan.ShortSlug),
				FVector(-85.0, -38.0, 5.0), FVector(0.0, 0.0, 10.0), 56.f, 24.0, -115.0, true
			});
		}
	}
}

void ASpaceGameMode::TickArdenShowcase(const float DeltaSeconds)
{
	using namespace SpaceArdenShowcaseDetail;
	if (!Planet || !Camera || !Ship)
	{
		return;
	}
	const bool bWantCityInt = FParse::Param(FCommandLine::Get(), TEXT("PlanetCityInteriorShowcase"));
	const bool bWantMeridianLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetMeridianLiveShowcase"));
	const bool bWantMosKarranLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetMosKarranLiveShowcase"));
	const bool bWantShipInt = FParse::Param(FCommandLine::Get(), TEXT("PlanetShipInteriorShowcase"));
	const bool bWantKharisOutposts = FParse::Param(FCommandLine::Get(), TEXT("PlanetKharisOutpostShowcase"));
	const bool bWantDiegeticUi = FParse::Param(FCommandLine::Get(), TEXT("PlanetDiegeticScreenShowcase"));
	const bool bWantLightingLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetLightingShowcase"));
	const bool bWantNpcLiving = FParse::Param(FCommandLine::Get(), TEXT("PlanetNpcLivingShowcase"));
	const bool bWantCombatLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetCombatShowcase"));
	const bool bWantShipSysLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetShipSystemsShowcase"));
	const bool bWantSpaceOpsLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetSpaceOpsShowcase"));
	if (bWantCityInt || bWantMeridianLive || bWantMosKarranLive || bWantShipInt || bWantKharisOutposts || bWantDiegeticUi || bWantLightingLive || bWantNpcLiving || bWantCombatLive || bWantShipSysLive || bWantSpaceOpsLive)
	{
		if (bWantSpaceOpsLive)
		{
			bArdenShowcaseCameraActive = true;
			static SpaceSpaceOpsShowcaseDetail::FContext SpaceOpsCtx;
			SpaceOpsCtx.World = GetWorld();
			SpaceOpsCtx.PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
			if (!SpaceOpsCtx.ActiveSite)
			{
				SpaceOpsCtx.ActiveSite = Outpost.Get();
			}
			if (!SpaceOpsCtx.ActiveShip)
			{
				SpaceOpsCtx.ActiveShip = Ship.Get();
			}
			SpaceSpaceOpsShowcaseDetail::Tick(SpaceOpsCtx, DeltaSeconds);
			return;
		}
		if (bWantShipSysLive)
		{
			bArdenShowcaseCameraActive = true;
			static SpaceShipSystemsShowcaseDetail::FContext ShipSysCtx;
			ShipSysCtx.World = GetWorld();
			ShipSysCtx.PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
			if (!ShipSysCtx.ActiveSite)
			{
				ShipSysCtx.ActiveSite = Outpost.Get();
			}
			if (!ShipSysCtx.ActiveShip)
			{
				ShipSysCtx.ActiveShip = Ship.Get();
			}
			SpaceShipSystemsShowcaseDetail::Tick(ShipSysCtx, DeltaSeconds);
			return;
		}
		if (bWantCombatLive)
		{
			bArdenShowcaseCameraActive = true;
			static SpaceCombatShowcaseDetail::FContext CombatCtx;
			CombatCtx.World = GetWorld();
			CombatCtx.PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
			if (!CombatCtx.ActiveSite)
			{
				CombatCtx.ActiveSite = Outpost.Get();
			}
			if (!CombatCtx.ActiveShip)
			{
				CombatCtx.ActiveShip = Ship.Get();
			}
			SpaceCombatShowcaseDetail::Tick(CombatCtx, DeltaSeconds);
			return;
		}
		if (bWantNpcLiving)
		{
			bArdenShowcaseCameraActive = true;
			static SpaceNpcLivingShowcaseDetail::FContext NpcLivingCtx;
			NpcLivingCtx.World = GetWorld();
			NpcLivingCtx.PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
			if (!NpcLivingCtx.ActiveSite)
			{
				NpcLivingCtx.ActiveSite = Outpost.Get();
			}
			if (!NpcLivingCtx.ActiveShip)
			{
				NpcLivingCtx.ActiveShip = Ship.Get();
			}
			SpaceNpcLivingShowcaseDetail::Tick(NpcLivingCtx, DeltaSeconds);
			return;
		}
		if (bWantKharisOutposts)
		{
			APlanetActor* KharisWorld = LandableWorlds.FindRef(FSpaceSystem::Kharis).Get();
			SpaceKharisOutpostShowcaseDetail::FContext Ctx{
				GetWorld(), KharisWorld, Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				&Factions, HelionExtraSites,
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bArdenShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors
			};
			SpaceKharisOutpostShowcaseDetail::Tick(Ctx, DeltaSeconds);
			return;
		}
		FVector AnchorGroundCm = FVector::ZeroVector;
		FVector AnchorUp = FVector::UpVector;
		FVector AnchorNorth = FVector::ForwardVector;
		int32 AnchorIdx = INDEX_NONE;
		for (int32 i = 0; i < ArdenManifestSites.Num(); ++i)
		{
			if (ArdenManifestSites[i].AssetId.Equals(TEXT("arden_loc_25"), ESearchCase::IgnoreCase))
			{
				AnchorIdx = i;
				break;
			}
		}
		if (AnchorIdx != INDEX_NONE)
		{
			const FArdenStreamedSite& AnchorEntry = ArdenManifestSites[AnchorIdx];
			const double Radius = Planet->Terrain().radiusM();
			AnchorGroundCm = PlanetUnreal::Position(AnchorEntry.GroundDir * (Radius + AnchorEntry.HeightM));
			const planet::Vec3d Pole = FMath::Abs(AnchorEntry.GroundDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
			const planet::Vec3d North = planet::cross(AnchorEntry.GroundDir, planet::normalized(planet::cross(Pole, AnchorEntry.GroundDir)));
			AnchorUp = PlanetUnreal::Direction(AnchorEntry.GroundDir).GetSafeNormal();
			AnchorNorth = PlanetUnreal::Direction(North).GetSafeNormal();
		}
		else if (Outpost)
		{
			AnchorGroundCm = Outpost->GetActorLocation();
			AnchorUp = Outpost->GetActorUpVector().GetSafeNormal();
			AnchorNorth = Outpost->GetActorForwardVector().GetSafeNormal();
		}
		else
		{
			AnchorGroundCm = Planet->GroundUnder(Camera->GetActorLocation());
			AnchorUp = Planet->UpAt(AnchorGroundCm).GetSafeNormal();
			AnchorNorth = FVector::CrossProduct(AnchorUp, FMath::Abs(AnchorUp.Z) < 0.99 ? FVector::UpVector : FVector::RightVector).GetSafeNormal();
		}
		if (bWantCityInt)
		{
			SpaceCityInteriorShowcaseDetail::FContext Ctx{
				GetWorld(), Planet.Get(), Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bArdenShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceCityInteriorShowcaseDetail::Tick(Ctx, DeltaSeconds);
		}
		else if (bWantShipInt)
		{
			SpaceShipInteriorShowcaseDetail::FContext Ctx{
				GetWorld(), Planet.Get(), Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bArdenShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceShipInteriorShowcaseDetail::Tick(Ctx, DeltaSeconds);
		}
		else if (bWantDiegeticUi)
		{
			SpaceDiegeticShowcaseDetail::FContext Ctx{
				GetWorld(), Planet.Get(), Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bArdenShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceDiegeticShowcaseDetail::Tick(Ctx, DeltaSeconds);
		}
		else if (bWantLightingLive)
		{
			APlanetActor* KharisWorld = LandableWorlds.FindRef(FSpaceSystem::Kharis).Get();
			SpaceLightingShowcaseDetail::FContext Ctx{
				GetWorld(), Planet.Get(), KharisWorld, Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bArdenShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceLightingShowcaseDetail::Tick(Ctx, DeltaSeconds);
		}
		else
		{
			APlanetActor* TargetWorld = bWantMosKarranLive
				? (LandableWorlds.FindRef(FSpaceSystem::Kharis).Get() ? LandableWorlds.FindRef(FSpaceSystem::Kharis).Get() : Planet.Get())
				: Planet.Get();
			SpaceLiveCityShowcaseDetail::FContext Ctx{
				bWantMosKarranLive ? SpaceLiveCityShowcaseDetail::ECityMode::MosKarran : SpaceLiveCityShowcaseDetail::ECityMode::Meridian,
				GetWorld(), TargetWorld, Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bArdenShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceLiveCityShowcaseDetail::Tick(Ctx, DeltaSeconds);
		}
		return;
	}
	if (Walker)
	{
		Walker->Script = ASpaceCharacter::FCommands();
	}

	APlayerController* PC = GetWorld()->GetFirstPlayerController();

	if (!GShowcase.bInitialized)
	{
		GShowcase = FShowcaseState();
		GShowcase.bInitialized = true;
		bArdenShowcaseCameraActive = true;
		bArdenPlacesPopulated = true;

		if (PC && PC->GetHUD())
		{
			PC->GetHUD()->bShowHUD = false;
		}
		if (Walker)
		{
			Walker->SetActorHiddenInGame(true);
		}

		// Parse optional -ShowcaseSites=arden_loc_37,arden_loc_42,... or default to 4 diverse Arden biomes.
		TArray<FString> RequestedIds;
		FString SitesArg;
		if (FParse::Value(FCommandLine::Get(), TEXT("-ShowcaseSites="), SitesArg) && !SitesArg.IsEmpty())
		{
			SitesArg.ParseIntoArray(RequestedIds, TEXT(","), true);
		}
		if (RequestedIds.IsEmpty())
		{
			RequestedIds = {
				TEXT("arden_loc_32"), // Timberline Cross (forest_valley regional starport town)
				TEXT("arden_loc_25"), // Fort Halcyon (highland_ridge military garrison: flush threshold, hangar & HQ bridge)
				TEXT("arden_loc_42"), // Cascade Alloy Refinery (864 m^2 monumental smelter hall & cargo port)
				TEXT("arden_loc_45"), // Deepvein Gorge (river_gorge 9-tier -144m open-pit megamine)
				TEXT("arden_loc_43"), // Citadel Vanguard (highland_ridge military superbase & Sherman Citadel)
			};
		}

		int32 Ordinal = 0;
		for (FString RawId : RequestedIds)
		{
			RawId.TrimStartAndEndInline();
			int32 FoundIdx = INDEX_NONE;
			for (int32 i = 0; i < ArdenManifestSites.Num(); ++i)
			{
				if (ArdenManifestSites[i].AssetId.Equals(RawId, ESearchCase::IgnoreCase))
				{
					FoundIdx = i;
					break;
				}
			}
			if (FoundIdx == INDEX_NONE)
			{
				UE_LOG(LogSpaceKit, Warning, TEXT("[arden_showcase] requested site %s not found in arden_world_manifest.json"), *RawId);
				++TestFailures;
				continue;
			}
			++Ordinal;
			FShowcaseSitePlan Plan;
			Plan.AssetId = ArdenManifestSites[FoundIdx].AssetId;
			Plan.ManifestIdx = FoundIdx;
			AddPresetViews(Ordinal, Plan.AssetId, Plan);
			GShowcase.Plans.Add(MoveTemp(Plan));
		}

		UE_LOG(LogSpaceKit, Display, TEXT("[arden_showcase] starting live UE 5.8 showcase across %d real biome-placed Arden locations (%d total manifest sites)"),
			GShowcase.Plans.Num(), ArdenManifestSites.Num());

		if (GShowcase.Plans.IsEmpty())
		{
			UE_LOG(LogSpaceKit, Error, TEXT("[arden_showcase] no showcase sites resolved: FAILED"));
			UE_LOG(LogSpaceKit, Display, TEXT("[arden_showcase] done"));
			FPlatformMisc::RequestExitWithStatus(true, 1);
			return;
		}
	}

	auto ClearCameraHole = [this]()
	{
		if (GShowcase.CamClearId >= 0 && Planet)
		{
			Planet->RemoveClearing(GShowcase.CamClearId);
			GShowcase.CamClearId = -1;
		}
	};

	auto CleanupActiveSite = [this]()
	{
		ClearFillLights();
		if (GShowcase.ActiveManifestIdx >= 0 && GShowcase.ActiveManifestIdx < ArdenManifestSites.Num())
		{
			FArdenStreamedSite& Prev = ArdenManifestSites[GShowcase.ActiveManifestIdx];
			if (Prev.Actor.IsValid())
			{
				ArdenStreamedActors.Remove(Prev.Actor.Get());
				Prev.Actor->Destroy();
				Prev.Actor.Reset();
			}
		}
		GShowcase.ActiveManifestIdx = -1;
	};

	// Finished all planned sites?
	if (GShowcase.PlanIdx >= GShowcase.Plans.Num())
	{
		ClearCameraHole();
		CleanupActiveSite();
		bArdenShowcaseCameraActive = false;
		if (PC && PC->GetHUD())
		{
			PC->GetHUD()->bShowHUD = true;
		}
		UE_LOG(LogSpaceKit, Display, TEXT("[arden_showcase] captured %d live full-alive screenshots | %s"),
			GShowcase.ShotsCaptured, TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceKit, Display, TEXT("[arden_showcase] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
		return;
	}

	const FShowcaseSitePlan& Plan = GShowcase.Plans[GShowcase.PlanIdx];
	if (GShowcase.ViewIdx >= Plan.Views.Num())
	{
		ClearCameraHole();
		CleanupActiveSite();
		++GShowcase.PlanIdx;
		GShowcase.ViewIdx = 0;
		GShowcase.SubPhase = 0;
		return;
	}

	FArdenStreamedSite& Entry = ArdenManifestSites[Plan.ManifestIdx];
	const FShowcaseView& View = Plan.Views[GShowcase.ViewIdx];
	GShowcase.SubClock += DeltaSeconds;

	if (GShowcase.SubPhase == 0)
	{
		ClearCameraHole();
		ClearFillLights();

		// Ensure the current real Arden manifest location is spawned at its authentic biome coordinate,
		// with per-footprint foliage clearings registered BEFORE planet terrain/trees settle around it.
		if (!Entry.Actor.IsValid())
		{
			const double Radius = Planet->Terrain().radiusM();
			const FVector SitePosCm = PlanetUnreal::Position(Entry.GroundDir * (Radius + Entry.HeightM));
			const planet::Vec3d Pole = FMath::Abs(Entry.GroundDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
			const planet::Vec3d North = planet::cross(Entry.GroundDir, planet::normalized(planet::cross(Pole, Entry.GroundDir)));
			ASpaceSite* Spawned = GetWorld()->SpawnActor<ASpaceSite>(
				SitePosCm,
				FRotationMatrix::MakeFromZX(PlanetUnreal::Direction(Entry.GroundDir), PlanetUnreal::Direction(North)).Rotator());
			if (!Spawned || !Spawned->Build(Entry.AssetId, Entry.PlaceIndex, Entry.Title.ToUpper()))
			{
				UE_LOG(LogSpaceKit, Error, TEXT("[arden_showcase] failed spawning site %s (%s): FAILED"), *Entry.Title, *Entry.AssetId);
				if (Spawned)
				{
					Spawned->Destroy();
				}
				++TestFailures;
				++GShowcase.PlanIdx;
				GShowcase.ViewIdx = 0;
				return;
			}
			Spawned->RegisterPlanetClearings(Planet);
			Spawned->Populate(Entry.PeopleSeed, &Factions);
			Entry.Actor = Spawned;
			ArdenStreamedActors.Add(Spawned);
			GShowcase.ActiveManifestIdx = Plan.ManifestIdx;
			GShowcase.bRecapturedSky = false;

			if (!Entry.bPadsRegistered)
			{
				for (const ASpaceShip::FPad& Pad : Spawned->Pads())
				{
					Ship->AddPad(Pad);
				}
				Entry.bPadsRegistered = true;
			}

			// Land the player's Wyvern hero ship cleanly on the site's primary tarmac pad for scale & authenticity.
			if (!Spawned->Pads().IsEmpty())
			{
				const int32 PadIdx = (Entry.AssetId == TEXT("arden_loc_39") && Spawned->Pads().Num() > 2) ? 2 : 0;
				Ship->SetActorHiddenInGame(false);
				Ship->ParkOnPad(Planet, Spawned->Pads()[PadIdx]);
			}

			UE_LOG(LogSpaceKit, Display, TEXT("[arden_showcase] site %d/%d: %s (%s, biome=%s, elev=%.0f m, pads=%d, folk=%d)"),
				GShowcase.PlanIdx + 1, GShowcase.Plans.Num(), *Entry.Title, *Entry.AssetId,
				*Entry.BiomeTarget, Entry.HeightM, Spawned->Pads().Num(), Spawned->Folk().Num());
		}

		ASpaceSite* Site = Entry.Actor.Get();
		// Attach optional daylight-calibrated interior fill lights for enclosed halls & -8 m mine drifts.
		if (!View.FillLights.IsEmpty() && Site && Site->GetRootComponent())
		{
			for (const FShowcaseFillLight& LSpec : View.FillLights)
			{
				UPointLightComponent* LightComp = NewObject<UPointLightComponent>(Site);
				if (LightComp)
				{
					LightComp->SetupAttachment(Site->GetRootComponent());
					LightComp->SetMobility(EComponentMobility::Movable);
					LightComp->SetRelativeLocation(ASpaceSite::SiteLocalCm(LSpec.LocalPosM, true));
					LightComp->SetIntensityUnits(ELightUnits::Lumens);
					LightComp->SetIntensity(LSpec.Lumens);
					LightComp->SetLightColor(LSpec.Color);
					LightComp->SetAttenuationRadius(LSpec.RadiusCm);
					LightComp->SetSourceRadius(65.f);
					LightComp->SetCastShadows(false);
					LightComp->RegisterComponent();
					GShowcase.ActiveFillLights.Add(LightComp);
				}
			}
		}

		FVector EyeCm = Site->ToWorld(View.EyeSiteM);
		const FVector TargetCm = Site->ToWorld(View.TargetSiteM);

		// Keep exterior cameras safely above real terrain (skip for deliberate interior rooms!).
		const FVector EyeGroundCm = Planet->GroundUnder(EyeCm);
		const FVector EyeUp = Planet->UpAt(EyeCm);
		if (!View.bInterior)
		{
			const double MinAboveCm = View.bGroundLevel ? 280.0 : 1800.0;
			const double CurAboveCm = FVector::DotProduct(EyeCm - EyeGroundCm, EyeUp);
			if (CurAboveCm < MinAboveCm)
			{
				EyeCm = EyeGroundCm + EyeUp * MinAboveCm;
			}
		}

		// For ground-level exterior shots, keep a tiny 4.5 m tree/rock lens clearance right around the camera
		// so a stray conifer branch never blocks the lens while meadow grass & surrounding trees stay lush.
		if (View.bGroundLevel && !View.bInterior)
		{
			const FTransform CamFrame(FRotationMatrix::MakeFromZX(EyeUp, (TargetCm - EyeCm).GetSafeNormal()).Rotator(), EyeCm);
			GShowcase.CamClearId = Planet->AddClearing(CamFrame, FBox(FVector(-450.0, -450.0, -600.0), FVector(450.0, 450.0, 1400.0)), true);
		}

		const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
		Camera->SetActorLocationAndRotation(EyeCm, FRotationMatrix::MakeFromXZ(LookDir, EyeUp).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(View.FovDeg);
		if (PC && PC->GetViewTarget() != Camera)
		{
			PC->SetViewTarget(Camera);
		}

		// Golden-hour 3/4 daylight sun tailored to this site's horizon and camera heading.
		const auto ToPlanetDir = [](const FVector& V)
		{
			return planet::normalized(planet::Vec3d(V.X, -V.Y, V.Z));
		};
		const planet::Vec3d UpPlanet = ToPlanetDir(EyeUp);
		const planet::Vec3d LookPlanet = ToPlanetDir(LookDir);
		planet::Vec3d LookFlat = LookPlanet - UpPlanet * planet::dot(LookPlanet, UpPlanet);
		if (planet::length(LookFlat) < 1e-4)
		{
			LookFlat = ToPlanetDir(Site->GetActorForwardVector());
		}
		else
		{
			LookFlat = planet::normalized(LookFlat);
		}
		const planet::Vec3d RightPlanet = planet::normalized(planet::cross(LookFlat, UpPlanet));
		const double AzRad = FMath::DegreesToRadians(View.SunAzimuthOffsetDeg);
		const double ElRad = FMath::DegreesToRadians(View.SunElevDeg);
		const planet::Vec3d SunHoriz = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
		const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));
		SunPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm) + ToSun * ASpaceSky::SunDistanceM;

		// Stream terrain/trees/ground cover around the showcase camera immediately.
		ViewPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm);

		GShowcase.SubPhase = 1;
		GShowcase.SubClock = 0.0;
		GShowcase.QuietClock = 0.0;
		GShowcase.FrameSum = 0.0;
		GShowcase.GameSum = 0.0;
		GShowcase.RenderSum = 0.0;
		GShowcase.GpuSum = 0.0;
		GShowcase.FrameCount = 0;
		GShowcase.bLoggedTimeout = false;
	}
	else if (GShowcase.SubPhase == 1)
	{
		// Recapture SkyLight once after moving sun & camera to the new biome site so sky bounce matches!
		if (!GShowcase.bRecapturedSky && GShowcase.SubClock >= 0.4 && SkyLight && SkyLight->GetLightComponent())
		{
			SkyLight->GetLightComponent()->RecaptureSky();
			GShowcase.bRecapturedSky = true;
		}

		bool bCompiling = false;
#if WITH_EDITOR
		bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
		// Allow textures/materials to compile cleanly, but don't stall for minutes on async mesh distance-field tasks.
		if (GShowcase.SubClock < 18.0)
		{
			bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
		}
#endif
		const bool bReady = GShowcase.SubClock >= 1.5 && !bCompiling && Planet->IsSettled() && Planet->NumChunks() > 20;
		if (bReady)
		{
			GShowcase.QuietClock += DeltaSeconds;
			if (GShowcase.QuietClock > 1.2)
			{
				GShowcase.FrameSum += FApp::GetDeltaTime();
				GShowcase.GameSum += FPlatformTime::ToMilliseconds(GGameThreadTime);
				GShowcase.RenderSum += FPlatformTime::ToMilliseconds(GRenderThreadTime);
				GShowcase.GpuSum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
				++GShowcase.FrameCount;
			}
		}
		else
		{
			GShowcase.QuietClock = 0.0;
			GShowcase.FrameSum = 0.0;
			GShowcase.GameSum = 0.0;
			GShowcase.RenderSum = 0.0;
			GShowcase.GpuSum = 0.0;
			GShowcase.FrameCount = 0;
		}

		const bool bTimedOut = GShowcase.SubClock > 150.0;
		if (bTimedOut && !GShowcase.bLoggedTimeout)
		{
			GShowcase.bLoggedTimeout = true;
			UE_LOG(LogSpaceKit, Warning, TEXT("[arden_showcase] %s: settle cap reached after %.0f s (chunks=%d, settled=%d)"),
				*View.ShotName, GShowcase.SubClock, Planet->NumChunks(), Planet->IsSettled() ? 1 : 0);
		}

		if (GShowcase.QuietClock >= 3.5 || bTimedOut)
		{
			GShowcase.PendingPath = ShotDir / FString::Printf(TEXT("arden_live_%s.png"), *View.ShotName);
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			IFileManager::Get().Delete(*GShowcase.PendingPath, false, true, true);
			FScreenshotRequest::RequestScreenshot(GShowcase.PendingPath, false, false);
			GShowcase.SubPhase = 2;
			GShowcase.SubClock = 0.0;
		}
	}
	else if (GShowcase.SubPhase == 2)
	{
		const bool bWritten = IFileManager::Get().FileSize(*GShowcase.PendingPath) > 0;
		if (!bWritten && GShowcase.SubClock < 20.0)
		{
			return;
		}
		const double AvgMs = GShowcase.FrameCount > 0 ? (GShowcase.FrameSum / GShowcase.FrameCount) * 1000.0 : 0.0;
		const double Fps = AvgMs > 0.0 ? 1000.0 / AvgMs : 0.0;
		const double GameMs = GShowcase.FrameCount > 0 ? GShowcase.GameSum / GShowcase.FrameCount : 0.0;
		const double RenderMs = GShowcase.FrameCount > 0 ? GShowcase.RenderSum / GShowcase.FrameCount : 0.0;
		const double GpuMs = GShowcase.FrameCount > 0 ? GShowcase.GpuSum / GShowcase.FrameCount : 0.0;
		const int32 FolkCount = Entry.Actor.IsValid() ? Entry.Actor->Folk().Num() : 0;
		const bool bOk = bWritten && Planet->NumChunks() > 20;
		if (bOk)
		{
			++GShowcase.ShotsCaptured;
		}
		else
		{
			++TestFailures;
		}
		UE_LOG(LogSpaceKit, Display, TEXT("[arden_showcase] shot arden_live_%s.png (%s) | site=%s [%s] | chunks=%d trees=%d cover=%d folk=%d | %.1f fps (%.1f ms: game %.1f render %.1f gpu %.1f)"),
			*View.ShotName, bOk ? TEXT("ok") : TEXT("FAILED"), *Entry.Title, *Entry.BiomeTarget,
			Planet->NumChunks(), Planet->NumTrees(), Planet->NumCover(), FolkCount,
			Fps, AvgMs, GameMs, RenderMs, GpuMs);

		ClearCameraHole();
		ClearFillLights();
		++GShowcase.ViewIdx;
		GShowcase.SubPhase = 0;
		GShowcase.SubClock = 0.0;
	}
}

// --- Live In-Game UE 5.8 MetaHuman Showcase (-PlanetMetaHumanShowcase) ----------------------

namespace SpaceMetaHumanShowcaseDetail
{
	struct FActorStage
	{
		FString Role;
		FVector PosSiteM = FVector::ZeroVector;
		FVector FacingSiteDir = FVector(-1.0, 0.0, 0.0);
		float WalkSpeedMps = 0.f;
		float HeadYawRad = 0.f;
		uint32 Seed = 101;
	};

	struct FMHShotPlan
	{
		FString FileName;
		FVector EyeSiteM = FVector::ZeroVector;
		FVector TargetSiteM = FVector::ZeroVector;
		float FovDeg = 42.f;
		double SunElevDeg = 28.0;
		double SunAzimuthOffsetDeg = -140.0;
		TArray<FActorStage> Actors;
	};

	struct FMHShowcaseState
	{
		bool bInitialized = false;
		int32 ManifestIdx = -1;
		TWeakObjectPtr<ASpaceSite> Site;
		TArray<FMHShotPlan> Shots;
		int32 ShotIdx = 0;
		int32 SubPhase = 0; // 0 = spawn cast & frame camera, 1 = settle & stream VT, 2 = await file write
		double SubClock = 0.0;
		double QuietClock = 0.0;
		bool bRecapturedSky = false;
		bool bLoggedTimeout = false;
		int32 CamClearId = -1;
		int32 ShotsCaptured = 0;
		int32 MetaHumansVerified = 0;
		int32 FallbackFailures = 0;
		FString PendingPath;
		TArray<TWeakObjectPtr<ASpaceNpc>> StagedNpcs;
	};

	static FMHShowcaseState GMHShowcase;

	static FVector RotatedYawDir(const FVector& BaseDir, const double YawDeg)
	{
		const double Rad = FMath::DegreesToRadians(YawDeg);
		const double C = FMath::Cos(Rad);
		const double S = FMath::Sin(Rad);
		return FVector(BaseDir.X * C - BaseDir.Y * S, BaseDir.X * S + BaseDir.Y * C, 0.0).GetSafeNormal();
	}

	static void BuildShotPlans(TArray<FMHShotPlan>& OutShots)
	{
		OutShots.Reset();

		// 1. Wide daylight shot of 12 diverse MetaHumans in-world on Timberline Cross starport concourse.
		{
			FMHShotPlan Shot;
			Shot.FileName = TEXT("mh_ingame_1_cast_lineup_in_world.png");
			Shot.EyeSiteM = FVector(-127.6, 0.0, 1.65);
			Shot.TargetSiteM = FVector(-114.0, 0.0, 1.15);
			Shot.FovDeg = 56.f;
			Shot.SunElevDeg = 28.0;
			Shot.SunAzimuthOffsetDeg = -142.0;

			const TCHAR* Roles12[12] = {
				TEXT("pilot"), TEXT("dock_master"), TEXT("mechanic"), TEXT("trader"),
				TEXT("senate_aide"), TEXT("medbay_medic"), TEXT("guard"), TEXT("officer"),
				TEXT("engineer"), TEXT("merchant"), TEXT("colonist"), TEXT("meridian_citizen_a")
			};
			for (int32 i = 0; i < 12; ++i)
			{
				const double Y = -5.5 + static_cast<double>(i) * 1.0;
				const double X = -114.2 + 0.055 * Y * Y;
				const double YawDeg = -Y * 2.2 + ((i % 2 == 0) ? 5.0 : -5.0);
				Shot.Actors.Add({
					Roles12[i],
					FVector(X, Y, 0.0),
					RotatedYawDir(FVector(-1.0, 0.0, 0.0), YawDeg),
					0.f,
					static_cast<float>((i % 3 - 1) * 0.12),
					101u + static_cast<uint32>(i * 17)
				});
			}
			OutShots.Add(MoveTemp(Shot));
		}

		// 2. Crisp medium close-up of 4 contrasting hero MetaHumans (faces, eyes, hair/beard grooms, outfits & Naval Officer Uniform).
		{
			FMHShotPlan Shot;
			Shot.FileName = TEXT("mh_ingame_2_hero_portraits_closeup.png");
			Shot.EyeSiteM = FVector(-119.35, 0.0, 1.44);
			Shot.TargetSiteM = FVector(-114.0, 0.0, 1.28);
			Shot.FovDeg = 44.f;
			Shot.SunElevDeg = 26.0;
			Shot.SunAzimuthOffsetDeg = -145.0;

			Shot.Actors.Add({TEXT("pilot"),       FVector(-114.00, -1.14, 0.0), RotatedYawDir(FVector(-1.0, 0.0, 0.0),  14.0), 0.f, -0.10f, 101u});
			Shot.Actors.Add({TEXT("dock_master"), FVector(-114.12, -0.38, 0.0), RotatedYawDir(FVector(-1.0, 0.0, 0.0),   5.0), 0.f,  0.06f, 202u});
			Shot.Actors.Add({TEXT("officer"),     FVector(-114.12,  0.38, 0.0), RotatedYawDir(FVector(-1.0, 0.0, 0.0),  -6.0), 0.f, -0.05f, 808u});
			Shot.Actors.Add({TEXT("merchant"),    FVector(-114.00,  1.14, 0.0), RotatedYawDir(FVector(-1.0, 0.0, 0.0), -14.0), 0.f,  0.11f, 1010u});
			OutShots.Add(MoveTemp(Shot));
		}

		// 3. In-world street/apron perspective of MetaHumans walking & idling next to buildings & landed Wyvern V4.5.
		{
			FMHShotPlan Shot;
			Shot.FileName = TEXT("mh_ingame_3_street_and_ship_scale.png");
			Shot.EyeSiteM = FVector(-119.0, -3.2, 1.65);
			Shot.TargetSiteM = FVector(-139.0, -13.2, 2.35);
			Shot.FovDeg = 50.f;
			Shot.SunElevDeg = 26.0;
			Shot.SunAzimuthOffsetDeg = -132.0;

			Shot.Actors.Add({TEXT("pilot"),       FVector(-123.0,  -4.6, 0.0), FVector( 0.35, -0.94, 0.0).GetSafeNormal(), 1.35f,  0.18f, 101u});
			Shot.Actors.Add({TEXT("dock_master"), FVector(-124.5,  -8.4, 0.0), FVector( 0.45,  0.89, 0.0).GetSafeNormal(), 0.f,   -0.14f, 202u});
			Shot.Actors.Add({TEXT("mechanic"),    FVector(-125.6,  -7.0, 0.0), FVector( 0.72, -0.69, 0.0).GetSafeNormal(), 0.f,    0.10f, 303u});
			Shot.Actors.Add({TEXT("trader"),      FVector(-127.0, -10.2, 0.0), FVector( 0.85,  0.52, 0.0).GetSafeNormal(), 1.30f, -0.08f, 404u});
			Shot.Actors.Add({TEXT("guard"),       FVector(-129.0,  -5.6, 0.0), FVector( 0.72, -0.69, 0.0).GetSafeNormal(), 0.f,    0.15f, 707u});
			Shot.Actors.Add({TEXT("engineer"),    FVector(-133.2, -11.4, 0.0), FVector(-0.78,  0.62, 0.0).GetSafeNormal(), 0.f,   -0.06f, 909u});
			OutShots.Add(MoveTemp(Shot));
		}

		// 4. Diverse cast mix showing CrowdSample outfits, Naval Officer Uniform & zero cloth clipping in-world.
		{
			FMHShotPlan Shot;
			Shot.FileName = TEXT("mh_ingame_4_diverse_crowd_mix.png");
			Shot.EyeSiteM = FVector(-120.8, -0.1, 1.48);
			Shot.TargetSiteM = FVector(-114.0, 0.0, 1.18);
			Shot.FovDeg = 46.f;
			Shot.SunElevDeg = 27.0;
			Shot.SunAzimuthOffsetDeg = -138.0;

			Shot.Actors.Add({TEXT("crowd_average_female_01"), FVector(-113.7, -2.15, 0.0), RotatedYawDir(FVector(-1.0, 0.0, 0.0),  18.0), 0.f, -0.10f, 2222u});
			Shot.Actors.Add({TEXT("crowd_average_male_01"),   FVector(-114.2, -1.28, 0.0), RotatedYawDir(FVector(-1.0, 0.0, 0.0),   8.0), 0.f,  0.08f,  707u});
			Shot.Actors.Add({TEXT("commander"),               FVector(-114.5, -0.42, 0.0), RotatedYawDir(FVector(-1.0, 0.0, 0.0),   3.0), 0.f, -0.06f, 2323u});
			Shot.Actors.Add({TEXT("meridian_citizen_a"),      FVector(-114.5,  0.42, 0.0), RotatedYawDir(FVector(-1.0, 0.0, 0.0),  -5.0), 0.f,  0.07f, 2424u});
			Shot.Actors.Add({TEXT("colonist"),                FVector(-114.1,  1.28, 0.0), RotatedYawDir(FVector(-1.0, 0.0, 0.0), -11.0), 0.f, -0.09f, 1111u});
			Shot.Actors.Add({TEXT("engineer"),                FVector(-113.6,  2.15, 0.0), RotatedYawDir(FVector(-1.0, 0.0, 0.0), -18.0), 0.f,  0.12f,  909u});
			OutShots.Add(MoveTemp(Shot));
		}
	}
}

void ASpaceGameMode::TickMetaHumanShowcase(const float DeltaSeconds)
{
	using namespace SpaceMetaHumanShowcaseDetail;
	if (!Planet || !Camera || !Ship)
	{
		return;
	}
	if (Walker)
	{
		Walker->Script = ASpaceCharacter::FCommands();
	}

	APlayerController* PC = GetWorld()->GetFirstPlayerController();

	auto ClearStagedNpcs = []()
	{
		for (TWeakObjectPtr<ASpaceNpc>& NpcPtr : GMHShowcase.StagedNpcs)
		{
			if (ASpaceNpc* Npc = NpcPtr.Get())
			{
				Npc->Destroy();
			}
		}
		GMHShowcase.StagedNpcs.Reset();
	};

	auto ClearCamHole = [this]()
	{
		if (GMHShowcase.CamClearId >= 0 && Planet)
		{
			Planet->RemoveClearing(GMHShowcase.CamClearId);
			GMHShowcase.CamClearId = -1;
		}
	};

	if (!GMHShowcase.bInitialized)
	{
		GMHShowcase = FMHShowcaseState();
		GMHShowcase.bInitialized = true;
		bMetaHumanShowcaseCameraActive = true;
		bArdenPlacesPopulated = true;

		if (PC && PC->GetHUD())
		{
			PC->GetHUD()->bShowHUD = false;
		}
		if (Walker)
		{
			Walker->SetActorHiddenInGame(true);
		}
		if (GEngine)
		{
			GEngine->Exec(GetWorld(), TEXT("r.VT.MaxUploadsPerFrame 64"));
			GEngine->Exec(GetWorld(), TEXT("r.Streaming.Boost 4"));
		}

		SpaceMetaHuman::ReloadRegistry();
		const TArray<FString> Built = SpaceMetaHuman::BuiltRoles();
		UE_LOG(LogSpaceKit, Display, TEXT("[mh_showcase] discovered %d built UE 5.8 MetaHuman roles: %s"),
			Built.Num(), *FString::Join(Built, TEXT(", ")));
		if (Built.IsEmpty())
		{
			UE_LOG(LogSpaceKit, Error, TEXT("[mh_showcase] ZERO built MetaHumans found under /Game/MetaHumans: FAILED"));
			UE_LOG(LogSpaceKit, Display, TEXT("[mh_showcase] done"));
			FPlatformMisc::RequestExitWithStatus(true, 1);
			return;
		}

		// Spawn real Timberline Cross (arden_loc_32) on Arden with Wyvern V4.5 parked on Pad Alpha.
		for (int32 i = 0; i < ArdenManifestSites.Num(); ++i)
		{
			if (ArdenManifestSites[i].AssetId.Equals(TEXT("arden_loc_32"), ESearchCase::IgnoreCase))
			{
				GMHShowcase.ManifestIdx = i;
				break;
			}
		}
		if (GMHShowcase.ManifestIdx < 0)
		{
			UE_LOG(LogSpaceKit, Error, TEXT("[mh_showcase] arden_loc_32 not found in arden_world_manifest.json: FAILED"));
			UE_LOG(LogSpaceKit, Display, TEXT("[mh_showcase] done"));
			FPlatformMisc::RequestExitWithStatus(true, 1);
			return;
		}

		FArdenStreamedSite& Entry = ArdenManifestSites[GMHShowcase.ManifestIdx];
		const double Radius = Planet->Terrain().radiusM();
		const FVector SitePosCm = PlanetUnreal::Position(Entry.GroundDir * (Radius + Entry.HeightM));
		const planet::Vec3d Pole = FMath::Abs(Entry.GroundDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
		const planet::Vec3d North = planet::cross(Entry.GroundDir, planet::normalized(planet::cross(Pole, Entry.GroundDir)));
		ASpaceSite* Spawned = GetWorld()->SpawnActor<ASpaceSite>(
			SitePosCm,
			FRotationMatrix::MakeFromZX(PlanetUnreal::Direction(Entry.GroundDir), PlanetUnreal::Direction(North)).Rotator());
		if (!Spawned || !Spawned->Build(Entry.AssetId, Entry.PlaceIndex, Entry.Title.ToUpper()))
		{
			UE_LOG(LogSpaceKit, Error, TEXT("[mh_showcase] failed spawning Timberline Cross: FAILED"));
			UE_LOG(LogSpaceKit, Display, TEXT("[mh_showcase] done"));
			FPlatformMisc::RequestExitWithStatus(true, 1);
			return;
		}
		Spawned->RegisterPlanetClearings(Planet);
		Spawned->Populate(Entry.PeopleSeed, &Factions);
		// Keep native site folk out of the immediate staging apron so foreground shots are crisp.
		const FVector StageCenterCm = Spawned->ToWorld(FVector(-120.0, -4.0, 0.0));
		for (AActor* FolkActor : Spawned->Folk())
		{
			if (FolkActor && FVector::Dist(FolkActor->GetActorLocation(), StageCenterCm) < 2200.0)
			{
				FolkActor->SetActorHiddenInGame(true);
				FolkActor->SetActorTickEnabled(false);
			}
		}
		Entry.Actor = Spawned;
		ArdenStreamedActors.Add(Spawned);
		GMHShowcase.Site = Spawned;

		if (!Spawned->Pads().IsEmpty())
		{
			if (!Entry.bPadsRegistered)
			{
				for (const ASpaceShip::FPad& Pad : Spawned->Pads())
				{
					Ship->AddPad(Pad);
				}
				Entry.bPadsRegistered = true;
			}
			Ship->SetActorHiddenInGame(false);
			Ship->ParkOnPad(Planet, Spawned->Pads()[0]);
		}

		BuildShotPlans(GMHShowcase.Shots);
		GMHShowcase.SubPhase = -1; // Wait 1s for Timberline Cross HISM floor collision to register before Shot 1 traces!
		GMHShowcase.SubClock = 0.0;
		UE_LOG(LogSpaceKit, Display, TEXT("[mh_showcase] staged %d live in-game shots at Timberline Cross (arden_loc_32)"), GMHShowcase.Shots.Num());
		return;
	}

	if (GMHShowcase.SubPhase == -1)
	{
		GMHShowcase.SubClock += DeltaSeconds;
		if (GMHShowcase.SubClock >= 1.0)
		{
			GMHShowcase.SubPhase = 0;
			GMHShowcase.SubClock = 0.0;
		}
		return;
	}

	if (GMHShowcase.ShotIdx >= GMHShowcase.Shots.Num())
	{
		ClearStagedNpcs();
		ClearCamHole();
		bMetaHumanShowcaseCameraActive = false;
		if (PC && PC->GetHUD())
		{
			PC->GetHUD()->bShowHUD = true;
		}
		const bool bAllOk = GMHShowcase.ShotsCaptured == GMHShowcase.Shots.Num() && GMHShowcase.FallbackFailures == 0 && TestFailures == 0;
		UE_LOG(LogSpaceKit, Display, TEXT("[mh_showcase] captured %d/%d shots | verified_metahumans=%d fallback_failures=%d | %s"),
			GMHShowcase.ShotsCaptured, GMHShowcase.Shots.Num(), GMHShowcase.MetaHumansVerified, GMHShowcase.FallbackFailures,
			bAllOk ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceKit, Display, TEXT("[mh_showcase] done"));
		FPlatformMisc::RequestExitWithStatus(true, bAllOk ? 0 : 1);
		return;
	}

	ASpaceSite* Site = GMHShowcase.Site.Get();
	if (!Site)
	{
		return;
	}
	const FMHShotPlan& Shot = GMHShowcase.Shots[GMHShowcase.ShotIdx];
	GMHShowcase.SubClock += DeltaSeconds;

	if (GMHShowcase.SubPhase == 0)
	{
		ClearStagedNpcs();
		ClearCamHole();

		const FVector SiteUp = Site->GetActorUpVector().GetSafeNormal();

		// Spawn each staged MetaHuman NPC cleanly grounded onto the paved starport apron.
		for (int32 i = 0; i < Shot.Actors.Num(); ++i)
		{
			const FActorStage& Stage = Shot.Actors[i];
			FVector FloorCm = Site->ToWorld(Stage.PosSiteM);
			const FVector TraceStart = FloorCm + SiteUp * 250.0;
			const FVector TraceEnd = FloorCm - SiteUp * 250.0;
			FHitResult Hit;
			FCollisionQueryParams QueryParams(SCENE_QUERY_STAT(MetaHumanShowcaseFloor), true);
			if (GetWorld()->LineTraceSingleByChannel(Hit, TraceStart, TraceEnd, ECC_WorldStatic, QueryParams))
			{
				FloorCm = Hit.ImpactPoint;
			}

			const FVector FacingWorld = Site->ToWorldDirection(Stage.FacingSiteDir);
			ASpaceNpc* Npc = GetWorld()->SpawnActor<ASpaceNpc>();
			if (!Npc)
			{
				continue;
			}
			Npc->Stand(Stage.Role, Stage.Seed, FloorCm, FacingWorld, SiteUp, Site->PlaceIndex());
			Npc->SetActorScale3D(FVector(1.0)); // Preserve authentic UE 5.8 MetaHuman heights (162-191 cm).
			Npc->SetActorTickEnabled(false);

			if (USkeletalMeshComponent* Body = Npc->BodyMesh())
			{
				Body->VisibilityBasedAnimTickOption = EVisibilityBasedAnimTickOption::AlwaysTickPoseAndRefreshBones;
				Body->bEnableUpdateRateOptimizations = false;
				Body->SetCullDistance(0.f);
				// Force LOD0 on Body, Face, and Outfits skeletal meshes + LOD0 on Hair/Eyebrows/Beard Grooms!
				TArray<USkeletalMeshComponent*> SkelComps;
				Npc->GetComponents<USkeletalMeshComponent>(SkelComps);
				for (USkeletalMeshComponent* SkelComp : SkelComps)
				{
					if (SkelComp)
					{
						SkelComp->SetCullDistance(0.f);
						SkelComp->SetForcedLOD(1);
					}
				}
				TArray<UGroomComponent*> GroomComps;
				Npc->GetComponents<UGroomComponent>(GroomComps);
				for (UGroomComponent* GroomComp : GroomComps)
				{
					if (GroomComp)
					{
						// Preserve SpaceMetaHuman's exact production Cards/ForcedLOD selection (Cards LOD 3 for trimmed
						// OPTIMIZED/MEDIUM grooms); only disable cull distance for showcase close-ups.
						GroomComp->SetCullDistance(0.f);
						GroomComp->MarkRenderStateDirty();
					}
				}
				const USkeletalMesh* BodyAsset = Body->GetSkeletalMeshAsset();
				const FString MeshPath = BodyAsset ? BodyAsset->GetPathName() : FString(TEXT("NONE"));
				if (MeshPath.Contains(TEXT("/Game/MetaHumans/")) || MeshPath.Contains(TEXT("/MetaHumanCrowdContent/")))
				{
					++GMHShowcase.MetaHumansVerified;
				}
				else
				{
					++GMHShowcase.FallbackFailures;
					++TestFailures;
					UE_LOG(LogSpaceKit, Error, TEXT("[mh_showcase] role '%s' fell back to non-MetaHuman mesh: %s"), *Stage.Role, *MeshPath);
				}
				if (USpaceAnimInstance* Anim = Cast<USpaceAnimInstance>(Body->GetAnimInstance()))
				{
					Anim->Stance = ESpaceStance::Unarmed;
					Anim->GroundVelocity = FVector2D(Stage.WalkSpeedMps, 0.f);
					Anim->HeadYawRad = Stage.HeadYawRad;
				}
			}
			GMHShowcase.StagedNpcs.Add(Npc);
		}

		// Frame camera at human eye height.
		FVector EyeCm = Site->ToWorld(Shot.EyeSiteM);
		const FVector TargetCm = Site->ToWorld(Shot.TargetSiteM);
		const FVector EyeGroundCm = Planet->GroundUnder(EyeCm);
		const FVector EyeUp = Planet->UpAt(EyeCm);
		const double CurAboveCm = FVector::DotProduct(EyeCm - EyeGroundCm, EyeUp);
		if (CurAboveCm < 120.0)
		{
			EyeCm = EyeGroundCm + EyeUp * 145.0;
		}
		const FTransform CamFrame(FRotationMatrix::MakeFromZX(EyeUp, (TargetCm - EyeCm).GetSafeNormal()).Rotator(), EyeCm);
		GMHShowcase.CamClearId = Planet->AddClearing(CamFrame, FBox(FVector(-450.0, -450.0, -600.0), FVector(450.0, 450.0, 1400.0)), true);

		const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
		Camera->SetActorLocationAndRotation(EyeCm, FRotationMatrix::MakeFromXZ(LookDir, EyeUp).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(Shot.FovDeg);
		if (PC && PC->GetViewTarget() != Camera)
		{
			PC->SetViewTarget(Camera);
		}

		// Warm 3/4 golden-hour portrait daylight.
		const auto ToPlanetDir = [](const FVector& V)
		{
			return planet::normalized(planet::Vec3d(V.X, -V.Y, V.Z));
		};
		const planet::Vec3d UpPlanet = ToPlanetDir(EyeUp);
		const planet::Vec3d LookPlanet = ToPlanetDir(LookDir);
		planet::Vec3d LookFlat = LookPlanet - UpPlanet * planet::dot(LookPlanet, UpPlanet);
		LookFlat = (planet::length(LookFlat) < 1e-4) ? ToPlanetDir(Site->GetActorForwardVector()) : planet::normalized(LookFlat);
		const planet::Vec3d RightPlanet = planet::normalized(planet::cross(LookFlat, UpPlanet));
		const double AzRad = FMath::DegreesToRadians(Shot.SunAzimuthOffsetDeg);
		const double ElRad = FMath::DegreesToRadians(Shot.SunElevDeg);
		const planet::Vec3d SunHoriz = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
		const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));
		SunPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm) + ToSun * ASpaceSky::SunDistanceM;
		ViewPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm);

		GMHShowcase.SubPhase = 1;
		GMHShowcase.SubClock = 0.0;
		GMHShowcase.QuietClock = 0.0;
		GMHShowcase.bRecapturedSky = false;
		GMHShowcase.bLoggedTimeout = false;
	}
	else if (GMHShowcase.SubPhase == 1)
	{
		// Keep staged anim instances ticking cleanly with slight idle/walk phase progression.
		for (int32 i = 0; i < GMHShowcase.StagedNpcs.Num() && i < Shot.Actors.Num(); ++i)
		{
			if (ASpaceNpc* Npc = GMHShowcase.StagedNpcs[i].Get())
			{
				if (USkeletalMeshComponent* Body = Npc->BodyMesh())
				{
					if (USpaceAnimInstance* Anim = Cast<USpaceAnimInstance>(Body->GetAnimInstance()))
					{
						Anim->Stance = ESpaceStance::Unarmed;
						Anim->GroundVelocity = FVector2D(Shot.Actors[i].WalkSpeedMps, 0.f);
						Anim->HeadYawRad = Shot.Actors[i].HeadYawRad;
					}
				}
			}
		}

		if (!GMHShowcase.bRecapturedSky && GMHShowcase.SubClock >= 0.5 && SkyLight && SkyLight->GetLightComponent())
		{
			SkyLight->GetLightComponent()->RecaptureSky();
			GMHShowcase.bRecapturedSky = true;
		}

		bool bCompiling = false;
#if WITH_EDITOR
		bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
		if (GMHShowcase.SubClock < 25.0)
		{
			bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
		}
#endif
		const bool bReady = GMHShowcase.SubClock >= 2.0 && !bCompiling && Planet->IsSettled() && Planet->NumChunks() > 20;
		if (bReady)
		{
			GMHShowcase.QuietClock += DeltaSeconds;
		}
		else
		{
			GMHShowcase.QuietClock = 0.0;
		}

		const bool bTimedOut = GMHShowcase.SubClock > 150.0;
		if (bTimedOut && !GMHShowcase.bLoggedTimeout)
		{
			GMHShowcase.bLoggedTimeout = true;
			UE_LOG(LogSpaceKit, Warning, TEXT("[mh_showcase] %s: settle cap reached after %.0f s"), *Shot.FileName, GMHShowcase.SubClock);
		}

		if (GMHShowcase.QuietClock >= 4.5 || bTimedOut)
		{
			if (GMHShowcase.ShotIdx == 1)
			{
				for (int32 i = 0; i < GMHShowcase.StagedNpcs.Num() && i < Shot.Actors.Num(); ++i)
				{
					if (ASpaceNpc* Npc = GMHShowcase.StagedNpcs[i].Get())
					{
						USkeletalMeshComponent* FaceComp = SpaceMetaHuman::FindFaceComponent(Npc);
						const FVector FaceLoc = FaceComp ? FaceComp->GetComponentLocation() : Npc->GetActorLocation();
						TArray<UGroomComponent*> GroomComps;
						Npc->GetComponents<UGroomComponent>(GroomComps);
						for (UGroomComponent* GC : GroomComps)
						{
							if (!GC)
							{
								continue;
							}
							const FVector Delta = GC->GetComponentLocation() - FaceLoc;
							const FBoxSphereBounds B = GC->Bounds;
							UE_LOG(LogSpaceKit, Display,
								TEXT("[mh_groom_probe] Actor[%d] Role='%s' Asset='%s' Bind=%d UseCards=%d ForcedLOD=%d HasProxy=%d Vis=%d Socket='%s' AttachName='%s' DeltaCm=(%.1f,%.1f,%.1f) BoundsExt=(%.1f,%.1f,%.1f) BoundsR=%.1f BoundsNaN=%d"),
								i,
								*Shot.Actors[i].Role,
								GC->GroomAsset ? *GC->GroomAsset->GetName() : TEXT("None"),
								GC->BindingAsset != nullptr ? 1 : 0,
								GC->bUseCards ? 1 : 0,
								GC->GetForcedLOD(),
								GC->SceneProxy != nullptr ? 1 : 0,
								GC->IsVisible() ? 1 : 0,
								*GC->GetAttachSocketName().ToString(),
								*GC->AttachmentName,
								Delta.X, Delta.Y, Delta.Z,
								B.BoxExtent.X, B.BoxExtent.Y, B.BoxExtent.Z,
								B.SphereRadius,
								B.ContainsNaN() ? 1 : 0);
						}
					}
				}
			}
			GMHShowcase.PendingPath = ShotDir / Shot.FileName;
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			IFileManager::Get().Delete(*GMHShowcase.PendingPath, false, true, true);
			FScreenshotRequest::RequestScreenshot(GMHShowcase.PendingPath, false, false);
			GMHShowcase.SubPhase = 2;
			GMHShowcase.SubClock = 0.0;
		}
	}
	else if (GMHShowcase.SubPhase == 2)
	{
		const bool bWritten = IFileManager::Get().FileSize(*GMHShowcase.PendingPath) > 0;
		if (!bWritten && GMHShowcase.SubClock < 20.0)
		{
			return;
		}
		const bool bOk = bWritten && Planet->NumChunks() > 20;
		if (bOk)
		{
			++GMHShowcase.ShotsCaptured;
		}
		else
		{
			++TestFailures;
		}
		UE_LOG(LogSpaceKit, Display, TEXT("[mh_showcase] shot %s (%s) | staged_npcs=%d chunks=%d"),
			*Shot.FileName, bOk ? TEXT("ok") : TEXT("FAILED"), GMHShowcase.StagedNpcs.Num(), Planet->NumChunks());

		++GMHShowcase.ShotIdx;
		GMHShowcase.SubPhase = 0;
		GMHShowcase.SubClock = 0.0;
	}
}

// --- Live UE 5.8 Vulkan SM6 V6 Star-Citizen Polaris Fleet Showcase (-PlanetV6FleetShowcase) ---

namespace SpaceV6FleetShowcaseDetail
{
	struct FFleetActorSpec
	{
		FString ShipId;
		FVector PosSiteM = FVector::ZeroVector;
		double YawDeg = -145.0;
		bool bSnapBottomToZ = true;
	};

	struct FFleetShotSpec
	{
		FString FileName;
		FVector EyeSiteM = FVector::ZeroVector;
		FVector TargetSiteM = FVector::ZeroVector;
		float FovDeg = 46.f;
		double SunElevDeg = 24.0;
		double SunAzimuthOffsetDeg = -112.0;
		TArray<FFleetActorSpec> Ships;
	};

	struct FFleetShowcaseState
	{
		bool bInitialized = false;
		TWeakObjectPtr<ASpaceSite> Site;
		TArray<TWeakObjectPtr<AStaticMeshActor>> SpawnedShips;
		TArray<FFleetShotSpec> Shots;
		int32 ShotIdx = 0;
		int32 SubPhase = 0;
		double SubClock = 0.0;
		double QuietClock = 0.0;
		bool bRecapturedSky = false;
		bool bLoggedTimeout = false;
		FString PendingPath;
		int32 ShotsCaptured = 0;
		int32 ShipsLoaded = 0;
	};

	static FFleetShowcaseState GV6Fleet;
}

void ASpaceGameMode::TickV6FleetShowcase(const float DeltaSeconds)
{
	using namespace SpaceV6FleetShowcaseDetail;
	if (!Planet || !Camera || !Ship)
	{
		return;
	}
	const bool bWantCityInt = FParse::Param(FCommandLine::Get(), TEXT("PlanetCityInteriorShowcase"));
	const bool bWantMeridianLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetMeridianLiveShowcase"));
	const bool bWantMosKarranLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetMosKarranLiveShowcase"));
	const bool bWantShipInt = FParse::Param(FCommandLine::Get(), TEXT("PlanetShipInteriorShowcase"));
	const bool bWantKharisOutposts = FParse::Param(FCommandLine::Get(), TEXT("PlanetKharisOutpostShowcase"));
	const bool bWantDiegeticUi = FParse::Param(FCommandLine::Get(), TEXT("PlanetDiegeticScreenShowcase"));
	const bool bWantLightingLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetLightingShowcase"));
	const bool bWantNpcLiving = FParse::Param(FCommandLine::Get(), TEXT("PlanetNpcLivingShowcase"));
	const bool bWantCombatLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetCombatShowcase"));
	const bool bWantShipSysLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetShipSystemsShowcase"));
	const bool bWantSpaceOpsLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetSpaceOpsShowcase"));
	const bool bWantCloudBaseLive = FParse::Param(FCommandLine::Get(), TEXT("PlanetCloudBaseShowcase"));
	const bool bWantPlayerLive = SpacePlayerShowcase::IsRequested();
	const bool bWantWorldLife = SpaceWorldLifeShowcase::IsRequested();
	const bool bWantWeatheringParity = SpaceWeatheringParityShowcase::IsRequested();
	const bool bWantAnimGym = SpaceAnimGymShowcase::IsRequested();
	if (bWantCityInt || bWantMeridianLive || bWantMosKarranLive || bWantShipInt || bWantKharisOutposts || bWantDiegeticUi || bWantLightingLive || bWantNpcLiving || bWantCombatLive || bWantShipSysLive || bWantSpaceOpsLive || bWantCloudBaseLive || bWantPlayerLive || bWantWorldLife || bWantWeatheringParity || bWantAnimGym)
	{
		if (bWantSpaceOpsLive)
		{
			bV6FleetShowcaseCameraActive = true;
			static SpaceSpaceOpsShowcaseDetail::FContext SpaceOpsCtx;
			SpaceOpsCtx.World = GetWorld();
			SpaceOpsCtx.PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
			if (!SpaceOpsCtx.ActiveSite)
			{
				SpaceOpsCtx.ActiveSite = Outpost.Get();
			}
			if (!SpaceOpsCtx.ActiveShip)
			{
				SpaceOpsCtx.ActiveShip = Ship.Get();
			}
			SpaceSpaceOpsShowcaseDetail::Tick(SpaceOpsCtx, DeltaSeconds);
			return;
		}
		if (bWantShipSysLive)
		{
			bV6FleetShowcaseCameraActive = true;
			static SpaceShipSystemsShowcaseDetail::FContext ShipSysCtx;
			ShipSysCtx.World = GetWorld();
			ShipSysCtx.PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
			if (!ShipSysCtx.ActiveSite)
			{
				ShipSysCtx.ActiveSite = Outpost.Get();
			}
			if (!ShipSysCtx.ActiveShip)
			{
				ShipSysCtx.ActiveShip = Ship.Get();
			}
			SpaceShipSystemsShowcaseDetail::Tick(ShipSysCtx, DeltaSeconds);
			return;
		}
		if (bWantCombatLive)
		{
			bV6FleetShowcaseCameraActive = true;
			static SpaceCombatShowcaseDetail::FContext CombatCtx;
			CombatCtx.World = GetWorld();
			CombatCtx.PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
			if (!CombatCtx.ActiveSite)
			{
				CombatCtx.ActiveSite = Outpost.Get();
			}
			if (!CombatCtx.ActiveShip)
			{
				CombatCtx.ActiveShip = Ship.Get();
			}
			SpaceCombatShowcaseDetail::Tick(CombatCtx, DeltaSeconds);
			return;
		}
		if (bWantNpcLiving)
		{
			bV6FleetShowcaseCameraActive = true;
			static SpaceNpcLivingShowcaseDetail::FContext NpcLivingCtx;
			NpcLivingCtx.World = GetWorld();
			NpcLivingCtx.PC = GetWorld() ? GetWorld()->GetFirstPlayerController() : nullptr;
			if (!NpcLivingCtx.ActiveSite)
			{
				NpcLivingCtx.ActiveSite = Outpost.Get();
			}
			if (!NpcLivingCtx.ActiveShip)
			{
				NpcLivingCtx.ActiveShip = Ship.Get();
			}
			SpaceNpcLivingShowcaseDetail::Tick(NpcLivingCtx, DeltaSeconds);
			return;
		}
		if (bWantKharisOutposts)
		{
			APlanetActor* KharisWorld = LandableWorlds.FindRef(FSpaceSystem::Kharis).Get();
			SpaceKharisOutpostShowcaseDetail::FContext Ctx{
				GetWorld(), KharisWorld, Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				&Factions, HelionExtraSites,
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bV6FleetShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors
			};
			SpaceKharisOutpostShowcaseDetail::Tick(Ctx, DeltaSeconds);
			return;
		}
		FVector AnchorGroundCm = FVector::ZeroVector;
		FVector AnchorUp = FVector::UpVector;
		FVector AnchorNorth = FVector::ForwardVector;
		int32 AnchorIdx = INDEX_NONE;
		for (int32 i = 0; i < ArdenManifestSites.Num(); ++i)
		{
			if (ArdenManifestSites[i].AssetId.Equals(TEXT("arden_loc_25"), ESearchCase::IgnoreCase))
			{
				AnchorIdx = i;
				break;
			}
		}
		if (AnchorIdx != INDEX_NONE)
		{
			const FArdenStreamedSite& AnchorEntry = ArdenManifestSites[AnchorIdx];
			const double Radius = Planet->Terrain().radiusM();
			AnchorGroundCm = PlanetUnreal::Position(AnchorEntry.GroundDir * (Radius + AnchorEntry.HeightM));
			const planet::Vec3d Pole = FMath::Abs(AnchorEntry.GroundDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
			const planet::Vec3d North = planet::cross(AnchorEntry.GroundDir, planet::normalized(planet::cross(Pole, AnchorEntry.GroundDir)));
			AnchorUp = PlanetUnreal::Direction(AnchorEntry.GroundDir).GetSafeNormal();
			AnchorNorth = PlanetUnreal::Direction(North).GetSafeNormal();
		}
		else if (Outpost)
		{
			AnchorGroundCm = Outpost->GetActorLocation();
			AnchorUp = Outpost->GetActorUpVector().GetSafeNormal();
			AnchorNorth = Outpost->GetActorForwardVector().GetSafeNormal();
		}
		else
		{
			AnchorGroundCm = Planet->GroundUnder(Camera->GetActorLocation());
			AnchorUp = Planet->UpAt(AnchorGroundCm).GetSafeNormal();
			AnchorNorth = FVector::CrossProduct(AnchorUp, FMath::Abs(AnchorUp.Z) < 0.99 ? FVector::UpVector : FVector::RightVector).GetSafeNormal();
		}
		if (bWantCityInt)
		{
			SpaceCityInteriorShowcaseDetail::FContext Ctx{
				GetWorld(), Planet.Get(), Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bV6FleetShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceCityInteriorShowcaseDetail::Tick(Ctx, DeltaSeconds);
		}
		else if (bWantShipInt)
		{
			SpaceShipInteriorShowcaseDetail::FContext Ctx{
				GetWorld(), Planet.Get(), Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bV6FleetShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceShipInteriorShowcaseDetail::Tick(Ctx, DeltaSeconds);
		}
		else if (bWantDiegeticUi)
		{
			SpaceDiegeticShowcaseDetail::FContext Ctx{
				GetWorld(), Planet.Get(), Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bV6FleetShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceDiegeticShowcaseDetail::Tick(Ctx, DeltaSeconds);
		}
		else if (bWantCloudBaseLive)
		{
			SpaceCloudBaseShowcaseDetail::FContext Ctx{
				GetWorld(), Planet.Get(), Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bV6FleetShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceCloudBaseShowcaseDetail::Tick(Ctx, DeltaSeconds);
		}
		else if (bWantPlayerLive)
		{
			FSpaceKitShowcaseContext Ctx{
				GetWorld(), Planet.Get(), Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bV6FleetShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpacePlayerShowcase::Tick(Ctx, DeltaSeconds);
		}
		else if (bWantWorldLife)
		{
			FSpaceKitShowcaseContext Ctx{
				GetWorld(), Planet.Get(), Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bV6FleetShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceWorldLifeShowcase::Tick(Ctx, DeltaSeconds);
		}
		else if (bWantWeatheringParity)
		{
			APlanetActor* KharisWorld = LandableWorlds.FindRef(FSpaceSystem::Kharis).Get();
			FSpaceKitShowcaseContext Ctx{
				GetWorld(), Planet.Get(), Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bV6FleetShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceWeatheringParityShowcase::Tick(Ctx, KharisWorld, DeltaSeconds);
		}
		else if (bWantAnimGym)
		{
			FSpaceKitShowcaseContext Ctx{
				GetWorld(), Planet.Get(), Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bV6FleetShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceAnimGymShowcase::Tick(Ctx, DeltaSeconds);
		}
		else if (bWantLightingLive)
		{
			APlanetActor* KharisWorld = LandableWorlds.FindRef(FSpaceSystem::Kharis).Get();
			SpaceLightingShowcaseDetail::FContext Ctx{
				GetWorld(), Planet.Get(), KharisWorld, Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bV6FleetShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceLightingShowcaseDetail::Tick(Ctx, DeltaSeconds);
		}
		else
		{
			APlanetActor* TargetWorld = bWantMosKarranLive
				? (LandableWorlds.FindRef(FSpaceSystem::Kharis).Get() ? LandableWorlds.FindRef(FSpaceSystem::Kharis).Get() : Planet.Get())
				: Planet.Get();
			SpaceLiveCityShowcaseDetail::FContext Ctx{
				bWantMosKarranLive ? SpaceLiveCityShowcaseDetail::ECityMode::MosKarran : SpaceLiveCityShowcaseDetail::ECityMode::Meridian,
				GetWorld(), TargetWorld, Camera.Get(), Ship.Get(), Walker.Get(), SkyLight.Get(),
				ShotDir, SunPlanetM, ViewPlanetM, TestFailures,
				bV6FleetShowcaseCameraActive, bArdenPlacesPopulated, ArdenStreamedActors,
				AnchorGroundCm, AnchorUp, AnchorNorth
			};
			SpaceLiveCityShowcaseDetail::Tick(Ctx, DeltaSeconds);
		}
		return;
	}
	if (Walker)
	{
		Walker->Script = ASpaceCharacter::FCommands();
	}

	APlayerController* PC = GetWorld()->GetFirstPlayerController();

	auto CleanupShips = []()
	{
		for (TWeakObjectPtr<AStaticMeshActor>& WeakA : GV6Fleet.SpawnedShips)
		{
			if (AStaticMeshActor* A = WeakA.Get())
			{
				A->Destroy();
			}
		}
		GV6Fleet.SpawnedShips.Reset();
	};

	if (!GV6Fleet.bInitialized)
	{
		GV6Fleet = FFleetShowcaseState();
		GV6Fleet.bInitialized = true;
		bV6FleetShowcaseCameraActive = true;
		bArdenPlacesPopulated = true;

		if (PC && PC->GetHUD())
		{
			PC->GetHUD()->bShowHUD = false;
		}
		if (Walker)
		{
			Walker->SetActorHiddenInGame(true);
		}
		if (Ship)
		{
			Ship->SetActorHiddenInGame(true);
		}

		// Spawn Fort Halcyon (arden_loc_25) as sunlit highland tarmac & mountain backdrop.
		int32 SiteIdx = INDEX_NONE;
		for (int32 i = 0; i < ArdenManifestSites.Num(); ++i)
		{
			if (ArdenManifestSites[i].AssetId.Equals(TEXT("arden_loc_25"), ESearchCase::IgnoreCase))
			{
				SiteIdx = i;
				break;
			}
		}
		if (SiteIdx != INDEX_NONE)
		{
			FArdenStreamedSite& Entry = ArdenManifestSites[SiteIdx];
			const double Radius = Planet->Terrain().radiusM();
			const FVector SitePosCm = PlanetUnreal::Position(Entry.GroundDir * (Radius + Entry.HeightM));
			const planet::Vec3d Pole = FMath::Abs(Entry.GroundDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
			const planet::Vec3d North = planet::cross(Entry.GroundDir, planet::normalized(planet::cross(Pole, Entry.GroundDir)));
			ASpaceSite* Spawned = GetWorld()->SpawnActor<ASpaceSite>(
				SitePosCm,
				FRotationMatrix::MakeFromZX(PlanetUnreal::Direction(Entry.GroundDir), PlanetUnreal::Direction(North)).Rotator());
			if (Spawned && Spawned->Build(Entry.AssetId, Entry.PlaceIndex, Entry.Title.ToUpper()))
			{
				Spawned->RegisterPlanetClearings(Planet);
				GV6Fleet.Site = Spawned;
				ArdenStreamedActors.Add(Spawned);
			}
		}

		if (!GV6Fleet.Site.IsValid())
		{
			UE_LOG(LogSpaceKit, Error, TEXT("[v6_fleet] failed spawning anchor site arden_loc_25: FAILED"));
			UE_LOG(LogSpaceKit, Display, TEXT("[v6_fleet] done"));
			FPlatformMisc::RequestExitWithStatus(true, 1);
			return;
		}

		// Shot 1: All 8 V6 Star-Citizen Polaris ships in sunlit airborne naval echelon over Fort Halcyon.
		{
			FFleetShotSpec Lineup;
			Lineup.FileName = TEXT("v6_fleet_1_lineup.png");
			Lineup.EyeSiteM = FVector(-225.0, -145.0, 122.0);
			Lineup.TargetSiteM = FVector(-48.0, 8.0, 74.0);
			Lineup.FovDeg = 46.f;
			Lineup.SunElevDeg = 26.0;
			Lineup.SunAzimuthOffsetDeg = -112.0;
			Lineup.Ships = {
				{ TEXT("bastion_v7"),   FVector(28.0,   20.0, 102.0), -128.0, false },
				{ TEXT("foundry_v7"),   FVector(-32.0,  62.0,  78.0), -128.0, false },
				{ TEXT("halcyon_v7"),   FVector(-52.0, -12.0,  74.0), -128.0, false },
				{ TEXT("sovereign_v7"), FVector(-46.0, -64.0,  72.0), -128.0, false },
				{ TEXT("nightjar_v7"),  FVector(-94.0,  36.0,  64.0), -128.0, false },
				{ TEXT("kestrel_v7"),   FVector(-102.0, -4.0,  62.0), -128.0, false },
				{ TEXT("wyvern_v7"),    FVector(-118.0,-38.0,  58.0), -128.0, false },
				{ TEXT("shrike_v7"),    FVector(-134.0,-64.0,  56.0), -128.0, false },
			};
			GV6Fleet.Shots.Add(MoveTemp(Lineup));
		}

		// Shots 2-9: Dedicated 3/4 hero close-ups of all 8 Bespoke V7 ships proving real 4K Herringbone-Torus paneling & ship-specific assemblies in UE 5.8 SM6!
		struct FHeroCam { const TCHAR* File; const TCHAR* Id; FVector Center; double Dist; double Elev; double Yaw; bool bGround; };
		const FHeroCam Heroes[] = {
			{ TEXT("v6_fleet_2_wyvern.png"),    TEXT("wyvern_v7"),    FVector(-75.0, 0.0, 0.2),   27.0,  7.5, -125.0, true  },
			{ TEXT("v6_fleet_3_shrike.png"),    TEXT("shrike_v7"),    FVector(-75.0, 0.0, 0.2),   20.0,  5.8, -125.0, true  },
			{ TEXT("v6_fleet_4_halcyon.png"),   TEXT("halcyon_v7"),   FVector(-75.0, 0.0, 62.0),  56.0, 15.0, -125.0, false },
			{ TEXT("v6_fleet_5_bastion.png"),   TEXT("bastion_v7"),   FVector(-40.0, 0.0, 92.0), 152.0, 32.0, -125.0, false },
			{ TEXT("v6_fleet_6_kestrel.png"),   TEXT("kestrel_v7"),   FVector(-75.0, 0.0, 58.0),  36.0, 10.5, -125.0, false },
			{ TEXT("v6_fleet_7_sovereign.png"), TEXT("sovereign_v7"), FVector(-75.0, 0.0, 62.0),  50.0, 14.5, -125.0, false },
			{ TEXT("v6_fleet_8_nightjar.png"),  TEXT("nightjar_v7"),  FVector(-75.0, 0.0, 58.0),  40.0, 11.0, -125.0, false },
			{ TEXT("v6_fleet_9_foundry.png"),   TEXT("foundry_v7"),   FVector(-75.0, 0.0, 66.0),  68.0, 18.0, -125.0, false },
		};
		for (const FHeroCam& H : Heroes)
		{
			FFleetShotSpec S;
			S.FileName = H.File;
			S.EyeSiteM = H.Center + FVector(-H.Dist * 0.88, -H.Dist * 0.56, H.Elev);
			S.TargetSiteM = H.Center + FVector(0.0, 0.0, H.bGround ? 2.5 : 1.0);
			S.FovDeg = 44.f;
			S.SunElevDeg = 24.0;
			S.SunAzimuthOffsetDeg = -112.0;
			S.Ships.Add({ H.Id, H.Center, H.Yaw, H.bGround });
			GV6Fleet.Shots.Add(MoveTemp(S));
		}

		UE_LOG(LogSpaceKit, Display, TEXT("[v6_fleet] starting live UE 5.8 Vulkan SM6 showcase across %d V6 fleet views"), GV6Fleet.Shots.Num());
	}

	if (GV6Fleet.ShotIdx >= GV6Fleet.Shots.Num())
	{
		CleanupShips();
		if (ASpaceSite* S = GV6Fleet.Site.Get())
		{
			ArdenStreamedActors.Remove(S);
			S->Destroy();
		}
		GV6Fleet.Site.Reset();
		bV6FleetShowcaseCameraActive = false;
		if (PC && PC->GetHUD())
		{
			PC->GetHUD()->bShowHUD = true;
		}
		UE_LOG(LogSpaceKit, Display, TEXT("[v6_fleet] captured %d live UE 5.8 V6 fleet shots (ships_loaded=%d) | %s"),
			GV6Fleet.ShotsCaptured, GV6Fleet.ShipsLoaded, TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceKit, Display, TEXT("[v6_fleet] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
		return;
	}

	ASpaceSite* Site = GV6Fleet.Site.Get();
	const FFleetShotSpec& Shot = GV6Fleet.Shots[GV6Fleet.ShotIdx];
	GV6Fleet.SubClock += DeltaSeconds;

	if (GV6Fleet.SubPhase == 0)
	{
		CleanupShips();
		const FQuat SiteQuat = Site->GetActorQuat();

		for (const FFleetActorSpec& Spec : Shot.Ships)
		{
			FString MeshPath;
			SpaceShips::ResolveHullStaticMeshObjectPath(SpaceShips::Class(Spec.ShipId), MeshPath);
			UStaticMesh* Mesh = MeshPath.IsEmpty() ? nullptr : LoadObject<UStaticMesh>(nullptr, *MeshPath);
			if (!Mesh)
			{
				UE_LOG(LogSpaceKit, Error, TEXT("[v6_fleet] failed loading V6 mesh for %s (%s)"), *Spec.ShipId, *MeshPath);
				++TestFailures;
				continue;
			}
			FVector PlaceM = Spec.PosSiteM;
			if (Spec.bSnapBottomToZ)
			{
				const FBox Box = Mesh->GetBoundingBox();
				PlaceM.Z -= (Box.Min.Z * 0.01);
			}
			const FVector WorldPosCm = Site->ToWorld(PlaceM);
			const FRotator WorldRot = (SiteQuat * FQuat(FVector::UpVector, FMath::DegreesToRadians(Spec.YawDeg))).Rotator();
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* Actor = GetWorld()->SpawnActor<AStaticMeshActor>(WorldPosCm, WorldRot, Params);
			if (Actor && Actor->GetStaticMeshComponent())
			{
				Actor->SetMobility(EComponentMobility::Movable);
				Actor->GetStaticMeshComponent()->SetStaticMesh(Mesh);
				Actor->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
				GV6Fleet.SpawnedShips.Add(Actor);
				++GV6Fleet.ShipsLoaded;
				UE_LOG(LogSpaceKit, Display, TEXT("[v6_fleet] loaded %s -> %s"), *Spec.ShipId, *MeshPath);
			}
		}

		const FVector EyeCm = Site->ToWorld(Shot.EyeSiteM);
		const FVector TargetCm = Site->ToWorld(Shot.TargetSiteM);
		const FVector EyeUp = Planet->UpAt(EyeCm);
		const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
		Camera->SetActorLocationAndRotation(EyeCm, FRotationMatrix::MakeFromXZ(LookDir, EyeUp).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(Shot.FovDeg);
		if (PC && PC->GetViewTarget() != Camera)
		{
			PC->SetViewTarget(Camera);
		}

		const auto ToPlanetDir = [](const FVector& V)
		{
			return planet::normalized(planet::Vec3d(V.X, -V.Y, V.Z));
		};
		const planet::Vec3d UpPlanet = ToPlanetDir(EyeUp);
		const planet::Vec3d LookPlanet = ToPlanetDir(LookDir);
		planet::Vec3d LookFlat = LookPlanet - UpPlanet * planet::dot(LookPlanet, UpPlanet);
		LookFlat = (planet::length(LookFlat) < 1e-4) ? ToPlanetDir(Site->GetActorForwardVector()) : planet::normalized(LookFlat);
		const planet::Vec3d RightPlanet = planet::normalized(planet::cross(LookFlat, UpPlanet));
		const double AzRad = FMath::DegreesToRadians(Shot.SunAzimuthOffsetDeg);
		const double ElRad = FMath::DegreesToRadians(Shot.SunElevDeg);
		const planet::Vec3d SunHoriz = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
		const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));
		SunPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm) + ToSun * ASpaceSky::SunDistanceM;
		ViewPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm);

		GV6Fleet.SubPhase = 1;
		GV6Fleet.SubClock = 0.0;
		GV6Fleet.QuietClock = 0.0;
		GV6Fleet.bRecapturedSky = false;
		GV6Fleet.bLoggedTimeout = false;
	}
	else if (GV6Fleet.SubPhase == 1)
	{
		if (!GV6Fleet.bRecapturedSky && GV6Fleet.SubClock >= 0.5 && SkyLight && SkyLight->GetLightComponent())
		{
			SkyLight->GetLightComponent()->RecaptureSky();
			GV6Fleet.bRecapturedSky = true;
		}
		bool bCompiling = false;
#if WITH_EDITOR
		bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
		if (GV6Fleet.SubClock < 25.0)
		{
			bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
		}
#endif
		const bool bReady = GV6Fleet.SubClock >= 1.8 && !bCompiling && Planet->IsSettled() && Planet->NumChunks() > 20;
		GV6Fleet.QuietClock = bReady ? (GV6Fleet.QuietClock + DeltaSeconds) : 0.0;
		const bool bTimedOut = GV6Fleet.SubClock > 120.0;
		if (bTimedOut && !GV6Fleet.bLoggedTimeout)
		{
			GV6Fleet.bLoggedTimeout = true;
			UE_LOG(LogSpaceKit, Warning, TEXT("[v6_fleet] %s: settle cap reached after %.0f s"), *Shot.FileName, GV6Fleet.SubClock);
		}
		if (GV6Fleet.QuietClock >= 3.5 || bTimedOut)
		{
			GV6Fleet.PendingPath = ShotDir / Shot.FileName;
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			IFileManager::Get().Delete(*GV6Fleet.PendingPath, false, true, true);
			FScreenshotRequest::RequestScreenshot(GV6Fleet.PendingPath, false, false);
			GV6Fleet.SubPhase = 2;
			GV6Fleet.SubClock = 0.0;
		}
	}
	else if (GV6Fleet.SubPhase == 2)
	{
		const bool bWritten = IFileManager::Get().FileSize(*GV6Fleet.PendingPath) > 0;
		if (!bWritten && GV6Fleet.SubClock < 20.0)
		{
			return;
		}
		if (bWritten)
		{
			++GV6Fleet.ShotsCaptured;
		}
		else
		{
			++TestFailures;
		}
		UE_LOG(LogSpaceKit, Display, TEXT("[v6_fleet] shot %s (%s) | ships=%d chunks=%d"),
			*Shot.FileName, bWritten ? TEXT("ok") : TEXT("FAILED"), GV6Fleet.SpawnedShips.Num(), Planet->NumChunks());
		++GV6Fleet.ShotIdx;
		GV6Fleet.SubPhase = 0;
		GV6Fleet.SubClock = 0.0;
	}
}

// --- Live UE 5.8 Vulkan SM6 City Interior Streaming Showcase (-PlanetCityInteriorShowcase) ---
// Triggered without header changes via `-PlanetV6FleetShowcase -PlanetCityInteriorShowcase`
// (or `-PlanetArdenShowcase -PlanetCityInteriorShowcase`), or directly if SpaceGameMode adds a dedicated flag.

namespace SpaceCityInteriorShowcaseDetail
{
	struct FInteriorShotSpec
	{
		FString FileName;
		int32 BuildingIndex = INDEX_NONE;
		int32 FloorIndex = 0;
		FString RoomRole;
		FBox FloorLocalBoundsM = FBox(ForceInit);
		FVector EyeSiteM = FVector::ZeroVector;
		FVector TargetSiteM = FVector::ZeroVector;
		float FovDeg = 68.f;
		double SunElevDeg = 20.0;
		double SunAzimuthOffsetDeg = 155.0;
	};

	struct FCityInteriorShowcaseState
	{
		bool bInitialized = false;
		uint64 LastTickFrame = MAX_uint64;
		TWeakObjectPtr<ASpaceSite> Site;
		TArray<TWeakObjectPtr<AStaticMeshActor>> EnclosureActors;
		TArray<FInteriorShotSpec> Shots;
		int32 ShotIdx = 0;
		int32 ActiveBuildingIndex = INDEX_NONE;
		int32 SubPhase = 0; // 0 = stream building & frame camera, 1 = settle & recapture sky, 2 = await file write
		double SubClock = 0.0;
		double QuietClock = 0.0;
		bool bRecapturedSky = false;
		bool bLoggedTimeout = false;
		FString PendingPath;
		int32 ShotsCaptured = 0;
	};

	static FCityInteriorShowcaseState GInteriorShowcase;

	static int32 FindHeroBuildingIndex(
		const FSpaceCityInteriorManifest& Manifest,
		const TCHAR* PreferredArchetype,
		const int32 ExcludeIndex)
	{
		int32 BestIdx = INDEX_NONE;
		int32 BestScore = -1;
		for (int32 Pass = 0; Pass < 2 && BestIdx == INDEX_NONE; ++Pass)
		{
			const bool bMatchArchetype = (Pass == 0);
			for (int32 i = 0; i < Manifest.Buildings.Num(); ++i)
			{
				if (i == ExcludeIndex)
				{
					continue;
				}
				const FSpaceCityBuildingInterior& Bldg = Manifest.Buildings[i];
				if (!Bldg.bFullShell || Bldg.InteriorWalls.IsEmpty() || Bldg.Props.Num() <= 10 || Bldg.Rooms.IsEmpty())
				{
					continue;
				}
				if (bMatchArchetype && !Bldg.Archetype.Equals(PreferredArchetype, ESearchCase::IgnoreCase))
				{
					continue;
				}
				const int32 Score = Bldg.InteriorWalls.Num() + Bldg.Props.Num();
				if (Score > BestScore)
				{
					BestScore = Score;
					BestIdx = i;
				}
			}
		}
		return BestIdx;
	}

	static bool BuildInteriorShot(
		const FSpaceCityInteriorManifest& Manifest,
		const int32 BuildingIndex,
		const int32 RequestedFloor,
		const TArray<const TCHAR*>& PreferredRoles,
		const bool bDiagonalRight,
		const TCHAR* FileName,
		const float FovDeg,
		const double SunElevDeg,
		const double SunAzimuthOffsetDeg,
		FInteriorShotSpec& OutShot)
	{
		if (!Manifest.Buildings.IsValidIndex(BuildingIndex))
		{
			return false;
		}
		const FSpaceCityBuildingInterior& Bldg = Manifest.Buildings[BuildingIndex];

		int32 EffectiveFloor = RequestedFloor;
		bool bHasRequestedFloor = false;
		for (const FSpaceCityInteriorRoom& Rm : Bldg.Rooms)
		{
			if (Rm.FloorIndex == EffectiveFloor && Rm.LocalBoundsM.IsValid && Rm.Role != TEXT("elevator_shaft"))
			{
				bHasRequestedFloor = true;
				break;
			}
		}
		if (!bHasRequestedFloor)
		{
			EffectiveFloor = 0;
		}

		FBox FloorUnionLocal(ForceInit);
		const FSpaceCityInteriorRoom* HeroRoom = nullptr;
		for (const TCHAR* PrefRole : PreferredRoles)
		{
			for (const FSpaceCityInteriorRoom& Rm : Bldg.Rooms)
			{
				if (Rm.FloorIndex == EffectiveFloor && Rm.LocalBoundsM.IsValid && Rm.Role.Equals(PrefRole, ESearchCase::IgnoreCase))
				{
					HeroRoom = &Rm;
					break;
				}
			}
			if (HeroRoom)
			{
				break;
			}
		}

		double BestRoomArea = -1.0;
		for (const FSpaceCityInteriorRoom& Rm : Bldg.Rooms)
		{
			if (Rm.FloorIndex != EffectiveFloor || !Rm.LocalBoundsM.IsValid || Rm.Role == TEXT("elevator_shaft"))
			{
				continue;
			}
			FloorUnionLocal += Rm.LocalBoundsM;
			if (!HeroRoom)
			{
				const FVector SizeM = Rm.LocalBoundsM.GetSize();
				const double Area = SizeM.X * SizeM.Y;
				if (Area > BestRoomArea)
				{
					BestRoomArea = Area;
					HeroRoom = &Rm;
				}
			}
		}

		if (!HeroRoom || !FloorUnionLocal.IsValid)
		{
			return false;
		}

		const FBox& B = HeroRoom->LocalBoundsM;
		const double RoomW = FMath::Max(B.Max.X - B.Min.X, 2.0);
		const double RoomD = FMath::Max(B.Max.Y - B.Min.Y, 2.0);
		const double RoomH = FMath::Max(B.Max.Z - B.Min.Z, 2.6);
		const double MarginX = FMath::Min(1.35, RoomW * 0.24);
		const double MarginY = FMath::Min(1.35, RoomD * 0.24);
		const double EyeZ = B.Min.Z + FMath::Clamp(1.65, 1.35, RoomH - 0.85);
		const double TargetZ = B.Min.Z + FMath::Clamp(1.32, 1.05, RoomH * 0.36);
		const double MidX = 0.5 * (B.Min.X + B.Max.X);

		struct FLocalPose
		{
			FVector Eye;
			FVector Target;
		};
		const FLocalPose Candidates[] = {
			{ FVector(B.Min.X + MarginX, B.Min.Y + MarginY, EyeZ), FVector(B.Max.X - 0.8, B.Max.Y - 0.8, TargetZ) },
			{ FVector(B.Max.X - MarginX, B.Min.Y + MarginY, EyeZ), FVector(B.Min.X + 0.8, B.Max.Y - 0.8, TargetZ) },
			{ FVector(MidX, B.Min.Y + MarginY, EyeZ), FVector(FMath::Clamp(MidX + 0.25, B.Min.X + 0.5, B.Max.X - 0.5), B.Max.Y - 0.8, TargetZ) },
			{ FVector(B.Min.X + MarginX, B.Max.Y - MarginY, EyeZ), FVector(B.Max.X - 0.8, B.Min.Y + 0.8, TargetZ) },
			{ FVector(B.Max.X - MarginX, B.Max.Y - MarginY, EyeZ), FVector(B.Min.X + 0.8, B.Min.Y + 0.8, TargetZ) },
		};

		FVector EyeLocalM = Candidates[bDiagonalRight ? 0 : 2].Eye;
		FVector TargetLocalM = Candidates[bDiagonalRight ? 0 : 2].Target;
		double BestPoseScore = -1.0e9;

		for (int32 CandIdx = 0; CandIdx < UE_ARRAY_COUNT(Candidates); ++CandIdx)
		{
			const FLocalPose& Pose = Candidates[CandIdx];
			double MinPropDistM = 99.0;
			int32 VisProps = 0;
			const FVector2D Look2D = FVector2D(Pose.Target.X - Pose.Eye.X, Pose.Target.Y - Pose.Eye.Y).GetSafeNormal();
			for (const FSpaceCityInteriorProp& Pr : Bldg.Props)
			{
				if (Pr.FloorIndex != EffectiveFloor || !Pr.LocalBoundsM.IsValid)
				{
					continue;
				}
				if (Pr.LocalBoundsM.Max.Z >= 0.95)
				{
					const double Dx = FMath::Max3(Pr.LocalBoundsM.Min.X - Pose.Eye.X, 0.0, Pose.Eye.X - Pr.LocalBoundsM.Max.X);
					const double Dy = FMath::Max3(Pr.LocalBoundsM.Min.Y - Pose.Eye.Y, 0.0, Pose.Eye.Y - Pr.LocalBoundsM.Max.Y);
					MinPropDistM = FMath::Min(MinPropDistM, FMath::Sqrt(Dx * Dx + Dy * Dy));
				}
				if (Pr.RoomId == HeroRoom->RoomId)
				{
					const FVector2D Delta(Pr.LocalPosM.X - Pose.Eye.X, Pr.LocalPosM.Y - Pose.Eye.Y);
					const double Dist = Delta.Size();
					if (Dist >= 1.5 && Dist <= 16.0 && FVector2D::DotProduct(Delta / Dist, Look2D) > 0.40)
					{
						++VisProps;
					}
				}
			}
			const double PrefBonus = ((bDiagonalRight && CandIdx < 2) || (!bDiagonalRight && CandIdx == 2)) ? 120.0 : 0.0;
			const double PoseScore = (MinPropDistM >= 0.65 ? 1000.0 : (-2000.0 + MinPropDistM * 1000.0))
				+ static_cast<double>(VisProps) * 45.0 + MinPropDistM * 20.0 + PrefBonus;
			if (PoseScore > BestPoseScore)
			{
				BestPoseScore = PoseScore;
				EyeLocalM = Pose.Eye;
				TargetLocalM = Pose.Target;
			}
		}

		OutShot.FileName = FileName;
		OutShot.BuildingIndex = BuildingIndex;
		OutShot.FloorIndex = EffectiveFloor;
		OutShot.RoomRole = HeroRoom->Role;
		OutShot.FloorLocalBoundsM = FloorUnionLocal;
		OutShot.EyeSiteM = Bldg.BuildingLocalToSiteM(EyeLocalM);
		OutShot.TargetSiteM = Bldg.BuildingLocalToSiteM(TargetLocalM);
		OutShot.FovDeg = FovDeg;
		OutShot.SunElevDeg = SunElevDeg;
		OutShot.SunAzimuthOffsetDeg = SunAzimuthOffsetDeg;
		return true;
	}

	static void CleanupEnclosure()
	{
		for (TWeakObjectPtr<AStaticMeshActor>& WeakBox : GInteriorShowcase.EnclosureActors)
		{
			if (AStaticMeshActor* BoxActor = WeakBox.Get())
			{
				BoxActor->Destroy();
			}
		}
		GInteriorShowcase.EnclosureActors.Reset();
	}

	void Tick(FContext& Ctx, const float DeltaSeconds)
	{
		if (!Ctx.World || !Ctx.Planet || !Ctx.Camera || !Ctx.Ship)
		{
			return;
		}
		if (GInteriorShowcase.LastTickFrame == GFrameCounter)
		{
			return;
		}
		GInteriorShowcase.LastTickFrame = GFrameCounter;

		if (Ctx.Walker)
		{
			Ctx.Walker->Script = ASpaceCharacter::FCommands();
		}

		APlayerController* PC = Ctx.World->GetFirstPlayerController();

		if (!GInteriorShowcase.bInitialized)
		{
			GInteriorShowcase = FCityInteriorShowcaseState();
			GInteriorShowcase.bInitialized = true;
			GInteriorShowcase.LastTickFrame = GFrameCounter;
			Ctx.bShowcaseCameraActive = true;
			Ctx.bArdenPlacesPopulated = true;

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

			// Spawn lightweight ASpaceSite and load the Track Q6 meridian_v11 interior manifest directly.
			const FVector InitialPosCm = Ctx.AnchorGroundCm + Ctx.AnchorUp * 3500.0;
			const FRotator SiteRot = FRotationMatrix::MakeFromZX(Ctx.AnchorUp, Ctx.AnchorNorth).Rotator();
			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* SpawnedSite = Ctx.World->SpawnActor<ASpaceSite>(InitialPosCm, SiteRot, SpawnParams);
			if (!SpawnedSite || !SpawnedSite->LoadCityInteriorManifest(TEXT("meridian_v11"), true))
			{
				UE_LOG(LogSpaceKit, Error, TEXT("[city_int_showcase] failed loading meridian_v11 interior manifest: FAILED"));
				if (SpawnedSite)
				{
					SpawnedSite->Destroy();
				}
				++Ctx.TestFailures;
				UE_LOG(LogSpaceKit, Display, TEXT("[city_int_showcase] done"));
				FPlatformMisc::RequestExitWithStatus(true, 1);
				return;
			}

			GInteriorShowcase.Site = SpawnedSite;
			Ctx.ArdenStreamedActors.Add(SpawnedSite);

			const FSpaceCityInteriorManifest& Manifest = SpawnedSite->CityInteriors();
			const int32 LuxuryIdx = FindHeroBuildingIndex(Manifest, TEXT("luxury_civic_tower"), INDEX_NONE);
			const int32 TenementIdx = FindHeroBuildingIndex(Manifest, TEXT("underworld_alley_tenement"), LuxuryIdx);

			if (LuxuryIdx == INDEX_NONE || TenementIdx == INDEX_NONE)
			{
				UE_LOG(LogSpaceKit, Error, TEXT("[city_int_showcase] failed finding Luxury Tower / Underworld Tenement full shells: FAILED"));
				++Ctx.TestFailures;
				UE_LOG(LogSpaceKit, Display, TEXT("[city_int_showcase] done"));
				FPlatformMisc::RequestExitWithStatus(true, 1);
				return;
			}

			FInteriorShotSpec Shot1;
			if (BuildInteriorShot(Manifest, LuxuryIdx, 0, {TEXT("reception_lobby"), TEXT("waiting_lounge")},
				true, TEXT("city_int_live_1.png"), 68.f, 20.0, 155.0, Shot1))
			{
				GInteriorShowcase.Shots.Add(MoveTemp(Shot1));
			}

			FInteriorShotSpec Shot2;
			if (BuildInteriorShot(Manifest, LuxuryIdx, 1, {TEXT("glass_conference_room"), TEXT("executive_office")},
				false, TEXT("city_int_live_2.png"), 66.f, 19.0, 158.0, Shot2))
			{
				GInteriorShowcase.Shots.Add(MoveTemp(Shot2));
			}

			FInteriorShotSpec Shot3;
			if (BuildInteriorShot(Manifest, TenementIdx, 0, {TEXT("noodle_counter_hall"), TEXT("dim_booth_alcove")},
				true, TEXT("city_int_live_3.png"), 70.f, 18.0, 152.0, Shot3))
			{
				GInteriorShowcase.Shots.Add(MoveTemp(Shot3));
			}

			FInteriorShotSpec Shot4;
			if (BuildInteriorShot(Manifest, TenementIdx, 1, {TEXT("sleeper_squat_unit"), TEXT("tenement_corridor")},
				false, TEXT("city_int_live_4.png"), 68.f, 18.0, 156.0, Shot4))
			{
				GInteriorShowcase.Shots.Add(MoveTemp(Shot4));
			}

			UE_LOG(LogSpaceKit, Display,
				TEXT("[city_int_showcase] starting live UE 5.8 Vulkan SM6 showcase across %d interior views (Luxury=%s, Tenement=%s)"),
				GInteriorShowcase.Shots.Num(),
				*Manifest.Buildings[LuxuryIdx].BuildingId,
				*Manifest.Buildings[TenementIdx].BuildingId);
		}

		if (GInteriorShowcase.ShotIdx >= GInteriorShowcase.Shots.Num())
		{
			CleanupEnclosure();
			if (ASpaceSite* Site = GInteriorShowcase.Site.Get())
			{
				Site->ClearStreamedCityInteriors();
				if (Site->ActiveStreamedBuildingCount() != 0 || Site->ActiveStreamedComponentCount() != 0)
				{
					UE_LOG(LogSpaceKit, Error,
						TEXT("[city_int_showcase] ClearStreamedCityInteriors leaked bldgs=%d comps=%d: FAILED"),
						Site->ActiveStreamedBuildingCount(), Site->ActiveStreamedComponentCount());
					++Ctx.TestFailures;
				}
				Ctx.ArdenStreamedActors.Remove(Site);
				Site->Destroy();
			}
			GInteriorShowcase.Site.Reset();
			Ctx.bShowcaseCameraActive = false;
			if (PC && PC->GetHUD())
			{
				PC->GetHUD()->bShowHUD = true;
			}
			const bool bAllOk = (Ctx.TestFailures == 0
				&& GInteriorShowcase.Shots.Num() > 0
				&& GInteriorShowcase.ShotsCaptured == GInteriorShowcase.Shots.Num());
			UE_LOG(LogSpaceKit, Display, TEXT("[city_int_showcase] captured %d/%d live UE 5.8 city interior shots | %s"),
				GInteriorShowcase.ShotsCaptured, GInteriorShowcase.Shots.Num(),
				bAllOk ? TEXT("all checks passed") : TEXT("some checks FAILED"));
			UE_LOG(LogSpaceKit, Display, TEXT("[city_int_showcase] done"));
			FPlatformMisc::RequestExitWithStatus(true, bAllOk ? 0 : 1);
			return;
		}

		ASpaceSite* Site = GInteriorShowcase.Site.Get();
		if (!Site)
		{
			return;
		}

		const FInteriorShotSpec& Shot = GInteriorShowcase.Shots[GInteriorShowcase.ShotIdx];
		const FSpaceCityBuildingInterior& Bldg = Site->CityInteriors().Buildings[Shot.BuildingIndex];
		GInteriorShowcase.SubClock += DeltaSeconds;

		if (GInteriorShowcase.SubPhase == 0)
		{
			CleanupEnclosure();

			// Align Site so the active building's ground center sits cleanly 35 m above the highland anchor
			// (100% upright, zero terrain/tree clipping, instant planet chunk settling).
			const FQuat SiteQuat = FRotationMatrix::MakeFromZX(Ctx.AnchorUp, Ctx.AnchorNorth).ToQuat();
			const FVector AnchorTargetWorldCm = Ctx.AnchorGroundCm + Ctx.AnchorUp * 3500.0;
			const FVector BldgLocalCm = ASpaceSite::SiteLocalCm(Bldg.WorldCenterM, true);
			const FVector SiteOriginCm = AnchorTargetWorldCm - SiteQuat.RotateVector(BldgLocalCm);
			Site->SetActorLocationAndRotation(SiteOriginCm, SiteQuat.Rotator());

			if (GInteriorShowcase.ActiveBuildingIndex != Shot.BuildingIndex)
			{
				Site->ClearStreamedCityInteriors();
				Site->UpdateCityInteriorStreaming(Site->ToWorld(Bldg.WorldCenterM));
				GInteriorShowcase.ActiveBuildingIndex = Shot.BuildingIndex;

				const int32 StreamedBldgs = Site->ActiveStreamedBuildingCount();
				const int32 StreamedComps = Site->ActiveStreamedComponentCount();
				if (StreamedBldgs < 1 || StreamedComps < 25)
				{
					UE_LOG(LogSpaceKit, Error,
						TEXT("[city_int_showcase] building '%s' streamed insufficient geometry (bldgs=%d, comps=%d): FAILED"),
						*Bldg.BuildingId, StreamedBldgs, StreamedComps);
					++Ctx.TestFailures;
				}
				else
				{
					UE_LOG(LogSpaceKit, Display,
						TEXT("[city_int_showcase] streamed '%s' (%s): bldgs=%d comps=%d"),
						*Bldg.BuildingId, *Bldg.Archetype, StreamedBldgs, StreamedComps);
				}
			}

			// Spawn lightweight architectural floor/ceiling/3-wall room enclosure for the active floor
			// (front Min.Y left open for sunlit golden-hour entrance illumination).
			UStaticMesh* CubeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
			const bool bIsUnderworld = Bldg.Theme.Equals(TEXT("underworld_grunge"), ESearchCase::IgnoreCase) || Bldg.Seediness >= 0.62;
			UMaterialInterface* FloorMat = LoadObject<UMaterialInterface>(nullptr,
				bIsUnderworld
					? TEXT("/Game/Materials/PBR/Instances/MI_PBR_ConcreteBrutalist.MI_PBR_ConcreteBrutalist")
					: TEXT("/Game/Materials/PBR/Instances/MI_PBR_LimestoneClad.MI_PBR_LimestoneClad"));
			UMaterialInterface* ShellWallMat = LoadObject<UMaterialInterface>(nullptr,
				bIsUnderworld
					? TEXT("/Game/Materials/PBR/Instances/MI_PBR_DarkSlateMetal.MI_PBR_DarkSlateMetal")
					: TEXT("/Game/Materials/PBR/Instances/MI_PBR_InteriorPlaster.MI_PBR_InteriorPlaster"));

			auto SpawnEnclosureBox = [&](const FVector& LocalCenterM, const FVector& SizeM, UMaterialInterface* Mat)
			{
				if (!CubeMesh || SizeM.X < 0.05 || SizeM.Y < 0.05 || SizeM.Z < 0.05)
				{
					return;
				}
				const FVector CenterSiteM = Bldg.BuildingLocalToSiteM(LocalCenterM);
				const FVector WorldPosCm = Site->ToWorld(CenterSiteM);
				const FRotator WorldRot = (Site->GetActorQuat() * FQuat(FRotator(0.0, -Bldg.YawDeg, 0.0))).Rotator();
				FActorSpawnParameters BoxSpawn;
				BoxSpawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				AStaticMeshActor* BoxActor = Ctx.World->SpawnActor<AStaticMeshActor>(WorldPosCm, WorldRot, BoxSpawn);
				if (BoxActor && BoxActor->GetStaticMeshComponent())
				{
					BoxActor->SetMobility(EComponentMobility::Movable);
					UStaticMeshComponent* MeshComp = BoxActor->GetStaticMeshComponent();
					MeshComp->SetStaticMesh(CubeMesh);
					if (Mat)
					{
						MeshComp->SetMaterial(0, Mat);
					}
					BoxActor->SetActorScale3D(SizeM);
					MeshComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
					MeshComp->SetCastShadow(true);
					GInteriorShowcase.EnclosureActors.Add(BoxActor);
				}
			};

			const FBox& FB = Shot.FloorLocalBoundsM;
			const double SpanX = (FB.Max.X - FB.Min.X) + 0.60;
			const double SpanY = (FB.Max.Y - FB.Min.Y) + 0.60;
			const double SpanZ = FMath::Max(FB.Max.Z - FB.Min.Z, 3.0);
			const double MidX = 0.5 * (FB.Min.X + FB.Max.X);
			const double MidY = 0.5 * (FB.Min.Y + FB.Max.Y);
			const double MidZ = FB.Min.Z + 0.5 * SpanZ;

			// Floor slab (top surface flush at FB.Min.Z - 0.01 m) & ceiling slab (bottom flush at FB.Max.Z + 0.02 m).
			SpawnEnclosureBox(FVector(MidX, MidY, FB.Min.Z - 0.11), FVector(SpanX, SpanY, 0.20), FloorMat);
			SpawnEnclosureBox(FVector(MidX, MidY, FB.Max.Z + 0.12), FVector(SpanX, SpanY, 0.20), ShellWallMat);
			// Left, Right, and Back perimeter shell walls (front Min.Y left open for natural daylight + sky view).
			SpawnEnclosureBox(FVector(FB.Min.X - 0.18, MidY, MidZ), FVector(0.24, SpanY, SpanZ + 0.04), ShellWallMat);
			SpawnEnclosureBox(FVector(FB.Max.X + 0.18, MidY, MidZ), FVector(0.24, SpanY, SpanZ + 0.04), ShellWallMat);
			SpawnEnclosureBox(FVector(MidX, FB.Max.Y + 0.18, MidZ), FVector(SpanX, 0.24, SpanZ + 0.04), ShellWallMat);

			// Position camera inside the active streamed room.
			const FVector EyeCm = Site->ToWorld(Shot.EyeSiteM);
			const FVector TargetCm = Site->ToWorld(Shot.TargetSiteM);
			const FVector EyeUp = Site->GetActorUpVector().GetSafeNormal();
			const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
			Ctx.Camera->SetActorLocationAndRotation(EyeCm, FRotationMatrix::MakeFromXZ(LookDir, EyeUp).Rotator());
			Ctx.Camera->GetCameraComponent()->SetFieldOfView(Shot.FovDeg);
			if (PC && PC->GetViewTarget() != Ctx.Camera)
			{
				PC->SetViewTarget(Ctx.Camera);
			}

			// Warm golden-hour daylight angled into the open front lobby/window alongside streamed interior point lights.
			const auto ToPlanetDir = [](const FVector& V)
			{
				return planet::normalized(planet::Vec3d(V.X, -V.Y, V.Z));
			};
			const planet::Vec3d UpPlanet = ToPlanetDir(EyeUp);
			const planet::Vec3d LookPlanet = ToPlanetDir(LookDir);
			planet::Vec3d LookFlat = LookPlanet - UpPlanet * planet::dot(LookPlanet, UpPlanet);
			LookFlat = (planet::length(LookFlat) < 1e-4) ? ToPlanetDir(Site->GetActorForwardVector()) : planet::normalized(LookFlat);
			const planet::Vec3d RightPlanet = planet::normalized(planet::cross(LookFlat, UpPlanet));
			const double AzRad = FMath::DegreesToRadians(Shot.SunAzimuthOffsetDeg);
			const double ElRad = FMath::DegreesToRadians(Shot.SunElevDeg);
			const planet::Vec3d SunHoriz = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
			const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));
			Ctx.SunPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm) + ToSun * ASpaceSky::SunDistanceM;
			Ctx.ViewPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm);

			GInteriorShowcase.SubPhase = 1;
			GInteriorShowcase.SubClock = 0.0;
			GInteriorShowcase.QuietClock = 0.0;
			GInteriorShowcase.bRecapturedSky = false;
			GInteriorShowcase.bLoggedTimeout = false;
		}
		else if (GInteriorShowcase.SubPhase == 1)
		{
			if (!GInteriorShowcase.bRecapturedSky && GInteriorShowcase.SubClock >= 0.5 && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->RecaptureSky();
				GInteriorShowcase.bRecapturedSky = true;
			}
			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GInteriorShowcase.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bReady = GInteriorShowcase.SubClock >= 1.5 && !bCompiling && Ctx.Planet->IsSettled() && Ctx.Planet->NumChunks() > 20;
			GInteriorShowcase.QuietClock = bReady ? (GInteriorShowcase.QuietClock + DeltaSeconds) : 0.0;
			const bool bTimedOut = GInteriorShowcase.SubClock > 120.0;
			if (bTimedOut && !GInteriorShowcase.bLoggedTimeout)
			{
				GInteriorShowcase.bLoggedTimeout = true;
				UE_LOG(LogSpaceKit, Warning, TEXT("[city_int_showcase] %s: settle cap reached after %.0f s"),
					*Shot.FileName, GInteriorShowcase.SubClock);
			}
			if (GInteriorShowcase.QuietClock >= 3.0 || bTimedOut)
			{
				GInteriorShowcase.PendingPath = Ctx.ShotDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*Ctx.ShotDir, true);
				IFileManager::Get().Delete(*GInteriorShowcase.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GInteriorShowcase.PendingPath, false, false);
				GInteriorShowcase.SubPhase = 2;
				GInteriorShowcase.SubClock = 0.0;
			}
		}
		else if (GInteriorShowcase.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GInteriorShowcase.PendingPath) > 0;
			if (!bWritten && GInteriorShowcase.SubClock < 20.0)
			{
				return;
			}
			if (bWritten)
			{
				++GInteriorShowcase.ShotsCaptured;
			}
			else
			{
				++Ctx.TestFailures;
			}
			UE_LOG(LogSpaceKit, Display,
				TEXT("[city_int_showcase] shot %s (%s) | bldg=%s (%s) floor=%d room=%s | streamed_bldgs=%d streamed_comps=%d | chunks=%d"),
				*Shot.FileName, bWritten ? TEXT("ok") : TEXT("FAILED"),
				*Bldg.BuildingId, *Bldg.Archetype, Shot.FloorIndex, *Shot.RoomRole,
				Site->ActiveStreamedBuildingCount(), Site->ActiveStreamedComponentCount(),
				Ctx.Planet->NumChunks());
			++GInteriorShowcase.ShotIdx;
			GInteriorShowcase.SubPhase = 0;
			GInteriorShowcase.SubClock = 0.0;
		}
	}
}

// --- Live UE 5.8 Vulkan SM6 Full-City Showcases (-PlanetMeridianLiveShowcase & -PlanetMosKarranLiveShowcase) ---
// Triggered without header changes via `-PlanetV6FleetShowcase -PlanetMeridianLiveShowcase`
// or `-PlanetV6FleetShowcase -PlanetMosKarranLiveShowcase`.

namespace SpaceLiveCityShowcaseDetail
{
	struct FLiveCityShot
	{
		FString FileName;
		FString Description;
		FVector AnchorSiteM = FVector::ZeroVector;
		FVector EyeSiteM = FVector::ZeroVector;
		FVector TargetSiteM = FVector::ZeroVector;
		FVector StreamFocusSiteM = FVector::ZeroVector;
		TArray<TPair<FVector, FVector>> CandidateEyeTargetSiteM;
		FString InteriorRoomDebug;
		bool bHasStreamFocus = false;
		bool bRequireStreamedInterior = false;
		double ElevationAboveGroundCm = 4000.0;
		float FovDeg = 64.f;
		double SunElevDeg = 26.0;
		double SunAzimuthOffsetDeg = -115.0;
	};

	struct FLiveCityState
	{
		bool bInitialized = false;
		uint64 LastTickFrame = MAX_uint64;
		ECityMode Mode = ECityMode::Meridian;
		FString LogTag;
		FVector AnchorGroundCm = FVector::ZeroVector;
		FVector AnchorUp = FVector::UpVector;
		FVector AnchorNorth = FVector::ForwardVector;
		TWeakObjectPtr<ASpaceSite> Site;
		TWeakObjectPtr<AStaticMeshActor> GroundSkirt;
		TArray<FLiveCityShot> Shots;
		int32 ShotIdx = 0;
		int32 SubPhase = 0; // 0 = align site, stream interiors & frame camera, 1 = settle, 2 = await write
		double SubClock = 0.0;
		double QuietClock = 0.0;
		bool bRecapturedSky = false;
		bool bLoggedTimeout = false;
		FString PendingPath;
		int32 ShotsCaptured = 0;
	};

	static FLiveCityState GLiveCity;

	static bool ReadJsonVec3(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, FVector& OutVec)
	{
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (!Obj.IsValid() || !Obj->TryGetArrayField(Field, Arr) || !Arr || Arr->Num() < 3)
		{
			return false;
		}
		OutVec = FVector((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber(), (*Arr)[2]->AsNumber());
		return true;
	}

	static bool ReadJsonVec2(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, FVector2D& OutVec)
	{
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (!Obj.IsValid() || !Obj->TryGetArrayField(Field, Arr) || !Arr || Arr->Num() < 2)
		{
			return false;
		}
		OutVec = FVector2D((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber());
		return true;
	}

	static float FovFromLensMm(const double LensMm, const float MinFov, const float MaxFov)
	{
		const float Raw = static_cast<float>(FMath::RadiansToDegrees(2.0 * FMath::Atan(18.0 / FMath::Max(LensMm, 8.0))));
		return FMath::Clamp(Raw, MinFov, MaxFov);
	}

	static void FindFlatPlanetAnchor(
		APlanetActor* TargetPlanet,
		const FVector& FallbackGroundCm,
		const FVector& FallbackUp,
		const FVector& FallbackNorth,
		FVector& OutGroundCm,
		FVector& OutUp,
		FVector& OutNorth)
	{
		if (!TargetPlanet)
		{
			OutGroundCm = FallbackGroundCm;
			OutUp = FallbackUp;
			OutNorth = FallbackNorth;
			return;
		}
		const planet::TerrainModel& TModel = TargetPlanet->Terrain();
		const double RadM = TModel.radiusM();
		const double StepRad = 220.0 / FMath::Max(RadM, 1000.0);
		planet::Vec3d BestDir(1.0, 0.0, 0.0);
		double BestSlope = 1.0e9;
		bool bFoundAny = false;

		for (int32 LatIdx = -3; LatIdx <= 3; ++LatIdx)
		{
			const double Lat = static_cast<double>(LatIdx) * 0.22;
			const double CosLat = FMath::Cos(Lat);
			const double SinLat = FMath::Sin(Lat);
			for (int32 LonIdx = 0; LonIdx < 16; ++LonIdx)
			{
				const double Lon = static_cast<double>(LonIdx) * (2.0 * PI / 16.0);
				const planet::Vec3d Dir = planet::normalized(planet::Vec3d(CosLat * FMath::Cos(Lon), CosLat * FMath::Sin(Lon), SinLat));
				const double H0 = TModel.heightAt(Dir);
				if (H0 <= 2.0)
				{
					continue;
				}
				const planet::Vec3d Pole = FMath::Abs(Dir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
				const planet::Vec3d North = planet::normalized(planet::cross(Dir, planet::normalized(planet::cross(Pole, Dir))));
				const planet::Vec3d East = planet::normalized(planet::cross(North, Dir));
				const double S1 = FMath::Abs(TModel.heightAt(planet::normalized(Dir + North * StepRad)) - H0);
				const double S2 = FMath::Abs(TModel.heightAt(planet::normalized(Dir - North * StepRad)) - H0);
				const double S3 = FMath::Abs(TModel.heightAt(planet::normalized(Dir + East * StepRad)) - H0);
				const double S4 = FMath::Abs(TModel.heightAt(planet::normalized(Dir - East * StepRad)) - H0);
				const double MaxSlope = FMath::Max(FMath::Max(S1, S2), FMath::Max(S3, S4));
				if (MaxSlope < BestSlope)
				{
					BestSlope = MaxSlope;
					BestDir = Dir;
					bFoundAny = true;
				}
			}
		}

		if (!bFoundAny)
		{
			OutGroundCm = FallbackGroundCm;
			OutUp = FallbackUp;
			OutNorth = FallbackNorth;
			return;
		}
		const double BestH = TModel.heightAt(BestDir);
		OutGroundCm = TargetPlanet->FromPlanetM(BestDir * (RadM + BestH));
		OutUp = TargetPlanet->UpAt(OutGroundCm).GetSafeNormal();
		const planet::Vec3d Pole = FMath::Abs(BestDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
		const planet::Vec3d NorthVec = planet::cross(BestDir, planet::normalized(planet::cross(Pole, BestDir)));
		OutNorth = PlanetUnreal::Direction(NorthVec).GetSafeNormal();
	}

	static void CleanupSkirt()
	{
		if (AStaticMeshActor* Skirt = GLiveCity.GroundSkirt.Get())
		{
			Skirt->Destroy();
		}
		GLiveCity.GroundSkirt.Reset();
	}

	static bool BuildStreamedInteriorRoomShot(
		const ASpaceSite* Site,
		const bool bIsKharis,
		FLiveCityShot& InOutShot)
	{
		if (!Site || !Site->HasCityInteriorManifest())
		{
			return false;
		}
		const FSpaceCityBuildingInterior* BestBldg = nullptr;
		const FSpaceCityInteriorRoom* BestRoom = nullptr;
		double BestScore = -1.0e9;

		for (const FSpaceCityBuildingInterior& Bldg : Site->CityInteriors().Buildings)
		{
			if (!Bldg.bFullShell || Bldg.InteriorWalls.Num() < 4 || Bldg.Props.Num() < 12 || Bldg.Rooms.IsEmpty())
			{
				continue;
			}
			if (Bldg.ShellPartId.Contains(TEXT("street"), ESearchCase::IgnoreCase)
				|| Bldg.ShellPartId.Contains(TEXT("road"), ESearchCase::IgnoreCase)
				|| Bldg.ShellPartId.Contains(TEXT("plinth"), ESearchCase::IgnoreCase)
				|| Bldg.ShellPartId.Contains(TEXT("alley"), ESearchCase::IgnoreCase))
			{
				continue;
			}

			int32 Floor0Doors = 0;
			for (const FSpaceCityInteriorDoor& Dr : Bldg.InteriorDoors)
			{
				if (Dr.FloorIndex == 0)
				{
					++Floor0Doors;
				}
			}

			for (const FSpaceCityInteriorRoom& Rm : Bldg.Rooms)
			{
				if (Rm.FloorIndex != 0 || !Rm.LocalBoundsM.IsValid || Rm.Role == TEXT("elevator_shaft"))
				{
					continue;
				}
				const FVector RmSize = Rm.LocalBoundsM.GetSize();
				if (RmSize.X < 5.0 || RmSize.Y < 5.0 || RmSize.Z < 2.8)
				{
					continue;
				}

				int32 RoomRealProps = 0;
				int32 RoomAllProps = 0;
				for (const FSpaceCityInteriorProp& Pr : Bldg.Props)
				{
					if (Pr.FloorIndex == 0 && Pr.RoomId == Rm.RoomId)
					{
						++RoomAllProps;
						if (!Pr.PartId.StartsWith(TEXT("arch_")))
						{
							++RoomRealProps;
						}
					}
				}
				if (RoomAllProps < 4)
				{
					continue;
				}

				double Score = static_cast<double>(RoomRealProps) * 400.0
					+ static_cast<double>(RoomAllProps) * 120.0
					+ static_cast<double>(Floor0Doors) * 200.0
					+ FMath::Min(RmSize.X * RmSize.Y, 160.0) * 5.0;
				if (Bldg.ShellPartId.Contains(TEXT("interior"), ESearchCase::IgnoreCase))
				{
					Score += 8000.0;
				}
				if (bIsKharis)
				{
					if (Rm.Role.Contains(TEXT("cantina"), ESearchCase::IgnoreCase)
						|| Rm.Role.Contains(TEXT("bazaar"), ESearchCase::IgnoreCase)
						|| Rm.Role.Contains(TEXT("hall"), ESearchCase::IgnoreCase))
					{
						Score += 3000.0;
					}
					if (Bldg.Archetype.Contains(TEXT("cantina"), ESearchCase::IgnoreCase))
					{
						Score += 1500.0;
					}
					if (Bldg.ShellPartId.Contains(TEXT("cantina"), ESearchCase::IgnoreCase))
					{
						Score += 1000.0;
					}
				}
				else
				{
					if (Rm.Role.Contains(TEXT("lobby"), ESearchCase::IgnoreCase)
						|| Rm.Role.Contains(TEXT("reception"), ESearchCase::IgnoreCase)
						|| Rm.Role.Contains(TEXT("cafe"), ESearchCase::IgnoreCase)
						|| Rm.Role.Contains(TEXT("cantina"), ESearchCase::IgnoreCase)
						|| Rm.Role.Contains(TEXT("lounge"), ESearchCase::IgnoreCase)
						|| Rm.Role.Contains(TEXT("corridor"), ESearchCase::IgnoreCase))
					{
						Score += 3000.0;
					}
				}

				if (Score > BestScore)
				{
					BestScore = Score;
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
		const double MarginX = FMath::Min(1.35, RoomW * 0.22);
		const double MarginY = FMath::Min(1.35, RoomD * 0.22);
		const double EyeZ = B.Min.Z + FMath::Clamp(1.65, 1.35, RoomH - 0.85);
		const double TargetZ = B.Min.Z + FMath::Clamp(1.28, 1.05, RoomH * 0.36);
		const double MidX = 0.5 * (B.Min.X + B.Max.X);

		struct FRawCand
		{
			FVector EyeLocal;
			FVector BaseTargetLocal;
		};
		const FRawCand RawCands[] = {
			{ FVector(B.Min.X + MarginX, B.Min.Y + MarginY, EyeZ), FVector(B.Max.X - 0.9, B.Max.Y - 0.9, TargetZ) },
			{ FVector(B.Max.X - MarginX, B.Min.Y + MarginY, EyeZ), FVector(B.Min.X + 0.9, B.Max.Y - 0.9, TargetZ) },
			{ FVector(B.Min.X + MarginX, B.Max.Y - MarginY, EyeZ), FVector(B.Max.X - 0.9, B.Min.Y + 0.9, TargetZ) },
			{ FVector(B.Max.X - MarginX, B.Max.Y - MarginY, EyeZ), FVector(B.Min.X + 0.9, B.Min.Y + 0.9, TargetZ) },
			{ FVector(MidX, B.Min.Y + MarginY, EyeZ), FVector(MidX, B.Max.Y - 0.9, TargetZ) },
			{ FVector(MidX, B.Max.Y - MarginY, EyeZ), FVector(MidX, B.Min.Y + 0.9, TargetZ) },
		};

		struct FScoredCand
		{
			double Score = -1.0e9;
			FVector EyeSiteM = FVector::ZeroVector;
			FVector TargetSiteM = FVector::ZeroVector;
		};
		TArray<FScoredCand> Scored;
		Scored.Reserve(UE_ARRAY_COUNT(RawCands));

		for (const FRawCand& Rc : RawCands)
		{
			double MinPropDistM = 99.0;
			for (const FSpaceCityInteriorProp& Pr : BestBldg->Props)
			{
				if (Pr.FloorIndex != 0 || !Pr.LocalBoundsM.IsValid || Pr.LocalBoundsM.Max.Z < 0.95)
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

			for (const FSpaceCityInteriorProp& Pr : BestBldg->Props)
			{
				if (Pr.FloorIndex != 0 || Pr.RoomId != BestRoom->RoomId)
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

			for (const FSpaceCityInteriorDoor& Dr : BestBldg->InteriorDoors)
			{
				if (Dr.FloorIndex != 0)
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

			FScoredCand Entry;
			Entry.Score = (MinPropDistM >= 0.75 ? 1000.0 : (-2000.0 + MinPropDistM * 1000.0))
				+ static_cast<double>(VisProps) * 50.0
				+ static_cast<double>(VisDoors) * 120.0
				+ MinPropDistM * 25.0;
			Entry.EyeSiteM = BestBldg->BuildingLocalToSiteM(Rc.EyeLocal);
			Entry.TargetSiteM = BestBldg->BuildingLocalToSiteM(FinalTargetLocal);
			Scored.Add(Entry);
		}

		Scored.Sort([](const FScoredCand& Lhs, const FScoredCand& Rhs) { return Lhs.Score > Rhs.Score; });

		InOutShot.CandidateEyeTargetSiteM.Reset();
		for (const FScoredCand& Entry : Scored)
		{
			InOutShot.CandidateEyeTargetSiteM.Add(TPair<FVector, FVector>(Entry.EyeSiteM, Entry.TargetSiteM));
		}
		InOutShot.AnchorSiteM = BestBldg->WorldCenterM;
		InOutShot.EyeSiteM = Scored[0].EyeSiteM;
		InOutShot.TargetSiteM = Scored[0].TargetSiteM;
		InOutShot.StreamFocusSiteM = BestBldg->WorldCenterM;
		InOutShot.bHasStreamFocus = true;
		InOutShot.bRequireStreamedInterior = true;
		InOutShot.FovDeg = 72.f;
		InOutShot.InteriorRoomDebug = FString::Printf(
			TEXT("bldg=%s part=%s room=%s (%.1fx%.1fx%.1fm)"),
			*BestBldg->BuildingId, *BestBldg->ShellPartId, *BestRoom->Role, RoomW, RoomD, RoomH);
		return true;
	}

	static void BuildMeridianLiveShots(
		const ASpaceSite* Site,
		const TSharedPtr<FJsonObject>& Report,
		TArray<FLiveCityShot>& OutShots)
	{
		OutShots.Reset();

		if (FParse::Param(FCommandLine::Get(), TEXT("MeridianV32Plazas")))
		{
			// 4 live UE 5.8 Vulkan SM6 Port Meridian v3.2 Flat-Terraced Plazas proof shots
			// matching `Tools/blender/render_meridian_seam_before_after.py` 1:1.
			{
				FLiveCityShot Shot;
				Shot.FileName = TEXT("meridian_v32_1.png");
				Shot.Description = TEXT("East Foundry Wedges Overview (Flat Stepped Civic Terraces & Connected Roads)");
				Shot.AnchorSiteM = FVector(1969.0, -263.0, 11.30);
				Shot.EyeSiteM = FVector(1912.0, -310.0, 11.30 + 44.0);
				Shot.TargetSiteM = FVector(1969.0, -263.0, 11.30 + 3.5);
				Shot.ElevationAboveGroundCm = 14000.0;
				Shot.FovDeg = FovFromLensMm(30.0, 45.f, 75.f);
				Shot.SunElevDeg = 32.0;
				Shot.SunAzimuthOffsetDeg = -115.0;
				OutShots.Add(MoveTemp(Shot));
			}
			{
				FLiveCityShot Shot;
				Shot.FileName = TEXT("meridian_v32_2.png");
				Shot.Description = TEXT("East Foundry Flat Terraces, Retaining Walls, Balustrades & Stairs Close-Up");
				Shot.AnchorSiteM = FVector(1982.0, -266.0, 11.40);
				Shot.EyeSiteM = FVector(1936.0, -298.0, 11.40 + 22.0);
				Shot.TargetSiteM = FVector(1982.0, -266.0, 11.40 + 2.0);
				Shot.ElevationAboveGroundCm = 12000.0;
				Shot.FovDeg = FovFromLensMm(32.0, 45.f, 75.f);
				Shot.SunElevDeg = 32.0;
				Shot.SunAzimuthOffsetDeg = -115.0;
				OutShots.Add(MoveTemp(Shot));
			}
			{
				// Anchored to live grounded marble fountain centerpiece in East Foundry (1963.0, -263.0, 11.40).
				const FVector HeroCenter(1963.0, -263.0, 11.40);
				FLiveCityShot Shot;
				Shot.FileName = TEXT("meridian_v32_3.png");
				Shot.Description = TEXT("Eye-Level (1.68m) Plaza Court with Grounded Marble Fountain & Stepped Stairs");
				Shot.AnchorSiteM = HeroCenter;
				Shot.EyeSiteM = FVector(HeroCenter.X - 11.5, HeroCenter.Y - 8.5, HeroCenter.Z + 1.68);
				Shot.TargetSiteM = FVector(HeroCenter.X, HeroCenter.Y, HeroCenter.Z + 1.95);
				Shot.ElevationAboveGroundCm = 12000.0;
				Shot.FovDeg = FovFromLensMm(28.0, 45.f, 75.f);
				Shot.SunElevDeg = 30.0;
				Shot.SunAzimuthOffsetDeg = -115.0;
				OutShots.Add(MoveTemp(Shot));
			}
			{
				FLiveCityShot Shot;
				Shot.FileName = TEXT("meridian_v32_4.png");
				Shot.Description = TEXT("Wide Port Meridian Overview — West Harbor-Ridge Stepped Civic Terraces");
				Shot.AnchorSiteM = FVector(-1640.0, 535.0, 27.40);
				Shot.EyeSiteM = FVector(-1695.0, 470.0, 27.40 + 46.0);
				Shot.TargetSiteM = FVector(-1640.0, 535.0, 27.40 + 3.5);
				Shot.ElevationAboveGroundCm = 14000.0;
				Shot.FovDeg = FovFromLensMm(30.0, 45.f, 75.f);
				Shot.SunElevDeg = 30.0;
				Shot.SunAzimuthOffsetDeg = -115.0;
				OutShots.Add(MoveTemp(Shot));
			}
			return;
		}

		// 1. Rich Civic / Grand Boulevard Plaza hero human-eye shot (stepped cleanly past foreground kiosk onto open promenade)
		{
			FVector SpotPosM(313.01, 370.31, 3.42);
			FVector SpotDir(-0.999, 0.036, 0.0);
			const TSharedPtr<FJsonObject>* PlayerSpots = nullptr;
			if (Report.IsValid() && Report->TryGetObjectField(TEXT("player_spots"), PlayerSpots) && PlayerSpots && PlayerSpots->IsValid())
			{
				for (const TCHAR* Key : {TEXT("scifi_grand_promenade"), TEXT("capitol_plaza"), TEXT("arrivals")})
				{
					const TSharedPtr<FJsonObject>* SpotObj = nullptr;
					FVector ParsedPos;
					if ((*PlayerSpots)->TryGetObjectField(Key, SpotObj) && SpotObj && ReadJsonVec3(*SpotObj, TEXT("point"), ParsedPos))
					{
						SpotPosM = ParsedPos;
						FVector ParsedFacing;
						if (ReadJsonVec3(*SpotObj, TEXT("facing"), ParsedFacing) && ParsedFacing.SizeSquared2D() > 1.0e-4)
						{
							SpotDir = FVector(ParsedFacing.X, ParsedFacing.Y, 0.0).GetSafeNormal();
						}
						break;
					}
				}
			}
			// Right vector in Site XY (verified: tram sits at +right, foreground ticket kiosk at fwd=+5.8m, right=-1.5m).
			const FVector RightDir = FVector(SpotDir.Y, -SpotDir.X, 0.0).GetSafeNormal();
			const FVector ClearPromenadePosM = SpotPosM + SpotDir * 8.2 + RightDir * 0.9;

			FLiveCityShot Shot;
			Shot.FileName = TEXT("meridian_live_1.png");
			Shot.Description = TEXT("Grand Boulevard Plaza (+2.05m open promenade)");
			Shot.AnchorSiteM = ClearPromenadePosM;
			Shot.EyeSiteM = ClearPromenadePosM + FVector(0.0, 0.0, 2.05);
			Shot.TargetSiteM = SpotPosM + SpotDir * 64.0 + RightDir * 1.2 + FVector(0.0, 0.0, 9.5);
			Shot.ElevationAboveGroundCm = 4500.0;
			Shot.FovDeg = 64.f;
			Shot.SunElevDeg = 28.0;
			Shot.SunAzimuthOffsetDeg = -118.0;
			OutShots.Add(MoveTemp(Shot));
		}

		// 2. Seedy / Industrial Foundry or Cinderhook alley looking through real overhead steel catwalks
		{
			FVector CatOriginM(1875.7, -142.45, 7.42);
			double AlleyYawDeg = 274.5;
			double CatZM = 11.27;
			const TArray<TSharedPtr<FJsonValue>>* Catwalks = nullptr;
			if (Report.IsValid() && Report->TryGetArrayField(TEXT("v11_catwalk_anchors"), Catwalks) && Catwalks)
			{
				int32 BestScore = -1;
				for (const TSharedPtr<FJsonValue>& Val : *Catwalks)
				{
					const TSharedPtr<FJsonObject> Obj = Val.IsValid() ? Val->AsObject() : nullptr;
					FVector2D Org2D;
					if (!Obj.IsValid() || !ReadJsonVec2(Obj, TEXT("origin"), Org2D))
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

					int32 Score = 0;
					if (bUpperTier) { Score += 40; }
					if (bHasStairs) { Score += 20; }
					if (District.Contains(TEXT("foundry"), ESearchCase::IgnoreCase)
						|| Neighborhood.Contains(TEXT("foundry"), ESearchCase::IgnoreCase)
						|| Neighborhood.Contains(TEXT("cinder"), ESearchCase::IgnoreCase))
					{
						Score += 30;
					}
					if (Seediness >= 0.50) { Score += 15; }
					if (Score > BestScore)
					{
						BestScore = Score;
						CatOriginM = FVector(Org2D.X, Org2D.Y, SurfZ);
						CatZM = CurCatZ;
						AlleyYawDeg = CurYaw;
					}
				}
			}

			const double AlleyRad = FMath::DegreesToRadians(AlleyYawDeg);
			const FVector AlleyDir(FMath::Cos(AlleyRad), FMath::Sin(AlleyRad), 0.0);

			FLiveCityShot Shot;
			Shot.FileName = TEXT("meridian_live_2.png");
			Shot.Description = TEXT("Foundry/Industrial Alley Overhead Catwalks");
			Shot.AnchorSiteM = CatOriginM;
			Shot.EyeSiteM = FVector(CatOriginM.X, CatOriginM.Y, CatOriginM.Z + 1.72) - AlleyDir * 14.0;
			Shot.TargetSiteM = FVector(CatOriginM.X, CatOriginM.Y, CatZM + 0.65) + AlleyDir * 12.0;
			Shot.ElevationAboveGroundCm = 4500.0;
			Shot.FovDeg = 68.f;
			Shot.SunElevDeg = 22.0;
			Shot.SunAzimuthOffsetDeg = -105.0;
			OutShots.Add(MoveTemp(Shot));
		}

		// 3. Inside live-streamed Tier-2 furnished ground-floor lobby/hall (~1.65 m eye height, clear of walls & props)
		{
			FLiveCityShot Shot;
			Shot.FileName = TEXT("meridian_live_3.png");
			Shot.Description = TEXT("Inside Streamed Tier-2 Furnished Lobby/Hall");
			Shot.ElevationAboveGroundCm = 4500.0;
			Shot.FovDeg = 72.f;
			Shot.SunElevDeg = 24.0;
			Shot.SunAzimuthOffsetDeg = 148.0;
			if (!BuildStreamedInteriorRoomShot(Site, false, Shot))
			{
				Shot.AnchorSiteM = FVector(12.51, 321.13, 3.42);
				Shot.EyeSiteM = FVector(12.51, 321.13, 5.12);
				Shot.TargetSiteM = FVector(12.51, 345.0, 5.12);
			}
			OutShots.Add(MoveTemp(Shot));
		}

		// 4. Elevated 3/4 city-block overview proving dense real blocks with zero empty voids
		{
			FVector FocusM(-1755.0, 342.0, 27.42);
			const TSharedPtr<FJsonObject>* NbAnchors = nullptr;
			if (Report.IsValid() && Report->TryGetObjectField(TEXT("v10_neighborhood_anchors"), NbAnchors) && NbAnchors && NbAnchors->IsValid())
			{
				for (const TCHAR* Key : {TEXT("gradient_aerial_corridor"), TEXT("midtier_transition_market"), TEXT("rich_civic_plaza")})
				{
					const TSharedPtr<FJsonObject>* AnchObj = nullptr;
					FVector2D Org2D;
					if ((*NbAnchors)->TryGetObjectField(Key, AnchObj) && AnchObj && ReadJsonVec2(*AnchObj, TEXT("origin"), Org2D))
					{
						double SurfZ = 27.42;
						(*AnchObj)->TryGetNumberField(TEXT("surf_z"), SurfZ);
						FocusM = FVector(Org2D.X, Org2D.Y, SurfZ);
						break;
					}
				}
			}

			FLiveCityShot Shot;
			Shot.FileName = TEXT("meridian_live_4.png");
			Shot.Description = TEXT("Elevated 3/4 Dense City-Block Overview");
			Shot.AnchorSiteM = FocusM;
			Shot.EyeSiteM = FocusM + FVector(-175.0, -175.0, 125.0);
			Shot.TargetSiteM = FocusM + FVector(35.0, 65.0, 14.0);
			Shot.ElevationAboveGroundCm = 14000.0;
			Shot.FovDeg = 54.f;
			Shot.SunElevDeg = 30.0;
			Shot.SunAzimuthOffsetDeg = -115.0;
			OutShots.Add(MoveTemp(Shot));
		}
	}

	static void BuildMosKarranLiveShots(
		const ASpaceSite* Site,
		const TSharedPtr<FJsonObject>& Report,
		TArray<FLiveCityShot>& OutShots)
	{
		OutShots.Reset();

		const TSharedPtr<FJsonObject>* AlleyCams = nullptr;
		if (Report.IsValid())
		{
			Report->TryGetObjectField(TEXT("alleys_camera_anchors"), AlleyCams);
		}

		auto ReadAlleyCam = [&](const TCHAR* Key, FVector& OutEye, FVector& OutTarget, double& OutLens) -> bool
		{
			if (!AlleyCams || !AlleyCams->IsValid())
			{
				return false;
			}
			const TSharedPtr<FJsonObject>* CamObj = nullptr;
			if (!(*AlleyCams)->TryGetObjectField(Key, CamObj) || !CamObj || !CamObj->IsValid())
			{
				return false;
			}
			if (!ReadJsonVec3(*CamObj, TEXT("eye"), OutEye) || !ReadJsonVec3(*CamObj, TEXT("target"), OutTarget))
			{
				return false;
			}
			(*CamObj)->TryGetNumberField(TEXT("lens"), OutLens);
			return true;
		};

		// 1. Winding shaded souk lane / market street at human eye height (+1.7 m)
		{
			FVector EyeM(-244.21, 67.96, 8.02);
			FVector TargetM(-211.37, 61.34, 9.31);
			double LensMm = 21.0;
			ReadAlleyCam(TEXT("shaded_souk_lane"), EyeM, TargetM, LensMm);

			FLiveCityShot Shot;
			Shot.FileName = TEXT("mos_karran_live_1.png");
			Shot.Description = TEXT("Shaded Souk Lane (+1.7m eye)");
			Shot.AnchorSiteM = FVector(EyeM.X, EyeM.Y, EyeM.Z - 1.7);
			Shot.EyeSiteM = EyeM;
			Shot.TargetSiteM = TargetM;
			Shot.ElevationAboveGroundCm = 2800.0;
			Shot.FovDeg = FovFromLensMm(LensMm, 60.f, 74.f);
			Shot.SunElevDeg = 24.0;
			Shot.SunAzimuthOffsetDeg = -125.0;
			OutShots.Add(MoveTemp(Shot));
		}

		// 2. Rooftop adobe terrace trail / domed medina vista (zero Arden glass, zero steel skybridges)
		{
			FVector EyeM(6.95, 192.77, 12.92);
			FVector TargetM(75.76, 206.16, 12.65);
			double LensMm = 21.0;
			ReadAlleyCam(TEXT("rooftop_terrace_trail"), EyeM, TargetM, LensMm);

			FLiveCityShot Shot;
			Shot.FileName = TEXT("mos_karran_live_2.png");
			Shot.Description = TEXT("Rooftop Adobe Terrace Trail & Domed Medina");
			Shot.AnchorSiteM = FVector(EyeM.X, EyeM.Y, 6.0);
			Shot.EyeSiteM = EyeM;
			Shot.TargetSiteM = TargetM;
			Shot.ElevationAboveGroundCm = 2800.0;
			Shot.FovDeg = FovFromLensMm(LensMm, 60.f, 72.f);
			Shot.SunElevDeg = 22.0;
			Shot.SunAzimuthOffsetDeg = -112.0;
			OutShots.Add(MoveTemp(Shot));
		}

		// 3. Inside live-streamed ground-floor Kharis cantina/hall (~1.65 m eye height, clear of walls & props)
		{
			FLiveCityShot Shot;
			Shot.FileName = TEXT("mos_karran_live_3.png");
			Shot.Description = TEXT("Inside Streamed Domed Adobe Cantina Interior");
			Shot.ElevationAboveGroundCm = 2800.0;
			Shot.FovDeg = 72.f;
			Shot.SunElevDeg = 25.0;
			Shot.SunAzimuthOffsetDeg = 148.0;
			if (!BuildStreamedInteriorRoomShot(Site, true, Shot))
			{
				FVector EyeM(-191.03, 83.44, 7.89);
				FVector TargetM(-185.85, 100.13, 10.36);
				double LensMm = 20.5;
				ReadAlleyCam(TEXT("sunlit_dome_cantina"), EyeM, TargetM, LensMm);
				Shot.AnchorSiteM = FVector(EyeM.X, EyeM.Y, 6.0);
				Shot.EyeSiteM = EyeM;
				Shot.TargetSiteM = TargetM;
				Shot.FovDeg = FovFromLensMm(LensMm, 60.f, 72.f);
			}
			OutShots.Add(MoveTemp(Shot));
		}

		// 4. Elevated 3/4 medina + fortified wall + desert dune skirts overview
		{
			double MinX = -730.0, MaxX = 737.0;
			double MinY = -604.0, MaxY = 619.0;
			const TSharedPtr<FJsonObject>* BoundsObj = nullptr;
			if (Report.IsValid() && Report->TryGetObjectField(TEXT("bounds"), BoundsObj) && BoundsObj && BoundsObj->IsValid())
			{
				FVector2D XRange, YRange;
				if (ReadJsonVec2(*BoundsObj, TEXT("x"), XRange))
				{
					MinX = XRange.X;
					MaxX = XRange.Y;
				}
				if (ReadJsonVec2(*BoundsObj, TEXT("y"), YRange))
				{
					MinY = YRange.X;
					MaxY = YRange.Y;
				}
			}
			const double CenterX = 0.5 * (MinX + MaxX);
			const double CenterY = 0.5 * (MinY + MaxY);
			const double HalfX = FMath::Max(0.5 * (MaxX - MinX), 300.0);
			const double HalfY = FMath::Max(0.5 * (MaxY - MinY), 300.0);

			FLiveCityShot Shot;
			Shot.FileName = TEXT("mos_karran_live_4.png");
			Shot.Description = TEXT("Elevated 3/4 Medina, Fortified Wall & Dune Skirts");
			Shot.AnchorSiteM = FVector(CenterX, CenterY, 6.0);
			Shot.EyeSiteM = FVector(CenterX - HalfX * 0.74, CenterY - HalfY * 0.78, 165.0);
			Shot.TargetSiteM = FVector(CenterX - 35.0, CenterY + 25.0, 12.0);
			Shot.ElevationAboveGroundCm = 3200.0;
			Shot.FovDeg = 54.f;
			Shot.SunElevDeg = 23.0;
			Shot.SunAzimuthOffsetDeg = -112.0;
			OutShots.Add(MoveTemp(Shot));
		}
	}

	void Tick(FContext& Ctx, const float DeltaSeconds)
	{
		if (!Ctx.World || !Ctx.TargetPlanet || !Ctx.Camera || !Ctx.Ship)
		{
			return;
		}
		if (GLiveCity.LastTickFrame == GFrameCounter)
		{
			return;
		}
		GLiveCity.LastTickFrame = GFrameCounter;

		if (Ctx.Walker)
		{
			Ctx.Walker->Script = ASpaceCharacter::FCommands();
		}

		APlayerController* PC = Ctx.World->GetFirstPlayerController();

		if (!GLiveCity.bInitialized)
		{
			GLiveCity = FLiveCityState();
			GLiveCity.bInitialized = true;
			GLiveCity.LastTickFrame = GFrameCounter;
			GLiveCity.Mode = Ctx.Mode;
			GLiveCity.LogTag = (Ctx.Mode == ECityMode::MosKarran) ? TEXT("mos_karran_live") : TEXT("meridian_live");
			Ctx.bShowcaseCameraActive = true;
			Ctx.bArdenPlacesPopulated = true;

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

			if (Ctx.Mode == ECityMode::MosKarran)
			{
				FindFlatPlanetAnchor(
					Ctx.TargetPlanet,
					Ctx.DefaultGroundCm,
					Ctx.DefaultUp,
					Ctx.DefaultNorth,
					GLiveCity.AnchorGroundCm,
					GLiveCity.AnchorUp,
					GLiveCity.AnchorNorth);
				// Flatten a real circular noise-warped golden desert basin on Kharis (matching live gameplay
				// SpaceGameMode.cpp:2596) so Mos Karran sits flush on real dunes with ZERO square cube skirt!
				const planet::Vec3d AnchorDir = planet::normalized(Ctx.TargetPlanet->ToPlanetM(GLiveCity.AnchorGroundCm));
				const double FlatH = Ctx.TargetPlanet->AddSite(AnchorDir, 485.0, 980.0);
				GLiveCity.AnchorGroundCm = Ctx.TargetPlanet->FromPlanetM(AnchorDir * (Ctx.TargetPlanet->Terrain().radiusM() + FlatH));
				const planet::Vec3d Pole = FMath::Abs(AnchorDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
				const planet::Vec3d North = planet::cross(AnchorDir, planet::normalized(planet::cross(Pole, AnchorDir)));
				GLiveCity.AnchorUp = PlanetUnreal::Direction(AnchorDir).GetSafeNormal();
				GLiveCity.AnchorNorth = PlanetUnreal::Direction(North).GetSafeNormal();
			}
			else
			{
				GLiveCity.AnchorGroundCm = Ctx.DefaultGroundCm;
				GLiveCity.AnchorUp = Ctx.DefaultUp;
				GLiveCity.AnchorNorth = Ctx.DefaultNorth;
			}

			const FString PlaceName = (Ctx.Mode == ECityMode::MosKarran) ? TEXT("mos_karran_v2") : TEXT("meridian_v2");
			const FString ManifestSlug = (Ctx.Mode == ECityMode::MosKarran) ? TEXT("mos_karran_v4") : TEXT("meridian_v11");
			const FString CityTitle = (Ctx.Mode == ECityMode::MosKarran) ? TEXT("MOS KARRAN") : TEXT("PORT MERIDIAN");
			const int32 PlaceIdx = (Ctx.Mode == ECityMode::MosKarran) ? FSpaceSystem::Kharis : FSpaceSystem::Meridian;

			const FVector InitialPosCm = GLiveCity.AnchorGroundCm + GLiveCity.AnchorUp * 4000.0;
			const FRotator SiteRot = FRotationMatrix::MakeFromZX(GLiveCity.AnchorUp, GLiveCity.AnchorNorth).Rotator();
			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* SpawnedSite = Ctx.World->SpawnActor<ASpaceSite>(InitialPosCm, SiteRot, SpawnParams);
			if (!SpawnedSite || !SpawnedSite->Build(PlaceName, PlaceIdx, CityTitle))
			{
				UE_LOG(LogSpaceKit, Error, TEXT("[%s] failed building live city '%s': FAILED"), *GLiveCity.LogTag, *PlaceName);
				if (SpawnedSite)
				{
					SpawnedSite->Destroy();
				}
				++Ctx.TestFailures;
				UE_LOG(LogSpaceKit, Display, TEXT("[%s] done"), *GLiveCity.LogTag);
				FPlatformMisc::RequestExitWithStatus(true, 1);
				return;
			}

			if (!SpawnedSite->HasCityInteriorManifest())
			{
				SpawnedSite->LoadCityInteriorManifest(ManifestSlug, true);
			}
			if (!SpawnedSite->HasCityInteriorManifest())
			{
				UE_LOG(LogSpaceKit, Error, TEXT("[%s] failed loading city interior manifest '%s': FAILED"), *GLiveCity.LogTag, *ManifestSlug);
				++Ctx.TestFailures;
			}

			GLiveCity.Site = SpawnedSite;
			Ctx.ArdenStreamedActors.Add(SpawnedSite);

			// Load place JSON report to derive authored plaza/catwalk/souk/rooftop camera anchors dynamically.
			TSharedPtr<FJsonObject> Report;
			FString ReportText;
			const FString ReportPath = FPaths::ProjectContentDir() / TEXT("Places") / (PlaceName + TEXT(".json"));
			if (FFileHelper::LoadFileToString(ReportText, *ReportPath))
			{
				FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(ReportText), Report);
			}

			if (Ctx.Mode == ECityMode::MosKarran)
			{
				BuildMosKarranLiveShots(SpawnedSite, Report, GLiveCity.Shots);
			}
			else
			{
				BuildMeridianLiveShots(SpawnedSite, Report, GLiveCity.Shots);
			}

			UE_LOG(LogSpaceKit, Display,
				TEXT("[%s] starting live UE 5.8 Vulkan SM6 showcase for %s (%d views, interiors_ready=%d, units=%d)"),
				*GLiveCity.LogTag,
				*CityTitle,
				GLiveCity.Shots.Num(),
				SpawnedSite->HasCityInteriorManifest() ? 1 : 0,
				SpawnedSite->CityInteriors().TotalUnits);
		}

		if (GLiveCity.ShotIdx >= GLiveCity.Shots.Num())
		{
			CleanupSkirt();
			if (ASpaceSite* Site = GLiveCity.Site.Get())
			{
				Site->ClearStreamedCityInteriors();
				Ctx.ArdenStreamedActors.Remove(Site);
				Site->Destroy();
			}
			GLiveCity.Site.Reset();
			Ctx.bShowcaseCameraActive = false;
			if (PC && PC->GetHUD())
			{
				PC->GetHUD()->bShowHUD = true;
			}
			const bool bAllOk = (Ctx.TestFailures == 0
				&& GLiveCity.Shots.Num() > 0
				&& GLiveCity.ShotsCaptured == GLiveCity.Shots.Num());
			UE_LOG(LogSpaceKit, Display, TEXT("[%s] captured %d/%d live UE 5.8 city shots | %s"),
				*GLiveCity.LogTag,
				GLiveCity.ShotsCaptured,
				GLiveCity.Shots.Num(),
				bAllOk ? TEXT("all checks passed") : TEXT("some checks FAILED"));
			UE_LOG(LogSpaceKit, Display, TEXT("[%s] done"), *GLiveCity.LogTag);
			FPlatformMisc::RequestExitWithStatus(true, bAllOk ? 0 : 1);
			return;
		}

		ASpaceSite* Site = GLiveCity.Site.Get();
		if (!Site)
		{
			return;
		}

		const FLiveCityShot& Shot = GLiveCity.Shots[GLiveCity.ShotIdx];
		GLiveCity.SubClock += DeltaSeconds;

		if (GLiveCity.SubPhase == 0)
		{
			CleanupSkirt();

			// Align Site cleanly upright: on Kharis, sit flush at the center of our AddSite(485m, 980m) circular
			// golden desert basin with ZERO floating cube skirt; on Arden Meridian, keep elevated focal anchor.
			const bool bIsKharis = (GLiveCity.Mode == ECityMode::MosKarran);
			const FQuat SiteQuat = FRotationMatrix::MakeFromZX(GLiveCity.AnchorUp, GLiveCity.AnchorNorth).ToQuat();
			if (bIsKharis)
			{
				Site->SetActorLocationAndRotation(GLiveCity.AnchorGroundCm, SiteQuat.Rotator());
			}
			else
			{
				const FVector AnchorTargetWorldCm = GLiveCity.AnchorGroundCm + GLiveCity.AnchorUp * Shot.ElevationAboveGroundCm;
				const FVector FocusLocalCm = ASpaceSite::SiteLocalCm(Shot.AnchorSiteM, true);
				const FVector SiteOriginCm = AnchorTargetWorldCm - SiteQuat.RotateVector(FocusLocalCm);
				Site->SetActorLocationAndRotation(SiteOriginCm, SiteQuat.Rotator());
			}

			// Subtle ground skirt strictly for elevated Arden Meridian showcase (omitted on Kharis where real flattened dunes sit flush,
			// and omitted in -MeridianV32Plazas so the 27 real meridian_seam_plazas_kit chunks prove zero grey voids honestly).
			const bool bSkipGroundSkirt = bIsKharis || FParse::Param(FCommandLine::Get(), TEXT("MeridianV32Plazas"));
			if (!bSkipGroundSkirt)
			{
				if (UStaticMesh* CubeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube")))
				{
					UMaterialInterface* SkirtMat = LoadObject<UMaterialInterface>(nullptr,
						TEXT("/Game/Materials/PBR/Instances/MI_PBR_AsphaltPad.MI_PBR_AsphaltPad"));
					const FVector SkirtCenterSiteM(Shot.AnchorSiteM.X, Shot.AnchorSiteM.Y, Shot.AnchorSiteM.Z - 2.6);
					const FVector SkirtSizeM(2600.0, 2600.0, 2.0);
					FActorSpawnParameters SkirtSpawn;
					SkirtSpawn.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
					AStaticMeshActor* SkirtActor = Ctx.World->SpawnActor<AStaticMeshActor>(
						Site->ToWorld(SkirtCenterSiteM), SiteQuat.Rotator(), SkirtSpawn);
					if (SkirtActor && SkirtActor->GetStaticMeshComponent())
					{
						SkirtActor->SetMobility(EComponentMobility::Movable);
						UStaticMeshComponent* SkirtComp = SkirtActor->GetStaticMeshComponent();
						SkirtComp->SetStaticMesh(CubeMesh);
						if (SkirtMat)
						{
							SkirtComp->SetMaterial(0, SkirtMat);
						}
						SkirtActor->SetActorScale3D(SkirtSizeM);
						SkirtComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
						SkirtComp->SetCastShadow(false);
						GLiveCity.GroundSkirt = SkirtActor;
					}
				}
			}

			// Drive live Track Q6 city interior streaming at the camera / doorway focal point.
			const FVector StreamPosM = Shot.bHasStreamFocus ? Shot.StreamFocusSiteM : Shot.EyeSiteM;
			Site->ClearStreamedCityInteriors();
			Site->UpdateCityInteriorStreaming(Site->ToWorld(StreamPosM));
			if (Shot.bRequireStreamedInterior
				&& (Site->ActiveStreamedBuildingCount() < 1 || Site->ActiveStreamedComponentCount() <= 15))
			{
				UE_LOG(LogSpaceKit, Error,
					TEXT("[%s] %s expected live streamed interior (>15 comps), got bldgs=%d comps=%d: FAILED"),
					*GLiveCity.LogTag, *Shot.FileName,
					Site->ActiveStreamedBuildingCount(), Site->ActiveStreamedComponentCount());
				++Ctx.TestFailures;
			}

			FVector EyeCm = Site->ToWorld(Shot.EyeSiteM);
			FVector TargetCm = Site->ToWorld(Shot.TargetSiteM);
			const FVector EyeUp = Site->GetActorUpVector().GetSafeNormal();

			// For inside-room streamed interior shots, raycast all precomputed room corners/midpoints against
			// live UE 5.8 exterior shell + interior wall/furniture collision so the lens is guaranteed clear!
			if (!Shot.CandidateEyeTargetSiteM.IsEmpty())
			{
				FCollisionQueryParams TraceParams(FName(TEXT("LiveCityInteriorCam")), true);
				if (Ctx.Walker) { TraceParams.AddIgnoredActor(Ctx.Walker); }
				if (Ctx.Ship) { TraceParams.AddIgnoredActor(Ctx.Ship); }
				if (AStaticMeshActor* Skirt = GLiveCity.GroundSkirt.Get()) { TraceParams.AddIgnoredActor(Skirt); }

				double BestCamScore = -1.0e9;
				int32 BestCandIdx = 0;
				double BestMinClearCm = 0.0;
				double BestCenterClearCm = 0.0;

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
					const FVector LeftDir = (CandDir * Cos16 - CandRight * Sin16).GetSafeNormal();
					const FVector RightDir = (CandDir * Cos16 + CandRight * Sin16).GetSafeNormal();
					const double CenterClearCm = TraceDistCm(CandDir, 1000.0);
					const double LeftClearCm = TraceDistCm(LeftDir, 1000.0);
					const double RightClearCm = TraceDistCm(RightDir, 1000.0);
					const double MinForwardClearCm = FMath::Min3(CenterClearCm, LeftClearCm, RightClearCm);

					const bool bEyeClear = (TraceDistCm(CandRight, 45.0) >= 35.0)
						&& (TraceDistCm(-CandRight, 45.0) >= 35.0)
						&& (TraceDistCm(-CandDir, 45.0) >= 35.0)
						&& (MinForwardClearCm >= 120.0);

					const double CandScore = (bEyeClear ? 5000.0 : -5000.0)
						+ FMath::Min(MinForwardClearCm, 650.0) * 2.0
						+ FMath::Min(CenterClearCm, 900.0)
						- static_cast<double>(CandIdx) * 35.0;
					if (CandScore > BestCamScore)
					{
						BestCamScore = CandScore;
						BestCandIdx = CandIdx;
						BestMinClearCm = MinForwardClearCm;
						BestCenterClearCm = CenterClearCm;
						EyeCm = CandEyeCm;
						TargetCm = CandTargetCm;
					}
				}

				UE_LOG(LogSpaceKit, Display,
					TEXT("[%s] %s inside-room raycast (%s): cand=%d/%d minClear=%.2fm centerClear=%.2fm"),
					*GLiveCity.LogTag, *Shot.FileName, *Shot.InteriorRoomDebug,
					BestCandIdx + 1, Shot.CandidateEyeTargetSiteM.Num(),
					BestMinClearCm * 0.01, BestCenterClearCm * 0.01);
			}

			const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
			Ctx.Camera->SetActorLocationAndRotation(EyeCm, FRotationMatrix::MakeFromXZ(LookDir, EyeUp).Rotator());
			Ctx.Camera->GetCameraComponent()->SetFieldOfView(Shot.FovDeg);
			if (PC && PC->GetViewTarget() != Ctx.Camera)
			{
				PC->SetViewTarget(Ctx.Camera);
			}

			const auto ToPlanetDir = [](const FVector& V)
			{
				return planet::normalized(planet::Vec3d(V.X, -V.Y, V.Z));
			};
			const planet::Vec3d UpPlanet = ToPlanetDir(EyeUp);
			const planet::Vec3d LookPlanet = ToPlanetDir(LookDir);
			planet::Vec3d LookFlat = LookPlanet - UpPlanet * planet::dot(LookPlanet, UpPlanet);
			LookFlat = (planet::length(LookFlat) < 1e-4) ? ToPlanetDir(Site->GetActorForwardVector()) : planet::normalized(LookFlat);
			const planet::Vec3d RightPlanet = planet::normalized(planet::cross(LookFlat, UpPlanet));
			const double AzRad = FMath::DegreesToRadians(Shot.SunAzimuthOffsetDeg);
			const double ElRad = FMath::DegreesToRadians(Shot.SunElevDeg);
			const planet::Vec3d SunHoriz = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
			const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));
			Ctx.SunPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm) + ToSun * ASpaceSky::SunDistanceM;
			Ctx.ViewPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm);

			GLiveCity.SubPhase = 1;
			GLiveCity.SubClock = 0.0;
			GLiveCity.QuietClock = 0.0;
			GLiveCity.bRecapturedSky = false;
			GLiveCity.bLoggedTimeout = false;
		}
		else if (GLiveCity.SubPhase == 1)
		{
			if (!GLiveCity.bRecapturedSky && GLiveCity.SubClock >= 0.6 && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->RecaptureSky();
				GLiveCity.bRecapturedSky = true;
			}
			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GLiveCity.SubClock < 30.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bReady = GLiveCity.SubClock >= 2.0 && !bCompiling
				&& Ctx.TargetPlanet->IsSettled() && Ctx.TargetPlanet->NumChunks() > 20;
			GLiveCity.QuietClock = bReady ? (GLiveCity.QuietClock + DeltaSeconds) : 0.0;
			const bool bTimedOut = GLiveCity.SubClock > 150.0;
			if (bTimedOut && !GLiveCity.bLoggedTimeout)
			{
				GLiveCity.bLoggedTimeout = true;
				UE_LOG(LogSpaceKit, Warning, TEXT("[%s] %s: settle cap reached after %.0f s (chunks=%d, settled=%d)"),
					*GLiveCity.LogTag, *Shot.FileName, GLiveCity.SubClock,
					Ctx.TargetPlanet->NumChunks(), Ctx.TargetPlanet->IsSettled() ? 1 : 0);
			}
			if (GLiveCity.QuietClock >= 3.5 || bTimedOut)
			{
				GLiveCity.PendingPath = Ctx.ShotDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*Ctx.ShotDir, true);
				IFileManager::Get().Delete(*GLiveCity.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GLiveCity.PendingPath, false, false);
				GLiveCity.SubPhase = 2;
				GLiveCity.SubClock = 0.0;
			}
		}
		else if (GLiveCity.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GLiveCity.PendingPath) > 0;
			if (!bWritten && GLiveCity.SubClock < 20.0)
			{
				return;
			}
			if (bWritten)
			{
				++GLiveCity.ShotsCaptured;
			}
			else
			{
				++Ctx.TestFailures;
			}
			UE_LOG(LogSpaceKit, Display,
				TEXT("[%s] shot %s (%s) | %s | streamed_bldgs=%d streamed_comps=%d | chunks=%d"),
				*GLiveCity.LogTag,
				*Shot.FileName,
				bWritten ? TEXT("ok") : TEXT("FAILED"),
				*Shot.Description,
				Site->ActiveStreamedBuildingCount(),
				Site->ActiveStreamedComponentCount(),
				Ctx.TargetPlanet->NumChunks());
			++GLiveCity.ShotIdx;
			GLiveCity.SubPhase = 0;
			GLiveCity.SubClock = 0.0;
		}
	}
}

// --- Live UE 5.8 Vulkan SM6 V7 Ship Cockpit Sightline & Interior Walk-In Showcase (-PlanetShipInteriorShowcase) ---
// Triggered without header changes via `-PlanetV6FleetShowcase -PlanetShipInteriorShowcase`
// (or `-PlanetArdenShowcase -PlanetShipInteriorShowcase`).

namespace SpaceShipInteriorShowcaseDetail
{
	struct FShipFillLight
	{
		FVector LocalPosM = FVector::ZeroVector;
		float Lumens = 160000.f;
		float RadiusCm = 1100.f;
		float SourceRadiusCm = 18.f;
		FLinearColor Color = FLinearColor(1.f, 0.93f, 0.82f);
	};

	struct FShipReportData
	{
		bool bValid = false;
		FString ReportPath;
		bool bHasPilotEye = false;
		FVector PilotEyeM = FVector::ZeroVector;
		TMap<FString, FBox> RoomsM;
		TArray<FShipFillLight> ReportLights;
	};

	enum class EShotCamMode : uint8
	{
		PilotEyeForward,
		RoomInterior,
	};

	struct FShipInteriorShotSpec
	{
		FString FileName;
		FString ShipId;
		FString RoomKey;
		FString Description;
		FVector ShipPosSiteM = FVector(-75.0, 0.0, 0.12);
		double ShipYawDeg = 180.0;
		bool bSnapBottomToZ = true;
		EShotCamMode CamMode = EShotCamMode::RoomInterior;
		// For PilotEyeForward: Eye = PilotEyeM + EyeParamA, Target = PilotEyeM + TargetParamA.
		// For RoomInterior: Eye & Target computed from RoomsM[RoomKey] bounds:
		//   Eye = FVector(Lerp(Min.X, Max.X, EyeAnchorFrac.X), Lerp(Min.Y, Max.Y, EyeAnchorFrac.Y), Min.Z) + EyeOffsetM
		//   Target = FVector(Lerp(Min.X, Max.X, TargetAnchorFrac.X), Lerp(Min.Y, Max.Y, TargetAnchorFrac.Y), Min.Z) + TargetOffsetM
		FVector EyeAnchorFrac = FVector(0.5, 0.5, 0.0);
		FVector EyeOffsetM = FVector::ZeroVector;
		FVector TargetAnchorFrac = FVector(0.5, 0.5, 0.0);
		FVector TargetOffsetM = FVector::ZeroVector;
		FVector EyeFallbackM = FVector::ZeroVector;
		FVector TargetFallbackM = FVector(10.0, 0.0, 0.0);
		float FovDeg = 78.f;
		double SunElevDeg = 22.0;
		double SunAzimuthOffsetDeg = -50.0;
		TArray<FShipFillLight> ExtraLights;
	};

	struct FShipInteriorShowcaseState
	{
		bool bInitialized = false;
		uint64 LastTickFrame = 0;
		TWeakObjectPtr<ASpaceSite> Site;
		TWeakObjectPtr<AStaticMeshActor> ActiveShip;
		TArray<FShipInteriorShotSpec> Shots;
		int32 ShotIdx = 0;
		int32 SubPhase = 0; // 0 = spawn ship + lights + camera, 1 = settle + screenshot, 2 = await write
		double SubClock = 0.0;
		double QuietClock = 0.0;
		bool bRecapturedSky = false;
		bool bLoggedTimeout = false;
		FString PendingPath;
		int32 ShotsCaptured = 0;
		int32 ShipsLoaded = 0;
		int32 LightsSpawnedThisShot = 0;
	};

	static FShipInteriorShowcaseState GShipInt;

	static bool ParseShipPointM(const TSharedPtr<FJsonObject>& Obj, const TCHAR* Field, FVector& OutM)
	{
		if (!Obj.IsValid())
		{
			return false;
		}
		const TSharedPtr<FJsonObject>* SubObj = nullptr;
		if (Obj->TryGetObjectField(Field, SubObj) && SubObj && (*SubObj).IsValid())
		{
			double FVal = 0.0;
			double RVal = 0.0;
			double UVal = 0.0;
			if ((*SubObj)->TryGetNumberField(TEXT("f"), FVal)
				&& (*SubObj)->TryGetNumberField(TEXT("r"), RVal)
				&& (*SubObj)->TryGetNumberField(TEXT("u"), UVal))
			{
				OutM = FVector(FVal, RVal, UVal);
				return true;
			}
		}
		const TArray<TSharedPtr<FJsonValue>>* Arr = nullptr;
		if (Obj->TryGetArrayField(Field, Arr) && Arr && Arr->Num() >= 3)
		{
			OutM = FVector((*Arr)[0]->AsNumber(), (*Arr)[1]->AsNumber(), (*Arr)[2]->AsNumber());
			return true;
		}
		return false;
	}

	static bool ParseShipBoxM(const TSharedPtr<FJsonObject>& BoxObj, FBox& OutBoxM)
	{
		if (!BoxObj.IsValid())
		{
			return false;
		}
		const TArray<TSharedPtr<FJsonValue>>* FArr = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* RArr = nullptr;
		const TArray<TSharedPtr<FJsonValue>>* UArr = nullptr;
		if (!BoxObj->TryGetArrayField(TEXT("f"), FArr) || !FArr || FArr->Num() < 2
			|| !BoxObj->TryGetArrayField(TEXT("r"), RArr) || !RArr || RArr->Num() < 2
			|| !BoxObj->TryGetArrayField(TEXT("u"), UArr) || !UArr || UArr->Num() < 2)
		{
			return false;
		}
		const FVector MinV((*FArr)[0]->AsNumber(), (*RArr)[0]->AsNumber(), (*UArr)[0]->AsNumber());
		const FVector MaxV((*FArr)[1]->AsNumber(), (*RArr)[1]->AsNumber(), (*UArr)[1]->AsNumber());
		OutBoxM = FBox(MinV, MaxV);
		return true;
	}

	static FShipReportData LoadShipReport(const FString& ShipId)
	{
		FShipReportData Out;
		FString Path = SpaceShips::ResolveReportPath(ShipId);
		if (Path.IsEmpty() || !IFileManager::Get().FileExists(*Path))
		{
			const FString DirectV7 = FPaths::ProjectContentDir() / TEXT("Ships") / TEXT("V7") / (ShipId + TEXT("_report.json"));
			if (IFileManager::Get().FileExists(*DirectV7))
			{
				Path = DirectV7;
			}
		}
		Out.ReportPath = Path;
		FString RawJson;
		TSharedPtr<FJsonObject> Root;
		if (Path.IsEmpty()
			|| !FFileHelper::LoadFileToString(RawJson, *Path)
			|| !FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(RawJson), Root)
			|| !Root.IsValid())
		{
			return Out;
		}

		Out.bHasPilotEye = ParseShipPointM(Root, TEXT("pilot_eye"), Out.PilotEyeM);
		if (!Out.bHasPilotEye)
		{
			Out.bHasPilotEye = ParseShipPointM(Root, TEXT("cockpit_eye"), Out.PilotEyeM);
		}
		if (!Out.bHasPilotEye)
		{
			const TSharedPtr<FJsonObject>* CockpitObj = nullptr;
			if (Root->TryGetObjectField(TEXT("cockpit"), CockpitObj) && CockpitObj && (*CockpitObj).IsValid())
			{
				Out.bHasPilotEye = ParseShipPointM(*CockpitObj, TEXT("pilot_eye"), Out.PilotEyeM);
			}
		}

		const TArray<TSharedPtr<FJsonValue>>* RoomsArr = nullptr;
		if (Root->TryGetArrayField(TEXT("rooms"), RoomsArr) && RoomsArr)
		{
			for (const TSharedPtr<FJsonValue>& RoomVal : *RoomsArr)
			{
				const TSharedPtr<FJsonObject> RoomObj = RoomVal.IsValid() ? RoomVal->AsObject() : nullptr;
				const TSharedPtr<FJsonObject>* BoxObj = nullptr;
				FString RoomName;
				FBox RoomBox(ForceInit);
				if (RoomObj.IsValid()
					&& RoomObj->TryGetStringField(TEXT("name"), RoomName)
					&& RoomObj->TryGetObjectField(TEXT("box"), BoxObj)
					&& BoxObj
					&& ParseShipBoxM(*BoxObj, RoomBox))
				{
					Out.RoomsM.Add(RoomName.ToLower(), RoomBox);
				}
			}
		}

		const TArray<TSharedPtr<FJsonValue>>* LightsArr = nullptr;
		if (Root->TryGetArrayField(TEXT("lights"), LightsArr) && LightsArr)
		{
			for (const TSharedPtr<FJsonValue>& LightVal : *LightsArr)
			{
				const TSharedPtr<FJsonObject> LightObj = LightVal.IsValid() ? LightVal->AsObject() : nullptr;
				if (!LightObj.IsValid())
				{
					continue;
				}
				FString Kind;
				LightObj->TryGetStringField(TEXT("kind"), Kind);
				const FString LowerKind = Kind.ToLower();
				if (LowerKind.Contains(TEXT("landing")))
				{
					continue;
				}
				FVector PtM = FVector::ZeroVector;
				if (!ParseShipPointM(LightObj, TEXT("point"), PtM))
				{
					continue;
				}

				FShipFillLight Fill;
				Fill.LocalPosM = PtM - FVector(0.0, 0.0, 0.18);
				if (LowerKind.Contains(TEXT("cockpit")))
				{
					Fill.Lumens = 115000.f;
					Fill.RadiusCm = 700.f;
					Fill.SourceRadiusCm = 14.f;
					Fill.Color = FLinearColor(1.f, 0.94f, 0.85f);
				}
				else if (LowerKind.Contains(TEXT("bridge")))
				{
					Fill.Lumens = 185000.f;
					Fill.RadiusCm = 1200.f;
					Fill.SourceRadiusCm = 20.f;
					Fill.Color = FLinearColor(0.98f, 0.95f, 0.88f);
				}
				else if (LowerKind.Contains(TEXT("engine")))
				{
					Fill.Lumens = 230000.f;
					Fill.RadiusCm = 1600.f;
					Fill.SourceRadiusCm = 24.f;
					Fill.Color = FLinearColor(0.95f, 0.97f, 1.f);
				}
				else if (LowerKind.Contains(TEXT("hangar")))
				{
					Fill.Lumens = 240000.f;
					Fill.RadiusCm = 2200.f;
					Fill.SourceRadiusCm = 36.f;
					Fill.Color = FLinearColor(0.98f, 0.95f, 0.88f);
				}
				else
				{
					Fill.Lumens = 180000.f;
					Fill.RadiusCm = 1250.f;
					Fill.SourceRadiusCm = 18.f;
					Fill.Color = FLinearColor(1.f, 0.93f, 0.82f);
				}
				Out.ReportLights.Add(Fill);
			}
		}

		Out.bValid = Out.bHasPilotEye || !Out.RoomsM.IsEmpty();
		return Out;
	}

	static void CleanupActiveShip()
	{
		if (AStaticMeshActor* Existing = GShipInt.ActiveShip.Get())
		{
			Existing->Destroy();
		}
		GShipInt.ActiveShip.Reset();
		GShipInt.LightsSpawnedThisShot = 0;
	}

	static void AttachInteriorFillLight(AStaticMeshActor* ShipActor, const FShipFillLight& LightSpec)
	{
		if (!ShipActor || !ShipActor->GetRootComponent())
		{
			return;
		}
		UPointLightComponent* Lamp = NewObject<UPointLightComponent>(ShipActor);
		if (!Lamp)
		{
			return;
		}
		Lamp->SetupAttachment(ShipActor->GetRootComponent());
		Lamp->SetMobility(EComponentMobility::Movable);
		Lamp->SetRelativeLocation(LightSpec.LocalPosM * 100.0);
		Lamp->SetIntensityUnits(ELightUnits::Lumens);
		Lamp->SetIntensity(LightSpec.Lumens);
		Lamp->SetAttenuationRadius(LightSpec.RadiusCm);
		Lamp->SetSourceRadius(LightSpec.SourceRadiusCm);
		Lamp->SetLightColor(LightSpec.Color);
		Lamp->SetCastShadows(false);
		Lamp->MaxDrawDistance = 30000.f;
		Lamp->RegisterComponent();
		++GShipInt.LightsSpawnedThisShot;
	}

	void Tick(FContext& Ctx, const float DeltaSeconds)
	{
		if (!Ctx.World || !Ctx.Planet || !Ctx.Camera || !Ctx.Ship)
		{
			return;
		}
		if (GShipInt.LastTickFrame == GFrameCounter)
		{
			return;
		}
		GShipInt.LastTickFrame = GFrameCounter;

		if (Ctx.Walker)
		{
			Ctx.Walker->Script = ASpaceCharacter::FCommands();
		}

		APlayerController* PC = Ctx.World->GetFirstPlayerController();

		if (!GShipInt.bInitialized)
		{
			GShipInt = FShipInteriorShowcaseState();
			GShipInt.bInitialized = true;
			GShipInt.LastTickFrame = GFrameCounter;
			Ctx.bShowcaseCameraActive = true;
			Ctx.bArdenPlacesPopulated = true;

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

			// Spawn Fort Halcyon (arden_loc_25) as a live sunlit planetary landing zone & alpine sky backdrop.
			const FRotator SiteRot = FRotationMatrix::MakeFromZX(Ctx.AnchorUp, Ctx.AnchorNorth).Rotator();
			FActorSpawnParameters SiteSpawnParams;
			SiteSpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* SpawnedSite = Ctx.World->SpawnActor<ASpaceSite>(Ctx.AnchorGroundCm, SiteRot, SiteSpawnParams);
			if (!SpawnedSite || !SpawnedSite->Build(TEXT("arden_loc_25"), 25, TEXT("FORT HALCYON")))
			{
				UE_LOG(LogSpaceKit, Error, TEXT("[ship_int_live] failed spawning landing zone arden_loc_25: FAILED"));
				if (SpawnedSite)
				{
					SpawnedSite->Destroy();
				}
				++Ctx.TestFailures;
				UE_LOG(LogSpaceKit, Display, TEXT("[ship_int_live] done"));
				FPlatformMisc::RequestExitWithStatus(true, 1);
				return;
			}
			SpawnedSite->RegisterPlanetClearings(Ctx.Planet);
			GShipInt.Site = SpawnedSite;
			Ctx.ArdenStreamedActors.Add(SpawnedSite);

			// Shot 1: Wyvern V7 live Pilot Cockpit POV looking out over live sunlit Arden valley & sky!
			{
				FShipInteriorShotSpec S1;
				S1.FileName = TEXT("ship_int_live_1.png");
				S1.ShipId = TEXT("wyvern_v7");
				S1.RoomKey = TEXT("cockpit");
				S1.Description = TEXT("Wyvern V7 live Pilot Cockpit POV (unobstructed wraparound canopy sightlines)");
				S1.ShipPosSiteM = FVector(-75.0, 0.0, 0.12);
				S1.ShipYawDeg = 180.0;
				S1.bSnapBottomToZ = true;
				S1.CamMode = EShotCamMode::PilotEyeForward;
				S1.EyeOffsetM = FVector::ZeroVector;
				S1.TargetOffsetM = FVector(7.42, 0.0, -0.42);
				S1.EyeFallbackM = FVector(6.58, 0.0, 1.28);
				S1.TargetFallbackM = FVector(14.00, 0.0, 0.86);
				S1.FovDeg = 82.f;
				S1.SunElevDeg = 22.0;
				S1.SunAzimuthOffsetDeg = -48.0;
				S1.ExtraLights = {
					{ FVector(6.55, -0.18, 1.72), 115000.f, 650.f, 14.f, FLinearColor(1.f, 0.94f, 0.86f) },
					{ FVector(7.28,  0.00, 0.92),  45000.f, 340.f, 10.f, FLinearColor(0.22f, 0.82f, 0.98f) },
					{ FVector(6.10,  0.45, 1.25),  85000.f, 520.f, 14.f, FLinearColor(0.96f, 0.92f, 0.86f) },
				};
				GShipInt.Shots.Add(MoveTemp(S1));
			}

			// Shot 2: Sovereign V7 live Panoramic Bridge Pilot POV looking out over live planet & sky!
			{
				FShipInteriorShotSpec S2;
				S2.FileName = TEXT("ship_int_live_2.png");
				S2.ShipId = TEXT("sovereign_v7");
				S2.RoomKey = TEXT("command_bridge");
				S2.Description = TEXT("Sovereign V7 live Starboard Panoramic Bridge Pilot POV");
				S2.ShipPosSiteM = FVector(-86.0, 0.0, 0.15);
				S2.ShipYawDeg = 180.0;
				S2.bSnapBottomToZ = true;
				S2.CamMode = EShotCamMode::PilotEyeForward;
				S2.EyeOffsetM = FVector(-1.15, 0.0, 0.12);
				S2.TargetOffsetM = FVector(8.50, 0.0, -0.25);
				S2.EyeFallbackM = FVector(18.15, 5.60, 4.92);
				S2.TargetFallbackM = FVector(27.80, 5.60, 4.55);
				S2.FovDeg = 84.f;
				S2.SunElevDeg = 22.0;
				S2.SunAzimuthOffsetDeg = -52.0;
				S2.ExtraLights = {
					{ FVector(16.80, 5.60, 5.85), 185000.f, 1150.f, 20.f, FLinearColor(1.f, 0.94f, 0.84f) },
					{ FVector(19.60, 5.60, 5.75), 140000.f,  950.f, 18.f, FLinearColor(0.94f, 0.97f, 1.f) },
					{ FVector(18.40, 3.20, 4.85),  95000.f,  750.f, 16.f, FLinearColor(1.f, 0.92f, 0.82f) },
				};
				GShipInt.Shots.Add(MoveTemp(S2));
			}

			// Shot 3: Halcyon V7 live Walkable Interior (Crew Quarters looking aft through 2-Story Engine & Cargo Deck)
			{
				FShipInteriorShotSpec S3;
				S3.FileName = TEXT("ship_int_live_3.png");
				S3.ShipId = TEXT("halcyon_v7");
				S3.RoomKey = TEXT("quarters");
				S3.Description = TEXT("Halcyon V7 live Crew Quarters, 2-Story Engine Room & Cargo Deck");
				S3.ShipPosSiteM = FVector(-76.0, 0.0, 0.15);
				S3.ShipYawDeg = 180.0;
				S3.bSnapBottomToZ = true;
				S3.CamMode = EShotCamMode::RoomInterior;
				S3.EyeAnchorFrac = FVector(1.0, 0.5, 0.0);
				S3.EyeOffsetM = FVector(-2.10, -0.25, 1.55);
				S3.TargetAnchorFrac = FVector(0.0, 0.5, 0.0);
				S3.TargetOffsetM = FVector(-5.20, 0.15, 1.45);
				S3.EyeFallbackM = FVector(6.10, -0.25, 1.55);
				S3.TargetFallbackM = FVector(-5.50, 0.15, 1.45);
				S3.FovDeg = 76.f;
				S3.SunElevDeg = 24.0;
				S3.SunAzimuthOffsetDeg = -112.0;
				S3.ExtraLights = {
					{ FVector(  5.00, 0.0, 2.45), 155000.f,  950.f, 18.f, FLinearColor(1.f, 0.93f, 0.82f) },
					{ FVector(  1.60, 0.0, 2.45), 155000.f,  950.f, 18.f, FLinearColor(1.f, 0.93f, 0.82f) },
					{ FVector( -3.80, 0.0, 5.35), 240000.f, 1500.f, 24.f, FLinearColor(0.96f, 0.97f, 1.f) },
					{ FVector( -8.00, 0.0, 5.25), 220000.f, 1500.f, 24.f, FLinearColor(1.f, 0.92f, 0.80f) },
					{ FVector( -7.80, 0.0, 1.85), 130000.f,  950.f, 18.f, FLinearColor(0.26f, 0.82f, 0.98f) },
					{ FVector(-13.50, 0.0, 2.65), 185000.f, 1150.f, 20.f, FLinearColor(1.f, 0.92f, 0.82f) },
				};
				GShipInt.Shots.Add(MoveTemp(S3));
			}

			// Shot 4: Bastion V7 live Deck B Fleet Crew Mess, Galley & Elevator Lobby
			{
				FShipInteriorShotSpec S4;
				S4.FileName = TEXT("ship_int_live_4.png");
				S4.ShipId = TEXT("bastion_v7");
				S4.RoomKey = TEXT("mess");
				S4.Description = TEXT("Bastion V7 live Deck B Fleet Crew Mess, Galley & Elevator Lobby");
				S4.ShipPosSiteM = FVector(-92.0, 0.0, 28.0);
				S4.ShipYawDeg = 180.0;
				S4.bSnapBottomToZ = false;
				S4.CamMode = EShotCamMode::RoomInterior;
				S4.EyeAnchorFrac = FVector(0.0, 0.0, 0.0);
				S4.EyeOffsetM = FVector(0.80, 2.60, 2.15);
				S4.TargetAnchorFrac = FVector(1.0, 0.0, 0.0);
				S4.TargetOffsetM = FVector(-1.00, 4.80, 1.35);
				S4.EyeFallbackM = FVector(-1.00, 13.20, 12.55);
				S4.TargetFallbackM = FVector(13.80, 15.40, 11.75);
				S4.FovDeg = 76.f;
				S4.SunElevDeg = 24.0;
				S4.SunAzimuthOffsetDeg = -112.0;
				S4.ExtraLights = {
					{ FVector( 2.00, 15.20, 14.55), 220000.f, 1400.f, 24.f, FLinearColor(1.f, 0.93f, 0.82f) },
					{ FVector( 7.00, 15.20, 14.55), 220000.f, 1400.f, 24.f, FLinearColor(1.f, 0.93f, 0.82f) },
					{ FVector(12.20, 15.20, 14.55), 210000.f, 1400.f, 24.f, FLinearColor(1.f, 0.92f, 0.80f) },
					{ FVector(-2.50, 12.60, 14.20), 165000.f, 1100.f, 20.f, FLinearColor(0.94f, 0.97f, 1.f) },
				};
				GShipInt.Shots.Add(MoveTemp(S4));
			}

			// Shot 5: Foundry V7 live Deck 0 Ore-Processing Engineering Hall & Aft Airlock Cargo Bay
			{
				FShipInteriorShotSpec S5;
				S5.FileName = TEXT("ship_int_live_5.png");
				S5.ShipId = TEXT("foundry_v7");
				S5.RoomKey = TEXT("ore_engineering_hall");
				S5.Description = TEXT("Foundry V7 live Deck 0 Ore-Processing Engineering Hall & Aft Cargo Bay");
				S5.ShipPosSiteM = FVector(-86.0, 0.0, 12.0);
				S5.ShipYawDeg = 180.0;
				S5.bSnapBottomToZ = false;
				S5.CamMode = EShotCamMode::RoomInterior;
				S5.EyeAnchorFrac = FVector(1.0, 0.5, 0.0);
				S5.EyeOffsetM = FVector(-3.30, -0.90, 2.05);
				S5.TargetAnchorFrac = FVector(0.0, 0.5, 0.0);
				S5.TargetOffsetM = FVector(3.60, 1.20, 2.10);
				S5.EyeFallbackM = FVector(3.20, -0.90, 2.05);
				S5.TargetFallbackM = FVector(-10.80, 1.20, 2.10);
				S5.FovDeg = 78.f;
				S5.SunElevDeg = 24.0;
				S5.SunAzimuthOffsetDeg = -112.0;
				S5.ExtraLights = {
					{ FVector(  2.20, -0.50, 3.65), 220000.f, 1400.f, 24.f, FLinearColor(1.f, 0.93f, 0.82f) },
					{ FVector( -4.50,  0.00, 3.65), 240000.f, 1600.f, 26.f, FLinearColor(0.96f, 0.97f, 1.f) },
					{ FVector(-10.50, -0.35, 2.60), 195000.f, 1250.f, 22.f, FLinearColor(1.f, 0.66f, 0.28f) },
					{ FVector(-17.80,  0.00, 3.45), 210000.f, 1400.f, 22.f, FLinearColor(1.f, 0.91f, 0.78f) },
				};
				GShipInt.Shots.Add(MoveTemp(S5));
			}

			// Shot 6: Sovereign V7 live Upper Deck Officers' Mess Lounge, Ready Room & Vaulted Naval Spine
			{
				FShipInteriorShotSpec S6;
				S6.FileName = TEXT("ship_int_live_6.png");
				S6.ShipId = TEXT("sovereign_v7");
				S6.RoomKey = TEXT("spine_corridor");
				S6.Description = TEXT("Sovereign V7 live Officers' Mess Lounge, Captain's Ready Room & Naval Spine");
				S6.ShipPosSiteM = FVector(-86.0, 0.0, 0.15);
				S6.ShipYawDeg = 180.0;
				S6.bSnapBottomToZ = true;
				S6.CamMode = EShotCamMode::RoomInterior;
				S6.EyeAnchorFrac = FVector(0.0, 0.5, 0.0);
				S6.EyeOffsetM = FVector(2.40, 0.95, 1.65);
				S6.TargetAnchorFrac = FVector(0.0, 0.5, 0.0);
				S6.TargetOffsetM = FVector(6.40, -2.55, 1.25);
				S6.EyeFallbackM = FVector(0.40, 0.95, 4.95);
				S6.TargetFallbackM = FVector(4.40, -2.55, 4.55);
				S6.FovDeg = 78.f;
				S6.SunElevDeg = 24.0;
				S6.SunAzimuthOffsetDeg = -112.0;
				S6.ExtraLights = {
					{ FVector(1.50,  0.00, 5.95), 175000.f, 1150.f, 20.f, FLinearColor(1.f, 0.94f, 0.84f) },
					{ FVector(6.50,  0.00, 5.95), 175000.f, 1150.f, 20.f, FLinearColor(1.f, 0.94f, 0.84f) },
					{ FVector(4.00, -3.10, 5.90), 210000.f, 1050.f, 20.f, FLinearColor(1.f, 0.90f, 0.76f) },
					{ FVector(4.00,  3.10, 5.90), 185000.f, 1050.f, 20.f, FLinearColor(1.f, 0.92f, 0.80f) },
				};
				GShipInt.Shots.Add(MoveTemp(S6));
			}

			UE_LOG(LogSpaceKit, Display,
				TEXT("[ship_int_live] starting live UE 5.8 Vulkan SM6 V7 ship cockpit & interior showcase across %d shots"),
				GShipInt.Shots.Num());
		}

		if (GShipInt.ShotIdx >= GShipInt.Shots.Num())
		{
			CleanupActiveShip();
			if (ASpaceSite* DoneSite = GShipInt.Site.Get())
			{
				Ctx.ArdenStreamedActors.Remove(DoneSite);
				DoneSite->Destroy();
			}
			GShipInt.Site.Reset();
			Ctx.bShowcaseCameraActive = false;
			if (PC && PC->GetHUD())
			{
				PC->GetHUD()->bShowHUD = true;
			}
			const bool bAllOk = (Ctx.TestFailures == 0
				&& GShipInt.Shots.Num() > 0
				&& GShipInt.ShotsCaptured == GShipInt.Shots.Num());
			UE_LOG(LogSpaceKit, Display,
				TEXT("[ship_int_live] captured %d/%d live UE 5.8 V7 ship interior shots (ships_loaded=%d) | %s"),
				GShipInt.ShotsCaptured, GShipInt.Shots.Num(), GShipInt.ShipsLoaded,
				bAllOk ? TEXT("all checks passed") : TEXT("some checks FAILED"));
			UE_LOG(LogSpaceKit, Display, TEXT("[ship_int_live] done"));
			FPlatformMisc::RequestExitWithStatus(true, bAllOk ? 0 : 1);
			return;
		}

		ASpaceSite* Site = GShipInt.Site.Get();
		if (!Site)
		{
			return;
		}

		const FShipInteriorShotSpec& Shot = GShipInt.Shots[GShipInt.ShotIdx];
		GShipInt.SubClock += DeltaSeconds;

		if (GShipInt.SubPhase == 0)
		{
			CleanupActiveShip();

			const FShipReportData Report = LoadShipReport(Shot.ShipId);
			if (!Report.bValid)
			{
				UE_LOG(LogSpaceKit, Error, TEXT("[ship_int_live] failed reading V7 report JSON for %s (%s): FAILED"),
					*Shot.ShipId, *Report.ReportPath);
				++Ctx.TestFailures;
			}

			FString MeshPath;
			SpaceShips::ResolveHullStaticMeshObjectPath(SpaceShips::Class(Shot.ShipId), MeshPath);
			UStaticMesh* Mesh = MeshPath.IsEmpty() ? nullptr : LoadObject<UStaticMesh>(nullptr, *MeshPath);
			if (!Mesh)
			{
				UE_LOG(LogSpaceKit, Error, TEXT("[ship_int_live] failed loading V7 mesh for %s (%s): FAILED"),
					*Shot.ShipId, *MeshPath);
				++Ctx.TestFailures;
				++GShipInt.ShotIdx;
				GShipInt.SubClock = 0.0;
				return;
			}

			FVector PlaceM = Shot.ShipPosSiteM;
			if (Shot.bSnapBottomToZ)
			{
				const FBox MeshBounds = Mesh->GetBoundingBox();
				PlaceM.Z -= (MeshBounds.Min.Z * 0.01);
			}
			const FQuat SiteQuat = Site->GetActorQuat();
			const FVector WorldPosCm = Site->ToWorld(PlaceM);
			const FRotator WorldRot = (SiteQuat * FQuat(FVector::UpVector, FMath::DegreesToRadians(Shot.ShipYawDeg))).Rotator();
			FActorSpawnParameters ShipSpawnParams;
			ShipSpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* ShipActor = Ctx.World->SpawnActor<AStaticMeshActor>(WorldPosCm, WorldRot, ShipSpawnParams);
			if (!ShipActor || !ShipActor->GetStaticMeshComponent())
			{
				UE_LOG(LogSpaceKit, Error, TEXT("[ship_int_live] failed spawning ship actor for %s: FAILED"), *Shot.ShipId);
				++Ctx.TestFailures;
				++GShipInt.ShotIdx;
				GShipInt.SubClock = 0.0;
				return;
			}

			ShipActor->SetMobility(EComponentMobility::Movable);
			ShipActor->GetStaticMeshComponent()->SetStaticMesh(Mesh);
			ShipActor->GetStaticMeshComponent()->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			// Attach companion non-Nanite translucent glass overlay (SM_<ship>_v7_glass) if present so Hull stays 100% opaque Nanite!
			{
				const FString HullPkg = FPackageName::ObjectPathToPackageName(Mesh->GetPathName());
				const FString GlassPkg = HullPkg + TEXT("_glass");
				if (FPackageName::DoesPackageExist(GlassPkg))
				{
					const FString GlassObj = GlassPkg + TEXT(".") + FPaths::GetBaseFilename(GlassPkg);
					if (UStaticMesh* GlassMesh = LoadObject<UStaticMesh>(nullptr, *GlassObj))
					{
						UStaticMeshComponent* GlassComp = NewObject<UStaticMeshComponent>(ShipActor);
						GlassComp->SetupAttachment(ShipActor->GetStaticMeshComponent());
						GlassComp->SetMobility(EComponentMobility::Movable);
						GlassComp->SetStaticMesh(GlassMesh);
						GlassComp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
						GlassComp->SetCastShadow(false);
						GlassComp->RegisterComponent();
					}
				}
			}
			GShipInt.ActiveShip = ShipActor;
			++GShipInt.ShipsLoaded;

			// Attach warm/cool interior fill UPointLightComponents from the report lights[] plus targeted room fills.
			for (const FShipFillLight& RepLight : Report.ReportLights)
			{
				AttachInteriorFillLight(ShipActor, RepLight);
			}
			for (const FShipFillLight& ExtraLight : Shot.ExtraLights)
			{
				AttachInteriorFillLight(ShipActor, ExtraLight);
			}

			// Derive camera eye & target directly from the ship's parsed report JSON coordinates!
			FVector EyeLocalM = Shot.EyeFallbackM;
			FVector TargetLocalM = Shot.TargetFallbackM;
			if (Shot.CamMode == EShotCamMode::PilotEyeForward && Report.bHasPilotEye)
			{
				EyeLocalM = Report.PilotEyeM + Shot.EyeOffsetM;
				TargetLocalM = Report.PilotEyeM + Shot.TargetOffsetM;
			}
			else if (Shot.CamMode == EShotCamMode::RoomInterior)
			{
				if (const FBox* FoundRoom = Report.RoomsM.Find(Shot.RoomKey.ToLower()))
				{
					const FVector EyeBase(
						FMath::Lerp(FoundRoom->Min.X, FoundRoom->Max.X, Shot.EyeAnchorFrac.X),
						FMath::Lerp(FoundRoom->Min.Y, FoundRoom->Max.Y, Shot.EyeAnchorFrac.Y),
						FoundRoom->Min.Z);
					const FVector TargetBase(
						FMath::Lerp(FoundRoom->Min.X, FoundRoom->Max.X, Shot.TargetAnchorFrac.X),
						FMath::Lerp(FoundRoom->Min.Y, FoundRoom->Max.Y, Shot.TargetAnchorFrac.Y),
						FoundRoom->Min.Z);
					EyeLocalM = EyeBase + Shot.EyeOffsetM;
					TargetLocalM = TargetBase + Shot.TargetOffsetM;
				}
			}

			const FTransform ShipXf = ShipActor->GetActorTransform();
			const FVector EyeCm = ShipXf.TransformPosition(EyeLocalM * 100.0);
			const FVector TargetCm = ShipXf.TransformPosition(TargetLocalM * 100.0);
			const FVector EyeUp = ShipActor->GetActorUpVector().GetSafeNormal();
			const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
			Ctx.Camera->SetActorLocationAndRotation(EyeCm, FRotationMatrix::MakeFromXZ(LookDir, EyeUp).Rotator());
			Ctx.Camera->GetCameraComponent()->SetFieldOfView(Shot.FovDeg);
			if (PC && PC->GetViewTarget() != Ctx.Camera)
			{
				PC->SetViewTarget(Ctx.Camera);
			}

			// Daylight planetary sun positioned cleanly for both unobstructed cockpit vistas & skylight bounce.
			const auto ToPlanetDir = [](const FVector& V)
			{
				return planet::normalized(planet::Vec3d(V.X, -V.Y, V.Z));
			};
			const planet::Vec3d UpPlanet = ToPlanetDir(EyeUp);
			const planet::Vec3d LookPlanet = ToPlanetDir(LookDir);
			planet::Vec3d LookFlat = LookPlanet - UpPlanet * planet::dot(LookPlanet, UpPlanet);
			LookFlat = (planet::length(LookFlat) < 1e-4) ? ToPlanetDir(Site->GetActorForwardVector()) : planet::normalized(LookFlat);
			const planet::Vec3d RightPlanet = planet::normalized(planet::cross(LookFlat, UpPlanet));
			const double AzRad = FMath::DegreesToRadians(Shot.SunAzimuthOffsetDeg);
			const double ElRad = FMath::DegreesToRadians(Shot.SunElevDeg);
			const planet::Vec3d SunHoriz = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
			const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));
			Ctx.SunPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm) + ToSun * ASpaceSky::SunDistanceM;
			Ctx.ViewPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm);

			UE_LOG(LogSpaceKit, Display,
				TEXT("[ship_int_live] prepared %s (%s, room=%s) | mesh=%s | rooms=%d lights=%d | eye=(%.2f,%.2f,%.2f)->(%.2f,%.2f,%.2f)"),
				*Shot.FileName, *Shot.ShipId, *Shot.RoomKey, *MeshPath,
				Report.RoomsM.Num(), GShipInt.LightsSpawnedThisShot,
				EyeLocalM.X, EyeLocalM.Y, EyeLocalM.Z,
				TargetLocalM.X, TargetLocalM.Y, TargetLocalM.Z);

			GShipInt.SubPhase = 1;
			GShipInt.SubClock = 0.0;
			GShipInt.QuietClock = 0.0;
			GShipInt.bRecapturedSky = false;
			GShipInt.bLoggedTimeout = false;
		}
		else if (GShipInt.SubPhase == 1)
		{
			if (!GShipInt.bRecapturedSky && GShipInt.SubClock >= 0.5 && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->RecaptureSky();
				GShipInt.bRecapturedSky = true;
			}
			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GShipInt.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bReady = GShipInt.SubClock >= 1.8 && !bCompiling
				&& Ctx.Planet->IsSettled() && Ctx.Planet->NumChunks() > 20;
			GShipInt.QuietClock = bReady ? (GShipInt.QuietClock + DeltaSeconds) : 0.0;
			const bool bTimedOut = GShipInt.SubClock > 120.0;
			if (bTimedOut && !GShipInt.bLoggedTimeout)
			{
				GShipInt.bLoggedTimeout = true;
				UE_LOG(LogSpaceKit, Warning, TEXT("[ship_int_live] %s: settle cap reached after %.0f s"),
					*Shot.FileName, GShipInt.SubClock);
			}
			if (GShipInt.QuietClock >= 3.5 || bTimedOut)
			{
				GShipInt.PendingPath = Ctx.ShotDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*Ctx.ShotDir, true);
				IFileManager::Get().Delete(*GShipInt.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GShipInt.PendingPath, false, false);
				GShipInt.SubPhase = 2;
				GShipInt.SubClock = 0.0;
			}
		}
		else if (GShipInt.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GShipInt.PendingPath) > 0;
			if (!bWritten && GShipInt.SubClock < 20.0)
			{
				return;
			}
			if (bWritten)
			{
				++GShipInt.ShotsCaptured;
			}
			else
			{
				++Ctx.TestFailures;
			}
			UE_LOG(LogSpaceKit, Display,
				TEXT("[ship_int_live] shot %s (%s) | %s | lights=%d chunks=%d"),
				*Shot.FileName, bWritten ? TEXT("ok") : TEXT("FAILED"),
				*Shot.Description, GShipInt.LightsSpawnedThisShot, Ctx.Planet->NumChunks());
			++GShipInt.ShotIdx;
			GShipInt.SubPhase = 0;
			GShipInt.SubClock = 0.0;
		}
	}
}

// --- Live UE 5.8 Vulkan SM6 Kharis Flagship Outposts Showcase (-PlanetKharisOutpostShowcase) ---
// Triggered without header changes via `-PlanetV6FleetShowcase -PlanetKharisOutpostShowcase`
// (or `-PlanetArdenShowcase -PlanetKharisOutpostShowcase`).

namespace SpaceKharisOutpostShowcaseDetail
{
	struct FKharisFillLight
	{
		FVector LocalPosM = FVector::ZeroVector;
		float Lumens = 180000.f;
		float RadiusCm = 2400.f;
		FLinearColor Color = FLinearColor(1.0f, 0.72f, 0.42f);
	};

	struct FKharisOutpostShot
	{
		FString FileName;
		FString SiteAssetId;
		FString SiteTitle;
		FString Description;
		double FootprintSampleRadiusM = 150.0;
		FVector2D CoreBoundsMinM = FVector2D(-60.0, -60.0);
		FVector2D CoreBoundsMaxM = FVector2D(60.0, 60.0);
		int32 ParkShipPadIdx = INDEX_NONE;
		uint32 PeopleSeed = 4101u;
		FVector EyeSiteM = FVector::ZeroVector;
		FVector TargetSiteM = FVector::ZeroVector;
		float FovDeg = 58.f;
		double SunElevDeg = 26.0;
		double SunAzimuthOffsetDeg = -115.0;
		bool bGroundLevel = false;
		bool bInterior = false;
		TArray<FKharisFillLight> FillLights;
	};

	struct FKharisOutpostState
	{
		bool bInitialized = false;
		uint64 LastTickFrame = MAX_uint64;
		TArray<FKharisOutpostShot> Shots;
		int32 ShotIdx = 0;
		int32 SubPhase = 0; // 0 = spawn/reuse site & frame camera, 1 = settle & recapture sky, 2 = await write
		double SubClock = 0.0;
		double QuietClock = 0.0;
		bool bRecapturedSky = false;
		bool bLoggedTimeout = false;
		FString PendingPath;
		int32 ShotsCaptured = 0;
		FString ActiveSiteId;
		TWeakObjectPtr<ASpaceSite> ActiveSite;
		TArray<TWeakObjectPtr<UPointLightComponent>> ActiveFillLights;
		int32 CamClearId = -1;
		double FrameSum = 0.0;
		double GameSum = 0.0;
		double RenderSum = 0.0;
		double GpuSum = 0.0;
		int32 FrameCount = 0;
	};

	static FKharisOutpostState GKharisOutposts;

	static void BuildShotSpecs(TArray<FKharisOutpostShot>& OutShots)
	{
		OutShots.Reset();

		// 1. kharis_loc_15 (Citadel Red-Bastion) — Aerial 3/4 showcasing the 128x64m Forward XL Desert Capital-Ship Fleet Berth & natural canyon fit
		{
			FKharisOutpostShot Shot;
			Shot.FileName = TEXT("kharis_outpost_live_1.png");
			Shot.SiteAssetId = TEXT("kharis_loc_15");
			Shot.SiteTitle = TEXT("CITADEL RED-BASTION");
			Shot.Description = TEXT("Citadel Red-Bastion Aerial 3/4 (128x64m Forward XL Capital Berth)");
			Shot.FootprintSampleRadiusM = 210.0;
			Shot.CoreBoundsMinM = FVector2D(-96.0, -196.0);
			Shot.CoreBoundsMaxM = FVector2D(96.0, 142.0);
			Shot.ParkShipPadIdx = 1; // CAPITAL BERTH ALPHA at (0, -164, 0.06)
			Shot.PeopleSeed = 4151u;
			Shot.EyeSiteM = FVector(-210.0, -330.0, 128.0);
			Shot.TargetSiteM = FVector(10.0, -40.0, 14.0);
			Shot.FovDeg = 54.f;
			Shot.SunElevDeg = 28.0;
			Shot.SunAzimuthOffsetDeg = -115.0;
			Shot.bGroundLevel = false;
			Shot.bInterior = false;
			OutShots.Add(MoveTemp(Shot));
		}

		// 2. kharis_loc_15 (Citadel Red-Bastion) — Human-eye central runway & hangar trench walk-in facing war-room & flush blast vestibule
		{
			FKharisOutpostShot Shot;
			Shot.FileName = TEXT("kharis_outpost_live_2.png");
			Shot.SiteAssetId = TEXT("kharis_loc_15");
			Shot.SiteTitle = TEXT("CITADEL RED-BASTION");
			Shot.Description = TEXT("Citadel Red-Bastion Ground Hangar Trench & War-Room Walk-In");
			Shot.FootprintSampleRadiusM = 210.0;
			Shot.CoreBoundsMinM = FVector2D(-96.0, -196.0);
			Shot.CoreBoundsMaxM = FVector2D(96.0, 142.0);
			Shot.ParkShipPadIdx = 1;
			Shot.PeopleSeed = 4151u;
			Shot.EyeSiteM = FVector(-5.5, -22.0, 2.15);
			Shot.TargetSiteM = FVector(0.0, 74.0, 8.2);
			Shot.FovDeg = 58.f;
			Shot.SunElevDeg = 24.0;
			Shot.SunAzimuthOffsetDeg = -118.0;
			Shot.bGroundLevel = true;
			Shot.bInterior = false;
			OutShots.Add(MoveTemp(Shot));
		}

		// 3. kharis_loc_11 (Red-Slag Smelter Works) — Interior inside the 864 m^2 Monumental Smelter Hall (MicroKit props & zero terrace curbs)
		{
			FKharisOutpostShot Shot;
			Shot.FileName = TEXT("kharis_outpost_live_3.png");
			Shot.SiteAssetId = TEXT("kharis_loc_11");
			Shot.SiteTitle = TEXT("RED-SLAG SMELTER WORKS");
			Shot.Description = TEXT("Red-Slag Refinery 864m2 Monumental Smelter Hall Interior");
			Shot.FootprintSampleRadiusM = 145.0;
			Shot.CoreBoundsMinM = FVector2D(-56.0, -32.0);
			Shot.CoreBoundsMaxM = FVector2D(56.0, 154.0);
			Shot.ParkShipPadIdx = INDEX_NONE;
			Shot.PeopleSeed = 4111u;
			Shot.EyeSiteM = FVector(-13.0, 129.0, 6.2);
			Shot.TargetSiteM = FVector(8.0, 143.5, 6.0);
			Shot.FovDeg = 68.f;
			Shot.SunElevDeg = 24.0;
			Shot.SunAzimuthOffsetDeg = -112.0;
			Shot.bGroundLevel = false;
			Shot.bInterior = true;
			// Supplement JSON crucible lights so dark industrial steel inside the 864m2 hall stays crisp under desert daylight auto-exposure.
			Shot.FillLights.Add({FVector(-6.0, 134.0, 9.2), 185000.f, 2600.f, FLinearColor(1.0f, 0.76f, 0.48f)});
			Shot.FillLights.Add({FVector(6.5, 142.0, 9.2), 185000.f, 2600.f, FLinearColor(1.0f, 0.66f, 0.34f)});
			OutShots.Add(MoveTemp(Shot));
		}

		// 4. kharis_loc_06 (Sirocco Arch Waystation) — Sunlit domed adobe frontier settlement human-eye shot through East Courtyard Arch
		{
			FKharisOutpostShot Shot;
			Shot.FileName = TEXT("kharis_outpost_live_4.png");
			Shot.SiteAssetId = TEXT("kharis_loc_06");
			Shot.SiteTitle = TEXT("SIROCCO ARCH WAYSTATION");
			Shot.Description = TEXT("Sirocco Arch Sunlit Domed Adobe Courtyard & Bazaar Arch");
			Shot.FootprintSampleRadiusM = 58.0;
			Shot.CoreBoundsMinM = FVector2D(-38.0, -28.0);
			Shot.CoreBoundsMaxM = FVector2D(66.0, 38.0);
			Shot.ParkShipPadIdx = INDEX_NONE;
			Shot.PeopleSeed = 4061u;
			Shot.EyeSiteM = FVector(29.0, 0.0, 1.85);
			Shot.TargetSiteM = FVector(-14.0, 6.0, 3.8);
			Shot.FovDeg = 60.f;
			Shot.SunElevDeg = 27.0;
			Shot.SunAzimuthOffsetDeg = -128.0;
			Shot.bGroundLevel = true;
			Shot.bInterior = false;
			OutShots.Add(MoveTemp(Shot));
		}
	}

	static void FindFlatKharisAnchor(
		APlanetActor* KharisPlanet,
		const double SampleRadiusM,
		const TArray<FVector>& AvoidWorldCm,
		FVector& OutSitePosCm,
		FVector& OutUp,
		FVector& OutNorth,
		double& OutReliefM)
	{
		const planet::TerrainModel& TModel = KharisPlanet->Terrain();
		const double RadM = TModel.radiusM();
		const double StepFull = SampleRadiusM / FMath::Max(RadM, 1000.0);
		const double StepHalf = (SampleRadiusM * 0.5) / FMath::Max(RadM, 1000.0);
		const double StepDiag = StepFull * 0.70710678;

		planet::Vec3d BestDir(1.0, 0.0, 0.0);
		double BestBaseH = 0.0;
		double BestRelief = 1.0e9;
		bool bFound = false;

		for (int32 LatIdx = -4; LatIdx <= 4; ++LatIdx)
		{
			const double Lat = static_cast<double>(LatIdx) * 0.18;
			const double CosLat = FMath::Cos(Lat);
			const double SinLat = FMath::Sin(Lat);
			for (int32 LonIdx = 0; LonIdx < 24; ++LonIdx)
			{
				const double Lon = static_cast<double>(LonIdx) * (2.0 * PI / 24.0);
				const planet::Vec3d Dir = planet::normalized(planet::Vec3d(CosLat * FMath::Cos(Lon), CosLat * FMath::Sin(Lon), SinLat));
				const double H0 = TModel.heightAt(Dir);
				if (H0 <= 2.0)
				{
					continue;
				}
				const FVector CandWorldCm = KharisPlanet->FromPlanetM(Dir * (RadM + H0));
				bool bTooClose = false;
				for (const FVector& AvoidCm : AvoidWorldCm)
				{
					if (FVector::DistSquared(CandWorldCm, AvoidCm) < (250000.0 * 250000.0))
					{
						bTooClose = true;
						break;
					}
				}
				if (bTooClose)
				{
					continue;
				}
				const planet::Vec3d Pole = FMath::Abs(Dir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
				const planet::Vec3d North = planet::normalized(planet::cross(Dir, planet::normalized(planet::cross(Pole, Dir))));
				const planet::Vec3d East = planet::normalized(planet::cross(North, Dir));

				double MinH = H0;
				double MaxH = H0;
				const planet::Vec3d Offsets[12] = {
					North * StepFull, North * -StepFull, East * StepFull, East * -StepFull,
					(North + East) * StepDiag, (North - East) * StepDiag,
					(North * -1.0 + East) * StepDiag, (North * -1.0 - East) * StepDiag,
					North * StepHalf, North * -StepHalf, East * StepHalf, East * -StepHalf
				};
				for (const planet::Vec3d& Off : Offsets)
				{
					const double SampleH = TModel.heightAt(planet::normalized(Dir + Off));
					MinH = FMath::Min(MinH, SampleH);
					MaxH = FMath::Max(MaxH, SampleH);
				}
				const double Relief = MaxH - MinH;
				if (Relief < BestRelief)
				{
					BestRelief = Relief;
					BestDir = Dir;
					BestBaseH = H0;
					bFound = true;
				}
			}
		}

		if (!bFound)
		{
			BestBaseH = TModel.heightAt(BestDir);
			BestRelief = 0.0;
		}
		OutSitePosCm = KharisPlanet->FromPlanetM(BestDir * (RadM + BestBaseH));
		OutUp = KharisPlanet->UpAt(OutSitePosCm).GetSafeNormal();
		const planet::Vec3d Pole = FMath::Abs(BestDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
		const planet::Vec3d NorthVec = planet::cross(BestDir, planet::normalized(planet::cross(Pole, BestDir)));
		OutNorth = PlanetUnreal::Direction(NorthVec).GetSafeNormal();
		OutReliefM = BestRelief;
	}

	static void ClearFillLights()
	{
		for (TWeakObjectPtr<UPointLightComponent>& WeakLight : GKharisOutposts.ActiveFillLights)
		{
			if (UPointLightComponent* Comp = WeakLight.Get())
			{
				Comp->DestroyComponent();
			}
		}
		GKharisOutposts.ActiveFillLights.Reset();
	}

	static void ClearCamHole(APlanetActor* KharisPlanet)
	{
		if (GKharisOutposts.CamClearId >= 0 && KharisPlanet)
		{
			KharisPlanet->RemoveClearing(GKharisOutposts.CamClearId);
			GKharisOutposts.CamClearId = -1;
		}
	}

	static void CleanupActiveSite(FContext& Ctx)
	{
		ClearFillLights();
		ClearCamHole(Ctx.KharisPlanet);
		if (ASpaceSite* Site = GKharisOutposts.ActiveSite.Get())
		{
			Site->ClearPlanetClearings();
			Ctx.ArdenStreamedActors.Remove(Site);
			Site->Destroy();
		}
		GKharisOutposts.ActiveSite.Reset();
		GKharisOutposts.ActiveSiteId.Reset();
	}

	void Tick(FContext& Ctx, const float DeltaSeconds)
	{
		if (!Ctx.World || !Ctx.Camera || !Ctx.Ship)
		{
			return;
		}
		if (GKharisOutposts.LastTickFrame == GFrameCounter)
		{
			return;
		}
		GKharisOutposts.LastTickFrame = GFrameCounter;

		if (Ctx.Walker)
		{
			Ctx.Walker->Script = ASpaceCharacter::FCommands();
		}

		APlayerController* PC = Ctx.World->GetFirstPlayerController();

		if (!GKharisOutposts.bInitialized)
		{
			GKharisOutposts = FKharisOutpostState();
			GKharisOutposts.bInitialized = true;
			GKharisOutposts.LastTickFrame = GFrameCounter;
			Ctx.bShowcaseCameraActive = true;
			Ctx.bArdenPlacesPopulated = true;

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
			if (GEngine)
			{
				GEngine->Exec(Ctx.World, TEXT("r.VT.MaxUploadsPerFrame 64"));
				GEngine->Exec(Ctx.World, TEXT("r.Streaming.Boost 4"));
			}

			if (!Ctx.KharisPlanet)
			{
				UE_LOG(LogSpaceKit, Error, TEXT("[kharis_outpost_live] Kharis planet actor not found in LandableWorlds: FAILED"));
				++Ctx.TestFailures;
				UE_LOG(LogSpaceKit, Display, TEXT("[kharis_outpost_live] done"));
				FPlatformMisc::RequestExitWithStatus(true, 1);
				return;
			}

			BuildShotSpecs(GKharisOutposts.Shots);
			UE_LOG(LogSpaceKit, Display,
				TEXT("[kharis_outpost_live] starting live UE 5.8 Vulkan SM6 Kharis Flagship Outposts Showcase (%d shots on Kharis)"),
				GKharisOutposts.Shots.Num());
		}

		if (GKharisOutposts.ShotIdx >= GKharisOutposts.Shots.Num())
		{
			CleanupActiveSite(Ctx);
			Ctx.bShowcaseCameraActive = false;
			if (PC && PC->GetHUD())
			{
				PC->GetHUD()->bShowHUD = true;
			}
			const bool bAllOk = (Ctx.TestFailures == 0
				&& GKharisOutposts.Shots.Num() > 0
				&& GKharisOutposts.ShotsCaptured == GKharisOutposts.Shots.Num());
			UE_LOG(LogSpaceKit, Display,
				TEXT("[kharis_outpost_live] captured %d/%d live UE 5.8 Kharis outpost shots | %s"),
				GKharisOutposts.ShotsCaptured, GKharisOutposts.Shots.Num(),
				bAllOk ? TEXT("all checks passed") : TEXT("some checks FAILED"));
			UE_LOG(LogSpaceKit, Display, TEXT("[kharis_outpost_live] done"));
			FPlatformMisc::RequestExitWithStatus(true, bAllOk ? 0 : 1);
			return;
		}

		const FKharisOutpostShot& Shot = GKharisOutposts.Shots[GKharisOutposts.ShotIdx];
		GKharisOutposts.SubClock += DeltaSeconds;

		if (GKharisOutposts.SubPhase == 0)
		{
			ClearCamHole(Ctx.KharisPlanet);
			ClearFillLights();

			// Spawn or reuse the target Kharis outpost on a verified flat sunlit desert basin.
			if (!GKharisOutposts.ActiveSite.IsValid() || !GKharisOutposts.ActiveSiteId.Equals(Shot.SiteAssetId, ESearchCase::IgnoreCase))
			{
				CleanupActiveSite(Ctx);

				TArray<FVector> AvoidPointsCm;
				for (const TObjectPtr<ASpaceSite>& Existing : Ctx.ExistingSites)
				{
					if (Existing)
					{
						AvoidPointsCm.Add(Existing->GetActorLocation());
					}
				}
				FVector SitePosCm = FVector::ZeroVector;
				FVector SiteUp = FVector::UpVector;
				FVector SiteNorth = FVector::ForwardVector;
				double ReliefM = 0.0;
				FindFlatKharisAnchor(Ctx.KharisPlanet, Shot.FootprintSampleRadiusM, AvoidPointsCm, SitePosCm, SiteUp, SiteNorth, ReliefM);

				const FRotator SiteRot = FRotationMatrix::MakeFromZX(SiteUp, SiteNorth).Rotator();
				TArray<planet::TerrainModel::SitePadPatch> PadPatches;
				double OuterBoundRadiusM = Shot.FootprintSampleRadiusM;
				ASpaceSite::BuildMicroGradePatchesFromReport(Shot.SiteAssetId, PadPatches, OuterBoundRadiusM, 14.0);
				if (PadPatches.IsEmpty())
				{
					planet::TerrainModel::SitePadPatch FallbackPatch;
					const FVector2D CoreCenterM = (Shot.CoreBoundsMinM + Shot.CoreBoundsMaxM) * 0.5;
					const FVector2D CoreHalfM = (Shot.CoreBoundsMaxM - Shot.CoreBoundsMinM).GetAbs() * 0.5;
					FallbackPatch.centerEastM = -CoreCenterM.Y;
					FallbackPatch.centerNorthM = CoreCenterM.X;
					FallbackPatch.halfX = FMath::Max(CoreHalfM.X, 12.0);
					FallbackPatch.halfY = FMath::Max(CoreHalfM.Y, 12.0);
					FallbackPatch.cosYaw = 0.0;
					FallbackPatch.sinYaw = 1.0;
					FallbackPatch.floorRelM = 0.0;
					FallbackPatch.blendM = 14.0;
					FallbackPatch.bInteriorCutGuard = true;
					PadPatches.Add(FallbackPatch);
				}

				const planet::Vec3d SiteDir = planet::normalized(Ctx.KharisPlanet->ToPlanetM(SitePosCm));
				const planet::Vec3d SiteNorthPlanet = planet::normalized(planet::Vec3d(SiteNorth.X, -SiteNorth.Y, SiteNorth.Z));
				const double GradedH = Ctx.KharisPlanet->AddMicroGradedSite(
					SiteDir,
					SiteNorthPlanet,
					FMath::Max(OuterBoundRadiusM, Shot.FootprintSampleRadiusM),
					PadPatches);
				const FVector SeatedSitePosCm = Ctx.KharisPlanet->FromPlanetM(
					SiteDir * (Ctx.KharisPlanet->Terrain().radiusM() + GradedH));

				FActorSpawnParameters SpawnParams;
				SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
				ASpaceSite* Spawned = Ctx.World->SpawnActor<ASpaceSite>(SeatedSitePosCm, SiteRot, SpawnParams);
				if (!Spawned || !Spawned->Build(Shot.SiteAssetId, FSpaceSystem::Kharis, Shot.SiteTitle))
				{
					UE_LOG(LogSpaceKit, Error, TEXT("[kharis_outpost_live] failed building Kharis site '%s': FAILED"), *Shot.SiteAssetId);
					if (Spawned)
					{
						Spawned->Destroy();
					}
					++Ctx.TestFailures;
					++GKharisOutposts.ShotIdx;
					GKharisOutposts.SubPhase = 0;
					GKharisOutposts.SubClock = 0.0;
					return;
				}

				Spawned->BindToPlanet(Ctx.KharisPlanet);
				Spawned->Populate(Shot.PeopleSeed, Ctx.Factions);

				GKharisOutposts.ActiveSite = Spawned;
				GKharisOutposts.ActiveSiteId = Shot.SiteAssetId;
				Ctx.ArdenStreamedActors.Add(Spawned);

				UE_LOG(LogSpaceKit, Display,
					TEXT("[kharis_outpost_live] spawned %s (%s) on Kharis | relief=%.2f m micro_patches=%d skirts=%d pylons=%d | pads=%d folk=%d"),
					*Shot.SiteTitle, *Shot.SiteAssetId, ReliefM, PadPatches.Num(),
					Spawned->GetAutoFoundationSkirtsSpawned(), Spawned->GetAutoSupportPylonsSpawned(),
					Spawned->Pads().Num(), Spawned->Folk().Num());
			}

			ASpaceSite* Site = GKharisOutposts.ActiveSite.Get();
			if (!Site)
			{
				return;
			}

			// Park the Wyvern hero ship on the XL capital berth when requested for authentic scale.
			if (Shot.ParkShipPadIdx != INDEX_NONE && Site->Pads().IsValidIndex(Shot.ParkShipPadIdx))
			{
				Ctx.Ship->SetActorHiddenInGame(false);
				Ctx.Ship->ParkOnPad(Ctx.KharisPlanet, Site->Pads()[Shot.ParkShipPadIdx]);
			}
			else
			{
				Ctx.Ship->SetActorHiddenInGame(true);
			}

			// Attach optional interior fill lights for enclosed monumental halls under desert daylight exposure.
			if (!Shot.FillLights.IsEmpty() && Site->GetRootComponent())
			{
				for (const FKharisFillLight& LSpec : Shot.FillLights)
				{
					UPointLightComponent* LightComp = NewObject<UPointLightComponent>(Site);
					if (LightComp)
					{
						LightComp->SetupAttachment(Site->GetRootComponent());
						LightComp->SetMobility(EComponentMobility::Movable);
						LightComp->SetRelativeLocation(ASpaceSite::SiteLocalCm(LSpec.LocalPosM, true));
						LightComp->SetIntensityUnits(ELightUnits::Lumens);
						LightComp->SetIntensity(LSpec.Lumens);
						LightComp->SetLightColor(LSpec.Color);
						LightComp->SetAttenuationRadius(LSpec.RadiusCm);
						LightComp->SetSourceRadius(65.f);
						LightComp->SetCastShadows(false);
						LightComp->RegisterComponent();
						GKharisOutposts.ActiveFillLights.Add(LightComp);
					}
				}
			}

			FVector EyeCm = Site->ToWorld(Shot.EyeSiteM);
			const FVector TargetCm = Site->ToWorld(Shot.TargetSiteM);
			const FVector EyeGroundCm = Ctx.KharisPlanet->GroundUnder(EyeCm);
			const FVector EyeUp = Ctx.KharisPlanet->UpAt(EyeCm).GetSafeNormal();
			if (!Shot.bInterior)
			{
				const double MinAboveCm = Shot.bGroundLevel ? 175.0 : 1800.0;
				const double CurAboveCm = FVector::DotProduct(EyeCm - EyeGroundCm, EyeUp);
				if (CurAboveCm < MinAboveCm)
				{
					EyeCm = EyeGroundCm + EyeUp * MinAboveCm;
				}
			}

			if (Shot.bGroundLevel && !Shot.bInterior)
			{
				const FTransform CamFrame(FRotationMatrix::MakeFromZX(EyeUp, (TargetCm - EyeCm).GetSafeNormal()).Rotator(), EyeCm);
				GKharisOutposts.CamClearId = Ctx.KharisPlanet->AddClearing(
					CamFrame, FBox(FVector(-450.0, -450.0, -600.0), FVector(450.0, 450.0, 1400.0)), true);
			}

			const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
			Ctx.Camera->SetActorLocationAndRotation(EyeCm, FRotationMatrix::MakeFromXZ(LookDir, EyeUp).Rotator());
			Ctx.Camera->GetCameraComponent()->SetFieldOfView(Shot.FovDeg);
			if (PC && PC->GetViewTarget() != Ctx.Camera)
			{
				PC->SetViewTarget(Ctx.Camera);
			}

			// Warm golden desert sunlight tailored to Kharis horizon and camera heading.
			const auto ToPlanetDir = [](const FVector& V)
			{
				return planet::normalized(planet::Vec3d(V.X, -V.Y, V.Z));
			};
			const planet::Vec3d UpPlanet = ToPlanetDir(EyeUp);
			const planet::Vec3d LookPlanet = ToPlanetDir(LookDir);
			planet::Vec3d LookFlat = LookPlanet - UpPlanet * planet::dot(LookPlanet, UpPlanet);
			LookFlat = (planet::length(LookFlat) < 1e-4)
				? ToPlanetDir(Site->GetActorForwardVector())
				: planet::normalized(LookFlat);
			const planet::Vec3d RightPlanet = planet::normalized(planet::cross(LookFlat, UpPlanet));
			const double AzRad = FMath::DegreesToRadians(Shot.SunAzimuthOffsetDeg);
			const double ElRad = FMath::DegreesToRadians(Shot.SunElevDeg);
			const planet::Vec3d SunHoriz = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
			const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));
			Ctx.SunPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm) + ToSun * ASpaceSky::SunDistanceM;
			Ctx.ViewPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm);

			GKharisOutposts.SubPhase = 1;
			GKharisOutposts.SubClock = 0.0;
			GKharisOutposts.QuietClock = 0.0;
			GKharisOutposts.bRecapturedSky = false;
			GKharisOutposts.bLoggedTimeout = false;
			GKharisOutposts.FrameSum = 0.0;
			GKharisOutposts.GameSum = 0.0;
			GKharisOutposts.RenderSum = 0.0;
			GKharisOutposts.GpuSum = 0.0;
			GKharisOutposts.FrameCount = 0;
		}
		else if (GKharisOutposts.SubPhase == 1)
		{
			if (!GKharisOutposts.bRecapturedSky && GKharisOutposts.SubClock >= 0.5 && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->RecaptureSky();
				GKharisOutposts.bRecapturedSky = true;
			}
			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GKharisOutposts.SubClock < 25.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bReady = GKharisOutposts.SubClock >= 1.8 && !bCompiling
				&& Ctx.KharisPlanet->IsSettled() && Ctx.KharisPlanet->NumChunks() > 20;
			if (bReady)
			{
				GKharisOutposts.QuietClock += DeltaSeconds;
				if (GKharisOutposts.QuietClock > 1.2)
				{
					GKharisOutposts.FrameSum += FApp::GetDeltaTime();
					GKharisOutposts.GameSum += FPlatformTime::ToMilliseconds(GGameThreadTime);
					GKharisOutposts.RenderSum += FPlatformTime::ToMilliseconds(GRenderThreadTime);
					GKharisOutposts.GpuSum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
					++GKharisOutposts.FrameCount;
				}
			}
			else
			{
				GKharisOutposts.QuietClock = 0.0;
				GKharisOutposts.FrameSum = 0.0;
				GKharisOutposts.GameSum = 0.0;
				GKharisOutposts.RenderSum = 0.0;
				GKharisOutposts.GpuSum = 0.0;
				GKharisOutposts.FrameCount = 0;
			}

			const bool bTimedOut = GKharisOutposts.SubClock > 150.0;
			if (bTimedOut && !GKharisOutposts.bLoggedTimeout)
			{
				GKharisOutposts.bLoggedTimeout = true;
				UE_LOG(LogSpaceKit, Warning, TEXT("[kharis_outpost_live] %s: settle cap reached after %.0f s (chunks=%d, settled=%d)"),
					*Shot.FileName, GKharisOutposts.SubClock,
					Ctx.KharisPlanet->NumChunks(), Ctx.KharisPlanet->IsSettled() ? 1 : 0);
			}

			if (GKharisOutposts.QuietClock >= 3.5 || bTimedOut)
			{
				GKharisOutposts.PendingPath = Ctx.ShotDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*Ctx.ShotDir, true);
				IFileManager::Get().Delete(*GKharisOutposts.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GKharisOutposts.PendingPath, false, false);
				GKharisOutposts.SubPhase = 2;
				GKharisOutposts.SubClock = 0.0;
			}
		}
		else if (GKharisOutposts.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GKharisOutposts.PendingPath) > 0;
			if (!bWritten && GKharisOutposts.SubClock < 20.0)
			{
				return;
			}
			const double AvgMs = GKharisOutposts.FrameCount > 0 ? (GKharisOutposts.FrameSum / GKharisOutposts.FrameCount) * 1000.0 : 0.0;
			const double Fps = AvgMs > 0.0 ? 1000.0 / AvgMs : 0.0;
			const double GameMs = GKharisOutposts.FrameCount > 0 ? GKharisOutposts.GameSum / GKharisOutposts.FrameCount : 0.0;
			const double RenderMs = GKharisOutposts.FrameCount > 0 ? GKharisOutposts.RenderSum / GKharisOutposts.FrameCount : 0.0;
			const double GpuMs = GKharisOutposts.FrameCount > 0 ? GKharisOutposts.GpuSum / GKharisOutposts.FrameCount : 0.0;
			const int32 FolkCount = GKharisOutposts.ActiveSite.IsValid() ? GKharisOutposts.ActiveSite->Folk().Num() : 0;
			const bool bOk = bWritten && Ctx.KharisPlanet->NumChunks() > 20;
			if (bOk)
			{
				++GKharisOutposts.ShotsCaptured;
			}
			else
			{
				++Ctx.TestFailures;
			}
			UE_LOG(LogSpaceKit, Display,
				TEXT("[kharis_outpost_live] shot %s (%s) | %s | chunks=%d folk=%d lights=%d | %.1f fps (%.1f ms: game %.1f render %.1f gpu %.1f)"),
				*Shot.FileName, bOk ? TEXT("ok") : TEXT("FAILED"),
				*Shot.Description, Ctx.KharisPlanet->NumChunks(), FolkCount, GKharisOutposts.ActiveFillLights.Num(),
				Fps, AvgMs, GameMs, RenderMs, GpuMs);

			ClearCamHole(Ctx.KharisPlanet);
			++GKharisOutposts.ShotIdx;
			GKharisOutposts.SubPhase = 0;
			GKharisOutposts.SubClock = 0.0;
		}
	}
}
