// Phase A — Lane 1 (Track UI-SC): Unified Star-Citizen Diegetic World-Space Screen UI & 8 Interactive Cockpit MFDs.
#if WITH_DEV_AUTOMATION_TESTS

#include "Components/SpotLightComponent.h"
#include "Engine/World.h"
#include "Misc/AutomationTest.h"
#include "ProceduralMeshComponent.h"
#include "SpaceDiegeticScreen.h"
#include "SpaceInstruments.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"
#include "SpaceSite.h"
#include "UObject/Package.h"
#include "UObject/StrongObjectPtr.h"

namespace
{
	const FSpaceScreenButton* FindButtonById(const TArray<FSpaceScreenButton>& Buttons, const FString& Id)
	{
		for (const FSpaceScreenButton& Btn : Buttons)
		{
			if (Btn.Id == Id)
			{
				return &Btn;
			}
		}
		return nullptr;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceDiegeticScreenTest,
	"SpaceGame.UI.DiegeticScreens",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FSpaceDiegeticScreenTest::RunTest(const FString& Parameters)
{
	// ------------------------------------------------------------------------
	// 1. Global Bounded RT Pool Cap (<= 12 concurrent leases) & Priority Eviction
	// ------------------------------------------------------------------------
	FSpaceDiegeticScreenPool& Pool = FSpaceDiegeticScreenPool::Get();
	Pool.Reset();

	TArray<TStrongObjectPtr<USpaceDiegeticScreenComponent>> Screens;
	Screens.Reserve(18);
	for (int32 i = 0; i < 18; ++i)
	{
		USpaceDiegeticScreenComponent* Comp = NewObject<USpaceDiegeticScreenComponent>(GetTransientPackage());
		TestNotNull(TEXT("allocated diegetic screen component"), Comp);
		Comp->InitializeScreen(
			FVector2D(60.0, 40.0),
			FIntPoint(512, 512),
			i < 4 ? ESpaceDiegeticScreenKind::ShipMfd : ESpaceDiegeticScreenKind::DoorAirlock);
		if (i < 4)
		{
			Comp->SetFocused(true); // Priority 100 (FocusedOrCockpit)
		}
		Screens.Add(TStrongObjectPtr<USpaceDiegeticScreenComponent>(Comp));
	}

	// Place all 18 screens at 5 m (Nearby / Focused): pool must never exceed 12 active leases.
	const FVector ViewerAtOrigin = FVector::ZeroVector;
	for (int32 i = 0; i < 18; ++i)
	{
		Screens[i]->SetWorldLocation(FVector(500.0, static_cast<double>(i) * 10.0, 0.0));
		Screens[i]->TickScreen(0.3, ViewerAtOrigin);
	}
	TestEqual(TEXT("RT pool enforces hard cap of 12 active leases"), Pool.ActiveLeaseCount(), FSpaceDiegeticScreenPool::MaxConcurrentRTs);
	TestTrue(TEXT("RT pool total allocated slots <= 12"), Pool.TotalSlotCount() <= FSpaceDiegeticScreenPool::MaxConcurrentRTs);

	// Verify all 4 high-priority Focused/Cockpit MFD screens kept their lease (never evicted by Nearby terminals).
	for (int32 i = 0; i < 4; ++i)
	{
		TestTrue(FString::Printf(TEXT("high-priority MFD %d retained RT lease"), i), Screens[i]->HasLeasedRenderTarget());
		TestEqual(FString::Printf(TEXT("MFD %d refresh tier is FocusedOrCockpit"), i),
			static_cast<uint8>(Screens[i]->CurrentRefreshTier()),
			static_cast<uint8>(ESpaceScreenRefreshTier::FocusedOrCockpit));
	}

	// Verify > 20 m sleeping distance releases RT lease cleanly (0 Hz).
	Screens[0]->SetFocused(false);
	Screens[0]->SetWorldLocation(FVector(2500.0, 0.0, 0.0)); // 25 m > 20 m
	Screens[0]->TickScreen(0.3, ViewerAtOrigin);
	TestEqual(TEXT("distant screen > 20 m enters Sleeping tier"),
		static_cast<uint8>(Screens[0]->CurrentRefreshTier()),
		static_cast<uint8>(ESpaceScreenRefreshTier::Sleeping));
	TestFalse(TEXT("sleeping screen released its RT lease"), Screens[0]->HasLeasedRenderTarget());
	TestEqual(TEXT("Sleeping refresh interval is 0 Hz"), USpaceDiegeticScreenComponent::RefreshIntervalForTier(ESpaceScreenRefreshTier::Sleeping), 0.0);
	TestEqual(TEXT("Nearby refresh interval is 4 Hz (0.25s)"), USpaceDiegeticScreenComponent::RefreshIntervalForTier(ESpaceScreenRefreshTier::Nearby), 0.25);
	TestEqual(TEXT("FocusedOrCockpit refresh interval is 25 Hz (0.04s)"), USpaceDiegeticScreenComponent::RefreshIntervalForTier(ESpaceScreenRefreshTier::FocusedOrCockpit), 0.04);

	// ------------------------------------------------------------------------
	// 2. Analytic 3D Ray-to-Quad (U, V) Intersection Accuracy (< 0.002 UV error)
	// ------------------------------------------------------------------------
	const FVector2D QuadSizeCm(80.0, 50.0);
	const TArray<FTransform> TiltedFrames = {
		FTransform(FRotator(0.0, 0.0, 0.0), FVector(200.0, 0.0, 140.0)),
		FTransform(FRotator(24.0, -35.0, 12.0), FVector(-145.0, 320.0, 175.0)),   // pitched & rolled cockpit MFD
		FTransform(FRotator(-18.0, 132.0, -9.0), FVector(410.0, -280.0, 220.0)),  // diagonal wall terminal
		FTransform(FRotator(38.0, -110.0, 22.0), FVector(50.0, -90.0, 110.0)),    // tilted console desk
		FTransform(FRotator(-12.0, 72.0, 6.0), FVector(120.0, 85.0, 160.0), FVector(1.25, 1.25, 1.25)),
	};
	const TArray<FVector2D> SampleUVs = {
		FVector2D(0.50, 0.50),
		FVector2D(0.12, 0.22),
		FVector2D(0.88, 0.18),
		FVector2D(0.24, 0.84),
		FVector2D(0.79, 0.76),
	};

	for (int32 fi = 0; fi < TiltedFrames.Num(); ++fi)
	{
		const FTransform& XF = TiltedFrames[fi];
		for (const FVector2D& TargetUV : SampleUVs)
		{
			const FVector LocalTarget(
				0.0,
				(0.5 - TargetUV.X) * QuadSizeCm.X,
				(0.5 - TargetUV.Y) * QuadSizeCm.Y);
			const FVector WorldTarget = XF.TransformPosition(LocalTarget);
			// Launch an oblique ray from 140 cm in front (+X) and offset sideways/upward.
			const FVector RayOrigin = XF.TransformPosition(FVector(140.0, 25.0, -18.0));
			const FVector RayDir = (WorldTarget - RayOrigin).GetSafeNormal();

			FVector2D HitUV = FVector2D::ZeroVector;
			double HitDistCm = 0.0;
			const bool bHit = USpaceDiegeticScreenComponent::IntersectQuadRay(XF, QuadSizeCm, RayOrigin, RayDir, HitUV, HitDistCm, 450.0);
			TestTrue(FString::Printf(TEXT("frame %d oblique front ray hits UV (%.2f,%.2f)"), fi, TargetUV.X, TargetUV.Y), bHit);
			const double ErrU = FMath::Abs(HitUV.X - TargetUV.X);
			const double ErrV = FMath::Abs(HitUV.Y - TargetUV.Y);
			TestTrue(FString::Printf(TEXT("frame %d UV error < 0.002 (errU=%.6f errV=%.6f)"), fi, ErrU, ErrV), ErrU < 0.002 && ErrV < 0.002);

			// Back-face rejection: ray coming from behind (-X) must NOT hit!
			const FVector BackOrigin = XF.TransformPosition(FVector(-120.0, 0.0, 0.0));
			const FVector BackDir = (WorldTarget - BackOrigin).GetSafeNormal();
			FVector2D BackUV;
			double BackDist = 0.0;
			TestFalse(FString::Printf(TEXT("frame %d rejects back-face ray"), fi),
				USpaceDiegeticScreenComponent::IntersectQuadRay(XF, QuadSizeCm, BackOrigin, BackDir, BackUV, BackDist, 450.0));
		}

		// Out-of-bounds rejection: point outside quad right edge (U = 1.25) must NOT hit!
		const FVector MissWorld = XF.TransformPosition(FVector(0.0, QuadSizeCm.X * 0.75, 0.0));
		const FVector FrontOrigin = XF.TransformPosition(FVector(120.0, 0.0, 0.0));
		FVector2D MissUV;
		double MissDist = 0.0;
		TestFalse(FString::Printf(TEXT("frame %d rejects out-of-bounds UV"), fi),
			USpaceDiegeticScreenComponent::IntersectQuadRay(XF, QuadSizeCm, FrontOrigin, (MissWorld - FrontOrigin).GetSafeNormal(), MissUV, MissDist, 450.0));
	}

	// ------------------------------------------------------------------------
	// 3. All 8 Interactive Star-Citizen Cockpit MFD Pages: Tabs, Hover & Clicks
	// ------------------------------------------------------------------------
	TStrongObjectPtr<USpaceDiegeticScreenComponent> Mfd(NewObject<USpaceDiegeticScreenComponent>(GetTransientPackage()));
	FSpaceMfdTelemetry Tel;
	Tel.BayHealth.Add({TEXT("POWER"), 0.95f});
	Tel.BayHealth.Add({TEXT("ENGINE"), 0.88f});
	Tel.BayHealth.Add({TEXT("SHIELD"), 1.00f});

	int32 BoostFaceLast = -99;
	int32 VentCount = 0;
	int32 SubTargetCycles = 0;
	int32 PadRequests = 0;
	int32 JumpSpools = 0;

	FSpaceMfdCommands Cmd;
	Cmd.SetPowerPlant = [&](const bool bOn) { Tel.bPowerPlantOnline = bOn; Mfd->UpdateMfdTelemetry(Tel); };
	Cmd.SetEngines = [&](const bool bOn) { Tel.bEnginesOnline = bOn; Mfd->UpdateMfdTelemetry(Tel); };
	Cmd.SetShields = [&](const bool bOn) { Tel.bShieldsOnline = bOn; Mfd->UpdateMfdTelemetry(Tel); };
	Cmd.SetWeapons = [&](const bool bOn) { Tel.bWeaponsOnline = bOn; Mfd->UpdateMfdTelemetry(Tel); };
	Cmd.SetPowerTriangle = [&](const int32 E, const int32 W, const int32 S)
	{
		Tel.PowerPips[0] = E; Tel.PowerPips[1] = W; Tel.PowerPips[2] = S;
		Mfd->UpdateMfdTelemetry(Tel);
	};
	Cmd.BoostShieldFace = [&](const int32 Face) { BoostFaceLast = Face; };
	Cmd.SetFireGroup = [&](const int32 Group) { Tel.ActiveFireGroup = Group; Mfd->UpdateMfdTelemetry(Tel); };
	Cmd.SetTurretAiMode = [&](const bool bAi) { Tel.bTurretsAiMode = bAi; Mfd->UpdateMfdTelemetry(Tel); };
	Cmd.EmergencyVentHeat = [&]() { ++VentCount; Tel.CoreHeat01 = 0.1f; Mfd->UpdateMfdTelemetry(Tel); };
	Cmd.SetGear = [&](const bool bDown) { Tel.bGearDown = bDown; Mfd->UpdateMfdTelemetry(Tel); };
	Cmd.SetRamp = [&](const bool bOpen) { Tel.bRampOpen = bOpen; Mfd->UpdateMfdTelemetry(Tel); };
	Cmd.SetDoorsLocked = [&](const bool bLock) { Tel.bDoorsLocked = bLock; Mfd->UpdateMfdTelemetry(Tel); };
	Cmd.SetLightChannel = [&](const ESpaceShipLightChannel Ch, const int32 Val)
	{
		if (Ch == ESpaceShipLightChannel::Cabin) { Tel.CabinLightMode = Val; }
		else if (Ch == ESpaceShipLightChannel::NavStrobes) { Tel.bNavLightsOn = Val != 0; }
		else if (Ch == ESpaceShipLightChannel::GearFloods) { Tel.bGearFloodsOn = Val != 0; }
		else if (Ch == ESpaceShipLightChannel::ForwardBeam) { Tel.bForwardBeamOn = Val != 0; }
		Mfd->UpdateMfdTelemetry(Tel);
	};
	Cmd.CycleSubTarget = [&]() { ++SubTargetCycles; };
	Cmd.RequestLandingPad = [&]() { ++PadRequests; };
	Cmd.SpoolJump = [&]() { ++JumpSpools; Tel.JumpCharge01 = 0.5f; Mfd->UpdateMfdTelemetry(Tel); };
	Cmd.SetCoupledFlight = [&](const bool bCoupled) { Tel.bCoupledFlight = bCoupled; Mfd->UpdateMfdTelemetry(Tel); };

	Mfd->ConfigureShipMfd(0, ESpaceMfdPage::Power, Tel, Cmd);

	auto ClickButton = [&](USpaceDiegeticScreenComponent* Screen, const FString& BtnId) -> bool
	{
		Screen->RebuildLayoutButtons();
		const FSpaceScreenButton* Btn = FindButtonById(Screen->Buttons(), BtnId);
		if (!Btn)
		{
			AddError(FString::Printf(TEXT("Expected button '%s' not found on screen!"), *BtnId));
			return false;
		}
		const FVector2D CenterUV = (Btn->RectUV.Min + Btn->RectUV.Max) * 0.5;
		Screen->HoverAtUV(CenterUV);
		TestEqual(FString::Printf(TEXT("hover targets '%s'"), *BtnId), Screen->HoveredButtonId(), BtnId);
		FString Clicked;
		const bool bOk = Screen->ClickAtUV(CenterUV, &Clicked);
		TestTrue(FString::Printf(TEXT("click hits '%s'"), *BtnId), bOk && Clicked == BtnId);
		return bOk;
	};

	// Verify all 8 MFD tabs switch pages cleanly when clicked directly on the top tab strip.
	for (int32 p = 0; p < static_cast<int32>(ESpaceMfdPage::Count); ++p)
	{
		const FString TabId = FString::Printf(TEXT("mfd_tab_%d"), p);
		ClickButton(Mfd.Get(), TabId);
		TestEqual(FString::Printf(TEXT("clicked tab %d switches ActiveMfdPage"), p),
			static_cast<uint8>(Mfd->GetActiveMfdPage()), static_cast<uint8>(p));
		TestTrue(FString::Printf(TEXT("MFD page %d emits > 8 buttons (8 tabs + controls)"), p),
			Mfd->Buttons().Num() > static_cast<int32>(ESpaceMfdPage::Count));
	}

	// Page 0: POWER — Power Triangle & Engine breaker
	ClickButton(Mfd.Get(), TEXT("mfd_tab_0"));
	ClickButton(Mfd.Get(), TEXT("mfd_pwr_eng_max"));
	TestEqual(TEXT("ENG MAX sets Engines pip to 4"), Tel.PowerPips[0], 4);
	TestEqual(TEXT("ENG MAX sets Weapons pip to 1"), Tel.PowerPips[1], 1);
	ClickButton(Mfd.Get(), TEXT("mfd_pwr_balanced"));
	TestEqual(TEXT("BALANCED resets Engines pip to 2"), Tel.PowerPips[0], 2);
	ClickButton(Mfd.Get(), TEXT("mfd_brk_engines"));
	TestFalse(TEXT("clicking engine breaker cuts engines"), Tel.bEnginesOnline);

	// Page 1: SHIELDS — Directional boost & reset
	ClickButton(Mfd.Get(), TEXT("mfd_tab_1"));
	ClickButton(Mfd.Get(), TEXT("mfd_shd_fore"));
	TestEqual(TEXT("BOOST FORE dispatches face 0"), BoostFaceLast, 0);
	ClickButton(Mfd.Get(), TEXT("mfd_shd_reset"));
	TestEqual(TEXT("RESET BALANCED dispatches -1"), BoostFaceLast, -1);

	// Page 2: WEAPONS — Fire group & turret AI toggle
	ClickButton(Mfd.Get(), TEXT("mfd_tab_2"));
	ClickButton(Mfd.Get(), TEXT("mfd_wep_grp2"));
	TestEqual(TEXT("FIRE GROUP 2 selected"), Tel.ActiveFireGroup, 1);
	ClickButton(Mfd.Get(), TEXT("mfd_wep_turret_mode"));
	TestFalse(TEXT("TURRET MODE toggled to manual"), Tel.bTurretsAiMode);

	// Page 3: HEAT — Emergency Cryo-Vent
	ClickButton(Mfd.Get(), TEXT("mfd_tab_3"));
	ClickButton(Mfd.Get(), TEXT("mfd_heat_vent"));
	TestEqual(TEXT("EMERGENCY HEAT VENT invoked"), VentCount, 1);

	// Page 4: SELF STATUS — Gear, Ramp, Doors, 4-Channel Lights (Cabin, Nav, Flood, 180k cd Beam)
	ClickButton(Mfd.Get(), TEXT("mfd_tab_4"));
	ClickButton(Mfd.Get(), TEXT("mfd_sts_gear"));
	TestFalse(TEXT("LANDING GEAR retracted"), Tel.bGearDown);
	ClickButton(Mfd.Get(), TEXT("mfd_sts_ramp"));
	TestTrue(TEXT("BOARDING RAMP opened"), Tel.bRampOpen);
	ClickButton(Mfd.Get(), TEXT("mfd_sts_doors"));
	TestTrue(TEXT("DOORS locked"), Tel.bDoorsLocked);
	ClickButton(Mfd.Get(), TEXT("mfd_sts_light_cabin"));
	TestEqual(TEXT("CABIN LIGHTS cycled to Red Alert (2)"), Tel.CabinLightMode, 2);
	ClickButton(Mfd.Get(), TEXT("mfd_sts_light_flood"));
	TestTrue(TEXT("GEAR FLOODS turned ON"), Tel.bGearFloodsOn);
	ClickButton(Mfd.Get(), TEXT("mfd_sts_light_beam"));
	TestTrue(TEXT("FORWARD SEARCHLIGHT BEAM turned ON"), Tel.bForwardBeamOn);

	// Page 5: TARGET, Page 6: COMMS, Page 7: NAV
	ClickButton(Mfd.Get(), TEXT("mfd_tab_5"));
	ClickButton(Mfd.Get(), TEXT("mfd_tgt_sub"));
	TestEqual(TEXT("CYCLE SUB-TARGET invoked"), SubTargetCycles, 1);

	ClickButton(Mfd.Get(), TEXT("mfd_tab_6"));
	ClickButton(Mfd.Get(), TEXT("mfd_com_land"));
	TestEqual(TEXT("REQUEST LANDING PAD invoked"), PadRequests, 1);

	ClickButton(Mfd.Get(), TEXT("mfd_tab_7"));
	ClickButton(Mfd.Get(), TEXT("mfd_nav_spool"));
	TestEqual(TEXT("SPOOL JUMP DRIVE invoked"), JumpSpools, 1);
	ClickButton(Mfd.Get(), TEXT("mfd_nav_coupled"));
	TestFalse(TEXT("COUPLED FLIGHT toggled to Decoupled"), Tel.bCoupledFlight);

	// Unpowered physical blackout rejects clicks cleanly.
	ClickButton(Mfd.Get(), TEXT("mfd_tab_0"));
	ClickButton(Mfd.Get(), TEXT("mfd_brk_powerplant"));
	TestFalse(TEXT("POWER PLANT breaker powered down MFD"), Mfd->IsPowered());
	TestFalse(TEXT("unpowered MFD rejects subsequent clicks"), Mfd->ClickAtUV(FVector2D(0.5, 0.5)));

	// ------------------------------------------------------------------------
	// 4. World Terminals: Elevator Cab Floors, Door Lock & Pad Hangar Kiosk
	// ------------------------------------------------------------------------
	{
		TStrongObjectPtr<USpaceDiegeticScreenComponent> ElevScreen(NewObject<USpaceDiegeticScreenComponent>(GetTransientPackage()));
		FSpaceElevatorScreenState EState;
		EState.ShaftTitle = TEXT("OBSIDIAN MINE CAGE");
		EState.Floors.Add({TEXT("SURFACE RIM"), 0.0});
		EState.Floors.Add({TEXT("ORE GALLERY"), -4.0});
		EState.Floors.Add({TEXT("EXTRACTION DRIFT"), -8.0});
		int32 ChosenFloor = -1;
		FSpaceElevatorScreenCommands ECmd;
		ECmd.SelectFloor = [&](const int32 Idx) { ChosenFloor = Idx; };
		ElevScreen->ConfigureElevatorCab(EState, ECmd);
		ElevScreen->HoverAtUV({.5,.304});
		TestEqual(TEXT("Cab prompt names the chosen floor"), ElevScreen->LiftAction(), FString(TEXT("Go to SURFACE RIM")));
		TestEqual(TEXT("Cab feedback describes the selected floor"), ElevScreen->LiftAction(true),
			FString(TEXT("SURFACE RIM selected")));
		ClickButton(ElevScreen.Get(), TEXT("elev_floor_2"));
		TestEqual(TEXT("clicking -8m Extraction Drift selects floor index 2"), ChosenFloor, 2);
	}

	{
		TStrongObjectPtr<USpaceDiegeticScreenComponent> Landing(NewObject<USpaceDiegeticScreenComponent>(GetTransientPackage()));
		FSpaceElevatorScreenState Lift;
		Lift.Floors.Add({TEXT("Flower Market"),.179});
		Lift.Floors.Add({TEXT("Canopy Hall"),7.54});
		Lift.Floors.Add({TEXT("Sundial Tea"),55.82});
		int32 Summoned = 0;
		FSpaceElevatorScreenCommands Call;
		Call.CallCab = [&]() { ++Summoned; };
		Landing->ConfigureElevatorCall(Lift,Call,1);
		TestEqual(TEXT("Call identifies the current landing"),Landing->LandingPrompt(),FString(TEXT("Call lift to Canopy Hall")));
		TestTrue(TEXT("Physical call-plate centre is active"),Landing->ClickAtUV({.5,.5}));
		Lift.bMoving = true;
		Landing->UpdateElevatorState(Lift);
		TestFalse(TEXT("En route cannot be called again"),Landing->ClickAtUV({.5,.614}));
		Lift.CurrentFloorIdx = 1;
		Lift.bMoving = false;
		Landing->UpdateElevatorState(Lift);
		TestFalse(TEXT("Arrival does not send the cab away"),Landing->ClickAtUV({.5,.614}));
		TestEqual(TEXT("A single call"),Summoned,1);
		Landing->ConfigureElevatorCall(Lift,Call);
		TestFalse(TEXT("Legacy terminal keeps its call button bounds"),Landing->ClickAtUV({.5,.5}));
		TestTrue(TEXT("Legacy call button still works"),Landing->ClickAtUV({.5,.614}));
		Landing->ConfigureElevatorCall(Lift,Call,INDEX_NONE,1);
		Landing->HoverAtUV({.5,.614});
		TestEqual(TEXT("A waiting shared car shows its dispatch floor"),Landing->LiftAction(),
			FString(TEXT("Send lift to Sundial Tea")));
		TestEqual(TEXT("The prompt and panel agree"),Landing->Buttons()[0].Label,Landing->LiftAction());
		Lift.CurrentFloorIdx=2;
		Landing->UpdateElevatorState(Lift);
		TestEqual(TEXT("An absent car offers a call"),Landing->LiftAction(),FString(TEXT("Call lift")));
		TestEqual(TEXT("Caller gets acknowledgement"),Landing->LiftAction(true),FString(TEXT("Call received")));
	}
	{
		TStrongObjectPtr<USpaceDiegeticScreenComponent> DoorScreen(NewObject<USpaceDiegeticScreenComponent>(GetTransientPackage()));
		FSpaceDoorScreenState DState;
		DState.DoorTitle = TEXT("FORT HALCYON AIRLOCK");
		DState.bIsAirlock = true;
		int32 Cycles = 0;
		FSpaceDoorScreenCommands DCmd;
		DCmd.SetOpen = [&](const bool bOpen) { DState.bOpen = bOpen; DoorScreen->UpdateDoorState(DState); };
		DCmd.SetLocked = [&](const bool bLock) { DState.bLocked = bLock; DoorScreen->UpdateDoorState(DState); };
		DCmd.CycleAirlock = [&]() { ++Cycles; };
		DoorScreen->ConfigureDoorAirlock(DState, DCmd);

		ClickButton(DoorScreen.Get(), TEXT("door_cycle_airlock"));
		TestEqual(TEXT("CYCLE AIRLOCK invoked"), Cycles, 1);
		ClickButton(DoorScreen.Get(), TEXT("door_toggle_lock"));
		TestTrue(TEXT("door lock engaged"), DState.bLocked);

		// While locked, OPEN DOOR button must be disabled and reject clicks.
		DoorScreen->RebuildLayoutButtons();
		const FSpaceScreenButton* OpenBtn = FindButtonById(DoorScreen->Buttons(), TEXT("door_toggle_open"));
		TestNotNull(TEXT("door_toggle_open exists while locked"), OpenBtn);
		if (OpenBtn)
		{
			TestFalse(TEXT("OPEN DOOR disabled while locked"), OpenBtn->bEnabled);
			TestFalse(TEXT("clicking disabled OPEN DOOR returns false"), DoorScreen->ClickAtUV((OpenBtn->RectUV.Min + OpenBtn->RectUV.Max) * 0.5));
		}
	}

	{
		TStrongObjectPtr<USpaceDiegeticScreenComponent> PadScreen(NewObject<USpaceDiegeticScreenComponent>(GetTransientPackage()));
		FSpacePadScreenState PState;
		int32 Refuels = 0;
		int32 Repairs = 0;
		FSpacePadScreenCommands PCmd;
		PCmd.Refuel = [&]() { ++Refuels; };
		PCmd.RepairHull = [&]() { ++Repairs; };
		PadScreen->ConfigurePadHangar(PState, PCmd);
		ClickButton(PadScreen.Get(), TEXT("pad_refuel"));
		ClickButton(PadScreen.Get(), TEXT("pad_repair"));
		TestEqual(TEXT("PAD REFUEL invoked"), Refuels, 1);
		TestEqual(TEXT("PAD REPAIR invoked"), Repairs, 1);
	}

	Pool.Reset();
	return true;
}

namespace
{
	struct FScopedDiegeticIntegrationWorld
	{
		UWorld* World = nullptr;
		TArray<ASpaceShip*> SpawnedShips;
		TArray<ASpaceSite*> SpawnedSites;

		FScopedDiegeticIntegrationWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false);
		}

		ASpaceShip* SpawnShip(const FTransform& Transform = FTransform::Identity)
		{
			if (!World)
			{
				return nullptr;
			}
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceShip* Ship = World->SpawnActor<ASpaceShip>(ASpaceShip::StaticClass(), Transform, Params);
			if (Ship)
			{
				SpawnedShips.Add(Ship);
			}
			return Ship;
		}

		ASpaceSite* SpawnSite(const FTransform& Transform = FTransform::Identity)
		{
			if (!World)
			{
				return nullptr;
			}
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceSite* Site = World->SpawnActor<ASpaceSite>(ASpaceSite::StaticClass(), Transform, Params);
			if (Site)
			{
				if (!Site->PrimaryActorTick.IsTickFunctionRegistered())
				{
					Site->RegisterAllActorTickFunctions(true, false);
				}
				SpawnedSites.Add(Site);
			}
			return Site;
		}

		~FScopedDiegeticIntegrationWorld()
		{
			for (ASpaceShip* Ship : SpawnedShips)
			{
				if (IsValid(Ship))
				{
					Ship->Destroy();
				}
			}
			SpawnedShips.Reset();
			for (ASpaceSite* Site : SpawnedSites)
			{
				if (IsValid(Site))
				{
					Site->Destroy();
				}
			}
			SpawnedSites.Reset();
			FSpaceDiegeticScreenPool::Get().Reset();
			if (World)
			{
				World->RemoveFromRoot();
				World->DestroyWorld(false);
				World = nullptr;
			}
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceDiegeticInWorldSeamTest,
	"SpaceGame.UI.InWorldSeamIntegration",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)

bool FSpaceDiegeticInWorldSeamTest::RunTest(const FString& Parameters)
{
	FSpaceDiegeticScreenPool::Get().Reset();
	SpaceShips::LoadBuilt();

	FScopedDiegeticIntegrationWorld TestWorld;
	TestNotNull(TEXT("allocated transient world for live Seam A+B integration test"), TestWorld.World);
	if (!TestWorld.World)
	{
		return false;
	}

	auto ClickScreenButton = [this](USpaceDiegeticScreenComponent* Screen, const FString& BtnId) -> bool
	{
		if (!Screen)
		{
			return false;
		}
		Screen->RebuildLayoutButtons();
		const FSpaceScreenButton* FoundBtn = FindButtonById(Screen->Buttons(), BtnId);
		if (!FoundBtn)
		{
			AddError(FString::Printf(TEXT("Expected live button '%s' not found on diegetic screen!"), *BtnId));
			return false;
		}
		const FVector2D CenterUV = (FoundBtn->RectUV.Min + FoundBtn->RectUV.Max) * 0.5;
		FString ClickedId;
		const bool bClicked = Screen->ClickAtUV(CenterUV, &ClickedId);
		TestTrue(FString::Printf(TEXT("live click hit '%s'"), *BtnId), bClicked && ClickedId == BtnId);
		return bClicked;
	};

	// ------------------------------------------------------------------------
	// 1. Seam A: Live ASpaceShip (wyvern_v7) Twin Cockpit MFDs
	// ------------------------------------------------------------------------
	const FTransform ShipFrame(FRotator(4.0, 22.0, -3.0), FVector(5000.0, 1200.0, 300.0));
	ASpaceShip* Wyvern = TestWorld.SpawnShip(ShipFrame);
	TestNotNull(TEXT("spawned live ASpaceShip for Seam A integration"), Wyvern);
	if (!Wyvern)
	{
		return false;
	}
	Wyvern->SetClass(TEXT("wyvern_v7"));

	// Rebuilding cockpit MFDs (as showcases & ship reconfigurations do) must destroy prior child
	// ScreenQuadMesh components rather than leaving coplanar black quads Z-fighting in the cockpit.
	{
		TArray<UProceduralMeshComponent*> InitialQuads;
		Wyvern->GetComponents<UProceduralMeshComponent>(InitialQuads);
		TestEqual(TEXT("Wyvern V7 owns exactly 2 MFD screen quad meshes after SetClass"), InitialQuads.Num(), 2);

		Wyvern->BuildCockpitMfds();
		TArray<UProceduralMeshComponent*> RebuiltQuads;
		Wyvern->GetComponents<UProceduralMeshComponent>(RebuiltQuads);
		TestEqual(TEXT("Rebuilding cockpit MFDs leaves zero orphaned ScreenQuadMesh quads"), RebuiltQuads.Num(), 2);
	}

	TestEqual(TEXT("Wyvern V7 mounts exactly 2 cockpit MFDs"), Wyvern->CockpitMfdCount(), 2);
	USpaceDiegeticScreenComponent* LeftMfd = Wyvern->CockpitMfd(0);
	USpaceDiegeticScreenComponent* RightMfd = Wyvern->CockpitMfd(1);
	TestNotNull(TEXT("CockpitMfd(0) Left MFD is valid"), LeftMfd);
	TestNotNull(TEXT("CockpitMfd(1) Right MFD is valid"), RightMfd);
	if (!LeftMfd || !RightMfd)
	{
		return false;
	}

	// Verify both MFDs acquire simultaneous RT pool leases on a single TickCockpitMfds pass.
	const FVector PilotEyeWorldCm = Wyvern->FromShipM(Wyvern->Class().EyeM);
	Wyvern->TickCockpitMfds(0.05f, PilotEyeWorldCm);
	TestTrue(TEXT("Left MFD holds RT pool lease after TickCockpitMfds"), LeftMfd->HasLeasedRenderTarget());
	TestTrue(TEXT("Right MFD holds RT pool lease simultaneously after TickCockpitMfds"), RightMfd->HasLeasedRenderTarget());

	TestEqual(TEXT("Left MFD defaults to Power page"),
		static_cast<uint8>(LeftMfd->GetActiveMfdPage()),
		static_cast<uint8>(ESpaceMfdPage::Power));
	TestEqual(TEXT("Right MFD defaults to SelfStatus page"),
		static_cast<uint8>(RightMfd->GetActiveMfdPage()),
		static_cast<uint8>(ESpaceMfdPage::SelfStatus));
	TestTrue(TEXT("Left MFD physical size is 34 x 22 cm"),
		LeftMfd->PhysicalSizeCm().Equals(FVector2D(34.0, 22.0), 0.1));
	TestTrue(TEXT("Right MFD physical size is 34 x 22 cm"),
		RightMfd->PhysicalSizeCm().Equals(FVector2D(34.0, 22.0), 0.1));

	// Verify pilot eye ray hits both angled cockpit MFDs cleanly front-facing near screen center.
	for (int32 MfdIdx = 0; MfdIdx < 2; ++MfdIdx)
	{
		USpaceDiegeticScreenComponent* MfdPtr = Wyvern->CockpitMfd(MfdIdx);
		const FVector AimDir = (MfdPtr->GetComponentLocation() - PilotEyeWorldCm).GetSafeNormal();
		FVector2D HitUV = FVector2D::ZeroVector;
		double HitDistCm = 0.0;
		TestTrue(FString::Printf(TEXT("pilot eye ray intersects cockpit MFD %d front face"), MfdIdx),
			MfdPtr->IntersectRay(PilotEyeWorldCm, AimDir, HitUV, HitDistCm, 250.0));
		TestTrue(FString::Printf(TEXT("cockpit MFD %d hit UV near center (%.2f,%.2f)"), MfdIdx, HitUV.X, HitUV.Y),
			FMath::Abs(HitUV.X - 0.5) < 0.05 && FMath::Abs(HitUV.Y - 0.5) < 0.05);
	}

	// Click ENG MAX on Left MFD -> live reactor power triangle mutates Ship->Pips(0) == 4.
	ClickScreenButton(LeftMfd, TEXT("mfd_pwr_eng_max"));
	TestEqual(TEXT("clicking mfd_pwr_eng_max sets live Ship->Pips(0) == 4"), Wyvern->Pips(0), 4);
	TestEqual(TEXT("clicking mfd_pwr_eng_max sets live Ship->Pips(1) == 1"), Wyvern->Pips(1), 1);
	TestEqual(TEXT("clicking mfd_pwr_eng_max sets live Ship->Pips(2) == 1"), Wyvern->Pips(2), 1);

	// Click FORWARD SEARCHLIGHT BEAM on Right MFD -> activates live 180k cd spotlight.
	TestFalse(TEXT("Wyvern forward searchlight beam starts OFF"), Wyvern->ForwardBeamOn());
	ClickScreenButton(RightMfd, TEXT("mfd_sts_light_beam"));
	TestTrue(TEXT("clicking mfd_sts_light_beam activates live Ship->ForwardBeamOn()"), Wyvern->ForwardBeamOn());
	if (USpotLightComponent* BeamSpot = Wyvern->ForwardBeamSpotLight())
	{
		TestTrue(TEXT("180k cd spotlight component is visible"), BeamSpot->IsVisible());
		TestTrue(TEXT("180k cd spotlight intensity >= 180000"), BeamSpot->Intensity >= 179000.f);
	}

	// Click POWER PLANT breaker on Left MFD -> cuts main power and blacks out both MFDs.
	TestTrue(TEXT("Wyvern power plant starts online"), Wyvern->IsPowerPlantOnline());
	ClickScreenButton(LeftMfd, TEXT("mfd_brk_powerplant"));
	TestFalse(TEXT("clicking mfd_brk_powerplant cuts live Ship->IsPowerPlantOnline()"), Wyvern->IsPowerPlantOnline());
	TestFalse(TEXT("cutting main power turns off forward searchlight beam"), Wyvern->ForwardBeamOn());
	TestFalse(TEXT("Left MFD powers down after power plant cut"), LeftMfd->IsPowered());
	TestFalse(TEXT("Right MFD powers down after power plant cut"), RightMfd->IsPowered());
	TestFalse(TEXT("unpowered Left MFD rejects subsequent clicks"), LeftMfd->ClickAtUV(FVector2D(0.5, 0.5)));

	// ------------------------------------------------------------------------
	// 2. Seam B: Live ASpaceSite (arden_loc_25 Fort Halcyon) Clickable Terminals
	// ------------------------------------------------------------------------
	if (ASpaceSite::Exists(TEXT("arden_loc_25")))
	{
		const FTransform SiteFrame(FRotator(8.0, -25.0, 4.0), FVector(-12000.0, 8000.0, 500.0));
		ASpaceSite* Halcyon = TestWorld.SpawnSite(SiteFrame);
		TestNotNull(TEXT("spawned live ASpaceSite for Seam B integration"), Halcyon);
		if (Halcyon)
		{
			TestTrue(TEXT("built Fort Halcyon outpost (arden_loc_25)"), Halcyon->Build(TEXT("arden_loc_25"), 1, TEXT("Fort Halcyon")));
			TestFalse(TEXT("idle Fort Halcyon preserves disabled actor tick (0.00 ms CPU)"), Halcyon->IsActorTickEnabled());
			TestTrue(FString::Printf(TEXT("Fort Halcyon attaches >= 1 live diegetic terminal (actual %d)"), Halcyon->DiegeticTerminalCount()),
				Halcyon->DiegeticTerminalCount() >= 1);

			USpaceDiegeticScreenComponent* ElevCabTerm = nullptr;
			USpaceDiegeticScreenComponent* PadTerm = nullptr;
			for (const TObjectPtr<USpaceDiegeticScreenComponent>& TermComp : Halcyon->GetDiegeticTerminals())
			{
				if (!IsValid(TermComp))
				{
					continue;
				}
				if (!ElevCabTerm && TermComp->ScreenKind() == ESpaceDiegeticScreenKind::ElevatorCab)
				{
					ElevCabTerm = TermComp.Get();
				}
				if (!PadTerm && TermComp->ScreenKind() == ESpaceDiegeticScreenKind::PadHangar)
				{
					PadTerm = TermComp.Get();
				}
			}

			TestNotNull(TEXT("Fort Halcyon attached a live clickable ElevatorCab terminal"), ElevCabTerm);
			TestNotNull(TEXT("Fort Halcyon attached a live clickable PadHangar terminal"), PadTerm);

			if (ElevCabTerm)
			{
				ElevCabTerm->RebuildLayoutButtons();
				// Pick the highest floor button available on this elevator cab screen (Floor 1 or higher).
				int32 ChosenFloorIdx = 1;
				for (int32 CandFloor = 4; CandFloor >= 1; --CandFloor)
				{
					if (FindButtonById(ElevCabTerm->Buttons(), FString::Printf(TEXT("elev_floor_%d"), CandFloor)))
					{
						ChosenFloorIdx = CandFloor;
						break;
					}
				}
				const FString FloorBtnId = FString::Printf(TEXT("elev_floor_%d"), ChosenFloorIdx);
				ClickScreenButton(ElevCabTerm, FloorBtnId);

				TestTrue(TEXT("clicking floor button on 3D ElevatorCab terminal activates live ASpaceSite elevator"),
					Halcyon->HasMovingElevator());
				TestTrue(TEXT("activating elevator via 3D terminal enables site actor tick"), Halcyon->IsActorTickEnabled());

				int32 ActiveElevIdx = INDEX_NONE;
				for (int32 EIdx = 0; EIdx < Halcyon->Elevators().Num(); ++EIdx)
				{
					if (Halcyon->Elevators()[EIdx].bMoving)
					{
						ActiveElevIdx = EIdx;
						break;
					}
				}
				TestTrue(TEXT("identified moving elevator commanded by 3D screen"), ActiveElevIdx != INDEX_NONE);
				if (ActiveElevIdx != INDEX_NONE)
				{
					TestEqual(TEXT("moving elevator TargetStopIdx matches clicked floor"),
						Halcyon->Elevators()[ActiveElevIdx].TargetStopIdx, ChosenFloorIdx);

					// Step elevator across all 6 door-interlocked phases to arrival.
					for (int32 StepIdx = 0; StepIdx < 400 && Halcyon->HasMovingElevator(); ++StepIdx)
					{
						Halcyon->StepElevators(0.05f);
					}
					TestFalse(TEXT("elevator completes 6-phase travel cleanly"), Halcyon->HasMovingElevator());
					TestEqual(TEXT("elevator arrived at exact clicked floor"),
						Halcyon->Elevators()[ActiveElevIdx].CurrentStopIdx, ChosenFloorIdx);
				}

				// Verify nearby tick acquires pooled RT lease and SetShown(false) releases cleanly.
				Halcyon->TickDiegeticTerminals(0.25f, ElevCabTerm->GetComponentLocation() + FVector(120.0, 0.0, 0.0));
				TestTrue(TEXT("nearby Fort Halcyon terminal leased RT slot"), ElevCabTerm->HasLeasedRenderTarget());
				Halcyon->SetShown(false);
				TestFalse(TEXT("SetShown(false) released terminal RT lease cleanly"), ElevCabTerm->HasLeasedRenderTarget());
			}
		}
	}

	return true;
}

#endif
