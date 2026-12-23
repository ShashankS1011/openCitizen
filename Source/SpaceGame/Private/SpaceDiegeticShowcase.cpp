// Standalone Live UE 5.8 Star-Citizen Diegetic World-Space UI Showcase (-PlanetDiegeticScreenShowcase).
// Track UI-SC — Phase A Lane 1 Part B (Seam C standalone translation unit; zero edits to SpaceKitTest.cpp).
//
// Captures 6 crisp, razor-sharp live UE 5.8 Vulkan SM6 shots (`diegetic_ui_live_1.png` .. `diegetic_ui_live_6.png`)
// and logs sentinel `[diegetic_ui_live] done`:
//   1. diegetic_ui_live_1.png : Twin cockpit MFDs (PWR Power Triangle + SHD 4-Quadrant Shield Hardening) w/ live hover reticle
//   2. diegetic_ui_live_2.png : Twin cockpit MFDs (WEP Fire Groups/Turret AI + HEAT Thermal Core & Cryo-Vent)
//   3. diegetic_ui_live_3.png : Twin cockpit MFDs (STS Self-Status Gear/Ramp/4-Channel Beam Lights + NAV Jump Route)
//   4. diegetic_ui_live_4.png : World-space 8-Floor Elevator Cab Directory + Airlock B2 Pressurized/Locked Panel
//   5. diegetic_ui_live_5.png : World-space Pad Alpha Hangar Ops Terminal + 3-Bay Ship Engineering Rack (POWER/ENGINE/COOLER)
//   6. diegetic_ui_live_6.png : World-space Trade & Civic Kiosk (live FSpaceMenu on 3D glass) + Unpowered Blackout Panel
//
// Coordinator Step 2 glue (~6 lines in SpaceKitTest.cpp):
//   namespace SpaceDiegeticShowcaseDetail { struct FContext { ... }; void Tick(FContext& Ctx, float DeltaSeconds); }
//   if (FParse::Param(FCommandLine::Get(), TEXT("PlanetDiegeticScreenShowcase"))) { ... Tick(Ctx, DeltaSeconds); return; }

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/PointLightComponent.h"
#include "Components/SceneComponent.h"
#include "Components/SkyLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/Engine.h"
#include "Engine/PostProcessVolume.h"
#include "Engine/SkyLight.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Actor.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Materials/MaterialInterface.h"
#include "Misc/App.h"
#include "PlanetActor.h"
#include "PlanetUnreal.h"
#include "RHI.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif
#include "SpaceCharacter.h"
#include "SpaceDiegeticScreen.h"
#include "SpaceMenu.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceSky.h"
#include "SpaceUi.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceDiegeticShowcase, Display, All);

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

	namespace
	{
		enum class EDiegeticShotKind : uint8
		{
			MfdPowerAndShields = 0,
			MfdWeaponsAndHeat,
			MfdStatusAndNav,
			WorldElevatorAndAirlock,
			WorldPadAndEngineering,
			WorldTradeKioskAndBlackout,
		};

		struct FDiegeticShotSpec
		{
			FString FileName;
			FString Description;
			EDiegeticShotKind ShotKind = EDiegeticShotKind::MfdPowerAndShields;
			double CamDistCm = 152.0;
			float FovDeg = 46.f;
		};

		struct FStudioMaterials
		{
			UMaterialInterface* BayWall = nullptr;
			UMaterialInterface* ConsoleBody = nullptr;
			UMaterialInterface* BezelTrim = nullptr;
			UMaterialInterface* BulkheadPanel = nullptr;
			UMaterialInterface* AccentCyan = nullptr;
			UMaterialInterface* AccentAmber = nullptr;
			UMaterialInterface* AccentOff = nullptr;
			UStaticMesh* CubeMesh = nullptr;
		};

		struct FDiegeticShowcaseState
		{
			bool bInitialized = false;
			uint64 LastTickFrame = MAX_uint64;
			FVector RigOriginCm = FVector::ZeroVector;
			FVector RigUp = FVector::UpVector;
			FVector RigFwd = FVector::ForwardVector;
			FVector RigRight = FVector::RightVector;
			FVector ActiveEyeCm = FVector::ZeroVector;
			TWeakObjectPtr<AActor> RigActor;
			TArray<TWeakObjectPtr<USpaceDiegeticScreenComponent>> ActiveScreens;
			FSpaceMenu KioskMenu;
			int32 KioskActiveTab = 0;
			TArray<FDiegeticShotSpec> Shots;
			int32 ShotIdx = 0;
			int32 SubPhase = 0; // 0 = stage rig & screens, 1 = tick & settle, 2 = await PNG write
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
			bool bCapturedSavedExposure = false;
			bool bSavedOverrideMinEV = false;
			bool bSavedOverrideMaxEV = false;
			float SavedMinEV = 12.6f;
			float SavedMaxEV = 15.7f;
			bool bCapturedSavedSky = false;
			float SavedSkyIntensity = 1.7f;
		};

		static FDiegeticShowcaseState GDiegeticState;

		// Converts intuitive (OutTowardCamera, ViewerRight, Up) offsets into RigActor local space (+X=Out, +Y=ViewerLeft, +Z=Up).
		static FVector RigLocal(const double OutCm, const double ViewerRightCm, const double UpCm)
		{
			return FVector(OutCm, -ViewerRightCm, UpCm);
		}

		static UMaterialInterface* LoadFirstMaterial(const TArray<const TCHAR*>& Paths)
		{
			for (const TCHAR* AssetPath : Paths)
			{
				if (UMaterialInterface* Found = LoadObject<UMaterialInterface>(nullptr, AssetPath))
				{
					return Found;
				}
			}
			return nullptr;
		}

		static FStudioMaterials LoadStudioMaterials()
		{
			FStudioMaterials Mats;
			Mats.CubeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
			Mats.BayWall = LoadFirstMaterial({
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_DarkRecess.MI_PBR_DarkRecess"),
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_SCHull_GunshipDark.MI_PBR_SCHull_GunshipDark"),
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_DarkMetal.MI_PBR_DarkMetal"),
			});
			Mats.ConsoleBody = LoadFirstMaterial({
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_SCHull_GunshipDark.MI_PBR_SCHull_GunshipDark"),
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_ForgedGunmetal.MI_PBR_ForgedGunmetal"),
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_DarkSlateMetal.MI_PBR_DarkSlateMetal"),
			});
			Mats.BezelTrim = LoadFirstMaterial({
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_BrushedTitanium.MI_PBR_BrushedTitanium"),
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_DarkSlateMetal.MI_PBR_DarkSlateMetal"),
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_DarkMetal.MI_PBR_DarkMetal"),
			});
			Mats.BulkheadPanel = LoadFirstMaterial({
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_AerospacePanel.MI_PBR_AerospacePanel"),
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_SCHull_TitaniumSlate.MI_PBR_SCHull_TitaniumSlate"),
				TEXT("/Game/Materials/PBR/Instances/MI_PBR_PaintedSteel.MI_PBR_PaintedSteel"),
			});
			Mats.AccentCyan = LoadFirstMaterial({
				TEXT("/Game/Materials/PBR/Instances/MI_Emissive_Cyan.MI_Emissive_Cyan"),
				TEXT("/Game/Materials/PBR/Instances/MI_Emissive_CyanHolo.MI_Emissive_CyanHolo"),
			});
			Mats.AccentAmber = LoadFirstMaterial({
				TEXT("/Game/Materials/PBR/Instances/MI_Emissive_Amber.MI_Emissive_Amber"),
				TEXT("/Game/Materials/PBR/Instances/MI_Emissive_AmberBeacon.MI_Emissive_AmberBeacon"),
			});
			Mats.AccentOff = Mats.BayWall;
			return Mats;
		}

		static void AddStudioBox(
			AActor* Owner,
			USceneComponent* Parent,
			UStaticMesh* CubeMesh,
			const FVector& LocalPosCm,
			const FVector& SizeCm,
			UMaterialInterface* Mat,
			const FRotator& LocalRot = FRotator::ZeroRotator)
		{
			if (!Owner || !Parent || !CubeMesh)
			{
				return;
			}
			UStaticMeshComponent* Box = NewObject<UStaticMeshComponent>(Owner);
			if (!Box)
			{
				return;
			}
			Box->SetupAttachment(Parent);
			Box->SetMobility(EComponentMobility::Movable);
			Box->SetStaticMesh(CubeMesh);
			if (Mat)
			{
				Box->SetMaterial(0, Mat);
			}
			Box->SetRelativeLocation(LocalPosCm);
			Box->SetRelativeRotation(LocalRot);
			Box->SetRelativeScale3D(FVector(
				FMath::Max(SizeCm.X, 0.2) / 100.0,
				FMath::Max(SizeCm.Y, 0.2) / 100.0,
				FMath::Max(SizeCm.Z, 0.2) / 100.0));
			Box->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Box->SetCastShadow(false);
			Box->SetCanEverAffectNavigation(false);
			Box->RegisterComponent();
		}

		static void AddStudioLight(
			AActor* Owner,
			USceneComponent* Parent,
			const FVector& LocalPosCm,
			const float Lumens,
			const FLinearColor& LightColor,
			const float RadiusCm,
			const float SourceRadCm)
		{
			if (!Owner || !Parent)
			{
				return;
			}
			UPointLightComponent* Lamp = NewObject<UPointLightComponent>(Owner);
			if (!Lamp)
			{
				return;
			}
			Lamp->SetupAttachment(Parent);
			Lamp->SetMobility(EComponentMobility::Movable);
			Lamp->SetRelativeLocation(LocalPosCm);
			Lamp->SetIntensityUnits(ELightUnits::Lumens);
			Lamp->SetIntensity(Lumens);
			Lamp->SetLightColor(LightColor);
			Lamp->SetAttenuationRadius(RadiusCm);
			Lamp->SetSourceRadius(SourceRadCm);
			Lamp->SetCastShadows(false);
			Lamp->RegisterComponent();
		}

		static void BuildEnclosedStudioBay(
			AActor* Rig,
			USceneComponent* RootComp,
			const FStudioMaterials& Mats,
			const bool bBulkheadWallMode)
		{
			// Light-tight dark studio bay enclosure preventing bright sky/terrain bleed behind screens.
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-18.0, 0.0, 0.0), FVector(12.0, 520.0, 340.0), Mats.BayWall);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(290.0, 0.0, 0.0), FVector(12.0, 520.0, 340.0), Mats.BayWall);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(136.0, -255.0, 0.0), FVector(320.0, 12.0, 340.0), Mats.BayWall);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(136.0, 255.0, 0.0), FVector(320.0, 12.0, 340.0), Mats.BayWall);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(136.0, 0.0, 165.0), FVector(320.0, 520.0, 12.0), Mats.BayWall);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(136.0, 0.0, -165.0), FVector(320.0, 520.0, 12.0), Mats.BayWall);

			// Architectural backdrop wall panels & structural ribs framing the diegetic console bay.
			UMaterialInterface* BackPlateMat = bBulkheadWallMode ? Mats.BulkheadPanel : Mats.ConsoleBody;
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-10.5, 0.0, 0.0), FVector(4.0, 240.0, 150.0), BackPlateMat);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-8.2, 0.0, 54.0), FVector(2.2, 240.0, 3.2), Mats.BezelTrim);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-8.2, 0.0, -54.0), FVector(2.2, 240.0, 3.2), Mats.BezelTrim);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-8.2, -92.0, 0.0), FVector(2.6, 4.2, 150.0), Mats.BezelTrim);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-8.2, 92.0, 0.0), FVector(2.6, 4.2, 150.0), Mats.BezelTrim);

			// Calibrated rim lighting tuned for EV100 = 11.8: sculpts dark titanium bevels without washing M_display (Specular=0).
			AddStudioLight(Rig, RootComp, RigLocal(125.0, -95.0, 88.0), 92000.f, FLinearColor(0.74f, 0.88f, 1.00f), 620.f, 48.f);
			AddStudioLight(Rig, RootComp, RigLocal(120.0, 100.0, -58.0), 42000.f, FLinearColor(1.00f, 0.78f, 0.54f), 580.f, 42.f);
			AddStudioLight(Rig, RootComp, RigLocal(95.0, 0.0, 108.0), 54000.f, FLinearColor(0.84f, 0.91f, 1.00f), 600.f, 56.f);
		}

		static void BuildScreenBezelHousing(
			AActor* Rig,
			USceneComponent* RootComp,
			const FStudioMaterials& Mats,
			const double ViewerRightCm,
			const double UpCm,
			const FVector2D& SizeCm,
			UMaterialInterface* StatusLedMat)
		{
			const double W = SizeCm.X;
			const double H = SizeCm.Y;
			const double RailT = 2.0;
			const double Pad = 1.6;

			// Deep recessed gunmetal housing directly behind the screen plane (X = 0).
			AddStudioBox(Rig, RootComp, Mats.CubeMesh,
				RigLocal(-3.6, ViewerRightCm, UpCm),
				FVector(6.2, W + Pad * 2.0 + RailT * 2.0, H + Pad * 2.0 + RailT * 2.0),
				Mats.ConsoleBody);

			// Four crisp brushed-titanium bezel rails framing the active screen perimeter without occluding any UV pixels.
			const double TopZ = UpCm + H * 0.5 + RailT * 0.5 + 0.15;
			const double BotZ = UpCm - H * 0.5 - RailT * 0.5 - 0.15;
			const double LeftR = ViewerRightCm - W * 0.5 - RailT * 0.5 - 0.15;
			const double RightR = ViewerRightCm + W * 0.5 + RailT * 0.5 + 0.15;

			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-0.6, ViewerRightCm, TopZ), FVector(2.2, W + RailT * 2.0 + 0.6, RailT), Mats.BezelTrim);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-0.6, ViewerRightCm, BotZ), FVector(2.2, W + RailT * 2.0 + 0.6, RailT), Mats.BezelTrim);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-0.6, LeftR, UpCm), FVector(2.2, RailT, H + 0.4), Mats.BezelTrim);
			AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-0.6, RightR, UpCm), FVector(2.2, RailT, H + 0.4), Mats.BezelTrim);

			// Subtle micro status indicator bar inset along the lower bezel chin.
			if (StatusLedMat)
			{
				AddStudioBox(Rig, RootComp, Mats.CubeMesh,
					RigLocal(0.52, ViewerRightCm, BotZ),
					FVector(0.35, FMath::Min(W * 0.22, 11.0), 0.45),
					StatusLedMat);
			}
		}

		static USpaceDiegeticScreenComponent* SpawnRigScreen(
			AActor* Rig,
			USceneComponent* RootComp,
			const double ViewerRightCm,
			const double UpCm,
			const FVector2D& SizeCm,
			const FIntPoint& ResPx,
			const ESpaceDiegeticScreenKind ScreenKind)
		{
			if (!Rig || !RootComp)
			{
				return nullptr;
			}
			USpaceDiegeticScreenComponent* Screen = NewObject<USpaceDiegeticScreenComponent>(Rig);
			if (!Screen)
			{
				return nullptr;
			}
			Screen->SetupAttachment(RootComp);
			Screen->SetRelativeLocation(RigLocal(0.25, ViewerRightCm, UpCm));
			Screen->SetRelativeRotation(FRotator::ZeroRotator);
			Screen->RegisterComponent();
			Screen->InitializeScreen(SizeCm, ResPx, ScreenKind);
			Screen->SetFocused(true);
			GDiegeticState.ActiveScreens.Add(Screen);
			return Screen;
		}

		static bool HoverButtonById(USpaceDiegeticScreenComponent* Screen, const FString& TargetBtnId)
		{
			if (!Screen)
			{
				return false;
			}
			Screen->RebuildLayoutButtons();
			for (const FSpaceScreenButton& Btn : Screen->Buttons())
			{
				if (Btn.Id == TargetBtnId)
				{
					const FVector2D CenterUV = (Btn.RectUV.Min + Btn.RectUV.Max) * 0.5;
					Screen->HoverAtUV(CenterUV);
					return true;
				}
			}
			return false;
		}

		static FSpaceMfdTelemetry MakeHeroMfdTelemetry()
		{
			FSpaceMfdTelemetry Tel;
			Tel.ShipName = TEXT("WYVERN");
			Tel.HullRegistry = TEXT("Wyvern  Tessel Yards");
			Tel.bPowerPlantOnline = true;
			Tel.bEnginesOnline = true;
			Tel.bShieldsOnline = true;
			Tel.bWeaponsOnline = true;
			Tel.bGearDown = true;
			Tel.bRampOpen = true;
			Tel.bDoorsLocked = false;
			Tel.bCoupledFlight = true;
			Tel.bTurretsAiMode = true;
			Tel.ActiveFireGroup = 0;
			Tel.CabinLightMode = 1;
			Tel.bNavLightsOn = true;
			Tel.bGearFloodsOn = true;
			Tel.bForwardBeamOn = true;
			Tel.PowerPips[0] = 3;
			Tel.PowerPips[1] = 2;
			Tel.PowerPips[2] = 1;
			Tel.ShieldFaces[0] = 1.00f;
			Tel.ShieldFaces[1] = 0.78f;
			Tel.ShieldFaces[2] = 0.54f;
			Tel.ShieldFaces[3] = 0.92f;
			Tel.CoreHeat01 = 0.79f;
			Tel.GunHeat01 = 0.64f;
			Tel.CoolerHeadroom01 = 0.58f;
			Tel.HullIntegrity01 = 0.91f;
			Tel.JumpFuel01 = 0.84f;
			Tel.JumpCharge01 = 0.62f;
			Tel.SpeedMps = 245.f;
			Tel.AltitudeM = 1420.f;
			Tel.TargetName = TEXT("CORSAIR RAIDER");
			Tel.TargetSubSystem = TEXT("POWER PLANT");
			Tel.TargetDistM = 840.f;
			Tel.TargetShield01 = 0.42f;
			Tel.TargetHull01 = 0.76f;
			Tel.CommsChannel = TEXT("PORT MERIDIAN ATC");
			Tel.AssignedPad = TEXT("PAD ALPHA");
			Tel.RouteDestination = TEXT("KHARIS // MOS KARRAN");
			Tel.BayHealth.Add({TEXT("POWER"), 0.96f});
			Tel.BayHealth.Add({TEXT("ENGINE"), 0.89f});
			Tel.BayHealth.Add({TEXT("SHIELD"), 1.00f});
			Tel.BayHealth.Add({TEXT("COOLER"), 0.74f});
			Tel.BayHealth.Add({TEXT("DRIVE"), 0.92f});
			Tel.BayHealth.Add({TEXT("WEAPONS"), 0.85f});
			return Tel;
		}

		static void BuildTradeKioskMenu(FSpaceMenu& MenuRef)
		{
			GDiegeticState.KioskActiveTab = 0;
			MenuRef.Open([](FSpaceMenuPage& Page)
			{
				Page.Title = TEXT("PORT MERIDIAN EXCHANGE");
				Page.Subtitle = TEXT("Helion Core Free Trade Hub  ·  Tariff 2%  ·  Live Berth Market");
				Page.Status = TEXT("42,850 CR    38/60 T");
				Page.Glyph = TEXT("market");
				Page.Accent = SpaceUi::Nominal;
				Page.SideKeys = TEXT("sell / buy 1 t");
				Page.Tabs = {TEXT("Market"), TEXT("Contracts"), TEXT("Shipyard")};
				Page.Tab = GDiegeticState.KioskActiveTab;
				Page.OnTab = [](const int32 NextTab) { GDiegeticState.KioskActiveTab = NextTab; };

				Page.Heading(TEXT("commodity"), TEXT("stock      hold"), TEXT("buy / sell"));

				{
					FSpaceMenuRow& Row = Page.Add(TEXT("Lumenite Crystals"), TEXT("140 t      12 t"), TEXT("640 / 710"));
					Row.Glyph = TEXT("gem");
					Row.Colour = SpaceUi::Caution;
					Row.Meter = 0.86;
					Row.MeterColour = SpaceUi::Green;
					Row.Hint = TEXT("High demand at Meridian avionics yards; sells over market.");
					Row.Act = []() {};
					Row.Detail.Title = TEXT("Lumenite Crystals");
					Row.Detail.Kind = TEXT("HIGH-VALUE ORE");
					Row.Detail.Glyph = TEXT("gem");
					Row.Detail.Accent = SpaceUi::Caution;
					Row.Detail.Body = TEXT("Refined photonic core crystals sought by orbital avionics fabricators.");
					Row.Detail.Stat(TEXT("Port Buy"), TEXT("640 cr"), 0.72).Colour = SpaceUi::Green;
					Row.Detail.Stat(TEXT("Hold Share"), TEXT("12 / 60 t"), 0.20).Colour = SpaceUi::Caution;
				}
				{
					FSpaceMenuRow& Row = Page.Add(TEXT("Titanium Plating"), TEXT("320 t       8 t"), TEXT("310 / 345"));
					Row.Glyph = TEXT("plate");
					Row.Colour = SpaceUi::Glass;
					Row.Hint = TEXT("Heavy hull grade alloy; steady shipyard demand.");
					Row.Act = []() {};
				}
				{
					FSpaceMenuRow& Row = Page.Add(TEXT("Quantum Fuel Cells"), TEXT("580 t      18 t"), TEXT("180 / 205"));
					Row.Glyph = TEXT("tank");
					Row.Colour = SpaceUi::Glass;
					Row.Hint = TEXT("Refined deuterium cells for inter-system jump spools.");
					Row.Act = []() {};
				}
				{
					FSpaceMenuRow& Row = Page.Add(TEXT("Avionics Chips"), TEXT(" 95 t       0 t"), TEXT("890 / 960"));
					Row.Glyph = TEXT("chip");
					Row.Colour = SpaceUi::Glass;
					Row.Hint = TEXT("Precision flight-control processors; short supply on Kharis.");
					Row.Act = []() {};
				}
				{
					FSpaceMenuRow& Row = Page.Add(TEXT("Med-Gel Stims"), TEXT("210 t       0 t"), TEXT("240 / 265"));
					Row.Glyph = TEXT("med");
					Row.Colour = SpaceUi::Green;
					Row.Hint = TEXT("Civic trauma gel packs stocked for frontier crews.");
					Row.Act = []() {};
				}
			});
		}

		static void BuildShotList(TArray<FDiegeticShotSpec>& OutShots)
		{
			OutShots.Reset();
			OutShots.Add({TEXT("diegetic_ui_live_1.png"), TEXT("Twin Cockpit MFDs: PWR Power Triangle + SHD 4-Quadrant Shields"), EDiegeticShotKind::MfdPowerAndShields, 152.0, 46.f});
			OutShots.Add({TEXT("diegetic_ui_live_2.png"), TEXT("Twin Cockpit MFDs: WEP Fire Groups/Turrets + HEAT Thermal Cryo-Vent"), EDiegeticShotKind::MfdWeaponsAndHeat, 152.0, 46.f});
			OutShots.Add({TEXT("diegetic_ui_live_3.png"), TEXT("Twin Cockpit MFDs: STS Actuators/4-Ch Lights + NAV Jump Route"), EDiegeticShotKind::MfdStatusAndNav, 152.0, 46.f});
			OutShots.Add({TEXT("diegetic_ui_live_4.png"), TEXT("World Terminals: 8-Floor Elevator Cab Directory + Airlock B2 Locked"), EDiegeticShotKind::WorldElevatorAndAirlock, 142.0, 46.f});
			OutShots.Add({TEXT("diegetic_ui_live_5.png"), TEXT("World Terminals: Pad Alpha Hangar Ops + Ship Engineering Bays"), EDiegeticShotKind::WorldPadAndEngineering, 165.0, 46.f});
			OutShots.Add({TEXT("diegetic_ui_live_6.png"), TEXT("World Terminals: Live Trade & Civic Kiosk + Unpowered Blackout Panel"), EDiegeticShotKind::WorldTradeKioskAndBlackout, 160.0, 46.f});
		}

		static void DestroyRig()
		{
			for (TWeakObjectPtr<USpaceDiegeticScreenComponent>& WeakScreen : GDiegeticState.ActiveScreens)
			{
				if (USpaceDiegeticScreenComponent* Comp = WeakScreen.Get())
				{
					FSpaceDiegeticScreenPool::Get().Release(Comp);
				}
			}
			GDiegeticState.ActiveScreens.Reset();

			if (AActor* OldRig = GDiegeticState.RigActor.Get())
			{
				OldRig->Destroy();
			}
			GDiegeticState.RigActor.Reset();
		}

		static void ApplyStudioExposureAndSky(FContext& Ctx)
		{
			if (Ctx.World)
			{
				for (TActorIterator<APostProcessVolume> It(Ctx.World); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						if (!GDiegeticState.bCapturedSavedExposure)
						{
							GDiegeticState.bSavedOverrideMinEV = Vol->Settings.bOverride_AutoExposureMinBrightness;
							GDiegeticState.bSavedOverrideMaxEV = Vol->Settings.bOverride_AutoExposureMaxBrightness;
							GDiegeticState.SavedMinEV = Vol->Settings.AutoExposureMinBrightness;
							GDiegeticState.SavedMaxEV = Vol->Settings.AutoExposureMaxBrightness;
							GDiegeticState.bCapturedSavedExposure = true;
						}
						// Lock exposure to EV100 11.8 so 2200-2800 nit emissive glass reads crisp with zero bloom washout.
						Vol->Settings.bOverride_AutoExposureMinBrightness = true;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = true;
						Vol->Settings.AutoExposureMinBrightness = 11.8f;
						Vol->Settings.AutoExposureMaxBrightness = 11.8f;
						break;
					}
				}
			}
			if (Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				if (!GDiegeticState.bCapturedSavedSky)
				{
					GDiegeticState.SavedSkyIntensity = Ctx.SkyLight->GetLightComponent()->Intensity;
					GDiegeticState.bCapturedSavedSky = true;
				}
				Ctx.SkyLight->GetLightComponent()->SetIntensity(0.15f);
			}
		}

		static void RestoreStudioExposureAndSky(FContext& Ctx)
		{
			if (GDiegeticState.bCapturedSavedExposure && Ctx.World)
			{
				for (TActorIterator<APostProcessVolume> It(Ctx.World); It; ++It)
				{
					APostProcessVolume* Vol = *It;
					if (Vol && Vol->bUnbound)
					{
						Vol->Settings.bOverride_AutoExposureMinBrightness = GDiegeticState.bSavedOverrideMinEV;
						Vol->Settings.bOverride_AutoExposureMaxBrightness = GDiegeticState.bSavedOverrideMaxEV;
						Vol->Settings.AutoExposureMinBrightness = GDiegeticState.SavedMinEV;
						Vol->Settings.AutoExposureMaxBrightness = GDiegeticState.SavedMaxEV;
						break;
					}
				}
			}
			if (GDiegeticState.bCapturedSavedSky && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->SetIntensity(GDiegeticState.SavedSkyIntensity);
			}
		}

		static void StageShotRig(FContext& Ctx, const FDiegeticShotSpec& Shot)
		{
			DestroyRig();
			const FStudioMaterials Mats = LoadStudioMaterials();

			const FRotator RigRot = FRotationMatrix::MakeFromZX(GDiegeticState.RigUp, GDiegeticState.RigFwd).Rotator();
			FActorSpawnParameters SpawnParams;
			SpawnParams.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AActor* Rig = Ctx.World->SpawnActor<AActor>(GDiegeticState.RigOriginCm, RigRot, SpawnParams);
			if (!Rig)
			{
				UE_LOG(LogSpaceDiegeticShowcase, Error, TEXT("[diegetic_ui_live] failed spawning showcase rig for %s: FAILED"), *Shot.FileName);
				++Ctx.TestFailures;
				return;
			}

			USceneComponent* RootComp = NewObject<USceneComponent>(Rig);
			RootComp->SetMobility(EComponentMobility::Movable);
			Rig->SetRootComponent(RootComp);
			RootComp->RegisterComponent();
			Rig->SetActorLocationAndRotation(GDiegeticState.RigOriginCm, RigRot);
			GDiegeticState.RigActor = Rig;

			const bool bIsCockpitMfd = (Shot.ShotKind == EDiegeticShotKind::MfdPowerAndShields
				|| Shot.ShotKind == EDiegeticShotKind::MfdWeaponsAndHeat
				|| Shot.ShotKind == EDiegeticShotKind::MfdStatusAndNav);
			BuildEnclosedStudioBay(Rig, RootComp, Mats, !bIsCockpitMfd);

			if (bIsCockpitMfd)
			{
				// Sleek dual-MFD cockpit instrument binnacle console shroud & angled lower deck chin.
				AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-5.8, 0.0, -1.5), FVector(9.0, 128.0, 48.0), Mats.ConsoleBody);
				AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(1.2, 0.0, -24.5), FVector(16.0, 130.0, 4.0), Mats.BezelTrim, FRotator(-14.0, 0.0, 0.0));
				AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-0.8, 0.0, 0.0), FVector(3.2, 4.6, 40.0), Mats.BezelTrim);
				AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(0.9, 0.0, 22.8), FVector(9.0, 126.0, 2.2), Mats.ConsoleBody, FRotator(8.0, 0.0, 0.0));

				const FVector2D MfdSize(56.0, 35.0);
				const double HalfOffset = 31.2;
				BuildScreenBezelHousing(Rig, RootComp, Mats, -HalfOffset, 0.0, MfdSize, Mats.AccentCyan);
				BuildScreenBezelHousing(Rig, RootComp, Mats, HalfOffset, 0.0, MfdSize, Mats.AccentCyan);

				const FSpaceMfdTelemetry Tel = MakeHeroMfdTelemetry();
				const FSpaceMfdCommands EmptyCmds;

				ESpaceMfdPage LeftPage = ESpaceMfdPage::Power;
				ESpaceMfdPage RightPage = ESpaceMfdPage::Shields;
				FString LeftHoverBtn;
				FString RightHoverBtn;
				if (Shot.ShotKind == EDiegeticShotKind::MfdPowerAndShields)
				{
					LeftPage = ESpaceMfdPage::Power;
					RightPage = ESpaceMfdPage::Shields;
					LeftHoverBtn = TEXT("mfd_pwr_eng_max");
				}
				else if (Shot.ShotKind == EDiegeticShotKind::MfdWeaponsAndHeat)
				{
					LeftPage = ESpaceMfdPage::Weapons;
					RightPage = ESpaceMfdPage::Heat;
					RightHoverBtn = TEXT("mfd_heat_vent");
				}
				else
				{
					LeftPage = ESpaceMfdPage::SelfStatus;
					RightPage = ESpaceMfdPage::Nav;
					LeftHoverBtn = TEXT("mfd_sts_light_beam");
				}

				USpaceDiegeticScreenComponent* LeftMfd = SpawnRigScreen(Rig, RootComp, -HalfOffset, 0.0, MfdSize, FIntPoint(1024, 640), ESpaceDiegeticScreenKind::ShipMfd);
				USpaceDiegeticScreenComponent* RightMfd = SpawnRigScreen(Rig, RootComp, HalfOffset, 0.0, MfdSize, FIntPoint(1024, 640), ESpaceDiegeticScreenKind::ShipMfd);
				if (LeftMfd)
				{
					LeftMfd->ConfigureShipMfd(0, LeftPage, Tel, EmptyCmds);
					if (!LeftHoverBtn.IsEmpty())
					{
						HoverButtonById(LeftMfd, LeftHoverBtn);
					}
				}
				if (RightMfd)
				{
					RightMfd->ConfigureShipMfd(1, RightPage, Tel, EmptyCmds);
					if (!RightHoverBtn.IsEmpty())
					{
						HoverButtonById(RightMfd, RightHoverBtn);
					}
				}
			}
			else if (Shot.ShotKind == EDiegeticShotKind::WorldElevatorAndAirlock)
			{
				// Brushed metallic architectural bulkhead backing both terminals with a vertical structural seam rib.
				AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-6.2, 0.0, 0.0), FVector(5.0, 118.0, 68.0), Mats.BulkheadPanel);
				AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-2.2, 1.5, 0.0), FVector(3.4, 3.2, 66.0), Mats.BezelTrim);

				const FVector2D ElevSize(44.0, 55.0);
				const FVector2D DoorSize(41.25, 55.0);
				const double ElevX = -25.0;
				const double DoorX = 26.2;

				BuildScreenBezelHousing(Rig, RootComp, Mats, ElevX, 0.0, ElevSize, Mats.AccentCyan);
				BuildScreenBezelHousing(Rig, RootComp, Mats, DoorX, 0.0, DoorSize, Mats.AccentAmber);

				USpaceDiegeticScreenComponent* ElevScreen = SpawnRigScreen(Rig, RootComp, ElevX, 0.0, ElevSize, FIntPoint(512, 640), ESpaceDiegeticScreenKind::ElevatorCab);
				if (ElevScreen)
				{
					FSpaceElevatorScreenState ElevState;
					ElevState.ShaftTitle = TEXT("PORT MERIDIAN TOWER");
					ElevState.Floors.Add({TEXT("B2 GARAGE"), -8.0});
					ElevState.Floors.Add({TEXT("B1 METRO"), -4.0});
					ElevState.Floors.Add({TEXT("L1 PLAZA"), 0.0});
					ElevState.Floors.Add({TEXT("L2 ATRIUM"), 4.0});
					ElevState.Floors.Add({TEXT("L3 LOUNGE"), 8.0});
					ElevState.Floors.Add({TEXT("L4 SUITES"), 12.0});
					ElevState.Floors.Add({TEXT("L5 OBSERV"), 16.0});
					ElevState.Floors.Add({TEXT("L6 CROWN"), 20.0});
					ElevState.CurrentFloorIdx = 5;
					ElevState.TargetFloorIdx = 7;
					ElevState.bMoving = false;
					ElevState.bDoorsOpen = true;
					ElevState.DirectionSign = 0;

					const FSpaceElevatorScreenCommands ElevCmds;
					ElevScreen->ConfigureElevatorCab(ElevState, ElevCmds);
					HoverButtonById(ElevScreen, TEXT("elev_floor_7"));
				}

				USpaceDiegeticScreenComponent* DoorScreen = SpawnRigScreen(Rig, RootComp, DoorX, 0.0, DoorSize, FIntPoint(384, 512), ESpaceDiegeticScreenKind::DoorAirlock);
				if (DoorScreen)
				{
					FSpaceDoorScreenState DoorState;
					DoorState.DoorTitle = TEXT("AIRLOCK B2");
					DoorState.bOpen = false;
					DoorState.bLocked = true;
					DoorState.bIsAirlock = true;
					DoorState.CycleProgress01 = 0.0f;
					DoorState.PressureKpa = 101.3f;

					const FSpaceDoorScreenCommands DoorCmds;
					DoorScreen->ConfigureDoorAirlock(DoorState, DoorCmds);
				}
			}
			else if (Shot.ShotKind == EDiegeticShotKind::WorldPadAndEngineering)
			{
				// Two-tier operations wall: Pad Alpha Hangar Terminal on top, unified 3-Bay Engineering Rack below.
				AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-6.2, 0.0, 0.0), FVector(5.0, 108.0, 80.0), Mats.BulkheadPanel);
				AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-2.2, 0.0, -5.2), FVector(3.2, 100.0, 2.4), Mats.BezelTrim);

				const FVector2D PadSize(64.0, 40.0);
				const double PadZ = 16.2;
				BuildScreenBezelHousing(Rig, RootComp, Mats, 0.0, PadZ, PadSize, Mats.AccentCyan);

				USpaceDiegeticScreenComponent* PadScreen = SpawnRigScreen(Rig, RootComp, 0.0, PadZ, PadSize, FIntPoint(1024, 640), ESpaceDiegeticScreenKind::PadHangar);
				if (PadScreen)
				{
					FSpacePadScreenState PadState;
					PadState.SiteTitle = TEXT("PORT MERIDIAN");
					PadState.PadName = TEXT("PAD ALPHA");
					PadState.DockedShipName = TEXT("WYVERN");
					PadState.bShipDocked = true;
					PadState.Fuel01 = 0.72f;
					PadState.Hull01 = 0.84f;
					PadState.Ammo01 = 0.65f;
					PadState.Credits = 42850;
					const FSpacePadScreenCommands PadCmds;
					PadScreen->ConfigurePadHangar(PadState, PadCmds);
					HoverButtonById(PadScreen, TEXT("pad_repair"));
				}

				const FVector2D BaySize(27.0, 27.0);
				const double BayZ = -21.2;
				const double BayXs[3] = {-31.5, 0.0, 31.5};

				FSpaceEngineeringBayState BayStates[3];
				BayStates[0].BayTitle = TEXT("POWER PLANT");
				BayStates[0].GlyphName = TEXT("reactor");
				BayStates[0].Health01 = 0.94f;
				BayStates[0].Temp01 = 0.36f;
				BayStates[0].PowerDrawMw = 24.5f;
				BayStates[0].bOnline = true;
				BayStates[0].bOverclocked = false;

				BayStates[1].BayTitle = TEXT("MAIN ENGINE");
				BayStates[1].GlyphName = TEXT("engine");
				BayStates[1].Health01 = 0.86f;
				BayStates[1].Temp01 = 0.72f;
				BayStates[1].PowerDrawMw = 31.2f;
				BayStates[1].bOnline = true;
				BayStates[1].bOverclocked = true;

				BayStates[2].BayTitle = TEXT("CRYO COOLER");
				BayStates[2].GlyphName = TEXT("cooler");
				BayStates[2].Health01 = 0.34f;
				BayStates[2].Temp01 = 0.84f;
				BayStates[2].PowerDrawMw = 12.8f;
				BayStates[2].bOnline = true;
				BayStates[2].bOverclocked = false;

				const FSpaceEngineeringBayCommands EngCmds;
				for (int32 BayIdx = 0; BayIdx < 3; ++BayIdx)
				{
					UMaterialInterface* LedMat = (BayIdx == 0) ? Mats.AccentCyan : Mats.AccentAmber;
					BuildScreenBezelHousing(Rig, RootComp, Mats, BayXs[BayIdx], BayZ, BaySize, LedMat);
					USpaceDiegeticScreenComponent* EngScreen = SpawnRigScreen(Rig, RootComp, BayXs[BayIdx], BayZ, BaySize, FIntPoint(512, 512), ESpaceDiegeticScreenKind::ShipEngineering);
					if (EngScreen)
					{
						EngScreen->ConfigureShipEngineering(BayStates[BayIdx], EngCmds);
						if (BayIdx == 2)
						{
							HoverButtonById(EngScreen, TEXT("eng_repair"));
						}
					}
				}
			}
			else
			{
				// Trade & Civic Kiosk (live FSpaceMenu on 3D diegetic glass) beside an Unpowered Blackout panel.
				AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-6.2, 0.0, 0.0), FVector(5.0, 138.0, 62.0), Mats.BulkheadPanel);
				AddStudioBox(Rig, RootComp, Mats.CubeMesh, RigLocal(-2.2, 13.5, 0.0), FVector(3.4, 3.2, 58.0), Mats.BezelTrim);

				const FVector2D KioskSize(72.0, 45.0);
				const FVector2D OfflineSize(45.0, 45.0);
				const double KioskX = -25.8;
				const double OfflineX = 39.2;

				BuildScreenBezelHousing(Rig, RootComp, Mats, KioskX, 0.0, KioskSize, Mats.AccentCyan);
				BuildScreenBezelHousing(Rig, RootComp, Mats, OfflineX, 0.0, OfflineSize, Mats.AccentOff);

				BuildTradeKioskMenu(GDiegeticState.KioskMenu);
				USpaceDiegeticScreenComponent* KioskScreen = SpawnRigScreen(Rig, RootComp, KioskX, 0.0, KioskSize, FIntPoint(1024, 640), ESpaceDiegeticScreenKind::TradeCivicKiosk);
				if (KioskScreen)
				{
					KioskScreen->ConfigureTradeKiosk(&GDiegeticState.KioskMenu);
					KioskScreen->HoverAtUV(FVector2D(0.26, 0.46));
				}

				USpaceDiegeticScreenComponent* BlackoutScreen = SpawnRigScreen(Rig, RootComp, OfflineX, 0.0, OfflineSize, FIntPoint(512, 512), ESpaceDiegeticScreenKind::ShipEngineering);
				if (BlackoutScreen)
				{
					FSpaceEngineeringBayState OffState;
					OffState.BayTitle = TEXT("AUXILIARY BUS");
					OffState.bOnline = false;
					const FSpaceEngineeringBayCommands OffCmds;
					BlackoutScreen->ConfigureShipEngineering(OffState, OffCmds);
					BlackoutScreen->SetPowered(false);
					const bool bClickedWhileOff = BlackoutScreen->ClickAtUV(FVector2D(0.5, 0.5));
					if (BlackoutScreen->IsPowered() || bClickedWhileOff)
					{
						UE_LOG(LogSpaceDiegeticShowcase, Error, TEXT("[diegetic_ui_live] unpowered blackout panel failed power-off check: FAILED"));
						++Ctx.TestFailures;
					}
				}
			}

			// Camera framed dead-square onto +X front face of every diegetic quad.
			const FVector EyeCm = GDiegeticState.RigOriginCm + GDiegeticState.RigFwd * Shot.CamDistCm;
			const FVector TargetCm = GDiegeticState.RigOriginCm;
			const FVector LookDir = (TargetCm - EyeCm).GetSafeNormal();
			GDiegeticState.ActiveEyeCm = EyeCm;

			Ctx.Camera->SetActorLocationAndRotation(EyeCm, FRotationMatrix::MakeFromXZ(LookDir, GDiegeticState.RigUp).Rotator());
			Ctx.Camera->GetCameraComponent()->SetFieldOfView(Shot.FovDeg);
			if (APlayerController* PC = Ctx.World->GetFirstPlayerController())
			{
				if (PC->GetViewTarget() != Ctx.Camera)
				{
					PC->SetViewTarget(Ctx.Camera);
				}
			}

			// Park sun cleanly below horizon (-18 deg) so directional sunlight never bleeds into the studio bay.
			const auto ToPlanetDir = [](const FVector& Vec)
			{
				return planet::normalized(planet::Vec3d(Vec.X, -Vec.Y, Vec.Z));
			};
			const planet::Vec3d UpPlanet = ToPlanetDir(GDiegeticState.RigUp);
			const planet::Vec3d LookPlanet = ToPlanetDir(LookDir);
			const double ElRad = FMath::DegreesToRadians(-18.0);
			const planet::Vec3d ToSun = planet::normalized(LookPlanet * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));
			Ctx.SunPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm) + ToSun * ASpaceSky::SunDistanceM;
			Ctx.ViewPlanetM = PlanetUnreal::ToPlanetPosition(EyeCm);

			ApplyStudioExposureAndSky(Ctx);

			// Prime initial RT leases and immediate GPU Canvas render on all staged screens.
			for (TWeakObjectPtr<USpaceDiegeticScreenComponent>& WeakScreen : GDiegeticState.ActiveScreens)
			{
				if (USpaceDiegeticScreenComponent* Comp = WeakScreen.Get())
				{
					Comp->TickScreen(0.05, EyeCm);
				}
			}

			const int32 LeasesNow = FSpaceDiegeticScreenPool::Get().ActiveLeaseCount();
			if (LeasesNow > FSpaceDiegeticScreenPool::MaxConcurrentRTs || GDiegeticState.ActiveScreens.Num() < 2)
			{
				UE_LOG(LogSpaceDiegeticShowcase, Error,
					TEXT("[diegetic_ui_live] %s invalid screen/pool count (screens=%d leases=%d): FAILED"),
					*Shot.FileName, GDiegeticState.ActiveScreens.Num(), LeasesNow);
				++Ctx.TestFailures;
			}
		}
	} // anonymous namespace

	void Tick(FContext& Ctx, const float DeltaSeconds)
	{
		if (!Ctx.World || !Ctx.Planet || !Ctx.Camera)
		{
			return;
		}
		if (GDiegeticState.LastTickFrame == GFrameCounter)
		{
			return;
		}
		GDiegeticState.LastTickFrame = GFrameCounter;

		if (Ctx.Walker)
		{
			Ctx.Walker->Script = ASpaceCharacter::FCommands();
		}

		APlayerController* PC = Ctx.World->GetFirstPlayerController();

		if (!GDiegeticState.bInitialized)
		{
			GDiegeticState = FDiegeticShowcaseState();
			GDiegeticState.bInitialized = true;
			GDiegeticState.LastTickFrame = GFrameCounter;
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

			GDiegeticState.RigUp = Ctx.AnchorUp.GetSafeNormal();
			if (GDiegeticState.RigUp.IsNearlyZero())
			{
				GDiegeticState.RigUp = FVector::UpVector;
			}
			FVector TangentNorth = Ctx.AnchorNorth - GDiegeticState.RigUp * FVector::DotProduct(Ctx.AnchorNorth, GDiegeticState.RigUp);
			if (TangentNorth.IsNearlyZero())
			{
				TangentNorth = FVector::CrossProduct(GDiegeticState.RigUp, FMath::Abs(GDiegeticState.RigUp.Z) < 0.99 ? FVector::UpVector : FVector::RightVector);
			}
			GDiegeticState.RigFwd = TangentNorth.GetSafeNormal();
			GDiegeticState.RigRight = FVector::CrossProduct(GDiegeticState.RigUp, GDiegeticState.RigFwd).GetSafeNormal();
			// Elevate 65 m above Arden ground anchor so zero terrain, foliage, or props intersect the studio bay.
			GDiegeticState.RigOriginCm = Ctx.AnchorGroundCm + GDiegeticState.RigUp * 6500.0;

			FSpaceDiegeticScreenPool::Get().Reset();
			BuildShotList(GDiegeticState.Shots);

			UE_LOG(LogSpaceDiegeticShowcase, Display,
				TEXT("[diegetic_ui_live] initialized Track UI-SC diegetic screen showcase: %d shots"),
				GDiegeticState.Shots.Num());
			return;
		}

		if (GDiegeticState.ShotIdx >= GDiegeticState.Shots.Num())
		{
			DestroyRig();
			GDiegeticState.KioskMenu.Close();
			FSpaceDiegeticScreenPool::Get().Reset();
			RestoreStudioExposureAndSky(Ctx);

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

			const bool bAllOk = (Ctx.TestFailures == 0 && GDiegeticState.ShotsCaptured == GDiegeticState.Shots.Num());
			UE_LOG(LogSpaceDiegeticShowcase, Display,
				TEXT("[diegetic_ui_live] summary: %d/%d shots captured, failures=%d (%s)"),
				GDiegeticState.ShotsCaptured, GDiegeticState.Shots.Num(), Ctx.TestFailures,
				bAllOk ? TEXT("all checks passed") : TEXT("some checks FAILED"));
			UE_LOG(LogSpaceDiegeticShowcase, Display, TEXT("[diegetic_ui_live] done"));
			FPlatformMisc::RequestExitWithStatus(true, bAllOk ? 0 : 1);
			return;
		}

		const FDiegeticShotSpec& Shot = GDiegeticState.Shots[GDiegeticState.ShotIdx];
		GDiegeticState.SubClock += DeltaSeconds;

		if (GDiegeticState.SubPhase == 0)
		{
			StageShotRig(Ctx, Shot);
			GDiegeticState.SubPhase = 1;
			GDiegeticState.SubClock = 0.0;
			GDiegeticState.QuietClock = 0.0;
			GDiegeticState.bRecapturedSky = false;
			GDiegeticState.bLoggedTimeout = false;
			GDiegeticState.FrameSum = 0.0;
			GDiegeticState.GameSum = 0.0;
			GDiegeticState.RenderSum = 0.0;
			GDiegeticState.GpuSum = 0.0;
			GDiegeticState.FrameCount = 0;
		}
		else if (GDiegeticState.SubPhase == 1)
		{
			// Keep all active diegetic screens ticking at 25 Hz so FSpaceMenu ease-in completes cleanly to alpha 1.0.
			for (TWeakObjectPtr<USpaceDiegeticScreenComponent>& WeakScreen : GDiegeticState.ActiveScreens)
			{
				if (USpaceDiegeticScreenComponent* Comp = WeakScreen.Get())
				{
					Comp->TickScreen(DeltaSeconds, GDiegeticState.ActiveEyeCm);
				}
			}

			if (!GDiegeticState.bRecapturedSky && GDiegeticState.SubClock >= 0.4 && Ctx.SkyLight && Ctx.SkyLight->GetLightComponent())
			{
				Ctx.SkyLight->GetLightComponent()->RecaptureSky();
				GDiegeticState.bRecapturedSky = true;
			}

			bool bCompiling = false;
#if WITH_EDITOR
			bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
#if WITH_EDITOR
			if (GDiegeticState.SubClock < 20.0)
			{
				bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
			}
#endif
			const bool bReady = (GDiegeticState.SubClock >= 1.6 && !bCompiling);
			if (bReady)
			{
				GDiegeticState.QuietClock += DeltaSeconds;
				if (GDiegeticState.QuietClock > 0.4)
				{
					GDiegeticState.FrameSum += FApp::GetDeltaTime();
					GDiegeticState.GameSum += FPlatformTime::ToMilliseconds(GGameThreadTime);
					GDiegeticState.RenderSum += FPlatformTime::ToMilliseconds(GRenderThreadTime);
					GDiegeticState.GpuSum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
					++GDiegeticState.FrameCount;
				}
			}
			else
			{
				GDiegeticState.QuietClock = 0.0;
				GDiegeticState.FrameSum = 0.0;
				GDiegeticState.GameSum = 0.0;
				GDiegeticState.RenderSum = 0.0;
				GDiegeticState.GpuSum = 0.0;
				GDiegeticState.FrameCount = 0;
			}

			const bool bTimedOut = (GDiegeticState.SubClock > 90.0);
			if (bTimedOut && !GDiegeticState.bLoggedTimeout)
			{
				GDiegeticState.bLoggedTimeout = true;
				UE_LOG(LogSpaceDiegeticShowcase, Warning,
					TEXT("[diegetic_ui_live] %s: settle cap reached after %.0f s"),
					*Shot.FileName, GDiegeticState.SubClock);
			}

			if (GDiegeticState.QuietClock >= 1.4 || bTimedOut)
			{
				GDiegeticState.PendingPath = Ctx.ShotDir / Shot.FileName;
				IFileManager::Get().MakeDirectory(*Ctx.ShotDir, true);
				IFileManager::Get().Delete(*GDiegeticState.PendingPath, false, true, true);
				FScreenshotRequest::RequestScreenshot(GDiegeticState.PendingPath, false, false);
				GDiegeticState.SubPhase = 2;
				GDiegeticState.SubClock = 0.0;
			}
		}
		else if (GDiegeticState.SubPhase == 2)
		{
			const bool bWritten = IFileManager::Get().FileSize(*GDiegeticState.PendingPath) > 0;
			if (!bWritten && GDiegeticState.SubClock < 20.0)
			{
				return;
			}
			const double AvgMs = GDiegeticState.FrameCount > 0 ? (GDiegeticState.FrameSum / GDiegeticState.FrameCount) * 1000.0 : 0.0;
			const double Fps = AvgMs > 0.0 ? 1000.0 / AvgMs : 0.0;
			const double GameMs = GDiegeticState.FrameCount > 0 ? GDiegeticState.GameSum / GDiegeticState.FrameCount : 0.0;
			const double RenderMs = GDiegeticState.FrameCount > 0 ? GDiegeticState.RenderSum / GDiegeticState.FrameCount : 0.0;
			const double GpuMs = GDiegeticState.FrameCount > 0 ? GDiegeticState.GpuSum / GDiegeticState.FrameCount : 0.0;
			const int32 LeasesNow = FSpaceDiegeticScreenPool::Get().ActiveLeaseCount();

			if (bWritten)
			{
				++GDiegeticState.ShotsCaptured;
			}
			else
			{
				++Ctx.TestFailures;
			}
			UE_LOG(LogSpaceDiegeticShowcase, Display,
				TEXT("[diegetic_ui_live] shot %s (%s) | %s | screens=%d leases=%d | %.1f fps (%.1f ms: game %.1f render %.1f gpu %.1f)"),
				*Shot.FileName, bWritten ? TEXT("ok") : TEXT("FAILED"), *Shot.Description,
				GDiegeticState.ActiveScreens.Num(), LeasesNow, Fps, AvgMs, GameMs, RenderMs, GpuMs);

			++GDiegeticState.ShotIdx;
			GDiegeticState.SubPhase = 0;
			GDiegeticState.SubClock = 0.0;
		}
	}
} // namespace SpaceDiegeticShowcaseDetail
