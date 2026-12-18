#pragma once

#include "CoreMinimal.h"

class FJsonObject;
class FJsonValue;

/** What sort of thing an item is: it decides where it can go and what can be done with it. */
enum class ESpaceItemKind : uint8
{
	Commodity,  // trade goods, by the tonne: they go in a ship's hold
	Weapon,     // carried and fired by a person
	Tool,       // the multi-tool, the scanner
	Apparel,    // worn: armour, a pressure suit
	Consumable, // used up: a medical kit, a ration
	Part,       // spares and stores that repairs use up
	Component,  // a piece of a ship: fitted in one of its bays, or carried in the hold as cargo
	Valuable,   // worth money and nothing else: a data core, salvage
};

/** The bays of a ship. Every component fits one kind of bay. */
enum class ESpaceBay : uint8
{
	PowerPlant,
	Shield,
	Engine,
	JumpDrive,
	Cooler,
	LifeSupport,
	Avionics,
	Capacitor,
	FuelTank,
	Gun,
	Utility,   // a mining laser
	Turret,
	CargoRack,
	Count,
};

/** One kind of item: everything that is the same for every one of them. */
struct FSpaceItemType
{
	FString Id;           // how it is written in a saved game: never change one
	FString Name;
	FString What;         // a line for whoever is looking at it
	ESpaceItemKind Kind = ESpaceItemKind::Valuable;
	double MassKg = 1.0;  // of one
	int32 Price = 0;      // credits for one in good order, where nobody is short of it
	int32 Stack = 1;      // how many lie in one stack; 1 for things that each wear on their own
	double Power = 0.0;       // weapon: damage a shot. tool: repair a second. apparel: share of harm stopped.
	                      // consumable: health given back. component: how good it is (1 is the standard fit)
	ESpaceBay Bay = ESpaceBay::Count; // components: the bay it fits
	int32 Size = 0;       // components: 1 fits a small ship, 2 a crewed ship, 3 a capital ship. 0 fits any.
	int32 Grade = 1;      // 1 plain, 2 good, 3 the best: also how well you must stand with a seller to be sold it
	int32 Good = -1;      // commodities: which ESpaceGood; -1 otherwise
	FString Glyph;        // the picture drawn for it in an inventory (see SpaceUi)
};

/** Some of one kind of item, in one place. */
struct FSpaceStack
{
	int32 Type = -1;        // index into the catalogue
	int32 Count = 0;
	float Condition = 1.f;  // 1 new, 0 scrap; of things that stack, always 1
};

/**
 * The catalogue of everything that can be owned. Items are plain data: an inventory holds
 * stacks of them, and it is the same inventory whether it is a person's pack, a ship's hold, a
 * locker, a dead raider's pockets or a shop's shelves.
 */
namespace SpaceItems
{
	SPACEGAME_API int32 Num();
	SPACEGAME_API const FSpaceItemType& Type(int32 Index);
	/** The index of the item with this id, or -1. */
	SPACEGAME_API int32 Find(const TCHAR* Id);
	SPACEGAME_API int32 Find(const FString& Id);
	/** The item that a tonne of a trade good is. */
	SPACEGAME_API int32 OfGood(int32 Good);
	/** Every component that fits a kind of bay in a ship of a size, plainest first. */
	SPACEGAME_API TArray<int32> ForBay(ESpaceBay Bay, int32 Size);
	SPACEGAME_API const TCHAR* BayName(ESpaceBay Bay);
	SPACEGAME_API const TCHAR* KindName(ESpaceItemKind Kind);
	/** What one is worth in the state it is in. */
	SPACEGAME_API int32 Worth(const FSpaceStack& Stack);
	/** "4.2 kg", "1.5 t". */
	SPACEGAME_API FString MassText(double Kg);
}

/**
 * Things held by someone or something: a person's pack, a ship's hold, a crate. It has a limit
 * of weight, and (for people) a purse.
 */
class SPACEGAME_API FSpaceInventory
{
public:
	FString Title;            // "Your pack", "Hold of the Wyvern", "Marta Oyelaran"
	double CapacityKg = 40.0;
	int32 Credits = 0;        // a purse: for people other than the player (whose money is in the books)

	const TArray<FSpaceStack>& Stacks() const { return Items; }
	int32 Num() const { return Items.Num(); }
	bool IsEmpty() const { return Items.IsEmpty(); }

	int32 Count(int32 Type) const;
	int32 Count(const TCHAR* Id) const { return Count(SpaceItems::Find(Id)); }
	double MassKg() const;
	double RoomKg() const { return FMath::Max(CapacityKg - MassKg(), 0.0); }
	/** How many of something could be added. */
	int32 Fits(int32 Type) const;

	/** Adds some; returns how many went in (fewer when there is no room). */
	int32 Add(int32 Type, int32 Count = 1, float Condition = 1.f);
	int32 Add(const TCHAR* Id, int32 Count = 1, float Condition = 1.f) { return Add(SpaceItems::Find(Id), Count, Condition); }
	/** Takes some out, from the worst-kept first; returns how many came out. */
	int32 Remove(int32 Type, int32 Count = 1);
	int32 Remove(const TCHAR* Id, int32 Count = 1) { return Remove(SpaceItems::Find(Id), Count); }
	/** Takes from one stack; returns what came out (Count 0 when the stack is not there). */
	FSpaceStack Take(int32 StackIndex, int32 Count);
	void Clear() { Items.Reset(); }

	/** The best thing held of a kind (by what it does, in the state it is in): its stack, or -1. */
	int32 Best(ESpaceItemKind Kind) const;
	/** The stack that holds the first of a type, or -1. */
	int32 StackOf(int32 Type) const;
	/** Wears one stack's things; returns the condition they are left in. */
	float Wear(int32 StackIndex, float Amount);
	/** Everything held, as it would sell. */
	int32 Worth() const;

	/** Moves some of one stack to another inventory; returns how many moved. */
	static int32 Move(FSpaceInventory& From, FSpaceInventory& To, int32 StackIndex, int32 Count);

	TSharedRef<FJsonObject> Save() const;
	void Load(const TSharedPtr<FJsonObject>& From);

private:
	void Tidy();

	TArray<FSpaceStack> Items;
};
