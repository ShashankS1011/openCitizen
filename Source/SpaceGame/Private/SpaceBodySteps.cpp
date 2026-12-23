#include "SpaceBodySteps.h"
#include "SpaceBodyTape.h"
#include "SpaceAnimInstance.h"
#include "SpaceDailyLife.h"
#include "SpaceSite.h"
#include "SpaceBodyTakes.h"
#include "Components/SkeletalMeshComponent.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/Pawn.h"

using namespace SpaceBody;

namespace
{
	EStride KindOf(const FString& Name)
	{
		const auto Has = [&Name](const TCHAR* Part) { return Name.Contains(Part); };
		if (!(Name.StartsWith(TEXT("MH_M_Relaxed_")) || Name.StartsWith(TEXT("MH_M_Neutral_"))) || Has(TEXT("Crouch")) || Has(TEXT("backstep")) || Has(TEXT("Start_B")) || Has(TEXT("Reface_Stop"))) { return EStride::None; }
		if (Has(TEXT("Reface_Start"))) { return EStride::Away; }
		if (Has(TEXT("Walk_Start_F"))) { return EStride::Start; }
		if (Has(TEXT("Walk_Stop_F"))) { return EStride::Stop; }
		if (Has(TEXT("Stand_Turn"))) { return EStride::Turn; }
		if (Has(TEXT("Walk_Turn"))) { return Has(TEXT("180")) ? EStride::Back : EStride::Corner; }
		return EStride::None;
	}
	FTakes& Takes() { static FTakes The(TEXT("/Game/Animation/MetaHuman/Retargeted/Locomotion/Walk"), &KindOf, true); return The; }
	/** Whether a standing foot is kept where it is: round a corner and into a stop, where a bent take drags it. (On the spot it hardly stirs as it is.) */
	bool Keeps(EStride Kind) { static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStreetFeet")); return !bPrior && (Kind == EStride::Corner || Kind == EStride::Back || Kind == EStride::Stop); }

	/** From one direction to another over the ground, to the right positive. */
	double Bend(const FVector& From, const FVector& To, const FVector& Up)
	{
		return FMath::Atan2(FVector::DotProduct(FVector::CrossProduct(From, To), Up), FVector::DotProduct(From, To));
	}
}

bool FSpaceBodySteps::On() { static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStrideClips")); return !bPrior; }

bool FSpaceBodySteps::Owns(const ASpaceNpc& Who)
{
	if (!Who.Steps.IsValid()) { return false; }
	if (Who.Steps->Moved == GFrameCounter) { return true; }
	// (It is over: the body goes by the route again from this frame on.)
	if (USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Who.BodyMesh()->GetAnimInstance())) { Pose->Stepping.Clip = nullptr; }
	return false;
}

void FSpaceBodySteps::Look(const ASpaceNpc& Who, double Dt)
{
	const USkeletalMeshComponent* Mesh = Who.BodyMesh();
	static const FName Names[2] = {TEXT("foot_l"), TEXT("foot_r")};
	const bool bFollows = Seen+1 == GFrameCounter && Dt > 0.;
	for (int32 S = 0; S < 2; ++S)
	{
		const FVector Now = Mesh->GetSocketTransform(Names[S], RTS_Component).GetLocation();
		const FVector Went = bFollows ? (Now-Foot[S])/Dt : FVector::ZeroVector;
		Stance.Foot[S][0] = Now.X; Stance.Foot[S][1] = Now.Y; Stance.Pace[S][0] = Went.X; Stance.Pace[S][1] = Went.Y;
		Foot[S] = Now;
	}
	Seen = GFrameCounter;
}

void FSpaceBodySteps::Leave(ASpaceNpc& Who, const FVector& Last)
{
	// The body is where the take left it; the place they walk to runs a tenth of a second ahead of that again (SpaceBodyCoast.h).
	Stride.Drop();
	Who.Coast = {};
	if (Pace.Size() > 15.)
	{
		Who.Coast.Told = Pace;
		FVector Floor;
		if (Who.FloorUnder(Who.FloorAt+Pace*.1, Floor) && FMath::Abs(FVector::DotProduct(Floor-Who.FloorAt, Who.Up)) < 6.) { Who.Coast.Off = Who.FloorAt-Floor; Who.FloorAt = Floor; }
	}
	Who.WalkedFrom = Who.FloorAt-Last;
}

bool FSpaceBodySteps::Goes(ASpaceNpc& Who, double Dt)
{
	if (!Who.Steps.IsValid() || !Who.Steps->Stride.On()) { return false; }
	FSpaceBodySteps& Me = *Who.Steps;
	const double Now = Who.GetWorld()->GetTimeSeconds();
	// (Somebody spoke to them, or pushed them, or they were put elsewhere.)
	if (Now-Me.Clock > .15 || FVector::DistSquared(Who.FloorAt, Me.Stood) > 1.5*1.5 || Who.Mood != ASpaceNpc::EMood::Calm) { Me.Stride.Drop(); return false; }
	const double Phase = Me.Stride.Phase();
	const FStride Was = Me.Stride;
	const FSpot D = Me.Stride.Step(Dt);
	const bool bKeeps = Keeps(Me.Stride.Take->Kind);
	if (bKeeps) { Me.Feet.Step(Was, Me.Stride, D, Takes().Swings[Me.Stride.Take->Clip]); }
	const FVector Side = FVector::CrossProduct(Who.Up, Who.Facing), Move = Who.Facing*D.Y-Side*D.X, From = Who.FloorAt;
	const double Far = Move.Size();
	if (Far > .02)
	{
		const bool bFree = Who.Advance(Move, Far/Dt, Dt);
		const FVector Went = FVector::VectorPlaneProject(Who.FloorAt-From, Who.Up);
		if (!bFree || FVector::Dist(Went, Move) > .3+.3*Far)
		{
			// Something is in the way: that step is not taken, and counts as stuck like any other (FollowRoute). The route knows how to go round it.
			Who.FloorAt = From; Who.StuckFor += Dt;
			Me.Pace = FVector::ZeroVector; Me.Leave(Who, FVector::ZeroVector); Me.Stood = From;
			Me.Again = Now+2.; Me.Moved = GFrameCounter;
			return true;
		}
	}
	Who.Facing = FQuat(Who.Up, D.Turn).RotateVector(Who.Facing).GetSafeNormal();
	Who.StuckFor = 0.;
	Me.Pace = Move/Dt;
	Me.Moved = GFrameCounter; Me.Clock = Now;
	if (USpaceAnimInstance* Pose = Cast<USpaceAnimInstance>(Who.BodyMesh()->GetAnimInstance()))
	{
		Pose->Stepping.Clip = Takes().Clips[Me.Stride.Take->Clip].Get();
		Pose->Stepping.Time = static_cast<float>(Me.Stride.Time);
		Pose->Stepping.Phase = static_cast<float>(Phase);
		Pose->Stepping.Frame = GFrameCounter;
		Pose->Stepping.bArmed = false;
		for (int32 S = 0; S < 2; ++S) { Pose->Stepping.Feet[S] = bKeeps ? FVector(Me.Feet.Off[S].X, Me.Feet.Off[S].Y, Me.Feet.Off[S].Turn) : FVector::ZeroVector; }
	}
	if (Me.Stride.Done())
	{
		// (There, or as good as: nobody who has come to a stand shuffles on by a foot's length. A place that has to be met exactly never ends this way, see Begins.)
		if (Me.Stride.Take->Kind == EStride::Stop && Who.Way.Num() == 1 && FVector::Dist2D(FVector::ZeroVector, FVector::VectorPlaneProject(Who.Way[0]-Who.FloorAt, Who.Up)) < 42.) { Who.Way.Reset(); }
		Me.Leave(Who, Move);
	}
	Me.Stood = Who.FloorAt;
	return true;
}

bool FSpaceBodySteps::Can(const ASpaceNpc& Who)
{
	const USpaceAnimInstance* Pose = Who.BodyMesh() ? Cast<USpaceAnimInstance>(Who.BodyMesh()->GetAnimInstance()) : nullptr;
	return On() && Pose && Pose->Stepping.bCan && Who.bIsMetaHumanBody && Who.Mood == ASpaceNpc::EMood::Calm && Who.Sitting <= 0. && !Who.bAway && !Who.OnFlightDeck() && !Who.ShipAboard()
		&& !Who.CounterMotion.Active && !(Who.Daily && (Who.Daily->Errand || Who.Daily->OnDuty())) && Takes().Ready();
}

bool FSpaceBodySteps::SetsOff(const ASpaceNpc& Who)
{
	static const bool bPrior = !FParse::Param(FCommandLine::Get(), TEXT("StreetStart")) || FParse::Param(FCommandLine::Get(), TEXT("PriorStreetStart"));
	if (bPrior || !On() || !Who.bIsMetaHumanBody || Who.Mood != ASpaceNpc::EMood::Calm) { return false; }
	if (Who.Steps.IsValid() && Who.Steps->Stride.On() && Who.GetWorld()->GetTimeSeconds()-Who.Steps->Clock < .15) { return true; }
	if (Who.Coast.Goes().Size() > 16. || Who.StuckFor > 0. || Who.Way.IsEmpty() || !Can(Who) || (Who.Daily && Who.Daily->Company())) { return false; }
	const FVector Way = FVector::VectorPlaneProject(Who.Way[0]-Who.FloorAt, Who.Up).GetSafeNormal(UE_SMALL_NUMBER, Who.Facing);
	for (TActorIterator<APawn> It(Who.GetWorld()); It; ++It)
	{
		const ASpaceNpc* Npc = Cast<ASpaceNpc>(*It);
		if (Npc == &Who || It->IsHidden()) { continue; }
		const FVector Gap = (Npc ? Npc->FloorAt : It->GetActorLocation()-Who.Up*90.)-Who.FloorAt;
		const double Size = Gap.Size();
		if (Size < 95. || (Size < 260. && Gap.Dot(Way) > .5*Size)) { return false; } // (the pavement knows how to go round people)
	}
	return true;
}

FSpaceBodySteps& FSpaceBodySteps::Of(ASpaceNpc& Who)
{
	if (!Who.Steps.IsValid()) { Who.Steps = MakeShared<FSpaceBodySteps>(); Who.Steps->Stride.Taste = (Who.GaitSeed()%997)*.037; }
	return *Who.Steps;
}

bool FSpaceBodySteps::Turns(ASpaceNpc& Who, const FVector& Look, double Dt)
{
	if (!On() || Dt <= 0. || Dt > .1) { return false; }
	if (Owns(Who) || (Who.Steps.IsValid() && Who.Steps->Stride.On() && Who.Steps->Stride.Take->Kind == EStride::Turn && Goes(Who, Dt))) { return true; }
	const double Off = Bend(Who.Facing, Look, Who.Up);
	// (At a seat, a counter or a machine they stand as the place has it.)
	if (FMath::Abs(Off) < .6 || Who.bHasSmartClaim || Who.Coast.Goes().Size() > 6. || !Can(Who)) { return false; }
	FSpaceBodySteps& Me = Of(Who);
	FWanted Want;
	Want.Kind = EStride::Turn; Want.To.Turn = Off;
	Me.Stride.Size = FMath::Max(.5, Who.GetActorScale3D().Z);
	Me.Stride.Own = 1.+.08*FMath::Sin(5.1*Me.Stride.Taste+Who.GetWorld()->GetTimeSeconds());
	if (!Me.Stride.Choose(Takes().All, Want)) { return false; }
	if (SpaceBodyTape::On())
	{
		FVector Back = Look;
		// (Somebody turned away and straight back every six seconds, and nothing said what for.)
		UE_LOG(LogTemp, Display, TEXT("[turn] %u %s %.0f degrees: errand %d, there %d, way %d, pause %.1f, slot %d, talks %d%d%d, chat %d, company %d, fetching %d, act %s"), Who.GetUniqueID(), *Who.GetName(), FMath::RadiansToDegrees(Off),
			int32(Who.Errand), Who.bThere, Who.Way.Num(), Who.Pause, Who.IsArrivedAtSmartSlot(), Who.bInDialogue, Who.StreetPeer.IsValid(), Who.bYieldingConversationForPlayer, Who.ChatWith.IsValid(), Who.Daily && Who.Daily->Company(), Who.Daily && Who.Daily->TurnsBack(Back), Who.Daily ? ANSI_TO_TCHAR(SpaceDaily::ActOf(Who.Daily->Act()).Words) : TEXT("-"));
	}
	Me.Feet.Begin();
	Me.Clock = Who.GetWorld()->GetTimeSeconds(); Me.Stood = Who.FloorAt;
	return Goes(Who, Dt);
}

void FSpaceBodySteps::Held(ASpaceNpc& Who, double Speed, const FVector& Pushed, double Dt)
{
	if (!SpaceBodyTape::On() || Dt <= 0. || Who.NearCm > 3000. || Who.Mood != ASpaceNpc::EMood::Calm || Who.bThere || Who.Way.IsEmpty()) { return; }
	FSpaceBodySteps& Me = Of(Who);
	if (Me.Watched <= 0.) { Me.From = Who.WalkedFrom; Me.Shoved = FVector::ZeroVector; Me.Told = Me.Halted = 0.; }
	Me.Watched += Dt; Me.Told += Speed*Dt; Me.Halted += Speed < 1. ? Dt : 0.; Me.Shoved += Pushed; Me.Quiet -= Dt;
	if (Me.Watched < 1.) { return; }
	const double Went = FVector::Dist(Who.FloorAt, Me.From);
	if (Went < 45. && Me.Quiet <= 0.)
	{
		Me.Quiet = 2.;
		FString Near;
		for (TActorIterator<APawn> It(Who.GetWorld()); It; ++It)
		{
			const ASpaceNpc* Npc = Cast<ASpaceNpc>(*It);
			const FVector Gap = (Npc ? Npc->FloorAt : It->GetActorLocation()-Who.Up*90.)-Who.FloorAt;
			if (Npc == &Who || Gap.Size() > 130.) { continue; }
			Near += FString::Printf(TEXT(" %s%s %.0f cm at %.0f"), Npc ? *FString::FromInt(It->GetUniqueID()) : TEXT("player"), It->IsHidden() ? TEXT(" (hidden)") : TEXT(""), Gap.Size(), FMath::RadiansToDegrees(Bend(Who.Facing, Gap.GetSafeNormal(), Who.Up)));
		}
		UE_LOG(LogTemp, Display, TEXT("[held] %u %s went %.0f of %.0f cm in a second, stood %.2f s of it, pushed %.0f cm: way %d (next %.0f cm, at %.0f), errand %d, stuck %.1f, round %.1f, pause %.1f, take %d, hauls %d, viewer %.0f cm; near:%s"),
			Who.GetUniqueID(), *Who.GetName(), Went, Me.Told, Me.Halted, Me.Shoved.Size(), Who.Way.Num(), FVector::Dist(Who.Way[0], Who.FloorAt),
			FMath::RadiansToDegrees(Bend(Who.Facing, (Who.Way[0]-Who.FloorAt).GetSafeNormal(), Who.Up)), int32(Who.Errand), Who.StuckFor, Who.RoundFor, Who.Pause, Me.Stride.On(), Who.Daily && Who.Daily->Errand, Who.NearCm, *Near);
	}
	Me.Watched = 0.;
}

bool FSpaceBodySteps::Begins(ASpaceNpc& Who, double Speed, const FVector& Dir, double Left, double Dt)
{
	if (!On() || Dt <= 0. || Dt > .1) { return false; }
	if (Speed < 60. || Speed > 190. || Who.StuckFor > 0. || !Can(Who)) { return false; }
	FSpaceBodySteps& Me = Of(Who);
	if (Who.GetWorld()->GetTimeSeconds() < Me.Again) { return false; }
	Me.Look(Who, Dt);

	const double Scale = FMath::Max(.5, Who.GetActorScale3D().Z), Now = Who.Coast.Goes().Size(), Off = Bend(Who.Facing, Dir, Who.Up);
	const FVector Side = FVector::CrossProduct(Who.Up, Who.Facing);
	FWanted Want;
	Want.Speed = Now; Want.Pace = Now < 60. ? Speed : Now; Want.Feet = Me.Stance;
	const auto Leg = [&Who](int32 I) { return FVector::VectorPlaneProject(Who.Way[I]-(I ? Who.Way[I-1] : Who.FloorAt), Who.Up); };
	const double Next = Who.Way.Num() > 1 ? Bend(Dir, Leg(1).GetSafeNormal(UE_SMALL_NUMBER, Dir), Who.Up) : 0.;
	Want.Straight = Left;
	for (int32 I = 1; I < Who.Way.Num() && FMath::Abs(Bend(Dir, Leg(I).GetSafeNormal(UE_SMALL_NUMBER, Dir), Who.Up)) < .3; ++I) { Want.Straight += Leg(I).Size(); }
	bool bRounds = false;
	if (Now < 16.)
	{
		Want.Kind = FMath::Abs(Off) < .6 ? EStride::Start : EStride::Away;
		Want.To.Turn = Off;
		// (What they do with a few steps is not worth a beginning and an end.)
		if (Want.Straight < 150.) { return false; }
	}
	else if (Now < 60.) { return false; }
	else if (FMath::Abs(Off) > 1.9)
	{
		Want.Kind = EStride::Back; Want.bSoon = true; Want.To.Turn = Off;
	}
	else if (FMath::Abs(Off) > .3) { return false; }
	else if (FMath::Abs(Next) > .85 && Left < 260.)
	{
		Want.Kind = FMath::Abs(Next) > 2.2 ? EStride::Back : EStride::Corner;
		Want.To = {0., Left-FVector::DotProduct(Who.Coast.Off, Dir), Next+Off};
		Want.Straight = Leg(1).Size();
		bRounds = true;
	}
	else if (Who.Way.Num() == 1 && !Who.bHasSmartClaim && Left < 290.)
	{
		const FVector To = Who.Way[0]-Who.FloorAt-Who.Coast.Off;
		Want.Kind = EStride::Stop;
		Want.To = {-FVector::DotProduct(To, Side), FVector::DotProduct(To, Who.Facing), Off};
	}
	else { return false; }
	Me.Stride.Size = Scale;
	// (Nobody sets off twice exactly as briskly.)
	Me.Stride.Own = Want.Kind <= EStride::Away ? 1.+.03*FMath::Sin(5.1*Me.Stride.Taste+Who.GetWorld()->GetTimeSeconds()) : 1.;
	if (!Me.Stride.Choose(Takes().All, Want, FStride::Patience(Want, Left)))
	{
		if (SpaceBodyTape::On() && Now < 16. && Me.Quiet <= 0. && Who.NearCm < 3000.)
		{
			Me.Quiet = 2.;
			UE_LOG(LogTemp, Display, TEXT("[start] %u %s: nothing fits %.0f degrees at %.0f cm/s with %.0f cm to go"), Who.GetUniqueID(), *Who.GetName(), FMath::RadiansToDegrees(Off), Speed, Want.Straight);
		}
		return false;
	}
	// From here the body itself is where they are.
	if (FVector Floor; Who.Coast.Off.SizeSquared() > .01 && Who.FloorUnder(Who.FloorAt+Who.Coast.Off, Floor)) { Who.FloorAt = Floor; }
	Who.Coast = {}; Who.WalkedFrom = Who.FloorAt;
	if (bRounds) { Who.Way.RemoveAt(0); }
	Me.Feet.Begin();
	Me.Clock = Who.GetWorld()->GetTimeSeconds(); Me.Stood = Who.FloorAt;
	return Goes(Who, Dt);
}
