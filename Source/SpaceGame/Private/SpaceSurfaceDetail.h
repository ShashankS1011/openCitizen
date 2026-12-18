#pragma once

#include "CoreMinimal.h"
#include "PlanetActor.h"
#include "PlanetBiomeRuntime.h"
#include "PlanetPreview.h"
#include "PlanetUnreal.h"
#include "SpaceSite.h"
#include "SpaceSystem.h"

// Fixed surface inspections. Coordinate choices come from the seed 42
// PlanetCore survey, using the same relief stamps, biome masks and terrain
// radii as Helion. Never move the camera to follow changing scatter.
namespace SpaceSurfaceDetail
{
	inline constexpr int32 First = 366;
	inline constexpr int32 Dolly = 368;
	inline constexpr int32 Last = 381;
	inline constexpr double BaselineM = .12;
	inline constexpr double TrackM = 1.20;
	inline constexpr int32 RiverBank = 376;
	inline constexpr int32 RiverLeft = 386;
	inline constexpr int32 RiverDolly = RiverLeft + 2;
	inline bool IsRiverPair(int32 Id) { return Id >= RiverLeft && Id <= RiverDolly; }
	inline bool IsShot(int32 Id) { return (Id >= First && Id <= Last) || IsRiverPair(Id); }
	inline bool IsMoving(int32 Id) { return Id == Dolly || Id == RiverDolly; }

	struct FLens
	{
		int32 WorldId;
		planet::Vec3d Station; // unit radial, or place report metres if Asset is set
		double BearingDeg;     // east from north, or +X from +Y on a place
		double HeightM;
		double PitchDeg;
		float Fov;
		const TCHAR* Asset = nullptr;
	};

	inline const FLens Lenses[] = {
		// 366–368. One sunlit erg. All three share a single optical axis.
		{FSpaceSystem::Kharis, {-0.132333266439, 0.892838994598, 0.430495570614}, 170.2492, 0.26, -11.5, 65.f},
		// 369–371. Salt gravel at a stone foot, red talus and the rift shoulder.
		{FSpaceSystem::Kharis, {-0.585810650989, -0.756468000176, -0.290829926069}, -177.2452, 0.48, -18, 64.f},
		{FSpaceSystem::Kharis, {-0.389947403534, 0.668015483402, -0.633795184907}, -69.3031, 0.81, -12, 72.f},
		{FSpaceSystem::Kharis, {-0.519068625899, 0.13770078921, -0.843567575395}, -99.6869, 1.62, -9.5, 72.f},
		// 372–373. Just off Mos Karris's postern wheel rut, then along
		// the verge of the caravan tiles below Sirocco Arch.
		{FSpaceSystem::Kharis, {551.8, 55.8, 0.}, -99.8, .68, -8., 71.f, TEXT("mos_karran_v2")},
		{FSpaceSystem::Kharis, {4.8, -35.8, 0.}, -12., .72, -8.5, 70.f, TEXT("kharis_loc_06")},
		// 374–376. Meadow, an opening between highland pines and the wet
		// boundary of an inland reach near Arden's starting valley.
		{FSpaceSystem::Home, {-0.219720720434, 0.975543405468, 0.006153784207}, -192.2904, 0.68, -12.5, 68.f},
		{FSpaceSystem::Home, {-0.258916487165, 0.787588234046, -0.559166367253}, -200.0164, 0.93, -15, 74.f},
		{FSpaceSystem::Home, {0.87315731833, 0.077609377014, -0.481220409008}, 164, 0.54, -12.5, 67.f},
		// 377–378. Full snow cover followed by the edge of a thaw.
		{FSpaceSystem::Vesper, {-0.244012920296, 0.533869407947, 0.809593200309}, -241.559, 0.32, -14.5, 67.f},
		{FSpaceSystem::Vesper, {-0.766231266733, 0.620512576497, -0.166894542424}, -16.9584, 1.54, -12, 72.f},
		// 379–381. Cinder ash and sulphur exposures, then a Pelagos beach.
		{FSpaceSystem::Cinder, {-0.939957625662, -0.315690190738, 0.129689496228}, 184.9266, 0.39, -14, 62.f},
		{FSpaceSystem::Cinder, {0.739542862709, -0.432948212572, 0.515395187644}, -219.9883, 1.63, -10, 70.f},
		{FSpaceSystem::Pelagos, {0.521108338893, 0.601357612698, 0.605652640369}, 151, 0.47, -14, 70.f},
	};

	inline const FLens& Lens(int32 Id)
	{
		check(IsShot(Id));
		static_assert(UE_ARRAY_COUNT(Lenses) == Last - Dolly + 1);
		// Keep the exact centre, horizon and lighting of the original river margin.
		if (IsRiverPair(Id)) { return Lenses[RiverBank - Dolly]; }
		return Lenses[FMath::Max(0, Id - Dolly)];
	}

	inline double LateralM(int32 Id, double Seconds)
	{
		if (Id == First || Id == RiverLeft) { return -.5 * BaselineM; }
		if (Id == First + 1 || Id == RiverLeft + 1) { return .5 * BaselineM; }
		// Steady at both ends for exact stills. No orbit or toe-in.
		if (IsMoving(Id)) { return TrackM * (FMath::SmoothStep(.35, 5.65, Seconds) - .5); }
		return 0.;
	}

	struct FPass
	{
		int32 Shot = INDEX_NONE;
		planet::Vec3d CentreM{}, Up{}, Forward{}, Right{};
		double OffsetM = 0.;
		double MinAirM = 0.;
		double MaxAirM = 0.;

		FVector Eye(const APlanetActor& Land) const { return Land.FromPlanetM(CentreM + Right * OffsetM); }

		void Begin(int32 Id, const APlanetActor& Land, const ASpaceSite* Site, FString& Note)
		{
			Shot = Id;
			const auto& L = Lens(Id);
			const auto& Ground = Land.Terrain();
			const double Angle = FMath::DegreesToRadians(L.BearingDeg);
			const double X = FMath::Sin(Angle), Y = FMath::Cos(Angle);
			if (Site)
			{
				Up = planet::normalized(Land.ToPlanetM(Site->ToWorld(FVector(L.Station.x, L.Station.y, L.Station.z))));
				const auto Aim = PlanetUnreal::ToPlanetPosition(Site->ToWorldDirection(FVector(X, Y, 0.)));
				Forward = planet::normalized(Aim - Up * planet::dot(Aim, Up));
			}
			else
			{
				Up = planet::normalized(L.Station);
				const auto East = planet::normalized(planet::cross({0., 0., 1.}, Up));
				Forward = East * X + planet::cross(Up, East) * Y;
			}
			// The Y mirror from core to Unreal flips the cross-product sign.
			Right = planet::normalized(planet::cross(Forward, Up));
			const auto At = Ground.sampleAt(Up);
			CentreM = Up * (Ground.radiusM() + At.heightM + L.HeightM);
			OffsetM = LateralM(Id, 0.);
			MinAirM = MaxAirM = Land.HeightAboveGroundM(Eye(Land));
			const double Slope = Ground.slopeDegAt(Up, 3.);
			const auto Mix = planet::groundMixAt(Ground, Up, At, Slope);
			const auto Biomes = FPlanetBiomeRuntime::GetBiomeRegistry();
			const auto Zone = Biomes ? Biomes->resolveAt(Ground, Up, At, Slope).primary : planet::ERuntimeBiomeId::Unknown;
			Note = FString::Printf(TEXT("%s h=%.3fm slope=%.2f sand=%.2f rock=%.2f snow=%.2f forest=%.2f lens=%.0f pitch=%.1f"),
				ANSI_TO_TCHAR(planet::BiomeRegistry::biomeIdToString(Zone)), At.heightM, Slope,
				Mix.sand, Mix.rock, Mix.snow, Mix.forest, L.Fov, L.PitchDeg);
		}

		FVector Direction() const
		{
			const double Pitch = FMath::DegreesToRadians(Lens(Shot).PitchDeg);
			return PlanetUnreal::Direction(Forward * FMath::Cos(Pitch) + Up * FMath::Sin(Pitch));
		}

		FVector Move(const APlanetActor& Land, double Seconds)
		{
			OffsetM = LateralM(Shot, Seconds);
			const FVector At = Eye(Land);
			const double Air = Land.HeightAboveGroundM(At);
			MinAirM = FMath::Min(MinAirM, Air);
			MaxAirM = FMath::Max(MaxAirM, Air);
			return At;
		}

		// Compare the drawn triangles with the analytic surface. Use the
		// bed rather than the water plane when a sample crosses the strand.
		bool Verify(const APlanetActor& Land, const FVector& EyeCm, const FVector& Facing, FString& Note) const
		{
			const auto& Terrain = Land.Terrain();
			const auto Actual = Land.ToPlanetM(EyeCm);
			const double ErrorCm = FVector::Dist(EyeCm, Eye(Land));
			const double AxisError = FVector::Dist(Facing, Direction());
			int32 Drawn = 0, Level = INDEX_NONE;
			double ClearanceCm = 0., WorstCm = 0.;
			for (double DistanceM : {0., .5, 1., 2., 4., 10.})
			{
				const auto D = planet::normalized(Actual + Forward * DistanceM);
				const auto Foot = Land.FromPlanetM(D * (Terrain.radiusM() + Terrain.heightAt(D)));
				double RiseCm = 0.;
				int32 Depth = INDEX_NONE;
				if (!Land.VisibleGround(Foot, RiseCm, Depth)) { continue; }
				++Drawn;
				WorstCm = FMath::Max(WorstCm, FMath::Abs(RiseCm));
				if (DistanceM == 0.)
				{
					Level = Depth;
					ClearanceCm = FVector::DotProduct(EyeCm - Foot, Land.UpAt(Foot)) - RiseCm;
				}
			}
			Note += FString::Printf(TEXT(" shift=%+.4fm pose_err=%.4fcm axis_err=%.7f air=%.3f..%.3fm drawn=%d/6 depth=%d eye=%.1fcm relief_err=%.2fcm settled=%d"),
				OffsetM, ErrorCm, AxisError, MinAirM, MaxAirM, Drawn, Level, ClearanceCm, WorstCm, Land.IsSettled());
			return ErrorCm < .5 && AxisError < .0001 && MinAirM > .08 && ClearanceCm > 8.
				&& Drawn == 6 && Level >= Land.MaxLevel - 1 && OffsetM == LateralM(Shot, 6.);
		}
	};
}
