#include "SpaceFactions.h"
#include "SpaceStreetStories.h"
#include "SpaceFlightMemory.h"

#include "Dom/JsonObject.h"
#include "Dom/JsonValue.h"

namespace
{
	constexpr int32 Factions = static_cast<int32>(ESpaceFaction::Count);

	constexpr int32 NamedCount = static_cast<int32>(ESpaceFaction::FirstGenerated);
	const FSpaceFactionInfo Infos[NamedCount] = {
		{TEXT("Arden Concord"), TEXT("Concord"), TEXT("The system's government and its navy. Law, patrols, and bounties on raiders."), FLinearColor(0.35f, 0.62f, 1.f),
			{TEXT("Rating"), TEXT("Petty Officer"), TEXT("Lieutenant"), TEXT("Commander"), TEXT("Captain"), TEXT("Commodore")},
			{TEXT("Auxiliary"), TEXT("Ensign"), TEXT("Lieutenant"), TEXT("Commander"), TEXT("Captain")}, TEXT("Station Commander"), TEXT("star")},
		{TEXT("Meridian Combine"), TEXT("Combine"), TEXT("The company that built the capital and owns most of what moves. Pays well; forgets nothing."), FLinearColor(1.f, 0.78f, 0.25f),
			{TEXT("Associate"), TEXT("Supervisor"), TEXT("Manager"), TEXT("Senior Manager"), TEXT("Director"), TEXT("Executive")},
			{TEXT("Contractor"), TEXT("Agent"), TEXT("Senior Agent"), TEXT("Partner"), TEXT("Director")}, TEXT("Executive"), TEXT("hex")},
		{TEXT("Fallow Freeholders"), TEXT("Freeholders"), TEXT("Settlers of the open country, who hold their land in common and owe nobody."), FLinearColor(0.45f, 0.85f, 0.42f),
			{TEXT("Hand"), TEXT("Holder"), TEXT("Steward"), TEXT("Reeve"), TEXT("Elder"), TEXT("Speaker")},
			{TEXT("Friend"), TEXT("Holder"), TEXT("Steward"), TEXT("Reeve"), TEXT("Elder")}, TEXT("Speaker"), TEXT("leaf")},
		{TEXT("Ringers' Guild"), TEXT("Guild"), TEXT("The miners and refiners of Brannoch's rings. Hard to impress and loyal once they are."), FLinearColor(0.95f, 0.5f, 0.28f),
			{TEXT("Apprentice"), TEXT("Cutter"), TEXT("Rigger"), TEXT("Foreman"), TEXT("Master"), TEXT("Guildmaster")},
			{TEXT("Journeyman"), TEXT("Cutter"), TEXT("Foreman"), TEXT("Master"), TEXT("Warden")}, TEXT("Guildmaster"), TEXT("ring")},
		{TEXT("Red Kites"), TEXT("Kites"), TEXT("Raiders. They take what the lanes carry and answer to whoever is strongest."), FLinearColor(1.f, 0.25f, 0.2f),
			{TEXT("Runner"), TEXT("Blade"), TEXT("Reaver"), TEXT("Wing Leader"), TEXT("Captain"), TEXT("Chief")},
			{TEXT("Runner"), TEXT("Blade"), TEXT("Reaver"), TEXT("Wing Leader"), TEXT("Captain")}, TEXT("Chief"), TEXT("kite")},
		{TEXT("the Commonwealth"), TEXT("Commonwealth"), TEXT("The galactic government: it rules the core directly and the member worlds through their own governments, for tribute and levies."), FLinearColor(0.85f, 0.88f, 0.98f),
			{TEXT("Clerk"), TEXT("Officer"), TEXT("Lieutenant"), TEXT("Commander"), TEXT("Admiral"), TEXT("Governor")},
			{TEXT("Auxiliary"), TEXT("Officer"), TEXT("Commander"), TEXT("Captain"), TEXT("Legate")}, TEXT("Governor"), TEXT("star")},
	};

	// The generated powers: their words, kept where the info can point at them for as long as the game runs.
	struct FMade
	{
		bool bSet = false;
		FString Name, Short, What, Emblem, Leader;
		FSpaceFactionInfo Info;
	};
	FMade FactionMade[Factions];

	// How each stands with each: friends above 0, enemies below. (Symmetric.)
	const int32 Ties[5][5] = {
		//            Concord Combine Freeh. Guild Kites
		/* Concord */ {100, 30, 20, 10, -90},
		/* Combine */ {30, 100, -35, -30, -70},
		/* Freeh.  */ {20, -35, 100, 40, -50},
		/* Guild   */ {10, -30, 40, 100, -20},
		/* Kites   */ {-90, -70, -50, -20, 100},
	};
	const double StartStanding[5] = {0.0, 0.0, 15.0, 0.0, -45.0};
	const int32 MeritWanted[] = {0, 0, 30, 90, 200, 400}; // to hold rank 1..5
	const int32 Stipends[] = {0, 40, 90, 160, 260, 400};

	const TCHAR* FactionGiven[] = {TEXT("Ada"), TEXT("Bao"), TEXT("Cyrus"), TEXT("Dalia"), TEXT("Emeka"), TEXT("Freya"), TEXT("Goran"), TEXT("Hana"), TEXT("Idris"), TEXT("Jun"),
		TEXT("Kirra"), TEXT("Lucan"), TEXT("Mirela"), TEXT("Nadim"), TEXT("Oriel"), TEXT("Petra"), TEXT("Quill"), TEXT("Rana"), TEXT("Soren"), TEXT("Tamsin"), TEXT("Ugo"),
		TEXT("Vesna"), TEXT("Wim"), TEXT("Xan"), TEXT("Yara"), TEXT("Zeno"), TEXT("Agnes"), TEXT("Bram"), TEXT("Cali"), TEXT("Dano"), TEXT("Eamon"), TEXT("Juno"), TEXT("Kwame"),
		TEXT("Len"), TEXT("Mara"), TEXT("Noor"), TEXT("Odell"), TEXT("Suri"), TEXT("Tobias"), TEXT("Ines")};
	const TCHAR* FactionFamily[] = {TEXT("Ashby"), TEXT("Brandt"), TEXT("Calloway"), TEXT("Drost"), TEXT("Eze"), TEXT("Farrow"), TEXT("Grieve"), TEXT("Holm"), TEXT("Imre"),
		TEXT("Jarrah"), TEXT("Kell"), TEXT("Lund"), TEXT("Marrow"), TEXT("Nakata"), TEXT("Okonjo"), TEXT("Pryce"), TEXT("Quist"), TEXT("Reyes"), TEXT("Sorrel"), TEXT("Tolliver"),
		TEXT("Usher"), TEXT("Voss"), TEXT("Winterbourne"), TEXT("Xu"), TEXT("Yeo"), TEXT("Zamora"), TEXT("Abeni"), TEXT("Brask"), TEXT("Dekker"), TEXT("Ferreira"), TEXT("Halvard"),
		TEXT("Linde"), TEXT("Osei"), TEXT("Rowe"), TEXT("Verran"), TEXT("Arroyo"), TEXT("Banner"), TEXT("Finch"), TEXT("Hartog"), TEXT("Okafor")};

	/** A name nobody in the list has yet: the wanted one, or the next family's. Two people of one name read as one person in two places. */
	template<typename TPeople>
	FString UnusedName(const TPeople& Folk, const uint32 First, const uint32 Last)
	{
		FString Name;
		for (uint32 I = 0; I < UE_ARRAY_COUNT(FactionFamily); ++I)
		{
			Name = FString::Printf(TEXT("%s %s"), FactionGiven[First % UE_ARRAY_COUNT(FactionGiven)], FactionFamily[(Last % UE_ARRAY_COUNT(FactionFamily) + I) % UE_ARRAY_COUNT(FactionFamily)]);
			bool bTaken = false;
			for (const auto& Each : Folk) { bTaken |= Each.Name == Name; }
			if (!bTaken) { break; }
		}
		return Name;
	}

	struct FRoleInfo
	{
		const TCHAR* Role;
		const TCHAR* Model;
		int32 Rank;
		const TCHAR* Boss; // the role they answer to at their place
	};
	const FRoleInfo Roles[] = {
		{TEXT("dock_master"), TEXT("dock_master"), 4, TEXT("leader")},
		{TEXT("trader"), TEXT("trader"), 2, TEXT("dock_master")},
		{TEXT("mechanic"), TEXT("mechanic"), 2, TEXT("dock_master")},
		{TEXT("bartender"), TEXT("bartender"), 1, TEXT("dock_master")},
		{TEXT("guard"), TEXT("dock_master"), 2, TEXT("dock_master")},
		{TEXT("farmer"), TEXT("trader"), 1, TEXT("trader")},
		{TEXT("worker"), TEXT("mechanic"), 0, TEXT("mechanic")},
		{TEXT("traveller"), TEXT("traveller"), 0, TEXT("")},
		{TEXT("raider"), TEXT("mechanic"), 1, TEXT("leader")},
		{TEXT("leader"), TEXT("dock_master"), 5, TEXT("")},
	};

	const FRoleInfo& RoleInfo(const FString& Role)
	{
		for (const FRoleInfo& Each : Roles)
		{
			if (Role == Each.Role)
			{
				return Each;
			}
		}
		return Roles[7];
	}

	int64 SpotKey(const int32 Place, const int32 Spot)
	{
		return (static_cast<int64>(Place) << 32) | static_cast<uint32>(Spot);
	}
}

void FSpaceFactions::Register(const ESpaceFaction Slot, const FString& Name, const FString& Short, const FString& What, const FLinearColor& Colour, const FString& Emblem,
	const FString& Leader)
{
	const int32 Index = static_cast<int32>(Slot);
	if (Index < NamedCount || Index >= Factions)
	{
		return;
	}
	FMade& Each = FactionMade[Index];
	Each.bSet = true;
	Each.Name = Name;
	Each.Short = Short;
	Each.What = What;
	Each.Emblem = Emblem;
	Each.Leader = Leader;
	FSpaceFactionInfo& Info = Each.Info;
	Info.Name = *Each.Name;
	Info.Short = *Each.Short;
	Info.What = *Each.What;
	Info.Colour = Colour;
	static const TCHAR* Ranks[6] = {TEXT("Hand"), TEXT("Agent"), TEXT("Officer"), TEXT("Senior Officer"), TEXT("Director"), TEXT("Head")};
	static const TCHAR* Titles[5] = {TEXT("Associate"), TEXT("Agent"), TEXT("Officer"), TEXT("Senior Officer"), TEXT("Director")};
	for (int32 Rank = 0; Rank < 6; ++Rank)
	{
		Info.Ranks[Rank] = Ranks[Rank];
	}
	for (int32 Rank = 0; Rank < 5; ++Rank)
	{
		Info.Titles[Rank] = Titles[Rank];
	}
	Info.Leader = *Each.Leader;
	Info.Emblem = *Each.Emblem;
}

bool FSpaceFactions::Exists(const ESpaceFaction Which)
{
	const int32 Index = static_cast<int32>(Which);
	return Index < NamedCount || (Index < Factions && FactionMade[Index].bSet);
}

const FSpaceFactionInfo& FSpaceFactions::Info(const ESpaceFaction Which)
{
	if (static_cast<int32>(Which) >= NamedCount && static_cast<int32>(Which) < Factions && FactionMade[static_cast<int32>(Which)].bSet)
	{
		return FactionMade[static_cast<int32>(Which)].Info;
	}
	static const FSpaceFactionInfo Nobody = {TEXT("Independent"), TEXT("Independent"), TEXT("Answers to nobody."), FLinearColor(0.7f, 0.75f, 0.8f),
		{TEXT("Citizen"), TEXT("Citizen"), TEXT("Citizen"), TEXT("Citizen"), TEXT("Citizen"), TEXT("Citizen")}, {TEXT(""), TEXT(""), TEXT(""), TEXT(""), TEXT("")}, TEXT(""), TEXT("dot")};
	return static_cast<int32>(Which) < NamedCount ? Infos[static_cast<int32>(Which)] : Nobody;
}

const TCHAR* FSpaceFactions::StandingName(const ESpaceStanding Tier)
{
	static const TCHAR* Names[] = {TEXT("Hated"), TEXT("Hostile"), TEXT("Wary"), TEXT("Neutral"), TEXT("Liked"), TEXT("Trusted"), TEXT("Honoured")};
	return Names[static_cast<int32>(Tier)];
}

ESpaceStanding FSpaceFactions::TierOf(const int32 Standing)
{
	return Standing <= -60 ? ESpaceStanding::Hated : Standing <= -30 ? ESpaceStanding::Hostile : Standing <= -10 ? ESpaceStanding::Wary : Standing < 15 ? ESpaceStanding::Neutral
		: Standing < 40 ? ESpaceStanding::Liked : Standing < 70 ? ESpaceStanding::Trusted : ESpaceStanding::Honoured;
}

void FSpaceFactions::Build(const uint32 Seed)
{
	Dice = Seed | 1u;
	for (int32 Index = 0; Index < Factions; ++Index)
	{
		Standings[Index] = Index < 5 ? StartStanding[Index] : 0.0;
		for (int32 Other = 0; Other < Factions; ++Other)
		{
			// (The galaxy's other powers are set against each other by the world as it is made; the Commonwealth thinks
			// well of its member the Concord, and poorly of raiders.)
			Relations[Index][Other] = Index < 5 && Other < 5 ? Ties[Index][Other] : Index == Other ? 100.0 : 0.0;
			Since[Index][Other] = 0.0;
			Truces[Index][Other] = 0.0;
			// The Kites are at war with everyone. (The rest begin at peace; what they make of it is up to them.)
			Wars[Index][Other] = Index != Other && (Index == static_cast<int32>(ESpaceFaction::Kites) || Other == static_cast<int32>(ESpaceFaction::Kites));
		}
	}
	CancelLetter();
	Folk.Reset();
	BySpot.Reset();
	Moving.Reset();
	Events.Reset();
	Joined = ESpaceFaction::None;
	PlayerRank = 0;
	MeritPoints = 0;
	EventClock = 40.0;
	News.Reset();
	Work.Reset();
	WorkIds = 0;
	PayOwed = 0;
}

void FSpaceFactions::Tick(const double DeltaSeconds)
{
	// Grudges cool, slowly, unless they have gone too deep.
	CoolClock += DeltaSeconds;
	if (CoolClock >= 120.0)
	{
		CoolClock -= 120.0;
		for (int32 Index = 0; Index < Factions; ++Index)
		{
			if (Standings[Index] < 0.0 && Standings[Index] > -60.0 && Index != static_cast<int32>(ESpaceFaction::Kites))
			{
				Standings[Index] = FMath::Min(Standings[Index] + 0.25, 0.0);
			}
		}
	}
	// The factions' own business: patrols, convoys, raids on them, and fights between those at odds.
	EventClock -= DeltaSeconds;
	if (EventClock <= 0.0 && Haunts.Num() > 0)
	{
		EventClock = 110.0 + (Roll() % 120);
		FSpaceEvent Event;
		Event.Place = Haunts[Roll() % Haunts.Num()];
		const uint32 Kind = Roll() % 10;
		static const ESpaceFaction Carriers[] = {ESpaceFaction::Combine, ESpaceFaction::Freeholders, ESpaceFaction::Guild};
		if (Kind < 3)
		{
			Event.Kind = FSpaceEvent::EKind::Patrol;
			Event.A = ESpaceFaction::Concord;
			Event.Ships = 2;
		}
		else if (Kind < 6)
		{
			Event.Kind = FSpaceEvent::EKind::Convoy;
			Event.A = Carriers[Roll() % 3];
			Event.Ships = 2;
		}
		else if (Kind < 8)
		{
			Event.Kind = FSpaceEvent::EKind::Raid;
			Event.A = ESpaceFaction::Kites;
			Event.B = Carriers[Roll() % 3];
			Event.Ships = 2 + Roll() % 2;
		}
		else
		{
			Event.Kind = FSpaceEvent::EKind::Skirmish;
			Event.A = ESpaceFaction::Concord;
			Event.B = ESpaceFaction::Kites;
			Event.Ships = 2 + Roll() % 2;
		}
		Events.Add(Event);
		// Every hold settles toward where it would rest if nobody meddled, with the luck of the season on top; and
		// a raid on an owner's haulers is felt wherever that owner is hanging on.
		for (int32 Index = 0; Index < Holds.Num(); ++Index)
		{
			const double Rest = (62.0 - Holds[Index].Grip) * 0.05 + (static_cast<int32>(Roll() % 5) - 2) * 0.8;
			const double Raided = Event.Kind == FSpaceEvent::EKind::Raid && Event.B == Owner(Holds[Index].Place) ? -1.5 : 0.0;
			// (Left alone, luck by itself never loses anyone a place.)
			Holds[Index].Grip = FMath::Clamp(Holds[Index].Grip + Rest + Raided, 18.0, 100.0);
		}
	}
}

// --- standing ---------------------------------------------------------------------------------

int32 FSpaceFactions::Standing(const ESpaceFaction Which) const
{
	return Which < ESpaceFaction::Count ? FMath::RoundToInt32(Standings[static_cast<int32>(Which)]) : 0;
}

void FSpaceFactions::Adjust(const ESpaceFaction Which, const double Delta, const FString& Why)
{
	if (Which >= ESpaceFaction::Count || FMath::IsNearlyZero(Delta))
	{
		return;
	}
	const int32 Index = static_cast<int32>(Which);
	const ESpaceStanding Before = Tier(Which);
	Standings[Index] = FMath::Clamp(Standings[Index] + Delta, -100.0, 100.0);
	// Felt by the rest as they stand with this one: its friends follow a little, its enemies go the other way.
	for (int32 Other = 0; Other < Factions; ++Other)
	{
		if (Other != Index)
		{
			Standings[Other] = FMath::Clamp(Standings[Other] + Delta * Relations[Index][Other] / 100.0 * 0.4, -100.0, 100.0);
		}
	}
	const ESpaceStanding After = Tier(Which);
	if (After != Before)
	{
		Tell(FString::Printf(TEXT("%s: YOU ARE NOW %s%s"), *FString(Info(Which).Short).ToUpper(), *FString(StandingName(After)).ToUpper(), Why.IsEmpty() ? TEXT("") : *(TEXT("  (") + Why + TEXT(")"))));
	}
	// Work done for the faction one belongs to is merit, and merit is rank.
	if (Which == Joined && Delta > 0.0)
	{
		MeritPoints += FMath::Max(FMath::RoundToInt32(Delta * 2.0), 1);
		while (PlayerRank < 5 && MeritPoints >= MeritWanted[PlayerRank + 1]
			&& (PlayerRank + 1 < 3 || Tier(Which) >= ESpaceStanding::Trusted) && (PlayerRank + 1 < 5 || Tier(Which) >= ESpaceStanding::Honoured))
		{
			++PlayerRank;
			Tell(FString::Printf(TEXT("PROMOTED: %s OF THE %s"), *Title().ToUpper(), *FString(Info(Which).Name).ToUpper()));
		}
	}
}

int32 FSpaceFactions::Between(const ESpaceFaction A, const ESpaceFaction B) const
{
	return A < ESpaceFaction::Count && B < ESpaceFaction::Count ? FMath::RoundToInt32(Relations[static_cast<int32>(A)][static_cast<int32>(B)]) : 0;
}

void FSpaceFactions::Sour(const ESpaceFaction A, const ESpaceFaction B, const double Delta)
{
	if (A >= ESpaceFaction::Count || B >= ESpaceFaction::Count || A == B)
	{
		return;
	}
	const int32 I = static_cast<int32>(A);
	const int32 J = static_cast<int32>(B);
	Relations[I][J] = Relations[J][I] = FMath::Clamp(Relations[I][J] + Delta, -100.0, 100.0);
}

bool FSpaceFactions::AtWar(const ESpaceFaction A, const ESpaceFaction B) const
{
	return A < ESpaceFaction::Count && B < ESpaceFaction::Count && A != B && Wars[static_cast<int32>(A)][static_cast<int32>(B)];
}

double FSpaceFactions::WarSince(const ESpaceFaction A, const ESpaceFaction B) const
{
	return A < ESpaceFaction::Count && B < ESpaceFaction::Count ? Since[static_cast<int32>(A)][static_cast<int32>(B)] : 0.0;
}

double FSpaceFactions::TruceUntil(const ESpaceFaction A, const ESpaceFaction B) const
{
	return A < ESpaceFaction::Count && B < ESpaceFaction::Count ? Truces[static_cast<int32>(A)][static_cast<int32>(B)] : 0.0;
}

void FSpaceFactions::DeclareWar(const ESpaceFaction A, const ESpaceFaction B, const double Now)
{
	if (A >= ESpaceFaction::Count || B >= ESpaceFaction::Count || A == B || AtWar(A, B))
	{
		return;
	}
	const int32 I = static_cast<int32>(A);
	const int32 J = static_cast<int32>(B);
	Wars[I][J] = Wars[J][I] = true;
	Since[I][J] = Since[J][I] = Now;
	Truces[I][J] = Truces[J][I] = 0.0;
	Relations[I][J] = Relations[J][I] = FMath::Min(Relations[I][J], -40.0);
}

void FSpaceFactions::MakePeace(const ESpaceFaction A, const ESpaceFaction B, const double Now, const double TruceSeconds)
{
	if (A >= ESpaceFaction::Count || B >= ESpaceFaction::Count || A == B || !AtWar(A, B))
	{
		return;
	}
	const int32 I = static_cast<int32>(A);
	const int32 J = static_cast<int32>(B);
	Wars[I][J] = Wars[J][I] = false;
	Since[I][J] = Since[J][I] = Now;
	Truces[I][J] = Truces[J][I] = Now + TruceSeconds;
	Relations[I][J] = Relations[J][I] = FMath::Max(Relations[I][J], -20.0);
}

ESpaceFaction FSpaceFactions::Owner(const int32 Place) const
{
	const ESpaceFaction* Found = Owners.Find(Place);
	return Found ? *Found : ESpaceFaction::None;
}

void FSpaceFactions::SetOwner(const int32 Place, const ESpaceFaction Which)
{
	Owners.Add(Place, Which);
}

bool FSpaceFactions::AttacksOnSight(const ESpaceFaction Which) const
{
	if (Which >= ESpaceFaction::Count)
	{
		return false;
	}
	// A power at war with the realm the pilot is sworn to treats her as the enemy she is.
	if (Member() < ESpaceFaction::Count && Member() != Which && AtWar(Member(), Which))
	{
		return true;
	}
	// Raiders need less reason than anyone else.
	return Which == ESpaceFaction::Kites ? Tier(Which) <= ESpaceStanding::Hostile : Tier(Which) <= ESpaceStanding::Hated;
}

double FSpaceFactions::BuyFactor(const ESpaceFaction Which) const
{
	static const double ByTier[] = {1.5, 1.35, 1.15, 1.0, 0.95, 0.9, 0.85};
	if (Which >= ESpaceFaction::Count)
	{
		return 1.0;
	}
	return ByTier[static_cast<int32>(Tier(Which))] - (Which == Joined ? 0.02 * PlayerRank : 0.0);
}

double FSpaceFactions::SellFactor(const ESpaceFaction Which) const
{
	static const double ByTier[] = {0.6, 0.7, 0.9, 1.0, 1.03, 1.06, 1.1};
	if (Which >= ESpaceFaction::Count)
	{
		return 1.0;
	}
	return ByTier[static_cast<int32>(Tier(Which))] + (Which == Joined ? 0.01 * PlayerRank : 0.0);
}

int32 FSpaceFactions::GradeSold(const ESpaceFaction Which) const
{
	if (Which >= ESpaceFaction::Count)
	{
		return 2;
	}
	const ESpaceStanding Now = Tier(Which);
	const int32 Grade = Now >= ESpaceStanding::Trusted ? 3 : Now >= ESpaceStanding::Liked ? 2 : 1;
	return FMath::Min(3, Grade + (Which == Joined && PlayerRank >= 2 ? 1 : 0));
}

// --- membership -------------------------------------------------------------------------------

FString FSpaceFactions::Title() const
{
	return Joined < ESpaceFaction::Count && PlayerRank >= 1 ? FString(Info(Joined).Titles[PlayerRank - 1]) : FString();
}

int32 FSpaceFactions::MeritForNext() const
{
	return Joined < ESpaceFaction::Count && PlayerRank < 5 ? MeritWanted[PlayerRank + 1] : 0;
}

FString FSpaceFactions::CannotJoin(const ESpaceFaction Which) const
{
	if (Which >= ESpaceFaction::Count)
	{
		return TEXT("there is nothing to join");
	}
	if (Joined == Which)
	{
		return TEXT("you are one of them already");
	}
	if (Joined < ESpaceFaction::Count)
	{
		return FString::Printf(TEXT("you are sworn to the %s: leave them first"), Info(Joined).Name);
	}
	if (Tier(Which) < ESpaceStanding::Liked)
	{
		return TEXT("they do not know you well enough yet: be Liked or better");
	}
	return FString();
}

bool FSpaceFactions::Join(const ESpaceFaction Which)
{
	if (!CannotJoin(Which).IsEmpty())
	{
		return false;
	}
	Joined = Which;
	PlayerRank = 1;
	MeritPoints = 0;
	// Those at odds with them take note.
	for (int32 Other = 0; Other < Factions; ++Other)
	{
		if (AtOdds(Which, static_cast<ESpaceFaction>(Other)))
		{
			Standings[Other] = FMath::Clamp(Standings[Other] - 10.0, -100.0, 100.0);
		}
	}
	Tell(FString::Printf(TEXT("YOU HAVE JOINED THE %s AS %s"), *FString(Info(Which).Name).ToUpper(), *Title().ToUpper()));
	return true;
}

void FSpaceFactions::Leave()
{
	if (Joined < ESpaceFaction::Count)
	{
		const ESpaceFaction Was = Joined;
		Joined = ESpaceFaction::None;
		PlayerRank = 0;
		MeritPoints = 0;
		Adjust(Was, -20.0, TEXT("you walked out"));
	}
}

int32 FSpaceFactions::Stipend() const
{
	return Stipends[Rank()];
}

// --- places that can change hands -------------------------------------------------------------

void FSpaceFactions::Contest(const int32 Place, const ESpaceFaction Rival)
{
	if (Hold(Place) || Rival >= ESpaceFaction::Count)
	{
		return;
	}
	FSpaceHold& Held = Holds.AddDefaulted_GetRef();
	Held.Place = Place;
	Held.Rival = Rival;
	Held.Grip = 66.0;
}

const FSpaceHold* FSpaceFactions::Hold(const int32 Place) const
{
	return Holds.FindByPredicate([Place](const FSpaceHold& Each) { return Each.Place == Place; });
}

const TCHAR* FSpaceFactions::GripName(const double Grip)
{
	return Grip >= 62.0 ? TEXT("firm") : Grip >= 40.0 ? TEXT("uneasy") : Grip >= 22.0 ? TEXT("shaky") : TEXT("failing");
}

void FSpaceFactions::Press(const int32 Place, const double Delta)
{
	FSpaceHold* Held = Holds.FindByPredicate([Place](const FSpaceHold& Each) { return Each.Place == Place; });
	if (!Held || FMath::IsNearlyZero(Delta))
	{
		return;
	}
	const FString Before = GripName(Held->Grip);
	Held->Grip = FMath::Clamp(Held->Grip + Delta, 0.0, 100.0);
	if (Held->Grip <= 10.0)
	{
		ChangeHands(*Held);
	}
	else if (Before != GripName(Held->Grip))
	{
		Shifted.AddUnique(Place); // (the game says so, in words)
	}
}

void FSpaceFactions::PressFor(const ESpaceFaction Which, const double Delta)
{
	// (By index: a place may change hands in the doing.)
	for (int32 Index = 0; Index < Holds.Num(); ++Index)
	{
		const int32 Place = Holds[Index].Place;
		if (Owner(Place) == Which)
		{
			Press(Place, Delta);
		}
		else if (Holds[Index].Rival == Which)
		{
			Press(Place, -Delta);
		}
	}
}

void FSpaceFactions::TakeOver(const int32 Place, const ESpaceFaction New)
{
	if (New >= ESpaceFaction::Count || Owner(Place) == New)
	{
		return;
	}
	// Whoever loses a place goes on wanting it back: from now on it is contested by them, if it was not before.
	FSpaceHold* Held = Holds.FindByPredicate([Place](const FSpaceHold& Each) { return Each.Place == Place; });
	if (!Held)
	{
		FSpaceHold Fresh;
		Fresh.Place = Place;
		Holds.Add(Fresh);
		Held = &Holds.Last();
	}
	Held->Rival = New;
	ChangeHands(*Held);
}

void FSpaceFactions::ChangeHands(FSpaceHold& Held)
{
	const ESpaceFaction Old = Owner(Held.Place);
	const ESpaceFaction New = Held.Rival;
	Owners.Add(Held.Place, New);
	Held.Rival = Old;
	Held.Grip = 55.0;
	++Held.Changes;
	// Those who worked the place for its old owners work it for the new, as people do. Whoever ran it and
	// whoever guarded it are sent packing, and the new owners' own people stand in their places.
	for (FSpacePerson& Who : Folk)
	{
		if (Who.Place != Held.Place || Who.Spot < 0 || Who.Faction != Old)
		{
			continue;
		}
		Who.Faction = New;
		if (Who.bLeader || Who.Role == TEXT("guard"))
		{
			uint32 Mix = (Who.Seed + 977u * static_cast<uint32>(Held.Changes)) * 2654435761u + 0x7F4A7C15u;
			const auto Next = [&Mix]() { Mix ^= Mix << 13; Mix ^= Mix >> 17; Mix ^= Mix << 5; return Mix; };
			const uint32 First = Next(), Last = Next();
			Who.Name = UnusedName(Folk, First, Last);
			Who.Temper = static_cast<ESpaceTemper>(Next() % 5);
			Who.Regard = 0;
			Who.Visits = 0;
			Who.LastFavourDay = INDEX_NONE;
			Who.LastFlightDay = INDEX_NONE;
			Who.HighestFlightM = 0;
			Who.FlightPrint.Reset();
			Who.CallDay = INDEX_NONE;
			Who.CallSeed = 0;
			Who.bCallUpper = false;
			Who.CallWork.Reset();
			Who.CallPort.Reset();
			Who.StoryAnswer = INDEX_NONE;
			Who.StreetDay = Who.StreetResult = INDEX_NONE;
			Who.Questions = {};
			if (Who.Id == LetterFromId || Who.Id == LetterToId) { CancelLetter(); }
			Who.bAlive = true;
			Who.Pack = FSpaceInventory();
			Who.Pack.Title = Who.Name;
			Who.Pack.CapacityKg = 40.0;
			Stock(Who);
		}
	}
	// Work in hand that was about the place as it was is off.
	for (int32 Index = Work.Num() - 1; Index >= 0; --Index)
	{
		if (Work[Index].Place == Held.Place && !Work[Index].bTaken)
		{
			Work.RemoveAt(Index);
		}
	}
	Changed.AddUnique(Held.Place);
}

TArray<int32> FSpaceFactions::TakeChanges()
{
	TArray<int32> Out = MoveTemp(Changed);
	Changed.Reset();
	return Out;
}

TArray<int32> FSpaceFactions::TakeShifts()
{
	TArray<int32> Out = MoveTemp(Shifted);
	Shifted.Reset();
	return Out;
}

// --- people -----------------------------------------------------------------------------------

FSpacePerson& FSpaceFactions::Staff(const int32 Place, const int32 Spot, const FString& Role, const uint32 Seed)
{
	if (const int32* Found = BySpot.Find(SpotKey(Place, Spot)))
	{
		return Folk[*Found];
	}
	const int32 Mover = Moving.IndexOfByPredicate([&](const int32 Id)
	{
		return Folk[Id].Place == Place && (Folk[Id].Role == Role || (Folk[Id].Role == TEXT("leader") && Role == TEXT("traveller")));
	});
	if (Mover != INDEX_NONE)
	{
		FSpacePerson& Who = Folk[Moving[Mover]];
		Moving.RemoveAt(Mover);
		Who.Spot = Spot;
		BySpot.Add(SpotKey(Place, Spot), Who.Id);
		return Who;
	}
	const ESpaceFaction Owns = Owner(Place);
	FString Part = Role;
	// One of those hanging about a place is the one who runs it.
	if (Role == TEXT("traveller") && Owns < ESpaceFaction::Count && !Leader(Place))
	{
		Part = TEXT("leader");
	}
	const FRoleInfo& Info = RoleInfo(Part);
	FSpacePerson* Who = new FSpacePerson();
	Folk.Add(Who);
	Who->Id = Folk.Num() - 1;
	Who->Seed = Seed;
	Who->Role = Part;
	Who->Place = Place;
	Who->Spot = Spot;
	Who->Model = Info.Model;
	uint32 Mix = Seed * 2654435761u + 0x9E3779B9u;
	const auto Next = [&Mix]() { Mix ^= Mix << 13; Mix ^= Mix >> 17; Mix ^= Mix << 5; return Mix; };
	const uint32 First = Next(), Last = Next();
	Who->Name = UnusedName(Folk, First, Last);
	Who->Temper = static_cast<ESpaceTemper>(Next() % 5);
	Who->Regard = static_cast<int32>(Next() % 9) - 4;
	if (Part == TEXT("traveller"))
	{
		// Passing through: they may belong to anyone but the raiders, or to nobody.
		const uint32 From = Next() % 6;
		Who->Faction = From < 4 ? static_cast<ESpaceFaction>(From) : ESpaceFaction::None;
		Who->Rank = static_cast<int32>(Next() % 3);
	}
	else
	{
		Who->Faction = Owns;
		Who->Rank = Info.Rank;
		Who->bLeader = Part == TEXT("leader");
		// The first of the watch is its sergeant.
		if (Part == TEXT("guard"))
		{
			bool bFirst = true;
			for (const FSpacePerson& Each : Folk)
			{
				bFirst = bFirst && (&Each == Who || Each.Place != Place || Each.Role != TEXT("guard"));
			}
			Who->Rank = bFirst ? 3 : Who->Rank;
		}
	}
	Who->Pack.Title = Who->Name;
	Who->Pack.CapacityKg = 40.0;
	Stock(*Who);
	BySpot.Add(SpotKey(Place, Spot), Who->Id);
	return *Who;
}

void FSpaceFactions::Rehouse(const int32 Place)
{
	for (FSpacePerson& Who : Folk)
	{
		if (Who.Place != Place || Who.Spot < 0) { continue; }
		BySpot.Remove(SpotKey(Place, Who.Spot));
		Who.Spot = INDEX_NONE;
		Moving.Add(Who.Id);
	}
	UE_LOG(LogTemp, Display, TEXT("[factions] place %d was built anew: %d people look for their spot"), Place, Moving.Num());
}

FSpacePerson& FSpaceFactions::Stranger(const ESpaceFaction Faction, const int32 Rank, const FString& Role, const FString& Model, const uint32 Seed)
{
	FSpacePerson* Who = new FSpacePerson();
	Folk.Add(Who);
	Who->Id = Folk.Num() - 1;
	Who->Seed = Seed;
	Who->Role = Role;
	Who->Faction = Faction;
	Who->Rank = Rank;
	Who->Model = Model;
	uint32 Mix = Seed * 2654435761u + 0x51ED270Bu;
	const auto Next = [&Mix]() { Mix ^= Mix << 13; Mix ^= Mix >> 17; Mix ^= Mix << 5; return Mix; };
	const uint32 First = Next(), Last = Next();
	Who->Name = UnusedName(Folk, First, Last);
	Who->Temper = static_cast<ESpaceTemper>(Next() % 5);
	Who->Pack.Title = Who->Name;
	Who->Pack.CapacityKg = 40.0;
	Stock(*Who);
	return *Who;
}

void FSpaceFactions::Stock(FSpacePerson& Who)
{
	// What someone of their trade would have on them.
	FSpaceInventory& Pack = Who.Pack;
	uint32 Mix = Who.Seed * 747796405u + 2891336453u;
	const auto Next = [&Mix]() { Mix ^= Mix << 13; Mix ^= Mix >> 17; Mix ^= Mix << 5; return Mix; };
	Pack.Credits = 20 + Next() % 180 + Who.Rank * (60 + Next() % 120);
	Pack.Add(TEXT("ration"), 1 + Next() % 2);
	const FString& Role = Who.Role;
	if (Role == TEXT("guard"))
	{
		Pack.Add(TEXT("rifle"), 1, 0.6f + (Next() % 40) * 0.01f);
		Pack.Add(TEXT("vest"), 1, 0.7f + (Next() % 30) * 0.01f);
		Pack.Add(TEXT("charge_pack"), 2 + Next() % 3);
		Pack.Add(TEXT("stim"), Next() % 2);
	}
	else if (Role == TEXT("raider"))
	{
		Pack.Add(Who.Rank >= 3 ? TEXT("rifle_2") : TEXT("rifle"), 1, 0.35f + (Next() % 50) * 0.01f);
		Pack.Add(TEXT("pistol"), Next() % 2, 0.5f);
		Pack.Add(TEXT("charge_pack"), 1 + Next() % 4);
		Pack.Add(TEXT("insignia"), 1);
		Pack.Add(TEXT("stim"), Next() % 3);
		Pack.Add(TEXT("salvage"), Next() % 2);
		if (Who.Rank >= 3)
		{
			Pack.Add(TEXT("vest"), 1, 0.6f);
			Pack.Add(TEXT("data_core"), 1);
		}
		Pack.Credits += Next() % 250;
	}
	else if (Role == TEXT("mechanic") || Role == TEXT("worker"))
	{
		Pack.Add(TEXT("multitool"), 1, 0.5f + (Next() % 50) * 0.01f);
		Pack.Add(TEXT("spares"), 2 + Next() % 6);
		Pack.Add(TEXT("splice"), Next() % 3);
	}
	else if (Role == TEXT("trader") || Role == TEXT("farmer"))
	{
		Pack.Add(TEXT("shard"), Next() % 2);
		Pack.Add(TEXT("scanner"), Next() % 3 == 0 ? 1 : 0, 0.8f);
		Pack.Credits += 150 + Next() % 400;
	}
	else if (Role == TEXT("bartender"))
	{
		Pack.Add(TEXT("stim"), 2 + Next() % 4);
		Pack.Add(TEXT("ration"), 3);
	}
	else if (Role == TEXT("dock_master") || Role == TEXT("leader"))
	{
		Pack.Add(TEXT("pistol"), 1, 0.9f);
		Pack.Add(TEXT("data_core"), Role == TEXT("leader") ? 1 : 0);
		Pack.Add(TEXT("jacket"), 1, 0.9f);
	}
	else if (Role == TEXT("gunner") || Role == TEXT("security"))
	{
		Pack.Add(Role == TEXT("security") ? TEXT("rifle") : TEXT("pistol"), 1, 0.85f);
		Pack.Add(TEXT("charge_pack"), 4);
		if (Role == TEXT("security"))
		{
			Pack.Add(TEXT("vest"), 1, 0.9f);
			Pack.Add(TEXT("medkit"), 1);
		}
	}
	else if (Role == TEXT("engineer"))
	{
		Pack.Add(TEXT("multitool"), 1, 0.9f);
		Pack.Add(TEXT("spares"), 6);
		Pack.Add(TEXT("splice"), 3);
	}
	else if (Role == TEXT("pilot") || Role == TEXT("navigator") || Role == TEXT("quartermaster"))
	{
		Pack.Add(TEXT("pistol"), 1, 0.8f);
		Pack.Add(TEXT("jacket"), 1, 0.8f);
	}
	else
	{
		Pack.Add(TEXT("stim"), Next() % 2);
		Pack.Add(TEXT("shard"), Next() % 5 == 0 ? 1 : 0);
	}
}

FSpacePerson* FSpaceFactions::Person(const int32 Id)
{
	return Folk.IsValidIndex(Id) ? &Folk[Id] : nullptr;
}

const FSpacePerson* FSpaceFactions::Person(const int32 Id) const
{
	return Folk.IsValidIndex(Id) ? &Folk[Id] : nullptr;
}

FSpacePerson* FSpaceFactions::Named(const FString& Name)
{
	for (FSpacePerson& Each : Folk)
	{
		if (Each.bKeep && Each.Name == Name)
		{
			return &Each;
		}
	}
	return nullptr;
}

const FSpacePerson* FSpaceFactions::Leader(const int32 Place) const
{
	// Whoever leads there now: the latest of them living, or failing that the last who did.
	const FSpacePerson* Found = nullptr;
	for (const FSpacePerson& Each : Folk)
	{
		if (Each.Place == Place && Each.bLeader && (Each.bAlive || !Found || !Found->bAlive))
		{
			Found = &Each;
		}
	}
	return Found;
}

const FSpacePerson* FSpaceFactions::Boss(const FSpacePerson& Who) const
{
	if (Who.Place < 0 || Who.bLeader || Who.Role == TEXT("traveller"))
	{
		return nullptr;
	}
	// The watch answers to its sergeant; everyone else to whoever their trade answers to.
	if (Who.Role == TEXT("guard") && Who.Rank < 3)
	{
		for (const FSpacePerson& Each : Folk)
		{
			if (Each.Place == Who.Place && Each.Role == TEXT("guard") && Each.Rank >= 3 && Each.bAlive)
			{
				return &Each;
			}
		}
	}
	FString Above = RoleInfo(Who.Role).Boss;
	while (!Above.IsEmpty())
	{
		for (const FSpacePerson& Each : Folk)
		{
			if (Each.Place == Who.Place && Each.Role == Above && Each.bAlive && &Each != &Who)
			{
				return &Each;
			}
		}
		// Nobody in that post (or they are dead): the next one up.
		Above = RoleInfo(Above).Boss;
	}
	return nullptr;
}

TArray<const FSpacePerson*> FSpaceFactions::Superiors(const int32 Id) const
{
	TArray<const FSpacePerson*> Out;
	const FSpacePerson* Who = Person(Id);
	while (Who && Out.Num() < 6)
	{
		Who = Boss(*Who);
		if (Who)
		{
			Out.Add(Who);
		}
	}
	return Out;
}

FString FSpaceFactions::RankName(const FSpacePerson& Who) const
{
	if (Who.bLeader)
	{
		return Info(Who.Faction).Leader;
	}
	return Info(Who.Faction).Ranks[FMath::Clamp(Who.Rank, 0, 5)];
}

int32 FSpaceFactions::Attitude(const FSpacePerson& Who) const
{
	return FMath::Clamp(Standing(Who.Faction) + Who.Regard, -100, 100);
}

FString FSpaceFactions::Greeting(const FSpacePerson& Who, const int32 Turn) const
{
	const ESpaceStanding Feels = AttitudeTier(Who);
	const TCHAR* Theirs = Info(Who.Faction).Short;
	const bool bOurs = Who.Faction == Joined && Joined < ESpaceFaction::Count;
	const int32 Pick = (Turn + static_cast<int32>(Who.Seed % 3)) % 3;
	switch (Feels)
	{
	case ESpaceStanding::Hated:
	case ESpaceStanding::Hostile:
		return Pick == 0 ? FString(TEXT("You have nerve, showing your face here.")) : Pick == 1 ? FString(TEXT("I have nothing for you. Move on."))
			: FString::Printf(TEXT("The %s remembers what you did."), Theirs);
	case ESpaceStanding::Wary:
		return Pick == 0 ? FString(TEXT("State your business and keep it short.")) : Pick == 1 ? FString(TEXT("I will deal with you. I do not have to like it."))
			: FString(TEXT("People talk about you. Not kindly."));
	case ESpaceStanding::Liked:
		if (bOurs)
		{
			return FString::Printf(TEXT("%s. Good to have you aboard."), *Title());
		}
		return Pick == 0 ? FString(TEXT("Good to see you again.")) : Pick == 1 ? FString::Printf(TEXT("Word is you have been doing right by the %s."), Theirs) : FString();
	case ESpaceStanding::Trusted:
	case ESpaceStanding::Honoured:
		if (bOurs)
		{
			return Who.Rank < Rank() + 1 ? FString::Printf(TEXT("%s. What do you need?"), *Title()) : FString::Printf(TEXT("%s. You do us credit."), *Title());
		}
		return Pick == 0 ? FString(TEXT("Anything you need, you ask me first.")) : Pick == 1 ? FString::Printf(TEXT("The %s speaks well of you."), Info(Who.Faction).Leader)
			: FString(TEXT("Your name opens doors here. Use it."));
	default:
		return FString(); // nothing in particular: they talk about their own work
	}
}

const FSpacePerson* FSpaceFactions::LetterSender() const
{
	const FSpacePerson* Sender = Person(LetterFromId);
	return Sender && Sender->bAlive && !Sender->bPrisoner ? Sender : nullptr;
}

const FSpacePerson* FSpaceFactions::LetterRecipient() const
{
	const FSpacePerson* Recipient = Person(LetterToId);
	return Recipient && Recipient->bAlive && !Recipient->bPrisoner && LetterSender() ? Recipient : nullptr;
}

void FSpaceFactions::CancelLetter()
{
	LetterFromId = LetterToId = INDEX_NONE;
}

bool FSpaceFactions::BeginLetter(const int32 SenderId, const int32 RecipientId, const int32 Day)
{
	const FSpacePerson* From = Person(SenderId);
	const FSpacePerson* To = Person(RecipientId);
	if (!From || !To || From == To || LetterRecipient() || Day < 0 || From->LastFavourDay >= Day
		|| !From->bAlive || !To->bAlive || From->bPrisoner || To->bPrisoner
		|| From->Spot < 0 || To->Spot < 0 || From->Place < 0 || From->Place != To->Place
		|| AttitudeTier(*From) < ESpaceStanding::Wary || AttitudeTier(*To) < ESpaceStanding::Wary)
	{
		return false;
	}
	LetterFromId = SenderId;
	LetterToId = RecipientId;
	return true;
}

bool FSpaceFactions::DeliverLetter(const int32 RecipientId, const int32 Day)
{
	FSpacePerson* Sender = Person(LetterFromId);
	if (!Sender || RecipientId != LetterToId || !LetterRecipient() || Day < 0 || Sender->LastFavourDay >= Day)
	{
		return false;
	}
	Sender->LastFavourDay = Day;
	Regard(LetterFromId, 5);
	Regard(LetterToId, 2);
	CancelLetter();
	return true;
}

bool FSpaceFactions::ShareStory(const int32 Id, const int32 Answer)
{
	FSpacePerson* Who = Person(Id);
	if (!Who || !Who->bAlive || Who->bPrisoner || Answer < 0 || Answer > 1
		|| Who->StoryAnswer != INDEX_NONE || AttitudeTier(*Who) < ESpaceStanding::Wary)
	{
		return false;
	}
	Who->StoryAnswer = Answer;
	Regard(Id, 3);
	return true;
}

bool FSpaceFactions::JoinDebate(const int32 Chosen, const int32 Heard, const int32 Topic,
	const int32 Vote, const int32 Day)
{
	if (Topic < 0 || Topic >= SpaceStreet::TopicCount || Vote < 0 || Vote > 1 || Day < 0) { return false; }
	FSpacePerson* Backed = Person(Chosen);
	FSpacePerson* Other = Person(Heard);
	const auto Eligible = [Day](const FSpacePerson* P)
	{
		return P && P->bAlive && !P->bPrisoner && P->StreetDay != Day;
	};
	// Some streamed patrons have no permanent entry. Remember the
	// answer for either named participant without inventing a new ID.
	if ((!Backed && !Other) || Backed == Other || (Backed && !Eligible(Backed)) ||
		(Other && !Eligible(Other))) { return false; }
	for (FSpacePerson* P : {Backed, Other})
	{
		if (!P) { continue; }
		P->StreetDay = Day;
		P->StreetResult = Topic*2 + Vote;
	}
	if (Backed) { Regard(Chosen, 2); }
	return true;
}

void FSpaceFactions::Regard(const int32 Id, const int32 Delta)
{
	if (FSpacePerson* Who = Person(Id))
	{
		Who->Regard = FMath::Clamp(Who->Regard + Delta, -50, 50);
	}
}

void FSpaceFactions::Killed(const int32 Id, const bool bSeen)
{
	FSpacePerson* Who = Person(Id);
	if (!Who || !Who->bAlive)
	{
		return;
	}
	Who->bAlive = false;
	// (One of a place's own: its owners hold it the less firmly for the loss. Reckoned last, since a place that
	// changes hands over it has its people changed with it.)
	const double Loss = Who->Spot >= 0 && Who->Faction == Owner(Who->Place) ? (Who->bLeader ? -22.0 : Who->Role == TEXT("guard") ? -6.0 : -3.0) : 0.0;
	const int32 LostAt = Who->Place;
	if (Who->Faction < ESpaceFaction::Count)
	{
		const double Weight = (5.0 + 4.0 * Who->Rank + (Who->bLeader ? 15.0 : 0.0)) * (bSeen ? 1.0 : 0.3);
		Adjust(Who->Faction, -Weight, FString::Printf(TEXT("%s killed"), *Who->Name));
	}
	// Somebody may have wanted them dead.
	for (int32 Index = Work.Num() - 1; Index >= 0; --Index)
	{
		const FSpaceCommission& Each = Work[Index];
		if (Each.bTaken && Each.Kind == FSpaceCommission::EKind::Mark && Who->bLeader && Who->Faction == Each.Against && Who->Place == Each.Place)
		{
			Finish(Index);
		}
	}
	Press(LostAt, Loss);
}

void FSpaceFactions::Attacked(const ESpaceFaction Which)
{
	Adjust(Which, -3.0, TEXT("you fired on them"));
}

TArray<FSpaceEvent> FSpaceFactions::TakeEvents()
{
	TArray<FSpaceEvent> Out = MoveTemp(Events);
	Events.Reset();
	return Out;
}

FString FSpaceFactions::TakeNews()
{
	FString Out = MoveTemp(News);
	News.Reset();
	return Out;
}

void FSpaceFactions::Report(const FString& Line, const double Now, const int32 Place, const bool bPlayers)
{
	if (Line.IsEmpty() || (Talk.Num() > 0 && Talk.Last().Line == Line))
	{
		return;
	}
	FSpaceNews& Item = Talk.AddDefaulted_GetRef();
	Item.At = Now;
	Item.Line = Line;
	Item.Place = Place;
	Item.bPlayers = bPlayers;
	if (Talk.Num() > 14)
	{
		Talk.RemoveAt(0);
	}
}

uint32 FSpaceFactions::Roll()
{
	Dice ^= Dice << 13;
	Dice ^= Dice >> 17;
	Dice ^= Dice << 5;
	return Dice;
}

void FSpaceFactions::Tell(const FString& Words)
{
	News = News.IsEmpty() ? Words : News + TEXT("  ·  ") + Words;
}

// --- work for the factions --------------------------------------------------------------------

namespace
{
	/** A kind of work a faction gives. {n} {item} {place} {who} {against} are filled in when it is offered. */
	struct FWorkPlan
	{
		ESpaceFaction For;
		FSpaceCommission::EKind Kind;
		ESpaceFaction Other;      // Strike and Mark: against whom. Dispatch and Procure: whose place it concerns
		const TCHAR* Item;        // Dispatch: what is carried. Procure: what is wanted ("" for a trade good by the tonne)
		int32 Low, High;          // how many
		int32 Pay;                // each, for a Strike or a Procure; the lot, for the others
		double Standing;
		ESpaceStanding Wants;
		const TCHAR* Title;
		const TCHAR* Brief;
	};

	using EWork = FSpaceCommission::EKind;
	using EFac = ESpaceFaction;
	using EStand = ESpaceStanding;

	const FWorkPlan Plans[] = {
		{EFac::Concord, EWork::Strike, EFac::Kites, TEXT(""), 2, 4, 420, 6.0, EStand::Neutral, TEXT("Sweep the lanes"),
			TEXT("{who} wants {n} Red Kite raiders burned out of the approaches. Any of them, anywhere; the gun cameras will vouch for you.")},
		{EFac::Concord, EWork::Procure, EFac::Concord, TEXT("insignia"), 3, 6, 260, 5.0, EStand::Neutral, TEXT("Proof of work"),
			TEXT("The navy pays for Red Kite insignia, cut from the jackets of raiders who no longer need them. {n} of them, brought to {place}.")},
		{EFac::Concord, EWork::Mark, EFac::Kites, TEXT(""), 1, 1, 2400, 10.0, EStand::Liked, TEXT("A warrant, dead or dead"),
			TEXT("{who} leads the Red Kites at {place}, and has been sentenced in their absence. Carry the sentence out.")},
		{EFac::Concord, EWork::Dispatch, EFac::Combine, TEXT("dispatch"), 1, 1, 700, 4.0, EStand::Liked, TEXT("Sealed orders"),
			TEXT("A sealed dispatch for {who} at {place}, to be put in their own hand and nobody else's. Do not ask what is in it.")},
		{EFac::Concord, EWork::Dispatch, EFac::Freeholders, TEXT("dispatch"), 1, 1, 550, 4.0, EStand::Neutral, TEXT("A summons"),
			TEXT("{who} at {place} has ignored three messages. Put this one in their hand so that they cannot say it never came.")},

		{EFac::Combine, EWork::Dispatch, EFac::Guild, TEXT("dispatch"), 1, 1, 800, 4.0, EStand::Neutral, TEXT("A sealed ledger"),
			TEXT("Figures for {who} at {place}, who will know what they mean. The Combine would rather they did not go by wire.")},
		{EFac::Combine, EWork::Procure, EFac::Combine, TEXT(""), 3, 6, 0, 5.0, EStand::Neutral, TEXT("A gap in the warehouse"),
			TEXT("{place} is short of {item} and a contract falls due. {n} tonnes of it, from wherever you can find them, at well over the market.")},
		{EFac::Combine, EWork::Strike, EFac::Kites, TEXT(""), 2, 3, 520, 5.0, EStand::Neutral, TEXT("Insure the convoys"),
			TEXT("Every hauler the Red Kites take is a claim paid. {n} of their raiders destroyed would move the actuaries to gratitude.")},
		{EFac::Combine, EWork::Strike, EFac::Freeholders, TEXT(""), 1, 2, 1900, 8.0, EStand::Trusted, TEXT("A competitor's misfortune"),
			TEXT("The Freeholders have begun shipping their own grain. Should {n} of their haulers meet with accidents, {who} would not ask how.")},
		{EFac::Combine, EWork::Procure, EFac::Combine, TEXT("data_core"), 1, 2, 1500, 6.0, EStand::Liked, TEXT("Other people's records"),
			TEXT("Data cores turn up in wrecks and in raiders' strongboxes. {who} pays for {n}, and does not ask whose they were.")},

		{EFac::Freeholders, EWork::Procure, EFac::Freeholders, TEXT("spares"), 5, 9, 150, 5.0, EStand::Neutral, TEXT("The pumps at {place}"),
			TEXT("The well pumps are failing one by one and the Combine's price for parts is a joke. {n} spare parts would see the season out.")},
		{EFac::Freeholders, EWork::Procure, EFac::Freeholders, TEXT("medkit"), 2, 4, 260, 6.0, EStand::Neutral, TEXT("Fever season"),
			TEXT("{who} asks for {n} medical kits, brought to {place}. They cannot pay what they are worth, and will not forget who brought them.")},
		{EFac::Freeholders, EWork::Mark, EFac::Kites, TEXT(""), 1, 1, 1600, 12.0, EStand::Neutral, TEXT("For the Hollis farm"),
			TEXT("{who} led the raid that burned the Hollis place. The holders have put together what they can. They want it finished.")},
		{EFac::Freeholders, EWork::Dispatch, EFac::Concord, TEXT("dispatch"), 1, 1, 450, 5.0, EStand::Neutral, TEXT("A petition"),
			TEXT("Four hundred signatures asking for a patrol that comes when it is called. Put it in the hand of {who} at {place}.")},
		{EFac::Freeholders, EWork::Strike, EFac::Kites, TEXT(""), 1, 3, 380, 6.0, EStand::Neutral, TEXT("Keep them off the fields"),
			TEXT("Raiders have been coming in low over the farms. {n} of them shot down and the rest may think again.")},

		{EFac::Guild, EWork::Procure, EFac::Guild, TEXT("splice"), 4, 8, 190, 5.0, EStand::Neutral, TEXT("Line burn"),
			TEXT("The refinery eats conduit. {n} conduit splices, brought to {place}, and the Guild remembers who kept the cutters running.")},
		{EFac::Guild, EWork::Strike, EFac::Kites, TEXT(""), 2, 4, 450, 6.0, EStand::Neutral, TEXT("Claim jumpers"),
			TEXT("Red Kites have been working the tailings and shooting at tugs. {who} wants {n} of them gone.")},
		{EFac::Guild, EWork::Dispatch, EFac::Freeholders, TEXT("dispatch"), 1, 1, 600, 4.0, EStand::Neutral, TEXT("Assay results"),
			TEXT("A survey of the ground under {place}, for {who}. The Combine would pay to see it first, which is why it goes by hand.")},
		{EFac::Guild, EWork::Procure, EFac::Guild, TEXT("shard"), 2, 5, 520, 6.0, EStand::Liked, TEXT("Seed crystal"),
			TEXT("The growers need raw lumenite, as it comes out of the rock. {n} shards, brought to {place}.")},
		{EFac::Guild, EWork::Dispatch, EFac::Combine, TEXT("dispatch"), 1, 1, 900, 5.0, EStand::Liked, TEXT("Notice of terms"),
			TEXT("The Guild's new price for ore, for {who} at {place}. They will not like it. See that it is in their hand.")},

		{EFac::Kites, EWork::Strike, EFac::Combine, TEXT(""), 1, 2, 1300, 9.0, EStand::Neutral, TEXT("Fat convoys"),
			TEXT("The Combine's haulers run heavy this month. {n} of them opened up, and what spills is yours besides.")},
		{EFac::Kites, EWork::Strike, EFac::Concord, TEXT(""), 1, 2, 1700, 11.0, EStand::Liked, TEXT("A patrol too many"),
			TEXT("{n} Concord ships, anywhere. Let them learn what the lanes cost.")},
		{EFac::Kites, EWork::Procure, EFac::Kites, TEXT("charge_pack"), 6, 10, 90, 6.0, EStand::Neutral, TEXT("Powder and shot"),
			TEXT("{n} charge packs, left with the Kites at {place}. No names.")},
	};
}

void FSpaceFactions::OfferWork(const TFunctionRef<FString(int32)> PlaceName)
{
	const auto PlaceOf = [this](const ESpaceFaction Whose)
	{
		int32 Found = -1;
		for (const TPair<int32, ESpaceFaction>& Each : Owners)
		{
			Found = Each.Value == Whose && (Found < 0 || Each.Key < Found) ? Each.Key : Found;
		}
		return Found;
	};
	for (int32 Index = 0; Index < Factions; ++Index)
	{
		const ESpaceFaction For = static_cast<ESpaceFaction>(Index);
		int32 Have = 0;
		for (const FSpaceCommission& Each : Work)
		{
			Have += Each.For == For ? 1 : 0;
		}
		for (int32 Try = 0; Try < 24 && Have < 3; ++Try)
		{
			const FWorkPlan& Plan = Plans[Roll() % UE_ARRAY_COUNT(Plans)];
			if (Plan.For != For)
			{
				continue;
			}
			FSpaceCommission New;
			New.For = For;
			New.Kind = Plan.Kind;
			New.Wants = Plan.Wants;
			New.Standing = Plan.Standing;
			New.Count = Plan.Low + static_cast<int32>(Roll() % (Plan.High - Plan.Low + 1));
			const FSpacePerson* Who = nullptr;
			if (Plan.Kind == EWork::Strike)
			{
				New.Against = Plan.Other;
				New.Pay = Plan.Pay * New.Count;
				Who = Leader(PlaceOf(For));
			}
			else if (Plan.Kind == EWork::Mark)
			{
				New.Against = Plan.Other;
				New.Place = PlaceOf(Plan.Other);
				New.Pay = Plan.Pay;
				Who = Leader(New.Place);
				if (!Who || !Who->bAlive)
				{
					continue; // nobody leads them just now
				}
			}
			else
			{
				New.Place = PlaceOf(Plan.Other);
				Who = Leader(Plan.Kind == EWork::Dispatch ? New.Place : PlaceOf(For));
				New.Item = FCString::Strlen(Plan.Item) > 0 ? SpaceItems::Find(Plan.Item) : SpaceItems::OfGood(static_cast<int32>(Roll() % 10));
				if (Plan.Kind == EWork::Dispatch)
				{
					New.Count = 1;
					New.Pay = Plan.Pay;
					if (!Who || !Who->bAlive)
					{
						continue; // nobody there to take it
					}
				}
				else
				{
					// (A trade good by the tonne is paid at well over what it fetches.)
					New.Pay = (Plan.Pay > 0 ? Plan.Pay : SpaceItems::Type(New.Item).Price * 8 / 5) * New.Count;
				}
			}
			if (New.Place < 0 && Plan.Kind != EWork::Strike)
			{
				continue;
			}
			// No two alike on the books at once.
			bool bAlike = false;
			for (const FSpaceCommission& Each : Work)
			{
				bAlike |= Each.For == New.For && Each.Kind == New.Kind && Each.Against == New.Against && Each.Place == New.Place && (Each.Item == New.Item || New.Kind == EWork::Dispatch);
			}
			if (bAlike)
			{
				continue;
			}
			const auto Fill = [&](FString Words)
			{
				Words.ReplaceInline(TEXT("{n}"), *FString::FromInt(New.Count));
				Words.ReplaceInline(TEXT("{item}"), New.Item >= 0 ? *SpaceItems::Type(New.Item).Name.ToLower() : TEXT(""));
				Words.ReplaceInline(TEXT("{place}"), New.Place >= 0 ? *PlaceName(New.Place) : TEXT(""));
				Words.ReplaceInline(TEXT("{who}"), Who ? *Who->Name : *FString::Printf(TEXT("The %s"), Info(For).Leader));
				Words.ReplaceInline(TEXT("{against}"), New.Against < ESpaceFaction::Count ? Info(New.Against).Name : TEXT(""));
				return Words;
			};
			New.Title = Fill(Plan.Title);
			New.Brief = Fill(Plan.Brief);
			New.Id = ++WorkIds;
			Work.Add(New);
			++Have;
		}
	}
}

const FSpaceCommission* FSpaceFactions::Commission(const int32 Id) const
{
	return Work.FindByPredicate([Id](const FSpaceCommission& Each) { return Each.Id == Id; });
}

FString FSpaceFactions::CannotTake(const FSpaceCommission& Each) const
{
	if (Each.bTaken)
	{
		return TEXT("you have it in hand already");
	}
	if (Tier(Each.For) < Each.Wants)
	{
		return FString::Printf(TEXT("this is for those they hold %s or better"), StandingName(Each.Wants));
	}
	if (Joined != ESpaceFaction::None && Each.Against == Joined)
	{
		return TEXT("it is against your own");
	}
	int32 InHand = 0;
	for (const FSpaceCommission& Other : Work)
	{
		InHand += Other.bTaken ? 1 : 0;
	}
	return InHand >= 5 ? FString(TEXT("you have as much work in hand as anyone will trust you with")) : FString();
}

bool FSpaceFactions::TakeWork(const int32 Id, FSpaceInventory& Pack)
{
	FSpaceCommission* Each = Work.FindByPredicate([Id](const FSpaceCommission& Other) { return Other.Id == Id; });
	if (!Each || !CannotTake(*Each).IsEmpty())
	{
		return false;
	}
	if (Each->Kind == FSpaceCommission::EKind::Dispatch && Pack.Add(Each->Item, 1) < 1)
	{
		return false; // no room to carry it
	}
	Each->bTaken = true;
	Each->Done = 0;
	Tell(FString::Printf(TEXT("%s: COMMISSION TAKEN: %s"), *FString(Info(Each->For).Short).ToUpper(), *Each->Title.ToUpper()));
	return true;
}

void FSpaceFactions::DropWork(const int32 Id, FSpaceInventory& Pack)
{
	const int32 Index = Work.IndexOfByPredicate([Id](const FSpaceCommission& Other) { return Other.Id == Id; });
	if (Index == INDEX_NONE || !Work[Index].bTaken)
	{
		return;
	}
	const FSpaceCommission Gone = Work[Index];
	Work.RemoveAt(Index);
	if (Gone.Kind == FSpaceCommission::EKind::Dispatch)
	{
		Pack.Remove(Gone.Item, 1);
	}
	Adjust(Gone.For, -4.0, FString::Printf(TEXT("\"%s\" given up"), *Gone.Title));
}

void FSpaceFactions::Finish(const int32 Index)
{
	if (!Work.IsValidIndex(Index))
	{
		return;
	}
	const FSpaceCommission Done = Work[Index];
	Work.RemoveAt(Index);
	PayOwed += Done.Pay;
	Tell(FString::Printf(TEXT("%s: \"%s\" DONE: +%d cr"), *FString(Info(Done.For).Short).ToUpper(), *Done.Title.ToUpper(), Done.Pay));
	Adjust(Done.For, Done.Standing, FString::Printf(TEXT("\"%s\" done"), *Done.Title));
	// Work done for a faction helps it hold what it has, and take what it is after.
	PressFor(Done.For, Done.Kind == FSpaceCommission::EKind::Mark ? 12.0 : 7.0);
}

void FSpaceFactions::ShipDown(const ESpaceFaction Whose)
{
	for (int32 Index = Work.Num() - 1; Index >= 0; --Index)
	{
		FSpaceCommission& Each = Work[Index];
		if (Each.bTaken && Each.Kind == FSpaceCommission::EKind::Strike && Each.Against == Whose)
		{
			if (++Each.Done >= Each.Count)
			{
				Finish(Index);
			}
			else
			{
				Tell(FString::Printf(TEXT("\"%s\": %d OF %d"), *Each.Title.ToUpper(), Each.Done, Each.Count));
			}
		}
	}
}

const FSpaceCommission* FSpaceFactions::DispatchFor(const int32 PersonId) const
{
	const FSpacePerson* Who = Person(PersonId);
	if (!Who || !Who->bAlive || !Who->bLeader)
	{
		return nullptr;
	}
	return Work.FindByPredicate([Who](const FSpaceCommission& Each) { return Each.bTaken && Each.Kind == FSpaceCommission::EKind::Dispatch && Each.Place == Who->Place; });
}

bool FSpaceFactions::HandOver(const int32 PersonId, FSpaceInventory& Pack)
{
	const FSpaceCommission* Wanted = DispatchFor(PersonId);
	if (!Wanted || Pack.Remove(Wanted->Item, 1) < 1)
	{
		return false;
	}
	// (Whoever it was for thinks a little better of the one who brought it.)
	Regard(PersonId, 4);
	Finish(static_cast<int32>(Wanted - Work.GetData()));
	return true;
}

int32 FSpaceFactions::Deliver(const int32 Id, FSpaceInventory& Pack, FSpaceInventory& Hold)
{
	const int32 Index = Work.IndexOfByPredicate([Id](const FSpaceCommission& Other) { return Other.Id == Id; });
	if (Index == INDEX_NONE || !Work[Index].bTaken || Work[Index].Kind != FSpaceCommission::EKind::Procure)
	{
		return 0;
	}
	FSpaceCommission& Each = Work[Index];
	int32 Handed = Pack.Remove(Each.Item, Each.Count - Each.Done);
	Handed += Hold.Remove(Each.Item, Each.Count - Each.Done - Handed);
	Each.Done += Handed;
	if (Each.Done >= Each.Count)
	{
		Finish(Index);
	}
	return Handed;
}

int32 FSpaceFactions::TakePay()
{
	const int32 Out = PayOwed;
	PayOwed = 0;
	return Out;
}

// --- keeping ----------------------------------------------------------------------------------

TSharedRef<FJsonObject> FSpaceFactions::Save() const
{
	const TSharedRef<FJsonObject> Out = MakeShared<FJsonObject>();
	TArray<TSharedPtr<FJsonValue>> Levels;
	for (const double Level : Standings)
	{
		Levels.Add(MakeShared<FJsonValueNumber>(Level));
	}
	Out->SetArrayField(TEXT("standing"), Levels);
	// How the factions stand with one another, who is at war, and the truces in force.
	TArray<TSharedPtr<FJsonValue>> Ties2;
	for (int32 I = 0; I < Factions; ++I)
	{
		for (int32 J = 0; J < Factions; ++J)
		{
			const TSharedRef<FJsonObject> Pair = MakeShared<FJsonObject>();
			Pair->SetNumberField(TEXT("tie"), Relations[I][J]);
			Pair->SetBoolField(TEXT("war"), Wars[I][J]);
			Pair->SetNumberField(TEXT("since"), Since[I][J]);
			Pair->SetNumberField(TEXT("truce"), Truces[I][J]);
			Ties2.Add(MakeShared<FJsonValueObject>(Pair));
		}
	}
	Out->SetArrayField(TEXT("diplomacy"), Ties2);
	Out->SetNumberField(TEXT("joined"), static_cast<int32>(Joined));
	Out->SetNumberField(TEXT("rank"), PlayerRank);
	Out->SetNumberField(TEXT("merit"), MeritPoints);
	TArray<TSharedPtr<FJsonValue>> People;
	for (const FSpacePerson& Who : Folk)
	{
		const bool bMoving = Moving.Contains(Who.Id);
		if (Who.Spot < 0 && !Who.bKeep && !bMoving)
		{
			continue; // someone met in passing
		}
		const TSharedRef<FJsonObject> Each = MakeShared<FJsonObject>();
		Each->SetStringField(TEXT("name"), Who.Name);
		Each->SetNumberField(TEXT("faction"), static_cast<int32>(Who.Faction));
		Each->SetNumberField(TEXT("rank"), Who.Rank);
		Each->SetStringField(TEXT("role"), Who.Role);
		Each->SetNumberField(TEXT("place"), Who.Place);
		Each->SetNumberField(TEXT("spot"), Who.Spot);
		if (bMoving) { Each->SetBoolField(TEXT("moving"), true); }
		Each->SetStringField(TEXT("model"), Who.Model);
		Each->SetNumberField(TEXT("seed"), Who.Seed);
		Each->SetNumberField(TEXT("temper"), static_cast<int32>(Who.Temper));
		Each->SetNumberField(TEXT("regard"), Who.Regard);
		Each->SetNumberField(TEXT("visits"), Who.Visits);
		if (Who.StoryAnswer != INDEX_NONE) { Each->SetNumberField(TEXT("story_answer"), Who.StoryAnswer); }
		if (Who.Questions.Valid())
		{
			const auto& Memory = Who.Questions;
			Each->SetNumberField(TEXT("question_day"), Memory.Day);
			Each->SetNumberField(TEXT("question_topic"), Memory.Topic);
			Each->SetNumberField(TEXT("question_games"), Memory.Played);
			Each->SetNumberField(TEXT("question_wins"), Memory.Wins);
			Each->SetBoolField(TEXT("question_recalled"), Memory.Told);
		}
		if (Who.StreetDay >= 0)
		{
			Each->SetNumberField(TEXT("neighbour_day"), Who.StreetDay);
			Each->SetNumberField(TEXT("neighbour_result"), Who.StreetResult);
		}
		Each->SetNumberField(TEXT("favour_day"), Who.LastFavourDay);
		if (Who.CallDay >= 0 && Who.Spot >= 0)
		{
			Each->SetNumberField(TEXT("line_day"), Who.CallDay);
			if (Who.LastFlightDay >= 0)
			{
				Each->SetNumberField(TEXT("flight_day"), Who.LastFlightDay);
				Each->SetNumberField(TEXT("flight_height"), Who.HighestFlightM);
				if (Who.FlightPrint) { Each->SetObjectField(TEXT("flight_print"), Who.FlightPrint->Save()); }
			}
			Each->SetNumberField(TEXT("line_voice"), Who.CallSeed);
			Each->SetBoolField(TEXT("line_upper"), Who.bCallUpper);
			Each->SetStringField(TEXT("line_work"), Who.CallWork);
			Each->SetStringField(TEXT("line_port"), Who.CallPort);
		}
		Each->SetBoolField(TEXT("alive"), Who.bAlive);
		Each->SetBoolField(TEXT("leader"), Who.bLeader);
		Each->SetBoolField(TEXT("keep"), Who.bKeep);
		Each->SetBoolField(TEXT("prisoner"), Who.bPrisoner);
		Each->SetObjectField(TEXT("pack"), Who.Pack.Save());
		People.Add(MakeShared<FJsonValueObject>(Each));
	}
	Out->SetArrayField(TEXT("people"), People);
	if (const FSpacePerson* To = LetterRecipient())
	{
		// Transient passers-by are omitted from the save. Persist each end
		// by place and staffed spot, never a potentially renumbered person ID.
		Out->SetNumberField(TEXT("letter_place"), To->Place);
		Out->SetNumberField(TEXT("letter_from"), LetterSender()->Spot);
		Out->SetNumberField(TEXT("letter_to"), To->Spot);
	}
	TArray<TSharedPtr<FJsonValue>> Jobs;
	for (const FSpaceCommission& Each : Work)
	{
		const TSharedRef<FJsonObject> Job = MakeShared<FJsonObject>();
		Job->SetNumberField(TEXT("id"), Each.Id);
		Job->SetNumberField(TEXT("for"), static_cast<int32>(Each.For));
		Job->SetNumberField(TEXT("kind"), static_cast<int32>(Each.Kind));
		Job->SetNumberField(TEXT("against"), static_cast<int32>(Each.Against));
		Job->SetNumberField(TEXT("place"), Each.Place);
		Job->SetStringField(TEXT("item"), Each.Item >= 0 ? SpaceItems::Type(Each.Item).Id : FString());
		Job->SetNumberField(TEXT("count"), Each.Count);
		Job->SetNumberField(TEXT("done"), Each.Done);
		Job->SetNumberField(TEXT("pay"), Each.Pay);
		Job->SetNumberField(TEXT("standing"), Each.Standing);
		Job->SetNumberField(TEXT("wants"), static_cast<int32>(Each.Wants));
		Job->SetBoolField(TEXT("taken"), Each.bTaken);
		Job->SetStringField(TEXT("title"), Each.Title);
		Job->SetStringField(TEXT("brief"), Each.Brief);
		Jobs.Add(MakeShared<FJsonValueObject>(Job));
	}
	Out->SetArrayField(TEXT("work"), Jobs);
	TArray<TSharedPtr<FJsonValue>> Kept;
	for (const FSpaceHold& Each : Holds)
	{
		const TSharedRef<FJsonObject> Item = MakeShared<FJsonObject>();
		Item->SetNumberField(TEXT("place"), Each.Place);
		Item->SetNumberField(TEXT("owner"), static_cast<int32>(Owner(Each.Place)));
		Item->SetNumberField(TEXT("rival"), static_cast<int32>(Each.Rival));
		Item->SetNumberField(TEXT("grip"), Each.Grip);
		Item->SetNumberField(TEXT("changes"), Each.Changes);
		Kept.Add(MakeShared<FJsonValueObject>(Item));
	}
	Out->SetArrayField(TEXT("holds"), Kept);
	TArray<TSharedPtr<FJsonValue>> Said;
	for (const FSpaceNews& Each : Talk)
	{
		const TSharedRef<FJsonObject> Item = MakeShared<FJsonObject>();
		Item->SetNumberField(TEXT("at"), Each.At);
		Item->SetStringField(TEXT("line"), Each.Line);
		Item->SetNumberField(TEXT("place"), Each.Place);
		Item->SetBoolField(TEXT("players"), Each.bPlayers);
		Said.Add(MakeShared<FJsonValueObject>(Item));
	}
	Out->SetArrayField(TEXT("talk"), Said);
	Out->SetNumberField(TEXT("work_ids"), WorkIds);
	return Out;
}

void FSpaceFactions::Load(const TSharedPtr<FJsonObject>& From)
{
	if (!From.IsValid())
	{
		return;
	}
	const TArray<TSharedPtr<FJsonValue>>* Levels = nullptr;
	if (From->TryGetArrayField(TEXT("standing"), Levels))
	{
		for (int32 Index = 0; Index < Levels->Num() && Index < Factions; ++Index)
		{
			Standings[Index] = (*Levels)[Index]->AsNumber();
		}
	}
	const TArray<TSharedPtr<FJsonValue>>* Pairs = nullptr;
	if (From->TryGetArrayField(TEXT("diplomacy"), Pairs) && Pairs->Num() == Factions * Factions)
	{
		for (int32 Index = 0; Index < Pairs->Num(); ++Index)
		{
			const TSharedPtr<FJsonObject> Pair = (*Pairs)[Index]->AsObject();
			if (Pair.IsValid())
			{
				const int32 I = Index / Factions;
				const int32 J = Index % Factions;
				Relations[I][J] = Pair->GetNumberField(TEXT("tie"));
				Wars[I][J] = Pair->GetBoolField(TEXT("war"));
				Since[I][J] = Pair->GetNumberField(TEXT("since"));
				Truces[I][J] = Pair->GetNumberField(TEXT("truce"));
			}
		}
	}
	Joined = static_cast<ESpaceFaction>(static_cast<int32>(From->GetNumberField(TEXT("joined"))));
	PlayerRank = static_cast<int32>(From->GetNumberField(TEXT("rank")));
	MeritPoints = static_cast<int32>(From->GetNumberField(TEXT("merit")));
	CancelLetter();
	Folk.Reset();
	BySpot.Reset();
	Moving.Reset();
	const TArray<TSharedPtr<FJsonValue>>* People = nullptr;
	if (From->TryGetArrayField(TEXT("people"), People))
	{
		for (const TSharedPtr<FJsonValue>& Value : *People)
		{
			const TSharedPtr<FJsonObject> Each = Value->AsObject();
			if (!Each.IsValid())
			{
				continue;
			}
			FSpacePerson* Who = new FSpacePerson();
			Folk.Add(Who);
			Who->Id = Folk.Num() - 1;
			Who->Name = Each->GetStringField(TEXT("name"));
			Who->Faction = static_cast<ESpaceFaction>(static_cast<int32>(Each->GetNumberField(TEXT("faction"))));
			Who->Rank = static_cast<int32>(Each->GetNumberField(TEXT("rank")));
			Who->Role = Each->GetStringField(TEXT("role"));
			Who->Place = static_cast<int32>(Each->GetNumberField(TEXT("place")));
			Who->Spot = static_cast<int32>(Each->GetNumberField(TEXT("spot")));
			Who->Model = Each->GetStringField(TEXT("model"));
			Who->Seed = static_cast<uint32>(Each->GetNumberField(TEXT("seed")));
			Who->Temper = static_cast<ESpaceTemper>(static_cast<int32>(Each->GetNumberField(TEXT("temper"))));
			Who->Regard = static_cast<int32>(Each->GetNumberField(TEXT("regard")));
			Each->TryGetNumberField(TEXT("visits"), Who->Visits);
			Each->TryGetNumberField(TEXT("story_answer"), Who->StoryAnswer);
			if (Who->StoryAnswer < 0 || Who->StoryAnswer > 1) { Who->StoryAnswer = INDEX_NONE; }
			auto& Memory = Who->Questions;
			Memory = {};
			Each->TryGetNumberField(TEXT("question_day"), Memory.Day);
			Each->TryGetNumberField(TEXT("question_topic"), Memory.Topic);
			Each->TryGetNumberField(TEXT("question_games"), Memory.Played);
			Each->TryGetNumberField(TEXT("question_wins"), Memory.Wins);
			Each->TryGetBoolField(TEXT("question_recalled"), Memory.Told);
			if (!Memory.Valid()) { Memory = {}; }
			Each->TryGetNumberField(TEXT("neighbour_day"), Who->StreetDay);
			Each->TryGetNumberField(TEXT("neighbour_result"), Who->StreetResult);
			if (Who->StreetDay < 0 || Who->StreetResult < 0 || Who->StreetResult >= SpaceStreet::TopicCount*2)
			{
				Who->StreetDay = Who->StreetResult = INDEX_NONE;
			}
			Each->TryGetNumberField(TEXT("favour_day"), Who->LastFavourDay);
			int32 Met = INDEX_NONE;
			uint32 Voice = 0;
			bool bUpper = false;
			if (Who->Spot >= 0 && Each->TryGetNumberField(TEXT("line_day"), Met) && Met >= 0 &&
				Each->TryGetNumberField(TEXT("line_voice"), Voice) && Each->TryGetBoolField(TEXT("line_upper"), bUpper))
			{
				Who->CallDay = Met;
				int32 Outing = INDEX_NONE, Highest = 0;
				if (Each->TryGetNumberField(TEXT("flight_day"), Outing) && Outing >= 0 &&
					Each->TryGetNumberField(TEXT("flight_height"), Highest) && Highest >= 0)
				{
					Who->LastFlightDay = Outing;
					Who->HighestFlightM = Highest;
					const TSharedPtr<FJsonObject>* Print = nullptr;
					if (Each->TryGetObjectField(TEXT("flight_print"),Print) && Print)
					{
						auto Saved = FSpaceFlightMemory::Load(*Print);
						if (Saved && Saved->Day<=Outing && Saved->HeightM<=Highest+10)
						{
							Who->FlightPrint = MoveTemp(Saved);
						}
					}
				}
				Who->CallSeed = Voice;
				Who->bCallUpper = bUpper;
				Each->TryGetStringField(TEXT("line_work"), Who->CallWork);
				Each->TryGetStringField(TEXT("line_port"), Who->CallPort);
			}
			Who->bAlive = Each->GetBoolField(TEXT("alive"));
			Who->bLeader = Each->GetBoolField(TEXT("leader"));
			Who->bKeep = Each->GetBoolField(TEXT("keep"));
			Each->TryGetBoolField(TEXT("prisoner"), Who->bPrisoner);
			Who->Pack.Title = Who->Name;
			Who->Pack.Load(Each->GetObjectField(TEXT("pack")));
			if (Who->Spot >= 0)
			{
				BySpot.Add(SpotKey(Who->Place, Who->Spot), Who->Id);
			}
			bool bMoving = false;
			if (Each->TryGetBoolField(TEXT("moving"), bMoving) && bMoving) { Moving.Add(Who->Id); }
		}
	}
	int32 LetterPlace = INDEX_NONE, FromSpot = INDEX_NONE, ToSpot = INDEX_NONE;
	if (From->TryGetNumberField(TEXT("letter_place"), LetterPlace)
		&& From->TryGetNumberField(TEXT("letter_from"), FromSpot)
		&& From->TryGetNumberField(TEXT("letter_to"), ToSpot)
		&& LetterPlace >= 0 && FromSpot >= 0 && ToSpot >= 0 && FromSpot != ToSpot)
	{
		const int32* Sender = BySpot.Find(SpotKey(LetterPlace, FromSpot));
		const int32* Recipient = BySpot.Find(SpotKey(LetterPlace, ToSpot));
		if (Sender && Recipient)
		{
			LetterFromId = *Sender;
			LetterToId = *Recipient;
			if (!LetterRecipient()) { CancelLetter(); }
		}
	}
	Work.Reset();
	WorkIds = 0;
	double Ids = 0.0;
	if (From->TryGetNumberField(TEXT("work_ids"), Ids))
	{
		WorkIds = static_cast<int32>(Ids);
	}
	const TArray<TSharedPtr<FJsonValue>>* Kept = nullptr;
	if (From->TryGetArrayField(TEXT("holds"), Kept))
	{
		for (const TSharedPtr<FJsonValue>& Value : *Kept)
		{
			const TSharedPtr<FJsonObject> Item = Value->AsObject();
			const int32 Place = Item.IsValid() ? static_cast<int32>(Item->GetNumberField(TEXT("place"))) : -1;
			FSpaceHold* Held = Holds.FindByPredicate([Place](const FSpaceHold& Each) { return Each.Place == Place; });
			if (Held)
			{
				// (A place that has changed hands in the kept game is its new owners' here too.)
				Owners.Add(Place, static_cast<ESpaceFaction>(static_cast<int32>(Item->GetNumberField(TEXT("owner")))));
				Held->Rival = static_cast<ESpaceFaction>(static_cast<int32>(Item->GetNumberField(TEXT("rival"))));
				Held->Grip = Item->GetNumberField(TEXT("grip"));
				Held->Changes = static_cast<int32>(Item->GetNumberField(TEXT("changes")));
			}
		}
	}
	const TArray<TSharedPtr<FJsonValue>>* Said = nullptr;
	Talk.Reset();
	if (From->TryGetArrayField(TEXT("talk"), Said))
	{
		for (const TSharedPtr<FJsonValue>& Value : *Said)
		{
			const TSharedPtr<FJsonObject> Item = Value->AsObject();
			if (Item.IsValid())
			{
				FSpaceNews& Each = Talk.AddDefaulted_GetRef();
				Each.At = Item->GetNumberField(TEXT("at"));
				Each.Line = Item->GetStringField(TEXT("line"));
				Each.Place = static_cast<int32>(Item->GetNumberField(TEXT("place")));
				Each.bPlayers = Item->GetBoolField(TEXT("players"));
			}
		}
	}
	const TArray<TSharedPtr<FJsonValue>>* Jobs = nullptr;
	if (From->TryGetArrayField(TEXT("work"), Jobs))
	{
		for (const TSharedPtr<FJsonValue>& Value : *Jobs)
		{
			const TSharedPtr<FJsonObject> Job = Value->AsObject();
			if (!Job.IsValid())
			{
				continue;
			}
			FSpaceCommission Each;
			Each.Id = static_cast<int32>(Job->GetNumberField(TEXT("id")));
			Each.For = static_cast<ESpaceFaction>(static_cast<int32>(Job->GetNumberField(TEXT("for"))));
			Each.Kind = static_cast<FSpaceCommission::EKind>(static_cast<int32>(Job->GetNumberField(TEXT("kind"))));
			Each.Against = static_cast<ESpaceFaction>(static_cast<int32>(Job->GetNumberField(TEXT("against"))));
			Each.Place = static_cast<int32>(Job->GetNumberField(TEXT("place")));
			const FString Item = Job->GetStringField(TEXT("item"));
			Each.Item = Item.IsEmpty() ? -1 : SpaceItems::Find(*Item);
			Each.Count = static_cast<int32>(Job->GetNumberField(TEXT("count")));
			Each.Done = static_cast<int32>(Job->GetNumberField(TEXT("done")));
			Each.Pay = static_cast<int32>(Job->GetNumberField(TEXT("pay")));
			Each.Standing = Job->GetNumberField(TEXT("standing"));
			Each.Wants = static_cast<ESpaceStanding>(static_cast<int32>(Job->GetNumberField(TEXT("wants"))));
			Each.bTaken = Job->GetBoolField(TEXT("taken"));
			Each.Title = Job->GetStringField(TEXT("title"));
			Each.Brief = Job->GetStringField(TEXT("brief"));
			Work.Add(Each);
			WorkIds = FMath::Max(WorkIds, Each.Id);
		}
	}
}
