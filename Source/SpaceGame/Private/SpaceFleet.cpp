#include "SpaceFleet.h"

#include "Engine/World.h"
#include "SpaceShip.h"

namespace SpaceFleetPart
{
	double Unit(uint32& Dice)
	{
		Dice = Dice * 1664525u + 1013904223u;
		return (Dice >> 8) / 16777216.0;
	}

	const TCHAR* Given[] = {TEXT("Ada"), TEXT("Bram"), TEXT("Corin"), TEXT("Dagny"), TEXT("Esme"), TEXT("Fenn"), TEXT("Greer"), TEXT("Hollis"), TEXT("Ines"), TEXT("Jory"),
		TEXT("Kestrel"), TEXT("Lior"), TEXT("Mara"), TEXT("Niall"), TEXT("Orla"), TEXT("Pell"), TEXT("Quill"), TEXT("Rhea"), TEXT("Soren"), TEXT("Tamsin"), TEXT("Ulla"),
		TEXT("Vance"), TEXT("Wren"), TEXT("Yusuf"), TEXT("Zara")};
	const TCHAR* Family[] = {TEXT("Ashdown"), TEXT("Brightwater"), TEXT("Calloway"), TEXT("Drummond"), TEXT("Ellery"), TEXT("Fairholm"), TEXT("Garrick"), TEXT("Halloran"),
		TEXT("Ivers"), TEXT("Kettering"), TEXT("Locke"), TEXT("Marchetti"), TEXT("Northcott"), TEXT("Okafor"), TEXT("Penhallow"), TEXT("Quarry"), TEXT("Rourke"),
		TEXT("Sallow"), TEXT("Thorne"), TEXT("Vasquez"), TEXT("Whitlock"), TEXT("Yarrow")};
	const TCHAR* ShipNames[] = {TEXT("Resolute"), TEXT("Vigil"), TEXT("Steadfast"), TEXT("Harrier"), TEXT("Lodestar"), TEXT("Bulwark"), TEXT("Tempest"), TEXT("Sentinel"),
		TEXT("Meridian Star"), TEXT("Halberd"), TEXT("Constance"), TEXT("Ardent"), TEXT("Warden"), TEXT("Kestrel"), TEXT("Defiance"), TEXT("Lantern"), TEXT("Gauntlet"),
		TEXT("Providence"), TEXT("Corsair"), TEXT("Anvil")};
}

// --- names -----------------------------------------------------------------------------------------------------------

const TCHAR* FSpaceFleetBattle::MoveName(const EFleetMove Move)
{
	static const TCHAR* Names[] = {TEXT("hold"), TEXT("advance"), TEXT("fall back"), TEXT("follow the flagship"), TEXT("flank left"), TEXT("flank right"), TEXT("to a point")};
	return Names[FMath::Clamp(static_cast<int32>(Move), 0, 6)];
}

const TCHAR* FSpaceFleetBattle::FormationName(const EFleetFormation Formation)
{
	static const TCHAR* Names[] = {TEXT("line abreast"), TEXT("column"), TEXT("wedge"), TEXT("wall"), TEXT("screen")};
	return Names[FMath::Clamp(static_cast<int32>(Formation), 0, 4)];
}

const TCHAR* FSpaceFleetBattle::StanceName(const ASpaceRaider::EStance Stance)
{
	static const TCHAR* Names[] = {TEXT("aggressive"), TEXT("neutral"), TEXT("evasive"), TEXT("hold fire")};
	return Names[FMath::Clamp(static_cast<int32>(Stance), 0, 3)];
}

const TCHAR* FSpaceFleetBattle::StrikeName(const EFleetStrike Strike)
{
	static const TCHAR* Names[] = {TEXT("patrol"), TEXT("strike"), TEXT("escort"), TEXT("recall")};
	return Names[FMath::Clamp(static_cast<int32>(Strike), 0, 3)];
}

const TCHAR* FSpaceFleetBattle::PostName(const EFleetPost Post)
{
	static const TCHAR* Names[] = {TEXT("fleet captain"), TEXT("ship captain"), TEXT("squadron leader"), TEXT("pilot")};
	return Names[FMath::Clamp(static_cast<int32>(Post), 0, 3)];
}

FString FSpaceFleetBattle::Describe(const FFleetOrders& Orders, const bool bSquadron) const
{
	const FFleetGroup* Target = Group(Orders.TargetGroup);
	const FFleetGroup* Guard = Group(Orders.GuardGroup);
	if (bSquadron)
	{
		return FString::Printf(TEXT("%s%s, %s"), StrikeName(Orders.Strike),
			Orders.Strike == EFleetStrike::Strike && Target ? *FString::Printf(TEXT(" %s"), *Target->Name) : (Orders.Strike == EFleetStrike::Patrol || Orders.Strike == EFleetStrike::Escort) && Guard
			? *FString::Printf(TEXT(" over %s"), *Guard->Name) : TEXT(""), StanceName(Orders.Stance));
	}
	return FString::Printf(TEXT("%s, %s, %s%s%s"), MoveName(Orders.Move), FormationName(Orders.Formation), StanceName(Orders.Stance),
		Target ? *FString::Printf(TEXT(", on %s"), *Target->Name) : TEXT(""), Orders.BoardGroup >= 0 ? TEXT(", boarding") : TEXT(""));
}

// --- setting out -----------------------------------------------------------------------------------------------------

void FSpaceFleetBattle::Begin(ASpaceBattle* InBattle, ASpaceShip* InPlayer, const FVector& CentreCm, const FVector& InUp, const uint32 Seed)
{
	Battle = InBattle;
	Player = InPlayer;
	Up = InUp.GetSafeNormal(UE_SMALL_NUMBER, FVector::UpVector);
	Dice = Seed * 2654435761u + 17u;
	Sides.Reset();
	Groups.Reset();
	Log.Reset();
	bOver = false;
	Winner = -1;
	(void)CentreCm;
}

FFleetOfficer FSpaceFleetBattle::MakeOfficer(const EFleetPost Post, const ESpaceFaction Faction)
{
	using namespace SpaceFleetPart;
	FFleetOfficer Who;
	Dice = Dice * 1664525u + 1013904223u;
	const uint32 Roll = Dice >> 8;
	Who.Name = FString::Printf(TEXT("%s %s"), SpaceFleetPart::Given[Roll % UE_ARRAY_COUNT(SpaceFleetPart::Given)], SpaceFleetPart::Family[(Roll / 31) % UE_ARRAY_COUNT(SpaceFleetPart::Family)]);
	static const TCHAR* Ranks[] = {TEXT("Commodore"), TEXT("Captain"), TEXT("Lieutenant"), TEXT("Ensign")};
	Who.Rank = Faction == ESpaceFaction::Kites ? FString(TEXT("Raider")) : FString(Ranks[FMath::Clamp(static_cast<int32>(Post), 0, 3)]);
	Who.Skill = static_cast<int32>((Roll / 7) % 4);
	return Who;
}

int32 FSpaceFleetBattle::AddSide(const ESpaceFaction Faction, const FString& Name, const bool bPlayers)
{
	FFleetSide Side;
	Side.Faction = Faction;
	Side.Name = Name;
	Side.bPlayers = bPlayers;
	Side.Captain = MakeOfficer(EFleetPost::FleetCaptain, Faction);
	return Sides.Add(Side);
}

int32 FSpaceFleetBattle::AddTaskGroup(const int32 Side, const FString& Name, const TArray<ESpaceWarshipClass>& Ships, const FVector& AtCm, const FVector& Facing)
{
	using namespace SpaceFleetPart;
	FFleetGroup Made;
	Made.Id = NextGroup++;
	Made.Side = Side;
	Made.Name = Name;
	Made.Leader = MakeOfficer(EFleetPost::ShipCaptain, Sides[Side].Faction);
	Made.Anchor = AtCm;
	Made.Facing = (Facing - Up * FVector::DotProduct(Facing, Up)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	Made.Size = Ships.Num();
	const FVector Right = FVector::CrossProduct(Up, Made.Facing);
	for (int32 Index = 0; Index < Ships.Num(); ++Index)
	{
		const FVector At = AtCm + Right * (Index - (Ships.Num() - 1) * 0.5) * 150000.0;
		ASpaceWarship* Ship = Battle ? Battle->GetWorld()->SpawnActor<ASpaceWarship>(At, FRotationMatrix::MakeFromXZ(Made.Facing, Up).Rotator()) : nullptr;
		if (!Ship)
		{
			continue;
		}
		Dice = Dice * 1664525u + 1013904223u;
		// (No two ships of a battle share a name.)
		FString Called = ShipNames[(Dice >> 12) % UE_ARRAY_COUNT(ShipNames)];
		for (int32 Try = 0; Try < UE_ARRAY_COUNT(ShipNames) && UsedNames.Contains(Called); ++Try)
		{
			Called = ShipNames[((Dice >> 12) + Try + 1) % UE_ARRAY_COUNT(ShipNames)];
		}
		UsedNames.Add(Called);
		Ship->LaunchWarship(Battle, Ships[Index], Sides[Side].Faction, Side, Dice >> 8, Called);
		Ship->Command.Group = Made.Id;
		Ship->CaptainSkill = Index == 0 ? Made.Leader.Skill : Ship->CaptainSkill;
		Battle->Adopt(Ship);
		Made.Members.Add(Ship);
	}
	if (Sides[Side].Flagship < 0)
	{
		Sides[Side].Flagship = Made.Id;
	}
	Groups.Add(Made);
	return Made.Id;
}

int32 FSpaceFleetBattle::AddSquadron(const int32 Side, const FString& Name, const int32 CarrierGroup, const int32 Size)
{
	FFleetGroup Made;
	Made.Id = NextGroup++;
	Made.Side = Side;
	Made.Name = Name;
	Made.bSquadron = true;
	Made.Size = Size;
	Made.Leader = MakeOfficer(EFleetPost::SquadronLeader, Sides[Side].Faction);
	if (const FFleetGroup* From = Group(CarrierGroup))
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Each : From->Members)
		{
			ASpaceWarship* Carrier = Cast<ASpaceWarship>(Each.Get());
			if (Carrier && Carrier->Kind().Hangar > 0 && !Made.Carrier.IsValid())
			{
				Made.Carrier = Carrier;
			}
		}
		Made.Anchor = From->Anchor;
		Made.Facing = From->Facing;
		Made.Ordered.GuardGroup = Made.Acting.GuardGroup = CarrierGroup;
	}
	Made.Ordered.Strike = Made.Acting.Strike = EFleetStrike::Patrol;
	Groups.Add(Made);
	return Made.Id;
}

int32 FSpaceFleetBattle::AddFlight(const int32 Side, const FString& Name, const FVector& AtCm, const FVector& Facing, const int32 Size)
{
	FFleetGroup Made;
	Made.Id = NextGroup++;
	Made.Side = Side;
	Made.Name = Name;
	Made.bSquadron = true;
	Made.Size = Size;
	Made.Leader = MakeOfficer(EFleetPost::SquadronLeader, Sides[Side].Faction);
	Made.Anchor = AtCm;
	Made.Facing = (Facing - Up * FVector::DotProduct(Facing, Up)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	Made.Ordered.Strike = Made.Acting.Strike = EFleetStrike::Patrol;
	const FVector Right = FVector::CrossProduct(Up, Made.Facing);
	for (int32 Index = 0; Index < Size && Battle; ++Index)
	{
		const FVector At = AtCm + Right * (Index - (Size - 1) * 0.5) * 20000.0;
		ASpaceRaider* Fighter = Battle->GetWorld()->SpawnActor<ASpaceRaider>(At, Made.Facing.Rotation());
		if (!Fighter)
		{
			continue;
		}
		Dice = Dice * 1664525u + 1013904223u;
		Fighter->Launch(Battle, 0, Dice >> 8, Sides[Side].Faction, ESpaceCraftRole::Fighter, At);
		Fighter->Command.bActive = true;
		Fighter->Command.Team = Side;
		Fighter->Command.Group = Made.Id;
		Fighter->Callsign = FString::Printf(TEXT("%s %d"), *Name, Index + 1);
		Battle->Adopt(Fighter);
		Made.Members.Add(Fighter);
	}
	Groups.Add(Made);
	return Made.Id;
}

int32 FSpaceFleetBattle::AdoptGroup(const int32 Side, const FString& Name, const FString& Key, const TArray<ASpaceRaider*>& Craft, const int32 TargetGroup)
{
	FFleetGroup Made;
	Made.Id = NextGroup++;
	Made.Side = Side;
	Made.Name = Name;
	Made.Key = Key;
	Made.bAdopted = true;
	bool bCapital = false;
	FVector Sum = FVector::ZeroVector;
	FVector Going = FVector::ZeroVector;
	for (ASpaceRaider* Each : Craft)
	{
		if (Each)
		{
			bCapital |= Each->IsCapital();
			Sum += Each->GetActorLocation();
			Going += Each->Velocity();
			Made.Members.Add(Each);
		}
	}
	const int32 Count = Made.Members.Num();
	Made.bSquadron = !bCapital;
	Made.Size = Count;
	Made.Leader = MakeOfficer(bCapital ? EFleetPost::ShipCaptain : EFleetPost::SquadronLeader, Sides[Side].Faction);
	Made.Anchor = Count > 0 ? Sum / Count : FVector::ZeroVector;
	Made.AnchorVelocity = Count > 0 ? Going / Count : FVector::ZeroVector;
	const FFleetGroup* After = Group(TargetGroup);
	const FVector Way = After ? (After->bPlayers && Player.IsValid() ? Player->GetActorLocation() : After->Anchor) - Made.Anchor : Made.AnchorVelocity;
	Made.Facing = (Way - Up * FVector::DotProduct(Way, Up)).GetSafeNormal(UE_SMALL_NUMBER, FVector::ForwardVector);
	// What they were about when taken in, they go on with until told otherwise: at whoever they were after, pressing it.
	Made.Ordered.Strike = EFleetStrike::Patrol;
	if (After)
	{
		Made.Ordered.TargetGroup = TargetGroup;
		Made.Ordered.Strike = EFleetStrike::Strike;
		Made.Ordered.Move = EFleetMove::Advance;
		Made.Ordered.Stance = ASpaceRaider::EStance::Aggressive;
	}
	Made.Acting = Made.Ordered;
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Made.Members)
	{
		// (The player's own fighters are flown as they are, on her side: see ASpaceRaider::TeamIn.)
		if (Each->Part() != ESpaceCraftRole::Escort)
		{
			Each->Command.bActive = true;
			Each->Command.Team = Side;
			Each->Command.Group = Made.Id;
		}
	}
	Groups.Add(Made);
	return Made.Id;
}

void FSpaceFleetBattle::Join(const int32 GroupId, ASpaceRaider* Craft)
{
	FFleetGroup* Into = Group(GroupId);
	if (!Into || !Craft || InBattle(Craft))
	{
		return;
	}
	Into->Members.Add(Craft);
	Into->Size = FMath::Max(Into->Size, Into->Members.Num());
	if (Craft->Part() != ESpaceCraftRole::Escort)
	{
		Craft->Command.bActive = true;
		Craft->Command.Team = Into->Side;
		Craft->Command.Group = Into->Id;
	}
}

int32 FSpaceFleetBattle::PlayersWing(ASpaceRaider* Craft)
{
	if (!Craft || PlayerSide < 0 || InBattle(Craft))
	{
		return -1;
	}
	const FString Key = FString::Printf(TEXT("%d wing"), PlayerSide);
	int32 Id = GroupByKey(Key);
	if (Id < 0)
	{
		Id = AdoptGroup(PlayerSide, TEXT("Your wing"), Key, {Craft}, -1);
		if (FFleetGroup* Wing = Group(Id))
		{
			// Led by its senior pilot, under the player's own command; on her ship until told otherwise.
			Wing->bPlayersWing = true;
			Wing->bDelegated = false;
			Wing->bAdopted = true;
			Wing->Leader.Name = Craft->Pilot().IsEmpty() ? Wing->Leader.Name : Craft->Pilot();
			Wing->Leader.Rank = TEXT("Wing leader");
			Wing->Leader.Skill = Craft->Grade();
			FFleetOrders Guard;
			Guard.Move = EFleetMove::Follow;
			Guard.Strike = EFleetStrike::Escort;
			Guard.GuardGroup = PlayerGroup;
			Guard.Stance = ASpaceRaider::EStance::Neutral;
			Wing->Ordered = Wing->Acting = Guard;
		}
	}
	else
	{
		Join(Id, Craft);
		if (FFleetGroup* Wing = Group(Id); Wing && Craft->Grade() > Wing->Leader.Skill && !Craft->Pilot().IsEmpty())
		{
			Wing->Leader.Name = Craft->Pilot();
			Wing->Leader.Skill = Craft->Grade();
		}
	}
	Craft->Command.bActive = true;
	Craft->Command.Team = PlayerSide;
	Craft->Command.Group = Id;
	return Id;
}

int32 FSpaceFleetBattle::GroupByKey(const FString& Key) const
{
	const FFleetGroup* Found = Key.IsEmpty() ? nullptr : Groups.FindByPredicate([&Key](const FFleetGroup& Each) { return Each.Key == Key; });
	return Found ? Found->Id : -1;
}

bool FSpaceFleetBattle::InBattle(const ASpaceRaider* Craft) const
{
	for (const FFleetGroup& Each : Groups)
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Member : Each.Members)
		{
			if (Member.Get() == Craft)
			{
				return true;
			}
		}
	}
	return false;
}

void FSpaceFleetBattle::SetPlayer(const int32 Side, const EFleetPost Post, const int32 GroupId)
{
	PlayerSide = Side;
	PlayerPost = Post;
	PlayerGroup = GroupId;
	if (Battle)
	{
		Battle->PlayerTeam = Side;
	}
	if (Post == EFleetPost::FleetCaptain)
	{
		Sides[Side].Captain.bPlayer = true;
		Sides[Side].Captain.Name = TEXT("You");
		Sides[Side].Flagship = GroupId;
	}
	if (FFleetGroup* Mine = Group(GroupId))
	{
		Mine->bPlayers = true;
		// (To begin with, the player's own group forms on her ship.)
		Mine->Ordered.Move = Mine->Acting.Move = EFleetMove::Follow;
		if (Post == EFleetPost::FleetCaptain || Post == EFleetPost::SquadronLeader || Post == EFleetPost::ShipCaptain)
		{
			Mine->Leader.bPlayer = true;
			Mine->Leader.Name = TEXT("You");
		}
	}
}

FFleetGroup* FSpaceFleetBattle::Group(const int32 Id)
{
	return Groups.FindByPredicate([Id](const FFleetGroup& Each) { return Each.Id == Id; });
}

const FFleetGroup* FSpaceFleetBattle::Group(const int32 Id) const
{
	return Groups.FindByPredicate([Id](const FFleetGroup& Each) { return Each.Id == Id; });
}

// --- what there is ---------------------------------------------------------------------------------------------------

int32 FSpaceFleetBattle::Alive(const FFleetGroup& Of) const
{
	int32 Count = 0;
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Of.Members)
	{
		Count += Each.IsValid() && Each->IsAlive() && !Each->HasFled() ? 1 : 0;
	}
	return Count;
}

int32 FSpaceFleetBattle::Present(const FFleetGroup& Of) const
{
	return Alive(Of) + (Of.bPlayers && Player.IsValid() && !Player->IsWrecked() ? 1 : 0);
}

bool FSpaceFleetBattle::SeesPlayer(const int32 Side) const
{
	if (!Player.IsValid() || Player->IsWrecked())
	{
		return false;
	}
	// (As far as she can be made out, a good way further once they are on her.)
	const double Seen = Player->SeenAtM() * 100.0 * 1.6;
	for (const FFleetGroup& Each : Groups)
	{
		if (Each.Side != Side)
		{
			continue;
		}
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			if (Craft.IsValid() && Craft->IsAlive() && FVector::Dist(Craft->GetActorLocation(), Player->GetActorLocation()) < (Craft->IsCapital() ? Seen * 1.5 : Seen))
			{
				return true;
			}
		}
	}
	return false;
}

double FSpaceFleetBattle::Power(const int32 Side) const
{
	double Sum = 0.0;
	for (const FFleetGroup& Each : Groups)
	{
		if (Each.Side != Side)
		{
			continue;
		}
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			if (!Craft.IsValid() || !Craft->IsAlive() || Craft->HasFled())
			{
				continue;
			}
			const ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get());
			// (A warship by what is left of her and what her guns can still do; a fighter as a fighter.)
			// (A broken group counts for little till it rallies.)
			Sum += (Big ? (Big->HullShare() * Big->Kind().Hull + Big->ShieldShare() * Big->Kind().Shield) * (0.4 + 0.6 * Big->Part(ASpaceWarship::EPart::Guns)) * (Big->IsDisabled() ? 0.3 : 1.0)
				: (Craft->Part() == ESpaceCraftRole::Hauler ? 60.0 : 260.0) * (0.4 + 0.6 * Craft->HullShare())) * (Each.bBroken ? 0.4 : 1.0);
		}
		// (Fighters still aboard a carrier count too.)
		if (const ASpaceWarship* Deck = Each.bSquadron ? Each.Carrier.Get() : nullptr; Deck && Deck->IsAlive())
		{
			Sum += 120.0 * FMath::Min(Deck->FightersAboard(), FMath::Max(Each.Size - Alive(Each), 0));
		}
	}
	// The player's own ship, on her side (scaled for V7 frigates, heavy miners & capital carriers).
	if (Side == PlayerSide && Player.IsValid() && !Player->IsWrecked())
	{
		const FSpaceShipClass& Kind = Player->Class();
		const double HullPower = FMath::Max(Kind.HullPoints, 400.0) * Player->HullLevel();
		const double ShieldPower = FMath::Max(Kind.ShieldPoints, 200.0);
		Sum += HullPower + ShieldPower;
	}
	return Sum;
}

FVector FSpaceFleetBattle::CentreOf(const int32 Side) const
{
	FVector Sum = FVector::ZeroVector;
	double Count = 0.0;
	// (Where its capital ships are; a side of fighters only, where they are.)
	for (int32 Pass = 0; Pass < 2 && Count < 0.5; ++Pass)
	{
		for (const FFleetGroup& Each : Groups)
		{
			if (Each.Side != Side || (Pass == 0 && Each.bSquadron))
			{
				continue;
			}
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
			{
				if (Craft.IsValid() && Craft->IsAlive())
				{
					Sum += Craft->GetActorLocation();
					Count += 1.0;
				}
			}
		}
	}
	if (Side == PlayerSide && Player.IsValid() && Count < 0.5)
	{
		return Player->GetActorLocation();
	}
	return Count > 0.0 ? Sum / Count : FVector::ZeroVector;
}

FVector FSpaceFleetBattle::Centre() const
{
	return (CentreOf(0) + CentreOf(1)) * 0.5;
}

double FSpaceFleetBattle::SpeedOf(const FFleetGroup& Of) const
{
	double Slowest = Of.bSquadron ? 45000.0 : 1.0e9;
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Of.Members)
	{
		if (const ASpaceWarship* Big = Cast<ASpaceWarship>(Each.Get()); Big && Big->IsAlive())
		{
			Slowest = FMath::Min(Slowest, Big->Kind().SpeedMps * 100.0 * (0.12 + 0.88 * Big->Part(ASpaceWarship::EPart::Engines)));
		}
	}
	return Slowest >= 1.0e9 ? 15000.0 : Slowest;
}

void FSpaceFleetBattle::Tell(const FString& What)
{
	News.Add(What);
	Log.Add(What);
	if (Log.Num() > 40)
	{
		Log.RemoveAt(0);
	}
}

// --- orders ----------------------------------------------------------------------------------------------------------

bool FSpaceFleetBattle::CanOrder(const int32 GroupId) const
{
	const FFleetGroup* Of = Group(GroupId);
	if (!Of || Of->Side != PlayerSide)
	{
		return false;
	}
	// The fleet captain orders any of their side's groups; a leader (or captain) only their own.
	return PlayerPost == EFleetPost::FleetCaptain || (GroupId == PlayerGroup && PlayerPost != EFleetPost::Pilot);
}

void FSpaceFleetBattle::Reform(FFleetGroup& Of) const
{
	// (Its formation is set out afresh from where its ships are, as they are going.)
	FVector Sum = FVector::ZeroVector;
	FVector Going = FVector::ZeroVector;
	int32 Count = 0;
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Of.Members)
	{
		if (Each.IsValid() && Each->IsAlive())
		{
			Sum += Each->GetActorLocation();
			Going += Each->Velocity();
			++Count;
		}
	}
	if (Count > 0)
	{
		Of.Anchor = Sum / Count;
		Of.AnchorVelocity = Going / Count;
	}
}

void FSpaceFleetBattle::Order(FFleetGroup& Of, const FFleetOrders& Orders, const double Now, const int32 Delay)
{
	if (Of.Ordered == Orders)
	{
		return;
	}
	Of.Ordered = Orders;
	// It takes a moment to reach them: the worse the leader at the giving end (Delay: their skill), and the receiving one,
	// the longer; and a damaged bridge on the group's ship slows it further.
	double Bridge = 1.0;
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Of.Members)
	{
		if (const ASpaceWarship* Big = Cast<ASpaceWarship>(Each.Get()); Big && Big->IsAlive())
		{
			Bridge = FMath::Min(Bridge, Big->Part(ASpaceWarship::EPart::Bridge));
		}
	}
	Of.ArrivesAt = Now + (0.8 + (3 - Delay) * 0.6 + (3 - Of.Leader.Skill) * 0.4) * (2.0 - Bridge) * (Of.IsShaken() ? 1.5 : 1.0);
}

FString FSpaceFleetBattle::Give(const int32 GroupId, const FFleetOrders& Orders, const double Now)
{
	FFleetGroup* Of = Group(GroupId);
	if (!Of || !CanOrder(GroupId))
	{
		return TEXT("not yours to order");
	}
	Of->bDelegated = false;
	// The player's own orders get through fast (they are the one giving them, over their own comms).
	Order(*Of, Orders, Now, 3);
	if (Of->bPlayers)
	{
		if (Of->Acting.Move != Of->Ordered.Move && !Of->bSquadron)
		{
			Reform(*Of);
		}
		Of->Acting = Of->Ordered;
		Of->ArrivesAt = Now;
	}
	return FString();
}

void FSpaceFleetBattle::Delegate(const int32 GroupId, const bool bOn)
{
	if (FFleetGroup* Of = Group(GroupId); Of && CanOrder(GroupId))
	{
		Of->bDelegated = bOn;
	}
}

// --- the battle going on ---------------------------------------------------------------------------------------------

void FSpaceFleetBattle::Tick(const float DeltaSeconds, const double Now)
{
	if (!Battle || bOver)
	{
		return;
	}
	Clock = Now;
	// (Each group's nerve, from its leader, when it first comes into it.)
	for (FFleetGroup& Each : Groups)
	{
		if (!Each.bNerveSet)
		{
			Each.bNerveSet = true;
			Each.Morale = StartingNerve(Each);
		}
	}
	// The fleet captains, as often as they think (the better, the oftener); the player's side's only if it is not theirs.
	for (FFleetSide& Side : Sides)
	{
		Side.ThinkClock -= DeltaSeconds;
		const bool bAI = !(Side.bPlayers && Side.Captain.bPlayer);
		if (Side.ThinkClock <= 0.0)
		{
			Side.ThinkClock = 9.0 - 1.5 * Side.Captain.Skill;
			if (bAI)
			{
				CommanderThinks(Side, Now);
			}
		}
	}
	for (FFleetGroup& Each : Groups)
	{
		// Orders reach the group (a new way of moving: it starts from where its ships are); not a broken one, which is
		// falling back whatever it is told until it rallies.
		if (Now >= Each.ArrivesAt && !(Each.Acting == Each.Ordered) && !Each.bBroken)
		{
			if (Each.Acting.Move != Each.Ordered.Move && !Each.bSquadron)
			{
				Reform(Each);
			}
			Each.Acting = Each.Ordered;
			if (Each.Side == PlayerSide && PlayerGroup == Each.Id && !Each.Leader.bPlayer)
			{
				OrdersForPlayer = FString::Printf(TEXT("%s %s: %s"), *Each.Leader.Rank, *Each.Leader.Name, *Describe(Each.Acting, Each.bSquadron));
				News.Add(FString::Printf(TEXT("ORDERS: %s"), *Describe(Each.Acting, Each.bSquadron).ToUpper()));
			}
			else if (Each.Side == PlayerSide && PlayerGroup == Each.Id && PlayerPost != EFleetPost::FleetCaptain)
			{
				OrdersForPlayer = FString::Printf(TEXT("%s %s: %s"), *Sides[Each.Side].Captain.Rank, *Sides[Each.Side].Captain.Name, *Describe(Each.Acting, Each.bSquadron));
			}
		}
		Each.ThinkClock -= DeltaSeconds;
		if (Each.ThinkClock <= 0.0)
		{
			Each.ThinkClock = 2.5 - 0.4 * Each.Leader.Skill;
			LeaderThinks(Each, Now);
		}
		if (Each.bSquadron)
		{
			TickSquadron(Each, Now);
		}
		Steer(Each, DeltaSeconds);
		Apply(Each);
		TickBoarding(Each);
	}
	// What is happening in the boardings aboard her ships, told as it goes; and her captains' special orders, by their
	// own judgement (a moment's thought each, every couple of seconds), told for the player's own side.
	SpecialClock -= DeltaSeconds;
	const bool bCaptainsThink = SpecialClock <= 0.0;
	SpecialClock = bCaptainsThink ? 2.0 : SpecialClock;
	for (FFleetGroup& Each : Groups)
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			if (ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get()))
			{
				for (const FString& Line : Big->TakeBoardingNews())
				{
					Tell(Line);
				}
				if (bCaptainsThink && Big->IsAlive())
				{
					Big->TrySpecial(Big->SpecialWanted());
				}
				for (const FString& Line : Big->TakeSpecialNews())
				{
					if (Each.Side == PlayerSide)
					{
						Tell(Line);
					}
				}
			}
		}
	}
	// Ships taken by boarders change sides: into the group of those who took them.
	for (FFleetGroup& Each : Groups)
	{
		for (int32 Index = Each.Members.Num() - 1; Index >= 0; --Index)
		{
			ASpaceWarship* Big = Cast<ASpaceWarship>(Each.Members[Index].Get());
			const int32 TakenBy = Big ? Big->TakeCaptured() : -1;
			if (TakenBy < 0)
			{
				continue;
			}
			Each.Members.RemoveAt(Index);
			if ((Each.WorldFleet > 0 || Each.GarrisonPlace >= 0) && Each.CraftWeight > 0.0)
			{
				FFleetWorldLoss Loss;
				Loss.Fleet = Each.WorldFleet;
				Loss.Place = Each.GarrisonPlace;
				Loss.Weight = Each.CraftWeight;
				Loss.bCaptured = true;
				Loss.CaptorSide = TakenBy;
				WorldLosses.Add(Loss);
			}
			FFleetGroup* Prize = Groups.FindByPredicate([TakenBy](const FFleetGroup& Other) { return Other.Side == TakenBy && !Other.bSquadron; });
			// (Her side set at once: the battle may be over before her new group's orders are next written.)
			Big->Command.Team = TakenBy;
			if (Prize)
			{
				Big->Command.Group = Prize->Id;
				Prize->Members.Add(Big);
			}
			++Captured;
			Tell(Big->HasStruck() ? FString::Printf(TEXT("A prize crew of the %s is aboard %s"), *Sides[TakenBy].Name, *Big->Title())
				: FString::Printf(TEXT("%s has been taken by boarders: she fights for the %s now"), *Big->Title(), *Sides[TakenBy].Name));
		}
	}
	// The dead counted (what is gone without being destroyed, taken off the board by the game, is only gone).
	for (FFleetGroup& Each : Groups)
	{
		for (int32 Index = Each.Members.Num() - 1; Index >= 0; --Index)
		{
			const TWeakObjectPtr<ASpaceRaider>& Craft = Each.Members[Index];
			if (!Craft.IsValid())
			{
				Each.Members.RemoveAt(Index);
				continue;
			}
			if (!Craft->IsAlive() || Craft->HasFled())
			{
				if (const ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get()))
				{
					Tell(FString::Printf(TEXT("%s of the %s is destroyed"), *Big->Title(), *Sides[Each.Side].Name));
				}
				// (What it stood for in the world is lost to it, a whole ship at a time.)
				if ((Each.WorldFleet > 0 || Each.GarrisonPlace >= 0) && Each.CraftWeight > 0.0 && !Craft->HasFled())
				{
					FFleetWorldLoss Loss;
					Loss.Fleet = Each.WorldFleet;
					Loss.Place = Each.GarrisonPlace;
					Loss.Weight = Each.CraftWeight;
					Loss.bByPlayer = Craft->WasPlayers();
					WorldLosses.Add(Loss);
				}
				// Its nerve: the group's own loss hurts the most (the more, the smaller it is; the less, the better led; its
				// leader's ship the worst); its side's groups near it feel it too; the other side's are the bolder for it.
				// (One that ran from it is no blow to anyone.)
				if (!Craft->HasFled())
				{
					// (A squadron is used to losing fighters, and its carrier makes them good: it feels each less.)
					const bool bCapital = Craft->IsCapital();
					Each.Morale -= (66.0 / FMath::Max(Each.Size, 2) * (Each.bSquadron ? 0.75 : 1.0) + (Index == 0 ? 10.0 : 0.0)) * (1.2 - 0.15 * Each.Leader.Skill);
					Each.QuietFor = 0.0;
					for (FFleetGroup& Other : Groups)
					{
						if (&Other != &Each && FVector::Dist(Other.Anchor, Each.Anchor) < 2000000.0)
						{
							// (A warship going is felt by everyone near; a fighter, hardly.)
							Other.Morale += (Other.Side == Each.Side ? -1.0 : 0.7) * (bCapital ? 4.0 : 1.0);
						}
					}
				}
				++Each.Lost;
				Destroyed[FMath::Clamp(Each.Side, 0, 1)] += 1;
				Each.Members.RemoveAt(Index);
			}
		}
	}
	TickMorale(DeltaSeconds);
	if (PlayerSide >= 0 && (!Player.IsValid() || Player->IsWrecked()))
	{
		PlayerLost();
		return;
	}
	// The player gone from the field (jumped away, cruised off) without it being decided: for them it is over, as it stood.
	if (PlayerSide >= 0 && Player.IsValid())
	{
		double Nearest = 1.0e12;
		for (const FFleetGroup& Other : Groups)
		{
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Other.Side != PlayerSide ? Other.Members : TArray<TWeakObjectPtr<ASpaceRaider>>())
			{
				if (Craft.IsValid() && Craft->IsAlive())
				{
					Nearest = FMath::Min(Nearest, FVector::Dist(Craft->GetActorLocation(), Player->GetActorLocation()));
				}
			}
		}
		AwayFor = Nearest < 1.0e12 && Nearest > 8000000.0 ? AwayFor + DeltaSeconds : 0.0;
		if (AwayFor > 20.0)
		{
			bOver = true;
			bPlayerLeft = true;
			Winner = Power(PlayerSide) >= Power(EnemySide(PlayerSide)) ? PlayerSide : EnemySide(PlayerSide);
			Tell(FString::Printf(TEXT("You have left the field: the %s had the better of it"), *Sides[Winner].Name));
			return;
		}
	}
	// A fight she was only watching, left behind: for her it is over.
	if (PlayerSide < 0 && Player.IsValid())
	{
		AwayFor = FVector::Dist(Centre(), Player->GetActorLocation()) > 8000000.0 ? AwayFor + DeltaSeconds : 0.0;
		if (AwayFor > 20.0)
		{
			bOver = true;
			bPlayerLeft = true;
			Winner = Power(0) >= Power(1) ? 0 : 1;
			Tell(FString::Printf(TEXT("You have left the fight behind: the %s had the better of it"), *Sides[Winner].Name));
			return;
		}
	}
	// Over: a side with nothing left fighting (its fighters aboard a dead carrier count for nothing), or one that has drawn
	// off and stayed clear.
	for (int32 Side = 0; Side < Sides.Num() && !bOver; ++Side)
	{
		const bool bGone = Power(Side) <= 1.0 && Coming[FMath::Clamp(Side, 0, 1)] == 0;
		FFleetSide& Them = Sides[Side];
		if (Them.bWithdrawing)
		{
			// (For the player's side, it is over when the player is clear of every enemy ship: what is left of their fleet
			// makes off as it can.)
			double Apart = FVector::Dist(CentreOf(Side), CentreOf(EnemySide(Side)));
			if (Side == PlayerSide && Player.IsValid())
			{
				Apart = 1.0e12;
				for (const FFleetGroup& Other : Groups)
				{
					for (const TWeakObjectPtr<ASpaceRaider>& Craft : Other.Side != Side ? Other.Members : TArray<TWeakObjectPtr<ASpaceRaider>>())
					{
						if (Craft.IsValid() && Craft->IsAlive())
						{
							Apart = FMath::Min(Apart, FVector::Dist(Craft->GetActorLocation(), Player->GetActorLocation()));
						}
					}
				}
			}
			Them.ClearFor = Apart > 3000000.0 ? Them.ClearFor + DeltaSeconds : 0.0;
		}
		if (bGone || Them.ClearFor > 15.0)
		{
			bOver = true;
			Winner = EnemySide(Side);
			Tell(bGone ? FString::Printf(TEXT("Nothing of the %s is left fighting: the %s have the field"), *Them.Name, *Sides[Winner].Name)
				: FString::Printf(TEXT("The %s have drawn off: the %s have the field"), *Them.Name, *Sides[Winner].Name));
		}
	}
}

void FSpaceFleetBattle::SoundRetreat(const int32 Side, const double Now)
{
	if (!Sides.IsValidIndex(Side) || Sides[Side].bWithdrawing)
	{
		return;
	}
	Sides[Side].bWithdrawing = true;
	for (FFleetGroup& Each : Groups)
	{
		if (Each.Side != Side)
		{
			continue;
		}
		FFleetOrders Orders = Each.Ordered;
		Orders.Move = EFleetMove::FallBack;
		Orders.Stance = ASpaceRaider::EStance::Evasive;
		Orders.Formation = EFleetFormation::Column;
		Orders.Strike = EFleetStrike::Recall;
		Orders.BoardGroup = -1;
		Each.bDelegated = false;
		Order(Each, Orders, Now, Sides[Side].Captain.Skill);
	}
	Tell(FString::Printf(TEXT("The %s are drawing off"), *Sides[Side].Name));
}

void FSpaceFleetBattle::PlayerLost()
{
	if (bOver || PlayerSide < 0)
	{
		return;
	}
	// (Measured before the game takes the field off the board.)
	bOver = true;
	bPlayerLost = true;
	Winner = Power(PlayerSide) >= Power(EnemySide(PlayerSide)) ? PlayerSide : EnemySide(PlayerSide);
	Tell(FString::Printf(TEXT("Your ship is lost: the battle goes on without you, the %s getting the better of it"), *Sides[Winner].Name));
}

const FFleetGroup* FSpaceFleetBattle::MainTarget(const int32 Side) const
{
	// What a fleet captain goes for first: an enemy carrier while its fighters are out (it keeps them coming), else the
	// enemy capital group the worst knocked about, else the nearest; with no capital ships against them, the nearest group
	// of anything. (Raiders go for haulers before anything: the cargo is what they came for.)
	const int32 Foe = EnemySide(Side);
	const FVector Ours = CentreOf(Side);
	const bool bRaiders = Sides.IsValidIndex(Side) && Sides[Side].Faction == ESpaceFaction::Kites;
	const FFleetGroup* Best = nullptr;
	double BestScore = 1.0e18;
	for (int32 Pass = 0; Pass < 2 && !Best; ++Pass)
	{
		for (const FFleetGroup& Each : Groups)
		{
			if (Each.Side != Foe || (Pass == 0 && Each.bSquadron) || Present(Each) == 0)
			{
				continue;
			}
			double Hurt = 0.0;
			bool bCarrier = false;
			bool bCapital = false;
			bool bHaulers = false;
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
			{
				if (const ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get()); Big && Big->IsAlive())
				{
					Hurt += 1.0 - Big->HullShare();
					bCarrier |= Big->Kind().Hangar > 0;
					bCapital = true;
				}
				bHaulers |= Craft.IsValid() && Craft->IsAlive() && Craft->Part() == ESpaceCraftRole::Hauler;
			}
			// (The player's ship with no warship about her is a lesser prize than a task group.)
			const FVector At = Each.bPlayers && !bCapital && Player.IsValid() ? Player->GetActorLocation() : Each.Anchor;
			const double Score = FVector::Dist(At, Ours) * (1.0 - 0.5 * FMath::Min(Hurt, 1.0)) * (bCarrier ? 0.6 : 1.0) * (Pass == 0 && !bCapital ? 1.5 : 1.0)
				* (bRaiders && bHaulers ? 0.4 : 1.0);
			if (Score < BestScore)
			{
				BestScore = Score;
				Best = &Each;
			}
		}
	}
	return Best;
}

void FSpaceFleetBattle::CommanderThinks(FFleetSide& Side, const double Now)
{
	// A broken group of its own: rallied if the captain can (the better the captain, the surer).
	const int32 SideIndex = static_cast<int32>(&Side - Sides.GetData());
	// The enemy's helpless warships near its own: told to strike (sooner that than a boarding, if they will).
	for (const FFleetGroup& Theirs : Groups)
	{
		if (Theirs.Side == SideIndex)
		{
			continue;
		}
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Theirs.Members)
		{
			ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get());
			double Hers = 0.0;
			double Enemy = 0.0;
			if (Big && Big->IsDisabled() && !Big->IsBeingBoarded() && !Big->HasStruck())
			{
				WeightsAbout(Big->GetActorLocation(), Theirs.Side, Hers, Enemy, 2000000.0);
				if (Enemy > 0.0)
				{
					DemandSurrender(Big, SideIndex);
				}
			}
		}
	}
	for (FFleetGroup& Each : Groups)
	{
		if (Each.Side == SideIndex && Each.bBroken && Each.RallyRest <= 0.0 && !Each.bPlayers)
		{
			Rally(Each.Id, 0.4 + 0.15 * Side.Captain.Skill);
		}
	}
	const int32 Me = Sides.IndexOfByPredicate([&Side](const FFleetSide& Each) { return &Each == &Side; });
	const int32 Foe = EnemySide(Me);
	if (Me < 0 || Foe >= Sides.Num())
	{
		return;
	}
	// (The most it has had in the field: help that came by jump counts to what it brought.)
	Side.StartPower = FMath::Max(Side.StartPower, FMath::Max(Power(Me), 1.0));
	const double Ours = Power(Me);
	const double Theirs = FMath::Max(Power(Foe), 1.0);
	const double Odds = Ours / Theirs;
	// Beaten: draw off, all of it, and keep the fighters close.
	if (!Side.bWithdrawing && Odds < 0.35 && Ours < Side.StartPower * 0.4)
	{
		Side.bWithdrawing = true;
		Tell(FString::Printf(TEXT("The %s are drawing off"), *Side.Name));
	}
	const FFleetGroup* Target = MainTarget(Me);
	int32 Enemy = Target ? Target->Id : -1;
	// Enemy fighters about, and ours.
	int32 FoeFighters = 0;
	int32 OurFighters = 0;
	int32 CapitalGroups = 0;
	for (const FFleetGroup& Each : Groups)
	{
		// (Every fighter counts, the player's ship among them; haulers do not.)
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
		{
			if (Craft.IsValid() && Craft->IsAlive() && !Craft->HasFled() && !Craft->IsCapital() && Craft->Part() != ESpaceCraftRole::Hauler)
			{
				++(Each.Side == Me ? OurFighters : FoeFighters);
			}
		}
		if (Each.bPlayers && Player.IsValid() && !Player->IsWrecked())
		{
			++(Each.Side == Me ? OurFighters : FoeFighters);
		}
		if (!Each.bSquadron && Each.Side == Me && Alive(Each) > 0 && !Each.bPlayers)
		{
			++CapitalGroups;
		}
	}
	const FFleetGroup* Flag = Group(Side.Flagship);
	const bool bHasFlag = Flag && Present(*Flag) > 0;
	int32 CapitalIndex = 0;
	int32 SquadronIndex = 0;
	for (FFleetGroup& Each : Groups)
	{
		// (A group of the player's is theirs to order only if they command the fleet; else it takes the fleet captain's.)
		if (Each.Side != Me || Each.bDelegated || (Each.bPlayers && PlayerPost == EFleetPost::FleetCaptain))
		{
			continue;
		}
		FFleetOrders Orders = Each.Ordered;
		if (Each.bSquadron)
		{
			// Squadrons: the first keeps patrol over the flagship's group while enemy fighters are about; the rest strike
			// the main target if ours outnumber theirs, else patrol too. Drawing off, all are called home.
			// (A flight with no ship of its side to guard has nothing to hang back for: it presses, or draws off.)
			const bool bGuard = SquadronIndex++ == 0 && FoeFighters > 0 && bHasFlag;
			Orders.Strike = Side.bWithdrawing ? EFleetStrike::Recall : (!bGuard && (OurFighters >= FoeFighters || !bHasFlag) && Enemy >= 0) ? EFleetStrike::Strike : EFleetStrike::Patrol;
			Orders.TargetGroup = Orders.Strike == EFleetStrike::Strike ? Enemy : -1;
			Orders.GuardGroup = Side.Flagship;
			Orders.Stance = Orders.Strike == EFleetStrike::Strike ? ASpaceRaider::EStance::Aggressive : ASpaceRaider::EStance::Neutral;
		}
		else
		{
			bool bCarrier = false;
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
			{
				const ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get());
				bCarrier |= Big && Big->Kind().Hangar > 0;
			}
			Orders.TargetGroup = Enemy;
			if (Side.bWithdrawing)
			{
				Orders.Move = EFleetMove::FallBack;
				Orders.Stance = ASpaceRaider::EStance::Evasive;
				Orders.Formation = EFleetFormation::Column;
			}
			else if (bCarrier && CapitalGroups > 1)
			{
				// A carrier hangs back behind the line, under its fighters.
				Orders.Move = Each.Id == Side.Flagship ? EFleetMove::Hold : EFleetMove::Follow;
				Orders.Stance = ASpaceRaider::EStance::Neutral;
				Orders.Formation = EFleetFormation::Screen;
			}
			else if (Odds > 1.15)
			{
				// Stronger: in, and on the main target; a second group round the flank.
				Orders.Move = CapitalIndex == 1 ? EFleetMove::FlankLeft : EFleetMove::Advance;
				Orders.Stance = ASpaceRaider::EStance::Aggressive;
				Orders.Formation = Alive(Each) >= 3 ? EFleetFormation::Line : EFleetFormation::Wedge;
			}
			else if (Odds > 0.8)
			{
				Orders.Move = EFleetMove::Advance;
				Orders.Stance = ASpaceRaider::EStance::Neutral;
				Orders.Formation = EFleetFormation::Line;
			}
			else
			{
				// Weaker: hold, close up, and let them come on to the guns.
				Orders.Move = EFleetMove::Hold;
				Orders.Stance = ASpaceRaider::EStance::Neutral;
				Orders.Formation = EFleetFormation::Wall;
			}
			// Boarders, at an enemy ship disabled near it, if it has security to send.
			Orders.BoardGroup = -1;
			for (const FFleetGroup& Other : Groups)
			{
				if (Other.Side != Foe || Other.bSquadron)
				{
					continue;
				}
				for (const TWeakObjectPtr<ASpaceRaider>& Craft : Other.Members)
				{
					const ASpaceWarship* Prize = Cast<ASpaceWarship>(Craft.Get());
					if (Prize && Prize->IsDisabled() && !Prize->IsBeingBoarded() && FVector::Dist(Prize->GetActorLocation(), Each.Anchor) < 1200000.0)
					{
						Orders.BoardGroup = Other.Id;
					}
				}
				// The player's own ship, helpless: a prize like any.
				if (Other.bPlayers && Player.IsValid() && PlayerBoardable && PlayerBoardable() && Clock - PlayerBoardedAt > 240.0
					&& FVector::Dist(Player->GetActorLocation(), Each.Anchor) < 1200000.0)
				{
					Orders.BoardGroup = Other.Id;
				}
			}
			++CapitalIndex;
		}
		Order(Each, Orders, Now, Side.Captain.Skill);
	}
}

AActor* FSpaceFleetBattle::PickTarget(const FFleetGroup& Of, const int32 TargetGroup) const
{
	// Within the group given: a disabled ship is left for boarders; a squadron on a strike goes for the carrier first;
	// else the nearest.
	const FFleetGroup* Them = Group(TargetGroup);
	if (!Them)
	{
		return nullptr;
	}
	AActor* Best = nullptr;
	double BestScore = 1.0e18;
	// The player's ship in her group, if they can make her out.
	if (Them->bPlayers && Player.IsValid() && !Player->IsWrecked() && SeesPlayer(Of.Side))
	{
		Best = Player.Get();
		BestScore = FVector::Dist(Player->GetActorLocation(), Of.Anchor) * 0.9;
	}
	for (const TWeakObjectPtr<ASpaceRaider>& Craft : Them->Members)
	{
		if (!Craft.IsValid() || !Craft->IsAlive())
		{
			continue;
		}
		const ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get());
		double Score = FVector::Dist(Craft->GetActorLocation(), Of.Anchor);
		Score *= Big && Big->IsDisabled() ? 4.0 : 1.0;
		Score *= Of.bSquadron && Big && Big->Kind().Hangar > 0 ? 0.5 : 1.0;
		Score *= Big ? 1.0 - 0.4 * (1.0 - Big->HullShare()) : 1.0;
		if (Score < BestScore)
		{
			BestScore = Score;
			Best = Craft.Get();
		}
	}
	return Best;
}

void FSpaceFleetBattle::LeaderThinks(FFleetGroup& Of, const double Now)
{
	// What within the orders to go after.
	int32 TargetGroup = Of.Acting.TargetGroup;
	if (Of.bSquadron && Of.Acting.Strike != EFleetStrike::Strike)
	{
		TargetGroup = -1;
	}
	const FFleetGroup* TargetGrp = Group(TargetGroup);
	if ((!TargetGrp || Present(*TargetGrp) == 0) && !Of.bSquadron)
	{
		// The group given is gone: the nearest enemy group instead.
		const FFleetGroup* Next = MainTarget(Of.Side);
		TargetGroup = Next ? Next->Id : -1;
	}
	Of.Target = PickTarget(Of, TargetGroup);
	// (The player leading their own group: what she has locked is what it goes for.)
	if (Of.bPlayers && Of.Leader.bPlayer && Player.IsValid())
	{
		if (ASpaceRaider* Locked = Player->LockedRaider(); Locked && Locked->IsAlive() && !Locked->HasFled())
		{
			Of.Target = Locked;
		}
	}
	// A delegated group (or an AI side's that the player handed over) decides its own way: in on the nearest, as strong
	// as it is.
	if (Of.bDelegated)
	{
		FFleetOrders Own = Of.Ordered;
		const FFleetGroup* Next = MainTarget(Of.Side);
		Own.TargetGroup = Next ? Next->Id : -1;
		if (Of.bSquadron)
		{
			Own.Strike = Next ? EFleetStrike::Strike : EFleetStrike::Patrol;
		}
		else
		{
			Own.Move = Next ? EFleetMove::Advance : EFleetMove::Hold;
		}
		Own.Stance = ASpaceRaider::EStance::Aggressive;
		Order(Of, Own, Now, Of.Leader.Skill);
	}
	// What it is doing, in a few words.
	const int32 Count = Present(Of);
	Of.Doing = Count == 0 && !(Of.bSquadron && Of.Carrier.IsValid()) ? FString(TEXT("gone")) : Of.bBroken ? FString(TEXT("BROKEN: falling back out of it"))
		: FString::Printf(TEXT("%s%s%s"), Of.IsShaken() ? TEXT("shaken: ") : TEXT(""), *Describe(Of.Acting, Of.bSquadron), !Of.Target.IsValid() ? TEXT("")
			: Cast<ASpaceRaider>(Of.Target.Get()) ? *FString::Printf(TEXT(" — on %s"), *Cast<ASpaceRaider>(Of.Target.Get())->Title()) : TEXT(" — on your ship"));
}

FVector FSpaceFleetBattle::SlotOffset(const EFleetFormation Formation, const int32 Index, const int32 Count, const double Spacing, const FVector& Facing, const FVector& Right) const
{
	switch (Formation)
	{
	case EFleetFormation::Column:
		return -Facing * Index * Spacing;
	case EFleetFormation::Wedge:
	{
		const int32 Row = (Index + 1) / 2;
		const double Side = Index == 0 ? 0.0 : Index % 2 == 1 ? -1.0 : 1.0;
		return -Facing * Row * Spacing * 0.8 + Right * Side * Row * Spacing;
	}
	case EFleetFormation::Wall:
	{
		const int32 Across = FMath::Max(FMath::CeilToInt32(FMath::Sqrt(static_cast<double>(Count))), 1);
		const int32 Rows = (Count + Across - 1) / Across;
		return Right * ((Index % Across) - (Across - 1) * 0.5) * Spacing + Up * ((Index / Across) - (Rows - 1) * 0.5) * Spacing;
	}
	case EFleetFormation::Screen:
	{
		if (Index == 0)
		{
			return FVector::ZeroVector; // (the ship screened, in the middle)
		}
		const double Angle = (Index - 1) * UE_TWO_PI / FMath::Max(Count - 1, 1);
		return (Right * FMath::Cos(Angle) + Up * FMath::Sin(Angle)) * Spacing * 1.3 + Facing * Spacing * 0.4;
	}
	default:
		return Right * (Index - (Count - 1) * 0.5) * Spacing;
	}
}

void FSpaceFleetBattle::Steer(FFleetGroup& Of, const float Dt)
{
	const int32 Foe = EnemySide(Of.Side);
	const FVector EnemyAt = CentreOf(Foe);
	const FFleetGroup* Target = Group(Of.Acting.TargetGroup);
	const FVector Goal = Of.Target.IsValid() ? Of.Target->GetActorLocation() : Target && Present(*Target) > 0 ? Target->Anchor : EnemyAt;
	const double Speed = SpeedOf(Of) * 0.85;
	// The player leading it, and told to form on her: the formation is on her ship. (Given other orders, her group carries
	// them out like any, while she flies as she will or commands from above.)
	// (Her own ship with no warship of the group's with her, its place is where she is, whatever its orders.)
	bool bCapitals = false;
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Of.Members)
	{
		bCapitals |= Each.IsValid() && Each->IsAlive() && Each->IsCapital();
	}
	if (Of.bPlayers && Player.IsValid() && ((Of.Acting.Move == EFleetMove::Follow
		&& (PlayerPost == EFleetPost::FleetCaptain || PlayerPost == EFleetPost::ShipCaptain || PlayerPost == EFleetPost::SquadronLeader)) || !bCapitals))
	{
		Of.Anchor = Player->GetActorLocation();
		Of.AnchorVelocity = Player->Velocity();
		Of.Facing = Player->GetActorForwardVector();
		return;
	}
	// A squadron's place is over what it guards (or with its carrier until launched); a strike goes where its target is.
	if (Of.bSquadron)
	{
		const FFleetGroup* Guard = Group(Of.Acting.GuardGroup);
		FVector Over = Guard ? Guard->Anchor : Of.Carrier.IsValid() ? Of.Carrier->GetActorLocation() : Of.Anchor;
		if (Guard && Guard->bPlayers && Player.IsValid())
		{
			Over = Player->GetActorLocation();
		}
		const FVector Toward = (Goal - Over).GetSafeNormal(UE_SMALL_NUMBER, Of.Facing);
		// (Called home with no carrier to go home to: away from the enemy.)
		const bool bHomeless = Of.Acting.Strike == EFleetStrike::Recall && !Of.Carrier.IsValid();
		const FVector Place = bHomeless ? Of.Anchor - Toward * 300000.0
			: Of.Acting.Strike == EFleetStrike::Strike && Of.Target.IsValid() ? Goal : Over + Toward * 250000.0 + Up * 60000.0;
		Of.AnchorVelocity = (Place - Of.Anchor).GetClampedToMaxSize(45000.0);
		Of.Anchor += Of.AnchorVelocity * Dt;
		Of.Facing = Toward;
		return;
	}
	const FVector ToGoal = Goal - Of.Anchor;
	const FVector Flat = (ToGoal - Up * FVector::DotProduct(ToGoal, Up));
	const FVector Ahead = Flat.GetSafeNormal(UE_SMALL_NUMBER, Of.Facing);
	const FVector Across = FVector::CrossProduct(Up, Ahead);
	// How near a capital group closes: about two thirds of its main guns' reach.
	double Reach = 9000.0;
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Of.Members)
	{
		if (const ASpaceWarship* Big = Cast<ASpaceWarship>(Each.Get()))
		{
			Reach = FMath::Min(Reach, Big->Kind().MainRangeM);
		}
	}
	const double Stand = Reach * 100.0 * (Of.Acting.Stance == ASpaceRaider::EStance::Aggressive ? 0.5 : Of.Acting.Stance == ASpaceRaider::EStance::Evasive ? 1.1 : 0.75);
	FVector Want = FVector::ZeroVector;
	switch (Of.Acting.Move)
	{
	case EFleetMove::Advance:
		Want = Flat.Size() > Stand ? Ahead * Speed : Flat.Size() < Stand * 0.7 ? -Ahead * Speed * 0.5 : FVector::ZeroVector;
		break;
	case EFleetMove::FallBack:
		Want = -Ahead * Speed;
		break;
	case EFleetMove::Follow:
	{
		const FFleetGroup* Flag = Group(Sides[Of.Side].Flagship);
		FVector Lead = Flag && Flag != &Of ? Flag->Anchor : Of.Anchor;
		if (Flag && Flag->bPlayers && Player.IsValid())
		{
			Lead = Player->GetActorLocation();
		}
		// (Astern of the flagship and to one side, by which group it is.)
		const FVector Place = Lead - Ahead * 400000.0 + Across * ((Of.Id % 2 == 0) ? 300000.0 : -300000.0);
		Want = (Place - Of.Anchor).GetClampedToMaxSize(Speed);
		break;
	}
	case EFleetMove::FlankLeft:
	case EFleetMove::FlankRight:
	{
		// Round the enemy's side: out wide, then in on them from there.
		const double Sign = Of.Acting.Move == EFleetMove::FlankLeft ? -1.0 : 1.0;
		const FVector Place = Goal + Across * Sign * 900000.0 - Ahead * 0.0;
		const FVector To = Place - Of.Anchor;
		Want = To.Size() > Stand ? To.GetSafeNormal() * Speed : FVector::ZeroVector;
		break;
	}
	case EFleetMove::ToPoint:
	{
		const FVector To = Of.Acting.Point - Of.Anchor;
		Want = To.Size() > 20000.0 ? To.GetClampedToMaxSize(Speed) : FVector::ZeroVector;
		break;
	}
	default:
		break;
	}
	Of.AnchorVelocity += (Want - Of.AnchorVelocity).GetClampedToMaxSize(Speed * 0.15 * Dt);
	Of.Anchor += Of.AnchorVelocity * Dt;
	// Facing the enemy, unless drawing off.
	const FVector FaceWay = Of.Acting.Move == EFleetMove::FallBack ? -Ahead : Ahead;
	Of.Facing = FMath::VInterpNormalRotationTo(Of.Facing, FaceWay, Dt, 6.0).GetSafeNormal(UE_SMALL_NUMBER, FaceWay);
}

void FSpaceFleetBattle::Apply(FFleetGroup& Of)
{
	const FVector Right = FVector::CrossProduct(Up, Of.Facing).GetSafeNormal(UE_SMALL_NUMBER, FVector::RightVector);
	// How far apart they keep: big ships by their size, fighters close.
	double Longest = 0.0;
	for (const TWeakObjectPtr<ASpaceRaider>& Each : Of.Members)
	{
		if (const ASpaceWarship* Big = Cast<ASpaceWarship>(Each.Get()))
		{
			Longest = FMath::Max(Longest, Big->LengthM());
		}
	}
	const double Spacing = Of.bSquadron ? 15000.0 : (Longest * 3.0 + 400.0) * 100.0;
	// (With the player leading, her place is the first: the rest fall in round her.)
	const int32 Offset = Of.bPlayers && Of.Leader.bPlayer ? 1 : 0;
	const int32 Count = Alive(Of) + Offset;
	int32 Index = Offset;
	const FFleetGroup* Guard = Group(Of.Acting.GuardGroup);
	AActor* Guarded = nullptr;
	if (Of.bSquadron && Guard && (Of.Acting.Strike == EFleetStrike::Patrol || Of.Acting.Strike == EFleetStrike::Escort))
	{
		Guarded = Guard->bPlayers && Player.IsValid() ? static_cast<AActor*>(Player.Get()) : Guard->Members.Num() > 0 ? Guard->Members[0].Get() : nullptr;
	}
	for (const TWeakObjectPtr<ASpaceRaider>& Craft : Of.Members)
	{
		ASpaceRaider* Each = Craft.Get();
		if (!Each || !Each->IsAlive())
		{
			continue;
		}
		// (The player's own fighters are under orders only in her wing.)
		if (Each->Part() == ESpaceCraftRole::Escort && !Of.bPlayersWing)
		{
			++Index;
			continue;
		}
		ASpaceRaider::FCommand& Do = Each->Command;
		Do.bActive = true;
		Do.Team = Of.Side;
		Do.Group = Of.Id;
		// (Shaken, it will not press in.)
		Do.Stance = Of.IsShaken() && Of.Acting.Stance == ASpaceRaider::EStance::Aggressive ? ASpaceRaider::EStance::Neutral : Of.Acting.Stance;
		Do.StationCm = Of.Anchor + SlotOffset(Of.Acting.Formation, Index, Count, Spacing, Of.Facing, Right);
		Do.StationVelocity = Of.AnchorVelocity;
		Do.FacingCm = Of.Facing;
		Do.Target = Of.Target;
		Do.Guard = Guarded;
		Do.bRecall = Of.bSquadron && Of.Acting.Strike == EFleetStrike::Recall && (Of.Carrier.IsValid() || Of.bPlayersWing);
		Do.bPreferCapitals = Of.bSquadron && Of.Acting.Strike == EFleetStrike::Strike;
		if (Of.Carrier.IsValid())
		{
			Do.HomeCm = Of.Carrier->DeckDoorCm();
		}
		if (Cast<ASpaceWarship>(Each))
		{
			Do.LeashCm = Cast<ASpaceWarship>(Each)->Kind().MainRangeM * 120.0;
		}
		else
		{
			// (The player's wing on her ship ranges as her own fighters always have, out to nine kilometres from her.)
			Do.LeashCm = Of.Acting.Strike == EFleetStrike::Strike ? 5000000.0 : Of.Acting.Strike == EFleetStrike::Escort ? (Of.bPlayersWing && Guarded == Player.Get() ? 900000.0 : 300000.0) : 800000.0;
		}
		++Index;
	}
}

void FSpaceFleetBattle::TickSquadron(FFleetGroup& Of, const double Now)
{
	ASpaceWarship* Deck = Of.Carrier.Get();
	// Home and aboard: off the board, and back in the hangar.
	for (int32 Index = Of.Members.Num() - 1; Index >= 0; --Index)
	{
		ASpaceRaider* Craft = Of.Members[Index].Get();
		if (Craft && Craft->IsHome())
		{
			if (Deck && Deck->IsAlive())
			{
				Deck->TakeAboard();
			}
			Craft->Destroy();
			Of.Members.RemoveAt(Index);
		}
	}
	// Out to make up its numbers, one off the deck every few seconds (unless called home, or the carrier is gone).
	if (Deck && Deck->IsAlive() && Of.Acting.Strike != EFleetStrike::Recall && Of.Members.Num() < Of.Size && Now >= Of.LaunchClock)
	{
		Of.LaunchClock = Now + 2.5 / FMath::Max(Deck->Part(ASpaceWarship::EPart::Hangar), 0.2);
		Dice = Dice * 1664525u + 1013904223u;
		if (ASpaceRaider* Fighter = Deck->LaunchFighter(Of.Id, Dice >> 8))
		{
			Fighter->Callsign = FString::Printf(TEXT("%s %d"), *Of.Name, Of.Members.Num() + 1);
			Fighter->SetGrade(Of.Leader.Skill);
			Of.Members.Add(Fighter);
			if (Of.Members.Num() == 1 && Of.Lost == 0)
			{
				Of.Anchor = Fighter->GetActorLocation();
				Tell(FString::Printf(TEXT("%s is launching from %s"), *Of.Name, *Deck->Title()));
			}
		}
	}
}

void FSpaceFleetBattle::TickBoarding(FFleetGroup& Of)
{
	if (Of.bSquadron || Of.Acting.BoardGroup < 0)
	{
		return;
	}
	const FFleetGroup* Them = Group(Of.Acting.BoardGroup);
	if (!Them)
	{
		return;
	}
	ASpaceShip* Mine = Player.Get();
	// The player's own ship, beaten and helpless: a warship alongside with security to spare puts boarders aboard her,
	// to be fought on foot through her decks.
	if (Them->bPlayers && Mine && PlayerBoardable && BoardPlayer && PlayerBoardable() && Clock - PlayerBoardedAt > 240.0)
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Of.Members)
		{
			ASpaceWarship* From = Cast<ASpaceWarship>(Craft.Get());
			if (!From || !From->IsAlive() || From->SecurityLeft() < 3 || FVector::Dist(From->GetActorLocation(), Mine->GetActorLocation()) > 1000000.0)
			{
				continue;
			}
			const int32 Party = FMath::Clamp(From->SecurityLeft() * 2 / 3, 2, 6);
			From->SendSecurity(Party);
			BoardPlayer(Party, Sides[Of.Side].Faction, From->CaptainSkill);
			PlayerBoardedAt = Clock;
			Tell(FString::Printf(TEXT("%s has put %d boarders aboard your ship"), *From->Title(), Party));
			Of.Ordered.BoardGroup = Of.Acting.BoardGroup = -1;
			return;
		}
	}
	// A disabled ship of theirs near one of ours with security to send: the party goes across in a boat.
	for (const TWeakObjectPtr<ASpaceRaider>& Craft : Them->Members)
	{
		ASpaceWarship* Prize = Cast<ASpaceWarship>(Craft.Get());
		if (!Prize || !Prize->IsDisabled() || Prize->IsBeingBoarded())
		{
			continue;
		}
		// The player's own ship sends hers (her security, by the captain's word) if she is near enough.
		if (Of.bPlayers && Mine && PlayersParty && SendPlayersParty && FVector::Dist(Mine->GetActorLocation(), Prize->GetActorLocation()) < 900000.0 && PlayersParty() >= 2)
		{
			if (SendPlayersParty(Prize, Of.Side))
			{
				Tell(FString::Printf(TEXT("Your boarding party is away in the boat for %s"), *Prize->Title()));
				Of.Ordered.BoardGroup = Of.Acting.BoardGroup = -1;
				return;
			}
		}
		for (const TWeakObjectPtr<ASpaceRaider>& Ours : Of.Members)
		{
			ASpaceWarship* From = Cast<ASpaceWarship>(Ours.Get());
			if (!From || !From->IsAlive() || From->SecurityLeft() < 3 || FVector::Dist(From->GetActorLocation(), Prize->GetActorLocation()) > 800000.0)
			{
				continue;
			}
			// (Only with a chance of winning: a party at least as strong as what will stand against it.)
			const int32 Party = FMath::Max(3, From->SecurityLeft() * 2 / 3);
			const double Odds = Party * (1.0 + 0.25 * From->CaptainSkill) * 1.25 / FMath::Max(Prize->DefenceStrength(), 1.0);
			// (The player's own orders are carried out whatever the odds: it is the fleet captain's call.)
			const bool bPlayersCall = Of.bPlayers || (PlayerPost == EFleetPost::FleetCaptain && Of.Side == PlayerSide && !Of.bDelegated);
			if (Odds < 0.9 && !bPlayersCall)
			{
				continue;
			}
			// Across in a boat, a while for each kilometre (her point defence has that long at it).
			const double Cross = FMath::Clamp(FVector::Dist(From->GetActorLocation(), Prize->GetActorLocation()) / 25000.0, 6.0, 30.0);
			From->SendSecurity(Party);
			if (Prize->Board(Of.Side, Sides[Of.Side].Faction, Party, From->CaptainSkill, From, Cross))
			{
				Tell(FString::Printf(TEXT("%s sends a boat with %d boarders across to %s"), *From->Title(), Party, *Prize->Title()));
				Of.Ordered.BoardGroup = Of.Acting.BoardGroup = -1;
				return;
			}
			From->ReturnSecurity(Party);
		}
	}
}

// --- each group's nerve ----------------------------------------------------------------------------------------------

double FSpaceFleetBattle::StartingNerve(const FFleetGroup& Of)
{
	return 55.0 + 10.0 * Of.Leader.Skill + (Of.bSquadron ? 0.0 : 5.0);
}

const TCHAR* FSpaceFleetBattle::NerveOf(const FFleetGroup& Of)
{
	return Of.bBroken ? TEXT("broken") : !Of.bNerveSet ? TEXT("steady") : Of.Morale < 40.0 ? TEXT("shaken") : Of.Morale < 75.0 ? TEXT("steady") : TEXT("eager");
}

bool FSpaceFleetBattle::Rally(const int32 GroupId, const double Chance)
{
	FFleetGroup* Of = Group(GroupId);
	if (!Of || Of->RallyRest > 0.0 || (!Of->bBroken && Of->Morale >= 50.0))
	{
		return false;
	}
	Of->RallyRest = 45.0;
	if (SpaceFleetPart::Unit(Dice) > Chance)
	{
		Tell(FString::Printf(TEXT("%s will not rally"), *Of->Name));
		return false;
	}
	Of->Morale = FMath::Max(Of->Morale + 30.0, 45.0);
	if (Of->bBroken)
	{
		Of->bBroken = false;
		Of->ArrivesAt = Clock; // (its orders again, at once)
	}
	Tell(FString::Printf(TEXT("%s rallies"), *Of->Name));
	return true;
}

void FSpaceFleetBattle::TickMorale(const double DeltaSeconds)
{
	MoraleClock -= DeltaSeconds;
	if (MoraleClock > 0.0)
	{
		return;
	}
	MoraleClock = 1.0;
	// Each side's flagship lost: every group of it the shakier, the once.
	for (int32 Side = 0; Side < Sides.Num(); ++Side)
	{
		const FFleetGroup* Flag = Group(Sides[Side].Flagship);
		if (!Sides[Side].bFlagLost && Flag && !Flag->bPlayers && Present(*Flag) == 0)
		{
			Sides[Side].bFlagLost = true;
			for (FFleetGroup& Each : Groups)
			{
				Each.Morale -= Each.Side == Side ? 15.0 : -5.0;
			}
			Tell(FString::Printf(TEXT("The %s have lost their flagship"), *Sides[Side].Name));
		}
	}
	for (FFleetGroup& Each : Groups)
	{
		const double Base = StartingNerve(Each);
		Each.QuietFor += 1.0;
		Each.RallyRest = FMath::Max(Each.RallyRest - 1.0, 0.0);
		const int32 Count = Present(Each);
		if (Count == 0 || Each.bPlayers)
		{
			continue; // (the player's own ship is hers to keep in it)
		}
		// Left alone a while, it steadies (the more so near its fleet captain); badly outmatched where it is, it wavers.
		const FFleetGroup* Flag = Group(Sides.IsValidIndex(Each.Side) ? Sides[Each.Side].Flagship : -1);
		const bool bNearFlag = Flag && Flag != &Each && Present(*Flag) > 0 && FVector::Dist(Flag->Anchor, Each.Anchor) < 1500000.0;
		if (Each.QuietFor > 20.0 && Each.Morale < Base)
		{
			Each.Morale = FMath::Min(Base, Each.Morale + (bNearFlag ? 1.2 : 0.6));
		}
		double Mine = 0.0;
		double Theirs = 0.0;
		WeightsAbout(Each.Anchor, Each.Side, Mine, Theirs);
		if (Theirs > Mine * 3.0 && Theirs > 2.0)
		{
			Each.Morale -= 1.5;
		}
		else if (Mine > Theirs * 2.0 && Theirs > 0.0)
		{
			Each.Morale = FMath::Min(Each.Morale + 0.5, 100.0);
		}
		Each.Morale = FMath::Clamp(Each.Morale, 0.0, 100.0);
		// A ship of it beaten and helpless, its nerve gone, with the enemy about her: her captain may strike unbidden.
		const int32 Foe = Each.Side == 0 ? 1 : 0;
		if ((Each.bBroken || Each.Morale < 30.0) && Sides.IsValidIndex(Foe))
		{
			for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
			{
				ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get());
				if (!Big || !Big->IsDisabled() || Big->IsBeingBoarded() || Big->HasStruck())
				{
					continue;
				}
				double Hers = 0.0;
				double Enemy = 0.0;
				WeightsAbout(Big->GetActorLocation(), Each.Side, Hers, Enemy, 2000000.0);
				if (Enemy > 0.0 && SpaceFleetPart::Unit(Dice) < 0.04 * Big->StrikeChance(Each.bBroken ? 0.0 : Each.Morale, Enemy / FMath::Max(Hers, 0.5)))
				{
					Big->StrikeColours(Foe, Sides[Foe].Faction);
					++Struck;
					Tell(FString::Printf(TEXT("%s strikes her colours to the %s"), *Big->Title(), *Sides[Foe].Name));
				}
			}
		}
		// Breaking: out of it, falling back (raiders run for good); its neighbours the shakier for seeing it.
		if (!Each.bBroken && Each.Morale < 20.0)
		{
			Each.bBroken = true;
			Each.BrokenFor = 0.0;
			const bool bRaiders = Each.bAdopted && Sides.IsValidIndex(Each.Side) && Sides[Each.Side].Faction == ESpaceFaction::Kites;
			Tell(FString::Printf(TEXT("%s %s"), *Each.Name, bRaiders ? TEXT("breaks and runs") : TEXT("breaks and falls back")));
			for (FFleetGroup& Other : Groups)
			{
				if (&Other != &Each && Other.Side == Each.Side && FVector::Dist(Other.Anchor, Each.Anchor) < 2000000.0)
				{
					Other.Morale -= 8.0;
				}
			}
			if (bRaiders)
			{
				for (const TWeakObjectPtr<ASpaceRaider>& Craft : Each.Members)
				{
					if (ASpaceRaider* Flier = Craft.Get(); Flier && Flier->IsAlive() && !Flier->IsCapital())
					{
						Flier->BreakOff();
					}
				}
			}
		}
		if (Each.bBroken)
		{
			// Falling back, out of it: whatever it was told.
			Each.BrokenFor += 1.0;
			FFleetOrders Away = Each.Acting;
			Away.Move = EFleetMove::FallBack;
			Away.Stance = ASpaceRaider::EStance::Evasive;
			Away.TargetGroup = -1;
			Away.BoardGroup = -1;
			Away.Strike = Each.bSquadron ? (Each.Carrier.IsValid() ? EFleetStrike::Recall : EFleetStrike::Patrol) : Away.Strike;
			Each.Acting = Away;
			// Of itself, given time out of it and no more losses, it rallies.
			if (Each.BrokenFor > 20.0 && Each.Morale >= 35.0)
			{
				Each.bBroken = false;
				Each.ArrivesAt = Clock;
				Tell(FString::Printf(TEXT("%s has rallied"), *Each.Name));
			}
		}
	}
}

// --- striking colours ------------------------------------------------------------------------------------------------

void FSpaceFleetBattle::WeightsAbout(const FVector& AtCm, const int32 Side, double& OutMine, double& OutTheirs, const double RangeCm) const
{
	OutMine = 0.0;
	OutTheirs = 0.0;
	for (const FFleetGroup& Other : Groups)
	{
		for (const TWeakObjectPtr<ASpaceRaider>& Craft : Other.Members)
		{
			if (!Craft.IsValid() || !Craft->IsAlive() || Craft->HasFled() || FVector::Dist(Craft->GetActorLocation(), AtCm) > RangeCm)
			{
				continue;
			}
			const ASpaceWarship* Big = Cast<ASpaceWarship>(Craft.Get());
			const double Weight = (Craft->IsCapital() ? 6.0 : Craft->Part() == ESpaceCraftRole::Hauler ? 0.3 : 1.0) * (Big && Big->IsDisabled() ? 0.3 : 1.0);
			(Other.Side == Side ? OutMine : OutTheirs) += Weight;
		}
	}
	if (PlayerSide >= 0 && Player.IsValid() && !Player->IsWrecked() && FVector::Dist(Player->GetActorLocation(), AtCm) <= RangeCm)
	{
		const int32 PlayerSize = Player->Class().Size;
		const double PlayerWeight = PlayerSize >= 3 ? 6.0 : PlayerSize == 2 ? 3.0 : 1.5;
		(PlayerSide == Side ? OutMine : OutTheirs) += PlayerWeight;
	}
}

FSpaceFleetBattle::EDemand FSpaceFleetBattle::DemandSurrender(ASpaceRaider* Of, const int32 BySide)
{
	FFleetGroup* Hers = Of && Of->IsAlive() && !Of->HasFled() ? Group(Of->Command.Group) : nullptr;
	ASpaceWarship* Big = Cast<ASpaceWarship>(Of);
	if (!Hers || Hers->Side == BySide || !Sides.IsValidIndex(BySide) || (Big && (Big->HasStruck() || Big->bBoardedOnFoot)))
	{
		return EDemand::NoOne;
	}
	if (const double* At = DemandedAt.Find(Of); At && Clock < *At + 20.0)
	{
		return EDemand::TooSoon;
	}
	DemandedAt.Add(Of, Clock);
	double Mine = 0.0;
	double Theirs = 0.0;
	WeightsAbout(Of->GetActorLocation(), Hers->Side, Mine, Theirs, 2000000.0);
	const double Odds = Theirs / FMath::Max(Mine, 0.5);
	const double Nerve = Hers->bBroken ? 0.0 : FMath::Max(Hers->Morale, 0.0);
	if (Big)
	{
		if (SpaceFleetPart::Unit(Dice) < Big->StrikeChance(Nerve, Odds))
		{
			Big->StrikeColours(BySide, Sides[BySide].Faction);
			++Struck;
			Tell(FString::Printf(TEXT("%s strikes her colours to the %s"), *Big->Title(), *Sides[BySide].Name));
			return EDemand::Struck;
		}
		// (Refusing stiffens them a little.)
		Hers->Morale = FMath::Min(Hers->Morale + 3.0, 100.0);
		if (BySide == PlayerSide)
		{
			Tell(FString::Printf(TEXT("%s refuses to strike"), *Big->Title()));
		}
		return EDemand::Refused;
	}
	// A fighter: gives the fight up and runs, if its group's nerve is low and it is hurt (or its group broken).
	const double Chance = FMath::Clamp((1.0 - Nerve / 60.0) * 0.6 + (1.0 - Of->HullShare()) * 0.5 + FMath::Clamp((Odds - 1.0) * 0.1, 0.0, 0.2) - 0.15, 0.0, 0.9);
	if (SpaceFleetPart::Unit(Dice) < Chance)
	{
		Of->BreakOff();
		Tell(FString::Printf(TEXT("A fighter of %s gives up the fight and runs"), *Hers->Name));
		return EDemand::Ran;
	}
	return EDemand::Refused;
}
