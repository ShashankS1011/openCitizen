// Going between the stars. Every system of the galaxy can be flown to: down a hyperlane from the gate at one end to the
// gate at the other. Helion has its art; the others, until they are given theirs, are greybox stand-ins: the same bodies
// (Helion's planets and moons, renamed for that star), with each of that star's places as a pad and a few blocks of
// buildings (stations as great blocks in orbit), its fields as drifts of rock, and its lanes as gates far out. Each place
// is a real market of the world's, with its board, its bar and its shipyard; the world's fleets of that system are put up
// as ships there as they are in Helion. While the player is away, Helion's own places are put away.

#include "SpaceGameMode.h"

#include "Misc/PackageName.h"
#include "PlanetActor.h"
#include "PlanetScatter.h"
#include "PlanetUnreal.h"
#include "SpaceBattle.h"
#include "SpaceBike.h"
#include "SpaceCharacter.h"
#include "SpaceGreybox.h"
#include "SpaceProps.h"
#include "SpaceSky.h"
#include "SpaceTraffic.h"
#include "SpaceShip.h"
#include "SpaceSite.h"

namespace SpaceTravelPart
{
	/** Which of the system's bodies a kind of place stands on or by (stations by the home body, gas works by the giant). */
	enum class EWhere : uint8
	{
		HomeGround,
		HomeOrbit,
		GiantOrbit,
		MoonGround,
		CinderGround,
		KharisGround,
		VesperGround,
		PelagosGround,
		HaleGround
	};

	EWhere WhereFor(const ESpaceTownKind Kind, const int32 Order, const int32 Star)
	{
		const int32 Mix = Order + Star;
		switch (Kind)
		{
		case ESpaceTownKind::Trade:
		case ESpaceTownKind::Yard: return EWhere::HomeOrbit;
		case ESpaceTownKind::GasWorks: return EWhere::GiantOrbit;
		case ESpaceTownKind::Mining:
		{
			static const EWhere MiningSlots[] = {EWhere::MoonGround, EWhere::CinderGround, EWhere::KharisGround, EWhere::HaleGround};
			return MiningSlots[FMath::Abs(Mix) % UE_ARRAY_COUNT(MiningSlots)];
		}
		case ESpaceTownKind::Haven:
			return (Mix % 2 == 0) ? EWhere::CinderGround : EWhere::HaleGround;
		case ESpaceTownKind::Farming:
			return (Mix % 3 == 1) ? EWhere::PelagosGround : (Mix % 3 == 2) ? EWhere::VesperGround : EWhere::HomeGround;
		case ESpaceTownKind::Industry:
			return (Mix % 2 == 1) ? EWhere::KharisGround : EWhere::HomeGround;
		default: return EWhere::HomeGround;
		}
	}

	int32 PlaceIndexForWhere(const EWhere Where)
	{
		switch (Where)
		{
		case EWhere::MoonGround: return FSpaceSystem::Moon;
		case EWhere::CinderGround: return FSpaceSystem::Cinder;
		case EWhere::KharisGround: return FSpaceSystem::Kharis;
		case EWhere::VesperGround: return FSpaceSystem::Vesper;
		case EWhere::PelagosGround: return FSpaceSystem::Pelagos;
		case EWhere::HaleGround: return FSpaceSystem::Hale;
		default: return FSpaceSystem::Home;
		}
	}

	const TCHAR* KindWords(const ESpaceTownKind Kind)
	{
		switch (Kind)
		{
		case ESpaceTownKind::Capital: return TEXT("capital");
		case ESpaceTownKind::Industry: return TEXT("industrial city");
		case ESpaceTownKind::Farming: return TEXT("farming world");
		case ESpaceTownKind::Mining: return TEXT("mining colony");
		case ESpaceTownKind::GasWorks: return TEXT("gas works");
		case ESpaceTownKind::Yard: return TEXT("shipyard");
		case ESpaceTownKind::Trade: return TEXT("trade station");
		case ESpaceTownKind::Haven: return TEXT("pirates' haven");
		default: return TEXT("outpost");
		}
	}
}

int32 ASpaceGameMode::LocalIndexOf(const int32 WorldPlace) const
{
	if (WorldPlace >= 0 && WorldPlace < FSpaceSystem::Count)
	{
		return IsHomeSystem() && System.Place(WorldPlace).bExists ? WorldPlace : -1;
	}
	return WorldPlace >= 0 ? System.IndexOfWorld(WorldPlace) : -1;
}

planet::Vec3d ASpaceGameMode::PortSkyM(const int32 Index, planet::Vec3d& OutUp) const
{
	const FSpacePlace& Port = System.Place(Index);
	// The body it stands on or goes round, and how high its traffic comes and goes over that.
	const int32 Body = Port.IsOnGround() ? (Port.Ground >= 0 ? Port.Ground : FSpaceSystem::Home) : Port.Parent >= 0 && System.Place(Port.Parent).IsBody() ? Port.Parent : FSpaceSystem::Home;
	const bool bHome = Body == FSpaceSystem::Home;
	const planet::Vec3d Middle = bHome ? planet::Vec3d(0.0, 0.0, 0.0) : System.Place(Body).CentreM;
	const double Radius = bHome ? System.HomeRadiusM() : System.Place(Body).RadiusM;
	OutUp = planet::normalized(Port.CentreM - Middle);
	const double Over = bHome ? 80000.0 : 30000.0;
	// (A station low over its body counts as on it: its traffic leaves from as high as a ground port's.)
	return planet::length(Port.CentreM - Middle) < Radius + Over * 0.6 ? Middle + OutUp * (Radius + Over) : Port.CentreM;
}

bool ASpaceGameMode::IsHomeSystem() const
{
	return !Sim.IsBuilt() || HereStar < 0 || HereStar == Sim.HomeStar();
}

void ASpaceGameMode::ShowHelion(const bool bShow)
{
	for (ASpaceSite* Site : {Outpost.Get(), Station.Get(), Anchorage.Get(), City.Get(), Base.Get(), Claim.Get()})
	{
		if (Site)
		{
			Site->SetShown(bShow);
		}
	}
	for (const TObjectPtr<ASpaceSite>& Extra : HelionExtraSites)
	{
		if (Extra)
		{
			Extra->SetShown(bShow);
		}
	}
	TArray<AActor*> Loose;
	for (AActor* Each : {static_cast<AActor*>(ShoalRocks.Get()), static_cast<AActor*>(RingRocks.Get()), static_cast<AActor*>(Bike.Get()), static_cast<AActor*>(Visitor.Get())})
	{
		Loose.Add(Each);
	}
	for (ASpaceNpc* Each : CampFolk)
	{
		Loose.Add(Each);
	}
	for (ASpaceStore* Each : CampStores)
	{
		Loose.Add(Each);
	}
	for (ASpaceNpc* Each : RaidFolk)
	{
		Loose.Add(Each);
	}
	for (ASpaceNpc* Each : RaidWatch)
	{
		Loose.Add(Each);
	}
	for (AActor* Each : Loose)
	{
		if (IsValid(Each))
		{
			Each->SetActorHiddenInGame(!bShow);
			Each->SetActorEnableCollision(bShow);
			Each->SetActorTickEnabled(bShow);
		}
	}
}

void ASpaceGameMode::ClearElsewhere()
{
	for (ASpaceGreybox* Each : Greyboxes)
	{
		if (IsValid(Each))
		{
			Each->Destroy();
		}
	}
	Greyboxes.Reset();
	for (ASpaceSite* Each : ElsewhereSites)
	{
		if (IsValid(Each))
		{
			Each->Destroy();
		}
	}
	ElsewhereSites.Reset();
	for (ASpaceRocks* Each : GreyRocks)
	{
		if (IsValid(Each))
		{
			Each->Destroy();
		}
	}
	GreyRocks.Reset();
}

void ASpaceGameMode::AddGates(const int32 Star)
{
	const FSpaceStar& Info = Sim.Stars()[Star];
	for (int32 Index = 0; Index < Info.Lanes.Num(); ++Index)
	{
		const int32 To = Info.Lanes[Index];
		if (System.GateFor(To) < 0)
		{
			System.AddGate(To, Sim.Stars()[To].Name, Index, Info.Lanes.Num());
		}
	}
}

void ASpaceGameMode::BuildElsewhere(const int32 Star)
{
	using namespace SpaceTravelPart;
	const FSpaceStar& Info = Sim.Stars()[Star];
	System = HelionSystem;
	// (Helion's gates go with Helion's own places. Each star generates genuinely varied planet archetypes from its seed.)
	const uint32 StarSeed = static_cast<uint32>(Star) * 7919u + 137u;
	System.MakeElsewhere(Info.Name, Info.Controller < ESpaceFaction::Count ? FSpaceFactions::Info(Info.Controller).Colour : FLinearColor(1.f, 0.82f, 0.42f), StarSeed);
	System.StarId = Star;
	AddGates(Star);
	const double HomeR = System.HomeRadiusM();
	const TArray<APlanetActor*> AvailableWorlds = OtherWorlds();
	const auto FindWorldActor = [this, &AvailableWorlds](const int32 PlaceIdx) -> const APlanetActor*
	{
		if (PlaceIdx == FSpaceSystem::Home)
		{
			return Planet.Get();
		}
		for (const APlanetActor* Candidate : AvailableWorlds)
		{
			if (Candidate && Candidate->SystemPlace == PlaceIdx)
			{
				return Candidate;
			}
		}
		return nullptr;
	};
	// A point of a body's ground fit to build on: dry, not too steep, open (no wood growing through the pad and its
	// buildings: the ground round it is looked at too), by the golden angle round it so no two are close.
	const auto Ground = [&](const APlanetActor* Body, const planet::Vec3d& CentreM, const int32 Order, planet::Vec3d& OutPadM, planet::Vec3d& OutUp)
	{
		const planet::TerrainModel& Terrain = Body->Terrain();
		const bool bOceanWorld = Terrain.params().terrainKind == planet::EPlanetTerrainKind::Ocean;
		const auto Wooded = [&Terrain](const planet::Vec3d& Dir)
		{
			if (!Terrain.params().living)
			{
				return 0.0;
			}
			const planet::TerrainSample Sample = Terrain.sampleAt(Dir);
			return planet::forestCoverAt(Terrain, Dir, Sample, Terrain.slopeDegAt(Dir, 10.0));
		};
		planet::Vec3d Best(0.0, 0.0, 1.0);
		double BestScore = 1.0e9;
		const int32 MaxTries = bOceanWorld ? 480 : 240;
		const double MaxSlope = bOceanWorld ? 12.0 : 9.0;
		const double MinHeight = bOceanWorld ? 15.0 : 25.0;
		for (int32 Try = 0; Try < MaxTries && BestScore > 0.0; ++Try)
		{
			const double Lon = (Order * 137.508 + Star * 41.0 + Try * 23.0);
			const double Lat = -45.0 + 90.0 * FMath::Frac(Order * 0.618 + Star * 0.137 + Try * 0.071);
			const planet::Vec3d Dir = FSpaceSystem::DirectionAt(FVector2D(FMath::Fmod(Lon, 360.0) - 180.0, Lat));
			const double Height = Terrain.heightAt(Dir);
			const double Slope = Terrain.slopeDegAt(Dir, 30.0);
			if (Height < MinHeight || Slope > MaxSlope)
			{
				continue;
			}
			// How much wood stands on it and in a ring 30 and 65 m out (where the buildings go).
			const planet::Vec3d East = planet::normalized(planet::cross(planet::Vec3d(0.0, 0.0, 1.0), Dir));
			const planet::Vec3d North = planet::cross(Dir, East);
			double Wood = Wooded(Dir);
			for (int32 Around = 0; Around < 12 && Wood < BestScore; ++Around)
			{
				const double Angle = Around * UE_PI / 6.0;
				const double Out = (Around % 2 == 0 ? 30.0 : 65.0) / Terrain.radiusM();
				Wood = FMath::Max(Wood, Wooded(planet::normalized(Dir + (East * FMath::Cos(Angle) + North * FMath::Sin(Angle)) * Out)));
			}
			const double Score = Wood < 0.02 ? 0.0 : Wood + Slope * 0.01;
			if (Score < BestScore)
			{
				BestScore = Score;
				Best = Dir;
			}
		}
		OutUp = Best;
		const double BestH = Terrain.heightAt(Best);
		OutPadM = CentreM + Best * (Terrain.radiusM() + (Terrain.params().living ? FMath::Max(BestH, 0.0) : BestH) + 0.9); // (the pad stands a little proud of the ground)
	};
	TMap<int32, planet::Vec3d> Spots;
	int32 Order = 0;
	for (const FSpaceSettlement& Town : Sim.Settlements())
	{
		if (Town.Star != Star)
		{
			continue;
		}
		const EWhere Where = WhereFor(Town.Kind, Order, Star);
		const ESpaceFaction Owner = Factions.Owner(Town.Place);
		FSpacePlace Place;
		Place.Name = Sim.PlaceName(Town.Place);
		Place.What = FString::Printf(TEXT("%s, %s"), KindWords(Town.Kind), FSpaceFactions::Info(Owner).Short);
		Place.WorldPlace = Town.Place;
		Place.Colour = Owner < ESpaceFaction::Count ? FSpaceFactions::Info(Owner).Colour : FLinearColor(0.42f, 0.95f, 1.f);
		Place.bServices = true;
		planet::Vec3d PadM;
		planet::Vec3d Up;
		bool bStation = false;
		const APlanetActor* GroundBody = nullptr;
		if (Where == EWhere::HomeOrbit || Where == EWhere::GiantOrbit)
		{
			bStation = true;
			Place.Kind = FSpacePlace::EKind::Station;
			Place.RadiusM = 300.0;
			const planet::Vec3d Middle = Where == EWhere::HomeOrbit ? planet::Vec3d(0.0, 0.0, 0.0) : System.Place(FSpaceSystem::Giant).CentreM;
			const double Out = Where == EWhere::HomeOrbit ? HomeR + 300000.0 + 40000.0 * Order : System.Place(FSpaceSystem::Giant).RadiusM * (2.6 + 0.2 * Order);
			Up = FSpaceSystem::DirectionAt(FVector2D(Order * 97.0 + Star * 13.0 - 150.0, 20.0 * FMath::Sin(static_cast<double>(Order + Star))));
			PadM = Middle + Up * Out;
			Place.Parent = Where == EWhere::HomeOrbit ? FSpaceSystem::Home : FSpaceSystem::Giant;
		}
		else
		{
			Place.Kind = FSpacePlace::EKind::Outpost;
			int32 BodyIndex = PlaceIndexForWhere(Where);
			const APlanetActor* Body = FindWorldActor(BodyIndex);
			if (!Body)
			{
				// Graceful fallback when an outer world actor has not been spawned yet.
				BodyIndex = (Town.Kind == ESpaceTownKind::Mining || Town.Kind == ESpaceTownKind::Haven) ? FSpaceSystem::Cinder : FSpaceSystem::Home;
				Body = FindWorldActor(BodyIndex);
			}
			if (!Body)
			{
				BodyIndex = FSpaceSystem::Home;
				Body = Planet.Get();
			}
			GroundBody = Body;
			if (!Body)
			{
				continue;
			}
			const planet::Vec3d Middle = BodyIndex == FSpaceSystem::Home ? planet::Vec3d(0.0, 0.0, 0.0) : System.Place(BodyIndex).CentreM;
			Ground(Body, Middle, Order, PadM, Up);
			Place.Ground = BodyIndex == FSpaceSystem::Home ? -1 : BodyIndex;
			Place.Parent = BodyIndex;
		}
		Place.CentreM = PadM;
		const int32 Index = System.AddPlace(Place);
		Spots.Add(Town.Place, PadM);
		// Use monumental modular-kit settlements & orbital stations in outer star systems during live play,
		// keeping greybox stand-ins for automated greybox checks (-PlanetPortTest / -PlanetGalaxyTest).
		const FVector PadCm = PlanetUnreal::Position(PadM);
		const FVector UpCm = PlanetUnreal::Direction(Up);
		const FVector North = FVector::CrossProduct(UpCm, FVector::CrossProduct(FVector::UpVector, UpCm).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector)).GetSafeNormal();
		const FVector SafeNorth = North.IsNearlyZero() ? FVector::ForwardVector : North;
		const bool bHasV6OrbitalKits =
			FPackageName::DoesPackageExist(TEXT("/Game/Art/Modular/orbital_v6_megascale_kit/SM_orb6_mega_ring_arc_90deg")) &&
			FPackageName::DoesPackageExist(TEXT("/Game/Art/Modular/orbital_v4_specialty_kit/SM_orb4_capital_hangar_bay_64m"));
		const auto PickKitAsset = [&](const bool bOrbital) -> FString
		{
			const int32 Variant = FMath::Abs(Star * 7 + Order * 3 + Town.Place);
			if (bOrbital)
			{
				if (bHasV6OrbitalKits)
				{
					const TCHAR* V6Pick = nullptr;
					if (Town.Kind == ESpaceTownKind::GasWorks) { V6Pick = TEXT("v6_mega_kharis_megascale_refinery_hybrid"); }
					else if (Town.Kind == ESpaceTownKind::Yard) { V6Pick = (Variant % 2 == 0) ? TEXT("v6_mega_tressler_megascale_freightport") : TEXT("v6_mega_baijini_megascale_twin_spire"); }
					else { V6Pick = (Variant % 2 == 0) ? TEXT("v6_mega_everus_megascale_highport") : TEXT("v6_mega_baijini_megascale_twin_spire"); }
					if (V6Pick && ASpaceSite::Exists(V6Pick))
					{
						return V6Pick;
					}
				}
				if (Town.Kind == ESpaceTownKind::GasWorks) { return (Variant % 2 == 0) ? TEXT("world_station_00") : TEXT("world_station_02"); }
				if (Town.Kind == ESpaceTownKind::Yard) { return (Variant % 2 == 0) ? TEXT("world_station_01") : TEXT("world_station_03"); }
				return (Variant % 2 == 0) ? TEXT("world_station_02") : TEXT("world_station_03");
			}
			switch (Town.Kind)
			{
			case ESpaceTownKind::Capital:  return (Variant % 2 == 0) ? TEXT("world_port_07") : TEXT("world_port_06");
			case ESpaceTownKind::Industry: return (Variant % 3 == 0) ? TEXT("world_port_03") : (Variant % 3 == 1 ? TEXT("world_port_04") : TEXT("world_port_07"));
			case ESpaceTownKind::Farming:  return (Variant % 3 == 0) ? TEXT("world_port_05") : (Variant % 3 == 1 ? TEXT("world_port_06") : TEXT("world_port_04"));
			case ESpaceTownKind::Mining:   return (Variant % 2 == 0) ? TEXT("world_port_02") : TEXT("world_port_03");
			case ESpaceTownKind::Haven:    return (Variant % 2 == 0) ? TEXT("world_port_00") : TEXT("world_port_01");
			default:                       return (Variant % 2 == 0) ? TEXT("world_port_01") : TEXT("world_port_00");
			}
		};
		const FString KitName = PickKitAsset(bStation);
		bool bBuiltKit = false;
		if (!bPortTest && !bGalaxyTest && ASpaceSite::Exists(KitName))
		{
			FVector SpawnCm = PadCm;
			if (!bStation && GroundBody)
			{
				const bool bSmall = (KitName == TEXT("world_port_00") || KitName == TEXT("world_port_01"));
				const double LevelledH = const_cast<APlanetActor*>(GroundBody)->AddSite(Up, bSmall ? 95.0 : 205.0, bSmall ? 120.0 : 150.0);
				SpawnCm = GroundBody->FromPlanetM(Up * (GroundBody->Terrain().radiusM() + LevelledH));
			}
			ASpaceSite* KitSite = GetWorld()->SpawnActor<ASpaceSite>(SpawnCm, FRotationMatrix::MakeFromZX(UpCm, SafeNorth).Rotator());
			if (KitSite && KitSite->Build(KitName, Town.Place, Place.Name))
			{
				KitSite->Populate(2000 + Town.Place * 37, &Factions);
				ElsewhereSites.Add(KitSite);
				for (const ASpaceShip::FPad& Pad : KitSite->Pads())
				{
					Ship->AddPad(Pad);
				}
				FVector ApAt, ApFace;
				if (bStation && KitSite->Approach(ApAt, ApFace))
				{
					System.SetApproach(Index, PlanetUnreal::ToPlanetPosition(ApAt), PlanetUnreal::ToPlanetPosition(ApFace));
				}
				bBuiltKit = true;
			}
			else if (KitSite)
			{
				KitSite->Destroy();
			}
		}
		if (!bBuiltKit)
		{
			ASpaceGreybox* Box = GetWorld()->SpawnActor<ASpaceGreybox>();
			Box->Build(Town.Place, Place.Name, PadCm, UpCm, SafeNorth, bStation, 31u * Town.Place + 5u);
			Box->SetBody(bStation ? Planet.Get() : const_cast<APlanetActor*>(GroundBody));
			Greyboxes.Add(Box);
			for (const ASpaceShip::FPad& Pad : Box->Pads())
			{
				Ship->AddPad(Pad);
			}
			if (bStation)
			{
				System.SetApproach(Index, PlanetUnreal::ToPlanetPosition(Box->ApproachCm()), PadM);
			}
		}
		++Order;
	}
	// Its fields: drifts of rock round the home body or in the giant's rings, a little apart.
	int32 FieldOrder = 0;
	for (const FSpaceField& Rocks : Sim.Fields())
	{
		if (Rocks.Star != Star)
		{
			continue;
		}
		FSpacePlace Place;
		Place.Name = Sim.PlaceName(Rocks.Place);
		Place.What = TEXT("a field of rock and ice");
		Place.Kind = FSpacePlace::EKind::Field;
		Place.WorldPlace = Rocks.Place;
		Place.RadiusM = 2500.0;
		Place.Colour = FLinearColor(0.75f, 0.7f, 0.6f);
		const double A = FMath::DegreesToRadians(60.0 + 110.0 * FieldOrder + Star * 17.0);
		Place.CentreM = (System.PlaneX() * FMath::Cos(A) + System.PlaneY() * FMath::Sin(A)) * (1.4e7 + 3.0e6 * FieldOrder);
		Place.Parent = FSpaceSystem::Home;
		System.AddPlace(Place);
		Spots.Add(Rocks.Place, Place.CentreM);
		ASpaceRocks* Drift = GetWorld()->SpawnActor<ASpaceRocks>(PlanetUnreal::Position(Place.CentreM), FRotator::ZeroRotator);
		const double Ice = Rocks.Rich[static_cast<int32>(ESpaceGood::Water)];
		const double Ore = Rocks.Rich[static_cast<int32>(ESpaceGood::Ferrite)];
		const double Rare = Rocks.Rich[static_cast<int32>(ESpaceGood::Lumenite)];
		const double Sum = FMath::Max(Ice + Ore + Rare, 1.0);
		Drift->Build(101u + Rocks.Place, Place.RadiusM * 100.0, 140, Ice / Sum, Rare / Sum);
		GreyRocks.Add(Drift);
		++FieldOrder;
	}
	// The world is told where everything of this system is, so its fleets can be met here.
	TMap<int32, planet::Vec3d> Gates;
	for (int32 Index = FSpaceSystem::Count; Index < System.Num(); ++Index)
	{
		if (System.Place(Index).Kind == FSpacePlace::EKind::Gate)
		{
			Gates.Add(System.Place(Index).GateTo, System.Place(Index).CentreM);
		}
	}
	Sim.SetLocal(Star, Spots, Gates);
}

void ASpaceGameMode::EnterStar(const int32 Star, const int32 FromStar)
{
	if (!Sim.IsBuilt() || !Ship || !Sim.Stars().IsValidIndex(Star))
	{
		return;
	}
	KeepHelion();
	ClearElsewhere();
	Ship->ClearPads();
	for (auto& Entry : ArdenManifestSites) { Entry.bPadsRegistered = false; }
	const bool bWasHome = IsHomeSystem();
	HereStar = Star;
	if (Star == Sim.HomeStar())
	{
		System = HelionSystem;
		ShowHelion(true);
		for (const ASpaceSite* Site : {Outpost.Get(), Station.Get(), Anchorage.Get(), City.Get(), Base.Get(), Claim.Get()})
		{
			if (Site)
			{
				for (const ASpaceShip::FPad& Pad : Site->Pads())
				{
					Ship->AddPad(Pad);
				}
			}
		}
		for (const TObjectPtr<ASpaceSite>& Extra : HelionExtraSites)
		{
			if (Extra)
			{
				for (const ASpaceShip::FPad& Pad : Extra->Pads())
				{
					Ship->AddPad(Pad);
				}
			}
		}
		TMap<int32, planet::Vec3d> Gates;
		for (int32 Index = FSpaceSystem::Count; Index < System.Num(); ++Index)
		{
			if (System.Place(Index).Kind == FSpacePlace::EKind::Gate)
			{
				Gates.Add(System.Place(Index).GateTo, System.Place(Index).CentreM);
			}
		}
		Sim.SetLocal(Star, TMap<int32, planet::Vec3d>(), Gates);
	}
	else
	{
		if (bWasHome)
		{
			ShowHelion(false);
		}
		BuildElsewhere(Star);
	}
	if (Sky)
	{
		Sky->SetBodies(System);
	}
	Ship->SetSystem(&System);
	Ship->SetDestination(-1);
	// The fleets put up in the system left go back to the world.
	for (TPair<int32, TArray<TWeakObjectPtr<ASpaceRaider>>>& Shown : FleetCraft)
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Each : Shown.Value)
		{
			if (Each.IsValid())
			{
				Each->Destroy();
			}
		}
		Sim.SetShown(Shown.Key, 0);
	}
	FleetCraft.Reset();
	// (And the garrisons put up over the places left behind.)
	for (TPair<int32, TArray<TWeakObjectPtr<ASpaceRaider>>>& Shown : GarrisonCraft)
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Each : Shown.Value)
		{
			if (Each.IsValid())
			{
				Each->Destroy();
			}
		}
	}
	GarrisonCraft.Reset();
	UpdateChart();
	const FSpaceStar& Info = Sim.Stars()[Star];
	Announce(FString::Printf(TEXT("THE %s SYSTEM  ·  %s%s"), *Info.Name.ToUpper(), Info.Controller < ESpaceFaction::Count ? FSpaceFactions::Info(Info.Controller).Name : TEXT("held by nobody"),
		Info.State != ESpaceSystemState::None ? *FString::Printf(TEXT("  ·  %s"), FSpaceWorld::StateName(Info.State)) : TEXT("")));
	UE_LOG(LogTemp, Display, TEXT("[galaxy] entered %s from %s: %d places, %d pads"), *Info.Name, Sim.Stars().IsValidIndex(FromStar) ? *Sim.Stars()[FromStar].Name : TEXT("nowhere"),
		System.Num() - FSpaceSystem::Count, Greyboxes.Num());
}

void ASpaceGameMode::KeepHelion()
{
	if (bHelionKept || !Sim.IsBuilt())
	{
		return;
	}
	// Helion's system as the game began, with its lane gates added: kept to go back to.
	bHelionKept = true;
	HereStar = Sim.HomeStar();
	System.StarId = HereStar;
	AddGates(HereStar);
	HelionSystem = System;
}

int32 ASpaceGameMode::NextStarTo(const int32 Goal) const
{
	const int32 Here = StarHere();
	if (Goal < 0 || Goal == Here)
	{
		return -1;
	}
	for (const int32 Next : Sim.Stars()[Here].Lanes)
	{
		if (Sim.Jumps(Next, Goal) == Sim.Jumps(Here, Goal) - 1)
		{
			return Next;
		}
	}
	return -1;
}

void ASpaceGameMode::SetRoute(const int32 Star)
{
	RouteStar = Star == StarHere() ? -1 : Star;
	const int32 Next = NextStarTo(RouteStar);
	if (Next >= 0 && Ship)
	{
		Ship->SetDestination(System.GateFor(Next));
		const int32 Lanes = Sim.Jumps(StarHere(), RouteStar);
		Announce(Lanes == 1 ? FString::Printf(TEXT("BOUND FOR %s, ONE LANE AWAY: MAKE FOR ITS GATE"), *Sim.Stars()[RouteStar].Name.ToUpper())
			: FString::Printf(TEXT("BOUND FOR %s, %d LANES AWAY. FIRST, THE GATE TO %s"), *Sim.Stars()[RouteStar].Name.ToUpper(), Lanes, *Sim.Stars()[Next].Name.ToUpper()));
	}
	UpdateChart();
}

void ASpaceGameMode::UpdateChart()
{
	if (!Ship || !Sim.IsBuilt())
	{
		return;
	}
	ASpaceShip::FChart Chart;
	for (int32 Index = 0; Index < Sim.Stars().Num(); ++Index)
	{
		const FSpaceStar& Each = Sim.Stars()[Index];
		ASpaceShip::FChartStar Dot;
		Dot.Name = Each.Name;
		Dot.At = FVector2D(Each.X, Each.Y);
		Dot.Colour = Each.Controller < ESpaceFaction::Count ? FSpaceFactions::Info(Each.Controller).Colour : FLinearColor(0.7f, 0.7f, 0.7f);
		Dot.Note = FString::Printf(TEXT("%s, %s"), Each.Controller < ESpaceFaction::Count ? FSpaceFactions::Info(Each.Controller).Short : TEXT("nobody's"),
			FSpaceWorld::StateName(Each.State));
		Chart.Stars.Add(Dot);
		for (const int32 Other : Each.Lanes)
		{
			if (Other > Index)
			{
				Chart.Lanes.Add(FIntPoint(Index, Other));
			}
		}
	}
	Chart.Here = StarHere();
	Chart.Route = RouteStar;
	Chart.Path.Add(Chart.Here);
	for (int32 At = Chart.Here, Guard = 0; RouteStar >= 0 && At != RouteStar && Guard < 20; ++Guard)
	{
		int32 Next = -1;
		for (const int32 Lane : Sim.Stars()[At].Lanes)
		{
			Next = Next < 0 && Sim.Jumps(Lane, RouteStar) == Sim.Jumps(At, RouteStar) - 1 ? Lane : Next;
		}
		if (Next < 0)
		{
			break;
		}
		Chart.Path.Add(Next);
		At = Next;
	}
	Ship->SetChart(Chart);
}

void ASpaceGameMode::TickGalaxy(const float DeltaSeconds)
{
	if (!Sim.IsBuilt() || !Ship)
	{
		return;
	}
	if (!bHelionKept)
	{
		KeepHelion();
		Ship->SetSystem(&System);
		UpdateChart();
		TMap<int32, planet::Vec3d> Gates;
		for (int32 Index = FSpaceSystem::Count; Index < System.Num(); ++Index)
		{
			if (System.Place(Index).Kind == FSpacePlace::EKind::Gate)
			{
				Gates.Add(System.Place(Index).GateTo, System.Place(Index).CentreM);
			}
		}
		Sim.SetLocal(HereStar, TMap<int32, planet::Vec3d>(), Gates);
		Ship->OnLaneJump = [this](const int32 GateIndex, planet::Vec3d& OutArriveM, planet::Vec3d& OutFaceM)
		{
			if (!System.Place(GateIndex).bExists || System.Place(GateIndex).Kind != FSpacePlace::EKind::Gate)
			{
				return false;
			}
			const int32 From = StarHere();
			EnterStar(System.Place(GateIndex).GateTo, From);
			const int32 Back = System.GateFor(From);
			const planet::Vec3d Gate = Back >= 0 ? System.Place(Back).CentreM : System.PlaneX() * 6.2e7;
			// Out just short of the far gate, inward of it, nose to the system's home body.
			OutArriveM = Gate - planet::normalized(Gate) * 6000.0;
			OutFaceM = planet::Vec3d(0.0, 0.0, 0.0);
			// On the way somewhere further: the next gate along is the destination.
			const int32 Next = NextStarTo(RouteStar);
			if (Next >= 0)
			{
				Ship->SetDestination(System.GateFor(Next));
			}
			else if (RouteStar == StarHere())
			{
				RouteStar = -1;
				UpdateChart();
			}
			return true;
		};
		Ship->OnStarPicked = [this](const int32 Star) { SetRoute(Star); };
		FSpaceSystem::NameOfWorld = [this](const int32 Place) { return Sim.PlaceName(Place); };
		// A game kept in another system goes back there: the ship on the pad of the port it was kept at, the pilot in her seat.
		if (SavedStar >= 0 && SavedStar != Sim.HomeStar() && Sim.Stars().IsValidIndex(SavedStar) && (!bScripted || bLoadTest))
		{
			const int32 Kept = SavedStarPlace;
			EnterStar(SavedStar, -1);
			for (const ASpaceGreybox* Box : Greyboxes)
			{
				if (Box && Box->Place() == Kept && Box->Pads().Num() > 0)
				{
					Ship->ParkOnPad(Box->Body() ? Box->Body() : Planet.Get(), Box->Pads()[0]);
					if (Walker && !Ship->HasPilot())
					{
						Walker->StandAt(Ship->FromShipM(Ship->StandBySeatM() + FVector(0.0, 0.0, 1.0)));
						Ship->SeatPilot(Walker);
					}
					SavedPlace = Kept;
					LastDocked = Kept;
				}
			}
			SavedStar = -1;
		}
	}
	// The chart keeps up with the galaxy (who controls what, and what each is going through), now and then.
	ChartClock += DeltaSeconds;
	if (ChartClock > 5.0)
	{
		ChartClock = 0.0;
		UpdateChart();
	}
}
