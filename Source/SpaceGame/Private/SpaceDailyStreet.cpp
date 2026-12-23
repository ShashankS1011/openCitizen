#include "SpaceDailyStreet.h"

#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceDailyLife.h"
#include "SpaceQuarterWalks.h"
#include "SpaceSite.h"
#include "SpaceStreetcar.h"

/** What people say to one another in passing (SpaceNpcLife.cpp). */
const TCHAR* SpacePassingWords(int32 Topic, int32 Line);

namespace
{
	constexpr double Apart = 104.; // from one to the other, talking
	constexpr double MeetCm = 330.;
}

TArray<TSharedPtr<FSpaceDailyStreet::FGroup>>& FSpaceDailyStreet::Groups() { static TArray<TSharedPtr<FGroup>> All; return All; }

/** Free to stop: on their way somewhere, on foot, and nobody waiting for them. */
bool FSpaceDailyStreet::May(const ASpaceNpc& Who)
{
	return Who.Daily && !Who.bThere && !Who.bHasSmartClaim && !Who.bFighter && !Who.bGunShown && !Who.bCrew && !Who.bDismissed && !Who.Berth && !Who.bStreetcarDriver && Who.Sitting < .02 && Who.Crouch < .02
		&& Who.Mood == ASpaceNpc::EMood::Calm && !Who.IsOutOfIt() && !Who.InFocus() && !Who.InStreetTalk() && !Who.OnNeighbourWalk() && !Who.ChatWith.IsValid() && Who.Pause <= 0.
		&& (Who.Errand == ASpaceNpc::EErrand::Browse || Who.Errand == ASpaceNpc::EErrand::Stroll) && !Who.Way.IsEmpty() && Who.HasAppearance() && !Who.Daily->OnDuty() && !Who.Daily->Company();
}

bool FSpaceDailyStreet::Clear(const ASpaceNpc& Who, const FVector& From, const FVector& To)
{
	const FVector Up = Who.Up;
	FCollisionQueryParams Query(SCENE_QUERY_STAT(StreetCompany), false, &Who);
	return !Who.GetWorld()->SweepTestByChannel(From+Up*96., To+Up*96., FQuat::FindBetweenNormals(FVector::UpVector, Up), ECC_Visibility, FCollisionShape::MakeCapsule(22.f, 62.f), Query);
}

bool FSpaceDailyStreet::Together(const ASpaceNpc& A, const ASpaceNpc& B)
{
	if (!A.Daily || !B.Daily || !A.Daily->Company() || !B.Daily->Company()) { return false; }
	return Groups().ContainsByPredicate([&](const TSharedPtr<FGroup>& G)
	{
		return G->Members.ContainsByPredicate([&](const FMember& M) { return M.Who == &A && !M.bGone; }) && G->Members.ContainsByPredicate([&](const FMember& M) { return M.Who == &B && !M.bGone; });
	});
}

void FSpaceDailyStreet::LetGo(FGroup& Group, FMember& Member)
{
	Member.bGone = true;
	ASpaceNpc* Who = Member.Who.Get();
	if (!Who) { return; }
	// (Only a companion of this group's making: a word they have fallen into since is their own.)
	for (const FMember& Other : Group.Members) { if (Other.Who.IsValid() && Who->ChatWith == Other.Who) { Who->ChatWith = nullptr; } }
	if (Who->Daily) { Who->Daily->Join(false, false, false); }
	if (Group.Kind == EKind::Rest)
	{
		if (Who->Daily) { Who->Daily->RestAt(FSpaceDailyLife::EWhere::None, {}, 0.); Who->Daily->bFriend = false; }
		if (ASpaceNpc* Friend = Group.Friend.Get())
		{
			if (Who->bBentToWork) { Who->bBentToWork = false; }
			if (Friend->ChatWith == Who) { Friend->ChatWith = nullptr; }
			if (Friend->Daily) { Friend->Daily->Join(false, false, false); }
		}
	}
}

void FSpaceDailyStreet::Part(FGroup& Group)
{
	for (FMember& Member : Group.Members) { if (!Member.bGone) { LetGo(Group, Member); } }
}

bool FSpaceDailyStreet::StepOver(ASpaceNpc& Who, const FVector& To)
{
	for (const TSharedPtr<FGroup>& Group : Groups())
	{
		if (!Group || !Group->Base.IsValid() || Group->Kind == EKind::Walk) { continue; }
		FMember* Me = Group->Members.FindByPredicate([&](const FMember& M) { return M.Who == &Who && !M.bGone; });
		if (!Me) { continue; }
		FVector Floor;
		if (!Me->bThere || !Clear(Who, Who.FloorAt, To) || !Who.FloorUnder(To, Floor) || FMath::Abs((Floor-To).Dot(Who.Up)) > 22.) { return false; }
		Me->Spot = Group->Base->GetComponentTransform().InverseTransformPosition(Floor); Me->bThere = false; Me->Stuck = 0.;
		return true;
	}
	return false;
}

/** Two make room for one more. */
bool FSpaceDailyStreet::Third(FGroup& Two, ASpaceNpc& Who)
{
	if (!Two.Base.IsValid() || Two.Members.Num() != 2) { return false; }
	FSpaceDailyLife& Life = *Who.Daily;
	const FTransform Ground = Two.Base->GetComponentTransform();
	const FVector Up = Who.Up;
	const auto Local = [&](const FVector& At) { return Ground.InverseTransformPosition(At); };
	const FVector A = Ground.TransformPosition(Two.Members[0].Spot), B = Ground.TransformPosition(Two.Members[1].Spot), Middle = .5*(A+B);
	FVector Out = (Up^(B-A)).GetSafeNormal();
	if (Out.Dot(Who.FloorAt-Middle) < 0.) { Out = -Out; }
	const FVector Spot = Middle+Out*(.86*Apart);
	if (!Clear(Who, Who.FloorAt, Spot)) { return false; }
	FMember& New = Two.Members.AddDefaulted_GetRef();
	New.Who = &Who; New.Spot = Local(Spot); New.Leave = 2.4*Life.Chance();
	Two.Left += 4.+6.*Life.Chance();
	Life.Join(true, false, false);
	// The two open up for whoever comes: each a small step back and outwards, and one of the three will go before the others.
	static const bool bPriorOpen = FParse::Param(FCommandLine::Get(), TEXT("PriorOpen"));
	if (!bPriorOpen)
	{
		const FVector Along = (B-A).GetSafeNormal();
		for (int32 I = 0; I < 2; ++I)
		{
			ASpaceNpc* One = Two.Members[I].Who.Get();
			const FVector To = (I ? B : A)-Out*9.+Along*(I ? 9. : -9.);
			if (One && Clear(*One, One->FloorAt, To)) { Two.Members[I].Spot = Local(To); Two.Members[I].bThere = false; Two.Members[I].Stuck = 0.; }
		}
		if (Life.Chance() < .6) { Two.Early = 3.+.4*Two.Left*Life.Chance(); }
	}
	return true;
}

bool FSpaceDailyStreet::Gather(ASpaceNpc& A, ASpaceNpc& B, const double Seconds, const int32 Topic, const bool bOnTogether)
{
	USceneComponent* Base = A.Site ? A.Site->GetRootComponent() : nullptr;
	if (!Base || !A.Daily || !B.Daily) { return false; }
	TSharedPtr<FGroup> Group = MakeShared<FGroup>();
	Group->Base = Base; Group->Left = Seconds; Group->Topic = Topic; Group->bTogether = bOnTogether;
	for (ASpaceNpc* Each : {&A, &B})
	{
		FMember& Member = Group->Members.AddDefaulted_GetRef();
		Member.Who = Each; Member.Spot = Base->GetComponentTransform().InverseTransformPosition(Each->FloorAt); Member.bThere = true;
		Each->Daily->Join(true, false, false);
	}
	A.ChatWith = &B; B.ChatWith = &A;
	Groups().Add(Group);
	return true;
}

bool FSpaceDailyStreet::SideBySide(ASpaceNpc& A, ASpaceNpc& B, const double Seconds)
{
	USceneComponent* Base = A.Site ? A.Site->GetRootComponent() : nullptr;
	if (!Base || !A.Daily || !B.Daily) { return false; }
	TSharedPtr<FGroup> Group = MakeShared<FGroup>();
	Group->Kind = EKind::Walk; Group->Base = Base; Group->Left = Seconds;
	Group->Side = (B.FloorAt-A.FloorAt).Dot(A.Up^A.Facing) > 0. ? 78. : -78.;
	for (ASpaceNpc* Each : {&A, &B})
	{
		FMember& Member = Group->Members.AddDefaulted_GetRef();
		Member.Who = Each; Member.bThere = true;
		Each->Daily->Join(true, false, false);
	}
	Groups().Add(Group);
	return true;
}

bool FSpaceDailyStreet::JoinIn(ASpaceNpc& Who, const ASpaceNpc& With, const double Stays)
{
	const TSharedPtr<FGroup>* Talk = Groups().FindByPredicate([&](const TSharedPtr<FGroup>& G) { return G->Kind == EKind::Talk && G->Members.ContainsByPredicate([&](const FMember& M) { return M.Who == &With; }); });
	if (!Talk || !Who.Daily || !Third(**Talk, Who)) { return false; }
	(*Talk)->Early = 4.6; (*Talk)->Left = Stays+4.6;
	return true;
}

void FSpaceDailyStreet::Form(ASpaceNpc& Who)
{
	FSpaceDailyLife& Life = *Who.Daily;
	ASpaceSite* Site = Who.Site;
	USceneComponent* Base = Site ? Site->GetRootComponent() : nullptr;
	const auto Nodding = [](const ASpaceNpc& Each)
	{
		FSpaceSocialMicroEncounterView View;
		return FSpaceCivilianMicroBehaviorDirector::GetGlobalDirector().QueryMicroEncounterForNpc(Each.SmartClaimantId, View);
	};
	if (!Base || Nodding(Who) || (Site->Streetcars() && !Site->Streetcars()->ClearToPause(Who.FloorAt))) { return; }
	const FTransform Ground = Base->GetComponentTransform();
	const FVector Up = Who.Up;
	const auto Local = [&](const FVector& At) { return Ground.InverseTransformPosition(At); };

	// Somebody coming the other way, or crossing: a word. Not with everybody, and not again for a while.
	ASpaceNpc* Other = nullptr;
	double Nearest = MeetCm*MeetCm;
	for (AActor* Actor : Site->Folk())
	{
		ASpaceNpc* Each = Cast<ASpaceNpc>(Actor);
		if (!Each || Each == &Who || FMath::Abs((Each->FloorAt-Who.FloorAt).Dot(Up)) > 14.) { continue; }
		const double Gap = FVector::DistSquared(Each->FloorAt, Who.FloorAt);
		if (Gap >= Nearest) { continue; }
		// Three make a company; a fourth walks on.
		const TSharedPtr<FGroup>* Talk = Groups().FindByPredicate([&](const TSharedPtr<FGroup>& G)
			{ return G->Kind == EKind::Talk && G->Members.Num() == 2 && G->Left > 8. && G->Members.ContainsByPredicate([&](const FMember& M) { return M.Who == Each && M.bThere; }); });
		if (Talk && Life.Chance() < .12)
		{
			Third(**Talk, Who);
			return;
		}
		if (!May(*Each) || Nodding(*Each)) { continue; }
		Nearest = Gap; Other = Each;
	}
	// Once for each meeting, not once a second for as long as they are near.
	const bool bWord = Other && Life.Chance() < .17;
	if (Other && !bWord) { Life.StreetWait = 5.+5.*Life.Chance(); return; }
	if (Other && (!Site->Streetcars() || Site->Streetcars()->ClearToPause(Other->FloorAt)))
	{
		const FVector Middle = .5*(Who.FloorAt+Other->FloorAt);
		FVector Way = FVector::VectorPlaneProject(Other->FloorAt-Who.FloorAt, Up).GetSafeNormal(UE_SMALL_NUMBER, Who.Facing);
		const FVector Mine = Middle-Way*(.5*Apart), Theirs = Middle+Way*(.5*Apart);
		if (Clear(Who, Who.FloorAt, Mine) && Clear(*Other, Other->FloorAt, Theirs))
		{
			TSharedPtr<FGroup> Group = MakeShared<FGroup>();
			Group->Base = Base;
			Group->Left = 12.+20.*Life.Chance();
			Group->Topic = static_cast<int32>(Life.Chance()*97.);
			Group->Speaker = Life.Chance() < .5;
			// Going the same way, or persuaded to: they walk on together.
			const bool bSame = Who.StreetVelocity.GetSafeNormal().Dot(Other->StreetVelocity.GetSafeNormal()) > .5;
			Group->bTogether = Life.Chance() < (bSame ? .85 : .28);
			for (ASpaceNpc* Each : {&Who, Other})
			{
				FMember& Member = Group->Members.AddDefaulted_GetRef();
				Member.Who = Each; Member.Spot = Local(Each == &Who ? Mine : Theirs); Member.Leave = .2+1.5*Life.Chance();
				Each->Daily->Join(true, false, false);
			}
			Who.ChatWith = Other; Other->ChatWith = &Who;
			Groups().Add(Group);
			return;
		}
	}

	// Or they have had enough of standing.
	if (Life.Chance() < .05 && Seek(Who)) { return; }

	// Or something in a window. (Where the plan says there is a shop; the old markets have stops of their own.)
	if (!Site->PassageWalks() || Life.Chance() > .12) { return; }
	const FVector AtM = Site->SiteMetersFromLocalCm(Site->GetActorTransform().InverseTransformPositionNoScale(Who.FloorAt), true);
	TArray<int32> Near;
	Site->PassageWalks()->Activity.Nearby(AtM, 4.2, Near);
	for (const int32 Index : Near)
	{
		const auto& Place = Site->PassageWalks()->Activity.Places()[Index];
		const auto* Slot = Place.Slots.FindByPredicate([&](const auto& Each) { return Each.Use == FSpaceQuarterActivity::EUse::Customer || Each.Use == FSpaceQuarterActivity::EUse::Stand; });
		if (!Slot || FMath::Abs(Slot->Point.Z-AtM.Z) > .3) { continue; }
		const FVector Goods = Site->ToWorld(Slot->Point+Slot->Facing*.7);
		const FVector To = FVector::VectorPlaneProject(Goods-Who.FloorAt, Up);
		// From the side the customers come from.
		if (To.Size() < 120. || To.Size() > 480. || To.GetSafeNormal().Dot(Site->ToWorldDirection(Slot->Facing)) < .45) { continue; }
		// A step nearer, but out of the way of whoever is buying.
		const FVector Spot = Who.FloorAt+To.GetSafeNormal()*FMath::Clamp(To.Size()-190., 0., 110.);
		const bool bTaken = Groups().ContainsByPredicate([&](const TSharedPtr<FGroup>& G) { return G->Members.ContainsByPredicate([&](const FMember& M) { return FVector::DistSquared(Ground.TransformPosition(M.Spot), Spot) < 85.*85.; }); });
		if (bTaken || !Clear(Who, Who.FloorAt, Spot)) { continue; }
		TSharedPtr<FGroup> Group = MakeShared<FGroup>();
		Group->Kind = EKind::Shop; Group->Base = Base; Group->Focus = Local(Goods);
		Group->Left = 7.+16.*Life.Chance();
		FMember& Member = Group->Members.AddDefaulted_GetRef();
		Member.Who = &Who; Member.Spot = Local(Spot);
		Life.Join(true, false, true);
		Groups().Add(Group);
		return;
	}
}

bool FSpaceDailyStreet::Before(const ASpaceNpc& Who, FVector& At, const bool bGoods)
{
	for (const TSharedPtr<FGroup>& Group : Groups())
	{
		if (!Group->Base.IsValid() || (Group->Kind == EKind::Shop) != bGoods || Group->Kind == EKind::Rest) { continue; }
		if (!Group->Members.ContainsByPredicate([&](const FMember& M) { return M.Who == &Who && !M.bGone && (M.bThere || Group->Kind == EKind::Walk); })) { continue; }
		if (bGoods) { At = Group->Base->GetComponentTransform().TransformPosition(Group->Focus); return true; }
		FVector Middle = FVector::ZeroVector;
		int32 Count = 0;
		for (const FMember& Each : Group->Members) { if (Each.Who != &Who && !Each.bGone && Each.Who.IsValid()) { Middle += Each.Who->GetActorLocation(); ++Count; } }
		At = Count ? Middle/Count : At;
		return Count > 0 && Group->Kind == EKind::Talk;
	}
	return false;
}

bool FSpaceDailyStreet::StandWith(FGroup& Group, FMember& Me, ASpaceNpc& Who, const double Dt, double& Speed, FVector& Look)
{
	const FTransform Ground = Group.Base->GetComponentTransform();
	const FVector Up = Who.Up, Spot = Ground.TransformPosition(Me.Spot);
	FVector Middle = FVector::ZeroVector;
	int32 Count = 0;
	for (const FMember& Each : Group.Members) { if (&Each != &Me && !Each.bGone && Each.Who.IsValid()) { Middle += Each.Who->FloorAt; ++Count; } }
	Look = FVector::VectorPlaneProject((Group.Kind == EKind::Shop || !Count ? Ground.TransformPosition(Group.Focus) : Middle/Count)-Who.FloorAt, Up).GetSafeNormal(UE_SMALL_NUMBER, Who.Facing);
	Speed = 0.;
	if (!Me.bThere)
	{
		const FVector To = FVector::VectorPlaneProject(Spot-Who.FloorAt, Up);
		const double Far = To.Size();
		const double Pace = FMath::Min(Who.Pace*Who.GetActorScale3D().X, 26.+1.9*Far);
		const FVector Was = Who.FloorAt;
		if (Far > 6. && Me.Stuck < .4)
		{
			if (!Who.Advance(To/Far, FMath::Min(Pace, Far/FMath::Max(Dt, .001)), Dt)) { Me.Stuck += Dt; }
			Speed = FVector::VectorPlaneProject(Who.FloorAt-Was, Up).Size()/FMath::Max(Dt, .001);
			if (Far > 60.) { Look = To/Far; }
		}
		else
		{
			Me.bThere = true; Me.Spot = Ground.InverseTransformPosition(Who.FloorAt);
			// (How one greets here, now and then.)
			if (Group.Kind == EKind::Talk && Who.Daily && Group.Members.Num() == 2 && !Group.Pair.bMet && Who.Daily->Chance() < .2) { Who.Daily->Once(SpaceDaily::EAct::HandOnHeart, 1.3); }
		}
	}
	return true;
}

bool FSpaceDailyStreet::WalkWith(FGroup& Group, FMember& Me, ASpaceNpc& Who, const double Dt, double& Speed, FVector& Look)
{
	ASpaceNpc* Lead = Group.Members[0].Who.Get();
	const FVector Up = Who.Up;
	const FVector Way = FVector::VectorPlaneProject(Lead->StreetVelocity.Size() > 20. ? Lead->StreetVelocity : Lead->Facing, Up).GetSafeNormal(UE_SMALL_NUMBER, Lead->Facing);
	const FVector Right = Up^Way;
	const bool bStanding = Lead->StreetVelocity.Size() < 12.;
	Me.Behind = FMath::Max(0., Me.Behind-Dt);
	// Beside them; where that is too narrow, a step behind.
	const FVector Goal = Lead->FloorAt+(Me.Behind > 0. ? Way*-92.+Right*(.15*Group.Side) : Right*Group.Side+Way*(bStanding ? 14. : -4.));
	const FVector To = FVector::VectorPlaneProject(Goal-Who.FloorAt, Up);
	FVector Want = (bStanding ? FVector::ZeroVector : FVector::VectorPlaneProject(Lead->StreetVelocity, Up))+To*(bStanding ? 1.6 : 1.3);
	{
		// (Round the other to their own side, not through them.)
		const FVector Gap = FVector::VectorPlaneProject(Lead->FloorAt-Who.FloorAt, Up);
		const double Off = FMath::Max(Gap.Size(), 1.), Into = (Want-FVector::VectorPlaneProject(Lead->StreetVelocity, Up)).Dot(Gap/Off);
		if (Off < 72. && Into > 0.) { Want -= Gap/Off*Into; }
	}
	double Pace = FMath::Min(Want.Size(), 188.);
	Speed = 0.;
	if (bStanding && To.Size() < 16.) { Pace = 0.; }
	if (Pace > 14.)
	{
		const FVector Was = Who.FloorAt;
		FVector Ahead = Want.GetSafeNormal();
		FSpaceDailyLife::PassBy(Who, Ahead, Pace, Dt);
		Me.Stuck = Who.Advance(Ahead, Pace, Dt) ? 0. : Me.Stuck+Dt;
		if (Me.Stuck > .25) { Me.Behind = 3.; Me.Stuck = 0.; }
		Speed = FVector::VectorPlaneProject(Who.FloorAt-Was, Up).Size()/FMath::Max(Dt, .001);
	}
	const bool bStill = bStanding && Speed < 12.;
	const FVector Toward = (Lead->FloorAt-Who.FloorAt).GetSafeNormal();
	Look = bStill ? (Lead->ChatWith == &Who ? Toward : (Toward+Lead->Facing).GetSafeNormal(UE_SMALL_NUMBER, Lead->Facing)) : Speed > 30. ? Want.GetSafeNormal() : Way;
	return FVector::DistSquared(Who.FloorAt, Lead->FloorAt) < 700.*700.;
}

bool FSpaceDailyStreet::Tick(ASpaceNpc& Who, const double Dt, const bool bMayStop, double& Speed, FVector& Look)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStreetCompany")) || FParse::Param(FCommandLine::Get(), TEXT("PriorDaily"));
	if (bPrior || !Who.Daily || !Who.Site) { return false; }
	auto& All = Groups();
	int32 At = INDEX_NONE, Mine = INDEX_NONE;
	for (int32 I = All.Num()-1; I >= 0; --I)
	{
		FGroup& Group = *All[I];
		const bool bOver = !Group.Base.IsValid() || !Group.Members.ContainsByPredicate([](const FMember& M) { return !M.bGone && M.Who.IsValid(); });
		if (bOver) { All.RemoveAt(I); if (At > I) { --At; } continue; }
		const int32 Index = Group.Members.IndexOfByPredicate([&](const FMember& M) { return M.Who == &Who && !M.bGone; });
		if (Index != INDEX_NONE) { At = I; Mine = Index; }
	}
	if (At == INDEX_NONE)
	{
		Who.Daily->StreetWait -= Dt;
		if (!bMayStop || Who.Daily->StreetWait > 0. || FSpaceDailyLife::SeenCm(Who) > 7000. || !May(Who)) { return false; }
		Who.Daily->StreetWait = .7+.7*Who.Daily->Chance();
		// (Few stop to talk with the rain coming down on them.)
		if (Who.Daily->Wet() && Who.Daily->Chance() > .2) { Who.Daily->StreetWait = 6.+8.*Who.Daily->Chance(); return false; }
		Form(Who);
		return false;
	}
	const TSharedPtr<FGroup> Kept = All[At];
	FGroup& Group = *Kept;
	FMember& Me = Group.Members[Mine];
	// Whatever is more pressing ends it for everybody: an alarm, the player's word, a hurt.
	for (FMember& Each : Group.Members)
	{
		const ASpaceNpc* Person = Each.Who.Get();
		if (Each.bGone) { continue; }
		if (!Person || Person->Mood != ASpaceNpc::EMood::Calm || Person->IsOutOfIt() || Person->InFocus() || Person->InStreetTalk() || Person->OnNeighbourWalk() || Person->bCrew || Person->bDismissed || Person->IsAway())
		{
			Part(Group);
			return false;
		}
	}
	if (Group.Kind == EKind::Walk)
	{
		ASpaceNpc* Lead = Group.Members[0].Who.Get();
		if (Mine == 0) { return false; } // whoever leads goes their own way; the other keeps beside them
		Group.Left -= Dt;
		if (Group.Left <= 0. || Lead->bHasSmartClaim || Group.Members[0].bGone || !WalkWith(Group, Me, Who, Dt, Speed, Look))
		{
			Part(Group);
			// Their own way again, from where they are.
			Who.Way.Reset(); Who.Errand = ASpaceNpc::EErrand::None; Who.ErrandFor = 0.; Who.VisitRest.Reset(); Who.bThere = false;
			Who.bOnWalks |= Who.VisitHome != INDEX_NONE;
			return false;
		}
		const bool bStill = Speed < 12. && Lead->StreetVelocity.Size() < 12.;
		if (bStill && !Who.ChatWith.IsValid() && !Lead->ChatWith.IsValid()) { Who.ChatWith = Lead; }
		else if (!bStill && Who.ChatWith == Lead) { Who.ChatWith = nullptr; }
		if (Group.Seen != Who.GetWorld()->GetTimeSeconds())
		{
			Group.Seen = Who.GetWorld()->GetTimeSeconds();
			if ((Group.Turn -= Dt) <= 0.) { Group.Turn = 2.2+3.*Who.Daily->Chance(); Group.Speaker = 1-Group.Speaker; }
		}
		Who.Daily->Join(true, Group.Speaker == 1, false);
		Lead->Daily->Join(true, Group.Speaker == 0, false);
		return true;
	}
	if (Group.Kind == EKind::Rest) { return RestWith(Group, Me, Who, Dt, Speed, Look); }
	if (const double Now = Who.GetWorld()->GetTimeSeconds(); Group.Seen != Now)
	{
		// Once a frame, by whoever comes first.
		Group.Seen = Now;
		const bool bAll = !Group.Members.ContainsByPredicate([](const FMember& M) { return !M.bGone && !M.bThere; });
		if (bAll || Group.Left < 3.) { Group.Left -= Dt; }
		else { Group.Left -= .25*Dt; }
		if (Group.Kind == EKind::Talk && bAll && Group.Left > 1. && (Group.Turn -= Dt) <= 0.)
		{
			do { Group.Speaker = (Group.Speaker+1)%Group.Members.Num(); } while (Group.Members[Group.Speaker].bGone);
			Group.Turn = 3.6+2.4*Who.Daily->Chance();
			if (ASpaceNpc* Speaks = Group.Members[Group.Speaker].Who.Get(); Speaks && Speaks->NearCm < 1200.) { Speaks->Say(SpacePassingWords(Group.Topic+Group.Line/2, Group.Line%2), 700.); }
			++Group.Line;
		}
		int32 Here = 0;
		for (const FMember& Each : Group.Members) { Here += !Each.bGone; }
		if (Group.Kind == EKind::Talk && Here == 2 && bAll && Group.Left > 2.5)
		{
			// (The one who has the word begins it.)
			ASpaceNpc *One = nullptr, *Two = nullptr;
			for (FMember& Each : Group.Members) { if (!Each.bGone) { (One ? Two : One) = Each.Who.Get(); } }
			if (One && Two)
			{
				if (Group.Pair.Deed == EDeed::None) { const bool bSecond = Group.Members[Group.Speaker].Who == Two; Group.Pair.A = bSecond ? Two : One; Group.Pair.B = bSecond ? One : Two; }
				Deeds(Group.Pair, Dt);
				if (Group.Pair.Deed != EDeed::None) { Group.Left = FMath::Max(Group.Left, 3.); }
			}
		}
	}
	StandWith(Group, Me, Who, Dt, Speed, Look);
	const bool bTalk = Group.Kind == EKind::Talk;
	Who.Daily->Join(true, bTalk && Me.bThere && &Me == &Group.Members[FMath::Min(Group.Speaker, Group.Members.Num()-1)] && Group.Left > 0., !bTalk);
	if (bTalk && !Who.ChatWith.IsValid())
	{
		for (const FMember& Each : Group.Members) { if (&Each != &Me && !Each.bGone && Each.Who.IsValid()) { Who.ChatWith = Each.Who.Get(); break; } }
	}
	if (bTalk && Group.Members.Num() == 3 && &Me == &Group.Members[2] && Me.bThere && Group.Left < Group.Early)
	{
		// This one has somewhere to be. The two close up again and talk on.
		if (!Me.bWaved) { Me.bWaved = true; Me.Leave = 1.3; if (Who.Daily->FreeHands()) { Who.Daily->Once(SpaceDaily::EAct::Wave, 1.5); } else { Who.Daily->Nod(); } }
		if ((Me.Leave -= Dt) > 0.) { return true; }
		LetGo(Group, Me);
		ASpaceNpc *A = Group.Members[0].Who.Get(), *B = Group.Members[1].Who.Get();
		if (A && B && !Group.Members[0].bGone && !Group.Members[1].bGone)
		{
			const FTransform Ground = Group.Base->GetComponentTransform();
			const FVector Middle = .5*(A->FloorAt+B->FloorAt), Way = FVector::VectorPlaneProject(B->FloorAt-A->FloorAt, Who.Up).GetSafeNormal(UE_SMALL_NUMBER, A->Facing);
			Group.Members[0].Spot = Ground.InverseTransformPosition(Middle-Way*(.5*Apart)); Group.Members[1].Spot = Ground.InverseTransformPosition(Middle+Way*(.5*Apart));
			for (int32 I = 0; I < 2; ++I) { Group.Members[I].bThere = false; Group.Members[I].Stuck = 0.; }
			A->ChatWith = B; B->ChatWith = A;
			if (Group.Speaker == 2) { Group.Speaker = 0; }
			Group.Left = FMath::Max(Group.Left, 6.+8.*Who.Daily->Chance());
		}
		Who.Daily->StreetWait = 35.+40.*Who.Daily->Chance();
		return false;
	}
	if (Group.Left > 0.) { return true; }
	if (bTalk && Group.bTogether && Group.Members.Num() == 2 && !Group.Members[0].bGone && !Group.Members[1].bGone)
	{
		// On together, side by side: whoever is on the right of the way stays there.
		ASpaceNpc *A = Group.Members[0].Who.Get(), *B = Group.Members[1].Who.Get();
		A->ChatWith = B->ChatWith = nullptr;
		Group.Kind = EKind::Walk; Group.Left = 40.+60.*Who.Daily->Chance();
		const FVector Ahead = A->Way.IsEmpty() ? A->Facing : FVector::VectorPlaneProject(A->Way[0]-A->FloorAt, Who.Up).GetSafeNormal(UE_SMALL_NUMBER, A->Facing);
		Group.Side = (B->FloorAt-A->FloorAt).Dot(Who.Up^Ahead) > 0. ? 78. : -78.;
		return &Me != &Group.Members[0];
	}
	// They take their leave one after the other, some with a lift of the hand.
	Me.Leave -= Dt;
	if (bTalk && !Me.bWaved && Me.bThere)
	{
		Me.bWaved = true;
		if (Who.Daily->Chance() < .55) { Who.Daily->Once(SpaceDaily::EAct::Wave, 1.5); }
	}
	if (Me.Leave > 0.) { return true; }
	LetGo(Group, Me);
	for (FMember& Each : Group.Members) { if (ASpaceNpc* Person = Each.Who.Get(); Person && !Each.bGone && Person->ChatWith == &Who) { Person->ChatWith = nullptr; } }
	Who.Daily->StreetWait = 35.+40.*Who.Daily->Chance();
	return false;
}

void FSpaceDailyStreet::Count(int32& Looking, int32& Talking, int32& Together)
{
	Looking = Talking = Together = 0;
	for (const TSharedPtr<FGroup>& Group : Groups())
	{
		int32 Here = 0;
		for (const FMember& Each : Group->Members) { Here += Each.Who.IsValid() && !Each.bGone && (Each.bThere || Group->Kind == EKind::Walk); }
		if (Group->Kind == EKind::Rest) { continue; }
		(Group->Kind == EKind::Shop ? Looking : Group->Kind == EKind::Talk ? Talking : Together) += Here;
	}
}

void FSpaceDailyStreet::CountMore(int32& Resting, int32& AtOne)
{
	Resting = AtOne = 0;
	for (const TSharedPtr<FGroup>& Group : Groups()) { Resting += Group->Kind == EKind::Rest && Group->Phase == 2; AtOne += Group->Pair.Deed != EDeed::None; }
}
