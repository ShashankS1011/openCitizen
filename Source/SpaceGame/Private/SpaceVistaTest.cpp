// Multi-biome landscape vista showcase, run by `python3 Tools/ue.py vista [world]`:
// deterministically searches the target sphere (default Arden; also kharis, vesper, pelagos,
// cinder, hale, moon) for 6 genuinely diverse landmark vistas, sets low golden-hour lighting
// per shot, waits for terrain + trees + ground cover to settle, hides the HUD for clean frames,
// and logs terrain stats & frame times for each capture.

#include "SpaceGameMode.h"

#if WITH_EDITOR
#include "AssetCompilingManager.h"
#include "TextureCompiler.h"
#endif
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/StaticMeshActor.h"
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
#include "PlanetBiomeRuntime.h"
#include "PlanetNoise.h"
#include "PlanetPreview.h"
#include "PlanetScatter.h"
#include "PlanetTerrain.h"
#include "PlanetUnreal.h"
#include "RHI.h"
#if WITH_EDITOR
#include "ShaderCompiler.h"
#endif
#include "SpaceCharacter.h"
#include "SpaceShip.h"
#include "SpaceSky.h"
#include "UnrealClient.h"

DEFINE_LOG_CATEGORY_STATIC(LogSpaceVista, Display, All);

namespace SpaceVistaDetail
{
	struct FVistaShot
	{
		FString Name;
		FString Summary;
		planet::Vec3d CamDir{0.0, 0.0, 1.0};
		planet::Vec3d LookFlat{1.0, 0.0, 0.0};
		double CamAboveGroundM = 2.2;
		double PitchDeg = 2.0;
		float FovDeg = 60.f;
		double SunElevDeg = 17.0;
		double SunAzimuthOffsetDeg = 40.0;
		bool bShowShip = false;
		bool bFound = false;
		double GroundHeightM = 0.0;
		double LocalSlopeDeg = 0.0;
		double ForestCover = 0.0;
		double PeakRelHeightM = 0.0;
	};

	struct FVistaRunState
	{
		bool bInitialized = false;
		bool bFastMode = false;
		bool bTier2CloseupMode = false;
		bool bMegascansBiomesMode = false;
		bool bMegascansStudioMode = false;
		bool bBatchMultiWorld = false;
		TArray<FString> WorldQueue;
		int32 WorldIdx = 0;
		TWeakObjectPtr<APlanetActor> TargetBody;
		FString WorldLabel;
		TArray<FVistaShot> Plan;
		int32 CurrentIdx = 0;
		int32 SubPhase = 0; // 0=Setup, 1=Settling, 2=Saving, 3=Tier2PassFlush
		int32 Tier2SubPass = 0; // 0=off, 1=on, 2=mask
		int32 Tier2WaitFrames = 0;
		double SubClock = 0.0;
		double ShotStartTime = 0.0;
		double QuietClock = 0.0;
		double FrameSum = 0.0;
		double FrameWorst = 0.0;
		double GameSum = 0.0;
		double RenderSum = 0.0;
		double GpuSum = 0.0;
		int32 FrameCount = 0;
		FString PendingPath;
		bool bLoggedTimeoutWarn = false;
		TArray<TWeakObjectPtr<AStaticMeshActor>> StudioActors;
	};

	FVistaRunState GVista;

	void BuildTangentFrame(const planet::Vec3d& UpDir, planet::Vec3d& OutEast, planet::Vec3d& OutNorth)
	{
		const planet::Vec3d Pole = FMath::Abs(UpDir.z) < 0.99 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0);
		OutEast = planet::normalized(planet::cross(Pole, UpDir));
		OutNorth = planet::cross(UpDir, OutEast);
	}

	planet::Vec3d StepAlong(const planet::Vec3d& OriginDir, const planet::Vec3d& TangentUnit, const double DistM, const double RadiusM)
	{
		const double Arc = DistM / RadiusM;
		return planet::normalized(OriginDir * FMath::Cos(Arc) + TangentUnit * FMath::Sin(Arc));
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

	double SurfaceFloorM(const APlanetActor* Body, const planet::TerrainSample& Sample)
	{
		const bool bWater = Body->Visual().bHasWater && !Body->IsBare();
		if (!bWater)
		{
			return Sample.heightM;
		}
		return Sample.underWater() ? Sample.waterHeightM : FMath::Max(Sample.heightM, 0.0);
	}

	// Verifies a surface camera perch is directly sunlit (local slope faces the sun and no nearby
	// ridge casts a dark shadow over the foreground under the shot's grazing sun angle).
	bool IsSunlitPerch(const planet::TerrainModel& Terrain, const planet::Vec3d& UpDir,
		const planet::Vec3d& LookFlat, const double HereH, const double SunElevDeg, const double SunAzOffsetDeg)
	{
		const double RadiusM = Terrain.radiusM();
		const planet::Vec3d RightDir = planet::normalized(planet::cross(LookFlat, UpDir));
		const double AzRad = FMath::DegreesToRadians(SunAzOffsetDeg);
		const double ElRad = FMath::DegreesToRadians(SunElevDeg);
		const planet::Vec3d SunHoriz = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightDir * FMath::Sin(AzRad));
		const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpDir * FMath::Sin(ElRad));

		planet::Vec3d East, North;
		BuildTangentFrame(UpDir, East, North);
		const double StepM = 4.0;
		const double dE = (Terrain.heightAt(StepAlong(UpDir, East, StepM, RadiusM))
			- Terrain.heightAt(StepAlong(UpDir, East * -1.0, StepM, RadiusM))) / (2.0 * StepM);
		const double dN = (Terrain.heightAt(StepAlong(UpDir, North, StepM, RadiusM))
			- Terrain.heightAt(StepAlong(UpDir, North * -1.0, StepM, RadiusM))) / (2.0 * StepM);
		const planet::Vec3d SurfNormal = planet::normalized(UpDir - East * dE - North * dN);
		if (planet::dot(SurfNormal, ToSun) < 0.16)
		{
			return false;
		}

		const double ClearTan = FMath::Tan(FMath::DegreesToRadians(FMath::Max(3.0, SunElevDeg - 2.5)));
		static const double ShadowCheckDists[] = {60.0, 160.0, 340.0};
		for (const double CheckDistM : ShadowCheckDists)
		{
			const double SunTerrainH = Terrain.heightAt(StepAlong(UpDir, SunHoriz, CheckDistM, RadiusM));
			if (SunTerrainH - HereH > CheckDistM * ClearTan)
			{
				return false;
			}
		}
		return true;
	}

	// Shot 1 (Living): Nyx-I hero vista — lush rolling meadow valley looking across soft mist
	// toward a continuous sweeping multi-peak rocky mountain range silhouetted against golden sky & clouds.
	FVistaShot FindValleyMountainsShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("1_valley_mountains");
		Out.CamAboveGroundM = 2.6;
		Out.PitchDeg = 5.0;
		Out.FovDeg = 58.f;
		Out.SunElevDeg = 15.5;
		Out.SunAzimuthOffsetDeg = 74.0;
		Out.bShowShip = true;

		const double RadiusM = Terrain.radiusM();
		const EPlanetArchetype Arch = Body->Visual().Archetype;
		const double MinTempC = Arch == EPlanetArchetype::Alpine ? -14.0 : 2.0;
		const double MaxValleyH = Arch == EPlanetArchetype::Alpine ? 950.0 : 520.0;
		const double MinValleyH = Arch == EPlanetArchetype::Ocean ? 6.0 : 25.0;
		const double MinSideHGate = Arch == EPlanetArchetype::Ocean ? 60.0 : 185.0;
		const double MinSideElevGate = Arch == EPlanetArchetype::Ocean ? 1.8 : 4.5;

		auto ProbeHorizonRay = [&Terrain, RadiusM](const planet::Vec3d& OriginDir, const planet::Vec3d& RayWay,
			const double BaseH, const double* Dists, const int32 DistCount, const double MaxAllowedElevDeg,
			double& OutMaxElevDeg, double& OutBestRelH, double& OutBestSlope) -> bool
		{
			OutMaxElevDeg = -90.0;
			OutBestRelH = -1.0e9;
			OutBestSlope = 0.0;
			for (int32 ProbeIdx = 0; ProbeIdx < DistCount; ++ProbeIdx)
			{
				const double RayDistM = Dists[ProbeIdx];
				const planet::Vec3d RayDir = StepAlong(OriginDir, RayWay, RayDistM, RadiusM);
				const double RayRelH = Terrain.heightAt(RayDir) - BaseH;
				const double RayElevDeg = FMath::RadiansToDegrees(FMath::Atan2(RayRelH, RayDistM));
				if (RayElevDeg > MaxAllowedElevDeg)
				{
					return false;
				}
				if (RayElevDeg > OutMaxElevDeg)
				{
					OutMaxElevDeg = RayElevDeg;
					OutBestRelH = RayRelH;
					OutBestSlope = FMath::Max(Terrain.slopeDegAt(RayDir, 35.0), Terrain.slopeDegAt(RayDir, 12.0));
				}
			}
			return true;
		};

		uint64 Rng = 0x51A7A101ull + Terrain.params().seed * 131ull;
		double BestScore = -1.0e12;
		constexpr int32 Samples = 28000;
		static const double CenterDists[] = {1000.0, 1600.0, 2200.0, 3000.0, 3800.0, 4600.0, 5600.0};
		static const double RangeDists[] = {1800.0, 2400.0, 3100.0, 3800.0, 4500.0};
		static const double MidAzDists[] = {2000.0, 2900.0, 3800.0, 4600.0};
		constexpr double Cos26 = 0.8987940462991670;
		constexpr double Sin26 = 0.4383711467890774;
		constexpr double Cos13 = 0.9743700647852352;
		constexpr double Sin13 = 0.2249510543438650;

		for (int32 TryIdx = 0; TryIdx < Samples; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.68);
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const planet::TerrainSample At = Terrain.sampleAt(Dir);
			if (At.underWater() || At.heightM < MinValleyH || At.heightM > MaxValleyH)
			{
				continue;
			}
			const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
			if (LocalSlope > 9.0)
			{
				continue;
			}
			const planet::Climate Clim = Terrain.climateAt(Dir, At.heightM);
			if (Clim.temperatureC < MinTempC)
			{
				continue;
			}
			// Keep Earthlike valley floors lush emerald green (not dry semi-arid sand).
			if (Arch == EPlanetArchetype::Earthlike && Clim.moisture < 0.48)
			{
				continue;
			}
			const double Forest = planet::forestCoverAt(Terrain, Dir, At, LocalSlope);
			if (Forest > 0.08)
			{
				continue;
			}

			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);

				// Keep sweeping valley foreground (150 m .. 650 m) open, low, and lush so grass & valley mist read clearly.
				const planet::Vec3d Mid1 = StepAlong(Dir, Way, 180.0, RadiusM);
				const planet::Vec3d Mid2 = StepAlong(Dir, Way, 420.0, RadiusM);
				const planet::Vec3d Mid3 = StepAlong(Dir, Way, 640.0, RadiusM);
				const double MidH1 = Terrain.heightAt(Mid1);
				const double MidH2 = Terrain.heightAt(Mid2);
				const double MidH3 = Terrain.heightAt(Mid3);
				if (MidH1 > At.heightM + 18.0 || MidH2 > At.heightM + 55.0 || MidH3 > At.heightM + 95.0)
				{
					continue;
				}
				const planet::TerrainSample Mid1Sample = Terrain.sampleAt(Mid1);
				if (Mid1Sample.underWater() || planet::forestCoverAt(Terrain, Mid1, Mid1Sample, Terrain.slopeDegAt(Mid1, 8.0)) > 0.20)
				{
					continue;
				}

				// Probe CENTER (0 deg), LEFT (-26 deg), RIGHT (+26 deg) across 1.8..4.5 km so a continuous
				// sweeping multi-peak alpine range spans the ENTIRE valley horizon (no single boxy peak ending flat).
				double CenterMaxElevDeg = -90.0;
				double CenterPeakRelH = -1.0e9;
				double CenterPeakSlope = 0.0;
				if (!ProbeHorizonRay(Dir, Way, At.heightM, CenterDists, UE_ARRAY_COUNT(CenterDists), 22.5,
						CenterMaxElevDeg, CenterPeakRelH, CenterPeakSlope))
				{
					continue;
				}
				if (CenterMaxElevDeg < 8.5 || CenterPeakRelH < 260.0)
				{
					continue;
				}

				const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));
				const planet::Vec3d LeftWay = planet::normalized(Way * Cos26 - SideVec * Sin26);
				const planet::Vec3d RightWay = planet::normalized(Way * Cos26 + SideVec * Sin26);
				double LeftMaxElevDeg = -90.0, LeftPeakRelH = -1.0e9, LeftPeakSlope = 0.0;
				double RightMaxElevDeg = -90.0, RightPeakRelH = -1.0e9, RightPeakSlope = 0.0;
				if (!ProbeHorizonRay(Dir, LeftWay, At.heightM, RangeDists, UE_ARRAY_COUNT(RangeDists), 25.0,
						LeftMaxElevDeg, LeftPeakRelH, LeftPeakSlope)
					|| !ProbeHorizonRay(Dir, RightWay, At.heightM, RangeDists, UE_ARRAY_COUNT(RangeDists), 25.0,
						RightMaxElevDeg, RightPeakRelH, RightPeakSlope))
				{
					continue;
				}
				const double MinSideRelH = FMath::Min(LeftPeakRelH, RightPeakRelH);
				const double MinSideElevDeg = FMath::Min(LeftMaxElevDeg, RightMaxElevDeg);
				if (MinSideRelH < MinSideHGate || MinSideElevDeg < MinSideElevGate)
				{
					continue;
				}

				// Probe intermediate -13 deg and +13 deg rays to measure authentic peaks & saddles along the range.
				const planet::Vec3d MidLeftWay = planet::normalized(Way * Cos13 - SideVec * Sin13);
				const planet::Vec3d MidRightWay = planet::normalized(Way * Cos13 + SideVec * Sin13);
				double MidLeftElevDeg = -90.0, MidLeftRelH = -1.0e9, MidLeftSlope = 0.0;
				double MidRightElevDeg = -90.0, MidRightRelH = -1.0e9, MidRightSlope = 0.0;
				if (!ProbeHorizonRay(Dir, MidLeftWay, At.heightM, MidAzDists, UE_ARRAY_COUNT(MidAzDists), 24.0,
						MidLeftElevDeg, MidLeftRelH, MidLeftSlope)
					|| !ProbeHorizonRay(Dir, MidRightWay, At.heightM, MidAzDists, UE_ARRAY_COUNT(MidAzDists), 24.0,
						MidRightElevDeg, MidRightRelH, MidRightSlope))
				{
					continue;
				}
				const double MinSpanRelH = FMath::Min3(LeftPeakRelH, CenterPeakRelH, RightPeakRelH);
				const double MinSpanElevDeg = FMath::Min3(LeftMaxElevDeg, CenterMaxElevDeg, RightMaxElevDeg);
				const double MaxSpanRelH = FMath::Max3(LeftPeakRelH, CenterPeakRelH, RightPeakRelH);
				const double AvgRangeSlope = (LeftPeakSlope + MidLeftSlope + CenterPeakSlope + MidRightSlope + RightPeakSlope) * 0.2;
				const double ProfileVariation = FMath::Abs(LeftPeakRelH - MidLeftRelH) + FMath::Abs(MidLeftRelH - CenterPeakRelH)
					+ FMath::Abs(CenterPeakRelH - MidRightRelH) + FMath::Abs(MidRightRelH - RightPeakRelH);
				const double BalanceRatio = MinSpanRelH / FMath::Max(MaxSpanRelH, 1.0);
				const double BalanceFit = 1.0 - FMath::Clamp(FMath::Abs(BalanceRatio - 0.62) / 0.45, 0.0, 1.0);
				(void)MidLeftElevDeg;
				(void)MidRightElevDeg;

				// Score continuous sweeping multi-peak alpine ranges spanning Left/Center/Right with rugged facets.
				const double SkylineFit = 1.0 - FMath::Clamp(FMath::Abs(CenterMaxElevDeg - 15.0) / 8.0, 0.0, 1.0);
				double Score = SkylineFit * 600.0
					+ FMath::Clamp(MinSpanRelH, 0.0, 1000.0) * 0.95
					+ FMath::Clamp(MinSpanElevDeg, 0.0, 14.0) * 48.0
					+ FMath::Clamp(CenterPeakRelH, 0.0, 1500.0) * 0.35
					+ FMath::Clamp(AvgRangeSlope, 0.0, 56.0) * 14.0
					+ FMath::Clamp(CenterPeakSlope, 0.0, 56.0) * 8.0
					+ FMath::Clamp(ProfileVariation, 0.0, 1300.0) * 0.48
					+ BalanceFit * 340.0
					- LocalSlope * 24.0 - Forest * 420.0;
				if (MinSpanRelH >= 280.0 && MinSpanElevDeg >= 6.5 && AvgRangeSlope >= 24.0)
				{
					Score += 850.0;
				}
				if (CenterPeakSlope >= 26.0 && CenterMaxElevDeg >= 11.0 && CenterMaxElevDeg <= 20.5)
				{
					Score += 320.0;
				}
				if (Arch == EPlanetArchetype::Earthlike)
				{
					Score += FMath::Clamp(Clim.moisture, 0.0, 0.78) * 180.0;
				}
				else if (Arch == EPlanetArchetype::Alpine)
				{
					// Reward snow-capped glaciated summits towering above snow-blanketed winter valleys.
					const planet::Climate PeakClim = Terrain.climateAt(StepAlong(Dir, Way, 2800.0, RadiusM), At.heightM + CenterPeakRelH);
					if (PeakClim.temperatureC < -4.0)
					{
						Score += 420.0;
					}
					if (Clim.temperatureC <= 0.5)
					{
						Score += 240.0;
					}
				}

				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = At.heightM;
					Out.LocalSlopeDeg = LocalSlope;
					Out.ForestCover = Forest;
					Out.PeakRelHeightM = CenterPeakRelH;
					Out.Summary = FString::Printf(
						TEXT("valley->range (L+%.0fm / C+%.0fm / R+%.0fm, %.1f deg skyline, avg %.0f deg slope)"),
						LeftPeakRelH, CenterPeakRelH, RightPeakRelH, CenterMaxElevDeg, AvgRangeSlope);
				}
			}
		}
		return Out;
	}

	// Shot 2 (Living): Dramatic treeline edge (open meadow transitioning sharply into dense woodland + hills behind).
	FVistaShot FindForestEdgeShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("2_forest_meadow_edge");
		Out.CamAboveGroundM = 5.5;
		Out.PitchDeg = 3.5;
		Out.FovDeg = 60.f;
		Out.SunElevDeg = 18.0;
		Out.SunAzimuthOffsetDeg = 52.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x51A7A202ull + Terrain.params().seed * 257ull;
		double BestScore = -1.0e12;
		for (int32 TryIdx = 0; TryIdx < 16000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.65);
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const planet::TerrainSample At = Terrain.sampleAt(Dir);
			if (At.underWater() || At.heightM < 15.0 || At.heightM > 700.0)
			{
				continue;
			}
			const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
			if (LocalSlope > 12.0)
			{
				continue;
			}
			const double NearForest = planet::forestCoverAt(Terrain, Dir, At, LocalSlope);
			if (NearForest > 0.10)
			{
				continue;
			}

			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);

				// Keep immediate foreground (25m and 45m) completely open meadow so camera isn't buried in foliage.
				const planet::Vec3d FgDir = StepAlong(Dir, Way, 25.0, RadiusM);
				const planet::Vec3d FgDir2 = StepAlong(Dir, Way, 45.0, RadiusM);
				const planet::TerrainSample FgAt = Terrain.sampleAt(FgDir);
				const planet::TerrainSample FgAt2 = Terrain.sampleAt(FgDir2);
				if (FgAt.underWater() || FgAt2.underWater()
					|| planet::forestCoverAt(Terrain, FgDir, FgAt, Terrain.slopeDegAt(FgDir, 8.0)) > 0.08
					|| planet::forestCoverAt(Terrain, FgDir2, FgAt2, Terrain.slopeDegAt(FgDir2, 8.0)) > 0.10)
				{
					continue;
				}

				const planet::Vec3d WoodDir1 = StepAlong(Dir, Way, 95.0, RadiusM);
				const planet::Vec3d WoodDir2 = StepAlong(Dir, Way, 150.0, RadiusM);
				const planet::TerrainSample W1 = Terrain.sampleAt(WoodDir1);
				const planet::TerrainSample W2 = Terrain.sampleAt(WoodDir2);
				if (W1.underWater() || W2.underWater())
				{
					continue;
				}
				const double F1 = planet::forestCoverAt(Terrain, WoodDir1, W1, Terrain.slopeDegAt(WoodDir1, 8.0));
				const double F2 = planet::forestCoverAt(Terrain, WoodDir2, W2, Terrain.slopeDegAt(WoodDir2, 8.0));
				const double MaxWood = FMath::Max(F1, F2);
				if (MaxWood < 0.45)
				{
					continue;
				}

				const double BgH = FMath::Max(Terrain.heightAt(StepAlong(Dir, Way, 1400.0, RadiusM)),
					Terrain.heightAt(StepAlong(Dir, Way, 2400.0, RadiusM)));
				const double RelBg = BgH - At.heightM;

				double Score = MaxWood * 320.0 + FMath::Clamp(RelBg, -50.0, 900.0) * 0.45 - NearForest * 420.0 - LocalSlope * 8.0;
				if (MaxWood >= 0.65 && RelBg >= 100.0)
				{
					Score += 300.0;
				}
				if (Body->Visual().Archetype == EPlanetArchetype::Alpine)
				{
					const planet::Climate ForestClim = Terrain.climateAt(Dir, At.heightM);
					if (ForestClim.temperatureC <= 0.5)
					{
						Score += 220.0;
					}
				}

				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = At.heightM;
					Out.LocalSlopeDeg = LocalSlope;
					Out.ForestCover = NearForest;
					Out.PeakRelHeightM = RelBg;
					Out.Summary = FString::Printf(TEXT("treeline edge (forest %.2f->%.2f, bg +%.0fm)"), NearForest, MaxWood, RelBg);
				}
			}
		}
		(void)Body;
		return Out;
	}

	// Shot 3 (Living): Scenic lush alpine/forest lake basin, camera 25 m back on mossy open shore
	// looking across glistening water toward wooded shores & dramatic rising mountain peaks.
	FVistaShot FindLakeBasinShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("3_lake_basin");
		Out.CamAboveGroundM = 8.5;
		Out.PitchDeg = -3.0;
		Out.FovDeg = 62.f;
		// Brighter raking side-light so the alpine lake basin and surrounding peaks are warmly illuminated.
		Out.SunElevDeg = 24.0;
		Out.SunAzimuthOffsetDeg = 58.0;

		const double RadiusM = Terrain.radiusM();
		const EPlanetArchetype Arch = Body->Visual().Archetype;
		const bool bLushLakeWorld = Arch == EPlanetArchetype::Earthlike || Arch == EPlanetArchetype::Alpine;
		const double MinLakeTempC = Arch == EPlanetArchetype::Alpine ? -10.0 : 4.0;
		uint64 Rng = 0x51A7A303ull + Terrain.params().seed * 389ull;
		double BestScore = -1.0e12;
		const bool bHasHydro = Terrain.hydrology().isBuilt();

		auto SampleDryBasinPoint = [&Terrain](const planet::Vec3d& ProbeDir, double& OutForest, double& OutAridity) -> bool
		{
			const planet::TerrainSample ProbeAt = Terrain.sampleAt(ProbeDir);
			if (ProbeAt.underWater())
			{
				return false;
			}
			const double ProbeSlope = Terrain.slopeDegAt(ProbeDir, 8.0);
			OutForest = planet::forestCoverAt(Terrain, ProbeDir, ProbeAt, ProbeSlope);
			OutAridity = Terrain.biomeAt(ProbeDir, ProbeAt.heightM, ProbeSlope, ProbeAt.mountain).aridity;
			return true;
		};

		// Pass 0 on Earthlike & Alpine strictly seeks lush, moist, forested mountain lakes;
		// Pass 1 relaxes gates only if no lush alpine lake exists on this world.
		const int32 MaxPasses = bLushLakeWorld ? 2 : 1;
		for (int32 Pass = 0; Pass < MaxPasses && !Out.bFound; ++Pass)
		{
			const bool bRequireLush = bLushLakeWorld && Pass == 0;
			const int32 LakeSamples = Pass == 0 ? (bHasHydro ? 600000 : 32000) : (bHasHydro ? 200000 : 24000);
			for (int32 TryIdx = 0; TryIdx < LakeSamples; ++TryIdx)
			{
				const planet::Vec3d WaterDir = RandomSphereDir(Rng, 0.72);
				// O(1) hydrology pre-filter lets us scan 600,000 sphere points in ~10 ms to find every alpine lake basin!
				if (bHasHydro && Terrain.hydrology().lakeWaterAt(WaterDir) <= 2.0)
				{
					continue;
				}
				const planet::TerrainSample WaterAt = Terrain.sampleAt(WaterDir);
				if (!WaterAt.underWater() || WaterAt.waterHeightM <= 2.0)
				{
					continue;
				}
				const planet::Climate LakeClim = Terrain.climateAt(WaterDir, WaterAt.waterHeightM);
				if (bRequireLush && (LakeClim.moisture < 0.42 || LakeClim.temperatureC < MinLakeTempC))
				{
					continue;
				}

				// Measure width of this inland water body so we strongly prefer broad lakes over narrow streams.
				planet::Vec3d East, North;
				BuildTangentFrame(WaterDir, East, North);
				int32 WetChecks = 0;
				for (int32 WetIdx = 0; WetIdx < 8; ++WetIdx)
				{
					const double WetAng = WetIdx * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d Probe = StepAlong(WaterDir, North * FMath::Cos(WetAng) + East * FMath::Sin(WetAng), 45.0, RadiusM);
					const planet::TerrainSample ProbeAt = Terrain.sampleAt(Probe);
					if (ProbeAt.underWater() && ProbeAt.waterHeightM > 2.0)
					{
						++WetChecks;
					}
				}
				if (WetChecks < 3)
				{
					continue;
				}

				// Walk outward to find a clean dry shore 25 m back from water's edge.
				for (int32 ShoreK = 0; ShoreK < 8; ++ShoreK)
				{
					const double ShoreAng = ShoreK * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d OutDir = North * FMath::Cos(ShoreAng) + East * FMath::Sin(ShoreAng);
					double EdgeM = -1.0;
					for (double DistM = 20.0; DistM <= 960.0; DistM += 20.0)
					{
						const planet::Vec3d TestDir = StepAlong(WaterDir, OutDir, DistM, RadiusM);
						const planet::TerrainSample TestAt = Terrain.sampleAt(TestDir);
						if (!TestAt.underWater())
						{
							EdgeM = DistM;
							break;
						}
					}
					if (EdgeM < 0.0)
					{
						continue;
					}
					const planet::Vec3d ShoreDir = StepAlong(WaterDir, OutDir, EdgeM + 25.0, RadiusM);
					if (Terrain.siteAt(ShoreDir) > 0.05)
					{
						continue;
					}
					const planet::TerrainSample ShoreAt = Terrain.sampleAt(ShoreDir);
					const double AboveWater = planet::heightAboveWaterM(ShoreAt);
					if (ShoreAt.underWater() || AboveWater < 0.8 || AboveWater > 30.0)
					{
						continue;
					}
					const double ShoreSlope = Terrain.slopeDegAt(ShoreDir, 6.0);
					const double ShoreForest = planet::forestCoverAt(Terrain, ShoreDir, ShoreAt, ShoreSlope);
					if (ShoreSlope > 18.0 || ShoreForest > 0.20)
					{
						continue;
					}
					const planet::BiomeSample ShoreBiome = Terrain.biomeAt(ShoreDir, ShoreAt.heightM, ShoreSlope, ShoreAt.mountain);
					if (bRequireLush && ShoreBiome.aridity > 0.48)
					{
						continue;
					}

					const planet::Vec3d LookAcross = planet::normalized(WaterDir - ShoreDir * planet::dot(WaterDir, ShoreDir));
					const planet::Vec3d SideAcross = planet::normalized(planet::cross(ShoreDir, LookAcross));

					// Keep immediate foreground (16 m, 38 m, and lens edges) completely open so mossy cobble
					// shoreline and alpine water are never blocked by close tree trunks or cliff walls.
					const planet::Vec3d Fg1 = StepAlong(ShoreDir, LookAcross, 16.0, RadiusM);
					const planet::Vec3d Fg2 = StepAlong(ShoreDir, LookAcross, 38.0, RadiusM);
					const planet::Vec3d Fg1Left = StepAlong(Fg1, SideAcross * -1.0, 4.5, RadiusM);
					const planet::Vec3d Fg1Right = StepAlong(Fg1, SideAcross, 4.5, RadiusM);
					const planet::TerrainSample Fg1At = Terrain.sampleAt(Fg1);
					const planet::TerrainSample Fg2At = Terrain.sampleAt(Fg2);
					const planet::TerrainSample Fg1LeftAt = Terrain.sampleAt(Fg1Left);
					const planet::TerrainSample Fg1RightAt = Terrain.sampleAt(Fg1Right);
					if ((!Fg1At.underWater() && (Fg1At.heightM > ShoreAt.heightM + 3.5
							|| planet::forestCoverAt(Terrain, Fg1, Fg1At, Terrain.slopeDegAt(Fg1, 6.0)) > 0.12))
						|| (!Fg2At.underWater() && (Fg2At.heightM > ShoreAt.heightM + 5.0
							|| planet::forestCoverAt(Terrain, Fg2, Fg2At, Terrain.slopeDegAt(Fg2, 6.0)) > 0.16))
						|| (!Fg1LeftAt.underWater() && planet::forestCoverAt(Terrain, Fg1Left, Fg1LeftAt, Terrain.slopeDegAt(Fg1Left, 6.0)) > 0.14)
						|| (!Fg1RightAt.underWater() && planet::forestCoverAt(Terrain, Fg1Right, Fg1RightAt, Terrain.slopeDegAt(Fg1Right, 6.0)) > 0.14))
					{
						continue;
					}

					// Probe dramatic rising mountain peaks behind the lake across 900 m .. 3,200 m.
					static const double BgDists[] = {900.0, 1500.0, 2200.0, 3200.0};
					double FarBgH = -1.0e9;
					double FarBgSlope = 0.0;
					double MaxBgElevDeg = -90.0;
					for (const double BgDistM : BgDists)
					{
						const planet::Vec3d BgDir = StepAlong(WaterDir, LookAcross, BgDistM, RadiusM);
						const double BgH = Terrain.heightAt(BgDir);
						const double BgRel = BgH - WaterAt.waterHeightM;
						const double BgElev = FMath::RadiansToDegrees(FMath::Atan2(BgRel, BgDistM));
						MaxBgElevDeg = FMath::Max(MaxBgElevDeg, BgElev);
						if (BgH > FarBgH)
						{
							FarBgH = BgH;
							FarBgSlope = FMath::Max(Terrain.slopeDegAt(BgDir, 30.0), Terrain.slopeDegAt(BgDir, 12.0));
						}
					}
					const double RelBg = FarBgH - WaterAt.waterHeightM;
					const double MinRelBgGate = bRequireLush ? 150.0 : 35.0;
					const double MaxElevGate = bRequireLush ? 30.0 : 34.0;
					if (RelBg < MinRelBgGate || MaxBgElevDeg > MaxElevGate)
					{
						continue;
					}

					// Sample lush forest & emerald meadows surrounding the lake at 90 m and 220 m
					// along the flanking shores and far bank (framing the lake instead of bare steppe).
					const planet::Vec3d LeftFlankWay = planet::normalized(LookAcross * 0.72 - SideAcross * 0.69);
					const planet::Vec3d RightFlankWay = planet::normalized(LookAcross * 0.72 + SideAcross * 0.69);
					const planet::Vec3d LeftFarWay = planet::normalized(LookAcross * 0.90 - SideAcross * 0.44);
					const planet::Vec3d RightFarWay = planet::normalized(LookAcross * 0.90 + SideAcross * 0.44);
					const planet::Vec3d BasinProbes[] = {
						StepAlong(ShoreDir, LeftFlankWay, 90.0, RadiusM),
						StepAlong(ShoreDir, RightFlankWay, 90.0, RadiusM),
						StepAlong(ShoreDir, LeftFlankWay, 220.0, RadiusM),
						StepAlong(ShoreDir, RightFlankWay, 220.0, RadiusM),
						StepAlong(WaterDir, LookAcross, 90.0, RadiusM),
						StepAlong(WaterDir, LookAcross, 220.0, RadiusM),
						StepAlong(WaterDir, LeftFarWay, 220.0, RadiusM),
						StepAlong(WaterDir, RightFarWay, 220.0, RadiusM),
						StepAlong(WaterDir, LookAcross, 360.0, RadiusM),
					};
					double ForestSum = 0.0;
					double MaxBasinForest = 0.0;
					double AriditySum = ShoreBiome.aridity;
					int32 DryProbes = 0;
					for (const planet::Vec3d& BasinProbeDir : BasinProbes)
					{
						double ProbeForest = 0.0;
						double ProbeAridity = 0.0;
						if (SampleDryBasinPoint(BasinProbeDir, ProbeForest, ProbeAridity))
						{
							ForestSum += ProbeForest;
							MaxBasinForest = FMath::Max(MaxBasinForest, ProbeForest);
							AriditySum += ProbeAridity;
							++DryProbes;
						}
					}
					const double AvgBasinForest = DryProbes > 0 ? (ForestSum / static_cast<double>(DryProbes)) : 0.0;
					const double AvgBasinAridity = AriditySum / static_cast<double>(DryProbes + 1);
					const double MinMaxForestGate = Arch == EPlanetArchetype::Alpine ? 0.14 : 0.30;
					const double MinAvgForestGate = Arch == EPlanetArchetype::Alpine ? 0.05 : 0.14;
					if (bRequireLush && (MaxBasinForest < MinMaxForestGate || AvgBasinForest < MinAvgForestGate))
					{
						continue;
					}

					double Score = WetChecks * 140.0
						+ FMath::Clamp(RelBg, 0.0, 900.0) * (bLushLakeWorld ? 1.15 : 0.50)
						+ FMath::Clamp(FarBgSlope, 0.0, 52.0) * (bLushLakeWorld ? 8.5 : 2.0)
						- ShoreForest * 240.0
						- ShoreSlope * 4.0;
					if (WaterAt.riverDistanceM > 15.0)
					{
						Score += 300.0; // genuine inland basin lake
					}
					if (bLushLakeWorld)
					{
						Score += FMath::Clamp(LakeClim.moisture, 0.0, 0.85) * 340.0
							+ AvgBasinForest * 620.0
							+ MaxBasinForest * 280.0
							+ (1.0 - FMath::Clamp(AvgBasinAridity, 0.0, 1.0)) * 280.0;
						if (Arch == EPlanetArchetype::Alpine && LakeClim.temperatureC <= 1.0)
						{
							Score += 260.0; // crisp cold glacial lake framed by snowy conifers & peaks
						}
						if (LakeClim.moisture >= 0.42 && AvgBasinForest >= 0.22 && MaxBasinForest >= 0.42 && AvgBasinAridity < 0.38)
						{
							Score += 600.0; // lush wooded shores & emerald meadows framing the lake
						}
						if (RelBg >= 250.0 && FarBgSlope >= 20.0)
						{
							Score += 320.0; // dramatic sculpted mountain backdrop behind the lake
						}
					}
					if (Score > BestScore)
					{
						BestScore = Score;
						Out.CamDir = ShoreDir;
						Out.LookFlat = LookAcross;
						Out.bFound = true;
						Out.GroundHeightM = ShoreAt.heightM;
						Out.LocalSlopeDeg = ShoreSlope;
						Out.ForestCover = ShoreForest;
						Out.PeakRelHeightM = RelBg;
						Out.Summary = FString::Printf(
							TEXT("alpine forest lake (water %.0fm, width %d/8, moist %.2f, woods %.2f/%.2f, peaks +%.0fm)"),
							WaterAt.waterHeightM, WetChecks, LakeClim.moisture, AvgBasinForest, MaxBasinForest, RelBg);
					}
				}
			}
		}

		// Graceful fallback for ocean-archipelago worlds without inland lakes: sheltered lagoon cove.
		if (!Out.bFound && Body->Visual().bHasWater)
		{
			for (int32 TryIdx = 0; TryIdx < 12000; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.65);
				if (Terrain.siteAt(Dir) > 0.05)
				{
					continue;
				}
				const planet::TerrainSample At = Terrain.sampleAt(Dir);
				if (At.underWater() || At.heightM < 2.0 || At.heightM > 14.0)
				{
					continue;
				}
				planet::Vec3d East, North;
				BuildTangentFrame(Dir, East, North);
				for (int32 K = 0; K < 8; ++K)
				{
					const double Ang = K * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
					if (Terrain.heightAt(StepAlong(Dir, Way, 60.0, RadiusM)) < -1.0
						&& Terrain.heightAt(StepAlong(Dir, Way, 350.0, RadiusM)) < -2.0
						&& Terrain.heightAt(StepAlong(Dir, Way, 1500.0, RadiusM)) > 40.0)
					{
						Out.CamDir = Dir;
						Out.LookFlat = Way;
						Out.bFound = true;
						Out.GroundHeightM = At.heightM;
						Out.LocalSlopeDeg = Terrain.slopeDegAt(Dir, 6.0);
						Out.ForestCover = planet::forestCoverAt(Terrain, Dir, At, Out.LocalSlopeDeg);
						Out.Summary = TEXT("sheltered lagoon bay");
						return Out;
					}
				}
			}
		}
		return Out;
	}

	// Shot 4 (Living): Wide sweeping forest river (32-90 m wide) viewed from an open low grassy bank
	// with a completely unobstructed sightline down a curving channel lined by lush woodland on the far bank.
	FVistaShot FindRiverValleyShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("4_river_valley");
		Out.CamAboveGroundM = 6.0;
		Out.PitchDeg = -4.5;
		Out.FovDeg = 62.f;
		Out.SunElevDeg = 16.0;
		Out.SunAzimuthOffsetDeg = 58.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x51A7A404ull + Terrain.params().seed * 521ull;
		double BestScore = -1.0e12;

		// Pass 0 strictly requires a genuine wide lowland river (halfWidth >= 16 m, i.e. 32..90 m wide);
		// Pass 1 relaxes to halfWidth >= 10 m only if no wider river exists on this world.
		for (int32 Pass = 0; Pass < 2 && !Out.bFound; ++Pass)
		{
			const double MinHalfWidthM = Pass == 0 ? 16.0 : 10.0;
			const int32 PassSamples = Pass == 0 ? 96000 : 48000;
			for (int32 TryIdx = 0; TryIdx < PassSamples; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.68);
				const planet::RiverSample Rv = Terrain.hydrology().riverAt(Dir);
				if (!Rv.found || Rv.halfWidthM < MinHalfWidthM || Rv.waterHeightM < 1.5 || Rv.distanceM > 180.0)
				{
					continue;
				}
				if (Terrain.riverPresenceAt(Dir) < 0.85 || Terrain.siteAt(Dir) > 0.05)
				{
					continue;
				}

				// Snap from the river corridor directly onto the wide river centerline.
				planet::Vec3d CenterDir = Dir;
				planet::RiverSample CenterRv = Rv;
				if (CenterRv.distanceM > CenterRv.halfWidthM * 0.45)
				{
					planet::Vec3d SnapEast, SnapNorth;
					BuildTangentFrame(Dir, SnapEast, SnapNorth);
					double BestSnapDist = CenterRv.distanceM;
					for (int32 SnapK = 0; SnapK < 12; ++SnapK)
					{
						const double SnapAng = SnapK * (UE_DOUBLE_PI / 6.0);
						const planet::Vec3d SnapWay = SnapNorth * FMath::Cos(SnapAng) + SnapEast * FMath::Sin(SnapAng);
						const planet::Vec3d SnapCand = StepAlong(Dir, SnapWay, Rv.distanceM, RadiusM);
						const planet::RiverSample SnapRv = Terrain.hydrology().riverAt(SnapCand);
						if (SnapRv.found && SnapRv.distanceM < BestSnapDist)
						{
							BestSnapDist = SnapRv.distanceM;
							CenterDir = SnapCand;
							CenterRv = SnapRv;
						}
					}
				}
				if (!CenterRv.found || CenterRv.halfWidthM < MinHalfWidthM || CenterRv.distanceM > CenterRv.halfWidthM * 0.65)
				{
					continue;
				}
				const planet::TerrainSample CenterAt = Terrain.sampleAt(CenterDir);
				if (!CenterAt.underWater() || CenterAt.waterHeightM < 1.5 || Terrain.siteAt(CenterDir) > 0.05)
				{
					continue;
				}

				// Trace downstream tangent along the wide channel at 180 m, then continue to 380 m to measure sweeping bend.
				planet::Vec3d East, North;
				BuildTangentFrame(CenterDir, East, North);
				planet::Vec3d DownDir = North;
				double BestRingDist = 1.0e9;
				planet::RiverSample BestP180Rv;
				for (int32 RingK = 0; RingK < 16; ++RingK)
				{
					const double RingAng = RingK * (UE_DOUBLE_PI / 8.0);
					const planet::Vec3d RingWay = North * FMath::Cos(RingAng) + East * FMath::Sin(RingAng);
					const planet::Vec3d RingProbe = StepAlong(CenterDir, RingWay, 180.0, RadiusM);
					const planet::RiverSample RingRv = Terrain.hydrology().riverAt(RingProbe);
					if (RingRv.found && RingRv.distanceM < BestRingDist && RingRv.waterHeightM <= CenterRv.waterHeightM + 0.6)
					{
						BestRingDist = RingRv.distanceM;
						DownDir = RingWay;
						BestP180Rv = RingRv;
					}
				}
				if (!BestP180Rv.found || BestRingDist > BestP180Rv.halfWidthM + 14.0 || BestP180Rv.halfWidthM < MinHalfWidthM * 0.85)
				{
					continue;
				}

				const planet::Vec3d P180 = StepAlong(CenterDir, DownDir, 180.0, RadiusM);
				const planet::Vec3d Down180 = planet::normalized(DownDir - P180 * planet::dot(DownDir, P180));
				const planet::Vec3d Side180 = planet::normalized(planet::cross(P180, Down180));
				planet::Vec3d Seg2Dir = Down180;
				double BestSeg2Dist = 1.0e9;
				planet::Vec3d P380 = StepAlong(P180, Down180, 200.0, RadiusM);
				for (int32 SegK = -5; SegK <= 5; ++SegK)
				{
					const double SegRad = FMath::DegreesToRadians(static_cast<double>(SegK) * 10.0);
					const planet::Vec3d SegWay = planet::normalized(Down180 * FMath::Cos(SegRad) + Side180 * FMath::Sin(SegRad));
					const planet::Vec3d SegProbe = StepAlong(P180, SegWay, 200.0, RadiusM);
					const planet::RiverSample SegRv = Terrain.hydrology().riverAt(SegProbe);
					if (SegRv.found && SegRv.distanceM < BestSeg2Dist && SegRv.waterHeightM <= BestP180Rv.waterHeightM + 0.6)
					{
						BestSeg2Dist = SegRv.distanceM;
						Seg2Dir = SegWay;
						P380 = SegProbe;
					}
				}
				if (BestSeg2Dist > BestP180Rv.halfWidthM + 18.0 || !Terrain.sampleAt(P380).underWater())
				{
					continue;
				}
				const double BendDeg = FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(planet::dot(Down180, Seg2Dir), -1.0, 1.0)));

				// Place camera hovering cleanly over the wide river's open near edge (zero bank trees blocking lens),
				// looking diagonally down the sweeping bend framed by lush forest on both banks.
				const planet::Vec3d Side = planet::normalized(planet::cross(CenterDir, DownDir));
				static const double WaterOffsets[] = {-5.0, 2.5};
				for (int32 SideSign = -1; SideSign <= 1; SideSign += 2)
				{
					for (const double WaterOffM : WaterOffsets)
					{
						const double BankDistM = FMath::Max(2.0, CenterRv.halfWidthM + WaterOffM);
						const planet::Vec3d BankDir = StepAlong(CenterDir, Side * static_cast<double>(SideSign), BankDistM, RadiusM);
						if (Terrain.siteAt(BankDir) > 0.05)
						{
							continue;
						}
						const planet::TerrainSample BankAt = Terrain.sampleAt(BankDir);
						const double AboveWater = BankAt.underWater() ? 0.0 : planet::heightAboveWaterM(BankAt);
						if (AboveWater > 6.5)
						{
							continue;
						}
						const double BankSlope = Terrain.slopeDegAt(BankDir, 6.0);
						const double BankForest = BankAt.underWater() ? 0.0 : planet::forestCoverAt(Terrain, BankDir, BankAt, BankSlope);
						if (BankSlope > 18.0 || BankForest > 0.08)
						{
							continue;
						}

						// Aim gently across and down the sweeping wide river toward the curve.
						const planet::Vec3d LookTarget = planet::normalized(P180 * 0.62 + P380 * 0.38);
						const planet::Vec3d CandidateLook = planet::normalized(LookTarget - BankDir * planet::dot(LookTarget, BankDir));

						// Strictly keep Fg1 (14 m) and Fg2 (32 m) along LookFlat clear of blocking trees or banks!
						const planet::Vec3d Fg1 = StepAlong(BankDir, CandidateLook, 14.0, RadiusM);
						const planet::Vec3d Fg2 = StepAlong(BankDir, CandidateLook, 32.0, RadiusM);
						const planet::Vec3d Fg3 = StepAlong(BankDir, CandidateLook, 58.0, RadiusM);
						const planet::TerrainSample Fg1At = Terrain.sampleAt(Fg1);
						const planet::TerrainSample Fg2At = Terrain.sampleAt(Fg2);
						const planet::TerrainSample Fg3At = Terrain.sampleAt(Fg3);
						const double RefFloorM = SurfaceFloorM(Body, BankAt);
						if (!Fg1At.underWater() && (Fg1At.heightM > RefFloorM + 2.0
								|| planet::forestCoverAt(Terrain, Fg1, Fg1At, Terrain.slopeDegAt(Fg1, 6.0)) > 0.05))
						{
							continue;
						}
						if (!Fg2At.underWater() && (Fg2At.heightM > RefFloorM + 3.0
								|| planet::forestCoverAt(Terrain, Fg2, Fg2At, Terrain.slopeDegAt(Fg2, 6.0)) > 0.06))
						{
							continue;
						}
						if (!Fg3At.underWater() && (Fg3At.heightM > RefFloorM + 4.0
								|| planet::forestCoverAt(Terrain, Fg3, Fg3At, Terrain.slopeDegAt(Fg3, 6.0)) > 0.10))
						{
							continue;
						}
						// Also ensure side-of-lens tree trunks 12 m ahead don't obscure the edges of the frame.
						const planet::Vec3d LookSide = planet::normalized(planet::cross(BankDir, CandidateLook));
						const planet::Vec3d FgLeft = StepAlong(Fg1, LookSide * -1.0, 6.0, RadiusM);
						const planet::Vec3d FgRight = StepAlong(Fg1, LookSide, 6.0, RadiusM);
						const planet::TerrainSample FgLeftAt = Terrain.sampleAt(FgLeft);
						const planet::TerrainSample FgRightAt = Terrain.sampleAt(FgRight);
						if ((!FgLeftAt.underWater() && planet::forestCoverAt(Terrain, FgLeft, FgLeftAt, Terrain.slopeDegAt(FgLeft, 6.0)) > 0.10)
							|| (!FgRightAt.underWater() && planet::forestCoverAt(Terrain, FgRight, FgRightAt, Terrain.slopeDegAt(FgRight, 6.0)) > 0.10))
						{
							continue;
						}

						// Measure lush forest lining BOTH banks downstream so the river winds through rich woodland.
						const planet::Vec3d FarMid1 = StepAlong(CenterDir, DownDir, 110.0, RadiusM);
						const planet::Vec3d FarBank1 = StepAlong(FarMid1, Side * static_cast<double>(-SideSign), CenterRv.halfWidthM + 28.0, RadiusM);
						const planet::Vec3d FarBank2 = StepAlong(P180, Side180 * static_cast<double>(-SideSign), BestP180Rv.halfWidthM + 34.0, RadiusM);
						const planet::Vec3d NearBank1 = StepAlong(FarMid1, Side * static_cast<double>(SideSign), CenterRv.halfWidthM + 26.0, RadiusM);
						const planet::TerrainSample FarBank1At = Terrain.sampleAt(FarBank1);
						const planet::TerrainSample FarBank2At = Terrain.sampleAt(FarBank2);
						const planet::TerrainSample NearBank1At = Terrain.sampleAt(NearBank1);
						const double FarForest1 = FarBank1At.underWater() ? 0.0
							: planet::forestCoverAt(Terrain, FarBank1, FarBank1At, Terrain.slopeDegAt(FarBank1, 8.0));
						const double FarForest2 = FarBank2At.underWater() ? 0.0
							: planet::forestCoverAt(Terrain, FarBank2, FarBank2At, Terrain.slopeDegAt(FarBank2, 8.0));
						const double NearForest1 = NearBank1At.underWater() ? 0.0
							: planet::forestCoverAt(Terrain, NearBank1, NearBank1At, Terrain.slopeDegAt(NearBank1, 8.0));
						const double FarForest = 0.40 * FarForest1 + 0.40 * FarForest2 + 0.20 * NearForest1;
						const planet::Climate BankClim = Terrain.climateAt(BankDir, RefFloorM);
						if (Pass == 0 && (FarForest < 0.48 || BankClim.moisture < 0.50))
						{
							continue;
						}

						const double BgPeakH = FMath::Max(Terrain.heightAt(StepAlong(BankDir, CandidateLook, 1500.0, RadiusM)),
							Terrain.heightAt(StepAlong(BankDir, CandidateLook, 2800.0, RadiusM)));
						const double BgRelH = BgPeakH - BankAt.heightM;
						if (FMath::RadiansToDegrees(FMath::Atan2(BgRelH, 1800.0)) > 21.0)
						{
							continue;
						}

						const double BendFit = 1.0 - FMath::Clamp(FMath::Abs(BendDeg - 22.0) / 22.0, 0.0, 1.0);
						const double OpenWaterBonus = (Fg2At.underWater() || Fg3At.underWater()) ? 240.0 : 0.0;
						const double BendBonus = (BendDeg >= 9.0 && BendDeg <= 44.0) ? 260.0 : 0.0;
						const double ForestBonus = FarForest >= 0.32 ? 220.0 : 0.0;
						const double Score = FMath::Clamp(CenterRv.halfWidthM, 0.0, 45.0) * 34.0
							+ BendFit * 420.0 + BendBonus + OpenWaterBonus + ForestBonus
							+ FarForest * 480.0
							+ FMath::Clamp(BgRelH, 0.0, 650.0) * 0.42
							- BankForest * 650.0 - BankSlope * 8.0 - FMath::Abs(AboveWater - 2.2) * 14.0;
						if (Score > BestScore)
						{
							BestScore = Score;
							Out.CamDir = BankDir;
							Out.LookFlat = CandidateLook;
							Out.bFound = true;
							Out.GroundHeightM = BankAt.heightM;
							Out.LocalSlopeDeg = BankSlope;
							Out.ForestCover = BankForest;
							Out.PeakRelHeightM = CenterRv.halfWidthM * 2.0;
							Out.Summary = FString::Printf(
								TEXT("wide forest river (width %.0fm, bend %.0f deg, far forest %.2f, water %.0fm)"),
								CenterRv.halfWidthM * 2.0, BendDeg, FarForest, CenterRv.waterHeightM);
						}
					}
				}
			}
		}

		// Graceful fallback for island/archipelago worlds without wide rivers: any coastal stream or valley pass.
		if (!Out.bFound)
		{
			for (int32 TryIdx = 0; TryIdx < 12000; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.68);
				if (Terrain.siteAt(Dir) > 0.05)
				{
					continue;
				}
				const planet::TerrainSample At = Terrain.sampleAt(Dir);
				if (At.underWater() || At.heightM < 6.0)
				{
					continue;
				}
				if (At.riverDistanceM < 45.0 || TryIdx > 9000)
				{
					planet::Vec3d East, North;
					BuildTangentFrame(Dir, East, North);
					Out.CamDir = Dir;
					Out.LookFlat = North;
					Out.bFound = true;
					Out.GroundHeightM = At.heightM;
					Out.LocalSlopeDeg = Terrain.slopeDegAt(Dir, 8.0);
					Out.ForestCover = planet::forestCoverAt(Terrain, Dir, At, Out.LocalSlopeDeg);
					Out.Summary = At.riverDistanceM < 45.0
						? FString::Printf(TEXT("coastal stream valley (dist %.0fm, H=%.0fm)"), At.riverDistanceM, At.heightM)
						: FString::Printf(TEXT("upland valley overlook (H=%.0fm)"), At.heightM);
					break;
				}
			}
		}
		(void)Body;
		return Out;
	}

	// Shot 5 (Living): Dramatic coastline — curving sandy beach cove shore-to-grass transition
	// framing a tall, steep rocky coastal cliff headland rising straight out of the sea.
	FVistaShot FindCoastCliffsShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("5_coast_cliffs");
		Out.CamAboveGroundM = 6.5;
		Out.PitchDeg = -1.5;
		Out.FovDeg = 62.f;
		Out.SunElevDeg = 22.0;
		Out.SunAzimuthOffsetDeg = -64.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x51A7A505ull + Terrain.params().seed * 647ull;
		double BestScore = -1.0e12;

		// Pass 0 requires a tall rocky coastal headland (>= 40 m, >= 28 deg slope) rising out of the sea
		// beside a gentle sandy beach cove (1.5..12 m, slope <= 14 deg); Passes 1-2 relax cleanly if needed.
		for (int32 Pass = 0; Pass < 3 && !Out.bFound; ++Pass)
		{
			const double MinCliffH = Pass == 0 ? 40.0 : (Pass == 1 ? 26.0 : 14.0);
			const double MinCliffSlope = Pass == 0 ? 28.0 : (Pass == 1 ? 20.0 : 12.0);
			const double MinCoveH = 1.2;
			const double MaxCoveH = Pass == 0 ? 12.0 : 20.0;
			const double MaxCoveSlope = Pass == 0 ? 14.0 : 20.0;
			const double MinCliffElev = Pass == 0 ? 5.0 : 2.5;
			const int32 PassSamples = Pass == 0 ? 64000 : 36000;

			for (int32 TryIdx = 0; TryIdx < PassSamples; ++TryIdx)
			{
				const planet::Vec3d RawDir = RandomSphereDir(Rng, 0.72);
				const double RawH = Terrain.heightAt(RawDir);
				if (RawH <= 0.5 || RawH > 140.0)
				{
					continue;
				}
				// Snap coastal land hits directly onto the shoreline by stepping toward nearby ocean!
				planet::Vec3d RawEast, RawNorth;
				BuildTangentFrame(RawDir, RawEast, RawNorth);
				planet::Vec3d Dir = RawDir;
				bool bSnappedShore = (RawH >= MinCoveH && RawH <= MaxCoveH);
				if (!bSnappedShore)
				{
					for (int32 K = 0; K < 8 && !bSnappedShore; ++K)
					{
						const double Ang = K * (UE_DOUBLE_PI * 0.25);
						const planet::Vec3d TryWay = RawNorth * FMath::Cos(Ang) + RawEast * FMath::Sin(Ang);
						if (Terrain.heightAt(StepAlong(RawDir, TryWay, 650.0, RadiusM)) < -1.0)
						{
							double LoM = 0.0;
							double HiM = 650.0;
							for (int32 Iter = 0; Iter < 8; ++Iter)
							{
								const double MidM = 0.5 * (LoM + HiM);
								if (Terrain.heightAt(StepAlong(RawDir, TryWay, MidM, RadiusM)) > 3.5)
								{
									LoM = MidM;
								}
								else
								{
									HiM = MidM;
								}
							}
							Dir = StepAlong(RawDir, TryWay, LoM, RadiusM);
							bSnappedShore = true;
						}
					}
				}
				if (!bSnappedShore || Terrain.siteAt(Dir) > 0.05)
				{
					continue;
				}
				const planet::TerrainSample At = Terrain.sampleAt(Dir);
				if (At.underWater() || At.heightM < MinCoveH || At.heightM > MaxCoveH)
				{
					continue;
				}
				const double LocalSlope = Terrain.slopeDegAt(Dir, 6.0);
				if (LocalSlope > MaxCoveSlope)
				{
					continue;
				}
				const double Forest = planet::forestCoverAt(Terrain, Dir, At, LocalSlope);
				if (Forest > 0.14)
				{
					continue;
				}

				planet::Vec3d East, North;
				BuildTangentFrame(Dir, East, North);
				for (int32 K = 0; K < 8; ++K)
				{
					const double Ang = K * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d SeaWay = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
					const double NearSeaH = Terrain.heightAt(StepAlong(Dir, SeaWay, 120.0, RadiusM));
					const double FarSeaH = Terrain.heightAt(StepAlong(Dir, SeaWay, 380.0, RadiusM));
					if (NearSeaH >= -0.20 || FarSeaH >= -2.0)
					{
						continue;
					}

					// Check gentle grass-backed sandy cove apron just landward of camera.
					const planet::Vec3d LandProbe1 = StepAlong(Dir, SeaWay * -1.0, 48.0, RadiusM);
					const double Land1H = Terrain.heightAt(LandProbe1);
					const double Land1Slope = Terrain.slopeDegAt(LandProbe1, 8.0);
					const bool bLandGrassOk = Land1H >= 3.0 && Land1H <= 35.0 && Land1Slope <= 22.0;

					const planet::Vec3d AlongCoast = planet::normalized(planet::cross(Dir, SeaWay));
					for (int32 DirSign = -1; DirSign <= 1; DirSign += 2)
					{
						const planet::Vec3d CoastWay = AlongCoast * static_cast<double>(DirSign);
						const planet::Vec3d CliffRayA = CoastWay;
						const planet::Vec3d CliffRayB = planet::normalized(CoastWay * 0.96 + SeaWay * 0.28);
						const planet::Vec3d CliffRayC = planet::normalized(CoastWay * 0.96 - SeaWay * 0.28);
						const planet::Vec3d SeaRay = planet::normalized(CoastWay * 0.72 + SeaWay * 0.69);

						// Ensure open ocean stays visible on the seaward half of the frame.
						if (Terrain.heightAt(StepAlong(Dir, SeaRay, 220.0, RadiusM)) >= -0.3
							|| Terrain.heightAt(StepAlong(Dir, SeaRay, 480.0, RadiusM)) >= -1.5)
						{
							continue;
						}

						double BestCliffH = 0.0;
						double BestCliffSlope = 0.0;
						double BestCliffDistM = 350.0;
						planet::Vec3d BestCliffDir = Dir;
						bool bPromontoryHit = false;
						static const double ProbeDists[] = {180.0, 280.0, 400.0, 560.0, 760.0};
						for (int32 RayIdx = 0; RayIdx < 3; ++RayIdx)
						{
							const planet::Vec3d ProbeRay = RayIdx == 0 ? CliffRayA : (RayIdx == 1 ? CliffRayB : CliffRayC);
							for (const double ProbeM : ProbeDists)
							{
								const planet::Vec3d CliffProbe = StepAlong(Dir, ProbeRay, ProbeM, RadiusM);
								const double ProbeH = Terrain.heightAt(CliffProbe);
								if (ProbeH < MinCliffH)
								{
									continue;
								}
								const double ProbeSlope = FMath::Max(Terrain.slopeDegAt(CliffProbe, 8.0), Terrain.slopeDegAt(CliffProbe, 18.0));
								if (ProbeSlope < MinCliffSlope)
								{
									continue;
								}
								// Verify sea sits seaward of the headland (probing 220 m along SeaWay or SeaRay).
								const double SeaA = Terrain.heightAt(StepAlong(CliffProbe, SeaWay, 220.0, RadiusM));
								const double SeaB = Terrain.heightAt(StepAlong(CliffProbe, SeaRay, 260.0, RadiusM));
								if (Pass < 2 && SeaA >= -0.2 && SeaB >= -0.2)
								{
									continue;
								}
								if (ProbeH * 0.7 + ProbeSlope * 2.4 > BestCliffH * 0.7 + BestCliffSlope * 2.4)
								{
									BestCliffH = ProbeH;
									BestCliffSlope = ProbeSlope;
									BestCliffDistM = ProbeM;
									BestCliffDir = CliffProbe;
									bPromontoryHit = (RayIdx == 1);
								}
							}
						}
						if (BestCliffH < MinCliffH || BestCliffSlope < MinCliffSlope)
						{
							continue;
						}

						const double CliffElevDeg = FMath::RadiansToDegrees(FMath::Atan2(BestCliffH - At.heightM, BestCliffDistM));
						if (CliffElevDeg < MinCliffElev || CliffElevDeg > 28.0)
						{
							continue;
						}

						// Aim ~14 deg seaward of the cliff headland peak so the towering rocky cliff wall sits on
						// the rule-of-thirds while curving sandy beach fills the foreground & ocean fills the opposite third.
						const planet::Vec3d ToCliff = planet::normalized(BestCliffDir - Dir * planet::dot(BestCliffDir, Dir));
						const planet::Vec3d SeaPerpRaw = SeaWay - ToCliff * planet::dot(SeaWay, ToCliff);
						const double SeaPerpLen = planet::length(SeaPerpRaw);
						if (SeaPerpLen < 0.1)
						{
							continue;
						}
						const planet::Vec3d SeaPerp = SeaPerpRaw * (1.0 / SeaPerpLen);
						const planet::Vec3d CandidateLook = planet::normalized(ToCliff * 0.970 + SeaPerp * 0.242);

						// Keep immediate foreground beach sightline clear of blocking trees or close bluffs.
						const planet::Vec3d Fg1 = StepAlong(Dir, CandidateLook, 22.0, RadiusM);
						const planet::Vec3d Fg2 = StepAlong(Dir, CandidateLook, 52.0, RadiusM);
						const planet::TerrainSample Fg1At = Terrain.sampleAt(Fg1);
						const planet::TerrainSample Fg2At = Terrain.sampleAt(Fg2);
						if ((!Fg1At.underWater() && (Fg1At.heightM > At.heightM + 5.0
								|| planet::forestCoverAt(Terrain, Fg1, Fg1At, Terrain.slopeDegAt(Fg1, 6.0)) > 0.08))
							|| (!Fg2At.underWater() && (Fg2At.heightM > At.heightM + 12.0
								|| planet::forestCoverAt(Terrain, Fg2, Fg2At, Terrain.slopeDegAt(Fg2, 6.0)) > 0.10)))
						{
							continue;
						}

						// Reward visible curving sandy beach sweeping along the foreground toward the headland base.
						const double CoveShoreH = Terrain.heightAt(StepAlong(Dir, CoastWay, 68.0, RadiusM));
						const double BeachSweepBonus = (CoveShoreH >= -1.2 && CoveShoreH <= 8.5) ? 260.0 : 0.0;
						const double ElevFit = 1.0 - FMath::Clamp(FMath::Abs(CliffElevDeg - 14.0) / 11.0, 0.0, 1.0);
						const double Score = FMath::Clamp(BestCliffH, 0.0, 180.0) * 7.5
							+ FMath::Clamp(BestCliffSlope, 0.0, 64.0) * 32.0
							+ ElevFit * 420.0
							+ (bPromontoryHit ? 360.0 : 0.0)
							+ (bLandGrassOk ? 240.0 : 0.0)
							+ BeachSweepBonus
							+ (MaxCoveSlope - LocalSlope) * 16.0
							- FMath::Abs(At.heightM - 4.2) * 18.0
							- Forest * 420.0;
						if (Score > BestScore)
						{
							BestScore = Score;
							Out.CamDir = Dir;
							Out.LookFlat = CandidateLook;
							Out.bFound = true;
							Out.GroundHeightM = At.heightM;
							Out.LocalSlopeDeg = LocalSlope;
							Out.ForestCover = Forest;
							Out.PeakRelHeightM = BestCliffH;
							Out.Summary = FString::Printf(
								TEXT("coast & cliffs (cove %.1fm/%.0f deg, headland %.0fm/%.0f deg @ %.0fm)"),
								At.heightM, LocalSlope, BestCliffH, BestCliffSlope, BestCliffDistM);
						}
					}
				}
			}
		}
		(void)Body;
		return Out;
	}

	// Shot 6 (Dry/bare worlds & fallback): High oblique macro-scale panorama guaranteed to clear the
	// surrounding peaks so sky, clouds, mountain ranges, valleys, forests, lakes, and horizon frame together.
	FVistaShot MakeHighPanoramaShot(const FVistaShot& AnchorShot, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("6_high_panorama");
		const planet::Vec3d BackDir = StepAlong(AnchorShot.CamDir, AnchorShot.LookFlat * -1.0, 2200.0, Terrain.radiusM());
		Out.CamDir = BackDir;
		Out.LookFlat = planet::normalized(AnchorShot.LookFlat - BackDir * planet::dot(AnchorShot.LookFlat, BackDir));
		const double BackH = Terrain.heightAt(Out.CamDir);
		double MaxAheadH = BackH;
		static const double ScanDists[] = {1000.0, 2200.0, 3600.0, 5200.0, 7200.0};
		for (const double DistM : ScanDists)
		{
			MaxAheadH = FMath::Max(MaxAheadH, Terrain.heightAt(StepAlong(Out.CamDir, Out.LookFlat, DistM, Terrain.radiusM())));
		}
		Out.CamAboveGroundM = FMath::Max(1400.0, (MaxAheadH - BackH) + 650.0);
		Out.PitchDeg = -9.5;
		Out.FovDeg = 68.f;
		// Bold cross-raking sun so macro mountain ranges show sunlit faces & deep shadowed couloirs.
		Out.SunElevDeg = 22.0;
		Out.SunAzimuthOffsetDeg = 74.0;
		Out.bFound = AnchorShot.bFound;
		Out.GroundHeightM = BackH;
		Out.LocalSlopeDeg = Terrain.slopeDegAt(Out.CamDir, 30.0);
		Out.ForestCover = AnchorShot.ForestCover;
		Out.PeakRelHeightM = AnchorShot.PeakRelHeightM;
		Out.Summary = FString::Printf(TEXT("%.1f km high oblique panorama"), Out.CamAboveGroundM * 0.001);
		return Out;
	}

	// Shot 6 (Living): High oblique macro panorama looking across a broad green valley & river/lake
	// toward a continuous sweeping multi-peak alpine mountain range (avoiding isolated boxy peaks).
	FVistaShot FindHighPanoramaShot(const APlanetActor* Body, const planet::TerrainModel& Terrain, const FVistaShot& FallbackAnchor)
	{
		FVistaShot Out;
		Out.Name = TEXT("6_high_panorama");
		Out.CamAboveGroundM = 1450.0;
		Out.PitchDeg = -9.5;
		Out.FovDeg = 68.f;
		Out.SunElevDeg = 22.0;
		Out.SunAzimuthOffsetDeg = 74.0;

		const double RadiusM = Terrain.radiusM();
		const EPlanetArchetype Arch = Body->Visual().Archetype;
		const double MinTempC = Arch == EPlanetArchetype::Alpine ? -14.0 : 2.0;
		const double MinSpanHGate = Arch == EPlanetArchetype::Ocean ? 110.0 : 320.0;

		uint64 Rng = 0x51A7A606ull + Terrain.params().seed * 773ull;
		double BestScore = -1.0e12;
		static const double RangeAzDegs[] = {-28.0, -14.0, 0.0, 14.0, 28.0};
		static const double RangeProbeDists[] = {5000.0, 6400.0, 7900.0, 9500.0};
		static const double ValleyProbeDists[] = {2200.0, 3200.0, 4200.0};

		for (int32 TryIdx = 0; TryIdx < 18000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.68);
			const double HereH = Terrain.heightAt(Dir);
			if (HereH < -150.0 || HereH > 900.0)
			{
				continue;
			}

			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));

				// Inspect broad green valley & river/lake below at 2.2..4.2 km ahead.
				double ValleySumH = 0.0;
				double ValleyForestSum = 0.0;
				double ValleyWaterBonus = 0.0;
				bool bValleyTooHigh = false;
				for (const double ValDistM : ValleyProbeDists)
				{
					const planet::Vec3d ValDir = StepAlong(Dir, Way, ValDistM, RadiusM);
					const planet::TerrainSample ValAt = Terrain.sampleAt(ValDir);
					const double EffValH = ValAt.underWater() ? ValAt.waterHeightM : ValAt.heightM;
					if (EffValH > 520.0 || EffValH < -2.0)
					{
						bValleyTooHigh = true;
						break;
					}
					ValleySumH += EffValH;
					if (ValAt.underWater() && ValAt.waterHeightM > 1.0)
					{
						ValleyWaterBonus = FMath::Max(ValleyWaterBonus, 520.0);
					}
					else
					{
						const planet::RiverSample ValRv = Terrain.hydrology().riverAt(ValDir);
						if (ValRv.found && ValRv.halfWidthM >= 12.0 && ValRv.distanceM <= 260.0)
						{
							ValleyWaterBonus = FMath::Max(ValleyWaterBonus, 440.0 + FMath::Clamp(ValRv.halfWidthM, 0.0, 40.0) * 6.0);
						}
						ValleyForestSum += planet::forestCoverAt(Terrain, ValDir, ValAt, Terrain.slopeDegAt(ValDir, 15.0));
					}
				}
				if (bValleyTooHigh)
				{
					continue;
				}
				// Also check left/right flanks of the valley at 3.2 km so it's a broad open basin, not a narrow crack.
				const planet::Vec3d ValLeftDir = StepAlong(Dir, planet::normalized(Way * 0.96 - SideVec * 0.28), 3200.0, RadiusM);
				const planet::Vec3d ValRightDir = StepAlong(Dir, planet::normalized(Way * 0.96 + SideVec * 0.28), 3200.0, RadiusM);
				const planet::TerrainSample ValLeftAt = Terrain.sampleAt(ValLeftDir);
				const planet::TerrainSample ValRightAt = Terrain.sampleAt(ValRightDir);
				const double ValLeftH = ValLeftAt.underWater() ? ValLeftAt.waterHeightM : ValLeftAt.heightM;
				const double ValRightH = ValRightAt.underWater() ? ValRightAt.waterHeightM : ValRightAt.heightM;
				if (ValLeftH > 580.0 || ValRightH > 580.0)
				{
					continue;
				}
				if ((ValLeftAt.underWater() && ValLeftAt.waterHeightM > 1.0) || (ValRightAt.underWater() && ValRightAt.waterHeightM > 1.0))
				{
					ValleyWaterBonus = FMath::Max(ValleyWaterBonus, 460.0);
				}

				const double ValleyAvgH = (ValleySumH + ValLeftH + ValRightH) / 5.0;
				const planet::Climate ValleyClim = Terrain.climateAt(StepAlong(Dir, Way, 3200.0, RadiusM), ValleyAvgH);
				if (ValleyClim.temperatureC < MinTempC)
				{
					continue;
				}

				// Probe sweeping continuous multi-peak alpine range across -28 / -14 / 0 / +14 / +28 deg at 5.0..9.5 km.
				double RangeRelH[5] = {0.0, 0.0, 0.0, 0.0, 0.0};
				double RangeSlope[5] = {0.0, 0.0, 0.0, 0.0, 0.0};
				for (int32 AzIdx = 0; AzIdx < 5; ++AzIdx)
				{
					const double AzRad = FMath::DegreesToRadians(RangeAzDegs[AzIdx]);
					const planet::Vec3d AzWay = planet::normalized(Way * FMath::Cos(AzRad) + SideVec * FMath::Sin(AzRad));
					double BestAzRelH = -1.0e9;
					double BestAzSlope = 0.0;
					for (const double RDistM : RangeProbeDists)
					{
						const planet::Vec3d RDir = StepAlong(Dir, AzWay, RDistM, RadiusM);
						const double RRelH = Terrain.heightAt(RDir) - ValleyAvgH;
						if (RRelH > BestAzRelH)
						{
							BestAzRelH = RRelH;
							BestAzSlope = FMath::Max(Terrain.slopeDegAt(RDir, 40.0), Terrain.slopeDegAt(RDir, 16.0));
						}
					}
					RangeRelH[AzIdx] = BestAzRelH;
					RangeSlope[AzIdx] = BestAzSlope;
				}

				const double MinSpanH = FMath::Min3(RangeRelH[0], RangeRelH[2], RangeRelH[4]);
				const double MaxSpanH = FMath::Max3(RangeRelH[0], RangeRelH[2], RangeRelH[4]);
				if (MinSpanH < MinSpanHGate || RangeRelH[2] < MinSpanHGate + 140.0)
				{
					continue;
				}

				const double AvgSlope = (RangeSlope[0] + RangeSlope[1] + RangeSlope[2] + RangeSlope[3] + RangeSlope[4]) * 0.2;
				const double ProfileVar = FMath::Abs(RangeRelH[0] - RangeRelH[1]) + FMath::Abs(RangeRelH[1] - RangeRelH[2])
					+ FMath::Abs(RangeRelH[2] - RangeRelH[3]) + FMath::Abs(RangeRelH[3] - RangeRelH[4]);
				const double BalanceRatio = MinSpanH / FMath::Max(MaxSpanH, 1.0);
				const double BalanceFit = 1.0 - FMath::Clamp(FMath::Abs(BalanceRatio - 0.62) / 0.45, 0.0, 1.0);
				const double AvgValleyForest = ValleyForestSum / 3.0;
				const double PatchworkBonus = (1.0 - FMath::Clamp(FMath::Abs(AvgValleyForest - 0.35) / 0.35, 0.0, 1.0)) * 240.0;

				const double NearMaxH = FMath::Max(HereH, Terrain.heightAt(StepAlong(Dir, Way, 1100.0, RadiusM)));
				const double TargetCamAbsH = FMath::Max3(ValleyAvgH + 1420.0, HereH + 620.0, NearMaxH + 420.0);
				if (TargetCamAbsH - ValleyAvgH > 2200.0)
				{
					continue;
				}

				const double Score = FMath::Clamp(MinSpanH, 0.0, 1200.0) * 1.15
					+ FMath::Clamp(RangeRelH[2], 0.0, 1600.0) * 0.40
					+ FMath::Clamp(AvgSlope, 0.0, 52.0) * 18.0
					+ FMath::Clamp(ProfileVar, 0.0, 1600.0) * 0.42
					+ BalanceFit * 380.0
					+ ValleyWaterBonus + PatchworkBonus
					+ FMath::Clamp(ValleyClim.moisture, 0.0, 0.85) * 200.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.CamAboveGroundM = TargetCamAbsH - FMath::Max(HereH, 0.0);
					Out.bFound = true;
					Out.GroundHeightM = HereH;
					Out.LocalSlopeDeg = Terrain.slopeDegAt(Dir, 30.0);
					Out.ForestCover = AvgValleyForest;
					Out.PeakRelHeightM = RangeRelH[2];
					Out.Summary = FString::Printf(
						TEXT("%.1f km valley+range panorama (L+%.0fm/C+%.0fm/R+%.0fm, water %.0f)"),
						Out.CamAboveGroundM * 0.001, RangeRelH[0], RangeRelH[2], RangeRelH[4], ValleyWaterBonus);
				}
			}
		}

		if (!Out.bFound)
		{
			return MakeHighPanoramaShot(FallbackAnchor, Terrain);
		}
		return Out;
	}

	// Generic geological landmark finders for dry/bare worlds (Kharis, Cinder, Hale, Pale, Toxic).
	FVistaShot FindDryHeroShot(const APlanetActor* Body, const planet::TerrainModel& Terrain, const TCHAR* Name)
	{
		FVistaShot Out;
		Out.Name = Name;
		Out.CamAboveGroundM = 3.2;
		Out.PitchDeg = 4.0;
		Out.FovDeg = 58.f;
		Out.SunElevDeg = 15.0;
		Out.SunAzimuthOffsetDeg = 42.0;
		Out.bShowShip = true;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0xD41001ull + Terrain.params().seed * 173ull;
		double BestScore = -1.0e12;
		for (int32 TryIdx = 0; TryIdx < 16000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const double HereH = Terrain.heightAt(Dir);
			const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
			if (LocalSlope > 10.0)
			{
				continue;
			}
			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 K = 0; K < 8; ++K)
			{
				const double Ang = K * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);

				// Keep immediate foreground (12 m & 26 m) clear of steep boulder lips or dark blocking walls.
				const planet::Vec3d Fg1 = StepAlong(Dir, Way, 12.0, RadiusM);
				const planet::Vec3d Fg2 = StepAlong(Dir, Way, 26.0, RadiusM);
				const double Fg1H = Terrain.heightAt(Fg1);
				const double Fg2H = Terrain.heightAt(Fg2);
				if (Fg1H > HereH + 2.2 || Fg2H > HereH + 5.5
					|| Terrain.slopeDegAt(Fg1, 4.0) > 18.0 || Terrain.slopeDegAt(Fg2, 4.0) > 22.0)
				{
					continue;
				}
				if (!IsSunlitPerch(Terrain, Dir, Way, HereH, Out.SunElevDeg, Out.SunAzimuthOffsetDeg))
				{
					continue;
				}

				double MaxRel = -1.0e9;
				double MaxSlope = 0.0;
				static const double Dists[] = {700.0, 1400.0, 2400.0, 3300.0};
				for (const double DistM : Dists)
				{
					const planet::Vec3d P = StepAlong(Dir, Way, DistM, RadiusM);
					const double Rel = Terrain.heightAt(P) - HereH;
					if (Rel > MaxRel)
					{
						MaxRel = Rel;
						MaxSlope = Terrain.slopeDegAt(P, 20.0);
					}
				}
				const double Score = MaxRel + MaxSlope * 14.0 - LocalSlope * 16.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = HereH;
					Out.LocalSlopeDeg = LocalSlope;
					Out.PeakRelHeightM = MaxRel;
					Out.Summary = FString::Printf(TEXT("plain->ridge (+%.0fm relief, %.0f deg slope)"), MaxRel, MaxSlope);
				}
			}
		}
		(void)Body;
		return Out;
	}

	FVistaShot FindCanyonOrBasinRimShot(const planet::TerrainModel& Terrain, const TCHAR* Name, const uint64 Salt, const double CamHeightM)
	{
		FVistaShot Out;
		Out.Name = Name;
		Out.CamAboveGroundM = CamHeightM;
		Out.PitchDeg = -11.0;
		Out.FovDeg = 62.f;
		Out.SunElevDeg = 16.0;
		Out.SunAzimuthOffsetDeg = 50.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = Salt + Terrain.params().seed * 293ull;
		double BestScore = -1.0e12;
		for (int32 TryIdx = 0; TryIdx < 16000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const double HereH = Terrain.heightAt(Dir);
			const double LocalSlope = Terrain.slopeDegAt(Dir, 10.0);
			if (LocalSlope > 18.0)
			{
				continue;
			}
			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 K = 0; K < 8; ++K)
			{
				const double Ang = K * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				const double LowH = FMath::Min(Terrain.heightAt(StepAlong(Dir, Way, 320.0, RadiusM)),
					Terrain.heightAt(StepAlong(Dir, Way, 720.0, RadiusM)));
				const double FarWallH = Terrain.heightAt(StepAlong(Dir, Way, 1800.0, RadiusM));
				const double Drop = HereH - LowH;
				const double FarRise = FMath::Max(0.0, FarWallH - LowH);
				const double Score = Drop * 1.4 + FarRise * 0.6 - LocalSlope * 5.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = HereH;
					Out.LocalSlopeDeg = LocalSlope;
					Out.PeakRelHeightM = Drop;
					Out.Summary = FString::Printf(TEXT("rim overlook (drop %.0fm, far wall +%.0fm)"), Drop, FarRise);
				}
			}
		}
		return Out;
	}

	FVistaShot FindLowFeatureShot(const APlanetActor* Body, const planet::TerrainModel& Terrain, const TCHAR* Name, const uint64 Salt, const bool bTargetLava)
	{
		FVistaShot Out;
		Out.Name = Name;
		Out.CamAboveGroundM = 8.0;
		Out.PitchDeg = -5.0;
		Out.FovDeg = 60.f;
		Out.SunElevDeg = 13.0;
		Out.SunAzimuthOffsetDeg = 60.0;

		const double RadiusM = Terrain.radiusM();
		const double LavaH = Body->Visual().LavaLevelM;
		uint64 Rng = Salt + Terrain.params().seed * 419ull;
		double BestScore = -1.0e12;
		for (int32 TryIdx = 0; TryIdx < 16000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const double HereH = Terrain.heightAt(Dir);
			const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			const planet::Vec3d Way = North;
			double Score = 0.0;
			if (bTargetLava)
			{
				const double LowAhead = Terrain.heightAt(StepAlong(Dir, Way, 240.0, RadiusM));
				Score = -FMath::Abs(LowAhead - LavaH) * 2.0 + FMath::Clamp(HereH - LowAhead, 0.0, 80.0) * 1.5 - LocalSlope * 4.0;
			}
			else
			{
				const double RidgeSlope = Terrain.slopeDegAt(StepAlong(Dir, Way, 160.0, RadiusM), 12.0);
				Score = RidgeSlope * 10.0 + FMath::Abs(Terrain.heightAt(StepAlong(Dir, Way, 450.0, RadiusM)) - HereH) - LocalSlope * 3.0;
			}
			if (Score > BestScore)
			{
				BestScore = Score;
				Out.CamDir = Dir;
				Out.LookFlat = Way;
				Out.bFound = true;
				Out.GroundHeightM = HereH;
				Out.LocalSlopeDeg = LocalSlope;
				Out.Summary = bTargetLava ? FString::Printf(TEXT("lava fissure overlook (H=%.0fm)"), HereH)
					: FString::Printf(TEXT("sculpted geological terrain (H=%.0fm, slope %.1f deg)"), HereH, LocalSlope);
			}
		}
		return Out;
	}

	// ============================================================================================
	// Pelagos (Ocean): Tropical tiny-islet archipelagos, turquoise coral reef lagoons,
	// sandy palm beaches, volcanic sea-stack coves, and 300-550 m aerial archipelago panorama.
	// ============================================================================================

	FVistaShot FindPelagosArchipelagoShot(const APlanetActor* Body, const planet::TerrainModel& Terrain,
		const TCHAR* ShotName, const uint64 Salt, const double CamAboveM, const double PitchDeg,
		const double SunElev, const double SunAz, const bool bShip)
	{
		FVistaShot Out;
		Out.Name = ShotName;
		Out.CamAboveGroundM = CamAboveM;
		Out.PitchDeg = PitchDeg;
		Out.FovDeg = 62.f;
		Out.SunElevDeg = SunElev;
		Out.SunAzimuthOffsetDeg = SunAz;
		Out.bShowShip = bShip;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = Salt + Terrain.params().seed * 541ull;
		double BestScore = -1.0e12;

		static const double FanAzDegs[] = {-26.0, -13.0, 0.0, 13.0, 26.0};
		static const double IsletProbeDists[] = {75.0, 130.0, 200.0, 290.0, 400.0, 540.0, 720.0, 950.0, 1250.0};

		for (int32 Pass = 0; Pass < 2 && !Out.bFound; ++Pass)
		{
			const int32 MaxTries = Pass == 0 ? 96000 : 48000;
			const double MaxCamH = Pass == 0 ? 18.0 : 48.0;
			const int32 MinIsletHits = Pass == 0 ? 3 : 1;

			for (int32 TryIdx = 0; TryIdx < MaxTries; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.65);
				const double HereH = Terrain.heightAt(Dir);
				if (HereH < 1.0 || HereH > MaxCamH)
				{
					continue;
				}
				if (Terrain.siteAt(Dir) > 0.05)
				{
					continue;
				}
				const double LocalSlope = Terrain.slopeDegAt(Dir, 6.0);
				if (LocalSlope > (Pass == 0 ? 15.0 : 22.0))
				{
					continue;
				}

				// Prefer standing on a compact tropical islet or coastal point surrounded by shallow turquoise reef water.
				planet::Vec3d East, North;
				BuildTangentFrame(Dir, East, North);
				int32 NearWaterDirs = 0;
				int32 ShallowReefDirs = 0;
				for (int32 RingIdx = 0; RingIdx < 8; ++RingIdx)
				{
					const double RingAng = RingIdx * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d RingWay = North * FMath::Cos(RingAng) + East * FMath::Sin(RingAng);
					const double RingH = Terrain.heightAt(StepAlong(Dir, RingWay, 85.0, RadiusM));
					if (RingH < -0.15)
					{
						++NearWaterDirs;
						if (RingH > -24.0)
						{
							++ShallowReefDirs;
						}
					}
				}
				if (NearWaterDirs < (Pass == 0 ? 3 : 1))
				{
					continue;
				}

				for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
				{
					const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);

					// Ensure open sightline over foreground beach/lagoon (no tall bluff blocking camera).
					const double Fg1H = Terrain.heightAt(StepAlong(Dir, Way, 22.0, RadiusM));
					const double Fg2H = Terrain.heightAt(StepAlong(Dir, Way, 55.0, RadiusM));
					if (Fg1H > HereH + 3.5 || Fg2H > HereH + 6.0)
					{
						continue;
					}
					// Require shallow turquoise lagoon water just ahead before the next islet cluster.
					const double LagoonH = Terrain.heightAt(StepAlong(Dir, Way, 95.0, RadiusM));
					if (Pass == 0 && LagoonH >= 0.2)
					{
						continue;
					}

					const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));
					int32 DistinctIslets = 0;
					int32 SmallIsletHits = 0;
					int32 LargeIslandHits = 0;
					int32 TurquoiseReefSamples = 0;
					double BestPeakH = 0.0;

					for (int32 AzIdx = 0; AzIdx < 5; ++AzIdx)
					{
						const double AzRad = FMath::DegreesToRadians(FanAzDegs[AzIdx]);
						const planet::Vec3d RayWay = planet::normalized(Way * FMath::Cos(AzRad) + SideVec * FMath::Sin(AzRad));
						bool bPrevLand = false;
						for (const double ProbeDistM : IsletProbeDists)
						{
							const double SampleH = Terrain.heightAt(StepAlong(Dir, RayWay, ProbeDistM, RadiusM));
							const bool bIsLand = SampleH >= 0.45;
							if (bIsLand && !bPrevLand)
							{
								++DistinctIslets;
								if (SampleH <= 24.0)
								{
									++SmallIsletHits;
								}
								else if (SampleH <= 180.0)
								{
									++LargeIslandHits;
								}
							}
							if (!bIsLand && SampleH > -18.0 && SampleH < -0.15)
							{
								++TurquoiseReefSamples;
							}
							BestPeakH = FMath::Max(BestPeakH, SampleH);
							bPrevLand = bIsLand;
						}
					}

					if (DistinctIslets < MinIsletHits)
					{
						continue;
					}

					// Reward framing BOTH tiny sandy cays AND larger lush forested islands across turquoise lagoons.
					const double FarPeakH = FMath::Max(
						Terrain.heightAt(StepAlong(Dir, Way, 1600.0, RadiusM)),
						Terrain.heightAt(StepAlong(Dir, Way, 2800.0, RadiusM)));
					if (FarPeakH >= 24.0 && FarPeakH <= 220.0)
					{
						++LargeIslandHits;
					}
					const double MixedArchipelagoBonus = (SmallIsletHits >= 1 && LargeIslandHits >= 1) ? 460.0 : 0.0;
					const double HorizonPeakBonus = (FarPeakH > 22.0 && FarPeakH < 420.0) ? FMath::Clamp(FarPeakH, 0.0, 220.0) * 1.35 : 0.0;

					const double Score = DistinctIslets * 260.0
						+ SmallIsletHits * 195.0
						+ FMath::Min(LargeIslandHits, 4) * 180.0
						+ MixedArchipelagoBonus
						+ TurquoiseReefSamples * 42.0
						+ NearWaterDirs * 75.0
						+ ShallowReefDirs * 65.0
						+ HorizonPeakBonus
						- LocalSlope * 14.0
						- FMath::Abs(HereH - 4.5) * 12.0;

					if (Score > BestScore)
					{
						BestScore = Score;
						Out.CamDir = Dir;
						Out.LookFlat = Way;
						Out.bFound = true;
						Out.GroundHeightM = HereH;
						Out.LocalSlopeDeg = LocalSlope;
						Out.PeakRelHeightM = FMath::Max(BestPeakH, FarPeakH);
						Out.Summary = FString::Printf(
							TEXT("tropical archipelago (%d islets, %d cays, %d large islands, %d turquoise reef pts)"),
							DistinctIslets, SmallIsletHits, LargeIslandHits, TurquoiseReefSamples);
					}
				}
			}
		}
		if (!Out.bFound)
		{
			Out = FindDryHeroShot(Body, Terrain, ShotName);
			Out.CamAboveGroundM = CamAboveM;
			Out.PitchDeg = PitchDeg;
			Out.SunElevDeg = SunElev;
			Out.SunAzimuthOffsetDeg = SunAz;
			Out.bShowShip = bShip;
		}
		return Out;
	}

	FVistaShot FindPelagosBeachShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("2_tropical_beach_closeup");
		Out.CamAboveGroundM = 4.5;
		Out.PitchDeg = -2.0;
		Out.FovDeg = 58.f;
		Out.SunElevDeg = 22.0;
		Out.SunAzimuthOffsetDeg = 62.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x9E1A2002ull + Terrain.params().seed * 613ull;
		double BestScore = -1.0e12;

		// ScatterOceanTreeNode spawns palms whenever AboveM >= 1.15 m (slope < 10 deg) or >= 0.95 m
		// (slope >= 10 deg). Requiring the perch, a 14 m safety ring, and the first 30 m (+/-6 m) of
		// sightline to stay on gleaming open sand/shallows strictly below that threshold guarantees
		// zero foreground tree-trunk occlusion.
		auto IsOpenBeachPoint = [&Terrain](const planet::Vec3d& ProbeDir, const double MaxSandH) -> bool
		{
			const planet::TerrainSample ProbeAt = Terrain.sampleAt(ProbeDir);
			if (ProbeAt.heightM > MaxSandH)
			{
				return false;
			}
			if (!ProbeAt.underWater())
			{
				const double ProbeSlope = Terrain.slopeDegAt(ProbeDir, 4.0);
				if (ProbeSlope >= 10.0 && ProbeAt.heightM >= 0.90)
				{
					return false;
				}
				if (planet::forestCoverAt(Terrain, ProbeDir, ProbeAt, ProbeSlope) >= 0.01)
				{
					return false;
				}
			}
			return true;
		};

		static const double SightDists[] = {6.0, 12.0, 18.0, 24.0, 30.0};
		static const double FlankDists[] = {10.0, 20.0, 30.0};

		for (int32 Pass = 0; Pass < 2 && !Out.bFound; ++Pass)
		{
			const int32 MaxTries = Pass == 0 ? 120000 : 60000;
			const double MaxPerchH = Pass == 0 ? 1.05 : 1.10;
			const double MaxSlopeGate = Pass == 0 ? 7.5 : 9.0;
			const double RingOuterM = Pass == 0 ? 14.0 : 10.0;
			const double MaxRingSandH = Pass == 0 ? 1.06 : 1.10;
			const double MaxSightSandH = Pass == 0 ? 1.05 : 1.10;

			for (int32 TryIdx = 0; TryIdx < MaxTries; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.62);
				const planet::TerrainSample HereAt = Terrain.sampleAt(Dir);
				const double HereH = HereAt.heightM;
				if (HereAt.underWater() || HereH < 0.50 || HereH > MaxPerchH)
				{
					continue;
				}
				if (Terrain.siteAt(Dir) > 0.05)
				{
					continue;
				}
				const double LocalSlope = Terrain.slopeDegAt(Dir, 4.0);
				if (LocalSlope > MaxSlopeGate)
				{
					continue;
				}
				const double HereForest = planet::forestCoverAt(Terrain, Dir, HereAt, LocalSlope);
				if (HereForest >= 0.01)
				{
					continue;
				}

				planet::Vec3d East, North;
				BuildTangentFrame(Dir, East, North);

				// Keep a clear open-sandbar radius around the camera so no palm trunk or canopy can
				// spawn right beside or behind the lens.
				bool bRingClear = true;
				for (int32 RingIdx = 0; RingIdx < 8; ++RingIdx)
				{
					const double RingAng = RingIdx * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d RingWay = North * FMath::Cos(RingAng) + East * FMath::Sin(RingAng);
					if (!IsOpenBeachPoint(StepAlong(Dir, RingWay, 7.0, RadiusM), MaxRingSandH)
						|| !IsOpenBeachPoint(StepAlong(Dir, RingWay, RingOuterM, RadiusM), MaxRingSandH))
					{
						bRingClear = false;
						break;
					}
				}
				if (!bRingClear)
				{
					continue;
				}

				for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
				{
					const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d SeaWay = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
					const double ShallowH = Terrain.heightAt(StepAlong(Dir, SeaWay, 32.0, RadiusM));
					const double LagoonH = Terrain.heightAt(StepAlong(Dir, SeaWay, 110.0, RadiusM));
					if (ShallowH >= -0.15 || ShallowH < -10.0 || LagoonH >= -0.5)
					{
						continue;
					}

					const planet::Vec3d AlongBeach = planet::normalized(planet::cross(Dir, SeaWay));
					for (int32 SideSign = -1; SideSign <= 1; SideSign += 2)
					{
						const planet::Vec3d CoastWay = AlongBeach * static_cast<double>(SideSign);
						// Look diagonally along a curving white sandbar spit with radiant turquoise water
						// on one side and lush palms rising gracefully along the curving beach behind.
						const planet::Vec3d LookWay = planet::normalized(CoastWay * 0.84 + SeaWay * 0.54);
						if (!IsSunlitPerch(Terrain, Dir, LookWay, HereH, Out.SunElevDeg, Out.SunAzimuthOffsetDeg))
						{
							continue;
						}

						// Require the entire first 30 m along LookWay (and +/-6 m sideways) to be completely
						// open white sandbar / turquoise shallows with zero tree cover.
						const planet::Vec3d LookSide = planet::normalized(planet::cross(Dir, LookWay));
						bool bSightClear = true;
						for (const double SDist : SightDists)
						{
							if (!IsOpenBeachPoint(StepAlong(Dir, LookWay, SDist, RadiusM), MaxSightSandH))
							{
								bSightClear = false;
								break;
							}
						}
						if (!bSightClear)
						{
							continue;
						}
						for (const double FDist : FlankDists)
						{
							const planet::Vec3d BasePt = StepAlong(Dir, LookWay, FDist, RadiusM);
							if (!IsOpenBeachPoint(StepAlong(BasePt, LookSide * -1.0, 6.0, RadiusM), MaxSightSandH)
								|| !IsOpenBeachPoint(StepAlong(BasePt, LookSide, 6.0, RadiusM), MaxSightSandH))
							{
								bSightClear = false;
								break;
							}
						}
						if (!bSightClear)
						{
							continue;
						}

						const double BeachMidH = Terrain.heightAt(StepAlong(Dir, CoastWay, 42.0, RadiusM));
						const double BeachFarH = Terrain.heightAt(StepAlong(Dir, CoastWay, 90.0, RadiusM));
						const double PalmBackH = Terrain.heightAt(StepAlong(Dir, SeaWay * -1.0, 34.0, RadiusM));
						const double MidPalmH = Terrain.heightAt(
							StepAlong(Dir, planet::normalized(CoastWay * 0.72 - SeaWay * 0.69), 46.0, RadiusM));
						if (BeachMidH < 0.35 || BeachMidH > 7.5)
						{
							continue;
						}

						// Reward seeing another palm-studded islet or larger tropical island across the turquoise strait.
						double AcrossIsletBonus = 0.0;
						static const double StraitDists[] = {180.0, 340.0, 560.0, 840.0, 1200.0};
						for (const double SDistM : StraitDists)
						{
							const double SH = Terrain.heightAt(StepAlong(Dir, LookWay, SDistM, RadiusM));
							if (SH >= 1.2 && SH <= 160.0)
							{
								AcrossIsletBonus = FMath::Max(AcrossIsletBonus, 360.0 + FMath::Clamp(SH, 0.0, 75.0) * 3.2);
							}
						}

						// Reward gleaming open curving sandbar spit framed by palms curving gracefully behind it.
						const double SandSpitBonus = (BeachMidH <= 2.6 ? 260.0 : 100.0)
							+ ((PalmBackH >= 2.0 && PalmBackH <= 28.0) ? 200.0 : 0.0)
							+ ((MidPalmH >= 2.2 && MidPalmH <= 28.0) ? 260.0 : 0.0);
						const double TurquoiseBonus = (ShallowH > -5.0 ? 260.0 : 140.0) + (LagoonH > -14.0 ? 190.0 : 0.0);
						const double CurveBonus = (BeachFarH >= 0.4 && BeachFarH <= 18.0) ? 240.0 : 0.0;
						const double Score = TurquoiseBonus + SandSpitBonus + CurveBonus + AcrossIsletBonus
							+ (MaxSlopeGate - LocalSlope) * 22.0 - FMath::Abs(HereH - 0.80) * 60.0;

						if (Score > BestScore)
						{
							BestScore = Score;
							Out.CamDir = Dir;
							Out.LookFlat = LookWay;
							Out.bFound = true;
							Out.GroundHeightM = HereH;
							Out.LocalSlopeDeg = LocalSlope;
							Out.ForestCover = HereForest;
							Out.Summary = FString::Printf(
								TEXT("open curving white sandbar & palm grove (H=%.2fm, shallow %.1fm, midPalm %.1fm, reef %.0f)"),
								HereH, ShallowH, MidPalmH, AcrossIsletBonus);
						}
					}
				}
			}
		}
		if (!Out.bFound)
		{
			Out = FindPelagosArchipelagoShot(Body, Terrain, TEXT("2_tropical_beach_closeup"), 0x9E1A2099ull, 4.5, -2.0, 22.0, 62.0, false);
		}
		return Out;
	}

	FVistaShot FindPelagosLagoonBayShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("4_volcanic_seastack_cove");
		Out.CamAboveGroundM = 24.0;
		Out.PitchDeg = -7.5;
		Out.FovDeg = 62.f;
		Out.SunElevDeg = 24.0;
		Out.SunAzimuthOffsetDeg = -56.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x9E1A4004ull + Terrain.params().seed * 683ull;
		double BestScore = -1.0e12;

		for (int32 TryIdx = 0; TryIdx < 72000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.65);
			const double HereH = Terrain.heightAt(Dir);
			if (HereH < 2.0 || HereH > 18.0)
			{
				continue;
			}
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const double LocalSlope = Terrain.slopeDegAt(Dir, 6.0);
			if (LocalSlope > 14.0)
			{
				continue;
			}

			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));

				// Require open sightline out over a glowing shallow turquoise lagoon bay.
				const double FgH = Terrain.heightAt(StepAlong(Dir, Way, 24.0, RadiusM));
				const double Bay1H = Terrain.heightAt(StepAlong(Dir, Way, 75.0, RadiusM));
				const double Bay2H = Terrain.heightAt(StepAlong(Dir, Way, 180.0, RadiusM));
				const double Bay3H = Terrain.heightAt(StepAlong(Dir, Way, 320.0, RadiusM));
				if (FgH > HereH + 2.5 || Bay1H >= -0.2 || Bay2H >= -0.3 || Bay1H < -16.0 || Bay2H < -20.0)
				{
					continue;
				}

				// Framing bay arms on left/right flanks and a larger lush tropical island/headland across the bay.
				const double LeftArmH = Terrain.heightAt(StepAlong(Dir, planet::normalized(Way * 0.72 - SideVec * 0.69), 190.0, RadiusM));
				const double RightArmH = Terrain.heightAt(StepAlong(Dir, planet::normalized(Way * 0.72 + SideVec * 0.69), 190.0, RadiusM));
				const bool bLeftArm = LeftArmH >= 1.5 && LeftArmH <= 90.0;
				const bool bRightArm = RightArmH >= 1.5 && RightArmH <= 90.0;
				if (!bLeftArm && !bRightArm)
				{
					continue;
				}

				double FarIslandH = 0.0;
				static const double BayFarDists[] = {480.0, 760.0, 1150.0, 1600.0};
				for (const double FDistM : BayFarDists)
				{
					const double FH = Terrain.heightAt(StepAlong(Dir, Way, FDistM, RadiusM));
					if (FH > FarIslandH)
					{
						FarIslandH = FH;
					}
				}
				if (FarIslandH < 8.0)
				{
					continue;
				}

				const double ShallowGlow = (Bay1H > -8.0 ? 220.0 : 120.0)
					+ (Bay2H > -10.0 ? 220.0 : 120.0)
					+ ((Bay3H < -0.2 && Bay3H > -16.0) ? 180.0 : 0.0);
				const double ArmBonus = (bLeftArm && bRightArm ? 420.0 : 180.0);
				const double Score = ShallowGlow + ArmBonus
					+ FMath::Clamp(FarIslandH, 0.0, 140.0) * 2.8
					- LocalSlope * 12.0 - FMath::Abs(HereH - 6.0) * 10.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = HereH;
					Out.LocalSlopeDeg = LocalSlope;
					Out.PeakRelHeightM = FarIslandH;
					Out.Summary = FString::Printf(
						TEXT("sheltered turquoise lagoon bay (H=%.1fm, bay %.1f/%.1fm, far island +%.0fm)"),
						HereH, Bay1H, Bay2H, FarIslandH);
				}
			}
		}
		if (!Out.bFound)
		{
			Out = FindPelagosArchipelagoShot(Body, Terrain, TEXT("4_volcanic_seastack_cove"), 0x9E1A4099ull, 9.5, -3.5, 24.0, -56.0, false);
		}
		return Out;
	}

	FVistaShot FindPelagosIslandRidgeShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("5_island_ridge_overlook");
		Out.CamAboveGroundM = 30.0;
		Out.PitchDeg = -10.0;
		Out.FovDeg = 64.f;
		Out.SunElevDeg = 23.0;
		Out.SunAzimuthOffsetDeg = 68.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x9E1A5005ull + Terrain.params().seed * 733ull;
		double BestScore = -1.0e12;
		static const double OutDists[] = {240.0, 420.0, 680.0, 1000.0, 1450.0, 2000.0};

		for (int32 TryIdx = 0; TryIdx < 72000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.65);
			const double HereH = Terrain.heightAt(Dir);
			// Larger buildable tropical island coastal terrace & gentle forested hills (14..85 m).
			if (HereH < 14.0 || HereH > 85.0)
			{
				continue;
			}
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
			if (LocalSlope > 12.0)
			{
				continue;
			}

			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			// Confirm we are on a larger buildable island (at least 4 broad land neighbors at 180 m).
			int32 BroadLandDirs = 0;
			for (int32 LandK = 0; LandK < 8; ++LandK)
			{
				const double LandAng = LandK * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d LandWay = North * FMath::Cos(LandAng) + East * FMath::Sin(LandAng);
				const double LandH = Terrain.heightAt(StepAlong(Dir, LandWay, 180.0, RadiusM));
				if (LandH >= 4.0)
				{
					++BroadLandDirs;
				}
			}
			if (BroadLandDirs < 4)
			{
				continue;
			}

			for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				const double NearH = Terrain.heightAt(StepAlong(Dir, Way, 75.0, RadiusM));
				if (NearH > HereH + 1.0 || NearH < 1.5)
				{
					continue;
				}

				int32 WaterPts = 0;
				int32 ShallowPts = 0;
				int32 IslandPts = 0;
				for (const double DistM : OutDists)
				{
					const double H = Terrain.heightAt(StepAlong(Dir, Way, DistM, RadiusM));
					if (H < -0.2)
					{
						++WaterPts;
						if (H > -20.0)
						{
							++ShallowPts;
						}
					}
					else if (H >= 0.8 && DistM >= 400.0)
					{
						++IslandPts;
					}
				}
				if (WaterPts < 2 || IslandPts < 1)
				{
					continue;
				}
				const double Score = BroadLandDirs * 85.0
					+ IslandPts * 250.0 + ShallowPts * 165.0 + WaterPts * 90.0
					+ (12.0 - LocalSlope) * 18.0
					- FMath::Abs(HereH - 36.0) * 3.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = HereH;
					Out.LocalSlopeDeg = LocalSlope;
					Out.PeakRelHeightM = HereH;
					Out.Summary = FString::Printf(
						TEXT("buildable island terrace & forested hills (H=%.0fm, %d/8 broad land, %d islands, %d turquoise pts)"),
						HereH, BroadLandDirs, IslandPts, ShallowPts);
				}
			}
		}
		if (!Out.bFound)
		{
			Out = FindPelagosArchipelagoShot(Body, Terrain, TEXT("5_island_ridge_overlook"), 0x9E1A5099ull, 16.0, -7.0, 23.0, 68.0, false);
		}
		return Out;
	}

	FVistaShot FindPelagosAerialPanoramaShot(const APlanetActor* Body, const planet::TerrainModel& Terrain, const FVistaShot& FallbackAnchor)
	{
		FVistaShot Out;
		Out.Name = TEXT("6_archipelago_panorama");
		Out.CamAboveGroundM = 380.0;
		Out.PitchDeg = -16.5;
		Out.FovDeg = 68.f;
		Out.SunElevDeg = 29.0;
		Out.SunAzimuthOffsetDeg = 54.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x9E1A6006ull + Terrain.params().seed * 829ull;
		double BestScore = -1.0e12;
		static const double PanAzDegs[] = {-28.0, -14.0, 0.0, 14.0, 28.0};
		static const double PanDists[] = {420.0, 720.0, 1080.0, 1520.0, 2050.0, 2650.0};

		for (int32 TryIdx = 0; TryIdx < 40000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.65);
			const double HereH = Terrain.heightAt(Dir);
			// Launch over shallow reef or low island so aerial camera sits cleanly ~380 m above sea level.
			if (HereH < -60.0 || HereH > 85.0)
			{
				continue;
			}

			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));

				int32 SmallIslandPts = 0;
				int32 LargeIslandPts = 0;
				int32 IslandTransitions = 0;
				int32 ReefRingPts = 0;
				int32 DeepWaterPts = 0;
				double MaxAheadH = 0.0;

				for (int32 AzIdx = 0; AzIdx < 5; ++AzIdx)
				{
					const double AzRad = FMath::DegreesToRadians(PanAzDegs[AzIdx]);
					const planet::Vec3d RayWay = planet::normalized(Way * FMath::Cos(AzRad) + SideVec * FMath::Sin(AzRad));
					bool bPrevLand = false;
					for (const double DistM : PanDists)
					{
						const double SampleH = Terrain.heightAt(StepAlong(Dir, RayWay, DistM, RadiusM));
						const bool bLand = SampleH >= 0.45;
						if (bLand && !bPrevLand)
						{
							++IslandTransitions;
						}
						if (bLand && SampleH <= 22.0)
						{
							++SmallIslandPts;
						}
						else if (bLand && SampleH <= 180.0)
						{
							++LargeIslandPts;
						}
						else if (!bLand && SampleH > -18.0)
						{
							++ReefRingPts;
						}
						else if (!bLand)
						{
							++DeepWaterPts;
						}
						MaxAheadH = FMath::Max(MaxAheadH, SampleH);
						bPrevLand = bLand;
					}
				}
				if (IslandTransitions < 4 || ReefRingPts < 4 || DeepWaterPts < 3)
				{
					continue;
				}
				const double FloorH = FMath::Max(HereH, 0.0);
				const double DesiredAltAboveSeaM = FMath::Clamp(380.0 + MaxAheadH * 0.22, 340.0, 440.0);
				const double CamAboveM = FMath::Clamp(DesiredAltAboveSeaM - FloorH, 300.0, 460.0);
				const double MixedScaleBonus = (SmallIslandPts >= 2 && LargeIslandPts >= 2) ? 420.0 : 0.0;
				const double Score = IslandTransitions * 240.0 + SmallIslandPts * 135.0
					+ FMath::Min(LargeIslandPts, 6) * 140.0 + MixedScaleBonus
					+ ReefRingPts * 110.0 + FMath::Min(DeepWaterPts, 12) * 35.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.CamAboveGroundM = CamAboveM;
					Out.bFound = true;
					Out.GroundHeightM = HereH;
					Out.LocalSlopeDeg = Terrain.slopeDegAt(Dir, 15.0);
					Out.PeakRelHeightM = MaxAheadH;
					Out.Summary = FString::Printf(
						TEXT("%.0fm aerial archipelago (%d crossings, %d cays, %d large islands, %d turquoise reefs)"),
						CamAboveM, IslandTransitions, SmallIslandPts, LargeIslandPts, ReefRingPts);
				}
			}
		}

		if (!Out.bFound && FallbackAnchor.bFound)
		{
			Out.CamDir = StepAlong(FallbackAnchor.CamDir, FallbackAnchor.LookFlat * -1.0, 650.0, RadiusM);
			Out.LookFlat = planet::normalized(FallbackAnchor.LookFlat - Out.CamDir * planet::dot(FallbackAnchor.LookFlat, Out.CamDir));
			Out.CamAboveGroundM = 380.0;
			Out.GroundHeightM = Terrain.heightAt(Out.CamDir);
			Out.bFound = true;
			Out.Summary = TEXT("380m aerial archipelago fallback");
		}
		(void)Body;
		return Out;
	}

	// ============================================================================================
	// Kharis (Desert): Sweeping sunlit golden sand dune seas under grazing 12-16 deg light,
	// towering layered red-rock mesas & slot canyons, quiver-tree & succulent rocky oasis,
	// and high dune-sea + canyon panorama.
	// ============================================================================================

	FVistaShot FindDesertDuneSeaShot(const APlanetActor* Body, const planet::TerrainModel& Terrain,
		const TCHAR* ShotName, const uint64 Salt, const double CamAboveM, const double PitchDeg,
		const float FovDeg, const double SunElev, const double SunAz, const bool bShip)
	{
		FVistaShot Out;
		Out.Name = ShotName;
		Out.CamAboveGroundM = CamAboveM;
		Out.PitchDeg = PitchDeg;
		Out.FovDeg = FovDeg;
		Out.SunElevDeg = SunElev;
		Out.SunAzimuthOffsetDeg = SunAz;
		Out.bShowShip = bShip;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = Salt + Terrain.params().seed * 317ull;
		double BestScore = -1.0e12;
		static const double WaveDists[] = {65.0, 140.0, 225.0, 325.0, 445.0, 585.0, 745.0, 930.0};
		static const double ErgRayDists[] = {100.0, 200.0, 320.0, 460.0, 620.0, 800.0};

		// Pass 0 strictly targets deep pure MAWI-style golden dune erg basins (duneProvinceAt > 0.78
		// at camera AND averaging > 0.72 along the sightline out to 800 m, slope < 16 deg, sunlit);
		// Pass 1 relaxes slightly only if a seed has narrower erg basins.
		for (int32 Pass = 0; Pass < 2 && !Out.bFound; ++Pass)
		{
			const double MinDuneProv = Pass == 0 ? 0.78 : 0.60;
			const double MinSightlineDuneProv = Pass == 0 ? 0.72 : 0.56;
			const double MaxMtn = Pass == 0 ? 0.14 : 0.18;
			const int32 PassTries = Pass == 0 ? 72000 : 36000;

			for (int32 TryIdx = 0; TryIdx < PassTries; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.68);
				if (Terrain.siteAt(Dir) > 0.05)
				{
					continue;
				}
				const double DuneProv = Terrain.duneProvinceAt(Dir);
				if (DuneProv <= MinDuneProv)
				{
					continue;
				}
				const planet::TerrainSample At = Terrain.sampleAt(Dir);
				if (At.mountain >= MaxMtn)
				{
					continue;
				}
				const double LocalSlope = Terrain.slopeDegAt(Dir, 6.0);
				const double BroadSlope = Terrain.slopeDegAt(Dir, 28.0);
				if (LocalSlope >= 16.0 || BroadSlope >= 14.0)
				{
					continue;
				}

				planet::Vec3d East, North;
				BuildTangentFrame(Dir, East, North);
				for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
				{
					const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);

					// Confirm the sweeping pure dune erg stretches unbroken out to 800 m along the sightline.
					double ErgSum = 0.0;
					double MinRayErg = 1.0;
					for (const double ErgDistM : ErgRayDists)
					{
						const double RayErg = Terrain.duneProvinceAt(StepAlong(Dir, Way, ErgDistM, RadiusM));
						ErgSum += RayErg;
						MinRayErg = FMath::Min(MinRayErg, RayErg);
					}
					const double AvgSightlineErg = ErgSum / static_cast<double>(UE_ARRAY_COUNT(ErgRayDists));
					if (AvgSightlineErg <= MinSightlineDuneProv || MinRayErg < MinSightlineDuneProv - 0.16)
					{
						continue;
					}
					if (!IsSunlitPerch(Terrain, Dir, Way, At.heightM, SunElev, SunAz))
					{
						continue;
					}

					// Measure sweeping golden dune-wave oscillations & crisp slip faces (10..28 deg) across 65..930 m.
					double PrevH = At.heightM;
					double PrevDelta = 0.0;
					int32 WaveReversals = 0;
					int32 SlipFaceHits = 0;
					double TotalWaveAmp = 0.0;
					bool bBlockedClose = false;

					for (int32 WIdx = 0; WIdx < static_cast<int32>(UE_ARRAY_COUNT(WaveDists)); ++WIdx)
					{
						const planet::Vec3d P = StepAlong(Dir, Way, WaveDists[WIdx], RadiusM);
						const double PH = Terrain.heightAt(P);
						if (WIdx == 0 && PH > At.heightM + FMath::Max(8.0, CamAboveM * 0.45))
						{
							bBlockedClose = true;
							break;
						}
						const double Delta = PH - PrevH;
						if (WIdx > 0 && ((Delta > 3.5 && PrevDelta < -3.5) || (Delta < -3.5 && PrevDelta > 3.5)))
						{
							++WaveReversals;
						}
						TotalWaveAmp += FMath::Abs(Delta);
						const double PSlope = Terrain.slopeDegAt(P, 8.0);
						if (PSlope >= 10.5 && PSlope <= 28.0)
						{
							++SlipFaceHits;
						}
						PrevH = PH;
						PrevDelta = Delta;
					}
					if (bBlockedClose || WaveReversals < 2 || SlipFaceHits < 2)
					{
						continue;
					}

					// Reward distant sculpted desert mountains / horizon ranges at 2.4..4.8 km (MAWI horizon silhouette).
					const double FarMesaH = FMath::Max(
						Terrain.heightAt(StepAlong(Dir, Way, 2400.0, RadiusM)),
						Terrain.heightAt(StepAlong(Dir, Way, 4200.0, RadiusM)));
					const double FarRel = FarMesaH - At.heightM;
					const double FarBonus = (FarRel > 70.0 && FarRel < 680.0) ? FMath::Clamp(FarRel, 0.0, 320.0) * 1.25 : 0.0;

					const double Score = DuneProv * 560.0
						+ AvgSightlineErg * 520.0
						+ MinRayErg * 240.0
						+ WaveReversals * 340.0
						+ SlipFaceHits * 155.0
						+ FMath::Clamp(TotalWaveAmp, 0.0, 260.0) * 3.4
						+ FarBonus
						- At.mountain * 800.0
						- FMath::Abs(LocalSlope - 6.5) * 12.0;

					if (Score > BestScore)
					{
						BestScore = Score;
						Out.CamDir = Dir;
						Out.LookFlat = Way;
						Out.bFound = true;
						Out.GroundHeightM = At.heightM;
						Out.LocalSlopeDeg = LocalSlope;
						Out.PeakRelHeightM = FMath::Max(TotalWaveAmp * 0.25, FarRel);
						Out.Summary = FString::Printf(
							TEXT("golden erg dune sea (erg %.2f / avg800m %.2f, %d waves, %d slip faces, far +%.0fm)"),
							DuneProv, AvgSightlineErg, WaveReversals, SlipFaceHits, FarRel);
					}
				}
			}
		}
		(void)Body;
		return Out;
	}

	FVistaShot FindDesertMesaShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("2_redrock_mesa_buttes");
		Out.CamAboveGroundM = 9.0;
		Out.PitchDeg = 3.0;
		Out.FovDeg = 60.f;
		Out.SunElevDeg = 20.0;
		// 122 deg azimuth (behind right shoulder, 3/4 front-side light): warmly illuminates the
		// camera-facing red-rock mesa escarpments & stepped strata with crisp side shadows.
		Out.SunAzimuthOffsetDeg = 122.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0xD42002ull + Terrain.params().seed * 419ull;
		double BestScore = -1.0e12;
		static const double FgClearDists[] = {24.0, 55.0, 105.0, 160.0};
		static const double FgClearMaxRise[] = {5.5, 9.0, 14.0, 18.0};
		static const double FgClearMaxSlope[] = {20.0, 21.0, 22.0, 24.0};
		static const double MesaDists[] = {260.0, 380.0, 520.0, 740.0, 1050.0, 1450.0, 2000.0};
		static const double FlankMesaDists[] = {380.0, 620.0, 960.0, 1450.0};
		constexpr double Cos20 = 0.9396926207859084;
		constexpr double Sin20 = 0.3420201433256687;
		constexpr double Cos18 = 0.9510565162951535;
		constexpr double Sin18 = 0.3090169943749474;

		for (int32 Pass = 0; Pass < 2 && !Out.bFound; ++Pass)
		{
			const int32 MaxTries = Pass == 0 ? 48000 : 24000;
			const double MaxPerchSlope = Pass == 0 ? 8.5 : 10.5;
			const double MaxSkylineElevDeg = Pass == 0 ? 15.5 : 17.0;
			const double MinMesaRelM = Pass == 0 ? 120.0 : 95.0;
			const double MinMesaSunDot = Pass == 0 ? 0.18 : 0.06;

			for (int32 TryIdx = 0; TryIdx < MaxTries; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.70);
				if (Terrain.siteAt(Dir) > 0.05 || Terrain.duneProvinceAt(Dir) > 0.42)
				{
					continue;
				}
				const double HereH = Terrain.heightAt(Dir);
				const double FineSlope = Terrain.slopeDegAt(Dir, 4.0);
				const double LocalSlope = Terrain.slopeDegAt(Dir, 10.0);
				if (FineSlope > MaxPerchSlope || LocalSlope > MaxPerchSlope)
				{
					continue;
				}

				planet::Vec3d East, North;
				BuildTangentFrame(Dir, East, North);
				// Ensure a wide flat sunlit desert basin perch with zero nearby cliff walls.
				bool bPerchClear = true;
				for (int32 RingIdx = 0; RingIdx < 4; ++RingIdx)
				{
					const double RingAng = RingIdx * (UE_DOUBLE_PI * 0.5);
					const planet::Vec3d RingDir = StepAlong(Dir, North * FMath::Cos(RingAng) + East * FMath::Sin(RingAng), 32.0, RadiusM);
					if (Terrain.slopeDegAt(RingDir, 12.0) > 20.0 || Terrain.heightAt(RingDir) > HereH + 6.0)
					{
						bPerchClear = false;
						break;
					}
				}
				if (!bPerchClear)
				{
					continue;
				}

				for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
				{
					const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
					if (!IsSunlitPerch(Terrain, Dir, Way, HereH, Out.SunElevDeg, Out.SunAzimuthOffsetDeg))
					{
						continue;
					}

					const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));
					const planet::Vec3d LeftFgWay = planet::normalized(Way * Cos20 - SideVec * Sin20);
					const planet::Vec3d RightFgWay = planet::normalized(Way * Cos20 + SideVec * Sin20);

					// Keep the entire foreground basin open and low out to 160-180 m across the full FOV
					// so no close cliff wall or megacliff buttress ever blocks the viewport.
					bool bForegroundOpen = true;
					const planet::Vec3d FgRays[3] = {Way, LeftFgWay, RightFgWay};
					for (int32 RayIdx = 0; RayIdx < 3 && bForegroundOpen; ++RayIdx)
					{
						for (int32 StepIdx = 0; StepIdx < static_cast<int32>(UE_ARRAY_COUNT(FgClearDists)); ++StepIdx)
						{
							const planet::Vec3d FgPt = StepAlong(Dir, FgRays[RayIdx], FgClearDists[StepIdx], RadiusM);
							if (Terrain.heightAt(FgPt) > HereH + FgClearMaxRise[StepIdx]
								|| Terrain.slopeDegAt(FgPt, 12.0) > FgClearMaxSlope[StepIdx])
							{
								bForegroundOpen = false;
								break;
							}
						}
					}
					if (!bForegroundOpen)
					{
						continue;
					}
					const planet::Vec3d Fg180 = StepAlong(Dir, Way, 180.0, RadiusM);
					if (Terrain.heightAt(Fg180) > HereH + 20.0 || Terrain.slopeDegAt(Fg180, 12.0) > 25.0)
					{
						continue;
					}

					// Probe dramatic sunlit red-rock mesas & stepped buttes across 260..2000 m, rejecting
					// any candidate where an overly tall close wall clips into the top of the sky.
					bool bSkyBlocked = false;
					double BestRel = 0.0;
					double BestWallSlope = 0.0;
					double BestElevDeg = 0.0;
					double BestMesaDistM = 0.0;
					planet::Vec3d BestMesaFaceDir = Way;
					for (const double DistM : MesaDists)
					{
						const planet::Vec3d ProbePt = StepAlong(Dir, Way, DistM, RadiusM);
						const double Rel = Terrain.heightAt(ProbePt) - HereH;
						const double ElevDeg = FMath::RadiansToDegrees(FMath::Atan2(Rel, DistM));
						if (ElevDeg > MaxSkylineElevDeg)
						{
							bSkyBlocked = true;
							break;
						}
						if (Rel < MinMesaRelM || ElevDeg < 5.5)
						{
							continue;
						}
						const planet::Vec3d FacePt = StepAlong(Dir, Way, FMath::Max(200.0, DistM - 85.0), RadiusM);
						const double SlopeAtP = Terrain.slopeDegAt(ProbePt, 12.0);
						const double SlopeAtFace = Terrain.slopeDegAt(FacePt, 12.0);
						const double WallSlope = FMath::Max(SlopeAtP, SlopeAtFace);
						if (WallSlope >= 26.0)
						{
							const double DistFit = 1.0 - FMath::Clamp(FMath::Abs(DistM - 520.0) / 900.0, 0.0, 1.0);
							const double CandMetric = Rel * 0.55 + WallSlope * 16.0 + DistFit * 240.0;
							const double BestMetric = BestRel * 0.55 + BestWallSlope * 16.0
								+ (1.0 - FMath::Clamp(FMath::Abs(BestMesaDistM - 520.0) / 900.0, 0.0, 1.0)) * 240.0;
							if (BestRel <= 0.0 || CandMetric > BestMetric)
							{
								BestRel = Rel;
								BestWallSlope = WallSlope;
								BestElevDeg = ElevDeg;
								BestMesaDistM = DistM;
								BestMesaFaceDir = SlopeAtFace >= SlopeAtP ? FacePt : ProbePt;
							}
						}
					}
					if (bSkyBlocked || BestRel < MinMesaRelM)
					{
						continue;
					}

					// Verify the mesa escarpment face directly catches warm 3/4 sunlight (never backlit).
					const planet::Vec3d SunRight = planet::normalized(planet::cross(Way, Dir));
					const double SunAzRad = FMath::DegreesToRadians(Out.SunAzimuthOffsetDeg);
					const double SunElRad = FMath::DegreesToRadians(Out.SunElevDeg);
					const planet::Vec3d SunHoriz = planet::normalized(Way * FMath::Cos(SunAzRad) + SunRight * FMath::Sin(SunAzRad));
					const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(SunElRad) + Dir * FMath::Sin(SunElRad));

					planet::Vec3d MesaEast, MesaNorth;
					BuildTangentFrame(BestMesaFaceDir, MesaEast, MesaNorth);
					const double MesaStepM = 16.0;
					const double MesaDE = (Terrain.heightAt(StepAlong(BestMesaFaceDir, MesaEast, MesaStepM, RadiusM))
						- Terrain.heightAt(StepAlong(BestMesaFaceDir, MesaEast * -1.0, MesaStepM, RadiusM))) / (2.0 * MesaStepM);
					const double MesaDN = (Terrain.heightAt(StepAlong(BestMesaFaceDir, MesaNorth, MesaStepM, RadiusM))
						- Terrain.heightAt(StepAlong(BestMesaFaceDir, MesaNorth * -1.0, MesaStepM, RadiusM))) / (2.0 * MesaStepM);
					const planet::Vec3d MesaNormal = planet::normalized(BestMesaFaceDir - MesaEast * MesaDE - MesaNorth * MesaDN);
					const double MesaSunDot = planet::dot(MesaNormal, ToSun);
					if (MesaSunDot < MinMesaSunDot)
					{
						continue;
					}

					// Check +/-18 deg flanking rays to enforce clean open desert sky above the mesas
					// and reward stepped multi-butte silhouettes rather than one flat solid wall.
					const planet::Vec3d LeftMesaWay = planet::normalized(Way * Cos18 - SideVec * Sin18);
					const planet::Vec3d RightMesaWay = planet::normalized(Way * Cos18 + SideVec * Sin18);
					double LeftMaxElev = -90.0;
					double RightMaxElev = -90.0;
					for (const double FMDist : FlankMesaDists)
					{
						const double LElev = FMath::RadiansToDegrees(FMath::Atan2(
							Terrain.heightAt(StepAlong(Dir, LeftMesaWay, FMDist, RadiusM)) - HereH, FMDist));
						const double RElev = FMath::RadiansToDegrees(FMath::Atan2(
							Terrain.heightAt(StepAlong(Dir, RightMesaWay, FMDist, RadiusM)) - HereH, FMDist));
						LeftMaxElev = FMath::Max(LeftMaxElev, LElev);
						RightMaxElev = FMath::Max(RightMaxElev, RElev);
					}
					if (LeftMaxElev > MaxSkylineElevDeg || RightMaxElev > MaxSkylineElevDeg)
					{
						continue;
					}

					const double ElevFit = 1.0 - FMath::Clamp(FMath::Abs(BestElevDeg - 10.5) / 6.5, 0.0, 1.0);
					const double DistBonus = (BestMesaDistM >= 260.0 && BestMesaDistM <= 760.0) ? 260.0 : 90.0;
					const double MinFlankElev = FMath::Min(LeftMaxElev, RightMaxElev);
					const double SkyGapBonus = FMath::Clamp(BestElevDeg - MinFlankElev, 0.0, 8.0) * 48.0;
					const double SecondButteBonus = (FMath::Max(LeftMaxElev, RightMaxElev) >= 5.0) ? 180.0 : 0.0;
					const double Score = FMath::Clamp(BestRel, 0.0, 600.0) * 0.95
						+ FMath::Clamp(BestWallSlope, 0.0, 62.0) * 20.0
						+ ElevFit * 460.0
						+ DistBonus
						+ SkyGapBonus
						+ SecondButteBonus
						+ MesaSunDot * 420.0
						- LocalSlope * 22.0 - FineSlope * 12.0;

					if (Score > BestScore)
					{
						BestScore = Score;
						Out.CamDir = Dir;
						Out.LookFlat = Way;
						Out.bFound = true;
						Out.GroundHeightM = HereH;
						Out.LocalSlopeDeg = LocalSlope;
						Out.PeakRelHeightM = BestRel;
						Out.Summary = FString::Printf(
							TEXT("sunlit red-rock mesa buttes (dist %.0fm, +%.0fm relief, %.1f deg skyline, %.0f deg face, sun %.2f)"),
							BestMesaDistM, BestRel, BestElevDeg, BestWallSlope, MesaSunDot);
					}
				}
			}
		}
		(void)Body;
		return Out;
	}

	FVistaShot FindDesertSlotCanyonShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("3_slot_canyon_rim");
		Out.CamAboveGroundM = 12.0;
		Out.PitchDeg = -2.0;
		Out.FovDeg = 62.f;
		Out.SunElevDeg = 18.0;
		Out.SunAzimuthOffsetDeg = 60.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0xD43003ull + Terrain.params().seed * 509ull;
		double BestScore = -1.0e12;

		for (int32 TryIdx = 0; TryIdx < 36000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.70);
			if (Terrain.siteAt(Dir) > 0.05 || Terrain.duneProvinceAt(Dir) > 0.40)
			{
				continue;
			}
			const double HereH = Terrain.heightAt(Dir);
			const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
			if (LocalSlope > 12.0)
			{
				continue;
			}

			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));

				// Verify an open sightline straight down a dramatic red-sandstone canyon corridor
				// (never staring at dirt or blocked by a foreground cliff wall!).
				const planet::Vec3d C1 = StepAlong(Dir, Way, 26.0, RadiusM);
				const planet::Vec3d C2 = StepAlong(Dir, Way, 65.0, RadiusM);
				const planet::Vec3d C3 = StepAlong(Dir, Way, 150.0, RadiusM);
				const planet::Vec3d C4 = StepAlong(Dir, Way, 280.0, RadiusM);
				const double C1H = Terrain.heightAt(C1);
				const double C2H = Terrain.heightAt(C2);
				const double C3H = Terrain.heightAt(C3);
				const double C4H = Terrain.heightAt(C4);
				if (C1H > HereH + 5.0 || C2H > HereH + 9.0 || C3H > HereH + 18.0 || C4H > HereH + 34.0
					|| Terrain.slopeDegAt(C1, 10.0) > 25.0 || Terrain.slopeDegAt(C2, 10.0) > 28.0)
				{
					continue;
				}
				const double FloorMidH = FMath::Min(C3H, C4H);

				// Measure dramatic towering sunlit red-sandstone canyon walls flanking BOTH left and right sides.
				const planet::Vec3d MidAxisDir = StepAlong(Dir, Way, 200.0, RadiusM);
				const planet::Vec3d LeftWall1 = StepAlong(MidAxisDir, SideVec * -1.0, 110.0, RadiusM);
				const planet::Vec3d LeftWall2 = StepAlong(MidAxisDir, SideVec * -1.0, 210.0, RadiusM);
				const planet::Vec3d RightWall1 = StepAlong(MidAxisDir, SideVec, 110.0, RadiusM);
				const planet::Vec3d RightWall2 = StepAlong(MidAxisDir, SideVec, 210.0, RadiusM);
				const double LeftRise = FMath::Max(Terrain.heightAt(LeftWall1), Terrain.heightAt(LeftWall2)) - FloorMidH;
				const double RightRise = FMath::Max(Terrain.heightAt(RightWall1), Terrain.heightAt(RightWall2)) - FloorMidH;
				const double MinWallRise = FMath::Min(LeftRise, RightRise);
				if (MinWallRise < 55.0)
				{
					continue;
				}
				const double LeftSlope = FMath::Max(Terrain.slopeDegAt(LeftWall1, 12.0), Terrain.slopeDegAt(LeftWall2, 12.0));
				const double RightSlope = FMath::Max(Terrain.slopeDegAt(RightWall1, 12.0), Terrain.slopeDegAt(RightWall2, 12.0));
				const double AvgWallSlope = 0.5 * (LeftSlope + RightSlope);
				if (AvgWallSlope < 22.0)
				{
					continue;
				}

				// Check distant sandstone cliff / canyon bend framing the horizon at 650..1800 m.
				const double FarBendH = FMath::Max(
					Terrain.heightAt(StepAlong(Dir, Way, 750.0, RadiusM)),
					Terrain.heightAt(StepAlong(Dir, Way, 1550.0, RadiusM)));
				const double FarBendRel = FarBendH - HereH;
				const double FarElevDeg = FMath::RadiansToDegrees(FMath::Atan2(FarBendRel, 1150.0));
				if (FarElevDeg > 22.0)
				{
					continue;
				}
				if (!IsSunlitPerch(Terrain, Dir, Way, HereH, Out.SunElevDeg, Out.SunAzimuthOffsetDeg))
				{
					continue;
				}

				const double Score = FMath::Clamp(MinWallRise, 0.0, 260.0) * 3.2
					+ FMath::Clamp(LeftRise + RightRise, 0.0, 600.0) * 0.85
					+ FMath::Clamp(AvgWallSlope, 0.0, 62.0) * 18.0
					+ FMath::Clamp(FarBendRel, 0.0, 320.0) * 0.9
					- LocalSlope * 16.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = HereH;
					Out.LocalSlopeDeg = LocalSlope;
					Out.PeakRelHeightM = FMath::Max(LeftRise, RightRise);
					Out.Summary = FString::Printf(
						TEXT("sunlit red-rock slot canyon (L+%.0fm / R+%.0fm, walls %.0f deg, far +%.0fm)"),
						LeftRise, RightRise, AvgWallSlope, FarBendRel);
				}
			}
		}
		if (!Out.bFound)
		{
			Out = FindCanyonOrBasinRimShot(Terrain, TEXT("3_slot_canyon_rim"), 0xD43003ull, 14.0);
			Out.PitchDeg = -2.0;
			Out.SunElevDeg = 18.0;
			Out.SunAzimuthOffsetDeg = 60.0;
		}
		(void)Body;
		return Out;
	}

	FVistaShot FindDesertQuiverOasisShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("5_quiver_rocky_oasis");
		Out.CamAboveGroundM = 3.6;
		Out.PitchDeg = 1.5;
		Out.FovDeg = 58.f;
		Out.SunElevDeg = 18.0;
		// 112 deg azimuth: warm 3/4 cross-lighting across foreground quiver trees, scrub, boulders & distant mesas.
		Out.SunAzimuthOffsetDeg = 112.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0xD45005ull + Terrain.params().seed * 601ull;
		const uint32 AridTreeSeed = Terrain.params().seed + 7000u + 33u * 977u;
		const uint32 RockyWashSeed = Terrain.params().seed + 9529u;
		double BestScore = -1.0e12;

		// Exact Desert scatter rules mirroring PlanetActor.cpp MakeCoverKindsForArchetype(Desert)
		// & BuildCoverCell so we verify genuine high aridtree/aridbush density and count actual
		// rendered quiver trees in the 14..105 m foreground cone.
		planet::ScatterLayer AridTreeRules;
		AridTreeRules.layerId = 33;
		AridTreeRules.spacingM = 24.0;
		AridTreeRules.minAltitudeM = -1.0e5;
		AridTreeRules.maxAltitudeM = 1900.0;
		AridTreeRules.maxSlopeDeg = 32.0;
		AridTreeRules.minTempC = -10.0;
		AridTreeRules.maxTempC = 85.0;
		AridTreeRules.minMoisture = -1.0;
		AridTreeRules.maxMoisture = 2.0;
		AridTreeRules.densityScale = 0.52;
		AridTreeRules.clusterWavelengthM = 170.0;
		AridTreeRules.scaleMin = 0.85f;
		AridTreeRules.scaleMax = 1.65f;
		AridTreeRules.variantCount = 4096;

		planet::ScatterLayer AridBushRules;
		AridBushRules.layerId = 34;
		AridBushRules.spacingM = 5.2;
		AridBushRules.minAltitudeM = -1.0e5;
		AridBushRules.maxAltitudeM = 1.0e9;
		AridBushRules.maxSlopeDeg = 38.0;
		AridBushRules.minTempC = -10.0;
		AridBushRules.maxTempC = 85.0;
		AridBushRules.minMoisture = -1.0;
		AridBushRules.maxMoisture = 2.0;
		AridBushRules.densityScale = 0.56;
		AridBushRules.clusterWavelengthM = 46.0;
		AridBushRules.scaleMin = 0.75f;
		AridBushRules.scaleMax = 1.55f;
		AridBushRules.variantCount = 4096;

		const int32 AridTreeScatterLevel = planet::levelForEdgeLength(RadiusM, 128.0);
		std::vector<planet::NodeId> TreeNodes;
		std::vector<planet::ScatterInstance> TreeInsts;

		auto CountVisibleQuiverTrees = [&](const planet::Vec3d& CamOriginDir, const planet::Vec3d& LookForward,
			const planet::Vec3d& LookRight, int32& OutNearTrees, int32& OutMidTrees, int32& OutTooClose) -> void
		{
			OutNearTrees = 0;
			OutMidTrees = 0;
			OutTooClose = 0;
			const planet::Vec3d ProbeCenter = StepAlong(CamOriginDir, LookForward, 54.0, RadiusM);
			planet::nodesWithinRange(ProbeCenter, RadiusM, AridTreeScatterLevel, 68.0, TreeNodes);
			for (const planet::NodeId& TreeNode : TreeNodes)
			{
				TreeInsts.clear();
				planet::scatterNode(Terrain, TreeNode, AridTreeRules, TreeInsts);
				for (const planet::ScatterInstance& TreeItem : TreeInsts)
				{
					const planet::Vec3d InstDir = planet::toDouble(TreeItem.up);
					const planet::Vec3d OffsetM = (InstDir - CamOriginDir) * RadiusM;
					const double ForwardM = planet::dot(OffsetM, LookForward);
					const double SideM = planet::dot(OffsetM, LookRight);
					const double DistSq = ForwardM * ForwardM + SideM * SideM;
					if (DistSq > 115.0 * 115.0)
					{
						continue;
					}
					const bool bMaybeClose = DistSq < 10.5 * 10.5 || (ForwardM >= 0.0 && ForwardM < 13.0 && FMath::Abs(SideM) <= 5.5);
					const bool bInNearCone = ForwardM >= 14.0 && ForwardM <= 62.0 && FMath::Abs(SideM) <= ForwardM * 0.42;
					const bool bInMidCone = ForwardM > 62.0 && ForwardM <= 105.0 && FMath::Abs(SideM) <= ForwardM * 0.46;
					if (!bMaybeClose && !bInNearCone && !bInMidCone)
					{
						continue;
					}

					// Apply the exact BuildCoverCell Desert dune/wash keep filter.
					const planet::TerrainSample InstSample = Terrain.sampleAt(InstDir);
					const double InstDuneProv = Terrain.duneProvinceAt(InstDir);
					const double InstFineSlope = Terrain.slopeDegAt(InstDir, 4.0);
					const double InstBroadSlope = Terrain.slopeDegAt(InstDir, 28.0);
					const double InstMaxSlope = FMath::Max(InstFineSlope, InstBroadSlope);
					const uint64 InstHash = planet::mix64(static_cast<uint64>(TreeItem.variant) * 0x9E3779B97F4A7C15ull
						^ static_cast<uint64>(FMath::RoundToInt32(TreeItem.yawRad * 4096.0f))
						^ (static_cast<uint64>(AridTreeRules.layerId) * 0xBF58476D1CE4E5B9ull));
					const double InstRand = planet::hashToUnit(InstHash);

					if (InstDuneProv > 0.35 && InstSample.mountain < 0.22)
					{
						if (InstFineSlope > 8.0)
						{
							continue;
						}
						const double InstInterdune = planet::gradientNoise3(InstDir * (RadiusM / 55.0), Terrain.params().seed + 9511u);
						const double InstPocket = planet::smoothstep(0.28, 0.68, InstInterdune)
							* (1.0 - planet::smoothstep(3.5, 8.0, InstFineSlope))
							* (1.0 - planet::smoothstep(0.35, 0.72, InstDuneProv));
						if (InstRand > (0.02 + 0.08 * InstPocket))
						{
							continue;
						}
					}
					else
					{
						const double InstWash = planet::smoothstep(-0.18, 0.36,
							planet::gradientNoise3(InstDir * (RadiusM / 48.0), RockyWashSeed));
						const double InstFringeKeep = FMath::Clamp(
							0.45 + 0.55 * InstWash + planet::smoothstep(14.0, 30.0, InstMaxSlope) * 0.25, 0.0, 1.0);
						if (InstRand > InstFringeKeep)
						{
							continue;
						}
					}

					if (bMaybeClose)
					{
						++OutTooClose;
					}
					else if (bInNearCone)
					{
						++OutNearTrees;
					}
					else if (bInMidCone)
					{
						++OutMidTrees;
					}
				}
			}
		};

		static const double BgDists[] = {380.0, 760.0, 1320.0, 2100.0};
		constexpr double Cos14 = 0.9702957262759965;
		constexpr double Sin14 = 0.2419218955996677;

		for (int32 Pass = 0; Pass < 2 && !Out.bFound; ++Pass)
		{
			const int32 MaxTries = Pass == 0 ? 48000 : 24000;
			const int32 MinNearTrees = Pass == 0 ? 2 : 1;
			const int32 MinTotalTrees = Pass == 0 ? 4 : 2;
			const double MinAvgTreeDens = Pass == 0 ? 0.36 : 0.24;
			const double MinAvgBushDens = Pass == 0 ? 0.34 : 0.22;

			for (int32 TryIdx = 0; TryIdx < MaxTries; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.68);
				if (Terrain.siteAt(Dir) > 0.05 || Terrain.duneProvinceAt(Dir) > 0.30)
				{
					continue;
				}
				const planet::TerrainSample At = Terrain.sampleAt(Dir);
				if (At.heightM > 1760.0)
				{
					continue;
				}
				const double FineSlope = Terrain.slopeDegAt(Dir, 4.0);
				const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
				// Stand in a gentle open sunlit rocky desert wash (not a steep bare ridge where
				// aridtree density fades out above 19 deg).
				if (FineSlope > 10.5 || LocalSlope > 11.5)
				{
					continue;
				}
				const double TreeCluster = planet::gradientNoise3(Dir * (RadiusM / 170.0), AridTreeSeed);
				const double WashCluster = planet::gradientNoise3(Dir * (RadiusM / 48.0), RockyWashSeed);
				if (TreeCluster < 0.14 || WashCluster < 0.08)
				{
					continue;
				}

				planet::Vec3d East, North;
				BuildTangentFrame(Dir, East, North);
				for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
				{
					const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
					if (!IsSunlitPerch(Terrain, Dir, Way, At.heightM, Out.SunElevDeg, Out.SunAzimuthOffsetDeg))
					{
						continue;
					}

					const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));
					// Verify an open, low-relief sunlit rocky wash stretching 12..95 m ahead with zero
					// close sand ridge blocking the view, and strictly outside dune ergs (< 0.35).
					const planet::Vec3d Fg12 = StepAlong(Dir, Way, 12.0, RadiusM);
					const planet::Vec3d Fg26 = StepAlong(Dir, Way, 26.0, RadiusM);
					const planet::Vec3d Fg46 = StepAlong(Dir, Way, 46.0, RadiusM);
					const planet::Vec3d Fg70 = StepAlong(Dir, Way, 70.0, RadiusM);
					const planet::Vec3d Fg95 = StepAlong(Dir, Way, 95.0, RadiusM);
					const double Fg12H = Terrain.heightAt(Fg12);
					const double Fg26H = Terrain.heightAt(Fg26);
					const double Fg46H = Terrain.heightAt(Fg46);
					const double Fg70H = Terrain.heightAt(Fg70);
					const double Fg95H = Terrain.heightAt(Fg95);
					if (Fg12H > At.heightM + 2.0 || Fg26H > At.heightM + 4.5 || Fg46H > At.heightM + 8.5
						|| Fg70H > At.heightM + 14.0 || Fg95H > At.heightM + 20.0
						|| Fg26H < At.heightM - 9.0 || Fg46H < At.heightM - 16.0
						|| Fg46H > 1840.0 || Fg70H > 1860.0)
					{
						continue;
					}
					if (Terrain.duneProvinceAt(Fg26) > 0.32 || Terrain.duneProvinceAt(Fg46) > 0.34
						|| Terrain.duneProvinceAt(Fg70) > 0.35)
					{
						continue;
					}

					const planet::Vec3d LeftWashWay = planet::normalized(Way * Cos14 - SideVec * Sin14);
					const planet::Vec3d RightWashWay = planet::normalized(Way * Cos14 + SideVec * Sin14);
					if (Terrain.heightAt(StepAlong(Dir, LeftWashWay, 36.0, RadiusM)) > At.heightM + 7.5
						|| Terrain.heightAt(StepAlong(Dir, RightWashWay, 36.0, RadiusM)) > At.heightM + 7.5)
					{
						continue;
					}

					const double Fg26Slope = Terrain.slopeDegAt(Fg26, 6.0);
					const double Fg46Slope = Terrain.slopeDegAt(Fg46, 6.0);
					const double Fg70Slope = Terrain.slopeDegAt(Fg70, 6.0);
					if (Fg26Slope > 18.0 || Fg46Slope > 20.0 || Fg70Slope > 22.0)
					{
						continue;
					}

					const double TreeDens26 = planet::scatterDensityAt(Terrain, AridTreeRules, Fg26, Fg26Slope);
					const double TreeDens46 = planet::scatterDensityAt(Terrain, AridTreeRules, Fg46, Fg46Slope);
					const double TreeDens70 = planet::scatterDensityAt(Terrain, AridTreeRules, Fg70, Fg70Slope);
					const double AvgTreeDens = (TreeDens26 + TreeDens46 + TreeDens70) / 3.0;
					const double BushDens26 = planet::scatterDensityAt(Terrain, AridBushRules, Fg26, Fg26Slope);
					const double BushDens46 = planet::scatterDensityAt(Terrain, AridBushRules, Fg46, Fg46Slope);
					const double AvgBushDens = 0.5 * (BushDens26 + BushDens46);
					if (AvgTreeDens < MinAvgTreeDens || AvgBushDens < MinAvgBushDens)
					{
						continue;
					}

					// Frame dramatic sunlit mesas / canyon escarpments (or distant dune ridges) cleanly
					// against open desert sky in the background.
					bool bBgBlocked = false;
					double BestBgRel = 0.0;
					double BestBgSlope = 0.0;
					double BestBgElev = 0.0;
					for (const double BDistM : BgDists)
					{
						const planet::Vec3d BPt = StepAlong(Dir, Way, BDistM, RadiusM);
						const double BRel = Terrain.heightAt(BPt) - At.heightM;
						const double BElev = FMath::RadiansToDegrees(FMath::Atan2(BRel, BDistM));
						if (BElev > 17.5)
						{
							bBgBlocked = true;
							break;
						}
						if (BRel > BestBgRel)
						{
							BestBgRel = BRel;
							BestBgSlope = Terrain.slopeDegAt(BPt, 12.0);
							BestBgElev = BElev;
						}
					}
					if (bBgBlocked || BestBgRel < 45.0)
					{
						continue;
					}

					// Ground-truth check: count actual quiver trees spawned in the 14..105 m viewing cone
					// and verify none blocks the camera lens within 10-13 m.
					int32 NearTrees = 0;
					int32 MidTrees = 0;
					int32 TooCloseTrees = 0;
					CountVisibleQuiverTrees(Dir, Way, SideVec, NearTrees, MidTrees, TooCloseTrees);
					if (TooCloseTrees > 0 || NearTrees < MinNearTrees || (NearTrees + MidTrees) < MinTotalTrees)
					{
						continue;
					}

					const double FgWash = planet::smoothstep(-0.18, 0.36,
						planet::gradientNoise3(Fg46 * (RadiusM / 48.0), RockyWashSeed));
					const double BgElevFit = 1.0 - FMath::Clamp(FMath::Abs(BestBgElev - 10.0) / 8.0, 0.0, 1.0);
					const double Score = FMath::Min(NearTrees, 7) * 420.0
						+ FMath::Min(MidTrees, 8) * 160.0
						+ AvgTreeDens * 520.0
						+ AvgBushDens * 360.0
						+ FgWash * 240.0
						+ BgElevFit * 280.0
						+ FMath::Clamp(BestBgRel, 0.0, 420.0) * 0.95
						+ FMath::Clamp(BestBgSlope, 0.0, 52.0) * 11.0
						- LocalSlope * 14.0 - FineSlope * 10.0;

					if (Score > BestScore)
					{
						BestScore = Score;
						Out.CamDir = Dir;
						Out.LookFlat = Way;
						Out.bFound = true;
						Out.GroundHeightM = At.heightM;
						Out.LocalSlopeDeg = LocalSlope;
						Out.PeakRelHeightM = BestBgRel;
						Out.Summary = FString::Printf(
							TEXT("sunlit quiver-tree rocky oasis (%d near / %d mid trees, bush %.2f, bg mesa +%.0fm)"),
							NearTrees, MidTrees, AvgBushDens, BestBgRel);
					}
				}
			}
		}
		(void)Body;
		return Out;
	}

	// ============================================================================================
	// Cinder (Volcanic): Glowing lava rille/fissure valley, towering basalt caldera rim,
	// obsidian boulder plain, and dramatic high volcanic panorama.
	// ============================================================================================

	FVistaShot FindVolcanicLavaFissureShot(const APlanetActor* Body, const planet::TerrainModel& Terrain,
		const TCHAR* ShotName, const uint64 Salt, const double CamAboveM, const double PitchDeg,
		const double SunElev, const double SunAz, const bool bShip)
	{
		FVistaShot Out;
		Out.Name = ShotName;
		Out.CamAboveGroundM = CamAboveM;
		Out.PitchDeg = PitchDeg;
		Out.FovDeg = 60.f;
		Out.SunElevDeg = SunElev;
		Out.SunAzimuthOffsetDeg = SunAz;
		Out.bShowShip = bShip;

		const double RadiusM = Terrain.radiusM();
		const double LavaH = Body->Visual().LavaLevelM;
		uint64 Rng = Salt + Terrain.params().seed * 487ull;
		double BestScore = -1.0e12;
		static const double ChannelDists[] = {70.0, 130.0, 210.0, 310.0, 430.0, 580.0};

		// Pass 0 strictly seeks visible glowing molten lava channels running along the valley floor
		// with an unobstructed foreground; Pass 1 relaxes only if a seed has fewer low channels.
		for (int32 Pass = 0; Pass < 2 && !Out.bFound; ++Pass)
		{
			const double MaxCamOverLava = Pass == 0 ? 150.0 : 280.0;
			const int32 MinDirectLava = Pass == 0 ? 2 : 0;
			const int32 PassTries = Pass == 0 ? 48000 : 24000;

			for (int32 TryIdx = 0; TryIdx < PassTries; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
				if (Terrain.siteAt(Dir) > 0.05)
				{
					continue;
				}
				const double HereH = Terrain.heightAt(Dir);
				// Stand on a dark cooled basalt bank/ledge above the glowing lava channel.
				if (HereH < LavaH + 14.0 || HereH > LavaH + MaxCamOverLava)
				{
					continue;
				}
				const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
				if (LocalSlope > 17.0)
				{
					continue;
				}

				planet::Vec3d East, North;
				BuildTangentFrame(Dir, East, North);
				for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
				{
					const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
					const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));

					// Keep immediate foreground clear so basalt humps don't hide the glowing lava floor.
					const double Fg1H = Terrain.heightAt(StepAlong(Dir, Way, 24.0, RadiusM));
					const double Fg2H = Terrain.heightAt(StepAlong(Dir, Way, 52.0, RadiusM));
					if (Fg1H > HereH + 4.0 || Fg2H > HereH + 7.0)
					{
						continue;
					}

					int32 DirectLavaHits = 0;
					int32 NearLavaHits = 0;
					double MinChannelH = 1.0e9;
					for (const double DistM : ChannelDists)
					{
						const double CH = Terrain.heightAt(StepAlong(Dir, Way, DistM, RadiusM));
						MinChannelH = FMath::Min(MinChannelH, CH);
						if (CH <= LavaH + 12.0)
						{
							++DirectLavaHits;
						}
						if (CH <= LavaH + 34.0)
						{
							++NearLavaHits;
						}
					}
					// Also check slightly off-axis valley floor width so broad molten rivers score highest.
					const planet::Vec3d LeftFloorWay = planet::normalized(Way * 0.985 - SideVec * 0.174);
					const planet::Vec3d RightFloorWay = planet::normalized(Way * 0.985 + SideVec * 0.174);
					if (Terrain.heightAt(StepAlong(Dir, LeftFloorWay, 220.0, RadiusM)) <= LavaH + 14.0)
					{
						++DirectLavaHits;
					}
					if (Terrain.heightAt(StepAlong(Dir, RightFloorWay, 220.0, RadiusM)) <= LavaH + 14.0)
					{
						++DirectLavaHits;
					}
					if (DirectLavaHits < MinDirectLava)
					{
						continue;
					}

					const double LeftWallH = Terrain.heightAt(StepAlong(Dir, planet::normalized(Way * 0.80 - SideVec * 0.60), 320.0, RadiusM));
					const double RightWallH = Terrain.heightAt(StepAlong(Dir, planet::normalized(Way * 0.80 + SideVec * 0.60), 320.0, RadiusM));
					const double FarPeakH = Terrain.heightAt(StepAlong(Dir, Way, 1500.0, RadiusM));
					const double WallRelief = FMath::Max(LeftWallH, RightWallH) - MinChannelH;
					const double FarRelief = FarPeakH - MinChannelH;

					const double LavaProximity = -FMath::Abs(MinChannelH - LavaH) * 2.4;
					const double Score = DirectLavaHits * 420.0
						+ NearLavaHits * 190.0
						+ LavaProximity
						+ FMath::Clamp(WallRelief, 0.0, 320.0) * 1.25
						+ FMath::Clamp(FarRelief, 0.0, 650.0) * 0.70
						- LocalSlope * 10.0;

					if (Score > BestScore)
					{
						BestScore = Score;
						Out.CamDir = Dir;
						Out.LookFlat = Way;
						Out.bFound = true;
						Out.GroundHeightM = HereH;
						Out.LocalSlopeDeg = LocalSlope;
						Out.PeakRelHeightM = FarRelief;
						Out.Summary = FString::Printf(
							TEXT("glowing lava rille valley (cam %.0fm, floor %.0fm, %d/%d lava pts, wall +%.0fm)"),
							HereH, MinChannelH, DirectLavaHits, NearLavaHits, WallRelief);
					}
				}
			}
		}
		if (!Out.bFound)
		{
			Out = FindLowFeatureShot(Body, Terrain, ShotName, Salt + 77ull, true);
			Out.CamAboveGroundM = CamAboveM;
			Out.PitchDeg = PitchDeg;
			Out.SunElevDeg = SunElev;
			Out.SunAzimuthOffsetDeg = SunAz;
			Out.bShowShip = bShip;
		}
		return Out;
	}

	FVistaShot FindVolcanicCalderaRimShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("2_basalt_caldera_rim");
		Out.CamAboveGroundM = 30.0;
		Out.PitchDeg = -11.5;
		Out.FovDeg = 64.f;
		Out.SunElevDeg = 16.0;
		Out.SunAzimuthOffsetDeg = 58.0;

		const double RadiusM = Terrain.radiusM();
		const double LavaH = Body->Visual().LavaLevelM;
		uint64 Rng = 0xC12002ull + Terrain.params().seed * 617ull;
		double BestScore = -1.0e12;
		static const double BowlDists[] = {240.0, 440.0, 680.0, 980.0};
		constexpr double Cos28 = 0.8829475928589270;
		constexpr double Sin28 = 0.4694715627858908;
		constexpr double Cos16 = 0.9612616959383189;
		constexpr double Sin16 = 0.2756373558169992;

		for (int32 Pass = 0; Pass < 2 && !Out.bFound; ++Pass)
		{
			const int32 PassTries = Pass == 0 ? 48000 : 24000;
			const int32 MinLavaHits = Pass == 0 ? 1 : 0;

			for (int32 TryIdx = 0; TryIdx < PassTries; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
				if (Terrain.siteAt(Dir) > 0.05)
				{
					continue;
				}
				const double HereH = Terrain.heightAt(Dir);
				if (HereH < LavaH + 40.0)
				{
					continue;
				}
				const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
				const double FineSlope = Terrain.slopeDegAt(Dir, 4.0);
				if (LocalSlope > 16.0 || FineSlope > 18.0)
				{
					continue;
				}

				planet::Vec3d East, North;
				BuildTangentFrame(Dir, East, North);
				for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
				{
					const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
					const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));

					// Require an open sightline across the caldera rim (never pinched between two dark ridges).
					const double Fg1H = Terrain.heightAt(StepAlong(Dir, Way, 32.0, RadiusM));
					const double Fg2H = Terrain.heightAt(StepAlong(Dir, Way, 85.0, RadiusM));
					const double Fg3H = Terrain.heightAt(StepAlong(Dir, Way, 165.0, RadiusM));
					if (Fg1H > HereH + 5.0 || Fg2H > HereH + 5.0 || Fg3H > HereH + 4.0)
					{
						continue;
					}
					const planet::Vec3d LeftOpenWay = planet::normalized(Way * Cos28 - SideVec * Sin28);
					const planet::Vec3d RightOpenWay = planet::normalized(Way * Cos28 + SideVec * Sin28);
					const double LeftNearH = Terrain.heightAt(StepAlong(Dir, LeftOpenWay, 70.0, RadiusM));
					const double RightNearH = Terrain.heightAt(StepAlong(Dir, RightOpenWay, 70.0, RadiusM));
					const double LeftMidH = Terrain.heightAt(StepAlong(Dir, LeftOpenWay, 175.0, RadiusM));
					const double RightMidH = Terrain.heightAt(StepAlong(Dir, RightOpenWay, 175.0, RadiusM));
					if (LeftNearH > HereH + 9.0 || RightNearH > HereH + 9.0
						|| LeftMidH > HereH + 14.0 || RightMidH > HereH + 14.0)
					{
						continue;
					}
					if (!IsSunlitPerch(Terrain, Dir, Way, HereH, Out.SunElevDeg, Out.SunAzimuthOffsetDeg))
					{
						continue;
					}

					// Measure caldera interior depth & visible glowing lava across the broad basin floor.
					double MinBowlH = 1.0e9;
					int32 LavaInteriorHits = 0;
					for (const double BDistM : BowlDists)
					{
						const double BH = Terrain.heightAt(StepAlong(Dir, Way, BDistM, RadiusM));
						MinBowlH = FMath::Min(MinBowlH, BH);
						if (BH <= LavaH + 35.0)
						{
							++LavaInteriorHits;
						}
					}
					const planet::Vec3d LeftBowlWay = planet::normalized(Way * Cos16 - SideVec * Sin16);
					const planet::Vec3d RightBowlWay = planet::normalized(Way * Cos16 + SideVec * Sin16);
					const double LBowlH = Terrain.heightAt(StepAlong(Dir, LeftBowlWay, 520.0, RadiusM));
					const double RBowlH = Terrain.heightAt(StepAlong(Dir, RightBowlWay, 520.0, RadiusM));
					MinBowlH = FMath::Min(MinBowlH, FMath::Min(LBowlH, RBowlH));
					if (LBowlH <= LavaH + 35.0)
					{
						++LavaInteriorHits;
					}
					if (RBowlH <= LavaH + 35.0)
					{
						++LavaInteriorHits;
					}

					const double Drop = HereH - MinBowlH;
					if (Drop < 55.0 || LavaInteriorHits < MinLavaHits)
					{
						continue;
					}

					const double FarRimH = FMath::Max(
						Terrain.heightAt(StepAlong(Dir, Way, 1650.0, RadiusM)),
						Terrain.heightAt(StepAlong(Dir, Way, 2500.0, RadiusM)));
					const double FarElevDeg = FMath::RadiansToDegrees(FMath::Atan2(FarRimH - HereH, 2000.0));
					if (FarElevDeg > 20.0)
					{
						continue;
					}
					const double FarRise = FMath::Max(0.0, FarRimH - MinBowlH);
					const double FlankDropBonus = FMath::Clamp(HereH - FMath::Max(LeftMidH, RightMidH), 0.0, 90.0) * 2.2;
					const double LavaProximity = -FMath::Abs(MinBowlH - LavaH) * 1.6;

					const double Score = FMath::Clamp(Drop, 0.0, 380.0) * 1.8
						+ LavaInteriorHits * 360.0
						+ LavaProximity
						+ FlankDropBonus
						+ FMath::Clamp(FarRise, 0.0, 520.0) * 0.75
						- LocalSlope * 10.0;

					if (Score > BestScore)
					{
						BestScore = Score;
						Out.CamDir = Dir;
						Out.LookFlat = Way;
						Out.bFound = true;
						Out.GroundHeightM = HereH;
						Out.LocalSlopeDeg = LocalSlope;
						Out.PeakRelHeightM = Drop;
						Out.Summary = FString::Printf(
							TEXT("open basalt caldera rim (drop %.0fm, %d lava basin pts, far rim +%.0fm)"),
							Drop, LavaInteriorHits, FarRise);
					}
				}
			}
		}

		if (!Out.bFound)
		{
			Out = FindCanyonOrBasinRimShot(Terrain, TEXT("2_basalt_caldera_rim"), 0xC12002ull, 30.0);
			Out.PitchDeg = -11.5;
			Out.FovDeg = 64.f;
			Out.SunElevDeg = 16.0;
			Out.SunAzimuthOffsetDeg = 58.0;
		}
		return Out;
	}

	FVistaShot FindVolcanicObsidianPlainShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("3_obsidian_boulder_plain");
		Out.CamAboveGroundM = 3.0;
		Out.PitchDeg = 3.5;
		Out.FovDeg = 58.f;
		Out.SunElevDeg = 13.0;
		Out.SunAzimuthOffsetDeg = 72.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0xC13003ull + Terrain.params().seed * 571ull;
		double BestScore = -1.0e12;
		static const double SpireDists[] = {450.0, 900.0, 1550.0, 2350.0};

		for (int32 TryIdx = 0; TryIdx < 24000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const double HereH = Terrain.heightAt(Dir);
			const double LocalSlope = Terrain.slopeDegAt(Dir, 5.0);
			if (LocalSlope < 4.0 || LocalSlope > 14.0)
			{
				continue;
			}
			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				if (Terrain.heightAt(StepAlong(Dir, Way, 110.0, RadiusM)) > HereH + 14.0)
				{
					continue;
				}
				double MaxRel = -1.0e9;
				double MaxSlope = 0.0;
				for (const double DistM : SpireDists)
				{
					const planet::Vec3d P = StepAlong(Dir, Way, DistM, RadiusM);
					const double Rel = Terrain.heightAt(P) - HereH;
					if (Rel > MaxRel)
					{
						MaxRel = Rel;
						MaxSlope = Terrain.slopeDegAt(P, 14.0);
					}
				}
				const double Score = FMath::Clamp(MaxRel, 0.0, 900.0) * 1.15
					+ FMath::Clamp(MaxSlope, 0.0, 65.0) * 18.0
					- FMath::Abs(LocalSlope - 8.5) * 12.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = HereH;
					Out.LocalSlopeDeg = LocalSlope;
					Out.PeakRelHeightM = MaxRel;
					Out.Summary = FString::Printf(
						TEXT("obsidian boulder plain (+%.0fm volcanic spires, %.0f deg slope)"),
						MaxRel, MaxSlope);
				}
			}
		}
		if (!Out.bFound)
		{
			Out = FindDryHeroShot(Body, Terrain, TEXT("3_obsidian_boulder_plain"));
			Out.bShowShip = false;
			Out.CamAboveGroundM = 3.0;
			Out.PitchDeg = 3.5;
			Out.SunElevDeg = 13.0;
			Out.SunAzimuthOffsetDeg = 72.0;
		}
		return Out;
	}

	// ============================================================================================
	// Hale (IceMoon) & Pale (Moon): Crisp grazing-sunlight airless vistas under the starry sky —
	// jagged glacial ice ridges & deep crevasses (Hale), terraced impact crater rims, sinuous
	// lunar rilles & dense foreground boulder/cobble fields (Pale), and high-ridge horizons.
	// ============================================================================================

	FVistaShot FindAirlessBoulderFieldShot(const APlanetActor* Body, const planet::TerrainModel& Terrain,
		const TCHAR* ShotName, const uint64 Salt, const double SunElev, const double SunAz)
	{
		FVistaShot Out;
		Out.Name = ShotName;
		Out.CamAboveGroundM = 3.2;
		Out.PitchDeg = 1.0;
		Out.FovDeg = 58.f;
		Out.SunElevDeg = SunElev;
		Out.SunAzimuthOffsetDeg = SunAz;

		const double RadiusM = Terrain.radiusM();
		const uint32 EjectaSeed = Terrain.params().seed + 9601u;
		uint64 Rng = Salt + Terrain.params().seed * 673ull;
		double BestScore = -1.0e12;
		static const double RimDists[] = {350.0, 750.0, 1400.0, 2300.0};

		for (int32 TryIdx = 0; TryIdx < 28000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const double HereH = Terrain.heightAt(Dir);
			const double LocalSlope = Terrain.slopeDegAt(Dir, 4.0);
			const double BroadSlope = Terrain.slopeDegAt(Dir, 28.0);
			// Target sunlit active boulder/ejecta aprons around crater rims, rille edges & rocky shoulders
			// where our multi-scale regolith/ice cobbles & angular impact blocks cluster richly!
			if (LocalSlope < 4.0 || LocalSlope > 12.0 || BroadSlope < 7.5)
			{
				continue;
			}
			const double EjectaNoise = planet::gradientNoise3(Dir * (RadiusM / 82.0), EjectaSeed);
			if (EjectaNoise < 0.08)
			{
				continue;
			}

			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));

				// Strictly verify Fg1 (12 m), Fg2 (26 m), and lens flanks have a clear rising/open sightline
				// and direct cross-lighting so the camera is NEVER buried in dark shadow behind a boulder!
				const planet::Vec3d Fg1 = StepAlong(Dir, Way, 12.0, RadiusM);
				const planet::Vec3d Fg2 = StepAlong(Dir, Way, 26.0, RadiusM);
				const planet::Vec3d Fg1L = StepAlong(Fg1, SideVec * -1.0, 5.0, RadiusM);
				const planet::Vec3d Fg1R = StepAlong(Fg1, SideVec, 5.0, RadiusM);
				const double Fg1H = Terrain.heightAt(Fg1);
				const double Fg2H = Terrain.heightAt(Fg2);
				if (Fg1H > HereH + 1.8 || Fg1H < HereH - 3.5 || Fg2H > HereH + 4.2
					|| Terrain.slopeDegAt(Fg1, 4.0) > 16.0 || Terrain.slopeDegAt(Fg2, 4.0) > 20.0
					|| Terrain.slopeDegAt(Fg1L, 4.0) > 18.0 || Terrain.slopeDegAt(Fg1R, 4.0) > 18.0)
				{
					continue;
				}
				if (!IsSunlitPerch(Terrain, Dir, Way, HereH, SunElev, SunAz))
				{
					continue;
				}
				const double FgEjecta = planet::gradientNoise3(Fg2 * (RadiusM / 82.0), EjectaSeed);

				double BestRel = -1.0e9;
				double BestSlope = 0.0;
				for (const double DistM : RimDists)
				{
					const planet::Vec3d P = StepAlong(Dir, Way, DistM, RadiusM);
					const double Rel = Terrain.heightAt(P) - HereH;
					if (Rel > BestRel)
					{
						BestRel = Rel;
						BestSlope = Terrain.slopeDegAt(P, 16.0);
					}
				}
				const double Score = EjectaNoise * 420.0 + FgEjecta * 360.0
					+ FMath::Clamp(BroadSlope, 0.0, 26.0) * 16.0
					+ FMath::Clamp(BestRel, 0.0, 520.0) * 0.95
					+ FMath::Clamp(BestSlope, 0.0, 50.0) * 12.0
					- FMath::Abs(LocalSlope - 7.5) * 14.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = HereH;
					Out.LocalSlopeDeg = LocalSlope;
					Out.PeakRelHeightM = BestRel;
					Out.Summary = FString::Printf(
						TEXT("sunlit airless boulder field (ejecta %.2f, ridge +%.0fm)"),
						EjectaNoise, BestRel);
				}
			}
		}
		(void)Body;
		return Out;
	}

	FVistaShot FindLunarRilleShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("2_sinuous_lunar_rille");
		Out.CamAboveGroundM = 12.0;
		Out.PitchDeg = -10.5;
		Out.FovDeg = 62.f;
		Out.SunElevDeg = 12.5;
		Out.SunAzimuthOffsetDeg = 72.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x1A2002ull + Terrain.params().seed * 709ull;
		double BestScore = -1.0e12;

		for (int32 TryIdx = 0; TryIdx < 32000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const planet::TerrainSample At = Terrain.sampleAt(Dir);
			if (At.mountain > 0.25)
			{
				continue;
			}
			const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
			if (LocalSlope > 15.0)
			{
				continue;
			}

			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				// Sinuous lunar rille signature: sharp narrow trough at 120..300 m that rises back up
				// on the far lip at 380..720 m across an otherwise smooth lunar plain.
				const double P140H = Terrain.heightAt(StepAlong(Dir, Way, 140.0, RadiusM));
				const double P240H = Terrain.heightAt(StepAlong(Dir, Way, 240.0, RadiusM));
				const double TrenchH = FMath::Min(P140H, P240H);
				const double Drop = At.heightM - TrenchH;
				if (Drop < 45.0)
				{
					continue;
				}
				const double FarLipH = FMath::Max(
					Terrain.heightAt(StepAlong(Dir, Way, 440.0, RadiusM)),
					Terrain.heightAt(StepAlong(Dir, Way, 720.0, RadiusM)));
				const double FarRise = FarLipH - TrenchH;
				if (FarRise < 35.0)
				{
					continue;
				}
				const double WallSlope = Terrain.slopeDegAt(StepAlong(Dir, Way, 95.0, RadiusM), 8.0);
				const double Score = FMath::Clamp(Drop, 0.0, 180.0) * 2.8
					+ FMath::Clamp(FarRise, 0.0, 180.0) * 1.9
					+ FMath::Clamp(WallSlope, 0.0, 52.0) * 14.0
					- At.mountain * 320.0 - LocalSlope * 10.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = At.heightM;
					Out.LocalSlopeDeg = LocalSlope;
					Out.PeakRelHeightM = Drop;
					Out.Summary = FString::Printf(
						TEXT("sinuous lunar rille (trench -%.0fm, far lip +%.0fm, wall %.0f deg)"),
						Drop, FarRise, WallSlope);
				}
			}
		}
		if (!Out.bFound)
		{
			Out = FindCanyonOrBasinRimShot(Terrain, TEXT("2_sinuous_lunar_rille"), 0x1A2099ull, 12.0);
			Out.SunElevDeg = 12.5;
			Out.SunAzimuthOffsetDeg = 72.0;
		}
		(void)Body;
		return Out;
	}

	FVistaShot FindAirlessCraterRimShot(const APlanetActor* Body, const planet::TerrainModel& Terrain,
		const TCHAR* ShotName, const uint64 Salt, const double CamAboveM, const double PitchDeg,
		const double SunElev, const double SunAz, const bool bShip)
	{
		FVistaShot Out;
		Out.Name = ShotName;
		Out.CamAboveGroundM = CamAboveM;
		Out.PitchDeg = PitchDeg;
		Out.FovDeg = 62.f;
		Out.SunElevDeg = SunElev;
		Out.SunAzimuthOffsetDeg = SunAz;
		Out.bShowShip = bShip;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = Salt + Terrain.params().seed * 757ull;
		double BestScore = -1.0e12;

		for (int32 TryIdx = 0; TryIdx < 24000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const double HereH = Terrain.heightAt(Dir);
			const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
			if (LocalSlope > 16.0)
			{
				continue;
			}

			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				const double BowlNearH = Terrain.heightAt(StepAlong(Dir, Way, 420.0, RadiusM));
				const double BowlMidH = Terrain.heightAt(StepAlong(Dir, Way, 950.0, RadiusM));
				const double BowlFloorH = FMath::Min(BowlNearH, BowlMidH);
				const double Drop = HereH - BowlFloorH;
				if (Drop < 95.0)
				{
					continue;
				}
				const double FarRim1 = Terrain.heightAt(StepAlong(Dir, Way, 2100.0, RadiusM));
				const double FarRim2 = Terrain.heightAt(StepAlong(Dir, Way, 3400.0, RadiusM));
				const double FarRimH = FMath::Max(FarRim1, FarRim2);
				const double FarRise = FarRimH - BowlFloorH;
				if (FarRise < 85.0)
				{
					continue;
				}
				const double WallSlope = Terrain.slopeDegAt(StepAlong(Dir, Way, 220.0, RadiusM), 12.0);
				const double Score = FMath::Clamp(Drop, 0.0, 480.0) * 1.6
					+ FMath::Clamp(FarRise, 0.0, 560.0) * 1.15
					+ FMath::Clamp(WallSlope, 0.0, 52.0) * 10.0
					- LocalSlope * 10.0;
				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = HereH;
					Out.LocalSlopeDeg = LocalSlope;
					Out.PeakRelHeightM = Drop;
					Out.Summary = FString::Printf(
						TEXT("terraced crater rim (bowl -%.0fm, far rim +%.0fm, wall %.0f deg)"),
						Drop, FarRise, WallSlope);
				}
			}
		}
		if (!Out.bFound)
		{
			Out = FindCanyonOrBasinRimShot(Terrain, ShotName, Salt + 99ull, CamAboveM);
			Out.PitchDeg = PitchDeg;
			Out.SunElevDeg = SunElev;
			Out.SunAzimuthOffsetDeg = SunAz;
			Out.bShowShip = bShip;
		}
		(void)Body;
		return Out;
	}

	FVistaShot FindIcePressureRidgeShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("5_tectonic_pressure_ridge");
		Out.CamAboveGroundM = 13.0;
		Out.PitchDeg = -12.0;
		Out.FovDeg = 62.f;
		Out.SunElevDeg = 16.5;
		Out.SunAzimuthOffsetDeg = 76.0;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x1C5005ull + Terrain.params().seed * 811ull;
		double BestScore = -1.0e12;
		static const double CrevasseDists[] = {80.0, 150.0, 240.0, 360.0};
		static const double IcePeakDists[] = {650.0, 1150.0, 1750.0, 2500.0};

		for (int32 Pass = 0; Pass < 2 && !Out.bFound; ++Pass)
		{
			const double MaxPerchSlope = Pass == 0 ? 18.0 : 21.5;
			const double MinCrevasseDrop = Pass == 0 ? 28.0 : 14.0;
			const double MinPeakRise = Pass == 0 ? 90.0 : 40.0;
			const int32 PassTries = Pass == 0 ? 36000 : 20000;

			for (int32 TryIdx = 0; TryIdx < PassTries; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
				if (Terrain.siteAt(Dir) > 0.05)
				{
					continue;
				}
				const double HereH = Terrain.heightAt(Dir);
				const double LocalSlope = Terrain.slopeDegAt(Dir, 6.0);
				const double FineSlope = Terrain.slopeDegAt(Dir, 4.0);
				if (LocalSlope >= MaxPerchSlope || FineSlope >= 21.5)
				{
					continue;
				}

				planet::Vec3d East, North;
				BuildTangentFrame(Dir, East, North);
				for (int32 DirIdx = 0; DirIdx < 8; ++DirIdx)
				{
					const double Ang = DirIdx * (UE_DOUBLE_PI * 0.25);
					const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
					const planet::Vec3d SideVec = planet::normalized(planet::cross(Dir, Way));

					// Strictly require a sunlit ridge perch facing open ice terrain (never a dark crevasse wall).
					if (!IsSunlitPerch(Terrain, Dir, Way, HereH, Out.SunElevDeg, Out.SunAzimuthOffsetDeg))
					{
						continue;
					}
					const planet::Vec3d Fg1 = StepAlong(Dir, Way, 16.0, RadiusM);
					const planet::Vec3d Fg2 = StepAlong(Dir, Way, 38.0, RadiusM);
					const planet::Vec3d Fg1L = StepAlong(Fg1, SideVec * -1.0, 6.0, RadiusM);
					const planet::Vec3d Fg1R = StepAlong(Fg1, SideVec, 6.0, RadiusM);
					if (Terrain.heightAt(Fg1) > HereH + 2.5 || Terrain.heightAt(Fg2) > HereH + 5.5
						|| Terrain.slopeDegAt(Fg1, 4.0) > 28.0
						|| Terrain.heightAt(Fg1L) > HereH + 4.0 || Terrain.heightAt(Fg1R) > HereH + 4.0)
					{
						continue;
					}

					double MinTroughH = HereH;
					double MaxCrevasseSlope = 0.0;
					for (const double CDistM : CrevasseDists)
					{
						const planet::Vec3d P = StepAlong(Dir, Way, CDistM, RadiusM);
						const double PH = Terrain.heightAt(P);
						MinTroughH = FMath::Min(MinTroughH, PH);
						MaxCrevasseSlope = FMath::Max(MaxCrevasseSlope, Terrain.slopeDegAt(P, 8.0));
					}
					const double CrevasseDrop = HereH - MinTroughH;
					if (CrevasseDrop < MinCrevasseDrop || MaxCrevasseSlope < 20.0)
					{
						continue;
					}

					double MaxPeakH = MinTroughH;
					double PeakSlope = 0.0;
					double MaxPeakElevDeg = -90.0;
					for (const double PDistM : IcePeakDists)
					{
						const planet::Vec3d P = StepAlong(Dir, Way, PDistM, RadiusM);
						const double PH = Terrain.heightAt(P);
						const double ElevDeg = FMath::RadiansToDegrees(FMath::Atan2(PH - HereH, PDistM));
						MaxPeakElevDeg = FMath::Max(MaxPeakElevDeg, ElevDeg);
						if (PH > MaxPeakH)
						{
							MaxPeakH = PH;
							PeakSlope = Terrain.slopeDegAt(P, 14.0);
						}
					}
					const double PeakRise = MaxPeakH - MinTroughH;
					if (PeakRise < MinPeakRise || MaxPeakElevDeg > 22.0)
					{
						continue;
					}

					const double Score = FMath::Clamp(CrevasseDrop, 0.0, 220.0) * 2.4
						+ FMath::Clamp(PeakRise, 0.0, 520.0) * 1.4
						+ FMath::Clamp(MaxCrevasseSlope, 0.0, 58.0) * 14.0
						+ FMath::Clamp(PeakSlope, 0.0, 55.0) * 10.0
						- LocalSlope * 14.0 - FineSlope * 8.0;

					if (Score > BestScore)
					{
						BestScore = Score;
						Out.CamDir = Dir;
						Out.LookFlat = Way;
						Out.bFound = true;
						Out.GroundHeightM = HereH;
						Out.LocalSlopeDeg = LocalSlope;
						Out.PeakRelHeightM = PeakRise;
						Out.Summary = FString::Printf(
							TEXT("sunlit ice pressure ridge (slope %.1f deg, crevasse -%.0fm, peaks +%.0fm)"),
							LocalSlope, CrevasseDrop, PeakRise);
					}
				}
			}
		}

		if (!Out.bFound)
		{
			Out = FindCanyonOrBasinRimShot(Terrain, TEXT("5_tectonic_pressure_ridge"), 0x1C5005ull, 13.0);
			Out.PitchDeg = -12.0;
			Out.FovDeg = 62.f;
			Out.SunElevDeg = 16.5;
			Out.SunAzimuthOffsetDeg = 76.0;
		}
		(void)Body;
		return Out;
	}

	FVistaShot MakeAirlessHighPanoramaShot(const FVistaShot& AnchorShot, const planet::TerrainModel& Terrain,
		const TCHAR* ShotName, const double SunElev, const double SunAz)
	{
		FVistaShot Out = MakeHighPanoramaShot(AnchorShot, Terrain);
		Out.Name = ShotName;
		Out.SunElevDeg = SunElev;
		Out.SunAzimuthOffsetDeg = SunAz;
		Out.PitchDeg = -10.0;
		Out.Summary = FString::Printf(TEXT("%.1f km airless high-ridge horizon"), Out.CamAboveGroundM * 0.001);
		return Out;
	}

	void BuildVistaPlan(const APlanetActor* Body, TArray<FVistaShot>& OutPlan)
	{
		OutPlan.Reset();
		const planet::TerrainModel& Terrain = Body->Terrain();
		const EPlanetArchetype Arch = Body->Visual().Archetype;

		if (Arch == EPlanetArchetype::Earthlike)
		{
			FVistaShot S1 = FindValleyMountainsShot(Body, Terrain);
			FVistaShot S2 = FindForestEdgeShot(Body, Terrain);
			FVistaShot S3 = FindLakeBasinShot(Body, Terrain);
			FVistaShot S4 = FindRiverValleyShot(Body, Terrain);
			FVistaShot S5 = FindCoastCliffsShot(Body, Terrain);
			FVistaShot S6 = FindHighPanoramaShot(Body, Terrain, S1.bFound ? S1 : S5);
			OutPlan.Add(MoveTemp(S1));
			OutPlan.Add(MoveTemp(S2));
			OutPlan.Add(MoveTemp(S3));
			OutPlan.Add(MoveTemp(S4));
			OutPlan.Add(MoveTemp(S5));
			OutPlan.Add(MoveTemp(S6));
		}
		else if (Arch == EPlanetArchetype::Alpine)
		{
			FVistaShot S1 = FindValleyMountainsShot(Body, Terrain);
			S1.Name = TEXT("1_snowy_alpine_peaks");
			S1.SunElevDeg = 17.0;
			S1.SunAzimuthOffsetDeg = 72.0;
			FVistaShot S2 = FindForestEdgeShot(Body, Terrain);
			S2.Name = TEXT("2_boreal_conifer_valley");
			S2.SunElevDeg = 18.5;
			S2.SunAzimuthOffsetDeg = 56.0;
			FVistaShot S3 = FindLakeBasinShot(Body, Terrain);
			S3.Name = TEXT("3_glacial_tarn_lake");
			FVistaShot S4 = FindRiverValleyShot(Body, Terrain);
			S4.Name = TEXT("4_glacial_river_gorge");
			S4.SunElevDeg = 17.0;
			FVistaShot S5 = FindCoastCliffsShot(Body, Terrain);
			S5.Name = TEXT("5_alpine_fjord_cliffs");
			S5.SunElevDeg = 21.0;
			FVistaShot S6 = FindHighPanoramaShot(Body, Terrain, S1.bFound ? S1 : S5);
			OutPlan.Add(MoveTemp(S1));
			OutPlan.Add(MoveTemp(S2));
			OutPlan.Add(MoveTemp(S3));
			OutPlan.Add(MoveTemp(S4));
			OutPlan.Add(MoveTemp(S5));
			OutPlan.Add(MoveTemp(S6));
		}
		else if (Arch == EPlanetArchetype::Ocean)
		{
			FVistaShot S1 = FindPelagosArchipelagoShot(Body, Terrain, TEXT("1_archipelago_atoll"), 0x9E1A1001ull, 26.0, -8.5, 24.0, 56.0, true);
			FVistaShot S2 = FindPelagosBeachShot(Body, Terrain);
			FVistaShot S3 = FindPelagosArchipelagoShot(Body, Terrain, TEXT("3_coral_lagoon_islets"), 0x9E1A3003ull, 28.0, -10.5, 27.0, 46.0, false);
			S3.FovDeg = 64.f;
			FVistaShot S4 = FindPelagosLagoonBayShot(Body, Terrain);
			FVistaShot S5 = FindPelagosIslandRidgeShot(Body, Terrain);
			FVistaShot S6 = FindPelagosAerialPanoramaShot(Body, Terrain, S1.bFound ? S1 : S5);
			OutPlan.Add(MoveTemp(S1));
			OutPlan.Add(MoveTemp(S2));
			OutPlan.Add(MoveTemp(S3));
			OutPlan.Add(MoveTemp(S4));
			OutPlan.Add(MoveTemp(S5));
			OutPlan.Add(MoveTemp(S6));
		}
		else if (Arch == EPlanetArchetype::Desert)
		{
			FVistaShot S1 = FindDesertDuneSeaShot(Body, Terrain, TEXT("1_golden_dune_sea"), 0xD41001ull, 30.0, -9.5, 60.f, 14.5, 84.0, true);
			if (!S1.bFound)
			{
				S1 = FindDryHeroShot(Body, Terrain, TEXT("1_golden_dune_sea"));
				S1.CamAboveGroundM = 30.0;
				S1.PitchDeg = -9.5;
				S1.SunElevDeg = 14.5;
				S1.SunAzimuthOffsetDeg = 84.0;
			}
			FVistaShot S2 = FindDesertMesaShot(Body, Terrain);
			if (!S2.bFound)
			{
				S2 = FindDryHeroShot(Body, Terrain, TEXT("2_redrock_mesa_buttes"));
				S2.bShowShip = false;
				S2.CamAboveGroundM = 9.0;
				S2.PitchDeg = 3.0;
				S2.FovDeg = 60.f;
				S2.SunElevDeg = 20.0;
				S2.SunAzimuthOffsetDeg = 122.0;
			}
			FVistaShot S3 = FindDesertSlotCanyonShot(Body, Terrain);
			FVistaShot S4 = FindDesertDuneSeaShot(Body, Terrain, TEXT("4_dune_crest_shadows"), 0xD44004ull, 38.0, -11.5, 58.f, 13.5, 90.0, false);
			if (!S4.bFound)
			{
				S4 = FindLowFeatureShot(Body, Terrain, TEXT("4_dune_crest_shadows"), 0xD44004ull, false);
				S4.CamAboveGroundM = 38.0;
				S4.PitchDeg = -11.5;
				S4.SunElevDeg = 13.5;
				S4.SunAzimuthOffsetDeg = 90.0;
			}
			FVistaShot S5 = FindDesertQuiverOasisShot(Body, Terrain);
			if (!S5.bFound)
			{
				S5 = FindLowFeatureShot(Body, Terrain, TEXT("5_quiver_rocky_oasis"), 0xD45005ull, false);
				S5.CamAboveGroundM = 3.6;
				S5.PitchDeg = 1.5;
				S5.FovDeg = 58.f;
				S5.SunElevDeg = 18.0;
				S5.SunAzimuthOffsetDeg = 112.0;
			}
			FVistaShot S6 = MakeHighPanoramaShot(S2.bFound ? S2 : S1, Terrain);
			S6.SunElevDeg = 15.0;
			S6.SunAzimuthOffsetDeg = 76.0;
			S6.PitchDeg = -11.0;
			S6.Summary = FString::Printf(TEXT("%.1f km desert dune-sea & canyon panorama"), S6.CamAboveGroundM * 0.001);
			OutPlan.Add(MoveTemp(S1));
			OutPlan.Add(MoveTemp(S2));
			OutPlan.Add(MoveTemp(S3));
			OutPlan.Add(MoveTemp(S4));
			OutPlan.Add(MoveTemp(S5));
			OutPlan.Add(MoveTemp(S6));
		}
		else if (Arch == EPlanetArchetype::Volcanic)
		{
			FVistaShot S1 = FindVolcanicLavaFissureShot(Body, Terrain, TEXT("1_lava_rille_valley"), 0xC11001ull, 11.0, -6.0, 14.0, 66.0, true);
			FVistaShot S2 = FindVolcanicCalderaRimShot(Body, Terrain);
			FVistaShot S3 = FindVolcanicObsidianPlainShot(Body, Terrain);
			FVistaShot S4 = FindVolcanicLavaFissureShot(Body, Terrain, TEXT("4_magma_canyon_overlook"), 0xC14004ull, 16.0, -9.5, 15.0, -64.0, false);
			S4.FovDeg = 62.f;
			FVistaShot S5 = FindDryHeroShot(Body, Terrain, TEXT("5_volcanic_spire_ridge"));
			S5.bShowShip = false;
			S5.CamAboveGroundM = 10.0;
			S5.PitchDeg = 2.0;
			S5.FovDeg = 60.f;
			S5.SunElevDeg = 14.5;
			S5.SunAzimuthOffsetDeg = 76.0;
			FVistaShot S6 = MakeHighPanoramaShot(S2.bFound ? S2 : S1, Terrain);
			S6.SunElevDeg = 17.0;
			S6.SunAzimuthOffsetDeg = 74.0;
			S6.PitchDeg = -10.5;
			S6.Summary = FString::Printf(TEXT("%.1f km volcanic caldera panorama"), S6.CamAboveGroundM * 0.001);
			OutPlan.Add(MoveTemp(S1));
			OutPlan.Add(MoveTemp(S2));
			OutPlan.Add(MoveTemp(S3));
			OutPlan.Add(MoveTemp(S4));
			OutPlan.Add(MoveTemp(S5));
			OutPlan.Add(MoveTemp(S6));
		}
		else if (Arch == EPlanetArchetype::IceMoon)
		{
			FVistaShot S1 = FindDryHeroShot(Body, Terrain, TEXT("1_glacial_ice_ridges"));
			S1.SunElevDeg = 15.0;
			S1.SunAzimuthOffsetDeg = 76.0;
			FVistaShot S2 = FindCanyonOrBasinRimShot(Terrain, TEXT("2_crevasse_chasm_rim"), 0x1C2002ull, 14.0);
			S2.PitchDeg = -12.5;
			S2.SunElevDeg = 15.0;
			S2.SunAzimuthOffsetDeg = 64.0;
			FVistaShot S3 = FindAirlessBoulderFieldShot(Body, Terrain, TEXT("3_ice_boulder_field"), 0x1C3003ull, 15.0, -74.0);
			if (!S3.bFound)
			{
				S3 = FindLowFeatureShot(Body, Terrain, TEXT("3_ice_boulder_field"), 0x1C3003ull, false);
				S3.CamAboveGroundM = 3.2;
				S3.PitchDeg = 1.0;
				S3.SunElevDeg = 15.0;
				S3.SunAzimuthOffsetDeg = -74.0;
			}
			FVistaShot S4 = FindAirlessCraterRimShot(Body, Terrain, TEXT("4_impact_ice_crater"), 0x1C4004ull, 18.0, -9.5, 15.0, 70.0, false);
			S4.FovDeg = 64.f;
			FVistaShot S5 = FindIcePressureRidgeShot(Body, Terrain);
			FVistaShot S6 = MakeAirlessHighPanoramaShot(S2.bFound ? S2 : S1, Terrain, TEXT("6_high_ridge_horizon"), 15.0, 78.0);
			OutPlan.Add(MoveTemp(S1));
			OutPlan.Add(MoveTemp(S2));
			OutPlan.Add(MoveTemp(S3));
			OutPlan.Add(MoveTemp(S4));
			OutPlan.Add(MoveTemp(S5));
			OutPlan.Add(MoveTemp(S6));
		}
		else
		{
			// Pale (Moon) & airless/default worlds: terraced craters, sinuous lunar rilles, boulder fields & horizon.
			FVistaShot S1 = FindAirlessCraterRimShot(Body, Terrain, TEXT("1_crater_rim_horizon"), 0x1A1001ull, 3.5, 2.5, 15.0, 76.0, true);
			S1.FovDeg = 60.f;
			FVistaShot S2 = FindLunarRilleShot(Body, Terrain);
			FVistaShot S3 = FindAirlessBoulderFieldShot(Body, Terrain, TEXT("3_regolith_boulder_field"), 0x1A3003ull, 15.0, -74.0);
			if (!S3.bFound)
			{
				S3 = FindLowFeatureShot(Body, Terrain, TEXT("3_regolith_boulder_field"), 0x1A3003ull, false);
				S3.CamAboveGroundM = 3.2;
				S3.PitchDeg = 1.0;
				S3.SunElevDeg = 15.0;
				S3.SunAzimuthOffsetDeg = -74.0;
			}
			FVistaShot S4 = FindAirlessCraterRimShot(Body, Terrain, TEXT("4_terraced_crater_basin"), 0x1A4004ull, 24.0, -10.0, 14.5, 68.0, false);
			S4.FovDeg = 64.f;
			FVistaShot S5 = FindDryHeroShot(Body, Terrain, TEXT("5_lunar_highland_massif"));
			S5.bShowShip = false;
			S5.CamAboveGroundM = 6.0;
			S5.PitchDeg = 4.0;
			S5.SunElevDeg = 14.5;
			S5.SunAzimuthOffsetDeg = 74.0;
			FVistaShot S6 = MakeAirlessHighPanoramaShot(S4.bFound ? S4 : S1, Terrain, TEXT("6_high_ridge_horizon"), 15.0, 78.0);
			OutPlan.Add(MoveTemp(S1));
			OutPlan.Add(MoveTemp(S2));
			OutPlan.Add(MoveTemp(S3));
			OutPlan.Add(MoveTemp(S4));
			OutPlan.Add(MoveTemp(S5));
			OutPlan.Add(MoveTemp(S6));
		}
	}

	// Builds camera/lighting metadata templates for the 6 shots without running any sphere search,
	// used when -VistaReusePins loads pinned spherical (CamDir, LookFlat) landmark vectors.
	void BuildVistaShotTemplates(const APlanetActor* Body, TArray<FVistaShot>& OutPlan)
	{
		OutPlan.Reset();
		const EPlanetArchetype Arch = Body->Visual().Archetype;

		auto MakeTpl = [](const TCHAR* ShotName, const double AboveM, const double Pitch, const float Fov,
			const double SunElev, const double SunAz, const bool bShip)
		{
			FVistaShot Tpl;
			Tpl.Name = ShotName;
			Tpl.CamAboveGroundM = AboveM;
			Tpl.PitchDeg = Pitch;
			Tpl.FovDeg = Fov;
			Tpl.SunElevDeg = SunElev;
			Tpl.SunAzimuthOffsetDeg = SunAz;
			Tpl.bShowShip = bShip;
			return Tpl;
		};

		if (Arch == EPlanetArchetype::Earthlike)
		{
			OutPlan.Add(MakeTpl(TEXT("1_valley_mountains"), 2.6, 5.0, 58.f, 15.5, 74.0, true));
			OutPlan.Add(MakeTpl(TEXT("2_forest_meadow_edge"), 5.5, 3.5, 60.f, 18.0, 52.0, false));
			OutPlan.Add(MakeTpl(TEXT("3_lake_basin"), 8.5, -3.0, 62.f, 24.0, 58.0, false));
			OutPlan.Add(MakeTpl(TEXT("4_river_valley"), 6.0, -4.5, 62.f, 16.0, 58.0, false));
			OutPlan.Add(MakeTpl(TEXT("5_coast_cliffs"), 6.5, -1.5, 62.f, 22.0, -64.0, false));
			OutPlan.Add(MakeTpl(TEXT("6_high_panorama"), 1450.0, -9.5, 68.f, 22.0, 74.0, false));
		}
		else if (Arch == EPlanetArchetype::Alpine)
		{
			OutPlan.Add(MakeTpl(TEXT("1_snowy_alpine_peaks"), 2.6, 5.0, 58.f, 17.0, 72.0, true));
			OutPlan.Add(MakeTpl(TEXT("2_boreal_conifer_valley"), 5.5, 3.5, 60.f, 18.5, 56.0, false));
			OutPlan.Add(MakeTpl(TEXT("3_glacial_tarn_lake"), 8.5, -3.0, 62.f, 24.0, 58.0, false));
			OutPlan.Add(MakeTpl(TEXT("4_glacial_river_gorge"), 6.0, -4.5, 62.f, 17.0, 58.0, false));
			OutPlan.Add(MakeTpl(TEXT("5_alpine_fjord_cliffs"), 6.5, -1.5, 62.f, 21.0, -64.0, false));
			OutPlan.Add(MakeTpl(TEXT("6_high_panorama"), 1450.0, -9.5, 68.f, 22.0, 74.0, false));
		}
		else if (Arch == EPlanetArchetype::Ocean)
		{
			OutPlan.Add(MakeTpl(TEXT("1_archipelago_atoll"), 26.0, -8.5, 62.f, 24.0, 56.0, true));
			OutPlan.Add(MakeTpl(TEXT("2_tropical_beach_closeup"), 4.5, -2.0, 58.f, 22.0, 62.0, false));
			OutPlan.Add(MakeTpl(TEXT("3_coral_lagoon_islets"), 28.0, -10.5, 64.f, 27.0, 46.0, false));
			OutPlan.Add(MakeTpl(TEXT("4_volcanic_seastack_cove"), 24.0, -7.5, 62.f, 24.0, -56.0, false));
			OutPlan.Add(MakeTpl(TEXT("5_island_ridge_overlook"), 30.0, -10.0, 64.f, 23.0, 68.0, false));
			OutPlan.Add(MakeTpl(TEXT("6_archipelago_panorama"), 380.0, -16.5, 68.f, 29.0, 54.0, false));
		}
		else if (Arch == EPlanetArchetype::Desert)
		{
			OutPlan.Add(MakeTpl(TEXT("1_golden_dune_sea"), 30.0, -9.5, 60.f, 14.5, 84.0, true));
			OutPlan.Add(MakeTpl(TEXT("2_redrock_mesa_buttes"), 9.0, 3.0, 60.f, 20.0, 122.0, false));
			OutPlan.Add(MakeTpl(TEXT("3_slot_canyon_rim"), 12.0, -2.0, 62.f, 18.0, 60.0, false));
			OutPlan.Add(MakeTpl(TEXT("4_dune_crest_shadows"), 38.0, -11.5, 58.f, 13.5, 90.0, false));
			OutPlan.Add(MakeTpl(TEXT("5_quiver_rocky_oasis"), 3.6, 1.5, 58.f, 18.0, 112.0, false));
			OutPlan.Add(MakeTpl(TEXT("6_high_panorama"), 1400.0, -11.0, 68.f, 15.0, 76.0, false));
		}
		else if (Arch == EPlanetArchetype::Volcanic)
		{
			OutPlan.Add(MakeTpl(TEXT("1_lava_rille_valley"), 11.0, -6.0, 60.f, 14.0, 66.0, true));
			OutPlan.Add(MakeTpl(TEXT("2_basalt_caldera_rim"), 30.0, -11.5, 64.f, 16.0, 58.0, false));
			OutPlan.Add(MakeTpl(TEXT("3_obsidian_boulder_plain"), 3.0, 3.5, 58.f, 13.0, 72.0, false));
			OutPlan.Add(MakeTpl(TEXT("4_magma_canyon_overlook"), 16.0, -9.5, 62.f, 15.0, -64.0, false));
			OutPlan.Add(MakeTpl(TEXT("5_volcanic_spire_ridge"), 10.0, 2.0, 60.f, 14.5, 76.0, false));
			OutPlan.Add(MakeTpl(TEXT("6_high_panorama"), 1400.0, -10.5, 68.f, 17.0, 74.0, false));
		}
		else if (Arch == EPlanetArchetype::IceMoon)
		{
			OutPlan.Add(MakeTpl(TEXT("1_glacial_ice_ridges"), 3.2, 4.0, 58.f, 15.0, 76.0, true));
			OutPlan.Add(MakeTpl(TEXT("2_crevasse_chasm_rim"), 14.0, -12.5, 62.f, 15.0, 64.0, false));
			OutPlan.Add(MakeTpl(TEXT("3_ice_boulder_field"), 3.2, 1.0, 58.f, 15.0, -74.0, false));
			OutPlan.Add(MakeTpl(TEXT("4_impact_ice_crater"), 18.0, -9.5, 64.f, 15.0, 70.0, false));
			OutPlan.Add(MakeTpl(TEXT("5_tectonic_pressure_ridge"), 13.0, -12.0, 62.f, 16.5, 76.0, false));
			OutPlan.Add(MakeTpl(TEXT("6_high_ridge_horizon"), 1400.0, -10.0, 68.f, 15.0, 78.0, false));
		}
		else
		{
			OutPlan.Add(MakeTpl(TEXT("1_crater_rim_horizon"), 3.5, 2.5, 60.f, 15.0, 76.0, true));
			OutPlan.Add(MakeTpl(TEXT("2_sinuous_lunar_rille"), 12.0, -10.5, 62.f, 12.5, 72.0, false));
			OutPlan.Add(MakeTpl(TEXT("3_regolith_boulder_field"), 3.2, 1.0, 58.f, 15.0, -74.0, false));
			OutPlan.Add(MakeTpl(TEXT("4_terraced_crater_basin"), 24.0, -10.0, 64.f, 14.5, 68.0, false));
			OutPlan.Add(MakeTpl(TEXT("5_lunar_highland_massif"), 6.0, 4.0, 58.f, 14.5, 74.0, false));
			OutPlan.Add(MakeTpl(TEXT("6_high_ridge_horizon"), 1400.0, -10.0, 68.f, 15.0, 78.0, false));
		}
	}

	FString VistaPinPathFor(const FString& WorldLabel)
	{
		const FString CleanWorld = (WorldLabel.IsEmpty() || WorldLabel == TEXT("home")) ? TEXT("arden") : WorldLabel;
		const FString PinDir = FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir() / TEXT("Shots"));
		return PinDir / FString::Printf(TEXT("vista_pins_%s.txt"), *CleanWorld);
	}

	bool SaveVistaPins(const FString& PinPath, const FString& WorldLabel, const TArray<FVistaShot>& Plan)
	{
		const FString CleanWorld = (WorldLabel.IsEmpty() || WorldLabel == TEXT("home")) ? TEXT("arden") : WorldLabel;
		FString Text = FString::Printf(TEXT("# vista_pins v1 world=%s\n# name camX camY camZ lookX lookY lookZ camAboveGroundM\n"), *CleanWorld);
		for (const FVistaShot& Shot : Plan)
		{
			Text += FString::Printf(TEXT("%s %.17g %.17g %.17g %.17g %.17g %.17g %.17g\n"),
				*Shot.Name,
				Shot.CamDir.x, Shot.CamDir.y, Shot.CamDir.z,
				Shot.LookFlat.x, Shot.LookFlat.y, Shot.LookFlat.z,
				Shot.CamAboveGroundM);
		}
		IFileManager::Get().MakeDirectory(*FPaths::GetPath(PinPath), true);
		return FFileHelper::SaveStringToFile(Text, *PinPath, FFileHelper::EEncodingOptions::ForceUTF8WithoutBOM);
	}

	// Searches for a single named vista shot on Body, using ExistingPlan for panorama anchor fallback.
	bool SearchSingleVistaShot(const APlanetActor* Body, const FString& ShotName, const TArray<FVistaShot>& ExistingPlan, FVistaShot& OutShot)
	{
		const planet::TerrainModel& Terrain = Body->Terrain();
		const EPlanetArchetype Arch = Body->Visual().Archetype;

		auto FindExistingByName = [&ExistingPlan](const TCHAR* TargetName) -> const FVistaShot*
		{
			for (const FVistaShot& Candidate : ExistingPlan)
			{
				if (Candidate.bFound && Candidate.Name.Equals(TargetName, ESearchCase::IgnoreCase))
				{
					return &Candidate;
				}
			}
			return nullptr;
		};

		if (Arch == EPlanetArchetype::Earthlike)
		{
			if (ShotName.Equals(TEXT("1_valley_mountains"), ESearchCase::IgnoreCase))
			{
				OutShot = FindValleyMountainsShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("2_forest_meadow_edge"), ESearchCase::IgnoreCase))
			{
				OutShot = FindForestEdgeShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("3_lake_basin"), ESearchCase::IgnoreCase))
			{
				OutShot = FindLakeBasinShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("4_river_valley"), ESearchCase::IgnoreCase))
			{
				OutShot = FindRiverValleyShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("5_coast_cliffs"), ESearchCase::IgnoreCase))
			{
				OutShot = FindCoastCliffsShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("6_high_panorama"), ESearchCase::IgnoreCase))
			{
				const FVistaShot* Anchor = FindExistingByName(TEXT("1_valley_mountains"));
				if (!Anchor)
				{
					Anchor = FindExistingByName(TEXT("5_coast_cliffs"));
				}
				const FVistaShot FallbackShot = Anchor ? *Anchor : FindValleyMountainsShot(Body, Terrain);
				OutShot = FindHighPanoramaShot(Body, Terrain, FallbackShot);
				return true;
			}
			return false;
		}

		if (Arch == EPlanetArchetype::Alpine)
		{
			if (ShotName.Equals(TEXT("1_snowy_alpine_peaks"), ESearchCase::IgnoreCase))
			{
				OutShot = FindValleyMountainsShot(Body, Terrain);
				OutShot.Name = TEXT("1_snowy_alpine_peaks");
				OutShot.SunElevDeg = 17.0;
				OutShot.SunAzimuthOffsetDeg = 72.0;
				return true;
			}
			if (ShotName.Equals(TEXT("2_boreal_conifer_valley"), ESearchCase::IgnoreCase))
			{
				OutShot = FindForestEdgeShot(Body, Terrain);
				OutShot.Name = TEXT("2_boreal_conifer_valley");
				OutShot.SunElevDeg = 18.5;
				OutShot.SunAzimuthOffsetDeg = 56.0;
				return true;
			}
			if (ShotName.Equals(TEXT("3_glacial_tarn_lake"), ESearchCase::IgnoreCase))
			{
				OutShot = FindLakeBasinShot(Body, Terrain);
				OutShot.Name = TEXT("3_glacial_tarn_lake");
				return true;
			}
			if (ShotName.Equals(TEXT("4_glacial_river_gorge"), ESearchCase::IgnoreCase))
			{
				OutShot = FindRiverValleyShot(Body, Terrain);
				OutShot.Name = TEXT("4_glacial_river_gorge");
				OutShot.SunElevDeg = 17.0;
				return true;
			}
			if (ShotName.Equals(TEXT("5_alpine_fjord_cliffs"), ESearchCase::IgnoreCase))
			{
				OutShot = FindCoastCliffsShot(Body, Terrain);
				OutShot.Name = TEXT("5_alpine_fjord_cliffs");
				OutShot.SunElevDeg = 21.0;
				return true;
			}
			if (ShotName.Equals(TEXT("6_high_panorama"), ESearchCase::IgnoreCase))
			{
				const FVistaShot* Anchor = FindExistingByName(TEXT("1_snowy_alpine_peaks"));
				if (!Anchor)
				{
					Anchor = FindExistingByName(TEXT("5_alpine_fjord_cliffs"));
				}
				const FVistaShot FallbackShot = Anchor ? *Anchor : FindValleyMountainsShot(Body, Terrain);
				OutShot = FindHighPanoramaShot(Body, Terrain, FallbackShot);
				return true;
			}
			return false;
		}

		if (Arch == EPlanetArchetype::Ocean)
		{
			if (ShotName.Equals(TEXT("1_archipelago_atoll"), ESearchCase::IgnoreCase))
			{
				OutShot = FindPelagosArchipelagoShot(Body, Terrain, TEXT("1_archipelago_atoll"), 0x9E1A1001ull, 26.0, -8.5, 24.0, 56.0, true);
				return true;
			}
			if (ShotName.Equals(TEXT("2_tropical_beach_closeup"), ESearchCase::IgnoreCase))
			{
				OutShot = FindPelagosBeachShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("3_coral_lagoon_islets"), ESearchCase::IgnoreCase))
			{
				OutShot = FindPelagosArchipelagoShot(Body, Terrain, TEXT("3_coral_lagoon_islets"), 0x9E1A3003ull, 28.0, -10.5, 27.0, 46.0, false);
				OutShot.FovDeg = 64.f;
				return true;
			}
			if (ShotName.Equals(TEXT("4_volcanic_seastack_cove"), ESearchCase::IgnoreCase))
			{
				OutShot = FindPelagosLagoonBayShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("5_island_ridge_overlook"), ESearchCase::IgnoreCase))
			{
				OutShot = FindPelagosIslandRidgeShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("6_archipelago_panorama"), ESearchCase::IgnoreCase))
			{
				const FVistaShot* Anchor = FindExistingByName(TEXT("1_archipelago_atoll"));
				const FVistaShot FallbackShot = Anchor ? *Anchor : FindPelagosIslandRidgeShot(Body, Terrain);
				OutShot = FindPelagosAerialPanoramaShot(Body, Terrain, FallbackShot);
				return true;
			}
			return false;
		}

		if (Arch == EPlanetArchetype::Desert)
		{
			if (ShotName.Equals(TEXT("1_golden_dune_sea"), ESearchCase::IgnoreCase))
			{
				OutShot = FindDesertDuneSeaShot(Body, Terrain, TEXT("1_golden_dune_sea"), 0xD41001ull, 30.0, -9.5, 60.f, 14.5, 84.0, true);
				if (!OutShot.bFound)
				{
					OutShot = FindDryHeroShot(Body, Terrain, TEXT("1_golden_dune_sea"));
					OutShot.CamAboveGroundM = 30.0;
					OutShot.PitchDeg = -9.5;
					OutShot.SunElevDeg = 14.5;
					OutShot.SunAzimuthOffsetDeg = 84.0;
				}
				return true;
			}
			if (ShotName.Equals(TEXT("2_redrock_mesa_buttes"), ESearchCase::IgnoreCase))
			{
				OutShot = FindDesertMesaShot(Body, Terrain);
				if (!OutShot.bFound)
				{
					OutShot = FindDryHeroShot(Body, Terrain, TEXT("2_redrock_mesa_buttes"));
					OutShot.bShowShip = false;
					OutShot.CamAboveGroundM = 9.0;
					OutShot.PitchDeg = 3.0;
					OutShot.FovDeg = 60.f;
					OutShot.SunElevDeg = 20.0;
					OutShot.SunAzimuthOffsetDeg = 122.0;
				}
				return true;
			}
			if (ShotName.Equals(TEXT("3_slot_canyon_rim"), ESearchCase::IgnoreCase))
			{
				OutShot = FindDesertSlotCanyonShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("4_dune_crest_shadows"), ESearchCase::IgnoreCase))
			{
				OutShot = FindDesertDuneSeaShot(Body, Terrain, TEXT("4_dune_crest_shadows"), 0xD44004ull, 38.0, -11.5, 58.f, 13.5, 90.0, false);
				if (!OutShot.bFound)
				{
					OutShot = FindLowFeatureShot(Body, Terrain, TEXT("4_dune_crest_shadows"), 0xD44004ull, false);
					OutShot.CamAboveGroundM = 38.0;
					OutShot.PitchDeg = -11.5;
					OutShot.SunElevDeg = 13.5;
					OutShot.SunAzimuthOffsetDeg = 90.0;
				}
				return true;
			}
			if (ShotName.Equals(TEXT("5_quiver_rocky_oasis"), ESearchCase::IgnoreCase))
			{
				OutShot = FindDesertQuiverOasisShot(Body, Terrain);
				if (!OutShot.bFound)
				{
					OutShot = FindLowFeatureShot(Body, Terrain, TEXT("5_quiver_rocky_oasis"), 0xD45005ull, false);
					OutShot.CamAboveGroundM = 3.6;
					OutShot.PitchDeg = 1.5;
					OutShot.FovDeg = 58.f;
					OutShot.SunElevDeg = 18.0;
					OutShot.SunAzimuthOffsetDeg = 112.0;
				}
				return true;
			}
			if (ShotName.Equals(TEXT("6_high_panorama"), ESearchCase::IgnoreCase))
			{
				const FVistaShot* Anchor = FindExistingByName(TEXT("2_redrock_mesa_buttes"));
				if (!Anchor)
				{
					Anchor = FindExistingByName(TEXT("1_golden_dune_sea"));
				}
				const FVistaShot FallbackShot = Anchor ? *Anchor : FindDesertMesaShot(Body, Terrain);
				OutShot = MakeHighPanoramaShot(FallbackShot, Terrain);
				OutShot.SunElevDeg = 15.0;
				OutShot.SunAzimuthOffsetDeg = 76.0;
				OutShot.PitchDeg = -11.0;
				OutShot.Summary = FString::Printf(TEXT("%.1f km desert dune-sea & canyon panorama"), OutShot.CamAboveGroundM * 0.001);
				return true;
			}
			return false;
		}

		if (Arch == EPlanetArchetype::Volcanic)
		{
			if (ShotName.Equals(TEXT("1_lava_rille_valley"), ESearchCase::IgnoreCase))
			{
				OutShot = FindVolcanicLavaFissureShot(Body, Terrain, TEXT("1_lava_rille_valley"), 0xC11001ull, 11.0, -6.0, 14.0, 66.0, true);
				return true;
			}
			if (ShotName.Equals(TEXT("2_basalt_caldera_rim"), ESearchCase::IgnoreCase))
			{
				OutShot = FindVolcanicCalderaRimShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("3_obsidian_boulder_plain"), ESearchCase::IgnoreCase))
			{
				OutShot = FindVolcanicObsidianPlainShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("4_magma_canyon_overlook"), ESearchCase::IgnoreCase))
			{
				OutShot = FindVolcanicLavaFissureShot(Body, Terrain, TEXT("4_magma_canyon_overlook"), 0xC14004ull, 16.0, -9.5, 15.0, -64.0, false);
				OutShot.FovDeg = 62.f;
				return true;
			}
			if (ShotName.Equals(TEXT("5_volcanic_spire_ridge"), ESearchCase::IgnoreCase))
			{
				OutShot = FindDryHeroShot(Body, Terrain, TEXT("5_volcanic_spire_ridge"));
				OutShot.bShowShip = false;
				OutShot.CamAboveGroundM = 10.0;
				OutShot.PitchDeg = 2.0;
				OutShot.FovDeg = 60.f;
				OutShot.SunElevDeg = 14.5;
				OutShot.SunAzimuthOffsetDeg = 76.0;
				return true;
			}
			if (ShotName.Equals(TEXT("6_high_panorama"), ESearchCase::IgnoreCase))
			{
				const FVistaShot* Anchor = FindExistingByName(TEXT("2_basalt_caldera_rim"));
				if (!Anchor)
				{
					Anchor = FindExistingByName(TEXT("1_lava_rille_valley"));
				}
				const FVistaShot FallbackShot = Anchor ? *Anchor : FindDryHeroShot(Body, Terrain, TEXT("5_volcanic_spire_ridge"));
				OutShot = MakeHighPanoramaShot(FallbackShot, Terrain);
				OutShot.SunElevDeg = 17.0;
				OutShot.SunAzimuthOffsetDeg = 74.0;
				OutShot.PitchDeg = -10.5;
				OutShot.Summary = FString::Printf(TEXT("%.1f km volcanic caldera panorama"), OutShot.CamAboveGroundM * 0.001);
				return true;
			}
			return false;
		}

		if (Arch == EPlanetArchetype::IceMoon)
		{
			if (ShotName.Equals(TEXT("1_glacial_ice_ridges"), ESearchCase::IgnoreCase))
			{
				OutShot = FindDryHeroShot(Body, Terrain, TEXT("1_glacial_ice_ridges"));
				OutShot.SunElevDeg = 15.0;
				OutShot.SunAzimuthOffsetDeg = 76.0;
				return true;
			}
			if (ShotName.Equals(TEXT("2_crevasse_chasm_rim"), ESearchCase::IgnoreCase))
			{
				OutShot = FindCanyonOrBasinRimShot(Terrain, TEXT("2_crevasse_chasm_rim"), 0x1C2002ull, 14.0);
				OutShot.PitchDeg = -12.5;
				OutShot.SunElevDeg = 15.0;
				OutShot.SunAzimuthOffsetDeg = 64.0;
				return true;
			}
			if (ShotName.Equals(TEXT("3_ice_boulder_field"), ESearchCase::IgnoreCase))
			{
				OutShot = FindAirlessBoulderFieldShot(Body, Terrain, TEXT("3_ice_boulder_field"), 0x1C3003ull, 15.0, -74.0);
				if (!OutShot.bFound)
				{
					OutShot = FindLowFeatureShot(Body, Terrain, TEXT("3_ice_boulder_field"), 0x1C3003ull, false);
					OutShot.CamAboveGroundM = 3.2;
					OutShot.PitchDeg = 1.0;
					OutShot.SunElevDeg = 15.0;
					OutShot.SunAzimuthOffsetDeg = -74.0;
				}
				return true;
			}
			if (ShotName.Equals(TEXT("4_impact_ice_crater"), ESearchCase::IgnoreCase))
			{
				OutShot = FindAirlessCraterRimShot(Body, Terrain, TEXT("4_impact_ice_crater"), 0x1C4004ull, 18.0, -9.5, 15.0, 70.0, false);
				OutShot.FovDeg = 64.f;
				return true;
			}
			if (ShotName.Equals(TEXT("5_tectonic_pressure_ridge"), ESearchCase::IgnoreCase))
			{
				OutShot = FindIcePressureRidgeShot(Body, Terrain);
				return true;
			}
			if (ShotName.Equals(TEXT("6_high_ridge_horizon"), ESearchCase::IgnoreCase))
			{
				const FVistaShot* Anchor = FindExistingByName(TEXT("2_crevasse_chasm_rim"));
				if (!Anchor)
				{
					Anchor = FindExistingByName(TEXT("1_glacial_ice_ridges"));
				}
				const FVistaShot FallbackShot = Anchor ? *Anchor : FindDryHeroShot(Body, Terrain, TEXT("1_glacial_ice_ridges"));
				OutShot = MakeAirlessHighPanoramaShot(FallbackShot, Terrain, TEXT("6_high_ridge_horizon"), 15.0, 78.0);
				return true;
			}
			return false;
		}

		// Pale (Moon) & airless default
		if (ShotName.Equals(TEXT("1_crater_rim_horizon"), ESearchCase::IgnoreCase))
		{
			OutShot = FindAirlessCraterRimShot(Body, Terrain, TEXT("1_crater_rim_horizon"), 0x1A1001ull, 3.5, 2.5, 15.0, 76.0, true);
			OutShot.FovDeg = 60.f;
			return true;
		}
		if (ShotName.Equals(TEXT("2_sinuous_lunar_rille"), ESearchCase::IgnoreCase))
		{
			OutShot = FindLunarRilleShot(Body, Terrain);
			return true;
		}
		if (ShotName.Equals(TEXT("3_regolith_boulder_field"), ESearchCase::IgnoreCase))
		{
			OutShot = FindAirlessBoulderFieldShot(Body, Terrain, TEXT("3_regolith_boulder_field"), 0x1A3003ull, 15.0, -74.0);
			if (!OutShot.bFound)
			{
				OutShot = FindLowFeatureShot(Body, Terrain, TEXT("3_regolith_boulder_field"), 0x1A3003ull, false);
				OutShot.CamAboveGroundM = 3.2;
				OutShot.PitchDeg = 1.0;
				OutShot.SunElevDeg = 15.0;
				OutShot.SunAzimuthOffsetDeg = -74.0;
			}
			return true;
		}
		if (ShotName.Equals(TEXT("4_terraced_crater_basin"), ESearchCase::IgnoreCase))
		{
			OutShot = FindAirlessCraterRimShot(Body, Terrain, TEXT("4_terraced_crater_basin"), 0x1A4004ull, 24.0, -10.0, 14.5, 68.0, false);
			OutShot.FovDeg = 64.f;
			return true;
		}
		if (ShotName.Equals(TEXT("5_lunar_highland_massif"), ESearchCase::IgnoreCase))
		{
			OutShot = FindDryHeroShot(Body, Terrain, TEXT("5_lunar_highland_massif"));
			OutShot.bShowShip = false;
			OutShot.CamAboveGroundM = 6.0;
			OutShot.PitchDeg = 4.0;
			OutShot.SunElevDeg = 14.5;
			OutShot.SunAzimuthOffsetDeg = 74.0;
			return true;
		}
		if (ShotName.Equals(TEXT("6_high_ridge_horizon"), ESearchCase::IgnoreCase))
		{
			const FVistaShot* Anchor = FindExistingByName(TEXT("4_terraced_crater_basin"));
			if (!Anchor)
			{
				Anchor = FindExistingByName(TEXT("1_crater_rim_horizon"));
			}
			const FVistaShot FallbackShot = Anchor ? *Anchor : FindDryHeroShot(Body, Terrain, TEXT("5_lunar_highland_massif"));
			OutShot = MakeAirlessHighPanoramaShot(FallbackShot, Terrain, TEXT("6_high_ridge_horizon"), 15.0, 78.0);
			return true;
		}
		return false;
	}

	bool TryLoadVistaPins(const FString& PinPath, const APlanetActor* Body, const TSet<FString>& RepinShotNames, TArray<FVistaShot>& OutPlan)
	{
		FString FileText;
		if (!FFileHelper::LoadFileToString(FileText, *PinPath))
		{
			return false;
		}

		struct FPinnedLandmark
		{
			planet::Vec3d CamDir{0.0, 0.0, 1.0};
			planet::Vec3d LookFlat{1.0, 0.0, 0.0};
			double CamAboveGroundM = 0.0;
			bool bHasCamAboveGround = false;
		};

		TMap<FString, FPinnedLandmark> PinnedMap;
		TArray<FString> Lines;
		FileText.ParseIntoArrayLines(Lines, true);
		for (const FString& RawLine : Lines)
		{
			const FString Trimmed = RawLine.TrimStartAndEnd();
			if (Trimmed.IsEmpty() || Trimmed.StartsWith(TEXT("#")))
			{
				continue;
			}
			TArray<FString> Tokens;
			Trimmed.ParseIntoArrayWS(Tokens);
			if (Tokens.Num() < 7)
			{
				continue;
			}
			FPinnedLandmark Entry;
			Entry.CamDir = planet::Vec3d(FCString::Atod(*Tokens[1]), FCString::Atod(*Tokens[2]), FCString::Atod(*Tokens[3]));
			Entry.LookFlat = planet::Vec3d(FCString::Atod(*Tokens[4]), FCString::Atod(*Tokens[5]), FCString::Atod(*Tokens[6]));
			if (!FMath::IsFinite(Entry.CamDir.x) || !FMath::IsFinite(Entry.CamDir.y) || !FMath::IsFinite(Entry.CamDir.z)
				|| !FMath::IsFinite(Entry.LookFlat.x) || !FMath::IsFinite(Entry.LookFlat.y) || !FMath::IsFinite(Entry.LookFlat.z))
			{
				continue;
			}
			if (planet::length(Entry.CamDir) < 0.5 || planet::length(Entry.LookFlat) < 0.5)
			{
				continue;
			}
			if (Tokens.Num() >= 8)
			{
				const double ParsedAlt = FCString::Atod(*Tokens[7]);
				if (FMath::IsFinite(ParsedAlt) && ParsedAlt > 0.0)
				{
					Entry.CamAboveGroundM = ParsedAlt;
					Entry.bHasCamAboveGround = true;
				}
			}
			PinnedMap.Add(Tokens[0], Entry);
		}

		BuildVistaShotTemplates(Body, OutPlan);
		const planet::TerrainModel& Terrain = Body->Terrain();
		for (FVistaShot& Shot : OutPlan)
		{
			if (RepinShotNames.Contains(Shot.Name.ToLower()))
			{
				continue;
			}
			const FPinnedLandmark* FoundPin = PinnedMap.Find(Shot.Name);
			if (!FoundPin)
			{
				OutPlan.Reset();
				return false;
			}
			Shot.CamDir = planet::normalized(FoundPin->CamDir);
			const planet::Vec3d OrthoLook = FoundPin->LookFlat - Shot.CamDir * planet::dot(FoundPin->LookFlat, Shot.CamDir);
			if (planet::length(OrthoLook) < 0.1)
			{
				OutPlan.Reset();
				return false;
			}
			Shot.LookFlat = planet::normalized(OrthoLook);
			if (FoundPin->bHasCamAboveGround && Shot.Name.StartsWith(TEXT("6_")))
			{
				const double MinPinAltM = (Body->Visual().Archetype == EPlanetArchetype::Ocean) ? 260.0 : 600.0;
				Shot.CamAboveGroundM = FMath::Max(MinPinAltM, FoundPin->CamAboveGroundM);
			}

			// Re-sample ONLY ground elevation & local diagnostics from current terrain so identical
			// spherical landmarks compare pixel-for-pixel across iterations.
			const planet::TerrainSample At = Terrain.sampleAt(Shot.CamDir);
			Shot.GroundHeightM = At.heightM;
			Shot.LocalSlopeDeg = Terrain.slopeDegAt(Shot.CamDir, 8.0);
			Shot.ForestCover = planet::forestCoverAt(Terrain, Shot.CamDir, At, Shot.LocalSlopeDeg);
			Shot.bFound = true;
			Shot.Summary = TEXT("pinned landmark");
		}
		return !OutPlan.IsEmpty();
	}

	// --- Isolated Super-Close-Up (5..30 m) Tier 2 (TErosion) A/B Hotspot Finders ----------------

	planet::Vec3d ComputeCloseSurfNormal(const planet::TerrainModel& Terrain, const planet::Vec3d& Dir, const double StepM = 3.0)
	{
		const double RadiusM = Terrain.radiusM();
		planet::Vec3d East, North;
		BuildTangentFrame(Dir, East, North);
		const double dE = (Terrain.heightAt(StepAlong(Dir, East, StepM, RadiusM))
			- Terrain.heightAt(StepAlong(Dir, East * -1.0, StepM, RadiusM))) / (2.0 * StepM);
		const double dN = (Terrain.heightAt(StepAlong(Dir, North, StepM, RadiusM))
			- Terrain.heightAt(StepAlong(Dir, North * -1.0, StepM, RadiusM))) / (2.0 * StepM);
		return planet::normalized(Dir - East * dE - North * dN);
	}

	bool PickSunlitAzimuthForCloseTarget(
		const planet::TerrainModel& Terrain,
		const planet::Vec3d& TargetDir,
		const double TargetH,
		const planet::Vec3d& TargetNormal,
		const planet::Vec3d& CamDir,
		const planet::Vec3d& LookFlat,
		const double SunElevDeg,
		const double* CandidateAzDegs,
		const int32 CandidateCount,
		const double MinNormalDot,
		double& OutBestAzDeg,
		double& OutBestDot)
	{
		const double RadiusM = Terrain.radiusM();
		const planet::Vec3d RightPlanet = planet::normalized(planet::cross(LookFlat, CamDir));
		const double ElRad = FMath::DegreesToRadians(SunElevDeg);
		const double ClearTan = FMath::Tan(FMath::DegreesToRadians(FMath::Max(4.0, SunElevDeg - 3.5)));
		static const double ShadowCheckDists[] = {7.0, 16.0, 38.0, 95.0, 220.0, 520.0};

		bool bFound = false;
		OutBestDot = -1.0;
		OutBestAzDeg = CandidateAzDegs[0];
		for (int32 i = 0; i < CandidateCount; ++i)
		{
			const double AzDeg = CandidateAzDegs[i];
			const double AzRad = FMath::DegreesToRadians(AzDeg);
			const planet::Vec3d SunHorizCam = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
			const planet::Vec3d ToSun = planet::normalized(SunHorizCam * FMath::Cos(ElRad) + CamDir * FMath::Sin(ElRad));
			const double NDot = planet::dot(TargetNormal, ToSun);
			if (NDot < MinNormalDot)
			{
				continue;
			}
			const planet::Vec3d SunHorizTarget = planet::normalized(ToSun - TargetDir * planet::dot(ToSun, TargetDir));
			bool bShadowed = false;
			for (const double CheckM : ShadowCheckDists)
			{
				const double H = Terrain.heightAt(StepAlong(TargetDir, SunHorizTarget, CheckM, RadiusM));
				if (H - TargetH > CheckM * ClearTan)
				{
					bShadowed = true;
					break;
				}
			}
			if (bShadowed)
			{
				continue;
			}
			if (!bFound || NDot > OutBestDot)
			{
				bFound = true;
				OutBestDot = NDot;
				OutBestAzDeg = AzDeg;
			}
		}
		return bFound;
	}

	bool BuildCloseUpCameraFrame(
		const planet::TerrainModel& Terrain,
		const planet::Vec3d& CamPosM,
		const planet::Vec3d& TargetPosM,
		const double MinCamAboveM,
		const double MaxCamAboveM,
		const double MaxForestAllowed,
		planet::Vec3d& OutCamDir,
		planet::Vec3d& OutLookFlat,
		double& OutCamAboveM,
		double& OutPitchDeg,
		double& OutCamGroundH)
	{
		const double RadiusM = Terrain.radiusM();
		OutCamDir = planet::normalized(CamPosM);
		const planet::TerrainSample CamAt = Terrain.sampleAt(OutCamDir);
		if (CamAt.underWater() || Terrain.siteAt(OutCamDir) > 0.05)
		{
			return false;
		}
		OutCamGroundH = CamAt.heightM;
		OutCamAboveM = (planet::length(CamPosM) - RadiusM) - CamAt.heightM;
		if (OutCamAboveM < MinCamAboveM || OutCamAboveM > MaxCamAboveM)
		{
			return false;
		}

		// Verify unobstructed line-of-sight and zero blocking trees along the 3D ray.
		static const double CheckTs[] = {0.0, 0.18, 0.36, 0.54, 0.72, 0.86};
		for (const double T : CheckTs)
		{
			const planet::Vec3d P = CamPosM * (1.0 - T) + TargetPosM * T;
			const planet::Vec3d PDir = planet::normalized(P);
			const double PAlt = planet::length(P) - RadiusM;
			const planet::TerrainSample PAt = Terrain.sampleAt(PDir);
			if (PAt.underWater())
			{
				return false;
			}
			const double Clearance = (T < 0.75) ? 1.35 : 0.45;
			if (PAlt < PAt.heightM + Clearance)
			{
				return false;
			}
			if (T <= 0.75)
			{
				const double F = planet::forestCoverAt(Terrain, PDir, PAt, Terrain.slopeDegAt(PDir, 6.0));
				if (F > MaxForestAllowed)
				{
					return false;
				}
			}
		}

		const planet::Vec3d LookVec = planet::normalized(TargetPosM - CamPosM);
		const double SinPitch = FMath::Clamp(planet::dot(LookVec, OutCamDir), -0.90, 0.90);
		OutPitchDeg = FMath::RadiansToDegrees(FMath::Asin(SinPitch));
		const planet::Vec3d Flat = LookVec - OutCamDir * planet::dot(LookVec, OutCamDir);
		if (planet::length(Flat) < 0.08)
		{
			return false;
		}
		OutLookFlat = planet::normalized(Flat);
		return true;
	}

	FVistaShot FindTier2StrataCliffShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("1_strata_cliff");
		Out.FovDeg = 58.f;
		Out.SunElevDeg = 27.0;
		Out.SunAzimuthOffsetDeg = 58.0;
		Out.bShowShip = false;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x71E20101ull + Terrain.params().seed * 193ull;
		double BestScore = -1.0e12;
		static const double SunAzs[] = {62.0, -62.0, 44.0, -44.0, 76.0, -76.0};

		for (int32 Pass = 0; Pass < 2 && !Out.bFound; ++Pass)
		{
			const float MinStrata = (Pass == 0) ? 0.44f : 0.28f;
			const double MinNDot = (Pass == 0) ? 0.36 : 0.24;
			const int32 MaxTries = (Pass == 0) ? 240000 : 120000;
			for (int32 TryIdx = 0; TryIdx < MaxTries; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
				if (Terrain.siteAt(Dir) > 0.05) continue;
				const planet::TerrainSample At = Terrain.sampleAt(Dir);
				if (At.underWater() || At.stampWeight < 0.58f || At.strataMask < MinStrata) continue;
				if (At.heightM < 220.0 || At.heightM > 1850.0) continue;
				if (Pass == 0 && (At.talusMask > At.strataMask * 0.75f || At.flowMask > 0.28f || At.wearMask > 0.30f)) continue;

				const double Slope6 = Terrain.slopeDegAt(Dir, 6.0);
				if (Slope6 < 30.0 || Slope6 > 62.0) continue;
				const planet::GroundMix Mix = planet::groundMixAt(Terrain, Dir, At, Slope6);
				if (Mix.snow > 0.10) continue;
				const double Forest = planet::forestCoverAt(Terrain, Dir, At, Slope6);
				if (Forest > 0.05) continue;

				const planet::Vec3d SurfN = ComputeCloseSurfNormal(Terrain, Dir, 4.0);
				const planet::Vec3d OutHorizRaw = SurfN - Dir * planet::dot(SurfN, Dir);
				if (planet::length(OutHorizRaw) < 0.22) continue;
				const planet::Vec3d OutHoriz = planet::normalized(OutHorizRaw);
				const planet::Vec3d Uphill = OutHoriz * -1.0;
				const planet::Vec3d SideDir = planet::normalized(planet::cross(Dir, OutHoriz));

				const planet::TerrainSample Up1 = Terrain.sampleAt(StepAlong(Dir, Uphill, 9.0, RadiusM));
				const planet::TerrainSample Dn1 = Terrain.sampleAt(StepAlong(Dir, OutHoriz, 9.0, RadiusM));
				const double AvgStrata = (static_cast<double>(At.strataMask) + Up1.strataMask + Dn1.strataMask) / 3.0;
				if (Pass == 0 && AvgStrata < 0.36) continue;

				const planet::Vec3d TargetPosM = Dir * (RadiusM + At.heightM);
				const planet::Vec3d CamOffsetHoriz = planet::normalized(OutHoriz * 0.90 + SideDir * 0.44);
				const planet::Vec3d CamPosM = TargetPosM + CamOffsetHoriz * 23.0 + Dir * 1.0;

				planet::Vec3d CamDir, LookFlat;
				double CamAboveM = 0.0, PitchDeg = 0.0, CamGroundH = 0.0;
				if (!BuildCloseUpCameraFrame(Terrain, CamPosM, TargetPosM, 2.8, 65.0, 0.06,
						CamDir, LookFlat, CamAboveM, PitchDeg, CamGroundH))
				{
					continue;
				}
				if (PitchDeg < -10.0 || PitchDeg > 22.0) continue;

				double BestAz = 58.0, BestNDot = 0.0;
				if (!PickSunlitAzimuthForCloseTarget(Terrain, Dir, At.heightM, SurfN, CamDir, LookFlat,
						Out.SunElevDeg, SunAzs, UE_ARRAY_COUNT(SunAzs), MinNDot, BestAz, BestNDot))
				{
					continue;
				}

				const double DistM = planet::length(TargetPosM - CamPosM);
				const double SlopeFit = 1.0 - FMath::Clamp(FMath::Abs(Slope6 - 44.0) / 16.0, 0.0, 1.0);
				const double Score = static_cast<double>(At.strataMask) * 700.0
					+ AvgStrata * 460.0
					+ SlopeFit * 240.0
					+ BestNDot * 190.0
					+ static_cast<double>(At.stampWeight) * 140.0
					- static_cast<double>(At.wearMask) * 420.0
					- static_cast<double>(At.talusMask) * 200.0
					- static_cast<double>(At.flowMask) * 180.0;

				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = CamDir;
					Out.LookFlat = LookFlat;
					Out.CamAboveGroundM = CamAboveM;
					Out.PitchDeg = PitchDeg;
					Out.SunAzimuthOffsetDeg = BestAz;
					Out.bFound = true;
					Out.GroundHeightM = At.heightM;
					Out.LocalSlopeDeg = Slope6;
					Out.ForestCover = Forest;
					Out.PeakRelHeightM = DistM;
					Out.Summary = FString::Printf(
						TEXT("Strata cliff %.1fm away (strata=%.2f avg=%.2f talus=%.2f flow=%.2f wear=%.2f slope=%.1f deg pitch=%.1f)"),
						DistM, At.strataMask, AvgStrata, At.talusMask, At.flowMask, At.wearMask, Slope6, PitchDeg);
				}
			}
		}
		(void)Body;
		return Out;
	}

	FVistaShot FindTier2TalusScreeShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("2_talus_scree");
		Out.FovDeg = 58.f;
		Out.SunElevDeg = 28.0;
		Out.SunAzimuthOffsetDeg = 54.0;
		Out.bShowShip = false;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x71E20202ull + Terrain.params().seed * 271ull;
		double BestScore = -1.0e12;
		static const double SunAzs[] = {58.0, -58.0, 42.0, -42.0};

		for (int32 TryIdx = 0; TryIdx < 220000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
			if (Terrain.siteAt(Dir) > 0.05) continue;
			const planet::TerrainSample At = Terrain.sampleAt(Dir);
			// Pure cliff-base talus apron (strictly exclude overlapping wet flow gullies & wear crests!).
			if (At.underWater() || At.stampWeight < 0.65f || At.talusMask < 0.56f) continue;
			if (At.flowMask > 0.22f || At.wearMask > 0.30f) continue;
			if (At.heightM < 200.0 || At.heightM > 1300.0) continue;

			// 23..35 deg: classic rocky scree angle-of-repose above dense meadow grass carpet!
			const double Slope6 = Terrain.slopeDegAt(Dir, 6.0);
			if (Slope6 < 23.0 || Slope6 > 35.0) continue;
			const planet::GroundMix Mix = planet::groundMixAt(Terrain, Dir, At, Slope6);
			if (Mix.snow > 0.05) continue;
			const double Forest = planet::forestCoverAt(Terrain, Dir, At, Slope6);
			if (Forest > 0.04) continue;

			const planet::Vec3d SurfN = ComputeCloseSurfNormal(Terrain, Dir, 4.0);
			const planet::Vec3d DownRaw = SurfN - Dir * planet::dot(SurfN, Dir);
			if (planet::length(DownRaw) < 0.20) continue;
			const planet::Vec3d DownDir = planet::normalized(DownRaw);
			const planet::Vec3d SideDir = planet::normalized(planet::cross(Dir, DownDir));
			const planet::Vec3d UpSlopeDir = DownDir * -1.0;

			// Verify steeper cliff foot uphill and clean talus-to-turf apron edge downhill or flanking.
			const planet::Vec3d UphillDir = StepAlong(Dir, UpSlopeDir, 20.0, RadiusM);
			const double UphillSlope = Terrain.slopeDegAt(UphillDir, 8.0);
			const planet::TerrainSample DownSample = Terrain.sampleAt(StepAlong(Dir, DownDir, 18.0, RadiusM));
			const planet::TerrainSample SideL = Terrain.sampleAt(StepAlong(Dir, SideDir, 14.0, RadiusM));
			const planet::TerrainSample SideR = Terrain.sampleAt(StepAlong(Dir, SideDir * -1.0, 14.0, RadiusM));
			const double MinAdjTalus = FMath::Min3(DownSample.talusMask, SideL.talusMask, SideR.talusMask);
			const double ApronEdge = FMath::Max(0.0, static_cast<double>(At.talusMask) - MinAdjTalus);
			if (UphillSlope < 26.0) continue;

			// Aim slightly across & up the talus scree fan so 3D perspective shows scree spilling from cliff foot onto turf!
			const planet::Vec3d AimDir = StepAlong(Dir, UpSlopeDir, 4.0, RadiusM);
			const double AimH = Terrain.heightAt(AimDir);
			const planet::Vec3d TargetPosM = AimDir * (RadiusM + AimH + 0.8);
			const planet::Vec3d CamOffsetDir = planet::normalized(DownDir * 0.84 + SideDir * 0.54);
			const planet::Vec3d CamGroundDir = StepAlong(Dir, CamOffsetDir, 17.0, RadiusM);
			const double CamGroundH = Terrain.heightAt(CamGroundDir);
			const planet::Vec3d CamPosM = CamGroundDir * (RadiusM + CamGroundH + 3.4);

			planet::Vec3d CamDir, LookFlat;
			double CamAboveM = 0.0, PitchDeg = 0.0, OutGroundH = 0.0;
			if (!BuildCloseUpCameraFrame(Terrain, CamPosM, TargetPosM, 2.6, 12.0, 0.05,
					CamDir, LookFlat, CamAboveM, PitchDeg, OutGroundH))
			{
				continue;
			}
			if (PitchDeg < -2.0 || PitchDeg > 20.0) continue;

			double BestAz = 54.0, BestNDot = 0.0;
			if (!PickSunlitAzimuthForCloseTarget(Terrain, Dir, At.heightM, SurfN, CamDir, LookFlat,
					Out.SunElevDeg, SunAzs, UE_ARRAY_COUNT(SunAzs), 0.42, BestAz, BestNDot))
			{
				continue;
			}

			const double DistM = planet::length(TargetPosM - CamPosM);
			const double SlopeFit = 1.0 - FMath::Clamp(FMath::Abs(Slope6 - 27.0) / 8.0, 0.0, 1.0);
			const double Score = static_cast<double>(At.talusMask) * 720.0
				+ ApronEdge * 420.0
				+ FMath::Clamp(UphillSlope - 24.0, 0.0, 26.0) * 10.0
				+ SlopeFit * 220.0
				+ BestNDot * 170.0
				+ static_cast<double>(At.stampWeight) * 140.0
				- static_cast<double>(At.flowMask) * 320.0
				- static_cast<double>(At.wearMask) * 200.0;

			if (Score > BestScore)
			{
				BestScore = Score;
				Out.CamDir = CamDir;
				Out.LookFlat = LookFlat;
				Out.CamAboveGroundM = CamAboveM;
				Out.PitchDeg = PitchDeg;
				Out.SunAzimuthOffsetDeg = BestAz;
				Out.bFound = true;
				Out.GroundHeightM = At.heightM;
				Out.LocalSlopeDeg = Slope6;
				Out.ForestCover = Forest;
				Out.PeakRelHeightM = DistM;
				Out.Summary = FString::Printf(
					TEXT("Talus apron %.1fm away (talus=%.2f edge=%.2f upSlope=%.0f flow=%.2f wear=%.2f slope=%.1f deg pitch=%.1f)"),
					DistM, At.talusMask, ApronEdge, UphillSlope, At.flowMask, At.wearMask, Slope6, PitchDeg);
			}
		}
		(void)Body;
		return Out;
	}

	FVistaShot FindTier2FlowGullyShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("3_flow_gully");
		Out.FovDeg = 56.f;
		Out.SunElevDeg = 44.0;
		Out.SunAzimuthOffsetDeg = 28.0;
		Out.bShowShip = false;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x71E20303ull + Terrain.params().seed * 353ull;
		double BestScore = -1.0e12;
		static const double SunAzs[] = {24.0, -24.0, 45.0, -45.0, 0.0, 62.0, -62.0};

		for (int32 Pass = 0; Pass < 2 && !Out.bFound; ++Pass)
		{
			const float MinFlow = (Pass == 0) ? 0.56f : 0.44f;
			const float MaxTalus = (Pass == 0) ? 0.44f : 0.62f;
			const float MaxWear = (Pass == 0) ? 0.30f : 0.45f;
			const double MinSlope = (Pass == 0) ? 17.0 : 12.0;
			const double MinConcav = (Pass == 0) ? 0.80 : 0.45;
			const double MinContrast = (Pass == 0) ? 0.18 : 0.10;
			const double MinPitch = (Pass == 0) ? -10.0 : -22.0;
			const double MinNDot = (Pass == 0) ? 0.52 : 0.34;
			const int32 MaxTries = (Pass == 0) ? 260000 : 140000;

			for (int32 TryIdx = 0; TryIdx < MaxTries; ++TryIdx)
			{
				const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
				if (Terrain.siteAt(Dir) > 0.05) continue;
				const planet::TerrainSample At = Terrain.sampleAt(Dir);
				if (At.underWater() || At.riverDistanceM < 45.0 || At.stampWeight < 0.60f || At.flowMask < MinFlow) continue;
				if (At.talusMask > MaxTalus || At.wearMask > MaxWear) continue;
				if (At.heightM < 180.0 || At.heightM > 1550.0) continue;

				const double Slope8 = Terrain.slopeDegAt(Dir, 8.0);
				if (Slope8 < MinSlope || Slope8 > 42.0) continue;
				const planet::GroundMix Mix = planet::groundMixAt(Terrain, Dir, At, Slope8);
				if (Mix.snow > 0.06) continue;
				const double Forest = planet::forestCoverAt(Terrain, Dir, At, Slope8);
				if (Forest > 0.05) continue;

				const planet::Vec3d SurfN = ComputeCloseSurfNormal(Terrain, Dir, 5.0);
				const planet::Vec3d DownRaw = SurfN - Dir * planet::dot(SurfN, Dir);
				if (planet::length(DownRaw) < 0.16) continue;
				const planet::Vec3d DownDir = planet::normalized(DownRaw);
				const planet::Vec3d SideDir = planet::normalized(planet::cross(Dir, DownDir));
				const planet::Vec3d UpSlopeDir = DownDir * -1.0;

				// True concave incised V-gully: both flanking walls higher than gully centerline AND lower flowMask.
				const planet::TerrainSample LeftBank = Terrain.sampleAt(StepAlong(Dir, SideDir, 10.0, RadiusM));
				const planet::TerrainSample RightBank = Terrain.sampleAt(StepAlong(Dir, SideDir * -1.0, 10.0, RadiusM));
				const planet::TerrainSample UpChute = Terrain.sampleAt(StepAlong(Dir, UpSlopeDir, 13.0, RadiusM));
				const double BankRiseL = LeftBank.heightM - At.heightM;
				const double BankRiseR = RightBank.heightM - At.heightM;
				const double Concavity = FMath::Min(BankRiseL, BankRiseR);
				if (Concavity < MinConcav || UpChute.flowMask < (Pass == 0 ? 0.36f : 0.25f)) continue;

				const double FlowDropL = static_cast<double>(At.flowMask) - LeftBank.flowMask;
				const double FlowDropR = static_cast<double>(At.flowMask) - RightBank.flowMask;
				const double ChannelContrast = FMath::Min(FlowDropL, FlowDropR);
				if (ChannelContrast < MinContrast) continue;

				// Look straight up the carved wet V-chute in sweeping 3D perspective!
				const planet::Vec3d AimDir = StepAlong(Dir, UpSlopeDir, 5.0, RadiusM);
				const double AimH = Terrain.heightAt(AimDir);
				const planet::Vec3d TargetPosM = AimDir * (RadiusM + AimH + 0.5);
				const planet::Vec3d CamOffsetDir = planet::normalized(DownDir * 0.94 + SideDir * 0.34);
				const planet::Vec3d CamGroundDir = StepAlong(Dir, CamOffsetDir, 17.5, RadiusM);
				const double CamGroundH = Terrain.heightAt(CamGroundDir);
				const planet::Vec3d CamPosM = CamGroundDir * (RadiusM + CamGroundH + 3.8);

				planet::Vec3d CamDir, LookFlat;
				double CamAboveM = 0.0, PitchDeg = 0.0, OutGroundH = 0.0;
				if (!BuildCloseUpCameraFrame(Terrain, CamPosM, TargetPosM, 2.5, 22.0, 0.06,
						CamDir, LookFlat, CamAboveM, PitchDeg, OutGroundH))
				{
					continue;
				}
				if (PitchDeg < MinPitch || PitchDeg > 26.0) continue;

				double BestAz = 38.0, BestNDot = 0.0;
				if (!PickSunlitAzimuthForCloseTarget(Terrain, Dir, At.heightM, SurfN, CamDir, LookFlat,
						Out.SunElevDeg, SunAzs, UE_ARRAY_COUNT(SunAzs), MinNDot, BestAz, BestNDot))
				{
					continue;
				}

				const double DistM = planet::length(TargetPosM - CamPosM);
				const double Score = static_cast<double>(At.flowMask) * 780.0
					+ static_cast<double>(UpChute.flowMask) * 340.0
					+ ChannelContrast * 480.0
					+ FMath::Clamp(Concavity, 0.0, 6.0) * 70.0
					+ BestNDot * 160.0
					+ static_cast<double>(At.stampWeight) * 140.0
					- static_cast<double>(At.talusMask) * 320.0
					- static_cast<double>(At.wearMask) * 260.0;

				if (Score > BestScore)
				{
					BestScore = Score;
					Out.CamDir = CamDir;
					Out.LookFlat = LookFlat;
					Out.CamAboveGroundM = CamAboveM;
					Out.PitchDeg = PitchDeg;
					Out.SunAzimuthOffsetDeg = BestAz;
					Out.bFound = true;
					Out.GroundHeightM = At.heightM;
					Out.LocalSlopeDeg = Slope8;
					Out.ForestCover = Forest;
					Out.PeakRelHeightM = DistM;
					Out.Summary = FString::Printf(
						TEXT("Wet flow gully %.1fm away (flow=%.2f up=%.2f contrast=%.2f V-depth=%.1fm talus=%.2f slope=%.1f deg pitch=%.1f)"),
						DistM, At.flowMask, UpChute.flowMask, ChannelContrast, Concavity, At.talusMask, Slope8, PitchDeg);
				}
			}
		}
		(void)Body;
		return Out;
	}

	FVistaShot FindTier2WearRidgeShot(const APlanetActor* Body, const planet::TerrainModel& Terrain)
	{
		FVistaShot Out;
		Out.Name = TEXT("4_wear_ridge");
		Out.FovDeg = 58.f;
		Out.SunElevDeg = 26.0;
		Out.SunAzimuthOffsetDeg = 58.0;
		Out.bShowShip = false;

		const double RadiusM = Terrain.radiusM();
		uint64 Rng = 0x71E20404ull + Terrain.params().seed * 439ull;
		double BestScore = -1.0e12;
		static const double SunAzs[] = {58.0, -58.0, 40.0, -40.0};

		for (int32 TryIdx = 0; TryIdx < 120000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
			if (Terrain.siteAt(Dir) > 0.05) continue;
			const planet::TerrainSample At = Terrain.sampleAt(Dir);
			if (At.underWater() || At.stampWeight < 0.65f || At.wearMask < 0.62f) continue;
			if (At.heightM < 300.0 || At.heightM > 1450.0) continue;

			const double Slope6 = Terrain.slopeDegAt(Dir, 6.0);
			if (Slope6 < 10.0 || Slope6 > 38.0) continue;
			const planet::GroundMix Mix = planet::groundMixAt(Terrain, Dir, At, Slope6);
			if (Mix.snow > 0.08) continue;
			const double Forest = planet::forestCoverAt(Terrain, Dir, At, Slope6);
			if (Forest > 0.04) continue;

			// Find ridge spine axis (least drop) vs cross-ridge axis (steepest drop on BOTH sides -> crisp convex arête).
			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			double BestDropBoth = -1.0e9;
			planet::Vec3d BestCrossDir = East;
			planet::Vec3d BestSpineDir = North;
			double BestWearDrop = 0.0;
			for (int32 a = 0; a < 4; ++a)
			{
				const double Ang = a * (UE_DOUBLE_PI * 0.25);
				const planet::Vec3d CrossAxis = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				const planet::Vec3d SpineAxis = planet::normalized(planet::cross(Dir, CrossAxis));
				const planet::TerrainSample PosS = Terrain.sampleAt(StepAlong(Dir, CrossAxis, 14.0, RadiusM));
				const planet::TerrainSample NegS = Terrain.sampleAt(StepAlong(Dir, CrossAxis * -1.0, 14.0, RadiusM));
				const double DropP = At.heightM - PosS.heightM;
				const double DropN = At.heightM - NegS.heightM;
				const double BothDrop = FMath::Min(DropP, DropN);
				if (BothDrop > BestDropBoth)
				{
					BestDropBoth = BothDrop;
					BestCrossDir = CrossAxis;
					BestSpineDir = SpineAxis;
					BestWearDrop = FMath::Min(static_cast<double>(At.wearMask) - PosS.wearMask,
						static_cast<double>(At.wearMask) - NegS.wearMask);
				}
			}
			if (BestDropBoth < 2.2 || BestWearDrop < 0.14) continue;

			// Pick the spine direction that keeps strong wear ahead along the ridge spine.
			const planet::TerrainSample SpineFwd = Terrain.sampleAt(StepAlong(Dir, BestSpineDir, 14.0, RadiusM));
			const planet::TerrainSample SpineBack = Terrain.sampleAt(StepAlong(Dir, BestSpineDir * -1.0, 14.0, RadiusM));
			planet::Vec3d LookSpine = BestSpineDir;
			double AheadWear = SpineFwd.wearMask;
			if (SpineBack.wearMask > SpineFwd.wearMask)
			{
				LookSpine = BestSpineDir * -1.0;
				AheadWear = SpineBack.wearMask;
			}
			if (AheadWear < 0.42) continue;

			const planet::Vec3d SurfN = ComputeCloseSurfNormal(Terrain, Dir, 4.0);
			const planet::Vec3d TargetPosM = Dir * (RadiusM + At.heightM);
			const planet::Vec3d CamOffsetDir = planet::normalized(LookSpine * -0.88 + BestCrossDir * 0.47);
			const planet::Vec3d CamGroundDir = StepAlong(Dir, CamOffsetDir, 19.0, RadiusM);
			const double CamGroundH = Terrain.heightAt(CamGroundDir);
			const planet::Vec3d CamPosM = CamGroundDir * (RadiusM + FMath::Max(CamGroundH + 5.0, At.heightM + 4.0));

			planet::Vec3d CamDir, LookFlat;
			double CamAboveM = 0.0, PitchDeg = 0.0, OutGroundH = 0.0;
			if (!BuildCloseUpCameraFrame(Terrain, CamPosM, TargetPosM, 3.5, 22.0, 0.05,
					CamDir, LookFlat, CamAboveM, PitchDeg, OutGroundH))
			{
				continue;
			}

			double BestAz = 58.0, BestNDot = 0.0;
			if (!PickSunlitAzimuthForCloseTarget(Terrain, Dir, At.heightM, SurfN, CamDir, LookFlat,
					Out.SunElevDeg, SunAzs, UE_ARRAY_COUNT(SunAzs), 0.40, BestAz, BestNDot))
			{
				continue;
			}

			const double DistM = planet::length(TargetPosM - CamPosM);
			const double Score = static_cast<double>(At.wearMask) * 680.0
				+ AheadWear * 320.0
				+ BestWearDrop * 380.0
				+ FMath::Clamp(BestDropBoth, 0.0, 10.0) * 34.0
				+ BestNDot * 170.0
				+ static_cast<double>(At.stampWeight) * 140.0
				- static_cast<double>(At.flowMask) * 140.0;

			if (Score > BestScore)
			{
				BestScore = Score;
				Out.CamDir = CamDir;
				Out.LookFlat = LookFlat;
				Out.CamAboveGroundM = CamAboveM;
				Out.PitchDeg = PitchDeg;
				Out.SunAzimuthOffsetDeg = BestAz;
				Out.bFound = true;
				Out.GroundHeightM = At.heightM;
				Out.LocalSlopeDeg = Slope6;
				Out.ForestCover = Forest;
				Out.PeakRelHeightM = DistM;
				Out.Summary = FString::Printf(
					TEXT("Wear ridge %.1fm away (wear=%.2f ahead=%.2f drop=%.1fm wContrast=%.2f slope=%.1f deg)"),
					DistM, At.wearMask, AheadWear, BestDropBoth, BestWearDrop, Slope6);
			}
		}
		(void)Body;
		return Out;
	}

	void BuildTier2CloseupPlan(const APlanetActor* Body, TArray<FVistaShot>& OutPlan)
	{
		OutPlan.Reset();
		const planet::TerrainModel& Terrain = Body->Terrain();
		OutPlan.Add(FindTier2StrataCliffShot(Body, Terrain));
		OutPlan.Add(FindTier2TalusScreeShot(Body, Terrain));
		OutPlan.Add(FindTier2FlowGullyShot(Body, Terrain));
		OutPlan.Add(FindTier2WearRidgeShot(Body, Terrain));
	}

	FVistaShot FindMegascansBiomeShot(
		const APlanetActor* Body,
		const planet::TerrainModel& Terrain,
		const TCHAR* ShotName,
		const planet::ERuntimeBiomeId PrimaryTarget,
		const planet::ERuntimeBiomeId AltTarget,
		const double CamAboveM,
		const double PitchDeg,
		const double SunElevDeg,
		const double SunAzDeg,
		const double MinSlopeDeg,
		const double MaxSlopeDeg,
		const double MinForest,
		const double MaxForest,
		const bool bWantCliffsAhead,
		const bool bWantTreesAhead,
		const uint64 Salt)
	{
		FVistaShot Out;
		Out.Name = ShotName;
		Out.CamAboveGroundM = CamAboveM;
		Out.PitchDeg = PitchDeg;
		Out.FovDeg = 58.f;
		Out.SunElevDeg = SunElevDeg;
		Out.SunAzimuthOffsetDeg = SunAzDeg;
		Out.bShowShip = false;

		TSharedPtr<const planet::BiomeRegistry, ESPMode::ThreadSafe> Registry = FPlanetBiomeRuntime::GetBiomeRegistry();
		const double RadiusM = Terrain.radiusM();
		const bool bHasWater = Body->Visual().bHasWater && !Body->IsBare();
		uint64 Rng = (0x5E6A5C41ull ^ Salt) + static_cast<uint64>(Terrain.params().seed) * 197ull;
		double BestScore = -1.0e12;
		planet::ERuntimeBiomeId BestMatchedId = planet::ERuntimeBiomeId::Unknown;
		float BestWeight = 0.0f;

		for (int32 TryIdx = 0; TryIdx < 24000; ++TryIdx)
		{
			const planet::Vec3d Dir = RandomSphereDir(Rng, 0.72);
			if (Terrain.siteAt(Dir) > 0.05)
			{
				continue;
			}
			const planet::TerrainSample At = Terrain.sampleAt(Dir);
			if (bHasWater && (At.underWater() || At.heightM < 8.0))
			{
				continue;
			}
			const double LocalSlope = Terrain.slopeDegAt(Dir, 8.0);
			if (LocalSlope < MinSlopeDeg || LocalSlope > MaxSlopeDeg)
			{
				continue;
			}

			planet::ResolvedBiome Res;
			if (Registry.IsValid())
			{
				Res = Registry->resolveAt(Terrain, Dir, At, LocalSlope);
			}
			const bool bExactPrimary = (Res.primary == PrimaryTarget);
			const bool bAltMatch = (AltTarget != planet::ERuntimeBiomeId::Unknown && Res.primary == AltTarget);
			if (!bExactPrimary && !bAltMatch)
			{
				continue;
			}
			if (Res.primaryWeight < 0.62f)
			{
				continue;
			}

			const double Forest = planet::forestCoverAt(Terrain, Dir, At, LocalSlope);
			if (Forest < MinForest || Forest > MaxForest)
			{
				continue;
			}

			planet::Vec3d East, North;
			BuildTangentFrame(Dir, East, North);
			for (int32 DirIdx = 0; DirIdx < 6; ++DirIdx)
			{
				const double Ang = DirIdx * (UE_DOUBLE_PI / 3.0);
				const planet::Vec3d Way = North * FMath::Cos(Ang) + East * FMath::Sin(Ang);
				if (!IsSunlitPerch(Terrain, Dir, Way, At.heightM, SunElevDeg, SunAzDeg))
				{
					continue;
				}
				// Ensure immediate foreground (12 m and 28 m) is open and not a wall right in the lens.
				const planet::Vec3d Fg12 = StepAlong(Dir, Way, 12.0, RadiusM);
				const planet::Vec3d Fg28 = StepAlong(Dir, Way, 28.0, RadiusM);
				const double H12 = Terrain.heightAt(Fg12);
				const double H28 = Terrain.heightAt(Fg28);
				if (H12 > At.heightM + 3.2 || H28 > At.heightM + 9.5)
				{
					continue;
				}
				const planet::Vec3d Mid65 = StepAlong(Dir, Way, 65.0, RadiusM);
				const planet::Vec3d Mid180 = StepAlong(Dir, Way, 180.0, RadiusM);
				const planet::TerrainSample S65 = Terrain.sampleAt(Mid65);
				const double Slope65 = Terrain.slopeDegAt(Mid65, 10.0);
				const double Slope180 = Terrain.slopeDegAt(Mid180, 18.0);
				const double Forest65 = planet::forestCoverAt(Terrain, Mid65, S65, Slope65);
				const double RelH180 = Terrain.heightAt(Mid180) - At.heightM;

				double Score = (bExactPrimary ? 1200.0 : 850.0)
					+ static_cast<double>(Res.primaryWeight) * 900.0
					- FMath::Abs(LocalSlope - (MinSlopeDeg + MaxSlopeDeg) * 0.5) * 14.0;
				if (bWantCliffsAhead)
				{
					Score += FMath::Clamp(FMath::Max(Slope65, Slope180), 0.0, 48.0) * 18.0
						+ FMath::Clamp(RelH180, -20.0, 120.0) * 2.5;
				}
				if (bWantTreesAhead)
				{
					Score += FMath::Clamp(Forest65, 0.0, 0.85) * 620.0;
				}
				else
				{
					Score += FMath::Clamp(RelH180, -15.0, 90.0) * 1.4;
				}
				if (Score > BestScore)
				{
					BestScore = Score;
					BestMatchedId = Res.primary;
					BestWeight = Res.primaryWeight;
					Out.CamDir = Dir;
					Out.LookFlat = Way;
					Out.bFound = true;
					Out.GroundHeightM = At.heightM;
					Out.LocalSlopeDeg = LocalSlope;
					Out.ForestCover = Forest;
					Out.PeakRelHeightM = RelH180;
					Out.Summary = FString::Printf(TEXT("biome=%s (w=%.2f, H=%.0fm, slope=%.1f deg, forest=%.2f)"),
						UTF8_TO_TCHAR(planet::BiomeRegistry::biomeIdToString(BestMatchedId)),
						BestWeight, At.heightM, LocalSlope, Forest);
				}
			}
		}

		// Graceful fallback if strict constraints missed: relax slope/forest so shot always succeeds.
		if (!Out.bFound)
		{
			FVistaShot Fallback = FindValleyMountainsShot(Body, Terrain);
			Fallback.Name = ShotName;
			Fallback.CamAboveGroundM = CamAboveM;
			Fallback.PitchDeg = PitchDeg;
			Fallback.SunElevDeg = SunElevDeg;
			Fallback.SunAzimuthOffsetDeg = SunAzDeg;
			Fallback.bShowShip = false;
			return Fallback;
		}
		return Out;
	}

	void BuildMegascansBiomePlan(const APlanetActor* Body, const FString& WorldLabel, TArray<FVistaShot>& OutPlan)
	{
		OutPlan.Reset();
		const planet::TerrainModel& Terrain = Body->Terrain();
		if (WorldLabel == TEXT("arden") || WorldLabel == TEXT("home"))
		{
			OutPlan.Add(FindMegascansBiomeShot(
				Body, Terrain, TEXT("ms_biome_1_arden_conifer"),
				planet::ERuntimeBiomeId::Arden_ConiferHighlands, planet::ERuntimeBiomeId::Unknown,
				5.8, -8.5, 26.0, 128.0, 4.0, 18.0, 0.08, 0.70, false, true, 101ull));
			OutPlan.Add(FindMegascansBiomeShot(
				Body, Terrain, TEXT("ms_biome_2_arden_meadow"),
				planet::ERuntimeBiomeId::Arden_RiverMeadows, planet::ERuntimeBiomeId::Arden_FoothillFarmland,
				2.8, -6.5, 24.0, 54.0, 0.5, 11.0, 0.0, 0.35, false, true, 202ull));
		}
		else if (WorldLabel == TEXT("kharis"))
		{
			OutPlan.Add(FindMegascansBiomeShot(
				Body, Terrain, TEXT("ms_biome_3_kharis_dunes"),
				planet::ERuntimeBiomeId::Kharis_ErgDunes, planet::ERuntimeBiomeId::Kharis_GravelSaltFlats,
				4.8, -3.0, 22.0, 118.0, 2.0, 15.0, 0.0, 1.0, false, false, 303ull));
			OutPlan.Add(FindMegascansBiomeShot(
				Body, Terrain, TEXT("ms_biome_4_kharis_badlands"),
				planet::ERuntimeBiomeId::Kharis_BadlandsMesas, planet::ERuntimeBiomeId::Kharis_RiftCanyons,
				5.2, -2.0, 24.0, 118.0, 5.0, 22.0, 0.0, 1.0, true, false, 404ull));
		}
		else if (WorldLabel == TEXT("vesper"))
		{
			OutPlan.Add(FindMegascansBiomeShot(
				Body, Terrain, TEXT("ms_biome_5_vesper_glacier"),
				planet::ERuntimeBiomeId::Vesper_GlacierIce, planet::ERuntimeBiomeId::Vesper_FrostBasalt,
				8.5, -7.0, 28.0, 125.0, 2.0, 14.0, 0.0, 1.0, false, false, 505ull));
			OutPlan.Add(FindMegascansBiomeShot(
				Body, Terrain, TEXT("ms_biome_6_vesper_tundra"),
				planet::ERuntimeBiomeId::Vesper_FrozenTundra, planet::ERuntimeBiomeId::Vesper_FrostBasalt,
				6.5, -6.0, 28.0, 125.0, 1.5, 13.0, 0.0, 1.0, false, true, 606ull));
		}
		else if (WorldLabel == TEXT("cinder"))
		{
			OutPlan.Add(FindMegascansBiomeShot(
				Body, Terrain, TEXT("ms_biome_7_cinder_obsidian"),
				planet::ERuntimeBiomeId::Cinder_ObsidianLava, planet::ERuntimeBiomeId::Cinder_BlackAshFlats,
				5.5, -6.0, 32.0, 122.0, 1.5, 16.0, 0.0, 1.0, false, false, 707ull));
			OutPlan.Add(FindMegascansBiomeShot(
				Body, Terrain, TEXT("ms_biome_8_cinder_sulfur"),
				planet::ERuntimeBiomeId::Cinder_SulfurCanyons, planet::ERuntimeBiomeId::Cinder_ObsidianLava,
				7.5, -5.0, 32.0, 124.0, 4.0, 18.0, 0.0, 1.0, false, false, 808ull));
		}
	}

	void ClearStudioActors()
	{
		for (TWeakObjectPtr<AStaticMeshActor>& WeakAct : GVista.StudioActors)
		{
			if (AStaticMeshActor* Act = WeakAct.Get())
			{
				Act->Destroy();
			}
		}
		GVista.StudioActors.Reset();
	}

	void BuildMegascansStudioPlan(const APlanetActor* Body, TArray<FVistaShot>& OutPlan)
	{
		OutPlan.Reset();
		const planet::TerrainModel& Terrain = Body->Terrain();
		// Pick one gentle sunlit Arden highland perch as the sky/Lumen anchor for all 6 studio shots.
		FVistaShot Anchor = FindMegascansBiomeShot(
			Body, Terrain, TEXT("ms_studio_anchor"),
			planet::ERuntimeBiomeId::Arden_RiverMeadows, planet::ERuntimeBiomeId::Arden_FoothillFarmland,
			18.0, -14.0, 34.0, 36.0, 0.0, 6.0, 0.0, 0.05, false, false, 909ull);

		static const TCHAR* StudioNames[6] = {
			TEXT("ms_studio_1_rocks_cliffs"),
			TEXT("ms_studio_2_trees_foliage"),
			TEXT("ms_studio_3_surfaces_arden_kharis"),
			TEXT("ms_studio_4_surfaces_vesper_cinder"),
			TEXT("ms_studio_5_uniform_fabrics_8"),
			TEXT("ms_studio_6_jakku_tarps_3"),
		};
		static const TCHAR* StudioSummaries[6] = {
			TEXT("4-Planet Quixel Nanite 3D Rocks & Cliffs (2m Closeup)"),
			TEXT("Black Alder Nanite Trees + Megascans Foliage & Debris"),
			TEXT("Arden (6) & Kharis (4) Quixel 2K Surface Materials"),
			TEXT("Vesper (5) & Cinder (5) Quixel 2K Surface Materials"),
			TEXT("All 8 Starred Quixel UniformFabrics (Twill, Cotton, Leather)"),
			TEXT("All 3 Starred Quixel JakkuTarps + Wired Jakku Tarp Kit"),
		};
		static const double StudioPitches[6] = { -11.0, -4.0, -14.0, -14.0, -13.0, -10.0 };
		static const float StudioFovs[6] = { 54.f, 54.f, 54.f, 54.f, 54.f, 56.f };

		for (int32 i = 0; i < 6; ++i)
		{
			FVistaShot S = Anchor;
			S.Name = StudioNames[i];
			S.Summary = StudioSummaries[i];
			S.CamAboveGroundM = 18.0;
			S.PitchDeg = StudioPitches[i];
			S.FovDeg = StudioFovs[i];
			S.SunElevDeg = 40.0;
			S.SunAzimuthOffsetDeg = 142.0; // Front-3/4 key sunlight directly illuminating studio swatches & fabrics
			S.bShowShip = false;
			S.bFound = true;
			OutPlan.Add(S);
		}
	}

	void StageMegascansStudioShot(
		UWorld* World,
		const FVector& CamWorldCm,
		const FVector& CamFlatFwd,
		const FVector& CamRight,
		const FVector& CamUp,
		const int32 ShotIdx)
	{
		ClearStudioActors();
		if (!World)
		{
			return;
		}

		UStaticMesh* CubeMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cube.Cube"));
		UStaticMesh* SphereMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Sphere.Sphere"));
		UStaticMesh* CylMesh = LoadObject<UStaticMesh>(nullptr, TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
		UMaterialInterface* StageFloorMat = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/Materials/PBR/Instances/MI_PBR_DarkSlateMetal.MI_PBR_DarkSlateMetal"));
		UMaterialInterface* BackdropMat = LoadObject<UMaterialInterface>(
			nullptr, TEXT("/Game/Materials/PBR/Instances/MI_PBR_ConcreteBrutalist.MI_PBR_ConcreteBrutalist"));

		const FQuat BasisQuat = FRotationMatrix::MakeFromXZ(CamFlatFwd, CamUp).ToQuat();
		const FVector StageOrigin = CamWorldCm + CamFlatFwd * 655.0 - CamUp * 155.0;

		auto SpawnMeshAt = [&](
			UStaticMesh* Mesh,
			UMaterialInterface* OverrideMat,
			const double FwdCm,
			const double RightCm,
			const double UpCm,
			const FVector& Scale,
			const double YawDeg = 0.0,
			const double PitchDeg = 0.0) -> AStaticMeshActor*
		{
			if (!Mesh)
			{
				return nullptr;
			}
			const FVector WorldPos = StageOrigin + CamFlatFwd * FwdCm + CamRight * RightCm + CamUp * UpCm;
			const FQuat LocalRot = FQuat(FVector::UpVector, FMath::DegreesToRadians(YawDeg))
				* FQuat(FVector::RightVector, FMath::DegreesToRadians(PitchDeg));
			FActorSpawnParameters Params;
			Params.SpawnCollisionHandlingOverride = ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
			AStaticMeshActor* Act = World->SpawnActor<AStaticMeshActor>(AStaticMeshActor::StaticClass(), WorldPos, (BasisQuat * LocalRot).Rotator(), Params);
			if (!Act)
			{
				return nullptr;
			}
			UStaticMeshComponent* Comp = Act->GetStaticMeshComponent();
			Comp->SetMobility(EComponentMobility::Movable);
			Comp->SetStaticMesh(Mesh);
			Comp->SetCollisionEnabled(ECollisionEnabled::NoCollision);
			Comp->SetCastShadow(true);
			Comp->SetWorldScale3D(Scale);
			if (OverrideMat)
			{
				const int32 NumMats = FMath::Max(1, Comp->GetNumMaterials());
				for (int32 MIdx = 0; MIdx < NumMats; ++MIdx)
				{
					Comp->SetMaterial(MIdx, OverrideMat);
				}
			}
			GVista.StudioActors.Add(Act);
			return Act;
		};

		auto SpawnNormalizedAssetOnFloor = [&](
			const TCHAR* AssetPath,
			const double FwdCm,
			const double RightCm,
			const double TargetHeightCm,
			const double YawDeg)
		{
			UStaticMesh* Mesh = LoadObject<UStaticMesh>(nullptr, AssetPath);
			if (!Mesh)
			{
				UE_LOG(LogSpaceVista, Warning, TEXT("[vista] studio missing mesh: %s"), AssetPath);
				return;
			}
			const FBoxSphereBounds B = Mesh->GetBounds();
			const double FullH = FMath::Max(static_cast<double>(B.BoxExtent.Z) * 2.0, 10.0);
			const double MaxHoriz = FMath::Max(static_cast<double>(FMath::Max(B.BoxExtent.X, B.BoxExtent.Y)) * 2.0, 10.0);
			const double S = FMath::Min(TargetHeightCm / FullH, (TargetHeightCm * 1.45) / MaxHoriz);
			const double MinZ = static_cast<double>(B.Origin.Z - B.BoxExtent.Z);
			const double FloorLiftCm = -MinZ * S;
			SpawnMeshAt(Mesh, nullptr, FwdCm, RightCm, FloorLiftCm, FVector(S, S, S), YawDeg, 0.0);
		};

		// Matte dark-slate studio stage deck (28 m x 22 m) + soft neutral studio backdrop wall
		SpawnMeshAt(CubeMesh, StageFloorMat, 250.0, 0.0, -25.0, FVector(22.0, 28.0, 0.50), 0.0, 0.0);
		if (ShotIdx != 1) // Keep open blue sky behind tall trees in Shot 2
		{
			SpawnMeshAt(CubeMesh, BackdropMat, 900.0, 0.0, 320.0, FVector(0.40, 28.0, 7.5), 0.0, 0.0);
		}

		if (ShotIdx == 0)
		{
			// Shot 1: 4-Planet Quixel Nanite 3D Boulders & Formations (6 solid 360-deg scans, 2 rows of 3)
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Megascans/3DAssets/ArdenMossyForestBoulder/MossyForestBoulderWgprcas/SM_MS_MossyForestBoulderWgprcas.SM_MS_MossyForestBoulderWgprcas"),
				-110.0, -210.0, 145.0, 25.0);
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Megascans/3DAssets/KharisDesertWesternRock/DesertWesternRockLarge11Ulbpfjj/SM_MS_DesertWesternRockLarge11Ulbpfjj.SM_MS_DesertWesternRockLarge11Ulbpfjj"),
				-110.0, 0.0, 150.0, -20.0);
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Megascans/3DAssets/CinderSulfurVolcanic/TundraIcelandicRockBoulderSulfurMedium04Yifkcgb/SM_MS_TundraIcelandicRockBoulderSulfurMedium04Yifkcgb.SM_MS_TundraIcelandicRockBoulderSulfurMedium04Yifkcgb"),
				-110.0, 210.0, 145.0, 18.0);
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Megascans/3DAssets/ArdenNordicBeachBoulder/NordicBeachBoulderVebhcduva/SM_MS_NordicBeachBoulderVebhcduva.SM_MS_NordicBeachBoulderVebhcduva"),
				135.0, -235.0, 200.0, 35.0);
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Megascans/3DAssets/VesperSnowPile/RockySnowPileVcytca0fa/SM_MS_RockySnowPileVcytca0fa.SM_MS_RockySnowPileVcytca0fa"),
				135.0, 0.0, 200.0, -15.0);
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Megascans/3DAssets/CinderVolcanicBoulder/TundraIcelandicRockBoulderVolcanicLarge02Yh2mdemga/SM_MS_TundraIcelandicRockBoulderVolcanicLarge02Yh2mdemga.SM_MS_TundraIcelandicRockBoulderVolcanicLarge02Yh2mdemga"),
				135.0, 235.0, 200.0, -25.0);
		}
		else if (ShotIdx == 1)
		{
			// Shot 2: Black Alder Nanite Trees + Baked Norway Spruce + Megascans Foliage & Forest Debris
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/BlackAlder/Geometry/SimpleWind/SM_BlackAlder_Forest_01.SM_BlackAlder_Forest_01"),
				360.0, -240.0, 520.0, 10.0);
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/BlackAlder/Geometry/SimpleWind/SM_BlackAlder_Field_02.SM_BlackAlder_Field_02"),
				380.0, 235.0, 500.0, -35.0);
			// Baked Norway Spruce if present; otherwise a third Black Alder forest hero variant
			if (LoadObject<UStaticMesh>(nullptr, TEXT("/Game/Art/Megascans/Megaplants/Tree_Norway_Spruce/SM_Tree_Norway_Spruce_01_A.SM_Tree_Norway_Spruce_01_A")))
			{
				SpawnNormalizedAssetOnFloor(
					TEXT("/Game/Art/Megascans/Megaplants/Tree_Norway_Spruce/SM_Tree_Norway_Spruce_01_A.SM_Tree_Norway_Spruce_01_A"),
					320.0, 0.0, 480.0, 0.0);
			}
			else
			{
				SpawnNormalizedAssetOnFloor(
					TEXT("/Game/BlackAlder/Geometry/SimpleWind/SM_BlackAlder_Forest_05.SM_BlackAlder_Forest_05"),
					320.0, 0.0, 480.0, 20.0);
			}
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Megascans/3DAssets/ArdenNordicForestDebris/NordicForestTreeFallenMediumXicmfco/SM_MS_NordicForestTreeFallenMediumXicmfco.SM_MS_NordicForestTreeFallenMediumXicmfco"),
				-60.0, -165.0, 105.0, 28.0);
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Megascans/3DAssets/ArdenNordicForestDebris/NordicForestTreeStumpBirchMediumTh5hcjjfa/SM_MS_NordicForestTreeStumpBirchMediumTh5hcjjfa.SM_MS_NordicForestTreeStumpBirchMediumTh5hcjjfa"),
				-75.0, -15.0, 110.0, -15.0);
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Megascans/Plants/Arden/LadyFernWdvlditia/SM_MS_LadyFernWdvlditia.SM_MS_LadyFernWdvlditia"),
				-95.0, 95.0, 85.0, 0.0);
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Megascans/Plants/Kharis/DeadShrubsVdknafgha/SM_MS_DeadShrubsVdknafgha.SM_MS_DeadShrubsVdknafgha"),
				-75.0, 205.0, 115.0, 15.0);
		}
		else if (ShotIdx == 2 || ShotIdx == 3)
		{
			// Shot 3 (Arden + Kharis) & Shot 4 (Vesper + Cinder): 10 Quixel 2K Surface Material Spheres + Flat Tiles
			static const TCHAR* SurfSetA[10] = {
				TEXT("/Game/Materials/Megascans/Surfaces/Arden/MI_MS_ForestFloorVmcjadofw.MI_MS_ForestFloorVmcjadofw"),
				TEXT("/Game/Materials/Megascans/Surfaces/Arden/MI_MS_MossyRockCliffVmbibbgg.MI_MS_MossyRockCliffVmbibbgg"),
				TEXT("/Game/Materials/Megascans/Surfaces/Arden/MI_MS_NordicMossSe4rwei.MI_MS_NordicMossSe4rwei"),
				TEXT("/Game/Materials/Megascans/Surfaces/Arden/MI_MS_WildGrassPjwgw0.MI_MS_WildGrassPjwgw0"),
				TEXT("/Game/Materials/Megascans/Surfaces/Arden/MI_MS_GravelGroundVixscfddw.MI_MS_GravelGroundVixscfddw"),
				TEXT("/Game/Materials/Megascans/Surfaces/Arden/MI_MS_SoilMudSgekddoa.MI_MS_SoilMudSgekddoa"),
				TEXT("/Game/Materials/Megascans/Surfaces/Kharis/MI_MS_BrightDesertSandSjzkfega.MI_MS_BrightDesertSandSjzkfega"),
				TEXT("/Game/Materials/Megascans/Surfaces/Kharis/MI_MS_DryRippledSandVl3jdcpg.MI_MS_DryRippledSandVl3jdcpg"),
				TEXT("/Game/Materials/Megascans/Surfaces/Kharis/MI_MS_CanyonRockyGroundUlrkbiqdy.MI_MS_CanyonRockyGroundUlrkbiqdy"),
				TEXT("/Game/Materials/Megascans/Surfaces/Kharis/MI_MS_DryCrackedMudWdrecez.MI_MS_DryCrackedMudWdrecez"),
			};
			static const TCHAR* SurfSetB[10] = {
				TEXT("/Game/Materials/Megascans/Surfaces/Vesper/MI_MS_FreshWindsweptSnowUehnaazn.MI_MS_FreshWindsweptSnowUehnaazn"),
				TEXT("/Game/Materials/Megascans/Surfaces/Vesper/MI_MS_FrozenLakeTcbkdcfr.MI_MS_FrozenLakeTcbkdcfr"),
				TEXT("/Game/Materials/Megascans/Surfaces/Vesper/MI_MS_IceWallUebjabcr.MI_MS_IceWallUebjabcr"),
				TEXT("/Game/Materials/Megascans/Surfaces/Vesper/MI_MS_SnowRoadUexmcaer.MI_MS_SnowRoadUexmcaer"),
				TEXT("/Game/Materials/Megascans/Surfaces/Vesper/MI_MS_TundraLichenedRockVjbode1mw.MI_MS_TundraLichenedRockVjbode1mw"),
				TEXT("/Game/Materials/Megascans/Surfaces/Cinder/MI_MS_IcelandicLavaFlowRockTbhoebfp.MI_MS_IcelandicLavaFlowRockTbhoebfp"),
				TEXT("/Game/Materials/Megascans/Surfaces/Cinder/MI_MS_IcelandicLavaRockTfyhfgzl.MI_MS_IcelandicLavaRockTfyhfgzl"),
				TEXT("/Game/Materials/Megascans/Surfaces/Cinder/MI_MS_IcelandicFineLavaSandSmtrcjdp.MI_MS_IcelandicFineLavaSandSmtrcjdp"),
				TEXT("/Game/Materials/Megascans/Surfaces/Cinder/MI_MS_IcelandicBlackGravelTcflbekn.MI_MS_IcelandicBlackGravelTcflbekn"),
				TEXT("/Game/Materials/Megascans/Surfaces/Cinder/MI_MS_IcelandicRockCliffUcdmcawdy.MI_MS_IcelandicRockCliffUcdmcawdy"),
			};
			const TCHAR** Paths = (ShotIdx == 2) ? SurfSetA : SurfSetB;
			for (int32 i = 0; i < 10; ++i)
			{
				const int32 Row = i / 5;
				const int32 Col = i % 5;
				const double Fwd = (Row == 0) ? -75.0 : 120.0;
				const double Right = (static_cast<double>(Col) - 2.0) * 112.0;
				const double Lift = (Row == 0) ? 0.0 : 65.0;
				UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, Paths[i]);
				SpawnMeshAt(CubeMesh, Mat, Fwd, Right, Lift + 10.0, FVector(0.95, 0.95, 0.16), 0.0, 0.0);
				SpawnMeshAt(SphereMesh, Mat, Fwd, Right, Lift + 62.0, FVector(0.84, 0.84, 0.84), 0.0, 0.0);
			}
		}
		else if (ShotIdx == 4)
		{
			// Shot 5: All 8 Starred Quixel UniformFabrics (Cotton Twill, Plain Weave, Full/Top-Grain Leather)
			static const TCHAR* UniformMats[8] = {
				TEXT("/Game/Materials/Megascans/Cloth/UniformFabrics/MI_MS_FabricClothesCottonPlainWeaveWhiteXfeced0qx.MI_MS_FabricClothesCottonPlainWeaveWhiteXfeced0qx"),
				TEXT("/Game/Materials/Megascans/Cloth/UniformFabrics/MI_MS_PlainWeaveCottonXiynbeil.MI_MS_PlainWeaveCottonXiynbeil"),
				TEXT("/Game/Materials/Megascans/Cloth/UniformFabrics/MI_MS_FabricClothesCottonTwillWeaveGrayXgbcediqx.MI_MS_FabricClothesCottonTwillWeaveGrayXgbcediqx"),
				TEXT("/Game/Materials/Megascans/Cloth/UniformFabrics/MI_MS_FabricClothesCottonTwillWeaveDarkGrayXgbdfdxqx.MI_MS_FabricClothesCottonTwillWeaveDarkGrayXgbdfdxqx"),
				TEXT("/Game/Materials/Megascans/Cloth/UniformFabrics/MI_MS_FabricClothesCottonPolyesterTwillWeaveBlackXkskbia.MI_MS_FabricClothesCottonPolyesterTwillWeaveBlackXkskbia"),
				TEXT("/Game/Materials/Megascans/Cloth/UniformFabrics/MI_MS_FabricGenericLeatherTopGrainDarkBrownXjghehz.MI_MS_FabricGenericLeatherTopGrainDarkBrownXjghehz"),
				TEXT("/Game/Materials/Megascans/Cloth/UniformFabrics/MI_MS_FabricGenericLeatherFullGrainBlackXjghdaf.MI_MS_FabricGenericLeatherFullGrainBlackXjghdaf"),
				TEXT("/Game/Materials/Megascans/Cloth/UniformFabrics/MI_MS_FabricGenericLeatherTopGrainSmoothBlackXjekdep.MI_MS_FabricGenericLeatherTopGrainSmoothBlackXjekdep"),
			};
			for (int32 i = 0; i < 8; ++i)
			{
				const int32 Row = i / 4;
				const int32 Col = i % 4;
				const double Fwd = (Row == 0) ? -90.0 : 95.0;
				const double Right = (static_cast<double>(Col) - 1.5) * 128.0;
				const double Lift = (Row == 0) ? 0.0 : 75.0;
				UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, UniformMats[i]);
				// Draped cloth bolt cylinder + paired material sphere for weave + grazing sheen inspection
				SpawnMeshAt(CylMesh, Mat, Fwd, Right - 20.0, Lift + 60.0, FVector(0.55, 0.55, 1.20), 0.0, 0.0);
				SpawnMeshAt(SphereMesh, Mat, Fwd - 12.0, Right + 26.0, Lift + 42.0, FVector(0.72, 0.72, 0.72), 0.0, 0.0);
			}
		}
		else if (ShotIdx == 5)
		{
			// Shot 6: All 3 Starred Quixel JakkuTarps + Live Wired Jakku Village Tarp Pavilion, Sandbags & Burlap
			static const TCHAR* TarpMats[3] = {
				TEXT("/Game/Materials/Megascans/Cloth/JakkuTarps/MI_MS_StainedTarpWdipagu.MI_MS_StainedTarpWdipagu"),
				TEXT("/Game/Materials/Megascans/Cloth/JakkuTarps/MI_MS_MilitaryTrenchesDetailSandbagCanvasYdzoagbga.MI_MS_MilitaryTrenchesDetailSandbagCanvasYdzoagbga"),
				TEXT("/Game/Materials/Megascans/Cloth/JakkuTarps/MI_MS_FabricGenericJutePlainWeaveXjviejd.MI_MS_FabricGenericJutePlainWeaveXjviejd"),
			};
			for (int32 i = 0; i < 3; ++i)
			{
				const double Right = (static_cast<double>(i) - 1.0) * 165.0;
				UMaterialInterface* Mat = LoadObject<UMaterialInterface>(nullptr, TarpMats[i]);
				SpawnMeshAt(CubeMesh, Mat, -110.0, Right, 52.0, FVector(0.18, 1.15, 0.95), 0.0, -18.0);
				SpawnMeshAt(SphereMesh, Mat, -140.0, Right + 48.0, 36.0, FVector(0.65, 0.65, 0.65), 0.0, 0.0);
			}
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Modular/jakku_village_kit/SM_jv_tarp_pavilion_market_8m.SM_jv_tarp_pavilion_market_8m"),
				240.0, 0.0, 320.0, 12.0);
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Modular/jakku_village_kit/SM_jv_sandbag_berm_fence_6m.SM_jv_sandbag_berm_fence_6m"),
				95.0, -230.0, 125.0, 22.0);
			SpawnNormalizedAssetOnFloor(
				TEXT("/Game/Art/Modular/jakku_village_kit/SM_jv_burlap_sack_cargo_pile_4m.SM_jv_burlap_sack_cargo_pile_4m"),
				95.0, 230.0, 130.0, -18.0);
		}
	}
}

void ASpaceGameMode::TickVistaTest(const float DeltaSeconds)
{
	using namespace SpaceVistaDetail;

	if (!Walker || !Ship || !Camera)
	{
		return;
	}

	APlayerController* PC = GetWorld()->GetFirstPlayerController();
	const auto SetHudVisible = [PC](const bool bShown)
	{
		if (PC && PC->GetHUD())
		{
			PC->GetHUD()->bShowHUD = bShown;
		}
	};

	const auto ResolveWorldBody = [this](const FString& Label) -> APlanetActor*
	{
		if (Label.IsEmpty() || Label == TEXT("arden") || Label == TEXT("home"))
		{
			return Planet.Get();
		}
		if (Label == TEXT("kharis"))
		{
			return LandableWorlds.FindRef(FSpaceSystem::Kharis).Get();
		}
		if (Label == TEXT("vesper"))
		{
			return LandableWorlds.FindRef(FSpaceSystem::Vesper).Get();
		}
		if (Label == TEXT("pelagos"))
		{
			return LandableWorlds.FindRef(FSpaceSystem::Pelagos).Get();
		}
		if (Label == TEXT("cinder"))
		{
			return CinderPlanet.Get();
		}
		if (Label == TEXT("hale"))
		{
			return HalePlanet.Get();
		}
		if (Label == TEXT("pale") || Label == TEXT("moon"))
		{
			return MoonPlanet.Get();
		}
		return nullptr;
	};

	const auto BeginWorldAtIndex = [this, &ResolveWorldBody](const int32 Index) -> bool
	{
		if (APlanetActor* PrevBody = GVista.TargetBody.Get())
		{
			PrevBody->ClearVistaFrustumHint();
		}
		GVista.WorldIdx = Index;
		const FString WorldArg = GVista.WorldQueue[Index];
		GVista.WorldLabel = WorldArg;
		APlanetActor* PickedBody = ResolveWorldBody(WorldArg);
		if (!PickedBody)
		{
			UE_LOG(LogSpaceVista, Display, TEXT("[vista] world '%s' not found: FAILED"), *WorldArg);
			++TestFailures;
			return false;
		}

		GVista.TargetBody = PickedBody;
		const FString PinPath = VistaPinPathFor(WorldArg);
		const bool bReusePins = FParse::Param(FCommandLine::Get(), TEXT("VistaReusePins"));
		const bool bRepin = FParse::Param(FCommandLine::Get(), TEXT("VistaRepin"));
		FString RepinShotsArg;
		FParse::Value(FCommandLine::Get(), TEXT("-VistaRepinShots="), RepinShotsArg, false);
		RepinShotsArg = RepinShotsArg.TrimQuotes().TrimStartAndEnd();
		TSet<FString> RepinShotNames;
		if (!RepinShotsArg.IsEmpty())
		{
			TArray<FString> RawShotTokens;
			RepinShotsArg.ParseIntoArray(RawShotTokens, TEXT(","), true);
			for (const FString& RawToken : RawShotTokens)
			{
				const FString CleanToken = RawToken.TrimStartAndEnd().ToLower();
				if (!CleanToken.IsEmpty())
				{
					RepinShotNames.Add(CleanToken);
				}
			}
		}
		const bool bPinExists = IFileManager::Get().FileExists(*PinPath);
		bool bLoadedPins = false;
		if (GVista.bMegascansStudioMode)
		{
			BuildMegascansStudioPlan(PickedBody, GVista.Plan);
		}
		else if (GVista.bMegascansBiomesMode)
		{
			BuildMegascansBiomePlan(PickedBody, WorldArg, GVista.Plan);
		}
		else if (GVista.bTier2CloseupMode)
		{
			BuildTier2CloseupPlan(PickedBody, GVista.Plan);
		}
		else if (bReusePins && !bRepin && bPinExists)
		{
			bLoadedPins = TryLoadVistaPins(PinPath, PickedBody, RepinShotNames, GVista.Plan);
			if (bLoadedPins)
			{
				if (!RepinShotNames.IsEmpty())
				{
					TArray<FString> RepinnedList;
					TSet<FString> MatchedRepins;
					for (FVistaShot& ShotSlot : GVista.Plan)
					{
						const FString LowerName = ShotSlot.Name.ToLower();
						if (RepinShotNames.Contains(LowerName))
						{
							FVistaShot FreshShot;
							if (SearchSingleVistaShot(PickedBody, ShotSlot.Name, GVista.Plan, FreshShot))
							{
								ShotSlot = MoveTemp(FreshShot);
								RepinnedList.Add(ShotSlot.Name);
								MatchedRepins.Add(LowerName);
							}
						}
					}
					for (const FString& RequestedName : RepinShotNames)
					{
						if (!MatchedRepins.Contains(RequestedName))
						{
							UE_LOG(LogSpaceVista, Warning, TEXT("[vista] -VistaRepinShots requested unknown shot '%s' for world '%s'"),
								*RequestedName, *WorldArg);
						}
					}
					if (!RepinnedList.IsEmpty())
					{
						const FString RepinnedJoined = FString::Join(RepinnedList, TEXT(", "));
						if (SaveVistaPins(PinPath, WorldArg, GVista.Plan))
						{
							UE_LOG(LogSpaceVista, Display,
								TEXT("[vista] reused %d pinned landmarks from %s; repinned %d shot(s) [%s] and updated pin file"),
								GVista.Plan.Num() - RepinnedList.Num(), *PinPath, RepinnedList.Num(), *RepinnedJoined);
						}
						else
						{
							UE_LOG(LogSpaceVista, Warning,
								TEXT("[vista] reused %d pinned landmarks and repinned [%s], but failed to update %s"),
								GVista.Plan.Num() - RepinnedList.Num(), *RepinnedJoined, *PinPath);
						}
					}
					else
					{
						UE_LOG(LogSpaceVista, Display, TEXT("[vista] reused %d pinned landmarks from %s"), GVista.Plan.Num(), *PinPath);
					}
				}
				else
				{
					UE_LOG(LogSpaceVista, Display, TEXT("[vista] reused %d pinned landmarks from %s"), GVista.Plan.Num(), *PinPath);
				}
			}
			else
			{
				UE_LOG(LogSpaceVista, Warning, TEXT("[vista] pin file %s invalid or incomplete; running landmark search"), *PinPath);
			}
		}
		if (!GVista.bTier2CloseupMode && !GVista.bMegascansBiomesMode && !GVista.bMegascansStudioMode && !bLoadedPins)
		{
			BuildVistaPlan(PickedBody, GVista.Plan);
			if (bRepin || !bPinExists || !RepinShotNames.IsEmpty())
			{
				if (SaveVistaPins(PinPath, WorldArg, GVista.Plan))
				{
					UE_LOG(LogSpaceVista, Display, TEXT("[vista] saved %d landmark pins to %s"), GVista.Plan.Num(), *PinPath);
				}
				else
				{
					UE_LOG(LogSpaceVista, Warning, TEXT("[vista] failed to save landmark pins to %s"), *PinPath);
				}
			}
		}

		UE_LOG(LogSpaceVista, Display, TEXT("[vista] world '%s' (%d/%d, R=%.0f km, archetype %d, fast=%d): planned %d landmark vistas"),
			*WorldArg, Index + 1, GVista.WorldQueue.Num(), PickedBody->Terrain().radiusM() * 0.001,
			static_cast<int32>(PickedBody->Visual().Archetype), GVista.bFastMode ? 1 : 0, GVista.Plan.Num());
		for (const FVistaShot& Planned : GVista.Plan)
		{
			UE_LOG(LogSpaceVista, Display, TEXT("[vista]   queued %s (%s) cam=(%.6f,%.6f,%.6f) look=(%.6f,%.6f,%.6f): %s"),
				*Planned.Name, *Planned.Summary,
				Planned.CamDir.x, Planned.CamDir.y, Planned.CamDir.z,
				Planned.LookFlat.x, Planned.LookFlat.y, Planned.LookFlat.z,
				Planned.bFound ? TEXT("found") : TEXT("fallback"));
		}

		GVista.CurrentIdx = 0;
		GVista.SubPhase = 0;
		GVista.SubClock = 0.0;
		return true;
	};

	if (!GVista.bInitialized)
	{
		bool bShadersBusy = false;
#if WITH_EDITOR
		bShadersBusy = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
#endif
		if (bShadersBusy)
		{
			return;
		}

		GVista = FVistaRunState();
		GVista.bInitialized = true;
		GVista.bFastMode = FParse::Param(FCommandLine::Get(), TEXT("VistaFast"));
		GVista.bTier2CloseupMode = FParse::Param(FCommandLine::Get(), TEXT("VistaTier2Closeup"));
		GVista.bMegascansBiomesMode = FParse::Param(FCommandLine::Get(), TEXT("VistaMegascansBiomes"));
		GVista.bMegascansStudioMode = FParse::Param(FCommandLine::Get(), TEXT("VistaMegascansStudio"));

		FString WorldsArg;
		if (FParse::Value(FCommandLine::Get(), TEXT("-VistaWorlds="), WorldsArg, false))
		{
			WorldsArg = WorldsArg.TrimQuotes().TrimStartAndEnd();
			TArray<FString> RawWorlds;
			WorldsArg.ParseIntoArray(RawWorlds, TEXT(","), true);
			for (const FString& RawW : RawWorlds)
			{
				const FString CleanW = RawW.TrimStartAndEnd().ToLower();
				if (!CleanW.IsEmpty())
				{
					GVista.WorldQueue.Add(CleanW);
				}
			}
		}
		if (GVista.WorldQueue.IsEmpty())
		{
			if (GVista.bMegascansBiomesMode)
			{
				GVista.WorldQueue = { TEXT("arden"), TEXT("kharis"), TEXT("vesper"), TEXT("cinder") };
			}
			else
			{
				FString SingleWorldArg = TEXT("arden");
				FParse::Value(FCommandLine::Get(), TEXT("-VistaWorld="), SingleWorldArg, false);
				SingleWorldArg = SingleWorldArg.TrimQuotes().ToLower().TrimStartAndEnd();
				GVista.WorldQueue.Add(SingleWorldArg.IsEmpty() ? TEXT("arden") : SingleWorldArg);
			}
		}
		GVista.bBatchMultiWorld = GVista.WorldQueue.Num() > 1;

		bool bStartedAny = false;
		for (int32 StartIdx = 0; StartIdx < GVista.WorldQueue.Num(); ++StartIdx)
		{
			if (BeginWorldAtIndex(StartIdx))
			{
				bStartedAny = true;
				break;
			}
		}
		if (!bStartedAny)
		{
			UE_LOG(LogSpaceVista, Display, TEXT("[vista] done"));
			FPlatformMisc::RequestExitWithStatus(true, 1);
			return;
		}

		Ship->SeatPilot(Walker);
		SetHudVisible(false);
		if (PC)
		{
			PC->SetViewTarget(Camera);
		}
		bVistaCameraActive = true;
	}

	APlanetActor* TargetWorld = GVista.TargetBody.Get();
	if (!TargetWorld)
	{
		UE_LOG(LogSpaceVista, Display, TEXT("[vista] target world lost: FAILED"));
		UE_LOG(LogSpaceVista, Display, TEXT("[vista] done"));
		FPlatformMisc::RequestExitWithStatus(true, 1);
		return;
	}

	// Keep ship & pilot completely still while photographing.
	Ship->Script = ASpaceShip::FCommands();
	Walker->Script = ASpaceCharacter::FCommands();
	SetHudVisible(false);

	if (GVista.CurrentIdx >= GVista.Plan.Num())
	{
		TargetWorld->ClearVistaFrustumHint();
		for (int32 NextIdx = GVista.WorldIdx + 1; NextIdx < GVista.WorldQueue.Num(); ++NextIdx)
		{
			if (BeginWorldAtIndex(NextIdx))
			{
				return;
			}
		}
		ClearStudioActors();
		SetHudVisible(true);
		Ship->SetActorHiddenInGame(false);
		bVistaCameraActive = false;
		UE_LOG(LogSpaceVista, Display, TEXT("[vista] %s"), TestFailures == 0 ? TEXT("all checks passed") : TEXT("some checks FAILED"));
		UE_LOG(LogSpaceVista, Display, TEXT("[vista] done"));
		FPlatformMisc::RequestExitWithStatus(true, TestFailures == 0 ? 0 : 1);
		return;
	}

	const FVistaShot& CurShot = GVista.Plan[GVista.CurrentIdx];
	GVista.SubClock += DeltaSeconds;

	if (GVista.SubPhase == 0)
	{
		// Place camera & low golden-hour sun for this vista.
		const planet::TerrainModel& Terrain = TargetWorld->Terrain();
		const planet::TerrainSample CamAt = Terrain.sampleAt(CurShot.CamDir);
		const double FloorM = SurfaceFloorM(TargetWorld, CamAt);
		const planet::Vec3d CamLocalM = CurShot.CamDir * (Terrain.radiusM() + FloorM + CurShot.CamAboveGroundM);
		const FVector CamWorldCm = TargetWorld->FromPlanetM(CamLocalM);

		const planet::Vec3d UpPlanet = CurShot.CamDir;
		const planet::Vec3d LookFlat = planet::normalized(CurShot.LookFlat - UpPlanet * planet::dot(CurShot.LookFlat, UpPlanet));
		const double PitchRad = FMath::DegreesToRadians(CurShot.PitchDeg);
		const planet::Vec3d LookPlanet = planet::normalized(LookFlat * FMath::Cos(PitchRad) + UpPlanet * FMath::Sin(PitchRad));

		const FVector CamForward = PlanetUnreal::Direction(LookPlanet);
		const FVector CamUp = PlanetUnreal::Direction(UpPlanet);
		Camera->SetActorLocationAndRotation(CamWorldCm, FRotationMatrix::MakeFromXZ(CamForward, CamUp).Rotator());
		Camera->GetCameraComponent()->SetFieldOfView(CurShot.FovDeg);
		if (PC && PC->GetViewTarget() != Camera)
		{
			PC->SetViewTarget(Camera);
		}

		// Golden-hour sun relative to this vista's horizon and look direction.
		const planet::Vec3d RightPlanet = planet::normalized(planet::cross(LookFlat, UpPlanet));
		const double AzRad = FMath::DegreesToRadians(CurShot.SunAzimuthOffsetDeg);
		const double ElRad = FMath::DegreesToRadians(CurShot.SunElevDeg);
		const planet::Vec3d SunHoriz = planet::normalized(LookFlat * FMath::Cos(AzRad) + RightPlanet * FMath::Sin(AzRad));
		const planet::Vec3d ToSun = planet::normalized(SunHoriz * FMath::Cos(ElRad) + UpPlanet * FMath::Sin(ElRad));
		const planet::Vec3d CamWorldM = PlanetUnreal::ToPlanetPosition(CamWorldCm);
		SunPlanetM = CamWorldM + ToSun * ASpaceSky::SunDistanceM;

		// Iconic Wyvern silhouette cruising across the bright sky in Shot 1; hidden in other vistas.
		if (CurShot.bShowShip)
		{
			const FVector CamFlatF = PlanetUnreal::Direction(LookFlat);
			const FVector CamRightF = FVector::CrossProduct(CamUp, CamFlatF).GetSafeNormal();
			FVector ShipWorldCm = CamWorldCm + CamFlatF * 32000.0 + CamRightF * 4800.0 + CamUp * 9200.0;
			const FVector ShipGroundCm = TargetWorld->GroundUnder(ShipWorldCm);
			const FVector ShipUp = TargetWorld->UpAt(ShipWorldCm);
			if (FVector::DotProduct(ShipWorldCm - ShipGroundCm, ShipUp) < 6000.0)
			{
				ShipWorldCm = ShipGroundCm + ShipUp * 6000.0;
			}
			const FVector ShipNose = (CamFlatF * 0.55 - CamRightF * 0.82 + ShipUp * 0.08).GetSafeNormal();
			const FVector ShipBankUp = (ShipUp + CamRightF * 0.14).GetSafeNormal();
			Ship->SetActorHiddenInGame(false);
			Ship->PlaceInFlight(TargetWorld, ShipWorldCm, ShipNose, ShipBankUp);
		}
		else
		{
			Ship->SetActorHiddenInGame(true);
		}

		if (GVista.bMegascansStudioMode)
		{
			const FVector CamFlatF = PlanetUnreal::Direction(LookFlat);
			const FVector CamRightF = FVector::CrossProduct(CamUp, CamFlatF).GetSafeNormal();
			StageMegascansStudioShot(GetWorld(), CamWorldCm, CamFlatF, CamRightF, CamUp, GVista.CurrentIdx);
		}

		if (GVista.bFastMode)
		{
			const double HalfFovRad = FMath::DegreesToRadians(static_cast<double>(CurShot.FovDeg) * 0.65);
			TargetWorld->SetVistaFrustumHint(LookPlanet, HalfFovRad, true);
		}
		else
		{
			TargetWorld->ClearVistaFrustumHint();
		}

		if (GVista.bTier2CloseupMode)
		{
			GVista.Tier2SubPass = 0;
			GVista.Tier2WaitFrames = 0;
			TargetWorld->SetTier2ErosionModes(0.0f, 0.0f);
		}

		GVista.SubPhase = 1;
		GVista.SubClock = 0.0;
		GVista.ShotStartTime = FPlatformTime::Seconds();
		GVista.QuietClock = 0.0;
		GVista.FrameSum = 0.0;
		GVista.FrameWorst = 0.0;
		GVista.GameSum = 0.0;
		GVista.RenderSum = 0.0;
		GVista.GpuSum = 0.0;
		GVista.FrameCount = 0;
		GVista.bLoggedTimeoutWarn = false;
	}
	else if (GVista.SubPhase == 1)
	{
		bool bCompiling = false;
#if WITH_EDITOR
		bCompiling = GShaderCompilingManager && GShaderCompilingManager->IsCompiling();
		const bool bSkipMeshCards = GVista.bMegascansBiomesMode || GVista.bMegascansStudioMode
			|| FParse::Param(FCommandLine::Get(), TEXT("VistaSkipMeshCardWait"));
		if (bSkipMeshCards)
		{
			bCompiling = bCompiling || FTextureCompilingManager::Get().GetNumRemainingTextures() > 0;
		}
		else
		{
			bCompiling = bCompiling || FAssetCompilingManager::Get().GetNumRemainingAssets() > 0;
		}
#endif
		const double MeasureStartS = GVista.bFastMode ? 0.5 : 1.5;
		const double SettleTargetS = (GVista.bMegascansBiomesMode || GVista.bMegascansStudioMode)
			? 2.2
			: (GVista.bFastMode ? 1.2 : 2.5);
		const bool bReady = GVista.SubClock >= (GVista.bMegascansStudioMode ? 1.5 : 0.6)
			&& !bCompiling && TargetWorld->IsSettled()
			&& TargetWorld->NumChunks() > 20 && !TargetWorld->IsHidden();
		if (bReady)
		{
			GVista.QuietClock += DeltaSeconds;
			// Measure steady-state FPS + Game/Render/GPU ms over the second half of the quiet settle window.
			if (GVista.QuietClock > MeasureStartS)
			{
				const double Dt = FApp::GetDeltaTime();
				GVista.FrameSum += Dt;
				GVista.FrameWorst = FMath::Max(GVista.FrameWorst, Dt);
				GVista.GameSum += FPlatformTime::ToMilliseconds(GGameThreadTime);
				GVista.RenderSum += FPlatformTime::ToMilliseconds(GRenderThreadTime);
				GVista.GpuSum += FPlatformTime::ToMilliseconds(RHIGetGPUFrameCycles());
				++GVista.FrameCount;
			}
		}
		else
		{
			GVista.QuietClock = 0.0;
			GVista.FrameSum = 0.0;
			GVista.FrameWorst = 0.0;
			GVista.GameSum = 0.0;
			GVista.RenderSum = 0.0;
			GVista.GpuSum = 0.0;
			GVista.FrameCount = 0;
		}

		const bool bTimedOut = GVista.SubClock > 150.0;
		if (bTimedOut && !GVista.bLoggedTimeoutWarn)
		{
			GVista.bLoggedTimeoutWarn = true;
			UE_LOG(LogSpaceVista, Display, TEXT("[vista] %s: settle cap reached after %.0f s (chunks=%d, settled=%d)"),
				*CurShot.Name, GVista.SubClock, TargetWorld->NumChunks(), TargetWorld->IsSettled() ? 1 : 0);
		}

		if (GVista.QuietClock >= SettleTargetS || bTimedOut)
		{
			const FString CleanWorldTag = (GVista.WorldLabel.IsEmpty() || GVista.WorldLabel == TEXT("home"))
				? TEXT("arden") : GVista.WorldLabel;
			FString ShotFileName;
			if (GVista.bTier2CloseupMode)
			{
				TargetWorld->SetTier2ErosionModes(0.0f, 0.0f);
				ShotFileName = FString::Printf(TEXT("tier2_%s_off.png"), *CurShot.Name);
			}
			else if (GVista.bMegascansBiomesMode || GVista.bMegascansStudioMode)
			{
				ShotFileName = FString::Printf(TEXT("%s.png"), *CurShot.Name);
			}
			else
			{
				ShotFileName = GVista.bBatchMultiWorld
					? FString::Printf(TEXT("vista_%s_%s.png"), *CleanWorldTag, *CurShot.Name)
					: FString::Printf(TEXT("vista_%s.png"), *CurShot.Name);
			}
			GVista.PendingPath = ShotDir / ShotFileName;
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			IFileManager::Get().Delete(*GVista.PendingPath, false, true, true);
			FScreenshotRequest::RequestScreenshot(GVista.PendingPath, false, false);
			GVista.SubPhase = 2;
			GVista.SubClock = 0.0;
		}
	}
	else if (GVista.SubPhase == 2)
	{
		const bool bWritten = IFileManager::Get().FileSize(*GVista.PendingPath) > 0;
		if (!bWritten && GVista.SubClock < 20.0)
		{
			return;
		}

		const bool bShotOk = bWritten && CurShot.bFound && TargetWorld->NumChunks() > 20 && !TargetWorld->IsHidden();
		if (!bShotOk)
		{
			++TestFailures;
		}

		if (GVista.bTier2CloseupMode)
		{
			const TCHAR* PassLabel = GVista.Tier2SubPass == 0 ? TEXT("off") : (GVista.Tier2SubPass == 1 ? TEXT("on") : TEXT("mask"));
			UE_LOG(LogSpaceVista, Display,
				TEXT("[vista] tier2_%s_%s: %s (patches=%d, H=%.0fm, slope=%.1f deg, forest=%.2f): %s"),
				*CurShot.Name, PassLabel, *CurShot.Summary,
				TargetWorld->NumChunks(), CurShot.GroundHeightM, CurShot.LocalSlopeDeg, CurShot.ForestCover,
				bShotOk ? TEXT("ok") : TEXT("FAILED"));

			if (GVista.Tier2SubPass < 2)
			{
				++GVista.Tier2SubPass;
				if (GVista.Tier2SubPass == 1)
				{
					TargetWorld->SetTier2ErosionModes(1.0f, 0.0f);
				}
				else
				{
					TargetWorld->SetTier2ErosionModes(1.0f, 1.0f);
				}
				GVista.Tier2WaitFrames = 0;
				GVista.SubPhase = 3;
				GVista.SubClock = 0.0;
				return;
			}

			// Finished all 3 passes (off, on, mask) for this close-up spot; restore default production shader state.
			TargetWorld->SetTier2ErosionModes(1.0f, 0.0f);
			++GVista.CurrentIdx;
			GVista.SubPhase = 0;
			GVista.SubClock = 0.0;
			return;
		}

		const double AvgMs = GVista.FrameCount > 0 ? (GVista.FrameSum / GVista.FrameCount) * 1000.0 : 0.0;
		const double Fps = AvgMs > 0.0 ? 1000.0 / AvgMs : 0.0;
		const double GameMs = GVista.FrameCount > 0 ? GVista.GameSum / GVista.FrameCount : 0.0;
		const double RenderMs = GVista.FrameCount > 0 ? GVista.RenderSum / GVista.FrameCount : 0.0;
		const double GpuMs = GVista.FrameCount > 0 ? GVista.GpuSum / GVista.FrameCount : 0.0;
		const double ShotElapsedS = FPlatformTime::Seconds() - GVista.ShotStartTime;
		const int32 TotalRingTrees = TargetWorld->NumTrees();
		const int32 EstFrustumTrees = FMath::RoundToInt32(TotalRingTrees * (static_cast<double>(CurShot.FovDeg) / 360.0));
		const FString ShotTag = GVista.bBatchMultiWorld
			? FString::Printf(TEXT("%s/%s"), *GVista.WorldLabel, *CurShot.Name)
			: CurShot.Name;
		UE_LOG(LogSpaceVista, Display,
			TEXT("[vista] %s: %s (%.1fs; %.1f fps, avg %.1f ms [game %.1f / render %.1f / gpu %.1f], worst %.0f ms; %d terrain patches, %d loaded 360deg-2.4km-ring trees (~%d in-frustum), %d cover; H=%.0fm, slope=%.1f deg, forest=%.2f): %s"),
			*ShotTag, *CurShot.Summary, ShotElapsedS, Fps, AvgMs, GameMs, RenderMs, GpuMs, GVista.FrameWorst * 1000.0,
			TargetWorld->NumChunks(), TotalRingTrees, EstFrustumTrees, TargetWorld->NumCover(),
			CurShot.GroundHeightM, CurShot.LocalSlopeDeg, CurShot.ForestCover,
			bShotOk ? TEXT("ok") : TEXT("FAILED"));

		++GVista.CurrentIdx;
		GVista.SubPhase = 0;
		GVista.SubClock = 0.0;
	}
	else if (GVista.SubPhase == 3)
	{
		// Flush TSR/Lumen temporal history cleanly after flipping Tier2ErosionWeight / Tier2DebugMask at the exact same camera pose.
		++GVista.Tier2WaitFrames;
		if (GVista.Tier2WaitFrames >= 20 && GVista.SubClock >= 0.45)
		{
			const TCHAR* PassLabel = GVista.Tier2SubPass == 1 ? TEXT("on") : TEXT("mask");
			const FString ShotFileName = FString::Printf(TEXT("tier2_%s_%s.png"), *CurShot.Name, PassLabel);
			GVista.PendingPath = ShotDir / ShotFileName;
			IFileManager::Get().MakeDirectory(*ShotDir, true);
			IFileManager::Get().Delete(*GVista.PendingPath, false, true, true);
			FScreenshotRequest::RequestScreenshot(GVista.PendingPath, false, false);
			GVista.SubPhase = 2;
			GVista.SubClock = 0.0;
		}
	}
}
