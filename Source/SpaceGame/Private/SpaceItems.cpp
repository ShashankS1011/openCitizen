#include "SpaceItems.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"
#include "SpaceEconomy.h"

namespace
{
	struct FBayInfo
	{
		const TCHAR* Name;
		const TCHAR* Short;   // in an item's id
		const TCHAR* Glyph;
		const TCHAR* What;
		double Tonnes;        // of the small one
		int32 Price;          // of the plain small one
		int32 Grades;
	};

	const FBayInfo BayTable[static_cast<int32>(ESpaceBay::Count)] = {
		{TEXT("Power plant"), TEXT("plant"), TEXT("reactor"), TEXT("feeds every other system; a failing plant starves them all"), 1.2, 4200, 3},
		{TEXT("Shield generator"), TEXT("shield"), TEXT("shield"), TEXT("how much the shields take, and how fast they come back"), 0.8, 5200, 3},
		{TEXT("Main engine"), TEXT("engine"), TEXT("engine"), TEXT("thrust: top speed and how quickly the ship answers"), 1.5, 4800, 3},
		{TEXT("Jump drive"), TEXT("drive"), TEXT("drive"), TEXT("hyperspace: how fast it charges and how much fuel a jump burns"), 1.4, 6500, 3},
		{TEXT("Cooler"), TEXT("cooler"), TEXT("cooler"), TEXT("carries heat away from the guns and the plant"), 0.4, 1800, 3},
		{TEXT("Life support"), TEXT("air"), TEXT("air"), TEXT("air and warmth for everyone aboard"), 0.5, 1600, 2},
		{TEXT("Flight computer"), TEXT("avionics"), TEXT("chip"), TEXT("holds the ship steady, lands it, and runs the displays"), 0.2, 2400, 3},
		{TEXT("Weapons capacitor"), TEXT("capacitor"), TEXT("cap"), TEXT("the guns' store of energy: more shots before it runs dry"), 0.5, 3000, 3},
		{TEXT("Jump fuel tank"), TEXT("tank"), TEXT("tank"), TEXT("how far the ship can jump between ports"), 0.9, 2600, 3},
		{TEXT("Pulse cannon"), TEXT("gun"), TEXT("gun"), TEXT("a fixed forward gun"), 0.35, 2200, 3},
		{TEXT("Mining laser"), TEXT("laser"), TEXT("laser"), TEXT("cuts ore from rocks: B switches the guns over"), 0.4, 1800, 2},
		{TEXT("Turret"), TEXT("turret"), TEXT("turret"), TEXT("a gun that turns: it needs a gunner"), 0.9, 5200, 2},
		{TEXT("Cargo racks"), TEXT("rack"), TEXT("rack"), TEXT("more room in the hold"), 0.6, 6000, 1},
	};

	// Who makes each grade, and the letters of the three sizes.
	const TCHAR* Makers[] = {TEXT("Tessel"), TEXT("Varda"), TEXT("Aurelian")};
	const TCHAR* SizeLetters[] = {TEXT("S"), TEXT("M"), TEXT("L")};
	const double GradePower[] = {1.0, 1.3, 1.65};
	const double GradePrice[] = {1.0, 2.4, 5.5};
	const double SizeMass[] = {1.0, 3.2, 9.0};
	const double SizePrice[] = {1.0, 2.8, 7.0};

	TArray<FSpaceItemType> Build()
	{
		TArray<FSpaceItemType> All;
		const auto Add = [&All](const TCHAR* Id, const TCHAR* Name, const TCHAR* What, const ESpaceItemKind Kind, const double MassKg, const int32 Price, const int32 Stack,
								const double Power, const TCHAR* Glyph, const int32 Grade = 1) -> FSpaceItemType&
		{
			FSpaceItemType& Item = All.AddDefaulted_GetRef();
			Item.Id = Id;
			Item.Name = Name;
			Item.What = What;
			Item.Kind = Kind;
			Item.MassKg = MassKg;
			Item.Price = Price;
			Item.Stack = Stack;
			Item.Power = Power;
			Item.Glyph = Glyph;
			Item.Grade = Grade;
			return Item;
		};

		// Trade goods, a tonne each (the first of the catalogue, in the order of ESpaceGood).
		static const TCHAR* GoodIds[] = {TEXT("produce"), TEXT("water"), TEXT("medicine"), TEXT("machinery"), TEXT("electronics"), TEXT("fuel_cells"), TEXT("ferrite"),
			TEXT("lumenite"), TEXT("alloys"), TEXT("luxuries"), TEXT("plating"), TEXT("drives"), TEXT("ordnance")};
		static const TCHAR* GoodGlyphs[] = {TEXT("food"), TEXT("ice"), TEXT("med"), TEXT("part"), TEXT("chip"), TEXT("cap"), TEXT("ore"), TEXT("gem"), TEXT("ingot"), TEXT("box"),
			TEXT("plate"), TEXT("part"), TEXT("cap")};
		for (int32 Good = 0; Good < static_cast<int32>(ESpaceGood::Count); ++Good)
		{
			const FSpaceGoodInfo& Info = FSpaceEconomy::Good(static_cast<ESpaceGood>(Good));
			Add(GoodIds[Good], Info.Name, TEXT("trade goods, by the tonne"), ESpaceItemKind::Commodity, 1000.0, FMath::RoundToInt32(Info.BasePrice), 9999, 0.0, GoodGlyphs[Good]).Good = Good;
		}

		// What people carry.
		Add(TEXT("pistol"), TEXT("Kessler sidearm"), TEXT("a pilot's pistol: light, quick to hand"), ESpaceItemKind::Weapon, 1.1, 450, 1, 22.0, TEXT("pistol"));
		Add(TEXT("pistol_2"), TEXT("Kessler Magnate"), TEXT("a heavier-framed sidearm with a hotter cell"), ESpaceItemKind::Weapon, 1.4, 1900, 1, 30.0, TEXT("pistol"), 2);
		Add(TEXT("rifle"), TEXT("Marrow carbine"), TEXT("a short automatic rifle"), ESpaceItemKind::Weapon, 3.6, 1200, 1, 16.0, TEXT("rifle"));
		Add(TEXT("rifle_2"), TEXT("Marrow Longarm"), TEXT("a service rifle: harder hitting, steadier"), ESpaceItemKind::Weapon, 4.2, 4200, 1, 22.0, TEXT("rifle"), 2);
		Add(TEXT("charge_pack"), TEXT("Charge pack"), TEXT("thirty shots for any hand weapon"), ESpaceItemKind::Part, 0.3, 25, 20, 30.0, TEXT("cap"));
		Add(TEXT("multitool"), TEXT("Hand multi-tool"), TEXT("cutter, welder and probe in one grip: mends a ship's machinery, given spares"), ESpaceItemKind::Tool, 1.4, 600, 1, 1.0, TEXT("tool"));
		Add(TEXT("multitool_2"), TEXT("Engineer's multi-tool"), TEXT("a shipwright's tool: mends faster and wastes fewer spares"), ESpaceItemKind::Tool, 1.8, 2800, 1, 1.8, TEXT("tool"), 2);
		Add(TEXT("scanner"), TEXT("Hand scanner"), TEXT("5 to draw. Hold primary on ground, machinery or cargo. R opens your field notes."), ESpaceItemKind::Tool, 0.6, 800, 1, 0.0, TEXT("scan"));
		Add(TEXT("jacket"), TEXT("Flight jacket"), TEXT("lined leather; it turns a little"), ESpaceItemKind::Apparel, 1.6, 240, 1, 0.06, TEXT("vest"));
		Add(TEXT("vest"), TEXT("Armoured vest"), TEXT("plates over the chest and back: stops a third of what hits"), ESpaceItemKind::Apparel, 6.0, 1500, 1, 0.32, TEXT("vest"));
		Add(TEXT("armour"), TEXT("Boarding armour"), TEXT("a marine's hard suit: stops half of what hits"), ESpaceItemKind::Apparel, 14.0, 5200, 1, 0.52, TEXT("vest"), 2);
		Add(TEXT("medkit"), TEXT("Medical kit"), TEXT("puts a shot person back on their feet"), ESpaceItemKind::Consumable, 0.8, 180, 5, 60.0, TEXT("med"));
		Add(TEXT("stim"), TEXT("Stim patch"), TEXT("takes the edge off a wound"), ESpaceItemKind::Consumable, 0.1, 60, 10, 25.0, TEXT("med"));
		Add(TEXT("ration"), TEXT("Ration pack"), TEXT("a day's food for one"), ESpaceItemKind::Consumable, 0.4, 12, 10, 4.0, TEXT("food"));
		Add(TEXT("spares"), TEXT("Spare parts"), TEXT("seals, boards, couplings: every repair uses some"), ESpaceItemKind::Part, 2.0, 90, 50, 0.0, TEXT("part"));
		Add(TEXT("splice"), TEXT("Conduit splice"), TEXT("a length of line and two clamps: joins a broken run"), ESpaceItemKind::Part, 0.5, 60, 20, 0.0, TEXT("splice"));
		Add(TEXT("hull_patch"), TEXT("Hull patch"), TEXT("a plate and sealant: holds until a yard does it properly"), ESpaceItemKind::Part, 8.0, 220, 10, 0.0, TEXT("plate"));
		Add(TEXT("data_core"), TEXT("Data core"), TEXT("somebody's records; somebody will pay for them"), ESpaceItemKind::Valuable, 0.2, 900, 5, 0.0, TEXT("core"));
		Add(TEXT("insignia"), TEXT("Red Kite insignia"), TEXT("cut from a raider's jacket: the Concord pays for these"), ESpaceItemKind::Valuable, 0.05, 150, 50, 0.0, TEXT("badge"));
		Add(TEXT("salvage"), TEXT("Salvaged electronics"), TEXT("boards pulled from a wreck"), ESpaceItemKind::Valuable, 1.5, 240, 10, 0.0, TEXT("chip"));
		Add(TEXT("shard"), TEXT("Lumenite shard"), TEXT("a fist of the raw crystal"), ESpaceItemKind::Valuable, 0.3, 320, 10, 0.0, TEXT("gem"));
		Add(TEXT("dispatch"), TEXT("Sealed dispatch"), TEXT("a courier's case under seal: worth nothing to anyone but the one it is for"), ESpaceItemKind::Valuable, 0.6, 15, 5, 0.0, TEXT("lock"));

		// A ship's components: every bay, in three sizes and up to three grades.
		for (int32 Bay = 0; Bay < static_cast<int32>(ESpaceBay::Count); ++Bay)
		{
			const FBayInfo& Info = BayTable[Bay];
			for (int32 Size = 1; Size <= 3; ++Size)
			{
				for (int32 Grade = 1; Grade <= Info.Grades; ++Grade)
				{
					FSpaceItemType& Item = All.AddDefaulted_GetRef();
					Item.Id = FString::Printf(TEXT("%s_%s%d"), Info.Short, *FString(SizeLetters[Size - 1]).ToLower(), Grade);
					Item.Name = FString::Printf(TEXT("%s %s-%s%d"), Makers[Grade - 1], *FString(Info.Short).Left(2).ToUpper(), SizeLetters[Size - 1], Grade);
					Item.What = FString::Printf(TEXT("%s: %s"), Info.Name, Info.What);
					Item.Kind = ESpaceItemKind::Component;
					Item.MassKg = Info.Tonnes * SizeMass[Size - 1] * 1000.0;
					Item.Price = FMath::RoundToInt32(Info.Price * GradePrice[Grade - 1] * SizePrice[Size - 1] / 50.0) * 50;
					Item.Stack = 1;
					Item.Power = GradePower[Grade - 1];
					Item.Bay = static_cast<ESpaceBay>(Bay);
					Item.Size = Size;
					Item.Grade = Grade;
					Item.Glyph = Info.Glyph;
				}
			}
		}
		return All;
	}

	const TArray<FSpaceItemType>& All()
	{
		static const TArray<FSpaceItemType> Items = Build();
		return Items;
	}
}

int32 SpaceItems::Num()
{
	return All().Num();
}

const FSpaceItemType& SpaceItems::Type(const int32 Index)
{
	static const FSpaceItemType Nothing;
	return All().IsValidIndex(Index) ? All()[Index] : Nothing;
}

int32 SpaceItems::Find(const TCHAR* Id)
{
	return Find(FString(Id));
}

int32 SpaceItems::Find(const FString& Id)
{
	static TMap<FString, int32> ByName;
	if (ByName.IsEmpty())
	{
		for (int32 Index = 0; Index < All().Num(); ++Index)
		{
			ByName.Add(All()[Index].Id, Index);
		}
	}
	const int32* Found = ByName.Find(Id);
	return Found ? *Found : -1;
}

int32 SpaceItems::OfGood(const int32 Good)
{
	return Good; // the trade goods are the first of the catalogue, in their own order
}

TArray<int32> SpaceItems::ForBay(const ESpaceBay Bay, const int32 Size)
{
	TArray<int32> Out;
	for (int32 Index = 0; Index < All().Num(); ++Index)
	{
		const FSpaceItemType& Item = All()[Index];
		if (Item.Kind == ESpaceItemKind::Component && Item.Bay == Bay && Item.Size == Size)
		{
			Out.Add(Index);
		}
	}
	return Out;
}

const TCHAR* SpaceItems::BayName(const ESpaceBay Bay)
{
	return Bay < ESpaceBay::Count ? BayTable[static_cast<int32>(Bay)].Name : TEXT("");
}

const TCHAR* SpaceItems::KindName(const ESpaceItemKind Kind)
{
	static const TCHAR* Names[] = {TEXT("Cargo"), TEXT("Weapon"), TEXT("Tool"), TEXT("Apparel"), TEXT("Consumable"), TEXT("Stores"), TEXT("Ship component"), TEXT("Valuable")};
	return Names[static_cast<int32>(Kind)];
}

int32 SpaceItems::Worth(const FSpaceStack& Stack)
{
	const FSpaceItemType& Item = Type(Stack.Type);
	// Something worn out is worth a fifth of new; things that stack do not wear.
	return FMath::RoundToInt32(Item.Price * (0.2 + 0.8 * FMath::Clamp(Stack.Condition, 0.f, 1.f)));
}

FString SpaceItems::MassText(const double Kg)
{
	return Kg >= 1000.0 ? FString::Printf(TEXT("%.1f t"), Kg / 1000.0) : Kg >= 10.0 ? FString::Printf(TEXT("%.0f kg"), Kg) : FString::Printf(TEXT("%.1f kg"), Kg);
}

// --- inventories ------------------------------------------------------------------------------

int32 FSpaceInventory::Count(const int32 Type) const
{
	int32 Total = 0;
	for (const FSpaceStack& Stack : Items)
	{
		Total += Stack.Type == Type ? Stack.Count : 0;
	}
	return Total;
}

double FSpaceInventory::MassKg() const
{
	double Total = 0.0;
	for (const FSpaceStack& Stack : Items)
	{
		Total += SpaceItems::Type(Stack.Type).MassKg * Stack.Count;
	}
	return Total;
}

int32 FSpaceInventory::Fits(const int32 Type) const
{
	const double Each = SpaceItems::Type(Type).MassKg;
	return Each <= 0.0 ? 1000000 : FMath::FloorToInt32((RoomKg() + 1.0e-6) / Each);
}

int32 FSpaceInventory::Add(const int32 Type, const int32 Count, const float Condition)
{
	if (Type < 0 || Type >= SpaceItems::Num() || Count <= 0)
	{
		return 0;
	}
	const FSpaceItemType& Item = SpaceItems::Type(Type);
	int32 Left = FMath::Min(Count, Fits(Type));
	const int32 Added = Left;
	if (Item.Stack > 1)
	{
		for (FSpaceStack& Stack : Items)
		{
			if (Stack.Type == Type && Stack.Count < Item.Stack && Left > 0)
			{
				const int32 More = FMath::Min(Item.Stack - Stack.Count, Left);
				Stack.Count += More;
				Left -= More;
			}
		}
	}
	while (Left > 0)
	{
		FSpaceStack& Stack = Items.AddDefaulted_GetRef();
		Stack.Type = Type;
		Stack.Count = FMath::Min(Left, FMath::Max(Item.Stack, 1));
		Stack.Condition = Item.Stack > 1 ? 1.f : FMath::Clamp(Condition, 0.f, 1.f);
		Left -= Stack.Count;
	}
	Tidy();
	return Added;
}

int32 FSpaceInventory::Remove(const int32 Type, const int32 Count)
{
	int32 Left = Count;
	while (Left > 0)
	{
		// The worst-kept first: nobody throws out the good one.
		int32 Worst = -1;
		for (int32 Index = 0; Index < Items.Num(); ++Index)
		{
			if (Items[Index].Type == Type && (Worst < 0 || Items[Index].Condition < Items[Worst].Condition))
			{
				Worst = Index;
			}
		}
		if (Worst < 0)
		{
			break;
		}
		const int32 Out = FMath::Min(Items[Worst].Count, Left);
		Items[Worst].Count -= Out;
		Left -= Out;
		if (Items[Worst].Count <= 0)
		{
			Items.RemoveAt(Worst);
		}
	}
	return Count - Left;
}

FSpaceStack FSpaceInventory::Take(const int32 StackIndex, const int32 Count)
{
	FSpaceStack Out;
	if (Items.IsValidIndex(StackIndex) && Count > 0)
	{
		Out = Items[StackIndex];
		Out.Count = FMath::Min(Count, Items[StackIndex].Count);
		Items[StackIndex].Count -= Out.Count;
		if (Items[StackIndex].Count <= 0)
		{
			Items.RemoveAt(StackIndex);
		}
	}
	return Out;
}

int32 FSpaceInventory::Best(const ESpaceItemKind Kind) const
{
	int32 Best = -1;
	double BestValue = -1.0;
	for (int32 Index = 0; Index < Items.Num(); ++Index)
	{
		const FSpaceItemType& Item = SpaceItems::Type(Items[Index].Type);
		const double Value = Item.Power * (0.5 + 0.5 * Items[Index].Condition);
		if (Item.Kind == Kind && Value > BestValue)
		{
			Best = Index;
			BestValue = Value;
		}
	}
	return Best;
}

int32 FSpaceInventory::StackOf(const int32 Type) const
{
	return Items.IndexOfByPredicate([Type](const FSpaceStack& Stack) { return Stack.Type == Type; });
}

float FSpaceInventory::Wear(const int32 StackIndex, const float Amount)
{
	if (!Items.IsValidIndex(StackIndex))
	{
		return 0.f;
	}
	Items[StackIndex].Condition = FMath::Clamp(Items[StackIndex].Condition - Amount, 0.f, 1.f);
	return Items[StackIndex].Condition;
}

int32 FSpaceInventory::Worth() const
{
	int32 Total = 0;
	for (const FSpaceStack& Stack : Items)
	{
		Total += SpaceItems::Worth(Stack) * Stack.Count;
	}
	return Total;
}

int32 FSpaceInventory::Move(FSpaceInventory& From, FSpaceInventory& To, const int32 StackIndex, const int32 Count)
{
	if (!From.Items.IsValidIndex(StackIndex) || &From == &To)
	{
		return 0;
	}
	const FSpaceStack Source = From.Items[StackIndex];
	const int32 Moved = To.Add(Source.Type, FMath::Min(Count, Source.Count), Source.Condition);
	From.Take(StackIndex, Moved);
	return Moved;
}

void FSpaceInventory::Tidy()
{
	// Kept in the catalogue's order (cargo, then what people carry, then components), best first.
	Items.StableSort([](const FSpaceStack& A, const FSpaceStack& B) { return A.Type != B.Type ? A.Type < B.Type : A.Condition > B.Condition; });
}

TSharedRef<FJsonObject> FSpaceInventory::Save() const
{
	const TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
	Out->SetNumberField(TEXT("credits"), Credits);
	Out->SetNumberField(TEXT("capacity"), CapacityKg);
	TArray<TSharedPtr<FJsonValue>> List;
	for (const FSpaceStack& Stack : Items)
	{
		const TSharedRef<FJsonObject> Each = MakeShared<FJsonObject>();
		Each->SetStringField(TEXT("id"), SpaceItems::Type(Stack.Type).Id);
		Each->SetNumberField(TEXT("n"), Stack.Count);
		Each->SetNumberField(TEXT("c"), Stack.Condition);
		List.Add(MakeShared<FJsonValueObject>(Each));
	}
	Out->SetArrayField(TEXT("items"), List);
	return Out;
}

void FSpaceInventory::Load(const TSharedPtr<FJsonObject>& From)
{
	Items.Reset();
	if (!From.IsValid())
	{
		return;
	}
	Credits = static_cast<int32>(From->GetNumberField(TEXT("credits")));
	double Capacity = CapacityKg;
	if (From->TryGetNumberField(TEXT("capacity"), Capacity))
	{
		CapacityKg = Capacity;
	}
	const TArray<TSharedPtr<FJsonValue>>* List = nullptr;
	if (From->TryGetArrayField(TEXT("items"), List))
	{
		for (const TSharedPtr<FJsonValue>& Value : *List)
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			const int32 Type = Each.IsValid() ? SpaceItems::Find(Each->GetStringField(TEXT("id"))) : -1;
			if (Type >= 0)
			{
				// (Put straight in: what was kept fitted when it was kept.)
				FSpaceStack& Stack = Items.AddDefaulted_GetRef();
				Stack.Type = Type;
				Stack.Count = static_cast<int32>(Each->GetNumberField(TEXT("n")));
				Stack.Condition = static_cast<float>(Each->GetNumberField(TEXT("c")));
			}
		}
	}
	Tidy();
}
