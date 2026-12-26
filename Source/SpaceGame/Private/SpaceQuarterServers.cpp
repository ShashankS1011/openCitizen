#include "SpaceQuarterPatrons.h"

#include "Misc/Parse.h"
#include "Misc/CommandLine.h"
#include "Engine/World.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/PlayerController.h"
#include "SpaceDailyLife.h"
#include "SpaceQuarterWalks.h"
#include "SpaceSite.h"
#include "SpaceSmartObjectRegistry.h"

// Waiters: from the counter to a table with a tray or two plates, set down there, and back for the next. They keep to
// the plan's own walks but for the last step to the table's edge.
namespace SpaceQuarterServers
{
	using EUse = FSpaceQuarterActivity::EUse;
	using SpaceDaily::EAct;
	constexpr int32 Most = 2;
	constexpr double FarM = 26., LongM = 42.; // (a table that far off, and a walk that long, at most)

	/** Things only: the people are gone round, not taken for walls. */
	static const FCollisionResponseParams& Scenery()
	{
		static const FCollisionResponseParams Things = [] { FCollisionResponseParams Each; Each.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore); return Each; }();
		return Things;
	}

	/** The shortest way over the walks, in site metres. */
	static bool Way(const FSpaceQuarterWalks& Walks, const TArray<TArray<int32>>& Next, const int32 From, const int32 To, TArray<FVector>& Out)
	{
		struct FOpen { double Cost; int32 Node; bool operator<(const FOpen& B) const { return Cost < B.Cost; } };
		TMap<int32, double> Cost; TMap<int32, int32> Before;
		TArray<FOpen> Open;
		Open.HeapPush({0., From}); Cost.Add(From, 0.);
		while (!Open.IsEmpty())
		{
			FOpen At; Open.HeapPop(At, EAllowShrinking::No);
			if (At.Node == To) { break; }
			if (At.Cost > Cost[At.Node]+1.e-6 || At.Cost > 60.) { continue; }
			for (const int32 Node : Next[At.Node])
			{
				const double Whole = At.Cost+FVector::Dist(Walks.Points[At.Node], Walks.Points[Node]);
				if (const double* Known = Cost.Find(Node); Known && *Known <= Whole) { continue; }
				Cost.Add(Node, Whole); Before.Add(Node, At.Node);
				Open.HeapPush({Whole, Node});
			}
		}
		if (!Cost.Contains(To)) { return false; }
		for (int32 Node = To; ; Node = Before[Node]) { Out.Insert(Walks.Points[Node], 0); if (Node == From) { break; } }
		return true;
	}
}

int32 FSpaceQuarterPatrons::TablesNear(const FVector& AtM, double* Nearest) const
{
	TArray<int32> Near;
	Plan->Nearby(AtM, 20., Near);
	int32 Count = 0; double Least = 1.e6;
	for (const int32 P : Near)
	{
		const auto& Place = Plan->Places()[P];
		if (Place.Kind != TEXT("supper") && Place.Kind != TEXT("coffee")) { continue; }
		for (const auto& Slot : Place.Slots)
		{
			if (Slot.Use != SpaceQuarterServers::EUse::Seat || FMath::Abs(Slot.Point.Z-AtM.Z) > 1.) { continue; }
			++Count; Least = FMath::Min(Least, FVector::Dist(Slot.Point, AtM));
		}
	}
	if (Nearest) { *Nearest = Least; }
	return Count;
}

/** The top of a counter from where a customer stands: felt for along its front, upwards until there is nothing more in the way.
 * (Straight down in the middle met a till, an awning, or the gap between two parts.) Side: how far along it, cm. */
/** The counter goes on level and empty beside the middle, as far as a tray needs. */
static bool RoomBeside(const UWorld& World, const FVector& Board, const FVector& Face, const FVector& Up)
{
	FCollisionQueryParams Query(FName(TEXT("WaiterCounter")), true);
	const FVector Right = Up^Face;
	for (const double Across : {-60., -45., -30., -13., 0., 13., 24.}) for (const double Deep : {-8., 3., 14.})
	{
		FHitResult Hit;
		const FVector Over = Board+Right*Across+Face*Deep+Up*34.;
		if (!World.LineTraceSingleByChannel(Hit, Over, Over-Up*44., ECC_Visibility, Query) || FMath::Abs(Hit.Distance-34.) > 1.6) { return false; }
	}
	return true;
}

static bool CounterTop(const UWorld& World, const FVector& At, const FVector& Face, const FVector& Up, double& High, double& Edge, double& Side, FString* Why)
{
	FCollisionQueryParams Query(FName(TEXT("WaiterCounter")), true);
	if (const APlayerController* Player = World.GetFirstPlayerController(); Player && Player->GetPawn()) { Query.AddIgnoredActor(Player->GetPawn()); }
	const FVector Right = Up^Face;
	FHitResult Hit;
	for (const double Along : {0., 20., -20., 38., -38.})
	{
		const auto Front = [&](const double Height)
		{
			const FVector From = At+Right*Along+Up*Height-Face*4.;
			return World.LineTraceSingleByChannel(Hit, From, From+Face*110., ECC_Visibility, Query) ? Hit.Distance-4. : 106.;
		};
		if (Why) { *Why += FString::Printf(TEXT(" %+.0f:"), Along); }
		double Near = 106.;
		for (double Height = 62.; Height < 134.; Height += 3.)
		{
			const double Now = Front(Height);
			if (Why && FMath::Fmod(Height-62., 12.) < .1) { *Why += FString::Printf(TEXT(" %.0f"), Now); }
			if (Height < 78. || Now < Near+16.) { Near = FMath::Min(Near, Now); continue; }
			if (Near < 8. || Near > 80.) { break; }
			// Past the front by a hand's breadth: exactly how high it is, and that a tray has a place there.
			const FVector Over = At+Right*Along+Face*(Near+17.)+Up*(Height+3.);
			if (!World.LineTraceSingleByChannel(Hit, Over, Over-Up*16., ECC_Visibility, Query) || Hit.ImpactNormal.Dot(Up) < .86) { continue; }
			High = Height+3.-Hit.Distance; Edge = Near; Side = Along;
			return true;
		}
	}
	return false;
}

int32 FSpaceQuarterPatrons::NodeNear(const FSpaceQuarterWalks& Walks, const FVector& AtM) const
{
	Link(Walks);
	int32 Best = INDEX_NONE; double Least = 1.2*1.2;
	for (int32 I = 0; I < Walks.Points.Num(); ++I)
	{
		if (FMath::Abs(Walks.Points[I].Z-AtM.Z) > .4 || Neighbours[I].IsEmpty()) { continue; }
		if (const double Gap = FVector::DistSquared(Walks.Points[I], AtM); Gap < Least) { Least = Gap; Best = I; }
	}
	return Best;
}

double FSpaceQuarterPatrons::ServingWay(const FSpaceQuarterWalks& Walks, const FVector& CounterM) const
{
	const int32 From = Plan ? NodeNear(Walks, CounterM) : INDEX_NONE;
	if (From == INDEX_NONE) { return -1.; }
	TArray<int32> Near;
	Plan->Nearby(CounterM, 20., Near);
	double Least = 1.e6;
	for (const int32 P : Near)
	{
		const auto& Place = Plan->Places()[P];
		if (Place.Kind != TEXT("supper") && Place.Kind != TEXT("coffee")) { continue; }
		TArray<FVector> Route;
		const int32 To = NodeNear(Walks, Place.Slots[0].Approach);
		if (To == INDEX_NONE || !SpaceQuarterServers::Way(Walks, Neighbours, From, To, Route)) { continue; }
		double Whole = 0.;
		for (int32 I = 1; I < Route.Num(); ++I) { Whole += FVector::Dist(Route[I-1], Route[I]); }
		Least = FMath::Min(Least, Whole);
	}
	return Least < 1.e5 ? Least : -1.;
}

/** A table for this waiter, the way there, and the place at its edge. */
bool FSpaceQuarterPatrons::FindTable(ASpaceSite& Site, FRound& Round, ASpaceNpc& Who) const
{
	using namespace SpaceQuarterServers;
	const auto& Places = Plan->Places();
	const auto& Home = Places[Round.Place].Slots[Round.HomeSlot];
	const FVector Up = Site.GetActorUpVector();
	UWorld* World = Site.GetWorld();
	TArray<int32> Near;
	Plan->Nearby(Home.Point, FarM, Near);
	struct FTable { double Rank; int32 Place, Slot; };
	TArray<FTable> Tables;
	for (const int32 P : Near)
	{
		for (int32 S = 0; S < Places[P].Slots.Num(); ++S)
		{
			const auto& Slot = Places[P].Slots[S];
			if (Slot.Use != EUse::Seat || FMath::Abs(Slot.Point.Z-Home.Point.Z) > 1. || Slot.Point.Equals(Round.TableM, .6)) { continue; }
			const FStop* Stop = Stops.FindByPredicate([&](const FStop& Each) { return Each.Place == P && Each.Use == EUse::Seat && Each.EntryM.Equals(Slot.Approach, .02); });
			const bool bTaken = Stop && !Free(Site, *Stop);
			// (In a test: the nearest there is, and then again the one they have been to, for whoever else sits there.)
			const double Rank = bCalled ? FMath::Min(FVector::Dist(Slot.Point, Home.Point), 40.*FVector::Dist(Slot.Point, Round.TableM)) : FVector::Dist(Slot.Point, Home.Point)-(bTaken ? 14. : 0.)+Who.Chance()*7.;
			Tables.Add({Rank, P, S});
		}
	}
	Tables.Sort([](const FTable& A, const FTable& B) { return A.Rank < B.Rank; });
	const auto& Walks = *Site.PassageWalks();
	const int32 FromNode = NodeNear(Walks, Home.Approach);
	if (FromNode == INDEX_NONE) { ++Refused.FindOrAdd(TEXT("counter off the walks")); return false; }
	if (Tables.IsEmpty()) { ++Refused.FindOrAdd(TEXT("no table within 26 m")); }
	FCollisionQueryParams Query(FName(TEXT("WaiterStep")), false, &Who);
	const FQuat Upright = FQuat::FindBetweenNormals(FVector::UpVector, Up);
	int32 NoBoard = 0, NoWay = 0, TooLong = 0, NoPlace = 0, NoEdge = 0, NoFloor = 0, Lap = 0, Barred = 0;
	FString InTheWay;
	for (int32 T = 0; T < FMath::Min(Tables.Num(), 12); ++T)
	{
		const auto& Seat = Places[Tables[T].Place].Slots[Tables[T].Slot];
		// The board in front of whoever sits there.
		const FVector Spot = Site.ToWorld(Seat.Point+Seat.Facing*.48);
		// (Bowls and cups stand on it: the board itself is the lowest that a few looks about the place agree on.)
		FHitResult Hit;
		const auto Level = [&](const FVector& At) { return World->LineTraceSingleByChannel(Hit, At+Up*125., At+Up*52., ECC_Visibility, Query) && Hit.ImpactNormal.Dot(Up) > .86 ? (Hit.ImpactPoint-Spot).Dot(Up) : 0.; };
		TArray<double, TInlineAllocator<16>> Tops;
		const FVector In = Site.ToWorldDirection(Seat.Facing), Across = Up^In;
		for (const double X : {-22., -8., 8., 22.}) for (const double Y : {-8., 4., 16.}) { if (const double H = Level(Spot+Across*X+In*Y); H > 0.) { Tops.Add(H); } }
		Tops.Sort();
		double High = 0.;
		for (int32 I = 0; I+2 < Tops.Num() && High <= 0.; ++I) { if (Tops[I+2]-Tops[I] < 1.2) { High = Tops[I]; } }
		if (High <= 0.) { ++NoBoard; continue; }
		// From which of the walk's points about the table, the nearest first, and by what way.
		const FVector SpotM = Seat.Point+Seat.Facing*.48;
		TArray<TPair<double, int32>, TInlineAllocator<16>> Ends;
		for (int32 I = 0; I < Walks.Points.Num(); ++I)
		{
			const double Gap = FVector::Dist2D(Walks.Points[I], SpotM);
			if (Gap < 3.4 && FMath::Abs(Walks.Points[I].Z-Seat.Point.Z) < .6 && !Neighbours[I].IsEmpty() && !Walks.Doors.Contains(I)) { Ends.Emplace(Gap, I); }
		}
		Ends.Sort([](const auto& A, const auto& B) { return A.Key < B.Key; });
		TArray<FVector> Route;
		FVector Best = FVector::ZeroVector;
		bool bWay = false, bShort = false, bStands = false;
		for (int32 E = 0; E < FMath::Min(Ends.Num(), 4) && !bStands; ++E)
		{
			Route.Reset();
			if (!Way(Walks, Neighbours, FromNode, Ends[E].Value, Route)) { continue; }
			bWay = true;
			double Whole = 0.;
			for (int32 I = 1; I < Route.Num(); ++I) { Whole += FVector::Dist(Route[I-1], Route[I]); }
			if (Whole > LongM) { continue; }
			bShort = true;
			const FVector End = Site.ToWorld(Route.Last());
			const auto Clear = [&](const FVector& A, const FVector& B)
			{
				const FVector Chest = Up*96.;
				// (By what stops a person walking as well: a place they can be put at and never walk to is none.)
				if (!World->SweepSingleByChannel(Hit, A+Chest, B+Chest, Upright, ECC_Pawn, FCollisionShape::MakeCapsule(17.f, 62.f), Query)
					&& !World->SweepSingleByChannel(Hit, A+Chest, B+Chest, Upright, ECC_Visibility, FCollisionShape::MakeCapsule(18.f, 62.f), Query, Scenery())) { return true; }
				if (bCalled) { InTheWay = GetNameSafe(Hit.GetComponent()); }
				return false;
			};
			// Between the stools, on the side they come from if it is free there: straight, or first to where one can walk in towards the board.
			const FVector Side = FVector::VectorPlaneProject(End-Spot, Up).GetSafeNormal(UE_SMALL_NUMBER, -In);
			for (int32 I = 0; I < 19 && !bStands; ++I)
			{
				const FVector Turn = FQuat(Up, FMath::DegreesToRadians(((I+1)/2)*(I&1 ? 15. : -15.))).RotateVector(Side);
				for (const double Off : {58., 70., 84.})
				{
					FVector Ground;
					const FVector At = Spot+Turn*Off;
					if (!Who.FloorUnder(At, Ground) || FMath::Abs((Ground-Spot).Dot(Up)) > 12.) { ++NoFloor; continue; }
					// Not in anybody's lap.
					bool bClear = true;
					for (const auto& Slot : Places[Tables[T].Place].Slots) { bClear &= FVector::VectorPlaneProject(Site.ToWorld(Slot.Point)-Ground, Up).SizeSquared() > 43.*43.; }
					if (!bClear) { ++Lap; continue; }
					const FVector From = End+Up*(Ground-End).Dot(Up), Outer = Ground+Turn*(150.-Off);
					const bool bStraight = Clear(From, Ground);
					if (!bStraight && (!Clear(Outer, Ground) || !Clear(From, Outer))) { ++Barred; continue; }
					if (!bStraight) { Route.Add(Site.SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(Outer), true)); }
					Best = Ground; bStands = true;
					break;
				}
			}
		}
		if (!bWay) { ++NoWay; continue; }
		if (!bShort) { ++TooLong; continue; }
		if (!bStands) { ++NoPlace; continue; }
		const FVector Face = FVector::VectorPlaneProject(Spot-Best, Up).GetSafeNormal();
		double Edge = 0.;
		for (double Ahead = 14.; Ahead < 70. && Edge <= 0.; Ahead += 3.)
		{
			// (What stands at the very edge does not hide it.)
			const double H = Level(Best+Face*Ahead+Up*(Spot-Best).Dot(Up));
			if (H > High-1.5 && H < High+14.) { Edge = Ahead; }
		}
		if (Edge <= 0. || Edge > 50.) { ++NoEdge; continue; }
		const auto Metres = [&](const FVector& At) { return Site.SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(At), true); };
		Route.Add(Metres(Best));
		// The walks' points lie where the street has them, not where somebody with a tray would go: past those that a clear straight line makes needless.
		const auto Open = [&](const FVector& AM, const FVector& BM)
		{
			const FVector A = Site.ToWorld(AM), B = Site.ToWorld(BM), Leg = B-A;
			if (Leg.Size() > 900. || World->SweepSingleByChannel(Hit, A+Up*96., B+Up*96., Upright, ECC_Pawn, FCollisionShape::MakeCapsule(30.f, 66.f), Query)) { return false; }
			for (double Gone = 50.; Gone < Leg.Size(); Gone += 50.)
			{
				const FVector At = A+Leg*(Gone/Leg.Size()); FVector Ground;
				if (!Who.FloorUnder(At, Ground) || FMath::Abs((Ground-At).Dot(Up)) > 14.) { return false; }
			}
			return true;
		};
		static const bool bPriorStraight = FParse::Param(FCommandLine::Get(), TEXT("PriorStraight"));
		Round.WayM.Reset();
		FVector From = Round.StandM;
		for (int32 I = 0; I < Route.Num(); ++I)
		{
			for (int32 Far = Route.Num()-1; Far > I && !bPriorStraight; --Far)
			{
				// (Never through the counter they stand at.)
				if (I == 0 && (Route[Far]-From).GetSafeNormal().Dot(Home.Facing) > .3) { continue; }
				if (Open(From, Route[Far])) { I = Far; break; }
			}
			Round.WayM.Add(Route[I]); From = Route[I];
		}
		Round.TableM = Seat.Point;
		Round.FaceM = Metres(Best+Face*100.)-Metres(Best);
		FVector Middle = Best+Face*(Edge+15.)+Up*((Spot-Best).Dot(Up)+High);
		// Two plates need room for two plates: a little to the side and further in, until neither hangs over the edge nor stands in a saucer. (A plate held on by a third of itself. -PriorPlates)
		static const bool bPriorPlates = FParse::Param(FCommandLine::Get(), TEXT("PriorPlates"));
		if (!bPriorPlates)
		{
			const FVector Over = Up^Face;
			// (The city's cups are only drawn: no trace meets them, and a bowl came to stand in a saucer. -PlatesClear keeps away from where each guest has theirs, right before them.)
			static const bool bClear = !FParse::Param(FCommandLine::Get(), TEXT("PriorPlatesClear"));
			TArray<FVector, TInlineAllocator<8>> Cups;
			if (bClear) { for (const auto& Slot : Places[Tables[T].Place].Slots) { Cups.Add(Site.ToWorld(Slot.Point+Slot.Facing*.47)); } }
			const auto Top = [&](const FVector& At) { return World->LineTraceSingleByChannel(Hit, At+Up*125., At+Up*52., ECC_Visibility, Query) && Hit.ImpactNormal.Dot(Up) > .86 ? (Hit.ImpactPoint-Spot).Dot(Up) : 0.; };
			double Most = -1.e9; FVector Shift = FVector::ZeroVector;
			for (double X = -16.; X < 17.; X += 4.) for (double Y = -4.; Y < 17.; Y += 4.)
			{
				double Sum = -.05*(FMath::Abs(X)+FMath::Abs(Y));
				for (const double Side_ : {-13., 13.}) for (int32 I = 0; I < 9; ++I)
				{
					const double Turn = UE_DOUBLE_TWO_PI*I/8.;
					const double H = Top(Middle-Up*High+Over*(X+Side_+(I < 8 ? 10.5*FMath::Cos(Turn) : 0.))+Face*(Y+4.+(I < 8 ? 10.5*FMath::Sin(Turn) : 0.)));
					Sum += H < High-1.5 ? -2. : H > High+1.4 ? -1. : 0.;
				}
				for (const FVector& Cup : Cups) for (const double Side_ : {-13., 13.}) { Sum -= .35*FMath::Max(0., 19.-FVector::VectorPlaneProject(Middle+Over*(X+Side_)+Face*(Y+4.)-Cup, Up).Size()); }
				if (Sum > Most) { Most = Sum; Shift = Over*X+Face*Y; }
			}
			Middle += Shift;
			if (bCalled) { UE_LOG(LogTemp, Display, TEXT("[patrons] room for two plates: %.0f cm over, %.1f short"), Shift.Size(), -Most); }
		}
		Round.BoardM = Metres(Middle);
		return true;
	}
	Refused.FindOrAdd(TEXT("table: no board"))+= NoBoard; Refused.FindOrAdd(TEXT("table: no path"))+= NoWay; Refused.FindOrAdd(TEXT("table: too far"))+= TooLong;
	Refused.FindOrAdd(TEXT("table: no place to stand"))+= NoPlace; Refused.FindOrAdd(TEXT("table: no edge"))+= NoEdge;
	if (bCalled) { UE_LOG(LogTemp, Display, TEXT("[patrons] %d tables near: no board %d, no way %d, too far %d, no place to stand %d, no edge %d (no floor %d, a lap %d, barred %d, last by %s)"), Tables.Num(), NoBoard, NoWay, TooLong, NoPlace, NoEdge, NoFloor, Lap, Barred, *InTheWay); }
	return false;
}

void FSpaceQuarterPatrons::Link(const FSpaceQuarterWalks& Walks) const
{
	if (Neighbours.Num() == Walks.Points.Num()) { return; }
	Neighbours.Reset(); Neighbours.SetNum(Walks.Points.Num());
	for (const FIntPoint& Edge : Walks.Edges) { if (Neighbours.IsValidIndex(Edge.X) && Neighbours.IsValidIndex(Edge.Y)) { Neighbours[Edge.X].Add(Edge.Y); Neighbours[Edge.Y].Add(Edge.X); } }
}

/** On along the plan's walks from wherever they are: from a table, or from somebody they walked with. */
TArray<FVector> FSpaceQuarterPatrons::RouteTo(const ASpaceSite& Site, const FVector& From, const FVector& To) const
{
	TArray<FVector> Out;
	if (!Site.PassageWalks()) { return Out; }
	const FSpaceQuarterWalks& Walks = *Site.PassageWalks();
	Link(Walks);
	const auto Nearest = [&](const FVector& At)
	{
		const FVector AtM = Site.SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(At), true);
		int32 Best = INDEX_NONE; double Least = 14.*14.;
		for (int32 I = 0; I < Walks.Points.Num(); ++I)
		{
			if (FMath::Abs(Walks.Points[I].Z-AtM.Z) > 1.2 || Neighbours[I].IsEmpty() || Walks.Doors.Contains(I)) { continue; }
			if (const double Off = FVector::DistSquared2D(Walks.Points[I], AtM); Off < Least) { Least = Off; Best = I; }
		}
		return Best;
	};
	const int32 A = Nearest(From), B = Nearest(To);
	if (A == INDEX_NONE || B == INDEX_NONE || A == B || !SpaceQuarterServers::Way(Walks, Neighbours, A, B, Out)) { return {}; }
	for (FVector& Each : Out) { Each = Site.ToWorld(Each); }
	return Out;
}

TOptional<FVector> FSpaceQuarterPatrons::SomeWhere(const ASpaceSite& Site, const FVector& From, const double LeastM, const double MostM, const int32 Throw) const
{
	if (!Site.PassageWalks() || Site.PassageWalks()->Points.IsEmpty()) { return {}; }
	const auto& Points = Site.PassageWalks()->Points;
	const FVector AtM = Site.SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(From), true);
	TArray<int32> Fit;
	for (int32 I = 0; I < Points.Num(); ++I)
	{
		const double Off = FVector::DistSquared2D(Points[I], AtM);
		if (Off > LeastM*LeastM && Off < MostM*MostM && FMath::Abs(Points[I].Z-AtM.Z) < 3.) { Fit.Add(I); }
	}
	if (Fit.IsEmpty()) { return {}; }
	return Site.ToWorld(Points[Fit[FMath::Abs(Throw)%Fit.Num()]]);
}

bool FSpaceQuarterPatrons::Wander(ASpaceNpc& Who)
{
	ASpaceSite* Site = Who.Site;
	if (!Site || !Site->PassageWalks()) { return false; }
	const FSpaceQuarterWalks& Walks = *Site->PassageWalks();
	Link(Walks);
	// Most go on where one walk ends as if there were no end to it, and go on the way they were going. (Everybody used to
	// stand still for some seconds at the end of each, and half of them then turned back.)
	static const bool bPriorStops = FParse::Param(FCommandLine::Get(), TEXT("PriorWanderStops"));
	const bool bOn = !bPriorStops && !Who.bThere && Who.Way.Num() == 1 && Who.Errand == ASpaceNpc::EErrand::Browse;
	const FVector Up = Who.Up, Start = bOn ? Who.Way[0] : Who.FloorAt, AtM = Site->SiteMetersFromLocalCm(Site->GetActorTransform().InverseTransformPositionNoScale(Start), true);
	TArray<TPair<double, int32>> Near;
	for (int32 I = 0; I < Walks.Points.Num(); ++I)
	{
		const double Gap = FVector::DistSquared(Walks.Points[I], AtM);
		if (Gap < 36. && FMath::Abs(Walks.Points[I].Z-AtM.Z) < .35 && !Neighbours[I].IsEmpty() && !Walks.Doors.Contains(I)) { Near.Emplace(Gap, I); }
	}
	Near.Sort([](const auto& A, const auto& B) { return A.Key < B.Key; });
	FCollisionQueryParams Query(FName(TEXT("WalkJoin")), false, &Who);
	const FQuat Upright = FQuat::FindBetweenNormals(FVector::UpVector, Up);
	int32 Node = INDEX_NONE;
	for (int32 I = 0; I < FMath::Min(Near.Num(), 6) && Node == INDEX_NONE; ++I)
	{
		const FVector To = Site->ToWorld(Walks.Points[Near[I].Value]);
		if (Near[I].Key < .04 || !Site->GetWorld()->SweepTestByChannel(Start+Up*96., To+Up*96., Upright, ECC_Pawn, FCollisionShape::MakeCapsule(20.f, 66.f), Query)) { Node = Near[I].Value; }
	}
	if (Node == INDEX_NONE) { return false; }
	TArray<FVector> Route = {Site->ToWorld(Walks.Points[Node])};
	TArray<int32> Been = {Node};
	const double Far = 28.+Who.Chance()*50.;
	FVector Ahead = FVector::ZeroVector;
	if (!bPriorStops)
	{
		const FVector Way = Site->SiteMetersFromLocalCm(Site->GetActorTransform().InverseTransformPositionNoScale(Start+Who.Facing*100.), true)-AtM;
		Ahead = Way.GetSafeNormal();
	}
	for (double Gone = 0.; Gone < Far && Been.Num() < 90; )
	{
		// Mostly straight on; a corner now and then; never back.
		int32 Best = INDEX_NONE; double Most = -1.e9;
		for (const int32 Next : Neighbours[Node])
		{
			if (Been.Contains(Next) || Walks.Doors.Contains(Next)) { continue; }
			const FVector Way = (Walks.Points[Next]-Walks.Points[Node]).GetSafeNormal();
			const double Rank = (Ahead.IsNearlyZero() ? 0. : Way.Dot(Ahead))+1.1*Who.Chance()-(Neighbours[Next].Num() < 2 ? 1.5 : 0.);
			if (Rank > Most) { Most = Rank; Best = Next; }
		}
		if (Best == INDEX_NONE) { break; }
		const FVector Leg = Walks.Points[Best]-Walks.Points[Node];
		Gone += Leg.Size(); Ahead = Leg.GetSafeNormal(); Node = Best;
		Been.Add(Node); Route.Add(Site->ToWorld(Walks.Points[Node]));
	}
	if (Route.Num() < 2) { return false; }
	const FVector Goal = Route.Last();
	Who.Begin(ASpaceNpc::EErrand::Browse, Goal, !bPriorStops && Who.Chance() < .78 ? .04 : 2.+Who.Chance()*6., INDEX_NONE, &Route);
	Divert(Who);
	return true;
}

bool FSpaceQuarterPatrons::NextRound(ASpaceNpc& Who)
{
	using namespace SpaceQuarterServers;
	FRound* Round = Rounds.FindByPredicate([&](const FRound& Each) { return Each.Who == &Who; });
	if (!Round || !Who.Site) { return false; }
	ASpaceSite& Site = *Who.Site;
	const FVector Up = Site.GetActorUpVector();
	const auto& Home = Plan->Places()[Round->Place].Slots[Round->HomeSlot];
	const auto Frame = [&](const FVector& AtM, const FVector& FaceM) { return FTransform(FRotationMatrix::MakeFromXZ(Site.ToWorldDirection(FaceM), Up).ToQuat(), Site.ToWorld(AtM)); };
	// Chased off, or carried somewhere else: this is no longer their work.
	const FVector Here = Site.ToWorld(Round->bAtTable && !Round->WayM.IsEmpty() ? Round->WayM.Last() : Round->StandM);
	if (FVector::DistSquared(Who.FloorAt, Here) > 220.*220.) { EndRound(Site, *Round); return false; }
	TArray<FVector> Route;
	TArray<TPair<EAct, double>> There;
	if (Round->bAtTable)
	{
		for (int32 I = Round->WayM.Num()-2; I >= 0; --I) { Route.Add(Site.ToWorld(Round->WayM[I])); }
		Route.Add(Site.ToWorld(Round->StandM));
		// What they take next stands there ready, or they wait for it. (Two plates came out of nothing under a hand that lay on the counter.)
		static const bool bPriorOrder = FParse::Param(FCommandLine::Get(), TEXT("PriorOrder"));
		if (!bPriorOrder)
		{
			const bool bReady = Who.Daily && Who.Daily->LaidOut();
			const double Rest = bReady ? 0. : 7.+Who.Chance()*4., Down = Round->bPlates ? 0. : bReady ? 1.9 : 3.;
			const EAct Back = Round->bPlates ? EAct::None : EAct::TrayUnder;
			if (Down > 0.) { There.Add({EAct::TrayAside, Down}); }
			static const bool bPriorCall = FParse::Param(FCommandLine::Get(), TEXT("PriorCallsOrder"));
			if (!bReady && !bPriorCall) { There.Add({EAct::BarPoint, 4.6}); } // (first they call the next order over: six seconds with a hand on the wood was somebody switched off)
			if (!bReady) { There.Add({EAct::BarWait, 1.e4}); } // (their hands lie where the order comes to stand)
			Round->bPlates = Round->bNextPlates;
			if (bReady) { There.Add({Round->bPlates ? EAct::PlateTake : EAct::TrayTake, 3.4}); }
			Round->Waits = bReady ? 0 : 1;
			Round->bAtTable = false; Round->bAsked = false; Round->Sides = 0;
			const FVector Goal = Route.Last();
			Who.VisitRest = {Goal};
			Who.Begin(ASpaceNpc::EErrand::Browse, Goal, Down+Rest+(bReady ? 3.2 : 0.), INDEX_NONE, &Route);
			Who.ErrandFace = Site.ToWorldDirection(Home.Facing);
			FSpaceDailyLife::Duty(Who, Back, MoveTemp(There), Frame(Round->CounterM, Home.Facing));
			return true;
		}
		const double Rest = 6.+Who.Chance()*9.;
		if (Round->bPlates) { There = {{EAct::BarWait, Rest+2.}}; }
		else { There = {{Round->bAside && Who.Daily && Who.Daily->LaidOut() ? EAct::TrayAside : EAct::TrayBack, Rest}}; }
		const EAct Back = Round->bPlates ? EAct::None : EAct::TrayUnder;
		Round->bPlates = Round->bNextPlates;
		There.Add({Round->bPlates ? EAct::PlateTake : EAct::TrayTake, 3.4});
		Round->bAtTable = false; Round->Sides = 0;
		const double Stay = Rest+(There[0].Key == EAct::BarWait ? 2. : 0.)+3.2;
		const FVector Goal = Route.Last();
		Who.VisitRest = {Goal};
		Who.Begin(ASpaceNpc::EErrand::Browse, Goal, Stay, INDEX_NONE, &Route);
		Who.ErrandFace = Site.ToWorldDirection(Home.Facing);
		FSpaceDailyLife::Duty(Who, Back, MoveTemp(There), Frame(Round->CounterM, Home.Facing));
		return true;
	}
	if (Round->Waits > 0)
	{
		const bool bReady = Who.Daily && Who.Daily->LaidOut();
		// (The kitchen never brings it while somebody watches the counter. Then this was the last table for now.)
		if (!bReady && ++Round->Waits > 6) { UE_LOG(LogTemp, Display, TEXT("[patrons] %s has waited long enough for an order"), *Who.GetName()); EndRound(Site, *Round); return false; }
		Who.VisitRest = {Who.FloorAt};
		Who.Errand = ASpaceNpc::EErrand::Browse;
		Who.ErrandAt = Who.FloorAt; Who.ErrandFace = Site.ToWorldDirection(Home.Facing); Who.ErrandFor = bReady ? 3.2 : 6.+5.*Who.Chance(); Who.bThere = true;
		if (bReady)
		{
			Round->Waits = 0;
			FSpaceDailyLife::Duty(Who, EAct::None, {{Round->bPlates ? EAct::PlateTake : EAct::TrayTake, 3.4}}, Frame(Round->CounterM, Home.Facing));
		}
		return true;
	}
	if (Round->bKnown) { Round->bKnown = false; }
	else if (!FindTable(Site, *Round, Who))
	{
		// Nowhere to go with it just now.
		Who.VisitRest = {Who.FloorAt};
		Who.Errand = ASpaceNpc::EErrand::Browse;
		Who.ErrandAt = Who.FloorAt; Who.ErrandFace = Site.ToWorldDirection(Home.Facing); Who.ErrandFor = 9.; Who.bThere = true;
		return true;
	}
	for (const FVector& At : Round->WayM) { Route.Add(Site.ToWorld(At)); }
	const EAct Out = Round->bPlates ? EAct::PlateCarry : Who.Chance() < .45 ? EAct::TrayHigh : EAct::TrayCarry;
	if (Round->bPlates) { There = {{EAct::PlateSet, 7.}}; }
	else { There = {{EAct::TraySet, 4.4}, {EAct::TraySetBowl, 6.}}; }
	Round->bAtTable = true; Round->Sides = Round->Caught = 0;
	++Round->Laps; Round->bAsked = false; Round->bNextPlates = Who.Chance() < .35;
	const FVector Goal = Route.Last();
	Who.VisitRest = {Goal};
	// (Both plates are down after three seconds: a word, and away.)
	static const bool bPriorLinger = FParse::Param(FCommandLine::Get(), TEXT("PriorLinger"));
	Who.Begin(ASpaceNpc::EErrand::Browse, Goal, Round->bPlates ? (bPriorLinger ? 6.6 : 4.9) : 9.6, INDEX_NONE, &Route);
	Who.ErrandFace = Site.ToWorldDirection(Round->FaceM);
	FSpaceDailyLife::Duty(Who, Out, MoveTemp(There), Frame(Round->BoardM, Round->FaceM));
	return true;
}

bool FSpaceQuarterPatrons::AnotherSide(ASpaceNpc& Who)
{
	using namespace SpaceQuarterServers;
	FRound* Round = Rounds.FindByPredicate([&](const FRound& Each) { return Each.Who == &Who; });
	if (!Round || !Who.Site || Round->WayM.IsEmpty() || !Who.GetWorld()) { return false; }
	ASpaceSite& Site = *Who.Site;
	const UWorld& World = *Who.GetWorld();
	const FVector Up = Site.GetActorUpVector(), Board = Site.ToWorld(Round->BoardM), Floor = Who.FloorAt, Middle = Board-Up*(Board-Floor).Dot(Up);
	if (!Round->bAtTable)
	{
		// At the counter there is only the one side: a step back from it and up to it again, twice at most, and then this round is over.
		if (++Round->Sides > 2) { EndRound(Site, *Round); return true; }
		const FVector Face = Site.ToWorldDirection(Plan->Places()[Round->Place].Slots[Round->HomeSlot].Facing), Stand = Site.ToWorld(Round->StandM);
		TArray<FVector> Route = {Stand-Face*70., Stand};
		const double Stay = FMath::Max(Who.ErrandFor, 6.);
		Who.VisitRest = {Stand};
		Who.Begin(ASpaceNpc::EErrand::Browse, Stand, Stay, INDEX_NONE, &Route);
		Who.ErrandFace = Face;
		UE_LOG(LogTemp, Display, TEXT("[patrons] %s steps back from the counter and up to it again"), *Who.GetName());
		return true;
	}
	const auto Metres = [&](const FVector& At) { return Site.SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(At), true); };
	const auto Frame = [&](const FVector& AtM, const FVector& FaceM) { return FTransform(FRotationMatrix::MakeFromXZ(Site.ToWorldDirection(FaceM), Up).ToQuat(), Site.ToWorld(AtM)); };
	FCollisionQueryParams Query(FName(TEXT("WaiterStep")), false, &Who);
	const FQuat Upright = FQuat::FindBetweenNormals(FVector::UpVector, Up);
	const auto Clear = [&](const FVector& A, const FVector& B)
	{
		return !World.SweepTestByChannel(A+Up*96., B+Up*96., Upright, ECC_Pawn, FCollisionShape::MakeCapsule(17.f, 62.f), Query)
			&& !World.SweepTestByChannel(A+Up*96., B+Up*96., Upright, ECC_Visibility, FCollisionShape::MakeCapsule(18.f, 62.f), Query, Scenery());
	};
	const FVector Side = FVector::VectorPlaneProject(Floor-Middle, Up).GetSafeNormal(UE_SMALL_NUMBER, -Who.Facing);
	const EAct Out = Round->bPlates ? EAct::PlateCarry : EAct::TrayCarry;
	// Not at the table at all, but caught at a door post on the way: back to the last corner they came round, and on from there. (They looked at the post for thirteen seconds, a plate in each hand.)
	static const bool bTries = FParse::Param(FCommandLine::Get(), TEXT("WaiterTries"));
	if (bTries && FVector::VectorPlaneProject(Site.ToWorld(Round->WayM.Last())-Floor, Up).SizeSquared() > 130.*130. && Round->Caught < 2)
	{
		++Round->Caught;
		int32 Leg = 0;
		double Best = 1.e18;
		for (int32 I = 0; I < Round->WayM.Num()-1; ++I)
		{
			if (const double Off = FMath::PointDistToSegmentSquared(Floor, Site.ToWorld(Round->WayM[I]), Site.ToWorld(Round->WayM[I+1])); Off < Best) { Best = Off; Leg = I; }
		}
		TArray<FVector> Route;
		for (int32 I = Leg; I < Round->WayM.Num(); ++I) { Route.Add(Site.ToWorld(Round->WayM[I])); }
		TArray<TPair<EAct, double>> There;
		if (Round->bPlates) { There = {{EAct::PlateSet, 7.}}; } else { There = {{EAct::TraySet, 4.4}, {EAct::TraySetBowl, 6.}}; }
		UE_LOG(LogTemp, Display, TEXT("[patrons] %s was caught on the way to the table, and goes on from the last corner"), *Who.GetName());
		const FVector Goal = Route.Last();
		Who.VisitRest = {Goal};
		Who.Begin(ASpaceNpc::EErrand::Browse, Goal, Round->bPlates ? 4.9 : 9.6, INDEX_NONE, &Route);
		Who.ErrandFace = Site.ToWorldDirection(Round->FaceM);
		FSpaceDailyLife::Duty(Who, Out, MoveTemp(There), Frame(Round->BoardM, Round->FaceM));
		return true;
	}
	const auto Go = [&](TArray<FVector>& Route, const FVector& FaceM, const FVector& AtM, TArray<TPair<EAct, double>>&& There, const double Stay)
	{
		const FVector Goal = Route.Last();
		Who.VisitRest = {Goal};
		Who.Begin(ASpaceNpc::EErrand::Browse, Goal, Stay, INDEX_NONE, &Route);
		Who.ErrandFace = Site.ToWorldDirection(FaceM);
		FSpaceDailyLife::Duty(Who, Out, MoveTemp(There), Frame(AtM, FaceM));
	};
	for (int32 I = 0; I < 20 && Round->Sides < 2; ++I)
	{
		const double Angle = (30.+15.*(I/2))*(I&1 ? -1. : 1.);
		const auto At = [&](const double Degrees, const double Off) { return Middle+Side.RotateAngleAxis(Degrees, Up)*Off; };
		FVector Ground;
		if (!Who.FloorUnder(At(Angle, 58.), Ground) || FMath::Abs((Ground-Floor).Dot(Up)) > 12.) { continue; }
		bool bFree = true;
		for (const auto& Slot : Plan->Places()[Round->Place].Slots) { bFree &= FVector::VectorPlaneProject(Site.ToWorld(Slot.Point)-Ground, Up).SizeSquared() > 43.*43.; }
		if (!bFree) { continue; }
		// Out, round at arm's length from the chairs, and in again.
		TArray<FVector> Route;
		FVector From = Floor;
		for (int32 Step = 0; Step <= FMath::CeilToInt32(FMath::Abs(Angle)/30.) && bFree; ++Step)
		{
			const FVector To = At(FMath::Sign(Angle)*FMath::Min(30.*Step, FMath::Abs(Angle)), 135.);
			bFree = Clear(From, To); Route.Add(To); From = To;
		}
		if (!bFree || !Clear(From, Ground)) { continue; }
		Route.Add(Ground);
		++Round->Sides;
		for (const FVector& Each : Route) { Round->WayM.Add(Metres(Each)); }
		// (Their hands reach as far over the board as they did from the first side.)
		Round->FaceM = Metres(Middle)-Metres(Ground);
		TArray<TPair<EAct, double>> There;
		if (Round->bPlates) { There = {{EAct::PlateSet, 7.}}; } else { There = {{EAct::TraySet, 4.4}, {EAct::TraySetBowl, 6.}}; }
		UE_LOG(LogTemp, Display, TEXT("[patrons] %s goes round to another side of the table, %.0f degrees on"), *Who.GetName(), Angle);
		Go(Route, Round->FaceM, Round->BoardM, MoveTemp(There), Round->bPlates ? 6.6 : 9.6);
		return true;
	}
	// Nowhere to stand right: back with it, by the way they came.
	const auto& Home = Plan->Places()[Round->Place].Slots[Round->HomeSlot];
	TArray<FVector> Route;
	for (int32 I = Round->WayM.Num()-2; I >= 0; --I) { Route.Add(Site.ToWorld(Round->WayM[I])); }
	Route.Add(Site.ToWorld(Round->StandM));
	Round->bAtTable = false; Round->bKnown = false; Round->Sides = 0;
	UE_LOG(LogTemp, Display, TEXT("[patrons] %s finds no side of the table to stand at, and takes it back"), *Who.GetName());
	Go(Route, Home.Facing, Round->CounterM, {{Round->bPlates ? EAct::PlateSet : EAct::TraySet, 5.}}, 6.);
	return true;
}

void FSpaceQuarterPatrons::EndRound(ASpaceSite& Site, FRound& Round)
{
	if (ASpaceNpc* Who = Round.Who.Get())
	{
		FSpaceDailyLife::Duty(*Who, SpaceDaily::EAct::None, {}, {});
		Who->VisitRest.Reset();
	}
	if (Round.Claim != INDEX_NONE) { Site.SmartObjects().ReleaseClaim(Round.Claim, Round.Claimant); }
	Round.Claim = INDEX_NONE;
	Round.Who = nullptr;
}

void FSpaceQuarterPatrons::UpdateRounds(ASpaceSite& Site, const FVector& Eye, const FVector& Ahead, const bool bArrived)
{
	using namespace SpaceQuarterServers;
	static const bool bOff = FParse::Param(FCommandLine::Get(), TEXT("PriorServers"));
	if (bOff || !Site.PassageWalks()) { return; }
	for (int32 I = Rounds.Num()-1; I >= 0; --I)
	{
		ASpaceNpc* Who = Rounds[I].Who.Get();
		if (Who && (Who->bCrew || Who->IsOutOfIt() || !Here.Contains(Who))) { Who = nullptr; }
		if (!Who) { EndRound(Site, Rounds[I]); Rounds.RemoveAtSwap(I); }
	}
	for (FRound& Each : Rounds)
	{
		ASpaceNpc& Who = *Each.Who.Get();
		if (!Who.Daily) { continue; }
		const FVector Counter = Site.ToWorld(Each.CounterM), Stand = Site.ToWorld(Each.StandM);
		const double Off = FVector::Dist(Who.FloorAt, Stand);
		// The kitchen stands the next table's order on the counter while they are out with this one, and when nobody looks.
		static const bool bPriorPass = FParse::Param(FCommandLine::Get(), TEXT("PriorPass"));
		const bool bLooked = (Counter-Eye).GetSafeNormal().Dot(Ahead) > .45 && FVector::DistSquared(Counter, Eye) < FMath::Square(3000.);
		if (((Each.bAtTable && Off > 250.) || Each.Waits > 0) && Each.bAside && !bLooked && !bPriorPass)
		{
			const FVector Face = Site.ToWorldDirection(Plan->Places()[Each.Place].Slots[Each.HomeSlot].Facing);
			if (FSpaceDailyLife::LayOut(Who, (Each.Waits > 0 ? Each.bPlates : Each.bNextPlates) ? EAct::PlateTake : EAct::TrayTake, FTransform(FRotationMatrix::MakeFromXZ(Face, Site.GetActorUpVector()).ToQuat(), Counter)))
			{
				UE_LOG(LogTemp, Display, TEXT("[patrons] %s: %s ready on the counter"), *Who.GetName(), (Each.Waits > 0 ? Each.bPlates : Each.bNextPlates) ? TEXT("two plates stand") : TEXT("a tray stands"));
				if (Each.Waits > 0 && Who.bThere) { Who.ErrandFor = FMath::Min(Who.ErrandFor, .8+1.6*Who.Chance()); }
			}
		}
		if (!Each.bAtTable && !Who.bThere && Off < 420. && !Each.bAsked && !bPriorPass) { Each.bAsked = true; FSpaceDailyLife::MakeWay(Who, Stand); }
		// (And at the table, before they get there.)
		static const bool bPriorDuty = FParse::Param(FCommandLine::Get(), TEXT("PriorDutyBeside"));
		if (Each.bAtTable && !Who.bThere && !Each.bAsked && !bPriorDuty && FVector::DistSquared(Who.FloorAt, Who.ErrandAt) < 420.*420.) { Each.bAsked = true; FSpaceDailyLife::MakeWay(Who, Who.ErrandAt); }
	}
	if (Rounds.Num() >= Most) { return; }
	const auto& Walks = *Site.PassageWalks();
	Link(Walks);
	const double Now = Site.GetWorld()->GetTimeSeconds();
	const FVector Up = Site.GetActorUpVector();
	for (const bool bTea : {true, false}) for (const FStop& Stop : Stops)
	{
		if (Stop.Use != EUse::Customer || Rounds.Num() >= Most) { continue; }
		const auto& Place = Plan->Places()[Stop.Place];
		// (The plan's cafes are tables only: they are served from whatever counter stands by them.)
		// (A kitchen or a tea stall before any other counter, and those only right beside the tables: half of them are workshops.)
		const bool bKitchen = Place.Kind == TEXT("tea") || Place.Kind == TEXT("noodle") || Place.Kind == TEXT("night") || Place.Kind == TEXT("pastry");
		if (bTea ? !bKitchen : Place.Kind != TEXT("counter")) { continue; }
		const FVector Ray = Site.ToWorld(Stop.EntryM)-Eye;
		const double Metres = Ray.Size()*.01;
		const bool bAnyway = bArrived || bCalled;
		const auto Refuse = [&](const TCHAR* Why) { ++Refused.FindOrAdd(Why); };
		if (Metres > 45.) { continue; }
		if (Metres < (bAnyway ? 2.5 : 6.)) { Refuse(TEXT("counter too close to the eye")); continue; }
		if (!bAnyway && Metres < 34. && Ray.GetSafeNormal().Dot(Ahead) > .3) { Refuse(TEXT("counter in plain sight")); continue; }
		if (const double* When = NoRound.Find(Stop.Slot); When && Now < *When) { Refuse(TEXT("tried a moment ago")); continue; }
		if (!Free(Site, Stop)) { Refuse(TEXT("somebody at that counter")); continue; }
		if (Rounds.ContainsByPredicate([&](const FRound& Each) { return FVector::DistSquared(Plan->Places()[Each.Place].Slots[Each.HomeSlot].Point, Stop.EntryM) < 100.; })) { continue; }
		const int32 Slot = Place.Slots.IndexOfByPredicate([&](const auto& Each) { return Each.Use == EUse::Customer && Each.Approach.Equals(Stop.EntryM, .02); });
		if (Slot == INDEX_NONE) { continue; }
		double Closest = 0.;
		if (TablesNear(Stop.EntryM, &Closest) < 2 || (!bTea && Closest > 9.) || NodeNear(Walks, Stop.EntryM) == INDEX_NONE) { Refuse(TEXT("no cafe by that counter")); NoRound.Add(Stop.Slot, Now+600.); continue; }
		NoRound.Add(Stop.Slot, Now+(bCalled ? 3. : 90.));
		const auto& Home = Place.Slots[Slot];
		FVector At = Site.ToWorld(Home.Point);
		const FVector Face = Site.ToWorldDirection(Home.Facing);
		// The counter's own top, from where the customer stands.
		double High = 0., Edge = 0., Along = 0.;
		FString Why;
		if (!CounterTop(*Site.GetWorld(), At, Face, Up, High, Edge, Along, bCalled ? &Why : nullptr))
		{
			Refuse(TEXT("no top on that counter"));
			if (bCalled) { UE_LOG(LogTemp, Display, TEXT("[patrons] no top to set a tray on at %s:%s"), *Place.Id, *Why); }
			continue;
		}
		// (Where the customer's place is a step short of it, the waiter goes right up to it.)
		const double Nearer = FMath::Max(0., Edge-27.); // (close enough to reach over it upright)
		At += Face*Nearer; Edge -= Nearer;
		const uint32 Looks = (static_cast<uint32>(Stop.Slot)+static_cast<uint32>(Now/420.)*911u+77u)*2654435761u;
		ASpaceNpc* Person = Site.GetWorld()->SpawnActor<ASpaceNpc>();
		if (!Person) { return; }
		Person->Stand(TEXT("merchant"), Looks, At, Face, Up, -1, true);
		Person->Settle(&Site, -1, true);
		if (Person->SmartClaimantId <= 0) { Person->SmartClaimantId = 51000000+Stop.Slot; }
		// (New here, they count as out of sight, and out of sight the only floor is the bare land under the paving: no table had one.)
		Person->NearCm = Metres*100.;
		FSpaceSmartObjectClaim Claim;
		FRound Round;
		Round.Who = Person; Round.Place = Stop.Place; Round.HomeSlot = Slot;
		if (!Site.SmartObjects().ClaimSlotById(Stop.Slot, Person->SmartClaimantId, Claim, false)) { Refuse(TEXT("counter could not be claimed")); Person->Destroy(); continue; }
		Round.Claim = Claim.ClaimHandle; Round.Claimant = Person->SmartClaimantId;
		FVector Board = At+(Up^Face)*Along*.6+Face*(Edge+14.)+Up*High;
		static const bool bPriorOrder = FParse::Param(FCommandLine::Get(), TEXT("PriorOrder"));
		for (const double Shift : {0., 16., 32., -16., -32., 48., -48.})
		{
			if (!RoomBeside(*Site.GetWorld(), Board+(Up^Face)*Shift, Face, Up)) { continue; }
			if (bPriorOrder && (Shift < -20. || Shift > 40.)) { continue; }
			Round.bAside = true; At += (Up^Face)*Shift; Board += (Up^Face)*Shift; break;
		}
		if (!Round.bAside && !bPriorOrder)
		{
			// (Nowhere for the next order to stand: nobody is served from here.)
			Refuse(TEXT("no room beside for the next order")); NoRound.Add(Stop.Slot, Now+600.);
			Site.SmartObjects().ReleaseClaim(Claim.ClaimHandle, Person->SmartClaimantId);
			Person->Destroy();
			continue;
		}
		Round.StandM = Site.SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(At), true);
		Round.CounterM = Site.SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(Board), true);
		FRound Trial = Round;
		if (!FindTable(Site, Trial, *Person))
		{
			UE_LOG(LogTemp, Display, TEXT("[patrons] no table within reach of %s for a waiter"), *Place.Id);
			Site.SmartObjects().ReleaseClaim(Claim.ClaimHandle, Person->SmartClaimantId);
			Person->Destroy();
			continue;
		}
		Site.People.Add(Person);
		Here.Add(Person);
		Person->VisitRest = {At};
		Person->Errand = ASpaceNpc::EErrand::Browse;
		Person->ErrandAt = At; Person->ErrandFace = Face; Person->ErrandFor = 3.2+Person->Chance()*3.; Person->bThere = true;
		FSpaceDailyLife::Duty(*Person, EAct::TrayCarry, {{bCalled ? EAct::BarWait : EAct::TrayTake, bCalled ? 1.e4 : 9.}}, FTransform(FRotationMatrix::MakeFromXZ(Face, Up).ToQuat(), Board));
		UE_LOG(LogTemp, Display, TEXT("[patrons] a waiter at %s, first table %.0f m off, counter %.0f cm high %.0f cm ahead, %s"), *Place.Id, FVector::Dist(Trial.TableM, Home.Point), High, Edge, Round.bAside ? TEXT("room for the next order") : TEXT("no room beside"));
		Round.WayM = Trial.WayM; Round.TableM = Trial.TableM; Round.FaceM = Trial.FaceM; Round.BoardM = Trial.BoardM; Round.bKnown = true;
		if (bCalled) { Seat(Site, Round); }
		Rounds.Add(MoveTemp(Round));
	}
}

void FSpaceQuarterPatrons::Seat(ASpaceSite& Site, const FRound& Round)
{
	const FVector Up = Site.GetActorUpVector();
	int32 Sits = 0;
	for (const FStop& Stop : Stops)
	{
		FSpaceSmartObjectClaim Info;
		if (Stop.Use != SpaceQuarterServers::EUse::Seat || !Site.SmartObjects().GetSlotInfo(Stop.Slot, Info) || !Info.bHasSeatHip) { continue; }
		if (FVector::VectorPlaneProject(Info.SeatHipWorldCm-Site.ToWorld(Round.TableM), Up).SizeSquared() > 190.*190. || Sits >= 2) { continue; }
		if (Info.ClaimHandle != INDEX_NONE) { ++Sits; continue; }
		const uint32 Looks = (static_cast<uint32>(Stop.Slot)+577u)*2654435761u;
		ASpaceNpc* Person = Site.GetWorld()->SpawnActor<ASpaceNpc>();
		if (!Person) { break; }
		Person->Stand(Sits ? TEXT("citizen") : TEXT("traveller"), Looks, Info.EntryStandWorldCm, Info.FacingWorld, Up, -1, true);
		Person->Settle(&Site, -1, true);
		if (!Person->OccupySmartSlotImmediate(Stop.Slot, 240.)) { ++Refused.FindOrAdd(TEXT("guest: seat not to be had")); Person->Destroy(); continue; }
		Person->bOnWalks = true;
		Site.People.Add(Person); Here.Add(Person);
		++Sits;
	}
	UE_LOG(LogTemp, Display, TEXT("[patrons] %d guests at the waiter's table"), Sits);
}

void FSpaceQuarterPatrons::HoldRounds(ASpaceSite& Site) const
{
	for (const FRound& Round : Rounds)
	{
		ASpaceNpc* Who = Round.Who.Get();
		if (!Who || Round.Laps > 0 || Round.bAtTable) { continue; }
		Who->ErrandFor = FMath::Max(Who->ErrandFor, 1.2);
		const FVector Face = Site.ToWorldDirection(Plan->Places()[Round.Place].Slots[Round.HomeSlot].Facing);
		if (Round.bAside) { FSpaceDailyLife::LayOut(*Who, SpaceDaily::EAct::TrayTake, FTransform(FRotationMatrix::MakeFromXZ(Face, Site.GetActorUpVector()).ToQuat(), Site.ToWorld(Round.CounterM))); }
	}
}

void FSpaceQuarterPatrons::StartRounds() const
{
	for (const FRound& Round : Rounds)
	{
		ASpaceNpc* Who = Round.Who.Get();
		if (!Who || !Who->Daily || !Who->Site || Round.Laps > 0 || Round.bAtTable) { continue; }
		const ASpaceSite& Site = *Who->Site;
		const FVector Face = Site.ToWorldDirection(Plan->Places()[Round.Place].Slots[Round.HomeSlot].Facing);
		Who->ErrandFor = 2.4+3.2;
		FSpaceDailyLife::Duty(*Who, SpaceDaily::EAct::TrayCarry, {{SpaceDaily::EAct::BarWait, 2.4}, {SpaceDaily::EAct::TrayTake, 3.4}},
			FTransform(FRotationMatrix::MakeFromXZ(Face, Site.GetActorUpVector()).ToQuat(), Site.ToWorld(Round.CounterM)));
	}
}

bool FSpaceQuarterPatrons::RoundPlan(const ASpaceSite& Site, FVector& From, FVector& To, FVector& Board) const
{
	// (Of the same one that Waiter() names.)
	const FRound* Round = Rounds.FindByPredicate([](const FRound& Each) { return Each.Who.IsValid(); });
	if (!Round || Round->WayM.IsEmpty()) { return false; }
	From = Site.ToWorld(Round->StandM); To = Site.ToWorld(Round->WayM.Last()); Board = Site.ToWorld(Round->BoardM);
	return true;
}

FString FSpaceQuarterPatrons::Refusals() const
{
	FString Out = Rounds.IsEmpty() ? TEXT("no round;") : FString::Printf(TEXT("%d rounds;"), Rounds.Num());
	for (const auto& One : Refused) { if (One.Value > 0) { Out += FString::Printf(TEXT(" %s %d,"), *One.Key, One.Value); } }
	return Out;
}

ASpaceNpc* FSpaceQuarterPatrons::Waiter(int32& Laps) const
{
	for (const FRound& Round : Rounds) { if (ASpaceNpc* Who = Round.Who.Get()) { Laps = Round.Laps; return Who; } }
	return nullptr;
}
