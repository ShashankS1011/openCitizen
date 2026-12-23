#include "SpaceQuarterWalks.h"

#include "Camera/PlayerCameraManager.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "SpaceMeridianRenewal.h"
#include "SpaceSite.h"

namespace SpaceQuarterVisitors
{
	constexpr double CellWidth = 80.; // local metres
	constexpr int32 Limit = 12;

	static FIntPoint Cell(const FVector& P)
	{
		return FIntPoint(FMath::FloorToInt(P.X / CellWidth), FMath::FloorToInt(P.Y / CellWidth));
	}

	static FIntPoint Pair(int32 A, int32 B)
	{
		return FIntPoint(FMath::Min(A,B), FMath::Max(A,B));
	}
}

bool FSpaceQuarterWalks::ReadVisits(const TSharedPtr<FJsonObject>& Network)
{
	using namespace SpaceQuarterVisitors;
	using SpaceMeridianRenewal::FRows;
	using SpaceMeridianRenewal::Index;
	const FRows *Stands = nullptr, *Visits = nullptr;
	if (!Network->TryGetArrayField(TEXT("market"),Stands) ||
		!Network->TryGetArrayField(TEXT("trips"),Visits)) { return false; }
	TSet<int32> Destinations;
	Destinations.Append(Doors);
	for (int32 Id : Upper)
	{
		if (Destinations.Contains(Id)) { return false; }
		Destinations.Add(Id);
	}
	for (const auto& Stand : *Stands)
	{
		int32 Id = INDEX_NONE;
		if (!Index(Stand,Id) || !Points.IsValidIndex(Id) || Market.Contains(Id)) { return false; }
		Market.Add(Id);
		Destinations.Add(Id);
	}
	TSet<FIntPoint> Links, Pairs;
	Links.Append(Edges);
	for (const auto& Visit : *Visits)
	{
		const FRows* Row = nullptr;
		if (!Visit || !Visit->TryGetArray(Row) || Row->Num()<2 || Row->Num()>Points.Num()) { return false; }
		FTrip Trip;
		TSet<int32> Seen;
		double Length = 0.;
		for (const auto& Value : *Row)
		{
			int32 Node = INDEX_NONE;
			if (!Index(Value,Node) || !Points.IsValidIndex(Node) || Seen.Contains(Node)) { return false; }
			if (!Trip.Nodes.IsEmpty())
			{
				const int32 From = Trip.Nodes.Last();
				if (!Links.Contains(Pair(From,Node))) { return false; }
				const FVector Span = Points[Node]-Points[From];
				const double Step = Span.Size();
				if (FMath::Abs(Span.Z)>FMath::Max(.171,Step*.24+.001)) { return false; }
				Length += Step;
			}
			Trip.Nodes.Add(Node);
			Seen.Add(Node);
		}
		const int32 A = Trip.Nodes[0], B = Trip.Nodes.Last();
		if (A>=B || !Destinations.Contains(A) || !Destinations.Contains(B) ||
			Pairs.Contains(Pair(A,B)) || Length < 11.99 || Length > 84.01) { return false; }
		Pairs.Add(Pair(A,B));
		Departures.FindOrAdd(A).Add(Trips.Num());
		Departures.FindOrAdd(B).Add(Trips.Num());
		Trips.Add(MoveTemp(Trip));
	}
	return true;
}

void FSpaceQuarterWalks::Open(uint32 Seed)
{
	StreetSeed = Seed ^ 0xE39B9C81u;
	Visitors.Reset();
	PreviousFeet.Reset();
	Walking.Reset();
	Retired.Reset();
	ByCell.Reset();
	LastEye.Reset();
	// Pick the initial point by distance. Sampling by knot number otherwise
	// puts almost everybody on the most densely sampled ramps and door sills.
	for (int32 Id=0; Id<Trips.Num(); ++Id)
	{
		FTrip& Trip = Trips[Id];
		const TArray<int32>& Nodes = Trip.Nodes;
		double Length = 0.;
		for (int32 I=1; I<Nodes.Num(); ++I)
		{
			Length += FVector::Dist(Points[Nodes[I-1]],Points[Nodes[I]]);
		}
		double At = Length * FRandomStream(StreetSeed + Id).FRandRange(.19f,.81f);
		for (int32 I=1; I<Nodes.Num(); ++I)
		{
			const FVector& A = Points[Nodes[I-1]];
			const FVector& B = Points[Nodes[I]];
			const double Leg = FVector::Dist(A,B);
			if (Leg >= At && Leg > 0.)
			{
				Trip.Leg = I-1;
				Trip.StartM = FMath::Lerp(A,B,At/Leg);
				ByCell.FindOrAdd(SpaceQuarterVisitors::Cell(Trip.StartM)).Add(Id);
				break;
			}
			At -= Leg;
		}
	}
	bOpen = !ByCell.IsEmpty();
}

bool FSpaceQuarterWalks::NextVisit(ASpaceNpc& Person) const
{
	if (!bOpen || !Person.Site || !Trips.IsValidIndex(Person.VisitHome) ||
		Person.InFocus() || Person.InStreetTalk() || Person.OnNeighbourWalk() || Person.IsOutOfIt() ||
		Person.ShipAboard() || Person.Mood != ASpaceNpc::EMood::Calm) { return false; }
	int32 Id = Person.VisitHome;
	bool bForward = false;
	const bool bStarting = Person.VisitGoal == INDEX_NONE;
	if (bStarting)
	{
		bForward = Person.Chance() < .5;
	}
	else
	{
		const TArray<int32>* Choices = Departures.Find(Person.VisitGoal);
		if (!Choices || Choices->IsEmpty()) { return false; }
		// A pursuit or player invitation can take somebody off the measured
		// line. Let the regular navigator take over there instead of cutting
		// straight to the next shop through a wall.
		if (FVector::Dist(Person.Feet(),Person.Site->ToWorld(Points[Person.VisitGoal]))>60.) { return false; }
		int32 Pick = FMath::Min(Choices->Num()-1, int32(Person.Chance()*Choices->Num()));
		if ((*Choices)[Pick] == Person.VisitTrip) { Pick = (Pick+1)%Choices->Num(); }
		Id = (*Choices)[Pick];
		bForward = Trips[Id].Nodes[0] == Person.VisitGoal;
	}
	const FTrip& Trip = Trips[Id];
	const auto& Nodes = Trip.Nodes;
	const int32 Start = bStarting ? (bForward ? Trip.Leg+1 : Trip.Leg) : (bForward ? 1 : Nodes.Num()-2);
	TArray<FVector> Route;
	for (int32 I=Start; Nodes.IsValidIndex(I); I+=bForward ? 1 : -1)
	{
		Route.Add(Person.Site->ToWorld(Points[Nodes[I]]));
	}
	const FVector Goal = Route.Last();
	Person.VisitTrip = Id;
	Person.VisitGoal = bForward ? Nodes.Last() : Nodes[0];
	const double Pause = (Market.Contains(Person.VisitGoal) ? 6. : 2.) + Person.Chance()*6.;
	Person.Begin(ASpaceNpc::EErrand::Browse,Goal,Pause,INDEX_NONE,&Route);
	return true;
}

void FSpaceQuarterWalks::UpdateVisitors(ASpaceSite& Site)
{
	using namespace SpaceQuarterVisitors;
	if (!bOpen || Site.IsHidden() || ASpaceNpc::AreNpcsDisabled() || !Site.GetWorld()) { return; }
	const APlayerController* PC = Site.GetWorld()->GetFirstPlayerController();
	if (!PC || !PC->PlayerCameraManager) { return; }
	const FVector Eye = PC->PlayerCameraManager->GetCameraLocation();
	const FVector Forward = PC->PlayerCameraManager->GetCameraRotation().Vector();
	const FVector Local = Site.SiteMetersFromLocalCm(Site.GetActorTransform().InverseTransformPositionNoScale(Eye),true);
	const bool bArrived = !LastEye.IsSet() || FVector::DistSquared(Eye,LastEye.GetValue())>8000.*8000.;
	LastEye = Eye;
	TSet<int32> Present;
	Walking.Reset();
	TMap<int32,FVector> Now;
	for (int32 I=Visitors.Num()-1; I>=0; --I)
	{
		ASpaceNpc* Person = Visitors[I].Get();
		if (!Person) { Visitors.RemoveAtSwap(I); continue; }
		// The existing population owns the actor. Never reclaim or respawn
		// someone recruited, injured or transferred to another site.
		if (Person->Site != &Site || Person->bCrew || Person->bDismissed || Person->IsOutOfIt() || Person->ShipAboard())
		{
			Retired.Add(Person->VisitHome);
			Visitors.RemoveAtSwap(I);
			continue;
		}
		if (FVector::DistSquared(Eye,Person->Feet())>12000.*12000. &&
			Person->Mood == ASpaceNpc::EMood::Calm && !Person->InFocus() && !Person->InStreetTalk() &&
			!Person->OnNeighbourWalk() && !Person->bHasSmartClaim && !Person->IsAway())
		{
			Site.People.RemoveSingle(Person);
			Visitors.RemoveAtSwap(I);
			Person->Destroy();
			continue;
		}
		Present.Add(Person->VisitHome);
		const FVector Feet = Site.GetActorTransform().InverseTransformPositionNoScale(Person->Feet());
		if (const auto* Previous = PreviousFeet.Find(Person->VisitHome))
		{
			// Observe real movement in the site's frame. Having a destination
			// alone doesn't prove that a pedestrian can actually take a step.
			const double Travel = FVector::Dist2D(*Previous, Feet);
			if (Travel >= 9. && Travel <= 300.) { Walking.Add(Person->VisitHome); }
		}
		Now.Add(Person->VisitHome,Feet);
	}
	PreviousFeet = MoveTemp(Now);
	if (Visitors.Num()>=Limit) { return; }
	struct FNearby { double Rank; int32 Id; };
	TArray<FNearby> Nearby;
	const FIntPoint Centre = Cell(Local);
	for (int32 X=-1; X<=1; ++X)
	for (int32 Y=-1; Y<=1; ++Y)
	{
		const auto* CellTrips = ByCell.Find(Centre+FIntPoint(X,Y));
		if (!CellTrips) { continue; }
		for (int32 Id : *CellTrips)
		{
			if (Present.Contains(Id) || Retired.Contains(Id) || FMath::Abs(Trips[Id].StartM.Z-Local.Z)>7.) { continue; }
			const FVector Ray = Site.ToWorld(Trips[Id].StartM)-Eye;
			const double Metres = Ray.Size()*.01;
			if (Metres>76. || Metres<5.) { continue; }
			const double Facing = FVector::DotProduct(Ray.GetSafeNormal(), Forward);
			if (!bArrived && Metres<26. && Facing>.4) { continue; }
			Nearby.Add({FMath::Abs(18.-Metres)-Facing*19.,Id});
		}
	}
	Nearby.Sort([](const FNearby& A,const FNearby& B){ return A.Rank<B.Rank; });
	int32 Allow = bArrived ? 8 : 2;
	int32 Checked = 0;
	for (const FNearby& Candidate : Nearby)
	{
		if (++Checked>16 || Visitors.Num()>=Limit || Allow<=0) { break; }
		const int32 Id = Candidate.Id;
		const FTrip& Trip = Trips[Id];
		const FVector Start = Site.ToWorld(Trip.StartM);
		FVector Safe;
		if (!Site.ValidateAndSnapSpawnFloor(Start,Safe,false,true) || FVector::DistSquared(Safe,Start)>22.*22.) { continue; }
		if (Site.People.ContainsByPredicate([&Safe](const TObjectPtr<AActor>& Actor)
			{
				const ASpaceNpc* Other = Cast<ASpaceNpc>(Actor.Get());
				return IsValid(Other) && FVector::DistSquared(Safe,Other->Feet()) < 155.*155.;
			})) { continue; }
		// Most people walking across the ward are locals. Take the role
		// from different bits than the outfit cut and street colour.
		static const TCHAR* Roles[] = {
			TEXT("citizen"), TEXT("worker"), TEXT("traveller"), TEXT("merchant"), TEXT("citizen"), TEXT("traveller"),
			TEXT("worker"), TEXT("citizen"), TEXT("traveller"), TEXT("citizen"), TEXT("worker"), TEXT("mechanic"),
			TEXT("citizen"), TEXT("worker"), TEXT("traveller"), TEXT("pilot"), TEXT("citizen"), TEXT("worker"),
			TEXT("traveller"), TEXT("citizen"), TEXT("merchant"), TEXT("citizen"), TEXT("traveller"), TEXT("citizen")};
		const uint32 Looks = StreetSeed + uint32(Id)*2654435761u;
		const FVector Heading = (Site.ToWorld(Points[Trip.Nodes[Trip.Leg+1]])-Start).GetSafeNormal();
		ASpaceNpc* Person = Site.GetWorld()->SpawnActor<ASpaceNpc>();
		if (!Person) { break; }
		Person->Stand(Roles[(Looks>>12)%UE_ARRAY_COUNT(Roles)],Looks,Safe,Heading,Site.GetActorUpVector(),-1,true);
		Person->Settle(&Site,-1,true);
		Person->VisitHome = Id;
		Site.People.Add(Person);
		Visitors.Add(Person);
		NextVisit(*Person);
		--Allow;
	}
}

int32 FSpaceQuarterWalks::VisitorsNear(const FVector& Eye, double RangeCm, int32& Moving, int32& Dressed) const
{
	Moving = 0;
	Dressed = 0;
	int32 Count = 0;
	for (const auto& Handle : Visitors)
	{
		const ASpaceNpc* P = Handle.Get();
		if (!P || FVector::DistSquared(Eye,P->Feet())>RangeCm*RangeCm) { continue; }
		++Count;
		Moving += Walking.Contains(P->VisitHome);
		Dressed += P->HasAppearance() && !P->IsHidden();
	}
	return Count;
}
