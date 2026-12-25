// Going by other people (SpacePassBy.h): on every way that is walked or run, but in a fight. (-PriorPassBy: only pushed aside at the last step.)
#include "SpaceCarryLife.h"
#include "SpaceDailyLife.h"

#include "Camera/PlayerCameraManager.h"
#include "CollisionQueryParams.h"
#include "Engine/World.h"
#include "GameFramework/PlayerController.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "PlanetActor.h"
#include "SpaceAnimInstance.h"
#include "SpaceCharacter.h"
#include "SpaceDailyStreet.h"
#include "SpaceSite.h"

double FSpaceDailyLife::SeenCm(const ASpaceNpc& Who)
{
	// (The lens can stand by them while the player is a street away. They were stepped twelve times a second then, a hand's breadth at a time,
	// broke into a run and stopped at every step, and nobody made room for anybody.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorPassBy"));
	const APlayerController* Player = !bPrior && Who.GetWorld() ? Who.GetWorld()->GetFirstPlayerController() : nullptr;
	return Player && Player->PlayerCameraManager ? FMath::Min(Who.NearCm, FVector::Dist(Player->PlayerCameraManager->GetCameraLocation(), Who.GetActorLocation())) : Who.NearCm;
}

/** Those who stand about before them, seen along Dir; not whoever they are going to or are out with. */
void FSpaceDailyLife::Standers(const ASpaceNpc& Who, const FVector& Dir, const double Far, const double Wide, const double Moves, TArray<ASpaceNpc*, TInlineAllocator<24>>& Whom, TArray<SpacePassBy::FStander, TInlineAllocator<24>>& At)
{
	const FVector Right = Who.Up^Dir, End = Who.Way.IsEmpty() ? Who.FloorAt+Dir*1.e5 : Who.Way.Last();
	for (const FSpaceDailyLife* Other : FSpaceDailyLife::All())
	{
		ASpaceNpc* Npc = const_cast<ASpaceNpc*>(Other->Self.Get()); // (one of them may be asked to step aside)
		if (Whom.Num() == 24 || !Npc || Npc == &Who || Npc->GetWorld() != Who.GetWorld() || Npc->bAway || !Npc->IsUpright() || Npc->Sitting > .05 || Npc->StreetVelocity.SizeSquared() > Moves*Moves) { continue; }
		const FVector Gap = Npc->FloorAt-Who.FloorAt;
		const double X = Gap.Dot(Dir), Y = Gap.Dot(Right);
		if (X < 20. || X > Far || FMath::Abs(Y) > Wide || FMath::Abs(Gap.Dot(Who.Up)) > 120. || Who.ChatWith.Get() == Npc || Npc->ChatWith.Get() == &Who || Who.StreetPeer.Get() == Npc || FVector::DistSquared(End, Npc->FloorAt) < 105.*105. || FSpaceDailyStreet::Together(Who, *Npc)) { continue; }
		Whom.Add(Npc); At.Add({X, Y, FSpaceDailyStreet::TalkOf(*Npc)});
	}
}

/** -WayRound: people who stand and talk across the way are gone round as a whole, from afar and behind their backs. (Somebody with a crate stood in the midst of five who talked for eight seconds.) */
void FSpaceDailyLife::RoundThem(ASpaceNpc& Who, FSpaceDailyLife& Life, const FVector& Dir, const double Dt)
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("WayRound")); // (until a film has shown it better)
	if (!bOn || (Life.KnotLook -= Dt) > 0. || Who.Way.IsEmpty() || Who.Mood != ASpaceNpc::EMood::Calm || Life.OnDuty() || Life.Company()) { return; }
	Life.KnotLook = .5;
	const FVector Up = Who.Up, Right = Up^Dir;
	const double Ahead = FVector::VectorPlaneProject(Who.Way[0]-Who.FloorAt, Up).Size();
	if (Ahead < 300.) { return; }
	TArray<ASpaceNpc*, TInlineAllocator<24>> Whom; TArray<SpacePassBy::FStander, TInlineAllocator<24>> At;
	Standers(Who, Dir, 1100., 620., 15., Whom, At);
	if (At.Num() < 2) { return; }
	FCollisionQueryParams Query(SCENE_QUERY_STAT(DailyWayRound), false, &Who);
	FCollisionResponseParams Scenery; Scenery.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	const FQuat Upright = FQuat::FindBetweenNormals(FVector::UpVector, Up);
	double Out[2][2], Side = 0., Went = 0.;
	for (int32 Try = 0; Try < 2; ++Try, Side = -Went)
	{
		const int32 Many = SpacePassBy::RoundKnot(At.GetData(), At.Num(), Ahead, Life.Beyond(), Side, Out, Went);
		if (!Many) { return; }
		FVector Points[2], From = Who.FloorAt;
		bool bFree = true;
		for (int32 I = 0; I <= Many && bFree; ++I)
		{
			const FVector To = I < Many ? Who.FloorAt+Dir*Out[I][0]+Right*Out[I][1] : Who.Way[0];
			FVector Floor = To;
			bFree = (I == Many || (Who.FloorUnder(To, Floor) && FMath::Abs((Floor-To).Dot(Up)) < 45.))
				&& !Who.GetWorld()->SweepTestByChannel(From+Up*98., Floor+Up*98., Upright, ECC_Visibility, FCollisionShape::MakeCapsule(24.f, 60.f), Query, Scenery);
			if (I < Many) { Points[I] = Floor; }
			From = Floor;
		}
		if (!bFree) { continue; }
		for (int32 I = Many-1; I >= 0; --I) { Who.Way.Insert(Points[I], 0); }
		Life.KnotLook = 2.;
		UE_LOG(LogTemp, Display, TEXT("[round] %s goes round %d who stand there: %.0f cm to the %s, from %.0f cm off"), *Who.GetName(), At.Num(), FMath::Abs(Out[0][1]), Out[0][1] < 0. ? TEXT("left") : TEXT("right"), Out[0][0]);
		return;
	}
}

/** -GiveWay: no way round two who talk. The nearer one steps back half a pace, and whoever comes waits for that, a second and no longer. How fast they may go. */
double FSpaceDailyLife::LetsThem(ASpaceNpc& Who, FSpaceDailyLife& Life, const FVector& Dir, const double Speed, const double Dt)
{
	static const bool bOn = FParse::Param(FCommandLine::Get(), TEXT("GiveWay")); // (until a film has shown it better)
	if (!bOn || Who.Mood != ASpaceNpc::EMood::Calm) { return 1.e3; }
	TArray<ASpaceNpc*, TInlineAllocator<24>> Whom; TArray<SpacePassBy::FStander, TInlineAllocator<24>> At;
	Standers(Who, Dir, 280., 200., 90., Whom, At);
	int32 Pair[2] = {INDEX_NONE, INDEX_NONE};
	double Ahead = 1.e9, Lacks = 0.;
	for (int32 A = 0; A < At.Num(); ++A) { for (int32 B = 0; B < A; ++B)
	{
		double X = 0., Short = 0.;
		if (At[A].Talk && At[A].Talk == At[B].Talk && SpacePassBy::Crosses(At[A], At[B], Life.Beyond(), X, Short) && X < Ahead) { Ahead = X; Lacks = Short; Pair[0] = A; Pair[1] = B; }
	} }
	double May = 1.e3;
	if (Pair[0] == INDEX_NONE) { if ((Life.GapGone += Dt) > 1.) { Life.GapWait = 0.; Life.bGapAsked = false; } }
	else
	{
		Life.GapGone = 0.;
		if (Lacks > 10. && !Life.bGapAsked)
		{
			Life.bGapAsked = true;
			if (FMath::Square(At[Pair[1]].X)+FMath::Square(At[Pair[1]].Y) < FMath::Square(At[Pair[0]].X)+FMath::Square(At[Pair[0]].Y)) { Swap(Pair[0], Pair[1]); }
			bool bGives = false;
			for (int32 I = 0; I < 2 && !bGives; ++I)
			{
				ASpaceNpc& One = *Whom[Pair[I]];
				const FVector Step = FVector::VectorPlaneProject(One.FloorAt-Whom[Pair[1-I]]->FloorAt, Who.Up).GetSafeNormal()*FMath::Clamp(Lacks+8., 30., 60.);
				bGives = FSpaceDailyStreet::AskRoom(One, Who, Dir, MakeArrayView(&Step, 1));
			}
			if (!bGives) { Life.GapWait = 9.; } // (nobody can: no use waiting)
			UE_LOG(LogTemp, Display, TEXT("[gap] %s comes to %s and %s, %.0f cm ahead and %.0f too narrow: %s"), *Who.GetName(), *Whom[Pair[0]]->GetName(), *Whom[Pair[1]]->GetName(), Ahead, Lacks, bGives ? TEXT("half a pace back") : TEXT("no room to give"));
		}
		if (Lacks > 10. && Life.GapWait < 1.2) { May = SpacePassBy::WaitsAt(Ahead); if (May < 30.) { Life.GapWait += Dt; } }
	}
	Life.GapPace = May < Life.GapPace ? FMath::Max(May, FMath::Min(Life.GapPace, Speed)-320.*Dt) : FMath::Min(May, Life.GapPace+200.*Dt);
	return Life.GapPace;
}

bool FSpaceDailyLife::PassBy(ASpaceNpc& Who, FVector& Dir, double& Speed, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorPassBy"));
	if (bPrior || !Who.Daily || !Who.GetWorld() || Dt <= 0.) { return false; }
	FSpaceDailyLife& Life = *Who.Daily;
	if (Who.Mood == ASpaceNpc::EMood::Fight || Speed < 20. || Dir.IsNearlyZero() || SeenCm(Who) > 6500.) { Life.Passing = {}; Life.PassFrame = 0; Life.StillFor = 0.; return false; }
	if (Life.PassFrame && GFrameCounter-Life.PassFrame > 20) { Life.Passing = {}; Life.StillFor = 0.; }
	Life.PassFrame = GFrameCounter;
	// (Not to be seen yet, beside the figure they are to take over from: they go where it goes.)
	if (Who.IsHidden()) { Life.Passing = {}; return false; }
	if (Life.GetOn(Who, Dir, Dt)) { return false; }
	RoundThem(Who, Life, Dir, Dt);
	const FVector Up = Who.Up, Right = Up^Dir;
	const FVector End = Who.Way.IsEmpty() ? Who.FloorAt+Dir*1.e5 : Who.Way.Last();
	TArray<SpacePassBy::FNear, TInlineAllocator<12>> Near;
	static const bool bPriorEarly = FParse::Param(FCommandLine::Get(), TEXT("PriorEarlyWay"));
	const double Sees = bPriorEarly ? 430. : SpacePassBy::FPass::Sees;
	// (Of more than twelve the nearest: the list used to be full before it came to whoever stood right in the way.)
	const auto Note = [&Near](const SpacePassBy::FNear& One)
	{
		if (Near.Num() < 12) { Near.Add(One); return; }
		int32 Far = 0;
		for (int32 I = 1; I < Near.Num(); ++I) { if (Near[I].X*Near[I].X+Near[I].Y*Near[I].Y > Near[Far].X*Near[Far].X+Near[Far].Y*Near[Far].Y) { Far = I; } }
		if (One.X*One.X+One.Y*One.Y < Near[Far].X*Near[Far].X+Near[Far].Y*Near[Far].Y) { Near[Far] = One; }
	};
	const FVector* InTheWay = nullptr; FVector InTheWayAt;
	for (const FSpaceDailyLife* Other : All())
	{
		const ASpaceNpc* Npc = Other->Self.Get();
		if (!Npc || Npc == &Who || Npc->GetWorld() != Who.GetWorld() || Npc->bAway || !Npc->IsUpright() || Npc->Sitting > .05) { continue; }
		const FVector Gap = Npc->FloorAt-Who.FloorAt;
		if (Gap.SizeSquared() > Sees*Sees || FMath::Abs(Gap.Dot(Up)) > 120.) { continue; }
		// (Not round whoever they are going to, or are out with.)
		if (Who.ChatWith.Get() == Npc || Npc->ChatWith.Get() == &Who || Who.StreetPeer.Get() == Npc || FVector::DistSquared(End, Npc->FloorAt) < 105.*105. || FSpaceDailyStreet::Together(Who, *Npc)) { continue; }
		// (Half a metre between the shoulders for whoever stands there, where there is that much, and more past what they hold at their sides.)
		static const bool bPriorHalf = FParse::Param(FCommandLine::Get(), TEXT("PriorHalfMetre"));
		// (What either of them carries is as wide as it is, whether they stand or go.)
		static const bool bPriorWide = FParse::Param(FCommandLine::Get(), TEXT("PriorWideLoad"));
		const double More = bPriorHalf || Npc->StreetVelocity.SizeSquared() > 25.*25. ? 0. : Other->Errand && bPriorWide ? 34. : 20.;
		Note({Npc->GetUniqueID(), Gap.Dot(Dir), Gap.Dot(Right), Npc->StreetVelocity.Dot(Dir), Npc->StreetVelocity.Dot(Right), More, bPriorWide ? 0. : Other->Beyond()+Life.Beyond()});
		if (Who.Way.Num() > 1 && FVector::DistSquared(Who.Way[0], Npc->FloorAt) < 90.*90.) { InTheWay = &Npc->FloorAt; }
		// (And what floats behind them on a bar, or before them: they gave way to whoever pulled it and then walked through the crates.)
		static const bool bPriorCart = FParse::Param(FCommandLine::Get(), TEXT("PriorCartThrough"));
		if (!bPriorCart && Other->Errand && Other->Errand->Load() && (Other->Errand->What() == SpaceCarry::ELoad::Tow || Other->Errand->What() == SpaceCarry::ELoad::Pallet))
		{
			const FVector Bed = Other->Errand->Load()->GetComponentLocation()-Who.FloorAt;
			if (Bed.SizeSquared() < Sees*Sees && FMath::Abs(Bed.Dot(Up)) < 160.) { Note({Npc->GetUniqueID()^0x40000000u, Bed.Dot(Dir), Bed.Dot(Right), Npc->StreetVelocity.Dot(Dir), Npc->StreetVelocity.Dot(Right), 12., Life.Beyond()}); }
		}
	}
	// The player as well, and with more room: somebody who comes by a hand's breadth from the eye fills the whole picture.
	// (Nobody went round the player at all: they walked up to them and were pushed aside at the last step.)
	static const bool bPriorPlayer = FParse::Param(FCommandLine::Get(), TEXT("PriorPlayerRoom"));
	if (const APlayerController* Player = bPriorPlayer ? nullptr : Who.GetWorld()->GetFirstPlayerController())
	{
		const APawn* Them = Player->GetPawn();
		const auto Round = [&](const FVector& At, const FVector& Goes, const uint32 Id)
		{
			const FVector Gap = At-Who.FloorAt;
			if (Gap.SizeSquared() > Sees*Sees || FMath::Abs(Gap.Dot(Up)) > 120. || FVector::DistSquared(End, At) < 190.*190.) { return; }
			Note({Id, Gap.Dot(Dir), Gap.Dot(Right), Goes.Dot(Dir), Goes.Dot(Right), 46., Life.Beyond()});
			if (Who.Way.Num() > 1 && FVector::DistSquared(Who.Way[0], At) < 120.*120.) { InTheWayAt = At; InTheWay = &InTheWayAt; }
		};
		if (Them && Them->IsA<ASpaceCharacter>()) { Round(Them->GetActorLocation()-Up*90., Them->GetVelocity(), 1u); }
		// (And round an eye that is somewhere else than its body: a film's camera, a still's.)
		// (But not where there is no room for that: a waiter with two plates stood pressed to a door post for a quarter of a minute, the film's lens before them.)
		if (Player->PlayerCameraManager && (bNobodyThere || Player->GetViewTarget() != Them) && Who.GetWorld()->GetTimeSeconds() > Life.PastLensTill)
		{
			const FVector Lens = Player->PlayerCameraManager->GetCameraLocation()-Up*160.;
			if (!Them || FVector::DistSquared(Lens, Them->GetActorLocation()-Up*90.) > 120.*120.) { Round(Lens, FVector::ZeroVector, 2u); }
		}
	}
	// (Whoever carried something was left out of this, and five of them went under a ship's nose in one heap.)
	static const bool bPriorHeap = FParse::Param(FCommandLine::Get(), TEXT("PriorHeap"));
	static const bool bPriorKnot = FParse::Param(FCommandLine::Get(), TEXT("PriorKnot"));
	Life.Apart_ = FMath::FInterpConstantTo(Life.Apart_, bPriorKnot || (Life.Errand && (bPriorHeap || !Life.Errand->Hauling())) ? 1. : SpacePassBy::Follows(Who.GetUniqueID(), Speed, Near.GetData(), Near.Num(), Life.Errand.IsValid()), Dt, .5);
	// First the eyes, then the feet: whoever is about to go round somebody looks at them for a moment and is a little slower for it. (Not with a load, nor on duty: they would stop at everybody.)
	static const bool bPriorLook = FParse::Param(FCommandLine::Get(), TEXT("PriorLookFirst"));
	USpaceAnimInstance* Eyes = !bPriorLook && Who.Body && Who.bIsMetaHumanBody ? Cast<USpaceAnimInstance>(Who.Body->GetAnimInstance()) : nullptr;
	const auto Glance = [&]
	{
		if (!Eyes || !Eyes->bLocalAttention) { return; }
		const ASpaceNpc* Them = nullptr;
		if (Life.Passing.Whom) { for (const FSpaceDailyLife* Other : All()) { if (const ASpaceNpc* Npc = Other->Self.Get(); Npc && Npc->GetUniqueID() == Life.Passing.Whom) { Them = Npc; break; } } }
		if (Eyes->Passer.Advance(Dt, Who.AppearanceSeed, Them != nullptr, Them ? Them->GetUniqueID() : 0u, [&]
		{
			FCollisionQueryParams Sight(SCENE_QUERY_STAT(DailyPassEyes), false, &Who);
			FCollisionResponseParams Built; Built.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
			return !Who.GetWorld()->LineTraceTestByChannel(Who.GetActorLocation()+Up*64., Them->GetActorLocation()+Up*64., ECC_Visibility, Sight, Built);
		})) { Eyes->PasserTarget = Them->TalkPoint()+Up*6.; }
	};
	if (Near.IsEmpty() && !Life.Passing.Busy()) { Life.Passing.Whom = 0; Glance(); Speed *= Life.Apart_; return false; }
	FCollisionQueryParams Query(SCENE_QUERY_STAT(DailyPassBy), false, &Who);
	const FQuat Upright = FQuat::FindBetweenNormals(FVector::UpVector, Up);
	const auto Sweep = [&](const FVector& From, const FVector& To, FHitResult& Hit)
	{
		// (Scenery only: the people are seen to above.)
		FCollisionResponseParams Scenery; Scenery.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
		return Who.GetWorld()->SweepSingleByChannel(Hit, From+Up*98., To+Up*98., Upright, ECC_Visibility, FCollisionShape::MakeCapsule(20.f, 62.f), Query, Scenery);
	};
	// Somebody stands on a corner of their way: it is cut, if the next one can be reached from here.
	if (InTheWay && FVector::DistSquared(Who.Way[0], Who.FloorAt) < 190.*190.)
	{
		FHitResult Hit;
		if (!Sweep(Who.FloorAt, Who.Way[1], Hit)) { Who.Way.RemoveAt(0); }
	}
	static const bool bPriorPassSwing = FParse::Param(FCommandLine::Get(), TEXT("PriorPassSwing"));
	Life.Passing.bEased = !bPriorPassSwing;
	Life.Passing.bEarly = !bPriorEarly;
	Life.Passing.bLooks = !bPriorLook && !Life.Laden() && !Life.bDuty;
	Life.Passing.Till = Who.Way.Num() > 1 ? FVector::Dist(Who.Way[0], Who.FloorAt)+90. : 1.e9;
	Life.Passing.Step(Dt, Speed, Near.GetData(), Near.Num(), [&](const double Side)
	{
		double Free = 210.;
		// (-PassTrace: who found no room, and what it was that took it.)
		static const bool bTrace = FParse::Param(FCommandLine::Get(), TEXT("PassTrace"));
		FString Took;
		// (A metre ahead of somebody whose way bends before that is inside the wall: it had them believe there was no room on either side, and they walked
		// right up to whoever stood there. As far as they go straight on, and nearer still where that is in something.)
		static const bool bPriorAhead = FParse::Param(FCommandLine::Get(), TEXT("PriorPassAhead"));
		double Straight = 110.;
		if (!bPriorAhead)
		{
			if (!Who.Way.IsEmpty()) { Straight = FMath::Clamp(FVector::Dist(Who.Way[0], Who.FloorAt), 30., 110.); }
			FHitResult In;
			for (int32 Try = 0; Try < 2 && Sweep(Who.FloorAt+Dir*Straight, Who.FloorAt+Dir*Straight+Right*Side, In) && In.bStartPenetrating; ++Try) { Straight *= .5; }
			if (In.bStartPenetrating) { Straight = 0.; }
		}
		for (const double On : {0., Straight})
		{
			FHitResult Hit;
			const FVector From = Who.FloorAt+Dir*On;
			if (Sweep(From, From+Right*(Side*210.), Hit)) { Free = FMath::Min(Free, Hit.bStartPenetrating ? 0. : FMath::Max(0., Hit.Distance-4.)); if (bTrace) { Took += FString::Printf(TEXT(" at %.0f cm %s of %s%s"), On, *GetNameSafe(Hit.GetComponent()), *GetNameSafe(Hit.GetActor()), Hit.bStartPenetrating ? TEXT(" (in it already)") : TEXT("")); } }
		}
		for (double Off = 50.; Off <= Free; Off += 50.)
		{
			// (Nobody goes round somebody over the edge of a quay.)
			FVector Floor;
			const FVector At = Who.FloorAt+Dir*60.+Right*(Side*Off);
			if (!Who.FloorUnder(At, Floor) || FMath::Abs((Floor-At).Dot(Up)) > 32.) { Free = Off-50.; if (bTrace) { Took += FString::Printf(TEXT(" no floor %.0f cm aside"), Off); } break; }
		}
		if (bTrace && Free < 60.) { UE_LOG(LogTemp, Display, TEXT("[pass] %s goes round %u: only %.0f cm to the %s:%s"), *Who.GetName(), Life.Passing.Whom, Free, Side < 0. ? TEXT("left") : TEXT("right"), *Took); }
		return Free;
	});
	static const bool bPriorLens = FParse::Param(FCommandLine::Get(), TEXT("PriorPastLens"));
	if (!bPriorLens && Life.Passing.Whom == 2u && Life.Passing.Lacks > 20.) { Life.PastLensTill = Who.GetWorld()->GetTimeSeconds()+5.; Life.Passing = {}; }
	// No room to go round: whoever stands there makes some while there is still time. (They were asked after a second of getting no further,
	// arm in arm by then.)
	static const bool bPriorAsk = FParse::Param(FCommandLine::Get(), TEXT("PriorAsksRoom"));
	// (Whoever stood within a stride of the way was asked, blocking it or not, and again three seconds later: three of five little moves in a standing crowd came of
	// that, and two in five of them for somebody who went by a metre off. The one who is in the way, where the two would touch, for what is missing and then not
	// again for a while. -PriorFewerAsks: as it was.)
	static const bool bFewer = !FParse::Param(FCommandLine::Get(), TEXT("PriorFewerAsks"));
	Life.LacksFor = Life.Passing.Tight ? Life.LacksFor+Dt : 0.;
	if (!bPriorAsk && Life.Passing.Lacks > 20. && (!bFewer || Life.LacksFor > .3))
	{
		for (const FSpaceDailyLife* Other : All())
		{
			ASpaceNpc* Npc = const_cast<ASpaceNpc*>(Other->Self.Get());
			if (!Npc || Npc == &Who || Npc->GetWorld() != Who.GetWorld() || Npc->bAway || !Npc->IsUpright()) { continue; }
			const FVector Gap = Npc->FloorAt-Who.FloorAt;
			const double Ahead = Gap.Dot(Dir);
			if (Ahead < 50. || Ahead > 90.+1.4*Speed || FMath::Abs(Gap.Dot(Right)) > 70. || FMath::Abs(Gap.Dot(Up)) > 120. || Who.ChatWith.Get() == Npc || Npc->ChatWith.Get() == &Who || FVector::DistSquared(End, Npc->FloorAt) < 105.*105. || FSpaceDailyStreet::Together(Who, *Npc)) { continue; }
			if (!bFewer) { FSpaceDailyStreet::AskRoom(*Npc, Who, Dir); continue; }
			if (Npc->GetUniqueID() != Life.Passing.Tight) { continue; }
			const double To = Gap.Dot(Right) < 0. ? -1. : 1., Need = FMath::Clamp(Life.Passing.Short+6., 32., 80.);
			const FVector Steps[] = {Right*(To*Need), (Dir+Right*To).GetSafeNormal()*Need, Right*(-To*(70.+FMath::Abs(Gap.Dot(Right))))};
			if (FSpaceDailyStreet::AskRoom(*Npc, Who, Dir, Steps)) { const_cast<FSpaceDailyLife*>(Other)->RoomWait = 12.; }
		}
	}
	const double Waits = LetsThem(Who, Life, Dir, Speed, Dt);
	Dir = Dir.RotateAngleAxis(FMath::RadiansToDegrees(Life.Passing.Slant), Up);
	Glance();
	Speed *= FMath::Min(Life.Passing.Slow, Life.Apart_);
	Speed = FMath::Min(Speed, Waits);
	return Life.Passing.Busy();
}

bool FSpaceDailyLife::Taken(const ASpaceNpc& Who) const
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorTwoTalks"));
	return !bPrior && (Company() || bDuty || Errand || (Who.GetWorld() && Who.GetWorld()->GetTimeSeconds() < InLineTill));
}

double FSpaceDailyLife::Shown(const double Told, const double GotCm, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorOnTheSpot"));
	if (bPrior || Told < 50. || Dt <= 0.) { bNoWay = false; NoWayFor = SomeWayFor = 0.; return Told; }
	const bool bGets = GotCm > .2*Told*Dt;
	NoWayFor = bGets ? 0. : NoWayFor+Dt; SomeWayFor = bGets ? SomeWayFor+Dt : 0.;
	if (NoWayFor > .13) { bNoWay = true; }
	else if (SomeWayFor > .08) { bNoWay = false; }
	return bNoWay ? 0. : Told;
}

bool FSpaceDailyLife::Squeezes(const ASpaceNpc& Who) { return Who.Daily && (Who.Daily->StillFor > 1.6 || GoesUpClose(Who)); }

bool FSpaceDailyLife::GoesUpClose(const ASpaceNpc& Who)
{
	// (Everybody stops half a metre short of whatever is before them. A waiter's place is a foot from the table: they stood behind the guests with
	// the tray for half a minute, went round to the other side and stood there, and took it all away again.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorCloseUp"));
	return !bPrior && Who.Daily && Who.Daily->bDuty && Who.Mood == ASpaceNpc::EMood::Calm && Who.Way.Num() <= 1
		&& FVector::DistSquared(Who.FloorAt, Who.ErrandAt) < 110.*110.;
}

bool FSpaceDailyLife::FeelsForFloor(const ASpaceNpc& Who, const double Now) const
{
	// (Everybody who stood about asked for it anew every frame, six looks at the ground each time: a third of what a town's people cost.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStandFloor"));
	if (bPrior || Now >= LevelTill || FVector::DistSquared(Who.FloorAt, LevelAt) > 1.) { return true; }
	// One look instead of six: is it still the same ground, as far down? (Land that loads finer, a lift, a ramp coming open: at once.)
	FHitResult Hit;
	const bool bHit = Under(Who, Hit);
	const UPrimitiveComponent* On = bHit ? Hit.GetComponent() : nullptr;
	return On != LevelOn.Get() || (On && FMath::Abs(Hit.Distance-LevelOff) > .3);
}

bool FSpaceDailyLife::Under(const ASpaceNpc& Who, FHitResult& Hit)
{
	FCollisionQueryParams Query(FName(TEXT("StandsOn")), false, &Who);
	FCollisionResponseParams Things; Things.CollisionResponse.SetResponse(ECC_Pawn, ECR_Ignore);
	return Who.GetWorld()->LineTraceSingleByChannel(Hit, Who.FloorAt+Who.Up*60., Who.FloorAt-Who.Up*60., ECC_Visibility, Query, Things);
}

void FSpaceDailyLife::FloorIsLevel(const ASpaceNpc& Who, const double Now)
{
	// (Not all of them in the same frame.)
	LevelAt = Who.FloorAt; LevelTill = Now+.45+.02*(Who.GetUniqueID()%11);
	FHitResult Hit;
	const bool bHit = Under(Who, Hit);
	LevelOn = bHit ? Hit.GetComponent() : nullptr; LevelOff = bHit ? Hit.Distance : 0.;
	// (On something that can move they feel for it all the time.)
	if (LevelOn.IsValid() && LevelOn->Mobility == EComponentMobility::Movable && LevelOn->GetOwner() != Who.Site.Get() && !LevelOn->GetOwner()->IsA<APlanetActor>()) { LevelTill = -1.; }
}

bool FSpaceDailyLife::LetsPast(const ASpaceNpc& Who, const double Dt)
{
	// (Two who had been looking at a stall set off into three walking by, and all five went down the arcade in one knot.)
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorLetsPast"));
	if (bPrior || Who.Mood != ASpaceNpc::EMood::Calm || Who.bCrew || bDuty || bInCompany || Errand || Who.ShipAboard() || Who.OnFlightDeck() || Who.Way.IsEmpty() || SeenCm(Who) > 4000.) { return false; }
	if (Who.StreetVelocity.SizeSquared() > 25.*25.) { LetFor = 0.; return false; }
	if (LetFor > 5.) { return false; }
	const FVector Up = Who.Up;
	FVector Dir = FVector::VectorPlaneProject(Who.Way[0]-Who.FloorAt, Up);
	if (Dir.Size() < 60. && Who.Way.Num() > 1) { Dir = FVector::VectorPlaneProject(Who.Way[1]-Who.FloorAt, Up); }
	if (Dir.Size() < 150.) { return false; }
	Dir.Normalize();
	for (const FSpaceDailyLife* Other : All())
	{
		const ASpaceNpc* Npc = Other->Self.Get();
		if (!Npc || Npc == &Who || Npc->GetWorld() != Who.GetWorld() || Npc->bAway || !Npc->IsUpright() || Npc->Sitting > .05 || Npc->StreetVelocity.SizeSquared() < 45.*45.) { continue; }
		const FVector Gap = Npc->FloorAt-Who.FloorAt;
		if (Gap.SizeSquared() > 330.*330. || FMath::Abs(Gap.Dot(Up)) > 120. || FSpaceDailyStreet::Together(Who, *Npc)) { continue; }
		// Where they are in half a second and in a second and a half: near the first steps?
		for (const double In : {.5, 1.5})
		{
			const FVector Then = Gap+Npc->StreetVelocity*In;
			const double X = Then.Dot(Dir), Y = Then.Dot(Up^Dir);
			if (X > -70. && X < 190. && FMath::Abs(Y) < 105.) { LetFor += Dt; return true; }
		}
	}
	return false;
}

bool FSpaceDailyLife::GetOn(ASpaceNpc& Who, const FVector& Dir, const double Dt)
{
	if (FVector::DistSquared(Who.FloorAt, StillAt) > 35.*35.) { StillAt = Who.FloorAt; StillFor = 0.; StillAsked = 0; return false; }
	StillFor += Dt;
	if (StillFor < 1. || StillAsked > 2) { return false; }
	ASpaceNpc* By = nullptr;
	double Best = 105.;
	for (const FSpaceDailyLife* Other : All())
	{
		ASpaceNpc* Npc = const_cast<ASpaceNpc*>(Other->Self.Get()); // (one of them may be asked to step aside)
		if (!Npc || Npc == &Who || Npc->GetWorld() != Who.GetWorld() || FMath::Abs((Npc->FloorAt-Who.FloorAt).Dot(Who.Up)) > 120. || !StaysPut(*Npc)) { continue; }
		const FVector Gap = FVector::VectorPlaneProject(Npc->FloorAt-Who.FloorAt, Who.Up);
		if (Gap.Size() < Best && Gap.Dot(Dir) > .1*Gap.Size()) { Best = Gap.Size(); By = Npc; }
	}
	if (StillAsked == 0)
	{
		StillAsked = 1;
		if (!By || By->bHasSmartClaim) { return false; } // (whoever has a place there keeps it)
		const FVector Side = Who.Up^Dir;
		const double Off = (By->FloorAt-Who.FloorAt).Dot(Side), Way = Off < 0. ? -1. : 1.;
		const bool bGave = FSpaceDailyStreet::StepOver(*By, By->FloorAt+Side*(Way*(88.-FMath::Abs(Off)))) || FSpaceDailyStreet::StepOver(*By, By->FloorAt-Side*(Way*(88.+FMath::Abs(Off))));
		UE_LOG(LogTemp, Display, TEXT("[pass] %s gets no further: %s %s"), *Who.GetName(), *By->GetName(), bGave ? TEXT("steps aside") : TEXT("has no room to"));
	}
	else if (StillFor > 5.)
	{
		// (Nothing helped: they think better of it, and look for something else to do.)
		StillAsked = 3;
		UE_LOG(LogTemp, Display, TEXT("[pass] %s got no further for 5 s%s: turned back"), *Who.GetName(), By ? *FString::Printf(TEXT(" (%s stands there)"), *By->GetName()) : TEXT(""));
		if (By) { Who.Way.Reset(); StillFor = 0.; return true; }
	}
	return false;
}

bool FSpaceDailyLife::StaysPut(const ASpaceNpc& Who)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorShove"));
	if (!bPrior && Who.KneelsThere()) { return true; }
	// (Aboard a ship the passages are narrow and nobody there finds a way round by this file: each gives half, as before.)
	// (Nudged by two centimetres they counted as walking, were nudged again, and their place drew them back: somebody shook on the spot for a second and a half.)
	static const bool bStill = FParse::Param(FCommandLine::Get(), TEXT("StandsStill")); // (until a film has shown it better)
	const bool bInPlace = bStill && Who.bHasSmartClaim && Who.bArrivedAtSmartSlot && Who.Way.IsEmpty();
	if (bPrior || Who.Mood != ASpaceNpc::EMood::Calm || Who.ShipAboard() || Who.OnFlightDeck() || (!bInPlace && Who.StreetVelocity.SizeSquared() > 100.)) { return false; }
	// (Who stands talking in the street still has the rest of their way before them.)
	if (Who.Daily && Who.Daily->bInCompany) { return true; }
	// (Nor is anybody shoved out of a line.)
	if (Who.bThere && Who.Way.IsEmpty() && Who.Errand == ASpaceNpc::EErrand::Browse && Who.ErrandFor > 60.) { return true; }
	return Who.Way.IsEmpty() && ((Who.bHasSmartClaim && Who.bArrivedAtSmartSlot) || (Who.Daily && Who.Daily->bWork));
}

bool FSpaceDailyLife::GoesRound(const ASpaceNpc& Who) { return Who.Daily && Who.Daily->PassFrame && GFrameCounter-Who.Daily->PassFrame <= 1; }
