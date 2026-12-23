#include "SpaceSystem.h"
#include "PlanetSizes.h"

#include "Engine/World.h"
#include "Misc/Crc.h"
#include "PlanetUnreal.h"

namespace
{
	constexpr double StationHeightM = 300000.0;
	constexpr double StationReachM = 260.0;
	constexpr double GroundArriveHeightM = 200000.0;

	FSpacePlace Make(const TCHAR* Name, const TCHAR* What, const FSpacePlace::EKind Kind, const int32 Parent, const planet::Vec3d& CentreM,
		const double RadiusM, const FLinearColor& Colour)
	{
		FSpacePlace Place;
		Place.Name = Name;
		Place.What = What;
		Place.Kind = Kind;
		Place.Parent = Parent;
		Place.CentreM = CentreM;
		Place.RadiusM = RadiusM;
		Place.Colour = Colour;
		return Place;
	}

	const TCHAR* ArchetypeDescriptor(const EPlanetArchetype Archetype, const bool bMoon)
	{
		switch (Archetype)
		{
		case EPlanetArchetype::Earthlike: return bMoon ? TEXT("living moon") : TEXT("living world");
		case EPlanetArchetype::Moon: return bMoon ? TEXT("barren moon") : TEXT("airless rock");
		case EPlanetArchetype::Volcanic: return bMoon ? TEXT("volcanic moon") : TEXT("volcanic world");
		case EPlanetArchetype::IceMoon: return bMoon ? TEXT("ice moon") : TEXT("frozen world");
		case EPlanetArchetype::Desert: return bMoon ? TEXT("desert moon") : TEXT("desert world");
		case EPlanetArchetype::Alpine: return bMoon ? TEXT("alpine moon") : TEXT("alpine world");
		case EPlanetArchetype::Ocean: return bMoon ? TEXT("ocean moon") : TEXT("ocean world");
		case EPlanetArchetype::Toxic: return bMoon ? TEXT("toxic moon") : TEXT("toxic world");
		default: return TEXT("world");
		}
	}

	FLinearColor ArchetypeMapColour(const EPlanetArchetype Archetype)
	{
		switch (Archetype)
		{
		case EPlanetArchetype::Earthlike: return FLinearColor(0.35f, 0.75f, 0.55f);
		case EPlanetArchetype::Moon: return FLinearColor(0.80f, 0.80f, 0.78f);
		case EPlanetArchetype::Volcanic: return FLinearColor(0.88f, 0.42f, 0.25f);
		case EPlanetArchetype::IceMoon: return FLinearColor(0.76f, 0.88f, 1.0f);
		case EPlanetArchetype::Desert: return FLinearColor(0.92f, 0.68f, 0.36f);
		case EPlanetArchetype::Alpine: return FLinearColor(0.42f, 0.82f, 0.66f);
		case EPlanetArchetype::Ocean: return FLinearColor(0.18f, 0.62f, 0.92f);
		case EPlanetArchetype::Toxic: return FLinearColor(0.74f, 0.82f, 0.28f);
		default: return FLinearColor::White;
		}
	}

	double TerrainOffsetForArchetype(const EPlanetArchetype Archetype)
	{
		switch (Archetype)
		{
		case EPlanetArchetype::Moon: return 4050.0;
		case EPlanetArchetype::Volcanic: return planet::kVolcanicDropM;
		case EPlanetArchetype::IceMoon: return 3100.0;
		case EPlanetArchetype::Desert: return planet::kDesertDropM;
		case EPlanetArchetype::Toxic: return 120.0;
		default: return 0.0;
		}
	}

	FSpaceBody MakeBody(const int32 PlaceIndex, const double PlaceRadiusM, const bool bLandable, const EPlanetArchetype Archetype,
		const double SurfaceGravityCm, const uint32 Seed)
	{
		FSpaceBody Body;
		Body.PlaceIndex = PlaceIndex;
		Body.bLandable = bLandable;
		Body.SurfaceGravityCm = SurfaceGravityCm;
		Body.Archetype = Archetype;
		Body.Seed = Seed;
		Body.TerrainRadiusOffsetM = bLandable ? TerrainOffsetForArchetype(Archetype) : 0.0;
		Body.Visual = FPlanetVisualConfig::MakeVisualConfig(Archetype);
		if (bLandable)
		{
			const double TerrainRadiusM = FMath::Max(PlaceRadiusM - Body.TerrainRadiusOffsetM, 20000.0);
			Body.Terrain = FPlanetVisualConfig::MakeTerrainForArchetype(Archetype, TerrainRadiusM, Seed);
		}
		return Body;
	}
}

FVector2D FSpaceSystem::DegreesAt(const planet::Vec3d& Dir)
{
	return FVector2D(FMath::RadiansToDegrees(FMath::Atan2(Dir.y, Dir.x)), FMath::RadiansToDegrees(FMath::Asin(FMath::Clamp(Dir.z, -1.0, 1.0))));
}

planet::Vec3d FSpaceSystem::DirectionAt(const FVector2D& Degrees)
{
	const double Lon = FMath::DegreesToRadians(Degrees.X);
	const double Lat = FMath::DegreesToRadians(Degrees.Y);
	return planet::Vec3d(FMath::Cos(Lat) * FMath::Cos(Lon), FMath::Cos(Lat) * FMath::Sin(Lon), FMath::Sin(Lat));
}

FString FSpaceSystem::DegreesText(const FVector2D& Degrees)
{
	return FString::Printf(TEXT("%.1f° %s  %.1f° %s"), FMath::Abs(Degrees.Y), Degrees.Y >= 0.0 ? TEXT("N") : TEXT("S"), FMath::Abs(Degrees.X),
		Degrees.X >= 0.0 ? TEXT("E") : TEXT("W"));
}

void FSpaceSystem::Build(const planet::Vec3d& SunM, const planet::Vec3d& SiteDir, const double HomeRadiusM, const uint32 BaseSeed)
{
	HomeRadius = HomeRadiusM;
	const double Far = planet::length(SunM);
	const planet::Vec3d ToSun = planet::normalized(SunM);

	// The plane of the orbits holds the line from star to planet; it is tipped a little from the
	// planet's equator, as real ones are.
	const planet::Vec3d Pole(0.0, 0.0, 1.0);
	planet::Vec3d Side = planet::cross(Pole, ToSun);
	Side = planet::length(Side) > 1.0e-6 ? planet::normalized(Side) : planet::Vec3d(1.0, 0.0, 0.0);
	AxisX = ToSun * -1.0;
	AxisY = Side;
	AxisZ = planet::cross(AxisX, AxisY);
	const auto OnOrbit = [this, &SunM](const double RadiusM, const double Degrees, const double LiftM)
	{
		const double A = FMath::DegreesToRadians(Degrees);
		return SunM + (AxisX * FMath::Cos(A) + AxisY * FMath::Sin(A)) * RadiusM + AxisZ * LiftM;
	};

	// The local compass at the site: the moon and the station are set where they can be seen from it.
	const planet::Vec3d Up = planet::normalized(SiteDir);
	const planet::Vec3d SitePole = FMath::Abs(Up.z) < 0.999 ? Pole : planet::Vec3d(1.0, 0.0, 0.0);
	const planet::Vec3d East = planet::normalized(planet::cross(SitePole, Up));
	const planet::Vec3d North = planet::cross(Up, East);
	// The moon: square to the sun, so half of it is lit, and well up in the site's sky.
	planet::Vec3d Across = planet::cross(ToSun, Up);
	Across = planet::length(Across) > 1.0e-6 ? planet::normalized(Across) : East;
	const planet::Vec3d MoonDir = planet::normalized(Up * 0.62 + Across * 0.70 - ToSun * 0.12);
	const planet::Vec3d StationDir = planet::normalized(Up + East * 0.20 + North * 0.12);
	StationAhead = planet::normalized(North - StationDir * planet::dot(North, StationDir));

	Places.Reset();
	Places.SetNum(Count);
	Places[Sun] = Make(TEXT("HELION"), TEXT("star"), FSpacePlace::EKind::Star, -1, SunM, 6.96e7, FLinearColor(1.f, 0.82f, 0.42f));
	Places[Cinder] = Make(TEXT("CINDER"), TEXT("scorched volcanic world"), FSpacePlace::EKind::World, Sun, OnOrbit(Far * 0.40, 142.0, Far * 0.012), planet::kCinderRadiusM,
		FLinearColor(0.85f, 0.45f, 0.3f));
	Places[Home] = Make(TEXT("ARDEN"), TEXT("living world"), FSpacePlace::EKind::World, Sun, planet::Vec3d(0.0, 0.0, 0.0), HomeRadiusM,
		FLinearColor(0.35f, 0.75f, 0.55f));
	Places[Moon] = Make(TEXT("PALE"), TEXT("moon of Arden"), FSpacePlace::EKind::Moon, Home, MoonDir * 3.84e7, 1.74e5, FLinearColor(0.8f, 0.8f, 0.78f));
	Places[Giant] = Make(TEXT("BRANNOCH"), TEXT("ringed giant"), FSpacePlace::EKind::Giant, Sun, OnOrbit(Far * 3.3, -38.0, -Far * 0.05), 6.4e6,
		FLinearColor(0.45f, 0.7f, 0.95f));
	Places[Station] = Make(TEXT("HIGHPORT"), TEXT("station over Arden"), FSpacePlace::EKind::Station, Home, StationDir * (HomeRadiusM + StationHeightM),
		StationReachM, FLinearColor(0.42f, 0.95f, 1.f));
	Places[Station].bServices = true;
	Places[Outpost] = Make(TEXT("FALLOW"), TEXT("outpost on Arden"), FSpacePlace::EKind::Outpost, Home, Up * HomeRadiusM, 0.0, FLinearColor(0.42f, 0.95f, 1.f));
	Places[Outpost].bServices = true;
	Places[Camp] = Make(TEXT("RAIDER CAMP"), TEXT("raiders, Arden"), FSpacePlace::EKind::Outpost, Home, Up * HomeRadiusM, 0.0, FLinearColor(1.f, 0.3f, 0.2f));
	Places[Camp].bExists = false;
	Places[Meridian] = Make(TEXT("MERIDIAN"), TEXT("the capital, Arden"), FSpacePlace::EKind::Outpost, Home, Up * HomeRadiusM, 0.0, FLinearColor(1.f, 0.82f, 0.4f));
	Places[Meridian].bServices = true;
	Places[Meridian].bExists = false;
	Places[Tycho] = Make(TEXT("TYCHO DEEP"), TEXT("Concord base on Pale"), FSpacePlace::EKind::Outpost, Moon, planet::Vec3d(0.0, 0.0, 0.0), 0.0, FLinearColor(0.35f, 0.62f, 1.f));
	Places[Tycho].bServices = true;
	Places[Tycho].bExists = false;
	Places[Tycho].Ground = Moon;
	Places[Kiln] = Make(TEXT("THE KILN"), TEXT("Guild claim on Cinder"), FSpacePlace::EKind::Outpost, Cinder, Places[Cinder].CentreM, 0.0, FLinearColor(0.95f, 0.62f, 0.3f));
	Places[Kiln].bServices = true;
	Places[Kiln].bExists = false;
	Places[Kiln].Ground = Cinder;
	Places[Mark] = Make(TEXT("MARK"), TEXT("point on Arden"), FSpacePlace::EKind::Mark, Home, Up * HomeRadiusM, 0.0, FLinearColor(1.f, 0.66f, 0.18f));
	Places[Mark].bExists = false;

	// Round the giant: the rings lie square to its pole. On their sunward side, a station
	// just outside them and a rich patch of rock within.
	const planet::Vec3d GiantM = Places[Giant].CentreM;
	const double GiantR = Places[Giant].RadiusM;
	const planet::Vec3d Lean = GiantPole();
	const planet::Vec3d Sunward = planet::normalized(SunM - GiantM);
	const planet::Vec3d RingX = planet::normalized(Sunward - Lean * planet::dot(Sunward, Lean));
	const planet::Vec3d RingY = planet::cross(Lean, RingX);
	const auto InRings = [&](const double Radii, const double Degrees, const double LiftRadii)
	{
		const double A = FMath::DegreesToRadians(Degrees);
		return GiantM + (RingX * FMath::Cos(A) + RingY * FMath::Sin(A)) * (GiantR * Radii) + Lean * (GiantR * LiftRadii);
	};
	// And a moon of its own, well outside the rings: ice over rock, white and blue.
	Places[Hale] = Make(TEXT("HALE"), TEXT("ice moon of Brannoch"), FSpacePlace::EKind::Moon, Giant, InRings(4.6, 70.0, 0.15), 1.5e5, FLinearColor(0.78f, 0.88f, 1.f));
	Places[Anchorage] = Make(TEXT("ANCHORAGE"), TEXT("refinery at Brannoch"), FSpacePlace::EKind::Station, Giant, InRings(2.75, -28.0, 0.06), StationReachM,
		FLinearColor(0.42f, 0.95f, 1.f));
	Places[Anchorage].bServices = true;
	Places[Rings] = Make(TEXT("THE RINGS"), TEXT("rock and ice, Brannoch"), FSpacePlace::EKind::Field, Giant, InRings(1.9, 34.0, 0.004), 2500.0, FLinearColor(0.75f, 0.7f, 0.6f));
	Places[Shoals] = Make(TEXT("THE SHOALS"), TEXT("drifting rocks, Arden"), FSpacePlace::EKind::Field, Home, planet::normalized(planet::cross(MoonDir, AxisZ)) * 1.5e7, 2500.0,
		FLinearColor(0.75f, 0.7f, 0.6f));

	// Three additional diverse landable worlds in Helion (bringing Helion to 7 landable worlds + Brannoch gas giant):
	// Kharis: arid desert world in inner-mid orbit (0.78g, golden dunes & red mesas).
	Places[Kharis] = Make(TEXT("KHARIS"), TEXT("desert world"), FSpacePlace::EKind::World, Sun, OnOrbit(Far * 0.68, -118.0, Far * 0.018), planet::kKharisRadiusM,
		FLinearColor(0.92f, 0.68f, 0.36f));
	// Vesper: emerald alpine moon orbiting Brannoch (0.62g, snowy peaks & conifer fjords under Brannoch's rings).
	Places[Vesper] = Make(TEXT("VESPER"), TEXT("alpine moon of Brannoch"), FSpacePlace::EKind::Moon, Giant, InRings(3.55, -125.0, -0.08), planet::kVesperRadiusM,
		FLinearColor(0.42f, 0.82f, 0.66f));
	// Pelagos: oceanic archipelago world in mid-outer orbit (0.92g, deep blue ocean & volcanic island chains).
	Places[Pelagos] = Make(TEXT("PELAGOS"), TEXT("ocean world"), FSpacePlace::EKind::World, Sun, OnOrbit(Far * 1.72, 54.0, -Far * 0.022), planet::kPelagosRadiusM,
		FLinearColor(0.18f, 0.62f, 0.92f));

	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		Places[Index].WorldPlace = Index;
	}

	// Build physical & visual descriptors for every celestial body in Helion.
	SystemBodies.Reset();
	SystemBodies.Add(MakeBody(Sun, Places[Sun].RadiusM, false, EPlanetArchetype::Volcanic, 27400.0, BaseSeed));
	SystemBodies.Add(MakeBody(Cinder, Places[Cinder].RadiusM, true, EPlanetArchetype::Volcanic, 520.0, BaseSeed + 11u));
	SystemBodies.Add(MakeBody(Kharis, Places[Kharis].RadiusM, true, EPlanetArchetype::Desert, 765.0, BaseSeed + 31u));
	SystemBodies.Add(MakeBody(Home, Places[Home].RadiusM, true, EPlanetArchetype::Earthlike, 981.0, BaseSeed));
	SystemBodies.Add(MakeBody(Moon, Places[Moon].RadiusM, true, EPlanetArchetype::Moon, 260.0, BaseSeed + 5u));
	SystemBodies.Add(MakeBody(Pelagos, Places[Pelagos].RadiusM, true, EPlanetArchetype::Ocean, 902.5, BaseSeed + 47u));
	SystemBodies.Add(MakeBody(Giant, Places[Giant].RadiusM, false, EPlanetArchetype::Ocean, 2400.0, BaseSeed + 19u));
	SystemBodies.Add(MakeBody(Vesper, Places[Vesper].RadiusM, true, EPlanetArchetype::Alpine, 608.0, BaseSeed + 37u));
	SystemBodies.Add(MakeBody(Hale, Places[Hale].RadiusM, true, EPlanetArchetype::IceMoon, 190.0, BaseSeed + 23u));

	// Until a station says otherwise, ships come out 2.5 km ahead of it, level with it.
	Approaches.Reset();
	Approaches.Add(Station, TPair<planet::Vec3d, planet::Vec3d>(Places[Station].CentreM + StationAhead * 2500.0, Places[Station].CentreM));
	Approaches.Add(Anchorage, TPair<planet::Vec3d, planet::Vec3d>(Places[Anchorage].CentreM + AnchorageForward() * 2500.0, Places[Anchorage].CentreM));
}

const FSpaceBody* FSpaceSystem::BodyFor(const int32 PlaceIndex) const
{
	return SystemBodies.FindByPredicate([PlaceIndex](const FSpaceBody& Body) { return Body.PlaceIndex == PlaceIndex; });
}

void FSpaceSystem::SyncLandableWorlds(UWorld* World, const FSpaceSystem& InSystem, TMap<int32, TObjectPtr<APlanetActor>>& InOutWorlds)
{
	if (!World)
	{
		return;
	}
	TSet<int32> WantedIndices;
	for (const FSpaceBody& Body : InSystem.Bodies())
	{
		if (!Body.bLandable || Body.PlaceIndex == FSpaceSystem::Home)
		{
			continue;
		}
		WantedIndices.Add(Body.PlaceIndex);
		APlanetActor* Actor = nullptr;
		if (TObjectPtr<APlanetActor>* Found = InOutWorlds.Find(Body.PlaceIndex))
		{
			Actor = Found->Get();
		}
		if (!IsValid(Actor))
		{
			Actor = World->SpawnActor<APlanetActor>();
			InOutWorlds.Add(Body.PlaceIndex, Actor);
		}
		const FVector CentreCm = PlanetUnreal::Position(InSystem.Place(Body.PlaceIndex).CentreM);
		Actor->ConfigurePlanet(Body.Terrain, Body.Visual, CentreCm);
		Actor->SurfaceGravityCm = Body.SurfaceGravityCm;
		Actor->SystemPlace = Body.PlaceIndex;
		Actor->SetActorHiddenInGame(true);
	}
	for (auto It = InOutWorlds.CreateIterator(); It; ++It)
	{
		if (!WantedIndices.Contains(It.Key()))
		{
			if (IsValid(It.Value()))
			{
				It.Value()->Destroy();
			}
			It.RemoveCurrent();
		}
	}
}

TFunction<FString(int32)> FSpaceSystem::NameOfWorld;

const FSpacePlace& FSpaceSystem::Elsewhere(const int32 WorldPlace) const
{
	const int32 Here = IndexOfWorld(WorldPlace);
	if (Here >= 0)
	{
		return Places[Here];
	}
	static FSpacePlace Away;
	Away.Name = NameOfWorld && WorldPlace >= 0 ? NameOfWorld(WorldPlace) : FString(TEXT("ELSEWHERE"));
	Away.What = TEXT("in another system");
	Away.Kind = FSpacePlace::EKind::Station;
	Away.bExists = false;
	Away.WorldPlace = WorldPlace;
	Away.CentreM = planet::Vec3d(1.0e15, 0.0, 0.0);
	return Away;
}

void FSpaceSystem::MakeElsewhere(const FString& StarName, const FLinearColor& StarColour, const uint32 StarSeed)
{
	Places.SetNum(Count);
	const uint32 Seed = StarSeed != 0u ? StarSeed : FCrc::StrCrc32(*StarName);
	uint32 Dice = Seed ^ 0x9E3779B9u;
	const auto Roll = [&Dice]() -> uint32
	{
		Dice = Dice * 1664525u + 1013904223u;
		return Dice >> 16;
	};

	const FString Word = StarName.ToUpper();
	Places[Sun].Name = Word;
	Places[Sun].Colour = StarColour;

	// Choose diverse planet archetypes per orbital slot from the star's seed so every system feels distinct.
	static const EPlanetArchetype InnerPool[] = {EPlanetArchetype::Volcanic, EPlanetArchetype::Toxic, EPlanetArchetype::Desert};
	static const EPlanetArchetype MidInnerPool[] = {EPlanetArchetype::Desert, EPlanetArchetype::Toxic, EPlanetArchetype::Alpine, EPlanetArchetype::Volcanic};
	static const EPlanetArchetype PrimePool[] = {EPlanetArchetype::Earthlike, EPlanetArchetype::Ocean, EPlanetArchetype::Alpine, EPlanetArchetype::Desert, EPlanetArchetype::Toxic};
	static const EPlanetArchetype PrimeMoonPool[] = {EPlanetArchetype::Moon, EPlanetArchetype::IceMoon, EPlanetArchetype::Volcanic, EPlanetArchetype::Desert};
	static const EPlanetArchetype OuterPool[] = {EPlanetArchetype::Ocean, EPlanetArchetype::Alpine, EPlanetArchetype::IceMoon, EPlanetArchetype::Toxic, EPlanetArchetype::Desert};
	static const EPlanetArchetype GiantMoonAPool[] = {EPlanetArchetype::Alpine, EPlanetArchetype::IceMoon, EPlanetArchetype::Toxic, EPlanetArchetype::Ocean};
	static const EPlanetArchetype GiantMoonBPool[] = {EPlanetArchetype::IceMoon, EPlanetArchetype::Moon, EPlanetArchetype::Volcanic, EPlanetArchetype::Toxic};

	const EPlanetArchetype CinderType = InnerPool[Roll() % UE_ARRAY_COUNT(InnerPool)];
	const EPlanetArchetype KharisType = MidInnerPool[Roll() % UE_ARRAY_COUNT(MidInnerPool)];
	const EPlanetArchetype HomeType = PrimePool[Roll() % UE_ARRAY_COUNT(PrimePool)];
	const EPlanetArchetype MoonType = PrimeMoonPool[Roll() % UE_ARRAY_COUNT(PrimeMoonPool)];
	const EPlanetArchetype PelagosType = OuterPool[Roll() % UE_ARRAY_COUNT(OuterPool)];
	const EPlanetArchetype VesperType = GiantMoonAPool[Roll() % UE_ARRAY_COUNT(GiantMoonAPool)];
	const EPlanetArchetype HaleType = GiantMoonBPool[Roll() % UE_ARRAY_COUNT(GiantMoonBPool)];

	Places[Cinder].Name = Word + TEXT(" I");
	Places[Cinder].What = ArchetypeDescriptor(CinderType, false);
	Places[Cinder].Colour = ArchetypeMapColour(CinderType);

	Places[Kharis].Name = Word + TEXT(" II");
	Places[Kharis].What = ArchetypeDescriptor(KharisType, false);
	Places[Kharis].Colour = ArchetypeMapColour(KharisType);

	Places[Home].Name = Word + TEXT(" PRIME");
	Places[Home].What = ArchetypeDescriptor(HomeType, false);
	Places[Home].Colour = ArchetypeMapColour(HomeType);

	Places[Moon].Name = Word + TEXT(" PRIME A");
	Places[Moon].What = FString::Printf(TEXT("%s of %s Prime"), ArchetypeDescriptor(MoonType, true), *StarName);
	Places[Moon].Colour = ArchetypeMapColour(MoonType);

	Places[Pelagos].Name = Word + TEXT(" III");
	Places[Pelagos].What = ArchetypeDescriptor(PelagosType, false);
	Places[Pelagos].Colour = ArchetypeMapColour(PelagosType);

	Places[Giant].Name = Word + TEXT(" MAJOR");
	Places[Giant].What = TEXT("ringed giant");

	Places[Vesper].Name = Word + TEXT(" MAJOR A");
	Places[Vesper].What = FString::Printf(TEXT("%s of %s Major"), ArchetypeDescriptor(VesperType, true), *StarName);
	Places[Vesper].Colour = ArchetypeMapColour(VesperType);

	Places[Hale].Name = Word + TEXT(" MAJOR B");
	Places[Hale].What = FString::Printf(TEXT("%s of %s Major"), ArchetypeDescriptor(HaleType, true), *StarName);
	Places[Hale].Colour = ArchetypeMapColour(HaleType);

	// Hide Helion's stations, outposts, fields and mark, while keeping all celestial bodies active.
	for (int32 Index = Station; Index < Count; ++Index)
	{
		if (Index != Hale && Index != Kharis && Index != Vesper && Index != Pelagos)
		{
			Places[Index].bExists = false;
			Places[Index].bServices = false;
		}
		else
		{
			Places[Index].bExists = true;
		}
	}

	// Rebuild SystemBodies with varied seeds, visual configs, and terrain params for this star.
	SystemBodies.Reset();
	SystemBodies.Add(MakeBody(Sun, Places[Sun].RadiusM, false, EPlanetArchetype::Volcanic, 27400.0, Seed));
	SystemBodies.Add(MakeBody(Cinder, Places[Cinder].RadiusM, true, CinderType, 520.0 + (Roll() % 240), Seed + 11u));
	SystemBodies.Add(MakeBody(Kharis, Places[Kharis].RadiusM, true, KharisType, 680.0 + (Roll() % 240), Seed + 31u));
	SystemBodies.Add(MakeBody(Home, Places[Home].RadiusM, true, HomeType, 981.0, Seed + 1u));
	SystemBodies.Add(MakeBody(Moon, Places[Moon].RadiusM, true, MoonType, 240.0 + (Roll() % 140), Seed + 5u));
	SystemBodies.Add(MakeBody(Pelagos, Places[Pelagos].RadiusM, true, PelagosType, 820.0 + (Roll() % 220), Seed + 47u));
	SystemBodies.Add(MakeBody(Giant, Places[Giant].RadiusM, false, EPlanetArchetype::Ocean, 2400.0, Seed + 19u));
	SystemBodies.Add(MakeBody(Vesper, Places[Vesper].RadiusM, true, VesperType, 540.0 + (Roll() % 180), Seed + 37u));
	SystemBodies.Add(MakeBody(Hale, Places[Hale].RadiusM, true, HaleType, 180.0 + (Roll() % 120), Seed + 23u));
}

int32 FSpaceSystem::AddPlace(const FSpacePlace& Place)
{
	return Places.Add(Place);
}

int32 FSpaceSystem::AddGate(const int32 ToStar, const FString& ToName, const int32 Index, const int32 Of)
{
	// Far out from the home body, beyond its moon, spread round the plane of the orbits and a little above it.
	const double A = FMath::DegreesToRadians(25.0 + 360.0 * Index / FMath::Max(Of, 1));
	FSpacePlace Gate;
	Gate.Name = FString::Printf(TEXT("LANE TO %s"), *ToName.ToUpper());
	Gate.What = TEXT("hyperlane gate");
	Gate.Kind = FSpacePlace::EKind::Gate;
	Gate.Parent = Sun;
	Gate.CentreM = (AxisX * FMath::Cos(A) + AxisY * FMath::Sin(A) + AxisZ * 0.08) * 6.2e7;
	Gate.RadiusM = 40.0;
	Gate.Colour = FLinearColor(0.75f, 0.55f, 1.f);
	Gate.GateTo = ToStar;
	return Places.Add(Gate);
}

int32 FSpaceSystem::IndexOfWorld(const int32 WorldPlace) const
{
	return Places.IndexOfByPredicate([WorldPlace](const FSpacePlace& Each) { return Each.WorldPlace == WorldPlace && Each.bExists; });
}

int32 FSpaceSystem::GateFor(const int32 Star) const
{
	return Places.IndexOfByPredicate([Star](const FSpacePlace& Each) { return Each.Kind == FSpacePlace::EKind::Gate && Each.GateTo == Star; });
}

planet::Vec3d FSpaceSystem::AnchorageUp() const
{
	// Square to the plane of the orbits, leaning well over toward the sun: its decks stand in daylight.
	const planet::Vec3d ToSun = planet::normalized(Places[Sun].CentreM - Places[Anchorage].CentreM);
	return planet::normalized(PlaneZ() * 0.72 + ToSun * 0.7);
}

planet::Vec3d FSpaceSystem::AnchorageForward() const
{
	// Away from the giant, level: a ship coming in sees the station with the giant behind it.
	const planet::Vec3d Up = AnchorageUp();
	const planet::Vec3d Away = planet::normalized(Places[Anchorage].CentreM - Places[Giant].CentreM);
	return planet::normalized(Away - Up * planet::dot(Away, Up));
}

void FSpaceSystem::SetOutpost(const planet::Vec3d& GroundDir, const double HeightM)
{
	Places[Outpost].CentreM = planet::normalized(GroundDir) * (HomeRadius + HeightM);
}

void FSpaceSystem::SetKiln(const planet::Vec3d& CentreM)
{
	Places[Kiln].CentreM = CentreM;
	Places[Kiln].bExists = true;
}

void FSpaceSystem::SetTycho(const planet::Vec3d& CentreM)
{
	Places[Tycho].CentreM = CentreM;
	Places[Tycho].bExists = true;
}

void FSpaceSystem::SetCity(const planet::Vec3d& GroundDir, const double HeightM)
{
	Places[Meridian].CentreM = planet::normalized(GroundDir) * (HomeRadius + HeightM);
	Places[Meridian].bExists = true;
}

void FSpaceSystem::SetCamp(const planet::Vec3d& GroundDir, const double HeightM)
{
	Places[Camp].CentreM = planet::normalized(GroundDir) * (HomeRadius + HeightM);
	Places[Camp].bExists = true;
}

void FSpaceSystem::SetMark(const planet::Vec3d& GroundDir, const double HeightM)
{
	Places[Mark].CentreM = planet::normalized(GroundDir) * (HomeRadius + HeightM);
	Places[Mark].bExists = true;
	Places[Mark].Name = DegreesText(DegreesAt(planet::normalized(GroundDir)));
}

void FSpaceSystem::SetApproach(const int32 Place, const planet::Vec3d& AtM, const planet::Vec3d& FaceM)
{
	Approaches.Add(Place, TPair<planet::Vec3d, planet::Vec3d>(AtM, FaceM));
}

void FSpaceSystem::Arrival(const int32 Index, const planet::Vec3d& FromM, planet::Vec3d& OutArriveM, planet::Vec3d& OutFaceM, planet::Vec3d& OutTop) const
{
	const FSpacePlace& To = Places[Index];
	OutTop = AxisZ;
	if (To.Kind == FSpacePlace::EKind::Station)
	{
		const TPair<planet::Vec3d, planet::Vec3d>& Way = Approaches.FindChecked(Index);
		OutArriveM = Way.Key;
		OutFaceM = Way.Value;
		OutTop = planet::normalized(To.CentreM);
		return;
	}
	if (To.Kind == FSpacePlace::EKind::Gate)
	{
		// Short of the gate on the side the ship comes from, nose to it.
		planet::Vec3d From = FromM - To.CentreM;
		From = planet::length(From) > 1.0 ? planet::normalized(From) : AxisX;
		OutArriveM = To.CentreM + From * 4000.0;
		OutFaceM = To.CentreM;
		return;
	}
	if (To.Kind == FSpacePlace::EKind::Field)
	{
		// Just clear of the rocks, on the side the ship comes from, nose to their middle.
		planet::Vec3d From = FromM - To.CentreM;
		From = planet::length(From) > 1.0 ? planet::normalized(From) : AxisX;
		OutArriveM = To.CentreM + From * (To.RadiusM + 2500.0);
		OutFaceM = To.CentreM;
		return;
	}
	if (To.IsOnGround())
	{
		// High over the place and some way short of it, on the side the ship set out from, so
		// that it arrives looking down at where it is going.
		// (Over the world it stands on: the home planet, at the middle of everything, unless it says another.)
		const planet::Vec3d Middle = To.Ground >= 0 ? Places[To.Ground].CentreM : planet::Vec3d(0.0, 0.0, 0.0);
		const double BodyRadius = To.Ground >= 0 ? Places[To.Ground].RadiusM : HomeRadius;
		const planet::Vec3d Up = planet::normalized(To.CentreM - Middle);
		const planet::Vec3d Off = FromM - Middle;
		planet::Vec3d Short = Off - Up * planet::dot(Off, Up);
		if (planet::length(Short) < 1.0)
		{
			Short = planet::cross(Up, FMath::Abs(Up.z) < 0.9 ? planet::Vec3d(0.0, 0.0, 1.0) : planet::Vec3d(1.0, 0.0, 0.0));
		}
		// (The same way to go on a large world as on a small one: about 190 km along the ground, not a fixed share of the globe.)
		OutArriveM = Middle + planet::normalized(Up + planet::normalized(Short) * (0.3 * FMath::Min(1.0, 640000.0 / BodyRadius))) * (BodyRadius + GroundArriveHeightM);
		OutFaceM = To.CentreM;
		OutTop = planet::normalized(OutArriveM);
		return;
	}
	// A body: out at a distance that shows it whole, on the side the ship comes from but swung
	// toward its sunlit face, nose to its centre.
	const double Range = To.Kind == FSpacePlace::EKind::Star ? To.RadiusM * 4.0 : To.Kind == FSpacePlace::EKind::Giant ? To.RadiusM * 3.4
		: Index == Home ? To.RadiusM + 250000.0 : To.RadiusM * 3.2;
	planet::Vec3d From = FromM - To.CentreM;
	From = planet::length(From) > 1.0 ? planet::normalized(From) : AxisX;
	if (To.Kind != FSpacePlace::EKind::Star)
	{
		const planet::Vec3d Lit = planet::normalized(Places[Sun].CentreM - To.CentreM);
		From = planet::normalized(From * 0.75 + Lit * 0.65 + AxisZ * 0.22);
	}
	OutArriveM = To.CentreM + From * Range;
	OutFaceM = To.CentreM;
}

double FSpaceSystem::ClearanceM(const planet::Vec3d& AtM, int32* OutNearest, const int32 Skip) const
{
	double Best = TNumericLimits<double>::Max();
	int32 Nearest = -1;
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		const FSpacePlace& Place = Places[Index];
		if (Index == Home || Index == Skip || Place.IsOnGround() || !Place.bExists || Place.Kind == FSpacePlace::EKind::Gate)
		{
			continue; // (a gate is a point on the chart: nothing there to hit)
		}
		// (A field of rocks is mostly room: within it a ship has a few hundred metres about it.)
		const double Clear = Place.Kind == FSpacePlace::EKind::Field ? FMath::Max(planet::length(AtM - Place.CentreM) - Place.RadiusM, 400.0)
			: planet::length(AtM - Place.CentreM) - Place.RadiusM;
		if (Clear < Best)
		{
			Best = Clear;
			Nearest = Index;
		}
	}
	if (OutNearest)
	{
		*OutNearest = Nearest;
	}
	return Best;
}

double FSpaceSystem::DriveRoomM(const planet::Vec3d& AtM, const int32 Skip) const
{
	double Best = TNumericLimits<double>::Max();
	for (int32 Index = 0; Index < Places.Num(); ++Index)
	{
		const FSpacePlace& Place = Places[Index];
		if (Index == Home || Index == Skip || Place.IsOnGround() || !Place.bExists || Place.Kind == FSpacePlace::EKind::Gate)
		{
			continue;
		}
		const double Clear = planet::length(AtM - Place.CentreM) - Place.RadiusM;
		Best = FMath::Min(Best, Place.Kind == FSpacePlace::EKind::Station || Place.Kind == FSpacePlace::EKind::Gate ? Clear * 20.0 : Place.Kind == FSpacePlace::EKind::Field ? (Clear + Place.RadiusM) * 20.0 : Clear);
	}
	return Best;
}

FVector2D FSpaceSystem::OnPlane(const planet::Vec3d& AtM) const
{
	const planet::Vec3d FromSun = AtM - Places[Sun].CentreM;
	return FVector2D(planet::dot(FromSun, AxisX), planet::dot(FromSun, AxisY));
}
