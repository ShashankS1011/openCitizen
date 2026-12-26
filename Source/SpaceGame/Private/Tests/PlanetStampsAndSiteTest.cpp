// Automation tests for real-Lidar spherical terrain stamps (PlanetStamps + TerrainModel + ChunkDetail)
// and SpaceSite modular v2 vs legacy UE 5.8 coordinate/yaw alignment.
#if WITH_DEV_AUTOMATION_TESTS

#include "Dom/JsonObject.h"
#include "Misc/AutomationTest.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "PlanetActor.h"
#include "PlanetChunkMesh.h"
#include "PlanetCubeSphere.h"
#include "PlanetQuadtree.h"
#include "PlanetSizes.h"
#include "PlanetStamps.h"
#include "PlanetTerrain.h"
#include "Serialization/JsonReader.h"
#include "Serialization/JsonSerializer.h"
#include "SpaceSite.h"
#include "SpaceSystem.h"

namespace
{
	FBox TransformBoxCorners(const FTransform& T, const FBox& LocalBox)
	{
		FBox Out(ForceInit);
		const FVector Corners[8] = {
			FVector(LocalBox.Min.X, LocalBox.Min.Y, LocalBox.Min.Z),
			FVector(LocalBox.Max.X, LocalBox.Min.Y, LocalBox.Min.Z),
			FVector(LocalBox.Min.X, LocalBox.Max.Y, LocalBox.Min.Z),
			FVector(LocalBox.Max.X, LocalBox.Max.Y, LocalBox.Min.Z),
			FVector(LocalBox.Min.X, LocalBox.Min.Y, LocalBox.Max.Z),
			FVector(LocalBox.Max.X, LocalBox.Min.Y, LocalBox.Max.Z),
			FVector(LocalBox.Min.X, LocalBox.Max.Y, LocalBox.Max.Z),
			FVector(LocalBox.Max.X, LocalBox.Max.Y, LocalBox.Max.Z),
		};
		for (const FVector& C : Corners)
		{
			Out += T.TransformPosition(C);
		}
		return Out;
	}
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlanetStampsTest, "SpaceGame.PlanetCore.Stamps",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FPlanetStampsTest::RunTest(const FString& Parameters)
{
	// Ensure global toggle starts ON and is restored unconditionally at exit.
	const bool bPrevGlobal = planet::isLidarStampsEnabled();
	planet::setLidarStampsEnabled(true);

	// 1. Load all four real-Lidar planet stamp banks and validate manifest counts & mip pyramids.
	const struct FBankSpec
	{
		const TCHAR* Name;
		planet::EPlanetTerrainKind Kind;
		size_t MinStamps;
		size_t MinCalm;
	} Specs[] = {
		{TEXT("Arden"),  planet::EPlanetTerrainKind::Earthlike, 14u, 4u},
		{TEXT("Kharis"), planet::EPlanetTerrainKind::Desert,    10u, 0u},
		{TEXT("Vesper"), planet::EPlanetTerrainKind::Alpine,    10u, 0u},
		{TEXT("Cinder"), planet::EPlanetTerrainKind::Volcanic,  10u, 0u},
	};

	std::shared_ptr<const planet::StampBank> ArdenBank;
	size_t TotalBytes = 0;
	for (const FBankSpec& Spec : Specs)
	{
		const double T0 = FPlatformTime::Seconds();
		std::shared_ptr<const planet::StampBank> Bank = APlanetActor::GetStampBankForTerrain(Spec.Kind);
		const double LoadMs = (FPlatformTime::Seconds() - T0) * 1000.0;
		TestTrue(FString::Printf(TEXT("%s stamp bank loads cleanly"), Spec.Name), Bank != nullptr && Bank->isLoaded());
		if (!Bank)
		{
			planet::setLidarStampsEnabled(bPrevGlobal);
			return false;
		}
		TestTrue(FString::Printf(TEXT("%s stamp count >= %zu (actual %zu)"), Spec.Name, Spec.MinStamps, Bank->count()),
			Bank->count() >= Spec.MinStamps);
		TestTrue(FString::Printf(TEXT("%s calm stamp count >= %zu (actual %zu)"), Spec.Name, Spec.MinCalm, Bank->calmCount()),
			Bank->calmCount() >= Spec.MinCalm);
		// Every loaded stamp must carry a full 1024 -> 4 mip pyramid (9 mip levels).
		for (size_t i = 0; i < Bank->count(); ++i)
		{
			const planet::StampAsset& S = Bank->stamp(i);
			TestEqual(FString::Printf(TEXT("%s[%zu] base width == 1024"), Spec.Name, i), S.width, 1024u);
			TestEqual(FString::Printf(TEXT("%s[%zu] mip pyramid has 9 levels (1024..4)"), Spec.Name, i),
				static_cast<uint32>(S.mips.size()), 9u);
			TestEqual(FString::Printf(TEXT("%s[%zu] coarsest mip == 4"), Spec.Name, i), S.mips.back().size, 4u);
		}
		TotalBytes += Bank->memoryBytes();
		UE_LOG(LogTemp, Display, TEXT("[test:stamps] %s: %zu stamps (%zu dramatic + %zu calm), %.2f MiB mipped, get=%.2f ms"),
			Spec.Name, Bank->count(), Bank->dramaticCount(), Bank->calmCount(),
			static_cast<double>(Bank->memoryBytes()) / (1024.0 * 1024.0), LoadMs);

		if (Spec.Kind == planet::EPlanetTerrainKind::Earthlike)
		{
			ArdenBank = Bank;
		}
	}

	// 2. Verify finite bounded heights, determinism, and [0, 1] erosion masks across all 4 stamped worlds.
	constexpr double TestRadiusM = 200000.0;
	for (const FBankSpec& Spec : Specs)
	{
		planet::TerrainParams P;
		switch (Spec.Kind)
		{
		case planet::EPlanetTerrainKind::Desert:   P = planet::makeDesertParams(TestRadiusM, 77); break;
		case planet::EPlanetTerrainKind::Alpine:   P = planet::makeAlpineParams(TestRadiusM, 77); break;
		case planet::EPlanetTerrainKind::Volcanic: P = planet::makeCinderParams(TestRadiusM, 77); break;
		default:                                   P = planet::makeEarthlikeParams(TestRadiusM, 77); break;
		}
		P.rivers = false; // fast planetary sweep across all 4 worlds
		P.stampBank = APlanetActor::GetStampBankForTerrain(Spec.Kind);
		const planet::TerrainModel Terrain(P);
		TestTrue(FString::Printf(TEXT("%s hasActiveStamps"), Spec.Name), Terrain.hasActiveStamps());

		int32 ActiveCount = 0;
		int32 FlowHits = 0;
		int32 TalusHits = 0;
		int32 WearHits = 0;
		int32 StrataHits = 0;
		bool bAllFinite = true;
		bool bAllInBounds = true;
		bool bAllMasksUnit = true;

		constexpr int32 NumPts = 1000;
		const double GoldenAngle = planet::kPi * (3.0 - std::sqrt(5.0));
		for (int32 i = 0; i < NumPts; ++i)
		{
			const double Y = 1.0 - (2.0 * (static_cast<double>(i) + 0.5)) / static_cast<double>(NumPts);
			const double Rad = std::sqrt(FMath::Max(0.0, 1.0 - Y * Y));
			const double Theta = GoldenAngle * static_cast<double>(i);
			const planet::Vec3d Dir = planet::normalized(planet::Vec3d(std::cos(Theta) * Rad, std::sin(Theta) * Rad, Y));
			const planet::TerrainSample S = Terrain.sampleAt(Dir, 0.0);

			if (!std::isfinite(S.heightM) || !std::isfinite(S.flowMask) || !std::isfinite(S.talusMask)
				|| !std::isfinite(S.wearMask) || !std::isfinite(S.strataMask) || !std::isfinite(S.stampWeight))
			{
				bAllFinite = false;
			}
			if (S.heightM < Terrain.minHeightM() || S.heightM > Terrain.maxHeightM())
			{
				bAllInBounds = false;
			}
			if (S.flowMask < 0.0f || S.flowMask > 1.0f
				|| S.talusMask < 0.0f || S.talusMask > 1.0f
				|| S.wearMask < 0.0f || S.wearMask > 1.0f
				|| S.strataMask < 0.0f || S.strataMask > 1.0f
				|| S.stampWeight < 0.0f || S.stampWeight > 1.0f)
			{
				bAllMasksUnit = false;
			}
			if (S.stampWeight > 0.05f)
			{
				++ActiveCount;
			}
			if (S.flowMask > 0.08f) ++FlowHits;
			if (S.talusMask > 0.08f) ++TalusHits;
			if (S.wearMask > 0.08f) ++WearHits;
			if (S.strataMask > 0.08f) ++StrataHits;
		}
		TestTrue(FString::Printf(TEXT("%s all 1000 samples finite (zero NaNs)"), Spec.Name), bAllFinite);
		TestTrue(FString::Printf(TEXT("%s all 1000 heights inside [MinHeightM, MaxHeightM]"), Spec.Name), bAllInBounds);
		TestTrue(FString::Printf(TEXT("%s all 1000 erosion masks strictly in [0, 1]"), Spec.Name), bAllMasksUnit);
		TestTrue(FString::Printf(TEXT("%s stamps fire broadly on land (%d/%d)"), Spec.Name, ActiveCount, NumPts), ActiveCount > 250);
		TestTrue(FString::Printf(TEXT("%s all 4 masks active (flow=%d talus=%d wear=%d strata=%d)"),
			Spec.Name, FlowHits, TalusHits, WearHits, StrataHits),
			FlowHits > 20 && TalusHits > 20 && WearHits > 20 && StrataHits > 20);
	}

	// 3. Detailed Arden verification: determinism, ocean/settlement/river fade, polar & seam continuity,
	//    minWavelengthM mip smoothing, ChunkDetail TErosion packing, runtime A/B toggle, & benchmarks.
	planet::TerrainParams ArdenParams = planet::makeEarthlikeParams(200000.0, 42);
	ArdenParams.rivers = true;
	ArdenParams.stampBank = ArdenBank;
	planet::TerrainModel ArdenStamped(ArdenParams);

	planet::TerrainParams ArdenBaseParams = ArdenParams;
	ArdenBaseParams.stampBank.reset();
	const planet::TerrainModel ArdenBaseline(ArdenBaseParams);

	// Pick one inland point, one ocean point, and one river-channel point.
	planet::Vec3d LandDir(0.0, 0.0, 1.0);
	planet::Vec3d OceanDir(0.0, 0.0, -1.0);
	planet::Vec3d RiverDir(0.0, 0.0, 1.0);
	bool bFoundLand = false, bFoundOcean = false, bFoundRiver = false;
	const double GoldenAngle = planet::kPi * (3.0 - std::sqrt(5.0));
	for (int32 i = 0; i < 6000 && !(bFoundLand && bFoundOcean && bFoundRiver); ++i)
	{
		const double Y = 1.0 - (2.0 * (static_cast<double>(i) + 0.5)) / 6000.0;
		const double Rad = std::sqrt(FMath::Max(0.0, 1.0 - Y * Y));
		const double Theta = GoldenAngle * static_cast<double>(i);
		const planet::Vec3d Dir = planet::normalized(planet::Vec3d(std::cos(Theta) * Rad, std::sin(Theta) * Rad, Y));
		const planet::TerrainSample S = ArdenStamped.sampleAt(Dir);
		if (!bFoundLand && S.heightM > 120.0 && S.stampWeight > 0.4f && S.riverDistanceM > 200.0)
		{
			LandDir = Dir;
			bFoundLand = true;
		}
		if (!bFoundOcean && S.heightM < -50.0 && S.underWater())
		{
			OceanDir = Dir;
			bFoundOcean = true;
		}
		if (!bFoundRiver && S.riverDistanceM <= 0.1 && S.waterHeightM > 1.0)
		{
			RiverDir = Dir;
			bFoundRiver = true;
		}
	}
	TestTrue(TEXT("Found stamped inland point on Arden"), bFoundLand);
	TestTrue(TEXT("Found open ocean point on Arden"), bFoundOcean);

	// Determinism check.
	const planet::TerrainSample S1 = ArdenStamped.sampleAt(LandDir);
	const planet::TerrainSample S2 = ArdenStamped.sampleAt(LandDir);
	TestEqual(TEXT("Stamped height is repeatable"), S1.heightM, S2.heightM);
	TestEqual(TEXT("Stamped flowMask is repeatable"), S1.flowMask, S2.flowMask);
	TestEqual(TEXT("Stamped talusMask is repeatable"), S1.talusMask, S2.talusMask);

	// Open ocean fade == 0.0.
	const planet::TerrainSample OceanSample = ArdenStamped.sampleAt(OceanDir);
	TestEqual(TEXT("Open ocean stampWeight == 0"), OceanSample.stampWeight, 0.0f);
	TestEqual(TEXT("Open ocean flowMask == 0"), OceanSample.flowMask, 0.0f);
	TestEqual(TEXT("Open ocean talusMask == 0"), OceanSample.talusMask, 0.0f);

	// Riverbed fade == 0.0 (when river point found).
	if (bFoundRiver)
	{
		const planet::TerrainSample RiverSample = ArdenStamped.sampleAt(RiverDir);
		TestEqual(TEXT("Riverbed stampWeight == 0"), RiverSample.stampWeight, 0.0f);
		TestEqual(TEXT("Riverbed flowMask == 0"), RiverSample.flowMask, 0.0f);
	}

	// Settlement footprint (addSite) fade == 0.0.
	ArdenStamped.addSite(LandDir, 180.0, 120.0);
	const planet::TerrainSample SiteCenter = ArdenStamped.sampleAt(LandDir);
	TestEqual(TEXT("Settlement centre stampWeight == 0"), SiteCenter.stampWeight, 0.0f);
	TestEqual(TEXT("Settlement centre talusMask == 0"), SiteCenter.talusMask, 0.0f);
	TestEqual(TEXT("Settlement centre strataMask == 0"), SiteCenter.strataMask, 0.0f);

	// Polar & cube-edge continuity sweep (2 m step, check zero unphysical seam jumps).
	auto CheckContinuity = [&](const planet::Vec3d& StartDir, const planet::Vec3d& StepTan, const TCHAR* Label)
	{
		double MaxStepDeltaM = 0.0;
		double PrevH = ArdenStamped.heightAt(StartDir, 0.0);
		for (int32 s = 1; s <= 120; ++s)
		{
			const planet::Vec3d CurDir = planet::normalized(StartDir + StepTan * (static_cast<double>(s) * 2.0 / ArdenParams.radiusM));
			const double CurH = ArdenStamped.heightAt(CurDir, 0.0);
			MaxStepDeltaM = FMath::Max(MaxStepDeltaM, FMath::Abs(CurH - PrevH));
			PrevH = CurH;
		}
		// Over a 2 m step, even a steep 75 deg cliff rises < 7.5 m; a seam pop would jump tens/hundreds of metres.
		TestTrue(FString::Printf(TEXT("%s continuity (max 2m step %.2f m < 16 m)"), Label, MaxStepDeltaM),
			MaxStepDeltaM < 16.0);
	};
	CheckContinuity(planet::normalized(planet::Vec3d(-0.0006, 0.0, 1.0)), planet::Vec3d(1.0, 0.0, 0.0), TEXT("North Pole"));
	CheckContinuity(planet::normalized(planet::Vec3d(1.0, 0.9994, 0.2)), planet::normalized(planet::Vec3d(0.0, 1.0, 0.0)), TEXT("Cube-Face Seam"));

	// minWavelengthM mip smoothing check (coarse orbital sampling has strictly lower high-frequency step variance).
	{
		const planet::Vec3d TestPt = planet::normalized(planet::Vec3d(0.42, 0.61, 0.67));
		const planet::Vec3d Tan = planet::normalized(planet::cross(planet::Vec3d(0.0, 0.0, 1.0), TestPt));
		double FineVar = 0.0, CoarseVar = 0.0;
		double PrevFine = ArdenBank->evaluateAt(TestPt, ArdenParams.radiusM, 42, 0.0, planet::StampEvalContext{}).deltaHeightM;
		double PrevCoarse = ArdenBank->evaluateAt(TestPt, ArdenParams.radiusM, 42, 2000.0, planet::StampEvalContext{}).deltaHeightM;
		for (int32 s = 1; s <= 80; ++s)
		{
			const planet::Vec3d D = planet::normalized(TestPt + Tan * (static_cast<double>(s) * 20.0 / ArdenParams.radiusM));
			const double F = ArdenBank->evaluateAt(D, ArdenParams.radiusM, 42, 0.0, planet::StampEvalContext{}).deltaHeightM;
			const double C = ArdenBank->evaluateAt(D, ArdenParams.radiusM, 42, 2000.0, planet::StampEvalContext{}).deltaHeightM;
			FineVar += FMath::Abs(F - PrevFine);
			CoarseVar += FMath::Abs(C - PrevCoarse);
			PrevFine = F;
			PrevCoarse = C;
		}
		TestTrue(FString::Printf(TEXT("Coarse orbital mip smoother than mip 0 (coarse=%.2f <= fine=%.2f)"), CoarseVar, FineVar),
			CoarseVar <= FineVar + 1.0e-3);
	}

	// ChunkDetail TErosion packing check (non-empty 64x64x4 on stamped terrain, empty when toggled OFF).
	const planet::NodeId LandNode = planet::nodeContaining(planet::normalized(planet::Vec3d(0.45, -0.55, 0.70)), 8);
	planet::ChunkDetail DetailOn;
	planet::buildChunkDetail(ArdenStamped, LandNode, 64, DetailOn);
	TestEqual(TEXT("ChunkDetail packs 64x64x4 erosionTexels when stamps active"),
		static_cast<uint32>(DetailOn.erosionTexels.size()), 64u * 64u * 4u);

	// Runtime A/B toggle check: disabling Lidar stamps must match unstamped baseline bit-for-bit!
	planet::setLidarStampsEnabled(false);
	TestFalse(TEXT("hasActiveStamps == false when toggled OFF"), ArdenStamped.hasActiveStamps());
	const planet::Vec3d ToggleCheckDir = planet::normalized(planet::Vec3d(-0.62, 0.41, 0.67));
	const planet::TerrainSample OffSample = ArdenStamped.sampleAt(ToggleCheckDir);
	const planet::TerrainSample BaseSample = ArdenBaseline.sampleAt(ToggleCheckDir);
	TestEqual(TEXT("Toggled-OFF height matches unstamped baseline"), OffSample.heightM, BaseSample.heightM);
	TestEqual(TEXT("Toggled-OFF flowMask == 0"), OffSample.flowMask, 0.0f);
	TestEqual(TEXT("Toggled-OFF stampWeight == 0"), OffSample.stampWeight, 0.0f);
	planet::ChunkDetail DetailOff;
	planet::buildChunkDetail(ArdenStamped, LandNode, 64, DetailOff);
	TestTrue(TEXT("ChunkDetail leaves erosionTexels empty when stamps toggled OFF"), DetailOff.erosionTexels.empty());

	// Re-enable and run lightweight performance benchmark (chunk mesh + detail build & ns/sample).
	planet::setLidarStampsEnabled(true);
	const planet::Vec3d BenchDir = planet::normalized(planet::Vec3d(0.45, -0.55, 0.70));
	const planet::Vec3d BenchTan = planet::normalized(planet::cross(planet::Vec3d(0.0, 0.0, 1.0), BenchDir));
	planet::StampEvalContext BenchCtx;
	BenchCtx.landness = 1.0;
	BenchCtx.mountain = 0.75;
	BenchCtx.baseHeightM = 1100.0;

	constexpr int32 BenchSamples = 4000;
	double Sink = 0.0;
	const double TStamp0 = FPlatformTime::Seconds();
	for (int32 i = 0; i < BenchSamples; ++i)
	{
		const planet::Vec3d D = planet::normalized(BenchDir + BenchTan * (static_cast<double>(i) * 5.0 / ArdenParams.radiusM));
		Sink += ArdenBank->evaluateAt(D, ArdenParams.radiusM, 42, 4.0, BenchCtx).deltaHeightM;
	}
	const double StampNsPerSample = ((FPlatformTime::Seconds() - TStamp0) * 1.0e9) / static_cast<double>(BenchSamples);

	planet::ChunkMesh BenchMesh;
	planet::ChunkDetail BenchDetail;
	const double TChunk0 = FPlatformTime::Seconds();
	planet::buildChunkMesh(ArdenStamped, LandNode, planet::ChunkMeshParams(), BenchMesh);
	const double TChunk1 = FPlatformTime::Seconds();
	planet::buildChunkDetail(ArdenStamped, LandNode, 64, BenchDetail);
	const double TChunk2 = FPlatformTime::Seconds();

	UE_LOG(LogTemp, Display, TEXT("[test:stamps] BENCHMARK | total 4-planet RAM=%.1f MiB | evaluateAt=%.0f ns/sample | buildChunkMesh=%.2f ms | buildChunkDetail(64)=%.2f ms | sink=%.1f"),
		static_cast<double>(TotalBytes) / (1024.0 * 1024.0),
		StampNsPerSample,
		(TChunk1 - TChunk0) * 1000.0,
		(TChunk2 - TChunk1) * 1000.0,
		Sink);

	planet::setLidarStampsEnabled(bPrevGlobal);
	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FSpaceSiteAxisAlignmentTest, "SpaceGame.Site.AxisAlignment",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FSpaceSiteAxisAlignmentTest::RunTest(const FString& Parameters)
{
	// The eye meter uses the authored frame of the streamed room. Check
	// both signs of Y and the original unreflected site convention.
	const FTransform Frame(FRotator(47., -128., 19.), FVector(9675123., -15028000., 774201.));
	for (const FVector& EyeM : {FVector(143.5, 212., 8.25), FVector(-210.7, -341.1, 3.53)})
	{
		for (const bool bModular : {false, true})
		{
			const FVector EyeLocalCm = ASpaceSite::SiteLocalCm(EyeM, bModular);
			const FVector WorldCm = Frame.TransformPositionNoScale(EyeLocalCm);
			const FVector SiteM = ASpaceSite::SiteMetersFromLocalCm(Frame.InverseTransformPositionNoScale(WorldCm), bModular);
			TestTrue(TEXT("Room queries recover the original site coordinates"), SiteM.Equals(EyeM, .00001));
			const FVector OtherSide = ASpaceSite::SiteMetersFromLocalCm(EyeLocalCm, !bModular);
			TestTrue(TEXT("The reflected eye is outside the source room"), FMath::Abs(OtherSide.Y - EyeM.Y) > 400.);
		}
	}

	// 1. Timberline Cross (arden_loc_32.json) straight road segments along X (yaw=0):
	//    SM_gw_paved_road_straight_16m UE local bounds are X in [-800, +800], Y in [-538.2, +538.2] cm.
	const FBox RoadBox(FVector(-800.0, -538.2, -300.0), FVector(800.0, 538.2, 86.0));
	const FTransform RoadA = ASpaceSite::InstanceLocalTransform(FVector(-64.0, 0.0, 0.0), 0.0, 0.0, 0.0, 1.0, true);
	const FTransform RoadB = ASpaceSite::InstanceLocalTransform(FVector(-48.0, 0.0, 0.0), 0.0, 0.0, 0.0, 1.0, true);
	const FBox BoxRoadA = TransformBoxCorners(RoadA, RoadBox);
	const FBox BoxRoadB = TransformBoxCorners(RoadB, RoadBox);
	TestTrue(TEXT("Adjacent yaw=0 16m roads meet flush end-to-end along X with 0 cm gap"),
		FMath::IsNearlyEqual(BoxRoadA.Max.X, BoxRoadB.Min.X, 0.5)
		&& FMath::IsNearlyEqual(BoxRoadA.GetSize().X, 1600.0, 0.5)
		&& FMath::IsNearlyEqual(BoxRoadA.GetSize().Y, 1076.4, 0.5));

	// 2. Fort Halcyon (arden_loc_25.json) industrial deckways along Y (yaw=90):
	//    Adjacent tiles at (-20, -40, 0) and (-20, -24, 0) must meet flush along Y with 0 cm gap!
	const FBox DeckBox(FVector(-800.0, -488.4, -350.0), FVector(800.0, 488.4, 34.0));
	const FTransform DeckA = ASpaceSite::InstanceLocalTransform(FVector(-20.0, -40.0, 0.0), 90.0, 0.0, 0.0, 1.0, true);
	const FTransform DeckB = ASpaceSite::InstanceLocalTransform(FVector(-20.0, -24.0, 0.0), 90.0, 0.0, 0.0, 1.0, true);
	const FBox BoxDeckA = TransformBoxCorners(DeckA, DeckBox);
	const FBox BoxDeckB = TransformBoxCorners(DeckB, DeckBox);
	TestTrue(TEXT("Adjacent yaw=90 16m deckways meet flush end-to-end along Y with 0 cm gap"),
		FMath::IsNearlyEqual(BoxDeckB.Max.Y, BoxDeckA.Min.Y, 0.5)
		&& FMath::IsNearlyEqual(BoxDeckA.GetSize().Y, 1600.0, 0.5)
		&& FMath::IsNearlyEqual(BoxDeckA.GetSize().X, 976.8, 0.5));

	// 3. Fort Halcyon (arden_loc_25.json) carrier arm + hangar + DECK ALPHA/BRAVO pads:
	//    Verify directly from Content/Places/arden_loc_25.json that the 144m carrier arm points
	//    straight along -X (away from the hangar at +26) and strictly contains DECK ALPHA and DECK BRAVO!
	const FString HalcyonPath = FPaths::ProjectContentDir() / TEXT("Places/arden_loc_25.json");
	FString HalcyonText;
	TSharedPtr<FJsonObject> HalcyonJson;
	TestTrue(TEXT("Load arden_loc_25.json (Fort Halcyon)"),
		FFileHelper::LoadFileToString(HalcyonText, *HalcyonPath)
		&& FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(HalcyonText), HalcyonJson)
		&& HalcyonJson.IsValid());

	// Exact UE StaticMesh local bounds verified from UE 5.8 Interchange import.
	const FBox CarrierLocal(FVector(-2341.0, 0.0, -587.5), FVector(2341.0, 14484.0, 96.4));
	const FBox HangarLocal(FVector(-4748.1, -2220.0, -19.8), FVector(3898.8, 2560.0, 2197.5));
	const FTransform CarrierT = ASpaceSite::InstanceLocalTransform(FVector(-20.0, 0.0, 0.08), 270.0, 0.0, 0.0, 0.72, true);
	const FTransform HangarT = ASpaceSite::InstanceLocalTransform(FVector(26.0, 14.1, 0.0), 270.0, 0.0, 0.0, 0.88, true);
	const FBox CarrierWorld = TransformBoxCorners(CarrierT, CarrierLocal);
	const FBox HangarWorld = TransformBoxCorners(HangarT, HangarLocal);

	// Carrier arm must extend from X = -2000 cm out to X = -12428.5 cm (length 104.3 m along -X, width 33.7 m along Y).
	TestTrue(TEXT("Fort Halcyon carrier arm extends straight along -X away from hangar"),
		FMath::IsNearlyEqual(CarrierWorld.Max.X, -2000.0, 1.0)
		&& FMath::IsNearlyEqual(CarrierWorld.Min.X, -12428.48, 2.0)
		&& FMath::IsNearlyEqual(CarrierWorld.GetSize().Y, 3371.04, 2.0));

	// Both DECK ALPHA (-64.5, +7.4) and DECK BRAVO (-86.2, -7.4) must sit squarely ON the carrier arm!
	const FVector DeckAlphaCm = ASpaceSite::SiteLocalCm(FVector(-64.5, 7.4, 0.1), true);
	const FVector DeckBravoCm = ASpaceSite::SiteLocalCm(FVector(-86.2, -7.4, 0.1), true);
	TestTrue(TEXT("DECK ALPHA lands strictly inside carrier arm footprint"),
		DeckAlphaCm.X > CarrierWorld.Min.X && DeckAlphaCm.X < CarrierWorld.Max.X
		&& DeckAlphaCm.Y > CarrierWorld.Min.Y && DeckAlphaCm.Y < CarrierWorld.Max.Y);
	TestTrue(TEXT("DECK BRAVO lands strictly inside carrier arm footprint"),
		DeckBravoCm.X > CarrierWorld.Min.X && DeckBravoCm.X < CarrierWorld.Max.X
		&& DeckBravoCm.Y > CarrierWorld.Min.Y && DeckBravoCm.Y < CarrierWorld.Max.Y);

	// Garrison hangar monolith must match M_y-reflected Blender bounds [347.2..4553.6, -5588.3..+2020.9] cm.
	TestTrue(TEXT("Fort Halcyon garrison hangar matches exact M_y-reflected Blender footprint"),
		FMath::IsNearlyEqual(HangarWorld.Min.X, 347.2, 2.0)
		&& FMath::IsNearlyEqual(HangarWorld.Max.X, 4553.6, 2.0)
		&& FMath::IsNearlyEqual(HangarWorld.Min.Y, -5588.33, 2.0)
		&& FMath::IsNearlyEqual(HangarWorld.Max.Y, 2020.94, 2.0));

	// 4. Non-cardinal yaw + sloped pitch verification (Meridian viaduct: yaw=-119.91, pitch=-2.04 rises along +X):
	const FTransform ViaductT = ASpaceSite::InstanceLocalTransform(FVector(-1189.13, -101.35, 4.0), -119.91, -2.04, 0.0, 1.0, true);
	const FVector ViaductFwd = ViaductT.TransformVectorNoScale(FVector::ForwardVector);
	const FVector NextPosCm = ASpaceSite::SiteLocalCm(FVector(-1211.34, -140.07, 5.58), true);
	const FVector PrevPosCm = ASpaceSite::SiteLocalCm(FVector(-1189.13, -101.35, 4.0), true);
	const FVector ExpectedDir = (NextPosCm - PrevPosCm).GetSafeNormal();
	TestTrue(TEXT("Sloped viaduct (yaw=-119.91, pitch=-2.04) aligns with exact 3D ramp vector (dot > 0.9999)"),
		FVector::DotProduct(ViaductFwd, ExpectedDir) > 0.9999);

	// 5. Legacy /Game/Blocks compatibility (bModularV2 = false):
	//    Legacy blocks have forward along UE local +Y, so yaw=0 must rotate (0, 1, 0) onto actor +X (1, 0, 0).
	const FTransform LegacyT = ASpaceSite::InstanceLocalTransform(FVector(10.0, 20.0, 0.0), 0.0, 0.0, 0.0, 1.0, false);
	const FVector LegacyFwd = LegacyT.TransformVectorNoScale(FVector(0.0, 1.0, 0.0));
	TestTrue(TEXT("Legacy /Game/Blocks yaw=0 maps local +Y forward onto actor +X"),
		LegacyFwd.Equals(FVector(1.0, 0.0, 0.0), 1.0e-4)
		&& LegacyT.GetLocation().Equals(FVector(1000.0, 2000.0, 0.0), 1.0e-3));

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlanetWorldManifestsTest, "SpaceGame.PlanetCore.WorldManifests",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FPlanetWorldManifestsTest::RunTest(const FString& Parameters)
{
	auto AuditWorldManifest = [this](const TCHAR* RelPath, const TCHAR* Label, const int32 ExpectedCount, const double MinSepFloorKm, int32& OutCount) -> bool
	{
		OutCount = 0;
		const FString FullPath = FPaths::ProjectContentDir() / RelPath;
		FString JsonText;
		TSharedPtr<FJsonObject> RootObj;
		const bool bLoaded = FPaths::FileExists(FullPath)
			&& FFileHelper::LoadFileToString(JsonText, *FullPath)
			&& FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(JsonText), RootObj)
			&& RootObj.IsValid();
		TestTrue(FString::Printf(TEXT("%s manifest loads cleanly (%s)"), Label, RelPath), bLoaded);
		if (!bLoaded)
		{
			return false;
		}

		double MinSepKm = 0.0;
		const bool bHasMinSep = RootObj->TryGetNumberField(TEXT("min_separation_km"), MinSepKm);
		TestTrue(FString::Printf(TEXT("%s min_separation_km >= %.1f km (actual %.1f km)"), Label, MinSepFloorKm, MinSepKm),
			bHasMinSep && std::isfinite(MinSepKm) && MinSepKm >= MinSepFloorKm);

		const TArray<TSharedPtr<FJsonValue>>* SitesArr = nullptr;
		const bool bHasSites = RootObj->TryGetArrayField(TEXT("sites"), SitesArr) && SitesArr != nullptr;
		TestTrue(FString::Printf(TEXT("%s manifest has sites array"), Label), bHasSites);
		if (!bHasSites)
		{
			return false;
		}

		OutCount = SitesArr->Num();
		TestEqual(FString::Printf(TEXT("%s site count == %d"), Label, ExpectedCount), OutCount, ExpectedCount);

		TSet<FString> SeenIds;
		int32 ValidEntries = 0;
		for (int32 Idx = 0; Idx < SitesArr->Num(); ++Idx)
		{
			const TSharedPtr<FJsonObject> SiteObj = (*SitesArr)[Idx].IsValid() ? (*SitesArr)[Idx]->AsObject() : nullptr;
			if (!TestTrue(FString::Printf(TEXT("%s[%d] is a JSON object"), Label, Idx), SiteObj.IsValid()))
			{
				continue;
			}
			FString SiteId, Title;
			double FlatR = 0.0;
			double BlendR = 0.0;
			const bool bGotId = SiteObj->TryGetStringField(TEXT("id"), SiteId) && !SiteId.IsEmpty();
			const bool bGotTitle = SiteObj->TryGetStringField(TEXT("title"), Title) && !Title.IsEmpty();
			const bool bGotFlat = SiteObj->TryGetNumberField(TEXT("flat_radius_m"), FlatR) && std::isfinite(FlatR) && FlatR > 0.0;
			const bool bGotBlend = SiteObj->TryGetNumberField(TEXT("blend_radius_m"), BlendR) && std::isfinite(BlendR) && BlendR > 0.0;
			const bool bUnique = bGotId && !SeenIds.Contains(SiteId);
			if (bGotId)
			{
				SeenIds.Add(SiteId);
			}
			const FString SiteJsonPath = FPaths::ProjectContentDir() / TEXT("Places") / (SiteId + TEXT(".json"));
			const bool bFileExists = bGotId && FPaths::FileExists(SiteJsonPath) && ASpaceSite::Exists(SiteId);

			TestTrue(FString::Printf(TEXT("%s[%d] '%s' unique id, non-empty title, valid flat/blend radii (%.1f/%.1f), and JSON exists"),
				Label, Idx, *SiteId, FlatR, BlendR),
				bGotId && bUnique && bGotTitle && bGotFlat && bGotBlend && bFileExists);
			if (bGotId && bUnique && bGotTitle && bGotFlat && bGotBlend && bFileExists)
			{
				++ValidEntries;
			}
		}
		TestEqual(FString::Printf(TEXT("%s all %d manifest entries valid"), Label, ExpectedCount), ValidEntries, ExpectedCount);
		return ValidEntries == ExpectedCount;
	};

	int32 ArdenCount = 0;
	int32 KharisCount = 0;
	AuditWorldManifest(TEXT("Places/arden_world_manifest.json"), TEXT("Arden"), 50, 10.0, ArdenCount);
	AuditWorldManifest(TEXT("Places/kharis_world_manifest.json"), TEXT("Kharis"), 15, 5.0, KharisCount);

	// Both live V2 capital cities exist cleanly in Content/Places/.
	TestTrue(TEXT("Port Meridian V11 (meridian_v2) exists"), ASpaceSite::Exists(TEXT("meridian_v2")));
	TestTrue(TEXT("Mos Karran V4 (mos_karran_v2) exists"), ASpaceSite::Exists(TEXT("mos_karran_v2")));

	// Total Helion places: 19 base + 4 Helion extra world capitals + 50 Arden + 15 Kharis = 88, strictly < 100 (galaxy WorldPlace threshold).
	const int32 BaseSystemPlaces = static_cast<int32>(FSpaceSystem::Count);
	constexpr int32 ExtraHelionCapitals = 4;
	const int32 TotalHelionPlaces = BaseSystemPlaces + ExtraHelionCapitals + ArdenCount + KharisCount;
	TestEqual(TEXT("Total Helion places == 88 (19 base + 4 extra + 50 Arden + 15 Kharis)"), TotalHelionPlaces, 88);
	TestTrue(FString::Printf(TEXT("Total Helion places (%d) strictly below galaxy WorldPlace threshold (< 100)"), TotalHelionPlaces),
		TotalHelionPlaces < 100);

	return true;
}

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FPlanetTerrainAdaptiveSiteTest, "SpaceGame.PlanetCore.TerrainAdaptiveSites",
	EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter)
bool FPlanetTerrainAdaptiveSiteTest::RunTest(const FString& Parameters)
{
	// 1. Tangent-plane spherical curvature compensation (+d^2 / (2*R0)) on Arden and Kharis at the size they have in this build.
	auto VerifyCurvatureFlush = [this](const TCHAR* WorldName, planet::TerrainParams Params, const double TestDistM)
	{
		Params.rivers = false;
		Params.enableLidarStamps = false;
		planet::TerrainModel Terrain(Params);
		const double R = Params.radiusM;
		const planet::Vec3d SiteDir = planet::normalized(planet::Vec3d(0.48, 0.56, 0.67));
		const planet::TerrainModel::Site& Site = Terrain.addSite(SiteDir, TestDistM + 200.0, 200.0);

		const planet::Vec3d Tangents[2] = {
			Site.east,
			planet::normalized(Site.east + Site.north),
		};
		for (int32 t = 0; t < 2; ++t)
		{
			const planet::Vec3d PlanePtM = Site.dir * (R + Site.heightM) + Tangents[t] * TestDistM;
			const planet::Vec3d QueryDir = planet::normalized(PlanePtM);
			const double ExpectedHeightM = planet::length(PlanePtM) - R;
			const double ActualHeightM = Terrain.heightAt(QueryDir);
			const double ErrM = FMath::Abs(ActualHeightM - ExpectedHeightM);
			TestTrue(FString::Printf(TEXT("%s curvature flush at d=%.0f m (axis %d): err=%.5f m < 0.02 m"),
				WorldName, TestDistM, t, ErrM), ErrM < 0.02);
		}
	};

	VerifyCurvatureFlush(TEXT("Arden"), planet::makeEarthlikeParams(planet::kArdenRadiusM, 42u), 1000.0);
	VerifyCurvatureFlush(TEXT("Kharis"), planet::makeDesertParams(planet::kKharisRadiusM, 77u), 850.0);

	// 2. PerFootprintMicroGrade with bInteriorCutGuard = true on a naturally sloped Kharis hillside:
	//    Strictly enforces terrain <= FloorZ - 0.18 m everywhere inside the footprint (+1.2 m guard band),
	//    while leaving natural sloping terrain 25 m outside 100% untouched!
	{
		planet::TerrainParams KharisParams = planet::makeDesertParams(planet::kKharisRadiusM, 77u);
		KharisParams.rivers = false;
		KharisParams.enableLidarStamps = false;
		planet::TerrainModel KharisTerrain(KharisParams);
		const double R = KharisParams.radiusM;

		planet::Vec3d SlopeDir = planet::normalized(planet::Vec3d(0.60, 0.35, 0.72));
		bool bFoundSlope = false;
		const double GoldenAngle = planet::kPi * (3.0 - std::sqrt(5.0));
		for (int32 i = 0; i < 600; ++i)
		{
			const double Y = 1.0 - (2.0 * (static_cast<double>(i) + 0.5)) / 600.0;
			const double Rad = std::sqrt(FMath::Max(0.0, 1.0 - Y * Y));
			const double Theta = GoldenAngle * static_cast<double>(i);
			const planet::Vec3d Cand = planet::normalized(planet::Vec3d(std::cos(Theta) * Rad, std::sin(Theta) * Rad, Y));
			if (KharisTerrain.heightAt(Cand) > 20.0 && KharisTerrain.slopeDegAt(Cand, 6.0) >= 4.0)
			{
				SlopeDir = Cand;
				bFoundSlope = true;
				break;
			}
		}
		TestTrue(TEXT("Found naturally sloped Kharis hillside for PerFootprintMicroGrade test"), bFoundSlope);

		const planet::Vec3d Pole = FMath::Abs(SlopeDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
		const planet::Vec3d BasisEast = planet::normalized(planet::cross(Pole, SlopeDir));
		const planet::Vec3d BasisNorth = planet::cross(SlopeDir, BasisEast);
		const double CenterBaseH = KharisTerrain.heightAt(SlopeDir);

		planet::TerrainModel::SitePadPatch Patch;
		Patch.centerEastM = 0.0;
		Patch.centerNorthM = 0.0;
		Patch.halfX = 8.0;
		Patch.halfY = 6.0;
		Patch.cosYaw = 1.0;
		Patch.sinYaw = 0.0;
		Patch.floorRelM = 0.0;
		Patch.blendM = 10.0;
		Patch.bInteriorCutGuard = true;

		// Record untouched baseline heights 25 m outside the footprint edge (sd = 25 m > blendM = 10 m).
		const planet::Vec3d OutsideEastDir = planet::normalized(SlopeDir * (R + CenterBaseH) + BasisEast * (Patch.halfX + 25.0));
		const planet::Vec3d OutsideNorthDir = planet::normalized(SlopeDir * (R + CenterBaseH) + BasisNorth * (Patch.halfY + 25.0));
		const double BaselineOutsideEastH = KharisTerrain.heightAt(OutsideEastDir);
		const double BaselineOutsideNorthH = KharisTerrain.heightAt(OutsideNorthDir);

		const std::vector<planet::TerrainModel::SitePadPatch> Patches = { Patch };
		const planet::TerrainModel::Site& MicroSite = KharisTerrain.addMicroGradedSite(SlopeDir, BasisNorth, 40.0, Patches);
		TestEqual(TEXT("Micro-graded site mode is PerFootprintMicroGrade"),
			static_cast<uint8>(MicroSite.gradeMode), static_cast<uint8>(planet::ESiteGradeMode::PerFootprintMicroGrade));

		bool bAllInsideBelowGuard = true;
		double WorstViolationM = -1.0e9;
		for (int32 ix = -2; ix <= 2; ++ix)
		{
			const double E = static_cast<double>(ix) * 4.0; // [-8..+8]
			for (int32 iy = -2; iy <= 2; ++iy)
			{
				const double N = static_cast<double>(iy) * 3.0; // [-6..+6]
				const planet::Vec3d PlanePtM = MicroSite.dir * (R + MicroSite.heightM + Patch.floorRelM)
					+ MicroSite.east * E + MicroSite.north * N;
				const double FloorPlaneH = planet::length(PlanePtM) - R;
				const double ActualH = KharisTerrain.heightAt(planet::normalized(PlanePtM));
				const double MarginAboveGuard = ActualH - (FloorPlaneH - 0.18);
				WorstViolationM = FMath::Max(WorstViolationM, MarginAboveGuard);
				if (MarginAboveGuard > 0.005)
				{
					bAllInsideBelowGuard = false;
				}
			}
		}
		// Also verify the +1.0 m guard perimeter (sd = 1.0 <= 1.2 m).
		const double GuardProbes[4][2] = { { 9.0, 0.0 }, { -9.0, 0.0 }, { 0.0, 7.0 }, { 0.0, -7.0 } };
		for (int32 p = 0; p < 4; ++p)
		{
			const planet::Vec3d PlanePtM = MicroSite.dir * (R + MicroSite.heightM + Patch.floorRelM)
				+ MicroSite.east * GuardProbes[p][0] + MicroSite.north * GuardProbes[p][1];
			const double FloorPlaneH = planet::length(PlanePtM) - R;
			const double ActualH = KharisTerrain.heightAt(planet::normalized(PlanePtM));
			const double MarginAboveGuard = ActualH - (FloorPlaneH - 0.18);
			WorstViolationM = FMath::Max(WorstViolationM, MarginAboveGuard);
			if (MarginAboveGuard > 0.005)
			{
				bAllInsideBelowGuard = false;
			}
		}
		TestTrue(FString::Printf(TEXT("PerFootprintMicroGrade interior cut-guard enforces terrain <= FloorZ - 0.18 m (worst delta %.4f m)"),
			WorstViolationM), bAllInsideBelowGuard);

		const double AfterOutsideEastH = KharisTerrain.heightAt(OutsideEastDir);
		const double AfterOutsideNorthH = KharisTerrain.heightAt(OutsideNorthDir);
		TestTrue(TEXT("Natural terrain 25 m east outside footprint is 100% untouched"),
			FMath::IsNearlyEqual(AfterOutsideEastH, BaselineOutsideEastH, 1.0e-6));
		TestTrue(TEXT("Natural terrain 25 m north outside footprint is 100% untouched"),
			FMath::IsNearlyEqual(AfterOutsideNorthH, BaselineOutsideNorthH, 1.0e-6));
	}

	// 3. Adaptive ramp/pad support drop & scaling math (ASpaceSite::ComputeAdaptiveSupportDrop).
	{
		const ASpaceSite::FAdaptiveSupportDropResult NoGap = ASpaceSite::ComputeAdaptiveSupportDrop(0.0, -0.20, 64.0);
		TestFalse(TEXT("Sub-threshold gap (0.20 m <= 0.25 m) does not spawn support pylon"), NoGap.bNeedsSupport);

		const ASpaceSite::FAdaptiveSupportDropResult MidGap = ASpaceSite::ComputeAdaptiveSupportDrop(0.0, -1.20, 64.0);
		TestTrue(TEXT("Moderate drop (1.20 m > 0.25 m) spawns support pylon without cross-bracing"),
			MidGap.bNeedsSupport && !MidGap.bAddCrossBracing);
		TestTrue(TEXT("Moderate drop ScaleZ matches (DropM + 1.5) / 64.0 and anchors at DeckZ + 0.15 m"),
			FMath::IsNearlyEqual(MidGap.ScaleZ, (1.20 + 1.50) / 64.0, 1.0e-5)
			&& FMath::IsNearlyEqual(MidGap.AnchorTopLocalZM, 0.15, 1.0e-5));

		const ASpaceSite::FAdaptiveSupportDropResult DeepGap = ASpaceSite::ComputeAdaptiveSupportDrop(2.0, -3.50, 64.0);
		TestTrue(TEXT("Deep drop (5.50 m > 1.80 m) spawns pylon AND cross-bracing + knee braces"),
			DeepGap.bNeedsSupport && DeepGap.bAddCrossBracing);
		TestTrue(TEXT("Deep drop plunges >= 1.50 m below terrain with exact ScaleZ"),
			FMath::IsNearlyEqual(DeepGap.PlungeDepthM, 7.00, 1.0e-5)
			&& FMath::IsNearlyEqual(DeepGap.ScaleZ, 7.00 / 64.0, 1.0e-5)
			&& FMath::IsNearlyEqual(DeepGap.AnchorTopLocalZM, 2.15, 1.0e-5));
	}

	// 4. Kharis flagship site JSONs cleanly produce PerFootprintMicroGrade SitePadPatch arrays.
	for (const TCHAR* SiteId : { TEXT("kharis_loc_06"), TEXT("kharis_loc_11"), TEXT("kharis_loc_15") })
	{
		TArray<planet::TerrainModel::SitePadPatch> ExtractedPatches;
		double OuterR = 0.0;
		const bool bBuilt = ASpaceSite::BuildMicroGradePatchesFromReport(SiteId, ExtractedPatches, OuterR, 14.0);
		TestTrue(FString::Printf(TEXT("%s extracts non-empty SitePadPatch array (%d patches, R=%.1f m)"),
			SiteId, ExtractedPatches.Num(), OuterR),
			bBuilt && !ExtractedPatches.IsEmpty() && std::isfinite(OuterR) && OuterR > 20.0);
	}

	// 5. ESiteGradeMode::TerracedCityField: in-place upgrade of a LegacyFlatDisc pancake into a
	//    multi-elevation terraced heightfield with bilinear sampling, spherical curvature compensation,
	//    flat landing-pad plateau + interior cut-guard, and 100% untouched outer planetary terrain!
	{
		planet::TerrainParams ArdenParams = planet::makeEarthlikeParams(640000.0, 42u);
		ArdenParams.rivers = false;
		ArdenParams.enableLidarStamps = false;
		planet::TerrainModel ArdenTerrain(ArdenParams);
		const double R = ArdenParams.radiusM;

		const planet::Vec3d CityDir = planet::normalized(planet::Vec3d(0.42, 0.61, 0.67));
		const planet::Vec3d Pole = FMath::Abs(CityDir.z) < 0.999 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
		const planet::Vec3d BasisEast = planet::normalized(planet::cross(Pole, CityDir));
		const planet::Vec3d BasisNorth = planet::cross(CityDir, BasisEast);

		// Record raw natural terrain well outside the city footprint (d = 1200 m).
		const double CenterRawH = ArdenTerrain.heightAt(CityDir);
		const planet::Vec3d FarOutsideDir = planet::normalized(CityDir * (R + CenterRawH) + BasisEast * 1200.0);
		const double BaselineFarH = ArdenTerrain.heightAt(FarOutsideDir);

		// First register a LegacyFlatDisc (matching SpaceGameMode startup), then upgrade it in-place.
		const double LegacyAnchorH = ArdenTerrain.addSite(CityDir, 450.0, 300.0).heightM;
		TestEqual(TEXT("Initial legacy site count == 1"), static_cast<int32>(ArdenTerrain.sites().size()), 1);

		planet::TerrainModel::SiteTerraceField Terrace;
		Terrace.gridW = 21;
		Terrace.gridH = 21;
		Terrace.gridResM = 40.0;
		Terrace.originEastM = -400.0;
		Terrace.originNorthM = -400.0;
		Terrace.innerRadiusM = 360.0;
		Terrace.blendM = 200.0;
		Terrace.datumZM = 0.0;
		Terrace.heightsM.resize(static_cast<size_t>(Terrace.gridW * Terrace.gridH), 0.0f);
		for (int32 rowN = 0; rowN < Terrace.gridH; ++rowN)
		{
			const double NorthM = Terrace.originNorthM + static_cast<double>(rowN) * Terrace.gridResM;
			for (int32 colE = 0; colE < Terrace.gridW; ++colE)
			{
				const double EastM = Terrace.originEastM + static_cast<double>(colE) * Terrace.gridResM;
				// Smooth gentle amphitheater rise: 0 m at south-west up to +16 m at north-east (<= 4% grade).
				const double H = 8.0 + 0.015 * NorthM + 0.005 * EastM;
				Terrace.heightsM[static_cast<size_t>(rowN * Terrace.gridW + colE)] = static_cast<float>(H);
			}
		}

		planet::TerrainModel::SitePadPatch PadPatch;
		PadPatch.centerEastM = -80.0;
		PadPatch.centerNorthM = 60.0;
		PadPatch.halfX = 20.0;
		PadPatch.halfY = 20.0;
		PadPatch.cosYaw = 1.0;
		PadPatch.sinYaw = 0.0;
		PadPatch.floorRelM = 6.0;
		PadPatch.blendM = 18.0;
		PadPatch.bInteriorCutGuard = true;

		const planet::TerrainModel::Site& TerracedSite = ArdenTerrain.addTerracedCitySite(
			CityDir, BasisNorth, Terrace, { PadPatch });
		TestEqual(TEXT("In-place upgrade preserves single site entry (no duplicate pancake)"),
			static_cast<int32>(ArdenTerrain.sites().size()), 1);
		TestEqual(TEXT("Upgraded city site mode is TerracedCityField"),
			static_cast<uint8>(TerracedSite.gradeMode), static_cast<uint8>(planet::ESiteGradeMode::TerracedCityField));
		TestTrue(TEXT("In-place upgrade preserves original actor anchor heightM"),
			FMath::IsNearlyEqual(TerracedSite.heightM, LegacyAnchorH, 1.0e-6));

		auto SampleLocalRelH = [&](const double EastM, const double NorthM) -> double
		{
			const planet::Vec3d PlanePtM = TerracedSite.dir * (R + TerracedSite.heightM)
				+ TerracedSite.east * EastM + TerracedSite.north * NorthM;
			const double CurvPlaneH = planet::length(PlanePtM) - R;
			return ArdenTerrain.heightAt(planet::normalized(PlanePtM)) - CurvPlaneH;
		};

		// Verify asymmetric multi-elevation span across the terraced city (south-west low vs north-east high).
		const double LowRelH = SampleLocalRelH(-200.0, -240.0);
		const double MidRelH = SampleLocalRelH(100.0, 20.0);
		const double HighRelH = SampleLocalRelH(200.0, 240.0);
		const double ExpectedLow = 8.0 + 0.015 * (-240.0) + 0.005 * (-200.0);
		const double ExpectedMid = 8.0 + 0.015 * (20.0) + 0.005 * (100.0);
		const double ExpectedHigh = 8.0 + 0.015 * (240.0) + 0.005 * (200.0);
		TestTrue(FString::Printf(TEXT("TerracedCityField low district height matches grid (%.3f vs %.3f)"), LowRelH, ExpectedLow),
			FMath::Abs(LowRelH - ExpectedLow) < 0.05);
		TestTrue(FString::Printf(TEXT("TerracedCityField mid district height matches grid (%.3f vs %.3f)"), MidRelH, ExpectedMid),
			FMath::Abs(MidRelH - ExpectedMid) < 0.05);
		TestTrue(FString::Printf(TEXT("TerracedCityField high district height matches grid (%.3f vs %.3f)"), HighRelH, ExpectedHigh),
			FMath::Abs(HighRelH - ExpectedHigh) < 0.05);
		TestTrue(FString::Printf(TEXT("TerracedCityField multi-elevation span %.2f m >= 8.0 m"), HighRelH - LowRelH),
			(HighRelH - LowRelH) >= 8.0);

		// Verify landing pad plateau stays dead flat (<= 0.05 m tilt) and cut-guarded <= floorRelM - 0.18 m.
		double PadMinH = 1.0e9;
		double PadMaxH = -1.0e9;
		const double PadOffsets[5][2] = { { 0.0, 0.0 }, { -18.0, -18.0 }, { 18.0, -18.0 }, { 18.0, 18.0 }, { -18.0, 18.0 } };
		for (int32 p = 0; p < 5; ++p)
		{
			const double HPad = SampleLocalRelH(PadPatch.centerEastM + PadOffsets[p][0], PadPatch.centerNorthM + PadOffsets[p][1]);
			PadMinH = FMath::Min(PadMinH, HPad);
			PadMaxH = FMath::Max(PadMaxH, HPad);
		}
		TestTrue(FString::Printf(TEXT("TerracedCityField landing pad tilt %.4f m <= 0.05 m"), PadMaxH - PadMinH),
			(PadMaxH - PadMinH) <= 0.05);
		TestTrue(FString::Printf(TEXT("TerracedCityField landing pad cut-guard %.3f m <= %.3f m"), PadMaxH, PadPatch.floorRelM - 0.175),
			PadMaxH <= PadPatch.floorRelM - 0.175);

		// Verify natural terrain 1200 m outside city center is 100% untouched.
		const double AfterFarH = ArdenTerrain.heightAt(FarOutsideDir);
		TestTrue(TEXT("Natural terrain 1200 m outside TerracedCityField is 100% untouched"),
			FMath::IsNearlyEqual(AfterFarH, BaselineFarH, 1.0e-6));
	}

	// 6. Both flagship cities (Port Meridian & Mos Karran) emit valid multi-elevation "terrace_field" metadata.
	for (const TCHAR* CityId : { TEXT("meridian_v2"), TEXT("mos_karran_v2") })
	{
		planet::TerrainModel::SiteTerraceField CityField;
		TArray<planet::TerrainModel::SitePadPatch> CityPads;
		const bool bParsed = ASpaceSite::BuildTerraceFieldFromReport(CityId, CityField, CityPads);
		double MinGridH = 1.0e9;
		double MaxGridH = -1.0e9;
		bool bAllFinite = true;
		for (const float HVal : CityField.heightsM)
		{
			if (!std::isfinite(HVal))
			{
				bAllFinite = false;
				break;
			}
			MinGridH = FMath::Min(MinGridH, static_cast<double>(HVal));
			MaxGridH = FMath::Max(MaxGridH, static_cast<double>(HVal));
		}
		const double SpanM = MaxGridH - MinGridH;
		TestTrue(FString::Printf(TEXT("%s parses TerracedCityField (%dx%d @ %.0f m, %d pads, span=%.1f m >= 8.0 m)"),
			CityId, CityField.gridW, CityField.gridH, CityField.gridResM, CityPads.Num(), SpanM),
			bParsed && bAllFinite && CityField.gridW >= 20 && CityField.gridH >= 20
			&& !CityPads.IsEmpty() && SpanM >= 8.0);
	}

	return true;
}

#endif
