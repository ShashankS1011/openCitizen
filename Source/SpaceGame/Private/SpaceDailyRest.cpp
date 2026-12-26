#include "SpaceDailyStreet.h"

#include "SpaceQuarterPatrons.h"
#include "SpaceBodySteps.h"
#include "Components/SceneComponent.h"
#include "Engine/World.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceDailyLife.h"
#include "SpaceQuarterWalks.h"
#include "SpaceSite.h"

using EWhere = FSpaceDailyLife::EWhere;

const TCHAR* FSpaceDailyStreet::Why = TEXT("");

namespace
{
	constexpr double StepCm = 46.; // from where they turn round to where they rest
}

/** Feels round them for a wall, a rail or an edge of the right height; or finds somebody they know in a seat. */
bool FSpaceDailyStreet::Seek(ASpaceNpc& Who, const FVector* Toward, const bool bWantHeels)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorRests"));
	const UWorld* World = Who.GetWorld();
	Why = TEXT("their hands are full");
	if (bPrior || !World || !Who.Site || Who.Daily->Wet() || !Who.Daily->FreeHands()) { return false; }
	Why = TEXT("nothing to rest on");
	FSpaceDailyLife& Life = *Who.Daily;
	USceneComponent* Base = Who.Site->GetRootComponent();
	const FTransform Ground = Base->GetComponentTransform();
	const FVector Up = Who.Up, Floor = Who.FloorAt;
	int32 Near = 0;
	for (const auto& Group : Groups()) { if (Group->Kind == EKind::Rest && Group->Members[0].Who.IsValid() && FVector::DistSquared(Group->Members[0].Who->FloorAt, Floor) < FMath::Square(2200.)) { ++Near; } }
	if (Near >= 4 && !Toward) { return false; }

	const auto Go = [&](const EWhere As, const FVector& Spot, const FVector& Out, const FVector& Ahead, const double High, ASpaceNpc* Friend)
	{
		TSharedPtr<FGroup> Group = MakeShared<FGroup>();
		Group->Kind = EKind::Rest; Group->Base = Base; Group->As = static_cast<int32>(As);
		Group->Out = Ground.InverseTransformPosition(Out); Group->Ahead = Ground.InverseTransformVectorNoScale(Ahead); Group->High = High; Group->Friend = Friend;
		Group->Focus = Ground.InverseTransformPosition(Out+Ahead*300.);
		Group->Left = Friend ? 14.+14.*Life.Chance() : 22.+46.*Life.Chance();
		FMember& Me = Group->Members.AddDefaulted_GetRef();
		Me.Who = &Who; Me.Spot = Ground.InverseTransformPosition(Spot);
		Life.Join(true, false, false); Life.bResting = !Friend;
		Groups().Add(Group);
		static const TCHAR* Names[] = {TEXT("a rail"), TEXT("a wall"), TEXT("their heels"), TEXT("an edge")};
		UE_LOG(LogTemp, Display, TEXT("[rest] %s goes to %s, %.0f cm off, %.0f high"), *Who.GetName(), Friend ? TEXT("a friend") : Names[static_cast<int32>(As)-static_cast<int32>(EWhere::Rail)], FVector::Dist(Out, Floor), High);
		return true;
	};
	const auto Taken = [&](const FVector& At)
	{
		if (Groups().ContainsByPredicate([&](const TSharedPtr<FGroup>& G) { return G->Members.ContainsByPredicate([&](const FMember& M) { return M.Who != &Who && FVector::DistSquared(Ground.TransformPosition(M.Spot), At) < 95.*95.; }); })) { return true; }
		for (const AActor* Actor : Who.Site->Folk()) { if (Actor && Actor != &Who && FVector::DistSquared2D(Actor->GetActorLocation(), At) < 80.*80. && FMath::Abs((Actor->GetActorLocation()-At).Dot(Up)) < 200.) { return true; } }
		return false;
	};

	// Somebody in a seat with room before it, and nobody at a table between them.
	if (!Toward && Who.bIsMetaHumanBody && Life.Chance() < .35)
	{
		for (AActor* Actor : Who.Site->Folk())
		{
			ASpaceNpc* Friend = Cast<ASpaceNpc>(Actor);
			if (!Friend || Friend == &Who || !Friend->Daily || Friend->Sitting < .99 || Friend->Mood != ASpaceNpc::EMood::Calm || Friend->ChatWith.IsValid() || Friend->InFocus() || Friend->Daily->Company()
				|| !Friend->IsArrivedAtSmartSlot() || !Friend->GetActiveSmartClaim().bHasSeatHip || Friend->SmartDwellLeft < 30. || FVector::DistSquared(Friend->FloorAt, Floor) > 650.*650.) { continue; }
			const FVector Hip = Friend->GetActiveSmartClaim().SeatHipWorldCm, Ahead = Friend->Facing;
			FVector Spot, Out;
			if (!Who.FloorUnder(Hip+Ahead*92., Spot) || !Who.FloorUnder(Hip+Ahead*(92.+StepCm), Out) || FMath::Abs((Spot-Out).Dot(Up)) > 4. || FMath::Abs((Hip-Spot).Dot(Up)-55.) > 12.) { continue; }
			if (Taken(Out) || !Clear(Who, Floor, Out) || !Clear(Who, Out, Spot)) { continue; }
			Friend->ChatWith = &Who; Friend->Daily->Join(true, false, false);
			return Go(EWhere::Floor, Spot, Out, -Ahead, 0., Friend);
		}
	}

	FCollisionQueryParams Query(SCENE_QUERY_STAT(DailyRest), true, &Who);
	for (const AActor* Actor : Who.Site->Folk()) { if (Actor && FVector::DistSquared(Actor->GetActorLocation(), Floor) < 450.*450.) { Query.AddIgnoredActor(Actor); } }
	FHitResult Hit;
	const auto Ray = [&](const FVector& From, const FVector& Way, const double Long) { return World->LineTraceSingleByChannel(Hit, From, From+Way*Long, ECC_Visibility, Query) ? Hit.Distance : Long+1.; };
	const FVector First = Toward ? *Toward : Who.Facing.RotateAngleAxis(360.*Life.Chance(), Up);
	for (int32 I = 0; I < (Toward ? 1 : 10); ++I)
	{
		const FVector Way = First.RotateAngleAxis(36.*I, Up);
		constexpr double Long = 360.;
		const double Low = Ray(Floor+Up*30., Way, Long);
		const FVector LowN = Hit.ImpactNormal, LowAt = Hit.ImpactPoint;
		const double Mid = Ray(Floor+Up*82., Way, Long);
		const FVector MidN = Hit.ImpactNormal, MidAt = Hit.ImpactPoint;
		const double Tall = Ray(Floor+Up*150., Way, Long);
		if (Toward) { Felt = FString::Printf(TEXT(" (%.0f %.0f %.0f cm, %s)"), Low, Mid, Tall, *GetNameSafe(Hit.GetComponent())); }
		if (FMath::Min(Low, Mid) > Long || FMath::Min(Low, Mid) < 70.) { Why = Low > Long ? TEXT("nothing there") : TEXT("too near to it"); continue; }
		const bool bLedge = Low <= Long && Mid > Low+30.;
		const FVector N = FVector::VectorPlaneProject(bLedge ? LowN : MidN, Up).GetSafeNormal(), Face = bLedge ? LowAt : MidAt, Side = Up^N;
		if (!bLedge && Mid > Long) { Why = TEXT("nothing at hip height"); continue; }
		if (N.IsNearlyZero() || N.Dot(-Way) < .55 || FMath::Abs((bLedge ? LowN : MidN).Dot(Up)) > .2) { Why = TEXT("it faces another way"); continue; }
		const FVector Foot = Face-Up*(Face-Floor).Dot(Up);
		// Flat to either side of them: no door frame, no corner.
		const auto Flat = [&](const double Height, const double Wide)
		{
			for (const double S : {-Wide, Wide}) { const double D = Ray(Foot+N*40.+Side*S+Up*Height, -N, 60.); if (FMath::Abs(D-40.) > 3.5 || Hit.ImpactNormal.Dot(N) < .94) { return false; } }
			return true;
		};
		EWhere As = EWhere::None;
		double High = 0., Off = 0.;
		FVector Ahead = N;
		if (bLedge)
		{
			// Its top: level, deep enough to sit on, and nothing on it.
			double Tops[4]; int32 K = 0;
			for (const FVector2D& P : {FVector2D(6.,-16.), FVector2D(6.,16.), FVector2D(24.,0.), FVector2D(15.,0.)}) { Tops[K++] = 128.-Ray(Foot-N*P.X+Side*P.Y+Up*128., -Up, 110.); }
			High = Tops[3];
			if (High < 38. || High > 80. || FMath::Abs(Tops[0]-High) > 2. || FMath::Abs(Tops[1]-High) > 2. || FMath::Abs(Tops[2]-High) > 2. || !Flat(28., 18.)) { Why = TEXT("no edge to sit on"); continue; }
			As = EWhere::Ledge;
			// (The hips go back as they go down: so far before the edge do the heels stand.)
			Off = FMath::Max(12., 24.*FMath::Clamp((82.-High)/42., .12, 1.05)-10.);
		}
		else if (Tall > Mid+80.)
		{
			// The top of a rail.
			for (double In = -4.; In < 16. && High <= 0.; In += 2.) { const double T = 132.-Ray(Foot-N*In+Up*132., -Up, 44.); if (T > 90. && T < 116.) { High = T; Off = 34.+In; } }
			if (High <= 0.) { Why = TEXT("no top on the rail"); continue; }
			As = EWhere::Rail; Ahead = -N;
		}
		else
		{
			if (!Flat(60., 32.) || !Flat(140., 26.) || FMath::Abs(Tall-Mid) > 12.) { Why = TEXT("the wall is not flat"); continue; }
			// (Room to look at from there.)
			if (Ray(Foot+N*30.+Up*140., N, 260.) < 260.) { Why = TEXT("nothing to look at from there"); continue; }
			const bool bHeels = Toward ? bWantHeels : Life.Chance() < .28;
			As = bHeels ? EWhere::Heels : EWhere::Wall; Off = bHeels ? 52. : 25.;
		}
		FVector Spot, Out;
		if (!Who.FloorUnder(Foot+N*Off+Up*20., Spot) || !Who.FloorUnder(Foot+N*(Off+StepCm)+Up*20., Out)) { Why = TEXT("no floor before it"); continue; }
		Why = Taken(Spot) ? TEXT("somebody is there") : !Clear(Who, Floor, Out) ? TEXT("no way to it") : TEXT("a place for something else");
		if (FMath::Abs((Spot-Floor).Dot(Up)) > 16. || FMath::Abs((Out-Spot).Dot(Up)) > 3. || Taken(Spot) || !Clear(Who, Floor, Out)) { continue; }
		if (const FSpaceStallPlaces* Known = Who.Site->Patrons() ? Who.Site->Patrons()->Places() : nullptr)
		{
			// Not in anybody's doorway, and not in a place that is for something else.
			TArray<int32> Others;
			Known->Nearby(Who.Site->SiteMetersFromLocalCm(Who.Site->GetActorTransform().InverseTransformPositionNoScale(Spot), true), 1.3, Others);
			if (!Others.IsEmpty()) { continue; }
		}
		return Go(As, Spot, Out, Ahead, High, nullptr);
	}
	return false;
}

bool FSpaceDailyStreet::Rest(ASpaceNpc& Who, const FVector& Toward, const double Seconds, const bool bHeels)
{
	if (!Who.Daily || !Seek(Who, &Toward, bHeels)) { return false; }
	Groups().Last()->Left = Seconds;
	return true;
}

bool FSpaceDailyStreet::RestWith(FGroup& Group, FMember& Me, ASpaceNpc& Who, const double Dt, double& Speed, FVector& Look)
{
	const FTransform Ground = Group.Base->GetComponentTransform();
	const FVector Up = Who.Up, Out = Ground.TransformPosition(Group.Out), Spot = Ground.TransformPosition(Me.Spot), Ahead = Ground.TransformVectorNoScale(Group.Ahead);
	const EWhere As = static_cast<EWhere>(Group.As);
	FSpaceDailyLife& Life = *Who.Daily;
	ASpaceNpc* Friend = Group.Friend.Get();
	Speed = 0.; Look = Ahead;
	Group.In += Dt;
	const auto Next = [&](const int32 Phase) { Group.Phase = Phase; Group.In = 0.; };
	const auto Slide = [&](const FVector& Goal, const double Pace)
	{
		// (A step they have looked at: a wall at their back is what they are after, not in their way.)
		const FVector To = Goal-Who.FloorAt;
		const double Far = To.Size(), Step = FMath::Min(Far, Pace*FMath::SmoothStep(-.05, .3, Group.In)*Dt);
		if (Far < .6) { return true; }
		Who.FloorAt += To*(Step/Far);
		Who.MoveDir = FVector::VectorPlaneProject(To, Up).GetSafeNormal(UE_SMALL_NUMBER, Ahead);
		Speed = Step/FMath::Max(Dt, .001);
		return false;
	};
	switch (Group.Phase)
	{
	case 0:
	{
		const FVector To = FVector::VectorPlaneProject(Out-Who.FloorAt, Up);
		const double Far = To.Size();
		if (Far < 6.) { Next(1); break; }
		if (Me.Stuck > .6 || Group.In > 9.) { LetGo(Group, Me); Life.StreetWait = 20.; return false; }
		const FVector Was = Who.FloorAt;
		Look = Far > 45. ? To/Far : Ahead;
		const double Pace = FSpaceBodySteps::Short(Who, To, FMath::Min(Who.Pace*Who.GetActorScale3D().X, 26.+1.9*Far), Dt, Look, Ahead);
		if (Pace >= 1. && !Who.Advance(To/Far, FMath::Min(Pace, Far/FMath::Max(Dt, .001)), Dt)) { Me.Stuck += Dt; }
		Speed = FVector::VectorPlaneProject(Who.FloorAt-Was, Up).Size()/FMath::Max(Dt, .001);
		break;
	}
	case 1:
		if (Who.Facing.Dot(Ahead) < .97 && Group.In < 2.4) { break; }
		if (Slide(Spot, 52.))
		{
			Next(2); Me.bThere = true;
			if (Friend) { Life.bFriend = true; Who.bBentToWork = true; }
			else
			{
				TOptional<FTransform> Work;
				if (As == EWhere::Rail) { Work = FTransform(FRotationMatrix::MakeFromXZ(Ahead, Up).ToQuat(), Spot+Ahead*36.+Up*Group.High); }
				Life.RestAt(As, Work, Group.High);
			}
		}
		break;
	case 2:
		Group.Left -= Dt;
		if (Friend)
		{
			// They talk by turns, and the one in the seat looks down at them.
			const bool bStays = Friend->Sitting > .95 && Friend->Mood == ASpaceNpc::EMood::Calm && !Friend->InFocus() && Friend->SmartDwellLeft > 5.;
			if ((Group.Turn -= Dt) <= 0.) { Group.Turn = 3.+3.*Life.Chance(); Group.Speaker = 1-Group.Speaker; }
			Life.Join(true, Group.Speaker == 0, false); Friend->Daily->Join(true, Group.Speaker == 1, false);
			if (!Who.ChatWith.IsValid()) { Who.ChatWith = Friend; }
			if (!Friend->ChatWith.IsValid()) { Friend->ChatWith = &Who; }
			if (!bStays) { Group.Left = 0.; }
			Who.Crouch = FMath::FInterpConstantTo(Who.Crouch, 1., Dt, 1.5);
			Life.bFriend = true;
		}
		if (Group.Left <= 0.) { if (Friend) { Life.Enough(0.); } else { Life.RestAt(EWhere::None, {}, 0.); } Next(3); }
		break;
	case 3:
		// Up first, then off.
		if (Friend) { if (Group.In > .7) { Who.Crouch = FMath::FInterpConstantTo(Who.Crouch, 0., Dt, 1.5); } if (Who.Crouch > .01 && Group.In < 3.5) { break; } Who.bBentToWork = false; Who.Crouch = 0.; }
		else if (Group.In < 3. && !Life.Hands().Idle()) { Life.Enough(0.); break; }
		Next(4);
		break;
	default:
		if (Slide(Out, 58.) || Group.In > 3.)
		{
			LetGo(Group, Me);
			Life.StreetWait = 45.+50.*Life.Chance();
			return false;
		}
		break;
	}
	return true;
}
