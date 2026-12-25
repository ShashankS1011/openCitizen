// Comprehensive 6-Suite, 34-Scenario Automated QA Screenshot + Telemetry Harness (-AutoQA).
// Invoked on packaged Linux Vulkan SM6 builds via:
//   SpaceGame -NoNpcs -AutoQA -AutoQASuite=<all|motion_cam|meridian_deep|mos_karran|outposts|stations|planets>
//             -AutoQAShotDir=<dir> -RenderOffScreen -vulkan -sm6 -Windowed -ForceRes -ResX=1920 -ResY=1080
//             -Unattended -NoSound -NoSplash -nopause
//
// Captures 1920x1080 PNG screenshots and writes structured `auto_qa_metrics.json` containing:
//   - Sustained FPS, FrameMs, P95FrameMs, P99FrameMs, MaxSpikeMs, GameMs, RenderMs, GpuMs, Draws, KTris
//   - Thread-safe GLog hygiene counters (VSM overflows, invalid Nanite materials, missing blocks,
//     legacy surfaces, missing packages, ensure errors, log errors) from startup and per stage
//   - Active-motion Camera & Stutter Recorder (cam_jerk_mean_cm, cam_jerk_max_cm, cam_z_jitter_cm,
//     boom_delta_max_cm, boom_reversals, boom_reversals_per_sec, frame_dt_p99_ms, stutter_frames)
//   - Grounding & Collision Probe on every foot-grounded site (foot_err_cm, max_simple_vs_complex_cm)
//   - Grass Perimeter Distance Probe at Valehaven (exact distance in meters from pad/town edge to grass_near)

#include "SpaceGameMode.h"
#include "SpaceReview.h"
#include "SpaceOutpostViews.h"
#include "SpaceFrontierSurvey.h"
#include "SpaceFrontierMarginsSurvey.h"
#include "SpaceSurfaceDetail.h"
#include "SpaceArchiveSurvey.h"
#include "SpaceReadingSurvey.h"
#include "SpaceViaductSurvey.h"
#include "SpaceHarbourSurvey.h"
#include "SpaceGallerySurvey.h"
#include "SpaceWindwardSurvey.h"
#include "SpaceMeshWatch.h"
#include "SpaceMeridianQuarters.h"
#include "SpaceQuarterSurvey.h"
#include "SpaceDockSurvey.h"
#include "SpaceConcourseSurvey.h"
#include "SpaceHomesSurvey.h"
#include "SpaceShopsSurvey.h"
#include "SpaceSoukSurvey.h"
#include "SpaceMedinaVista.h"
#include "SpaceStreetSurvey.h"
#include "SpaceFringeSurvey.h"
#include "SpaceFacadeSurvey.h"
#include "SpaceTypeSurvey.h"
#include "SpaceKharisSigns.h"
#include "SpaceTextureReview.h"
#include "SpaceCoverReview.h"

#include "Algo/Sort.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Camera/PlayerCameraManager.h"
#include "SpaceCaravan.h"
#include "Components/CapsuleComponent.h"
#include "Components/RectLightComponent.h"
#include "Components/HierarchicalInstancedStaticMeshComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Dom/JsonObject.h"
#include "Engine/DirectionalLight.h"
#include "Engine/SkeletalMesh.h"
#include "Engine/Engine.h"
#include "EngineUtils.h"
#include "Engine/StaticMesh.h"
#include "GameFramework/HUD.h"
#include "GameFramework/PlayerController.h"
#include "HAL/CriticalSection.h"
#include "HAL/FileManager.h"
#include "Misc/CommandLine.h"
#include "Misc/ScopeExit.h"
#include "Misc/FileHelper.h"
#include "Misc/OutputDevice.h"
#include "Misc/OutputDeviceRedirector.h"
#include "Misc/Parse.h"
#include "Misc/Paths.h"
#include "Misc/ScopeLock.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "PlanetActor.h"
#include "PlanetBiomeRuntime.h"
#include "PlanetChunkMesh.h"
#include "PlanetNoise.h"
#include "PlanetScatter.h"
#include "PlanetWoodland.h"
#include "PlanetRiverBank.h"
#include "PlanetRushes.h"
#include "PlanetTerrain.h"
#include "PlanetWeather.h"
#include "PlanetUnreal.h"
#include "RHI.h"
#include "RHIStats.h"
#include "RenderCore.h"
#include "RenderTimer.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceFaceAnimInstance.h"
#include "SpaceCityInteriors.h"
#include "SpaceMetaHuman.h"
#include "SpaceMotionTake.h"
#include "SpaceStopTake.h"
#include "SpaceFightTake.h"
#include "SpaceActTake.h"
#include "SpaceHoldTake.h"
#include "SpaceHudTake.h"
#include "SpaceLog.h"
#include "SpaceCrewTake.h"
#include "SpaceWardrobeTake.h"
#include "SpaceLookTake.h"
#include "SpaceDashTake.h"
#include "SpaceNestTake.h"
#include "SpaceSetDownTake.h"
#include "SpaceWyvernTake.h"
#include "SpacePatronTake.h"
#include "SpaceDailyTake.h"
#include "SpaceBodyTake.h"
#include "SpaceCarryTake.h"
#include "SpaceBodyTape.h"
#include "SpaceBodyThings.h"
#include "SpaceDogfightTake.h"
#include "SpaceCloudscape.h"
#include "SpacePlanetTake.h"
#include "SpaceReviewCamera.h"
#include "SpaceBenchTake.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "SpaceMedinaTake.h"
#include "SpaceOrbitalTake.h"
#include "SpaceFerryTake.h"
#include "SpaceConcordTake.h"
#include "SpaceCapitalTake.h"
#include "SpaceStreetcarTake.h"
#include "SpaceTernTake.h"
#include "SpaceShuttleTake.h"
#include "SpaceRainTake.h"
#include "SpaceArcadeTake.h"
#include "SpaceAvenueTake.h"
#include "SpacePadArrival.h"
#include "SpaceSaffronTake.h"
#include "SpaceGalleyTake.h"
#include "SpaceCourierTake.h"
#include "SpaceWalkTake.h"
#include "SpaceFlightVisit.h"
#include "SpaceStreetTake.h"
#include "SpaceFieldTake.h"
#include "SpaceReplyTake.h"
#include "SpacePadTake.h"
#include "SpacePanelTake.h"
#include "SpaceResidentTake.h"
#include "SpaceGazeReview.h"
#include "SpaceArmReview.h"
#include "SpaceShip.h"
#include "SpaceSite.h"
#include "SpaceSystem.h"
#include "UnrealClient.h"
#include "GroomAsset.h"
#include "GroomBindingAsset.h"
#include "GroomComponent.h"
#include "SpaceSmartObjectRegistry.h"
#include "SpaceMeridianChoice.h"

DEFINE_LOG_CATEGORY_STATIC(LogAutoQA, Display, All);

#include "SpaceVisitorTake.inl"

namespace SpaceAutoQADetail
{
	// Regression destinations are independent of the journey code. Reading
	// its actual output as the expected stop would let a misrouted gate pass.
	struct FTransitTrip
	{
		int32 Id;
		const TCHAR* Spot;
		double PitchRad;
		FVector Arrival;
	};

	const FTransitTrip* TripFor(int32 Id)
	{
		static const FTransitTrip Cases[] = {
			{62, TEXT("next_ticket_gate"), -.16, FVector(18.399, 442.487, 7.51)},
			{63, TEXT("next_return_gate"), -.41, FVector(191.729, 246.342, 6.36)},
			{94, TEXT("next_ferry"), -.13, FVector(-682.307, -86.041, 1.406)},
			{95, TEXT("next_express"), -.10, FVector(3066.971, -312.161, -5.652)},
		};
		for (const FTransitTrip& Entry : Cases) { if (Entry.Id == Id) { return &Entry; } }
		return nullptr;
	}

	// Dropping a transient NPC on save changes all subsequent indices. Exercise
	// actual JSON fields and reload on an isolated population, never a user slot.
	bool VerifyDispatchPersistence()
	{
		TUniquePtr<FSpaceFactions> Ledger = MakeUnique<FSpaceFactions>();
		Ledger->Build(948u);
		Ledger->Stranger(ESpaceFaction::Guild, 0, TEXT("visitor"), TEXT("traveller"), 1u);
		FSpacePerson& Author = Ledger->Staff(FSpaceSystem::Outpost, 8, TEXT("trader"), 12u);
		FSpacePerson& Neighbour = Ledger->Staff(FSpaceSystem::Outpost, 10000029, TEXT("mechanic"), 13u);
		const int32 Elsewhere = Ledger->Staff(FSpaceSystem::Meridian, 10000029, TEXT("mechanic"), 14u).Id;
		const int32 InitialId = Neighbour.Id;
		Author.Visits = 3;
		const int32 InitialRegard = Author.Regard;
		if (Ledger->ShareStory(Author.Id, 2) || !Ledger->ShareStory(Author.Id, 1)
			|| Ledger->ShareStory(Author.Id, 0) || Author.Regard != InitialRegard + 3) { return false; }
		if (Ledger->BeginLetter(Author.Id, Author.Id, 4) || Ledger->BeginLetter(Author.Id, Elsewhere, 4)
			|| !Ledger->BeginLetter(Author.Id, InitialId, 4) || Ledger->DeliverLetter(Elsewhere, 4)
			|| Ledger->BeginLetter(InitialId, Author.Id, 4)) { return false; }
		const TSharedRef<FJsonObject> MidJob = Ledger->Save();
		Ledger->Load(MidJob);
		const FSpacePerson* From = Ledger->LetterSender();
		const FSpacePerson* To = Ledger->LetterRecipient();
		if (!To || !From || To->Id == InitialId || To->Spot != 10000029 || To->Place != FSpaceSystem::Outpost
			|| From->Visits != 3 || From->Spot != 8 || From->StoryAnswer != 1 || Ledger->ShareStory(From->Id, 1)) { return false; }
		const int32 Regard = From->Regard;
		if (!Ledger->DeliverLetter(To->Id, 4) || Ledger->DeliverLetter(To->Id, 4)
			|| From->Regard <= Regard || From->LastFavourDay != 4 || Ledger->BeginLetter(From->Id, To->Id, 4)) { return false; }
		const TSharedRef<FJsonObject> Finished = Ledger->Save();
		Ledger->Load(Finished);
		const int32 SenderId = Ledger->Staff(FSpaceSystem::Outpost, 8, TEXT("trader"), 12u).Id;
		const int32 RecipientId = Ledger->Staff(FSpaceSystem::Outpost, 10000029, TEXT("mechanic"), 13u).Id;
		if (Ledger->LetterRecipient() || Ledger->BeginLetter(SenderId, RecipientId, 4)
			|| !Ledger->BeginLetter(SenderId, RecipientId, 5)) { return false; }
		Ledger->CancelLetter();
		if (Ledger->DeliverLetter(RecipientId, 5)) { return false; }
		MidJob->SetNumberField(TEXT("letter_to"), 800000);
		Ledger->Load(MidJob);
		return Ledger->LetterRecipient() == nullptr && Ledger->LetterSender() == nullptr;
	}

	struct FLogHygieneCounts
	{
		int32 VsmWarnings = 0;
		int32 InvalidNaniteMaterials = 0;
		int32 MissingBlocks = 0;
		int32 LegacySurfaces = 0;
		int32 MissingPackages = 0;
		int32 EnsureErrors = 0;
		int32 LogErrors = 0;
		int32 TickCycles = 0;
	};

	class FAutoQALogObserver final : public FOutputDevice
	{
	public:
		FCriticalSection Mutex;
		FLogHygieneCounts Total;
		FLogHygieneCounts Stage;
		TArray<FString> SampleViolations;

		void ResetStage()
		{
			FScopeLock Lock(&Mutex);
			Stage = FLogHygieneCounts();
		}

		FLogHygieneCounts SnapshotStage()
		{
			FScopeLock Lock(&Mutex);
			return Stage;
		}

		FLogHygieneCounts SnapshotTotal()
		{
			FScopeLock Lock(&Mutex);
			return Total;
		}

		TArray<FString> SnapshotSamples()
		{
			FScopeLock Lock(&Mutex);
			return SampleViolations;
		}

		virtual void Serialize(const TCHAR* V, ELogVerbosity::Type Verbosity, const FName& Category) override
		{
			if (!V || !*V)
			{
				return;
			}
			// Ignore our own AutoQA summary lines so we never self-count!
			if (Category == FName(TEXT("LogAutoQA")))
			{
				return;
			}

			FScopeLock Lock(&Mutex);
			auto RecordSample = [this](const TCHAR* Tag, const TCHAR* Line)
			{
				if (SampleViolations.Num() < 48)
				{
					FString Trimmed(Line);
					Trimmed.TrimStartAndEndInline();
					if (Trimmed.Len() > 220)
					{
						Trimmed.LeftInline(220);
					}
					SampleViolations.Add(FString::Printf(TEXT("[%s] %s"), Tag, *Trimmed));
				}
			};

			if (FCString::Stristr(V, TEXT("Non-Nanite Marking Job Queue overflow")) != nullptr
				|| (FCString::Stristr(V, TEXT("[VSM]")) != nullptr && FCString::Stristr(V, TEXT("overflow")) != nullptr))
			{
				++Total.VsmWarnings;
				++Stage.VsmWarnings;
				RecordSample(TEXT("VSM"), V);
			}

			if ((FCString::Stristr(V, TEXT("Nanite")) != nullptr && FCString::Stristr(V, TEXT("invalid")) != nullptr)
				|| (FCString::Stristr(V, TEXT("Nanite")) != nullptr && FCString::Stristr(V, TEXT("not supported")) != nullptr)
				|| FCString::Stristr(V, TEXT("missing usage flag Nanite")) != nullptr
				|| (FCString::Stristr(V, TEXT("Nanite")) != nullptr && FCString::Stristr(V, TEXT("disallowed")) != nullptr))
			{
				++Total.InvalidNaniteMaterials;
				++Stage.InvalidNaniteMaterials;
				RecordSample(TEXT("NANITE_MAT"), V);
			}

			if (FCString::Stristr(V, TEXT("not yet imported")) != nullptr
				|| FCString::Stristr(V, TEXT("no block called")) != nullptr
				|| FCString::Stristr(V, TEXT("missing block")) != nullptr)
			{
				++Total.MissingBlocks;
				++Stage.MissingBlocks;
				RecordSample(TEXT("MISSING_BLOCK"), V);
			}

			if (const TCHAR* LegacyPtr = FCString::Stristr(V, TEXT(" legacy surfaces")))
			{
				// Parse "<N> legacy surfaces" from SpaceSite build telemetry line.
				const TCHAR* Scan = LegacyPtr;
				while (Scan > V && (Scan[-1] == TEXT(' ') || (Scan[-1] >= TEXT('0') && Scan[-1] <= TEXT('9'))))
				{
					--Scan;
				}
				const int32 ParsedLegacy = FCString::Atoi(Scan);
				if (ParsedLegacy > 0)
				{
					Total.LegacySurfaces += ParsedLegacy;
					Stage.LegacySurfaces += ParsedLegacy;
					RecordSample(TEXT("LEGACY_SURF"), V);
				}
			}
			else if (FCString::Stristr(V, TEXT("legacy surface")) != nullptr
				|| FCString::Stristr(V, TEXT("legacy fallback material")) != nullptr)
			{
				++Total.LegacySurfaces;
				++Stage.LegacySurfaces;
				RecordSample(TEXT("LEGACY_SURF"), V);
			}

			if (FCString::Stristr(V, TEXT("DoesPackageExist")) != nullptr
				|| FCString::Stristr(V, TEXT("Can't find file '/Game/")) != nullptr
				|| FCString::Stristr(V, TEXT("Failed to find object 'StaticMesh /Game/")) != nullptr
				|| FCString::Stristr(V, TEXT("Failed to find object 'SkeletalMesh /Game/")) != nullptr
				|| FCString::Stristr(V, TEXT("Failed to find object 'Material")) != nullptr)
			{
				++Total.MissingPackages;
				++Stage.MissingPackages;
				RecordSample(TEXT("MISSING_PKG"), V);
			}

			if (FCString::Stristr(V, TEXT("Ensure condition failed")) != nullptr
				|| FCString::Stristr(V, TEXT("ensureAlways")) != nullptr)
			{
				++Total.EnsureErrors;
				++Stage.EnsureErrors;
				RecordSample(TEXT("ENSURE"), V);
			}

			if (Category == FName(TEXT("LogTick")) && FCString::Stristr(V, TEXT("form a cycle")))
			{
				++Total.TickCycles;
				++Stage.TickCycles;
				RecordSample(TEXT("TICK_CYCLE"), V);
			}

			if (Verbosity == ELogVerbosity::Error || Verbosity == ELogVerbosity::Fatal)
			{
				++Total.LogErrors;
				++Stage.LogErrors;
				RecordSample(TEXT("ERROR"), V);
			}
		}
	};

	struct FMotionFrameSample
	{
		FVector CamLoc = FVector::ZeroVector;
		FRotator CamRot = FRotator::ZeroRotator;
		FVector ActorLoc = FVector::ZeroVector;
		double BoomLenCm = 0.0;
		double DeltaSec = 0.0;
		uint64 FrameId = 0;
		double WallSec = 0., GameMs = 0., RenderMs = 0., RHIMs = 0., GPUMs = 0.;
		uint32 Draws = 0;
	};

	struct FMotionMetrics
	{
		bool bRecorded = false;
		int32 MotionFrames = 0;
		double DurationSec = 0.0;
		double CamJerkMeanCm = 0.0;
		double CamJerkMaxCm = 0.0;
		double CamZJitterCm = 0.0;
		double BoomDeltaMaxCm = 0.0;
		int32 BoomReversals = 0;
		double BoomReversalsPerSec = 0.0;
		double FrameDtP99Ms = 0.0;
		int32 StutterFrames = 0;
	};

	struct FGrassProbeMetrics
	{
		bool bRecorded = false;
		double PadEdgeMinM = -1.0;
		double PadEdgeMedianM = -1.0;
		double TownEdgeMinM = -1.0;
		int32 VisibleInstances = 0;
		int32 ActiveGrassComponents = 0;
	};

	struct FAutoQAStageMetrics
	{
		int32 Index = 0; // 1-based canonical ID (1..34)
		FString Suite;
		FString Name;
		FString FileName;
		FString Note;
		bool bSkipped = false;
		double Fps = 0.0;
		double FrameMs = 0.0;
		double P95FrameMs = 0.0;
		double P99FrameMs = 0.0;
		double MaxSpikeMs = 0.0;
		double GameMs = 0.0;
		double RenderMs = 0.0;
		double GpuMs = 0.0;
		double Draws = 0.0;
		double KTris = 0.0;
		int32 Frames = 0;
		FLogHygieneCounts Hygiene;
		// Grounding probe
		bool bTerrainProbe = false;
		bool bSurfaceVisible = false;
		int32 TerrainExchanges = 0;
		int32 TerrainMeshes = 0;
		bool bGroundingProbed = false;
		double FootErrCm = 0.0;
		double MaxSimpleVsComplexCm = 0.0;
		bool bHasPadBoardingCheck = false;
		bool bRampOpenOk = false;
		bool bShipBoardOk = false;
		// Motion stutter probe
		FMotionMetrics Motion;
		// Grass cutoff probe
		FGrassProbeMetrics Grass;
		bool bCharacterProbe = false;
		bool bHasFace = false;
		bool bHasBodyAnim = false;
		double StrideRangeCm = 0.0;
		int32 NearbyPeople = 0;
		bool bActionProbed = false;
		bool bActionPassed = false;
		double PeakJaw = 0.0;
		bool bFlightProbe = false;
		double AltitudeM = 0.0;
		double SpeedMps = 0.0;
		double BankDeg = 0.0;
		double CourseChangeDeg = 0.0;
		double AirDensity = 0.0;
		double Wing = 0.0;
	};

	enum class EMotionKind : uint8
	{
		None = 0,
		OnFoot1P,
		OnFoot3P,
		Ship3P,
	};

// -PlanetWalkAt=lat,lon,heading (stage 3); empty without it.
static TArray<double> WalkAcross()
{
	TArray<double> Out;
	FString Given;
	if (FParse::Value(FCommandLine::Get(), TEXT("PlanetWalkAt="), Given, false))
	{
		TArray<FString> Parts;
		Given.ParseIntoArray(Parts, TEXT(","));
		for (const FString& Each : Parts) { Out.Add(FCString::Atod(*Each)); }
	}
	return Out;
}

	struct FAutoQAStageSpec
	{
		int32 Id; // 1..34 for all, higher IDs opt in
		const TCHAR* Suite;
		const TCHAR* Name;
		const TCHAR* FileName;
		double SettleSec;
		double MeasureSec;
		bool bFootGrounded;
		EMotionKind Motion;

		bool IsTerrainSurvey() const { return (Id>=344 && Id<=351) || (Id>=382 && Id<=385) || (Id>=389 && Id<=409); }
	};

	// Canonical 6 Suites, 34 Real In-Game Scenarios.
	const FAutoQAStageSpec GStages[] = {
		// Suite 1: motion_cam (6 shots)
		{ 1, TEXT("motion_cam"),    TEXT("01_valehaven_pad_grounding"),       TEXT("01_valehaven_pad_grounding.png"),       3.5, 2.2, true,  EMotionKind::None },
		{ 2, TEXT("motion_cam"),    TEXT("02_onfoot_1p_motion"),              TEXT("02_onfoot_1p_motion.png"),              1.5, 3.2, true,  EMotionKind::OnFoot1P },
		{ 3, TEXT("motion_cam"),    TEXT("03_onfoot_3p_stutter"),             TEXT("03_onfoot_3p_stutter.png"),             1.8, 3.8, true,  EMotionKind::OnFoot3P },
		{ 4, TEXT("motion_cam"),    TEXT("04_valehaven_grass_cutoff"),        TEXT("04_valehaven_grass_cutoff.png"),        4.5, 2.0, false, EMotionKind::None },
		{ 5, TEXT("motion_cam"),    TEXT("05_ship_interior_cockpit"),         TEXT("05_ship_interior_cockpit.png"),         2.2, 2.0, false, EMotionKind::None },
		{ 6, TEXT("motion_cam"),    TEXT("06_ship_flight_3p_burst"),          TEXT("06_ship_flight_3p_burst.png"),          3.2, 3.5, false, EMotionKind::Ship3P },

		// Suite 2: meridian_deep (8 shots)
		{ 7, TEXT("meridian_deep"), TEXT("07_meridian_promenade_1p"),         TEXT("07_meridian_promenade_1p.png"),         5.0, 2.2, true,  EMotionKind::None },
		{ 8, TEXT("meridian_deep"), TEXT("08_meridian_downtown_intersection"),TEXT("08_meridian_downtown_intersection.png"),3.2, 2.0, true,  EMotionKind::None },
		{ 9, TEXT("meridian_deep"), TEXT("09_meridian_alley_puddles"),        TEXT("09_meridian_alley_puddles.png"),        3.2, 2.0, true,  EMotionKind::None },
		{10, TEXT("meridian_deep"), TEXT("10_meridian_capitol_plaza_seam"),   TEXT("10_meridian_capitol_plaza_seam.png"),   3.0, 2.0, false, EMotionKind::None },
		{11, TEXT("meridian_deep"), TEXT("11_meridian_subway_transit"),       TEXT("11_meridian_subway_transit.png"),       3.0, 2.0, true,  EMotionKind::None },
		{12, TEXT("meridian_deep"), TEXT("12_meridian_terrace_slope"),        TEXT("12_meridian_terrace_slope.png"),        3.0, 2.0, true,  EMotionKind::None },
		{13, TEXT("meridian_deep"), TEXT("13_meridian_interior_walkin"),      TEXT("13_meridian_interior_walkin.png"),      3.2, 2.0, true,  EMotionKind::None },
		{14, TEXT("meridian_deep"), TEXT("14_meridian_aerial_east_west"),     TEXT("14_meridian_aerial_east_west.png"),     3.5, 2.2, false, EMotionKind::None },

		// Suite 3: mos_karran (5 shots)
		{15, TEXT("mos_karran"),    TEXT("15_mos_karran_pad_gate"),           TEXT("15_mos_karran_pad_gate.png"),           5.0, 2.2, true,  EMotionKind::None },
		{16, TEXT("mos_karran"),    TEXT("16_mos_karran_medina_alley"),       TEXT("16_mos_karran_medina_alley.png"),       3.0, 2.0, true,  EMotionKind::None },
		{17, TEXT("mos_karran"),    TEXT("17_mos_karran_interior"),           TEXT("17_mos_karran_interior.png"),           3.0, 2.0, true,  EMotionKind::None },
		{18, TEXT("mos_karran"),    TEXT("18_mos_karran_aerial"),             TEXT("18_mos_karran_aerial.png"),             3.0, 2.0, false, EMotionKind::None },
		{19, TEXT("mos_karran"),    TEXT("19_kharis_redrock_flora"),          TEXT("19_kharis_redrock_flora.png"),          5.0, 2.0, false, EMotionKind::None },

		// Suite 4: outposts (6 shots)
		{20, TEXT("outposts"),      TEXT("20_valehaven_plaza_interior"),      TEXT("20_valehaven_plaza_interior.png"),      4.5, 2.0, true,  EMotionKind::None },
		{21, TEXT("outposts"),      TEXT("21_obsidian_forge_cinder"),         TEXT("21_obsidian_forge_cinder.png"),         5.0, 2.2, true,  EMotionKind::None },
		{22, TEXT("outposts"),      TEXT("22_frostveil_spire_vesper"),        TEXT("22_frostveil_spire_vesper.png"),        5.0, 2.2, true,  EMotionKind::None },
		{23, TEXT("outposts"),      TEXT("23_frosthold_hale"),                TEXT("23_frosthold_hale.png"),                4.5, 2.0, true,  EMotionKind::None },
		{24, TEXT("outposts"),      TEXT("24_tidewatch_pelagos"),             TEXT("24_tidewatch_pelagos.png"),             4.5, 2.0, true,  EMotionKind::None },
		{25, TEXT("outposts"),      TEXT("25_tycho_deep_pale"),               TEXT("25_tycho_deep_pale.png"),               4.5, 2.0, true,  EMotionKind::None },

		// Suite 5: stations (4 shots)
		{26, TEXT("stations"),      TEXT("26_highport_exterior"),             TEXT("26_highport_exterior.png"),             26.0, 2.0, false, EMotionKind::None },
		{27, TEXT("stations"),      TEXT("27_highport_pad_concourse"),        TEXT("27_highport_pad_concourse.png"),        3.2, 2.0, true,  EMotionKind::None },
		{28, TEXT("stations"),      TEXT("28_anchorage_exterior_pad"),        TEXT("28_anchorage_exterior_pad.png"),        4.0, 2.0, false, EMotionKind::None },
		{29, TEXT("stations"),      TEXT("29_orbit_atmosphere_view"),         TEXT("29_orbit_atmosphere_view.png"),         4.0, 2.0, false, EMotionKind::None },

		// Suite 6: planets (5 shots)
		{30, TEXT("planets"),       TEXT("30_arden_meadow_grass"),            TEXT("30_arden_meadow_grass.png"),            5.0, 2.2, false, EMotionKind::None },
		{31, TEXT("planets"),       TEXT("31_arden_conifer_forest"),          TEXT("31_arden_conifer_forest.png"),          5.0, 2.2, false, EMotionKind::None },
		{32, TEXT("planets"),       TEXT("32_arden_foothill_tall_grass"),     TEXT("32_arden_foothill_tall_grass.png"),     5.0, 2.2, false, EMotionKind::None },
		{33, TEXT("planets"),       TEXT("33_arden_shoreline_water"),         TEXT("33_arden_shoreline_water.png"),         5.0, 2.2, false, EMotionKind::None },
		{34, TEXT("planets"),       TEXT("34_vesper_and_cinder_wilds"),       TEXT("34_vesper_and_cinder_wilds.png"),       5.0, 2.2, false, EMotionKind::None },
		// Opt-in. Keep the original 34-view baseline comparable across builds.
		{35, TEXT("characters"), TEXT("35_pilot_portrait"), TEXT("35_pilot_portrait.png"), 3.0, 2.0, false, EMotionKind::None },
		{36, TEXT("characters"), TEXT("36_pilot_stride"), TEXT("36_pilot_stride.png"), 2.0, 3.0, false, EMotionKind::None },
		{37, TEXT("characters"), TEXT("37_dispatch"), TEXT("37_dispatch.png"), 3.0, 2.0, false, EMotionKind::None },
		{38, TEXT("characters"), TEXT("38_market"), TEXT("38_market.png"), 3.0, 2.0, false, EMotionKind::None },
		{39, TEXT("characters"), TEXT("39_workshop"), TEXT("39_workshop.png"), 3.0, 2.0, false, EMotionKind::None },
		{40, TEXT("characters"), TEXT("40_constable"), TEXT("40_constable.png"), 3.0, 2.0, false, EMotionKind::None },
		{41, TEXT("flight"), TEXT("41_wyvern_arden_bank"), TEXT("41_wyvern_arden_bank.png"), 3.2, 6.5, false, EMotionKind::Ship3P },
		{42, TEXT("dialogue"), TEXT("42_first_contact"), TEXT("42_first_contact.png"), 2.5, 1.6, false, EMotionKind::None },
		{43, TEXT("dialogue"), TEXT("43_dispatch_offer"), TEXT("43_dispatch_offer.png"), 1.8, 1.6, false, EMotionKind::None },
		{44, TEXT("dialogue"), TEXT("44_local_wayfinding"), TEXT("44_local_wayfinding.png"), 1.5, 1.6, false, EMotionKind::None },
		{45, TEXT("dialogue"), TEXT("45_message_handover"), TEXT("45_message_handover.png"), 2.0, 1.6, false, EMotionKind::None },
		{46, TEXT("dialogue"), TEXT("46_return_visit"), TEXT("46_return_visit.png"), 1.8, 1.6, false, EMotionKind::None },
		{47, TEXT("meridian_next"), TEXT("47_meridian_next_quay_skyline"), TEXT("47_meridian_next_quay_skyline.png"), 5.5, 2.4, false, EMotionKind::None },
		{48, TEXT("meridian_next"), TEXT("48_meridian_next_promenade"), TEXT("48_meridian_next_promenade.png"), 5.5, 2.4, true, EMotionKind::None },
		{49, TEXT("meridian_next"), TEXT("49_meridian_next_customs"), TEXT("49_meridian_next_customs.png"), 5.5, 2.4, true, EMotionKind::None },
		{50, TEXT("meridian_next"), TEXT("50_meridian_next_cafe"), TEXT("50_meridian_next_cafe.png"), 5.5, 2.4, true, EMotionKind::None },
		{51, TEXT("meridian_next"), TEXT("51_meridian_next_bazaar"), TEXT("51_meridian_next_bazaar.png"), 5.5, 2.4, true, EMotionKind::None },
		{52, TEXT("meridian_next"), TEXT("52_meridian_next_medbay"), TEXT("52_meridian_next_medbay.png"), 5.5, 2.4, true, EMotionKind::None },
		{53, TEXT("meridian_next"), TEXT("53_meridian_next_hab_lobby"), TEXT("53_meridian_next_hab_lobby.png"), 5.5, 2.4, true, EMotionKind::None },
		{54, TEXT("meridian_next"), TEXT("54_meridian_next_transit"), TEXT("54_meridian_next_transit.png"), 5.5, 2.4, true, EMotionKind::None },
		{55, TEXT("meridian_next"), TEXT("55_meridian_next_capitol"), TEXT("55_meridian_next_capitol.png"), 5.5, 2.4, true, EMotionKind::None },
		{56, TEXT("wyvern"), TEXT("56_wyvern_nose"), TEXT("56_wyvern_nose.png"), 3.5, 2.4, false, EMotionKind::None },
		{57, TEXT("wyvern"), TEXT("57_wyvern_aft"), TEXT("57_wyvern_aft.png"), 3.5, 2.4, false, EMotionKind::None },
		{58, TEXT("wyvern"), TEXT("58_wyvern_ramp"), TEXT("58_wyvern_ramp.png"), 3.5, 2.4, false, EMotionKind::None },
		{59, TEXT("wyvern"), TEXT("59_wyvern_cockpit"), TEXT("59_wyvern_cockpit.png"), 3.5, 2.4, false, EMotionKind::None },
		{60, TEXT("wyvern"), TEXT("60_wyvern_power_panel"), TEXT("60_wyvern_power_panel.png"), 3.5, 2.4, false, EMotionKind::None },
		{61, TEXT("wyvern"), TEXT("61_wyvern_liftoff"), TEXT("61_wyvern_liftoff.png"), 5.5, 2.4, false, EMotionKind::Ship3P },
		{62, TEXT("meridian_next"), TEXT("62_meridian_next_arrive_capitol"), TEXT("62_meridian_next_arrive_capitol.png"), 4.5, 2.4, true, EMotionKind::None },
		{63, TEXT("meridian_next"), TEXT("63_meridian_next_arrive_quay"), TEXT("63_meridian_next_arrive_quay.png"), 4.5, 2.4, true, EMotionKind::None },
		{64, TEXT("wyvern"), TEXT("64_wyvern_landing"), TEXT("64_wyvern_landing.png"), 8.0, 2.4, false, EMotionKind::None },
		{65, TEXT("wyvern"), TEXT("65_wyvern_landing_1p"), TEXT("65_wyvern_landing_1p.png"), 8.0, 2.4, false, EMotionKind::None },
		{66, TEXT("wyvern"), TEXT("66_wyvern_open_service"), TEXT("66_wyvern_open_service.png"), 4.0, 2.4, false, EMotionKind::None },
		{67, TEXT("wyvern"), TEXT("67_wyvern_seated_pilot"), TEXT("67_wyvern_seated_pilot.png"), 4.0, 2.4, false, EMotionKind::None },
		{912, TEXT("wyvern"), TEXT("912_wyvern_walk_aboard"), TEXT("912_wyvern_walk_aboard.png"), 6.0, 32.0, false, EMotionKind::None },
		{913, TEXT("wyvern"), TEXT("913_wyvern_under_way"), TEXT("913_wyvern_under_way.png"), 5.0, 30.0, false, EMotionKind::None },
		{68, TEXT("movement"), TEXT("68_walk"), TEXT("68_walk.png"), 2.6, 3.2, false, EMotionKind::None },
		{69, TEXT("movement"), TEXT("69_sprint_brake"), TEXT("69_sprint_brake.png"), 2.6, 3.2, false, EMotionKind::None },
		{70, TEXT("movement"), TEXT("70_sidestep_turn"), TEXT("70_sidestep_turn.png"), 2.6, 3.2, false, EMotionKind::None },
		{71, TEXT("movement"), TEXT("71_crouch"), TEXT("71_crouch.png"), 2.6, 3.2, false, EMotionKind::None },
		{72, TEXT("movement"), TEXT("72_jump_land"), TEXT("72_jump_land.png"), 2.6, 3.2, false, EMotionKind::None },
		{73, TEXT("movement"), TEXT("73_equip"), TEXT("73_equip.png"), 2.6, 3.2, false, EMotionKind::None },
		{74, TEXT("medina"), TEXT("74_tea_room"), TEXT("74_tea_room.png"), 4.7, 1.85, true, EMotionKind::None },
		{75, TEXT("medina"), TEXT("75_spice_shop"), TEXT("75_spice_shop.png"), 4.7, 1.85, true, EMotionKind::None },
		{76, TEXT("medina"), TEXT("76_home"), TEXT("76_home.png"), 4.7, 1.85, true, EMotionKind::None },
		{77, TEXT("medina"), TEXT("77_clinic"), TEXT("77_clinic.png"), 4.7, 1.85, true, EMotionKind::None },
		{78, TEXT("medina"), TEXT("78_noodle_bar"), TEXT("78_noodle_bar.png"), 4.7, 1.85, true, EMotionKind::None },
		{79, TEXT("medina"), TEXT("79_book_shop"), TEXT("79_book_shop.png"), 4.7, 1.85, true, EMotionKind::None },
		{80, TEXT("medina"), TEXT("80_water_trade"), TEXT("80_water_trade.png"), 4.7, 1.85, true, EMotionKind::None },
		{81, TEXT("medina"), TEXT("81_hostel_lobby"), TEXT("81_hostel_lobby.png"), 4.7, 1.85, true, EMotionKind::None },
		{82, TEXT("medina"), TEXT("82_repair_workshop"), TEXT("82_repair_workshop.png"), 4.7, 1.85, true, EMotionKind::None },
		{83, TEXT("medina"), TEXT("83_domed_tea_house"), TEXT("83_domed_tea_house.png"), 4.7, 1.85, true, EMotionKind::None },
		{84, TEXT("medina"), TEXT("84_upper_landing"), TEXT("84_upper_landing.png"), 4.7, 1.85, true, EMotionKind::None },
		{85, TEXT("passerby"), TEXT("85_passerby"), TEXT("85_passerby.png"), 4.6, 1.85, false, EMotionKind::None },
		{86, TEXT("footwork"), TEXT("86_stroll"), TEXT("86_stroll.png"), 2.6, 3.5, false, EMotionKind::None },
		{87, TEXT("footwork"), TEXT("87_walk_corner"), TEXT("87_walk_corner.png"), 2.6, 3.5, false, EMotionKind::None },
		{88, TEXT("footwork"), TEXT("88_turn_in_place"), TEXT("88_turn_in_place.png"), 2.6, 3.5, false, EMotionKind::None },
		{232, TEXT("pilot_stride"), TEXT("232_walk_to_jog"), TEXT("232_walk_to_jog.png"), 2.6, 5.1, false, EMotionKind::None },
		{233, TEXT("pilot_stride"), TEXT("233_sprint_stop"), TEXT("233_sprint_stop.png"), 2.6, 4.2, false, EMotionKind::None },
		{234, TEXT("pilot_stride"), TEXT("234_turns"), TEXT("234_turns.png"), 2.6, 5.4, false, EMotionKind::None },
		{235, TEXT("pilot_stride"), TEXT("235_kneel_1p"), TEXT("235_kneel_1p.png"), 2.6, 5.4, false, EMotionKind::None },
		{236, TEXT("pilot_stairs"), TEXT("236_walk_up"), TEXT("236_walk_up.png"), 3.6, 6.6, false, EMotionKind::None },
		{237, TEXT("pilot_stairs"), TEXT("237_walk_down"), TEXT("237_walk_down.png"), 2.4, 6.6, false, EMotionKind::None },
		{238, TEXT("pilot_stairs"), TEXT("238_jog_up"), TEXT("238_jog_up.png"), 2.4, 6.6, false, EMotionKind::None },
		{239, TEXT("pilot_stairs"), TEXT("239_jog_down_1p"), TEXT("239_jog_down_1p.png"), 2.4, 6.6, false, EMotionKind::None },
		{250, TEXT("pilot_bench"), TEXT("250_bench_turn"), TEXT("250_bench_turn.png"), 3.2, 7.4, false, EMotionKind::None },
		{251, TEXT("pilot_bench"), TEXT("251_bench_1p"), TEXT("251_bench_1p.png"), 2.4, 7.4, false, EMotionKind::None },
		{700, TEXT("weapon_hold"), TEXT("700_rifle_ready"), TEXT("700_rifle_ready.png"), 2.6, 4.2, false, EMotionKind::None },
		{701, TEXT("weapon_hold"), TEXT("701_rifle_aim"), TEXT("701_rifle_aim.png"), 2.6, 4.8, false, EMotionKind::None },
		{702, TEXT("weapon_hold"), TEXT("702_rifle_walk"), TEXT("702_rifle_walk.png"), 2.6, 4.8, false, EMotionKind::None },
		{703, TEXT("weapon_hold"), TEXT("703_rifle_run"), TEXT("703_rifle_run.png"), 2.6, 3.0, false, EMotionKind::None },
		{704, TEXT("weapon_hold"), TEXT("704_rifle_crouch_aim"), TEXT("704_rifle_crouch_aim.png"), 2.6, 4.2, false, EMotionKind::None },
		{705, TEXT("weapon_hold"), TEXT("705_rifle_reload"), TEXT("705_rifle_reload.png"), 2.6, 4.8, false, EMotionKind::None },
		{706, TEXT("weapon_hold"), TEXT("706_pistol_aim"), TEXT("706_pistol_aim.png"), 2.6, 4.8, false, EMotionKind::None },
		{707, TEXT("weapon_hold"), TEXT("707_rifle_aim_1p"), TEXT("707_rifle_aim_1p.png"), 2.6, 4.8, false, EMotionKind::None },
		{708, TEXT("weapon_hold"), TEXT("708_pistol_reload"), TEXT("708_pistol_reload.png"), 2.6, 4.8, false, EMotionKind::None },
		{709, TEXT("weapon_hold"), TEXT("709_pistol_reload_1p"), TEXT("709_pistol_reload_1p.png"), 2.6, 4.8, false, EMotionKind::None },
		{710, TEXT("weapon_hold"), TEXT("710_guard_watch"), TEXT("710_guard_watch.png"), 3.0, 4.8, false, EMotionKind::None },
		{711, TEXT("weapon_hold"), TEXT("711_guard_fight"), TEXT("711_guard_fight.png"), 3.0, 6.0, false, EMotionKind::None },
		{785, TEXT("foot_hud"), TEXT("785_hud_street"), TEXT("785_hud_street.png"), 3.0, 16.0, false, EMotionKind::None },
		{786, TEXT("foot_hud"), TEXT("786_hud_cabin"), TEXT("786_hud_cabin.png"), 3.0, 16.0, false, EMotionKind::None },
		{787, TEXT("foot_hud"), TEXT("787_hud_hold"), TEXT("787_hud_hold.png"), 3.0, 16.0, false, EMotionKind::None },
		{788, TEXT("foot_hud"), TEXT("788_hud_field"), TEXT("788_hud_field.png"), 4.0, 16.0, false, EMotionKind::None },
		{797, TEXT("foot_hud"), TEXT("797_hud_log"), TEXT("797_hud_log.png"), 3.0, 2.0, false, EMotionKind::None },
		{789, TEXT("cover_fight"), TEXT("789_cover_tall"), TEXT("789_cover_tall.png"), 5.0, 22.0, false, EMotionKind::None },
		{790, TEXT("cover_fight"), TEXT("790_cover_low"), TEXT("790_cover_low.png"), 5.0, 22.0, false, EMotionKind::None },
		{791, TEXT("cover_fight"), TEXT("791_cover_corner"), TEXT("791_cover_corner.png"), 5.0, 20.0, false, EMotionKind::None },
		{792, TEXT("cover_fight"), TEXT("792_cover_moving"), TEXT("792_cover_moving.png"), 5.0, 26.0, false, EMotionKind::None },
		{793, TEXT("cover_fight"), TEXT("793_cover_many"), TEXT("793_cover_many.png"), 5.0, 34.0, false, EMotionKind::None },
		{794, TEXT("cover_fight"), TEXT("794_cover_pressed"), TEXT("794_cover_pressed.png"), 5.0, 18.0, false, EMotionKind::None },
		{795, TEXT("cover_fight"), TEXT("795_cover_hurt"), TEXT("795_cover_hurt.png"), 5.0, 18.0, false, EMotionKind::None },
		{796, TEXT("cover_fight"), TEXT("796_cover_town"), TEXT("796_cover_town.png"), 5.0, 30.0, false, EMotionKind::None },
		{840, TEXT("fight_acts"), TEXT("840_struck"), TEXT("840_struck.png"), 5.0, 20.0, false, EMotionKind::None },
		{841, TEXT("fight_acts"), TEXT("841_blown_down"), TEXT("841_blown_down.png"), 5.0, 20.0, false, EMotionKind::None },
		{842, TEXT("fight_acts"), TEXT("842_lamed"), TEXT("842_lamed.png"), 5.0, 24.0, false, EMotionKind::None },
		{843, TEXT("fight_acts"), TEXT("843_charge"), TEXT("843_charge.png"), 5.0, 26.0, false, EMotionKind::None },
		{844, TEXT("fight_acts"), TEXT("844_man_down"), TEXT("844_man_down.png"), 5.0, 30.0, false, EMotionKind::None },
		{845, TEXT("fight_acts"), TEXT("845_gives_up"), TEXT("845_gives_up.png"), 5.0, 18.0, false, EMotionKind::None },
		{846, TEXT("fight_acts"), TEXT("846_afterwards"), TEXT("846_afterwards.png"), 5.0, 26.0, false, EMotionKind::None },
		{847, TEXT("fight_acts"), TEXT("847_over_ground"), TEXT("847_over_ground.png"), 5.0, 26.0, false, EMotionKind::None },
		{848, TEXT("fight_more"), TEXT("848_whole_fight"), TEXT("848_whole_fight.png"), 5.0, 44.0, false, EMotionKind::None },
		{849, TEXT("fight_more"), TEXT("849_bystanders"), TEXT("849_bystanders.png"), 5.0, 22.0, false, EMotionKind::None },
		{850, TEXT("fight_more"), TEXT("850_run_dry"), TEXT("850_run_dry.png"), 5.0, 24.0, false, EMotionKind::None },
		{851, TEXT("fight_more"), TEXT("851_flat"), TEXT("851_flat.png"), 5.0, 22.0, false, EMotionKind::None },
		{852, TEXT("fight_free"), TEXT("852_free"), TEXT("852_free.png"), 5.0, 300.0, false, EMotionKind::None },
		{853, TEXT("fight_cost"), TEXT("853_cost"), TEXT("853_cost.png"), 5.0, 45.0, false, EMotionKind::None },
		{854, TEXT("fight_shots"), TEXT("854_shots"), TEXT("854_shots.png"), 5.0, 12.0, false, EMotionKind::None },
		{855, TEXT("fight_close"), TEXT("855_close"), TEXT("855_close.png"), 5.0, 14.0, false, EMotionKind::None },
		{856, TEXT("fight_falls"), TEXT("856_falls"), TEXT("856_falls.png"), 5.0, 52.0, false, EMotionKind::None },
		{720, TEXT("cockpit"), TEXT("720_pilot_view"), TEXT("720_pilot_view.png"), 4.5, 2.0, false, EMotionKind::None },
		{721, TEXT("cockpit"), TEXT("721_pilot_side"), TEXT("721_pilot_side.png"), 4.5, 2.0, false, EMotionKind::None },
		{722, TEXT("maps"), TEXT("722_map_system"), TEXT("722_map_system.png"), 3.0, 1.5, false, EMotionKind::None },
		{723, TEXT("maps"), TEXT("723_map_space"), TEXT("723_map_space.png"), 3.0, 1.5, false, EMotionKind::None },
		{724, TEXT("maps"), TEXT("724_map_surface"), TEXT("724_map_surface.png"), 3.0, 1.5, false, EMotionKind::None },
		{725, TEXT("maps"), TEXT("725_map_galaxy"), TEXT("725_map_galaxy.png"), 3.0, 1.5, false, EMotionKind::None },
		{738, TEXT("clips"), TEXT("738_at_the_bench"), TEXT("738_at_the_bench.png"), 3.0, 24.0, false, EMotionKind::None },
		{739, TEXT("clips"), TEXT("739_at_the_counter"), TEXT("739_at_the_counter.png"), 3.0, 24.0, false, EMotionKind::None },
		{736, TEXT("clips"), TEXT("736_bent_to_work"), TEXT("736_bent_to_work.png"), 3.0, 8.0, false, EMotionKind::None },
		{737, TEXT("clips"), TEXT("737_ducking"), TEXT("737_ducking.png"), 3.0, 6.0, false, EMotionKind::None },
		{740, TEXT("aboard"), TEXT("740_living_deck"), TEXT("740_living_deck.png"), 9.0, 40.0, false, EMotionKind::None },
		{741, TEXT("aboard"), TEXT("741_navigator"), TEXT("741_navigator.png"), 3.0, 12.0, false, EMotionKind::None },
		{742, TEXT("aboard"), TEXT("742_bench"), TEXT("742_bench.png"), 3.0, 24.0, false, EMotionKind::None },
		{743, TEXT("aboard"), TEXT("743_berth"), TEXT("743_berth.png"), 3.0, 24.0, false, EMotionKind::None },
		{744, TEXT("aboard"), TEXT("744_hold"), TEXT("744_hold.png"), 3.0, 24.0, false, EMotionKind::None },
		{745, TEXT("aboard"), TEXT("745_flight_deck"), TEXT("745_flight_deck.png"), 3.0, 24.0, false, EMotionKind::None },
		{746, TEXT("aboard"), TEXT("746_a_word"), TEXT("746_a_word.png"), 12.0, 20.0, false, EMotionKind::None },
		{760, TEXT("falls"), TEXT("760_shot_in_front"), TEXT("760_shot_in_front.png"), 3.0, 7.0, false, EMotionKind::None },
		{761, TEXT("falls"), TEXT("761_shot_behind"), TEXT("761_shot_behind.png"), 3.0, 7.0, false, EMotionKind::None },
		{762, TEXT("falls"), TEXT("762_shot_at_counter"), TEXT("762_shot_at_counter.png"), 3.0, 7.0, false, EMotionKind::None },
		{763, TEXT("falls"), TEXT("763_given_up"), TEXT("763_given_up.png"), 3.0, 8.0, false, EMotionKind::None },
		{764, TEXT("patrons"), TEXT("764_tables"), TEXT("764_tables.png"), 6.0, 24.0, false, EMotionKind::None },
		{765, TEXT("patrons"), TEXT("765_counters"), TEXT("765_counters.png"), 6.0, 24.0, false, EMotionKind::None },
		{766, TEXT("patrons"), TEXT("766_served"), TEXT("766_served.png"), 6.0, 24.0, false, EMotionKind::None },
		{767, TEXT("patrons"), TEXT("767_coming_and_going"), TEXT("767_coming_and_going.png"), 6.0, 75.0, false, EMotionKind::None },
		{770, TEXT("patrons"), TEXT("770_stool"), TEXT("770_stool.png"), 6.0, 50.0, false, EMotionKind::None },
		{771, TEXT("patrons"), TEXT("771_bistro_chair"), TEXT("771_bistro_chair.png"), 6.0, 50.0, false, EMotionKind::None },
		{755, TEXT("wardrobe"), TEXT("755_port_people"), TEXT("755_port_people.png"), 8.0, 22.0, false, EMotionKind::None },
		{756, TEXT("wardrobe"), TEXT("756_working_hands"), TEXT("756_working_hands.png"), 8.0, 22.0, false, EMotionKind::None },
		{900, TEXT("look"), TEXT("900_ship_skins"), TEXT("900_ship_skins.png"), 8.0, 24.0, false, EMotionKind::None },
		{901, TEXT("wyvern"), TEXT("901_wyvern_hold_by_night"), TEXT("901_wyvern_hold_by_night.png"), 6.0, 72.5, false, EMotionKind::None },
		{902, TEXT("eyes"), TEXT("902_eyes"), TEXT("902_eyes.png"), 9.0, 44.0, false, EMotionKind::None },
		{905, TEXT("seats"), TEXT("905_fighter_seats"), TEXT("905_fighter_seats.png"), 6.0, 98.0, false, EMotionKind::None },
		{907, TEXT("yard"), TEXT("907_shrike"), TEXT("907_shrike.png"), 8.0, 28.0, false, EMotionKind::None },
		{908, TEXT("yard"), TEXT("908_every_make"), TEXT("908_every_make.png"), 6.0, 72.0, false, EMotionKind::None },
		{910, TEXT("yard"), TEXT("910_kestrel"), TEXT("910_kestrel.png"), 8.0, 32.0, false, EMotionKind::None },
		{916, TEXT("yard"), TEXT("916_kestrel_parked"), TEXT("916_kestrel_parked.png"), 8.0, 36.0, false, EMotionKind::None },
		{911, TEXT("cockpit"), TEXT("911_seat_light"), TEXT("911_seat_light.png"), 6.0, 70.0, false, EMotionKind::None },
		{914, TEXT("set_down"), TEXT("914_set_down"), TEXT("914_set_down.png"), 9.0, 96.0, false, EMotionKind::None },
		{903, TEXT("wardrobe"), TEXT("903_near_and_far"), TEXT("903_near_and_far.png"), 9.0, 58.0, false, EMotionKind::None },
		{904, TEXT("wardrobe"), TEXT("904_faces_and_cloth"), TEXT("904_faces_and_cloth.png"), 9.0, 32.0, false, EMotionKind::None },
		{915, TEXT("faces_in_use"), TEXT("915_faces_in_use"), TEXT("915_faces_in_use.png"), 9.0, 72.0, false, EMotionKind::None },
		{909, TEXT("hair_cut"), TEXT("909_first_frames"), TEXT("909_first_frames.png"), 9.0, 24.0, false, EMotionKind::None },
		{918, TEXT("walkround"), TEXT("918_wyvern_noon"), TEXT("918_wyvern_noon.png"), 9.0, 54.0, false, EMotionKind::None },
		{919, TEXT("walkround"), TEXT("919_wyvern_morning_space"), TEXT("919_wyvern_morning_space.png"), 9.0, 84.0, false, EMotionKind::None },
		{917, TEXT("hair_falls"), TEXT("917_long_hair"), TEXT("917_long_hair.png"), 9.0, 15.0, false, EMotionKind::None },
		{906, TEXT("wardrobe"), TEXT("906_skin_in_every_light"), TEXT("906_skin_in_every_light.png"), 9.0, 39.0, false, EMotionKind::None },
		{772, TEXT("daily"), TEXT("772_rifles_at_ease"), TEXT("772_rifles_at_ease.png"), 4.0, 22.0, false, EMotionKind::None },
		{773, TEXT("daily"), TEXT("773_rifles_strolling"), TEXT("773_rifles_strolling.png"), 4.0, 20.0, false, EMotionKind::None },
		{774, TEXT("daily"), TEXT("774_called_to_arms"), TEXT("774_called_to_arms.png"), 4.0, 28.0, false, EMotionKind::None },
		{775, TEXT("daily"), TEXT("775_strolls"), TEXT("775_strolls.png"), 4.0, 20.0, false, EMotionKind::None },
		{776, TEXT("daily"), TEXT("776_standing_about"), TEXT("776_standing_about.png"), 4.0, 30.0, false, EMotionKind::None },
		{777, TEXT("daily"), TEXT("777_at_table"), TEXT("777_at_table.png"), 4.0, 32.0, false, EMotionKind::None },
		{778, TEXT("daily"), TEXT("778_behind_the_bar"), TEXT("778_behind_the_bar.png"), 4.0, 32.0, false, EMotionKind::None },
		{779, TEXT("daily"), TEXT("779_at_the_bar"), TEXT("779_at_the_bar.png"), 4.0, 30.0, false, EMotionKind::None },
		{780, TEXT("daily"), TEXT("780_at_work"), TEXT("780_at_work.png"), 4.0, 32.0, false, EMotionKind::None },
		{781, TEXT("daily"), TEXT("781_on_one_knee"), TEXT("781_on_one_knee.png"), 4.0, 24.0, false, EMotionKind::None },
		{782, TEXT("daily"), TEXT("782_in_company"), TEXT("782_in_company.png"), 4.0, 30.0, false, EMotionKind::None },
		{831, TEXT("acts"), TEXT("831_trades"), TEXT("831_trades.png"), 4.0, 32.0, false, EMotionKind::None },
		{832, TEXT("acts"), TEXT("832_washing_down"), TEXT("832_washing_down.png"), 4.0, 32.0, false, EMotionKind::None },
		{833, TEXT("acts"), TEXT("833_kitchen"), TEXT("833_kitchen.png"), 4.0, 36.0, false, EMotionKind::None },
		{834, TEXT("acts"), TEXT("834_resting_places"), TEXT("834_resting_places.png"), 4.0, 46.0, false, EMotionKind::None },
		{835, TEXT("acts"), TEXT("835_two_together"), TEXT("835_two_together.png"), 4.0, 44.0, false, EMotionKind::None },
		{836, TEXT("acts"), TEXT("836_what_they_make_of_you"), TEXT("836_what_they_make_of_you.png"), 4.0, 22.0, false, EMotionKind::None },
		{837, TEXT("acts"), TEXT("837_friend_and_quarrel"), TEXT("837_friend_and_quarrel.png"), 4.0, 30.0, false, EMotionKind::None },
		{838, TEXT("acts"), TEXT("838_strolls_more"), TEXT("838_strolls_more.png"), 4.0, 34.0, false, EMotionKind::None },
		{839, TEXT("acts"), TEXT("839_a_weapon_about"), TEXT("839_a_weapon_about.png"), 4.0, 28.0, false, EMotionKind::None },
		{800, TEXT("body"), TEXT("800_walk_and_stop"), TEXT("800_walk_and_stop.png"), 4.0, 24.0, false, EMotionKind::None },
		{801, TEXT("body"), TEXT("801_run_and_breathe"), TEXT("801_run_and_breathe.png"), 4.0, 22.0, false, EMotionKind::None },
		{802, TEXT("body"), TEXT("802_making_room"), TEXT("802_making_room.png"), 4.0, 16.0, false, EMotionKind::None },
		{803, TEXT("body"), TEXT("803_nothing_to_do"), TEXT("803_nothing_to_do.png"), 4.0, 24.0, false, EMotionKind::None },
		{805, TEXT("body"), TEXT("805_by_a_route"), TEXT("805_by_a_route.png"), 4.0, 26.0, false, EMotionKind::None },
		{806, TEXT("walks"), TEXT("806_six_who_walk"), TEXT("806_six_who_walk.png"), 4.0, 26.0, false, EMotionKind::None },
		{807, TEXT("walks"), TEXT("807_six_more"), TEXT("807_six_more.png"), 4.0, 26.0, false, EMotionKind::None },
		{808, TEXT("walks"), TEXT("808_in_the_street"), TEXT("808_in_the_street.png"), 4.0, 26.0, false, EMotionKind::None },
		{809, TEXT("walks"), TEXT("809_coming_near"), TEXT("809_coming_near.png"), 4.0, 11.0, false, EMotionKind::None },
		{814, TEXT("change"), TEXT("814_changed_on_foot"), TEXT("814_changed_on_foot.png"), 4.0, 14.0, false, EMotionKind::None },
		{815, TEXT("change"), TEXT("815_changed_standing"), TEXT("815_changed_standing.png"), 4.0, 14.0, false, EMotionKind::None },
		{810, TEXT("stops"), TEXT("810_letting_go"), TEXT("810_letting_go.png"), 3.0, 19.0, false, EMotionKind::None },
		{811, TEXT("stops"), TEXT("811_then_something_else"), TEXT("811_then_something_else.png"), 3.0, 36.0, false, EMotionKind::None },
		{812, TEXT("stops"), TEXT("812_edge_and_wall"), TEXT("812_edge_and_wall.png"), 3.0, 11.0, false, EMotionKind::None },
		{813, TEXT("stops"), TEXT("813_letting_go_1p"), TEXT("813_letting_go_1p.png"), 3.0, 10.5, false, EMotionKind::None },
		{816, TEXT("stops"), TEXT("816_own_legs"), TEXT("816_own_legs.png"), 3.0, 16.0, false, EMotionKind::None },
		{817, TEXT("stops"), TEXT("817_own_rifle"), TEXT("817_own_rifle.png"), 3.0, 28.0, false, EMotionKind::None },
		{804, TEXT("body"), TEXT("804_steps_and_ramp"), TEXT("804_steps_and_ramp.png"), 4.0, 26.0, false, EMotionKind::None },
		{820, TEXT("carry"), TEXT("820_box_in_both_arms"), TEXT("820_box_in_both_arms.png"), 4.0, 40.0, false, EMotionKind::None },
		{821, TEXT("carry"), TEXT("821_heavy_and_high"), TEXT("821_heavy_and_high.png"), 4.0, 44.0, false, EMotionKind::None },
		{822, TEXT("carry"), TEXT("822_sack_and_parcel"), TEXT("822_sack_and_parcel.png"), 4.0, 42.0, false, EMotionKind::None },
		{823, TEXT("carry"), TEXT("823_the_yard"), TEXT("823_the_yard.png"), 4.0, 40.0, false, EMotionKind::None },
		{824, TEXT("carry"), TEXT("824_beside_the_pad"), TEXT("824_beside_the_pad.png"), 8.0, 45.0, false, EMotionKind::None },
		{825, TEXT("carry"), TEXT("825_floating_pallet"), TEXT("825_floating_pallet.png"), 4.0, 38.0, false, EMotionKind::None },
		{826, TEXT("carry"), TEXT("826_trunk_between_two"), TEXT("826_trunk_between_two.png"), 4.0, 26.0, false, EMotionKind::None },
		{829, TEXT("carry"), TEXT("829_toolbox_and_shelf"), TEXT("829_toolbox_and_shelf.png"), 4.0, 44.0, false, EMotionKind::None },
		{830, TEXT("carry"), TEXT("830_drawn_along"), TEXT("830_drawn_along.png"), 4.0, 22.0, false, EMotionKind::None },
		{828, TEXT("carry"), TEXT("828_her_hold"), TEXT("828_her_hold.png"), 8.0, 95.0, false, EMotionKind::None },
		{783, TEXT("patrons"), TEXT("783_waiter"), TEXT("783_waiter.png"), 6.0, 62.0, false, EMotionKind::None },
		{784, TEXT("patrons"), TEXT("784_out_walking"), TEXT("784_out_walking.png"), 6.0, 36.0, false, EMotionKind::None },
		{827, TEXT("patrons"), TEXT("827_dock_cart"), TEXT("827_dock_cart.png"), 6.0, 44.0, false, EMotionKind::None },
		{768, TEXT("faces"), TEXT("768_lamp_in_front"), TEXT("768_lamp_in_front.png"), 5.0, 16.0, false, EMotionKind::None },
		{769, TEXT("faces"), TEXT("769_lamp_beside"), TEXT("769_lamp_beside.png"), 5.0, 16.0, false, EMotionKind::None },
		{750, TEXT("dogfight"), TEXT("750_tail_chase_air"), TEXT("750_tail_chase_air.png"), 2.0, 40.0, false, EMotionKind::None },
		{751, TEXT("dogfight"), TEXT("751_tail_chase_vacuum"), TEXT("751_tail_chase_vacuum.png"), 2.0, 40.0, false, EMotionKind::None },
		{752, TEXT("dogfight"), TEXT("752_wing_of_four"), TEXT("752_wing_of_four.png"), 2.0, 40.0, false, EMotionKind::None },
		{748, TEXT("aboard"), TEXT("748_struck"), TEXT("748_struck.png"), 3.0, 18.0, false, EMotionKind::None },
		{747, TEXT("aboard"), TEXT("747_down_and_up"), TEXT("747_down_and_up.png"), 3.0, 16.0, false, EMotionKind::None },
		{89, TEXT("harbour"), TEXT("89_pier"), TEXT("89_pier.png"), 5.5, 2.4, true, EMotionKind::None },
		{90, TEXT("harbour"), TEXT("90_launch"), TEXT("90_launch.png"), 5.5, 2.4, true, EMotionKind::None },
		{91, TEXT("harbour"), TEXT("91_salon"), TEXT("91_salon.png"), 5.5, 2.4, true, EMotionKind::None },
		{92, TEXT("harbour"), TEXT("92_parliament_steps"), TEXT("92_parliament_steps.png"), 5.5, 2.4, true, EMotionKind::None },
		{93, TEXT("harbour"), TEXT("93_patisserie"), TEXT("93_patisserie.png"), 5.5, 2.4, true, EMotionKind::None },
		{94, TEXT("harbour"), TEXT("94_spice_pier"), TEXT("94_spice_pier.png"), 5.5, 2.4, true, EMotionKind::None },
		{95, TEXT("harbour"), TEXT("95_waterbus_customs"), TEXT("95_waterbus_customs.png"), 5.5, 2.4, true, EMotionKind::None },
		{96, TEXT("harbour"), TEXT("96_route_map"), TEXT("96_route_map.png"), 5.5, 2.4, true, EMotionKind::None },
		{97, TEXT("harbour"), TEXT("97_quay_balcony"), TEXT("97_quay_balcony.png"), 5.5, 2.4, true, EMotionKind::None },
		{98, TEXT("medina_high"), TEXT("98_upper_steps"), TEXT("98_upper_steps.png"), 11.0, 1.95, true, EMotionKind::None },
		{99, TEXT("medina_high"), TEXT("99_upper_market"), TEXT("99_upper_market.png"), 9.25, 1.95, true, EMotionKind::None },
		{100, TEXT("medina_high"), TEXT("100_upper_bridge"), TEXT("100_upper_bridge.png"), 11.0, 1.95, true, EMotionKind::None },
		{101, TEXT("medina_high"), TEXT("101_upper_shop"), TEXT("101_upper_shop.png"), 5.6, 1.95, true, EMotionKind::None },
		{102, TEXT("galley"), TEXT("102_coffee_break"), TEXT("102_coffee_break.png"), 21.0, 1.95, false, EMotionKind::None },
		{103, TEXT("weather"), TEXT("103_bazaar_exterior"), TEXT("103_bazaar_exterior.png"), 5.4, 2.4, false, EMotionKind::None },
		{104, TEXT("weather"), TEXT("104_bazaar_shelter"), TEXT("104_bazaar_shelter.png"), 4.0, 2.4, false, EMotionKind::None },
		{105, TEXT("weather"), TEXT("105_wet_grass"), TEXT("105_wet_grass.png"), 6.6, 2.4, false, EMotionKind::None },
		{106, TEXT("weather"), TEXT("106_forest_floor"), TEXT("106_forest_floor.png"), 6.6, 2.4, false, EMotionKind::None },
		{107, TEXT("weather"), TEXT("107_cloud_base"), TEXT("107_cloud_base.png"), 5.3, 2.4, false, EMotionKind::None },
		{108, TEXT("weather"), TEXT("108_in_clouds"), TEXT("108_in_clouds.png"), 4.1, 2.4, false, EMotionKind::None },
		{109, TEXT("weather"), TEXT("109_cloud_tops"), TEXT("109_cloud_tops.png"), 4.2, 2.4, false, EMotionKind::None },
		{110, TEXT("weather"), TEXT("110_arden_globe"), TEXT("110_arden_globe.png"), 8.0, 2.4, false, EMotionKind::None },
		{111, TEXT("orbital_decks"), TEXT("111_highport_arrivals"), TEXT("111_highport_arrivals.png"), 8.1, 1.95, true, EMotionKind::None },
		{112, TEXT("orbital_decks"), TEXT("112_sky_club"), TEXT("112_sky_club.png"), 15.6, 1.95, true, EMotionKind::None },
		{113, TEXT("orbital_decks"), TEXT("113_cocktail_bar"), TEXT("113_cocktail_bar.png"), 5.2, 1.95, true, EMotionKind::None },
		{114, TEXT("orbital_decks"), TEXT("114_station_clinic"), TEXT("114_station_clinic.png"), 8.8, 1.95, true, EMotionKind::None },
		{115, TEXT("orbital_decks"), TEXT("115_skyway_transfer"), TEXT("115_skyway_transfer.png"), 10.8, 1.95, true, EMotionKind::None },
		{116, TEXT("orbital_decks"), TEXT("116_sundial"), TEXT("116_sundial.png"), 12.8, 1.95, true, EMotionKind::None },
		{117, TEXT("orbital_decks"), TEXT("117_boarding_lounge"), TEXT("117_boarding_lounge.png"), 10.6, 1.95, true, EMotionKind::None },
		{118, TEXT("orbital_decks"), TEXT("118_drydock"), TEXT("118_drydock.png"), 8.8, 1.95, true, EMotionKind::None },
		{119, TEXT("orbital_decks"), TEXT("119_rim_shuttle"), TEXT("119_rim_shuttle.png"), 54.0, 1.95, true, EMotionKind::None },
		{120, TEXT("orbital_decks"), TEXT("120_outer_berth"), TEXT("120_outer_berth.png"), 10.4, 1.95, true, EMotionKind::None },
		{121, TEXT("orbital_decks"), TEXT("121_anchorage_market"), TEXT("121_anchorage_market.png"), 7.8, 1.95, true, EMotionKind::None },
		{122, TEXT("orbital_decks"), TEXT("122_ore_assay"), TEXT("122_ore_assay.png"), 7.1, 1.95, true, EMotionKind::None },
		{128, TEXT("tide_line"), TEXT("128_quay_steps"), TEXT("128_quay_steps.png"), 1.38, 16.0, true, EMotionKind::None },
		{129, TEXT("tide_line"), TEXT("129_east_market"), TEXT("129_east_market.png"), 1.38, 84.0, true, EMotionKind::None },
		{130, TEXT("tide_line"), TEXT("130_compass_court"), TEXT("130_compass_court.png"), 1.38, 26.0, true, EMotionKind::None },
		{131, TEXT("tide_line"), TEXT("131_market_arcade"), TEXT("131_market_arcade.png"), 1.38, 32.0, true, EMotionKind::None },
		{132, TEXT("tide_line"), TEXT("132_crown_return"), TEXT("132_crown_return.png"), 1.38, 162.0, true, EMotionKind::None },
		{133, TEXT("medina_service"), TEXT("133_wellhouse"), TEXT("133_wellhouse.png"), 1.55, 31.5, true, EMotionKind::None },
		{134, TEXT("medina_service"), TEXT("134_caravan_reception"), TEXT("134_caravan_reception.png"), 1.60, 8.5, true, EMotionKind::None },
		{135, TEXT("medina_service"), TEXT("135_cistern_square"), TEXT("135_cistern_square.png"), 1.55, 29.5, true, EMotionKind::None },
		{136, TEXT("wall_walk"), TEXT("136_indigo_loom"), TEXT("136_indigo_loom.png"), 1.55, 14.5, true, EMotionKind::None },
		{137, TEXT("wall_walk"), TEXT("137_wall_flat"), TEXT("137_wall_flat.png"), 1.55, 31.5, true, EMotionKind::None },
		{138, TEXT("wall_walk"), TEXT("138_roof_tea"), TEXT("138_roof_tea.png"), 1.55, 29.5, true, EMotionKind::None },
		{139, TEXT("wall_walk"), TEXT("139_wall_return"), TEXT("139_wall_return.png"), 1.55, 29.5, true, EMotionKind::None },
		{162, TEXT("saffron"), TEXT("162_pastry_counter"), TEXT("162_pastry_counter.png"), 1.55, 24., true, EMotionKind::None },
		{163, TEXT("saffron"), TEXT("163_intake"), TEXT("163_intake.png"), 1.55, 24., true, EMotionKind::None },
		{164, TEXT("saffron"), TEXT("164_coast_line"), TEXT("164_coast_line.png"), 1.55, 23., true, EMotionKind::None },
		{165, TEXT("saffron"), TEXT("165_neon_market"), TEXT("165_neon_market.png"), 1.55, 29., true, EMotionKind::None },
		{166, TEXT("saffron"), TEXT("166_saffron_steps"), TEXT("166_saffron_steps.png"), 1.55, 62., true, EMotionKind::None },
		{167, TEXT("saffron"), TEXT("167_lantern_shop"), TEXT("167_lantern_shop.png"), 1.55, 47., true, EMotionKind::None },
		{168, TEXT("saffron"), TEXT("168_saffron_kitchen"), TEXT("168_saffron_kitchen.png"), 1.55, 30., true, EMotionKind::None },
		{169, TEXT("saffron"), TEXT("169_night_express"), TEXT("169_night_express.png"), 1.55, 29., true, EMotionKind::None },
		{174, TEXT("arcade"), TEXT("174_red_vinyl"), TEXT("174_red_vinyl.png"), 1.55, 35., true, EMotionKind::None },
		{175, TEXT("arcade"), TEXT("175_left_luggage"), TEXT("175_left_luggage.png"), 1.55, 29., true, EMotionKind::None },
		{176, TEXT("arcade"), TEXT("176_window_shoppers"), TEXT("176_window_shoppers.png"), 1.55, 38., true, EMotionKind::None },
		{177, TEXT("arcade"), TEXT("177_rim_mail"), TEXT("177_rim_mail.png"), 1.55, 17., true, EMotionKind::None },
		{178, TEXT("winter_garden"), TEXT("178_seed_archive"), TEXT("178_seed_archive.png"), 1.55, 61., true, EMotionKind::None },
		{179, TEXT("winter_garden"), TEXT("179_flower_market"), TEXT("179_flower_market.png"), 1.55, 34., true, EMotionKind::None },
		{180, TEXT("winter_garden"), TEXT("180_graft_room"), TEXT("180_graft_room.png"), 1.55, 52., true, EMotionKind::None },
		{181, TEXT("winter_garden"), TEXT("181_sundial_tea"), TEXT("181_sundial_tea.png"), 1.55, 83., true, EMotionKind::None },
		{182, TEXT("winter_garden"), TEXT("182_winter_balcony"), TEXT("182_winter_balcony.png"), 1.55, 163., true, EMotionKind::None },
		{183, TEXT("streetcars"), TEXT("183_crossing"), TEXT("183_crossing.png"), 1.55, 54., true, EMotionKind::None },
		{184, TEXT("streetcars"), TEXT("184_aisle"), TEXT("184_aisle.png"), 1.55, 94., true, EMotionKind::None },
		{185, TEXT("streetcars"), TEXT("185_circuit"), TEXT("185_circuit.png"), 1.55, 179., true, EMotionKind::None },
		{208, TEXT("starling_post"), TEXT("208_starling_rim"), TEXT("208_starling_rim.png"), 1.55, 48., true, EMotionKind::None },
		{209, TEXT("starling_post"), TEXT("209_letterpress"), TEXT("209_letterpress.png"), 1.55, 61., true, EMotionKind::None },
		{210, TEXT("starling_post"), TEXT("210_skylark_down"), TEXT("210_skylark_down.png"), 1.55, 171., true, EMotionKind::None },
		{211, TEXT("starling_post"), TEXT("211_skylark_up"), TEXT("211_skylark_up.png"), 1.55, 171., true, EMotionKind::None },
		{212, TEXT("starling_post"), TEXT("212_starling_lantern"), TEXT("212_starling_lantern.png"), 1.55, 54., true, EMotionKind::None },
		{213, TEXT("starling_post"), TEXT("213_skylark_cancel"), TEXT("213_skylark_cancel.png"), 1.55, 57., true, EMotionKind::None },
		{214, TEXT("starling_post"), TEXT("214_paper_loft"), TEXT("214_paper_loft.png"), 1.55, 64., true, EMotionKind::None },
		{215, TEXT("starling_post"), TEXT("215_skylark_cabin"), TEXT("215_skylark_cabin.png"), 1.55, 67., true, EMotionKind::None },
		{222, TEXT("rain_house"), TEXT("222_bell_orders"), TEXT("222_bell_orders.png"), 1.55, 82., true, EMotionKind::None },
		{223, TEXT("rain_house"), TEXT("223_dyers_book"), TEXT("223_dyers_book.png"), 1.55, 74., true, EMotionKind::None },
		{224, TEXT("rain_house"), TEXT("224_glaze_weights"), TEXT("224_glaze_weights.png"), 1.55, 66., true, EMotionKind::None },
		{225, TEXT("rain_house"), TEXT("225_wind_press"), TEXT("225_wind_press.png"), 1.55, 97., true, EMotionKind::None },
		{226, TEXT("rain_house"), TEXT("226_basin_practice"), TEXT("226_basin_practice.png"), 1.55, 192., true, EMotionKind::None },
		{227, TEXT("rain_house"), TEXT("227_wind_tea"), TEXT("227_wind_tea.png"), 1.55, 84., true, EMotionKind::None },
		{228, TEXT("rain_house"), TEXT("228_the_long_stair"), TEXT("228_the_long_stair.png"), 1.55, 99., true, EMotionKind::None },
		{229, TEXT("rain_house"), TEXT("229_one_water_shift"), TEXT("229_one_water_shift.png"), 1.55, 244., true, EMotionKind::None },
		{230, TEXT("bastion"), TEXT("230_bastion_ascent"), TEXT("230_bastion_ascent.png"), 1.55, 57., true, EMotionKind::None },
		{231, TEXT("bastion"), TEXT("231_bastion_return"), TEXT("231_bastion_return.png"), 1.55, 44., true, EMotionKind::None },
		{200, TEXT("tern_house"), TEXT("200_tern_arrival"), TEXT("200_tern_arrival.png"), 1.55, 53., true, EMotionKind::None },
		{201, TEXT("tern_house"), TEXT("201_tern_club"), TEXT("201_tern_club.png"), 1.55, 57., true, EMotionKind::None },
		{202, TEXT("tern_house"), TEXT("202_tern_locks"), TEXT("202_tern_locks.png"), 1.55, 38., true, EMotionKind::None },
		{203, TEXT("tern_house"), TEXT("203_first_light"), TEXT("203_first_light.png"), 1.55, 192., true, EMotionKind::None },
		{204, TEXT("tern_house"), TEXT("204_east_suite"), TEXT("204_east_suite.png"), 1.55, 202., true, EMotionKind::None },
		{205, TEXT("tern_house"), TEXT("205_tide_tables"), TEXT("205_tide_tables.png"), 1.55, 34., true, EMotionKind::None },
		{206, TEXT("tern_house"), TEXT("206_tern_roof"), TEXT("206_tern_roof.png"), 1.55, 78., true, EMotionKind::None },
		{207, TEXT("tern_house"), TEXT("207_tern_exit"), TEXT("207_tern_exit.png"), 1.55, 36., true, EMotionKind::None },
		{156, TEXT("capital_quay"), TEXT("156_harbour_office"), TEXT("156_harbour_office.png"), 1.55, 46., true, EMotionKind::None },
		{157, TEXT("capital_quay"), TEXT("157_capital_gates"), TEXT("157_capital_gates.png"), 1.55, 49., true, EMotionKind::None },
		{158, TEXT("capital_quay"), TEXT("158_lantern_room"), TEXT("158_lantern_room.png"), 1.55, 37., true, EMotionKind::None },
		{159, TEXT("capital_quay"), TEXT("159_lantern_return"), TEXT("159_lantern_return.png"), 1.55, 43., true, EMotionKind::None },
		{160, TEXT("capital_quay"), TEXT("160_ember_departure"), TEXT("160_ember_departure.png"), 1.55, 31., true, EMotionKind::None },
		{161, TEXT("capital_quay"), TEXT("161_ember_return"), TEXT("161_ember_return.png"), 1.55, 49., true, EMotionKind::None },
		{140, TEXT("concord"), TEXT("140_atlas_walk"), TEXT("140_atlas_walk.png"), 1.5, 58.5, true, EMotionKind::None },
		{141, TEXT("concord"), TEXT("141_sundial_terrace"), TEXT("141_sundial_terrace.png"), 1.5, 32.5, true, EMotionKind::None },
		{426, TEXT("civic_court"), TEXT("426_capitol_terrace"), TEXT("426_capitol_terrace.png"), 1.9, 67., true, EMotionKind::None },
		{427, TEXT("civic_court"), TEXT("427_capitol_portico"), TEXT("427_capitol_portico.png"), 1.9, 32., true, EMotionKind::None },
		{428, TEXT("civic_court"), TEXT("428_capitol_dais"), TEXT("428_capitol_dais.png"), 1.9, 47., true, EMotionKind::None },
		{429, TEXT("civic_court"), TEXT("429_capitol_garden"), TEXT("429_capitol_garden.png"), 1.9, 99., true, EMotionKind::None },
		{171, TEXT("visitors"), TEXT("171_near_bench"), TEXT("171_near_bench.png"), 2.5, 5.2, true, EMotionKind::None },
		{172, TEXT("visitors"), TEXT("172_road_edge"), TEXT("172_road_edge.png"), 2.4, 6.1, true, EMotionKind::None },
		{173, TEXT("visitors"), TEXT("173_facial_fit"), TEXT("173_facial_fit.png"), 2.5, 5.2, true, EMotionKind::None },
		{170, TEXT("arrival"), TEXT("170_first_arrival"), TEXT("170_first_arrival.png"), 6., 4.0, true, EMotionKind::None },
		{252, TEXT("aerial"), TEXT("252_spires"), TEXT("252_spires.png"), 5.3, 6.25, false, EMotionKind::None },
		{253, TEXT("aerial"), TEXT("253_windward"), TEXT("253_windward.png"), 5.3, 6.25, false, EMotionKind::None },
		{254, TEXT("aerial"), TEXT("254_rainband"), TEXT("254_rainband.png"), 5.3, 6.25, false, EMotionKind::None },
		{255, TEXT("aerial"), TEXT("255_sunrise"), TEXT("255_sunrise.png"), 6.3, 6.25, false, EMotionKind::None },
		{256, TEXT("arcade_tour"), TEXT("256_lantern_down"), TEXT("256_lantern_down.png"), 1.72, 115., true, EMotionKind::None },
		{257, TEXT("arcade_tour"), TEXT("257_pier_transfer"), TEXT("257_pier_transfer.png"), 1.72, 103., true, EMotionKind::None },
		{258, TEXT("arcade_tour"), TEXT("258_guest_at_crown"), TEXT("258_guest_at_crown.png"), 1.72, 156., true, EMotionKind::None },
		{259, TEXT("arcade_tour"), TEXT("259_metro_walk"), TEXT("259_metro_walk.png"), 1.72, 154., true, EMotionKind::None },
		{260, TEXT("uptown_arcade"), TEXT("260_tempo_hold"), TEXT("260_tempo_hold.png"), 1.72, 92., true, EMotionKind::None },
		{261, TEXT("uptown_arcade"), TEXT("261_collect_jacket"), TEXT("261_collect_jacket.png"), 1.72, 104., true, EMotionKind::None },
		{262, TEXT("uptown_arcade"), TEXT("262_unclaimed_parcel"), TEXT("262_unclaimed_parcel.png"), 1.72, 110., true, EMotionKind::None },
		{263, TEXT("uptown_arcade"), TEXT("263_fitting_room"), TEXT("263_fitting_room.png"), 1.72, 126., true, EMotionKind::None },
		{264, TEXT("house_time"), TEXT("264_ridge_line"), TEXT("264_ridge_line.png"), 1.72, 128., true, EMotionKind::None },
		{265, TEXT("house_time"), TEXT("265_atlas_studio"), TEXT("265_atlas_studio.png"), 1.72, 137., true, EMotionKind::None },
		{266, TEXT("house_time"), TEXT("266_time_check"), TEXT("266_time_check.png"), 1.72, 295., true, EMotionKind::None },
		{267, TEXT("house_time"), TEXT("267_tern_stamp"), TEXT("267_tern_stamp.png"), 1.72, 425., true, EMotionKind::None },
		{268, TEXT("arcade_districts"), TEXT("268_neon_works"), TEXT("268_neon_works.png"), 1.72, 231., true, EMotionKind::None },
		{269, TEXT("arcade_districts"), TEXT("269_central_stores"), TEXT("269_central_stores.png"), 1.72, 218., true, EMotionKind::None },
		{270, TEXT("arcade_districts"), TEXT("270_atlas_bakery"), TEXT("270_atlas_bakery.png"), 1.72, 148., true, EMotionKind::None },
		{271, TEXT("arcade_districts"), TEXT("271_summit_shop"), TEXT("271_summit_shop.png"), 1.72, 192., true, EMotionKind::None },
		{272, TEXT("dunes"), TEXT("272_south_gate"), TEXT("272_south_gate.png"), 7.4, 7.5, false, EMotionKind::None },
		{273, TEXT("dunes"), TEXT("273_dune_sea"), TEXT("273_dune_sea.png"), 6.4, 7.5, false, EMotionKind::None },
		{274, TEXT("dunes"), TEXT("274_red_mesas"), TEXT("274_red_mesas.png"), 6.4, 7.5, false, EMotionKind::None },
		{275, TEXT("dunes"), TEXT("275_kharis_limb"), TEXT("275_kharis_limb.png"), 6.4, 7.5, false, EMotionKind::None },
		{336, TEXT("globes"), TEXT("336_descent"), TEXT("336_descent.png"), 6.25, 8.1, false, EMotionKind::None },
		{337, TEXT("globes"), TEXT("337_rift_orbit"), TEXT("337_rift_orbit.png"), 6.25, 4.4, false, EMotionKind::None },
		{338, TEXT("globes"), TEXT("338_desert_crescent"), TEXT("338_desert_crescent.png"), 6.25, 4.4, false, EMotionKind::None },
		{339, TEXT("globes"), TEXT("339_blue_shelf"), TEXT("339_blue_shelf.png"), 6.25, 4.4, false, EMotionKind::None },
		{340, TEXT("globes"), TEXT("340_snow_line"), TEXT("340_snow_line.png"), 6.25, 4.4, false, EMotionKind::None },
		{341, TEXT("globes"), TEXT("341_the_rings"), TEXT("341_the_rings.png"), 6.25, 4.4, false, EMotionKind::None },
		{342, TEXT("globes"), TEXT("342_ember"), TEXT("342_ember.png"), 6.25, 4.4, false, EMotionKind::None },
		{343, TEXT("globes"), TEXT("343_twilight"), TEXT("343_twilight.png"), 6.25, 4.4, false, EMotionKind::None },
		{344, TEXT("mountains"), TEXT("344_up_the_valley"), TEXT("344_up_the_valley.png"), 7.5, 4.4, false, EMotionKind::None },
		{345, TEXT("mountains"), TEXT("345_lower_slopes"), TEXT("345_lower_slopes.png"), 7.5, 4.4, false, EMotionKind::None },
		{346, TEXT("mountains"), TEXT("346_upper_cirque"), TEXT("346_upper_cirque.png"), 7.5, 4.4, false, EMotionKind::None },
		{347, TEXT("mountains"), TEXT("347_far_spur"), TEXT("347_far_spur.png"), 7.5, 4.4, false, EMotionKind::None },
		{348, TEXT("mountains"), TEXT("348_coast_range"), TEXT("348_coast_range.png"), 7.5, 4.4, false, EMotionKind::None },
		{349, TEXT("mountains"), TEXT("349_snow_line"), TEXT("349_snow_line.png"), 7.5, 4.4, false, EMotionKind::None },
		{350, TEXT("mountains"), TEXT("350_cornice"), TEXT("350_cornice.png"), 7.5, 4.4, false, EMotionKind::None },
		{351, TEXT("mountains"), TEXT("351_ice_fields"), TEXT("351_ice_fields.png"), 7.5, 4.4, false, EMotionKind::None },
		// Optional paired stills. Keep the existing #20-25 walking and contact checks.
		{352, TEXT("outpost_views"), TEXT("352_valehaven_approach"), TEXT("352_valehaven_approach.png"), 6.0, 1.6, false, EMotionKind::None },
		{353, TEXT("outpost_views"), TEXT("353_valehaven_market"), TEXT("353_valehaven_market.png"), 3.8, 1.6, false, EMotionKind::None },
		{354, TEXT("outpost_views"), TEXT("354_obsidian_caldera"), TEXT("354_obsidian_caldera.png"), 6.0, 1.6, false, EMotionKind::None },
		{355, TEXT("outpost_views"), TEXT("355_obsidian_crown"), TEXT("355_obsidian_crown.png"), 3.8, 1.6, false, EMotionKind::None },
		{356, TEXT("outpost_views"), TEXT("356_frostveil_terraces"), TEXT("356_frostveil_terraces.png"), 6.0, 1.6, false, EMotionKind::None },
		{357, TEXT("outpost_views"), TEXT("357_frostveil_arcade"), TEXT("357_frostveil_arcade.png"), 3.8, 1.6, false, EMotionKind::None },
		{358, TEXT("outpost_views"), TEXT("358_frosthold_approach"), TEXT("358_frosthold_approach.png"), 6.0, 1.6, false, EMotionKind::None },
		{359, TEXT("outpost_views"), TEXT("359_frosthold_lanterns"), TEXT("359_frosthold_lanterns.png"), 3.8, 1.6, false, EMotionKind::None },
		{360, TEXT("outpost_views"), TEXT("360_tidewatch_port"), TEXT("360_tidewatch_port.png"), 6.0, 1.6, false, EMotionKind::None },
		{361, TEXT("outpost_views"), TEXT("361_tidewatch_square"), TEXT("361_tidewatch_square.png"), 3.8, 1.6, false, EMotionKind::None },
		{362, TEXT("outpost_views"), TEXT("362_tycho_landing_field"), TEXT("362_tycho_landing_field.png"), 6.0, 1.6, false, EMotionKind::None },
		{363, TEXT("outpost_views"), TEXT("363_tycho_airlock"), TEXT("363_tycho_airlock.png"), 3.8, 1.6, false, EMotionKind::None },
		{364, TEXT("outpost_views"), TEXT("364_sirocco_caravan_road"), TEXT("364_sirocco_caravan_road.png"), 6.0, 1.6, false, EMotionKind::None },
		{365, TEXT("outpost_views"), TEXT("365_sirocco_courtyard"), TEXT("365_sirocco_courtyard.png"), 3.8, 1.6, false, EMotionKind::None },
		// Matched stereo pair and a lateral move, then independent biome stills.
		{366, TEXT("surface_detail"), TEXT("366_kharis_erg_left"), TEXT("366_kharis_erg_left.png"), 6.2, 1.8, false, EMotionKind::None },
		{367, TEXT("surface_detail"), TEXT("367_kharis_erg_right"), TEXT("367_kharis_erg_right.png"), 2.3, 1.8, false, EMotionKind::None },
		{368, TEXT("surface_detail"), TEXT("368_kharis_erg_slide"), TEXT("368_kharis_erg_slide.png"), 2.3, 6.4, false, EMotionKind::None },
		{369, TEXT("surface_detail"), TEXT("369_kharis_shingle"), TEXT("369_kharis_shingle.png"), 6.2, 1.8, false, EMotionKind::None },
		{370, TEXT("surface_detail"), TEXT("370_kharis_red_talus"), TEXT("370_kharis_red_talus.png"), 6.2, 1.8, false, EMotionKind::None },
		{371, TEXT("surface_detail"), TEXT("371_kharis_rift_shoulder"), TEXT("371_kharis_rift_shoulder.png"), 6.2, 1.8, false, EMotionKind::None },
		{372, TEXT("surface_detail"), TEXT("372_karris_trail"), TEXT("372_karris_trail.png"), 6.2, 1.8, false, EMotionKind::None },
		{373, TEXT("surface_detail"), TEXT("373_sirocco_verge"), TEXT("373_sirocco_verge.png"), 6.2, 1.8, false, EMotionKind::None },
		{374, TEXT("surface_detail"), TEXT("374_arden_meadow"), TEXT("374_arden_meadow.png"), 6.2, 1.8, false, EMotionKind::None },
		{375, TEXT("surface_detail"), TEXT("375_arden_pine_floor"), TEXT("375_arden_pine_floor.png"), 6.2, 1.8, false, EMotionKind::None },
		{376, TEXT("surface_detail"), TEXT("376_arden_river_margin"), TEXT("376_arden_river_margin.png"), 6.2, 1.8, false, EMotionKind::None },
		{377, TEXT("surface_detail"), TEXT("377_vesper_snow"), TEXT("377_vesper_snow.png"), 6.2, 1.8, false, EMotionKind::None },
		{378, TEXT("surface_detail"), TEXT("378_vesper_thaw"), TEXT("378_vesper_thaw.png"), 6.2, 1.8, false, EMotionKind::None },
		{379, TEXT("surface_detail"), TEXT("379_cinder_ash"), TEXT("379_cinder_ash.png"), 6.2, 1.8, false, EMotionKind::None },
		{380, TEXT("surface_detail"), TEXT("380_cinder_sulphur"), TEXT("380_cinder_sulphur.png"), 6.2, 1.8, false, EMotionKind::None },
		{381, TEXT("surface_detail"), TEXT("381_pelagos_tide"), TEXT("381_pelagos_tide.png"), 6.2, 1.8, false, EMotionKind::None },
		{382, TEXT("grass_survey"), TEXT("382_arden_fescue"), TEXT("382_arden_fescue.png"), 5.2, 4.8, false, EMotionKind::None },
		{383, TEXT("grass_survey"), TEXT("383_arden_graze"), TEXT("383_arden_graze.png"), 5.2, 4.8, false, EMotionKind::None },
		{384, TEXT("grass_survey"), TEXT("384_arden_grass_overhead"), TEXT("384_arden_grass_overhead.png"), 5.2, 4.8, false, EMotionKind::None },
		{385, TEXT("grass_survey"), TEXT("385_arden_valley_approach"), TEXT("385_arden_valley_approach.png"), 5.2, 4.8, false, EMotionKind::None },
		{386, TEXT("river_detail"), TEXT("386_arden_bank_left"), TEXT("386_arden_bank_left.png"), 6.2, 1.8, false, EMotionKind::None },
		{387, TEXT("river_detail"), TEXT("387_arden_bank_right"), TEXT("387_arden_bank_right.png"), 2.3, 1.8, false, EMotionKind::None },
		{388, TEXT("river_detail"), TEXT("388_arden_bank_slide"), TEXT("388_arden_bank_slide.png"), 2.3, 6.4, false, EMotionKind::None },
		{389, TEXT("grass_survey"), TEXT("389_arden_kilometre"), TEXT("389_arden_kilometre.png"), 5.2, 4.8, false, EMotionKind::None },
		{390, TEXT("grass_survey"), TEXT("390_arden_four_hundred"), TEXT("390_arden_four_hundred.png"), 5.2, 4.8, false, EMotionKind::None },
		{391, TEXT("grass_survey"), TEXT("391_arden_hundred"), TEXT("391_arden_hundred.png"), 5.2, 4.8, false, EMotionKind::None },
		{392, TEXT("grass_flight"), TEXT("392_arden_descent"), TEXT("392_arden_descent.png"), 5.2, 38., false, EMotionKind::None },
		{393, TEXT("island_survey"), TEXT("393_pelagos_islands_400"), TEXT("393_pelagos_islands_400.png"), 6.2, 4.8, false, EMotionKind::None },
		{394, TEXT("island_survey"), TEXT("394_pelagos_islands_1000"), TEXT("394_pelagos_islands_1000.png"), 6.2, 4.8, false, EMotionKind::None },
		{395, TEXT("island_survey"), TEXT("395_pelagos_islands_2300"), TEXT("395_pelagos_islands_2300.png"), 6.2, 4.8, false, EMotionKind::None },
		{396, TEXT("grove_survey"), TEXT("396_arden_pines_1300"), TEXT("396_arden_pines_1300.png"), 7.2, 5.8, false, EMotionKind::None },
		{397, TEXT("grove_survey"), TEXT("397_arden_pines_3700"), TEXT("397_arden_pines_3700.png"), 7.2, 5.8, false, EMotionKind::None },
		{398, TEXT("grove_survey"), TEXT("398_arden_gallery_3700"), TEXT("398_arden_gallery_3700.png"), 7.2, 5.8, false, EMotionKind::None },
		{399, TEXT("grove_survey"), TEXT("399_arden_valley_2450"), TEXT("399_arden_valley_2450.png"), 7.2, 5.8, false, EMotionKind::None },
		{400, TEXT("cliff_survey"), TEXT("400_arden_buttress"), TEXT("400_arden_buttress.png"), 7.2, 5.8, false, EMotionKind::None },
		{401, TEXT("cliff_survey"), TEXT("401_arden_gully"), TEXT("401_arden_gully.png"), 7.2, 5.8, false, EMotionKind::None },
		{402, TEXT("cliff_survey"), TEXT("402_arden_chimney"), TEXT("402_arden_chimney.png"), 7.2, 5.8, false, EMotionKind::None },
		{403, TEXT("cliff_survey"), TEXT("403_arden_traverse"), TEXT("403_arden_traverse.png"), 7.2, 5.8, false, EMotionKind::None },
		{404, TEXT("cliff_survey"), TEXT("404_arden_rim"), TEXT("404_arden_rim.png"), 7.2, 5.8, false, EMotionKind::None },
		{405, TEXT("cliff_survey"), TEXT("405_karris_basin"), TEXT("405_karris_basin.png"), 7.2, 5.8, false, EMotionKind::None },
		{406, TEXT("cliff_survey"), TEXT("406_karris_rift"), TEXT("406_karris_rift.png"), 7.2, 5.8, false, EMotionKind::None },
		{407, TEXT("cliff_survey"), TEXT("407_karris_formation"), TEXT("407_karris_formation.png"), 7.2, 5.8, false, EMotionKind::None },
		{408, TEXT("cliff_survey"), TEXT("408_karris_pass"), TEXT("408_karris_pass.png"), 7.2, 5.8, false, EMotionKind::None },
		{409, TEXT("cliff_survey"), TEXT("409_karris_escarpment"), TEXT("409_karris_escarpment.png"), 7.2, 5.8, false, EMotionKind::None },
		{410, TEXT("archive_survey"), TEXT("410_archive_portal"), TEXT("410_archive_portal.png"), 6.6, 2.4, false, EMotionKind::None },
		{411, TEXT("archive_survey"), TEXT("411_tide_section"), TEXT("411_tide_section.png"), 4.6, 2.4, false, EMotionKind::None },
		{412, TEXT("archive_survey"), TEXT("412_optical_desk"), TEXT("412_optical_desk.png"), 4.6, 2.4, false, EMotionKind::None },
		{413, TEXT("archive_survey"), TEXT("413_old_ferry"), TEXT("413_old_ferry.png"), 4.6, 2.4, false, EMotionKind::None },
		{464, TEXT("reading_survey"), TEXT("464_passage_of_terns"), TEXT("464_passage_of_terns.png"), 6.6, 2.4, false, EMotionKind::None },
		{465, TEXT("reading_survey"), TEXT("465_folded_spectacles"), TEXT("465_folded_spectacles.png"), 4.6, 2.4, false, EMotionKind::None },
		{466, TEXT("reading_survey"), TEXT("466_return_post"), TEXT("466_return_post.png"), 4.6, 2.4, false, EMotionKind::None },
		{467, TEXT("reading_survey"), TEXT("467_last_crossing"), TEXT("467_last_crossing.png"), 4.6, 2.4, false, EMotionKind::None },
		{414, TEXT("souk_survey"), TEXT("414_souk_lane"), TEXT("414_souk_lane.png"), 7.2, 2.4, false, EMotionKind::None },
		{415, TEXT("souk_survey"), TEXT("415_souk_weigh_house"), TEXT("415_souk_weigh_house.png"), 5.2, 2.4, false, EMotionKind::None },
		{416, TEXT("souk_survey"), TEXT("416_souk_ice_shop"), TEXT("416_souk_ice_shop.png"), 5.2, 2.4, false, EMotionKind::None },
		{417, TEXT("souk_survey"), TEXT("417_souk_cistern"), TEXT("417_souk_cistern.png"), 5.2, 2.4, false, EMotionKind::None },
		{472, TEXT("concourse_survey"), TEXT("472_capitol_forecourt"), TEXT("472_capitol_forecourt.png"), 6.2, 3.1, false, EMotionKind::None },
		{473, TEXT("concourse_survey"), TEXT("473_bronze_reader"), TEXT("473_bronze_reader.png"), 6.2, 3.1, false, EMotionKind::None },
		{474, TEXT("concourse_survey"), TEXT("474_transfer_gallery"), TEXT("474_transfer_gallery.png"), 6.2, 3.1, false, EMotionKind::None },
		{475, TEXT("concourse_survey"), TEXT("475_pier_booking"), TEXT("475_pier_booking.png"), 6.2, 3.1, false, EMotionKind::None },
		{456, TEXT("dock_survey"), TEXT("456_crown_approach"), TEXT("456_crown_approach.png"), 7.8, 3.1, false, EMotionKind::None },
		{457, TEXT("dock_survey"), TEXT("457_service_channel"), TEXT("457_service_channel.png"), 5.2, 3.1, false, EMotionKind::None },
		{458, TEXT("dock_survey"), TEXT("458_spice_apron"), TEXT("458_spice_apron.png"), 7.4, 3.1, false, EMotionKind::None },
		{459, TEXT("dock_survey"), TEXT("459_outer_reach"), TEXT("459_outer_reach.png"), 7.6, 3.1, false, EMotionKind::None },
		{448, TEXT("span_survey"), TEXT("448_third_bell"), TEXT("448_third_bell.png"), 6.5, 3.0, false, EMotionKind::None },
		{449, TEXT("span_survey"), TEXT("449_courts_crossing"), TEXT("449_courts_crossing.png"), 6.3, 3.0, false, EMotionKind::None },
		{450, TEXT("span_survey"), TEXT("450_civic_junction"), TEXT("450_civic_junction.png"), 6.5, 3.0, false, EMotionKind::None },
		{451, TEXT("span_survey"), TEXT("451_foundry_arc"), TEXT("451_foundry_arc.png"), 7.4, 3.4, false, EMotionKind::None },
		{468, TEXT("harbour_survey"), TEXT("468_west_davit"), TEXT("468_west_davit.png"), 6.5, 3.0, false, EMotionKind::None },
		{469, TEXT("harbour_survey"), TEXT("469_pilot_landing"), TEXT("469_pilot_landing.png"), 6.3, 3.0, false, EMotionKind::None },
		{470, TEXT("harbour_survey"), TEXT("470_east_cradle"), TEXT("470_east_cradle.png"), 6.5, 3.0, false, EMotionKind::None },
		{471, TEXT("harbour_survey"), TEXT("471_canal_garden"), TEXT("471_canal_garden.png"), 7.4, 3.4, false, EMotionKind::None },
		{496, TEXT("block_survey"), TEXT("496_foundry_yards"), TEXT("496_foundry_yards.png"), 7.8, 4.5, false, EMotionKind::None },
		{497, TEXT("block_survey"), TEXT("497_capitol_approaches"), TEXT("497_capitol_approaches.png"), 7.8, 4.5, false, EMotionKind::None },
		{498, TEXT("block_survey"), TEXT("498_underworld_terraces"), TEXT("498_underworld_terraces.png"), 7.8, 4.5, false, EMotionKind::None },
		{499, TEXT("block_survey"), TEXT("499_eastern_spine"), TEXT("499_eastern_spine.png"), 7.8, 4.5, false, EMotionKind::None },
		{504, TEXT("cuts_survey"), TEXT("504_transformer_cut"), TEXT("504_transformer_cut.png"), 7.8, 4.5, false, EMotionKind::None },
		{505, TEXT("cuts_survey"), TEXT("505_fan_alley"), TEXT("505_fan_alley.png"), 7.8, 4.5, false, EMotionKind::None },
		{506, TEXT("cuts_survey"), TEXT("506_harbor_tea_lane"), TEXT("506_harbor_tea_lane.png"), 7.8, 4.5, false, EMotionKind::None },
		{507, TEXT("cuts_survey"), TEXT("507_condenser_quarter"), TEXT("507_condenser_quarter.png"), 7.8, 4.5, false, EMotionKind::None },
		{508, TEXT("bends_survey"), TEXT("508_button_turn"), TEXT("508_button_turn.png"), 7.8, 4.5, false, EMotionKind::None },
		{509, TEXT("bends_survey"), TEXT("509_cable_bend"), TEXT("509_cable_bend.png"), 7.8, 4.5, false, EMotionKind::None },
		{510, TEXT("bends_survey"), TEXT("510_stone_fold"), TEXT("510_stone_fold.png"), 7.8, 4.5, false, EMotionKind::None },
		{511, TEXT("bends_survey"), TEXT("511_midtown_return"), TEXT("511_midtown_return.png"), 7.8, 4.5, false, EMotionKind::None },
		{512, TEXT("gardens_survey"), TEXT("512_aurora_court"), TEXT("512_aurora_court.png"), 7.8, 4.5, false, EMotionKind::None },
		{513, TEXT("gardens_survey"), TEXT("513_foundry_iris"), TEXT("513_foundry_iris.png"), 7.8, 4.5, false, EMotionKind::None },
		{514, TEXT("gardens_survey"), TEXT("514_neon_collector"), TEXT("514_neon_collector.png"), 7.8, 4.5, false, EMotionKind::None },
		{515, TEXT("gardens_survey"), TEXT("515_solar_terrace"), TEXT("515_solar_terrace.png"), 7.8, 4.5, false, EMotionKind::None },
		{516, TEXT("studios_survey"), TEXT("516_cove_shop"), TEXT("516_cove_shop.png"), 7.8, 4.5, false, EMotionKind::None },
		{517, TEXT("studios_survey"), TEXT("517_broth_stand"), TEXT("517_broth_stand.png"), 7.8, 4.5, false, EMotionKind::None },
		{518, TEXT("studios_survey"), TEXT("518_forge_atelier"), TEXT("518_forge_atelier.png"), 7.8, 4.5, false, EMotionKind::None },
		{519, TEXT("studios_survey"), TEXT("519_botanist"), TEXT("519_botanist.png"), 7.8, 4.5, false, EMotionKind::None },
		{520, TEXT("stairs_survey"), TEXT("520_rotor_street"), TEXT("520_rotor_street.png"), 7.8, 4.5, false, EMotionKind::None },
		{521, TEXT("stairs_survey"), TEXT("521_works_bridge"), TEXT("521_works_bridge.png"), 7.8, 4.5, false, EMotionKind::None },
		{522, TEXT("stairs_survey"), TEXT("522_bath_stair"), TEXT("522_bath_stair.png"), 7.8, 4.5, false, EMotionKind::None },
		{523, TEXT("stairs_survey"), TEXT("523_lantern_room"), TEXT("523_lantern_room.png"), 7.8, 4.5, false, EMotionKind::None },
		{524, TEXT("calendar_survey"), TEXT("524_approach_calendar"), TEXT("524_approach_calendar.png"), 7.8, 4.5, false, EMotionKind::None },
		{525, TEXT("calendar_survey"), TEXT("525_solar_ring"), TEXT("525_solar_ring.png"), 7.8, 4.5, false, EMotionKind::None },
		{526, TEXT("calendar_survey"), TEXT("526_loggia"), TEXT("526_loggia.png"), 7.8, 4.5, false, EMotionKind::None },
		{527, TEXT("calendar_survey"), TEXT("527_open_meridian"), TEXT("527_open_meridian.png"), 7.8, 4.5, false, EMotionKind::None },
		{528, TEXT("tents_survey"), TEXT("528_mint_row"), TEXT("528_mint_row.png"), 7.8, 4.5, false, EMotionKind::None },
		{529, TEXT("tents_survey"), TEXT("529_north_gate"), TEXT("529_north_gate.png"), 7.8, 4.5, false, EMotionKind::None },
		{530, TEXT("tents_survey"), TEXT("530_foundry_stalls"), TEXT("530_foundry_stalls.png"), 7.8, 4.5, false, EMotionKind::None },
		{531, TEXT("tents_survey"), TEXT("531_lower_arcade"), TEXT("531_lower_arcade.png"), 7.8, 4.5, false, EMotionKind::None },
		{532, TEXT("museums_survey"), TEXT("532_crucible"), TEXT("532_crucible.png"), 7.8, 4.5, false, EMotionKind::None },
		{533, TEXT("museums_survey"), TEXT("533_sound"), TEXT("533_sound.png"), 7.8, 4.5, false, EMotionKind::None },
		{534, TEXT("museums_survey"), TEXT("534_orchard"), TEXT("534_orchard.png"), 7.8, 4.5, false, EMotionKind::None },
		{535, TEXT("museums_survey"), TEXT("535_market_roofs"), TEXT("535_market_roofs.png"), 7.8, 4.5, false, EMotionKind::None },
		{536, TEXT("spires_survey"), TEXT("536_heat_sink"), TEXT("536_heat_sink.png"), 7.8, 4.5, false, EMotionKind::None },
		{537, TEXT("spires_survey"), TEXT("537_signal_vane"), TEXT("537_signal_vane.png"), 7.8, 4.5, false, EMotionKind::None },
		{538, TEXT("spires_survey"), TEXT("538_petals"), TEXT("538_petals.png"), 7.8, 4.5, false, EMotionKind::None },
		{539, TEXT("spires_survey"), TEXT("539_court_from_above"), TEXT("539_court_from_above.png"), 7.8, 4.5, false, EMotionKind::None },
		{540, TEXT("foundry"), TEXT("540_foundry"), TEXT("540_foundry.png"), 7.8, 4.5, false, EMotionKind::None },
		{541, TEXT("foundry"), TEXT("541_quayside"), TEXT("541_quayside.png"), 7.8, 4.5, false, EMotionKind::None },
		{542, TEXT("foundry"), TEXT("542_market"), TEXT("542_market.png"), 7.8, 4.5, false, EMotionKind::None },
		{543, TEXT("foundry"), TEXT("543_inspection"), TEXT("543_inspection.png"), 7.8, 4.5, false, EMotionKind::None },
		{544, TEXT("foundry"), TEXT("544_press"), TEXT("544_press.png"), 7.8, 4.5, false, EMotionKind::None },
		{545, TEXT("foundry"), TEXT("545_works"), TEXT("545_works.png"), 7.8, 4.5, false, EMotionKind::None },
		{546, TEXT("foundry"), TEXT("546_upper"), TEXT("546_upper.png"), 7.8, 4.5, false, EMotionKind::None },
		{547, TEXT("foundry"), TEXT("547_mill"), TEXT("547_mill.png"), 7.8, 4.5, false, EMotionKind::None },
		{548, TEXT("foundry"), TEXT("548_furnace"), TEXT("548_furnace.png"), 7.8, 4.5, false, EMotionKind::None },
		{549, TEXT("foundry"), TEXT("549_shop_walk"), TEXT("549_shop_walk.png"), 7.8, 20.5, false, EMotionKind::None },
		{550, TEXT("foundry"), TEXT("550_floor_walk"), TEXT("550_floor_walk.png"), 7.8, 20.5, false, EMotionKind::None },
		{551, TEXT("foundry"), TEXT("551_stair_walk"), TEXT("551_stair_walk.png"), 7.8, 20.5, false, EMotionKind::None },
		{552, TEXT("calyx"), TEXT("552_sky_court"), TEXT("552_sky_court.png"), 7.8, 4.5, false, EMotionKind::None },
		{553, TEXT("calyx"), TEXT("553_paper_street"), TEXT("553_paper_street.png"), 7.8, 4.5, false, EMotionKind::None },
		{554, TEXT("calyx"), TEXT("554_calyx_entry"), TEXT("554_calyx_entry.png"), 7.8, 4.5, false, EMotionKind::None },
		{555, TEXT("calyx"), TEXT("555_calyx_floor"), TEXT("555_calyx_floor.png"), 7.8, 4.5, false, EMotionKind::None },
		{556, TEXT("calyx"), TEXT("556_calyx_stairs"), TEXT("556_calyx_stairs.png"), 7.8, 4.5, false, EMotionKind::None },
		{557, TEXT("calyx"), TEXT("557_calyx_box"), TEXT("557_calyx_box.png"), 7.8, 4.5, false, EMotionKind::None },
		{558, TEXT("calyx"), TEXT("558_calyx_balcony"), TEXT("558_calyx_balcony.png"), 7.8, 4.5, false, EMotionKind::None },
		{559, TEXT("calyx"), TEXT("559_skywalk"), TEXT("559_skywalk.png"), 7.8, 4.5, false, EMotionKind::None },
		{560, TEXT("calyx"), TEXT("560_east_tailors"), TEXT("560_east_tailors.png"), 7.8, 4.5, false, EMotionKind::None },
		{561, TEXT("calyx"), TEXT("561_stage_door"), TEXT("561_stage_door.png"), 7.8, 20.5, false, EMotionKind::None },
		{562, TEXT("calyx"), TEXT("562_balcony_walk"), TEXT("562_balcony_walk.png"), 7.8, 20.5, false, EMotionKind::None },
		{563, TEXT("calyx"), TEXT("563_double_ascent"), TEXT("563_double_ascent.png"), 7.8, 20.5, false, EMotionKind::None },
		// Each city bake chooses its own blocks, viewpoints and three 8 s
		// routes. The suite stays opt-in on cooks without these survey rows.
		{564, TEXT("district_blocks"), TEXT("564_district_view"), TEXT("564_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{565, TEXT("district_blocks"), TEXT("565_district_view"), TEXT("565_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{566, TEXT("district_blocks"), TEXT("566_district_view"), TEXT("566_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{567, TEXT("district_blocks"), TEXT("567_district_view"), TEXT("567_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{568, TEXT("district_blocks"), TEXT("568_district_view"), TEXT("568_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{569, TEXT("district_blocks"), TEXT("569_district_view"), TEXT("569_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{570, TEXT("district_blocks"), TEXT("570_district_view"), TEXT("570_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{571, TEXT("district_blocks"), TEXT("571_district_view"), TEXT("571_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{572, TEXT("district_blocks"), TEXT("572_district_view"), TEXT("572_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{573, TEXT("district_blocks"), TEXT("573_district_view"), TEXT("573_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{574, TEXT("district_blocks"), TEXT("574_district_view"), TEXT("574_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{575, TEXT("district_blocks"), TEXT("575_district_view"), TEXT("575_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{576, TEXT("district_blocks"), TEXT("576_district_view"), TEXT("576_district_view.png"), 7.8, 4.5, false, EMotionKind::None },
		{577, TEXT("district_blocks"), TEXT("577_district_walk"), TEXT("577_district_walk.png"), 7.8, 8.5, false, EMotionKind::None },
		{578, TEXT("district_blocks"), TEXT("578_district_walk"), TEXT("578_district_walk.png"), 7.8, 8.5, false, EMotionKind::None },
		{579, TEXT("district_blocks"), TEXT("579_district_walk"), TEXT("579_district_walk.png"), 7.8, 8.5, false, EMotionKind::None },
		{492, TEXT("windward_survey"), TEXT("492_port_loggia"), TEXT("492_port_loggia.png"), 7.6, 4.5, false, EMotionKind::None },
		{493, TEXT("windward_survey"), TEXT("493_sunburst_rail"), TEXT("493_sunburst_rail.png"), 7.6, 4.5, false, EMotionKind::None },
		{494, TEXT("windward_survey"), TEXT("494_avenue_turn"), TEXT("494_avenue_turn.png"), 7.6, 4.5, false, EMotionKind::None },
		{495, TEXT("windward_survey"), TEXT("495_towards_the_river"), TEXT("495_towards_the_river.png"), 7.6, 4.5, false, EMotionKind::None },
		{480, TEXT("gallery_survey"), TEXT("480_tidal_watch"), TEXT("480_tidal_watch.png"), 6.5, 3.0, false, EMotionKind::None },
		{481, TEXT("gallery_survey"), TEXT("481_canal_folio"), TEXT("481_canal_folio.png"), 6.3, 3.0, false, EMotionKind::None },
		{482, TEXT("gallery_survey"), TEXT("482_solar_arch"), TEXT("482_solar_arch.png"), 6.5, 3.0, false, EMotionKind::None },
		{483, TEXT("gallery_survey"), TEXT("483_lee_garden"), TEXT("483_lee_garden.png"), 7.4, 3.4, false, EMotionKind::None },
		{420, TEXT("homes_survey"), TEXT("420_terrace_portal"), TEXT("420_terrace_portal.png"), 6.6, 2.4, false, EMotionKind::None },
		{421, TEXT("homes_survey"), TEXT("421_sun_room"), TEXT("421_sun_room.png"), 4.9, 2.4, false, EMotionKind::None },
		{422, TEXT("homes_survey"), TEXT("422_tenement_hall"), TEXT("422_tenement_hall.png"), 6.6, 2.4, false, EMotionKind::None },
		{423, TEXT("homes_survey"), TEXT("423_orbit_salon"), TEXT("423_orbit_salon.png"), 4.9, 2.4, false, EMotionKind::None },
		{424, TEXT("homes_survey"), TEXT("424_garden_passage"), TEXT("424_garden_passage.png"), 6.6, 2.4, false, EMotionKind::None },
		{425, TEXT("homes_survey"), TEXT("425_crescent_home"), TEXT("425_crescent_home.png"), 4.9, 2.4, false, EMotionKind::None },
		{430, TEXT("frontier_works"), TEXT("430_hale_headframe"), TEXT("430_hale_headframe.png"), 6.8, 2.4, false, EMotionKind::None },
		{431, TEXT("frontier_works"), TEXT("431_hale_heat_main"), TEXT("431_hale_heat_main.png"), 5.2, 2.4, false, EMotionKind::None },
		{432, TEXT("frontier_works"), TEXT("432_tidewatch_harvest"), TEXT("432_tidewatch_harvest.png"), 6.8, 2.4, false, EMotionKind::None },
		{433, TEXT("frontier_works"), TEXT("433_tidewatch_rain_square"), TEXT("433_tidewatch_rain_square.png"), 5.2, 2.4, false, EMotionKind::None },
		{434, TEXT("frontier_works"), TEXT("434_pale_aperture"), TEXT("434_pale_aperture.png"), 6.8, 2.4, false, EMotionKind::None },
		{435, TEXT("frontier_works"), TEXT("435_pale_pressure_lock"), TEXT("435_pale_pressure_lock.png"), 5.2, 2.4, false, EMotionKind::None },
		{484, TEXT("frontier_margins"), TEXT("484_hale_gate_tracks"), TEXT("484_hale_gate_tracks.png"), 6.9, 2.5, false, EMotionKind::None },
		{485, TEXT("frontier_margins"), TEXT("485_hale_work_light"), TEXT("485_hale_work_light.png"), 5.7, 2.5, false, EMotionKind::None },
		{486, TEXT("frontier_margins"), TEXT("486_tycho_dish_threshold"), TEXT("486_tycho_dish_threshold.png"), 6.9, 2.5, false, EMotionKind::None },
		{487, TEXT("frontier_margins"), TEXT("487_tidewatch_counterweights"), TEXT("487_tidewatch_counterweights.png"), 6.9, 2.5, false, EMotionKind::None },
		{476, TEXT("district_roofs"), TEXT("476_dyers_hill"), TEXT("476_dyers_hill.png"), 6.7, 2.4, false, EMotionKind::None },
		{477, TEXT("district_roofs"), TEXT("477_water_glaze"), TEXT("477_water_glaze.png"), 5.7, 2.4, false, EMotionKind::None },
		{478, TEXT("district_roofs"), TEXT("478_yard_kilns"), TEXT("478_yard_kilns.png"), 5.7, 2.4, false, EMotionKind::None },
		{479, TEXT("district_roofs"), TEXT("479_harbour_terraces"), TEXT("479_harbour_terraces.png"), 5.7, 2.4, false, EMotionKind::None },
		{436, TEXT("medina_vista"), TEXT("436_harbour_lantern"), TEXT("436_harbour_lantern.png"), 7.2, 2.4, false, EMotionKind::None },
		{437, TEXT("medina_vista"), TEXT("437_guild_intake"), TEXT("437_guild_intake.png"), 5.2, 2.4, false, EMotionKind::None },
		{438, TEXT("medina_vista"), TEXT("438_spice_drum"), TEXT("438_spice_drum.png"), 5.2, 2.4, false, EMotionKind::None },
		{439, TEXT("medina_vista"), TEXT("439_caravan_wall"), TEXT("439_caravan_wall.png"), 5.2, 2.4, false, EMotionKind::None },
		{440, TEXT("shop_survey"), TEXT("440_hillside_row"), TEXT("440_hillside_row.png"), 6.8, 2.4, false, EMotionKind::None },
		{441, TEXT("shop_survey"), TEXT("441_low_tide"), TEXT("441_low_tide.png"), 5.2, 2.4, false, EMotionKind::None },
		{442, TEXT("shop_survey"), TEXT("442_kiln_walk"), TEXT("442_kiln_walk.png"), 6.8, 2.4, false, EMotionKind::None },
		{443, TEXT("shop_survey"), TEXT("443_epicycle"), TEXT("443_epicycle.png"), 5.2, 2.4, false, EMotionKind::None },
		{444, TEXT("shop_survey"), TEXT("444_tea_rooms"), TEXT("444_tea_rooms.png"), 6.8, 2.4, false, EMotionKind::None },
		{445, TEXT("shop_survey"), TEXT("445_kite_makers"), TEXT("445_kite_makers.png"), 6.8, 2.4, false, EMotionKind::None },
		{446, TEXT("shop_survey"), TEXT("446_infusions"), TEXT("446_infusions.png"), 6.8, 2.4, false, EMotionKind::None },
		{447, TEXT("shop_survey"), TEXT("447_cascade"), TEXT("447_cascade.png"), 5.2, 2.4, false, EMotionKind::None },
		{452, TEXT("kharis_street"), TEXT("452_bazaar_sling"), TEXT("452_bazaar_sling.png"), 7.2, 2.4, false, EMotionKind::None },
		{453, TEXT("kharis_street"), TEXT("453_gallery_winch"), TEXT("453_gallery_winch.png"), 5.2, 2.4, false, EMotionKind::None },
		{454, TEXT("kharis_street"), TEXT("454_rewinding_shop"), TEXT("454_rewinding_shop.png"), 5.2, 2.4, false, EMotionKind::None },
		{455, TEXT("kharis_street"), TEXT("455_bay_still"), TEXT("455_bay_still.png"), 5.2, 2.4, false, EMotionKind::None },
		{460, TEXT("kharis_fringe"), TEXT("460_glasswater"), TEXT("460_glasswater.png"), 8.4, 2.4, false, EMotionKind::None },
		{461, TEXT("kharis_fringe"), TEXT("461_filter_run"), TEXT("461_filter_run.png"), 6.3, 2.4, false, EMotionKind::None },
		{462, TEXT("kharis_fringe"), TEXT("462_lift_ring"), TEXT("462_lift_ring.png"), 6.3, 2.4, false, EMotionKind::None },
		{463, TEXT("kharis_fringe"), TEXT("463_salt_exchange"), TEXT("463_salt_exchange.png"), 6.3, 2.4, false, EMotionKind::None },
		{488, TEXT("kharis_facades"), TEXT("488_indigo_gallery"), TEXT("488_indigo_gallery.png"), 8.2, 2.4, false, EMotionKind::None },
		{489, TEXT("kharis_facades"), TEXT("489_clinic_stair"), TEXT("489_clinic_stair.png"), 5.8, 2.4, false, EMotionKind::None },
		{490, TEXT("kharis_facades"), TEXT("490_tea_boiler"), TEXT("490_tea_boiler.png"), 5.8, 2.4, false, EMotionKind::None },
		{491, TEXT("kharis_facades"), TEXT("491_sailcloth_shop"), TEXT("491_sailcloth_shop.png"), 5.8, 2.4, false, EMotionKind::None },
		{500, TEXT("kharis_type"), TEXT("500_oasis_crown"), TEXT("500_oasis_crown.png"), 8.2, 2.4, false, EMotionKind::None },
		{501, TEXT("kharis_type"), TEXT("501_coffee_bells"), TEXT("501_coffee_bells.png"), 5.8, 2.4, false, EMotionKind::None },
		{502, TEXT("kharis_type"), TEXT("502_water_guild_lintel"), TEXT("502_water_guild_lintel.png"), 5.8, 2.4, false, EMotionKind::None },
		{503, TEXT("kharis_type"), TEXT("503_old_medina_exchange"), TEXT("503_old_medina_exchange.png"), 5.8, 2.4, false, EMotionKind::None },
		{142, TEXT("marine"), TEXT("142_western_low"), TEXT("142_western_low.png"), 6., 2.5, false, EMotionKind::None },
		{143, TEXT("marine"), TEXT("143_cloud_wall"), TEXT("143_cloud_wall.png"), 5.5, 2.5, false, EMotionKind::None },
		{144, TEXT("marine"), TEXT("144_eye"), TEXT("144_eye.png"), 5.5, 3., false, EMotionKind::None },
		{145, TEXT("marine"), TEXT("145_squall"), TEXT("145_squall.png"), 5.5, 3., false, EMotionKind::None },
		{152, TEXT("fieldwork"), TEXT("152_survey"), TEXT("152_survey.png"), 3.0, 14., false, EMotionKind::None },
		{153, TEXT("fieldwork"), TEXT("153_notes"), TEXT("153_notes.png"), 2.8, 14., false, EMotionKind::None },
		{154, TEXT("fieldwork"), TEXT("154_receiver"), TEXT("154_receiver.png"), 2.1, 11., false, EMotionKind::None },
		{860, TEXT("planet_sky"), TEXT("860_arden_skies"), TEXT("860_arden_skies.jpg"), 4., 158., false, EMotionKind::None },
		{861, TEXT("planet_sky"), TEXT("861_arden_day"), TEXT("861_arden_day.jpg"), 4., 85., false, EMotionKind::None },
		{862, TEXT("planet_sky"), TEXT("862_arden_from_space"), TEXT("862_arden_from_space.jpg"), 4., 45., false, EMotionKind::None },
		{863, TEXT("planet_sky"), TEXT("863_kharis_skies"), TEXT("863_kharis_skies.jpg"), 4., 132., false, EMotionKind::None },
		{865, TEXT("planet_storm"), TEXT("865_arden_storm"), TEXT("865_arden_storm.jpg"), 4., 95., false, EMotionKind::None },
		{866, TEXT("planet_storm"), TEXT("866_arden_storm_night"), TEXT("866_arden_storm_night.jpg"), 4., 34., false, EMotionKind::None },
		{867, TEXT("planet_storm"), TEXT("867_arden_hurricane"), TEXT("867_arden_hurricane.jpg"), 4., 60., false, EMotionKind::None },
		{868, TEXT("planet_storm"), TEXT("868_kharis_dust"), TEXT("868_kharis_dust.jpg"), 4., 110., false, EMotionKind::None },
		{864, TEXT("planet_worlds"), TEXT("864_other_worlds"), TEXT("864_other_worlds.jpg"), 4., 75., false, EMotionKind::None },
		{879, TEXT("planet_night"), TEXT("879_arden_night_side"), TEXT("879_arden_night_side.jpg"), 4., 70., false, EMotionKind::None },
		{869, TEXT("planet_night_film"), TEXT("869_arden_night_flight"), TEXT("869_arden_night_flight.jpg"), 8., 30., false, EMotionKind::None },
		{870, TEXT("planet_sky"), TEXT("870_arden_climb"), TEXT("870_arden_climb.jpg"), 4., 38., false, EMotionKind::None },
		{871, TEXT("planet_sky"), TEXT("871_kharis_climb"), TEXT("871_kharis_climb.jpg"), 4., 38., false, EMotionKind::None },
		{872, TEXT("planet_sky"), TEXT("872_arden_among"), TEXT("872_arden_among.jpg"), 4., 12., false, EMotionKind::None },
		{873, TEXT("planet_weather"), TEXT("873_arden_storm_comes"), TEXT("873_arden_storm_comes.jpg"), 8., 42., false, EMotionKind::None },
		{874, TEXT("planet_weather"), TEXT("874_arden_storm_flight"), TEXT("874_arden_storm_flight.jpg"), 8., 42., false, EMotionKind::None },
		{875, TEXT("planet_weather"), TEXT("875_arden_hurricane"), TEXT("875_arden_hurricane.jpg"), 8., 30., false, EMotionKind::None },
		{876, TEXT("planet_weather"), TEXT("876_kharis_dust_comes"), TEXT("876_kharis_dust_comes.jpg"), 26., 42., false, EMotionKind::None },
		{877, TEXT("planet_weather"), TEXT("877_arden_rain_arrives"), TEXT("877_arden_rain_arrives.jpg"), 8., 20., false, EMotionKind::None },
		{878, TEXT("planet_weather"), TEXT("878_arden_night_storm"), TEXT("878_arden_night_storm.jpg"), 8., 20., false, EMotionKind::None },
		{894, TEXT("planet_ground"), TEXT("894_arden_country"), TEXT("894_arden_country.jpg"), 4., 480., false, EMotionKind::None },
		{897, TEXT("planet_cards"), TEXT("897_postcards"), TEXT("897_postcards.jpg"), 4., 290., false, EMotionKind::None },
		{896, TEXT("planet_shores"), TEXT("896_postcards"), TEXT("896_postcards.jpg"), 4., 460., false, EMotionKind::None },
		{895, TEXT("planet_desert"), TEXT("895_kharis_country"), TEXT("895_kharis_country.jpg"), 4., 420., false, EMotionKind::None },
		{899, TEXT("planet_rocks"), TEXT("899_arden_rocks"), TEXT("899_arden_rocks.jpg"), 4., 760., false, EMotionKind::None },
		{898, TEXT("planet_mesas"), TEXT("898_kharis_rocks"), TEXT("898_kharis_rocks.jpg"), 4., 760., false, EMotionKind::None },
		{882, TEXT("planet_space"), TEXT("882_arden_space"), TEXT("882_arden_space.jpg"), 4., 240., false, EMotionKind::None },
		{885, TEXT("planet_space"), TEXT("885_kharis_space"), TEXT("885_kharis_space.jpg"), 4., 200., false, EMotionKind::None },
		{881, TEXT("planet_old"), TEXT("881_arden_air"), TEXT("881_arden_air.jpg"), 4., 460., false, EMotionKind::None },
		{884, TEXT("planet_sea"), TEXT("884_arden_sea"), TEXT("884_arden_sea.jpg"), 4., 320., false, EMotionKind::None },
		{880, TEXT("planet_old"), TEXT("880_arden_foot"), TEXT("880_arden_foot.jpg"), 4., 230., false, EMotionKind::None },
		{883, TEXT("planet_old"), TEXT("883_kharis_foot"), TEXT("883_kharis_foot.jpg"), 4., 270., false, EMotionKind::None },
		{886, TEXT("planet_fast"), TEXT("886_arden_fast"), TEXT("886_arden_fast.jpg"), 8., 24., false, EMotionKind::None },
		{887, TEXT("planet_fast"), TEXT("887_kharis_fast"), TEXT("887_kharis_fast.jpg"), 8., 24., false, EMotionKind::None },
		{888, TEXT("planet_moves"), TEXT("888_arden_walk"), TEXT("888_arden_walk.jpg"), 8., 14., false, EMotionKind::None },
		{889, TEXT("planet_moves"), TEXT("889_arden_flight"), TEXT("889_arden_flight.jpg"), 8., 24., false, EMotionKind::None },
		{890, TEXT("planet_moves"), TEXT("890_arden_ascent"), TEXT("890_arden_ascent.jpg"), 8., 38., false, EMotionKind::None },
		{891, TEXT("planet_moves"), TEXT("891_kharis_walk"), TEXT("891_kharis_walk.jpg"), 8., 14., false, EMotionKind::None },
		{892, TEXT("planet_moves"), TEXT("892_kharis_flight"), TEXT("892_kharis_flight.jpg"), 8., 24., false, EMotionKind::None },
		{893, TEXT("planet_moves"), TEXT("893_kharis_ascent"), TEXT("893_kharis_ascent.jpg"), 8., 38., false, EMotionKind::None },
		{155, TEXT("fieldwork"), TEXT("155_filing"), TEXT("155_filing.png"), 2.8, 16., false, EMotionKind::None },
		{276, TEXT("pilot_scanner"), TEXT("276_look_up"), TEXT("276_look_up.png"), 2.7, 7., false, EMotionKind::None },
		{277, TEXT("pilot_scanner"), TEXT("277_read_and_turn"), TEXT("277_read_and_turn.png"), 2.1, 5., false, EMotionKind::None },
		{278, TEXT("pilot_scanner"), TEXT("278_draw_and_stow"), TEXT("278_draw_and_stow.png"), 2.1, 5., false, EMotionKind::None },
		{279, TEXT("pilot_scanner"), TEXT("279_move_and_interrupt"), TEXT("279_move_and_interrupt.png"), 2.1, 5., false, EMotionKind::None },
		{314, TEXT("questions"), TEXT("314_dock_game"), TEXT("314_dock_game.png"), 3.4, 36., false, EMotionKind::None },
		{315, TEXT("questions"), TEXT("315_workshop_game"), TEXT("315_workshop_game.png"), 3.4, 38., false, EMotionKind::None },
		{316, TEXT("questions"), TEXT("316_game_match"), TEXT("316_game_match.png"), 3.4, 55., false, EMotionKind::None },
		{317, TEXT("questions"), TEXT("317_game_bench"), TEXT("317_game_bench.png"), 3.4, 36., false, EMotionKind::None },
		{318, TEXT("questions"), TEXT("318_game_cancel"), TEXT("318_game_cancel.png"), 3.4, 22., false, EMotionKind::None },
		{319, TEXT("questions"), TEXT("319_game_rematch"), TEXT("319_game_rematch.png"), 3.4, 61., false, EMotionKind::None },
		{280, TEXT("replies"), TEXT("280_telling_a_story"), TEXT("280_telling_a_story.png"), 3.1, 26., false, EMotionKind::None },
		{281, TEXT("replies"), TEXT("281_interrupted"), TEXT("281_interrupted.png"), 3.1, 27., false, EMotionKind::None },
		{282, TEXT("replies"), TEXT("282_listening"), TEXT("282_listening.png"), 3.1, 54., false, EMotionKind::None },
		{283, TEXT("replies"), TEXT("283_say_again"), TEXT("283_say_again.png"), 3.1, 29., false, EMotionKind::None },
		{308, TEXT("resident_stride"), TEXT("308_market_ascent"), TEXT("308_market_ascent.png"), 4.5, 18., false, EMotionKind::None },
		{309, TEXT("resident_stride"), TEXT("309_market_descent"), TEXT("309_market_descent.png"), 3.2, 16., false, EMotionKind::None },
		{310, TEXT("resident_stride"), TEXT("310_pasture"), TEXT("310_pasture.png"), 6.5, 14., false, EMotionKind::None },
		{311, TEXT("resident_attention"), TEXT("311_turn_to_answer"), TEXT("311_turn_to_answer.png"), 4.4, 21., false, EMotionKind::None },
		{312, TEXT("resident_attention"), TEXT("312_beside_the_market"), TEXT("312_beside_the_market.png"), 3.5, 26., false, EMotionKind::None },
		{313, TEXT("resident_attention"), TEXT("313_in_passing"), TEXT("313_in_passing.png"), 3.2, 13., false, EMotionKind::None },
		{320, TEXT("resident_corners"), TEXT("320_around_the_bend"), TEXT("320_around_the_bend.png"), 3.4, 17., false, EMotionKind::None },
		{321, TEXT("resident_corners"), TEXT("321_sharing_the_corner"), TEXT("321_sharing_the_corner.png"), 3.4, 19., false, EMotionKind::None },
		{322, TEXT("controller"), TEXT("322_remembering"), TEXT("322_remembering.png"), 3.4, 24., false, EMotionKind::None },
		{323, TEXT("controller"), TEXT("323_at_the_desk"), TEXT("323_at_the_desk.png"), 3.4, 16., false, EMotionKind::None },
		{286, TEXT("pilot_touch"), TEXT("286_call_panel"), TEXT("286_call_panel.png"), 3.2, 5., false, EMotionKind::None },
		{287, TEXT("pilot_touch"), TEXT("287_call_left"), TEXT("287_call_left.png"), 3.2, 5., false, EMotionKind::None },
		{288, TEXT("caravan"), TEXT("288_postern"), TEXT("288_postern.png"), 7.5, 6., false, EMotionKind::None },
		{289, TEXT("caravan"), TEXT("289_wayside"), TEXT("289_wayside.png"), 5.5, 6., false, EMotionKind::None },
		{290, TEXT("caravan"), TEXT("290_convoy"), TEXT("290_convoy.png"), 6.5, 6., false, EMotionKind::None },
		{291, TEXT("caravan"), TEXT("291_trails"), TEXT("291_trails.png"), 7., 6., false, EMotionKind::None },
		{292, TEXT("archive_way"), TEXT("292_archive_crossing"), TEXT("292_archive_crossing.png"), 1.72, 174., true, EMotionKind::None },
		{293, TEXT("archive_way"), TEXT("293_courtesy_stop"), TEXT("293_courtesy_stop.png"), 1.72, 155., true, EMotionKind::None },
		{294, TEXT("archive_way"), TEXT("294_archive_hall"), TEXT("294_archive_hall.png"), 1.72, 86., true, EMotionKind::None },
		{295, TEXT("archive_way"), TEXT("295_folio_press"), TEXT("295_folio_press.png"), 1.72, 264., true, EMotionKind::None },
		{296, TEXT("reading_room"), TEXT("296_reading_table"), TEXT("296_reading_table.png"), 1.72, 95., true, EMotionKind::None },
		{297, TEXT("reading_room"), TEXT("297_courts_crossing"), TEXT("297_courts_crossing.png"), 1.72, 178., true, EMotionKind::None },
		{298, TEXT("reading_room"), TEXT("298_third_bell"), TEXT("298_third_bell.png"), 1.72, 75., true, EMotionKind::None },
		{299, TEXT("reading_room"), TEXT("299_rain_tea"), TEXT("299_rain_tea.png"), 1.72, 153., true, EMotionKind::None },
		{300, TEXT("tea_gate"), TEXT("300_saffron_lane"), TEXT("300_saffron_lane.png"), 1.72, 120., true, EMotionKind::None },
		{301, TEXT("tea_gate"), TEXT("301_ember_tin"), TEXT("301_ember_tin.png"), 1.72, 102., true, EMotionKind::None },
		{302, TEXT("tea_gate"), TEXT("302_civic_window"), TEXT("302_civic_window.png"), 1.72, 89., true, EMotionKind::None },
		{303, TEXT("tea_gate"), TEXT("303_glass_tube"), TEXT("303_glass_tube.png"), 1.72, 103., true, EMotionKind::None },
		{304, TEXT("civic_mail"), TEXT("304_market_reply"), TEXT("304_market_reply.png"), 1.72, 144., true, EMotionKind::None },
		{305, TEXT("civic_mail"), TEXT("305_civic_van"), TEXT("305_civic_van.png"), 1.72, 194., true, EMotionKind::None },
		{306, TEXT("civic_mail"), TEXT("306_news_cart"), TEXT("306_news_cart.png"), 1.72, 133., true, EMotionKind::None },
		{307, TEXT("civic_mail"), TEXT("307_return_edition"), TEXT("307_return_edition.png"), 1.72, 323., true, EMotionKind::None },
		{146, TEXT("neighbours"), TEXT("146_west_fountain"), TEXT("146_west_fountain.png"), 1.2, 24., false, EMotionKind::None },
		{147, TEXT("neighbours"), TEXT("147_sundial_debate"), TEXT("147_sundial_debate.png"), 1.2, 26., false, EMotionKind::None },
		{148, TEXT("freight"), TEXT("148_rim_tea"), TEXT("148_rim_tea.png"), 12.7, 2.2, true, EMotionKind::None },
		{149, TEXT("freight"), TEXT("149_dispatch_clerk"), TEXT("149_dispatch_clerk.png"), 16.6, 2.2, true, EMotionKind::None },
		{150, TEXT("freight"), TEXT("150_highport_release"), TEXT("150_highport_release.png"), 1.25, 59.0, true, EMotionKind::None },
		{151, TEXT("freight"), TEXT("151_anchorage_release"), TEXT("151_anchorage_release.png"), 1.25, 53.0, true, EMotionKind::None },
		{186, TEXT("introductions"), TEXT("186_valehaven_walk"), TEXT("186_valehaven_walk.png"), 1.2, 75., false, EMotionKind::None },
		{187, TEXT("introductions"), TEXT("187_highport_walk"), TEXT("187_highport_walk.png"), 1.2, 75., false, EMotionKind::None },
		{188, TEXT("city_walks"), TEXT("188_meridian_walk"), TEXT("188_meridian_walk.png"), 1.2, 90., false, EMotionKind::None },
		{189, TEXT("city_walks"), TEXT("189_karris_walk"), TEXT("189_karris_walk.png"), 1.2, 90., false, EMotionKind::None },
		{190, TEXT("meadow"), TEXT("190_pasture"), TEXT("190_pasture.png"), 6., 6.71, false, EMotionKind::None },
		{191, TEXT("meadow"), TEXT("191_stems"), TEXT("191_stems.png"), 4.5, 6.71, false, EMotionKind::None },
		{193, TEXT("waterline"), TEXT("193_riffles"), TEXT("193_riffles.png"), 5.8, 5.5, false, EMotionKind::None },
		{194, TEXT("waterline"), TEXT("194_runup"), TEXT("194_runup.png"), 6.1, 5.5, false, EMotionKind::None },
		{195, TEXT("waterline"), TEXT("195_breakers"), TEXT("195_breakers.png"), 5.2, 6.2, false, EMotionKind::None },
		{196, TEXT("waterline"), TEXT("196_pressure"), TEXT("196_pressure.png"), 4.7, 4.8, false, EMotionKind::None },
		{219, TEXT("marsh"), TEXT("219_emergent"), TEXT("219_emergent.png"), 5.8, 5.6, false, EMotionKind::None },
		{220, TEXT("marsh"), TEXT("220_inlet"), TEXT("220_inlet.png"), 5.1, 5.6, false, EMotionKind::None },
		{246, TEXT("woodland"), TEXT("246_cone"), TEXT("246_cone.png"), 6.5, 5.5, false, EMotionKind::None },
		{247, TEXT("woodland"), TEXT("247_oak"), TEXT("247_oak.png"), 6.5, 5.5, false, EMotionKind::None },
		{248, TEXT("woodland"), TEXT("248_maple"), TEXT("248_maple.png"), 6.5, 5.5, false, EMotionKind::None },
		{249, TEXT("woodland"), TEXT("249_trail"), TEXT("249_trail.png"), 6.5, 5.5, false, EMotionKind::None },
		{221, TEXT("marsh"), TEXT("221_gravel"), TEXT("221_gravel.png"), 5.1, 5.6, false, EMotionKind::None },
		{216, TEXT("guest_flight"), TEXT("216_second_seat"), TEXT("216_second_seat.png"), 1.6, 221., false, EMotionKind::None },
		{217, TEXT("guest_flight"), TEXT("217_guest_outing"), TEXT("217_guest_outing.png"), 1.6, 291., false, EMotionKind::None },
		{284, TEXT("flight_album"), TEXT("284_rooftops"), TEXT("284_rooftops.png"), 1.6, 318., false, EMotionKind::None },
		{285, TEXT("flight_album"), TEXT("285_window_seat"), TEXT("285_window_seat.png"), 1.6, 318., false, EMotionKind::None },
		{218, TEXT("guest_flight"), TEXT("218_recall"), TEXT("218_recall.png"), 1.6, 208., false, EMotionKind::None },
		{192, TEXT("contacts"), TEXT("192_valehaven_call"), TEXT("192_valehaven_call.png"), 1.2, 128., false, EMotionKind::None },
		{123, TEXT("courier"), TEXT("123_street_delivery"), TEXT("123_street_delivery.png"), 1.6, 46.0, false, EMotionKind::None },
	};

	#include "SpaceCheckoutTake.inl"
	#include "SpaceCounterTake.inl"
	#include "SpaceMeadowTake.inl"
	#include "SpaceMouthTake.inl"

	struct FAutoQARuntime
	{
		FCheckoutMeasurements Checkout;
		FCounterMeasurements Service;
		FMeadowTake Meadow;
		SpaceSurfaceDetail::FPass Surface;
		bool bObserverAttached = false;
		FAutoQALogObserver LogObserver;
		bool bPlanBuilt = false;
		FString SuiteFilter;
		TArray<int32> StageIndices; // indices into GStages[]
		int32 PlanCursor = 0;
		int32 SubStage = 0; // 0=Setup, 1=Settling, 2=Measuring/Motion, 3=ScreenshotFlush
		double Clock = 0.0;
		double TotalRunStartSec = 0.0;
		TWeakObjectPtr<APlanetActor> ActiveBody;
		TWeakObjectPtr<ASpaceNpc> Resident;
		TMap<TWeakObjectPtr<ASpaceNpc>, FVector> Pedestrians;
		double ApproachTime = 0.;
		TWeakObjectPtr<AHUD> HiddenForCanopy;
		TOptional<planet::Vec3d> BeforeQuarterSun;
		TOptional<FSpaceInventory> BeforeHold;
		planet::Vec3d DuneAnchor{}, DuneAxis{};
		double DuneLevel = 0., LowestPass = 1.e7;
		double MinStep = 0.0;
		double MaxStep = 0.0;
		FSpaceMotionTake MotionTake;
		FSpaceStopTake StopTake;
		FSpaceHoldTake HoldTake;
		FSpaceHudTake HudTake;
		FSpaceFightTake FightTake;
		FSpaceActTake ActTake;
		FSpaceCrewTake CrewTake;
		FSpaceWardrobeTake WardrobeTake;
		FSpaceLookTake LookTake;
		FSpaceDashTake DashTake;
		FSpaceNestTake NestTake;
		FSpaceSetDownTake SetDownTake;
		FSpaceWyvernTake WyvernTake;
		FSpacePatronTake PatronTake;
		FSpaceDailyTake DailyTake;
		FSpaceBodyTake BodyTake;
		FSpaceCarryTake CarryTake;
		FSpaceDogfightTake DogfightTake;
		FSpacePlanetTake PlanetTake;
		FSpaceBenchTake BenchTake;
		FSpaceMedinaTake Medina;
		FSpaceOrbitalTake Orbital;
		FSpaceFerryTake Ferry;
		FSpaceConcordTake Concord;
		FSpaceCapitalTake Capital;
		FSpaceStreetcarTake Streets;
		FSpaceTernTake Tern;
		FSpaceShuttleTake Starling;
		FSpaceRainTake WaterShift;
		FSpaceArcadeTake Arcade;
		FSpaceAvenueTake Avenue;
		FSpaceSaffronTake Saffron;
		FSpaceGalleyTake Galley;
		FSpaceCourierTake Courier;
		FSpaceWalkTake Introduction;
		FSpaceFlightVisit FlightVisit;
		FSpaceStreetTake Neighbours;
		FSpaceFieldTake Field;
		FSpaceReplyTake Reply;
		FSpacePadTake PadVisit;
		FSpacePanelTake Panel;
		FSpaceResidentTake Acting;
		FSpaceGazeReview Gaze;
		FSpaceArmReview Arms;
		int32 ActionStep = 0;
		int32 CreditsBefore = 0;
		bool bActionOk = false;
		TArray<double> EyeErrorDeg;
		FMouthMeasurements Mouth;
		double PeakBrow = 0.;
		double PeakHands = 0.;
		double PeakJaw = 0.0;
		double PeakStrokeM = 0.0;
		double TouchdownSec = -1.0;
		FVector StartForward = FVector::ForwardVector;
		FString ActiveNote;
		bool bStageSkipped = false;

		// Per-stage frame accumulators
		TArray<double> FrameMsSamples;
		double SampleSec = 0.0;
		double PostSampleSec = 0.0;
		double SampleGameMs = 0.0;
		double SampleRenderMs = 0.0;
		double SampleGpuMs = 0.0;
		double SampleDraws = 0.0;
		double SampleTris = 0.0;
		TArray<FMotionFrameSample> MotionSamples;

		// Startup hygiene snapshot (captured before Stage 0 starts)
		FLogHygieneCounts StartupHygiene;
		bool bCapturedStartupHygiene = false;

		TArray<FAutoQAStageMetrics> Results;

		void ResetRunState()
		{
			bPlanBuilt = false;
			SuiteFilter.Reset();
			StageIndices.Reset();
			PlanCursor = 0;
			SubStage = 0;
			Clock = 0.0;
			TotalRunStartSec = 0.0;
			BeforeQuarterSun.Reset();
			ActiveBody.Reset();
			ActiveNote.Reset();
			bStageSkipped = false;
			FrameMsSamples.Reset();
			SampleSec = 0.0;
			SampleGameMs = 0.0;
			SampleRenderMs = 0.0;
			SampleGpuMs = 0.0;
			SampleDraws = 0.0;
			SampleTris = 0.0;
			MotionSamples.Reset();
			StartupHygiene = FLogHygieneCounts();
			bCapturedStartupHygiene = false;
			Results.Reset();
			FScopeLock Lock(&LogObserver.Mutex);
			LogObserver.Total = FLogHygieneCounts();
			LogObserver.Stage = FLogHygieneCounts();
			LogObserver.SampleViolations.Reset();
		}
	};

	FAutoQARuntime GAutoQA;

	FString JsonEscape(const FString& In)
	{
		FString Out;
		Out.Reserve(In.Len() + 8);
		for (TCHAR C : In)
		{
			switch (C)
			{
			case TEXT('"'):  Out += TEXT("\\\""); break;
			case TEXT('\\'): Out += TEXT("\\\\"); break;
			case TEXT('\n'): Out += TEXT("\\n"); break;
			case TEXT('\r'): Out += TEXT("\\r"); break;
			case TEXT('\t'): Out += TEXT("\\t"); break;
			default:
				if (static_cast<uint32>(C) >= 32u)
				{
					Out.AppendChar(C);
				}
				break;
			}
		}
		return Out;
	}

	double ComputePercentile(TArray<double> SortedCopy, const double Quantile01)
	{
		if (SortedCopy.IsEmpty())
		{
			return 0.0;
		}
		Algo::Sort(SortedCopy);
		const int32 Idx = FMath::Clamp(FMath::FloorToInt32(Quantile01 * static_cast<double>(SortedCopy.Num() - 1)), 0, SortedCopy.Num() - 1);
		return SortedCopy[Idx];
	}

	void BuildTangentFrame(const planet::Vec3d& UpDir, planet::Vec3d& OutEast, planet::Vec3d& OutNorth)
	{
		const planet::Vec3d Pole = FMath::Abs(UpDir.z) < 0.99 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
		OutEast = planet::normalized(planet::cross(Pole, UpDir));
		OutNorth = planet::cross(UpDir, OutEast);
	}

	planet::Vec3d RandomSphereDir(uint64& RngState, const double MaxAbsZ)
	{
		RngState = planet::mix64(RngState);
		const double Z = (planet::hashToUnit(RngState) * 2.0 - 1.0) * MaxAbsZ;
		RngState = planet::mix64(RngState);
		const double Phi = planet::hashToUnit(RngState) * 2.0 * UE_DOUBLE_PI;
		const double Ring = FMath::Sqrt(FMath::Max(0.0, 1.0 - Z * Z));
		return planet::Vec3d(Ring * FMath::Cos(Phi), Ring * FMath::Sin(Phi), Z);
	}

	bool FindSunlitBiomeSpot(
		const APlanetActor* Body,
		const planet::Vec3d& SunPlanetM,
		const planet::ERuntimeBiomeId TargetBiome,
		const bool bRequireForest,
		const bool bAvoidForest,
		const uint64 Seed,
		planet::Vec3d& OutDir,
		planet::Vec3d& OutLookFlat,
		FString& OutDiag,
		bool bValleyCatchment = false)
	{
		if (!Body)
		{
			return false;
		}
		const planet::TerrainModel& T = Body->Terrain();
		const TSharedPtr<const planet::BiomeRegistry, ESPMode::ThreadSafe> Biomes = FPlanetBiomeRuntime::GetBiomeRegistry();
		const planet::Vec3d ToSun = planet::normalized(Body->ToPlanetM(PlanetUnreal::Position(SunPlanetM)));

		uint64 Rng = Seed ^ (static_cast<uint64>(T.params().seed) * 0x9E3779B97F4A7C15ull);
		double BestScore = -1.0e12;
		bool bFound = false;

		for (int32 Try = 0; Try < 6000; ++Try)
		{
			const planet::Vec3d Draw = RandomSphereDir(Rng, 0.72);
			// The forced shower has a 66 km core and +/-9 km distortion.
			// Sample the same highland forest in clear, rain and snow passes.
			const planet::Vec3d Dir = bValleyCatchment
				? planet::normalized(planet::kArdenValley + Draw * (54700. / T.radiusM())) : Draw;
			const double SunDot = planet::dot(Dir, ToSun);
			if (SunDot < 0.25 || (!bValleyCatchment && SunDot > 0.88))
			{
				continue;
			}
			if (T.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const planet::TerrainSample At = T.sampleAt(Dir, 12.0);
			if (Body->Visual().bHasWater && (At.underWater() || At.heightM < 8.0))
			{
				continue;
			}
			const double Slope = T.slopeDegAt(Dir, 8.0);
			if (Slope > 18.0)
			{
				continue;
			}

			double BiomeScore = 0.0;
			if (Biomes.IsValid() && TargetBiome != planet::ERuntimeBiomeId::Unknown)
			{
				const planet::ResolvedBiome Res = Biomes->resolveAt(T, Dir, At, Slope);
				if (Res.primary == TargetBiome)
				{
					BiomeScore = 1000.0 + Res.primaryWeight * 300.0;
				}
				else if (Res.secondary == TargetBiome)
				{
					BiomeScore = 400.0 + Res.secondaryWeight * 200.0;
				}
				else
				{
					continue;
				}
			}

			const double Forest = planet::forestCoverAt(T, Dir, At, Slope);
			if (bRequireForest && Forest < 0.35)
			{
				continue;
			}
			if (bAvoidForest && Forest > 0.12)
			{
				continue;
			}

			const double Score = BiomeScore
				+ (bRequireForest ? Forest * 450.0 : -Forest * 260.0)
				+ (1.0 - FMath::Abs(SunDot - 0.55)) * 180.0
				- Slope * 10.0;

			if (Score > BestScore)
			{
				BestScore = Score;
				OutDir = Dir;
				planet::Vec3d East, North;
				BuildTangentFrame(Dir, East, North);
				// Face ~45 deg off the sun for rich side-lit relief & shadows.
				const planet::Vec3d SunHoriz = planet::normalized(ToSun - Dir * planet::dot(ToSun, Dir));
				const planet::Vec3d Side = planet::normalized(planet::cross(Dir, SunHoriz));
				OutLookFlat = planet::normalized(SunHoriz * 0.55 + Side * 0.835);
				bFound = true;
				OutDiag = FString::Printf(TEXT("biome=%s elev=%.0fm slope=%.1fdeg forest=%.2f sunDot=%.2f"),
					ANSI_TO_TCHAR(planet::BiomeRegistry::biomeIdToString(TargetBiome)),
					At.heightM, Slope, Forest, SunDot);
			}
		}

		// Graceful fallback if strict biome match found nothing: pick any sunlit flat dry spot.
		if (!bFound)
		{
			const planet::Vec3d Across = planet::normalized(planet::cross(ToSun, planet::Vec3d(0.0, 0.0, 1.0)));
			OutDir = planet::normalized(ToSun * 0.72 + Across * 0.69);
			planet::Vec3d East, North;
			BuildTangentFrame(OutDir, East, North);
			OutLookFlat = North;
			OutDiag = TEXT("fallback_sunlit");
		}
		return true;
	}

	FMotionMetrics AnalyzeMotionSamples(const TArray<FMotionFrameSample>& Samples, const FVector& LocalUp)
	{
		FMotionMetrics M;
		M.MotionFrames = Samples.Num();
		if (Samples.Num() < 4)
		{
			return M;
		}
		M.bRecorded = true;

		TArray<double> DtMsList;
		DtMsList.Reserve(Samples.Num());
		double TotalSec = 0.0;
		double JerkSum = 0.0;
		int32 JerkCount = 0;
		double JerkMax = 0.0;
		double ZJitterSum = 0.0;
		double BoomDeltaMax = 0.0;
		int32 BoomReversals = 0;
		int32 LastBoomSign = 0;
		int32 StutterCount = 0;

		for (int32 i = 0; i < Samples.Num(); ++i)
		{
			const double DtMs = Samples[i].DeltaSec * 1000.0;
			TotalSec += Samples[i].DeltaSec;
			DtMsList.Add(DtMs);

			double FrameJerk = 0.0;
			if (i >= 2)
			{
				// Samples are taken at start of TickAutoQA (before this frame's pawn/camera update),
				// so CamLoc[i] - CamLoc[i-1] was integrated over Samples[i-1].DeltaSec.
				// Compare instantaneous camera velocity scaled by midpoint dt so steady framerate
				// is algebraically identical to |V1 - V0| while real camera velocity snaps/stutters
				// remain caught at full magnitude without false positives from normal GPU dt variance.
				const double Dt1 = FMath::Max(Samples[i - 1].DeltaSec, 1.0e-4);
				const double Dt0 = FMath::Max(Samples[i - 2].DeltaSec, 1.0e-4);
				const double DtMid = 0.5 * (Dt1 + Dt0);
				const FVector Vel1 = (Samples[i].CamLoc - Samples[i - 1].CamLoc) / Dt1;
				const FVector Vel0 = (Samples[i - 1].CamLoc - Samples[i - 2].CamLoc) / Dt0;
				FrameJerk = (Vel1 - Vel0).Size() * DtMid;
				JerkSum += FrameJerk;
				++JerkCount;
				JerkMax = FMath::Max(JerkMax, FrameJerk);

				const double Z2 = FVector::DotProduct(Samples[i].CamLoc - Samples[i].ActorLoc, LocalUp);
				const double Z1 = FVector::DotProduct(Samples[i - 1].CamLoc - Samples[i - 1].ActorLoc, LocalUp);
				const double Z0 = FVector::DotProduct(Samples[i - 2].CamLoc - Samples[i - 2].ActorLoc, LocalUp);
				ZJitterSum += FMath::Abs((Z2 - Z1) - (Z1 - Z0));
			}

			if (i >= 1)
			{
				const double dBoom = Samples[i].BoomLenCm - Samples[i - 1].BoomLenCm;
				BoomDeltaMax = FMath::Max(BoomDeltaMax, FMath::Abs(dBoom));
				if (FMath::Abs(dBoom) > 0.25)
				{
					const int32 Sign = (dBoom > 0.0) ? 1 : -1;
					if (LastBoomSign != 0 && Sign != LastBoomSign)
					{
						++BoomReversals;
					}
					LastBoomSign = Sign;
				}
			}

			if (DtMs > 50.0 || FrameJerk > 8.0)
			{
				++StutterCount;
			}
		}

		M.DurationSec = TotalSec;
		M.CamJerkMeanCm = JerkCount > 0 ? (JerkSum / static_cast<double>(JerkCount)) : 0.0;
		M.CamJerkMaxCm = JerkMax;
		M.CamZJitterCm = JerkCount > 0 ? (ZJitterSum / static_cast<double>(JerkCount)) : 0.0;
		M.BoomDeltaMaxCm = BoomDeltaMax;
		M.BoomReversals = BoomReversals;
		M.BoomReversalsPerSec = TotalSec > 0.01 ? (static_cast<double>(BoomReversals) / TotalSec) : 0.0;
		M.FrameDtP99Ms = ComputePercentile(DtMsList, 0.99);
		M.StutterFrames = StutterCount;
		return M;
	}

	bool IsGrassStaticMeshName(const FString& MeshName)
	{
		const FString L = MeshName.ToLower();
		return L.Contains(TEXT("grass"))
			|| L.Contains(TEXT("meadow"))
			|| L.Contains(TEXT("clover"))
			|| L.Contains(TEXT("wheat"))
			|| L.Contains(TEXT("rooibos"))
			|| L.Contains(TEXT("tussock"))
			|| L.Contains(TEXT("wildflower"))
			|| L.Contains(TEXT("flower"))
			|| L.Contains(TEXT("weed"));
	}

	FGrassProbeMetrics ProbeValehavenGrassPerimeter(const APlanetActor* HostPlanet, const ASpaceSite* OutpostSite)
	{
		FGrassProbeMetrics Out;
		if (!HostPlanet || !OutpostSite)
		{
			return Out;
		}
		Out.bRecorded = true;

		// Valehaven North Pad center is at Outpost->Pads()[0] (default [-72, 44, 0], half-size 17m x 17m).
		const FTransform SiteXf = OutpostSite->GetActorTransform();
		const bool bModV2 = OutpostSite->IsModularV2();
		FVector PadCenterLocalM(-72.0, 44.0, 0.0);
		double PadHalfM = 17.0;
		if (!OutpostSite->Pads().IsEmpty())
		{
			const FVector PadWorldCm = OutpostSite->Pads()[0].CentreCm;
			const FVector PadLocalCm = SiteXf.InverseTransformPositionNoScale(PadWorldCm);
			PadCenterLocalM = FVector(PadLocalCm.X * 0.01, bModV2 ? (-PadLocalCm.Y * 0.01) : (PadLocalCm.Y * 0.01), PadLocalCm.Z * 0.01);
			if (OutpostSite->Pads()[0].SizeM > 2.0)
			{
				PadHalfM = OutpostSite->Pads()[0].SizeM * 0.5;
			}
		}

		// Town perimeter approximation around Valehaven buildings (market_square / town cluster ~ [-42..35, -35..38]).
		const FVector TownCenterLocalM(-8.0, 14.0, 0.0);
		constexpr double TownApproxRadiusM = 34.0;

		double MinPadEdgeM = 1.0e9;
		double MinTownEdgeM = 1.0e9;
		double SectorMinM[8];
		for (int32 s = 0; s < 8; ++s)
		{
			SectorMinM[s] = 1.0e9;
		}

		TInlineComponentArray<UHierarchicalInstancedStaticMeshComponent*> Hisms;
		HostPlanet->GetComponents<UHierarchicalInstancedStaticMeshComponent>(Hisms);
		for (const UHierarchicalInstancedStaticMeshComponent* Comp : Hisms)
		{
			if (!Comp || !Comp->IsVisible())
			{
				continue;
			}
			const UStaticMesh* SM = Comp->GetStaticMesh();
			if (!SM || !IsGrassStaticMeshName(SM->GetName()))
			{
				continue;
			}
			const int32 Count = Comp->GetInstanceCount();
			if (Count <= 0)
			{
				continue;
			}
			// Quick bounding-sphere reject (> 180 m from pad/town).
			if (FVector::Dist(Comp->GetComponentLocation(), OutpostSite->GetActorLocation()) > 32000.0)
			{
				continue;
			}
			++Out.ActiveGrassComponents;
			for (int32 idx = 0; idx < Count; ++idx)
			{
				FTransform InstWorldXf;
				if (!Comp->GetInstanceTransform(idx, InstWorldXf, /*bWorldSpace=*/true))
				{
					continue;
				}
				if (InstWorldXf.GetScale3D().SizeSquared() < 1.0e-4)
				{
					continue; // Hidden by clearing
				}
				const FVector LocalCm = SiteXf.InverseTransformPositionNoScale(InstWorldXf.GetLocation());
				const FVector LocalM(LocalCm.X * 0.01, bModV2 ? (-LocalCm.Y * 0.01) : (LocalCm.Y * 0.01), LocalCm.Z * 0.01);

				// Signed distance outside axis-aligned pad square [PadCenter +- PadHalfM]
				const double Dx = FMath::Max(0.0, FMath::Abs(LocalM.X - PadCenterLocalM.X) - PadHalfM);
				const double Dy = FMath::Max(0.0, FMath::Abs(LocalM.Y - PadCenterLocalM.Y) - PadHalfM);
				const double PadEdgeDistM = FMath::Sqrt(Dx * Dx + Dy * Dy);

				if (PadEdgeDistM < 80.0)
				{
					++Out.VisibleInstances;
					MinPadEdgeM = FMath::Min(MinPadEdgeM, PadEdgeDistM);

					const double Angle = FMath::Atan2(LocalM.Y - PadCenterLocalM.Y, LocalM.X - PadCenterLocalM.X);
					const int32 Sector = FMath::Clamp(FMath::FloorToInt32(((Angle + UE_DOUBLE_PI) / (2.0 * UE_DOUBLE_PI)) * 8.0) % 8, 0, 7);
					SectorMinM[Sector] = FMath::Min(SectorMinM[Sector], PadEdgeDistM);
				}

				const double TownDistM = FMath::Max(0.0, FVector2D::Distance(FVector2D(LocalM.X, LocalM.Y), FVector2D(TownCenterLocalM.X, TownCenterLocalM.Y)) - TownApproxRadiusM);
				if (TownDistM < 80.0)
				{
					MinTownEdgeM = FMath::Min(MinTownEdgeM, TownDistM);
				}
			}
		}

		TArray<double> ValidSectors;
		for (int32 s = 0; s < 8; ++s)
		{
			if (SectorMinM[s] < 1.0e8)
			{
				ValidSectors.Add(SectorMinM[s]);
			}
		}
		Out.PadEdgeMinM = (MinPadEdgeM < 1.0e8) ? MinPadEdgeM : -1.0;
		Out.PadEdgeMedianM = !ValidSectors.IsEmpty() ? ComputePercentile(ValidSectors, 0.5) : -1.0;
		Out.TownEdgeMinM = (MinTownEdgeM < 1.0e8) ? MinTownEdgeM : -1.0;
		return Out;
	}

	bool FindEnterableInteriorRoom(const ASpaceSite* Site, FVector& OutFloorCm, FVector& OutFacingCm, FString& OutRoomDesc)
	{
		if (!Site || !Site->HasCityInteriorManifest())
		{
			return false;
		}
		const FSpaceCityInteriorManifest& Manifest = Site->CityInteriors();
		const FSpaceCityBuildingInterior* BestBldg = nullptr;
		const FSpaceCityInteriorRoom* BestRoom = nullptr;
		double BestArea = -1.0;

		for (const FSpaceCityBuildingInterior& Bldg : Manifest.Buildings)
		{
			if (Bldg.Rooms.IsEmpty())
			{
				continue;
			}
			for (const FSpaceCityInteriorRoom& Room : Bldg.Rooms)
			{
				if (Room.bIsSubterranean || Room.FloorIndex != 0 || !Room.LocalBoundsM.IsValid)
				{
					continue;
				}
				const FVector Sz = Room.LocalBoundsM.GetSize();
				const double Area = Sz.X * Sz.Y;
				if (Sz.X < 3.5 || Sz.Y < 3.5 || Sz.Z < 2.4)
				{
					continue;
				}
				double Score = Area + (Bldg.bFullShell ? 500.0 : 0.0) + static_cast<double>(Bldg.Props.Num()) * 15.0;
				const FString RoleL = Room.Role.ToLower();
				if (RoleL.Contains(TEXT("lobby")) || RoleL.Contains(TEXT("cantina")) || RoleL.Contains(TEXT("bar"))
					|| RoleL.Contains(TEXT("shop")) || RoleL.Contains(TEXT("bazaar")) || RoleL.Contains(TEXT("lounge")))
				{
					Score += 300.0;
				}
				if (Score > BestArea)
				{
					BestArea = Score;
					BestBldg = &Bldg;
					BestRoom = &Room;
				}
			}
		}

		if (!BestBldg || !BestRoom)
		{
			return false;
		}

		const FVector RoomCenterLocal = BestRoom->LocalBoundsM.GetCenter();
		const FVector RoomExtent = BestRoom->LocalBoundsM.GetExtent();
		const double YawRad = FMath::DegreesToRadians(BestBldg->YawDeg);
		const double C = FMath::Cos(YawRad);
		const double S = FMath::Sin(YawRad);
		const FVector OriginM = BestBldg->bHasLocalOrigin ? BestBldg->LocalOriginM : BestBldg->WorldCenterM;

		// Search a clean standing grid inside the room so the player NEVER spawns inside a floor cushion,
		// low tea table, bench, or interior partition wall (#17_mos_karran_interior -26.3 cm FootErr fix).
		const double MarginX = FMath::Min(0.85, RoomExtent.X * 0.35);
		const double MarginY = FMath::Min(0.85, RoomExtent.Y * 0.35);
		const double MinX = BestRoom->LocalBoundsM.Min.X + MarginX;
		const double MaxX = BestRoom->LocalBoundsM.Max.X - MarginX;
		const double MinY = BestRoom->LocalBoundsM.Min.Y + MarginY;
		const double MaxY = BestRoom->LocalBoundsM.Max.Y - MarginY;
		const FVector2D IdealXY(RoomCenterLocal.X - RoomExtent.X * 0.42, RoomCenterLocal.Y);
		const double FloorZM = BestRoom->LocalBoundsM.Min.Z;

		auto ComputeClearanceM = [BestBldg, BestRoom, OriginM, C, S, FloorZM](const FVector2D& CandXY) -> double
		{
			double MinClear = 10.0;
			for (const FSpaceCityInteriorProp& Prop : BestBldg->Props)
			{
				if (Prop.FloorIndex != BestRoom->FloorIndex)
				{
					continue;
				}
				FVector2D PropLocalXY(Prop.LocalPosM.X, Prop.LocalPosM.Y);
				if (Prop.LocalPosM.IsNearlyZero(1e-3) && !Prop.WorldPosM.IsNearlyZero(1e-3))
				{
					const double Dx = Prop.WorldPosM.X - OriginM.X;
					const double Dy = Prop.WorldPosM.Y - OriginM.Y;
					PropLocalXY = FVector2D(Dx * C + Dy * S, -Dx * S + Dy * C);
				}
				const double RadialDist = FVector2D::Distance(CandXY, PropLocalXY) - 0.65;
				MinClear = FMath::Min(MinClear, RadialDist);
				if (Prop.LocalBoundsM.IsValid)
				{
					const double BoxDx = FMath::Max3(0.0, Prop.LocalBoundsM.Min.X - CandXY.X, CandXY.X - Prop.LocalBoundsM.Max.X);
					const double BoxDy = FMath::Max3(0.0, Prop.LocalBoundsM.Min.Y - CandXY.Y, CandXY.Y - Prop.LocalBoundsM.Max.Y);
					const double BoxDist = FMath::Sqrt(BoxDx * BoxDx + BoxDy * BoxDy) - 0.35;
					MinClear = FMath::Min(MinClear, BoxDist);
				}
			}
			for (const FSpaceCityInteriorWall& Wall : BestBldg->InteriorWalls)
			{
				if (Wall.FloorIndex != BestRoom->FloorIndex)
				{
					continue;
				}
				const double HalfT = FMath::Max(Wall.ThicknessM * 0.5, 0.09);
				double WallDist = 10.0;
				if (Wall.Axis.Equals(TEXT("X"), ESearchCase::IgnoreCase))
				{
					const double Dx = FMath::Abs(CandXY.X - Wall.FixedCoordM);
					const double Dy = FMath::Max3(0.0, Wall.SpanMinM - CandXY.Y, CandXY.Y - Wall.SpanMaxM);
					WallDist = FMath::Sqrt(Dx * Dx + Dy * Dy) - HalfT - 0.35;
				}
				else
				{
					const double Dy = FMath::Abs(CandXY.Y - Wall.FixedCoordM);
					const double Dx = FMath::Max3(0.0, Wall.SpanMinM - CandXY.X, CandXY.X - Wall.SpanMaxM);
					WallDist = FMath::Sqrt(Dx * Dx + Dy * Dy) - HalfT - 0.35;
				}
				MinClear = FMath::Min(MinClear, WallDist);
			}
			for (const FSpaceCityInteriorArchDetail& Det : BestBldg->ArchDetails)
			{
				if (Det.FloorIndex != BestRoom->FloorIndex)
				{
					continue;
				}
				if (Det.Kind.Equals(TEXT("floor_rug"), ESearchCase::IgnoreCase)
					|| Det.Kind.Equals(TEXT("tile_zone_inlay"), ESearchCase::IgnoreCase)
					|| Det.SizeM.Z <= 0.14
					|| Det.LocalCenterM.Z > FloorZM + 1.85)
				{
					continue;
				}
				const double HalfX = FMath::Max(Det.SizeM.X * 0.5, 0.15);
				const double HalfY = FMath::Max(Det.SizeM.Y * 0.5, 0.15);
				const double Dx = FMath::Max(0.0, FMath::Abs(CandXY.X - Det.LocalCenterM.X) - HalfX);
				const double Dy = FMath::Max(0.0, FMath::Abs(CandXY.Y - Det.LocalCenterM.Y) - HalfY);
				MinClear = FMath::Min(MinClear, FMath::Sqrt(Dx * Dx + Dy * Dy) - 0.35);
			}
			return MinClear;
		};

		// NEXT shells can contain columns and fountain rims that are part
		// of the building mesh. The furniture list cannot see those solids.
		const UWorld* RoomWorld = Site->SiteName() == TEXT("meridian_next_v2") ? Site->GetWorld() : nullptr;
		FCollisionQueryParams RoomQuery(SCENE_QUERY_STAT(AutoQAMeridianRoom), false);
		if (RoomWorld && RoomWorld->GetFirstPlayerController())
		{
			RoomQuery.AddIgnoredActor(RoomWorld->GetFirstPlayerController()->GetPawn());
		}
		FVector2D BestXY = IdealXY;
		double BestScore = -1.0e9;
		constexpr int32 GridN = 9;
		for (int32 Ix = 0; Ix < GridN; ++Ix)
		{
			const double U = static_cast<double>(Ix) / static_cast<double>(GridN - 1);
			const double Cx = FMath::Lerp(MinX, MaxX, U);
			for (int32 Iy = 0; Iy < GridN; ++Iy)
			{
				const double V = static_cast<double>(Iy) / static_cast<double>(GridN - 1);
				const double Cy = FMath::Lerp(MinY, MaxY, V);
				const FVector2D CandXY(Cx, Cy);
				const double ClearM = ComputeClearanceM(CandXY);
				// Prioritize clean open floor (>= 1.25 m clear of all furniture/cushions/walls),
				// then prefer the ideal wide-view vantage framing the furnished room.
				const double DistToIdeal = FVector2D::Distance(CandXY, IdealXY);
				const double CandScore = FMath::Min(ClearM, 1.35) * 100.0 - DistToIdeal * 3.0;
				if (CandScore > BestScore)
				{
					if (RoomWorld)
					{
						// Allow 16 cm beyond the 34 cm capsule for the shoulder and
						// a first step. Keep the original floor height and foot probe.
						const FVector Centre = Site->ToWorld(OriginM +
							FVector(Cx*C - Cy*S, Cx*S + Cy*C, FloorZM + 1.));
						if (RoomWorld->OverlapBlockingTestByChannel(Centre, Site->GetActorQuat(),
							ECC_Pawn, FCollisionShape::MakeCapsule(50.f, 88.f), RoomQuery))
						{
							continue;
						}
					}
					BestScore = CandScore;
					BestXY = CandXY;
				}
			}
		}

		if (RoomWorld && BestScore == -1.0e9)
		{
			UE_LOG(LogAutoQA, Error, TEXT("[auto-qa] No standing room in %s"), *BestBldg->BuildingId);
			return false;
		}
		const FVector RoomFloorLocal(BestXY.X, BestXY.Y, FloorZM + 0.08);
		FVector2D LocalLookXY(RoomCenterLocal.X - BestXY.X, RoomCenterLocal.Y - BestXY.Y);
		if (LocalLookXY.SizeSquared() < 0.25)
		{
			LocalLookXY = FVector2D(1.0, 0.0);
		}
		else
		{
			LocalLookXY.Normalize();
		}
		const FVector SitePosM(
			OriginM.X + RoomFloorLocal.X * C - RoomFloorLocal.Y * S,
			OriginM.Y + RoomFloorLocal.X * S + RoomFloorLocal.Y * C,
			OriginM.Z + RoomFloorLocal.Z);
		const FVector SiteFwdM(
			LocalLookXY.X * C - LocalLookXY.Y * S,
			LocalLookXY.X * S + LocalLookXY.Y * C,
			0.0);

		OutFloorCm = Site->ToWorld(SitePosM);
		OutFacingCm = Site->ToWorldDirection(SiteFwdM);
		OutRoomDesc = FString::Printf(TEXT("bldg=%s arch=%s room=%s props=%d clear=%.2fm"),
			*BestBldg->BuildingId, *BestBldg->Archetype, *BestRoom->Role, BestBldg->Props.Num(),
			ComputeClearanceM(BestXY));
		return true;
	}
}

void ASpaceGameMode::InitAutoQAObserver()
{
	if (!SpaceAutoQADetail::GAutoQA.bObserverAttached && GLog)
	{
		SpaceAutoQADetail::GAutoQA.ResetRunState();
		GLog->AddOutputDevice(&SpaceAutoQADetail::GAutoQA.LogObserver);
		SpaceAutoQADetail::GAutoQA.bObserverAttached = true;
		SpaceAutoQADetail::GAutoQA.TotalRunStartSec = FPlatformTime::Seconds();
		UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] early GLog hygiene observer attached"));
	}
}

void ASpaceGameMode::ShutdownAutoQAObserver()
{
	if (SpaceAutoQADetail::GAutoQA.BeforeQuarterSun.IsSet())
	{
		SunPlanetM = SpaceAutoQADetail::GAutoQA.BeforeQuarterSun.GetValue();
		SpaceAutoQADetail::GAutoQA.BeforeQuarterSun.Reset();
	}
	SpaceReview::Finish();
	if (SpaceAutoQADetail::GAutoQA.bObserverAttached && GLog)
	{
		GLog->RemoveOutputDevice(&SpaceAutoQADetail::GAutoQA.LogObserver);
		SpaceAutoQADetail::GAutoQA.bObserverAttached = false;
	}
}

void ASpaceGameMode::TickAutoQA(const float DeltaSeconds)
{
	using namespace SpaceAutoQADetail;

	UWorld* World = GetWorld();
	if (!World || !Walker || !Ship || !Camera)
	{
		return;
	}
	if (!GAutoQA.bObserverAttached)
	{
		InitAutoQAObserver();
	}

	// Build filtered execution plan once.
	if (!GAutoQA.bPlanBuilt)
	{
		GAutoQA.bPlanBuilt = true;
		FString SuiteArg;
		FParse::Value(FCommandLine::Get(), TEXT("-AutoQASuite="), SuiteArg, false);
		SuiteArg.TrimStartAndEndInline();
		if (SuiteArg.IsEmpty())
		{
			SuiteArg = TEXT("all");
		}
		GAutoQA.SuiteFilter = SuiteArg.ToLower();

		int32 OnlyStage = -1;
		FParse::Value(FCommandLine::Get(), TEXT("-AutoQAStage="), OnlyStage);

		TArray<FString> AllowedSuites;
		if (GAutoQA.SuiteFilter != TEXT("all"))
		{
			GAutoQA.SuiteFilter.ParseIntoArray(AllowedSuites, TEXT(","), true);
			for (FString& S : AllowedSuites)
			{
				S.TrimStartAndEndInline();
			}
		}

		constexpr int32 TotalCanonical = UE_ARRAY_COUNT(GStages);
		// A focused plan amortizes the initial world load. Respect caller order
		// for visits sharing a passenger, a stamp or an inventory item. Reject
		// unknown or duplicate IDs before starting the first view.
		FString Plan;
		const bool bPlan=FParse::Value(FCommandLine::Get(),TEXT("-AutoQAPlan="),Plan);
		if (bPlan)
		{
			TArray<FString> Parts;
			Plan.ParseIntoArray(Parts,TEXT("+"),false);
			for (const FString& Part : Parts)
			{
				int32 Index=INDEX_NONE;
				const int32 Requested=FCString::Atoi(*Part);
				if (OnlyStage<1 && Requested>0 && Part==FString::FromInt(Requested))
				{
					for (int32 i=0; i<TotalCanonical; ++i)
					{
						if (GStages[i].Id==Requested) { Index=i; break; }
					}
				}
				if (Index==INDEX_NONE || GAutoQA.StageIndices.Contains(Index))
				{
					UE_LOG(LogAutoQA,Warning,TEXT("[auto-qa] invalid, conflicting or repeated plan ID '%s'"),*Part);
					GAutoQA.StageIndices.Reset();
					break;
				}
				GAutoQA.StageIndices.Add(Index);
			}
		}
		for (int32 i = 0; !bPlan && i < TotalCanonical; ++i)
		{
			if (OnlyStage >= 1)
			{
				if (GStages[i].Id == OnlyStage)
				{
					GAutoQA.StageIndices.Add(i);
				}
				continue;
			}
			if ((AllowedSuites.IsEmpty() && GStages[i].Id <= 34) || AllowedSuites.Contains(FString(GStages[i].Suite).ToLower()))
			{
				GAutoQA.StageIndices.Add(i);
			}
		}

		if (GAutoQA.StageIndices.IsEmpty())
		{
			UE_LOG(LogAutoQA, Warning, TEXT("[auto-qa] no stages matched suite='%s' stage=%d — exiting"), *GAutoQA.SuiteFilter, OnlyStage);
			ShutdownAutoQAObserver();
			bAutoQA = false;
			FPlatformMisc::RequestExitWithStatus(true, 1);
			return;
		}
		UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] initialized suite='%s' with %d stages, shotDir='%s'"),
			*GAutoQA.SuiteFilter, GAutoQA.StageIndices.Num(), *ShotDir);
	}

	if (GAutoQA.PlanCursor == 0 && GAutoQA.SubStage == 0 && !StandingReady(DeltaSeconds, TEXT("auto-qa")))
	{
		return;
	}

	if (!GAutoQA.bCapturedStartupHygiene)
	{
		GAutoQA.StartupHygiene = GAutoQA.LogObserver.SnapshotTotal();
		GAutoQA.bCapturedStartupHygiene = true;
		UE_LOG(LogAutoQA, Display,
			TEXT("[auto-qa] STARTUP_HYGIENE: vsm=%d nanite_mat=%d missing_blocks=%d legacy_surf=%d missing_pkg=%d ensures=%d errors=%d tick_cycles=%d"),
			GAutoQA.StartupHygiene.VsmWarnings, GAutoQA.StartupHygiene.InvalidNaniteMaterials,
			GAutoQA.StartupHygiene.MissingBlocks, GAutoQA.StartupHygiene.LegacySurfaces,
			GAutoQA.StartupHygiene.MissingPackages, GAutoQA.StartupHygiene.EnsureErrors,
			GAutoQA.StartupHygiene.LogErrors, GAutoQA.StartupHygiene.TickCycles);
	}

	if (GAutoQA.PlanCursor >= GAutoQA.StageIndices.Num())
	{
		return;
	}

	APlayerController* Player = World->GetFirstPlayerController();
	const int32 CanonicalIdx = GAutoQA.StageIndices[GAutoQA.PlanCursor];
	// (With -CarryDay the yard is not set up for the lens: three minutes of whatever goes on between dock and shops.)
	const FAutoQAStageSpec Spec = [&] { FAutoQAStageSpec Each = GStages[CanonicalIdx]; if ((Each.Id == 824 || Each.Id == 784) && FSpaceCarryTake::Day()) { Each.SettleSec = 12.; Each.MeasureSec = 180.; FParse::Value(FCommandLine::Get(), TEXT("DaySeconds="), Each.MeasureSec); } if (Each.Id == 803 && (FSpaceBodyTake::Close() || FSpaceBodyTake::Row())) { Each.MeasureSec = 48.; } if (Each.Id == 803 && FSpaceBodyTake::Faces()) { Each.MeasureSec = 80.; FParse::Value(FCommandLine::Get(), TEXT("FaceSeconds="), Each.MeasureSec); } if ((Each.Id == 890 || Each.Id == 893) && FParse::Param(FCommandLine::Get(), TEXT("PlanetTour"))) { Each.MeasureSec = 900.; } if (Each.Id == 3 && WalkAcross().Num() == 3) { Each.MeasureSec = 20.; } if (Each.Id == 886 || Each.Id == 887) { FParse::Value(FCommandLine::Get(), TEXT("PlanetFastMeasure="), Each.MeasureSec); } FParse::Value(FCommandLine::Get(), TEXT("QAStageSettle="), Each.SettleSec); FParse::Value(FCommandLine::Get(), TEXT("QAStageMeasure="), Each.MeasureSec); return Each; }();
	const FTransitTrip* TransitTrip = TripFor(Spec.Id);

	// Helper lambdas for resolving sites, bodies, and clean camera/walker setup.
	auto FindSiteByMatch = [this](const TCHAR* Needle) -> ASpaceSite*
	{
		const FString Key = FString(Needle).ToLower();
		TArray<ASpaceSite*> All = {Outpost.Get(), City.Get(), Station.Get(), Anchorage.Get(), Base.Get(), Claim.Get()};
		for (const TObjectPtr<ASpaceSite>& Extra : HelionExtraSites)
		{
			if (Extra) { All.Add(Extra.Get()); }
		}
		for (const TObjectPtr<ASpaceSite>& Streamed : ArdenStreamedActors)
		{
			if (Streamed) { All.Add(Streamed.Get()); }
		}
		for (ASpaceSite* S : All)
		{
			if (!IsValid(S))
			{
				continue;
			}
			if (S->SiteName().ToLower().Contains(Key) || S->GetSiteTitle().ToLower().Contains(Key))
			{
				return S;
			}
		}
		return nullptr;
	};

	auto CameraSite = [this, &FindSiteByMatch](APlanetActor* Host, const TCHAR* Asset) -> ASpaceSite*
	{
		ASpaceSite* Subject = FindSiteByMatch(Asset);
		// Kharis waystations appear on demand. Use the normal manifest
		// position and spawn path even when starting directly at #365 or #373.
		if (Host && !Subject)
		{
			for (const auto& Entry : ArdenManifestSites)
			{
				if (Entry.AssetId != Asset) { continue; }
				StreamArdenSites(Host->FromPlanetM(Entry.GroundDir * (Host->Terrain().radiusM() + Entry.HeightM)));
				Subject = Entry.Actor.Get();
				break;
			}
		}
		return Subject;
	};

	auto BodyForSite = [this](const ASpaceSite* Site) -> APlanetActor*
	{
		if (!Site)
		{
			return Planet.Get();
		}
		const int32 PlaceIdx = Site->PlaceIndex();
		if (PlaceIdx >= 0 && PlaceIdx < System.Num())
		{
			const int32 GroundIdx = System.Place(PlaceIdx).Ground;
			if (GroundIdx >= 0)
			{
				if (APlanetActor* Found = LandableWorlds.FindRef(GroundIdx))
				{
					return Found;
				}
			}
		}
		return Planet.Get();
	};

	auto UnseatIfPiloting = [this]()
	{
		if (Ship && Ship->HasPilot())
		{
			Ship->SetThirdPersonCamera(false);
			Ship->UnseatPilot();
		}
		if (Ship)
		{
			Ship->Script = ASpaceShip::FCommands();
		}
		if (Walker)
		{
			Walker->Script = ASpaceCharacter::FCommands();
		}
	};

	auto SetCameraLook = [this, Player](const FVector& CamPosCm, const FVector& LookAtCm, const FVector& UpDir, const float FovDeg)
	{
		const FVector Fwd = (LookAtCm - CamPosCm).GetSafeNormal();
		Camera->SetActorLocationAndRotation(CamPosCm, FRotationMatrix::MakeFromXZ(Fwd, UpDir.GetSafeNormal()).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(FovDeg);
		bAutoQACameraActive = true;
		if (Player)
		{
			Player->SetViewTarget(Camera);
		}
		UpdateSiteVisibility(CamPosCm, true);
	};

	// The fixed cameras of the natural planets (SpacePlanetViews.h): the take says where, the sun follows it.
	auto PlanetView = [&](const double Time, const double Dt)
	{
		APlanetActor* Land = GAutoQA.ActiveBody.Get();
		if (!Land) { return; }
		FSpacePlanetTake::FShot Shot;
		GAutoQA.PlanetTake.Step(*Land, ShotDir, Time, Dt, Shot);
		if (!GAutoQA.BeforeQuarterSun.IsSet()) { GAutoQA.BeforeQuarterSun = SunPlanetM; }
		SunPlanetM = PlanetUnreal::ToPlanetPosition(Shot.Eye) + Shot.ToSun * planet::length(GAutoQA.BeforeQuarterSun.GetValue());
		SetCameraLook(Shot.Eye, Shot.Look, Shot.Up, Shot.Fov);
		static const bool bShipSeat = FString(FCommandLine::Get()).Contains(TEXT("-PlanetWorld=nightseat"));
		static const bool bShipInSky = bShipSeat || FString(FCommandLine::Get()).Contains(TEXT("-PlanetWorld=ship")) || FString(FCommandLine::Get()).Contains(TEXT("-PlanetWorld=nightship"));
		if (bShipInSky && Ship)
		{
			// Hung in the air at three lengths, seen a little from below, for judging the light on a hull.
			FVector Middle, Half;
			Ship->GetActorBounds(true, Middle, Half);
			const FVector Aim = (Shot.Look - Shot.Eye).GetSafeNormal(), Level = Land->UpAt(Shot.Eye), Side = FVector::CrossProduct(Level, Aim).GetSafeNormal();
			const double Away = FMath::Clamp(Half.GetMax() * 3., 3000., 12000.);
			Ship->SetThirdPersonCamera(!bShipSeat); // (the light of the ground reaches her only while she is seen from outside)
			Ship->PlaceInFlight(Land, Shot.Eye + Aim * Away + Level * (Away * .16), (Side * -.86 - Aim * .5).GetSafeNormal(), Level);
			if (bShipSeat)
			{
				Ship->PlaceInFlight(Land, Shot.Eye, Aim, FVector::VectorPlaneProject(Level, Aim).GetSafeNormal()); // (nose down, so that the world is in the window)
				const FVector Seat = Ship->FromShipM(Ship->CockpitEyeLocalM());
				SetCameraLook(Seat, Seat + (Ship->GetActorForwardVector() - Ship->GetActorUpVector() * .14) * 10000., Ship->GetActorUpVector(), Shot.Fov);
			}
			if (Dt > 0. && Time < 1.) { Ship->SnapParts(0., 0.); }
		}
		// Under test the grass grows only for a lens that is handed to it; without this every view is bare.
		if (!Camera) { return; }
		if (!GAutoQA.PlanetTake.bLens)
		{
			FIntPoint Pixels(0, 0);
			if (Player) { Player->GetViewportSize(Pixels.X, Pixels.Y); }
			Land->SetGrassSurvey(Camera->GetActorTransform(), Shot.Fov, Pixels, false);
			GAutoQA.PlanetTake.bLens = true;
		}
		Land->MoveGrassSurvey(Camera->GetActorTransform(), Shot.Fov);
	};

	// Begin a kilometre above the meadows and descend past both foliage
	// transitions. The route ends above the fixed #344 patch. Keep the last
	// seconds stationary so the ordinary streaming system can settle again.
	auto MeadowPass = [&](double Time, int32 ClipFrame)
	{
		auto* Land=GAutoQA.ActiveBody.Get();
		if (!Land || !Camera) { GAutoQA.bActionOk=false; return; }
		const auto& Ground=Land->Terrain();
		const double R=Ground.radiusM();
		const auto Origin=planet::kArdenValley;
		const auto E=planet::normalized(planet::cross(planet::Vec3d(0.,0.,1.),Origin));
		const auto N=planet::cross(Origin,E);
		const auto Course=planet::normalized(E*1483.+N*4565.);
		const auto Finish=Origin*R+E*8400.-N*2100.;
		const auto Target=Ground.sampleAt(planet::normalized(Finish));
		const double Floor=FMath::Max(Target.heightM,Target.waterHeightM);
		const double Left=1.-FMath::Clamp(Time/29.,0.,1.);
		const auto Radial=planet::normalized(Finish-Course*(1080.*FMath::Pow(Left,2.18)));
		const auto Foot=Ground.sampleAt(Radial);
		const double Surface=FMath::Max(Foot.heightM,Foot.waterHeightM);
		const double Rise=993.5*FMath::Pow(Left,2.6);
		// Smoothly keep the trajectory above any high ground. Do not feed
		// small surface roughness directly into camera motion.
		const double D=Floor+Rise-Surface;
		const double Height=6.5+.5*(D+FMath::Sqrt(D*D+4.));
		const double Pitch=8.5+27.*FMath::SmoothStep(.04,.79,Left);
		const auto At=Radial*(R+Surface+Height);
		const FVector Pos=Land->FromPlanetM(At);
		const FVector Up=PlanetUnreal::Direction(Radial);
		const FVector Forward=FVector::VectorPlaneProject(PlanetUnreal::Direction(Course),Up).GetSafeNormal();
		const FVector Aim=Forward-Up*FMath::Tan(FMath::DegreesToRadians(Pitch));
		SetCameraLook(Pos,Pos+100000.*Aim,Up,88.f);
		Land->MoveGrassSurvey(Camera->GetActorTransform(),88.f);
		GAutoQA.LowestPass=Height;
		GAutoQA.bActionOk &= !Pos.ContainsNaN() && Height>6.;
		if (ClipFrame!=INDEX_NONE)
		{
			const auto F=PlanetUnreal::ToPlanetPosition(Camera->GetActorForwardVector()*100.);
			const auto U=PlanetUnreal::ToPlanetPosition(Camera->GetActorUpVector()*100.);
			UE_LOG(LogAutoQA,Display,TEXT("[meadow-film] frame=%d t=%.6f at=%.5f,%.5f,%.5f forward=%.9f,%.9f,%.9f up=%.9f,%.9f,%.9f fov=88.0 height=%.3f"),
				ClipFrame,Time,At.x,At.y,At.z,F.x,F.y,F.z,U.x,U.y,U.z,Height);
		}
	};

	// A matched flight across the old 500 km switch plus broad daylight,
	// night and dawn views. All use the normal world selection, lighting
	// and streaming path. Measure the selected surface throughout the pass.
	auto SurveyGlobe = [&](double Time, bool bStart)
	{
		struct FTrack { int32 Place; double Range; double Phase; double Incline; double Drift; float Lens; };
		const FTrack Passes[]={
			{FSpaceSystem::Kharis,0.,.57,.17,.007,96.f},
			{FSpaceSystem::Kharis,2.13,.68,.35,.006,70.f},
			{FSpaceSystem::Kharis,1.84,-.39,-.57,.009,78.f},
			{FSpaceSystem::Pelagos,2.42,.48,-.21,-.007,65.f},
			{FSpaceSystem::Vesper,2.03,.34,.25,.01,75.f},
			{FSpaceSystem::Hale,2.21,.11,-.74,.012,75.f},
			{FSpaceSystem::Cinder,2.27,-.055,.72,.009,71.f},
			{FSpaceSystem::Home,1.73,-.32,.17,.004,79.f}
		};
		const auto& Pass=Passes[Spec.Id-336];
		auto* Earth=Pass.Place==FSpaceSystem::Home ? Planet.Get() : LandableWorlds.FindRef(Pass.Place).Get();
		if (!Earth) { GAutoQA.bStageSkipped=true; return; }
		const double Radius=Earth->Terrain().radiusM();
		const double Alt=Spec.Id==336 ? 551200.-12800.*Time : Pass.Range*Radius;
		const auto Sunward=planet::normalized(Earth->ToPlanetM(PlanetUnreal::Position(SunPlanetM)));
		const auto East=planet::normalized(planet::cross(planet::Vec3d(0.,0.,1.),Sunward));
		const auto North=planet::cross(Sunward,East);
		const double Angle=Pass.Incline+Pass.Drift*Time;
		const auto Pole=North*FMath::Cos(Angle)-East*FMath::Sin(Angle);
		const auto Side=East*FMath::Cos(Angle)+North*FMath::Sin(Angle);
		const auto Axis=Sunward*Pass.Phase+Side*FMath::Sqrt(1.-Pass.Phase*Pass.Phase);
		const FVector Eye=Earth->FromPlanetM(Axis*(Radius+Alt));
		const FVector Up=PlanetUnreal::Direction(Pole);
		const FVector Center=Earth->GetActorLocation();
		if (bStart)
		{
			GAutoQA.ActiveBody=Earth;
			GAutoQA.bActionOk=true;
			GAutoQA.LowestPass=1.e9;
			GAutoQA.ActiveNote=FString::Printf(TEXT("%s, start %.1f km, phase %.3f"),
				*System.Place(Pass.Place).Name,Alt*.001,Pass.Phase);
			SetCameraLook(Eye,Center,Up,Pass.Lens);
			if (AHUD* Overlay=Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy=Overlay;
				Overlay->bShowHUD=false;
			}
			return;
		}
		Camera->SetActorLocationAndRotation(Eye,FRotationMatrix::MakeFromXZ(Center-Eye,Up).Rotator());
		GAutoQA.LowestPass=FMath::Min(GAutoQA.LowestPass,Alt);
		GAutoQA.bActionOk &= !Eye.ContainsNaN() && Earth==AtmosphereBody.Get() && !Earth->IsHidden()
			&& Earth->NumChunks()>0 && FMath::Abs(planet::length(Earth->ToPlanetM(Eye))-Radius-Alt)<.035;
	};

	// Use the pressure coordinates from the game, including the drift of
	// the storm centre during the recording. Rebuild the view from the
	// planet-local basis after each world-origin shift.
	auto Aerial = [&](double Time, bool bStart)
	{
		const auto Air = Planet->Climate();
		const auto SunDir = planet::normalized(SunPlanetM);
		const auto PoleDir = planet::Vec3d(0.,0.,1.);
		const auto East = planet::normalized(planet::cross(PoleDir,SunDir));
		const auto Field = planet::weatherFrame(Air,World->GetTimeSeconds());
		const double C = FMath::Cos(Field.turn), S = FMath::Sin(Field.turn);
		const auto Low = Air.lowCentre;
		const planet::Vec3d Centre(Low.x*C-Low.y*S,Low.x*S+Low.y*C,Low.z);
		if (planet::length(Centre)<.9 || Air.radiusM<=0.)
		{
			GAutoQA.bStageSkipped = true;
			return;
		}
		auto Across = planet::cross(Centre,SunDir);
		if (planet::length(Across)<.001) { Across = planet::cross(Centre, PoleDir); }
		Across = planet::normalized(Across);
		const auto Light = planet::cross(Across,Centre);
		const double R = Air.radiusM;
		const double T = Time - 3.;
		auto Surface = Centre;
		auto Along = Across;
		double Vertical = 0.;
		double Alt = Air.cloudFloorM;
		float Lens = 65.f;
		switch (Spec.Id)
		{
		case 252: // Rise out of the clear centre beneath the near wall.
			Surface = planet::normalized(Centre+(Across*(4010.+198.*T)-Light*2280.)*(1./R));
			Along = planet::normalized(Across-Light*.48);
			Alt += 1650.+82.*T;
			Vertical = .129;
			Lens = 58.f;
			break;
		case 253: // Cross the wall in sunlight. The eye is to the left.
			Surface = planet::normalized(Centre+(Light*14000.-Across*(11950.-253.*T))*(1./R));
			Along = planet::normalized(Across-Light*.48);
			Alt += 4790.-67.*T;
			Vertical = -.241;
			Lens = 67.f;
			break;
		case 254: // Look upwind through the retreating outer bands.
			Surface = planet::normalized(Centre+(Across*53900.+Light*(29200.-318.*T))*(1./R));
			Along = planet::normalized(Across*(-.49)-Light);
			Alt += 5880.-32.*T;
			Vertical = -.331;
			Lens = 55.f;
			break;
		default: // A dawn pass across the limb, above the weather.
			Surface = planet::normalized(East+SunDir*(.023 + T*1380./R));
			Along = planet::normalized(SunDir+planet::cross(East,SunDir)*.46);
			Alt = 117000.;
			Vertical = -.817;
			Lens = 83.f;
			break;
		}
		const FVector Eye = Planet->FromPlanetM(Surface*(R+Alt));
		const FVector Up = PlanetUnreal::Direction(Surface);
		const FVector Ahead = FVector::VectorPlaneProject(PlanetUnreal::Direction(Along),Up).GetSafeNormal()+Up*Vertical;
		if (bStart)
		{
			SetCameraLook(Eye, Eye+Ahead*110000., Up, Lens);
			if (AHUD* Overlay = Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = FString::Printf(TEXT("Arden atmosphere %.0fm, lens %.0f, floor %.0fm"),
				Alt,Lens,Air.cloudFloorM);
			GAutoQA.bActionOk = true;
		}
		else
		{
			Camera->SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Ahead,Up).Rotator());
			GAutoQA.bActionOk &= !Eye.ContainsNaN() && !Ahead.ContainsNaN() && Ahead.SizeSquared()>.91;
		}
	};

	// Run a continuous pass over surveyed terrain. Plot the path once in
	// metres relative to Kharis. A world-origin shift must not move the track.
	auto DesertPass = [&](double Time, bool bStart)
	{
		APlanetActor* Body = LandableWorlds.FindRef(FSpaceSystem::Kharis);
		if (!Body) { GAutoQA.bStageSkipped = true; return; }
		const bool bOverTown = Spec.Id == 272;
		const bool bErg = Spec.Id == 273;
		const bool bOrbit = Spec.Id == 275;
		const double Radius = Body->Terrain().radiusM();
		if (bStart)
		{
			GAutoQA.ActiveBody = Body;
			GAutoQA.bActionOk = true;
			GAutoQA.LowestPass = 1.e7;
			if (bOverTown)
			{
				auto* Town = FindSiteByMatch(TEXT("mos_karran"));
				if (!Town) { GAutoQA.bStageSkipped = true; return; }
				Town->SetShown(true);
				const auto Origin = Body->ToPlanetM(Town->ToWorld(FVector::ZeroVector));
				const auto Line = Body->ToPlanetM(Town->ToWorld(FVector(330.,158.,0.)));
				GAutoQA.DuneAnchor = planet::normalized(Origin);
				GAutoQA.DuneAxis = planet::normalized(Line - Origin);
				GAutoQA.DuneLevel = planet::length(Origin)-Radius;
				GAutoQA.ActiveNote = TEXT("Mos Karris south approach");
			}
			else
			{
				const auto Target = bErg ? planet::ERuntimeBiomeId::Kharis_ErgDunes :
					bOrbit ? planet::ERuntimeBiomeId::Kharis_RiftCanyons : planet::ERuntimeBiomeId::Kharis_BadlandsMesas;
				if (!FindSunlitBiomeSpot(Body,SunPlanetM,Target,false,false,0xFCCDull+Spec.Id,
					GAutoQA.DuneAnchor,GAutoQA.DuneAxis,GAutoQA.ActiveNote))
				{
					GAutoQA.bStageSkipped = true;
					return;
				}
				GAutoQA.DuneLevel = Body->Terrain().heightAt(GAutoQA.DuneAnchor);
			}
		}
		const double T = Time - 3.7;
		const double Track = bOrbit ? 1780.*T : bOverTown ? -995.+121.*T : (bErg ? 149. : 178.)*T;
		const double Side = bOrbit ? 267.*T : bOverTown ? 75.+27.*T : (bErg ? 42. : -19.)*T;
		const auto Axis = GAutoQA.DuneAxis;
		const auto Right = planet::normalized(planet::cross(GAutoQA.DuneAnchor, Axis));
		const auto Surface = planet::normalized(GAutoQA.DuneAnchor+(Axis*Track+Right*Side)*(1./Radius));
		const double Alt = bOrbit ? 141000.+T*1050. : GAutoQA.DuneLevel +
			(bOverTown ? 383.-49.*T : bErg ? 779.-112.*T : 1270.+123.*T);
		const double Clearance = Alt-Body->Terrain().heightAt(Surface);
		GAutoQA.LowestPass = FMath::Min(Clearance,GAutoQA.LowestPass);
		const FVector Eye = Body->FromPlanetM(Surface*(Radius+Alt));
		const FVector Up = PlanetUnreal::Direction(Surface);
		const double Pitch = bOrbit ? -.791 : bOverTown ? -.338 : bErg ? -.43+.038*T : -.47-.02*T;
		const FVector Aim = FVector::VectorPlaneProject(PlanetUnreal::Direction(Axis-Right*(.11+.023*T)),Up).GetSafeNormal()+Up*Pitch;
		const float Lens = bOverTown ? 58.f : bOrbit ? 81.f : bErg ? 70.f : 61.f;
		GAutoQA.bActionOk &= !Eye.ContainsNaN() && !Aim.ContainsNaN() && Clearance>40.;
		if (bStart)
		{
			SetCameraLook(Eye, Eye+Aim*112000., Up, Lens);
			if (AHUD* Overlay = Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
		}
		else
		{
			Camera->SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Aim,Up).Rotator());
		}
	};

	auto PlaceWalkerOnSiteFloor = [this, Player, &UnseatIfPiloting](ASpaceSite* Site, APlanetActor* Body, const FVector& FloorCm, const FVector& FacingCm, const bool bFirstPerson)
	{
		UnseatIfPiloting();
		if (Site)
		{
			Site->SetShown(true);
		}
		bAutoQACameraActive = false;
		Walker->SetFirstPerson(bFirstPerson);
		Walker->OrbitRad = 0.0;
		Walker->PlaceOnFloor(Body ? Body : Planet.Get(), FloorCm, FacingCm);
		Walker->Script = ASpaceCharacter::FCommands();
		if (Player)
		{
			Player->Possess(Walker);
			Player->SetViewTarget(Walker);
		}
		UpdateSiteVisibility(FloorCm, true);
	};

	auto PlaceWalkerOnBodyTerrain = [this, Player, &UnseatIfPiloting](APlanetActor* Body, const planet::Vec3d& Dir, const planet::Vec3d& LookFlat, const double PitchDeg)
	{
		UnseatIfPiloting();
		bAutoQACameraActive = false;
		APlanetActor* Target = Body ? Body : Planet.Get();
		Walker->SetFirstPerson(true);
		Walker->OrbitRad = 0.0;
		Walker->Place(Target, Dir, LookFlat);
		ASpaceCharacter::FCommands Cmd;
		Cmd.PitchRad = FMath::DegreesToRadians(PitchDeg);
		Walker->Script = Cmd;
		if (Player)
		{
			Player->Possess(Walker);
			Player->SetViewTarget(Walker);
		}
		UpdateSiteVisibility(Walker->GetActorLocation(), true);
	};

	// =========================================================================
	// SubStage 0: Scenario Setup
	// =========================================================================
	if (GAutoQA.SubStage == 0)
	{
		if (GAutoQA.BeforeQuarterSun.IsSet())
		{
			SunPlanetM = GAutoQA.BeforeQuarterSun.GetValue();
			GAutoQA.BeforeQuarterSun.Reset();
		}
		GAutoQA.Clock = 0.0;
		GAutoQA.FrameMsSamples.Reset();
		GAutoQA.SampleSec = 0.0;
		GAutoQA.PostSampleSec = 0.0;
		GAutoQA.SampleGameMs = 0.0;
		GAutoQA.SampleRenderMs = 0.0;
		GAutoQA.SampleGpuMs = 0.0;
		GAutoQA.SampleDraws = 0.0;
		GAutoQA.SampleTris = 0.0;
		GAutoQA.MotionSamples.Reset();
		GAutoQA.LogObserver.ResetStage();
		if (APlanetActor* Previous = GAutoQA.ActiveBody.Get()) { Previous->ClearGrassSurvey(); }
		GAutoQA.ActiveBody = Planet.Get();
		GAutoQA.Resident.Reset();
		GAutoQA.Pedestrians.Reset();
		GAutoQA.ApproachTime = 0.;
		GAutoQA.ActionStep = 0;
		GAutoQA.bActionOk = false;
		GAutoQA.PeakJaw = 0.0;
		GAutoQA.EyeErrorDeg.Reset();
		GAutoQA.Mouth = FMouthMeasurements{};
		GAutoQA.PeakHands = 0.;
		GAutoQA.Checkout = FCheckoutMeasurements{};
		GAutoQA.Service = FCounterMeasurements{};
		GAutoQA.PeakBrow = 0.;
		GAutoQA.PeakStrokeM = 0.0;
		GAutoQA.TouchdownSec = -1.0;
		GAutoQA.MinStep = 10000.0;
		GAutoQA.MaxStep = -10000.0;
		GAutoQA.ActiveNote.Reset();
		GAutoQA.bStageSkipped = false;
		bAutoQACameraActive = false;

		const planet::Vec3d Pole = FMath::Abs(OutpostDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
		const planet::Vec3d OutpostNorth = planet::cross(OutpostDir, planet::normalized(planet::cross(Pole, OutpostDir)));

		switch (Spec.Id)
		{
		case 860: case 861: case 862: case 863: case 864: case 865: case 866: case 867: case 868: case 869: case 870: case 871: case 872: case 873: case 874: case 875: case 876: case 877: case 878: case 879:
		case 880: case 881: case 882: case 883: case 884: case 885: case 886: case 887: case 888: case 889:
		case 890: case 891: case 892: case 893: case 894: case 895: case 896: case 897: case 898: case 899:
		{
			UnseatIfPiloting();
			const int32 World = FSpacePlanetTake::World(Spec.Id);
			APlanetActor* Land = World == FSpaceSystem::Home ? Planet.Get() : LandableWorlds.FindRef(World).Get();
			if (World == INDEX_NONE || !Land) { GAutoQA.bStageSkipped = true; break; }
			GAutoQA.ActiveBody = Land;
			GAutoQA.PlanetTake.Begin(Spec.Id);
			// Every built place of every world, by the name on its sign: where it stands and how high.
			static bool bSitesTold = false;
			if (!bSitesTold)
			{
				bSitesTold = true;
				const auto Tell = [this](const int32 Index, const APlanetActor* Body)
				{
					if (!Body) { return; }
					for (const auto& Site : Body->Terrain().sites())
					{
						FString Name = TEXT("-");
						double Near = 400.;
						for (TActorIterator<ASpaceSite> It(GetWorld()); It; ++It)
						{
							const planet::Vec3d At = Body->ToPlanetM(It->GetActorLocation());
							const double Apart = planet::length(At - Site.dir * (Body->Terrain().radiusM() + Site.heightM));
							if (Apart < Near) { Near = Apart; Name = It->SiteName(); }
						}
						UE_LOG(LogAutoQA, Display, TEXT("[planet-site] %d %.12f %.12f %.12f %.1f %.1f %.3f %d %.0f %s | %s"), Index, Site.dir.x, Site.dir.y, Site.dir.z,
							Site.radiusM, Site.blendM, Site.heightM, int32(Site.gradeMode), Body->Terrain().radiusM(), *System.Place(Index).Name, *Name);
					}
				};
				Tell(FSpaceSystem::Home, Planet.Get());
				for (const auto& Pair : LandableWorlds) { if (Pair.Key != FSpaceSystem::Home) { Tell(Pair.Key, Pair.Value.Get()); } }
			}
			PlanetView(0., 0.);
			if (AHUD* Overlay = Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD) { GAutoQA.HiddenForCanopy = Overlay; Overlay->bShowHUD = false; }
			break;
		}
		case 170:
		{
			// Probe the actual launch. Do not reposition either participant.
			ASpaceSite* Port = RequestedPort();
			GAutoQA.ActiveBody = BodyAt(Walker->GetActorLocation());
			GAutoQA.ActiveNote = Port ? Port->SiteName() : TEXT("No port selected");
			break;
		}
		// ---------------- Suite 1: motion_cam ----------------
		case 1: // 01_valehaven_pad_grounding
		{
			UnseatIfPiloting();
			if (Outpost && !Outpost->Pads().IsEmpty())
			{
				Outpost->SetShown(true);
				Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
				Ship->SetRamp(true, true);
			}
			const FVector StartCm = Ship->FromShipM(FVector(-14.5, 13.5, -1.5));
			const FVector LookCm = Ship->FromShipM(FVector(12.0, 2.0, 1.0));
			Walker->SetFirstPerson(true);
			Walker->Place(Planet,
				planet::normalized(PlanetUnreal::ToPlanetPosition(StartCm)),
				planet::normalized(PlanetUnreal::ToPlanetPosition((LookCm - StartCm).GetSafeNormal() * 100.0)));
			if (Player)
			{
				Player->Possess(Walker);
				Player->SetViewTarget(Walker);
			}
			UpdateSiteVisibility(Walker->GetActorLocation(), true);
			GAutoQA.ActiveNote = TEXT("Valehaven Pad 04 grounding + Wyvern ramp/board/unseat");
			break;
		}
		case 2: // 02_onfoot_1p_motion
		{
			UnseatIfPiloting();
			if (Outpost && !Outpost->Pads().IsEmpty())
			{
				Outpost->SetShown(true);
				Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
			}
			const FVector StartCm = Ship->FromShipM(FVector(-12.5, 11.5, -1.5));
			Walker->SetFirstPerson(true);
			Walker->Place(Planet,
				planet::normalized(PlanetUnreal::ToPlanetPosition(StartCm)),
				planet::normalized(PlanetUnreal::ToPlanetPosition(Ship->GetActorForwardVector() * 100.0)));
			if (Player)
			{
				Player->Possess(Walker);
				Player->SetViewTarget(Walker);
			}
			UpdateSiteVisibility(Walker->GetActorLocation(), true);
			GAutoQA.ActiveNote = TEXT("1P walk+sprint+strafe+yaw motion burst");
			break;
		}
		case 3: // 03_onfoot_3p_stutter
		{
			UnseatIfPiloting();
			if (Outpost && !Outpost->Pads().IsEmpty())
			{
				Outpost->SetShown(true);
				Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
			}
			// -PlanetWalkAt=lat,lon,heading: over open land at a walk, a townsperson beside, to see feet, gait and camera on bumpy ground. (Measured for
			// 20 s; give -StreamGraceSeconds= so that the land is there.)
			if (const TArray<double> Wild = WalkAcross(); Wild.Num() == 3 && Planet)
			{
				const double La = FMath::DegreesToRadians(Wild[0]), Lo = FMath::DegreesToRadians(Wild[1]);
				const planet::Vec3d Here(FMath::Cos(La) * FMath::Cos(Lo), FMath::Cos(La) * FMath::Sin(Lo), FMath::Sin(La));
				const planet::Vec3d East = planet::normalized(planet::cross(planet::Vec3d(0., 0., 1.), Here)), North = planet::cross(Here, East);
				const double Turn = FMath::DegreesToRadians(Wild[2]);
				const planet::Vec3d Ahead = North * FMath::Cos(Turn) + East * FMath::Sin(Turn), Side = planet::cross(Ahead, Here);
				Ship->Park(Planet, planet::normalized(Here * Planet->Terrain().radiusM() + Ahead * 38. - Side * 17.), Ahead); // (its gear on the same turf)
				Walker->Place(Planet, Here, Ahead);
				Walker->OrbitRad = 0.;
				Walker->SetFirstPerson(false);
				if (Player) { Player->Possess(Walker); Player->SetViewTarget(Walker); }
				TArray<FVector> Loop;
				const auto Foot = [&](const double On, const double Off)
				{
					const planet::Vec3d At = planet::normalized(Here * Planet->Terrain().radiusM() + Ahead * On + Side * Off);
					return Planet->FromPlanetM(At * (Planet->Terrain().radiusM() + planet::drawnGroundAt(Planet->Terrain(), At).heightM));
				};
				for (double On = 2.; On < 60.; On += .5) { Loop.Add(Foot(On, 1.7)); }
				for (double On = 60.; On > 2.; On -= .5) { Loop.Add(Foot(On, 4.)); }
				ASpaceNpc* Beside = GetWorld()->SpawnActor<ASpaceNpc>();
				Beside->Stand(TEXT("traveller"), 9360, Loop[0], (Loop[4] - Loop[0]).GetSafeNormal(), Walker->GetActorUpVector(), -1);
				Beside->Stroll(Loop, 0.);
				UpdateSiteVisibility(Walker->GetActorLocation(), true);
				GAutoQA.ActiveNote = TEXT("a walk over open land with somebody beside");
				break;
			}
			// Position near Wyvern wing & pad edge so 3P boom tests real collision/damping + sprint/turn smoothness!
			const FVector StartCm = Ship->FromShipM(FVector(-8.0, 11.5, -1.5));
			const FVector LookCm = Ship->FromShipM(FVector(16.0, 4.0, 1.0));
			Walker->Place(Planet,
				planet::normalized(PlanetUnreal::ToPlanetPosition(StartCm)),
				planet::normalized(PlanetUnreal::ToPlanetPosition((LookCm - StartCm).GetSafeNormal() * 100.0)));
			Walker->OrbitRad = 0.0;
			Walker->SetFirstPerson(false);
			if (Player)
			{
				Player->Possess(Walker);
				Player->SetViewTarget(Walker);
			}
			UpdateSiteVisibility(Walker->GetActorLocation(), true);
			GAutoQA.ActiveNote = TEXT("3P sprint+strafe+yaw near wing/pad stutter recorder");
			break;
		}
		case 4: // 04_valehaven_grass_cutoff
		{
			UnseatIfPiloting();
			if (Outpost)
			{
				Outpost->SetShown(true);
				// Elevated edge-on camera right at Valehaven North Pad NW corner (close enough for grass_near 26m stream!)
				const FVector CamCm = Outpost->ToWorld(FVector(-94.0, 58.0, 7.5));
				const FVector LookCm = Outpost->ToWorld(FVector(-62.0, 38.0, 0.5));
				SetCameraLook(CamCm, LookCm, Outpost->GetActorUpVector(), 68.f);
				GAutoQA.ActiveNote = TEXT("Valehaven North Pad & town edge grass perimeter cutoff probe");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: Outpost null");
			}
			break;
		}
		case 59:
		case 60:
		case 67:
		case 720:
		case 721:
		case 722: case 723: case 724: case 725:
		case 5: // 05_ship_interior_cockpit
		{
			UnseatIfPiloting();
			if (Outpost && !Outpost->Pads().IsEmpty())
			{
				Outpost->SetShown(true);
				Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
				Ship->SetRamp(true, true);
			}
			// Seat pilot in 1P cockpit with clear canopy overlooking Valehaven pad & town.
			Walker->StandAt(Ship->FromShipM(Ship->StandBySeatM() + FVector(0.0, 0.0, 1.0)));
			Walker->bGroundFound = true;
			Ship->SeatPilot(Walker);
			Ship->SetThirdPersonCamera(false);
			Ship->Script = ASpaceShip::FCommands();
			if (Player)
			{
				Player->Possess(Ship);
				Player->SetViewTarget(Ship);
			}
			UpdateSiteVisibility(Ship->GetActorLocation(), true);
			GAutoQA.ActiveNote = TEXT("Wyvern 1P cockpit + clear canopy on Valehaven pad");
			if (Spec.Id == 60)
			{
				Ship->SetPowerTriangle(2, 2, 2);
				GAutoQA.ActiveNote = TEXT("Divert power to engines on the port display");
			}
			if (Spec.Id >= 722 && Spec.Id <= 725)
			{
				Ship->ShowMap(Spec.Id-722);
				GAutoQA.ActiveNote = TEXT("The navigation map from the pilot's seat");
				GAutoQA.bStageSkipped = !Ship->IsMapOpen();
			}
			if (Spec.Id == 721)
			{
				// From beside the port console, level with the pilot's shoulder.
				Ship->SetThirdPersonCamera(true);
				SetCameraLook(Ship->FromShipM(FVector(7.25, -.92, 1.42)), Ship->FromShipM(FVector(6.80, .0, 1.02)),
					Ship->GetActorUpVector(), 82.f);
				GAutoQA.ActiveNote = TEXT("Seated pilot from the port side");
			}
			if (Spec.Id == 67)
			{
				Ship->SetThirdPersonCamera(true);
				// This is a detached camera looking through the windscreen.
				if (AHUD* Overlay = Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
				{
					GAutoQA.HiddenForCanopy = Overlay;
					Overlay->bShowHUD = false;
				}
				SetCameraLook(Ship->FromShipM(FVector(11.90, -2.29, 3.68)), Ship->FromShipM(FVector(7.07, -.10, 1.28)),
					Ship->GetActorUpVector(), 32.f);
				GAutoQA.ActiveNote = TEXT("Pilot through forward canopy");
			}
			break;
		}
		case 789: case 790: case 791: case 792: case 793: case 794: case 795: case 796:
		case 840: case 841: case 842: case 843: case 844: case 845: case 846: case 847: case 848: case 849: case 850: case 851: case 852: case 853: case 854: case 855: case 856:
		{
			// A landing pad with the ship sent off it, and walls put up.
			if (!Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			UnseatIfPiloting();
			Outpost->SetShown(true);
			Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
			const FVector Pad = Ship->FromShipM(FVector(0.0, 0.0, -1.45)), Up = Ship->GetActorUpVector(), Ahead = Ship->GetActorForwardVector();
			PlaceWalkerOnSiteFloor(Outpost, Planet, Pad, Ahead, true);
			Ship->PlaceInFlight(Planet, Ship->GetActorLocation() + Up*300000., Ahead, Up);
			if (AHUD* Overlay = Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD) { GAutoQA.HiddenForCanopy = Overlay; Overlay->bShowHUD = false; }
			int32 Watch = 0; // whoever would shoot raiders on sight
			while (Watch < static_cast<int32>(ESpaceFaction::Count) && !Factions.AtOdds(static_cast<ESpaceFaction>(Watch), ESpaceFaction::Kites)) { ++Watch; }
			GAutoQA.ActiveNote = FString::Printf(TEXT("faction %d against the raiders"), Watch);
			TArray<FVector> Streets;
			for (AActor* Actor : Outpost->Folk()) { if (const ASpaceNpc* Npc = Cast<ASpaceNpc>(Actor); IsValid(Npc) && !Npc->IsDead() && !Npc->IsAway()) { Streets.Add(Npc->FloorPoint()); } }
			if (FSpaceActTake::Is(Spec.Id)) { GAutoQA.ActTake.Begin(Spec.Id, *this, Battle, Planet, *Walker, Watch, Pad, Ahead, Up); }
			else { GAutoQA.FightTake.Start(Spec.Id, *this, Battle, Planet, *Walker, Watch, Pad, Ahead, Up, Streets); }
			GAutoQA.ActTake.HeroFile = GAutoQA.FightTake.HeroFile = Spec.FileName;
			GAutoQA.ActTake.bHero = GAutoQA.FightTake.bHero = false;
			SetCameraLook(Pad + Ahead*-800. + Up*180., Pad + Up*100., Up, 60.f);
			break;
		}
		case 797:
		{
			// Where what used to be banners is read now.
			UnseatIfPiloting();
			if (!Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
			PlaceWalkerOnSiteFloor(Outpost, Planet, Ship->FromShipM(FVector(-4., 11., -1.45)), Ship->GetActorForwardVector(), true);
			Walker->SetFirstPerson(true);
			SpaceLog::Note(*this, FString::Printf(TEXT("CONTRACT TAKEN: 6 t OF MEDICINE TO %s"), *(Places().Num() ? Places().Place(0).Name : FString(TEXT("Port"))).ToUpper()));
			SpaceLog::Alarm(*this, TEXT("RAIDERS ON THE SCOPE: 3"));
			SpaceLog::Note(*this, TEXT("RAIDER DESTROYED: SALVAGE +180 cr"));
			BooksTab = 9;
			MenuStack.Open([this](FSpaceMenuPage& Page) { BooksPage(Page); });
			break;
		}
		case 785: case 786: case 787: case 788:
		{
			// The view as the player has it, over a bright street, a dim room, the hold and a field.
			UnseatIfPiloting();
			MenuStack.Close();
			TickDialogue(0.f);
			if (!Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			Outpost->SetShown(true);
			Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
			Ship->SnapParts(1.0, 0.0);
			GAutoQA.HudTake.Start();
			GAutoQA.Resident = nullptr;
			if (Spec.Id == FSpaceHudTake::Hold)
			{
				PlaceWalkerOnSiteFloor(Outpost, Planet, Ship->GetActorLocation(), Ship->GetActorForwardVector(), true);
				Walker->StandAt(Ship->FromShipM(FVector(-5.0, .75, 1.0)));
				Walker->bGroundFound = true;
				Walker->FaceAlong(Ship->GetActorForwardVector());
			}
			else if (Spec.Id == FSpaceHudTake::Field)
			{
				// Out past the last houses, on open ground.
				const FVector Out = Outpost->GetActorLocation() + (Outpost->GetActorForwardVector() + Outpost->GetActorRightVector()*.35).GetSafeNormal()*26000.;
				PlaceWalkerOnBodyTerrain(Planet, planet::normalized(PlanetUnreal::ToPlanetPosition(Out - Planet->GetActorLocation())),
					PlanetUnreal::ToPlanetPosition(Outpost->GetActorRightVector()*100.), -3.);
				Walker->SetFirstPerson(false);
			}
			else
			{
				for (AActor* Actor : Outpost->Folk())
				{
					ASpaceNpc* Npc = Cast<ASpaceNpc>(Actor);
					if (!IsValid(Npc) || Npc->IsDead() || Npc->IsAway() || !Npc->CanConverse()) { continue; }
					FHitResult Roof;
					const FVector Crown = Npc->TalkPoint() + Npc->GetActorUpVector()*60.;
					const bool bIndoors = Spec.Id == FSpaceHudTake::Cabin && Npc->Trade() != TEXT("guard")
						&& GetWorld()->LineTraceSingleByChannel(Roof, Crown, Crown + Npc->GetActorUpVector()*520., ECC_Visibility)
						&& GetWorld()->LineTraceSingleByChannel(Roof, Npc->FloorPoint() + Npc->GetActorUpVector()*230. + Npc->GetActorForwardVector()*230., Crown + Npc->GetActorForwardVector()*230. + Npc->GetActorUpVector()*520., ECC_Visibility);
					if (Spec.Id == FSpaceHudTake::Cabin ? bIndoors : Npc->Trade() == TEXT("guard")) { GAutoQA.Resident = Npc; break; }
				}
				ASpaceNpc* Subject = GAutoQA.Resident.Get();
				if (!Subject && Spec.Id == FSpaceHudTake::Cabin)
				{
					// Nobody is under a roof at this hour: the dim side of the ship's own hold, then.
					PlaceWalkerOnSiteFloor(Outpost, Planet, Ship->GetActorLocation(), Ship->GetActorForwardVector(), true);
					Walker->StandAt(Ship->FromShipM(FVector(-5.0, .75, 1.0)));
					Walker->bGroundFound = true;
					Walker->FaceAlong((Ship->GetActorForwardVector()*-.8 - Ship->GetActorRightVector()*.6).GetSafeNormal());
					break;
				}
				if (!Subject) { GAutoQA.ActiveNote = TEXT("nobody to talk to"); GAutoQA.bStageSkipped = true; break; }
				const FVector Face = Subject->GetActorForwardVector();
				PlaceWalkerOnSiteFloor(Outpost, Planet, Subject->FloorPoint() + Face*175., -Face, true);
				GAutoQA.ActiveNote = Subject->Name() + TEXT(" / ") + Subject->Trade();
			}
			break;
		}
		case 740: case 741: case 742: case 743: case 744: case 745: case 746: case 747: case 748:
		{
			// Under way, high over the port, with three hands signed on and the captain at the controls.
			if (!Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			GAutoQA.CrewTake = FSpaceCrewTake();
			if (Spec.Id == 740 || Economy.Crew().Num() != 3)
			{
				UnseatIfPiloting();
				Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
				Ship->SnapParts(1.0, 0.0);
				const FVector Up = Planet->UpAt(Ship->GetActorLocation());
				Ship->PlaceInFlight(Planet, Ship->GetActorLocation() + Up*300000., Ship->GetActorForwardVector(), Up);
				Ship->SnapParts(0.0, 0.0);
				Walker->StandAt(Ship->FromShipM(FVector(-5.0, .75, 1.0))); // (aft, out of everybody's way)
				Walker->bGroundFound = true;
				FSpaceCrewTake::SignOn(*this);
			}
			// The captain is on their feet by the ramp, so the eye settles to the lamps on deck and not to the windscreen.
			if (AHUD* Overlay = Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			Ship->Script = ASpaceShip::FCommands();
			SetCameraLook(Ship->FromShipM(FVector(4.15, -.55, 1.72)), Ship->FromShipM(FVector(.6, .55, .95)), Ship->GetActorUpVector(), 78.f);
			GAutoQA.ActiveNote = TEXT("Crew about the Wyvern under way");
			break;
		}
		case 750: case 751: case 752:
		{
			if (!Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			UnseatIfPiloting();
			Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
			Ship->SnapParts(1.0, 0.0);
			const FVector Up = Planet->UpAt(Ship->GetActorLocation());
			Ship->PlaceInFlight(Planet, Ship->GetActorLocation() + Up*(Spec.Id == 751 ? 2.5e7 : 260000.), Ship->GetActorForwardVector(), Up);
			Ship->SnapParts(0.0, 0.0);
			Walker->StandAt(Ship->FromShipM(Ship->StandBySeatM() + FVector(0., 0., 1.)));
			Walker->bGroundFound = true;
			Ship->SeatPilot(Walker);
			Ship->SetThirdPersonCamera(true);
			if (FSpaceDogfightTake::IsWing(Spec.Id)) { FSpaceCrewTake::SignOn(*this); } // (somebody to call it)
			GAutoQA.DogfightTake.Begin(Spec.Id, *this, *Ship);
			if (Player)
			{
				Player->Possess(Ship);
				if (FSpaceDogfightTake::IsWing(Spec.Id)) { Player->SetViewTarget(Ship); }
				else
				{
					if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD) { GAutoQA.HiddenForCanopy = Overlay; Overlay->bShowHUD = false; }
					SetCameraLook(Ship->FromShipM(FVector(40., 8., 8.)), Ship->FromShipM(FVector(90., 0., 0.)), Up, 62.f);
				}
			}
			GAutoQA.ActiveNote = TEXT("Fighters defending themselves");
			break;
		}
		case 6: // 06_ship_flight_3p_burst
		case 61:
		case 64:
		case 65:
		case 41: // Reproducible takeoff, acceleration, bank then hands off the stick.
		{
			const bool bLanding = Spec.Id == 64 || Spec.Id == 65;
			if (Spec.Id == 41 || Spec.Id == 61 || bLanding)
			{
				if (!Outpost || Outpost->Pads().IsEmpty())
				{
					GAutoQA.bStageSkipped = true;
					break;
				}
				UnseatIfPiloting();
				Outpost->SetShown(true);
				Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
				Ship->SnapParts(1.0, 0.0);
				if (bLanding)
				{
					const FVector Up = Planet->UpAt(Ship->GetActorLocation());
					Ship->PlaceInFlight(Planet, Ship->GetActorLocation() + Up * 10000., Ship->GetActorForwardVector(), Up);
					Ship->SnapParts(0.0, 0.0);
				}
				UpdateSiteVisibility(Ship->GetActorLocation(), true);
			}
			GAutoQA.StartForward = Ship->GetActorForwardVector();
			if (!Ship->HasPilot())
			{
				Walker->StandAt(Ship->FromShipM(Ship->StandBySeatM() + FVector(0.0, 0.0, 1.0)));
				Walker->bGroundFound = true;
				Ship->SeatPilot(Walker);
			}
			Ship->SetThirdPersonCamera(Spec.Id != 61 && Spec.Id != 65);
			ASpaceShip::FCommands Launch;
			Launch.Up = bLanding ? -1.0 : 1.0;
			Launch.Forward = Spec.Id == 41 || bLanding ? 0.0 : 0.85;
			Launch.bGear = Ship->IsLanded();
			Ship->Script = Launch;
			if (Player)
			{
				Player->Possess(Ship);
				Player->SetViewTarget(Ship);
			}
			GAutoQA.ActiveNote = Spec.Id == 61 ? TEXT("Arden takeoff from the flight deck") : Spec.Id == 41 ? TEXT("Bank to starboard in atmosphere")
				: TEXT("Low-altitude Arden flight + 3P chase motion burst");
			if (bLanding) { GAutoQA.ActiveNote = TEXT("Descent from 100 m with automatic gear"); }
			break;
		}

		// ---------------- Suite 2: meridian_deep ----------------
		case 7: // 07_meridian_promenade_1p
		{
			if (City)
			{
				City->SetShown(true);
				if (!City->Pads().IsEmpty())
				{
					Ship->ParkOnPad(Planet, City->Pads()[0]);
				}
				FVector At = City->ToWorld(FVector(313.01, 370.31, 3.42));
				FVector Face = City->ToWorldDirection(FVector(-0.999, 0.036, 0.0));
				City->PlayerSpot(TEXT("scifi_grand_promenade"), At, Face);
				PlaceWalkerOnSiteFloor(City, Planet, At, Face, true);
				GAutoQA.ActiveNote = TEXT("Port Meridian Grand Promenade 1P street level");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: City null");
			}
			break;
		}
		case 8: // 08_meridian_downtown_intersection
		{
			if (City)
			{
				// Dense downtown 4-way street intersection (`SM_urb_side_street_cross_12m` at -40.17, 822.37, 15.2)
				// NEXT has a crossing of two 20 m avenues at (400,880). Stand by the south crossing.
				const bool bNext = City->SiteName() == TEXT("meridian_next_v2");
				const FVector At = City->ToWorld(bNext ? FVector(392.1, 866.2, 11.32) : FVector(-52.0, 821.0, 15.42));
				const FVector Face = City->ToWorldDirection(bNext ? FVector(0.455, 0.890, 0.0) : FVector(0.994, 0.105, 0.0));
				PlaceWalkerOnSiteFloor(City, Planet, At, Face, true);
				GAutoQA.ActiveNote = bNext ? TEXT("NEXT four-way crossing (400,880)") : TEXT("Port Meridian downtown 4-way intersection (-40,822,z=15.4m)");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}
		case 9: // 09_meridian_alley_puddles
		{
			if (City)
			{
				// Midtown commercial alley (`alley_west_midtown` origin [-1360, 310, 23.42], yaw -19 deg)
				// dogleg_neon_alley, 1.4 m inside the arcade, facing the bend.
				const bool bNext = City->SiteName() == TEXT("meridian_next_v2");
				const FVector At = City->ToWorld(bNext ? FVector(-333.8, 808.4, 23.64) : FVector(-1360.0, 310.0, 23.42));
				const FVector Face = City->ToWorldDirection(bNext ? FVector(-1.0, 0., 0.) : FVector(0.945, -0.325, 0.0));
				PlaceWalkerOnSiteFloor(City, Planet, At, Face, true);
				GAutoQA.ActiveNote = bNext ? TEXT("NEXT neon market alley (-333.8,808.4)") : TEXT("Port Meridian Midtown commercial alley (-1360,310,z=23.4m)");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}
		case 10: // 10_meridian_capitol_plaza_seam
		{
			if (City)
			{
				City->SetShown(true);
				// Optional walking-height studies of the court in either kit.
				// Keep the suite and all multi-stage comparisons on the original lens.
				int32 InspectionStage = INDEX_NONE;
				FString Pavilion;
				if (City->SiteName() == TEXT("meridian_next_v2")
					&& FParse::Value(FCommandLine::Get(), TEXT("-AutoQAStage="), InspectionStage) && InspectionStage == 10
					&& FParse::Value(FCommandLine::Get(), TEXT("-QAInspectCapitol="), Pavilion))
				{
					struct FCourtLens { const TCHAR* Name; FVector Eye; FVector Aim; float Fov; };
					// Site coordinates. Keep West and East on their original viewing lines.
					static const FCourtLens CourtViews[] = {
						{TEXT("West"), {-8.,292.4,7.13}, {-28.16178,323.05191,21.}, 75.f},
						{TEXT("East"), {76.,292.4,7.13}, {92.80178,323.05191,21.}, 75.f},
						{TEXT("Pool"), {-16.68,292.64,7.19}, {6.32,321.28,12.50}, 79.f},
						{TEXT("Steps"), {33.32,318.33,7.33}, {32.32,347.28,15.90}, 75.f},
						{TEXT("Chamber"), {32.32,339.78,11.30}, {32.32,359.28,14.50}, 83.f},
						{TEXT("Dais"), {32.32,352.88,11.455}, {32.32,372.28,14.533}, 76.f},
						{TEXT("Garden"), {-24.59,373.62,11.30}, {-4.68,373.28,12.50}, 78.f}
					};
					const FCourtLens* ChosenCourt = nullptr;
					for (const FCourtLens& Lens : CourtViews)
					{
						if (Pavilion == Lens.Name) { ChosenCourt = &Lens; break; }
					}
					if (ChosenCourt)
					{
						SetCameraLook(City->ToWorld(ChosenCourt->Eye), City->ToWorld(ChosenCourt->Aim),
							City->GetActorUpVector(), ChosenCourt->Fov);
						GAutoQA.ActiveNote = FString::Printf(TEXT("Inspection only | Capitol %s"), *Pavilion);
						break;
					}
				}
				// Elevated mid-shot overlooking Capitol Plaza forecourt & surrounding ground seams.
				const FVector CamCm = City->ToWorld(FVector(-110.0, 210.0, 32.0));
				const FVector LookCm = City->ToWorld(FVector(12.5, 360.0, 6.0));
				SetCameraLook(CamCm, LookCm, City->GetActorUpVector(), 64.f);
				GAutoQA.ActiveNote = TEXT("Capitol Plaza & surrounding ground seam close/mid overview");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}
		case 11: // 11_meridian_subway_transit
		{
			if (City)
			{
				// Open sunlit transit plaza facing actual meridian_next_v2 SM_sub_entrance_portal_12m (365.56, 331.88, 3.56)
				// & overhead departure gantry (335.04, 339.29) — clears the guildhall overpass slab at (464, 362).
				FVector At = City->ToWorld(FVector(352.0, 344.0, 4.10));
				FVector Face = City->ToWorldDirection(FVector(0.74, -0.67, 0.0));
				if (City->SiteName() == TEXT("meridian_next_v2")) { City->PlayerSpot(TEXT("grand_transit_concourse"), At, Face); }
				PlaceWalkerOnSiteFloor(City, Planet, At, Face, true);
				GAutoQA.ActiveNote = TEXT("Subway entrance portal & transit transfer core");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}
		case 12: // 12_meridian_terrace_slope
		{
			if (City)
			{
				// Hillside grand concrete stairs & retaining slope (-1247.6, 259.77, 15.44 -> -1252.8, 289.3, 19.44)
				FVector At = City->ToWorld(FVector(-1246.0, 246.0, 15.44));
				FVector Face = City->ToWorldDirection(FVector(-0.17, 0.985, 0.0));
				if (City->SiteName() == TEXT("meridian_next_v2")) { City->PlayerSpot(TEXT("capitol_stairs"), At, Face); }
				PlaceWalkerOnSiteFloor(City, Planet, At, Face, true);
				GAutoQA.ActiveNote = TEXT("Terraced hillside grand stairs & retaining walls");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}
		case 13: // 13_meridian_interior_walkin
		{
			if (City)
			{
				City->SetShown(true);
				FVector FloorCm = City->ToWorld(FVector(590.8, 406.04, 3.42));
				FVector FacingCm = City->ToWorldDirection(FVector(-0.995, -0.105, 0.0));
				FString Desc = TEXT("fallback_grand_transit_concourse");
				if (FindEnterableInteriorRoom(City, FloorCm, FacingCm, Desc))
				{
					City->UpdateCityInteriorStreaming(FloorCm);
				}
				else if (City->PlayerSpot(TEXT("grand_transit_concourse"), FloorCm, FacingCm))
				{
					Desc = TEXT("player_spot_grand_transit_concourse");
				}
				PlaceWalkerOnSiteFloor(City, Planet, FloorCm, FacingCm, true);
				City->UpdateCityInteriorStreaming(FloorCm);
				GAutoQA.ActiveNote = FString::Printf(TEXT("Meridian walk-in interior (%s, activeBldgs=%d)"),
					*Desc, City->ActiveStreamedBuildingCount());
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}
		case 14: // 14_meridian_aerial_east_west
		{
			if (City)
			{
				City->SetShown(true);
				const FVector CamCm = City->ToWorld(FVector(-420.0, 60.0, 210.0));
				const FVector LookCm = City->ToWorld(FVector(220.0, 420.0, 35.0));
				SetCameraLook(CamCm, LookCm, City->GetActorUpVector(), 68.f);
				GAutoQA.ActiveNote = TEXT("Port Meridian wide elevated 3/4 east-west aerial overview");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}

		// ---------------- Suite 3: mos_karran ----------------
		case 15: // 15_mos_karran_pad_gate
		{
			ASpaceSite* MosKarran = FindSiteByMatch(TEXT("mos_karran"));
			if (!MosKarran) { MosKarran = FindSiteByMatch(TEXT("sunreach")); }
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			GAutoQA.ActiveBody = Kharis ? Kharis : Planet.Get();
			if (MosKarran && Kharis)
			{
				MosKarran->SetShown(true);
				if (!MosKarran->Pads().IsEmpty())
				{
					Ship->ParkOnPad(Kharis, MosKarran->Pads()[0]);
				}
				FVector FloorCm = MosKarran->ToWorld(FVector(10.0, -16.0, 9.05));
				FVector FacingCm = MosKarran->ToWorldDirection(FVector(1.0, 0.0, 0.0));
				if (!MosKarran->Pads().IsEmpty())
				{
					FloorCm = MosKarran->Pads()[0].CentreCm - MosKarran->ToWorldDirection(FVector(1.0, 0.0, 0.0)) * 1200.0;
					FacingCm = MosKarran->ToWorldDirection(FVector(1.0, 0.0, 0.0));
				}
				PlaceWalkerOnSiteFloor(MosKarran, Kharis, FloorCm, FacingCm, true);
				GAutoQA.ActiveNote = TEXT("Mos Karran Docking Bay 94 pad grounding & gate");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: Mos Karran or Kharis missing");
			}
			break;
		}
		case 16: // 16_mos_karran_medina_alley
		{
			ASpaceSite* MosKarran = FindSiteByMatch(TEXT("mos_karran"));
			if (!MosKarran) { MosKarran = FindSiteByMatch(TEXT("sunreach")); }
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			GAutoQA.ActiveBody = Kharis ? Kharis : Planet.Get();
			if (MosKarran && Kharis)
			{
				FVector At = MosKarran->ToWorld(FVector(-213.73, 9.34, 8.48));
				FVector Face = MosKarran->ToWorldDirection(FVector(0.9781, -0.2079, 0.0));
				MosKarran->PlayerSpot(TEXT("bazaar_entry"), At, Face);
				// Advance 16.5 m forward past the SM_fs_courtyard_arch_8m (+3 m), bazaar cantina shell (+7.5 m),
				// and street lamp arch / threshold step (+12.9 m) onto clean flat bazaar plaza tiles (~[-197.6, 5.9]).
				At += Face.GetSafeNormal() * 1650.0;
				PlaceWalkerOnSiteFloor(MosKarran, Kharis, At, Face, true);
				GAutoQA.ActiveNote = TEXT("Mos Karran Grand Bazaar / medina alley street level");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}
		case 74:
		case 75:
		case 76:
		case 77:
		case 78:
		case 79:
		case 80:
		case 81:
		case 82:
		case 83:
		case 84:
		case 98:
		case 99:
		case 100:
		case 101:
		case 133: case 134: case 135:
		case 136: case 137: case 138: case 139:
		case 230: case 231:
		{
			ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			if (!Town || !Kharis) { GAutoQA.bStageSkipped = true; break; }
			GAutoQA.ActiveBody = Kharis;
			Town->SetShown(true);
			FVector Entry, Heading;
			if (!GAutoQA.Medina.Begin(Spec.Id, *Town, Entry, Heading, GAutoQA.ActiveNote))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			PlaceWalkerOnSiteFloor(Town, Kharis, Entry, Heading, true);
			break;
		}
		case 17: // 17_mos_karran_interior
		{
			ASpaceSite* MosKarran = FindSiteByMatch(TEXT("mos_karran"));
			if (!MosKarran) { MosKarran = FindSiteByMatch(TEXT("sunreach")); }
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			GAutoQA.ActiveBody = Kharis ? Kharis : Planet.Get();
			if (MosKarran && Kharis)
			{
				MosKarran->SetShown(true);
				FVector FloorCm = MosKarran->ToWorld(FVector(-213.73, 9.34, 8.48));
				FVector FacingCm = MosKarran->ToWorldDirection(FVector(0.9781, -0.2079, 0.0));
				FString Desc = TEXT("fallback_bazaar_entry");
				if (FindEnterableInteriorRoom(MosKarran, FloorCm, FacingCm, Desc))
				{
					MosKarran->UpdateCityInteriorStreaming(FloorCm);
				}
				PlaceWalkerOnSiteFloor(MosKarran, Kharis, FloorCm, FacingCm, true);
				MosKarran->UpdateCityInteriorStreaming(FloorCm);
				GAutoQA.ActiveNote = FString::Printf(TEXT("Mos Karran interior (%s, activeBldgs=%d)"),
					*Desc, MosKarran->ActiveStreamedBuildingCount());
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}
		case 18: // 18_mos_karran_aerial
		{
			ASpaceSite* MosKarran = FindSiteByMatch(TEXT("mos_karran"));
			if (!MosKarran) { MosKarran = FindSiteByMatch(TEXT("sunreach")); }
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			GAutoQA.ActiveBody = Kharis ? Kharis : Planet.Get();
			if (MosKarran && Kharis)
			{
				MosKarran->SetShown(true);
				const FVector CamCm = MosKarran->ToWorld(FVector(-320.0, -240.0, 140.0));
				const FVector LookCm = MosKarran->ToWorld(FVector(20.0, 10.0, 12.0));
				SetCameraLook(CamCm, LookCm, MosKarran->GetActorUpVector(), 65.f);
				GAutoQA.ActiveNote = TEXT("Mos Karran aerial overview & desert terrain seam");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}
		case 19: // 19_kharis_redrock_flora
		{
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			GAutoQA.ActiveBody = Kharis ? Kharis : Planet.Get();
			if (Kharis)
			{
				planet::Vec3d Dir, LookFlat;
				FString Diag;
				FindSunlitBiomeSpot(Kharis, SunPlanetM, planet::ERuntimeBiomeId::Kharis_BadlandsMesas, false, false, 0xA019ull, Dir, LookFlat, Diag);
				const double H = Kharis->Terrain().heightAt(Dir);
				const FVector CamCm = Kharis->FromPlanetM(Dir * (Kharis->Terrain().radiusM() + H + 2.4));
				const FVector Up = Kharis->UpAt(CamCm);
				const FVector LookCm = CamCm + PlanetUnreal::Direction(LookFlat) * 5000.0 - Up * 250.0;
				SetCameraLook(CamCm, LookCm, Up, 62.f);
				GAutoQA.ActiveNote = FString::Printf(TEXT("Kharis redrock badlands & desert flora (%s)"), *Diag);
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}

		case 366: case 367: case 368: case 369: case 370: case 371: case 372: case 373:
		case 374: case 375: case 376: case 377: case 378: case 379: case 380: case 381:
		case 386: case 387: case 388:
		{
			const auto& Lens = SpaceSurfaceDetail::Lens(Spec.Id);
			APlanetActor* Host = Lens.WorldId == FSpaceSystem::Home ? Planet.Get()
				: LandableWorlds.FindRef(Lens.WorldId).Get();
			ASpaceSite* Site = Lens.Asset ? CameraSite(Host, Lens.Asset) : nullptr;
			if (!Host || (Lens.Asset && (!IsValid(Site) || Site->SiteName() != Lens.Asset)))
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: surface or landmark unavailable");
				break;
			}
			if (Site) { Site->SetShown(true); }
			GAutoQA.ActiveBody = Host;
			auto& Pass = GAutoQA.Surface;
			Pass.Begin(Spec.Id, *Host, Site, GAutoQA.ActiveNote);
			// Orient once at the centre. Both stills and the dolly then
			// translate this identical frame, including after an origin shift.
			const FVector Centre = Host->FromPlanetM(Pass.CentreM);
			SetCameraLook(Centre, Centre + Pass.Direction() * 100000., PlanetUnreal::Direction(Pass.Up), Lens.Fov);
			Camera->SetActorLocation(Pass.Eye(*Host));
			if (AHUD* Overlay = Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			break;
		}

		case 484: case 485: case 486: case 487:
		case 430: case 431: case 432: case 433: case 434: case 435:
		case 352: case 353: case 354: case 355: case 356: case 357: case 358:
		case 359: case 360: case 361: case 362: case 363: case 364: case 365:
		{
			const bool bMarginView = SpaceFrontierMarginsSurvey::IsShot(Spec.Id);
			const int32 WorksId = SpaceFrontierMarginsSurvey::HostId(Spec.Id);
			const bool bWorksView = SpaceFrontierSurvey::IsShot(WorksId);
			const int32 Shot = WorksId - (bWorksView ? SpaceFrontierSurvey::First : SpaceOutpostViews::FirstId);
			const auto& Location = bWorksView ? SpaceFrontierSurvey::Location(WorksId) : SpaceOutpostViews::Locations[Shot / 2];
			APlanetActor* Host = Location.PlanetId == FSpaceSystem::Home ? Planet.Get()
				: LandableWorlds.FindRef(Location.PlanetId).Get();
			ASpaceSite* Subject = CameraSite(Host, Location.Asset);
			if (!Host || !IsValid(Subject) || Subject->SiteName() != Location.Asset)
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = FString::Printf(TEXT("SKIPPED: %s or host unavailable"), Location.Asset);
				break;
			}
			Subject->SetShown(true);
			GAutoQA.ActiveBody = Host;
			const auto View = bMarginView ? SpaceFrontierMarginsSurvey::Frame(Spec.Id, *Subject)
				: bWorksView && Shot % 2 != 0 ? SpaceFrontierSurvey::Street(Location, *Subject)
				: SpaceOutpostViews::Frame(Location, Shot % 2 != 0, *Subject, *Host);
			SetCameraLook(View.EyeCm, View.AimCm, Subject->GetActorUpVector(), View.Fov);
			if (AHUD* Overlay = Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.bActionOk = View.SightM >= 2.5;
			GAutoQA.ActiveNote = FString::Printf(TEXT("%s  %.0f deg  rise=%.2fm shift=%.2fm clear=%.1fm"),
				Location.Asset, View.Fov, View.RiseM, View.OffsetM, View.SightM);
			break;
		}

		// ---------------- Suite 4: outposts ----------------
		case 20: // 20_valehaven_plaza_interior
		{
			if (Outpost)
			{
				FVector At = Outpost->ToWorld(FVector(-8.0, 14.0, 0.05));
				FVector Face = Outpost->ToWorldDirection(FVector(0.707, 0.707, 0.0));
				Outpost->PlayerSpot(TEXT("market_square"), At, Face);
				PlaceWalkerOnSiteFloor(Outpost, Planet, At, Face, true);
				GAutoQA.ActiveNote = TEXT("Valehaven town center / market square & buildings");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}
		case 21: // 21_obsidian_forge_cinder
		{
			ASpaceSite* Obsidian = Claim.Get();
			if (!Obsidian) { Obsidian = FindSiteByMatch(TEXT("obsidian")); }
			APlanetActor* Cinder = CinderPlanet ? CinderPlanet.Get() : LandableWorlds.FindRef(FSpaceSystem::Cinder).Get();
			GAutoQA.ActiveBody = Cinder ? Cinder : Planet.Get();
			if (Obsidian && Cinder)
			{
				FVector At = Obsidian->ToWorld(FVector(268.0, 402.76, 34.05));
				FVector Face = Obsidian->ToWorldDirection(FVector(-1.0, 0.0, 0.0));
				if (!Obsidian->PlayerSpot(TEXT("obsidian_command_crown"), At, Face))
				{
					Obsidian->PlayerSpot(TEXT("arrivals"), At, Face);
				}
				PlaceWalkerOnSiteFloor(Obsidian, Cinder, At, Face, true);
				GAutoQA.ActiveNote = TEXT("Obsidian Forge on Cinder — grounding & volcanic exposure");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: Obsidian Forge or Cinder missing");
			}
			break;
		}
		case 22: // 22_frostveil_spire_vesper
		{
			ASpaceSite* Frostveil = FindSiteByMatch(TEXT("frostveil"));
			if (!Frostveil) { Frostveil = FindSiteByMatch(TEXT("highspire")); }
			APlanetActor* Vesper = LandableWorlds.FindRef(FSpaceSystem::Vesper);
			GAutoQA.ActiveBody = Vesper ? Vesper : Planet.Get();
			if (Frostveil && Vesper)
			{
				FVector At = Frostveil->ToWorld(FVector(268.0, 369.93, 38.05));
				FVector Face = Frostveil->ToWorldDirection(FVector(-1.0, 0.0, 0.0));
				if (!Frostveil->PlayerSpot(TEXT("aurora_observatory_plaza"), At, Face))
				{
					Frostveil->PlayerSpot(TEXT("arrivals"), At, Face);
				}
				PlaceWalkerOnSiteFloor(Frostveil, Vesper, At, Face, true);
				GAutoQA.ActiveNote = TEXT("Frostveil Spire on Vesper — pad/terrace grounding & alpine snow");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: Frostveil Spire or Vesper missing");
			}
			break;
		}
		case 23: // 23_frosthold_hale
		{
			ASpaceSite* Frosthold = FindSiteByMatch(TEXT("frosthold"));
			APlanetActor* Hale = HalePlanet ? HalePlanet.Get() : LandableWorlds.FindRef(FSpaceSystem::Hale).Get();
			GAutoQA.ActiveBody = Hale ? Hale : Planet.Get();
			if (Frosthold && Hale)
			{
				FVector At = Frosthold->ToWorld(FVector(0.0, 0.0, 0.2));
				FVector Face = Frosthold->ToWorldDirection(FVector(1.0, 0.0, 0.0));
				Frosthold->PlayerSpot(TEXT("arrivals"), At, Face);
				PlaceWalkerOnSiteFloor(Frosthold, Hale, At, Face, true);
				GAutoQA.ActiveNote = TEXT("Frosthold on Hale — legacy surfaces & ice crust grounding");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: Frosthold or Hale missing");
			}
			break;
		}
		case 24: // 24_tidewatch_pelagos
		{
			ASpaceSite* Tidewatch = FindSiteByMatch(TEXT("tidewatch"));
			APlanetActor* Pelagos = LandableWorlds.FindRef(FSpaceSystem::Pelagos);
			GAutoQA.ActiveBody = Pelagos ? Pelagos : Planet.Get();
			if (Tidewatch && Pelagos)
			{
				FVector At = Tidewatch->ToWorld(FVector(0.0, 0.0, 0.2));
				FVector Face = Tidewatch->ToWorldDirection(FVector(1.0, 0.0, 0.0));
				Tidewatch->PlayerSpot(TEXT("arrivals"), At, Face);
				PlaceWalkerOnSiteFloor(Tidewatch, Pelagos, At, Face, true);
				GAutoQA.ActiveNote = TEXT("Tidewatch on Pelagos — ocean seam, legacy surfaces & pad grounding");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: Tidewatch or Pelagos missing");
			}
			break;
		}
		case 25: // 25_tycho_deep_pale
		{
			ASpaceSite* Tycho = Base.Get();
			if (!Tycho) { Tycho = FindSiteByMatch(TEXT("tycho")); }
			APlanetActor* Moon = MoonPlanet ? MoonPlanet.Get() : LandableWorlds.FindRef(FSpaceSystem::Moon).Get();
			GAutoQA.ActiveBody = Moon ? Moon : Planet.Get();
			if (Tycho && Moon)
			{
				FVector At = Tycho->ToWorld(FVector(0.0, 0.0, 0.2));
				FVector Face = Tycho->ToWorldDirection(FVector(1.0, 0.0, 0.0));
				if (!Tycho->PlayerSpot(TEXT("surface"), At, Face))
				{
					Tycho->PlayerSpot(TEXT("arrivals"), At, Face);
				}
				PlaceWalkerOnSiteFloor(Tycho, Moon, At, Face, true);
				GAutoQA.ActiveNote = TEXT("Tycho Deep on Pale — lunar lighting & pad grounding");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: Tycho Deep or Pale missing");
			}
			break;
		}

		// ---------------- Suite 5: stations ----------------
		case 111:
		case 112:
		case 113:
		case 114:
		case 115:
		case 116:
		case 117:
		case 118:
		case 119:
		case 120:
		case 121:
		case 122:
		case 148:
		case 149:
		case 150:
		case 151:
		case 177:
		{
			auto* Port = FSpaceOrbitalTake::Anchorage(Spec.Id) ? Anchorage.Get() : Station.Get();
			if (!Port)
			{
				GAutoQA.ActiveNote = TEXT("Station missing");
				GAutoQA.bStageSkipped = true;
				break;
			}
			Port->SetShown(true);
			FVector Entry, Heading;
			if (!GAutoQA.Orbital.Begin(Spec.Id, *Port, Entry, Heading, GAutoQA.ActiveNote))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			auto* Body = BodyForSite(Port);
			GAutoQA.ActiveBody = Body;
			PlaceWalkerOnSiteFloor(Port, Body, Entry, Heading, true);
			break;
		}
		case 26: // 26_highport_exterior
		{
			if (Station)
			{
				Station->SetShown(true);
				// -StationView=1..4: up at the tower, from below, coming in to dock, under the landing deck.
				const struct { FVector From, To; float Fov; } Views[] = {
					{FVector(620.0, 440.0, FParse::Param(FCommandLine::Get(), TEXT("StationFromBelow")) ? -260.0 : 220.0), FVector::ZeroVector, 60.f},
					{FVector(230.0, 190.0, 95.0), FVector(0.0, 0.0, 150.0), 62.f},
					{FVector(420.0, 330.0, -150.0), FVector::ZeroVector, 60.f},
					{FVector(640.0, 250.0, 45.0), FVector(430.0, 45.0, -12.0), 60.f},
					{FVector(650.0, 190.0, -105.0), FVector(500.0, 70.0, -30.0), 60.f}};
				int32 Pick = 0;
				FParse::Value(FCommandLine::Get(), TEXT("StationView="), Pick);
				const auto& View = Views[FMath::Clamp(Pick, 0, 4)];
				SetCameraLook(Station->ToWorld(View.From), Station->ToWorld(View.To), Station->GetActorUpVector(), View.Fov);
				GAutoQA.ActiveNote = FString::Printf(TEXT("Highport orbital exterior (%s)"), *Station->SiteName());
			}
			else
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: Station (Highport) null");
			}
			break;
		}
		case 27: // 27_highport_pad_concourse
		{
			if (Station)
			{
				Station->SetShown(true);
				if (!Station->Pads().IsEmpty())
				{
					Ship->ParkOnPad(Planet, Station->Pads()[0]);
				}
				FVector At = Station->ToWorld(FVector(-210.0, 4.2, -8.64));
				FVector Face = Station->ToWorldDirection(FVector(1.0, 0.0, 0.0));
				if (!Station->PlayerSpot(TEXT("galleria_concourse"), At, Face))
				{
					Station->PlayerSpot(TEXT("arrivals"), At, Face);
				}
				PlaceWalkerOnSiteFloor(Station, Planet, At, Face, true);
				GAutoQA.ActiveNote = TEXT("Highport concourse / hangar pad on-foot grounding & lighting");
			}
			else
			{
				GAutoQA.bStageSkipped = true;
			}
			break;
		}
		case 28: // 28_anchorage_exterior_pad
		{
			if (Anchorage)
			{
				Anchorage->SetShown(true);
				const FVector CamCm = Anchorage->ToWorld(FVector(580.0, 380.0, FParse::Param(FCommandLine::Get(), TEXT("StationFromBelow")) ? -240.0 : 200.0));
				const FVector LookCm = Anchorage->ToWorld(FVector(0.0, 0.0, 0.0));
				SetCameraLook(CamCm, LookCm, Anchorage->GetActorUpVector(), 60.f);
				GAutoQA.ActiveNote = FString::Printf(TEXT("Anchorage orbital refinery exterior (%s)"), *Anchorage->SiteName());
			}
			else
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: Anchorage null");
			}
			break;
		}
		case 29: // 29_orbit_atmosphere_view
		{
			UnseatIfPiloting();
			// Position ~380 km above Arden's sunlit horizon limb to verify atmosphere, clouds, planet sphere, and stars!
			const planet::Vec3d ToSun = planet::normalized(SunPlanetM);
			const planet::Vec3d Side = planet::normalized(planet::cross(ToSun, planet::Vec3d(0.0, 0.0, 1.0)));
			const planet::Vec3d OrbitDir = planet::normalized(ToSun * 0.55 + Side * 0.835);
			const double R = Planet->Terrain().radiusM();
			const FVector CamCm = PlanetUnreal::Position(OrbitDir * (R + 360000.0));
			// Aim tangentially toward the sunlit horizon limb so both clouds/atmosphere AND deep space stars frame cleanly.
			const FVector LimbLookCm = PlanetUnreal::Position(ToSun * (R * 0.45));
			const FVector Up = PlanetUnreal::Direction(OrbitDir);
			SetCameraLook(CamCm, LimbLookCm, Up, 62.f);
			GAutoQA.ActiveNote = TEXT("Arden from 360km orbit — atmosphere limb, volumetric clouds & stars");
			break;
		}

		// ---------------- Suite 6: planets ----------------
		case 103: case 104:
		{
			UnseatIfPiloting();
			if (!Outpost)
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("Missing Valehaven market");
				break;
			}
			const bool bOutside = Spec.Id == 103;
			const auto At = Outpost->ToWorld(bOutside ? FVector(20., -.9, 1.67) : FVector(18., 14.2, 1.68));
			const auto Look = Outpost->ToWorld(bOutside ? FVector(14.1, 12., 1.29) : FVector(17., 3., .93));
			SetCameraLook(At, Look, Outpost->GetActorUpVector(), 73.f);
			Outpost->UpdateCityInteriorStreaming(At);
			GAutoQA.ActiveNote = bOutside ? TEXT("Valehaven open air") : TEXT("Covered market looking out");
			break;
		}
		case 219: case 220: case 221:
		{
			UnseatIfPiloting();
			const auto& Ground = Planet->Terrain();
			const double R = Ground.radiusM();
			const auto Start = planet::kArdenValley;
			const auto E = planet::normalized(planet::cross(planet::Vec3d(0.,0.,1.),Start));
			const auto N = planet::cross(Start,E);
			const auto From = [&](double M) { return planet::normalized(Start + (E*1500.-N*M)*(1./R)); };
			double Wet = 0.;
			while (Wet < 1200. && !Ground.sampleAt(From(Wet)).underWater()) { Wet += .5; }
			if (Wet >= 1200.) { GAutoQA.bStageSkipped = true; break; }
			const auto Edge = From(Wet);
			std::vector<planet::NodeId> Nodes;
			std::vector<planet::BankPlant> Plants;
			planet::nodesWithinRange(Edge,R,15,42.,Nodes);
			for (const auto& Node : Nodes) { planet::scatterRushes(Ground,Node,Plants); }
			// A fixed natural foreground. Aim at a flowering group just
			// inside the waterline, leaving open water behind the seed heads.
			auto Subject = Edge;
			double Best = 1.e9;
			int32 Tall = 0;
			for (const auto& Plant : Plants)
			{
				if (Plant.form.variant >= 2) continue;
				++Tall;
				const auto D = planet::normalized(Plant.form.position);
				const auto At = Ground.sampleAt(D);
				const double Depth = At.waterHeightM - At.heightM;
				const double Score = planet::length(D-Edge)*R + 30.*FMath::Abs(Depth-.06)
					+ 7.*FMath::Abs(Plant.form.scale-1.);
				if (Score < Best) { Subject=D; Best=Score; }
			}
			const int32 Case = Spec.Id-219;
			const auto Target = Case == 2 ? Edge : Subject;
			const auto Point = [&](double X, double Y)
			{
				return planet::normalized(Target + (E*X+N*Y)*(1./R));
			};
			auto EyeDir = Case == 0 ? Point(1.46,2.55) : (Case == 1 ? Point(-6.,3.52) : Point(.68,.98));
			auto AimDir = Case == 0 ? Target : (Case == 1 ? Point(4.2,-5.1) : Point(-.59,-.57));
			if (Case != 1 && !FParse::Param(FCommandLine::Get(),TEXT("PriorReedCamera")))
			{
				// Use an opening in the actual population. A fixed camera can
				// end up inside a blade when the neighbouring patches finish.
				// Leave every plant and its wind animation in the frame.
				double BestSight = -1.e9;
				const double Span = Case == 0 ? 2.96 : 1.80;
				for (int32 J=-12; J<=12; ++J)
				{
					const double Yaw = .44 + J*.079;
					const double X = FMath::Sin(Yaw);
					const double Y = FMath::Cos(Yaw);
					const double Side = Case == 0 ? 1. : -1.;
					const auto Lens = Point(Span*X*Side,Span*Y*Side);
					const auto Step = (Target-Lens)*R;
					const auto Sight = planet::normalized(Step);
					double Clearance = 2.;
					for (const auto& Plant : Plants)
					{
						const auto D = (planet::normalized(Plant.form.position)-Lens)*R;
						const double T = FMath::Clamp(planet::dot(D,Sight),0.,Span*(Case==0 ? .70 : .78));
						const double Separation = planet::length(D-Sight*T) - Plant.form.scale*(Plant.form.variant<2 ? .33 : .26);
						Clearance = FMath::Min(Clearance,Separation + .18*T/Span);
					}
					const double Score = FMath::Min(Clearance,.89)-.007*FMath::Abs(J);
					if (Score>BestSight)
					{
						BestSight = Score;
						EyeDir = Lens;
						AimDir = Case == 0 ? Target : Point(.31*X,.31*Y);
					}
				}
			}
			const auto Soil = Ground.sampleAt(EyeDir);
			const auto Water = Ground.sampleAt(Target);
			const double CameraH = FMath::Max(Soil.heightM,Water.waterHeightM) + (Case == 0 ? .88 : (Case == 1 ? 2.44 : .86));
			const double LookH = Water.waterHeightM + (Case == 0 ? .78 : (Case == 1 ? 1.3 : .064));
			SetCameraLook(Planet->FromPlanetM(EyeDir*(R+CameraH)),Planet->FromPlanetM(AimDir*(R+LookH)),
				PlanetUnreal::Direction(EyeDir), Case == 0 ? 42.f : (Case == 1 ? 74.f : 67.f));
			if (AHUD* Overlay = Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.bActionOk = Tall>0 && Water.waterHeightM>1. && FMath::Abs(Water.heightM-Water.waterHeightM)<.4;
			GAutoQA.ActiveNote = FString::Printf(TEXT("Valehaven inlet %.2fm / %d tall, %d low, target depth %.3fm"),
				Water.waterHeightM,Tall,static_cast<int32>(Plants.size())-Tall,Water.waterHeightM-Water.heightM);
			break;
		}
		case 193: case 194:
		{
			UnseatIfPiloting();
			const bool bRiver = Spec.Id == 193;
			planet::Vec3d Dry, Across;
			planet::RiverBank Reach;
			if (!(bRiver ? planet::findFlowingBank(Planet->Terrain(),SiteDir,Reach) : FindCoast(Dry,Across)))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			if (bRiver)
			{
				Dry = Reach.dry;
				Across = Reach.towardWater;
				UE_LOG(LogAutoQA,Display,TEXT("[river] %.2f m at %.7f %.7f %.7f bank slope %.2f deg"),
					Reach.waterHeightM,Dry.x,Dry.y,Dry.z,Reach.slopeDeg);
			}
			const auto& Ground = Planet->Terrain();
			const double R = Ground.radiusM();
			const auto Way = [&](double Metres)
			{
				return planet::normalized(Dry + Across*(Metres/R));
			};
			// Isolate the bank in the full-resolution height field, then stand
			// a metre back. A broad reach and a dry bar need different offsets.
			double Retreat=0., Advance=.5;
			for (; Advance<410. && !Ground.sampleAt(Way(Advance)).underWater(); Advance+=.5) { Retreat=Advance; }
			if (Advance>=410.)
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			for (int I=0; I<7; ++I)
			{
				const double Test = (Retreat+Advance)*.5;
				if (Ground.sampleAt(Way(Test)).underWater()) { Advance=Test; }
				else { Retreat=Test; }
			}
			const auto Shore = Way(Retreat);
			// Only wet ocean samples carry sea level. Keep the dry side
			// for the camera and measure the interface on the wet side.
			const auto Edge = Ground.sampleAt(Way(Advance));
			const auto Foot = Way(Retreat-1.26);
			const auto Along = planet::normalized(planet::cross(Shore,Across));
			const auto Ahead = planet::normalized(Across*.584-Along*.81);
			const FVector At = Planet->FromPlanetM(Foot*(R+Ground.heightAt(Foot)+(bRiver ? 1.14 : .83)));
			const FVector Up = PlanetUnreal::Direction(Foot);
			SetCameraLook(At,At+PlanetUnreal::Direction(Ahead)*960.-Up*(bRiver ? 390. : 213.),Up,65.f);
			planet::Vec3d Current{};
			if (bRiver) { Ground.riverAt(Way(Advance+1.7),&Current); }
			GAutoQA.bActionOk = Edge.waterHeightM > -.1 && FMath::Abs(Edge.heightM-Edge.waterHeightM)<.05 &&
				(bRiver ? Edge.waterHeightM>.1 && planet::length(Current)>.10 : Edge.waterHeightM<=.1);
			GAutoQA.ActiveNote = FString::Printf(TEXT("%s / %.2f m level, %.3f m from wet edge, %.2f m/s flow"),
				bRiver ? TEXT("Arden river") : TEXT("Arden tide"),Edge.waterHeightM,Edge.heightM-Edge.waterHeightM,
				planet::length(Current));
			break;
		}
		case 288: case 289: case 290: case 291:
		{
			auto* Town=FindSiteByMatch(TEXT("mos_karran"));
			APlanetActor* Kharis=LandableWorlds.FindRef(FSpaceSystem::Kharis);
			if (!Town || !Kharis) { GAutoQA.bStageSkipped=true; break; }
			UnseatIfPiloting();
			Town->SetShown(true);
			GAutoQA.ActiveBody=Kharis;
			// Both ends of each sightline are in survey metres above the
			// actual planet, not the zero plane used to position the city.
			const FVector From[]={{521.,49.2,1.68},{546.,57.,1.86},{-507.,-217.,21.7},{389.,-823.,485.}};
			const FVector Target[]={{469.,41.,2.3},{538.,79.,1.64},{-409.,-157.,5.},{114.,-219.,1.}};
			const float Lens[]={69.f,66.f,59.f,74.f};
			const int32 Slot=Spec.Id-288;
			auto At=[&](FVector XY)
			{
				const auto Floor=Kharis->GroundUnder(Town->ToWorld({XY.X,XY.Y,0.}));
				return Floor+Kharis->UpAt(Floor)*(XY.Z*100.);
			};
			const FVector Eye=At(From[Slot]), Goal=At(Target[Slot]);
			SetCameraLook(Eye,Goal,Kharis->UpAt(Eye),Lens[Slot]);
			if (AHUD* Overlay=Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy=Overlay;
				Overlay->bShowHUD=false;
			}
			TInlineComponentArray<UHierarchicalInstancedStaticMeshComponent*> Batches(Town);
			int32 Pieces=0, Groups=0, Invalid=0, Grounded=0;
			double WorstGap=0.;
			for (const auto* Batch:Batches)
			{
				if (!Batch || !Batch->ComponentHasTag(TEXT("KarrisCaravan"))) { continue; }
				++Groups;
				if (!Batch->IsRegistered() || !Batch->GetStaticMesh()) { ++Invalid; continue; }
				const FBox Box=Batch->GetStaticMesh()->GetBoundingBox();
				// Check the original mesh floor even under -PriorYardBounds.
				const FVector Bottom(Box.GetCenter().X,Box.GetCenter().Y,0.);
				for (int32 I=0; I<Batch->GetInstanceCount(); ++I)
				{
					++Pieces;
					FTransform Pose;
					if (!Batch->GetInstanceTransform(I,Pose,true) || Pose.ContainsNaN()) { ++Invalid; continue; }
					const FVector Footprint=Pose.TransformPosition(Bottom);
					const double Gap=(Footprint-Kharis->GroundUnder(Footprint)).Dot(Kharis->UpAt(Footprint));
					WorstGap=FMath::Max(Gap,WorstGap);
					Grounded+=Gap<12. && Gap> -75. ? 1 : 0;
				}
			}
			const bool bControl=FParse::Param(FCommandLine::Get(),TEXT("PriorCaravans"))
				|| FParse::Param(FCommandLine::Get(),TEXT("NoCaravanYards"));
			GAutoQA.bActionOk=!Eye.ContainsNaN() && Invalid==0 &&
				(bControl ? Pieces==0 : Pieces>120 && Groups>4 && Grounded==Pieces && WorstGap<12.);
			GAutoQA.ActiveNote=FString::Printf(TEXT("caravan=%d fittings=%d groups=%d grounded=%d invalid=%d air=%.1fcm survey=(%.1f,%.1f) height=%.2fm"),
				GAutoQA.bActionOk, Pieces,Groups,Grounded,Invalid,WorstGap,From[Slot].X,From[Slot].Y,From[Slot].Z);
			break;
		}
		case 272: case 273: case 274: case 275:
		{
			DesertPass(0.,true);
			break;
		}
		case 400: case 401: case 402: case 403: case 404:
		case 405: case 406: case 407: case 408: case 409:
		{
			// Terrain-relative lenses at surveyed layer 37 outcrops. Keep
			// anchors independent of the current mesh LOD and rock settings.
			UnseatIfPiloting();
			struct FCliffLens { double East, North, Rise, WallE, WallN, Lift; float HFov; };
			constexpr FCliffLens Lenses[]={
				{10149.957,1346.197,1.72,10240.942,1422.938,-9.,77.f},
				{9123.777,744.542,1.72,9072.219,771.130,-8.,84.f},
				{9977.279,1975.175,1.72,9920.585,1962.864,-6.,78.f},
				{10187.,1362.,118.,10240.942,1422.938,-10.,70.f},
				{10364.,1027.,620.,9505.294,1406.058,75.,72.f},
				{1296.822,667.028,1.72,1211.413,584.163,-11.,76.f},
				{-158.126,1691.649,1.72,-118.985,1777.114,-13.,74.f},
				{1250.,630.,57.,1211.413,584.163,-10.,74.f},
				{-327.,1578.,182.,-118.985,1777.114,-7.,70.f},
				{427.,862.,586.,-118.985,1777.114,38.,69.f}};
			const auto Lens=Lenses[Spec.Id-400];
			const bool bRift=Spec.Id>=405;
			auto* Land=bRift ? LandableWorlds.FindRef(FSpaceSystem::Kharis).Get() : Planet.Get();
			if (!Land) { GAutoQA.bStageSkipped=true; break; }
			const auto& Terrain=Land->Terrain();
			const double Radius=Terrain.radiusM();
			const auto Origin=bRift ? planet::normalized(SpaceSurfaceDetail::Lens(370).Station) : planet::kArdenValley;
			const auto East=planet::normalized(planet::cross({0.,0.,1.},Origin));
			const auto North=planet::cross(Origin,East);
			const auto Start=planet::normalized(Origin*Radius+East*Lens.East+North*Lens.North);
			const auto Wall=planet::normalized(Origin*Radius+East*Lens.WallE+North*Lens.WallN);
			const auto Foot=Terrain.sampleAt(Start);
			const double Floor=FMath::Max(Foot.heightM,Foot.waterHeightM);
			const double Face=Terrain.heightAt(Wall);
			const FVector Eye=Land->FromPlanetM(Start*(Radius+Floor+Lens.Rise));
			const FVector Target=Land->FromPlanetM(Wall*(Radius+Face+Lens.Lift));
			GAutoQA.ActiveBody=Land;
			GAutoQA.LowestPass=Lens.Rise;
			GAutoQA.bActionOk=!Eye.ContainsNaN() && !Target.ContainsNaN() && (Target-Eye).Size()>1000.;
			GAutoQA.ActiveNote=FString::Printf(TEXT("%s wall %.1fm base %.1fm rise %.2fm range %.2fm HFOV %.0f"),
				bRift ? TEXT("Karris") : TEXT("Arden"),Face,Floor,Lens.Rise,(Target-Eye).Size()*.01,Lens.HFov);
			SetCameraLook(Eye,Target,PlanetUnreal::Direction(Start),Lens.HFov);
			if (AHUD* Overlay=Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy=Overlay;
				Overlay->bShowHUD=false;
			}
			break;
		}
		case 396: case 397: case 398: case 399:
		{
			UnseatIfPiloting();
			auto* Land=Planet.Get();
			if (!Land || Land->Terrain().params().terrainKind!=planet::EPlanetTerrainKind::Earthlike)
			{
				GAutoQA.bStageSkipped=true;
				GAutoQA.ActiveNote=TEXT("Arden grove survey needs Home");
				break;
			}
			const auto& Terrain=Land->Terrain();
			struct FCanopyLens { int32 Station; double Rise,Heading,Depression; };
			constexpr FCanopyLens Lenses[]={
				{375,1300.,60.,14.},{375,3700.,55.,45.},
				{376,3700.,140.,45.},{344,2450.,195.,28.}};
			const auto Lens=Lenses[Spec.Id-396];
			const auto Radial=[&]() -> planet::Vec3d
			{
				if (Lens.Station!=344) { return planet::normalized(SpaceSurfaceDetail::Lens(Lens.Station).Station); }
				const auto A=planet::kArdenValley;
				const auto E=planet::normalized(planet::cross({0.,0.,1.},A));
				const auto N=planet::cross(A,E);
				return planet::normalized(A*Terrain.radiusM()+E*8400.-N*2100.);
			}();
			const auto East=planet::normalized(planet::cross({0.,0.,1.},Radial));
			const auto North=planet::cross(Radial,East);
			const double Bearing=FMath::DegreesToRadians(Lens.Heading);
			const auto Forward=planet::normalized(East*FMath::Sin(Bearing)+North*FMath::Cos(Bearing));
			const auto Foot=Terrain.sampleAt(Radial);
			const double Floor=FMath::Max(Foot.heightM,Foot.waterHeightM);
			const auto Eye=Land->FromPlanetM(Radial*(Terrain.radiusM()+Floor+Lens.Rise));
			const auto Up=PlanetUnreal::Direction(Radial);
			const auto Look=PlanetUnreal::Direction(Forward)-Up*FMath::Tan(FMath::DegreesToRadians(Lens.Depression));
			GAutoQA.ActiveBody=Land;
			GAutoQA.LowestPass=Lens.Rise;
			const bool bRequested=FParse::Param(FCommandLine::Get(),TEXT("ArdenGrove"))
				|| FParse::Param(FCommandLine::Get(),TEXT("ArdenCrowns"));
			GAutoQA.bActionOk=!Eye.ContainsNaN() && !Look.ContainsNaN() && (!bRequested || Land->GroveEnabled());
			GAutoQA.ActiveNote=FString::Printf(TEXT("Arden #%d %.0fm yaw %.0f pitch -%.0f HFOV 66 floor=%.4fm grove=%d"),
				Lens.Station,Lens.Rise,Lens.Heading,Lens.Depression,Floor,int32(Land->GroveEnabled()));
			SetCameraLook(Eye,Eye+100000.*Look,Up,66.f);
			int32 GrassMode=0;
			if (FParse::Value(FCommandLine::Get(),TEXT("ArdenGrassLOD="),GrassMode) && GrassMode>0)
			{
				FIntPoint Pixels(0,0);
				if (Player) { Player->GetViewportSize(Pixels.X,Pixels.Y); }
				Land->SetGrassSurvey(Camera->GetActorTransform(),66.f,Pixels,false);
			}
			if (AHUD* Overlay=Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy=Overlay;
				Overlay->bShowHUD=false;
			}
			break;
		}
		case 393: case 394: case 395:
		{
			UnseatIfPiloting();
			auto* Land = LandableWorlds.FindRef(FSpaceSystem::Pelagos).Get();
			if (!Land || Land->Terrain().params().terrainKind != planet::EPlanetTerrainKind::Ocean)
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("Pelagos island survey needs the Ocean world");
				break;
			}
			const auto& Terrain = Land->Terrain();
			// Hold the radial of the real #381 tide-line lens, looking north-west.
			// Compare rise only. FOV is horizontal, the local camera pitch is -8 degrees.
			const auto Radial = planet::normalized(SpaceSurfaceDetail::Lens(381).Station);
			const auto East = planet::normalized(planet::cross({0.,0.,1.},Radial));
			const auto North = planet::cross(Radial,East);
			const auto Forward = planet::normalized(North-East);
			constexpr double Heights[] = {400.,1000.,2300.};
			const double Rise = Heights[Spec.Id-393];
			const auto Foot = Terrain.sampleAt(Radial);
			const double Floor = FMath::Max(Foot.heightM,Foot.waterHeightM);
			const auto Eye = Land->FromPlanetM(Radial*(Terrain.radiusM()+Floor+Rise));
			const auto Up = PlanetUnreal::Direction(Radial);
			const auto Look = PlanetUnreal::Direction(Forward)-Up*FMath::Tan(FMath::DegreesToRadians(8.));
			GAutoQA.ActiveBody = Land;
			GAutoQA.LowestPass = Rise;
			const bool bRequested = FParse::Param(FCommandLine::Get(), TEXT("PelagosCanopy"));
			GAutoQA.bActionOk = !Eye.ContainsNaN() && !Look.ContainsNaN()
				&& (!bRequested || Land->IslandCanopyEnabled());
			GAutoQA.ActiveNote = FString::Printf(TEXT("Pelagos NW 315 pitch -8 HFOV 88 base=%.3fm camera=%.1fm crowns=%d"),
				Floor,Rise,int32(Land->IslandCanopyEnabled()));
			SetCameraLook(Eye,Eye+100000.*Look,Up,88.f);
			break;
		}
		case 382: case 383: case 384: case 385:
		case 389: case 390: case 391: case 392:
		case 344: case 345: case 346: case 347: case 348: case 349: case 350: case 351:
		{
			// Fixed lines of sight through the default lidar banks. Keep the
			// same summit across a receding approach. No test-only lighting,
			// forced LOD, weather override or temporary hiding of trees.
			UnseatIfPiloting();
			struct FVista { double East, North, TopEast, TopNorth, Eye, Aim; float Lens; };
			const FVista Vistas[]={
				{8400.,-2100.,9883.,2465.,1.72,.42,88.f},
				{8400.,-2100.,9883.,2465.,645.,.56,67.f},
				{8400.,-2100.,9883.,2465.,8700.,.77,71.f},
				{2100.,8400.,-869.,11369.,184.,.57,77.f},
				{1250.,3250.,9883.,2465.,1930.,.58,59.f},
				{14700.,14700.,15872.,11296.,2.08,.47,81.f},
				{14700.,14700.,15872.,11296.,476.,.64,62.f},
				{14700.,14700.,15872.,11296.,6200.,.82,69.f}
			};
			const bool bField=Spec.Id>=382;
			const bool bIce=!bField && Spec.Id>=349;
			FVista V=Vistas[bField ? 0 : Spec.Id-344];
			double Pitch=0.;
			if (bField)
			{
				// Hold the ground point and azimuth from #344. Only raise the
				// observer and tip the lens, revealing spaces hidden at eye level.
				constexpr double Lenses[][2]={{1.72,5.6},{28.,18.},{101.,56.},{345.,32.},
					{1000.,32.},{400.,32.},{100.,32.},{1000.,35.5}};
				const int32 Index=Spec.Id<389 ? Spec.Id-382 : Spec.Id-389+4;
				V.Eye=Lenses[Index][0];
				Pitch=Lenses[Index][1];
			}
			auto* Land=bIce ? LandableWorlds.FindRef(FSpaceSystem::Vesper).Get() : Planet.Get();
			if (!Land) { GAutoQA.bStageSkipped=true; break; }
			const auto& T=Land->Terrain();
			const auto R=T.radiusM();
			const auto Origin=planet::kArdenValley;
			const auto East=planet::normalized(planet::cross(planet::Vec3d(0.,0.,1.),Origin));
			const auto North=planet::cross(Origin,East);
			const auto Start=planet::normalized(Origin*R+East*V.East+North*V.North);
			const auto Top=planet::normalized(Origin*R+East*V.TopEast+North*V.TopNorth);
			const auto Foot=T.sampleAt(Start);
			const double ValleyFloor=FMath::Max(Foot.heightM,Foot.waterHeightM);
			const double Summit=T.heightAt(Top);
			const auto Eye=Land->FromPlanetM(Start*(R+ValleyFloor+V.Eye));
			FVector Look=Land->FromPlanetM(Top*(R+ValleyFloor+(Summit-ValleyFloor)*V.Aim));
			if (bField)
			{
				const FVector Up=PlanetUnreal::Direction(Start);
				const FVector Course=FVector::VectorPlaneProject(Look-Eye,Up).GetSafeNormal();
				Look=Eye+100000.*(Course-Up*FMath::Tan(FMath::DegreesToRadians(Pitch)));
			}
			GAutoQA.ActiveBody=Land;
			GAutoQA.LowestPass=V.Eye;
			GAutoQA.bActionOk=!Eye.ContainsNaN() && !Look.ContainsNaN() && Summit>ValleyFloor+580.;
			GAutoQA.ActiveNote=FString::Printf(TEXT("%s range=%.0fm base=%.1fm summit=%.1fm camera=%.2fm"),
				bIce ? TEXT("Vesper") : TEXT("Arden"),planet::length(Top-Start)*R,ValleyFloor,Summit,V.Eye);
			SetCameraLook(Eye,Look,PlanetUnreal::Direction(Start),V.Lens);
			int32 GrassMode = 0;
			const bool bExtend = FParse::Param(FCommandLine::Get(), TEXT("FullFrameGrass"));
			if ((bField || Spec.Id == 344) && (bExtend || FParse::Param(FCommandLine::Get(), TEXT("FieldFrustum")) || FParse::Param(FCommandLine::Get(), TEXT("FieldControl")) || FParse::Value(FCommandLine::Get(), TEXT("ArdenGrassLOD="), GrassMode)))
			{
				FIntPoint Pixels(0,0);
				if (Player) { Player->GetViewportSize(Pixels.X, Pixels.Y); }
				Land->SetGrassSurvey(Camera->GetActorTransform(), V.Lens, Pixels, bExtend);
			}
			if (Spec.Id==392)
			{
				// A fixed-camera population is not a valid moving reference.
				GAutoQA.bActionOk &= GrassMode>=1 && GrassMode<=3 && !bExtend;
				MeadowPass(0.,INDEX_NONE);
			}
			if (AHUD* Overlay=Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy=Overlay;
				Overlay->bShowHUD=false;
			}
			break;
		}
		case 336: case 337: case 338: case 339: case 340: case 341: case 342: case 343:
			UnseatIfPiloting();
			SurveyGlobe(0.,true);
			break;
		case 252: case 253: case 254: case 255:
			UnseatIfPiloting();
			Aerial(0.,true);
			break;
		case 195: case 196:
		case 142: case 143: case 144: case 145:
		{
			UnseatIfPiloting();
			const auto Marine = Planet->Climate();
			const auto Air = planet::weatherFrame(Marine,World->GetTimeSeconds());
			const auto Low = Marine.lowCentre;
			if (planet::length(Low) < .9) { GAutoQA.bStageSkipped = true; break; }
			const double C = FMath::Cos(Air.turn), S = FMath::Sin(Air.turn);
			const planet::Vec3d Focus(Low.x*C-Low.y*S,Low.x*S+Low.y*C,Low.z);
			const auto East = planet::normalized(planet::cross(planet::Vec3d(0.,0.,1.),Focus));
			const auto North = planet::cross(Focus,East);
			const bool bFromAbove = Spec.Id <= 143;
			const double Altitude = Spec.Id == 142 ? 253000. : Spec.Id == 143 ? 12990. : Spec.Id == 144 ? 960. :
				Spec.Id == 195 ? 5.8 : Spec.Id == 196 ? 304. : 110.;
			const double Offset = Spec.Id == 143 ? -24100. : (Spec.Id == 145 || Spec.Id >= 195) ? -19200. : 0.;
			const auto Surface = planet::normalized(Focus + North*(Offset/Marine.radiusM));
			const FVector At = Planet->FromPlanetM(Surface * (Marine.radiusM+Altitude));
			const FVector Up = PlanetUnreal::Direction(Surface);
			const FVector MarineNorth = PlanetUnreal::Direction(North);
			const FVector Aim = Spec.Id == 142 ? Planet->GetActorLocation() :
				At + 840000.*(MarineNorth + Up*(bFromAbove ? -.42 : Spec.Id == 195 ? -.166 : Spec.Id == 196 ? -5.12 : .074));
			SetCameraLook(At, Aim, Spec.Id == 142 ? MarineNorth : Up, Spec.Id == 142 ? 93.f : 78.f);
			GAutoQA.ActiveNote = FString::Printf(TEXT("Arden western low, %.0f m altitude %.1f km from eye"), Altitude,Offset*.001);
			break;
		}
		case 107: case 108: case 109:
		{
			UnseatIfPiloting();
			const double AltitudeM = Spec.Id == 107 ? 1440. : (Spec.Id == 108 ? 3340. : 9940.);
			const FVector At = Planet->FromPlanetM(OutpostDir * (Planet->Terrain().radiusM() + AltitudeM));
			const FVector Above = Planet->UpAt(At);
			const double Vertical = Spec.Id == 107 ? -.09 : (Spec.Id == 108 ? .068 : -.37);
			const FVector Aim = At + 110000.*(PlanetUnreal::Direction(OutpostNorth) + Above*Vertical);
			SetCameraLook(At, Aim, Above, 76.f);
			GAutoQA.ActiveNote = FString::Printf(TEXT("Valehaven sky at %.0f m"), AltitudeM);
			break;
		}
		case 110:
		{
			UnseatIfPiloting();
			const auto Light = planet::normalized(SunPlanetM);
			const auto Side = planet::normalized(planet::cross(Light, planet::Vec3d(0.,0.,1.)));
			const auto Dir = planet::normalized(Light*.645 + Side*.764);
			const FVector At = Planet->FromPlanetM(Dir * (3.*Planet->Terrain().radiusM()));
			SetCameraLook(At, Planet->GetActorLocation(), PlanetUnreal::Direction(planet::cross(Side, Dir)), 72.f);
			GAutoQA.ActiveNote = TEXT("Arden weather systems, terminator and whole globe");
			break;
		}
		case 105:
		case 30: // 30_arden_meadow_grass
		{
			const planet::Vec3d MeadowDir = FindClearing(OutpostDir, OutpostNorth, 18.0);
			const planet::Vec3d LookFlat = planet::normalized(OutpostNorth - MeadowDir * planet::dot(OutpostNorth, MeadowDir));
			const double H = Planet->Terrain().heightAt(MeadowDir);
			const auto MeadowSample = Planet->Terrain().sampleAt(MeadowDir);
			UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] CLEARING #30 height=%.2f site=%.3f water=%.2f"),
				H, Planet->Terrain().siteAt(MeadowDir), MeadowSample.waterHeightM);
			const FVector CamCm = PlanetUnreal::Position(MeadowDir * (Planet->Terrain().radiusM() + H + 1.8));
			const FVector Up = Planet->UpAt(CamCm);
			const FVector LookCm = CamCm + PlanetUnreal::Direction(LookFlat) * 4000.0 - Up * 700.0;
			SetCameraLook(CamCm, LookCm, Up, 62.f);
			GAutoQA.ActiveNote = TEXT("Arden River Valley Meadows — near & far grass continuity");
			break;
		}
		case 246: case 247: case 248: case 249:
		{
			UnseatIfPiloting();
			planet::Vec3d Dir, LookFlat;
			FString Diag;
			FindSunlitBiomeSpot(Planet, SunPlanetM, planet::ERuntimeBiomeId::Arden_ConiferHighlands,
				true, false, 0xA031ull, Dir, LookFlat, Diag, Spec.Id == 249);
			const auto& Ground = Planet->Terrain();
			const double R = Ground.radiusM();
			const auto Biomes = FPlanetBiomeRuntime::GetBiomeRegistry();
			std::vector<planet::NodeId> Nodes;
			std::vector<planet::ForestFloorItem> Floor;
			planet::nodesWithinRange(Dir,R,planet::levelForEdgeLength(R,19.),16.,Nodes);
			for (const auto& Node : Nodes)
			{
				const auto Middle = planet::nodeCenterDirection(Node);
				const bool bPines = Biomes && Biomes->resolveAt(Ground, Middle, Ground.sampleAt(Middle,3.),
					Ground.slopeDegAt(Middle,6.)).primary == planet::ERuntimeBiomeId::Arden_ConiferHighlands;
				planet::scatterForestFloor(Ground,Node,bPines,Floor);
			}
			// Pick the same specimen even in an A/B capture with the layer disabled.
			const uint32 Wanted[] = {planet::FallenCone,planet::OakLeaves,planet::MapleLeaves,planet::Sorrel};
			const int32 Slot = Spec.Id-246;
			auto Root = Dir*(R+Ground.heightAt(Dir));
			double Best = 1.e9;
			int32 Matches = 0;
			for (const auto& Item : Floor)
			{
				const auto& Form = Item.form;
				if (Form.variant != Wanted[Slot]) continue;
				++Matches;
				const auto Normal = planet::toDouble(Form.up);
				const double Score = planet::length(planet::normalized(Form.position)-Dir)*R
					+ 10.*(1.-planet::dot(Dir,Normal)) - 5.*Form.scale;
				if (Score < Best) { Best=Score; Root=Form.position; }
			}
			const double BackM[] = {.43,.51,.36,1.81};
			const double EyeM[] = {.30,.21,.53,1.13};
			const double TargetM[] = {.016,.051,.008,.28};
			const float Lens[] = {49.f,43.f,55.f,72.f};
			const auto Eye = Root+Dir*EyeM[Slot]-LookFlat*BackM[Slot];
			SetCameraLook(Planet->FromPlanetM(Eye), Planet->FromPlanetM(Root+Dir*TargetM[Slot]),
				PlanetUnreal::Direction(Dir), Lens[Slot]);
			if (AHUD* Overlay = Player ? Player->GetHUD() : nullptr; Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.bActionOk = Matches > 0;
			GAutoQA.ActiveNote = FString::Printf(TEXT("Arden woodland %d specimens of %d, %s"),
				Matches, static_cast<int32>(Floor.size()), *Diag);
			break;
		}
		case 106:
		case 31: // 31_arden_conifer_forest
		{
			planet::Vec3d Dir, LookFlat;
			FString Diag;
			const bool bForestFloor = Spec.Id == 106;
			FindSunlitBiomeSpot(Planet, SunPlanetM, planet::ERuntimeBiomeId::Arden_ConiferHighlands,
				true, false, 0xA031ull, Dir, LookFlat, Diag, bForestFloor);
			const double H = Planet->Terrain().heightAt(Dir);
			const FVector CamCm = Planet->FromPlanetM(Dir * (Planet->Terrain().radiusM() + H + (bForestFloor ? 1.26 : 2.2)));
			const FVector Up = Planet->UpAt(CamCm);
			const FVector LookCm = CamCm + PlanetUnreal::Direction(LookFlat) * 4000.0 - Up * (bForestFloor ? 687.0 : 220.0);
			SetCameraLook(CamCm, LookCm, Up, 62.f);
			GAutoQA.ActiveNote = FString::Printf(TEXT("Arden Conifer Highlands forest floor (%s)"), *Diag);
			break;
		}
		case 190: case 191:
		case 32: // 32_arden_foothill_tall_grass
		{
			planet::Vec3d Dir, LookFlat;
			FString Diag;
			FindSunlitBiomeSpot(Planet, SunPlanetM, planet::ERuntimeBiomeId::Arden_FoothillFarmland, false, true, 0xA032ull, Dir, LookFlat, Diag);
			if (Spec.Id == 190 || Spec.Id == 191)
			{
				PlaceWalkerOnBodyTerrain(Planet,Dir,LookFlat,-12.);
				Walker->SetFirstPerson(false);
				GAutoQA.Meadow = FMeadowTake{};
				GAutoQA.ActiveNote = Diag;
				break;
			}
			const double H = Planet->Terrain().heightAt(Dir);
			const FVector CamCm = PlanetUnreal::Position(Dir * (Planet->Terrain().radiusM() + H + 1.8));
			const FVector Up = Planet->UpAt(CamCm);
			const FVector LookCm = CamCm + PlanetUnreal::Direction(LookFlat) * 4000.0 - Up * 550.0;
			SetCameraLook(CamCm, LookCm, Up, 62.f);
			GAutoQA.ActiveNote = FString::Printf(TEXT("Arden Foothill Farmland tall grass (%s)"), *Diag);
			break;
		}
		case 33: // 33_arden_shoreline_water
		{
			planet::Vec3d WaterDir = OutpostDir;
			planet::Vec3d TowardWater = OutpostNorth;
			const bool bGotWater = FindRiver(WaterDir, TowardWater) || FindCoast(WaterDir, TowardWater);
			const double H = FMath::Max(Planet->Terrain().heightAt(WaterDir), 0.5);
			for (double DistanceM : {-12., 0., 6., 15., 45.})
			{
				const auto Spot = planet::normalized(WaterDir + TowardWater * (DistanceM / Planet->Terrain().radiusM()));
				const auto Sample = Planet->Terrain().sampleAt(Spot);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] RIVER #33 d=%.1f eye=%.2f ground=%.2f water=%.2f bank=%.2f"),
					DistanceM, H + 1.89, Sample.heightM, Sample.waterHeightM, Sample.riverDistanceM);
			}
			// Frame both sides of the waterline. Looking straight across
			// the channel from the bank cropped out the bank itself.
			const auto Along = planet::normalized(planet::cross(WaterDir, TowardWater));
			const auto Look = planet::normalized(TowardWater*.51 + Along*.86);
			const FVector CamCm = PlanetUnreal::Position(WaterDir * (Planet->Terrain().radiusM() + H + 1.89));
			const FVector Up = Planet->UpAt(CamCm);
			const FVector LookCm = CamCm + PlanetUnreal::Direction(Look) * 2400.0 - Up * 387.0;
			SetCameraLook(CamCm, LookCm, Up, 74.f);
			GAutoQA.ActiveNote = bGotWater ? TEXT("Arden shoreline / river water transition") : TEXT("Arden shoreline fallback");
			break;
		}
		case 34: // 34_vesper_and_cinder_wilds
		{
			APlanetActor* Vesper = LandableWorlds.FindRef(FSpaceSystem::Vesper);
			GAutoQA.ActiveBody = Vesper ? Vesper : Planet.Get();
			if (Vesper)
			{
				planet::Vec3d Dir, LookFlat;
				FString Diag;
				FindSunlitBiomeSpot(Vesper, SunPlanetM, planet::ERuntimeBiomeId::Vesper_GlacierIce, false, false, 0xA034ull, Dir, LookFlat, Diag);
				const double H = Vesper->Terrain().heightAt(Dir);
				const FVector CamCm = Vesper->FromPlanetM(Dir * (Vesper->Terrain().radiusM() + H + 5.0));
				const FVector Up = Vesper->UpAt(CamCm);
				const FVector LookCm = CamCm + PlanetUnreal::Direction(LookFlat) * 5000.0 - Up * 250.0;
				SetCameraLook(CamCm, LookCm, Up, 64.f);
				GAutoQA.ActiveNote = FString::Printf(TEXT("Vesper alpine snow peaks & clouds (%s)"), *Diag);
			}
			else
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("SKIPPED: Vesper missing");
			}
			break;
		}
		case 68: case 69: case 70:
		case 71: case 72: case 73:
		case 86: case 87: case 88:
		case 232: case 233: case 234: case 235:
		case 700: case 701: case 702: case 703:
		case 704: case 705: case 706: case 707: case 708: case 709:
		case 710: case 711:
		case 736: case 737: case 738: case 739:
		case 760: case 761: case 762: case 763:
		case 768: case 769:
		case 755: case 756:
		case 35:
		case 36:
		case 37:
		case 38:
		case 39:
		case 40:
		{
			if (!Outpost || Outpost->Pads().IsEmpty())
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			UnseatIfPiloting();
			Outpost->SetShown(true);
			Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
			if ((Spec.Id <= 36 || Spec.Id >= 68) && !FSpaceHoldTake::IsGuard(Spec.Id) && !FSpaceCrewTake::IsClip(Spec.Id))
			{
				const FVector At = Ship->FromShipM(FVector(-10.0, 12.0, -1.45));
				PlaceWalkerOnSiteFloor(Outpost, Planet, At, Ship->GetActorForwardVector(),
					FSpaceMotionTake::FirstPerson(Spec.Id) || FSpaceHoldTake::FirstPerson(Spec.Id));
				GAutoQA.ActiveNote = TEXT("Player on the pad");
				if (FSpaceWardrobeTake::IsScenario(Spec.Id))
				{
					GAutoQA.WardrobeTake.Start(Spec.Id, *Outpost, At + Ship->GetActorRightVector() * 520., Ship->GetActorForwardVector(), Ship->GetActorUpVector());
					GAutoQA.ActiveNote = TEXT("Eight people in a row");
				}
				else if (FSpaceHoldTake::IsScenario(Spec.Id))
				{
					GAutoQA.HoldTake.Start(Spec.Id, At, Ship->GetActorForwardVector(), Ship->GetActorUpVector());
					GAutoQA.ActiveNote = TEXT("Weapon in the hands");
					if (FSpaceHoldTake::FirstPerson(Spec.Id)) { break; }
				}
				else if (Spec.Id >= 68)
				{
					GAutoQA.MotionTake.Start(Spec.Id, At, Ship->GetActorForwardVector(), Ship->GetActorUpVector());
					GAutoQA.ActiveNote = TEXT("Full body on level ground");
					if (FSpaceMotionTake::FirstPerson(Spec.Id)) { break; }
				}
			}
			else
			{
				const TCHAR* Roles[] = {TEXT("dock_master"), TEXT("trader"), TEXT("mechanic"), TEXT("guard")};
				const FString Wanted = FSpaceHoldTake::IsGuard(Spec.Id) ? TEXT("guard") : Spec.Id == 760 ? TEXT("guard") : Spec.Id == 768 ? TEXT("dock_master") : Spec.Id == 739 || Spec.Id == 762 ? TEXT("trader") : FSpaceCrewTake::IsClip(Spec.Id) ? TEXT("mechanic") : Roles[Spec.Id - 37];
				// (For a habit at a bench or a counter: anybody who is at one, and of that trade only if nobody is.)
				const uint32 Place = Spec.Id == 738 ? ESpaceSmartSlotKind::StandWorkbenchRepair : Spec.Id == 739 || Spec.Id == 762 ? ESpaceSmartSlotKind::StandVendorCounter : 0u;
				for (AActor* Actor : Outpost->Folk())
				{
					ASpaceNpc* Npc = Cast<ASpaceNpc>(Actor);
					if (!IsValid(Npc) || Npc->IsDead() || Npc->IsAway()) { continue; }
					const bool bAtPlace = Place && Npc->IsArrivedAtSmartSlot() && (Npc->GetActiveSmartClaim().SlotKindMask & Place);
					if (bAtPlace || Npc->Trade() == Wanted) { GAutoQA.Resident = Npc; }
					if (bAtPlace || (!Place && GAutoQA.Resident == Npc)) { break; }
				}
				ASpaceNpc* Subject = GAutoQA.Resident.Get();
				if (!Subject)
				{
					GAutoQA.ActiveNote = TEXT("No resident for ") + Wanted;
					GAutoQA.bStageSkipped = true;
					break;
				}
				const FVector Face = Subject->GetActorForwardVector();
				// A fight wants some room. The camera moves round the guard, so the player stands clear of it.
				PlaceWalkerOnSiteFloor(Outpost, Planet, Subject->FloorPoint() + Face * (FSpaceHoldTake::IsGuard(Spec.Id) ? 900.0 : FSpaceCrewTake::IsClip(Spec.Id) ? 1400.0 : 360.0), -Face, true);
				if (FSpaceCrewTake::IsClip(Spec.Id)) { GAutoQA.CrewTake = FSpaceCrewTake(); }
				if (FSpaceCrewTake::IsFace(Spec.Id))
				{
					const auto Above = PlanetUnreal::ToPlanetPosition(Outpost->GetActorUpVector() * 100.);
					const auto Way = planet::normalized(SunPlanetM);
					const auto Level = planet::normalized(Way - Above * planet::dot(Way, Above));
					GAutoQA.BeforeQuarterSun = SunPlanetM;
					SunPlanetM = (Level * FMath::Cos(-.45) + Above * FMath::Sin(-.45)) * planet::length(SunPlanetM);
				}
				if (FSpaceHoldTake::IsGuard(Spec.Id))
				{
					GAutoQA.HoldTake.Start(Spec.Id, Subject->FloorPoint(), Face, Outpost->GetActorUpVector());
				}
				GAutoQA.ActiveNote = Subject->Name() + TEXT(" / ") + Subject->Trade();
			}
			// Keep the active view local during the first frame as well. An
			// uninitialized camera sends the terrain system to the planet core.
			Camera->SetActorLocationAndRotation(Walker->GetActorLocation(), Walker->GetActorRotation());
			bAutoQACameraActive = true;
			if (Player) { Player->SetViewTarget(Camera); }
			break;
		}
		case 102:
		{
			UnseatIfPiloting();
			MenuStack.Close();
			TickDialogue(0.f);
			if (!Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			Outpost->SetShown(true);
			PlaceWalkerOnSiteFloor(Outpost, Planet, Outpost->Pads()[0].CentreCm, Outpost->GetActorForwardVector(), true);
			GAutoQA.Galley.Start();
			GAutoQA.ActiveNote = TEXT("Order tea, drink, put away, take a seat and finish");
			break;
		}
		case 250: case 251:
		{
			UnseatIfPiloting();
			MenuStack.Close();
			TickDialogue(0.f);
			GAutoQA.ActiveNote = TEXT("Valehaven plaza bench");
			if (!Outpost || Outpost->SiteName()!=TEXT("arden_town_valehaven")) { GAutoQA.bStageSkipped=true; break; }
			Outpost->SetShown(true);
			FVector Floor, Face;
			if (!GAutoQA.BenchTake.Begin(Spec.Id,*Outpost,*Walker,Floor,Face))
			{
				GAutoQA.ActiveNote += TEXT(" unavailable");
				GAutoQA.bStageSkipped=true;
				break;
			}
			PlaceWalkerOnSiteFloor(Outpost,Planet,Floor,Face,Spec.Id==251);
			if (Spec.Id==250)
			{
				Camera->SetActorLocationAndRotation(Walker->GetActorLocation(),Walker->GetActorRotation());
				bAutoQACameraActive = true;
				if (Player) { Player->SetViewTarget(Camera); }
			}
			break;
		}
		case 171: case 172: case 173:
		{
			UnseatIfPiloting();
			MenuStack.Close();
			TickDialogue(0.f);
			GAutoQA.ActiveNote = TEXT("Valehaven pavement, bench and resident fittings");
			if (!Outpost || Outpost->SiteName() != TEXT("arden_town_valehaven")) { GAutoQA.bStageSkipped=true; break; }
			Outpost->SetShown(true);
			FVector Floor = Outpost->ToWorld(FVector(-41.43,36.8,0.));
			FVector Face = Outpost->ToWorldDirection(FVector(0.,1.,0.));
			if (Spec.Id != 172)
			{
				ASpaceNpc* Local = SpaceVisitors::Partner(*Outpost,*Walker,Spec.Id==171,Floor,Face);
				if (!Local) { GAutoQA.bStageSkipped=true; break; }
				GAutoQA.ActiveNote = Local->Name();
				GAutoQA.Resident = Local;
			}
			PlaceWalkerOnSiteFloor(Outpost,Planet,Floor,Face,true);
			break;
		}
		case 85:
		{
			UnseatIfPiloting();
			MenuStack.Close();
			TickDialogue(0.f);
			if (!Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			Outpost->SetShown(true);
			PlaceWalkerOnSiteFloor(Outpost, Planet, Outpost->Pads()[0].CentreCm, Outpost->GetActorForwardVector(), true);
			for (AActor* Actor : Outpost->Folk())
			{
				if (ASpaceNpc* Local = Cast<ASpaceNpc>(Actor); Local && Local->CanConverse())
				{
					GAutoQA.Pedestrians.Add(Local, Local->FloorPoint());
				}
			}
			GAutoQA.ActiveNote = TEXT("Look for a resident already moving");
			break;
		}
		case 320: case 321:
		case 308: case 309: case 310: case 311: case 312: case 313:
		{
			UnseatIfPiloting();
			MenuStack.Close();
			TickDialogue(0.f);
			if (!Planet || !Walker || !Camera) { GAutoQA.bStageSkipped=true; break; }
			GAutoQA.ActiveBody=Planet.Get();
			ASpaceSite* StageSite=nullptr;
			FVector At=FVector::ZeroVector, Heading=FVector::ForwardVector;
			if (Spec.Id<310)
			{
				if (!City || City->SiteName()!=TEXT("meridian_next_v2") || !City->SaffronRun())
				{
					GAutoQA.ActiveNote=TEXT("Resident steps require -MeridianNext and Saffron Market");
					GAutoQA.bStageSkipped=true;
					break;
				}
				StageSite=City.Get();
				GAutoQA.ActiveNote=TEXT("Two flights of Saffron Steps");
			}
			else if (Spec.Id==310)
			{
				planet::Vec3d Dir,LookFlat;
				FindSunlitBiomeSpot(Planet,SunPlanetM,planet::ERuntimeBiomeId::Arden_FoothillFarmland,
					false,true,0xA032ull,Dir,LookFlat,GAutoQA.ActiveNote);
				At=Planet->FromPlanetM(Dir*(Planet->Terrain().radiusM()+Planet->Terrain().heightAt(Dir)));
				Heading=PlanetUnreal::Direction(LookFlat);
			}
			else
			{
				if (!Outpost || Outpost->SiteName()!=TEXT("arden_town_valehaven"))
				{
					GAutoQA.ActiveNote=TEXT("Resident scenes require Valehaven");
					GAutoQA.bStageSkipped=true;
					break;
				}
				StageSite=Outpost.Get();
				GAutoQA.ActiveNote=TEXT("Valehaven market road");
			}
			if (StageSite) { StageSite->SetShown(true); }
			if (!GAutoQA.Acting.Begin(Spec.Id,StageSite,*Planet,At,Heading))
			{
				GAutoQA.ActiveNote+=TEXT(" no suitable route or cast");
				GAutoQA.bStageSkipped=true;
				break;
			}
			if (Spec.Id<310) { City->UpdateCityInteriorStreaming(At); }
			PlaceWalkerOnSiteFloor(StageSite,Planet,At,Heading,Spec.Id==313);
			if (Spec.Id!=313)
			{
				bAutoQACameraActive=true;
				Camera->SetActorLocationAndRotation(Walker->GetActorLocation(),Walker->GetActorRotation());
				if (Player) { Player->SetViewTarget(Camera); }
			}
			break;
		}
		case 286: case 287:
		{
			MenuStack.Close();
			TickDialogue(0.f);
			UnseatIfPiloting();
			auto* Town = FindSiteByMatch(TEXT("mos_karran"));
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			if (!Town || !Kharis || !Walker) { GAutoQA.bStageSkipped=true; break; }
			GAutoQA.ActiveBody = Kharis;
			Town->SetShown(true);
			FVector At, Heading;
			if (!GAutoQA.Panel.Begin(Spec.Id,*Town,*Walker,At,Heading))
			{
				GAutoQA.ActiveNote=TEXT("Wellhouse 07 lift screen unavailable");
				GAutoQA.bStageSkipped=true;
				break;
			}
			// Both presses use the normal first-person sightline. The
			// observer in 287 never drives the over-shoulder reticle.
			PlaceWalkerOnSiteFloor(Town,Kharis,At,Heading,true);
			GAutoQA.ActiveNote=TEXT("Wellhouse 07 lift call");
			break;
		}
		case 322: case 323:
		{
			MenuStack.Close();
			TickDialogue(0.f);
			UnseatIfPiloting();
			if (!Outpost || !Walker) { GAutoQA.bStageSkipped = true; break; }
			Outpost->SetShown(true);
			FVector Stand, Facing;
			if (!GAutoQA.PadVisit.Begin(Spec.Id,*Outpost,*Walker,Stand,Facing))
			{
				GAutoQA.bStageSkipped = true;
				GAutoQA.ActiveNote = TEXT("No reachable resident");
				break;
			}
			PlaceWalkerOnSiteFloor(Outpost,Planet,Stand,Facing,true);
			GAutoQA.ActiveNote = Spec.Id == 322 ? TEXT("Repeat a story and read earlier replies") : TEXT("Find the job board");
			break;
		}
		case 314: case 315: case 316: case 317: case 318: case 319:
		case 280: case 281: case 282: case 283:
		{
			MenuStack.Close();
			TickDialogue(0.f);
			UnseatIfPiloting();
			if (!Outpost || !Walker) { GAutoQA.bStageSkipped = true; break; }
			Outpost->SetShown(true);
			FVector Stand, Facing;
			ASpaceNpc* Bench=Spec.Id==317 ? SpaceVisitors::Partner(*Outpost,*Walker,true,Stand,Facing) : nullptr;
			if (!GAutoQA.Reply.Begin(Spec.Id,*Outpost,*Walker,Stand,Facing,Bench))
			{
				GAutoQA.ActiveNote = TEXT("No free speaker with a clear approach");
				GAutoQA.bStageSkipped = true;
				break;
			}
			PlaceWalkerOnSiteFloor(Outpost,Planet,Stand,Facing,true);
			GAutoQA.ActiveNote = FSpaceReplyTake::Hands(Spec.Id) ? TEXT("A question at Valehaven") : TEXT("Talk about life at Valehaven");
			break;
		}
		case 152: case 153: case 154: case 155:
		case 276: case 277: case 278: case 279:
		{
			MenuStack.Close();
			TickDialogue(0.f);
			UnseatIfPiloting();
			if (!Outpost || Outpost->Pads().IsEmpty() || !Ship) { GAutoQA.bStageSkipped = true; break; }
			Outpost->SetShown(true);
			if (Spec.Id == 154)
			{
				Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
				Ship->SnapParts(1.,0.);
				PlaceWalkerOnSiteFloor(Outpost,Planet,Ship->FromShipM(FVector(3.25,-4.15,-1.45)),
					Ship->GetActorRightVector(),true);
			}
			else
			{
				const FVector Site = Outpost->ToWorld(FVector(Spec.Id == 153 ? 310. : 191.,-7.,0.));
				const auto At = planet::normalized(Planet->ToPlanetM(Site));
				const auto Look = planet::normalized(PlanetUnreal::ToPlanetPosition(Outpost->GetActorForwardVector()*-100.));
				PlaceWalkerOnBodyTerrain(Planet,At,planet::normalized(Look-At*planet::dot(Look,At)),0.);
			}
			GAutoQA.Field.Begin(*this,*Walker,Spec.Id);
			GAutoQA.ActiveNote = TEXT("Hand scanner");
			break;
		}
		case 146:
		case 147:
		{
			MenuStack.Close();
			TickDialogue(0.f);
			UnseatIfPiloting();
			auto* Place = Spec.Id == 146 ? Outpost.Get() : Station.Get();
			if (!Place) { GAutoQA.bStageSkipped = true; break; }
			Place->SetShown(true);
			FVector Floor, Heading;
			if (!GAutoQA.Neighbours.Begin(*this, *Place, Spec.Id, Floor, Heading))
			{
				GAutoQA.ActiveNote = TEXT("Missing social posts or blocked approach");
				GAutoQA.bStageSkipped = true;
				break;
			}
			auto* Body = BodyForSite(Place);
			GAutoQA.ActiveBody = Body;
			PlaceWalkerOnSiteFloor(Place, Body, Floor, Heading, true);
			GAutoQA.ActiveNote = TEXT("Join a conversation");
			break;
		}
		case 216: case 217: case 218: case 284: case 285:
		{
			MenuStack.Close();
			TickDialogue(0.f);
			UnseatIfPiloting();
			if (!Outpost || Outpost->Pads().IsEmpty() || !Ship || !Ship->HasWyvernRefit())
			{
				GAutoQA.bStageSkipped=true;
				break;
			}
			Outpost->SetShown(true);
			Ship->ParkOnPad(Planet,Outpost->Pads()[0]);
			GAutoQA.FlightVisit.Begin(*Ship);
			const FVector At=Ship->FromShipM(FVector(-11.05,-4.82,-1.45));
			PlaceWalkerOnSiteFloor(Outpost,Planet,At,Ship->GetActorRightVector(),true);
			GAutoQA.ActiveNote = TEXT("The other seat");
			break;
		}
		case 186: case 187: case 188: case 189: case 192:
		{
			MenuStack.Close();
			TickDialogue(0.f);
			UnseatIfPiloting();
			auto* Place = (Spec.Id == 186 || Spec.Id == 192) ? Outpost.Get() : Spec.Id == 187 ? Station.Get() :
				Spec.Id == 188 ? City.Get() : FindSiteByMatch(TEXT("mos_karran"));
			if (!Place) { GAutoQA.bStageSkipped = true; break; }
			Place->SetShown(true);
			FVector Floor, Heading;
			if (!GAutoQA.Introduction.Begin(*this, *Place, Floor, Heading, Spec.Id == 192))
			{
				GAutoQA.ActiveNote = TEXT("No available guide or destination");
				GAutoQA.bStageSkipped = true;
				break;
			}
			auto* Body = BodyForSite(Place);
			GAutoQA.ActiveBody = Body;
			if (Spec.Id == 188 || Spec.Id == 189) { Place->UpdateCityInteriorStreaming(Floor); }
			PlaceWalkerOnSiteFloor(Place, Body, Floor, Heading, true);
			GAutoQA.ActiveNote = TEXT("Ask a local to walk to a contact");
			break;
		}
		case 123:
		case 42:
		case 43:
		case 44:
		case 45:
		case 46:
		{
			UnseatIfPiloting();
			MenuStack.Close();
			TickDialogue(0.0f);
			if (!Outpost) { GAutoQA.bStageSkipped = true; break; }
			Outpost->SetShown(true);
			ASpaceNpc* Trader = nullptr;
			for (AActor* Actor : Outpost->Folk())
			{
				ASpaceNpc* Npc = Cast<ASpaceNpc>(Actor);
				if (Spec.Id == 123 && Npc)
				{
					const FSpacePerson* Sender = Factions.Person(Npc->Person());
					if (!Sender || Sender->Spot < 0 || Sender->LastFavourDay == Economy.Day()) { continue; }
					if (!Trader && Npc->CanConverse() && FindContact(Npc, FString())) { Trader = Npc; }
				}
				if (Npc && Npc->CanConverse() && Npc->Trade() == TEXT("trader") && Npc->Person() >= 0)
				{
					Trader = Npc;
					break;
				}
			}
			ASpaceNpc* Subject = Trader;
			if (!Trader) { GAutoQA.bStageSkipped = true; break; }
			if (Spec.Id == 44 || Spec.Id == 45)
			{
				if (!Factions.LetterRecipient())
				{
					// Independent, single-stage runs still use the same acceptance path.
					Trader->Interact(*Walker);
					if (MenuStack.Find(TEXT("Need a hand"))) { MenuStack.Pick(); }
					if (MenuStack.Find(TEXT("I'll take it"))) { MenuStack.Pick(); }
					MenuStack.Close();
					TickDialogue(0.0f);
				}
				if (Spec.Id == 45) { Subject = LocalGuide.Get(); }
			}
			if (!Subject || !Subject->CanConverse()) { GAutoQA.bStageSkipped = true; break; }
			GAutoQA.Resident = Subject;
			GAutoQA.CreditsBefore = Economy.Credits();
			FVector Point;
			if (!Subject->FindTalkApproach(Walker, Point)) { GAutoQA.bStageSkipped = true; break; }
			const FVector Toward = (Point - Subject->FloorPoint()).GetSafeNormal();
			const FVector Facing = Spec.Id == 44 && LocalGuide.IsValid()
				? (LocalGuide->GetActorLocation() - Point).GetSafeNormal() : -Toward;
			PlaceWalkerOnSiteFloor(Outpost, Planet, Point, Facing, true);
			if (Spec.Id == 123)
			{
				// The sender can move during warm-up. Give the visitor
				// the same live directions as a local introduction.
				LocalGuide = Subject;
				GuideSeconds = 15.;
				GAutoQA.Courier.Start(Subject);
			}
			GAutoQA.ActiveNote = Subject->Name();
			break;
		}
		case 236: case 237: case 238: case 239:
		{
			UnseatIfPiloting();
			if (!City || !Planet || City->SiteName() != TEXT("meridian_next_v2") || !City->SaffronRun())
			{
				GAutoQA.ActiveNote = TEXT("Stair takes require -MeridianNext and Saffron Market");
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Planet.Get();
			GAutoQA.ActiveNote = TEXT("Saffron Steps");
			FVector Floor, Facing;
			GAutoQA.MotionTake.BeginSteps(Spec.Id,*City,Floor,Facing);
			City->SetShown(true);
			City->UpdateCityInteriorStreaming(Floor);
			PlaceWalkerOnSiteFloor(City,Planet,Floor,Facing,FSpaceMotionTake::FirstPerson(Spec.Id));
			if (!FSpaceMotionTake::FirstPerson(Spec.Id))
			{
				Camera->SetActorLocationAndRotation(Walker->GetActorLocation(),Walker->GetActorRotation());
				bAutoQACameraActive = true;
				if (Player) { Player->SetViewTarget(Camera); }
			}
			break;
		}
		case 162: case 163: case 164: case 165: case 166: case 167: case 168: case 169:
		case 174: case 175: case 176:
		{
			UnseatIfPiloting();
			FVector Floor, Facing;
			GAutoQA.ActiveNote = TEXT("Saffron Steps requires -MeridianNext and Saffron Market");
			if (!City || !Planet || City->SiteName() != TEXT("meridian_next_v2")
				|| !GAutoQA.Saffron.Begin(Spec.Id, *City, Floor, Facing, GAutoQA.ActiveNote))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			City->SetShown(true);
			GAutoQA.ActiveBody = Planet.Get();
			City->UpdateCityInteriorStreaming(Floor);
			PlaceWalkerOnSiteFloor(City, Planet, Floor, Facing, true);
			break;
		}
		case 256: case 257: case 258: case 259: case 260: case 261: case 262: case 263:
		case 264: case 265: case 266: case 267: case 268: case 269: case 270: case 271:
		{
			UnseatIfPiloting();
			FVector Floor,Facing;
			GAutoQA.ActiveNote=TEXT("The arcade route requires -MeridianNext -StarlingPost and active arcades");
			if (!City || !Planet || City->SiteName()!=TEXT("meridian_next_v2"))
			{
				GAutoQA.bStageSkipped=true;
				break;
			}
			City->SetShown(true);
			GAutoQA.ActiveBody=Planet.Get();
			if (!GAutoQA.Arcade.Begin(*this,Spec.Id,*City,Floor,Facing,GAutoQA.ActiveNote))
			{
				GAutoQA.bStageSkipped=true;
				break;
			}
			PlaceWalkerOnSiteFloor(City,Planet,Floor,Facing,true);
			break;
		}
		case 500: case 501: case 502: case 503:
		{
			ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			if (!Town || !Kharis || !Walker || !Camera || !Player)
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Kharis;
			const auto& Lens = SpaceTypeSurvey::View(Spec.Id);
			PlaceWalkerOnSiteFloor(Town, Kharis, Town->ToWorld(Lens.Feet),
				Town->ToWorldDirection((Lens.Target - Lens.Eye).GetSafeNormal2D()), true);
			SetCameraLook(Town->ToWorld(Lens.Eye), Town->ToWorld(Lens.Target), Town->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = TEXT("Mos Karris street lettering and Water Guild");
			break;
		}
		case 488: case 489: case 490: case 491:
		{
			ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			if (!Town || !Kharis || !Walker || !Camera || !Player)
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Kharis;
			const auto& Lens = SpaceFacadeSurvey::View(Spec.Id);
			PlaceWalkerOnSiteFloor(Town, Kharis, Town->ToWorld(Lens.Feet),
				Town->ToWorldDirection((Lens.Target - Lens.Eye).GetSafeNormal2D()), true);
			SetCameraLook(Town->ToWorld(Lens.Eye), Town->ToWorld(Lens.Target), Town->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = TEXT("Mos Karris occupied shop elevations");
			break;
		}
		case 460: case 461: case 462: case 463:
		{
			ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			FVector Feet, Facing;
			if (!Town || !Kharis || !Walker || !Camera || !Player || !Town->PlayerSpot(TEXT("bazaar_entry"), Feet, Facing))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Kharis;
			PlaceWalkerOnSiteFloor(Town, Kharis, Feet, Facing, true);
			const auto& Lens = SpaceFringeSurvey::View(Spec.Id);
			SetCameraLook(Town->ToWorld(Lens.Eye), Town->ToWorld(Lens.Target), Town->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = TEXT("Mos Karris outer workyards");
			break;
		}
		case 452: case 453: case 454: case 455:
		{
			ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			FVector Feet, Facing;
			if (!Town || !Kharis || !Walker || !Camera || !Player || !Town->PlayerSpot(Spec.Id == 452 ? TEXT("bazaar_entry") : TEXT("medina_high_street"), Feet, Facing))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Kharis;
			PlaceWalkerOnSiteFloor(Town, Kharis, Feet, Facing, true);
			const auto& Lens = SpaceStreetSurvey::View(Spec.Id);
			SetCameraLook(Town->ToWorld(Lens.Eye), Town->ToWorld(Lens.Target), Town->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = TEXT("Mos Karris shop fronts and street fittings");
			break;
		}
		case 476: case 477: case 478: case 479:
		case 436: case 437: case 438: case 439:
		{
			ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			FVector Feet, Facing;
			if (!Town || !Kharis || !Walker || !Camera || !Player || !Town->PlayerSpot(TEXT("bazaar_entry"), Feet, Facing))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Kharis;
			PlaceWalkerOnSiteFloor(Town, Kharis, Feet, Facing, true);
			const auto& Lens = SpaceMedinaVista::View(Spec.Id);
			SetCameraLook(Town->ToWorld(Lens.Eye), Town->ToWorld(Lens.Target), Town->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = TEXT("Mos Karris rooftops and approaches");
			break;
		}
		case 414: case 415: case 416: case 417:
		{
			GAutoQA.ActiveNote = TEXT("Mos Karris trading houses require -KharisSouk for the interior views");
			ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
			APlanetActor* Kharis = LandableWorlds.FindRef(FSpaceSystem::Kharis);
			const bool bRequested = FParse::Param(FCommandLine::Get(), TEXT("KharisSouk"));
			FVector Feet, Facing;
			const TCHAR* Mark = !bRequested ? TEXT("bazaar_entry")
				: Spec.Id == 417 || Spec.Id == 414 ? TEXT("souk_exchange") : TEXT("souk_roof");
			if (!Town || !Kharis || !Walker || !Player || !Camera ||
				(!bRequested && Spec.Id != 414) || !Town->PlayerSpot(Mark, Feet, Facing))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Kharis;
			PlaceWalkerOnSiteFloor(Town, Kharis, Feet, Facing, true);
			const auto& Lens = SpaceSoukSurvey::View(Spec.Id);
			const FVector Eye = Town->ToWorld(SpaceSoukSurvey::Parcel(Lens.Eye));
			Town->UpdateCityInteriorStreaming(Feet);
			SetCameraLook(Eye, Town->ToWorld(SpaceSoukSurvey::Parcel(Lens.Target)),
				Town->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = bRequested ? TEXT("Mos Karris trading houses") : TEXT("Original plaza");
			break;
		}
		case 440: case 441: case 442: case 443: case 444: case 445: case 446: case 447:
		{
			GAutoQA.ActiveNote = TEXT("Street shops require -MeridianNext -MeridianShops and the matched retail kit");
			const auto& Lens=SpaceShopsSurvey::View(Spec.Id);
			const auto& Front=SpaceShopsSurvey::Address(Lens);
			if (!City || !Planet || !Player || !Camera || !Walker ||
				!FParse::Param(FCommandLine::Get(),TEXT("MeridianShops")) || !SpaceShopsSurvey::Installed(*City,Front))
			{
				GAutoQA.bStageSkipped=true;
				break;
			}
			const FVector Feet=Front.At(*City,Lens.Stand);
			const FVector Eye=Front.At(*City,Lens.Eye);
			PlaceWalkerOnSiteFloor(City,Planet,Feet,(Eye-Feet).GetSafeNormal(),true);
			City->UpdateCityInteriorStreaming(Feet);
			SetCameraLook(Eye,Front.At(*City,Lens.Aim),City->GetActorUpVector(),Lens.Fov);
			if (AHUD* Overlay=Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy=Overlay;
				Overlay->bShowHUD=false;
			}
			GAutoQA.ActiveNote=FString::Printf(TEXT("Meridian street shops %d"),Front.Host);
			break;
		}
		case 472: case 473: case 474: case 475:
		case 456: case 457: case 458: case 459:
		{
			const bool bStations = SpaceConcourseSurvey::IsShot(Spec.Id);
			GAutoQA.ActiveNote = TEXT("Harbour survey requires active Meridian NEXT");
			if (!City || !Planet || !Camera || !Player || !Walker || City->SiteName()!=TEXT("meridian_next_v2"))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Planet.Get();
			const auto Lens = bStations ? SpaceConcourseSurvey::View(Spec.Id) : SpaceDockSurvey::View(Spec.Id);
			PlaceWalkerOnSiteFloor(City, Planet, City->ToWorld(Lens.Stand),
				City->ToWorldDirection((Lens.Target - Lens.Eye).GetSafeNormal2D()), true);
			SetCameraLook(City->ToWorld(Lens.Eye),City->ToWorld(Lens.Target),
				City->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = bStations ? TEXT("Meridian entrance fittings") : TEXT("Meridian harbour landing surfaces");
			break;
		}
		case 448: case 449: case 450: case 451:
		{
			GAutoQA.ActiveNote = TEXT("Span survey requires -MeridianNext with active streets");
			if (!City || !Planet || !Camera || !Player || !Walker || !City->StreetLife()
				|| City->SiteName() != TEXT("meridian_next_v2"))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Planet.Get();
			const auto& Lens = SpaceViaductSurvey::View(Spec.Id);
			PlaceWalkerOnSiteFloor(City, Planet, City->ToWorld(Lens.Stand),
				City->ToWorldDirection((Lens.Target - Lens.Eye).GetSafeNormal2D()), true);
			SetCameraLook(City->ToWorld(Lens.Eye), City->ToWorld(Lens.Target),
				City->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = TEXT("Meridian elevated approaches");
			break;
		}
		case 468: case 469: case 470: case 471:
		{
			GAutoQA.ActiveNote = TEXT("Harbour survey requires -MeridianNext with active streets");
			if (!City || !Planet || !Camera || !Player || !Walker || !City->StreetLife()
				|| City->SiteName() != TEXT("meridian_next_v2"))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Planet.Get();
			const auto& Lens = SpaceHarbourSurvey::View(Spec.Id);
			PlaceWalkerOnSiteFloor(City, Planet, City->ToWorld(Lens.Stand),
				City->ToWorldDirection((Lens.Target - Lens.Eye).GetSafeNormal2D()), true);
			SetCameraLook(City->ToWorld(Lens.Eye), City->ToWorld(Lens.Target),
				City->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = TEXT("Meridian harbour survey");
			break;
		}
		case 496: case 497: case 498: case 499:
		case 504: case 505: case 506: case 507:
		case 508: case 509: case 510: case 511:
		case 512: case 513: case 514: case 515:
		case 516: case 517: case 518: case 519:
		case 520: case 521: case 522: case 523:
		case 524: case 525: case 526: case 527:
		case 528: case 529: case 530: case 531:
		case 532: case 533: case 534: case 535:
		case 536: case 537: case 538: case 539:
		case 540: case 541: case 542: case 543:
		case 544: case 545: case 546: case 547:
		case 548: case 549: case 550: case 551:
		case 552: case 553: case 554: case 555:
		case 556: case 557: case 558: case 559:
		case 560: case 561: case 562: case 563:
		case 564: case 565: case 566: case 567:
		case 568: case 569: case 570: case 571:
		case 572: case 573: case 574: case 575:
		case 576: case 577: case 578: case 579:
		{
			GAutoQA.ActiveNote = TEXT("block survey requires -MeridianNext with active streets");
			if (!City || !Planet || !Camera || !Player || !Walker || !City->StreetLife()
				|| City->SiteName() != TEXT("meridian_next_v2"))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Planet.Get();
			const auto& Lens = SpaceQuarterSurvey::View(Spec.Id, -1.);
			if (Lens.Block < 0)
			{
				GAutoQA.ActiveNote = TEXT("Missing or invalid block survey view or walk");
				GAutoQA.bStageSkipped = true;
				break;
			}
			// Optional matched dusk and daytime passes. Set the solar angle
			// relative to the city, leaving the normal atmosphere, exposure
			// adaptation, shadowing and district light budgets unchanged.
			double Elevation = 0.;
			if (FParse::Value(FCommandLine::Get(), TEXT("QuarterSunElevation="), Elevation)
				&& FMath::IsFinite(Elevation) && FMath::Abs(Elevation) <= 90.)
			{
				const auto Up = PlanetUnreal::ToPlanetPosition(City->GetActorUpVector() * 100.);
				const auto Direction = planet::normalized(SunPlanetM);
				const auto Horizon = Direction - Up * planet::dot(Direction,Up);
				const auto Across = planet::length(Horizon) > .001 ? planet::normalized(Horizon) :
					PlanetUnreal::ToPlanetPosition(City->GetActorForwardVector() * 100.);
				const double Angle = FMath::DegreesToRadians(Elevation);
				GAutoQA.BeforeQuarterSun = SunPlanetM;
				SunPlanetM = (Across * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * planet::length(SunPlanetM);
				UE_LOG(LogAutoQA, Display, TEXT("[quarters] survey sun %.2f degrees"), Elevation);
			}
			// Put the player on the same measured floor as the street camera.
			// Nearby people and doors are driven by player distance. Keep the
			// old safe spawn for aerial views that have no supporting floor.
			const bool bInStreet = SpaceQuarterSurvey::IsDistrictShot(Spec.Id) && Lens.Ground != -1.;
			const FVector Stand = bInStreet ? FVector(Lens.Eye.X,Lens.Eye.Y,Lens.Ground) : FVector(225.,299.95,3.6122);
			PlaceWalkerOnSiteFloor(City, Planet, City->ToWorld(Stand),
				City->ToWorldDirection((Lens.Target - Lens.Eye).GetSafeNormal2D()), true);
			SetCameraLook(City->ToWorld(Lens.Eye), City->ToWorld(Lens.Target),
				City->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = TEXT("Meridian block survey");
			break;
		}
		case 772: case 773: case 774: case 775: case 776: case 777: case 778: case 779: case 780: case 781: case 782:
		case 800: case 801: case 802: case 803: case 804: case 805: case 806: case 807: case 808: case 809: case 810: case 811: case 812: case 813: case 814: case 815: case 816: case 817:
		case 820: case 821: case 822: case 823: case 824: case 825: case 826: case 828: case 829: case 830:
		case 831: case 832: case 833: case 834: case 835: case 836: case 837: case 838: case 839:
		{
			if (!Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			UnseatIfPiloting();
			Outpost->SetShown(true);
			// The open pad, our own ship on the other one, and everybody with the sun on their face.
			const auto& Pad = Outpost->Pads()[0];
			Ship->ParkOnPad(Planet, Spec.Id == 828 ? Pad : Outpost->Pads().Last());
			if (Spec.Id == 828) { Ship->SetRamp(true, false); }
			const FVector Middle = Pad.CentreCm, ToSun = Sun ? -Sun->GetActorForwardVector() : Pad.Nose;
			const FVector Outward = FVector::VectorPlaneProject(ToSun, Pad.Up).GetSafeNormal(UE_SMALL_NUMBER, Pad.Nose).RotateAngleAxis(34., Pad.Up);
			PlaceWalkerOnSiteFloor(Outpost, Planet, Middle + Outward * 1250.0, -Outward, true);
			if (FSpaceCarryTake::Is(Spec.Id)) { GAutoQA.CarryTake.Begin(Spec.Id, *Outpost, Middle, Outward); }
			else if (FSpaceBodyTake::Is(Spec.Id)) { GAutoQA.BodyTake.Begin(Spec.Id, *Outpost, Middle, Outward); }
			else if (FSpaceStopTake::Is(Spec.Id))
			{
				GAutoQA.StopTake.Begin(Spec.Id, *Outpost, Middle, Outward);
				PlaceWalkerOnSiteFloor(Outpost, Planet, GAutoQA.StopTake.Start(), GAutoQA.StopTake.Way(), FSpaceStopTake::FirstPerson(Spec.Id));
				GAutoQA.ActiveNote = TEXT("The keys let go of");
				if (FSpaceStopTake::FirstPerson(Spec.Id)) { break; }
			}
			else { GAutoQA.DailyTake.Begin(Spec.Id, *Outpost, Middle, Outward); }
			GAutoQA.ActiveNote = TEXT("What people do of an ordinary day");
			Camera->SetActorLocationAndRotation(Walker->GetActorLocation(), Walker->GetActorRotation());
			bAutoQACameraActive = true;
			if (Player) { Player->SetViewTarget(Camera); }
			break;
		}
		case 764: case 765: case 766: case 767: case 770: case 771: case 783: case 784: case 827:
		{
			GAutoQA.ActiveNote = TEXT("People at the new quarters' tables and counters: requires -MeridianNext");
			if (!City || !Planet || !Camera || !Player || !Walker || City->SiteName() != TEXT("meridian_next_v2") || !GAutoQA.PatronTake.Begin(Spec.Id, *City))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			// (The hour alone empties the streets but leaves the sky by day: the same switch as for the block survey, 0 at the horizon.)
			if (double Elevation = 0.; FParse::Value(FCommandLine::Get(), TEXT("QuarterSunElevation="), Elevation) && FMath::Abs(Elevation) <= 90. && !GAutoQA.BeforeQuarterSun.IsSet())
			{
				const auto Up = PlanetUnreal::ToPlanetPosition(City->GetActorUpVector() * 100.);
				const auto Direction = planet::normalized(SunPlanetM);
				const auto Horizon = Direction - Up * planet::dot(Direction, Up);
				const auto Across = planet::length(Horizon) > .001 ? planet::normalized(Horizon) : PlanetUnreal::ToPlanetPosition(City->GetActorForwardVector() * 100.);
				GAutoQA.BeforeQuarterSun = SunPlanetM;
				SunPlanetM = (Across * FMath::Cos(FMath::DegreesToRadians(Elevation)) + Up * FMath::Sin(FMath::DegreesToRadians(Elevation))) * planet::length(SunPlanetM);
				UE_LOG(LogAutoQA, Display, TEXT("[quarters] sun %.1f degrees up"), Elevation);
			}
			UnseatIfPiloting();
			GAutoQA.ActiveBody = Planet.Get();
			const auto& Take = GAutoQA.PatronTake;
			PlaceWalkerOnSiteFloor(City, Planet, Take.Floor(), FVector::VectorPlaneProject(Take.Target()-Take.Eye(), City->GetActorUpVector()).GetSafeNormal(), true);
			SetCameraLook(Take.Eye(), Take.Target(), City->GetActorUpVector(), 62.f);
			if (Spec.Id == 784 && FSpaceCarryTake::Day()) { GAutoQA.CarryTake.Begin(824, *City, Take.Floor(), FVector::VectorPlaneProject(Take.Eye()-Take.Target(), City->GetActorUpVector()).GetSafeNormal()); }
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			break;
		}
		case 492: case 493: case 494: case 495:
		{
			GAutoQA.ActiveNote = TEXT("Windward survey requires -MeridianNext with active streets");
			if (!City || !Planet || !Camera || !Player || !Walker || !City->StreetLife()
				|| City->SiteName() != TEXT("meridian_next_v2"))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Planet.Get();
			const auto& Lens = SpaceWindwardSurvey::View(Spec.Id, -1.);
			PlaceWalkerOnSiteFloor(City, Planet, City->ToWorld(FVector(225.,299.95,3.6122)),
				City->ToWorldDirection((Lens.Target - Lens.Eye).GetSafeNormal2D()), true);
			SetCameraLook(City->ToWorld(Lens.Eye), City->ToWorld(Lens.Target),
				City->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = TEXT("Meridian Windward survey");
			break;
		}
		case 480: case 481: case 482: case 483:
		{
			GAutoQA.ActiveNote = TEXT("Gallery survey requires -MeridianNext with active streets");
			if (!City || !Planet || !Camera || !Player || !Walker || !City->StreetLife()
				|| City->SiteName() != TEXT("meridian_next_v2"))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Planet.Get();
			const auto& Lens = SpaceGallerySurvey::View(Spec.Id);
			PlaceWalkerOnSiteFloor(City, Planet, City->ToWorld(Lens.Stand),
				City->ToWorldDirection((Lens.Target - Lens.Eye).GetSafeNormal2D()), true);
			SetCameraLook(City->ToWorld(Lens.Eye), City->ToWorld(Lens.Target),
				City->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = TEXT("Meridian gallery survey");
			break;
		}
		case 420: case 421: case 422: case 423: case 424: case 425:
		{
			GAutoQA.ActiveNote = TEXT("Meridian flats require -MeridianNext -MeridianHomes and a matched homes layer");
			const auto& Lens=SpaceHomesSurvey::View(Spec.Id);
			const auto* Hall=City ? SpaceHomesSurvey::Address(*City,Lens) : nullptr;
			if (!Hall || !Planet || !Player || !Camera || !Walker ||
				!FParse::Param(FCommandLine::Get(),TEXT("MeridianHomes")))
			{
				GAutoQA.bStageSkipped=true;
				break;
			}
			const FVector Feet=SpaceHomesSurvey::At(*City,*Hall,Lens.Stand);
			const FVector Next=SpaceHomesSurvey::At(*City,*Hall,Lens.Stand+FVector(0.,1.,0.));
			PlaceWalkerOnSiteFloor(City,Planet,Feet,(Next-Feet).GetSafeNormal(),true);
			SetCameraLook(SpaceHomesSurvey::At(*City,*Hall,Lens.Eye),SpaceHomesSurvey::At(*City,*Hall,Lens.Aim),
				City->GetActorUpVector(),Lens.Fov);
			if (AHUD* Overlay=Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy=Overlay;
				Overlay->bShowHUD=false;
			}
			GAutoQA.ActiveNote=FString::Printf(TEXT("Meridian residences %s"),Lens.Address);
			break;
		}
		case 464: case 465: case 466: case 467:
		case 410: case 411: case 412: case 413:
		{
			const bool bReadingShot = SpaceReadingSurvey::IsShot(Spec.Id);
			const bool bReading = FParse::Param(FCommandLine::Get(), TEXT("MeridianReading"));
			GAutoQA.ActiveNote = bReadingShot
				? TEXT("Reading requires -MeridianNext -MeridianReading, active fittings and panel lighting")
				: TEXT("Arden Library requires -MeridianNext -MeridianArchive and active streets");
			if (!City || !Planet || !Camera || !Player || !Walker || !City->StreetLife() ||
				City->SiteName() != TEXT("meridian_next_v2") ||
				(!bReading && !FParse::Param(FCommandLine::Get(), TEXT("MeridianArchive"))) ||
				(bReadingShot && (!bReading || FParse::Param(FCommandLine::Get(), TEXT("PriorStationLighting")) ||
					!SpaceReadingSurvey::Installed(*City))))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			const FVector Origin = SpaceMeridianArchive::Datum();
			const auto& Lens = bReadingShot ? SpaceReadingSurvey::View(Spec.Id) : SpaceArchiveSurvey::View(Spec.Id);
			// Keep the avatar on the surveyed public approach outside the
			// frames. The tripod is at pedestrian height in the live city.
			PlaceWalkerOnSiteFloor(City, Planet, City->ToWorld(Origin + FVector(-9.226, -15.514, .166)),
				City->ToWorldDirection(FVector::ForwardVector), true);
			SetCameraLook(City->ToWorld(Origin + Lens.Eye), City->ToWorld(Origin + Lens.Target),
				City->GetActorUpVector(), Lens.Fov);
			if (AHUD* Overlay = Player->GetHUD(); Overlay && Overlay->bShowHUD)
			{
				GAutoQA.HiddenForCanopy = Overlay;
				Overlay->bShowHUD = false;
			}
			GAutoQA.ActiveNote = bReadingShot ? TEXT("Arden Library reading room") : TEXT("Arden Library");
			break;
		}
		case 292: case 293: case 294: case 295: case 296: case 297: case 298: case 299:
		case 300: case 301: case 302: case 303: case 304: case 305: case 306: case 307:
		{
			UnseatIfPiloting();
			FVector Floor,Facing;
			GAutoQA.ActiveNote=TEXT("The street route requires -MeridianNext and active streets");
			if (!City || !Planet || City->SiteName()!=TEXT("meridian_next_v2"))
			{
				GAutoQA.bStageSkipped=true;
				break;
			}
			City->SetShown(true);
			GAutoQA.ActiveBody=Planet.Get();
			if (!GAutoQA.Avenue.Begin(*this,Spec.Id,*City,Floor,Facing,GAutoQA.ActiveNote))
			{
				GAutoQA.bStageSkipped=true;
				break;
			}
			PlaceWalkerOnSiteFloor(City,Planet,Floor,Facing,true);
			break;
		}
		case 222: case 223: case 224: case 225: case 226: case 227: case 228: case 229:
		{
			ASpaceSite* Town=FindSiteByMatch(TEXT("mos_karran"));
			APlanetActor* Kharis=LandableWorlds.FindRef(FSpaceSystem::Kharis);
			if (!Town || !Kharis) { GAutoQA.bStageSkipped=true; break; }
			GAutoQA.ActiveBody=Kharis;
			Town->SetShown(true);
			FVector Floor,Facing;
			if (!GAutoQA.WaterShift.Begin(*this,Spec.Id,*Town,Floor,Facing,GAutoQA.ActiveNote))
			{
				GAutoQA.bStageSkipped=true;
				break;
			}
			PlaceWalkerOnSiteFloor(Town,Kharis,Floor,Facing,true);
			break;
		}
		case 208: case 209: case 210: case 211: case 212: case 213: case 214: case 215:
		{
			UnseatIfPiloting();
			FVector Floor, Facing;
			ASpaceSite* Port = nullptr;
			GAutoQA.ActiveNote = TEXT("Starling Post requires -MeridianNext -StarlingPost and both public decks");
			if (!Planet || !GAutoQA.Starling.Begin(*this,Spec.Id,Port,Floor,Facing,GAutoQA.ActiveNote))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			GAutoQA.ActiveBody = Planet.Get();
			PlaceWalkerOnSiteFloor(Port,Planet,Floor,Facing,true);
			if (Port == City) { Port->UpdateCityInteriorStreaming(Floor); }
			break;
		}
		case 200: case 201: case 202: case 203: case 204: case 205: case 206: case 207:
		{
			UnseatIfPiloting();
			FVector Floor, Facing;
			GAutoQA.ActiveNote = TEXT("Tern House requires -MeridianNext and the guest house kit");
			if (!City || !Planet || City->SiteName()!=TEXT("meridian_next_v2")
				|| !GAutoQA.Tern.Begin(*this,Spec.Id,*City,Floor,Facing,GAutoQA.ActiveNote))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			City->SetShown(true);
			GAutoQA.ActiveBody = Planet.Get();
			City->UpdateCityInteriorStreaming(Floor);
			PlaceWalkerOnSiteFloor(City,Planet,Floor,Facing,true);
			break;
		}
		case 183: case 184: case 185:
		{
			UnseatIfPiloting();
			FVector Floor, Facing;
			GAutoQA.ActiveNote = TEXT("Q1 requires -MeridianNext -MeridianStreetcars and the Winter Garden kit");
			if (!City || !Planet || City->SiteName() != TEXT("meridian_next_v2")
				|| !GAutoQA.Streets.Begin(Spec.Id, *City, Floor, Facing, GAutoQA.ActiveNote))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			City->SetShown(true);
			GAutoQA.ActiveBody = Planet.Get();
			City->UpdateCityInteriorStreaming(Floor);
			PlaceWalkerOnSiteFloor(City, Planet, Floor, Facing, true);
			break;
		}
		case 178: case 179: case 180: case 181: case 182:
		case 156: case 157: case 158: case 159: case 160: case 161:
		{
			UnseatIfPiloting();
			FVector Floor, Facing;
			GAutoQA.ActiveNote = Spec.Id >= 178 ? TEXT("Winter Garden requires -MeridianNext and the garden kit")
				: TEXT("Capital Quay requires -MeridianNext and the terminal kit");
			if (!City || !Planet || City->SiteName() != TEXT("meridian_next_v2")
				|| !GAutoQA.Capital.Begin(Spec.Id, *City, Floor, Facing, GAutoQA.ActiveNote))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			City->SetShown(true);
			GAutoQA.ActiveBody = Planet.Get();
			City->UpdateCityInteriorStreaming(Floor);
			PlaceWalkerOnSiteFloor(City, Planet, Floor, Facing, true);
			break;
		}
		case 140: case 141:
		case 426: case 427: case 428: case 429:
		{
			UnseatIfPiloting();
			FVector Floor, Facing;
			if (!City || !Planet || City->SiteName() != TEXT("meridian_next_v2")
				|| !GAutoQA.Concord.Begin(Spec.Id, *City, Floor, Facing, GAutoQA.ActiveNote))
			{
				GAutoQA.ActiveNote = FSpaceConcordTake::IsCourt(Spec.Id)
					? TEXT("The Capitol court requires -MeridianNext and -MeridianCivic")
					: TEXT("Concord requires -MeridianNext and the terrace kit");
				GAutoQA.bStageSkipped = true;
				break;
			}
			City->SetShown(true);
			GAutoQA.ActiveBody = Planet.Get();
			City->UpdateCityInteriorStreaming(Floor);
			PlaceWalkerOnSiteFloor(City, Planet, Floor, Facing, true);
			break;
		}
		case 128: case 129: case 130: case 131: case 132:
		{
			UnseatIfPiloting();
			if (!City || !Planet || City->SiteName() != TEXT("meridian_next_v2"))
			{
				GAutoQA.ActiveNote = TEXT("Tide Line needs -MeridianNext and the public-places kit");
				GAutoQA.bStageSkipped = true;
				break;
			}
			City->SetShown(true);
			GAutoQA.ActiveBody = Planet.Get();
			FVector Floor, Facing;
			if (!GAutoQA.Ferry.Begin(Spec.Id, *City, Floor, Facing, GAutoQA.ActiveNote))
			{
				GAutoQA.bStageSkipped = true;
				break;
			}
			City->UpdateCityInteriorStreaming(Floor);
			PlaceWalkerOnSiteFloor(City, Planet, Floor, Facing, true);
			break;
		}
		case 47:
		case 48:
		case 49:
		case 50:
		case 51:
		case 52:
		case 53:
		case 54:
		case 55:
		case 62:
		case 63:
		case 89: case 90: case 91:
		case 92: case 93: case 94:
		case 95: case 96: case 97:
		{
			UnseatIfPiloting();
			if (!City || City->SiteName() != TEXT("meridian_next_v2"))
			{
				GAutoQA.ActiveNote = TEXT("NEXT city unavailable. Check -MeridianNext and cooked kit.");
				GAutoQA.bStageSkipped = true;
				break;
			}
			City->SetShown(true);
			if (Spec.Id == 47)
			{
				SetCameraLook(City->ToWorld(FVector(245., 52., 61.)), City->ToWorld(FVector(168., 260., 27.)),
					City->GetActorUpVector(), 72.f);
				GAutoQA.ActiveNote = TEXT("Crown Quay looking inland");
				break;
			}
			const TCHAR* Markers[] = {TEXT("scifi_grand_promenade"), TEXT("next_customs"), TEXT("next_cafe"), TEXT("next_bazaar"),
				TEXT("medbay"), TEXT("hab_lobby"), TEXT("grand_transit_concourse"), TEXT("capitol_plaza")};
			const TCHAR* Harbour[] = {TEXT("next_pier"), TEXT("next_launch"), TEXT("next_salon"),
				TEXT("capitol_stairs"), TEXT("quay_patisserie"), TEXT("next_ferry"), TEXT("next_express"),
				TEXT("next_route_map"), TEXT("quay_balcony")};
			const FString Marker(TransitTrip ? TransitTrip->Spot : Spec.Id >= 89 ? Harbour[Spec.Id-89] : Markers[Spec.Id-48]);
			FVector Floor, Facing;
			if (!City->PlayerSpot(Marker, Floor, Facing))
			{
				GAutoQA.ActiveNote = TEXT("Missing player spot ") + Marker;
				GAutoQA.bStageSkipped = true;
				break;
			}
			City->UpdateCityInteriorStreaming(Floor);
			PlaceWalkerOnSiteFloor(City, Planet, Floor, Facing, true);
			GAutoQA.ActiveNote = Marker;
			break;
		}
		case 900: case 902: case 903: case 904: case 906: case 907: case 908: case 909: case 910: case 914: case 915: case 916: case 917: case 918: case 919:
		{
			UnseatIfPiloting();
			if (!Ship || !Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			Outpost->SetShown(true);
			Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
			PlaceWalkerOnSiteFloor(Outpost, Planet, Ship->FromShipM(FVector(-10., -14., -1.45)), Ship->GetActorForwardVector(), true);
			if (Spec.Id == 914) { GAutoQA.SetDownTake.Start(*Ship); }
			else if (Spec.Id == 906) { GAutoQA.LookTake.StartSkins(Spec.Id, *Outpost, *Ship); }
			else if (Spec.Id == 902)
			{
				// Always the same high sun (BeforeQuarterSun puts it back after the stage).
				const FVector Sun = ((Ship->GetActorForwardVector()*.42-Ship->GetActorRightVector()*.9).GetSafeNormal()*.707+Ship->GetActorUpVector()*.707).GetSafeNormal();
				if (!GAutoQA.BeforeQuarterSun.IsSet()) { GAutoQA.BeforeQuarterSun = SunPlanetM; }
				SunPlanetM = planet::normalized(PlanetUnreal::ToPlanetPosition(Sun*100.))*planet::length(SunPlanetM);
				GAutoQA.LookTake.StartSkins(Spec.Id, *Outpost, *Ship, Sun);
			}
			else if (FSpaceLookTake::IsPeople(Spec.Id))
			{
				GAutoQA.LookTake.StartPeople(Spec.Id, *Outpost, Ship->FromShipM(FVector(-10., 17., -1.45)), Ship->GetActorForwardVector(), Ship->GetActorUpVector());
			}
			else
			{
				if (Spec.Id == 918 || Spec.Id == 919)
				{
					// High over the port bow, then low (BeforeQuarterSun puts it back after the stage).
					const double High = FMath::DegreesToRadians(Spec.Id == 918 ? 55. : 13.);
					const FVector Flat = (Ship->GetActorForwardVector()*.42-Ship->GetActorRightVector()*.9).GetSafeNormal();
					if (!GAutoQA.BeforeQuarterSun.IsSet()) { GAutoQA.BeforeQuarterSun = SunPlanetM; }
					SunPlanetM = planet::normalized(PlanetUnreal::ToPlanetPosition((Flat*FMath::Cos(High)+Ship->GetActorUpVector()*FMath::Sin(High))*100.))*planet::length(SunPlanetM);
				}
				GAutoQA.LookTake.Start(Spec.Id, *Ship);
			}
			if (Spec.Id == 914) { GAutoQA.SetDownTake.Step(*Ship, *Camera, ShotDir, 0., Spec.MeasureSec); }
			else { GAutoQA.LookTake.Step(Spec.Id, *Ship, *Camera, ShotDir, 0., Spec.MeasureSec); }
			SetCameraLook(Camera->GetActorLocation(), Camera->GetActorLocation() + Camera->GetActorForwardVector() * 1000., Ship->GetActorUpVector(), 55.f);
			GAutoQA.ActiveNote = TEXT("Surfaces of the ships and the pad");
			break;
		}
		case 905: case 911:
		{
			UnseatIfPiloting();
			if (!Ship || !Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			Outpost->SetShown(true);
			Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
			if (Spec.Id == 911 && FSpaceDashTake::AtStation() && Station)
			{
				// Nearer than the picture from outside (26), and head on.
				Station->SetShown(true);
				const FVector At = Station->ToWorld(FVector(430., 305., 95.));
				Ship->PlaceInFlight(Planet, At, (Station->ToWorld(FVector(0., 0., 20.))-At).GetSafeNormal(), Station->GetActorUpVector());
			}
			Walker->StandAt(Ship->FromShipM(Ship->StandBySeatM()+FVector(0., 0., 1.)));
			Walker->bGroundFound = true;
			Ship->SeatPilot(Walker);
			Ship->SetThirdPersonCamera(false);
			if (Player) { Player->Possess(Ship); }
			if (Spec.Id == 905) { GAutoQA.NestTake.Start(); }
			else { GAutoQA.DashTake.Start(*Ship); }
			UpdateSiteVisibility(Ship->GetActorLocation(), true);
			GAutoQA.ActiveNote = Spec.Id == 905 ? TEXT("Seated in the Shrike and in the Kestrel") : TEXT("The pilot's view in three lights, a nozzle at three powers");
			break;
		}
		case 901: case 912: case 913:
		{
			UnseatIfPiloting();
			if (!Ship || !Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			Outpost->SetShown(true);
			Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
			if (Spec.Id != 913)
			{
				PlaceWalkerOnSiteFloor(Outpost, Planet, Ship->FromShipM(FVector(-13.6, 0., -1.45)), Ship->GetActorForwardVector(), false);
			}
			else
			{
				const FVector Up = Planet->UpAt(Ship->GetActorLocation());
				Ship->PlaceInFlight(Planet, Ship->GetActorLocation()+Up*120000., Ship->GetActorForwardVector(), Up);
				Walker->StandAt(Ship->FromShipM(Ship->StandBySeatM()+FVector(0., 0., 1.)));
				Walker->bGroundFound = true;
				Ship->SeatPilot(Walker);
				if (Player) { Player->Possess(Ship); }
			}
			if (Spec.Id == 901)
			{
				// Freight in the rack for the night, none by day; the stage gives the old hold back.
				GAutoQA.BeforeHold = Economy.Hold();
				Economy.Hold().Add(TEXT("ferrite"), 8);
				Economy.Hold().Add(TEXT("medicine"), 4);
				Economy.Hold().Add(TEXT("medkit"), 4);
			}
			GAutoQA.WyvernTake.Start(Spec.Id, *Ship, *Walker);
			SetCameraLook(Ship->FromShipM(FVector(-16.4, 2.6, 1.3)), Ship->FromShipM(FVector(-6.8, 0., .7)), Ship->GetActorUpVector(), 56.f);
			GAutoQA.ActiveNote = Ship->HasWyvernRefit() ? TEXT("V7 Wyvern refit") : TEXT("Legacy Wyvern");
			break;
		}
		case 56:
		case 57:
		case 58:
		case 66:
		{
			UnseatIfPiloting();
			if (!Ship || !Outpost || Outpost->Pads().IsEmpty()) { GAutoQA.bStageSkipped = true; break; }
			Outpost->SetShown(true);
			Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
			Ship->SnapParts(1.0, Spec.Id == 58 ? 1.0 : 0.0);
			if (Spec.Id == 66)
			{
				PlaceWalkerOnSiteFloor(Outpost, Planet, Ship->FromShipM(FVector(3.25, -4.15, -1.45)),
					Ship->GetActorRightVector(), true);
				GAutoQA.ActiveNote = TEXT("Open the exterior service hatch using the latch");
				break;
			}
			const FVector Eyes[] = {FVector(24., -19., 10.), FVector(-22., 21., 11.), FVector(-14.2, 0.55, 1.08)};
			const FVector Look[] = {FVector(1.3, 0., 1.), FVector(-0.2, 0., 1.), FVector(-6.7, 0., 1.12)};
			const float Lens[] = {51.f, 52.f, 61.f};
			const int32 Slot = Spec.Id - 56;
			SetCameraLook(Ship->FromShipM(Eyes[Slot]), Ship->FromShipM(Look[Slot]), Ship->GetActorUpVector(), Lens[Slot]);
			GAutoQA.ActiveNote = Ship->HasWyvernRefit() ? TEXT("V7 Wyvern refit") : TEXT("Legacy Wyvern");
			break;
		}
		default:
			GAutoQA.bStageSkipped = true;
			break;
		}

		// Ensure the target planet updates immediately on the setup frame.
		if (APlanetActor* Body = GAutoQA.ActiveBody.Get())
		{
			if (Body != Planet.Get())
			{
				const FVector ViewCm = bAutoQACameraActive ? Camera->GetActorLocation()
					: (Ship->HasPilot() ? Ship->GetActorLocation() : Walker->GetActorLocation());
				Body->UpdateFor(Body->ToPlanetM(ViewCm));
			}
		}

		// A new stage is always a hard cut, even if the camera actor is reused
		// just a few metres away. Give TSR and Lumen a fresh history once.
		if (!GAutoQA.bStageSkipped && Player && Player->PlayerCameraManager)
		{
			Player->PlayerCameraManager->SetGameCameraCutThisFrame();
		}
		GAutoQA.SubStage = GAutoQA.bStageSkipped ? 3 : 1;
		UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] stage %d/%d (#%02d %s) setup: %s"),
			GAutoQA.PlanCursor + 1, GAutoQA.StageIndices.Num(), Spec.Id, Spec.Name, *GAutoQA.ActiveNote);
		return;
	}

	// Intermediate PNG readbacks are synchronous. Mark the following frame
	// without censoring the raw timings, and allow identical performance
	// runs to omit just those extra stills. The final view is always kept.
	static const bool bNoInserts = FParse::Param(FCommandLine::Get(), TEXT("AutoQANoInserts"));
	static FString PreviousInsert;
	if (GAutoQA.SubStage == 2 && DeltaSeconds > .095f)
	{
		UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] HITCH #%d at %.3fs dt=%.1fms previous_insert=%s game=%.1f render=%.1f gpu=%.1f"),
			Spec.Id,GAutoQA.SampleSec,DeltaSeconds*1000.,PreviousInsert.IsEmpty() ? TEXT("-") : *PreviousInsert,
			FPlatformTime::ToMilliseconds(GGameThreadTime),FPlatformTime::ToMilliseconds(GRenderThreadTime),
			FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles()));
	}
	PreviousInsert.Reset();
	const bool bExistingShot = FScreenshotRequest::IsScreenshotRequested();
	ON_SCOPE_EXIT
	{
		if (!bExistingShot && GAutoQA.SubStage < 3 && FScreenshotRequest::IsScreenshotRequested())
		{
			if (bNoInserts) { FScreenshotRequest::Reset(); }
			else { PreviousInsert = FPaths::GetCleanFilename(FScreenshotRequest::GetFilename()); }
		}
	};

	GAutoQA.Clock += DeltaSeconds;
	// Counter service restarts the action clock. Never rewind the clock
	// used for the frame recorder, including during the handoff.
	if (GAutoQA.SubStage == 3) { GAutoQA.PostSampleSec += DeltaSeconds; }
	const double ReviewTime = GAutoQA.SubStage == 1 ? FMath::Min(-.001,GAutoQA.Clock-Spec.SettleSec) :
		GAutoQA.SampleSec + GAutoQA.PostSampleSec;
	int32 ClipFrame=INDEX_NONE;
	SpaceReview::Tick(Spec.Id,FSpaceFlightVisit::IsCase(Spec.Id)
		? GAutoQA.FlightVisit.ClipTime(ReviewTime) : ReviewTime,ShotDir,&ClipFrame);
	if (SpaceQuarterSurvey::IsShot(Spec.Id) && !GAutoQA.bStageSkipped && City && Camera
		&& SpaceQuarterSurvey::Moving() && GAutoQA.SubStage <= 2)
	{
		const auto Lens = SpaceQuarterSurvey::View(Spec.Id, ReviewTime);
		SetCameraLook(City->ToWorld(Lens.Eye), City->ToWorld(Lens.Target), City->GetActorUpVector(), Lens.Fov);
		if (ClipFrame != INDEX_NONE)
		{
			UE_LOG(LogAutoQA, Display, TEXT("[quarter-frame] id=%d frame=%d sec=%.5f x=%.5f y=%.5f z=%.5f"),
				Spec.Id, ClipFrame, ReviewTime, Lens.Eye.X, Lens.Eye.Y, Lens.Eye.Z);
		}
	}
	if (SpaceWindwardSurvey::IsShot(Spec.Id) && !GAutoQA.bStageSkipped && City && Camera
		&& SpaceWindwardSurvey::Moving() && GAutoQA.SubStage <= 2)
	{
		const auto Lens = SpaceWindwardSurvey::View(Spec.Id, ReviewTime);
		SetCameraLook(City->ToWorld(Lens.Eye), City->ToWorld(Lens.Target), City->GetActorUpVector(), Lens.Fov);
		if (ClipFrame != INDEX_NONE)
		{
			UE_LOG(LogAutoQA, Display, TEXT("[windward-frame] id=%d frame=%d sec=%.5f x=%.5f y=%.5f z=%.5f"),
				Spec.Id, ClipFrame, ReviewTime, Lens.Eye.X, Lens.Eye.Y, Lens.Eye.Z);
		}
	}
	if (Spec.Id==392 && !GAutoQA.bStageSkipped && GAutoQA.SubStage<=2)
	{
		MeadowPass(FMath::Max(0.,ReviewTime),ClipFrame);
	}

	if (Spec.Id == 66 && GAutoQA.SubStage == 1)
	{
		ASpaceCharacter::FCommands Hand;
		if (GAutoQA.ActionStep == 0 && GAutoQA.Clock > .65)
		{
			Hand.bUse = true;
			GAutoQA.ActionStep = 1;
		}
		else if (GAutoQA.ActionStep == 1 && GAutoQA.Clock > 1.75 && Ship->ServiceHatchState() > .99)
		{
			GAutoQA.ActionStep = 2;
			SetCameraLook(Ship->FromShipM(FVector(4.22, -4.63, .16)), Ship->FromShipM(FVector(3.19, -2.68, .27)),
				Ship->GetActorUpVector(), 63.f);
		}
		Walker->Script = Hand;
	}

	if (TransitTrip && GAutoQA.SubStage == 1)
	{
		ASpaceCharacter::FCommands Pass;
		if (GAutoQA.ActionStep == 0 && GAutoQA.Clock > .50)
		{
			Pass.PitchRad = TransitTrip->PitchRad;
			GAutoQA.ActionStep = 1;
		}
		else if (GAutoQA.ActionStep == 1 && GAutoQA.Clock > 1.)
		{
			Pass.bUse = true;
			GAutoQA.ActionStep = 2;
		}
		Walker->Script = Pass;
	}
	if ((Spec.Id == 64 || Spec.Id == 65) && GAutoQA.SubStage == 1)
	{
		ASpaceShip::FCommands Descent;
		if (!Ship->IsLanded())
		{
			Descent.Up = -1.;
		}
		else if (GAutoQA.TouchdownSec < 0.)
		{
			GAutoQA.TouchdownSec = GAutoQA.Clock;
			GAutoQA.bActionOk = Ship->IsGearDown();
		}
		GAutoQA.PeakStrokeM = FMath::Max(GAutoQA.PeakStrokeM, Ship->GearStrokeM());
		Ship->Script = Descent;
	}

	if (Spec.Id == 60 && GAutoQA.SubStage < 3)
	{
		ASpaceShip::FCommands Hand;
		Hand.bLook = true;
		if (GAutoQA.ActionStep == 0 && GAutoQA.Clock > 0.74)
		{
			Hand.Look = FVector2D(-0.90949, -0.61155);
			GAutoQA.ActionStep = 1;
		}
		else if (GAutoQA.ActionStep == 1 && GAutoQA.Clock > 1.70)
		{
			Hand.bPanelClick = true;
			GAutoQA.ActionStep = 2;
		}
		else if (GAutoQA.ActionStep == 2 && GAutoQA.Clock > 2.05)
		{
			const auto Display = Ship->BuildMfdTelemetry();
			GAutoQA.bActionOk = Display.PowerPips[0] == 4 && Display.PowerPips[1] == 1 && Display.PowerPips[2] == 1;
			UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] Power screen=%d distribution=%d/%d/%d"),
				Ship->FocusedCockpitMfd(), Display.PowerPips[0], Display.PowerPips[1], Display.PowerPips[2]);
			Hand.Look = FVector2D(0.28629, 0.04623);
			GAutoQA.ActionStep = 3;
		}
		Ship->Script = Hand;
	}

	if (SpaceSurfaceDetail::IsMoving(Spec.Id) && GAutoQA.SubStage == 2 && !GAutoQA.bStageSkipped)
	{
		if (auto* Land = GAutoQA.ActiveBody.Get())
		{
			Camera->SetActorLocation(GAutoQA.Surface.Move(*Land, GAutoQA.SampleSec));
		}
	}
	if (Spec.Id>=272 && Spec.Id<=275 && !GAutoQA.bStageSkipped && GAutoQA.SubStage==2)
	{
		DesertPass(GAutoQA.SampleSec,false);
	}
	if (Spec.Id>=336 && Spec.Id<=343 && !GAutoQA.bStageSkipped && GAutoQA.SubStage==2)
	{
		SurveyGlobe(GAutoQA.SampleSec,false);
	}
	if (Spec.Id>=252 && Spec.Id<=255 && !GAutoQA.bStageSkipped && GAutoQA.SubStage==2)
	{
		Aerial(GAutoQA.SampleSec,false);
	}

	if ((Spec.Id == 190 || Spec.Id == 191) && !GAutoQA.bStageSkipped && GAutoQA.SubStage == 2)
	{
		if (Spec.Id == 191 && Player && !bAutoQACameraActive)
		{
			bAutoQACameraActive = true;
			Player->SetViewTarget(Camera);
			if (Player->PlayerCameraManager) { Player->PlayerCameraManager->SetGameCameraCutThisFrame(); }
		}
		GAutoQA.Meadow.Walk(*Walker,*Camera,Spec.Id == 191,GAutoQA.SampleSec,DeltaSeconds,CoverPressure());
	}

	if (FSpaceFieldTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage == 2)
	{
		GAutoQA.Field.Tick(*this,*Walker,*Outpost,*Camera,bAutoQACameraActive,ShotDir,DeltaSeconds);
	}
	if (FSpaceReplyTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage == 1)
	{
		GAutoQA.Reply.Greet(*Walker,DeltaSeconds);
	}
	if (FSpaceReplyTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage == 2)
	{
		GAutoQA.Reply.Step(*this,*Walker,DeltaSeconds,ShotDir);
	}
	if (FSpacePadTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage == 2)
	{
		GAutoQA.PadVisit.Step(*this,*Walker,DeltaSeconds,ShotDir);
	}
	if (FSpaceResidentTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage<3)
	{
		GAutoQA.Acting.Step(*Walker,*Camera,ShotDir,DeltaSeconds,GAutoQA.SubStage==2);
	}
	if (FSpacePanelTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage<3)
	{
		GAutoQA.Panel.Step(*Walker,*Camera,bAutoQACameraActive,ShotDir,DeltaSeconds,GAutoQA.SubStage==2);
	}

	if (FSpaceStreetTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Neighbours.Visit(*this, *Walker, DeltaSeconds);
	}

	if (FSpaceFlightVisit::IsCase(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage == 2)
	{
		GAutoQA.FlightVisit.Step(*this,*Outpost,*Walker,*Ship,*Camera,bAutoQACameraActive,Spec.Id,ShotDir,DeltaSeconds);
	}
	if (FSpaceWalkTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage == 2)
	{
		GAutoQA.Introduction.Visit(*this, *Walker, ShotDir, Spec.Id, DeltaSeconds);
	}

	if (Spec.Id == 123 && !GAutoQA.bStageSkipped && GAutoQA.SubStage == 2)
	{
		GAutoQA.Courier.Visit(*this, *Walker, ShotDir, DeltaSeconds);
	}

	if (Spec.Id == 102 && Outpost && Planet && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Galley.Visit(*this, *Walker, *Outpost, *Planet, *Camera, bAutoQACameraActive, ShotDir, DeltaSeconds);
	}

	if (Spec.Id == 85 && Outpost && GAutoQA.SubStage == 1 && !GAutoQA.Resident.IsValid() && GAutoQA.Clock > .34)
	{
		// Choose a real pedestrian by observed travel, never by a fixed
		// name or by injecting a path. The player still has to acquire
		// the prompt after the subject has walked off the original mark.
		for (auto& Pair : GAutoQA.Pedestrians)
		{
			ASpaceNpc* Candidate = Pair.Key.Get();
			if (!Candidate || !Candidate->CanConverse() || Candidate->Person() < 0) { continue; }
			const double Travel = FVector::VectorPlaneProject(Candidate->FloorPoint()-Pair.Value, Outpost->GetActorUpVector()).Size();
			if (Travel < 28. || Travel > 700.) { continue; }
			FVector Point;
			if (!Candidate->FindTalkApproach(Walker, Point)) { continue; }
			GAutoQA.ApproachTime = GAutoQA.Clock;
			GAutoQA.Resident = Candidate;
			PlaceWalkerOnSiteFloor(Outpost, Planet, Point, (Candidate->FloorPoint()-Point).GetSafeNormal(), true);
			GAutoQA.ActiveNote = FString::Printf(TEXT("%s moved %.0f cm before approach"), *Candidate->Name(), Travel);
			break;
		}
	}

	if (Spec.Id == 172 && Outpost && !GAutoQA.bStageSkipped && GAutoQA.SubStage == 2)
	{
		const FVector Feet = Walker->GetActorLocation() - Outpost->GetActorUpVector()*Walker->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
		const FVector Here = Outpost->GetActorTransform().InverseTransformPositionNoScale(Feet);
		GAutoQA.MinStep = FMath::Min(GAutoQA.MinStep, Here.Z);
		GAutoQA.MaxStep = FMath::Max(GAutoQA.MaxStep, Here.Z);
		ASpaceCharacter::FCommands Crossing;
		Crossing.bWalk = true;
		Crossing.Forward = Here.Y > -4420. ? 1. : 0.;
		Walker->Script = Crossing;
		GAutoQA.bActionOk = Here.Y < -4390. && Here.Y > -4590. && FMath::Abs(Here.X+4143.)<52.
			&& Walker->bGroundFound && !Walker->IsManualCrouching();
	}
	const bool bVisit = Spec.Id == 171 || Spec.Id == 173;
	if (((Spec.Id >= 42 && Spec.Id <= 46) || Spec.Id == 85 || bVisit) && GAutoQA.SubStage < 3)
	{
		ASpaceNpc* Subject = GAutoQA.Resident.Get();
		if (Spec.Id == 44)
		{
			GAutoQA.bActionOk = Factions.LetterRecipient() && LocalGuide.IsValid()
				&& LocalGuide->Person() == Factions.LetterRecipient()->Id && !MenuStack.IsOpen();
		}
		else if (Subject)
		{
			if (GAutoQA.ActionStep == 0 && Subject->HasAppearance())
			{
				// Follow a walking recipient with normal view input. Do not
				// press F until the expected person owns the actual prompt.
				const FVector UpAxis = Walker->GetActorUpVector();
				const FVector Forward = FVector::VectorPlaneProject(Walker->LookDirection(), UpAxis).GetSafeNormal();
				const FVector Right = FVector::CrossProduct(UpAxis, Forward);
				const FVector From = Walker->GetActorLocation() + UpAxis * 73.;
				const FVector To = bVisit ? Subject->TalkPoint() : Subject->GetActorLocation() + Subject->GetActorUpVector() * 48.;
				const FVector Ray = (To - From).GetSafeNormal();
				const double Yaw = FMath::Atan2(FVector::DotProduct(Ray, Right), FVector::DotProduct(Ray, Forward));
				const double Pitch = FMath::Asin(FMath::Clamp(FVector::DotProduct(Ray, UpAxis), -1., 1.));
				ASpaceCharacter::FCommands Use;
				Use.YawRad = FMath::Clamp(Yaw, -.18, .18);
				Use.PitchRad = FMath::Clamp(Pitch - Walker->LookPitchRad(), -.15, .15);
				if (GAutoQA.Clock > GAutoQA.ApproachTime + .45 && Walker->IsFocusingOn(Subject) && FMath::Abs(Yaw) < .12)
				{
					Use.bUse = true;
					GAutoQA.ActionStep = 1;
					UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] Conversation focused %s at %.0f cm after %.2f s"),
						*Subject->Name(), (To - From).Size(), GAutoQA.Clock);
				}
				Walker->Script = Use;
			}
			else if (GAutoQA.ActionStep == 1)
			{
				Walker->Script = ASpaceCharacter::FCommands();
				if (Subject->InDialogue() && MenuStack.IsOpen())
				{
					const FSpacePerson* Person = Factions.Person(Subject->Person());
					if ((Spec.Id == 42 || Spec.Id == 85 || bVisit) && MenuStack.Find(TEXT("What keeps you")))
					{
						MenuStack.Pick();
						GAutoQA.bActionOk = !MenuStack.Page().SpokenLine.IsEmpty() && Person && Person->Visits > 0
							&& MenuStack.Page().Rows.Num() == 3 && Dialogue.bStory;
						if (GAutoQA.bActionOk)
						{
							const int32 Before = Person->Regard;
							const bool bFirst = Person->StoryAnswer == INDEX_NONE;
							MenuStack.PickResponse(0);
							GAutoQA.bActionOk = !Dialogue.bStory && Person->StoryAnswer != INDEX_NONE
								&& Person->Regard == FMath::Min(50, Before + (bFirst ? 3 : 0));
						}
					}
					else if (Spec.Id == 43 && MenuStack.Find(TEXT("Need a hand")))
					{
						MenuStack.Pick();
						GAutoQA.bActionOk = MenuStack.Find(TEXT("I'll take it"));
					}
					else if (Spec.Id == 45 && Factions.LetterRecipient() == Person && Person)
					{
						MenuStack.PickResponse(0);
						GAutoQA.bActionOk = !Factions.LetterRecipient() && Economy.Credits() == GAutoQA.CreditsBefore + FSpaceFactions::LetterPay
							&& !Factions.DeliverLetter(Subject->Person(), Economy.Day());
					}
					else if (Spec.Id == 46)
					{
						GAutoQA.bActionOk = Person && (GAutoQA.StageIndices.Num() == 1 || (Person->Visits >= 2 && Person->LastFavourDay == Economy.Day()))
							&& MenuStack.Find(TEXT("Trade goods"));
					}
					GAutoQA.ActionStep = 2;
					if ((Spec.Id == 42 || Spec.Id == 45) && FParse::Param(FCommandLine::Get(),TEXT("ReviewReplies")))
					{
						const int32 Count = MenuStack.Exchanges();
						const int32 Cursor = MenuStack.Cursor();
						const int32 Regard = Person ? Person->Regard : 0;
						const auto Credits = Economy.Credits();
						const FString Line = Dialogue.Line;
						MenuStack.Refresh();
						bool bHistory = Count >= 2 && MenuStack.ToggleHistory() && MenuStack.Reading()
							&& !MenuStack.PickResponse(0) && !MenuStack.RepeatReply();
						if (bHistory)
						{
							const FString Recent = MenuStack.ReadingLine();
							MenuStack.Left();
							MenuStack.Pick();
							bHistory &= Count == 2 || MenuStack.ReadingLine() != Recent;
							MenuStack.Right();
							bHistory &= MenuStack.ReadingLine() == Recent;
							MenuStack.Back();
						}
						const bool bReplay = MenuStack.RepeatReply() && Subject->FinishingReply();
						const bool bStable = MenuStack.Exchanges() == Count && MenuStack.Cursor() == Cursor &&
							Dialogue.Line == Line && Person && Person->Regard == Regard && Economy.Credits() == Credits;
						GAutoQA.bActionOk &= bHistory && bReplay && bStable;
						UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] TRANSCRIPT #%d turns=%d text=%d replay=%d stable=%d"),
							Spec.Id, Count, bHistory, bReplay, bStable);
						if (Spec.Id == 42 && bHistory) { MenuStack.ToggleHistory(); }
					}
				}
			}
			if (USkeletalMeshComponent* Face = SpaceMetaHuman::FindFaceComponent(Subject))
			{
				if (USpaceFaceAnimInstance* Rig = Cast<USpaceFaceAnimInstance>(Face->GetAnimInstance()))
				{
					GAutoQA.PeakJaw = FMath::Max(GAutoQA.PeakJaw, static_cast<double>(Rig->BpJawOpenAlpha));
					GAutoQA.PeakBrow = FMath::Max(GAutoQA.PeakBrow, static_cast<double>(Rig->AccentBrow));
					const USkeletalMeshComponent* SpeakerBody = Subject->BodyMesh();
					const USpaceAnimInstance* SpeakerPose = SpeakerBody ? Cast<USpaceAnimInstance>(SpeakerBody->GetAnimInstance()) : nullptr;
					if (SpeakerPose && SpeakerPose->Bridge.bSpeakingToPlayer)
					{
						GAutoQA.Mouth.Observe(*Face, *Rig);
						GAutoQA.PeakHands = FMath::Max(GAutoQA.PeakHands, static_cast<double>(SpeakerPose->BpUpperBodyOverlayWeight));
						// Measure the actual RigLogic eye bones after initial acquisition, outside
						// intentional blinks and glances. A zero count means no valid face sample.
						if (SpeakerPose->Bridge.ReplyTime > .60f && Rig->BpBlinkAlpha < .1f
							&& FMath::Abs(SpeakerPose->Bridge.SpeechCue.Glance) < .1f && Face->GetSkeletalMeshAsset())
						{
							const auto& Ref = Face->GetSkeletalMeshAsset()->GetRefSkeleton();
							for (const FName Eye : {FName(TEXT("FACIAL_L_Eye")), FName(TEXT("FACIAL_R_Eye"))})
							{
								const int32 Bone = Ref.FindBoneIndex(Eye);
								if (Bone == INDEX_NONE) { continue; }
								FQuat Rest = FQuat::Identity;
								for (int32 Joint = Bone; Joint != INDEX_NONE; Joint = Ref.GetParentIndex(Joint))
								{
									Rest = Ref.GetRefBonePose()[Joint].GetRotation() * Rest;
								}
								const FTransform Actual = Face->GetSocketTransform(Eye);
								const FVector Looking = (Actual.GetRotation() * Rest.Inverse()).RotateVector(FVector::RightVector);
								const FVector Aim = (Walker->InteractionHeadCm() - Actual.GetLocation()).GetSafeNormal();
								GAutoQA.EyeErrorDeg.Add(FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(FVector::DotProduct(Aim, Looking), -1., 1.))));
							}
						}
					}
				}
			}
		}
	}

	if (FSpaceSaffronTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Saffron.Walk(*Walker, ShotDir, DeltaSeconds);
		if (const ASpaceNpc* Server = GAutoQA.Saffron.Serving())
		{
			GAutoQA.Service.Observe(*Walker, *Server, ShotDir);
		}
	}
	if (FSpaceCapitalTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Capital.Walk(*Walker, ShotDir, DeltaSeconds);
	}
	if (FSpaceShuttleTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Starling.Walk(*this,*Walker,ShotDir,DeltaSeconds);
	}
	if (FSpaceRainTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.WaterShift.Walk(*this,*Walker,ShotDir,DeltaSeconds);
	}
	if (FSpaceArcadeTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Arcade.Walk(*this,*Walker,ShotDir,DeltaSeconds);
	}
	if (FSpaceAvenueTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Avenue.Walk(*this,*Walker,ShotDir,DeltaSeconds);
	}
	if (FSpaceTernTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Tern.Walk(*this,*Walker,ShotDir,DeltaSeconds);
	}
	if (FSpaceStreetcarTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Streets.Walk(*Walker, ShotDir, DeltaSeconds);
	}
	if (FSpaceConcordTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Concord.Walk(*Walker, ShotDir, DeltaSeconds);
	}
	if (FSpaceFerryTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Ferry.Walk(*Walker, ShotDir, DeltaSeconds);
	}

	if (FSpaceOrbitalTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Orbital.Walk(*Walker, ShotDir, DeltaSeconds);
	}

	if (FSpaceMedinaTake::IsScenario(Spec.Id)
		&& !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.Medina.Walk(*Walker, GAutoQA.Clock, ShotDir, DeltaSeconds);
	}

	if (FSpaceMotionTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.MotionTake.Step(Spec.Id, *Walker, *Camera, ShotDir,
			GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds, Spec.MeasureSec);
	}
	if (FSpaceWardrobeTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.WardrobeTake.Step(Spec.Id, *Camera, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., Spec.MeasureSec);
	}
	if (FSpaceWyvernTake::Is(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		if (Spec.Id == 901 && GAutoQA.SubStage == 2 && FSpaceWyvernTake::ByDay(GAutoQA.SampleSec) && Economy.Hold().Stacks().Num() > 0) { Economy.Hold().Clear(); }
		GAutoQA.WyvernTake.Step(Spec.Id, *Ship, *Walker, *Camera, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds, Spec.MeasureSec);
	}
	if ((Spec.Id == 905 || Spec.Id == 911 || Spec.Id == 901) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		const double High = FMath::DegreesToRadians(Spec.Id == 901 ? FSpaceWyvernTake::SunDeg(GAutoQA.SubStage == 2 ? GAutoQA.SampleSec : 0.)
			: Spec.Id == 905 ? GAutoQA.NestTake.Step(*Ship, *Walker, *Camera, Player, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., Spec.MeasureSec, [&]
			{
				UnseatIfPiloting();
				Ship->ParkOnPad(Planet, Outpost->Pads()[0]);
				Walker->StandAt(Ship->FromShipM(Ship->StandBySeatM()+FVector(0., 0., 1.)));
				Walker->bGroundFound = true;
				Ship->SeatPilot(Walker);
				Ship->SetThirdPersonCamera(false);
				if (Player) { Player->Possess(Ship); }
			})
			: GAutoQA.DashTake.Step(*Ship, *Camera, Player, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., Spec.MeasureSec));
		// (From ahead and to port; the stage after this one gets the old sun back. In front of the station it stays where it is.)
		if (!GAutoQA.BeforeQuarterSun.IsSet()) { GAutoQA.BeforeQuarterSun = SunPlanetM; }
		const FVector Flat = (Ship->GetActorForwardVector()*.8-Ship->GetActorRightVector()*.6).GetSafeNormal();
		if (Spec.Id != 911 || !FSpaceDashTake::AtStation()) { SunPlanetM = planet::normalized(PlanetUnreal::ToPlanetPosition((Flat*FMath::Cos(High)+Ship->GetActorUpVector()*FMath::Sin(High))*100.))*planet::length(SunPlanetM); }
	}
	if (Spec.Id == 914 && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.SetDownTake.Step(*Ship, *Camera, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., Spec.MeasureSec);
	}
	if (FSpaceLookTake::Is(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.LookTake.Step(Spec.Id, *Ship, *Camera, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., Spec.MeasureSec);
	}
	if (FSpaceHoldTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.HoldTake.Step(Spec.Id, *Walker, *Camera, ShotDir,
			GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds, Spec.MeasureSec);
	}
	if (FSpaceFightTake::Is(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.FightTake.Step(Spec.Id, *Camera, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds, Spec.MeasureSec);
	}
	if (FSpaceActTake::Is(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.ActTake.Move(Spec.Id, *Camera, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds, Spec.MeasureSec);
	}
	if (FSpaceHudTake::Is(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.HudTake.Step(Spec.Id, *this, *Walker, GAutoQA.Resident.Get(), ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds);
	}
	if (FSpaceHoldTake::IsGuard(Spec.Id) && GAutoQA.Resident.IsValid() && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.HoldTake.StepGuard(Spec.Id, *GAutoQA.Resident, *Walker, *Camera, ShotDir,
			GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds, Spec.MeasureSec);
	}
	if (FSpaceCrewTake::IsClip(Spec.Id) && GAutoQA.Resident.IsValid() && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.CrewTake.StepClip(Spec.Id, *GAutoQA.Resident, *Camera, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., Spec.MeasureSec);
	}
	if (FSpacePatronTake::Is(Spec.Id) && City && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		auto& Take = GAutoQA.PatronTake;
		// (-CarryDay: the same walk as beside the pads, through the city's streets to its stalls.)
		if (Spec.Id == 784 && FSpaceCarryTake::Day() && Walker) { GAutoQA.CarryTake.Step(*City, *Walker, *Camera, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds, Spec.MeasureSec); }
		else if (Take.Step(Spec.Id, *City, *Camera, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., Spec.MeasureSec))
		{
			// (Put down somewhere, the player has the picture too, from their own eyes. It belongs to the lens the checks look through.)
			const FTransform Lens = Camera->GetActorTransform();
			const float Fov = Camera->GetCameraComponent()->FieldOfView;
			PlaceWalkerOnSiteFloor(City, Planet, Take.Floor(), FVector::VectorPlaneProject(Take.Target()-Take.Eye(), City->GetActorUpVector()).GetSafeNormal(), true);
			static const bool bPriorEyes = FParse::Param(FCommandLine::Get(), TEXT("PriorPatronEyes"));
			if (!bPriorEyes)
			{
				SetCameraLook(Lens.GetLocation(), Lens.GetLocation()+Lens.GetUnitAxis(EAxis::X)*100., City->GetActorUpVector(), Fov);
			}
		}
		if (Walker) { Walker->GetRootComponent()->SetHiddenInGame(true, true); }
	}
	if (FSpaceDailyTake::Is(Spec.Id) && Outpost && Walker && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.DailyTake.Step(*Outpost, *Walker, *Camera, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds, Spec.MeasureSec);
	}
	if (FSpaceStopTake::Is(Spec.Id) && Walker && Camera && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.StopTake.Step(*Walker, *Camera, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds);
	}
	if (FSpaceBodyTake::Is(Spec.Id) && Outpost && Walker && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.BodyTake.Step(*Outpost, *Walker, *Camera, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds, Spec.MeasureSec);
	}
	if (FSpaceCarryTake::Is(Spec.Id) && Outpost && Walker && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.CarryTake.Step(*Outpost, *Walker, *Camera, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds, Spec.MeasureSec);
	}
	if (FSpaceCrewTake::IsAboard(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		// (The captain's first-person body has no head, and these cameras stand outside it.)
		if (Walker) { Walker->GetRootComponent()->SetHiddenInGame(true, true); }
		GAutoQA.CrewTake.StepAboard(Spec.Id, *this, *Ship, *Camera, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., Spec.MeasureSec);
	}
	if (FSpaceDogfightTake::Is(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.DogfightTake.Step(Spec.Id, *Ship, *Camera, ShotDir, GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds, Spec.MeasureSec);
	}
	if (FSpacePlanetTake::Is(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		PlanetView(GAutoQA.SubStage == 2 ? GAutoQA.SampleSec + DeltaSeconds : 0., DeltaSeconds);
	}
	if (SpaceBodyTape::On())
	{
		static int32 Taped = 0;
		const int32 Wanted = GAutoQA.SubStage == 2 && !GAutoQA.bStageSkipped ? Spec.Id : 0;
		if (Wanted != Taped) { Taped = Wanted; if (Wanted) { SpaceBodyTape::Stage(Wanted); SpaceBodyThings::Stage(Wanted); } else { SpaceBodyTape::Close(); SpaceBodyThings::Close(); } }
		if (Wanted && GetWorld()) { SpaceBodyThings::Write(*GetWorld()); }
	}
	{
		// -QAFilm keeps every drawn frame of a stage, to see flicker and motion rather than poses.
		static const bool bFilm = FParse::Param(FCommandLine::Get(), TEXT("QAFilm"));
		static int32 FilmStage = INDEX_NONE, FilmFrame = 0, FilmMost = 200, FilmEach = 1, FilmStep = 0;
		// (-QAFilmOnly=789+792 films those stages and leaves the rest of the suite as stills.)
		static FString FilmOnly;
		static const bool bSome = FParse::Value(FCommandLine::Get(), TEXT("QAFilmOnly="), FilmOnly);
		if (bFilm && !GAutoQA.bStageSkipped && GAutoQA.SubStage == 2 && (!bSome || FilmOnly.Contains(FString::FromInt(Spec.Id))))
		{
			if (FilmStage != Spec.Id)
			{
				FilmStage = Spec.Id;
				FilmFrame = 0;
				FParse::Value(FCommandLine::Get(), TEXT("QAFilmMost="), FilmMost);
				IFileManager::Get().MakeDirectory(*(ShotDir / FString::Printf(TEXT("film_%d"), Spec.Id)), true);
				// (-QAFilmLong=852: that stage from beginning to end, every third frame; encode.py reads beside them how fast they are to be shown.)
				FString Long;
				FilmEach = FParse::Value(FCommandLine::Get(), TEXT("QAFilmLong="), Long) && Long.Contains(FString::FromInt(Spec.Id)) ? 3 : 1;
				// (-QAFilmLongEach=1: every frame of it.)
				if (FilmEach > 1) { FParse::Value(FCommandLine::Get(), TEXT("QAFilmLongEach="), FilmEach); FilmEach = FMath::Clamp(FilmEach, 1, 30); FilmMost = 12000/FilmEach; FFileHelper::SaveStringToFile(FString::FromInt(30/FilmEach), *(ShotDir / FString::Printf(TEXT("film_%d/fps.txt"), Spec.Id))); }
				FilmStep = 0;
				// (-QAFilmSkip=600: that many frames go by before the first is kept, until the land and its woods have come.)
				int32 Skip = 0;
				if (FParse::Value(FCommandLine::Get(), TEXT("QAFilmSkip="), Skip)) { FilmStep = -FMath::Max(0, Skip); }
			}
			if (FilmStep < 0) { ++FilmStep; }
			else if (FilmFrame < FilmMost && FilmStep++ % FilmEach == 0 && !FScreenshotRequest::IsScreenshotRequested())
			{
				FScreenshotRequest::RequestScreenshot(ShotDir / FString::Printf(TEXT("film_%d/%04d.jpg"), Spec.Id, FilmFrame++), false, false);
			}
		}
	}
	if (FSpaceBenchTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && GAutoQA.SubStage < 3)
	{
		GAutoQA.BenchTake.Step(*Walker,*Camera,ShotDir,GAutoQA.SubStage==2 ? GAutoQA.SampleSec+DeltaSeconds : 0.,DeltaSeconds);
	}

	// Track actual residents going about their schedules. Keep the lens in the local
	// tangent frame and sample real skeletal motion independently of capsule speed.
	if (Spec.Id >= 35 && Spec.Id <= 40 && GAutoQA.SubStage < 3)
	{
		ASpaceNpc* Resident = GAutoQA.Resident.Get();
		AActor* Subject = Spec.Id <= 36 ? static_cast<AActor*>(Walker.Get()) : static_cast<AActor*>(Resident);
		if (!Subject)
		{
			GAutoQA.bStageSkipped = true;
			GAutoQA.SubStage = 3;
			return;
		}
		USkeletalMeshComponent* SeenBody = Resident ? Resident->BodyMesh() : Walker->GetMesh();
		SpaceReviewCamera::Track(*Camera, *Subject,
			[Stage=Spec.Id, MeshRef=TWeakObjectPtr<USkeletalMeshComponent>(SeenBody)](ACameraActor& Lens, AActor& Person)
		{
			const FVector Up = Person.GetActorUpVector();
			const FVector Forward = Person.GetActorForwardVector();
			const FVector Right = Person.GetActorRightVector();
			const bool bPortrait = Stage == 35 || Stage == 37 || Stage == 39;
			const USkeletalMeshComponent* Body = MeshRef.Get();
			FVector Aim = Person.GetActorLocation() + Up * (bPortrait ? 72.0 : 7.0);
			if (bPortrait && Body && Body->GetBoneIndex(TEXT("head")) != INDEX_NONE)
			{
				const FVector Head = Body->GetSocketLocation(TEXT("head"));
				if (!Head.ContainsNaN() && FVector::DistSquared(Head, Person.GetActorLocation()) < 160.0 * 160.0)
				{
					Aim = Head + Up * 3.0;
				}
			}
			const FVector Eye = Aim + (bPortrait ? Forward * 112.0 + Right * 27.0 + Up * 5.0
				: Forward * 245.0 + Right * (Stage == 36 ? 315.0 : 115.0) + Up * 22.0);
			Lens.SetActorLocationAndRotation(Eye, FRotationMatrix::MakeFromXZ(Aim - Eye, Up).Rotator());
			Lens.GetCameraComponent()->SetFieldOfView(bPortrait ? 49.f : (Stage == 36 ? 54.f : 72.f));
		});
		if (Spec.Id == 36 && GAutoQA.SubStage == 2)
		{
			ASpaceCharacter::FCommands Step;
			Step.Forward = 1.0;
			Walker->Script = Step;
			const USkeletalMeshComponent* Mesh = Walker->GetMesh();
			const double StepCm = FVector::DotProduct(Subject->GetActorForwardVector(),
				Mesh->GetSocketLocation(TEXT("foot_l")) - Mesh->GetSocketLocation(TEXT("foot_r")));
			GAutoQA.MinStep = FMath::Min(GAutoQA.MinStep, StepCm);
			GAutoQA.MaxStep = FMath::Max(GAutoQA.MaxStep, StepCm);
		}
	}

	// Drive active flight during settle for Stage 6 so Wyvern climbs cleanly off Valehaven pad before 3P burst!
	if (Spec.Id == 41 && GAutoQA.SubStage == 1)
	{
		ASpaceShip::FCommands Climb;
		Climb.Up = Ship->AltitudeM() < 160.0 ? 1.0 : 0.14;
		Ship->Script = Climb;
	}
	if ((Spec.Id == 6 || Spec.Id == 61) && GAutoQA.SubStage == 1)
	{
		ASpaceShip::FCommands Climb;
		Climb.Up = (GAutoQA.Clock < 2.0) ? 1.0 : 0.15;
		Climb.Forward = 0.80;
		Ship->Script = Climb;
	}

	// =========================================================================
	// SubStage 1: Wait for streaming / physics settle (hard cap so we NEVER hang!)
	// =========================================================================
	if (GAutoQA.SubStage == 1)
	{
		APlanetActor* Body = GAutoQA.ActiveBody.Get() ? GAutoQA.ActiveBody.Get() : Planet.Get();
		const bool bLanding = Spec.Id == 64 || Spec.Id == 65;
		const bool bMinElapsed = GAutoQA.Clock >= Spec.SettleSec && (Spec.Id != 41 || Ship->AltitudeM() >= 160.0 || GAutoQA.Clock >= 16.)
			&& (!bLanding || (GAutoQA.TouchdownSec >= 0. && GAutoQA.Clock >= GAutoQA.TouchdownSec + 1.) || GAutoQA.Clock >= 22.);
		const bool bTraceCover = FParse::Param(FCommandLine::Get(), TEXT("TraceFieldCover"));
		bool bBodySettled = !Body || ((Spec.IsTerrainSurvey() || bTraceCover) ? Body->IsSurveyReady() : Body->IsSettled());
		if (bBodySettled && Body && Spec.IsTerrainSurvey())
		{
			bBodySettled = Body->PrepareGrassSurvey(GAutoQA.bActionOk);
		}
		// Extra time is opt-in for distinguishing a missing layer from an unfinished
		// stream. Leave the standard review cadence and gameplay budgets alone.
		static const float StreamGrace = []()
		{
			float Seconds = 6.f;
			FParse::Value(FCommandLine::Get(), TEXT("-StreamGraceSeconds="), Seconds);
			return FMath::IsFinite(Seconds) ? FMath::Clamp(Seconds, 0.f, FParse::Param(FCommandLine::Get(), TEXT("TraceFieldCover")) ? 900.f : 120.f) : 6.f;
		}();
		const bool bHardCap = GAutoQA.Clock >= (Spec.SettleSec + StreamGrace);
		// (A sky filmed before its weather was worked out showed a desert without its dust.)
		const bool bNoWeatherYet = FSpacePlanetTake::Is(Spec.Id) && Body && GAutoQA.Clock < 180. && SpaceCloudscape::IsWaiting(*Body)
			&& !FParse::Param(FCommandLine::Get(), TEXT("QAArrive")); // (-QAArrive: what somebody sees who has just come)
		if (bMinElapsed && !bNoWeatherYet && (bBodySettled || bHardCap))
		{
			// With an empty profile this has waited for the fine map to take over from the rough one, which once ended the game.
			GAutoQA.PlanetTake.bRough = FSpacePlanetTake::Is(Spec.Id) && Body && SpaceCloudscape::IsWaiting(*Body) && !FParse::Param(FCommandLine::Get(), TEXT("QAArrive"));
			// Keep the time cap and normal retirement budget. A late finish
			// during sampling cannot turn a mixed population into a matched run.
			if (Spec.IsTerrainSurvey()) { GAutoQA.bActionOk &= bBodySettled; }
			if (StreamGrace != 6.f || Spec.IsTerrainSurvey())
			{
				if (Body && FParse::Param(FCommandLine::Get(), TEXT("TraceFlightGround")))
				{
					Body->TraceFlightMaterials(Spec.Id);
				}
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] STREAM #%d elapsed=%.2f settled=%d"),
					Spec.Id, GAutoQA.Clock, int(bBodySettled));
			}
			GAutoQA.Clock = 0.0;
			GAutoQA.SubStage = 2;
		}
		return;
	}

	// =========================================================================
	// SubStage 2: Measure sustained performance + Active Motion Stutter Recorder
	// =========================================================================
	if (GAutoQA.SubStage == 2)
	{
		const double DtMs = static_cast<double>(DeltaSeconds) * 1000.0;
		GAutoQA.FrameMsSamples.Add(DtMs);
		GAutoQA.SampleSec += DeltaSeconds;
		GAutoQA.SampleGameMs += FPlatformTime::ToMilliseconds(GGameThreadTime);
		GAutoQA.SampleRenderMs += FPlatformTime::ToMilliseconds(GRenderThreadTime);
		GAutoQA.SampleGpuMs += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
		GAutoQA.SampleDraws += GNumDrawCallsRHI[0];
		GAutoQA.SampleTris += GNumPrimitivesDrawnRHI[0];

		if (FSpaceGazeReview::Enabled() && !GAutoQA.bStageSkipped)
		{
			ASpaceNpc* Focus = FSpaceResidentTake::IsScenario(Spec.Id)
				? GAutoQA.Acting.Subject() : Dialogue.Speaker.Get();
			GAutoQA.Gaze.Measure(Spec.Id,GAutoQA.SampleSec,DeltaSeconds,Focus,Player,MenuStack.Reading(),Dialogue.bService);
		}
		if (FSpaceArmReview::Enabled() && !GAutoQA.bStageSkipped)
		{
			ASpaceNpc* Focus = FSpaceResidentTake::IsScenario(Spec.Id)
				? GAutoQA.Acting.Subject() : Dialogue.Speaker.Get();
			if (!Focus && Spec.Id>=37 && Spec.Id<=40) { Focus=GAutoQA.Resident.Get(); }
			const USkeletalMeshComponent* Probe = IsValid(Focus) ? Focus->BodyMesh() : (Walker.Get() ? Walker->GetMesh() : nullptr);
			GAutoQA.Arms.Measure(Spec.Id,GAutoQA.SampleSec,DeltaSeconds,Probe);
		}

		if (Spec.Id == 81 || Spec.Id == 134)
		{
			GAutoQA.Checkout.Sample(*World, Walker->GetActorLocation(), Spec.Id, ShotDir);
		}

		// Drive active motion & record camera/boom telemetry on motion scenarios.
		if (Spec.Motion != EMotionKind::None)
		{
			const double T = GAutoQA.SampleSec;
			if (Spec.Motion == EMotionKind::OnFoot1P)
			{
				ASpaceCharacter::FCommands Walk;
				Walk.Forward = 1.0;
				Walk.Right = 0.20 * FMath::Sin(T * 2.0);
				Walk.YawRad = 0.22 * FMath::Sin(T * 1.5) * DeltaSeconds;
				Walk.bRun = true;
				Walker->Script = Walk;
			}
			else if (Spec.Motion == EMotionKind::OnFoot3P)
			{
				ASpaceCharacter::FCommands Run3P;
				Run3P.Forward = 1.0;
				Run3P.Right = 0.35 * FMath::Sin(T * 2.4);
				Run3P.YawRad = 0.45 * FMath::Sin(T * 1.8) * DeltaSeconds;
				Run3P.bRun = true;
				if (WalkAcross().Num() == 3) { Run3P.Right = Run3P.YawRad = 0.; Run3P.bRun = false; }
				Walker->Script = Run3P;
			}
			else if (Spec.Motion == EMotionKind::Ship3P)
			{
				ASpaceShip::FCommands Fly3P;
				Fly3P.Forward = 0.85;
				Fly3P.Up = 0.12;
				Fly3P.YawRad = 0.35 * FMath::Sin(T * 1.5) * DeltaSeconds;
				Fly3P.PitchRad = 0.10 * FMath::Cos(T * 1.5) * DeltaSeconds;
				if (Spec.Id == 41)
				{
					Fly3P.Up = 0.14;
					Fly3P.YawRad = Fly3P.PitchRad = 0.0;
					const double RollSeconds = FMath::Max(0.0, FMath::Min(T, 4.9) - FMath::Max(T - DeltaSeconds, 4.0));
					Fly3P.RollRad = 0.75 * RollSeconds;
				}
				Ship->Script = Fly3P;
			}

			FMotionFrameSample Sample;
			Sample.DeltaSec = DeltaSeconds;
			if (Player && Player->PlayerCameraManager)
			{
				Sample.CamLoc = Player->PlayerCameraManager->GetCameraLocation();
				Sample.CamRot = Player->PlayerCameraManager->GetCameraRotation();
			}
			else if (const UCameraComponent* CamComp = Walker->FindComponentByClass<UCameraComponent>())
			{
				Sample.CamLoc = CamComp->GetComponentLocation();
				Sample.CamRot = CamComp->GetComponentRotation();
			}

			if (Spec.Motion == EMotionKind::Ship3P)
			{
				Sample.ActorLoc = Ship->GetActorLocation();
				Sample.BoomLenCm = FVector::Dist(Sample.ActorLoc, Sample.CamLoc);
			}
			else
			{
				Sample.ActorLoc = Walker->GetActorLocation();
				const double ReportedBoom = Walker->CurrentCameraBoomCm();
				Sample.BoomLenCm = (Spec.Motion == EMotionKind::OnFoot3P && ReportedBoom > 1.0)
					? ReportedBoom
					: FVector::Dist(Sample.ActorLoc, Sample.CamLoc);
			}
			static const bool bFrameReview = FParse::Param(FCommandLine::Get(), TEXT("FrameReview"));
			if (bFrameReview)
			{
				// Capture counters in memory only. Formatting or writing the
				// trace in this loop would affect the intervals being measured.
				Sample.FrameId = GFrameCounter;
				Sample.WallSec = FPlatformTime::Seconds();
				Sample.GameMs = FPlatformTime::ToMilliseconds(GGameThreadTime);
				Sample.RenderMs = FPlatformTime::ToMilliseconds(GRenderThreadTime);
				Sample.RHIMs = FPlatformTime::ToMilliseconds(GRHIThreadTime);
				Sample.GPUMs = FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
				Sample.Draws = GNumDrawCallsRHI[0];
			}
			GAutoQA.MotionSamples.Add(Sample);
		}

		const bool bDelivered = (Spec.Id == 123 && GAutoQA.Courier.Finished())
			|| (FSpaceFlightVisit::IsCase(Spec.Id) && GAutoQA.FlightVisit.Done())
			|| (FSpaceWalkTake::IsScenario(Spec.Id) && GAutoQA.Introduction.Done())
			|| (FSpaceStreetTake::IsScenario(Spec.Id) && GAutoQA.Neighbours.Done())
			|| (FSpaceFieldTake::IsScenario(Spec.Id) && GAutoQA.Field.Done())
			|| (FSpaceReplyTake::IsScenario(Spec.Id) && GAutoQA.Reply.Done())
			|| (FSpacePadTake::IsScenario(Spec.Id) && GAutoQA.PadVisit.Done())
			|| (FSpacePanelTake::IsScenario(Spec.Id) && GAutoQA.Panel.Done())
			|| (FSpaceResidentTake::IsScenario(Spec.Id) && GAutoQA.Acting.Done())
			|| (FSpaceFerryTake::IsScenario(Spec.Id) && GAutoQA.Ferry.Finished())
			|| (FSpaceConcordTake::IsScenario(Spec.Id) && GAutoQA.Concord.Finished())
			|| (FSpaceCapitalTake::IsScenario(Spec.Id) && GAutoQA.Capital.Finished())
			|| (FSpaceStreetcarTake::IsScenario(Spec.Id) && GAutoQA.Streets.Finished())
			|| (FSpaceShuttleTake::IsScenario(Spec.Id) && GAutoQA.Starling.Finished())
			|| (FSpaceRainTake::IsScenario(Spec.Id) && GAutoQA.WaterShift.Finished())
			|| (FSpaceArcadeTake::IsScenario(Spec.Id) && GAutoQA.Arcade.Finished())
			|| (FSpaceAvenueTake::IsScenario(Spec.Id) && GAutoQA.Avenue.Finished())
			|| (FSpaceTernTake::IsScenario(Spec.Id) && GAutoQA.Tern.Finished())
			|| (FSpaceSaffronTake::IsScenario(Spec.Id) && GAutoQA.Saffron.Finished())
			|| (FSpaceMedinaTake::IsService(Spec.Id) && GAutoQA.Medina.Service.Done());
		if ((GAutoQA.SampleSec >= Spec.MeasureSec || bDelivered || (FSpacePlanetTake::Is(Spec.Id) && GAutoQA.PlanetTake.Done())) && GAutoQA.FrameMsSamples.Num() >= 15)
		{
			const int32 FrameCount = FMath::Max(1, GAutoQA.FrameMsSamples.Num());
			const double N = static_cast<double>(FrameCount);

			// Optional diagnostic. All measured intervals are already accounted for.
			// Put the marker before end-of-stage inspection and screenshot work.
			static const bool bCaptureAutoQAGpu = FParse::Param(FCommandLine::Get(), TEXT("AutoQAProfileGPU"));
			static const bool bTraceAutoQAEnd = FParse::Param(FCommandLine::Get(), TEXT("AutoQATimingMarkers"));
			if ((bCaptureAutoQAGpu || bTraceAutoQAEnd) && !GAutoQA.bStageSkipped)
			{
				const double SampleEndSec = FPlatformTime::Seconds();
				const unsigned long long SampleEndFrame = static_cast<unsigned long long>(GFrameCounter);
				const FString EndName = FString::Printf(
					TEXT("AutoQA.MeasureEnd stage=%d seq=%d frames=%d elapsed_us=%llu"),
					Spec.Id, GAutoQA.PlanCursor + 1, FrameCount,
					static_cast<unsigned long long>(GAutoQA.SampleSec * 1000000.0 + 0.5));
				TRACE_CPUPROFILER_EVENT_SCOPE_TEXT(*EndName);
				const TCHAR* CaptureState = TEXT("marker");
				if (bCaptureAutoQAGpu)
				{
#if WITH_PROFILEGPU
					// A second periodic capture makes attribution of delayed RHI tables ambiguous.
					double EverySec = 0.0;
					FParse::Value(FCommandLine::Get(), TEXT("ProfileEvery="), EverySec);
					CaptureState = EverySec > 0.0 ? TEXT("periodic-conflict")
						: (GEngine && GEngine->Exec(World, TEXT("ProfileGPU")) ? TEXT("requested") : TEXT("unavailable"));
#else
					CaptureState = TEXT("unsupported");
#endif
				}
				UE_LOG(LogAutoQA, Display,
					TEXT("[auto-qa-gpu] %s game_frame=%llu wall_s=%.6f capture=%s"),
					*EndName, SampleEndFrame, SampleEndSec, CaptureState);
			}

			FAutoQAStageMetrics M;
			int32 Detailed = 0, Distant = 0, Visible = 0, Parts = 0, Playing = 0, InRadius = 0;
			int32 OnScreen = 0, Shadows = 0, NearSite = 0, Sleeping = 0;
			double WidestRadius = 0.;
			FString WidestPart;
			const double LastFrame = World->GetTimeSeconds() - .22;
			for (TActorIterator<ASpaceNpc> Person(World); Person; ++Person)
			{
				if (!Person->HasAppearance()) { continue; }
				if (Person->IsRemotePosePaused()) { ++Sleeping; }
				if (Person->HasDistantBody()) { ++Distant; }
				else { ++Detailed; }
				if (!Person->IsHidden()) { ++Visible; }
				if (!Person->HasDistantBody() && Person->BelongsTo()) { ++NearSite; }
				if (FVector::DistSquared(Person->GetActorLocation(), Walker->GetActorLocation()) < FMath::Square(1250.0)) { ++InRadius; }
				TInlineComponentArray<UMeshComponent*, 12> Components;
				Person->GetComponents<UMeshComponent>(Components);
				for (UMeshComponent* Part : Components)
				{
					++Parts;
					if (Part && Part->WasRecentlyRendered(0.2f)) { ++Playing; }
					if (Part && Part->GetLastRenderTimeOnScreen() >= LastFrame) { ++OnScreen; }
					if (Part && Part->CastShadow && Part->WasRecentlyRendered(0.2f))
					{
						++Shadows;
						if (Part->Bounds.SphereRadius > WidestRadius)
						{
							WidestRadius = Part->Bounds.SphereRadius;
							WidestPart = Person->Trade() + TEXT("/") + Part->GetName();
						}
					}
				}
			}
			UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] PEOPLE #%d detailed=%d distant=%d visible=%d parts=%d rendered=%d within_12m=%d suspended=%d"),
				Spec.Id, Detailed, Distant, Visible, Parts, Playing, InRadius, Sleeping);
			UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] BOUNDS #%d near=%d screen=%d casters=%d radius=%.1f %s"),
				Spec.Id, NearSite, OnScreen, Shadows, WidestRadius, *WidestPart);
			if (PortraitBounce && PortraitSubject.IsValid())
			{
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] KEY #%d subject=%s visible=%d bounce=%.1f target=%.1f sky=%.3f room=%.3f key=%.3f fill=%.1f indoor=%.3f"),
					Spec.Id, *PortraitSubject->GetName(), PortraitBounce->IsVisible() && !PortraitBounce->GetOwner()->IsHidden() ? 1 : 0,
					BounceCd, BounceTargetCd, PortraitSky, PortraitRoom, PortraitKey, PortraitBounce->Intensity, SmoothIndoorFill);
				if (Walker && Dialogue.Speaker.IsValid())
				{
					const FVector Up = Walker->GetActorUpVector();
					const FVector Gap = Walker->InteractionHeadCm() - Dialogue.Speaker->TalkPoint() - 6.*Up;
					UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] TALK #%d flat=%.1f drop=%.1f seated=%d crouched=%d"),
						Spec.Id, FVector::VectorPlaneProject(Gap,Up).Size(), Gap.Dot(Up),
						Dialogue.Speaker->IsSeated()?1:0, Dialogue.bCrouchedForSeat?1:0);
				}
			}
			// Project the actual rig at the moment the frame is taken.
			// Compare faces even when a different person or pose changes the framing.
			if (Player && FParse::Param(FCommandLine::Get(),TEXT("TraceExposure")))
			{
				AActor* Model = PortraitSubject.Get();
				if (Dialogue.Speaker.IsValid()) { Model = Dialogue.Speaker.Get(); }
				if (Spec.Id == 35) { Model = Walker.Get(); }
				USkeletalMeshComponent* Head = Model ? SpaceMetaHuman::FindFaceComponent(Model) : nullptr;
				if (Head && Head->GetSkeletalMeshAsset())
				{
					FVector2D Left, Right;
					const auto Project = [Player,Head](const FName Bone,FVector2D& Pixel)
					{
						return Head->GetBoneIndex(Bone)!=INDEX_NONE &&
							Player->ProjectWorldLocationToScreen(Head->GetSocketLocation(Bone),Pixel);
					};
					if (Project(TEXT("FACIAL_L_Eye"),Left) && Project(TEXT("FACIAL_R_Eye"),Right))
					{
						if (Left.X > Right.X) { Swap(Left,Right); }
						UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] IRIS #%d L=%.1f,%.1f R=%.1f,%.1f pupil=%.3f mesh=%s lod=%d bounce=%d"),
							Spec.Id, Left.X,Left.Y,Right.X,Right.Y,PortraitAperture,
							*Head->GetSkeletalMeshAsset()->GetName(),Head->GetPredictedLODLevel(),Head->LightingChannels.bChannel1?1:0);
					}
				}
			}
			FTextureMemoryStats Memory;
			RHIGetTextureMemoryStats(Memory);
			UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] MEMORY #%d textures=%llu nonstreamed=%llu pool=%lld limit=%lld MiB"),
				Spec.Id, static_cast<unsigned long long>(Memory.StreamingMemorySize >> 20),
				static_cast<unsigned long long>(Memory.NonStreamingMemorySize >> 20),
				static_cast<long long>(Memory.TexturePoolSize >> 20), static_cast<long long>(Memory.TotalGraphicsMemory >> 20));
			M.Index = Spec.Id;
			M.Suite = Spec.Suite;
			M.Name = Spec.Name;
			M.FileName = Spec.FileName;
			M.Note = GAutoQA.ActiveNote;
			M.Frames = FrameCount;
			M.Fps = N / FMath::Max(GAutoQA.SampleSec, 0.001);
			M.FrameMs = 1000.0 * GAutoQA.SampleSec / N;
			M.P95FrameMs = ComputePercentile(GAutoQA.FrameMsSamples, 0.95);
			M.P99FrameMs = ComputePercentile(GAutoQA.FrameMsSamples, 0.99);
			M.MaxSpikeMs = ComputePercentile(GAutoQA.FrameMsSamples, 1.0);
			M.GameMs = GAutoQA.SampleGameMs / N;
			M.RenderMs = GAutoQA.SampleRenderMs / N;
			M.GpuMs = GAutoQA.SampleGpuMs / N;
			M.Draws = GAutoQA.SampleDraws / N;
			M.KTris = GAutoQA.SampleTris / N / 1000.0;
			M.Hygiene = GAutoQA.LogObserver.SnapshotStage();
			if (Spec.Id == 170)
			{
				const ASpaceSite* Port = RequestedPort();
				const bool bBerth = Port && !Port->Pads().IsEmpty() && SavedPlace == Port->PlaceIndex()
					&& !Port->IsHidden() && Walker->bGroundFound && !Walker->IsAboard() && !Ship->HasPilot()
					&& Ship->IsLanded() && Ship->IsGearDown() && Ship->HasWyvernRefit();
				double AwayM = -1.;
				double HeightCm = -1.;
				double Aimed = -1.;
				SpacePadArrival::FPatch Spot;
				if (bBerth)
				{
					const auto& Pad = Port->Pads()[0];
					const FVector Offset = Walker->GetActorLocation() - Pad.CentreCm;
					AwayM = FVector::VectorPlaneProject(Offset, Pad.Up).Size() * .01;
					HeightCm = Offset.Dot(Pad.Up) - Walker->GetCapsuleComponent()->GetScaledCapsuleHalfHeight();
					Spot = SpacePadArrival::Inspect(*Port,*Ship,*Walker,Walker->GetActorLocation());
					Aimed = Walker->LookDirection().Dot((Pad.CentreCm+Pad.Up*190.-Walker->InteractionHeadCm()).GetSafeNormal());
				}
				M.bActionProbed = true;
				M.bActionPassed = bBerth && Spot.Clear() && Aimed > .91 && Ship->IsRampOpen() && AwayM >= 14. && AwayM <= 23. && FMath::Abs(HeightCm)<12.
					&& (Port != City.Get() || !SpaceMeridianChoice::Next()
						|| Port->SiteName() == TEXT("meridian_next_v2"));
				M.Note += FString::Printf(TEXT(" berth=%d distance=%.2fm height=%+.2fcm deck=%d room=%d ramp=%d hull=%d walk=%d open=%d view=%.3f"),
					bBerth,AwayM,HeightCm,Spot.bSupport,Spot.bRoom,Spot.bRamp,Spot.bHull,Spot.bWalk,Ship->IsRampOpen(),Aimed);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] ARRIVAL #%d passed=%d %s"), Spec.Id,M.bActionPassed,*M.Note);
			}
			if (Spec.Id >= 246 && Spec.Id <= 249)
			{
				const FString Cover = Planet->DescribeLocalCover(Camera->GetActorLocation(),16.);
				M.Note += TEXT(" ") + Cover;
				const bool bControl = FParse::Param(FCommandLine::Get(),TEXT("NoWoodland"));
				const bool bLitter = bControl || FParse::Param(FCommandLine::Get(),TEXT("NoDuff")) || Cover.Contains(TEXT("litter="));
				const bool bYoung = bControl || FParse::Param(FCommandLine::Get(),TEXT("NoSaplings"))
					|| Planet->DescribeLocalCover(Camera->GetActorLocation(),36.).Contains(TEXT("saplings="));
				// Vegetation can already be rooted at the model height while the
				// renderer is still showing a distant parent far below it.
				const auto FootingDir=planet::normalized(Planet->ToPlanetM(Camera->GetActorLocation()));
				const FVector SampleCm=Planet->FromPlanetM(FootingDir*(Planet->Terrain().radiusM()+Planet->Terrain().heightAt(FootingDir)));
				double DrawnCm=0.;
				int32 DrawnLevel=-1;
				const bool bSupported=Planet->VisibleGround(SampleCm,DrawnCm,DrawnLevel)
					&& DrawnLevel>=Planet->MaxLevel-1 && FMath::Abs(DrawnCm)<12.;
				M.Note+=FString::Printf(TEXT(" footing=%d delta=%.2fcm L%d"),bSupported,DrawnCm,DrawnLevel);
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.bActionOk && bLitter && bYoung && bSupported;
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] WOODLAND #%d pass=%d %s"),Spec.Id,M.bActionPassed ? 1 : 0,*M.Note);
			}
			if (Spec.Id>=288 && Spec.Id<=291)
			{
				M.bActionProbed=true;
				M.bActionPassed=GAutoQA.bActionOk;
				if (Spec.Id==289 && !FParse::Param(FCommandLine::Get(),TEXT("PriorCaravans"))
					&& !FParse::Param(FCommandLine::Get(),TEXT("NoCaravanYards")))
				{
					auto* Town=FindSiteByMatch(TEXT("mos_karran"));
					APlanetActor* Kharis=LandableWorlds.FindRef(FSpaceSystem::Kharis);
					const bool bGrounded=Town && Kharis && Player && Player->PlayerCameraManager &&
						SpaceCaravan::GroundCheck(*Town,*Kharis,Player->PlayerCameraManager->GetCameraLocation(),M.Note);
					M.bActionPassed &= bGrounded;
				}
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] CARAVAN #%d passed=%d %s"),Spec.Id,M.bActionPassed,*M.Note);
			}
			if (Spec.Id>=272 && Spec.Id<=275)
			{
				M.Note += FString::Printf(TEXT(" minimum ground clearance %.1fm"),GAutoQA.LowestPass);
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.bActionOk && GAutoQA.LowestPass>40. && GAutoQA.LowestPass<160000.;
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] DUNES #%d pass=%d %s"),Spec.Id,M.bActionPassed ? 1:0,*M.Note);
			}
			if (FParse::Param(FCommandLine::Get(), TEXT("TraceFieldCover")))
			{
				if (const auto* Land = GAutoQA.ActiveBody.Get())
				{
					const FVector ProbeEye = bAutoQACameraActive ? Camera->GetActorLocation() :
						(Player && Player->PlayerCameraManager ? Player->PlayerCameraManager->GetCameraLocation() : Walker->GetActorLocation());
					UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] COVER #%d trees=%d cover=%d %s"), Spec.Id,
						Land->NumTrees(), Land->NumCover(), *Land->DescribeLocalCover(ProbeEye,20.));
				}
			}
			if (Spec.IsTerrainSurvey())
			{
				M.bActionProbed=true;
				const auto* Land=GAutoQA.ActiveBody.Get();
				M.bActionPassed=false;
				if (Land)
				{
					const auto At=Land->ToPlanetM(Camera->GetActorLocation());
					const auto& T=Land->Terrain();
					const auto ValleyFloor=T.sampleAt(planet::normalized(At));
					const double Above=planet::length(At)-T.radiusM()-FMath::Max(ValleyFloor.heightM,ValleyFloor.waterHeightM);
					const bool bSurveyReady=Land->IsSurveyReady();
					M.bActionPassed=GAutoQA.bActionOk && bSurveyReady && !Land->IsHidden() && Land==AtmosphereBody.Get()
						&& Land->NumChunks()>0 && FMath::Abs(Above-GAutoQA.LowestPass)<.05;
					if (Spec.Id>=382 && Spec.Id<=392)
					{
						M.Note+=FString::Printf(TEXT(" meadow=%d"), int32(M.bActionPassed));
					}
					M.Note+=FString::Printf(TEXT(" summit_view=%d above=%.2fm patches=%d settled=%d"),
						M.bActionPassed,Above,Land->NumChunks(),bSurveyReady);
				}
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] RIDGE #%d %s"),Spec.Id,*M.Note);
			}
			if (Spec.Id>=336 && Spec.Id<=343)
			{
				M.bActionProbed=true;
				M.bActionPassed=GAutoQA.bActionOk && GAutoQA.LowestPass>80000. &&
					(Spec.Id!=336 || GAutoQA.LowestPass<460000.);
				M.Note+=FString::Printf(TEXT(" globe=%d final %.1f km, %d terrain patches"),M.bActionPassed,
					GAutoQA.LowestPass*.001,GAutoQA.ActiveBody.IsValid() ? GAutoQA.ActiveBody->NumChunks() : 0);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] GLOBE #%d %s"),Spec.Id,*M.Note);
			}
			if (Spec.Id>=252 && Spec.Id<=255)
			{
				const auto At = Planet->ToPlanetM(Camera->GetActorLocation());
				const auto Surface = planet::normalized(At);
				const double Above = planet::length(At)-Planet->Terrain().radiusM();
				const double Clearance = Above-Planet->Terrain().heightAt(Surface);
				const auto Air = Planet->WeatherAt(Camera->GetActorLocation());
				M.Note += FString::Printf(TEXT(" final %.0fm AGL %.0fm cover %.3f rain %.3f wind %.1f"),
					Above,Clearance,Air.cloud,Air.shower,planet::length(Air.windMps));
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.bActionOk && Clearance>1000. &&
					(Spec.Id==252 || Air.shower<.001) && (Spec.Id!=255 || planet::length(Air.windMps)==0.);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] AERIAL #%d pass=%d %s"), Spec.Id,M.bActionPassed ? 1:0,*M.Note);
			}
			if (Spec.Id >= 219 && Spec.Id <= 221)
			{
				const FString Cover = Planet->DescribeLocalCover(Camera->GetActorLocation(),14.);
				M.Note += TEXT(" ") + Cover;
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.bActionOk &&
					(Cover.Contains(TEXT("reedbed=")) || FParse::Param(FCommandLine::Get(), TEXT("NoReedBeds")));
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] MARSH #%d pass=%d %s"),Spec.Id,M.bActionPassed ? 1 : 0,*M.Note);
			}
			if (Spec.Id == 193 || Spec.Id == 194)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.bActionOk;
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] BANK #%d pass=%d %s"), Spec.Id, M.bActionPassed ? 1 : 0, *M.Note);
			}
			if ((Spec.Id >= 142 && Spec.Id <= 145) || Spec.Id == 195 || Spec.Id == 196)
			{
				const auto Weather = Planet->WeatherAt(Camera->GetActorLocation());
				const double Wind = planet::length(Weather.windMps);
				M.Note += FString::Printf(TEXT(" cloud %.3f shower %.3f wind %.2f m/s "),Weather.cloud,Weather.shower,Wind);
				M.Note += DescribePrecipitation();
				const bool bNatural = Planet->Climate().pattern == planet::WeatherPattern::Natural;
				M.bActionProbed = bNatural;
				M.bActionPassed = !bNatural || (Spec.Id == 142 ? Wind == 0. : Spec.Id == 144 ?
					Weather.cloud < .1 && Weather.shower < .01 && Wind < 20. :
					Spec.Id == 143 ? Weather.shower == 0. : Weather.cloud > .64 && Wind > 9.);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] MARINE #%d pass=%d %s"),Spec.Id,M.bActionPassed ? 1 : 0,*M.Note);
			}
			if ((Spec.Id >= 103 && Spec.Id <= 110) || (Spec.Id >= 29 && Spec.Id <= 34) || Spec.Id == 24 || Spec.Id == 85)
			{
				if (Spec.Id >= 103)
				{
					M.bActionProbed = true;
					M.bActionPassed = CheckWeatherView(Spec.Id);
					M.Note += TEXT(" ") + DescribePrecipitation();
				}
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] WEATHER #%d %s"), Spec.Id, *DescribePrecipitation());
			}
			if (Spec.Id == 190 || Spec.Id == 191)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Meadow.Report(*Walker,*Planet,M.Note);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] MEADOW #%d passed=%d %s"),Spec.Id,M.bActionPassed ? 1 : 0,*M.Note);
			}
			if (FSpaceFieldTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Field.Report(M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] SURVEY #%d passed=%d %s"),Spec.Id,M.bActionPassed,*M.Note);
			}
			if (FSpaceGazeReview::Enabled()) { GAutoQA.Gaze.Save(Spec.Id,ShotDir); }
			if (FSpaceArmReview::Enabled()) { GAutoQA.Arms.Save(Spec.Id,ShotDir); }
			if (FSpacePadTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.PadVisit.Report(M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] CONTROLLER #%d passed=%d %s"),Spec.Id,M.bActionPassed,*M.Note);
			}
			if (FSpaceReplyTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Reply.Report(ShotDir,M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] REPLY #%d passed=%d %s"),Spec.Id,M.bActionPassed,*M.Note);
			}
			if (FSpaceResidentTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed=true;
				M.bActionPassed=GAutoQA.Acting.Report(ShotDir,M.Note);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] RESIDENT #%d passed=%d %s"),Spec.Id,M.bActionPassed,*M.Note);
			}
			if (FSpacePanelTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Panel.Report(M.Note);
				if (Spec.Id==287) { Walker->SetPilotHeadHidden(!Walker->bThirdPerson); }
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] TOUCH #%d passed=%d %s"),Spec.Id,M.bActionPassed,*M.Note);
			}
			if (FSpaceStreetTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Neighbours.Report(*this, M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] NEIGHBOURS #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (FSpaceFlightVisit::IsCase(Spec.Id))
			{
				M.bActionProbed=true;
				M.bActionPassed=GAutoQA.FlightVisit.Result(M.Note,Spec.Id);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] EXCURSION #%d pass=%d %s"), Spec.Id,M.bActionPassed ? 1 : 0,*M.Note);
			}
			if (FSpaceWalkTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Introduction.Report(M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] INTRODUCTION #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (Spec.Id == 123)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Courier.Report(M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] COURIER #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (Spec.Id == 102)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Galley.Finish(M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] GALLEY #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (FSpaceSaffronTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Saffron.Finish(*Walker, M.Note);
				if (Spec.Id == 166 && !ASpaceNpc::AreNpcsDisabled())
				{
					const bool bReceived = GAutoQA.Service.Finish(Spec.Id);
					M.bActionPassed &= bReceived;
					M.Note += FString::Printf(TEXT(", pickup=%d"), bReceived);
				}
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] SAFFRON #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (FSpaceRainTake::IsScenario(Spec.Id))
			{
				M.bActionProbed=true;
				M.bActionPassed=GAutoQA.WaterShift.Finish(*this,*Walker,M.Note);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] RAIN #%d passed=%d %s"), Spec.Id,M.bActionPassed,*M.Note);
			}
			if (FSpaceArcadeTake::IsScenario(Spec.Id))
			{
				M.bActionProbed=true;
				M.bActionPassed=GAutoQA.Arcade.Finish(*this,*Walker,M.Note);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] ARCADE #%d passed=%d %s"), Spec.Id,M.bActionPassed,*M.Note);
			}
			if (FSpaceAvenueTake::IsScenario(Spec.Id))
			{
				M.bActionProbed=true;
				M.bActionPassed=GAutoQA.Avenue.Finish(*this,*Walker,M.Note);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] STREETS #%d passed=%d %s"), Spec.Id,M.bActionPassed,*M.Note);
			}
			if (FSpaceShuttleTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Starling.Finish(*this,*Walker,M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] STARLING #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (FSpaceTernTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Tern.Finish(*this,*Walker,M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] TERN #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (FSpaceStreetcarTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Streets.Finish(*Walker, M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] Q1 #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (FSpaceCapitalTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Capital.Finish(*Walker, M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] CAPITAL #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (FSpaceConcordTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Concord.Finish(*Walker, M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] CONCORD #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (FSpaceFerryTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Ferry.Finish(*Walker, M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] TIDELINE #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (FSpaceOrbitalTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Orbital.Finish(*Walker, M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] ORBITAL #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (FSpaceMedinaTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.Medina.Finish(*Walker, M.Note);
				if (Spec.Id == 81 || Spec.Id == 134)
				{
					const bool bKeys = GAutoQA.Checkout.Finish(Spec.Id);
					if (Spec.Id == 134 && !bKeys)
					{
						M.bActionPassed = false;
						M.Note += TEXT(" / keys missed");
					}
				}
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] MEDINA #%d passed=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (FSpaceMotionTake::IsScenario(Spec.Id))
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.MotionTake.Finish(Spec.Id, ShotDir, M.Note);
				Walker->Script = ASpaceCharacter::FCommands();
			}
			if ((FSpaceHoldTake::IsScenario(Spec.Id) || FSpaceHoldTake::IsGuard(Spec.Id)) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.HoldTake.Finish(Spec.Id, ShotDir, M.Note);
				Walker->Script = ASpaceCharacter::FCommands();
			}
			if (FSpaceFightTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.FightTake.Finish(Spec.Id, ShotDir, M.Note);
				Walker->GetRootComponent()->SetHiddenInGame(false, true);
			}
			if (FSpaceActTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.ActTake.End(Spec.Id, ShotDir, M.Note);
				Walker->GetRootComponent()->SetHiddenInGame(false, true);
			}
			if (FSpaceHudTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.HudTake.Finish(Spec.Id, M.Note);
				Walker->Script = ASpaceCharacter::FCommands();
			}
			if (FSpaceWardrobeTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.WardrobeTake.Finish(M.Note);
			}
			if (FSpaceWyvernTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				if (GAutoQA.BeforeHold.IsSet()) { Economy.Hold() = GAutoQA.BeforeHold.GetValue(); GAutoQA.BeforeHold.Reset(); }
				M.bActionPassed = GAutoQA.WyvernTake.Finish(Spec.Id, *Ship, *Walker, ShotDir, M.Note);
			}
			if (Spec.Id == 914 && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.SetDownTake.Finish(*Ship, M.Note);
			}
			if (Spec.Id == 905 && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.NestTake.Finish(M.Note);
				Ship->SetClass(TEXT("wyvern_v7"));
			}
			if (Spec.Id == 911 && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.DashTake.Finish(*Ship, M.Note);
			}
			if (FSpaceLookTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.LookTake.Finish(Spec.Id, M.Note);
			}
			if (FSpacePatronTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.PatronTake.Finish(Spec.Id, ShotDir, M.Note);
				if (Spec.Id == 784 && FSpaceCarryTake::Day()) { M.bActionPassed = GAutoQA.CarryTake.Finish(ShotDir, M.Note); GAutoQA.CarryTake.End(); }
			}
			if (FSpaceDailyTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.DailyTake.Finish(ShotDir, M.Note);
			}
			if (FSpaceStopTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.StopTake.Finish(M.Note);
				Walker->Script = ASpaceCharacter::FCommands();
			}
			if (FSpaceBodyTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.BodyTake.Finish(M.Note);
			}
			if (FSpaceCarryTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.CarryTake.Finish(ShotDir, M.Note);
			}
			if ((FSpaceCrewTake::IsClip(Spec.Id) || FSpaceCrewTake::IsAboard(Spec.Id)) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.CrewTake.Finish(Spec.Id, ShotDir, M.Note);
			}
			if (FSpaceDogfightTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.DogfightTake.Finish(Spec.Id, *Ship, ShotDir, M.Note);
			}
			if (FSpacePlanetTake::Is(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.PlanetTake.Finish(ShotDir, M.Note);
			}
			if (FSpaceHoldTake::IsCockpit(Spec.Id) && !GAutoQA.bStageSkipped)
			{
				FSpaceHoldTake::ReportCockpit(*Ship, *Walker, ShotDir, Spec.Id, M.Note);
			}
			if (FSpaceBenchTake::IsScenario(Spec.Id) && !GAutoQA.bStageSkipped && Outpost)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.BenchTake.Finish(*Walker,*Outpost,ShotDir,M.Note);
				Walker->Script = ASpaceCharacter::FCommands();
			}
			if (Spec.Id >= 56 && Spec.Id <= 61)
			{
				M.bActionProbed = true;
				M.bActionPassed = Ship->HasWyvernRefit() && (Spec.Id != 60 || GAutoQA.bActionOk);
			}
			if (Spec.Id == 66 || Spec.Id == 67)
			{
				M.bActionProbed = true;
				M.bActionPassed = Ship->HasWyvernRefit() && (Spec.Id == 66
					? GAutoQA.ActionStep == 2 && Ship->ServiceHatchState() > .99 : Ship->HasPilot());
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] WALKAROUND #%d service=%.3f pilot=%d"),
					Spec.Id, Ship->ServiceHatchState(), Ship->HasPilot());
			}
			if (TransitTrip && City)
			{
				const FVector Destination = City->ToWorld(TransitTrip->Arrival);
				const double ErrorM = FVector::Dist(Destination, Walker->GetActorLocation()) * .01;
				const bool bSettled = !Walker->GetCharacterMovement()->IsFalling();
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.ActionStep == 2 && ErrorM < 2.1 && bSettled;
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] TRANSIT #%d destination error=%.2f m settled=%d"),
					Spec.Id, ErrorM, bSettled);
			}
			if (Spec.Id == 64 || Spec.Id == 65)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.bActionOk && Ship->HasWyvernRefit() && Ship->IsLanded() && Ship->IsGearDown()
					&& GAutoQA.PeakStrokeM > .002 && GAutoQA.PeakStrokeM < .16 && Ship->GearStrokeM() < .003;
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] LANDING #%d contact=%.2f sec gear=%.3f stroke=%.4f m final=%.4f m"),
					Spec.Id, GAutoQA.TouchdownSec, Ship->GearState(), GAutoQA.PeakStrokeM, Ship->GearStrokeM());
			}
			if (((Spec.Id >= 47 && Spec.Id <= 55) || (Spec.Id >= 89 && Spec.Id <= 97) || TransitTrip) && City)
			{
				M.Note += FString::Printf(TEXT(" (%d interiors, %d parts)"), City->ActiveStreamedBuildingCount(),
					City->ActiveStreamedComponentCount());
			}
			if (Spec.Id == 172)
			{
				M.bActionProbed = true;
				const double Step = GAutoQA.MaxStep - GAutoQA.MinStep;
				M.bActionPassed = GAutoQA.bActionOk && Step > 7. && Step < 26.;
				M.Note += FString::Printf(TEXT(" crossed=%d rise=%.1f cm"),GAutoQA.bActionOk?1:0,Step);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] VERGE #%d passed=%d %s"),Spec.Id,M.bActionPassed,*M.Note);
			}
			if ((Spec.Id >= 42 && Spec.Id <= 46) || Spec.Id == 85 || bVisit)
			{
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.bActionOk && (Spec.Id == 44 || (GAutoQA.Resident.IsValid() && GAutoQA.Resident->InDialogue()));
				if (Spec.Id == 44)
				{
					const bool bPathFound = GuidePath.Destination == LocalGuide && !GuidePath.Steps.IsEmpty();
					M.bActionPassed &= bPathFound && GuidePath.RemainingM > 0.;
					const auto Point = bPathFound ? GuidePath.Steps[0] : GuidePath.LastStart;
					UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] GUIDE steps=%d remaining=%.1fm next=%.1fm"),
						GuidePath.Steps.Num(), GuidePath.RemainingM, FVector::Dist(Point, GuidePath.LastStart) * .01);
				}
				if (ASpaceNpc* Speaker = GAutoQA.Resident.Get(); Speaker && Outpost && Planet && Spec.Id != 44)
				{
					const FVector UpAxis = Outpost->GetActorUpVector();
					const FVector Feet = Speaker->FloorPoint();
					const FVector SitePos = Outpost->GetActorTransform().InverseTransformPositionNoScale(Feet) * .01;
					const USkeletalMeshComponent* Skeleton = Speaker->BodyMesh();
					const auto Elevation = [&](FName Socket) -> double
					{
						return Skeleton ? FVector::DotProduct(Skeleton->GetSocketLocation(Socket) - Feet, UpAxis) : -999.;
					};
					FCollisionQueryParams Query(TEXT("ConversationGround"), true, Speaker);
					Query.AddIgnoredActor(Walker);
					FHitResult Support;
					const bool bHit = GetWorld()->LineTraceSingleByChannel(Support, Feet + UpAxis * 196., Feet - UpAxis * 225., ECC_Visibility, Query);
					const double Surface = bHit ? FVector::DotProduct(Support.ImpactPoint - Feet, UpAxis) : -999.;
					double Turf;
					int32 Level;
					const bool bOnTerrain = Planet->VisibleGround(Feet, Turf, Level);
					const double Foot = FMath::Min(Elevation(TEXT("foot_l")), Elevation(TEXT("foot_r")));
					const double Head = Elevation(TEXT("head"));
					if (Spec.Id == 171)
					{
						const double LevelGap = (Walker->InteractionHeadCm()-Speaker->TalkPoint()).Dot(UpAxis) - 6.;
						M.bActionPassed &= Speaker->IsSeated() && Dialogue.bCrouchedForSeat && FMath::Abs(LevelGap) < 26.;
						M.Note += FString::Printf(TEXT(" seat=%d eye gap %+.1f cm"),Speaker->IsSeated()?1:0,LevelGap);
					}
					if (Spec.Id == 173) { M.bActionPassed &= SpaceVisitors::FittedBrow(*Speaker); }
					// Valehaven has no sub-grade premises. Catch visible tiles encroaching
					// on a speaker even if the corresponding collider has yet to stream.
					M.bActionPassed &= (!bOnTerrain || Turf < 22.) && (Speaker->IsSitting() || (Head > 105. && Foot > -18. && Foot < 46.));
					UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] SUPPORT #%d local=%s seated=%d head=%.1f pelvis=%.1f ankles=%.1f/%.1f ground=%.1f drawn=%.1f L%d trace=%.1f %s/%s"),
						Spec.Id, *SitePos.ToString(), Speaker->IsSitting(), Head, Elevation(TEXT("pelvis")), Elevation(TEXT("foot_l")),
						Elevation(TEXT("foot_r")), -Planet->HeightAboveGroundM(Feet) * 100., Turf, Level, Surface,
						*GetNameSafe(Support.GetActor()), *GetNameSafe(Support.GetComponent()));
				}
				M.PeakJaw = GAutoQA.PeakJaw;
				GAutoQA.Mouth.Report(Spec.Id);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] DELIVERY #%d eyes=%d median=%.2f p95=%.2f brow=%.2f hands=%.2f"),
					Spec.Id, GAutoQA.EyeErrorDeg.Num(), ComputePercentile(GAutoQA.EyeErrorDeg, .50), ComputePercentile(GAutoQA.EyeErrorDeg, .95),
					GAutoQA.PeakBrow, GAutoQA.PeakHands);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] ACTION #%d passed=%d step=%d jaw=%.3f line=%s"), Spec.Id,
					M.bActionPassed, GAutoQA.ActionStep, M.PeakJaw, *MenuStack.Page().SpokenLine);
			}
			if (Spec.Id >= 35 && Spec.Id <= 40)
			{
				M.bCharacterProbe = true;
				ASpaceNpc* Resident = GAutoQA.Resident.Get();
				AActor* Subject = Resident ? static_cast<AActor*>(Resident) : static_cast<AActor*>(Walker.Get());
				USkeletalMeshComponent* BodyMesh = Resident ? Resident->BodyMesh() : Walker->GetMesh();
				const USkeletalMeshComponent* Face = SpaceMetaHuman::FindFaceComponent(Subject);
				M.bHasFace = !Subject->IsHidden() && Face && Face->IsVisible() && Face->GetSkeletalMeshAsset() && Face->WasRecentlyRendered(0.4f);
				if (BodyMesh && Face)
				{
					const FVector Head = BodyMesh->GetSocketLocation(TEXT("head"));
					const FVector FromEye = Camera->GetActorTransform().InverseTransformPosition(Head);
					const FVector LocalHead = Subject->GetActorTransform().InverseTransformPosition(Head);
					UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] POSE #%d head_local=%s in_camera=%s face_lod=%d extent=%s face_rendered=%d"),
						Spec.Id, *LocalHead.ToString(), *FromEye.ToString(), Face->GetPredictedLODLevel(), *Face->Bounds.BoxExtent.ToString(), M.bHasFace);
					UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] RIG #%d body=%s face=%s instance=%s post=%s scale_spine=%.3f scale_clavicle=%.3f scale_head=%.3f"),
						Spec.Id, *GetNameSafe(BodyMesh->GetSkeletalMeshAsset()), *GetNameSafe(Face->GetSkeletalMeshAsset()),
						*GetNameSafe(Face->GetAnimInstance()), *GetNameSafe(Face->GetPostProcessInstance()),
						Face->GetSocketTransform(TEXT("spine_05"), RTS_Component).GetScale3D().X, Face->GetSocketTransform(TEXT("clavicle_r"), RTS_Component).GetScale3D().X,
						Face->GetSocketTransform(TEXT("head"), RTS_Component).GetScale3D().X);
				}
				M.bHasBodyAnim = BodyMesh && Cast<USpaceAnimInstance>(BodyMesh->GetAnimInstance()) != nullptr;
				M.StrideRangeCm = FMath::Max(0.0, GAutoQA.MaxStep - GAutoQA.MinStep);
				for (AActor* Actor : Outpost->Folk())
				{
					if (IsValid(Actor) && !Actor->IsHidden() && FVector::DistSquared(Actor->GetActorLocation(), Subject->GetActorLocation()) < 2500.0 * 2500.0)
					{
						++M.NearbyPeople;
					}
				}
				Walker->Script = ASpaceCharacter::FCommands();
			}

			APlanetActor* Body = GAutoQA.ActiveBody.Get() ? GAutoQA.ActiveBody.Get() : Planet.Get();
			const FVector LocalUp = Body ? Body->UpAt(Walker->GetActorLocation()) : FVector::UpVector;
			if (SpaceTypeSurvey::IsShot(Spec.Id))
			{
				const ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && Town && !Town->IsHidden()
					&& Body && !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceTypeSurvey::Verify(*Town, Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					SpaceKharisSigns::Letters() || SpaceKharisSigns::Quiet(), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] TYPE #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceFacadeSurvey::IsShot(Spec.Id))
			{
				const ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && Town && !Town->IsHidden()
					&& Body && !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceFacadeSurvey::Verify(*Town, Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					FParse::Param(FCommandLine::Get(), TEXT("KharisFacades")), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] FACADES #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceFringeSurvey::IsShot(Spec.Id))
			{
				const ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && Town && !Town->IsHidden()
					&& Body && !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceFringeSurvey::Verify(*Town, *Body, Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					FParse::Param(FCommandLine::Get(), TEXT("KharisFringe")), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] FRINGE #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceStreetSurvey::IsShot(Spec.Id))
			{
				const ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && Town && !Town->IsHidden()
					&& Body && !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceStreetSurvey::Verify(*Town, Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					FParse::Param(FCommandLine::Get(), TEXT("KharisStreet")), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] STREET #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceMedinaVista::IsShot(Spec.Id))
			{
				const ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && Town && !Town->IsHidden()
					&& Body && !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceMedinaVista::Verify(*Town, Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					FParse::Param(FCommandLine::Get(), SpaceMedinaVista::IsDistrict(Spec.Id) ? TEXT("KharisRoofs") : TEXT("KharisSkyline")), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] VISTA #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceSoukSurvey::IsShot(Spec.Id))
			{
				const ASpaceSite* Town = FindSiteByMatch(TEXT("mos_karran"));
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && Town && !Town->IsHidden()
					&& Body && !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceSoukSurvey::Verify(*Town, Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					FParse::Param(FCommandLine::Get(), TEXT("KharisSouk")), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] SOUK #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceShopsSurvey::IsShot(Spec.Id))
			{
				const AHUD* Overlay=Player ? Player->GetHUD() : nullptr;
				const bool bReady=bAutoQACameraActive && Camera && Player && Player->GetViewTarget()==Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && Walker && City && !City->IsHidden()
					&& Body && !Body->IsHidden() && Body==AtmosphereBody.Get();
				M.bActionProbed=true;
				M.bActionPassed=bReady && SpaceShopsSurvey::Verify(*City,Walker.Get(),Spec.Id,Camera->GetActorLocation(),
					Camera->GetActorForwardVector(),Camera->GetCameraComponent()->FieldOfView,M.Note);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] SHOPS #%d ready=%d pass=%d %s"),Spec.Id,bReady,M.bActionPassed,*M.Note);
			}
			if (SpaceHomesSurvey::IsShot(Spec.Id))
			{
				const AHUD* Overlay=Player ? Player->GetHUD() : nullptr;
				const bool bReady=bAutoQACameraActive && Camera && Player && Player->GetViewTarget()==Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && Walker && City && !City->IsHidden()
					&& Body && !Body->IsHidden() && Body==AtmosphereBody.Get();
				M.bActionProbed=true;
				M.bActionPassed=bReady && SpaceHomesSurvey::Verify(*City,Walker.Get(),Spec.Id,Camera->GetActorLocation(),
					Camera->GetActorForwardVector(),Camera->GetCameraComponent()->FieldOfView,M.Note);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] HOMES #%d ready=%d pass=%d %s"),Spec.Id,bReady,M.bActionPassed,*M.Note);
			}
			if (SpaceConcourseSurvey::IsShot(Spec.Id))
			{
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget()==Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && Walker && City && !City->IsHidden()
					&& Body && !Body->IsHidden() && Body==AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceConcourseSurvey::Verify(*City,Walker.Get(),Spec.Id,
					Camera->GetActorLocation(), Camera->GetActorForwardVector(),Camera->GetCameraComponent()->FieldOfView,M.Note);
				UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] CONCOURSE #%d ready=%d pass=%d %s"),
					Spec.Id,bReady,M.bActionPassed,*M.Note);
			}
			if (SpaceDockSurvey::IsShot(Spec.Id))
			{
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && City && !City->IsHidden() && Body
					&& !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceDockSurvey::Verify(*City, Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					SpaceMeridianDecks::Requested(), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] APRON #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceQuarterSurvey::IsShot(Spec.Id))
			{
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && City && !City->IsHidden() && Body
					&& !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceQuarterSurvey::Verify(*City, Spec.Id, ReviewTime, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					SpaceMeridianQuarters::Requested(), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] QUARTER #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceWindwardSurvey::IsShot(Spec.Id))
			{
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && City && !City->IsHidden() && Body
					&& !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceWindwardSurvey::Verify(*City, Spec.Id, ReviewTime, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					FParse::Param(FCommandLine::Get(), TEXT("MeridianWindward")), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] WINDWARD #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceGallerySurvey::IsShot(Spec.Id))
			{
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && City && !City->IsHidden() && Body
					&& !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceGallerySurvey::Verify(*City, Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					FParse::Param(FCommandLine::Get(), TEXT("MeridianGalleries")), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] GALLERIES #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceHarbourSurvey::IsShot(Spec.Id))
			{
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && City && !City->IsHidden() && Body
					&& !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceHarbourSurvey::Verify(*City, Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					FParse::Param(FCommandLine::Get(), TEXT("MeridianHarbour")), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] HARBOUR #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceViaductSurvey::IsShot(Spec.Id))
			{
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && City && !City->IsHidden() && Body
					&& !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceViaductSurvey::Verify(*City, Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView,
					FParse::Param(FCommandLine::Get(), TEXT("MeridianViaduct")), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] SPAN #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceReadingSurvey::IsShot(Spec.Id))
			{
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && Walker && City && !City->IsHidden() && Body
					&& !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceReadingSurvey::Verify(*City, Walker.Get(), Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView, M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] READING #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			if (SpaceArchiveSurvey::IsShot(Spec.Id))
			{
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Camera && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && City && !City->IsHidden() && Body
					&& !Body->IsHidden() && Body == AtmosphereBody.Get();
				M.bActionProbed = true;
				M.bActionPassed = bReady && SpaceArchiveSurvey::Verify(*City, Spec.Id, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView, M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] ARCHIVE #%d ready=%d pass=%d %s"),
					Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			const bool bDetail = SpaceSurfaceDetail::IsShot(Spec.Id);
			if (bDetail)
			{
				const auto& Lens = SpaceSurfaceDetail::Lens(Spec.Id);
				const ASpaceSite* Site = Lens.Asset ? FindSiteByMatch(Lens.Asset) : nullptr;
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bReady = bAutoQACameraActive && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD) && Body && Body == AtmosphereBody.Get() && !Body->IsHidden()
					&& (!Lens.Asset || (IsValid(Site) && !Site->IsHidden()));
				M.bActionProbed = true;
				M.bActionPassed = bReady && GAutoQA.Surface.Verify(*Body, Camera->GetActorLocation(),
					Camera->GetActorForwardVector(), M.Note);
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] DETAIL #%d ready=%d pass=%d %s"), Spec.Id, bReady, M.bActionPassed, *M.Note);
			}
			const bool bMarginView = SpaceFrontierMarginsSurvey::IsShot(Spec.Id);
			const int32 WorksId = SpaceFrontierMarginsSurvey::HostId(Spec.Id);
			const bool bWorksView = SpaceFrontierSurvey::IsShot(WorksId);
			const bool bOutpostView = bWorksView || (Spec.Id >= 352 && Spec.Id <= 365);
			if (bOutpostView)
			{
				const auto& Location = bWorksView ? SpaceFrontierSurvey::Location(WorksId)
					: SpaceOutpostViews::Locations[(Spec.Id - SpaceOutpostViews::FirstId) / 2];
				const ASpaceSite* Subject = FindSiteByMatch(Location.Asset);
				const AHUD* Overlay = Player ? Player->GetHUD() : nullptr;
				const bool bSiteShown = IsValid(Subject) && !Subject->IsHidden();
				const bool bCamera = bAutoQACameraActive && Player && Player->GetViewTarget() == Camera.Get()
					&& (!Overlay || !Overlay->bShowHUD);
				const bool bWorld = Body && Body == AtmosphereBody.Get() && !Body->IsHidden();
				M.bActionProbed = true;
				M.bActionPassed = GAutoQA.bActionOk && bSiteShown && bWorld && bCamera;
				M.Note += FString::Printf(TEXT(" shown=%d active=%d camera=%d settled=%d"),
					bSiteShown, bWorld, bCamera, Body && Body->IsSettled());
				if (bWorksView)
				{
					const bool bComplete = bSiteShown && SpaceFrontierSurvey::Verify(*Subject, WorksId, M.Note);
					M.bActionPassed = M.bActionPassed && bComplete;
					M.Note += M.bActionPassed ? TEXT(" frontier_ok=1") : TEXT(" frontier_ok=0");
					if (bMarginView)
					{
						const bool bMeasured = bSiteShown && bCamera && Camera
							&& SpaceFrontierMarginsSurvey::Verify(*Subject, Spec.Id, Camera->GetActorLocation(),
								Camera->GetActorForwardVector(), Camera->GetCameraComponent()->FieldOfView, M.Note);
						M.bActionPassed = M.bActionPassed && bMeasured;
						M.Note += M.bActionPassed ? TEXT(" margin_ok=1") : TEXT(" margin_ok=0");
					}
				}
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] OUTPOST #%d pass=%d %s"), Spec.Id, M.bActionPassed, *M.Note);
			}
			if (Body && (bDetail || bOutpostView || Spec.Id == 24 || (Spec.Id >= 246 && Spec.Id <= 249) || Spec.Id == 19 || (Spec.Id >= 103 && Spec.Id <= 106) || (Spec.Id >= 29 && Spec.Id <= 34) || (Spec.Id >= 1 && Spec.Id <= 4)))
			{
				const FVector Lens = bAutoQACameraActive ? Camera->GetActorLocation() : Walker->GetActorLocation();
				M.bTerrainProbe = true;
				M.bSurfaceVisible = !Body->IsHidden() && Body->HasTerrainAt(Body->ToPlanetM(Lens));
				if (Spec.Id==19 || (Spec.Id>=246 && Spec.Id<=249))
				{
					// A level-5 horizon parent may exist directly under the eye
					// while an entire hill of shrubs is visibly suspended.
					const FVector Along=FVector::VectorPlaneProject(Camera->GetActorForwardVector(),Body->UpAt(Lens)).GetSafeNormal();
					int32 Matches=0,Probes=0;
					double WorstCm=0.;
					for (double DistanceM : {0.,12.,33.,70.,140.,260.})
					{
						const FVector Analytic=Body->GroundUnder(Lens+Along*(100.*DistanceM));
						double GapCm=0.;
						int32 Depth=INDEX_NONE;
						const bool bDrawn=Body->VisibleGround(Analytic,GapCm,Depth);
						if (bDrawn && FMath::Abs(GapCm)<12.+DistanceM*1.25
							&& (DistanceM>0. || Depth>=Body->MaxLevel-1)) { ++Matches; }
						++Probes;
						WorstCm=FMath::Max(WorstCm,bDrawn ? FMath::Abs(GapCm) : 1250.);
					}
					M.bSurfaceVisible &= Matches==Probes;
					M.Note+=FString::Printf(TEXT(" relief=%d/%d worst=%.1fcm"),Matches,Probes,WorstCm);
					UE_LOG(LogAutoQA,Display,TEXT("[auto-qa] RELIEF #%d samples=%d/%d worst=%.1fcm"),
						Spec.Id,Matches,Probes,WorstCm);
				}
				M.TerrainExchanges = Body->MissingTerrainCount();
				M.TerrainMeshes = Body->NumChunks();
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] SURFACE #%d under_eye=%d pending=%d meshes=%d trees=%d cover=%d"),
					Spec.Id, M.bSurfaceVisible, M.TerrainExchanges, M.TerrainMeshes, Body->NumTrees(), Body->NumCover());
				if (Spec.Id==19 || (Spec.Id >= 30 && Spec.Id <= 34) || (Spec.Id >= 103 && Spec.Id <= 106))
				{
					UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] COVER #%d within=20m counts/meshes %s"),
						Spec.Id, *Body->DescribeLocalCover(Lens, 20.));
				}
			}

			if (Spec.Id == 6 || Spec.Id == 41 || Spec.Id == 61)
			{
				const FVector Up = Body->UpAt(Ship->GetActorLocation());
				const FVector Start = FVector::VectorPlaneProject(GAutoQA.StartForward, Up).GetSafeNormal();
				const FVector Forward = Ship->GetActorForwardVector();
				M.bFlightProbe = true;
				M.SpeedMps = Ship->SpeedMps();
				M.AltitudeM = Ship->AltitudeM();
				M.AirDensity = Ship->Handling().Density;
				M.Wing = Ship->Handling().Wing;
				M.BankDeg = FMath::RadiansToDegrees(FMath::Atan2(-FVector::DotProduct(Up, Ship->GetActorRightVector()),
					FVector::DotProduct(Up, Ship->GetActorUpVector())));
				M.CourseChangeDeg = FMath::RadiansToDegrees(FMath::Atan2(FVector::DotProduct(Forward, FVector::CrossProduct(Up, Start)),
					FVector::DotProduct(Forward, Start)));
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] FLIGHT #%d speed=%.1f m/s altitude=%.1f m bank=%.1f deg heading_delta=%.1f deg air=%.3f wing=%.3f"),
					Spec.Id, M.SpeedMps, M.AltitudeM, M.BankDeg, M.CourseChangeDeg, M.AirDensity, M.Wing);
			}

			// Active Motion Stutter Analysis
			if (Spec.Motion != EMotionKind::None)
			{
				M.Motion = AnalyzeMotionSamples(GAutoQA.MotionSamples, LocalUp);
				if (!GAutoQA.MotionSamples.IsEmpty() && GAutoQA.MotionSamples[0].FrameId)
				{
					FString Rows = TEXT("frame,time,dt,game,render,rhi,gpu,draws,cam_x,cam_y,cam_z,root_x,root_y,root_z,boom,yaw,pitch,roll\n");
					const auto& FirstSample = GAutoQA.MotionSamples[0];
					for (const auto& S : GAutoQA.MotionSamples)
					{
						const FVector C = S.CamLoc - FirstSample.ActorLoc;
						const FVector A = S.ActorLoc - FirstSample.ActorLoc;
						Rows += FString::Printf(TEXT("%llu,%.7f,%.7f,%.3f,%.3f,%.3f,%.3f,%u,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.5f,%.6f,%.6f,%.6f\n"),
							static_cast<unsigned long long>(S.FrameId), S.WallSec - FirstSample.WallSec, S.DeltaSec,
							S.GameMs, S.RenderMs, S.RHIMs, S.GPUMs, S.Draws, C.X,C.Y,C.Z,A.X,A.Y,A.Z,
							S.BoomLenCm,S.CamRot.Yaw,S.CamRot.Pitch,S.CamRot.Roll);
					}
					FFileHelper::SaveStringToFile(Rows, *(ShotDir / FString::Printf(TEXT("frame_%d.csv"),Spec.Id)),
						FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
				}
				// Stop active script right as we capture the frame cleanly.
				if (Spec.Motion == EMotionKind::OnFoot1P || Spec.Motion == EMotionKind::OnFoot3P)
				{
					Walker->Script = ASpaceCharacter::FCommands();
				}
			}

			// Grounding & Collision Probe on every foot-grounded site scenario.
			if (Spec.bFootGrounded && Walker && !bAutoQACameraActive)
			{
				M.bGroundingProbed = true;
				const FVector WLoc = Walker->GetActorLocation();
				const FVector Up = (Spec.Id == 27 || FSpaceOrbitalTake::IsScenario(Spec.Id))
					? Walker->WalkUpAt(WLoc) : (Body ? Body->UpAt(WLoc) : FVector::UpVector);
				FVector Fwd = Walker->GetActorForwardVector();
				Fwd = (Fwd - Up * FVector::DotProduct(Fwd, Up)).GetSafeNormal();
				if (Fwd.IsNearlyZero())
				{
					Fwd = FVector::VectorPlaneProject(FVector::ForwardVector, Up).GetSafeNormal();
				}
				const FVector Right = FVector::CrossProduct(Up, Fwd).GetSafeNormal();

				const FVector ProbePts[] = {
					WLoc,
					WLoc + Fwd * 300.0,
					WLoc - Fwd * 300.0,
					WLoc + Right * 300.0,
					WLoc - Right * 300.0,
				};

				FCollisionQueryParams SimpleQP(SCENE_QUERY_STAT(AutoQASimple), false);
				SimpleQP.AddIgnoredActor(Walker);
				if (Ship) { SimpleQP.AddIgnoredActor(Ship); }
				FCollisionQueryParams ComplexQP(SCENE_QUERY_STAT(AutoQAComplex), true);
				ComplexQP.AddIgnoredActor(Walker);
				if (Ship) { ComplexQP.AddIgnoredActor(Ship); }

				double MaxSimpleVsComplex = 0.0;
				for (const FVector& Pt : ProbePts)
				{
					const FVector Start = Pt + Up * 600.0;
					const FVector End = Pt - Up * 600.0;
					FHitResult HSimple, HComplex;
					const bool bS = World->LineTraceSingleByChannel(HSimple, Start, End, ECC_Visibility, SimpleQP);
					const bool bC = World->LineTraceSingleByChannel(HComplex, Start, End, ECC_Visibility, ComplexQP);
					if (bS && bC)
					{
						const double DeltaCm = FMath::Abs(FVector::DotProduct(HSimple.ImpactPoint - HComplex.ImpactPoint, Up));
						MaxSimpleVsComplex = FMath::Max(MaxSimpleVsComplex, DeltaCm);
					}
				}
				M.MaxSimpleVsComplexCm = MaxSimpleVsComplex;

				const double HalfH = Walker->GetCapsuleComponent() ? Walker->GetCapsuleComponent()->GetScaledCapsuleHalfHeight() : 88.0;
				const FVector FootPos = WLoc - Up * HalfH;
				FHitResult HFoot;
				const bool bFootHit = World->LineTraceSingleByChannel(HFoot, FootPos + Up * 120.0, FootPos - Up * 450.0, ECC_Visibility, ComplexQP);
				M.FootErrCm = bFootHit ? FVector::DotProduct(FootPos - HFoot.ImpactPoint, Up) : -999.0;
				const auto* Under = Cast<UStaticMeshComponent>(HFoot.GetComponent());
				const UStaticMesh* Floor = Under ? Under->GetStaticMesh() : nullptr;
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] FOOT #%d base=%s surface=%s item=%d foot=%.2f sc=%.2f"),
					Spec.Id, *GetNameSafe(Walker->GetMovementBaseObject()), Floor ? *Floor->GetName() : *GetNameSafe(HFoot.GetComponent()),
					HFoot.Item, M.FootErrCm, M.MaxSimpleVsComplexCm);

			}

			// Grass Perimeter Distance Probe on Stage 4 (Valehaven grass cutoff).
			if (Spec.Id == 4 && Outpost)
			{
				M.Grass = ProbeValehavenGrassPerimeter(Planet, Outpost);
			}

			// A picture in which the near parts stand as their coarsest Nanite pages must not pass as good (-PriorMeshWatch: as before).
			if (!GAutoQA.bStageSkipped && Player && Player->PlayerCameraManager)
			{
				const APlayerCameraManager* Lens = Player->PlayerCameraManager;
				if (!SpaceMeshWatch::Look(*World, Lens->GetCameraLocation(), Lens->GetCameraRotation().Vector(), Lens->GetFOVAngle(), Spec.Id))
				{
					M.bActionProbed = true;
					M.bActionPassed = false;
					M.Note += TEXT(" | near parts in their coarsest shape, see [mesh-watch]");
				}
				SpaceMeshWatch::HealOnce(*World);
			}

			GAutoQA.Results.Add(M);
			if (FParse::Param(FCommandLine::Get(),TEXT("ReviewTextureData")))
			{
				const FVector Eye=bAutoQACameraActive && IsValid(Camera.Get()) ? Camera->GetActorLocation() : Walker->GetActorLocation();
				SpaceTextureReview::Capture(Spec.Id,ShotDir,Body ? Body->VisibleSurfaceMaterial(Eye) : nullptr);
				if (Body && bAutoQACameraActive && IsValid(Camera.Get()))
				{
					const UCameraComponent* Lens = Camera->GetCameraComponent();
					SpaceCoverReview::Capture(Spec.Id, ShotDir, *Body, Lens->GetComponentTransform(),
						Lens->FieldOfView, Lens->AspectRatio);
				}
			}

			UE_LOG(LogAutoQA, Display,
				TEXT("[auto-qa] VIEW #%02d %s: %.1f fps (avg %.1f / p95 %.1f / p99 %.1f / max %.1f ms) | g=%.1f r=%.1f gpu=%.1f | %.0f draws %.0f ktris | vsm=%d miss_blk=%d leg_surf=%d foot=%.1fcm sc=%.1fcm"),
				M.Index, *M.Name, M.Fps, M.FrameMs, M.P95FrameMs, M.P99FrameMs, M.MaxSpikeMs,
				M.GameMs, M.RenderMs, M.GpuMs, M.Draws, M.KTris,
				M.Hygiene.VsmWarnings, M.Hygiene.MissingBlocks, M.Hygiene.LegacySurfaces,
				M.FootErrCm, M.MaxSimpleVsComplexCm);
			if (M.Motion.bRecorded)
			{
				UE_LOG(LogAutoQA, Display,
					TEXT("[auto-qa] MOTION #%02d %s: frames=%d jerk_mean=%.2fcm jerk_max=%.2fcm z_jitter=%.2fcm boom_dmax=%.2fcm boom_rev=%d (%.2f/s) dt_p99=%.1fms stutter_frames=%d"),
					M.Index, *M.Name, M.Motion.MotionFrames, M.Motion.CamJerkMeanCm, M.Motion.CamJerkMaxCm,
					M.Motion.CamZJitterCm, M.Motion.BoomDeltaMaxCm, M.Motion.BoomReversals,
					M.Motion.BoomReversalsPerSec, M.Motion.FrameDtP99Ms, M.Motion.StutterFrames);
			}
			if (M.Grass.bRecorded)
			{
				UE_LOG(LogAutoQA, Display,
					TEXT("[auto-qa] GRASS_PERIMETER #%02d: pad_edge_min=%.2fm pad_edge_median=%.2fm town_edge_min=%.2fm visible_insts=%d grass_comps=%d"),
					M.Index, M.Grass.PadEdgeMinM, M.Grass.PadEdgeMedianM, M.Grass.TownEdgeMinM,
					M.Grass.VisibleInstances, M.Grass.ActiveGrassComponents);
			}

			// Optional diagnostic, deliberately outside the measured frame window.
			// Read the actual streamed geometry on the right of the picture and
			// compare the height at the intersection with the full terrain model.
			if (Planet && Camera && bAutoQACameraActive && FParse::Param(FCommandLine::Get(),TEXT("SurveyWater")))
			{
				const FVector Eye = Camera->GetActorLocation();
				const FVector Vertical = Planet->UpAt(Eye);
				const FVector Side = Camera->GetActorRightVector();
				const FVector Top = Camera->GetActorUpVector();
				const double Focal = 960./FMath::Tan(FMath::DegreesToRadians(.5*Camera->GetCameraComponent()->FieldOfView));
				const FVector Principal = Camera->GetActorForwardVector()*Focal + Side*530.;
				const double Level = Principal.Dot(Vertical)/FMath::Max(.1,Top.Dot(Vertical));
				for (const double Below : {-18., -5., 3., 12., 22., 30., 46., 59., 66., 69., 72., 78., 110., 300.})
				{
					const double Y = Level + Below;
					if (FMath::Abs(Y) >= 540.) { continue; }
					const FVector Ray = (Principal - Top*Y).GetSafeNormal();
					const FVector End = Eye + 12000000.*Ray;
					FVector Bed, Sheet;
					int32 Tile, Basin;
					const bool bBed = Planet->TraceDrawnGround(Eye,End,Bed,Tile);
					const bool bSheet = Planet->TraceDrawnWater(Eye,End,Sheet,Basin);
					const auto Spot = Planet->ToPlanetM(bSheet ? Sheet : Eye);
					const double Height = planet::length(Spot) - Planet->Terrain().radiusM();
					const auto Thalweg = Planet->Terrain().sampleAt(planet::normalized(Spot));
					UE_LOG(LogAutoQA,Display,TEXT("[sea-ray] #%d px=1490,%.0f bed=%.2fm/l%d sheet=%.2fm/l%d altitude=%.2f reference=%.2f/%.2f wet=%d"),
						Spec.Id,540.+Y,bBed ? FVector::Distance(Eye,Bed)*.01 : -1.,Tile,
						bSheet ? FVector::Distance(Eye,Sheet)*.01 : -1.,Basin,Height,Thalweg.heightM,Thalweg.waterHeightM,Thalweg.underWater()?1:0);
				}
			}

			// Request 1920x1080 PNG screenshot!
			const FString OutFile = ShotDir / Spec.FileName;
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			// (A fight has had its picture already, while it was going on. By now the place is empty.)
			if (!((FSpaceActTake::Is(Spec.Id) && GAutoQA.ActTake.bHero) || (FSpaceFightTake::Is(Spec.Id) && GAutoQA.FightTake.bHero)))
			{
				IFileManager::Get().Delete(*OutFile, false, true, true);
				FScreenshotRequest::RequestScreenshot(OutFile, false, false);
			}

			GAutoQA.Clock = 0.0;
			GAutoQA.SubStage = 3;
		}
		return;
	}

	// =========================================================================
	// SubStage 3: Flush screenshot write & advance to next stage or finalize JSON
	// =========================================================================
	// At working counters, exercise the same interaction the screenshot
	// advertises. Keep the raw approach visible before opening the menu.
	if (GAutoQA.SubStage == 3 && !GAutoQA.bStageSkipped && Walker &&
		(Spec.Id == 113 || Spec.Id == 114 || Spec.Id == 116 || Spec.Id == 141 ||
			FSpaceSaffronTake::Conversation(Spec.Id)) && !GAutoQA.Results.IsEmpty() &&
		!FParse::Param(FCommandLine::Get(), TEXT("NoNpcs")))
	{
		auto& ViewResult = GAutoQA.Results.Last();
		if (GAutoQA.ActionStep == 0)
		{
			const ASpaceNpc* Person = Cast<ASpaceNpc>(Walker->FocusTarget());
			const TCHAR* Role = FSpaceSaffronTake::Conversation(Spec.Id) ? FSpaceSaffronTake::Service(Spec.Id)
				: Spec.Id == 114 ? TEXT("medbay_medic") : TEXT("bartender");
			const bool bCorrect = Person && Person->Trade() == Role;
			ViewResult.bActionPassed &= bCorrect;
			Walker->Script = ASpaceCharacter::FCommands();
			Walker->Script->bUse = bCorrect;
			GAutoQA.ActionStep = 1;
			GAutoQA.Clock = 0.;
			return;
		}
		if (GAutoQA.ActionStep == 1)
		{
			Walker->Script = ASpaceCharacter::FCommands();
			if (!MenuStack.IsOpen() && GAutoQA.Clock < 1.) { return; }
			const auto Balance = Economy.Credits();
			bool bServed = Dialogue.Speaker.IsValid() && MenuStack.IsOpen();
			int32 OrderStage = INDEX_NONE;
			const bool bOrdering = FParse::Value(FCommandLine::Get(), TEXT("OrderAt="), OrderStage) && OrderStage == Spec.Id;
			if (Spec.Id == 114 || Spec.Id == 163)
			{
				bServed &= MenuStack.Find(TEXT("Could you check my vitals"));
				if (bServed)
				{
					MenuStack.Pick();
					bServed &= Dialogue.Line.StartsWith(TEXT("Good pulse")) && Economy.Credits() == Balance;
				}
			}
			else if (FSpaceSaffronTake::Conversation(Spec.Id) && (!bOrdering || (Spec.Id != 162 && Spec.Id != 168 && Spec.Id != 181)))
			{
				if ((Spec.Id == 162 || Spec.Id == 168 || Spec.Id == 181) && Walker->Drink().CanReceive())
				{
					bServed &= MenuStack.Find(TEXT("What's brewing"));
				}
				bServed &= MenuStack.Find(TEXT("What keeps you"));
				if (bServed)
				{
					MenuStack.Pick();
					bServed &= Dialogue.bStory && Dialogue.Line == FSpaceSaffronTake::Story(Spec.Id);
					if (bServed)
					{
						MenuStack.PickResponse(Spec.Id%2);
						bServed &= !Dialogue.bStory && !Dialogue.Line.IsEmpty();
					}
				}
				ViewResult.Note += bServed ? TEXT(", local story=1") : TEXT(", local story=0");
			}
			else
			{
				bServed &= MenuStack.Find(TEXT("Anyone looking for a berth"));
				if (Walker->Drink().CanReceive() && !Walker->IsCarrying())
				{
					bServed &= MenuStack.Find(TEXT("What's brewing"));
					if (bServed)
					{
						MenuStack.Pick();
						bServed &= Dialogue.bOrder && MenuStack.Find(TEXT("Kharis spice tea"))
							&& MenuStack.Find(TEXT("A dockside roast")) && MenuStack.Find(TEXT("I'll have the orchard tea"));
					}
				}
			}
			ViewResult.bActionPassed &= bServed;
			ViewResult.Note += bServed ? TEXT(", counter service verified") : TEXT(", counter service missing");
			UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] SERVICE #%d passed=%d line=%s"), Spec.Id, bServed, *Dialogue.Line);
			GAutoQA.ActionStep = 2;
			if (bOrdering && (Spec.Id == 113 || Spec.Id == 116 || Spec.Id == 141 || Spec.Id == 162 || Spec.Id == 168))
			{
				const bool bSpice = Spec.Id == 113;
				const bool bOrder = bServed && Dialogue.bOrder &&
					MenuStack.Find(bSpice ? TEXT("Kharis spice tea") : TEXT("A dockside roast"));
				if (bOrder)
				{
					MenuStack.Pick();
					GAutoQA.ActionStep = 3;
					GAutoQA.Clock = 0.;
				}
				const auto Drink = bSpice ? SpaceRefreshment::EDrink::Spice : SpaceRefreshment::EDrink::Roast;
				ViewResult.bActionPassed &= bOrder && Walker->Drink().Drink == Drink && Walker->Drink().Remaining == 3
					&& Economy.Credits() == Balance-SpaceRefreshment::Cost(Drink);
			}
		}
		if (GAutoQA.ActionStep == 3)
		{
			if (const ASpaceNpc* Server = Dialogue.Speaker.Get())
			{
				GAutoQA.Service.Observe(*Walker,*Server,ShotDir);
			}
			if (GAutoQA.Clock > .22 && GAutoQA.Clock < 2.40)
			{
				const FSpaceMenuPage& Caption = MenuStack.Page();
				ViewResult.bActionPassed &= MenuStack.IsOpen() && Caption.bHandingOver &&
					!Caption.SpokenLine.IsEmpty() && Caption.Rows.IsEmpty();
			}
			if (GAutoQA.Clock < 3.08) { return; }
			const bool bReturned = !MenuStack.Page().bHandingOver && !MenuStack.Page().Rows.IsEmpty();
			const bool bOrderOK = GAutoQA.Service.Finish(Spec.Id) && bReturned;
			ViewResult.bActionPassed &= bOrderOK;
			ViewResult.Note += bOrderOK ? TEXT(", drink received") : TEXT(", missed counter handoff");
			if (!bOrderOK && Dialogue.Speaker.IsValid())
			{
				const auto* Server = Dialogue.Speaker.Get();
				const auto& Slot = Server->GetActiveSmartClaim();
				UE_LOG(LogAutoQA, Display,TEXT("[auto-qa] COUNTER #%d active=%d slot=%s kind=%u part=%s reached=%d arm=%d"),
					Spec.Id,Server->CounterPose().Active,*Slot.SlotName,Slot.SlotKindMask,*Slot.PartId,
					Server->IsArrivedAtSmartSlot(),Slot.bHasHandIK);
			}
			GAutoQA.ActionStep = 4;
		}
		if (GAutoQA.Clock >= .75) { MenuStack.Close(); TickDialogue(0.f); }
	}

	if (GAutoQA.SubStage == 3 && (GAutoQA.bStageSkipped || GAutoQA.Clock >= 0.75))
	{
		if (FSpaceResidentTake::IsScenario(Spec.Id)) { GAutoQA.Acting.End(); }
		if (FSpaceDailyTake::Is(Spec.Id)) { GAutoQA.DailyTake.End(); if (Walker) { Walker->GetRootComponent()->SetHiddenInGame(false, true); } }
		if (FSpaceStopTake::Is(Spec.Id)) { GAutoQA.StopTake.End(); }
		if (FSpaceBodyTake::Is(Spec.Id)) { GAutoQA.BodyTake.End(); if (Walker) { Walker->GetRootComponent()->SetHiddenInGame(false, true); } }
		if (FSpaceCarryTake::Is(Spec.Id)) { GAutoQA.CarryTake.End(); if (Walker) { Walker->GetRootComponent()->SetHiddenInGame(false, true); } }
		if (FSpacePadTake::IsScenario(Spec.Id))
		{
			MenuStack.Close();
			MenuStack.ReadPad({},0.);
			MenuStack.KeyboardHints();
			TickDialogue(0.f);
		}
		if (FSpaceCrewTake::IsAboard(Spec.Id) && Walker) { Walker->GetRootComponent()->SetHiddenInGame(false, true); }
		if (FSpacePatronTake::Is(Spec.Id) && Walker) { Walker->GetRootComponent()->SetHiddenInGame(false, true); }
		if (GAutoQA.HiddenForCanopy.IsValid())
		{
			GAutoQA.HiddenForCanopy->bShowHUD = true;
			GAutoQA.HiddenForCanopy.Reset();
		}
		// Only move the player to the pilot chair after the pad screenshot has been written.
		if (!GAutoQA.bStageSkipped && Spec.Id >= 42 && Spec.Id <= 46 && !GAutoQA.Results.IsEmpty())
		{
			if (Spec.Id == 43)
			{
				MenuStack.PickResponse(0);
				GAutoQA.Results.Last().bActionPassed &= Factions.LetterRecipient() != nullptr;
				const bool bRoundTrip = VerifyDispatchPersistence();
				UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] courier save, reload, complete, cooldown, abandon, orphan passed=%d"), bRoundTrip);
				GAutoQA.Results.Last().bActionPassed &= bRoundTrip;
			}
			if (Spec.Id == 46)
			{
				MenuStack.Pick();
				GAutoQA.Results.Last().bActionPassed &= MenuStack.Find(TEXT("Produce"));
			}
			MenuStack.Close();
			Walker->Script = ASpaceCharacter::FCommands();
		}
		if (Spec.Id == 60 && Ship)
		{
			Ship->SetPowerTriangle(2, 2, 2);
			Ship->Script = ASpaceShip::FCommands();
		}
		if (!GAutoQA.bStageSkipped && Spec.Id == 1 && !GAutoQA.Results.IsEmpty())
		{
			FAutoQAStageMetrics& M = GAutoQA.Results.Last();
			if (Ship)
			{
				M.bHasPadBoardingCheck = true;
				const bool bWasOpen = !Ship->IsRampShut();
				Ship->SetRamp(true, true);
				M.bRampOpenOk = !Ship->IsRampShut();
				const FVector SavedPos = Walker->GetActorLocation();
				const FRotator SavedRot = Walker->GetActorRotation();
				if (!Ship->HasPilot())
				{
					Walker->StandAt(Ship->FromShipM(Ship->StandBySeatM() + FVector(0.0, 0.0, 1.0)));
					Walker->bGroundFound = true;
					Ship->SeatPilot(Walker);
					M.bShipBoardOk = Ship->HasPilot();
					if (M.bShipBoardOk)
					{
						Ship->UnseatPilot();
					}
					Walker->SetActorLocationAndRotation(SavedPos, SavedRot, false, nullptr, ETeleportType::TeleportPhysics);
					if (Player)
					{
						Player->Possess(Walker);
						Player->SetViewTarget(Walker);
					}
				}
				if (!bWasOpen)
				{
					Ship->SetRamp(false, true);
				}
			}
		}

		if (GAutoQA.bStageSkipped)
		{
			FAutoQAStageMetrics Skipped;
			Skipped.Index = Spec.Id;
			Skipped.Suite = Spec.Suite;
			Skipped.Name = Spec.Name;
			Skipped.FileName = Spec.FileName;
			Skipped.Note = GAutoQA.ActiveNote;
			Skipped.bSkipped = true;
			GAutoQA.Results.Add(Skipped);
		}

		++GAutoQA.PlanCursor;
		GAutoQA.SubStage = 0;
		GAutoQA.Clock = 0.0;

		if (GAutoQA.PlanCursor >= GAutoQA.StageIndices.Num())
		{
			const FLogHygieneCounts Totals = GAutoQA.LogObserver.SnapshotTotal();
			const TArray<FString> Samples = GAutoQA.LogObserver.SnapshotSamples();
			const double ElapsedSec = FPlatformTime::Seconds() - GAutoQA.TotalRunStartSec;

			FString Json;
			Json.Reserve(32768);
			Json += TEXT("{\n");
			Json += FString::Printf(TEXT("  \"suite\": \"%s\",\n"), *JsonEscape(GAutoQA.SuiteFilter));
			Json += FString::Printf(TEXT("  \"elapsed_sec\": %.2f,\n"), ElapsedSec);
			Json += FString::Printf(TEXT("  \"startup_hygiene\": {\"vsm_warnings\": %d, \"invalid_nanite_materials\": %d, \"missing_blocks\": %d, \"legacy_surfaces\": %d, \"missing_packages\": %d, \"ensure_errors\": %d, \"log_errors\": %d, \"tick_cycles\": %d},\n"),
				GAutoQA.StartupHygiene.VsmWarnings, GAutoQA.StartupHygiene.InvalidNaniteMaterials,
				GAutoQA.StartupHygiene.MissingBlocks, GAutoQA.StartupHygiene.LegacySurfaces,
				GAutoQA.StartupHygiene.MissingPackages, GAutoQA.StartupHygiene.EnsureErrors,
				GAutoQA.StartupHygiene.LogErrors, GAutoQA.StartupHygiene.TickCycles);
			Json += FString::Printf(TEXT("  \"total_hygiene\": {\"vsm_warnings\": %d, \"invalid_nanite_materials\": %d, \"missing_blocks\": %d, \"legacy_surfaces\": %d, \"missing_packages\": %d, \"ensure_errors\": %d, \"log_errors\": %d, \"tick_cycles\": %d},\n"),
				Totals.VsmWarnings, Totals.InvalidNaniteMaterials, Totals.MissingBlocks,
				Totals.LegacySurfaces, Totals.MissingPackages, Totals.EnsureErrors, Totals.LogErrors, Totals.TickCycles);

			Json += TEXT("  \"sample_violations\": [\n");
			for (int32 s = 0; s < Samples.Num(); ++s)
			{
				Json += FString::Printf(TEXT("    \"%s\"%s\n"), *JsonEscape(Samples[s]), (s + 1 < Samples.Num()) ? TEXT(",") : TEXT(""));
			}
			Json += TEXT("  ],\n");

			Json += TEXT("  \"views\": [\n");
			double MinFps = 9999.0;
			int32 ExecutedCount = 0;
			for (int32 i = 0; i < GAutoQA.Results.Num(); ++i)
			{
				const FAutoQAStageMetrics& R = GAutoQA.Results[i];
				if (!R.bSkipped && R.Frames > 0)
				{
					MinFps = FMath::Min(MinFps, R.Fps);
					++ExecutedCount;
				}
				Json += TEXT("    {\n");
				Json += FString::Printf(TEXT("      \"id\": %d, \"suite\": \"%s\", \"name\": \"%s\", \"file\": \"%s\", \"skipped\": %s, \"note\": \"%s\",\n"),
					R.Index, *JsonEscape(R.Suite), *JsonEscape(R.Name), *JsonEscape(R.FileName),
					R.bSkipped ? TEXT("true") : TEXT("false"), *JsonEscape(R.Note));
				Json += FString::Printf(TEXT("      \"fps\": %.2f, \"frame_ms\": %.2f, \"p95_frame_ms\": %.2f, \"p99_frame_ms\": %.2f, \"max_spike_ms\": %.2f, \"game_ms\": %.2f, \"render_ms\": %.2f, \"gpu_ms\": %.2f, \"draws\": %.1f, \"ktris\": %.1f, \"frames\": %d,\n"),
					R.Fps, R.FrameMs, R.P95FrameMs, R.P99FrameMs, R.MaxSpikeMs, R.GameMs, R.RenderMs, R.GpuMs, R.Draws, R.KTris, R.Frames);
				Json += FString::Printf(TEXT("      \"hygiene\": {\"vsm_warnings\": %d, \"invalid_nanite_materials\": %d, \"missing_blocks\": %d, \"legacy_surfaces\": %d, \"missing_packages\": %d, \"ensure_errors\": %d, \"log_errors\": %d, \"tick_cycles\": %d},\n"),
					R.Hygiene.VsmWarnings, R.Hygiene.InvalidNaniteMaterials, R.Hygiene.MissingBlocks,
					R.Hygiene.LegacySurfaces, R.Hygiene.MissingPackages, R.Hygiene.EnsureErrors, R.Hygiene.LogErrors, R.Hygiene.TickCycles);
				Json += FString::Printf(TEXT("      \"character\": {\"probed\": %s, \"face\": %s, \"body_anim\": %s, \"stride_range_cm\": %.2f, \"nearby\": %d},\n"),
					R.bCharacterProbe ? TEXT("true") : TEXT("false"), R.bHasFace ? TEXT("true") : TEXT("false"),
					R.bHasBodyAnim ? TEXT("true") : TEXT("false"), R.StrideRangeCm, R.NearbyPeople);
				Json += FString::Printf(TEXT("      \"interaction\": {\"probed\": %s, \"passed\": %s, \"peak_jaw\": %.4f},\n"),
					R.bActionProbed ? TEXT("true") : TEXT("false"), R.bActionPassed ? TEXT("true") : TEXT("false"), R.PeakJaw);
				Json += FString::Printf(TEXT("      \"flight\": {\"probed\": %s, \"speed_mps\": %.2f, \"altitude_m\": %.2f, \"bank_deg\": %.2f, \"course_change_deg\": %.2f, \"density\": %.3f, \"wing\": %.3f},\n"),
					R.bFlightProbe ? TEXT("true") : TEXT("false"), R.SpeedMps, R.AltitudeM, R.BankDeg, R.CourseChangeDeg, R.AirDensity, R.Wing);
				Json += FString::Printf(TEXT("      \"terrain\": {\"probed\": %s, \"visible\": %s, \"pending\": %d, \"meshes\": %d},\n"),
					R.bTerrainProbe ? TEXT("true") : TEXT("false"), R.bSurfaceVisible ? TEXT("true") : TEXT("false"),
					R.TerrainExchanges, R.TerrainMeshes);
				Json += FString::Printf(TEXT("      \"grounding\": {\"probed\": %s, \"foot_err_cm\": %.2f, \"max_simple_vs_complex_cm\": %.2f, \"pad_board_checked\": %s, \"ramp_open_ok\": %s, \"ship_board_ok\": %s},\n"),
					R.bGroundingProbed ? TEXT("true") : TEXT("false"), R.FootErrCm, R.MaxSimpleVsComplexCm,
					R.bHasPadBoardingCheck ? TEXT("true") : TEXT("false"),
					R.bRampOpenOk ? TEXT("true") : TEXT("false"),
					R.bShipBoardOk ? TEXT("true") : TEXT("false"));
				Json += FString::Printf(TEXT("      \"motion\": {\"recorded\": %s, \"frames\": %d, \"duration_sec\": %.2f, \"cam_jerk_mean_cm\": %.2f, \"cam_jerk_max_cm\": %.2f, \"cam_z_jitter_cm\": %.2f, \"boom_delta_max_cm\": %.2f, \"boom_reversals\": %d, \"boom_reversals_per_sec\": %.2f, \"frame_dt_p99_ms\": %.2f, \"stutter_frames\": %d},\n"),
					R.Motion.bRecorded ? TEXT("true") : TEXT("false"), R.Motion.MotionFrames, R.Motion.DurationSec,
					R.Motion.CamJerkMeanCm, R.Motion.CamJerkMaxCm, R.Motion.CamZJitterCm, R.Motion.BoomDeltaMaxCm,
					R.Motion.BoomReversals, R.Motion.BoomReversalsPerSec, R.Motion.FrameDtP99Ms, R.Motion.StutterFrames);
				Json += FString::Printf(TEXT("      \"grass_probe\": {\"recorded\": %s, \"pad_edge_min_m\": %.2f, \"pad_edge_median_m\": %.2f, \"town_edge_min_m\": %.2f, \"visible_instances\": %d, \"active_grass_components\": %d}\n"),
					R.Grass.bRecorded ? TEXT("true") : TEXT("false"), R.Grass.PadEdgeMinM, R.Grass.PadEdgeMedianM,
					R.Grass.TownEdgeMinM, R.Grass.VisibleInstances, R.Grass.ActiveGrassComponents);
				Json += FString::Printf(TEXT("    }%s\n"), (i + 1 < GAutoQA.Results.Num()) ? TEXT(",") : TEXT(""));
			}
			Json += TEXT("  ]\n}\n");

			const FString MetricsPath = ShotDir / TEXT("auto_qa_metrics.json");
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			FFileHelper::SaveStringToFile(Json, *MetricsPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);

			UE_LOG(LogAutoQA, Display,
				TEXT("[auto-qa] SUMMARY: executed=%d/%d elapsed=%.1fs min_fps=%.1f total_vsm=%d total_missing_blocks=%d total_legacy_surf=%d total_errors=%d metrics=%s"),
				ExecutedCount, GAutoQA.Results.Num(), ElapsedSec, (ExecutedCount > 0 ? MinFps : 0.0),
				Totals.VsmWarnings, Totals.MissingBlocks, Totals.LegacySurfaces, Totals.LogErrors, *MetricsPath);
			UE_LOG(LogAutoQA, Display, TEXT("[auto-qa] done"));

			ShutdownAutoQAObserver();
			bAutoQA = false;
			FPlatformMisc::RequestExitWithStatus(true, 0);
		}
	}
}
