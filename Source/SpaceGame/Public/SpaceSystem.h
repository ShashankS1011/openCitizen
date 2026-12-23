#pragma once

#include "CoreMinimal.h"
#include "PlanetActor.h"
#include "PlanetSizes.h"
#include "PlanetTypes.h"

class UWorld;

/** Physical, visual and terrain descriptor for one celestial body in a star system. */
struct SPACEGAME_API FSpaceBody
{
	int32 PlaceIndex = -1;
	bool bLandable = false;
	double SurfaceGravityCm = 981.0;
	/** Offset subtracted from Place.RadiusM when building terrain so mean surface matches the sky ball. */
	double TerrainRadiusOffsetM = 0.0;
	uint32 Seed = 1;
	EPlanetArchetype Archetype = EPlanetArchetype::Earthlike;
	FPlanetVisualConfig Visual;
	planet::TerrainParams Terrain;
};

/** One place in the star system that a ship can be sent to. */
struct FSpacePlace
{
	enum class EKind : uint8 { Star, World, Moon, Giant, Station, Outpost, Field, Mark, Gate };

	FString Name;
	FString What;                 // a few words for the map: "star", "ringed giant", ...
	EKind Kind = EKind::World;
	int32 Parent = -1;            // what it goes round, or stands on
	planet::Vec3d CentreM{0.0, 0.0, 0.0}; // metres from the centre of the home planet
	double RadiusM = 0.0;         // of a body; for a station, how far its structure reaches
	FLinearColor Colour = FLinearColor::White; // on the map
	bool bServices = false;       // ships are refuelled here
	bool bExists = true;          // the mark on the ground exists only once one has been set
	int32 Ground = -1;            // for a place on the ground: the body it stands on, if that is not the home planet
	int32 WorldPlace = -1;        // the place as the world and the books know it: Helion's own are their index here; the galaxy's, their id (100 on)
	int32 GateTo = -1;            // a lane gate: the star of the galaxy it leads to

	bool IsBody() const { return Kind == EKind::Star || Kind == EKind::World || Kind == EKind::Moon || Kind == EKind::Giant; }
	bool IsOnGround() const { return Kind == EKind::Outpost || Kind == EKind::Mark; }
};

/**
 * The star system: one star, Helion, and what goes round it. Everything is to the scale of the
 * home planet, a tenth of real size, and stands still: nothing moves along its orbit yet, so a
 * place is simply a point in the planet's own frame, in metres.
 *
 *   Helion    the star
 *   Cinder    a scorched rock close in
 *   Arden     the home planet (the one with ground to land on), with
 *     Pale        its moon
 *     Highport    a trading station 300 km up
 *     Fallow      an outpost on the ground
 *     a raider camp out in the wilds beyond it
 *     The Shoals  a drift of rocks in Arden's space, worth mining
 *   Brannoch  a ringed giant far out, with
 *     Anchorage   a refinery station just outside its rings
 *     The Rings   rock and ice in the rings themselves: richer mining, rougher company
 *
 * Only Arden has ground; the others are bodies to fly to and round.
 */
class SPACEGAME_API FSpaceSystem
{
public:
	enum : int32
	{
		Sun = 0, Cinder, Home, Moon, Giant, Station, Outpost, Anchorage, Rings, Shoals, Camp, Meridian, Tycho, Kiln, Hale, Mark,
		Kharis, Vesper, Pelagos,
		Count
	};

	void Build(const planet::Vec3d& SunM, const planet::Vec3d& SiteDir, double HomeRadiusM, uint32 BaseSeed = 1u);

	int32 Num() const { return Places.Num(); }
	/** All celestial bodies in this system (star, gas giant, and landable worlds/moons) with terrain & visual configs. */
	const TArray<FSpaceBody>& Bodies() const { return SystemBodies; }
	/** Finds the body descriptor for a PlaceIndex, or nullptr if not a celestial body. */
	const FSpaceBody* BodyFor(int32 PlaceIndex) const;
	/**
	 * Spawns or reconfigures one APlanetActor per non-home landable body in InSystem, keyed by
	 * FSpaceBody::PlaceIndex. Removes stale actors if a system has fewer bodies.
	 */
	static void SyncLandableWorlds(UWorld* World, const FSpaceSystem& InSystem, TMap<int32, TObjectPtr<APlanetActor>>& InOutWorlds);
	/** Which star of the galaxy this is (Helion's, until the ship goes elsewhere). */
	int32 StarId = -1;
	/** Rebuilds the system's bodies with procedurally varied planet archetypes for another star, renaming bodies and hiding Helion's places. */
	void MakeElsewhere(const FString& StarName, const FLinearColor& StarColour, uint32 StarSeed = 0u);
	/** Adds a place (a settlement or field of the galaxy, or a gate); returns its index. */
	int32 AddPlace(const FSpacePlace& Place);
	/** A lane gate, the Index-th of Of, far out round the home body: where ships go to jump to ToStar. */
	int32 AddGate(int32 ToStar, const FString& ToName, int32 Index, int32 Of);
	/** The index here of a place the world knows by WorldPlace, or -1. */
	int32 IndexOfWorld(int32 WorldPlace) const;
	/** The gate here that leads to a star, or -1. */
	int32 GateFor(int32 Star) const;
	/** A place by its index here; asked for one of the galaxy's places by the world's id (100 on), that place if it is here, else a
	 * stand-in that gives its name (and does not exist here). */
	const FSpacePlace& Place(const int32 Index) const
	{
		if (Index >= 0 && Index < Places.Num() && (Index < FSpaceSystem::Count || Index < 100))
		{
			return Places[Index];
		}
		return Elsewhere(Index);
	}
	/** Names of the galaxy's places, for those asked after from elsewhere (the game sets it once the world is built). */
	static TFunction<FString(int32)> NameOfWorld;

	/** Puts the outpost, or the pilot's own mark, at a point of the home planet's ground (HeightM above its mean radius). */
	void SetOutpost(const planet::Vec3d& GroundDir, double HeightM);
	void SetMark(const planet::Vec3d& GroundDir, double HeightM);
	/** Where the raiders have their camp, out in the wilds. */
	void SetCamp(const planet::Vec3d& GroundDir, double HeightM);
	/** Says where on the home planet's ground the capital stands. */
	void SetCity(const planet::Vec3d& GroundDir, double HeightM);
	/** The base on the moon: where it stands, in metres from the home planet's centre like everything else. */
	void SetTycho(const planet::Vec3d& CentreM);
	/** Where the Guild's claim on Cinder has been put. */
	void SetKiln(const planet::Vec3d& CentreM);

	/** Where the station stands and how it is turned: its forward (level, toward north) and up. */
	planet::Vec3d StationForward() const { return StationAhead; }
	planet::Vec3d StationUp() const { return planet::normalized(Places[Station].CentreM); }
	/** The same for the Anchorage: its up is away from Arden (which is "down" everywhere), its back to the giant. */
	planet::Vec3d AnchorageForward() const;
	planet::Vec3d AnchorageUp() const;
	/** Where arriving ships come out by a station, and what they face; each station says once it is built. */
	void SetApproach(int32 Place, const planet::Vec3d& AtM, const planet::Vec3d& FaceM);
	/** The axis the giant and its rings turn about. */
	planet::Vec3d GiantPole() const { return planet::normalized(AxisZ + AxisX * 0.42); }
	/** Whether a place is near the giant rather than the home planet (the map draws those beside it). */
	bool IsByGiant(const planet::Vec3d& AtM) const { return planet::length(AtM - Places[Giant].CentreM) < 1.0e8; }

	/**
	 * Where a ship that jumps to a place from FromM comes out, the point its nose is turned to,
	 * and which way its roof should be.
	 */
	void Arrival(int32 Index, const planet::Vec3d& FromM, planet::Vec3d& OutArriveM, planet::Vec3d& OutFaceM, planet::Vec3d& OutTop) const;

	/**
	 * How far a point is from the nearest solid thing other than the home planet's own ground
	 * (which the ship measures itself): the other bodies, and the station.
	 */
	double ClearanceM(const planet::Vec3d& AtM, int32* OutNearest = nullptr, int32 Skip = -1) const;

	/**
	 * The same, as the drives feel it: a station is a small thing, and a ship three kilometres
	 * from one has as much room to engage a drive as one sixty from a planet.
	 */
	double DriveRoomM(const planet::Vec3d& AtM, int32 Skip = -1) const;

	/** A point as seen on the map of the system: metres across the plane of the orbits from the star (X toward where Arden is). */
	FVector2D OnPlane(const planet::Vec3d& AtM) const;
	/** The map's plane: its two directions and the one square to it. */
	planet::Vec3d PlaneX() const { return AxisX; }
	planet::Vec3d PlaneY() const { return AxisY; }
	planet::Vec3d PlaneZ() const { return AxisZ; }

	double HomeRadiusM() const { return HomeRadius; }
	double SunDistanceM() const { return planet::length(Places[Sun].CentreM); }

	/** Longitude and latitude of a direction from the home planet's centre, degrees: X east (-180 to 180), Y north. */
	static FVector2D DegreesAt(const planet::Vec3d& Dir);
	static planet::Vec3d DirectionAt(const FVector2D& Degrees);
	static FString DegreesText(const FVector2D& Degrees);

private:
	const FSpacePlace& Elsewhere(int32 WorldPlace) const;
	TArray<FSpacePlace> Places;
	TArray<FSpaceBody> SystemBodies;
	planet::Vec3d AxisX{1.0, 0.0, 0.0};
	planet::Vec3d AxisY{0.0, 1.0, 0.0};
	planet::Vec3d AxisZ{0.0, 0.0, 1.0};
	planet::Vec3d StationAhead{1.0, 0.0, 0.0};
	TMap<int32, TPair<planet::Vec3d, planet::Vec3d>> Approaches; // by place: where to come out, what to face
	double HomeRadius = planet::kArdenRadiusM;
};
