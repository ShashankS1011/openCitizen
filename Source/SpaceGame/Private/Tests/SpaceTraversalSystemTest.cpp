// Live UE 5.8 Automation Tests for GASP Vault / Hurdle / Mantle Traversal System:
//   - Obstacle classification: StepUpLow vs HurdleLow vs VaultCover vs MantleMedium vs Blocked
//   - Canonical 1.05 m mkh_deployable_cover_barricade VaultCover classification & multi-ray probe
//   - Verified 44-clip Epic GASP catalog selection across Stand / Walk / Run speed tiers,
//     Neutral / Relaxed styles, Lfoot / Rfoot, V1 / V2 variants, and Unarmed / Pistol / Rifle Jumps
//   - Warp trajectory arc clearance strictly above obstacle top across the full obstacle footprint
//   - Hand-plant IK target accuracy, warp alpha ramp, and clean completion handoff back to locomotion
//   - Curved-planet non-Z-up (+X equator up) multi-ray probing & warp invariance
#if WITH_DEV_AUTOMATION_TESTS

#include "Misc/AutomationTest.h"
#include "SpaceAnimInstance.h"
#include "SpaceTraversalSystem.h"

namespace
{
	struct FSpaceTestBox
	{
		FVector MinCm = FVector::ZeroVector;
		FVector MaxCm = FVector::ZeroVector;
	};

	bool RayIntersectBox(
		const FVector& Start,
		const FVector& End,
		const FSpaceTestBox& Box,
		double& OutT,
		FVector& OutPoint,
		FVector& OutNormal)
	{
		const FVector Dir = End - Start;
		double TMin = 0.0;
		double TMax = 1.0;
		int32 HitAxis = -1;
		double HitSign = 0.0;

		const double SArr[3] = {Start.X, Start.Y, Start.Z};
		const double DArr[3] = {Dir.X, Dir.Y, Dir.Z};
		const double MinArr[3] = {Box.MinCm.X, Box.MinCm.Y, Box.MinCm.Z};
		const double MaxArr[3] = {Box.MaxCm.X, Box.MaxCm.Y, Box.MaxCm.Z};

		for (int32 Axis = 0; Axis < 3; ++Axis)
		{
			if (FMath::Abs(DArr[Axis]) < 1.0e-9)
			{
				if (SArr[Axis] < MinArr[Axis] || SArr[Axis] > MaxArr[Axis])
				{
					return false;
				}
			}
			else
			{
				const double InvD = 1.0 / DArr[Axis];
				double T1 = (MinArr[Axis] - SArr[Axis]) * InvD;
				double T2 = (MaxArr[Axis] - SArr[Axis]) * InvD;
				double Sign = -1.0;
				if (T1 > T2)
				{
					const double Tmp = T1;
					T1 = T2;
					T2 = Tmp;
					Sign = 1.0;
				}
				if (T1 > TMin)
				{
					TMin = T1;
					HitAxis = Axis;
					HitSign = Sign;
				}
				if (T2 < TMax)
				{
					TMax = T2;
				}
				if (TMin > TMax)
				{
					return false;
				}
			}
		}

		if (HitAxis < 0 || TMin < 0.0 || TMin > 1.0)
		{
			return false;
		}

		OutT = TMin;
		OutPoint = Start + Dir * TMin;
		OutNormal = FVector::ZeroVector;
		if (HitAxis == 0)
		{
			OutNormal.X = HitSign;
		}
		else if (HitAxis == 1)
		{
			OutNormal.Y = HitSign;
		}
		else
		{
			OutNormal.Z = HitSign;
		}
		return true;
	}

	FSpaceTraversalRayQueryFn MakeBoxWorldQuery(const TArray<FSpaceTestBox>& Boxes)
	{
		return [Boxes](const FVector& StartCm, const FVector& EndCm, FSpaceTraversalRayHit& OutHit) -> bool
		{
			double BestT = 2.0;
			FVector BestPt = FVector::ZeroVector;
			FVector BestNorm = FVector::UpVector;
			bool bHitAny = false;

			for (int32 Idx = 0; Idx < Boxes.Num(); ++Idx)
			{
				double T = 0.0;
				FVector Pt = FVector::ZeroVector;
				FVector Norm = FVector::UpVector;
				if (RayIntersectBox(StartCm, EndCm, Boxes[Idx], T, Pt, Norm))
				{
					if (T < BestT)
					{
						BestT = T;
						BestPt = Pt;
						BestNorm = Norm;
						bHitAny = true;
					}
				}
			}

			OutHit.bBlockingHit = bHitAny;
			if (bHitAny)
			{
				OutHit.ImpactPoint = BestPt;
				OutHit.ImpactNormal = BestNorm;
				OutHit.DistanceCm = static_cast<float>(FVector::Dist(StartCm, BestPt));
			}
			return bHitAny;
		};
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(
	FSpaceTraversalSystemTest,
	"SpaceGame.Animation.GaspTraversalSystem",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::ProductFilter)

bool FSpaceTraversalSystemTest::RunTest(const FString& Parameters)
{
	(void)Parameters;

	// -------------------------------------------------------------------------
	// 1. Obstacle Classification: StepUpLow vs HurdleLow vs VaultCover vs MantleMedium vs Blocked
	// -------------------------------------------------------------------------
	TestEqual(TEXT("20 cm bump is too low for traversal (None)"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(20.0f, 50.0f, true, true, true, 150.0f)),
		static_cast<uint8>(ESpaceTraversalAction::None));

	TestEqual(TEXT("42 cm curb classifies as StepUpLow"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(42.0f, 160.0f, true, true, false, 150.0f)),
		static_cast<uint8>(ESpaceTraversalAction::StepUpLow));

	TestEqual(TEXT("72 cm thin rail (depth 50 cm) classifies as HurdleLow"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(72.0f, 50.0f, true, true, true, 260.0f)),
		static_cast<uint8>(ESpaceTraversalAction::HurdleLow));

	TestEqual(TEXT("90 cm thin wall at running speed (320 cm/s) prefers HurdleLow without stopping"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(90.0f, 55.0f, true, true, true, 320.0f)),
		static_cast<uint8>(ESpaceTraversalAction::HurdleLow));

	TestEqual(TEXT("90 cm thin wall at walking speed (150 cm/s) classifies as VaultCover"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(90.0f, 55.0f, true, true, true, 150.0f)),
		static_cast<uint8>(ESpaceTraversalAction::VaultCover));

	TestEqual(TEXT("Canonical 1.05 m (105 cm) mkh_deployable_cover_barricade classifies as VaultCover"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(105.0f, 60.0f, true, true, true, 260.0f)),
		static_cast<uint8>(ESpaceTraversalAction::VaultCover));

	TestEqual(TEXT("1.10 m low cover (depth 110 cm) classifies as VaultCover"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(110.0f, 110.0f, true, true, true, 180.0f)),
		static_cast<uint8>(ESpaceTraversalAction::VaultCover));

	TestEqual(TEXT("1.65 m medium ledge (deep platform) classifies as MantleMedium"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(165.0f, 180.0f, true, true, false, 120.0f)),
		static_cast<uint8>(ESpaceTraversalAction::MantleMedium));

	TestEqual(TEXT("2.15 m upper mantle boundary classifies as MantleMedium"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(215.0f, 180.0f, true, true, false, 0.0f)),
		static_cast<uint8>(ESpaceTraversalAction::MantleMedium));

	TestEqual(TEXT("2.40 m high wall exceeds 2.15 m max mantle -> Blocked (None)"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(240.0f, 180.0f, true, true, false, 150.0f)),
		static_cast<uint8>(ESpaceTraversalAction::None));

	TestEqual(TEXT("1.05 m barricade with blocked far-side landing -> Blocked (None)"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(105.0f, 60.0f, false, true, true, 260.0f)),
		static_cast<uint8>(ESpaceTraversalAction::None));

	TestEqual(TEXT("1.05 m barricade with low ceiling headroom blocked -> Blocked (None)"),
		static_cast<uint8>(FSpaceTraversalProber::ClassifyDimensions(105.0f, 60.0f, true, false, true, 260.0f)),
		static_cast<uint8>(ESpaceTraversalAction::None));

	// -------------------------------------------------------------------------
	// 2. Multi-Ray Geometric Probing: 1.05 m Barricade, Hurdle, Mantle, Blocked
	// -------------------------------------------------------------------------
	// 2A. Canonical 1.05 m mkh_deployable_cover_barricade (depth 60 cm, X in [80..140], Z in [0..105])
	TArray<FSpaceTestBox> BarricadeWorld;
	BarricadeWorld.Add(FSpaceTestBox{FVector(-500.0, -500.0, -20.0), FVector(500.0, 500.0, 0.0)});   // Floor
	BarricadeWorld.Add(FSpaceTestBox{FVector(80.0, -120.0, 0.0), FVector(140.0, 120.0, 105.0)});     // 1.05 m barricade

	FSpaceTraversalProbeParams ProbeParams;
	ProbeParams.ActorFeetLocationCm = FVector(0.0, 0.0, 0.0);
	ProbeParams.ForwardDir = FVector(1.0, 0.0, 0.0);
	ProbeParams.UpVector = FVector::UpVector;
	ProbeParams.ApproachSpeedCmS = 260.0f;

	const FSpaceTraversalProbeResult BarricadeProbe =
		FSpaceTraversalProber::ProbeWithQuery(ProbeParams, MakeBoxWorldQuery(BarricadeWorld));

	TestTrue(TEXT("1.05 m barricade multi-ray probe is valid"), BarricadeProbe.bValid);
	TestEqual(TEXT("1.05 m barricade multi-ray probe classifies as VaultCover"),
		static_cast<uint8>(BarricadeProbe.Action),
		static_cast<uint8>(ESpaceTraversalAction::VaultCover));
	TestTrue(TEXT("Barricade measured height is ~105 cm"),
		FMath::IsNearlyEqual(BarricadeProbe.ObstacleHeightCm, 105.0f, 1.5f));
	TestTrue(TEXT("Barricade measured depth is ~60 cm"),
		FMath::IsNearlyEqual(BarricadeProbe.ObstacleDepthCm, 60.0f, 3.0f));
	TestTrue(TEXT("Barricade WallNormal points back toward actor (-X)"),
		FVector::DotProduct(BarricadeProbe.WallNormal, FVector(-1.0, 0.0, 0.0)) > 0.99);
	TestTrue(TEXT("Barricade FrontLedgePoint sits at X=80, Z=105"),
		FMath::IsNearlyEqual(static_cast<float>(BarricadeProbe.FrontLedgePoint.X), 80.0f, 1.5f) &&
		FMath::IsNearlyEqual(static_cast<float>(BarricadeProbe.FrontLedgePoint.Z), 105.0f, 1.5f));
	TestTrue(TEXT("Barricade BackLedgePoint sits near X=140, Z=105"),
		FMath::IsNearlyEqual(static_cast<float>(BarricadeProbe.BackLedgePoint.X), 140.0f, 3.0f) &&
		FMath::IsNearlyEqual(static_cast<float>(BarricadeProbe.BackLedgePoint.Z), 105.0f, 1.5f));
	TestTrue(TEXT("Barricade far-side LandingPoint sits clear past back edge on floor Z=0"),
		BarricadeProbe.bClearLandingSpace &&
		BarricadeProbe.LandingPoint.X > 180.0 &&
		FMath::IsNearlyEqual(static_cast<float>(BarricadeProbe.LandingPoint.Z), 0.0f, 1.0f));

	// 2B. Blocked Barricade (solid wall directly behind the barricade at X=155..220)
	TArray<FSpaceTestBox> BlockedBarricadeWorld = BarricadeWorld;
	BlockedBarricadeWorld.Add(FSpaceTestBox{FVector(155.0, -120.0, 0.0), FVector(220.0, 120.0, 220.0)});
	const FSpaceTraversalProbeResult BlockedProbe =
		FSpaceTraversalProber::ProbeWithQuery(ProbeParams, MakeBoxWorldQuery(BlockedBarricadeWorld));
	TestFalse(TEXT("Barricade with blocking wall behind rejects traversal"), BlockedProbe.bValid);
	TestFalse(TEXT("Barricade with blocking wall behind marks bClearLandingSpace = false"), BlockedProbe.bClearLandingSpace);
	TestEqual(TEXT("Blocked barricade classifies as None"),
		static_cast<uint8>(BlockedProbe.Action),
		static_cast<uint8>(ESpaceTraversalAction::None));

	// 2C. Low Hurdle Wall (72 cm tall, 45 cm deep)
	TArray<FSpaceTestBox> HurdleWorld;
	HurdleWorld.Add(FSpaceTestBox{FVector(-500.0, -500.0, -20.0), FVector(500.0, 500.0, 0.0)});
	HurdleWorld.Add(FSpaceTestBox{FVector(75.0, -120.0, 0.0), FVector(120.0, 120.0, 72.0)});
	ProbeParams.ApproachSpeedCmS = 320.0f;
	const FSpaceTraversalProbeResult HurdleProbe =
		FSpaceTraversalProber::ProbeWithQuery(ProbeParams, MakeBoxWorldQuery(HurdleWorld));
	TestTrue(TEXT("72 cm low rail probe is valid"), HurdleProbe.bValid);
	TestEqual(TEXT("72 cm low rail probe classifies as HurdleLow"),
		static_cast<uint8>(HurdleProbe.Action),
		static_cast<uint8>(ESpaceTraversalAction::HurdleLow));
	TestTrue(TEXT("Hurdle measured height is ~72 cm"),
		FMath::IsNearlyEqual(HurdleProbe.ObstacleHeightCm, 72.0f, 1.5f));

	// 2D. Medium Ledge / Platform (168 cm tall, 220 cm deep)
	TArray<FSpaceTestBox> MantleWorld;
	MantleWorld.Add(FSpaceTestBox{FVector(-500.0, -500.0, -20.0), FVector(500.0, 500.0, 0.0)});
	MantleWorld.Add(FSpaceTestBox{FVector(85.0, -150.0, 0.0), FVector(305.0, 150.0, 168.0)});
	ProbeParams.ApproachSpeedCmS = 140.0f;
	const FSpaceTraversalProbeResult MantleProbe =
		FSpaceTraversalProber::ProbeWithQuery(ProbeParams, MakeBoxWorldQuery(MantleWorld));
	TestTrue(TEXT("168 cm platform probe is valid"), MantleProbe.bValid);
	TestEqual(TEXT("168 cm platform probe classifies as MantleMedium"),
		static_cast<uint8>(MantleProbe.Action),
		static_cast<uint8>(ESpaceTraversalAction::MantleMedium));
	TestTrue(TEXT("Mantle LandingPoint rests ON TOP of platform at Z=168"),
		FMath::IsNearlyEqual(static_cast<float>(MantleProbe.LandingPoint.Z), 168.0f, 1.5f) &&
		MantleProbe.LandingPoint.X > 115.0);

	// -------------------------------------------------------------------------
	// 3. Canonical GASP Clip Catalog Selection Across Speeds, Styles & Stances
	// -------------------------------------------------------------------------
	TestEqual(TEXT("Catalog contains exact 44 GASP traversal + jump clips in Locomotion/Jog/"),
		FSpaceTraversalClipCatalog::GetGaspTraversalAndJumpClipCount(),
		SpaceTraversalConstants::ExpectedGaspTraversalAndJumpClipCount);

	TArray<FString> AllGaspClips;
	FSpaceTraversalClipCatalog::GetAllGaspTraversalAndJumpClipPaths(AllGaspClips);
	TestEqual(TEXT("GetAllGaspTraversalAndJumpClipPaths returns 44 paths"), AllGaspClips.Num(), 44);

	TArray<FString> ArmedJumpClips;
	FSpaceTraversalClipCatalog::GetAllArmedJumpClipPaths(ArmedJumpClips);
	TestEqual(TEXT("GetAllArmedJumpClipPaths returns 12 paths"), ArmedJumpClips.Num(), 12);

	// VaultCover across Stand / Walk / Run speed tiers
	const FSpaceTraversalClipSpec VaultStand = FSpaceTraversalClipCatalog::SelectClip(
		ESpaceTraversalAction::VaultCover, 0.0f, 105.0f, ESpaceTraversalStyle::Neutral);
	const FSpaceTraversalClipSpec VaultWalk = FSpaceTraversalClipCatalog::SelectClip(
		ESpaceTraversalAction::VaultCover, 155.0f, 105.0f, ESpaceTraversalStyle::Neutral);
	const FSpaceTraversalClipSpec VaultRun = FSpaceTraversalClipCatalog::SelectClip(
		ESpaceTraversalAction::VaultCover, 340.0f, 105.0f, ESpaceTraversalStyle::Neutral);
	const FSpaceTraversalClipSpec VaultRelaxedRun = FSpaceTraversalClipCatalog::SelectClip(
		ESpaceTraversalAction::VaultCover, 340.0f, 105.0f, ESpaceTraversalStyle::Relaxed);

	TestTrue(TEXT("Vault Stand selects verified MH_M_Neutral_Traversal_Vault_1_0_stand_F_Lfoot"),
		VaultStand.bValid &&
		VaultStand.SpeedTier == ESpaceTraversalSpeedTier::Stand &&
		VaultStand.AssetPath == TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Vault_1_0_stand_F_Lfoot"));
	TestTrue(TEXT("Vault Walk selects verified MH_M_Neutral_Traversal_Vault_1_0_walk_F_Rfoot"),
		VaultWalk.bValid &&
		VaultWalk.SpeedTier == ESpaceTraversalSpeedTier::Walk &&
		VaultWalk.AssetPath == TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Vault_1_0_walk_F_Rfoot"));
	TestTrue(TEXT("Vault Run selects verified MH_M_Neutral_Traversal_Vault_1_0_run_F_Lfoot"),
		VaultRun.bValid &&
		VaultRun.SpeedTier == ESpaceTraversalSpeedTier::Run &&
		VaultRun.AssetPath == TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Vault_1_0_run_F_Lfoot"));
	TestTrue(TEXT("Relaxed Vault Run selects verified MH_M_Relaxed_Traversal_Vault_1_0_run_F_Lfoot"),
		VaultRelaxedRun.bValid &&
		VaultRelaxedRun.AssetPath == TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Relaxed_Traversal_Vault_1_0_run_F_Lfoot"));

	// HurdleLow across speed tiers & height-driven V1/V2 selection
	const FSpaceTraversalClipSpec HurdleWalkLow = FSpaceTraversalClipCatalog::SelectClip(
		ESpaceTraversalAction::HurdleLow, 150.0f, 62.0f, ESpaceTraversalStyle::Neutral, ESpaceTraversalFoot::Left);
	const FSpaceTraversalClipSpec HurdleRunTall = FSpaceTraversalClipCatalog::SelectClip(
		ESpaceTraversalAction::HurdleLow, 350.0f, 82.0f, ESpaceTraversalStyle::Neutral, ESpaceTraversalFoot::Right);
	TestTrue(TEXT("Low Hurdle Walk selects V1 walk_F_Lfoot"),
		HurdleWalkLow.bValid &&
		HurdleWalkLow.AssetPath == TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_walk_F_Lfoot"));
	TestTrue(TEXT("Tall Hurdle Run (>= 75 cm) selects V2 run_F_V2_Rfoot"),
		HurdleRunTall.bValid &&
		HurdleRunTall.bIsV2Variant &&
		HurdleRunTall.AssetPath == TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Hurdle_1_0_run_F_V2_Rfoot"));

	// MantleMedium across speed tiers & height scaling
	const FSpaceTraversalClipSpec MantleLow = FSpaceTraversalClipCatalog::SelectClip(
		ESpaceTraversalAction::MantleMedium, 150.0f, 130.0f, ESpaceTraversalStyle::Neutral, ESpaceTraversalFoot::Left);
	const FSpaceTraversalClipSpec MantleHigh = FSpaceTraversalClipCatalog::SelectClip(
		ESpaceTraversalAction::MantleMedium, 150.0f, 210.0f, ESpaceTraversalStyle::Neutral, ESpaceTraversalFoot::Left);
	TestTrue(TEXT("Mantle Walk selects verified MH_M_Neutral_Traversal_Mantle_1_0_walk_F_Lfoot"),
		MantleLow.bValid &&
		MantleLow.AssetPath == TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_M_Neutral_Traversal_Mantle_1_0_walk_F_Lfoot"));
	TestTrue(TEXT("Taller 2.10 m mantle has longer nominal duration than 1.30 m mantle"),
		MantleHigh.NominalDurationSec > MantleLow.NominalDurationSec);

	// Jump clips across Unarmed / Pistol / Rifle stances
	TestTrue(TEXT("Unarmed Jump Apex maps to verified Locomotion/Jog clip"),
		FSpaceTraversalClipCatalog::SelectJumpClipPath(ESpaceJumpAnimPhase::Apex, ESpaceStance::Unarmed) ==
		TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Jog/MH_MM_Unarmed_Jump_Apex"));
	TestTrue(TEXT("Rifle Jump Fall Land maps to verified Combat/Rifle clip"),
		FSpaceTraversalClipCatalog::SelectJumpClipPath(ESpaceJumpAnimPhase::FallLand, ESpaceStance::Rifle) ==
		TEXT("/Game/Animation/MetaHuman/Retargeted/Combat/Rifle/MH_MM_Rifle_Jump_Fall_Land"));

	// -------------------------------------------------------------------------
	// 4. Warp Trajectory Arc Clearance Above Obstacle Top & Clean Completion
	// -------------------------------------------------------------------------
	// 4A. VaultCover over 1.05 m mkh_deployable_cover_barricade
	FSpaceTraversalController VaultCtrl;
	FSpaceTraversalStartParams VaultStart;
	VaultStart.StartLocationCm = FVector(0.0, 0.0, 0.0);
	VaultStart.StartRotation = FRotator(0.0, 0.0, 0.0);
	VaultStart.ApproachSpeedCmS = 260.0f;
	VaultStart.Probe = BarricadeProbe;
	VaultStart.Style = ESpaceTraversalStyle::Neutral;

	TestTrue(TEXT("Vault controller rejects blocked probe cleanly"), !VaultCtrl.StartTraversal(
		FSpaceTraversalStartParams{FVector::ZeroVector, FRotator::ZeroRotator, 260.0f, BlockedProbe, ESpaceTraversalStyle::Neutral, ESpaceTraversalFoot::Left, false}));
	TestTrue(TEXT("Vault controller starts cleanly on 1.05 m barricade probe"), VaultCtrl.StartTraversal(VaultStart));
	TestTrue(TEXT("Controller IsActive() is true after StartTraversal"), VaultCtrl.IsActive());

	float PeakVaultZ = 0.0f;
	float PeakHandPlantAlpha = 0.0f;
	float PeakWarpAlpha = 0.0f;
	bool bAnyVaultClippedTop = false;
	bool bSawVaultClearPhase = false;
	bool bSawVaultCompleted = false;
	FSpaceTraversalAnimSnapshot LastVaultSnap;

	for (int32 Step = 0; Step < 80; ++Step)
	{
		const FSpaceTraversalAnimSnapshot Snap = VaultCtrl.Tick(0.02f);
		LastVaultSnap = Snap;
		PeakVaultZ = FMath::Max(PeakVaultZ, static_cast<float>(Snap.WarpedActorLocationCm.Z));
		PeakHandPlantAlpha = FMath::Max(PeakHandPlantAlpha, Snap.HandPlantIKAlpha);
		PeakWarpAlpha = FMath::Max(PeakWarpAlpha, Snap.WarpAlpha);

		if (Snap.Phase == ESpaceTraversalPhase::ClearObstacle)
		{
			bSawVaultClearPhase = true;
		}

		// Whenever character is horizontally over the barricade footprint [FrontLedge.X .. BackLedge.X],
		// feet Z MUST clear strictly above the 105 cm barricade top!
		if (Snap.WarpedActorLocationCm.X >= BarricadeProbe.FrontLedgePoint.X - 0.5 &&
			Snap.WarpedActorLocationCm.X <= BarricadeProbe.BackLedgePoint.X + 0.5)
		{
			if (Snap.WarpedActorLocationCm.Z < BarricadeProbe.FrontLedgePoint.Z + static_cast<double>(SpaceTraversalConstants::VaultApexClearanceCm) - 0.5)
			{
				bAnyVaultClippedTop = true;
			}
		}

		if (Snap.bCompleted)
		{
			bSawVaultCompleted = true;
			break;
		}
	}

	TestTrue(TEXT("Vault reached ClearObstacle phase"), bSawVaultClearPhase);
	TestFalse(TEXT("Vault warp arc NEVER clips through 105 cm barricade top across entire span"), bAnyVaultClippedTop);
	TestTrue(TEXT("Vault arc peaks cleanly above 105 cm + 14 cm clearance"),
		PeakVaultZ >= 105.0f + SpaceTraversalConstants::VaultApexClearanceCm);
	TestTrue(TEXT("Vault hand-plant IK peaks above 0.95 during ledge contact"), PeakHandPlantAlpha >= 0.95f);
	TestTrue(TEXT("Vault warp alpha reaches 1.0 during crossing"), PeakWarpAlpha >= 0.99f);
	TestTrue(TEXT("Vault completed cleanly within duration"), bSawVaultCompleted);
	TestFalse(TEXT("Vault controller IsActive() returns false upon completion"), VaultCtrl.IsActive());
	TestEqual(TEXT("Completion frame reports ESpaceTraversalPhase::Completed"),
		static_cast<uint8>(LastVaultSnap.Phase),
		static_cast<uint8>(ESpaceTraversalPhase::Completed));
	TestTrue(TEXT("Completion frame snaps cleanly to far-side LandingPoint"),
		FVector::Dist(LastVaultSnap.WarpedActorLocationCm, BarricadeProbe.LandingPoint) < 0.5);
	TestTrue(TEXT("Completion frame drops WarpAlpha and HandPlantIKAlpha back to 0"),
		FMath::IsNearlyZero(LastVaultSnap.WarpAlpha, 1.0e-3f) &&
		FMath::IsNearlyZero(LastVaultSnap.HandPlantIKAlpha, 1.0e-3f));

	// Subsequent tick after completion returns cleanly to Inactive locomotion!
	const FSpaceTraversalAnimSnapshot PostVaultSnap = VaultCtrl.Tick(0.02f);
	TestFalse(TEXT("Post-completion tick reports bActive == false"), PostVaultSnap.bActive);
	TestFalse(TEXT("Post-completion tick clears bCompleted flag"), PostVaultSnap.bCompleted);
	TestEqual(TEXT("Post-completion tick transitions cleanly back to Inactive locomotion"),
		static_cast<uint8>(PostVaultSnap.Phase),
		static_cast<uint8>(ESpaceTraversalPhase::Inactive));
	TestEqual(TEXT("Post-completion tick clears Action to None"),
		static_cast<uint8>(PostVaultSnap.Action),
		static_cast<uint8>(ESpaceTraversalAction::None));

	// 4B. HurdleLow over 72 cm low wall: verify high clearance & momentum preservation (> 220 cm/s)
	FSpaceTraversalController HurdleCtrl;
	FSpaceTraversalStartParams HurdleStart;
	HurdleStart.StartLocationCm = FVector(0.0, 0.0, 0.0);
	HurdleStart.ApproachSpeedCmS = 320.0f;
	HurdleStart.Probe = HurdleProbe;
	TestTrue(TEXT("Hurdle controller starts on 72 cm rail probe"), HurdleCtrl.StartTraversal(HurdleStart));

	bool bAnyHurdleClippedTop = false;
	float HurdleExitSpeed = 0.0f;
	for (int32 Step = 0; Step < 80; ++Step)
	{
		const FSpaceTraversalAnimSnapshot Snap = HurdleCtrl.Tick(0.02f);
		HurdleExitSpeed = Snap.ExitSpeedCmS;
		if (Snap.WarpedActorLocationCm.X >= HurdleProbe.FrontLedgePoint.X - 0.5 &&
			Snap.WarpedActorLocationCm.X <= HurdleProbe.BackLedgePoint.X + 0.5)
		{
			if (Snap.WarpedActorLocationCm.Z < HurdleProbe.FrontLedgePoint.Z + static_cast<double>(SpaceTraversalConstants::HurdleApexClearanceCm) - 0.5)
			{
				bAnyHurdleClippedTop = true;
			}
		}
		if (Snap.bCompleted)
		{
			break;
		}
	}
	TestFalse(TEXT("Hurdle warp arc clears 72 cm rail by full 24 cm clearance"), bAnyHurdleClippedTop);
	TestTrue(TEXT("Hurdle preserves running exit momentum (>= 250 cm/s without stopping)"), HurdleExitSpeed >= 250.0f);
	TestFalse(TEXT("Hurdle completes cleanly back to locomotion"), HurdleCtrl.IsActive());

	// 4C. MantleMedium onto 168 cm platform: verify crest clears ledge lip and lands at Z=168
	FSpaceTraversalController MantleCtrl;
	FSpaceTraversalStartParams MantleStart;
	MantleStart.StartLocationCm = FVector(0.0, 0.0, 0.0);
	MantleStart.ApproachSpeedCmS = 140.0f;
	MantleStart.Probe = MantleProbe;
	TestTrue(TEXT("Mantle controller starts on 168 cm platform probe"), MantleCtrl.StartTraversal(MantleStart));

	bool bAnyMantleClippedLip = false;
	FSpaceTraversalAnimSnapshot LastMantleSnap;
	for (int32 Step = 0; Step < 100; ++Step)
	{
		const FSpaceTraversalAnimSnapshot Snap = MantleCtrl.Tick(0.02f);
		LastMantleSnap = Snap;
		if (Snap.WarpedActorLocationCm.X >= MantleProbe.FrontLedgePoint.X - 0.5 &&
			Snap.WarpedActorLocationCm.Z < MantleProbe.FrontLedgePoint.Z - 0.5)
		{
			bAnyMantleClippedLip = true;
		}
		if (Snap.bCompleted)
		{
			break;
		}
	}
	TestFalse(TEXT("Mantle trajectory climbs strictly above 168 cm lip before stepping onto platform"), bAnyMantleClippedLip);
	TestTrue(TEXT("Mantle completes cleanly on top of platform at LandingPoint"),
		LastMantleSnap.bCompleted &&
		FVector::Dist(LastMantleSnap.WarpedActorLocationCm, MantleProbe.LandingPoint) < 0.5);

	// -------------------------------------------------------------------------
	// 5. Curved-Planet Non-Z-Up (+X Equator Up) Probing & Warp Invariance
	// -------------------------------------------------------------------------
	// Planet equator where local Up = +X and forward travel is +Y!
	// Floor at X in [-20..0]; 1.05 m barricade at X in [0..105], Y in [80..140], Z in [-120..120].
	TArray<FSpaceTestBox> EquatorWorld;
	EquatorWorld.Add(FSpaceTestBox{FVector(-20.0, -500.0, -500.0), FVector(0.0, 500.0, 500.0)});
	EquatorWorld.Add(FSpaceTestBox{FVector(0.0, 80.0, -120.0), FVector(105.0, 140.0, 120.0)});

	FSpaceTraversalProbeParams EquatorParams;
	EquatorParams.ActorFeetLocationCm = FVector(0.0, 0.0, 0.0);
	EquatorParams.ForwardDir = FVector(0.0, 1.0, 0.0);
	EquatorParams.UpVector = FVector(1.0, 0.0, 0.0);
	EquatorParams.ApproachSpeedCmS = 260.0f;

	const FSpaceTraversalProbeResult EquatorProbe =
		FSpaceTraversalProber::ProbeWithQuery(EquatorParams, MakeBoxWorldQuery(EquatorWorld));
	TestTrue(TEXT("Curved-planet +X-up barricade probe succeeds"), EquatorProbe.bValid);
	TestEqual(TEXT("Curved-planet +X-up 1.05 m barricade classifies as VaultCover"),
		static_cast<uint8>(EquatorProbe.Action),
		static_cast<uint8>(ESpaceTraversalAction::VaultCover));
	TestTrue(TEXT("Curved-planet +X-up measured height is ~105 cm"),
		FMath::IsNearlyEqual(EquatorProbe.ObstacleHeightCm, 105.0f, 1.5f));

	FSpaceTraversalController EquatorCtrl;
	FSpaceTraversalStartParams EquatorStart;
	EquatorStart.StartLocationCm = FVector(0.0, 0.0, 0.0);
	EquatorStart.ApproachSpeedCmS = 260.0f;
	EquatorStart.Probe = EquatorProbe;
	TestTrue(TEXT("Curved-planet +X-up vault controller starts"), EquatorCtrl.StartTraversal(EquatorStart));

	double PeakEquatorUpX = 0.0;
	FSpaceTraversalAnimSnapshot LastEquatorSnap;
	for (int32 Step = 0; Step < 80; ++Step)
	{
		LastEquatorSnap = EquatorCtrl.Tick(0.02f);
		PeakEquatorUpX = FMath::Max(PeakEquatorUpX, LastEquatorSnap.WarpedActorLocationCm.X);
		if (LastEquatorSnap.bCompleted)
		{
			break;
		}
	}
	TestTrue(TEXT("Curved-planet +X-up vault arc clears 105 cm + 14 cm along +X up axis"),
		PeakEquatorUpX >= 105.0 + static_cast<double>(SpaceTraversalConstants::VaultApexClearanceCm));
	TestTrue(TEXT("Curved-planet +X-up vault lands cleanly at far-side LandingPoint"),
		LastEquatorSnap.bCompleted &&
		FVector::Dist(LastEquatorSnap.WarpedActorLocationCm, EquatorProbe.LandingPoint) < 0.5);

	return true;
}

#endif // WITH_DEV_AUTOMATION_TESTS
