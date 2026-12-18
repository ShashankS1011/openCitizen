// Automation tests for Track E1 physicalized site elevators (ASpaceSite Track M4 elevators[] contract)
// and Track E2 physicalized V7 multi-deck ship elevators (Bastion V7, Foundry V7, Sovereign V7).
#if WITH_DEV_AUTOMATION_TESTS

#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Misc/AutomationTest.h"
#include "Misc/PackageName.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceShipSystems.h"
#include "SpaceSite.h"

namespace
{
	struct FScopedElevatorTestWorld
	{
		UWorld* World = nullptr;
		TArray<ASpaceSite*> SpawnedSites;
		TArray<ASpaceShip*> SpawnedShips;
		TArray<ASpaceCharacter*> SpawnedChars;

		FScopedElevatorTestWorld()
		{
			World = UWorld::CreateWorld(EWorldType::Game, false);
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

		ASpaceCharacter* SpawnCharacter(const FTransform& Transform = FTransform::Identity)
		{
			if (!World)
			{
				return nullptr;
			}
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			ASpaceCharacter* Char = World->SpawnActor<ASpaceCharacter>(ASpaceCharacter::StaticClass(), Transform, Params);
			if (Char)
			{
				SpawnedChars.Add(Char);
			}
			return Char;
		}

		~FScopedElevatorTestWorld()
		{
			for (ASpaceCharacter* Char : SpawnedChars)
			{
				if (IsValid(Char))
				{
					Char->Destroy();
				}
			}
			SpawnedChars.Reset();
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
			if (World)
			{
				World->RemoveFromRoot();
				World->DestroyWorld(false);
				World = nullptr;
			}
		}
	};
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceSiteElevatorsTest, "SpaceGame.Site.Elevators",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceSiteElevatorsTest::RunTest(const FString& Parameters)
{
	FScopedElevatorTestWorld TestWorld;
	TestNotNull(TEXT("Transient test world created"), TestWorld.World);
	if (!TestWorld.World)
	{
		return false;
	}

	// -------------------------------------------------------------------------
	// 1. Fort Halcyon (arden_loc_25.json): Military Control Tower (Z = 0 -> 4 -> 32 m)
	//    Spawned at a tilted planetary frame to verify site-local <-> world parity.
	// -------------------------------------------------------------------------
	const FTransform HalcyonFrame(FRotator(12.0, 35.0, -7.0), FVector(12000.0, -4500.0, 800.0));
	ASpaceSite* Halcyon = TestWorld.SpawnSite(HalcyonFrame);
	TestNotNull(TEXT("Spawn Fort Halcyon ASpaceSite"), Halcyon);
	if (!Halcyon)
	{
		return false;
	}

	TestTrue(TEXT("Build Fort Halcyon (arden_loc_25.json)"), Halcyon->Build(TEXT("arden_loc_25"), 0, TEXT("Fort Halcyon")));
	TestFalse(TEXT("Idle Fort Halcyon site starts with actor tick disabled (0.00 ms CPU)"), Halcyon->IsActorTickEnabled());
	TestTrue(FString::Printf(TEXT("Fort Halcyon parsed >= 2 elevators (actual %d)"), Halcyon->Elevators().Num()),
		Halcyon->Elevators().Num() >= 2);

	int32 TowerIdx = INDEX_NONE;
	int32 TopStopIdx = INDEX_NONE;
	double MaxStopZM = -1.0e9;
	for (int32 i = 0; i < Halcyon->Elevators().Num(); ++i)
	{
		const ASpaceSite::FElevatorRuntime& Elev = Halcyon->Elevators()[i];
		for (int32 s = 0; s < Elev.Stops.Num(); ++s)
		{
			if (Elev.Stops[s].ZLocalM > MaxStopZM)
			{
				MaxStopZM = Elev.Stops[s].ZLocalM;
				TowerIdx = i;
				TopStopIdx = s;
			}
		}
	}

	TestTrue(TEXT("Found Fort Halcyon Control Tower elevator"), TowerIdx != INDEX_NONE && TopStopIdx != INDEX_NONE);
	if (TowerIdx == INDEX_NONE || TopStopIdx == INDEX_NONE)
	{
		return false;
	}

	const ASpaceSite::FElevatorRuntime& Tower = Halcyon->Elevators()[TowerIdx];
	TestTrue(FString::Printf(TEXT("Control Tower has >= 2 stops (actual %d)"), Tower.Stops.Num()), Tower.Stops.Num() >= 2);
	TestTrue(FString::Printf(TEXT("Control Tower top stop reaches >= 28 m Z (actual %.1f m)"), Tower.Stops[TopStopIdx].ZLocalM),
		Tower.Stops[TopStopIdx].ZLocalM >= 28.0);
	TestEqual(TEXT("Control Tower starts at Floor 0"), Tower.CurrentStopIdx, 0);
	TestFalse(TEXT("Control Tower starts stationary"), Tower.bMoving);
	TestNotNull(TEXT("Control Tower spawns movable CabMesh component"), Tower.CabMesh.Get());
	TestEqual(TEXT("Control Tower starts in IdleOpen phase"),
		static_cast<int32>(Tower.Phase), static_cast<int32>(ASpaceSite::EElevatorPhase::IdleOpen));
	TestNotNull(TEXT("Control Tower spawns inner CabDoorL component"), Tower.CabDoorL.Get());
	TestNotNull(TEXT("Control Tower spawns inner CabDoorR component"), Tower.CabDoorR.Get());
	TestTrue(TEXT("Control Tower starts with inner cab doors open (>= 0.99)"), Tower.CabDoorOpenAlpha >= 0.99f);
	TestFalse(TEXT("Control Tower starts with open inner cab doors non-blocking"), Tower.bCabDoorsBlocking);
	for (int32 s = 0; s < Tower.Stops.Num(); ++s)
	{
		TestNotNull(FString::Printf(TEXT("Control Tower stop[%d] spawns OuterDoorL"), s), Tower.Stops[s].OuterDoorL.Get());
		TestNotNull(FString::Printf(TEXT("Control Tower stop[%d] spawns OuterDoorR"), s), Tower.Stops[s].OuterDoorR.Get());
		TestNotNull(FString::Printf(TEXT("Control Tower stop[%d] spawns TransomLed"), s), Tower.Stops[s].TransomLed.Get());
		if (s == 0)
		{
			TestTrue(TEXT("Docked Floor 0 outer shaft doors start open (>= 0.99)"), Tower.Stops[s].OuterDoorOpenAlpha >= 0.99f);
			TestFalse(TEXT("Docked Floor 0 outer shaft doors start non-blocking"), Tower.Stops[s].bOuterDoorsBlocking);
		}
		else
		{
			TestTrue(FString::Printf(TEXT("Absent stop[%d] outer shaft doors start sealed (0.0)"), s),
				Tower.Stops[s].OuterDoorOpenAlpha <= 0.01f);
			TestTrue(FString::Printf(TEXT("Absent stop[%d] outer shaft doors start BlockAll blocking"), s),
				Tower.Stops[s].bOuterDoorsBlocking);
		}
	}

	// Verify Fort Halcyon emits diegetic terminal mounts (ElevatorCab, ElevatorCall, PadTerminal).
	{
		int32 ElevCabMounts = 0;
		int32 ElevCallMounts = 0;
		int32 PadTermMounts = 0;
		for (const ASpaceSite::FSiteTerminalMount& Mount : Halcyon->TerminalMounts())
		{
			if (Mount.Kind == ASpaceSite::FSiteTerminalMount::EKind::ElevatorCab)
			{
				++ElevCabMounts;
			}
			else if (Mount.Kind == ASpaceSite::FSiteTerminalMount::EKind::ElevatorCall)
			{
				++ElevCallMounts;
			}
			else if (Mount.Kind == ASpaceSite::FSiteTerminalMount::EKind::PadTerminal)
			{
				++PadTermMounts;
			}
		}
		TestTrue(FString::Printf(TEXT("Fort Halcyon emits >= 2 ElevatorCab mounts (actual %d)"), ElevCabMounts), ElevCabMounts >= 2);
		TestTrue(FString::Printf(TEXT("Fort Halcyon emits >= 4 ElevatorCall mounts (actual %d)"), ElevCallMounts), ElevCallMounts >= 4);
		TestTrue(FString::Printf(TEXT("Fort Halcyon emits >= 1 PadTerminal mount (actual %d)"), PadTermMounts), PadTermMounts >= 1);
	}

	// Interaction detection: standing inside Floor 0 cab cycles to Floor 1.
	const FVector InsideFloor0World = HalcyonFrame.TransformPositionNoScale(
		FVector(Tower.CabOriginLocalCm.X, Tower.CabOriginLocalCm.Y, Tower.CurrentZLocalCm + 90.0));
	int32 FoundElev = INDEX_NONE;
	int32 FoundNext = INDEX_NONE;
	FString FoundPrompt;
	TestTrue(TEXT("FindNearbyElevator detects rider standing inside Floor 0 cab"),
		Halcyon->FindNearbyElevator(InsideFloor0World, FoundElev, FoundNext, FoundPrompt));
	TestEqual(TEXT("Nearby cab elevator index matches Control Tower"), FoundElev, TowerIdx);
	TestEqual(TEXT("Inside Floor 0 cab advances to Stop 1"), FoundNext, 1);
	TestTrue(FString::Printf(TEXT("Inside cab prompt names next floor (%s)"), *FoundPrompt),
		FoundPrompt.Contains(TEXT("ELEVATOR")));

	// Interaction detection: standing at top-floor call panel while cab is at Floor 0 summons cab to TopStopIdx.
	if (Tower.CallPanelLocalCm.IsValidIndex(TopStopIdx))
	{
		const FVector TopPanelWorld = HalcyonFrame.TransformPositionNoScale(
			Tower.CallPanelLocalCm[TopStopIdx] - FVector(0.0, 0.0, 48.0));
		int32 CallElev = INDEX_NONE;
		int32 CallNext = INDEX_NONE;
		FString CallPrompt;
		TestTrue(TEXT("FindNearbyElevator detects top-floor call panel"),
			Halcyon->FindNearbyElevator(TopPanelWorld, CallElev, CallNext, CallPrompt));
		TestEqual(TEXT("Top-floor call panel targets Control Tower"), CallElev, TowerIdx);
		TestEqual(TEXT("Top-floor call panel summons cab to top stop"), CallNext, TopStopIdx);
		TestTrue(FString::Printf(TEXT("Top-floor call prompt is a summon (%s)"), *CallPrompt),
			CallPrompt.Contains(TEXT("CALL")));
	}

	// Ride Floor 0 -> Top Stop (32 m) with deterministic 0.1 s steps.
	const double Floor0ZCm = Tower.Stops[0].ZLocalM * 100.0;
	const double TopZCm = Tower.Stops[TopStopIdx].ZLocalM * 100.0;
	TestTrue(TEXT("ActivateElevator starts Control Tower ascent to top stop"),
		Halcyon->ActivateElevator(TowerIdx, TopStopIdx));
	TestTrue(TEXT("Fort Halcyon enables actor tick while elevator is moving"), Halcyon->IsActorTickEnabled());

	bool bUpMonotonic = true;
	bool bUpMidTransit = false;
	bool bSawDoorsClosing = false;
	bool bSawDepartLock = false;
	bool bSawMovingPhase = false;
	bool bSawArriveSettle = false;
	bool bSawDoorsOpening = false;
	bool bCabNeverMovedWhileAnyDoorOpen = true;
	bool bAbsentStopsAlwaysSealed = true;
	double PrevZCm = Tower.CurrentZLocalCm;
	for (int32 Step = 0; Step < 300 && Tower.bMoving; ++Step)
	{
		Halcyon->StepElevators(0.1f);
		const double CurZCm = Tower.CurrentZLocalCm;
		const double AbsDz = FMath::Abs(CurZCm - PrevZCm);
		if (Tower.Phase == ASpaceSite::EElevatorPhase::DoorsClosing)
		{
			bSawDoorsClosing = true;
		}
		else if (Tower.Phase == ASpaceSite::EElevatorPhase::DepartLock)
		{
			bSawDepartLock = true;
		}
		else if (Tower.Phase == ASpaceSite::EElevatorPhase::Moving)
		{
			bSawMovingPhase = true;
		}
		else if (Tower.Phase == ASpaceSite::EElevatorPhase::ArriveSettle)
		{
			bSawArriveSettle = true;
		}
		else if (Tower.Phase == ASpaceSite::EElevatorPhase::DoorsOpening)
		{
			bSawDoorsOpening = true;
		}
		if (AbsDz > 1.0e-4)
		{
			if (Tower.CabDoorOpenAlpha > 0.01f || !Tower.bCabDoorsBlocking)
			{
				bCabNeverMovedWhileAnyDoorOpen = false;
			}
			for (int32 s = 0; s < Tower.Stops.Num(); ++s)
			{
				if (Tower.Stops[s].OuterDoorOpenAlpha > 0.01f || !Tower.Stops[s].bOuterDoorsBlocking)
				{
					bCabNeverMovedWhileAnyDoorOpen = false;
				}
			}
		}
		for (int32 s = 0; s < Tower.Stops.Num(); ++s)
		{
			const bool bAllowedOpenHere = (Tower.Phase == ASpaceSite::EElevatorPhase::DoorsClosing && s == 0)
				|| ((Tower.Phase == ASpaceSite::EElevatorPhase::DoorsOpening || Tower.Phase == ASpaceSite::EElevatorPhase::IdleOpen) && s == TopStopIdx);
			if (!bAllowedOpenHere && (Tower.Stops[s].OuterDoorOpenAlpha > 0.01f || !Tower.Stops[s].bOuterDoorsBlocking))
			{
				bAbsentStopsAlwaysSealed = false;
			}
		}
		if (CurZCm < PrevZCm - 1.0e-4)
		{
			bUpMonotonic = false;
		}
		if (CurZCm > Floor0ZCm + 50.0 && CurZCm < TopZCm - 50.0)
		{
			bUpMidTransit = true;
		}
		PrevZCm = CurZCm;
	}
	TestTrue(TEXT("Control Tower ascent has strictly monotonic Z progression"), bUpMonotonic);
	TestTrue(TEXT("Control Tower smoothly traverses intermediate Z heights"), bUpMidTransit);
	TestTrue(TEXT("Control Tower traversed 6-phase FSM (DoorsClosing/DepartLock/Moving/ArriveSettle/DoorsOpening)"),
		bSawDoorsClosing && bSawDepartLock && bSawMovingPhase && bSawArriveSettle && bSawDoorsOpening);
	TestTrue(TEXT("Safety interlock: cab NEVER moved while any inner or outer door was open"), bCabNeverMovedWhileAnyDoorOpen);
	TestTrue(TEXT("Safety interlock: outer shaft doors at ALL absent stops remained strictly sealed & blocking"), bAbsentStopsAlwaysSealed);
	TestFalse(TEXT("Control Tower finishes ascent within 30 s"), Tower.bMoving);
	TestEqual(TEXT("Control Tower CurrentStopIdx == TopStopIdx on arrival"), Tower.CurrentStopIdx, TopStopIdx);
	TestEqual(TEXT("Control Tower returns to IdleOpen on arrival"),
		static_cast<int32>(Tower.Phase), static_cast<int32>(ASpaceSite::EElevatorPhase::IdleOpen));
	TestTrue(TEXT("Control Tower inner cab doors open on arrival (>= 0.99)"), Tower.CabDoorOpenAlpha >= 0.99f);
	TestTrue(TEXT("Destination TopStop outer doors open on arrival (>= 0.99)"), Tower.Stops[TopStopIdx].OuterDoorOpenAlpha >= 0.99f);
	TestTrue(TEXT("Departed Floor 0 outer doors remain sealed & blocking after arrival at TopStop"),
		Tower.Stops[0].OuterDoorOpenAlpha <= 0.01f && Tower.Stops[0].bOuterDoorsBlocking);
	{
		FString TelTitle;
		int32 TelCur = INDEX_NONE;
		int32 TelTarget = INDEX_NONE;
		int32 TelPhase = -1;
		float TelDoorAlpha = -1.0f;
		float TelProgress = -1.0f;
		TArray<FString> TelLabels;
		TArray<double> TelElevs;
		TestTrue(TEXT("GetElevatorTelemetry succeeds for Control Tower"),
			Halcyon->GetElevatorTelemetry(TowerIdx, TelTitle, TelCur, TelTarget, TelPhase, TelDoorAlpha, TelProgress, TelLabels, TelElevs));
		TestFalse(TEXT("GetElevatorTelemetry returns non-empty title"), TelTitle.IsEmpty());
		TestEqual(TEXT("GetElevatorTelemetry CurrentStop matches TopStopIdx"), TelCur, TopStopIdx);
		TestEqual(TEXT("GetElevatorTelemetry StopLabels count matches Stops"), TelLabels.Num(), Tower.Stops.Num());
		TestEqual(TEXT("GetElevatorTelemetry StopElevationsM count matches Stops"), TelElevs.Num(), Tower.Stops.Num());
		TestTrue(TEXT("GetElevatorTelemetry DoorOpenAlpha >= 0.99 when docked"), TelDoorAlpha >= 0.99f);
	}
	TestTrue(FString::Printf(TEXT("Control Tower arrived within < 1.0 cm of top stop (err=%.3f cm)"),
			FMath::Abs(Tower.CurrentZLocalCm - TopZCm)),
		FMath::Abs(Tower.CurrentZLocalCm - TopZCm) < 1.0);
	if (Tower.CabMesh)
	{
		TestTrue(FString::Printf(TEXT("Control Tower CabMesh relative Z matches top stop within < 1.0 cm (z=%.2f vs %.2f)"),
				Tower.CabMesh->GetRelativeLocation().Z, TopZCm),
			FMath::Abs(Tower.CabMesh->GetRelativeLocation().Z - TopZCm) < 1.0);
	}
	TestFalse(TEXT("Fort Halcyon disables actor tick immediately when idle"), Halcyon->IsActorTickEnabled());

	// Return Top Stop (32 m) -> Floor 0 (0 m) via CommandElevatorToStop().
	TestTrue(TEXT("CommandElevatorToStop starts Control Tower return to Floor 0"),
		Halcyon->CommandElevatorToStop(TowerIdx, 0));
	TestTrue(TEXT("Fort Halcyon re-enables actor tick for return descent"), Halcyon->IsActorTickEnabled());

	bool bDownMonotonic = true;
	PrevZCm = Tower.CurrentZLocalCm;
	for (int32 Step = 0; Step < 300 && Tower.bMoving; ++Step)
	{
		Halcyon->StepElevators(0.1f);
		const double CurZCm = Tower.CurrentZLocalCm;
		if (CurZCm > PrevZCm + 1.0e-4)
		{
			bDownMonotonic = false;
		}
		PrevZCm = CurZCm;
	}
	TestTrue(TEXT("Control Tower return descent has strictly monotonic Z progression"), bDownMonotonic);
	TestFalse(TEXT("Control Tower finishes return descent within 30 s"), Tower.bMoving);
	TestEqual(TEXT("Control Tower returned cleanly to Floor 0"), Tower.CurrentStopIdx, 0);
	TestTrue(FString::Printf(TEXT("Control Tower arrived within < 1.0 cm of Floor 0 (err=%.3f cm)"),
			FMath::Abs(Tower.CurrentZLocalCm - Floor0ZCm)),
		FMath::Abs(Tower.CurrentZLocalCm - Floor0ZCm) < 1.0);
	TestFalse(TEXT("Fort Halcyon disables actor tick again after returning to Floor 0"), Halcyon->IsActorTickEnabled());

	// -------------------------------------------------------------------------
	// 2. Deepvein Gorge (arden_loc_45.json): Deep Mine Cage (Z = 0 -> -8 m)
	// -------------------------------------------------------------------------
	ASpaceSite* Deepvein = TestWorld.SpawnSite(FTransform(FRotator(0.0, -45.0, 0.0), FVector(-20000.0, 9000.0, 0.0)));
	TestNotNull(TEXT("Spawn Deepvein Gorge ASpaceSite"), Deepvein);
	if (!Deepvein)
	{
		return false;
	}

	TestTrue(TEXT("Build Deepvein Gorge (arden_loc_45.json)"), Deepvein->Build(TEXT("arden_loc_45"), 1, TEXT("Deepvein Gorge")));
	TestFalse(TEXT("Idle Deepvein Gorge site starts with actor tick disabled"), Deepvein->IsActorTickEnabled());
	TestTrue(FString::Printf(TEXT("Deepvein Gorge parsed >= 2 elevators (actual %d)"), Deepvein->Elevators().Num()),
		Deepvein->Elevators().Num() >= 2);

	int32 MineIdx = INDEX_NONE;
	int32 DeepStopIdx = INDEX_NONE;
	double MinStopZM = 1.0e9;
	for (int32 i = 0; i < Deepvein->Elevators().Num(); ++i)
	{
		const ASpaceSite::FElevatorRuntime& Elev = Deepvein->Elevators()[i];
		for (int32 s = 0; s < Elev.Stops.Num(); ++s)
		{
			if (Elev.Stops[s].ZLocalM < MinStopZM)
			{
				MinStopZM = Elev.Stops[s].ZLocalM;
				MineIdx = i;
				DeepStopIdx = s;
			}
		}
	}

	TestTrue(TEXT("Found Deepvein Gorge Deep Mine elevator"), MineIdx != INDEX_NONE && DeepStopIdx != INDEX_NONE);
	if (MineIdx == INDEX_NONE || DeepStopIdx == INDEX_NONE)
	{
		return false;
	}

	const ASpaceSite::FElevatorRuntime& Mine = Deepvein->Elevators()[MineIdx];
	TestTrue(FString::Printf(TEXT("Deep Mine elevator has >= 2 stops (actual %d)"), Mine.Stops.Num()), Mine.Stops.Num() >= 2);
	TestTrue(FString::Printf(TEXT("Deep Mine stop descends below 0 m Z (actual %.1f m)"), Mine.Stops[DeepStopIdx].ZLocalM),
		Mine.Stops[DeepStopIdx].ZLocalM < 0.0);

	const double SurfaceZCm = Mine.Stops[0].ZLocalM * 100.0;
	const double DeepZCm = Mine.Stops[DeepStopIdx].ZLocalM * 100.0;
	TestTrue(TEXT("ActivateElevator starts Deep Mine descent to subterranean drift"),
		Deepvein->ActivateElevator(MineIdx, DeepStopIdx));
	TestTrue(TEXT("Deepvein Gorge enables actor tick while mine cage moves"), Deepvein->IsActorTickEnabled());

	bool bMineDownMonotonic = true;
	PrevZCm = Mine.CurrentZLocalCm;
	for (int32 Step = 0; Step < 200 && Mine.bMoving; ++Step)
	{
		Deepvein->StepElevators(0.1f);
		const double CurZCm = Mine.CurrentZLocalCm;
		if (CurZCm > PrevZCm + 1.0e-4)
		{
			bMineDownMonotonic = false;
		}
		PrevZCm = CurZCm;
	}
	TestTrue(TEXT("Deep Mine descent has strictly monotonic Z progression"), bMineDownMonotonic);
	TestFalse(TEXT("Deep Mine finishes descent within 20 s"), Mine.bMoving);
	TestEqual(TEXT("Deep Mine CurrentStopIdx == DeepStopIdx"), Mine.CurrentStopIdx, DeepStopIdx);
	TestTrue(FString::Printf(TEXT("Deep Mine arrived within < 1.0 cm of %.1f m (err=%.3f cm)"),
			Mine.Stops[DeepStopIdx].ZLocalM, FMath::Abs(Mine.CurrentZLocalCm - DeepZCm)),
		FMath::Abs(Mine.CurrentZLocalCm - DeepZCm) < 1.0);
	if (Mine.CabMesh)
	{
		TestTrue(TEXT("Deep Mine CabMesh relative Z matches subterranean stop within < 1.0 cm"),
			FMath::Abs(Mine.CabMesh->GetRelativeLocation().Z - DeepZCm) < 1.0);
	}
	TestFalse(TEXT("Deepvein Gorge disables actor tick when idle at -8 m"), Deepvein->IsActorTickEnabled());

	// Return Deep Mine cage back to surface Floor 0.
	TestTrue(TEXT("ActivateElevator returns Deep Mine cage to Surface Floor 0"),
		Deepvein->ActivateElevator(MineIdx, 0));
	bool bMineUpMonotonic = true;
	PrevZCm = Mine.CurrentZLocalCm;
	for (int32 Step = 0; Step < 200 && Mine.bMoving; ++Step)
	{
		Deepvein->StepElevators(0.1f);
		const double CurZCm = Mine.CurrentZLocalCm;
		if (CurZCm < PrevZCm - 1.0e-4)
		{
			bMineUpMonotonic = false;
		}
		PrevZCm = CurZCm;
	}
	TestTrue(TEXT("Deep Mine return ascent has strictly monotonic Z progression"), bMineUpMonotonic);
	TestFalse(TEXT("Deep Mine finishes return ascent within 20 s"), Mine.bMoving);
	TestEqual(TEXT("Deep Mine returned cleanly to Surface Floor 0"), Mine.CurrentStopIdx, 0);
	TestTrue(FString::Printf(TEXT("Deep Mine arrived within < 1.0 cm of Surface (err=%.3f cm)"),
			FMath::Abs(Mine.CurrentZLocalCm - SurfaceZCm)),
		FMath::Abs(Mine.CurrentZLocalCm - SurfaceZCm) < 1.0);
	TestFalse(TEXT("Deepvein Gorge disables actor tick when idle at Surface"), Deepvein->IsActorTickEnabled());

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceShipElevatorsV7Test, "SpaceGame.Ship.Elevators",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceShipElevatorsV7Test::RunTest(const FString& Parameters)
{
	SpaceShips::LoadBuilt();

	FScopedElevatorTestWorld TestWorld;
	TestNotNull(TEXT("Transient V7 ship elevator test world created"), TestWorld.World);
	if (!TestWorld.World)
	{
		return false;
	}

	const FTransform TiltedShipFrame(FRotator(6.0, -35.0, 4.0), FVector(18000.0, -7500.0, 1200.0));
	ASpaceShip* Ship = TestWorld.SpawnShip(TiltedShipFrame);
	TestNotNull(TEXT("Spawned ASpaceShip for V7 multi-deck elevator tests"), Ship);
	ASpaceCharacter* Rider = TestWorld.SpawnCharacter(TiltedShipFrame);
	TestNotNull(TEXT("Spawned ASpaceCharacter rider for V7 elevator carry tests"), Rider);
	if (!Ship || !Rider)
	{
		return false;
	}

	const bool bHasCabAsset = FPackageName::DoesPackageExist(TEXT("/Game/Art/Modular/OutpostInteriorMilitaryKit/SM_oim_elevator_cab_interactive"));

	struct FV7ElevatorCase
	{
		const TCHAR* ShipId;
		const TCHAR* ExpectedShaftId;
		bool bExpectSynthetic;
		bool bCheckExactYaw;
		double ExpectedYawDeg;
		TArray<double> ExpectedStopHeightsM;
	};

	const TArray<FV7ElevatorCase> Cases = {
		{ TEXT("bastion_v7"),   TEXT("bastion_main_lift"),     false, true,  180.0, { 0.0, 10.4, 16.2 } },
		{ TEXT("foundry_v7"),   TEXT("foundry_main_lift"),     false, true,    0.0, { 0.0, 4.2 } },
		{ TEXT("sovereign_v7"), TEXT("sovereign_v7_deck_lift"), true, false,   0.0, { 0.0, 3.3 } },
	};

	for (const FV7ElevatorCase& Case : Cases)
	{
		const FString ShipId(Case.ShipId);
		TestTrue(FString::Printf(TEXT("%s registered by SpaceShips::LoadBuilt()"), *ShipId),
			SpaceShips::Has(ShipId));
		Ship->SetClass(ShipId);
		const FSpaceShipClass& Kind = Ship->Class();
		TestEqual(FString::Printf(TEXT("%s active class id"), *ShipId), Kind.Id, ShipId);

		TestTrue(FString::Printf(TEXT("%s spawned >= 1 physicalized multi-deck elevator (actual %d)"),
				*ShipId, Ship->ShipElevators().Num()),
			Ship->ShipElevators().Num() >= 1);
		if (Ship->ShipElevators().IsEmpty())
		{
			continue;
		}

		// 1. Validate canonical spec mesh path normalization (zero snake_case outpost_interior_military_kit).
		TestTrue(FString::Printf(TEXT("%s spec has >= 1 ShipElevators entry"), *ShipId), !Kind.ShipElevators.IsEmpty());
		if (!Kind.ShipElevators.IsEmpty())
		{
			const FString& SpecCabPath = Kind.ShipElevators[0].CabMeshPath;
			TestFalse(FString::Printf(TEXT("%s cab mesh path normalized away from snake_case (%s)"), *ShipId, *SpecCabPath),
				SpecCabPath.Contains(TEXT("outpost_interior_military_kit")));
			TestTrue(FString::Printf(TEXT("%s cab mesh path targets OutpostInteriorMilitaryKit (%s)"), *ShipId, *SpecCabPath),
				SpecCabPath.Contains(TEXT("OutpostInteriorMilitaryKit/SM_oim_elevator_cab_interactive")));
		}

		const ASpaceShip::FShipElevatorRuntime& Elev = Ship->ShipElevators()[0];
		TestEqual(FString::Printf(TEXT("%s shaft_id matches"), *ShipId), Elev.ShaftId, FString(Case.ExpectedShaftId));
		TestEqual(FString::Printf(TEXT("%s bSynthetic flag matches"), *ShipId), Elev.bSynthetic, Case.bExpectSynthetic);
		TestEqual(FString::Printf(TEXT("%s stop count matches"), *ShipId), Elev.Stops.Num(), Case.ExpectedStopHeightsM.Num());
		TestEqual(FString::Printf(TEXT("%s starts at Floor 0"), *ShipId), Elev.CurrentStopIdx, 0);
		TestFalse(FString::Printf(TEXT("%s starts stationary"), *ShipId), Elev.bMoving);
		TestNotNull(FString::Printf(TEXT("%s spawned movable CabMesh component"), *ShipId), Elev.CabMesh.Get());

		if (bHasCabAsset && Elev.CabMesh)
		{
			TestNotNull(FString::Printf(TEXT("%s loaded physicalized SM_oim_elevator_cab_interactive StaticMesh"), *ShipId),
				Elev.CabMesh->GetStaticMesh().Get());
			TestTrue(FString::Printf(TEXT("%s CabMesh has active BlockAll collision (not NoCollision)"), *ShipId),
				Elev.CabMesh->GetCollisionEnabled() != ECollisionEnabled::NoCollision);
		}

		// 2. Validate stop heights & exact UE door-facing yaw (open doorway faces portal_pos, never 90-deg sideways!).
		for (int32 s = 0; s < FMath::Min(Elev.Stops.Num(), Case.ExpectedStopHeightsM.Num()); ++s)
		{
			TestTrue(FString::Printf(TEXT("%s stop[%d] height == %.2f m (actual %.2f m)"),
					*ShipId, s, Case.ExpectedStopHeightsM[s], Elev.Stops[s].ZLocalM),
				FMath::Abs(Elev.Stops[s].ZLocalM - Case.ExpectedStopHeightsM[s]) < 0.05);
		}
		if (Case.bCheckExactYaw)
		{
			const double YawErr = FMath::Abs(FMath::FindDeltaAngleDegrees(Elev.CurrentYawDeg, Case.ExpectedYawDeg));
			TestTrue(FString::Printf(TEXT("%s cab doorway yaw == %.1f deg (actual %.1f deg)"),
					*ShipId, Case.ExpectedYawDeg, Elev.CurrentYawDeg),
				YawErr < 0.5);
		}
		if (ShipId == TEXT("sovereign_v7"))
		{
			const double DistFromReactorCenterM = FVector2D::Distance(
				FVector2D(Elev.CabOriginLocalCm.X * 0.01, Elev.CabOriginLocalCm.Y * 0.01),
				FVector2D(-8.45, 0.0));
			TestTrue(FString::Printf(TEXT("sovereign_v7 lift clear of central reactor pedestal (dist=%.2f m)"), DistFromReactorCenterM),
				DistFromReactorCenterM > 2.5);
		}

		const FTransform ShipFrame = Ship->GetActorTransform();
		const int32 TopIdx = Elev.Stops.Num() - 1;

		// 3. Validate inside-cab detection & top-floor call-panel summon.
		const FVector InsideDeck0World = ShipFrame.TransformPositionNoScale(
			FVector(Elev.CabOriginLocalCm.X, Elev.CabOriginLocalCm.Y, Elev.CurrentZLocalCm + 90.0));
		TestTrue(FString::Printf(TEXT("%s IsInsideShipElevator detects rider inside Deck 0 cab"), *ShipId),
			Ship->IsInsideShipElevator(InsideDeck0World));
		int32 FoundElev = INDEX_NONE;
		int32 FoundNext = INDEX_NONE;
		FString FoundPrompt;
		TestTrue(FString::Printf(TEXT("%s FindNearbyShipElevator detects rider in Deck 0 cab"), *ShipId),
			Ship->FindNearbyShipElevator(InsideDeck0World, FoundElev, FoundNext, FoundPrompt));
		TestEqual(FString::Printf(TEXT("%s inside Deck 0 cab targets Stop 1"), *ShipId), FoundNext, 1);
		TestTrue(FString::Printf(TEXT("%s inside cab prompt names ELEVATOR (%s)"), *ShipId, *FoundPrompt),
			FoundPrompt.Contains(TEXT("ELEVATOR")));

		if (Elev.CallPanelLocalCm.IsValidIndex(TopIdx))
		{
			const FVector TopPanelWorld = ShipFrame.TransformPositionNoScale(
				Elev.CallPanelLocalCm[TopIdx] - FVector(0.0, 0.0, 45.0));
			int32 CallElev = INDEX_NONE;
			int32 CallNext = INDEX_NONE;
			FString CallPrompt;
			TestTrue(FString::Printf(TEXT("%s FindNearbyShipElevator detects top-deck call panel"), *ShipId),
				Ship->FindNearbyShipElevator(TopPanelWorld, CallElev, CallNext, CallPrompt));
			TestEqual(FString::Printf(TEXT("%s top-deck call panel summons cab to Stop %d"), *ShipId, TopIdx),
				CallNext, TopIdx);
			TestTrue(FString::Printf(TEXT("%s top-deck call prompt is CALL (%s)"), *ShipId, *CallPrompt),
				CallPrompt.Contains(TEXT("CALL")));
		}

		// 4. Ride cab across EVERY deck stop sequentially (0 -> 1 -> ... -> Top -> 0) carrying a live ASpaceCharacter!
		Rider->SetActorLocation(InsideDeck0World, false, nullptr, ETeleportType::TeleportPhysics);

		auto RideToStop = [&](const int32 TargetIdx, const bool bExpectUp)
		{
			const double GoalZCm = Elev.Stops[TargetIdx].ZLocalM * 100.0;
			TestTrue(FString::Printf(TEXT("%s ActivateShipElevator -> stop %d (%.1f m)"),
					*ShipId, TargetIdx, Elev.Stops[TargetIdx].ZLocalM),
				Ship->ActivateShipElevator(0, TargetIdx));
			TestTrue(FString::Printf(TEXT("%s HasMovingShipElevator() == true during transit to stop %d"),
					*ShipId, TargetIdx),
				Ship->HasMovingShipElevator());

			bool bMonotonic = true;
			double PrevZCm = Elev.CurrentZLocalCm;
			for (int32 Step = 0; Step < 300 && Elev.bMoving; ++Step)
			{
				Ship->StepShipElevators(0.05f);
				const double CurZCm = Elev.CurrentZLocalCm;
				if (bExpectUp && CurZCm < PrevZCm - 1.0e-4)
				{
					bMonotonic = false;
				}
				if (!bExpectUp && CurZCm > PrevZCm + 1.0e-4)
				{
					bMonotonic = false;
				}
				PrevZCm = CurZCm;
			}
			TestTrue(FString::Printf(TEXT("%s monotonic Z transit to stop %d"), *ShipId, TargetIdx), bMonotonic);
			TestFalse(FString::Printf(TEXT("%s finishes transit to stop %d within 15 s"), *ShipId, TargetIdx), Elev.bMoving);
			TestEqual(FString::Printf(TEXT("%s CurrentStopIdx == %d on arrival"), *ShipId, TargetIdx),
				Elev.CurrentStopIdx, TargetIdx);
			TestTrue(FString::Printf(TEXT("%s arrived within < 1.0 cm of %.1f m (err=%.3f cm)"),
					*ShipId, Elev.Stops[TargetIdx].ZLocalM, FMath::Abs(Elev.CurrentZLocalCm - GoalZCm)),
				FMath::Abs(Elev.CurrentZLocalCm - GoalZCm) < 1.0);
			if (Elev.CabMesh)
			{
				TestTrue(FString::Printf(TEXT("%s CabMesh relative Z matches stop %d within < 1.0 cm"), *ShipId, TargetIdx),
					FMath::Abs(Elev.CabMesh->GetRelativeLocation().Z - GoalZCm) < 1.0);
			}

			const FVector RiderLocalCm = ShipFrame.InverseTransformPositionNoScale(Rider->GetActorLocation());
			const double ExpectedRiderZCm = GoalZCm + 90.0;
			TestTrue(FString::Printf(TEXT("%s carried riding ASpaceCharacter cleanly to stop %d (z=%.1f cm vs %.1f cm)"),
					*ShipId, TargetIdx, RiderLocalCm.Z, ExpectedRiderZCm),
				FMath::Abs(RiderLocalCm.Z - ExpectedRiderZCm) < 2.0);
		};

		for (int32 StopIdx = 1; StopIdx <= TopIdx; ++StopIdx)
		{
			RideToStop(StopIdx, true);
		}
		RideToStop(0, false);

		// 5. Verify multi-deck cockpit/bridge seat Z-isolation & compartment graph connectivity!
		const FVector BridgeSeatWorld = Ship->FromShipM(Kind.SeatM + FVector(0.0, 0.0, 0.9));
		TestTrue(FString::Printf(TEXT("%s IsBySeat == true on Bridge deck (z=%.1f m)"), *ShipId, Kind.SeatM.Z),
			Ship->IsBySeat(BridgeSeatWorld));
		const double BelowBridgeDeckZM = Elev.Stops[TopIdx - 1].ZLocalM;
		const FVector LowerDeckUnderSeatWorld = Ship->FromShipM(FVector(Kind.SeatM.X, Kind.SeatM.Y, BelowBridgeDeckZM + 0.9));
		TestFalse(FString::Printf(TEXT("%s IsBySeat == false on deck below Bridge (z=%.1f m vs seat z=%.1f m)"),
				*ShipId, BelowBridgeDeckZM, Kind.SeatM.Z),
			Ship->IsBySeat(LowerDeckUnderSeatWorld));

		const int32 BridgeRoom = Kind.RoomNamed(TEXT("bridge"));
		const int32 EngRoom = Kind.RoomNamed(TEXT("engineering"));
		const int32 EntryRoom = Kind.Passes.IsValidIndex(Kind.EntryPass) ? Kind.Passes[Kind.EntryPass].Room[1] : 0;
		TestTrue(FString::Printf(TEXT("%s RoomNamed('bridge') resolved (idx=%d)"), *ShipId, BridgeRoom), BridgeRoom >= 0);
		TestTrue(FString::Printf(TEXT("%s RoomNamed('engineering') resolved (idx=%d)"), *ShipId, EngRoom), EngRoom >= 0);
		if (BridgeRoom >= 0 && EntryRoom >= 0 && EntryRoom != BridgeRoom)
		{
			const TArray<int32> PathToBridge = Kind.PassesBetween(EntryRoom, BridgeRoom);
			TestTrue(FString::Printf(TEXT("%s PassesBetween(entry=%d -> bridge=%d) connected (%d hops)"),
					*ShipId, EntryRoom, BridgeRoom, PathToBridge.Num()),
				PathToBridge.Num() >= 1);
		}
	}

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceSiteSlidingDoorsTest, "SpaceGame.Site.SlidingDoors",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceSiteSlidingDoorsTest::RunTest(const FString& Parameters)
{
	FScopedElevatorTestWorld TestWorld;
	TestNotNull(TEXT("Transient sliding-door test world created"), TestWorld.World);
	if (!TestWorld.World)
	{
		return false;
	}

	const FTransform MeridianFrame(FRotator(5.0, -28.0, 3.0), FVector(14000.0, -6500.0, 900.0));
	ASpaceSite* Meridian = TestWorld.SpawnSite(MeridianFrame);
	TestNotNull(TEXT("Spawned ASpaceSite for Port Meridian sliding-door kinematics"), Meridian);
	if (!Meridian)
	{
		return false;
	}

	TestTrue(TEXT("LoadCityInteriorManifest(meridian_v11, true) succeeded"),
		Meridian->LoadCityInteriorManifest(TEXT("meridian_v11"), true));

	// Locate a Tier-2 full-shell building containing multiple interior doors so we test BOTH street & partition sliding doors.
	const FSpaceCityInteriorManifest& Manifest = Meridian->CityInteriors();
	int32 TargetBldgIdx = INDEX_NONE;
	for (int32 BldgIdx = 0; BldgIdx < Manifest.Buildings.Num(); ++BldgIdx)
	{
		const FSpaceCityBuildingInterior& Bldg = Manifest.Buildings[BldgIdx];
		if (Bldg.bFullShell && Bldg.InteriorDoors.Num() >= 2 && Bldg.InteriorWalls.Num() >= 2)
		{
			TargetBldgIdx = BldgIdx;
			break;
		}
	}
	TestTrue(TEXT("Located Tier-2 Port Meridian building with >= 2 interior doors"), TargetBldgIdx != INDEX_NONE);
	if (TargetBldgIdx == INDEX_NONE)
	{
		return false;
	}

	const FSpaceCityBuildingInterior& TargetBldg = Manifest.Buildings[TargetBldgIdx];
	Meridian->UpdateCityInteriorStreaming(Meridian->ToWorld(TargetBldg.WorldCenterM));
	TestTrue(FString::Printf(TEXT("Streamed Tier-2 building spawned >= 2 sliding doors (actual %d)"),
			Meridian->SlidingDoorCount()),
		Meridian->SlidingDoorCount() >= 2);
	if (Meridian->SlidingDoorCount() < 1)
	{
		return false;
	}

	// Pick the first unlocked sliding door for full proximity + collision handoff + anti-pinch + lock/unlock verification.
	int32 DoorIdx = INDEX_NONE;
	for (int32 Idx = 0; Idx < Meridian->SlidingDoors().Num(); ++Idx)
	{
		if (!Meridian->SlidingDoors()[Idx].bLocked)
		{
			DoorIdx = Idx;
			break;
		}
	}
	TestTrue(TEXT("Located unlocked streamed sliding door for kinematics verification"), DoorIdx != INDEX_NONE);
	if (DoorIdx == INDEX_NONE)
	{
		return false;
	}

	const ASpaceSite::FSiteSlidingDoorRuntime& Door = Meridian->SlidingDoors()[DoorIdx];
	TestNotNull(TEXT("Sliding door spawned movable LeafA component"), Door.LeafA.Get());
	TestNotNull(TEXT("Sliding door spawned illuminated LedStrip component"), Door.LedStrip.Get());
	TestTrue(TEXT("Sliding door starts fully closed (OpenAlpha == 0.0)"), Door.OpenAlpha <= 0.001f);
	TestTrue(TEXT("Sliding door starts fully sealed (VisualAlpha == 0.0)"), Door.VisualAlpha <= 0.001f);
	TestTrue(TEXT("Closed sliding door starts blocking (bLeavesBlocking == true)"), Door.bLeavesBlocking);
	if (Door.LeafA)
	{
		TestEqual(TEXT("Closed sliding door LeafA uses BlockAll collision"),
			Door.LeafA->GetCollisionProfileName(), FName(TEXT("BlockAll")));
	}

	// Verify TerminalMounts exposes ElevatorCab, ElevatorCall, and SlidingDoor mounts with valid indices.
	{
		int32 DoorMountCount = 0;
		bool bAllDoorMountTargetsValid = true;
		for (const ASpaceSite::FSiteTerminalMount& Mount : Meridian->TerminalMounts())
		{
			if (Mount.Kind == ASpaceSite::FSiteTerminalMount::EKind::SlidingDoor)
			{
				++DoorMountCount;
				if (!Meridian->SlidingDoors().IsValidIndex(Mount.TargetIndex))
				{
					bAllDoorMountTargetsValid = false;
				}
			}
		}
		TestTrue(FString::Printf(TEXT("Streamed building emits >= 2 SlidingDoor terminal mounts (actual %d)"), DoorMountCount),
			DoorMountCount >= 2);
		TestTrue(TEXT("All SlidingDoor terminal mounts map to valid SlidingDoors() indices"), bAllDoorMountTargetsValid);
	}

	// 1. Proximity trigger (< 2.75 m): smooth monotonic C^2 quintic open + 0.72 collision handoff.
	const FVector DoorWorldCm = MeridianFrame.TransformPositionNoScale(Door.OriginLocalCm);
	const FVector DoorNormalWorld = MeridianFrame.TransformVectorNoScale(Door.NormalLocal).GetSafeNormal();
	const FVector DoorUpWorld = MeridianFrame.GetUnitAxis(EAxis::Z);
	const TArray<FVector> NearOccupants = { DoorWorldCm + DoorNormalWorld * 110.0 + DoorUpWorld * 90.0 };
	const TArray<FVector> EmptyOccupants;

	bool bVisualMonotonicOpen = true;
	bool bSawBlockingBelow72 = false;
	bool bSawNonBlockingAbove72 = false;
	float PrevVis = Door.VisualAlpha;
	for (int32 Step = 0; Step < 40; ++Step)
	{
		Meridian->StepSlidingDoors(0.05f, &NearOccupants);
		if (Door.VisualAlpha < PrevVis - 1.0e-5f)
		{
			bVisualMonotonicOpen = false;
		}
		if (Door.OpenAlpha < 0.71f && Door.bLeavesBlocking)
		{
			bSawBlockingBelow72 = true;
		}
		if (Door.OpenAlpha >= 0.73f && !Door.bLeavesBlocking)
		{
			bSawNonBlockingAbove72 = true;
		}
		PrevVis = Door.VisualAlpha;
	}
	TestTrue(TEXT("Sliding door VisualAlpha opens monotonically along C^2 quintic S-curve"), bVisualMonotonicOpen);
	TestTrue(TEXT("Sliding door remains blocking (BlockAll) while OpenAlpha < 0.72"), bSawBlockingBelow72);
	TestTrue(TEXT("Sliding door clears collision (NoCollision) once OpenAlpha >= 0.72"), bSawNonBlockingAbove72);
	TestTrue(TEXT("Proximity trigger drives sliding door fully open (>= 0.999)"), Door.OpenAlpha >= 0.999f && Door.VisualAlpha >= 0.999f);
	if (Door.LeafA)
	{
		TestEqual(TEXT("Open sliding door LeafA switches to NoCollision"),
			Door.LeafA->GetCollisionProfileName(), FName(TEXT("NoCollision")));
	}

	// 2. Auto-close after 3.0 s once clear, followed by anti-pinch safety reversal (< 95 cm during close).
	for (int32 Step = 0; Step < 31; ++Step)
	{
		Meridian->StepSlidingDoors(0.1f, &EmptyOccupants);
	}
	TestTrue(TEXT("Sliding door starts auto-closing after 3.0 s clear hold"), Door.TargetAlpha <= 0.01f);

	// Advance into mid-close (OpenAlpha strictly between 0.15 and 0.90 while closing).
	for (int32 Step = 0; Step < 4 && Door.OpenAlpha > 0.45f; ++Step)
	{
		Meridian->StepSlidingDoors(0.08f, &EmptyOccupants);
	}
	const float MidCloseAlpha = Door.OpenAlpha;
	TestTrue(FString::Printf(TEXT("Door is actively closing mid-stroke before anti-pinch test (alpha=%.2f)"), MidCloseAlpha),
		MidCloseAlpha > 0.05f && MidCloseAlpha < 0.95f && Door.TargetAlpha <= 0.01f);

	const TArray<FVector> PinchOccupants = { DoorWorldCm + DoorNormalWorld * 35.0 + DoorUpWorld * 90.0 };
	Meridian->StepSlidingDoors(0.05f, &PinchOccupants);
	TestTrue(TEXT("Anti-pinch triggers immediately when occupant enters < 95 cm of closing door"), Door.bAntiPinchTriggered);
	TestTrue(TEXT("Anti-pinch reverses TargetAlpha back to 1.0 (open)"), Door.TargetAlpha >= 0.99f);
	TestFalse(TEXT("Anti-pinch immediately clears leaf collision so occupant is never trapped"), Door.bLeavesBlocking);
	for (int32 Step = 0; Step < 30; ++Step)
	{
		Meridian->StepSlidingDoors(0.05f, &PinchOccupants);
	}
	TestTrue(TEXT("Door finishes reopening cleanly after anti-pinch reversal"), Door.OpenAlpha >= 0.999f);

	// 3. Lock / Unlock override via CommandSlidingDoor().
	TestTrue(TEXT("CommandSlidingDoor locks door closed"), Meridian->CommandSlidingDoor(DoorIdx, false, true));
	TestTrue(TEXT("Locked door sets bLocked == true and LED == Locked"),
		Door.bLocked && Door.LedState == ASpaceSite::ESiteDoorLedState::Locked);
	for (int32 Step = 0; Step < 30; ++Step)
	{
		Meridian->StepSlidingDoors(0.1f, &EmptyOccupants);
	}
	TestTrue(TEXT("Locked door closes completely to OpenAlpha == 0.0"), Door.OpenAlpha <= 0.001f);
	TestTrue(TEXT("Locked closed door restores BlockAll collision"), Door.bLeavesBlocking);

	// Approach locked door: must stay sealed!
	for (int32 Step = 0; Step < 10; ++Step)
	{
		Meridian->StepSlidingDoors(0.1f, &NearOccupants);
	}
	TestTrue(TEXT("Locked door ignores proximity occupant and stays sealed"), Door.OpenAlpha <= 0.001f && Door.TargetAlpha <= 0.001f);

	// Unlock & command open.
	TestTrue(TEXT("CommandSlidingDoor unlocks and opens door"), Meridian->CommandSlidingDoor(DoorIdx, true, false));
	for (int32 Step = 0; Step < 30; ++Step)
	{
		Meridian->StepSlidingDoors(0.08f, &EmptyOccupants);
	}
	TestFalse(TEXT("Unlocked door clears bLocked"), Door.bLocked);
	TestTrue(TEXT("Unlocked commanded door reaches full open (>= 0.999)"), Door.OpenAlpha >= 0.999f);

	// 4. Streaming cleanup destroys 100% of streamed building doors & components (ZERO leaks!).
	Meridian->ClearStreamedCityInteriors();
	TestEqual(TEXT("ClearStreamedCityInteriors destroys all streamed sliding doors (0 remaining)"),
		Meridian->SlidingDoorCount(), 0);
	TestEqual(TEXT("ClearStreamedCityInteriors leaves 0 active streamed buildings"),
		Meridian->ActiveStreamedBuildingCount(), 0);
	TestEqual(TEXT("ClearStreamedCityInteriors leaves 0 active streamed components (ZERO leaks)"),
		Meridian->ActiveStreamedComponentCount(), 0);

	return true;
}

#endif
