#include "SpaceCarryLife.h"

#include "Components/SceneComponent.h"
#include "Components/SkeletalMeshComponent.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "SpaceDailyLife.h"
#include "SpaceDailyPose.h"
#include "SpaceDailyProps.h"
#include "SpaceDailyStreet.h"
#include "SpaceSite.h"

using namespace SpaceCarry;

/** A place in words, for the log: the nearest pad or whoever sells something close by. */
FString FSpaceCarryErrand::Where(const ASpaceNpc& Who, const FVector& At)
{
	if (!Who.Site) { return TEXT("nowhere"); }
	double Best = 1500.;
	FString Words;
	for (const AActor* Actor : Who.Site->Folk())
	{
		const ASpaceNpc* Each = Cast<ASpaceNpc>(Actor);
		if (!Each || Each == &Who || (Each->RawRole != TEXT("trader") && Each->RawRole != TEXT("merchant") && Each->RawRole != TEXT("bartender"))) { continue; }
		if (const double Off = FVector::Dist(Each->FloorAt, At); Off < Best) { Best = Off; Words = FString::Printf(TEXT("%.0f m from a %s"), Off*.01, *Each->RawRole); }
	}
	if (!Words.IsEmpty()) { return Words; }
	Best = 1.e9;
	for (const auto& Pad : Who.Site->Pads())
	{
		if (const double Off = FVector::Dist(Pad.CentreCm, At); Off < Best) { Best = Off; Words = FString::Printf(TEXT("%.0f m from %s"), Off*.01, *Pad.Name); }
	}
	return Words.IsEmpty() ? TEXT("in the open") : Words;
}
/** Every load on record: who, what, where, and what became of it. */
void FSpaceCarryErrand::Tell(const ASpaceNpc& Who, const ELoad Load, const TCHAR* Does, const FVector& At)
{
	UE_LOG(LogTemp, Display, TEXT("[load] %s, %s: %s %s, %s"), *Who.GetName(), *Who.RawRole, ANSI_TO_TCHAR(LoadOf(Load).Words), Does, *Where(Who, At));
}

FSpaceCarryErrand::~FSpaceCarryErrand()
{
	// (Whoever had it is gone: it stands where it was wanted.)
	USceneComponent* Thing = Part.Get();
	if (Pair) { Pair->bOff = true; }
	if (bOwn) { if (bHeld && Thing) { Thing->DestroyComponent(); } return; }
	if (bHeld && Thing && Base.IsValid())
	{
		Thing->AttachToComponent(Base.Get(), FAttachmentTransformRules::KeepWorldTransform);
		Thing->SetRelativeLocationAndRotation(To.GetLocation(), To.GetRotation());
		SpaceDailyProps::BendSack(Thing, 0.);
	}
}

TSharedPtr<FSpaceCarryErrand> FSpaceCarryErrand::Of(const ASpaceNpc& Who)
{
	return Who.Daily ? Who.Daily->Errand : nullptr;
}

bool FSpaceCarryErrand::GiveTwo(ASpaceNpc& Left, ASpaceNpc& Right, USceneComponent* Part, USceneComponent* Base, const FTransform& From, const FTransform& To, const TArray<FVector>& Over)
{
	if (!Part || !Base) { return false; }
	const TSharedPtr<FPair> P = MakeShared<FPair>();
	const FTransform At = Base->GetComponentTransform();
	P->Who[0] = &Left; P->Who[1] = &Right;
	P->At = At.TransformPosition(From.GetLocation()); P->Ahead = At.TransformVectorNoScale(From.GetUnitAxis(EAxis::X)).GetSafeNormal();
	for (const FVector& Each : Over) { P->Way.Add(At.TransformPosition(Each)); }
	P->Way.Add(At.TransformPosition(To.GetLocation()));
	const double Off = StandOff(LoadOf(ELoad::Trunk));
	for (int32 I = 0; I < 2; ++I)
	{
		ASpaceNpc& Who = I ? Right : Left;
		if (!Who.Daily) { Who.Daily = MakeShared<FSpaceDailyLife>(); }
		TSharedPtr<FSpaceCarryErrand> One = MakeShared<FSpaceCarryErrand>();
		One->Kind = ELoad::Trunk; One->Part = Part; One->Base = Base; One->From = From; One->To = To; One->Pair = P; One->Mine = I;
		One->Seed = Who.AppearanceSeed*31u+71u;
		Who.Daily->Errand = One;
		const FVector Side = FVector::CrossProduct(Who.Up, P->Ahead).GetSafeNormal()*(I ? 1. : -1.), Spot = P->At+Side*Off-P->Ahead*TrunkAhead;
		Who.Way.Reset();
		// (From behind it, round the end, not over it.)
		const FVector Behind = Spot-P->Ahead*95.;
		if ((Who.Feet()-Spot).Dot(P->Ahead) > -40. || FMath::Abs((Who.Feet()-P->At).Dot(Side)) < Off-20.) { Who.Way.Add(Behind+Side*20.); }
		Who.Way.Add(Spot);
		for (FVector& Point : Who.Way) { FVector Floor; if (Who.FloorUnder(Point+Who.Up*20., Floor)) { Point = Floor; } }
	}
	return true;
}

FTransform FSpaceCarryErrand::TrunkNow(const FPair& P, const FVector& Up) const
{
	// From the ground to where two hanging arms have it, and with each step a little down and up again.
	const double Has = P.Body.Now().bHas ? SpaceDaily::Ease(P.Body.Now().Up) : 0.;
	const double Bob = 1.1*FMath::Sin(P.Beat)*FMath::SmoothStep(20., 80., P.Going);
	return FTransform(FRotationMatrix::MakeFromXZ(P.Ahead, Up).ToQuat()*FQuat(FVector::ForwardVector, .010*FMath::Sin(P.Beat*.5+.7)*Has), P.At+Up*(TrunkHigh(P.Body.Now())+Has*Bob));
}

/** Once a frame, by whichever of them is first: where the trunk goes, and what both do. */
void FSpaceCarryErrand::LeadTwo(ASpaceNpc& Who, const double Dt)
{
	FPair& P = *Pair;
	if (P.Frame == GFrameCounter) { return; }
	P.Frame = GFrameCounter;
	P.Since += Dt;
	const auto Turn = [&](const EStep Next) { P.Step = Next; P.Since = 0.; };
	P.Body.Advance(Dt, P.Step == EStep::Bring && P.Going > 18.);
	switch (P.Step)
	{
	case EStep::Fetch: if (P.bReady[0] && P.bReady[1]) { Turn(EStep::Face); } break;
	case EStep::Face: if (P.Since > .5) { P.Body.Take(ELoad::Trunk, Seed); Tell(Who, ELoad::Trunk, TEXT("taken up by two"), P.At); Turn(EStep::Lift); } break;
	case EStep::Lift: if (P.Body.Holding() && P.Since > .3) { Turn(EStep::Bring); } break;
	case EStep::Bring:
	{
		if (P.Since < .35) { break; }
		const auto Flat = [&](const FVector& V) { return FVector::VectorPlaneProject(V, Who.Up); };
		while (P.Way.Num() > 1 && Flat(P.Way[0]-P.At).Size() < 170.) { P.Way.RemoveAt(0); }
		const FVector Gap = Flat(P.Way[0]-P.At);
		const bool bLast = P.Way.Num() == 1;
		const double Left = Gap.Dot(P.Ahead);
		// (No nearer for four seconds: there is no way for the two of them, and it is set down where they are.)
		if (P.Way.Num() != P.Legs || Gap.Size() < P.Near-12.) { P.Legs = P.Way.Num(); P.Near = Gap.Size(); P.Stuck = 0.; } else { P.Stuck += Dt; }
		const bool bGiveUp = P.Stuck > 4. || P.Since > 90.;
		if (bGiveUp || (bLast && Left < 1.))
		{
			Tell(Who, ELoad::Trunk, bGiveUp && Gap.Size() > 60. ? TEXT("set down by both on the way") : TEXT("delivered by two"), P.At);
			P.Going = 0.; P.Body.Put(); Turn(EStep::Set);
			break;
		}
		const double Off = FMath::Atan2(FVector::CrossProduct(P.Ahead, Gap).Dot(Who.Up), Left), Pace = P.Body.Pace();
		const double Want = FMath::Min(Pace*(1.-.35*FMath::Min(1., FMath::Abs(Off))), bLast ? FMath::Sqrt(2.*80.*FMath::Max(Left-.8, 0.))+8. : Pace);
		P.Going = Want > P.Going ? FMath::Min(Want, P.Going+80.*Dt) : FMath::Max(Want, P.Going-150.*Dt);
		if (!bLast || Gap.Size() > 50.) { P.Ahead = P.Ahead.RotateAngleAxis(FMath::Clamp(FMath::RadiansToDegrees(Off)*1.6, -26., 26.)*Dt*FMath::SmoothStep(10., 60., P.Going), Who.Up); }
		P.At += P.Ahead*(P.Going*Dt);
		if (FVector Floor; Who.FloorUnder(P.At+Who.Up*20., Floor) && FMath::Abs((Floor-P.At).Dot(Who.Up)) < 20.) { P.At = Floor; }
		P.Beat += Dt*P.Going/62.*UE_DOUBLE_PI;
		break;
	}
	case EStep::Set: if (P.Body.Idle()) { Turn(EStep::Done); } break;
	default: break;
	}
}

bool FSpaceCarryErrand::WalkTwo(ASpaceNpc& Who, const double Dt, double& Speed, FVector& Look)
{
	FPair& P = *Pair;
	// (The other one is gone, or has let go: so does this one.)
	if (P.bOff || !P.Who[1-Mine].IsValid())
	{
		// (Not left in the air by whoever is still there.)
		if (USceneComponent* Thing = Part.Get(); Thing && P.Body.Now().bHas && P.Step != EStep::Done)
		{
			Thing->SetWorldLocationAndRotation(P.At, FRotationMatrix::MakeFromXZ(P.Ahead, Who.Up).ToQuat());
			P.Step = EStep::Done; Tell(Who, Kind, TEXT("put down, the other is gone"), P.At);
		}
		Step = EStep::Done;
		return false;
	}
	Since += Dt;
	Speed = 0.;
	if (P.Step == EStep::Fetch)
	{
		if (!P.bReady[Mine])
		{
			if (Head(Who, 118., Dt, Speed, Look)) { return true; }
			static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorPairOff"));
			const FVector Spot = P.At+FVector::CrossProduct(Who.Up, P.Ahead).GetSafeNormal()*(Mine ? 1. : -1.)*StandOff(LoadOf(ELoad::Trunk))-P.Ahead*TrunkAhead;
			if (!bPrior && !Stands(Who, Spot))
			{
				if (!Who.Way.IsEmpty() || Again(Who)) { return true; }
				// (Nobody lifts it alone: the other is free as well.)
				P.bOff = true; Tell(Who, Kind, TEXT("left where it is, no way to it"), P.At);
				return true;
			}
			Look = P.Ahead;
			P.bReady[Mine] = Who.Facing.Dot(P.Ahead) > .996 && !Who.Daily->Shown().Shown.On();
		}
		Look = P.Ahead;
		if (!P.bReady[1-Mine])
		{
			P.Waited += Dt;
			if (P.Waited > 20.) { P.bOff = true; Tell(Who, Kind, TEXT("left where it is, the other never came"), P.At); }
			return true;
		}
	}
	LeadTwo(Who, Dt);
	Look = P.Ahead;
	if (P.Step == EStep::Done) { Step = EStep::Done; return false; }
	if (P.Step == EStep::Bring)
	{
		const FVector Was = Who.FloorAt, Spot = P.At+FVector::CrossProduct(Who.Up, P.Ahead).GetSafeNormal()*(Mine ? 1. : -1.)*StandOff(LoadOf(ELoad::Trunk))-P.Ahead*TrunkAhead;
		FVector Floor;
		Who.FloorAt = Who.FloorUnder(Spot+Who.Up*20., Floor) ? Floor : Spot;
		Who.StuckFor = 0.;
		const FVector Went = FVector::VectorPlaneProject(Who.FloorAt-Was, Who.Up);
		Speed = Dt > 1.e-4 ? FMath::Min(Went.Size()/Dt, 200.) : 0.;
		if (Speed < 3.) { Speed = 0.; } else { Who.MoveDir = Went.GetSafeNormal(); }
	}
	return true;
}

void FSpaceCarryErrand::ShowTwo(ASpaceNpc& Who, FSpaceDailyPose& Out, const double Dt)
{
	FPair& P = *Pair;
	Out.LoadPart = nullptr;
	if (P.Step == EStep::Fetch || P.Step == EStep::Face || P.bOff) { Out.Carry = {}; return; }
	Out.Carry = P.Body.Now();
	// The one on the left has it at their right hand. (And each keeps their own way of standing to it.)
	Out.Carry.bMirrored = Mine == 1;
	Out.Carry.Body.Turn += .10*Out.Carry.Knees;
	Out.Work = TrunkNow(P, Who.Up); Out.bWork = true;
	if (USceneComponent* Thing = Part.Get(); Thing && P.Body.Now().bHas) { Thing->SetWorldLocationAndRotation(Out.Work.GetLocation(), Out.Work.GetRotation()); }
	else if (Thing && P.Step == EStep::Set) { Thing->SetWorldLocationAndRotation(P.At, FRotationMatrix::MakeFromXZ(P.Ahead, Who.Up).ToQuat()); }
}

bool FSpaceCarryErrand::Enough(const ASpaceSite& Site, const FVector& At)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorPorters"));
	if (bPrior) { return false; }
	int32 All = 0, With = 0;
	for (const AActor* Actor : Site.Folk())
	{
		const ASpaceNpc* Each = Cast<ASpaceNpc>(Actor);
		if (!IsValid(Each) || Each->IsAway() || FVector::DistSquared(Each->FloorAt, At) > 4000.*4000.) { continue; }
		++All;
		if (const auto Job = Of(*Each); Job && !Job->Over()) { ++With; }
	}
	return With+1 > FMath::Max(1., All/7.);
}

bool FSpaceCarryErrand::Haul(ASpaceNpc& Who, const double Whether, const double What)
{
	static const bool bOff = FParse::Param(FCommandLine::Get(), TEXT("PriorCarry"));
	const FString& Role = Who.RawRole;
	const bool bWorks = Role == TEXT("worker") || Role == TEXT("mechanic") || Role == TEXT("dockhand") || Role.Contains(TEXT("loader")), bSells = Role == TEXT("merchant") || Role == TEXT("trader");
	if (bOff || !Who.Site || !Who.Daily || Who.Daily->Errand || Who.bHasSmartClaim || Who.bCrew || Who.bFighter || Whether > (bWorks ? .24 : bSells ? .14 : .05)) { return false; }
	if (Whether > 0. && Enough(*Who.Site, Who.FloorAt)) { return false; } // (nought: whoever asks has settled it)
	static const ELoad Works[] = {ELoad::Carton, ELoad::Tote, ELoad::Case, ELoad::Sack, ELoad::Tote, ELoad::Crate, ELoad::Case, ELoad::Kit, ELoad::Kit, ELoad::Tow}, Folk[] = {ELoad::Parcel, ELoad::Parcel, ELoad::Carton};
	const ELoad Load = bWorks ? Works[FMath::Min(9, static_cast<int32>(What*10.))] : Folk[FMath::Min(2, static_cast<int32>(What*3.))];
	const uint32 Seed = Who.AppearanceSeed*31u+static_cast<uint32>(What*9999.)+7u;
	USceneComponent* Part = SpaceDailyProps::MakeLoad(Load, Who, Who.Body, Seed);
	if (!Part) { return false; }
	TSharedPtr<FSpaceCarryErrand> One = MakeShared<FSpaceCarryErrand>();
	One->Kind = Load; One->Part = Part; One->Base = Who.Site->GetRootComponent(); One->Seed = Seed;
	One->bHeld = One->bOwn = true;
	One->Step = EStep::Haul;
	One->Body.Has(Load, Seed);
	Who.Daily->Errand = One;
	Tell(Who, Load, TEXT("their own, on their way with it"), Who.FloorAt);
	return true;
}

TSharedPtr<FSpaceCarryErrand> FSpaceCarryErrand::Give(ASpaceNpc& Who, const ELoad Load, USceneComponent* Part, USceneComponent* Base,
	const FTransform& From, const FTransform& To, const TArray<FVector>& There, const TArray<FVector>& Over)
{
	if (!Part || !Base || Load == ELoad::None) { return nullptr; }
	if (!Who.Daily) { Who.Daily = MakeShared<FSpaceDailyLife>(); }
	TSharedPtr<FSpaceCarryErrand> One = MakeShared<FSpaceCarryErrand>();
	One->Kind = Load; One->Part = Part; One->Base = Base; One->From = From; One->To = To;
	One->There = There; One->Across = Over;
	One->Seed = Who.AppearanceSeed*31u+static_cast<uint32>(Load)*7919u+static_cast<uint32>(FMath::Abs(From.GetLocation().X)*3.)+17u;
	Who.Daily->Errand = One;
	const FTransform At = Base->GetComponentTransform();
	// (It is taken from where it is: a pallet however it was left, anything else where it fell when they dropped it.)
	const FTransform Lies = Part->GetComponentTransform().GetRelativeTransform(At);
	if (Load == ELoad::Pallet || FVector::Dist(Lies.GetLocation(), From.GetLocation()) > 4.)
	{
		One->From = FTransform(FRotationMatrix::MakeFromZX(FVector::UpVector, Lies.GetUnitAxis(EAxis::X)).ToQuat(), Lies.GetLocation());
	}
	const double Off = StandOff(LoadOf(Load));
	Who.Way.Reset();
	for (const FVector& Point : There) { Who.Way.Add(At.TransformPosition(Point)); }
	Who.Way.Add(At.TransformPosition(One->From.GetLocation()-One->From.GetUnitAxis(EAxis::X)*Off));
	// (Their place is on the ground they walk on, whatever the load stands on.)
	for (FVector& Point : Who.Way) { FVector Floor; if (Who.FloorUnder(Point+Who.Up*20., Floor)) { Point = Floor; } }
	return One;
}

void FSpaceCarryErrand::Go(ASpaceNpc& Who, USceneComponent* Base, const TArray<FVector>& Points)
{
	if (!Base || Points.IsEmpty()) { return; }
	if (!Who.Daily) { Who.Daily = MakeShared<FSpaceDailyLife>(); }
	TSharedPtr<FSpaceCarryErrand> One = MakeShared<FSpaceCarryErrand>();
	One->Base = Base; One->bGo = true;
	Who.Daily->Errand = One;
	Who.Way.Reset();
	for (const FVector& Point : Points)
	{
		FVector& At = Who.Way.Add_GetRef(Base->GetComponentTransform().TransformPosition(Point)), Floor;
		if (Who.FloorUnder(At+Who.Up*20., Floor)) { At = Floor; }
	}
}

/** Whether they stand where the load can be reached, square before it: a walk may end a foot short or to one side, and from
 * there the arm went out sideways through the ribs. If not, a last step or two straight to the spot, where nothing is between. */
bool FSpaceCarryErrand::Stands(ASpaceNpc& Who, const FVector& Spot)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorStand"));
	const double Off = FVector::VectorPlaneProject(Spot-Who.FloorAt, Who.Up).Size();
	if (Off <= (bPrior ? 40. : 7.)) { return true; }
	if (bPrior || Nudged >= 2 || Off > 105.) { return false; }
	FVector Floor;
	if (!Who.FloorUnder(Spot+Who.Up*20., Floor) || FMath::Abs((Floor-Who.FloorAt).Dot(Who.Up)) > 25. || !FSpaceDailyStreet::Clear(Who, Who.FloorAt, Floor)) { return false; }
	++Nudged;
	Who.Way.Reset(); Who.Way.Add(Floor);
	return false;
}

/** The rest of the same way once more, twice at the most. */
bool FSpaceCarryErrand::Again(ASpaceNpc& Who)
{
	if (Tried >= 2 || WayWas.IsEmpty())
	{
		UE_LOG(LogTemp, Display, TEXT("[carry] %s gives up the way %s"), *Who.GetName(), Step == EStep::Fetch ? TEXT("to a load") : TEXT("with a load"));
		return false;
	}
	++Tried; Who.Way = WayWas;
	return true;
}

/** Along the way they have, off gently and to a gentle stop, and never backwards. */
bool FSpaceCarryErrand::Head(ASpaceNpc& Who, const double Pace, const double Dt, double& Speed, FVector& Look)
{
	if (Who.Way.IsEmpty()) { Going = 0.; return false; }
	WayWas = Who.Way;
	const FVector Gap = FVector::VectorPlaneProject(Who.Way[0]-Who.FloorAt, Who.Up);
	double Left = Gap.Size();
	for (int32 I = 1; I < Who.Way.Num(); ++I) { Left += FVector::Dist(Who.Way[I], Who.Way[I-1]); }
	const FVector Ahead = Gap.GetSafeNormal(UE_SMALL_NUMBER, Who.Facing);
	Look = Ahead;
	// With a load they turn first and go then.
	const double Faces = FVector::DotProduct(Who.Facing, Ahead), May = Left < 24. ? 1. : FMath::SmoothStep(.55, .93, Faces);
	const double Want = FMath::Min(Pace*May, FMath::Sqrt(2.*130.*FMath::Max(Left-1.5, 0.))+16.);
	Going = Want > Going ? FMath::Min(Want, Going+170.*Dt) : FMath::Max(Want, Going-300.*Dt);
	Speed = Going;
	if (Going < 1.) { Speed = 0.; return true; }
	if (Who.Way.Num() == 1 && Left < 110.)
	{
		// Up to the thing itself. (The usual step feels half a metre ahead and would stop short of it.)
		FVector Floor;
		const FVector On = Who.FloorAt+Ahead*FMath::Min(Going*Dt, Left);
		if (Left < 1.2 || !Who.FloorUnder(On+Who.Up*20., Floor) || FMath::Abs((Floor-On).Dot(Who.Up)) > 30.) { Who.Way.Reset(); Speed = Going = 0.; return false; }
		Who.FloorAt = Floor; Who.MoveDir = Ahead; Who.StuckFor = 0.;
		return true;
	}
	const bool bOn = Who.FollowRoute(Going, Dt);
	if (!bOn) { Speed = 0.; Going = 0.; }
	return bOn;
}

bool FSpaceCarryErrand::Steer(ASpaceNpc& Who, const double Pace, const double Dt, double& Speed, FVector& Look)
{
	constexpr double Round = 118.;
	const auto Flat = [&](const FVector& V) { return FVector::VectorPlaneProject(V, Who.Up); };
	const FVector Ahead = Flat(Who.Facing).GetSafeNormal();
	// (Round a corner, not over it. And the last one is past when it lies beside or behind them.)
	while (Who.Way.Num() > 1 && Flat(Who.Way[0]-Who.FloorAt).Size() < Round) { Who.Way.RemoveAt(0); }
	if (Who.Way.IsEmpty()) { Speed = Going = 0.; return false; }
	const FVector Gap = Flat(Who.Way[0]-Who.FloorAt);
	const bool bLast = Who.Way.Num() == 1;
	const double Left = Gap.Dot(Ahead);
	if (bLast && (Left < 1.5 || Since > 40.)) { Who.Way.Reset(); Speed = Going = 0.; return false; }
	const double Off = FMath::Atan2(FVector::CrossProduct(Ahead, Gap).Dot(Who.Up), Left);
	// It is only ever led round a little at a time.
	const double Most = .30*FMath::SmoothStep(8., 60., Going);
	Look = Ahead.RotateAngleAxis(FMath::RadiansToDegrees(FMath::Clamp(bLast && Gap.Size() < 45. ? 0. : Off, -Most, Most)), Who.Up);
	const double Want = FMath::Min(Pace*(1.-.42*FMath::Min(1., FMath::Abs(Off)/.8)), bLast ? FMath::Sqrt(2.*60.*FMath::Max(Left-1., 0.))+9. : Pace);
	// (It takes some moving, and some stopping.)
	Going = Want > Going ? FMath::Min(Want, Going+62.*Dt) : FMath::Max(Want, Going-110.*Dt);
	FVector Floor;
	const FVector On = Who.FloorAt+Ahead*(Going*Dt);
	if (!Who.FloorUnder(On+Who.Up*20., Floor) || FMath::Abs((Floor-On).Dot(Who.Up)) > 20.) { Who.Way.Reset(); Speed = Going = 0.; return false; }
	Who.FloorAt = Floor; Who.MoveDir = Ahead; Who.StuckFor = 0.; Speed = Going;
	return true;
}

/** A step back, their face still to where they stood. */
bool FSpaceCarryErrand::Backwards(ASpaceNpc& Who, const double Dt, double& Speed, FVector& Look)
{
	Look = Who.Facing;
	const double Time = BackCm/38., T = Since/FMath::Max(Time, .1);
	if (BackCm <= 0. || T >= 1.) { Speed = 0.; return false; }
	const double Pace = 38.*1.5*FMath::Clamp(FMath::Min(T, 1.-T)*3., .12, 1.);
	FVector Floor;
	const FVector Way = -FVector::VectorPlaneProject(Who.Facing, Who.Up).GetSafeNormal(), On = Who.FloorAt+Way*(Pace*Dt);
	if (!Who.FloorUnder(On+Who.Up*20., Floor) || FMath::Abs((Floor-On).Dot(Who.Up)) > 20.) { Speed = 0.; return false; }
	Who.FloorAt = Floor; Who.MoveDir = Way; Speed = Pace;
	return true;
}

bool FSpaceCarryErrand::PutBy(ASpaceNpc& Who, const double Dt)
{
	static const bool bPrior = FParse::Param(FCommandLine::Get(), TEXT("PriorSetDown"));
	const bool bStands = Who.StreetVelocityCm() < 6. && Who.Way.IsEmpty() && Who.Sitting < .02 && Who.Mood == ASpaceNpc::EMood::Calm;
	StillFor = bStands ? StillFor+Dt : 0.;
	TryIn -= Dt;
	USceneComponent* Thing = Part.Get();
	const UWorld* World = Who.GetWorld();
	// (Not for a moment's halt, and not what goes on its own wheels.)
	if (bPrior || !bStands || StillFor < 1.3 || TryIn > 0. || !bOwn || !bHeld || !Thing || !Base.IsValid() || !World || Kind == ELoad::Tow || Kind == ELoad::Pallet || FMath::Max(Who.Pause, Who.bThere ? Who.ErrandFor : 0.) < 8. || FSpaceDailyLife::SeenCm(Who) > 6000. || !Body.Holding()) { return false; }
	TryIn = 4.;
	const FLoad& Load = LoadOf(Kind);
	const FVector Up = Who.Up, Ahead = FVector::VectorPlaneProject(Who.Facing, Up).GetSafeNormal();
	FCollisionQueryParams Query(SCENE_QUERY_STAT(CarryPutBy), true, &Who);
	for (const double Turn : {0., 42., -42., 80., -80., 118., -118.})
	{
		const FVector Way = Ahead.RotateAngleAxis(Turn, Up), Side = Up^Way;
		const FVector Mid = Who.FloorAt+Way*StandOff(Load);
		FHitResult Hit;
		double Low = 1.e6, High = -1.e6;
		bool bGood = true;
		for (int32 I = 0; I < 5 && bGood; ++I)
		{
			const FVector At = Mid+(I < 4 ? Way*((I&1 ? .5 : -.5)*Load.Deep)+Side*((I&2 ? .5 : -.5)*Load.Wide) : FVector::ZeroVector);
			bGood = World->LineTraceSingleByChannel(Hit, At+Up*60., At-Up*20., ECC_Visibility, Query) && !Hit.bStartPenetrating && Hit.ImpactNormal.Dot(Up) > .97;
			const double Z = (Hit.ImpactPoint-Who.FloorAt).Dot(Up);
			Low = FMath::Min(Low, Z); High = FMath::Max(High, Z);
		}
		if (!bGood || High-Low > 2. || FMath::Abs(High) > 8.) { continue; }
		const FQuat Lies = FRotationMatrix::MakeFromXZ(Way, Up).ToQuat();
		const FVector Half(.5*Load.Deep+3., .5*Load.Wide+3., .5*Load.High);
		if (World->OverlapAnyTestByChannel(Mid+Up*(High+Half.Z+5.), Lies, ECC_Visibility, FCollisionShape::MakeBox(Half), Query) || World->OverlapAnyTestByChannel(Mid+Up*(High+Half.Z+5.), Lies, ECC_Pawn, FCollisionShape::MakeBox(Half), Query)) { continue; }
		To = FTransform(Lies, Mid+Up*High).GetRelativeTransform(Base->GetComponentTransform());
		// (Brought to a counter, it is often what was ordered there.)
		bLeft = Who.IsArrivedAtSmartSlot() && Who.Daily && Who.Daily->Chance() < .4;
		BackCm = 0.; Going = 0.;
		if (Who.bThere) { Who.ErrandFor = FMath::Max(Who.ErrandFor, 11.); } else { Who.Pause = FMath::Max(Who.Pause, 9.); }
		UE_LOG(LogTemp, Display, TEXT("[carry] %s stops and puts %s down%s"), *Who.GetName(), ANSI_TO_TCHAR(Load.Words), bLeft ? TEXT(", for good") : TEXT(""));
		Next(EStep::Square);
		return true;
	}
	return false;
}

bool FSpaceCarryErrand::Walk(ASpaceNpc& Who, const double Dt, double& Speed, FVector& Look)
{
	if (Step == EStep::Haul && !PutBy(Who, Dt)) { return false; } // (their feet are their own)
	if (Step == EStep::Waits)
	{
		Since += Dt;
		USceneComponent* Thing = Part.Get();
		const double Off = Thing ? FVector::Dist(Thing->GetComponentLocation(), Who.FloorAt) : 1.e6;
		if (!Thing || !Base.IsValid() || ((bLeft || Off > 700.) && Since > 25. && !Thing->GetOwner()->WasRecentlyRendered(1.f)))
		{
			if (Thing) { Thing->DestroyComponent(); }
			Next(EStep::Done);
			return false;
		}
		if (bLeft || Since < 5. || Who.Way.IsEmpty() || Who.Mood != ASpaceNpc::EMood::Calm || Who.Sitting > .02 || Off > 260.) { return false; }
		// Off again, and not without it.
		Onward = Who.Way;
		From = Thing->GetComponentTransform().GetRelativeTransform(Base->GetComponentTransform());
		// (From whichever side of it they stand on: it was set down facing one way, but a box has two.)
		const FVector Stand = Thing->GetComponentLocation()-Thing->GetForwardVector()*StandOff(LoadOf(Kind));
		Who.Way.Reset(); Who.Way.Add(Stand);
		if (FVector Floor; Who.FloorUnder(Stand+Who.Up*20., Floor)) { Who.Way[0] = Floor; }
		StillFor = 0.;
		Next(EStep::Fetch);
	}
	if (bGo && Busy()) { Since += Dt; if (!Head(Who, 118., Dt, Speed, Look)) { Next(EStep::Done); } return true; }
	if (!Busy() || !Base.IsValid() || !Part.IsValid()) { if (Busy()) { Next(EStep::Done); } return false; }
	if (Pair) { return WalkTwo(Who, Dt, Speed, Look); }
	Since += Dt;
	Speed = 0.;
	const FTransform At = Base->GetComponentTransform();
	const auto Before = [&](const FTransform& Place) { return At.TransformPosition(Place.GetLocation()-Place.GetUnitAxis(EAxis::X)*StandOff(LoadOf(Kind))); };
	const auto Squared = [&](const FTransform& Place)
	{
		Look = At.TransformVectorNoScale(Place.GetUnitAxis(EAxis::X));
		const FVector Flat = FVector::VectorPlaneProject(Look, Who.Up).GetSafeNormal();
		return FVector::DotProduct(Who.Facing, Flat) > .9985 || (Since > 2.4 && FVector::DotProduct(Who.Facing, Flat) > .985);
	};
	switch (Step)
	{
	case EStep::Fetch:
		if (!Head(Who, 122., Dt, Speed, Look))
		{
			if (Stands(Who, Before(From))) { Next(EStep::Face); }
			else if (Who.Way.IsEmpty() && !Again(Who)) { Next(EStep::Done); } // (the load stays where it is, for somebody else or another time)
		}
		break;
	case EStep::Face:
		// (The hands empty and the feet still.)
		if (Squared(From) && Since > .25 && (!Who.Daily || !Who.Daily->Shown().Shown.On())) {
			const FVector Gap = FVector::VectorPlaneProject(At.TransformPosition(From.GetLocation())-Who.FloorAt, Who.Up);
			UE_LOG(LogTemp, Display, TEXT("[load] %s reaches for %s: %.0f cm off, %.0f to the side"), *Who.GetName(), ANSI_TO_TCHAR(LoadOf(Kind).Words), Gap.Size(), FMath::RadiansToDegrees(FMath::Acos(FMath::Clamp(Who.Facing.Dot(Gap.GetSafeNormal()), -1., 1.))));
			Body.Take(Kind, Seed); Next(EStep::Lift);
		}
		break;
	case EStep::Lift:
		Squared(From);
		if (Body.Holding() && Since > .2 && bOwn)
		{
			// Their own: on with it to where they were going.
			Who.Way = Onward; Onward.Reset();
			Next(EStep::Haul);
			break;
		}
		if (Body.Holding() && Since > .2)
		{
			Who.Way.Reset();
			for (const FVector& Point : Across) { Who.Way.Add(At.TransformPosition(Point)); }
			if (Kind == ELoad::Pallet && Across.IsEmpty())
			{
				// It cannot be turned where it stands: to somewhere behind them it goes round in a wide curve, on the side with room for it.
				const FVector Ahead = FVector::VectorPlaneProject(Who.Facing, Who.Up).GetSafeNormal(), Aside = FVector::CrossProduct(Who.Up, Ahead), Gap = At.TransformPosition(To.GetLocation())-Who.FloorAt;
				const double First = Gap.Dot(Aside) < 0. ? -1. : 1.;
				for (const double Side : {First, -First})
				{
					if (Gap.Dot(Ahead) > 120. || !Who.Way.IsEmpty()) { break; }
					FVector Floor;
					const FVector Points[] = {Who.FloorAt+Ahead*260.+Aside*(Side*60.), Who.FloorAt+Ahead*250.+Aside*(Side*290.), Who.FloorAt+Ahead*20.+Aside*(Side*330.)};
					bool bRoom = true;
					for (const FVector& Point : Points) { bRoom = bRoom && Who.FloorUnder(Point+Who.Up*20., Floor) && FMath::Abs((Floor-Point).Dot(Who.Up)) < 20.; }
					if (bRoom) { Who.Way.Append(Points, UE_ARRAY_COUNT(Points)); }
				}
			}
			if (Kind == ELoad::Pallet) { Who.Way.Add(At.TransformPosition(To.GetLocation()-To.GetUnitAxis(EAxis::X)*(StandOff(LoadOf(Kind))+230.))); }
			Who.Way.Add(At.TransformPosition(To.GetLocation()-To.GetUnitAxis(EAxis::X)*StandOff(LoadOf(Kind))));
			for (FVector& Point : Who.Way) { FVector Floor; if (Who.FloorUnder(Point+Who.Up*20., Floor)) { Point = Floor; } }
			Next(EStep::Back);
		}
		break;
	case EStep::Back:
		if (!Backwards(Who, Dt, Speed, Look)) { Next(EStep::Bring); }
		break;
	case EStep::Bring:
		// (A moment to get the feel of it before they set off.)
		if (Since < .3) { Look = Who.Facing; break; }
		if (Kind == ELoad::Pallet)
		{
			if (Steer(Who, Body.Pace(), Dt, Speed, Look)) { break; }
			// It stays where it has come to.
			Look = Who.Facing;
			if (!bHeld) { Next(EStep::Done); break; }
			To = Part->GetComponentTransform().GetRelativeTransform(At); To.SetScale3D(FVector::OneVector);
			FVector Ground;
			const FVector Now = At.TransformPosition(To.GetLocation());
			To.SetLocation(At.InverseTransformPosition(Who.FloorUnder(Now+Who.Up*20., Ground) ? Ground : Now-Who.Up*7.));
			Next(EStep::Square);
			break;
		}
		if (!Head(Who, Body.Pace(), Dt, Speed, Look))
		{
			if (!Stands(Who, Before(To)))
			{
				if (!Who.Way.IsEmpty() || Again(Who)) { break; }
				// No way there: down with it where they stand. It is fetched from here another time.
				bShort = true;
				const FVector Ahead = FVector::VectorPlaneProject(Who.Facing, Who.Up).GetSafeNormal(), Spot = Who.FloorAt+Ahead*StandOff(LoadOf(Kind));
				FVector Ground;
				if (!Who.FloorUnder(Spot+Who.Up*20., Ground) || FMath::Abs((Ground-Who.FloorAt).Dot(Who.Up)) > 12.) { Drop(Who); break; }
				To = FTransform(FRotationMatrix::MakeFromXZ(Ahead, Who.Up).ToQuat(), Ground).GetRelativeTransform(At);
			}
			Next(EStep::Square);
		}
		break;
	case EStep::Square:
		if (Squared(To) && Since > .3) { Body.Put(); Next(EStep::Set); }
		break;
	case EStep::Set:
		Squared(To);
		if (Body.Idle()) { Next(EStep::Leave); }
		break;
	case EStep::Leave:
		if (!Backwards(Who, Dt, Speed, Look)) { Next(bOwn ? EStep::Waits : EStep::Done); }
		break;
	default: break;
	}
	return true;
}

/** Like anything on a drawbar: its middle keeps its distance from the bar, and so it cuts the corners a little and swings in behind. */
FTransform FSpaceCarryErrand::TowNow(const ASpaceNpc& Who)
{
	const double Long = .5*LoadOf(ELoad::Tow).Deep+BarOut;
	const auto Flat = [&](const FVector& V) { return FVector::VectorPlaneProject(V, Who.Up); };
	const FVector Ahead = Flat(Who.Facing).GetSafeNormal(), Hand = Who.FloorAt-Ahead*TowBack;
	// (Let go of, it stays where it is, whichever way they turn; taken up again it comes to the hand within the next steps.)
	if (TowFree > 0. && !TowBar.IsZero()) { TowSlip = Flat(TowBar-Hand).GetClampedToMaxSize(90.); }
	const FVector Bar = Hand+TowSlip;
	TowBar = Bar;
	FVector Way = TowAt.IsZero() || FVector::DistSquared(TowAt, Bar) > FMath::Square(Long*2.) ? Ahead : Flat(Bar-TowAt).GetSafeNormal(UE_SMALL_NUMBER, Ahead);
	// (Never folded up against their legs: past a right angle it is brought round with them.)
	if (const double Along = Way.Dot(Ahead); Along < .25) { const FVector Aside = (Way-Ahead*Along).GetSafeNormal(UE_SMALL_NUMBER, Who.Up^Ahead); Way = Ahead*.25+Aside*FMath::Sqrt(1.-.0625); }
	TowAt = Bar-Way*Long;
	// The end with the bar looks back at whoever pushes it: drawn, it is the other way about.
	return FTransform(FRotationMatrix::MakeFromXZ(-Way, Who.Up).ToQuat(), TowAt+Who.Up*7.);
}

void FSpaceCarryErrand::Show(ASpaceNpc& Who, FSpaceDailyPose& Out, const double Dt)
{
	if (Pair) { ShowTwo(Who, Out, Dt); return; }
	if (bGo) { Out.Carry = {}; Out.LoadPart = nullptr; return; }
	USceneComponent* Thing = Part.Get();
	if (Step == EStep::Dropped)
	{
		// It falls from the hands to the ground.
		Out.Carry = {}; Out.LoadPart = nullptr;
		FVector Floor;
		if (!Thing) { Next(EStep::Done); return; }
		Falls += 981.*Dt;
		const FVector Now = Thing->GetComponentLocation()-Who.Up*(Falls*Dt);
		const FVector Upright = FMath::Lerp(Thing->GetUpVector(), Who.Up, FMath::Min(1., Dt*9.)).GetSafeNormal();
		Thing->SetWorldRotation(FRotationMatrix::MakeFromZX(Upright, Thing->GetForwardVector()).ToQuat());
		if (Who.FloorUnder(FVector::VectorPlaneProject(Now-Who.FloorAt, Who.Up)+Who.FloorAt+Who.Up*30., Floor) && FVector::DotProduct(Now-Floor, Who.Up) <= 0.)
		{
			Thing->SetWorldLocationAndRotation(Floor, FRotationMatrix::MakeFromZX(Who.Up, Thing->GetForwardVector()).ToQuat());
			Next(EStep::Done);
		}
		else { Thing->SetWorldLocation(Now); if (Since > 3.) { Next(EStep::Done); } }
		Since += Dt;
		return;
	}
	if (!Thing || !Base.IsValid() || Step == EStep::Waits) { Out.Carry = {}; Out.LoadPart = nullptr; return; }
	if (Step == EStep::Haul)
	{
		// It is left somewhere when nobody looks, and before they would sit down with it.
		Since += Dt;
		if ((Since > 40. && FSpaceDailyLife::SeenCm(Who) > 5500.) || Who.Sitting > .3) { Next(EStep::Done); Out.Carry = {}; Out.LoadPart = nullptr; Thing->DestroyComponent(); bHeld = false; return; }
	}
	if (Kind != ELoad::Tow)
	{
		const FTransform Spot = (Step >= EStep::Bring && Step <= EStep::Leave ? To : From)*Base->GetComponentTransform();
		Body.Stands = FVector::DotProduct(Spot.GetLocation()-Who.FloorAt, Who.Up);
	}
	Body.Advance(Dt, (Step == EStep::Haul && Who.StreetVelocityCm() > 18.) || (Step == EStep::Bring && Going > 18.) || Step == EStep::Back);
	FWant Want = Body.Now();
	// Nobody waits with an arm out behind them: it floats by itself, so they let go of the bar, and take it again with the first step.
	static const bool bPriorTowWait = FParse::Param(FCommandLine::Get(), TEXT("PriorTowWait"));
	if (Kind == ELoad::Tow && !bPriorTowWait)
	{
		const bool bStill = Step == EStep::Haul && Who.StreetVelocityCm() < 18.;
		TowStood = bStill ? TowStood+Dt : 0.;
		TowFree = FMath::Clamp(TowFree+(TowStood > 1.2 ? Dt/.8 : -Dt/.35), 0., 1.);
		const double Holds = 1.-FMath::SmoothStep(0., 1., TowFree);
		Want.Take[1] *= Holds; Want.Up *= Holds;
		TowSlip = TowSlip.GetClampedToMaxSize(FMath::Max(0., TowSlip.Size()-(TowFree > 0. ? 0. : 70.*Dt)));
	}
	const bool bDown = Step >= EStep::Bring && Step <= EStep::Leave; // (from the moment they set off with it)
	const FTransform Place = Kind == ELoad::Tow ? TowNow(Who) : (bDown ? To : From)*Base->GetComponentTransform();
	if (Want.bHas && !bHeld && Who.Body)
	{
		Thing->AttachToComponent(Who.Body, FAttachmentTransformRules::KeepWorldTransform);
		bHeld = true;
		Tell(Who, Kind, TEXT("taken up"), Thing->GetComponentLocation());
	}
	else if (!Want.bHas && bHeld)
	{
		SetOff = FVector::Dist(Thing->GetComponentLocation(), Place.GetLocation());
		Thing->AttachToComponent(Base.Get(), FAttachmentTransformRules::KeepWorldTransform);
		Thing->SetRelativeLocationAndRotation(To.GetLocation(), To.GetRotation());
		bHeld = false;
		Tell(Who, Kind, bOwn ? bLeft ? TEXT("left there, delivered") : TEXT("stood down beside them") : bShort ? TEXT("put down on the way") : TEXT("delivered"), Place.GetLocation());
	}
	const bool bUnheld = bHeld && GFrameCounter > Out.LoadFrame+20;
	// In plain sight and yet no pose has hold of it: better nothing in their hands than a box on the air. (A pallet floats by itself.)
	const bool bShown = !(bUnheld && Kind != ELoad::Pallet && Kind != ELoad::Tow && Who.Body && Who.Body->WasRecentlyRendered(.25f));
	if (Thing->IsVisible() != bShown) { Thing->SetVisibility(bShown, true); }
	if (bUnheld)
	{
		// (Their pose rests while nobody sees them. It goes along before them, at the height it is held.)
		const FLoad& Load = LoadOf(Kind);
		const FVector Ahead = FVector::VectorPlaneProject(Who.Facing, Who.Up).GetSafeNormal();
		const bool bPush = Load.Hold == EHold::Push, bLow = Load.Hold == EHold::Low;
		const double Off = bPush ? StandOff(Load) : AheadOf(Load), High = bPush ? 7. : (bLow ? 74. : 94.)*FMath::Clamp(Want.Up, .2, 1.);
		if (Kind == ELoad::Tow) { Thing->SetWorldLocationAndRotation(Place.GetLocation(), Place.GetRotation()); }
		else { Thing->SetWorldLocationAndRotation(Who.FloorAt+Ahead*Off+Who.Up*High, FRotationMatrix::MakeFromXZ(Ahead, Who.Up).ToQuat()); }
	}
	Out.Carry = Want;
	Out.LoadPart = Thing;
	// (Until they turn to the load, whatever they are still putting down has its own place.)
	if (Want.On()) { Out.Work = Place; Out.bWork = true; }
	if (Kind == ELoad::Sack) { SpaceDailyProps::BendSack(Thing, bHeld ? Out.SackBent : 0.); }
}

void FSpaceCarryErrand::Drop(ASpaceNpc& Who)
{
	if (!Busy()) { return; }
	USceneComponent* Thing = Part.Get();
	if (Pair)
	{
		// (Both let go. It stands where it comes down: it was a hand's breadth or two up.)
		if (Thing && !Pair->bOff) { Thing->SetWorldLocationAndRotation(Pair->At, FRotationMatrix::MakeFromXZ(Pair->Ahead, Who.Up).ToQuat()); }
		Pair->bOff = true; Next(EStep::Done);
		return;
	}
	if (!bHeld || !Thing || !Base.IsValid()) { Next(EStep::Done); return; }
	Thing->AttachToComponent(Base.Get(), FAttachmentTransformRules::KeepWorldTransform);
	SpaceDailyProps::BendSack(Thing, 0.);
	bHeld = false; Falls = 0.;
	Tell(Who, Kind, TEXT("let go of"), Who.FloorAt);
	Next(EStep::Dropped);
}

double FSpaceCarryErrand::Beyond() const
{
	if (!bHeld && !Pair) { return 0.; }
	const SpaceCarry::FLoad& Of = SpaceCarry::LoadOf(Kind);
	switch (Of.Hold)
	{
	case SpaceCarry::EHold::Hip: return 18.;
	case SpaceCarry::EHold::Hand: return 16.;
	case SpaceCarry::EHold::Shoulder: return 10.;
	case SpaceCarry::EHold::Drape: return 4.;
	case SpaceCarry::EHold::Side: return .5*Of.Deep+6.;
	default: return FMath::Max(0., .5*Of.Wide-20.); // (before them: a shoulder is 20 to 23 from the middle)
	}
}

double FSpaceCarryErrand::Strain() const
{
	if (Step != EStep::Lift && Step != EStep::Set && !bHeld) { return 0.; }
	const double Heavy = FMath::Clamp(SpaceCarry::LoadOf(Kind).Mass/30., 0., 1.);
	return Step == EStep::Lift ? .25+.65*Heavy : Step == EStep::Set ? .5*Heavy : Heavy > .6 ? .3*Heavy : 0.;
}

bool FSpaceCarryErrand::Before(FVector& At) const
{
	// (A case and a tool box go up beside the foot, a trunk between two, a pallet is drawn along.)
	const bool bAhead = Kind == SpaceCarry::ELoad::Parcel || Kind == SpaceCarry::ELoad::Carton || Kind == SpaceCarry::ELoad::Tote || Kind == SpaceCarry::ELoad::Crate || Kind == SpaceCarry::ELoad::Sack;
	if (Pair || bGo || !bAhead || !Base.IsValid() || (Step != EStep::Lift && Step != EStep::Set)) { return false; }
	At = ((Step == EStep::Lift ? From : To)*Base->GetComponentTransform()).GetLocation();
	return true;
}
