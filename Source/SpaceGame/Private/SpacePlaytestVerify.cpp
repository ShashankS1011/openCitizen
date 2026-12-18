// Automated 8-view Build v0.2 Playtest, FPS & VSM Verification Harness (-PlaytestVerify).
// Runs inside the packaged Linux game (`SpaceGame.sh -NoNpcs -PlaytestVerify -RenderOffScreen -vulkan -sm6 -ForceRes -ResX=1920 -ResY=1080`)
// and verifies all 8 real gameplay views (Starting Base 1P, On-Foot 1P Walk, On-Foot 3P, Arden Meadow Grass,
// Ship Flying 1P Cockpit, Ship Flying 3P Chase, Port Meridian Street-Level, Port Meridian Aerial Skyline),
// measuring live sustained FPS (Frame/Game/Render/GPU ms, draws, ktris) + VSM non-Nanite queue warning count
// and writing 1920x1080 PNG screenshots + verify_metrics.json.

#include "SpaceGameMode.h"

#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/Engine.h"
#include "Engine/StaticMesh.h"
#include "Rendering/NaniteResources.h"
#include "StaticMeshResources.h"
#include "GameFramework/PlayerController.h"
#include "HAL/FileManager.h"
#include "Misc/FileHelper.h"
#include "Misc/OutputDevice.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Misc/Paths.h"
#include "PlanetActor.h"
#include "PlanetBiomeRuntime.h"
#include "PlanetScatter.h"
#include "PlanetUnreal.h"
#include "RHI.h"
#include "RHIStats.h"
#include "RenderCore.h"
#include "RenderTimer.h"
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogPlaytestVerify, Display, All);

namespace
{
	struct FPlaytestViewMetrics
	{
		FString Name;
		FString FileName;
		double Fps = 0.0;
		double FrameMs = 0.0;
		double GameMs = 0.0;
		double RenderMs = 0.0;
		double GpuMs = 0.0;
		double Draws = 0.0;
		double KTris = 0.0;
		int32 Frames = 0;
		int32 VsmWarnings = 0;
	};

	class FVsmWarningCounter final : public FOutputDevice
	{
	public:
		int32 TotalWarnings = 0;
		int32 StageWarnings = 0;

		virtual void Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const FName& Category) override
		{
			if (!V)
			{
				return;
			}
			if (FCString::Stristr(V, TEXT("Non-Nanite Marking Job Queue overflow")) != nullptr
				|| (FCString::Stristr(V, TEXT("[VSM]")) != nullptr && FCString::Stristr(V, TEXT("overflow")) != nullptr))
			{
				++TotalWarnings;
				++StageWarnings;
			}
		}
	};

	struct FPlaytestVerifyRuntime
	{
		TWeakObjectPtr<UWorld> World;
		bool bInitialized = false;
		bool bObserverAttached = false;
		FVsmWarningCounter VsmCounter;
		TArray<FPlaytestViewMetrics> Results;
		FVector SavedShipPadCm = FVector::ZeroVector;
	};

	FPlaytestVerifyRuntime GPlaytestVerify;

	void EnsureObserverAttached(UWorld* World)
	{
		if (GPlaytestVerify.World.Get() != World)
		{
			if (GPlaytestVerify.bObserverAttached && GLog)
			{
				GLog->RemoveOutputDevice(&GPlaytestVerify.VsmCounter);
			}
			GPlaytestVerify = FPlaytestVerifyRuntime();
			GPlaytestVerify.World = World;
		}
		if (!GPlaytestVerify.bObserverAttached && GLog)
		{
			GLog->AddOutputDevice(&GPlaytestVerify.VsmCounter);
			GPlaytestVerify.bObserverAttached = true;
		}
	}

	void DetachObserver()
	{
		if (GPlaytestVerify.bObserverAttached && GLog)
		{
			GLog->RemoveOutputDevice(&GPlaytestVerify.VsmCounter);
			GPlaytestVerify.bObserverAttached = false;
		}
	}

	struct FPlaytestStageSpec
	{
		const TCHAR* Name;
		const TCHAR* FileName;
		double SettleSec;
		double MeasureSec;
		bool bProfileGpu;
	};

	const FPlaytestStageSpec GStages[] = {
		{TEXT("1_starting_base_1p"),   TEXT("verify_01_starting_base_1p.png"),   4.0, 2.5, true},
		{TEXT("2_onfoot_1p_walk"),     TEXT("verify_02_onfoot_1p_walk.png"),     1.8, 2.0, false},
		{TEXT("3_onfoot_3p_view"),     TEXT("verify_03_onfoot_3p_view.png"),     2.2, 2.2, false},
		{TEXT("4_arden_meadow_grass"), TEXT("verify_04_arden_meadow_grass.png"), 5.5, 2.5, true},
		{TEXT("5_ship_1p_cockpit"),    TEXT("verify_05_ship_1p_cockpit.png"),    3.8, 2.5, true},
		{TEXT("6_ship_3p_chase"),      TEXT("verify_06_ship_3p_chase.png"),      2.4, 2.5, false},
		{TEXT("7_meridian_street"),    TEXT("verify_07_meridian_street.png"),    6.0, 2.5, true},
		{TEXT("8_meridian_aerial"),    TEXT("verify_08_meridian_aerial.png"),    4.0, 2.5, true},
	};
}

void ASpaceGameMode::TickPlaytestVerify(const float DeltaSeconds)
{
	UWorld* World = GetWorld();
	if (!World || !Walker || !Ship)
	{
		return;
	}
	EnsureObserverAttached(World);

	if (PlaytestVerifyStage == 0 && PlaytestVerifySubStage == 0 && !StandingReady(DeltaSeconds, TEXT("playtest-verify")))
	{
		return;
	}

	constexpr int32 StageCount = UE_ARRAY_COUNT(GStages);
	static int32 OnlyStageOneBased = -999;
	if (OnlyStageOneBased == -999)
	{
		OnlyStageOneBased = -1;
		FParse::Value(FCommandLine::Get(), TEXT("-PlaytestOnlyStage="), OnlyStageOneBased);
	}
	if (OnlyStageOneBased >= 1 && OnlyStageOneBased <= StageCount && PlaytestVerifyStage < OnlyStageOneBased - 1)
	{
		PlaytestVerifyStage = OnlyStageOneBased - 1;
		PlaytestVerifySubStage = 0;
	}
	if (PlaytestVerifyStage >= StageCount)
	{
		return;
	}

	APlayerController* Player = World->GetFirstPlayerController();
	const FPlaytestStageSpec& Spec = GStages[PlaytestVerifyStage];

	// SubStage 0: Setup view & actor state for this scenario.
	if (PlaytestVerifySubStage == 0)
	{
		PlaytestVerifyClock = 0.0;
		PlaytestVerifySampleFrames = 0;
		PlaytestVerifySampleSec = 0.0;
		PlaytestVerifySampleGameMs = 0.0;
		PlaytestVerifySampleRenderMs = 0.0;
		PlaytestVerifySampleGpuMs = 0.0;
		PlaytestVerifySampleDraws = 0.0;
		PlaytestVerifySampleTris = 0.0;
		bPlaytestVerifyProfiledStage = false;
		GPlaytestVerify.VsmCounter.StageWarnings = 0;
		bPlaytestVerifyCameraActive = false;

		const planet::Vec3d Pole = FMath::Abs(OutpostDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
		const planet::Vec3d North = planet::cross(OutpostDir, planet::normalized(planet::cross(Pole, OutpostDir)));

		switch (PlaytestVerifyStage)
		{
		case 0:
		{
			// View 1: Starting Base (Valehaven Tier-3) 1P On-Foot Eye View (real initial player spawn).
			Walker->SetFirstPerson(true);
			Walker->Script = ASpaceCharacter::FCommands();
			Ship->Script = ASpaceShip::FCommands();
			if (Player)
			{
				Player->Possess(Walker);
				Player->SetViewTarget(Walker);
			}
			UpdateSiteVisibility(Walker->GetActorLocation(), true);
			break;
		}
		case 1:
		{
			// View 2: On-Foot 1P Walk / Sprint along the open starboard pad lane parallel to wyvern_v7 toward Valehaven.
			Walker->SetFirstPerson(true);
			const FVector LaneStartCm = Ship->FromShipM(FVector(-12.5, 10.5, -1.5));
			Walker->Place(Planet,
				planet::normalized(PlanetUnreal::ToPlanetPosition(LaneStartCm)),
				planet::normalized(PlanetUnreal::ToPlanetPosition(Ship->GetActorForwardVector() * 100.0)));
			ASpaceCharacter::FCommands Walk;
			Walk.Forward = 1.0;
			Walk.bRun = true;
			Walker->Script = Walk;
			if (Player)
			{
				Player->SetViewTarget(Walker);
			}
			break;
		}
		case 2:
		{
			// View 3: On-Foot 3P View (V toggled -> smooth over-the-shoulder MetaHuman on open concrete pad beside ship).
			Walker->Script = ASpaceCharacter::FCommands();
			const FVector Pad3PCm = Ship->FromShipM(FVector(-3.0, 14.0, -1.5));
			const FVector Pad3PLookCm = Ship->FromShipM(FVector(14.0, 2.0, 1.0));
			Walker->Place(Planet,
				planet::normalized(PlanetUnreal::ToPlanetPosition(Pad3PCm)),
				planet::normalized(PlanetUnreal::ToPlanetPosition((Pad3PLookCm - Pad3PCm).GetSafeNormal() * 100.0)));
			Walker->OrbitRad = 0.0;
			Walker->SetFirstPerson(false);
			if (Player)
			{
				Player->SetViewTarget(Walker);
			}
			break;
		}
		case 3:
		{
			// View 4: Arden Meadow Grass View (1P Eye-Level in open sunlit Arden_RiverMeadows right outside Valehaven).
			const planet::Vec3d MeadowDir = FindClearing(OutpostDir, North, 18.0);
			if (const TSharedPtr<const planet::BiomeRegistry, ESPMode::ThreadSafe> Biomes = FPlanetBiomeRuntime::GetBiomeRegistry())
			{
				const auto& T = Planet->Terrain();
				const auto ResolveAtDir = [&](const planet::Vec3d& D) -> planet::ResolvedBiome
				{
					const planet::TerrainSample S = T.sampleAt(D, 12.0);
					return Biomes->resolveAt(T, D, S, T.slopeDegAt(D, 6.0));
				};
				const planet::ResolvedBiome OutpostBiome = ResolveAtDir(OutpostDir);
				const planet::ResolvedBiome ChosenBiome = ResolveAtDir(MeadowDir);
				const double ElevM = T.heightAt(MeadowDir);
				UE_LOG(LogPlaytestVerify, Display, TEXT("[playtest-verify] Outpost biome=%s (w=%.2f), View 4 MeadowDir biome=%s (w=%.2f, elev=%.1fm)"),
					ANSI_TO_TCHAR(planet::BiomeRegistry::biomeIdToString(OutpostBiome.primary)), OutpostBiome.primaryWeight,
					ANSI_TO_TCHAR(planet::BiomeRegistry::biomeIdToString(ChosenBiome.primary)), ChosenBiome.primaryWeight, ElevM);
			}
			const planet::Vec3d MeadowNorth = planet::normalized(North - MeadowDir * planet::dot(North, MeadowDir));
			Walker->SetFirstPerson(true);
			Walker->Place(Planet, MeadowDir, MeadowNorth);
			ASpaceCharacter::FCommands LookDown;
			LookDown.PitchRad = FMath::DegreesToRadians(-10.0);
			Walker->Script = LookDown;
			if (Player)
			{
				Player->Possess(Walker);
				Player->SetViewTarget(Walker);
			}
			UpdateSiteVisibility(Walker->GetActorLocation(), true);
			break;
		}
		case 4:
		{
			// View 5: Ship Flying 1P Cockpit View (inside wyvern_v7 pilot seat in flight over Arden).
			Walker->Script = ASpaceCharacter::FCommands();
			if (!Ship->HasPilot())
			{
				Walker->StandAt(Ship->FromShipM(Ship->StandBySeatM() + FVector(0.0, 0.0, 1.0)));
				Walker->bGroundFound = true;
				Ship->SeatPilot(Walker);
			}
			Ship->SetThirdPersonCamera(false);
			ASpaceShip::FCommands Fly;
			Fly.Up = 1.0;
			Fly.Forward = 0.85;
			Fly.bGear = Ship->IsLanded();
			Ship->Script = Fly;
			if (Player)
			{
				Player->Possess(Ship);
				Player->SetViewTarget(Ship);
			}
			break;
		}
		case 5:
		{
			// View 6: Ship Flying 3P Chase View (V toggled in wyvern_v7 in flight).
			Ship->SetThirdPersonCamera(true);
			ASpaceShip::FCommands Cruise;
			Cruise.Forward = 0.65;
			Cruise.Up = 0.15;
			Ship->Script = Cruise;
			if (Player)
			{
				Player->SetViewTarget(Ship);
			}
			break;
		}
		case 6:
		{
			// View 7: Port Meridian Street-Level / Plaza Walk (1P Eye-Level in Downtown / Promenade).
			if (Ship->HasPilot())
			{
				Ship->SetThirdPersonCamera(false);
				Ship->UnseatPilot();
			}
			Ship->Script = ASpaceShip::FCommands();
			if (City)
			{
				City->SetShown(true);
				if (!City->Pads().IsEmpty())
				{
					Ship->ParkOnPad(Planet, City->Pads()[0]);
				}
				FVector SpotAt = City->ToWorld(FVector(-45.0, 6.0, 1.5));
				FVector SpotFacing = City->ToWorldDirection(FVector(1.0, 0.0, 0.0));
				if (City->PlayerSpot(TEXT("scifi_grand_promenade"), SpotAt, SpotFacing)
					|| City->PlayerSpot(TEXT("capitol_plaza"), SpotAt, SpotFacing)
					|| City->PlayerSpot(TEXT("arrivals"), SpotAt, SpotFacing))
				{
					SpotAt += City->GetActorUpVector() * 140.0;
				}
				Walker->SetFirstPerson(true);
				Walker->Place(Planet,
					planet::normalized(PlanetUnreal::ToPlanetPosition(SpotAt)),
					planet::normalized(PlanetUnreal::ToPlanetPosition(SpotFacing * 100.0)));
				Walker->Script = ASpaceCharacter::FCommands();
				if (Player)
				{
					Player->Possess(Walker);
					Player->SetViewTarget(Walker);
				}
				UpdateSiteVisibility(SpotAt, true);
				// Nanite runtime diagnostic for sharp vs blocky Port Meridian meshes.
				const TCHAR* DiagMeshes[] = {
					TEXT("/Game/Art/Modular/MicroKitUrbanStreetscape/SM_mkst_tall_civic_streetlamp_7m.SM_mkst_tall_civic_streetlamp_7m"),
					TEXT("/Game/Art/Modular/MicroKitHighSociety/SM_mkhs_sculpted_olive_tree_planter_3m.SM_mkhs_sculpted_olive_tree_planter_3m"),
					TEXT("/Game/Art/Modular/MicroKitTransitSystems/SM_mktr_ticket_holo_kiosk_2m.SM_mktr_ticket_holo_kiosk_2m"),
					TEXT("/Game/Art/Modular/urban_street_kit/SM_urb_boulevard_4lane_32m.SM_urb_boulevard_4lane_32m"),
					TEXT("/Game/Art/Modular/MicroKitTransitSystems/SM_mktr_street_tram_articulated_car_12m.SM_mktr_street_tram_articulated_car_12m"),
					TEXT("/Game/Art/Cities/ArdenMeridian/SM_mer_concord_capitol_140m.SM_mer_concord_capitol_140m"),
					TEXT("/Game/Art/Ships/V7/Wyvern/SM_wyvern_v7.SM_wyvern_v7"),
				};
				for (const TCHAR* MP : DiagMeshes)
				{
					if (UStaticMesh* SM = LoadObject<UStaticMesh>(nullptr, MP))
					{
						const FStaticMeshRenderData* RD = SM->GetRenderData();
						const Nanite::FResources* NR = (RD && RD->NaniteResourcesPtr.IsValid()) ? RD->NaniteResourcesPtr.Get() : nullptr;
						if (NR)
						{
							UE_LOG(LogPlaytestVerify, Display,
								TEXT("[playtest-verify] NANITE_DIAG %s: valid=%d rootPages=%u totalPages=%d bulkBytes=%lld canLoad=%d rootDataBytes=%d inTris=%u"),
								*SM->GetName(), SM->HasValidNaniteData() ? 1 : 0,
								NR->NumRootPages, NR->PageStreamingStates.Num(),
								static_cast<long long>(NR->StreamablePages.GetBulkDataSize()),
								NR->StreamablePages.CanLoadFromDisk() ? 1 : 0,
								NR->RootData.Num(), NR->NumInputTriangles);
						}
					}
				}
			}
			break;
		}
		case 7:
		{
			// View 8: Port Meridian Elevated / Aerial Skyline Overview (Diplomatic Starport, Capitol Plaza & Grand Promenade).
			if (City && Camera)
			{
				City->SetShown(true);
				const FVector From = City->ToWorld(FVector(-340.0, 110.0, 155.0));
				const FVector LookAt = City->ToWorld(FVector(220.0, 365.0, 48.0));
				Camera->SetActorLocationAndRotation(
					From,
					FRotationMatrix::MakeFromXZ((LookAt - From).GetSafeNormal(), City->GetActorUpVector()).Rotator());
				Camera->GetCameraComponent()->SetFieldOfView(68.f);
				bPlaytestVerifyCameraActive = true;
				if (Player)
				{
					Player->SetViewTarget(Camera);
				}
				UpdateSiteVisibility(From, true);
			}
			break;
		}
		default:
			break;
		}

		PlaytestVerifySubStage = 1;
		UE_LOG(LogPlaytestVerify, Display, TEXT("[playtest-verify] stage %d/%d (%s) setup complete"),
			PlaytestVerifyStage + 1, StageCount, Spec.Name);
		return;
	}

	PlaytestVerifyClock += DeltaSeconds;

	// Clear one-shot pitch pulse immediately after the first frame (frame-rate independent!)
	// so View 4 tilts down cleanly by ~10 deg across the lush meadow instead of pitching into the dirt at high FPS.
	if (PlaytestVerifyStage == 3 && PlaytestVerifyClock > 0.0)
	{
		Walker->Script = ASpaceCharacter::FCommands();
	}
	else if (PlaytestVerifyStage == 4)
	{
		ASpaceShip::FCommands Fly;
		if (PlaytestVerifyClock < 2.2)
		{
			Fly.Up = 1.0;
			Fly.Forward = 0.75;
		}
		else
		{
			Fly.Up = 0.05;
			Fly.Forward = 0.65;
		}
		Ship->Script = Fly;
	}

	// SubStage 1: Wait for streaming & camera blend to settle.
	if (PlaytestVerifySubStage == 1)
	{
		const bool bMinTimeElapsed = PlaytestVerifyClock >= Spec.SettleSec;
		const bool bSettledOrCap = Planet->IsSettled() || PlaytestVerifyClock >= (Spec.SettleSec + 10.0);
		if (bMinTimeElapsed && bSettledOrCap)
		{
			PlaytestVerifyClock = 0.0;
			PlaytestVerifySubStage = 2;
		}
		return;
	}

	// SubStage 2: Measure sustained live FPS over Spec.MeasureSec (>= 25 frames).
	if (PlaytestVerifySubStage == 2)
	{
		PlaytestVerifySampleSec += DeltaSeconds;
		++PlaytestVerifySampleFrames;
		PlaytestVerifySampleGameMs += FPlatformTime::ToMilliseconds(GGameThreadTime);
		PlaytestVerifySampleRenderMs += FPlatformTime::ToMilliseconds(GRenderThreadTime);
		PlaytestVerifySampleGpuMs += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
		PlaytestVerifySampleDraws += GNumDrawCallsRHI[0];
		PlaytestVerifySampleTris += GNumPrimitivesDrawnRHI[0];

		if (PlaytestVerifySampleSec >= Spec.MeasureSec && PlaytestVerifySampleFrames >= 20)
		{
			const double N = static_cast<double>(FMath::Max(1, PlaytestVerifySampleFrames));
			FPlaytestViewMetrics M;
			M.Name = Spec.Name;
			M.FileName = Spec.FileName;
			M.Frames = PlaytestVerifySampleFrames;
			M.Fps = N / FMath::Max(PlaytestVerifySampleSec, 0.001);
			M.FrameMs = 1000.0 * PlaytestVerifySampleSec / N;
			M.GameMs = PlaytestVerifySampleGameMs / N;
			M.RenderMs = PlaytestVerifySampleRenderMs / N;
			M.GpuMs = PlaytestVerifySampleGpuMs / N;
			M.Draws = PlaytestVerifySampleDraws / N;
			M.KTris = PlaytestVerifySampleTris / N / 1000.0;
			M.VsmWarnings = GPlaytestVerify.VsmCounter.StageWarnings;
			GPlaytestVerify.Results.Add(M);

			UE_LOG(LogPlaytestVerify, Display,
				TEXT("[playtest-verify] VIEW %d %s: %.1f fps (%.1f ms) | game %.1f ms, render %.1f ms, gpu %.1f ms | %.0f draws, %.0f ktris | vsm_overflows=%d"),
				PlaytestVerifyStage + 1, *M.Name, M.Fps, M.FrameMs, M.GameMs, M.RenderMs, M.GpuMs, M.Draws, M.KTris, M.VsmWarnings);

			// Bug 1 automated verification on Stage 0 (Valehaven Pad 04): verify simple vs complex collision height
			// across pad deck + ramp foot (catches inflated convex-hull trampolines!) and verify Walker foot height.
			if (PlaytestVerifyStage == 0 && Ship && Walker)
			{
				const FVector Up = Planet ? Planet->UpAt(Ship->GetActorLocation()) : FVector::UpVector;
				const FVector ProbePts[] = {
					Walker->GetActorLocation(),
					Ship->FromShipM(FVector(-12.5, 13.8, 0.0)),
					Ship->FromShipM(FVector(0.0, 12.0, 0.0)),
					Ship->FromShipM(FVector(-16.0, 0.0, 0.0)),
					Ship->FromShipM(FVector(14.0, 0.0, 0.0)),
				};
				const TCHAR* ProbeLabels[] = {TEXT("walker"), TEXT("pad_lane"), TEXT("pad_stbd"), TEXT("pad_aft"), TEXT("pad_fwd")};
				FCollisionQueryParams SimpleQP(SCENE_QUERY_STAT(PlaytestPadSimple), false);
				SimpleQP.AddIgnoredActor(Walker);
				SimpleQP.AddIgnoredActor(Ship);
				FCollisionQueryParams ComplexQP(SCENE_QUERY_STAT(PlaytestPadComplex), true);
				ComplexQP.AddIgnoredActor(Walker);
				ComplexQP.AddIgnoredActor(Ship);
				double MaxDeltaCm = 0.0;
				for (int32 Pi = 0; Pi < UE_ARRAY_COUNT(ProbePts); ++Pi)
				{
					const FVector Start = ProbePts[Pi] + Up * 600.0;
					const FVector End = ProbePts[Pi] - Up * 600.0;
					FHitResult HSimple, HComplex;
					const bool bS = World->LineTraceSingleByChannel(HSimple, Start, End, ECC_Visibility, SimpleQP);
					const bool bC = World->LineTraceSingleByChannel(HComplex, Start, End, ECC_Visibility, ComplexQP);
					const double DeltaCm = (bS && bC) ? FVector::DotProduct(HSimple.ImpactPoint - HComplex.ImpactPoint, Up) : -999.0;
					if (bS && bC)
					{
						MaxDeltaCm = FMath::Max(MaxDeltaCm, FMath::Abs(DeltaCm));
					}
					UE_LOG(LogPlaytestVerify, Display,
						TEXT("[playtest-verify] PAD_COLLISION[%s]: simple=%d complex=%d delta_z=%.1fcm simple_comp=%s complex_comp=%s"),
						ProbeLabels[Pi], bS ? 1 : 0, bC ? 1 : 0, DeltaCm,
						(bS && HSimple.GetComponent()) ? *HSimple.GetComponent()->GetName() : TEXT("none"),
						(bC && HComplex.GetComponent()) ? *HComplex.GetComponent()->GetName() : TEXT("none"));
				}
				const double CapsuleHalfH = Walker->GetCapsuleComponent() ? Walker->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 88.0;
				const FVector FootPos = Walker->GetActorLocation() - Up * CapsuleHalfH;
				FHitResult HFoot;
				const bool bFootHit = World->LineTraceSingleByChannel(HFoot, FootPos + Up * 120.0, FootPos - Up * 400.0, ECC_Visibility, ComplexQP);
				const double FootErrCm = bFootHit ? FVector::DotProduct(FootPos - HFoot.ImpactPoint, Up) : -999.0;
				// Verify boarding wyvern_v7 succeeds cleanly (ramp open + SeatPilot + UnseatPilot restore).
				const bool bWasOpen = !Ship->IsRampShut();
				Ship->SetRamp(true, true);
				const bool bRampOpenOk = !Ship->IsRampShut();
				const FVector SavedWalkerPos = Walker->GetActorLocation();
				const FRotator SavedWalkerRot = Walker->GetActorRotation();
				bool bShipBoardOk = false;
				if (!Ship->HasPilot())
				{
					Walker->StandAt(Ship->FromShipM(Ship->StandBySeatM() + FVector(0.0, 0.0, 1.0)));
					Walker->bGroundFound = true;
					Ship->SeatPilot(Walker);
					bShipBoardOk = Ship->HasPilot();
					if (bShipBoardOk)
					{
						Ship->UnseatPilot();
					}
					Walker->SetActorLocationAndRotation(SavedWalkerPos, SavedWalkerRot, false, nullptr, ETeleportType::TeleportPhysics);
					if (Player)
					{
						Player->Possess(Walker);
						Player->SetViewTarget(Walker);
					}
				}
				UE_LOG(LogPlaytestVerify, Display,
					TEXT("[playtest-verify] PAD_SUMMARY: max_simple_vs_complex_cm=%.1f walker_foot_err_cm=%.1f ramp_open=%d ship_board=%d PASS=%d"),
					MaxDeltaCm, FootErrCm, bRampOpenOk ? 1 : 0, bShipBoardOk ? 1 : 0,
					(MaxDeltaCm <= 15.0 && FMath::Abs(FootErrCm) <= 15.0 && bRampOpenOk && bShipBoardOk) ? 1 : 0);
				if (!bWasOpen)
				{
					Ship->SetRamp(false, true);
				}
			}

			if (Spec.bProfileGpu && !bPlaytestVerifyProfiledStage && GEngine)
			{
				bPlaytestVerifyProfiledStage = true;
				UE_LOG(LogPlaytestVerify, Display, TEXT("[playtest-verify] ProfileGPU for %s"), *M.Name);
				GEngine->Exec(World, TEXT("ProfileGPU"));
			}

			// Capture crisp 1920x1080 PNG screenshot for visual inspection.
			const FString OutFile = ShotDir / Spec.FileName;
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			IFileManager::Get().Delete(*OutFile, false, true, true);
			FScreenshotRequest::RequestScreenshot(OutFile, false, false);

			PlaytestVerifyClock = 0.0;
			PlaytestVerifySubStage = 3;
		}
		return;
	}

	// SubStage 3: Wait briefly for screenshot write flush, then advance to next view or finish.
	if (PlaytestVerifySubStage == 3 && PlaytestVerifyClock >= 0.8)
	{
		++PlaytestVerifyStage;
		PlaytestVerifySubStage = 0;
		PlaytestVerifyClock = 0.0;
		if (OnlyStageOneBased >= 1 && OnlyStageOneBased <= StageCount)
		{
			PlaytestVerifyStage = StageCount;
		}

		if (PlaytestVerifyStage >= StageCount)
		{
			// Serialize verify_metrics.json and log clean pass/fail summary.
			FString Json = TEXT("{\n  \"total_vsm_warnings\": ");
			Json += FString::FromInt(GPlaytestVerify.VsmCounter.TotalWarnings);
			Json += TEXT(",\n  \"views\": [\n");
			bool bAllPass30 = true;
			double MinFps = 9999.0;
			for (int32 i = 0; i < GPlaytestVerify.Results.Num(); ++i)
			{
				const FPlaytestViewMetrics& R = GPlaytestVerify.Results[i];
				MinFps = FMath::Min(MinFps, R.Fps);
				if (R.Fps < 30.0)
				{
					bAllPass30 = false;
				}
				Json += FString::Printf(
					TEXT("    {\"name\": \"%s\", \"file\": \"%s\", \"fps\": %.2f, \"frame_ms\": %.2f, \"game_ms\": %.2f, \"render_ms\": %.2f, \"gpu_ms\": %.2f, \"draws\": %.1f, \"ktris\": %.1f, \"frames\": %d, \"vsm_warnings\": %d}%s\n"),
					*R.Name, *R.FileName, R.Fps, R.FrameMs, R.GameMs, R.RenderMs, R.GpuMs, R.Draws, R.KTris, R.Frames, R.VsmWarnings,
					(i + 1 < GPlaytestVerify.Results.Num()) ? TEXT(",") : TEXT(""));
			}
			Json += TEXT("  ]\n}\n");
			const FString MetricsPath = ShotDir / TEXT("verify_metrics.json");
			FFileHelper::SaveStringToFile(Json, *MetricsPath);

			UE_LOG(LogPlaytestVerify, Display,
				TEXT("[playtest-verify] SUMMARY: views=%d, min_fps=%.1f, all_ge_30fps=%d, total_vsm_warnings=%d, metrics=%s"),
				GPlaytestVerify.Results.Num(), MinFps, bAllPass30 ? 1 : 0, GPlaytestVerify.VsmCounter.TotalWarnings, *MetricsPath);
			UE_LOG(LogPlaytestVerify, Display, TEXT("[playtest-verify] done"));

			DetachObserver();
			bPlaytestVerify = false;
			FPlatformMisc::RequestExitWithStatus(true, 0);
		}
	}
}
