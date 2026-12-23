#pragma once

#include "CoreMinimal.h"
#include "SpaceItems.h"

/** Where one bay of a class of ship is: what fits it and where aboard someone stands to work on it. */
struct FSpaceBaySpec
{
	ESpaceBay Kind = ESpaceBay::Count;
	FString Name;                         // "Port engine"
	FVector AtM = FVector::ZeroVector;    // the middle of the machine, in the ship's own space, metres
	FVector StandM = FVector::ZeroVector; // the point of the floor where someone stands to work on it
	FVector PanelM = FVector::ZeroVector; // what they look at and work on from there: the machine itself, or its access panel
	bool bOptional = false;               // empty when the ship leaves the yard (a mining laser, cargo racks)
};

/** A run of line between two bays that the class's own plans give; others are worked out. */
struct FSpaceConduitSpec
{
	int32 From = -1;
	int32 To = -1;
	FVector JunctionM = FVector::ZeroVector;
	FVector StandM = FVector::ZeroVector;
};

/** A post aboard: a seat or a place to stand, and what is done there. */
struct FSpacePostSpec
{
	FString Name;   // "navigator", "gunner_dorsal", "guard_ramp"
	FString Role;   // which of the crew's trades takes it: "gunner", "engineer", "navigator", "security", "pilot", ...
	FVector AtM = FVector::ZeroVector;      // the floor point where they stand (for a seat: where one stands to take it)
	FVector SeatM = FVector::ZeroVector;    // for a seat: the floor point under it
	FVector Faces = FVector::ForwardVector;
	bool bSeat = false;
};

/** A turret mount: where its ring is, which way is up for it, and whose post works it. */
struct FSpaceTurretSpec
{
	FString Name;
	FVector MountM = FVector::ZeroVector;
	FVector Up = FVector::UpVector;
	FVector Forward = FVector::ForwardVector;
	FString Post;
	/** Optional per-turret V7 split StaticMesh paths (falls back to class-level TurretBase/TurretGuns when empty). */
	FString BaseMesh;
	FString GunsMesh;
	/** True for +X-forward V7 GLB assets (omits legacy -90 deg ModelTurn). */
	bool bXForwardAsset = false;
	FVector PivotM = FVector(0.15, 0.0, 0.56);
	TArray<FVector> MuzzlesM;
	FVector CameraEyeM = FVector(-2.2, 0.0, 1.6);
	FVector2D YawLimitsDeg = FVector2D(-180.0, 180.0);
	FVector2D PitchLimitsDeg = FVector2D(-6.0, 78.0);
	double SlewRateRadPerS = 1.6;
	double RecoilM = 0.14;
};

/** A place on a carrier's flight deck where a fighter stands, and the way out from it. */
struct FSpaceDeckBay
{
	FVector AtM = FVector::ZeroVector;      // the deck under the fighter's origin
	FVector Nose = FVector::ForwardVector;  // the way a fighter parked there faces
	TArray<FVector> PathM;                  // deck-level points from the bay out through the opening and beyond
};

/** One turn of a moving part: about an axis through a point, in degrees (the right-hand rule, ship space). */
struct FSpacePartTurn
{
	FVector PivotM = FVector::ZeroVector;
	FVector Axis = FVector::RightVector;
	double Deg = 0.0;
};

/**
 * One of a ship's moving parts (a leaf of her ramp, a gear leg, a bay door), cut out of her model into a mesh of
 * its own, as built (landed, ramp down). What moves it is a drive, 0 stowed or shut to 1 down or open; over its
 * Window the part goes from stowed to as built (see part_motions in Tools/blender/make_ship_v3.py).
 */
struct FSpacePartSpec
{
	FString Name;                 // "ramp_inner", "gear_main_r", "door_nose_l", ...
	FString Mesh;                 // "/Game/Ships/Wyvern/SM_part_ramp_inner"
	bool bRamp = false;           // moved by the ramp (else by the gear)
	FString Drive;                // what moves it: "ramp", "gear", or a drive of the ship's own by name (a hangar door, a lift)
	bool bLinear = false;         // a lift's car: it goes evenly with its drive, not eased in and out
	FVector2D Window = FVector2D(0.0, 1.0);
	TArray<FSpacePartTurn> Turns; // stowed: these in order, then the slide, all scaled by how far stowed it is
	FVector SlideM = FVector::ZeroVector;
	FVector StowScale = FVector::OneVector; // optional telescoping scale at stowed pose (anchored at Turns[0].PivotM)
	int32 Parent = -1;            // moves with this part as well
	bool bLevel = false;          // keeps the way it faces, and goes where the parent takes PivotM
	FVector PivotM = FVector::ZeroVector;
	bool bAim = false;            // a telescopic brace: from AimFromM (on the hull) to AimToM (on the parent)
	FVector AimFromM = FVector::ZeroVector;
	FVector AimToM = FVector::ZeroVector;
	FVector FrameX = FVector::ForwardVector, FrameY = FVector::RightVector, FrameZ = FVector::UpVector; // its mesh is in this frame, at AimFromM
	/** True for V7 Interchange GLB sub-parts aligned +X forward (omits legacy -90 deg ModelTurn). */
	bool bXForwardAsset = false;
	FString Category;      // "gear_strut", "gear_door", "ramp", "ramp_piston", "hangar_door", "canopy", "ladder"
	FString CollisionMode; // "walkable_complex", "blocking_box", "none"
};

/** One stop of a lift: the deck's name, how far up from its lowest stop the car stands there, where one stands to call it, and the landing door's drive. */
struct FSpaceLiftStop
{
	FString Deck;
	double OffsetM = 0.0;
	FVector CallM = FVector::ZeroVector;
	FString DoorDrive;
};

/** A lift: its car (a moving part, by its drive), the room inside the car at its lowest stop, and its stops from the lowest up. */
struct FSpaceLiftSpec
{
	FString Name;
	FString Drive;
	double RiseM = 0.0;
	FBox CarM = FBox(ForceInit);
	TArray<FSpaceLiftStop> Stops;
};

/** One floor stop of a canonical multi-deck ship elevator (Track E2 / Track M4 elevators[] contract). */
struct FSpaceShipElevatorStopSpec
{
	int32 FloorIdx = 0;
	FString Label;
	double ZLocalM = 0.0;
	FVector PortalLocalM = FVector::ZeroVector;
	double DoorFacingYawDeg = 0.0;
	bool bHasDoorFacing = false;
};

/** A canonical multi-deck ship elevator shaft parsed from elevators[] (or synthesized when decks >= 2). */
struct FSpaceShipElevatorSpec
{
	FString ShaftId;
	FString Domain = TEXT("ship");
	FString Style = TEXT("ship_deck_lift");
	double SpeedMps = 3.2;
	FVector CabOriginLocalM = FVector::ZeroVector;
	FVector CabSizeM = FVector(2.2, 2.2, 2.6);
	double CabYawDeg = 0.0;
	FString CabMeshPath;
	bool bSynthetic = false;
	TArray<FSpaceShipElevatorStopSpec> Stops;
	TArray<FVector> CallPanelLocalM;
	TArray<int32> CallPanelStopIdx;
};

/** A berth: where one stands by it, and its mattress (the middle, at its height), and the way its open side faces. */
struct FSpaceBunkSpec
{
	FVector StandM = FVector::ZeroVector;
	FVector BedM = FVector::ZeroVector;
	FVector Faces = -FVector::RightVector;
};

/** One of a ship's compartments, as her plans name it: the bridge, engineering, the cargo hold. */
struct FSpaceRoomSpec
{
	FString Name;   // "bridge", "engineering", "cargo", "hall"
	FString Label;  // "BRIDGE", "MIDSHIPS"
	FBox Box = FBox(ForceInit); // metres, in her own space, as her plans give it
};

/**
 * A way between two compartments (a doorway, a stair) or into her from outside (a ramp, a gangway): where someone
 * holding it stands back from it, and which way they face, are worked out from these.
 */
struct FSpacePassSpec
{
	FString Name;
	int32 Room[2] = {-1, -1};  // the compartments either side; -1 is outside her
	FVector MouthM[2] = {FVector::ZeroVector, FVector::ZeroVector}; // where it opens into each: a doorway's two are one point, a stair's its foot and head
	FVector IntoM[2] = {FVector::ForwardVector, -FVector::ForwardVector}; // level: from the mouth on to the far side of each room (away from the pass)
	bool bStairs = false;
};

/** A class of ship: what every ship of the kind is. */
struct FSpaceShipClass
{
	FString Id;          // "wyvern"
	FString Name;        // "Wyvern"
	FString Maker;
	FString Role;        // "courier", "fighter", "corvette", "carrier"
	FString What;
	int32 Size = 1;      // of the components it takes: 1 small, 2 crewed, 3 capital
	int32 Price = 0;
	double HullPoints = 100.0;
	double ShieldPoints = 100.0;
	double HoldKg = 16000.0;
	int32 Berths = 3;    // crew it can carry
	double Speed = 1.0;  // against the Wyvern
	double Agility = 1.0;
	TArray<FSpaceBaySpec> Bays;
	TArray<FSpaceConduitSpec> Conduits; // when empty, runs are laid between the bays by rule
	TArray<FVector2D> Outline;          // the hull seen from above, its right-hand half: forward and right, metres, nose first

	// --- the shape of her, from her maker's report (metres forward, right and up from her origin) ---
	FString Mesh;                        // the model: "/Game/Ships/Wyvern/SM_ship_wyvern" or "/Game/Art/Ships/V6/Wyvern/SM_wyvern_v6"
	TArray<FString> FallbackMeshes;      // ordered fallback UE StaticMesh paths (V6 -> V5 -> Legacy)
	bool bPreferV6Mesh = false;          // true for V6 hero ships (/Game/Art/Ships/V6/...)
	FString Solid;                       // a plain model to stand on and bump into; empty when the model's own triangles serve
	FString TurretBase;                  // the loose parts of a turret, if she has any
	FString TurretGuns;
	FVector TurretPivotM = FVector(0.15, 0.0, 0.56); // where the guns hinge, in the base's own space
	TArray<FVector> TurretMuzzlesM = {FVector(2.95, -0.27, 0.0), FVector(2.95, 0.27, 0.0)}; // in the guns' own space
	bool bWalkIn = true;                 // has an inside to walk about in; a fighter is climbed into from the ground
	double GearM = 1.5;                  // how far her origin stands above the ground when landed
	FVector EyeM = FVector(5.0, 0.0, 1.37);
	FVector SeatM = FVector(5.1, 0.0, 0.0);
	FVector StandBySeatM = FVector(4.3, 0.0, 0.0); // where the pilot stands to sit down, and stands up to
	FVector BoardM = FVector(-8.3, 0.0, -1.5);     // the ground by which she is boarded: the foot of the ramp, or of the ladder
	TArray<FBox> Rooms;                  // everywhere one can stand aboard
	FVector HullMiddleM = FVector::ZeroVector;      // the box round all of her that solid things stop
	FVector HullHalfM = FVector(10.0, 7.0, 3.5);
	TArray<FVector> Muzzles;             // of her fixed forward guns
	TArray<FString> MuzzleNames; // as her plans call them ("chin_port"); empty for ships without plans
	TArray<FVector> LampsM;              // cabin lamps
	FVector TurnRate = FVector(1.9, 1.15, 0.85);    // the fastest she turns: roll, pitch, yaw, radians a second
	TArray<FSpacePostSpec> Posts;        // where her crew sit and stand
	TArray<FSpaceTurretSpec> Turrets;
	TArray<FSpaceDeckBay> DeckBays;      // a carrier's: where her fighters stand
	FVector DeckDoorM = FVector::ZeroVector;        // the middle of her flight deck's opening, and the way out of it
	FVector DeckDoorOut = FVector::ForwardVector;
	FVector RecoveryDoorM = FVector::ZeroVector;    // stern recovery opening (same as DeckDoorM on single-mouth carriers)
	FVector RecoveryDoorOut = -FVector::ForwardVector;
	TArray<FVector> WalkNodes;           // points of her floors joined by clear straight walks, for crew finding their way
	TArray<FIntPoint> WalkEdges;
	TArray<FSpacePartSpec> Parts;        // what moves on her: ramp leaves, gear legs and their doors
	double BellyM = 0.0;                 // how far her origin stands above the ground on her belly, gear up (0: her gear is fixed)
	FVector DoorM = FVector::ZeroVector; // the middle of her doorway at the floor, on the ramp's hinge (where the ramp is worked from)
	// The way her ramp runs out from that doorway, level: astern for most ships; out to one side for the Citadel, whose
	// ramp is on her flank (bSideRamp: heights about it are then measured from the hinge, and its width is its own).
	FVector RampOut = FVector(-1.0, 0.0, 0.0);
	double RampHalfM = 1.75;
	bool bSideRamp = false;
	/** A place of hers against her ramp: X how far in past the hinge (less than nothing: out along the ramp), Y across it, Z above the doorway's floor. */
	FVector ByRamp(const FVector& AtM) const
	{
		const FVector Out = RampOut.GetSafeNormal2D(UE_SMALL_NUMBER, FVector(-1.0, 0.0, 0.0));
		const FVector Off = AtM - DoorM;
		return FVector(-FVector::DotProduct(Off, Out), FVector::DotProduct(Off, FVector::CrossProduct(FVector::UpVector, Out)), bSideRamp ? Off.Z : AtM.Z);
	}
	TArray<FVector> LandingLightsM;      // her landing lamps (on the gear legs, as built)
	FVector ForwardBeamM = FVector::ZeroVector; // prow searchlight / forward flood beam origin (metres)
	bool bHasForwardBeam = false;
	TArray<FVector4> NozzlesM;           // her engines' mouths: where (forward, right, up) and, as W, how wide (the radius)
	TArray<FSpaceLiftSpec> Lifts;        // a big ship's lifts between decks
	TArray<TPair<FString, double>> Decks; // named ship decks sorted ascending by floor height (metres)
	TArray<FSpaceShipElevatorSpec> ShipElevators; // canonical Track E2 multi-deck ship elevators
	TArray<FString> MouthDrives;         // the drives of her hangar's doors (bow first), if it has doors

	bool HasGear() const
	{
		for (const FSpacePartSpec& Part : Parts)
		{
			if (!Part.bRamp)
			{
				return true;
			}
		}
		return false;
	}
	bool HasRampDoor() const
	{
		for (const FSpacePartSpec& Part : Parts)
		{
			if (Part.bRamp)
			{
				return true;
			}
		}
		return false;
	}

	bool IsInside(const FVector& AtM) const
	{
		for (const FBox& Room : Rooms)
		{
			if (Room.IsInsideOrOn(AtM))
			{
				return true;
			}
		}
		return false;
	}
	/** The way along her floors from one point to another: the points to walk through, the last being To. */
	TArray<FVector> Walk(const FVector& From, const FVector& To) const;

	// --- her crew's own places: berths to sleep in, the mess to eat and talk at, the galley ---
	TArray<FSpaceBunkSpec> Bunks;
	TArray<FSpacePostSpec> Mess;
	FVector GalleyM = FVector::ZeroVector;
	FVector GalleyFaces = FVector::ForwardVector;

	// --- her compartments and the ways between them (for holding her against boarders, and finding the way) ---
	TArray<FSpaceRoomSpec> Compartments;
	TArray<FSpacePassSpec> Passes;
	int32 EntryPass = -1;   // the way in from outside: her ramp, her gangway (where boarders come in)
	/** The compartment a point of her floor is in (the smallest that holds it), -1 for none. */
	int32 RoomOf(const FVector& AtM) const;
	/** The compartment of that name, -1 for none. The bridge is the cockpit on a ship with no bridge. */
	int32 RoomNamed(const FString& Called) const;
	/** The passes one goes through from one compartment to another, in order (empty: the same one, or no way). */
	TArray<int32> PassesBetween(int32 From, int32 To) const;
	/** How many passes apart two compartments are (0 the same, a large number for no way). */
	int32 Hops(int32 From, int32 To) const;
	/**
	 * Where the Slot'th of those holding a pass from Room's side stands, and which way they face: back from its mouth,
	 * to one side of it or the other (the bulkhead between them and whatever comes through), within the room.
	 */
	bool HoldSpot(int32 Pass, int32 Room, int32 Slot, FVector& OutAtM, FVector& OutFaceM) const;
	/** A point well inside a compartment to shelter at (the Slot'th), away from where Away is. */
	FVector ShelterSpot(int32 Room, int32 Slot, const FVector& AwayM) const;
	/** Fills in her compartments and passes from her rooms, doors and stairs (once she is read in). */
	void LayOutCompartments();
};

/** Diagnostics emitted while parsing a ship specification JSON via SpaceShips::ParseSpec(). */
struct FSpaceShipParseResult
{
	bool bSuccess = false;
	FString ReportPath;
	int32 ParsedBays = 0;
	int32 UnknownBayCount = 0;
	TArray<FString> UnknownBayKinds;
	int32 ParsedConduits = 0;
	int32 InvalidConduitCount = 0;
	int32 ParsedRooms = 0;
	int32 ParsedDecks = 0;
	int32 ParsedElevators = 0;
	bool bZeroClearcoatPass = false;
	bool bSightlineClearPass = false;
	bool bWalkableInterior = false;
};

namespace SpaceShips
{
	/** The classes that exist, the player's first ship first. */
	SPACEGAME_API const TArray<FSpaceShipClass>& Classes();
	SPACEGAME_API const FSpaceShipClass& Class(const FString& Id);
	/** Adds a class, or replaces the one of the same id (classes whose models are built are read in at the start). */
	SPACEGAME_API void Register(const FSpaceShipClass& Class);
	/** Reads in the classes whose models have been built (Content/Ships/<id>.json and V6 reports). Once, at the start. */
	SPACEGAME_API void LoadBuilt();
	/** Whether a class of that id exists. */
	SPACEGAME_API bool Has(const FString& Id);
	/** Maps a raw component kind string ("power_plant", "shield", "capacitor", ...) to ESpaceBay (ESpaceBay::Count if unknown). */
	SPACEGAME_API ESpaceBay BayKindOf(const FString& Name);
	/** Parses a ship report JSON object (V6, V5, or legacy schema) into OutShip. */
	SPACEGAME_API bool ParseSpec(const TSharedPtr<FJsonObject>& Root, FSpaceShipClass& OutShip, const FString& Title, FSpaceShipParseResult* OutResult = nullptr);
	/** Loads and parses a ship report JSON file from disk into OutShip. */
	SPACEGAME_API bool ParseSpecFromFile(const FString& FilePath, FSpaceShipClass& OutShip, const FString& Title, FSpaceShipParseResult* OutResult = nullptr);
	/** Resolves a ship's report JSON path on disk (Content/Ships/V7 -> SourceAssets/generated/ships_v7 -> Content/Ships/V6 -> SourceAssets/generated/ships_v6 -> Content/Ships). */
	SPACEGAME_API FString ResolveReportPath(const FString& ShipId);
	/** Resolves a ship StaticMesh package path with V7 -> V6 -> V5 -> Legacy automatic fallback. */
	SPACEGAME_API FString ResolveMeshPath(const FString& ShipId, const FString& Title, bool bPreferV6 = true);
	/** Resolves the best existing UE StaticMesh object path for a ship class (V7 -> V6 -> V5 -> Legacy fallback). */
	SPACEGAME_API bool ResolveHullStaticMeshObjectPath(const FSpaceShipClass& ShipClass, FString& OutObjectPath);
	/** Canonical 6 V6 hero ship IDs across all 3 manufacturers (Tessel Yards, Varda Aerospace, Aurelian Works). */
	SPACEGAME_API TArray<FString> V6FleetIds();
	/** Canonical 8 bespoke V7 hero ship IDs across all 3 manufacturers (Wyvern, Shrike, Halcyon, Bastion, Kestrel, Sovereign, Nightjar, Foundry). */
	SPACEGAME_API TArray<FString> V7FleetIds();
	/** Parses canonical Track E2 elevators[] (with automatic synthetic fallback for decks >= 2) from a JSON report. */
	SPACEGAME_API void ParseShipElevators(const TSharedPtr<FJsonObject>& Root, const FSpaceShipClass& ShipContext, TArray<FSpaceShipElevatorSpec>& OutElevators);
	/** Total interior lamps parsed from the class's report (including hangar, vehicle hall, lift, and bunk lights). */
	SPACEGAME_API int32 InteriorLampCount(const FString& ClassId);
	/** Returns metadata for the Index'th interior lamp of ClassId. */
	SPACEGAME_API bool InteriorLamp(const FString& ClassId, int32 Index, FVector& OutPosM, float& OutRadiusCm, float& OutLumens,
		float& OutSourceRadiusCm, bool& bOutCockpit, bool& bOutHangar, bool& bOutFlood, FLinearColor& OutColor);
	/** Returns the fighter recovery opening (stern on through-deck carriers like the Citadel, else DeckDoorM/DeckDoorOut). */
	SPACEGAME_API bool RecoveryDoor(const FString& ClassId, FVector& OutDoorM, FVector& OutDoorOut);
	/** Returns the deck recovery waypoints for BayIndex if defined in the class's report. */
	SPACEGAME_API bool RecoveryPath(const FString& ClassId, int32 BayIndex, TArray<FVector>& OutPathM);
}

/** One bay of one ship: what is fitted in it and what state that is in. */
struct FSpaceBay
{
	ESpaceBay Kind = ESpaceBay::Count;
	FString Name;
	FVector AtM = FVector::ZeroVector;
	FVector StandM = FVector::ZeroVector;
	FVector PanelM = FVector::ZeroVector;
	int32 Item = -1;       // what is fitted (an index into the catalogue), or -1 for nothing
	float Health = 1.f;    // 1 sound, 0 dead
	float Wear = 0.f;      // 0 new, 1 worn out: a worn machine faults more often and cannot be made fully sound outside a yard
	float Heat = 0.f;      // 0 cool, 1 at its limit
	bool bOn = true;
	float Fed = 1.f;       // the share of the power it wants that it is getting (worked out every tick)

	bool IsFitted() const { return Item >= 0; }
	/** Dead: too far gone to do anything until it is mended. */
	bool IsFailed() const { return Item >= 0 && Health < 0.08f; }
	/** What it is doing of what a new standard fit would: 0 when empty, failed, off or unfed. */
	double Working() const;
};

/** A run of line between two bays: power from the plant, coolant from the cooler, data, fuel. */
struct FSpaceConduit
{
	enum class EKind : uint8 { Power, Coolant, Data, Fuel };

	EKind Kind = EKind::Power;
	int32 From = -1;
	int32 To = -1;
	FString Name;          // "Power to port engine"
	FVector JunctionM = FVector::ZeroVector;
	FVector StandM = FVector::ZeroVector;
	float Health = 1.f;

	bool IsBroken() const { return Health < 0.3f; }
};

/** Something that needs doing aboard, for whoever does the mending. */
struct FSpaceFault
{
	bool bConduit = false;
	int32 Index = -1;
	float Health = 1.f;
	double Urgency = 0.0;  // how much the ship misses it
	FString Name;
	FVector StandM = FVector::ZeroVector;
	FVector AtM = FVector::ZeroVector;
};

/**
 * The machinery of one ship. A ship is a hull with bays, each holding a component (an item of
 * the catalogue) that can be damaged, worn out, mended, taken out and replaced by a better one;
 * and runs of line between them that can break too. Everything the ship can do comes from here:
 * the plant's output is shared among the rest, an engine that is half dead gives half its
 * thrust, a broken coolant line lets the guns cook.
 *
 * Nothing here knows about Unreal's world: the ship tells it what is being asked of it, and
 * asks it what it can give.
 */
class SPACEGAME_API FSpaceShipSystems
{
public:
	/** What the ship is being asked to do, for wear and heat. */
	struct FLoad
	{
		double Thrust = 0.0;   // 0 to 1
		bool bFiring = false;
		bool bCharging = false; // the jump drive
		bool bShielding = false; // shields being hit or coming back
		bool bFlying = false;  // not landed and shut down
	};

	/** A new ship of a class, as it leaves the yard. */
	void Fit(const FSpaceShipClass& InClass);
	const FString& ClassId() const { return Class; }
	int32 Size() const { return ClassSize; }

	TArray<FSpaceBay>& Bays() { return BayList; }
	const TArray<FSpaceBay>& Bays() const { return BayList; }
	TArray<FSpaceConduit>& Conduits() { return ConduitList; }
	const TArray<FSpaceConduit>& Conduits() const { return ConduitList; }

	/** Moves time on: power shared out, heat, wear, and now and then something giving out. */
	void Tick(double DeltaSeconds, const FLoad& Load);

	/** What the plant gives of what everything asks for, 0 to 1: less than 1 and every system is short. */
	double PowerShare() const { return Share; }
	double PowerOutput() const { return Output; }
	double PowerDemand() const { return Demand; }

	/** How well a kind of system is doing against a new standard fit: the mean of its bays. 0 when there is none. */
	double Rating(ESpaceBay Kind) const;
	/** The same for one bay. */
	double RatingOf(int32 Bay) const;
	/** Whether anything is fitted in a kind of bay. */
	bool Has(ESpaceBay Kind) const;
	/** The first bay of a kind, or -1. The Nth, counting from 0, with Which. */
	int32 BayOf(ESpaceBay Kind, int32 Which = 0) const;
	/** Switches every bay of a kind online/offline and immediately refreshes power sharing. */
	void SetBayGroupOnline(ESpaceBay Kind, bool bOnline);
	/** Whether at least one fitted bay of a kind is currently switched online. */
	bool IsBayGroupOnline(ESpaceBay Kind) const;
	/** Peak thermal load across all fitted machinery bays (0..1). */
	float MaxCoreHeat() const;
	/** Emergency radiator vent: reduces component heat across all fitted bays by CoolingShare (0..1). */
	void VentHeat(float CoolingShare);
	/** Tonnes more in the hold, from racks. */
	double ExtraHoldKg() const;

	/**
	 * A hit has got through to the hull, at a place in the ship's own space. Something near it
	 * may be damaged. Returns what to tell the pilot, if anything.
	 */
	FString Hit(double Damage, const FVector& AtShipM);

	/** Everything that needs mending, the most urgent first. */
	TArray<FSpaceFault> Faults(float Below = 0.95f) const;
	/** The least health of anything aboard, and the mean. */
	float WorstHealth() const;
	float MeanHealth() const;

	/**
	 * Mends a bay or a run by so much. Outside a yard a worn component cannot be brought all the
	 * way back. Returns how much health it gained.
	 */
	float Mend(const FSpaceFault& What, float Amount, bool bYard);
	/** The most a bay's health can be brought to outside a yard. */
	float FieldLimit(int32 Bay) const;
	/** What a yard charges to make everything sound, and to overhaul (which takes the wear off as well). */
	int32 RepairBill() const;
	int32 OverhaulBill() const;
	void RepairAll(bool bOverhaul);

	/** Takes out what is in a bay (returned as a stack, Count 0 if it was empty) and puts something else in, or nothing (Item -1). */
	FSpaceStack Swap(int32 Bay, int32 Item, float Condition = 1.f);
	/** Whether an item fits a bay of this ship. */
	bool Fits(int32 Bay, int32 Item) const;

	/** What has just happened that the pilot should hear of; emptied by reading. */
	FString TakeNews();

	TSharedRef<FJsonObject> Save() const;
	void Load(const TSharedPtr<FJsonObject>& From);

private:
	void LayConduits(const FSpaceShipClass& InClass);
	void Tell(const FString& Words);
	double Roll(); // 0 to 1

	FString Class;
	int32 ClassSize = 1;
	TArray<FSpaceBay> BayList;
	TArray<FSpaceConduit> ConduitList;
	double Output = 1.0;
	double Demand = 1.0;
	double Share = 1.0;
	double FaultClock = 0.0;
	uint32 Dice = 20261115u;
	FString News;
};
