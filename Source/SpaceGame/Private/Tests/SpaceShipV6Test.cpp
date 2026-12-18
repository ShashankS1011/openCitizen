// Automation tests for Track E2 V6 Ship Fleet parity and Multi-Deck Ship Elevators.
#if WITH_DEV_AUTOMATION_TESTS

#include "Camera/CameraComponent.h"
#include "Components/SpotLightComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/AutomationTest.h"
#include "Misc/PackageName.h"
#include "PhysicsEngine/BodySetup.h"
#include "SpaceElevatorKinematics.h"
#include "SpaceMechAudio.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"

namespace
{
	struct FScopedShipV6TestWorld
	{
		UWorld* World = nullptr;
		TArray<ASpaceShip*> SpawnedShips;

		FScopedShipV6TestWorld()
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

		~FScopedShipV6TestWorld()
		{
			for (ASpaceShip* Ship : SpawnedShips)
			{
				if (IsValid(Ship))
				{
					Ship->Destroy();
				}
			}
			SpawnedShips.Reset();
			if (World)
			{
				World->RemoveFromRoot();
				World->DestroyWorld(false);
				World = nullptr;
			}
		}
	};

	struct FV6ShipExpectation
	{
		const TCHAR* ShipId;
		const TCHAR* Title;
		int32 Size;
		bool bWalkable;
		int32 ExpectedDecks;
		int32 MinBays;
		int32 MinConduits;
	};

	const FV6ShipExpectation V6FleetExpectations[] = {
		{TEXT("wyvern_v6"),    TEXT("Wyvern"),    1, true,  0, 10, 3},
		{TEXT("shrike_v6"),    TEXT("Shrike"),    1, false, 0, 10, 3},
		{TEXT("halcyon_v6"),   TEXT("Halcyon"),   2, true,  2, 10, 3},
		{TEXT("bastion_v6"),   TEXT("Bastion"),   3, true,  5, 10, 3},
		{TEXT("kestrel_v6"),   TEXT("Kestrel"),   2, true,  0,  9, 3},
		{TEXT("sovereign_v6"), TEXT("Sovereign"), 2, true,  2, 10, 3},
	};

	const ESpaceBay CoreRequiredBays[] = {
		ESpaceBay::PowerPlant,
		ESpaceBay::Shield,
		ESpaceBay::Engine,
		ESpaceBay::JumpDrive,
		ESpaceBay::Cooler,
		ESpaceBay::LifeSupport,
		ESpaceBay::Avionics,
		ESpaceBay::Capacitor,
		ESpaceBay::FuelTank,
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceShipV6ParityTest, "SpaceGame.Ship.V6Parity",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceShipV6ParityTest::RunTest(const FString& Parameters)
{
	SpaceShips::LoadBuilt();

	const TArray<FString> FleetIds = SpaceShips::V6FleetIds();
	TestEqual(TEXT("V6FleetIds exposes all 6 hero ships"), FleetIds.Num(), 6);

	// -------------------------------------------------------------------------
	// 1. Verify ALL 6/6 V6 ship reports parse cleanly with 0 unknown/missing bays
	//    and valid conduits, walkability rules, clearcoat=0, and sightline audits.
	// -------------------------------------------------------------------------
	for (const FV6ShipExpectation& Exp : V6FleetExpectations)
	{
		const FString ShipId(Exp.ShipId);
		const FString Title(Exp.Title);

		TestTrue(FString::Printf(TEXT("SpaceShips::Has(%s) registered by LoadBuilt"), *ShipId),
			SpaceShips::Has(ShipId));

		const FString ReportPath = SpaceShips::ResolveReportPath(ShipId);
		TestFalse(FString::Printf(TEXT("ResolveReportPath(%s) found V6 report"), *ShipId),
			ReportPath.IsEmpty());

		FSpaceShipClass Parsed;
		Parsed.Id = ShipId;
		Parsed.Size = Exp.Size;
		Parsed.bWalkIn = Exp.bWalkable;
		Parsed.bPreferV6Mesh = true;

		FSpaceShipParseResult Diag;
		const bool bParsed = SpaceShips::ParseSpecFromFile(ReportPath, Parsed, Title, &Diag);
		TestTrue(FString::Printf(TEXT("ParseSpecFromFile(%s) succeeded (%s)"), *ShipId, *ReportPath), bParsed && Diag.bSuccess);
		TestEqual(FString::Printf(TEXT("%s: 0 unknown bay kinds"), *ShipId), Diag.UnknownBayCount, 0);
		TestEqual(FString::Printf(TEXT("%s: 0 invalid conduits"), *ShipId), Diag.InvalidConduitCount, 0);
		TestTrue(FString::Printf(TEXT("%s: parsed >= %d bays (actual %d)"), *ShipId, Exp.MinBays, Diag.ParsedBays),
			Diag.ParsedBays >= Exp.MinBays);
		TestTrue(FString::Printf(TEXT("%s: parsed >= %d conduits (actual %d)"), *ShipId, Exp.MinConduits, Diag.ParsedConduits),
			Diag.ParsedConduits >= Exp.MinConduits);
		TestTrue(FString::Printf(TEXT("%s: clearcoat_audit zero_clearcoat_pass"), *ShipId), Diag.bZeroClearcoatPass);
		TestTrue(FString::Printf(TEXT("%s: cockpit/bridge BVH sightline clear"), *ShipId), Diag.bSightlineClearPass);

		// Verify all 9 core ESpaceBay types exist (0 missing core bay types).
		for (const ESpaceBay CoreKind : CoreRequiredBays)
		{
			const bool bFoundKind = Parsed.Bays.ContainsByPredicate([CoreKind](const FSpaceBaySpec& Spec)
			{
				return Spec.Kind == CoreKind;
			});
			TestTrue(FString::Printf(TEXT("%s: has required core bay kind %s"), *ShipId, SpaceItems::BayName(CoreKind)), bFoundKind);
		}

		// Verify every parsed conduit references valid distinct bay indices.
		for (int32 CondIdx = 0; CondIdx < Parsed.Conduits.Num(); ++CondIdx)
		{
			const FSpaceConduitSpec& Cond = Parsed.Conduits[CondIdx];
			TestTrue(FString::Printf(TEXT("%s: conduit[%d] valid from/to (%d -> %d)"), *ShipId, CondIdx, Cond.From, Cond.To),
				Parsed.Bays.IsValidIndex(Cond.From) && Parsed.Bays.IsValidIndex(Cond.To) && Cond.From != Cond.To);
		}

		// Verify walkability rules (shrike_v6 = non-walkable fighter; other 5 = verified walkable interiors).
		if (Exp.bWalkable)
		{
			TestTrue(FString::Printf(TEXT("%s: bWalkIn == true"), *ShipId), Parsed.bWalkIn);
			TestTrue(FString::Printf(TEXT("%s: walkable interior verified (%d rooms)"), *ShipId, Parsed.Compartments.Num()),
				Diag.bWalkableInterior && Parsed.Compartments.Num() >= 3);
		}
		else
		{
			TestFalse(FString::Printf(TEXT("%s: fighter bWalkIn == false"), *ShipId), Parsed.bWalkIn);
			TestFalse(FString::Printf(TEXT("%s: fighter has no walkable interior"), *ShipId), Diag.bWalkableInterior);
			TestEqual(FString::Printf(TEXT("%s: fighter has 0 interior rooms"), *ShipId), Parsed.Compartments.Num(), 0);
			TestEqual(FString::Printf(TEXT("%s: fighter has 0 ship elevators"), *ShipId), Parsed.ShipElevators.Num(), 0);
		}

		// Verify multi-deck parsing & synthetic lift fallback for ships with decks >= 2.
		TestEqual(FString::Printf(TEXT("%s: parsed deck count == %d"), *ShipId, Exp.ExpectedDecks),
			Parsed.Decks.Num(), Exp.ExpectedDecks);
		if (Exp.ExpectedDecks >= 2)
		{
			TestTrue(FString::Printf(TEXT("%s: multi-deck ship has >= 1 elevator (actual %d)"), *ShipId, Parsed.ShipElevators.Num()),
				Parsed.ShipElevators.Num() >= 1);
			if (Parsed.ShipElevators.Num() >= 1)
			{
				TestEqual(FString::Printf(TEXT("%s: elevator stops match %d decks"), *ShipId, Exp.ExpectedDecks),
					Parsed.ShipElevators[0].Stops.Num(), Exp.ExpectedDecks);
			}
		}

		// Verify V6 mesh path resolution & FSpaceShipSystems::Fit() parity.
		const FString MeshPath = SpaceShips::ResolveMeshPath(ShipId, Title, true);
		TestTrue(FString::Printf(TEXT("%s: ResolveMeshPath valid (%s)"), *ShipId, *MeshPath),
			MeshPath.StartsWith(TEXT("/Game/")));

		FSpaceShipSystems Systems;
		Systems.Fit(Parsed);
		TestEqual(FString::Printf(TEXT("%s: Systems.Fit bay count matches spec"), *ShipId),
			Systems.Bays().Num(), Parsed.Bays.Num());
		TestTrue(FString::Printf(TEXT("%s: Systems.Fit lays conduits (%d)"), *ShipId, Systems.Conduits().Num()),
			Systems.Conduits().Num() >= 5);
		TestTrue(FString::Printf(TEXT("%s: Systems.PowerShare > 0 (%.2f)"), *ShipId, Systems.PowerShare()),
			Systems.PowerShare() > 0.0);
	}

	// -------------------------------------------------------------------------
	// 2. Verify Multi-Deck Ship Elevator Kinematics on ASpaceShip:
	//    Smooth C1 trapezoidal rise (Deck 0 -> Deck 1), arrival < 1 cm,
	//    clean return (Deck 1 -> Deck 0), and zero-cost idle behavior.
	// -------------------------------------------------------------------------
	FScopedShipV6TestWorld TestWorld;
	TestNotNull(TEXT("Transient ship test world created"), TestWorld.World);
	if (!TestWorld.World)
	{
		return false;
	}

	const FTransform InitialFrame(FRotator(8.0, -25.0, 5.0), FVector(5000.0, -3000.0, 400.0));
	ASpaceShip* Ship = TestWorld.SpawnShip(InitialFrame);
	TestNotNull(TEXT("Spawned ASpaceShip actor"), Ship);
	if (!Ship)
	{
		return false;
	}

	// 2A. Halcyon V6 (2-deck corvette: Deck 0 LOWER 0.0m -> Deck 1 UPPER 3.2m)
	Ship->SetClass(TEXT("halcyon_v6"));
	TestEqual(TEXT("Halcyon V6 active class id"), Ship->Class().Id, FString(TEXT("halcyon_v6")));
	TestTrue(FString::Printf(TEXT("Halcyon V6 spawned >= 1 multi-deck elevator (actual %d)"), Ship->ShipElevators().Num()),
		Ship->ShipElevators().Num() >= 1);
	if (Ship->ShipElevators().IsEmpty())
	{
		return false;
	}

	{
		const ASpaceShip::FShipElevatorRuntime& Elev = Ship->ShipElevators()[0];
		TestEqual(TEXT("Halcyon V6 elevator has 2 deck stops"), Elev.Stops.Num(), 2);
		TestEqual(TEXT("Halcyon V6 elevator starts at Deck 0"), Elev.CurrentStopIdx, 0);
		TestFalse(TEXT("Halcyon V6 elevator starts stationary"), Elev.bMoving);
		TestFalse(TEXT("Halcyon V6 HasMovingShipElevator() == false while idle"), Ship->HasMovingShipElevator());
		TestNotNull(TEXT("Halcyon V6 elevator spawns movable CabMesh"), Elev.CabMesh.Get());

		const double Deck0ZCm = Elev.Stops[0].ZLocalM * 100.0;
		const double Deck1ZCm = Elev.Stops[1].ZLocalM * 100.0;
		TestTrue(FString::Printf(TEXT("Halcyon V6 Deck 1 higher than Deck 0 (%.1f cm vs %.1f cm)"), Deck1ZCm, Deck0ZCm),
			Deck1ZCm > Deck0ZCm + 250.0);

		// Proximity detection inside Deck 0 cab -> advance to Deck 1.
		const FTransform ShipFrame = Ship->GetActorTransform();
		const FVector InsideDeck0World = ShipFrame.TransformPositionNoScale(
			FVector(Elev.CabOriginLocalCm.X, Elev.CabOriginLocalCm.Y, Elev.CurrentZLocalCm + 90.0));
		int32 FoundElev = INDEX_NONE;
		int32 FoundNext = INDEX_NONE;
		FString FoundPrompt;
		TestTrue(TEXT("FindNearbyShipElevator detects rider inside Deck 0 cab"),
			Ship->FindNearbyShipElevator(InsideDeck0World, FoundElev, FoundNext, FoundPrompt));
		TestEqual(TEXT("Nearby ship elevator index == 0"), FoundElev, 0);
		TestEqual(TEXT("Inside Deck 0 cab advances to Deck 1"), FoundNext, 1);
		TestTrue(FString::Printf(TEXT("Ship elevator prompt names destination (%s)"), *FoundPrompt),
			FoundPrompt.Contains(TEXT("ELEVATOR")));

		// Proximity detection at Deck 1 call panel while cab is at Deck 0 -> summon to Deck 1.
		if (Elev.CallPanelLocalCm.IsValidIndex(1))
		{
			const FVector Deck1PanelWorld = ShipFrame.TransformPositionNoScale(
				Elev.CallPanelLocalCm[1] - FVector(0.0, 0.0, 45.0));
			int32 CallElev = INDEX_NONE;
			int32 CallNext = INDEX_NONE;
			FString CallPrompt;
			TestTrue(TEXT("FindNearbyShipElevator detects Deck 1 call panel"),
				Ship->FindNearbyShipElevator(Deck1PanelWorld, CallElev, CallNext, CallPrompt));
			TestEqual(TEXT("Deck 1 call panel targets elevator 0"), CallElev, 0);
			TestEqual(TEXT("Deck 1 call panel summons cab to Deck 1"), CallNext, 1);
			TestTrue(FString::Printf(TEXT("Deck 1 call prompt is a summon (%s)"), *CallPrompt),
				CallPrompt.Contains(TEXT("CALL")));
		}

		// Ride Deck 0 -> Deck 1 with deterministic 0.05 s steps.
		TestTrue(TEXT("ActivateShipElevator starts Deck 0 -> Deck 1 rise"),
			Ship->ActivateShipElevator(0, 1));
		TestTrue(TEXT("HasMovingShipElevator() == true during rise"), Ship->HasMovingShipElevator());

		bool bRiseMonotonic = true;
		bool bRiseMidTransit = false;
		double PrevZCm = Elev.CurrentZLocalCm;
		for (int32 Step = 0; Step < 200 && Elev.bMoving; ++Step)
		{
			Ship->StepShipElevators(0.05f);
			const double CurZCm = Elev.CurrentZLocalCm;
			if (CurZCm < PrevZCm - 1.0e-4)
			{
				bRiseMonotonic = false;
			}
			if (CurZCm > Deck0ZCm + 40.0 && CurZCm < Deck1ZCm - 40.0)
			{
				bRiseMidTransit = true;
			}
			PrevZCm = CurZCm;
		}
		TestTrue(TEXT("Deck 0 -> Deck 1 rise has strictly monotonic Z progression"), bRiseMonotonic);
		TestTrue(TEXT("Deck 0 -> Deck 1 smoothly traverses intermediate Z heights"), bRiseMidTransit);
		TestFalse(TEXT("Deck 0 -> Deck 1 finishes within 10 s"), Elev.bMoving);
		TestFalse(TEXT("HasMovingShipElevator() == false on Deck 1 arrival"), Ship->HasMovingShipElevator());
		TestEqual(TEXT("CurrentStopIdx == 1 on Deck 1 arrival"), Elev.CurrentStopIdx, 1);
		TestTrue(FString::Printf(TEXT("Deck 1 arrival error < 1.0 cm (err=%.4f cm)"),
				FMath::Abs(Elev.CurrentZLocalCm - Deck1ZCm)),
			FMath::Abs(Elev.CurrentZLocalCm - Deck1ZCm) < 1.0);
		if (Elev.CabMesh)
		{
			TestTrue(FString::Printf(TEXT("CabMesh relative Z matches Deck 1 within < 1.0 cm (z=%.2f vs %.2f)"),
					Elev.CabMesh->GetRelativeLocation().Z, Deck1ZCm),
				FMath::Abs(Elev.CabMesh->GetRelativeLocation().Z - Deck1ZCm) < 1.0);
		}

		// Clean return: Deck 1 -> Deck 0.
		TestTrue(TEXT("ActivateShipElevator starts Deck 1 -> Deck 0 return"),
			Ship->ActivateShipElevator(0, 0));
		bool bReturnMonotonic = true;
		PrevZCm = Elev.CurrentZLocalCm;
		for (int32 Step = 0; Step < 200 && Elev.bMoving; ++Step)
		{
			Ship->StepShipElevators(0.05f);
			const double CurZCm = Elev.CurrentZLocalCm;
			if (CurZCm > PrevZCm + 1.0e-4)
			{
				bReturnMonotonic = false;
			}
			PrevZCm = CurZCm;
		}
		TestTrue(TEXT("Deck 1 -> Deck 0 return has strictly monotonic Z progression"), bReturnMonotonic);
		TestFalse(TEXT("Deck 1 -> Deck 0 return finishes within 10 s"), Elev.bMoving);
		TestEqual(TEXT("CurrentStopIdx == 0 after clean return"), Elev.CurrentStopIdx, 0);
		TestTrue(FString::Printf(TEXT("Deck 0 return arrival error < 1.0 cm (err=%.4f cm)"),
				FMath::Abs(Elev.CurrentZLocalCm - Deck0ZCm)),
			FMath::Abs(Elev.CurrentZLocalCm - Deck0ZCm) < 1.0);

		// Verify zero-cost idle behavior: stepping when idle changes nothing.
		const double IdleZBefore = Elev.CurrentZLocalCm;
		Ship->StepShipElevators(0.1f);
		TestEqual(TEXT("Idle StepShipElevators leaves cab Z untouched"), Elev.CurrentZLocalCm, IdleZBefore);
	}

	// 2B. Bastion V6 (5-deck capital carrier: Deck 0 Hangar 0.0m -> Deck 4 Bridge 16.2m -> Deck 0)
	Ship->SetClass(TEXT("bastion_v6"));
	TestTrue(TEXT("Bastion V6 has multi-deck ship elevator"), Ship->ShipElevators().Num() >= 1);
	if (Ship->ShipElevators().Num() >= 1)
	{
		const ASpaceShip::FShipElevatorRuntime& CarrierElev = Ship->ShipElevators()[0];
		TestEqual(TEXT("Bastion V6 elevator connects all 5 decks"), CarrierElev.Stops.Num(), 5);
		const int32 TopIdx = CarrierElev.Stops.Num() - 1;
		const double TopZCm = CarrierElev.Stops[TopIdx].ZLocalM * 100.0;
		TestTrue(TEXT("Bastion V6 top deck reaches >= 15.0 m"), TopZCm >= 1500.0);

		TestTrue(TEXT("Bastion V6 activates Hangar -> Bridge ascent"), Ship->ActivateShipElevator(0, TopIdx));
		for (int32 Step = 0; Step < 250 && CarrierElev.bMoving; ++Step)
		{
			Ship->StepShipElevators(0.05f);
		}
		TestFalse(TEXT("Bastion V6 Bridge ascent finishes within 12.5 s"), CarrierElev.bMoving);
		TestEqual(TEXT("Bastion V6 arrived at top bridge stop"), CarrierElev.CurrentStopIdx, TopIdx);
		TestTrue(FString::Printf(TEXT("Bastion V6 Bridge arrival error < 1.0 cm (err=%.4f cm)"),
				FMath::Abs(CarrierElev.CurrentZLocalCm - TopZCm)),
			FMath::Abs(CarrierElev.CurrentZLocalCm - TopZCm) < 1.0);
	}

	// 2C. Explicit Canonical Track M4/E2 JSON elevators[] schema on Sovereign V6
	Ship->SetClass(TEXT("sovereign_v6"));
	{
		const TSharedRef<FJsonObject> ExplicitReport = MakeShared<FJsonObject>();
		const TSharedRef<FJsonObject> ShaftObj = MakeShared<FJsonObject>();
		ShaftObj->SetStringField(TEXT("shaft_id"), TEXT("sovereign_bridge_lift"));
		ShaftObj->SetNumberField(TEXT("speed_mps"), 4.0);
		ShaftObj->SetStringField(TEXT("cab_ue_static_mesh"), TEXT("/Game/Art/Ships/V6/Sovereign/SM_sovereign_v6_elev_cab"));

		TArray<TSharedPtr<FJsonValue>> CabPosArr;
		CabPosArr.Add(MakeShared<FJsonValueNumber>(1.5));
		CabPosArr.Add(MakeShared<FJsonValueNumber>(0.0));
		CabPosArr.Add(MakeShared<FJsonValueNumber>(0.0));
		ShaftObj->SetArrayField(TEXT("cab_pos"), CabPosArr);

		TArray<TSharedPtr<FJsonValue>> StopsArr;
		{
			const TSharedRef<FJsonObject> Stop0 = MakeShared<FJsonObject>();
			Stop0->SetNumberField(TEXT("floor_idx"), 0);
			Stop0->SetStringField(TEXT("label"), TEXT("LOWER REACTOR"));
			Stop0->SetNumberField(TEXT("z_m"), 0.0);
			StopsArr.Add(MakeShared<FJsonValueObject>(Stop0));

			const TSharedRef<FJsonObject> Stop1 = MakeShared<FJsonObject>();
			Stop1->SetNumberField(TEXT("floor_idx"), 1);
			Stop1->SetStringField(TEXT("label"), TEXT("UPPER BRIDGE"));
			Stop1->SetNumberField(TEXT("z_m"), 3.3);
			StopsArr.Add(MakeShared<FJsonValueObject>(Stop1));
		}
		ShaftObj->SetArrayField(TEXT("stops"), StopsArr);

		TArray<TSharedPtr<FJsonValue>> ElevArr;
		ElevArr.Add(MakeShared<FJsonValueObject>(ShaftObj));
		ExplicitReport->SetArrayField(TEXT("elevators"), ElevArr);

		Ship->BuildShipElevatorsFromReport(ExplicitReport);
		TestEqual(TEXT("Explicit canonical elevators[] parsed 1 shaft"), Ship->ShipElevators().Num(), 1);
		if (Ship->ShipElevators().Num() == 1)
		{
			const ASpaceShip::FShipElevatorRuntime& ExplicitElev = Ship->ShipElevators()[0];
			TestEqual(TEXT("Explicit shaft_id preserved"), ExplicitElev.ShaftId, FString(TEXT("sovereign_bridge_lift")));
			TestFalse(TEXT("Explicit shaft marked non-synthetic"), ExplicitElev.bSynthetic);
			TestTrue(TEXT("Explicit shaft rises Deck 0 -> Deck 1"), Ship->ActivateShipElevator(0, 1));
			for (int32 Step = 0; Step < 150 && ExplicitElev.bMoving; ++Step)
			{
				Ship->StepShipElevators(0.05f);
			}
			TestFalse(TEXT("Explicit shaft finishes Deck 0 -> Deck 1 rise"), ExplicitElev.bMoving);
			TestTrue(TEXT("Explicit shaft arrives at 3.3m within < 1.0 cm"),
				FMath::Abs(ExplicitElev.CurrentZLocalCm - 330.0) < 1.0);
			TestTrue(TEXT("Explicit shaft returns Deck 1 -> Deck 0"), Ship->ActivateShipElevator(0, 0));
			for (int32 Step = 0; Step < 150 && ExplicitElev.bMoving; ++Step)
			{
				Ship->StepShipElevators(0.05f);
			}
			TestFalse(TEXT("Explicit shaft finishes Deck 1 -> Deck 0 return"), ExplicitElev.bMoving);
			TestTrue(TEXT("Explicit shaft returns to 0.0m within < 1.0 cm"),
				FMath::Abs(ExplicitElev.CurrentZLocalCm) < 1.0);
		}
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceShipV7ParityTest, "SpaceGame.Ship.V7Parity",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceShipV7ParityTest::RunTest(const FString& Parameters)
{
	SpaceShips::LoadBuilt();

	const TArray<FString> FleetIds = SpaceShips::V7FleetIds();
	TestEqual(TEXT("V7FleetIds exposes all 8 bespoke V7 hero ships"), FleetIds.Num(), 8);

	const FV6ShipExpectation V7FleetExpectations[] = {
		{TEXT("wyvern_v7"),    TEXT("Wyvern"),    1, true,  0, 10, 5},
		{TEXT("shrike_v7"),    TEXT("Shrike"),    1, false, 0, 10, 5},
		{TEXT("halcyon_v7"),   TEXT("Halcyon"),   2, true,  2, 10, 5},
		{TEXT("bastion_v7"),   TEXT("Bastion"),   3, true,  5, 11, 5},
		{TEXT("kestrel_v7"),   TEXT("Kestrel"),   2, true,  2,  9, 5},
		{TEXT("sovereign_v7"), TEXT("Sovereign"), 2, true,  2, 10, 5},
		{TEXT("nightjar_v7"),  TEXT("Nightjar"),  2, true,  2,  9, 5},
		{TEXT("foundry_v7"),   TEXT("Foundry"),   3, true,  2, 10, 5},
	};

	for (const FV6ShipExpectation& Exp : V7FleetExpectations)
	{
		const FString ShipId(Exp.ShipId);
		const FString Title(Exp.Title);

		TestTrue(FString::Printf(TEXT("SpaceShips::Has(%s) registered by LoadBuilt"), *ShipId),
			SpaceShips::Has(ShipId));

		const FString ReportPath = SpaceShips::ResolveReportPath(ShipId);
		TestFalse(FString::Printf(TEXT("ResolveReportPath(%s) found V7 report"), *ShipId),
			ReportPath.IsEmpty());

		FSpaceShipClass Parsed;
		Parsed.Id = ShipId;
		Parsed.Size = Exp.Size;
		Parsed.bWalkIn = Exp.bWalkable;
		Parsed.bPreferV6Mesh = true;

		FSpaceShipParseResult Diag;
		const bool bParsed = SpaceShips::ParseSpecFromFile(ReportPath, Parsed, Title, &Diag);
		TestTrue(FString::Printf(TEXT("ParseSpecFromFile(%s) succeeded (%s)"), *ShipId, *ReportPath), bParsed && Diag.bSuccess);
		TestEqual(FString::Printf(TEXT("%s: 0 unknown bay kinds"), *ShipId), Diag.UnknownBayCount, 0);
		TestEqual(FString::Printf(TEXT("%s: 0 invalid conduits"), *ShipId), Diag.InvalidConduitCount, 0);
		TestTrue(FString::Printf(TEXT("%s: parsed >= %d bays (actual %d)"), *ShipId, Exp.MinBays, Diag.ParsedBays),
			Diag.ParsedBays >= Exp.MinBays);
		TestTrue(FString::Printf(TEXT("%s: parsed >= %d conduits (actual %d)"), *ShipId, Exp.MinConduits, Diag.ParsedConduits),
			Diag.ParsedConduits >= Exp.MinConduits);
		TestTrue(FString::Printf(TEXT("%s: clearcoat_audit zero_clearcoat_pass"), *ShipId), Diag.bZeroClearcoatPass);
		TestTrue(FString::Printf(TEXT("%s: cockpit/bridge BVH sightline clear"), *ShipId), Diag.bSightlineClearPass);

		for (const ESpaceBay CoreKind : CoreRequiredBays)
		{
			const bool bFoundKind = Parsed.Bays.ContainsByPredicate([CoreKind](const FSpaceBaySpec& Spec)
			{
				return Spec.Kind == CoreKind;
			});
			TestTrue(FString::Printf(TEXT("%s: has required core bay kind %s"), *ShipId, SpaceItems::BayName(CoreKind)), bFoundKind);
		}

		if (Exp.bWalkable)
		{
			TestTrue(FString::Printf(TEXT("%s: bWalkIn == true"), *ShipId), Parsed.bWalkIn);
			TestTrue(FString::Printf(TEXT("%s: walkable interior verified (%d rooms)"), *ShipId, Parsed.Compartments.Num()),
				Diag.bWalkableInterior && Parsed.Compartments.Num() >= 3);
		}
		else
		{
			TestFalse(FString::Printf(TEXT("%s: fighter bWalkIn == false"), *ShipId), Parsed.bWalkIn);
			TestEqual(FString::Printf(TEXT("%s: fighter has 0 interior rooms"), *ShipId), Parsed.Compartments.Num(), 0);
		}

		TestEqual(FString::Printf(TEXT("%s: parsed deck count == %d"), *ShipId, Exp.ExpectedDecks),
			Parsed.Decks.Num(), Exp.ExpectedDecks);
		if (Exp.ExpectedDecks >= 2)
		{
			TestTrue(FString::Printf(TEXT("%s: multi-deck ship has >= 1 elevator"), *ShipId),
				Parsed.ShipElevators.Num() >= 1);
		}

		FSpaceShipSystems Systems;
		Systems.Fit(Parsed);
		TestEqual(FString::Printf(TEXT("%s: Systems.Fit bay count matches spec"), *ShipId),
			Systems.Bays().Num(), Parsed.Bays.Num());
		TestTrue(FString::Printf(TEXT("%s: Systems.PowerShare > 0 (%.2f)"), *ShipId, Systems.PowerShare()),
			Systems.PowerShare() > 0.0);
	}

	// 2. Verify live UE 5.8 Cockpit Camera Alignment (Eye == pilot_eye), V7 _c.glb Collision Loading,
	//    Landing-Gear Ground Touchdown Datum & Landing Lamps across ALL 8 V7 hero ships!
	FScopedShipV6TestWorld TestWorld;
	if (!TestWorld.World)
	{
		return false;
	}
	ASpaceShip* Ship = TestWorld.SpawnShip(FTransform(FRotator(4.0, -20.0, -3.0), FVector(9000.0, 4500.0, 600.0)));
	TestNotNull(TEXT("Spawned ASpaceShip actor for V7 Fleet camera, collision & gear parity"), Ship);
	if (!Ship)
	{
		return false;
	}

	struct FV7CameraAndDatumExpectation
	{
		const TCHAR* ShipId;
		const TCHAR* Title;
		FVector ExpectedEyeM;
		double ExpectedGearM;
		bool bHasBoardPoint;
	};

	const FV7CameraAndDatumExpectation V7LiveChecks[] = {
		{ TEXT("wyvern_v7"),    TEXT("Wyvern"),    FVector( 6.66,  0.00,  1.32),  1.45, true  },
		{ TEXT("shrike_v7"),    TEXT("Shrike"),    FVector( 1.09,  0.00,  1.32),  1.18, true  },
		{ TEXT("halcyon_v7"),   TEXT("Halcyon"),   FVector(20.09,  0.00,  4.50),  2.85, true  },
		{ TEXT("bastion_v7"),   TEXT("Bastion"),   FVector(13.29, 12.40, 17.52), 13.20, false },
		{ TEXT("kestrel_v7"),   TEXT("Kestrel"),   FVector(10.12, -3.80,  1.52),  1.65, true  },
		{ TEXT("sovereign_v7"), TEXT("Sovereign"), FVector(19.24,  5.60,  4.62),  3.40, true  },
		{ TEXT("nightjar_v7"),  TEXT("Nightjar"),  FVector(10.79,  0.00,  1.60),  1.75, true  },
		{ TEXT("foundry_v7"),   TEXT("Foundry"),   FVector(20.74, -3.20,  5.52),  3.80, true  },
	};

	for (const FV7CameraAndDatumExpectation& Check : V7LiveChecks)
	{
		const FString ShipId(Check.ShipId);
		const FString Title(Check.Title);
		Ship->SetClass(ShipId);
		const FSpaceShipClass& Kind = Ship->Class();
		TestEqual(FString::Printf(TEXT("%s active class id"), *ShipId), Kind.Id, ShipId);

		// A. Live First-Person Cockpit Camera Alignment (`ASpaceShip::Eye` == exact `pilot_eye` * 100 cm!)
		UCameraComponent* CockpitCam = Ship->FindComponentByClass<UCameraComponent>();
		TestNotNull(FString::Printf(TEXT("%s has active UCameraComponent cockpit Eye"), *ShipId), CockpitCam);
		if (CockpitCam)
		{
			const FVector EyeRelCm = CockpitCam->GetRelativeLocation();
			const FVector ExpectedEyeCm = Check.ExpectedEyeM * 100.0;
			TestTrue(FString::Printf(TEXT("%s EyeM matches pilot_eye within < 1.0 cm (actual %s vs %s)"),
					*ShipId, *Kind.EyeM.ToString(), *Check.ExpectedEyeM.ToString()),
				FVector::Dist(Kind.EyeM, Check.ExpectedEyeM) < 0.01);
			TestTrue(FString::Printf(TEXT("%s live Eye camera relative location == pilot_eye*100 within < 0.5 cm (err=%.3f cm)"),
					*ShipId, FVector::Dist(EyeRelCm, ExpectedEyeCm)),
				FVector::Dist(EyeRelCm, ExpectedEyeCm) < 0.5);
			TestTrue(FString::Printf(TEXT("%s Eye camera points straight forward +X (rot=%s)"),
					*ShipId, *CockpitCam->GetRelativeRotation().ToString()),
				CockpitCam->GetRelativeRotation().Equals(FRotator::ZeroRotator, 0.1));
			const double SeatedEyeAboveSeatM = Kind.EyeM.Z - Kind.SeatM.Z;
			TestTrue(FString::Printf(TEXT("%s seated eye height above seat in [1.0, 1.7] m (actual %.2f m)"),
					*ShipId, SeatedEyeAboveSeatM),
				SeatedEyeAboveSeatM >= 1.0 && SeatedEyeAboveSeatM <= 1.7);
		}

		// B. Hull orientation (+X forward, 0 deg yaw) & V7 visual + _c.glb collision StaticMesh asset loading
		UStaticMeshComponent* HullComp = nullptr;
		TArray<UStaticMeshComponent*> MeshComps;
		Ship->GetComponents<UStaticMeshComponent>(MeshComps);
		for (UStaticMeshComponent* Comp : MeshComps)
		{
			if (Comp && Comp->GetFName() == TEXT("Hull"))
			{
				HullComp = Comp;
				break;
			}
		}
		TestNotNull(FString::Printf(TEXT("%s has Hull StaticMeshComponent"), *ShipId), HullComp);
		if (HullComp)
		{
			TestTrue(FString::Printf(TEXT("%s V7 Hull aligned +X forward (0 deg yaw, actual %s)"),
					*ShipId, *HullComp->GetRelativeRotation().ToString()),
				HullComp->GetRelativeRotation().Equals(FRotator::ZeroRotator, 0.1));
		}

		const FString VisPkg = FString::Printf(TEXT("/Game/Art/Ships/V7/%s/SM_%s"), *Title, *ShipId);
		const FString SplitVisPkg = FString::Printf(TEXT("/Game/Art/Ships/V7/%s/SM_%s_hull_static"), *Title, *ShipId);
		const FString ColPkg = FString::Printf(TEXT("/Game/Art/Ships/V7/%s/SM_%s_c"), *Title, *ShipId);
		if (FPackageName::DoesPackageExist(VisPkg) || FPackageName::DoesPackageExist(SplitVisPkg))
		{
			const FString ResolvedPath = Ship->ResolvedHullMeshPath();
			TestTrue(FString::Printf(TEXT("%s ResolvedHullMeshPath resolves to V7 visual or split static hull (%s)"), *ShipId, *ResolvedPath),
				ResolvedPath == VisPkg || ResolvedPath == SplitVisPkg);
			if (HullComp)
			{
				UStaticMesh* VisMesh = HullComp->GetStaticMesh();
				TestNotNull(FString::Printf(TEXT("%s Hull loaded V7 UStaticMesh"), *ShipId), VisMesh);
				if (VisMesh)
				{
					UBodySetup* Body = VisMesh->GetBodySetup();
					TestNotNull(FString::Printf(TEXT("%s visual mesh has valid UBodySetup"), *ShipId), Body);
					if (Body)
					{
						TestTrue(FString::Printf(TEXT("%s visual mesh uses complex-as-simple walkable collision"), *ShipId),
							Body->CollisionTraceFlag == CTF_UseComplexAsSimple);
					}
				}
			}
			TestTrue(FString::Printf(TEXT("%s paired _c.glb collision StaticMesh package exists (%s)"), *ShipId, *ColPkg),
				FPackageName::DoesPackageExist(ColPkg));
			if (FPackageName::DoesPackageExist(ColPkg))
			{
				const FString ColObj = FString::Printf(TEXT("%s.SM_%s_c"), *ColPkg, *ShipId);
				UStaticMesh* ColMesh = LoadObject<UStaticMesh>(nullptr, *ColObj);
				TestNotNull(FString::Printf(TEXT("%s loaded _c.glb collision UStaticMesh (%s)"), *ShipId, *ColObj), ColMesh);
				if (ColMesh)
				{
					TestNotNull(FString::Printf(TEXT("%s _c.glb collision mesh has valid UBodySetup"), *ShipId),
						ColMesh->GetBodySetup());
				}
			}
		}

		// C. Landing-Gear Ground Touchdown Datum & Boarding Ramp Grounding
		TestTrue(FString::Printf(TEXT("%s GearM matches datum %.2f m (actual %.2f m)"),
				*ShipId, Check.ExpectedGearM, Kind.GearM),
			FMath::Abs(Kind.GearM - Check.ExpectedGearM) < 0.05);
		TestTrue(FString::Printf(TEXT("%s StandM() == GearM for static V7 gear (%.2f vs %.2f)"),
				*ShipId, Ship->StandM(), Kind.GearM),
			FMath::Abs(Ship->StandM() - Kind.GearM) < 0.01);
		const double HullBottomZ = Kind.HullMiddleM.Z - Kind.HullHalfM.Z;
		TestTrue(FString::Printf(TEXT("%s hull bottom Z (%.2f m) grounded within 0.35 m of -GearM (%.2f m)"),
				*ShipId, HullBottomZ, -Kind.GearM),
			FMath::Abs(HullBottomZ + Kind.GearM) <= 0.35);
		if (Check.bHasBoardPoint)
		{
			TestTrue(FString::Printf(TEXT("%s boarding/ramp foot Z (%.2f m) touches ground -GearM (%.2f m)"),
					*ShipId, Kind.BoardM.Z, -Kind.GearM),
				FMath::Abs(Kind.BoardM.Z + Kind.GearM) < 0.05);
		}
	}

	// 3. Verify V7 static-gear landing lamps activate cleanly (including after PlaceInFlight)
	Ship->SetClass(TEXT("wyvern_v7"));
	Ship->SnapParts(0.0, 0.0);
	Ship->SetLights(2);
	{
		TArray<USpotLightComponent*> SpotLamps;
		Ship->GetComponents<USpotLightComponent>(SpotLamps);
		TestTrue(TEXT("Wyvern V7 spawns >= 1 landing spotlight"), SpotLamps.Num() >= 1);
		bool bAnyLampVisible = false;
		for (const USpotLightComponent* Lamp : SpotLamps)
		{
			if (Lamp && Lamp->IsVisible())
			{
				bAnyLampVisible = true;
			}
		}
		TestTrue(TEXT("Wyvern V7 static-gear landing lamps illuminate when SetLights(2) is active"), bAnyLampVisible);
	}

	// 4. Verify live physicalized Foundry V7 multi-deck elevator (`foundry_main_lift`: Deck 0 0.0m -> Deck 1 4.2m)
	Ship->SetClass(TEXT("foundry_v7"));
	TestEqual(TEXT("Foundry V7 active class id"), Ship->Class().Id, FString(TEXT("foundry_v7")));
	TestTrue(TEXT("Foundry V7 spawned canonical physicalized multi-deck elevator"),
		Ship->ShipElevators().Num() >= 1);
	if (Ship->ShipElevators().Num() >= 1)
	{
		const ASpaceShip::FShipElevatorRuntime& Elev = Ship->ShipElevators()[0];
		TestEqual(TEXT("Foundry V7 elevator shaft_id == foundry_main_lift"), Elev.ShaftId, FString(TEXT("foundry_main_lift")));
		TestFalse(TEXT("Foundry V7 elevator marked non-synthetic"), Elev.bSynthetic);
		TestEqual(TEXT("Foundry V7 elevator has 2 deck stops"), Elev.Stops.Num(), 2);
		TestTrue(TEXT("Foundry V7 lift rises Deck 0 -> Deck 1"), Ship->ActivateShipElevator(0, 1));
		for (int32 Step = 0; Step < 200 && Elev.bMoving; ++Step)
		{
			Ship->StepShipElevators(0.05f);
		}
		TestFalse(TEXT("Foundry V7 lift finishes Deck 0 -> Deck 1 rise"), Elev.bMoving);
		TestTrue(TEXT("Foundry V7 lift arrives at 4.2m within < 1.0 cm"),
			FMath::Abs(Elev.CurrentZLocalCm - 420.0) < 1.0);
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceShipSystemsAndKinematicsTest, "SpaceGame.Ship.SystemsAndKinematics",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceShipSystemsAndKinematicsTest::RunTest(const FString& Parameters)
{
	SpaceShips::LoadBuilt();

	// =========================================================================
	// 1. SpaceElevatorKinematics: C^2 Jerk-Limited S-Curve & 6-Phase Clutch FSM
	// =========================================================================
	{
		const SpaceElevatorKinematics::FProfileParams CruiseProf = SpaceElevatorKinematics::ComputeSCurveProfile(1200.0, 320.0);
		TestTrue(TEXT("S-curve cruise profile has positive travel duration"), CruiseProf.TravelDurationSec > 1.0);
		TestTrue(TEXT("S-curve cruise profile reaches cruise phase for 12m shaft"), CruiseProf.bReachesCruise);
		TestTrue(TEXT("S-curve distance(0) == 0"), FMath::IsNearlyZero(SpaceElevatorKinematics::EvaluateSCurveDistanceCm(CruiseProf, 0.0), 1.0e-6));
		TestTrue(TEXT("S-curve distance(T) == 1200 cm"), FMath::IsNearlyEqual(SpaceElevatorKinematics::EvaluateSCurveDistanceCm(CruiseProf, CruiseProf.TravelDurationSec), 1200.0, 1.0e-3));
		TestTrue(TEXT("S-curve velocity(0) == 0"), FMath::IsNearlyZero(SpaceElevatorKinematics::EvaluateSCurveVelocityCmPerSec(CruiseProf, 0.0), 1.0e-6));
		TestTrue(TEXT("S-curve velocity(T) == 0"), FMath::IsNearlyZero(SpaceElevatorKinematics::EvaluateSCurveVelocityCmPerSec(CruiseProf, CruiseProf.TravelDurationSec), 1.0e-6));
		TestTrue(TEXT("S-curve C^2 accel(0) == 0"), FMath::IsNearlyZero(SpaceElevatorKinematics::EvaluateSCurveAccelCmPerSec2(CruiseProf, 0.0), 1.0e-6));
		TestTrue(TEXT("S-curve C^2 accel(T) == 0"), FMath::IsNearlyZero(SpaceElevatorKinematics::EvaluateSCurveAccelCmPerSec2(CruiseProf, CruiseProf.TravelDurationSec), 1.0e-6));

		bool bSCurveMonotonic = true;
		double PeakSpeed = 0.0;
		double PrevDist = -1.0;
		for (int32 Sample = 0; Sample <= 100; ++Sample)
		{
			const double T = CruiseProf.TravelDurationSec * (static_cast<double>(Sample) / 100.0);
			const double Dist = SpaceElevatorKinematics::EvaluateSCurveDistanceCm(CruiseProf, T);
			const double Vel = SpaceElevatorKinematics::EvaluateSCurveVelocityCmPerSec(CruiseProf, T);
			if (Dist < PrevDist - 1.0e-6 || !FMath::IsFinite(Dist) || !FMath::IsFinite(Vel))
			{
				bSCurveMonotonic = false;
			}
			PeakSpeed = FMath::Max(PeakSpeed, Vel);
			PrevDist = Dist;
		}
		TestTrue(TEXT("S-curve 12m distance profile is strictly monotonic and finite"), bSCurveMonotonic);
		TestTrue(TEXT("S-curve peak speed respects 320 cm/s cap"), PeakSpeed <= 320.0 + 1.0e-3 && PeakSpeed >= 315.0);

		const SpaceElevatorKinematics::FProfileParams ShortProf = SpaceElevatorKinematics::ComputeSCurveProfile(180.0, 320.0);
		TestFalse(TEXT("S-curve short 1.8m profile uses triangular C^2 ramp"), ShortProf.bReachesCruise);
		TestTrue(TEXT("S-curve short profile lands exactly at 180 cm"),
			FMath::IsNearlyEqual(SpaceElevatorKinematics::EvaluateSCurveDistanceCm(ShortProf, ShortProf.TravelDurationSec), 180.0, 1.0e-3));

		// Mechanical door clutch lead/lag (80 ms outer lead on close, 60 ms inner lead on open)
		const SpaceElevatorKinematics::FFsmConfig Cfg;
		double CloseInner = 0.0;
		double CloseOuter = 0.0;
		SpaceElevatorKinematics::EvaluateDoorClutchAlphas(ESpaceElevatorPhase::DoorsClosing, 0.25, Cfg, CloseInner, CloseOuter);
		TestTrue(TEXT("80 ms clutch lead: outer door leads closing ahead of inner cab door"), CloseOuter < CloseInner);

		double OpenInner = 0.0;
		double OpenOuter = 0.0;
		SpaceElevatorKinematics::EvaluateDoorClutchAlphas(ESpaceElevatorPhase::DoorsOpening, 0.25, Cfg, OpenInner, OpenOuter);
		TestTrue(TEXT("60 ms clutch lead: inner cab door leads opening ahead of outer shaft door"), OpenInner > OpenOuter);

		// Damped arrive-settle visual offset bounds
		TestTrue(TEXT("Arrive settle offset == 0 at start"), FMath::IsNearlyZero(SpaceElevatorKinematics::EvaluateArriveSettleOffsetCm(0.0, Cfg.ArriveSettleSec, 1.0), 1.0e-6));
		TestTrue(TEXT("Arrive settle offset == 0 at end"), FMath::IsNearlyZero(SpaceElevatorKinematics::EvaluateArriveSettleOffsetCm(Cfg.ArriveSettleSec, Cfg.ArriveSettleSec, 1.0), 1.0e-6));
		TestTrue(TEXT("Arrive settle peak stays subtle <= 0.25 cm"),
			FMath::Abs(SpaceElevatorKinematics::EvaluateArriveSettleOffsetCm(Cfg.ArriveSettleSec * 0.25, Cfg.ArriveSettleSec, 1.0)) <= 0.25);

		// 6-phase FSM exact order & single-fire events
		SpaceElevatorKinematics::FFsmState Fsm;
		Fsm.ResetAt(0.0);
		Fsm.StartTrip(0.0, 420.0, 320.0);
		TArray<ESpaceElevatorPhase> SeenPhases;
		SeenPhases.Add(Fsm.Phase);
		int32 DepartLocks = 0;
		int32 Arrivals = 0;
		int32 DoorsOpens = 0;
		int32 Completes = 0;
		for (int32 Step = 0; Step < 400 && Fsm.IsActive(); ++Step)
		{
			const SpaceElevatorKinematics::FFsmStepResult Res = Fsm.Step(0.02, Cfg);
			if (SeenPhases.Last() != Fsm.Phase)
			{
				SeenPhases.Add(Fsm.Phase);
			}
			DepartLocks += Res.bDepartLocked ? 1 : 0;
			Arrivals += Res.bArrivedAtFloor ? 1 : 0;
			DoorsOpens += Res.bDoorsStartedOpening ? 1 : 0;
			Completes += Res.bCycleCompleted ? 1 : 0;
		}
		TestEqual(TEXT("6-phase FSM visits all 6 phases in exact order"), SeenPhases.Num(), 6);
		if (SeenPhases.Num() == 6)
		{
			TestEqual(TEXT("Phase[0] == DoorsClosing"), static_cast<uint8>(SeenPhases[0]), static_cast<uint8>(ESpaceElevatorPhase::DoorsClosing));
			TestEqual(TEXT("Phase[1] == DepartLock"), static_cast<uint8>(SeenPhases[1]), static_cast<uint8>(ESpaceElevatorPhase::DepartLock));
			TestEqual(TEXT("Phase[2] == Moving"), static_cast<uint8>(SeenPhases[2]), static_cast<uint8>(ESpaceElevatorPhase::Moving));
			TestEqual(TEXT("Phase[3] == ArriveSettle"), static_cast<uint8>(SeenPhases[3]), static_cast<uint8>(ESpaceElevatorPhase::ArriveSettle));
			TestEqual(TEXT("Phase[4] == DoorsOpening"), static_cast<uint8>(SeenPhases[4]), static_cast<uint8>(ESpaceElevatorPhase::DoorsOpening));
			TestEqual(TEXT("Phase[5] == IdleOpen"), static_cast<uint8>(SeenPhases[5]), static_cast<uint8>(ESpaceElevatorPhase::IdleOpen));
		}
		TestEqual(TEXT("FSM emits bDepartLocked exactly once"), DepartLocks, 1);
		TestEqual(TEXT("FSM emits bArrivedAtFloor exactly once"), Arrivals, 1);
		TestEqual(TEXT("FSM emits bDoorsStartedOpening exactly once"), DoorsOpens, 1);
		TestEqual(TEXT("FSM emits bCycleCompleted exactly once"), Completes, 1);
		TestTrue(TEXT("FSM lands cleanly at 420 cm"), FMath::IsNearlyEqual(Fsm.CurrentZCm, 420.0, 1.0e-3));

		// Anti-pinch safety reopen during DoorsClosing
		SpaceElevatorKinematics::FFsmState PinchFsm;
		PinchFsm.ResetAt(100.0);
		PinchFsm.StartTrip(100.0, 520.0, 320.0);
		PinchFsm.Step(0.20, Cfg);
		TestEqual(TEXT("Anti-pinch FSM starts in DoorsClosing"), static_cast<uint8>(PinchFsm.Phase), static_cast<uint8>(ESpaceElevatorPhase::DoorsClosing));
		TestTrue(TEXT("TriggerAntiPinchReopen succeeds during DoorsClosing"), PinchFsm.TriggerAntiPinchReopen(Cfg));
		TestEqual(TEXT("Anti-pinch transitions to DoorsOpening"), static_cast<uint8>(PinchFsm.Phase), static_cast<uint8>(ESpaceElevatorPhase::DoorsOpening));
		for (int32 Step = 0; Step < 100 && PinchFsm.IsActive(); ++Step)
		{
			PinchFsm.Step(0.02, Cfg);
		}
		TestEqual(TEXT("Anti-pinch settles back to IdleOpen at departure floor"), static_cast<uint8>(PinchFsm.Phase), static_cast<uint8>(ESpaceElevatorPhase::IdleOpen));
		TestTrue(TEXT("Anti-pinch keeps cab parked at 100 cm"), FMath::IsNearlyEqual(PinchFsm.CurrentZCm, 100.0, 1.0e-3));
	}

	// =========================================================================
	// 2. SpaceMechAudio: Procedural 44.1 kHz PCM Cache & <= 250 KB Budget
	// =========================================================================
	{
		SpaceMechAudio::EnsureInitialized();
		SpaceMechAudio::ResetTelemetryCounters();
		const int32 TotalPcmBytes = SpaceMechAudio::TotalCachedPcmBytes();
		TestTrue(FString::Printf(TEXT("SpaceMechAudio cached PCM (%d bytes) > 0 and <= 250 KB budget (%d bytes)"),
				TotalPcmBytes, SpaceMechAudio::MaxMemoryBudgetBytes),
			TotalPcmBytes > 0 && TotalPcmBytes <= SpaceMechAudio::MaxMemoryBudgetBytes);

		const int32 CueCount = static_cast<int32>(ESpaceMechSound::Count);
		TestEqual(TEXT("SpaceMechAudio synthesizes all 13 mechanical cues"), CueCount, 13);
		for (int32 Idx = 0; Idx < CueCount; ++Idx)
		{
			const ESpaceMechSound Cue = static_cast<ESpaceMechSound>(Idx);
			const TArray<uint8>& Buf = SpaceMechAudio::CachedPcmBuffer(Cue);
			TestTrue(FString::Printf(TEXT("Cue %d has non-empty even-sized 16-bit PCM buffer (%d bytes)"), Idx, Buf.Num()),
				Buf.Num() >= 2000 && (Buf.Num() % 2) == 0);
			TestTrue(FString::Printf(TEXT("Cue %d has positive duration"), Idx), SpaceMechAudio::CueDurationSec(Cue) > 0.05f);
			int32 PeakAbs = 0;
			for (int32 ByteIdx = 0; ByteIdx + 1 < Buf.Num(); ByteIdx += 2)
			{
				const int16 SampleVal = static_cast<int16>(static_cast<uint16>(Buf[ByteIdx]) | (static_cast<uint16>(Buf[ByteIdx + 1]) << 8));
				PeakAbs = FMath::Max(PeakAbs, FMath::Abs(static_cast<int32>(SampleVal)));
			}
			TestTrue(FString::Printf(TEXT("Cue %d has non-zero audio energy (peak=%d)"), Idx, PeakAbs), PeakAbs > 100);
		}
	}

	// =========================================================================
	// 3. ASpaceShip Track S-FULL Controls, Seam A Telemetry, 4-Ch Lights & Heat
	// =========================================================================
	FScopedShipV6TestWorld TestWorld;
	if (!TestWorld.World)
	{
		return false;
	}
	ASpaceShip* Ship = TestWorld.SpawnShip(FTransform(FRotator::ZeroRotator, FVector(12000.0, -4000.0, 800.0)));
	TestNotNull(TEXT("Spawned ASpaceShip for Track S-FULL & A1 kinematics verification"), Ship);
	if (!Ship)
	{
		return false;
	}
	Ship->SetClass(TEXT("wyvern_v7"));
	SpaceMechAudio::ResetTelemetryCounters();

	// 3A. Main Power Plant & Engine Breakers + Boot/Spool Sweeps
	Ship->SetPowerPlantOnline(false);
	TestFalse(TEXT("PowerPlant breaker shuts down main power"), Ship->IsPowerPlantOnline());
	TestFalse(TEXT("PowerPlant shutdown cascades engines offline"), Ship->IsEnginesOnline());
	TestTrue(TEXT("PowerShare() drops to 0 when PowerPlant offline"), Ship->Machinery().PowerShare() <= 1.0e-6);
	TestTrue(TEXT("EnginePower() drops to 0 when PowerPlant offline"), Ship->EnginePower() <= 1.0e-6);
	TestFalse(TEXT("CruiseBlocked reports power offline"), Ship->CruiseBlocked().IsEmpty());
	TestEqual(TEXT("PowerShutdown cue recorded on power down"), SpaceMechAudio::PlayedCueCount(ESpaceMechSound::PowerShutdown), 1);

	Ship->SetEnginesOnline(true);
	TestFalse(TEXT("SetEnginesOnline(true) refused while PowerPlant offline"), Ship->IsEnginesOnline());

	Ship->SetPowerPlantOnline(true);
	TestTrue(TEXT("PowerPlant breaker starts boot sweep"), Ship->IsPowerPlantOnline());
	TestTrue(TEXT("PowerBootProgress starts at 0.0"), Ship->PowerBootProgress() < 0.05);
	TestEqual(TEXT("PowerBootChime recorded on power boot"), SpaceMechAudio::PlayedCueCount(ESpaceMechSound::PowerBootChime), 1);
	for (int32 TickIdx = 0; TickIdx < 10; ++TickIdx)
	{
		Ship->Tick(0.25f);
	}
	TestTrue(TEXT("PowerBootProgress reaches 1.0 after 2.5s (> 1.8s sweep)"), Ship->PowerBootProgress() >= 0.99);
	TestTrue(TEXT("PowerShare() restored > 0.9 after power boot"), Ship->Machinery().PowerShare() > 0.9);

	Ship->SetEnginesOnline(true);
	TestTrue(TEXT("SetEnginesOnline(true) succeeds with PowerPlant online"), Ship->IsEnginesOnline());
	for (int32 TickIdx = 0; TickIdx < 8; ++TickIdx)
	{
		Ship->Tick(0.25f);
	}
	TestTrue(TEXT("EngineSpoolProgress reaches 1.0 after 2.0s (> 1.5s spool)"), Ship->EngineSpoolProgress() >= 0.99);
	TestTrue(TEXT("EnginePower() restored > 0.8 after spool"), Ship->EnginePower() > 0.8);

	// 3B. Power Triangle Pip Normalization (clamped 0..4, sum == 6)
	Ship->SetPowerTriangle(4, 4, 4);
	TestEqual(TEXT("PowerTriangle(4,4,4) normalizes sum to 6"), Ship->Pips(0) + Ship->Pips(1) + Ship->Pips(2), 6);
	Ship->SetPowerTriangle(0, 0, 0);
	TestEqual(TEXT("PowerTriangle(0,0,0) normalizes sum to 6"), Ship->Pips(0) + Ship->Pips(1) + Ship->Pips(2), 6);
	Ship->SetPowerTriangle(4, 1, 1);
	TestEqual(TEXT("PowerTriangle(4,1,1) sets Engines == 4"), Ship->Pips(0), 4);
	TestEqual(TEXT("PowerTriangle(4,1,1) sets Weapons == 1"), Ship->Pips(1), 1);
	TestEqual(TEXT("PowerTriangle(4,1,1) sets Shields == 1"), Ship->Pips(2), 1);

	// 3C. 4-Quadrant ShieldFace[4] Boost, Equalize & Directional TakeHit()
	Ship->BoostShieldFace(-1);
	Ship->BoostShieldFace(0);
	TestTrue(TEXT("BoostShieldFace(0) raises Fore shield above Aft"), Ship->ShieldFaceLevel(0) > Ship->ShieldFaceLevel(1));
	Ship->BoostShieldFace(-1);
	TestTrue(TEXT("BoostShieldFace(-1) equalizes all 4 shield faces"),
		FMath::Abs(Ship->ShieldFaceLevel(0) - Ship->ShieldFaceLevel(1)) < 1.0e-3
		&& FMath::Abs(Ship->ShieldFaceLevel(2) - Ship->ShieldFaceLevel(3)) < 1.0e-3);

	const double ShieldHitDmg = FMath::Max(10.0, Ship->ShieldPoints() * 0.18);
	Ship->TakeHit(ShieldHitDmg, Ship->FromShipM(FVector(12.0, 0.0, 0.0)), nullptr);
	TestTrue(TEXT("Forward TakeHit drains Fore face while Aft stays intact"),
		Ship->ShieldFaceLevel(0) < Ship->ShieldFaceLevel(1) - 0.05f);
	TestTrue(TEXT("Fore shield soaks hit with hull at 1.0"), Ship->HullLevel() >= 0.999);

	Ship->TakeHit(ShieldHitDmg, Ship->FromShipM(FVector(0.0, -8.0, 0.0)), nullptr);
	TestTrue(TEXT("Port TakeHit drains Port face while Stbd stays intact"),
		Ship->ShieldFaceLevel(2) < Ship->ShieldFaceLevel(3) - 0.05f);

	Ship->SetShieldsOnline(false);
	TestFalse(TEXT("Shields breaker turns shields offline"), Ship->IsShieldsOnline());
	TestTrue(TEXT("Shield() drops to 0 when shields offline"), Ship->Shield() <= 1.0e-4);
	Ship->SetShieldsOnline(true);
	TestTrue(TEXT("Shields breaker brings shields back online"), Ship->IsShieldsOnline());

	// 3D. Unified Core Heat & Emergency Radiator Vent
	Ship->TriggerEmergencyHeatVent();
	TestTrue(TEXT("TriggerEmergencyHeatVent activates 2.5s radiator vent"), Ship->IsVentingHeat());
	for (int32 TickIdx = 0; TickIdx < 6; ++TickIdx)
	{
		Ship->Tick(0.5f);
	}
	TestFalse(TEXT("Radiator vent finishes cleanly after 3.0s"), Ship->IsVentingHeat());
	TestTrue(TEXT("CoreHeat stays cool after vent"), Ship->CoreHeat() <= 0.1);

	// 3E. 4-Channel Lighting & Forward Searchlight (180,000 cd / 180 m)
	Ship->SetLights(0);
	TestTrue(TEXT("SetLights(0) sets running dark"), Ship->IsDark());
	TestFalse(TEXT("SetLights(0) disables ForwardBeam"), Ship->ForwardBeamOn());
	TestFalse(TEXT("SetLights(0) disables LandingLamps"), Ship->LandingLampsOn());

	Ship->SetLights(2);
	TestTrue(TEXT("SetLights(2) enables ForwardBeam"), Ship->ForwardBeamOn());
	TestTrue(TEXT("SetLights(2) enables LandingLamps"), Ship->LandingLampsOn());
	USpotLightComponent* BeamSpot = Ship->ForwardBeamSpotLight();
	TestNotNull(TEXT("ASpaceShip builds dedicated ForwardBeamSpotLight"), BeamSpot);
	if (BeamSpot)
	{
		TestTrue(TEXT("ForwardBeamSpotLight visible at mode 2"), BeamSpot->IsVisible());
		TestTrue(FString::Printf(TEXT("ForwardBeamSpotLight intensity >= 170k cd (actual %.0f)"), BeamSpot->Intensity),
			BeamSpot->Intensity >= 170000.f);
		TestTrue(FString::Printf(TEXT("ForwardBeamSpotLight range >= 175m (actual %.0f cm)"), BeamSpot->AttenuationRadius),
			BeamSpot->AttenuationRadius >= 17500.f);
	}
	Ship->SetLights(3);
	if (BeamSpot)
	{
		TestTrue(FString::Printf(TEXT("SetLights(3) high-beam intensity >= 230k cd (actual %.0f)"), BeamSpot->Intensity),
			BeamSpot->Intensity >= 230000.f);
	}
	Ship->SetLightChannel(ASpaceShip::ELightChannel::Cabin, 2);
	TestEqual(TEXT("SetLightChannel(Cabin, 2) sets Tactical Red mode"), Ship->CabinLightMode(), 2);
	Ship->SetLightChannel(ASpaceShip::ELightChannel::ForwardBeam, 0);
	TestFalse(TEXT("SetLightChannel(ForwardBeam, 0) turns off forward searchlight"), Ship->ForwardBeamOn());

	// 3F. Seam A Telemetry (BuildMfdTelemetry + FillMfdTelemetry<>)
	Ship->SetDoorsLocked(true);
	TestTrue(TEXT("SetDoorsLocked(true) locks exterior doors"), Ship->AreDoorsLocked());
	struct FSeamATelemetryMirror
	{
		bool bPowerPlantOnline = false;
		bool bEnginesOnline = false;
		bool bShieldsOnline = false;
		bool bWeaponsOnline = false;
		bool bGearDown = false;
		bool bRampOpen = false;
		bool bDoorsLocked = false;
		int32 CabinLightMode = 0;
		bool bNavLightsOn = false;
		bool bGearFloodsOn = false;
		bool bForwardBeamOn = false;
		int32 PowerPips[3] = {0, 0, 0};
		float ShieldFaces[4] = {0.f, 0.f, 0.f, 0.f};
		float CoreHeat01 = 0.f;
		float GunHeat01 = 0.f;
		float JumpFuel01 = 0.f;
		float JumpCharge01 = 0.f;
		float SpeedMps = 0.f;
		float AltitudeM = 0.f;
	};
	FSeamATelemetryMirror Mirror;
	Ship->FillMfdTelemetry(Mirror);
	TestTrue(TEXT("Seam A mirror bPowerPlantOnline == true"), Mirror.bPowerPlantOnline);
	TestTrue(TEXT("Seam A mirror bEnginesOnline == true"), Mirror.bEnginesOnline);
	TestTrue(TEXT("Seam A mirror bDoorsLocked == true"), Mirror.bDoorsLocked);
	TestEqual(TEXT("Seam A mirror CabinLightMode == 2 (Tactical Red)"), Mirror.CabinLightMode, 2);
	TestEqual(TEXT("Seam A mirror PowerPips[0] == 4"), Mirror.PowerPips[0], 4);
	TestFalse(TEXT("Seam A mirror bForwardBeamOn == false"), Mirror.bForwardBeamOn);
	TestEqual(TEXT("Unseated ship SeatTransitionPhase == None"), static_cast<uint8>(Ship->SeatTransitionPhase()), static_cast<uint8>(ASpaceShip::EShipSeatPhase::None));

	// =========================================================================
	// 4. Active V7 Turret Bay Synthesis (16/16) & Null-Battle Firing + Recoil
	// =========================================================================
	struct FV7TurretExpectation
	{
		const TCHAR* ShipId;
		int32 ExpectedTurrets;
	};
	const FV7TurretExpectation V7TurretChecks[] = {
		{TEXT("wyvern_v7"),    1},
		{TEXT("shrike_v7"),    0},
		{TEXT("halcyon_v7"),   2},
		{TEXT("bastion_v7"),   7},
		{TEXT("kestrel_v7"),   1},
		{TEXT("sovereign_v7"), 2},
		{TEXT("nightjar_v7"),  1},
		{TEXT("foundry_v7"),   2},
	};
	int32 TotalSynthesizedTurrets = 0;
	for (const FV7TurretExpectation& Check : V7TurretChecks)
	{
		Ship->SetClass(Check.ShipId);
		const FSpaceShipClass& Kind = Ship->Class();
		int32 TurretBayCount = 0;
		for (const FSpaceBaySpec& Spec : Kind.Bays)
		{
			if (Spec.Kind == ESpaceBay::Turret)
			{
				++TurretBayCount;
			}
		}
		TestEqual(FString::Printf(TEXT("%s parsed %d turret specs"), Check.ShipId, Check.ExpectedTurrets),
			Kind.Turrets.Num(), Check.ExpectedTurrets);
		TestEqual(FString::Printf(TEXT("%s auto-synthesized %d ESpaceBay::Turret bays"), Check.ShipId, Check.ExpectedTurrets),
			TurretBayCount, Check.ExpectedTurrets);
		TestEqual(FString::Printf(TEXT("%s spawned %d active turret mounts"), Check.ShipId, Check.ExpectedTurrets),
			Ship->ActiveTurretMountCount(), Check.ExpectedTurrets);
		TotalSynthesizedTurrets += TurretBayCount;
	}
	TestEqual(TEXT("All 16 / 16 V7 fleet turrets wired as live ESpaceBay::Turret mounts"), TotalSynthesizedTurrets, 16);

	// Free-flight null-Battle turret manual firing + critically damped recoil spring + weapons breaker interlock
	Ship->SetClass(TEXT("wyvern_v7"));
	TestNull(TEXT("Test ship has Battle == nullptr (free-flight safe)"), Ship->Fight());
	SpaceMechAudio::ResetTelemetryCounters();
	const int32 ShotsBefore = Ship->ShotsFired();
	TestTrue(TEXT("FireTurretManualShot(0) fires safely even with Battle == nullptr"), Ship->FireTurretManualShot(0));
	TestEqual(TEXT("ShotsFired incremented after manual turret shot"), Ship->ShotsFired(), ShotsBefore + 1);
	TestTrue(TEXT("Turret recoil spring kicks back > 0.01 m immediately"), Ship->TurretRecoilOffsetM(0) > 0.01);
	TestEqual(TEXT("TurretBreechFire cue fired on turret shot"), SpaceMechAudio::PlayedCueCount(ESpaceMechSound::TurretBreechFire), 1);
	for (int32 TickIdx = 0; TickIdx < 12; ++TickIdx)
	{
		Ship->Tick(0.1f);
	}
	TestTrue(FString::Printf(TEXT("Turret recoil damps smoothly back to rest (actual %.4f m)"), Ship->TurretRecoilOffsetM(0)),
		Ship->TurretRecoilOffsetM(0) < 0.01);

	Ship->SetWeaponsOnline(false);
	TestFalse(TEXT("FireTurretManualShot(0) blocked when Weapons breaker offline"), Ship->FireTurretManualShot(0));

	// Telescoping V7 stowed-ramp flush-seal invariant: all 5 walk-in ramp ships stay 1:1 when lowered (Drive=1.0)
	// and telescope flush inside their stern openings when stowed (Drive=0.0) with hinge pinned & zero roof protrusion!
	struct FV7StowedRampCheck
	{
		const TCHAR* ShipId;
		const TCHAR* RampPart;
		FVector BuiltTipM;
		double MaxStowedRoofM;
	};
	const FV7StowedRampCheck StowedRampChecks[] = {
		{TEXT("wyvern_v7"),    TEXT("ramp_main"),         FVector(-11.35, 0.0, -1.45), 2.75},
		{TEXT("nightjar_v7"),  TEXT("ventral_drop_ramp"), FVector(-15.72, 0.0, -1.87), 3.10},
		{TEXT("halcyon_v7"),   TEXT("stern_ramp"),        FVector(-22.60, 0.0, -2.85), 4.00},
		{TEXT("sovereign_v7"), TEXT("ramp_salvage"),      FVector(-21.69, 0.0, -3.39), 6.00},
		{TEXT("foundry_v7"),   TEXT("aft_cargo_ramp"),    FVector(-30.75, 0.0, -3.96), 4.50},
	};
	for (const FV7StowedRampCheck& RampCheck : StowedRampChecks)
	{
		Ship->SetClass(RampCheck.ShipId);
		const FSpaceShipClass& Kind = Ship->Class();
		const int32 RampIdx = Kind.Parts.IndexOfByPredicate([&](const FSpacePartSpec& P) { return P.Name == RampCheck.RampPart; });
		if (TestTrue(FString::Printf(TEXT("%s has articulated ramp part %s"), RampCheck.ShipId, RampCheck.RampPart), RampIdx != INDEX_NONE))
		{
			const FSpacePartSpec& RampSpec = Kind.Parts[RampIdx];
			TestTrue(FString::Printf(TEXT("%s %s has telescoping StowScale.X < 0.85"), RampCheck.ShipId, RampCheck.RampPart),
				RampSpec.StowScale.X < 0.85 && FMath::IsNearlyEqual(RampSpec.StowScale.Y, 1.0, 0.001));
			const TArray<FTransform> OpenPoses = ASpaceShip::PartPoses(Kind, [](const FSpacePartSpec&) { return 1.0; });
			const TArray<FTransform> ShutPoses = ASpaceShip::PartPoses(Kind, [](const FSpacePartSpec&) { return 0.0; });
			TestTrue(FString::Printf(TEXT("%s lowered ramp stays 1:1 full scale"), RampCheck.ShipId),
				OpenPoses[RampIdx].GetScale3D().Equals(FVector::OneVector, 1.0e-3));
			const FVector HingeCm = (RampSpec.Turns.Num() > 0 ? RampSpec.Turns[0].PivotM : RampSpec.PivotM) * 100.0;
			const FVector StowedHingeCm = ShutPoses[RampIdx].TransformPosition(HingeCm);
			TestTrue(FString::Printf(TEXT("%s stowed ramp hinge stays pinned (err %.3f cm)"),
				RampCheck.ShipId, FVector::Dist(StowedHingeCm, HingeCm)),
				FVector::Dist(StowedHingeCm, HingeCm) < 0.5);
			const FVector StowedTipM = ShutPoses[RampIdx].TransformPosition(RampCheck.BuiltTipM * 100.0) / 100.0;
			TestTrue(FString::Printf(TEXT("%s stowed ramp tip seals cleanly inside roof (u=%.2fm <= %.2fm)"),
				RampCheck.ShipId, StowedTipM.Z, RampCheck.MaxStowedRoofM),
				StowedTipM.Z >= -0.20 && StowedTipM.Z <= RampCheck.MaxStowedRoofM);
		}
	}

	// Flying stealth fighter seal invariant: shrike_v7 PlaceInFlight() closes dorsal S1 service bay hatch ("service" -> 0.0)
	// while keeping its bubble canopy sealed flush ("canopy" -> 1.0).
	{
		Ship->SetClass(TEXT("shrike_v7"));
		Ship->PlaceInFlight(nullptr, FVector::ZeroVector, FVector::ForwardVector, FVector::UpVector);
		TestTrue(FString::Printf(TEXT("shrike_v7 PlaceInFlight closes dorsal service hatch to 0.0 (actual %.4f)"),
			Ship->Drive(TEXT("service"))),
			FMath::IsNearlyEqual(Ship->Drive(TEXT("service")), 0.0, 0.001));
		TestTrue(FString::Printf(TEXT("shrike_v7 PlaceInFlight keeps bubble canopy sealed at 1.0 (actual %.4f)"),
			Ship->Drive(TEXT("canopy"))),
			FMath::IsNearlyEqual(Ship->Drive(TEXT("canopy")), 1.0, 0.001));
	}

	return true;
}

#endif
